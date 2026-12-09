# LOG-897 — bounded O1 membership-writer and return-inspection evidence plan

> **LOG-898 FOLLOW-UP:** The separate runtime qualification for the S10 Return Inspection query is specified in [`LOG-898_RETURN_INSPECTION_RUNTIME_LOCK_EVIDENCE_PLAN.md`](LOG-898_RETURN_INSPECTION_RUNTIME_LOCK_EVIDENCE_PLAN.md). It measures the actual joined-row lock footprint and the real Order-first `record_store_return_receipt` wait. It is not a deadlock reproduction. The dedicated [workflow](.github/workflows/wp02-log898-return-inspection-runtime.yml) was merged via [PR #32](https://github.com/reza-7367/LOGISTICS/pull/32) and is active on `main`, but has not been dispatched. LOG-897's Run #2 SQL/EXPLAIN evidence remains a separate, earlier layer of evidence.


**Date:** 2026-12-09  
**Repository / branch:** `reza-7367/LOGISTICS` / `main`  
**Reviewed main HEAD:** `fab83c9a419472377cbb4cf8b4ff4513d4f8b931`  
**Review type:** read-only source/lock-order analysis and proposal only. No test, SQL, Django command, workflow, database, production or runtime action was executed.

## 1. Executive disposition

O1 remains **PARTIALLY MAPPED / OPEN**. LOG-889/LOG-896 proves a reciprocal deadlock only for the exact controlled Checkout + Store edit-request Review schedule. The next bounded qualification should address the two additional Store-first/User-`FOR UPDATE` service paths independently:

1. `stores.services.add_store_member`
2. `stores.services.reactivate_store_member`

Both take the Store lock, then the active owner-membership lock, then acquire a default target-User `FOR UPDATE`. Checkout can use that same target User as buyer and, in its real order-creation transaction, retain the conflicting FK `KEY SHARE` lock before it reaches the deferred Store FK wait. This is a credible reciprocal cycle with a concrete lock-mode conflict; it is still a source-level candidate until each real service path is exercised and PostgreSQL evidence is captured.

The S10 return-inspection concern needs more careful classification. `record_store_return_inspection` locks the Receipt and joined Store, VendorOrder and FulfillmentAuthorization rows, but it does not then acquire or wait for the parent Order. An Order-first writer may block behind the joined VendorOrder/Store locks, but that one-way wait alone does not create a reciprocal deadlock. Therefore this plan does **not** pre-label S10 as a deadlock candidate. First qualify the actual joined-query lock footprint and one-way serialization behavior; only design a deadlock schedule if a separate source/runtime observation establishes a reverse dependency.

No remediation is proposed or accepted here. No application, ORM, model, migration, schema, trigger, production setting or database change is authorized by this document.

## 2. Reviewed source baseline

Current `main` was verified at `fab83c9a419472377cbb4cf8b4ff4513d4f8b931`.

| Source | Reviewed identity / relevant behavior |
|---|---|
| `stores/services.py` | Blob SHA `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328`; `add_store_member` lines 250 onward; `reactivate_store_member` lines 305 onward; `record_store_return_inspection` lines 824–857. |
| `stores/permissions.py` | `get_store_membership_or_404` uses `select_related` but no `select_for_update`; it is not itself an explicit row-lock edge. |
| `orders/views.py` | Blob SHA `15313bb5892f185fef0123410f17c1ce60a570cf`; `order_create` creates optional UserAddress, then Order, then VendorOrder inside one atomic block. |
| `orders/services.py` | Blob SHA `d149e6de8becb0ce720b5b245e33054e6f3b3443`; Order-first Store writers include fulfillment authorization and revocation. |
| `stores/models.py` | Blob SHA `326ae776a51c46207907ad2e1825050a73669086`; StoreReturnReceipt and StoreReturnInspection are append-only/protected evidence models. |
| `LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md` | Prior source inventory and known limitations; superseded only by the narrower clarifications in this proposal. |

### 2.1 Membership lock prefixes

**A. `add_store_member`**

1. `_lock_store(store)` — Store `FOR UPDATE`.
2. `_require_owner(...)` — active owner StoreMembership `FOR UPDATE`.
3. Target User lookup — default `User.objects.select_for_update()`, i.e. User `FOR UPDATE`.
4. Membership lookup — StoreMembership `FOR UPDATE`.
5. Insert StoreMembership if no prior membership exists.

The target cannot be the actor or current Store owner, and must be an active registered user with no existing membership for this Store. The source does not exclude the target from being a Checkout buyer.

**B. `reactivate_store_member`**

1. Store `FOR UPDATE`.
2. Active owner StoreMembership `FOR UPDATE`.
3. Target User default `FOR UPDATE`.
4. Existing StoreMembership `FOR UPDATE`.
5. Update `is_active=True` on an existing inactive non-owner membership.

The target must have an inactive membership and an active User account. The source does not exclude that User from simultaneously being a Checkout buyer.

**Lock compatibility relevant to both candidates:** Checkout's deferred FK check can hold a User `KEY SHARE`; default User `FOR UPDATE` conflicts with it. Both member services already hold the same Store row before requesting that User lock. This gives the necessary reverse edge against Checkout's User-before-Store transaction, subject to the exact FK check timing and Store FK behavior. Do not group `transfer_store_ownership` into these cases: it intentionally uses `FOR NO KEY UPDATE`, compatible with FK `KEY SHARE`.

### 2.2 Return-inspection lock footprint

Current service query:

```python
locked_receipt = StoreReturnReceipt.objects.select_for_update().select_related(
    "store", "vendor_order", "fulfillment_authorization"
).get(pk=receipt.pk)
```

With no `of=` restriction, PostgreSQL's row mark applies to the lockable rows selected through the joined query, not only the Receipt. The service then checks Store membership with a non-locking joined read, checks/locks prior StoreReturnInspection rows, and inserts one append-only inspection record. It does not lock the parent Order.

**Important correction to the earlier risk framing:** an Order-first writer (Order → VendorOrder → Store → Authorization) can wait on VendorOrder/Store held by inspection. But inspection has no observed Order wait edge, so this pair alone is a one-way blocker relationship, not a proven cycle. The missing Order lock may still deserve a serialization/invariant review, but it is not sufficient evidence for a P1 deadlock claim.

## 3. Proposed qualification A — real Checkout + add_store_member

**Goal:** determine whether the actual `add_store_member` service and real Checkout view can form the same User/Store reciprocal wait cycle under a bounded, explicitly staged interleaving.

**Disposable fixture:**
- One Store with an active owner and valid owner StoreMembership.
- A separate active target User, with no membership in that Store.
- The target User is also the authenticated buyer in Checkout.
- A valid Cart item from that Store and the minimum Checkout data.
- No production records or shared database.

**Controlled schedule:**
1. Checkout worker enters the real `orders.views.order_create` path and creates its real Order.
2. A harness-only execute wrapper runs the actual deferred Order.user FK RI check IMMEDIATE then DEFERRED at a deterministic point before the real VendorOrder insert, matching the documented LOG-889 technique. This deliberately stages the real FK `KEY SHARE` earlier than natural COMMIT timing; it must be reported as a controlled interleaving.
3. Pause Checkout after the real FK check has acquired the conflicting lock.
4. Member worker invokes the real `stores.services.add_store_member` service with the target buyer User. Capture its real Store lock and its wait on the target User.
5. Independently prove the expected lock footprint using PID-scoped `pg_blocking_pids` and NOWAIT probes; do not infer ownership from a synthetic graph.
6. Resume Checkout so it reaches the real deferred VendorOrder.store FK check/COMMIT path.
7. Capture both directed waits, PostgreSQL service log, worker outcomes and SQLSTATE. Do not assume which transaction PostgreSQL chooses as victim.

**Expected acceptance if the cycle is real:** both directed waits are observed with exact backend/transaction identities; PostgreSQL itself logs `deadlock detected` and a worker receives `40P01`; the other worker resolves; both workers finish; cleanup and rollback/commit accounting pass; no residual experiment backend remains.

**Inconclusive/fail-closed cases:** service rejects the fixture before the target-User lock; Checkout does not retain the expected FK lock; Store FK wait is not reached; observer misses either wait; no PostgreSQL `40P01`; worker/cleanup timeout; artifact/checksum incomplete. A green workflow alone is not acceptance.

## 4. Proposed qualification B — real Checkout + reactivate_store_member

This is a separate case, not a parameter variation that can be inferred from A.

**Disposable fixture:** same owner/Store/Checkout buyer arrangement, but the target User has one existing inactive MANAGER or STAFF membership. The service must invoke the actual `reactivate_store_member` path and reactivate that exact row.

Use the same controlled Checkout FK schedule and evidence contract as A, with a separate run-case identifier and report section. Acceptance requires its own reciprocal wait graph and PostgreSQL log evidence. Do not treat A's outcome as evidence for B.

## 5. Proposed qualification C — return-inspection lock-footprint and one-way serialization

**Goal:** qualify what the current inspection query actually locks and whether the known Order-first receipt writer is blocked by those locks. This phase is deliberately **not** a deadlock reproduction.

**Phase C1 — SQL/plan/row-mark audit (first):**
- Capture the exact generated SQL for the real `record_store_return_inspection` joined `SELECT FOR UPDATE`.
- Capture `EXPLAIN (FORMAT JSON)` without ANALYZE.
- Record all joined relations, row marks and nullable/outer-join behavior.
- Confirm the exact model FK/PROTECT relationships and that no parent Order is selected or explicitly locked.
- Do not infer physical row-lock acquisition order solely from SQL text or plan shape.

**Phase C2 — disposable lock-footprint observation (only after C1 is reviewed):**
- In worker A, invoke the real inspection service against a disposable existing StoreReturnReceipt. A harness-only SQL observer pauses immediately after the exact joined locking query has completed, while the service transaction remains open.
- In independent worker/probes, attempt `FOR UPDATE NOWAIT` on the exact Receipt, Store, VendorOrder, Authorization and parent Order rows. Record which rows are actually blocked and the SQLSTATEs.
- In worker B, invoke the real Order-first `record_store_return_receipt` service for the same VendorOrder, Store and active authorization, using a distinct shipment/return-attempt/idempotency tuple. It follows Order → VendorOrder → Store → Authorization. Observe whether it waits on the inspection-held VendorOrder/Store and whether inspection ever waits on Order.
- Release worker A and require both workers to finish with expected disposable evidence counts and no residual backends.

**Interpretation:**
- If worker B waits behind inspection while inspection has no wait on Order, record this as one-way serialization/blocking, not a deadlock.
- If the inspection query does not actually lock one or more joined rows, revise the source claim to match the observed row-mark footprint.
- Only if a separate real reverse wait dependency is observed should a further deadlock schedule be proposed.
- Do not change the service to add an Order lock or add `of=("self",)` merely to make the graph look uniform. Any such design must be justified by the business invariant and complete writer review.

## 6. Harness/workflow design constraints

The owner approved preparation of the dedicated harness/workflow on 2026-12-09. Preparation is implemented as described in the LOG-897 harness-preparation record; this approval does not authorize manual dispatch:

- Create a **new** manual-only, main-only workflow and a dedicated harness; do not alter or repurpose the accepted LOG-889 workflow/report contract.
- Use one job-local disposable PostgreSQL/PostGIS service and the pinned A4 51-migration manifest; record exact commit, image, Django/PostgreSQL versions, schema manifest and source hashes.
- Keep the two membership cases isolated in separate transactions/cases with fresh fixtures. The report must identify which real service function ran.
- Reuse the LOG-889 proven observer timing/cleanup lessons: observer timeout must exceed the measured wait plus deadlock detection and teardown budget; use PID-scoped observations; record release markers in all finally paths; require both workers finished and no residual experiment backends.
- Capture SQL, `pg_locks`, `pg_blocking_pids`, independent NOWAIT probes, PostgreSQL service logs, SQLSTATEs, rollback/commit outcomes, row counts, checksums and artifact digest.
- Add an explicit workflow guard that application source, ORM, models, migrations and production configuration are unchanged from the approved baseline. Harness/workflow/docs are the only intended changes.
- No automatic trigger, no Full Suite, no production database, no deployment, no ORM/schema/remediation changes.
- The return-inspection C phase should be a separate report case and must not be used to hold up the two membership cases if its SQL audit remains inconclusive.

## 7. Owner gates and exact next action

This document is a proposal only. It does **not** authorize test execution or workflow dispatch.

| Work item | Current disposition |
|---|---|
| LOG-889 Checkout/Review exact controlled schedule | CLOSED / PASS; repeat proof in LOG-896 |
| add_store_member reciprocal qualification | PROPOSED; requires owner approval of harness preparation and then separate manual run authorization |
| reactivate_store_member reciprocal qualification | PROPOSED; separate case and evidence |
| return-inspection SQL/row-mark audit | PROPOSED; stage C1 before any runtime schedule |
| return-inspection vs Order-first one-way observation | PROPOSED; only after C1 review |
| O1 broader writer inventory | PARTIALLY MAPPED / OPEN |
| C3/C4 deletion/cascade review | SEPARATE / OPEN |
| Physical Design Freeze | **NO** |
| Global Implementation Authorization | **NO-GO** outside separately approved narrow slices |

**Next action:** review and merge the preparation PR. After merge, the owner may separately authorize one manual dispatch on main. No workflow run is authorized by the preparation approval.


## 8. LOG-897 harness preparation record — 2026-12-09

Owner approval to prepare the dedicated Harness and Workflow was received. The preparation is recorded in [PR #28](https://github.com/reza-7367/LOGISTICS/pull/28) and contains:

- `.github/workflows/wp02-log897-membership-return-inspection.yml` — manual-only, main-only, disposable PostgreSQL 18/PostGIS 3.6 service, pinned 51-migration A4 schema, source-baseline guard, bounded logging, checksums and evidence artifact.
- `.github/scripts/wp02_log897_membership_return_inspection.py` — two separate real Checkout/member-service cases (add and reactivate), PID-scoped wait graph and lock snapshots, independent User/Store NOWAIT probes, actual deferred User FK staging, cleanup checks, and return-inspection ORM SQL plus EXPLAIN without ANALYZE.
- Application code, ORM behavior, models, migrations, production settings and database schema are not modified.

The two membership cases are independent. A deadlock is classified as proven only when the harness observes the reciprocal wait graph and a worker receives PostgreSQL SQLSTATE '40P01', with the expected NOWAIT lock probes and staged FK check. A successful workflow/cleanup alone is not deadlock proof. Any finding remains limited to the exact controlled schedule; the deferred User FK check is staged earlier than its natural COMMIT timing.

The return-inspection track is deliberately SQL/EXPLAIN-only in this preparation. It does not execute the service, claim physical row-lock acquisition order, or run the proposed one-way runtime observation from section 5 C2. C2 remains deferred until the SQL/row-mark report is reviewed.

**Initial preparation status:** files were prepared and merged. The owner then manually dispatched Run #1; see section 9 for its failure audit and the harness-only correction. No application code, schema or production behavior changed.


## 9. LOG-897 Run #1 — evidence and correction record (2026-12-09)

The owner manually dispatched [Run #1](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240) on main commit `08cf98afeaa8876f4aa8d548bae6bfa5ad7ac54a`. Baseline guard, harness compilation, disposable PostgreSQL preflight and 51 A4 migrations passed. Both Checkout requests returned HTTP 200 with no payment redirect; therefore neither deferred User FK staging nor the actual member service was reached. No member worker, NOWAIT probe, reciprocal wait graph or PostgreSQL `40P01` was observed. The return-inspection SQL audit raised `TransactionManagementError` because `select_for_update()` SQL compilation was outside `transaction.atomic()`. The artifact ZIP digest and internal checksums were verified. Both reports show no residual experiment backends, but the cleanup flag is false because worker-finished state was not recorded on the exception path. Full details: [LOG-897_RUN1_FAILURE_AUDIT.md](LOG-897_RUN1_FAILURE_AUDIT.md).

A bounded harness-only correction was merged through [PR #29](https://github.com/reza-7367/LOGISTICS/pull/29), merge commit `eb7a7cb908018266b57fffcbef0ba46fb0001796`: it uses the known-good Persian A4 Checkout payload, captures form/cart errors when Checkout does not redirect, classifies early Checkout failure separately, records thread completion independently from worker start, and compiles/EXPLAINs the joined locking queryset inside `transaction.atomic()` with ANALYZE disabled. No application/ORM/model/migration/schema/production change is included. Any subsequent manual dispatch remains a separate owner action. Run #1 is not deadlock evidence for or against either membership service. O1 remains PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**.


## 8. Execution disposition — Run #2 (2026-12-09)

The owner manually dispatched the corrected workflow on `main`: [run 48401582088](https://github.com/reza-7367/LOGISTICS/actions/runs/48401582088), commit `01647ed5b18705509ae2a7c214e55636469ff46f`. Both independent real-service membership cases passed the acceptance contract with reciprocal `pg_blocking_pids` wait graphs, User/Store NOWAIT `55P03` probes, PostgreSQL `40P01`, successful Checkout redirects, finished workers and clean disposable-database teardown. Both are accepted only for their exact controlled deferred-FK interleavings; natural production timing/frequency is not established.

The read-only return-inspection SQL/EXPLAIN audit also passed: generated SQL hash `044c1ec219c82b0f504df719bdfba56e32c3e2a0567fdd99114a4a3727acb103`; plain EXPLAIN (no ANALYZE) showed a `LockRows` plan over Receipt, Store, VendorOrder and FulfillmentAuthorization joins, with no explicit parent Order join. This is not runtime row-lock evidence. The proposed C2 runtime lock-footprint/one-way serialization observation remains open; no return-inspection deadlock is claimed. Full audit: [LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md](LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md).