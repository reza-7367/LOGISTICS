# PinMarket — Inventory Logical Data Model
**Version:** 0.1 | **Status:** Logical model draft; physical ERD and migrations pending | **Date:** 2026-11-24

## 1. Modeling rules
Inventory owns authoritative stock quantities and transitions. Cross-domain references use stable typed references unless a reviewed Modular Monolith FK is explicitly approved. Quantities use Decimal and the Variant SaleUnit. Balance is a projection; immutable transaction/ledger history explains changes. Owner, location, custodian, facility operator and seller are independent.

## 2. Catalog and commercial references
### InventoryItem
Inventory tracking identity referencing Catalog ProductVariant:
- id, product_variant_reference, internal_sku (optional)
- tracking_policy: quantity / lot / serial / mixed
- sale_unit_reference, lifecycle_state, created_at, archived_at

V1 default: one logical InventoryItem per ProductVariant. ProductVariant remains the sellable identity with exactly one SaleUnit; no separate SellableUnit is introduced. Alternative cardinality requires an ADR.

### InventoryOwner
Typed organization/business-party reference for the party whose stock is recorded as owned. It does not independently determine legal title; the source commercial/consignment document is authoritative. Finance owns valuation/accounting.

### InventoryLocation
Inventory-specific physical/virtual stock location, with location type, parent, status and operational scope. FacilityLocation belongs to Facilities and maps explicitly to InventoryLocation.

### InventoryBalance
Proposed identity: InventoryItem + InventoryOwner + InventoryLocation + Lot (where applicable) + StockBucket.
Fields: on_hand_qty, reserved_qty, held_qty, version, updated_at.
Nullable Lot uniqueness must be finalized against the deployed PostgreSQL version; UNIQUE NULLS NOT DISTINCT or carefully designed partial constraints are candidates.

### StockBucket / condition
Initial concepts: SELLABLE, QUARANTINE, DAMAGED, RETURN_PENDING, RECALL_BLOCKED, NON_SELLABLE_OTHER. IN_TRANSIT is primarily a virtual InventoryLocation. A quarantined quantity must not also be counted in held_qty. InventoryHold is a blocking overlay on otherwise eligible stock.

## 3. Ledger and transaction
### StockTransaction
Atomic operation envelope: operation_type, source document type/reference, actor/system actor, idempotency key, request hash, correlation/causation IDs, occurred_at, recorded_at, reason and metadata.

### StockLedgerEntry
Append-only quantity effect referencing StockTransaction and InventoryItem/Owner/Location/Lot/Bucket, signed quantity, SaleUnit, effect type, source reference, actor and timestamps.

A transaction may create multiple balanced entries. Transfer and ownership changes use paired effects. Ordinary correction never edits prior entries.

### InventoryBalance projection
Updated only by Inventory services. Reconciliation compares ledger-derived expected quantities with Balance and reports drift; it does not silently rewrite history.

## 4. Reservation and allocation
### InventoryReservation
Source type/reference (Order, B2B order, PO call-off or approved source), owner scope, status, expiry, policy revision, idempotency reference and timestamps.

### InventoryReservationLine
InventoryItem, requested/reserved/committed/fulfilled-to-transit/released quantities, unit and source line reference.

### InventoryAllocation
ReservationLine + Balance reference + allocated quantity + status. Allocation is a location/lot breakdown, not a second deduction. Active allocations cannot exceed the parent reservation; active reservations cannot exceed eligible Balance capacity.

State rules:
- ACTIVE has TTL and may expire after lock/revalidation.
- COMMITTED remains unavailable and does not silently expire.
- FULFILLING records preparation; picking does not consume stock.
- FULFILLED_TO_TRANSIT is recorded at confirmed handover; source stock moves to IN_TRANSIT.
- RELEASED is allowed only before physical handover under policy.
- EXCEPTION blocks silent release/consumption until resolved.
- Valid POD/delivery confirmation issues delivered quantity out of transit.

