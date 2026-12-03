# LOG-749 — Orders–Logistics Integration Physical Design (DRAFT)

Date: 2026-12-02  
Status: **IMPLEMENTATION IN PROGRESS — ORDERS UUID + TRANSACTIONAL OUTBOX SOURCE SLICE COMMITTED; TEST/CI EVIDENCE AND PLATFORM/SECURITY/PRIVACY GATES REMAIN**

## 1. Purpose and scope

Translate the eight owner-approved LOG-748 decisions into a concrete, reviewable physical design for the existing Django monolith. This document covers only persisted Orders fulfillment authorization → Logistics Shipment creation/revocation reconciliation. It does not design map preview, Geo, Routing, Courier eligibility, customer delivery proof or financial settlement.

Repository source reviewed on main:
- `orders/models.py`: `VendorOrderFulfillmentAuthorization`
- `orders/services.py`: authorization issue/revoke services and immutable fulfillment snapshot builder
- `logistics/shipments/models.py` and `logistics/shipments/services.py`: Shipment persistence and trusted-caller resolver
- `logistics/dispatch_views.py`, `logistics/urls.py`: current Dispatch HTTP boundary

## 2. Source facts and current seams

### Orders source

The current authorization model has:
- FK to VendorOrder; positive generation; unique idempotency key
- ACTIVE/REVOKED status
- immutable JSON snapshot and SHA-256
- authorization/revocation actor and timestamps/reason
- unique (VendorOrder, generation) and one-active-authorization-per-VendorOrder constraints

The issue and revoke services are transaction.atomic and lock Order → VendorOrder → Store → Authorization in their relevant paths. Authorization creation currently returns the persisted record but does not publish an integration event or write an Outbox row.

The revoke service is currently stricter than the general LOG-748 stage matrix: it rejects revocation when VendorOrder is shipped/completed and also rejects when any StorePackageHandover exists for that authorization generation. It therefore does not currently permit post-handover/post-Custody revocation. This existing source rule must not be weakened as part of this integration slice. The LOG-748 custody-preservation rule remains a safety invariant for late, replayed, imported or future correction events and for operational reconciliation.

### Logistics source

Shipment currently persists immutable source authorization reference, VendorOrder/Order/Store references, generation, idempotency key, snapshot schema, full source snapshot and SHA-256. Database uniqueness exists for authorization reference, (VendorOrder, generation) and source idempotency key.

The resolver validates the supplied ACTIVE status, scalar references, generation, snapshot structure/hash and identity consistency, then idempotently creates/resolves a Shipment. It does not load the persisted Orders authorization. No Orders→Logistics adapter, durable event Inbox or Outbox consumer was found in the inspected source. The resolver is not a public HTTP endpoint and must remain internal.

The current Orders snapshot contains recipient PII and exact destination facts. The integration message must not duplicate this snapshot or expose it through client-facing APIs.

## 3. Proposed runtime topology

1. Orders authorization service creates or revokes the exact authorization record.
2. In the **same Orders database transaction**, Orders writes one immutable Outbox event describing the lifecycle transition.
3. A background publisher claims pending Outbox rows and delivers them at least once to the Logistics consumer boundary. **Owner-approved conditional decision:** use the mandatory Platform event dispatcher/worker convention if one exists and is applicable; only if no such standard exists, use a database-backed worker exposed through a Django management-command entry point in the current monolith. Do not create a competing platform mechanism. No scheduler/queue product is selected here.
4. Logistics writes the event into a durable Inbox and processes it idempotently.
5. The trusted integration adapter obtains the exact persisted authorization through an Orders-owned internal read port, validates current state, generation, snapshot and hash, then calls the existing internal Shipment resolver for activation events.
6. Revocation events invoke a Logistics-owned reconciliation service. They never delete Shipment, Assignment or Custody history.

**Important source-data boundary:** The event envelope carries references and integrity metadata, not recipient name/phone, exact address/coordinates, Store phone or raw snapshot. The trusted internal read port returns the immutable source record only to the server-side Logistics adapter. It must not be reachable through a client endpoint. The adapter verifies the persisted record itself; caller-supplied status/hash is never authoritative.

