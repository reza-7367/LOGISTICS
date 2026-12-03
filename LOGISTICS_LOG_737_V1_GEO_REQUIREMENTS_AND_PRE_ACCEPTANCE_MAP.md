# LOG-737 — V1 Geographic Requirements and Courier Pre-Acceptance Map Preview

**Date:** 2026-12-02  
**Repository:** `reza-bagheri66/LOGISTICS` / `main`  
**Status:** REQUIREMENTS BASELINE — OWNER-APPROVED MAP REQUIREMENT; CROSS-DOMAIN ACCEPTANCE PENDING  
**Dependencies:** LOG-733, LOG-734, LOG-735, LOG-736  
**Scope:** Define the minimum geographic capabilities required for Logistics V1 and the safe map-based Mission preview available to a Courier before accepting an offer. This is a requirements document, not an implementation or provider selection.

## 1. Purpose and boundary

The V1 map must help a Courier decide whether an offered Mission is operationally suitable without disclosing private execution details before acceptance. Logistics is a consumer of source-owned, immutable geographic facts; it is not the owner of customer address books, checkout address facts, geographic directory data, or map-provider data.

This document refines the LOG-733 pre-acceptance disclosure decision. It does not authorize changes to Accounts, Orders, Geo/Location, Stores, a map provider, API schemas, migrations, or deployment topology. Each owning domain must accept its respective contract before implementation.

## 2. V1 use cases and minimum geographic needs

V1 geographic capabilities are limited to what is needed for:
1. Showing Store pickup locations associated with each Shipment in an offered Mission.
2. Showing a privacy-safe, approximate delivery area for each Shipment when the source data meets the LOG-733 threshold.
3. Helping the Courier assess the spatial spread and likely sequence of multi-Store pickups and delivery stops.
4. Supporting dispatch-side distance/time feasibility and later route planning using an approved routing authority.
5. Supporting post-acceptance execution with the exact destination facts already authorized for the assigned Courier, under separate recipient/privacy controls.

Do not build a general-purpose consumer maps product, a full navigation engine, live traffic prediction, geofencing, address-book management, or global street-level directory as a prerequisite for the limited pre-acceptance preview.

## 3. Pre-acceptance map preview — OWNER APPROVED

The Product Owner explicitly approved adding a map-based preview to the Courier's pre-acceptance Mission context.

For an authenticated Courier viewing an offer addressed to that Courier, the preview should display, when source-backed data is available:

- **Store pickup markers:** one marker for each distinct Store pickup location in the sealed Mission manifest. Markers should be individually identifiable and associated with the relevant Shipment(s); do not merge different Store locations merely because they share a parent Order.
- **Destination area markers:** one privacy-safe approximate marker or area representation per Shipment destination, only when the complete LOG-733 structured preview contract and an approved Geo geometry/representation are available. It must be visually clear that this is an area-level approximation, not the customer's exact delivery pin.
- **Stop context:** pickup/delivery stop labels or sequence numbers sufficient to distinguish the mission's locations. The UI must preserve per-Shipment and multi-Store boundaries.
- **Route/distance/time context:** an indicative route or route segments, distance and estimated travel time may be displayed only when computed by an approved routing source from valid input points. Mark estimates as estimates; do not imply guaranteed travel time or dispatch feasibility from straight-line distance alone.
- **Courier position:** the Courier's own current position may be used locally or server-side only under the applicable location permission and freshness rules. It is not a substitute for Store or destination source facts.

The map preview is read-only. Viewing it does not accept the offer, create an Assignment, reserve a Courier beyond the existing offer lifecycle, or authorize pickup.

## 4. Destination disclosure and safe map geometry

The LOG-733 disclosure rule remains unchanged:

- Before acceptance, the destination may expose city, neighborhood, street and alley where applicable only when each required component is explicitly structured, validated, source-backed, immutable in the order-time fulfillment snapshot, and integrity/revision checked.
- City, neighborhood and street are required. Alley may be null only when the source explicitly confirms it is not applicable. Unknown, missing, unsupported or unresolved is not equivalent to not applicable.
- Building number, unit/apartment, floor, entrance/gate, access instructions, recipient name/phone, private delivery notes and exact customer delivery coordinates remain hidden before acceptance.
- If any required component or trust evidence is absent, invalid, stale, ambiguous or conflicting, apply Option A for that Shipment: show no destination details and no destination map marker. Do not fall back to free-text parsing, reverse geocoding, coordinate-derived labels, Store neighborhood, or another Shipment's data.
- A marker may use only a Geo-authorized area geometry or an explicitly approved representative point whose semantics and approximation are clear. A neighborhood/street centroid is not an exact customer location. If no suitable geometry exists, show no map marker; do not fabricate one.
- Each Shipment is evaluated independently. One valid destination does not authorize disclosure of another destination in the same Mission.

After acceptance, exact address/coordinates may be shown only to the authenticated Courier holding the active Assignment, from the pinned execution snapshot and subject to the separately approved recipient/identity policy. Acceptance does not authorize disclosure to other Couriers or unrelated Operations users.

## 5. Store pickup location requirements

Store pickup markers must originate from a Store-owned location fact included in or immutably referenced by the authorized fulfillment context. Logistics must not resolve a Store's current mutable profile location at offer-view time and silently substitute it for the order-time fact.

The Store source contract must define:
- stable Store identity and location revision/reference;
- whether the marker is an exact public business entrance/pickup point or a broader Store area;
- coordinate validity, provenance and freshness;
- behavior when a Store has no valid map location or its location changed after authorization.

If a valid Store marker is unavailable, the offer may still be shown with non-map Store context if that context is otherwise authorized; do not invent a marker or block unrelated valid Shipments unless the mission-level routing decision genuinely depends on it.

