# PinMarket — Procurement Integration Contracts

**Version:** 0.1  
**Status:** Draft for integration review  
**Principle:** Domain commands are invoked through application contracts; no cross-domain direct writes.

## 1. Business Party / Organization

Procurement consumes:
- Organization/BusinessParty identity and active commercial roles.
- Membership, buyer/supplier authority and resource scope.
- Supplier qualification evidence and status where owned by onboarding/compliance.
- Organization suspension/closure events.

Procurement may maintain procurement-specific qualification projections, but must not duplicate legal identity, KYC source records or organization membership. Every buyer/supplier command revalidates current authorization.

## 2. Catalog

Procurement consumes canonical Product/Variant identifiers, controlled sale/purchase units, product attributes and category restrictions. RFQ and PO lines preserve product identity plus a commercial description/specification snapshot. Procurement does not create or mutate Catalog products. A supplier's proposed substitute must be represented as an explicit alternative mapping and buyer-approved deviation, not silently substituted.

## 3. Commerce — Supplier Sales Order

On explicit supplier acceptance of a PO, Procurement emits a versioned event/command contract containing:
- PO ID and accepted PO version;
- buyer and supplier Organization references;
- PO lines, quantities, units, prices and currency snapshots;
- delivery schedules and destination references;
- payment/delivery/quality terms references;
- source quotation/contract references;
- correlation, causation and idempotency identifiers.

Commerce/Seller Order application owns supplier Sales Order creation and lifecycle. It returns the Sales Order ID and acceptance/correlation result. A retry must return the same logical result. Procurement does not write Commerce tables. If the supplier uses an external ERP, an adapter maps external order reference to the same PO and version.

## 4. Inventory — Goods Receipt

Procurement sends expected PO/schedule context to the receiving workflow; it does not command a balance increment. Inventory owns:
- receipt authorization and GoodsReceipt;
- receipt line quantities;
- accepted, quarantined and rejected disposition;
- stock movements, locations and custody state.

Inventory emits receipt facts with receipt ID, PO/schedule/line correlation, quantities by disposition, unit, timestamp, facility and idempotency reference. Procurement updates its reconciliation projection from those facts. Facility arrival, unload or supplier dispatch is not a receipt confirmation.

## 5. Facility Operations

Facility Operations owns appointment, dock, receiving session, physical count/scan work and operational capacity. Procurement supplies expected inbound reference, supplier, PO, schedule, handling constraints and expected quantities. Facility Operations returns arrival, receiving-session and discrepancy events. Inventory remains authoritative for accepted stock and disposition.

## 6. Logistics

Procurement requests delivery execution only for an accepted PO schedule or an authorized supplier fulfillment notice. The contract includes pickup/destination snapshots, packages/handling units where known, cargo attributes, delivery windows, service constraints and party scopes. Logistics owns DeliveryRequest, TransportPlan/Leg, carrier/courier assignment, custody, tracking and POD. A carrier status does not update PO received quantity or Inventory balance.

One schedule may map to multiple transport requests; one transport execution may consolidate compatible consignments. Mapping is explicit and each PO line/consignment remains traceable.

## 7. Pricing

Pricing may calculate buyer-facing resale price or customer charge, but does not own supplier quotation. Procurement owns supplier acquisition terms and evaluation inputs. Landed-cost calculation must use versioned components and source evidence; Pricing/Finance define any downstream margin/tax treatment. A supplier quote must not be treated as a public StoreOffer.

## 8. Finance

Procurement provides PO, contract, award, receipt references, commercial terms and variance context. Finance owns authoritative supplier invoice, accounts payable, buyer/supplier obligations, tax treatment, ledger, credit exposure, payment block/release, settlement and reconciliation.

Three-way matching consumes:
- accepted PO version and lines;
- Inventory-confirmed accepted receipt facts;
- Finance-owned supplier invoice and invoice lines.

Procurement may own a commercial match case and variance workflow, but cannot create ledger entries, alter AP balances, execute payment or maintain a supplier wallet. Invoice/receipt mismatch creates a review/block signal under Finance policy, not an automatic payment.

## 9. Payments

Payments executes authorized payment transactions and refunds under Finance/payment policy. Procurement does not call payment providers directly. A payment command must originate from the authorized Finance/Payments application boundary and carry obligation reference, amount, currency, idempotency key and approval evidence.

## 10. Events and delivery guarantees

Suggested event names:
- PurchaseRequisitionSubmitted / Approved / Rejected
- RFQPublished / RFQClosed
- SupplierQuotationSubmitted / Revised / Expired
- AwardDecisionRecorded
- PurchaseOrderApproved / Sent / Accepted / Rejected / ChangeRequested
- PurchaseOrderAmended
- SupplierSalesOrderLinked
- PurchaseDeliveryScheduleChanged
- SupplierFulfillmentNoticeReceived
- InventoryGoodsReceiptConfirmed
- ReceivingDiscrepancyReported
- PurchaseCommercialDisputeOpened / Resolved
- SupplierReturnAuthorized

Events are versioned and contain event_id, aggregate_id, aggregate_version, occurred_at, recorded_at, actor/organization scope, correlation_id, causation_id and schema_version. Consumers are idempotent. Outbox write is atomic with local aggregate transition. External calls are outside database transactions. Duplicate and out-of-order messages are reconciled without regressing aggregate state.

## 11. External supplier ERP / marketplace adapters

An adapter normalizes external quote, order acknowledgement, shipment notice, invoice reference and status events. It must authenticate the sender, verify signatures where available, protect against replay, deduplicate external event IDs, validate supplier/PO scope, preserve raw safe evidence and map unknown statuses to review rather than guessing. Credentials are secret-managed and scoped per supplier integration. Adapter failure must not create duplicate POs or receipts.

## 12. Contract acceptance scenarios

1. One accepted PO correlates to exactly one logical supplier Sales Order, even after retries.
2. Supplier timeout after PO dispatch remains UNKNOWN until supplier status/reconciliation is checked.
3. Supplier rejection does not silently cancel a different accepted PO.
4. A PO amendment cannot change already received quantities or historical accepted terms.
5. Partial receipts update only corresponding PO lines/schedules and Inventory facts.
6. Facility unload without Inventory receipt does not increment accepted quantity.
7. A carrier DELIVERED event without valid receiving/Inventory confirmation does not mark PO fulfilled.
8. One RFQ split award preserves quantity and supplier-specific commercial snapshots.
9. Competing suppliers cannot access one another's quotation data.
10. Supplier invoice mismatch creates a controlled Finance review/block, not a payment.
11. Repeated receipt events do not duplicate inventory movements or purchase reconciliation.
12. Tenant scope and approval authority are revalidated at command execution.

This contract is a design target. Exact API schemas and event payloads follow ERD, state-machine and implementation reviews.


## Inventory contract reference

Inventory is the sole owner of GoodsReceipt, accepted/quarantined/rejected stock quantities, Balance, Reservation, Movement and disposition. Procurement sends expected PO/schedule references and consumes Inventory receipt events; it must not create a stock balance or treat supplier/carrier dispatch, facility unload or invoice receipt as accepted inventory.

See INVENTORY_INTEGRATION_CONTRACTS.md for the authoritative command/event contract and INVENTORY_DATA_MODEL.md for receipt, discrepancy, ownership and disposition semantics. Procurement remains owner of PO/contract/commercial claim context; Finance remains owner of invoice accounting and AP.
