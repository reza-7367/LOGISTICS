# LOG-748 — Orders–Logistics Integration Decision Packet

Date: 2026-12-02  
Status: **HISTORICAL OWNER-APPROVED DECISION PACKET — bounded implementation authorization was subsequently granted by LOG-751; current implementation authority is LOG-754**

## Purpose

Resolve the minimum architecture decisions needed for a trustworthy Orders fulfillment authorization → Logistics Shipment integration. This packet follows LOG-746 and LOG-747. Recommendations are not approved contracts.

## Confirmed baseline

- Orders owns the persisted VendorOrder fulfillment authorization, its ACTIVE/REVOKED lifecycle, generation, idempotency key, immutable source snapshot and source hash.
- Logistics owns Shipment/Mission/Assignment/Custody operational facts and its internal Shipment resolver.
- The current Logistics resolver is a trusted-caller boundary. It validates supplied values but does not independently load the persisted Orders authorization.
- The current v1 payload and canonical hash construction are compatible at payload level, but no concrete end-to-end adapter/call path was found in tracked Logistics source.
- A Logistics Shipment, a dispatch offer, an accepted Assignment, physical Custody and delivery are distinct facts.
- Revocation in Orders is not presently proven to propagate into Logistics or safely reconcile work already offered, assigned or picked up.

## Recommended target pattern

**Orders transactional Outbox → Logistics idempotent Inbox → internal Shipment resolver.**

Orders remains authoritative for authorization facts. The Outbox event is committed atomically with the Orders authorization lifecycle change. Logistics consumes the event, verifies the event envelope and source facts, and calls its internal resolver. Logistics does not accept trust-bearing authorization facts from a client.

This is a recommendation, not an approved decision. If the platform already has a mandated event transport/outbox standard, that platform standard takes precedence.

## Decision D-748-01 — Integration ownership and invocation direction

**Question:** Which domain owns producing and consuming the integration?

- A. Orders owns authorization lifecycle and publishes versioned integration events; Logistics owns inbox consumption and Shipment creation.
- B. Logistics synchronously calls Orders to fetch/verify each authorization.
- C. A separately owned integration/orchestration service mediates both domains.

**Recommended: A.** It preserves source ownership and avoids a synchronous cross-domain availability dependency. Platform must confirm the existing messaging standard supports this pattern.

If A is accepted: Orders owns event creation and outbox reliability; Logistics owns consumer, inbox deduplication, validation and Shipment resolution; Platform owns shared transport conventions/operations, not business truth.

Required approvers: Orders owner, Logistics owner, Platform/Architecture owner.

## Decision D-748-02 — Delivery transport and event envelope

**Question:** How should lifecycle changes travel?

- A. Transactional Outbox in Orders + at-least-once delivery + durable Inbox in Logistics.
- B. Synchronous internal API call with bounded retries and durable idempotency.
- C. Existing platform event bus pattern, if already mandated and equivalent in transactional publication and consumer deduplication.

**Recommended: A, unless Platform identifies an established equivalent under C.** Do not claim exactly-once delivery; implement at-least-once delivery with idempotent effects.

Minimum envelope proposal: immutable event ID; event type and schema version; authorization stable reference; VendorOrder reference; generation; occurred-at timestamp; source snapshot hash; event-specific lifecycle facts; correlation/causation identifiers.

The event must not duplicate recipient PII, exact destination address or unnecessary private delivery details. Shipment creation obtains the approved immutable source snapshot through the trusted contract, not client input.

Required approvers: Orders, Logistics, Platform, Privacy/Security.

## Decision D-748-03 — Create/revoke lifecycle and ordering

Recommended rules:

1. AuthorizationActivated may create exactly one Shipment for the exact authorization generation, subject to validation and idempotency.
2. Duplicate delivery of the same event has no duplicate effect.
3. A different event ID for the same authorization/generation must still resolve to the same idempotent outcome or a deterministic conflict; it must not create a second Shipment.
4. A stale generation must never supersede a newer generation.
5. AuthorizationRevoked is a reconciliation fact, not a blind delete or automatic Custody release.
6. Out-of-order events must be detected using authorization identity + generation + event sequence/version or another approved monotonic ordering key. Arrival timestamp alone is insufficient.
7. If activation and revocation race, Logistics must converge to a deterministic state and preserve audit evidence.

**Recommended: accept these invariants.** The exact sequence/version mechanism must be approved with the event schema.

Required approvers: Orders, Logistics, Platform.

## Decision D-748-04 — Revocation behavior by operational stage

Recommended behavior:

