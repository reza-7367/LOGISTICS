# PinMarket — Inventory Migration and Implementation Plan
**Version:** 0.1 | **Status:** Proposed plan; no code/schema/data changes performed | **Date:** 2026-11-24
**Target:** Isolated PinMarket development environment only

## 1. Non-negotiable rules
1. Preserve the original project and production data.
2. No migration before read-only audit, verified backup and restore rehearsal on isolated PM.
3. Expand schema alongside legacy schema; no destructive migration early.
4. Never guess owner, unit, lot, title or historical movement.
5. Product.stock remains legacy source until reviewed mapping and controlled cutover.
6. No permanent dual-write between Product.stock and Inventory Balance.
7. Backfills are deterministic, idempotent, batch-tracked and reconcilable.
8. Historical Orders remain independently readable before live FKs are weakened.
9. Do not convert stock until SaleUnit mapping is validated.
10. This plan does not authorize implementation; each phase has a separate execution gate.

## 2. Phase 0 — Read-only baseline audit
Record exact commit/branch and migration graph. Run manage.py check, makemigrations --check --dry-run and relevant PostgreSQL tests. Enumerate every Product.stock consumer in views, forms, services, admin, tasks, signals, raw SQL, imports, templates, APIs and tests. Enumerate Product, StoreProduct, Offer, OrderItem and VendorOrder relationships and deletion behavior. Capture counts and source snapshots for products, stores, stock, carts, orders, order items and order states. Identify ambiguous owner, category, unit, package, quantity and status. Audit every shipped/dispatch/pickup consumer; never infer physical handover from a label. Verify isolated backup and restore.

Exit: complete source-path inventory, counts, exceptions, test baseline and verified restore.

## 3. Phase 1 — Protect commercial/order history
Add immutable Order/VendorOrder/OrderItem snapshots using expand-only changes. Preserve original FKs/source IDs. Mark reconstructed current Product/Store fields as reconstructed, not historically proven. Protect order history from Product/Store cascade deletion. Reconcile stored price, quantity, total and currency. Do not fabricate historical stock movements.

Exit: every historical Order renders from snapshots and retention tests pass.

## 4. Phase 2 — Source-to-target mapping ledger
Map each legacy Product/Store row to Catalog ProductVariant, Commerce StoreProduct/StoreOffer, InventoryItem, InventoryOwner, InventoryLocation, InventoryBalance and opening StockTransaction/Ledger references. Store source PK, immutable checksum, batch, reviewer, mapping status, target references, errors and verification timestamps.

A legacy Product maps to its original StoreProduct. Several StoreProducts may reference one shared ProductVariant only after reviewed identity evidence. Owner and location require explicit evidence; seller identity does not prove stock ownership.

## 5. Phase 3 — Inventory schema expansion
After ERD approval, add InventoryItem, owner/location references, Balance/stock bucket, StockTransaction/Ledger, Reservation/ReservationLine/Allocation, GoodsReceipt, Movement, Hold, Adjustment and Reconciliation. Reuse approved shared Outbox/Inbox infrastructure where available. Keep legacy schema intact. Shadow comparisons are read-only; do not create permanent dual-write.

## 6. Phase 4 — Opening balance and provenance
For each approved source row: validate ProductVariant and SaleUnit; validate exact Decimal quantity and increment; validate InventoryOwner/Location from reviewed evidence; create InventoryItem/Balance; create one explicit LEGACY_OPENING_BALANCE transaction and ledger effect; record source Product ID/checksum/batch; reconcile exact source/target quantity; mark verified only after all references/totals pass. Ambiguous rows remain blocked for review.

Do not pretend historical movements exist.

## 7. Phase 5 — Reservation and order integration
Retail checkout creates ACTIVE Reservation before payment per LOG-194. Server-verified, idempotent payment success commits it. Payment failure/expiry releases only an eligible ACTIVE reservation after locking and revalidation. COMMITTED remains unavailable through preparation. Picking/packing records operational progress but does not consume or release stock. Confirmed Pickup moves source quantity to IN_TRANSIT and correlates with Logistics custody. Valid POD/delivery confirmation issues delivered quantity out of transit. Pre-Pickup cancellation may release under policy; after Pickup only recovery/return is allowed. B2B partial/phased reservation follows accepted terms and schedules.

## 8. Phase 6 — Controlled cutover
Before cutover: all source rows have terminal mapping or approved exception; quantities reconcile by owner/location/lot/SaleUnit; historical orders/payments reconcile; no duplicate opening movement; authorization and tenant tests pass; PostgreSQL concurrency/idempotency tests pass; rollback rehearsal succeeds.

Switch authoritative reads/writes for a defined cohort, monitor reconciliation/error metrics, disable legacy Product.stock writes for that cohort, and expand only after exit criteria pass. Retire legacy field later in a separate reviewed migration.

## 9. Rollback and recovery
Before cutover, disable new paths and keep legacy source authoritative; retain target rows and mark batch state for reconciliation. After cutover, prefer forward-fix or compensating stock transactions. Never edit Ledger history or overwrite accepted commercial snapshots. Rollback must not double-add opening stock or release committed reservations.

## 10. Required tests
Legacy mapping idempotency/source checksum drift; exact SaleUnit/Decimal conversion; owner/location isolation; opening balance reconciliation; last-unit and multi-source reservation races; payment-vs-expiry race; all-or-nothing Retail reservation; B2B phased reservation; transfer through IN_TRANSIT and partial receipt; Pickup-to-transit and POD final issue; no restock after Pickup; return quarantine/disposition; order deletion protection; ledger/Balance reconciliation; no permanent dual-write.

## 11. Stop line
No code, Django model, migration, data backfill, production setting, payment flow, cutover or deployment is authorized by this document. Proceed only after design freeze and separate implementation instruction.