## 4. Event envelope proposal

Minimum immutable envelope:
- `event_id`: UUID, globally unique
- `event_type`: AuthorizationActivated | AuthorizationRevoked
- `event_schema_version`: explicit major/minor version
- `authorization_ref`: stable immutable source identifier
- `vendor_order_ref`
- `generation`: positive integer
- `lifecycle_version`: monotonic per authorization (or equivalent source sequence)
- `occurred_at`: timezone-aware timestamp
- `source_snapshot_schema` and `source_snapshot_sha256`
- `correlation_id`, optional `causation_id`
- event-specific non-PII transition metadata

No raw fulfillment snapshot, recipient PII, exact address, exact coordinates, phone number, access instructions or item-level data should be copied into the envelope.

**Owner-approved physical-design decision — stable reference:** Add an immutable UUID `reference` to the Orders authorization record, with a unique database constraint. Do not use the Django integer PK as the cross-domain identity. Backfill existing authorization rows deterministically and idempotently; map existing Shipment source references to the new UUID without changing historical Shipment identity or snapshot evidence. The migration must detect collisions/missing mappings and stop safely rather than guess. The exact migration implementation and rollback procedure remain subject to migration review.

## 5. Orders Outbox physical shape

Proposed Orders-owned model/table: `VendorOrderFulfillmentOutboxEvent`.

Fields:
- UUID primary/reference and unique event_id
- FK to exact authorization record (PROTECT)
- event type and event schema version
- authorization reference, VendorOrder reference, generation and lifecycle_version copied as immutable routing/index fields
- payload JSON containing only the approved envelope
- payload SHA-256
- status: PENDING, PUBLISHING/LEASED, PUBLISHED, RETRY, QUARANTINED
- attempts, available_at, lease_token/lease_expires_at
- created_at, published_at, last_error_code (bounded, non-sensitive)

Constraints/indexes:
- unique event_id
- unique (authorization, lifecycle_version) or equivalent unique transition key
- index (status, available_at, created_at) for claim scans
- index (authorization_ref, generation, lifecycle_version) for audit/recovery

The Outbox row is inserted in the same transaction as the authorization ACTIVE/REVOKED state change. A repeated revoke that returns an already-REVOKED authorization must not create another transition event. Publisher claiming should use row locks with skip_locked where supported, bounded leases and deterministic retry. Publishing success is recorded only after the transport/consumer handoff is durably acknowledged; crash-after-delivery-before-marking-published is expected and handled by Inbox dedupe.

## 6. Logistics Inbox physical shape

Owner-approved physical-design component: Logistics-owned model/table `OrdersFulfillmentInboxEvent`, with a unique `event_id` and a separate unique logical-transition key.

Fields:
- UUID primary key
- unique event_id
- event_type/schema version
- authorization_ref, VendorOrder reference, generation, lifecycle_version
- payload JSON and payload SHA-256
- processing state: RECEIVED, PROCESSING, PROCESSED, DUPLICATE, STALE, REJECTED, QUARANTINED, RECONCILIATION_REQUIRED
- received_at, processed_at, attempt_count, next_attempt_at
- correlation_id/causation_id
- bounded error_code and operator/replay audit references

Constraints/indexes:
- unique event_id (deduplicates transport redelivery)
- unique logical transition identity (authorization_ref, generation, lifecycle_version, event_type) to detect semantically duplicated events with a different event_id
- index (state, next_attempt_at, received_at)
- index (authorization_ref, generation, lifecycle_version)

Inbox receipt and event persistence must be atomic. Processing state transitions must be guarded by row locking/lease or compare-and-set. Do not hold an Inbox row lock while making an unbounded external network call. The trusted Orders read port is internal to the same application/database in this deployment; if topology changes, the port and retry boundary must be revisited.

## 7. Lifecycle and ordering algorithm

