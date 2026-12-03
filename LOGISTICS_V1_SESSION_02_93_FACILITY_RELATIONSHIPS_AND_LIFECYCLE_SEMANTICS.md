# Session 02.93 — Facility Relationships & Lifecycle Semantics
Date: 2026-11-29
Status: Accepted as a technology-neutral semantic boundary and proof framework only.

## 1. Purpose and scope

This session continues Facility architecture without waiting for the paused Cloud review. It defines the logical separation between Facility identity, physical place/location, ownership, operational authority, tenancy/occupancy, operational availability and CurrentCustody.

This document is not a legal opinion, does not assert that any real owner/operator/tenant/provider has been identified, and does not approve a business exclusivity policy. It does not select tables, fields, identifiers, keys, foreign keys, indexes, constraints, ORM models, API payloads, migrations, locking, transaction isolation or database technology.

## 2. Facility's logical meaning

For this architecture, Facility is treated as a Logistics-recognized operational node/boundary at which a CustodyUnit may be received, held, inspected, processed, staged or handed onward under an authorized operational contract.

This is a logical domain meaning, not a claim that Facility is identical to:
- a legal person or business;
- an owner, operator or tenant;
- a Store, merchant account or customer;
- a street address, building, parcel, GPS point or Geo object;
- a stock location or inventory ledger;
- the current holder of a CustodyUnit.

The exact relationship between a Facility and physical premises remains open. One physical site may contain multiple operational Facilities; whether one Facility can span multiple physical places, and under what continuity rules a relocation preserves Facility identity, require explicit domain policy. Address, coordinates and external place references must never be used as an implicit canonical Facility identity.

The leading identity candidate remains a globally stable opaque Logistics identity. This is not a physical-key or identity freeze. External IDs remain source-qualified references, not canonical identity.

## 3. Separate relationship concepts

### 3.1 FacilityOwnership

FacilityOwnership expresses an ownership/title/economic-interest claim over a Facility or an explicitly scoped part/interest in it.

It does not, by itself, establish:
- operational control or permission to perform Logistics actions;
- exclusive ownership or a single-owner rule;
- custody of any CustodyUnit;
- authority to classify/resolve a Cause or release FacilityHold;
- authority to act for another legal person without valid delegation.

Co-ownership, fractional interests, beneficial/legal title distinctions, liens and jurisdiction-specific legal effects are not inferred. They require authoritative legal/business policy.

### 3.2 FacilityOperatorAssignment

FacilityOperatorAssignment expresses an authorized operational responsibility for a Facility or a defined scope, function, area, service or time window.

It does not imply:
- ownership or tenancy;
- universal or exclusive operational control;
- that every employee/agent of the operator has authority for every action;
- authority to release a Hold, resolve a Cause, change custody or mutate stock.

More than one operator may be logically possible where scopes, functions or time windows do not conflict. Whether overlapping assignments are permitted for the same scope is a policy decision, not a universal invariant.

### 3.3 FacilityTenantAssignment

FacilityTenantAssignment expresses an occupancy/use/contractual right over a Facility or a defined scope and period.

It does not imply ownership, operational authority, custody, stock ownership or a Logistics permission grant. Multiple tenants, partial-area occupancy, shared use and exclusive-use arrangements are possible policy shapes; none is universally selected.

### 3.4 CurrentCustody

CurrentCustody expresses the currently recognized physical custody holder for a particular CustodyUnit, based on the accepted custody lineage and transfer proof.

It is not:
- FacilityOwnership;
- FacilityOperatorAssignment;
- FacilityTenantAssignment;
- physical presence/location;
- an inferred consequence of a Facility being open or assigned an operator.

A CustodyUnit can be physically observed at a Facility without a valid custody transfer having completed. Until the required handoff/receipt contract is satisfied, the previously recognized custody holder remains recognized. Facility presence, operator assignment, tenant occupancy, dispatch assignment or a location update cannot silently rewrite custody.

CurrentCustody remains subject to the established Shipment/CustodyUnit-specific custody contracts and is not redesigned by this session.

## 4. Relationship record semantics

The following are logical requirements for every material relationship assertion, not a shared physical schema:

1. Identify the relationship kind and the exact Facility identity.
2. Identify the parties/subjects and the scope of the relationship. Scope may be whole-Facility or a governed subset; the supported scope vocabulary remains to be defined.
3. Identify the asserting source, issuer/authority basis and evidence lineage.
4. Distinguish when the relationship is claimed to be effective from when Logistics received/recorded the assertion. Late arrival must not rewrite the historical fact silently.
5. Preserve the exact decision/revision and any correction, contest, supersession or termination lineage.
6. Define the actor/capability authorized to create, approve, suspend, amend or terminate that relationship.
7. Define the consequences for future operations separately from the treatment of in-flight Missions, Shipments, CustodyUnits, Causes and Holds.

