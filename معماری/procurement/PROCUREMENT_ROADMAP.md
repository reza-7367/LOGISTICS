# PinMarket — Procurement Architecture Roadmap

**Version:** 0.1  
**Status:** Architecture design in progress

## Stage 1 — Domain boundaries and principles
- [x] Define Procurement as the buy-side bounded context.
- [x] Separate Requisition, RFQ, Quotation, Contract, Purchase Order and Sales Order.
- [x] Define ownership boundaries with Business Party, Catalog, Commerce, Inventory, Facility, Logistics, Finance and Payments.
- [x] Register PROC-001 through PROC-024.

## Stage 2 — Logical data model and lifecycle
- [x] Define core aggregates and reference models.
- [x] Define Requisition, RFQ, Quotation, Contract and PO state-machine drafts.
- [x] Define partial delivery and receipt quantity dimensions.
- [ ] Produce ERD with keys, cardinalities, tenant scopes and immutable snapshot strategy.
- [ ] Validate PO/Sales Order cardinality against current Commerce implementation.
- [ ] Define detailed cancellation, amendment, expiry and dispute transitions.

## Stage 3 — Integration contracts
- [x] Define Business Party and Catalog read contracts.
- [x] Define Commerce Sales Order correlation.
- [x] Define Inventory Goods Receipt and Facility receiving boundaries.
- [x] Define Logistics delivery/transport boundary.
- [x] Define Finance three-way match and Payments handoff.
- [ ] Produce versioned command/event schemas and contract tests.
- [ ] Define Inbox/Outbox retention, retry, dead-letter and reconciliation policy.

## Stage 4 — Policy and compliance
- [ ] Confirm buyer/supplier legal identity and authority requirements.
- [ ] Review electronic PO/contract acceptance and signature validity.
- [ ] Confirm tax, invoice, credit, prepayment and settlement requirements in target markets.
- [ ] Define approval matrix, budget controls and segregation-of-duties policy.
- [ ] Define supplier qualification, quality, claims and return policies.
- [ ] Define RFQ privacy, marketplace visibility and anti-collusion controls.

## Stage 5 — Repository reconciliation and implementation readiness
- [ ] Audit existing Organization, Store, Vendor, Catalog, Offer, Order and Finance models.
- [ ] Audit current B2B design and identify duplicate/overlapping entities.
- [ ] Map existing Supplier Sales Order lifecycle and define explicit PO correlation.
- [ ] Review migrations, permission boundaries, database constraints and event infrastructure.
- [ ] Write implementation sequence and rollback/compatibility plan.
- [ ] Add concurrency, tenant-isolation, idempotency, lifecycle and reconciliation tests.

## Stage 6 — Pilot and controlled release
- [ ] Pilot one buyer organization, selected suppliers and limited product categories.
- [ ] Validate RFQ response, quotation comparison, award and supplier acceptance.
- [ ] Pilot partial delivery, discrepancy, receipt and three-way match.
- [ ] Measure supplier response time, fulfillment reliability, receipt variance and landed-cost variance.
- [ ] Calibrate ranking/approval policies from evidence before wider rollout.

## Principles
1. No cross-domain direct writes.
2. No Purchase Order == Sales Order shortcut.
3. No supplier balance/wallet inside Procurement.
4. No sellable stock from transport or unload event alone.
5. No automatic payment from invoice registration alone.
6. No silent mutation of accepted commercial terms.
7. No automatic PO from replenishment recommendation in initial release.
8. Every critical command is scoped, authorized, idempotent and audited.
9. Modular Monolith first; service extraction requires a separate architecture decision.
10. Documents are design artifacts; they do not imply code or migrations exist.
