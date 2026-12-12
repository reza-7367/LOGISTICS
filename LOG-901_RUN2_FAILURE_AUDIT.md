# LOG-901 — Run #2 failure audit and second bounded bootstrap correction

**Date:** 2026-12-12  
**Repository:** `reza-7367/LOGISTICS`  
**Run:** [48966339066](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066)  
**Commit executed:** `8aba9a4bc19004778ce473efb9e4427f742f45a8`  
**Job:** `150606856739`  
**Artifact:** [16613427315](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066/artifacts/16613427315) — `wp02-log901-c3-store-delete-membership-evidence`  
**Artifact ZIP SHA-256:** `0b248caecbb7e1699f10aec719e3bb9c08b8488359685e4b1afa4fd316ca9d5f`

## 1. Disposition

**FAILED BEFORE THE C3 CONCURRENCY EXPERIMENT.** This run provides no evidence for or against the candidate StoreAdmin Collector ↔ `add_store_member` deadlock. No admin/member worker schedule, reciprocal wait graph, or PostgreSQL `40P01` was observed.

The fresh job-local PostgreSQL 18.6/PostGIS 3.6 service started successfully. The corrected A4/E1 manifest inputs were present, the disposable preflight passed, and the A4 51-migration schema was applied successfully. The harness then failed during Django initialization, before fixture creation or experiment workers.

The second-run authorization has been consumed. Any later dispatch requires a fresh, explicit owner approval after the correction is reviewed.

## 2. What passed

- Main-only baseline guard passed at commit `8aba9a4bc19004778ce473efb9e4427f742f45a8`.
- Python setup and dependency installation completed.
- `py_compile` passed for the LOG-901 harness and A4 migration helper.
- The fresh disposable PostgreSQL 18.6/PostGIS 3.6 service passed the disposable database preflight.
- The workflow supplied both pinned A4 and E1 manifest path/hash pairs.
- The migration helper completed successfully; all 51 pinned A4 migrations were applied.
- PostgreSQL server logs were collected and showed no deadlock report.

## 3. Root cause

The previous correction attempted to add the repository root to `sys.path`, but placed that code **after** the module-level `django.setup()` call. The harness also referenced `sys.path` without importing `sys`.

The run log shows the failure at module import time:

```text
File ".github/scripts/wp02_log901_c3_store_delete_membership.py", line 16
    django.setup()
ModuleNotFoundError: No module named 'FreshMarket'
```

The later path insertion was unreachable because Python stopped while resolving `FreshMarket.settings` during `django.setup()`. The finalizer invokes the same script and therefore failed at the same bootstrap point. This was not a PostgreSQL, migration, Collector, or application-service failure.

## 4. Second bounded correction prepared

On branch `cloud/log-901-run2-bootstrap-fix`:

1. Import `sys` explicitly.
2. Derive the repository root from `Path(__file__).resolve().parents[2]` and insert it into `sys.path` **before** setting up Django.
3. Remove the ineffective late path insertion.
4. Add a `bootstrap-check` command to the harness. It runs the same module-level Django setup and imports the actual LOG-901 models and service, then exits without querying or writing to the database.
5. Add a workflow step to run this bootstrap check after dependency installation/compile and before disposable database preflight, migration, or any DB write.

No application code, models, migrations, schema, production settings, or concurrency schedule is changed. No workflow dispatch, test suite, SQL experiment, or database operation was performed on the correction branch.

## 5. Evidence and limits

The artifact ZIP SHA-256 matches the GitHub Actions artifact digest. The run did not create the LOG-901 fixture, start either worker, or reach any lock observation. The disposable PostgreSQL service was job-local and was torn down by GitHub Actions at job completion.

The successful 51-migration step validates the corrected manifest wiring only. It does not validate the C3 schedule or prove a deadlock/no-deadlock outcome.

## 6. Next gate

Review the harness bootstrap correction and the new pre-database import smoke gate. Do not dispatch automatically. A new manual run requires a separate explicit owner approval. If another failure occurs, audit it before proposing any further attempt.

C3 remains **OPEN / NOT CLASSIFIED**. C4/S.3 remains deferred. Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**.
