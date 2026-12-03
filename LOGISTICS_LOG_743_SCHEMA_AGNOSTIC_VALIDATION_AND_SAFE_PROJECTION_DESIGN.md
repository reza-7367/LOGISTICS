# LOG-743 — Schema-Agnostic Validation and Safe Projection Design

**Date:** 2026-12-02  
**Repository:** reza-bagheri66/LOGISTICS / main  
**Status:** INTERNAL DESIGN COMPLETE — IMPLEMENTATION BOUNDARIES DEFINED  
**Inputs:** LOG-733, LOG-738, LOG-739A, LOG-739B, LOG-740, LOG-741, LOG-742  
**Scope:** Logistics-owned validation and projection boundaries only. This document does not accept upstream domain contracts, define their final schemas, or authorize map/exact-destination endpoints.

## 1. Objective

Define a small, fail-closed internal architecture that lets Logistics consume future immutable source snapshots without:
- treating a valid hash as proof of semantic validity or disclosure safety;
- parsing free-form addresses or deriving geographic meaning from coordinates;
- exposing raw source snapshots through Courier-facing APIs;
- mixing Mission assignment with physical custody;
- allowing one Shipment's data to satisfy another Shipment's requirements.

The design is intentionally schema-agnostic until the relevant domain owners accept the source contracts and field-level schemas.

## 2. Non-goals and explicit holds

This stage does not:
- define Orders snapshot v2 fields or migration behavior;
- define Stores pickup-point fields or cardinality;
- define Geo identifiers, hierarchy, labels, geometry, providers or coverage;
- define Privacy's final execution-disclosure policy;
- add Mission detail, map-preview or exact-destination endpoints;
- expose destination labels, geometry, coordinates, address, recipient data or routing output;
- reinterpret pinmarket.vendor-order-fulfillment/v1;
- change Shipment, Mission, Assignment, PickupAttempt, CourierReceipt or ShipmentCustody persistence.

LOG-741 decisions remain pending unless separately accepted by their owners. No proposal in this document is an implicit approval.

## 3. Required internal boundaries

The future implementation should preserve these conceptual boundaries. Names below are design labels, not committed Python symbols or public API fields.

### 3.1 Snapshot integrity boundary

Input: immutable source snapshot plus its declared schema identifier and integrity metadata.

Responsibilities:
- verify canonical representation/hash using the existing source-integrity mechanism;
- preserve the original immutable snapshot;
- pass the declared schema identifier to the schema dispatcher;
- never infer schema version from payload shape;
- never mutate or repair source data during validation.

Integrity success is necessary but insufficient for semantic validity or disclosure eligibility.

### 3.2 Versioned schema validator boundary

A registry/dispatcher selects a validator only for an explicitly supported schema identifier.

Required outcomes:
- VALID: supported schema and all required structural/semantic checks passed;
- UNSUPPORTED_SCHEMA: no validator is registered for the declared version;
- INVALID: malformed, contradictory, incomplete or semantically invalid input;
- INTEGRITY_FAILURE: canonical hash/integrity verification failed.

The public API must not return raw validator diagnostics. Internal reason codes may be logged/observed under the applicable security policy.

Unknown schema versions, unknown required structures, malformed nested objects and ambiguous applicability fail closed. No v1-to-v2 inference or silent coercion is allowed.

### 3.3 Per-Shipment projection boundary

Projection is performed independently for each Shipment using only:
- that Shipment's immutable source snapshot;
- the accepted validator result for that exact snapshot version;
- an explicit projection policy/version;
- the requesting operation's authorized scope.

Projection must not:
- borrow fields or evidence from another Shipment in the same Mission;
- join mutable Store, Account, Geo or Order profile data at read time;
- parse free text;
- reverse-geocode or infer labels from coordinates;
- manufacture approximate geometry;
- modify the sealed Mission manifest or source snapshot.

A projection result is an internal, purpose-limited value, not a copy of the source snapshot.

### 3.4 Authorization boundary

Disclosure authorization is evaluated separately from validation and projection.

At minimum, a future execution-private disclosure decision must be bound to:
- authenticated principal and resolved Courier identity;
- active Assignment;
- exact Shipment membership in that Assignment's sealed manifest;
- valid source generation/schema;
- explicit execution purpose/stage allowed by the accepted Privacy policy;
- current Assignment/closure/reassignment state;
- an auditable decision record.

MissionOffer issuance or acceptance alone is never sufficient to authorize exact destination or recipient data. Assignment does not itself prove physical custody. Custody remains governed by the existing pickup/receipt/custody evidence model.

### 3.5 API serialization boundary

Courier-facing responses must be assembled from explicit response allowlists. They must never serialize:
- raw source snapshots;
- raw validator objects or internal diagnostics;
- private execution facts;
- recipient identifiers/contact details;
- exact destination coordinates or access instructions unless a separately accepted policy and endpoint explicitly authorize them.

The existing offer-list and offer-acceptance responses remain unchanged by this design.

## 4. Fail-closed behavior

