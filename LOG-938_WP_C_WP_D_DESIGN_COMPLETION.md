# LOG-938 — WP-C / WP-D design completion (consolidated execution design)

Date: 2026-12-17
Base: `main` @ `5f71930b04ebfe5956c6013b39c13675130789a8`
Branch: `cloud/log-938-wpc-wpd-design-completion`
Revision: **R7 (LOG-938-R7, LOG-941 Store eligibility evidence decision recorded and reconciled, 2026-12-19)** on top of **R4 (AR-1..AR-3 owner decisions, 2026-12-19)**, **R3 (R-1 resolved and readiness gates separated, 2026-12-18)**, **R2 (owner decisions, 2026-12-18)** and **R1 (architecture-review corrections, 2026-12-17)** — see §13 (revision log), §14 (R2 owner decisions), §15 (R-1 and gate definitions), §16 (R4 owner decisions), §17 (PO-1), §18 (PO-2) and §19 (LOG-941-D1). R7 records the owner-approved Store eligibility observation persistence decision and reconciles current schema/status references; no existing admission policy or transaction boundary is changed.
Nature: **documentation only.** No application code, model, migration, SQL, setting, test, CI run, workflow, Django command or runtime operation was changed or executed.

> **This document is not an implementation authorization.** Physical Design Freeze = **NO**. Global Implementation Authorization = **NO-GO**. WP-C implementation is **not authorized**. WP-D and WP-E are **not started**. Implementation progress remains **40%**; design work does not increase it.

## 0. Evidence labels and conventions

| Label | Meaning |
|---|---|
| **[code@HEAD]** | Read **directly** from the repository file at the base commit `5f71930…` (re-read in R1). Source of truth for current implementation. |
| **[cited: doc]** | Taken from a recorded audit/design document (named) and **not independently re-derived** at this commit. |
| **[decision]** | Owner-approved decision recorded in `LOGISTICS_DECISION_LOG.md` (D-1..D-18) or the approved O/U items. Not changed here. |
| **[proposal]** | Design proposed by this document; needs architect review and, where marked, a Product Owner / architect decision. |
| **[unqualified]** | A mechanism that is plausible but has not been proven on Django 6.1.3 / psycopg 3.3.8 / PostgreSQL (CI image `postgis/postgis:18-3.6`). It must pass a qualification gate (§9) before Physical Design Freeze. |

Nothing in this document claims that a deadlock exists, that the proposed order is deadlock-free, how a constraint behaves in PostgreSQL beyond documented semantics, or that any behaviour has been observed at runtime. Those are qualification-gate outputs.

**Discrepancy in the work order.** The instruction lists `LOG-930_WP_C_READINESS_AND_DECISION_RECONCILIATION.md`. That file does not exist on `main`. The existing document is `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md`; it was used. No other document was substituted.

---

## 1. Current Source Baseline

Each row is labelled; **[code@HEAD]** = read directly at `5f71930…`, **[cited: …]** = recorded earlier, not re-derived. (R1 relabelled the former blanket “[code]”.) Blob SHAs: `logistics/missions/services.py` `fe570b04…`, `logistics/missions/models.py` `f75bc809…`, `logistics/shipments/services.py` `588dc54e…`, `logistics/operations/models.py` `b815145e…`, `logistics/operations/services.py` `516fc2de…`. (LOG-937 §2 table lists the same sources; this re-hash was done only to confirm the files were read at this commit.)

| # | Fact | Where |
|---|---|---|
| B-1 | `create_mission_with_manifest(*, idempotency_key, shipment_references)` is decorated `@transaction.atomic`; it has no actor parameter and no authorization check. | **[code@HEAD]** `logistics/missions/services.py` |
| B-2 | It validates the key (strip, 1..128) and the refs (non-empty, unique), looks up `Mission.objects.filter(idempotency_key=key).first()` **before** locking Shipments, then runs `Shipment.objects.select_for_update().filter(reference__in=refs)` with **no explicit `order_by`**. R3 addition **[code@HEAD]**: `Shipment.Meta.ordering = ["created_at", "pk"]` (`logistics/shipments/models.py:44`), so the queryset is implicitly ordered by `(created_at, pk)`, **not** by `pk` (the emitted SQL was not observed; `LOGISTICS_ARCHITECTURE.md` ≈3314 states the same). The lock order is therefore implicit and differs from the canonical ascending-PK order. | same |
| B-3 | On a legacy replay it still acquires the Shipment row locks (the query above runs before `if old: return _replay(...)`), compares `manifest_sha256` and `manifest_snapshot`, and returns `created=False`. | same |
| B-4 | New creation: `assert_shipment_not_revoked` per Shipment (non-locking), active-state membership scan over `PREPARED/OFFERED/ASSIGNED` Missions with a custody-lineage exception, then a **nested** `transaction.atomic()` that creates `Mission(idempotency_key=key)`, `MissionManifestRevision(revision=1, …)`, items, and seals the revision. | same |
| B-5 | `except IntegrityError` wraps the whole nested block and catches **every** integrity error; on any one it re-queries the global key and returns `_replay(winner, …)` or raises a generic `ValidationError`. It does not identify which constraint failed. | same |
| B-6 | `Mission.idempotency_key` is `CharField(128, unique=True)`: globally unique, unnamed unique constraint (name auto-generated by Django/PostgreSQL; not verified here). `MissionManifestRevision` constraints are named `log_manifest_mission_rev_uniq`, `log_manifest_revision_positive`; items `log_manifest_shipment_uniq`, `log_manifest_position_uniq`, `log_manifest_position_positive`. | `logistics/missions/models.py`, migration `0002` |
| B-7 | Missions/Manifest models enforce immutability in Django `save()`; there is no database trigger for them. | models |
| B-8 | `has_permission(actor, permission)` is an **unlocked** read: `LogisticsOperationsMembership.objects.get(user_id=actor.pk)`. `LogisticsOperationsMembership.user` is `OneToOneField(AUTH_USER_MODEL, PROTECT)`; roles `LOGISTICS_ADMIN`, `DISPATCH_OPERATOR`, `DISPATCH_SUPERVISOR`, `LOGISTICS_AUDITOR`. No code locks the actor `User` row. | `logistics/operations/{models,services}.py` |
| B-9 | `Shipment` carries `source_authorization_uuid_ref` (unique), `source_authorization_ref` (unique), `source_vendor_order_ref`, `source_order_ref`, `source_store_ref` (CharField 64), `source_generation` (≥1), `source_snapshot_schema`, `source_snapshot` (JSON), `source_snapshot_sha256`. | `logistics/shipments/models.py` |
| B-10 | Migrations are **single-app**: `logistics/migrations/`, last file `0015_courier_custody_database_guards.py`. There is no `logistics/missions/migrations/`. Models are registered in `logistics/models.py`; app label `logistics`. | repo tree |
| B-11 | `DATABASES['default']` uses `django.contrib.gis.db.backends.postgis`, `OPTIONS={'options': '-c search_path=public'}`. `ATOMIC_REQUESTS`, `isolation_level` and `AUTOCOMMIT` are not set anywhere in non-migration Python. `DEFAULT_AUTO_FIELD` is not set in `settings.py` or `logistics/apps.py` (grep). | `FreshMarket/settings.py` |
| B-12 | **[code@HEAD]** (directory listings and grep at this commit) Not present: `logistics/missions/planning.py`, `planning_models.py`, `logistics/shipments/snapshot_serialization.py`, any Stores Readiness Read Port, migration `0016`. `_bytes` in missions/services and `_canonical_snapshot` / `_assert_json_value` in shipments/services are private. | repo tree ; callers of `create_mission_with_manifest` outside its own module are **tests only** (`orders/tests.py`), no production caller. Direct-call compatibility for those tests matters for §5. |
| B-13 | **[code@HEAD]** `stores/services.py` takes `User.objects.select_for_update()` at lines 321 and 375 and `select_for_update(no_key=True)` at 508 (grep). **[cited: LOG-936/LOG-895]** the surrounding lock *order* of those writers was not re-derived here. A0-U must be qualified against it, not assumed compatible. | grep + citation |

**Document facts (R1: re-read).** `LOGISTICS_ARCHITECTURE.md` (4148 lines) was **not read in full by R1** (superseded: the R3 partitioned full review is described in §15.1); R1 read the LOG-934 overlay (lines 30–44), the A0-U/A0-M/B phase table (2360–2378), the capability list (≈2272) with the statement “Mission planning must add explicit ordering” (≈2380), the `MISSION_PLAN_CREATE` crosswalk row (2384) and grepped for `A0-U`, `READ COMMITTED`, `savepoint`, `get_latest_store_readiness`. Those parts are consistent with D-14..D-17; no conflict found **in the parts read**. `logistics/shipments/services.py` `_assert_json_value`/`_canonical_snapshot` (lines 27–57) and `resolve_or_create_shipment` SI-2 use (≈127) were read directly **[code@HEAD]**. The approved state is in LOG-931 (WP-C physical design, D-1..D-13), LOG-934/LOG-935 (D-14..D-17, transaction model), LOG-937 (D-18, WP-D execution draft, gaps G-02..G-09). `LOGISTICS_ARCHITECTURE.md` is untouched and no conflict with it was found (see §10 R-1).

---

## 2. WP-C Physical Design

WP-C owns **persistence schema and migration only** (D-14). The authoritative field-level specification is LOG-931 §§3–8 as amended by LOG-941-D1; this section restates it as the consolidated target and ties every field/constraint to the decision that requires it. The Store eligibility observation fields are the sole additive schema-design decision in R7 and are traced to LOG-941; no implementation or physical freeze is implied.

### 2.1 `MissionPlanningRecord` — table `logistics_missionplanningrecord` **[decision + proposal]**

Module `logistics/missions/planning_models.py`, imported by the `logistics/models.py` facade (B-10).

| Field | Type / null / default | on_delete | Required by |
|---|---|---|---|
| `id` | project auto field (confirm at generation, B-11) | — | Django default |
| `reference` | `UUIDField(unique, default=uuid4, editable=False)` | — | public identity (LOG-930) |
| `actor` | `FK(AUTH_USER_MODEL)`, NOT NULL, `related_name="logistics_mission_planning_records"` | `PROTECT` | audit actor must survive; actor-scoped key (D-18); D-9 |
| `actor_role` | `CharField(32, choices=Role)`, NOT NULL | — | role snapshot at decision time (LOG-930) |
| `outcome` | `CharField(24)`: `CREATED` / `REJECTED_AMBIGUOUS` | — | O-10 audit; D-16 |
| `mission` | `OneToOneField(Mission, null=True, related_name="planning_record")` | `PROTECT` | CREATED ⇒ mission linked; D-1 (legacy Missions may have none) |
| `store_ref` | `CharField(64, null=True)` | — | D-8: NULL on every rejected record; NOT NULL on CREATED |
| `store_eligibility_evaluation` | `CharField(24)`: `NOT_EVALUATED` / `EVALUATED_POSITIVE` | — | LOG-941-D1: explicit observation state |
| `store_eligibility_store_ref` | `CharField(64, null=True)` | — | Canonical Store input to actual positive observation; separate from D-8 `store_ref` |
| `store_eligibility_result_code` | bounded `CharField`, nullable by state | — | Exact positive result code from Store contract; opaque to Logistics |
| `store_eligibility_basis_code` | bounded `CharField`, nullable by state | — | Stable Store-owned basis code |
| `store_eligibility_contract_version` | bounded `CharField`, nullable by state | — | Version defining result/basis semantics |
| `store_eligibility_observed_at` | `DateTimeField(null=True)` | — | Logistics observation time, not source evaluation time |
| `request_correlation` | `UUIDField(unique, editable=False)`, no default (caller supplies) | — | one per invocation |
| `request_fingerprint` | `CharField(64)`, lowercase hex | — | D-3 |
| `request_fingerprint_version` | `PositiveSmallIntegerField(default=1)` | — | D-3 |
| `client_idempotency_key` | `CharField(128)`, NOT NULL, service-stripped | — | D-18 |
| `rejection_reason_code` | `CharField(64, null=True)` | — | D-6 (six record codes) |
| `created_at` | `DateTimeField(auto_now_add)` | — | — |

