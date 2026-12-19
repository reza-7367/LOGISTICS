## LOG-934 — WP-C / WP-D transaction-boundary reconciliation (2026-12-16)

**Status: owner-approved architecture target (LOG-935 / D-14..D-17); documentation only, not implemented.** This entry is an explicit reconciliation overlay for the transaction/savepoint boundary. It does not reopen D-1..D-13, O-01..O-12 or U-1..U-9, and it does not authorize implementation or tests.

Canonical proposal: `LOG-934_WP_C_TRANSACTION_BOUNDARY_AND_ROLLBACK_RECONCILIATION.md`.

- WP-C owns the Planning Record/Evidence persistence schema and migration design.
- WP-D owns the Mission Planning orchestration operation and its outermost PostgreSQL `READ COMMITTED` transaction. D-12's isolation rule applies to that WP-D operation using WP-C persistence; it does not make the WP-C model layer the transaction owner.
- Target phase order: `A0-U → A0-M → replay lookup → B → savepoint { admission + C1 creation } → rejection/success finalization → outer commit`.
- Acquire and verify the complete Shipment set B in ascending PK order **before** the admission/creation savepoint. A0-U, A0-M and B remain held if that savepoint rolls back.
- On the specifically classified ambiguous-data path, roll back only the savepoint, write the rejected Planning Record and Evidence from captured in-memory observations in the still-open outer transaction, commit, and only then return HTTP 409.
- On infrastructure, unclassified integrity, unexpected or commit failure, roll back the outer transaction; do not claim a durable audit record.
- This is a proposed target, not current implementation. The existing Mission helper's nested `@transaction.atomic`, unordered Shipment re-lock query, and missing A0-U implementation remain source-confirmed gaps for WP-D to reconcile.
- PostgreSQL savepoint/FK behavior does not prove a deadlock-free wait graph. Migration 0016's generated DDL/catalog, FK deferral, unique-index waits and commit-time behavior remain qualification gates.
- **Physical Design Freeze: NO. WP-C implementation: not authorized. WP-D/WP-E: not started. Global Implementation Authorization: NO-GO.** No code, migration, SQL, test, CI, workflow, command or deployment was changed or run.

---

> **Owner-approved supersession of historical §10 wording (LOG-935):** §10 items 3–4 below describe the earlier proposal that Shipment locks were taken inside the rolled-back savepoint and re-acquired for Evidence FK checks. That lock-retention description is superseded by LOG-934's proposed model: B is acquired before the savepoint and remains held across rollback and Evidence persistence. §10.1's statement that WP-C owns transaction start is likewise superseded: WP-D owns the outer orchestration transaction; WP-C owns persistence schema only. The D-12 isolation requirement itself remains unchanged. These are documentary target corrections pending owner approval, not proof of implementation.

# LOG-931 — WP-C Physical Design Preflight (MissionPlanningRecord / MissionPlanningEvidence)

Status: **DESIGN PROPOSAL — not implemented.** Date: 2026-12-15.

> **LOG-933 (2026-12-16, base `main` @ `21639532c9af5cc1eb19498c79735c6480d897f9`): U-8 is RESOLVED by owner decision D-12; D-13 (shared internal snapshot serialization for SI-2) is owner-approved.** Both are design decisions only: no code exists for either, nothing is implemented, WP-C implementation remains **not authorized**, Physical Design Freeze remains **NO**, Global Implementation Authorization remains **NO-GO**. Earlier statements below that U-8 is open, or that a "public helper" might be needed for SI-2, are historical and superseded (§6.5, §10.1, §13).

