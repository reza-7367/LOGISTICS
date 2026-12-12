# LOG-901 — Run #1 failure audit and bounded harness correction

**Date:** 2026-12-12  
**Repository:** `reza-7367/LOGISTICS`  
**Run:** [48962790234](https://github.com/reza-7367/LOGISTICS/actions/runs/48962790234)  
**Commit executed:** `5f0caa517d5793d9dc8190a60dfe3d1aeaf6d473`  
**Job:** `150595629793`  
**Artifact:** `16612072145` — `wp02-log901-c3-store-delete-membership-evidence`  
**Artifact SHA-256:** `bc09a103e994463f024d4a780184b73878ed750943db5d507dc7fe3fc91f8289`

## 1. Disposition

**FAILED BEFORE THE C3 CONCURRENCY EXPERIMENT.** This run provides no evidence for or against the candidate StoreAdmin Collector ↔ `add_store_member` deadlock. No admin/member worker schedule, reciprocal wait graph, or PostgreSQL `40P01` was observed.

The user-approved one-run authorization was consumed by this failed attempt. A second dispatch requires a new, explicit owner approval after the correction is reviewed.

## 2. What passed

- Workflow ran on `main` at the recorded commit and passed the pinned application/schema baseline guard.
- Python setup and dependency installation completed.
- `py_compile` passed for the LOG-901 harness and A4 migration script.
- The fresh job-local PostgreSQL 18/PostGIS 3.6 service passed the disposable-database preflight.
- Lock-wait logging configuration completed.

## 3. Root cause

The A4 migration helper `.github/scripts/wp02_a4_migrate.py` reads both the A4 51-migration manifest and the unchanged E1 47-migration base manifest before applying migrations:

- `A4_MANIFEST_PATH` / `A4_MANIFEST_SHA256`
- `E1_MANIFEST_PATH` / `E1_MANIFEST_SHA256`

LOG-901's workflow supplied the A4 pair but omitted the E1 pair. The migration step therefore stopped at environment lookup with `KeyError: 'E1_MANIFEST_PATH'`. The migration executor was not reached and the 51-migration schema was not applied.

The always-run finalizer then attempted to import Django from the LOG-901 script, but the script's `sys.path` did not include the repository root. It failed with `ModuleNotFoundError: No module named 'FreshMarket'`. This is a separate harness bootstrap defect; it does not change the primary failure point.

## 4. Bounded correction prepared

On branch `cloud/log-901-first-run-fixes`:

1. Added the exact E1 manifest path `.github/scripts/wp02_e0_current_schema_manifest.json` and pinned SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943` to the LOG-901 workflow.
2. Added the E1 manifest digest to the immutable run context.
3. Added the repository root (derived from the script's own location) to `sys.path` before `django.setup()` in the LOG-901 harness. This fixes both the normal harness bootstrap and the always-run finalizer import path.

No application code, models, migrations, schema, production settings, or experiment schedule were changed.

## 5. Evidence and limits

Artifact `16612072145` was downloaded and its ZIP SHA-256 matched the GitHub artifact digest shown above. The available artifact/log evidence supports the step outcomes listed here. The run did not reach migration execution or experiment setup.

The corrected branch has not been dispatched. No retry has been run. Compile/preflight success on Run #1 does not validate the corrected code; the workflow's compile gate will run again before database schema writes on any newly authorized attempt.

## 6. Next gate

Review the two-file functional correction and documentation reconciliation. Only after that, request a separate explicit owner decision for exactly one corrected manual run. If approved, use a fresh job-local disposable database; do not rerun or replay the failed run. A second failure must be audited before any further attempt.

C3 remains **OPEN / NOT CLASSIFIED**. C4/S.3 remains deferred. Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**.


## 7. Subsequent Run #2 — 2026-12-12

Run [48966339066](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066) supersedes the earlier "corrected branch not dispatched" statement above. The E1 manifest correction worked: disposable preflight passed and all 51 A4 migrations applied. The harness still failed before fixture creation because the repository-root insertion was placed after module-level `django.setup()`, and `sys` was not imported. The artifact was [16613427315](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066/artifacts/16613427315), ZIP SHA-256 `0b248caecbb7e1699f10aec719e3bb9c08b8488359685e4b1afa4fd316ca9d5f`. No concurrency schedule, wait graph or `40P01` was observed. The second-run authorization is consumed. See [LOG-901_RUN2_FAILURE_AUDIT.md](LOG-901_RUN2_FAILURE_AUDIT.md) for the complete audit and the next bounded correction.