No `updated_at`; rows are write-once (Django-layer immutability only, D-4). Role `choices` import `LogisticsOperationsMembership.Role` (same app; no cross-domain FK).

### 2.2 `MissionPlanningEvidence` — table `logistics_missionplanningevidence` **[decision + proposal]**

One row per **resolved** Shipment (unresolved references create no row).

| Field | Type / null | on_delete | Required by |
|---|---|---|---|
| `planning_record` | `FK(MissionPlanningRecord, related_name="evidence")` NOT NULL | `PROTECT` | audit integrity |
| `shipment` | `FK("logistics.Shipment", related_name="mission_planning_evidence")` NOT NULL | `PROTECT` | evidence must outlive deletion attempts |
| `position` | `PositiveIntegerField` ≥1 | — | manifest order (D-15 keeps request order separate from lock order) |
| `shipment_reference` | `UUIDField` | — | — |
| `shipment_authorization_uuid_ref` | `UUIDField` | — | Port is keyed by stable Authorization UUID (LOG-929) |
| `shipment_vendor_order_ref` | `CharField(64)` (not forced canonical) | — | D-11 |
| `shipment_store_ref` | `CharField(64)` | — | D-8 (Shipment’s own value) |
| `generation` | `PositiveIntegerField` ≥1 | — | — |
| `shipment_source_snapshot_sha256` | `CharField(64)` hex | — | SI-2 (hash only; no snapshot copy) |
| `readiness_evaluation` | `CharField(40)`: `EVALUATED` / `NOT_EVALUATED` / `AFFECTED_BY_SOURCE_INCONSISTENCY` | — | widened from 24 (see error history) |
| `readiness_outcome` | `CharField(32, null=True)`, six Port outcomes | — | LOG-929 |
| `readiness_revision` | `PositiveIntegerField(null=True)` ≥1 | — | LOG-929 |
| `readiness_recorded_at` | `DateTimeField(null=True)` | — | U-6 |
| `verified_readiness_store_ref` | `CharField(64, null=True)` canonical | — | verified-only (LOG-929 clarification A) |
| `diagnostic_code` | `CharField(64, blank, default="")` | — | D-6, Q-13 |
| `mismatch_vendor_order`, `mismatch_store`, `mismatch_generation` | `BooleanField(default=False)` | — | D-2 (Option C) |
| `created_at` | `DateTimeField(auto_now_add)` | — | — |

### 2.3 Constraints, catalogs, migration

- **Constraints and indexes:** exactly LOG-931 §7 (names `log_mpr_*`, `log_mpe_*`, ≤30 chars for index names; explicit names only). The key constraint is the **partial unique index** `log_mpr_actor_key_created_uniq` on `(actor_id, client_idempotency_key) WHERE outcome='CREATED'` (D-18). Rejected rows do not reserve the key.
- **Catalogs (D-6, Q-13):** record-level six codes (`READINESS_UNKNOWN_AUTHORIZATION`, `READINESS_IDENTITY_MISMATCH`, `READINESS_SOURCE_INCONSISTENT`, `SHIPMENT_SNAPSHOT_HASH_MISMATCH`, `SHIPMENT_SNAPSHOT_IDENTITY_MISMATCH`, `SHIPMENT_SOURCE_REF_NONCANONICAL`); evidence-level ten codes plus empty (the first two, SI-2, SI-3, noncanonical, plus `AUTHORIZATION_STATUS_UNSUPPORTED`, `READINESS_ROW_STORE_MISMATCH`, `READINESS_ROW_STATUS_UNSUPPORTED`, `READINESS_ROW_REVISION_INVALID`, `READINESS_DUPLICATE_LATEST_REVISION`). The two catalogs are separate DB CHECKs and are not required to be identical.
- **Migration `0016`** in `logistics/migrations/` (B-10, **not** `missions/migrations`): `dependencies = [("logistics","0015_courier_custody_database_guards"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]`; `CreateModel` Record → `CreateModel` Evidence (FK to Record and `logistics.Shipment`) → constraints/indexes via model options with explicit names; no `RunPython`/`RunSQL`; no backfill (D-1); `Mission`/`Shipment` untouched. Full text: §6.

### 2.4 Deviations from LOG-931

None to approved decisions. Two **clarifications** only: (a) the migration location is `logistics/migrations/` (LOG-931 §8 already uses migration `0016` of app `logistics`; this makes the directory explicit); (b) LOG-931 §3 lists the auto field as “to be confirmed” — B-11 shows it is not set explicitly, so generated migration SQL must be inspected (§9, T-10).

### 2.5 Insert order, rollback, atomicity and FK behaviour (R1 corrected)

| Step | Operation | Phase / transaction scope |
|---|---|---|
| 1 | Create Mission, Manifest revision/items (C1 primitive) | inside the D-15 **savepoint** (success path only) |
| 2 | Release the savepoint, then insert the `CREATED` Record (`mission_id` set), then Evidence rows in **ascending Shipment PK** order (`position` carries manifest order) | success path, **directly in the outer transaction**; no child savepoint |
| 2′ | After savepoint **rollback**: insert the `REJECTED_AMBIGUOUS` Record first (`mission_id` NULL), then Evidence in **ascending Shipment PK** order, from in-memory observations | rejection path, outer transaction (D-16) |
| 3 | Outer commit | WP-D |

Evidence rows are inserted in ascending Shipment PK order because each Evidence FK check takes `FOR KEY SHARE` on the Shipment row, re-acquired after a savepoint rollback without the earlier `FOR UPDATE` (LOG-931 §10 item 4 **[cited]**, mitigation preserved).

**Atomicity invariants (R1; follow from D-15/D-16, not new decisions):**
- **AT-1** Mission/Manifest rows created by C1 and the `CREATED` Record/Evidence become durable **only** through the single outer commit; there is no commit point between them.
- **AT-2** After C1 has succeeded, no code path may catch-and-continue a failure of the Record or Evidence INSERT. Any such failure propagates and aborts the **whole** outer transaction, so the new Mission/Manifest roll back with it.
- **AT-3** No child savepoint may wrap only the Record INSERT: releasing or rolling it back cannot undo Mission/Manifest rows created earlier in the (already released) D-15 savepoint.
- **AT-4** “No Mission without a Planning Record” (for the operator path) is **service-level only**; D-4 has no trigger. It is proven by gate T-08/T-03 queries, not by a DB constraint.

**FK / deferral behaviour [unqualified].** FK constraints created by Django on PostgreSQL are `DEFERRABLE INITIALLY DEFERRED` (Django documents this); a FK violation may therefore surface at **outer commit**, outside any savepoint. The design never relies on catching FK errors. The partial unique index `log_mpr_actor_key_created_uniq` is a unique index and is not deferrable **[PG-doc]**; its violation surfaces at INSERT. Both must be observed by gates T-08/T-10 before freeze; neither is claimed as observed.

**Savepoint-rollback / lock retention.** Row locks acquired before a savepoint (A0-U, A0-M, B) remain after `ROLLBACK TO SAVEPOINT`; locks acquired inside it are released **[PG-doc]**; to be observed in T-05.

### 2.6 Immutability and post-authorization inspection

- Django-layer immutability only (D-4). No DB trigger, no UPDATE/DELETE/TRUNCATE block in the first slice. A hardening migration (UPDATE/DELETE/TRUNCATE) is required before any pilot/production exposure, and until then no DB-level immutability is claimed. Retention is indefinite (D-5).
- After implementation authorization, before freeze, inspect: `sqlmigrate logistics 0016`, `makemigrations --check`, catalog (`pg_constraint`, `pg_index`, `\d+` equivalents) for every constraint/index name and CHECK expression, FK `condeferrable/condeferred`, the generated auto-field type, and migrate forward/back on an empty database (CI manual dispatch only).
- **Reverse migration after any Record/Evidence row exists destroys audit evidence** and requires explicit owner authorization plus an export/preservation plan.

---

## 3. WP-D Execution Design

**Component [proposal; location candidate per LOG-937 §3]:** `logistics/missions/planning.py`

```
plan_store_mission(*, actor_id, client_idempotency_key, shipment_references) -> PlanningResult
```

WP-D is a domain service. It does not read `request.user`, does not build HTTP responses, and does not know status codes (WP-E; D-10).

### 3.1 Inputs, validation, outputs

| Item | Rule |
|---|---|
| `actor_id` | the authenticated Accounts principal's primary key supplied by WP-E. WP-D never trusts an actor *object*; it locks and re-reads the row (A0-U). |
| `client_idempotency_key` | `str`, stripped, 1..128 characters. Invalid ⇒ domain `InvalidRequest` before any transaction (nothing persisted, no audit). |
| `shipment_references` | non-empty sequence of unique UUIDs (canonical form); a list is copied; order is the **manifest order**. Duplicates / empty / malformed ⇒ `InvalidRequest` before any transaction. A well-formed reference that resolves to no Shipment ⇒ `UnknownShipment` conflict (not audited; O-10 does not cover it). |
| Output `PlanningResult` | one of: `Created(mission, revision, record)`, `Replayed(mission, revision, record)`, `RejectedAmbiguous(record, reason_code)`, or a domain exception (`InvalidRequest`, `Forbidden`, `Conflict(kind)`, `InfrastructureFailure`). The result describes a **committed** outcome only; it is constructed after commit (D-16). |
| Not returned by WP-D | HTTP status, response body, headers. WP-E maps: invalid ⇒ 400, conflict or committed ambiguity ⇒ 409, infrastructure/commit failure ⇒ 503 (D-10). |

### 3.2 Transaction ownership and the D-12 mechanism **[unqualified]**

D-14: WP-D opens the outermost transaction. D-12: PostgreSQL `READ COMMITTED` for this transaction only, set before the first query, fail closed if nested or not settable, no global `DATABASES` change.

Candidate mechanism (not yet proven; gate T-01/T-02):

