# LOG-882 — O1 review-query and competing-writer lock-order reconciliation

**Date:** 2026-12-08  
**Repository / branch:** `reza-7367/LOGISTICS` / `main`  
**Reviewed source HEAD:** `5b3e31da08789b386e96f0aa13df71c2a16a54df`  
**Review type:** read-only source reconciliation; no code, SQL, Django command, test, workflow, database or production action executed.

## 1. Executive disposition

**O1 remains OPEN / EVIDENCE-FIRST. A5 is CLOSED only for its exact bounded query, fixture and observed plan.**

The LOG-881 reciprocal observations support Store S being locked before submitter User N by the joined review query in the exact tested execution. The current Store-side service paths inspected here also begin with Store before taking an explicit lock on a target User, or do not explicitly lock that User.

However, Checkout remains a source-supported *conditional reverse-edge candidate*: its first atomic block inserts User-referencing rows before inserting VendorOrder rows that reference Store S. E1 proves the relevant User and Store foreign keys are DEFERRABLE INITIALLY DEFERRED, but does not establish deferred RI-trigger execution order. If Checkout holds a conflicting KEY SHARE lock on User N before it waits for Store S, it can form the opposite User-before-Store prefix against the review query or Store membership services. That runtime condition has not been observed or disproved.

Therefore this source audit does not close O1, does not prove a deadlock, and does not justify changing the ORM query or adding `of=("self",)`. The next material evidence step is the existing LOG-865 A4 Checkout deferred-FK ordering observation, under its own explicit owner authorization.

## 2. Reviewed source and evidence baselines

| Source | Blob SHA / evidence |
|---|---|
| `stores/review_services.py` | `0377c683baad74ccb93b12a04d2359879dda1938` |
| `stores/services.py` | `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328` |
| `stores/views.py` | `2f2af2a06187bb78e503209ddf8d6fd6fd6ebe07` |
| `stores/models.py` | `326ae776a51c46207907ad2e1825050a73669086` |
| `stores/admin.py` | `85bea19547ea10c111408abad7067aaae56f06c5` |
| `orders/views.py` | `15313bb5892f185fef0123410f17c1ce60a570cf` |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` |
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` |
| `accounts/admin.py` | `6b0aa68fb0c2b914aff170f486a8b0c37312099d` |
| LOG-881 A5 runtime audit | `506673ad2c9800b0f800cd81be8a3c74d68b9562` |
| LOG-873 E1 verified evidence record | `7505fcb19b56b382d726e44d9856ba07775a2618` |
| LOG-871 prior source reconciliation | `af0aa7555aa661b013e9928f34778392d9c11fc1` |

This is a focused audit of the review path and the identified Store/User writers, not a complete repository-wide writer inventory.

## 3. O1 review path: source versus runtime evidence

The first statement in `review_store_edit_request` is:

```python
StoreEditRequest.objects.select_for_update().select_related(
    "store", "submitted_by"
).get(pk=request_id)
```

It has an unqualified joined `FOR UPDATE` (no `of=` target). E1 captured an inner join of `stores_storeeditrequest`, `stores_store` and `accounts_user`; PostgreSQL row-mark semantics place all lockable joined relations in the lock scope. The one-row fixture plan placed `LockRows` above nested loops and sequential scans, but the plan itself does not prove row-lock acquisition order.

LOG-881 then observed the exact E1 SQL hash in both reciprocal schedules:
- **Schedule A / NOT_OBSERVED:** H held Store S; R was blocked by H on Store S; the User N `FOR UPDATE NOWAIT` probe succeeded. R had not yet acquired a conflicting User N lock at that observation point.
- **Schedule B / OBSERVED:** H held User N; R was blocked by H on User N; the Store S `FOR UPDATE NOWAIT` probe failed with `55P03`. R already held a conflicting Store S lock.