For every event:
1. Validate envelope shape, event schema major version, UUID, scalar types, positive generation, lifecycle_version, timestamp, payload hash and required fields.
2. Insert Inbox row. Exact event_id replay returns the prior outcome; same logical transition under another event_id is classified as semantic duplicate or conflict after comparing immutable payload identity.
3. Compare generation and lifecycle_version against the latest known event state for the exact authorization identity. Never use occurred_at alone for ordering.
4. Fetch the exact persisted Orders authorization through the trusted Orders read port. Verify stable reference, VendorOrder, generation, current status, immutable snapshot hash and snapshot schema.
5. For an activation event: create/resolve Shipment only if the persisted authorization is still ACTIVE and its generation/version matches. If it is already REVOKED or superseded, mark the activation STALE/REJECTED without creating dispatchable work. Call the existing resolver only with server-derived persisted facts.
6. For a revocation event: reconcile the exact Shipment and operational state using the stage matrix below. Preserve immutable audit facts.
7. Mark the Inbox outcome and any Logistics-owned projection/reconciliation update in one Logistics transaction.

Out-of-order activation after revocation must not create a Shipment. If current source state and event history cannot establish a safe monotonic outcome, quarantine and require reconciliation; never infer ordering from delivery time.

## 8. Revocation stage matrix

- No Shipment: record the revocation outcome; reject any later stale activation for the same generation.
- Shipment exists, no offer/Assignment/PickupAttempt/Custody: mark the fulfillment operationally blocked and close/cancel only through an explicit Logistics service; retain Shipment source history.
- Offer issued, not accepted: withdraw outstanding offers and prevent new offers for that generation.
- Assignment accepted, no PickupAttempt/Custody: stop progression and use existing safe pre-pickup Assignment closure rules; never directly mutate status fields.
- Arrival/PickupAttempt exists without confirmed receipt/Custody: mark RECONCILIATION_REQUIRED. Do not presume package is free.
- Confirmed Courier Custody: never delete/release it due to a revocation event. Keep the current holder responsible until evidenced handoff, delivery, return or governed physical recovery.
- Delivered/returned/closed: preserve operational history; late source correction is audited and routed to business reconciliation.

Current Orders revoke service already blocks revocation after StorePackageHandover and after VendorOrder shipped/completed. Do not remove those guards in this implementation. The Logistics matrix is defensive against late/duplicate/out-of-order events and future source corrections, not permission to bypass Orders' current business rules.

## 9. Race and transaction behavior

- Orders authorization mutation + Outbox insert: one local transaction, preserving existing lock order.
- Outbox publish: at-least-once; publisher lease may expire and duplicate delivery is normal.
- Logistics Inbox receipt: unique event_id insert; duplicate conflict is read and classified, not treated as an unhandled server error.
- Inbox processing + Shipment creation/reconciliation: one local transaction where possible. Shipment's current uniqueness constraints remain authoritative for one source generation.
- Activation/revocation race: lifecycle_version plus persisted current authorization state decide whether Shipment can be created or must be reconciled. If a valid order cannot be established, fail closed.
- Do not use cross-domain distributed transactions or two-phase commit.
- Avoid holding Orders row locks while performing queue/network publication; Outbox is the commit boundary.

## 10. Retry, quarantine and manual recovery

- Retry transient DB/transport failures with bounded exponential backoff and jitter. The attempt ceiling, maximum event age, lease duration, retention and dead-letter/quarantine alert thresholds are runtime configuration values and must be approved by Platform/SRE before production rollout; do not hard-code guessed operational values into the domain model.
- Schema-invalid, unsupported-major-version, identity/hash mismatch and impossible lifecycle transitions are quarantined, not hot-loop retried.
- Quarantined/reconciliation-required events require restricted Operations/SRE action with reason, actor, timestamp and immutable audit.
- Replay reuses the original event_id and payload; it must not fabricate a new lifecycle event or alter source facts.
- No manual action may fabricate StorePackageHandover, CourierReceipt, ShipmentCustody, delivery or return evidence.
- Alert on oldest pending age, repeated delivery failures, quarantine count, processing lag, stale activation, and unresolved Custody reconciliation.

## 11. Migration and rollout sequence