1. Refuse non-PostgreSQL vendor.
2. Refuse if `connection.in_atomic_block` is true or `connection.get_autocommit()` is false at entry → `InfrastructureFailure` (fail closed). **No** fallback to a savepoint, **no** `ATOMIC_REQUESTS`, middleware or global isolation change.
3. `with transaction.atomic(durable=True):` — Django raises `RuntimeError` if already in an atomic block; this is the second line of defence.
4. Before any ORM query in the block, execute `SET TRANSACTION ISOLATION LEVEL READ COMMITTED` on the same connection. PostgreSQL requires this before the first query/DML of the transaction; the qualification must show that Django’s `atomic` entry itself issues no query (it issues `BEGIN` implicitly through autocommit-off for psycopg) and that the `SET` precedes all reads. **Not asserted here.**
5. Verify via `SHOW transaction_isolation` that the level is `read committed` **inside the transaction before proceeding**; a mismatch ⇒ abort the transaction, `InfrastructureFailure`.

Tests must not run under Django’s wrapping `TestCase`; they require a non-wrapping class (`TransactionTestCase`) so the outermost transaction is real.

### 3.3 Phase protocol (D-15)

```
validate input (no DB)
→ outermost atomic(durable=True) + READ COMMITTED
A0-U : User FOR UPDATE (actor_id)           — active + authenticated re-check on the locked row
A0-M : LogisticsOperationsMembership FOR UPDATE (user_id) — role + permission re-check on the locked row
preliminary replay-key lookup (no return yet)
B    : resolve full Shipment set (non-locking) → SELECT … FOR UPDATE … WHERE pk IN (…) ORDER BY pk
       → verify locked set == resolved set; keep request order as position
exact replay verification  ← or →  savepoint { admission gates + C1 primitive }
finalization (CREATED or REJECTED_AMBIGUOUS Record + Evidence)
outer commit
```

Key points:

- **A0-U (D-9)** locks the actor `User` row, followed by A0-M (Membership). Both are acquired **before** the savepoint and are retained after savepoint rollback. The membership/permission decision is made on the locked rows; a deactivated/revoked actor is `Forbidden` (not audited).
- **Replay-key lookup (D-15/D-18)** is two-phase (below). It runs after A0 so that the actor is locked when the actor-scoped key is read.
- **B (D-15):** Shipment locks are taken in **ascending primary-key order** via `select_for_update().filter(pk__in=ids).order_by("pk")` — the explicit `order_by("pk")` is mandatory because it overrides `Shipment.Meta.ordering` (`created_at, pk`); the query uses no `select_related`/joins (so no joined rows are locked; cf. architecture ≈1912 `of=("self",)` rule); the manifest/request order is preserved separately for `position`, evidence and fingerprint. A missing row after the non-locking resolve (deleted between resolve and lock) ⇒ conflict. This directly resolves B-2 for the operator path without changing the legacy helper (§5).
- **Replay (D-18):**
  1. Preliminary lookup of a candidate `CREATED` Record by `(locked actor, client key)`; no result is returned yet.
  2. After B, exact verification: fingerprint (version-matched), ordered Shipment set and per-Shipment snapshot hashes equal. Match ⇒ `Replayed` (no new Record; no readiness call; no revocation check — a same-key replay is a no-op, as in B-4).
  3. A key hit with changed fingerprint/set/order/snapshot ⇒ ordinary idempotency `Conflict` — **not** an O-10 audit row and **no** Planning Record.
- **Admission + C1 (inside the savepoint) — order fixed by AD-2a (§14):** per Shipment in manifest order SI-2 → SI-3 → canonical ref (LOG-931 §6.3); if any audited local check fails, the Port is not called for the batch; if all pass: G-1, then G-2, then G-3, then the Readiness Port, then G-5 → C1 primitive.
- **Success finalization:** after the savepoint is released, insert the `CREATED` Record then Evidence (ascending Shipment PK) directly in the outer transaction; any failure aborts the whole outer transaction (AT-2).
- **Rejection classification (D-16, O-10):** only the six enumerated ambiguous-source-data classes (`UNKNOWN_AUTHORIZATION`, `IDENTITY_MISMATCH`, `ReadinessSourceInconsistent` with exact per-Authorization codes, SI-2, SI-3, noncanonical ref) are audited. `NOT_READY`, `NOT_RECORDED`, `AUTHORIZATION_NOT_ACTIVE`, invalid input, revoked, custody, active-membership and key conflicts are **not** audited and roll back the whole outer transaction. `ReadinessSourceUnavailable` and any unclassified `IntegrityError` abort the outer transaction (→ 503).
- **Audited rejection:** roll back the savepoint, then, still in the outer transaction and holding A0/B locks, insert the `REJECTED_AMBIGUOUS` Record (`store_ref` NULL, D-8; `mission` NULL) and then Evidence in ascending Shipment PK order from the **in-memory** observations captured before rollback; then outer commit; only after commit does WP-D return `RejectedAmbiguous` (WP-E → 409).

### 3.4 D-18 server-generated Mission key

WP-D passes a private key `op-plan-<uuid4 hex>` (≤128 chars) to the C1 primitive; the operator key never becomes `Mission.idempotency_key`. If the generated key collides with a legacy global key the operation **fails closed** (`InfrastructureFailure`); `created=False` from any helper is never treated as an operator replay. This prevents attributing a legacy Mission to the current actor (§5).

---

## 4. Transaction and Lock Protocol

Status of everything below: **[proposal over source inference]**. It is *not* a proven wait-for graph and not a deadlock-freedom claim (D-17).

### 4.1 Lock phases and ordering

| Phase | Object | Mode | Order within phase | Retained after savepoint rollback |
|---|---|---|---|---|
| A0-U | Accounts `User` (actor) | `FOR UPDATE` | single row | yes |
| A0-M | `LogisticsOperationsMembership` (actor’s) | `FOR UPDATE` | single row | yes |
| B | all requested `Shipment` rows | `FOR UPDATE` | ascending `pk` | yes |
| C1 | new Mission/Manifest rows (inserts) | implicit | n/a | **no** (rolled back with savepoint) |
| F | Record/Evidence inserts | implicit | Record before Evidence | n/a (outer) |

Implicit locks that the design must account for (qualify, do not assume): FK `FOR KEY SHARE` locks taken by PostgreSQL on referenced rows when inserting a Record (actor `User`), Evidence (Record, Shipment), Mission/Manifest items (Shipment, Revision). Because `User` and `Shipment` are already held `FOR UPDATE` by this transaction, the transaction’s *own* FK checks do not wait on itself; **other** transactions’ interaction is the qualification target (T-06, T-11).

### 4.2 Interaction with other writers (source-level, not proven)

- **Stores** takes `User FOR UPDATE` and `FOR NO KEY UPDATE` (B-13). A0-U places Logistics in the same *User-first* family; whether the Stores lock order then touches Shipment is not shown by the source reviewed and must be established by an audit/qualification step (gate T-06).
- **Orders** fulfillment/revocation consumers touch `Shipment`/Authorization (LOG-855/LOG-856 completed; not reopened). The planning transaction takes Shipment `FOR UPDATE`; the revocation guard it consults is a non-locking read (B-4), so a revocation arriving after the read remains a known race handled by the existing consumer/reconciliation path.
- **Readiness Read Port** is non-locking, transaction-free (U-9). Called inside the planning transaction it follows the caller’s isolation (D-12) and gives no readiness stability (O-12 offer-time and Pickup/Handover checks remain required).

### 4.3 Invariants the implementation must preserve (all **[decision]**)

I-1 WP-D owns the outermost transaction; no nested/late setup (D-14).
I-2 READ COMMITTED set before the first query for this transaction only (D-12).
I-3 Order A0-U → A0-M → key lookup → B; B ascending pk; request order kept separately (D-9, D-15).
I-4 Locks A0/B survive savepoint rollback; audit rows are written after rollback in the outer transaction (D-15, D-16).
I-5 Only explicitly classified ambiguity commits as `REJECTED_AMBIGUOUS`; all else rolls back (D-16).
I-6 Operator key lives only in `MissionPlanningRecord`; legacy global key unchanged (D-18).
I-7 No HTTP semantics in WP-D (D-10).
I-8 No second path (middleware, global setting, legacy helper wrapper) may bypass I-1..I-4.

### 4.4 Unique-race handling (R1 corrected) **[proposal; unqualified]**

**Problem found in review.** The earlier text proposed a “narrow child savepoint around the Record INSERT, then re-run exact replay in the same transaction”. Under D-15 the Mission/Manifest rows are created in the *earlier* admission/C1 savepoint, which has already been released into the outer transaction when the Record is inserted. Rolling back only the child savepoint would leave the loser's Mission/Manifest pending in the outer transaction, and an in-transaction “replay” would then commit an orphan Mission with no Planning Record. LOG-931 §10 item 6 (“handled in a nested savepoint, then the winner is re-read”) and LOG-937 §8 item 4 (“narrowly scoped child savepoint”) are **proposals/inference text** that are ambiguous on this point; they are not owner decisions, and under the D-15 boundary they are **not adopted** as written.

**Adopted design — owner-approved as AD-1 (§14); does not change D-15 or D-16:**
1. Normal case: two requests with the same `(actor, key)` are serialized by A0-U on the same actor row. The second proceeds only after the first commits or aborts, then (READ COMMITTED, statement-level snapshots) sees the winner's committed `CREATED` Record in its own preliminary lookup and follows the ordinary two-phase replay path. The unique index is **not reached**.
2. The partial unique index is a defensive backstop that fires only if A0-U serialization was bypassed.
3. If the `CREATED` Record INSERT raises `IntegrityError`: **no continuation in that transaction.** The exception propagates through the outermost `atomic`, which rolls back everything: the loser's Mission, ManifestRevision, ManifestItems, Record and Evidence. Nothing from the loser can commit (AT-1/AT-2).
4. **After** the outer transaction has exited, WP-D inspects the exception. If the driver diagnostics name exactly `log_mpr_actor_key_created_uniq` (psycopg 3: `exc.__cause__.diag.constraint_name`; presence and value **[unqualified]**, gate T-08) the domain result is a retryable `ConcurrentPlanningConflict`; any other constraint, a missing diagnostic or any other `IntegrityError` is the generic infrastructure/unclassified failure (503). **No bare `except IntegrityError` that continues, and no conversion of `IntegrityError` into a replay or into ambiguity.**
5. **Exact Replay occurs only in a new transaction** (client retry with the same key; an internal single retry is *not* proposed), which starts with A0-U, so the loser's effects are completely gone before replay is evaluated.
6. HTTP mapping of `ConcurrentPlanningConflict` is WP-E's; D-10 has no dedicated class. **Decided (AD-1/PO-6, §14): HTTP 503 with a retry-same-key instruction.**