Together these observations support **Store S before submitter User N** for the exact query, fixture, database, source revision and observed plan. They do not determine the position of StoreEditRequest relative to the other two rows, establish a total order over every relation, or guarantee the same order under a different plan, row set or data distribution.

After the joined query, the service issues a separate `Store.objects.select_for_update().get(...)`. This occurs only after the joined query has returned and does not reverse the observed Store/User prefix.

## 4. Competing Store/User writer paths

### 4.1 Store edit-request submission

`submit_store_edit_request` is atomic and calls `_lock_store(store)` first. It then reads the actor's StoreMembership and pending requests, and finally inserts `StoreEditRequest(store=store, submitted_by=actor, ...)`.

The source prefix is Store first. The insert references the actor's User after that Store lock. The `StoreEditRequest.submitted_by` FK is not among the five relationships captured by E1, so this audit makes no claim about that FK's deferrability or RI-trigger timing.

### 4.2 Membership management

- `add_store_member`: `_lock_store` → owner-membership check → target User `select_for_update()` → target membership lock.
- `reactivate_store_member`: `_lock_store` → owner-membership check → target User `select_for_update()` → target membership lock.
- `update_store_member_role` and `deactivate_store_member`: Store is locked first; membership rows are locked, but the target User row is not explicitly locked.

These paths have a Store-first explicit-lock prefix. They do not establish the order of deferred FK checks in other transactions.

### 4.3 Ownership transfer

`transfer_store_ownership` calls `_lock_store` first, then locks/validates the current owner membership, then re-reads the target User with `select_for_update(no_key=True)`, and subsequently locks target/owner membership rows. The C1-approved `FOR NO KEY UPDATE` is present. This path is Store-first; it is not evidence that every other writer is Store-first.

### 4.4 Checkout — unresolved conditional reverse edge

The first `transaction.atomic()` block in `orders.views.order_create` performs, in source order:
1. optionally inserts `UserAddress(user=request.user)`;
2. inserts `Order(user=request.user)`;
3. inserts one `VendorOrder(order=master_order, store=...)` per included Store;
4. inserts the related OrderItems.

No explicit User or Store `select_for_update()` appears in this Checkout insertion block.

E1's current-schema catalog verified these three relevant constraints as validated, enforced, DEFERRABLE INITIALLY DEFERRED, with enabled deferred RI triggers:
- `accounts_useraddress.user_id → accounts_user.id`;
- `orders_order.user_id → accounts_user.id`;
- `orders_vendororder.store_id → stores_store.id`.

The trigger catalog identifies the installed RI trigger functions and their deferrability, but neither E1 nor source order proves the order in which deferred checks execute or acquire their referenced-row locks at COMMIT.

**Conditional risk:** if Checkout has already acquired a conflicting KEY SHARE lock on User N when its deferred Store S check waits on a holder of Store S, Checkout has a User-before-Store wait prefix. That is the reverse of the bounded O1 Store-before-User observation. It can conditionally interact with O1 review or with `add_store_member` / `reactivate_store_member`, which hold Store before requesting a conflicting User lock. This is a candidate edge only; no such runtime wait or cycle is claimed.

The separate later atomic block that cancels prior unpaid pending VendorOrders is not part of this first Checkout insert transaction and is not included in this candidate schedule.

## 5. Other boundaries and unqualified surfaces

- `StoreEditRequest.reviewed_by` is a separate User FK written after the joined review locks have been acquired. It is not the joined `submitted_by` row tested by A5 and was not part of the five-FK E1 capture.
- Standard StoreAdmin updates/deletes and Accounts UserAdmin deletion use Django admin/Collector behavior rather than the explicit Store/User service lock prefixes reviewed above. Their cross-row effects belong to separate deletion candidates (including C3/C4) and are not closed by this O1 audit.
- Other service functions lock Orders, VendorOrders, Store and related logistics rows in their own documented prefixes. This review does not certify their complete wait-for graphs.
- The broader Store/Product and cross-module writer inventory remains incomplete. Dynamically dispatched writes, management commands, signals, integrations, shell/database access and production-specific query plans are not excluded by this focused source pass.

