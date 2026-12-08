# LOG-889 — Reciprocal Checkout / Store-review deadlock reproduction

**Date:** 2026-12-09  
**Repository:** `reza-7367/LOGISTICS`  
**Preparation base:** `355baf78d5ef7d880da8feada0444ac0d96234a7`  
**Status:** PREPARED ON BRANCH / NOT MERGED / NOT DISPATCHED / NOT EXECUTED  
**Authorization:** Product Owner authorized preparation of this bounded experiment. Manual execution is intentionally left to the owner after merge.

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

It also captures the query actually executed by the review worker and records its hash.

## 3. Deterministic coordination protocol

A temporary third connection is used only as a synchronization aid; it is not one of the application transactions and is released before the reciprocal-cycle observation.

1. Create a fresh disposable fixture: Store S, buyer/submitter User N, one product, one pending StoreEditRequest, and a separate reviewer.
2. The coordination connection acquires `FOR KEY SHARE` on User N and holds it briefly.
3. Start the real review service. The harness waits until its exact joined `FOR UPDATE` query is blocked by that coordination connection, then independently verifies that review already holds Store S using `FOR UPDATE NOWAIT` (expected SQLSTATE `55P03`).
4. Start real Checkout. It must reach its real `COMMIT` wait, with `pg_blocking_pids(checkout_pid)` identifying the review backend as the Store blocker. This proves Checkout has progressed past its deferred User check and is waiting for Store S.
5. Roll back and close the coordination connection. This removes the artificial staging blocker. The intended application-to-application cycle is now:
   - Checkout C holds its conflicting User N lock and waits for Store S held by R.
   - Review R holds Store S and waits for User N held by C.
6. Capture both `pg_stat_activity` rows, both blocker lists and `pg_locks` before the deadlock detector's bounded timeout where possible. Then wait for both workers to finish and capture the worker SQLSTATEs and PostgreSQL service log.

The coordination lock is therefore not presented as an application lock edge. It only stages R's Store-first prefix while allowing Checkout's deferred FK checks to proceed to its Store wait; the blocker is removed before the final two-party wait graph is accepted.

## 4. Runtime acceptance and classifications

The report distinguishes these outcomes:

| Outcome | Meaning |
|---|---|
| `DEADLOCK_REPRODUCED` | Both application transactions formed the reciprocal wait graph and one worker received SQLSTATE `40P01`. |
| `RECIPROCAL_WAIT_GRAPH_OBSERVED_NO_40P01` | Both reciprocal blocker edges were observed, but neither worker reported `40P01`; investigate detector/log evidence. |
| `NO_RECIPROCAL_WAIT_GRAPH_OBSERVED` | The intended reciprocal wait graph did not form in this execution. This does not invalidate A4/A5's bounded observations or prove absence under other schedules. |
| `INCONCLUSIVE_*` | A required setup, identity, blocker, query-hash, worker or cleanup condition was not met. |

The JSON report records database/server/PostGIS/Django identity, the 51-migration A4 schema, deferred FK catalog facts, fixture IDs, worker PIDs, SQL hashes, wait snapshots, lock snapshots, SQLSTATEs, final row counts and cleanup status.

A green GitHub Actions conclusion means the harness completed and cleaned up. It does **not** by itself mean a deadlock was reproduced; the JSON report and PostgreSQL log determine the result.

## 5. Isolation, safety and boundaries

- Workflow is manual-only (`workflow_dispatch`) and rejects any ref other than `main`.
- PostgreSQL/PostGIS runs only as the job-local GitHub Actions service container at `127.0.0.1`.
- Uses the existing pinned A4 51-migration disposable schema. The original 47-migration E1 manifest and the A4 51-migration extension hashes are verified by the existing migrator.
- The workflow retains the existing baseline guard for application source and migrations, including the sole exact approved C1 `no_key=True` edit.
- Uses `deadlock_timeout=5s` and enables `log_lock_waits` only on the disposable service for evidence capture.
- Temporary coordination lock is rolled back in `finally`; worker connections are joined/terminated on bounded cleanup paths. The service container is destroyed when the job ends.
- The harness creates only synthetic records and rejects a database host/name that do not match the pinned job-local target.
- No application source, ORM, model, migration, production setting, shared database, or production database is changed.
- No Full Suite, broad test suite, reciprocal experiment, or workflow dispatch has been run as part of preparation.

## 6. Files and execution

- Workflow: `.github/workflows/wp02-log889-reciprocal-deadlock-reproduction.yml`
- Harness: `.github/scripts/wp02_log889_reciprocal_deadlock.py`
- Reuses the existing A4 fixture/session and pinned migration helpers; does not alter them.

After this PR is merged, the owner must manually run the workflow from GitHub Actions on `main`. The current connected GitHub integration does not expose a workflow-dispatch action, so this preparation does not dispatch it.

## 7. Governance

LOG-888's candidate cycle remains a candidate until a valid LOG-889 execution records `40P01`. A4/C2 and A5 remain closed only for their exact evidence scopes. O1 broader writer inventory remains OPEN. C3/C4 remain separate. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices.

A positive LOG-889 result proves a deadlock for this exact application pair, fixture relationship, schema, source revision, PostgreSQL version and schedule. It does not by itself authorize an ORM change, migration, production rollout or global lock-order policy. Those require a separate remediation proposal and owner decision.