**Alternative that would change the approved boundary (REJECTED by owner decision AD-1, §14):** extend the savepoint (or nest a child savepoint inside it) so it contains admission + C1 **and** the `CREATED` finalization. A unique violation could then roll back the loser's creation and re-verify replay in the same transaction, without a client retry. Cost: it changes D-15's savepoint contents (“admission + C1” → “admission + C1 + success finalization”) and the rollback boundary of D-16; locks first taken inside it (FK `KEY SHARE`, index entries) would be released on rollback while A0/B stay. This must not be done without an explicit decision.

Note: the legacy `Mission.idempotency_key` unique constraint has no explicit name (B-6), so it cannot be classified by name until catalog inspection; the operator path never depends on it (§3.4).

### 4.5 Outer commit failure

If `COMMIT` raises (including deferred FK violation, serialization/connection error): the entire transaction is lost; nothing is returned as an audited rejection and nothing is reported as persisted; WP-D raises `InfrastructureFailure` (503). A committed outcome is ambiguous to the client only if the connection dies *during* COMMIT; **per owner decision PO-6 (§14)** the response is 503 with no definitive claim about persistence, and the client retries with the same actor, key and request: an earlier successful commit then yields an exact replay (200), otherwise the retry may create (201).

---

## 5. C1 Compatibility and Refactoring Plan

**Status: proposal; refactor not authorized.** Matches LOG-937 §8.

### 5.1 What stays unchanged

- Public `create_mission_with_manifest(*, idempotency_key, shipment_references)` signature and behaviour: `@transaction.atomic`, global-key lookup, unordered Shipment lock query, legacy replay, `created` flag, nested `atomic` and its broad `IntegrityError` handler. It remains legacy/test-oriented with no production caller (B-12).
- `Mission`, `MissionManifestRevision`, `MissionManifestItem`, their constraints, models and migrations.
- Legacy Missions are never retro-attributed to an actor (D-1; no backfill).

### 5.2 What is extracted (new, private)

A transaction-neutral primitive, e.g. `_create_prepared_mission(*, shipments_in_request_order, server_key)`:

- **Inputs:** Shipment instances **already locked** by the caller (request order); a server-generated key. **Performs:** snapshot build, Mission create, Revision create, Items create, seal revision. **Does not:** authenticate, look up idempotency keys, query or lock Shipments, call the Readiness Port, check revocation/custody/active-membership, open `atomic`, or catch `IntegrityError`.
- The public function is rewritten to compose: key validation → legacy lookup → (existing) locking query → the same checks → the primitive inside its own `atomic()` + the existing broad handler. Observable behaviour is the legacy behaviour; a **characterization test** must pin it (including the replay-before-revocation property and the lock query result set) before and after the refactor (gate T-12).
- **D-13 scope and PO-5 (R1: withdrawn).** D-13 covers the Shipment `source_snapshot` canonical serialization (`_canonical_snapshot`/`_assert_json_value`, `logistics/shipments/services.py:27–57` **[code@HEAD]**: dict-only, finite-number JSON validation, `json.dumps(ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False)`, UTF-8). The Mission manifest uses a different private `_bytes` (`logistics/missions/services.py:8` **[code@HEAD]**: the same `ensure_ascii/sort_keys/separators/UTF-8` arguments, but no dict check, no JSON-value validation and no `allow_nan=False`). The manifest snapshot built at lines 29–33 contains only strings and integers, so the produced bytes are identical to what the shared serializer would produce; there is **no proven semantic conflict**. The manifest `_bytes` therefore stays a private, separate Mission concern, is outside D-13, and is unchanged. No owner decision is requested (the former PO-5 is removed).

### 5.3 Resolving the lock ambiguity and the nested atomic

- The primitive takes Shipments already locked in pk order; it never re-queries them, so B-2 (unordered) cannot affect the operator path.
- The legacy public helper keeps its unordered lock query unchanged by this design. **R1 correction:** the earlier text called hardening it “not required”. LOG-936 §4 item 5 **[cited]** records that the helper's unordered `select_for_update` “must be corrected or constrained so the target cannot be reached through a direct unordered writer”, and `LOGISTICS_ARCHITECTURE.md` (≈2380, **[code@HEAD]** doc) states “Mission planning must add explicit ordering”; LOG-934 (line ≈126) in turn requires a bounded compatibility review before altering global Mission behaviour. Options: (a) add `order_by("pk")` to the legacy query (source reading: results are re-keyed by `reference`, so returned data is unchanged and only lock acquisition order changes — to be shown by T-12); (b) constrain the helper to non-production callers by contract. **R3 note:** the current implicit order is `(created_at, pk)` (B-2), so option (a) changes lock acquisition from `(created_at, pk)` to `pk`; the returned data is unaffected because rows are re-keyed by `reference`. **Decided (AD-3, §14): option (a), add `order_by("pk")`**, only after a bounded compatibility review and only with separate authorization; no code is changed now. Existing direct callers are tests in `orders/tests.py`.
- **WP-D must never call the public `create_mission_with_manifest`.** It is a public transaction root with its own lock query; `LOGISTICS_ARCHITECTURE.md` ≈2427/2689 forbid helpers from calling public transaction roots or running `select_for_update`, and ≈2801 states a nested atomic block does not make such a call safe. Only the transaction-neutral primitive is called, with already-locked Shipments.
- No `atomic` inside the primitive: it executes within the WP-D savepoint. This removes the nested-atomic incompatibility (B-4/B-5) for WP-D.

### 5.4 Unique race and the operator path (R1)

The C1 primitive uses a freshly generated private key; a collision requires a duplicate 128-bit random value (`op-plan-<uuid4 hex>`) against a legacy key and is treated as fail-closed (§3.4): the primitive does **not** catch `IntegrityError`; the failure propagates and the whole outer transaction rolls back (AT-2). The only constraint WP-D classifies by name is `log_mpr_actor_key_created_uniq`, and only **after** the outer transaction has rolled back (§4.4). The primitive never decides replay.

---

## 6. Persistence and Migration Specification

Target for a future authorized WP-C only.

1. `logistics/missions/planning_models.py`: the two models per §2 with `Meta.constraints`/`indexes` using the explicit names of LOG-931 §7; `app_label` resolved by the facade import in `logistics/models.py`.
2. Migration `logistics/migrations/0016_mission_planning_record_evidence.py` (name indicative): dependencies per §2.3; operations: `CreateModel` ×2; every constraint/index named explicitly; no data operations.
3. CHECK expressions with regex (`~ '^[0-9a-f]{64}$'`, `^[1-9][0-9]*$`) and `char_length` must be written with Django `Q`/`Func` constructs that generate the intended SQL; the generated SQL is checked, not assumed (T-10).
4. Not in this migration: triggers, UPDATE/DELETE/TRUNCATE guards (D-4 separate later migration), backfills, changes to `Mission`/`Shipment`.
5. Verification at authorization time: `makemigrations --check`, `sqlmigrate`, catalog inspection, forward/back on an empty DB, no data in reverse (§2.6).

---

## 7. Rollback and Failure Matrix

Every row is a **design intent** to be proved by the gate in the last column; none is observed.

| # | Event | Savepoint | Outer transaction | Persisted | WP-D result | HTTP (WP-E, D-10) | Gate |
|---|---|---|---|---|---|---|---|
| F-1 | Invalid request input | not opened | not opened | nothing | `InvalidRequest` | 400 | T-03 |
| F-2 | Nested / non-autocommit / non-PostgreSQL entry | — | not started | nothing | `InfrastructureFailure` | 503 | T-01 |
| F-3 | Isolation not READ COMMITTED after setup | — | aborted | nothing | `InfrastructureFailure` | 503 | T-02 |
| F-4 | Actor inactive / no membership / no permission (on locked rows) | — | rolled back | nothing | `Forbidden` | (WP-E) | T-04 |
| F-5 | Same-key hit, exact match | — | committed read-only (or rolled back; no writes) | nothing new | `Replayed` | 200 (PO-6) | T-07 |
| F-6 | Same-key hit, changed fingerprint/set/order/snapshot | — | rolled back | nothing (no audit) | `Conflict(idempotency)` | 409 | T-07 |
| F-7 | Unknown Shipment / locked set ≠ resolved set | — | rolled back | nothing | `Conflict` | 409 | T-05 |
| F-8 | Admission failure not in the audited classes (G-1, G-2, G-3, G-5, `NOT_READY`, `NOT_RECORDED`, `AUTHORIZATION_NOT_ACTIVE`) | rolled back | rolled back | nothing | `Conflict` | 409 | T-09 |
| F-9 | Audited ambiguity (UNKNOWN_AUTH, IDENTITY_MISMATCH, source-inconsistent, SI-2, SI-3, noncanonical ref) | rolled back | **kept**, rejected Record+Evidence inserted, then committed | Record (`REJECTED_AMBIGUOUS`) + Evidence | `RejectedAmbiguous` after commit | 409 | T-09 |
| F-10 | `ReadinessSourceUnavailable` | rolled back | rolled back | nothing | `InfrastructureFailure` | 503 | T-09 |
| F-11 | Unclassified `IntegrityError` anywhere | rolled back | rolled back | nothing | `InfrastructureFailure` | 503 | T-08 | Unique race + atomicity + classification | two sessions, same `(actor,key)`; A0-U serialization bypassed by a test hook only to force the index | loser's transaction aborts entirely; constraint name `log_mpr_actor_key_created_uniq` in diagnostics; **zero** Missions/Manifests of the loser remain; **no Mission without a Planning Record** among `op-plan-%` keys; no bare catch; replay succeeds only in a new transaction; also the normal (non-hooked) concurrent case yields replay with no index hit | runtime + catalog + anti-join query (`Mission` LEFT JOIN record IS NULL = 0) |
| F-12 | Unique index `log_mpr_actor_key_created_uniq` fires on the `CREATED` Record INSERT (backstop; A0-U serialization bypassed) | already released (no child savepoint, AT-3) | **whole outer transaction rolled back**, including the loser's Mission/Manifest | nothing from the loser | `ConcurrentPlanningConflict` (exact name) or generic failure; replay only in a **new** transaction | 503 + retry same key (AD-1/PO-6) | T-08 |
| F-12b | Any other failure of Record/Evidence INSERT after C1 succeeded | already released | whole outer transaction rolled back (AT-2) | nothing | `InfrastructureFailure` | 503 | T-08 |
| F-13 | Deferred FK violation at COMMIT | — | commit fails, whole transaction lost | nothing | `InfrastructureFailure` | 503 | T-10 |
| F-14 | COMMIT fails / connection lost mid-commit | — | outcome uncertain to caller | none or full (atomically) | `InfrastructureFailure` (ambiguous); client replays with same key | 503 | T-13 |
| F-15 | Success | released | committed | Mission/Revision/Items + `CREATED` Record + Evidence | `Created` | 201 (PO-6) | T-03/T-10 |

Guarantee derived from PostgreSQL transaction semantics (documented, not observed): a commit is all-or-nothing; the Record/Evidence of a rejected ambiguity and the success rows are never half-written. Evidence-vs-Record contradiction safety depends on §8 G-09.

---

## 8. Integration Dependencies, G-02..G-09 triage and G-09 reconciliation (R1 rewritten)

