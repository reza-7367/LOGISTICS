# PinMarket — Procurement Logical Data Model

**Version:** 0.1  
**Status:** Draft for technical review  
**Rule:** Each business fact has one owning domain; references to other domains are IDs/snapshots/contracts, not cross-domain writes.

## 1. Organization and supplier references

Procurement references BusinessParty/Organization and role/membership records owned elsewhere. It may keep procurement-specific qualification projections, but does not duplicate legal identity.

- `SupplierQualification`: procurement-facing qualification result, scope, validity and evidence reference.
- `SupplierCategoryCapability`: supplier capability for product/category, geography, quantity and service constraints.
- `SupplierPerformanceProjection`: read model from verified delivery/quality events; not the source of financial truth.
- `BuyerProcurementProfile`: buyer-specific procurement preferences, approval policy reference and operating scope.

## 2. Requisition aggregate

- `PurchaseRequisition`: buyer organization, requester, purpose, destination snapshot, priority, budget reference, sourcing mode, state and revision.
- `PurchaseRequisitionLine`: Catalog Product/Variant reference, description snapshot, quantity, unit, required date, quality/handling requirements and optional target price.
- `RequisitionApproval`: actor, authority/policy revision, decision, reason and timestamp.
- `RequisitionAttachment`: private evidence/document reference.
- `RequisitionRevision`: immutable revision history for material edits.

A requisition is not a PO and does not create supplier liability.

## 3. Sourcing and RFQ aggregate

- `SourcingEvent`: sourcing strategy, requisition scope, owner, policy version and outcome.
- `RequestForQuotation`: buyer, visibility mode, response deadline, destination/terms snapshot and lifecycle.
- `RFQLine`: requested Product/Variant, quantity, unit, specs and constraints.
- `RFQInvitation`: invited supplier, delivery channel, sent/seen/declined state and timestamps.
- `RFQEligibilitySnapshot`: supplier qualification/capability evidence used at invitation or response time.

RFQ visibility and invitation are tenant-scoped; confidential buyer/supplier data must not leak across suppliers.

## 4. Supplier quotation and negotiation

- `SupplierQuotation`: supplier, RFQ, version, currency, validity interval, total, terms snapshot and state.
- `QuotationLine`: product mapping, offered quantity, unit, unit price, MOQ, lead time, availability assertion and line terms.
- `QuotationCharge`: freight, insurance, handling, discount or other separately classified charge.
- `QuotationDocument`: private document references and issuer metadata.
- `NegotiationRound`: participants, round number, state and timestamps.
- `NegotiationMessage`: proposal/counterproposal with visibility and actor scope.
- `QuotationRevision`: immutable before/after commercial snapshot and source event.
- `QuotationEvaluation`: hard-constraint results, ranking inputs, policy version, evaluator and outcome.
- `AwardDecision`: selected supplier/quotation/lines/quantities, split-award allocations, reason, approvals and timestamp.

Quote expiry, withdrawal, acceptance and supersession are distinct states. Award quantity across selected suppliers must reconcile to the authorized sourcing quantity or explicitly record unawarded remainder.

## 5. Procurement contract aggregate

- `ProcurementContract`: parties, contract type, effective interval, status, currency, scope and legal-document refs.
- `ProcurementContractLine`: eligible products/categories, pricing method, quantity/value limits and service/quality conditions.
- `ContractRateRevision`: versioned rate/price schedule.
- `ContractAmendment`: proposed/approved/accepted change, actor, reason and effective date.
- `ContractConsumption`: PO line/quantity/value consumption with idempotent source reference.
- `ContractDocument`: private signed/document references and issuer metadata.

Contract consumption must be concurrency-safe. Accepted POs retain their own commercial snapshots when a framework contract is later amended.

## 6. Purchase Order aggregate

- `PurchaseOrder`: buyer/supplier, PO number, source award/quotation/contract refs, currency, destination snapshot, terms snapshot, state and revision.
- `PurchaseOrderLine`: Catalog reference/snapshot, ordered quantity, unit, unit price, discount and charge allocation basis.
- `PurchaseOrderApproval`: actor, authority/policy version, decision and reason.
- `PurchaseOrderVersion`: immutable commercial snapshot and version sequence.
- `PurchaseOrderAmendment`: requested delta, approval, supplier response and resulting version.
- `SupplierAcceptance`: explicit accepted/rejected/change-requested response, actor, external reference and timestamp.
- `PurchaseOrderEvent`: append-only lifecycle/audit event.
- `PurchaseOrderExternalReference`: supplier ERP/Commerce correlation key.

A PO number is unique within its issuing buyer organization (and any required series/year scope). External references are unique within the supplier/integration scope.

## 7. Delivery schedule and receiving references

