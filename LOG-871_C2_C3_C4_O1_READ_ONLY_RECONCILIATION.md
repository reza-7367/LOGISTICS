# LOG-871 — Read-only reconciliation of C2, C3, C4 and O1

**Date:** 2026-12-06  
**Repository:** `reza-7367/LOGISTICS`  
**Branch:** `main`  
**Reviewed HEAD:** `b6e8b4312e01eb409c295f2c9f80cce219ed5b34`  
**Scope:** source-level reconciliation only; no application or migration changes.

## 1. Purpose and method

This checkpoint reconciles the four open candidates from LOG-864/LOG-865 against the current `main` source. It checks the current call sites, transaction boundaries, explicit row-lock prefixes, ORM joined-lock expressions, FK/unique dependencies already evidenced, and the minimum evidence needed to accept or reject each candidate.

Inspected current source blobs:

| Path | Blob SHA |
|---|---|
| `orders/views.py` | `15313bb5892f185fef0123410f17c1ce60a570cf` |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` |
| `orders/services.py` | `d149e6de8becb0ce720b5b245e33054e6f3b3443` |
| `stores/services.py` | `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328` |
| `stores/models.py` | `326ae776a51c46207907ad2e1825050a73669086` |
| `stores/review_services.py` | `0377c683baad74ccb93b12a04d2359879dda1938` |
| `stores/admin.py` | `85bea19547ea10c111408abad7067aaae56f06c5` |
| `accounts/admin.py` | `6b0aa68fb0c2b914aff170c486a8b0c37312099d` |
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` |

This is not a repository-wide writer inventory. GitHub code-search returned no usable indexed matches in this review, so no absence claim is made for indirect writers, signals, management commands, integrations or dynamically invoked ORM writes. The known source paths above were fetched directly.

## 2. C2 — Checkout by the target user

**Current source:** `orders.views.order_create` (first transaction, `orders/views.py`).

The first Checkout transaction inserts, in source order:
1. optional `UserAddress` for the authenticated user;
2. parent `Order(user=request.user)`;
3. one `VendorOrder(store=...)` per included Store;
4. related `OrderItem` rows.

The transaction does not explicitly lock User or Store rows. A later, separate atomic block cancels prior unpaid pending VendorOrders; that second block is not part of the initial Checkout insert transaction. `finalize_payment` is a separate writer and explicitly locks Order → VendorOrders(PK) → Stores(PK) → Products(PK).

**Important C1 interaction:** current `transfer_store_ownership` no longer supplies the old C2 User-lock edge: after the approved C1 change it locks target User N with `FOR NO KEY UPDATE`, which is compatible with the FK check's `KEY SHARE`. The pre-remediation LOG-864 hypothesis must not be repeated as if it still applied to this writer.

**Remaining C2-like candidate writers:** `add_store_member` and `reactivate_store_member` in `stores.services` still acquire Store S first and then target User N with default `FOR UPDATE`. If Checkout by N holds an FK `KEY SHARE` on N while waiting for the deferred `VendorOrder.store_id → Store S` check, that lock conflicts with the service's User `FOR UPDATE`; this could create a reverse edge. The exact deferred-check order remains unknown, so this is conditional, not a proven cycle. The service target must be the same User N as the Checkout account.

**Evidence boundary:** historical E0/LOG-860 evidence established deferred properties for selected relationships on an older 18-migration closure. Current LOG-870 E0 deliberately captures only `stores_vendor.user_id → accounts_user.id` and the Vendor unique index. It does **not** establish current-schema deferrability for `orders_order.user_id`, `accounts_useraddress.user_id` or `orders_vendororder.store_id`, nor RI-trigger execution order. Therefore the remaining C2-like member-service schedule stays evidence-first and unproven.

