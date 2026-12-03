# Session 03.13 — Facility / Cause / Hold / Exception-Recovery Consistency

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `7f1bdd63ec4b5178817b1a728ba603dc5dc4a15c` (Session 03.12 HEAD)
- Type: repository-local, documentation-only semantic consistency review
- Related: LOG-466, LOG-487, LOG-518, LOG-552..LOG-582; H-A; LOG-557; SCR-G06/SCR-G07; FAC-REL/FAC-SRC/FAC-AUTH; FH-C/FH-F; CDL; SFA; CEB; OP-01..34.
- Reviewed: canonical Architecture, Data Model, Integration Contracts, Decision Log and Roadmap; Sessions 02.82–02.95; Cause lifecycle/evidence standards; Facility identity/relationship/authority contracts; Custody/FacilityHold concurrency proof; Sessions 03.09–03.12.

## 1. Outcome

No new normative contradiction was established. The existing model is consistent when five distinct facts remain separate:

1. Facility identity and lifecycle;
2. Cause identity, source lineage, disposition and applicability scope;
3. FacilityHold aggregate lifecycle;
4. CustodyUnit's recognized CurrentCustody;
5. exception/recovery workflow and its operation outcome.

This session records cross-document consistency only. It does not choose a Facility-to-Cause schema, Facility-to-Hold relationship, movement policy, exception authority, emergency override, destination policy, or physical concurrency mechanism.

## 2. Facility / Cause binding

1. A Cause remains bound to its exact CustodyUnit and immutable assertion/decision lineage. Facility is contextual scope where the qualified Cause policy says so; it is not a substitute for CustodyUnit identity.
2. Preserve separately: assertion-time Facility/scope, currently observed or recognized Facility context, and any proposed destination Facility/scope. These facts must not overwrite one another.
3. Facility address, coordinates, Store label, operator/tenant/owner relationship, dispatch assignment or external location reference cannot identify or rebind a Cause.
4. A Facility relocation, split, merge, retirement, successor mapping or source correction does not itself resolve a Cause, change its applicability, release a Hold or move Custody.
5. A unit-wide or unknown-scope Cause cannot be narrowed to Facility-local by inference. A Facility-local Cause cannot be silently moved to another Facility.
6. LOG-557 remains OPEN. Option C remains a recommendation only; no A/B/C policy or destination-receipt rule is approved. Until an authorized disposition exists, a proposed scope transition does not take effect; UNKNOWN movement/receipt leaves the recognized scope unchanged.

## 3. FacilityHold / H-A consistency

1. FacilityHold remains logically anchored to CustodyUnit, not to Facility identity. Facility is a relevant scope/context fact, not a new Hold identity component.
2. H-A remains binding: at most one active FacilityHold per CustodyUnit. Multiple distinct Causes may contribute to that one aggregate; sequential historical Hold lifecycles remain distinguishable.
3. Cause resolution or scope change affects only the exact Cause and its governed applicability. It does not automatically release the aggregate Hold.
4. Hold release eligibility requires a current complete view of all applicable blocking Causes, conflicts, successors and concurrent additions. Eligibility is not release.
5. Hold release remains a separate authorized operation that revalidates the aggregate at its authoritative decision point. A late replay or stale view cannot silently release/reopen a Hold.
6. No universal Facility-wide Hold, automatic Hold transfer, automatic expiry, or automatic follow-the-CustodyUnit rule is introduced. Facility-to-Hold location/scope and movement behavior remain OPEN.

## 4. Exception / recovery consistency

