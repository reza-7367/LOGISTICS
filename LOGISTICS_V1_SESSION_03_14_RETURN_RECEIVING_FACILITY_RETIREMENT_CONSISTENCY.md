# Session 03.14 — Return / Receiving / Facility Retirement Consistency

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `4717ea365ebf15e3b0782d1dfd6d12b556f57e54` (Session 03.13 and LOG-583)
- Type: repository-local, documentation-only semantic consistency review
- Related: LOG-557, LOG-563, LOG-576, LOG-578, LOG-579, LOG-581..LOG-583; H-A; SCR-G06/SCR-G07; OP-06..09, OP-25..29, OP-34; MAC-21..29; FAC-REL-01..18; FH/CDL/SFA/CEB.
- Reviewed: Return/Inspection/Stock Disposition contract; Pickup/Custody/Cancellation contract; Facility relationship/lifecycle semantics; Sessions 03.09–03.13; canonical Architecture, Data Model, Integration Contracts, Decision Log and Roadmap.

## 1. Outcome

No new normative contradiction was established. The Return/Receiving contract, Facility lifecycle semantics and Custody/Hold/Cause rules are compatible when physical receipt, inspection, stock disposition, Facility lifecycle and Custody transitions remain distinct.

This review does not select a return destination, partial-return policy, retirement/drain policy, emergency movement permission, Hold exception, physical schema or runtime behavior.

## 2. Return and receiving boundary

1. Orders remains owner of the commercial return/cancellation/refund instruction and its exact authorized scope.
2. Logistics owns return transport execution, Courier Assignment, Shipment-scoped Custody lineage and transport evidence.
3. Stores owns receiving actor authority, physical receipt and inspection evidence. Stores/Product owns stock disposition and the authoritative stock/reservation operation and acknowledgement.
4. Courier arrival at a Store or Facility is an arrival assertion, not physical receipt. Receipt does not imply inspection; inspection does not imply sellable disposition; disposition does not prove stock mutation until the stock owner acknowledges it.
5. Whole-Shipment return remains the conservative V1 baseline. Partial receipt is a discrepancy/review, not an implicit partial return, stock restoration or Shipment completion.
6. Return intent, return authorization, in-transit status, arrival, receipt, inspection, disposition, stock acknowledgement and commercial refund remain separate facts.
7. A Facility's existence, operator/tenant relationship, availability or retirement state does not grant Store receiving authority. Each receipt/inspection action still requires exact actor/action/resource/scope authorization.
8. A return destination is not safe merely because it is a different Facility. Destination approval and any Cause/Hold compatibility remain independently owner/policy-gated.

## 3. Facility retirement / closure while work is active

1. Facility retirement, closure, relocation, split, merge or successor mapping is a Facility lifecycle fact; it does not itself cancel a Mission/Assignment, reorder Stops, move a Shipment, transfer Custody, resolve Cause, release Hold or authorize a return.
2. Historical Mission/Stop/Attempt references to the original Facility remain immutable lineage. A successor Facility mapping cannot silently rewrite accepted plans or evidence.
3. Planned work may be revised only through an authorized, attributable plan/command revision that identifies affected Shipment work items and preserves prior references.
4. In-flight work with a recognized Courier Custody holder remains with that holder until a valid Shipment-scoped delivery, two-sided Courier handoff or independently authorized/proven return path completes.
5. If a Facility closes while a Shipment remains there and Store-to-Courier Pickup is not proven, the system must not infer NO_HANDOVER or safe reassignment from closure. Partial/UNKNOWN Pickup remains subject to the cancellation barrier and original operation reconciliation.
6. A Facility retirement/drain process may require operational disposition of planned work, CustodyUnits, Causes, Holds and evidence, but its authority, ordering, deadline, destination and exceptions remain OPEN. This session does not invent a drain policy or emergency override.
7. Facility retirement does not automatically terminate ownership/operator/tenant relationships with a legal effect, nor does it determine their successor; relationship termination remains source/issuer/authority-gated.

