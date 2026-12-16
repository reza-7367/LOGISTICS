# LOG-928 — Mission Orchestration and Operational Entry-Point Design

- Repository: `reza-7367/LOGISTICS`
- Base: `main` at `6e06576bb9e7d85adbc79f9153896b9284ecf52b`
- Date: 2026-12-15
- Nature: **documentation and design proposal only.** No code, schema, migration, SQL, test, CI, workflow, Django command, Production or Deployment action was performed or authorized.
- Evidence class: **source inference** from the files listed in §11. Nothing here is SQL-confirmed, catalog-confirmed or runtime-reproduced.
- Status words: **Existing** = present in source at the base commit. **Proposed** = this document's recommendation, not yet approved. **Needs approval** = cannot be decided by Cloud (new cross-domain contract, schema, or ownership question). Nothing in this document is reported as implemented.

**WP-A update (2026-12-15).** The architect's decisions on O-01..O-12 are recorded in §8.4, which is authoritative where it differs from earlier "Proposed" or "open decision" wording in §4. Each decision is classified as **DECIDED**, **DECIDED — design remaining** (a detail is deliberately left to a named work package), **DEFERRED — separate evaluation**, or **REQUIREMENT RECORDED — design pending**. Recording a decision is not implementation: nothing here is implemented, and WP-B..WP-E each still need their own review and authorization.

**LOG-935 / LOG-936 current overlay (2026-12-16).** D-14..D-17 now approve WP-D as the outermost D-12 transaction owner and the A0-U → A0-M → replay-key lookup → B → savepoint boundary. LOG-936's current-main source audit confirms that WP-D's orchestration service, Mission-creation route, A0-U/A0-M locks, D-12 isolation setup, WP-C Planning Record/Evidence models and migration 0016 are still absent. The existing Mission helper is not the WP-D caller; see LOG-936 for exact source findings. This overlay supersedes earlier §4.4 wording where it differs; it does not authorize implementation.

Physical Design Freeze: **NO**. Global Implementation Authorization: **NO-GO** outside separately approved bounded slices. This document grants no implementation authorization.

---

## 1. Purpose and scope

LOG-923, LOG-924 and LOG-926 found that the Logistics core exists as service-layer code, but there is no operational caller that creates a Mission. This document designs the smallest controlled entry point for **Mission creation** in V1, built on the existing services, without rewriting domain logic and without adding a new background mechanism.

In scope: the operator-triggered Mission creation path, its input contract and authorization, idempotency, membership conflicts, authorization revocation behaviour, ownership boundaries, error and referral handling, and the link to Offer, Pickup, Custody and Handoff.

Out of scope (see §10): multi-Store Missions, route optimization, automatic planning, Offer issuance changes, Courier eligibility provider configuration, DeliveryProof, Pickup/Handoff changes, operator Mission cancellation, any UI.

---

## 2. Verified current state (source inference)

All statements below were read from the files at the base commit. Blob SHAs are in §11.

### 2.1 Mission creation service

- `logistics/missions/services.py::create_mission_with_manifest(*, idempotency_key, shipment_references)` is decorated `@transaction.atomic`. It validates the key (non-empty, ≤128 chars) and a non-empty list of unique references, locks the Shipments with `select_for_update().filter(reference__in=refs)`, builds a versioned snapshot (`pinmarket.logistics.mission-manifest/v1`), computes a SHA-256 digest, calls `assert_shipment_not_revoked` for every Shipment, checks active-Mission conflicts, creates `Mission`, a `MissionManifestRevision` (revision 1) and one `MissionManifestItem` per Shipment, then sets `is_sealed=True`.
- **No production caller exists.** A repository-wide search finds callers only in `orders/tests.py`. `logistics/urls.py` exposes only Offer list/create and Offer acceptance. There is no management command or worker for Mission creation.
- The service accepts any Shipment set. It does **not** check that all Shipments belong to one Store, and it does **not** consult Stores readiness. A repository-wide search of non-test, non-migration `logistics/` code finds no reference to `StoreOrderReadiness` or any readiness fact.
- The Shipment lock query has **no `order_by`**. This matches the LOG-844 finding ("B-order is not deterministic") and is still true at the base commit.
- Replay: a Mission with the same `idempotency_key` is loaded; the exact snapshot and digest are rebuilt from the current Shipment rows and compared with revision 1. A mismatch raises `ValidationError("Idempotency key reused with a different Mission manifest.")`. A same-key replay is a no-op and deliberately skips the revocation guard.
- Concurrency on the key: `Mission.idempotency_key` is unique; an `IntegrityError` during creation resolves to the winning Mission through the same replay comparison.
- Active-membership conflict: a Shipment already in a manifest of a Mission in `PREPARED`, `OFFERED` or `ASSIGNED` blocks creation, **except** when the Shipment has an immutable Custody assignment lineage that already contains that Mission's Assignment (the next-leg Handoff case).
- `Mission` has fields `reference`, `idempotency_key`, `state`, `created_at` only. There is **no creator/actor attribution** and no Store field.
- `Mission` state machine (model-enforced): `PREPARED → OFFERED|CLOSED|CANCELLED`, `OFFERED → ASSIGNED|CLOSED|CANCELLED`, `ASSIGNED → CLOSED` (only after the Assignment is `CLOSED`). The only source writer that sets `CANCELLED` is the Orders revocation consumer. No operator cancellation service exists.

### 2.2 Offer and acceptance (existing path to preserve)