## 6. Routing and estimates — conditional, not guaranteed

The pre-acceptance map is a decision aid, not a navigation promise.

- Route geometry, road distance and travel-time estimates require an approved routing source and valid input locations.
- Straight-line distance may be used only if explicitly labelled as such; it must not be presented as road distance or ETA.
- If only some stops have valid routable locations, the UI must disclose partial coverage and avoid presenting a misleading complete route or total ETA.
- Traffic-aware estimates, live rerouting, turn-by-turn navigation and multi-Courier optimization are not required by this LOG-737 baseline.
- Multi-Store stop ordering remains a dispatch/planning decision. The map may visualize an approved proposed sequence but must not independently change the sealed Mission manifest or operational assignment.
- Provider outages, stale route data or incomplete geometry must degrade to a clear unavailable/partial state, not fabricated values.

## 7. Minimum Geo/Location coverage for V1

V1 does not require universal worldwide street/alley completeness. Initial launch coverage must be explicitly selected by the Platform/Geo owner based on actual launch geography and evidence.

For any launch area where LOG-733 pre-acceptance destination map preview is enabled, the source must support:
- stable city/locality identity and revision;
- stable neighborhood/district identity and revision;
- stable street/road identity and revision;
- explicit alley applicability state: resolved, explicitly not applicable, unsupported, or unknown/unresolved;
- captured localized labels at snapshot time;
- authoritative area geometry or representative-point semantics suitable for privacy-safe map display;
- provenance, dataset/source revision, freshness and validation outcome.

Coverage outside the approved launch area may remain unsupported. The system must expose coverage limitations and apply the no-preview fallback rather than imply global coverage.

## 8. Ownership and immutable data flow

- **Geo/Location (independent domain; Product/Platform Owner accountable):** geographic reference entities, hierarchy/relationships, stable IDs, localized labels, geometry/representative-point semantics, lifecycle/revisions, provenance and coverage.
- **Accounts / Address owner:** reusable personal address-book records and their privacy/access lifecycle.
- **Orders:** checkout-submitted destination facts and immutable generation-scoped snapshots, including the structured preview-safe geographic object and separately protected private execution details.
- **Stores:** Store pickup location facts and their revision/provenance.
- **Logistics:** immutable per-Shipment consumption, validation, pre/post-acceptance projection, Mission map context and dispatch integration. It must not query mutable source records to reconstruct historical previews.
- **Routing/map provider:** not selected. Any provider must be approved through platform governance and evaluated separately from Geo directory ownership.

A source change after authorization must not rewrite an existing Shipment's historical preview. A new authorization generation may carry a newly validated location snapshot according to Orders-owned lifecycle rules.

## 9. Provider evaluation criteria (no selection)

Any candidate Geo/map/routing source must be evaluated against:
- coverage at city, neighborhood, street and alley granularity in the intended launch geography;
- authoritative stable IDs, relationship validation and revision/history behavior;
- quality and semantics of map geometry and representative points;
- road network coverage and routing/ETA quality, separately from address-directory coverage;
- localization and script/transliteration support;
- freshness, update cadence, provenance and correction workflow;
- licensing, display, caching, redistribution and derived-data restrictions;
- privacy, data residency and permitted processing of private delivery coordinates;
- availability, latency, rate limits, cost and predictable scaling;
- exportability, portability, provider replacement and exit strategy.

A visually attractive basemap alone is not evidence of address resolution quality or routing suitability. Geo directory, basemap tiles, geocoding and routing may be separate authorities and must not be conflated.

## 10. Explicitly deferred from V1 baseline

Unless a later owner-approved requirement establishes a direct V1 need, defer:
- global street/alley coverage;
- exact customer pins before acceptance;
- turn-by-turn navigation and live traffic guarantees;
- automatic route optimization across all Couriers;
- geofencing and proximity-triggered state transitions;
- arbitrary free-text address geocoding inside Logistics;
- provider selection, procurement, integration and deployment topology;
- a generalized public maps/search API.

## 11. Acceptance and implementation gates

Before implementation:
1. Platform/Geo owner must approve launch geography, minimum data coverage and the authoritative Geo source strategy.
2. Geo owner must accept stable IDs, relationship validation, revision/history, geometry semantics, provenance and explicit coverage states.
3. Orders owner must accept and implement the versioned immutable structured destination preview and preserve private execution details separately.
4. Stores owner must accept and expose a versioned, order-time Store pickup location fact.
5. Privacy/Security must approve pre-acceptance map projection, approximation semantics, exact-coordinate withholding, Courier isolation and post-acceptance disclosure.
6. Routing/map provider and licensing must be selected and approved before road routes, distances or ETAs are represented as provider-backed.
7. Logistics must validate nested snapshot fields and enforce an explicit allowlist for map data; raw snapshots and source-private fields must never reach the Courier response.
8. Focused tests must cover missing/stale/conflicting locations, per-Shipment fallback, multi-Store isolation, wrong-Courier access, exact-coordinate/PII non-disclosure, map geometry semantics, partial routing coverage and immutable historical snapshots.

No endpoint, schema, migration, provider, API transport or code change is authorized by LOG-737.

## 12. Stage result

**V1 geographic requirements and pre-acceptance map-preview requirements: DEFINED.**  
**Owner approval:** map-preview requirement approved by Product Owner on 2026-12-02.  
**Cross-domain acceptance:** pending Geo, Orders, Stores, Routing/Map and Privacy/Security owners.  
**Provider selection and implementation:** not authorized.  
**LOG-733 Mission detail endpoint:** remains blocked until its source-contract, nested-validation and privacy gates are met.  
Documentation-only; no CI run is applicable.
