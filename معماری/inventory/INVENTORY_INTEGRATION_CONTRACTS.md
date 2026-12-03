# PinMarket — Inventory Integration Contracts
**Version:** 0.1 | **Status:** Internal contract draft; no API/code implemented | **Date:** 2026-11-24

## 1. Integration style
PinMarket begins as a Django Modular Monolith. Same-process domains call explicit application-service contracts/DTOs; they do not call their own HTTP API. Versioned REST APIs are for mobile clients, external partners or independently deployed consumers. Cross-domain asynchronous facts use transactional Outbox and idempotent Inbox consumers.

No consumer View, Task or Signal directly mutates Inventory models. Inventory validates actor, owner, location, state, quantity, policy and idempotency.

## 2. Common command envelope
Sensitive commands carry command/request ID, idempotency key and request hash, source domain/reference, authenticated actor or system actor, organization/owner/facility scope, correlation/causation IDs, schema version, timestamps and typed item/unit/quantity/owner/location/source evidence. Inventory independently resolves and authorizes submitted references; an ID alone grants no access.

## 3. Commands
### Availability and reservation
- GetAvailability: informational only; never guarantees stock.
- ReserveStock: atomically reserves requested lines and eligible sources.
- CommitReservation: converts ACTIVE to COMMITTED after verified payment or accepted B2B obligation.
- ReleaseReservation: releases only an eligible pre-handover reservation.
- ExpireReservation: locks and revalidates time/payment/commit state.
- BeginFulfillment: records preparation without reducing on-hand.
- AllocateReservation: binds reserved quantity to location/lot; no second deduction.

### Receipt, movement and delivery
- RegisterExpectedReceipt: correlate expected inbound quantity to PO/transfer/return/source document.
- ConfirmGoodsReceipt: record received, accepted, quarantined and rejected quantities.
- ConfirmStockMovementDispatch / ConfirmStockMovementReceipt: move quantity through IN_TRANSIT.
- ConfirmPickupStockTransfer: post the source-to-IN_TRANSIT stock movement once, correlated with an authorized Logistics Pickup operation; this does not create or own Courier/Carrier custody history.
- ConfirmDeliveryFulfillment: after valid POD/delivery evidence, issue delivered quantity out of transit.
- RegisterReturnArrival: receive return into quarantine/return-pending.
- ApplyDisposition: move inspected quantity to sellable, repair, scrap, supplier return or authorized bucket.

### Governance
- RequestStockAdjustment / ApproveStockAdjustment
- PlaceInventoryHold / ReleaseInventoryHold
- RunInventoryReconciliation
- TransferInventoryOwnership with commercial evidence and effective time

## 4. Domain contract matrix
| Consumer | Contract | Inventory remains owner of |
|---|---|---|
| Catalog | Resolve ProductVariant and SaleUnit identity | InventoryItem and stock |
| Stores/Commerce | Request offer availability and submit authorized source refs | Balance, reservation and ledger |
| B2B Commerce | Reserve accepted wholesale lines; phased supply only by terms | Stock/reservation facts |
| Orders | Reserve before payment; commit after verified payment; release eligible cancellation | Reservation and stock effects |
| Fulfillment Planning | Submit candidate source plan for validation/reservation | Actual allocations and availability |
| Facilities | Confirm receipt, picking/packing evidence and physical readiness | Receipt, movement and stock effects; Logistics owns Courier/Carrier custody |
| Logistics | Correlate Pickup, transit, POD and return arrival | Stock location and disposition |
| Procurement | Register expected receipt and reconcile PO lines | GoodsReceipt and accepted stock |
| Measurement | Validate dimensions and Decimal conversions | Quantity and Balance |
| Finance | Consume stock valuation evidence | Valuation policy, journal and accounting ledger |

## 5. Reservation semantics
Retail V1: All-or-Nothing across required source Balances. B2B: partial/phased only where accepted order/contract and schedule explicitly permit.

Payment success calls CommitReservation; it does not consume physical stock. Picking/packing does not decrease on-hand. Confirmed Pickup moves source quantity to IN_TRANSIT and fulfills the reservation to transit. Valid POD/delivery confirmation issues delivered quantity out of transit. Failed delivery or cancellation after Pickup does not automatically make stock sellable.

ACTIVE may expire. COMMITTED/FULFILLING does not silently expire. Payment callback and expiry worker lock the same Reservation and revalidate state. This follows LOG-194–200 and supersedes older “no reservation in V1” prose.

