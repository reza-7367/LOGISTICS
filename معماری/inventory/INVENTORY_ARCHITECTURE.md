# PinMarket — Inventory Architecture
**Version:** 0.1 | **Status:** Design baseline; implementation not started | **Date:** 2026-11-24

## 1. Purpose and scope
Inventory is the independent bounded context that owns authoritative operational stock facts: InventoryItem, owner/location-scoped balances, reservation, allocation, receipt, movement, issue, hold, disposition and reconciliation. It serves B2C, B2B, Procurement, Facilities and Logistics through explicit contracts.

This is a target design, not a claim that these models or workflows exist in code. It does not authorize schema, data or deployment changes.

## 2. Normative principles
1. PinMarket starts as a Django Modular Monolith; Inventory is a distinct domain, not a microservice.
2. Catalog owns product identity/revisions; Commerce owns offers and commercial terms; Inventory owns stock facts and stock-control operations.
3. ProductVariant remains the canonical sellable Catalog identity and has exactly one SaleUnit. Do not add a duplicate SellableUnit identity in V1.
4. Seller, InventoryOwner, FacilityOwner, FacilityOperator, Tenant and physical Custodian are distinct.
5. Balance is the current operational projection; immutable StockTransaction/Ledger entries explain every stock change.
6. Every stock change has a source document, actor/system actor, quantity/unit, timestamp, reason and idempotency/correlation reference.
7. Offers and seller availability assertions are not authoritative stock.
8. No domain other than Inventory writes Inventory Balance or Stock Ledger.
9. Physical custody, legal title and accounting valuation are different facts. Inventory records an owner reference supported by commercial evidence; Finance owns valuation and accounting truth.
10. History is corrected with compensating transactions, never by editing/deleting prior ledger entries.

## 3. Domain ownership
| Domain | Owns | Does not own |
|---|---|---|
| Catalog | Product, ProductModel, ProductVariant, revisions, attributes, SaleUnit reference | Seller price, stock |
| Stores/Commerce | StoreProduct, StoreOffer, seller terms, price | Stock ledger/balance |
| B2B Commerce | B2BSellerOffer, MOQ, tiers, trade orders and terms | Stock balance/receipt |
| Measurement | Units, dimensions, revisioned compatible conversions | Inventory balance |
| Inventory | InventoryItem, owner/location references, Balance, Reservation, Allocation, Ledger, Movement, Receipt, Hold, Disposition | Catalog identity, offer price, transport mission, general ledger |
| Facilities | Facility layout, physical receiving, picking, packing, staging and evidence | Stock balance/ledger |
| Fulfillment Planning | Source selection, plan, source allocation plan and replanning | Stock balance/reservation ledger |
| Logistics | DeliveryRequest, Package/Consignment, Mission, Dispatch, carrier/courier custody chain, tracking and POD | Stock balance or legal title |
| Procurement | Requisition, RFQ, quotation, contract, PO and commercial claim | Goods receipt and stock ledger |
| Finance | Valuation/accounting, AP/AR, obligations, ledger and settlement | Physical stock quantity |
| Payments | Payment execution, attempts, callbacks and refunds | Stock ownership/accounting ledger |

This refines accepted LOG-026 and LOG-193–202.

## 4. Core conceptual relationships
ProductVariant is the canonical sellable item identity. Its SaleUnit is the quantity dimension. StoreProduct and StoreOffer are Commerce relationships; B2BSellerOffer is a B2B commercial offer. None owns stock quantity.

InventoryItem references ProductVariant and carries inventory tracking policy. V1 default is one logical InventoryItem per Variant; a different cardinality requires an explicit rationale. One InventoryItem can have many InventoryBalances across owners, locations, lots and stock buckets.

CommercialPackage is a positive, dimension-compatible Decimal conversion into Variant SaleUnit. It is not a MeasurementUnit and does not create a second Catalog identity.

## 5. Owner, location, facility and custody
InventoryOwner identifies the party whose stock is recorded as owned under the applicable commercial evidence. It is not inferred from seller identity or warehouse operator.

InventoryLocation is an inventory stock-control location/bin/virtual bucket. Facility and FacilityLocation are Facilities-owned physical/operational identities. Their mapping to InventoryLocation is explicit and validated.

Examples:
- Store-owned stock held at a PinMarket-operated facility.
- PinMarket-owned stock held by a third-party warehouse.
- Supplier-owned consignment stock physically held by PinMarket.
- Multiple owners using one shared facility with separate access and reporting.

