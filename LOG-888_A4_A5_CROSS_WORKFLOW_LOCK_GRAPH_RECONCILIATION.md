# LOG-888 — A4/A5 cross-workflow lock-graph reconciliation

**Date:** 2026-12-08  
**Repository:** `reza-7367/LOGISTICS`  
**Reviewed main HEAD:** `ad47979fec5f23d283c3c90065fcd2bc3328b54d`  
**Review type:** read-only source + independently inspected runtime-artifact reconciliation. No application code, SQL, Django command, test, workflow, shared database or production action was executed.

## 1. Disposition

**A concrete cross-workflow deadlock candidate is supported by the combined A4 and A5 evidence. An actual deadlock is NOT proven.**

The candidate is a two-row cycle involving the same logical Store S and User N:

- Checkout can hold a conflicting lock on buyer User N while its deferred VendorOrder-to-Store FK check waits for Store S at COMMIT.
- Store edit-request review's joined `SELECT ... FOR UPDATE` can hold Store S and then wait for submitter User N.

The expected PostgreSQL RI-check row-lock mode for the deferred foreign keys is `KEY SHARE`; the A4 artifact directly establishes the conflicting User lock and Store wait, but does not independently instrument the RI trigger's exact row-lock mode. The A5 query explicitly uses `FOR UPDATE`; its runtime probes establish the observed Store-before-User holding prefix for that exact query, fixture and plan.

The two observation runs used separate disposable databases and separate one-way schedules. No reciprocal A4+review transaction pair was run, no PostgreSQL `40P01` was recorded for this pair, and no production conclusion is made. O1 remains OPEN / EVIDENCE-FIRST; C2 remains CLOSED only for its exact A4 scope. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices.

## 2. Source and artifact identity

| Item | Identity |
|---|---|
| Reviewed main HEAD | `ad47979fec5f23d283c3c90065fcd2bc3328b54d` |
| `stores/review_services.py` | blob `0377c683baad74ccb93b12a04d2359879dda1938` |
| `stores/admin.py` | blob `85bea19547ea10c111408abad7067aaae56f06c5` |
| `stores/services.py` | blob `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328` |
| `orders/views.py` | blob `15313bb5892f185fef0123410f17c1ce60a570cf` |
| `orders/models.py` | blob `c22700a6fd321ccb7b8e4da3d08f256614ee564e` |
| A5 run / artifact | `48053725462` / `16164666637` |
| A5 artifact SHA-256 | `b555cc197fa60c70e35bf40d7788d57cdb78bca2924debdabd0f7c79762ac6cc` |
| A5 internal checksums | 29/29 verified |
| A5 query SHA-256 | `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b` |
| A4 run / artifact | `48127446049` / `16198391334` |
| A4 artifact SHA-256 | `6c24f8e9b51c78365c42b34c4e132cd46fc3ddd99e9aebc3ae120b5f6570efc9` |
| A4 manifest SHA-256 | `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c` |

A5 ZIP digest was rechecked against the recorded GitHub digest in this audit; all 29 entries in its `SHA256SUMS` passed. A4's ZIP digest and all seven internal checksums were independently verified in LOG-887.

## 3. Real application paths and actor relationship

### 3.1 Store edit-request review

The current review service `stores.review_services.review_store_edit_request`:

1. Calls `_require_reviewer(actor)`; the reviewer must be authenticated, active, staff and hold `stores.change_storeeditrequest`.
2. Opens `transaction.atomic()`.
3. Executes as its first locking statement:

   ```python
   StoreEditRequest.objects.select_for_update().select_related(
       "store", "submitted_by"
   ).get(pk=request_id)
   ```

4. Then explicitly locks the same Store row with `Store.objects.select_for_update().get(...)`.

The first query has no `of=` clause. Its exact SQL joins `stores_storeeditrequest`, `stores_store` and `accounts_user`, and ends in plain `FOR UPDATE`. PostgreSQL therefore includes the lockable joined Store and submitter User rows in the row-lock scope, in addition to the request row.

The submission service `submit_store_edit_request` creates `StoreEditRequest(submitted_by=actor)` only after verifying an active OWNER or MANAGER membership on that Store. A5's synthetic fixture represented this relationship: Store S=1, submitter User N=2, one PENDING request, and N had an active MANAGER membership on S.

### 3.2 Checkout

The real `orders.views.order_create` path is `login_required`. In its first atomic block it optionally inserts `UserAddress(user=request.user)`, inserts `Order(user=request.user)`, inserts `VendorOrder(order=..., store=...)` for each included Store, then inserts OrderItems.

There is no source guard in this Checkout path excluding a buyer because that buyer is also a Store OWNER/MANAGER or a StoreEditRequest submitter. Thus the same Accounts User can be the review query's `submitted_by` and the Checkout buyer, subject to the normal cart and form conditions. The review actor is a separate staff reviewer; the row locked by the joined query is the submitter, not the reviewer.

## 4. Runtime edges and row identities