A correction is a new attributable fact/revision; it must not silently overwrite the historical assertion. A source's statement that an assignment ended is evidence for Logistics to evaluate, not automatic proof that all dependent operations or custody have ended.

Exact temporal interval convention, time-zone policy, retroactivity rules, source precedence and legal effective-time semantics remain open until source/owner contracts are known.

## 5. Relationship overlap and cardinality

No universal one-owner, one-operator or one-tenant invariant is approved.

The governing rule is relationship-kind- and scope-specific:

- Ownership overlap is governed by the applicable legal/business title model; Logistics must not invent exclusivity or fractional allocation.
- Operator overlap is evaluated by operational scope, capability, function and effective time. Overlap that is permitted by policy is not a conflict; conflicting authority for the same action/scope/time must not be resolved by last-write-wins.
- Tenant overlap is evaluated by occupancy/use scope and contract. Distinct scopes may coexist; incompatible claims over the same exclusive scope require authoritative adjudication.
- A relationship's existence does not imply that its party is an authorized actor for a requested operation. Action authority, delegation, authentication and revocation remain separate checks.
- When the governing policy or scope is missing, ambiguous or contradictory, the affected operation must be blocked or escalated rather than selecting an arbitrary relationship.
- A change to one relationship kind must not cascade into another relationship kind without an explicit, evidenced transition.

No database cardinality, unique predicate or overlap-exclusion strategy is selected.

## 6. Facility lifecycle and continuity

Facility identity continuity, operational availability and relationship lifecycles are separate dimensions. Do not compress them into one universal status enum.

### 6.1 Establishment and activation

A Facility identity must be established through an attributable, authorized domain decision. Existence of an address, Store, tenant, operator or external reference alone does not create a canonical Logistics Facility.

Operational activation is a separate readiness decision. An identified Facility may be not-yet-operational, temporarily unavailable, restricted or closed without its identity disappearing.

### 6.2 Suspension and temporary closure

Temporary closure or suspension affects only the explicitly governed operational capabilities and effective scope. It does not automatically:
- terminate ownership, operator or tenant relationships;
- transfer CurrentCustody;
- resolve Cause or release FacilityHold;
- cancel a Mission or Shipment;
- erase historical evidence.

Treatment of new intake and in-flight work requires an operation-specific policy. Unresolved custody and safety restrictions must be reconciled before affected operations resume.

### 6.3 Retirement

Retirement is a controlled cessation of future Facility operations, not deletion of identity or history.

Before retirement is considered complete, the responsible process must account for:
- open Missions/Assignments and pending handoffs;
- CustodyUnits physically present or still attributed to the Facility;
- active Causes and FacilityHolds whose scope references the Facility;
- returns, claims, evidence preservation and legally required records;
- relationship termination or successor arrangements.

Retirement must not cascade-delete historical references, evidence, custody lineage or unresolved restrictions. The exact drain criteria and authority are owner-gated.

### 6.4 Reopening and continuity

Reopening the same Facility identity is valid only when the domain authority confirms continuity of the same operational Facility. A changed owner, operator, tenant, address or coordinate does not by itself prove either continuity or a new identity.

Where continuity is uncertain, the system must preserve the old identity and require an explicit decision whether to reactivate it or establish a successor Facility. No automatic identity reuse is permitted based only on matching names or addresses.

### 6.5 Relocation, split and merge

A physical relocation may preserve or break Facility identity depending on the operational/legal continuity policy; this is not inferred from a coordinate or address change.

A split or merge must preserve predecessor history and explicitly identify successor relationships. It must not rewrite old custody, ownership, operator, tenant, Cause or Hold records as if the successor had always existed. Allocation of in-flight CustodyUnits, active restrictions, contracts and evidence to successor Facilities requires an authorized, scope-specific transition.

The successor graph's cardinality and legal meaning remain open.

## 7. Cross-domain invariants

