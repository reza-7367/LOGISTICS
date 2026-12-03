# LOG-740 — Cross-Domain Contract Reconciliation

**Date:** 2026-12-02  
**Repository:** reza-bagheri66/LOGISTICS / main  
**Status:** RECONCILIATION REVIEW COMPLETE — DOMAIN OWNER ACCEPTANCE PENDING  
**Inputs:** LOG-733, LOG-734, LOG-735, LOG-736, LOG-737, LOG-738, LOG-739A, LOG-739B  
**Scope:** Reconcile the Store pickup-location and customer destination-preview proposals, identify boundary conflicts and required owner decisions, and define a safe acceptance sequence. This document does not authorize implementation.

## 1. Executive disposition

The two LOG-739 contracts are compatible if their ownership and disclosure boundaries remain distinct:

1. Stores owns the operational pickup-location fact and its lifecycle.
2. Orders owns checkout destination facts and immutable fulfillment-generation snapshots, and pins the selected Store pickup fact for each VendorOrder.
3. Geo/Location owns authoritative geographic reference facts, relationships, revisions and approved privacy-safe area geometry.
4. Accounts owns reusable personal address-book records; it does not own the immutable Orders fulfillment snapshot.
5. Privacy/Security owns disclosure policy and review of data minimization, retention, audit and access controls.
6. Logistics consumes only validated, immutable, generation-pinned source facts and produces role/state-specific projections. It does not repair, infer or enrich missing source facts through live cross-domain lookups.

No fundamental contract contradiction was found. The unresolved items are acceptance decisions and precise interface details, not reasons to combine the two data models.

## 2. Reconciled ownership and source-of-truth matrix

| Fact / capability | Authoritative owner | Snapshot responsibility | Logistics responsibility |
|---|---|---|---|
| Store identity and operational pickup point | Stores | Orders pins selected pickup fact and revision per VendorOrder generation | Validate and render allowlisted stop marker |
| Store pickup coordinates, semantic type, precision, verification/provenance | Stores | Orders copies immutable values/references and integrity evidence | Never reinterpret raw coordinates or use mutable Store profile |
| Customer-entered exact destination and recipient facts | Orders (checkout facts); Accounts owns reusable address-book record | Orders snapshots exact execution facts privately | Never expose in pre-acceptance projection |
| Geographic IDs, hierarchy, labels, aliases, revisions and relationships | Geo/Location | Orders pins IDs, labels, revisions and validation evidence | Validate pinned facts; no current Geo lookup to rewrite history |
| Approved approximate destination-area geometry | Geo/Location, subject to Privacy approval | Orders pins geometry or immutable reference plus semantic/revision metadata | Render only when every preview gate passes |
| Courier disclosure and access rules | Privacy/Security with Product/Platform policy | Source contract records classification and eligibility evidence | Enforce strict pre/post-acceptance allowlists and audit |
| Mission/Shipment association and operational assignment | Logistics | Consumes source snapshot generation identity | Owns Mission grouping, Assignment, Custody and response projection |

This matrix does not transfer ownership of Stores, Orders, Accounts or Geo to Logistics.

## 3. Reconciled data flow

### 3.1 Store pickup path

1. Stores maintains one or more explicit pickup-location records with stable identity, revision, semantic type, precision and verification/provenance.
2. Store operational policy or the order flow explicitly selects the pickup location for the VendorOrder. Logistics must not select among multiple Store locations by guessing or nearest-coordinate heuristics.
3. At fulfillment authorization, Orders pins the selected Store pickup fact and revision into the immutable generation snapshot.
4. Logistics validates the pinned nested object and maps it to a minimal Store-stop projection.
5. A later Store location edit creates a new revision; it does not mutate an existing authorized generation or historical Mission.

### 3.2 Customer destination path

1. Checkout (saved-address or one-off) resolves the destination components through the approved Geo authority.
2. Orders stores the exact execution facts separately from the preview-safe object.
3. At authorization, Orders pins Geo IDs, captured labels, revisions, relationship validation, explicit alley applicability, approved geometry semantics and source evidence.
4. Logistics validates the preview object independently for each Shipment and either emits the allowlisted approximate marker or emits no destination marker.
5. Exact execution details are disclosed only under the separate authenticated active-Assignment and Privacy policy gate.