1. Exception/recovery is a coordination and review path, not a new source of Facility authority, Cause disposition, Hold release, or Custody.
2. A recovery case must preserve references to the exact CustodyUnit, Cause/Hold lineage, Facility context, Shipment/Attempt where applicable, and original operation identity. A generic case status or operator note cannot replace those facts.
3. Reconciliation of an UNKNOWN command determines that command's outcome only. It does not implicitly resolve the Cause, release the Hold, transfer Custody, authorize movement or complete a return.
4. Retry/replay uses the original stable operation identity. Same-identity/same-content replay converges; same-identity conflicting content is quarantined. A new operation identity must not be used to bypass UNKNOWN or a failed authorization.
5. If required source, authority, evidence, custody receipt or operation acknowledgement is unavailable, the affected protected action remains blocked/indeterminate and enters the existing review/escalation path. No emergency actor or override is inferred.
6. A recovery decision may authorize a future action only when its own actor, scope, authority, evidence and policy requirements are independently satisfied. The recovery record itself is not a grant.
7. Preserve accepted history and adverse/contradictory evidence. Corrections and adjudications append attributable lineage; they do not erase prior Cause, Hold, Custody or operation outcomes.

## 5. Non-substitution matrix

| Fact / event | May establish | Must not be inferred |
|---|---|---|
| Facility identity/lifecycle change | Facility continuity or governed successor context | Cause disposition, Hold transfer/release, Custody movement |
| Cause assertion/source revision | A claim and its source lineage | Qualified truth, classification, resolution or Hold release |
| Cause resolution | Disposition of that exact Cause | Resolution of sibling Causes or release of aggregate Hold |
| Cause scope transition | Changed applicability only after authorized confirmed transition | Cause deletion/resolution, Hold release or destination safety |
| Active FacilityHold | Aggregate restriction for the CustodyUnit under applicable blocking Causes | Universal ban on all movement or Facility-wide suspension |
| Hold release eligibility | Conditions appear satisfied for separate release review | Confirmed release |
| Recovery/reconciliation case | Controlled review and traceability | Authority, successful command, physical receipt or custody transfer |
| UNKNOWN operation reconciliation | Outcome of the original operation when authoritatively established | Permission to create a replacement operation or infer success |
| Facility presence / GPS / address | A bounded location observation | Custody transfer, Cause scope transition or destination receipt |
| Return arrival / Store receipt | The separately evidenced physical event | Inspection, stock disposition or automatic Hold release |

## 6. Existing proof crosswalk — no new IDs

| Concern | Existing anchors | Result |
|---|---|---|
| H-A and concurrent Cause/Hold operations | LOG-466; FH-C/FH-F | H-A unchanged; physical enforcement and concurrency proofs remain NOT RUN |
| Cause lifecycle and scope | CDL-01..10; LOG-557 | No scope policy selected; Option C remains unapproved |
| Evidence qualification and binding | LOG-518; CEB | Qualification remains distinct from authority and disposition |
| Facility identity/source/authorization | FAC-REL-01..18; FAC-SRC-01..26; FAC-AUTH-01..28; SCR-G06 | No new identity, authority or cardinality rule |
| Recovery and audit/security | SFA; LOG-487; SCR-G07 | Existing audit/security/privacy gates remain open |
| Pickup, custody, return and unknown outcomes | MAC-01..40; OP-01..34; PG-X01..X08; EXT-X01..X03 | All existing proof statuses unchanged |

No proof, contradiction, owner-request or dispatch identifier is added, renamed, executed, closed or promoted.

## 7. Gate and execution status

- LOG-557, SCR-G06 and SCR-G07 remain OPEN.
- G3/G4: NO-GO; G5: PARTIAL; G11: NOT RUN.
- H4-PREPARE remains documentation-only; H4-EXECUTE remains NO-GO.
- H5/H6/H7 remain NOT APPROVED.
- FAC/FH/CDL/SFA/CEB/MAC/PG proofs remain NOT RUN; OP-01..34 remain NOT EXECUTED.
- No owner/source/provider was contacted; no external evidence was received or qualified.
- No code, API, key, FK, index, constraint, DDL, ORM, schema, Migration, query, test, CI or runtime operation was created or executed.

## 8. Next bounded work

Continue H4-PREPARE with a repository-local review of the remaining cross-domain return/receiving and Facility retirement/drain references, reusing existing proof and decision anchors. Do not select movement or emergency policy, invent proof IDs, infer owner approval, or promote any physical/runtime gate.
