# Session 03.12 — Facility Authority Revocation with Active Assignment / Custody Consistency

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `96c36721fb58adb5db4c299a94825a7a70169e10` (verified Session 03.11 HEAD)
- Related decisions: LOG-563, LOG-564, LOG-565, LOG-566, LOG-576, LOG-578, LOG-579, LOG-581; proposed decision LOG-582.
- Reviewed: canonical Architecture and Data Model; Facility source/relationship/authorization contracts (Sessions 02.93–02.95); Mission/Assignment/Stop command contract (Session 02.96); Assignment/Custody Handoff, Pickup/Cancellation/Custody and Return/Stock contracts; Sessions 03.05–03.11; FAC/MAC/OP proof inventories and H4 readiness dependencies.

## 1. Outcome

No new normative contradiction was established. Existing contracts already distinguish Facility relationship recognition, action-specific authorization, Assignment responsibility and physical Custody. This session reconciles their behavior when a Facility relationship or authorization is revoked, expires, becomes stale or disputed while a Mission/Assignment has future work or a Courier physically holds a Shipment.

The result is a bounded logical consistency clarification, not a new emergency policy, permission matrix, revocation grace period, source-precedence rule, physical concurrency design or implementation decision.

## 2. Binding cross-contract clarifications

### 2.1 Revocation is scoped to future protected commands, not retroactive history

1. A FacilityOwnership / FacilityOperatorAssignment / FacilityTenantAssignment source or relationship change is not itself a Logistics command outcome. The change must be qualified under the existing source/issuer/authority contract and evaluated for the exact Facility, relationship kind, scope and effective time.
2. Loss, expiry, suspension, contest or staleness of a relationship/authority blocks or makes indeterminate only those future protected commands whose required capability depends on the affected relationship/scope. It does not automatically revoke unrelated capabilities or authorize them; every protected command is independently evaluated.
3. A Mission offer or accepted Assignment establishes operational task responsibility under its own contract. It does not grant Store-side or Facility-side authority, and Facility relationship recognition does not itself grant Courier assignment or physical Custody.
4. A command already authoritatively accepted at its defined decision/linearization point retains its attributable historical outcome. A later revocation does not silently rewrite that outcome, delete its evidence or retroactively change a completed Stop.
5. If acceptance may have occurred but acknowledgement is missing, the outcome remains UNKNOWN / RECONCILIATION_REQUIRED. Reconcile the original stable operation identity and relevant source/relationship revisions; do not infer acceptance or denial from timeout, a later revocation or client state.

### 2.2 Active Assignment with no proven Pickup

1. Before physical Custody transfer, reassignment/closure follows the existing sequential Assignment rules: the prior Assignment is explicitly closed/reconciled, and any successor Assignment is a distinct authorized commitment.
2. If Pickup is partial, contradictory or UNKNOWN, the system must not assume the Shipment remained at the Store. The Pickup/cancellation barrier and OP-06..09/25..26/34 remain controlling; no NO_HANDOVER or safe reassignment is inferred.
3. Revoking a Facility actor's capability does not itself cancel the Mission, close the Assignment, reorder Stops, create a successor Assignment or alter Shipment progress.
4. Affected Stop work is blocked or routed to reconciliation until an independently authorized path is established. Unaffected Shipment work or other Facility scopes may proceed only after their own command-specific authorization and preconditions are evaluated; there is no blanket Mission-wide allow or deny inferred from one relationship change.

### 2.3 Active physical Custody after authority loss

1. If a Courier is the recognized current Custody holder, revocation/expiry of Facility relationship or operational permission does not erase, transfer, duplicate or abandon that Custody.
2. The current recognized holder remains the Custody holder until a separately valid Shipment-scoped transition completes: recipient delivery, the established two-sided Courier-to-Courier handoff, or an independently authorized and proven return/disposition path.
3. Assignment cancellation, reassignment, a new Mission acceptance, Facility closure/retirement, GPS/location, dispatch state or relationship correction cannot substitute for release-and-receipt proof or another applicable Custody contract.
4. If the current holder can no longer perform a protected action, the Shipment remains under its last recognized Custody fact and enters controlled exception/reconciliation under existing authority. No emergency actor, unilateral takeover, abandonment, dual custody or automatic transfer is approved by this session.
5. A new Courier's Assignment is not physical receipt. The previous holder remains recognized until a valid handoff is reconciled; if the releasing holder cannot confirm, the existing exceptional-handoff review boundary applies and no automatic transfer is inferred.
6. Final Delivery Proof and Courier earning remain bound to the recognized physical holder and the existing per-Shipment lineage. A Facility authorization change alone neither qualifies nor disqualifies a historical delivery/earning event; dependent eligibility is reassessed only through the established attributable correction/review process.

### 2.4 Offline, delayed and stale commands

1. Offline capture/preparation is not authorization or command acceptance. A queued protected command arriving after revocation, expiry or source correction is evaluated under the existing server-authoritative rules and current qualified revision set; it is not automatically accepted using a stale client snapshot.
2. Original capture time, server receipt time, actor/session provenance, operation identity, Assignment/Attempt revision and evidence lineage remain distinct.
3. Duplicate same-semantic replay converges on the original operation; same-identity conflicting content is quarantined. No new operation identity may be invented to bypass an UNKNOWN outcome or revocation.
4. If the authority/source revision needed to decide the command is missing, stale, disputed or unavailable, the command is denied/indeterminate under the existing fail-closed policy; no protected side effect or Custody transition is inferred.

