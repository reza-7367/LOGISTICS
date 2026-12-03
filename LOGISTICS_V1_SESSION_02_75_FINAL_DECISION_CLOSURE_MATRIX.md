# Session 02.75 — Logistics V1 Final Decision-Closure Matrix

- Repository authority: `reza-bagheri66/LOGISTICS@main` only.
- Baseline HEAD reviewed: `ff73587f00064b8da5f9e222e21c4f14d8a33eaf`.
- Purpose: classify accepted decisions, repository-evidence closures, and residual owner/runtime blockers without repeating broad source audits.
- This is a documentation disposition. It does not claim tests, PostgreSQL inspection, external owner response, or implementation.

## 1. Status vocabulary

- **APPROVED_CLOSED** — an explicit authorized decision closes the stated semantic/policy question within its scope.
- **CLOSED_WITH_GUARD** — the bounded decision is settled, but its guard, source conformance or proof remains mandatory.
- **OPEN_INTERNAL** — an internal contract, source, documentation or implementation discrepancy remains.
- **OPEN_EXTERNAL** — an external owner/provider/authority or approval is missing.
- **OPEN_RUNTIME** — executable, PostgreSQL, concurrency, provider-sandbox or operational evidence is missing.

A status applies only to the named clause and scope; it does not close a whole package by association.

## 2. Governing scope and precedence

| Decision / domain | Current disposition | Evidence in this repository | Status | Remaining work / owner | V1 gate |
|---|---|---|---|---|---|
| LOG-525 — customer last-mile scope | V1 is customer orders from originating Store to customer destination; multi-store order segments are coordinated separately | `LOGISTICS_DECISION_LOG.md` §LOG-525; `LOGISTICS_INTEGRATION_CONTRACTS.md` §123; `LOGISTICS_DATA_MODEL.md` §126 | APPROVED_CLOSED | Scope expansion requires a new explicit decision | Closes scope question; not contract/physical freeze |
| LOG-526/527 — participant applicability | Orders is primary business boundary; Stores supplies Store facts; Accounts identity/address; Geo shared technical capability; Carrier external. No direct Inventory participant or shop-accounting dependency in current V1. Historical broader artifacts are retained, not silently closed | Decision Log §LOG-526/527; `LOGISTICS_V1_CROSS_APP_CONTRACT_RECONCILIATION.md` §2–4; Integration Contracts §124–125 | CLOSED_WITH_GUARD | Keep Orders-mediated eligibility; preserve future-scope artifacts; do not create direct Inventory/Accounting coupling | Prevents scope creep; does not close Orders/Stores contracts |
| Repository authority | All further Logistics work and Git operations use this repository only | Decision Log §LOG-543; current branch/tree | APPROVED_CLOSED | No other repository is an audit source | Binding workflow boundary |
| Repository content/documentation alignment | Root README and inherited tracked source still describe the PinMarket/FreshMarket product, while the active work target is the dedicated LOGISTICS repository | Current `README.md`; current recursive tree; Decision Log §LOG-522/523 historical record | OPEN_INTERNAL | Preserve files; do not edit product code or remove history. Repository-level cleanup/archival policy needs an explicit user decision before destructive or broad moves | Does not block bounded architecture closeout; blocks claiming a clean standalone source tree |

## 3. Decision and contract matrix