- `issue_mission_offer` and `accept_mission_offer` (`logistics/missions/dispatch.py`) lock Shipment(s) ascending PK, then Mission, then Offer; they re-run the revocation guard; Offer issuance calls the Courier eligibility provider and validates the snapshot.
- HTTP: `POST /logistics/dispatch/offers/` requires an authenticated user with `DISPATCH_MANAGE` (via `logistics.operations.services.has_permission`); `GET` lists the authenticated Courier's open offers; `POST .../<uuid>/accept/` uses `request.user.pk` as the Courier principal. All service `ValidationError` values map to HTTP 400; a missing provider maps to HTTP 503.
- The eligibility provider setting `LOGISTICS_COURIER_ELIGIBILITY_PROVIDER` is absent from tracked `FreshMarket/settings.py`; the default is fail-closed (`UnconfiguredCourierEligibilityProvider` raises `EligibilityUnavailable`). This remains unchanged by this design.
- CSRF middleware is active in settings and the dispatch views are not `csrf_exempt`.

### 2.3 Orders → Logistics event path (existing; must not be duplicated)

- Orders Outbox → Logistics Inbox → synchronous consumer exists: `logistics/integrations/dispatch.py::dispatch_orders_outbox_event_to_logistics`, `inbox.py`, `consumer.py`.
- A one-shot batch command exists: `common/management/commands/dispatch_orders_outbox.py` ("exits after one batch; scheduling is external"). LOG-926 stated that automatic activation "has not been established"; that remains true for **scheduling**, but the command itself exists. This is a nuance, not a contradiction.
- The consumer handles `authorization.activated` by resolving a Shipment (`resolve_authorized_shipment`) and `authorization.revoked` by the stage matrix in `_reconcile_revocation`. It **never creates a Mission**.
- Revocation matrix relevant here: Custody exists → `CUSTODY_PRESERVED`; pickup attempt exists → `RECONCILIATION_REQUIRED`; active Assignment → `RECONCILIATION_REQUIRED`; only pre-dispatch Missions (`PREPARED`/`OFFERED`) → offers `WITHDRAWN`, Missions `CANCELLED`; Mission discovered during the lock that was not in the earlier set → `REVOCATION_MISSION_CREATION_RACE` → `RECONCILIATION_REQUIRED`.
- `assert_shipment_not_revoked` is a **non-locking** existence read of `OrdersFulfillmentInboxEvent` rows with the Shipment's authorization UUID, generation and `lifecycle_version >= 2`, including quarantined events. It is fail-closed the moment the revocation event is durably received, before the consumer has processed it.

### 2.4 Shipment is not Store readiness

- A `Shipment` is resolved from an `ACTIVE` Orders fulfillment authorization (`authorization.activated`). Its immutable fields include `source_store_ref`, `source_vendor_order_ref`, `source_generation`, `source_authorization_uuid_ref` and the legacy `source_authorization_ref` (the Orders integer-PK string).
- Store readiness is a separate, Stores-owned, append-only assertion: `stores.models.StoreOrderReadiness` with `store`, `fulfillment_authorization` (FK), monotonically increasing `revision`, `status` in `{READY, NOT_READY}`, `idempotency_key`, `recorded_by`, `recorded_at`. It is written by `stores.services.record_store_order_readiness`, which requires a Store member, an `ACTIVE` authorization, a paid Order, an active Store and a VendorOrder in `processing`. The **latest revision** is the current assertion; a later `NOT_READY` supersedes an earlier `READY`.
- Therefore the existence of a Shipment says nothing about Store readiness. A Shipment can exist while the Store has recorded no readiness, `NOT_READY`, or `READY` followed by `NOT_READY`.
- Logistics consumes a different Store fact later: `record_courier_receipt` (`logistics/pickup/services.py`) imports `stores.models.StorePackageHandover` and reads it **directly** with `select_for_update()`, keyed by `int(shipment.source_store_ref)` and `int(shipment.source_authorization_ref)` (the legacy PK alias), plus the Shipment/PickupAttempt/Courier references; missing or mismatched evidence is a `ValidationError`. Readiness is not consulted at Pickup today. This is the existing precedent for how Logistics reads a Stores-owned fact: a direct, read-only (never mutating) ORM read inside the Logistics transaction, in lock phase E2.

### 2.5 Authorization and roles (existing)

- `logistics.operations.services`: permission `DISPATCH_MANAGE` is granted to `LOGISTICS_ADMIN`, `DISPATCH_OPERATOR` and `DISPATCH_SUPERVISOR`. `has_permission` returns true only for an authenticated, active user with an active membership. It reads Membership **without** `FOR UPDATE` (LOG-841 records this as the "authorization race" gap for privileged flows).

### 2.6 Lock-order contract (existing design target)

- `LOGISTICS_ARCHITECTURE.md` LOG-846 defines the global phase order: A0-U (Accounts Users, ascending PK) → A0-M (Operations Membership, privileged Operations flows) → A0-I (Inbox set + exact Orders Authorization) → B (complete Shipment set, ascending PK) → C1 (Mission set) → C2 (Offers) → D (Assignments) → E1/E2/E3 (Pickup / Stores evidence / receipt) → F (Custody lineage) → G (Handoff).
- The crosswalk row for `MISSION_PLAN_CREATE` is `A0-U → B → C1`. This is a **design target, not implemented behaviour**; the current service performs no A0 step and locks B unordered.
- Consumer order is Inbox event → exact Orders Authorization (A0-I) → Shipment (B). Stores writers use Order → VendorOrder → Store → Authorization → readiness/handover and take no Logistics locks.

