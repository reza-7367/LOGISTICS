# LOG-738 — Map Source Readiness and Cross-Domain Gap Assessment

**Date:** 2026-12-02  
**Repository:** `reza-bagheri66/LOGISTICS` / `main`  
**Status:** READ-ONLY SOURCE AUDIT COMPLETE — MAP PREVIEW NOT IMPLEMENTATION-READY  
**Dependencies:** LOG-733 through LOG-737  
**Scope:** Re-inspect the current Orders and Stores source contracts in this repository against the approved LOG-737 pre-acceptance map requirements. No code, schema, migration, API or provider changes are made.

## 1. Executive result

The current source already contains useful location primitives, but it does **not** yet satisfy the complete LOG-737 contract.

- **Store pickup points:** Store has optional latitude/longitude, coordinate-pair validation, and a generated PostGIS geography point. The Orders fulfillment snapshot copies the Store coordinates. This is a useful starting point for a Store marker, but the current snapshot does not pin a dedicated Store-location revision, provenance/verification state, or an explicit marker semantic (public entrance, pickup point, or approximate Store location). Existing Store coordinates must not automatically be treated as a verified pickup entrance.
- **Customer destination:** Order has optional exact latitude/longitude and free-form address. Orders fulfillment snapshot v1 copies both exact coordinates and exact address with recipient PII. There is no separate privacy-safe structured city/neighborhood/street/alley object, no pinned Geo IDs/revisions/labels, and no safe area geometry/representative point. These exact coordinates cannot be sent to a pre-acceptance Courier map.
- **Routing:** `VendorOrder.delivery_distance_km` is a checkout pricing/distance fact, not route geometry, current road distance, ETA, or a complete multi-stop Mission route. It must not be repurposed as route/ETA evidence.
- **Logistics:** the existing immutable snapshot/hash boundary is a sound basis for consumption, but nested validation and an explicit map projection allowlist are still required before any map detail endpoint.

**Conclusion:** Store markers may become available after a Store-owned pickup-location contract is completed. Destination-area markers remain blocked on the Orders + Geo structured preview source contract. Road route/distance/ETA remain blocked on a separately approved routing authority. The map UI/API must not be implemented by exposing current raw snapshot fields.

## 2. Current source inspected

Read-only inspection of current `main`:

| File | Current blob SHA | Relevant evidence |
|---|---|---|
| `orders/models.py` | `cfb075e7c66aaaa32841d3e4f85150e79e12bbae` | Order free-text address and optional exact coordinate pair; generation-scoped immutable authorization model |
| `orders/services.py` | `4daf8aa89843094a4dbba9e67d1b6a1cf39e7964` | `_fulfillment_snapshot` emits `pinmarket.vendor-order-fulfillment/v1`; includes exact Order address/coordinates and Store coordinates |
| `stores/models.py` | `6f7b5d22e57c103bbf13d336ab86d0a4ebac1469` | Store address/neighborhood, optional latitude/longitude, coordinate validation and generated geography point |
| `stores/location.py` | `ad1cc3f7729b117991cdbfbd60759a455596732f` | Store coordinate helper and distance ranking; no customer-address directory or revision contract |
| `معماری/لجستیک/LOGISTICS_V1_ORDERS_STORES_SOURCE_AUDIT.md` | `1c319b884d319fc1b82cefaf8e54c71d6c9d00e6` | Historical source audit (2026-11-28); not a substitute for the current source facts above |

The source was inspected; no tests were run and no runtime/database deployment state is inferred.

## 3. Store pickup marker readiness

### Existing facts

- `Store.latitude` and `Store.longitude` are nullable for legacy compatibility.
- Store coordinate pairs are validated through `validate_coordinate_pair`; a generated PostGIS geography point is derived from the pair and indexed.
- `orders.services._fulfillment_snapshot` copies Store ID, name, free-form address, phone, latitude and longitude into the immutable authorization snapshot.
- The snapshot is hashed and pinned to a VendorOrder fulfillment authorization generation.

### Missing contract facts

The current source does not establish:
- a dedicated pickup-point identity or semantic type;
- whether the coordinates identify a public entrance, loading/pickup entrance, building centroid or approximate location;
- a Store-location revision pinned into the authorization snapshot;
- source provenance, verification status or effective timestamp for the location;
- an owner-approved rule for Store location edits after authorization;
- an explicit public-safe projection separating marker facts from Store phone/private operational details.

### Required disposition

Treat the current Store coordinate pair as **snapshot-pinned but semantically under-specified**. Do not expose it as a verified pickup entrance solely because it is present and syntactically valid.

Stores must define the pickup-location fact and its revision/provenance semantics. Until then, the marker may be omitted. A missing Store marker need not suppress otherwise valid mission context unless the dispatch feasibility decision depends on that point.

## 4. Customer destination marker readiness

### Existing facts

- `Order.address` is free-form exact text.
- `Order.latitude` and `Order.longitude` are optional exact destination coordinates.
- The current fulfillment snapshot v1 includes recipient first/last name, recipient phone, exact address, address title and exact coordinates.
- One parent Order may contain multiple VendorOrders, each with its own Store and Shipment context; the destination facts belong to the Order and must be projected independently into each Shipment context without merging unrelated fields.

### Missing contract facts

The source does not provide:
- separately structured city, neighborhood, street and alley components;
- stable Geo entity IDs, source/directory revision and captured labels;
- explicit alley applicability state;
- an area geometry or representative-point object specifically approved for pre-acceptance disclosure;
- a preview-safe object separate from exact private execution details;
- an explicit source integrity/freshness outcome for those geographic components.