| Condition | Internal outcome | Courier-facing behavior |
|---|---|---|
| Unsupported schema | UNSUPPORTED_SCHEMA | No preview/private data |
| Hash or integrity mismatch | INTEGRITY_FAILURE | No preview/private data |
| Missing required source fact | INVALID or not eligible | No preview/private data |
| Unknown/ambiguous field semantics | Not eligible | No preview/private data |
| Unapproved source revision/provenance | Not eligible | No preview/private data |
| Cross-Shipment evidence mismatch | Reject that Shipment projection | No data borrowed from another Shipment |
| No active Assignment for private execution | Authorization denied | No private data |
| Assignment does not contain exact Shipment | Authorization denied | No private data |
| Assignment accepted but execution purpose not authorized | Authorization denied | No private data |
| Serializer encounters an unrecognized output field | Reject serialization | No partial unsafe response |

A failure for one Shipment must not silently invalidate or enrich another Shipment. Mission-level UI may report partial availability only after a separately accepted response contract defines how that state is represented.

## 5. Separation of three questions

Implementation and tests must not collapse these distinct questions:

1. Is the source authentic and unchanged? — integrity/hash boundary.
2. Is the source structurally and semantically valid for its declared version? — versioned validator.
3. May this principal receive this specific projection for this purpose now? — authorization and disclosure policy.

A positive answer to one does not imply a positive answer to either of the others.

## 6. Focused regression test plan

Tests should be grouped by the smallest affected boundary. This plan does not call for a full-suite run on every change.

### A. Integrity and schema dispatch
- valid existing v1 snapshot passes only the existing v1 validator path;
- hash mismatch is rejected before projection;
- unsupported version is rejected without fallback;
- malformed nested structure is rejected;
- unknown/ambiguous semantics do not get normalized into an accepted value;
- source snapshot remains unchanged after validation.

### B. Projection isolation
- each Shipment is evaluated independently;
- data from Shipment A cannot satisfy missing data in Shipment B;
- projection cannot change sealed manifest membership, order or hash references;
- projection does not query mutable profile data to fill missing source facts;
- free-form address and coordinate-only input cannot produce a destination preview;
- missing/invalid input produces no partial destination projection.

### C. Authorization
- offer acceptance alone does not authorize private execution facts;
- inactive/closed/reassigned Assignment denies access;
- a Courier cannot access a Shipment absent from the exact Assignment manifest;
- a Courier cannot access another Courier's Assignment;
- a valid Assignment for Shipment A grants no access to Shipment B;
- custody state is not fabricated from Assignment state.

### D. API non-disclosure
- offer list serializes only its existing allowlisted fields;
- offer acceptance serializes only its existing Assignment response fields;
- raw source snapshot is never serialized;
- private address, exact coordinates, recipient data and access instructions are absent from all pre-acceptance responses;
- internal failure details are not returned to Courier clients.

### E. Execution discipline
- run the directly affected validator/projection/authorization/API test group only;
- run related Mission/Custody regression tests only when their code paths are touched;
- run full suite only at a justified integration checkpoint;
- record exact commands, environment, counts and results; never infer test success from code review or CI configuration.

## 7. Implementation sequencing

Implementation can proceed later in independent slices, subject to a fresh source audit:

1. Add/confirm a schema-dispatch seam around the existing validator without changing v1 semantics.
2. Add pure per-Shipment evaluation types and fail-closed outcomes.
3. Add projection allowlist infrastructure with no upstream-specific preview fields.
4. Add focused tests proving raw-snapshot non-disclosure and Shipment isolation.
5. Add authorization tests around existing Assignment/manifest identities without introducing a new private-data endpoint.
6. Only after LOG-741 owner decisions and Privacy acceptance: bind approved source schema adapters and preview projections.
7. Only after separate Privacy/API acceptance: design and implement exact execution-data access.

Each slice must be checked against current source before editing; this document alone is not evidence that the proposed seams already exist or that code changes are safe.

## 8. Acceptance criteria for this design stage

- [x] Existing integrity/hash and semantic validation are explicitly distinguished.
- [x] Schema dispatch is version-explicit and fail-closed.
- [x] Projection is defined per Shipment, without cross-Shipment borrowing.
- [x] Authorization is separate from validation and projection.
- [x] Offer acceptance is explicitly insufficient for exact/private data access.
- [x] API output is allowlist-based and raw snapshots are excluded.
- [x] Focused test groups and execution discipline are defined.
- [x] Upstream contracts and LOG-741 owner decisions remain unapproved/pending.
- [x] No public schema, endpoint, provider, migration or upstream ownership decision is introduced.

## 9. Stage result

**LOG-743 internal schema-agnostic validation/projection design: COMPLETE.**  
**Implementation: NOT STARTED in this stage.**  
**Source code, database schema, migrations, APIs and provider configuration: UNCHANGED.**  
**Tests/CI: NOT RUN; this was a documentation-only design stage.**  
**LOG-733 Mission detail and map preview remain blocked pending upstream contract and Privacy acceptance.**

Next step: perform a narrow source-level implementation feasibility review for the validator/serializer seams and identify the smallest safe code/test slice. Do not implement source-specific preview fields or private-data access until the required owner decisions are accepted.
