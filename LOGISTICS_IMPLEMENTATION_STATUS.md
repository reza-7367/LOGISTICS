## LOG-941-D1 — Store eligibility observation persistence (2026-12-19)

Owner-approved Logistics decision: persist the explicit positive Store eligibility observation once on `MissionPlanningRecord`, not in per-Shipment `MissionPlanningEvidence`. Store the evaluation state (`NOT_EVALUATED` / `EVALUATED_POSITIVE`), canonical subject Store ref, opaque positive result code, stable basis code, contract version and Logistics observation timestamp. A CREATED record requires a positive observation; a REJECTED_AMBIGUOUS record preserves it only if actually observed before the later ambiguity. D-8 is unchanged: `store_ref` remains NULL on rejected records; the separate subject-ref field is provenance for the positive source observation. Ordinary non-positive results remain non-audited conflicts; source failures roll back without audit. Exact Store source contract remains an external prerequisite; no Stores work or implementation authorization is implied.

Canonical decision: [LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md](LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md). Consolidated design: LOG-931 and LOG-938 §19. Documentation only; no code, migration, tests, CI or runtime operation.

---

## LOG-938-R4 — owner architecture decisions AR-1, AR-2, AR-3 recorded (2026-12-19)

Canonical record: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md` §16; architecture text updated in `LOGISTICS_ARCHITECTURE.md` (limited insertions + overlay). PR #86 (open, not merged).

- **AR-1:** FK to `AUTH_USER_MODEL` allowed only to record the acting user's identity in Logistics audit/operational records, `on_delete=PROTECT`; no FK to Membership/Profile/Permission or other internal Accounts models; Accounts ownership unchanged.
- **AR-2:** owning-domain internal read ports may be called under Logistics locks only if read-only, no new row lock, no write/side effect, no network/object-storage/external callback, same connection and caller isolation, typed errors, fail-closed on unavailability, no hidden lock-set expansion; result is an evaluation-time observation, not a lasting guarantee; Pickup/Handover controls remain. No work in other domains; PO-1 and PO-2 policies are owner-approved; the exact Store-owned and Orders-owned source contracts remain external prerequisites.
- **AR-3:** phases **MP-R0** (unlocked preliminary replay candidate read after A0-M, before B; not A0-R, no reservation), **C1/C1R** (inside the D-15 savepoint, boundary unchanged), **J-MP** (Planning Record + Evidence finalization; Evidence in ascending Shipment PK order; `position` keeps manifest order; independent subtype, Recovery J unchanged).
- **Unchanged:** D-1..D-18, O-01..O-12, U-1..U-9, AD-1, AD-2a, AD-2b, AD-3, PO-4, PO-6.

**Documentation only; no implementation authorization.** PO-2 policy is resolved; open: G-06, T-01..T-14 (none executed). Design Readiness (assessment): WP-C meets the criteria, WP-D not yet; Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; progress **40%**. No code, model, migration, SQL, setting, test, Django command, CI or workflow ran.

---

## LOG-938-R3 — R-1 resolved with findings; readiness gates separated (2026-12-18)

Canonical record: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md` §15 (R-1, gate definitions) and §9.1 (T-01..T-14 classification). PR #86 (open, not merged).

- **R-1:** architecture review completed (partitioned; stated plainly in §15.1). No approved decision contradicted; three documentary tensions recorded as architect confirmations **AR-1** (actor FK vs architecture ≈1071), **AR-2** (read-only non-locking read port under locks vs ≈2432), **AR-3** (phase labels for the planning replay lookup/finalization). `LOGISTICS_ARCHITECTURE.md` unchanged.
- **Gates separated:** **A** Design Readiness for Bounded Implementation (no runtime evidence required), **B** Physical Design Freeze (requires real evidence), **C** Implementation Authorization (independent, explicit, per package). Non-circular ladder: A → C(BASE/QA-1) → C(WP-C slice, acceptance T-10) → B(WP-C) → C(WP-D slice) → B(WP-D).
- **Code fact corrected:** `Shipment.Meta.ordering = ["created_at","pk"]`, so the legacy lock query is implicitly ordered by `(created_at, pk)`; AD-3 makes it `pk`.
- **Assessment (not an authorization):** WP-C meets the Design-Readiness criteria conditional on AR-1; WP-D does not yet (PO-1, PO-2, AR-2, AR-3).
- **Unchanged:** AD-1, AD-2a, AD-2b, AD-3, PO-4, PO-6, D-1..D-18, O-01..O-12, U-1..U-9.

**Documentation only; no implementation authorization.** Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; progress **40%**. Open: PO-1, PO-2, AR-1..AR-3, G-06 and T-01..T-14 (none executed). No code, model, migration, SQL, setting, test, Django command, CI or workflow ran.

---

## LOG-938-R2 — owner decisions AD-1, AD-2a, AD-2b, AD-3, PO-4, PO-6 recorded (2026-12-18)

Canonical record: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md` §14. Base `main` @ `5f71930b04ebfe5956c6013b39c13675130789a8`; PR #86 (open, not merged).

Decision status only; current-code facts unchanged: the legacy helper's Shipment lock query is still unordered (AD-3 is decided, not implemented), no Planning models/migration 0016, no WP-D service, no HTTP route. Progress stays **40%**.

**Documentation only; no implementation authorization.** Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; implementation progress **40%**. No code, model, migration, SQL, setting, test, Django command, CI or workflow ran. `LOGISTICS_ARCHITECTURE.md` unchanged.

---

## LOG-938 — WP-C / WP-D design completion (2026-12-17)

Base: `main` @ `5f71930b04ebfe5956c6013b39c13675130789a8`. Canonical document: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md`.
Current-code facts re-verified at the base commit: `create_mission_with_manifest` is `@transaction.atomic` with an unordered Shipment lock query, nested `atomic` and a broad `IntegrityError` handler; no actor locks, no Planning models, no Readiness Port, no shared serializer, no migration 0016 (migrations live in `logistics/migrations/`, last `0015`). Additional R1 facts **[code@HEAD]**: callers of `create_mission_with_manifest` outside its module are tests only (`orders/tests.py`); `stores/services.py` takes `User` `select_for_update` at lines 321/375 and `no_key=True` at 508. Nothing was implemented; progress unchanged at 40%.
**Documentation only.** Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**; WP-D/WP-E not started; implementation progress remains **40%**. No code, model, migration, SQL, setting, test, Django command, CI or workflow ran. Note: `LOG-930_WP_C_READINESS_AND_DECISION_RECONCILIATION.md` named in the work order does not exist; `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` was used.

---

## LOG-937 decision update — D-18 approved (2026-12-17)

**Owner-approved D-18:** operator Mission Planning idempotency is actor-scoped in `MissionPlanningRecord.client_idempotency_key`; only CREATED records reserve the key. The legacy globally unique `Mission.idempotency_key` and direct-call behavior remain unchanged; WP-D generates a private internal Mission key. D-15 is clarified as a two-phase replay: candidate lookup after A0-U/A0-M, then lock B in ascending Shipment PK order and verify the exact ordered manifest snapshot/digest before returning a replay. Same actor/key with changed request conflicts; different actors may reuse the same client key; rejected records do not reserve it.

Recorded in `LOGISTICS_DECISION_LOG.md` as D-18. Detailed design and reconciliation are in LOG-937, LOG-930 §5.1/§7/§8 and LOG-934 §2.2. This is an architecture decision only; no implementation or test authorization follows. Physical Design Freeze remains NO; WP-C/WP-D implementation remains unauthorized; progress remains 40%.

---

## LOG-937 — WP-D execution design draft (2026-12-17)

Canonical design: `LOG-937_WP_D_EXECUTION_DESIGN_AND_QUALIFICATION_GATES.md`.

- The overall WP-D execution design remains a draft for review; D-18 itself is owner-approved. The draft is not implementation authorization.
- Converts D-14..D-18 into a candidate WP-D service/transaction boundary, A0-U/A0-M/B phases, actor-scoped idempotency/replay, admission/savepoint shape, evidence finalization, and focused future qualification plan.
- D-18 resolves O-08/D-15 replay-key semantics: the operator client key is actor-scoped in CREATED Planning Records; the legacy global Mission key and direct-call behavior remain unchanged.
- Identifies missing owning-domain read contracts for Store active/lifecycle status and VendorOrder operational status; current Orders authorization port is locking and does not expose VendorOrder status.
- Stores Readiness Read Port and D-13 shared Shipment snapshot serializer remain unimplemented prerequisites.
- Existing Mission helper needs a transaction-neutral C1 primitive or equivalent reconciliation; no code change is proposed as executed.
- Physical Design Freeze remains NO; WP-C/WP-D implementation remains unauthorized; progress remains 40%.
- No code, model, migration, SQL, settings, test, CI, workflow, command, deployment or runtime operation was performed.

---

## LOG-936 — WP-D call graph and transaction-boundary source audit (2026-12-16)

Canonical audit: `LOG-936_WP_D_CALL_GRAPH_AND_TRANSACTION_BOUNDARY_SOURCE_AUDIT.md`.

- Current main source contains the Mission creation helper, but no WP-D orchestration service or Mission-creation route. Logistics URLs expose only Offer creation/listing and Offer acceptance.
- The existing helper is atomic, performs an idempotency-key hint lookup before Shipment locks, exact snapshot verification after Shipment locks, locks Shipments without explicit PK ordering, and contains a further nested atomic block around C1 creation.
- Existing Operations `has_permission` reads Membership without `select_for_update`; it is not the A0-U/A0-M locked revalidation protocol.
- Tracked settings do not enable `ATOMIC_REQUESTS` or transaction middleware, and no D-12 isolation setup exists in the inspected source. External deployment wrappers remain outside this source-only conclusion.
- Logistics migrations end at 0015 on audited main; WP-C Planning Record/Evidence and migration 0016 are absent.
- No tests/CI/runtime validation were run. Physical Design Freeze remains NO; WP-C/WP-D implementation and runtime tests remain separately unauthorized; progress remains 40%.

---

## LOG-934 — WP-C / WP-D transaction-boundary reconciliation (2026-12-16)

**Status: owner-approved architecture target (LOG-935 / D-14..D-17); documentation only, not implemented.** This entry is an explicit reconciliation overlay for the transaction/savepoint boundary. It does not reopen D-1..D-13, O-01..O-12 or U-1..U-9, and it does not authorize implementation or tests.

Canonical proposal: `LOG-934_WP_C_TRANSACTION_BOUNDARY_AND_ROLLBACK_RECONCILIATION.md`.

- WP-C owns the Planning Record/Evidence persistence schema and migration design.
- WP-D owns the Mission Planning orchestration operation and its outermost PostgreSQL `READ COMMITTED` transaction. D-12's isolation rule applies to that WP-D operation using WP-C persistence; it does not make the WP-C model layer the transaction owner.
- Target phase order: `A0-U → A0-M → replay-key lookup → B → exact replay verification / savepoint { admission + C1 creation } → rejection/success finalization → outer commit`; the preliminary key lookup follows authority validation, and exact snapshot/digest verification follows B.
- Acquire and verify the complete Shipment set B in ascending PK order **before** the admission/creation savepoint. A0-U, A0-M and B remain held if that savepoint rolls back.
- On the specifically classified ambiguous-data path, roll back only the savepoint, write the rejected Planning Record and Evidence from captured in-memory observations in the still-open outer transaction, commit, and only then return HTTP 409.
- On infrastructure, unclassified integrity, unexpected or commit failure, roll back the outer transaction; do not claim a durable audit record.
- This is an owner-approved target design, not current implementation. The existing Mission helper's nested `@transaction.atomic`, unordered Shipment re-lock query, and missing A0-U implementation remain source-confirmed gaps for WP-D to reconcile.
- PostgreSQL savepoint/FK behavior does not prove a deadlock-free wait graph. Migration 0016's generated DDL/catalog, FK deferral, unique-index waits and commit-time behavior remain qualification gates.
- **Physical Design Freeze: NO. WP-C implementation: not authorized. WP-D/WP-E: not started. Global Implementation Authorization: NO-GO.** No code, migration, SQL, test, CI, workflow, command or deployment was changed or run.

---

**Implementation-status clarification:** LOG-934/LOG-935 and the source-document corrections are approved architecture decisions recorded as documentation only. No WP-C schema/model/migration or WP-D orchestration is implemented by this work. The existing implementation gaps remain open; the proposed lock/transaction sequence must not be reported as operational behavior. Implementation progress remains **40%**; documentation work does not increase implementation progress.

---

## LOG-933 — WP-C decisions D-12 (U-8 resolved) and D-13 (shared snapshot serialization) recorded (2026-12-16)

Base `main` @ `21639532c9af5cc1eb19498c79735c6480d897f9` (PR #81 merged). Authoritative documents: `LOG-931_WP_C_PHYSICAL_DESIGN.md` (§6.5, §10.1, §13, §11 items 12–13) and `LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md` (§9.1, §14.4). **Documentation only; these are design decisions, not implementation status.**

- **D-12 (owner-approved 2026-12-16) — U-8 RESOLVED:** the WP-C orchestration transaction uses PostgreSQL `READ COMMITTED`, limited to that transaction (global Django `DATABASES` and other modules unchanged); the level is set at transaction start before the first query; WP-C owns the transaction start and **fails closed** if nested in another transaction or if the level cannot be set first; the exact mechanism is for the WP-C implementation design (no code now). It does **not** guarantee stable Store readiness (the Read Port is non-locking); Offer-time (O-12) and Pickup/Handover controls remain required. The Read Port contract stays read-only, non-locking, transaction-free (U-9 preserved) and gives no isolation guarantee for standalone use; called from WP-C it follows the caller's isolation.
- **D-13 (owner-approved 2026-12-16) — shared SI-2 serialization:** one internal shared snapshot canonical-serialization implementation (proposed `logistics/shipments/snapshot_serialization.py`), used by `logistics/shipments/services.py` and by WP-C SI-2; internal, not public API; semantics unchanged (JSON-object validation, `ensure_ascii=False`, `sort_keys=True`, compact separators, `allow_nan=False`, UTF-8); SHA-256 over the same bytes; failure code `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; SI-3 unchanged; no copied serializer in WP-C. **Current code fact:** `_canonical_snapshot` (and `_assert_json_value`) are still private in `logistics/shipments/services.py`; the shared module does not exist.
- **Reconciliation:** D-7 serialization wording and every "U-8 open" statement are historical/superseded; no conflict with D-1..D-11; Stores, Orders and Accounts ownership unchanged; `LOGISTICS_ARCHITECTURE.md` unchanged (no conflict found); implementation percentage **not** increased.
- **Unchanged boundaries:** LOG-931 and the Read Port remain design proposals, **not implemented**. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; **WP-C implementation not authorized**; WP-D/WP-E not started. No code, migration 0016, SQL, settings change, test, CI, workflow, Django command or deployment.

---

## LOG-932 — WP-C owner decisions D-1..D-11 approved; Q-13 resolved (2026-12-15)

> **Historical status reconciliation (2026-12-16; LOG-933):** this LOG-932 entry preserves the state and open questions as recorded on 2026-12-15. Its statement that U-8 remains OPEN was superseded by owner-approved D-12 (`READ COMMITTED` for the WP-C transaction only). Its statement that D-7 left Shipment snapshot serialization for a future decision was superseded by owner-approved D-13 (one shared internal Shipment snapshot serializer for SI-2). See the LOG-933 entry above and `LOG-931_WP_C_PHYSICAL_DESIGN.md` §§6.5 and 10.1. These later decisions remain design-only: WP-C implementation is not authorized, Physical Design Freeze is NO, and Global Implementation Authorization is NO-GO.

Recorded in `LOG-931_WP_C_PHYSICAL_DESIGN.md` §13 and `LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md` §8.1 (base `main` @ `06322b29250ea3d276d4b17efd68e346f573efcd`, PR #80 merged). Documentation only.

- **D-1..D-11 are owner-approved:** D-1 legacy/test Missions without Planning Records accepted, WP-D operator entry must create one; D-2 Option C (three Boolean mismatch fields); D-3 versioned SHA-256 fingerprint + `request_fingerprint_version`; D-4 no PostgreSQL immutability trigger in the first WP-C slice, separate hardening migration (UPDATE/DELETE/TRUNCATE) before pilot/production, no DB-level immutability claimed meanwhile; D-5 retain indefinitely, no purge; D-6 record reason catalog by DB CHECK, evidence diagnostic catalog separate with its own CHECK; D-7 SI-2/SI-3 re-evaluated after Shipment locks with two codes, canonical-serialization exposure is a future decision (no public helper claimed); D-8 `store_ref` NULL on every rejected record in V1; D-9 WP-D must lock the actor `User` row in A0-U before Shipment locks and audit inserts (future requirement, not current code); D-10 O-06 HTTP mapping 400/409/503, no persistence claim before commit; D-11 non-canonical Shipment source reference is source-data inconsistency, persisted as a rejection with `NOT_EVALUATED` evidence and `SHIPMENT_SOURCE_REF_NONCANONICAL`, Readiness Port not called for the batch.
- **Q-13 RESOLVED — owner approved:** `ReadinessSourceInconsistent` carries `(authorization UUID, reason code)` pairs (deterministic, input-ordered) with five stable codes: `AUTHORIZATION_STATUS_UNSUPPORTED`, `READINESS_ROW_STORE_MISMATCH`, `READINESS_ROW_STATUS_UNSUPPORTED`, `READINESS_ROW_REVISION_INVALID`, `READINESS_DUPLICATE_LATEST_REVISION`. The record stores the general `READINESS_SOURCE_INCONSISTENT`; evidence stores the exact Port code. `ReadinessSourceUnavailable` stays an infrastructure exception and is never an audited rejection.
- **Catalogs separated:** record level six codes; evidence level ten codes plus empty string; they are not required to be identical.
- **Superseded wording:** earlier entries (LOG-930/LOG-931) that call these decisions proposals, say Q-13 is open/blocking, store the generic code on evidence, or describe one shared catalog are historical.
- **Still open / unchanged:** U-8 (isolation level) OPEN. LOG-931 and the Read Port remain design proposals, **not implemented**. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**; WP-D/WP-E not started. No implementation or test authorization follows from these decisions. `Mission`, `Shipment`, `create_mission_with_manifest`, Stores, Orders, Accounts and `LOGISTICS_ARCHITECTURE.md` unchanged. No code, migration, SQL, test, Django command, CI or workflow ran.

---

## LOG-931 — architecture review corrections applied (2026-12-15)

Applied to `LOG-931_WP_C_PHYSICAL_DESIGN.md` (PR #80, documentation only): (1) new catalog code `SHIPMENT_SOURCE_REF_NONCANONICAL` added consistently to the record reason catalog, the evidence diagnostic catalog, the DB CHECK constraints, Q-12/D-11 and the implementation acceptance criteria (catalog now has six codes); (2) Option C mismatch flags strengthened: `IDENTITY_MISMATCH` requires at least one TRUE flag, every other state requires all three FALSE (`log_mpe_mismatch_flags`); (3) discrepancy identifiers renamed `CORR-01`..`CORR-05`, so `D-1`..`D-11` are reserved for owner decisions only; (4) Q-12 completed: a non-canonical Shipment source reference is source-data inconsistency, the failing row is `NOT_EVALUATED` with that diagnostic code, the Readiness Port is **not called** for the batch, and the rejection is persisted through the approved O-10 design; (5) Q-13 stays open and is a **blocking precondition**: its reason-code contract must be resolved before WP-C implementation is authorized. The earlier LOG-931 entry below is superseded where it conflicts. Proposal only; nothing implemented; no code, migration, SQL, Django command, test, CI, workflow or deployment ran. Physical Design Freeze NO; Global Implementation Authorization NO-GO; WP-C implementation not authorized.

---

## LOG-931 — WP-C physical design preflight (2026-12-15)

Canonical document: `LOG-931_WP_C_PHYSICAL_DESIGN.md` (base `main` @ `2a432424a91c609337c484215fb2e38bcb047a89`; PR #79 merged). **Proposal only; nothing implemented.** It extends `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` with the physical field/constraint/index/migration (`0016`) design, a JSON-vs-PostgreSQL analysis (recommended mismatch representation: three booleans), lock analysis and proposed answers to Q-1..Q-13.

Findings recorded: no Logistics code locks the actor `User` row (A0-U is target-only; Stores takes `FOR UPDATE` on `User`); LOG-929's `mismatch` has three names, not four, and `AUTHORIZATION_NOT_ACTIVE` carries no `store_ref` (so LOG-930 wording on both is superseded by LOG-931); Shipment refs may be non-canonical while the Read Port requires canonical refs (new Q-12). Where LOG-930 and LOG-931 differ, LOG-931 is the current proposal; LOG-930 remains historical.

Approved decisions O-01..O-12 and LOG-929 U-1..U-9 are not reopened; U-8 stays open. No code, migration, SQL, Django command, test, CI, workflow or deployment ran. **Physical Design Freeze: NO. Global Implementation Authorization: NO-GO. WP-C implementation: not authorized.** WP-D/WP-E not started; `LOGISTICS_ARCHITECTURE.md` unchanged.

---

## LOG-930 — length correction for `readiness_evaluation` (2026-12-15)

In `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` (PR #79) the proposed `readiness_evaluation` field is now `CharField(40)`, because `AFFECTED_BY_SOURCE_INCONSISTENCY` (32 characters) did not fit the earlier `CharField(24)`. All other proposed enum fields were length-checked and fit. Still a proposal; documentation only; nothing implemented; no code, migration, SQL, test, command, CI or workflow ran. Physical Design Freeze NO; Global Implementation Authorization NO-GO; WP-C implementation not authorized.

---

## LOG-930 — architecture review corrections applied (2026-12-15)

Applied to `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` (PR #79, documentation only): SI-1 withdrawn (`source_authorization_uuid_ref` and the legacy integer-PK string `source_authorization_ref` are different identity namespaces; a mismatch is not corruption); SI-3 limited to the four existing snapshot equalities (`order.id`, `vendor_order.id`, `vendor_order.store_id`, `store.id`); `AFFECTED_BY_SOURCE_FAILURE` renamed `AFFECTED_BY_SOURCE_INCONSISTENCY`; `diagnostic_code` separated from a bounded `mismatch_fields` array; reverse-migration evidence-loss risk stated. The previous LOG-930 entry below is superseded where it conflicts. Still a proposal; nothing implemented; no code, migration, SQL, test, command, CI or workflow ran. Physical Design Freeze NO; Global Implementation Authorization NO-GO.

---

## LOG-930 WP-C — Mission Planning Record and rejection audit: design proposed (2026-12-15)

Canonical document: `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` (base `main` @ `7f0eadc673c2e8eb9bbe3cb481c2049a305a84cd`; PRs #77 and #78 merged).

- **Approved decisions preserved:** O-01/LOG-929, O-02, O-03, O-05, O-08 (target; current global-key behaviour unchanged), O-10, and the WP-D requirement to validate Store active status and VendorOrder operational status through owning domains.
- **Proposed (not approved):** `MissionPlanningRecord` and `MissionPlanningEvidence` in `logistics/missions/planning_models.py`; additive migration `0016` after `0015_courier_custody_database_guards`; conditional unique `(actor, client_idempotency_key)` for `CREATED` rows only; savepoint-based rejection persistence with a structured rejection result; four audited reason codes *(historical: the four codes belong to the initial LOG-930 proposal; the current proposed catalog in `LOG-931_WP_C_PHYSICAL_DESIGN.md` has six codes, adding `SHIPMENT_SNAPSHOT_HASH_MISMATCH`/`SHIPMENT_SNAPSHOT_IDENTITY_MISMATCH` in place of the single SI code and `SHIPMENT_SOURCE_REF_NONCANONICAL`)*; Django-layer immutability only (no DB trigger claimed).
- **Open:** Q-1..Q-11 in the design (including DB trigger, retention, snapshot identity checks, A0-U coverage of the actor User row). U-8 (isolation level) remains open.
- **Actual code status:** nothing implemented; `Mission` and `create_mission_with_manifest` unchanged. WP-C implementation, WP-D and WP-E are not authorized or started. `LOGISTICS_ARCHITECTURE.md` unchanged until WP-D. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.
- No code, migration, SQL, test, Django command, CI, workflow or deployment ran.

---

## LOG-929 WP-B — Read Port contract: decisions recorded, still unimplemented (2026-12-15)

- Canonical record: LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md §14.4–§14.5.
- **Approved decisions (architecture review):** U-1 `AUTHORIZATION_NOT_ACTIVE` preserved (Orders owns the Authorization lifecycle; Stores only inspects its active state). U-2 `READY` means only that the latest committed Stores readiness assertion is READY and the Authorization is active; it does not imply Store active status, payment completion, current VendorOrder validity or courier responsibility, and Pickup/Handover stays an independent final gate. U-3 no per-request revision-gap detection; the unique (authorization, revision) constraint plus latest-revision lookup suffice, and sequential revision generation is application behaviour, not a database-enforced guarantee. U-4 maximum batch 100. U-5 module `stores/readiness_read_port.py`. U-6 `recorded_at` kept as audit/evidence metadata. U-7 scalar references must be canonical positive decimal strings, otherwise rejected. U-9 read-only, non-locking, no own transaction or savepoint, no outer transaction required. **Clarifications:** `NOT_RECORDED` has `revision=None`, `recorded_at=None` and `store_ref` only after identity validation; `ReadinessSourceUnavailable` is an infrastructure failure and is never converted to `NOT_READY`. **Open:** U-8 isolation-level decision (no stronger consistency is claimed than the implementation or database guarantees). **Deferred requirement (WP-D):** before Mission creation, Store active status (Stores) and current VendorOrder operational status (Orders) must each be validated independently through their owning domains; the Read Port's READY is not widened to cover them. Implementation status: **nothing is implemented**; no code, migration, SQL, test, CI, workflow or deployment was run. WP-C, WP-D, WP-E, O-09 and O-12 are not started; `LOGISTICS_ARCHITECTURE.md` is unchanged. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

---

## LOG-929 WP-B — Readiness Read Port: design status (2026-12-15)

**Historical status note (reconciled 2026-12-15):** the entry below is the initial proposal. Its wording that the contract, U-1..U-9 or the open questions await architecture review is historical; the section above (and §14.4 of the design) is the current authority.

- **Implementation status unchanged:** no Read Port, DTO, exception type, Planning Record, orchestration service or API exists.
- Base: `main` at 63ea99c2e9fd063b2b21954026dadd4a1db64ad1 (merge of PR #77). Canonical design: LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md.
- Documentation-only contract **proposal** for the Stores-owned readiness Read Port (LOG-928 decisions O-01 and O-05), awaiting architecture review; **not implemented**. Proposed shape: a read-only, non-locking, batch-capable (bounded) function keyed by the stable authorization UUID; the caller also passes its Shipment's expected VendorOrder, Store and generation so exact-generation validation is a Stores-side check; frozen typed results returned in input order with outcomes READY, NOT_READY, NOT_RECORDED, UNKNOWN_AUTHORIZATION, IDENTITY_MISMATCH and AUTHORIZATION_NOT_ACTIVE; latest revision wins (a later NOT_READY supersedes an earlier READY); three fail-closed exception classes (invalid input, inconsistent Stores data, unavailable source), and only READY admits. The port takes no row locks, writes nothing, opens no transaction or savepoint and needs no surrounding transaction, so by source inference it adds no lock-graph edge and is safe after the Shipment locks; any locking variant is forbidden without a new lock-graph review. The result is a point-in-time input, not a guarantee against later change. Source findings: `StoreOrderReadiness` is append-only with a unique (authorization, revision) constraint and a latest-revision index; the writer serializes revisions under the authorization lock; the handover path already defines latest-is-authoritative; Logistics has no readiness consumer today. Nine open questions (U-1..U-9) are listed for the architect. No Python, model, migration, SQL, Django command, test, CI or workflow was changed or run; WP-C, WP-D and WP-E are not started; O-09 and O-12 are not designed here; `LOGISTICS_ARCHITECTURE.md` is unchanged. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

---

## LOG-928 WP-A — Decision status for Mission creation entry point (2026-12-15)

- **Implementation status unchanged:** Mission creation remains service-layer only; no route, caller, Read Port, Planning Record or Candidate Listing exists.
- **DECIDED:** O-01 Stores-owned Read Port for readiness (Logistics does not own readiness data); O-03 lock the Operations Membership (A0-M) with A0-U and re-check authority inside the transaction; O-05 stable authorization UUID as identity reference; O-07 unknown request fields rejected; O-11 Candidate Listing protected by `DISPATCH_MANAGE`. **DECIDED — design remaining:** O-02 independent append-only Planning Record (actor, Store, per-Shipment readiness evidence; schema/migration in WP-C); O-04 default 20 Shipments per Mission enforced in the service layer, configurable and documented (WP-D); O-06 errors 400/409/503 with stable codes (catalog in WP-E); O-08 target actor-scoped idempotency, current global key unchanged until a compatibility/migration review (WP-C/D); O-10 ambiguous data rejected and recorded for operational review with no auto-correction (recording mechanism in WP-C). **DEFERRED:** O-09 operator Mission cancellation, a separate capability, not authorized. **REQUIREMENT RECORDED — design pending:** O-12 current Stores readiness must also be checked before Offer issuance; this needs its own package (Stores contract, lock order, provider interplay) and will change `issue_mission_offer`, an exception to the earlier "Offer path unchanged" constraint.
- Effects: the LOG-846 crosswalk row for `MISSION_PLAN_CREATE` becomes `A0-U → A0-M → B → C1` and `LOGISTICS_ARCHITECTURE.md` remains unchanged until the WP-D design stage, where the effect of the lock-order change must be reviewed and reconciled; no earlier approved decision is otherwise reversed. Sequence: WP-A (this record) → WP-B Read Port contract → WP-C Planning Record and migration → WP-D orchestration service, lock order and focused tests → WP-E API, Candidate Listing and focused tests; each needs its own review and authorization. Nothing is implemented; no code, migration, SQL, test, CI, workflow or production action was performed. This supersedes the earlier "no decision approved" wording of the first LOG-928 entry. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

Canonical record: LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md §8.4.

---

## LOG-928 — Mission creation entry point: design status (2026-12-15)

**Historical status note (reconciled 2026-12-15, WP-A):** this is the initial design-stage entry. Wording below that treats the proposals or the O-01..O-12 questions as awaiting architect approval is historical; the LOG-928 WP-A section above (and §8.4 of the design) is the current authority. WP-A was documentation only; nothing is implemented.

- **Baseline:** main HEAD 6e06576bb9e7d85adbc79f9153896b9284ecf52b.
- **Implemented status unchanged:** no new capability is implemented; Mission creation remains service-layer only with no route or caller.
- Design-only proposal for the operator-triggered V1 Mission creation entry point (P0 items 1 and 3 of LOG-926), built on the existing `create_mission_with_manifest`, Offer/Acceptance and Outbox/Inbox/consumer paths. Source findings: Mission creation has no production caller or route; the service enforces neither a single Store nor Stores readiness (a Shipment alone is not readiness); its Shipment lock query is unordered; `Mission` has no actor attribution; an Outbox one-shot command exists (scheduling external); Pickup already reads Stores handover evidence directly. Proposals P-01..P-09 (single-Store, Stores-READY-gated, first-leg-only, operator HTTP action, non-locking Inbox/readiness reads after the ascending-PK Shipment lock, no eligibility call, no Outbox/worker coupling) and open questions O-01..O-12 await architect approval; nothing is implemented, no code, schema, migration, SQL, test, CI or workflow was run, and the Eligibility provider remains fail-closed. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

Canonical design: LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md.

---

## LOG-926 — Repository-wide current implementation status (2026-12-15)

- **Baseline:** main HEAD 61f0507f4504a7e62f4fc749844b6ddac0be17a6.
- **Overall position:** Logistics core implemented; end-to-end operational vertical slice incomplete; physical-design and production gates remain open.
- **Implemented core:** Orders Authorization/Outbox/Inbox integration; immutable generation-scoped Shipment; Mission/sealed Manifest; fail-closed Eligibility validator; Offer/Assignment; Pickup arrival, Store handover, Courier receipt and Custody; bilateral Courier-to-Courier handoff with PostgreSQL guards; bounded Assignment closure/revocation recovery; Operations membership and permissions.
- **P0 gaps:** unproven Publisher/worker/orchestration activation; missing configured Courier eligibility source; incomplete operational caller/API surface; no final recipient DeliveryProof; no exact-proof Orders shipped-to-completed guard; no full vertical-slice acceptance.
- **P1 gaps:** Logistics return transport/Custody, full exception/failed-delivery operations, Logistics-owned delivery quote migration, Facility/FacilityHold implementation, Courier Finance earning/ledger/withdrawal implementation. Automated payout remains DISABLED/DEFERRED.
- **Feature-gated:** Store-nominated Courier, GPS/live tracking and road ETA. Support remains deferred. Shop Accounting remains outside Logistics.
- **Repository inventory:** 702 files total; 354 Python; 244 Markdown; 18 workflows; Logistics contains 65 files, 15 migrations and 13 test files. Counts do not establish behavior or test success.
- **Tests/CI:** this audit ran none. Recent LOG-918/920/921 runs are bounded shared-domain concurrency proofs and are not Logistics end-to-end acceptance. OP-01..35, FH-C/FH-F and CF-01..20 remain open in their canonical proof registers.
- **Gates:** PS-01 approved/closed; end-to-end acceptance incomplete; Contract Freeze NO-GO; Physical Design Freeze NO; Global Implementation Authorization NO-GO outside exact approved slices; production/pilot not verified.

Canonical audit: LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md.


**Historical-section rule:** all older LOG/session entries below preserve their recorded point-in-time status and evidence. Their historical "next bounded work" statements are not the current task queue unless repeated in this latest LOG-926 section.


---

## LOG-925 — DeliveryProof source/authority preflight (completed; scope-specific, 2026-12-15)

- **Baseline:** main `61f0507f4504a7e62f4fc749844b6ddac0be17a6`.
- Orders checkout-time Recipient/contact/destination fields exist in the immutable VendorOrder-generation snapshot; Logistics persists the snapshot on the Shipment. Nested recipient authority/field validation is not yet a complete typed contract.
- Accounts User.mobile is password-login identity, not verified-phone proof. No OTP/verified-phone workflow or DelegateGrant source was found in the current repository.
- The current Courier holder can be derived from initial ShipmentCustody plus latest completed bilateral CourierCustodyTransfer; no DeliveryProof path currently consumes that lineage.
- No shared Notification service/provider, Logistics DeliveryProof, Logistics→Orders proof acknowledgement, or Orders `shipped → completed` proof guard exists. Parent Order completion aggregation is not demonstrated.
- Existing LOG-784/785/786/787/789/812 decisions/audits were reconciled, not reopened. Provider candidates are not selected/contracted.
- Tests/CI/commands/SQL/DB/migrations/provider calls/external outreach: none. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside approved slices.

Canonical report: `LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md`.

---

## LOG-924 — Acceptance-map documentation status (2026-12-15)

- Added `LOG-924_END_TO_END_LOGISTICS_ACCEPTANCE_MAP.md`: stage/owner matrix for one VendorOrder generation and Shipment; target acceptance evidence; cross-domain invariants; positive and negative/recovery cases; operational caller/provider inventory; DeliveryProof preconditions; prioritized gates.
- This is a documentation artifact based on LOG-923 source audit, not a fresh runtime or full-source re-audit. Current-source implementation status remains as described in LOG-923 until a focused recheck is performed.
- Priority gap remains final recipient-bound DeliveryProof plus Orders completion guard; parent Order aggregation and exact-generation acknowledgement are explicit acceptance requirements.
- Next bounded work recorded at the time of LOG-924: perform the LOG-925 read-only source/authority preflight. That preflight is complete and recorded in the canonical LOG-925 report. No implementation or tests were authorized by LOG-924.
- Tests/CI: none. Django/SQL/database/migrations/Actions/production/deployment: none.
- Physical Design Freeze: NO. Global Implementation Authorization: NO-GO outside separately approved narrow slices.

---

## LOG-923 — Historical source-audit overlay (baseline 2026-12-14; superseded by LOG-925/926 for current status)

- **Audited baseline:** `main` commit `323dfa7ce88df1924060820095ad8ef01cb3b815`.
- **Audit type:** read-only source/tree/contract inspection. No tests, Django commands, SQL, database connections, migrations, Actions dispatches or application changes were performed.
- **Implemented service/model core:** Orders authorization + Inbox/Outbox consumer adapter; immutable idempotent Shipment resolution; Mission + sealed Manifest; fail-closed eligibility validation; Offer/Assignment; Pickup arrival + Store handover + Courier receipt + Shipment Custody; Courier-to-Courier Custody handoff; bounded Orders-revocation reconciliation.
- **Not demonstrated as end-to-end complete:** final DeliveryProof/recipient challenge and Orders completion guard; live GPS ingestion/tracking; road routing/ETA; full Logistics return transport and exception lifecycle; automatic Publisher/worker/scheduler activation; deployment/pilot.
- **Concrete integration gaps:** tracked settings do not configure `LOGISTICS_COURIER_ELIGIBILITY_PROVIDER`; Logistics URLconf exposes only offer list/create and acceptance; Orders Checkout still calls `stores.delivery.compute_delivery` although the approved boundary assigns delivery-quote calculation to Logistics.
- **Important nuance:** `VendorOrder.change_status()` requires matching Logistics Custody to enter `shipped`; the reviewed `shipped → completed` transition has no final DeliveryProof guard. Custody proves Store-to-Courier possession, not customer delivery.
- **Next recommended slice:** finish the single-Shipment end-to-end acceptance map, then design the smallest source-backed DeliveryProof + Orders completion integration. No implementation or tests are authorized by this audit.
- **Gates:** Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside separately approved narrow slices; manual CI remains owner-controlled.

---

## LOG-921 C4/S.3 — fifth runtime result: complete evidence contract PASS — 2026-12-14

Owner-approved manual run [49374729750](https://github.com/reza-7367/LOGISTICS/actions/runs/49374729750) completed successfully on `main` commit `e2802a4ae93b89cb83e54f8589c099a9bee7507c`; job [151956809710](https://github.com/reza-7367/LOGISTICS/actions/runs/49374729750/job/151956809710) completed SUCCESS. The exact two approved focused tests passed (2/2; command exit code 0). The summary reports `evidence_complete=true`, two expected/two observed records, and an empty `validation_errors` list. The transfer-first negative control is PASS: Admin confirmation and POST returned 200, Store protection was reported, Store remained with the target Vendor, neither target User nor Vendor was deleted, and prior owner membership history was preserved. The race record is `DEADLOCK_PROVEN`; all recorded invariants passed, including three distinct worker/observer PIDs, READ COMMITTED isolation, reciprocal waits, exactly one 40P01 victim, final-state consistency, and closed worker backends.

PostgreSQL 18.6 server log independently confirms the corrected exact parent-table order for UserAdmin Collector PID 171: `DELETE FROM "stores_vendor"` at 19:39:02.556 UTC, followed by `DELETE FROM "accounts_user"` at 19:39:02.614 UTC. Ownership-transfer PID 172 and UserAdmin PID 171 formed the reciprocal transaction-ID wait cycle; PostgreSQL raised SQLSTATE `40P01` at 19:39:07.607 UTC and selected ownership transfer as the victim. The UserAdmin request completed with HTTP 302 while ownership transfer rolled back with OperationalError/40P01. This proves the controlled C4/S.3 race and validates PR [#72](https://github.com/reza-7367/LOGISTICS/pull/72)'s exact-table validator correction at runtime.

Artifact [16801037543](https://github.com/reza-7367/LOGISTICS/actions/runs/49374729750/artifacts/16801037543), ZIP SHA-256 `12e0df9bd6e8422a7b7bbb9edc60b4ae7c50eb9631f5ff84dac36db5dc626380`; ZIP digest matches GitHub's published artifact digest. All seven entries in `SHA256SUMS` verified successfully. Source manifest identifies the tested commit above. PostgreSQL server log is present. One non-fatal environment warning remains: GDAL 3.8.4 does not provide the blocking file/network access protection available in GDAL 3.9+; it did not fail either focused test or the evidence contract.

**Disposition:** C4/S.3 runtime evidence contract = COMPLETE/PASS for the exact controlled schedule and test scope. This is not a global lock-graph proof or a production qualification. No deadlock remediation has been implemented or authorized by this run. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside separately approved narrow slices. Any remediation proposal must be separately reviewed and authorized before implementation.

## LOG-921 C4/S.3 — fourth runtime result and exact-DELETE validator correction — 2026-12-14

Owner-approved manual run [49373392337](https://github.com/reza-7367/LOGISTICS/actions/runs/49373392337) completed on `main` commit `c456fa23cd0b8934ca698627a5e54b674aec7221`; its only job completed with FAILURE in the final evidence-validation step. The two approved focused tests both passed (2/2; test command exit code 0). The transfer-first negative-control record is PASS, including the transfer-created OWNER membership PK (2), Store protection, retained User/Vendor and preserved prior membership history. The race record is `DEADLOCK_PROVEN`: PostgreSQL 18.6 / READ COMMITTED recorded reciprocal transaction-ID waits between UserAdmin/Django Collector PID 145 and real ownership-transfer PID 146; SQLSTATE `40P01`, with ownership-transfer as the victim. The exact Admin Collector statements in PID 145's server log are `DELETE FROM "stores_vendor"` at 19:32:01.316 UTC followed by `DELETE FROM "accounts_user"` at 19:32:01.355 UTC. Thus the intended SQL ordering is present in the raw evidence.

The sole summary validation error was `server log does not prove Vendor DELETE preceded User DELETE`. This was a validator false negative: its broad substring check for `accounts_user` classified earlier dependent-table cleanup statements (`accounts_user_groups`, `accounts_user_user_permissions`, `accounts_useraddress`) as the parent `accounts_user` DELETE. It compared those earlier statements against the Vendor DELETE and incorrectly rejected the correct order. Artifact [16799159621](https://github.com/reza-7367/LOGISTICS/actions/runs/49373392337/artifacts/16799159621), ZIP SHA-256 `c91826562b8fb85da4082c5d2ad2c339ed829666953b0a060596bdfcbbf32dea`; the downloaded ZIP digest matched GitHub's artifact digest and all seven internal SHA256SUMS entries verified.

Workflow-only correction PR [#72](https://github.com/reza-7367/LOGISTICS/pull/72) merged to `main` at `14369630592672b3f12bd72c5e2b536538d60113`. The validator now matches the exact quoted SQL fragments `delete from "stores_vendor"` and `delete from "accounts_user"`, excluding similarly prefixed dependent tables. No application code, schema, migrations or production behavior changed. No tests, Django commands, SQL, database connections or Actions runs were executed for PR #72. **Disposition:** real C4/S.3 deadlock remains PROVEN for the exact controlled schedule; both focused tests and both structured records passed, but the complete evidence contract remains RUNTIME OPEN because the validator correction has not yet been runtime-validated. A new exact-scope manual run requires separate explicit owner approval. No deadlock remediation is implemented or authorized. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved narrow slices.

## LOG-921 C4/S.3 — third runtime result and evidence-recorder correction — 2026-12-14

Owner-approved manual run [49253069063](https://github.com/reza-7367/LOGISTICS/actions/runs/49253069063) completed on `main` commit `d9abdf01954c7bba2cef64a7943e69deea0c38b6`; the sole job's two focused cases both passed (2/2; focused test command exit code 0). The race case again proved a real PostgreSQL `40P01` two-way transaction-lock deadlock on disposable PostgreSQL 18.6 / READ COMMITTED: UserAdmin/Django Collector PID 180 and ownership-transfer PID 181 waited reciprocally; ownership-transfer was the victim. The transfer-first negative-control assertions also passed, including Store protection, User/Vendor retention, Admin confirmation GET/POST and old-owner membership history.

The workflow nevertheless concluded FAILURE because the final evidence validator found one false negative-control invariant: `transfer_created_target_owner_membership_before_isolation`. The artifact showed the transfer-created membership was found and removed, but the test serialized its Django model instance's `pk` after calling `Model.delete()`; Django clears that in-memory primary key, so the recorded PK became null and the invariant evaluated false. This is a test evidence-recorder defect, not a production-path or behavioral test failure. Both expected JSON records were present. Artifact [16735236016](https://github.com/reza-7367/LOGISTICS/actions/runs/49253069063/artifacts/16735236016), ZIP SHA-256 `922844e44399efd7584ae9a5fc77a9415cee420d37f7f47e11e6a23fc26f5fb3`; all seven internal SHA256SUMS entries verified. The downloaded ZIP digest matched GitHub's artifact digest.

Test-only correction PR [#71](https://github.com/reza-7367/LOGISTICS/pull/71) is merged at `5db770c18d65a7fe325887da0aad92bbede28cbf`: capture the membership PK before deletion, then use that immutable value for the absence assertion, structured record and invariant. No production code, schema, migration or workflow changed. No tests, Django commands, SQL, database connections or Actions runs were executed for PR #71. **Disposition:** C4/S.3 deadlock remains PROVEN for the exact controlled schedule; both focused test methods now pass, but the complete evidence contract remains RUNTIME OPEN until the corrected recorder is validated by a separately approved manual run. No deadlock remediation is implemented or authorized. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved narrow slices.



## LOG-921 runtime evidence review and harness correction — 2026-12-14

The first owner-run manual workflow, [run 49157009578](https://github.com/reza-7367/LOGISTICS/actions/runs/49157009578), reproduced a real PostgreSQL two-backend deadlock: SQLSTATE `40P01`; UserAdmin/Django Collector backend PID 164 and ownership-transfer backend PID 165 formed reciprocal transaction-lock waits. This establishes the C4/S.3 deadlock for the controlled disposable PostgreSQL 18.6 / READ COMMITTED schedule. The workflow itself was red and its evidence package was incomplete because both focused test methods failed in post-schedule harness assertions; therefore the two-test workflow/evidence contract is not yet qualified.

The two test-only corrections were merged in [PR #67](https://github.com/reza-7367/LOGISTICS/pull/67), merge commit `a692c043a503f2e4eb70fc607639d5bf3cacc781`: (1) worker cleanup now checks only the two worker backend PIDs; the observer PID is the still-open test-runner connection and must not be required to close before TransactionTestCase teardown; (2) the negative control identifies the protected Store by its Django model label and primary key from raw `NestedObjects.protected` instances, rather than comparing localized/display-formatted strings. Production Admin, service, model, migration, schema and workflow scope are unchanged. No test, Django command, SQL, database connection or Actions workflow was run while preparing this correction.

**Disposition:** C4/S.3 deadlock = PROVEN for the exact observed controlled schedule. Test harness / structured artifact validation = OPEN pending a new separately approved manual run. The prior run is historical proof, not a passing workflow. No remediation has been implemented or authorized by this test-only correction. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved narrow slices.
**LATEST LOG-921 IMPLEMENTATION CHECKPOINT — 2026-12-13:** Following the owner's approval, the focused C4/S.3 harness is implemented on branch `cloud/log-921-c4-user-delete-ownership-transfer`. `accounts/tests_log921.py` adds exactly two cases: the registered `accounts.admin.UserAdmin` delete-confirmation POST racing the real `stores.services.transfer_store_ownership()`, and a transfer-first negative control proving the target Vendor is protected by `Store.vendor=PROTECT`. The race uses a disposable-database-only `AFTER DELETE` trigger to pause after the Vendor tuple has been deleted but remains uncommitted, a third observer connection holding an advisory gate, then captures both reciprocal `pg_blocking_pids()` edges, `pg_locks`, actual Collector SQL order, transfer SQL, final state and worker cleanup. The manual-only workflow `.github/workflows/log-921-c4-user-delete-ownership-transfer.yml` accepts only `log-921-c4-user-delete-ownership-transfer`, is main-only, pins the audited source-file blob manifest, provisions disposable PostgreSQL 18/PostGIS, collects verbose server deadlock logs and uploads structured evidence. **Implementation only:** no tests, Django commands, SQL, database connections, migrations or Actions dispatches were run. PR [#66](https://github.com/reza-7367/LOGISTICS/pull/66) is merged to `main` at `4e84fa4d6a7f7fd0bf8851783a1ed1dee65f4c64`. C4/S.3 remains RUNTIME OPEN until the exact manual run is separately approved and produces validated evidence; this implementation approval does not authorize dispatch. C2 and O1/global writer inventory remain open; Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-921](LOG-921_C4_S3_USER_DELETE_OWNERSHIP_TRANSFER_SOURCE_AUDIT_AND_RUNTIME_PROPOSAL.md).

**LATEST LOG-920 POST-REMEDIATION RUNTIME QUALIFICATION — 2026-12-13:** Manual workflow run [49146338690](https://github.com/reza-7367/LOGISTICS/actions/runs/49146338690) completed successfully on `main` commit `6d1e6d988ee3119e8e23c1618433fea875d6ee4d` (workflow_dispatch; exact scope `log-920-two-real-membership-admin-races`). Job `membership-admin-lock-graph` succeeded. Both exact real-path tests passed (2/2; exit code 0) on disposable PostgreSQL 18.6/PostGIS. Structured evidence contains exactly two PASS records, `evidence_complete=true`, no validation errors, and all artifact SHA-256 checks passed. Case A (membership service gets Store first): Admin deletion waited on the membership worker's Store lock (exact blocker PID 162); membership committed before deletion; Admin then deleted the Store. Case B (Admin gets Store first): membership worker waited on Admin's Store lock (exact blocker PID 166); after Admin deletion committed, membership returned the expected `Store.DoesNotExist`. Both schedules captured the intermediate OWNER-row barrier wait, distinct backend PIDs, READ COMMITTED on all three connections, PostgreSQL Lock/transactionid wait evidence, no SQLSTATE/40P01, all final invariants true, and worker connections closed. Artifact ID `16689378931`; ZIP SHA-256 `89d6324374955698b4b284e54fc123e46549ca313c079d8563855ed4fb33c470`. **Disposition:** C3/S.2 is runtime-qualified and CLOSED for these two named READ COMMITTED schedules only. This does not prove global absence of Store deadlocks, qualify REPEATABLE READ for this pair, or close C4/S.3, O1/global writer inventory, Physical Design Freeze, deployment/production-role qualification or Global Implementation Authorization. PostgreSQL emitted a non-fatal GDAL 3.8.4 security warning (3.9+ recommended); all workflow steps and evidence validation passed.

**LATEST LOG-920 POST-MERGE IMPLEMENTATION STATUS — 2026-12-13:** PR [#65](https://github.com/reza-7367/LOGISTICS/pull/65) merged into `main` at `82529f037617fe2fc9844449b60ef0e540e34272`. Main contains `stores/tests_log920.py` with two real-path READ COMMITTED schedules invoking the real membership service and registered StoreAdmin delete callback, and [.github/workflows/log-920-membership-admin-lock-graph.yml](.github/workflows/log-920-membership-admin-lock-graph.yml) with only manual dispatch and exact allowlisted scope `log-920-two-real-membership-admin-races`. The workflow uses disposable PostgreSQL 18/PostGIS and validates two structured wait-graph records. No tests, Django commands, SQL, DB connections or workflow dispatches were run. C3 post-fix membership runtime qualification remains OPEN pending a separate explicit approval and a passing run.

**LATEST LOG-920 IMPLEMENTATION STATUS — 2026-12-13:** Owner-approved C3/S.2 qualification implementation is prepared on branch `cloud/log-920-c3-membership-admin-races`, based on `b336b8b15d62f6f2f97bbaeaaa00cd470710bbcc`. Added `stores/tests_log920.py` with two real-path READ COMMITTED schedules invoking `add_store_member()` and registered `StoreAdmin.delete_model()` in both Store-lock orders, and `.github/workflows/log-920-membership-admin-lock-graph.yml` with only manual dispatch and exact allowlisted scope `log-920-two-real-membership-admin-races`. A third independent transaction holds the OWNER membership row for deterministic scheduling; the tests capture real app backend PIDs, exact `pg_blocking_pids()` edges, wait SQL targets, isolation and final state. The workflow provisions disposable PostgreSQL 18/PostGIS and validates exactly two structured records. No tests, Django commands, SQL, DB connections or workflow dispatches were run. C3 post-fix membership runtime qualification remains OPEN pending merge and a separately approved exact manual run.

**LATEST LOG-920 C3/S.2 STATUS — 2026-12-13:** Current source audit confirms the Store-first deletion remediation is already present on main: StoreAdmin single/bulk callbacks delegate to `delete_stores()`; the service locks all selected Stores in ascending PK order before history checks and Collector deletion; `add_store_member()` uses the same Store-first lock prefix. This is source-level alignment only. The original LOG-901 Run #5 is a pre-fix deadlock proof. LOG-915's helper-level order-writer/delete tests and LOG-918's real Checkout/delete tests do not qualify the post-fix real membership-service/Admin-delete pair. C3 remains IMPLEMENTED / SOURCE-ALIGNED / POST-FIX MEMBERSHIP RUNTIME QUALIFICATION OPEN. LOG-920 documents the two exact proposed schedules and their acceptance gates. No tests, SQL, Django commands, database connections, migrations or workflows were run for this audit.

**LATEST LOG-919 CHECKPOINT — 2026-12-13:** LOG-918 is now CLOSED for its exact four real-path READ COMMITTED Checkout interleavings and two named lifecycle regressions. Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282), tested commit `531f60a6975c94f998af719732231470085db459`, passed all six tests; all four structured race records passed with distinct backend PIDs, expected `pg_blocking_pids()` blockers and final invariants. Two Checkout/StoreAdmin deletion races and two Checkout/fulfillment-authorization races showed expected one-way serialization; no deadlock occurred in these four tested cases. This does not qualify real-path REPEATABLE READ, full Admin HTTP confirmation UI, production or the global lock graph. LOG-919 reconciles prior exact-scope proofs: Checkout/Review (LOG-889/896), Checkout/add/reactivate membership (LOG-897), and real StoreAdmin Collector/add_store_member (C3/S.2, LOG-901 Run #5) each have a separate controlled PostgreSQL `40P01` deadlock proof. Return Inspection/receipt remains one-way serialization for its tested pair (LOG-898/899); LOG-916's Order/VendorOrder source finding remains bounded. C3/S.2 now requires remediation design; C4/S.3 remains deferred; O1/global writer inventory remains open. No tests or workflows were run for LOG-919. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-919](LOG-919_POST_LOG918_LOCK_GRAPH_EVIDENCE_RECONCILIATION.md).

**LATEST LOG-918 CHECKPOINT — 2026-12-13:** A focused manual-only PostgreSQL proposal is prepared for four real-path serialization cases: real Checkout vs StoreAdmin deletion in both lock orders, and real Checkout vs the existing Order-first fulfillment authorization service in both lock orders. Exact proposed labels are `orders.tests.CheckoutStoreLockGraphConcurrencyTests` plus the two directly related `StoreOrderDeleteRaceTests` regression labels (six cases total). The tests must prove the intended blocker with `pg_blocking_pids`, distinct backend PIDs, transaction isolation and final invariants. READ COMMITTED is the only proposed real-path qualification; existing REPEATABLE READ coverage remains helper-level only. Test code and dedicated manual-only workflow are not implemented; no tests/workflows were run or dispatched. Explicit approval for the exact run is still required under `AGENTS.md` / LOG-857. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md`.

**PREVIOUS LOG-917 CHECKPOINT — 2026-12-13:** Policy reconciliation found that `.github/workflows/log-915-store-lifecycle-postgres-tests.yml` had automatic `push` and `pull_request` triggers, contrary to `AGENTS.md` / LOG-857 manual-only CI policy. Historical run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) succeeded on commit `6105e7590b9cdb974afafad48d4d52e6f119bdd7` but was triggered by `pull_request`. Its exact scope included Django checks, migration drift, disposable PostgreSQL migrations/runtime-role grant-template validation, `stores.tests_lifecycle`, and `stores.tests orders.tests`. The lifecycle suite's Store/delete race tests qualify the helper-level writer/delete interleaving and stale `REPEATABLE READ` row-version failure, not an end-to-end real Checkout wait graph or production configuration. This PR removes automatic triggers and retains only `workflow_dispatch`; no workflow was dispatched or rerun. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md`.

**PREVIOUS LOG-916 CHECKPOINT — 2026-12-13:** Read-only source audit on post-LOG-915 main `b3bbf9a73cf67423351bffa275512c19b65513f8` reviewed Checkout, payment/cancellation, VendorOrder status, fulfillment authorization, Store readiness/receipt/handover, lifecycle transition and StoreAdmin deletion paths. No new Order/VendorOrder/Store deadlock is proven by source: Checkout locks Store(s) then creates new Order/VendorOrder rows, while inspected order-first services lock existing Order→VendorOrder→Store rows; the apparent order inversion lacks a shared existing Order/VendorOrder edge. Store deletion and Checkout serialize on Store and the deletion guard rejects Stores with any VendorOrder. This is bounded source reasoning, not a runtime wait-graph proof or exhaustive writer inventory. Post-merge Checkout/delete and Store/User runtime qualification remains open; no tests/workflows were run. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md`.

**HISTORICAL LOG-914 BASELINE — superseded by LOG-915 and LOG-916:** Static qualification against pinned Django 6.1.3 confirms `on_delete=SET_NULL` schedules a Collector SQL UPDATE before parent deletion, inside the Collector's same-alias atomic transaction; Collector obtains related rows through the model `_base_manager` and uses its `QuerySet.update()` path. Therefore the event row trigger must inspect every UPDATE, and a guarded default manager must not break Collector's base-manager path. Current settings default missing `DB_USER` to `postgres`; production runtime identity must be explicit/fail-closed. StoreLifecycleEvent/lifecycle fields are not implemented; StoreAdmin still has default delete paths and checkout lacks Store-first locking. Static/doc-only audit; no code, tests, SQL, migrations, DB connections, catalog queries, Django commands, workflows or runtime experiments. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md`.


> **LATEST O1 EVIDENCE — LOG-898 / LOG-899 (2026-12-10):** LOG-898 run [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) passed; the exact runtime result is `ONE_WAY_SERIALIZATION_OBSERVED`, not a deadlock. The actual Inspection query locks Receipt/Store/VendorOrder/Authorization; the Order-first receipt writer waits on VendorOrder while holding Order; Inspection has no observed reverse wait. LOG-899's read-only source audit found no subsequent Order-lock request in the Inspection service path. S10/P1 is narrowed but remains open as a lock-scope/business-invariant and broader writer qualification question. O1 remains PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**. See `LOG-898_RETURN_INSPECTION_RUNTIME_LOCK_EVIDENCE_PLAN.md` and `LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md`.
> **LATEST C3/C4 SOURCE AUDIT — LOG-900 (2026-12-12):** StoreAdmin/UserAdmin deletion and Django Collector dependencies were reconciled with LOG-873/E1 and LOG-870/E0. C3 (Store→Membership) and C4 (User→Vendor→Store) remain conditional candidates only; Collector order and reciprocal waits are not yet observed. Prepare C3/S.2 first with a fully deletable Store and no PROTECT dependants; C4/S.3 requires an isolated target account with no Orders or protected business history. No runtime execution or implementation change was made. See LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md.
> **C3/S.2 RUN #1 FAILURE / FIX PREPARATION — LOG-901 (2026-12-12):** Run [48962790234](https://github.com/reza-7367/LOGISTICS/actions/runs/48962790234) passed baseline, compile and disposable DB preflight, then failed at migration setup because `E1_MANIFEST_PATH` / `E1_MANIFEST_SHA256` were omitted. The finalizer also lacked repository-root `sys.path`. Bounded workflow + harness fixes are prepared on `cloud/log-901-first-run-fixes`; no migrations or concurrency experiment ran. Original one-run approval consumed; second dispatch requires fresh approval. C3 remains OPEN / UNCLASSIFIED. See `LOG-901_RUN1_FAILURE_AUDIT.md`.

> **C3/S.2 ORIGINAL EXECUTION PACKAGE (HISTORICAL) — LOG-901 (2026-12-12):** Owner approved one run. Manual-only workflow `wp02-log901-c3-store-delete-membership.yml` (ID `450995071`) and harness `wp02_log901_c3_store_delete_membership.py` are committed and active. It runs only on main against a job-local disposable PostgreSQL 18/PostGIS database and invokes real StoreAdmin deletion plus real add_store_member. Status READY / NOT DISPATCHED: the available GitHub connection cannot invoke workflow_dispatch; owner must click Run workflow once. No test or database operation has run. See LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md.

> **LATEST RUNTIME CHECKPOINT — 2026-12-09 / LOG-897 RUN #1:** Run [48350453240](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240) failed after all setup checks and 51 migrations passed. Both Checkout requests returned HTTP 200/no payment redirect, so neither member-service case reached FK staging or concurrency; no wait graph, NOWAIT probe or `40P01` exists. Return Inspection SQL compilation failed because `select_for_update()` was outside `transaction.atomic()`. Artifact `16306214530` and internal checksums verified. A harness-only correction was merged via [PR #29](https://github.com/reza-7367/LOGISTICS/pull/29), commit `eb7a7cb908018266b57fffcbef0ba46fb0001796`; no rerun has been performed or authorized. No deadlock conclusion and no application/ORM/schema remediation. O1 PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**. See LOG-897_RUN1_FAILURE_AUDIT.md.

> **LATEST CHECKPOINT — 2026-12-09 / LOG-895:** Read-only expanded O1 source inventory on main HEAD `5bdb571547352562c4d0e5446a5d55f2e8c0d863`. In addition to the LOG-894 controlled Checkout/Review deadlock, source review found two further conditional Store→User reverse-lock candidates: `stores.services.add_store_member` and `reactivate_store_member` both lock Store then target User with default `FOR UPDATE`; a Checkout buyer can be that target. `transfer_store_ownership` is distinct: target User is locked with `FOR NO KEY UPDATE`, compatible with FK `KEY SHARE`. S10/P1 remains open: `record_store_return_inspection` locks Receipt plus joined Store/VendorOrder/Authorization without first locking Order, unlike neighboring Order→VendorOrder→Store paths. Account/admin CRUD and cascade/deletion lanes are separately recorded. This is source-level classification only; no new runtime cycle is proven, and no code/SQL/test/workflow ran. O1 is **PARTIALLY MAPPED / OPEN**; C3/C4 separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**. See LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md.

> **RUNTIME EVIDENCE UPDATE — 2026-12-09 / LOG-896:** The LOG-889 corrected reciprocal-deadlock workflow was manually run again as run [48307525286](https://github.com/reza-7367/LOGISTICS/actions/runs/48307525286) on main commit `5fcdfbb2840b8bf43b28ada4abc203ff54bbe919`. The independent artifact audit confirms protocol PASS, reciprocal wait graph, PostgreSQL `40P01`, both NOWAIT probes `55P03`, A5 SQL hash match, and successful cleanup with no residual experiment backends. This repeats the exact controlled interleaving only; the harness stages the real deferred Order.user_id FK check earlier than natural COMMIT timing. It does not prove natural production timing or close broader O1/C3/C4. No application/schema change or Full Suite. Full record: `LOG-896_LOG889_RUN5_INDEPENDENT_EVIDENCE_AUDIT.md`.

> **LATEST CHECKPOINT — 2026-12-09 / LOG-889 MERGED:** A manual-only, main-only disposable PostgreSQL workflow and harness have been merged to `main` via PR #17 (merge commit `f8015dac81b3721abdf3df9d17e9d22cdfc5ec34`). It invokes the real `orders.views.order_create` Checkout view and the real `stores.review_services.review_store_edit_request` service concurrently for the same Store and buyer/submitter User. The harness checks the exact A5 review SQL hash and records a non-ANALYZE EXPLAIN plan. A Django execute-wrapper hook temporarily runs the real deferred Order-to-User FK check IMMEDIATE then DEFERRED immediately before the real VendorOrder INSERT, retaining the actual FK KEY SHARE lock while pausing Checkout. The real review query then locks Store and waits on that User; Checkout resumes and reaches its real COMMIT wait on Store. This is a controlled interleaving (the FK check is moved earlier than natural COMMIT timing), not an unmodified timing reproduction; A4 separately established the natural User-before-Store prefix. The harness captures the reciprocal wait graph, `pg_locks`, worker SQLSTATEs and PostgreSQL logs. A `40P01` is not assumed. **MERGED TO MAIN / NOT DISPATCHED / NOT EXECUTED.** The harness timing hook does not replace either application path or fabricate a row lock; it forces the real FK RI check earlier and is explicitly recorded as a limitation. No app/ORM/model/migration/production changes or Full Suite. A4/C2 and A5 remain closed only for exact scopes; O1 broader inventory remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. See `LOG-889_RECIPROCAL_DEADLOCK_EXPERIMENT_DESIGN.md`. The owner must manually dispatch the workflow from Actions on `main`.

> **LATEST CHECKPOINT — 2026-12-08 / LOG-888:** Read-only A4/A5 reconciliation on main HEAD `ad47979fec5f23d283c3c90065fcd2bc3328b54d` found a concrete cross-workflow deadlock candidate. The real Store review service executes the same joined `SELECT ... FOR UPDATE` over Store and submitter User as A5; A5 runtime evidence observed Store-before-User for its exact query/fixture/plan. Real Checkout can use the same Accounts user as buyer and create deferred User/Store FK references in one transaction; A4 observed a conflicting buyer-User lock while COMMIT waited behind Store in both variants. The required same-user/Store relationship is not prohibited by the inspected Checkout path. This supports a candidate cycle, **not** an actual deadlock: A4/A5 were separate one-way observations in separate disposable databases; no reciprocal schedule or `40P01` was run. A4/C2 and A5 remain closed only for their exact scopes. O1 broader writer inventory remains OPEN; C3/C4 remain separate. No code/ORM/schema/production change, test, workflow or Full Suite was executed. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. See `LOG-888_A4_A5_CROSS_WORKFLOW_LOCK_GRAPH_RECONCILIATION.md`.

> **LATEST CHECKPOINT — 2026-12-08 / LOG-887:** A4 run `48127446049` (artifact `16198391334`, ZIP SHA-256 independently matched; all seven internal checksums pass) succeeded on `eccd6d70814922f7066af4551e298c307b015c68`. Both real Checkout variants reached COMMIT while blocked exactly by the Store holder; only the expected holder + Checkout client backends existed at the wait snapshot. Independent buyer-User `FOR UPDATE NOWAIT` probes returned `55P03` in both cases, proving a conflicting User lock was already held by Checkout while it waited for Store. Both requests completed after Store release with one Order and one VendorOrder each; saved-address counts were 1/0 as expected. C2 is CLOSED for these exact two variants/fixture/schema/plan; Checkout's User-before-Store prefix is runtime-observed. LOG-881/A5 had observed Store-before-User for its exact review-query execution. Together these are opposing bounded prefixes and a concrete cross-workflow deadlock candidate, **not** a reproduced deadlock or `40P01`. O1 broader writer reconciliation remains OPEN; C3/C4 and global writer inventory remain separate. No application/schema/production change, reciprocal test or Full Suite was run. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. See `LOG-887_A4_RUNTIME_OBSERVATION_AUDIT.md`.

> **LATEST CHECKPOINT — 2026-12-08 / LOG-882:** Read-only source reconciliation completed against main HEAD `5b3e31da08789b386e96f0aa13df71c2a16a54df`. A5 remains CLOSED for its exact bounded scope; O1 remains OPEN because Checkout's deferred User-before-Store FK-check order is not runtime-qualified. Named Store-side service paths are Store-first; Checkout is a conditional reverse-edge candidate. Next step: existing LOG-865 A4 observation under separate authorization. No A4, tests, SQL, Django command, workflow or application change was executed. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices.

> **PRECEDING CHECKPOINT — 2026-12-08 / LOG-880:** A5 run `48002865210` completed its two schedules but both are INCONCLUSIVE due to stale `pg_stat_activity` activity information in H's long-lived transaction. `pg_blocking_pids(R)` identified H; rollback and cleanup proofs passed. No lock-footprint conclusion. O1/A5 OPEN; Physical Design Freeze = **NO**.

> **LOG-878 STATIC AUDIT UPDATE — 2026-12-08:** Post-merge static review of the Recorder correction and A5 evidence-finalization path found no blocking defect. The merged Recorder parameter rename is valid at all 15 inspected call sites; teardown/rollback evidence, completion-marker enforcement, wrapper downgrade behavior, and final acceptance remain fail-closed by source inspection. One non-blocking hardening note: future `detail` payloads should not be allowed to overwrite reserved `event`/`ts` envelope fields; no current call site does so. No runtime validation was performed. A5 run `47915191867` remains INCONCLUSIVE/MISSING; O1/A5 remains OPEN; new execution requires separate explicit owner authorization. Physical Design Freeze = **NO**.

> **LATEST CHECKPOINT — 2026-12-08 / LOG-877:** PR #9 (Recorder keyword-collision correction plus its documentation updates) was merged to `main` with a merge commit: `05ea391dfdee3266ab62b6e6ff9bbe64e6acec41`. This is a narrow harness-recorder correction only; it is not runtime validation. A5 run `47915191867` remains INCONCLUSIVE/MISSING. No A5 rerun/dispatch, test, SQL, Django command or workflow was executed for this merge. A new A5 attempt requires separate explicit owner authorization. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices.

> **CURRENT STATUS — 2026-12-07 / LOG-873 E1 independently verified:** C1 remains PASS only for its exact LOG-867 schedule; E0 remains PASS only for the Vendor→User FK and unique-index evidence; E1 now has one successful manual run (`47700284161`, job `146242530578`) on `main` and its ZIP plus all 12 file checksums have been independently verified. E1 proves only the five specified deferred FK/RI-trigger catalog relationships and O1's generated SQL/EXPLAIN footprint. O1's unqualified joined `FOR UPDATE` covers StoreEditRequest, Store and submitter User, but lock acquisition order is still unknown. C2/C3/C4/O1 remain open; C3's StoreMembership→Store FK is database NO ACTION while Django Collector performs the `on_delete=CASCADE` behavior. Global Store/Product and cross-module writer inventory remains incomplete. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices.
>
> **PRECEDING STATUS (before the runs; preserved) — 2026-12-06 / LOG-870:** PR #5 is merged to `main` at `392ca9679dadb7e3886d7124aa1c830dcb6037e5`. The narrowly authorized C1 production edit (`select_for_update(no_key=True)` for only the target User re-read), focused positive regression/classifier, and exact-scope E0 capture/guard are now in main. **E0 and C1 runtime validation have NOT been executed** after these changes; no new SQL, Django command, migration, test or Actions run is claimed. C1 is implemented but not runtime-qualified. C2/C3/C4/O1 remain open; global Store/Product writer inventory incomplete. Physical Design Freeze = NO; global Implementation Authorization = NO-GO outside this bounded C1 slice.
>
> **HISTORICAL STATUS — 2026-12-05 / LOG-861 (superseded by LOG-867; preserved):** WP-02-A E0 remains qualified for its exact 18-migration closure and three deferred FKs. E1 source review identified one paid cancellation caller per VendorOrder, confirmed Checkout replacement is unpaid-only, and found no Store↔Product wait-for cycle in inspected writers. Product.store_id FK is outside E0 and remains uncaptured. No Deadlock is proven; OP-18 remains unimplemented/unqualified. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated code/schema work.
>
> **HISTORICAL STATUS — 2026-12-03 / LOG-857 (superseded by later checkpoints):** LOG-855 full-manifest Shipment-first locking and LOG-856 Orders lock-target hardening are implemented, merged and qualified on their exact tested revisions. Local PostgreSQL 18.6/PostGIS 3.6.2 catalog and exact Orders SQL qualification are complete for the inspected development database. Remaining: Recovery/Courier A0-I serialization, consolidated per-writer wait-for graph, FK KEY SHARE/unique-index/trigger wait edges, Handoff SQL/phase qualification, Mission creation PK ordering, adversarial two-connection matrix and trigger-behavior tests. OP-18 remains unimplemented/unqualified. CI is manual-only and owner-controlled; no test/CI run without explicit approval. Baseline HEAD before this documentation cleanup: 723c9178c2cf2f5902d7fb8e1511081edd6a8635; no test is claimed on that HEAD. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work. See LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md and LOG-857 below.
> **LOG-822 update (2026-12-03):** REVIEW_REQUIRED lacks a qualified Case-opening command; model and DB currently permit unpaired PENDING→REVIEW_REQUIRED, and one conflict branch rolls back its own status change. Require sole authorized Shipment-locked command creating Case + status atomically. Current Operations permission map lacks OP-18 keys. Existing MediaAsset pipeline is incompatible with Custody evidence; separate byte-preserving private stream/access-audit capability is required. Documentation-only source review; no code/tests changed/run.
> **LOG-821 update (2026-12-03):** Proposed physical contract now specifies one source-discriminated Transfer ledger, exact-source XOR, distinct RESOLVED Handoff state, outcome-specific transfer count, deferred commit-time constraints and unified holder/Assignment lineage. Existing rows backfill NORMAL_HANDOFF. This remains design only; exact PostgreSQL trigger SQL, permission wiring and private evidence recovery/retention remain open. No code/migration/API/test changed or executed.
> **LOG-819 update (2026-12-03):** Field Verifier eligibility is now owner-approved (no new role; physically present active `DISPATCH_SUPERVISOR` or `LOGISTICS_ADMIN`, self-authenticated inspection; opener/evidence recorder cannot resolve; no qualified inspector means unresolved). Source review confirms current Operations permission map has no OP-18-specific permissions and current transfer model is ordinary-handoff-only with mandatory RELEASE/RECEIPT assertions. This is a source-level finding, not implementation. No code/migration/tests changed or executed; OP-18 remains unimplemented/unqualified and Physical Design Freeze remains NO-GO.


# ممیزی وضعیت پیاده‌سازی و کارهای باقی‌مانده Logistics V1

- تاریخ ممیزی: 2026-12-02
- مخزن: `reza-7367/LOGISTICS` (مخزن مرجع جاری طبق LOG-858؛ ممیزی تاریخی این سرآیند روی `reza-bagheri66/LOGISTICS` ثبت شده بود)
- شاخه: `main`
- HEAD شاخه main در شروع مرحله LOG-785: `27ebe7cb19ab4fca483908edc6a27b000cf6ef60`؛ ممیزی source و مستندسازی انجام شد؛ هیچ کد، تست، migration یا CI تغییر نکرد.
- مبنای کد/قرارداد LOG-770: `4149462cf0101021eac47fb6b54799d9f3e0044e`
- commit اجرای SIGKILL در Run #144: `0816aa81cb14df9da0b618edd7bb4ba383ad277d`
- نوع سند: ممیزی سطح مخزن، تطبیق معماری V1 با ساختار کد، شواهد CI و ثبت شکاف‌های باقی‌مانده
- وضعیت کلی: **پیاده‌سازی مرحله‌ای در جریان است؛ V1 کامل یا آماده بهره‌برداری نیست.**
- این سند مرجع خلاصه و قابل مشاهده برای پاسخ به «کجا هستیم و چه چیزی مانده؟» است. جزئیات فنی هر قرارداد و proof همچنان در اسناد تخصصی لینک‌شده باقی می‌ماند.

> **محدودیت ممیزی:** این بررسی بر مبنای ساختار فایل‌ها، اسناد معماری/رودمپ، سوابق CI و کدهای قابل مشاهده در مخزن انجام شده است. این کار معادل اجرای مجدد همه تست‌ها، بازبینی خط‌به‌خط همه endpointها، تست دستی UI یا اثبات عملکرد روی سرور واقعی نیست. وجود فایل یا تست به‌تنهایی به معنی تکمیل قابلیت نیست. وضعیت‌هایی که شواهد اجرایی کافی ندارند عمداً «نیازمند ممیزی/اثبات» یا «باز» باقی مانده‌اند.

## 1. تعریف محدوده V1

V1 لجستیک فقط تحویل سفارش‌هایی را مدیریت می‌کند که خریدار از طریق PinMarket از یک یا چند فروشگاه ثبت کرده است. سفارش اصلی در Orders باقی می‌ماند؛ برای هر بخش فروشگاهی واجد شرایط، Shipment مستقل ایجاد می‌شود؛ Logistics مسئول Mission، پیشنهاد و تخصیص پیک، Custody، تحویل فیزیکی، اثبات تحویل و استثناهای حمل است.

قواعد کلیدی محدوده:
- سفارش چندفروشگاهی می‌تواند چند Shipment داشته باشد؛ یک Mission می‌تواند چند Shipment را در یک Batch حمل کند، مشروط بر رعایت مسئولیت و شواهد مستقل هر Shipment.
- در سفارش تک‌فروشگاهی، Courier فروشگاه فقط در صورت معرفی و تأیید مطابق سیاست Logistics قابل استفاده است؛ در غیر این صورت گزینه پیک PinMarket اعمال می‌شود.
- در سفارش چندفروشگاهی، استفاده از یک پیک PinMarket در صورت امکان عملیاتی ترجیح دارد؛ در غیر این صورت تقسیم مأموریت باید بر اساس قیود مسیر، زمان و انتظار مشتری باشد.
- معرفی Courier توسط Store به‌تنهایی صلاحیت، فعال‌بودن یا مجوز انجام مأموریت ایجاد نمی‌کند.
- Orders مالک وضعیت تجاری سفارش، Stores مالک اطلاعات و اختیارهای فروشگاه و Logistics مالک Shipment، Mission، Assignment و شواهد حمل/Custody است.
- رسیدن پیک، تحویل فروشگاه و دریافت پیک سه واقعیت جدا هستند؛ تحویل نهایی نیز باید به دریافت‌کننده مجاز و Shipment مشخص متصل باشد.
- بازگشت فیزیکی کالا، دریافت فروشگاه، بازرسی و تصمیم موجودی/قابل‌فروش‌بودن مفاهیم جدا هستند. Logistics مالک stock نیست.
- حسابداری فروشگاه‌ها خارج از Courier Finance است. Courier Finance در صورت ورود به V1 زیرسیستم داخلی Logistics خواهد بود، نه وابستگی به Accounting فروشگاه.

مرجع معماری: [LOGISTICS V1 Modular Architecture](LOGISTICS_ARCHITECTURE.md).

## 2. تفسیر معماری و ساختار واقعی کد

تصمیم معماری V1 یک **Modular Monolith در Django app واحد `logistics`** است. نام‌هایی مانند Dispatch، Couriers، Tracking، Exceptions و Earnings در معماری، مرزهای مفهومی/ماژولی‌اند و به معنی الزام ایجاد Django app مستقل نیستند.

ساختار قابل مشاهده فعلی در مخزن:
- `logistics/shipments/`: مدل‌ها و سرویس‌های Shipment.
- `logistics/missions/`: Mission، Dispatch، Offer و Assignment.
- `logistics/pickup/`: Pickup و Custody.
- `logistics/integrations/`: اتصال Orders، Inbox، Consumer، Dispatch و Recovery.
- `logistics/operations/`: دسترسی/عضویت و عملیات مدیریتی/بازیابی.
- `logistics/eligibility/`: port و validation برای eligibility.
- `orders/`: Order/VendorOrder، Fulfillment Authorization و Outbox.
- `stores/`: اطلاعات فروشگاه، ساعات، مکان، تنظیمات تحویل، handover و return evidence.
- `geo/` و `common/`: قابلیت‌های مشترک مکانی/فاصله/مسیر و ابزارهای مشترک.

در درخت فعلی مخزن، Django appهای مستقلی با نام‌های `fleet`، `tracking`، `routing`، `notifications`، `support`، `payments` یا `inventory` دیده نشدند. این موضوع به‌خودی‌خود نقص نیست: برخی از این مسئولیت‌ها طبق معماری داخلی `logistics` یا سرویس مشترک/مالک خارجی هستند. بااین‌حال قابلیت‌های واقعی آن‌ها باید جداگانه اثبات شوند. به‌خصوص نباید وجود `geo/routing.py` را معادل GPS ingestion، نقشه زنده یا road-routing عملیاتی تلقی کرد.

## 3. وضعیت ماژول‌ها و قابلیت‌های V1

وضعیت‌ها:
- **پیاده‌سازی شده؛ CI متمرکز تأیید:** کد و آزمون مشخص در سوابق CI موجود است؛ این برچسب Full Suite یا Production approval نیست.
- **کد پایه موجود؛ تکمیل/اثبات باز:** بخشی از کد یا مدل/سرویس موجود است، اما جریان کامل، اتصال واقعی یا proof پذیرش هنوز اثبات نشده است.
- **شروع‌نشده در ساختار فعلی:** package/مدل/سرویس مشخص برای قابلیت در درخت فعلی دیده نمی‌شود؛ ممکن است قرارداد/سند طراحی وجود داشته باشد.
- **وابسته/مسدود:** تکمیل به تصمیم یا قابلیت مالک دیگر، provider یا شواهد محیط واقعی وابسته است.
- **نیازمند ممیزی دقیق:** از شواهد سطح مخزن برای اعلام تکمیل یا نقص قطعی کافی نیست.

| حوزه V1 | وضعیت ممیزی | شواهد فعلی / کار باقی‌مانده |
|---|---|---|
| Shipment persistence و lifecycle پایه | کد پایه موجود؛ نیازمند ممیزی تکمیلی | `logistics/shipments` و تست‌های Shipment وجود دارند. باید همه انتقال‌های lifecycle، چند Shipment در یک Order، retry/reissue و نگاشت وضعیت Orders با proof انتهابه‌انتها تطبیق داده شوند. |
| Mission / Manifest / Offer / Assignment | کد پایه موجود؛ نیازمند ممیزی تکمیلی | `logistics/missions` و تست‌های Mission/Dispatch/Assignment وجود دارند. اتصال eligibility واقعی پیک، Batch planning، تقسیم/واگذاری مجدد و سناریوهای عملیاتی کامل باید اثبات شوند. |
| Orders → Logistics fulfillment | پیاده‌سازی شده؛ CI متمرکز تأیید برای برش‌های مشخص | Authorization UUID، trusted read port، Inbox، Consumer، revocation guard و Recovery در رودمپ ثبت شده‌اند. پوشش کامل همه تغییرات Orders و تمام OPها هنوز تأیید نشده است. |
| Outbox / Inbox / Worker / Retry / Lease | پیاده‌سازی شده؛ CI متمرکز تأیید | Outbox، dispatch، one-shot worker، retry/quarantine، lease/token، رقابت workerها، SIGTERM و SIGKILL/reclaim در برش‌های محدود CI بررسی شده‌اند. Publisher/transport، سیاست زمان‌بندی نهایی، بار واقعی، alerting و استقرار هنوز Gate جدا دارند. |
| Pickup / Handover / Custody | کد پایه موجود؛ چند مسیر CI تأیید، پذیرش کامل نیازمند ممیزی | `logistics/pickup` و Stores handover evidence وجود دارند؛ مسیرهای دوطرفه و Recovery چند Shipment ثبت شده‌اند. تست کامل همه حالات فیزیکی، GPS exception، اختلاف شواهد و عملیات میدانی لازم است. |
| Delivery to recipient / OTP / representative | سیاست منطقی LOG-784 تأیید؛ implementation OPEN | final-delivery challenge یک‌بارمصرف و Shipment/purpose-bound؛ tracking OTP در صورت نیاز purpose جدا؛ Guest مجاز؛ delegate فقط با grant قابل‌اثبات. V1 فقط PinMarket-managed Courier operation طبق LOG-599 است. Identity/OTP و Notification source، grant issuer، پارامترهای امنیتی، DeliveryProof و Orders completion guard بازند. |
| Courier profile / recruitment / eligibility / vehicle | کد پایه/وابستگی باز | `logistics/eligibility` وجود دارد، اما package مستقل Couriers/Fleet در ساختار فعلی دیده نمی‌شود. منبع هویت، مدارک، پذیرش/تعلیق، وضعیت آنلاین، وسیله، ظرفیت و eligibility مأموریت باید به source واقعی متصل و اثبات شوند. |
| Store-nominated courier | وابسته/باز | Stores nomination و قرارداد اختیار/تأیید وجود دارند؛ مرز معرفی Store با تأیید و eligibility تحت کنترل Logistics و مسیر revoke/تغییر باید با source و تست بین‌دامنه‌ای بسته شود. |
| GPS ingestion / live tracking / location privacy | وابسته/باز | کد Geo و اسناد سیاستی وجود دارند؛ GPS sample ingestion، sequence/idempotency، offline buffer، stale-state، retention/deletion، access matrix و UI زنده در ساختار فعلی اثبات نشده‌اند. |
| Road routing / ETA / multi-stop planning | وابسته/باز | ابزارهای فاصله/route پایه وجود دارند؛ provider جاده‌ای، route matrix، traffic/ETA، fallback، کیفیت داده و برنامه‌ریزی چندفروشگاهی انتخاب و اعتبارسنجی نشده‌اند. Haversine جایگزین road distance نیست. |
| Customer/store/courier tracking UI | شروع‌نشده یا نیازمند ممیزی UI | درخت فعلی اپ Logistics، package مستقل tracking یا UI کامل مشتری/پیک را نشان نمی‌دهد. باید صفحات/endpointهای واقعی، دسترسی‌ها، وضعیت‌های stale و نمایش چند پیک/چند Shipment بررسی و تکمیل شوند. |
| Delivery failure / exception / retry / cancellation | کد پایه/نیازمند تکمیل | برخی guardها و recoveryها موجودند؛ exception case، تعداد تلاش، هزینه/مجوز، no-answer/no-show، عدم تحویل و پایان مسئولیت باید در جریان کامل و UI/ops اثبات شوند. |
| Returns / Store receipt / inspection / stock disposition | وابسته/باز | قرارداد مرز مالکیت وجود دارد و Stores return evidence شروع شده است. Logistics نباید stock را تغییر دهد. دریافت فروشگاه، اختلاف مقدار، بازرسی، stock acknowledgement و Orders refund هنوز proof بین‌دامنه‌ای لازم دارند. |
| Courier Finance / earnings / ledger / withdrawals / payout | شروع‌نشده در کد Logistics فعلی؛ سیاست/طراحی موجود | اسناد earning/ledger/withdrawal وجود دارند؛ در ساختار فعلی package اجرایی `earnings` یا `ledger` مشاهده نشد. تصمیم‌های نرخ، eligibility، currency، payout rail، maker-checker و reconciliation باید قبل از کدنویسی V1 تعیین شوند. |
| Notifications | وابسته/باز | app یا provider اعلان در مخزن فعلی دیده نشد. Logistics باید فقط semantic event تولید کند؛ مالک واقعی، کانال، receipt، retry، dedupe و sandbox باید تعیین شوند. |
| Support / incident handling | وابسته/باز یا خارج از مالکیت Logistics | app پشتیبانی در مخزن فعلی دیده نشد. مالک ticket و راه ارجاع باید مشخص شود؛ Logistics فقط context مأموریت/Shipment را ارائه کند. |
| Operations / admin / audit / recovery | کد پایه موجود؛ نیازمند اثبات عملیاتی | `logistics/operations` و recovery audit وجود دارند؛ نقش‌ها، تفکیک وظایف، runbook، audit retention، گزارش صف و مسیر reconciliation انسانی باید در محیط عملیاتی آزموده شوند. |
| Linux / systemd deployment | مستندات آماده؛ استقرار تأیید نشده | service/timer نمونه و runbook وجود دارند. Lease، batch size، TimeoutStartSec/TimeoutStopSec، cadence، host verification و تست reboot/overlap هنوز بازند. هیچ Production activation ادعا نمی‌شود. |
| Security / privacy / retention | نیازمند ممیزی و proof تکمیلی | اسناد threat/security وجود دارند؛ مجوزها، دسترسی چندمستاجری، recipient scope، location retention، secret management، rate limits و audit tamper controls باید با کد و تست تطبیق داده شوند. |
| End-to-end V1 acceptance / pilot | شروع‌نشده به‌عنوان Gate نهایی | هنوز گزارش قبولی یک سناریوی کامل از ثبت سفارش تا تحویل/استثنا/بازگشت روی محیط یکپارچه و پایلوت واقعی در این ممیزی احراز نشده است. |

## 4. شواهد تست و CI که فعلاً می‌توان به آن‌ها استناد کرد

- **GitHub Actions Run #144** — [46907892309](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46907892309): موفق برای workflow متمرکز Orders/Shipment با PostGIS؛ شامل بررسی Django، migration consistency و مجموعه انتخاب‌شده تست‌های Orders/Shipment. این Run شواهد تست SIGKILL، rollback تراکنش و reclaim شدن Lease پس از expiry در برش مربوط است.
- **GitHub Actions Run #108** — [46858691030](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46858691030): 125 تست انتخاب‌شده Orders/Stores/Logistics، اعمال Migration مربوط به Recovery evidence manifest و بررسی‌های Django/migration موفق شدند.
- **Run #144 و #108 Full Suite نیستند.** هیچ‌کدام به‌تنهایی تکمیل همه قابلیت‌های V1 یا آمادگی Production را ثابت نمی‌کنند.
- وجود تست‌های واحد/ماژولی در `logistics/tests`، `orders/tests.py` و `stores/tests.py` درخت فایل را ثابت می‌کند؛ نتیجه موفق آخرین اجرای آن‌ها باید از CI مربوط به همان commit و scope خوانده شود.
- ماتریس عملیاتی قدیمی OP-01..OP-35 در سند proof هنوز عبارت NOT EXECUTED دارد. این وضعیت تاریخی/گسترده را نباید بدون reconciliation با برش‌های اجرایی جدید، به معنی نبود هرگونه تست جدید تفسیر کرد؛ از طرف دیگر، Runهای اخیر نیز مجوز علامت‌زدن همه OPها به PASS نیستند. لازم است mapping هر برش جدید به proof IDهای موجود تکمیل شود.

## 5. کارهای باقی‌مانده به ترتیب وابستگی

### Gate A — تثبیت مبنای ممیزی و traceability
1. تطبیق Document Control Index و وضعیت تمام اسناد با Roadmap تا LOG-770.
2. نگاشت تست‌ها و CIهای جدید به proof IDهای موجود؛ بدون ساخت شناسه‌های موازی و بدون ادعای PASS کلی.
3. بازبینی دقیق کد/endpointها و تست‌های فعلی Shipment، Mission، Assignment، Pickup و Recovery برای تعیین شکاف‌های واقعی.
4. ثبت تصمیم‌های مالک باز و وابستگی‌های بین Orders، Stores، Accounts/Identity، Geo و Platform.

### Gate B — تکمیل جریان اصلی سفارش تا تحویل
1. بستن source contract و idempotency تولید Shipment برای هر VendorOrder و mapping وضعیت‌های Orders.
2. اتصال readiness، زمان آماده‌سازی، ساعات کاری و handover فروشگاه به source واقعی Stores/Orders.
3. تکمیل eligibility واقعی پیک و وسیله، nomination فروشگاه، وضعیت دسترسی/ظرفیت و revalidation هنگام پذیرش.
4. تکمیل Mission/Batch planning و assignment/reassignment با قیود چندفروشگاهی و زمان انتظار مشتری.
5. تکمیل سه‌مرحله‌ای Pickup و انتقال Custody و تمام race/replay/conflict cases.
6. تکمیل Recipient identity، OTP، نماینده مجاز و proof تحویل نهایی Shipment.
7. تکمیل failed delivery، no-show، cancellation cutoff، retry و recovery بدون جعل وضعیت فیزیکی.

### Gate C — Geo، Routing و تجربه رهگیری
1. تعیین owner و provider موقعیت/نقشه/road routing و دسترسی sandbox یا محیط آزمایشی.
2. طراحی و اجرای GPS ingestion، ordering/idempotency، accuracy/stale rules، offline buffering و privacy/retention.
3. اجرای route/ETA معتبر و fallback صریح؛ ممنوعیت نمایش ETA قطعی با داده نامعتبر.
4. تکمیل API و UIهای لازم برای Store، Courier، Buyer و Recipient با دسترسی محدود به سفارش مربوط.
5. آزمون مسیر تک‌فروشگاهی، چندفروشگاهی، یک پیک و چند پیک، توقف، لغو و قطع ارتباط.

### Gate D — استثناها، برگشت و امور عملیاتی
1. تکمیل return authorization، pickup/return custody، Store receipt و discrepancy.
2. بستن integration با Stores/Product برای inspection و stock disposition acknowledgement؛ بدون mutation مستقیم از Logistics.
3. تکمیل عملیات مدیریتی، audit، queue visibility، alerting، reconciliation و runbook.
4. تصمیم‌گیری صریح درباره اینکه Courier Finance در V1 launch scope است یا بعد از تحویل اولیه؛ اگر در V1 است، policy و source تصمیم‌ها را freeze و سپس ledger/payout را پیاده‌سازی کنید.
5. تعیین owner واقعی Notifications و Support؛ اگر سرویس در V1 در دسترس نیست، رفتار fallback و معیارهای launch باید صریح باشند.

### Gate E — استقرار و پذیرش
1. تعیین بودجه‌های اندازه‌گیری‌شده per-event و whole-batch؛ تصویب Lease، TimeoutStopSec، TimeoutStartSec، batch size و cadence.
2. رندر و اجرای `systemd-analyze verify` روی توزیع Linux هدف؛ تست SIGTERM، forced termination، lease recovery، overlap، reboot و missed run در staging.
3. تکمیل تست‌های امنیتی، مجوز، privacy، migration/rollback و performance متناسب با بار مورد انتظار.
4. اجرای مجموعه تست‌های متمرکز هر تغییر و Full Suite در نقاط پذیرش تعیین‌شده؛ ثبت commit و run ID.
5. اجرای pilot کنترل‌شده با فروشگاه/پیک/گیرنده واقعی، runbook پشتیبانی و معیارهای توقف/rollback.
6. اعلام V1 complete فقط پس از عبور تمام معیارهای پذیرش و رفع blockerهای P0.

## 6. معیار عینی پایان V1

V1 فقط وقتی «کامل» اعلام می‌شود که تمام موارد زیر شواهد قابل ارجاع داشته باشند:

- [ ] هر VendorOrder واجد شرایط دقیقاً یک Shipment canonical و idempotent ایجاد کند؛ stale/duplicate/conflicting authorization fail-closed باشد.
- [ ] آماده‌سازی و ساعات کاری از source معتبر خوانده شوند و تغییر/لغو در مرز زمانی درست reconcile شود.
- [ ] انتخاب Courier مطابق سیاست تک‌فروشگاهی/چندفروشگاهی و eligibility واقعی انجام شود.
- [ ] پذیرش هم‌زمان پیشنهادها حداکثر یک Assignment معتبر ایجاد کند؛ رد/timeout/retry امن باشد.
- [ ] pickup سه‌طرفه، Custody و revocation/recovery بدون حذف یا جعل شواهد عمل کنند.
- [ ] هر Shipment تحویل مستقل به Recipient مجاز با proof و OTP یک‌بارمصرف داشته باشد.
- [ ] شکست تحویل، لغو، retry، بازگشت و reconciliation وضعیت UNKNOWN را درست مدیریت کنند.
- [ ] هیچ stock، Order commercial status یا حسابداری فروشگاه از مالکیت Logistics تغییر نکند.
- [ ] Tracking/ETA فقط با داده معتبر و در scope مجاز نمایش داده شود؛ قطع GPS/شبکه به وضعیت stale/unknown صادقانه تبدیل شود.
- [ ] Notifications/Support و سایر providerهای لازم یا به owner واقعی متصل باشند یا با تصمیم صریح خارج از launch scope قرار گیرند.
- [ ] دسترسی‌ها، audit، retention، alerting و عملیات بازیابی آزمون و مستند شوند.
- [ ] Migration، focused tests، Full Suite در gateهای لازم و تست‌های staging/pilot موفق باشند.
- [ ] systemd و worker روی Linux هدف verify و در staging از نظر restart/recovery/overlap/reboot آزموده شوند.
- [ ] هیچ P0 blocker، تصمیم مالک باز یا وابستگی حیاتی بدون disposition باقی نماند.

## 7. برآورد پیشرفت و زمان پایان

در این ممیزی درصد پیشرفت یا تاریخ پایان اعلام نمی‌شود. وزن قابلیت‌ها، معیار قبولی هرکدام، حجم UI/API باقیمانده، وضعیت واقعی providerها و owner responseها هنوز به‌اندازه کافی اندازه‌گیری نشده‌اند. هر درصد یا زمان عددی در این نقطه حدس خواهد بود.

پس از Gate A، می‌توان برای هر work package حجم باقی‌مانده، وابستگی، ریسک و برآورد زمان ارائه کرد. برآورد باید جداگانه برای «تکمیل کد V1»، «تکمیل تست و امنیت» و «آمادگی پایلوت/Production» گزارش شود.

## 8. قواعد ادامه کار

- کار در مخزن `reza-7367/LOGISTICS` و شاخه `main` ادامه می‌یابد، مگر آنکه برای یک برش نیاز به branch/PR مشخص باشد.
- Orders و Stores در همین مخزن و در مالکیت دامنه خودشان باقی می‌مانند؛ تغییر آن‌ها فقط برای قراردادهای موردنیاز و با حفظ مرز مالکیت انجام می‌شود.
- Catalog، Accounting و Inventory به‌عنوان پروژه‌های مستقل یا خارج از محدوده Logistics وارد این ممیزی نمی‌شوند؛ اگر مرز مشترکی لازم باشد فقط قرارداد و مالکیت آن ثبت می‌شود.
- برای تغییر کوچک، فقط تست‌های مرتبط اجرا می‌شود؛ Full Suite در نقاط پذیرش مناسب و نه برای هر تغییر جزئی اجرا خواهد شد.
- CI موفق فقط برای commit و scope مشخص ادعا می‌شود.
- اعداد عملیاتی، providerها، policyهای مالی یا تصمیم‌های تجاری بدون شواهد و تأیید مالک ساخته نمی‌شوند.
- هیچ Worker/Timer/Publisher عملیاتی در Production فعال تلقی نمی‌شود تا Gate استقرار جداگانه بسته شود.

## 9. منابع مرجع

- [LOGISTICS V1 Modular Architecture](LOGISTICS_ARCHITECTURE.md)
- [LOGISTICS Roadmap](LOGISTICS_ROADMAP.md)
- [LOGISTICS Decision Log](LOGISTICS_DECISION_LOG.md)
- [Repository Document Control Index](LOGISTICS_REPOSITORY_DOCUMENT_CONTROL_INDEX.md)
- [Implementation Entry Criteria](LOGISTICS_IMPLEMENTATION_ENTRY_CRITERIA.md)
- [Cross-Domain Operational Proof Matrix](LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md)
- [Cross-App Review Register](LOGISTICS_V1_CROSS_APP_REVIEW_REGISTER.md)
- [Geo/Routing Source Audit](LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md)
- [Courier Finance Concept](LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md)
- [Return / Stock Disposition Contract](LOGISTICS_V1_RETURN_STOCK_DISPOSITION_CONTRACT.md)
- [Systemd Deployment Contract](معماری/platform/SYSTEMD_SCHEDULER_DEPLOYMENT_CONTRACT.md)
- [Systemd Worker Operations Runbook](معماری/platform/SYSTEMD_WORKER_OPERATIONS_RUNBOOK.md)

---
**آخرین به‌روزرسانی:** 2026-12-03 — LOG-812؛ آخرین code/test slice LOG-811 است. Orders/Shipment #170 موفق و Logistics #98 در آخرین بررسی در حال اجرا بود. LOG-812 source audit است و کد جدیدی ندارد.


## 9. Gate A — نگاشت اصلاح‌شده بر مبنای سناریوهای canonical (LOG-772، 2026-12-02)

**اصلاح مهم:** نگاشت قبلی LOG-771 در بعضی موارد شناسه OP را با مفهوم دیگری تطبیق داده بود؛ برای نمونه Shipment idempotency به OP-01 نسبت داده شده بود، درحالی‌که در جدول سناریوهای عملیاتی §3 ماتریس، OP-01 سناریوی replay یک VendorOrder و OP-02 سناریوی رد VendorOrder غیرمجاز است. این نگاشت قبلی superseded است. جدول زیر از سناریوهای §3 و cross-referenceهای Session 03.21 استفاده می‌کند. هیچ‌یک از ردیف‌ها به معنی PASS یا اجرای کامل OP نیست.

| شناسه proof | source و تست‌های قابل ردیابی | وضعیت شواهد | نتیجه پذیرش |
|---|---|---|---|
| OP-01 | `logistics/shipments/services.py`; `logistics/tests/test_shipments.py`: `test_creates_shipment_with_pinned_source_facts`, `test_identical_replay_returns_existing_shipment`, `test_changed_snapshot_for_same_generation_is_rejected` | پایهٔ idempotency و replay متوالی موجود؛ تست رقابت هم‌زمان ایجاد Shipment در این فایل دیده نشد | جزئی؛ OPEN |
| OP-02 | `orders/tests.py`: `test_authorization_requires_payment_and_processing_state`, `test_explicit_authorization_pins_recipient_store_items_and_delivery_facts`; `logistics/tests/test_dispatch.py`: `test_incomplete_or_ineligible_snapshot_is_rejected`, `test_unconfigured_eligibility_source_fails_closed` | بخشی از رد سفارش غیرمجاز و snapshot ناقص پوشش دارد؛ تمام حالات cancelled/missing facts و انتساب authority کامل احراز نشده | جزئی؛ OPEN |
| OP-03 | بررسی‌شده: `orders/tests.py`, `stores/tests.py`, `logistics/tests/test_shipments.py` | تست مستقیم برای استقلال readiness و تولید Shipment جداگانه برای A/C درحالی‌که B pending است، در این بررسی پیدا نشد | OPEN؛ شکاف اثبات |
| OP-04 | `orders/tests.py`: `test_outbox_claim_preserves_lifecycle_order_until_predecessor_is_published`, `test_orders_inbox_consumer_rejects_stale_activation_after_revocation`, quarantine برای duplicate logical transition | ordering و stale activation بخشی از سناریو را پوشش می‌دهند؛ تمام permutationهای READY/PROCESSING/cancel و revision هنوز اثبات نشده | جزئی؛ OPEN |
| OP-05 | `orders/tests.py`: `FulfillmentOperatingHoursSnapshotTests`; `stores/tests.py`: `TwoShiftTests` | revision snapshot و بخشی از رفتار ساعت/شیفت تست دارد؛ DST، تعطیلی استثنایی و تغییرات زمان‌مند در کل commitment هنوز کامل نیست | جزئی؛ OPEN |
| OP-06 | `logistics/tests/test_pickup.py`: `test_arrival_without_receipt_requires_reconciliation`; `orders/tests.py`: guardهای عدم ship بدون handover/Custody | شواهدی وجود دارد که readiness/arrival به‌تنهایی Custody نیست؛ تمام مسیرهای readiness و earning پوشش کامل ندارند | جزئی؛ OPEN |
| OP-07 | `logistics/tests/test_pickup.py`: `test_arrival_without_receipt_requires_reconciliation`, `test_courier_statement_alone_cannot_close_revoked_pickup` | دو assertion از سه assertion به‌عنوان Pickup کامل پذیرفته نمی‌شود؛ ماتریس همه حالت‌های دو از سه کامل نیست | جزئی؛ OPEN |
| OP-08 | `logistics/tests/test_pickup.py`: `test_receipt_requires_exact_store_handover_and_creates_one_custody`, `test_bilateral_handover_and_courier_receipt_recovery_creates_custody` | اتصال arrival/handover/receipt و Custody برای مسیرهای مشخص تست دارد؛ تمام actor/revision/concurrency حالات هنوز اثبات نشده | جزئی؛ OPEN |
| OP-09 | `logistics/tests/test_pickup.py`: `test_arrival_is_idempotent_and_binds_exact_assignment_shipment`; Orders handover generation/replay tests | replay و binding بخشی از عملیات پوشش دارد؛ conflicting payload و replay همه assertionها نیازمند تکمیل trace هستند | جزئی؛ OPEN |
| OP-10 | `logistics/tests/test_dispatch.py`: `test_concurrent_couriers_have_exactly_one_winner`, `test_acceptance_creates_one_whole_manifest_assignment_and_withdraws_competing_offers` | تست concurrency مستقیم موجود؛ CI run دقیقِ اجرای همین تست و oracle کامل OP هنوز به‌طور مستقل متصل نشده | تست موجود؛ پذیرش باز |
| OP-11 | `logistics/tests/test_missions.py`: `test_prepared_mission_seals_ordered_multi_shipment_manifest`, `test_manifest_revision_and_items_immutable`, `test_conflicting_replay_rejected` | Manifest مرتب/sealed و عدم تغییر scope تست دارد؛ همه acceptance-time concurrency حالات هنوز جداگانه اثبات نشده | جزئی؛ OPEN |
| OP-12 | `logistics/tests/test_assignment_closure.py` بررسی شد | تست‌های closure چند Shipment وجود دارند، اما reassignment فقط برای B با حفظ A/C روی Assignment قبلی و حفظ pin اولیه مستقیماً اثبات نشده | OPEN؛ شکاف اثبات |
| OP-13 | `logistics/tests/test_assignment_closure.py`: `test_pre_pickup_revocation_recovery_closes_assignment_and_audits`, `test_pre_pickup_recovery_refuses_any_recorded_pickup_arrival` | closure قبل از Pickup و recovery audit تست دارد؛ ایجاد Mission بعدی و حفظ کامل lineage/policy pin در این سناریو اثبات نشده | جزئی؛ OPEN |
| OP-14 | LOG-806 regression در `logistics/tests/test_courier_custody_handoff.py`; `orders/models.py` و `orders/tests.py` در LOG-812 بازبینی شد | حفظ Custody در برابر Assignment پیک جدید اکنون تست شده؛ اما Orders هنوز shipped→completed را بدون Shipment-scoped DeliveryProof و Recipient/delegate authorization می‌پذیرد | PARTIAL / OPEN؛ final-delivery guard غایب |
| OP-15..OP-19 | Courier-to-Courier Custody handoff implementation and focused proof slices exist, including LOG-773..LOG-782 | bilateral handoff, per-Shipment isolation, idempotency, append-only application guards, completion/Transfer guards and PostgreSQL database guards have focused evidence; broader stress/soak, Operations reconciliation authority/evidence/maker-checker design and remaining review gaps are open | PARTIAL / OPEN; LOG-782 is CI VERIFIED ON DESCENDANT REVISIONS, not exact-head |
| OP-20..OP-24 | LOG-783/812: در tree فعلی DeliveryProof model/service/API و OTP challenge پیدا نشد | final proof، Custody-bound Recipient challenge، replay و earning isolation وجود ندارد؛ shipped→completed guard نیز غایب است. Identity/OTP و Notification source qualification prerequisite است | OPEN؛ implementation/source-gated |
| OP-25 | `orders/tests.py`: pre-dispatch cancellation tests؛ guardهای cancellation/revocation؛ `logistics/tests/test_pickup.py` bilateral NO_HANDOVER recovery | guardهای محدود پیش از Custody و recovery evidence وجود دارد؛ terminal revision-bound NO_HANDOVER برای exact attempt و stock-owner acknowledgement کامل اثبات نشده | جزئی؛ OPEN |
| OP-26 | `orders/tests.py`: `test_cancellation_after_store_handover_is_rejected_without_restoring_stock`, `test_shipped_order_cannot_be_cancelled_or_restore_stock` | ممنوعیت لغو ساده پس از handover/shipped و عدم restoration مستقیم تست دارد؛ exception/return workflow کامل و حفظ Custody تا disposition اثبات نشده | جزئی؛ OPEN |
| OP-27..OP-29 | در tree بررسی‌شده Logistics Return transport/Store receipt/inspection/stock disposition flow و تست end-to-end متناظر پیدا نشد | دریافت فیزیکی، inspection، stock-owner disposition و idempotent acknowledgement باز است؛ Logistics نباید stock را تغییر دهد | OPEN؛ owner-dependent |
| OP-30 | Notification provider/service integration و تست تحویل پیام در tree بررسی‌شده پیدا نشد | semantic event/provider receipt/retry/delivery UNKNOWN اثبات نشده؛ نباید sender موازی در Logistics ساخته شود | OPEN؛ owner/provider-dependent |
| OP-31 | Support integration در tree بررسی‌شده پیدا نشد | طبق تصمیم V1، Support deferred/P1 است؛ ticket id یا acknowledgement نباید جعل شود | DEFERRED؛ نه PASS |
| OP-32 | `geo/` primitives بررسی شد؛ tracking/GPS session ingestion و تست freshness/sequence در tree پیدا نشد | مختصات/Geo primitive به معنی GPS live tracking نیست؛ stale/late/duplicate mission-scoped visibility اثبات نشده | OPEN؛ feature-gated |
| OP-33 | `geo/routing.py` primitive و بررسی routing انجام شد | straight-line/Haversine به معنی road routing نیست؛ provider road network/ETA/failure semantics اثبات نشده | OPEN؛ feature-gated |
| OP-34 | `orders/tests.py`, Logistics Inbox/Consumer/Recovery و Runs #121/#126/#129/#144 | retry/lease/rollback و durable reconciliation در سناریوهای transport منتخب پوشش دارند؛ تمام external timeout-after-acceptance و owner acknowledgementها اثبات نشده | جزئی؛ OPEN |
| OP-35 | Recipient/Identity grant source و test suite متناظر در tree بررسی‌شده پیدا نشد | grant issuer/authority/scope/purpose/expiry/revocation/consumption اثبات نشده؛ OTP/phone possession جایگزین grant نیست | OPEN؛ owner/provider-dependent |

### 9.1 شواهد CI و محدودیت هرکدام

- Run #108 — 46858691030: 125 تست انتخاب‌شده Orders/Stores/Logistics و بررسی migration/Django؛ شواهد متمرکز cross-domain، نه Full Suite.
- Run #121 — 46891729062: 136 تست انتخاب‌شده؛ rollback اتمیک Inbox receipt و Outbox acknowledgement هنگام خطای transient و retry/reclaim همان event.
- Run #124 — 46892658530: 136 تست انتخاب‌شده؛ claim هر event بلافاصله پیش از dispatch.
- Run #126 — 46893988093: 136 تست انتخاب‌شده؛ ثبت پایدار RECONCILIATION_REQUIRED و acknowledgement انتقال Outbox.
- Run #129 — 46895162847: 138 تست انتخاب‌شده؛ انقضای lease فوراً مالکیت token را باطل می‌کند و تراکنش dispatch rollback می‌شود.
- Run #132 — 46896539810: 139 تست انتخاب‌شده؛ رقابت دو connection مستقل PostgreSQL برای claim یک event.
- Run #134 — 46897363795: 140 تست انتخاب‌شده؛ worker با token منقضی‌شده event را quarantine نمی‌کند.
- Run #136 — 46898666312: 141 تست انتخاب‌شده؛ dispatch هم‌زمان با token یکسان حداکثر یک اثر domain commit می‌کند.
- Run #144 — 46907892309: workflow متمرکز Orders/Shipment با PostGIS؛ Django system check، migration consistency و تست SIGKILL child-process connection isolation/rollback/reclaim.

این Runها روی commitهای متفاوت اجرا شده‌اند و هرکدام فقط test selection همان workflow را تأیید می‌کنند. Run #144 روی 0816aa81cb14df9da0b618edd7bb4ba383ad277d اجرا شده است. Full Suite، load test، multi-host production validation، systemd host validation و pilot acceptance انجام‌شده تلقی نمی‌شوند.

### 9.2 نتیجه Gate A تا این نقطه

- مرجع خلاصه ریشه مخزن به‌روزرسانی شد و HEAD/implementation baseline از هم تفکیک شدند.
- Document Control Index از snapshot قدیمی LOG-755 به مرجع جاری LOG-770/LOG-771 هدایت شد؛ بخش‌های قدیمی به‌عنوان snapshot تاریخی علامت خوردند.
- Canonical Proof Traceability Index overlay جاری دریافت کرد؛ هیچ OP یا شناسه proof حذف، تغییرنام یا PASS نشد.
- source anchorهای Shipment، Mission/Assignment، Pickup/Custody و Outbox مرور شدند.
- **Gate A از نظر شواهد مالک/منبع/محیط بسته نشده است.** این crosswalk صرفاً وضعیت کد و تست موجود را روشن می‌کند و جایگزین evidence bundle مالکان نیست.
- طبق Session 04.26، گام بعدی تکرار ممیزی عمومی یا ساخت register جدید نیست؛ Step A یعنی دریافت یک evidence bundle هماهنگ از Platform/Database/SRE و مالکان Orders/Stores/Identity/Notifications/Geo/Security/Privacy، سپس Step B adjudication یک‌باره با همان شناسه‌های موجود.
- ادامه کار مخزن فقط برای آیتم‌های بازِ متعلق به Logistics و پس از تغییر واقعی evidence مجاز است. اگر مدرک لازم متعلق به مالک بیرونی است، وابستگی دقیق ثبت و تا دریافت آن متوقف می‌شویم؛ تست‌های سبز قبلی بدون تغییر مرتبط دوباره اجرا نمی‌شوند.

### 9.3 کنترل‌های همچنان باز

- هیچ Full Suite اجرا نشده است.
- هیچ Publisher/Worker/Scheduler تولیدی فعال نشده است.
- مقادیر عددی lease، batch، TimeoutStartSec/TimeoutStopSec و cadence تصویب نشده‌اند؛ systemd روی host هدف validate نشده است.
- GPS/live tracking، road routing/ETA، recipient/OTP، delivery proof، returns/stock disposition، courier finance، notification/support و pilot end-to-end همچنان Gateهای مستقل دارند.


**یادداشت اصلاحی LOG-772:** تمام نگاشت‌های قدیمی OP در نسخه قبلی این سند superseded هستند؛ فقط جدول اصلاح‌شده بالا مرجع نگاشت کد/تست است. تعارض شناسه‌های جدول «Shared proof invariants» در ماتریس اصلی نیز در همان سند اصلاح شده تا OP ID فقط به سناریوی عملیاتی §3 اشاره کند.


## 10. Next bounded Logistics-owned implementation slice — LOG-773 (2026-12-02)

Historical baseline before LOG-773: OP-15..OP-19 was identified as a Logistics-owned gap. This statement is superseded by the LOG-773 implementation and the LOG-774/LOG-775 proof updates below.

A bounded physical-design proposal is now recorded at `LOGISTICS_COURIER_TO_COURIER_CUSTODY_HANDOFF_PHYSICAL_DESIGN.md` and in LOG-773. Its core rule is that the old holder remains recognized until exact bilateral release and receipt assertions reconcile for the same Shipment and handoff. One-sided evidence stays pending; conflict/UNKNOWN stays under review; batch outcomes remain Shipment-specific.

Historical pre-implementation gate: the Product Owner subsequently approved the accepted non-terminal MissionAssignment with exact Shipment membership rule, implemented under LOG-773. OP-18 policy was separately owner-approved on 2026-12-02; only its manual Operations reconciliation implementation remains unimplemented/unqualified.

**Current result:** design draft committed only. No model, migration, API, service, test, or runtime behavior changed; no tests/CI were run. Once the receiver-authority rule and physical constraints are approved, proceed with the bounded Logistics-only implementation and focused PostgreSQL concurrency/replay tests. Do not rerun completed LOG-756/757 or Outbox worker suites without a relevant code change. Publisher/Worker/Scheduler production activation remains disabled.


## LOG-773 — Courier-to-Courier Custody handoff (2026-12-02)

**Implemented; focused Logistics CI verified.** The owner-approved receiving-Courier rule is now represented in Logistics models and services:
- Receiver requires an accepted non-terminal `MissionAssignment` and exact Shipment membership in its sealed manifest.
- The current holder alone can initiate and release; the named receiver alone can independently acknowledge receipt.
- A single unresolved handoff is allowed per Shipment. One-sided evidence leaves the prior holder current.
- Bilateral assertions create one immutable, sequence-linked `CourierCustodyTransfer`; the initial `ShipmentCustody` root remains unchanged.
- Focused tests cover normal bilateral transfer, one-sided non-transfer, replay, wrong-manifest receiver and actor mismatch.

Files: `logistics/pickup/handoff_models.py`, `logistics/pickup/handoff_services.py`, `logistics/pickup/lineage.py`, `logistics/migrations/0014_courier_custody_handoff.py`, `logistics/tests/test_courier_custody_handoff.py`. The Mission planning/acceptance guard now permits a next-leg Assignment only when existing active Assignments are already in the immutable Custody lineage; only one additional accepted Assignment outside that lineage is allowed at a time.

**Verification evidence:** Logistics Validation run #74 (`46927264572`) passed all 99 `logistics.tests` tests on PostgreSQL 18/PostGIS, Django checks and `makemigrations --check --dry-run`. Independent-connection tests proved competing initiation creates at most one unresolved attempt and concurrent bilateral assertions create exactly one transfer. Orders Logistics Focused Validation run #148 (`46927264482`) also passed. **Still open:** broader stress/soak testing and race proof for more complex multi-Shipment manifest contention; this is not production qualification. OP-18 policy is now owner-approved; its manual Operations reconciliation path remains unimplemented/unqualified. This implementation is not production approval.


## LOG-774 — Per-Shipment batch handoff isolation regression (2026-12-02)

A focused two-Shipment regression now verifies independent handoff records and partial completion: one Shipment completes its bilateral handoff while the second has only a release assertion and remains in PENDING with its prior Courier still recognized. This adds a direct test anchor for the OP-19 partial-batch invariant. It does not introduce a batch-level Custody transition and does not mark OP-19 PASS.

**CI status:** GitHub Actions Logistics Validation run #75 (`46928994931`) completed successfully on commit `a05696b3aae01ff9d1eeb08ed4f6b933b797b3e8`; Django configuration, migration consistency and the Logistics test job passed, including the focused OP-19 partial-batch regression. This verifies the selected Logistics test job on that code commit; it is not Full Suite or production qualification. Broader stress/soak and high-contention multi-Shipment workload remain open. OP-18 policy is now owner-approved (2026-12-02), but its exceptional manual reconciliation path is not implemented or qualified.


## OP-18 owner decision — approved policy (2026-12-02)

The Product Owner approved the emergency one-sided Courier-to-Courier Custody reconciliation policy recorded in `LOGISTICS_DECISION_LOG.md`.

- Bilateral, matching release and receipt assertions remain the only normal path to a final Courier-to-Courier transfer.
- A one-sided assertion leaves the prior recognized Courier as canonical holder; timeout, GPS, Assignment acceptance or Operations request cannot transfer Custody.
- Conflicting/incomplete evidence remains under review. An authorized Operations role may exceptionally reconcile only after reviewing independent evidence and recording a reason and audit trail.
- The manual path is **policy-approved but not implemented/qualified**. Before activation, its authority source, evidence standard, immutable audit record, separation of duties and API/UI guards must be designed and tested. Until then, fail closed and retain the prior holder.

**Status:** OP-18 policy decision APPROVED; implementation/evidence NOT VERIFIED; OP-18 is not PASS. This approval does not close OP-15..OP-19 and does not block the independent OP-19 work. No test/CI execution is claimed for this documentation-only update.


## LOG-775 — OP-19 deferred-member completion regression (2026-12-02)

The two-Shipment regression now continues beyond the partial state: after Shipment A has completed and Shipment B is still pending with only a release assertion, the exact receiving Courier for B records receipt and B completes independently. Assertions verify each Shipment retains exactly one transfer, B's sequence-1 predecessor is its own immutable root Custody, B's receiver is correct, and the handoff becomes COMPLETED. This proves resumability after partial batch progress without a batch-level Custody mutation.

**Status:** IMPLEMENTED — CI PENDING. Code/test commit: `9add26ffce88b80a35cce6e1f7f2b60dcaf43be9`. Run #75 verified the preceding LOG-774 test revision, not this extension; no new CI pass is claimed. Next: obtain focused PostgreSQL validation for this exact commit. The canonical OP-19 oracle requires independent per-Shipment outcomes, not simultaneous execution across Shipments; because there is no batch-level API/transaction, do not add a synthetic cross-Shipment race test. Revisit only if a real batch orchestrator is introduced. Do not run Full Suite by default. OP-18 policy is owner-approved; its manual Operations path remains unimplemented and unqualified.


## LOG-776 — Assertion idempotency conflict coverage (2026-12-02)

**Implemented — CI pending.** The focused handoff test now reuses one assertion idempotency key across two different assertion kinds (RELEASE then RECEIPT), expects the second request to be rejected, and verifies that the original assertion, PENDING handoff and prior Custody holder remain unchanged. It then retries the valid RECEIPT with a fresh key and proves the normal bilateral transfer can complete.

Code/test commit: `5ec51826d59e8e58e70524639042c7697804dbbc`. The Logistics Validation workflow is configured for pushes affecting `logistics/**`, including this test path, but no successful run for this exact commit has been verified yet. Run #75 belongs to an earlier revision.

Review note: the defensive same-kind conflicting-assertion branch in the service cannot be reached through supported writes because the model/database unique constraint, actor binding and deterministic digest jointly prevent it. No production-code change is warranted for that unreachable branch; if manual repair/import capability is later introduced, review persistence must be handled as a separately designed transaction boundary.

**Remaining:** verify focused PostgreSQL CI on the exact commit; keep OP-15..OP-19 partial/open until their remaining source, integration, Operations and stress evidence is actually established. No Full Suite.


### LOG-776 — verification completed (2026-12-02)

**DONE + CI VERIFIED.** Exact code/test commit: `5ec51826d59e8e58e70524639042c7697804dbbc`.
- Logistics Validation run #77 (`46934231113`): **101/101 Logistics tests passed**, Django configuration and migration consistency checks passed, PostgreSQL 18.6/PostGIS.
- Orders Logistics Focused Validation run #151 (`46934231116`): **144/144 focused integration tests passed**, including Orders/Stores/Shipment integration, PostgreSQL 18.6/PostGIS.

These are the selected focused workflows only; no Full Suite or Production readiness is claimed. LOG-775 and LOG-776 are now CI-verified on this commit. OP-15..OP-19 remains PARTIAL/OPEN because broader stress/soak and Operations reconciliation evidence are outstanding.


### LOG-777 — Append-only Custody evidence regression (2026-12-02)

**DONE + CI VERIFIED.** Added a focused test for rejected QuerySet update/delete on Handoff, Assertion and Transfer evidence, plus rejected instance identity mutation on Assertion and Transfer. The test verifies the stored Assertion and final recognized Custody holder remain unchanged after attempted tampering.

Code/test commit: `cb12188005703bef1a2e8a7ea888bcece06ebf8d`. Focused Logistics and Orders/Shipment CI both passed for this exact commit. OP-15..OP-19 remains PARTIAL/OPEN; this test adds an integrity proof, not end-to-end closure.


### LOG-777 CI tracking update (2026-12-02)

Both focused workflows completed successfully on the exact LOG-777 code/test commit `cb12188005703bef1a2e8a7ea888bcece06ebf8d`:
- Logistics Validation run #78 (`46934618043`) — `success`.
- Orders Logistics Focused Validation run #152 (`46934617910`) — `success`.

LOG-777 is now `DONE + CI VERIFIED` for these selected workflows only. LOG-776 remains verified on runs #77/#151.


### LOG-777 — CI verification addendum (2026-12-02)

**Status: DONE + CI VERIFIED (focused workflows only).** Exact code/test commit: `cb12188005703bef1a2e8a7ea888bcece06ebf8d`. Logistics Validation run #78 (`46934618043`) and Orders Logistics Focused Validation run #152 (`46934617910`) both completed with `success`. The application-level append-only regression is verified; privileged database-level mutation is outside this test's claim. No Full Suite or Production qualification is implied. OP-15..OP-19 remains PARTIAL/OPEN, and OP-18 manual Operations reconciliation remains unimplemented/unqualified.


## LOG-778 — Handoff completion invariant (2026-12-02)

**Implemented — CI pending.** `CourierCustodyHandoff.save()` now rejects `PENDING → COMPLETED` unless the corresponding `CourierCustodyTransfer` already exists and a completion timestamp is supplied; non-completed handoffs cannot carry `completed_at`. The focused regression additionally checks instance-level Handoff identity mutation and verifies that rejected direct completion leaves the persisted handoff PENDING.

Model commit: `4037bbea828b2bef5d71e9a4328b7f633b5f852c`; test commit: `71dca4d650ffba0eeb8a16ab1944ab4efc3e22ed`. Verify focused CI on the exact test commit. This is an ORM-level invariant only; privileged database mutation is outside its claim. Next audit: test whether direct Transfer model creation can bypass bilateral assertions.


## LOG-779 — Direct Transfer creation proof gate (2026-12-02)

**Implemented — CI pending.** Transfer model validation now requires the persisted Handoff to match the Transfer's Shipment, source/receiver Courier identities, Assignments and predecessor lineage. It also requires both RELEASE and RECEIPT assertions, with each assertion's authenticated principal matching the corresponding named Courier. This prevents the supported ORM `objects.create()` path from constructing a Transfer with no bilateral evidence or only one side's assertion.

Regression test attempts direct Transfer creation with no assertions and then with RELEASE only; each attempt must fail, leave no Transfer, preserve PENDING status and keep Custody with the prior Courier.

Model commit: `3fe82039d0e78803ad49fff69ffe3f92f69ad568`; test commit: `39a1a3b68af3be770fd69810f1cab1177997b0a9`. Exact-commit Actions runs are not yet visible. LOG-778 test commit `71dca4d650ffba0eeb8a16ab1944ab4efc3e22ed` also lacks a visible exact-commit run. Do not mark either as CI verified until confirmed.

**Limit:** Django model `full_clean()` protects supported model-save paths only; raw SQL and privileged database-owner mutation are not covered. Remaining work includes focused CI, database-level immutability/privilege review, review-state transitions, OP-18 Operations reconciliation implementation and broader stress/soak evidence. OP-15..OP-19 remains PARTIAL/OPEN.


## LOG-780 — PostgreSQL lock-target regression correction (2026-12-02)

**Implemented — CI pending.** The Logistics Validation workflow on head `1d4bb1ba13e78e158dacf8ae150c1c763d1e56eb` ran 97 tests and reported 6 errors. The errors all stemmed from a PostgreSQL 18 restriction: `FOR UPDATE` cannot target the nullable side of the LEFT OUTER JOIN generated by selecting a Transfer's nullable `prior_transfer` relation. The query originates in `logistics/pickup/handoff_services.py::_current_lineage`.

The latest Transfer queryset now calls `select_for_update(of=("self",))`, locking only the canonical Transfer row while retaining its selected receiving Assignment. This is a narrow SQL lock-scope correction.

- Fix commit: `bd6a4256ef62047f80930a357eccf763cceb96b6`.
- Failed run: Logistics Validation `46926009729`, job `143621062351`, 97 tests / 6 errors.
- Successful Orders/Shipment run `46926009884` was on the earlier head and did not execute the Courier Custody Handoff test module; it does not verify this correction.
- Exact-commit CI for LOG-780 is pending. LOG-778 and LOG-779 are still not promoted to CI-verified.
- Next: explicit workflow coverage for the handoff service and test module, then focused GitHub Actions revalidation. If a failure remains, inspect only its failed job.

OP-15..OP-19 remains PARTIAL/OPEN. Raw SQL/database-owner mutation, review-state semantics, OP-18 Operations reconciliation, and broader stress/soak evidence remain outstanding. No Full Suite or Production qualification is claimed.


**Workflow coverage update (LOG-780):** Both focused workflows now explicitly cover `logistics/pickup/handoff_services.py` and `logistics/tests/test_courier_custody_handoff.py`. Logistics workflow commit: `45a624f6963f76a15e7d11d46a8a195322c4a944`; Orders/Shipment workflow commit: `c5af83094cc79379a2a9877d157256cf04eefe0b`. GitHub Actions has not yet produced runs for the fix/workflow commits; exact-commit CI remains pending.


## LOG-780 verification status — 2026-12-02

**Focused integration gate: PASS.** GitHub Actions run #155, [Orders Logistics Focused Validation](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46935511781), succeeded on `c5af83094cc79379a2a9877d157256cf04eefe0b`. Job `143655990040` ran 157 tests against PostgreSQL 18/PostGIS (`Ran 157 tests ... OK`). All 13 tests from `logistics.tests.test_courier_custody_handoff` passed. The tested commit contains LOG-780 code fix `bd6a4256ef62047f80930a357eccf763cceb96b6` and the LOG-778/779 model/test changes.

Verified by this run: bilateral authenticated assertion requirement for Transfer creation, append-only mutation/deletion protection, idempotency, exact receiving Assignment/manifest binding, sequential transfer predecessor chain, independent per-Shipment handoffs, and concurrent initiation/completion behavior.

**Scope boundary:** this is the focused Orders/Shipment integration gate, not the full Logistics app suite and not the repository Full Suite. The earlier Logistics Validation failure on pre-fix head `1d4bb1ba13e78e158dacf8ae150c1c763d1e56eb` remains recorded as historical regression evidence. The Logistics Validation workflow was amended in commit `cb389f83907f64be7022c429b4b932ceaae1d73f` to include itself in its path filter; a new run for that workflow-only commit is not visible yet.

Next: obtain a post-fix Logistics Validation result, then proceed with raw-SQL/database-level enforcement and REVIEW_REQUIRED state audit. OP-15..OP-19 remain PARTIAL/OPEN; no Full Suite or Production qualification is claimed.


## LOG-781 — Raw SQL / database-level integrity audit (2026-12-02)

**OPEN — database-enforcement gap confirmed.** Inspection of migration `0014_courier_custody_handoff.py` found only unique/partial-unique and Transfer CHECK constraints; no database triggers. Current append-only behavior and transition checks are implemented in Django QuerySet managers and model methods. Cross-table Transfer requirements (bilateral assertions, exact actor principals, handoff state and lineage) are enforced in `clean()`, not at the database boundary. Raw SQL can bypass these protections.

Required work:
1. PostgreSQL triggers preventing UPDATE/DELETE of HandoffAssertion and CustodyTransfer rows.
2. Trigger-enforced Handoff immutable identity, allowed transitions, and completion timestamp/Transfer consistency.
3. Trigger-enforced Transfer INSERT validation: matching Handoff and Shipment, exact predecessor/sequence and source/receiver principals/Assignments, plus both independent authenticated RELEASE and RECEIPT assertions.
4. PostgreSQL raw-SQL regression tests proving invalid mutations and direct inserts are rejected.
5. Migration reversibility and explicit behavior for non-PostgreSQL development databases.

Until this is implemented and proven by PostgreSQL CI, mark evidence as application-layer append-only only, not database tamper-proof. LOG-780 focused integration CI remains PASS (run #155, 157 tests); LOG-781 remains OPEN. OP-15..OP-19 remain PARTIAL/OPEN.


## LOG-782 — PostgreSQL trigger implementation (2026-12-02)

**IMPLEMENTED — CI VERIFIED ON DESCENDANT REVISIONS.** Added reversible PostgreSQL-only migration `0015_courier_custody_database_guards.py`; both subsequent mainline validation runs applied it successfully:
- Assertion and Transfer rows reject direct SQL UPDATE/DELETE.
- Handoff identity fields are immutable; status transitions are limited to the existing state contract; completion requires an existing Transfer and timestamp.
- Handoff insert checks source Custody/Shipment, Assignment principal binding, initiator identity binding, and root/immediate predecessor lineage.
- Assertion insert requires a PENDING handoff, same Shipment, expected Courier principal for RELEASE/RECEIPT, and matching `asserted_by_id`.
- Transfer insert requires exactly one matching RELEASE and RECEIPT assertion, matching handoff/Shipment/Assignments/principals and valid predecessor sequence.

Three PostgreSQL-only raw-SQL regression tests now exercise rejected Assertion/Transfer/Handoff mutation/deletion, forged actor/principal mismatch, direct Transfer insertion without bilateral evidence, direct completion, and REVIEW_REQUIRED fail-closed behavior.

**Security limitation:** DB triggers do not authenticate the database session. Because the database can only compare the persisted `asserted_by_id` to the declared Courier principal, a privileged SQL writer with INSERT rights could forge matching rows. The trusted application layer remains responsible for authentication/authorization. This is not cryptographic non-repudiation and does not protect against a privileged database owner. Non-PostgreSQL DBs do not receive equivalent trigger protection.

Latest code/test commit: `4eec79c6a0076fad75f53e3401a673720906e0ec`; it is an ancestor of both successful validation run heads. Logistics Validation #91 (`46940754293`, 106 tests) and Orders Logistics Focused Validation #163 (`46940761087`, 160 tests) each applied migration 0015 and passed all three PostgreSQL raw-SQL trigger regressions. This is CI evidence on descendant revisions, not an exact-head run. OP-15..OP-19 remains PARTIAL/OPEN.


### LOG-782 — CI trigger follow-up (2026-12-02)

LOG-782 code/test commit remains `4eec79c6a0076fad75f53e3401a673720906e0ec`. To use the existing push path filters without changing test scope, comment-only updates were pushed to `.github/workflows/logistics-validation.yml` (`27e2145650ddb263b24f0d6ab0e6b6e261d8b5f3`) and `.github/workflows/orders-stores-validation.yml` (`35397f6569726728c546f0e673d653035cda4793`). The available GitHub integration returned no workflow runs and no commit status checks for either trigger commit at the time of inspection. It does not expose a workflow-dispatch action. Therefore LOG-782 is **CI VERIFIED ON DESCENDANT REVISIONS**. The workflow edits are comment-only and do not change test commands or coverage.


## 10. LOG-783 — Recipient delivery-proof source audit (2026-12-02)

**Status: SOURCE AUDIT COMPLETE / IMPLEMENTATION OPEN.**

Verified:
- orders/services.py::_fulfillment_snapshot() pins recipient first/last name, phone, exact free-form address and optional coordinates in immutable fulfillment snapshot v1; the canonical snapshot hash is stored on the Orders authorization.
- The snapshot does not contain a verifiable representative grant or a verified-phone assertion/provenance.
- accounts.User has a mobile login identifier but no verified-phone evidence field in the inspected model. No OTP challenge/provider or notification delivery adapter was found in the inspected source.
- The current Logistics tree has no DeliveryProof model/service/API or delivery-specific tests; logistics/urls.py exposes Dispatch offer creation and acceptance only.
- Orders enforces Logistics Custody for shipped, but its shipped → completed transition has no recipient-bound final proof guard.
- V1 completion evidence follows LOG-599 / Architecture §124: PinMarket-managed Courier operation only. Store-managed delivery is not a V1 mode; Store handover is a Pickup/Custody fact, not final recipient proof. Final proof must be Logistics-owned for the exact Shipment and authorized recipient/delegate.

Disposition:
- No code, migration or test changed in LOG-783; no CI was run.
- Do not mark OP-20..OP-24 or OP-35 PASS.
- Next: owner-approved recipient/guest/representative policy, OTP purpose and authoritative Identity/Notification source; then Shipment-scoped DeliveryProof and Orders completion guard with focused PostgreSQL proof.
- The current code/evidence slice remains LOG-782, CI VERIFIED ON DESCENDANT REVISIONS, not exact-head.


## 11. LOG-784 — Owner-approved Recipient / DeliveryProof policy (2026-12-02)

**Status: LOGICAL POLICY APPROVED / IMPLEMENTATION AND SOURCE EVIDENCE OPEN.**

Approved semantics:
- Final delivery requires a one-time challenge/credential bound to the exact Shipment and FINAL_DELIVERY purpose and the authorized Recipient or separately authorized delegate.
- Tracking OTP is not automatically required. If used, it has a separate purpose-bound challenge and consumption record; purposes cannot be substituted.
- Orderer, payer, buyer/account holder and Recipient are distinct. Guest Recipient access is allowed without a full account, limited to the exact Shipment and approved minimum view.
- Delegate delivery requires an attributable, verifiable and bounded Shipment/purpose-scoped grant. Phone possession or OTP alone does not create delegate authority.
- LOG-599 / Architecture §124 controls V1 delivery mode: PinMarket-managed Courier operation only. Store readiness/pickup authorization/handover are Store facts; Store-managed delivery is not a V1 default mode and Store handover evidence is not final recipient proof.
- Logistics final proof must match the authenticated physical Courier to the recognized CurrentCustody holder for the exact Shipment, preserve custody lineage, and record the permitted Recipient/delegate reference, handoff time and location. OTP alone, GPS, Mission completion, Assignment closure or notification submission is insufficient.
- Orders retains the commercial VendorOrder status and immutable Recipient snapshot; Logistics owns Shipment-scoped proof and authorization; Accounts/Identity and Notification owners retain their own capabilities.

Open:
- Actual Identity/OTP and Notification owners/providers and source contracts.
- Delegate grant issuer/consent and Orders-side authorization semantics.
- OTP expiry/retry/rate-limit/lockout/resend/fallback, threat model, privacy allowlist and retention.
- Physical design, API, implementation, Orders completion guard and PostgreSQL tests.

**No code, test, migration or CI was changed/run in LOG-784.** OP-20..OP-24 and OP-35 remain OPEN. The source gap in Orders shipped → completed remains a required correction before V1 acceptance.


## 12. LOG-785 — Identity / OTP / Notification source qualification (2026-12-02)

**Repository evidence qualified; external owner qualification blocked.**

| Evidence | Current finding | Disposition |
|---|---|---|
| Accounts User | Unique mobile login identifier + password authentication | Not verified-phone evidence |
| UserAddress | Recipient full name and phone contact fields | Contact data only; not Recipient authority |
| Validators | Iran mobile syntax normalization/validation | Format validation only |
| Accounts views/routes/managers/tests | Login/register/profile/address CRUD; no OTP verification, challenge lifecycle or verified claim | No OTP proof in current source |
| Django settings / URLs | Accounts and Logistics installed; no Notification app or URL; console email backend | Not production Notification service |
| Requirements / repository tree | No dedicated SMS/OTP provider dependency or Notifications app directory | No provider implementation evidenced in repository |
| Owner dispatch tracker | D-ID / D-NOT recipient and approved route not identified; no sent/acknowledged request | NOT_PREPARED |

Source blob SHAs and exact findings are recorded in LOG-785 in LOGISTICS_DECISION_LOG.md. Repository search was not treated as proof that no external PinMarket service exists. The private legacy PinMarket backup branch was not promoted to canonical source authority.

**No code, test, migration or CI was changed/run.** OP-20..OP-24, OP-30..OP-34 and OP-35 remain OPEN / NOT EXECUTED as applicable. The Orders shipped → completed transition still requires a matching authoritative final DeliveryProof before V1 acceptance. Contract Freeze and Physical Design Freeze remain NO-GO.

**Next dependency:** a verifiable accountable Identity/OTP owner and Notification owner/provider plus an approved routing path. Until those are supplied, D-ID/D-NOT cannot be dispatched; do not invent contacts, provider APIs, OTP parameters, retry policy or fallback.

## 13. LOG-786 — Iran SMS provider qualification (2026-12-02)

PinMarket owner authority and Iran-first market are confirmed. Provider desk review completed. Arianet is preferred technical pilot candidate based on documented scoped Bearer tokens, approved templates, idempotent client references, delivery status, price lookup and HMAC-SHA256 signed webhooks; Kavenegar is fallback with documented VerifyLookup. Mediana and FarazSMS remain secondary candidates; Ghasedak lacks a fully qualified OTP contract in the reviewed evidence; Melipayamak has an IP-region restriction notice requiring reconfirmation.

No account, credential, sender line, approved template, price quote, SLA or real delivery test is available. Therefore no production provider is selected/contracted. No code, migration, test or CI changed/run. Provider selection, OTP security parameters, shared Notification implementation, DeliveryProof schema and Orders completion guard remain open. Contract Freeze and Physical Design Freeze remain NO-GO.

## LOG-787 — Internal contract design status (2026-12-03)

**DESIGN COMPLETE FOR THIS BOUNDED STAGE / IMPLEMENTATION NOT STARTED.**

Specified the logical separation between:
- Accounts verified-account-phone claims (only if source evidence exists);
- Orders immutable Recipient/contact/destination snapshot and commercial VendorOrder status;
- Logistics Shipment/purpose-bound FINAL_DELIVERY challenge and DeliveryProof;
- shared PinMarket Notification transport, provider adapter, submission reconciliation, receipts and retry;
- external SMS provider as transport only.

The provider-neutral operation set and test-only Mock Provider behavior are recorded in LOGISTICS_DECISION_LOG.md LOG-787 and LOGISTICS_INTEGRATION_CONTRACTS.md §144. Mock is deterministic/in-process, has no network access, and is prohibited as a production outage fallback. Production must fail closed without an approved real adapter.

**Not done:** no code/package/module, endpoint, physical model, migration, test, CI, external account, API credential, provider activation or live SMS. No OTP security numeric parameter was selected. No production provider was selected. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

**Next blockers:** threat-model decisions; delegate-grant source and lifecycle; integrated PinMarket deployment boundary for shared Notification; external Arianet/Kavenegar evidence; then separately approved physical design and implementation authorization.

## LOG-788 — FINAL_DELIVERY OTP security status (2026-12-03)

**THREAT MODEL DOCUMENTED / NUMERIC POLICY PROPOSED / IMPLEMENTATION NOT AUTHORIZED.**

Threats and controls are recorded in LOGISTICS_DECISION_LOG.md LOG-788 and LOGISTICS_INTEGRATION_CONTRACTS.md §145. The proposal is a six-digit cryptographically generated code, five-minute validity, five failed attempts per challenge, 60-second resend cooldown with the same code and expiry, and layered Shipment/destination/IP/actor limits. These are proposed defaults only and must not be treated as owner-approved product behavior.

Security requirements include keyed HMAC storage (not plaintext or plain hash), constant-time comparison, atomic attempt/one-time consumption, unguessable challenge references, invalidation on authority/Recipient/Custody changes, privacy-safe logs, and fail-closed provider outage handling. No manual or Mock bypass is permitted.

**Not done:** no code, endpoint, model, migration, test, CI, provider account, credential or live SMS. Delegate grant lifecycle, legal/privacy retention, integrated Notification deployment location and production limit calibration remain open. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-789 — DelegateGrant lifecycle status (2026-12-03)

**LOGICAL DESIGN DOCUMENTED / OWNER AND SOURCE CONTRACTS OPEN / IMPLEMENTATION NOT AUTHORIZED.**

Specified: grantor eligibility anchored to current Orders-owned Recipient authority, not orderer/payer/buyer/Store/Courier/support by implication; explicit grantor action and delegate acceptance with contact-bound proof; Shipment-scoped FINAL_DELIVERY authority, one delegate, no re-delegation and recommended one-pending/one-active cardinality; PENDING_ACCEPTANCE, ACTIVE, CONSUMED, REVOKED, EXPIRED and SUPERSEDED lifecycle; grantor/delegate revocation before consumption; invalidation on Recipient amendment or Shipment cancellation/supersession; no grant revocation solely from Courier Custody change; atomic grant consumption with successful DeliveryProof and one-time challenge consumption.

**Not evidenced / not done:** current Accounts does not expose verified-phone provenance or guest Recipient authority; Orders representative/amendment contract remains to be qualified; shared Notification deployment/owner and invitation transport remain open; numeric grant expiry and legal/privacy retention are undecided. No code, app, endpoint, physical model, migration, test, CI, provider account, credential or live notification changed/run.

Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Existing OP-20..OP-24 and OP-35 proof gaps remain open; LOG-789 does not close them.

## LOG-790 — Recipient Amendment conflict status (2026-12-03)

**LOGICAL MODEL DOCUMENTED / ORDERS POLICY AND CROSS-DOMAIN ATOMICITY OPEN / IMPLEMENTATION NOT AUTHORIZED.**

Defined: request-versus-committed-amendment distinction; Orders-only authority; no invalidation on pending/rejected requests; monotonic per-scope Recipient authority version; invalidation of old DelegateGrants and already-issued FINAL_DELIVERY challenges after commit; new challenge/proof version binding; no automatic Assignment/Custody transfer; amendment-first/proof-first race rule; immutable completed DeliveryProof; explicit per-Shipment scope.

**Open:** Orders requester/cutoff/consent policy and authoritative event contract; multi-Store fan-out; in-flight Courier exception behavior; new Recipient Identity/guest capability; cross-domain linearization and recovery; privacy retention and physical/API design. No code, app, endpoint, model, migration, test, CI or provider integration changed/run. Existing OP-20..OP-24 and OP-35 remain open. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-791 — Recipient Amendment source status (2026-12-03)

**SOURCE QUALIFICATION COMPLETE / ORDERS AMENDMENT CAPABILITY NOT EVIDENCED / OWNER CONTRACT OPEN.**

Inspected Product/Orders main commit `1e0a46d5f47fc2f76c32cdeab16694a169a1d576` and relevant source blobs. Checkout requires login, creates parent Order with recipient fields, and links VendorOrders to that parent. UserAddress changes are not existing-Order amendments. No post-creation Recipient amendment endpoint, actor policy, cutoff/consent, audit, version or event contract was found in the inspected source. Accounts mobile is login identity, not verified-phone evidence.

Consequences: no current authoritative amendment event exists for Logistics to consume. Preserve the last committed recipient snapshot; don't revoke grants/challenges on a mere request or address-book edit. LOG-790 remains a future contract requirement. Owner policy, per-Shipment fan-out, versioned event, Identity proof and correction path remain OPEN. No code/schema/migration/test/CI changed/run.


## LOG-792 — Recipient Amendment owner decision package (2026-12-03)

**PARTIAL — owner coordination required; no implementation authorized.**

Prepared a bounded decision register from Logistics' own logical invariants. It separates amendment request from committed authority change and enumerates nine owner decisions: requester authority, allowed fields, lifecycle cutoff, new-Recipient consent, multi-Store scope, in-flight Courier/Custody handling, audit/retention, event/version guarantees and post-completion dispute handling.

The package does not assume an amendment source command/event exists and does not select an API, schema, database mechanism or runtime behavior. No code, migration, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

**Required from owner:** answer RA-01 first (who may initiate an amendment and under what explicit authority). Remaining decisions are recorded in LOGISTICS_DECISION_LOG.md LOG-792. Until then, preserve last confirmed Recipient authority and fail closed on stale/unverifiable final-delivery authority.


## LOG-793 — Recipient Amendment requester policy (2026-12-03)

**RA-01 OWNER-APPROVED / RA-02..RA-09 OPEN / NO IMPLEMENTATION AUTHORIZATION.** Current Recipient, buyer/orderer and explicitly authorized representative may initiate an amendment request. Request initiation does not grant approval or commit authority; the authoritative order/fulfillment source validates authority for the exact scope and alone commits the accepted change. Logistics consumes only committed authoritative facts. No code, model, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-794 — Recipient Amendment field policy (2026-12-03)

**RA-01..RA-02 OWNER-APPROVED / RA-03..RA-09 OPEN / NO IMPLEMENTATION AUTHORIZATION.** The owner approved amendment requests for Recipient name, contact/phone, delivery address and destination coordinates. Validation is field-specific; new contact is independently validated; address/coordinates must agree; destination changes require Logistics serviceability review before authoritative source commit. No API, model, migration, code, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-795 — Recipient Amendment lifecycle policy (2026-12-03)

**RA-01..RA-03 OWNER-APPROVED / RA-04..RA-09 OPEN / NO IMPLEMENTATION AUTHORIZATION.** Normal amendment is permitted after Order creation until verified physical Store-to-Courier handover for the affected Shipment. Payment, Store acceptance/preparation, Courier assignment or en-route status alone do not close the window. Assigned/en-route changes require Mission/Assignment re-qualification. Post-handover changes are not normal amendments and require a separately authorized, safety/feasibility-reviewed and audited Operations exception. Post-delivery disputes/record corrections cannot rewrite immutable delivery evidence. No code, model, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-796 — Recipient Amendment V1 consent scope (2026-12-03)

**RA-01..RA-03 OWNER-APPROVED / RA-04 CLOSED FOR V1 AS DEFERRED / RA-05..RA-09 OPEN / NO IMPLEMENTATION AUTHORIZATION.** V1 does not require a separate new-Recipient consent/acceptance workflow for name/contact changes. No dedicated approval step, challenge, endpoint or state machine will be added solely for this. Requester authorization, authoritative source validation/commit, field-specific changed-contact validation and existing FINAL_DELIVERY controls remain mandatory. Deferral is not proof of consent. No code, model, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-797 — Recipient Amendment scope status (2026-12-03)

**RA-01..RA-05 OWNER-APPROVED / RA-04 DEFERRED FROM V1 / RA-06..RA-09 OPEN / NO IMPLEMENTATION AUTHORIZATION.** Recipient Amendment is Shipment-scoped by default. For a multi-Store parent Order, only the specifically affected Shipment changes; sibling Shipments and Stores are not implicitly affected. The authoritative committed source fact must identify exact Shipment scope. No API, schema, model, migration, endpoint, code, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-798 — Recipient Amendment in-flight / Custody policy (2026-12-03)

**RA-01..RA-06 OWNER-APPROVED / RA-04 DEFERRED FROM V1 / RA-07..RA-09 OPEN / NO IMPLEMENTATION AUTHORIZATION.** Before physical Store-to-Courier handover, preserve the active Mission/Assignment and re-qualify an accepted amendment against the revised destination and operational feasibility. After handover, the normal amendment path remains closed; any separately authorized Operations exception stops delivery to the former Recipient/destination and keeps the Courier as Custody holder pending an authorized Operations decision. Only an authorized decision-maker after safety/feasibility review may approve continuation, controlled route change or return. No automatic reassignment, Custody transfer, route change or return. Audit all decisions/actions. No code, model, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-799 — Recipient Amendment audit policy (2026-12-03)

**RA-01..RA-07 OWNER-APPROVED FOR V1 / RA-04 DEFERRED / RA-07 RETENTION DURATION DEFERRED / RA-08..RA-09 OPEN / NO IMPLEMENTATION AUTHORIZATION.** Require attributable append-only audit references for requester identity/category and authority, prior/resulting authority versions, timestamps, reason, validation/review outcomes, decision result, decision-maker/authority and Operations disposition/rationale/actions. Do not rewrite historical handover, Assignment, Custody or DeliveryProof. Exclude OTPs, passwords, secret keys, credentials and unnecessary raw personal/contact data from logs. Exact retention period, deletion schedule and legal basis require legal/regulatory and approved platform retention-policy review. No code, model, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.



## LOG-800 — Recipient Amendment event guarantees (2026-12-03)

**RA-01..RA-08 OWNER-APPROVED FOR V1 / RA-04 CONSENT WORKFLOW DEFERRED / RA-07 RETENTION DURATION AND LEGAL BASIS DEFERRED / RA-09 OPEN / NO IMPLEMENTATION AUTHORIZATION.** The owner approved the seven logical event guarantees: unique event identity; exact Amendment and Shipment scope; comparable prior/resulting authority versions; visibility only after authoritative commit; idempotent duplicate/replay handling; authoritative commit ordering independent of arrival time; and reconciliation against the authoritative current committed version/state. Physical transport, event envelope, schema, outbox/broker, ordering/fencing and retry mechanisms remain undecided. No code, model, migration, endpoint, event implementation, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.



## LOG-801 — Recipient Amendment RA-09 policy (2026-12-03)

**RA-01..RA-09 OWNER-APPROVED FOR V1 / NO IMPLEMENTATION AUTHORIZATION.** Post-delivery normal Recipient Amendment is closed. Administrative/informational corrections use an additive Correction Record referencing the original record and Shipment; original order/event/handover/Custody/DeliveryProof facts are never overwritten. Non-receipt, allegedly unauthorized-recipient and delivery-disagreement claims use a separate Dispute Case referencing Shipment and DeliveryProof. Opening a dispute does not roll back delivery or invalidate proof. Authorized Operations records a separate outcome: substantiated, rejected or inconclusive/unresolved. Buyer, current Recipient or explicitly authorized representative may submit; submission is not acceptance. Refunds, compensation, liability allocation and financial remedies remain outside RA-09. Filing windows, retention duration and legal basis remain deferred. No code, model, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.



## LOG-802 — Recipient Amendment reconciliation status (2026-12-03)

**POLICY CROSS-READ COMPLETE / FOUR CONTRACT BLOCKERS OPEN / NO IMPLEMENTATION AUTHORIZATION.** RA-01..RA-09 are mutually consistent as logical owner policies. The remaining blockers are: parent Order recipient storage vs Shipment-scoped authority mapping and absent evidenced Orders amendment capability; amendment-vs-DeliveryProof linearization beyond asynchronous event ordering; freshness/binding of Logistics destination serviceability qualification before source commit; and binding post-handover Operations dispositions to authoritative Recipient authority/version and final-delivery controls. Post-delivery correction must remain additive and cannot overwrite Orders-owned facts. No API, model, schema, migration, endpoint, event implementation, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.



## LOG-803 — proposed Order-to-Shipment recipient authority mapping (2026-12-03)

**LOGICAL PROPOSAL DRAFTED / OWNER CONFIRMATION PENDING / NO IMPLEMENTATION AUTHORIZATION.** Recommended distinction: Parent Order recipient fields preserve original checkout-time intent; Orders/fulfillment establishes independent authoritative Recipient snapshots/versions for each exact Shipment scope; committed amendments advance only the explicitly targeted Shipment; Logistics consumes that version as a projection. Requests without an exact established Shipment scope cannot yet commit/publish as Shipment amendments. This does not claim current Orders capability exists; LOG-791 source qualification found none evidenced. Blocker 1 remains open until owner confirmation and source capability/contract evidence. Blockers 2–4 remain open. No code/schema/API/event/model/migration/test/CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-804 — V1 Recipient Amendment implementation status (2026-12-03)

**SCOPE STATUS: ADVANCED RECIPIENT AMENDMENT DEFERRED BEYOND V1.** This is a scope decision, not implementation evidence.

V1 minimum: authoritative checkout Recipient details from Orders; at most a narrow pre-verified-handover correction when Orders can provide the current authoritative instruction; basic destination feasibility/serviceability recheck; normal change cutoff at verified physical Store-to-Courier handover; and manual, Operations-authorized, minimally audited handling for any exceptional post-handover case. Preserve Courier Custody and immutable handover/Custody/DeliveryProof facts. If source authority is unclear, do not apply the change. Existing final-delivery controls remain mandatory.

Not implemented/required for V1 and deferred: dedicated amendment workflow/event contract; elaborate per-Shipment authority versions and LOG-803 mapping; LOG-802 event/proof race fencing and other advanced contract blockers; post-delivery Correction Record/Dispute Case workflows; detailed amendment audit-retention/legal machinery. RA-01..RA-09 remain historical/future design inputs, not V1 implementation acceptance criteria. No code, model, schema, endpoint, migration, test, CI or provider integration was changed or run for LOG-804. This decision does not claim the Orders source currently supports amendment. Resume independent V1 work; do not treat LOG-802/803 as current V1 blockers.


## LOG-805 — OP-18 V1 implementation scope proposal (2026-12-03)

**PROPOSED ONLY — NOT OWNER-APPROVED.** Current code already fails closed: unresolved one-sided/conflicting handoffs remain REVIEW_REQUIRED; the PostgreSQL guards prevent a Custody transfer from a REVIEW_REQUIRED handoff; and the prior recognized holder remains canonical. No manual Operations override implementation exists or is qualified.

Recommended V1 boundary is to retain this behavior and defer the dedicated manual override workflow (authority source, evidence adjudication, maker-checker, immutable resolution record and alternate transfer lineage) beyond V1. Operations review/coordination does not transfer Custody. The existing OP-18 owner policy approved 2026-12-02 remains binding until explicitly superseded by the owner. No code, schema, migration, endpoint, test, CI or provider integration changed or run for LOG-805.


## LOG-806 — OP-14 implementation/evidence status (2026-12-03)

**OP-14: PARTIAL / TARGETED TEST ADDED / EXECUTION AND CI PENDING.**

Added `test_new_receiving_assignment_does_not_take_custody_or_authorize_its_courier` in `logistics/tests/test_courier_custody_handoff.py`. It verifies that Courier B's accepted receiving Assignment does not transfer Custody from Courier A, B cannot initiate a handoff as current holder, no Handoff/Transfer is created, and A remains canonical. Commit: `cccc3fb2c81cd92d17ee5ff1dadc454c310b721e`.

No local execution or CI result is claimed. The repository has no DeliveryProof model/service/API or delivery-specific tests; therefore the final-delivery denial half of OP-14 remains unimplemented and unverified. Do not mark OP-14 PASS. Existing handoff lineage and bilateral proof remain the only recognized Custody transfer path. No schema, migration, delivery implementation or production readiness is claimed.


## LOG-807 — OP-15..OP-19 REVIEW_REQUIRED evidence (2026-12-03)

**TEST ADDED / EXECUTION AND CI PENDING / OP-15..OP-19 PARTIAL.**

Added `test_review_required_handoff_rejects_both_assertions_and_preserves_current_holder` in `logistics/tests/test_courier_custody_handoff.py`. It places an open handoff in REVIEW_REQUIRED, verifies both named Couriers' assertion attempts are rejected, and verifies no assertions/Transfer are created and the original holder remains canonical. Commit: `d16f4fdf40901d3666b357d4dc80d8101b698e5b`.

Existing PostgreSQL raw-SQL coverage rejects Assertion and Transfer insertion for REVIEW_REQUIRED. Normal service behavior is PENDING-only and exact-actor-bound; a Transfer requires both independent assertions and matching predecessor lineage. The defensive conflicting-same-kind branch is not reachable through the supported authenticated write path under actor binding, deterministic digest, uniqueness and row locking. This audit does not establish randomized stress/soak or privileged database-owner protection beyond the existing trigger tests.

**OP-14 correction:** LOG-806 added the Assignment/Custody regression; OP-14 remains PARTIAL because DeliveryProof is not implemented. Do not retain the older statement that no Assignment/Custody test exists. OP-18 manual Operations reconciliation remains NOT IMPLEMENTED / NOT QUALIFIED; LOG-805 is proposal-only and does not supersede the owner's approved policy. No test run/CI result is claimed for LOG-807.

## LOG-808 — same-Shipment concurrent idempotency replay (2026-12-03)

**SOURCE AUDIT COMPLETE / TEST ADDED / EXECUTION AND CI PENDING.**

The existing PostgreSQL concurrency suite already covers competing handoff initiation, simultaneous independent RELEASE/RECEIPT completion, ordinary replay, sequential predecessor lineage and Shipment isolation. Added one missing race case: two concurrent identical RELEASE submissions with the same idempotency key must return the same assertion row, exactly one caller reports creation and the other replay, no duplicate evidence is stored, no Transfer is created from one-sided proof, and the handoff remains PENDING. Test: `logistics/tests/test_courier_custody_handoff.py::CourierCustodyHandoffConcurrencyTests.test_concurrent_same_assertion_idempotency_replay_creates_one_evidence_row`; commit `3b461280f6beaf316e4aa9bc6a830e0956756c17`.

No test was run and no CI result is claimed. Source inspection found Shipment/Handoff row locks and the relevant uniqueness constraints, but test authoring is not runtime verification. Randomized stress/soak, lock-timeout/deadlock characterization and OP-18 manual Operations reconciliation remain open. OP-15..OP-19 remain PARTIAL/OPEN. No schema, migration, service behavior or policy changed.

## LOG-809 — custody concurrency test CI correction (2026-12-03)

**TEST FIX COMMITTED / FRESH CI PENDING.**

Both LOG-808 workflow runs failed on exactly one reported test error: LOG-806's `test_new_receiving_assignment_does_not_take_custody_or_authorize_its_courier` called a missing `assert_holders` method on its TransactionTestCase class. The newly added LOG-808 concurrent idempotency replay test passed in both runs. Added the missing read-only helper using latest Transfer recipient or root Custody holder. Commit `42a5df7aad941688b2db0a697bcf1f80768feaf9`. Historical totals: 109 tests / 1 error in Logistics; 163 tests / 1 error in Orders/Shipment focused workflow. No new run result yet. No application code/schema/migration change. OP-15..OP-19 remain PARTIAL/OPEN.


## LOG-810 — Completed Custody assertion idempotency replay (2026-12-03)

A bounded service/test audit found that an exact retry of the receiving Courier's already-committed RECEIPT assertion was rejected after the matching RELEASE had completed the handoff. The service checked the handoff's PENDING state before looking up the assertion idempotency key, so a legitimate retry could not retrieve its immutable result.

Correction committed:
- Resolve an exact existing assertion idempotency key after authenticating the active actor and validating the handoff role, but before enforcing PENDING for a *new* assertion.
- New assertions remain accepted only while the handoff is PENDING; conflicting key reuse remains rejected.
- Added `test_completed_handoff_allows_exact_replay_of_committed_receipt_assertion`, proving the exact prior assertion and Transfer are returned, with no duplicate evidence or second Transfer.
- Service commit: `17e627b28d5e262e1e35952ced4b07bb77cd651d`; regression-test commit: `768990e71160632abf5d0ba7744b7bf3abdc0a0d`.

Verification status at documentation update: the prior Orders/Shipment focused workflow #167 passed all 163 tests on the preceding commit, including LOG-806/LOG-808 regressions. The new-code workflows are pending: Logistics Validation #96 (`46983833868`) and Orders Logistics Focused Validation #168 (`46983833793`). No test result is claimed for LOG-810 until those runs complete. The older Logistics Validation #95 (`46982564108`) was still in progress at last poll. No local test, Full Suite, Docker, schema, migration, API, or policy change was made.

Next bounded audit: verify retry behavior after a failed/rolled-back assertion attempt and confirm that conflicting idempotency-key reuse cannot leave partial state. Keep broader lock-timeout/deadlock stress and soak evidence explicitly open; do not infer it from the existing bounded concurrency tests.


### LOG-810 CI verification addendum (2026-12-03)

The two CI workflows for the LOG-810 code/test commits completed successfully:
- Orders Logistics Focused Validation #168, run `46983833793`: **164 tests, OK** (job `143832012424`).
- Logistics Validation #96, run `46983833868`: **110 tests, OK** (job `143832134026`).

The exact-replay-after-completion regression and the updated Custody handoff focused suites therefore have successful CI evidence on the LOG-810 revision. This is focused CI evidence, not Full Suite, global V1 acceptance or Production readiness. Next work remains the bounded rollback/retry and partial-state audit recorded in LOG-810.


## LOG-811 — Custody transfer rollback and exact retry regression (2026-12-03)

**SOURCE AUDIT COMPLETE / REGRESSION ADDED / CI PENDING.**

A bounded transaction audit examined the assertion service's outer atomic boundary. The critical partial-state scenario is a failure after the CourierCustodyTransfer INSERT but before the handoff is persisted as COMPLETED. Added test_transfer_completion_failure_rolls_back_receipt_and_allows_exact_retry in logistics/tests/test_courier_custody_handoff.py.

The regression injects a database failure at the handoff completion save, then verifies that the transaction leaves:
- the handoff PENDING;
- the previously committed RELEASE assertion intact;
- no RECEIPT assertion from the failed transaction;
- no CourierCustodyTransfer row;
- the releasing Courier still canonical Custody holder.

It then retries the exact same RECEIPT idempotency key and verifies one committed RECEIPT, one Transfer, COMPLETED status and the receiving Courier as holder. This tests transaction rollback and retryability without changing application service behavior, schema, migration, API or policy.

Test commit: 6043ee8f66e8382219df8f017ef84a43f63c47d3. Focused CI completed successfully: Logistics Validation #98 (111 tests) and Orders Logistics Focused Validation #170 (165 tests), both on the exact LOG-811 commit; see the CI verification addendum. No local test, Full Suite, Docker or production runtime test is claimed. Conflicting idempotency-key reuse remains covered by the existing regression; broader lock-timeout/deadlock stress and soak evidence remain open. OP-14 and OP-15..OP-19 remain PARTIAL/OPEN; this regression does not qualify OP-18 manual Operations reconciliation.


## LOG-812 — OP-14 / final-delivery completion guard source audit (2026-12-03)

**SOURCE AUDIT COMPLETE / DELIVERYPROOF IMPLEMENTATION BLOCKED BY IDENTITY-OTP SOURCE QUALIFICATION / NO CODE CHANGE.**

Re-inspected the current Orders and Logistics source after LOG-811. Findings:
- `VendorOrder.change_status("shipped")` in `orders/models.py` requires an ACTIVE authorization for the exact VendorOrder generation and `_has_confirmed_logistics_custody(...)`, which binds Store handover, PickupAttempt, CourierReceipt and ShipmentCustody.
- The `shipped → completed` transition has no corresponding Logistics DeliveryProof lookup, no exact Shipment proof binding and no Recipient/delegate authorization check.
- Existing `orders/tests.py` scenarios explicitly complete a shipped VendorOrder after Store handover/Custody alone (including `test_multi_store_completion_is_isolated_to_completed_vendor_order` and the status lifecycle tests). These tests prove the current gap; they are not valid evidence of final-delivery acceptance under LOG-784.
- Current tree still has no DeliveryProof model, service, API or delivery-specific test. A valid final proof must be Logistics-owned, exact-Shipment-scoped, attributable to the authenticated physical Courier who is the recognized CurrentCustody holder, and bound to the authorized Recipient or a separately authorized delegate. OTP, GPS, Mission completion, Assignment closure, notification submission or Store handover alone cannot substitute.
- LOG-785 source qualification found no verified-phone/OTP capability in the inspected Accounts source and no Notification app/provider in this repository. This is repository-scoped evidence only; it does not prove that no external provider exists.

**Disposition:** OP-14 remains PARTIAL/OPEN; OP-20..OP-24 and OP-35 remain OPEN. Do not create a placeholder DeliveryProof or fake OTP/provider. Next safe prerequisite is authoritative Identity/OTP and Notification source/owner/contract qualification, followed by a bounded Shipment-scoped DeliveryProof + Orders completion-guard implementation and focused PostgreSQL tests. No code, schema, migration, API, policy or CI was changed by LOG-812. LOG-811 CI status remains separately tracked; Orders/Shipment #170 passed, Logistics #98 was still running at this audit checkpoint.


### LOG-811 CI verification addendum (2026-12-03)

Both focused workflows for commit 6043ee8f66e8382219df8f017ef84a43f63c47d3 completed successfully:
- Logistics Validation #98, run 46985130884: **111 tests, OK** (job 143836643587). The new rollback-after-Transfer-insert and exact-retry regression passed.
- Orders Logistics Focused Validation #170, run 46985131011: **165 tests, OK** (job 143836644227). The same regression passed in the integrated focused suite.

Django configuration and migration consistency checks also passed in both workflows. This is focused PostgreSQL CI evidence on the exact LOG-811 commit, not Full Suite, global V1 acceptance or Production readiness. Logged PostgreSQL ERROR lines correspond to deliberate negative trigger/uniqueness assertions; both Python test summaries completed successfully.


## LOG-813 — OP-18 Operations reconciliation authority/source audit (2026-12-03)

**SOURCE AUDIT COMPLETE / MANUAL CUSTODY RECONCILIATION NOT IMPLEMENTED / NO CODE CHANGE.**

Reviewed logistics/operations/models.py, logistics/operations/services.py, logistics/tests/test_operations_authorization.py, and the current Custody handoff models/services.
- Existing Operations roles are LOGISTICS_ADMIN, DISPATCH_OPERATOR, DISPATCH_SUPERVISOR and LOGISTICS_AUDITOR. The permission map exposes dispatch.manage, assignment.close and audit.read only; there is no custody.reconcile permission or dedicated one-sided handoff authority.
- Existing LogisticsOperationsRecoveryAudit is OneToOne-bound to an Orders fulfillment inbox event and records assignment/mission/shipment/pickup references. It is not a Custody-handoff reconciliation record and cannot safely be repurposed to adjudicate a REVIEW_REQUIRED Courier-to-Courier handoff.
- Current handoff services deliberately reject new assertions once a handoff is REVIEW_REQUIRED; the previous recognized holder remains canonical. No Operations service changes that state or creates an alternate Custody transfer.
- Existing role tests prove the current dispatch/assignment/audit permission boundaries only. They do not establish authority, independent evidence admissibility, maker-checker separation or immutable manual Custody-resolution lineage.

**Disposition:** OP-18 remains POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED. LOG-805 remains proposal-only and does not supersede the owner-approved policy. Do not add a generic override, reuse the Orders inbox audit record, or let Logistics Admin/Dispatch Supervisor implicitly acquire Custody authority. Next design slice must define a dedicated permission/authority source, independent supporting-evidence classes, conflict/unknown adjudication, separation-of-duties (including who may request vs approve/execute), immutable resolution lineage linked to the exact Shipment and handoff, and database integrity compatibility before implementation. No code, schema, migration, API, policy or CI changed by LOG-813.


## LOG-814 — OP-18 manual Custody reconciliation technical design (2026-12-03)

**RECOMMENDED TECHNICAL DESIGN / NOT YET IMPLEMENTED / NO POLICY SUPERSESSION.**

This design translates the owner-approved OP-18 policy into a bounded implementation proposal. It does not approve new operational powers, change the evidence policy, or authorize code/schema/API/migration work by itself. LOG-805 remains proposal-only and does not supersede the owner-approved OP-18 policy.

### A. Authority and separation of duties
- Add two narrowly scoped Logistics Operations memberships/permissions: `CUSTODY_CASE_OPERATOR` (open a case and submit evidence) and `CUSTODY_RESOLVER` (independently adjudicate and execute a resolution). Neither role inherits dispatch, assignment-close, or broad administrator powers.
- The requester/evidence submitter and resolver must be different authenticated active Accounts principals. The resolver must hold the dedicated active resolver membership at decision time. Platform superuser membership administration remains the existing bootstrap path; superuser status alone must not grant case-resolution authority.
- `LOGISTICS_AUDITOR` remains read-only. Every view/action is attributable to the authenticated principal. No self-approval, no role inferred from display name, and no authority inferred from a Dispatch/Admin label.
- V1 minimum is two-person control: one case operator and one distinct resolver. A third independent auditor is read-only, not a mandatory third approval hop.

### B. Case and evidence model
- One `CustodyReconciliationCase` per exact `CourierCustodyHandoff`, unique by handoff; case creation is allowed only for `REVIEW_REQUIRED` handoffs.
- Evidence is a separate append-only `CustodyReconciliationEvidence` collection bound to the same case, Shipment and handoff. Each item records evidence class, originating source/observer, captured/observed time, submitted time, submitting principal, immutable external reference, content digest, and provenance/verification notes. Evidence content storage/retention must use an approved shared file/evidence owner; until that contract exists, do not invent a Logistics file store or accept an unverified URL as evidence.
- Proposed admissibility classes: (1) direct physical inspection by a separately authorized and attributable field verifier; (2) independently authenticated witness attestation from a non-involved person with first-hand observation; (3) source-authenticated tamper-evident scan/record only if its issuing system and integrity contract are verified. Courier statements, GPS/location traces, Mission/Assignment status, timestamps, timeout/SLA, Store handover and notifications may be context/corroboration only; none alone proves Courier-to-Courier physical Custody.
- Minimum evidence threshold proposed for V1: either one verified direct physical inspection by an independent authorized verifier, or two independently sourced first-hand witness/physical records, with no unresolved material contradiction. The requester and resolver cannot be the sole originators of the underlying evidence. If provenance, identity, time, Shipment association or actual physical holder is uncertain, the case remains unresolved.
- Store evidence and Courier assertions from the original failed handoff remain immutable source facts; Operations does not edit, delete, overwrite or relabel them.

### C. Decision and execution
- Resolver may decide only: `RETAIN_PREVIOUS_HOLDER`, `TRANSFER_TO_NAMED_RECEIVER`, or `UNRESOLVED`. No arbitrary third-party Courier assignment is allowed through this path.
- `TRANSFER_TO_NAMED_RECEIVER` requires the exact named receiver still to have an active, eligible Assignment whose sealed manifest contains this Shipment. The current predecessor Custody lineage and handoff identity must still match the case snapshot.
- `UNRESOLVED` preserves the prior canonical holder, keeps onward Custody-dependent actions blocked and leaves an auditable escalation.
- Approval is a single atomic command: lock Shipment, case, handoff and current Custody lineage; revalidate authority, distinct actors, evidence manifest/digests, status and predecessor; append the resolution/lineage event; then close the case and mark the handoff `RESOLVED_BY_OPERATIONS`. Any stale lineage, conflict, missing authority or write failure rolls back the entire operation.
- Resolution record is append-only and contains exact Shipment/handoff, prior and resulting holder, predecessor lineage version, outcome, reason, evidence manifest digest/references, requester, resolver, authority snapshot, decision time and unique idempotency key. No update/delete or silent second resolution.

### D. Required Custody lineage refactor (critical dependency)
The current canonical lineage is a chain of `CourierCustodyTransfer` rows whose predecessor is another transfer; normal transfer creation requires both independent RELEASE and RECEIPT assertions, and PostgreSQL guards intentionally reject transfers from `REVIEW_REQUIRED`. An Operations resolution must not bypass or weaken those guards.

Therefore, do **not** create a fake RELEASE/RECEIPT pair and do not insert an ordinary `CourierCustodyTransfer` without bilateral evidence. Before enabling manual resolution, introduce a single append-only Shipment-scoped Custody lineage-event chain (genesis remains the initial `ShipmentCustody`; subsequent events are either a bilateral Courier handoff or an approved Operations reconciliation). Both normal transfer detail and Operations resolution detail must reference one event; every event has one exact predecessor, a per-Shipment sequence and unique sequence constraint. Backfill existing transfer history deterministically, then update current-holder lookup and next-handoff predecessor checks to use the unified event chain. The Operations event type must require a linked immutable approved resolution record; ordinary handoff event type must continue requiring bilateral assertions. Preserve historical transfer rows and all existing PostgreSQL guard semantics during migration.

### E. Required acceptance tests and rollout
- Unauthorized/inactive/missing membership, platform superuser without resolver membership, requester=resolver, resolver self-submission, auditor write attempt and role changes between request and approval all fail closed.
- Missing, weak, unverified, duplicated, cross-Shipment, altered or materially conflicting evidence cannot resolve the case.
- Only the two allowed holder outcomes can change canonical Custody; unresolved and third-party-holder scenarios preserve the prior holder.
- Stale predecessor, concurrent resolution attempts, repeated idempotency key, duplicate case/resolution, and failure between lineage-event insert and handoff/case closure are atomic and replay-safe.
- Raw-SQL PostgreSQL tests must prove append-only evidence/decision/event rows, exact Shipment/predecessor links, one event per sequence, no ordinary Transfer from REVIEW_REQUIRED, and no Operations event without an approved resolution record. Application authorization remains at the trusted service boundary; database triggers do not authenticate the caller.
- Rollout remains disabled until the lineage migration, focused PostgreSQL CI, source/retention contract for evidence, and an operational runbook are all accepted. No feature flag or endpoint is presumed to exist today.

**Open design gate before implementation:** confirm the authoritative owner for evidence content storage/retention and the acceptable source types for field-inspection/witness evidence. The proposed threshold above is a recommendation for review, not a claim that an external evidence provider or file service exists. OP-18 remains POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED. OP-15..OP-19 remain PARTIAL/OPEN. No code, schema, migration, API, test or CI changed by LOG-814.


### LOG-814 source qualification addendum — shared MediaAssets boundary (2026-12-03)

A follow-up repository tree/source audit found a shared `media_assets` Django app with `MediaAsset`, `MediaDerivative`, `MediaAssetAuditEvent`, private filesystem storage, SHA-256 integrity metadata and append-only asset metadata/audit behavior. This refines, but does not close, the evidence-storage dependency:
- The current ingestion pipeline is explicitly image-only (JPEG/PNG/WebP), image-normalizing, quarantine/rights-review oriented, and its usage scopes are CATALOG/STORE/BOTH. It is not a generic document, video, witness-statement or operational-evidence service.
- The current app does not define Custody case/evidence ownership, field-verifier identity, evidence admissibility, operational access/retention/legal hold, or a Logistics-to-MediaAssets usage contract. Its catalog rights approval workflow is not equivalent to adjudicating physical Custody.
- Therefore, do not attach a Logistics evidence record to a Catalog media usage or treat any existing MediaAsset as automatically admissible Custody evidence. A still-photo reuse/extension may be evaluated later only after its owner approves operational usage, private retrieval/access control, retention and case-bound provenance; non-image evidence requires a separately qualified capability.
- The repository contains a reusable private image-storage foundation, but no currently qualified general-purpose operational evidence store. No source code, schema, migration, API, test or CI changed in this addendum.

The LOG-814 open gate is now precise: identify the authoritative owner and contract for operational evidence, and decide whether the existing image-only MediaAssets capability is to be extended for a restricted photo subset or whether a separate evidence service is required. The proposed OP-18 workflow remains a design recommendation, not implementation authorization.

## LOG-815 — تأیید مالک برای زیرساخت عکس Evidence (2026-12-03)

**ARCHITECTURE DIRECTION APPROVED / IMPLEMENTATION NOT STARTED / NO CODE CHANGE.**

مالک استفاده از ذخیره‌سازی خصوصی مشترک MediaAssets برای عکس‌های ثابت Custody را تأیید کرد. این تصمیم صرفاً زیرساخت فایل را پوشش می‌دهد؛ Logistics همچنان مالک Case/Evidence، اختیارها، provenance، admissibility و resolution است. استفاده مستقیم از `MediaAsset` و چرخهٔ rights-review مربوط به Catalog/Store رد می‌شود؛ capability مجزای `PrivateEvidenceAsset` باید طراحی شود.

### مواردی که در LOG-815 تثبیت شد
- اصل فایل بایت‌به‌بایت و SHA-256 آن حفظ شود؛ derivative منبع اثباتی نیست.
- دسترسی خصوصی و auditشده، بدون public URL یا افشای storage key.
- هر asset فقط به یک Logistics Evidence/Case متصل شود.
- V1 فقط عکس ثابت JPEG/PNG/WebP؛ سند، ویدئو و صوت خارج از این scope.
- MediaAssets هیچ FK/import از Logistics نمی‌گیرد؛ Logistics فقط asset ID را نگه می‌دارد.

### Gateهای باز پیش از پیاده‌سازی
1. تصویب retention، legal hold، backup و deletion lifecycle.
2. قطعی‌کردن کلاس‌های شاهد و آستانهٔ admissibility؛ پیشنهاد LOG-814 هنوز سیاست نهایی نیست.
3. طراحی orchestration تراکنش فایل/DB، idempotency و جبران orphan در rollback.
4. طراحی permission-gated retrieval و audit read.
5. طراحی و اجرای تست‌های منفی و PostgreSQL raw-SQL برای immutability، cross-case isolation و failure/rollback.
6. پس از تکمیل Gateها، پیاده‌سازی محدود MediaAssets و سپس اتصال Logistics؛ OP-18 تا CI و runbook موفق، NOT QUALIFIED می‌ماند.

**CI:** در این نوبت CI اجرا نشد؛ تغییرات مستنداتی هستند. آخرین شواهد کد همچنان commit `6043ee8f66e8382219df8f017ef84a43f63c47d3` با Logistics #98 (111 تست) و Orders/Shipment #170 (165 تست) است. این شواهد Full Suite یا Production qualification نیست.



## LOG-816 — OP-18 technical refinement (2026-12-03)

- Verified current `media_assets` source: the existing Catalog image pipeline normalizes/re-encodes, creates a WebP derivative and requires rights review; it must not be reused or modified for Custody.
- Refined the boundary to a separate private-evidence capability within the existing app, reusing only the private storage foundation. Original bytes and SHA-256 remain authoritative; no derivative in V1; no public URL or storage-key exposure; private reads are authorized by Logistics and audited.
- Simplified V1 admissibility recommendation to an independently attributable physical inspection bound to the exact Shipment/handoff; a still photo is optional corroboration, never sufficient by itself. If inspection cannot be established, the case remains unresolved.
- Defined compensating file/DB orchestration and orphan reconciliation as required design constraints; no distributed transaction is assumed.
- **Open owner policy:** retention duration and legal-hold authority. Automatic purge/deletion remains disabled; this is not approval for indefinite retention.
- No code, migration, API, test or CI changed. OP-18 remains POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED.


## LOG-817 — OP-18 retention policy

- **OWNER APPROVED:** retain all case evidence while the case is open and for at least 180 days after closure.
- An active Legal Hold blocks deletion. Hold placement and release require an authorized managerial action and an immutable audit record with actor, time and reason.
- After the minimum period and only when no Hold is active, deletion may occur only by explicit managerial authorization with reason and audit; automatic purge is out of scope for V1.
- Verify no active Evidence reference before removing file bytes; preserve the audit trail separately from file-byte deletion.
- Policy gate closed; physical design and implementation remain open. No code, migration, test or CI changed in LOG-817.


## LOG-818 — OP-18 physical design draft status

- Drafted minimal physical records and boundaries; no new Django app or generic workflow engine.
- Identified critical existing-source constraint: current CourierCustodyTransfer only accepts a normal two-sided handoff. Operations reconciliation must become an explicit, constrained transfer source in the same sequence ledger; never bypass existing model/DB guards.
- Proposed narrow permissions using current Ops roles and distinct opener/evidence-recorder/resolver identities. Field-verifier authority remains unqualified and is a design blocker.
- Specified pending-intent upload, byte-preserving validation, private audited read, idempotent deletion and orphan reconciliation.
- Retention policy from LOG-817 is approved. Physical Design Freeze and Implementation Authorization remain NO-GO.
- No code, migration, test or CI changed in LOG-818.



## LOG-820 — Read-only Custody lineage source review

- **Source reviewed:** `logistics/pickup/handoff_models.py`, `handoff_services.py`, `lineage.py`, `pickup/models.py`, `pickup/services.py`, migrations `0014` and `0015`, Operations permission map, and existing handoff tests.
- **Verified:** ordinary handoff requires exact RELEASE + RECEIPT assertions; Shipment locks serialize service paths; partial unique constraint permits one open handoff; transfer sequence and predecessor constraints exist; append-only PostgreSQL BEFORE triggers are installed.
- **Existing test coverage observed (not executed now):** raw SQL guards, REVIEW_REQUIRED fail-closed, sequential predecessor chain, idempotency and concurrent initiation/assertion.
- **Gap:** DB trigger permits transfer insert while Handoff is PENDING; application service completes Handoff in the same transaction, but no deferred commit-time invariant currently proves both sides of the relationship. A direct SQL transaction could leave a PENDING Handoff with a Transfer. Add deferred constraint triggers in both directions.
- **Further design dependencies:** source discriminator NORMAL_HANDOFF / OPERATIONS_RECONCILIATION in the same sequence ledger; exact-one-source DB check; distinct Operations-resolved terminal state; unified lineage reader; deterministic migration of every existing transfer as NORMAL_HANDOFF.
- **Migration observation:** 0014 creates the transfer table; no earlier transfer rows exist to classify. Existing ShipmentCustody is genesis. Preserve all current normal handoff IDs, sequence and predecessor links.
- **Stage result:** source review complete; no code, migration, API or tests changed/run. Physical Design Freeze: NO. Implementation Authorization: NO. Current project is not production-ready.
\n\n
## LOG-821 — OP-18 proposed physical contract (documentation-only)

- One per-Shipment CourierCustodyTransfer ledger remains the only source of recognized Custody holder. Proposed source discriminator: NORMAL_HANDOFF or OPERATIONS_RECONCILIATION; exactly one source FK (ordinary Handoff XOR immutable Resolution).
- Existing Transfer identity/sequence/predecessor/from/to Courier/Assignment fields remain common and immutable. Existing rows backfill deterministically as NORMAL_HANDOFF; no synthetic Operations history.
- Proposed Handoff terminal RESOLVED is distinct from COMPLETED. COMPLETED means normal bilateral assertions only. KEEP_CURRENT_HOLDER closes without a Transfer; TRANSFER_TO_NAMED_RECEIVER emits exactly one Transfer to the receiver named by the same Handoff.
- Proposed deferred PostgreSQL constraints validate final commit state in both directions (Transfer→terminal source and terminal source→Transfer), Case/Resolution binding, source XOR, exact predecessor, sequence and same-Shipment identity. Current BEFORE guards remain mandatory.
- Canonical current-holder and Assignment-lineage readers use all Transfer source kinds in one query/projection. Shipment row lock is first lock for normal and Operations transitions.
- **Gate:** proposed specification drafted; exact SQL, permission wiring and private evidence failure/retention/restore behavior remain open. No code/model/migration/API/test changed or executed in LOG-821. Physical Design Freeze: NO. Implementation Authorization: NO. OP-18 remains unimplemented/unqualified.



## LOG-822 — OP-18 source qualification: Case-entry and MediaAssets gaps

- **REVIEW_REQUIRED entry:** no dedicated production command exists. Assertion-conflict branch attempts status update then raises inside atomic transaction (so it rolls back); tests force REVIEW_REQUIRED directly. Model save and current PostgreSQL trigger permit PENDING -> REVIEW_REQUIRED without Case/opener/reason/audit. This is an unqualified state transition.
- **Required command:** sole `open_custody_reconciliation_case` command; active DISPATCH_SUPERVISOR or LOGISTICS_ADMIN; `custody.case.open`; structured reason + narrative; Shipment-first lock; atomically create one Case and set Handoff REVIEW_REQUIRED. Deferred DB checks enforce one-to-one Case/Handoff/Shipment binding and prohibit REVIEW_REQUIRED without an OPEN Case or Case without REVIEW_REQUIRED Handoff.
- **Current Operations permissions:** only dispatch.manage, assignment.close, audit.read exist. No OP-18 permissions are wired. Proposed: Admin/Supervisor open+record inspection; Admin resolve+retention; Admin/Auditor read subject to access scope; Operator none. Resolver differs from opener and all evidence recorders.
- **MediaAssets:** existing MediaAsset workflow performs catalog image normalization/derivative generation and rights review; it lacks OP-18 case-scoped streaming, per-read audit, Legal Hold and controlled evidence deletion. PrivateMediaStorage alone does not provide those controls. Separate byte-preserving PrivateEvidenceAsset capability remains required within same Django app.
- **Gate:** no code, migration, API or test changed/run. OP-18 remains unimplemented/unqualified. Physical Design Freeze: NO. Implementation Authorization: NO.


## LOG-823 — OP-18 state-machine design qualification

- Reviewed current Handoff model/service, lineage reader and migration 0015 against the LOG-821/822 proposal.
- Confirmed current Handoff states are PENDING, REVIEW_REQUIRED and COMPLETED only. Model/BEFORE-trigger currently allow unpaired PENDING → REVIEW_REQUIRED; normal service writes Transfer before COMPLETED in one atomic transaction; no deferred commit-time source pairing exists.
- Specified proposed closed transition matrix: PENDING → COMPLETED (bilateral normal handoff); PENDING → REVIEW_REQUIRED (sole authorized Case-opening command); REVIEW_REQUIRED → RESOLVED (immutable Resolution + Case close). Case OPEN → CLOSED only with Resolution. No reopening or independent close.
- Specified atomic write sets, one shared Transfer ledger, KEEP_CURRENT_HOLDER zero-transfer semantics, exact named-receiver Operations transfer, Shipment-first common lock order and mandatory post-lock lineage/Assignment revalidation.
- Identified unresolved details: trigger SQL and migration ordering, conflict-signal routing, resolution-time Assignment eligibility, command idempotency, scoped evidence read, storage/backup recovery, adversarial PostgreSQL proof.
- **No code, model, migration, API or tests changed/run.** Physical Design Freeze: NO. Implementation Authorization: NO. OP-18 remains unimplemented/unqualified.


## LOG-824 — PostgreSQL deferred-integrity adversarial review

- Read current Handoff/Assertion/Transfer models, service and migration 0015.
- Confirmed immediate BEFORE guards enforce append-only evidence, Handoff/Assignment/Courier identity, bilateral assertion identity, and predecessor/sequence relationships.
- Confirmed no DEFERRABLE commit-time constraint trigger exists. The Transfer trigger permits insertion while Handoff is PENDING for the normal atomic service path; direct SQL can commit that Transfer without transitioning Handoff to COMPLETED.
- Confirmed PENDING → REVIEW_REQUIRED remains permitted without a Case by current model/trigger; this remains a separate invariant to close with OP-18 Case tables.
- Specified deferred trigger coverage for Handoff, Assertion and Transfer, later extended to Case and Resolution. All events must validate final persisted aggregate state by affected Handoff ID, using source-specific counts and idempotent rechecks.
- Specified final-state predicates and ten adversarial SQL scenarios, including forced-immediate constraint timing and concurrent raw writers.
- Identified concurrency limitation: service-level Shipment-first locking is not enforced by the current BEFORE UPDATE trigger because the target row is already locked. A DB privilege/serialization boundary or proven raw-writer strategy remains mandatory.
- **No code, model, migration, API or tests changed/run.** Physical Design Freeze: NO. Implementation Authorization: NO. OP-18 remains unimplemented/unqualified.


## LOG-825 — OP-18 database writer boundary qualification

- Reviewed Django DB settings, Logistics Operations membership/permission services, migration 0015, and existing disposable PostgreSQL privilege proof assets.
- Current Runtime DB identity is environment-configured (`DB_USER`; local fallback `postgres`). No Logistics-specific production role provisioning was identified in the reviewed source.
- Python `has_permission` is the current business authorization layer. Custody BEFORE triggers validate relational and principal identity facts, not the authenticated DB caller or execution of a Python permission check.
- Existing disposable proof demonstrates a candidate owner/migrator/runtime/verifier split, SECURITY DEFINER command, signed envelope and lock-coordinator experiment. It is explicitly Catalog-scoped, disposable, and not integrated into application production. Not treated as OP-18 evidence.
- Proposed narrow solution: no direct Runtime DML on OP-18 write tables; small domain-specific SECURITY DEFINER commands; signed, expiring, canonical, replay-protected command envelopes; DB-side actor/permission/reference checks; Shipment-first lock and full command transaction inside the function. Keep deferred constraints as defense-in-depth.
- Avoid a platform-wide Runtime privilege rewrite; scope the boundary to custody-sensitive tables only. Separate read access, private evidence access, migration identity and superuser trust roots.
- **No code, SQL, migration, API or tests changed/run.** No OP-18 PostgreSQL proof executed. Physical Design Freeze: NO. Implementation Authorization: NO.


## LOG-826 — OP-18 signed-command envelope proposal

- Reviewed existing Catalog Ed25519 envelope codec/signer/Django adapter and disposable PostgreSQL 18 / pgsodium proofs, plus current Logistics handoff services/models and custody guards.
- Reuse Ed25519, canonical binary encoding, detached signatures, key lifecycle, exact-envelope replay semantics and two-connection proof patterns. Do **not** reuse Catalog's `PMCATSGN` format, Catalog operation/target/scope registry or signing keys.
- Proposed Logistics-specific `PMLOGSGN` envelope with closed operation registry, typed versioned payloads, USER actor, Shipment aggregate, command UUID, random nonce, correlation UUID and database-time validity checks (candidate max 5 minutes; candidate future skew 30 seconds).
- Proposed eight fixed operations: HANDOFF_INITIATE; HANDOFF_ASSERTION_RECORD; RECONCILIATION_CASE_OPEN; RECONCILIATION_EVIDENCE_ATTACH; PHYSICAL_INSPECTION_RECORD; RECONCILIATION_CASE_RESOLVE; LEGAL_HOLD_CHANGE; EVIDENCE_DELETE_AUTHORIZE.
- No direct Transfer command: NORMAL_HANDOFF Transfer is created atomically after exact RELEASE+RECEIPT; Operations Transfer is created atomically by authorized TRANSFER_TO_NAMED_RECEIVER resolution.
- Django preflight is for UX only. PostgreSQL must independently recheck active Accounts user, current LogisticsOperationsMembership role, exact permission and immutable aggregate references. No caller-supplied role/permission is authority.
- One Runtime-callable `logistics_security.consume_signed_command(bytea, bytea)`; no direct Runtime DML on protected OP-18 tables. Append-only command ledger stores command UUID, exact envelope digest, unique nonce, key ID and durable typed outcome; exact retries return prior outcome, altered same-ID bytes and nonce reuse fail.
- Shipment is first domain row lock; command-ledger reservation is only the replay gate. Complete domain mutation and outcome commit atomically.
- Private Ed25519 seed remains outside DB in trusted application signer process; verifier stores public keys only. Full application-process compromise remains a trust-root risk. Physical presence is a human attestation, not cryptographic location proof.
- **No code, SQL, migration, API or tests changed/run.** Catalog proof is not Logistics proof. Owner approval not inferred; Physical Design Freeze: NO; Implementation Authorization: NO.

> **LOG-827 update (2026-12-03):** Source-level authorization/transaction/concurrency qualification completed. No OP-18 Case/Evidence/Resolution/Retention models, Logistics signed verifier or OP-18 permissions exist yet. Proposed role map and eight-command matrix are in canonical root docs. Two Assignment lifecycle defects: closure locks Mission/Assignment before Shipment (lock inversion), and closure treats root ShipmentCustody as current holder after later Transfers. Both must be fixed with regressions before signed-command enablement. Evidence attachment now identifies exact inspection Evidence. Legal Hold vs DELETE_PENDING, receiver eligibility, Supervisor read scope and DB role/key provisioning remain open. No code/SQL/migration/test/CI changed or ran; Physical Design Freeze and Implementation Authorization remain NO-GO.

> **LOG-828 update (2026-12-03):** Assignment close/request, Dispatch offer issue/accept, Courier Pickup arrival/receipt/reconciliation and Orders revocation consumer now acquire affected Shipment locks first (ascending PK for multi-Shipment manifests), before Mission/Offer/Assignment/PickupAttempt rows. Assignment closure derives the current holder from the latest immutable Transfer; the root ShipmentCustody is treated only as genesis evidence. A former holder whose release is proven by Transfer lineage can close; an Assignment still holding any manifest Shipment remains CLOSING. Regression test_assignment_closes_after_custody_transfers_out_of_its_root_lineage added. Workflow path filters now include the touched files. Logistics Validation #99 passed (112 tests); Orders Logistics Focused Validation #171 passed (166 tests). Django configuration and migration consistency checks passed. No model/migration/SQL or OP-18 signed command changed. Physical Design Freeze and Implementation Authorization remain NO-GO.

> **LOG-829 update (2026-12-03):** Source-only qualification found (1) a possible real deadlock in sibling Orders revocation recovery because sibling Inbox rows are locked after Shipment/Mission/Assignment, (2) missing receiver eligibility revalidation at handoff completion, (3) predecessor mismatch can leave REVIEW_REQUIRED without Case, and (4) no dedicated Logistics integration/recovery tests or CI path inclusion. No source/model/migration/SQL/test/workflow changed; no CI ran. Required lock order, Assignment predicates, recommended Evidence read scope and deletion-claim owner gate are documented in LOG-829. Physical Design Freeze and Implementation Authorization remain NO-GO.

> **LOG-830 update (2026-12-03):** Implemented the recovery Inbox-set-first lock protocol, handoff receiver eligibility revalidation, source CLOSING semantics and fail-closed predecessor mismatch. Added focused handoff regressions and updated CI path triggering for recovery.py. A real two-connection PostgreSQL recovery regression and CI result are still outstanding; no OP-18 physical schema/migration was introduced. Physical Design Freeze and Implementation Authorization remain NO-GO.

> **LOG-831 update (2026-12-03):** Added a centralized deterministic recovery Inbox lock helper and a real PostgreSQL two-connection concurrency regression. The test intentionally supplies the same Inbox set in opposite order and asserts both transactions complete using the same PK-sorted lock order. No CI run is currently observable for the HEAD, so CI success is not claimed. No OP-18 schema/migration change. Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-832 — Recovery/Handoff lock-order audit and CI qualification gate (2026-12-03)

**Source audit completed; no new code/schema/migration change in this slice.**

### Lock-order audit result

Reviewed the current implementation paths for:
- `logistics/integrations/recovery.py`
- `logistics/integrations/consumer.py`
- `logistics/missions/assignment_services.py`
- `logistics/pickup/handoff_services.py`

The qualified common domain order remains **Shipment → Mission → Assignment → Pickup/evidence**, with deterministic ascending PK ordering for multi-row sets. The recovery path intentionally adds a complete deterministic **Inbox-event set lock before the domain aggregate** because sibling Inbox rows are part of its cross-event serialization boundary. The audit did not identify a new cross-path lock inversion in the reviewed code.

The recovery helper now locks the complete candidate Inbox set in ascending PK order; the subsequent Shipment/Mission/Assignment/Pickup/evidence acquisition follows the established order. Late sibling events are deliberately left for a subsequent recovery pass rather than being locked after the domain lock set.

Handoff paths lock Shipment before Assignment state used for completion. Assignment lifecycle paths lock the complete sealed-manifest Shipment set before Mission/Assignment. Re-entry into the same Shipment lock inside an already-held transaction is intentional and does not create a cross-transaction inversion.

### CI qualification

GitHub Actions was queried for the exact current documentation HEAD:
`1f675d38cd53580a31daebbba256ec327a47a898`.

No push workflow run was observable for that exact commit at this review point. Therefore **CI PASS is not claimed**. The PostgreSQL two-connection regression added in LOG-831 remains an unverified CI gate until GitHub executes/reports it.

### Remaining OP-18 gate

The Legal Hold versus committed deletion-claim cutoff remains an owner-policy decision and is **not implemented**. Physical Design Freeze therefore remains **NO**, and Implementation Authorization remains **NO-GO**.

### Next bounded action

Wait for/observe CI on the exact tested code HEAD. If CI is green, perform the final OP-18 physical-design package review covering deferred PostgreSQL constraints, command trust boundary, permission/separation-of-duties, evidence access/retention and adversarial concurrency proof. No implementation beyond already-authorized bounded corrections is implied by this audit.


## LOG-833 — CI trigger qualification and final lock-order gate (2026-12-03)

The lock-order audit from LOG-832 remains clean. No new application code or database schema change was required.

### CI trigger qualification

The current `main` history after the tested code HEAD `90d08b5556312c897a8ecac517500fc697cc1c0c` consists of documentation commits plus the CI workflow-path correction in LOG-833. The previous root-document commits did not trigger the Logistics validation workflow because the workflow path filter did not include the root architecture/status documents.

LOG-833 corrected that workflow path filter so changes to the nine root release-gate documents trigger the same PostgreSQL-backed Logistics validation workflow.

**CI PASS is still not claimed at this exact documentation update point.** GitHub Actions must execute the newly triggered run and report its result before the PostgreSQL concurrency gate is considered qualified.

### Design conclusion

The Recovery/Handoff lock-order audit has no newly identified inversion. The remaining work is therefore verification/qualification rather than another speculative concurrency redesign.

Physical Design Freeze remains **NO** until:
1. the PostgreSQL validation workflow reports green for the current release-gate state; and
2. the unresolved Legal Hold/deletion-claim policy receives the owner's final decision.

Implementation Authorization remains **NO-GO** until that freeze gate is explicitly closed.


## LOG-834 — Implementation status after CI failure analysis (2026-12-03)

CI run #116 on 25b6a51a1a840f604b0997124a9095836caba9ea completed with 115 tests and six errors. The failures were diagnosed and corrected in two commits:
- Recovery code: 31ffbbf60221b3db6260d4902e0756a28d100bbf.
- Handoff regression test: 450a0336c78e34329c4ecfc541ece3b890d21dc7.

The PostgreSQL two-connection recovery lock-order test passed in run #116. The five Recovery failures came from using the public Shipment reference as a relational PK; the sixth came from a test directly saving Assignment status instead of using the approved lifecycle service.

**Current validation status: PENDING** for repaired HEAD. No CI PASS is claimed until the new run completes successfully. No migration/schema changes.

## Latest verification — LOG-834 / CI #127 (2026-12-03)

GitHub Actions **Logistics Validation #127** completed successfully for exact HEAD `4ed2e2884ac125b260282b4efe7fa5e6e4c109a9` (run ID `47009329075`; job ID `143925172107`). The job passed Django configuration checks, `makemigrations --check --dry-run`, and the PostgreSQL-backed Logistics test suite: **115 tests passed** (39.442s), including `test_two_postgresql_recovery_lockers_use_one_deterministic_inbox_order`. The workflow used PostgreSQL 18.6 with PostGIS.

Scope qualification: this is the Logistics Validation workflow only. It is **not** evidence that the full repository suite, a new Orders-focused workflow, production deployment, or end-to-end pilot qualification has passed. The LOG-834 Recovery/Handoff repairs are now CI-verified on this exact HEAD. No schema/migration change was part of those repairs.

Next bounded action: synchronize root-document status, then complete the OP-18 physical-design review. Physical Design Freeze remains **NO** and Implementation Authorization remains **NO-GO** pending the outstanding design gates and owner decision on the Legal Hold/deletion-claim cutoff.


## Latest owner decision and CI — 2026-12-03

OP-18 Legal Hold/deletion-claim cutoff is now **OWNER-APPROVED**: committed `DELETE_CLAIMED` is the V1 point of no return; a Hold committed before it blocks deletion, while a new Hold after it is rejected and audited. The claim is permitted only after retention, no-Hold/no-reference and explicit managerial-authorization checks. External byte deletion is outside DB locks, idempotent/retryable, and confirmed separately by `FILE_DELETED`. LOG-817's 180-day minimum, open-Case retention, managerial authorization and no-auto-purge policy remain unchanged. This decision does not grant implementation authorization.

Logistics Validation #128 passed on HEAD `8feb5e43793e959d1630808cd651727e163e1f57`: 115 tests (49.789s), Django configuration and migration consistency checks, PostgreSQL 18.6 + PostGIS. Run `47011303151`, job `143929574152`. Logistics-only validation; no Full Suite/Production claim. OP-18 Physical Design Freeze remains **NO** pending final physical-design proof; Implementation Authorization remains **NO-GO**.


## OP-18 LOG-835 source-audit status (2026-12-03)

Read-only audit confirms OP-18 remains design-only: no Case/Evidence/Resolution/Hold/PrivateEvidenceAsset, no custody.* permissions, no Logistics command key/replay ledger, and no Runtime DML isolation. Migration 0015 contains immediate BEFORE guards only, not deferred commit-time source/state symmetry. Existing Handoff ORM paths do not yet conform to the proposed common lock order: initiation locks Shipment → Handoff idempotency → Custody lineage → Assignment; assertion locks Shipment → Handoff → Assertion row → Assignment/Transfer; neither explicitly locks Mission. This is a conformance gap/potential inversion surface, not a reproduced deadlock.

The approved DELETE_CLAIMED cutoff stands. The shared lock/recheck protocol must cover Case, all in-scope Evidence, and private-asset metadata across Hold, attach/detach, closure, authorization, claim and acknowledgement. External deletion remains idempotent and outside DB locks; FILE_DELETED requires positive confirmation. Access policy remains a proposal pending owner approval: Admin all, Auditor read-only all, Supervisor opener/recorder only, Operator denied; failed read-audit append fails closed.

Freeze blockers: unified lock protocol and Assignment closure integration; deferred PostgreSQL final-state constraints; owner approval of Evidence read scope; Logistics key/replay/DB-role lifecycle; private evidence worker/outbox/backup recovery; Logistics-specific PostgreSQL 18 adversarial proof. No implementation or tests were run. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## OP-18 owner decision — Evidence access policy (2026-12-03)

**OWNER APPROVED.** The owner approved the following least-privilege V1 policy:
- `LOGISTICS_ADMIN`: may read all OP-18 Case Evidence; mutations remain limited to explicit command permissions.
- `LOGISTICS_AUDITOR`: read-only access to all Evidence and associated audit records.
- `DISPATCH_SUPERVISOR`: may read Evidence only for Cases they opened or for which they recorded immutable Evidence/inspection; no separate Case-assignment subsystem is introduced in V1.
- `DISPATCH_OPERATOR`: no OP-18 Evidence read or write access.

Every Evidence access attempt must be access-audited. If the audit append fails, access fails closed before any bytes are returned. This is an owner-approved policy decision, not an implemented capability or a Freeze/Implementation authorization.


## CI #130 result (2026-12-03)

Workflow run #130: [Logistics app checks](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47012259398), run ID `47012259398`, job ID `143932851688`, commit `bdc0f9cb34f21931ff6a2393a42150d2b423b016`. Result: **completed / success**. Python 3.14.10; PostgreSQL 18.6 with PostGIS 3.6; Django configuration check PASS; migration consistency check PASS; Logistics test suite **115 tests, OK, 36.789s**. The suite includes the existing competing-handoff, concurrent RELEASE/RECEIPT, idempotent assertion replay, and PostgreSQL two-connection recovery lock-order tests. CI emitted expected database error log entries from negative-path guard tests; the test suite passed. This is the existing Logistics app validation workflow, not OP-18 feature qualification, not a full-platform suite, and not Production/Pilot qualification. No OP-18 code was introduced by this documentation-only change.

## LOG-837 — Custody/Assignment lock-graph source audit (2026-12-03)

**Scope:** read-only audit of the current `main` source at `1fb265d60ee6cb1b30c61ee6beabe495ebc925e5`; no application code, migration, SQL, API, or tests were changed or executed in this stage.

**Confirmed existing paths:** Pickup and Assignment closure/request paths use ascending Shipment PKs, then Mission, then Assignment. Dispatch offer issue/accept uses Shipment(s) then Mission then Offer/Assignment. The Store handover writer has its own order (Order → VendorOrder → Store → Fulfillment Authorization → Readiness/Nomination → StorePackageHandover); the Logistics receipt path reaches the Store handover only after Shipment → Mission → Assignment → PickupAttempt. The inspected Store writer does not lock Logistics Shipment/Mission/Assignment rows, so no reverse edge was found in that pair of paths.

**Custody-path divergences:** Handoff initiation locks Shipment, then idempotency/Handoff and Custody lineage, and only later the receiving Assignment; it does not explicitly lock the involved Mission rows. Assertion recording locks Shipment and Handoff before its replay/assertion rows; its completion helper then locks source/receiver Assignments and the latest Transfer. In addition, `ShipmentCustody.select_for_update().select_related("assignment")` and Handoff `select_for_update()` queries joined to Assignment/Custody can implicitly lock joined rows unless lock targets are scoped. Thus the effective lock set/order is broader and less explicit than the source line order suggests. This is a lock-order conformance gap, not a reproduced deadlock.

**Recommended common domain order (design proposal, not yet implementation authorization):** (1) for privileged Operations commands only, lock and re-check the authenticated Accounts User and its Logistics Operations Membership before domain locks; (2) lock all involved Shipment rows in ascending PK order; (3) all involved Mission rows in ascending PK order; (4) all involved Assignment rows in ascending PK order; (5) PickupAttempt/Receipt and any Store-side handover row required by that command, in the existing scoped order; (6) Custody root and existing Transfer lineage rows in deterministic order; (7) Handoff rows; (8) assertion and OP-18 Case/Resolution/Retention rows; (9) private-evidence asset metadata rows. For initial Pickup, create the root Custody only after its PickupAttempt, Store handover and CourierReceipt prerequisites have been locked/validated; for a Courier-to-Courier Handoff, lock the existing Custody/Transfer lineage before the Handoff and its Assertions. Re-read eligibility and lineage predicates after acquiring the complete relevant lock set. Keep external storage/network I/O outside domain locks.

Use `select_for_update(of=("self",))` whenever joined objects are only being loaded and are not deliberately part of the lock set. This applies not only to the Custody-root and Handoff queries identified above, but also to Assignment queries joined to ManifestRevision. Explicitly lock any joined Mission/Assignment/Custody rows at their designated phase rather than relying on ORM join-lock side effects. Inserts also invoke PostgreSQL FK checks (KEY SHARE on referenced parent rows); the design must account for these implicit FK locks and keep parent rows acquired in the same canonical order before child inserts.

**Authorization race:** `has_permission()` currently reads Membership without `FOR UPDATE`, and Assignment closure checks that permission after domain locks have already been acquired. Membership grant/update serializes active-admin rows and target Membership rows, but does not acquire Logistics domain locks. A privileged OP-18 command therefore needs a fresh, locked User/Membership authorization check before Shipment locks; otherwise a concurrent membership deactivation/demotion may race with command authorization. The Accounts User active flag is also not locked by the current permission helper. No Logistics signing-key registry or key-revocation ledger exists in the audited source; that remains a separate OP-18 design item.

**Status:** source graph reviewed; common ordering is a recommended target, not an approved physical design. Physical Design Freeze remains **NO** and Implementation Authorization remains **NO-GO**. Next design work: map every OP-18 command and all normal Custody writers onto this order, resolve any remaining cross-module lock edges, then specify the deferred PostgreSQL invariant matrix. No new CI result is claimed for this documentation update.


## LOG-839 — Cross-module lock graph audit (2026-12-03)

Read-only source audit performed against `5ba22d4ce4fcae0c6a845d0e97a877379c8b0952`. CI run [47014225540](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47014225540) passed the existing Logistics workflow: Django checks PASS, migration consistency PASS, PostgreSQL 18.6/PostGIS Logistics tests **115 PASS** (49.57s). This is not OP-18 qualification.

The audit found: (1) Accounts UserAdmin can directly edit `User.is_active`; no shared Accounts deactivation service/lock protocol was found. Operations permission reads Membership without row locks, and membership grant/update does not lock actor/target User rows. (2) Store/Orders use Order → VendorOrder → Store → Authorization → Store evidence ordering; Shipment stores source identities as scalar refs, while StorePackageHandover uses Store/Authorization FKs. (3) Orders shipped-state verification locks Shipment then Custody through a joined `select_for_update()` query without explicit `of=("self",)`, expanding the lock scope to related PickupAttempt/Receipt/Assignment rows. (4) Normal Custody root, Courier Handoff and Transfer writers were enumerated; Handoff/Assertion paths still diverge from LOG-838 phase order and use joined locking without explicit scope. (5) Migration 0015 has immediate BEFORE guards, but no deferred commit-time check enforcing Transfer insertion and Handoff COMPLETED transition as one symmetric terminal outcome.

These are design/lock-scope gaps, not a reproduced deadlock. No code, migration, SQL, API or tests changed or ran. **Physical Design Freeze: NO; Implementation Authorization: NO-GO.** Next gate is the complete canonical User/Membership + cross-module FK lock graph and exact deferred PostgreSQL invariant matrix.


## LOG-840 — Deferred PostgreSQL invariant matrix (proposal only)

LOG-840 consolidates the existing OP-18 decisions into a final-transaction matrix: PENDING = no Case/Resolution/Transfer; REVIEW_REQUIRED = exactly one OPEN Case and no Resolution/Transfer; COMPLETED = exactly one NORMAL_HANDOFF Transfer with exact RELEASE+RECEIPT; RESOLVED + KEEP_CURRENT_HOLDER = one closed Case/Resolution and zero Operations Transfers; RESOLVED + TRANSFER_TO_NAMED_RECEIVER = one closed Case/Resolution and exactly one Operations Transfer to the Handoff's named receiver. It also specifies source XOR, source uniqueness, same-Shipment binding, exact predecessor/sequence continuity, Case/Resolution cardinality and deferred trigger coverage for Handoff, Assertion, Transfer, future Case and Resolution tables.

The deferred triggers are defense-in-depth only: they do not authenticate actors or guarantee Shipment-first locking against arbitrary SQL. The bounded signed-command/Runtime-DML boundary remains a separate requirement. Positive, negative and two-connection PostgreSQL 18 scenarios are listed for a later qualification stage. No schema/code/SQL/migration/API/tests changed or ran. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-841 — Authorization and writer-boundary audit (2026-12-03)

Audit base `70ee6a1ddd12603de0246f8e39af136db59da610`; exact-commit CI run [47015619643](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47015619643) passed Django checks, migration consistency and **115 Logistics tests** on PostgreSQL 18.6/PostGIS. This is not OP-18 or least-privilege Runtime qualification.

LOG-841 found: Accounts UserAdmin changes `is_active`/`is_superuser` without a shared row-lock lifecycle service; permission checks use stale actor state and unlocked Membership; Membership grant/update does not lock User rows; privileged Assignment closure and recovery authorize after domain locks; recovery locks only the triggering Shipment before Mission/Assignment and later invokes a helper that locks the rest of the manifest, reopening the LOG-829 late-lower-phase lock problem. Recovery evidence lock order is inconsistent between main path and evidence-manifest helper. Handoff initiation/assertion also remain out of canonical phase order; Assignment closure does not lock the complete Custody lineage.

LOG-841 defines a proposed A0 security prelude, A0-I Inbox/Authorization event prelude and B/C1/C2/D/E/F/G/H/I domain order, including MissionOffer as C2 before Assignment. It also confirms that Migration 0015's immediate guards do not authenticate raw SQL or guarantee Shipment-first locking. No Logistics signed verifier/key registry/replay ledger/Runtime DML isolation exists. CI uses PostgreSQL superuser credentials and does not prove least-privilege Runtime behavior. Catalog-scoped proof is not Logistics evidence.

Remaining blockers: account reactivation/membership retention semantics; shared User/Membership lifecycle protocol; recovery lock correction; exact signed command registry and protected write-set inventory; Logistics-specific Runtime grants/verifier/key lifecycle; PostgreSQL 18 privilege and two-connection adversarial tests. No code, SQL, migration, API, role/grant or tests changed/run. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-842 — Current architecture and implementation status (2026-12-03)

**Repository:** `reza-bagheri66/LOGISTICS`, branch `main`.
**Exact baseline HEAD before this documentation update:** `88f4945da5d4f26081aa081502e3c6a1088b9f95`.
**Latest exact-HEAD validation:** Logistics Validation #137, run [47017247978](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47017247978), job 143949701160 — success. Django configuration PASS; migration consistency PASS; PostgreSQL 18.6/PostGIS Logistics suite **115 tests PASS** (58.113s).

### Completed in LOG-842 (documentation/source review only)

- Mapped eight LOG-826/827 commands to intended domain write sets and distinguished writes from read-lock/revalidation sets.
- Identified Mission, MissionOffer and MissionAssignment as protected Custody-affecting lifecycle writers outside the eight-command OP-18 registry.
- Reconciled A0/A0-M account authority locking and recorded account deactivation/reactivation as owner-open.
- Identified two logical-model issues: append-only Evidence attachment and unified lineage for normal vs Operations Custody transfer.

### Existing source facts

- Normal Handoff/Assertion/Transfer models exist; OP-18 Case/Evidence/Resolution/Hold, Logistics signing keys, replay ledger and Runtime DML isolation do not.
- Accounts UserAdmin still directly edits security fields; permission helper reads stale actor state/unlocked Membership; membership management does not lock actor/target User rows.
- CI #137 is existing Logistics validation, not least-privilege Runtime, OP-18, full-platform or production qualification.

### Remaining blockers

1. Owner decision on account deactivation/reactivation and Membership suspension/retention.
2. Recovery complete-manifest Shipment locking and authorization-before-Inbox/domain ordering.
3. Canonical lock conformance for all Custody/Handoff/Assignment writers, including joined-row scope and PostgreSQL FK lock effects.
4. Evidence attachment and unified Custody lineage physical design.
5. Logistics signer/verifier/key/replay lifecycle, Runtime DML denial and owner/migrator/verifier grants.
6. Deferred final-state PostgreSQL constraints and Logistics-specific PostgreSQL 18 privilege/two-connection proof.
7. Independent security review.

**Physical Design Freeze: NO. Implementation Authorization: NO-GO.** No code, SQL, migration, API, grants or tests changed/run in LOG-842.


## LOG-843 — Accounts / Logistics Membership policy decision (2026-12-03)

**Owner policy: APPROVED / CLOSED.** On Accounts deactivation, suspend the existing Logistics Membership atomically while retaining the Membership row and role history. On Accounts reactivation, restore Accounts login only; do not restore Logistics authority. A platform superuser must explicitly reactivate the retained Membership after the target Accounts User is active. Effective authority requires both User and Membership active.

**Implementation status: NOT IMPLEMENTED.** Shared A0-M User-then-Membership lock protocol, atomic transaction, explicit reactivation authorization, last-effective-Admin invariant and concurrency qualification remain outstanding. No code, SQL, migration or grant changes were made under LOG-843. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-844 — Protected Mission / Offer / Assignment writer audit (2026-12-03)

First-pass read-only audit completed for Mission planning, Offer issuance/acceptance, Courier closure request, Operations closure and Orders revocation recovery. Source-level gaps:
- Shipment locks in Mission planning have no explicit PK order.
- Offer acceptance locks competing MissionOffers after creating Assignment (C2/D inversion).
- Courier closure trusts stale in-memory Accounts User active state before A0.
- Operations closure performs unlocked permission lookup after domain locks.
- Recovery locks Membership after domain locks and may acquire sibling manifest Shipments late through nested closure helper.

No production deadlock is claimed; no two-connection test was run. Next: audit remaining Pickup/Handoff/Inbox writers and PostgreSQL FK lock edges, then finalize a single lock graph and safe prelocked helper contracts. LOG-843 account policy is owner-approved but not implemented. No code/SQL/migration/API/grant/test changed in LOG-844. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-845 — Pickup / Handoff / Inbox audit status (2026-12-03)

**Completed:** first-pass read-only audit of Pickup, Courier Handoff, Orders Inbox receive/consumer/dispatch, Orders Authorization read port, Outbox lease transitions, Orders recovery and Store handover evidence writers.

**New confirmed blockers:**
- Courier Pickup/Handoff entrypoints trust the in-memory Accounts User active flag; A0 locked User revalidation is absent.
- Handoff initiation/assertion violate the target phase order through joined Assignment locks and late Assignment acquisition; Mission rows are not explicitly locked.
- Recovery authorizes Membership after domain locks, does not prelock the complete manifest Shipment set, and has inconsistent evidence subphase ordering.
- Recovery must include the exact Fulfillment Authorization in A0-I and prelock all sibling Inbox events before B.
- FK KEY SHARE effects are only mapped from the inspected model/service relations; complete PostgreSQL constraint-catalog verification remains open.

**Aligned path:** normal Inbox consumption currently follows Inbox event → Orders Fulfillment Authorization → Shipment → Mission → MissionOffer → Assignment → PickupAttempt. This is not a full least-privilege or deadlock qualification.

**Validation:** Logistics Validation #161, run [47019343102](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47019343102), exact HEAD `ad35ab715728cf0fb22ab252e773aa51e008b088`, completed successfully. Job steps for Django configuration, migration consistency and Logistics tests all completed successfully. This validates the pre-LOG-845 code HEAD only; no tests were run for this documentation/source-audit stage and it is not OP-18, Runtime privilege, full-platform or production qualification.

No code, SQL, migration, API, grants or tests changed/run in LOG-845. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-846 — Unified lock graph design progress (2026-12-03)

**Completed:** consolidated a single target lock order and prelocked-helper contract across OP-18, Mission/Offer/Assignment, Pickup/Handoff, Orders Inbox/Recovery and Stores evidence.

Canonical order: A0-K → A0-U → A0-M (privileged only) → A0-R → A0-I → B → C1 → C2 → D → E1 → E2 → E3 → F → G → H → I. Exact phase definitions, writer crosswalk and non-claims are in LOG-846 of `LOGISTICS_ARCHITECTURE.md`.

**Key resolutions at design level:**
- A0-M precedes A0-I and every domain lock in privileged Recovery.
- Complete Manifest Shipment set is locked at B before Mission/Assignment.
- All competing Offers are locked at C2 before Assignment writes at D.
- Pickup evidence now has one target E sub-order: PickupAttempt → Store evidence → Courier attestation/receipt → Custody.
- Handoff must lock Shipment/Mission/Assignment before Custody/Handoff/Assertion; joined relations must not be implicitly locked in a later phase.
- Internal helpers consume exact prelocked scopes and cannot acquire/expand locks.
- Stores and Orders Outbox retain explicit module/transport boundaries.
- FK KEY SHARE implications are mandatory in the future catalog-backed parent/child map.

**Validation:** CI #163, run [47020330740](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47020330740), exact pre-LOG-846 HEAD `63eaeb8686f2c3673ee56fe12e381a6c6f18dd02`, completed successfully. This is existing Django configuration, migration consistency and Logistics test validation; no tests were run for LOG-846 and it does not qualify the proposed graph.

No code, SQL, catalog query, migration, API, grants or tests changed/run in LOG-846. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-847 — FK model/migration crosswalk and lock-graph refinement (2026-12-03)

**Completed:** read-only crosswalk of custody-critical model declarations and relevant migrations for Logistics, Accounts, Orders and Stores. Model-declared FK edges and scalar-reference boundaries are recorded in LOG-847 of LOGISTICS_ARCHITECTURE.md.

**Important correction:** new CourierCustodyTransfer has a required FK to Handoff. Existing lineage parents are F0; Handoff G; Assertions/Case/Resolution H1; new Transfer append H2; private assets I; audit/outcome append J. Refined global order: A0-K → A0-U → A0-M → A0-R → A0-I → B → C1 → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J.

**Cross-module finding:** Store evidence rows use real FKs to Store, Fulfillment Authorization and Accounts User, but Shipment/PickupAttempt refs are scalar. Logistics Shipment source refs and Inbox Authorization refs are also scalar. The inspected Store writer and Logistics receipt path have no direct reverse parent-row lock edge.

**Remaining:** live PostgreSQL catalog comparison, exact FK attributes, deferrability/validation, unique/partial index waits and full writer wait-for diagrams. No code/SQL/catalog query/migration/API/grants/tests changed/run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-848 — Per-writer wait-for and lock conformance audit (2026-12-03)

**Completed:** read-only transaction sequence diagrams and source conformance classification for Mission/Offer, Assignment, Pickup, Handoff, Orders Inbox consumer and Operations Recovery.

**New refinement:** C1R ManifestRevision is required after C1 Mission and before C2/D because MissionManifestRevision is a mutable-until-sealed FK parent for ManifestItem/Offer/Assignment. Refined graph: A0-K → A0-U → A0-M → A0-R → A0-I → B → C1 → C1R → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J.

**Confirmed defects:** C2/D inversion in Offer acceptance; E3/E2 inversion in Pickup receipt replay path; Handoff joins implicitly lock D/F0 at G and later reacquire D/F0 after H1; Handoff replay lock is acquired before F0; Recovery's A0-M follows B/C1/D, B is not complete Manifest set, E3 precedes E2, and nested helper may reacquire earlier phases. Courier entrypoints lack A0-U. Normal Inbox consumer is PARTIAL pending exact Authorization locking.

No production deadlock is claimed/reproduced. No code, SQL, live catalog query, migration, API, grants or tests changed/run. OP-18 remains NOT IMPLEMENTED / UNKNOWN. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-849 — Manifest and PostgreSQL trigger audit (2026-12-03)

**Completed:** read-only review of Mission manifest creation/models/migration and PostgreSQL custody trigger migration 0015.

**Confirmed gaps:**
- Mission planning Shipment SELECT FOR UPDATE has no explicit PK ordering.
- C1R ManifestRevision is not separately locked by Offer issue/accept.
- ManifestItem Python seal checks are not backed by a PostgreSQL manifest trigger in inspected migrations; DB-level immutability is UNKNOWN pending Runtime grants/guard design.
- Migration 0015 triggers acquire Shipment B→Handoff G for Handoff/Assertion/Transfer INSERT, but Handoff UPDATE does not explicitly acquire Shipment B.
- Custody triggers do not authenticate the database client or supply A0/C1/C1R/D/F0 locks.

No implementation or test was performed. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-850 — Transaction-root / PrelockedScope design status (2026-12-03)

**Completed:** defined the sole lock-coordinator rule, preflight/acquisition algorithm, immutable PrelockedScope fields, helper restrictions, Handoff initiation/assertion sequence and Recovery transaction-root sequence.

**Design rule:** helpers never lock, expand scope, acquire earlier phases, use unscoped joined FOR UPDATE, open separate transactions or call public transaction roots. One outer transaction root discovers complete sets, locks sorted phases, revalidates and supplies the scope.

**Recommendation only:** database immutability/aggregate triggers plus Runtime DML denial, with separate owner/migrator/verifier roles. No owner physical-design approval has been given.

No source/schema/grant/test changes. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-851 — Handoff and Recovery conformance status (2026-12-03)

**READ-ONLY AUDIT COMPLETE / SOURCE GAPS CONFIRMED / NO IMPLEMENTATION AUTHORIZATION.**

Audited current `main` at parent `bbbbefeb32e3dadfd25f75f9432e3e7d0933cd0b`. Confirmed:
- Handoff initiation: stale actor check; G replay before F0/D; implicit Assignment lock through Custody join; missing explicit C1/C1R; receiver Assignment acquired after G.
- Handoff assertion: G joined-row lock leakage; H1 then D/F0 late locks in completion; missing explicit C1/C1R; defensive unpaired REVIEW_REQUIRED branch.
- Recovery: A0-U/A0-M missing or late; exact Authorization lock unresolved; only triggering Shipment at B; no explicit C1R; E3 before E2; manifest evidence builder re-locks E1 after later phases; nested public closure root reacquires B/C1/D.
- CI #168 for exact parent HEAD `bbbbefeb32e3dadfd25f75f9432e3e7d0933cd0b` passed. This is baseline Logistics validation only, not a LOG-851 test or OP-18 qualification.

**Next bounded work:** specify the exact A0-I Authorization row-lock owner/contract and Courier attestation event serialization; finish the migration/model/trigger/unique-index catalog map; then consolidate the complete per-writer wait-for matrix and adversarial PostgreSQL 18 test specification. Keep code, SQL, migration, API, grants and test execution blocked until the separate Physical Design Freeze and explicit Implementation Authorization gates are satisfied.

No source/schema/test/workflow changes in LOG-851. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-852 — A0-I and Orders cross-module lock audit (2026-12-03)

**SOURCE AUDIT COMPLETE / NORMAL CONSUMER A0-I CONFIRMED / RECOVERY AND COURIER GAPS REMAIN.**

- Confirmed: normal Inbox consumer locks event then the exact Orders Authorization row through read_fulfillment_authorization_lifecycle_for_logistics(); the read port requires atomic context and locks Authorization without joined parent rows.
- Recovery: candidate Inbox set is locked, but exact Authorization is not; add the Orders read port before B.
- Courier reconciliation attestation: currently reads matching Inbox event via non-locking .exists() after B/C1/D/E1; no A0-U refresh or A0-I event lock. Pre-discover/lock exact event set and Authorization before B.
- Orders shipped-status writer: B then an unscoped Custody select_for_update().select_related(PickupAttempt, Receipt, Assignment), then Store handover E2; potential D/E1/E3/F0-before-E2 inversion.
- Orders cancellation writer: unscoped StorePackageHandover.select_for_update() through Authorization/VendorOrder joins; potential E2/A0-I inversion.
- Store handover/non-handover writer prefix is Order→VendorOrder→Store→Authorization; no reverse Shipment lock found in inspected paths.

CI #169 passed on exact parent HEAD 610f91fd521f7404f3f600d5434cfc9eb986403e. It does not validate the new source findings or PostgreSQL lock behavior.

**Next bounded work:** capture/qualify generated SQL and lock targets for the two Orders status paths; settle self-only versus non-locking read candidates; complete the cross-module wait-for graph and PostgreSQL 18 two-connection test specification. No code/schema/test change in LOG-852. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-853 — Cross-domain lock audit status (2026-12-03)

**Completed:** read-only source audit of Orders status transitions, Orders Authorization read port, Stores readiness/handover/non-handover writers, Logistics Courier receipt/reconciliation attestation and Recovery. The cross-domain writer matrix, source-level lock-target risks and PostgreSQL 18 adversarial scenario list are recorded in LOGISTICS_ARCHITECTURE.md.

**Confirmed source facts:**
- Store evidence writers use Order → VendorOrder → Store → FulfillmentAuthorization before Store-owned evidence rows.
- Courier receipt uses Shipment → Mission → Assignment → PickupAttempt → exact Store handover before receipt/Custody inserts.
- Normal Inbox consumer locks Inbox Event then the exact Authorization through the Orders-owned read port.

**Open gaps / qualification limits:**
- Recovery does not lock exact Authorization through the Orders read port and still has incomplete manifest/evidence scopes and nested closure lock expansion.
- Courier reconciliation attestation checks Inbox with a non-locking existence query after domain locks.
- Orders shipped/cancelled proof paths use joined select_for_update() queries without an explicit self-only target. Exact emitted SQL and runtime lock scope have not been captured.
- FK KEY SHARE, unique-index waits and trigger-acquired locks have not been exhaustively verified against a live PostgreSQL 18 catalog.
- No two-connection test was implemented or run; no live deadlock has been reproduced.

**CI:** #170 passed for exact HEAD 5e58b81b876585fbd02a4f0de23877a39ddaa38f before this documentation-only update. The next documentation commit requires its own CI run; no result is claimed yet.

No source, model, migration, SQL, API, grants, tests or workflow changed. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-854 — Migration audit status (2026-12-03)

Migration-source inspection across Accounts, Orders, Stores and Logistics is complete. Confirmed scalar-vs-FK boundaries, OneToOne/partial-unique wait edges and three Logistics custody triggers. Open: live PostgreSQL 18 catalog capture (pg_constraint/pg_trigger/pg_proc/indexes), actual FK actions/deferrability/validation, and generated SQL lock targets. No code/schema/test changed or run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


### LOG-854 addendum

The remaining Accounts/Stores migration files were checked as well: Vendor/User, Store/Vendor, UserAddress/User, StoreWeeklyHours/Store, StoreEditRequest/Store and actor references, and StoreCategory relationships are now included in the source-level crosswalk. No additional runtime trigger definitions were found in these migrations.


## LOG-855 — Live catalog evidence gate

The exact read-only PostgreSQL 18 catalog query pack and Django SQL-compilation evidence requirements are now documented in LOGISTICS_ARCHITECTURE.md. They have not been executed because no live PostgreSQL 18 database/catalog session is available in this review context. Migration-source findings remain provisional until the deployed catalog and generated SQL are captured. No tests or implementation changes were made. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-856 — Canonical documentation reconciliation (2026-12-03)

**Completed:** the initial root-document reconciliation was followed by the full LOG-856 evidence capture and PR #3 implementation. Local PostgreSQL 18.6/PostGIS 3.6.2 migrations and catalog were inspected; exact Orders SQL and query plans were captured; PR #3 narrowed the CANCELLED and SHIPPED row-lock targets and added regression tests. PR #3 merged at `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`.

**Current evidence boundary:** Full Suite run `47110835411` passed on tested PR head `0e2888ac84c38e909139ba6c9f66ab50c7a282c3` (1,031 tests; GEO skipped). Workflow-policy run `47132483380` passed on `c9e7a4e046eb9033433d96555743e09c63e9911f`. The live catalog, applied local migrations and exact Orders SQL capture are complete for the inspected development database. Recovery/Courier A0-I, the complete per-writer wait-for graph, adversarial two-connection qualification and trigger-behavior tests remain open. Three unvalidated constraints remain in Accounts/Stores/Catalog; none were found in Logistics.

**Next bounded work:** close the Recovery/Courier A0-I serialization gaps in the consolidated wait-for graph, map all explicit and implicit writer lock edges (including FK and trigger effects), then derive the minimal adversarial two-connection matrix. Do not repeat the completed catalog capture or Orders SQL compilation absent contradictory evidence.

No owner policy decision or Physical Design Freeze is made by this evidence update. OP-18 remains unimplemented/unqualified. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work. See `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`.


---

## LOG-855 — Recovery / Assignment / Courier lock-scope implementation outcome (2026-12-03)

**IMPLEMENTED / MERGED / REQUIRED CI PASS.** The implementation package in `LOG-855_IMPLEMENTATION_PACKAGE.md` is complete. PR #2 was squash-merged to `main` as `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09` from qualified head `6e9e2c28c8cf5ff0cb2a1b17406bd20716a7aaf8`.

- Targeted PostgreSQL 18 lock-order workflow run `47088494248`: PASS, 38/38.
- Required repository Full Suite DM-093 run `47088494281`: PASS.
- Django system check and migration consistency: PASS; no schema/Migration change.
- Populated PostgreSQL Recovery-vs-Courier sibling-Shipment concurrency proof: PASS.
- GEO job was skipped by workflow conditions; no GEO pass is claimed.
- `main` verified at the squash merge commit.

This closes the LOG-855 shared manifest lock-scope implementation and its package acceptance criteria. It does not close the separate live PostgreSQL catalog capture and generated Orders SQL evidence gate described by the LOG-855 catalog-query pack and carried forward in LOG-856. Recovery/Courier attestation A0-I, exact Orders joined-lock targets and consolidated per-writer wait-for graph remain open. Physical Design Freeze = NO; Implementation Authorization for remaining gated work = NO-GO.


---

## LOG-856 — Orders shipped/cancelled source-call-site cross-check (2026-12-03)

**Evidence type: source-level only; generated PostgreSQL SQL and deployed catalog remain NOT RUN.** The exact call sites were inspected on canonical main:

- orders/models.py (blob 58840318fda5472d638c102ce50610a3aba0322b), VendorOrder.change_status():
  - Common transaction roots: Order.select_for_update() then VendorOrder.select_for_update().
  - CANCELLED path: StorePackageHandover.objects.select_for_update().filter(fulfillment_authorization__vendor_order=current).exists(). The relation traversal introduces a JOIN to FulfillmentAuthorization while the locking clause is unqualified; source-level lock scope is therefore not safely described as Handover-only.
  - SHIPPED path: locks the active FulfillmentAuthorization, then calls _has_confirmed_logistics_custody(..., lock=True).
- The same file's _has_confirmed_logistics_custody() locks the matching Shipment queryset ordered by PK, then locks a ShipmentCustody queryset with select_related("pickup_attempt", "courier_receipt", "assignment") and unqualified select_for_update(). This is a joined lock query, not demonstrably Custody-only. The subsequent Handover queryset is separately locked.
- orders/services.py (blob d149e6de8becb0ce720b5b245e33054e6f3b3443) confirms the authorization issue/revoke roots also follow Order -> VendorOrder -> Store -> Authorization; revocation then locks Handover. This writer must be represented in the per-writer graph.

**What this closes:** identification of the actual Orders status QuerySet call sites and their source-level JOIN/locking structure. **What remains open:** compile these exact QuerySets on the intended PostgreSQL 18 connection, record emitted SQL and exact FOR UPDATE OF targets, capture the live catalog (constraints/actions/deferrability/validation/indexes/triggers/functions), then reconcile the full writer graph and T1–T8. Do not change Orders lock targets based only on source inspection; preserve Orders ownership and wait for the required physical evidence/authorization.


---

## Current verified implementation status — LOG-856 (2026-12-03)

- LOG-855 full-manifest Shipment-first lock protocol: IMPLEMENTED / MERGED / CI-QUALIFIED; do not repeat its audit absent contradictory evidence.
- LOG-856 Orders lock-scope hardening: IMPLEMENTED / MERGED in PR #3, merge commit `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`. CANCELLED locks only StorePackageHandover; SHIPPED locks only ShipmentCustody. Regression tests capture actual SQL and assert `FOR UPDATE OF` targets.
- CI: Full Suite run `47110835411` passed on tested PR head `0e2888ac84c38e909139ba6c9f66ab50c7a282c3` (1,031 tests); GEO skipped. Workflow-policy run `47132483380` passed on `c9e7a4e046eb9033433d96555743e09c63e9911f`; not Full Suite.
- Local development DB: all installed migrations applied; migration check, model/migration dry-run and Django system check pass. PostgreSQL 18.6/PostGIS 3.6.2 catalog inspection complete for local schema.
- Still OPEN: consolidated wait-for graph; Recovery/Courier A0-I; adversarial two-connection matrix; trigger-behavior qualification; three unvalidated constraints in Accounts/Stores/Catalog.
- OP-18 remains not implemented/not qualified. Physical Design Freeze = NO. No Production/Pilot readiness claim.

Detailed evidence: `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`. This entry supersedes earlier status text that described catalog/SQL capture as pending.


## Current checkpoint — LOG-857 (2026-12-03)

**CI policy:** automatic push/pull_request test execution is disabled. CI now requires explicit manual dispatch and an explicitly selected scope. Targeted mode requires test labels and fails closed if they are omitted. Full Suite is deferred until the small-correction batch is complete and the owner explicitly authorizes it. Three redundant automatic workflows were removed; see LOG-857 in the Decision Log and Architecture.

**Lock graph:** read-only source reconciliation is continuing. The normal Inbox consumer already locks Inbox Event → exact Orders Authorization. Remaining source gaps: Recovery lacks A0-U and exact Authorization A0-I, and takes Operations Membership A0-M after Assignment; Courier reconciliation attestation lacks A0-U/A0-I and performs a non-locking Inbox check after domain locks; Recovery takes E3 before E2; Handoff joined lock scopes and phase ordering need exact SQL qualification; Mission creation Shipment locks need explicit PK ordering. Existing LOG-855 full-manifest locking and private already-locked closure helper are implemented and retained.

No tests or SQL captures were run for this checkpoint. No code/schema change was made. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work.


## Architecture/source conformance addendum — 2026-12-03

This read-only cross-check compares owner-approved target boundaries with current repository source. It changes no code/schema and claims no test or CI result.

| Capability / boundary | Current source evidence | Current disposition |
|---|---|---|
| Shipment / Mission / Offer / Assignment | logistics/shipments/, logistics/missions/, dispatch models/views | Implemented core slices; not full V1. |
| Pickup / Receipt / Custody / Handoff | logistics/pickup/ models and services | Implemented bounded flows; final DeliveryProof is absent. |
| Courier eligibility / Fleet | logistics/eligibility/ has a provider Protocol, validator and UnconfiguredCourierEligibilityProvider | Fail-closed port only; authoritative identity/admission/activation/vehicle provider is not configured. |
| Operations / Recovery | logistics/operations/ has Membership and RecoveryAudit; integrations/recovery.py handles Orders revocation recovery | Existing bounded operations/recovery only; OP-18 manual Custody reconciliation and full SLA workflow are not implemented. |
| Delivery pricing | orders/views.py imports stores.delivery.compute_delivery(); stores/delivery.py calculates from Store delivery settings and Haversine distance; VendorOrder stores delivery_fee | **Ownership mismatch:** owner-approved target is Logistics calculation/quote → PinMarket Checkout collection. No Logistics pricing package exists. Treat as a bounded future migration; do not silently duplicate or relocate the calculator. |
| Navigation / Routing | geo/routing.py exposes RoutingProvider and StraightLineProvider; duration_min is null | No road-routing provider or ETA. Owner-approved direction is external navigation apps, not a custom Logistics road engine. |
| Returns | Stores defines StoreReturnReceipt and StoreReturnInspection; no Logistics returns package/model/service in current tree | Stores-side receipt/inspection exists; Logistics return transport/Custody lifecycle remains unimplemented. |
| Tracking | No Logistics GPS/location ingestion or live tracking package in current tree | Not implemented. |
| Courier Earnings | No Logistics earnings/ledger/withdrawal package or model in current tree | Not implemented; intended Logistics-owned capability. |
| Support | No support package/app in current tree | Owner-approved placement is inside Logistics; OP-31 implementation remains deferred. |
| Notifications | No Notifications app/provider in this repository baseline; Logistics has no sender package | PinMarket-wide shared capability is the target; no parallel sender in Logistics. |
| Destination privacy | LOG-733 permits coarse street-level preview only; current Orders snapshot/source lacks structured neighborhood/street/alley components | Strict no-preview fallback remains until a trusted structured source-owned snapshot exists. Never infer from free text or coordinates. |

### Source anchors inspected

- orders/views.py imports stores.delivery.compute_delivery(), invokes it while building checkout groups, and persists the resulting fee/distance to VendorOrder.
- stores/delivery.py computes great-circle distance using geo.distance.haversine_km and Store delivery configuration; it is not road routing.
- geo/routing.py currently contains only the provider protocol and StraightLineProvider with no duration.
- logistics/eligibility/ports.py provides UnconfiguredCourierEligibilityProvider, which raises EligibilityUnavailable; this is intentionally fail-closed.
- Stores currently owns StoreReturnReceipt, StoreReturnInspection, StorePackageHandover, StoreOrderReadiness, StoreCourierNomination and Product.
- Logistics source currently contains Shipment, Mission/Manifest, Offer, Assignment, PickupAttempt, CourierReceipt, ShipmentCustody, CourierPickupReconciliationAttestation, Handoff/Assertion/Transfer, Operations Membership/RecoveryAudit and Orders Inbox event models.

This addendum is a source-level documentation reconciliation only. No code, API, schema, migration, test or CI changed or ran. Physical Design Freeze remains NO; Implementation Authorization remains NO-GO for gated work.


## Security, privacy and evidence source-conformance — 2026-12-03

This section distinguishes approved policy from current source behavior. It does not grant security/physical-design acceptance.

| Area | Approved owner boundary / policy | Current source conformance |
|---|---|---|
| Accounts identity and Operations authority | Accounts owns base User identity/login. Logistics owns its retained operational Membership and role map. LOG-843 requires Membership suspension atomically with Accounts User deactivation; reactivating the User alone must not reactivate Membership. | User.is_active and LogisticsOperationsMembership.is_active are both checked by has_permission(), but Accounts User.save() has no lifecycle hook/service to suspend Membership. Membership remains active while the User is disabled; if the User is later reactivated, the still-active Membership becomes effective again. LOG-843 is approved but not implemented. |
| A0-M authorization serialization | Privileged Logistics commands must lock/revalidate Accounts User first, then Membership, before domain locks. | Current has_permission() reads User/Membership without a shared lock-aware A0-M protocol. This remains a concurrency/security qualification gap. |
| Courier eligibility | Dispatch requires source-backed identity, PinMarket admission, operational activation, vehicle qualification and blocking restrictions, plus manifest-specific compatibility. | The eligibility validator enforces the snapshot contract, but UnconfiguredCourierEligibilityProvider always raises EligibilityUnavailable. No authoritative Courier/vehicle source is connected. |
| Recipient identity / OTP | LOG-784 requires Shipment/purpose-bound final-delivery proof; guest recipient allowed; delegate requires verifiable grant. | Accounts exposes a normalized unique mobile login, not verified-phone provenance or OTP. No recipient challenge/grant source or shared Notification provider is present in this repository baseline. DeliveryProof remains absent. |
| Destination privacy | LOG-733 permits only validated city/neighborhood/street/alley before acceptance; building/unit/floor/access instructions, recipient PII and exact coordinates are withheld. | Orders currently stores free-form address plus optional exact coordinates and does not provide the required structured preview components. The endpoint is blocked; strict no-preview fallback applies. |
| OP-18 Custody evidence | Owner-approved OP-18 policy requires case-scoped evidence, private byte-preserving storage/streaming, per-access audit, retention/Legal Hold and controlled deletion. | No OP-18 Case/Resolution/PrivateEvidenceAsset or custody.* permission is implemented. Current MediaAsset is limited to CATALOG/STORE/BOTH, rights review and normalized WebP derivative; it is not suitable for Custody evidence. PrivateEvidenceAsset remains a separate design requirement, not an available feature. |
| Audit | Logistics operational and physical assertions must be append-only and attributable. | Operations RecoveryAudit, Pickup/Receipt/Custody/Handoff evidence and MediaAssetAuditEvent have append-only protections. However, the OP-18 private-evidence per-read audit and Case lineage are absent. |

### Security acceptance boundary

- An inactive Accounts User is denied by the current permission helper, but this alone does not satisfy LOG-843 because Membership is not suspended and User reactivation would restore its effectiveness.
- No OP-18 access is authorized merely because a user holds LOGISTICS_ADMIN, DISPATCH_SUPERVISOR or LOGISTICS_AUDITOR. The owner-approved permission matrix and per-access audit must be implemented first.
- Do not expose raw fulfillment snapshot JSON, recipient PII, exact coordinates, store phone or full address in pre-acceptance Courier projections.
- Do not treat mobile format validation as phone ownership verification, or a Store nomination as Courier eligibility.
- No source/schema/endpoint/test/CI change is made by this source-conformance note. Physical Design Freeze remains NO; Implementation Authorization remains NO-GO for gated work.


## Read-only Logistics source inventory — 2026-12-03

This inventory is structural/source inspection only. It is not a test run, import execution, migration check or proof that every function is reachable in production.

- Current Logistics tree: 65 files — 15 migration files, 12 test files and the remaining application/package source files.
- Current source contains 119 test methods across those 12 test files. This is a static method count, not a collected or executed test count. No tests were run on the current HEAD as part of this audit.
- No TODO, FIXME, XXX, NotImplemented or NotImplementedError marker was found in the inspected core Logistics source files.
- Empty pass statements found in model files belong to intentionally empty custom Manager subclasses created with Manager.from_queryset; they are not placeholder business logic.
- logistics/models.py is the Django model-registration facade importing models from internal packages; it is not dead code.
- logistics/admin.py imports logistics.operations.admin so Operations and Pickup reconciliation admin registrations load; it is not dead code.
- logistics/integrations/orders_fulfillment.py::resolve_authorized_shipment is called by the Inbox consumer; it is not dead code.
- logistics/pickup/lineage.py is consumed by Mission planning/dispatch; logistics/integrations/revocation.py is consumed by Mission/Dispatch paths. These are shared internal helpers, not duplicate implementations.
- Migration inventory is sequential through 0015. Model and migration names have a visible correspondence for Shipment, Mission/Manifest, Offer/Assignment, Pickup/Custody, Operations Membership/Audit, Inbox, Pickup reconciliation attestation and Handoff/Transfer. No migration consistency command was run, so no migration-clean claim is made.

### Coupling candidate — retain pending lock-graph closure

logistics/pickup/services.py imports the private helper _lock_assignment_scope_for_assignment from logistics/missions/assignment_services.py. This is a cross-package dependency on a private lock coordinator. It may deserve a stable internal lock-scope contract, but must not be renamed/moved/refactored until the complete LOG-857 per-writer wait-for graph and accepted phase order are closed. A cosmetic refactor now could change transaction/lock acquisition order.

### Cleanup disposition

No source file was proven unused or safe to delete from this read-only inventory. No application code, model, migration, test or workflow was changed. No tests, Django checks, migration checks or CI were run. The next code-cleanup pass must use an explicit import/call-site and migration-reference proof before any deletion.


## LOG-858 — Approved policy versus implemented behavior (2026-12-05)

**Repository:** `reza-7367/LOGISTICS`, branch `main`. **Source baseline:** `53ee352320f37653d9c60be1615a21e6f59d5a7a`. Source inspection only; no code, schema or test change and no test, SQL, Django or CI execution.

| Approved policy (LOG-858) | Source-confirmed behavior | Status |
|---|---|---|
| T12: Non-handover independent of commercial state, recordable after revocation | Existing Non-handover writer imposes no paid/processing/ACTIVE/active-Store/READY condition | Present in source; not newly qualified |
| T12: exact binding | Store/VendorOrder/Authorization validated; Shipment/PickupAttempt/Courier references not validated at write time; Recovery matches evidence by exact values | PARTIAL |
| T12: Handover and Non-handover mutually exclusive per PickupAttempt | Separate tables, per-table uniqueness, no cross-table check; Courier receipt does not check Non-handover | **GAP — not implemented**; mechanism not selected |
| T12: full-request replay | Both Store writers compare their original request fields within the Store key scope | Present in source for each table; not cross-table |
| T12 contract as a whole | — | **NOT IMPLEMENTED** |
| T13: locked sibling resolution | Existing full-manifest path | Implemented (LOG-855/LOG-757 scope) |
| T13: late sibling event resolution | No late-event action, no event-specific audit lineage, no prior-audit relation | **NOT IMPLEMENTED** |
| T13: late sibling not PROCESSED merely because Custody exists (clarification 2026-12-05) | Consumer revocation path marks any event that passes the earlier source checks PROCESSED / `CUSTODY_PRESERVED` when ShipmentCustody exists, with no prior-Recovery or manifest check; it leaves Custody in place | **GAP — not implemented**; general path unchanged pending impact analysis |
| Handoff replay requires an authenticated, active actor Account (security gate) | Actor check precedes replay | Present in source; not newly qualified |
| Handoff replay identity includes receiving Assignment | Replay compares Shipment and initiator only | **GAP — not implemented** |
| REVIEW_REQUIRED only with an OP-18 Case | No Case capability; completion mismatch branch can save the state without a Case | **NOT IMPLEMENTED** (OP-18) |
| Preserve `RECOVERED_COURIER_CUSTODY_CONFIRMED` | Branch exists; normal-path reachability not evident (INF) | Retained |

### Source-confirmed gaps

1. Recovery lacks A0-U and exact Authorization A0-I and takes Operations Membership late (A0-M); Recovery takes E3 before E2 and re-locks evidence in the manifest builder.
2. Courier reconciliation attestation lacks A0-U/A0-I and relies on a late non-locking Inbox existence check.
3. LOG-848 omissions, still open: Courier receipt replay E3/E2 ordering; Offer acceptance C2→D→C2 ordering; Offer issuance leaves ManifestRevision unlocked and reads replay unlocked.
4. Handoff joined lock scopes and phase order are unqualified; initiation replay omits the receiving Assignment.
5. Mission creation does not lock Shipments in explicit PK order (P3).
6. Multi-order checkout cancellation does not revalidate paid state under lock (P4).
7. Store Handover/Non-handover cross-table exclusion is absent.
8. `LogisticsOperationsRecoveryAudit` has no prior-audit relation. An existing audit is returned before actor/reason/membership checks and is not rechecked after locking (SRC).
9. SRC/INF: Assignment closure before pickup leaves the Mission ASSIGNED, and a later revocation can reach `REVOCATION_ASSIGNMENT_MISSION_STATE_CONFLICT` with no current recovery path.
10. INF: a non-revoked sibling with an open PickupAttempt can block full-manifest closure, because the Courier attestation requires that Shipment's revocation event.
11. SRC/INF: a PENDING Handoff has no cancel path and can persist after the receiving Assignment closes.
12. SRC: the `CUSTODY_PRESERVED` consumer path does not distinguish a late sibling of a prior Recovery, so it can mark such an event PROCESSED without the required Operations action and traceable audit. T12, T13 and OP-18 remain open at physical-design level.

Concurrency items P1, P2, P2b, P3, P4 and P5 are classified in the LOG-858 section of `LOGISTICS_ARCHITECTURE.md`. Their concurrency outcomes are HYPOTHESIS; items 5 and 6 above are only the source facts. No deadlock has been reproduced.

Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated code/schema work. No V1, Pilot or Production readiness claim.


## LOG-860 — WP-02-A E0 evidence and E1 source review (2026-12-05)

### Validation evidence

- E0 workflow runs: 47515733463 (run #1) and 47515788652 (run #2); both workflow_dispatch and success, on commit 8b5a4a68ef3de087e1fef6198a364d42cc0804c7.
- Run #2 job: all steps passed, including disposable-database preflight, pinned migration application, FK report and artifact upload.
- Server: PostgreSQL 18.6; disposable database: test_pinmarket_wp02_disposable; PostGIS service image: postgis/postgis:18-3.6.
- Exactly 18 pinned migrations applied.
- orders_vendororder.store_id → stores_store.id: single-column, DEFERRABLE INITIALLY DEFERRED, VALIDATED, ENFORCED, NO ACTION on update/delete.
- orders_orderitem.product_id → stores_product.id: same properties.
- cart_cartitem.product_id → stores_product.id: same properties.
- Artifact wp02-e0-fk-catalog, ID 15930294010, SHA-256 7d8a0db98ff8f09390ba4806a9625aafc00691ab5eababb7ae143fe6c95eb3a7.
- Scope limitation: this does not qualify all repository FK/unique/trigger metadata or prove runtime lock modes, wait cycles or deadlocks.

### E1 source findings (no execution)

1. Checkout creates Order, VendorOrder and OrderItem in its first atomic transaction. The FK checks for Store/Product references are deferred according to E0; replacement cancellation of previous unpaid orders is in a second transaction after the first commit.
2. finalize_payment locks Order → VendorOrder by PK → Store by PK → Product by PK.
3. Cart._persist deletes and bulk-recreates CartItem rows inside one atomic transaction in session iteration order; it has no explicit Store/Product row lock.
4. Checkout replacement filters previous orders with order__paid=False; it is not a paid multi-order restock path. Paid restock is in VendorOrder.change_status('cancelled'), scoped to one VendorOrder per call and with Product PK ordering. The earlier P2b label “multi-order checkout cancellation” is not supported by this checkout call-site; other paid-cancellation callers still need inventory.
5. Deferred FK validation may add commit-time referential lock interactions, but the catalog output alone does not establish a concrete runtime wait schedule. No deadlock was reproduced or proven.

### Current disposition

- P2: retain as a hypothesis for cross-transaction Store/Product interaction; refine against the complete writer graph. Same-new-Order Checkout/Payment overlap before Checkout commit is not supported by visibility/transaction boundaries.
- P2b: re-scope from checkout replacement to the actual paid VendorOrder cancellation/restock writer and its callers; do not claim a multi-order checkout path.
- P5: Cart persistence vs Product writers remains a possible wait interaction, not a proven cycle; enumerate the opposite-side locks before designing a race.
- No code, schema, migration, regression test, SQL concurrency test or additional Workflow was changed/run for E1. E0 is the only execution in this package.

Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated code/schema work. No V1/Pilot/Production readiness claim.


## LOG-861 — Cancellation caller and Store/Product writer inventory (2026-12-05)

### Source-confirmed caller findings

- Runtime direct caller `orders/views.py::vendor_order_status`: one VendorOrder per request; paid restock can occur through `VendorOrder.change_status('cancelled')`.
- Checkout replacement caller in `orders/views.py`: filters prior rows to `order__paid=False` and `status='pending'`; it is not a paid restock path.
- `orders/services.py::cancel_unpaid_order`: locks Order, returns immediately when paid, otherwise locks all its VendorOrders in PK order and cancels them. Used by the PaymentError cleanup path.
- No multi-VendorOrder paid-cancellation transaction was found in the runtime caller paths inspected. Do not describe Checkout replacement as a multi-order paid restock scenario.

### Writer inventory

- Payment: Order → VendorOrders(PK) → Stores(PK) → Products(PK); Product stock decrement occurs while Product locks are held.
- Fulfillment authorization snapshot: Order → VendorOrder → Store → nomination/authorization-related rows → Products(PK); Product locks follow Store.
- Paid cancellation: Order → VendorOrder → Products(PK); stock increment is per VendorOrder and no Store row lock follows Product.
- Product edit: Store membership is checked without a Store row lock; ModelForm saves the Product, causing a database Product-row UPDATE lock but no explicit Store lock.
- Product creation inserts Product with its Store FK; that FK was not one of the three constraints captured by E0.
- Store operational editing locks Store only. Store return receipt/inspection records evidence and does not mutate Product stock.
- Cart persistence deletes/recreates CartItems and has no explicit Product lock; E0 confirms CartItem.product_id is deferred.
- Checkout inserts VendorOrder before OrderItems; E0 confirms the inspected VendorOrder.store_id and OrderItem.product_id FKs are deferred.

### Wait-for graph disposition

1. No Product→Store explicit lock prefix was found in the inspected writers. Explicit paired locking is Store→Product in Payment and fulfillment snapshot.
2. Paid cancellation and Product edit contend on Product rows but do not subsequently acquire Store locks in the inspected paths; contention alone does not form a cycle.
3. Cart/Checkout deferred FK checks may wait on referenced rows, but no reverse resource dependency from Payment back to Cart/Checkout rows was identified.
4. P2 remains an unproven hypothesis pending complete runtime inventory and catalog capture; no Store↔Product cycle was demonstrated.
5. P2b's multi-order paid Checkout premise is rejected for the current caller. The remaining primitive is one VendorOrder paid cancellation at a time with sorted Product locks; no cycle is demonstrated.
6. P5 remains a possible FK-check wait, not a demonstrated cycle: Cart persistence does not explicitly lock Product.
7. E0 did not inspect stores_product.store_id → stores_store.id. Its deferrability/validation/enforcement must be captured, not inferred.

### Next bounded work

- Prepare a minimal catalog-capture specification for Store/Product-related FKs omitted from E0, especially Product.store_id; do not execute it without explicit approval.
- Finish caller inventory for Product/Store writes across any remaining runtime/admin/integration paths.
- Update the consolidated per-writer wait-for graph only after those two items; propose two-connection scenarios only where both sides of a dependency are source-supported.

No code/schema change, test, SQL concurrency run, migration or CI was performed for LOG-861. Physical Design Freeze = **NO**; Implementation Authorization = **NO-GO** for gated code/schema work.


## LOG-862 — Store/Product administrative writer inventory and FK catalog scope (2026-12-05)

### Additional source inventory

This checkpoint extends LOG-861 with the administrative and review paths found in the current source files. It is source inspection only; caller reachability beyond the inspected files is not claimed.

| Writer | Source path | Transaction / lock observations | Store/Product effect |
|---|---|---|---|
| Product creation | `stores.views.add_product` | Form save with `commit=False`, assign resolved Store, then `Product.save()`; no explicit atomic block or row lock in this view | INSERT Product with Store and Category references |
| Product edit | `stores.views.product_edit` | ModelForm `form.save()`; no explicit atomic block or Store/Product `select_for_update()` | UPDATE Product; database write lock is implicit |
| Product administration | `stores.admin.ProductAdmin` | Standard Django ModelAdmin; no custom lock protocol or service delegation in this class | Administrative create/change/delete; Store FK is part of the model form unless excluded by admin defaults |
| Store creation | `stores.services.create_store` via `stores.views.store_register` | `transaction.atomic`; inserts Store, sets M2M categories, creates owner membership and weekly-hours rows | INSERT Store; references Vendor and primary StoreCategory |
| Store operational edit | `stores.views.store_edit` | Atomic block; locks Store first; applies operational fields; weekly-hours changes follow; submits edit request within the same transaction | UPDATE Store; no Product write |
| Store edit-request review | `stores.review_services.review_store_edit_request` | Atomic; locks StoreEditRequest then Store; applies normalized Store fields and category relations | UPDATE Store; no Product write |
| Store administration | `stores.admin.StoreAdmin` | Standard ModelAdmin; no custom row-lock protocol or service delegation; `is_active` is list-editable | Administrative Store create/change/delete |

The ordinary vendor Product form does not expose the Store FK: creation assigns the resolved Store in the view, and edit resolves Product by both ID and selected Store slug. ProductAdmin is a separate administrative path and must be considered independently. Standard admin writes and ordinary ORM UPDATEs acquire database write locks, but this source review does not claim a particular PostgreSQL lock schedule or a cycle.

### Updated source-level disposition

- The inspected service path for Payment/fulfillment retains Store → Product ordering.
- Product edit and ProductAdmin can write Product without first taking an explicit Store row lock; neither inspected Product path subsequently requests a Store row lock. This adds a Product-writer edge, not a demonstrated Product → Store cycle.
- StoreAdmin can write Store without the Store service's explicit `select_for_update()` protocol. Its interaction with other transactions remains an open writer-inventory item; no Product lock acquisition was found in the inspected StoreAdmin class.
- Store edit-request review has the explicit prefix StoreEditRequest → Store. The vendor edit path locks Store and creates a new edit request in the same transaction; no same-row reverse lock cycle is established by these paths alone.
- No newly inspected path changes Product stock except the previously documented Payment and paid VendorOrder cancellation writers. Product creation/edit and admin remain general Product writers; their complete cross-caller schedule is not established.
- These findings do not close global caller inventory: remaining management-command, integration, signal, and other indirect writers must still be checked before claiming repository-wide completeness.

### Minimal E0 catalog-capture specification (NOT EXECUTED)

Extend the disposable PostgreSQL catalog capture by selecting every FK whose referencing or referenced relation is `stores_store` or `stores_product`. At minimum, explicitly verify:

- `stores_product.store_id → stores_store.id`;
- `stores_product.category_id → stores_category.id`;
- `stores_store.vendor_id → stores_vendor.id`;
- `stores_store.primary_category_id → stores_storecategory.id`;
- incoming FKs to `stores_store` and `stores_product`, including the already captured Orders/Cart edges, so the result is a complete inbound/outbound relation set for those two tables.

For each constraint, capture source/target relation and ordered columns, constraint name, `pg_get_constraintdef`, deferrable/initially-deferred flags, validation/enforcement state, and update/delete actions. Preserve the exact pinned migration closure and PostgreSQL version as evidence metadata. Do not infer missing properties from Django model declarations. This is a specification only; no SQL/catalog command or workflow is authorized by this entry.

### Gate and next bounded work

1. Complete read-only inspection of remaining management-command, signal, integration and indirect Store/Product writers; mark any inaccessible or unindexed search surface as a coverage limitation, not as proof of absence.
2. Obtain explicit owner approval before running the minimal catalog capture; keep it manual-only and limited to the disposable database and pinned migration closure.
3. Merge catalog evidence with the now-expanded writer inventory and distinguish explicit row locks, implicit UPDATE/DELETE locks, FK-check edges and commit-time deferred checks.
4. Only then decide whether any two-connection scenario has both dependency directions supported by evidence.

No code, schema, migration, SQL, test or CI change/run was made for LOG-862. **Physical Design Freeze = NO; Implementation Authorization = NO-GO** for gated code/schema work.


## LOG-863 — E0 FK catalog extension implemented, execution pending (2026-12-06)

| Item | Status |
|---|---|
| Store/Product runtime writer inventory | Completed at source level (static search at bb7ef3c); adds `transfer_store_ownership` and referential delete actions. Limits recorded in Architecture LOG-863 |
| Edge classification | Explicit row locks, implicit write locks, immediate FK checks and deferred commit-time checks are tracked separately |
| FK report for `stores_store` / `stores_product` | Implemented in `.github/scripts/wp02_e0_fk_report.sh`; **not executed** |
| Migration closure | Unchanged: the same pinned 18 migrations; no Catalog, Measurement, Media Assets or Logistics migrations |
| Workflow baseline guard | Corrected to detect application-source and migration drift; manual-only; **not executed on GitHub** |
| Expanded E0 evidence | **Does not exist yet.** Needs separate authorization, a successful run and independent verification |
| Coverage limitation | The closure includes only `stores.0001`; FKs added by later Stores migrations are outside this evidence |

The LOG-860 evidence for the three originally inspected constraints is unchanged. No new deadlock has been proven. No application code, model, migration or schema change; no tests, SQL, Django management command, CI or workflow run. **Physical Design Freeze = NO; Implementation Authorization = NO-GO.**


## LOG-864 — Ownership-transfer audit and current-schema E0 planning (2026-12-06)

| Item | Status |
|---|---|
| `transfer_store_ownership` lock sequence | Documented from source (Architecture LOG-864 A.1): Store → owner membership → target User → owner memberships → target membership → Vendor get/insert → membership writes → Store update → deferred checks |
| Accounts / membership reverse-path audit | Reverse dependencies found: C1 first-Store registration, C2 Checkout by the target (depends on deferred-check order), C3 admin Store deletion, C4 admin User deletion. No reverse edge found in self-service Accounts paths or among the membership services themselves |
| Edit-request review | Also locks the submitter User row (joined `FOR UPDATE`); cycle status OPEN (O1) |
| Deadlock evidence | **None proven or reproduced.** C1–C4 are source/schema-supported candidates only |
| Global writer inventory | **Not complete** (supersedes the LOG-863 closure statement) |
| Historical 18-migration closure | Unchanged |
| Current-schema E0 | Proposal only: 47 migrations; not implemented, not executed |

No runtime code, model, migration, workflow or script change; no tests, SQL, Django command, database access, CI or workflow run. **Physical Design Freeze = NO; Implementation Authorization = NO-GO.**


## LOG-865 — Test specifications and current-schema E0 workflow (2026-12-06)

| Item | Status |
|---|---|
| C1, C3, C4 | Architect disposition: candidates; two-connection **specifications written** (Architecture LOG-865 S.0–S.3); no test implemented or run |
| C2, O1 | Evidence-first; required evidence identified; no concurrency test written |
| 47-migration closure | Decided; recomputed statically; pinned in a dedicated manifest |
| Current-schema E0 workflow | **Implemented, not executed**; manual-only; separate database, artifact, scripts |
| FK / unique-index scope | `stores_store`, `stores_product`, `accounts_user`, `stores_vendor` FKs; unique indexes of those plus `stores_storemembership` |
| Known scope gap | `accounts_user` references from catalog, logistics, measurement, media_assets and admin are outside the closure |
| Historical E0 workflow, 18-migration closure, evidence | Unchanged |
| LOG-863 extended capture | Still not executed |
| Global Store/Product writer inventory | **Incomplete** |

Implementation authorization of a workflow is separate from authorization to execute it; **execution is not authorized**. Static checks only (syntax and format); the report SQL has not been parsed by PostgreSQL. **Physical Design Freeze = NO; Implementation Authorization = NO-GO.**


## LOG-867 — C1 runtime qualification (2026-12-06)

| Item | Status |
|---|---|
| Test implementation | `stores/test_ownership_transfer_concurrency.py` (commit `a11092aa553ae4f4168bcc68bb8eb0a190a046b6`); manual workflow `c1-registration-vs-transfer.yml`; classifier `c1_server_log_check.py` |
| Execution | one dispatch, run `47629454612`, job `146018383186`, `success`, 1 test OK; artifact `15979535392` |
| **C1 runtime result** | **RUNTIME DEADLOCK PROVEN for this exact schedule**: `40P01` in T (the transfer), R (registration) committed; server-log DETAIL names backends 190 and 191, each blocked by the other |
| Scope of the result | this schedule only; no frequency or general claim |
| C2, C3, C4, O1 | open; no runtime evidence |
| Application, model, migration | unchanged; no production lock-order change authorized |
| Global Store/Product writer inventory | incomplete |

Test implementation and runtime proof are distinct: the commit above implements the test; the run above is the proof. Details: Architecture LOG-867. **Physical Design Freeze = NO; Implementation Authorization = NO-GO** for gated changes.


## LOG-869 — C1 remediation architecture review and owner decision (2026-12-06)

- Review baseline: `main` at `2a88229eef4485c8d54d090f71aadddb8aecdfca`; documentation merged to `main` by PR #4 at `837fcf14a9a2ec4dc59501d0292daef4de6c71a9`.
- C1 diagnosis: registration holds the uncommitted unique `Vendor.user_id` entry; ownership transfer holds target User N with `FOR UPDATE` and waits on that entry; registration's deferred FK check then waits on User N at commit. The reciprocal wait and `40P01` are proven only for the LOG-867 schedule.
- Product Owner decision: the narrow design is **APPROVED** — use `select_for_update(no_key=True)` / PostgreSQL `FOR NO KEY UPDATE` only for the target User re-read in `transfer_store_ownership`, preserving `is_active=True`, transaction boundary, Store/Membership lock order, ownership validation and Vendor `get_or_create` behavior.
- Implementation status: not implemented and not runtime-qualified. Current-schema FK/unique-index catalog evidence and focused C1 regression/classifier remain unexecuted and require separate explicit authorization.
- C2/C3/C4/O1 and global Store/Product writer inventory remain open. C4 is not resolved by this C1 design.
- No code/model/migration/SQL/test/workflow change and no test/Django/SQL/CI run in LOG-869. Physical Design Freeze = NO; Implementation Authorization = NO-GO.
- Full analysis: [LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md](LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md).


## LOG-869 owner decision update (2026-12-06)

- Product Owner approved the narrow C1 design: target User re-read in `transfer_store_ownership` uses Django `select_for_update(no_key=True)` / PostgreSQL `FOR NO KEY UPDATE`.
- This is design approval only. No application code, test, SQL, catalog query, Django command, migration or workflow was changed or executed.
- Current-schema E0 catalog capture and the focused C1 regression/classifier require separate explicit authorization.
- C2/C3/C4/O1 remain open; global Store/Product writer inventory remains incomplete. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-870 — Initial preflight snapshot (historical; superseded)

This initial checkpoint predates the Product Owner's subsequent explicit authorization and the implementation now prepared on PR #5. Its statements that the C1 source was unchanged and that a separate production-edit authorization was still required are historical only. See the following current-state section and the LOG-870 report.

## LOG-870 — Current implementation and validation state (2026-12-06)

**Owner authorization:** the Product Owner explicitly authorized the single C1 production edit to use `select_for_update(no_key=True)` for the target User re-read in `transfer_store_ownership`, with all surrounding behavior preserved.

**Prepared on PR #5 branch (not yet merged):**
- `stores/services.py`: the one approved target-User lock-strength edit.
- `stores/test_ownership_transfer_concurrency.py`: positive two-connection regression preserving the LOG-867 schedule and asserting lock SQL, both commits, forbidden SQLSTATE absence, and final Vendor/Store/OWNER-membership invariants.
- `.github/scripts/c1_server_log_check.py`: positive classifier that fails closed on missing evidence or any PostgreSQL deadlock marker.
- E0 report: exact Vendor FK and unique-index capture only; E0 drift guard excludes test-only files while preserving production-source/migration checks. It also allowlists only the exact approved `stores/services.py` `select_for_update()` → `select_for_update(no_key=True)` line and rejects any additional diff in that file.

**Validation:** no E0 capture, C1 test, SQL, Django command, or GitHub Actions workflow has run after these changes. The connected GitHub toolset in this session has no manual workflow-dispatch action. This is prepared implementation, not runtime proof.

**Remaining:** review/merge PR #5; run the manual E0 workflow once and inspect the exact artifact; run the focused C1 workflow once and inspect the exact run commit, logs, evidence JSON, PostgreSQL log and classifier. No Full Suite or unrelated workflow. C2/C3/C4/O1 remain open; global Store/Product writer inventory incomplete. Physical Design Freeze = NO; global Implementation Authorization = NO-GO outside this narrow owner-authorized C1 slice.


## LOG-870 — Post-merge runtime validation results (2026-12-06)

| Item | Result |
|---|---|
| Main HEAD used by both runs | `c0b777504e5d8af1902d67ad365c1fbdb96a0d7c` (differs from merged implementation commit `392ca96…` only in documentation files) |
| **E0 run** | `47668662236`, job `146142406654`, conclusion **failure**; artifact `15995329812` (`wp02-e0-current-schema-fk-catalog`, 2,140 bytes; contents not downloadable from the execution environment) |
| E0 steps that passed | baseline-drift guard ("Only the approved C1 production edit and test-only files differ from the pinned baseline"), preflight on PostgreSQL 18.6, migration of exactly 47 migrations with Django 6.1.3 |
| E0 failing step | report: `ERROR: invalid input syntax for type json … LINE 44: AND k.referencing_columns = '[user_id]'::jsonb … Token "user_id" is invalid`. Cause (source reading): the report SQL is inside a bash double-quoted string, so the double quotes of the literals `'["user_id"]'` / `'["id"]'` / `'["user_id"]'` were removed by the shell. This is a defect in the report script, not a database finding |
| E0 evidence obtained | **none** for the Vendor FK or the unique index; the report emitted no JSON |
| **C1 run** | `47668831836`, job `146142945654`, conclusion **success**; artifact `15995553079` (`c1-registration-vs-transfer-evidence`, 12,752 bytes; evidence read from the job log, which prints the evidence JSON and the classifier output) |
| C1 schedule | unchanged from LOG-867: R (real `store_register`) paused after its final weekly-hours INSERT; T (real transfer) blocked at `INSERT INTO "stores_vendor"` with `pg_blocking_pids = [R]`; R released |
| C1 target-User SQL | `… FROM "accounts_user" WHERE ("accounts_user"."is_active" AND "accounts_user"."id" = %s) LIMIT 21 FOR NO KEY UPDATE` |
| C1 outcome | R returned 302 and T returned Store S; SQLSTATEs of both are none (no `40P01`, `55P03`, `57014`, no other error); `Ran 1 test … OK` |
| C1 final state | one Vendor for N; Stores S and the registered Store both reference it; each has exactly one active OWNER membership for N; A's OWNER membership on S present and inactive; seven weekly-hours rows for the registered Store |
| C1 server log / classifier | no `deadlock detected` marker in the PostgreSQL server log; all seven acceptance checks true; `final_classification = C1_REMEDIATION_PASSED` |

**Scope and limits.** The C1 pass covers the exact two-connection schedule above only; it does not show that other registration or ownership-transfer interleavings are safe. The earlier LOG-867 deadlock remains historical evidence for the pre-change code. The new test records only T's own wait observation (the evidence has no `t_pid` field); the first wait edge is nevertheless shown by `pg_blocking_pids = [193]` for the T backend in the snapshot.

**E0 is not validated.** Per the task, neither workflow was repeated and no script was changed. A correction of the report script (for example building the JSON comparison values with `jsonb_build_array` instead of quoted literals) and a single re-dispatch need separate owner authorization.

C2, C3, C4 and O1 remain open. The global Store/Product writer inventory remains incomplete. No Full Suite or unrelated workflow was run. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the authorized C1 slice.


## LOG-870 — corrected E0 runtime evidence (2026-12-06)

**Result: PASS for the exact authorized E0 scope.** Workflow run [47670969718](https://github.com/reza-7367/LOGISTICS/actions/runs/47670969718), attempt 1, was manually dispatched on `main` at commit `14ae0899ccdef18480813affb5ca3462b85aac26`. Job `146149744885` completed successfully; all workflow steps passed, including baseline-drift guard, PostgreSQL preflight, pinned migration application, report generation, and artifact upload.

**Artifact:** [`wp02-e0-current-schema-fk-catalog`](https://github.com/reza-7367/LOGISTICS/actions/runs/47670969718#artifacts) — artifact ID `15996627652`, 4,090 bytes, SHA-256 `36d6603f0ac90601653d9ce54fc51e98dc59a0920ebcc2bb2ffb4bb79a365fc0`. The downloaded ZIP was inspected directly; its `run-context.txt` identifies the same commit/run and `postgis/postgis:18-3.6` image.

**Provisioning evidence:** `pinned-manifest.json` and `migrate.log` agree on exactly 47 migrations, with Django 6.1.3 reporting “Applied exactly 47 migrations”. PostgreSQL reports version 18.6; PostGIS extension version is 3.6.4.

**FK evidence (only authorized relationship):** exactly one matching FK, `stores_vendor.user_id → accounts_user.id`, constraint `stores_vendor_user_id_fcfb54cc_fk_accounts_user_id`; one referencing and referenced column; `convalidated=true`, `conenforced=true`, `condeferrable=true`, `condeferred=true`, MATCH SIMPLE, and NO ACTION for update/delete. Definition: `FOREIGN KEY (user_id) REFERENCES accounts_user(id) DEFERRABLE INITIALLY DEFERRED`.

**Unique-index evidence (only authorized index):** `stores_vendor_user_id_key`, unique B-tree on `stores_vendor(user_id)`; one key column, no included columns, no predicate; `indisvalid=true`, `indisready=true`, `indislive=true`, `indimmediate=true`, not primary/exclusion, NULLS DISTINCT; backing constraint is validated, enforced, non-deferrable UNIQUE(user_id).

**Scope boundary:** this qualifies only the Vendor-to-User FK and Vendor.user_id unique index in the pinned disposable current-schema database. It does not capture Product.store_id, other FK/index relations, or prove the global Store/Product lock graph. C1 remains passed only for its exact tested schedule. C2, C3, C4 and O1 remain open; global writer inventory remains incomplete. Physical Design Freeze remains **NO** and global Implementation Authorization remains **NO-GO** outside the approved C1 slice. No additional tests or workflows were run.


## LOG-870 bounded package disposition — CLOSED (2026-12-06)

The approved C1 lock-strength implementation is merged and its exact positive concurrency regression passed. The one corrected E0 capture passed and its artifact was independently inspected. Together these satisfy the acceptance conditions for the bounded LOG-870 package. The evidence does not prove safety for other registration/transfer schedules or complete the global lock graph. C2/C3/C4/O1, global Store/Product writer inventory, A0-I, Handoff, deterministic Mission parent-lock ordering and OP-18 remain open. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the approved C1 slice. Next stage: read-only architect reconciliation of C2/C3/C4/O1; no runtime action without separate owner authorization.


## LOG-871 — C2/C3/C4/O1 read-only reconciliation (2026-12-06)

Current `main` source was re-inspected at HEAD `b6e8b4312e01eb409c295f2c9f80cce219ed5b34`. The current Checkout transaction inserts optional UserAddress, Order, VendorOrder and OrderItem without explicit User/Store row locks. C1's `FOR NO KEY UPDATE` makes the old Checkout User-FK edge compatible on `transfer_store_ownership`; the remaining conditional C2-like path is Checkout by the same target User while `add_store_member` or `reactivate_store_member` holds Store then User `FOR UPDATE`. Deferred-FK/trigger order remains unqualified, so it stays evidence-first. StoreAdmin retains the default Collector deletion path while membership services lock Store before membership; C3 remains a narrowly preconditioned two-connection candidate only for a deletable Store with no relevant PROTECT dependants. Accounts UserAdmin retains Django Collector deletion (except self-delete protection); C4 remains a narrow candidate requiring a target Vendor with no Store, membership or other PROTECT dependant. `review_store_edit_request` uses joined `select_for_update().select_related("store", "submitted_by")` without `of=`, but actual lock acquisition order is unknown; O1 remains evidence-first. Exact required evidence and fixture constraints are recorded in `LOG-871_C2_C3_C4_O1_READ_ONLY_RECONCILIATION.md`.

No application code, model, migration, SQL, database, test, Django command, workflow or CI was changed or executed. C2/C3/C4/O1 remain open; global writer inventory remains incomplete; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the approved C1 slice.


## LOG-872 — Bounded database evidence plan (2026-12-06)

A separate E1 package has been specified, not implemented or executed. It is limited to current-schema FK/RI-trigger metadata for `orders_order.user_id → accounts_user.id`, `accounts_useraddress.user_id → accounts_user.id`, `orders_vendororder.store_id → stores_store.id`, `stores_store.vendor_id → stores_vendor.id`, and `stores_storemembership.store_id → stores_store.id`. The already-qualified `stores_vendor.user_id → accounts_user.id` remains sourced from LOG-870 E0. E1 must have its own manual-only workflow, report script and artifact; LOG-870 E0 is immutable. O1 requires generated SQL and EXPLAIN on the disposable schema, not merely FK catalog data. C2 still requires A4 runtime observation; C3/C4 still require separately authorized S.2/S.3 two-connection tests. No E1 workflow/script was created or run, and no SQL, Django command, test or CI was executed. Detailed scope, fields, acceptance criteria and authorization boundaries: `LOG-872_BOUNDED_FK_TRIGGER_AND_O1_EVIDENCE_PLAN.md`. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside the approved C1 slice.


## LOG-873 — E1 tooling merged; runtime evidence pending (2026-12-06; historical, superseded by the E1 result section below)

PR #7 was merged to `main` with squash commit `86295b4ba1a26dc110360b22ce7aef9f354575b2` (approved PR head `0df999b7846776348bad4a450ea5fa1c1d8f6323`). It adds only the four E1 workflow/report/migration/O1 evidence files documented in [LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md); no application code, model, migration, database schema or E0 file changed.

**E1 status: IMPLEMENTED AND MERGED / RUNTIME EVIDENCE PENDING.** The workflow has not yet been dispatched from `main` in this session because the available GitHub integration exposes no workflow-dispatch action. The earlier pre-merge HTTP 404 did not create a run. Cloud must dispatch the manual-only E1 workflow once on the merged main commit and return the exact run/job/artifact identity and checksums. Artifact inspection against LOG-872 is required before any PASS claim.

Pre-merge syntax/compile/YAML and synthetic PostgreSQL 16 checks do not replace runtime qualification on the pinned PostgreSQL 18 / PostGIS disposable schema. No Django runtime execution is yet evidenced. E0 remains unchanged. C2/C3/C4/O1 remain open; no A4/A5/S.2/S.3 or Full Suite authorization is implied. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the previously approved narrow slices.


## LOG-873 — E1 execution result (2026-12-07)

Designed (LOG-872) → implemented and merged (PR #7, squash `86295b4ba1a26dc110360b22ce7aef9f354575b2`) → **executed once and acceptance evidence verified from the job log** (this section). Full record: [LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md) §5.

**Run:** [`47700284161`](https://github.com/reza-7367/LOGISTICS/actions/runs/47700284161), attempt 1, event `workflow_dispatch`, ref `main`, head SHA `c38626e9f8088256aa2e44579e323429fb88370f` (dispatched exactly once by Cloud; the four E1 files at that commit are byte-identical to the approved PR head `0df999b…`). **Job:** `146242530578`, conclusion **success**; all 14 steps succeeded (guard, preflight, 47-migration provisioning, context, read-only catalog, O1, acceptance, upload).
**Artifact:** `wp02-e1-c2-c4-fk-trigger-catalog`, id `16008453643`, 16,374 bytes, GitHub zip digest `sha256:f1819b5be39f1119ddc334d6c2a3ac085498e71132b76b92e0195d74a48bbe2f`, not expired.

**Environment (from job log and snapshot):** database `test_pinmarket_wp02_e1_disposable` on `127.0.0.1`; PostgreSQL 18.6 (`server_version_num` 180006); PostGIS 3.6.4; Django 6.1.3; image `postgis/postgis:18-3.6`; manifest SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`; "Applied exactly 47 migrations"; the snapshot lists 47 applied migrations. The catalog session was verified read-only.

**Catalog evidence (PostgreSQL catalog evidence, disposable DB).** Exactly five FKs, one match per required relationship, each with exactly four RI triggers (this count is an observation, not an assumed constant):

| # | Cand. | FK (constraint name as found) | Definition |
|---|---|---|---|
| 1 | C2 | `orders_order.user_id → accounts_user.id` (`orders_order_user_id_e9b59eb1_fk_accounts_user_id`) | DEFERRABLE INITIALLY DEFERRED |
| 2 | C2 | `accounts_useraddress.user_id → accounts_user.id` (`accounts_useraddress_user_id_5348f16c_fk_accounts_user_id`) | DEFERRABLE INITIALLY DEFERRED |
| 3 | C2 | `orders_vendororder.store_id → stores_store.id` (`orders_vendororder_store_id_a2b862ac_fk_stores_store_id`) | DEFERRABLE INITIALLY DEFERRED |
| 4 | C4 | `stores_store.vendor_id → stores_vendor.id` (`stores_store_vendor_id_670285fa_fk_stores_vendor_id`) | DEFERRABLE INITIALLY DEFERRED |
| 5 | C3 | `stores_storemembership.store_id → stores_store.id` (`stores_storemembership_store_id_272feb71_fk_stores_store_id`) | DEFERRABLE INITIALLY DEFERRED |

For all five: `condeferrable`, `condeferred`, `convalidated`, `conenforced` = true; `confmatchtype` = `s` (simple); `confupdtype` = `confdeltype` = `a` (NO ACTION) — including the membership→Store FK, so any cascade on Store deletion is Django application-level (Collector), not a database `ON DELETE CASCADE`. Each FK has four internal RI triggers, all enabled (`O`), deferrable and initially deferred: `RI_FKey_check_ins`/`RI_FKey_check_upd` on the referencing table and `RI_FKey_noaction_del`/`RI_FKey_noaction_upd` on the referenced table. No E0 Vendor FK, Product FK or other relation was captured. Catalog metadata does not establish trigger firing order or lock-acquisition order.

**O1 evidence.** Generated SQL (captured from the real `.get()` call without executing the locking query): `SELECT <all StoreEditRequest, Store and User columns> FROM stores_storeeditrequest INNER JOIN stores_store ON … INNER JOIN accounts_user ON (stores_storeeditrequest.submitted_by_id = accounts_user.id) WHERE stores_storeeditrequest.id = %s LIMIT 21 FOR UPDATE` — plain `FOR UPDATE`, no `OF` clause (so, by PostgreSQL semantics, row marks apply to all three joined relations: source inference from the SQL). One integer parameter, recorded by type with the value redacted. `EXPLAIN (VERBOSE, COSTS, SETTINGS)` on the one-row-per-table fixture: `Limit → LockRows → Nested Loop → (Nested Loop → Seq Scan stores_storeeditrequest [Filter id = 1], Seq Scan stores_store), Seq Scan accounts_user`; `Settings: search_path = 'public'`; no index scan was chosen (an artifact of the tiny fixture, not a statement about production plans). No EXPLAIN ANALYZE and no lock probe was run. **EXPLAIN shows plan shape only; it does not prove the order in which row locks are acquired, a wait-for edge or a deadlock.**

**Acceptance (`e1-acceptance.json`):** `overall_passed: true`, 14 of 14 checks passed (identity/PostgreSQL 18; PostGIS recorded; run context complete; exactly 47 migrations equal to the pinned manifest; five relationships with one FK each; five FKs; every FK has ≥1 RI trigger; no out-of-scope relation; split reports consistent; O1 SQL has FOR UPDATE; parameters redacted; EXPLAIN shows LockRows; one StoreEditRequest fixture row; no EXPLAIN ANALYZE or lock probe).

**SHA-256 of output files** (printed by the job from `SHA256SUMS`): `e1-acceptance.json` 7582d13b…850f8; `e1-fk-catalog.json` 79b0798a…dc7; `e1-fk-trigger-snapshot.json` 46b72508…048; `e1-ri-triggers.json` 97d1dcd4…e77; `migrate.log` 2e1b5661…03a; `o1-explain.txt` db430608…a072; `o1-generated-sql.sql` 9040630b…f43b; `o1-parameters-redacted.json` 813e120b…c1b; `o1-report.json` 5bbc9020…b24; `o1-step.log` 1d71ad90…168; `pinned-manifest.json` 37926ce7…e943; `run-context.txt` 4c3b0549…df320 (full values in the run log).

**Verification limit.** The artifact zip could not be downloaded from the Cloud execution environment (the blob host is blocked), so its contents and SHA-256 values were reviewed through the job log, which prints the snapshot, SQL, EXPLAIN, acceptance report and `SHA256SUMS`. The zip digest above comes from the GitHub artifacts API. The `o1-parameters-redacted.json` and `run-context.txt` file bodies are not printed in the log; their content is covered only by the passed acceptance checks. An independent download of the artifact by the owner would complete the file-level hash comparison.

**Status: E1 EXECUTED — RUN SUCCEEDED AND ACCEPTANCE EVIDENCE VERIFIED FROM THE JOB LOG** (artifact zip not independently downloaded). This completes only the bounded FK/RI-trigger catalog and O1 SQL/EXPLAIN evidence. It does not prove or authorize C2 A4, O1 A5, C3 S.2 or C4 S.3, deferred-trigger firing order, any wait-for edge or deadlock, Physical Design Freeze or global Implementation Authorization. C2/C3/C4/O1 remain open; global Store/Product writer inventory remains incomplete; Physical Design Freeze = **NO**; Implementation Authorization = **NO-GO** outside approved narrow slices. No further E1 run is authorized.


## LOG-873 — E1 artifact independently verified and architecture findings (2026-12-07)

Run `47700284161` / job `146242530578` succeeded on `main` at `c38626e9f8088256aa2e44579e323429fb88370f`. Artifact `16008453643` (16,374 bytes) was downloaded independently. ZIP SHA-256 `f1819b5be39f1119ddc334d6c2a3ac085498e71132b76b92e0195d74a48bbe2f` matches the GitHub API digest; all 12 evidence-file entries pass `sha256sum -c SHA256SUMS`. Run context, parameter redaction and full evidence files were inspected directly. See [LOG-873 execution record](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md) §§5–6.

**Architectural findings:** all five captured FKs are validated/enforced, DEFERRABLE INITIALLY DEFERRED, MATCH SIMPLE and NO ACTION for UPDATE/DELETE; each has four enabled, initially-deferred RI triggers. The StoreMembership→Store database FK is NO ACTION; Django Collector supplies the model-level cascade. The O1 SQL joins StoreEditRequest, Store and submitted_by User and has unqualified `FOR UPDATE` (no `OF`), so all three lockable relations are in its lock scope. Neither the SQL nor the EXPLAIN plan establishes row-lock acquisition order. No trigger firing order, wait-for edge or deadlock was observed.

**Disposition:** E1 is CLOSED for its exact evidence scope only. C2/C3/C4/O1 remain open. Proposed next step is a separate, narrowly scoped O1/A5 disposable two-connection lock-footprint observation before any ORM lock-target change; C3/S.2 and C4/S.3 remain subsequent candidates, and C2/A4 remains separately gated. No such probe/test is authorized or claimed here. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices.

## LOG-874 — O1/A5 protocol status (2026-12-07)

**Current disposition: PROTOCOL PREPARED / EXECUTION NOT AUTHORIZED.** On current `main`, the source still contains the joined review lock query in `stores/review_services.py` (blob `0377c683baad74ccb93b12a04d2359879dda1938`). The O1/A5 protocol is now documented in [LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md](LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md).

The protocol uses exactly two PostgreSQL sessions and two reciprocal observations to determine which joined row lock is already held when the review query is deliberately blocked: Store-held/User-NOWAIT probe, then User-held/Store-NOWAIT probe. It requires a disposable PostgreSQL 18.6/PostGIS 3.6.4/Django 6.1.3 database with the exact 47-migration manifest, isolated fixtures, confirmed `pg_blocking_pids`, relevant `pg_locks`/`pg_stat_activity`, savepoint-safe NOWAIT handling, rollback and checksummed evidence.

**No A5 schedule, SQL probe, Django command, test, workflow or CI was executed for LOG-874.** The current owner approval is limited to protocol preparation and repository documentation. Cloud must submit the proposed harness, commands, database provisioning/cleanup plan and resource impact for review; a separate explicit owner authorization is required before execution. No ORM/code/schema change is authorized. A4/S.2/S.3 and Full Suite remain separately gated.

## LOG-874 — A5 proposal review (2026-12-07)

The Cloud proposal is archived in [LOG-874_A5_EXECUTION_PROPOSAL.md](LOG-874_A5_EXECUTION_PROPOSAL.md). Architecture review: [LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md](LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md). Baseline verification at review start confirmed main HEAD `d7a1a4acf35f7a7dbe0fa835bf13e72e38a2d90a` and source blob `0377c683baad74ccb93b12a04d2359879dda1938`.

**Disposition: ACCEPTABLE IN PRINCIPLE WITH REQUIRED CORRECTIONS / OWNER AUTHORIZATION PENDING.** The reciprocal two-session schedules, isolated template-cloned databases, independent Django connection, bounded NOWAIT probes, no-write review SELECT, rollback and cleanup are suitable for the bounded O1 question.

Required correction: a visible granted `tuple` row in `pg_locks` must not be mandatory because PostgreSQL normally does not expose row-level locks in that view. Primary blocker evidence is `pg_blocking_pids(R_pid)=[H_pid]` plus the controlled fact that H holds the only conflicting target row lock; tuple rows are supplemental if present. Capture actual emitted SQL once per schedule for the pinned hash guard and one non-ANALYZE EXPLAIN per schedule as plan-only evidence; no E1 catalog rerun and no lock-order inference from EXPLAIN. `pgrowlocks` remains off; no automatic rerun.

No implementation, SQL probe, Django command, test or workflow was executed. Only the proposal and review documents were added and architecture/protocol documentation was updated. Approval for branch/PR implementation is pending. Merge and the single dispatch are not pre-authorized and require separate later owner approvals. A4/S.2/S.3 and Full Suite remain separately gated.


## LOG-874 — A5 harness implemented on branch; PR #8 open (2026-12-07)

**Owner authorization:** implement the additive A5 harness on a dedicated branch and open a PR targeting `main` — **branch + PR only**. Merge authorization: **NOT GRANTED**. Dispatch authorization: **NOT GRANTED**.

**Implementation record.** Base `main` HEAD `1aa7fef69c9dc1d81f7a5aa87aa9f24dfb1ce1b2`; `stores/review_services.py` blob `0377c683baad74ccb93b12a04d2359879dda1938` (unchanged). Branch `cloud/log-874-a5-lock-footprint`; implementation commit `6885c44143280ce24a81d6abb27fd767bd7ea8aa`; PR [#8](https://github.com/reza-7367/LOGISTICS/pull/8) (open, unmerged). PR #6 and its branch were not touched. Four additive files only:
- `.github/workflows/wp02-o1-a5-lock-footprint.yml` (manual `workflow_dispatch` only, 10-minute job timeout, `postgis/postgis:18-3.6`)
- `.github/scripts/wp02_o1_a5_run.sh`
- `.github/scripts/wp02_o1_a5_migrate.py`
- `.github/scripts/wp02_o1_a5_harness.py`

Design as implemented: a migrated template database (the pinned 47-migration manifest, SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`, applied once) and one fresh database cloned from it per schedule; one Python process per schedule; Session H (psycopg) and Session R (Django connection in its own thread, never commits) only; NOWAIT probe inside a savepoint; bounded timeouts and guaranteed rollback/teardown; no third observer connection, no background writer, no `pgrowlocks`, no automatic rerun. Evidence corrections incorporated: (1) primary blocker evidence is `pg_blocking_pids(R) == [H]` plus the harness-known H-held target row lock, a wait attributable to H's transaction id or the target relation, and no third client backend — a granted `tuple` row in `pg_locks` is recorded when present but never required; (2) the Django-emitted SQL (pre-captured without execution and as executed by R) must match the E1 SQL SHA-256 `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`, a mismatch is INCONCLUSIVE; one non-ANALYZE EXPLAIN per schedule is labelled "plan evidence only". The ORM queryset is unchanged (no `of=("self",)`). Expected A/B outcomes in the proposal remain predictions.

**Static inspection performed (and only this):** Python `py_compile` of both scripts, `bash -n` of the orchestration script, YAML parsing of the workflow (triggers: `workflow_dispatch` only; timeout 10), confirmation that the SQL normalization reproduces the E1 hash from the E1 job log's SQL text, and a jq evaluation of the summary logic on synthetic JSON (positive and INCONCLUSIVE cases). Result: no syntax errors; the summary logic classifies as intended. **No SQL, Django command, test, workflow dispatch or workflow run occurred; nothing was executed against PostgreSQL.** The Python harness has therefore never run against Django/PostgreSQL; its first execution will be the authorized run.

**Status: IMPLEMENTED ON BRANCH / PR OPEN / NOT MERGED / NOT DISPATCHED. A5 was neither executed nor validated.** O1/A5 remains OPEN pending PR review and a later, separately authorized merge and one-time dispatch. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices; A4/S.2/S.3/Full Suite not authorized.


## LOG-874 — PR #8 static implementation audit (2026-12-07)

PR #8 was independently reviewed from GitHub at branch head `3f8aea1a77556e37bbaf11859c681825874ff4bc`. The review was static only; no SQL, Django command, test, harness or workflow was run.

**Disposition: NOT READY FOR MERGE APPROVAL.** A P1 evidence gap remains in `.github/scripts/wp02_o1_a5_harness.py`: `cleanup["r_rolled_back"]` is set from thread termination plus an always-false commit-attempt flag, without explicitly verifying that R exited its atomic block and the database connection reached an idle transaction state after rollback. The final jq acceptance treats this flag as proof of rollback. Cloud must make rollback confirmation explicit and fail closed to INCONCLUSIVE whenever it cannot be verified.

Two P2 evidence improvements are also required: check the return value of the R query-start event wait instead of ignoring it, and include/assert R's transaction-isolation setting in the evidence bundle. The two-session design, blocker attribution, tuple-lock handling, SQL hash guard, plan-only EXPLAIN, fixture/model alignment, migration-manifest checks, cleanup orchestration and manual-only workflow were otherwise reviewed without another blocking finding.

**Next action:** Cloud to make only the bounded harness/evidence correction on the existing PR branch and update the review/status documentation. Then return the revised diff for another static review. No merge, dispatch, SQL, Django command, test or workflow execution is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices.


## LOG-874 — PR #8 audit corrections implemented (2026-12-07)

**Corrections made on PR #8's branch** (implementation correction commit `a7bf6d976dca4ed6cf24071a180f247db4cfc049`, on top of audit head `1227ae2f09a26708d40757bcf4f43c4c1849d7bc`; files: `.github/scripts/wp02_o1_a5_harness.py` and `.github/scripts/wp02_o1_a5_run.sh` only):

- **P1 — R rollback is now evidenced.** *Before:* `r_rolled_back` was `thread ended AND local commit flag false`, so it did not prove that R left `atomic()` or that PostgreSQL rolled back. *After:* `r_rolled_back` is true only if all hold: R's thread finished; no commit was attempted (R's connection `commit` is replaced by a guard that records and raises, so a commit cannot silently succeed); R's `atomic()` block exited and Django reports `in_atomic_block == False`; R's PostgreSQL connection is `IDLE` after the block (captured on every path before the connection is closed); and the server reports R's transaction id as `aborted` (`pg_xact_status`, queried from H after R has ended). H's rollback is likewise true only when H's transaction is `IDLE` afterwards. Exception, timeout and termination paths leave the flags false unless the same evidence exists. If either rollback cannot be proven, a conclusive observation-time result is **withheld and the schedule is reported INCONCLUSIVE** (the withheld value is kept as `pre_cleanup_classification`, never used for acceptance). The run script's summary acceptance now checks the new evidence (server status `aborted`, idle states, no commit attempt).
- **P2 — query start.** The result of `query_started.wait()` is a required check; a missing signal within the 10 s deadline is INCONCLUSIVE with the reason recorded.
- **P2 — isolation.** R's isolation (read from R's own session, with application_name and the timeouts) and H's isolation are recorded in `result.json` (`r_session`, `h_session`) and asserted equal to `read committed`; the summary acceptance requires both.

No application code, ORM, model, migration or schema changed; E0 and E1 untouched; the queryset and `of=` usage unchanged.

**Static evidence examined (and only this):** Python `py_compile` of the harness, `bash -n` of the run script, and a jq evaluation of the summary logic on synthetic JSON — the positive case passes (20 checks), and cases with `server_xact_status = committed` or `r_commit_attempted = true` fail as intended. The harness code paths were read line by line against Django's `atomic()` exit semantics and psycopg 3 transaction-status API. **No SQL, Django command, test, harness run, workflow dispatch or workflow run occurred; nothing was executed against PostgreSQL.** The corrected harness has never run against Django/PostgreSQL.

**Status: P1/P2 CORRECTIONS IMPLEMENTED ON BRANCH / PR #8 OPEN / NOT MERGED / NOT DISPATCHED / RE-REVIEW REQUIRED.** Merge authorization: NOT GRANTED. Dispatch authorization: NOT GRANTED. O1/A5 remains OPEN. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices; A4/S.2/S.3/Full Suite not authorized.


## LOG-874 — PR #8 re-review of rollback evidence and cleanup gates (2026-12-07)

Static re-review was performed against branch head `ab64e984d42d1254e9befd33c7b552b3469d390b`. The earlier P1 rollback-evidence finding and both P2 findings (query-start wait and transaction-isolation evidence) are addressed in the current harness and final summary.

Two new P2 findings remain:

1. The harness can spend up to approximately 20 seconds in its two sequential R-thread joins, but the shell's `timeout --kill-after=10` can SIGKILL the process after only 10 seconds of teardown. This can pre-empt termination fallback and evidence recording. It fails closed but does not meet the claimed graceful-cleanup bound. Align the grace period with the maximum internal teardown duration plus margin, or reduce the internal waits and document the bound.
2. The shell records `template_dropped=true|false`, but final jq acceptance does not require `template_dropped=true`. Add that as a required summary check so cleanup failure cannot coexist with `overall_passed=true`.

**Disposition: NOT READY FOR MERGE APPROVAL** until these two narrow corrections are made and reviewed. Review was static only: no SQL, Django command, test, harness or workflow execution occurred. PR #8 remains open and unmerged; no dispatch or merge is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside previously approved narrow slices.

### LOG-874 — PR #8 second-review corrections implemented (2026-12-07)

Cloud correction commit `d8ced1b` (file: `.github/scripts/wp02_o1_a5_run.sh` only). (1) The outer `timeout --kill-after` is now derived from the harness: teardown budget = 2 x `R_RELEASE_WAIT_S` (two sequential R-thread joins = 20 s, read from the harness by `sed` so the two cannot drift), kill-after = budget + 10 s = 30 s (never below 30); the 90 s run limit and the 10-minute workflow limit are unchanged, and SIGINT still lets the harness `finally`/`teardown` run first. If the process exits 137 (SIGKILL) the schedule result is forced to INCONCLUSIVE (`pre_kill_classification` retained, `harness_sigkilled=true` in the cleanup record) and the later `DROP DATABASE ... WITH (FORCE)` is containment only, never proof of R's rollback. (2) `finalize()` reads `template_dropped` from `run-context.txt` (exact line `template_dropped=true`) and adds an independent mandatory summary check "template database dropped"; `false` or an absent value yields `overall_passed=false`, and the check is visible in `a5-summary.json`. Static evidence only: `bash -n`, `sed` extraction (returns 10), jq synthetic evaluation (true->passed, false/absent->failed; SIGKILL override), and a read of the harness (`except BaseException` + `finally: teardown`). No SQL, Django command, test, harness run, workflow dispatch or run; no ORM/model/migration/schema/E0/E1 change; PR #8 open and unmerged; merge and dispatch not authorized; O1/A5 OPEN; Physical Design Freeze = NO.


## LOG-874 — PR #8 third static re-review: timeout grace remains insufficient (2026-12-07)

Reviewed against the GitHub branch head `2072e3a41424e3072dbfcfff975bf060d104218c`; PR #8 remains open and unmerged. The earlier P2-B template cleanup acceptance gap is **ADDRESSED IN STATIC REVIEW**: `finalize()` requires the exact `template_dropped=true` run-context line and includes an independent mandatory jq summary check, so false or missing evidence makes `overall_passed=false`.

**P2-A — timeout grace is improved but not yet proven sufficient.** The shell now derives a 30-second grace from two 10-second R-thread joins plus a 10-second floor/margin. However, the actual teardown path is not limited to those joins: after the first join it can execute `pg_terminate_backend()` through H (H's `statement_timeout` is 5 seconds), perform the second 10-second join, then query `pg_xact_status()` through H (again subject to the 5-second statement timeout), roll back/close H, write result and cleanup JSON, and flush the timeline. The two joins plus the two bounded SQL calls alone can consume the full 30 seconds, before rollback/close and evidence serialization overhead. Therefore `--kill-after=30` is not demonstrably greater than the full teardown budget and does not provide the stated margin. The current comment that the remaining statements are “a few short statements” does not establish a bound.

**Required narrow correction:** make the full teardown path explicitly bounded and derive `kill-after` from all bounded waits/SQL timeouts plus a real margin (or otherwise reduce the internal waits). Keep the 90-second harness limit and 10-minute workflow timeout unchanged. Preserve fail-closed behavior: any forced kill or incomplete cleanup/evidence must remain INCONCLUSIVE; database force-drop is containment, not rollback proof. Also ensure the shell's SIGKILL detection and missing/partial artifact handling cannot allow a conclusive classification after interrupted teardown.

No other new finding was identified in the reviewed run-script changes. The harness source itself remains unchanged from the prior reviewed version. Review was static only; no SQL, Django command, test, harness, workflow dispatch or workflow run was executed.

**Disposition: PR #8 NOT READY FOR MERGE APPROVAL.** P2-B is addressed; P2-A remains OPEN. No application code, ORM, model, migration, schema, E0 or E1 change is requested. No merge, dispatch or execution is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**.

### LOG-874 — PR #8 third-review P2-A implemented (2026-12-07)

Cloud correction commit `aa29b0e` (files: `.github/scripts/wp02_o1_a5_harness.py`, `.github/scripts/wp02_o1_a5_run.sh`; no ORM/model/migration/schema/E0/E1 change). **Teardown budget (traceable constants in the harness, read by the run script with `sed`):** two thread joins = `TEARDOWN_JOINS` 2 x `R_RELEASE_WAIT_S` 10 s = 20 s; six server round trips on H (rollback; `pg_terminate_backend`; rollback after it; `pg_xact_status`; rollback after it; connection close) = `TEARDOWN_H_ROUNDTRIPS` 6 x `H_STATEMENT_TIMEOUT_S` 5 s = 30 s, each now capped server-side by H's `statement_timeout`, which is built from the same constant; total 50 s. Local timeline/result/cleanup file writes are not network bound and are covered by the margin. **kill-after = 50 s + 15 s margin = 65 s.** The 90 s run limit and 10-minute workflow limit are unchanged (worst case per schedule 90 + 65 = 155 s, two schedules 310 s, before provisioning); SIGINT still lets `finally`/`teardown` run. Residual: a hung network connection that statement_timeout cannot cap would hit SIGKILL, which is fail-closed. **Fail-closed:** the harness writes `sched-x-complete.json` last. After the process, any non-zero exit (124 timeout, 137 SIGKILL, crash) or a missing/mismatched completion marker forces the result to INCONCLUSIVE (`pre_incomplete_classification` kept; a missing result stays MISSING); `harness_completed`/`harness_sigkilled` are recorded, and a new mandatory per-schedule summary check requires `harness_completed == true`. A missing or empty cleanup/result artifact already fails the existing checks, so no interrupted path can reach `overall_passed=true`. Forced database drop is containment only. Static evidence only: `bash -n`, `py_compile`, constant extraction (10/5/2/6; a missing constant fails closed), budget arithmetic (50 / 65), jq synthetic evaluation (clean case passes; incomplete, SIGKILL and forced-INCONCLUSIVE cases fail; marker match/mismatch/missing). No SQL, Django command, test, harness run, workflow dispatch or run; PR #8 open and unmerged; merge and dispatch not authorized; O1/A5 OPEN; Physical Design Freeze = NO.


## LOG-874 — PR #8 fourth static re-review: P2-A addressed (2026-12-07)

Reviewed the live GitHub branch `cloud/log-874-a5-lock-footprint` at head `d3b82221a5fcef0d20ea9301ca1e85cee7f51b8f`; PR #8 is open and unmerged. Branch comparison: 29 commits ahead of `main`, 0 behind. Review was static only.

**P2-A — teardown budget: ADDRESSED IN STATIC REVIEW.** The harness now declares plain numeric constants `R_RELEASE_WAIT_S=10`, `H_STATEMENT_TIMEOUT_S=5`, `TEARDOWN_JOINS=2`, and `TEARDOWN_H_ROUNDTRIPS=6`. The run script extracts these values from the harness and derives a 50-second teardown allowance plus a 15-second margin, for `timeout --kill-after=65`. H's psycopg connection builds its server-side `statement_timeout` from the same five-second constant. The two bounded joins account for up to 20 seconds; the six five-second slots conservatively cover the H rollback/terminate/status operations and connection close (the close itself is local and does not require a server response, so this accounting overestimates rather than understates the network round trips). The 90-second command timeout and 10-minute workflow timeout are unchanged.

**Fail-closed completion: ADDRESSED IN STATIC REVIEW.** The harness writes the per-schedule completion marker only after result, cleanup and timeline evidence have been written. The shell accepts completion only when exit code is zero and the marker's schedule/classification match the result. Any non-zero exit, missing/mismatched marker or missing/invalid result leaves the schedule non-conclusive; the summary independently requires `harness_completed == true`, `harness_sigkilled == false`, successful exit and cleanup/rollback evidence. A timeout/crash path therefore cannot pass acceptance merely because an earlier result file contained OBSERVED/NOT_OBSERVED. A forced database drop remains containment, not rollback evidence. Network stalls that exceed server-side bounds may still cause SIGKILL, but such a path fails closed.

**P2-B — template cleanup:** remains ADDRESSED; exact `template_dropped=true` is required by the final summary.

**Disposition:** the timeout/cleanup findings from the previous review are addressed in static review. No new blocking issue was identified in the reviewed changes. This is not runtime validation: the harness has not been run against Django/PostgreSQL. Cloud-reported `bash -n`, `py_compile` and synthetic jq checks are recorded as reported evidence, not independently rerun in this review. No SQL, test, Django command, harness, workflow dispatch/run, merge or schema/ORM/migration change was performed or authorized by this review. PR #8 remains open and unmerged; merge and dispatch still require separate explicit owner authorization. O1/A5 remains OPEN pending the owner's next gate decision; Physical Design Freeze = **NO**.


## LOG-874 — latest A5 runtime status (2026-12-08)

See [LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md](LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md). The single authorized run `47915191867` on commit `526ac2983f329eb1a87c39c6c9b86b816e09dbb8` failed closed at summary acceptance. Both schedules are **INCONCLUSIVE / MISSING** because the harness recorder raises `TypeError: Recorder.event() got multiple values for argument 'name'` while recording rollback checks. The artifact digest and all internal SHA-256 entries were independently verified. Provisioning of the pinned 47-migration disposable template succeeded and `template_dropped=true`; schedule DBs were dropped with zero residual backends, but H/R rollback was not proven. No joined-row-lock conclusion can be drawn. O1/A5 remains OPEN; Physical Design Freeze = **NO**. The one-time dispatch authorization is consumed; do not rerun until a narrow recorder-only correction is reviewed and a new explicit owner authorization is granted. This is the latest status and supersedes pre-run/open-PR statements above; PR #8 was merged as commit `526ac2983f329eb1a87c39c6c9b86b816e09dbb8`.

### LOG-875 — A5 Recorder correction (2026-12-08)

Cause of the earlier A5 failure (run `47915191867`): `Recorder.check()` called `self.event("check", name=name, passed=...)`, but `Recorder.event` was declared `event(self, name, **detail)`, so the keyword `name` collided with the positional parameter and raised `TypeError: Recorder.event() got multiple values for argument 'name'`. Change (`.github/scripts/wp02_o1_a5_harness.py` only, branch `cloud/log-875-a5-recorder-fix`, commit `9b458ff45c9f1f79f8608ce46ce47a3046e534fd`, base `main` `a50373243f069ee0e996caf912fc55227040c059`): the parameter is renamed `event_type`; the JSON timeline field remains `event`. All 15 `event` call sites (14 `rec.event(...)` plus the one in `check`) pass the event type positionally and their detail keywords are unchanged; the `check` call (detail key `name`) is now valid. Call-site review found no other collision (no call passes `event_type`, `self`, `ts` or `event`; the `**identity` keys do not collide). No other harness behavior changed: lock protocol, timeout, teardown and fail-closed logic, ORM/query/SQL/fixture/model/migration/schema, E0 and E1 are untouched. Validation: `python -m py_compile` syntax check only (passed) — this is not runtime correctness evidence; runtime validation has NOT been performed. The earlier A5 run remains invalid and INCONCLUSIVE/MISSING and is not evidence for or against the lock hypothesis. A new run needs separate owner authorization; none is granted. No workflow, test, SQL, Django command or A5 run was executed; main and PR #6 untouched. At the time this correction record was prepared, no PR had yet been created for this branch. PR #9 was subsequently opened for review.


## LOG-879 — A5 owner authorization and execution blocker (2026-12-08)

The Product Owner has now explicitly authorized a new bounded A5 runtime attempt following the merged Recorder correction and LOG-878 static audit. Authorization covers one dispatch of the manual workflow `.github/workflows/wp02-o1-a5-lock-footprint.yml` from corrected `main`, and independent review of its run/artifact. It does not extend to A4, S.2, S.3, Full Suite, unrelated workflows or production changes.

Current `main` was verified at `65c37158aa7732025fdf82aab8083ffb7d6bdd8c`; the workflow and corrected harness/runner were inspected. The GitHub integration available in this session does not expose a workflow-dispatch operation. The old failed run `47915191867` must not be rerun as a substitute because it ran against the pre-fix Recorder. Consequently no workflow, test, harness, Django command or SQL was executed. Authorization is **GRANTED / NOT YET EXERCISED**. O1/A5 remains OPEN; the old run remains INCONCLUSIVE/MISSING; Physical Design Freeze = **NO**. Dispatch the exact workflow once through an authorized GitHub Actions interface, then independently audit its artifact.


### LOG-880 — A5 runtime result and next gate (2026-12-08)

Run [48002865210](https://github.com/reza-7367/LOGISTICS/actions/runs/48002865210), attempt 1, ran the exact manual A5 workflow on `main` at `0a9adcc2978a71993b2546222d8fb5b064f2b993`. Both schedules are **INCONCLUSIVE**. In each, `pg_blocking_pids(R)` correctly returned exactly H, but the subsequent `pg_stat_activity` snapshot did not include R. Static correlation identifies the cause: H had already queried `pg_stat_activity` earlier in its still-open transaction, before R existed; PostgreSQL 18 retains the current-activity snapshot for the transaction until `pg_stat_clear_snapshot()` is called. The narrow candidate correction is to clear that snapshot immediately before the activity observation, preserving the two-session invariant. Official reference: https://www.postgresql.org/docs/18/monitoring-stats.html.

The artifact (ID `16141689855`) confirms both rollback proofs, no R commit, zero residual backends, both disposable DBs dropped, and `template_dropped=true`. Pre-captured SQL hashes match E1; execution hash and NOWAIT probe were not reached/recorded. No deadlock/40P01 was recorded. This run does not qualify the lock footprint or establish a deadlock result. O1/A5 remains OPEN; Physical Design Freeze = **NO**. The one-run authorization is consumed; do not change code or dispatch another A5 run without a separate owner authorization. No production code/schema, ORM, migration or other workflow changed.


## LOG-880 — snapshot correction implementation (2026-12-08)

The owner authorized a narrow correction after run `48002865210` showed both A5 schedules INCONCLUSIVE because H reused a stale `pg_stat_activity` snapshot. The harness now calls `pg_stat_clear_snapshot()` immediately before the activity query in `snapshot()`. This clears H's transaction-local activity snapshot so the observation can see R; it does not alter the lock protocol or application behavior. The change is on `cloud/log-880-clear-pg-stat-snapshot`, commit `5c99d3c4700054c25afc625ada9e05bdbb4196f9`; supporting audit: `LOG-880_PG_STAT_ACTIVITY_SNAPSHOT_CORRECTION.md`.

The correction is merged by PR #10 / Merge Commit `6e9e5b7d5a3ab7fa8b4923cb978f6183c38e49d8`. It remains unvalidated at runtime and makes no lock-design decision. One corrected manual A5 dispatch is owner-authorized; however, the available GitHub integration exposes no workflow-dispatch action. The run and artifact must be independently audited when dispatched through an authorized GitHub Actions interface. Until a conclusive corrected run passes acceptance, O1/A5 remains OPEN and Physical Design Freeze = **NO**. A4, S.2, S.3, Full Suite, unrelated workflows and production changes remain outside scope.

## LOG-881 — A5 runtime evidence and O1 bounded disposition (2026-12-08)

**A5: ACCEPTED / CLOSED for the exact protocol scope.** Run [48053725462](https://github.com/reza-7367/LOGISTICS/actions/runs/48053725462), attempt 1, ran on `main` commit `d6935aaf7d9933091c6fb4212d3070b7bbaa0933`. Job `147433727334` succeeded. Artifact `16164666637` was independently downloaded; ZIP SHA-256 `b555cc197fa60c70e35bf40d7788d57cdb78bca2924debdabd0f7c79762ac6cc` matches the GitHub API digest, and all 29 SHA256SUMS entries pass. Summary: 23/23 checks; Schedule A: 36/36; Schedule B: 36/36.

- **A / NOT_OBSERVED:** H held Store S; R was confirmed blocked by H and actively waiting on a transaction-ID lock; User N NOWAIT acquired successfully. R had not yet acquired a conflicting User N lock at that observation point.
- **B / OBSERVED:** H held User N; R was confirmed blocked by H and actively waiting on a transaction-ID lock; Store S NOWAIT returned `55P03`. R already held a conflicting Store S lock.
- **Bounded conclusion:** Store S precedes submitter User N in the exact tested execution. Both sessions were READ COMMITTED; exact E1 SQL hash matched in both; no third backend contaminated either observation. H rollback, R server-confirmed abort/no-commit, disposable DB cleanup and template drop all passed. No `40P01` deadlock was recorded.

The LOG-880 snapshot fix is now runtime-validated in this run. The result is not a universal lock-order guarantee and is not a deadlock reproduction. **O1 broader architecture review remains OPEN**: reconcile this bounded Store-before-User observation with relevant writer lock orders and the limits of the observed plan/fixture. No ORM/query change or broader implementation authorization follows automatically. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside separately approved narrow slices. See [LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md](LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md).


## LOG-882 — O1 source-level writer reconciliation (2026-12-08)

**Review baseline:** `main` at `5b3e31da08789b386e96f0aa13df71c2a16a54df`; source-only inspection. No code, SQL, Django command, test, workflow, database or production action was executed.

- LOG-881/A5 remains accepted for its exact joined review query, one-row fixture, database and observed plan. It supports Store S before submitter User N in that execution; it does not establish a total order over all joined relations or all possible plans.
- `submit_store_edit_request`, `add_store_member`, `reactivate_store_member` and `transfer_store_ownership` begin with Store locking before any explicit target-User lock or User-referencing insert. `update_store_member_role` and `deactivate_store_member` lock Store then membership, without an explicit target-User row lock.
- Checkout's first atomic block inserts optional UserAddress and Order (User FKs) before VendorOrder (Store FK). E1 confirms the relevant FKs are DEFERRABLE INITIALLY DEFERRED, but the actual order of deferred RI-trigger checks is unknown. This remains a conditional User-before-Store candidate, not an observed reverse edge or proven deadlock.
- StoreEditRequest.submitted_by and reviewed_by FK behavior, Django Admin/Collector paths, alternative production plans, and the complete cross-module writer inventory remain outside this bounded reconciliation.

**Disposition:** A5 protocol CLOSED for exact scope; O1 broader architecture OPEN / EVIDENCE-FIRST; C2 Checkout ordering remains OPEN. Next evidence is the existing LOG-865 A4 observation: real Checkout blocked at COMMIT behind a Store holder, with User N `FOR UPDATE NOWAIT` probes, repeated with and without the optional saved-address insert. A4 requires separate explicit authorization and was not run. No ORM `of=("self",)` change is proposed or authorized. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. Full source audit: [LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md](LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md).


## LOG-883 — A4 harness readiness (2026-12-08)

**Owner authorization:** GRANTED for exactly two real-Checkout observations: (1) with the optional UserAddress insert and (2) without it. The protocol is a Store-holder / Checkout-COMMIT-wait / independent User `FOR UPDATE NOWAIT` observation. It is not a deadlock test.

**Prepared on branch:** `cloud/log-883-a4-checkout-observation` (based on main HEAD `fd6157d52ee1b700730a4fdf4ad3fc8365fcff8a`). Files:
- [LOG-883_A4_EXECUTION_HARNESS.md](LOG-883_A4_EXECUTION_HARNESS.md)
- `.github/scripts/wp02_a4_checkout_fk_order_observation.py`
- `.github/workflows/wp02-a4-checkout-deferred-fk-order-observation.yml`

The workflow is manual-only and requires `main`; it uses a job-local PostgreSQL 18/PostGIS service, the pinned 47-migration E1 provisioner, and the exact three C2 deferred FKs. The harness invokes the actual `orders.views.order_create` view through Django's test Client. It records backend identity, `pg_stat_activity`, `pg_blocking_pids`, `pg_locks`, redacted SQL trace, independent NOWAIT result, committed row counts and checksums.

**Not executed:** No PR merge, Python syntax check, Django command, SQL experiment, test or Actions dispatch has occurred. The connected GitHub integration exposes no `workflow_dispatch` operation. The harness has source-level review only; runtime behavior remains unvalidated. Do not interpret preparation as A4 evidence. After PR review/merge, the workflow must be manually dispatched once on `main`, then its artifact independently audited.

**Current gates:** A5 CLOSED for its exact bounded scope; O1 OPEN / EVIDENCE-FIRST; C2 OPEN pending A4 runtime observation; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. No ORM `of=("self",)` or other application change is proposed by LOG-883.


## LOG-884 — A4 first runtime attempt and harness-only correction (2026-12-08)

Run [48061551859](https://github.com/reza-7367/LOGISTICS/actions/runs/48061551859) on commit `707f6bdf6abb34e7785e5fc1da5791f12378159b` provisioned PostgreSQL 18.6/PostGIS 3.6.4, applied the exact pinned 47-migration manifest, completed the FK preflight and uploaded partial evidence. Both variants failed before the Checkout request: test-client `force_login` attempted to write to `django_session`, which is absent because the provisioner intentionally applies only the pinned manifest and skips post-migrate handlers. Both cases are INCONCLUSIVE; `wait_observed=false`, `user_probe=null`; no COMMIT wait or User/Store ordering observation occurred. A separate report-stage `None` dereference also occurred.

The Harness-only correction on `cloud/log-884-a4-harness-session-fix` uses Django signed-cookie sessions for synthetic test-client login/cart state and makes both per-case and aggregate probe reporting null-safe. It does not add a migration, alter the 47-migration manifest/hash, or change application code, ORM, schema or production settings. The existing workflow compiles the harness before database setup. After review and merge, one manual rerun on main is required; the current GitHub connection cannot dispatch it. O1/C2 remain OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices.


## LOG-885 — A4 cart-session persistence correction (2026-12-08)

The second A4 run is [GitHub Actions run 48117888919](https://github.com/reza-7367/LOGISTICS/actions/runs/48117888919), on merge commit `39a43c464f48bdb2bb8137d16bd66bb3e574c32c`. LOG-884's signed-cookie session change removed the missing-`django_session` exception: both test-client requests authenticated far enough to issue a User lookup. However, each request returned HTTP 302 to `/`, and the only captured request SQL was the authenticated User fetch. In `orders.views.order_create`, the first branch redirects to the store list when `len(Cart(request)) == 0`; therefore the synthetic cart was not present in the request session. Django's signed-cookie SessionStore does not persist post-login session mutations through the test client's `session.save()` in the way this harness assumed. Both cases remained `INCONCLUSIVE_CHECKOUT_REQUEST_NOT_SUCCESSFUL`, `wait_observed=false`, `user_probe=null`. No Checkout COMMIT wait, User/Store ordering observation, or deadlock conclusion exists.

The LOG-885 harness-only correction changes the temporary session engine to Django's cache backend, using the settings module's default process-local LocMemCache. This retains the exact pinned 47-migration schema and avoids creating `django_session`. It also adds a mandatory pre-request round-trip assertion: after force_login and cart insertion, a fresh `client.session` read must equal the exact expected cart; otherwise the harness fails at setup with an explicit diagnostic before starting the Checkout observation. No application model, view, ORM, migration, production setting, or schema is changed.

**Evidence boundary:** run 48117888919 confirms that the session-table setup error is gone, but it is still FAILED / INCONCLUSIVE. Its HTTP 302 behavior is consistent with the empty-cart guard and does not qualify as evidence for either lock order. O1/C2 remain OPEN / EVIDENCE-FIRST. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside separately approved narrow slices. After review and merge, one new manual A4 run is needed to evaluate the round-trip assertion and, only if it passes, the two bounded Checkout observations.


## LOG-892 — A4 repeat-run status (2026-12-09)

A4 run [48275789724](https://github.com/reza-7367/LOGISTICS/actions/runs/48275789724) passed on `main` commit `fc10b192d019d0f79208cede3e01a558df86856c`. Both real Checkout variants reached a verified COMMIT wait behind exactly the Store holder, both independent User NOWAIT probes returned `55P03`, and both Checkout requests committed after Store release with the expected row counts. Artifact ZIP digest and all seven internal checksums were independently verified. Environment: PostgreSQL 18.6, PostGIS 3.6.4, Django 6.1.3; A4-specific 51-migration manifest SHA `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.

This is a repeat confirmation, not a broader qualification: C2 remains CLOSED only for the exact two A4 variants, fixture, source commit, schema and plan. The result supports Checkout's bounded User-before-Store conflicting-lock/wait prefix; it is not a reciprocal deadlock reproduction and records no `40P01`. O1 broader writer inventory remains OPEN; C3/C4 remain separate. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. No app/ORM/model/migration/production change or Full Suite was made. See [LOG-892_A4_REPEAT_RUN_AUDIT.md](LOG-892_A4_REPEAT_RUN_AUDIT.md).


## LOG-893 — LOG-889 reciprocal deadlock evidence (2026-12-09)

GitHub Actions run [48280684066](https://github.com/reza-7367/LOGISTICS/actions/runs/48280684066), job `148222127506`, artifact `16272800007`, ran on `main` commit `f955d218f2a589c9bfce5be1f4c472100b6a8eaa`. PostgreSQL 18.6 independently logged the reciprocal wait cycle between Checkout PID 183 and Review PID 185 and emitted `deadlock detected`; the Checkout worker received SQLSTATE `40P01`. The Review worker's exact locking SQL hash matched A5. The 51-migration A4 schema was used.

The workflow concluded FAILED because the observer expected the trailing `FOR UPDATE` clause in `pg_stat_activity.query`; that field was truncated at 1,023 characters. The last activity sample nevertheless records Review waiting on Checkout's transaction. The report's `deadlock_proven=false` is a harness false negative: its normal-path acceptance logic was bypassed by the observer exception, while PostgreSQL's own DETAIL and worker SQLSTATE independently prove the exact controlled deadlock. Cleanup passed: both workers finished and no experiment backends remained. Artifact ZIP digest and all seven payload checksums passed independent verification.

A harness-only predicate correction is prepared on `cloud/log-893-log889-query-truncation-fix`; no app/ORM/model/migration/production change or Full Suite was made. Structured observer acceptance remains pending a corrected manual run. The proof is limited to the exact controlled interleaving and does not establish natural production timing. O1 remains OPEN; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. See [LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md](LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md).


## LOG-894 — corrected LOG-889 reciprocal deadlock run accepted (2026-12-09)

Run [48301763215](https://github.com/reza-7367/LOGISTICS/actions/runs/48301763215), job `148295634362`, artifact `16283546838`, succeeded on `main` commit `0d4403ba4449d4039e6dbaea9ee2039449b3a408`. The artifact ZIP SHA-256 `a981a95f0b5341f61b7398a8f223152ba8975c476a54c9a5dc804770cebe9c6b` matches GitHub's digest; all seven internal SHA256SUMS entries pass. PostgreSQL 18.6/PostGIS 3.6.4, Django 6.1.3, READ COMMITTED and the pinned A4 51-migration manifest were used.

The report confirms `protocol_completed=true`, `deadlock_proven=true`, `outcome=DEADLOCK_REPRODUCED`. Checkout PID 180 / XID 876 waits at COMMIT on Review PID 182 / XID 877; Review waits on Checkout's User transaction. User and Store NOWAIT probes both return `55P03`; reciprocal `pg_blocking_pids` edges and lock snapshots are recorded; PostgreSQL detects the deadlock and Review receives `40P01`. The Review SQL hash exactly matches A5. Both workers finish, residual experiment backends are zero and cleanup passes.

**Important boundary:** the harness deliberately stages the actual deferred `Order.user_id` FK check IMMEDIATE then DEFERRED immediately before VendorOrder INSERT, bringing the real User KEY SHARE lock earlier than natural COMMIT timing. A4 independently observed the natural Checkout COMMIT wait prefix. Thus LOG-889 proves the exact controlled reciprocal deadlock, not that unmodified production requests naturally hit the same timing. The corrected observer issue from LOG-893 is resolved.

**Disposition:** LOG-889 protocol and bounded reproduction **CLOSED / PASS**. O1 broader writer/architecture inventory remains OPEN; C3/C4 remain separate. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. No application/ORM/model/migration/production change or Full Suite was made. Full audit: [LOG-894_LOG889_CORRECTED_RECIPROCAL_DEADLOCK_RUN_AUDIT.md](LOG-894_LOG889_CORRECTED_RECIPROCAL_DEADLOCK_RUN_AUDIT.md).


## LOG-895 — expanded O1 Store/User and Orders writer inventory (2026-12-09)

Read-only source inventory on main HEAD `5bdb571547352562c4d0e5446a5d55f2e8c0d863` mapped the existing Checkout/Review controlled deadlock and additional source-level candidates. `add_store_member` and `reactivate_store_member` use Store `FOR UPDATE` before target User `FOR UPDATE`; a Checkout buyer can be that target, so both require separate runtime qualification. Ownership transfer uses `FOR NO KEY UPDATE` and is not the same FK KEY SHARE conflict. `record_store_return_inspection` retains S10/P1: joined Receipt/Store/VendorOrder/Authorization locking without Order-first serialization, unlike adjacent Order-first paths. User profile/address writes, User/Store admin CRUD, Store deletion and Order deletion are inventoried as separate privileged/unqualified lanes. No new runtime proof, code change, SQL, tests, workflow or production action. O1 remains OPEN; C3/C4 separate; Physical Design Freeze = **NO**. Full source audit: [LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md](LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md).


## LOG-897 Run #1 — failure audit and correction gate (2026-12-09)

The first manual run passed baseline guard, Python compilation, disposable PostgreSQL preflight and 51 pinned A4 migrations. It then failed before either membership service was called: Checkout returned HTTP 200 instead of the expected payment redirect, so no deferred User FK staging, NOWAIT probes, reciprocal wait graph or PostgreSQL `40P01` occurred. The SQL audit separately failed on Django's transaction requirement for compiling `select_for_update()`. Artifact ZIP digest and all payload checksums were verified. The reports show no residual experiment backends; the cleanup flag remains false/inconclusive because the exception path omitted worker-finished state. A narrow harness-only correction was merged via [PR #29](https://github.com/reza-7367/LOGISTICS/pull/29); application source, ORM, models, migrations and schema are unchanged. Full audit: [LOG-897_RUN1_FAILURE_AUDIT.md](LOG-897_RUN1_FAILURE_AUDIT.md).


## LOG-897 Run #2 — evidence status (2026-12-09)

- Workflow [48401582088](https://github.com/reza-7367/LOGISTICS/actions/runs/48401582088): SUCCESS; artifact `16333640773`; ZIP SHA-256 `b153eb4ea28e7619145d454d19c48bab3053c21c845209ab13829f2c7de43b7f`.
- `add_store_member`: controlled reciprocal deadlock PROVEN by PostgreSQL `40P01`; real Checkout redirect, reciprocal wait graph, both NOWAIT probes `55P03`, cleanup PASS.
- `reactivate_store_member`: same independent acceptance, separately proven.
- Return-inspection SQL/EXPLAIN audit PASS (plain EXPLAIN only); runtime lock footprint/one-way serialization NOT YET TESTED.
- These proofs are limited to exact harness-controlled deferred-FK interleavings; not evidence of natural production occurrence/frequency.
- O1 PARTIALLY MAPPED / OPEN; C3/C4 separate/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO. No application/schema remediation and no Full Suite.

## LOG-898 — Return Inspection runtime lock footprint accepted (2026-12-10)

Run [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) succeeded on `main` commit `8428b0827084fef029c25faeb10b72857d8b3d1f`. PostgreSQL 18.6 / PostGIS 3.6.4; pinned A4 51 migrations. Artifact `16337035793`; ZIP SHA-256 `fd09e9cf49aaae4f7579a34fd5f4abbea1166fb696f75f5eb50a9d8c6ac2967c`; all six payload checksums passed. Runtime NOWAIT probes confirmed the Inspection transaction held Receipt, Store, VendorOrder and Authorization, but not parent Order. The real Order-first receipt writer waited on the Inspection-held VendorOrder while holding Order; Inspection had no blocker. Both workers completed, counts matched and cleanup passed. Classification: `ONE_WAY_SERIALIZATION_OBSERVED`; no deadlock/40P01 was claimed.

## LOG-899 — Return Inspection reverse-edge source audit (2026-12-10)

Read-only source review found no source-supported reverse Order edge after the Inspection service's joined locking query. Its membership authorization lookup is read-only; its later locked queries are scoped to inspection evidence; its insert references the receipt and inspecting User. Order-first receipt/readiness/handover/authorization writers may wait at VendorOrder, but the reviewed Inspection path does not subsequently request Order. The shipped→completed VendorOrder transition is also Order→VendorOrder and does not then acquire Store. No Return Receipt/Inspection admin writer was found in the inspected Store admin module; privileged deletes/cascades remain a separate unqualified lane, with PROTECT relationships on the return evidence chain.

**Disposition:** LOG-898 CLOSED for its exact runtime footprint and one-way schedule. LOG-899 narrows S10/P1 but does not close it: joined-row acquisition sequence, all writer plans, direct SQL/admin maintenance, production interleavings and the business invariant for Order serialization remain unresolved. O1 PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze NO; Global Implementation Authorization NO-GO. No application/ORM/model/migration/SQL/test/workflow/schema/trigger/production-setting changes were made in LOG-899. Full audit: [LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md](LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md).


## LOG-900 — C3/C4 deletion and cascade source audit (2026-12-12)

**Scope/result:** read-only source and catalog reconciliation. StoreAdmin and UserAdmin have no custom deletion lock protocol and retain Django Collector behavior. StoreMembership.store is model CASCADE but its current-schema E1 FK is deferred NO ACTION; the Collector statement/lock order is unproven. User→Vendor is model CASCADE; Store→Vendor is PROTECT; E0/E1 capture the two deferred FK relationships relevant to C4. Neither candidate has a runtime wait graph or deadlock evidence.

**C3 gate:** only a Store with empty Collector protected/perms_needed, and an exact, pre-approved cascade set excluding every Store PROTECT dependant, can be used. **C4 gate:** only a target User with existing Vendor, no Store, no Membership, no Orders, no return/fulfillment/courier/readiness/handover or other PROTECT-dependent business history, and an exact minimal Collector deletion set can be used.

**Next:** prepare C3/S.2 execution proposal first; do not dispatch or execute until separately approved. C4/S.3 remains second. No SQL, Django command, test, workflow, database, application, ORM, model, migration, admin or production-setting change was made in LOG-900. C2 OPEN / EVIDENCE-FIRST; O1 runtime lock-order question separately gated; Physical Design Freeze NO; Global Implementation Authorization NO-GO. Full audit: [LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md](LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md).


## HISTORICAL — LOG-901 C3/S.2 Store deletion runtime proposal before first dispatch (2026-12-12)

At initial package creation the owner had approved one run and the manual-only workflow/harness were ready but not yet dispatched. This pre-run status was superseded by the four execution records and the current correction branch above. Full proposal: [LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md](LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md).


## HISTORICAL — LOG-901 C3/S.2 execution package status before first dispatch (2026-12-12)

This was the pre-dispatch status snapshot for the original one-run package. It is retained as historical context only; the four actual attempts and current harness-correction status are recorded in the checkpoint above.


> **LATEST C3/S.2 CHECKPOINT — LOG-901 RUN #2 (2026-12-12):** Run [48966339066](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066) passed baseline, compile, disposable PostgreSQL preflight, corrected A4/E1 manifest wiring and all 51 A4 migrations, then failed during harness Django bootstrap before fixture creation. Root cause: repository root was added to `sys.path` after `django.setup()`, with no `sys` import. No Collector/delete/member workers, wait graph or `40P01` were reached. Artifact [16613427315](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066/artifacts/16613427315), SHA-256 `0b248caecbb7e1699f10aec719e3bb9c08b8488359685e4b1afa4fd316ca9d5f`. Harness-only correction and pre-DB bootstrap smoke gate prepared on `cloud/log-901-run2-bootstrap-fix`; **not dispatched**. The second-run authorization is consumed; any third run requires fresh explicit approval. C3 remains OPEN / UNCLASSIFIED; C4/S.3 deferred; Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-901_RUN2_FAILURE_AUDIT.md`.

## LOG-901 Run #3 — current status (2026-12-12)

**INCONCLUSIVE / FAILED BEFORE CONCURRENCY SCHEDULE.** Run [48973166179](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179) passed all 51 pinned A4 migrations, fixture creation and exact Collector preflight. Admin test-client authentication then queried missing `django_session` and failed before the expected Membership DELETE. No membership worker, lock observation, reciprocal wait or `40P01` occurred. Artifact [16615834989](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179/artifacts/16615834989), ZIP SHA-256 `5fb73e03084b00b17d0d1bd589d4fb3b6ce9711369e6445316ec160ee07acf57`; internal checksums verified.

A narrow harness-only signed-cookie session correction is prepared on `cloud/log-901-run3-session-backend-fix`; it changes no application settings, models, migrations, schema or schedule. No validation or dispatch has occurred on the branch. The third-run authorization is consumed; a fourth attempt requires fresh explicit approval. C3 remains OPEN / NOT CLASSIFIED; C4/S.3 deferred; O1 PARTIALLY MAPPED / OPEN; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**.


## CURRENT CHECKPOINT — LOG-902 C3/S.2 remediation design (2026-12-12)

LOG-901 Run #5 [49018745720](https://github.com/reza-7367/LOGISTICS/actions/runs/49018745720) is accepted as `DEADLOCK_REPRODUCED` for its exact controlled interleaving: real StoreAdmin/Collector deletes OWNER Membership before Store while real `add_store_member` locks Store before OWNER Membership; PostgreSQL recorded reciprocal waits and SQLSTATE `40P01`.

LOG-902 source review confirms `stores/services.py` uses Store `select_for_update()` before OWNER Membership locks, while `StoreAdmin` in `stores/admin.py` does not override `delete_model` or `delete_queryset`. The proposed remediation is a shared transaction-aware Store-first deletion service wired to both Admin single and bulk deletion callbacks. Bulk path must lock all selected Store rows in ascending PK order before Collector execution.

Design: [LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md](LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md).

**No application change or validation was performed.** This is a design-only branch/PR. Implementation and any corrected runtime experiment require a separate explicit decision. C4/S.3 DEFERRED; O1 PARTIALLY MAPPED / OPEN; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-903 — Store deletion call-site audit (2026-12-12)

Bounded source review finds StoreAdmin's default single-object and bulk Collector paths are the only explicit in-repository Store deletion entry points in the reviewed application source. No Store deletion service or direct Store instance/queryset deletion call was found in the inspected modules. Future supported callers must use the shared Store-first service; service-only design does not intercept arbitrary direct ORM or raw SQL.

**Additional business-data gate:** `VendorOrder.store` uses CASCADE. Store deletion can collect VendorOrder and further item/status-log history; PROTECT relations block some cases but do not guarantee every order record is protected. Preserve Collector preview and review every collected model/PK/count. Whether Store deletion must be prohibited whenever VendorOrder history exists remains an owner/business-policy decision.

Full audit: [LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md](LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md). Static review only; no code, tests, commands, SQL, database or workflow execution. C3 proven for exact Run #5 schedule; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-904 — Accepted Store history-retention policy (2026-12-13)

**Owner decision: ACCEPTED.** A Store with at least one VendorOrder row may not be physically deleted, regardless of payment/status/age. Use deactivation or retirement; retain all order and operational history.

Not implemented. Future enforcement must cover Admin single and bulk delete in the Store-first transaction and must not partially delete history-bearing Stores in a bulk operation. The concurrency boundary with checkout is still open: `orders/views.py:159-207` creates VendorOrder atomically but does not explicitly lock Store in that path. Prove FK/row-lock serialization under deployed PostgreSQL isolation or add a compatible Store-first checkout lock before relying on the history check. Preserve all other Collector/PROTECT behavior.

Whether existing `is_active=False` fully represents retirement or a distinct state/timestamp is needed remains undecided. Policy approval does not authorize application code, schema changes, or runtime validation. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-905 — Store lifecycle and order-history retention design (2026-12-13)

**Accepted policy:** LOG-904-D1 prohibits physical deletion of any Store with at least one VendorOrder, regardless of status/payment/age. This is not yet implemented.

**Source findings:** `Store.is_active` currently means admin approval/publication (default false); public Store list/detail and cart validation use it. `Store.is_open` is the separate order-intake switch. Existing Store membership permission helpers intentionally do not require public approval for management access. Therefore `is_active=False` should not be overloaded as a durable retirement state.

**Proposed design:** retain `is_active` for admin approval; add a separate lifecycle status (`ACTIVE`, `SUSPENDED`, `RETIRED`) with explicit retirement metadata. Public discovery/new checkout require approval plus lifecycle ACTIVE plus existing open/hours/product checks. Preserve authorized management and existing VendorOrder processing after suspension/retirement. Backfill existing rows to lifecycle ACTIVE if approved; do not infer retirement from legacy `is_active=False`.

**Deletion:** both Admin single and bulk paths use a shared Store-first transaction. Any VendorOrder history blocks physical deletion. Bulk is all-or-nothing. Stores without VendorOrder history retain standard Collector and PROTECT semantics.

**Checkout race:** Checkout currently writes optional UserAddress and Order before VendorOrder and does not explicitly lock Store first. Proposed correction locks all included Store rows in ascending PK order before any UserAddress/Order/VendorOrder write, revalidates the locked rows, and uses the same `FOR UPDATE` protocol as membership services. Effective deployed PostgreSQL isolation, database alias and FK behavior must be confirmed; a transaction-wide snapshot such as REPEATABLE READ can make a later existence query stale even after waiting for the Store lock. All supported VendorOrder creation paths must use the protocol.

Design record: [LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md](LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md). No code/model/migration/schema/trigger/production setting/test/SQL/Django command/workflow/runtime experiment changed or executed. Lifecycle model, retirement metadata, reversibility and bulk UX remain proposed; implementation and runtime validation require separate explicit authorization. C3 remains proven only for exact LOG-901 Run #5 schedule; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-906 — Lifecycle model decision accepted (2026-12-13)

**Accepted owner decision LOG-906-D1:** `is_active` remains admin approval/publication only; a distinct lifecycle status has exactly `ACTIVE`, `SUSPENDED`, `RETIRED`; `is_open` remains the manual order-intake switch. Legacy `is_active=False` is not evidence of retirement. Public discovery/new checkout must include lifecycle ACTIVE plus existing approval/open/hours/product checks; authorized management and existing order history remain accessible after suspension/retirement.

This resolves the lifecycle representation choice, not implementation authorization. Retirement metadata, RETIRED reversibility, bulk UX and deployed PostgreSQL isolation remain open. No application code/model/migration/schema/test/SQL/Django command/workflow/runtime experiment changed or executed. LOG-904-D1 remains binding. C3 exact-schedule only; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-907 — Accepted lifecycle audit and controlled reactivation (2026-12-13)

**Accepted:** `RETIRED` cannot be reactivated through ordinary lifecycle operations. A specially authorized operation may reactivate it to `ACTIVE` only with a mandatory reason and actor attribution. All transitions are recorded in a dedicated `StoreLifecycleEvent` history containing previous/new status, timestamp, actor and reason. The current `Store.lifecycle_status` remains authoritative; ordinary application paths must not update/delete historical events. Exact schema, DB-level protections and retention rules remain open.

No application code/model/migration/tests/SQL/Django commands/workflow/runtime action was performed or authorized. Bulk UX and PostgreSQL isolation/router/FK qualification remain open. LOG-904-D1 remains binding; C3 exact-schedule only; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-908 — VendorOrder creation and transaction settings source audit (2026-12-13)

**Static finding:** the only explicit production VendorOrder creation call found in the reviewed application paths is `orders/views.py:191` within `order_create`. The atomic block can create UserAddress and parent Order before it creates VendorOrder rows; no Store `select_for_update()` occurs first. `VendorOrder.store` is `CASCADE`. Settings source declares one default PostGIS alias and no router, `ATOMIC_REQUESTS`, or explicit isolation override. Django 6.1.3 and psycopg 3.3.8 are pinned.

**Not established:** actual deployed `transaction_isolation`, database/role defaults, proxy/pool settings, actual connection alias, outer transaction boundaries, FK deferrability/validation, and full cross-path lock graph. No PostgreSQL connection or runtime query was made. See `LOG-908_VENDORORDER_CREATION_AND_POSTGRES_TRANSACTION_SETTINGS_AUDIT.md`.

No application code/model/migration/test/SQL/Django command/database/workflow changed or ran. Implementation and runtime qualification remain separately gated. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-909 — StoreLifecycleEvent and Admin deletion source audit (2026-12-13)

Current source remains pre-implementation: Store has no `lifecycle_status` or `StoreLifecycleEvent`; StoreAdmin has no custom `delete_model` or `delete_queryset`, so default single/bulk Collector paths remain. The existing StoreOrderReadiness event guard blocks ordinary update/delete paths but does not block QuerySet `bulk_update`/`bulk_create`, and is not sufficient as a complete append-only template. Recommended event retention direction for owner review: nullable Store FK with SET_NULL plus immutable Store identity snapshot, so lifecycle evidence can survive permitted deletion of a no-order Store. Actor retention and exact Admin failure/message handling under Django 6.1.3 remain open. Full audit: `LOG-909_STORE_LIFECYCLE_EVENT_AND_ADMIN_DELETE_AUDIT.md`.

No application code/model/migration/test/SQL/Django command/database/workflow changed or ran. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-910 — Owner-approved StoreLifecycleEvent retention decision (2026-12-13)

Accepted: nullable `StoreLifecycleEvent.store` FK with `on_delete=SET_NULL`, plus immutable Store identity snapshot preserving at least the historical Store PK. Events survive permitted deletion of no-VendorOrder Stores. LOG-904-D1 still prohibits physical deletion of any Store with VendorOrder history. Exact additional Store snapshot fields, actor FK/identity retention, full append-only enforcement, Django 6.1.3 Admin rejection UX, and runtime PostgreSQL/lock-graph qualification remain open. Full decision: `LOG-910_ACCEPT_STORE_LIFECYCLE_EVENT_RETENTION.md`.

No application code/model/migration/test/SQL/Django command/database/workflow changed or ran. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-911 — Actor retention / append-only design checkpoint (2026-12-13)

**Status:** proposal documented; owner decision pending. Recommended actor relationship is nullable FK + SET_NULL with immutable event-time actor PK and username/display-label snapshot; no email or unrelated profile data. Account deletion should not be blocked by historical events. Lifecycle service is the sole supported event-insert path; ordinary app/Admin/API paths must not edit/delete events, and bulk_create must not bypass transition validation. ORM and database protections must account for the narrow FK-to-NULL operation required by Store/actor SET_NULL. Database-level claims remain conditional on qualified runtime/migration roles and PostgreSQL behavior.

See [LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md](LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md). No application code/model/migration/tests/SQL/Django commands/database connection/workflow/runtime experiment changed or run. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**.


## LOG-911-D1 — Accepted actor retention / append-only decision (2026-12-13)

**Status:** owner-approved design. Actor FK is nullable with SET_NULL; account deletion must not block or erase lifecycle history. Preserve historical actor PK and event-time username/stable display label; do not retain email or unrelated personal data, and document privacy/access/retention controls. Lifecycle transition service is the sole supported insertion path; ordinary app/Admin/API paths cannot edit/delete events or bypass validation through bulk_create. Append-only protections cover instance, queryset, bulk ORM and Admin/API surfaces. The Store/actor SET_NULL referential action may null only the live FK; event facts and snapshots remain immutable. Prefer distinct runtime and migration/table-owner DB roles where feasible, with PostgreSQL behavior qualified.

See [LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md](LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md). No application implementation, models, migrations, tests, SQL, Django commands, database connection, workflow or runtime experiment was performed or authorized. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**.


## LOG-912 — StoreLifecycleEvent final model/enforcement design (2026-12-13)

**Design status:** detailed target documented; not implemented and not yet frozen. Canonical design: [LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md](LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md).

Model target includes Store FK SET_NULL plus PK/name/slug snapshots; actor FK SET_NULL plus actor PK and privacy-safe label; previous/new status; required reason; immutable created_at. The repository's User username is mobile, so mobile/email/username/str(actor) must not be copied; use full name or neutral “کاربر”. Transition service must lock Store first and atomically update status + append event. RETIRED reactivation remains exceptional.

Append-only controls cover instance, queryset and bulk ORM operations, Admin and API. Django Collector implements SET_NULL through an UPDATE path that must be qualified; only live FK non-NULL-to-NULL transitions may be permitted. Database-role/trigger limits are documented, including the inability to prove Collector origin under the same runtime role and the optional stored-procedure-only INSERT boundary.

StoreAdmin deletion target: shared Store-first service; any VendorOrder blocks physical deletion; bulk is all-or-nothing. Django 6.1.3 Admin rejection/confirmation UX and actual deployed PostgreSQL isolation/transaction semantics remain unqualified. No app code/model/migration/tests/SQL/Django commands/database/workflow/runtime action was performed. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-913 — PostgreSQL event security-boundary proposal (2026-12-13)

**Status:** two open LOG-912 security questions have a recommended resolution; owner acceptance and implementation gates remain open. See [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md).

Recommended insertion boundary: service-only supported application API, non-owner runtime DB role with SELECT/INSERT and no table UPDATE/DELETE; no SECURITY DEFINER-only insert function in this phase. Explicit residual: compromise of runtime credential can issue direct INSERT.

Recommended SET_NULL boundary: permit only non-NULL→NULL changes to live store_id/actor_id, with column-level grants and trigger-protected immutable facts/snapshots. Explicit residual: PostgreSQL cannot prove same-role nulling was caused by Django Collector; premature nulling remains technically possible.

No implementation or runtime qualification occurred. Role separation, actual grants/ownership, deployed PostgreSQL, Django 6.1.3 Collector SQL and disposable DB tests remain prerequisites. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-913-D1 — Owner-approved PostgreSQL event security boundaries (2026-12-13)

Owner explicitly accepted both LOG-913 recommendations:

1. **Event insertion:** the lifecycle transition service is the only supported application insertion path. The non-owner runtime DB role may retain direct INSERT privilege; no SECURITY DEFINER-only insertion function is required in this phase. Accepted residual: compromise of the runtime credential can permit direct/fabricated INSERT.
2. **SET_NULL:** only live `store_id` and `actor_id` may change from non-NULL to NULL. FK reassignment to another non-NULL value and changes to event facts/snapshots remain prohibited. Accepted residual: PostgreSQL cannot prove that a same-role FK nulling originated from Django Collector; premature nulling remains technically possible.

These boundaries define the accepted design threat model, not absolute immutability or protection against runtime credential compromise, table owner, migration role, superuser or privileged operator. The decision does not authorize implementation, model/code changes, migrations, tests, SQL, Django commands, database connections, workflow dispatch or runtime validation.

See [LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md](LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md) and [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md). Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**.


## LOG-914 — PostgreSQL role, Django Collector and trigger qualification (2026-12-13)

Read-only source qualification of the LOG-913-D1 design against the pinned Django 6.1.3 source and current repository code is recorded in [LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md](LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md).

Key findings:
- Django 6.1.3 `SET_NULL` is a Collector-scheduled SQL UPDATE before parent deletion, within the Collector's same-alias atomic transaction; it is not the native database `ON DELETE SET NULL` path.
- Collector obtains related rows via `_base_manager` and its lazy SET_NULL branch calls `QuerySet.update()`. A blanket update guard on that base manager would break deletion; use a guarded default manager and an explicitly Collector-compatible unfiltered base manager, then verify exact behavior with tests.
- PostgreSQL trigger should be row-level `BEFORE UPDATE ON` (all updates), allowing only live `store_id` / `actor_id` non-NULL→NULL and rejecting all other changes.
- Current `FreshMarket/settings.py` defaults missing `DB_USER` to `postgres`; production must use an explicit least-privilege runtime login and fail closed.
- Production role/grant/isolation facts remain unknown. `StoreLifecycleEvent` and lifecycle fields are not implemented; StoreAdmin still uses default deletion, and checkout does not yet lock Stores first.

Documentation-only. No code, tests, migrations, SQL, Django commands, database connections, catalog inspection, workflow dispatch or runtime validation. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**.


## LOG-915 — Store lifecycle implementation slice (2026-12-13)

- Implementation branch: cloud/log-915-store-lifecycle-implementation.
- Adds Store.lifecycle_status (ACTIVE/SUSPENDED/RETIRED) while preserving is_active as admin approval.
- Adds StoreLifecycleEvent with Store/actor SET_NULL links, historical identity snapshots, append-only ORM guards, and PostgreSQL BEFORE UPDATE protection.
- Adds supported lifecycle transition service; RETIRED reactivation requires both lifecycle-management and exceptional-reactivation permissions plus a reason.
- Adds Store-first Checkout locking, deterministic ascending-PK order, and vendor_order_write_revision row-version bump.
- Adds all-or-nothing StoreAdmin single/bulk physical deletion guard for any VendorOrder history.
- Public Store discovery and cart validation require ACTIVE.
- Adds PostgreSQL runtime-role grant template; it is not applied to any database. Production DB_USER must be explicit and cannot be postgres when DEBUG=0.
- Adds a dedicated PostgreSQL CI workflow for lifecycle/trigger/retention/race tests plus existing Store and Orders regressions.
- Scope is limited to this approved implementation slice. Production deployment, live role provisioning, external VendorOrder writers and full Order/VendorOrder/Store lock graph remain gated.
- Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside approved slices.


## LOG-916 — Post-LOG-915 Order / VendorOrder / Store lock-graph source audit (2026-12-13)

Read-only source review on main `b3bbf9a73cf67423351bffa275512c19b65513f8` examined Checkout, payment/cancellation, VendorOrder status, fulfillment authorization, Store readiness/return/handover, lifecycle transitions and StoreAdmin deletion.

- No new Order/VendorOrder/Store deadlock is established by the inspected source. Checkout locks Store rows in ascending PK order, then creates new Order/VendorOrder rows. Existing order-first services lock existing Order → VendorOrder → Store rows. Checkout does not request the existing Order/VendorOrder rows held by those services, so the apparent prefix inversion does not form a closed cycle in the reviewed pair.
- Store deletion and Checkout serialize on Store. If Checkout commits first, deletion observes VendorOrder history and rejects the whole deletion; if deletion wins with no VendorOrder, Checkout fails closed when it cannot lock the Store.
- This is bounded source reasoning only. Full repository-wide VendorOrder writer inventory, external/raw-SQL writers, deployed isolation behavior, and post-LOG-915 runtime wait-graph qualification remain open. The earlier Store/User review candidate is not declared runtime-closed by this audit.
- No code, SQL, migration, Django command, database connection, test or workflow was changed or executed. Do not dispatch CI without exact-scope owner approval under AGENTS.md / LOG-857.
- Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices.

Full evidence and lock-prefix inventory: [LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md](LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md).


## LOG-917 — LOG-915 workflow policy reconciliation (2026-12-13)

- Found that the LOG-915 PostgreSQL workflow had `push`, `pull_request`, and `workflow_dispatch` triggers, contrary to the binding manual-only policy in `AGENTS.md` / LOG-857.
- Historical run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) succeeded on `6105e7590b9cdb974afafad48d4d52e6f119bdd7`, with event `pull_request`. Its selected jobs covered Django checks, migration drift, disposable PostgreSQL migrations and grant-template validation, `stores.tests_lifecycle`, and `stores.tests orders.tests`.
- `StoreOrderDeleteRaceTests.test_order_writer_serializes_before_delete_history_check` uses the Store lock helper and a VendorOrder insert; it is not the real Checkout view. `test_repeatable_read_stale_delete_fails_closed_after_store_row_version_bump` verifies the stale-snapshot `40001` path. Do not overstate this as a real Checkout-vs-StoreAdmin wait-graph proof or production qualification.
- The correction removes automatic triggers and retains `workflow_dispatch` only. No rerun or new test was dispatched; the historical run remains evidence for its exact commit and scope.
- Full record: [LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md](LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md). Physical Design Freeze NO; Global Implementation Authorization NO-GO outside approved slices.


## LOG-918 — Real Checkout / Store deletion / Order-first service concurrency proposal (2026-12-13)

- Prepared a bounded proposal for four two-connection PostgreSQL cases: real Checkout versus StoreAdmin deletion in both lock-acquisition orders; real Checkout versus the real Order-first fulfillment authorization service in both orders.
- Exact proposed test labels: `orders.tests.CheckoutStoreLockGraphConcurrencyTests` and the two directly related existing `StoreOrderDeleteRaceTests` method labels (six cases total).
- Every case must assert distinct backend PIDs and prove the expected one-way Store-row wait through `pg_blocking_pids`, while recording isolation, wait events, SQLSTATE and final invariants. A deadlock is not the expected result.
- Real-path cases target READ COMMITTED, the default in the disposable PostgreSQL workflow. The existing REPEATABLE READ stale-delete test remains a helper-level regression only; this proposal does not claim real-path REPEATABLE READ or production qualification.
- Test implementation and the dedicated manual-only workflow are not created. No test, Django command, SQL, database connection, migration or workflow was executed/dispatched. Any eventual run requires separate explicit approval for the exact scope under `AGENTS.md` / LOG-857.
- Full proposal: [LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md](LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md). Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside approved slices.


## LOG-918 — Implementation merged; runtime evidence pending (2026-12-13)

- PR [#61](https://github.com/reza-7367/LOGISTICS/pull/61) merged as `99f56d23152a82189f56d431551e2521f3ceb5c7`.
- Four focused real-path concurrency tests now exist in `orders.tests.CheckoutStoreLockGraphConcurrencyTests`; the real paths are Checkout, StoreAdmin.delete_model/delete_stores, and `authorize_vendor_order_fulfillment`.
- Dedicated `.github/workflows/log-918-checkout-store-lock-graph.yml` is `workflow_dispatch` only and accepts only `log-918-four-real-path-races`; its command is limited to the four new cases plus two existing StoreOrderDeleteRaceTests regression cases.
- The workflow enforces disposable PostgreSQL 18/PostGIS, distinct backend PIDs, READ COMMITTED assertions, exact `pg_blocking_pids` blocker observations, final invariants, structured records, complete test log and SHA-256 manifest.
- No test, Django command, migration, SQL, database connection or workflow dispatch has been executed. This is implementation, not runtime qualification.
- Separate owner approval is required before dispatching the exact six-label workflow. Real-path isolation scope is READ COMMITTED only; helper-level REPEATABLE READ coverage remains separate. The full Admin HTTP confirmation flow and production settings/roles remain unqualified.
- Details: [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md). Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved slices.


## LOG-918 — First runtime attempt failed; correction pending

- The single approved run [49099715834](https://github.com/reza-7367/LOGISTICS/actions/runs/49099715834) completed on disposable PostgreSQL 18.6/PostGIS. Setup and migrations passed; two existing Store lifecycle regression cases passed; all four new LOG-918 real-path cases failed before their expected lock-acquisition events.
- All four race records are INCONCLUSIVE and contain no backend PID, isolation, blocker, wait-event or final-invariant evidence. PostgreSQL logged SQLSTATE 40001 on a Store SELECT FOR UPDATE. Do not interpret this as a proven deadlock or successful lock wait.
- Static diagnosis: the concurrency test class inherited TestCase through CheckoutDeliveryBase, despite using independent worker connections. Corrective PR [#62](https://github.com/reza-7367/LOGISTICS/pull/62) was merged as `a40ab3887293ff06aa5e6adc0061dc2d5b3791c9`; it switches the class to TransactionTestCase, creates committed fixtures and improves worker-error diagnostics. No tests were run for the correction.
- The first-run approval is consumed. A new exact-scope owner approval is required before another dispatch.
- Evidence: [LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md](LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md).


### LOG-918 — run 49125694733
- The second approved run passed both Store/Admin real-path races with observed expected blockers, distinct backend PIDs and READ COMMITTED isolation; both existing lifecycle regression tests also passed.
- Both Order-first authorization cases errored before exercising locks because make_order() was no longer inherited after the switch to TransactionTestCase. These two interleavings remain unqualified.
- PR https://github.com/reza-7367/LOGISTICS/pull/63 restored the helper locally and merged as 92ae5641a22556d688f0033ba326fba44fe6fd1f. Static review only; no tests were run for this correction. New explicit owner approval is required before another workflow dispatch.


### LOG-918 runtime qualification completed — run 49127283282
- The owner-approved third run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282) passed all six allowlisted tests on main commit `531f60a6975c94f998af719732231470085db459` using disposable PostgreSQL 18.6/PostGIS.
- All four real-path interleavings passed with distinct PIDs, READ COMMITTED isolation and the exact expected blocker observed through `pg_blocking_pids()`. No deadlock occurred. Both existing Store lifecycle regressions also passed; the REPEATABLE READ test remains helper-level.
- This completes the bounded LOG-918 runtime qualification. It does not qualify real-path REPEATABLE READ, the full Admin HTTP confirmation UI, production roles/configuration or the exhaustive global lock graph. No architecture decision or global implementation authorization changes.
- Artifact ID `16681910768`; SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`. See `LOG-918_IMPLEMENTATION_STATUS.md` for the detailed case outcomes.


## LOG-921 — second runtime attempt (run 49233228242)

The second owner-run workflow [49233228242](https://github.com/reza-7367/LOGISTICS/actions/runs/49233228242) ran on main commit 2e3f406232684f5965cd89a1e18424a4e833ea95. Source-manifest validation, environment setup, PostGIS, migrations and artifact upload passed. The real race test passed and PostgreSQL again proved a two-process deadlock (SQLSTATE 40P01; PID 146 ownership transfer, PID 145 UserAdmin Collector). The transfer-first negative control failed at line 559, leaving one of two evidence records and a failed validator. Artifact ID 16726003608; SHA-256 b21c9b2693495410c32afd121f6f2c9669b130b1ed88aaefa985645103ebf047.

PR [#69](https://github.com/reza-7367/LOGISTICS/pull/69) merged as 6a91ac7aa7ba331fb7e7d2744f94cfda2960a7a6. It fixes the contradictory assertion for the deliberately removed target membership and uses concrete-model identity labels; it is a test-only correction and has not yet been runtime-validated. C4/S.3 remains proven for the observed schedule; the complete negative-control/evidence workflow remains open. A new exact-scope owner approval is required before another manual dispatch. No production remediation or global authorization follows from this evidence.


## LOG-922 — Logistics-first scope decision (2026-12-14)

The owner approved a Logistics-first project focus. LOGISTICS is to prioritize the logistics domain's end-to-end order-to-delivery behavior. Accounts and Stores remain existing integration contracts; only read-only review and minimum bounded integration work are allowed when needed to satisfy a Logistics acceptance criterion. Structural redesign or general remediation of Accounts/Stores user lifecycle, store ownership transfer, user deletion, and their internal concurrency behavior is deferred to future PinMarket work.

LOG-921 C4/S.3 remains a proven deadlock for its exact controlled UserAdmin-delete/ownership-transfer schedule, but remediation is deferred and is not part of the current Logistics delivery plan unless a concrete direct Logistics blocker is reproduced. Logistics-owned lock/concurrency correctness and cross-domain effects on Logistics remain in scope.

Next execution priorities: (1) canonical end-to-end order-to-delivery acceptance flow; (2) Recovery and Logistics-owned concurrency; (3) Pickup/Custody lineage; (4) DeliveryProof/recipient confirmation; (5) Geo/GPS/tracking; (6) returns and operational exceptions; (7) staging/deployment/pilot qualification. Existing authorization gates remain unchanged: no tests, SQL, Django commands, workflow dispatches or production/deployment operations without separate exact-scope approval.


## LOG-939 — PO-1 decision status (2026-12-19)

**PO-1: RESOLVED / OWNER-APPROVED (policy only).** Mission Planning admission requires the explicit positive Store eligibility result from the Store-owned typed contract, independently of LOG-929 readiness; both predicates must be positive. Ordinary non-positive results are non-audited conflicts. Source unavailable/unclassified errors roll back the outer transaction with no audit and map to 503. No Store internals are read or combined by Logistics.

This closes the admission-policy and evidence-location decisions. The exact Store source contract remains an external integration prerequisite. LOG-941-D1 stores the positive observation once on `MissionPlanningRecord` (not in Shipment Evidence) while preserving D-8. No Stores change, WP-C/WP-D implementation, test, CI, or global authorization is implied. See [LOG-939](LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md).


## PO-2 — VendorOrder operational-state admission policy (owner-approved, 2026-12-19)

**PO-2 is RESOLVED / OWNER-APPROVED as a Logistics policy only.** Mission Planning accepts only `processing`, and only when the consumed Orders contract guarantees that it means the Store has accepted the order and preparation has begun, before dispatch. `pending`, `shipped`, `completed`, `cancelled`, and ordinary unknown/missing/invalid/non-positive results are non-audited admission conflicts (409).

The state name alone is not sufficient. If the Orders contract cannot guarantee the required semantics, Logistics must fail closed; it must not infer acceptance from timestamps, labels, or Orders internals. The required typed VendorOrder operational-state source must be read-only, non-locking, same-connection/same-isolation and satisfy AR-2. The existing locking fulfillment authorization port is not a substitute and must not be called after phase B locks.

Source unavailable or unclassified errors abort the complete WP-D outer transaction, write no audit, and map to 503. This is a point-in-time observation; Pickup/Handover controls remain independent. No Orders work or implementation authorization is implied.

Authoritative policy: [LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md](LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md). PO-2 policy is closed; the exact Orders-owned source contract and non-locking port remain external integration prerequisites.