> **Owner decisions recorded (2026-12-15, LOG-932):** D-1..D-11 are **owner-approved** (§13). **Q-13 is RESOLVED — owner approved** (five Port reason codes, LOG-929 §8.1). The record-level and evidence-level reason catalogs are now **separate** (§6). ~~U-8 (isolation level) remains OPEN.~~ *(Superseded 2026-12-16: U-8 was resolved by D-12, LOG-933.)* This approval authorizes **no implementation and no tests**: Physical Design Freeze **NO**, Global Implementation Authorization **NO-GO**, WP-C implementation **not authorized**, WP-D/WP-E not started. Earlier proposal wording below is kept as history and marked superseded where it differs (e.g. the former single "one catalog" rule, the open status of Q-13 and the open status of U-8).
Base: `main` @ `2a432424a91c609337c484215fb2e38bcb047a89` (verified; merge of PR #79). Reference design: `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` (with its review corrections).
**Physical Design Freeze: NO** (until the architect's final approval). **Global Implementation Authorization: NO-GO.** WP-C implementation is **not authorized**; WP-D and WP-E are not started; O-09 and O-12 are out of scope; `LOGISTICS_ARCHITECTURE.md` is unchanged. O-01..O-12 are not reopened. SI-1 stays withdrawn.

Evidence classes: **[code]** read from `main`; **[inference]** source reasoning; **[PG-doc]** documented PostgreSQL/Django behaviour, **not executed here**; **[proposal]** new design. No lock graph is claimed proven; no deadlock-freedom is claimed.

---

## 1. Status and base
`git rev-parse origin/main` = `2a43242…`, working tree clean at branch creation. LOG-930's design is merged. Nothing described below exists in code.

## 2. Findings from the current code ([code], `main` @ `2a43242`)

| # | Finding | Files |
|---|---|---|
| F-1 | `Mission` has no actor field; `idempotency_key` is globally unique; QuerySet blocks `update/delete/bulk_create/bulk_update`; `save()` guards identity; `delete()` raises. | `logistics/missions/models.py` |
| F-2 | `create_mission_with_manifest` is `@transaction.atomic`, locks Shipments with `select_for_update().filter(reference__in=refs)` **without `order_by`**, has no single-Store and no readiness check, and has **no production caller** (tests only). | `logistics/missions/services.py` |
| F-3 | Existing code that needs ordered Shipment locks does it by an unlocked pre-read of PKs, then `select_for_update().filter(pk__in=…).order_by("pk")`, then verifies the locked set (`dispatch.py`, `assignment_services.py`), "Shipment(s) first, then Mission". | `logistics/missions/dispatch.py:47-55`, `assignment_services.py:49` |
| F-4 | `Shipment`: `source_authorization_uuid_ref` (UUID, unique) vs `source_authorization_ref` (**legacy Orders integer-PK string**, unique); `source_vendor_order_ref`, `source_order_ref`, `source_store_ref` (CharField 64, **any string** accepted by `_ref()`); `source_generation` ≥ 1 (DB check); `source_snapshot_sha256`. | `logistics/shipments/models.py:24-38` |
| F-5 | `resolve_or_create_shipment` verifies the hash over `_canonical_snapshot` bytes (`json.dumps(sort_keys, compact, ensure_ascii=False, allow_nan=False)`) and the four snapshot equalities `order.id`, `vendor_order.id`, `vendor_order.store_id`, `store.id` against the columns. `_canonical_snapshot` (with its validator `_assert_json_value`) and `snapshot_ref` are private/local helpers **today** (current code fact; D-13 approves moving the serialization logic into one shared internal module, which does not exist yet). | `logistics/shipments/services.py:47-55,127-130,155-184` |
| F-6 | `has_permission` is a **non-locking** read of `actor.is_active` (from the request-loaded object) and `LogisticsOperationsMembership.objects.get(user_id=…)`; roles `LOGISTICS_ADMIN`, `DISPATCH_OPERATOR`, `DISPATCH_SUPERVISOR`, `LOGISTICS_AUDITOR`; `DISPATCH_MANAGE` granted to the first three. | `logistics/operations/services.py:25-40`, `dispatch_views.py:73` |
| F-7 | **No Logistics code locks the actor's `User` row.** Membership is locked `FOR UPDATE` only in `grant_or_update_membership` and `integrations/recovery.py:289`. A0-U exists only as a documented target in `LOGISTICS_ARCHITECTURE.md`, not in code. | grep of `select_for_update` |
| F-8 | Stores locks `User` rows: `User.objects.select_for_update()` (`FOR UPDATE`) at `stores/services.py:321,375`, and `select_for_update(no_key=True)` (`FOR NO KEY UPDATE`) at line 508. | `stores/services.py` |
| F-9 | Audit pattern: `LogisticsOperationsRecoveryAudit` — `actor` FK `PROTECT`, `actor_role` CharField(32), scalar refs, `IMMUTABLE_FIELDS` tuple, QuerySet raising on update/delete/bulk, `delete()` raises. Django-layer only. | `logistics/operations/models.py:48-100` |
| F-10 | Migration `0015` (latest) installs PostgreSQL trigger guards via `RunPython` that returns early when `connection.vendor != "postgresql"`; non-PostgreSQL keeps Django-layer guards only. Dependencies of earlier migrations use `swappable_dependency(settings.AUTH_USER_MODEL)` (`0005`, `0006`, `0010`). | `logistics/migrations/0015…`, `0005…` |
| F-11 | Stack: Django **6.1.3**, psycopg **3.3.8**, `django.contrib.gis.db.backends.postgis`; CI image `postgis/postgis:18-3.6`; `CheckConstraint` in this repo uses the `condition=` keyword. `ATOMIC_REQUESTS` not set. | `requirements.txt`, `FreshMarket/settings.py`, workflows |
| F-12 | Constraint names in existing migrations are ≤ 63 characters (e.g. `log_handoff_exact_predecessor`); Django `models.Index` names are limited to 30 characters. | migrations 0002/0014 |

### 2.1 Discrepancies between LOG-930 assumptions and current code / LOG-929 (to be corrected by this design)

Identifiers `CORR-01`..`CORR-05` denote **discrepancy corrections** only. `D-1`..`D-11` are reserved exclusively for **owner decisions** (§13). *(Earlier revision of this table used `D-1`..`D-5`; those are superseded by `CORR-01`..`CORR-05`.)*

| # | LOG-930 said | Actual | Resolution in this document |
|---|---|---|---|
| CORR-01 | `verified_readiness_store_ref` set for `READY`, `NOT_READY`, `NOT_RECORDED`, **`AUTHORIZATION_NOT_ACTIVE`**. | LOG-929 §4.2: the port returns `store_ref` only for `READY`/`NOT_READY`/`NOT_RECORDED`; `AUTHORIZATION_NOT_ACTIVE` carries no `store_ref`. | Verified ref is non-null for exactly those three outcomes (§4.2 rules). |
| CORR-02 | `mismatch_fields` allowed names: `authorization_uuid_ref`, `vendor_order_ref`, `store_ref`, `generation` (max 4). | LOG-929 `mismatch` lists only `vendor_order`, `store`, `generation`; the authorization UUID is the lookup key and cannot mismatch. | Closed set is **3** names; representation reconsidered (§5). The "≤ 4" bound is looser than the contract and is not needed. |
| CORR-03 | Shipment-derived port inputs are valid. | The port rejects non-canonical refs (`^[1-9][0-9]*$`) with `ReadinessPortInputError` (caller error), but `Shipment.source_*_ref` accepts any string (F-4). A legacy Shipment with a non-canonical ref would surface as a **caller error** for what is really data ambiguity. | Classified as source-data inconsistency, audited (Q-12, §6, owner decision D-11); no silent assumption. |
| CORR-04 | A0-U exists as a lock to rely on for the actor FK. | Not in code (F-7). | Q-8 answered as "not today"; requirement stays for WP-D (§7). |
| CORR-05 | Single reason code `SHIPMENT_SOURCE_IDENTITY_INCONSISTENT` for SI-2/SI-3. | SI-2 is a hash mismatch, SI-3 an identity mismatch: different causes. | Two codes proposed (§6, Q-6). |

## 3. Physical design — `MissionPlanningRecord` (**[proposal]**)

Table `logistics_missionplanningrecord`. Owner: Logistics. Module `logistics/missions/planning_models.py` (registered in the `logistics/models.py` facade). No `updated_at`; rows are write-once.

> **Provisional physical lengths — not frozen:** the proposed `varchar(64)` lengths for `store_eligibility_result_code` and `store_eligibility_basis_code`, and `varchar(32)` for `store_eligibility_contract_version`, are placeholders only. Before Physical Design Freeze, compare them with the exact versioned Store eligibility contract and adjust the schema lengths if required. Never truncate, clip, or silently normalize source-owned codes or versions to fit these limits; an incompatible value is a contract/schema qualification blocker.

| Field | Django | PostgreSQL | null / blank / default | Max / values | Notes |
|---|---|---|---|---|---|
| `id` | auto `BigAutoField` (project default) | `bigint` identity | — | — | Existing project default; to be confirmed against `DEFAULT_AUTO_FIELD`. |
| `reference` | `UUIDField(unique=True, default=uuid4, editable=False)` | `uuid` + unique index | NOT NULL | — | Public identity. |
| `actor` | `ForeignKey(AUTH_USER_MODEL, PROTECT, related_name="logistics_mission_planning_records")` | `bigint` FK | NOT NULL | — | Owner Accounts (reference only). |
| `actor_role` | `CharField(32, choices=LogisticsOperationsMembership.Role)` | `varchar(32)` | NOT NULL, no blank | 4 values, ≤ 19 chars | Snapshot at decision time. DB `CHECK IN` the four roles (§4). |
| `outcome` | `CharField(24, choices)` | `varchar(24)` | NOT NULL | `CREATED`, `REJECTED_AMBIGUOUS` (≤ 18) | DB `CHECK IN`. |
| `mission` | `OneToOneField(Mission, PROTECT, null=True, related_name="planning_record")` | `bigint` unique FK | NULL allowed | — | PG unique index permits many NULLs. |
| `store_ref` | `CharField(64, null=True)` | `varchar(64)` | NULL allowed | canonical positive decimal | **See §3.1; D-8 remains unchanged.** |
| `store_eligibility_evaluation` | `CharField(24, choices)` | `varchar(24)` | NOT NULL | `NOT_EVALUATED`, `EVALUATED_POSITIVE` | LOG-941-D1; decision-level Store observation. |
| `store_eligibility_store_ref` | `CharField(64, null=True)` | `varchar(64)` | NULL by state | canonical positive decimal | Store input to the actual positive observation; separate from D-8 `store_ref`. |
| `store_eligibility_result_code` | `CharField(64, null=True)` | `varchar(64)` | NULL by state | opaque Store-owned positive result code | Exact positive contract result; no Logistics-invented enum. |
| `store_eligibility_basis_code` | `CharField(64, null=True)` | `varchar(64)` | NULL by state | opaque stable basis code | Store-owned, versioned semantics. |
| `store_eligibility_contract_version` | `CharField(32, null=True)` | `varchar(32)` | NULL by state | opaque contract version | Must match the source contract. |
| `store_eligibility_observed_at` | `DateTimeField(null=True)` | `timestamptz` | NULL by state | — | Logistics observation time, not source evaluation time. |
| `request_correlation` | `UUIDField(unique=True, editable=False)` | `uuid` + unique | NOT NULL, **no default** (caller supplies) | — | One per invocation. |
| `request_fingerprint` | `CharField(64)` | `varchar(64)` | NOT NULL | `^[0-9a-f]{64}$` | DB regex check. |
| `request_fingerprint_version` | `PositiveSmallIntegerField(default=1)` | `smallint` | NOT NULL | ≥ 1 | New (Q-2). |
| `client_idempotency_key` | `CharField(128)` | `varchar(128)` | NOT NULL, no blank | 1..128 after strip | DB `CHECK char_length BETWEEN 1 AND 128`; service strips (Django cannot enforce "stripped" in the DB). |
| `rejection_reason_code` | `CharField(64, null=True)` | `varchar(64)` | NULL for `CREATED` | catalog (§6), ≤ 35 | DB `CHECK IN` catalog (owner decision D-6). |
| `created_at` | `DateTimeField(auto_now_add=True)` | `timestamptz` | NOT NULL | — | |

### 3.1 `store_ref` (Q-7) — recommended definition
- **`CREATED`:** NOT NULL; equals the single `source_store_ref` shared by all resolved Shipments **and** the `verified_readiness_store_ref` of every evidence row (service-enforced; a cross-row equality cannot be a CHECK without a trigger).
- **`REJECTED_AMBIGUOUS`:** **always NULL in V1** (D-8). The Shipments' own Store references remain queryable per row in `MissionPlanningEvidence.shipment_store_ref`. DB check: `outcome='CREATED' OR store_ref IS NULL`, and `outcome<>'CREATED' OR store_ref IS NOT NULL`.
- **LOG-941-D1 does not relax D-8.** If a positive Store eligibility observation occurred before a later ambiguity, its subject is retained in the separate `store_eligibility_store_ref` field; this is provenance for that actual source observation, not a claim that the rejected planning decision established a valid overall Store identity. The field is NULL when eligibility was not evaluated.

### 3.2 Store eligibility observation (LOG-941-D1, owner-approved)

The five observation fields above are a single Record-level group; do not copy them into `MissionPlanningEvidence`. State shape:
- `NOT_EVALUATED` ⇒ Store ref, result code, basis code, contract version and observed-at are all NULL.
- `EVALUATED_POSITIVE` ⇒ all five are NOT NULL and refer to the same canonical Store input.
- `CREATED` ⇒ `EVALUATED_POSITIVE` and `store_eligibility_store_ref = store_ref`.
- `REJECTED_AMBIGUOUS` ⇒ either state is allowed; preserve a positive observation if it was actually received before the later ambiguity. `store_ref` itself remains NULL for every rejected record under D-8.

The exact source result/basis/version vocabulary and physical maximum lengths must be validated against the eventual Store-owned contract before freeze. No raw payload or free text is stored. Full decision: [LOG-941](LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md).

## 4. Physical design — `MissionPlanningEvidence`

Table `logistics_missionplanningevidence`. One row per **resolved** Shipment; unresolved references create no row.

| Field | Django | PostgreSQL | null | Max / values | Notes |
|---|---|---|---|---|---|
| `planning_record` | `FK(MissionPlanningRecord, PROTECT, related_name="evidence")` | `bigint` FK | NOT NULL | — | |
| `shipment` | `FK("logistics.Shipment", PROTECT, related_name="mission_planning_evidence")` | `bigint` FK | NOT NULL | — | |
| `position` | `PositiveIntegerField` | `integer` | NOT NULL | ≥ 1 | Manifest position. |
| `shipment_reference` | `UUIDField` | `uuid` | NOT NULL | — | |
| `shipment_authorization_uuid_ref` | `UUIDField` | `uuid` | NOT NULL | — | Shipment's `source_authorization_uuid_ref`. |
| `shipment_vendor_order_ref` | `CharField(64)` | `varchar(64)` | NOT NULL | ≤ 64 | **Not** forced canonical (Shipment allows any string; CORR-03). |
| `shipment_store_ref` | `CharField(64)` | `varchar(64)` | NOT NULL | ≤ 64 | Shipment's own value. |
| `generation` | `PositiveIntegerField` | `integer` | NOT NULL | ≥ 1 | |
| `shipment_source_snapshot_sha256` | `CharField(64)` | `varchar(64)` | NOT NULL | `^[0-9a-f]{64}$` | Hash only; no snapshot copy. |
| `readiness_evaluation` | `CharField(40, choices)` | `varchar(40)` | NOT NULL | `EVALUATED`, `NOT_EVALUATED`, `AFFECTED_BY_SOURCE_INCONSISTENCY` (≤ 32) | |
| `readiness_outcome` | `CharField(32, null=True, choices)` | `varchar(32)` | NULL unless `EVALUATED` | six port outcomes (≤ 24) | |
| `readiness_revision` | `PositiveIntegerField(null=True)` | `integer` | see rules | ≥ 1 | |
| `readiness_recorded_at` | `DateTimeField(null=True)` | `timestamptz` | see rules | — | Audit metadata (U-6). |
| `verified_readiness_store_ref` | `CharField(64, null=True)` | `varchar(64)` | see rules | canonical decimal | Verified only. |
| `diagnostic_code` | `CharField(64, blank=True, default="")` | `varchar(64)` | NOT NULL, may be empty | catalog (§6) or empty (≤ 35) | One stable code, no names/values. |
| mismatch representation | **see §5** | | | | |
| `created_at` | `DateTimeField(auto_now_add=True)` | `timestamptz` | NOT NULL | | |

### 4.2 Readiness-evidence shape (per row; all expressible as DB `CHECK`s on the row itself)
1. `readiness_evaluation='EVALUATED'` ⇔ `readiness_outcome IS NOT NULL`.
2. `readiness_revision` and `readiness_recorded_at` are NOT NULL **iff** `readiness_outcome IN ('READY','NOT_READY')`.
3. `verified_readiness_store_ref` is NOT NULL **iff** `readiness_outcome IN ('READY','NOT_READY','NOT_RECORDED')` (corrects CORR-01).
4. `UNKNOWN_AUTHORIZATION`, `IDENTITY_MISMATCH`, `AUTHORIZATION_NOT_ACTIVE`: revision, recorded_at, verified Store ref all NULL.
5. `NOT_EVALUATED` / `AFFECTED_BY_SOURCE_INCONSISTENCY`: all readiness columns NULL. `AFFECTED_BY_SOURCE_INCONSISTENCY` is used **only** for a Shipment named in a port `ReadinessSourceInconsistent`; its `diagnostic_code` is the **exact Port reason code** for that Shipment (one of the five LOG-929 §8.1 codes), **not** the generic record-level `READINESS_SOURCE_INCONSISTENT` *(supersedes the earlier rule that stored the generic code)*. `NOT_EVALUATED` has an empty `diagnostic_code`, **except** the Shipment that failed a local pre-port source check (SI-2, SI-3 or the canonical-reference check), whose `diagnostic_code` is that check's code. For `EVALUATED` rows `diagnostic_code` is `READINESS_UNKNOWN_AUTHORIZATION` for outcome `UNKNOWN_AUTHORIZATION`, `READINESS_IDENTITY_MISMATCH` for `IDENTITY_MISMATCH`, and empty otherwise. These pairings are expressible as a DB CHECK (part of `log_mpe_readiness_shape`).
6. **Mismatch flags (Option C).** `readiness_outcome='IDENTITY_MISMATCH'` ⇔ **at least one** of `mismatch_vendor_order`, `mismatch_store`, `mismatch_generation` is TRUE. For every other state (every other outcome, and `NOT_EVALUATED` / `AFFECTED…` where the outcome is NULL) **all three flags are FALSE**. No flag may be TRUE outside `IDENTITY_MISMATCH`. Enforced by `log_mpe_mismatch_flags` (§7). This rule is the approved design: **Option C is owner-approved (D-2)**, so the three Boolean fields are the selected representation. *(Superseded wording: an earlier draft said a different database rule would be needed if the owner chose Option B or A; that contingency no longer applies.)*

What the DB **cannot** check without a trigger: that the Store ref equals the Shipment's, that a position set is contiguous or equals the manifest, that the evidence count equals the record's Shipment count, and that a `CREATED` record's evidence is all `READY`. These are **service-level** invariants (acceptance tests, §11), not database guarantees.

## 5. Mismatch representation and JSON/PostgreSQL analysis (Q-10)

> **Current authoritative state:** **Option C is owner-approved (D-2, 2026-12-15).** The three independent Boolean fields `mismatch_vendor_order`, `mismatch_store` and `mismatch_generation` are the selected design. Options A and B below are **historical alternatives**, kept only for the rationale; they are not pending choices.

LOG-929 defines a closed set of three names (`vendor_order`, `store`, `generation`). Options:

| Option | Shape | What PostgreSQL can enforce | Gaps |
|---|---|---|---|
| **A** JSONB array | `JSONField(default=list)` | `jsonb_typeof(col)='array'`; `jsonb_array_length(col) <= 3`; `col <@ '["vendor_order","store","generation"]'::jsonb` (every element in the allowed set) **[PG-doc]** | **No-duplicates is not enforceable in a CHECK**: containment is set-like (`["store","store"] <@ [...]` is true) and a CHECK cannot contain a subquery **[PG-doc]**. Only a user-defined IMMUTABLE SQL function (separate guard migration) or `save()` could reject duplicates. |
| **B** smallint bitmask | `PositiveSmallIntegerField(default=0)` | `CHECK 0 <= mask <= 7` — total enforcement of range; no duplicates by construction | Opaque to readers; bit→name map lives in code (documented constants). |
| **C** three booleans — **APPROVED (D-2)** | `mismatch_vendor_order`, `mismatch_store`, `mismatch_generation` (`BooleanField(default=False)`) | Everything: only three states, no duplicates, no other names, shape check ("any true ⇒ outcome IDENTITY_MISMATCH") | Three columns; adding a name needs a migration. |

**Historical recommendation, now approved as D-2: Option C.** It gives true database guarantees with no JSON-specific risk, queries cleanly, and matches the contract's closed set. Django/PostgreSQL concerns for Option A that drive this: (a) validation in `save()` or a form does not protect raw SQL or `bulk` bypass paths; (b) Django 6.1 needs a custom `Func` for `jsonb_array_length`/`<@` inside `CheckConstraint`, and JSON literals in DDL CHECKs need explicit `::jsonb` casts — an area where migration drift (`makemigrations --check` differences) is a known risk and which was **not tested here**; (c) no duplicate guarantee. **Decision D-2 (approved 2026-12-15): Option C.** Options A and B are not selected. Historical note: no claim of DB-level uniqueness could have been made for A without a separate SQL function.

## 6. Reason-code catalogs — record level and evidence level (**separate**; approved D-6, Q-13)

*(Supersedes the earlier text of this section, which said both fields draw from one catalog.)* The two fields now have **two separately defined catalogs**. They overlap but are **not identical**, and no rule or test may require them to be identical. Lengths ≤ 64 (longest code 35 characters).

### 6.1 Record-level catalog — `MissionPlanningRecord.rejection_reason_code` (six codes; DB CHECK `log_mpr_reason_enum`)
| Code | Source |
|---|---|
| `READINESS_UNKNOWN_AUTHORIZATION` | port outcome `UNKNOWN_AUTHORIZATION` |
| `READINESS_IDENTITY_MISMATCH` | port outcome `IDENTITY_MISMATCH` |
| `READINESS_SOURCE_INCONSISTENT` | any `ReadinessSourceInconsistent` (general cause; exact cause is on the evidence rows) |
| `SHIPMENT_SNAPSHOT_HASH_MISMATCH` | SI-2 |
| `SHIPMENT_SNAPSHOT_IDENTITY_MISMATCH` | SI-3 |
| `SHIPMENT_SOURCE_REF_NONCANONICAL` | pre-port canonical-reference check (Q-12, D-11) |

The record-level CHECK permits **only** these six codes (and NULL for `CREATED`, per `log_mpr_outcome_shape`).

### 6.2 Evidence-level diagnostic catalog — `MissionPlanningEvidence.diagnostic_code` (ten codes plus empty string; DB CHECK `log_mpe_enums`)
| Code | Used when |
|---|---|
| `READINESS_UNKNOWN_AUTHORIZATION` | `EVALUATED` row with outcome `UNKNOWN_AUTHORIZATION` |
| `READINESS_IDENTITY_MISMATCH` | `EVALUATED` row with outcome `IDENTITY_MISMATCH` (+ mismatch flags) |
| `SHIPMENT_SNAPSHOT_HASH_MISMATCH` | failing Shipment, SI-2 (`NOT_EVALUATED`) |
| `SHIPMENT_SNAPSHOT_IDENTITY_MISMATCH` | failing Shipment, SI-3 (`NOT_EVALUATED`) |
| `SHIPMENT_SOURCE_REF_NONCANONICAL` | failing Shipment, canonical-reference check (`NOT_EVALUATED`) |
| `AUTHORIZATION_STATUS_UNSUPPORTED` | `AFFECTED_BY_SOURCE_INCONSISTENCY`, exact Port code (LOG-929 §8.1) |
| `READINESS_ROW_STORE_MISMATCH` | same |
| `READINESS_ROW_STATUS_UNSUPPORTED` | same |
| `READINESS_ROW_REVISION_INVALID` | same |
| `READINESS_DUPLICATE_LATEST_REVISION` | same |
| *(empty string)* | not applicable: `EVALUATED` rows with other outcomes and `NOT_EVALUATED` rows with no local failure |

`READINESS_SOURCE_INCONSISTENT` is **not** an evidence-level code: it is the record-level general cause; the evidence row carries the exact Port code.

### 6.3 Service-level mapping (must agree with the CHECKs)
- Port `UNKNOWN_AUTHORIZATION` / `IDENTITY_MISMATCH` → record code of the same name; evidence code of the same name on that row.
- `ReadinessSourceInconsistent` → record `READINESS_SOURCE_INCONSISTENT`; each affected Shipment (matched by Authorization UUID from the exception's `(UUID, code)` pairs, LOG-929 §8.1) → `AFFECTED_BY_SOURCE_INCONSISTENCY` with `diagnostic_code` = that exact Port code; every other Shipment of the batch → `NOT_EVALUATED`, empty code; no readiness outcome is fabricated.
- Local checks → record code = first failure in the fixed order: per Shipment in manifest order, SI-2, SI-3, canonical-reference check; only if all local checks passed are port results considered (port outcomes in manifest order). Evidence carries each failing Shipment's first failing local check.
- `ReadinessSourceUnavailable` → no record, no evidence (infrastructure; whole transaction rolls back, 503).
- Adding or changing any code requires architecture review and **synchronized** updates to LOG-929 §8.1 (Port codes), this section and the CHECK proposal.

### 6.4 Q-13 (RESOLVED — owner approved, 2026-12-15)
The Port reason-code contract is defined in `LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md` §8.1. The earlier statements here that the value set was undefined, that only `READINESS_SOURCE_INCONSISTENT` is stored, and that Q-13 blocks authorization are **superseded**.

### 6.5 SI-2 canonical serialization (D-13, owner-approved 2026-12-16)
*(Supersedes the earlier D-7 wording that left serialization exposure to a future decision and mentioned a possible "public helper".)*
1. Snapshot canonical serialization has **exactly one internal shared implementation**. The current `logistics/shipments/services.py` path and the future WP-C path must both use it. **No independent or copied serialization is acceptable in WP-C.**
2. Proposed module: `logistics/shipments/snapshot_serialization.py`. The function stays **internal**: it is not a public Logistics API and not a cross-application contract.
3. Current semantics are preserved **without semantic change** (they are the existing behaviour of `_canonical_snapshot` and `_assert_json_value` in `logistics/shipments/services.py:27-55`): the value must be a JSON object (dict); JSON-value validation (string keys, finite numbers, only JSON types); `json.dumps(..., ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)`; UTF-8 encoding. Moving the code must keep the same accepted/rejected inputs and the same bytes.
4. SI-2 computes SHA-256 over **those same canonical bytes** and compares it with the Shipment's stored `source_snapshot_sha256`. A mismatch is recorded with the independent code `SHIPMENT_SNAPSHOT_HASH_MISMATCH`.
5. SI-3 is unchanged: an independent check of the four equalities defined in LOG-930/LOG-931 (`order.id`, `vendor_order.id`, `vendor_order.store_id`, `store.id` against the immutable Shipment columns).
6. Status: **design decision only.** The module does not exist; `_canonical_snapshot` is still private in `logistics/shipments/services.py` (current code). No code was changed by LOG-933.

## 7. Constraints and indexes (names ≤ 30 characters for indexes; all ≤ 63)

| Table | Name | Kind | Definition |
|---|---|---|---|
| Record | `log_mpr_outcome_shape` | CHECK | `(outcome='CREATED' AND mission_id IS NOT NULL AND rejection_reason_code IS NULL AND store_ref IS NOT NULL) OR (outcome='REJECTED_AMBIGUOUS' AND mission_id IS NULL AND rejection_reason_code IS NOT NULL AND store_ref IS NULL)` |
| Record | `log_mpr_outcome_enum` / `log_mpr_role_enum` / `log_mpr_reason_enum` | CHECK | `IN (…)` lists; `log_mpr_reason_enum` contains **only** the six record-level codes of §6.1 |
| Record | `log_mpr_fingerprint_hex` | CHECK | `request_fingerprint ~ '^[0-9a-f]{64}$'` (Django `__regex`) |
| Record | `log_mpr_key_length` | CHECK | `char_length(client_idempotency_key) BETWEEN 1 AND 128` |
| Record | `log_mpr_fp_version_positive` | CHECK | `request_fingerprint_version >= 1` |
| Record | `log_mpr_store_canonical` | CHECK | `store_ref IS NULL OR store_ref ~ '^[1-9][0-9]*$'` (verified refs are canonical, U-7) |
| Record | `log_mpr_store_eligibility_shape` | CHECK | `NOT_EVALUATED` ⇒ all five observation fields NULL; `EVALUATED_POSITIVE` ⇒ all five NOT NULL; CREATED additionally requires `store_eligibility_store_ref = store_ref` |
| Record | `log_mpr_store_eligibility_enum` | CHECK | `store_eligibility_evaluation IN ('NOT_EVALUATED','EVALUATED_POSITIVE')` |
| Record | `log_mpr_eligibility_store_canonical` | CHECK | `store_eligibility_store_ref IS NULL OR store_eligibility_store_ref ~ '^[1-9][0-9]*
| Record | `log_mpr_actor_key_created_uniq` (30) | partial UNIQUE index | `(actor_id, client_idempotency_key) WHERE outcome='CREATED'` — a **unique index**, checked immediately (not deferrable) **[PG-doc]** |
| Record | `log_mpr_correlation_uniq` | UNIQUE | `request_correlation` |
| Record | (implicit) | UNIQUE | `reference`; `mission_id` (OneToOne) |
| Record | `log_mpr_actor_created_idx` | INDEX | `(actor_id, created_at)` — Django's automatic FK index on `actor_id` becomes redundant; optional `db_index=False` on the FK (minor) |
| Record | `log_mpr_outcome_created_idx` | INDEX | `(outcome, created_at)` |
| Record | `log_mpr_store_created_idx` | INDEX | `(store_ref, created_at)` (CREATED rows only populate it) |
| Evidence | `log_mpe_record_ship_uniq` | UNIQUE | `(planning_record_id, shipment_id)` |
| Evidence | `log_mpe_record_pos_uniq` | UNIQUE | `(planning_record_id, position)` |
| Evidence | `log_mpe_pos_gen_positive` | CHECK | `position >= 1 AND generation >= 1` |
| Evidence | `log_mpe_readiness_shape` | CHECK | rules 1–5 of §4.2 (rule 6 is the separate `log_mpe_mismatch_flags`) |
| Evidence | `log_mpe_enums` | CHECK | `IN (…)` for `readiness_evaluation`, `readiness_outcome`, and `diagnostic_code` (the ten evidence-level codes of §6.2 or empty; **not** the record-level list and **without** `READINESS_SOURCE_INCONSISTENT`) |
| Evidence | `log_mpe_mismatch_flags` | CHECK | `(readiness_outcome='IDENTITY_MISMATCH' AND (mismatch_vendor_order OR mismatch_store OR mismatch_generation)) OR ((readiness_outcome IS NULL OR readiness_outcome<>'IDENTITY_MISMATCH') AND NOT mismatch_vendor_order AND NOT mismatch_store AND NOT mismatch_generation)` — Option C only (§5) |
| Evidence | `log_mpe_hash_hex` | CHECK | `shipment_source_snapshot_sha256 ~ '^[0-9a-f]{64}$'` |
| Evidence | `log_mpe_verified_store_canon` | CHECK | `verified_readiness_store_ref IS NULL OR … ~ '^[1-9][0-9]*$'` |
| Evidence | `log_mpe_ship_created_idx` | INDEX | `(shipment_id, created_at)` (FK index on `shipment_id` also automatic) |

All names are `<30` for indexes and `<63` otherwise (computed: longest index name 27, longest constraint name 30). The conditional unique **cannot** be deferrable and cannot be an `ON CONFLICT` target without matching the predicate; services must handle `IntegrityError` inside a savepoint (LOG-930 §7.3).

**Record-level cross-row gaps (service-only, stated):** a record's evidence rows are not DB-checked to exist or be complete; a `CREATED` record could be inserted without evidence by raw SQL. A trigger could close this (D-4).

## 8. Migration design (**not created**)

- Number **`0016`** (verified: latest is `0015_courier_custody_database_guards`).
- `dependencies = [("logistics", "0015_courier_custody_database_guards"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]` (pattern of `0005`/`0006`/`0010`).
- Order: `CreateModel MissionPlanningRecord` (fields, then constraints/indexes via `options`) → `CreateModel MissionPlanningEvidence` (FKs to record and `logistics.Shipment`) → constraints. `Mission`, `Shipment` untouched. No `RunPython`/`RunSQL` in this migration (a trigger is a separate later migration, D-4).
- Constraint/index naming: as §7; explicit names, never auto-generated.
- **No backfill.** No historical Mission receives an invented Planning Record or actor.
- **Reverse migration:** additive forward step; `migrate logistics 0015` drops both tables. **If any Planning Record or Evidence row exists, this destroys audit evidence and is not an ordinary rollback**; it requires separate explicit owner authorization and a preservation plan (export of both tables) first. Only reversing on empty tables carries no evidence loss.
- Verification at implementation time (not run now): `makemigrations --check`, PostgreSQL migrate forward/back on an empty database; manual-only CI per policy.

## 9. Q-1 … Q-11 (and new Q-12/Q-13/Q-14)

| Q | Current code | Risk | Recommended answer | Alternatives (consequence) | Owner decision? |
|---|---|---|---|---|---|
| **Q-1** Mission without Record | F-2: service has no caller; tests create Missions directly. | Missions invisible to the audit trail; later operators cannot tell who created them. | Accept for legacy/test paths; WP-D entry is the only operator path; add an explicit statement that `planning_record` is absent for legacy. Revisit restricting direct calls after WP-D. | Restrict service to be private now (breaks 7 test files + `orders/tests.py` and violates "do not change the service"). | Yes (D-1: accept absence for legacy). |
| **Q-2** Fingerprint | Service compares manifest snapshot only. | Silent divergence if canonicalization changes. | SHA-256 of canonical JSON (`sort_keys`, compact, `ensure_ascii=False`, as `_canonical_snapshot`) of `{"schema":"…request/v1","shipment_references":[ordered canonical UUID strings]}`; excludes actor, key, correlation; add `request_fingerprint_version` (=1). Replay requires equal version **and** fingerprint; a different version is treated as a different request. | No version column (a future change would break replay comparisons silently). | Decided (D-3). Note: if the request-fingerprint canonical JSON is produced by code, it must not introduce a copied serializer (D-13 spirit); whether it reuses the shared function or is a separately defined, versioned format is left to the implementation design for architect review. |
| **Q-3** Replay by inactive/unauthorized actor | `has_permission` denies inactive actor/membership (F-6). | A formerly authorized actor retrieving a Mission. | **Deny**: authorization is rechecked first (A0 under lock in WP-D); replay is allowed only for a currently authorized actor. Reading history is a separate (audit) permission, not replay. | Allow replay for audit convenience (weakens O-03). | No, follows O-03; confirm. |
| **Q-4** PG immutability trigger | Django-layer only; precedent `0015` installs triggers (F-10). | Raw SQL/ORM bypass can rewrite/delete audit rows; triggers do not stop `TRUNCATE` (needs a statement trigger), superusers, or DDL. | Not in the first slice; **separate hardening migration** before pilot/production, mirroring `0015` (BEFORE UPDATE OR DELETE, plus TRUNCATE guard), with its own review. Until then, no DB-level immutability claim. | Include now (larger first slice, trigger-testing burden); never (audit evidence stays bypassable). | **Yes** |
| **Q-5** Retention/archive | None. | Unbounded growth; `PROTECT` blocks deleting actors/Shipments/Missions with history. | Retain indefinitely; no purge; archival needs its own design and owner approval; rows are small (scalars/hashes). | TTL/purge (conflicts with immutability/PROTECT). | **Yes** |
| **Q-6** SI-2/SI-3 | F-5: both checks exist only at Shipment creation. | Out-of-band tampering undetected; extra reads/hash per Shipment (cap 20, O-04 → negligible). | Evaluate **after** B locks on the locked rows: SI-2 recompute hash over the stored snapshot using the same canonicalization (**superseded by D-13:** the serialization comes from the single shared internal module approved in D-13, §6.5 — not a public helper and not a copy); SI-3 the four equalities. Two codes (§6); the canonical-reference check (Q-12) runs with them, before any port call. Failure ⇒ audited rejection. | Skip SI checks entirely (loses tamper detection); fold into one code. | Decided (D-7, D-13) |
| **Q-7** `store_ref` on rejections | — | Unverified identity shown as verified. | NULL for all rejections in V1 (§3.1); per-Shipment own refs live on evidence. | Populate when Shipments agree. | Yes |
| **Q-8** A0-U coverage | **F-7: no code locks `User`.** `has_permission` is non-locking; Stores takes `FOR UPDATE` on `User` (F-8). | The `actor` FK insert takes `FOR KEY SHARE` on the actor `User` row (conflicts with `FOR UPDATE`, not `FOR NO KEY UPDATE`) **[PG-doc]**. With no earlier User lock, that is a **late** (after Shipment/Mission) lock on an A0-phase row, and can wait behind a Stores `FOR UPDATE` holder. | Requirement for WP-D: the orchestration must lock the actor `User` row (A0-U) **before** B and **before** any audit insert, re-reading `is_active` and membership under lock; then the FK check is non-waiting (own stronger lock held). | Take the lock late (creates a reverse-phase edge); skip the FK (loses PROTECT attribution). | Yes (WP-D lock decision) |
| **Q-9** Internal key | Any string accepted by the service. | Generated key reused/forged by a direct caller; service replays a stranger's Mission if key collides. | `op-plan-` + `uuid4().hex` (40 chars); never exposed; orchestration asserts `created is True` and fails closed otherwise. Prefix cannot be reserved without changing `Mission` (out of scope) — convention plus a static test at implementation. | New Mission column/constraint (violates "do not change Mission"). | No (confirm) |
| **Q-10** Length/empty/JSON | — | Python-only validation bypassable. | §5 (Option C, **approved D-2**) and §7 constraints. | Options A/B (historical, not selected). | Decided (D-2) |
| **Q-11** HTTP mapping | `dispatch_views` uses JSON `{"error"}` + 401/403/400 pattern (F-6); O-06 fixed 400/409/503 with stable codes. | Wrong mapping hides audit meaning. | Audited ambiguity → **409** with code `MISSION_PLANNING_AMBIGUOUS_DATA` and the Planning Record `reference` in the body (data, not a promise of review); `ReadinessSourceUnavailable`/commit failure → 503; ordinary invalid input → 400; idempotency-key reuse → 409 `IDEMPOTENCY_KEY_REUSED`. Response returned **after** commit, never an exception raised inside the atomic block. | 422 for ambiguity (conflicts with O-06 set). | Yes (confirm; final in WP-D) |
| **Q-12** *(new)* Non-canonical Shipment refs (CORR-03) | F-4 vs LOG-929 input rules: `Shipment.source_vendor_order_ref` / `source_store_ref` accept any string; the Read Port requires `^[1-9][0-9]*$` and raises `ReadinessPortInputError` for anything else. | Data ambiguity would surface as a caller error, never be audited, or be swallowed. | **Source-data inconsistency, not operator input error.** Before any port call, WP-D evaluates, for each resolved Shipment in manifest order, whether `source_vendor_order_ref` and `source_store_ref` match the canonical rule (the generation is an integer ≥ 1 by DB check and the authorization identity is a typed UUID). A failure raises the dedicated `AmbiguousPlanningData` (§5 of LOG-930) with code `SHIPMENT_SOURCE_REF_NONCANONICAL`. **Evidence:** the failing Shipment's row has `readiness_evaluation=NOT_EVALUATED`, empty readiness columns, all mismatch flags FALSE and `diagnostic_code=SHIPMENT_SOURCE_REF_NONCANONICAL`; every other Shipment row is `NOT_EVALUATED` with an empty code. **The Readiness Port is not called at all for the batch** (so it is never called with the invalid reference, and no readiness result is fabricated or partially mixed with an inconsistent batch). The rejection is persisted by the approved O-10 design (savepoint rolled back, rejected record plus evidence written in the outer transaction from in-memory values, result returned, commit, then HTTP 409). Raw non-canonical strings are stored only in the Shipment-own columns `shipment_vendor_order_ref` / `shipment_store_ref` (identity references ≤ 64 chars), never in a verified-evidence column. | Treat as `ReadinessPortInputError` (unaudited 400/500): rejected, as the data issue is not the operator's input. | **Yes** (D-11: catalog entry, classification, pre-port behaviour) |
| **Q-13** *(new)* Port reason-code contract | LOG-929 did not define the reason-code value set. | — | **RESOLVED — owner approved (2026-12-15):** five stable Port codes in LOG-929 §8.1; record stores the general `READINESS_SOURCE_INCONSISTENT`, evidence stores the exact Port code (§6). | — | Resolved. *(Supersedes the earlier "open / blocking precondition" row.)* |
| **Q-14** Store eligibility basis persistence | PO-1 required a stable basis but did not decide its Logistics persistence location. | Positive basis could be lost or duplicated across Shipment rows. | **RESOLVED by LOG-941-D1:** persist the positive observation once on `MissionPlanningRecord`; do not duplicate it in Evidence; preserve D-8 with a separate subject Store ref. | — | Owner-approved 2026-12-19. |

## 10. Transaction and lock analysis (**[inference]**; not a proven graph; no test or SQL run)

1. **Order:** `A0-U (actor User) → A0-M (Membership) → [replay lookup] → B → C1`. A0-U is **not implemented anywhere** (F-7), so this order is a WP-D requirement, not current behaviour.
2. **Ascending Shipment PK (B):** guaranteed only by the F-3 pattern — resolve references to PKs by an unlocked read, `select_for_update().filter(pk__in=…).order_by("pk")`, verify the locked set equals the resolved set. The existing service's later unordered `select_for_update` then re-locks rows **already held by the same transaction**, which does not wait **[PG-doc]**; so ordering is guaranteed by the pre-lock, **not** by the service. The service is unchanged.
3. **Savepoint rollback:** row locks acquired inside the rolled-back subtransaction (Shipment, Mission, inserted rows) are released; locks taken before the savepoint (A0) remain **[PG-doc]**.
4. **Evidence insert after rollback:** each evidence row's `shipment` FK check takes `FOR KEY SHARE` on that Shipment row — a **B-phase** lock, now re-acquired without the earlier `FOR UPDATE`. It can wait on a concurrent `FOR UPDATE` holder. Mitigation: insert evidence in **ascending Shipment PK** order (the `position` column carries manifest order), and write the rejected record first. FK checks on `planning_record` and `actor` are on own-transaction rows or A0-held rows (§9 Q-8).
5. **Success path:** FKs to Shipments are covered by the held `FOR UPDATE`; FK to the new Mission is an own-transaction row.
6. **Conditional unique index:** concurrent `CREATED` inserts for the same `(actor, key)` would block on the index until the first commits/rolls back — a wait edge that exists only if per-actor serialization at A0 fails to prevent the overlap; WP-D's graph must include it. A unique violation is handled in a nested savepoint, then the winner is re-read.
7. **Correlation unique:** collision is practically impossible (UUID4) and aborts the transaction.
8. **Evidence order vs manifest order:** the manifest order is `position`; lock/insert order is PK order; both are recorded, never conflated.
9. **Commit failure:** deferrable FK checks fire at commit; failure rolls back success and rejection alike → 503; the response must not claim an audit record exists.
10. **Isolation (U-8 RESOLVED by D-12, §10.1):** evidence is built from in-memory observations; nothing re-reads after rollback. The WP-C transaction runs at `READ COMMITTED` (D-12); no stronger consistency is claimed. *(Earlier wording "U-8 open … unqualified isolation level" is historical.)*
11. **Not claimed:** deadlock-freedom; reconciliation of `LOGISTICS_ARCHITECTURE.md` (WP-D); adversarial two-transaction specification (WP-D).

### 10.1 WP-C transaction isolation and ownership (D-12, owner-approved 2026-12-16 — U-8 RESOLVED)
1. The WP-C orchestration transaction **must use PostgreSQL `READ COMMITTED`**.
2. The requirement is **limited to the WP-C transaction.** The global Django `DATABASES` configuration and the isolation of other modules are **not** changed (current code: settings declare no isolation level; no change is made).
3. The isolation level must be set **at the start of the transaction, before the first query or database operation.**
4. The WP-C transaction **owns its own start.** If WP-C would run inside another transaction, or the isolation level cannot be set before the first query, the operation **fails closed** (no Mission, no record, no partial effect).
5. The **exact mechanism** is to be defined in the WP-C implementation design; **no code change is allowed now.** Constraints the implementation design must address, recorded here without deciding them: PostgreSQL can change a transaction's isolation only before its first query, so the setting must precede every query (including any authorization lookup); an entry-time check that the caller is not already in an atomic block; and the observation that Django's `TestCase` wraps tests in a transaction, so tests of this behaviour need a suitable non-wrapping test class (a test-design question, not decided).
6. **No stronger guarantee is claimed.** `READ COMMITTED` does **not** keep Stores readiness stable until the end of the transaction: the Read Port is non-locking and Store state may change after it is read.
7. Independent controls remain required: the readiness re-check at Offer issuance (O-12, separate package) and the final Pickup/Handover validation.
8. Interaction with the O-10 design is unchanged: the outer transaction owns authorization and locks, the savepoint encloses admission and creation, and evidence is written from in-memory values (§10 item 10).
9. Read Port boundary (LOG-929 §9.1): the Port itself stays read-only and non-locking, needs no outer transaction, creates no transaction and **guarantees no isolation level for standalone use**; when called from WP-C it follows the calling transaction's isolation.

## 11. Acceptance criteria for a future, separately authorized WP-C implementation (**[proposal]**)
1. Only `planning_models.py`, facade import, migration `0016` (and the targeted test module) change; `Mission` and the service untouched.
2. `makemigrations --check` clean; forward migration on empty PostgreSQL succeeds; reverse on empty tables succeeds.
3. Database-level tests prove each CHECK/UNIQUE in §7 rejects its violating row via raw `INSERT` (not through `save()`), including the partial unique index, the shape checks, and the mismatch representation chosen.
4. Django-layer immutability tests (update, delete, bulk ops) pass; the documented limitation is repeated in the code docstring.
5. A field-list test proves no customer/snapshot/free-text field exists on either model.
6. No test changes to existing Mission/Pickup/Dispatch suites.
7. Targeted tests only, authorized separately; no full suite, no CI without authorization.
8. **Preconditions before authorization:** Q-13 resolved and D-1..D-11 owner-approved (both **done**, 2026-12-15). They are **not** an implementation authorization: an explicit, separate WP-C authorization is still required.
9. The record-level six-code catalog matches `log_mpr_reason_enum` and the service constants; the evidence-level ten-code catalog (plus empty) matches `log_mpe_enums` and the service constants; the two catalogs are **not** required to be identical, and a test fails if either diverges from its own definition or from the §6.3 mapping. A test also proves `AFFECTED_BY_SOURCE_INCONSISTENCY` rows store the exact Port code (never `READINESS_SOURCE_INCONSISTENT`), and that `READINESS_SOURCE_INCONSISTENT` is rejected by the evidence CHECK.
10. Raw-`INSERT` tests prove `log_mpe_mismatch_flags`: `IDENTITY_MISMATCH` with no flag is rejected; any other outcome (including NULL) with a flag TRUE is rejected; `IDENTITY_MISMATCH` with at least one flag is accepted.
11. Service-level tests (separately authorized) prove: a Shipment with a non-canonical `source_vendor_order_ref` or `source_store_ref` yields an audited `REJECTED_AMBIGUOUS` record with code `SHIPMENT_SOURCE_REF_NONCANONICAL`, `NOT_EVALUATED` evidence, and **zero** Read Port calls; no Mission is created; the record does not reserve the client key.
12. **D-12 (LOG-935 owner-approved ownership clarification):** the WP-D Mission Planning orchestration operation owns the outermost transaction and sets `READ COMMITTED` before its first query while using WP-C persistence; invoking the orchestration inside an existing transaction (or when the level cannot be set first) fails closed with no Mission/record/evidence written. No change appears in global `DATABASES` settings or in other modules' transactions; no test or doc asserts that readiness is stable until the end of the transaction. Test-class suitability (non-wrapping transaction) is part of the implementation design. This changes the proposed transaction owner from the earlier WP-C wording; it does not change D-12's approved isolation-level constraint.
13. **D-13 (scope: Shipment snapshot canonical serialization only):** exactly one Shipment-snapshot canonical-serialization implementation exists (proposed `logistics/shipments/snapshot_serialization.py`); `logistics/shipments/services.py` and the WP-C SI-2 check import it (a static/search check fails on a second **snapshot** serializer); characterization tests prove byte-identical output and identical accept/reject behaviour before and after the move (object-only, JSON-value validation, `ensure_ascii=False`, `sort_keys=True`, compact separators, `allow_nan=False`, UTF-8); SI-2 hashes the same bytes and reports `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; the function is not exported as a public API. **This criterion applies exclusively to Shipment snapshot canonical serialization.** It does **not** prohibit a separately defined, versioned request-fingerprint serialization format under D-3 (`request_fingerprint_version`); that format is **not decided or implemented here** and remains for the implementation design and architect review.

## 12. Out of scope
Changing Django `DATABASES` settings or any module's isolation level (D-12 is limited to the WP-C transaction); creating `snapshot_serialization.py` or moving `_canonical_snapshot` (D-13 is a design decision only).
Models, migration, services, routes, views, tests; changes to `Mission`, `create_mission_with_manifest`, Orders, Stores, Accounts; the Readiness Read Port or Store eligibility source contract; Pickup/Custody/Handoff/Offer; O-09; O-12; WP-D; WP-E; any trigger or SQL; `LOGISTICS_ARCHITECTURE.md` edits; CI/Actions; deployment.

## 13. Owner decisions D-1..D-13 — **APPROVED** (D-1..D-11 on 2026-12-15; D-12, D-13 on 2026-12-16)

*(Supersedes the earlier "decisions requiring approval" summary; the proposals remain in §9 as history.)* Approved decisions are design decisions; **no implementation or test authorization follows**.

| ID | Approved decision |
|---|---|
| D-1 | Missions without Planning Records are accepted for legacy/test paths. The future WP-D operator entry point **must** create a Planning Record. |
| D-2 | Option C: three independent Boolean mismatch fields (§5). |
| D-3 | Versioned SHA-256 request fingerprints with a `request_fingerprint_version` column. |
| D-4 | **No** PostgreSQL immutability trigger in the first WP-C slice. A separate hardening migration (UPDATE/DELETE **and TRUNCATE** protection) is required before pilot/production. Until then no database-level immutability is claimed (future hardening requirement, not implemented protection). |
| D-5 | Planning Records and Evidence retained indefinitely; no purge; archival needs a separate design and owner approval. |
| D-6 | The record rejection-reason catalog is enforced by DB CHECK. Evidence diagnostic codes have their **own** separately defined catalog and CHECK (§6). |
| D-7 | SI-2 and SI-3 are re-evaluated **after** Shipment locks, with two distinct codes. *(Original wording: how canonical snapshot serialization is exposed was left to a future implementation decision. **Superseded for serialization by D-13**; the two-code and after-lock parts stand.)* |
| D-8 | `MissionPlanningRecord.store_ref` is NULL for every rejected record in V1. |
| D-9 | WP-D must acquire the actor `User` row lock in A0-U **before** Shipment locks and before any audit insertion, and re-read actor active status and Operations Membership under the approved lock sequence. **Future WP-D requirement, not a fact about current code** (no Logistics code locks `User` today, F-7). |
| D-10 | O-06 HTTP mapping preserved: ordinary invalid input 400; audited ambiguous planning data 409; infrastructure/commit failure 503. Responses must not claim persistence before commit. |
| D-11 | A non-canonical Shipment source reference is source-data inconsistency, not operator input error. The rejected record and evidence are persisted; affected evidence is `NOT_EVALUATED` with `SHIPMENT_SOURCE_REF_NONCANONICAL`; the Readiness Port is **not called** for any item in that batch. |
| D-12 | **U-8 resolved.** The WP-C orchestration transaction uses PostgreSQL `READ COMMITTED`, limited to that transaction (no change to Django `DATABASES` or other modules); set before the first query; the transaction owns its start and **fails closed** if nested or if the level cannot be set first; mechanism defined in the WP-C implementation design (§10.1). It does not guarantee stable Store readiness; Offer-time and Pickup/Handover controls remain required. The Read Port stays read-only, non-locking, transaction-free and gives no isolation guarantee when used standalone. Approved 2026-12-16 (LOG-933). |
| D-13 | Snapshot canonical serialization has **one shared internal implementation** (proposed `logistics/shipments/snapshot_serialization.py`), used by the current Shipment service and by WP-C SI-2; internal, not public API; semantics unchanged; SHA-256 over the same bytes; failure code `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; SI-3 unchanged; no copied serializer in WP-C (§6.5). Approved 2026-12-16 (LOG-933). |

**Resolved:** U-8 (D-12, LOG-933); Q-13 (LOG-929 §8.1); Q-14 (LOG-941-D1). **No open design decision from this list remains;** implementation still requires separate authorization. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**.

## 14. Verification record
Documentation only. LOG-941-D1 adds a Record-level Store eligibility observation design; no code, migration, SQL, Django command, test, CI, workflow or deployment was run or changed. Evidence: source reading of `main` @ `2a43242…` and documented PostgreSQL/Django semantics (not executed). Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**.
` |
| Record | `log_mpr_actor_key_created_uniq` (30) | partial UNIQUE index | `(actor_id, client_idempotency_key) WHERE outcome='CREATED'` — a **unique index**, checked immediately (not deferrable) **[PG-doc]** |
| Record | `log_mpr_correlation_uniq` | UNIQUE | `request_correlation` |
| Record | (implicit) | UNIQUE | `reference`; `mission_id` (OneToOne) |
| Record | `log_mpr_actor_created_idx` | INDEX | `(actor_id, created_at)` — Django's automatic FK index on `actor_id` becomes redundant; optional `db_index=False` on the FK (minor) |
| Record | `log_mpr_outcome_created_idx` | INDEX | `(outcome, created_at)` |
| Record | `log_mpr_store_created_idx` | INDEX | `(store_ref, created_at)` (CREATED rows only populate it) |
| Evidence | `log_mpe_record_ship_uniq` | UNIQUE | `(planning_record_id, shipment_id)` |
| Evidence | `log_mpe_record_pos_uniq` | UNIQUE | `(planning_record_id, position)` |
| Evidence | `log_mpe_pos_gen_positive` | CHECK | `position >= 1 AND generation >= 1` |
| Evidence | `log_mpe_readiness_shape` | CHECK | rules 1–5 of §4.2 (rule 6 is the separate `log_mpe_mismatch_flags`) |
| Evidence | `log_mpe_enums` | CHECK | `IN (…)` for `readiness_evaluation`, `readiness_outcome`, and `diagnostic_code` (the ten evidence-level codes of §6.2 or empty; **not** the record-level list and **without** `READINESS_SOURCE_INCONSISTENT`) |
| Evidence | `log_mpe_mismatch_flags` | CHECK | `(readiness_outcome='IDENTITY_MISMATCH' AND (mismatch_vendor_order OR mismatch_store OR mismatch_generation)) OR ((readiness_outcome IS NULL OR readiness_outcome<>'IDENTITY_MISMATCH') AND NOT mismatch_vendor_order AND NOT mismatch_store AND NOT mismatch_generation)` — Option C only (§5) |
| Evidence | `log_mpe_hash_hex` | CHECK | `shipment_source_snapshot_sha256 ~ '^[0-9a-f]{64}$'` |
| Evidence | `log_mpe_verified_store_canon` | CHECK | `verified_readiness_store_ref IS NULL OR … ~ '^[1-9][0-9]*$'` |
| Evidence | `log_mpe_ship_created_idx` | INDEX | `(shipment_id, created_at)` (FK index on `shipment_id` also automatic) |

All names are `<30` for indexes and `<63` otherwise (computed: longest index name 27, longest constraint name 30). The conditional unique **cannot** be deferrable and cannot be an `ON CONFLICT` target without matching the predicate; services must handle `IntegrityError` inside a savepoint (LOG-930 §7.3).

**Record-level cross-row gaps (service-only, stated):** a record's evidence rows are not DB-checked to exist or be complete; a `CREATED` record could be inserted without evidence by raw SQL. A trigger could close this (D-4).

## 8. Migration design (**not created**)

- Number **`0016`** (verified: latest is `0015_courier_custody_database_guards`).
- `dependencies = [("logistics", "0015_courier_custody_database_guards"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]` (pattern of `0005`/`0006`/`0010`).
- Order: `CreateModel MissionPlanningRecord` (fields, then constraints/indexes via `options`) → `CreateModel MissionPlanningEvidence` (FKs to record and `logistics.Shipment`) → constraints. `Mission`, `Shipment` untouched. No `RunPython`/`RunSQL` in this migration (a trigger is a separate later migration, D-4).
- Constraint/index naming: as §7; explicit names, never auto-generated.
- **No backfill.** No historical Mission receives an invented Planning Record or actor.
- **Reverse migration:** additive forward step; `migrate logistics 0015` drops both tables. **If any Planning Record or Evidence row exists, this destroys audit evidence and is not an ordinary rollback**; it requires separate explicit owner authorization and a preservation plan (export of both tables) first. Only reversing on empty tables carries no evidence loss.
- Verification at implementation time (not run now): `makemigrations --check`, PostgreSQL migrate forward/back on an empty database; manual-only CI per policy.

## 9. Q-1 … Q-11 (and new Q-12/Q-13)

| Q | Current code | Risk | Recommended answer | Alternatives (consequence) | Owner decision? |
|---|---|---|---|---|---|
| **Q-1** Mission without Record | F-2: service has no caller; tests create Missions directly. | Missions invisible to the audit trail; later operators cannot tell who created them. | Accept for legacy/test paths; WP-D entry is the only operator path; add an explicit statement that `planning_record` is absent for legacy. Revisit restricting direct calls after WP-D. | Restrict service to be private now (breaks 7 test files + `orders/tests.py` and violates "do not change the service"). | Yes (D-1: accept absence for legacy). |
| **Q-2** Fingerprint | Service compares manifest snapshot only. | Silent divergence if canonicalization changes. | SHA-256 of canonical JSON (`sort_keys`, compact, `ensure_ascii=False`, as `_canonical_snapshot`) of `{"schema":"…request/v1","shipment_references":[ordered canonical UUID strings]}`; excludes actor, key, correlation; add `request_fingerprint_version` (=1). Replay requires equal version **and** fingerprint; a different version is treated as a different request. | No version column (a future change would break replay comparisons silently). | Decided (D-3). Note: if the request-fingerprint canonical JSON is produced by code, it must not introduce a copied serializer (D-13 spirit); whether it reuses the shared function or is a separately defined, versioned format is left to the implementation design for architect review. |
| **Q-3** Replay by inactive/unauthorized actor | `has_permission` denies inactive actor/membership (F-6). | A formerly authorized actor retrieving a Mission. | **Deny**: authorization is rechecked first (A0 under lock in WP-D); replay is allowed only for a currently authorized actor. Reading history is a separate (audit) permission, not replay. | Allow replay for audit convenience (weakens O-03). | No, follows O-03; confirm. |
| **Q-4** PG immutability trigger | Django-layer only; precedent `0015` installs triggers (F-10). | Raw SQL/ORM bypass can rewrite/delete audit rows; triggers do not stop `TRUNCATE` (needs a statement trigger), superusers, or DDL. | Not in the first slice; **separate hardening migration** before pilot/production, mirroring `0015` (BEFORE UPDATE OR DELETE, plus TRUNCATE guard), with its own review. Until then, no DB-level immutability claim. | Include now (larger first slice, trigger-testing burden); never (audit evidence stays bypassable). | **Yes** |
| **Q-5** Retention/archive | None. | Unbounded growth; `PROTECT` blocks deleting actors/Shipments/Missions with history. | Retain indefinitely; no purge; archival needs its own design and owner approval; rows are small (scalars/hashes). | TTL/purge (conflicts with immutability/PROTECT). | **Yes** |
| **Q-6** SI-2/SI-3 | F-5: both checks exist only at Shipment creation. | Out-of-band tampering undetected; extra reads/hash per Shipment (cap 20, O-04 → negligible). | Evaluate **after** B locks on the locked rows: SI-2 recompute hash over the stored snapshot using the same canonicalization (**superseded by D-13:** the serialization comes from the single shared internal module approved in D-13, §6.5 — not a public helper and not a copy); SI-3 the four equalities. Two codes (§6); the canonical-reference check (Q-12) runs with them, before any port call. Failure ⇒ audited rejection. | Skip SI checks entirely (loses tamper detection); fold into one code. | Decided (D-7, D-13) |
| **Q-7** `store_ref` on rejections | — | Unverified identity shown as verified. | NULL for all rejections in V1 (§3.1); per-Shipment own refs live on evidence. | Populate when Shipments agree. | Yes |
| **Q-8** A0-U coverage | **F-7: no code locks `User`.** `has_permission` is non-locking; Stores takes `FOR UPDATE` on `User` (F-8). | The `actor` FK insert takes `FOR KEY SHARE` on the actor `User` row (conflicts with `FOR UPDATE`, not `FOR NO KEY UPDATE`) **[PG-doc]**. With no earlier User lock, that is a **late** (after Shipment/Mission) lock on an A0-phase row, and can wait behind a Stores `FOR UPDATE` holder. | Requirement for WP-D: the orchestration must lock the actor `User` row (A0-U) **before** B and **before** any audit insert, re-reading `is_active` and membership under lock; then the FK check is non-waiting (own stronger lock held). | Take the lock late (creates a reverse-phase edge); skip the FK (loses PROTECT attribution). | Yes (WP-D lock decision) |
| **Q-9** Internal key | Any string accepted by the service. | Generated key reused/forged by a direct caller; service replays a stranger's Mission if key collides. | `op-plan-` + `uuid4().hex` (40 chars); never exposed; orchestration asserts `created is True` and fails closed otherwise. Prefix cannot be reserved without changing `Mission` (out of scope) — convention plus a static test at implementation. | New Mission column/constraint (violates "do not change Mission"). | No (confirm) |
| **Q-10** Length/empty/JSON | — | Python-only validation bypassable. | §5 (Option C, **approved D-2**) and §7 constraints. | Options A/B (historical, not selected). | Decided (D-2) |
| **Q-11** HTTP mapping | `dispatch_views` uses JSON `{"error"}` + 401/403/400 pattern (F-6); O-06 fixed 400/409/503 with stable codes. | Wrong mapping hides audit meaning. | Audited ambiguity → **409** with code `MISSION_PLANNING_AMBIGUOUS_DATA` and the Planning Record `reference` in the body (data, not a promise of review); `ReadinessSourceUnavailable`/commit failure → 503; ordinary invalid input → 400; idempotency-key reuse → 409 `IDEMPOTENCY_KEY_REUSED`. Response returned **after** commit, never an exception raised inside the atomic block. | 422 for ambiguity (conflicts with O-06 set). | Yes (confirm; final in WP-D) |
| **Q-12** *(new)* Non-canonical Shipment refs (CORR-03) | F-4 vs LOG-929 input rules: `Shipment.source_vendor_order_ref` / `source_store_ref` accept any string; the Read Port requires `^[1-9][0-9]*$` and raises `ReadinessPortInputError` for anything else. | Data ambiguity would surface as a caller error, never be audited, or be swallowed. | **Source-data inconsistency, not operator input error.** Before any port call, WP-D evaluates, for each resolved Shipment in manifest order, whether `source_vendor_order_ref` and `source_store_ref` match the canonical rule (the generation is an integer ≥ 1 by DB check and the authorization identity is a typed UUID). A failure raises the dedicated `AmbiguousPlanningData` (§5 of LOG-930) with code `SHIPMENT_SOURCE_REF_NONCANONICAL`. **Evidence:** the failing Shipment's row has `readiness_evaluation=NOT_EVALUATED`, empty readiness columns, all mismatch flags FALSE and `diagnostic_code=SHIPMENT_SOURCE_REF_NONCANONICAL`; every other Shipment row is `NOT_EVALUATED` with an empty code. **The Readiness Port is not called at all for the batch** (so it is never called with the invalid reference, and no readiness result is fabricated or partially mixed with an inconsistent batch). The rejection is persisted by the approved O-10 design (savepoint rolled back, rejected record plus evidence written in the outer transaction from in-memory values, result returned, commit, then HTTP 409). Raw non-canonical strings are stored only in the Shipment-own columns `shipment_vendor_order_ref` / `shipment_store_ref` (identity references ≤ 64 chars), never in a verified-evidence column. | Treat as `ReadinessPortInputError` (unaudited 400/500): rejected, as the data issue is not the operator's input. | **Yes** (D-11: catalog entry, classification, pre-port behaviour) |
| **Q-13** *(new)* Port reason-code contract | LOG-929 did not define the reason-code value set. | — | **RESOLVED — owner approved (2026-12-15):** five stable Port codes in LOG-929 §8.1; record stores the general `READINESS_SOURCE_INCONSISTENT`, evidence stores the exact Port code (§6). | — | Resolved. *(Supersedes the earlier "open / blocking precondition" row.)* |
| **Q-14** Store eligibility basis persistence | PO-1 required a stable basis but did not decide its Logistics persistence location. | Positive basis could be lost or duplicated across Shipment rows. | **RESOLVED by LOG-941-D1:** persist the positive observation once on `MissionPlanningRecord`; do not duplicate it in Evidence; preserve D-8 with a separate subject Store ref. | — | Owner-approved 2026-12-19. |

## 10. Transaction and lock analysis (**[inference]**; not a proven graph; no test or SQL run)

1. **Order:** `A0-U (actor User) → A0-M (Membership) → [replay lookup] → B → C1`. A0-U is **not implemented anywhere** (F-7), so this order is a WP-D requirement, not current behaviour.
2. **Ascending Shipment PK (B):** guaranteed only by the F-3 pattern — resolve references to PKs by an unlocked read, `select_for_update().filter(pk__in=…).order_by("pk")`, verify the locked set equals the resolved set. The existing service's later unordered `select_for_update` then re-locks rows **already held by the same transaction**, which does not wait **[PG-doc]**; so ordering is guaranteed by the pre-lock, **not** by the service. The service is unchanged.
3. **Savepoint rollback:** row locks acquired inside the rolled-back subtransaction (Shipment, Mission, inserted rows) are released; locks taken before the savepoint (A0) remain **[PG-doc]**.
4. **Evidence insert after rollback:** each evidence row's `shipment` FK check takes `FOR KEY SHARE` on that Shipment row — a **B-phase** lock, now re-acquired without the earlier `FOR UPDATE`. It can wait on a concurrent `FOR UPDATE` holder. Mitigation: insert evidence in **ascending Shipment PK** order (the `position` column carries manifest order), and write the rejected record first. FK checks on `planning_record` and `actor` are on own-transaction rows or A0-held rows (§9 Q-8).
5. **Success path:** FKs to Shipments are covered by the held `FOR UPDATE`; FK to the new Mission is an own-transaction row.
6. **Conditional unique index:** concurrent `CREATED` inserts for the same `(actor, key)` would block on the index until the first commits/rolls back — a wait edge that exists only if per-actor serialization at A0 fails to prevent the overlap; WP-D's graph must include it. A unique violation is handled in a nested savepoint, then the winner is re-read.
7. **Correlation unique:** collision is practically impossible (UUID4) and aborts the transaction.
8. **Evidence order vs manifest order:** the manifest order is `position`; lock/insert order is PK order; both are recorded, never conflated.
9. **Commit failure:** deferrable FK checks fire at commit; failure rolls back success and rejection alike → 503; the response must not claim an audit record exists.
10. **Isolation (U-8 RESOLVED by D-12, §10.1):** evidence is built from in-memory observations; nothing re-reads after rollback. The WP-C transaction runs at `READ COMMITTED` (D-12); no stronger consistency is claimed. *(Earlier wording "U-8 open … unqualified isolation level" is historical.)*
11. **Not claimed:** deadlock-freedom; reconciliation of `LOGISTICS_ARCHITECTURE.md` (WP-D); adversarial two-transaction specification (WP-D).

### 10.1 WP-C transaction isolation and ownership (D-12, owner-approved 2026-12-16 — U-8 RESOLVED)
1. The WP-C orchestration transaction **must use PostgreSQL `READ COMMITTED`**.
2. The requirement is **limited to the WP-C transaction.** The global Django `DATABASES` configuration and the isolation of other modules are **not** changed (current code: settings declare no isolation level; no change is made).
3. The isolation level must be set **at the start of the transaction, before the first query or database operation.**
4. The WP-C transaction **owns its own start.** If WP-C would run inside another transaction, or the isolation level cannot be set before the first query, the operation **fails closed** (no Mission, no record, no partial effect).
5. The **exact mechanism** is to be defined in the WP-C implementation design; **no code change is allowed now.** Constraints the implementation design must address, recorded here without deciding them: PostgreSQL can change a transaction's isolation only before its first query, so the setting must precede every query (including any authorization lookup); an entry-time check that the caller is not already in an atomic block; and the observation that Django's `TestCase` wraps tests in a transaction, so tests of this behaviour need a suitable non-wrapping test class (a test-design question, not decided).
6. **No stronger guarantee is claimed.** `READ COMMITTED` does **not** keep Stores readiness stable until the end of the transaction: the Read Port is non-locking and Store state may change after it is read.
7. Independent controls remain required: the readiness re-check at Offer issuance (O-12, separate package) and the final Pickup/Handover validation.
8. Interaction with the O-10 design is unchanged: the outer transaction owns authorization and locks, the savepoint encloses admission and creation, and evidence is written from in-memory values (§10 item 10).
9. Read Port boundary (LOG-929 §9.1): the Port itself stays read-only and non-locking, needs no outer transaction, creates no transaction and **guarantees no isolation level for standalone use**; when called from WP-C it follows the calling transaction's isolation.

## 11. Acceptance criteria for a future, separately authorized WP-C implementation (**[proposal]**)
1. Only `planning_models.py`, facade import, migration `0016` (and the targeted test module) change; `Mission` and the service untouched.
2. `makemigrations --check` clean; forward migration on empty PostgreSQL succeeds; reverse on empty tables succeeds.
3. Database-level tests prove each CHECK/UNIQUE in §7 rejects its violating row via raw `INSERT` (not through `save()`), including the partial unique index, the shape checks, and the mismatch representation chosen.
4. Django-layer immutability tests (update, delete, bulk ops) pass; the documented limitation is repeated in the code docstring.
5. A field-list test proves no customer/snapshot/free-text field exists on either model.
6. No test changes to existing Mission/Pickup/Dispatch suites.
7. Targeted tests only, authorized separately; no full suite, no CI without authorization.
8. **Preconditions before authorization:** Q-13 resolved and D-1..D-11 owner-approved (both **done**, 2026-12-15). They are **not** an implementation authorization: an explicit, separate WP-C authorization is still required.
9. The record-level six-code catalog matches `log_mpr_reason_enum` and the service constants; the evidence-level ten-code catalog (plus empty) matches `log_mpe_enums` and the service constants; the two catalogs are **not** required to be identical, and a test fails if either diverges from its own definition or from the §6.3 mapping. A test also proves `AFFECTED_BY_SOURCE_INCONSISTENCY` rows store the exact Port code (never `READINESS_SOURCE_INCONSISTENT`), and that `READINESS_SOURCE_INCONSISTENT` is rejected by the evidence CHECK.
10. Raw-`INSERT` tests prove `log_mpe_mismatch_flags`: `IDENTITY_MISMATCH` with no flag is rejected; any other outcome (including NULL) with a flag TRUE is rejected; `IDENTITY_MISMATCH` with at least one flag is accepted.
11. Service-level tests (separately authorized) prove: a Shipment with a non-canonical `source_vendor_order_ref` or `source_store_ref` yields an audited `REJECTED_AMBIGUOUS` record with code `SHIPMENT_SOURCE_REF_NONCANONICAL`, `NOT_EVALUATED` evidence, and **zero** Read Port calls; no Mission is created; the record does not reserve the client key.
12. **D-12 (LOG-935 owner-approved ownership clarification):** the WP-D Mission Planning orchestration operation owns the outermost transaction and sets `READ COMMITTED` before its first query while using WP-C persistence; invoking the orchestration inside an existing transaction (or when the level cannot be set first) fails closed with no Mission/record/evidence written. No change appears in global `DATABASES` settings or in other modules' transactions; no test or doc asserts that readiness is stable until the end of the transaction. Test-class suitability (non-wrapping transaction) is part of the implementation design. This changes the proposed transaction owner from the earlier WP-C wording; it does not change D-12's approved isolation-level constraint.
13. **D-13 (scope: Shipment snapshot canonical serialization only):** exactly one Shipment-snapshot canonical-serialization implementation exists (proposed `logistics/shipments/snapshot_serialization.py`); `logistics/shipments/services.py` and the WP-C SI-2 check import it (a static/search check fails on a second **snapshot** serializer); characterization tests prove byte-identical output and identical accept/reject behaviour before and after the move (object-only, JSON-value validation, `ensure_ascii=False`, `sort_keys=True`, compact separators, `allow_nan=False`, UTF-8); SI-2 hashes the same bytes and reports `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; the function is not exported as a public API. **This criterion applies exclusively to Shipment snapshot canonical serialization.** It does **not** prohibit a separately defined, versioned request-fingerprint serialization format under D-3 (`request_fingerprint_version`); that format is **not decided or implemented here** and remains for the implementation design and architect review.

## 12. Out of scope
Changing Django `DATABASES` settings or any module's isolation level (D-12 is limited to the WP-C transaction); creating `snapshot_serialization.py` or moving `_canonical_snapshot` (D-13 is a design decision only).
Models, migration, services, routes, views, tests; changes to `Mission`, `create_mission_with_manifest`, Orders, Stores, Accounts; the Readiness Read Port or Store eligibility source contract; Pickup/Custody/Handoff/Offer; O-09; O-12; WP-D; WP-E; any trigger or SQL; `LOGISTICS_ARCHITECTURE.md` edits; CI/Actions; deployment.

## 13. Owner decisions D-1..D-13 — **APPROVED** (D-1..D-11 on 2026-12-15; D-12, D-13 on 2026-12-16)

*(Supersedes the earlier "decisions requiring approval" summary; the proposals remain in §9 as history.)* Approved decisions are design decisions; **no implementation or test authorization follows**.

| ID | Approved decision |
|---|---|
| D-1 | Missions without Planning Records are accepted for legacy/test paths. The future WP-D operator entry point **must** create a Planning Record. |
| D-2 | Option C: three independent Boolean mismatch fields (§5). |
| D-3 | Versioned SHA-256 request fingerprints with a `request_fingerprint_version` column. |
| D-4 | **No** PostgreSQL immutability trigger in the first WP-C slice. A separate hardening migration (UPDATE/DELETE **and TRUNCATE** protection) is required before pilot/production. Until then no database-level immutability is claimed (future hardening requirement, not implemented protection). |
| D-5 | Planning Records and Evidence retained indefinitely; no purge; archival needs a separate design and owner approval. |
| D-6 | The record rejection-reason catalog is enforced by DB CHECK. Evidence diagnostic codes have their **own** separately defined catalog and CHECK (§6). |
| D-7 | SI-2 and SI-3 are re-evaluated **after** Shipment locks, with two distinct codes. *(Original wording: how canonical snapshot serialization is exposed was left to a future implementation decision. **Superseded for serialization by D-13**; the two-code and after-lock parts stand.)* |
| D-8 | `MissionPlanningRecord.store_ref` is NULL for every rejected record in V1. |
| D-9 | WP-D must acquire the actor `User` row lock in A0-U **before** Shipment locks and before any audit insertion, and re-read actor active status and Operations Membership under the approved lock sequence. **Future WP-D requirement, not a fact about current code** (no Logistics code locks `User` today, F-7). |
| D-10 | O-06 HTTP mapping preserved: ordinary invalid input 400; audited ambiguous planning data 409; infrastructure/commit failure 503. Responses must not claim persistence before commit. |
| D-11 | A non-canonical Shipment source reference is source-data inconsistency, not operator input error. The rejected record and evidence are persisted; affected evidence is `NOT_EVALUATED` with `SHIPMENT_SOURCE_REF_NONCANONICAL`; the Readiness Port is **not called** for any item in that batch. |
| D-12 | **U-8 resolved.** The WP-C orchestration transaction uses PostgreSQL `READ COMMITTED`, limited to that transaction (no change to Django `DATABASES` or other modules); set before the first query; the transaction owns its start and **fails closed** if nested or if the level cannot be set first; mechanism defined in the WP-C implementation design (§10.1). It does not guarantee stable Store readiness; Offer-time and Pickup/Handover controls remain required. The Read Port stays read-only, non-locking, transaction-free and gives no isolation guarantee when used standalone. Approved 2026-12-16 (LOG-933). |
| D-13 | Snapshot canonical serialization has **one shared internal implementation** (proposed `logistics/shipments/snapshot_serialization.py`), used by the current Shipment service and by WP-C SI-2; internal, not public API; semantics unchanged; SHA-256 over the same bytes; failure code `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; SI-3 unchanged; no copied serializer in WP-C (§6.5). Approved 2026-12-16 (LOG-933). |

**Resolved:** U-8 (D-12, LOG-933); Q-13 (LOG-929 §8.1); Q-14 (LOG-941-D1). **No open design decision from this list remains;** implementation still requires separate authorization. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**.

## 14. Verification record
Documentation only. LOG-941-D1 adds a Record-level Store eligibility observation design; no code, migration, SQL, Django command, test, CI, workflow or deployment was run or changed. Evidence: source reading of `main` @ `2a43242…` and documented PostgreSQL/Django semantics (not executed). Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**.
` |
| Record | `log_mpr_actor_key_created_uniq` (30) | partial UNIQUE index | `(actor_id, client_idempotency_key) WHERE outcome='CREATED'` — a **unique index**, checked immediately (not deferrable) **[PG-doc]** |
| Record | `log_mpr_correlation_uniq` | UNIQUE | `request_correlation` |
| Record | (implicit) | UNIQUE | `reference`; `mission_id` (OneToOne) |
| Record | `log_mpr_actor_created_idx` | INDEX | `(actor_id, created_at)` — Django's automatic FK index on `actor_id` becomes redundant; optional `db_index=False` on the FK (minor) |
| Record | `log_mpr_outcome_created_idx` | INDEX | `(outcome, created_at)` |
| Record | `log_mpr_store_created_idx` | INDEX | `(store_ref, created_at)` (CREATED rows only populate it) |
| Evidence | `log_mpe_record_ship_uniq` | UNIQUE | `(planning_record_id, shipment_id)` |
| Evidence | `log_mpe_record_pos_uniq` | UNIQUE | `(planning_record_id, position)` |
| Evidence | `log_mpe_pos_gen_positive` | CHECK | `position >= 1 AND generation >= 1` |
| Evidence | `log_mpe_readiness_shape` | CHECK | rules 1–5 of §4.2 (rule 6 is the separate `log_mpe_mismatch_flags`) |
| Evidence | `log_mpe_enums` | CHECK | `IN (…)` for `readiness_evaluation`, `readiness_outcome`, and `diagnostic_code` (the ten evidence-level codes of §6.2 or empty; **not** the record-level list and **without** `READINESS_SOURCE_INCONSISTENT`) |
| Evidence | `log_mpe_mismatch_flags` | CHECK | `(readiness_outcome='IDENTITY_MISMATCH' AND (mismatch_vendor_order OR mismatch_store OR mismatch_generation)) OR ((readiness_outcome IS NULL OR readiness_outcome<>'IDENTITY_MISMATCH') AND NOT mismatch_vendor_order AND NOT mismatch_store AND NOT mismatch_generation)` — Option C only (§5) |
| Evidence | `log_mpe_hash_hex` | CHECK | `shipment_source_snapshot_sha256 ~ '^[0-9a-f]{64}$'` |
| Evidence | `log_mpe_verified_store_canon` | CHECK | `verified_readiness_store_ref IS NULL OR … ~ '^[1-9][0-9]*$'` |
| Evidence | `log_mpe_ship_created_idx` | INDEX | `(shipment_id, created_at)` (FK index on `shipment_id` also automatic) |

All names are `<30` for indexes and `<63` otherwise (computed: longest index name 27, longest constraint name 30). The conditional unique **cannot** be deferrable and cannot be an `ON CONFLICT` target without matching the predicate; services must handle `IntegrityError` inside a savepoint (LOG-930 §7.3).

**Record-level cross-row gaps (service-only, stated):** a record's evidence rows are not DB-checked to exist or be complete; a `CREATED` record could be inserted without evidence by raw SQL. A trigger could close this (D-4).

## 8. Migration design (**not created**)

- Number **`0016`** (verified: latest is `0015_courier_custody_database_guards`).
- `dependencies = [("logistics", "0015_courier_custody_database_guards"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]` (pattern of `0005`/`0006`/`0010`).
- Order: `CreateModel MissionPlanningRecord` (fields, then constraints/indexes via `options`) → `CreateModel MissionPlanningEvidence` (FKs to record and `logistics.Shipment`) → constraints. `Mission`, `Shipment` untouched. No `RunPython`/`RunSQL` in this migration (a trigger is a separate later migration, D-4).
- Constraint/index naming: as §7; explicit names, never auto-generated.
- **No backfill.** No historical Mission receives an invented Planning Record or actor.
- **Reverse migration:** additive forward step; `migrate logistics 0015` drops both tables. **If any Planning Record or Evidence row exists, this destroys audit evidence and is not an ordinary rollback**; it requires separate explicit owner authorization and a preservation plan (export of both tables) first. Only reversing on empty tables carries no evidence loss.
- Verification at implementation time (not run now): `makemigrations --check`, PostgreSQL migrate forward/back on an empty database; manual-only CI per policy.

## 9. Q-1 … Q-11 (and new Q-12/Q-13/Q-14)

| Q | Current code | Risk | Recommended answer | Alternatives (consequence) | Owner decision? |
|---|---|---|---|---|---|
| **Q-1** Mission without Record | F-2: service has no caller; tests create Missions directly. | Missions invisible to the audit trail; later operators cannot tell who created them. | Accept for legacy/test paths; WP-D entry is the only operator path; add an explicit statement that `planning_record` is absent for legacy. Revisit restricting direct calls after WP-D. | Restrict service to be private now (breaks 7 test files + `orders/tests.py` and violates "do not change the service"). | Yes (D-1: accept absence for legacy). |
| **Q-2** Fingerprint | Service compares manifest snapshot only. | Silent divergence if canonicalization changes. | SHA-256 of canonical JSON (`sort_keys`, compact, `ensure_ascii=False`, as `_canonical_snapshot`) of `{"schema":"…request/v1","shipment_references":[ordered canonical UUID strings]}`; excludes actor, key, correlation; add `request_fingerprint_version` (=1). Replay requires equal version **and** fingerprint; a different version is treated as a different request. | No version column (a future change would break replay comparisons silently). | Decided (D-3). Note: if the request-fingerprint canonical JSON is produced by code, it must not introduce a copied serializer (D-13 spirit); whether it reuses the shared function or is a separately defined, versioned format is left to the implementation design for architect review. |
| **Q-3** Replay by inactive/unauthorized actor | `has_permission` denies inactive actor/membership (F-6). | A formerly authorized actor retrieving a Mission. | **Deny**: authorization is rechecked first (A0 under lock in WP-D); replay is allowed only for a currently authorized actor. Reading history is a separate (audit) permission, not replay. | Allow replay for audit convenience (weakens O-03). | No, follows O-03; confirm. |
| **Q-4** PG immutability trigger | Django-layer only; precedent `0015` installs triggers (F-10). | Raw SQL/ORM bypass can rewrite/delete audit rows; triggers do not stop `TRUNCATE` (needs a statement trigger), superusers, or DDL. | Not in the first slice; **separate hardening migration** before pilot/production, mirroring `0015` (BEFORE UPDATE OR DELETE, plus TRUNCATE guard), with its own review. Until then, no DB-level immutability claim. | Include now (larger first slice, trigger-testing burden); never (audit evidence stays bypassable). | **Yes** |
| **Q-5** Retention/archive | None. | Unbounded growth; `PROTECT` blocks deleting actors/Shipments/Missions with history. | Retain indefinitely; no purge; archival needs its own design and owner approval; rows are small (scalars/hashes). | TTL/purge (conflicts with immutability/PROTECT). | **Yes** |
| **Q-6** SI-2/SI-3 | F-5: both checks exist only at Shipment creation. | Out-of-band tampering undetected; extra reads/hash per Shipment (cap 20, O-04 → negligible). | Evaluate **after** B locks on the locked rows: SI-2 recompute hash over the stored snapshot using the same canonicalization (**superseded by D-13:** the serialization comes from the single shared internal module approved in D-13, §6.5 — not a public helper and not a copy); SI-3 the four equalities. Two codes (§6); the canonical-reference check (Q-12) runs with them, before any port call. Failure ⇒ audited rejection. | Skip SI checks entirely (loses tamper detection); fold into one code. | Decided (D-7, D-13) |
| **Q-7** `store_ref` on rejections | — | Unverified identity shown as verified. | NULL for all rejections in V1 (§3.1); per-Shipment own refs live on evidence. | Populate when Shipments agree. | Yes |
| **Q-8** A0-U coverage | **F-7: no code locks `User`.** `has_permission` is non-locking; Stores takes `FOR UPDATE` on `User` (F-8). | The `actor` FK insert takes `FOR KEY SHARE` on the actor `User` row (conflicts with `FOR UPDATE`, not `FOR NO KEY UPDATE`) **[PG-doc]**. With no earlier User lock, that is a **late** (after Shipment/Mission) lock on an A0-phase row, and can wait behind a Stores `FOR UPDATE` holder. | Requirement for WP-D: the orchestration must lock the actor `User` row (A0-U) **before** B and **before** any audit insert, re-reading `is_active` and membership under lock; then the FK check is non-waiting (own stronger lock held). | Take the lock late (creates a reverse-phase edge); skip the FK (loses PROTECT attribution). | Yes (WP-D lock decision) |
| **Q-9** Internal key | Any string accepted by the service. | Generated key reused/forged by a direct caller; service replays a stranger's Mission if key collides. | `op-plan-` + `uuid4().hex` (40 chars); never exposed; orchestration asserts `created is True` and fails closed otherwise. Prefix cannot be reserved without changing `Mission` (out of scope) — convention plus a static test at implementation. | New Mission column/constraint (violates "do not change Mission"). | No (confirm) |
| **Q-10** Length/empty/JSON | — | Python-only validation bypassable. | §5 (Option C, **approved D-2**) and §7 constraints. | Options A/B (historical, not selected). | Decided (D-2) |
| **Q-11** HTTP mapping | `dispatch_views` uses JSON `{"error"}` + 401/403/400 pattern (F-6); O-06 fixed 400/409/503 with stable codes. | Wrong mapping hides audit meaning. | Audited ambiguity → **409** with code `MISSION_PLANNING_AMBIGUOUS_DATA` and the Planning Record `reference` in the body (data, not a promise of review); `ReadinessSourceUnavailable`/commit failure → 503; ordinary invalid input → 400; idempotency-key reuse → 409 `IDEMPOTENCY_KEY_REUSED`. Response returned **after** commit, never an exception raised inside the atomic block. | 422 for ambiguity (conflicts with O-06 set). | Yes (confirm; final in WP-D) |
| **Q-12** *(new)* Non-canonical Shipment refs (CORR-03) | F-4 vs LOG-929 input rules: `Shipment.source_vendor_order_ref` / `source_store_ref` accept any string; the Read Port requires `^[1-9][0-9]*$` and raises `ReadinessPortInputError` for anything else. | Data ambiguity would surface as a caller error, never be audited, or be swallowed. | **Source-data inconsistency, not operator input error.** Before any port call, WP-D evaluates, for each resolved Shipment in manifest order, whether `source_vendor_order_ref` and `source_store_ref` match the canonical rule (the generation is an integer ≥ 1 by DB check and the authorization identity is a typed UUID). A failure raises the dedicated `AmbiguousPlanningData` (§5 of LOG-930) with code `SHIPMENT_SOURCE_REF_NONCANONICAL`. **Evidence:** the failing Shipment's row has `readiness_evaluation=NOT_EVALUATED`, empty readiness columns, all mismatch flags FALSE and `diagnostic_code=SHIPMENT_SOURCE_REF_NONCANONICAL`; every other Shipment row is `NOT_EVALUATED` with an empty code. **The Readiness Port is not called at all for the batch** (so it is never called with the invalid reference, and no readiness result is fabricated or partially mixed with an inconsistent batch). The rejection is persisted by the approved O-10 design (savepoint rolled back, rejected record plus evidence written in the outer transaction from in-memory values, result returned, commit, then HTTP 409). Raw non-canonical strings are stored only in the Shipment-own columns `shipment_vendor_order_ref` / `shipment_store_ref` (identity references ≤ 64 chars), never in a verified-evidence column. | Treat as `ReadinessPortInputError` (unaudited 400/500): rejected, as the data issue is not the operator's input. | **Yes** (D-11: catalog entry, classification, pre-port behaviour) |
| **Q-13** *(new)* Port reason-code contract | LOG-929 did not define the reason-code value set. | — | **RESOLVED — owner approved (2026-12-15):** five stable Port codes in LOG-929 §8.1; record stores the general `READINESS_SOURCE_INCONSISTENT`, evidence stores the exact Port code (§6). | — | Resolved. *(Supersedes the earlier "open / blocking precondition" row.)* |
| **Q-14** Store eligibility basis persistence | PO-1 required a stable basis but did not decide its Logistics persistence location. | Positive basis could be lost or duplicated across Shipment rows. | **RESOLVED by LOG-941-D1:** persist the positive observation once on `MissionPlanningRecord`; do not duplicate it in Evidence; preserve D-8 with a separate subject Store ref. | — | Owner-approved 2026-12-19. |

## 10. Transaction and lock analysis (**[inference]**; not a proven graph; no test or SQL run)

1. **Order:** `A0-U (actor User) → A0-M (Membership) → [replay lookup] → B → C1`. A0-U is **not implemented anywhere** (F-7), so this order is a WP-D requirement, not current behaviour.
2. **Ascending Shipment PK (B):** guaranteed only by the F-3 pattern — resolve references to PKs by an unlocked read, `select_for_update().filter(pk__in=…).order_by("pk")`, verify the locked set equals the resolved set. The existing service's later unordered `select_for_update` then re-locks rows **already held by the same transaction**, which does not wait **[PG-doc]**; so ordering is guaranteed by the pre-lock, **not** by the service. The service is unchanged.
3. **Savepoint rollback:** row locks acquired inside the rolled-back subtransaction (Shipment, Mission, inserted rows) are released; locks taken before the savepoint (A0) remain **[PG-doc]**.
4. **Evidence insert after rollback:** each evidence row's `shipment` FK check takes `FOR KEY SHARE` on that Shipment row — a **B-phase** lock, now re-acquired without the earlier `FOR UPDATE`. It can wait on a concurrent `FOR UPDATE` holder. Mitigation: insert evidence in **ascending Shipment PK** order (the `position` column carries manifest order), and write the rejected record first. FK checks on `planning_record` and `actor` are on own-transaction rows or A0-held rows (§9 Q-8).
5. **Success path:** FKs to Shipments are covered by the held `FOR UPDATE`; FK to the new Mission is an own-transaction row.
6. **Conditional unique index:** concurrent `CREATED` inserts for the same `(actor, key)` would block on the index until the first commits/rolls back — a wait edge that exists only if per-actor serialization at A0 fails to prevent the overlap; WP-D's graph must include it. A unique violation is handled in a nested savepoint, then the winner is re-read.
7. **Correlation unique:** collision is practically impossible (UUID4) and aborts the transaction.
8. **Evidence order vs manifest order:** the manifest order is `position`; lock/insert order is PK order; both are recorded, never conflated.
9. **Commit failure:** deferrable FK checks fire at commit; failure rolls back success and rejection alike → 503; the response must not claim an audit record exists.
10. **Isolation (U-8 RESOLVED by D-12, §10.1):** evidence is built from in-memory observations; nothing re-reads after rollback. The WP-C transaction runs at `READ COMMITTED` (D-12); no stronger consistency is claimed. *(Earlier wording "U-8 open … unqualified isolation level" is historical.)*
11. **Not claimed:** deadlock-freedom; reconciliation of `LOGISTICS_ARCHITECTURE.md` (WP-D); adversarial two-transaction specification (WP-D).

### 10.1 WP-C transaction isolation and ownership (D-12, owner-approved 2026-12-16 — U-8 RESOLVED)
1. The WP-C orchestration transaction **must use PostgreSQL `READ COMMITTED`**.
2. The requirement is **limited to the WP-C transaction.** The global Django `DATABASES` configuration and the isolation of other modules are **not** changed (current code: settings declare no isolation level; no change is made).
3. The isolation level must be set **at the start of the transaction, before the first query or database operation.**
4. The WP-C transaction **owns its own start.** If WP-C would run inside another transaction, or the isolation level cannot be set before the first query, the operation **fails closed** (no Mission, no record, no partial effect).
5. The **exact mechanism** is to be defined in the WP-C implementation design; **no code change is allowed now.** Constraints the implementation design must address, recorded here without deciding them: PostgreSQL can change a transaction's isolation only before its first query, so the setting must precede every query (including any authorization lookup); an entry-time check that the caller is not already in an atomic block; and the observation that Django's `TestCase` wraps tests in a transaction, so tests of this behaviour need a suitable non-wrapping test class (a test-design question, not decided).
6. **No stronger guarantee is claimed.** `READ COMMITTED` does **not** keep Stores readiness stable until the end of the transaction: the Read Port is non-locking and Store state may change after it is read.
7. Independent controls remain required: the readiness re-check at Offer issuance (O-12, separate package) and the final Pickup/Handover validation.
8. Interaction with the O-10 design is unchanged: the outer transaction owns authorization and locks, the savepoint encloses admission and creation, and evidence is written from in-memory values (§10 item 10).
9. Read Port boundary (LOG-929 §9.1): the Port itself stays read-only and non-locking, needs no outer transaction, creates no transaction and **guarantees no isolation level for standalone use**; when called from WP-C it follows the calling transaction's isolation.

## 11. Acceptance criteria for a future, separately authorized WP-C implementation (**[proposal]**)
1. Only `planning_models.py`, facade import, migration `0016` (and the targeted test module) change; `Mission` and the service untouched.
2. `makemigrations --check` clean; forward migration on empty PostgreSQL succeeds; reverse on empty tables succeeds.
3. Database-level tests prove each CHECK/UNIQUE in §7 rejects its violating row via raw `INSERT` (not through `save()`), including the partial unique index, the shape checks, and the mismatch representation chosen.
4. Django-layer immutability tests (update, delete, bulk ops) pass; the documented limitation is repeated in the code docstring.
5. A field-list test proves no customer/snapshot/free-text field exists on either model.
6. No test changes to existing Mission/Pickup/Dispatch suites.
7. Targeted tests only, authorized separately; no full suite, no CI without authorization.
8. **Preconditions before authorization:** Q-13 resolved and D-1..D-11 owner-approved (both **done**, 2026-12-15). They are **not** an implementation authorization: an explicit, separate WP-C authorization is still required.
9. The record-level six-code catalog matches `log_mpr_reason_enum` and the service constants; the evidence-level ten-code catalog (plus empty) matches `log_mpe_enums` and the service constants; the two catalogs are **not** required to be identical, and a test fails if either diverges from its own definition or from the §6.3 mapping. A test also proves `AFFECTED_BY_SOURCE_INCONSISTENCY` rows store the exact Port code (never `READINESS_SOURCE_INCONSISTENT`), and that `READINESS_SOURCE_INCONSISTENT` is rejected by the evidence CHECK.
10. Raw-`INSERT` tests prove `log_mpe_mismatch_flags`: `IDENTITY_MISMATCH` with no flag is rejected; any other outcome (including NULL) with a flag TRUE is rejected; `IDENTITY_MISMATCH` with at least one flag is accepted.
11. Service-level tests (separately authorized) prove: a Shipment with a non-canonical `source_vendor_order_ref` or `source_store_ref` yields an audited `REJECTED_AMBIGUOUS` record with code `SHIPMENT_SOURCE_REF_NONCANONICAL`, `NOT_EVALUATED` evidence, and **zero** Read Port calls; no Mission is created; the record does not reserve the client key.
12. **D-12 (LOG-935 owner-approved ownership clarification):** the WP-D Mission Planning orchestration operation owns the outermost transaction and sets `READ COMMITTED` before its first query while using WP-C persistence; invoking the orchestration inside an existing transaction (or when the level cannot be set first) fails closed with no Mission/record/evidence written. No change appears in global `DATABASES` settings or in other modules' transactions; no test or doc asserts that readiness is stable until the end of the transaction. Test-class suitability (non-wrapping transaction) is part of the implementation design. This changes the proposed transaction owner from the earlier WP-C wording; it does not change D-12's approved isolation-level constraint.
13. **D-13 (scope: Shipment snapshot canonical serialization only):** exactly one Shipment-snapshot canonical-serialization implementation exists (proposed `logistics/shipments/snapshot_serialization.py`); `logistics/shipments/services.py` and the WP-C SI-2 check import it (a static/search check fails on a second **snapshot** serializer); characterization tests prove byte-identical output and identical accept/reject behaviour before and after the move (object-only, JSON-value validation, `ensure_ascii=False`, `sort_keys=True`, compact separators, `allow_nan=False`, UTF-8); SI-2 hashes the same bytes and reports `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; the function is not exported as a public API. **This criterion applies exclusively to Shipment snapshot canonical serialization.** It does **not** prohibit a separately defined, versioned request-fingerprint serialization format under D-3 (`request_fingerprint_version`); that format is **not decided or implemented here** and remains for the implementation design and architect review.

## 12. Out of scope
Changing Django `DATABASES` settings or any module's isolation level (D-12 is limited to the WP-C transaction); creating `snapshot_serialization.py` or moving `_canonical_snapshot` (D-13 is a design decision only).
Models, migration, services, routes, views, tests; changes to `Mission`, `create_mission_with_manifest`, Orders, Stores, Accounts; the Readiness Read Port or Store eligibility source contract; Pickup/Custody/Handoff/Offer; O-09; O-12; WP-D; WP-E; any trigger or SQL; `LOGISTICS_ARCHITECTURE.md` edits; CI/Actions; deployment.

## 13. Owner decisions D-1..D-13 — **APPROVED** (D-1..D-11 on 2026-12-15; D-12, D-13 on 2026-12-16)

*(Supersedes the earlier "decisions requiring approval" summary; the proposals remain in §9 as history.)* Approved decisions are design decisions; **no implementation or test authorization follows**.

| ID | Approved decision |
|---|---|
| D-1 | Missions without Planning Records are accepted for legacy/test paths. The future WP-D operator entry point **must** create a Planning Record. |
| D-2 | Option C: three independent Boolean mismatch fields (§5). |
| D-3 | Versioned SHA-256 request fingerprints with a `request_fingerprint_version` column. |
| D-4 | **No** PostgreSQL immutability trigger in the first WP-C slice. A separate hardening migration (UPDATE/DELETE **and TRUNCATE** protection) is required before pilot/production. Until then no database-level immutability is claimed (future hardening requirement, not implemented protection). |
| D-5 | Planning Records and Evidence retained indefinitely; no purge; archival needs a separate design and owner approval. |
| D-6 | The record rejection-reason catalog is enforced by DB CHECK. Evidence diagnostic codes have their **own** separately defined catalog and CHECK (§6). |
| D-7 | SI-2 and SI-3 are re-evaluated **after** Shipment locks, with two distinct codes. *(Original wording: how canonical snapshot serialization is exposed was left to a future implementation decision. **Superseded for serialization by D-13**; the two-code and after-lock parts stand.)* |
| D-8 | `MissionPlanningRecord.store_ref` is NULL for every rejected record in V1. |
| D-9 | WP-D must acquire the actor `User` row lock in A0-U **before** Shipment locks and before any audit insertion, and re-read actor active status and Operations Membership under the approved lock sequence. **Future WP-D requirement, not a fact about current code** (no Logistics code locks `User` today, F-7). |
| D-10 | O-06 HTTP mapping preserved: ordinary invalid input 400; audited ambiguous planning data 409; infrastructure/commit failure 503. Responses must not claim persistence before commit. |
| D-11 | A non-canonical Shipment source reference is source-data inconsistency, not operator input error. The rejected record and evidence are persisted; affected evidence is `NOT_EVALUATED` with `SHIPMENT_SOURCE_REF_NONCANONICAL`; the Readiness Port is **not called** for any item in that batch. |
| D-12 | **U-8 resolved.** The WP-C orchestration transaction uses PostgreSQL `READ COMMITTED`, limited to that transaction (no change to Django `DATABASES` or other modules); set before the first query; the transaction owns its start and **fails closed** if nested or if the level cannot be set first; mechanism defined in the WP-C implementation design (§10.1). It does not guarantee stable Store readiness; Offer-time and Pickup/Handover controls remain required. The Read Port stays read-only, non-locking, transaction-free and gives no isolation guarantee when used standalone. Approved 2026-12-16 (LOG-933). |
| D-13 | Snapshot canonical serialization has **one shared internal implementation** (proposed `logistics/shipments/snapshot_serialization.py`), used by the current Shipment service and by WP-C SI-2; internal, not public API; semantics unchanged; SHA-256 over the same bytes; failure code `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; SI-3 unchanged; no copied serializer in WP-C (§6.5). Approved 2026-12-16 (LOG-933). |

**Resolved:** U-8 (D-12, LOG-933); Q-13 (LOG-929 §8.1); Q-14 (LOG-941-D1). **No open design decision from this list remains;** implementation still requires separate authorization. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**.

## 14. Verification record
Documentation only. LOG-941-D1 adds a Record-level Store eligibility observation design; no code, migration, SQL, Django command, test, CI, workflow or deployment was run or changed. Evidence: source reading of `main` @ `2a43242…` and documented PostgreSQL/Django semantics (not executed). Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**.
` |
| Record | `log_mpr_actor_key_created_uniq` (30) | partial UNIQUE index | `(actor_id, client_idempotency_key) WHERE outcome='CREATED'` — a **unique index**, checked immediately (not deferrable) **[PG-doc]** |
| Record | `log_mpr_correlation_uniq` | UNIQUE | `request_correlation` |
| Record | (implicit) | UNIQUE | `reference`; `mission_id` (OneToOne) |
| Record | `log_mpr_actor_created_idx` | INDEX | `(actor_id, created_at)` — Django's automatic FK index on `actor_id` becomes redundant; optional `db_index=False` on the FK (minor) |
| Record | `log_mpr_outcome_created_idx` | INDEX | `(outcome, created_at)` |
| Record | `log_mpr_store_created_idx` | INDEX | `(store_ref, created_at)` (CREATED rows only populate it) |
| Evidence | `log_mpe_record_ship_uniq` | UNIQUE | `(planning_record_id, shipment_id)` |
| Evidence | `log_mpe_record_pos_uniq` | UNIQUE | `(planning_record_id, position)` |
| Evidence | `log_mpe_pos_gen_positive` | CHECK | `position >= 1 AND generation >= 1` |
| Evidence | `log_mpe_readiness_shape` | CHECK | rules 1–5 of §4.2 (rule 6 is the separate `log_mpe_mismatch_flags`) |
| Evidence | `log_mpe_enums` | CHECK | `IN (…)` for `readiness_evaluation`, `readiness_outcome`, and `diagnostic_code` (the ten evidence-level codes of §6.2 or empty; **not** the record-level list and **without** `READINESS_SOURCE_INCONSISTENT`) |
| Evidence | `log_mpe_mismatch_flags` | CHECK | `(readiness_outcome='IDENTITY_MISMATCH' AND (mismatch_vendor_order OR mismatch_store OR mismatch_generation)) OR ((readiness_outcome IS NULL OR readiness_outcome<>'IDENTITY_MISMATCH') AND NOT mismatch_vendor_order AND NOT mismatch_store AND NOT mismatch_generation)` — Option C only (§5) |
| Evidence | `log_mpe_hash_hex` | CHECK | `shipment_source_snapshot_sha256 ~ '^[0-9a-f]{64}$'` |
| Evidence | `log_mpe_verified_store_canon` | CHECK | `verified_readiness_store_ref IS NULL OR … ~ '^[1-9][0-9]*$'` |
| Evidence | `log_mpe_ship_created_idx` | INDEX | `(shipment_id, created_at)` (FK index on `shipment_id` also automatic) |

All names are `<30` for indexes and `<63` otherwise (computed: longest index name 27, longest constraint name 30). The conditional unique **cannot** be deferrable and cannot be an `ON CONFLICT` target without matching the predicate; services must handle `IntegrityError` inside a savepoint (LOG-930 §7.3).

**Record-level cross-row gaps (service-only, stated):** a record's evidence rows are not DB-checked to exist or be complete; a `CREATED` record could be inserted without evidence by raw SQL. A trigger could close this (D-4).

## 8. Migration design (**not created**)

- Number **`0016`** (verified: latest is `0015_courier_custody_database_guards`).
- `dependencies = [("logistics", "0015_courier_custody_database_guards"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]` (pattern of `0005`/`0006`/`0010`).
- Order: `CreateModel MissionPlanningRecord` (fields, then constraints/indexes via `options`) → `CreateModel MissionPlanningEvidence` (FKs to record and `logistics.Shipment`) → constraints. `Mission`, `Shipment` untouched. No `RunPython`/`RunSQL` in this migration (a trigger is a separate later migration, D-4).
- Constraint/index naming: as §7; explicit names, never auto-generated.
- **No backfill.** No historical Mission receives an invented Planning Record or actor.
- **Reverse migration:** additive forward step; `migrate logistics 0015` drops both tables. **If any Planning Record or Evidence row exists, this destroys audit evidence and is not an ordinary rollback**; it requires separate explicit owner authorization and a preservation plan (export of both tables) first. Only reversing on empty tables carries no evidence loss.
- Verification at implementation time (not run now): `makemigrations --check`, PostgreSQL migrate forward/back on an empty database; manual-only CI per policy.

## 9. Q-1 … Q-11 (and new Q-12/Q-13)

| Q | Current code | Risk | Recommended answer | Alternatives (consequence) | Owner decision? |
|---|---|---|---|---|---|
| **Q-1** Mission without Record | F-2: service has no caller; tests create Missions directly. | Missions invisible to the audit trail; later operators cannot tell who created them. | Accept for legacy/test paths; WP-D entry is the only operator path; add an explicit statement that `planning_record` is absent for legacy. Revisit restricting direct calls after WP-D. | Restrict service to be private now (breaks 7 test files + `orders/tests.py` and violates "do not change the service"). | Yes (D-1: accept absence for legacy). |
| **Q-2** Fingerprint | Service compares manifest snapshot only. | Silent divergence if canonicalization changes. | SHA-256 of canonical JSON (`sort_keys`, compact, `ensure_ascii=False`, as `_canonical_snapshot`) of `{"schema":"…request/v1","shipment_references":[ordered canonical UUID strings]}`; excludes actor, key, correlation; add `request_fingerprint_version` (=1). Replay requires equal version **and** fingerprint; a different version is treated as a different request. | No version column (a future change would break replay comparisons silently). | Decided (D-3). Note: if the request-fingerprint canonical JSON is produced by code, it must not introduce a copied serializer (D-13 spirit); whether it reuses the shared function or is a separately defined, versioned format is left to the implementation design for architect review. |
| **Q-3** Replay by inactive/unauthorized actor | `has_permission` denies inactive actor/membership (F-6). | A formerly authorized actor retrieving a Mission. | **Deny**: authorization is rechecked first (A0 under lock in WP-D); replay is allowed only for a currently authorized actor. Reading history is a separate (audit) permission, not replay. | Allow replay for audit convenience (weakens O-03). | No, follows O-03; confirm. |
| **Q-4** PG immutability trigger | Django-layer only; precedent `0015` installs triggers (F-10). | Raw SQL/ORM bypass can rewrite/delete audit rows; triggers do not stop `TRUNCATE` (needs a statement trigger), superusers, or DDL. | Not in the first slice; **separate hardening migration** before pilot/production, mirroring `0015` (BEFORE UPDATE OR DELETE, plus TRUNCATE guard), with its own review. Until then, no DB-level immutability claim. | Include now (larger first slice, trigger-testing burden); never (audit evidence stays bypassable). | **Yes** |
| **Q-5** Retention/archive | None. | Unbounded growth; `PROTECT` blocks deleting actors/Shipments/Missions with history. | Retain indefinitely; no purge; archival needs its own design and owner approval; rows are small (scalars/hashes). | TTL/purge (conflicts with immutability/PROTECT). | **Yes** |
| **Q-6** SI-2/SI-3 | F-5: both checks exist only at Shipment creation. | Out-of-band tampering undetected; extra reads/hash per Shipment (cap 20, O-04 → negligible). | Evaluate **after** B locks on the locked rows: SI-2 recompute hash over the stored snapshot using the same canonicalization (**superseded by D-13:** the serialization comes from the single shared internal module approved in D-13, §6.5 — not a public helper and not a copy); SI-3 the four equalities. Two codes (§6); the canonical-reference check (Q-12) runs with them, before any port call. Failure ⇒ audited rejection. | Skip SI checks entirely (loses tamper detection); fold into one code. | Decided (D-7, D-13) |
| **Q-7** `store_ref` on rejections | — | Unverified identity shown as verified. | NULL for all rejections in V1 (§3.1); per-Shipment own refs live on evidence. | Populate when Shipments agree. | Yes |
| **Q-8** A0-U coverage | **F-7: no code locks `User`.** `has_permission` is non-locking; Stores takes `FOR UPDATE` on `User` (F-8). | The `actor` FK insert takes `FOR KEY SHARE` on the actor `User` row (conflicts with `FOR UPDATE`, not `FOR NO KEY UPDATE`) **[PG-doc]**. With no earlier User lock, that is a **late** (after Shipment/Mission) lock on an A0-phase row, and can wait behind a Stores `FOR UPDATE` holder. | Requirement for WP-D: the orchestration must lock the actor `User` row (A0-U) **before** B and **before** any audit insert, re-reading `is_active` and membership under lock; then the FK check is non-waiting (own stronger lock held). | Take the lock late (creates a reverse-phase edge); skip the FK (loses PROTECT attribution). | Yes (WP-D lock decision) |
| **Q-9** Internal key | Any string accepted by the service. | Generated key reused/forged by a direct caller; service replays a stranger's Mission if key collides. | `op-plan-` + `uuid4().hex` (40 chars); never exposed; orchestration asserts `created is True` and fails closed otherwise. Prefix cannot be reserved without changing `Mission` (out of scope) — convention plus a static test at implementation. | New Mission column/constraint (violates "do not change Mission"). | No (confirm) |
| **Q-10** Length/empty/JSON | — | Python-only validation bypassable. | §5 (Option C, **approved D-2**) and §7 constraints. | Options A/B (historical, not selected). | Decided (D-2) |
| **Q-11** HTTP mapping | `dispatch_views` uses JSON `{"error"}` + 401/403/400 pattern (F-6); O-06 fixed 400/409/503 with stable codes. | Wrong mapping hides audit meaning. | Audited ambiguity → **409** with code `MISSION_PLANNING_AMBIGUOUS_DATA` and the Planning Record `reference` in the body (data, not a promise of review); `ReadinessSourceUnavailable`/commit failure → 503; ordinary invalid input → 400; idempotency-key reuse → 409 `IDEMPOTENCY_KEY_REUSED`. Response returned **after** commit, never an exception raised inside the atomic block. | 422 for ambiguity (conflicts with O-06 set). | Yes (confirm; final in WP-D) |
| **Q-12** *(new)* Non-canonical Shipment refs (CORR-03) | F-4 vs LOG-929 input rules: `Shipment.source_vendor_order_ref` / `source_store_ref` accept any string; the Read Port requires `^[1-9][0-9]*$` and raises `ReadinessPortInputError` for anything else. | Data ambiguity would surface as a caller error, never be audited, or be swallowed. | **Source-data inconsistency, not operator input error.** Before any port call, WP-D evaluates, for each resolved Shipment in manifest order, whether `source_vendor_order_ref` and `source_store_ref` match the canonical rule (the generation is an integer ≥ 1 by DB check and the authorization identity is a typed UUID). A failure raises the dedicated `AmbiguousPlanningData` (§5 of LOG-930) with code `SHIPMENT_SOURCE_REF_NONCANONICAL`. **Evidence:** the failing Shipment's row has `readiness_evaluation=NOT_EVALUATED`, empty readiness columns, all mismatch flags FALSE and `diagnostic_code=SHIPMENT_SOURCE_REF_NONCANONICAL`; every other Shipment row is `NOT_EVALUATED` with an empty code. **The Readiness Port is not called at all for the batch** (so it is never called with the invalid reference, and no readiness result is fabricated or partially mixed with an inconsistent batch). The rejection is persisted by the approved O-10 design (savepoint rolled back, rejected record plus evidence written in the outer transaction from in-memory values, result returned, commit, then HTTP 409). Raw non-canonical strings are stored only in the Shipment-own columns `shipment_vendor_order_ref` / `shipment_store_ref` (identity references ≤ 64 chars), never in a verified-evidence column. | Treat as `ReadinessPortInputError` (unaudited 400/500): rejected, as the data issue is not the operator's input. | **Yes** (D-11: catalog entry, classification, pre-port behaviour) |
| **Q-13** *(new)* Port reason-code contract | LOG-929 did not define the reason-code value set. | — | **RESOLVED — owner approved (2026-12-15):** five stable Port codes in LOG-929 §8.1; record stores the general `READINESS_SOURCE_INCONSISTENT`, evidence stores the exact Port code (§6). | — | Resolved. *(Supersedes the earlier "open / blocking precondition" row.)* |
| **Q-14** Store eligibility basis persistence | PO-1 required a stable basis but did not decide its Logistics persistence location. | Positive basis could be lost or duplicated across Shipment rows. | **RESOLVED by LOG-941-D1:** persist the positive observation once on `MissionPlanningRecord`; do not duplicate it in Evidence; preserve D-8 with a separate subject Store ref. | — | Owner-approved 2026-12-19. |

## 10. Transaction and lock analysis (**[inference]**; not a proven graph; no test or SQL run)

1. **Order:** `A0-U (actor User) → A0-M (Membership) → [replay lookup] → B → C1`. A0-U is **not implemented anywhere** (F-7), so this order is a WP-D requirement, not current behaviour.
2. **Ascending Shipment PK (B):** guaranteed only by the F-3 pattern — resolve references to PKs by an unlocked read, `select_for_update().filter(pk__in=…).order_by("pk")`, verify the locked set equals the resolved set. The existing service's later unordered `select_for_update` then re-locks rows **already held by the same transaction**, which does not wait **[PG-doc]**; so ordering is guaranteed by the pre-lock, **not** by the service. The service is unchanged.
3. **Savepoint rollback:** row locks acquired inside the rolled-back subtransaction (Shipment, Mission, inserted rows) are released; locks taken before the savepoint (A0) remain **[PG-doc]**.
4. **Evidence insert after rollback:** each evidence row's `shipment` FK check takes `FOR KEY SHARE` on that Shipment row — a **B-phase** lock, now re-acquired without the earlier `FOR UPDATE`. It can wait on a concurrent `FOR UPDATE` holder. Mitigation: insert evidence in **ascending Shipment PK** order (the `position` column carries manifest order), and write the rejected record first. FK checks on `planning_record` and `actor` are on own-transaction rows or A0-held rows (§9 Q-8).
5. **Success path:** FKs to Shipments are covered by the held `FOR UPDATE`; FK to the new Mission is an own-transaction row.
6. **Conditional unique index:** concurrent `CREATED` inserts for the same `(actor, key)` would block on the index until the first commits/rolls back — a wait edge that exists only if per-actor serialization at A0 fails to prevent the overlap; WP-D's graph must include it. A unique violation is handled in a nested savepoint, then the winner is re-read.
7. **Correlation unique:** collision is practically impossible (UUID4) and aborts the transaction.
8. **Evidence order vs manifest order:** the manifest order is `position`; lock/insert order is PK order; both are recorded, never conflated.
9. **Commit failure:** deferrable FK checks fire at commit; failure rolls back success and rejection alike → 503; the response must not claim an audit record exists.
10. **Isolation (U-8 RESOLVED by D-12, §10.1):** evidence is built from in-memory observations; nothing re-reads after rollback. The WP-C transaction runs at `READ COMMITTED` (D-12); no stronger consistency is claimed. *(Earlier wording "U-8 open … unqualified isolation level" is historical.)*
11. **Not claimed:** deadlock-freedom; reconciliation of `LOGISTICS_ARCHITECTURE.md` (WP-D); adversarial two-transaction specification (WP-D).

### 10.1 WP-C transaction isolation and ownership (D-12, owner-approved 2026-12-16 — U-8 RESOLVED)
1. The WP-C orchestration transaction **must use PostgreSQL `READ COMMITTED`**.
2. The requirement is **limited to the WP-C transaction.** The global Django `DATABASES` configuration and the isolation of other modules are **not** changed (current code: settings declare no isolation level; no change is made).
3. The isolation level must be set **at the start of the transaction, before the first query or database operation.**
4. The WP-C transaction **owns its own start.** If WP-C would run inside another transaction, or the isolation level cannot be set before the first query, the operation **fails closed** (no Mission, no record, no partial effect).
5. The **exact mechanism** is to be defined in the WP-C implementation design; **no code change is allowed now.** Constraints the implementation design must address, recorded here without deciding them: PostgreSQL can change a transaction's isolation only before its first query, so the setting must precede every query (including any authorization lookup); an entry-time check that the caller is not already in an atomic block; and the observation that Django's `TestCase` wraps tests in a transaction, so tests of this behaviour need a suitable non-wrapping test class (a test-design question, not decided).
6. **No stronger guarantee is claimed.** `READ COMMITTED` does **not** keep Stores readiness stable until the end of the transaction: the Read Port is non-locking and Store state may change after it is read.
7. Independent controls remain required: the readiness re-check at Offer issuance (O-12, separate package) and the final Pickup/Handover validation.
8. Interaction with the O-10 design is unchanged: the outer transaction owns authorization and locks, the savepoint encloses admission and creation, and evidence is written from in-memory values (§10 item 10).
9. Read Port boundary (LOG-929 §9.1): the Port itself stays read-only and non-locking, needs no outer transaction, creates no transaction and **guarantees no isolation level for standalone use**; when called from WP-C it follows the calling transaction's isolation.

## 11. Acceptance criteria for a future, separately authorized WP-C implementation (**[proposal]**)
1. Only `planning_models.py`, facade import, migration `0016` (and the targeted test module) change; `Mission` and the service untouched.
2. `makemigrations --check` clean; forward migration on empty PostgreSQL succeeds; reverse on empty tables succeeds.
3. Database-level tests prove each CHECK/UNIQUE in §7 rejects its violating row via raw `INSERT` (not through `save()`), including the partial unique index, the shape checks, and the mismatch representation chosen.
4. Django-layer immutability tests (update, delete, bulk ops) pass; the documented limitation is repeated in the code docstring.
5. A field-list test proves no customer/snapshot/free-text field exists on either model.
6. No test changes to existing Mission/Pickup/Dispatch suites.
7. Targeted tests only, authorized separately; no full suite, no CI without authorization.
8. **Preconditions before authorization:** Q-13 resolved and D-1..D-11 owner-approved (both **done**, 2026-12-15). They are **not** an implementation authorization: an explicit, separate WP-C authorization is still required.
9. The record-level six-code catalog matches `log_mpr_reason_enum` and the service constants; the evidence-level ten-code catalog (plus empty) matches `log_mpe_enums` and the service constants; the two catalogs are **not** required to be identical, and a test fails if either diverges from its own definition or from the §6.3 mapping. A test also proves `AFFECTED_BY_SOURCE_INCONSISTENCY` rows store the exact Port code (never `READINESS_SOURCE_INCONSISTENT`), and that `READINESS_SOURCE_INCONSISTENT` is rejected by the evidence CHECK.
10. Raw-`INSERT` tests prove `log_mpe_mismatch_flags`: `IDENTITY_MISMATCH` with no flag is rejected; any other outcome (including NULL) with a flag TRUE is rejected; `IDENTITY_MISMATCH` with at least one flag is accepted.
11. Service-level tests (separately authorized) prove: a Shipment with a non-canonical `source_vendor_order_ref` or `source_store_ref` yields an audited `REJECTED_AMBIGUOUS` record with code `SHIPMENT_SOURCE_REF_NONCANONICAL`, `NOT_EVALUATED` evidence, and **zero** Read Port calls; no Mission is created; the record does not reserve the client key.
12. **D-12 (LOG-935 owner-approved ownership clarification):** the WP-D Mission Planning orchestration operation owns the outermost transaction and sets `READ COMMITTED` before its first query while using WP-C persistence; invoking the orchestration inside an existing transaction (or when the level cannot be set first) fails closed with no Mission/record/evidence written. No change appears in global `DATABASES` settings or in other modules' transactions; no test or doc asserts that readiness is stable until the end of the transaction. Test-class suitability (non-wrapping transaction) is part of the implementation design. This changes the proposed transaction owner from the earlier WP-C wording; it does not change D-12's approved isolation-level constraint.
13. **D-13 (scope: Shipment snapshot canonical serialization only):** exactly one Shipment-snapshot canonical-serialization implementation exists (proposed `logistics/shipments/snapshot_serialization.py`); `logistics/shipments/services.py` and the WP-C SI-2 check import it (a static/search check fails on a second **snapshot** serializer); characterization tests prove byte-identical output and identical accept/reject behaviour before and after the move (object-only, JSON-value validation, `ensure_ascii=False`, `sort_keys=True`, compact separators, `allow_nan=False`, UTF-8); SI-2 hashes the same bytes and reports `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; the function is not exported as a public API. **This criterion applies exclusively to Shipment snapshot canonical serialization.** It does **not** prohibit a separately defined, versioned request-fingerprint serialization format under D-3 (`request_fingerprint_version`); that format is **not decided or implemented here** and remains for the implementation design and architect review.

## 12. Out of scope
Changing Django `DATABASES` settings or any module's isolation level (D-12 is limited to the WP-C transaction); creating `snapshot_serialization.py` or moving `_canonical_snapshot` (D-13 is a design decision only).
Models, migration, services, routes, views, tests; changes to `Mission`, `create_mission_with_manifest`, Orders, Stores, Accounts; the Readiness Read Port or Store eligibility source contract; Pickup/Custody/Handoff/Offer; O-09; O-12; WP-D; WP-E; any trigger or SQL; `LOGISTICS_ARCHITECTURE.md` edits; CI/Actions; deployment.

## 13. Owner decisions D-1..D-13 — **APPROVED** (D-1..D-11 on 2026-12-15; D-12, D-13 on 2026-12-16)

*(Supersedes the earlier "decisions requiring approval" summary; the proposals remain in §9 as history.)* Approved decisions are design decisions; **no implementation or test authorization follows**.

| ID | Approved decision |
|---|---|
| D-1 | Missions without Planning Records are accepted for legacy/test paths. The future WP-D operator entry point **must** create a Planning Record. |
| D-2 | Option C: three independent Boolean mismatch fields (§5). |
| D-3 | Versioned SHA-256 request fingerprints with a `request_fingerprint_version` column. |
| D-4 | **No** PostgreSQL immutability trigger in the first WP-C slice. A separate hardening migration (UPDATE/DELETE **and TRUNCATE** protection) is required before pilot/production. Until then no database-level immutability is claimed (future hardening requirement, not implemented protection). |
| D-5 | Planning Records and Evidence retained indefinitely; no purge; archival needs a separate design and owner approval. |
| D-6 | The record rejection-reason catalog is enforced by DB CHECK. Evidence diagnostic codes have their **own** separately defined catalog and CHECK (§6). |
| D-7 | SI-2 and SI-3 are re-evaluated **after** Shipment locks, with two distinct codes. *(Original wording: how canonical snapshot serialization is exposed was left to a future implementation decision. **Superseded for serialization by D-13**; the two-code and after-lock parts stand.)* |
| D-8 | `MissionPlanningRecord.store_ref` is NULL for every rejected record in V1. |
| D-9 | WP-D must acquire the actor `User` row lock in A0-U **before** Shipment locks and before any audit insertion, and re-read actor active status and Operations Membership under the approved lock sequence. **Future WP-D requirement, not a fact about current code** (no Logistics code locks `User` today, F-7). |
| D-10 | O-06 HTTP mapping preserved: ordinary invalid input 400; audited ambiguous planning data 409; infrastructure/commit failure 503. Responses must not claim persistence before commit. |
| D-11 | A non-canonical Shipment source reference is source-data inconsistency, not operator input error. The rejected record and evidence are persisted; affected evidence is `NOT_EVALUATED` with `SHIPMENT_SOURCE_REF_NONCANONICAL`; the Readiness Port is **not called** for any item in that batch. |
| D-12 | **U-8 resolved.** The WP-C orchestration transaction uses PostgreSQL `READ COMMITTED`, limited to that transaction (no change to Django `DATABASES` or other modules); set before the first query; the transaction owns its start and **fails closed** if nested or if the level cannot be set first; mechanism defined in the WP-C implementation design (§10.1). It does not guarantee stable Store readiness; Offer-time and Pickup/Handover controls remain required. The Read Port stays read-only, non-locking, transaction-free and gives no isolation guarantee when used standalone. Approved 2026-12-16 (LOG-933). |
| D-13 | Snapshot canonical serialization has **one shared internal implementation** (proposed `logistics/shipments/snapshot_serialization.py`), used by the current Shipment service and by WP-C SI-2; internal, not public API; semantics unchanged; SHA-256 over the same bytes; failure code `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; SI-3 unchanged; no copied serializer in WP-C (§6.5). Approved 2026-12-16 (LOG-933). |

**Resolved:** U-8 (D-12, LOG-933); Q-13 (LOG-929 §8.1); Q-14 (LOG-941-D1). **No open design decision from this list remains;** implementation still requires separate authorization. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**.

## 14. Verification record
Documentation only. LOG-941-D1 adds a Record-level Store eligibility observation design; no code, migration, SQL, Django command, test, CI, workflow or deployment was run or changed. Evidence: source reading of `main` @ `2a43242…` and documented PostgreSQL/Django semantics (not executed). Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**.
