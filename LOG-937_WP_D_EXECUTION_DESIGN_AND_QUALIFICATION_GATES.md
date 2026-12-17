# LOG-937 — WP-D Execution Design and Qualification Gates

- Project: PinMarket
- Active area: Logistics
- Repository: `reza-7367/LOGISTICS`
- Audited branch: `main`
- Base commit: `c05443201cbb4870e9850b8a0bb494cc6e6e857c` (merge of PR #83)
- Design branch: `chatgpt/log-937-wp-d-execution-design`
- Date: 2026-12-17
- Status: **DESIGN DRAFT — not owner-approved; no implementation authorization**
- Evidence class: current-main source inspection and reconciliation of owner-approved decisions. No runtime, SQL/catalog or concurrency proof is claimed.

## 1. Purpose and scope

Translate D-14..D-17 and the approved WP-A/WP-B/WP-C design decisions into a bounded executable design for WP-D Mission Planning orchestration.

This document does not implement WP-D, WP-C, the Stores Readiness Port, or WP-E HTTP routes. It does not change domain ownership, global Django settings, existing Mission lifecycle, Orders Outbox/Inbox, Offer/Assignment/Pickup/Custody behaviour, or any unrelated PinMarket module.

The design must preserve these boundaries:

- WP-D owns the operator Mission Planning orchestration and its outermost transaction.
- WP-C owns the Planning Record/Evidence models, constraints and migration 0016.
- Stores owns readiness and Store lifecycle facts.
- Orders owns VendorOrder and fulfillment-authorization lifecycle facts.
- Accounts owns the authenticated User identity and active state.
- Logistics owns Shipment, Mission, Mission Manifest, admission decision and its audit evidence.
- The Orders Outbox/Inbox worker remains a fulfillment-event dispatcher/consumer; it is not a Mission-planning caller.

## 2. Current-main source baseline

The source audit is against main at `c05443201cbb4870e9850b8a0bb494cc6e6e857c`.

| Source | Blob SHA | Relevant fact |
|---|---|---|
| `logistics/missions/services.py` | `fe570b0401fee34f484e09607a5f5d9273a13e23` | Existing atomic Mission helper; global key lookup; unordered Shipment lock query; nested atomic C1 creation. |
| `logistics/missions/models.py` | `f75bc8099e4f5c1194626202c5b4045c55170f82` | Mission has global unique `idempotency_key`; no actor attribution. |
| `logistics/shipments/models.py` | `150ddd5d23f35673b5ae9da24c68cb8224458fd2` | Immutable Shipment identity; stable authorization UUID and separate legacy authorization-PK string. |
| `logistics/operations/models.py` | `b815145ed46fd9f1aa85f14f2963621e07977e0f` | OneToOne Operations Membership to Accounts User. |
| `logistics/operations/services.py` | `516fc2de9e62788f00041b22ffc48d5dd6f749f2` | `has_permission` performs an unlocked Membership read. |
| `logistics/dispatch_views.py` | `181026c8f39253de49278e11265b1fa1381f577d` | Existing Offer HTTP boundary; no Mission planning caller. |
| `logistics/urls.py` | `bdefefc6831ed22ba44fbc0a46472422633d0e83` | Only Offer creation/listing and Offer acceptance routes. |
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` | Custom Accounts User; `is_active` is the account active-state field. |
| `orders/fulfillment_read_port.py` | `a3b3208c503ac1deca6dd6bc6f0566e51fc16be2` | Existing Orders port locks the Authorization row and returns a bounded authorization snapshot; it does not expose current VendorOrder status. |
| `stores/models.py` | `2d35ddf17ba00c2e152541f61de81f3899915ba0` | Store has separate `is_active` and `lifecycle_status` fields. |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` | VendorOrder status values: pending, processing, shipped, completed, cancelled. |
| `logistics/integrations/revocation.py` | `d4b54589bff4c482d809b10d6afad3101a87af5e` | Durable Inbox revocation guard is a non-locking existence read. |
| `logistics/pickup/lineage.py` | `73270900354f3973692eeadc4072eb28ddb31326` | Existing Custody assignment-lineage helper. |
| `logistics/shipments/services.py` | `588dc54e40d136aac2e49e114c4b5a9a562946b2` | Current Shipment snapshot canonical serializer remains private; D-13 shared module is absent. |

Other verified facts:
- The current Logistics migration tree ends at 0015; Planning Record/Evidence and migration 0016 do not exist.
- `stores/readiness_read_port.py` is not implemented. LOG-929 defines its contract only.
- Tracked Django settings do not enable `ATOMIC_REQUESTS` and the listed middleware has no transaction middleware. This does not exclude external wrappers or caller-created transactions.
- The project uses Django 6.1.3, psycopg 3.3.8 and the PostGIS backend, as recorded by LOG-931. The proposed transaction mechanism below must be qualified against that exact stack.
- No production Mission-planning caller or endpoint exists.

## 3. Proposed WP-D component boundary

Candidate service module: `logistics/missions/planning.py` (name subject to final review).

Candidate service entry point:

```python
plan_store_mission(
    *,
    actor_id,
    client_idempotency_key,
    shipment_references,
) -> PlanningResult
```

Design constraints:
- Accept a stable actor primary key, not a trusted request User object. The Accounts row is reloaded and locked in A0-U.
- Accept ordered Shipment UUID references; the order defines Manifest positions and is never sorted for business semantics.
- The service owns validation needed for correctness even if WP-E validates the HTTP payload.
- No network, external provider, email, notification, or other external I/O occurs while A0/B locks are held.
- The service returns a structured value only after the outer transaction commits. The HTTP adapter in WP-E maps that value to HTTP; WP-D does not construct an HTTP response.
- The Outbox/Inbox command is not modified and does not call this service.

Candidate internal result types (not final names):
- `PlanningCreated`: Mission, Manifest revision and committed Planning Record identity.
- `PlanningReplayed`: existing Mission and its existing committed Planning Record.
- `PlanningRejectedAmbiguous`: committed rejection record identity and stable reason code.
- Ordinary business conflicts and infrastructure failures remain typed exceptions/results and do not create an O-10 audit record.

## 4. Request validation before opening the transaction

The service validates:
1. Actor identifier is present and well-formed for the configured Accounts primary-key type.
2. Client idempotency key is a string, stripped, length 1..128.
3. Shipment references are a non-empty sequence of UUIDs, unique after canonical UUID parsing.
4. Batch size is at most 20 (O-04). The service enforces this independently of HTTP validation.
5. The original request order is preserved for manifest positions and the versioned request fingerprint.
6. No Store, Courier, route, price, recipient, address, readiness status or other server-owned fact is accepted from the client.

Malformed input, duplicate references and over-limit batches are ordinary request errors, not ambiguous-data audits. Unknown HTTP fields are rejected by WP-E under O-07.

## 5. Outermost transaction and D-12 mechanism

### 5.1 Candidate implementation pattern

The design candidate for the service boundary is:

1. Select the single database alias used by Accounts, Logistics, Orders and Stores for this operation. Verify this against the configured routers before implementation.
2. Before opening the transaction, fail closed if the connection is already inside an atomic block or autocommit is already disabled.
3. Enter `transaction.atomic(durable=True)` so the operation is required to be outermost under Django's durable-atomic semantics.
4. Immediately execute PostgreSQL `SET TRANSACTION ISOLATION LEVEL READ COMMITTED` through a cursor, before any ORM query or other SQL statement in the new transaction.
5. Only after that statement succeeds may the service execute A0-U or any other query.
6. Exit the durable atomic block. Only after successful exit/commit may the service return its structured result to WP-E.

This is a **candidate mechanism**, not yet a qualified implementation fact. Before coding, verify the exact Django 6.1.3 durable-atomic behaviour, PostgreSQL backend behaviour, transaction state checks, and connection lifecycle. Do not silently fall back to a nested savepoint, global `DATABASES` isolation setting, `ATOMIC_REQUESTS`, or a middleware-managed transaction.

The guard must also reject a non-PostgreSQL connection. The operation must not attempt to provide D-12 on an unsupported backend.

### 5.2 Request and authentication boundary

- WP-E may establish that the request is authenticated and obtain the principal identifier, but it must not call the unlocked `has_permission` helper as the authoritative WP-D check.
- Accessing `request.user` to obtain its principal ID may load the user before the WP-D transaction; that lookup is outside the operation transaction. WP-D still reloads and locks the authoritative Accounts row in A0-U.
- The view must not be wrapped in an enclosing `atomic` block. The current tracked settings are compatible with this, but the service-level durable guard remains mandatory.
- Tests of the outermost boundary must use a non-wrapping transaction test class (for example `TransactionTestCase`), not rely on ordinary Django `TestCase` semantics that wrap the test in a transaction. The exact test approach is a future authorized test-design item.

### 5.3 Commit and failure semantics

- A failure to establish the required transaction/isolation before A0 is a fail-closed infrastructure/boundary failure; no Mission or audit record is written.
- Any unexpected exception, unclassified `IntegrityError`, ReadinessSourceUnavailable, audit insertion failure or outer commit failure aborts the complete operation.
- The service must not return `PlanningRejectedAmbiguous` until the rejection record and Evidence rows have committed.
- If commit fails, no response may claim a durable audit record exists.

## 6. Canonical lock and query phases

The owner-approved D-15 order remains authoritative:

`A0-U → A0-M → preliminary replay-key lookup → B → exact replay verification / savepoint { admission + C1 creation } → rejection/success finalization → outer commit`

### 6.1 A0-U — Accounts User

- Reload the actor row through the configured `AUTH_USER_MODEL` manager using `select_for_update()`.
- Confirm the row exists and `is_active is True` while the lock is held.
- The User row lock must be acquired before Membership, Shipment or Planning Record/Evidence FK writes.
- Do not infer the actor's current active state from the request-loaded User object.
- No new Accounts fields, role or Accounts behavior is required.

### 6.2 A0-M — Logistics Operations Membership

- Lock the actor's single OneToOne `LogisticsOperationsMembership` row with `select_for_update()`, after A0-U.
- Missing Membership, inactive Membership or a role without `DISPATCH_MANAGE` denies the operation.
- Reuse the existing `ROLE_PERMISSIONS` map; the permitted roles remain Logistics Admin, Dispatch Operator and Dispatch Supervisor. Auditor remains read-only.
- Capture `actor_role` from the locked Membership for the immutable Planning Record.
- Do not call `has_permission` as a substitute: its current Membership read is unlocked.
- Membership administration and recovery lock paths must be included in the later lock-graph review; this design does not claim that A0 alone proves global deadlock freedom.

### 6.3 D-18 — actor-scoped client key and two-phase exact replay

D-18 is owner-approved. It resolves the O-08/D-15 conflict as follows:

- The operator-supplied client key is stored on `MissionPlanningRecord.client_idempotency_key`, scoped to the locked Operations actor.
- The conditional unique constraint on `(actor, client_idempotency_key) WHERE outcome='CREATED'` is the reservation rule. Rejected records may retain the supplied key for audit/diagnostics but do not reserve it.
- The legacy globally unique `Mission.idempotency_key`, the public `create_mission_with_manifest` signature and all existing direct-call replay behavior remain unchanged.
- For each newly created operator Mission, WP-D generates a private server-side internal Mission key (for example `op-plan-<uuid4 hex>`) and passes only that value to the internal C1 creation primitive. The client key is never passed as the Mission global key or exposed to clients.
- A legacy Mission without a Planning Record is never attributed to an operator and is never returned by the actor-scoped operator lookup.

The D-15 replay sequence is explicitly two-phase:

1. After A0-U/A0-M, look up a candidate `CREATED` Planning Record by the locked actor and client key. This is only a candidate lookup; **do not return a replay yet**.
2. Resolve and lock the complete request Shipment set B in ascending PK order, preserving original request order separately.
3. After B, compare the request's versioned, order-sensitive fingerprint and the exact ordered manifest snapshot/digest against the candidate's sealed Mission revision.
4. If exact, return the existing Mission and Planning Record after the outer transaction commits. Do not execute new-creation admission checks, create another Mission, or write a second audit record.
5. If the actor/key exists but the request fingerprint, set/order or exact snapshot differs, return an ordinary idempotency conflict; do not create an ambiguity audit. The stable HTTP error code belongs to WP-E's error contract and is not introduced by D-18.
6. If no candidate exists, proceed to the D-15 savepoint and new-creation admission path.

Consequences:
- Same actor + same key + same exact ordered request returns the existing Mission/Planning Record.
- Same actor + same key + changed request conflicts.
- Different actors may independently use the same client key.
- Rejected records do not reserve the key; a later corrected request may use it.
- A0-U/A0-M serialize concurrent requests by the same actor; the conditional unique index is a database backstop. This is a reasoned expectation, not runtime proof.
- A unique-index race must be handled in a narrowly scoped child savepoint with exact constraint-name classification. It must not be conflated with ambiguity or a generic IntegrityError.
- If the internal generated Mission key unexpectedly collides with a legacy global key, fail closed. Never accept a `created=False` result from the legacy helper as proof of an operator replay.

This resolves the source-document inconsistency: LOG-930 §5.1's old global preliminary lookup is superseded; LOG-930 §7's actor-scoped target is now approved; LOG-934's replay sequence is clarified to require B and exact verification before returning a replay. Existing direct-call semantics remain untouched.

### 6.4 B — complete Shipment set

There is a material source-document inconsistency that must be resolved before implementation:

- D-15 requires a preliminary replay-key lookup after A0-U/A0-M and exact manifest verification after B.
- LOG-930 §5.1 describes lookup of the existing **global** `Mission.idempotency_key`.
- LOG-930 §7 describes the O-08 target: an **actor-scoped** client key stored on `MissionPlanningRecord`, with a generated internal key passed to Mission.
- LOG-934 §2.2 says actor-scoped replay, but does not reconcile it with LOG-930 §5.1 or D-15's two-stage exact verification.
- Existing `Mission.idempotency_key` is globally unique and has no actor field. Existing direct service callers and tests rely on its current global semantics.

**Recommended direction for owner decision:** the new operator endpoint should use the O-08 actor-scoped client key in `MissionPlanningRecord`, while the legacy public `create_mission_with_manifest` direct-call contract and its global Mission key remain unchanged. The new operator path would generate a private internal Mission key and never expose it. The preliminary lookup would find a prior `CREATED` Planning Record for the same actor/client key; B would then be locked and the exact ordered manifest verified before returning the existing Mission. Rejected records would not reserve the client key. A legacy Mission without a Planning Record would never be attributed to an operator.

This recommendation is **not approved by this document**. It requires an explicit decision reconciling D-15, O-08, LOG-930 §5.1/§7 and LOG-934 §2.2. Until then, no implementation may guess whether the preliminary lookup is global Mission key or actor-scoped Planning Record key.

If the actor-scoped direction is approved, same-actor requests serialize at A0-U/A0-M; the partial unique index on `(actor, client_idempotency_key) WHERE outcome='CREATED'` remains a database backstop. The versioned request fingerprint is order-sensitive and includes the ordered Shipment references. Same actor/key + same fingerprint is an exact replay; same actor/key + different fingerprint is `IDEMPOTENCY_KEY_REUSED`. The unique-index race handling still needs a dedicated savepoint design and runtime qualification.

### 6.4 B — complete Shipment set

1. Resolve the requested references to a stable mapping of reference → Shipment PK using a non-locking read.
2. If any reference is unknown, reject as ordinary invalid input; do not create a Planning Record/Evidence row for unresolved references.
3. Lock exactly the resolved PK set using `select_for_update().filter(pk__in=...).order_by("pk")`.
4. Verify the locked result set exactly equals the resolved PK set and the request count. Missing, duplicate or extra rows fail closed.
5. Retain the original request order separately; it determines Manifest/Evidence `position`, not lock order.
6. All A0-U, A0-M and B locks are acquired before entering the D-15 savepoint and remain held through savepoint rollback, rejection audit insertion and outer commit.

Do not rely on `Shipment.objects.select_for_update().filter(reference__in=refs)` without explicit ordering. That is the current Mission helper's source-confirmed behaviour and is not acceptable as the canonical B acquisition.

### 6.5 Exact replay verification

After B is locked:
- Rebuild the exact ordered Mission manifest snapshot using the existing Mission manifest schema and the same fields/semantics used by the current helper.
- Compare both snapshot and SHA-256 digest with revision 1 of the prior Mission.
- A valid exact replay returns the existing Mission and existing Planning Record without running new-creation admission checks or writing a second audit record.
- A key hit with a changed set/order/snapshot is an ordinary idempotency conflict, not O-10 ambiguous data.
- The manifest's existing `source_authorization_ref` is a legacy Orders integer-PK string. Do not silently replace it with `source_authorization_uuid_ref`; those are distinct identity namespaces. The new Planning Evidence uses the stable authorization UUID under O-05.
- No readiness, revocation or active-Mission recheck is added to a valid replay unless a separate owner decision changes the existing replay semantics.

## 7. Admission savepoint and C1 creation

The D-15 savepoint contains the new-creation admission checks and Mission/Manifest C1 creation. It is nested inside the WP-D outermost transaction, after A0 and B.

### 7.1 Admission gates

The target admission order is:

1. **G-1 — single Store:** every Shipment has the same canonical `source_store_ref`. Multi-Store Missions remain out of V1.
2. **SI-2 — Shipment snapshot hash:** recompute SHA-256 over the canonical bytes of each Shipment `source_snapshot`; compare with `source_snapshot_sha256`.
3. **SI-3 — Shipment snapshot identity:** verify exactly the four approved equalities: `order.id == source_order_ref`; `vendor_order.id == source_vendor_order_ref`; `vendor_order.store_id == source_store_ref`; `store.id == source_store_ref`. Do not compare the stable Authorization UUID with the legacy integer-PK string.
4. **Canonical port inputs:** verify `source_vendor_order_ref` and `source_store_ref` satisfy the Stores Read Port's canonical positive-decimal input contract. A non-canonical persisted Shipment ref is source-data ambiguity (`SHIPMENT_SOURCE_REF_NONCANONICAL`); do not call the port for the batch.
5. **G-2 — revocation:** use the existing durable Inbox guard `assert_shipment_not_revoked`. It is non-locking; a revocation arriving after the read remains a known race handled by the existing Orders consumer/reconciliation path.
6. **G-3 — first-leg Custody:** reject any Shipment already in `ShipmentCustody` for this operator-created V1 path. Do not alter the generic next-leg/custody-lineage behavior of the existing helper or handoff services.
7. **G-4 — readiness:** call the Stores-owned `get_latest_store_readiness` contract with stable Authorization UUID and the Shipment's exact VendorOrder/Store/generation claims. Only `READY` admits. `UNKNOWN_AUTHORIZATION` and `IDENTITY_MISMATCH` are audited ambiguity; `ReadinessSourceInconsistent` is audited with exact per-Authorization codes; `NOT_READY`, `NOT_RECORDED` and `AUTHORIZATION_NOT_ACTIVE` are ordinary non-audited conflicts; `ReadinessSourceUnavailable` aborts the outer transaction.
8. **G-5 — active Mission membership:** preserve the existing active-state rule for `PREPARED`, `OFFERED` and `ASSIGNED`. The existing helper's Custody lineage exception is not available through this first-leg-only endpoint because G-3 rejects existing Custody.

The order above is a proposed deterministic evaluation order for local checks and port evaluation; it must be reconciled with the exact LOG-931 service-level first-failure mapping before implementation. Where multiple ambiguous failures exist, the evidence mapping must remain deterministic and must not invent partial Readiness results.

### 7.2 Additional owning-domain facts — blocking contract gap

LOG-930 §1 records an additional WP-D requirement: validate current Store active status and VendorOrder operational status through their owning domains. This is not satisfied by the current readiness contract:

- Stores `Store` has two distinct fields: `is_active` (admin approval/publication) and `lifecycle_status` (`ACTIVE`, `SUSPENDED`, `RETIRED`). Their exact admission predicate must not be guessed or collapsed into one field.
- Orders `VendorOrder.status` has `pending`, `processing`, `shipped`, `completed`, `cancelled`. The exact allowed state for Mission planning must be decided by Orders ownership.
- The existing Orders fulfillment read port locks the Authorization row and returns authorization/source snapshot facts; it does not return the current VendorOrder status. Calling that locking port after B would introduce a new Authorization lock after Shipment locks and must not be assumed safe against Orders' established Order → VendorOrder → Store → Authorization sequence.
- Logistics must not directly query Stores/Orders ORM models to bypass these ownership boundaries.

**Blocking recommendation:** before WP-D implementation, define owner-maintained read contracts for the exact Store eligibility fact and VendorOrder operational state, including whether reads are non-locking, their point-in-time semantics under D-12, and their place in the global wait graph. Do not add a late Authorization `select_for_update` or direct cross-domain model reads as a shortcut.

### 7.3 Readiness Read Port dependency

LOG-929 is a contract design, not an implementation. WP-D cannot be implemented as approved until the Stores-owned port exists and its contract-level targeted tests/qualification are separately authorized and completed. The port remains read-only, non-locking, transaction-free, batch-bounded at 100 and returns input-ordered results. WP-D batch size is at most 20.

### 7.4 D-13 shared Shipment snapshot serializer dependency

D-13 requires one internal shared implementation at the proposed `logistics/shipments/snapshot_serialization.py`, used by both the existing Shipment creation path and WP-D SI-2. That module does not exist on current main. It must preserve the existing bytes and validation semantics exactly. This is a prerequisite implementation slice with its own focused characterization tests; it must not be replaced by a second WP-D-only serializer.

## 8. Existing Mission helper reconciliation

The current `create_mission_with_manifest` cannot be treated as a ready-made WP-D primitive:

- Its `@transaction.atomic` becomes a savepoint when called inside WP-D, and it performs its own global-key lookup before its own unordered Shipment lock query.
- It also opens a second nested `transaction.atomic()` around Mission, ManifestRevision and ManifestItem creation.
- It checks revocation and active-Mission conflicts itself, raising `ValidationError`, and has a broad `IntegrityError` handler that may return a same-global-key winner.
- Calling it inside D-15 after B would repeat key lookup after B, re-lock Shipments without explicit ordering, add extra savepoints and blur which exception represents ambiguous data.

**Recommended refactor boundary (not authorized):**
1. Extract a private, transaction-neutral C1 creation primitive that accepts the already-resolved, already-locked Shipment objects in request order and a server-generated Mission key.
2. The primitive performs no actor authorization, no idempotency lookup, no Shipment query/lock, no Readiness call and no `atomic` ownership. It creates Mission, ManifestRevision, ManifestItems and seals the revision.
3. Keep the existing public `create_mission_with_manifest` entry point and its legacy direct-call contract for existing tests/callers. It may delegate to shared low-level snapshot/creation helpers, but its global-key semantics must not silently change.
4. WP-D owns the one D-15 savepoint. If a separate savepoint is needed to classify a specific unique-index race, it must be a narrowly scoped child savepoint with an exact constraint-name check; never catch every `IntegrityError` and treat it as replay or ambiguous source data.
5. Before implementation, decide how a generated internal Mission key collision is treated. Recommended fail-closed behaviour: do not attribute or replay a legacy Mission returned by the existing helper as though it belonged to the current actor/client key.

This refactor is necessary to preserve direct-call compatibility while giving WP-D explicit control of the transaction and lock boundary.

## 9. Planning Record and Evidence finalization

The following uses the owner-approved WP-C physical design (D-1..D-13) and owner-approved D-18 actor-scoped replay decision:

- **CREATED:** persist one Planning Record linked OneToOne to the new Mission, actor FK, locked `actor_role` snapshot, verified Store ref, versioned request fingerprint, correlation UUID, client key, and no rejection reason. Persist one Evidence row per resolved Shipment with the exact source identity/hash and actual Readiness result.
- **REJECTED_AMBIGUOUS:** after the D-15 savepoint has rolled back, write the rejected Planning Record and Evidence from in-memory observations in the still-open outer transaction. No Mission is linked. Per D-8, rejected `store_ref` is always NULL. Rejected rows do not reserve the client key.
- Evidence `position` preserves request/manifest order. Insert Evidence rows in ascending Shipment PK order, independently of `position`.
- No customer, recipient, address, phone, product-line, payment, raw exception, SQL or stack-trace data is copied into these records.
- Evidence and Planning Record are Django-layer immutable under the approved first-slice design; no DB trigger is included in Migration 0016. D-4's separate hardening remains required before pilot/production.
- The rejection is durable only after outer commit. A commit failure means no durable rejection record may be claimed.

Only the dedicated `AmbiguousPlanningData` outcome raised by explicit, classified source checks is caught outside the D-15 savepoint. Do not convert `ValidationError`, `ReadinessSourceUnavailable`, `IntegrityError`, `DatabaseError`, unknown exceptions or commit failures into ambiguity.

## 10. HTTP boundary and WP-E separation

WP-D returns typed domain results/exceptions; WP-E owns the HTTP route, request parsing/unknown-field rejection, authentication response mapping and stable JSON codes.

The already-approved O-06 classes remain:
- 400: malformed/invalid request.
- 409: ordinary state conflict, idempotency reuse conflict, or committed O-10 ambiguity rejection.
- 503: readiness source unavailable, transaction-boundary failure, unclassified infrastructure/integrity error or commit failure.

The 409 ambiguity response is sent only after the outer transaction commits and may include the committed Planning Record reference and stable code. No response may claim audit persistence before commit. The candidate path remains `POST /logistics/dispatch/missions/`; it is not implemented here.

## 11. Lock graph and race conditions requiring qualification

The proposed WP-D operation introduces/uses these wait edges:

- A0-U → A0-M → B ascending PK → C1 Mission/Manifest → Planning Record/Evidence finalization.
- FK checks from Planning Record to actor/Mission and Evidence to Planning Record/Shipment.
- Mission global unique key and the WP-C partial unique actor/client key.
- Concurrent Orders revocation and the non-locking durable Inbox check.
- Store lifecycle and VendorOrder status reads (contracts not yet defined).
- Operations Membership administration and other existing User/Store/Orders lock paths.

The following must be qualified, not inferred:
1. A0-U/A0-M lock compatibility with membership administration and any Accounts active-state writer.
2. B ordering against every existing Shipment writer, including Orders consumer/revocation and Pickup/Assignment/Custody paths.
3. Whether Mission/Manifest FK and Planning Record/Evidence FKs are immediate or deferred in the actual generated migration 0016 DDL/catalog.
4. Unique-index wait behavior for both Mission global key and actor-scoped Planning Record key.
5. Rejection path Evidence FK checks after savepoint rollback while A0/B remain held.
6. Exact rollback behavior for ambiguity, ordinary conflicts, unique races, audit INSERT failures and deferred-constraint commit failures.
7. The race where revocation or Store readiness changes after the non-locking admission read. Existing Orders reconciliation and later Offer/Pickup gates remain required; READ COMMITTED does not freeze these facts through commit.
8. No deadlock-free claim is permitted until an explicit wait graph and authorized two-connection PostgreSQL runtime evidence support it.

## 12. Focused future qualification plan (not executed)

After separate authorization and after prerequisites exist, use only targeted tests; do not run the full suite by default.

| Gate | Focused evidence |
|---|---|
| Transaction boundary | Outermost durable transaction accepted; nested atomic/autocommit-disabled invocation rejected before any ORM query; PostgreSQL READ COMMITTED is first transaction statement. |
| A0 | Concurrent actor deactivation and Membership demotion/deactivation serialize with Mission planning; inactive/missing membership is denied under lock. |
| B | Exact requested set is locked in ascending PK order; input order remains Manifest position; unknown reference causes no audit. |
| Replay | Same actor/key/same ordered fingerprint returns one Mission/record; changed order/fingerprint conflicts; cross-actor same key follows the explicitly approved O-08 decision; legacy direct helper behaviour remains unchanged. |
| Admission | Each gate is tested independently; only READY admits; all non-READY outcomes follow approved mapping; no cross-domain ORM shortcut. |
| Ambiguity | SI-2, SI-3, noncanonical source ref, UNKNOWN_AUTHORIZATION, IDENTITY_MISMATCH and each ReadinessSourceInconsistent reason produce the exact approved rejected Record/Evidence after savepoint rollback. |
| Infrastructure | ReadinessSourceUnavailable, unknown IntegrityError and audit INSERT failure cause full rollback and no durable rejection claim. |
| Commit | Deferred FK failure at outer commit rolls back both success and rejection paths; HTTP mapping occurs only after commit outcome is known. |
| Concurrency | Same actor/same key, different actors/same Shipment set, revocation vs planning, and rejection Evidence vs concurrent Shipment writer use separate database connections and record blocker/lock evidence. |

The focused tests should use a real PostgreSQL database and a non-wrapping transaction test class. No test, workflow or CI is run as part of this design document.

## 13. Blocking decisions and prerequisites before WP-D implementation

| ID | Open item | Why it blocks |
|---|---|---|
| G-02 | Approve exact Store eligibility predicate across `is_active` and `lifecycle_status`. | Store owns both facts; Logistics must not guess or collapse them. |
| G-03 | Approve exact allowed VendorOrder status for Mission planning and an Orders-owned read contract. | Existing Orders port locks Authorization and does not expose VendorOrder status; a late locking read may reverse lock order. |
| G-04 | Implement and qualify the Stores Readiness Read Port (LOG-929). | WP-D cannot safely consume a design-only contract. |
| G-05 | Implement D-13 shared Shipment snapshot serializer with byte-identical characterization. | SI-2 must not introduce a second serializer. |
| G-06 | Finalize transaction implementation details on Django 6.1.3/PostgreSQL. | D-12's first-query and outermost requirements must be mechanically guaranteed. |
| G-07 | Finalize transaction-neutral C1 primitive and exact unique-race savepoint. | Existing helper has nested atomics, unordered Shipment re-lock and broad IntegrityError handling. |
| G-08 | Implement WP-C models/migration 0016 and inspect generated SQL/catalog. | Planning Record/Evidence persistence and FK/index wait edges do not yet exist. |
| G-09 | Define exact deterministic multi-failure precedence across SI-2/SI-3/canonical ref and Port batch errors. | Record and per-Shipment Evidence must never contradict one another or fabricate partial readiness. |

## 14. Recommended sequence

1. Owner resolves G-02 and G-03 and confirms the proposed WP-D service boundary.
2. Complete/qualify G-04 and G-05 as bounded prerequisites under their own authorizations.
3. Finalize the transaction-neutral C1 primitive and D-12 mechanism in the WP-D design.
4. Complete WP-C implementation only after its separate authorization; inspect Migration 0016 SQL/catalog and verify constraints/indexes.
5. Revisit the combined lock graph with actual models, DDL and all relevant source writers.
6. Obtain separate WP-D implementation authorization.
7. Implement only the approved bounded slice and run only the specifically authorized focused PostgreSQL tests.
8. WP-E HTTP entry point follows after WP-D's service contract is stable.

## 15. Status and non-claims

- The overall WP-D execution design remains a draft for review; D-18's idempotency model is owner-approved.
- WP-C models/migration: absent and not authorized.
- WP-D orchestration service/caller: absent and not authorized.
- WP-E route: absent and not started.
- Stores Readiness Read Port: contract designed, implementation absent.
- D-13 shared snapshot serializer: approved design, implementation absent.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO**.
- D-18 is recorded in LOGISTICS_DECISION_LOG.md; implementation and race qualification remain unauthorized/unproven.
- Logistics implementation progress remains **40%**; design/documentation work does not increase implementation progress.
- No code, model, migration, SQL, settings, test, CI, workflow, command, deployment or runtime operation was performed for LOG-937.
