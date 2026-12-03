# Session 03.15 — Facility Retirement / Command / Audit / Exception Lineage Consistency

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `bdf333736bd992fb9b11bb4bf21e7c29e31a8200` (Session 03.14 / LOG-584)
- Type: repository-local, documentation-only semantic consistency review
- Reviewed: Session 02.96 Mission/Assignment Execution and Command Contracts; LOG-487 Audit/Security/Retention Proof Specification; Operational Proof Matrix; Session 03.06 Operation Authority/Source Evidence Reconciliation; Sessions 03.10–03.14; canonical Architecture, Data Model, Integration Contracts, Decision Log and Roadmap.
- Related anchors: LOG-557, LOG-576, LOG-579, LOG-582..LOG-584; SCR-G06/SCR-G07; FAC-REL/FAC-SRC/FAC-AUTH; MAC-01..40; OP-06..09, OP-25..29, OP-34; ASR-01..12; SFA; FH; CDL; CEB.

## 1. Outcome

No new normative contradiction was established. Facility lifecycle, protected command acceptance, audit provenance, exception/recovery, Shipment execution and recognized Custody remain compatible only when each is treated as a distinct fact with its own authority, identity, scope and outcome.

This review does not select a Facility retirement authority, drain workflow, emergency actor, command API, audit storage mechanism, retention rule, transaction/locking design or runtime behavior.

## 2. Facility retirement as a protected domain command

1. A retirement/closure request, a qualified authorization to retire, an accepted command, a completed Facility lifecycle transition and a completed operational drain are distinct facts. No request or acknowledgement label alone proves the later facts.
2. Any future protected retirement command must be attributable to an authenticated actor and an independently qualified action/scope authority; its target Facility identity/revision and effective scope must be explicit under the future approved source contract.
3. The command's stable operation identity, accepted/rejected/pending/UNKNOWN outcome and correction/supersession lineage must remain distinguishable. Same-identity/same-content replay converges; conflicting same-identity content is quarantined under the existing command contract.
4. An accepted retirement command is not proof that all affected Missions, Stops, Shipments, CustodyUnits, Causes, Holds or returns have been safely drained or dispositioned.
5. Facility lifecycle revision must not silently rewrite previously accepted Mission manifests, Stop plans, Attempts, Pickup assertions, Custody transitions, return receipts or audit evidence.
6. A successor Facility reference or a revised plan is a separately attributable relationship/command result; neither establishes physical relocation, Shipment movement, Store receipt or Custody transfer.
7. Actual retirement authority, eligible actor, source/issuer, approval separation, effective-time semantics, command terminalization and any drain sequencing remain OPEN and owner/source-gated.

## 3. Command outcome and UNKNOWN boundary

1. Command lifecycle (requested, accepted, rejected, completed, pending or UNKNOWN) is not interchangeable with Facility lifecycle or Shipment/Custody lifecycle.
2. Timeout after possible acceptance remains UNKNOWN until authoritative reconciliation against the original stable operation identity. A replacement command identity must not be used to bypass uncertainty.
3. Reconciliation may establish only the outcome of the exact command being reconciled. It cannot infer that an operational drain completed, a Shipment moved, a Courier released Custody, a Store received goods or a Cause/Hold was resolved/released.
4. A command rejected or indeterminate under current authority/source revision cannot be accepted from a stale client snapshot, cached grant, Facility address, GPS, Mission Assignment or notification delivery.
5. A late or duplicate retirement command must not reopen a terminal Facility lifecycle outcome or create duplicate side effects; any correction requires an authorized superseding operation and preserved history.
6. Where a command's required authority, target revision, source evidence or side-effect outcome is unavailable or contradictory, the affected protected transition remains blocked/indeterminate under the existing fail-closed and review boundaries. No new exception actor is created here.

## 4. Audit provenance is evidence, not authority

For a material Facility lifecycle or retirement operation, the existing LOG-487 dimensions remain applicable and distinct:

- actor identity;
- actor role and qualified authority basis;
- delegated authority and its validity where applicable;
- stable operation identity;
- target Facility identity/revision and exact scope;
- before/after semantic state, without asserting an uncommitted outcome;
- source/participant provenance and source revision;
- effective, observed and recorded timestamps as distinct values;
- approval/review identity where the future policy requires it;
- correction, replay, repair and supersession lineage.

Binding clarifications:

1. An audit record can establish that a claim/command/evidence item was recorded with stated provenance; it does not by itself establish the truth of physical events or grant operational authority.
2. A successful audit write cannot turn a rejected/UNKNOWN command into a completed Facility transition. Conversely, a missing audit record cannot be silently interpreted as proof that no physical side effect occurred.
3. ASR-01/02/10/11/12 remain future proof obligations. The required audit guarantee, business completion predicate, audit-service-unavailable behavior and repair semantics are not selected by this session.
4. Audit records must not expose secrets/credentials or collect unnecessary sensitive data. Retention class, legal-hold precedence, erasure, backup treatment, access/export and deletion rules remain policy-gated; no duration or legal interpretation is invented.
5. A privileged repair or adjudication must preserve original facts and identify its own authority and lineage; it must not rewrite history to make an uncertain operation appear to have succeeded.

