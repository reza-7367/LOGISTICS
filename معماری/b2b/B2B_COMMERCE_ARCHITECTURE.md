# PinMarket — B2B Commerce Architecture
Version 0.1 | Logical architecture baseline | Implementation pending

## Purpose
B2B Commerce is the business-to-business marketplace and transaction capability. It supports direct wholesale trade and formal procurement-supported trade. Procurement is the buyer-side sourcing and purchasing workflow, not the entire B2B marketplace.

## Two entry paths
Direct Trade: Buyer Organization → Marketplace → Seller Offer → Price/Quantity → Buyer Order → Seller Acceptance → Seller Sales Order → Delivery/Receipt → Finance/Payment.

Procurement-supported Trade: Requisition → Approval → RFQ/Contract/Direct Sourcing → Supplier Quotation → Evaluation/Negotiation → Award → Purchase Order → Supplier Acceptance → Supplier Sales Order → Delivery/Receipt → Reconciliation.

Both paths use shared Catalog, Business Party, Inventory, Logistics, Finance and Payments capabilities, but do not collapse into one ambiguous lifecycle.

## Compatibility with current B2C
The existing Catalog/Commerce blueprint describes StoreProduct, StoreOffer, CommercialPackage, Order, VendorOrder and OrderItem. It is a B2C foundation with Store-scoped offers, one parent checkout and one VendorOrder per Store. It does not by itself cover organization-to-organization trade, MOQ, wholesale tiers, formal PO, supplier acceptance, partial delivery or multi-destination delivery.

Do not force B2B into VendorOrder, rename VendorOrder to SalesOrder, or rewrite B2C history. Reuse shared capabilities only through explicit contracts and proven invariants.

## Parties, product and offers
Buyer and Supplier are separately authorized commercial roles of BusinessParty/Organization, not separate legal identities or login accounts. One Organization may act in both roles.

Catalog Product/Variant identifies the item. B2B SellerOffer describes how a supplier offers it to business buyers. B2C StoreOffer remains distinct. One product may have retail and wholesale offers. Offers own commercial availability, quantity rules, price policy references, validity and terms; they do not own stock. Inventory owns physical and available stock, reservations, allocations and movements. Seller availability/capacity assertions are not authoritative stock.

## Wholesale pricing
Support quantity tiers, buyer-specific agreements, contract rates, negotiated quotations and authorized promotions. Pricing returns a versioned PriceQuote with currency, line amounts, tiers, discounts/charges, validity, policy revision and source. Accepted order lines preserve immutable price and terms snapshots. Landed-cost evaluation is distinct from customer selling price. Tax and cost allocation require jurisdiction-specific policy.

## Order separation
Distinguish Trade Cart, optional Order Group, Buyer Order, Procurement Purchase Order and supplier Sales Order. Buyer and seller commitments are separate records with reciprocal references and independent state ownership. A PO is not a Sales Order. A multi-supplier checkout may be one user experience, but each seller commitment has independent acceptance, price, fulfillment, cancellation and dispute. Failure of one seller does not automatically cancel siblings.

## Organization and destinations
Support centralized purchasing, centralized buying with multi-destination delivery, and branch-level requisitions under central policy. Keep legal buyer, requesting branch, purchasing unit, authorized buyer, budget/cost center, delivery destination and receiving custodian distinct.

## Credit and payment
Finance owns credit limit, exposure, AP/AR, obligations and ledger. Procurement/Commerce capture agreed terms. Payments executes authorized transactions. A payment due date is not a payment transaction. Platform-funded credit, financing, escrow or custody of funds are deferred pending legal, regulatory and risk review.

## Security
Revalidate organization, membership, role, authority, branch/resource scope and status on every command. Suppliers see only their own offers, invitations, quotes and authorized orders. Customer-specific rates and competing RFQ quotes are confidential. Enforce approval limits, maker-checker, audit, idempotency, deterministic locking and transactional outbox.

## Delivery
Commerce/Procurement own commercial commitments and line allocations. Logistics owns transport, consignment, custody, tracking and POD. Facility Operations owns physical receiving work. Inventory owns actual receipt, accepted/quarantined/rejected disposition and stock. Carrier delivery or facility unload alone does not prove accepted inventory receipt.

## Phased delivery
1. Wholesale marketplace: organization profiles, SellerOffer, MOQ, quantity tiers, discovery, direct order and supplier acceptance.
2. Formal procurement: requisition, RFQ, quotation, negotiation, award, PO and Sales Order correlation.
3. Supply chain: contracts, partial delivery, multi-destination, facilities, cross-dock and discrepancy.
4. Advanced finance: credit, installments and regulated financial products only after legal/policy review.

## Open gates
Detailed ERD; Buyer Order/PO/Seller Order cardinality; code and migration reconciliation; wholesale unit/package semantics; supplier acceptance and amendments; multi-supplier partial acceptance; multi-destination and freight allocation; target-jurisdiction credit/tax/invoice rules; RFQ confidentiality. This is an architecture baseline, not implemented functionality.


## Inventory source and reservation integration addendum

B2B SellerOffer remains a commercial offer, not a stock ledger. It references Catalog ProductVariant and may be fulfilled from one or more authorized Inventory sources. Seller identity, InventoryOwner, Facility operator and physical custodian are separate.

B2B requests availability and reservation through Inventory contracts. Inventory validates owner/location authorization and current stock under lock. Partial or phased supply is permitted only where accepted Buyer/Seller Order terms, delivery schedule and FulfillmentPlan explicitly allow it. A supplier availability assertion is not stock and cannot reserve inventory by itself.

The seller's commercial obligation remains with the accepted Seller Order even if Fulfillment Planning chooses multiple authorized stock locations. Source substitution must not silently change seller, price, title or buyer-approved terms. See Inventory companion documents and LOG-026 / LOG-193–202.
