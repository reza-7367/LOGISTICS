# PinMarket — Inventory Decision Log
**Version:** 0.1 | **Status:** Consolidated discussion record; proposals pending design freeze | **Date:** 2026-11-24

## 1. Status and precedence
- **Accepted (cross-domain):** already accepted in the existing Logistics Decision Log and normative.
- **Proposed:** design direction discussed but not frozen as physical schema/implementation.
- **Superseded:** older wording replaced by a later accepted decision; historical text is retained.
- **Open:** requires legal/contract evidence, code audit, ERD or benchmark.

The conversational INV identifiers were provisional. Where earlier discussion established only a thematic range, this log preserves the range rather than fabricating an individual decision history. Nothing here authorizes code, migration, production data mutation or deployment.

## 2. Existing accepted decisions
| ID | Accepted rule | Source |
|---|---|---|
| LOG-026 | Inventory is independent; Catalog owns identity, Commerce owns offers, Inventory owns stock, Logistics owns transport/custody | LOGISTICS_DECISION_LOG.md |
| LOG-193 | Inventory is stock source of truth; Product.stock is legacy until controlled cutover | LOGISTICS_DECISION_LOG.md |
| LOG-194 | B2C pre-payment reservation with TTL and payment-state revalidation before expiry release | LOGISTICS_DECISION_LOG.md |
| LOG-195 | Multi-line B2C reservation is All-or-Nothing | LOGISTICS_DECISION_LOG.md |
| LOG-196–197 | Inventory Reservation/Allocation differs from Orders OrderLine-to-Package allocation | LOGISTICS_DECISION_LOG.md |
| LOG-198–200 | Pickup requires Inventory custody-transfer confirmation; transit stock remains accounted; final delivery issue follows valid POD | LOGISTICS_DECISION_LOG.md |
| LOG-201 | Return receipt enters quarantine; inspection/disposition is required before sellable | LOGISTICS_DECISION_LOG.md |
| LOG-202 | No permanent dual-write between Product.stock and Inventory Balance | LOGISTICS_DECISION_LOG.md |
| LOG-238–251 | Facility owner/operator/tenant/custodian distinct; explicit FacilityLocation mapping, shared-facility isolation and no direct domain writes | LOGISTICS_DECISION_LOG.md |

## 3. Foundational design range — INV-001 to INV-024
| Range | Design subject | Status |
|---|---|---|
| INV-001–004 | Inventory bounded context; Catalog/Commerce/Inventory separation; Product identity vs offer vs stock; modular-monolith boundary | Proposed |
| INV-005–008 | InventoryOwner, InventoryLocation, Facility/Custodian distinction; multidimensional Balance; Balance as projection | Proposed |
| INV-009–012 | Decimal quantities and Measurement authority; available/reserved/held semantics; non-negative stock; no double-counted Allocation | Proposed |
| INV-013–016 | StockTransaction and immutable StockLedger; source evidence/idempotency; virtual transit location; ownership vs custody | Proposed |
| INV-017–020 | Receiving/disposition; approved adjustments; reconciliation; return quarantine | Proposed |
| INV-021–024 | Lot/Batch, expiry/FEFO/FIFO, serial tracking and history retention/deactivation | Proposed |

## 4. Integration/API range — INV-025 to INV-039
| Range | Design subject | Status |
|---|---|---|
| INV-025–029 | Internal command/query contracts, Modular Monolith service calls, public API only for external/mobile clients, common command envelope | Proposed |
| INV-030–034 | Orders/B2B/Facilities/Logistics/Procurement/Finance integration and command ownership | Proposed |
| INV-035–039 | Outbox/Inbox, event versioning, idempotency, authorization scopes and error contract | Proposed |

## 5. Operational workflow range — INV-040 to INV-050
| Range | Design subject | Status |
|---|---|---|
| INV-040–042 | Store, wholesaler and PinMarket central warehouse use one Inventory engine with role/capability-specific workflows | Proposed |
| INV-043–045 | Receiving, QA, picking, packing, staging and handover are separate from reservation/movement | Proposed |
| INV-046–048 | Inter-warehouse transfer through IN_TRANSIT; discrepancy traceability; return receipt and disposition | Proposed |
| INV-049–050 | Operational exceptions, role-scoped panels and stock invariants | Proposed |

## 6. Fulfillment Planning and sourcing — INV-051 to INV-065
| Range | Design subject | Status |
|---|---|---|
| INV-051–054 | FulfillmentPlan/version/group/source/source allocation are planning concepts, not Inventory Balance or Order ownership | Proposed |
| INV-055–058 | Seller differs from fulfillment source; source authorization is explicit; substitution cannot silently change seller, price or title | Proposed |
| INV-059–062 | Hard constraints before optimization; single/multiple sources; replan if reservation fails | Proposed |
| INV-063–065 | FulfillmentGroup, Package and DeliveryRequest are distinct; direct, consolidated and hub strategies are phased | Proposed |

Fulfillment Planning is a conceptual bounded subdomain; a separate Django app is not approved by this log.

## 7. Multi-owner, multi-warehouse and traceability — INV-066 to INV-091
The discussion covered these topics within this provisional range; exact one-to-one numbering was not preserved and is not fabricated.

