# LOG-741 — Domain Owner Decision Packet

**Date:** 2026-12-02  
**Repository:** reza-bagheri66/LOGISTICS / main  
**Status:** DECISION PACKET PREPARED — OWNER RESPONSES PENDING  
**Inputs:** LOG-739A, LOG-739B, LOG-740  
**Purpose:** Convert unresolved cross-domain questions into bounded decisions that can be accepted by the accountable domain owners. This packet does not record approval on behalf of any owner and does not authorize implementation.

## 1. Decision authority and response rules

The Product/Platform Owner coordinates the cross-domain decision process. Each domain owner accepts or rejects the decisions within that domain. Logistics records the resulting accepted contract and implements only after required source and privacy gates are closed.

A response may be:
- **ACCEPT** — accept the proposed default as written;
- **ACCEPT WITH AMENDMENT** — accept with an explicitly stated change;
- **REJECT** — reject the proposal and provide the required alternative;
- **DEFER** — leave unresolved with an owner and a condition/date or evidence required to reopen.

Silence, partial review, or acceptance by a different domain owner does not count as approval. A decision affecting more than one domain requires all named owners' acceptance. Product/Platform may resolve product trade-offs but cannot silently override a domain's data ownership or Privacy/Security constraints.

## 2. Decision register

### D-741-01 — Store pickup-point cardinality in V1
**Accountable:** Stores owner; Product/Platform for V1 scope  
**Proposal:** Support one explicitly designated default Courier pickup point per Store in initial V1. Keep the logical contract capable of multiple pickup points, but defer multiple active pickup points per Store until Store selection UX and operational tests exist.  
**Alternative:** Enable multiple pickup points in V1, with an explicit per-VendorOrder selection mechanism.  
**Reason:** Avoid ambiguous pickup selection while preserving a non-breaking extension path.  
**Required evidence:** Selection owner, fallback behavior, and examples for Store with missing/retired default.

### D-741-02 — Eligible pre-acceptance Store marker semantics
**Accountable:** Stores + Privacy/Security  
**Proposal:** Only a verified location explicitly designated as a Courier pickup point is eligible for a pre-acceptance marker. Do not represent a building centroid, approximate area, public entrance or unverified legacy coordinate as an exact pickup point.  
**Alternative:** Permit one or more additional semantic classes with explicit visual approximation and privacy rules.  
**Required evidence:** Approved semantic vocabulary, verification method, precision threshold, allowed display label and excluded access details.

### D-741-03 — Existing Store coordinate compatibility
**Accountable:** Stores + Orders + Privacy/Security  
**Proposal:** Treat existing Store latitude/longitude and snapshot-v1 copies as legacy primitives. No marker eligibility unless an evidence-backed, non-mutating compatibility rule proves semantic type, precision and trustworthiness. Never query mutable Store profile to repair an old snapshot.  
**Alternative:** Define a migration that creates verified pickup-location records before new authorizations; historical snapshots remain unchanged.  
**Required evidence:** Migration strategy, treatment of unverifiable records, and explicit statement that historical v1 data is not rewritten.

### D-741-04 — Required destination components and alley applicability
**Accountable:** Geo + Orders  
**Proposal:** Require resolved City/Locality, Neighborhood/District and Street/Road. Alley must be explicitly RESOLVED or explicitly NOT_APPLICABLE. UNKNOWN, MISSING, UNSUPPORTED or UNRESOLVED blocks preview.  
**Alternative:** A different minimum hierarchy, but it must be justified by launch geography and preserve unambiguous states.  
**Required evidence:** Country/launch-area examples, hierarchy relationship rules and saved-address/one-off checkout parity.

### D-741-05 — Destination geometry eligibility
**Accountable:** Geo + Privacy/Security  
**Proposal:** Geo supplies or explicitly approves an area geometry/representative point with a declared approximation class, source/revision, provenance and uncertainty semantics. Logistics never generates it from exact coordinates or address text.  
**Alternative:** No pre-acceptance destination marker in V1; show structured labels only if separately approved, or retain full Option A (no destination disclosure).  
**Required evidence:** Geometry semantics, visual treatment, minimum uncertainty/precision, privacy review and behavior when geometry is unavailable.

### D-741-06 — Unresolved user-entered destination
**Accountable:** Orders + Geo; Privacy/Security consulted  
**Proposal:** An unresolved or user-entered free-text component is not eligible for pre-acceptance preview. Orders independently decides whether that address may proceed for fulfillment under checkout policy; preview eligibility must not be used to silently reject otherwise permitted orders.  
**Alternative:** Require authoritative resolution before the order can be submitted/fulfilled.  
**Required evidence:** Explicit distinction between checkout acceptance, fulfillment eligibility and map-preview eligibility.

