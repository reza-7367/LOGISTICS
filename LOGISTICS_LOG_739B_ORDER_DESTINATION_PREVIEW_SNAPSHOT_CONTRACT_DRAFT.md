# LOG-739B — Orders Destination Preview Snapshot Contract (Draft)

**Date:** 2026-12-02  
**Repository:** reza-bagheri66/LOGISTICS / main  
**Status:** CROSS-DOMAIN CONTRACT DRAFT — ORDERS / GEO / PRIVACY ACCEPTANCE PENDING  
**Related:** LOG-733, LOG-734, LOG-735, LOG-737, LOG-738  
**Scope:** Define the logical separation between privacy-safe pre-acceptance destination preview and private post-acceptance execution details in a future versioned Orders fulfillment snapshot. This is a logical contract, not a schema/API or migration authorization.

## 1. Purpose and ownership

Orders owns checkout-submitted destination facts and the immutable VendorOrder fulfillment-generation snapshot. Geo/Location owns authoritative geographic reference entities, relationships, revisions, localized labels and approved geometry semantics. Accounts owns reusable personal address-book records. Privacy/Security governs disclosure and access policy. Logistics consumes only the immutable snapshot and applies the Courier-specific projection.

A single free-form address or exact coordinate pair is not a valid pre-acceptance preview contract.

## 2. Two strictly separate snapshot compartments

A future snapshot version must separate:

### A. destination_preview — limited pre-acceptance projection

This compartment contains only facts explicitly approved for pre-acceptance display:

- preview availability state;
- stable Geo IDs for required geographic components;
- pinned Geo dataset/source revision and component revisions;
- captured localized labels for city/locality, neighborhood/district and street/road;
- alley component and its explicit applicability state;
- source validation/provenance outcome and snapshot-time validation timestamp;
- approved privacy-safe area geometry or representative-point reference, including its semantic type, precision/uncertainty class and geometry revision;
- binding to the exact Order, VendorOrder and fulfillment authorization generation.

Required hierarchy remains city/locality, neighborhood/district and street/road. Alley must be explicitly RESOLVED or explicitly NOT_APPLICABLE; UNKNOWN, UNSUPPORTED, MISSING or UNRESOLVED cannot be interpreted as not applicable.

The preview object must not contain exact delivery coordinates, building number, unit, floor, entrance, access instructions, recipient name/phone, private delivery notes or raw user-entered address text.

### B. destination_execution_private — restricted post-acceptance facts

This compartment retains exact address and delivery execution facts required to perform the delivery, under strict authorization controls. It may include exact coordinates, exact address text, building/unit/floor/entrance/access instructions, recipient identity/contact and private delivery notes as permitted by the Privacy policy.

It is not part of any pre-acceptance Courier response, public map projection, generic mission listing, or raw snapshot serialization. Access after offer acceptance is still not automatic: only the authenticated Courier holding the active Assignment may receive the minimum execution facts required for the relevant Shipment, subject to recipient identity, audit and privacy controls. Other Couriers and unrelated Operations roles must not receive it by virtue of knowing a Mission ID.

The exact final compartment name and internal storage shape are implementation choices; the separation and disclosure rule are normative.

## 3. Preview state model

The logical preview status must distinguish at least:

- AVAILABLE: all required components and integrity checks pass and approved map representation exists;
- UNAVAILABLE_MISSING_COMPONENT;
- UNAVAILABLE_UNRESOLVED_COMPONENT;
- UNAVAILABLE_UNSUPPORTED_COVERAGE;
- UNAVAILABLE_INVALID_RELATIONSHIP;
- UNAVAILABLE_STALE_SOURCE;
- UNAVAILABLE_CONFLICTING_SOURCE;
- UNAVAILABLE_NO_APPROVED_GEOMETRY;
- UNAVAILABLE_PRIVACY_POLICY.

These are proposed reason categories. Courier-facing responses should not expose sensitive internal validation detail; use a generic unavailable state or approved user-safe reason. Internal audit logs may retain bounded reason codes.

The system must fail closed. Any missing, malformed, stale, conflicting, untrusted or policy-disallowed required fact means no destination preview and no map marker for that Shipment.

## 4. Geo relationship and geometry rules

- Each component ID must resolve to the pinned source/dataset revision and have valid parent/relationship semantics.
- A label is captured at authorization time; later Geo renames or localization changes must not silently rewrite an existing Shipment preview.
- A split, merge, retirement or parent change in Geo must preserve historical interpretation of already-authorized snapshots.
- The approved area geometry/representative point must be supplied or explicitly authorized by Geo for pre-acceptance use. Logistics must not create a centroid, geocode free text, reverse geocode coordinates, infer components from exact coordinates or use a Store's neighborhood as customer destination hierarchy.
- Geometry must carry semantics that distinguish an area-level approximation from an exact delivery point. The map must visually communicate the approximation and must not imply the customer's doorstep location.
- If the selected Geo authority cannot provide a safe and meaningful representation, preview is unavailable even if textual labels exist.

