# LOG-734 — Structured Destination Address Contract for Orders (DRAFT)

**Date:** 2026-12-02  
**Repository:** `reza-bagheri66/LOGISTICS` / `main`  
**Status:** SOURCE AUDIT COMPLETE / CONTRACT PROPOSAL — OWNER AND DOMAIN ACCEPTANCE REQUIRED  
**Scope:** Address structure and immutable fulfillment snapshot contract needed by LOG-733. No code, schema, migration, API or endpoint implementation is authorized by this document.

## 1. Objective and non-goals

Define the minimum authoritative address contract that lets a Courier see city, neighborhood, street and (when applicable) alley before accepting a Mission, while withholding building number, unit, floor, access instructions, recipient identity/contact and exact coordinates.

This document does not select a geocoding provider, build a geographic directory, redesign all account/profile address management, authorize exact-address disclosure, or implement the Courier Mission detail endpoint.

## 2. Current source audit — confirmed facts

The current repository source was inspected on `main`:

| Source | Current behavior | Contract gap |
|---|---|---|
| `accounts.models.UserAddress` | Saved address owned by a user; stores title, recipient name/phone, province and city as text, one free-form `address`, postal code and optional exact coordinates | No structured neighborhood/street/alley, no stable geographic component IDs, no component revisions or verification state |
| `accounts.forms.UserAddressForm` | Captures province/city as text and complete address as free text | No structured street-level components |
| `orders.forms.OrderCreateForm` | Captures recipient fields and one free-form address; has extra province/city fields used only when saving a manual address | Province/city are not consistently part of every checkout submission |
| `orders.views.order_create` | Selected saved address is copied into Order fields; one-off address is accepted directly; optional saving creates UserAddress | Order creation does not retain a structured component object or source reference |
| `orders.models.Order` | Stores recipient name/phone, exact free-form address, address title and optional exact latitude/longitude | No structured destination preview fields |
| `orders.services._fulfillment_snapshot` | Emits `pinmarket.vendor-order-fulfillment/v1` with exact address, recipient PII and optional exact coordinates | No separate allowlisted preview object or address-source revision |

The `geo` package currently provides coordinate validation and generated PostGIS geography helpers. No authoritative Province/City/Neighborhood/Street/Alley directory model was found in the inspected source. Store's `neighborhood` field is a Store attribute and is not a customer-address directory; it must not be reused as one.

## 3. Recommended domain ownership boundary — PROPOSED

The current implementation places reusable personal addresses in Accounts and commercial Orders in Orders. Preserve that separation:

1. **Accounts (or the separately designated address-book owner):** owns reusable `UserAddress` records, their user access controls and structured address input/edit lifecycle.
2. **Orders:** owns the address facts actually submitted for a specific Order, checkout validation outcome and the immutable fulfillment-generation snapshot. Orders must not depend on later edits/deletion of a UserAddress.
3. **Geographic directory authority:** must be explicitly identified by the platform owner. No directory/provider is assumed by this proposal. If a separate Geo/Location domain is selected, it owns stable geographic IDs, hierarchy, aliases and revision semantics; Accounts and Orders consume it through a documented contract.
4. **Logistics:** consumes only the immutable Shipment snapshot and validates it. Logistics does not query mutable UserAddress rows, parse free-form text, reverse-geocode coordinates, or infer street components.

This is a proposed ownership split, not acceptance on behalf of Accounts, Orders or Platform/Geo owners.

## 4. Structured address value contract — PROPOSED

A destination must preserve private execution details separately from the preview-safe components.

### 4.1 Address components

Required for a potentially displayable pre-acceptance preview:
- `city`
- `neighborhood`
- `street`

Optional:
- `alley`, but null is valid only when the authoritative input/directory explicitly records that no alley applies. Missing/unknown is not equivalent to not applicable.

Private execution components (never part of the pre-acceptance projection):
- building number / پلاک
- apartment or unit
- floor
- entrance, access instructions and delivery notes
- postal code
- exact coordinates
- recipient name and phone

Province may be retained as an administrative/address component, but it does not replace City and is not part of the Courier preview requirement unless separately approved.

### 4.2 Component representation

The contract should represent each structured component as a normalized object, not a concatenated address string:

```json
{
  "schema": "pinmarket.structured-destination/v1",
  "source": {
    "kind": "approved_directory",
    "authority": "OWNER-SELECTED-AUTHORITY",
    "revision": "source-revision"
  },
  "city": {
    "id": "stable-city-id",
    "label": "display label",
    "revision": "component-revision"
  },
  "neighborhood": {
    "id": "stable-neighborhood-id",
    "label": "display label",
    "revision": "component-revision"
  },
  "street": {
    "id": "stable-street-id",
    "label": "display label",
    "revision": "component-revision"
  },
  "alley": null
}
```

The names above are illustrative contract names, not a committed database schema. Stable IDs and component revisions are required when the selected authoritative directory supports them. Labels must be snapshotted. If the approved source cannot provide stable IDs/revisions, the owner must explicitly approve an alternate verification/integrity mechanism before those values are considered safe for preview.

### 4.3 Validation and preview eligibility

