# PinMarket — B2B Commerce Decision Log
Version 0.1 | Logical architecture decisions | Implementation pending

| ID | Decision | Status |
|---|---|---|
| B2B-001 | B2B Commerce is a separate commercial path alongside B2C, using shared capabilities under explicit contracts. | Accepted |
| B2B-002 | Support Direct Trade and Procurement-supported Trade as distinct entry workflows. | Accepted |
| B2B-003 | Buyer and Supplier are separately authorized Organization/BusinessParty roles. | Accepted |
| B2B-004 | Catalog Product/Variant and seller commercial Offer are distinct. | Accepted |
| B2B-005 | B2B SellerOffer is logically distinct from existing B2C StoreOffer. | Accepted |
| B2B-006 | Offer does not own stock; Inventory is authoritative for stock, reservation and movement. | Accepted |
| B2B-007 | Wholesale pricing supports quantity tiers, buyer-specific agreements, contract and negotiated pricing. | Accepted |
| B2B-008 | Accepted prices and order terms are immutable versioned snapshots. | Accepted |
| B2B-009 | Buyer Order, Procurement PO and supplier Sales Order are distinct documents and aggregates. | Accepted |
| B2B-010 | Multi-seller checkout may share a buyer experience, but each seller commitment is independent. | Accepted |
| B2B-011 | One seller rejection/cancellation does not automatically cancel sibling seller orders. | Accepted |
| B2B-012 | Centralized purchasing, branch requisition and multi-destination delivery are separate scopes. | Accepted |
| B2B-013 | Credit limit/exposure/obligation are Finance-owned; payment terms and transactions are distinct. | Accepted |
| B2B-014 | B2B reuses Catalog, Inventory, Logistics, Finance and Payments through contracts, without cross-domain writes. | Accepted |
| B2B-015 | Delivery is phased: wholesale marketplace, formal procurement, supply-chain operations, advanced finance. | Accepted |
| B2B-016 | Offer, quote, contract and customer-specific pricing confidentiality is organization/resource scoped. | Accepted |
| B2B-017 | Existing B2C Order/VendorOrder lifecycle and history remain intact; B2B is not forced into VendorOrder. | Accepted |
| B2B-018 | Seller-reported availability/capacity is not authoritative inventory balance. | Accepted |

Open gates: detailed ERD/cardinality; current code and migration reconciliation; wholesale units/packages; supplier acceptance/amendment; multi-supplier partial acceptance; multi-destination/freight allocation; jurisdiction-specific credit/tax/invoice rules; marketplace eligibility and confidentiality.

These decisions define target architecture, not implemented functionality or legal/financial approval.