1. Add Orders stable authorization UUID reference and compatibility/backfill plan.
2. Add Orders Outbox model, constraints and migration.
3. Add Logistics Inbox model, constraints and migration.
4. Add Orders-owned internal read port for exact authorization retrieval and a Logistics trusted adapter.
5. Wire Outbox creation into every authoritative authorization lifecycle mutation path (issue, explicit revoke, and any VendorOrder status/cascade path that changes authorization state), within the same existing transaction. First enumerate and test all mutation paths; no path may bypass event creation.
6. Add publisher/consumer worker entry points using the mandatory Platform dispatch mechanism if one exists; otherwise use the accepted DB-backed Django management-command worker. Keep the worker idempotent and safe under duplicate process execution.
7. Add activation consumer and prove persisted authorization → adapter → Shipment end-to-end.
8. Add revocation reconciliation by operational stage.
9. Add focused tests and cross-domain CI gates; do not run Full Suite for each small edit.

Do not deploy the publisher before the consumer is available, and do not enable event publication until migrations, backfill, idempotency and rollback/operational recovery are verified.

## 12. Focused verification plan

Orders:
- authorization creation and Outbox row commit atomically
- rollback leaves neither active authorization nor event
- revocation and Outbox event commit atomically
- already-revoked replay does not create another event
- stable reference uniqueness/backfill consistency

Logistics:
- exact persisted authorization is loaded by trusted adapter
- ACTIVE matching generation creates one Shipment
- REVOKED, stale generation, wrong VendorOrder, bad hash or unknown major version cannot create Shipment
- duplicate event_id and duplicate logical transition are harmless
- out-of-order activation/revocation does not create dispatchable stale work
- revocation tests for each operational stage
- confirmed Custody is never released by revocation
- quarantine/replay is audited and cannot fabricate physical facts

Cross-domain:
- crash after publish but before Outbox acknowledgement causes harmless redelivery
- concurrent activation/revocation converges safely
- no client endpoint accepts authorization facts
- event envelope and logs contain no recipient PII/exact destination data
- Shipment uniqueness remains intact under concurrent consumers

## 13. Owner-approved physical-design decisions and remaining gates

The Product/Platform Owner explicitly confirmed all five LOG-749 physical-design decisions on 2026-12-02. These are binding design decisions for this integration slice:

1. **Worker and transport convention — OWNER APPROVED, CONDITIONAL:** use a mandatory applicable Platform event dispatcher/worker convention if one exists. If none exists, use a database-backed worker exposed through a Django management-command entry point in the current Django monolith. Do not introduce a competing transport/worker mechanism. The Platform convention check remains an evidence gate before implementation.
2. **Stable authorization identity — OWNER APPROVED:** add an immutable, unique UUID authorization reference to the Orders authorization record. Backfill existing rows deterministically and idempotently; preserve historical Shipment identity/snapshot evidence; detect collisions or missing mappings and stop safely. Migration and rollback details still require technical review.
3. **Durable Logistics Inbox — OWNER APPROVED:** implement a separate Logistics-owned durable Inbox with unique event-ID deduplication and logical-transition deduplication, plus the lifecycle/processing and audit fields described above.
4. **Trusted Orders read boundary — OWNER APPROVED:** use an Orders-owned internal read port against the same application/database in the approved current monolith topology, callable only by the trusted server-side Logistics adapter. It is not a public/client endpoint. If the deployment topology changes, preserve the port contract and revisit its implementation.
5. **Recovery and failure handling — OWNER APPROVED:** bounded retry, quarantine for invalid/unsupported/conflicting events, and restricted reasoned/audited replay and reconciliation. Replay reuses the original event identity/payload; no recovery action may fabricate physical evidence.

The conditional Platform choice does not assert that a mandatory standard exists or that it does not. Its existence and applicability must be verified before selecting the worker implementation. Likewise, concrete retry/lease/retention/dead-letter/alert thresholds and operational access controls are intentionally not guessed; Platform/SRE and Privacy/Security must approve them.