## 5. Checkout parity and address-book behavior

Orders must ensure saved-address and one-off checkout paths produce the same snapshot contract.

- Saved Accounts address records remain owned by Accounts; Orders must copy/resolve the selected facts at the authorization boundary and not depend on mutable address-book rows afterward.
- One-off address input must go through the same Geo resolution/validation rules before becoming eligible for preview.
- A user-entered label that is not authoritatively resolved is not eligible for preview by default.
- Editing or deleting a saved address after checkout must not alter the immutable authorized snapshot.
- Any change to destination facts after authorization must follow Orders-owned revocation/new-generation rules; never patch the existing snapshot in place.

## 6. Snapshot integrity, versioning and compatibility

- A new versioned snapshot contract is required; do not mutate or reinterpret v1.
- The complete snapshot, including both compartments, must remain bound to Order, VendorOrder, generation and existing integrity/hash mechanisms.
- The preview compartment must be independently validated as a strict nested structure before Logistics uses it.
- Unknown fields must be rejected or safely ignored only under a formally versioned forward-compatibility policy; they must never be serialized to Couriers by default.
- Logistics must explicitly support each accepted schema version. Legacy v1 has no pre-acceptance destination preview and must use Option A without reconstruction from current Orders, Accounts or Geo records.
- The source must pin Geo IDs, labels, revisions, geometry semantics, validation outcome and relevant source provenance at authorization time.
- Snapshot version number, exact JSON field names, hash canonicalization details and rollout strategy require Orders/Platform acceptance.

## 7. Per-Shipment isolation and Mission behavior

Each Shipment's preview is validated independently, even when several VendorOrders share a parent Order or a Mission contains multiple Stores.

- A valid destination preview for one Shipment cannot authorize another Shipment.
- No cross-Shipment merging, inheritance, coordinate borrowing or address-component inference.
- Mission map output must preserve the mapping from each destination marker to its exact Shipment(s).
- If one Shipment preview is unavailable, other independently valid preview markers may remain visible, provided the resulting map does not misrepresent route completeness or Mission feasibility.
- Any total route/time estimate must disclose partial location coverage and must not treat hidden/unavailable destinations as routable points.

## 8. Logistics projection and access boundary

Logistics must never return the raw source snapshot to a Courier. It must construct explicit response projections:

- Pre-acceptance offer projection: only the allowlisted destination preview fields, if AVAILABLE, plus safe Store marker references and neutral stop labels.
- Post-acceptance execution projection: only the minimum exact execution details for Shipments covered by the authenticated Courier's active Assignment.
- Operations projection: role-scoped and purpose-limited; an operations role must not automatically receive recipient PII or exact location without an explicit operational need and audit policy.

Offer visibility, offer acceptance, Assignment creation and physical custody are distinct states. Acceptance alone must not release private execution data if an active Assignment/access check has not succeeded.

## 9. Required acceptance evidence

Before this contract can be accepted or implemented:
1. Orders owner accepts checkout parity, authorization-generation binding, immutable snapshot versioning and exact/private versus preview compartment separation.
2. Geo owner accepts stable IDs, relationship validation, revisions, captured labels, explicit alley applicability and geometry/representative-point semantics.
3. Accounts owner confirms saved-address reference/compatibility and that address-book mutation cannot alter existing Orders snapshots.
4. Privacy/Security approves field classification, Courier pre/post-acceptance access, approximation display, retention, audit and denial behavior.
5. Logistics implements strict schema-version and nested validation, per-Shipment isolation and explicit response allowlists.
6. Tests cover saved/one-off checkout, all preview states, stale/renamed/split/retired Geo entities, explicit no-alley versus unknown alley, exact coordinate/PII leakage, wrong-Courier access, legacy v1 fallback, snapshot immutability and multi-Store Missions.

## 10. Decisions not made

This draft does not decide:
- exact JSON property names, database schema, endpoint, event transport or version number;
- Geo provider/dataset, launch geography, geometry generation method or licensing;
- whether geometry is embedded or referenced by immutable content ID;
- exact execution-field retention and masking policy;
- exact post-acceptance recipient verification workflow;
- routing provider, map tile provider or route optimization behavior.

## 11. Stage result

**LOG-739B logical Orders destination preview snapshot contract: DRAFT COMPLETE.**  
**Orders/Geo/Accounts/Privacy acceptance: PENDING.**  
**No code/schema/migration/API/provider change authorized.**  
**Legacy v1 remains immutable and has no pre-acceptance destination preview.**  
**LOG-733 Mission detail endpoint remains blocked.**