| Topic | Design direction | Status |
|---|---|---|
| Owner and seller | Seller, InventoryOwner, title holder and custodian are not assumed identical | Proposed |
| Shared facilities | Multiple owners may share a Facility with owner/tenant isolation | Proposed; consistent with LOG-250 |
| Third-party warehouses | Owner may store stock at a 3PL without transferring ownership | Proposed |
| Consignment | Supplier may retain title while PinMarket has custody; sale/title timing follows contract | Proposed |
| Cross-owner sourcing | Offer may use another owner's stock only with explicit commercial authorization | Proposed |
| Ownership transfer | Source document, effective time and paired ledger effects; never direct owner_id rewrite | Proposed |
| In-transit ownership | Dispatch does not automatically change title | Proposed |
| Access/reporting | Owner/facility/role scopes are separate; customers do not see competitor stock | Proposed |
| Lot/expiry/serial/quality | Traceability and disposition are item/category policy-controlled | Proposed |

Legal title, consignment, Incoterms, tax and valuation remain subject to valid contracts and jurisdictional review.

## 8. Concurrency and integrity — INV-092 to INV-106
| ID | Design direction | Status |
|---|---|---|
| INV-092 | Sensitive Inventory mutations execute in database transactions | Proposed |
| INV-093 | Reservation uses PostgreSQL row-level locking and revalidation under lock | Proposed |
| INV-094 | Multi-row operations use deterministic lock ordering | Proposed |
| INV-095 | Retail multi-source reservation is All-or-Nothing | Proposed; aligns LOG-195 |
| INV-096 | B2B partial/phased reservation requires accepted terms and schedule | Proposed |
| INV-097 | Payment commit and expiry lock/revalidate the same Reservation | Proposed |
| INV-098 | Seller cannot directly overwrite authoritative Balance | Proposed |
| INV-099 | Sensitive commands use idempotency key and request hash | Proposed |
| INV-100 | Balance, Ledger and Outbox commit atomically | Proposed |
| INV-101 | Consumers use Inbox/deduplication for at-least-once events | Proposed |
| INV-102 | System and physical reconciliation are distinct | Proposed |
| INV-103 | Critical numeric/uniqueness rules enforced in PostgreSQL where possible | Proposed |
| INV-104 | Concurrency tests use independent PostgreSQL connections | Proposed |
| INV-105 | Deadlock/serialization retry is bounded and idempotent | Proposed |
| INV-106 | After Pickup, ordinary cancellation/release/restock is forbidden; recovery/return is required | Accepted principle in LOG-025/198–201; detailed effects Proposed |

## 9. Catalog, Offer and Inventory — INV-107 to INV-120
| ID | Design direction | Status |
|---|---|---|
| INV-107 | Product identity is separate from inventory identity | Proposed; consistent with LOG-026 |
| INV-108 | ProductVariant remains canonical sellable identity; no duplicate SellableUnit in V1 | Proposed reconciliation with Catalog baseline |
| INV-109 | StoreOffer/B2BSellerOffer are commercial offers, not stock ledgers | Proposed; consistent with B2B baseline |
| INV-110 | InventoryItem is tracking identity linked to ProductVariant | Proposed |
| INV-111 | InventoryBalance is operational quantity projection | Proposed |
| INV-112 | Seller and InventoryOwner are independent | Proposed; consistent with LOG-238 |
| INV-113 | Offer/source authorization is explicit and contract-backed | Proposed |
| INV-114 | One offer may be fulfilled from multiple authorized sources | Proposed |
| INV-115 | One inventory source may serve multiple authorized offers, subject to atomic reservation | Proposed |
| INV-116 | SaleUnit differs from selling package; Measurement owns conversions | Proposed; consistent with Catalog blueprint |
| INV-117 | Order snapshots/history survive Product/Offer deactivation or deletion | Proposed; existing retention gates remain binding |
| INV-118 | Product.stock migration is staged and provenance-preserving | Accepted principle in LOG-193 |
| INV-119 | Only one writable stock source exists during migration/cutover | Accepted principle in LOG-202 |
| INV-120 | Fulfillment Planning selects sources; Inventory validates and reserves them | Proposed |

## 10. Precedence and conflict resolution
1. LOG-026 and LOG-193–202 are the accepted Inventory boundary and lifecycle decisions.
2. LOG-194 supersedes older “no reservation in V1” statements in Architecture Decision Queue and older Catalog/Commerce blueprint/migration prose.
3. Inventory is not Commerce-owned. StoreProduct and offers remain Commerce-owned; InventoryItem, Balance, Reservation, Allocation, Ledger, Movement, Receipt and Disposition are Inventory-owned.
4. ProductVariant remains the sellable Catalog identity with one SaleUnit. No duplicate SellableUnit in V1.
5. Pickup moves source quantity to IN_TRANSIT; valid POD issues delivered quantity out of transit. This reconciles LOG-198–200.
6. New INV design items remain Proposed until ERD, legacy code audit, contract review and acceptance tests complete.

Do not rewrite accepted LOG decisions. Any future supersession requires a versioned decision with rationale, migration impact and affected documents.