## 4. Cause / Hold interaction during return or retirement

1. Cause remains bound to exact CustodyUnit and its source/decision lineage. Facility scope is preserved as a separately qualified context.
2. Facility closure, return dispatch, Courier arrival or destination change does not change Cause applicability.
3. LOG-557 remains OPEN; Option C remains recommendation only. No Cause scope transition occurs without the still-unapproved authority/evidence policy.
4. H-A remains at most one active FacilityHold per CustodyUnit. Cause resolution, destination receipt, Store receipt or Facility retirement does not itself release the Hold.
5. A Hold does not establish a universal movement ban. Where cause-specific movement compatibility is unknown, the affected operation remains blocked/escalated; no inspection/quarantine/return exception is created here.
6. Confirmed Store receipt and stock acknowledgement are independent of Hold release and do not transfer stock authority to Logistics.

## 5. Non-substitution matrix

| Fact / event | May establish | Must not be inferred |
|---|---|---|
| Facility closure/retirement | Facility lifecycle status | Mission cancellation, safe drain, movement or Custody transfer |
| Successor Facility mapping | Governed identity continuity for its stated scope | Physical movement, receipt or rewrite of accepted history |
| Courier arrival at return destination | Arrival assertion | Store receipt, inspection or stock effect |
| Authorized Store receipt | Physical receipt for exact Shipment/scope | Inspection result, sellable status or stock mutation |
| Inspection/disposition | Store/Product decision within its authority | Stock operation success until acknowledged |
| Orders return instruction | Commercial intent/authorization | Return transport completed or stock restored |
| Cause disposition | Exact Cause decision | Hold release or safe destination |
| Hold release | Confirmed aggregate Hold lifecycle outcome | Custody transfer, stock restoration or commercial refund |
| Facility retirement during Pickup uncertainty | Facility lifecycle change | NO_HANDOVER or safe reassignment |

## 6. Existing proof crosswalk — no new IDs

| Concern | Existing anchors | Result |
|---|---|---|
| Pickup uncertainty and cancellation barrier | OP-06..09, OP-25..26, OP-34; LOG-576 | Original Shipment/Attempt and operation identity remain controlling |
| Return transport, receipt, inspection, stock | OP-25..29, OP-34; Return/Stock contract | Ownership and non-substitution preserved |
| Delivery/return Custody lineage | MAC-21..29; Pickup/Custody contract | Current holder changes only through valid Shipment-scoped transition |
| Facility identity/retirement/continuity | FAC-REL-01..18; SCR-G06 | Retirement drain and successor policy remain OPEN |
| Cause/Hold and movement compatibility | LOG-466; FH-C/FH-F; CDL; LOG-557 | H-A unchanged; no destination or movement policy selected |
| Audit/security/evidence | LOG-487; LOG-518; SFA; CEB; SCR-G07 | Existing proof and privacy/retention gates remain OPEN |

No proof, contradiction, owner-request or dispatch identifier is added, renamed, executed, closed or promoted.

## 7. Gate and execution status

- LOG-557, SCR-G06 and SCR-G07 remain OPEN.
- G3/G4: NO-GO; G5: PARTIAL; G11: NOT RUN.
- H4-PREPARE remains documentation-only; H4-EXECUTE remains NO-GO.
- H5/H6/H7 remain NOT APPROVED.
- Existing FAC/FH/CDL/SFA/CEB/MAC/OP/PG proof statuses remain NOT RUN / NOT EXECUTED.
- No owner/source/provider was contacted; no external evidence was received or qualified.
- No code, API, key, FK, index, constraint, DDL, ORM, schema, Migration, query, test, CI or runtime operation was created or executed.

## 8. Next bounded work

Continue H4-PREPARE with repository-local review of Facility retirement and unresolved Shipment/Pickup/return exception references against the canonical command and audit contracts. Do not select drain deadlines, emergency authority, return destinations, partial-return policy or movement exceptions; do not promote physical/runtime gates.
