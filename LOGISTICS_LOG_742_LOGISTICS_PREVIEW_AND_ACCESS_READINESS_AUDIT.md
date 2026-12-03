# LOG-742 — Logistics Preview and Access Readiness Audit

**Date:** 2026-12-02  
**Repository:** reza-bagheri66/LOGISTICS / main  
**Status:** READ-ONLY SOURCE AUDIT COMPLETE — IMPLEMENTATION BLOCKED  
**Inputs:** LOG-733, LOG-737, LOG-738, LOG-739A, LOG-739B, LOG-740, LOG-741  
**Purpose:** Audit what Logistics can safely implement independently of pending Stores/Orders/Geo/Accounts/Privacy decisions, and identify exact internal prerequisites. This stage makes no source changes.

## 1. Audit method and inspected source

Read-only inspection of current main source:
- `logistics/urls.py` — blob `bdefefc6831ed22ba44fbc0a46472422633d0e83`
- `logistics/dispatch_views.py` — blob `181026c8f39253de49278e11265b1fa1381f577d`
- `logistics/shipments/services.py` — blob `6ec3f73b0782149a9ee06f299030db819d55a2d9`
- `logistics/shipments/models.py` — blob `fe264ca9843b485527012bb79fafe4d70ebec885`
- `logistics/missions/services.py` — blob `a169df93823239f34fc8802203c89f22cc4006ba`
- `logistics/missions/dispatch_models.py` — blob `5271f55b86bb018ec976bc242f6cfa8aa8eed869`
- `logistics/pickup/models.py` — blob `55aff11983bac5e455f02c52a5403ee9d6b8985d`
- `orders/models.py` — blob `cfb075e7c66aaaa32841d3e4f85150e79e12bbae`
- `orders/services.py` — blob `4daf8aa89843094a4dbba9e67d1b6a1cf39e7964`

This was a source reading exercise only. No tests, CI, local environment, migrations or runtime behavior were executed.

## 2. Current Logistics HTTP surface

The current Logistics URL module exposes only:
- `GET/POST /logistics/dispatch/offers/`
- `POST /logistics/dispatch/offers/<offer_reference>/accept/`

Observed behavior:
- GET lists only ISSUED, unexpired offers belonging to the authenticated principal (`request.user.pk`), with mission/manifest references, expiry and shipment count.
- GET does not expose Store coordinates, destination labels/geometry, exact address, recipient data, or a Mission detail payload.
- POST offer issuance is protected by explicit dispatch permission and delegates eligibility to a configured provider.
- POST acceptance derives Courier principal from the authenticated user, not from request body, and returns Assignment metadata only.
- No Mission detail, pre-acceptance map-preview, or post-acceptance exact-destination endpoint is registered in the inspected URL module.

Consequently the current API does not yet expose the map preview. This is a useful safe baseline: do not add source snapshot fields to the existing offer-list response as an expedient.

## 3. Snapshot and Shipment boundary

Current Shipment source boundary:
- accepts only schema `pinmarket.vendor-order-fulfillment/v1`;
- verifies canonical JSON SHA-256;
- verifies top-level order, vendor_order and store identifiers against source references;
- stores the full source snapshot immutably;
- does not mutate Orders/Stores or perform live enrichment.

The current validator checks that top-level `order`, `vendor_order` and `store` values are dict-like through `or {}` access, but it does not establish a strict nested allowlisted schema for every field. It does not validate a dedicated pickup-location semantic/revision object or a privacy-safe destination-preview object, because those objects are not part of v1.

Important distinction: integrity/hash validation proves the stored JSON matches its hash; it does not prove every nested field is semantically valid, privacy-safe, fresh or suitable for Courier disclosure.

V1 must remain immutable. Do not infer safe preview fields from its free-form address, exact coordinates or recipient-bearing snapshot.

## 4. Mission and manifest boundary

Current Mission creation:
- resolves referenced Shipments and locks them with `select_for_update`;
- builds a sealed ordered manifest with Shipment references, source authorization/vendor-order/store refs, generation and source snapshot hash;
- rejects active overlapping Mission membership;
- uses idempotency replay checks.

The manifest records identity and integrity references, not a precomputed map projection. Map rendering should therefore be a read-only projection over the sealed manifest and immutable Shipment source snapshots; it must not mutate manifest membership, revision, Assignment or Custody.

## 5. Assignment, offer and custody separation

Current source model boundaries preserve distinct concepts:
- MissionOffer is an offer for a Mission/manifest revision;
- MissionAssignment records operational responsibility;
- PickupAttempt, CourierReceipt and ShipmentCustody record physical pickup/custody evidence.

The existing offer acceptance response contains Assignment identity/status, not destination execution facts. This separation must remain intact.