---

## 3. Fixed constraints for this design

These are existing decisions this design must respect; none is reopened.

1. Logistics owns Shipment, Mission, dispatch, Assignment, Pickup, Custody, Handoff. Orders owns commercial state and fulfillment authorization. Stores owns Store state, readiness and Store-side handover. Accounts owns identity. Logistics must not mutate Orders or Stores state, and must not duplicate their domains.
2. Store readiness is a Stores contract; the Shipment alone never implies readiness.
3. The existing Outbox/Inbox/consumer path is preserved as-is; no parallel infrastructure.
4. Courier eligibility remains fail-closed while no provider is configured; this design does not configure or bypass it.
5. Existing Offer and Acceptance paths are preserved unchanged. **Recorded exception (O-12):** a future, separately designed readiness re-check at Offer issuance will change `issue_mission_offer`; until that package is designed and approved the Offer path stays unchanged.
6. Mission membership is sealed and immutable once created; a Mission containing a revoked Shipment is cancelled, not edited.
7. Acceptance of an Assignment is not Custody; Custody arises only from the approved release/receipt evidence model.
8. Shipment-first lock order (ascending PK) is mandatory for any new Dispatch writer. No new cross-domain lock edge may be introduced without an explicit lock-graph review.
9. Destination/recipient details are privacy-limited before Courier acceptance; this entry point must not expose them.

---

## 4. Proposed V1 design

### 4.1 Decision summary (proposals; final status of each underlying question is in §8.4)