### A5 — Store before submitter User

The executed SQL hash matched the exact E1 SQL hash in both schedules.

- Schedule A: R waited behind H on Store S=1; User N=2 `FOR UPDATE NOWAIT` succeeded. Classification: `NOT_OBSERVED` for holding User before the Store wait.
- Schedule B: R waited behind H on User N=2; Store S=1 `FOR UPDATE NOWAIT` failed with SQLSTATE `55P03`. Classification: `OBSERVED`; R already held a conflicting Store S lock while waiting for User N.
- The one-row fixture also confirmed N was an active MANAGER on S.
- The EXPLAIN plan is supporting plan context only. It is not itself proof of row-lock acquisition order; the two runtime NOWAIT observations provide the bounded ordering evidence.

Conclusion: the exact joined review query has an observed **Store S → submitter User N** holding prefix for the tested source SQL, one-row fixture, PostgreSQL 18.6 database and plan.

### A4 — Checkout User before Store

Both real Checkout variants reached COMMIT while waiting on the Store holder, with `pg_blocking_pids(checkout_pid)` identifying exactly that holder. At the wait snapshot there were only the expected Store-holder and Checkout client backends.

- With saved-address insertion: Store S=1, buyer User N=2; User `FOR UPDATE NOWAIT` returned `55P03`.
- Without saved-address insertion: Store S=2, buyer User N=4; the same User probe returned `55P03`.
- Both Checkout workers completed after Store release and wrote the expected Order/VendorOrder/address counts.

The no-address case means the optional UserAddress FK is not necessary for the observed User conflict. The common deferred `orders_order.user_id → accounts_user.id` FK is the common candidate source. The Store wait is consistent with the deferred `orders_vendororder.store_id → stores_store.id` check. Both constraints were verified as validated, enforced and DEFERRABLE INITIALLY DEFERRED in the A4 schema preflight.

Conclusion: Checkout had a conflicting lock on its buyer User while its COMMIT was blocked by Store S. The artifact does not directly identify which deferred RI trigger fired first or instrument the exact row-lock mode.

## 5. Candidate wait-for cycle

Let C be Checkout and R be Store edit-request review, both acting on the same logical Store S and User N:

1. C's deferred Order→User check obtains a referenced-row lock on User N (PostgreSQL RI semantics imply KEY SHARE; A4 directly observes a conflicting lock, not the exact mode).
2. C's deferred VendorOrder→Store check requests a referenced-row lock on Store S and waits because R holds an incompatible `FOR UPDATE` lock.
3. R's joined review query obtains `FOR UPDATE` on Store S before User N in the bounded A5 observation.
4. R then requests `FOR UPDATE` on User N and waits because C holds a conflicting User lock.

This yields the candidate cycle:

```text
Checkout C: holds User N  ──waits for──> Store S held by Review R
Review R:    holds Store S ──waits for──> User N held by Checkout C
```

PostgreSQL `FOR UPDATE` conflicts with the FK check's expected `KEY SHARE` mode. This is a technically coherent cycle, and the required actor relationship is permitted by the inspected application paths. However, the two edges were observed in separate one-way experiments, not in one reciprocal concurrent execution.

## 6. Limits and unresolved proof obligations

- A4 and A5 ran against separate disposable databases. Matching synthetic IDs (A5 S=1/N=2 and A4 saved-address S=1/N=2) are fixture correspondence, not shared live rows.
- A5's row-lock order is bounded to its exact SQL, fixture, source and plan. A different production plan or data distribution may change acquisition order.
- A4 directly establishes a conflicting User lock and Store COMMIT wait; exact RI trigger ordering and lock mode were not instrumented independently.
- No two-transaction reciprocal schedule of the actual review service and real Checkout view has been executed.
- No `40P01` deadlock is proven for this pair.
- This is not a full inventory of every Store/User writer. C3/C4 and other wait edges remain separate.
- No ORM `of=("self",)` change or other lock-target change is recommended solely from this evidence.

## 7. Next bounded step and governance

The next proof, if separately authorized, is one disposable PostgreSQL reciprocal concurrency experiment using the exact same Store S and User N, invoking the real review service and real Checkout view, and preserving their real transaction boundaries. It must capture both backend PIDs, `pg_blocking_pids`, `pg_locks`, SQLSTATE, PostgreSQL deadlock log and cleanup/rollback proof. It must not target production or a shared database. If a cycle does not occur, the run must report the exact reason and remain non-conclusive about other plans/writers.

No such experiment, workflow dispatch, Full Suite, application change, ORM change, migration, production schema action or production database action was performed or is implied by this audit. A separate owner authorization for the reciprocal deadlock reproduction remains required.

**Disposition:** A4/C2 exact scope CLOSED; A5 exact scope CLOSED; cross-workflow deadlock candidate documented; O1 broader writer inventory OPEN; Physical Design Freeze **NO**; global Implementation Authorization **NO-GO** outside separately approved narrow slices.