| Logistics stage at revocation | Recommended behavior |
|---|---|
| No Shipment exists | Record revocation; reject later stale activation for the revoked generation. |
| Shipment exists; no offer/Assignment/PickupAttempt/Custody | Mark operationally blocked/cancelled through a controlled service; retain audit history. |
| Offer issued, not accepted | Withdraw/expire outstanding offers; prevent new offers; reconcile accepted-race outcomes. |
| Assignment accepted, no pickup attempt/custody | Stop dispatch progression; close/reassign only through the safe pre-pickup closure contract. |
| Arrival/PickupAttempt exists but no confirmed receipt/Custody | Do not assume package is free. Enter reconciliation-required state; require store/courier evidence and controlled resolution. |
| Confirmed courier Custody exists | Never erase Assignment/Custody or silently release the courier. Keep current holder until valid handoff, delivery, return or governed physical recovery. |
| Delivered/returned/closed | Preserve immutable operational history; record late revocation and route to audit/business reconciliation. |

**Recommended: accept the stage-specific policy.** It preserves LOG-728 closure and custody safety. It does not decide financial liability, customer compensation, legal cancellation rights or who may authorize physical recovery.

Required approvers: Orders, Logistics, Stores (handover evidence), Privacy/Security, Product/Operations; Finance/Legal where commercial consequences apply.

## Decision D-748-05 — Race handling and transaction boundary

Recommended:

- Orders commits authorization state and corresponding Outbox event in one local database transaction.
- Logistics commits Inbox dedupe record and resulting Shipment/reconciliation state in one local transaction.
- No distributed database transaction / two-phase commit across domains.
- Retries are safe; poison or semantically invalid events are quarantined with alerting and replay controls.
- Revoke/create race is resolved through ordered lifecycle versioning plus idempotent consumer logic. If ordering cannot be proven, fail closed into reconciliation rather than creating dispatchable work.
- Inbox records retain event ID, payload hash, processing outcome and correlation metadata, subject to retention/privacy policy.

**Recommended: accept.** Exact database constraints, retry schedule, retention and dead-letter operations belong in physical design after Platform approval.

Required approvers: Orders, Logistics, Platform, Security/Operations.

## Decision D-748-06 — Stable identity and contract versioning

Recommended:

- Stable authorization reference is the primary external source identity; generation is mandatory and positive.
- (authorization_ref, generation) identifies one immutable authorization generation.
- Source snapshot schema version is explicit and immutable; v1 remains immutable.
- Event schema version is separate from source snapshot schema version.
- Canonical JSON/hash algorithm is frozen as a cross-domain contract only after producer and consumer tests share golden vectors.
- No implicit coercion of IDs, generations, booleans or structured values.
- Unknown major versions fail closed; additive minor evolution follows an explicit compatibility policy.

Required approvers: Orders, Logistics, Platform.

## Decision D-748-07 — Adapter boundary and trust

Recommended:

- Orders Outbox publisher serializes only facts from the exact persisted authorization record.
- Logistics Inbox validates envelope identity, event version, ordering and payload integrity before calling an internal application service.
- The resolver remains non-public and callable only from the trusted application boundary.
- Do not expose the resolver or event ingestion as a client-facing endpoint.
- No caller-supplied ACTIVE status, hash or IDs may substitute for reading the persisted source record inside Orders before event publication.
- Logistics validates received source facts again; producer validation does not replace consumer validation.

Required approvers: Orders, Logistics, Security.

## Decision D-748-08 — Operational observability and manual recovery

Recommended:

- Correlated audit trail from authorization ref/generation/event ID to Shipment, Mission, Assignment and per-Shipment Custody.
- Visible statuses for pending, processed, duplicate, stale, rejected, quarantined and reconciliation-required events.
- Restricted replay/reconciliation action with role-based authorization and immutable operator audit.
- No manual edit that fabricates PickupReceipt, StoreHandover, Custody or delivery facts.
- Recovery preserves the one-holder Custody invariant and existing assignment closure rules.

Required approvers: Logistics Operations, Platform/SRE, Security/Audit.

## Explicit non-goals and gates

This packet does not approve destination preview v2, map markers, route/ETA, exact address/recipient PII/access-instruction disclosure, changes to Stores/Geo/Accounts/Privacy contracts, financial settlement/earnings/commissions/compensation, schema migrations, API endpoints, event schemas, outbox/inbox tables or adapter code.

LOG-733 remains blocked by upstream owner/Privacy decisions and physical source contract. LOG-747 payload-level compatibility is not end-to-end integration approval.

## Owner response format