Orders must validate:
- all required components are present and non-empty;
- component hierarchy is coherent (neighborhood belongs to city; street belongs to the relevant neighborhood/city; alley belongs to the relevant street where the source models that relation);
- IDs and revisions resolve against the selected authority at checkout/authorization time;
- labels correspond to the resolved component at that time;
- optional alley is either a valid resolved component or explicitly marked not applicable;
- no private execution component is copied into the preview object.

If any required component is absent, malformed, stale, unresolved, conflicting or untrusted, Orders must mark the preview as unavailable for that fulfillment generation. Logistics then applies LOG-733 Option A fallback and exposes no destination component for that Shipment. No partial city-only/neighborhood-only preview is allowed.

The snapshot stores a clear preview eligibility result/reason code, but Courier responses must not expose internal validation diagnostics.

## 5. Address entry paths

Both saved-address and one-off checkout paths must produce the same structured destination contract.

- **Saved address:** checkout must use the selected address belonging to the authenticated user; it must snapshot the structured components and private execution details at Order creation/authorization. A later UserAddress edit or deletion must not change the Order or Shipment.
- **One-off address:** checkout must capture the same structured city/neighborhood/street/alley components, not rely on parsing the free-form address field. Saving it to the address book is optional and must not affect the Order snapshot.
- **Legacy saved addresses:** province/city plus free-form address cannot be silently parsed or reverse-geocoded. They remain usable only under an explicit compatibility path; if no trusted structured preview exists, the Shipment receives no pre-acceptance destination preview.
- **Legacy Orders and existing v1 authorizations:** immutable historical snapshots are not rewritten. They remain v1. Their pre-acceptance destination preview is unavailable (Option A). New authorizations may use a new snapshot schema version only after Orders source contract and migration/consumer compatibility are approved.

## 6. Orders fulfillment snapshot contract

The current `pinmarket.vendor-order-fulfillment/v1` snapshot already contains sensitive exact address, recipient PII and optional exact coordinates. Do not mutate historical v1 records or repurpose their fields.

Proposed next schema version (version number is subject to compatibility review):
- preserve existing internal exact execution facts under a clearly classified private section;
- add a separate `destination_preview` object containing only the allowlisted structured components and source integrity metadata;
- add an explicit preview status such as `AVAILABLE` or `UNAVAILABLE` with a bounded internal reason code;
- bind the preview to the same Order, VendorOrder and fulfillment authorization generation;
- canonicalize and hash the complete snapshot as currently done;
- freeze labels, IDs and revisions at authorization time.

The snapshot must never place building number, unit, floor, access instructions, recipient name/phone or exact coordinates inside `destination_preview`. Logistics must never serialize the complete source snapshot to a Courier.

## 7. Compatibility and rollout

1. Existing v1 authorization and Shipment snapshots remain immutable and readable under their original schema.
2. Logistics must treat v1 as having no pre-acceptance preview; no reconstruction from current Account, Order, address-book or directory rows.
3. Orders begins emitting the new schema only after its owner accepts the source contract and its compatibility plan.
4. Logistics adds explicit schema-version handling and strict nested validation before enabling any preview response.
5. A Mission with multiple Shipments retains one independent preview result per Shipment. A missing/invalid preview for one Shipment does not borrow or merge another Shipment's address.
6. Exact address disclosure after acceptance remains separately gated by authenticated active Assignment and Recipient/Identity policy. Offer acceptance alone is insufficient.

## 8. Required acceptance evidence

Before this contract can be marked accepted:
- Accounts/address-book owner confirms ownership and compatibility treatment of existing UserAddress records.
- Orders owner confirms checkout, Order persistence, authorization-generation and snapshot responsibilities.
- Platform/Geo owner identifies the authoritative directory or explicitly approves an alternative verification source and its revision semantics.
- Privacy/security owner confirms the field classification and retention/access controls.
- Tests cover saved and one-off address paths; component hierarchy; absent/invalid/stale/conflicting source; explicit no-alley vs unknown alley; address-book edit/delete after checkout; immutable generation snapshots; legacy v1 fallback; and multi-Store per-Shipment isolation.
- Logistics tests prove that no private component, PII, exact coordinate or raw source snapshot can enter pre-acceptance response serialization.

## 9. Decisions deliberately not made

- Geographic directory/provider and its owner.
- Whether structured component IDs come from a first-party directory or an approved external authority.
- Exact database table/field names and whether the structured reusable-address record is implemented in Accounts or a dedicated Address domain.
- Whether a user-entered but not directory-resolved component can ever qualify for preview. Default in this draft: **no**; it falls back to A until a verification mechanism is approved.
- New snapshot schema version and deployment sequencing.
- Exact post-acceptance recipient/address projection and audit implementation.

## 10. Stage result

**LOG-734 source audit and contract proposal: COMPLETE.**  
**LOG-734 contract acceptance: PENDING.**  
**No Orders/Accounts/Geo code, schema, migration, endpoint or Logistics Courier detail response was changed or authorized.**  
**LOG-733 Mission detail endpoint remains BLOCKED.**  
This is a documentation-only design artifact; no CI run is applicable.