A virtual IN_TRANSIT location records stock in transport. Dispatch does not automatically transfer legal title. Ownership transfer requires an evidenced commercial event and paired ledger effects. Logistics owns the courier/carrier custody chain; Inventory records stock location/availability effects and correlates to custody evidence.

## 6. Balance and availability
Proposed Balance key: InventoryItem + InventoryOwner + InventoryLocation + Lot (where applicable) + StockBucket/condition.

Proposed quantities: on_hand_qty, reserved_qty, held_qty, version, updated_at.

For an eligible SELLABLE balance:
available_qty = on_hand_qty - reserved_qty - held_qty.

All quantities are Decimal and non-negative. reserved + held cannot exceed on_hand. Allocation is a breakdown of Reservation and is not deducted twice. QUARANTINE, DAMAGED and RETURN_PENDING are non-sellable buckets. held_qty is a blocking overlay for otherwise eligible stock; it must not double-count stock already moved to QUARANTINE. IN_TRANSIT is primarily a virtual location, not a sellable condition.

Exact precision, nullable uniqueness and indexes require physical ERD and target PostgreSQL verification.

## 7. Reservation, Pickup and final delivery
Reservation is a commitment, not a physical movement:
- ACTIVE: temporary pre-payment hold with TTL.
- COMMITTED: verified payment or approved B2B obligation; still unavailable.
- FULFILLING: picking/packing; still unavailable.
- FULFILLED_TO_TRANSIT: confirmed physical handover; source stock moves to IN_TRANSIT.
- RELEASED: eligible release before physical handover.
- EXPIRED: only ACTIVE may expire after locking and payment-state revalidation.
- EXCEPTION: unresolved shortage, damage or discrepancy.

At Pickup, source on-hand decreases and IN_TRANSIT on-hand increases. Stock is not yet delivered or available for resale. After valid POD/delivery confirmation, Inventory issues the delivered quantity out of transit. This two-stage interpretation preserves LOG-198–200.

LOG-194 is the accepted B2C baseline: reserve before payment with TTL and revalidate payment state before expiry release. Older “no reservation in V1” statements in Catalog/Commerce are superseded for the target design.

Retail V1 uses All-or-Nothing multi-line/multi-source reservation. B2B partial/phased supply is allowed only where accepted commercial terms and schedule explicitly permit it.

## 8. Receiving, fulfillment and returns
Facilities owns physical receiving, inspection, picking, packing, staging and handling evidence. Facility arrival/unload is not Inventory receipt. Inventory records received, accepted, quarantined and rejected quantities from a valid source document.

Picking/packing does not make stock available and is not courier handover. Pickup moves stock to IN_TRANSIT. Return arrival defaults to RETURN_PENDING/QUARANTINE; inspection and explicit disposition are required before stock becomes SELLABLE. Cross-Dock may operate without creating sellable inventory but still needs quantity mapping and custody evidence.

## 9. Concurrency and security
Sensitive commands authenticate and authorize actor, owner, location, source and action; validate idempotency; begin a transaction; lock affected aggregates and Balance rows in deterministic order; re-read state; apply changes; write Balance, Ledger and Outbox atomically; then commit.

PostgreSQL row locks, unique/check constraints and bounded retry are required. READ COMMITTED plus explicit locking is the default; SERIALIZABLE is exceptional. Outbox is at-least-once and consumers deduplicate through Inbox/idempotent effects.

Knowing an ID is not authorization. Owner users see only authorized stock; facility operators see physical work within facility scope; customers see offer-level purchasability, not competitors' exact stock; Finance receives evidence but owns accounting.

## 10. Open gates
Legal title, consignment transfer point, Incoterms, tax and contract enforceability require valid contracts and jurisdictional review. Lot/serial/expiry requirements depend on product category and operations. Exact physical schema, authorization joins, event payloads and retention remain gated by ERD, code audit and tests.

## 11. Companion documents
- INVENTORY_DATA_MODEL.md
- INVENTORY_INTEGRATION_CONTRACTS.md
- INVENTORY_DECISION_LOG.md
- INVENTORY_ROADMAP.md
- INVENTORY_MIGRATION_AND_IMPLEMENTATION_PLAN.md
- LOGISTICS_ARCHITECTURE.md / LOGISTICS_DECISION_LOG.md
- CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md
- B2B_COMMERCE_ARCHITECTURE.md
- PROCUREMENT_ARCHITECTURE.md