| ID / domain | Current decision | Evidence source | Status | Exact remainder / owner | Blocks |
|---|---|---|---|---|---|
| OD-01 Store schedule/readiness | Schedule-aware deferral; overnight shifts; no invented commitment while manually closed or without a valid window | Decision Log §LOG-541; Orders/Shipment Contract §5; Session 02.74 P0 register | CLOSED_WITH_GUARD | Orders/Stores source conformance, immutable effective-window behavior and race proof | V1 operational proof; implementation |
| OD-02 preparation snapshot | Immutable per-VendorOrder order-time commitment with Stores configuration provenance | Decision Log §LOG-541; Orders/Shipment Contract §12 | CLOSED_WITH_GUARD | Source snapshot absent in inspected baseline; owner acknowledgement and PostgreSQL race proof | P0-01 |
| OD-03 fulfillment eligibility/generation | Orders must issue explicit versioned fulfillment eligibility; same authorized generation maps to one canonical Shipment | Decision Log §LOG-541; Orders/Shipment Contract §§2–4 | CLOSED_WITH_GUARD | Source command/event, generation identity, canonical Shipment and replay/conflict proof not implemented/evidenced | P0-02 |
| OD-04 Store actor authority | Action-specific active authority: STAFF may prepare and assert readiness but cannot cancel or write generic shipped; MANAGER/actual OWNER may perform authorized Store operations and request cancellation; STAFF Store-release attestation requires explicit active Shipment-scoped OWNER delegation; Custody still requires independent Courier evidence | Decision Log §LOG-541 and LOG-548; Pickup/Custody Contract §§1–2, §11 | CLOSED_WITH_GUARD | Stores permission source, delegation record, revocation ordering and actor audit remain unproven | P0-01/P0-02 |
| OD-05 cancellation/stock | Before handover, restore only with atomic proof no handover occurred; after pickup, no automatic stock restoration | Decision Log §LOG-541; Pickup/Custody Contract §5; Return Contract §5 | CLOSED_WITH_GUARD | Current source/test expectation conflicts: paid cancellation from shipped restores stock. Stores/Product owner correction and race proof required | P0-03 |
| OD-08 returns/disposition | Logistics owns return transport/custody evidence; Stores/Product owns receipt, inspection, disposition and stock effect | Decision Log §LOG-541; Return Contract §§1–5 | CLOSED_WITH_GUARD | Whole-Shipment baseline; partial return not approved; receiving authority and stock acknowledgement unproven | P0-06 |
| OD-06 Identity/OTP | No provider/identity owner selected; Shipment-scoped authorization semantics only | Decision Log §LOG-544; Session 02.74 intake worksheet; Recipient Contract §§1–4 | OPEN_EXTERNAL | Identify accountable Identity/OTP owner, verified-phone claim authority, guest/delegate policy, threat model and sandbox | P0-04 |
| OD-07 Notifications | No shared provider/service owner selected; semantic notification/delivery separation only | Decision Log §LOG-544; Session 02.74 intake worksheet; Recipient Contract §§5–7 | OPEN_EXTERNAL | Identify service owner/provider, channels, event idempotency, receipt, retry, timeout and sandbox | P0-05 |
| Shipment creation and multi-store split | One eligible VendorOrder/fulfillment generation maps to at most one canonical Shipment; each Store segment remains distinct | Orders/Shipment Contract §§2–4; Integration Contracts §140 | CLOSED_WITH_GUARD | Source authorization, immutable snapshot and executable idempotency/conflict proof | P0-02 |
| Store pickup / Custody | Pickup requires matching Shipment-scoped Store handover and Courier receipt; Assignment is not Custody | Pickup/Custody Contract §§2–4; Integration Contracts §140 | CLOSED_WITH_GUARD | Actor authority, custody holder persistence, duplicate/out-of-order and PostgreSQL concurrency proof | P0-02/P0-03 |
| Return / inspection / stock | Return transport, physical Store receipt, inspection, disposition and stock mutation are distinct facts | Return Contract §§2–5 | CLOSED_WITH_GUARD | Receiving/inspection authority and owner-side stock acknowledgement; no Logistics stock mutation | P0-06 |
| FacilityHold H-A | At most one ACTIVE FacilityHold per CustodyUnit; multiple causes do not create multiple active Holds | Decision Log LOG-466; Data Model §138; Integration Contracts §118 | CLOSED_WITH_GUARD | Cause taxonomy, release authority, movement compatibility and database enforcement remain open | Physical design/runtime |
| Facility identity/cardinality | No key order/cardinality selected. Prior tuple-order conflict is an unsubstantiated documentation assertion, not a verified source conflict | Decision Log LOG-522/523; Data Model §§170–179; `FACILITY_IDENTITY_CARDINALITY_DECISION_FRAMEWORK.md` §7 | OPEN_INTERNAL | No Logistics Facility model/migration/catalog object was identified in the recorded tree review; establish actual domain identity, tenant scope, relationships and PostgreSQL evidence before choosing any key | SCR-G06 / physical design |
| FK/relationship candidates | No cross-app FK, ORM relation, index, constraint or Migration is approved | Data Model §§177–179; Integration Contracts §§139–140; Decision Log LOG-523/526 | OPEN_INTERNAL | Keep typed IDs/contracts as the current boundary; any future FK candidate needs source ownership, cardinality, tenant/delete semantics, migration graph and concurrency proof | Physical Design Freeze |
| Geo/spatial | Reuse shared WGS84/PostGIS/spatial selectors; Haversine is straight-line only, not road ETA | Cross-App Register XAPP-09a; Source Evidence Closure Plan P1-02 | CLOSED_WITH_GUARD | Road routing, Courier GPS ingestion, stale-state and privacy controls remain P1 | Not a P0 architecture blocker |
| Carrier booking / timeout | Carrier owns booking state; uncertain acceptance remains UNKNOWN until authoritative reconciliation | Integration Contracts carrier sections; Decision Log carrier proof entries | CLOSED_WITH_GUARD | Named provider contract, tariff authority, idempotency, callback/lookup and sandbox proof remain open | External contract/runtime |
| TransportPlan / Mission / Assignment | TransportPlan owns route coordination; Mission/Assignment semantics and Shipment-scoped custody are distinct | Architecture and Integration Contracts §§136–138 | CLOSED_WITH_GUARD | Multi-Shipment operational proofs, persistence/cardinality and PostgreSQL concurrency remain open | Physical/runtime |
| Ownership / operator / tenant / custody | FacilityOwnership, FacilityOperatorAssignment, FacilityTenantAssignment and CurrentCustody are distinct domain relationships | Data Model Facility sections; LOG-507 framework | CLOSED_WITH_GUARD | Temporal overlap, authority, tenant scope, identity/cardinality and delete/retention semantics need evidence | SCR-G06/SCR-G07 |
| Measurement / freight | V1 measurement semantics and immutable observation/snapshot concepts are bounded; numeric policy/storage bounds are not approved | Architecture §§123–134; LOG-451..LOG-461; Data Model | CLOSED_WITH_GUARD | Q3 business evidence, per-field numeric bounds, precision/scale/overflow and golden/adversarial proofs | Physical Design Freeze |
| PostgreSQL/persistence | PostgreSQL is required for credible locking/constraint/concurrency evidence; no SQLite substitution | P0 register §6; Transaction Proof Plan; Physical Design Readiness Matrix | OPEN_RUNTIME | Execute approved independent-connection race, rollback, uniqueness and replay proofs after physical candidate/owner contracts | Physical Design/implementation |
| Migration readiness | No Logistics migration graph, FK direction, index/constraint set or migration order is frozen | Data Model §§177–178; Integration Contracts §140 | OPEN_INTERNAL | Only after contract and physical proof; dependency graph must be checked against actual Logistics app boundary | Physical Design Freeze |