## 6. Events
Proposed versioned events:
- inventory.reservation.created / committed / released / expired / fulfilled_to_transit
- inventory.stock.received / moved / issued / delivered / adjusted / held / disposition_completed
- inventory.ownership.transferred
- inventory.discrepancy.detected
- inventory.reconciliation.completed

Events carry event ID, aggregate ID/version, schema version, occurred/recorded time, actor/organization scope, correlation/causation IDs and source reference. Minimize customer/supplier PII.

## 7. Delivery and errors
Outbox is atomic with local state; delivery is at-least-once. Consumers deduplicate and make effects idempotent. Unknown external outcomes remain UNKNOWN until reconciled. Retry uses the same idempotency key and request hash.

Error codes: INSUFFICIENT_STOCK, RESERVATION_EXPIRED, RESERVATION_ALREADY_COMMITTED, RESERVATION_ALREADY_RELEASED, INVALID_OWNER, INVALID_LOCATION, SOURCE_NOT_AUTHORIZED, ALLOCATION_CONFLICT, STOCK_MOVEMENT_CONFLICT, INVALID_STOCK_STATE, IDEMPOTENCY_CONFLICT, CONCURRENT_MODIFICATION, APPROVAL_REQUIRED, PERMISSION_DENIED, DEPENDENCY_UNAVAILABLE, MANUAL_REVIEW_REQUIRED.

## 8. Authorization and API exposure
Authorize actor + action + owner + location/facility + source resource on every command. Facility Operator is not automatically InventoryOwner. Seller is not automatically stock owner. Customer API exposes offer-level purchasability only. Carrier/Courier sees assigned consignment data, not unrelated inventory. Finance receives required valuation evidence only.

Internal commands are Python service contracts. A future public API may use /api/v1/ for mobile/partner clients; internal service contracts are not automatically HTTP endpoints. Exact schemas, scopes, rate limits and OpenAPI are a later freeze task.


## 9. Normative Logistics handoff boundary (LOG-252–LOG-256)

This section resolves the distinction between inventory effects and physical transport custody.

### Ownership
- Facilities owns physical receiving, inspection, picking, packing, staging and the evidence that those tasks occurred.
- Inventory owns stock authorization, Reservation/Allocation, Balance, StockTransaction/Ledger, the source-to-IN_TRANSIT quantity movement, and final issue from transit.
- Logistics owns the transport package/consignment, Mission, DispatchAssignment, physical Courier/Carrier custody chain, route, delivery attempts and POD.
- Inventory may retain a reference to a Logistics pickup operation as source evidence; it does not own or maintain the Courier/Carrier custody history.

### Pickup command
The Logistics application service orchestrates Pickup. It verifies package/consignment, active assignment, courier/vehicle eligibility, origin, reservation/allocation, quantities and idempotency, then requests Inventory `ConfirmPickupStockTransfer`.

Inventory atomically moves the confirmed quantity from the source InventoryLocation to virtual IN_TRANSIT and writes StockTransaction/Ledger/Outbox. It returns a durable stock-operation reference. Logistics records the physical Courier/Carrier custody handover in its own aggregate only after reconciling this result with the physical handoff evidence.

If the Inventory response times out, the outcome is UNKNOWN: Logistics must not release the consignment, create another active pickup, or mark the handover failed. Retry with the same idempotency key and reconcile by operation reference. If the physical handover occurred but Inventory cannot confirm it, create a high-priority custody/inventory exception; never silently restore sellable stock.

### Delivery/POD command
Logistics owns POD verification. After valid per-Consignment POD, it sends Inventory `ConfirmDeliveryFulfillment` with delivered quantity, SaleUnit, POD reference and idempotency key. Inventory issues only the delivered quantity out of IN_TRANSIT. Undelivered quantity remains in transit or enters an explicit return/exception path.

Physical delivery fact and Inventory posting status are separate facts. A verified POD must not be discarded because Inventory is temporarily unavailable; Logistics records delivery as verified and tracks inventory posting as PENDING/CONFIRMED/EXCEPTION until reconciled. Orders receives the verified delivery outcome through its own projection contract.

### Partial delivery and return
For partial delivery, delivered quantity is issued out of transit; the remainder remains accounted for in transit until a controlled return, redelivery or exception resolution. A return creates a separate RETURN DeliveryRequest. Physical return arrival is recorded by Facilities; Inventory registers returned quantity in RETURN_PENDING/QUARANTINE and controls disposition. No automatic sellable restock occurs.

### Cross-domain reliability
Commands use stable operation IDs, idempotency key + request hash, correlation/causation references and versioned payloads. Outbox/Inbox delivery is at-least-once. Unknown outcomes are reconciled, not guessed. No shared cross-domain database transaction is assumed.
