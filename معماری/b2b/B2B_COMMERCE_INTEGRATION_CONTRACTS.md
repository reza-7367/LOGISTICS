# PinMarket — B2B Commerce Integration Contracts
Version 0.1 | Draft

## Business Party / Organizations
Consume Organization identity, buyer/supplier roles, memberships, branches, authorized representatives, approval authority and suspension events. Do not duplicate legal identity or membership. Revalidate authority on every command.

## Catalog
Consume canonical Product/Variant, category, attributes, trade units/packages and publication eligibility. SellerOffer references Catalog identity. Substitution is explicit and buyer-approved. Catalog changes do not rewrite accepted snapshots.

## Inventory
Request availability/reservation through Inventory application contracts. Inventory owns stock, reservations, allocations, movements, receipt and disposition. Offer availability is a commercial assertion, never a parallel stock ledger. Multiple offers against shared stock must reserve atomically.

## Pricing
Send buyer/seller scope, offer revision, Product/Variant, quantity/unit, destination, contract reference and time. Pricing returns a versioned quote with currency, line amounts, tiers, discounts/charges, validity, policy revision and source. Persist accepted quote snapshot.

## Procurement and supplier Sales Order
Direct trade does not require a PO by default. Procurement-supported trade sends accepted PO/version and commercial snapshots through an explicit adapter to Commerce. PO and direct Buyer Order remain separate initiating documents. A retry must return the same logical supplier Sales Order.

## Seller acceptance
Direct trade requires an explicit supplier-scoped acceptance command. Acceptance, rejection, change request and timeout/UNKNOWN are distinct. Timeout is not acceptance or rejection.

## Logistics and Facility
Supply accepted order/PO lines, delivery allocations, pickup/destination, cargo, handling constraints and windows. Logistics owns DeliveryRequest, Package/Consignment, TransportPlan, carrier/courier assignment, custody, tracking and POD. Facility Operations owns appointment/dock/physical receiving work. Carrier DELIVERED or unload alone is not accepted inventory receipt.

## Inventory receipt
Inventory emits authoritative receipt facts correlated to order/PO line and schedule: received, accepted, quarantined and rejected quantities, unit, facility and time. B2B updates projections only.

## Finance and Payments
B2B provides accepted price/terms and order/delivery/receipt references. Finance owns invoice, AP/AR, credit exposure, obligations, ledger, tax, reconciliation and settlement. Payments executes authorized transactions. No invoice, order acceptance or delivery status alone authorizes payment.

## Events
Suggested events: B2BSellerOfferPublished/Revised/Paused, B2BPriceQuoteCreated/Expired, B2BTradeOrderSubmitted, B2BSellerOrderAccepted/Rejected/ChangeRequested, B2BSellerOrderCreated, B2BOrderAmended, B2BDeliveryAllocationChanged, B2BInventoryReceiptConfirmed, B2BOrderDisputed/Closed.

Events include event_id, aggregate_id/version, occurred_at, recorded_at, actor and organization scope, correlation_id, causation_id and schema_version. Use transactional Outbox/Inbox, idempotent consumers and reconciliation for duplicate/out-of-order delivery. External calls occur outside database transactions.

## Acceptance scenarios
1. One Product may have B2C and B2B offers without duplicate Catalog identity.
2. Multiple offers against shared stock cannot oversell.
3. Price changes do not alter accepted snapshots.
4. Supplier cannot accept another supplier's order.
5. One seller rejection does not cancel sibling orders.
6. PO retry cannot create duplicate supplier Sales Orders.
7. Direct trade does not accidentally create a formal PO.
8. PO and Sales Order are not one shared record.
9. Multi-destination quantities reconcile to accepted lines.
10. Carrier delivery without Inventory receipt does not accept stock.
11. Suppliers cannot see competitor quotes or unauthorized customer prices.
12. Branch user cannot exceed purchasing authority.
13. Duplicate/out-of-order events do not regress state or duplicate side effects.
14. Existing B2C lifecycle and history remain unchanged.


## Inventory reservation and multi-source fulfillment addendum

B2B submits accepted order-line references, ProductVariant, SaleUnit, quantity, owner/source constraints, delivery schedule, accepted terms reference and idempotency key to Inventory. Inventory revalidates authorization and current Balance under deterministic locks.

- Seller availability assertions are advisory only.
- Inventory reservation is the authoritative stock commitment.
- Partial/phase reservation is allowed only where accepted contract/order and schedule explicitly authorize it.
- A short source triggers controlled re-planning or exception; it must not silently change seller, title, price or accepted terms.
- Pickup moves quantity to IN_TRANSIT; valid POD closes delivered quantity; return arrival and sellable disposition are separate.
- B2B consumes Inventory events as projections and never writes stock counters.