Future exact-address access must not be attached to offer acceptance alone. It requires a separate authorization predicate scoped to:
1. authenticated principal mapped to Courier identity;
2. active Assignment;
3. exact Shipment membership in that Assignment's sealed manifest;
4. valid source generation and accepted snapshot schema;
5. execution stage/purpose allowed by Privacy policy;
6. auditable disclosure decision.

Custody remains independent; a Courier can be assigned without having physically received a package. Reassignment and custody rules already documented in prior stages must continue to govern who may execute a Shipment.

## 6. Logistics work that can be done without upstream owner approval

The following internal design/test preparation can proceed without inventing Stores/Orders/Geo/Privacy facts:
- define a version-dispatching validator interface that rejects unsupported schema versions;
- define a generic projection pipeline with explicit input type and allowlist boundaries, without final upstream field names;
- define deny-by-default behavior for absent preview data and unknown fields;
- define a pure per-Shipment evaluation result (eligible/unavailable + internal reason code) that does not expose internal diagnostics to Couriers;
- define authorization test matrices for offer visibility, Assignment membership and Shipment isolation using existing identifiers;
- add regression tests proving current offer-list and acceptance responses never serialize raw `source_snapshot`;
- add tests that acceptance alone does not grant exact-address access;
- add tests that a Courier assigned to one Shipment cannot read another Shipment's private execution facts.

These are candidate bounded tasks. Any concrete source-schema fields, response fields, endpoint behavior or disclosure policy still depends on upstream acceptance.

## 7. Work that must remain blocked

Do not implement:
- destination marker parsing from v1 free-form address or exact coordinates;
- verified Store pickup marker semantics from bare v1 coordinates;
- snapshot-v2 schema or migrations before Orders/Stores/Geo acceptance;
- destination preview or Mission detail endpoints before Privacy and source-contract acceptance;
- exact address/recipient disclosure endpoint before Privacy access policy is accepted;
- route/distance/ETA claims before approved routing source and semantics;
- provider integrations before coverage/licensing/privacy/cost/exit review.

## 8. Readiness matrix

| Capability | Current readiness | Blocking evidence |
|---|---|---|
| Offer list | Existing limited metadata endpoint | No map preview included; preserve safe minimal response |
| Offer acceptance | Existing Assignment-only response | Keep acceptance separate from exact-data access |
| Mission detail | Not registered in inspected URLs | Accepted source schema, nested validation, response allowlist, Privacy |
| Store pickup marker | Not ready for v1 | Stores semantic/revision/provenance contract + Orders pinning + Privacy |
| Destination area marker | Not ready for v1 | Orders v2 + Geo IDs/relationships/geometry + Privacy |
| Exact destination after acceptance | Not exposed | Active Assignment/Shipment-scoped authorization + Privacy-approved disclosure |
| Routing/ETA | Not ready | Independent approved routing authority and pinned eligible points |
| Legacy v1 fallback | Ready as fail-closed policy | No pre-acceptance destination preview; no verified Store marker absent proof |

## 9. Focused future test groups (not executed)

Once the relevant contract is accepted, tests should be split rather than repeatedly running a full suite:

1. **Snapshot validator tests:** schema dispatch, malformed nested object, unknown fields, hash mismatch, stale/retired revisions, immutable replay.
2. **Preview projection tests:** valid Store marker, invalid Store marker, destination available/unavailable, alley NOT_APPLICABLE vs UNKNOWN, exact-coordinate/PII non-disclosure, multi-Store per-Shipment isolation.
3. **Authorization tests:** offer owner scoping, acceptance identity source, Assignment-to-Shipment membership, wrong Courier denial, acceptance-without-execution access denial, revocation after reassignment/closure.
4. **Mission regression tests:** sealed manifest unchanged by projection, overlapping Shipment protection, idempotent replay and custody independence.
5. **API contract tests:** exact response allowlists, no raw snapshot serialization, no private field leakage in list/detail errors.

Run only the affected group(s) for each implementation slice; reserve full suite for an explicitly justified integration checkpoint.

## 10. Stage result and next safe step

**LOG-742 read-only Logistics readiness audit: COMPLETE.**  
**Current offer endpoints remain limited and do not expose map or destination details.**  
**Snapshot hash/integrity exists, but strict nested preview schema validation does not.**  
**No source code, schema, migration, API, provider or test changes made.**  
**Tests/CI: not run; read-only audit.**  
**LOG-733 Mission detail endpoint remains BLOCKED.**

Next safe implementation-independent task: prepare internal validator/projection interfaces and focused regression tests that prove deny-by-default and non-disclosure, without assuming final upstream field names. Final preview and exact-data endpoints remain gated by LOG-741 owner decisions and Privacy acceptance.
