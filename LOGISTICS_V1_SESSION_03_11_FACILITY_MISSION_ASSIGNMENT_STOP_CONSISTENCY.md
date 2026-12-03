# Session 03.11 — Facility References in Mission / Assignment / Stop Execution Lifecycle Consistency

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `082a167d4450c33e2d425750067f21ed99dde7a5` (Session 03.10)
- Related decisions: LOG-551, LOG-554, LOG-563, LOG-564, LOG-565, LOG-566, LOG-580; proposed decision LOG-581.
- Reviewed: canonical Architecture and Data Model; Sessions 02.93–02.96 and 03.09–03.10; Facility identity/cardinality framework; Facility relationship/source/authorization proof families; Mission/Assignment/Stop command contract; existing operational proof index and roadmap.

## 1. Outcome

The reviewed Facility identity/lifecycle rules and Mission/Assignment/Stop execution contract are compatible. No new normative contradiction was established. This session adds a bounded cross-reference clarification so a Facility reference used by a Stop cannot be mistaken for identity, authorization, availability, physical presence or Custody evidence.

This is a logical consistency clarification only. It does not select a physical Facility key, Facility-to-premises cardinality, universal relationship cardinality, stop/Facility schema, route algorithm, authorization engine or runtime behavior.

## 2. Binding logical clarifications

### 2.1 Meaning and scope of a Stop-to-Facility reference

1. A Stop's Facility reference identifies the Logistics-recognized operational Facility boundary against which the planned work is organized. It does not make the Stop, Mission, Shipment or Assignment the owner of Facility identity.
2. The reference does not establish that the actor is authorized, the Facility is available/open, the Courier is physically present, a Shipment is at that Facility, or any Custody transfer has occurred. These are independently evaluated facts.
3. Facility identity is not inferred from Store identity, owner/operator/tenant, address, coordinates, physical-site equality or an external location identifier. Multiple logical Facilities may exist at one physical site; equal addresses or coordinates do not authorize automatic Stop grouping or identity coalescing.
4. A Stop may group Shipment work items only where the work items are explicitly bound to the same recognized Facility identity and the operation/scope is compatible under the applicable contract. Ambiguous or conflicting Facility mapping is not silently resolved by address, Store label or the newest external reference.
5. The Stop is a coordination view. Each Shipment work item retains its own Shipment, VendorOrder fulfillment identity, Assignment/Courier context, Attempt, readiness evidence, required assertions, outcome and Custody lineage. Stop aggregation cannot merge or replace those facts.

### 2.2 Availability and relationship authorization

1. Facility identity continuity, operational availability, Facility relationship lifecycle and action-specific authorization remain separate dimensions.
2. A Facility's open/closed/suspended/retired or other availability state may affect whether new or continuing work is eligible, but the state change alone does not advance, complete, cancel, reorder or reassign a Stop, Assignment or Shipment.
3. A recognized FacilityOwnership, FacilityOperatorAssignment or FacilityTenantAssignment is not a reusable permission. Each protected command must evaluate the exact actor, action, Facility, scope, relevant relationship/source revisions, temporal validity, evidence, Assignment/Shipment/Attempt state and applicable policy under Session 02.95.
4. Revocation, expiry, source correction or stale relationship evidence can block or require reconciliation of affected future commands. It does not erase previously accepted operations, retroactively rewrite a completed Stop, or transfer CurrentCustody.
5. Courier GPS, geofence, navigation arrival, QR/photo evidence or a Stop's Facility reference is not by itself a Facility authorization decision or Custody transition.

### 2.3 Facility lifecycle changes while work is planned or executing

1. Address/name/coordinate changes, ownership/operator/tenant changes and external-reference remapping do not by themselves create a new Facility identity or require a new Stop identity.
2. Relocation, split, merge, retirement or successor mapping requires an explicit governed continuity decision. The system must not silently replace the Facility reference in an accepted Mission manifest, accepted Stop plan or existing Attempt.
3. Where a governed lifecycle decision affects planned or in-flight work, the affected Shipment work items must be identified and evaluated under an authorized plan/command revision. Preserve the prior Facility reference, Mission/Stop plan revision, Attempt and evidence lineage.
4. A successor Facility mapping is not proof that the predecessor's work was completed, that a Courier arrived at the successor, that a Shipment moved, or that Custody transferred. Any physical movement or handoff must satisfy its own established proof contract.
5. A Facility retirement/closure cannot erase historical references. Drain/disposition of in-flight work, CustodyUnits, Causes, Holds and evidence remains subject to the existing owner/authority and movement gates; this session adds no retirement policy or exception.

