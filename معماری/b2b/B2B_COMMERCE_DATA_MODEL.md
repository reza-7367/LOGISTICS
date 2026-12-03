# PinMarket — B2B Commerce Logical Data Model
Version 0.1 | Draft | Physical ERD pending

## Organization and relationships
- B2BMarketProfile: Organization marketplace profile, categories, regions and publication state.
- BuyerSupplierRelationship: buyer/supplier pair, status, approved categories and relationship scope.
- BuyerSupplierRelationshipEvent: immutable approval, suspension and change history.
- BuyerProcurementAuthorityRef: reference to Organization-owned authority policy.

Legal identity and membership remain owned by Business Party/Organizations.

## Seller Offer
- B2BSellerOffer: seller Organization, Product/Variant, offer type, status, validity, visibility, pricing policy, terms and service scope.
- B2BSellerOfferRevision: immutable material commercial revision.
- B2BOfferQuantityRule: MOQ, maximum, order multiple, tier eligibility and unit.
- B2BOfferAvailability: time-bound seller capacity assertion, not authoritative stock.
- B2BOfferDeliveryTerm and B2BOfferPaymentTerm: delivery/payment conditions.
- B2BOfferBuyerEligibility: public, qualified, relationship-only or customer-specific visibility.
- B2BOfferDocument: private specification/certificate references.

B2B SellerOffer is distinct from B2C StoreOffer. Both may reference the same Catalog identity and Inventory resources.

## Price and quote
- B2BPricePolicy and B2BPriceTier: versioned pricing method and quantity intervals.
- B2BCustomerPriceAgreement: buyer-specific agreement reference and validity.
- B2BPriceQuote: calculated buyer/offer/quantity/destination/time quote.
- B2BPriceQuoteLine and B2BPriceComponent: unit price, tier, discounts, freight, handling and other classified amounts.
- B2BPriceSnapshot: immutable accepted calculation.

Currency and money representation are explicit; never use float. Retain quote validity, policy revision and source.

## Direct trade
- B2BTradeCart and B2BTradeCartLine: editable buyer selection.
- B2BOrderGroup: optional multi-seller checkout envelope; not a seller commitment.
- B2BBuyerOrder and B2BBuyerOrderLine: buyer-side commercial order and immutable line snapshot.
- B2BSellerOrder and B2BSellerOrderLine: supplier-owned acceptance/execution commitment.
- B2BOrderAcceptance: explicit accept/reject/change response.
- B2BOrderAmendment: versioned proposed delta and counterparty response.
- B2BOrderEvent: lifecycle/audit history.
- B2BOrderExternalReference: supplier ERP/integration correlation.

Formal PurchaseOrder remains a separate Procurement aggregate and may correlate to a supplier Sales Order.

## Delivery and organization scopes
- B2BDeliveryAllocation: order-line quantity assigned to destination and schedule.
- B2BDeliveryScheduleRef: reference to Procurement or Logistics schedule.
- B2BConsolidationRef: Logistics Manifest/Handling Unit/Cross-Dock reference.
- B2BFreightAllocationSnapshot: auditable shared freight allocation.
- Organization-owned references identify legal buyer, requesting branch, purchasing unit, authority, budget/cost center, destination Facility and receiving custodian.

## Finance references
- B2BPaymentTermsSnapshot: accepted due dates/milestones.
- B2BCreditEligibilityRef: Finance-owned eligibility decision.
- B2BObligationRef: Finance-owned payable/receivable.
- B2BPaymentRef: Payments-owned transaction.

No B2B model owns a mutable credit balance, wallet, supplier payable or ledger.

## Draft state machines
SellerOffer: DRAFT → PENDING_REVIEW → ACTIVE → PAUSED/EXPIRED/WITHDRAWN.
Buyer Order: DRAFT → SUBMITTED → PENDING_SELLER_RESPONSE → ACCEPTED/REJECTED/CHANGE_REQUESTED/EXPIRED; accepted orders may be PARTIALLY_FULFILLED → FULFILLED/CLOSED.
Seller Order: CREATED_FROM_ACCEPTANCE → CONFIRMED → PROCESSING → READY_FOR_DISPATCH → PARTIALLY_FULFILLED → FULFILLED/CLOSED.
Order Group: OPEN → SUBMITTED → PARTIALLY_ACCEPTED/ACCEPTED/PARTIALLY_REJECTED/CLOSED. Group state is a projection, not a child-state override.

## Invariants
1. Product identity is not a seller offer.
2. B2B SellerOffer and B2C StoreOffer are distinct.
3. Offers do not own stock or movements.
4. Accepted prices and terms are immutable snapshots.
5. Buyer Order, PO and supplier Sales Order are distinct.
6. Buyer and seller commitments have independent states.
7. One multi-seller group may contain independent seller commitments.
8. One seller's rejection does not cancel sibling orders.
9. Ordered, accepted, scheduled, shipped, received and accepted-stock quantities differ.
10. Requester, buyer, budget owner and destination are distinct scopes.
11. Finance owns credit and obligations; Payments owns transactions.
12. Logistics owns transport/custody; Inventory owns receipt and stock.
13. All commercial visibility is organization/resource scoped.
14. Retries cannot duplicate orders, acceptance, reservations, receipts or obligations.
15. Existing B2C order history and lifecycle remain unchanged.

Physical keys, cardinalities, tenant constraints and shared-infrastructure mappings require ERD and code reconciliation.


## Inventory references and quantity commitments

B2BSellerOffer references Catalog ProductVariant and commercial terms; it does not own InventoryItem, Balance or Ledger. A B2B order line carries ordered/accepted/scheduled/fulfilled quantities and SaleUnit snapshots. Its Inventory Reservation/Allocation references are external domain references, not duplicated stock counters.

B2B may have multiple Inventory source allocations and phased schedules. Reservation timing, owner/location authorization and available quantity are validated by Inventory. Total reserved/fulfilled quantities must reconcile to accepted commercial line quantities and cannot exceed the order commitment. Partial supply is a contract/policy decision, not an automatic fallback when a source is short.

A B2B buyer sees only offer/contract availability and its own commitments, not other owners' exact stock or warehouse balances.