1. Facility identity is independent of owner, operator, tenant, physical location and CurrentCustody.
2. FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment are distinct relationship kinds with independent authority and lifecycle.
3. CurrentCustody is CustodyUnit-scoped and changes only through the established custody-transfer proof, not through Facility relationship changes.
4. A physical-location observation is not proof of custody, ownership, tenancy or operating authority.
5. An operator/tenant/owner relationship is not a universal permission grant. Authorization is action-, scope- and time-specific.
6. Ending or changing one relationship does not silently end another relationship or alter Facility identity.
7. Facility suspension/closure/retirement does not silently resolve Cause, release FacilityHold or clear custody.
8. FacilityHold remains anchored to CustodyUnit under H-A; this session does not introduce a Facility-anchored Hold or mandatory Facility-Hold cardinality.
9. Facility references in Cause applicability remain scope/provenance facts. LOG-557 remains OPEN; no A/B/C option or destination-receipt policy is approved here.
10. Historical assertions and custody evidence remain attributable and auditable; correction is additive and preserves supersession lineage.
11. Missing, conflicting, stale or unknown authority/scope must not be converted into an affirmative permission.
12. No direct dependency on PM/Product models, Stores models or inherited migrations is introduced by these semantics.

## 8. Deterministic adversarial scenarios

The following are proof specifications, not executed tests:

- FAC-REL-01: two valid co-owner assertions coexist where policy permits; no false single-owner rejection.
- FAC-REL-02: incompatible ownership claims for the same exclusive scope/time are preserved and escalated, not last-write-wins.
- FAC-REL-03: two operators hold distinct permitted scopes at the same time without cross-scope authority leakage.
- FAC-REL-04: overlapping operator assignments for the same exclusive action/scope are rejected or quarantined under the approved policy.
- FAC-REL-05: a tenant's occupancy assertion does not grant operator or Hold-release capability.
- FAC-REL-06: operator termination does not terminate ownership or tenant rights.
- FAC-REL-07: ownership transfer does not transfer CurrentCustody or rewrite custody lineage.
- FAC-REL-08: late-arriving relationship evidence is recorded with both effective and recorded-time semantics; prior decisions remain traceable.
- FAC-REL-09: correction/withdrawal supersedes the exact assertion but does not erase prior evidence or silently rewrite accepted decisions.
- FAC-REL-10: two concurrent relationship changes cannot leave an ambiguous authoritative assignment where policy requires exclusivity.
- FAC-REL-11: revocation or expiry of actor delegation blocks a later sensitive action even if an old operator assignment remains visible.
- FAC-REL-12: a CustodyUnit observed at a Facility without completed handoff does not change recognized CurrentCustody.
- FAC-REL-13: Facility closure/retirement with an outstanding CustodyUnit, Cause or Hold cannot silently complete or cascade-delete history.
- FAC-REL-14: reopening reuses the same identity only after an explicit continuity decision; otherwise successor identity and lineage are retained.
- FAC-REL-15: split/merge preserves predecessor references and requires explicit disposition for every affected in-flight unit/restriction.
- FAC-REL-16: multiple Facilities at one physical site do not collide merely because address/coordinates match.
- FAC-REL-17: relocation does not automatically change identity, Cause scope, Hold state or CurrentCustody.
- FAC-REL-18: contradictory source assertions about owner/operator/tenant remain separately attributable until authorized adjudication.

All FAC-REL oracles are NOT RUN.

## 9. Decisions intentionally left open

The following require owner/source/legal or later proof closure:

- authoritative definition of Facility as an operational node and the exact handling capabilities it represents;
- relationship scopes and whether any ownership/operator/tenant scope is exclusive;
- co-ownership, beneficial title, delegation and legal representation semantics;
- tenant occupancy granularity and shared/exclusive use policy;
- authoritative sources, issuer identity, evidence admissibility and correction/retroactivity rules;
- which actors may create/approve/suspend/terminate each relationship;
- Facility-to-physical-site cardinality, multi-site Facility possibility and relocation continuity;
- retirement drain criteria, reopening authority and split/merge successor policy;
- operation-specific behavior for active Mission, Shipment, CustodyUnit, Cause and FacilityHold during closure or transition;
- identity/delegation/revocation proof, audit/privacy/retention and PostgreSQL physical enforcement.

These questions must not be answered by choosing a database schema or by assuming a legal rule.

## 10. Gate status

- LOG-563 records this semantic boundary/proof framework only.
- LOG-557 remains OPEN and unchanged.
- SCR-G06 and SCR-G07 remain OPEN.
- H2 remains externally blocked for Identity/OTP and Notifications owner/provider confirmation.
- H4-EXECUTE remains BLOCKED; no Logistics-owned executable Facility target or approved physical candidate exists.
- SFA/CDL/CEB/CSI and FAC-REL proof families are NOT RUN.
- Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.
- No code, ORM, API, schema, key, FK, index, constraint, Migration, database query or executable test was changed or run.

## 11. Next stage

Continue with Facility relationship authority and source contracts: identify the minimum source/issuer/evidence obligations for ownership, operator and tenant assertions, while keeping actual source names and legal policy owner-gated. Then reconcile Facility-to-physical-site/location semantics and retirement/successor transitions before any physical design work.