### D-741-07 — Snapshot versioning and immutability
**Accountable:** Orders; Accounts and Geo consulted  
**Proposal:** Introduce a new versioned fulfillment snapshot contract; preserve v1 bytes and semantics unchanged. Pin Store pickup facts, Geo IDs/revisions/captured labels/geometry evidence and validation outcome to the exact VendorOrder authorization generation. Saved-address edits never mutate an authorized snapshot.  
**Alternative:** None that mutates v1; a different new-version rollout plan may be proposed.  
**Required evidence:** Version identifier, canonicalization/hash compatibility, generation binding, rollout/rollback, legacy handling and checkout parity tests.

### D-741-08 — Exact execution destination disclosure
**Accountable:** Privacy/Security + Orders + Logistics  
**Proposal:** Do not release exact execution facts on offer acceptance alone. Release only the minimum facts for the exact Shipment to the authenticated Courier whose active Assignment covers it, with audit. Scope access by Shipment, Assignment and execution stage.  
**Alternative:** More restrictive staged release or a documented additional verification step. Any broader disclosure requires explicit Privacy/Security approval.  
**Required evidence:** Recipient verification, access start/expiry/revocation, reassignment behavior, audit fields, Operations exception policy and denial tests.

### D-741-09 — Multi-Store/Multi-Assignment isolation
**Accountable:** Logistics + Privacy/Security; Orders consulted  
**Proposal:** Validate and project each Shipment independently. A Courier receives exact details only for Shipments covered by that Courier's active Assignment. Do not merge or borrow destination components, coordinates or access rights across Shipments.  
**Alternative:** A narrowly defined shared-Mission execution model, only if Assignment and custody semantics still isolate each Shipment.  
**Required evidence:** Mission examples with multiple Stores, split Couriers, one invalid destination and reassignment/handoff cases.

### D-741-10 — Routing and partial-coverage claims
**Accountable:** Product/Platform and future Routing authority; Privacy consulted  
**Proposal:** Select map display and routing authorities independently. Road route, distance and ETA are shown only when computed by an approved routing authority from eligible pinned points. Clearly disclose partial coverage; never infer road distance/ETA from haversine or Store-ranking distance.  
**Alternative:** V1 map shows markers only, with no route/distance/ETA.  
**Required evidence:** Coverage, licensing, privacy, availability, cost, route semantics, ETA uncertainty, observability and provider exit strategy.

## 3. Domain acceptance checklist

### Stores
- D-741-01, D-741-02, D-741-03 accepted or amended.
- Stable pickup-location identity/revision, semantic type, precision, verification/provenance and lifecycle defined.
- Deterministic pickup selection and missing/retired behavior defined.

### Geo/Location
- D-741-04 and D-741-05 accepted or amended.
- Launch coverage and authoritative source strategy identified or explicitly deferred.
- Stable IDs, parent relationships, revision/lifecycle, captured labels, alley applicability and geometry semantics accepted.

### Orders and Accounts
- D-741-03, D-741-06 and D-741-07 accepted or amended by relevant owners.
- Saved-address and one-off checkout paths produce equivalent source contract outcomes.
- Immutable generation snapshot and legacy v1 behavior accepted.

### Privacy/Security
- D-741-02, D-741-03, D-741-05, D-741-06, D-741-08 and D-741-09 reviewed.
- Pre-acceptance and post-acceptance allowlists, purpose limitation, retention, audit and denial behavior approved.

### Logistics
- D-741-08 and D-741-09 accepted as enforcement obligations.
- No raw snapshot serialization; strict nested validation and explicit projections required.
- Endpoint remains blocked until upstream source contracts and Privacy gates are accepted.

## 4. Dependency and implementation gates

The implementation order is:

1. Record owner decisions D-741-01 through D-741-10.
2. Close Stores pickup-location and Geo reference/geometry contracts.
3. Close Orders/Accounts snapshot versioning and compatibility contract.
4. Obtain Privacy/Security approval for disclosure projections.
5. Produce a concrete versioned source schema and Logistics projection/API contract.
6. Implement strict validation and access control with focused tests.
7. Select map and routing providers independently, then implement map display.

A deferred decision blocks only the capability that depends on it where safe isolation is possible. It must not be silently treated as accepted. For example, if destination geometry is deferred, Store markers may still be designed independently once their own source and Privacy gates are accepted; the destination marker remains unavailable.

## 5. Explicit implementation hold

Until the relevant decisions are accepted:
- do not change Orders, Stores, Accounts or Geo schemas;
- do not add snapshot-v2 fields or migrations;
- do not add Courier Mission detail/map endpoints;
- do not disclose legacy v1 exact destination coordinates or PII;
- do not choose or integrate map, Geo or routing providers;
- do not mark LOG-733 unblocked.

## 6. Stage result

**LOG-741 decision packet: COMPLETE.**  
**Owner decisions: PENDING; no approvals are inferred.**  
**No code/schema/migration/API/provider changes authorized.**  
**Tests/CI: not run; documentation-only.**  
**LOG-733 Mission detail endpoint: BLOCKED.**

**Next stage after owner responses:** record accepted/amended/deferred decisions, update the domain contracts, then prepare the implementation-ready versioned snapshot and Logistics projection contract. Do not repeat the LOG-739/740 analysis unless a decision introduces a material change.
