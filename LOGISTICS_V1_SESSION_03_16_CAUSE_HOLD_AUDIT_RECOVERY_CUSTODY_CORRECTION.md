# Session 03.16 — Cause / Hold / Audit / Recovery / Shipment-Custody Correction Lineage

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `c7cbc866a3a31e025ffeb19e541e807cef37b1c2` (Session 03.15 / LOG-585)
- Type: repository-local, documentation-only semantic consistency review
- Reviewed: Sessions 03.13–03.15; LOG-487 Audit/Security/Retention Proof Specification; Operational Proof Matrix; canonical Architecture, Data Model, Integration Contracts and Decision Log; Cause/Hold (FH-C/FH-F/CDL), evidence (CEB), source/authority (SFA), Facility (FAC), Custody/Mission (MAC), operation (OP) and audit/security (ASR) anchors.
- Related: LOG-466, LOG-487, LOG-518, LOG-557, LOG-585; H-A; SCR-G06/SCR-G07; FH-C/FH-F; CDL; SFA; CEB; MAC-01..40; OP-01..34; ASR-01..12.

## 1. Outcome

No new normative contradiction was established. Cause assertion/disposition, FacilityHold lifecycle, audit provenance, exception/recovery, Shipment execution and recognized CurrentCustody remain compatible only when correction is append-only, attributable, scoped to the original fact and independently authorized.

This is a logical consistency clarification only. It does not choose Cause policy, Hold release authority, correction authority, audit repair/outage semantics, retention, a new event/entity/schema, or physical/runtime behavior.

## 2. Cause assertion, disposition and correction

1. A Cause assertion is a claim with source/provenance; it is not, by itself, a qualified finding, disposition, scope transition or physical observation.
2. Qualification, classification, disposition, applicability scope and later correction/revocation remain distinct lineage facts. A correction must identify the exact Cause and the decision/assertion it supersedes or qualifies.
3. A corrected source record does not silently rewrite the original assertion, erase its evidence, or retroactively make an earlier action authorized. Preserve both the original and the correction, including actor/source, revision, effective scope, rationale and links between them as logical obligations.
4. A Cause disposition applies only to its exact Cause and governed scope. It does not resolve sibling Causes or establish that a CustodyUnit is safe to move, receive, inspect, return or restock.
5. Facility context is not a replacement for CustodyUnit identity. Assertion-time Facility, currently recognized Facility context and proposed destination remain separate.
6. LOG-557 remains OPEN; no A/B/C scope-transition policy, destination-receipt predicate or emergency movement exception is approved.

## 3. FacilityHold lifecycle and release

1. H-A remains binding: at most one active FacilityHold per CustodyUnit. Multiple Causes may contribute to the aggregate; historical Hold lifecycles remain distinguishable.
2. Cause correction, reclassification, revocation or resolution changes only the exact Cause lineage and its governed applicability. It does not automatically release, reopen, transfer or narrow the aggregate Hold.
3. Hold release eligibility requires a complete current view of all applicable blocking Causes, concurrent additions, conflicts and successor/correction lineage. Eligibility is not a release event.
4. A release remains a separate authorized operation with its own actor, scope, decision point, current-state revalidation and attributable outcome under the still-open policy/physical proof requirements.
5. A correction to an audit record or a recovery-case closure cannot manufacture a Hold release. A missing or delayed release acknowledgement remains unresolved; do not infer release from the Cause change.
6. No new Facility-wide Hold, automatic expiry, automatic Hold migration, or schema/cardinality change is introduced.

## 4. Audit provenance and evidence repair

1. Audit provenance records who/what asserted or changed a fact, under which recorded source/revision and operation lineage. It is not the authority basis for the underlying business action unless an independently approved policy explicitly says so.
2. Audit persistence success does not prove that the corresponding Cause disposition, Hold release, Shipment transition or Custody transfer completed.
3. Missing, delayed, duplicated, reordered or conflicting audit evidence is an evidence-integrity/reconciliation condition. Its absence does not prove that no side effect occurred; its presence does not independently prove physical truth.
4. Audit repair/reconstruction must be distinguishable from the original contemporaneous record. It must preserve repair actor, reason, source evidence, confidence/qualification, time of repair and references to affected original records as logical obligations. It must not be backdated or represented as original event capture.
5. A repair may restore traceability or record an adjudication; it cannot invent a Cause disposition, Hold release, Store receipt, stock acknowledgement, NO_HANDOVER or Custody transfer.
6. LOG-487 remains PROPOSED; ASR-01..12 remain NOT RUN / BLOCKED-POLICY; SCR-G07 remains OPEN. No audit outage completion predicate, retention class/duration, legal hold, erasure, backup, access/export or repair authority is selected.

## 5. Exception/recovery and operation identity

1. An exception/recovery case is a controlled review/workflow record. Its status, notes, assignment or closure is not a domain transition and does not grant authority.
2. The case must preserve exact references to the affected CustodyUnit, Cause/Hold lineage, Shipment, Mission/Stop/Attempt, Facility context, original command/operation identity and relevant evidence where applicable.
3. Reconciliation of UNKNOWN must resolve the original stable operation identity using authoritative evidence from the owner of that operation. It may establish only that operation's outcome.
4. Same-identity/same-content replay follows the existing idempotency contract; conflicting same-identity content is quarantined. A new operation identity must not bypass unresolved UNKNOWN, a rejected command, expired authority or a conflicting result.
5. A recovery decision may record a recommendation or authorize a later action only if that later action independently satisfies its own actor, authority, scope, current-state and evidence requirements. The case itself is not a capability.
6. Audit repair and operational recovery are separate: fixing a record does not complete an operation; completing a review does not prove a physical event.