Scope rule (R1): this document plans **Logistics** work only. It contains no plan, schedule or ownership assignment for changes in Stores, Orders or Accounts. Where Logistics consumes another domain's fact, only the **consumption contract** is recorded (§8.3).

### 8.1 G-02..G-09 triage

Classes: **L** = Logistics-internal design/implementation matter; **C** = Logistics consumes a contract owned elsewhere (consumption contract in §8.3; nothing planned in the owning module); **P** = needs a Logistics admission-policy decision; **Q** = qualification evidence, post-authorization.

| Gap | Blocks Logistics Physical Design Freeze? | Already answered by recorded decisions? | Class / decision needed | When |
|---|---|---|---|---|
| **G-02** Store eligibility predicate and evidence | Yes, for the admission rule and its audit provenance. | **Policy: yes (PO-1); Logistics persistence: yes (LOG-941-D1); source contract: no.** | **C.** Logistics consumes the Store-owned eligibility fact and persists its positive observation at Record level. The exact Store-owned source contract remains an external prerequisite. No work is planned in Stores. | Before WP-D freeze. |
| **G-03** VendorOrder allowed status | Yes, for the same reason. | **Policy: yes (PO-2). Source contract: no.** | **C.** Logistics needs a VendorOrder operational fact via a non-locking read (§8.3-C); only `processing` is admissible under PO-2. Not a request to change Orders. | Before WP-D freeze. |
| **G-04** Readiness Port available | Not for the design (contract approved: LOG-929, U-1..U-9, Q-13). | Contract: yes. | **C.** An external precondition for running/qualifying WP-D; no work is planned or scheduled here. | n/a (precondition). |
| **G-05** D-13 shared serializer | No (D-13 approved). | **Yes (D-13).** | **L.** Logistics-internal refactor; byte-identity gate T-14. | After authorization. |
| **G-06** D-12 mechanism | Yes (§3.2 unqualified). | Requirement yes; mechanism no. | **L + Q.** | Qualification needs explicit authorization. |
| **G-07** Neutral C1 + unique race | Design closed in R1 and owner-approved in R2 (AD-1, AD-3, §14); implementation qualification remains. | Direction: D-18, LOG-937 §8. | **L.** | After authorization (T-08, T-12). |
| **G-08** WP-C models/migration/SQL | Design closed (§2, §6); inspection is post-authorization. | Design: D-1..D-13. | **L + Q.** | After authorization (T-10). |
| **G-09** Multi-failure precedence | **Resolved on paper:** reconciled to LOG-931 §6.3 (§8.2) and owner decisions PO-4, AD-2a, AD-2b (§14). | Mostly: LOG-931 §6.3 + D-11. | **L.** | Before freeze. |

### 8.2 G-09 — reconciliation with LOG-931 §6.3 and D-11

**Approved basis [LOG-931 §6.3, D-11].** Local checks produce the record code as the *first failure in the fixed order: per Shipment in manifest order — SI-2, SI-3, canonical-reference check*; only if all local checks passed are Port results considered (in manifest order); evidence carries each failing Shipment's own first failing local check. D-11: a noncanonical reference is a rejection with `NOT_EVALUATED` evidence and `SHIPMENT_SOURCE_REF_NONCANONICAL`, and the Port is **not called for the batch**. LOG-929 §8: `ReadinessSourceInconsistent` aborts the whole Port batch and carries input-ordered `(authorization UUID, code)` pairs; LOG-931 §6.3 maps affected Shipments to `AFFECTED_BY_SOURCE_INCONSISTENCY` with the exact Port code and all others to `NOT_EVALUATED`.

**Shipment-major versus batch-major.** *Shipment-major* (LOG-931): for each Shipment in manifest order test SI-2, then SI-3, then canonical refs. *Batch-major* (the original §8.1 of this document): run SI-2 over all Shipments, then SI-3 over all, then canonical refs.

| Example | Shipment-major (LOG-931) | Batch-major (original LOG-938 text) |
|---|---|---|
| pos 1 fails SI-3; pos 2 fails SI-2 | record `SHIPMENT_SNAPSHOT_IDENTITY_MISMATCH` (pos 1 is first) | record `SHIPMENT_SNAPSHOT_HASH_MISMATCH` |
| Evidence rows | pos 1: SI-3 code; pos 2: SI-2 code (each its own first failing check) | the original text gave only the primary Shipment a code and left the others empty — **this also contradicted LOG-931** |

Both are deterministic, but only shipment-major matches the approved text. **R1 adopts shipment-major**; the original batch-major rule and its evidence rule are withdrawn (documented in §13). Evidence rows are identical under both models; only the record-level code can differ.

**Port phase (unchanged from LOG-931/LOG-929, restated).**
1. If any local check failed: no Port call (D-11); record code = first failure per the rule above; every failing Shipment's Evidence carries its own first failing local code with `NOT_EVALUATED`; passing Shipments' Evidence is `NOT_EVALUATED` with an empty code; no readiness outcome is fabricated.
2. If the Port raises `ReadinessSourceInconsistent`: record `READINESS_SOURCE_INCONSISTENT`; Shipments named by Authorization UUID are `AFFECTED_BY_SOURCE_INCONSISTENCY` with the exact Port code; all others `NOT_EVALUATED`.
3. If the Port returns per-Shipment outcomes: the record code is taken from the **first ambiguous outcome in manifest order** (`UNKNOWN_AUTHORIZATION` or `IDENTITY_MISMATCH`, whichever occurs first by position). The earlier “unknown first” rule and the combined-code question (former PO-4b) are withdrawn: LOG-931 §6.3 specifies manifest order, and the D-6 catalog has no combined code.
4. `ReadinessSourceUnavailable`: no record, no evidence, 503 (unchanged).

**Residual points — decided in R2 (§14).** AD-2a fixes the order: per-Shipment audited local checks first (no Port call on any failure), then G-1, G-2, G-3, the Port, G-5. AD-2b: any ambiguous Port outcome makes the batch `REJECTED_AMBIGUOUS` (record code = first ambiguous outcome in manifest order) while each Shipment's Evidence keeps its own genuine outcome; ordinary outcomes are never converted to ambiguity.

### 8.3 Consumption contracts (Logistics' need only; no cross-module work planned)

Common rules for every consumed source: read-only; Logistics must not query Stores/Orders ORM models directly; no new locks on Stores/Orders rows (so no new edge in the global wait graph); the call happens inside the WP-D transaction and follows its READ COMMITTED isolation (D-12) with **no stability guarantee** beyond the read; **if the source is unavailable, or errors in an unclassified way, WP-D fails closed: the whole outer transaction rolls back, nothing is audited, the result is `InfrastructureFailure` (503)**; unavailability is never mapped to `NOT_READY` or any business outcome (LOG-929 clarification B). Any new *ambiguity* class beyond the closed O-10 set needs architecture review and synchronized catalog updates (LOG-931 §6.3) — none is invented here.

**A. Store readiness — `get_latest_store_readiness` (LOG-929, approved contract).** Needed data: current readiness of the Store for a Shipment's authorization. Inputs: stable Authorization UUID plus the Shipment's exact VendorOrder ref, Store ref and generation claims; batch ≤ 100 (WP-D ≤ 20), canonical positive-decimal refs. Outputs (input-ordered): `READY`, `NOT_READY`, `NOT_RECORDED`, `AUTHORIZATION_NOT_ACTIVE`, `UNKNOWN_AUTHORIZATION`, `IDENTITY_MISMATCH` (with revision/recorded-at/verified store ref where the contract defines them). Errors: `ReadinessSourceInconsistent` (audited, exact per-Authorization codes), `ReadinessSourceUnavailable` (infrastructure). Only `READY` admits.

**B. Store eligibility fact (G-02) — source contract still not specified.** Needed data: whether the Store is currently eligible to be served by a planned Mission, expressed as a Store-published fact (Logistics does not combine `is_active` and `lifecycle_status` itself). Input: canonical Store ref. Output: a closed typed eligibility result plus its stable basis, or a typed “unknown Store”. Errors: unavailable ⇒ infrastructure (above). **Logistics policy (PO-1, owner-approved):** only the contract's one explicit positive eligibility result is admissible; every ordinary non-positive or non-acceptable result is a non-audited 409. **Persistence (LOG-941-D1):** persist the positive result code, stable basis, contract version, canonical subject Store ref and Logistics observation time once on `MissionPlanningRecord`; do not duplicate it in Shipment Evidence. The exact source value/port remains an external prerequisite; this does not authorize Stores work.

**C. VendorOrder operational state (G-03) — source contract still not specified.** Needed data: the VendorOrder's current operational state for the Shipment's source VendorOrder. Input: stable Authorization UUID or VendorOrder ref, as the contract defines. Output: a closed typed state or typed “unknown”. Constraint from the architecture: it must be a **non-locking** read; the existing Orders fulfillment port locks the Authorization row and does not return VendorOrder status, so a late locking read after B must not be used (LOG-937 §7.2 **[cited]**). Logistics-side: only `processing` is admissible under owner-approved PO-2; a non-admissible state is an ordinary **non-audited** 409.

**D. Accounts actor.** Logistics locks the actor `User` row with the ordinary ORM in A0-U and re-reads active state. No Accounts contract change is requested.

---

## 9. Qualification Gates

**Designed, not run.** Each requires explicit authorization (own work package) and targeted execution only; no Full Suite, no broad CI. Class labels: runtime = reproduced on PostgreSQL; SQL = inspected generated SQL; catalog = `pg_*` evidence.