### 2.4 Stop progression and custody

The following remain non-substitutable:
- Facility identity/reference;
- Facility operational availability;
- relationship recognition and action-specific authorization;
- planned Stop order and accepted plan revision;
- Courier navigation/presence or arrival assertion;
- Store readiness;
- Store handover;
- Courier receipt and recognized Custody transition;
- recipient challenge/proof and physical delivery handoff;
- Shipment outcome and derived Stop/Mission completion.

Stop progression is derived only from its explicitly defined Shipment work-item completion criteria. A partial Stop remains partial; a Stop or Mission cannot claim completion while a required Shipment work item is unresolved. Stop reordering after a relevant attempt/physical operation begins remains an authorized revision preserving prior plan and attempt lineage.

## 3. Existing proof crosswalk — no new identifiers

| Concern | Existing proof anchors | Session 03.11 use |
|---|---|---|
| Facility identity, continuity and relationship lifecycle | FAC-REL-01..18; PIC-01..10; SCR-G06 | Validate identity/reference semantics and preserve physical-key/cardinality blockers |
| Source assertion, revision, issuer and authority | FAC-SRC-01..26 | Validate Facility/party/scope mapping and temporal source lineage |
| Action-specific authorization and revocation | FAC-AUTH-01..28; MAC-36 | Confirm authorization is evaluated for the exact command and does not mutate prior Custody |
| Multi-Shipment Stop grouping and partial progress | MAC-06..08, MAC-31 | Preserve per-Shipment readiness, work-item and Pickup outcomes |
| Pickup assertions and Custody | MAC-09..20; OP-06..09 | Facility/Stop reference never substitutes for matching arrival, Store handover and Courier receipt |
| Delivery holder/recipient and independent Shipment outcomes | MAC-21..29; OP-10..24 | Preserve CurrentCustody holder and per-Shipment delivery/return result |
| Stop-plan revision/reordering and lifecycle conflicts | MAC-30, MAC-32, MAC-35, MAC-39, MAC-40 | Preserve accepted plan, attempt and unresolved-work lineage |
| Mission acceptance concurrency | MAC-01..05; PG-X04 | Keep exact offered manifest revision and one accepted Assignment |

All listed proof families retain their existing status: NOT RUN / NOT EXECUTED. This crosswalk does not create, rename, execute or close any proof case.

## 4. Open boundaries retained

- Facility physical identity/key/cardinality, uniqueness, FK direction and enforcement remain OPEN under SCR-G06/PIC-01..10.
- Facility-to-physical-premises mapping and universal site equivalence remain unselected.
- Facility relationship overlap, source precedence, legal effect, delegation and authorization evidence remain owner/source-gated.
- Facility availability taxonomy, operational hours, lifecycle transition authority and retirement drain criteria are not newly selected.
- Facility-to-Hold location/scope/movement behavior remains OPEN; LOG-557 remains OPEN and SCR-G06/SCR-G07 remain OPEN.
- No new route, stop-grouping optimization, geofence, ETA, concurrency or persistence policy is approved.

## 5. Gate and execution status

- G3/G4: NO-GO; G5: PARTIAL; G11: NOT RUN.
- H4-PREPARE: documentation-only; H4-EXECUTE: NO-GO.
- H5/H6/H7: NOT APPROVED.
- MAC/FAC/PIC/PG proof families: NOT RUN; OP-01..34: NOT EXECUTED.
- No owner/source/provider was contacted; no external evidence was received or qualified.
- No code, API, schema, key, FK, index, constraint, DDL, ORM, Migration, database query, test, CI or runtime operation was created or executed.

## 6. Next bounded work

Continue H4-PREPARE only with documentation-level reconciliation of the remaining Facility-dependent execution references and their existing proof/gate dependencies. Do not invent proof IDs, infer owner approval, reopen LOG-557, or promote any physical/runtime gate. Implementation remains unauthorized.
