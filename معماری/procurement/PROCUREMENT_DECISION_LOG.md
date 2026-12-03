# PinMarket — Procurement Decision Log

**Version:** 0.1  
**Status:** Architecture decisions; implementation pending

| ID | Decision | Status |
|---|---|---|
| PROC-001 | Procurement is a separate buy-side bounded context in the Modular Monolith. | Accepted |
| PROC-002 | BusinessParty/Organization identity is shared; buyer and supplier are independently authorized roles. | Accepted |
| PROC-003 | Requisition, RFQ, Supplier Quotation, Procurement Contract, Purchase Order and Supplier Sales Order are distinct aggregates/documents. | Accepted |
| PROC-004 | Purchase Order is buyer commitment; Sales Order is supplier commitment; reciprocal references do not merge ownership or lifecycle. | Accepted |
| PROC-005 | Replenishment may propose a requisition but does not automatically issue a PO in the initial release. | Accepted |
| PROC-006 | RFQ supports private invitations and controlled visibility to qualified suppliers. | Accepted |
| PROC-007 | Supplier quotations are versioned, time-bounded and confidential by default. | Accepted |
| PROC-008 | Supplier evaluation separates hard eligibility constraints from ranking criteria. | Accepted |
| PROC-009 | Evaluation weights and thresholds remain policy-versioned and are calibrated through pilot evidence. | Accepted |
| PROC-010 | Split award across multiple suppliers is supported with explicit quantity reconciliation. | Accepted |
| PROC-011 | Landed cost is a componentized evaluation measure; no universal tax or cost-allocation formula is assumed. | Accepted |
| PROC-012 | Framework Procurement Contract and specific Purchase Order are distinct; call-offs consume versioned contract limits. | Accepted |
| PROC-013 | Accepted PO terms are immutable; material changes require versioned amendment and required supplier acceptance. | Accepted |
| PROC-014 | PO dispatch does not equal supplier acceptance; ambiguous timeout is UNKNOWN pending reconciliation. | Accepted |
| PROC-015 | One accepted PO correlates to a supplier-owned Sales Order through an explicit Commerce contract. | Accepted |
| PROC-016 | PO line ordered, scheduled, shipped, received, accepted, quarantined and rejected quantities are distinct. | Accepted |
| PROC-017 | Inventory is the sole source of truth for Goods Receipt, stock, movement, quarantine and disposition. | Accepted |
| PROC-018 | Facility Operations owns physical receiving work; facility arrival/unload alone is not Inventory receipt. | Accepted |
| PROC-019 | Logistics owns transport and custody; carrier status alone does not prove accepted goods receipt. | Accepted |
| PROC-020 | Three-way matching compares accepted PO, Inventory receipt and Finance-owned supplier invoice; Finance owns AP/ledger/payment. | Accepted |
| PROC-021 | Procurement owns commercial dispute/claim context; Inventory, Logistics and Finance own their respective execution and financial effects. | Accepted |
| PROC-022 | Return-to-supplier is distinct from customer return and failed delivery; stock disposition and reverse custody remain in owning domains. | Accepted |
| PROC-023 | Procurement commands enforce tenant/resource scope, maker-checker approval, segregation of duties, idempotency and audit. | Accepted |
| PROC-024 | Initial release prioritizes controlled RFQ-to-PO, supplier acceptance, partial schedule/receipt and Finance handoff; advanced automation is deferred. | Accepted |

## Notes and unresolved gates

These decisions establish logical boundaries, not a legal interpretation or production implementation. Open gates include enforceability/e-signature, tax and invoice rules, supplier licensing/quality requirements, credit and payment terms, approval limits, RFQ confidentiality, supplier performance policy and reconciliation with the current Commerce/Sales Order implementation.