## 3. Non-substitution matrix

| Fact / event | May establish | Must not be inferred |
|---|---|---|
| Qualified relationship revocation/expiry | A changed source/relationship fact for its exact scope/time | Retroactive deletion of accepted history; Custody transfer |
| Facility authorization denial/indeterminate result | That exact protected command cannot proceed under current evaluated context | Automatic Mission cancellation or universal Facility shutdown |
| Accepted Assignment | Operational task commitment for its frozen manifest | Facility permission, Store handover or physical Custody |
| Confirmed three-fact Pickup | Store-to-Courier Custody transfer under its exact Shipment/Attempt | Continued Facility authorization for unrelated future commands |
| Courier-to-Courier Assignment change | New operational responsibility after authorized acceptance | Physical handoff or new Custody holder |
| Completed two-sided handoff | Custody transfer for the exact Shipment/handoff | Transfer of other Batch Shipments |
| Facility closure/retirement/location change | Facility lifecycle/availability fact | Assignment closure, Shipment movement, Custody transfer or safe destination |
| Offline queued command | Captured intent/evidence with provenance | Authorization or accepted/completed protected transition |
| UNKNOWN acknowledgement | Need for reconciliation of original operation | Success, rejection, NO_HANDOVER, reassignment permission or duplicate side effect |

## 4. Existing proof crosswalk — no new identifiers

| Concern | Existing proof anchors | Session 03.12 reconciliation |
|---|---|---|
| Relationship/source revocation and authority | FAC-SRC-01..26; FAC-AUTH-05..13, 16..24, 27..28 | Preserve exact source/issuer/revision/scope/time; no stale or revoked grant |
| Authorization vs Mission/Assignment | FAC-AUTH-09..13, 27..28; MAC-01..05, 35..36 | Assignment is not Facility permission; affected commands are re-evaluated |
| Revocation while Courier holds Custody | FAC-AUTH-12..13; MAC-09..20, 35, 39..40; OP-06..09 | Preserve current holder; no automatic reassignment or custody transfer |
| Pickup uncertainty and cancellation | OP-06..09, OP-25..26, OP-34; LOG-482; LOG-576 | UNKNOWN/partial Pickup blocks NO_HANDOVER and unsafe reassignment |
| Courier-to-Courier handoff | MAC-35, MAC-39..40; Assignment/Custody Handoff contract | Two-sided Shipment-scoped release and receipt; prior holder remains until confirmed |
| Delivery, return and earning | MAC-21..29; OP-10..24, OP-25..29, OP-34 | Keep recognized holder, recipient proof, return authority and per-Shipment earning lineage |
| Offline and stale operation replay | FAC-AUTH-18..24; MAC-32, MAC-35, MAC-39..40; OP-34 | Original operation identity, provenance and server-side reconciliation; no stale auto-acceptance |

All anchors are existing specifications only. No proof case is added, renamed, executed, closed or promoted; all retain their existing NOT RUN / NOT EXECUTED status.

## 5. Open owner/policy boundaries retained

- Actor classes, actual Facility capabilities, relationship relevance by action, delegation, source precedence, evidence qualification and legal effect remain owner/source-gated.
- Effective-time semantics, revocation ordering/grace, safe-harbor/emergency action, incapable/unreachable Courier procedure and escalation SLA remain OPEN; no emergency override is approved.
- Facility identity/cardinality, source-to-Facility/party mapping, overlap policy and physical enforcement remain OPEN under SCR-G06.
- Cause/Hold movement scope remains OPEN under LOG-557; SCR-G07 audit/security/privacy/retention policy remains OPEN.
- No universal Facility-wide suspension, automatic Mission cancellation, assignment transfer, custody transfer or earning reassignment is introduced.
- No new route, permission matrix, offline grant, transaction/locking policy or implementation baseline is selected.

## 6. Gate and execution status

- G3/G4: NO-GO; G5: PARTIAL; G11: NOT RUN.
- H4-PREPARE: documentation-only; H4-EXECUTE: NO-GO.
- H5/H6/H7: NOT APPROVED.
- FAC-REL/FAC-SRC/FAC-AUTH/PIC/MAC/PG proof families: NOT RUN; OP-01..34: NOT EXECUTED.
- LOG-557/SCR-G06/SCR-G07 remain OPEN.
- No owner/source/provider was contacted; no external evidence was received or qualified.
- No code, API, schema, key, FK, index, constraint, DDL, ORM, Migration, query, test, CI or runtime operation was created or executed.

## 7. Next bounded work

Continue H4-PREPARE with repository-local consistency review of the remaining Facility-to-Cause/Hold and exception/recovery references, reusing existing LOG-557, H-A, FAC, FH, CDL, SFA, CEB and OP anchors. Do not select movement/exception policy, invent proof IDs, infer owner approval or promote any physical/runtime gate.
