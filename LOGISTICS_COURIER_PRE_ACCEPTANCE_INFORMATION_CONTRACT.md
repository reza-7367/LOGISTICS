# LOG-733 — Courier Pre-Acceptance Mission Information Contract

**Repository:** `reza-bagheri66/LOGISTICS` / `main`  
**Date:** 2026-12-02  
**Status:** OWNER DECISION RECORDED — Option B with mandatory A fallback; source-contract conformance still required. No endpoint or code implementation authorized.

## 1. Purpose

LOG-732 lets an authenticated Courier discover their own active offers, but the current response contains only identifiers, timestamps and Shipment count. Before adding a Mission detail endpoint, establish what information a Courier may see before accepting an offer and verify that authoritative source snapshots actually contain it.

This contract is intentionally a bounded pre-acceptance information review. It does not introduce routing, tracking, recipient contact, delivery execution, or a second offer lifecycle.

## 2. Current-source findings

A source review of the actual Orders authorization builder (`orders/services.py::_fulfillment_snapshot`), Stores models and Logistics resolver establishes a more complete picture than the initial test-fixture-only review:

- Orders creates a generation-scoped fulfillment snapshot with schema `pinmarket.vendor-order-fulfillment/v1`, canonical JSON hashing and an immutable authorization record.
- The `order` section already contains recipient first/last name, phone, address title, exact address and optional exact latitude/longitude.
- The `store` section already contains Store ID, name, exact address, phone, optional exact coordinates, manual-open state, operating-hours revision, preparation minutes, courier responsibility, optional Store Courier nomination reference/version, and weekly-hours rows.
- The `vendor_order` section includes the VendorOrder/Store references, status at authorization, delivery fee and optional `delivery_distance_km`.
- Item facts include order-item/product identifiers, product name, unit, unit price and quantity.
- Stores readiness is a separate append-only, authorization-generation-scoped `StoreOrderReadiness` event stream; it is not part of the initial authorization snapshot.

The Logistics `Shipment` persists the complete supplied JSON snapshot and its SHA-256 hash immutably. Its resolver validates the top-level schema, hash and Order/VendorOrder/Store identity consistency. However, it does **not** validate the required nested field set, types, privacy classifications or source revision semantics. The existing Logistics dispatch test fixture is materially narrower than the actual Orders snapshot builder, so the test fixture alone was not a reliable representation of the production integration contract.

A critical remaining gap for the approved Option B is confirmed: the current Orders snapshot has exact destination address/coordinates, but no explicit, owner-defined coarse destination area/zone. `delivery_distance_km` is a distance value, not a stable destination area, and must not be silently reinterpreted as one. Do not derive a zone from exact address/coordinates inside Logistics. Until Orders supplies an explicit coarse-area fact with clear semantics and versioning, the approved mandatory fallback is Option A (no destination detail before acceptance).

The source snapshot already contains sensitive recipient and Store contact/location data. Their presence in an immutable internal snapshot does not authorize their disclosure in the pre-acceptance response. Any Courier-facing projection must use an explicit field allowlist; in particular, it must never serialize the full `source_snapshot` object.

## 3. Visibility boundary (destination disclosure policy owner-approved; projection details pending)

### Before offer acceptance

The Courier needs enough non-sensitive operational context to decide whether to accept the whole Mission, without receiving unnecessary customer personal data.

Proposed minimum:
- Mission reference and offer expiry;
- number of Shipments;
- per Shipment: Store display identity and pickup location needed to assess the pickup;
- readiness/preparation signal only if backed by the authoritative Stores/Orders commitment and safe to disclose;
- a coarse delivery area/zone or an approved distance/effort indicator, if a trustworthy source exists;
- explicit indication that one Mission may contain multiple Store pickups and multiple customer destinations.

Do **not** expose before acceptance by default:
- recipient full name;
- recipient phone/contact;
- exact customer street address or exact destination coordinates;
- OTP/challenge data;
- internal eligibility snapshot/hash, identity/admission evidence, or internal source authorization evidence.

**Owner decision (2026-12-02): Option B approved with mandatory A fallback.** Before acceptance, show only a coarse, non-identifying destination area when Orders supplies it from a stable, trustworthy, immutable order-time fulfillment snapshot. If that source fact is absent, stale, ambiguous or fails validation, show no destination information (Option A). Never infer or approximate an area from missing data. Option C (exact destination before acceptance) is not approved.

### After offer acceptance

Only the authenticated Courier holding the active Assignment may receive the minimum exact pickup/delivery details needed to execute that assigned work, subject to the approved recipient access policy and audit. Recipient and destination facts must come from immutable order-time snapshots, not mutable address-book or Store profile data. Exact phone disclosure, masking/relay, delegate handling and OTP are governed by the Recipient/Identity contract and are not authorized by this document.


## 3A. Owner refinement — street-level preview without building-level detail (2026-12-02)

The Product/Domain Owner refined the approved pre-acceptance destination display. The preview is **not merely city/zone-level**. Before the offer is accepted, the assigned-offer Courier may see these destination components per Shipment:

- City
- Neighborhood
- Street
- Alley (when the address has an alley component)