**Minimum next evidence (evidence-first; no concurrency test yet):**
- current-schema catalog capture for the three exact FKs above, including deferrability, initially-deferred, validation/enforcement and actions;
- RI trigger catalog for those constraints (`pg_trigger`: trigger/function and deferrability flags);
- generated SQL of real Checkout, with and without saved-address insertion;
- authorized disposable-database observation of deferred-check order: hold Store S, let Checkout wait at COMMIT, then use an independent connection's `FOR UPDATE NOWAIT` probe on User N (and request row as control) to determine whether Checkout already holds a conflicting User lock. Record `pg_locks`, `pg_stat_activity` and blocking PIDs.

Only if the reverse User edge is observed should a C2 two-connection deadlock specification be proposed. Catalog metadata alone is insufficient.

**Disposition:** OPEN / EVIDENCE-FIRST. No deadlock claim.

## 3. C3 — StoreAdmin deletion versus a membership service

**Current source:** `StoreAdmin` in `stores/admin.py` retains Django's normal delete flow; no custom delete lock protocol is present. `StoreMembership.store` is CASCADE. Store membership services such as `add_store_member`, `reactivate_store_member`, `update_store_member_role` and `deactivate_store_member` begin with `_lock_store(store)` and then `_require_owner` / membership locks. The source order is Store → membership.

**Candidate dependency:** under Django's collector deletion schedule, the Store's membership rows may be deleted before the Store row. If deletion has removed the membership row while not yet locking/deleting Store S, a concurrent membership service can acquire S and then wait on the membership row; the collector can then wait on S. This is a source-supported candidate, not a confirmed runtime lock graph.

**Narrow preconditions:** this schedule is only meaningful for a Store that the admin collector can actually delete. The minimal proposed fixture excludes direct PROTECT dependants (`StoreCourierNomination`, `StoreOrderReadiness`, `StorePackageHandover`, `StoreReturnReceipt`, `StorePackageNonHandoverAttestation`) and transitive PROTECT dependants (including VendorOrder). The existing LOG-865 specification also excludes Product and VendorOrder and requires the admin collector's `protected`, `perms_needed` and model-count output to be captured. Do not generalize to Stores that are protected from deletion.

**Minimum next evidence:** one authorized two-connection test using the real StoreAdmin delete view and a real membership service; capture the Collector's exact SQL statement sequence and pause immediately after membership deletion. Confirm both wait edges with `pg_blocking_pids` / `pg_locks`; only SQLSTATE `40P01` plus server-log DETAIL naming both backends establishes a deadlock. A bounded timeout or ordinary one-way block is inconclusive / not a deadlock.

**Disposition:** OPEN / TWO-CONNECTION CANDIDATE. Existing LOG-865 S.2 is a specification only; it has not been implemented or executed.

## 4. C4 — Accounts UserAdmin deletion versus ownership transfer

**Current source:** `accounts.admin.UserAdmin` subclasses Django's `BaseUserAdmin`; it only overrides delete permission to prevent self-deletion. Other admin deletion behavior remains Django's collector flow. `Vendor.user` is OneToOne with CASCADE; `Store.vendor` is PROTECT; `StoreMembership.user` is PROTECT. Current `transfer_store_ownership` is Store → old-owner membership → target User using `select_for_update(no_key=True)` → membership rows → `Vendor.get_or_create(user=new_owner)` → membership and Store writes.

**Candidate dependency:** if target N has an existing Vendor row but no Store, no StoreMembership and no other direct/transitive PROTECT dependant, UserAdmin deletion may delete Vendor N before deleting User N. Transfer can hold User N, read the still-visible Vendor row and update Store S to reference it; its deferred Store→Vendor FK check can then wait on the Vendor row held by deletion. Deletion in turn waits on User N. This is independent of C1: the C1 `FOR NO KEY UPDATE` change affects the User lock compatibility with FK KEY SHARE, but does not prove that the separate Vendor-row deletion edge is safe.

**Narrow preconditions:** the target Vendor must exist; it must not own a Store; target N must have no StoreMembership or other PROTECT dependant; the admin collector's protected-object report must be empty and its deletion set must be exactly the expected User/Vendor (plus explicitly enumerated empty/cascade rows). If the collector is blocked by a protected Store or membership, this proposed schedule does not apply.