Remaining gates before publisher activation and production rollout:
- Verify and record the applicable Platform event/worker standard; apply the conditional worker decision above.
- Inspect every Orders authorization mutation path, including indirect VendorOrder status/cascade paths, and ensure the Outbox event is committed atomically for every actual lifecycle transition.
- Complete technical review of UUID backfill, existing Shipment reference mapping, migration ordering and rollback.
- Complete Platform/SRE and Privacy/Security review of retry/lease/retention/dead-letter/alert values, operational access controls, payload minimization and the same-database trusted read boundary.
- Complete focused cross-domain tests and required CI gates before enabling event publication. Publisher must not be enabled before the consumer is ready.
- If Orders and Logistics later split into separate services/databases, replace the same-database read-port implementation behind the same trusted port contract; do not expose the resolver.

Owner approval of these five design decisions originally established the design baseline. The Product/Platform Owner subsequently gave explicit implementation direction on 2026-12-02; LOG-751 records the first bounded Orders implementation slice. This does not authorize publisher activation or production rollout while the remaining operational, privacy, migration-mapping and CI gates remain open. LOG-733 remains independently BLOCKED.


## 14. LOG-751 — First Orders implementation slice (2026-12-02)

**Owner direction:** explicit instruction to begin and continue implementation using the incremental build-and-decide workflow. Previously approved LOG-748/LOG-750 decisions remain binding; no redesign or replacement of existing Shipment/Dispatch functionality is implied.

### Implemented and committed

- Added immutable, unique UUID `reference` to `VendorOrderFulfillmentAuthorization`.
- Added migration `orders/migrations/0007_authorization_reference_and_outbox.py`. Existing authorization rows receive deterministic UUIDv5 values derived from their immutable database PK under a fixed namespace; the migration fails if any reference remains null. New rows use UUIDv4.
- Added Orders-owned `VendorOrderFulfillmentOutboxEvent` with deterministic UUIDv5 event identity per authorization/lifecycle-version, unique event ID and transition constraints, immutable payload/hash, PENDING/LEASED/PUBLISHED/RETRY/QUARANTINED states, attempt/availability/lease/publication metadata and indexes.
- Activation events are written in the same transaction as authorization creation.
- Revocation events are written in the same transaction as explicit revocation and VendorOrder cancellation cascade.
- Event envelope contains references, generation/version, timestamp and snapshot schema/hash only; recipient PII, exact address/coordinates and raw snapshot are not copied.
- Authorization direct creation and direct lifecycle-status mutation are now rejected by model guards; approved service paths own creation/revocation and event emission.
- Existing Orders revoke/cancel guards after Store handover and shipped/completed remain unchanged.
- Existing Shipment source_authorization_ref values are intentionally not rewritten. They remain the legacy Orders integer-PK string used by current Logistics custody checks/resolver. The owner-approved compatibility implementation adds a separate immutable unique source_authorization_uuid_ref to Shipment. Migration 0007 maps each existing legacy reference to exactly one persisted Orders authorization UUID and fails closed on missing, malformed or duplicate mappings. The trusted Orders read port/Logistics adapter must resolve the canonical UUID and supply both the UUID and the original legacy PK string to the resolver. The Orders Custody/shipped guard continues using the unchanged legacy field until a separately reviewed transition plan exists.

### Source-level mutation-path audit

The inspected Orders source paths are:
1. `authorize_vendor_order_fulfillment` — activation and Outbox event in one atomic service transaction.
2. `revoke_vendor_order_fulfillment_authorization` — explicit revocation and Outbox event in one atomic service transaction.
3. `VendorOrder.change_status("cancelled")` — indirect authorization revocation now uses the same model transition method and emits the event inside the existing Order/VendorOrder transaction.

The inspected Orders views delegate to the two services; the authorization admin is read-only. Direct authorization creation/status mutation is guarded to prevent bypassing the event path. This is a focused source audit of the relevant current files, not a claim of a full repository-wide audit.

### Worker convention evidence and remaining boundary

