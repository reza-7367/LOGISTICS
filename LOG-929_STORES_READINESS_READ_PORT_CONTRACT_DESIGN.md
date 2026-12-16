# LOG-929 — WP-B: Stores-Owned Readiness Read Port Contract Design

- Repository: `reza-7367/LOGISTICS`
- Base: `main` at `63ea99c2e9fd063b2b21954026dadd4a1db64ad1` (merge of PR #77, LOG-928 / WP-A)
- Date: 2026-12-15
- Work package: WP-B of LOG-928 (decisions O-01 and O-05)
- Nature: **documentation-only contract design.** No Python, model, migration, SQL, Django command, test, CI or workflow was changed or run. The port is **not implemented**.
- Evidence class: **source inference** from the files in §2.5, plus general PostgreSQL documented behaviour where stated. Nothing here is SQL-confirmed, catalog-confirmed or runtime-reproduced.
- Status words: **Existing** = present in source at the base commit. **Proposed** = this document's contract proposal, awaiting architecture review. **Open** = undecided (none remain: U-8 was resolved by owner decision D-12, LOG-933, 2026-12-16; §9.1, §14.4).

**U-8 resolution (owner approved, 2026-12-16; LOG-933, D-12):** the WP-C transaction uses `READ COMMITTED`; the Read Port contract itself stays read-only, non-locking, transaction-free and gives no isolation guarantee for standalone use (§9.1). U-9 is unchanged. Earlier statements that U-8 is open are historical. Still a design proposal; not implemented; Physical Design Freeze NO; Global Implementation Authorization NO-GO.

**Q-13 resolution (owner approved, 2026-12-15; LOG-932):** the stable reason codes carried by `ReadinessSourceInconsistent` are defined in the new §8.1 (five codes). Earlier statements in this document that the reason-code value set is undefined are superseded by §8.1. The Read Port remains a **design proposal, not implemented**; U-8 remains open *(historical statement at the time of the Q-13 recording — **superseded by D-12 / LOG-933 (2026-12-16): U-8 is RESOLVED**, see the U-8 resolution paragraph above and §9.1)*; Physical Design Freeze NO; Global Implementation Authorization NO-GO.

**Architecture review resolution (2026-12-15).** The architect reviewed this proposal and resolved U-1..U-9 and two additional clarifications; they are recorded in §14.4, which is authoritative wherever earlier wording in this document differs (superseded wording is marked "superseded" or "(U-n decided)" in place). The contract remains a **design**: nothing is implemented. Approved architectural decisions are in §14.4; implementation details such as field and exception names stay proposed until the implementation package is authorized; U-8 remains open *(historically accurate at the time of this 2026-12-15 review; **superseded by D-12 / LOG-933 (2026-12-16): U-8 is RESOLVED**, see §9.1)*; requirements for later packages are listed in §14.5.

Physical Design Freeze: **NO**. Global Implementation Authorization: **NO-GO** outside separately approved bounded slices. This document grants no implementation authorization. **Historical status at this 2026-12-15 review:** WP-C, WP-D and WP-E had not started. Subsequently, WP-C physical design was completed and its decisions were recorded in LOG-931 / LOG-933; **WP-C implementation remains not started and unauthorized**. WP-D and WP-E remain not started; O-09 and O-12 are not designed here.

---

## 1. Purpose and scope

LOG-928 decided (O-01) that Logistics must obtain Store readiness through a **Stores-owned Read Port**, and (O-05) that the cross-domain identity reference is the **stable authorization UUID**. This document designs that port's public contract: its typed input and output, exact-generation and Store-consistency rules, latest-revision semantics, failure semantics, transaction and locking guarantees, and acceptance criteria for a future implementation.

The first consumer is the future Logistics Mission-creation admission gate (LOG-928 gate G-4). A second foreseeable consumer is the read-only Candidate Listing (WP-E). The port is read-only and carries no admission policy: it reports what Stores knows; Logistics decides whether a Shipment is admitted.

Out of scope: any implementation; the Planning Record (WP-C); the orchestration service and its lock order (WP-D); HTTP status mapping and the Candidate Listing (WP-E); the readiness re-check at Offer issuance (O-12); operator Mission cancellation (O-09); changes to Accounts, Orders, Stores or Pickup behaviour; changes to `LOGISTICS_ARCHITECTURE.md`.

---

## 2. Verified current source behaviour

All statements were read from the files at the base commit (blob SHAs in §2.5).

### 2.1 `StoreOrderReadiness` (`stores/models.py`)

- Append-only, authorization-generation-scoped assertion. Fields: `store` (FK, `PROTECT`), `fulfillment_authorization` (FK to `orders.VendorOrderFulfillmentAuthorization`, `PROTECT`), `revision` (positive integer), `status` (`READY` or `NOT_READY`), `idempotency_key` (≤128), `recorded_by` (FK to the user model), `recorded_at` (`auto_now_add`).
- Constraints: unique `(fulfillment_authorization, revision)`; unique `(store, idempotency_key)`. Index `store_ready_latest_idx` on `(fulfillment_authorization, -revision)`. `Meta.ordering` is `[fulfillment_authorization_id, -revision]`.
- `save()` refuses updates of an existing row, and validates at write time that the authorization exists, that `authorization.vendor_order.store_id == store_id`, and that the authorization is `ACTIVE`. `delete()` raises. `ImmutableStoreEventManager` blocks bulk `update()` and `delete()`.
- Consequences: at most one row per `(authorization, revision)`, so "latest revision" is unambiguous; every row's Store equals its authorization's VendorOrder Store at write time; history exists for a generation that has since been revoked (a `READY` row remains after revocation).

### 2.2 `record_store_order_readiness` (`stores/services.py`)

- Lock order inside the writer: `Order → VendorOrder → Store → exact Authorization`, all `select_for_update`, then Store membership check. Idempotency replay uses `select_for_update` on the `(store, idempotency_key)` row.
- Preconditions to append a row: authorization `ACTIVE`; authorization's VendorOrder is the locked VendorOrder; the VendorOrder belongs to the Store; Order paid; Store active; VendorOrder status `processing`.
- The new revision is `Max(revision) + 1` for the authorization, computed by application code **after** the authorization row lock. The database enforces only uniqueness of `(authorization, revision)`; it does **not** enforce that revisions are sequential or gap-free, and this document does not rely on that (U-3 decided).
- A later `NOT_READY` is a new row with a higher revision; nothing is overwritten.

### 2.3 Existing consumers of "latest readiness"

- `record_store_package_handover` (`stores/services.py`) locks the same chain and then reads `StoreOrderReadiness.objects.select_for_update().filter(store=locked_store, fulfillment_authorization=authorization).order_by("-revision").first()`; the latest row must exist and be `READY`. This is the existing definition of "latest is authoritative". It additionally requires: authorization `ACTIVE`, Order paid, Store active, VendorOrder `processing`, matching Store/VendorOrder relations, and the pinned courier-responsibility/nomination checks.
- Logistics has **no** readiness consumer today (verified in LOG-928 §2.1); Pickup reads `StorePackageHandover` directly.

### 2.4 Identity facts

- `orders.VendorOrderFulfillmentAuthorization`: `reference` (UUID, unique, non-editable), `vendor_order` (FK), `generation` (positive integer), `status` (`ACTIVE`/`REVOKED`); unique `(vendor_order, generation)`; partial unique constraint allowing one `ACTIVE` authorization per VendorOrder. One authorization row is exactly one generation, so the UUID identifies one generation.
- `logistics.shipments.Shipment` carries `source_authorization_uuid_ref` (unique), `source_authorization_ref` (legacy PK string), `source_vendor_order_ref`, `source_store_ref` (string of the Store PK), `source_generation`. Orders' own port derives `source_store_ref`/`source_vendor_order_ref` as decimal strings of primary keys.
- `Store` is identified by integer PK plus a unique slug; there is no Store UUID.
- `orders/fulfillment_read_port.py` (existing Orders read port) **locks** the Authorization row (`select_for_update`) and **requires** an active transaction. The readiness port proposed here deliberately differs on both points (§9).
- Settings declare no explicit isolation level; the effective deployed isolation level is not established (LOG-908).

### 2.5 Files inspected (base `63ea99c2…`, blob SHAs)

| File | Blob SHA |
|---|---|
| `stores/models.py` | `2d35ddf17ba00c2e152541f61de81f3899915ba0` |
| `stores/services.py` | `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328` |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` |
| `orders/fulfillment_read_port.py` | `a3b3208c503ac1deca6dd6bc6f0566e51fc16be2` |
| `logistics/missions/services.py` | `fe570b0401fee34f484e09607a5f5d9273a13e23` |
| `logistics/shipments/models.py` | `150ddd5d23f35673b5ae9da24c68cb8224458fd2` |

Documents read: `LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md` (§4.5, §8.4), `LOGISTICS_ARCHITECTURE.md` (LOG-846 phases and writer orders), `LOG-908` isolation note. `logistics/missions/services.py` still has no readiness logic and an unordered Shipment lock query (unchanged since LOG-928).

---

## 3. Ownership and dependency boundaries

| Concern | Owner | In this contract |
|---|---|---|
| Readiness records and their meaning | Stores | The port implementation and DTO live in Stores. |
| Latest-revision interpretation | Stores | Computed inside the port; callers never pick a revision. |
| Authorization → VendorOrder → Store consistency | Stores (read-only verification) | Done inside the port against the persisted relations. |
| Authorization identity, generation, lifecycle status | Orders | Read-only; the port copies nothing mutable and calls nothing in Orders. |
| Shipment → authorization identity mapping | Logistics | Logistics supplies its Shipment's source identity as the expected identity. |
| Admission decision, rejection of a non-READY Shipment | Logistics | The port never decides admission. |

Dependency direction: **Logistics → Stores** (a read call). Stores must not import Logistics, call back into Logistics, or know about Shipments or Missions. Stores reads Orders tables only to the extent its own writers already do (authorization and VendorOrder relations); no Orders behaviour changes. Accounts is untouched.

---

## 4. Proposed public contract

The module location `stores/readiness_read_port.py` is approved (U-5); type and exception names below are proposed details. Types are described, not implemented.

### 4.1 Typed input

```
ReadinessQuery  (frozen, slotted)
    authorization_uuid_ref : uuid.UUID     # the identity (O-05); never the legacy PK
    expected_vendor_order_ref : str        # Shipment.source_vendor_order_ref
    expected_store_ref        : str        # Shipment.source_store_ref
    expected_generation       : int        # Shipment.source_generation  (>= 1)

get_latest_store_readiness(queries: Sequence[ReadinessQuery]) -> tuple[StoreReadinessResult, ...]
```

- **Batch-capable, bounded** (resolves question A): 1..`MAX_BATCH` queries per call (`MAX_BATCH` = 100, approved; U-4). Results are returned **in input order**, exactly one per query, so per-authorization outcomes are exact and independent.
- Input is rejected as a caller error (`ReadinessPortInputError`, §8) if: the sequence is empty or over the bound; an entry is not a `ReadinessQuery`; a UUID is not a `uuid.UUID`; the same authorization UUID appears twice; a ref is not a canonical positive-decimal string (`^[1-9][0-9]*$`, ASCII); the generation is not an `int` ≥ 1 (booleans rejected). Nothing is coerced or auto-corrected.
- The `expected_*` values are the **caller's claim** about the Shipment's source identity. They make exact-generation validation (§6) a Stores-side check instead of a convention each consumer must remember. They are never trusted as facts and are never returned in a way that reveals other Stores' data.
- The legacy integer authorization PK is **not** part of the contract.

### 4.2 Typed output

```
ReadinessOutcome (str enum, normal results)
    READY | NOT_READY | NOT_RECORDED
    UNKNOWN_AUTHORIZATION | IDENTITY_MISMATCH | AUTHORIZATION_NOT_ACTIVE

StoreReadinessResult  (frozen, slotted; no model instance, no QuerySet)
    authorization_uuid_ref : uuid.UUID          # echo of the query identity
    outcome                : ReadinessOutcome
    store_ref              : str | None         # persisted, identity-verified Store; set for READY / NOT_READY / NOT_RECORDED only after §5 step 2 passed
    revision               : int | None         # set for READY / NOT_READY
    recorded_at            : datetime | None    # set for READY / NOT_READY (audit only)
    mismatch               : tuple[str, ...]    # only for IDENTITY_MISMATCH: field names, no values
```

- `READY` / `NOT_READY` carry the latest revision. `NOT_RECORDED` means the identity is valid and the authorization is active but Stores has recorded nothing; for it `revision` and `recorded_at` are always `None` (clarification A). `store_ref` is the **persisted** Store reference and is returned only after the identity checks of §5 step 2 have passed; an unverified or caller-supplied Store identity is never returned in a normal result, and `UNKNOWN_AUTHORIZATION`, `IDENTITY_MISMATCH` and `AUTHORIZATION_NOT_ACTIVE` carry `store_ref=None`.
- The evidence identity for a downstream audit record is the pair `(authorization_uuid_ref, revision)`: unique by constraint, stable, and free of internal primary keys.
- `recorded_at` is **not** needed to decide admission and has no expiry meaning (readiness has no TTL in Stores). It is exposed solely so a later audit record can state what moment of Stores' history was observed (answers question B; preserved as audit/evidence metadata, U-6).
- `AUTHORIZATION_NOT_ACTIVE` is returned whenever the persisted authorization is `REVOKED`, regardless of readiness history, so a stale `READY` under a revoked generation is never reported as ready (U-1 decided: Orders owns the Authorization lifecycle; Stores only inspects its active state).
- `mismatch` lists which of `vendor_order`, `store`, `generation` disagreed; it never includes the persisted values.

### 4.3 Examples (illustrative, not tests)

| Situation | Result |
|---|---|
| Latest revision 3 is `READY`, identity matches, authorization `ACTIVE` | `outcome=READY, store_ref="12", revision=3, recorded_at=…` |
| Revisions 1 `READY`, 2 `NOT_READY` | `outcome=NOT_READY, revision=2` (the earlier `READY` is never returned) |
| Valid active authorization, no rows | `outcome=NOT_RECORDED, store_ref="12" (verified), revision=None, recorded_at=None` |
| UUID not found | `outcome=UNKNOWN_AUTHORIZATION, store_ref=None` |
| Persisted Store differs from `expected_store_ref` | `outcome=IDENTITY_MISMATCH, mismatch=("store",)`, no readiness data |
| Authorization is `REVOKED` | `outcome=AUTHORIZATION_NOT_ACTIVE`, no readiness data |
| Latest row's Store differs from the authorization's Store | **exception** `ReadinessSourceInconsistent` (§8) |

---

## 5. Evaluation order and per-item semantics

For each query, in this order, stopping at the first applicable step:

1. Authorization row not found by `reference` → `UNKNOWN_AUTHORIZATION`.
2. Compare persisted `vendor_order_id`, `vendor_order.store_id` and `generation` with the expectations; any difference → `IDENTITY_MISMATCH` with the field names (no readiness lookup is exposed).
3. Persisted authorization status `REVOKED` → `AUTHORIZATION_NOT_ACTIVE`. Any status other than `ACTIVE` or `REVOKED` → exception `ReadinessSourceInconsistent`, code `AUTHORIZATION_STATUS_UNSUPPORTED` (§8.1).
4. Select the **single highest-`revision` row** for that authorization. None → `NOT_RECORDED`.
5. Integrity checks on the selected row (§6); any failure → exception.
6. Map the row's `status` to `READY` or `NOT_READY`.

Batch evaluation is per item for outcomes 1–4 and 6; an integrity exception (step 5, or an unsupported authorization status) aborts the **whole** call, because corrupt Stores data must not be partially trusted (fail closed, §8).

---

## 6. Exact-generation and Store-consistency rules

The UUID alone selects one authorization row, hence one generation. The contract adds these checks so no consumer can silently match a readiness row to the wrong generation or Store:

| Check | Source of truth | On failure |
|---|---|---|
| UUID exists | Orders authorization `reference` | `UNKNOWN_AUTHORIZATION` (normal) |
| Authorization's VendorOrder equals `expected_vendor_order_ref` | authorization → vendor order relation | `IDENTITY_MISMATCH` (`vendor_order`) |
| VendorOrder's Store equals `expected_store_ref` | vendor order → store | `IDENTITY_MISMATCH` (`store`) |
| Authorization generation equals `expected_generation` | authorization row | `IDENTITY_MISMATCH` (`generation`) |
| Selected readiness row's `store_id` equals the authorization's Store | readiness row vs persisted relations | exception `ReadinessSourceInconsistent`, code `READINESS_ROW_STORE_MISMATCH` (§8.1) |
| Selected row's `status` is `READY` or `NOT_READY` | readiness row | exception `ReadinessSourceInconsistent`, code `READINESS_ROW_STATUS_UNSUPPORTED` (§8.1) |
| Selected row's `revision` ≥ 1 | readiness row | exception `ReadinessSourceInconsistent`, code `READINESS_ROW_REVISION_INVALID` (§8.1) |
| No duplicate latest revision | guaranteed by the unique `(authorization, revision)` constraint; checked defensively | exception `ReadinessSourceInconsistent`, code `READINESS_DUPLICATE_LATEST_REVISION` (§8.1), if more than one row has the maximum revision |
| ~~Revision history is contiguous~~ — **superseded (U-3 decided):** not checked per request; the unique `(authorization, revision)` constraint and the latest-revision lookup are sufficient for this contract. A deeper gap audit is a separate bounded task. | — | — |

Rules that follow: a mismatch between the caller's claim and Stores' persisted truth is a **normal typed outcome** (the caller learns its Shipment's identity disagrees and treats it as an ambiguous-data case under O-10); an inconsistency **inside** Stores' own data is an **exceptional failure**. Neither is auto-corrected. The port performs no write and does not repair rows. The **recording** of a rejected or ambiguous attempt for operational review remains a WP-C design concern (O-10) and is not part of this contract.

---

## 7. Latest-revision semantics

- The authoritative assertion is the row with the **maximum `revision`** for the exact authorization. Selection is deterministic: the unique `(authorization, revision)` constraint makes the maximum unique, and the existing index `(authorization, -revision)` serves the lookup.
- A later `NOT_READY` supersedes an earlier `READY`; an earlier `READY` is never returned because it exists.
- Callers cannot request a specific revision, "any READY", or history. History access is out of scope.
- The port does not infer anything from `recorded_at` and applies no expiry. A `READY` stays `READY` until Stores appends a newer revision (or the authorization is revoked, §5 step 3).
- If no row exists the result is `NOT_RECORDED`, a normal typed result distinct from `NOT_READY` (a recorded Store statement) and distinct from any failure.
- This matches the handover path's definition (`order_by("-revision").first()`, §2.3).

---

## 8. Missing-readiness and failure behaviour

| Situation | Representation | Consumer rule |
|---|---|---|
| No readiness history | normal result `NOT_RECORDED` | Not admitted. |
| Valid latest `NOT_READY` | normal result `NOT_READY` | Not admitted. |
| Unknown authorization UUID | normal result `UNKNOWN_AUTHORIZATION` | Not admitted; ambiguous-data case (O-10). |
| Caller's identity claim disagrees with Stores | normal result `IDENTITY_MISMATCH` | Not admitted; ambiguous-data case (O-10). |
| Authorization revoked | normal result `AUTHORIZATION_NOT_ACTIVE` | Not admitted. |
| Invalid input (bad types, duplicates, over bound) | exception `ReadinessPortInputError` | Caller bug; fail closed. |
| Stores' own data inconsistent or ambiguous | exception `ReadinessSourceInconsistent` (carries one `(authorization UUID, stable reason code)` pair per affected authorization, no row values; §8.1) | Fail closed; ambiguous-data case (O-10). |
| Port or database unavailable, statement error, timeout | exception `ReadinessSourceUnavailable` (wraps the database error) | Fail closed; retryable. |

Rules:

- **Only `READY` admits.** Every other result or exception means "not admitted". An unavailable source is never mapped to a typed outcome, and in particular never to `READY`.
- **Infrastructure failures are never business results (clarification B).** `ReadinessSourceUnavailable` is an infrastructure-level failure: a database or source availability failure is never converted into `NOT_READY` (nor `NOT_RECORDED` or any other typed outcome), and consumers must distinguish ordinary readiness outcomes from source failures by type, not by inspecting messages. The port never catches a database error and turns it into a typed result. Because a PostgreSQL error aborts the surrounding transaction, `ReadinessSourceUnavailable` means the caller must roll back and retry from the start; the port does not use a savepoint to hide this.
- The port has no retry, cache or fallback.
- Exception classes are Stores-owned types distinct from Django `ValidationError`, so callers can tell "your input is wrong" from "the source is broken" from "the source is down". **HTTP status mapping is not defined here**; it belongs to WP-E.
- The port never raises for ordinary business outcomes.

### 8.1 Reason-code contract for `ReadinessSourceInconsistent` (Q-13 — **RESOLVED — owner approved, 2026-12-15**)

The port defines **five** stable, machine-readable reason codes. They are strings (ASCII upper snake case, ≤ 64 characters) and part of the contract:

| Code | Raised when | Source check |
|---|---|---|
| `AUTHORIZATION_STATUS_UNSUPPORTED` | the persisted Authorization status is neither `ACTIVE` nor `REVOKED` | §5 step 3 |
| `READINESS_ROW_STORE_MISMATCH` | the selected readiness row's Store differs from the Authorization's Store | §6 |
| `READINESS_ROW_STATUS_UNSUPPORTED` | the selected readiness row's status is neither `READY` nor `NOT_READY` | §6 |
| `READINESS_ROW_REVISION_INVALID` | the selected readiness row's revision is below 1 | §6 |
| `READINESS_DUPLICATE_LATEST_REVISION` | more than one readiness row has the maximum revision (defensive; the unique `(authorization, revision)` constraint should prevent it) | §6 |

Rules:
1. **Codes are the contract; text is not.** Exception messages and raw database messages are never a substitute for, and are never parsed instead of, the code.
2. The exception identifies each affected Authorization by its **UUID** and the **reason code**, and nothing else: no persisted Store value, no readiness row content, no foreign identity.
3. **Deterministic multi-item representation.** The port evaluates every query of the batch before raising. The exception exposes an immutable, ordered collection of `(authorization_uuid_ref, reason_code)` pairs — **one pair per affected Authorization, ordered by the item's position in the input batch** — so identical inputs and data always give an identical collection. If several checks would fail for one Authorization, the **first failing check in this fixed order** is reported: `AUTHORIZATION_STATUS_UNSUPPORTED`, `READINESS_ROW_STORE_MISMATCH`, `READINESS_ROW_STATUS_UNSUPPORTED`, `READINESS_ROW_REVISION_INVALID`, `READINESS_DUPLICATE_LATEST_REVISION` (the order is a proposed detail of the approved code set). The exception still aborts the **whole** call (§5): no normal result of the batch is returned alongside it.
4. **Consumer mapping.** `MissionPlanningRecord.rejection_reason_code` records only the **general** cause `READINESS_SOURCE_INCONSISTENT`; `MissionPlanningEvidence.diagnostic_code` records the **exact** port reason code of the affected Shipment (see LOG-931 §6).
5. **`ReadinessSourceUnavailable` is unchanged:** an infrastructure exception (§8, clarification B). It never produces a business outcome and never an audited source-inconsistency rejection.
6. **Change control.** Adding, renaming or removing a code requires architecture review and **synchronized** updates to this contract, `LOG-931_WP_C_PHYSICAL_DESIGN.md` and the database catalog proposal (the evidence `diagnostic_code` CHECK).

*Supersedes:* earlier wording that the reason-code value set was undefined (§8 table, §13, §14.5 as originally written). *Status:* approved contract content; exact class and attribute names remain proposed until the implementation package is authorized.

---

## 9. Transaction and non-locking guarantees

The port MUST NOT: call `select_for_update` (or any row/advisory lock); acquire Store, Authorization or Readiness locks; write anything (no inserts, updates, `get_or_create`, deletes, bulk operations); call back into Logistics; open its own `transaction.atomic()` or savepoint; change isolation level or connection settings; perform network or external-provider calls; or cache results.

Properties:

- **Context-neutral.** It works inside the caller's transaction (the future Mission-creation transaction, after the Shipment locks) and also in autocommit (the Candidate Listing). Unlike the Orders read port it **does not require** an active transaction, because it holds no locks that need one.
- **Statement discipline.** The recommended implementation reads the authorization identity, its Store relation and the latest readiness revision for all queries in **one SQL statement** (or the smallest number practical, with constant count independent of batch size). This keeps each result internally consistent regardless of isolation level.
- **Read consistency boundary.** The result is the latest **committed** readiness assertion visible to the database statement (READ COMMITTED) or transaction snapshot (REPEATABLE READ and above) at the time of the read. Under REPEATABLE READ the snapshot is taken at the caller's first statement and could predate a Shipment-lock wait. The effective isolation level is not established (LOG-908); this contract makes no claim that depends on it.
- **No prevention guarantee.** The result does **not** prevent a concurrent or later readiness change, nor a later revocation. It is a point-in-time admission input. The authoritative physical gate remains the Store handover validation at Pickup (§2.3), and the readiness re-check at Offer issuance is the separately recorded O-12 requirement.
- **Cost.** Bounded batch, index-supported latest lookup, constant statement count.

### 9.1 Isolation: WP-C transaction versus the independent Read Port (U-8 **RESOLVED** — D-12, owner-approved 2026-12-16)
- **Decision D-12 (recorded in `LOG-931_WP_C_PHYSICAL_DESIGN.md` §10.1):** the WP-C orchestration transaction uses PostgreSQL `READ COMMITTED`, limited to that transaction, set before its first query; WP-C owns the transaction start and fails closed if it is nested or the level cannot be set first. No global Django `DATABASES` or other-module change.
- **Read Port contract boundary (unchanged by D-12, U-9 preserved):** the port is read-only and non-locking, creates no transaction or savepoint, needs no outer transaction, and **guarantees no particular isolation level for standalone use**. When called from WP-C it simply **follows the calling transaction's isolation** (here `READ COMMITTED`). The port does not set an isolation level and must not try to.
- **No stronger guarantee:** the result is the latest committed readiness assertion visible to the statement at read time; it does not keep readiness stable until the end of the caller's transaction and does not prevent later change. The Offer-time re-check (O-12, separate package) and Pickup/Handover validation remain independently required.
- *Supersedes* the wording above (§9 "Read consistency boundary", §2.4) that treated the isolation level as undecided; those statements remain accurate as to what a single statement or snapshot delivers.

---

## 10. Lock-order compatibility with LOG-846

Source-derived analysis; **not** PostgreSQL-catalog-verified, **not** runtime-reproduced, and no deadlock is claimed or excluded beyond the reasoning below.

- Existing Stores writers (`record_store_order_readiness`, `record_store_package_handover`) lock `Order → VendorOrder → Store → Authorization`, then touch readiness rows (`FOR UPDATE` only inside handover; the readiness insert takes FK key-share locks on Store and Authorization rows that the writer already holds).
- The proposed port acquires **no row locks and waits for none**. Under PostgreSQL MVCC a plain `SELECT` is not blocked by another transaction's `FOR UPDATE` or uncommitted insert on the same rows, and it does not block writers. It takes only a weak table-level lock (ACCESS SHARE) that conflicts only with ACCESS EXCLUSIVE (DDL); this is general documented PostgreSQL behaviour, not something this repository's tests establish.
- Therefore the port adds **no node or edge to the wait-for graph**: no Logistics→Stores lock edge, and no reverse Stores→Logistics edge. This holds when it is called from the future Mission-creation transaction at `A0-U → A0-M → B (ascending PK) → C1`, after phase B.
- The design **forbids** turning the read into a locking read. A `FOR UPDATE` on the Authorization after the Shipment locks would reverse the consumer's order (`Authorization → Shipment`, phase A0-I before B) and create a potential cycle; a locking readiness read would also sit in phase E2, after C1/D, outside the Mission-creation order. Any future locking variant requires a new lock-graph review.
- The Orders read port's locking behaviour (A0-I) is a different contract and is unaffected.
- The LOG-846 crosswalk change for `MISSION_PLAN_CREATE` (`A0-U → A0-M → B → C1`) is a WP-D matter; `LOGISTICS_ARCHITECTURE.md` is not changed here.
- Evidence class: source inference plus documented PostgreSQL semantics. Physical Design Freeze remains NO.

---

## 11. Privacy and data minimization

- The result exposes only: the authorization UUID the caller already holds, the outcome, the Store reference the caller already claimed (echoed when validated), the readiness revision, the recording time, and mismatch **field names**.
- It does **not** expose: `recorded_by` or any actor identity, `idempotency_key`, Store membership, Store name/slug/contact data, Order, customer or recipient data, addresses, payment state, VendorOrder status or line items, the authorization snapshot or its hash, courier nomination or responsibility, or any other Store's identity (a mismatch never returns the other value).
- No Django model instance or QuerySet crosses the boundary; the DTO is immutable.
- Logging by the port, if any, records authorization UUIDs, outcome class and batch size only.
- The port has no destination or pre-acceptance data and therefore does not affect the privacy-limited destination-visibility rule.

---

## 12. Idempotency considerations

The port is a pure read: no state change, no key, no replay protection, no new idempotency mechanism. Repeated calls with the same input return the same result only while the committed state is unchanged. Because the result is not stable over time, callers must not cache it beyond their own transaction and must not treat it as a durable fact; the durable record of an admission decision is the Planning Record designed in WP-C (O-02), whose idempotency follows the existing Mission key (O-08 is a WP-C/WP-D matter).

---

## 13. Acceptance criteria for a future implementation (not executed)

A future, separately authorized implementation work package should be accepted only if all of the following hold. These are criteria, not tests that have been run.

1. **Contract shape:** public function, frozen slotted DTOs and the exception types exactly as in §4 and §8 (or as amended by the architect in §14); no Django model, QuerySet or manager leaves the module; the module imports nothing from `logistics`.
2. **Outcome matrix:** targeted tests cover `READY`, `NOT_READY` after an earlier `READY`, `NOT_RECORDED`, `UNKNOWN_AUTHORIZATION`, each `IDENTITY_MISMATCH` field, `AUTHORIZATION_NOT_ACTIVE` (including a `READY` history under a revoked generation), and input-order preservation in a mixed batch.
3. **Integrity cases:** each of the five §8.1 conditions raises `ReadinessSourceInconsistent` with exactly its stable code and the affected Authorization UUID, aborts the whole batch, and changes no data; a batch with several affected authorizations yields the deterministic, input-ordered `(UUID, code)` collection of §8.1; the exception exposes no Store value or row content.
4. **Input validation:** empty, oversized, duplicate, wrong-type, non-canonical ref, non-positive or boolean generation inputs raise `ReadinessPortInputError`.
5. **Non-locking and read-only:** captured SQL (via a statement wrapper that records without changing behaviour) contains no `FOR UPDATE`/`FOR SHARE`, no write statement, and a constant statement count independent of batch size; the port opens no atomic block or savepoint.
6. **Failure semantics:** a simulated database error surfaces as `ReadinessSourceUnavailable` and is never converted to a typed outcome; a consumer harness proves that only `READY` admits.
7. **Context neutrality:** works in autocommit and inside a caller's `atomic` block. The port neither sets nor asserts an isolation level (§9.1); standalone use carries no isolation guarantee.
8. **Privacy:** an assertion enumerates the DTO fields and fails if any additional field appears; no actor, idempotency key or foreign identity is present.
9. **Concurrency (separately authorized, PostgreSQL):** a reader is not blocked by a writer holding the authorization chain and an uncommitted readiness insert; the reader sees only the committed latest revision; results classified as SQL-confirmed or runtime-reproduced only where actually observed.
10. **Boundary tests:** Stores writers, Orders models and Pickup are unchanged; no new migration.

---

## 14. Explicit exclusions and unresolved questions

### 14.1 Exclusions

No implementation of the port; no model or migration change; no change to Accounts, Orders, Stores, Pickup or Logistics behaviour; no Planning Record (WP-C); no orchestration service or lock-order implementation (WP-D); no HTTP contract, status mapping or Candidate Listing (WP-E); no O-09 or O-12 design; no cache; no history API; no change to `LOGISTICS_ARCHITECTURE.md`.

### 14.2 How the original questions A–G were answered (as reviewed)

| Question | Proposal |
|---|---|
| A. Input identity | Stable authorization UUID, in a bounded, batch-capable query that also carries the caller's expected Shipment source identity. |
| B. Output contract | Frozen DTO with six typed outcomes; `recorded_at` exposed for audit only. |
| C. Exact-generation validation | UUID selects one generation; VendorOrder, Store and generation are verified; inconsistency inside Stores' data is exceptional. |
| D. Latest-revision semantics | Highest revision wins; `NOT_RECORDED` is distinct. |
| E. Transaction and locking | Read-only, non-locking, no atomic/savepoint, no required transaction. |
| F. Failure semantics | Typed results for business outcomes; three exception classes for input, inconsistency and unavailability; only `READY` admits. |
| G. Ownership | As §3. |

### 14.3 Questions as originally posed (historical; resolved in §14.4; U-8 later resolved by D-12, LOG-933)

| ID | Question |
|---|---|
| U-1 | Confirm that `AUTHORIZATION_NOT_ACTIVE` (an Orders lifecycle fact) is reported by the Stores port, consistent with Stores' own writers requiring an `ACTIVE` authorization. |
| U-2 | Should "ready" also reflect currentness beyond the latest assertion (Store still active, VendorOrder still `processing`, Order still paid, pinned courier responsibility)? The proposal says no: the port reports only the assertion plus authorization state, and the handover path re-validates those. |
| U-3 | Include non-contiguous-history detection as a mandatory integrity check, or leave it as optional hardening? |
| U-4 | Maximum batch size of the port (proposal 100) and its relation to the Mission cap of 20. |
| U-5 | Module path, names and exception placement (proposal: `stores/readiness_read_port.py`, mirroring the Orders port naming). |
| U-6 | Confirm exposing `recorded_at` (audit use only). |
| U-7 | Confirm the canonical string forms of the expected refs (decimal PK strings, as carried by Shipments today) rather than typed integers. |
| U-8 | The effective deployed isolation level remains unqualified (LOG-908); no contract claim depends on it, but the §9 wording should be revisited when it is established. *(Historical question; resolved by D-12 / LOG-933, 2026-12-16 — see §9.1.)* |
| U-9 | Confirm that the port may be called outside a transaction (needed by the Candidate Listing). |

---

### 14.4 Architecture review decisions (2026-12-15)

Classes: **Approved decision** = settled by the architect; **Open** = deliberately undecided; the contract's implementation details (names, field layout, exception hierarchy shape) stay **proposed** until the implementation package is authorized.

| ID | Decision | Class |
|---|---|---|
| U-1 | `AUTHORIZATION_NOT_ACTIVE` is preserved. Orders owns the Authorization lifecycle. Stores may inspect the active state when interpreting readiness but does not assume ownership of that lifecycle. | Approved decision |
| U-2 | `READY` means **only** that the latest committed Stores readiness assertion is `READY` **and** the relevant Authorization is active. It does not imply Store active status, payment completion, current VendorOrder validity or courier responsibility; the Read Port's `READY` is not widened to absorb those checks. Pickup/Handover remains an independent final operational gate. The checks that are not part of `READY` are carried as WP-D requirements (§14.5). | Approved decision |
| U-3 | Per-request revision-gap detection is **not** required. The unique `(authorization, revision)` constraint and the latest-revision lookup are sufficient for this contract. A deeper gap audit is a separate, bounded task. Sequential revision generation is application behaviour (`Max + 1` under the authorization lock), **not** a database-enforced guarantee, and no document may describe it as one. | Approved decision |
| U-4 | Maximum batch size: **100**. | Approved decision |
| U-5 | Module location: `stores/readiness_read_port.py`. | Approved decision |
| U-6 | `recorded_at` is preserved as audit/evidence metadata only; it has no expiry or decision meaning. | Approved decision |
| U-7 | Scalar references must be **canonical positive decimal strings** (ASCII, no sign, no leading zero, no whitespace, value ≥ 1). Non-canonical, malformed or non-positive values are rejected as input errors, never coerced. (The generation remains a positive integer, booleans rejected.) | Approved decision |
| U-8 | The exact isolation-level decision is **left open**. The contract does not claim stronger consistency than the implementation or the database guarantees; §9 states only what a single statement or snapshot delivers, and the effective deployed isolation level remains unqualified (LOG-908). *(Superseded 2026-12-16: resolved by D-12 — WP-C transaction `READ COMMITTED`; see §9.1.)* | **RESOLVED (LOG-933, D-12)** |
| U-9 | The Read Port is read-only and non-locking, creates no transaction or savepoint, and does not require an outer transaction. | Approved decision |
| Q-13 | Reason-code contract of `ReadinessSourceInconsistent`: five stable codes `AUTHORIZATION_STATUS_UNSUPPORTED`, `READINESS_ROW_STORE_MISMATCH`, `READINESS_ROW_STATUS_UNSUPPORTED`, `READINESS_ROW_REVISION_INVALID`, `READINESS_DUPLICATE_LATEST_REVISION`; rules in §8.1. **RESOLVED — owner approved (2026-12-15, LOG-932).** | Approved decision |

Additional clarifications:

- **A — `NOT_RECORDED`:** `revision` is `None`; `recorded_at` is `None`; `store_ref` is returned only after the relevant identity has been validated; an unverified Store identity is never exposed in a normal result (see §4.2).
- **B — Infrastructure failure:** `ReadinessSourceUnavailable` is defined and preserved as an infrastructure-level failure and is never downgraded to `NOT_READY` or any business outcome (see §8).

### 14.5 Requirements deferred to later packages (recorded, not designed or implemented here)

- **WP-D requirement:** before Mission creation, **Store active status** (Stores domain) and the **current VendorOrder operational status** (Orders domain) must each be validated independently through their respective owning domains. This is a requirement on the orchestration design, not part of the Read Port, and the mechanism (including whether it needs a new cross-domain contract that would itself need approval) is a WP-D design question. The Read Port's `READY` must not be expanded to cover it.
- **WP-D/WP-E:** the Logistics-side use of the Read Port results (admit only `READY`; treat every other outcome and every exception as not admitted; route `UNKNOWN_AUTHORIZATION`, `IDENTITY_MISMATCH` and inconsistency to the O-10 recording mechanism designed in WP-C); the HTTP status mapping.
- **Separate packages:** the readiness re-check at Offer issuance (O-12); operator Mission cancellation (O-09); an optional revision-gap audit (U-3).

## 15. Recommendation and decision summary

**Recommendation (as reviewed):** adopt the contract in §4–§9 as the WP-B design: a Stores-owned, read-only, non-locking, batch-capable function keyed by the stable authorization UUID, returning frozen typed results in input order, with latest-revision-wins semantics, exact-identity verification, typed business outcomes, three fail-closed exception classes, and no new lock edge. U-8 remains open *(historical status at the time of the WP-B recommendation; **superseded by D-12 / LOG-933 (2026-12-16): U-8 is RESOLVED**, see §9.1)*; no implementation work package is authorized by this document.

| Item | Status |
|---|---|
| O-01 Stores-owned Read Port | Decided (WP-A); contract **proposed** here. |
| O-05 stable UUID identity | Decided (WP-A); applied here. |
| Contract design (§4–§9) | Architecture decisions recorded in §14.4; naming and layout details remain proposed; **not implemented**. |
| U-1..U-7, U-9 and clarifications A and B | Approved decisions (§14.4). |
| U-8 isolation-level decision | **RESOLVED** — D-12 (LOG-933, 2026-12-16): WP-C transaction `READ COMMITTED`; Read Port gives no standalone isolation guarantee (§9.1). Port still **not implemented**. |
| Q-13 `ReadinessSourceInconsistent` reason codes (§8.1) | **RESOLVED — owner approved** (2026-12-15). Read Port still **not implemented**. |
| Requirements for WP-D (Store active status, VendorOrder operational status) | Recorded (§14.5); not designed. |
| WP-C physical design | **Completed** in LOG-931 / LOG-933; design decisions recorded. Physical Design Freeze remains **NO**. |
| WP-C implementation | **Not started and not authorized**; requires separate explicit owner authorization. |
| WP-D and WP-E | **Not started**; each requires its own design review and authorization. |
| O-09, O-12 | Not designed here; independent packages. |
| Physical Design Freeze / Implementation Authorization | NO / NO-GO outside approved slices. |

Nothing in this document is implemented. No code, migration, SQL, Django command, test, CI or workflow was run.