The preview must **not** contain building number/ پلاک, apartment/unit number, floor, building entrance/access instructions, recipient name, recipient phone or exact destination coordinates. The complete delivery address is disclosed only after the offer has been accepted and the authenticated Courier holds the active Assignment for that Shipment/Mission, subject to the separate Recipient/Identity access policy and audit controls.

This is an explicit owner-approved disclosure policy. It is not permission to parse the current free-form `Order.address` field heuristically. Current `Order` model has a single free-form exact address plus optional exact coordinates; it does not currently expose separately validated city/neighborhood/street/alley components. Orders must introduce or integrate a structured, validated address representation and pin the approved preview components into the immutable fulfillment authorization snapshot. Each component must have stable source identity/revision semantics where supported; display labels must be captured at authorization time so later directory renames cannot rewrite historical Shipment previews.

Preview contract (proposed source shape; exact naming is subject to Orders-owned schema design):
```json
{
  "destination_preview": {
    "schema": "pinmarket.destination-preview/v1",
    "city": {"id": "…", "label": "…"},
    "neighborhood": {"id": "…", "label": "…"},
    "street": {"id": "…", "label": "…"},
    "alley": {"id": "…", "label": "…"}
  }
}
```
The alley component may be null only where the structured address source confirms that no alley applies. City, neighborhood and street are required for this approved preview. If a required component is absent, invalid, stale, conflicting or untrusted, use the A fallback and disclose no destination preview for that Shipment. Do not partially expose a lower-confidence address and do not derive components from exact address text or coordinates inside Logistics.

The preview object is a separately allowlisted projection. Never return the raw `source_snapshot`; never include the exact address, building number, unit, recipient PII, exact coordinates, Store phone or internal source/eligibility evidence. Multi-Store Missions retain one preview per Shipment; never merge different Shipment destinations into a single address.

The current Orders model has no structured city/neighborhood/street/alley fields: `Order.address` is free-form text and latitude/longitude are exact optional coordinates. Therefore the policy is decided, but source implementation remains blocked on an Orders-owned structured-address contract and immutable snapshot version update.

## 4. Source and implementation prerequisites

Before a Mission detail endpoint is implemented:
1. Orders must add a structured, validated city/neighborhood/street/alley destination preview to its versioned fulfillment snapshot, with stable component references/labels and source revision/integrity binding. City, neighborhood and street are required; alley may be null only when the source confirms it does not apply. Exclude building number, unit, floor, entrance/access instructions, recipient PII and exact coordinates. Until all required preview components are valid and source-backed, pre-acceptance destination disclosure uses the approved A fallback.
2. Keep exact destination address/coordinates and recipient identity/contact in the internal order-time snapshot only as needed for post-accept execution; never disclose them in pre-acceptance responses.
3. Logistics Shipment resolution must validate the required nested snapshot shape/types and preserve the snapshot immutably. It must reject missing, malformed, stale or conflicting required source facts and must not reconstruct old facts from current Store/customer profile rows.
4. Decide separately whether any Store readiness event is safe and useful before acceptance. The current readiness stream is append-only and authorization-generation-scoped; do not treat preparation_minutes or weekly hours as proof that a particular Shipment is currently READY.
5. Define an explicit pre-acceptance response allowlist (Mission/offer metadata, Shipment count, per-Shipment Store display/pickup location, and coarse destination area only when source-backed). Exclude recipient name/phone, exact destination, Store phone, internal evidence and the raw snapshot object.
6. Define the post-acceptance active-Assignment projection separately, including the minimum exact execution facts and recipient privacy controls.
7. Multi-Store response semantics must preserve per-Shipment Store/destination/readiness boundaries; no parent Order or Mission aggregate may merge sibling facts.
8. Tests must prove cross-Courier isolation, pre/post-accept disclosure boundaries, immutable snapshot use, missing/stale/conflicting source rejection, schema validation and multi-Store isolation.

No Logistics endpoint, API payload, route, notification or external provider is selected here. Adding the explicit coarse-area source fact is an Orders-owned schema/contract change and must be separately designed and approved.

## 5. Owner decision — RECORDED (2026-12-02)

The Product/Domain Owner approved **B with mandatory A fallback** for V1:
- **B:** the city, neighborhood and street, plus alley when applicable, may be shown before acceptance only when separately structured, validated and explicitly supplied by Orders in the immutable order-time fulfillment snapshot with source revision/integrity validation. Building number, apartment/unit, floor, access instructions, recipient PII and exact coordinates remain withheld.
- **A fallback:** if the coarse area is unavailable, stale, conflicting, malformed or not covered by the approved source contract, omit all destination information before acceptance.
- **C is not approved:** exact destination, exact coordinates and recipient contact remain withheld before acceptance.

This decision resolves the disclosure-policy question only. It does not waive the source prerequisites in Section 4 or authorize an endpoint, payload, schema, migration or code change.

## 6. Exit criteria

LOG-733 is closed as an architecture gap assessment with the owner disclosure decision recorded. The Mission detail endpoint remains blocked until the Orders/Stores source-contract prerequisites above are implemented and verified. The approved read-only projection must apply B-with-A-fallback per Shipment and preserve multi-Store boundaries. Do not add routing, tracking, pickup commands, recipient OTP, or notifications in the same slice.
