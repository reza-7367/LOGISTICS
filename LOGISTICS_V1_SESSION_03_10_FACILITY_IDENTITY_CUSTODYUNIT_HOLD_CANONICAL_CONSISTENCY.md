# Session 03.10 — Facility Identity / CustodyUnit / FacilityHold Canonical Consistency

- Date: 2026-11-30
- Repository: reza-bagheri66/LOGISTICS
- Branch: main
- Baseline: 1dad915a2728146c763de653098c0e4cf70adc3d
- Type: documentation-only; canonical architecture/data-model consistency review
- Related: LOG-507, LOG-551, LOG-554, LOG-466, LOG-579; SCR-G06/SCR-G07; H-A.
- Reviewed: LOGISTICS_ARCHITECTURE.md; LOGISTICS_DATA_MODEL.md; FACILITY_IDENTITY_CARDINALITY_DECISION_FRAMEWORK.md; Sessions 02.81, 02.84, 02.93, 02.94, 02.95, 02.96; FacilityHold concurrency proof; Session 03.09; roadmap and decision log.

## 1. Bounded result

**No normative contradiction was found** between the current canonical Architecture and Data Model supplements and the logical identity/cardinality decisions in Sessions 02.81/02.84 and 02.93–02.95.

One documentation precision issue was found and corrected in the decision framework: its initial statement that “no key order or cardinality has been selected” was too broad when read after later sessions. It now distinguishes:
- logical invariants and leading candidates that have been clarified;
- relationship cardinalities/policies that remain open; and
- physical keys, constraints, FKs, indexes and persistence design that remain entirely unselected.

This is a wording reconciliation, not a new identity, cardinality or physical-design decision.

## 2. Canonical identity boundaries confirmed

### 2.1 Facility

- Facility is a Logistics-recognized operational identity/boundary; it is not the physical premises/address, Geo point, Store, merchant, owner, operator, tenant, external provider location ID or CurrentCustody.
- The leading logical candidate remains a globally stable, opaque Logistics Facility identity. It is a candidate for logical continuity, **not** a frozen or selected physical primary key.
- Address/name/coordinate changes, ownership/operator/tenant changes and external-reference remapping do not by themselves create a new Facility identity.
- Multiple logical Facilities may exist at one physical site unless authoritative policy states otherwise; physical-site equivalence is not a Facility key.
- Split, merge, retirement, relocation or material operational-boundary change requires an explicit governed continuity/successor/reconciliation decision. Exact authority and criteria remain open.

### 2.2 Facility relationships and CurrentCustody

- FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment are separate, scoped, temporal relationship kinds with distinct authority and evidence.
- Historical multiplicity is allowed. No universal exactly-one active owner/operator/tenant rule is inferred. Active overlap is relationship-, scope- and time-specific and remains policy-gated.
- CurrentCustody is a CustodyUnit-scoped holder fact derived from custody lineage. Physical presence, address, Facility relationship or operational availability does not transfer Custody.
- Relationship revocation, source correction, Facility closure or retirement does not erase historical facts, silently change Custody, resolve Cause or release FacilityHold.

### 2.3 FacilityHold and Cause

- FacilityHold aggregate identity is logically anchored to CustodyUnit, not Facility, tenant, owner, operator or Cause.
- H-A remains binding: at most one active FacilityHold aggregate per CustodyUnit at any instant. Multiple sequential historical Hold lifecycles are allowed; a new activation after confirmed release has a distinct lifecycle identity.
- Facility-to-Hold association, location context, scope behavior on movement and whether a Cause is Facility-local or broader remain OPEN. Do not require Facility as part of Hold identity; do not assume a Hold automatically follows, expires or transfers on movement.
- Cause assertion/disposition lineage is distinct from Hold identity. Same approved source assertion replay converges within its governed subject/scope; distinct assertions remain distinct; cross-lifecycle carry-forward requires explicit adjudication.
- Cause resolution, scope transition, Hold release eligibility/release and Custody transfer remain non-substitutable, consistent with LOG-579.

## 3. Cross-document consistency matrix

| Concern | Canonical Architecture | Canonical Data Model | Prior decision | Result |
|---|---|---|---|---|
| Facility independent of premises and parties | Sessions 02.93–02.95 supplement | Sessions 02.93–02.95 supplement | LOG-551 / LOG-554 | Consistent |
| Ownership/operator/tenant distinct | Session 02.94 | Session 02.93/02.94 | LOG-554 | Consistent |
| CurrentCustody anchored to CustodyUnit | Session 02.93 | Session 02.93/02.95 | LOG-554 | Consistent |
| FacilityHold anchored to CustodyUnit; H-A | Existing §138 and proof semantics | Existing §138/§179 | LOG-466 / LOG-554 | Consistent |
| Facility-to-Hold scope unresolved | LOG-557 references and later supplements | §179 explicitly open | LOG-557 / LOG-554 | Consistent |
| Physical identity strategy not selected | Session 03.01 correction | §179 and §123 | LOG-554 | Consistent |
| Historical tuple-order allegation | Explicitly corrected in Session 03.01 | Explicitly corrected in §123 | LOG-554 | Consistent |

## 4. Framework wording correction

The initial framework disposition was written before Sessions 02.81 and 02.84. Its unqualified phrase “no key order or cardinality has been selected” could incorrectly imply that no logical cardinality is known. The framework now records that the later sessions clarified the leading logical Facility identity candidate, CustodyUnit-anchored Hold, H-A and sequential Hold lifecycle semantics, while other Facility relationship overlap and Facility-to-Hold scope remain open. No physical key or final universal relationship cardinality is selected.

## 5. Proof and gate disposition

- Existing proof families only: FAC-REL-01..18, FAC-SRC-01..26, FAC-AUTH-01..28, FH-C/FH-F, CDL-01..10 and OP-01..34.
- No proof ID, cardinality claim, contradiction ID or owner request is added.
- All listed proof families remain NOT RUN / NOT EXECUTED.
- H-A remains a binding logical invariant; physical uniqueness/concurrency enforcement remains NOT PROVEN.
- LOG-557, SCR-G06 and SCR-G07 remain OPEN.
- G3/G4 NO-GO; G5 PARTIAL; G11 NOT RUN; H4-PREPARE documentation-only; H4-EXECUTE NO-GO; H5/H6/H7 NOT APPROVED.

## 6. Non-actions

No owner/source/provider was contacted; no external evidence was received or qualified. No schema, key, FK, index, uniqueness predicate, DDL, ORM, API, Migration, database query, test, CI or runtime operation was created or executed. No Facility-to-Hold scope, relationship exclusivity, legal authority, retention rule or physical design was approved.

## 7. Next bounded work

Proceed with Session 03.11: reconcile the Facility identity and lifecycle references consumed by Mission/Assignment/Stop execution contracts. Check that Facility identity, operational availability, relationship authorization, Custody and Stop progression remain separate facts across multi-Facility missions. Do not choose physical keys, introduce new proof IDs or reopen LOG-557; retain all source/owner/runtime gates.
