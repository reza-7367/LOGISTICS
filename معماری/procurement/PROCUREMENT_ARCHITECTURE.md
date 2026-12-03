# PinMarket — Procurement & Supply Chain Architecture

**Version:** 0.1  
**Status:** Architecture baseline / Draft for review  
**Scope:** Buy-side procurement for B2B and internal platform purchasing  
**Architecture style:** Modular Monolith; domain-owned data; explicit contracts

## 1. Purpose

Procurement manages the buyer-side lifecycle from purchase need through sourcing, RFQ, supplier quotation, negotiation, award, Purchase Order, supplier acceptance, delivery scheduling, receipt reconciliation and commercial dispute.

Procurement is not merely a PO form and does not own Catalog identity, supplier sales commitments, inventory balances, transport execution, payment execution or accounting ledger.

## 2. Domain boundaries

| Domain | Owns |
|---|---|
| Business Party / Organizations | Legal/commercial identity, memberships, roles, authority and organization scope |
| Catalog | Product, Variant, identity, controlled units and product attributes |
| Commerce | Seller Offer, selling configuration, seller-side Sales Order |
| Procurement | Requisition, sourcing event, RFQ, quotation, negotiation, award, procurement contract and buyer-side PO |
| Inventory | InventoryLocation, balance, reservation, allocation, movement, receipt and disposition |
| Logistics | DeliveryRequest, Package, Consignment, TransportPlan/Leg, custody, tracking and POD |
| Finance | AP/AR, invoice accounting, obligations, ledger, reconciliation and settlement |
| Payments | Payment execution, attempts, transactions, refunds and provider callbacks |
| Facility Operations | Facility layout, appointments, receiving work execution, capacity and physical handling |

The same Organization may act as buyer and supplier. These are separately authorized commercial roles, not separate legal identities.

## 3. Commercial document separation

- Purchase Requisition: internal request for a buying need; not a supplier commitment.
- RFQ: request for price/terms from invited or eligible suppliers; not a purchase commitment.
- Supplier Quotation: supplier's time-bounded offer; versioned and independently attributable.
- Procurement Contract: negotiated framework terms and limits; not itself a specific delivery order.
- Purchase Order: buyer's specific commitment under a quote/contract or approved sourcing outcome.
- Supplier Sales Order: seller's independent acceptance and execution commitment.
- Delivery Schedule: planned quantities and dates; not proof of receipt.
- Goods Receipt: inventory-owned fact of physical receipt and disposition.
- Supplier Invoice: finance-owned financial document/claim; not proof that goods were received.

A Purchase Order and Sales Order must never be represented as one shared mutable record. They carry reciprocal references and independently owned lifecycle states.

## 4. Procurement operating modes

1. Spot / direct buy: buyer selects an eligible supplier and obtains a quote or contract rate.
2. Competitive RFQ: one RFQ is sent to multiple suppliers and evaluated.
3. Open qualified sourcing: eligible suppliers may respond to a controlled marketplace RFQ.
4. Contract call-off: buyer issues a PO against an active framework contract.
5. Replenishment-driven: Inventory or planning proposes a requisition; authorized buyer approves it.
6. Platform procurement: PinMarket buys for its own operational needs, with separate internal approval and accounting scope.

Not every mode requires every lifecycle stage. Workflow policies determine applicable steps; skipped stages must be explicit and auditable.

## 5. Lifecycle overview

Purchase Need → Requisition → Approval → Sourcing Strategy → RFQ / Contract / Direct Quote → Supplier Quotations → Evaluation / Negotiation → Award → PO Approval → PO Dispatch → Supplier Acceptance → Supplier Sales Order → Delivery Schedule → Receipt → Commercial/Financial Reconciliation → Close.

A requisition may be rejected, withdrawn or revised before award. A quotation may expire or be withdrawn. A PO sent to a supplier is not automatically accepted. Timeout or lost response is UNKNOWN until reconciled, not a rejection or acceptance.

## 6. Requisition and approvals

A requisition captures buyer organization, requester, line items, Catalog references, quantity/unit, destination Facility snapshot, required date/window, quality/handling constraints, budget reference, business reason, sourcing mode and attachments.

Replenishment suggestions may create draft requisitions, but must not create POs automatically in the initial release.

Approval policy is versioned and may depend on amount, currency, category, organization/branch, budget, risk, contract status and conflict-of-interest rules. Approval authority is checked server-side at decision time. The same actor must not bypass maker-checker controls by changing requester or organization context.

## 7. RFQ, quotation and evaluation

RFQ supports private invitations and visibility to qualified suppliers under explicit eligibility rules. Supplier identities and competing prices are confidential by default.

Supplier quotation is versioned and includes offered product/variant, quantity, unit, unit price, minimum order quantity, capacity/availability assertion, lead time, delivery window, delivery terms, payment terms, quality/warranty, quote validity, included/excluded costs, currency and external references.

Evaluation has two stages:
- Hard constraints: mandatory legal/technical qualification, capability, minimum quantity, mandatory delivery window and product conformity.
- Ranking criteria: landed cost, quality, lead time, delivery reliability, payment terms, supplier performance and supply risk.

Evaluation policy and weights are versioned. No universal weight or automatic winner is fixed before pilot evidence. Split award is supported, provided quantities, supplier commitments and total award reconciliation are explicit. Negotiation rounds and counteroffers are immutable history; one supplier must not see another supplier's confidential quote.

## 8. Landed cost and pricing boundary