### Required disposition

The current exact Order coordinates are **not eligible** for pre-acceptance map disclosure. The current free-form address must not be parsed by Logistics. Neither coordinates nor `delivery_distance_km` may be used to infer the required address hierarchy.

Until Orders supplies a versioned, immutable preview-safe destination object that satisfies LOG-733 and Geo supplies approved geometry semantics, use Option A per Shipment: no destination detail and no destination marker.

Legacy `pinmarket.vendor-order-fulfillment/v1` snapshots remain immutable and must not be enriched by looking up mutable current address-book, Order or Geo records.

## 5. Routing and distance readiness

- `VendorOrder.delivery_distance_km` is a stored Order/VendorOrder delivery-distance value used with checkout delivery pricing.
- It is not a route polyline, stop-to-stop road distance, travel-time estimate, traffic-aware ETA or a complete Mission route.
- `stores/location.py` uses haversine distance for Store ranking against a customer-selected active location. That calculation is not routing evidence.
- The current source does not expose an approved routing provider, route geometry contract, freshness guarantee or ETA semantics.

Therefore:
- Do not display `delivery_distance_km` as Courier route distance or total Mission distance.
- Do not display haversine distance as road distance or ETA.
- Route, road distance and ETA remain unavailable until a routing authority and its contract are approved. A clearly labelled straight-line estimate could be considered later as a distinct product decision, but is not silently enabled by this audit.

## 6. Cross-domain closure matrix

| Requirement | Current evidence | Owning domain | Status / next gate |
|---|---|---|---|
| Store coordinate pair | Present; optional; validated; copied into v1 snapshot | Stores | Partial; define pickup-point semantics, revision and provenance |
| Store marker-safe projection | No explicit allowlisted pickup-location object | Stores + Logistics + Privacy | Open |
| Customer structured destination | Free text + optional exact coordinates only | Orders + Geo | Missing; define new versioned source contract |
| City/neighborhood/street IDs and labels | Not present in Orders snapshot v1 | Geo + Orders | Missing |
| Alley applicability | Not represented | Geo + Orders | Missing |
| Privacy-safe destination geometry | Not represented | Geo + Orders + Privacy | Missing |
| Immutable per-generation pinning | Generic snapshot/hash exists | Orders | Foundation present; new schema/version still required |
| Logistics nested snapshot validation | Top-level identity/hash validation only per LOG-733 source audit | Logistics | Required before endpoint |
| Pre/post-acceptance allowlists | Not yet implemented as Mission detail endpoint | Logistics + Privacy | Required before endpoint |
| Road route/ETA | No routing authority or route contract | Platform/Routing | Not selected |
| Map tiles/display provider | Not selected | Platform | Not selected; independent from Geo directory and routing |

## 7. Safe implementation order

Do not implement a combined map endpoint yet. Close dependencies in this order:

1. **Stores contract:** define a pickup-location semantic, stable reference/revision, provenance/verification and order-time snapshot behavior. Keep Store phone and unrelated private fields out of the marker projection.
2. **Geo contract and launch coverage:** approve initial launch geography, authoritative directory/data strategy, stable IDs, revision semantics, coverage, and area geometry/representative-point semantics. Geo is an independent domain owned by the Product/Platform Owner; detailed LOG-735 acceptance remains separate.
3. **Orders snapshot v2 design:** add a distinct preview-safe structured destination object, pin IDs/revisions/labels and source validation evidence at authorization time, and preserve exact execution address/coordinates in a separate private object. Do not mutate v1.
4. **Privacy/Security acceptance:** approve the pre-acceptance map allowlist, approximation semantics, exact-coordinate withholding, Courier isolation and post-acceptance execution disclosure.
5. **Logistics validation and projection:** validate nested source contracts, reject malformed/stale/conflicting facts, and expose only the explicit per-Store/per-Shipment allowlist.
6. **Routing/map selection:** choose display and routing authorities independently; evaluate coverage, licensing, privacy, cost, availability and exit strategy before provider-backed routes or ETA.
7. **Focused tests:** cover legacy v1 fallback, valid v2 preview, missing/stale/invalid source facts, Store marker semantics, wrong-Courier access, exact-coordinate/PII non-disclosure, multi-Store isolation and partial route coverage.

## 8. Decisions not made by this audit

This audit does not select:
- launch country/cities or initial coverage;
- Geo dataset/provider;
- map tile/display provider;
- routing/ETA provider;
- Store pickup-point semantic where multiple physical entrances exist;
- Orders snapshot v2 schema names or migration/rollout sequence;
- API transport, endpoint path or deployment topology.

Those are explicit owner decisions and must not be inferred from current implementation convenience.

## 9. Stage result

**LOG-738 read-only source readiness audit: COMPLETE.**  
**Store marker:** partial source exists; not yet semantically approved for Courier display.  
**Destination marker:** blocked; exact current coordinates are private and no structured preview-safe source exists.  
**Routing/ETA:** blocked; no approved routing authority.  
**Code/schema/migration/API/provider changes:** none.  
**Tests/CI:** not run; documentation-only audit.  
**Next bounded stage:** define the Stores-owned pickup-location fact contract and the Orders/Geo preview-safe destination snapshot v2 contract as separate owner-controlled artifacts, then reconcile privacy requirements before Logistics endpoint design.