- `PurchaseDeliverySchedule`: PO, destination Facility snapshot, planned window, state and schedule revision.
- `PurchaseDeliveryScheduleLine`: PO line, scheduled quantity, sequence and planned date.
- `SupplierFulfillmentNotice`: supplier dispatch/ready notice, quantities and external refs.
- `PurchaseReceiptLink`: reference to Inventory-owned GoodsReceipt/ReceiptLine facts and reconciliation projection.
- `PurchaseQuantityReconciliation`: ordered, scheduled, shipped, received, accepted, quarantined, rejected and outstanding quantities by PO line.
- `ReceivingDiscrepancyLink`: reference to Inventory/Facility discrepancy, classification and commercial resolution state.

Procurement does not create a second authoritative GoodsReceipt. Inventory owns receipt facts and stock movements.

## 8. Invoice matching, dispute and supplier claims

- `SupplierInvoiceReference`: external invoice identity and document metadata reference; Finance owns the authoritative invoice/AP record.
- `ThreeWayMatchCase`: PO/receipt/invoice references, matching policy version, variance results and disposition.
- `MatchVariance`: quantity, price, tax/charge or quality discrepancy with tolerance and evidence.
- `PurchaseDispute`: commercial dispute, parties, affected lines, reason, evidence, state and resolution.
- `SupplierClaim`: claim type, claimed quantity/amount, evidence, response and outcome.
- `SupplierReturnAuthorization`: procurement commercial authorization/reference; Inventory and Logistics execute stock disposition and reverse movement.

No procurement model maintains a supplier wallet or authoritative payable balance.

## 9. Principal state machines

### Requisition
DRAFT → SUBMITTED → PENDING_APPROVAL → APPROVED / REJECTED; APPROVED → SOURCING / WITHDRAWN. Material edits after approval require revision and reapproval.

### RFQ
DRAFT → PUBLISHED/SENT → OPEN → CLOSED → EVALUATION → AWARDED / NO_AWARD / CANCELLED. Deadline and invitation status are separate.

### Supplier Quotation
DRAFT → SUBMITTED → UNDER_REVIEW → ACCEPTED_FOR_AWARD / REJECTED / WITHDRAWN / EXPIRED / SUPERSEDED. Award is a separate buyer decision; quotation acceptance does not by itself create a PO.

### Purchase Order
DRAFT → PENDING_APPROVAL → APPROVED → SENT → ACCEPTED / REJECTED / CHANGE_REQUESTED / UNKNOWN. Accepted PO proceeds through PARTIALLY_FULFILLED → FULFILLED → CLOSED; cancellation/dispute paths are policy-controlled.

### Contract
DRAFT → UNDER_REVIEW → APPROVED → ACTIVE → EXPIRED / SUSPENDED / TERMINATED. Amendments are independently proposed, approved and effective.

## 10. Critical invariants

1. Requisition, RFQ, Supplier Quotation, Procurement Contract, Purchase Order and Supplier Sales Order are distinct records.
2. Purchase Order and Sales Order have reciprocal references, not shared lifecycle ownership.
3. Accepted quotation, award, PO version and approval history are immutable.
4. PO line quantities and prices use Decimal; money uses integer minor units or the approved currency representation, never float.
5. Currency is explicit; cross-currency conversion stores rate source, timestamp and policy.
6. Award quantities cannot exceed authorized sourcing quantity; split awards reconcile explicitly.
7. Contract consumption cannot exceed active contract limits without an authorized amendment/override.
8. Supplier acceptance must be explicit or follow a separately approved contractual rule; timeout is UNKNOWN.
9. Accepted PO changes require versioned amendment and required counterparty acceptance.
10. Ordered, scheduled, shipped, received, accepted and rejected quantities are separate.
11. Inventory is the sole source of truth for Goods Receipt, stock balance, movement, quarantine and disposition.
12. Logistics is the source of truth for transport and custody; carrier events alone do not prove Inventory receipt.
13. Finance is the source of truth for supplier invoice, AP/AR, obligations, ledger and settlement.
14. Supplier invoice registration alone does not authorize payment.
15. All tenant/resource permissions and approval authority are checked server-side.
16. Repeated events/commands cannot duplicate awards, PO acceptance, receipts, obligations or payment.
17. Replenishment recommendations do not auto-commit a PO in the initial release.
18. Supplier returns do not directly restock or release sellable inventory.

## 11. Concurrency and audit requirements

Use unique constraints for buyer-scoped PO numbers, supplier-scoped external references, RFQ response uniqueness where applicable, idempotency keys and contract consumption source events. Award, contract consumption, PO amendment and acceptance use deterministic lock order and revalidation inside the transaction. Outbox records are committed atomically with local state. Preserve actor, organization, policy version, reason, occurred_at and recorded_at for sensitive decisions.

This is a logical model; physical tables, PostgreSQL constraints and Django models require a later ERD and repository reconciliation.
