# PinMarket — B2B Commerce Architecture Roadmap
Version 0.1 | Architecture design

## Stage 1 — Domain and compatibility baseline
- [x] Separate B2B Marketplace from Procurement.
- [x] Define Direct Trade and Procurement-supported Trade.
- [x] Separate Catalog identity, B2B SellerOffer and B2C StoreOffer.
- [x] Define Inventory, Finance, Logistics and Organization ownership.
- [x] Register B2B-001 through B2B-018.
- [x] Identify existing B2C Order/VendorOrder as a compatibility boundary.

## Stage 2 — Logical model and lifecycle
- [x] Draft SellerOffer, wholesale price, quantity rules and buyer relationship.
- [x] Draft Buyer Order, Seller Order and multi-seller group.
- [x] Define organization/branch/destination scope.
- [ ] Produce detailed ERD and state-machine diagrams.
- [ ] Decide Buyer Order / PO / Seller Sales Order cardinality.
- [ ] Define partial acceptance, amendment, cancellation and timeout recovery.
- [ ] Define package/unit conversion and inventory reservation semantics.

## Stage 3 — Integration contracts
- [x] Define Catalog and Business Party boundaries.
- [x] Define Pricing and Inventory contracts.
- [x] Define Procurement-to-Commerce Sales Order correlation.
- [x] Define Logistics, Facility, Finance and Payments boundaries.
- [ ] Define concrete command/event schemas and contract tests.
- [ ] Define idempotency, tenant isolation and concurrency tests.
- [ ] Define retry, dead-letter and reconciliation policies.

## Stage 4 — Repository reconciliation
- [ ] Audit StoreProduct, StoreOffer, CommercialPackage, Cart, Order, VendorOrder and OrderItem code.
- [ ] Audit Catalog/Commerce migration and legacy mapping gates.
- [ ] Map Organization/Store/Vendor roles to B2B buyer/supplier.
- [ ] Review order status lifecycle and immutable history contracts.
- [ ] Identify reusable pricing, inventory and authorization services.
- [ ] Produce non-destructive implementation and migration sequence.

## Stage 5 — B2B-1 wholesale marketplace
- [ ] Buyer/supplier profiles and relationship controls.
- [ ] SellerOffer and wholesale quantity rules.
- [ ] Tier pricing and versioned PriceQuote.
- [ ] Buyer discovery and supplier eligibility.
- [ ] Direct B2B order and explicit seller acceptance.
- [ ] Inventory reservation and order snapshot.
- [ ] B2C regression and tenant-isolation acceptance.

## Stage 6 — B2B-2 formal procurement
- [ ] Integrate Requisition, RFQ, Quotation, Negotiation and Award.
- [ ] Correlate accepted PO with supplier Sales Order.
- [ ] Implement approval matrix and maker-checker.
- [ ] Add contract and call-off support.

## Stage 7 — B2B-3 supply-chain operations
- [ ] Partial delivery and multiple destinations.
- [ ] Facility receiving and Inventory receipt.
- [ ] Cross-dock and consolidated transport.
- [ ] Quantity reconciliation, quality and supplier claims.

## Stage 8 — B2B-4 advanced finance and pilot
- [ ] Finance-owned credit exposure and payment-term controls.
- [ ] Three-way match and settlement integration.
- [ ] Jurisdiction-specific legal/tax/credit review.
- [ ] Pilot with selected suppliers, buyers and categories.
- [ ] Calibrate policies from evidence.

## Guardrails
1. Do not merge B2B into legacy B2C VendorOrder.
2. Do not duplicate Catalog identity, Inventory balance or Finance ledger.
3. Do not treat offer capacity as physical stock.
4. Do not equate PO with supplier Sales Order.
5. Do not infer acceptance from timeout or carrier status.
6. Do not expose competitor quotes or customer-specific rates.
7. Do not grant platform credit or custody funds without legal/risk approval.
8. Do not migrate/cut over before repository reconciliation and acceptance gates.