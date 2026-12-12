# LOG-901 Run #4 Failure Audit — Django Admin LogEntry table missing

**Date:** 2026-12-12  
**Run:** [48978921912](https://github.com/reza-7367/LOGISTICS/actions/runs/48978921912)  
**Job:** `150646808089` — LOG-901 C3 StoreAdmin Collector vs membership service  
**Commit:** `c80e3193f3103f6593a955233ef14782acfc2e74`  
**Artifact:** [16618926635](https://github.com/reza-7367/LOGISTICS/actions/runs/48978921912/artifacts/16618926635)  
**Artifact ZIP SHA-256:** `ea7ecf258d5c298c71d1fff0dc2af6f3dac890d19bc34eb10634b13f1e070e6b`

## 1. Disposition

**FAILED / INCONCLUSIVE BEFORE CONCURRENCY.** The fourth and specifically authorized attempt is consumed. The pinned baseline, Python/dependency setup, compile, Django bootstrap smoke check, job-local disposable PostgreSQL preflight, all 51 A4 migrations, fixture creation, and exact Collector preflight passed. The real StoreAdmin delete request then failed while Django attempted to write its admin deletion audit entry because the pinned schema does not contain `django_admin_log`.

The harness never observed its expected Membership DELETE hook and timed out waiting for the process barrier. The membership-service worker did not start. No lock graph, reciprocal wait, PostgreSQL deadlock record, or worker SQLSTATE `40P01` was produced.

**This run provides no evidence that C3 deadlocks or does not deadlock.** Keep C3 OPEN / NOT CLASSIFIED and keep C4/S.3 deferred until C3 is classified.

## 2. What passed

- Main-only baseline guard matched commit `c80e3193f3103f6593a955233ef14782acfc2e74`.
- Python/dependencies, compile and Django bootstrap-check passed.
- Job-local disposable PostgreSQL 18.6/PostGIS service and preflight passed.
- Exactly the pinned 51 A4 migrations were applied.
- Fixture contained one disposable Store, one OWNER membership and one target User.
- Collector preflight passed with no protected dependants or missing delete permissions; it enumerated exactly one `stores.Store` and one `stores.StoreMembership`.
- The signed-cookie session correction removed the prior `django_session` lookup failure: the request authenticated and progressed into Django's real `ModelAdmin._delete_view` path.

## 3. Failure evidence

The captured traceback shows the request reached Django's `ModelAdmin._delete_view` and then `log_deletions()`. Django attempted to insert into `django_admin_log`, but PostgreSQL returned:

```
django.db.utils.ProgrammingError: relation "django_admin_log" does not exist
```

The PostgreSQL service log independently records the failed INSERT and subsequent admin changelist SELECT against `django_admin_log`.

The harness's `AdminDeletePause` hook did not set `membership_deleted`; the main thread therefore timed out at the guard that reports:

```
Real StoreAdmin Collector did not execute the expected Membership DELETE
```

The admin request's failure occurred before the harness could launch the membership-service worker. The finalizer produced `INCONCLUSIVE`, `deadlock_proven=false`, `cleanup_passed=false`, `overall_audit_passed=false`, empty server deadlock PIDs and no worker SQLSTATEs. Do not treat `cleanup_passed=false` as proof that the disposable job container survived: GitHub's job teardown did stop/remove the service container. It does mean the harness did not establish its own application-fixture cleanup acceptance.

## 4. Artifact verification

The artifact ZIP digest matches the GitHub artifact API digest. All nine entries listed in `SHA256SUMS` were independently recomputed and matched:
- `a4-schema-manifest.json`
- `collector-preflight.json`
- `finalize.log`
- `fixture.json`
- `harness.log`
- `log901-report.json`
- `migrate.log`
- `postgres-service.log`
- `run-context.txt`

## 5. Root cause and bounded next correction

**Confirmed harness/schema compatibility defect:** the A4 migration runner deliberately applies the exact 51-migration target set and does not apply the optional `django.contrib.admin` migration. Django's real StoreAdmin deletion view depends on the `django_admin_log` table when recording a deletion. The test client is now authenticated correctly, but this admin audit-table dependency is absent.

The approved harness-only correction was merged to `main` via [PR #38](https://github.com/reza-7367/LOGISTICS/pull/38), merge commit `68d4ca753d87c9cb081e7ee96a8259da942e78ca`. The workflow adds the official Django `admin.0001_initial` migration only after the exact 51 A4 migrations. The Harness checks that the A4 history is exactly the pinned 51 entries, that all admin migration dependencies are already satisfied, that the forward plan contains only `admin.0001_initial`, that its sole operation creates `LogEntry` in `django_admin_log`, and that the database table delta is exactly `+django_admin_log` with no removed tables. It applies the migration through `MigrationExecutor`, not the management command's post-migrate signal path. This leaves the A4 manifest and application migration count unchanged.

**Correction to the observer diagnosis:** Run #4 did not reach Collector execution. Django 6.1's `ModelAdmin._delete_view` calls `log_deletions()` before `delete_model()`; the missing admin-log table stopped the request before the Collector DELETE. Therefore Run #4 provides no empirical evidence that the old Membership DELETE observer failed. The new observer is a defensive source-level improvement: it matches the target table rather than requiring the Membership PK in SQL parameters (Collector fast-delete may filter by Store FK), requires exactly one affected row, verifies the expected OWNER Membership is absent on the same connection, and asserts the outer StoreAdmin atomic transaction is still open before pausing.

No test, `py_compile`, Django command, SQL experiment, or workflow dispatch was run while preparing this correction. The fourth-run authorization is consumed; any fifth runtime attempt requires fresh explicit owner approval. Full correction rationale: `LOG-901_RUN4_HARNESS_CORRECTION.md`.

## 6. State and authorization

- Run #4: FAILED / INCONCLUSIVE BEFORE CONCURRENCY.
- C3: OPEN / NOT CLASSIFIED.
- C4/S.3: DEFERRED pending C3 classification.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.
- No production/staging database was accessed or changed.