For each D-748-01 through D-748-08, each required owner responds with ACCEPT, ACCEPT WITH AMENDMENT (state exact amendment), REJECT (state alternative), or DEFER (state missing evidence/owner and target decision point). Silence, technical feasibility, or approval by a different domain owner does not count.

## Proposed implementation sequence after approval

1. Freeze event/source contract and golden hash vectors.
2. Physical design review for Orders Outbox and Logistics Inbox, indexes, uniqueness, retention and failure/replay operations.
3. Implement Orders publisher and Logistics consumer in separate domain-owned slices.
4. Focused tests: atomic outbox publication, duplicate delivery, stale/out-of-order generations, create/revoke races, each operational-stage revocation case, custody invariants, quarantine/replay, no PII leakage.
5. Run focused domain CI; expand to full suite only when cross-domain integration or shared release gate requires it.
6. Keep map preview and exact-destination access as a separate gated workstream.

## Exit status

LOG-748 is a proposal packet only. No owner decision is implied, no code/schema/migration/API/event has been implemented, and no tests/CI were run.

## Owner decision addendum — ACCEPTED (2026-12-02)

**Decision authority:** The Product/Platform Owner explicitly accepted all eight recommended decisions D-748-01 through D-748-08. This acceptance is the owner's decision across the Orders, Logistics and platform-domain boundaries under the ownership authority confirmed by the Product Owner. It replaces the prior proposal-only status for these eight decisions.

### Accepted decisions

- **D-748-01 — Ownership/direction: ACCEPT.** Orders owns the persisted fulfillment-authorization lifecycle and publication; Logistics owns consumption and Shipment creation. Platform owns shared integration conventions, not either domain's business facts.
- **D-748-02 — Transport/envelope: ACCEPT WITH PLATFORM-STANDARD CONSTRAINT.** Use transactional Orders Outbox, at-least-once delivery and durable idempotent Logistics Inbox. Before physical design is frozen, verify whether Platform mandates an existing equivalent event transport/outbox standard; use that standard if it provides equivalent atomic publication, durable delivery and consumer deduplication. No exactly-once claim.
- **D-748-03 — Ordering/idempotency: ACCEPT.** One Shipment outcome per exact authorization reference and generation; duplicates are harmless; stale generations cannot supersede newer ones; monotonic lifecycle ordering is required; ambiguous activation/revocation ordering fails closed to reconciliation.
- **D-748-04 — Stage-specific revocation: ACCEPT.** Apply the packet's stage matrix. Before dispatch, stop/close only through controlled lifecycle services; issued offers are withdrawn; accepted assignments are safely closed only under existing closure rules; ambiguous arrival/pickup requires reconciliation; confirmed Courier Custody is never silently erased or released and persists until evidenced handoff, delivery, return or governed physical recovery. Commercial/legal consequences remain outside this integration decision.
- **D-748-05 — Transaction/races: ACCEPT.** Each domain commits its own state and durable message/inbox outcome in a local transaction; no cross-domain distributed transaction or two-phase commit. Revoke/create races are resolved by ordered lifecycle versions and idempotent processing; uncertainty is quarantined/reconciled, not dispatched.
- **D-748-06 — Identity/versioning: ACCEPT.** Stable authorization reference plus positive generation identifies one immutable authorization generation. Source snapshot and event schema versions are independent; v1 remains immutable; strict types and canonical hash golden vectors are required; unknown major versions fail closed.
- **D-748-07 — Trust boundary: ACCEPT.** Orders publisher derives facts only from the exact persisted authorization. Logistics Inbox validates the envelope and facts before invoking the internal resolver. Resolver/event ingestion are not client-facing; caller-supplied ACTIVE/status/hash/IDs cannot establish authorization.
- **D-748-08 — Observability/recovery: ACCEPT.** Maintain correlated event-to-Shipment/Mission/Assignment/Custody audit; explicit processing, duplicate, stale, rejected, quarantined and reconciliation states; restrict replay/recovery by operational authorization; never fabricate physical evidence or violate one-holder Custody.

### Scope and implementation gates

This owner decision authorizes proceeding to detailed Physical Design for the Orders–Logistics integration. It does not itself approve a concrete event schema, database migration, endpoint, API, adapter code, provider, retention value or production rollout. Those must be specified and reviewed in Physical Design, respecting existing Platform standards and security/privacy controls. The relevant technical/domain implementation reviews remain required before code changes.

LOG-733 destination preview/map remains independently BLOCKED; this decision does not approve destination disclosure, Geo/Orders/Stores source contracts, map endpoints or private-data access. Existing Assignment/Custody and closure invariants remain in force.
