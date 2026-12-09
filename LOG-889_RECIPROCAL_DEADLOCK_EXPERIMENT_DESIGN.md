# LOG-889 — Reciprocal Checkout / Store-review deadlock reproduction

**Date:** 2026-12-09  
**Repository:** `reza-7367/LOGISTICS`  
**Preparation base:** `355baf78d5ef7d880da8feada0444ac0d96234a7`  
**Status:** PR #17 and LOG-890 correction merged; run 48228664876 INCONCLUSIVE; run 48230707602 has PostgreSQL-proven deadlock but incomplete harness protocol; LOG-891 timing correction merged via PR #21
**Merge commit:** `f8015dac81b3721abdf3df9d17e9d22cdfc5ec34`  
**Authorization:** Product Owner authorized preparation of this bounded experiment. The owner manually dispatched the runs; run 48230707602 proves the deadlock in PostgreSQL logs but the Harness protocol was incomplete. LOG-890 and LOG-891 contain harness-only corrections. The next rerun remains manual and owner-dispatched.

## 1. Objective

Test whether the two previously observed bounded lock prefixes can form an actual PostgreSQL deadlock when the **real** Checkout view and the **real** Store edit-request review service execute concurrently against the same disposable Store and User.

- A4 established that real Checkout can hold a conflicting lock on buyer User N while its deferred-FK COMMIT waits for Store S.
- A5 established Store-before-submitter-User lock acquisition for the exact joined review query and its tested fixture/plan.
- LOG-888 confirmed the current review service executes that same query and that a Store Manager can also be the Checkout buyer.

This experiment aims to observe the reciprocal wait graph and, if PostgreSQL detects the cycle, capture SQLSTATE `40P01`. It does not assume the deadlock will occur.

## 2. Real application operations

### Checkout transaction C

The harness invokes `orders.views.order_create` through Django's test Client, with a real synthetic user session and cart. It uses one product belonging to Store S. It does not replace Checkout's ORM operations with hand-written SQL.

### Review transaction R

The harness invokes `stores.review_services.review_store_edit_request` with:
- a real synthetic `StoreEditRequest` whose `submitted_by` is the same User N who checks out;
- an active MANAGER membership for N on Store S;
- a separate disposable staff superuser as the reviewer;
- the real `reject` path and a non-empty reason, avoiding logo/storage operations.

The harness first captures the review query without executing it and requires its normalized SQL SHA-256 to equal A5's exact query hash:

`9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`.

It also captures the query actually executed by the review worker and records its hash. A non-ANALYZE `EXPLAIN (VERBOSE, COSTS, SETTINGS)` plan is recorded after running `ANALYZE` on the small fixture tables; the plan is context only, not proof of lock acquisition order.

## 3. Controlled interleaving

The experiment uses a harness-only timing hook to avoid relying on a race between two uncoordinated requests:

1. Create a fresh disposable fixture: Store S, buyer/submitter User N, one product, one pending StoreEditRequest, and a separate reviewer.
2. Start the real Checkout view. After it has inserted its Order but immediately before its real VendorOrder INSERT, a Django `execute_wrapper` hook runs the actual deferred `orders_order.user_id → accounts_user.id` FK check using `SET CONSTRAINTS <that-FK> IMMEDIATE`.
3. The same constraint is immediately set back to DEFERRED. The actual FK RI check has now acquired its referenced User lock, which remains held by Checkout's transaction. The hook pauses Checkout before the real VendorOrder INSERT.
4. An independent `FOR UPDATE NOWAIT` probe on User N must return SQLSTATE `55P03`, confirming that Checkout holds a conflicting lock before review begins.
5. Start the real review service. The harness waits until its exact joined `FOR UPDATE` query is blocked by Checkout on User N, then independently verifies that review already holds Store S using `FOR UPDATE NOWAIT` (expected SQLSTATE `55P03`).
6. Resume Checkout. It executes the real VendorOrder INSERT; the VendorOrder-to-Store FK remains deferred. Checkout reaches its real `COMMIT` and must wait for Store S held by review.
7. Capture both `pg_stat_activity` rows, both blocker lists and `pg_locks` before the deadlock detector's bounded timeout where possible. Then wait for both workers to finish and capture worker SQLSTATEs and the PostgreSQL service log.

At the point where both application paths are blocked, the intended cycle is:

```text
Checkout C: holds User N  ──waits for──> Store S held by Review R
Review R:    holds Store S ──waits for──> User N held by Checkout C
```

**Important limitation:** the hook forces the real deferred Order-to-User FK check earlier than its natural COMMIT timing, then re-defers the constraint. It does not fabricate a row lock or replace either application path; it uses the real FK RI check and preserves the lock for the rest of the real Checkout transaction. This is a controlled interleaving to test the reciprocal lock compatibility and cycle. It is not a claim that the unmodified request naturally pauses between those two deferred FK checks. LOG-887/A4 independently observed the natural User-before-Store COMMIT prefix.

## 4. Runtime acceptance and classifications

The report distinguishes these outcomes:

| Outcome | Meaning |
|---|---|
| `DEADLOCK_REPRODUCED` | Both application wait edges were observed and one worker received SQLSTATE `40P01`; the executed review query matched the A5 hash. |
| `RECIPROCAL_WAIT_GRAPH_OBSERVED_NO_40P01` | Both reciprocal blocker edges were observed, but neither worker reported `40P01`; investigate detector/log evidence. |
| `NO_RECIPROCAL_WAIT_GRAPH_OBSERVED` | The intended reciprocal wait graph did not form in this execution. This does not invalidate A4/A5's bounded observations or prove absence under other schedules. |
| `INCONCLUSIVE_*` | A required setup, identity, blocker, query-hash, worker or cleanup condition was not met. |

