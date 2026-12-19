# LOG-930 — Mission Planning Record and Rejection Audit Design (WP-C design preflight)

Status: **DESIGN ONLY — proposal for architecture review.** Date: 2026-12-15.
Base: `main` @ `7f0eadc673c2e8eb9bbe3cb481c2049a305a84cd` (verified; PRs #77 and #78 merged).
> **Length correction (2026-12-15):** `readiness_evaluation` is `CharField(40)`; longest allowed value `AFFECTED_BY_SOURCE_INCONSISTENCY` = 32 characters (not 24). Other enum lengths checked against their fields: `outcome` ≤ 18 (field 24), `readiness_outcome` ≤ 24 (field 32), `rejection_reason_code`/`diagnostic_code` ≤ 37 (field 64), `actor_role` ≤ 19 (field 32).

> **Architecture review corrections (2026-12-15, applied to this document):** (1) former check SI-1 removed as an invalid identity invariant (§5.4); (2) SI-3 redefined against the actual snapshot schema (§5.4); (3) `AFFECTED_BY_SOURCE_FAILURE` renamed `AFFECTED_BY_SOURCE_INCONSISTENCY` (§3.2, §3.3); (4) diagnostic code and mismatch field names separated (§3.2); (5) reverse-migration risk made explicit (§9). Earlier wording is superseded, not silently deleted.

Physical Design Freeze: **NO**. Global Implementation Authorization: **NO-GO** outside separately approved bounded slices.
This document authorizes **no** model, migration, service, view, test or lock change. WP-C implementation, WP-D and WP-E are **not started**. O-09 and O-12 are not designed here. `LOGISTICS_ARCHITECTURE.md` is unchanged (lock-order crosswalk is a WP-D task).

Evidence classes used below: **[code]** read from current source on `main`; **[inference]** source reasoning; **[PG-doc]** documented PostgreSQL semantics, not run here; **[proposal]** new design. No lock graph is claimed as proven and no deadlock is claimed.

---

## 1. Approved decisions preserved (not reopened)

| ID | Preserved as |
|---|---|
| O-01 / LOG-929 | Stores-owned Readiness Read Port: `get_latest_store_readiness(queries)`, outcomes `READY, NOT_READY, NOT_RECORDED, UNKNOWN_AUTHORIZATION, IDENTITY_MISMATCH, AUTHORIZATION_NOT_ACTIVE`; exceptions `ReadinessPortInputError`, `ReadinessSourceInconsistent`, `ReadinessSourceUnavailable`. `store_ref` is returned only after identity validation. Not implemented. |
| O-02 | Independent append-only Planning Record: operator attribution, decision-level Store eligibility observation, Store identity and per-Shipment readiness evidence. LOG-941-D1 defines the eligibility observation fields; Evidence remains Shipment-level. |
| O-03 | `A0-U → A0-M → B → C1`; authority and user state rechecked under lock in the future orchestration transaction. |
| O-05 | Authorization UUID is the cross-domain identity reference. |
| O-08 | Actor-scoped idempotency is the target; existing global Mission behaviour is unchanged without compatibility analysis (§7). |
| O-10 | Ambiguous/inconsistent data is rejected **and recorded**; automatic correction prohibited. |
| WP-D requirement | Store eligibility, VendorOrder operational status and readiness are independent predicates consumed through their owning contracts. LOG-941-D1 records only the positive Store eligibility observation; it does not replace the source contract or certify VendorOrder state. |

## 2. Current code facts (all **[code]**, `main` @ `7f0eadc…`)

- `Mission` (`logistics/missions/models.py`): `reference` UUID unique, `idempotency_key` CharField(128) **globally unique**, `state`, `created_at`. **No actor field.** Manager blocks `update/delete/bulk_create/bulk_update`; `save()` blocks identity change; `delete()` raises.
- `create_mission_with_manifest(*, idempotency_key, shipment_references)` (`logistics/missions/services.py`) is `@transaction.atomic`. Steps: validate key (strip, 1..128) and unique non-empty refs → look up `Mission` by global key → `Shipment.objects.select_for_update().filter(reference__in=refs)` **with no `order_by`** → unknown reference raises `ValidationError` → build snapshot using `source_authorization_ref` (the string column, not the UUID column) → replay compare or `ValidationError("Idempotency key reused…")` → `assert_shipment_not_revoked` per Shipment → active-Mission conflict check (`ValidationError`) → inner `transaction.atomic()` creating Mission, `MissionManifestRevision` (rev 1, sealed) and `MissionManifestItem`s → `IntegrityError` handler replays the winner.
- It has **no production caller** (`logistics/integrations/consumer.py` only mentions it in a docstring); direct callers are tests: `test_missions.py` (14 refs), `test_assignment_closure.py`, `test_courier_custody_handoff.py`, `test_dispatch.py`, `test_log855_lock_concurrency.py`, `test_pickup.py`, and `orders/tests.py`. It performs **no** single-Store check and **no** readiness check.
- `Shipment` (`logistics/shipments/models.py`): `source_authorization_uuid_ref` UUID unique; `source_authorization_ref` CharField unique; `source_vendor_order_ref`, `source_order_ref`, `source_store_ref` (CharField 64), `source_generation`, `source_snapshot` JSON, `source_snapshot_sha256`; immutable field list defined.
- Migration graph: latest Logistics migration is **`0015_courier_custody_database_guards.py`** (depends on `0014_courier_custody_handoff`); next number would be `0016`. Existing migrations `0005`, `0006`, `0010` use `migrations.swappable_dependency(settings.AUTH_USER_MODEL)`; `AUTH_USER_MODEL = 'accounts.User'` (`FreshMarket/settings.py`). `ATOMIC_REQUESTS` is **not** set.
- Audit pattern to follow: `LogisticsOperationsRecoveryAudit` (`logistics/operations/models.py`): `actor` FK `PROTECT` to `AUTH_USER_MODEL`, `actor_role` CharField(32) snapshot, scalar references, immutable-field list checked in `save()`, `delete()` raises, QuerySet raising on `update/delete/bulk_create/bulk_update`.
- Model registration: `logistics/models.py` is an explicit import facade; every model module is imported there.
- No database trigger enforces immutability for Mission or the audit models in current source **[code]** (guards are Django-layer; `0015` adds database guards for Courier custody only — not extended here).

## 3. Proposed schema (**[proposal]**, not authorized)

All models are Logistics-owned, in the existing `logistics` app. No cross-domain ORM foreign key is introduced: Stores/Orders identities are scalar strings/UUIDs. FKs exist only to Accounts' swappable user model, to `Mission` and to `Shipment` (all already Logistics/Accounts-permitted: Logistics already FKs `AUTH_USER_MODEL`).

### 3.1 `MissionPlanningRecord` (decision level)

| Field | Type | Notes |
|---|---|---|
| `reference` | UUID, unique, `default=uuid4`, not editable | Public stable identity. |
| `actor` | FK `AUTH_USER_MODEL`, `PROTECT`, `related_name="logistics_mission_planning_records"` | Matches `LogisticsOperationsRecoveryAudit.actor`. |
| `actor_role` | CharField(32) | Role snapshot at decision time, read under the A0-U/A0-M locks (values of `LogisticsOperationsMembership.Role`; no new role invented here). |
| `outcome` | CharField(24): `CREATED` / `REJECTED_AMBIGUOUS` | Closed set; other business rejections are never recorded here (§5.2). |
| `mission` | OneToOne `Mission`, `PROTECT`, `null=True`, `related_name="planning_record"` | OneToOne gives "one record per Mission" via a unique index; PostgreSQL permits many NULLs, so it does not limit rejected rows. |
| `store_ref` | CharField(64), `null=True` | Per D-8/LOG-931, NULL for every `REJECTED_AMBIGUOUS` record and NOT NULL for `CREATED`. |
| `store_eligibility_evaluation` | CharField(24): `NOT_EVALUATED` / `EVALUATED_POSITIVE` | LOG-941-D1; decision-level state of the Store eligibility read. |
| `store_eligibility_store_ref` | CharField(64), nullable by state | Canonical Store input to the actual positive eligibility observation; separate from D-8 `store_ref`. |
| `store_eligibility_result_code` | bounded opaque code, nullable by state | Exact Store-owned positive result code. |
| `store_eligibility_basis_code` | bounded opaque code, nullable by state | Stable Store-owned basis code. |
| `store_eligibility_contract_version` | bounded opaque version, nullable by state | Version defining result/basis semantics. |
| `store_eligibility_observed_at` | DateTime, nullable by state | Logistics observation time. |
| `request_correlation` | UUID, **unique** | Supplied by the orchestration entry (one per invocation); two invocations never share a value; a rejected attempt is never overwritten. |
| `request_fingerprint` | CharField(64) | SHA-256 of canonical JSON `{"schema":"pinmarket.logistics.mission-planning-request/v1","shipment_references":[ordered refs]}`. Excludes actor and key (they are columns). Order-sensitive. |
| `client_idempotency_key` | CharField(128) | Operator client key (strip, 1..128, same rule as the service). Stored on rejected rows for diagnostics but **not reserved** by them. |
| `rejection_reason_code` | CharField(64), `null=True` | Stable catalog code (§5.3); `NULL` for `CREATED`. |
| `created_at` | DateTime `auto_now_add` | |

Constraints:
- LOG-941-D1: `NOT_EVALUATED` ⇒ all five eligibility observation fields NULL; `EVALUATED_POSITIVE` ⇒ all five non-NULL; `CREATED` requires `EVALUATED_POSITIVE` and the eligibility Store ref equals `store_ref`. A `REJECTED_AMBIGUOUS` row may preserve a positive observation already received before the ambiguity, while `store_ref` remains NULL under D-8.
- `CheckConstraint log_mpr_outcome_shape`: `(outcome='CREATED' AND mission IS NOT NULL AND rejection_reason_code IS NULL) OR (outcome='REJECTED_AMBIGUOUS' AND mission IS NULL AND rejection_reason_code IS NOT NULL)`.
- `UniqueConstraint(actor, client_idempotency_key, condition=Q(outcome='CREATED'))` — only successful decisions reserve the key.
- `UniqueConstraint(request_correlation)`.
- `OneToOne(mission)` unique index (one successful record per Mission); exact replay creates no second record.
- Indexes (proposed, to be confirmed in the physical design): `(actor, created_at)`, `(outcome, created_at)`, `(store_ref, created_at)`.
- Optional check `request_fingerprint` length = 64 and non-empty key (open, Q-10).

### 3.2 `MissionPlanningEvidence` (one row per resolved Shipment)

| Field | Type | Notes |
|---|---|---|
| `planning_record` | FK `MissionPlanningRecord`, `PROTECT`, `related_name="evidence"` | |
| `shipment` | FK `Shipment`, `PROTECT`, `related_name="mission_planning_evidence"` | Only Shipments that **resolved** from the requested references. Unresolved references create no row (ordinary input error, §5.2). |
| `position` | PositiveInteger ≥ 1 | Position in the requested manifest. |
| `shipment_reference` | UUID | |
| `shipment_authorization_uuid_ref` | UUID | Shipment's own `source_authorization_uuid_ref` (O-05 identity). |
| `shipment_vendor_order_ref` | CharField(64) | Shipment's own `source_vendor_order_ref`. |
| `shipment_store_ref` | CharField(64) | Shipment's **own** immutable `source_store_ref`. Never replaced by a Stores value. |
| `generation` | PositiveInteger ≥ 1 | Shipment's `source_generation`; sent to the port as `expected_generation`. |
| `shipment_source_snapshot_sha256` | CharField(64) | Shipment's `source_snapshot_sha256` only; the snapshot itself is **not** copied. |
| `readiness_evaluation` | CharField(**40**) *(supersedes the earlier `CharField(24)`, too short for `AFFECTED_BY_SOURCE_INCONSISTENCY`, which is 32 characters)*: `EVALUATED`, `NOT_EVALUATED`, `AFFECTED_BY_SOURCE_INCONSISTENCY` | Distinguishes real results from missing ones (§3.3). The name deliberately refers to source-data **inconsistency** (`ReadinessSourceInconsistent`, auditable), never to infrastructure unavailability (`ReadinessSourceUnavailable`, not an O-10 case and never recorded as evidence). *(Supersedes the earlier name `AFFECTED_BY_SOURCE_FAILURE`.)* |
| `readiness_outcome` | CharField(32), `null=True` | One of the six port outcomes; `NULL` unless `EVALUATED`. |
| `readiness_revision` | PositiveInteger, `null=True` | From the port result only. |
| `readiness_recorded_at` | DateTime, `null=True` | From the port result only (audit metadata, U-6). |
| `verified_readiness_store_ref` | CharField(64), `null=True` | Set **only** when the port returned a `store_ref` after identity validation succeeded (`READY`, `NOT_READY`, `NOT_RECORDED`, `AUTHORIZATION_NOT_ACTIVE` per LOG-929). `NULL` for `UNKNOWN_AUTHORIZATION`, `IDENTITY_MISMATCH` and any non-evaluated row. |
| `diagnostic_code` | CharField(64), blank | Stable catalog code only (§5.3 / the port's stable reason code). No free text, no values. |
| `mismatch_fields` | JSONField, default `[]` | Bounded JSON array of **allowed field names** from a closed list (`authorization_uuid_ref`, `vendor_order_ref`, `store_ref`, `generation`, matching the LOG-929 `mismatch` field names). Constraints (proposed): must be a JSON array; at most 4 entries; each entry from the closed list; no duplicates — validated in `save()`, with a database `CheckConstraint` on `jsonb_typeof = 'array'` to be confirmed in the physical design. Never values, free text, exception messages or customer data. *(Supersedes the earlier single `diagnostic_code` field that also held field names.)* |
| `created_at` | DateTime `auto_now_add` | |

Constraints:
- `UniqueConstraint(planning_record, shipment)`; `UniqueConstraint(planning_record, position)`.
- `CheckConstraint`: `position >= 1`, `generation >= 1`.
- `CheckConstraint` shape: `readiness_evaluation='EVALUATED'` ⇒ `readiness_outcome IS NOT NULL`; otherwise `readiness_outcome`, `readiness_revision`, `readiness_recorded_at`, `verified_readiness_store_ref` are all `NULL`.
- Index `(shipment, created_at)` for per-Shipment history.

### 3.3 Batch-level inconsistency — no fabricated readiness
`ReadinessSourceInconsistent` aborts the whole port batch (LOG-929 §8) and carries authorization UUIDs plus a reason code, no row values. Mapping for the rejected record:
- Shipments whose authorization UUID appears in the exception → `readiness_evaluation=AFFECTED_BY_SOURCE_INCONSISTENCY`, `diagnostic_code` = the port reason code (`mismatch_fields` empty unless the port supplies field names).
- All other Shipments of the batch → `NOT_EVALUATED` (no per-Shipment result exists; none is invented, even if some would have been `READY`).
- No `readiness_outcome`, revision, `recorded_at` or verified Store ref is written for either group; no readiness outcome is fabricated.
- `ReadinessSourceUnavailable` is a different class: infrastructure failure, whole transaction rolls back, **no** rejection record and no evidence rows are written (§5.2).

### 3.4 Content exclusions
Evidence and record rows contain **no** customer data, addresses, recipient details, phone numbers, full `source_snapshot`, raw exception text, SQL text or stack traces. Only scalar references, hashes, enums, timestamps and stable codes.

## 4. Relationship summary

```
Accounts User (AUTH_USER_MODEL) ◄─PROTECT─ MissionPlanningRecord ─PROTECT(1:1, nullable)─► Mission
                                              ▲ PROTECT
                                  MissionPlanningEvidence ─PROTECT─► Shipment
Stores/Orders: scalar references only (store_ref, vendor_order_ref, authorization UUID).
```
`Mission`, `MissionManifestRevision`, `MissionManifestItem` are unchanged. No FK from the existing models to the new ones other than the reverse accessor of the OneToOne.

## 5. O-10 — rejection audit persistence design (**[proposal]**)

### 5.1 Persistence boundary

**LOG-934 / LOG-935 reconciliation (2026-12-16; owner-approved architecture target, not implemented):** the following sequence supersedes any earlier implication that C1 Mission creation occurs before the savepoint or that Shipment locks are first acquired inside it.

1. **Outermost transaction:** the future WP-D orchestration service owns the transaction and establishes PostgreSQL `READ COMMITTED` before its first query, under D-12. The view must not wrap the operation in an enclosing transaction.
2. **A0-U → A0-M:** lock/refresh the actor User and validate active state; for privileged Operations authority, lock the applicable Membership rows in deterministic order and revalidate role/permission.
3. **Preliminary replay-key lookup (D-18, owner-approved):** after A0-U/A0-M, look up a candidate CREATED Planning Record by the locked actor and client key. This is actor-scoped and does not return a replay yet. The legacy global Mission key lookup remains exclusively part of the unchanged direct-call contract; WP-D does not use it as the client-key namespace.
4. **B:** resolve the complete requested Shipment set, lock exactly that set in ascending Shipment PK order, and verify exact-set equality. Preserve requested manifest order separately in `position`. These locks are acquired **before** the savepoint. If step 3 found a candidate CREATED Planning Record, now verify its versioned request fingerprint and exact ordered manifest snapshot/digest against the candidate Mission's sealed revision. Return the existing Mission only on an exact match; a changed request is an ordinary idempotency conflict. Do not run new-creation admission checks or write a second audit record for an exact replay.
5. **Nested savepoint:** enclose explicit admission/readiness checks, SI-2/SI-3 and C1 Mission/Manifest creation. The existing `create_mission_with_manifest` helper currently has `@transaction.atomic`; in the WP-D operation it must be a nested savepoint and its unordered Shipment query may only re-lock rows already held in B. WP-D must verify this; the helper must not become an alternate transaction owner.
6. Admission code collects evidence into **in-memory values** as it reads (resolved Shipment identities and Port results). These values survive savepoint rollback.
7. Only the dedicated ambiguity exception (e.g. `AmbiguousPlanningData(reason_code, affected_authorization_uuids)`) raised by explicit admission code is caught **outside** the savepoint, after rollback. The orchestration never catches `ValidationError`, `IntegrityError` or `Exception` to decide ambiguity.
8. On that ambiguity path, A0-U, A0-M and B remain held. In the still-open outer transaction, write the rejected `MissionPlanningRecord` and Evidence from captured in-memory values; do not re-read mutable source state to reconstruct the rejected attempt.
9. Return a structured `PlanningRejection` result so the outer transaction exits normally and commits the audit rows. Only after commit may the HTTP layer map the result to the O-06 response (HTTP 409). Do not raise a DRF `APIException` inside the transaction to represent a successfully persisted rejection.
10. Success writes the CREATED record and Evidence in the outer transaction and commits. Infrastructure/unavailable-readiness errors, unclassified integrity failures, unexpected errors and commit failures abort the outer transaction and must not be converted into audited ambiguity.

**Lock-retention invariant:** A0-U, A0-M and B are acquired before the savepoint and remain held after its rollback. C1 rows created inside the savepoint are rolled back. The Planning Record and Evidence rejection rows are then inserted in the still-open outer transaction and become durable only if its commit succeeds. Migration 0016's actual FK DDL and deferred-constraint behavior must be inspected; no deadlock-freedom is inferred from this arrangement.

**Current-state qualification:** this is target design only. The existing Mission helper's nested atomic block and unordered Shipment re-lock query, and the absence of implemented A0-U, are not represented as already fixed. WP-D must reconcile them.

### 5.2 Classification
| Case | O-10 audited? | Reason |
|---|---|---|
| Port `UNKNOWN_AUTHORIZATION` | **Yes** | Logistics holds a Shipment whose Authorization the owning domain does not know: cross-domain data is inconsistent. |
| Port `IDENTITY_MISMATCH` | **Yes** | Shipment's immutable refs disagree with Stores/Orders-owned identity. |
| `ReadinessSourceInconsistent` | **Yes** | Stores' own data inconsistent (LOG-929 §8, ambiguous-data case). |
| Independently verified Shipment snapshot inconsistency (SI-2/SI-3, §5.4; proposed, subject to physical-design confirmation) | **Yes** | Logistics-owned immutable data contradicts itself. A mere `source_authorization_ref` / `source_authorization_uuid_ref` difference is **not** such a case. |
| Port `NOT_READY` | No | Valid business state; ordinary rejection. |
| Port `NOT_RECORDED` | No | Valid business state. |
| Port `AUTHORIZATION_NOT_ACTIVE` | No | Orders lifecycle outcome (U-1), not ambiguity. |
| `ReadinessSourceUnavailable` | No | Infrastructure failure, not an O-10 case → 503, whole transaction rolls back, nothing recorded; never converted (clarification B). |
| Ordinary invalid input (empty/duplicate refs, bad key, unknown Shipment reference, bad UUID) | No | Request error. |
| Shipments from more than one Store | No | Consistent data violating a rule; deterministic client error. |
| Store inactive / VendorOrder state rejection (WP-D checks) | No | Clear owning-domain rejection. |
| Active Mission conflict, Custody conflict, revoked Shipment | No | Existing business conflicts. |
| Idempotency key reuse with a different manifest | No | Client error. |

### 5.3 Stable reason-code catalog (**[proposal]**; internal, not HTTP codes)
`READINESS_UNKNOWN_AUTHORIZATION`, `READINESS_IDENTITY_MISMATCH`, `READINESS_SOURCE_INCONSISTENT`, `SHIPMENT_SOURCE_IDENTITY_INCONSISTENT`. Port mismatch field names are stored on evidence rows only. Adding a code requires an architect-approved catalog change; unknown codes are rejected at write time.

### 5.4 "Independently verified Shipment inconsistency" — defined narrowly (**[proposal]**, corrected)
A case qualifies only if a deterministic check on Logistics-owned immutable data fails. Exact SI-2/SI-3 admission behaviour is **proposed and subject to physical-design confirmation**; the classification is **not** widened to generic `ValidationError` handling and no mismatch is "fixed".

**Removed (superseded) — former SI-1.** The earlier proposal to compare `str(source_authorization_uuid_ref)` with `source_authorization_ref` is **withdrawn and must not be implemented or listed as an integrity check**. The two columns belong to different identity namespaces: `source_authorization_uuid_ref` is the stable UUID identity of the Orders Authorization (O-05); `source_authorization_ref` is, per the Shipment model's own comment, a *legacy Orders integer-PK string retained for existing custody/source compatibility* **[code: `logistics/shipments/models.py`]**. Their values are not expected to match, and a mismatch is **never** evidence of corrupted Shipment identity.

**SI-2 — snapshot hash.** SHA-256 of the canonical serialization of `source_snapshot` (the same `_canonical_snapshot` bytes used by `resolve_or_create_shipment` **[code]**) differs from the stored `source_snapshot_sha256`. Possible integrity check.

**SI-3 — snapshot identity versus Shipment columns, using only the fields that exist.** The `pinmarket.vendor-order-fulfillment/v1` snapshot carries `order.id`, `vendor_order.id`, `vendor_order.store_id` and `store.id`, and `resolve_or_create_shipment` already enforces at creation **[code: `logistics/shipments/services.py` lines ~181–184]**:
- `order.id == source_order_ref`
- `vendor_order.id == source_vendor_order_ref`
- `vendor_order.store_id == source_store_ref`
- `store.id == source_store_ref`

SI-3 is exactly a re-check of these four equalities between the stored `source_snapshot` and the immutable Shipment columns. **Nothing more:** the current source does not show the Authorization UUID or the legacy Authorization PK being represented in the snapshot (the service takes them as separate parameters and does not compare them with snapshot content), so SI-3 makes no claim about them.

No other heuristics. Cross-domain identity (Authorization UUID, VendorOrder, Store, generation) is checked only through the Read Port (`UNKNOWN_AUTHORIZATION` / `IDENTITY_MISMATCH`), not by Logistics-internal guesswork.

### 5.5 Key reservation and retries
Rejected rows are outside the conditional unique index, so a corrected retry with the same actor and key succeeds. Each invocation uses a fresh `request_correlation`; repeated rejections produce repeated immutable rows. A rejected row never reserves, shadows or overwrites anything.

### 5.6 Failure modes
- Outer commit fails → rejection row lost with it; the HTTP layer returns 503 and must **not** claim the rejection was recorded. Audit is durable only once committed (explicit limitation).
- Audit INSERT fails (e.g. correlation collision, FK) → outer rollback, 503; nothing persisted; fail closed.
- Unclassified exception → propagates; whole outer transaction rolls back; nothing recorded.
- Scope limit: no review status, assignment, comment, resolution field or queue. Review is by reading immutable rows.

## 6. Append-only, retention and limits

- **PROTECT:** actor, mission, shipment (and record→evidence). Deleting an actor/Mission/Shipment that has audit history is blocked by Django's `PROTECT` **at the ORM layer** (Python collector); raw SQL delete is not stopped by `PROTECT`, although the database FK constraint itself would still reject deleting a referenced row. [Django behaviour; not executed here.]
- **Django-layer immutability** following `LogisticsOperationsRecoveryAudit`: a QuerySet that raises on `update`, `delete`, `bulk_update` and (for evidence) `bulk_create` unless a vetted service path is used; `save()` compares an immutable-field tuple for existing rows; `delete()` raises. Evidence rows are written through the service after the record exists, in ascending Shipment PK order (§8).
- **Stated limitation:** this stage's protection is **Django-layer only**. It is not database-level immutability: `QuerySet.raw`, `connection.cursor()`, `_base_manager`, admin/ORM bypass and direct SQL can modify rows. A PostgreSQL `BEFORE UPDATE OR DELETE` trigger (as a separate guard migration, comparable to `0015` for custody) would add DB-level enforcement; it is **not** proposed as part of the first slice and is listed as decision Q-4. Nothing here claims DB immutability.
- **Retention:** rows are retained indefinitely by default (no TTL, no purge job, no archival in this design). Any retention window or archival needs an architect decision (Q-5) and would conflict with PROTECT and immutability unless a separate controlled mechanism is designed.
- **Historical traceability:** record + evidence preserve who decided, with which role, which Shipments in which order, with which readiness evidence and revision, and why a rejection occurred, without copying customer data. Because the Store/Orders data are scalar references, history stays readable after those domains change.

## 7. O-08 — actor-scoped idempotency compatibility analysis

### 7.1 Existing behaviour **[code]**
Global unique `Mission.idempotency_key`; the service replays any same-key Mission regardless of caller and compares only the manifest; replay does no revocation recheck; no actor is recorded; no production caller. Tests call it directly with arbitrary string keys.

### 7.2 Owner-approved operator target (D-18; design only, not implemented)
1. Operator key stored in `MissionPlanningRecord.client_idempotency_key`, scoped by `actor`.
2. Conditional unique `(actor, client_idempotency_key)` where `outcome='CREATED'`.
3. Rejected rows do not reserve it.
4. `Mission.idempotency_key` and its global unique constraint stay as they are.
5. The orchestration calls the existing service with a **generated internal key** (e.g. `"op-plan-" + uuid4().hex`, 40 chars ≤ 128), never the client key.
6. Exact actor + key + fingerprint replay → returns the existing Mission and `MissionPlanningRecord`; writes nothing (no "replayed" row, no second `CREATED`).
7. Same actor + key, different ordered manifest (fingerprint differs) → ordinary rejection, not O-10, nothing recorded.
8. Different actors may use the same client key independently.
9. A legacy Mission without a Planning Record is never matched by the operator key lookup and never attributed to an actor; it keeps its own global key semantics.

### 7.3 Analysis
| Topic | Finding |
|---|---|
| Legacy-key collision | Existing Missions' keys are arbitrary strings chosen by callers/tests. A generated `op-plan-<uuid4 hex>` collides only with a key literally equal to it; probability negligible. The service's `IntegrityError` winner-replay path would then replay a stranger's Mission; so the orchestration must also treat "service returned `created=False`" as an internal error (fail closed), not a replay. **[inference]** |
| Concurrent same-actor/same-key | A0-U/A0-M serialize per actor (lock on the actor User/Membership rows) so the second request waits and then finds the committed `CREATED` record. The conditional unique index is the backstop; an `IntegrityError` on it is handled inside a savepoint, then the existing record is re-read and compared. **[inference; not runtime-proven]** |
| Concurrent different-actor, same Shipments | Serialize on Shipment locks (B); the loser sees an active Mission and gets the ordinary conflict (not audited). |
| Transaction boundaries | Candidate lookup by `(actor, key)` happens after A0 and before B; it does not return yet. B is then resolved and locked in ascending PK order; exact ordered snapshot/digest verification occurs after B, as required by D-15. An exact replay returns without new admission or writes, but only after these Shipment locks and verification. Actor authority is rechecked in A0. The existing direct-call helper's replay semantics remain unchanged. |
| Migration compatibility | Purely additive tables. No change to `Mission`; no data rewrite; no backfill. Existing global key stays valid for direct callers. |
| Direct service callers | Unchanged: signature, global-key replay and `ValidationError`s untouched; tests need no change. Direct callers bypass Planning Records, which means a Mission may exist with no record — by design for legacy/test paths; operational visibility then depends on the entry point (Q-1). |
| Residual global-key coupling | Because the Mission key remains globally unique, a third-party caller reusing an internal key is the only possible cross-actor interaction; internal keys are never exposed to clients. |

### 7.4 Remaining design questions
Whether direct service calls must eventually be forbidden or flagged (Q-1); the fingerprint definition (order-sensitive, actor-independent) (Q-2); whether an exact replay by a now-deactivated actor is allowed (A0 recheck would fail it — no replay) (Q-3). D-18 resolves the actor-scoped key namespace and two-phase replay lookup; it does not close these separate questions.

## 8. Transaction and lock-order analysis (**[inference]** — not a proven graph; final reconciliation is WP-D)

Orchestration order: `A0-U → A0-M → [replay lookup] → B (Shipments ascending PK) → C1 (Mission) …` per O-03.

1. **Existing service risk [code]:** `Shipment.objects.select_for_update().filter(reference__in=refs)` has no `order_by`; PostgreSQL does not guarantee ascending-PK acquisition. WP-D must either lock in ascending PK before calling the service or change the service under a separately approved package. This design does not change it.
2. **Savepoint rollback lock retention [PG-doc]:** row locks acquired inside a rolled-back subtransaction are released. However, D-15 acquires B (the complete Shipment set in ascending PK order) before entering the savepoint. Therefore A0-U, A0-M and B locks acquired in the outer transaction remain held after an ambiguous savepoint rollback; C1 rows created inside the savepoint are rolled back. The rejection record is written while A0 and B remain held.
3. **FK checks of the new rows [PG-doc]:** inserting a row with an FK takes `FOR KEY SHARE` on the referenced row; this conflicts only with `FOR UPDATE`.
   - `actor` FK: the outer transaction already holds the A0-U lock on that User row; the own-held stronger lock makes the check non-waiting. The design **requires** that the actor's User row be locked (not only the Membership) before any audit insert; if A0-U locks only Membership, a late `KEY SHARE` on User would be a new, reverse-phase edge. WP-D must confirm.
   - `shipment` FK on Evidence rows: B locks are already held outside the savepoint and remain held on both success and ambiguity paths. Insert Evidence in ascending Shipment PK order for deterministic write order while preserving request order in `position`.
   - `mission` FK: the Mission is created in the same transaction — no external wait.
4. **Unique/conditional index waits:** two concurrent inserts of `CREATED` for the same `(actor, key)` would wait on each other at the unique index; per-actor A0 serialization should make this unreachable, but the index wait is a distinct wait edge that WP-D's graph must include.
5. **Different-actor concurrency:** no shared row except Shipments (B) and the Mission rows; audit inserts create new rows only, so no new shared-row edge is introduced by the audit tables themselves **[inference]**.
6. **Read Port:** non-locking; adds no lock edge (LOG-929, source inference). Its results are collected in memory.
7. **Commit failure:** deferred FK constraints are checked at commit; a failure there aborts the whole outer transaction (success and rejection alike), reported as 503.
8. **Not claimed:** deadlock freedom or runtime behaviour. D-12 READ COMMITTED is owner-approved for the WP-D orchestration transaction; it is not runtime-qualified here. D-18 replay and unique-index race behavior also remain unproven until focused PostgreSQL qualification. An adversarial two-transaction test specification (same-actor same-key; different actors same Shipments; rejection path vs concurrent Shipment `FOR UPDATE`) is deferred to WP-D.

## 9. Model location and migration plan (**not created here**)

- **Location:** new module `logistics/missions/planning_models.py` (pattern: `dispatch_models.py` sits beside `models.py`), imported in the `logistics/models.py` facade (`from logistics.missions.planning_models import MissionPlanningRecord, MissionPlanningEvidence  # noqa: F401`). Same Django app; no new app.
- **Migration:** next number is **`0016`** (verified latest `0015_courier_custody_database_guards.py`). Dependencies: `("logistics", "0015_courier_custody_database_guards")` and `migrations.swappable_dependency(settings.AUTH_USER_MODEL)` (same pattern as `0005`/`0006`/`0010`). Contents: `CreateModel` ×2, constraints, indexes. Any trigger would be a separate later migration (Q-4).
- **Backfill:** **none.** Existing Missions stay valid with `planning_record` absent. No historical Mission is assigned an invented Planning Record or actor; no data migration.
- **Reverse-migration risk:** the migration is additive, but once any Planning Record or Evidence row exists, reversing it drops both tables and **destroys audit evidence**. Such a reverse is **not** an ordinary safe rollback. It requires separate explicit owner authorization and a preservation plan (export/retention of the rows) before it may be executed. A reverse on empty tables (immediately after first deploy, before any record is written) is the only case without evidence loss.
- Migration drift check and PostgreSQL migration test are implementation-package requirements and are **not** run here.

## 10. Scope boundaries respected
No change to Orders, Stores, Accounts, membership policy, Pickup, Custody, Handoff, Offer; no Store/VendorOrder FK; no Read Port or Store eligibility source-contract implementation; no eligibility-policy change; no new app; no case-management; O-09, O-12, WP-D, WP-E untouched. LOG-941-D1 is a Logistics persistence design only.

## 11. Acceptance criteria for a future, separately authorized WP-C implementation (**[proposal]**)
1. Two models and one additive migration `0016`, nothing else changed.
2. Constraint behaviour: outcome-shape check, conditional unique key, correlation unique, OneToOne mission, evidence uniqueness/shape — each tested at database level on PostgreSQL.
3. Immutability tests for both models (update, delete, bulk ops) at the Django layer, with the stated limitation recorded.
4. No existing Mission behaviour changes; existing Mission tests unaffected.
5. No customer/snapshot data in any audit field (field-list test).
6. Migration drift check clean.

## 12. Open questions requiring architect approval
| # | Question | Recommendation |
|---|---|---|
| Q-1 | Is a Mission without a Planning Record acceptable permanently (direct service callers), or should direct calls later be restricted? | Accept for now; revisit in WP-D. |
| Q-2 | Fingerprint definition: order-sensitive, actor-independent, key excluded. | As proposed. |
| Q-3 | Exact replay by an actor who is no longer authorized. | Deny (A0 recheck). |
| Q-4 | PostgreSQL trigger for DB-level immutability — now, later, or never? | Later, separate decision. |
| Q-5 | Retention/archival policy. | Retain indefinitely for now. |
| Q-6 | Final SI-2/SI-3 admission behaviour (SI-1 withdrawn; SI-3 limited to the four existing snapshot equalities). | Confirm in the physical design. |
| Q-7 | `store_ref` semantics on rejected rows (null unless a single Store is established and unaffected). | As proposed. |
| Q-8 | Whether the A0-U lock covers the actor's User row (needed for the actor FK check). | Verify in WP-D. |
| Q-9 | Who writes the generated internal Mission key and the guard against the service's replay path. | Orchestration; fail closed on `created=False`. |
| Q-10 | Extra length/non-empty check constraints. | Add in physical design. |
| Q-11 | HTTP code for an audited ambiguity rejection (O-06 mapping). | WP-D. |
| Q-12 | Store eligibility positive result/basis persistence location. | **RESOLVED by LOG-941-D1:** one observation on MissionPlanningRecord, never duplicated per Shipment; D-8 preserved. |

## 13. Current implementation status
Nothing in this document is implemented: no models, no migration, no service, no route. `Mission`, `create_mission_with_manifest` and `Shipment` are unchanged. WP-C implementation is not authorized; WP-D/WP-E not started.

## 14. Verification record
Documentation only. No code, migration, SQL, test, Django command, CI, GitHub Actions workflow or deployment was run or changed. Evidence is source reading of `main` @ `7f0eadc…` and documented PostgreSQL semantics (not executed here).


**Current design reconciliation (2026-12-19):** LOG-941-D1 is the owner-approved authority for Store eligibility observation persistence and supersedes any earlier open question about whether the basis belongs in `MissionPlanningEvidence`. The approved location is `MissionPlanningRecord`; D-8 remains unchanged. See [LOG-941](LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md) and the consolidated physical design in LOG-931.
