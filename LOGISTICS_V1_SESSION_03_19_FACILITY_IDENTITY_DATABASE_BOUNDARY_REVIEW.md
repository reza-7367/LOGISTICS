# Session 03.19 — Facility Identity / Database Boundary / Physical Readiness Review

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: Session 03.18 commit `1e3341ae3f2b0cf7aceefbeb5d39ff0e7216edf5`
- Type: documentation-only logical consistency and physical-readiness review
- Scope: Facility identity, relationship cardinality, FacilityHold/Cause anchors, cross-app persistence boundaries and PostgreSQL proof prerequisites
- Exclusions: no source-code audit outside this repository, no connected/other repository inspection, no database/catalog/data access, no schema proposal or implementation.

## 1. Executive result

The reviewed canonical Architecture, Data Model, Integration Contracts, Facility identity framework, composite-key evidence worksheets, physical candidate comparison and readiness matrix are consistent on the principal logical boundaries. No new normative contradiction or new decision is justified.

The review also corrects an important status nuance: the historical prose pair `(facility_id,id)` / `(id,facility_id)` is **not an observed source/schema/catalog conflict**. Session 02.84 / LOG-554 already retracted that assertion because no corresponding model, migration, constraint, index or catalog object was identified. The actual open blocker is the absence of an approved and evidenced physical identity/key/cardinality/FK strategy—not a proven column-order defect. The old pair must not be repeated as a live source defect.

No Logistics-owned executable Facility model or migration target is present in the reviewed repository baseline. Therefore this review can validate logical documentation boundaries only; it cannot claim source, migration, catalog, data or runtime conformance.

## 2. Canonical logical identity boundaries

| Concept | Stable logical boundary | Explicitly not equivalent to |
|---|---|---|
| Facility | Logistics-recognized operational identity; leading global opaque identity candidate only | Physical site/address/coordinates, Store, owner, operator, tenant, provider location ID, CurrentCustody |
| FacilityOwnership | Scoped, temporal ownership assertion/relationship with its own authority and evidence | Operator assignment, tenancy, stock ownership, operational permission, Custody |
| FacilityOperatorAssignment | Scoped, temporal operational responsibility | Ownership, tenancy, Courier Assignment, Store receiving authority |
| FacilityTenantAssignment | Scoped, temporal occupancy/use right | Legal ownership, operator authority, Custody |
| CurrentCustody | CustodyUnit-scoped recognized holder derived from custody lineage | Facility presence, GPS/location, relationship or Assignment |
| FacilityHold | Distinct Hold lifecycle aggregate logically anchored to CustodyUnit | Facility, Cause, tenant, owner, operator |
| Cause | Independent assertion/evidence/disposition lineage bound to exact CustodyUnit; Facility context is policy-qualified | Hold identity, physical movement, automatic release |

Additional invariants retained:
- Multiple logical Facilities may exist at one physical site; site/address equality does not merge them.
- Ownership/operator/tenant histories may be multiple. Active overlap and exclusivity are relationship-, scope- and time-specific; no universal one-owner/one-operator/one-tenant cardinality is approved.
- H-A remains binding: at most one active FacilityHold aggregate per CustodyUnit; sequential historical lifecycles remain distinct.
- Facility-to-Hold association, Facility-local Cause applicability, movement/scope transition and location-history representation remain open.
- Facility retirement, relocation, split, merge or successor mapping does not rewrite historical Mission/Stop/Attempt references, transfer Custody, resolve Cause or release Hold.

## 3. Database boundary and dependency review

| Boundary | Logical requirement | Physical status |
|---|---|---|
| Logistics-owned identity | Facility, CustodyUnit, Shipment, Mission, Assignment, Stop, Hold and Cause semantics remain Logistics-owned within the approved domain boundary | No executable Logistics model/migration target admitted; ST-2 absent |
| Cross-app business references | Orders, Stores/Product, Identity and Notification facts are referenced through typed external identifiers and versioned events/contracts; ownership remains with source domain | No direct FK or migration dependency to those apps is approved |
| Facility relationships | Ownership/operator/tenant relationships remain distinct and independently scoped/temporal | Exact optionality, overlap, uniqueness and FK representation unresolved |
| Facility / physical site | Facility identity does not derive from site/address/geospatial equality | Facility-to-site cardinality and source authority unresolved |
| FacilityHold / CustodyUnit | H-A logical invariant; one active aggregate per CustodyUnit | Physical uniqueness mechanism and PostgreSQL concurrency proof NOT RUN |
| Cause / Hold | Independent Cause identity and append-only disposition lineage; Cause does not become a Hold | Persistence, uniqueness/replay enforcement and transaction strategy unselected |
| Audit / authority | Actor, authority, evidence, tenant isolation and repair lineage are distinct obligations | LOG-487 PROPOSED; ASR-01..12 NOT RUN / BLOCKED-POLICY |

The repository's logical boundaries do not authorize a specific FK direction, field type, nullable policy, deletion behavior, database schema, ORM relation, index, partial unique predicate, transaction isolation or lock strategy.

## 4. Physical identity and key-order disposition

