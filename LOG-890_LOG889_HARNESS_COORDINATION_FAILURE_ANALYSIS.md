# LOG-890 — LOG-889 harness coordination failure analysis and bounded correction

**Date:** 2026-12-09  
**Repository:** `reza-7367/LOGISTICS`  
**Base:** `main` at `f04418d4f372e3b96ac18fe83942b570c83856fa` (LOG-889 run commit)  
**Related run:** [LOG-889 Actions run 48228664876](https://github.com/reza-7367/LOGISTICS/actions/runs/48228664876)  
**Job:** `148046662431` — LOG-889 real Checkout/review reciprocal lock schedule  
**Artifact:** `wp02-log889-reciprocal-deadlock-evidence`, ID `16247809732`, GitHub digest `sha256:53d86d8dfc89d8ad814c7fb873d2a7b9c4aafa302733be4a1552a8d4a9daf675`  
**Disposition:** FIRST RUN INCONCLUSIVE; bounded harness correction and evidence reconciliation merged via [PR #20](https://github.com/reza-7367/LOGISTICS/pull/20), merge commit `b4d03601b58b65c1788aef10a9b86026c4e69a59`; no rerun dispatched.

## 1. Executive finding

LOG-889 did not prove or disprove a reciprocal deadlock. The workflow's database setup, migration, schema/FK checks, exact A5 SQL-hash check, and initial Checkout lock staging succeeded. The observer failed to recognize the Review backend's wait in `pg_stat_activity`, even though the PostgreSQL server log independently records the real Review SQL waiting on Checkout's User transaction. Checkout's harness pause then expired after 25 seconds, releasing the User lock before the observer's 35-second window completed.

The evidence supports a harness coordination/observation failure, not an application deadlock result. In particular, the run did not capture Review's Store lock probe, Checkout's reciprocal COMMIT wait, a reciprocal wait graph, or SQLSTATE `40P01`.

## 2. Evidence verified from the uploaded artifact

The ZIP's internal SHA256SUMS verification passed for all seven evidence payloads.

- PostgreSQL: 18.6; PostGIS: 3.6.4; Django: 6.1.3; 51 migrations; READ COMMITTED.
- The captured Review SQL SHA-256 exactly matched the pinned A5 hash: `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`.
- Both required deferred FK definitions were found and validated: `orders_order.user_id → accounts_user.id` and `orders_vendororder.store_id → stores_store.id`.
- Checkout staged the actual deferred User FK check. The independent User `FOR UPDATE NOWAIT` probe returned `55P03`, confirming a conflicting User lock was held.
- PostgreSQL service log records backend PID 192 waiting for a ShareLock on transaction 876, held by PID 190, while executing the exact joined StoreEditRequest/Store/User `SELECT ... FOR UPDATE` statement. The wait was logged at approximately 1 second and 10 seconds, then acquired after approximately 25 seconds when the Checkout harness pause timed out and released the transaction.
- Harness report: `outcome=INCONCLUSIVE`, `deadlock_proven=false`, `protocol_completed=false`, `cleanup_passed=false`. The report contains no Review wait snapshot or reciprocal cycle.

The service log is strong independent evidence that the Review query really waited on Checkout's User lock. It does **not** prove that Review had already acquired the Store row lock, because the harness never reached its Store `NOWAIT` probe. Therefore the reciprocal edge remains unproven.

## 3. Failure mechanism and correction

The original observer selected a backend by `application_name` and used one generic wait window (35 seconds), while Checkout's execute-wrapper pause expired after 25 seconds. The artifact does not establish why the application-name-scoped observer missed the backend row; the server log proves the wait existed, but the report's `review_last_activity` was null. We therefore avoid asserting an unproven PostgreSQL root cause.

The bounded correction in `.github/scripts/wp02_log889_reciprocal_deadlock.py`:

1. Publishes Review's exact PostgreSQL backend PID to the coordinating thread before entering the potentially blocking service call.
2. Observes Review and Checkout by exact PID rather than filtering `pg_stat_activity` by application name.
3. Keeps the same semantic predicates: active backend, Lock wait, expected blocker PID, and the actual joined `FOR UPDATE` query.
4. Uses a 45-second observation window, a 75-second Checkout pause ceiling, and a 60-second worker-join ceiling so the observer's intended window does not exceed the producer's pause.
5. Uses PID-scoped observation for the Checkout COMMIT wait and reciprocal-cycle snapshots as well.
6. Records worker-finished flags and worker result dictionaries in the `finally` path, including precondition/observer failures, so cleanup status is not silently left unset.

This changes only the disposable experiment harness. It does not change application code, ORM behavior, models, migrations, production settings, or database schema.

## 4. Safety and execution boundary

- No workflow rerun or dispatch was performed during LOG-890 preparation.
- No Full Suite was run.
- No application, ORM, model, migration, or production database changes were made.
- The next LOG-889 attempt remains manual-only and must be dispatched by the owner from Actions on `main`, after this correction is reviewed and merged.
- A successful workflow/job is not itself proof of deadlock. Acceptance still requires the captured reciprocal wait graph and/or a correctly attributed PostgreSQL `40P01`, with the exact SQL and lock evidence retained.
- O1 broader writer inventory remains OPEN. Physical Design Freeze remains **NO**. Global Implementation Authorization remains **NO-GO** outside separately approved narrow slices.

## 5. Next gate

Review the PID-scoped observer correction and this evidence reconciliation. After merge, the owner may manually dispatch one bounded LOG-889 rerun. If the rerun still cannot establish both wait edges, classify it as inconclusive and retain the evidence; do not infer a production deadlock or change application locking based on this harness result alone.
