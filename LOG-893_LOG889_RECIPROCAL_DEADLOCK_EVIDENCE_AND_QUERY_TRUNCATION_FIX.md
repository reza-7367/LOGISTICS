# LOG-893 — LOG-889 reciprocal deadlock evidence and observer correction

**Date:** 2026-12-09  
**Repository:** `reza-7367/LOGISTICS`  
**Workflow run:** [48280684066](https://github.com/reza-7367/LOGISTICS/actions/runs/48280684066) (run #3, attempt 1)  
**Run conclusion:** FAILED at the harness observation step; PostgreSQL server independently recorded a reciprocal deadlock (`40P01`).  
**Source commit:** `f955d218f2a589c9bfce5be1f4c472100b6a8eaa` on `refs/heads/main`  
**Job:** `148222127506` — LOG-889 real Checkout/review reciprocal lock schedule  
**Artifact:** `wp02-log889-reciprocal-deadlock-evidence`, ID `16272800007`  
**Artifact ZIP SHA-256:** `7ad1346c29d3b8c4296953eb590cef3311e44b52e944e73d3975d97d9af27925`

## 1. Executive result

This run provides the first **independent PostgreSQL server-log proof of the reciprocal Checkout/Review deadlock** for the exact controlled LOG-889 interleaving. PostgreSQL emitted `ERROR: deadlock detected` and SQLSTATE `40P01`; the server's DETAIL names both processes and both transaction wait edges.

The GitHub Actions run nevertheless concluded **FAILED** because the harness did not accept the Review wait snapshot. Its observer predicate required the text `FOR UPDATE` to appear in `pg_stat_activity.query`. The server returned a 1,023-character query string, truncated at the configured/default `track_activity_query_size` boundary; the tail containing `FOR UPDATE` was therefore absent. The exact full Review SQL was separately captured by the worker and its SHA-256 matched the pinned A5 query.

This is not a failure to reproduce the database deadlock. It is an observability predicate false negative that prevented the harness from progressing to its explicit Store NOWAIT probe and structured reciprocal graph capture.

## 2. Run identity and environment

- Workflow: `wp02-log889-reciprocal-deadlock-reproduction`, manually dispatched on `main`.
- Run: `48280684066`, attempt 1; job ID `148222127506`.
- Source commit: `f955d218f2a589c9bfce5be1f4c472100b6a8eaa`.
- PostgreSQL 18.6; PostGIS 3.6.4; Django 6.1.3; READ COMMITTED.
- Job-local disposable database: `test_pinmarket_wp02_e1_disposable`.
- Applied A4 schema: 51 migrations; manifest SHA-256 `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.
- Both required deferred FKs were verified; Checkout staged the actual `orders_order.user_id → accounts_user.id` FK check.
- Review locking SQL SHA-256: `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`, exactly equal to the pinned A5 SQL hash.
- Fixture used one Store and one buyer/User who was also the active Store manager; no saved address.

All setup, baseline guard, dependency installation, Python compilation, disposable database preflight, lock-wait logging configuration and migration steps passed. The reciprocal schedule step failed at the Review wait predicate. PostgreSQL log collection, evidence finalization, artifact upload and service teardown succeeded.

## 3. Independent deadlock evidence

- Checkout backend PID: `183`; transaction ID: `876`.
- Review backend PID: `185`; transaction ID: `877`.
- Before Review started, Checkout's independent User `FOR UPDATE NOWAIT` probe returned SQLSTATE `55P03`, confirming Checkout held a conflicting buyer-User lock.
- `pg_stat_activity` last observation for Review showed PID `185`, state `active`, wait event type `Lock`, wait event `transactionid`, and `blocking_pids=[183]`. Its query began with the actual joined `stores_storeeditrequest`/Store/User SELECT.
- The Review worker separately recorded exactly one executed locking statement; its complete SQL SHA-256 matched A5 exactly.
- PostgreSQL logged Review (PID 185) waiting for a ShareLock on Checkout transaction 876 while locking a tuple in `accounts_user`.
- PostgreSQL then logged Checkout (PID 183) waiting for a ShareLock on Review transaction 877 while executing the deferred FK RI check `SELECT ... FROM stores_store ... FOR KEY SHARE` at `COMMIT`.
- PostgreSQL's deadlock DETAIL explicitly states: process 183 waits for transaction 877 blocked by 185; process 185 waits for transaction 876 blocked by 183. PostgreSQL raised `deadlock detected`; the Checkout worker received SQLSTATE `40P01`.

This is a reciprocal deadlock proof for the exact tested real Checkout view / real Store edit-request review service pair, same Store/User fixture, pinned 51-migration disposable schema and controlled FK-lock interleaving.

## 4. Why the harness reported INCONCLUSIVE

The JSON report has `outcome=INCONCLUSIVE`, `protocol_completed=false`, and `deadlock_proven=false` because the exception was raised before the normal-path acceptance logic could evaluate the worker's `40P01`.

The failed predicate required both the StoreEditRequest table marker and the literal `for update` substring in `pg_stat_activity.query`. The captured query string is exactly 1,023 characters and ends at `stores_store.delivery_radius_km`; PostgreSQL truncates this activity field at `track_activity_query_size`, so the trailing locking clause is not available to the observer. The predicate was therefore stricter than the available server telemetry. The full executed SQL and its exact A5 hash were available independently from the Review worker.

The harness had already captured the correct Review backend PID and a Lock/transactionid wait blocked by Checkout. The deadlock occurred after the harness safety `finally` path released Checkout's pause. The report confirms both workers finished, `residual_experiment_backends=[]`, `checkout_release_signal_sent=true`, and `cleanup_passed=true`. Thus this run's cleanup is successful; it is not the cleanup-marker defect from the earlier LOG-891 run.

Artifact integrity:
- ZIP size: 14,830 bytes.
- GitHub artifact digest and independently computed ZIP SHA-256 match: `7ad1346c29d3b8c4296953eb590cef3311e44b52e944e73d3975d97d9af27925`.
- All seven payload files listed in `SHA256SUMS` independently verified: schema manifest, harness log, migration log, PostgreSQL service log, reciprocal report, run-context JSON and run-context text.

## 5. Harness-only correction prepared

Branch: `cloud/log-893-log889-query-truncation-fix`.

The observer predicate no longer requires the trailing `FOR UPDATE` text to survive activity-query truncation. It now relies on:
1. the exact Review worker PID published before the blocking service call;
2. the expected `log889-review` application name;
3. an active Lock wait with Checkout PID in `pg_blocking_pids`; and
4. the `stores_storeeditrequest` query marker.

The worker still independently captures the complete executed SQL, statement count and SHA-256, and the protocol still requires the exact A5 hash before accepting the deadlock. A code comment records why the activity-query tail cannot be used as a predicate.

Only the disposable LOG-889 harness and documentation are changed. No application view/service, ORM query, model, migration, production setting, schema or production database is changed. No workflow was rerun and no Full Suite was run while preparing this correction.

## 6. Gate disposition

| Gate | Disposition |
|---|---|
| PostgreSQL reciprocal deadlock for this exact controlled interleaving | **PROVEN — server log and worker SQLSTATE `40P01`** |
| LOG-889 structured observer protocol | **INCOMPLETE — query-truncation false negative** |
| Review SQL identity vs A5 | **EXACT HASH MATCH** |
| Worker completion / residual backends / disposable cleanup | **PASS** |
| Natural unmodified request timing | **NOT ESTABLISHED**; the harness deliberately stages the real deferred User FK check earlier than natural COMMIT timing |
| O1 broader writer/architecture inventory | **OPEN** |
| C3/C4 and remaining global writer inventory | **SEPARATE / OPEN** |
| Physical Design Freeze | **NO** |
| Global Implementation Authorization | **NO-GO** outside separately approved narrow slices |

This evidence does not authorize an ORM change, migration, production rollout or global lock-order policy. The controlled schedule proves the candidate can deadlock; it does not establish that ordinary production requests naturally hit this exact timing.

## 7. Next gate

Review and merge the harness-only query-truncation correction. Then the owner must manually dispatch the corrected LOG-889 workflow on `main`. Acceptance should confirm the Review wait snapshot, Review Store NOWAIT probe (`55P03`), Checkout COMMIT wait, reciprocal graph/lock snapshot, exact A5 SQL hash, PostgreSQL/worker `40P01`, both workers finished and zero residual experiment backends. Do not infer a production-wide lock-order rule from this bounded experiment.