## 6. Shipment / Custody correction and compensation

1. CurrentCustody remains the last recognized, valid Shipment-scoped holder/location state. A disputed or incomplete event does not silently replace it.
2. If a Pickup, handoff, delivery, return receipt or other Custody-changing operation is UNKNOWN, preserve the last recognized Custody and reconcile the original operation identity. Do not infer NO_HANDOVER, successful handoff, delivery, return receipt or permission to reassign.
3. A correction to a Shipment/Attempt/Custody history must be a new attributable correction/adjudication linked to the exact original event and affected scope. It must preserve the original event, contradictory evidence and resulting recognized-state decision.
4. A compensating action is a new, separately authorized business operation with its own identity and evidence. It is not a destructive rewrite or a retroactive claim that the original operation never occurred.
5. Reversing a commercial instruction, correcting a source snapshot, closing an Assignment or repairing audit history cannot by itself transfer physical Custody. Only the already-defined Shipment-scoped delivery, valid two-sided handoff or independently authorized/proven return/disposition path can change recognized Custody.
6. Store receipt, inspection, stock disposition/acknowledgement and commercial refund remain separate owner-controlled facts. A corrected Logistics record cannot substitute for Stores/Product acknowledgement or Orders' commercial decision.

## 7. Non-substitution matrix

| Fact / record | May establish | Must not be inferred |
|---|---|---|
| Cause assertion | A claim and its source lineage | Qualified truth, disposition, safe movement |
| Cause correction/revocation | A later attributable assessment of that exact Cause | Erasure of original evidence, automatic Hold release |
| Cause disposition | Outcome for the exact Cause/scope | Resolution of sibling Causes or physical Custody |
| Hold release eligibility | Conditions for separate release review | Confirmed release |
| Hold release event | Aggregate Hold lifecycle outcome under its authority | Custody transfer, stock restoration or refund |
| Audit record / repair | Recorded provenance or later reconstruction | Authority or independent physical truth |
| Recovery-case closure | Closure of the review workflow | Cause disposition, Hold release or domain completion |
| UNKNOWN reconciliation | Outcome of the original operation when authoritative | Replacement operation or unrelated state transition |
| Correction/adjudication | Attributable successor interpretation of an exact prior record | Destructive rewrite of accepted history |
| Compensating operation | A distinct new authorized action | Proof that the original action did not occur |
| GPS / arrival / operator note | Bounded observation or assertion | Handoff, receipt, NO_HANDOVER or Custody transfer |

## 8. Existing proof crosswalk — no new IDs

| Concern | Existing anchors | Session 03.16 disposition |
|---|---|---|
| Cause lifecycle, source and scope | CDL; CEB; LOG-557; LOG-518 | Assertion, qualification, disposition and correction remain distinct; policy OPEN |
| Aggregate Hold and concurrency | H-A; FH-C/FH-F; LOG-466 | H-A unchanged; release requires separate authorized revalidation; enforcement NOT RUN |
| Audit provenance, repair and security | LOG-487; ASR-01..12; SCR-G07 | Repair is not original capture or domain completion; obligations NOT RUN / BLOCKED-POLICY |
| Facility authority/source context | FAC-REL/FAC-SRC/FAC-AUTH; SCR-G06 | No new source, identity or authority rule |
| Pickup / Shipment / CurrentCustody | MAC-01..40; OP-06..09/25..29/34 | Preserve last recognized Custody; original UNKNOWN operation remains controlling |
| Recovery and command identity | Session 02.96; OP-34; SFA | Case closure is not operation outcome or authority |

No proof, contradiction, owner-request or dispatch identifier is added, renamed, executed, closed or promoted.

## 9. Gate and execution status

- LOG-557, SCR-G06 and SCR-G07 remain OPEN.
- LOG-487 remains PROPOSED; ASR-01..12 remain NOT RUN / BLOCKED-POLICY.
- G3/G4: NO-GO; G5: PARTIAL; G8/G10/G12: NO-GO; G11: NOT RUN.
- H4-PREPARE remains documentation-only; H4-EXECUTE remains NO-GO.
- H5/H6/H7 remain NOT APPROVED.
- H-A remains binding; physical enforcement and all FAC/FH/CDL/CEB/SFA/MAC/OP/ASR/PG proofs remain NOT RUN / NOT EXECUTED.
- No owner/source/provider was contacted; no external evidence was received or qualified.
- No code, API, key, FK, index, constraint, DDL, ORM, schema, Migration, query, test, CI or runtime operation was created or executed.

## 10. Next bounded work

Continue H4-PREPARE with a repository-local closure-readiness crosswalk for the existing Cause/Hold, audit/security and Custody correction obligations: identify exact owner/source evidence still absent, distinguish policy questions from executable proof prerequisites, and ensure no existing proof anchor is duplicated. Do not select retention, audit outage, correction authority, Hold release policy, movement exception, physical design or runtime gate.
