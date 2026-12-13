# LOG-916 — Post-LOG-915 Order / VendorOrder / Store lock-graph source audit

**Date:** 2026-12-13  
**Classification:** READ-ONLY SOURCE AUDIT / BOUNDED FINDINGS / NO NEW DEADLOCK PROOF  
**Repository baseline:** `reza-7367/LOGISTICS`  
**Main baseline:** `b3bbf9a73cf67423351bffa275512c19b65513f8` (LOG-915 merge commit)  
**Scope:** Current Orders and Stores source paths affected by LOG-915 Store-first Checkout, Store lifecycle transitions, and Store physical deletion.

## 1. Executive result

The inspected post-LOG-915 source does **not** establish a new Order/VendorOrder/Store deadlock. The apparent difference between Checkout's Store-first prefix and several order-service Order-first prefixes is not, by itself, a cycle: Checkout creates a **new** Order and new VendorOrder rows, while payment, fulfillment, readiness, handover, return-receipt and status paths lock existing Order/VendorOrder rows. In the reviewed paths, the shared contested row is Store; the Order/VendorOrder rows held by the order-first transaction are not requested by Checkout.

This is a bounded source-level conclusion, not a PostgreSQL wait-graph observation, not a complete repository-wide writer inventory, and not proof under every isolation level or unreviewed writer. No new deadlock, serialization failure, or runtime lock wait is claimed.

## 2. Source baseline and reviewed files

Reviewed at main `b3bbf9a73cf67423351bffa275512c19b65513f8`:

- `orders/views.py` — `order_create` Checkout transaction and post-commit cancellation of prior pending VendorOrders.
- `orders/services.py` — `finalize_payment`, `cancel_unpaid_order`, fulfillment authorization and revocation.
- `orders/models.py` — `VendorOrder.change_status` and dependent row-lock probes.
- `orders/admin.py` — Order/VendorOrder admin surfaces are read-only for add/change; Order deletion remains superuser-only.
- `stores/lifecycle.py` — Store lifecycle transition, Store-first VendorOrder creation lock helper, and all-or-nothing Store deletion.
- `stores/admin.py` — single and bulk Store deletion delegate to `delete_stores`; bulk admin logging is wrapped with the deletion transaction.
- `stores/services.py` — membership, ownership, readiness, return receipt/inspection, handover and non-handover paths.
- `stores/review_services.py` — edit-request review query and subsequent Store lock.
- `stores/views.py` and `stores/models.py` — relevant Store locking and model relationships.

GitHub code search did not return usable indexed results for the attempted VendorOrder writer queries. Accordingly, this report does not certify that every writer, management command, raw SQL path, external integration, or privileged database writer in the repository has been enumerated.

## 3. Observed lock prefixes

| Path | Source-observed lock prefix / behavior |
|---|---|
| Checkout `order_create` | `Store` rows in ascending PK order via `lock_stores_for_vendor_order_creation`; increment `vendor_order_write_revision`; then create a new `Order`, new `VendorOrder` rows and `OrderItem` rows. |
| Payment `finalize_payment` | Existing `Order` → its `VendorOrder` rows in PK order → referenced `Store` rows in PK order → `Product` rows in PK order. |
| Unpaid cancellation | Existing `Order` → its `VendorOrder` rows; delegates each status transition to `VendorOrder.change_status`. |
| `VendorOrder.change_status` | Existing `Order` → existing `VendorOrder`; depending on transition, locks handover/authorization/custody-related rows and, for paid cancellation, `Product` rows in PK order. It does not request the Store row lock in the inspected implementation. |
| Fulfillment authorization / revocation | Existing `Order` → existing `VendorOrder` → `Store` → authorization and, for revocation, handover evidence. |
| Store readiness | Existing `Order` → existing `VendorOrder` → `Store` → authorization/readiness rows. |
| Return receipt | Existing `Order` → existing `VendorOrder` → `Store` → authorization/receipt evidence. |
| Return inspection | Locks the receipt with joined Store/VendorOrder/authorization relations, then inspection evidence. The inspected path does not subsequently request an Order lock; this is consistent with the earlier LOG-899 reverse-edge source audit. |
| Store handover / non-handover | Existing `Order` → existing `VendorOrder` → `Store` → authorization and Store evidence rows. |
| Lifecycle transition | `Store` row, then update and append a lifecycle event; no Order/VendorOrder row lock is requested. |
| Store deletion | Store rows in ascending PK order → check whether any VendorOrder references the selected Stores → reject the entire physical deletion if any VendorOrder exists; otherwise invoke Django deletion Collector. |