The current Logistics monolith source inspection found no in-repository task runner/dispatcher convention: requirements contain no Celery/Huey/Django-Q dependency; installed apps expose no task framework; `FreshMarket/celery.py`, `FreshMarket/tasks.py` and `orders/tasks.py` are absent; `common/management/commands/__init__.py` is empty. This is repository-local evidence only; it does not prove that a mandatory Platform convention outside this repository does not exist. Therefore no publisher, worker or scheduler is implemented or enabled in LOG-751. Confirm the Platform-wide convention before choosing the approved DB-backed Django management-command fallback.

### Verification status

Focused tests were added for UUID immutability, PII-minimized activation payload/hash, activation rollback atomicity, direct-write rejection, idempotent activation and cancellation-cascade revocation. **These tests have not yet been executed in this session.** The connector returned no commit status checks or PR workflow runs for the final source commit; no CI success is claimed. Migration execution, `makemigrations --check`, focused Orders tests and the existing Logistics regression tests remain required before the slice is accepted.

### Next bounded implementation work

1. Obtain/record Platform-wide worker convention confirmation; do not guess operational retry/lease/retention thresholds.
2. Validate existing Shipment-to-authorization legacy reference coverage and migration/rollback strategy.
3. Implement Logistics durable Inbox and its unique event/logical-transition deduplication.
4. Implement Orders-owned trusted read port and Logistics internal adapter; keep resolver non-public.
5. Add focused cross-domain tests, then implement the selected publisher/consumer and revocation reconciliation. Publisher stays disabled until consumer, migrations, idempotency and recovery are verified.

No Logistics Shipment, Assignment, Custody, Dispatch or map code was replaced. LOG-733 remains independently BLOCKED.


## 15. LOG-752 — Shipment stable authorization UUID compatibility implementation (2026-12-02)

The Product/Platform Owner approved a separate-field compatibility strategy:

- Keep Shipment.source_authorization_ref exactly as the existing legacy Authorization integer-PK string. It is not rewritten.
- Add Shipment.source_authorization_uuid_ref as a unique immutable UUIDField and canonical cross-domain identity.
- Backfill it by exact lookup of the legacy PK against orders.VendorOrderFulfillmentAuthorization.reference. Migration must stop on malformed/non-canonical, missing or duplicate mappings. It depends on Orders 0007, which creates/backfills the stable Authorization UUID.
- The resolver receives both UUID and legacy PK reference, compares all matching identity paths (UUID, legacy reference, VendorOrder + generation, idempotency key), rejects if they point to multiple Shipments or disagree on immutable facts, and never creates a second Shipment for a replay.
- The legacy reference remains available to current Orders Custody/shipped guards. No Orders guard is changed in this slice.

The focused populated-data migration proof covers backfill, rollback preservation of the legacy field and deterministic reapplication. Resolver caller regressions supply the canonical UUID. Publisher remains disabled; the trusted read port, adapter, Inbox, consumer and recovery remain later work. Rollback that removes the UUID column is permitted only before any trusted adapter relies on it; it does not rewrite legacy history.


**LOG-752 verification:** GitHub Actions run 46829613836 passed on commit 8b7f7903f81d73f4a884cbbdbdf82e99badfaac1. The focused PostGIS job passed Django check, migration consistency, populated-data Authorization/Shipment UUID backfill, rollback preservation and deterministic reapplication, Orders authorization tests and the resolver-dependent Logistics regression modules (80 tests total). No Full Suite. The UUID-to-legacy compatibility implementation is CI VERIFIED for this bounded slice; no trusted adapter or publisher is active.


## 16. LOG-753 — Trusted Orders read port and Logistics internal adapter (2026-12-02)

The implementation keeps ownership boundaries explicit:

- Orders owns the persisted Authorization lookup. The read port accepts only stable UUID, reads the exact record under a transaction-scoped row lock, requires ACTIVE state, validates the canonical snapshot SHA-256 and the VendorOrder identity embedded in the snapshot, and returns an immutable DTO of the source facts.
- The port locks only the Authorization row, not joined Order/VendorOrder/Store rows. This avoids reversing the existing Orders lock order used by revocation (Order → VendorOrder → Store → Authorization).
- Logistics owns the adapter. The adapter accepts only Authorization UUID and obtains both the UUID and legacy PK string from the same locked Authorization record. It passes no caller-supplied source snapshot or legacy identifier into the resolver.
- The read and Shipment resolution occur in one database transaction. Unknown UUID, revoked Authorization, invalid snapshot hash/schema and inconsistent snapshot identity fail closed.
- This is internal service-layer code only. It is not a public endpoint and is not connected to Outbox Publisher/Worker.