### 3.3 No live reconstruction

Once a fulfillment generation is authorized, Logistics must not use mutable Store profile, Accounts address-book, current Order, or current Geo directory data to fill gaps in that generation. Current directory lookup may be used by the owning domain during a new checkout/authorization, but not as a silent repair of historical evidence.

## 4. Reconciled pre-acceptance map policy

The approved Product requirement in LOG-737 is preserved, subject to source and privacy gates.

### Store pickup markers

A Store marker is eligible only when:
- the Mission's sealed manifest identifies the Store and selected pickup location;
- the immutable snapshot contains the pickup-location identity and revision;
- coordinates, coordinate system, semantic type, precision and verification/provenance satisfy the accepted Stores contract;
- the marker fields pass the approved Privacy allowlist.

A bare coordinate pair copied by snapshot v1 is not enough to assert a verified pickup entrance. Legacy v1 markers remain unavailable by default unless a documented compatibility rule proves the required semantics without a mutable lookup.

### Customer destination markers

A destination marker is eligible only when:
- the preview object is present and valid for the exact Shipment and generation;
- required city/locality, neighborhood/district and street/road components are resolved and relationship-valid;
- alley is explicitly resolved or explicitly NOT_APPLICABLE; unknown, missing or unsupported is not equivalent to not applicable;
- pinned labels and Geo revisions validate;
- approved privacy-safe geometry and its approximation semantics are present;
- Privacy policy permits the projection.

Any failed gate means no marker and no preview details for that Shipment. No free-text parsing, reverse geocoding, exact-coordinate inference, cross-Shipment borrowing or Store-neighborhood substitution is allowed.

### Information never shown pre-acceptance

Exact customer coordinates, building number, unit, floor, entrance/access instructions, recipient name/phone and private delivery notes remain excluded. The map is a read-only offer preview and does not accept offers, create Assignments or authorize custody.

## 5. Reconciled post-acceptance access policy

Offer acceptance, active Assignment, physical pickup and custody are distinct events.

- Offer acceptance alone does not grant exact destination access.
- Exact execution details are eligible only for the authenticated Courier whose active Assignment covers the specific Shipment, and only to the extent needed for that execution stage.
- A Courier assigned to one Shipment in a multi-Store Mission must not automatically receive another Courier's Shipment execution details.
- Operations access must be purpose- and role-scoped; staff status or Mission visibility alone does not authorize recipient PII.
- Every disclosure should be auditable with actor, Shipment, generation, purpose, fields/projection class and timestamp.
- Access must be revoked or narrowed when the Assignment ceases to be active, subject to explicit evidence-retention requirements.

The exact recipient verification workflow, access expiry and Operations break-glass policy remain Privacy/Product decisions.

## 6. Conflict and ambiguity register

| ID | Topic | Reconciliation / safe default | Owner decision still required |
|---|---|---|---|
| R1 | One Store, multiple pickup points | Explicit selected pickup-location ID per VendorOrder; never infer | Stores: support multiple in V1 or enforce one |
| R2 | Existing Store coordinates | Treat as legacy primitive, not verified pickup semantics | Stores: migration and verification path |
| R3 | Pickup marker before acceptance | Show only accepted safe point semantics; no access instructions | Stores + Privacy: which semantic classes are pre-acceptance eligible |
| R4 | Destination components | Required city/neighborhood/street; alley explicit resolved or not applicable | Geo + Orders: exact applicability and relationship contract |
| R5 | Destination geometry | Geo-supplied/approved approximate geometry with explicit semantic class | Geo + Privacy: allowed geometry types and minimum uncertainty |
| R6 | User-entered but unresolved address | Not preview-eligible; exact execution may remain private if checkout policy allows | Orders + Geo: checkout acceptance/fulfillment policy |
| R7 | Historical snapshots | Immutable generation pinning; no live cross-domain repair | Orders: versioning and compatibility plan |
| R8 | Exact address release | Active Assignment and Shipment-scoped access, not acceptance alone | Privacy: recipient verification, expiry, audit and exception policy |
| R9 | Store and destination route feasibility | Route only from eligible pinned points; disclose partial coverage | Platform/Routing: authority and feasibility semantics |
| R10 | Legacy v1 | No destination preview; no verified Store marker by default | Orders + Stores + Privacy: any safe, evidence-based compatibility exception |