Supplier quotation is procurement-side acquisition cost. Customer-facing selling price and B2B resale price belong to Commerce/Pricing. Landed-cost evaluation may include goods, freight, insurance, handling, duties/taxes where applicable, discounts and other contractually supported components.

Each component has currency, calculation basis, source and policy version. No tax treatment, legal interpretation or default cost-allocation formula is assumed. Pricing calculates commercial customer charges; Finance records obligations and ledger effects.

## 9. Procurement contracts

A framework contract defines parties, effective interval, eligible products/categories, pricing method or rate schedule, quantity/value limits, service levels, delivery terms, quality, payment terms, documents, renewal/termination and amendment rules.

Call-off POs consume contract limits. The system separately tracks committed, delivered/accepted and remaining quantities/value. A contract amendment is versioned and approved; it does not rewrite accepted POs unless a separately accepted PO amendment is created.

## 10. Purchase Order and supplier acceptance

PO stores immutable commercial snapshots for buyer, supplier, lines, units, prices, discounts, charges, currency, destination, delivery terms, payment terms and source quote/contract revision.

PO lifecycle includes draft, pending approval, approved, sent, accepted, change requested, rejected, partially fulfilled, fulfilled, cancellation requested, cancelled, closed and disputed. Exact transitions and cancellation rights are policy/contract-specific.

After supplier acceptance, changes to price, quantity, delivery dates, destination or terms require a versioned amendment and supplier acceptance where contractually required. Prior versions and fulfilled quantities remain immutable.

Supplier acceptance triggers or correlates to a supplier-owned Sales Order through an explicit Commerce adapter. It must not silently write Commerce tables.

## 11. Delivery, receiving and partial fulfillment

PO line ordered quantity, scheduled quantity, shipped quantity, physically received quantity and accepted quantity are distinct measures.

A PO may have multiple delivery schedules and partial receipts. One schedule may map to one or more Logistics delivery references. Logistics executes transport; Facility Operations executes physical dock/receiving work; Inventory owns receipt, movement, quarantine and disposition.

Goods arrival, unload, supplier dispatch or carrier-delivered status does not independently create sellable inventory. Inventory confirms receipt and accepted/quarantined/rejected quantities through its own command and emits the authoritative fact.

## 12. Three-way matching and disputes

Three-way matching compares:
1. accepted PO terms and PO lines;
2. Inventory-confirmed receipt and accepted quantities;
3. supplier invoice and Finance-validated amounts.

Procurement supplies PO/contract and commercial variance context. Inventory supplies receipt/quality facts. Finance owns supplier invoice accounting, AP obligation, tax treatment, payment blocks, ledger and settlement.

Discrepancies create a review/hold workflow; they do not automatically change a supplier invoice, create a payment, or rewrite inventory. Supplier claims and return authorizations are linked to evidence and the relevant PO/receipt/consignment.

## 13. Returns to supplier

Return-to-supplier is distinct from customer returns and failed delivery. Procurement owns commercial authorization/claim context; Inventory owns stock disposition and issue/transfer; Logistics owns reverse transport and custody; Finance owns credit note, debit note, payable adjustment and refund/settlement effects.

Quarantined goods are not sellable. A return request does not itself remove or release stock; the physical custody and Inventory command must be confirmed.

## 14. Security, audit and financial controls

- Organization, membership, role, resource and branch/facility scopes are validated server-side on every command.
- Supplier sees only RFQs, quotations, POs, schedules and claims it is authorized to access.
- Buyer cannot see competing supplier quotes unless policy explicitly grants a controlled evaluation role.
- Approval limits and segregation-of-duties are enforced server-side and audited.
- Sensitive commercial documents use private storage and scoped access.
- Critical commands are idempotent; concurrency-sensitive awards, contract consumption and PO amendments use deterministic locking/constraints.
- Outbox/Inbox events are committed atomically with local state; external API calls occur outside DB transactions.
- Immutable history is preserved for accepted quotations, awards, PO versions, approvals and commercial decisions.
- Procurement does not own a mutable wallet, supplier balance or general ledger.

## 15. Suggested Django packaging

Start as one logical `procurement` bounded context inside the Modular Monolith. Internal packages may include requisitions, sourcing, quotations, contracts, purchase_orders, receiving_adapters, suppliers, integrations, common and tests. Do not split every package into a separate Django app before independent lifecycle/permission/migration needs justify it.

## 16. Initial release strategy

Release 1 should prioritize:
- organization-scoped requisition and approval;
- private RFQ invitations;
- supplier quotation with validity and revisions;
- controlled evaluation and award;
- PO approval, dispatch and explicit supplier acceptance;
- partial delivery schedules;
- Inventory receipt integration and commercial discrepancy;
- Finance handoff for invoice/AP reconciliation.

Defer automated replenishment-to-PO, complex auction formats, algorithmic supplier ranking, cross-border tax/legal automation, supplier financing and automatic payment release until policy, legal review and pilot data exist.

## 17. Open gates

- Legal enforceability and e-signature of PO/contract in target jurisdictions.
- Tax/VAT/invoice rules and required supplier invoice metadata.
- Buyer credit, advance payment, escrow/COD and payment milestones.
- Category-specific licenses, quality and traceability requirements.
- RFQ confidentiality and marketplace publication policy.
- Approval thresholds and maker-checker policy.
- Supplier performance scoring and dispute/claim policy.
- Exact Sales Order correlation behavior in existing Commerce implementation.

This blueprint is an architecture target, not a claim that these features exist in code or are production-ready.