**Minimum next evidence:** current-schema catalog capture for `stores_store.vendor_id → stores_vendor.id` and `stores_vendor.user_id → accounts_user.id`; authorized two-connection test using the real UserAdmin delete view and ownership-transfer service; capture actual Collector SQL, the transfer's Vendor lookup/Store update/commit, both backend wait edges and server deadlock DETAIL.

**Disposition:** OPEN / TWO-CONNECTION CANDIDATE. Existing LOG-865 S.3 is specification only; not implemented or executed.

## 5. O1 — Store edit-request review joined lock

**Current source:** `stores.review_services.review_store_edit_request` obtains the request with:

`StoreEditRequest.objects.select_for_update().select_related("store", "submitted_by").get(pk=request_id)`

There is no `of=("self",)`; the query is followed by a separate `Store.objects.select_for_update()`. The submit path permits an active OWNER or MANAGER to submit an edit request, so a request submitted by target User N is a valid ordinary state.

**Risk:** PostgreSQL may lock rows from the joined Store and submitted_by User relations in the first statement. However, the ORM expression and SQL join order do not establish which row is locked first. The hypothesized reverse edge (review holds User N while waiting for Store S, opposite transfer's Store → User) is not established by source alone.

**Minimum next evidence (evidence-first):**
1. capture generated SQL, including the locking clause and joins;
2. capture `EXPLAIN (VERBOSE)` on the disposable database and identify LockRows placement/row marks (plan alone is not acquisition-order proof);
3. with independent connections, run the two reciprocal holder/probe observations already specified in LOG-865 A5, capturing `pg_locks`, `pg_stat_activity` and blocking PIDs.

Only if review is observed waiting on Store while already holding User N should a two-connection C/O1 specification be written. Do not add `of=("self",)` or alter lock order based solely on the ORM expression.

**Disposition:** OPEN / EVIDENCE-FIRST. No reverse edge or deadlock proven.

## 6. Cross-candidate conclusions

- The C1 change is present in current `stores.services.transfer_store_ownership`: target User re-read uses `select_for_update(no_key=True)`. The C1 positive regression passed only for its exact LOG-867 schedule (run `47668831836`); this does not close C2, C3, C4 or O1.
- Current LOG-870 E0 evidence is strictly Vendor→User FK + Vendor.user_id unique index. It does not qualify the FK edges needed by C2/C3/C4.
- C2 and O1 should remain evidence-first. C3 and C4 are the only candidates in this set that currently justify preparing focused two-connection tests, subject to owner approval.
- The global Store/Product and cross-module writer inventory remains incomplete. The current review did not inspect all management commands, signals, integrations, scheduled tasks or indirect ORM writers.
- No source code, model, migration, SQL, database, test, workflow or CI was changed or executed for LOG-871.

## 7. Authorization and next sequence

No runtime execution is authorized by this read-only reconciliation. Do not run catalog SQL, trigger probes, Django commands, tests, two-connection harnesses or GitHub Actions without separate explicit Product Owner approval. Full Suite remains separately gated.

Recommended sequence:
1. If approved, prepare the minimal current-schema catalog/trigger evidence capture for C2/C3/C4/O1 (do not broaden beyond the named FK and trigger sets).
2. Separately authorize focused C3 and C4 two-connection tests using the existing LOG-865 specifications, with explicit fixture preconditions and exact artifact acceptance.
3. Collect O1 SQL/plan/lock-order evidence.
4. Collect C2 deferred-FK/trigger-order evidence; only then decide whether a race test is warranted.
5. Resume global writer inventory for signals, management commands, integrations and indirect writers before claiming WP-02 complete.

**Gate:** Physical Design Freeze = **NO**. Global Implementation Authorization = **NO-GO** outside the already approved narrow C1 slice.