## 4. P0/P1 package disposition

| Package | Current classification | Minimum remaining closure evidence |
|---|---|---|
| P0-01 schedule/preparation/readiness | CLOSED_WITH_GUARD (policy) + OPEN_INTERNAL + OPEN_RUNTIME (source/proof) | Immutable VendorOrder snapshot, correct schedule/manual-closure semantics, STAFF readiness permission enforcement, timezone/DST and PostgreSQL race proof |
| P0-02 eligibility/generation/Shipment | CLOSED_WITH_GUARD (semantics) + OPEN_INTERNAL + OPEN_EXTERNAL + OPEN_RUNTIME (source/proof) | Orders-authorized versioned eligibility and generation identity, canonical Shipment, same-generation replay, conflict quarantine, acknowledgement/reconciliation |
| P0-03 cancellation/custody/stock | CLOSED_WITH_GUARD (policy) + OPEN_INTERNAL + OPEN_RUNTIME (Logistics-owned source/proof) | Inherited PM cancellation behavior is historical/non-authoritative for this repository; future Logistics-owned integration must implement revision-bound NO_HANDOVER arbitration, cancellation barrier vs pickup, Stores/Product idempotent acknowledgement and replay/rollback proof |
| P0-04 recipient Identity/OTP | OPEN_EXTERNAL + OPEN_RUNTIME | Named owner, verified-phone and guest/delegate policy, approved threat model, sandbox and scoped challenge proof |
| P0-05 Notifications | OPEN_EXTERNAL + OPEN_RUNTIME | Named service/provider, channel and receipt semantics, stable deduplication, retry/timeout reconciliation, sandbox |
| P0-06 return/inspection/disposition | CLOSED_WITH_GUARD (policy) + OPEN_INTERNAL + OPEN_EXTERNAL + OPEN_RUNTIME (source/proof) | Whole-Shipment-only operational return; partial receipt becomes discrepancy/review; authorized receiving, inspection/disposition, Stores/Product stock acknowledgement and replay proof |
| P1-01 Store-nominated Courier | OPEN_EXTERNAL/INTERNAL | Store nomination/revocation and Logistics eligibility/override contract |
| P1-02 routing/GPS/privacy | OPEN_INTERNAL/EXTERNAL | Road-route provider or explicit no-road-ETA boundary, GPS freshness/session and privacy controls |

## 5. Cross-register reconciliation

- SCR-G01..G07 remain open as historical broader proof registers. Under LOG-525/527, direct Inventory and shop-Accounting obligations are not current V1 participant contracts; preserve them as future-scope evidence, not as closed obligations.
- LOG-466 H-A remains binding. Its physical enforcement is not proven.
- The Facility tuple-order statement must be corrected wherever described as a verified source conflict. The current evidence says it is unsubstantiated; broader identity/cardinality remains open.
- D-ID and D-NOT remain NOT_PREPARED; no dispatch, acknowledgement or response is recorded.
- Existing test methods are unrun or partial; all proposed P0 cases and OP-01..OP-34 remain NOT EXECUTED.

## 6. Freeze and authorization state

- V1 business scope: APPROVED.
- Logical domain boundaries and the decisions explicitly listed above: accepted only within their stated scope and guards.
- Cross-app Contract Freeze: NOT APPROVED.
- Physical Design Freeze: NOT APPROVED.
- Implementation Authorization: NOT APPROVED.
- PostgreSQL/provider/runtime proof: NOT RUN.
- This matrix does not convert documentary completeness into operational readiness.

## 7. Exit criteria for Session 02.75

Matrix reconciled against current LOGISTICS documents; every closure is scoped; residual owner/runtime blockers remain explicit; no implementation or freeze is inferred. The bounded architecture closeout and handoff sequence are handled in Sessions 02.76–02.77.