CI evidence: focused cross-domain run 46830340068 passed 83 tests; separate Logistics app run 46830340132 passed 80 tests. The three adapter regressions prove successful exact mapping/idempotency and rejection of unknown, revoked and hash-tampered authorizations. Publisher remains disabled pending durable Inbox, Consumer and Recovery.


## 17. LOG-754 — Durable Orders fulfillment Inbox receipt (2026-12-02)

The Logistics integration package now persists the PII-minimized Orders event envelope in OrdersFulfillmentInboxEvent. The receipt is identified by immutable event_id and the logical transition key (authorization_ref, generation, lifecycle_version). The unique constraints prevent both duplicate event identity and duplicate lifecycle transition.

The internal receive service accepts only the exact current event payload shape and validates canonical payload SHA-256, canonical UUIDs, event schema version 1.0, activation/revocation event-to-lifecycle-version mapping, timezone-aware occurred_at, and source snapshot schema/hash. It does not accept or persist recipient PII or raw fulfillment snapshots. Same event ID/content returns the existing receipt; changed content or a second event ID for the same logical transition is rejected.

Inbox payload/identity are immutable; deletion and QuerySet/bulk updates are blocked. Processing states, leases, retry/quarantine/reconciliation outcomes and result fields are modeled for subsequent Consumer/Recovery work but are not yet exercised by a worker. Semantically invalid but safely identifiable envelopes are stored as QUARANTINED with stable error codes. Extra/unapproved fields (including PII) are removed from the stored payload and payload_redacted records sanitization; the original canonical payload hash is retained. Payload-hash mismatch or missing/invalid core deduplication identity is rejected before persistence. Alerting, controlled replay and worker processing are not active. No Publisher, transport worker or consumer is active.

CI evidence: focused cross-domain run 46832023417 passed 89 tests; separate Logistics app run 46830340132 passed 80 tests. Django check and makemigrations consistency passed. Next work is Consumer/worker processing, stage-aware revocation reconciliation and Recovery/replay; Publisher remains disabled until those gates are closed.


## 18. LOG-755 — Inbox Consumer and stage-aware revocation reconciliation (2026-12-02)

The Logistics Inbox now has a synchronous, transaction-scoped domain consumer. It validates the exact Orders Authorization lifecycle through the Orders-owned read port. Activation resolves Shipment only while the exact Authorization remains ACTIVE; stale activation after revocation cannot create a Shipment. Revocation before Shipment creation is recorded, and later activation remains stale.

A fail-closed guard blocks lifecycle version 2 or later for the exact Authorization UUID/generation, including quarantined envelopes. Mission creation, offer issuance/acceptance, Courier arrival and Courier receipt consult the guard. Idempotent replay of existing records remains read-only.

For pre-dispatch PREPARED/OFFERED Missions with no Assignment, PickupAttempt or Custody, the consumer withdraws still-issued offers and cancels the sealed Mission. Other unaffected Shipments in a multi-shipment Mission remain eligible for a new Mission/replan. Accepted Assignment without Custody and PickupAttempt without Custody require reconciliation; no automatic closure or physical release occurs. Confirmed Custody is preserved. Terminal Mission history is retained. A concurrent Mission creation race fails closed to reconciliation.

The normal Orders revocation service continues to reject revocation after StorePackageHandover for the exact Authorization generation. Late/out-of-band revocation with existing Custody is covered defensively without weakening that production service rule.

CI evidence: focused Orders/Logistics run 46835066732 passed 97 tests; Django check and makemigrations consistency passed. Separate Logistics app run 46830340132 passed 80 tests. No Full Suite. The consumer is not a background worker; retry scheduler, Recovery/replay and Publisher remain inactive. Publisher remains disabled until Consumer and Recovery are verified together.