| ID | Proposal |
|---|---|
| P-01 | V1 Mission creation is an explicit, controlled action by an authorized Logistics operator over HTTP. It is not added to the Outbox/Inbox worker or consumer, and not scheduled. |
| P-02 | A new thin orchestration function wraps the existing `create_mission_with_manifest`; domain logic (manifest, seal, digest, replay, active-conflict, revocation guard) is reused, not copied. |
| P-03 | A Mission contains Shipments of exactly one Store. The Store is **derived** from the Shipments' `source_store_ref`, never accepted as an authority from the client. |
| P-04 | Only Shipments whose latest Stores readiness revision for their exact authorization generation is `READY` (same Store) are admitted. Source of truth: Stores, accessed through a Stores-owned read port (O-01 decided). |
| P-05 | V1 endpoint creates **first-leg (pre-pickup)** Missions only: Shipments that already have `ShipmentCustody` are rejected here (next-leg Handoff Missions keep using the existing service path and are out of this endpoint's scope). |
| P-06 | Creation does not call the Courier eligibility provider and does not issue Offers. Offer issuance stays a separate operator step on the existing endpoint. |
| P-07 | Admission checks run after the Shipment locks and use **non-locking reads** of the Inbox revocation fact and the Stores readiness fact. |
| P-08 | Operator attribution and the readiness evidence used for admission are recorded in a new append-only record (approved in principle by O-02; schema and migration are designed and reviewed in WP-C). |
| P-09 | A read-only operator candidate listing is part of the entry-point package, without destination or recipient data. |

### 4.2 Operational flow

```
Orders authorization.activated
  → Outbox → Inbox → consumer                      (existing, unchanged)
  → Shipment exists (ACTIVE authorization)         (existing)
Store records READY for the exact generation       (Stores-owned, existing)
Operator: GET candidate Shipments                  (proposed, read-only)
Operator: POST /logistics/dispatch/missions/       (proposed; this design)
  → Mission PREPARED + sealed manifest v1          (existing service reused)
Operator: POST /logistics/dispatch/offers/         (existing; fail-closed 503 until provider configured)
Courier : POST /logistics/dispatch/offers/<ref>/accept/   (existing)
  → Mission ASSIGNED + Assignment ACCEPTED         (existing; not Custody)
Pickup arrival / Store handover / Courier receipt  (existing; Custody only after both)
```

Mission creation produces **no Offer, Assignment, PickupAttempt or Custody**.

### 4.3 API contract (proposed; route name not final)

`POST /logistics/dispatch/missions/` — the path in the request is a candidate that was checked against the existing URLconf and mount point (`logistics/` → `dispatch/...`); it does not collide with `dispatch/offers/`. It is not a final decision.

Request (JSON object):

| Field | Rule |
|---|---|
| `idempotency_key` | Required string, ≤128 chars, matches the existing service constraint. Recommended: client-generated UUID. |
| `shipment_references` | Required non-empty list of unique UUID strings. Order is significant (it defines manifest positions). Upper bound: **20 Shipments per Mission by default (O-04 decided)**, enforced in the service layer (not only the endpoint), configurable and documented; the configuration mechanism is defined in WP-D. |

The client does not send a Store, Courier, price, route, destination or readiness assertion. **Unknown request fields are rejected** (O-07 decided) with a stable error code; they are never silently ignored. This applies to the new endpoint; the existing Offer endpoint is unchanged.

Response on success: HTTP 201 when created, HTTP 200 on exact replay. Body (no destination, recipient or customer data):

```
{ "created": true|false,
  "mission_reference": "<uuid>", "state": "PREPARED",
  "manifest_revision_reference": "<uuid>", "manifest_revision": 1,
  "manifest_sha256": "<hex>",
  "store_ref": "<source_store_ref>",
  "shipments": [ {"position": 1, "shipment_reference": "<uuid>"} , ... ] }
```

On replay the body reflects the **current** Mission state (it may no longer be `PREPARED`).

Authorization: unauthenticated → 401; authenticated without active Membership holding `DISPATCH_MANAGE` → 403 (reusing the existing permission; **no new role or permission**). CSRF behaves as for the existing dispatch views.

Error contract (O-06 decided; applies to the new Mission endpoints, the existing Offer endpoint is unchanged): **400** for invalid input (malformed JSON, missing or invalid fields, unknown fields, non-UUID or duplicate references, more than the cap); **409** for state conflicts (a Shipment is not READY or has no readiness, is revoked, already belongs to an active Mission, is in Custody, or the idempotency key is reused with a different manifest); **503** when the Stores readiness source is unavailable (no state change, retryable). Every error carries a **stable machine-readable `code`**. The exact condition-to-status mapping for boundary cases (for example an unknown Shipment reference, or Shipments of different Stores) and the code catalog are fixed in WP-E, within these three classes.

A `GET /logistics/dispatch/candidate-shipments/` listing (proposal P-09) returns, per Shipment, only: `shipment_reference`, `store_ref`, `source_generation`, `readiness_status` (latest Stores revision and status, or `NONE`), `revoked` (Inbox guard), `active_mission` (boolean), `in_custody` (boolean), `created_at`. Permission `DISPATCH_MANAGE` (O-11 decided: the same `DISPATCH_MANAGE` permission protects the listing; no new permission, and an `AUDIT_READ`-only role does not gain access). Paginated, filterable by `store_ref`. No address, recipient, phone, line item or price.

### 4.4 Orchestration steps (service level)

WP-D wrapper (candidate `plan_store_mission`) in a new Logistics module. WP-D owns the **outermost** transaction and applies D-12: establish PostgreSQL `READ COMMITTED` before the first query; fail closed if already inside a transaction or if isolation cannot be set before the first query. This is a target design, not current code.

1. **A0-U / A0-M:** lock the authenticated Accounts User, then the actor's Operations Membership; re-read User `is_active`, Membership `is_active`, role and `DISPATCH_MANAGE`. The current unlocked `has_permission` helper does not satisfy this locked revalidation.
2. **Replay-key lookup:** after current authority is revalidated, perform the preliminary lookup for the global Mission idempotency key. A key hit does not bypass A0-U/A0-M.
3. **B:** resolve the requested references to Shipment PKs, then lock the complete set with `select_for_update()` in ascending PK order; verify exact-set equality. Preserve request order separately for manifest positions.
4. **Exact replay resolution:** build the exact ordered manifest snapshot and compare its digest with revision 1 when the preliminary key lookup found a Mission. A valid replay returns without applying new-creation admission gates; a changed manifest is rejected. This is deliberately two-stage: the current helper performs the key-existence lookup before B and exact snapshot comparison after B.
5. **New-creation admission checks:** for a new key, all checks pass fail-closed while B is held:
   - G-1 every Shipment has the same `source_store_ref`;
   - G-2 `assert_shipment_not_revoked` (existing, non-locking Inbox read);
   - G-3 no Shipment has `ShipmentCustody` (first-leg only, P-05);
   - G-4 Stores readiness: the latest revision for each Shipment's exact authorization is `READY` and belongs to the same Store, obtained through the Stores-owned read port (O-01 decided), non-locking;
   - G-5 no conflicting active Mission membership.
6. **Savepoint / C1:** admission checks and Mission/Manifest creation are inside the D-15 savepoint. Reconcile the existing helper's `@transaction.atomic` and inner `transaction.atomic()` so they are nested implementation details, not competing transaction owners or a different rollback boundary. The helper's current unordered Shipment query must be corrected or constrained; prelocking B must remain the canonical lock acquisition.
7. **Finalization:** write CREATED Planning Record/Evidence on success. For the dedicated ambiguous-data outcome, roll back the savepoint, then write the rejected Planning Record/Evidence from captured in-memory observations in the still-open outer transaction. Preserve A0-U/A0-M/B locks through this write. Commit the outer transaction before the HTTP layer returns success or HTTP 409.

No external I/O, provider call or network access occurs while domain locks are held. Infrastructure errors, unclassified IntegrityError, unexpected exceptions and commit failures abort the outer transaction; they are not converted into ambiguous-data audit outcomes.

### 4.5 Readiness evidence (the Stores contract)

- **Source of truth is Stores.** Logistics only reads; it never writes readiness. Two access shapes were considered; the architect selected R1 (O-01 decided, §8.4):
  - **Option R1 — Stores-owned read port** (analogous to `orders/fulfillment_read_port.py`): a server-side, read-only function returning, for an exact authorization identity, the latest readiness revision (`revision`, `status`, `store_ref`, `recorded_at`, a stable evidence id). Cleaner ownership; **a new cross-domain contract** (a new cross-domain contract; approved as the direction by O-01, contract designed in WP-B). **Selected (O-01 decided).** Logistics does not own readiness data; the port's exact contract (shape, fields, behaviour when no readiness exists) is designed in WP-B.
  - **Option R2 — direct read-only query following the Pickup precedent** (§2.4): Logistics queries `StoreOrderReadiness` for `fulfillment_authorization_id` and `store_id` and orders by `-revision`. No new module, but couples a second Logistics path to Stores ORM internals. R1 was selected; R2 is consistent with existing practice but was not chosen. **Not selected.** Pickup's existing direct read is not changed by this decision.
- Mapping: the Shipment carries `source_authorization_uuid_ref` (stable UUID) and `source_authorization_ref` (legacy integer-PK string). Existing Pickup already keys Stores evidence by the integer PK alias, so the alias is established practice; whether a new contract should prefer the stable UUID is O-05. **O-05 decided:** the new contract uses the stable authorization UUID (`source_authorization_uuid_ref`) as the identity reference; the legacy PK alias is not used by the new port, and migrating Pickup is out of scope.
- **Currency.** Readiness has no expiry in the Stores contract. READY at admission is a point-in-time fact. Mission creation is therefore an **admission gate**, not a guarantee of future readiness. The authoritative physical gate remains Pickup (`StorePackageHandover` validation in `record_courier_receipt`).
- **Lock behaviour.** The read must be non-locking (plain MVCC read, no `select_for_update`). Pickup's handover read is a locking E2 read after Shipment/Mission/Assignment/PickupAttempt; a locking readiness read at Mission creation would instead sit before the Mission insert and outside the LOG-846 order (E2 follows C1/D), so it is not proposed.
- **Fail-closed.** If the port cannot return a definite answer (error, missing authorization, store mismatch), the whole request is rejected with no state change.

### 4.6 Idempotency and duplicate requests

- Identity: `Mission.idempotency_key` (existing, globally unique). The key is not scoped to the actor (existing behaviour); a different operator replaying the same key with the same manifest receives the same Mission (O-08). **O-08 (decided — design remaining):** the architectural target is an actor-scoped key, but the current model constraint is global and **its behaviour stays unchanged** until a compatibility and migration review in WP-C/WP-D; the V1 behaviour described in this section is the current global-key behaviour.
- Same key + same ordered Shipment references → HTTP 200 replay with the existing Mission; no second Mission, manifest or admission record.
- Same key + a different set or a different order → rejected (the digest is order-sensitive, because manifest `position` follows request order).
- Different key + Shipments already in an active Mission → rejected by the existing membership-conflict check.
- Two concurrent requests with one key: the unique constraint plus the existing `IntegrityError` → winner replay path decides; no duplicate is created.
- A replay does not re-check readiness or revocation (existing semantics). A replay after a revocation returns the Mission in whatever state the consumer left it (for example `CANCELLED`).

### 4.7 Active-Mission conflicts

The existing conflict rule (membership in a `PREPARED`/`OFFERED`/`ASSIGNED` Mission blocks a new Mission, except for the Custody-lineage next-leg case) is reused unchanged. Because P-05 rejects Shipments already in Custody, the lineage exception is unreachable through this endpoint; it stays available to the service for the future next-leg Handoff path. Terminal Missions (`CLOSED`, `CANCELLED`) do not block re-planning. The check runs under the B lock, so two concurrent operators cannot both admit the same Shipment.

### 4.8 Authorization revocation and cancellation

- Before creation: the Inbox guard (G-2) rejects a Shipment whose revocation event has been durably received, even if the consumer has not processed it, and even if it is quarantined.
- Concurrent revocation: the Orders consumer and Mission creation use different entry points (Authorization → Shipment versus Shipment → Mission). The Inbox guard in creation is not a locking read, so an Orders revocation received **after** the guard but before commit is possible. The existing consumer already handles this: it re-discovers Missions under the Shipment lock and returns `REVOCATION_MISSION_CREATION_RACE` → `RECONCILIATION_REQUIRED` if a Mission appeared that it had not locked, or cancels the pre-dispatch Mission and withdraws its offers. No new reconciliation mechanism is proposed.
- After creation: a revoked Shipment's Mission is cancelled by the consumer (existing); no operator action is needed for the pre-dispatch case. After Assignment or Pickup, the existing recovery flows apply unchanged.
- Readiness regression (`READY` → `NOT_READY`) after creation is **not** a revocation and is not handled by any existing mechanism; see §4.9.

### 4.9 Errors, unknown outcomes and operational referral

| Situation | Behaviour (proposed) | Existing mechanism used |
|---|---|---|
| Request rejected by validation or an admission gate | No state written; stable error `code`; the HTTP request writes no Mission state. Whether and where a rejected attempt is recorded for operational review is the O-10 recording mechanism (§8.4); a record written inside the rolled-back transaction would be lost, so it needs a separate design in WP-C. | Transaction rollback. |
| Stores readiness cannot be determined | Reject, retryable, no state change. | None needed. |
| Network/timeout/5xx after the commit may have happened | Client retries with the **same** key; replay returns the committed Mission. | Existing idempotency. |
| Orders revocation raced with creation | Mission cancelled, or Inbox event `RECONCILIATION_REQUIRED`. | Existing consumer matrix; existing Operations recovery. |
| Readiness regresses after the Mission exists | Not blocked at creation time. Surface it on the candidate/Mission read view as a derived flag; block at Pickup via the existing Store handover gate. | **Gap**: no operator Mission-cancel service exists (O-09). |
| Ambiguous Shipment/Store identity (e.g. mismatched Store between Shipment and readiness) | Reject fail-closed and record the case for operational review; **no automatic data correction** (O-10 decided; recording mechanism designed in WP-C). | Mechanism to be defined in WP-C. |

"Referral to operational review" in V1 means: existing `RECONCILIATION_REQUIRED` records for Orders-event conflicts and Assignment conflicts, plus the read-only flag above. No new case-management subsystem is proposed.

### 4.10 Lock-order design (source-derived; not catalog-confirmed)

Proposed acquisition order for the creation transaction: **A0-U → A0-M → B (ascending Shipment PK) → C1 (Mission insert)**, with two **non-locking** reads (Inbox revocation fact, Stores readiness) after B.

Reasoning:

- Locking the Orders Authorization or Inbox row after B would reverse the consumer's order (Authorization → Shipment) and create a potential wait-for cycle. The non-locking Inbox read is therefore a required property, not a convenience. Revocation races are resolved by the consumer's existing re-check.
- A non-locking Stores read adds no lock and no Logistics→Stores edge. Stores writers take no Logistics locks, so no reverse edge is created. (Pickup's existing locking handover read is a different, later phase and is unaffected.)
- Inserting `Mission`, `MissionManifestRevision` and `MissionManifestItem` takes implicit FK key-share locks on parents. The Shipment parents are already held `FOR UPDATE` by the same transaction; the Mission and Revision are created in the same transaction. This is source inference and is not PostgreSQL-catalog-verified.
- The existing unordered Shipment lock query in `create_mission_with_manifest` must be made deterministic (ascending PK) in the implementation package; the wrapper's earlier ordered lock makes the inner query a re-lock of already-held rows, but direct callers would still be unordered.
- This is a design target. No deadlock is claimed or proved, no two-connection test has been run, and Physical Design Freeze remains NO.

### 4.11 Boundary of responsibility

| Concern | Owner | Role in this flow |
|---|---|---|
| Identity, active user | Accounts | Authenticated principal; active flag re-read under lock. |
| Operations permission | Logistics (Operations Membership) | `DISPATCH_MANAGE` only. |
| Commercial authorization, revocation | Orders | Source of `authorization.activated/revoked`; Logistics only reads the durable Inbox fact. |
| Store readiness, nomination, handover | Stores | Readiness read through the Stores-owned read port (O-01); nothing in Stores is written by Logistics. |
| Shipment, Mission, manifest, planning record | Logistics | Created/validated here. |
| Courier eligibility | External source behind the existing provider port | Not touched at Mission creation. |
| Custody, Pickup, Handoff | Logistics | Unchanged; Mission creation precedes them and grants nothing. |

### 4.12 Relationship to Pickup, Custody and Handoff

- A `PREPARED` Mission carries no physical responsibility. Responsibility starts at Assignment acceptance; **Custody starts only** with the existing bilateral evidence (Store handover plus Courier receipt) at Pickup.
- The Mission's sealed manifest is the unit later used by `record_courier_arrival`/`record_courier_receipt` and by Assignment closure; the one-Store rule (P-03) keeps one Pickup location per Mission.
- A Shipment in Custody can be placed in a next-leg Mission only through the existing Handoff/lineage path; this endpoint rejects it (P-05).

---

## 5. Differences between the proposal and actual code

| # | Finding | Evidence | Consequence |
|---|---|---|---|
| D-01 | The service does not enforce a single Store. | `services.py` has no `source_store_ref` check. | P-03 requires a new check (wrapper or service). |
| D-02 | No readiness check exists in Logistics. | No non-test, non-migration `logistics/` code references readiness. | P-04 needs a readiness read through the Stores read port (O-01 decided; contract in WP-B). |
| D-03 | Shipment lock query is unordered. | `Shipment.objects.select_for_update().filter(reference__in=refs)`. | Must be ordered; LOG-844 finding still open. |
| D-04 | `Mission` has no actor attribution or Store field. | `missions/models.py`. | Operator attribution needs schema (P-08). |
| D-05 | LOG-846 crosswalk lists `MISSION_PLAN_CREATE` as `A0-U → B → C1` with no A0-M; an operator action arguably needs Membership locking. | Architecture LOG-846. | Resolved by O-03: A0-M applies, so the crosswalk row becomes `A0-U → A0-M → B → C1`; `LOGISTICS_ARCHITECTURE.md` LOG-846 must be reconciled when WP-D is designed (recorded in the Decision Log; not edited here). |
| D-06 | Existing permission check is unlocked. | `has_permission`. | Wrapper should use the locked recheck, otherwise diverges from the LOG-846 target and from the Offer endpoint. |
| D-07 | The service allows Custody-bearing Shipments (next-leg). | Lineage exception in the conflict check. | The endpoint must add G-3 to keep V1 first-leg only. |
| D-08 | The Outbox command exists; LOG-926 described activation as not established. | `common/management/commands/dispatch_orders_outbox.py`. | Documentation nuance; scheduling remains external and unchanged. |
| D-10 | Logistics already reads a Stores-owned fact directly (Pickup reads `StorePackageHandover` with `select_for_update`, keyed by the legacy PK alias). The design must not claim that direct reads are unprecedented. | `pickup/services.py::record_courier_receipt`. | Readiness access shape is a decision (O-01: port R1 or direct read R2). |
| D-09 | No operator Mission-cancel service exists. | Only the consumer sets `CANCELLED`. | Readiness regression after creation has no operator remedy (O-09). |

No contradiction with an approved architectural decision was found; D-05 is a gap in the design table, not a conflict.

---

## 6. Test specification for a future implementation package (not executed)

To be authorized separately; each case would be a targeted test, not a Full Suite run.

1. Authorization: anonymous 401; user without Membership 403; inactive Membership 403; `LOGISTICS_AUDITOR` 403; operator/supervisor/admin allowed.
2. Happy path: single-Store set of READY Shipments creates `PREPARED` Mission, sealed revision 1, manifest positions equal request order, no Offer/Assignment/Custody.
3. Gates: mixed Stores rejected; no readiness / `NOT_READY` / `READY` superseded by `NOT_READY` rejected; readiness belonging to a different Store rejected; revoked or quarantined Inbox event rejected; Shipment with Custody rejected; unknown or duplicate references rejected.
4. Idempotency: same key and set replays with 200; changed set or order rejected; replay after readiness regression or revocation still returns the Mission; concurrent same-key creation yields one Mission.
5. Conflicts: second Mission over a Shipment in an active Mission rejected; after the first Mission is `CANCELLED`/`CLOSED` it is allowed.
6. Privacy: responses contain no destination, recipient, contact or price data.
7. Adversarial two-transaction cases (PostgreSQL only, separately authorized): (a) creation vs. Orders revocation consumer on the same Shipment (both orders); (b) two creators with overlapping Shipments requested in opposite orders (expects ascending-PK locking and no deadlock); (c) creation vs. a concurrent Store readiness write (must not block; non-locking); (d) creation vs. concurrent Offer issuance on a different Mission sharing no Shipment. Results would be classified as source inference, SQL-confirmed, catalog-confirmed or runtime-reproduced; an inferred cycle is never reported as proven.

---

## 7. Work-package sequence (each needs its own review and authorization; only WP-A is in progress)

| WP | Content | Status |
|---|---|---|
| WP-A | Decisions and documentation (this record, §8.4). | Current; documentation only. |
| WP-B | Stores-owned readiness read-port contract (O-01, O-05). | Not started; needs authorization. |
| WP-C | Planning Record model and migration (O-02); O-08 actor-scoped idempotency compatibility analysis; O-10 recording mechanism. | Not started; migration review required. |
| WP-D | Orchestration service with A0-U → A0-M → B → C1 ordering, the ordered Shipment lock fix, the 20-Shipment cap, and focused tests. | Not started; test authorization required. |
| WP-E | HTTP route(s), error contract, unknown-field rejection, Candidate Listing, and focused tests. | Not started. |
| Separate | O-09 operator Mission cancellation evaluation; O-12 Offer-time readiness re-check design; Courier eligibility provider (LOG-927 line). | Not authorized; independent packages. |

---

## 8. Decisions and approval status

### 8.1 Existing decisions relied upon (not reopened)

Logistics/Orders/Stores/Accounts ownership; the single Django app and modular packages; Shipment-first aggregate lock order; sealed immutable manifests; fail-closed eligibility; Assignment is not Custody; PinMarket-managed Courier operation as the V1 last-mile operator; Orders Outbox → Inbox → consumer as the only Orders integration path.

### 8.2 Proposals P-01..P-09

P-01..P-09 in §4.1 stand as the design baseline. Their dependent questions are settled in §8.4; P-08 is approved in principle and its schema is a WP-C deliverable.

### 8.3 Questions as originally posed (historical)

The twelve questions O-01..O-12 asked in the 2026-12-15 first version are answered in §8.4. They are no longer open unless §8.4 marks a design detail as remaining.

### 8.4 WP-A decision record (2026-12-15)

Status classes: **DECIDED** = settled, nothing left that changes the decision; **DECIDED — design remaining** = the decision is settled but a named detail is still to be designed; **DEFERRED** = not decided and not authorized; **REQUIREMENT RECORDED** = an architectural obligation is recorded, the design is not.

| ID | Subject | Decision | Status | Remaining / owner |
|---|---|---|---|---|
| O-01 | Stores readiness access | Stores-owned Read Port (R1). Logistics does not own Store readiness data. R2 (direct read) is not selected. | DECIDED — design remaining | Port contract (shape, fields, behaviour when no readiness exists, non-locking behaviour): WP-B. |
| O-02 | Planning Record | An independent, append-only record of each Mission-creation decision: actor, Store, and the readiness evidence of every Shipment. | DECIDED — design remaining | Fields, relations, migration, and whether the record is also written for rejected attempts (see O-10): WP-C. |
| O-03 | Membership lock | Lock the Operations Membership (A0-M) together with the Accounts User (A0-U) and re-check authority and user state inside the transaction. (The instruction was titled "Store Lock"; its content concerns the Operations Membership, not a Store.) | DECIDED | LOG-846 crosswalk row for `MISSION_PLAN_CREATE` changes to `A0-U → A0-M → B → C1`; reconcile `LOGISTICS_ARCHITECTURE.md` in WP-D. |
| O-04 | Batch limit | 20 Shipments per Mission by default, enforced in the service layer; configurable and documented. | DECIDED — design remaining | Configuration mechanism and documentation location: WP-D. |
| O-05 | Authorization identity | The stable authorization UUID is the identity reference of the new contract. | DECIDED | Pickup's existing PK-alias use is unchanged and out of scope. |
| O-06 | Error contract | 400 invalid input, 409 state conflict, 503 readiness source unavailable; stable error codes. | DECIDED — design remaining | Code catalog and boundary-case mapping within the three classes: WP-E. Applies to the new endpoints only. |
| O-07 | Unknown fields | Unknown request fields are rejected, never silently accepted. | DECIDED | Stable code assigned in WP-E. |
| O-08 | Idempotency scope | Architectural target: actor-scoped key. The current global key stays unchanged until compatibility and migration are reviewed. | DECIDED (target) — design remaining | Compatibility analysis (existing global unique constraint, replay across actors, existing tests, migration): WP-C/WP-D. No behaviour change before that review. |
| O-09 | Operator Mission cancellation | To be evaluated as an independent capability. Not authorized, not part of WP-A..WP-E. | DEFERRED | Separate evaluation with its own lock-order review. Until then, readiness regression after Mission creation has no operator remedy in V1; the Pickup Store-handover gate remains the physical control. |
| O-10 | Ambiguous data | Ambiguous or inconsistent data is rejected and recorded for operational review; automatic correction is forbidden. | DECIDED — design remaining | Recording mechanism: a record written inside a rolled-back transaction is lost, so rejected-attempt recording needs a separate design (WP-C). |
| O-11 | Candidate Listing | Protected by the same `DISPATCH_MANAGE` permission. | DECIDED | Built in WP-E with the POST. |
| O-12 | Readiness re-check at Offer issuance | Required: current Stores readiness must also be checked before an Offer is issued. | REQUIREMENT RECORDED — design pending | Separate package: Stores contract use, lock order, interplay with the eligibility provider call and replay semantics, and the change to `issue_mission_offer` (an exception to the "Offer path unchanged" constraint, §3). Not part of WP-A..WP-E. |

Effects of these decisions on earlier text: §4.3, §4.4, §4.5, §4.6, §4.9 and §5 (D-05) were updated accordingly; §3 item 5 carries the O-12 exception; no earlier approved architectural decision was reversed. Dependencies: WP-B precedes WP-D; WP-C precedes WP-D; WP-D precedes WP-E.

---

## 9. What this document does not claim

- It does not claim any feature is implemented, tested, deployed or production-ready.
- It does not claim that Mission creation is currently reachable; it is not.
- It does not claim a deadlock exists or is excluded; lock statements in §4.10 are source inference.
- It does not authorize code, migration, SQL, tests, CI or a workflow run, and it does not change the Physical Design Freeze (NO) or Implementation Authorization (NO-GO outside approved slices).
- No tests, Python, Django commands, SQL, workflows or network operations were run for this document.

---

## 10. Explicitly out of scope for V1

Multi-Store Missions; route optimization or sequencing beyond the requested manifest order; automatic or scheduled Mission planning; Mission creation inside the Outbox/Inbox worker; changes to Offer issuance, acceptance, Assignment closure, Pickup, Custody or Handoff; Courier eligibility provider implementation; DeliveryProof and the Orders completion guard; Store nomination handling beyond the existing eligibility predicate; operator Mission editing; any UI.

---

## 11. Files inspected (base `6e06576bb9e7d85adbc79f9153896b9284ecf52b`, git blob SHAs)

| File | Blob SHA |
|---|---|
| `logistics/missions/services.py` | `fe570b0401fee34f484e09607a5f5d9273a13e23` |
| `logistics/missions/dispatch.py` | `b1c2831e267ef959cd597f0074588ccc60e7d814` |
| `logistics/missions/models.py` | `f75bc8099e4f5c1194626202c5b4045c55170f82` |
| `logistics/missions/dispatch_models.py` | `5abc9ccc3cbc77b8106f00209a8e7de632a7fe0e` |
| `logistics/dispatch_views.py` | `181026c8f39253de49278e11265b1fa1381f577d` |
| `logistics/urls.py` | `bdefefc6831ed22ba44fbc0a46472422633d0e83` |
| `logistics/shipments/models.py` | `150ddd5d23f35673b5ae9da24c68cb8224458fd2` |
| `logistics/integrations/revocation.py` | `d4b54589bff4c482d809b10d6afad3101a87af5e` |
| `logistics/integrations/consumer.py` | `da31a424f691307f9e0a37093e36fd9e7d2d37ee` |
| `logistics/integrations/dispatch.py` | `b0ca7f8eaf50a73e2759d6004519e42580d8390b` |
| `logistics/integrations/orders_fulfillment.py` | `594831367648f57f05b187890ae37ed88444a671` |
| `logistics/operations/services.py` | `516fc2de9e62788f00041b22ffc48d5dd6f749f2` |
| `logistics/eligibility/ports.py` | `eb38144511240a526d84743971549993453e7839` |
| `logistics/eligibility/validation.py` | `edc587b5662295a7ade394143a27d01e8ff300ae` |
| `logistics/pickup/lineage.py` | `73270900354f3973692eeadc4072eb28ddb31326` |
| `common/management/commands/dispatch_orders_outbox.py` | `4a63166f1d4ab6b8b0c6bbdc2c63c0ec2ad028cc` |
| `orders/fulfillment_read_port.py` | `a3b3208c503ac1deca6dd6bc6f0566e51fc16be2` |
| `stores/services.py` (readiness, nomination, handover services) | `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328` |
| `stores/models.py` (`StoreOrderReadiness`) | `2d35ddf17ba00c2e152541f61de81f3899915ba0` |

Documents read: `LOGISTICS_ARCHITECTURE.md` (LOG-844 audit, LOG-846 lock graph), `LOGISTICS_DECISION_LOG.md`, `LOGISTICS_ROADMAP.md`, `LOGISTICS_INTEGRATION_CONTRACTS.md`, `LOG-923`, `LOG-924`, `LOG-926`.

The blob SHAs of the Mission, Dispatch and view files equal those recorded in LOG-923, so those files are unchanged since that audit.