| ID | Scenario | Precondition | Expected result | Evidence required |
|---|---|---|---|---|
| T-01 | Fail closed when nested / non-autocommit / non-PostgreSQL | `TransactionTestCase`; call inside `atomic()`; call with autocommit off; call on non-PG (or mocked vendor) | `InfrastructureFailure`; no query beyond the guard | runtime + query log |
| T-02 | READ COMMITTED before first query | fresh connection; sibling session `SHOW default_transaction_isolation` set to REPEATABLE READ via role setting | first statement log is `SET TRANSACTION…`/ none before; `SHOW transaction_isolation` = `read committed`; global settings unchanged | runtime + `log_statement` capture |
| T-03 | Happy path | valid 2-Shipment READY batch | Mission/Revision/Items + `CREATED` Record + 2 Evidence; positions = request order | runtime + row counts |
| T-04 | A0-U/A0-M locking | session 2 deactivates user / deletes membership after session 1 A0-U | session 2 blocks until session 1 ends; decision on locked state | runtime + `pg_locks`/`pg_stat_activity` snapshot |
| T-05 | Shipment lock order + savepoint lock retention | batch in non-pk request order; session 2 locks one Shipment; after savepoint rollback session 2 attempts update | locks taken in pk order (statement log); session 2 remains blocked after savepoint rollback until commit | runtime + `pg_locks` |
| T-06 | Logistics-side wait-for observation against existing writers (used as unmodified black boxes: Accounts `User`, Stores user-lock paths, Orders consumers) | session 1 Logistics A0-U; session 2 existing writer; reverse-order variant | no deadlock **observed** in the tested interleavings (or `deadlock_detected` recorded) — explicitly not a proof of freedom; no change to those modules | runtime + `pg_stat_activity`, server log |
| T-07 | D-18 replay/two-phase | (a) exact replay (b) changed order (c) changed snapshot (d) rejected row same key | (a) `Replayed`; (b)(c) `Conflict`, no record; (d) rejected row does **not** reserve the key | runtime |
| T-08 | Unique race + constraint classification | two sessions same `(actor,key)` (forced past A0 via test hook) | loser gets constraint name `log_mpr_actor_key_created_uniq` in `diag`; other integrity error aborts; no bare catch | runtime + catalog |
| T-09 | Ambiguity audit | each of six classes; plus `NOT_READY`, `NOT_RECORDED`, `ReadinessSourceUnavailable` | audited classes commit rejected Record+Evidence after savepoint rollback; others leave no rows | runtime + rows |
| T-10 | Evidence persistence, FK deferral, generated SQL | after WP-C; inspect `sqlmigrate`; force FK violation | FK `condeferrable/condeferred` observed; violation surfaces at commit; every CHECK/index present with expected definition | SQL + catalog + runtime |
| T-11 | Concurrent Shipment writer during planning | session 2 updates/revokes Shipment pre/post B | blocked until commit (post-B); pre-B revocation seen by G-2; no half state | runtime |
| T-12 | C1 characterization | before/after refactor | legacy helper outputs, replay behaviour, row sets identical; primitive creates identical rows | runtime (targeted) |
| T-13 | Outer commit failure | fault-inject at COMMIT | whole transaction lost, `InfrastructureFailure`, no partial Record | runtime |
| T-14 | D-13 serializer byte-identity | corpus of snapshots incl. unicode/NaN rejection | byte-identical output and SHA-256 vs current private functions | runtime (unit) |

Each gate’s result is recorded with its evidence class; none is waived. **R3:** timing and evidence class of every gate are defined in §9.1; the earlier sentence “except those marked post-authorization in §8” is superseded by §9.1.

### 9.1 Classification of T-01..T-14 by evidence needed and timing (R3; nothing is executed)

Timing classes (a non-circular ladder; see §15.2):
- **QA-1** — runtime evidence on a **scratch PostgreSQL** using **existing** schema/tables or throwaway tables, produced by a **separately authorized, bounded qualification package** that leaves **no production code, model or migration** in the repository. Obtainable *before* any implementation authorization and *before* Physical Design Freeze.
- **BASE** — baseline characterization of **existing** code (existing models/tables), obtainable before any code change; the “after” comparison belongs to the package that changes the code.
- **ACC-C** — acceptance evidence of a separately authorized **WP-C** slice (needs migration 0016 and real tables).
- **ACC-D** — acceptance evidence of a separately authorized **WP-D** slice (needs WP-C schema, the primitive and the service; the readiness/eligibility/VendorOrder sources are exercised through **consumer-side test doubles of the consumption contracts**, so no other domain is touched).

| ID | Static review alone sufficient? | Needs real WP-C model/migration? | Needs PostgreSQL / concurrent connections? | Timing |
|---|---|---|---|---|
| T-01 | No (guard logic reviewable; Django/psycopg behaviour must be observed) | No | PostgreSQL, 1 connection | QA-1; re-observed in ACC-D |
| T-02 | No | No | PostgreSQL, 1 session + a sibling session for role/default setting | QA-1; re-observed in ACC-D |
| T-03 | No | **Yes** | PostgreSQL, 1 connection | ACC-D |
| T-04 | No | No (existing User/Membership) | **2 connections** | QA-1; re-observed in ACC-D |
| T-05 | No | No (existing Shipment); WP-D’s own ordering in ACC-D | **2 connections** | QA-1 (lock retention after savepoint rollback, pk order on a prototype query); ACC-D (the real query) |
| T-06 | No | No (existing writers as black boxes); finalization edges in ACC-D | **≥2 connections** | QA-1; repeat in ACC-D |
| T-07 | No | **Yes** (Record) | PostgreSQL, 1–2 connections | ACC-D |
| T-08 | No | **Split:** T-08a no; T-08b yes | **T-08a** 1 connection (does psycopg 3 / Django expose `diag.constraint_name` for a **named partial unique index** on a throwaway table?); **T-08b** 2 connections | **T-08a: QA-1; T-08b: ACC-D** (needs the real index and the whole-outer-rollback path) |
| T-09 | No | **Yes** | PostgreSQL, 1 connection | ACC-D (consumer-side doubles for Port outcomes/errors) |
| T-10 | **Partly** (generated SQL text is statically inspectable once generated) | **Yes** (migration 0016) | PostgreSQL catalog + FK-deferral observation; 1 connection | **ACC-C**; prerequisite for WP-C Physical Design Freeze |
| T-11 | No | No (existing Shipment writers); real flow in ACC-D | **2 connections** | QA-1; repeat in ACC-D |
| T-12 | Partly (source reading) | No | PostgreSQL (existing tables) | **BASE** before the AD-3 change; “after” comparison in the package that changes the helper |
| T-13 | No | No (existing tables with a deferred FK); real flow in ACC-D | PostgreSQL, 1 connection with fault injection at COMMIT | QA-1; re-observed in ACC-D |
| T-14 | Partly | No | none beyond a Python unit corpus | **BASE** on the existing private functions; “after” comparison in the extraction package |

**Which gates are preconditions of which status** (definitions in §15.2): *Design Readiness* requires **no** runtime evidence. *WP-C Physical Design Freeze* requires T-10 (ACC-C) and the applicable QA-1 results (T-02, T-05, T-08a). *WP-D Physical Design Freeze* requires QA-1 (T-01, T-02, T-04, T-05, T-06, T-11, T-13, T-08a), the BASE results (T-12, T-14) and WP-C’s freeze; T-03, T-07, T-08b and T-09 are **acceptance** gates of the WP-D slice, not preconditions of its freeze. **T-08 and T-10 specifically:** T-10 cannot exist before migration 0016, so it is an acceptance gate of a bounded WP-C authorization (not a condition for granting that authorization); T-08 is split so the part that can be learned without the real schema (T-08a) is not forced to wait for it.

---

## 10. Remaining open decisions (after R5)

| ID | Decision needed | Scope note |
|---|---|---|
| **PO-1** | **RESOLVED / OWNER-APPROVED (2026-12-19).** Only the explicit positive eligibility result from the Store-owned closed typed contract is admissible; ordinary non-positive/non-acceptable results are non-audited conflicts. See LOG-939. | Logistics policy only; no Stores change or implementation authorized. |
| **PO-2** | **RESOLVED / OWNER-APPROVED (2026-12-19).** Only `processing` is admissible, conditional on the consumed Orders contract's semantic guarantee. See LOG-940. | Logistics policy only; no Orders change or implementation authorized. |
| **R-1** | **CLOSED.** Resolved in R3 (§15.1); the three tensions it recorded were decided in R4 as AR-1..AR-3 (§16) and the architecture file was updated accordingly. | — |

**Decided in R2 (§14):** AD-1, AD-2a, AD-2b, AD-3, PO-4, PO-6. **Decided in R4 (§16):** AR-1, AR-2, AR-3. **Withdrawn in R1:** PO-5, PO-3, PO-4b.

**Open qualification (not decisions):** G-06 (transaction mechanism / READ COMMITTED), Migration 0016 SQL/catalog (T-10), real unique-race and constraint-diagnostic behaviour (T-08), and gates T-01..T-14. No work in Stores, Orders or Accounts is defined.

No approved decision (D-1..D-18, O-01..O-12, U-1..U-9; SI-1 withdrawn) is changed.

---

## 11. Implementation Readiness Assessment

Three distinct gates (full definitions §15.2): **A — Design Readiness for Bounded Implementation**, **B — Physical Design Freeze**, **C — Implementation Authorization**. None implies another.

| Item | A — Design Readiness (assessment) | B — Physical Design Freeze | C — Implementation Authorization |
|---|---|---|---|
| WP-C (persistence) | **Meets the criteria for an authorization decision** (AR-1 decided in R4). Persistence design complete and consistent with D-1..D-13/D-18 and LOG-941-D1; no open owner decision affects the approved field design. Exact source-contract compatibility and physical lengths remain freeze prerequisites. This is an assessment, not an authorization. | **NO** — needs T-10 (ACC-C) and QA-1 results T-02/T-05/T-08a | **NO** — not authorized |
| WP-D (service) | **NOT yet.** PO-1, PO-2 and LOG-941-D1 are resolved; however, the exact Store eligibility and VendorOrder source contracts §8.3-B/C remain external prerequisites not specified by their owners. AR-2 and AR-3 are decided. | **NO** | **NO** |
| WP-E (HTTP) | Contract decided (PO-6); not started | **NO** | **NO** |
| Global | — | — | **NO-GO** (unchanged) |

Progress: **40%** (unchanged). Runtime-evidence gaps (G-06, T-01..T-14) are **not** Design-Readiness conditions; they are freeze/acceptance conditions (§9.1).

Recommended Logistics-only order (nothing started): (separate authorizations, each bounded) QA-1 qualification package and BASE characterizations → WP-C slice (acceptance T-10, including LOG-941 fields) → WP-C freeze → D-13 serializer extraction and C1 primitive → WP-D slice (acceptance T-03/T-07/T-08b/T-09, consuming the exact Store/Orders contracts) → WP-E. Each is its own authorized work package. **External preconditions** that WP-D consumes (Readiness Port, Store eligibility fact, VendorOrder state; §8.3) are recorded as contracts only; no work in the owning domains is planned or scheduled by this document.

---

## 12. Status and non-claims (unchanged by R1)

Documentation only. No code, model, migration, SQL, setting, test, Django command, CI, workflow or deployment was changed or executed. No proof of deadlock freedom, FK behaviour, idempotency-race safety, Django transaction mechanics or compatibility of the nested-atomic helper is claimed; every such item is a gate in §9. PostgreSQL statements cited as “documented” are documentation-based, not observed. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**; WP-D/WP-E **not started**.

---

## 13. R1 revision log (LOG-938-R1)

