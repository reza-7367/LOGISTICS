# LOG-739A — Store Pickup Location Fact Contract (Draft)

**Date:** 2026-12-02  
**Repository:** reza-bagheri66/LOGISTICS / main  
**Status:** DOMAIN CONTRACT DRAFT — STORES OWNER ACCEPTANCE PENDING  
**Related:** LOG-733, LOG-737, LOG-738  
**Scope:** Define the Store-owned, order-time pickup-location fact that Orders snapshots and Logistics may consume. This is a logical contract, not a database schema or API specification.

## 1. Purpose and ownership

Stores owns the operational location from which a Courier is expected to collect a package. The Store's current latitude/longitude fields are useful source primitives, but coordinates alone do not establish whether the point is a public entrance, loading entrance, pickup counter, building centroid or approximate location.

The Stores domain owner remains accountable for the semantics, validation, lifecycle, revision and publication of this fact. Orders owns the immutable VendorOrder fulfillment-generation snapshot that pins the selected Store pickup fact. Logistics consumes that pinned fact; it must not silently replace it with the Store's current mutable profile location.

## 2. Logical pickup-location fact

Each pickup location should have a stable opaque identifier and a revision. The logical fact should contain, at minimum:

- Store identity;
- pickup-location identity (distinct from Store identity, because one Store may have multiple pickup points);
- immutable revision/version reference;
- coordinate pair in a declared coordinate reference system (WGS84 longitude/latitude if that is the approved platform baseline);
- semantic type, chosen from an explicit controlled vocabulary, for example:
  - PUBLIC_ENTRANCE;
  - COURIER_PICKUP_POINT;
  - LOADING_ENTRANCE;
  - BUILDING_CENTROID;
  - APPROXIMATE_AREA;
- precision/representation class, distinguishing an exact operational pickup point from an approximate Store area;
- verification state and verification method/provenance;
- effective/recorded timestamps and source revision;
- active/retired status and supersession relationship where applicable.

The examples above are proposed semantic labels, not final enum names. Stores owner must confirm the vocabulary and operational meaning.

## 3. Selection and order-time pinning

At the point the VendorOrder fulfillment authorization is created, Orders must pin the pickup-location reference and revision selected for that VendorOrder. The choice must be deterministic and auditable.

- A Store with multiple pickup locations must have an explicit default/fulfillment selection rule or a per-order selected location. Logistics must not choose one based on proximity or guesswork.
- The pinned fact must include sufficient immutable data to render the authorized pickup marker without querying a mutable Store profile.
- Editing a Store pickup location after authorization must not rewrite an existing authorization generation or historical Mission map.
- A new fulfillment generation may pin a newer Store location revision only through Orders-owned authorization lifecycle rules.
- If the selected location is unavailable, retired, malformed, unverifiable or lacks required precision semantics, Orders must mark it unavailable for map preview; Logistics must omit the marker rather than fall back to an unrelated current location.
- A Store's display address/neighborhood text is not proof of coordinate semantics and must not be used to infer a point.

## 4. Courier disclosure projection

The Store-owned fact should expose a minimal map projection to Logistics:

- Store and pickup-location stable references;
- pinned revision;
- coordinates and declared precision/semantic class;
- verification/provenance state needed for Logistics validation;
- a safe display label or stop label, where approved.

Do not include Store owner personal information, Store phone, staff contact details, private access notes, alarm/security instructions, internal loading instructions or unrelated Store profile fields in the pre-acceptance marker projection.

Whether a COURIER_PICKUP_POINT or LOADING_ENTRANCE is safe to disclose before offer acceptance is a Stores + Privacy decision. The default proposal is to disclose only the location needed to assess the offer, not access instructions. Any sensitive access detail remains separately gated to the accepted active Assignment and authorized execution stage.

## 5. Validation and failure states

Stores must define validation rules for:
- coordinate pair completeness and legal range;
- coordinate reference system;
- semantic type/precision compatibility;
- verification method and expiry/freshness;
- duplicate or overlapping pickup locations;
- location retirement, replacement and revision history;
- authorization-time selection and snapshot integrity.

At minimum, distinguish:
- AVAILABLE_VERIFIED;
- AVAILABLE_UNVERIFIED (not eligible for a verified exact pickup marker unless a later explicit policy permits approximate display);
- UNAVAILABLE;
- RETIRED;
- INVALID;
- STALE_OR_UNTRUSTED.

These are logical states; final codes and transitions are for Stores owner acceptance.

Logistics must fail closed for invalid or untrusted pickup facts. A missing Store marker does not automatically invalidate every other part of a Mission preview, but dispatch must not claim reliable route feasibility if required pickup points are absent.

## 6. Multiple Stores, Shipments and Mission behavior

- Every distinct pickup location in a Mission is represented as a distinct stop.
- Several Shipments from the same Store may share one pickup stop only when the pinned Store identity and pickup-location identity/revision are identical and the dispatch manifest explicitly groups them.
- Two pickup locations belonging to the same Store must not be merged.
- Marker identity and association to Shipment(s) must be preserved for multi-Store and multi-pickup Missions.
- A route preview must use the same sealed Mission manifest and pinned pickup facts; map rendering must not mutate the manifest or assignment.

## 7. Compatibility with current implementation

Current Store latitude/longitude and generated PostGIS geography point may be retained as a legacy/default source for migration, but they are not automatically equivalent to the new logical pickup-location fact.

The current fulfillment snapshot v1 copies Store coordinates but does not carry pickup-location identity, semantic type, revision, verification or provenance. Therefore:
- existing v1 snapshots remain immutable;
- Logistics must not retroactively label their coordinates as verified pickup entrances;
- v1 Store marker display is unavailable by default unless a separately approved compatibility rule can establish the missing semantics without mutable lookups;
- new snapshots may carry the new pinned pickup-location object only after Stores and Orders accept the contract and rollout is approved.

## 8. Acceptance evidence required

Before acceptance or implementation:
1. Stores owner accepts pickup-location identity, semantic vocabulary, precision classes, verification/provenance and lifecycle.
2. Stores owner decides how one Store selects among multiple pickup locations and how a location is verified.
3. Orders owner accepts authorization-time pinning and immutable generation behavior.
4. Privacy/Security approves pre-acceptance marker fields and separately gated access instructions.
5. Logistics defines strict nested validation and a minimal marker allowlist.
6. Focused tests cover missing/partial/invalid coordinates, multiple pickup points, location edits after authorization, retired revisions, legacy v1 behavior, cross-Store isolation and private-field non-disclosure.

## 9. Decisions not made

This draft does not decide:
- exact database entities/field names, endpoint or event transport;
- whether Store may have multiple pickup points in V1 or launch with exactly one;
- final semantic enum names;
- verification workflow or who may verify a pickup point;
- coordinate accuracy thresholds or verification expiry;
- whether any approximate Store area is acceptable in the pre-acceptance map;
- whether pickup marker labels are Store names, neutral stop labels or both;
- provider, map tile source or routing provider.

## 10. Stage result

**LOG-739A logical Store pickup-location contract: DRAFT COMPLETE.**  
**Stores/Orders/Privacy acceptance: PENDING.**  
**No code/schema/migration/API/provider change authorized.**  
**LOG-733 Mission detail endpoint remains blocked.**
