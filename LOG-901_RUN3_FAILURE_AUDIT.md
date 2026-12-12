# LOG-901 — Run #3 failure audit and Session backend correction

**Date:** 2026-12-12  
**Repository:** `reza-7367/LOGISTICS`  
**Run:** [48973166179](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179)  
**Commit executed:** `3a2695b44045571d23a86bdff7285d2e8555a80f`  
**Job:** `150628435180`  
**Artifact:** [16615834989](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179/artifacts/16615834989)  
**Artifact ZIP SHA-256:** `5fb73e03084b00b17d0d1bd589d4fb3b6ce9711369e6445316ec160ee07acf57`

## 1. Disposition

**FAILED BEFORE THE C3 CONCURRENCY SCHEDULE.** Run #3 does not provide evidence for or against a StoreAdmin Collector ↔ `add_store_member` deadlock. The fixture and Collector preflight succeeded, but the Admin request failed before the expected Membership DELETE was observed. The membership-service worker was never started. No reciprocal wait graph or PostgreSQL `40P01` was observed.

The third-run authorization is consumed. Any further dispatch or retry requires a fresh, explicit owner approval.

## 2. What passed

- Main-only baseline guard, Python/dependency setup and compile gate passed.
- Fresh job-local PostgreSQL 18.6/PostGIS 3.6 service and disposable preflight passed.
- All 51 pinned A4 migrations completed.
- The harness created its disposable fixture.
- `collector-preflight.json` confirms the exact Collector object set: one `stores.Store` and one `stores.StoreMembership`; no protected dependants or missing delete permissions.
- The artifact ZIP SHA-256 matched the GitHub artifact digest. All nine files listed in `SHA256SUMS` independently verified.

## 3. Failure and root cause

The harness failed at line 333 while waiting for the Admin worker to execute the expected Membership DELETE:

```text
RuntimeError: Real StoreAdmin Collector did not execute the expected Membership DELETE
```

The PostgreSQL service log records the preceding Admin request failure:

```text
ERROR: relation "django_session" does not exist
STATEMENT: SELECT 1 AS "a" FROM "django_session" WHERE ...
```

The cause is the test client's use of `Client.force_login()` with Django's default database-backed session engine. The pinned LOG-901 schema applies exactly the 51 A4 migrations and does not create the `django_session` table. The Admin request therefore fails during session lookup before the StoreAdmin delete view reaches Collector deletion. This is a harness/session-fixture incompatibility, not evidence of an application Collector failure.

The Collector preflight is a separate successful precondition; it proves the expected object set, not that the Admin delete request executed.

## 4. Evidence limits

- No Admin Membership DELETE was observed.
- The membership-service worker did not start.
- No Store/member lock schedule or wait edge was observed.
- PostgreSQL server log contains no `deadlock detected` record.
- No worker SQLSTATE `40P01` exists in the report.
- Finalizer produced an INCONCLUSIVE failure report because the harness report was not created. Its cleanup flag is false/missing; do not reinterpret this as a deadlock or as a successful cleanup proof.
- No claim is made about the existence or absence of a C3 deadlock.

## 5. Bounded correction prepared

On branch `cloud/log-901-run3-session-backend-fix`, the harness changes only the Admin test client's session backend to Django's signed-cookie backend within a local `override_settings` context. This preserves the real StoreAdmin delete view, Django authentication, and real Collector path while avoiding a database session table that is intentionally absent from the pinned 51-migration schema.

No production setting, application code, model, migration, database schema, Collector behavior, membership service, or concurrency schedule is changed. The workflow remains manual-only and main-only.

No test, `py_compile`, Django command, SQL experiment, harness execution, workflow dispatch, or rerun was performed on the correction branch.

## 6. Next gate

Review the narrow session-backend correction and the documentation reconciliation. A fourth run is **NOT AUTHORIZED** by the prior three-run approval. Do not dispatch or rerun LOG-901 without a fresh, explicit owner decision naming one further attempt.

C3 remains **OPEN / NOT CLASSIFIED**. C4/S.3 remains deferred. O1 remains PARTIALLY MAPPED / OPEN. Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**.