| R1 item | Sections changed | Reason |
|---|---|---|
| 1 Unique race / atomicity | §2.5 (AT-1..AT-4, insert order), §3.3, §4.4, §5.4, §7 F-12/F-12b, §9 T-08, §10 AD-1 | Child savepoint around only the Record INSERT could not undo Mission/Manifest created in the earlier released D-15 savepoint, allowing an orphan Mission; replaced by whole-outer-rollback, replay only in a new transaction, exact-name classification after rollback. D-15/D-16 untouched; the boundary-changing alternative is raised as AD-1, not adopted. |
| 2 G-09 | §8.2 (replaces former §8.1), §10 | Original batch-major rule and “only primary Shipment gets a code” contradicted LOG-931 §6.3; shipment-major adopted; “unknown first” and PO-4b withdrawn; AD-2a/AD-2b raised. |
| 3 Scope | §8 (restructured), §8.3, §9 T-06, §11, tracking docs | Removed implementation planning for Stores/Orders/Accounts; only consumption contracts remain; unavailability = fail closed. |
| 4 Evidence labels / re-read | §0, §1 (B-1..B-13 relabelled), §5.3 | Distinguished [code@HEAD] from [cited]; re-read shipments/services, Architecture sections, LOG-931 §6.3/§10, LOG-937 §§7–9; Architecture read partially (stated). Found tests-only callers and the LOG-936 requirement on the unordered helper query. |
| 5 Decisions | §5.2, §10 | PO-5 withdrawn; PO-1/PO-2 reduced to Logistics admission policy; PO-3 replaced by AD-3 (the former “optional” label contradicted LOG-936 §4 item 5). |
| R2 owner decisions | §3.3, §4.4, §5.3, §7, §8.1, §8.2, §10, §11, new §14 | Recorded AD-1, AD-2a, AD-2b, AD-3, PO-4, PO-6 as owner-approved; removed them from open decisions; PO-1/PO-2 stay open. Documentation only. |
| R3 R-1 and gate separation | §1 B-2, §3.3, §5.3, §9.1, §10, §11, new §15 | Completed the architecture review (partitioned, §15.1); recorded AR-1..AR-3; corrected the lock-order fact (`Meta.ordering`); separated Design Readiness / Freeze / Authorization; classified T-01..T-14 into a non-circular evidence ladder. Documentation only. |
| R4 AR-1..AR-3 | §10, §11, §15, new §16, `LOGISTICS_ARCHITECTURE.md` (3 targeted insertions) | Recorded owner decisions on the actor-identity FK exception, the read-port-under-locks exception and the Mission Planning phase labels MP-R0 / C1-C1R / J-MP; removed AR-1..AR-3 from the open list; no code or other decision touched. |
| R5 PO-1 | §§8.1, 8.3-B, 10, 11, 12, new §17 and tracking documents | Resolved Store eligibility admission policy; retained the exact Store-owned source contract as an external prerequisite; evidence persistence was subsequently resolved by LOG-941-D1. No external module implementation authorized. |
| R6 PO-2 | §§8.1, 8.3-C, 10, 11, 12, new §18 and tracking documents | Resolved the VendorOrder admission policy as Logistics-only; exact Orders contract and non-locking source port remain external prerequisites. No Orders work authorized. |
| R7 LOG-941-D1 | §§2.1, 8.1, 8.3-B, 10–12, new §19; LOG-930, LOG-931 and tracking documents | Approved Record-level persistence of positive Store eligibility result/basis with explicit evaluation state; preserves D-8 and avoids Evidence duplication. Documentation only; source contract remains external. |

Nothing was implemented, and no approved decision was changed. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; progress **40%**.

---

## 14. Owner decisions recorded in LOG-938-R2 (2026-12-18)

**Documentation only; these decisions give no implementation authorization.** D-1..D-18, O-01..O-12 and U-1..U-9 are unchanged. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; progress **40%**.

- **AD-1 — Unique race and atomicity [owner-approved].** R1 design approved; D-15/D-16 unchanged. On `IntegrityError` while inserting the `CREATED` Planning Record the exception passes through the outer transaction; the whole outer transaction rolls back (Mission, Manifest, Record, Evidence of the losing request). No replay in the damaged transaction. Constraint inspection only after complete rollback; only exactly `log_mpr_actor_key_created_uniq` classifies as `ConcurrentPlanningConflict`; unknown constraint, missing diagnostic or any other `IntegrityError` is `InfrastructureFailure`. `ConcurrentPlanningConflict` → HTTP 503 with retry of the same Idempotency Key. Replay only in a new request/transaction. Extending the savepoint to include success finalization is **rejected**.
- **AD-2a — evaluation order [owner-approved].** Per Shipment in manifest order: SI-2, SI-3, canonical reference. Any audited local failure ⇒ no Port call for the batch. If all pass: G-1, G-2, G-3, then the Readiness Port, then G-5. Preserves LOG-931 §6.3 priority; amends the evaluation-order part of draft LOG-937 §7.1.
- **AD-2b — ambiguity versus ordinary outcomes [owner-approved].** At least one auditable ambiguous Port result ⇒ batch `REJECTED_AMBIGUOUS`; record code from the first ambiguous result in manifest order; each Shipment's Evidence keeps its own genuine result; `NOT_READY`, `NOT_RECORDED`, `AUTHORIZATION_NOT_ACTIVE` are never converted to ambiguity; nothing is fabricated, dropped or relabelled; `ReadinessSourceUnavailable` stays `InfrastructureFailure` with no audit.
- **AD-3 — legacy helper lock order [owner-approved].** Option (a): add `order_by("pk")` to the Shipment lock query of `create_mission_with_manifest`, after a bounded compatibility review. Observable behaviour (returned Shipment set, replay, Manifest, `created`) must not change; only lock acquisition order becomes explicit and deterministic. A limited characterization test (T-12) needs separate authorization. **No code is changed now.**
- **PO-4 — G-09 [owner-approved].** R1 reconciliation with LOG-931 §6.3 approved: Shipment-major; internal order SI-2, SI-3, canonical reference; manifest order selects the record-level reason; independent correct Evidence per Shipment; batch-major and unknown-first rules withdrawn.
- **PO-6 — HTTP replay and commit outcome (WP-E contract) [owner-approved].**

| Outcome | HTTP |
|---|---:|
| New Mission created | 201 |
| Exact replay | 200 |
| Idempotency conflict | 409 |
| Audited ambiguous rejection after commit | 409 |
| Invalid request | 400 |
| `InfrastructureFailure` | 503 |
| `ConcurrentPlanningConflict` | 503 |

  For a commit whose outcome is unknown: the response makes no definitive claim about persistence; the client retries with the same actor, same Idempotency Key and same request; if the earlier commit succeeded the retry returns a replay, otherwise it may create; the same key with different content remains a conflict. This is a WP-E contract and does not authorize starting WP-E.

**Still open:** G-06, Migration 0016 SQL/catalog qualification, unique-race/constraint diagnostics qualification, and gates T-01..T-14. PO-1 and PO-2 policies and LOG-941-D1 persistence are resolved; exact Store/Orders source contracts remain external prerequisites. No Stores/Orders/Accounts work is defined.

---

## 15. R-1 resolution and gate definitions (LOG-938-R3, 2026-12-18)

**Documentation only; no implementation authorization.** AD-1, AD-2a, AD-2b, AD-3, PO-4, PO-6, D-1..D-18, O-01..O-12 and U-1..U-9 are not reopened or changed.

### 15.1 R-1 — result of the architecture review

**How the review was done (stated plainly).** `LOGISTICS_ARCHITECTURE.md` is 4148 lines / ≈508 KB. It was reviewed in four line-partitioned passes (1–1040, 1041–2080, 2081–3120, 3121–4148) by delegated read-only reviewers who each read their whole range; I read lines 1–60 and 2360–2390 earlier myself and, for R3, **re-read directly every line they cited** as conflict/gap (≈1071, 2012, 2262, 2279, 2413, 2427, 2432, 2487, 2516, 2542, 2544, 2601, 2643, 2659, 2689, 2698, 2801, 2867, 2960, 3314, 3325, 3446, 918, 924, 950). The remaining text was **not** read line-by-line by me; reviewer reports are model output and are treated as leads, verified where they matter. The other required references were read as follows: LOG-931, LOG-934, LOG-936, LOG-937 and LOG-938 directly (LOG-931 §§3–8, 10; LOG-936 §4–5 and call-graph sections; LOG-937 in full earlier); `LOGISTICS_DECISION_LOG.md` (≈609 KB), `LOGISTICS_ROADMAP.md` (≈390 KB) and `LOGISTICS_IMPLEMENTATION_STATUS.md` (≈400 KB) were read at their current-entry sections (D-12..D-18, the LOG-929..LOG-938 entries and document heads) plus targeted grep, **not** in full.

**Outcome.** No statement contradicts the approved transaction/lock/idempotency/ambiguity decisions: the `MISSION_PLAN_CREATE` row (≈2384) already records A0-U → A0-M → replay-key lookup → B → exact replay verification / savepoint → finalization; ≈2643/2659/3314/3325 already record the unordered Shipment lock query and the `order_by("pk")` correction; ≈2689/2427 require helpers not to be public transaction roots, which the transaction-neutral primitive satisfies; the “Physical Design Freeze NO / Implementation Authorization NO-GO” lines are consistent with this document. **Three documentary tensions** remain and are recorded (not resolved by editing the architecture):

| ID | Architecture reference | Tension | Source-level precedent / reasoning | Needed |
|---|---|---|---|---|
| **AR-1** | ≈1071: “no direct FK or migration dependency on Orders, Stores/Product, Accounts/Identity or Notification is approved” | `MissionPlanningRecord.actor` is an FK to `AUTH_USER_MODEL` | **[code@HEAD]** `logistics/operations/models.py`: `LogisticsOperationsMembership.user = OneToOneField(AUTH_USER_MODEL, PROTECT)` (lines 16–20) and `LogisticsOperationsRecoveryAudit.actor = ForeignKey(AUTH_USER_MODEL, PROTECT)` (52–55); ≈2012 describes `CourierReceipt` referencing the Accounts actor. The line is a domain-coupling clarification that states no physical design follows from it. | Architect confirmation that actor-identity FKs to `AUTH_USER_MODEL` are not what ≈1071 forbids. |
| **AR-2** | ≈2432: “No network, object-storage, user callback, or cross-module service call executes while holding Logistics domain locks”; ≈2262 flags provider work under locks; ≈2867 “no assumption that read-only validation means lock-free” | WP-D calls the Readiness Port (and the §8.3 eligibility/VendorOrder reads) after B is locked | U-9/D-12/LOG-937 §7.3 already contemplate the call. A non-locking in-process read is not network I/O, but ≈2432 has no carve-out. | Architect approval of a narrow carve-out, conditions: read-only; takes no row locks; no network/object-storage/callback; same DB connection and the caller’s isolation; typed errors; no writes; unavailability fails closed. Mutable-state staleness remains covered by O-12 and Pickup/Handover controls (D-12). |
| **AR-3** | ≈2516 (J), ≈2542 (phase list with C1R), ≈2544 (“idempotency rows belong to their domain phase”; A0-R only for signed commands), ≈2279 (each capability needs a permission predicate and lock-set) | No phase label for the planning replay-key lookup and Record/Evidence finalization; permission predicate not stated there | Permission predicate is **already decided** in LOG-928 (`DISPATCH_MANAGE`, O-11; **[code@HEAD]** `logistics/operations/services.py` grants it to admin/operator/supervisor). Proposal: replay-key lookup = unlocked read after A0-M (serialization by A0-U, ≈2544 “preflight may read a replay hint”); Mission/Revision/Items = new-row inserts; finalization = J-type append with prelocked identities. | Registration of these labels in the crosswalk. D-15 order is not changed. |