## 4. Checkout versus Order-first Store services

A transaction in an Order-first service can hold an existing Order and VendorOrder while waiting for the Store row held by Checkout. In the reviewed Checkout implementation, however, Checkout does not lock those existing Order/VendorOrder rows: it inserts a different Order and different VendorOrder rows. Therefore the specific two-transaction cycle

`Order-first service: Order → VendorOrder → wait(Store)`  
`Checkout: Store → wait(same existing Order or VendorOrder)`

is not present in the inspected source. The second edge is absent.

Checkout's later cancellation of previous unpaid pending VendorOrders occurs only after the new Checkout transaction has committed and released its Store locks. That later transaction uses Order/VendorOrder status paths and is not nested inside the Store-first transaction.

This distinction is important: the lock prefixes differ, but a deadlock requires a closed wait cycle over resources actually shared by the transactions, not merely different textual ordering.

## 5. Store deletion versus Checkout

Both paths serialize on the same Store row:

- If Checkout obtains the Store lock first, it creates its VendorOrder and commits. Store deletion then acquires the Store lock, sees the VendorOrder reference, and rejects the whole deletion.
- If deletion obtains the Store lock first and finds no VendorOrder, it deletes the Store. Checkout then cannot lock the missing Store and fails closed before creating the Order/VendorOrder.

The Store deletion service checks all selected Store IDs and refuses the entire deletion if any VendorOrder exists. This preserves the LOG-904 retention rule and prevents a partial multi-Store delete.

This is a source-derived serialization argument. The exact race, transaction isolation behavior, and error mapping still require the already-defined focused PostgreSQL test evidence; this report does not claim that such a new runtime race was executed.

## 6. Other boundaries and residuals

1. **Order-first service consistency:** the inspected authorization, readiness, return-receipt and handover paths use Order → VendorOrder → Store. Keep this order for future Store-scoped operations on an existing VendorOrder.
2. **Return inspection:** it remains a special receipt-first path. The current source does not request Order later in the same transaction, so the reviewed path does not close a reverse edge. This does not close the broader O1 writer/admin/cascade inventory.
3. **Store/User review interactions:** Store edit-request review and Store membership services also lock Store and User-related rows. Prior LOG-895/A5/LOG-899 findings remain separate. LOG-915's Store-first Checkout prefix changes the prior Checkout/Store interaction, but this audit does not claim the old Store/User candidate is runtime-closed on the post-LOG-915 code. A focused post-merge two-connection qualification is still needed before closing that cross-domain question.
4. **Isolation and retry:** `vendor_order_write_revision` is incremented while the Store lock is held to make a stale REPEATABLE READ snapshot fail closed on a concurrent Store write. This source inspection does not establish deployed isolation settings or production retry behavior.
5. **Order/VendorOrder deletion and retention:** `orders/admin.py` permits superusers to delete Order and VendorOrder rows. The Store deletion guard checks for currently existing VendorOrders; this audit does not establish that historical Order/VendorOrder rows are immutable or that superuser deletion cannot erase the reference used by the Store guard. Treat the long-term order-history retention policy and these admin deletion paths as a separate owner-governed audit before relying on the Store guard as a permanent historical-retention guarantee.
6. **Unreviewed writers:** direct SQL, external VendorOrder writers, unindexed repository paths, management commands and privileged database operations remain outside this bounded inventory.

## 7. Disposition

- **New Order/VendorOrder/Store deadlock proven by this audit:** NO.
- **Source-level Store/Checkout/Delete serialization argument:** YES, bounded to the reviewed paths.
- **Full repository-wide VendorOrder writer inventory:** OPEN.
- **Post-LOG-915 runtime wait-graph qualification:** NOT PERFORMED in this task.
- **Production role, isolation, deployment or database qualification:** NOT PERFORMED.
- **Physical Design Freeze:** NO.
- **Global Implementation Authorization:** NO-GO outside separately approved slices.

## 8. Next bounded action

Prepare a focused, manual-only PostgreSQL qualification proposal for the post-LOG-915 code covering (a) Checkout versus Store deletion with both lock-acquisition orders, and (b) Checkout versus the existing Order-first Store-scoped service path under the repository's supported isolation configurations. Include exact test labels, fixture invariants, expected wait/serialization outcomes and artifact requirements. Do not dispatch a workflow until the owner explicitly approves the exact run scope under `AGENTS.md` / LOG-857.

No application code, model, migration, SQL, Django command, database connection, test, or workflow was changed or executed for LOG-916.