## 7. Recommended owner decisions (proposed defaults, not approvals)

To keep V1 simple and safe, the following defaults are recommended for owner review:

1. **Store pickup cardinality:** permit one default pickup point per Store for initial V1, while keeping the logical contract capable of multiple points. Enable multiple operational points only after the Store selection UX and tests exist.
2. **Pickup marker eligibility:** initially show only verified, explicitly designated Courier pickup points. Do not show building centroids or approximate areas as exact pickup stops.
3. **Destination preview:** keep the all-required-components gate and fail closed per Shipment. No partial address labels or guessed markers.
4. **Geo geometry:** require a Geo-approved area geometry or representative point with explicit approximation semantics; Logistics must not generate it.
5. **Unresolved address:** allow Orders to apply its normal fulfillment policy, but never make the address preview-eligible until authoritative resolution succeeds.
6. **Legacy snapshots:** no pre-acceptance destination marker and no Store marker unless a specific non-mutating compatibility proof is accepted.
7. **Exact destination disclosure:** active Assignment + exact Shipment scope + audit; recipient verification and any exceptional Operations access remain Privacy-controlled.

These are recommendations only. They do not constitute decisions by the domain owners.

## 8. Required acceptance sequence and evidence

The following sequence avoids circular implementation:

### Gate A — Stores
- Accept pickup-location identity, semantic vocabulary, precision, verification/provenance, lifecycle and V1 cardinality.
- Define how the pickup point is selected for each VendorOrder.
- Produce representative valid/invalid examples and migration treatment for current Store coordinates.

### Gate B — Geo
- Accept stable IDs, hierarchy/relationship rules, revisions, label pinning, explicit alley applicability and historical semantics.
- Select initial geographic coverage and an authoritative source strategy.
- Define approved area geometry/representative-point semantics, provenance, licensing and freshness.

### Gate C — Orders and Accounts
- Accept saved-address and one-off checkout parity.
- Accept immutable generation pinning for Store pickup and destination preview.
- Define the new snapshot version and compatibility/rollout strategy without mutating v1.
- Confirm Accounts address-book edits cannot rewrite authorized Orders snapshots.

### Gate D — Privacy/Security
- Approve pre-acceptance Store and destination marker allowlists.
- Approve exact execution disclosure, recipient verification, Assignment-scoped access, retention and audit.
- Approve Operations role/purpose boundaries and denial behavior.

### Gate E — Logistics
Only after A-D are accepted:
- implement strict nested schema/version validation;
- construct explicit pre-acceptance and post-acceptance projections;
- preserve per-Store/per-Shipment isolation;
- test legacy fallback, malformed/stale snapshots, wrong-Courier access and PII/exact-coordinate non-disclosure.

### Gate F — Map and routing
Select display/tile and routing authorities independently. Evaluate coverage, licensing, privacy, cost, availability, route semantics and exit strategy. A map tile provider is not automatically the Geo directory or routing authority.

## 9. Explicit non-goals and implementation hold

LOG-740 does not:
- choose a Geo, map-tile or routing provider;
- choose launch countries/cities;
- define final JSON field names, database tables, endpoint paths or transport;
- authorize schema changes, migrations, APIs, UI or provider integration;
- authorize post-acceptance exact-address endpoint implementation;
- unblock the LOG-733 Mission detail endpoint.

The existing v1 snapshot remains immutable. No source data is to be reinterpreted to simulate missing v2 fields.

## 10. Stage result

**LOG-740 cross-domain reconciliation: COMPLETE as a design review.**  
**Fundamental contract conflicts: none identified, provided the ownership and disclosure boundaries above are retained.**  
**Owner acceptance: PENDING for Stores, Orders, Geo, Accounts and Privacy/Security.**  
**Recommended defaults: documented for explicit owner review; not approved decisions.**  
**Code/schema/migration/API/provider changes: none.**  
**Tests/CI: not run; documentation-only stage.**  
**LOG-733 Mission detail endpoint: BLOCKED pending accepted source contracts, strict Logistics validation and privacy evidence.**

**Next bounded stage:** obtain/record owner decisions against R1-R10 and acceptance Gates A-D. Only then produce the implementation-ready snapshot schema and Logistics projection contract.