The JSON report records database/server/PostGIS/Django identity, the 51-migration A4 schema, deferred FK catalog facts, fixture IDs, worker PIDs, SQL hashes, EXPLAIN plan, wait snapshots, lock snapshots, SQLSTATEs, final row counts and cleanup status.

A green GitHub Actions conclusion means the harness completed and cleaned up. It does **not** by itself mean a deadlock was reproduced; the JSON report and PostgreSQL log determine the result.

## 5. Isolation, safety and boundaries

- Workflow is manual-only (`workflow_dispatch`) and rejects any ref other than `main`.
- PostgreSQL/PostGIS runs only as the job-local GitHub Actions service container at `127.0.0.1`.
- Uses the existing pinned A4 51-migration disposable schema. The original 47-migration E1 manifest and the A4 51-migration extension hashes are verified by the existing migrator.
- The workflow retains the existing baseline guard for application source and migrations, including the sole exact approved C1 `no_key=True` edit.
- Uses `deadlock_timeout=5s` and enables `log_lock_waits` only on the disposable service for evidence capture.
- The Checkout pause is bounded; a `finally` path always releases it. Worker connections are joined/terminated on bounded cleanup paths. The service container is destroyed when the job ends.
- The harness creates only synthetic records and rejects a database host/name that do not match the pinned job-local target.
- No application source, ORM, model, migration, production setting, shared database, or production database is changed.
- No Full Suite, broad test suite, reciprocal experiment, or workflow dispatch has been run as part of preparation.

## 6. Files and execution

- Workflow: `.github/workflows/wp02-log889-reciprocal-deadlock-reproduction.yml`
- Harness: `.github/scripts/wp02_log889_reciprocal_deadlock.py`
- Reuses the existing A4 fixture/session and pinned migration helpers; does not alter them.

The workflow is now merged to `main`. The owner must manually run it from GitHub Actions on `main`. The current connected GitHub integration does not expose a workflow-dispatch action, so this preparation does not dispatch it.

## 7. Governance

LOG-888's candidate cycle remains a candidate until a valid LOG-889 execution records `40P01`. A4/C2 and A5 remain closed only for their exact evidence scopes. O1 broader writer inventory remains OPEN. C3/C4 remain separate. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices.

A positive LOG-889 result proves a deadlock for this exact application pair, fixture relationship, schema, source revision, PostgreSQL version and controlled interleaving. It does not by itself authorize an ORM change, migration, production rollout or global lock-order policy. Those require a separate remediation proposal and owner decision.


## 10. First execution result — LOG-889 run 48228664876

The first manual run on 2026-12-09 failed in the reciprocal schedule step and is **INCONCLUSIVE**, not a deadlock pass/fail. PostgreSQL logs show the real Review joined `SELECT ... FOR UPDATE` waiting on Checkout's User transaction (backend 192 blocked by backend 190); the User `FOR UPDATE NOWAIT` probe returned `55P03`. The harness did not capture the Review wait snapshot, did not probe Review's Store lock, and did not observe Checkout's reciprocal COMMIT wait. Checkout's 25-second harness pause expired before the observer's 35-second window, releasing the User lock; no `40P01` or reciprocal wait graph was captured. The artifact's internal checksums pass, but its report correctly says `deadlock_proven=false`, `protocol_completed=false`, and `cleanup_passed=false`. See [LOG-890](LOG-890_LOG889_HARNESS_COORDINATION_FAILURE_ANALYSIS.md) for the full evidence and bounded PID-scoped observer correction. No rerun was dispatched as part of LOG-890 preparation.


## 11. Second execution result — LOG-889 run 48230707602 / LOG-891

PostgreSQL independently proved the reciprocal deadlock between real Checkout PID 171 and real Store-review PID 173. The server log records both transaction wait edges, Checkout `COMMIT` waiting on the Store FK `FOR KEY SHARE`, Review's exact A5 joined `SELECT ... FOR UPDATE`, and SQLSTATE `40P01`. The review SQL hash matches A5 exactly. The User NOWAIT probe returned `55P03`.

The Actions run failed because the 45-second observer timed out just before Review's wait completed at approximately 46.008 seconds. The harness then released Checkout in its safety `finally` path; resuming the real VendorOrder insert caused the reciprocal COMMIT wait and PostgreSQL deadlock detection. The harness did not capture the expected Store probe, Checkout wait snapshot or pre-deadlock cycle snapshot. Both workers finished and no residual experiment backends remained, but `cleanup_passed=false` because the finally-path release signal was not recorded in the cleanup predicate. Thus the server evidence proves the deadlock for this exact controlled interleaving, while the full harness protocol remains INCOMPLETE. See [LOG-891](LOG-891_LOG889_SECOND_RUN_EVIDENCE_AND_HARNESS_TIMING_CORRECTION.md).

LOG-891 prepares a harness-only correction: 75-second observer window, 105-second Checkout pause, 90-second worker join, explicit 5-second `deadlock_timeout` for both worker sessions, and a recorded finally-path release signal for cleanup. No application/ORM/model/migration/schema/production change or Full Suite. A4/C2 and A5 remain closed only for exact scopes; O1 remains OPEN; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**. The next corrected run remains manual owner dispatch after merge.