## 6. Gate decision and next step

| Item | Disposition |
|---|---|
| A5 protocol acceptance | **CLOSED** for exact bounded protocol/query/fixture/plan |
| O1 review-query Store/User prefix | **Observed Store before submitter User**, exact A5 scope only |
| Store-side service prefixes reviewed here | Store-first in the named service paths |
| Checkout deferred User/Store ordering | **OPEN / conditional reverse-edge candidate** |
| O1 broader architecture disposition | **OPEN / EVIDENCE-FIRST** |
| ORM `of=("self",)` or other query change | **NOT PROPOSED / NOT AUTHORIZED** |
| Physical Design Freeze | **NO** |
| Global Implementation Authorization | **NO-GO** outside separately approved narrow slices |

**Next bounded evidence step:** use the already specified LOG-865 A4 observation on a disposable database. Hold Store S, run the real Checkout insertion transaction until COMMIT waits on Store S, and use an independent connection to probe User N with `FOR UPDATE NOWAIT`. Repeat both with and without the optional saved-address insert, capture the actual SQL/backend identities/wait evidence, and prove cleanup. This is an ordering observation, not a deadlock test. It requires separate explicit Product Owner authorization; this LOG-882 read-only review does not authorize A4, tests, SQL, Django commands or workflow dispatch.

Only if the reverse User edge is observed should a narrowly scoped Checkout-versus-Store-writer concurrency specification be prepared. If it is not observed, preserve that conclusion only for the exact tested Checkout path/fixture/plan. Do not infer universal absence.

## 7. Conclusion

LOG-881 resolved the narrow question about the review query's observed Store/User lock footprint. The source reconciliation finds no reverse explicit User-before-Store lock prefix in the named Store service writers, but Checkout's deferred FK path remains a material unresolved counterparty. The correct decision is to keep O1 open, retain the current ORM query unchanged, and obtain the already-defined A4 runtime ordering evidence before proposing a query or lock-design change.


## 8. LOG-883 follow-up — A4 owner authorization and harness preparation (2026-12-08)

After LOG-882, the Product Owner explicitly authorized the bounded A4 Checkout ordering observation in two cases: with and without the optional saved-address insert. A manual-only workflow and harness were prepared on branch `cloud/log-883-a4-checkout-observation`; see [LOG-883_A4_EXECUTION_HARNESS.md](LOG-883_A4_EXECUTION_HARNESS.md).

This follow-up does not alter LOG-882's source findings. It records preparation only: the PR has not been merged, the workflow has not been dispatched, and no A4 runtime result exists. The connected GitHub integration has no `workflow_dispatch` operation. O1 and C2 remain OPEN until the actual run artifact is independently inspected. No application code, ORM query, migration or production database was changed or exercised.


## LOG-888 addendum — A4/A5 cross-workflow candidate (2026-12-08)

LOG-888 supersedes the pending A4-next-step status above. The real `stores.review_services.review_store_edit_request` first locking query is the same joined `SELECT ... FOR UPDATE` captured and executed by A5; it locks the Store and submitter User, then explicitly locks Store again. The submitter is created from an active OWNER/MANAGER actor. The real Checkout path does not exclude that same account from buying from the Store and A4 observed a conflicting buyer-User lock while COMMIT waited for Store. Therefore the two bounded prefixes form a concrete candidate cycle on the same logical Store/User pair. A4 and A5 ran in separate disposable databases and did not execute a reciprocal schedule; no `40P01` is established. The exact A4/A5 scopes remain closed; broader O1 remains open. A reciprocal disposable-PostgreSQL reproduction requires separate owner authorization. No code/ORM/schema/production change or test was made. See `LOG-888_A4_A5_CROSS_WORKFLOW_LOCK_GRAPH_RECONCILIATION.md`.