## 5. Exception / recovery coordination

1. Exception/recovery coordinates review of a blocked, conflicting or UNKNOWN operation; it is not a new source of Facility authority or a shortcut around command authorization.
2. The case must preserve references to the original Facility command, Facility revision, affected Mission/Stop/Shipment/Attempt, CustodyUnit and Cause/Hold where applicable, plus original operation identity and evidence lineage.
3. A case opened, assigned, escalated, reviewed or closed does not itself retire a Facility, cancel an Assignment, complete a drain, authorize movement, transfer Custody, confirm Store receipt or release a Hold.
4. A recovery decision may authorize a future action only when the future action independently satisfies its own actor, scope, source, authority, evidence and command requirements.
5. If physical possession is uncertain, preserve the last recognized Custody fact and route to the existing reconciliation/adjudication boundary. Do not infer NO_HANDOVER, abandonment, dual custody or automatic takeover from Facility retirement or case closure.
6. Preserve contradictory and adverse evidence. A correction appends attributable lineage; it does not erase the original assertions or command outcomes.

## 6. Cross-domain non-substitution matrix

| Recorded fact / event | May establish | Must not be inferred |
|---|---|---|
| Retirement request | An intent/request was submitted | Authority, accepted command or completed retirement |
| Qualified retirement command acceptance | Command acceptance under its evaluated scope/revision | Completed drain or physical movement |
| Facility lifecycle transition | Facility lifecycle outcome when authoritatively completed | Mission cancellation, Custody transfer or Store receipt |
| Audit record | Recorded provenance and stated evidence | Truth of unverified physical facts or authority grant |
| Audit write success | Audit persistence under the applicable guarantee | Business command completion |
| Audit record missing | An audit evidence gap | Absence of a possible physical side effect |
| UNKNOWN reconciliation | Outcome of the original operation when authoritatively established | Permission to create a replacement operation or infer unrelated transitions |
| Exception/recovery case closure | Closure of that review workflow | Facility retirement, safe drain, NO_HANDOVER, return receipt or Hold release |
| Successor Facility mapping | Governed identity/relationship fact for its stated scope | Physical relocation or transfer of Shipment/Custody |
| Mission/Assignment update | Operational task revision under its own authority | Physical possession or Store handover |
| Store receipt evidence | Receipt for the exact authorized Shipment/scope | Inspection, stock disposition or Hold release |

## 7. Existing proof crosswalk — no new IDs

| Concern | Existing anchors | Session 03.15 disposition |
|---|---|---|
| Command identity, replay and UNKNOWN | Session 02.96; OP-34; MAC-03/04/14/35/37 | Original operation identity and authoritative reconciliation remain mandatory |
| Facility lifecycle and authority | FAC-REL-01..18; FAC-SRC-01..26; FAC-AUTH-01..28; SCR-G06 | Retirement authority/source/continuity remain OPEN |
| Active Mission / Pickup / Custody | MAC-01..40; OP-06..09/29/34; LOG-582 | Preserve recognized Custody and immutable accepted execution lineage |
| Return and receiving | OP-25..29/34; LOG-584; Return/Stock contract | Arrival, receipt, inspection and stock acknowledgement remain separate |
| Audit provenance and security | LOG-487; ASR-01..12; SCR-G07 | All clauses remain NOT CLOSED; proof obligations NOT RUN |
| Cause / Hold / exception movement | LOG-557; H-A; FH-C/FH-F; CDL; SFA; CEB; LOG-583 | No movement exception, Cause transition or Hold release inferred |

No proof, contradiction, owner-request or dispatch identifier is added, renamed, executed, closed or promoted.

## 8. Gate and execution status

- LOG-557, SCR-G06 and SCR-G07 remain OPEN.
- LOG-487 remains PROPOSED / cross-cutting closure preparation; ASR-01..12 remain NOT RUN / BLOCKED-POLICY.
- G3/G4: NO-GO; G5: PARTIAL; G8: NO-GO; G10: NO-GO; G11: NOT RUN; G12: NO-GO.
- H4-PREPARE remains documentation-only; H4-EXECUTE remains NO-GO.
- H5/H6/H7 remain NOT APPROVED.
- FAC/FH/CDL/SFA/CEB/MAC/OP/PG proof statuses remain NOT RUN / NOT EXECUTED.
- No owner/source/provider was contacted; no external evidence was received or qualified.
- No code, API, key, FK, index, constraint, DDL, ORM, schema, Migration, query, test, CI or runtime operation was created or executed.

## 9. Next bounded work

Continue H4-PREPARE with repository-local consistency review of audit/recovery lineage against Cause/Hold disposition and active Shipment/Custody correction paths, reusing LOG-487, ASR-01..12, LOG-557, H-A, FAC, FH, CDL, SFA, CEB and OP anchors. Do not choose audit outage completion policy, retention periods, retirement authority, emergency actor, physical design or runtime gates.