1. A globally stable opaque Facility identity remains the leading logical/physical-evaluation candidate, not an approved physical PK.
2. Tenant-scoped composite identity is not the default candidate because tenant relationships may change independently; no immutable-tenant policy supports making tenant part of Facility identity.
3. Relationship-specific scoped uniqueness may be evaluated only after each source/owner defines the legitimate uniqueness scope and overlap rules.
4. Natural keys based on address, Store, coordinates or external provider IDs remain unsuitable as canonical Facility identity.
5. The historical tuple-order allegation is reclassified as **UNSUBSTANTIATED DOCUMENTATION ASSERTION / RETRACTED AS SOURCE CONFLICT** per LOG-554. Neither tuple is selected.
6. No composite FK ordering can be evaluated until actual Logistics-owned model/migration/catalog objects exist and are authorized for inspection.

## 5. Required closure evidence — existing anchors only

| Concern | Existing anchor | Required before physical selection | Current disposition |
|---|---|---|---|
| Facility identity and lifecycle | LOG-507, LOG-551, LOG-554; FAC-REL | Authorized identity, split/merge/retirement/successor policy; source and scope | OPEN |
| Ownership/operator/tenant cardinality | LOG-563..565; FAC-REL/FAC-SRC/FAC-AUTH | Relationship-specific overlap, scope, temporal interval and issuer authority | OPEN |
| Facility-to-site relation | LOG-563; PD-13; SCR-G06 | Whether one site can host multiple Facilities and source-backed mapping authority | OPEN |
| Facility-to-Hold/Cause scope | LOG-556/557; FH/CDL/CEB/SFA | Cause scope taxonomy, assertion-time/current/destination Facility semantics and movement policy | OPEN |
| H-A enforcement | LOG-466; FH-C/FH-F; PG-X | Candidate constraint/serialization mechanism plus competing PostgreSQL transactions | Logical invariant binding; physical proof NOT RUN |
| Cross-app references | LOG-527/566/567; P0 contracts | Owner-approved versioned contract and stable typed identifiers/events | PARTIAL / NOT FROZEN |
| Audit/security/tenant isolation | LOG-487; ASR-01..12; SCR-G07 | Approved policy and owner evidence; access, retention, integrity and repair proofs | PROPOSED / BLOCKED |
| Platform/database baseline | PD-15/19; Session 02.80 | Supported PostgreSQL/version/extensions, deployment, migration and transaction baseline | OPEN / NO-GO |

No new proof ID is created. Existing FAC/FH/CDL/CEB/SFA/MAC/OP/PG anchors remain the registers; their execution states are unchanged.

## 6. Dependency-ordered safe work

1. Keep the current typed-ID/event boundary; do not introduce cross-app FK or migration dependencies.
2. Obtain authorized source/owner decisions for Facility identity/lifecycle, relationship overlap, site mapping and Cause/Hold scope.
3. Admit an exact Logistics-owned source target (ST-1/ST-2) only under existing source-admissibility and H7 controls.
4. Inventory actual model fields, constraints, ordered FK tuples, indexes and migration graph from that authorized target.
5. Pin supported PostgreSQL baseline and define read-only catalog/data collection plus disposable concurrency test plan.
6. Compare physical candidates against approved logical cardinalities and real source/catalog evidence.
7. Obtain independent review and explicit Physical Design Freeze before implementation.

This is an ordering of prerequisites, not an authorization to begin steps 3–7. In particular, no model/migration target is to be created merely to make the current blockers easier to inspect.

## 7. Gate disposition

- Facility logical identity: bounded candidate; not physically selected.
- Facility relationship cardinalities and Facility-to-site/Hold scope: OPEN.
- Historical tuple-order conflict: corrected/retracted as an unsubstantiated source-conflict claim; physical key strategy remains OPEN.
- H-A: logical invariant binding; physical uniqueness/concurrency enforcement NOT RUN.
- Cross-app FK/migration dependencies: not approved; retain typed IDs/events and source ownership.
- SCR-G06/SCR-G07 and LOG-557: OPEN.
- G3/G4 NO-GO; G5 PARTIAL; G8/G10/G12 NO-GO; G11 NOT RUN.
- H4-PREPARE remains documentation/evidence planning only; H4-EXECUTE NO-GO.
- H5 Contract Freeze, H6 Physical Design Freeze and H7 Implementation Authorization remain NOT APPROVED.
- OP-01..OP-34 NOT EXECUTED; PG-X01..X08 and EXT-X01..X03 NOT RUN.

## 8. Non-actions

No code, API, model, field, PK, FK, index, constraint, schema, ORM, SQL/DDL, Migration, database query, PostgreSQL catalog inspection, data profiling, test, CI or runtime operation was performed. No external owner/provider was contacted and no other repository was inspected. No physical design or gate was approved.

## 9. Next bounded stage

Continue with a technology-neutral dependency and ownership matrix for every cross-app Logistics fact consumed by P0-01..P0-06, ensuring that each has a typed identifier, source revision, event/contract boundary, idempotency/reconciliation rule and explicit owner—without inventing payload schemas or introducing direct database coupling. Reuse LOG-527/566/567 and the existing P0 clause/proof anchors; create no duplicate register.