## 5. Holds, receipts, movement and returns
### InventoryHold
Quantity restriction with reason, authority, scope, evidence and effective interval. It must not double-count QUARANTINE/DAMAGED buckets.

### ExpectedReceipt / GoodsReceipt
Inventory-side receipt references PO, transfer, return, consignment or approved opening balance and records received, accepted, quarantined and rejected quantities. Facilities owns physical ReceivingSession and inspection work; Inventory owns authoritative stock effects/disposition.

### StockMovement
Transfer between InventoryLocations with source/destination, requested/dispatched/received quantities, status, source document and discrepancy. Dispatch moves quantity to virtual IN_TRANSIT; receipt moves received quantity to destination. Shortage remains traceable.

### OwnershipTransfer
Separate evidenced event when commercial title/stock owner changes. Never update Balance.owner directly. Record effective time, source agreement/document and paired ledger effects; notify Finance where valuation/accounting is affected. Custody may change without title, and title may change without custody.

### StockAdjustment
Request, approval, expected Balance version, physical count evidence, reason and compensating StockTransaction. Maker-checker applies where policy requires. Stale count/version cannot overwrite intervening movements.

### InventoryReconciliation
System reconciliation compares Ledger with Balance projection. Physical reconciliation compares verified count with expected system quantity. Approved discrepancy creates a new adjustment; neither rewrites history.

## 6. Lot, expiry, serial and quality
Lot/Batch records source, supplier, manufacture/expiry dates, quality status and traceability. FEFO is preferred for expiry-controlled goods; FIFO only where policy/category supports it. Serial tracking prevents concurrent ownership/location duplication. Lot/serial/recall requirements are item/category policy, not inferred from title. Recall/quality blocks prevent new reservation.

## 7. Fulfillment and facility references
FulfillmentPlan/SourceAllocation belongs to Fulfillment Planning. Inventory validates source and reserves it. Facilities owns ReceivingSession, PickingTask, PackingSession, StagingAssignment and physical handling evidence. Inventory owns stock effects. Logistics owns Package/Consignment, Mission and transport custody/POD. Shared Facilities preserve owner-separated Balance and access.

## 8. Integrity and concurrency
- All quantities non-negative; reserved + held <= on_hand for eligible Balance.
- Ledger entries require a valid StockTransaction.
- Source operation/idempotency scope is unique.
- Allocation sum cannot exceed ReservationLine quantity.
- Active reservations cannot exceed eligible stock.
- A serial cannot be allocated concurrently to conflicting owners/locations.
- Ownership transfer and physical transfer are separate.
- Historical transactions/reservations/ledger are protected from deletion.
- Balance, Ledger and Outbox are atomic.

Lock protocol: lock operation aggregate; lock all affected Balance rows ordered by stable PK; lock Lot/Serial rows in deterministic order; re-read quantities and permissions under lock; apply effects. Every service, admin action, task and import must use this boundary.

PostgreSQL READ COMMITTED plus explicit locks/constraints is default. Deadlock/serialization retry is bounded and idempotent. SERIALIZABLE is exceptional and test-justified.

## 9. Required PostgreSQL tests
Simultaneous last-unit reservations; high-contention reservation ceiling; Retail/B2B contention; payment-vs-expiry race; duplicate command/idempotency conflict; reverse-order multi-Balance locking; adjustment-vs-reservation lost update; source-to-transit-to-destination transfer; partial receipt discrepancy; pickup with delayed/retried POD; duplicate/out-of-order Outbox; return quarantine; owner/facility isolation; ledger/projection drift; serial uniqueness and double allocation.

Tests use independent PostgreSQL connections. SQLite and mocks do not prove PostgreSQL lock semantics.

## 10. Physical schema gates
Exact PK/FK strategy, unique-null constraint, precision, indexes, partitioning, lot/serial cardinality, owner authorization joins and retention await physical ERD and code/deployment audit. This document is not a migration specification.