**Recorded as historical/benign (no action):** ≈2601 “Shipment PK order exists” is stale and contradicted by ≈2643/2659/3314 (unmarked); ≈3446 “global order OPEN” for User/Membership is addressed by the A0 phase table (≈2360–2378); ≈950 (isolation “unselected”) is scoped to an earlier target; ≈918 “quarantined” does not select a storage; retention statements (≈1387–1389, 1645) concern OP-18 evidence, whereas D-5 is a Planning-specific owner decision and the Planning rows carry no personal data (LOG-937 §9); ≈1090 “stop plan” is outside the Mission/Manifest creation scope; ≈2209/2667/2750 (no DB-enforced immutability claimed) agrees with D-4; ≈3345 T9 does not cover concurrent planners, which T-04/T-08/T-11 here do.

**R-1 status (R3):** resolved with findings recorded; `LOGISTICS_ARCHITECTURE.md` was unchanged **in R3**. In R4 the three findings were decided (§16) and the architecture file was updated. AR-1..AR-3 were architect confirmations; they change no ownership of Stores, Orders, Accounts, Geo or Notifications.

### 15.2 The three gates

- **A — Design Readiness for Bounded Implementation.** The design is complete enough to make an informed decision about authorizing **one bounded, independent** implementation package: (i) every field/contract of that package is specified and traced to a decision; (ii) no open owner decision changes that package’s contents; (iii) documentary tensions affecting it are recorded with a proposed resolution; (iv) its evidence needs and their timing are defined (§9.1). It does **not** mean PostgreSQL behaviour is proven or that any concurrency test passed. **No runtime evidence is required for A.**
- **B — Physical Design Freeze.** The physical design and the contracts that depend on it are confirmed against **real evidence**: generated SQL, constraints, indexes, FK deferral/catalog behaviour and the QA-1/ACC evidence assigned to it in §9.1. Freeze is declared only after that evidence exists. Absence of evidence never counts as confirmation.
- **C — Implementation Authorization.** An independent, explicit, scoped authorization for one named package (including a bounded qualification package QA-1, a BASE characterization, or a WP slice). Neither A nor B authorizes code, migrations, tests or CI. Each of QA-1/BASE/WP-C/WP-D needs its own authorization.

**Non-circular ladder.** A (documents only) → C for BASE and QA-1 (evidence on existing code/scratch DB; no production code) → C for the WP-C slice (acceptance T-10) → B for WP-C → C for the WP-D slice (acceptance T-03/T-07/T-08b/T-09) → B for WP-D. No gate requires evidence that can only exist after the authorization it is meant to justify.

**Historical R3 status snapshot (superseded by R6/R7):** at R3, WP-C Physical Design Freeze was **NO**; WP-D **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; progress **40%**. At that point PO-2 was still open. Current status is recorded in §§10–12 and §§17–19.

---

## 16. Owner architecture decisions recorded in LOG-938-R4 (2026-12-19)

**Documentation only; no implementation authorization.** D-1..D-18, O-01..O-12, U-1..U-9, AD-1, AD-2a, AD-2b, AD-3, PO-4 and PO-6 are unchanged. The text added to `LOGISTICS_ARCHITECTURE.md` is limited to: the exception sentence in the cross-app facts clarification (≈1071), the exception sentence in transaction-boundary rule 8 (≈2432), the updated `MISSION_PLAN_CREATE` crosswalk row (≈2384) and one overlay section before the LOG-934 overlay.

- **AR-1 — Actor identity FK [owner-approved].** An FK to `AUTH_USER_MODEL` is permitted **only** to record the acting user's identity in Logistics audit and operational records; `on_delete=PROTECT` is mandatory. It is **not** a permission for FKs to Membership, Profile, Permission or any other internal Accounts model. Identity, authentication and account-state ownership stay with Accounts; no data-ownership change. Applied here: `MissionPlanningRecord.actor` (§2.1) conforms; no other FK to Accounts is introduced.
- **AR-2 — Read ports under Logistics locks [owner-approved].** Permitted only if the port: (1) is strictly read-only; (2) acquires no new row lock; (3) has no write or side effect; (4) performs no network, object-storage or external callback; (5) runs on the caller's connection and isolation; (6) raises typed, classifiable errors; (7) fails closed when the source is unavailable; (8) does not hide any lock-set/scope expansion. The result is an observation at evaluation time, not a lasting guarantee of Store readiness or order state; Pickup/Handover controls remain. **Scope limits:** no work is defined for Stores, Orders or Accounts; the Store eligibility admission policy is approved by PO-1; its exact Store-owned source contract remains an external prerequisite. VendorOrder policy remains PO-2; its source contract is also an external prerequisite. Applied here: §3.3 and §8.3 are consistent (the Readiness Port satisfies all eight conditions by its LOG-929 contract; satisfaction by the other two sources is yet to be shown when their contracts exist).
- **AR-3 — Mission Planning phase crosswalk [owner-approved].**

| Phase | Placement | Rule |
|---|---|---|
| **MP-R0** — preliminary replay candidate read | after A0-M, before B | unlocked read only; declares no definitive replay; the definitive check happens after full B locking and exact request matching; **not** A0-R; creates no reservation |
| **C1 / C1R** — Mission and Manifest creation | inside the D-15 savepoint | insertion per the approved D-15/D-16 boundary, unchanged |
| **J-MP** — Mission Planning audit finalization | after savepoint release or rollback, in the outer transaction | insert Planning Record then Evidence as the audit-append phase; parent identities already locked/created; Evidence in ascending Shipment PK order; `position` keeps manifest order; an independent, limited subtype that does not alter the meaning of the existing Recovery phase J |

  This is the formal naming of the sequence already used in §3.3 (“preliminary replay-key lookup” = MP-R0; “finalization” = J-MP). No order or boundary changed.

**Historical R4 status snapshot (superseded by R6/R7):** PO-2 was still open at R4. The current open items and gate assessment are stated in §§10–12 and §§17–19. Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**; WP-C/WP-D/WP-E are not authorized or started; progress **40%**.


## 17. PO-1 — Store eligibility admission policy (owner-approved, 2026-12-19)

PO-1 is **RESOLVED** by the owner. The authoritative decision is recorded in [LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md](LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md).

Logistics accepts Store eligibility only on the one explicit positive result defined by the Store-owned closed typed contract. All ordinary non-positive, unknown, missing, invalid, duplicate or out-of-scope results are normal non-audited admission conflicts (409). Logistics must not infer eligibility from Store internals or combine fields such as `is_active` and `lifecycle_status`.

Store eligibility and LOG-929 readiness are independent; both must be positive (`StoreEligible` and `ReadinessOutcome == READY`). Source unavailability or unclassified errors abort the complete WP-D outer transaction, write no audit, and map to InfrastructureFailure/503. The result is point-in-time only; downstream Pickup/Handover checks remain.

The exact source enum/value and source-port implementation are not invented or implemented by PO-1. The Store-owned contract remains an integration prerequisite. The separate persistence question is now resolved by LOG-941-D1: the positive observation is stored once on `MissionPlanningRecord`, not in `MissionPlanningEvidence`. No Stores/Orders/Accounts changes or WP-C/WP-D implementation authorization follows. Existing D-1..D-18, AR-1..AR-3 and transaction boundaries are unchanged.


## PO-2 — VendorOrder operational-state admission policy (owner-approved, 2026-12-19)

**PO-2 is RESOLVED / OWNER-APPROVED as a Logistics policy only.** Mission Planning accepts only `processing`, and only when the consumed Orders contract guarantees that it means the Store has accepted the order and preparation has begun, before dispatch. `pending`, `shipped`, `completed`, `cancelled`, and ordinary unknown/missing/invalid/non-positive results are non-audited admission conflicts (409).

The state name alone is not sufficient. If the Orders contract cannot guarantee the required semantics, Logistics must fail closed; it must not infer acceptance from timestamps, labels, or Orders internals. The required typed VendorOrder operational-state source must be read-only, non-locking, same-connection/same-isolation and satisfy AR-2. The existing locking fulfillment authorization port is not a substitute and must not be called after phase B locks.

Source unavailable or unclassified errors abort the complete WP-D outer transaction, write no audit, and map to 503. This is a point-in-time observation; Pickup/Handover controls remain independent. No Orders work or implementation authorization is implied.

Authoritative policy: [LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md](LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md). PO-2 policy is closed; the exact Orders-owned source contract and non-locking port remain external integration prerequisites.


## 18. PO-2 — VendorOrder operational-state admission policy (owner-approved, 2026-12-19)

PO-2 is **RESOLVED / OWNER-APPROVED as a Logistics policy only**. Mission Planning accepts only `processing`, provided the consumed Orders contract guarantees that this means the Store has accepted the order and preparation has begun, before dispatch. `pending`, `shipped`, `completed`, `cancelled`, and ordinary unknown/missing/invalid/non-positive results are non-audited admission conflicts (409).

The state name alone is insufficient. If the Orders contract cannot guarantee the required semantics, Logistics must fail closed and must not infer acceptance from timestamps, labels or Orders internals. The exact Orders-owned source contract remains an external prerequisite. The required VendorOrder state port must be typed, read-only, non-locking, same-connection/same-isolation and satisfy AR-2. The existing locking fulfillment authorization port is not a substitute and must not be called after phase B locks.

Source unavailable or unclassified errors abort the complete WP-D outer transaction, write no audit, and map to 503. The result is point-in-time; Pickup/Handover controls remain independent. No Orders work or implementation authorization follows.

Authoritative policy: [LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md](LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md).


## 19. LOG-941-D1 — Store eligibility observation persistence (owner-approved, 2026-12-19)

**LOG-941-D1 is OWNER-APPROVED.** The positive Store eligibility observation required by PO-1 is persisted once at the `MissionPlanningRecord` decision level; it is not duplicated in per-Shipment `MissionPlanningEvidence`.

The Record design adds a closed evaluation state (`NOT_EVALUATED` / `EVALUATED_POSITIVE`), the canonical Store ref that was the subject of the actual positive read, the exact opaque positive result code, stable basis code, contract version and Logistics observation timestamp. `NOT_EVALUATED` requires all observation fields NULL; `EVALUATED_POSITIVE` requires all of them. A CREATED record requires a positive observation. A REJECTED_AMBIGUOUS record may preserve a positive observation already received before the later ambiguity; if eligibility was not reached, it records NOT_EVALUATED.

**D-8 is unchanged:** `MissionPlanningRecord.store_ref` remains NULL for every rejected record. `store_eligibility_store_ref` is a separate provenance field identifying the subject of an actual positive Store eligibility read; it does not certify the rejected overall planning decision. Ordinary non-positive eligibility outcomes remain non-audited conflicts under PO-1; source failures still roll back the outer transaction with no audit.

Authoritative decision: [LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md](LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md). The exact Store-owned source contract and its result/basis vocabulary remain external integration prerequisites. Proposed physical field lengths must be checked against that contract before freeze.

This is documentation/design only. No code, model, migration, SQL, test, Django command, CI, workflow, deployment or runtime operation was changed or executed. No Stores/Orders/Accounts work is authorized. Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**; implementation progress remains **40%**.
