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

AD-1, AD-2a, AD-2b, AD-3, PO-4 and PO-6 are decided and removed from the open-decision list. **Still open:** G-06 mechanism qualification, Migration 0016 SQL/catalog qualification, unique-race/constraint-diagnostic qualification, gates T-01..T-14. No Stores/Orders/Accounts work is defined.

**Documentation only; no implementation authorization.** Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; implementation progress **40%**. No code, model, migration, SQL, setting, test, Django command, CI or workflow ran. `LOGISTICS_ARCHITECTURE.md` unchanged.

---

## LOG-938 — WP-C / WP-D design completion (2026-12-17)

Base: `main` @ `5f71930b04ebfe5956c6013b39c13675130789a8`. Canonical document: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md`.
Consolidates WP-C persistence design, WP-D execution design, C1 refactoring plan, rollback/failure matrix, G-02..G-09 triage and a designed (not run) qualification plan T-01..T-14. WP-C and WP-D Physical Design Freeze remain NOT READY; remaining open items (Logistics scope only): PO-1/PO-2 (Logistics admission policy over consumed Store/VendorOrder facts), PO-4, PO-6, AD-1 (unique-race/atomicity boundary), AD-2 (G-09 residual ordering), AD-3 (legacy helper lock order), and G-06 mechanism qualification. Other domains are consumption contracts only; no work in them is planned here. **R1 (LOG-938-R1):** unique-race handling corrected to whole-outer-transaction rollback; G-09 reconciled to LOG-931 §6.3 (shipment-major); PO-5 withdrawn.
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

**Roadmap effect:** owner-approved WP-C/WP-D transaction/savepoint architecture reconciliation; implementation remains separately gated. Before Physical Design Freeze, retain the LOG-934 qualification gates: exact WP-D call graph and outermost transaction proof, READ COMMITTED setup/fail-closed behavior, A0-U/A0-M/B lock acquisition, nested Mission helper compatibility, migration 0016 FK/unique-index DDL and commit waits, idempotency-race savepoint, and rollback/commit-failure semantics. Do not start WP-C implementation or WP-D runtime tests from this entry; separate authorization remains required.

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

## LOG-929 WP-B — Read Port contract: architecture decisions recorded (2026-12-15)

Canonical record: LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md §14.4–§14.5.

**Approved decisions (architecture review):** U-1 `AUTHORIZATION_NOT_ACTIVE` preserved (Orders owns the Authorization lifecycle; Stores only inspects its active state). U-2 `READY` means only that the latest committed Stores readiness assertion is READY and the Authorization is active; it does not imply Store active status, payment completion, current VendorOrder validity or courier responsibility, and Pickup/Handover stays an independent final gate. U-3 no per-request revision-gap detection; the unique (authorization, revision) constraint plus latest-revision lookup suffice, and sequential revision generation is application behaviour, not a database-enforced guarantee. U-4 maximum batch 100. U-5 module `stores/readiness_read_port.py`. U-6 `recorded_at` kept as audit/evidence metadata. U-7 scalar references must be canonical positive decimal strings, otherwise rejected. U-9 read-only, non-locking, no own transaction or savepoint, no outer transaction required. **Clarifications:** `NOT_RECORDED` has `revision=None`, `recorded_at=None` and `store_ref` only after identity validation; `ReadinessSourceUnavailable` is an infrastructure failure and is never converted to `NOT_READY`. **Open:** U-8 isolation-level decision (no stronger consistency is claimed than the implementation or database guarantees). **Deferred requirement (WP-D):** before Mission creation, Store active status (Stores) and current VendorOrder operational status (Orders) must each be validated independently through their owning domains; the Read Port's READY is not widened to cover them. Implementation status: **nothing is implemented**; no code, migration, SQL, test, CI, workflow or deployment was run. WP-C, WP-D, WP-E, O-09 and O-12 are not started; `LOGISTICS_ARCHITECTURE.md` is unchanged. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

**Next gate:** separate authorization for any implementation or later package (WP-C, WP-D, WP-E); U-8 stays open.

---

## LOG-929 WP-B — Stores readiness Read Port contract design (2026-12-15)

**Historical status note (reconciled 2026-12-15):** the entry below is the initial proposal. Its wording that the contract, U-1..U-9 or the open questions await architecture review is historical; the section above (and §14.4 of the design) is the current authority.

Base: `main` at 63ea99c2e9fd063b2b21954026dadd4a1db64ad1 (merge of PR #77). Canonical design: LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md.

Documentation-only contract **proposal** for the Stores-owned readiness Read Port (LOG-928 decisions O-01 and O-05), awaiting architecture review; **not implemented**. Proposed shape: a read-only, non-locking, batch-capable (bounded) function keyed by the stable authorization UUID; the caller also passes its Shipment's expected VendorOrder, Store and generation so exact-generation validation is a Stores-side check; frozen typed results returned in input order with outcomes READY, NOT_READY, NOT_RECORDED, UNKNOWN_AUTHORIZATION, IDENTITY_MISMATCH and AUTHORIZATION_NOT_ACTIVE; latest revision wins (a later NOT_READY supersedes an earlier READY); three fail-closed exception classes (invalid input, inconsistent Stores data, unavailable source), and only READY admits. The port takes no row locks, writes nothing, opens no transaction or savepoint and needs no surrounding transaction, so by source inference it adds no lock-graph edge and is safe after the Shipment locks; any locking variant is forbidden without a new lock-graph review. The result is a point-in-time input, not a guarantee against later change. Source findings: `StoreOrderReadiness` is append-only with a unique (authorization, revision) constraint and a latest-revision index; the writer serializes revisions under the authorization lock; the handover path already defines latest-is-authoritative; Logistics has no readiness consumer today. Nine open questions (U-1..U-9) are listed for the architect. No Python, model, migration, SQL, Django command, test, CI or workflow was changed or run; WP-C, WP-D and WP-E are not started; O-09 and O-12 are not designed here; `LOGISTICS_ARCHITECTURE.md` is unchanged. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

**Next gate:** architecture review of the contract and answers to U-1..U-9; WP-C, WP-D and WP-E each still need separate authorization.

---

## LOG-928 WP-A — Decisions recorded for Mission creation entry point (2026-12-15)

Canonical record: LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md §8.4.

**DECIDED:** O-01 Stores-owned Read Port for readiness (Logistics does not own readiness data); O-03 lock the Operations Membership (A0-M) with A0-U and re-check authority inside the transaction; O-05 stable authorization UUID as identity reference; O-07 unknown request fields rejected; O-11 Candidate Listing protected by `DISPATCH_MANAGE`. **DECIDED — design remaining:** O-02 independent append-only Planning Record (actor, Store, per-Shipment readiness evidence; schema/migration in WP-C); O-04 default 20 Shipments per Mission enforced in the service layer, configurable and documented (WP-D); O-06 errors 400/409/503 with stable codes (catalog in WP-E); O-08 target actor-scoped idempotency, current global key unchanged until a compatibility/migration review (WP-C/D); O-10 ambiguous data rejected and recorded for operational review with no auto-correction (recording mechanism in WP-C). **DEFERRED:** O-09 operator Mission cancellation, a separate capability, not authorized. **REQUIREMENT RECORDED — design pending:** O-12 current Stores readiness must also be checked before Offer issuance; this needs its own package (Stores contract, lock order, provider interplay) and will change `issue_mission_offer`, an exception to the earlier "Offer path unchanged" constraint.

Effects: the LOG-846 crosswalk row for `MISSION_PLAN_CREATE` becomes `A0-U → A0-M → B → C1` and `LOGISTICS_ARCHITECTURE.md` remains unchanged until the WP-D design stage, where the effect of the lock-order change must be reviewed and reconciled; no earlier approved decision is otherwise reversed. Sequence: WP-A (this record) → WP-B Read Port contract → WP-C Planning Record and migration → WP-D orchestration service, lock order and focused tests → WP-E API, Candidate Listing and focused tests; each needs its own review and authorization. Nothing is implemented; no code, migration, SQL, test, CI, workflow or production action was performed. This supersedes the earlier "no decision approved" wording of the first LOG-928 entry. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

---

## LOG-928 — Mission orchestration and operational entry-point design (2026-12-15)

**Historical status note (reconciled 2026-12-15, WP-A):** this is the initial design-stage entry. Wording below that treats the proposals or the O-01..O-12 questions as awaiting architect approval is historical; the LOG-928 WP-A section above (and §8.4 of the design) is the current authority. WP-A was documentation only; nothing is implemented.

**Baseline:** main HEAD 6e06576bb9e7d85adbc79f9153896b9284ecf52b. Canonical design: LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md.

Design-only proposal for the operator-triggered V1 Mission creation entry point (P0 items 1 and 3 of LOG-926), built on the existing `create_mission_with_manifest`, Offer/Acceptance and Outbox/Inbox/consumer paths. Source findings: Mission creation has no production caller or route; the service enforces neither a single Store nor Stores readiness (a Shipment alone is not readiness); its Shipment lock query is unordered; `Mission` has no actor attribution; an Outbox one-shot command exists (scheduling external); Pickup already reads Stores handover evidence directly. Proposals P-01..P-09 (single-Store, Stores-READY-gated, first-leg-only, operator HTTP action, non-locking Inbox/readiness reads after the ascending-PK Shipment lock, no eligibility call, no Outbox/worker coupling) and open questions O-01..O-12 await architect approval; nothing is implemented, no code, schema, migration, SQL, test, CI or workflow was run, and the Eligibility provider remains fail-closed. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

**Next gate (historical; superseded by WP-A):** architect decisions on the §8 questions, then bounded WP-B..WP-E (§7 of the design) each with its own approval — the decisions have since been recorded; WP-B..WP-E still each need separate authorization. This overlay refines, and does not supersede, the LOG-926 P0 sequence.

---

## LOG-926 — Repository-wide Logistics status and next execution sequence (2026-12-15)

**Baseline:** main HEAD 61f0507f4504a7e62f4fc749844b6ddac0be17a6. Canonical report: LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md.

**Current stage:** Logistics core implemented; end-to-end operational vertical slice incomplete; physical-design and production gates open. The implemented core includes Orders fulfillment integration, Shipment resolution, Mission/Manifest, Eligibility validation, Offer/Assignment, Pickup/Custody, Courier handoff, bounded closure/recovery and Operations membership. This is not a full customer order-to-delivery acceptance.

**P0 order:** (1) map the existing orchestration callers and decide the minimal activation model; (2) establish/configure an authoritative fail-closed Courier eligibility source; (3) define the secure caller/API surface for existing service paths; (4) resolve the Identity/OTP, delegate fallback, Notification, Custody-proof-time and Orders acknowledgement prerequisites in LOG-925; (5) only after those prerequisites and a separately reviewed design, implement exact-Shipment/generation DeliveryProof and the Orders completion guard; (6) prove one complete vertical slice.

**P1 after the primary slice:** returns/return Custody and failure/exception handling; Logistics-owned quote migration; Facility/FacilityHold; Courier Finance earning/ledger/withdrawal requests. Automated payout remains DISABLED/DEFERRED. GPS/live tracking, road ETA and Store-nominated Courier remain feature-gated. Support remains deferred.

**Boundaries:** no broad Accounts/Stores/Orders/Geo redesign. Do not reopen PS-01. No tests or CI were run for this audit. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices; production/pilot not verified.


**Historical-section rule:** entries below this LOG-926 overlay preserve the status and next action recorded at their original dates. Their historical "next" instructions are not the current queue unless restated in this latest LOG-926 section.


---

## LOG-925 — DeliveryProof source/authority preflight (completed; supporting audit, 2026-12-15)

**Disposition:** current source preflight complete; DeliveryProof implementation remains blocked. Orders has immutable checkout-time recipient/contact/destination facts in its generation-scoped fulfillment snapshot; Logistics preserves the snapshot and has initial Custody plus bilateral transfer lineage. The repository has no verified-phone/OTP source, DelegateGrant implementation, shared Notification service/provider, DeliveryProof or Orders completion acknowledgement/guard. The current Custody-holder rule exists inside handoff lineage and must be reused safely at proof time.

**Next gate:** resolve P0 owner/source dependencies in `LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md` before any separately scoped DeliveryProof design or implementation package; LOG-926 is the repository-wide Logistics status audit. Do not invent a local OTP/SMS sender, delegate authority or proof bypass. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside approved narrow slices. No code/tests/CI/DB/provider operations were performed.

---

## LOG-924 — End-to-End Logistics Acceptance Map (2026-12-15)

**Deliverable:** `LOG-924_END_TO_END_LOGISTICS_ACCEPTANCE_MAP.md`. This is a documentation-only decomposition of LOG-923 source findings into a single-VendorOrder-generation / single-Shipment acceptance contract. It defines stage ownership, evidence requirements, invariants, negative/recovery cases, caller/provider prerequisites and gates; it does not claim that the current implementation passes them.

**Current core gap:** final recipient-bound DeliveryProof and the Orders `shipped → completed` proof guard remain absent from the LOG-923 audited source. Custody proves Courier possession, not customer receipt. Parent Order completion must wait for all required child VendorOrders/Shipments.

**Historical next sequence at the time of LOG-924 (superseded):** LOG-925 source/authority preflight was completed and recorded. The proposed LOG-926 DeliveryProof design was superseded by the broader repository-wide LOG-926 audit. Any future DeliveryProof design remains a separate task and must first resolve the P0 source/authority dependencies; implementation and qualification require their own exact-scope approvals.

**Boundaries:** this map is a working acceptance contract, not a new owner policy or implementation authorization. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside approved narrow slices. No tests, Django commands, SQL, database connections, migrations, Actions dispatches, production or deployment operations were performed.

---

## LOG-923 — End-to-End Logistics Flow Audit (2026-12-14)

**Baseline:** `main` at `323dfa7ce88df1924060820095ad8ef01cb3b815`. This is a read-only source audit; no tests, Django commands, SQL, database connections, migrations, Actions dispatches or application changes were performed.

**Finding:** the repository contains a meaningful Logistics service/model core (Orders authorization → Shipment → Mission/Manifest → Offer/Assignment → Pickup/Custody and Courier-to-Courier Custody handoff). It does not yet demonstrate a complete customer order-to-delivery journey. In particular, a Logistics-owned final DeliveryProof model/service/API and a matching Orders `shipped → completed` proof guard were not found in the reviewed source. The canonical Cloud handoff already records that the completion guard is missing.

**Source-derived stage map:**
- Orders authorization and Outbox/Inbox integration: source ports, durable event records, synchronous consumer and dispatch adapter exist. Automatic Publisher/worker/scheduler activation is not established by this source audit.
- Shipment: immutable, generation-scoped, idempotent resolver exists and consumes the exact Orders-owned authorization snapshot.
- Mission/Manifest: idempotent Mission creation and sealed manifest persistence exist.
- Eligibility / Offer / Assignment: fail-closed eligibility snapshot validation and offer/acceptance services exist. The HTTP dispatch view expects `LOGISTICS_COURIER_ELIGIBILITY_PROVIDER`; no such setting was found in tracked `FreshMarket/settings.py`, so the default path is unavailable until an authoritative provider is configured.
- Pickup/Custody: Courier arrival, matching Store handover, Courier receipt and Shipment Custody services/models exist. Custody is separate from Assignment.
- Courier-to-Courier handoff and bounded Orders-revocation recovery: service/model paths exist; broader exception recovery is not thereby complete.
- Final DeliveryProof/recipient challenge: no corresponding Logistics package/model/service/route was found. Orders allows `shipped → completed`; the reviewed `VendorOrder.change_status()` enforces Logistics Custody for `shipped`, but no final DeliveryProof check for `completed` was found.
- Tracking/GPS: no Logistics tracking package or Courier location ingestion model was found. `geo.routing` provides a straight-line reference provider with no duration/ETA, not live GPS or road routing.
- Returns: Stores-side receipt/inspection evidence exists; a complete Logistics return-transport/Custody lifecycle was not found.
- Pricing: current Checkout view still imports `stores.delivery.compute_delivery`, while the accepted integration boundary assigns delivery quote calculation to Logistics. This is a migration gap to address in a separately scoped Logistics pricing slice.

**HTTP surface:** `FreshMarket/urls.py` mounts Logistics at `/logistics/`; `logistics/urls.py` currently exposes only offer listing/creation and offer acceptance. Shipment resolution, Mission creation, Pickup/Custody, handoff and recovery are service-layer paths without routes in this URL module. Do not equate service presence with an operational user journey.

**Recommended next bounded work:** produce the canonical acceptance map and a traceable acceptance matrix for one Shipment from Orders authorization through final recipient proof, including actors, state dimensions, service entry points, domain owners, idempotency/replay, failure/UNKNOWN handling and evidence. Then prepare a separately reviewed DeliveryProof/Orders completion-guard design against the already approved recipient policy and source-owner gates. Do not begin code, tests or runtime work until the exact slice and required approvals are established.

**Gates unchanged:** Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside separately approved narrow slices. CI remains manual-only and every run requires exact-scope owner approval.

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

**LATEST LOG-920 POST-MERGE CHECKPOINT — 2026-12-13:** PR [#65](https://github.com/reza-7367/LOGISTICS/pull/65) is merged on `main` at `82529f037617fe2fc9844449b60ef0e540e34272`. The focused two-direction real-path race tests are now in `stores/tests_log920.py`; the manual-only workflow is [.github/workflows/log-920-membership-admin-lock-graph.yml](.github/workflows/log-920-membership-admin-lock-graph.yml), exact input `log-920-two-real-membership-admin-races`. The two tests invoke real `add_store_member()` and registered `StoreAdmin.delete_model()` callbacks, use independent PostgreSQL transactions and assert exact blocker PIDs, SQL targets, READ COMMITTED and final invariants. The workflow provisions disposable PostgreSQL 18/PostGIS and validates two structured records. **Implementation is merged; no tests, Django commands, SQL, DB connections or workflow dispatches have been run.** C3 runtime qualification remains OPEN until the exact workflow is separately approved and passes. Physical Design Freeze NO; Global Implementation Authorization NO-GO. Details: [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md).

**LATEST LOG-920 IMPLEMENTATION CHECKPOINT — 2026-12-13:** The owner approved implementation of the two C3/S.2 post-remediation real-path tests and a focused manual-only workflow. On baseline `b336b8b15d62f6f2f97bbaeaaa00cd470710bbcc`, branch `cloud/log-920-c3-membership-admin-races` now contains `stores/tests_log920.py` with two independent-connection schedules: (A) StoreAdmin deletion obtains Store first, then real `add_store_member()` waits; (B) membership service obtains Store first, then real StoreAdmin deletion waits. Both invoke the registered Admin `delete_model()` callback and actual service; a third transaction holds the OWNER membership row as a scheduling barrier, and the tests observe actual app blocker PIDs/SQL targets via `pg_blocking_pids()` and `pg_stat_activity`. Dedicated `.github/workflows/log-920-membership-admin-lock-graph.yml` accepts only `log-920-two-real-membership-admin-races`, runs on disposable PostgreSQL 18/PostGIS and validates two structured records. **Implementation only; no tests, Django commands, SQL, DB connections or workflow dispatch were run.** C3 runtime qualification remains OPEN until a separately approved manual run passes. Physical Design Freeze NO; Global Implementation Authorization NO-GO. Details: [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md).

**LATEST LOG-920 C3/S.2 CHECKPOINT — 2026-12-13:** Read-only audit on main `89aaff22cf630fd87c8a71be438c4f2c6c77efd7` confirms the Store-first deletion remedy is already implemented in LOG-915: single and bulk StoreAdmin deletion call `delete_stores()`; it locks all selected Stores in ascending PK order before the VendorOrder-history guard and Collector. `add_store_member()` uses the same Store-first `FOR UPDATE` prefix before OWNER membership. However, the existing LOG-915 lifecycle run only exercised helper-level order-writer/delete races, while LOG-918 exercised Checkout/delete; neither is a post-fix real membership-service/Admin-delete wait-graph qualification. C3 is therefore SOURCE-ALIGNED / IMPLEMENTED, with its exact post-fix membership pair still runtime-unqualified. No tests, Django commands, SQL, DB connections or workflows were run. Next bounded gate: prepare two focused real-path membership/Admin schedules (both lock winners), then obtain separate explicit approval for code/tests and the exact manual-only disposable-PostgreSQL run. Details: [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md). C4/S.3 deferred; O1/global writer inventory open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.

**LATEST LOG-918 RUNTIME CONFIRMATION — 2026-12-13:** A second exact-scope run, [49137105791](https://github.com/reza-7367/LOGISTICS/actions/runs/49137105791), passed all six allowlisted tests on `main` commit `dbb401d14c89117346c5121128a0546fd059b910` using disposable PostgreSQL 18/PostGIS. All four structured real-path records were PASS: distinct backend PIDs, READ COMMITTED, exact expected blocker observed via `pg_blocking_pids()`, Lock/transactionid wait, and final invariants; no 40P01. This independently reconfirms LOG-918's bounded four real-path interleavings. Artifact 16686216111 (ZIP SHA-256 `e7b3d1e23cf0cbc576a3029270620a1a194b0617598693ac8bde7e96f476c3fe`). Real-path REPEATABLE READ, full Admin HTTP UI, production configuration/roles and global lock graph remain out of scope. See [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md).

**LATEST LOG-919 CHECKPOINT — 2026-12-13:** LOG-918 is now CLOSED for its exact four real-path READ COMMITTED Checkout interleavings and two named lifecycle regressions. Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282), tested commit `531f60a6975c94f998af719732231470085db459`, passed all six tests; all four structured race records passed with distinct backend PIDs, expected `pg_blocking_pids()` blockers and final invariants. Two Checkout/StoreAdmin deletion races and two Checkout/fulfillment-authorization races showed expected one-way serialization; no deadlock occurred in these four tested cases. This does not qualify real-path REPEATABLE READ, full Admin HTTP confirmation UI, production or the global lock graph. LOG-919 reconciles prior exact-scope proofs: Checkout/Review (LOG-889/896), Checkout/add/reactivate membership (LOG-897), and real StoreAdmin Collector/add_store_member (C3/S.2, LOG-901 Run #5) each have a separate controlled PostgreSQL `40P01` deadlock proof. Return Inspection/receipt remains one-way serialization for its tested pair (LOG-898/899); LOG-916's Order/VendorOrder source finding remains bounded. C3/S.2 now requires remediation design; C4/S.3 remains deferred; O1/global writer inventory remains open. No tests or workflows were run for LOG-919. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-919](LOG-919_POST_LOG918_LOCK_GRAPH_EVIDENCE_RECONCILIATION.md).

**LATEST LOG-918 CHECKPOINT — 2026-12-13:** A focused manual-only PostgreSQL proposal is prepared for four real-path serialization cases: real Checkout vs StoreAdmin deletion in both lock orders, and real Checkout vs the existing Order-first fulfillment authorization service in both lock orders. Exact proposed labels are `orders.tests.CheckoutStoreLockGraphConcurrencyTests` plus the two directly related `StoreOrderDeleteRaceTests` regression labels (six cases total). The tests must prove the intended blocker with `pg_blocking_pids`, distinct backend PIDs, transaction isolation and final invariants. READ COMMITTED is the only proposed real-path qualification; existing REPEATABLE READ coverage remains helper-level only. Test code and dedicated manual-only workflow are not implemented; no tests/workflows were run or dispatched. Explicit approval for the exact run is still required under `AGENTS.md` / LOG-857. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md`.

**PREVIOUS LOG-917 CHECKPOINT — 2026-12-13:** Policy reconciliation found that `.github/workflows/log-915-store-lifecycle-postgres-tests.yml` had automatic `push` and `pull_request` triggers, contrary to `AGENTS.md` / LOG-857 manual-only CI policy. Historical run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) succeeded on commit `6105e7590b9cdb974afafad48d4d52e6f119bdd7` but was triggered by `pull_request`. Its exact scope included Django checks, migration drift, disposable PostgreSQL migrations/runtime-role grant-template validation, `stores.tests_lifecycle`, and `stores.tests orders.tests`. The lifecycle suite's Store/delete race tests qualify the helper-level writer/delete interleaving and stale `REPEATABLE READ` row-version failure, not an end-to-end real Checkout wait graph or production configuration. This PR removes automatic triggers and retains only `workflow_dispatch`; no workflow was dispatched or rerun. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md`.

**PREVIOUS LOG-916 CHECKPOINT — 2026-12-13:** Read-only source audit on post-LOG-915 main `b3bbf9a73cf67423351bffa275512c19b65513f8` reviewed Checkout, payment/cancellation, VendorOrder status, fulfillment authorization, Store readiness/receipt/handover, lifecycle transition and StoreAdmin deletion paths. No new Order/VendorOrder/Store deadlock is proven by source: Checkout locks Store(s) then creates new Order/VendorOrder rows, while inspected order-first services lock existing Order→VendorOrder→Store rows; the apparent order inversion lacks a shared existing Order/VendorOrder edge. Store deletion and Checkout serialize on Store and the deletion guard rejects Stores with any VendorOrder. This is bounded source reasoning, not a runtime wait-graph proof or exhaustive writer inventory. Post-merge Checkout/delete and Store/User runtime qualification remains open; no tests/workflows were run. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md`.

**HISTORICAL LOG-914 BASELINE — superseded by LOG-915 and LOG-916:** Static qualification against pinned Django 6.1.3 confirms `on_delete=SET_NULL` schedules a Collector SQL UPDATE before parent deletion, inside the Collector's same-alias atomic transaction; Collector obtains related rows through the model `_base_manager` and uses its `QuerySet.update()` path. Therefore the event row trigger must inspect every UPDATE, and a guarded default manager must not break Collector's base-manager path. Current settings default missing `DB_USER` to `postgres`; production runtime identity must be explicit/fail-closed. StoreLifecycleEvent/lifecycle fields are not implemented; StoreAdmin still has default delete paths and checkout lacks Store-first locking. Static/doc-only audit; no code, tests, SQL, migrations, DB connections, catalog queries, Django commands, workflows or runtime experiments. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md`.


> **LATEST O1 CHECKPOINT — LOG-899 (2026-12-10):** LOG-898 run [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) passed; its exact-scope result is one-way serialization, not a deadlock. LOG-899's read-only source audit found no reverse Order-lock request in the Return Inspection service path. S10/P1 is narrowed but remains open for owner business-invariant review and separate C3/C4/admin/cascade work. O1 remains PARTIALLY MAPPED / OPEN; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**.
> **LATEST C3/C4 CHECKPOINT — LOG-900 (2026-12-12):** Read-only source/catalog reconciliation is recorded in [LOG-900](LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md). C3 StoreAdmin deletion vs membership service and C4 UserAdmin deletion vs ownership transfer remain conditional two-connection candidates; neither has a runtime wait graph or deadlock proof. Prepare C3/S.2 first because its fixture is narrower; then C4/S.3 with a target account free of Orders and all PROTECT dependants. No runtime execution or implementation change is authorized by LOG-900. C2 and O1 remain separately open; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**.
> **HISTORICAL — LOG-901 RUN #1 / CORRECTION CHECKPOINT — 2026-12-12:** The first owner-approved run [48962790234](https://github.com/reza-7367/LOGISTICS/actions/runs/48962790234) failed before migrations/experiment: workflow omitted the E1 base-manifest env pair; finalizer lacked repository-root import path. Both bounded fixes are prepared on `cloud/log-901-first-run-fixes` (workflow + harness only); see `LOG-901_RUN1_FAILURE_AUDIT.md`. Original one-run approval is consumed; corrected branch is not dispatched and a second run requires fresh owner approval. C3 remains OPEN / UNCLASSIFIED; C4/S.3 deferred. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**.

> **LOG-901 ORIGINAL EXECUTION PACKAGE (HISTORICAL):** — 2026-12-12:** Owner approved one C3/S.2 run. Manual-only workflow [wp02-log901-c3-store-delete-membership.yml](.github/workflows/wp02-log901-c3-store-delete-membership.yml) and harness [wp02_log901_c3_store_delete_membership.py](.github/scripts/wp02_log901_c3_store_delete_membership.py) are committed and workflow ID `450995071` is active. It uses the real StoreAdmin delete view and real add_store_member service on a job-local disposable PostgreSQL 18/PostGIS database. **Dispatch pending:** the available GitHub connection cannot invoke workflow_dispatch; owner must select `main` and click Run workflow once. No run has started; no DB writes/tests/SQL have been executed. No second attempt without a new decision.

> **CURRENT LOG-897 CHECKPOINT (2026-12-09):** First manual run [48350453240](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240) passed setup, baseline and 51 migrations, but failed before lock testing: both Checkout requests returned HTTP 200/no payment redirect, and Return Inspection SQL compilation failed outside `transaction.atomic()`. No membership service was called; no deadlock evidence was obtained. Artifact/checksums verified. A bounded harness-only correction was merged via [PR #29](https://github.com/reza-7367/LOGISTICS/pull/29); no rerun has been dispatched. O1 remains PARTIALLY MAPPED / OPEN; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**. See LOG-897_RUN1_FAILURE_AUDIT.md.

# Logistics V1 — نقشه راه اجرایی مرجع

> **مرجع دائمی ترتیب Gateها، اولویت‌ها و گام بعدی پروژه.** برای تصمیمات binding به Decision Log، برای شواهد و شکاف‌ها به Implementation Status و برای نقش اسناد به Document Index مراجعه کن.

**مخزن:** reza-7367/LOGISTICS — شاخه مرجع main (reza-bagheri66/LOGISTICS فقط سابقه تاریخی است)  
**آخرین checkpoint اجرایی/ممیزی:** LOG-899 (2026-12-10) — ممیزی read-only مسیرهای معکوس Return Inspection روی HEAD `8428b0827084fef029c25faeb10b72857d8b3d1f` و پذیرش شواهد runtime محدود LOG-898. علاوه بر چرخهٔ کنترل‌شدهٔ Checkout/Review که در LOG-894 اثبات شد، دو مسیر Store→User جدید در `add_store_member` و `reactivate_store_member` شناسایی شدند: هر دو Store را با `FOR UPDATE` قفل و سپس User هدف را با `FOR UPDATE` قفل می‌کنند؛ خریدار Checkout می‌تواند همان target باشد. انتقال مالکیت متفاوت است و از `FOR NO KEY UPDATE` استفاده می‌کند که با FK `KEY SHARE` سازگار است. همچنین S10/P1 در `record_store_return_inspection` باز است: کوئری joined روی Receipt/Store/VendorOrder/Authorization قفل می‌گیرد بدون قفل‌کردن Order در ابتدا، در حالی که مسیرهای مجاور Order→VendorOrder→Store هستند. گزارش: `LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md`. هیچ کد/SQL/تست/Workflow اجرا یا تغییر نکرد.
**تأیید تکراری شواهد LOG-889 — LOG-896 (2026-12-09):** اجرای دستی پنجم Workflow، Run `48307525286` روی commit `5fcdfbb2840b8bf43b28ada4abc203ff54bbe919`، پروتکل را با `DEADLOCK_REPRODUCED` و cleanup موفق تأیید کرد. دو wait متقابل، PostgreSQL `40P01`، دو NOWAIT با `55P03` و تطبیق SQL با hash مربوط به A5 ثبت شدند؛ ZIP artifact و هر هفت checksum مستقل بررسی شدند. این اثبات تکراری فقط برای interleaving کنترل‌شده است؛ harness بررسی deferred FK مربوط به Order.user_id را زودتر از زمان طبیعی COMMIT اجرا می‌کند. گزارش: `LOG-896_LOG889_RUN5_INDEPENDENT_EVIDENCE_AUDIT.md`. O1 همچنان باز و Physical Design Freeze = **NO** / Global Implementation Authorization = **NO-GO** است.
**گام بعدی:** شواهد LOG-897 دو مسیر add/reactivate را در scope دقیق خود اثبات کرده و LOG-898 تعامل Return Inspection با Order-first receipt writer را فقط به‌صورت one-way serialization مشاهده کرده است. LOG-899 در مسیر Inspection هیچ reverse Order edge منبع‌پشتیبانی‌شده‌ای نیافت؛ بنابراین deadlock workflow دیگری برای همین pair فعلاً توجیه ندارد. گام بعدی، تصمیم مالک درباره نیاز business-level به serialization روی Order و تکمیل جداگانه C3/C4/admin/cascade inventory است. هیچ تغییر ORM/schema بدون تصمیم و مجوز جداگانه انجام نشود. C3/C4 جداگانه باز هستند؛ Physical Design Freeze = **NO** و Global Implementation Authorization = **NO-GO** خارج از برش‌های محدودِ جداگانه‌تأییدشده است.
**checkpoint قبلی (پیش از اجرای runها):** LOG-870 (2026-12-06) — PR #5 با مجوز مالک و Merge Commit `392ca9679dadb7e3886d7124aa1c830dcb6037e5` در `main` ادغام شد. C1 تغییر محدود `select_for_update(no_key=True)` و آماده‌سازی regression مثبت؛ E0 capture محدود و guard مربوطه وارد main شده‌اند.  
**آخرین checkpoint مهندسی:** LOG-867 (2026-12-06). Deadlock زمان اجرا فقط برای schedule دقیق آزموده‌شده اثبات شد: Workflow run `47629454612`، Job `146018383186`، Artifact `15979535392`، SQLSTATE `40P01` و لاگ انتظار متقابل دو backend.  
**وضعیت اصلاح C1:** تغییر محدود `select_for_update(no_key=True)` در `stores.services.transfer_store_ownership` merge شده و regression مثبت برای schedule دقیق C1 موفق است (run `47668831836`). E0 اصلاح‌شده نیز با run `47670969718` موفق و Artifact آن مستقل بررسی شده است. زیرمرحلهٔ محدود LOG-870 بسته است؛ این شواهد به سناریوهای دیگر تعمیم داده نمی‌شوند.  
**کار باز:** LOG-870 فقط در محدوده C1 + E0 بسته است. LOG-871 مسیرها و شواهد حداقلی C2/C3/C4/O1 را تفکیک کرد؛ اجرای هر catalog/trigger probe، SQL، تست یا workflow نیازمند مجوز مستقل است. گام بعدی پیشنهادی: (۱) مجوز و تهیه capture محدود FK/trigger لازم برای C2/C3/C4، (۲) در صورت تأیید جداگانه، آزمون‌های متمرکز C3/C4، (۳) شواهد SQL/plan/lock-order برای O1، (۴) مشاهده ترتیب deferred checks برای C2. A0-I، Handoff، ترتیب PK در Mission creation و OP-18 و writer inventory سراسری همچنان باز هستند.
**checkpoint تاریخی (LOG-861، 2026-12-05 — حفظ‌شده، جایگزین‌شده توسط LOG-867):**  
- مستنداتی: LOG-861 (2026-12-05) — تکمیل caller و Store/Product writer inventory در E1؛ فقط source review و بدون تغییر کد/Schema، تست یا SQL concurrency.  
- مهندسی: LOG-861 (2026-12-05). E0 سه FK deferred را در دیتابیس disposable PostgreSQL 18.6 qualification کرد؛ E1 callerهای cancellation و writerهای Store/Product را source-review کرد. هیچ چرخهٔ wait-for یا Deadlock اثبات نشده و FK مربوط به Product.store_id خارج از E0 باقی است.  
- کار باز: Recovery/Courier A0-I؛ wait-for graph یکپارچه و per-writer؛ تکمیل qualification اثر FK KEY SHARE در کنار unique-index و trigger waits؛ Handoff joined-lock SQL و phase order؛ ترتیب PK در Mission creation؛ ماتریس adversarial دو connection و trigger-behavior tests. E1 فعلاً source-level و read-only است؛ concurrency proof اجرا نشده است. OP-18 هنوز unimplemented/unqualified است.  
**وضعیت Gate:** Physical Design Freeze = **NO**؛ Implementation Authorization = **NO-GO** برای کارهای gated؛ V1 کامل یا Production-ready نیست.
- مهندسی: LOG-861 (2026-12-05). E0 سه FK deferred را در دیتابیس disposable PostgreSQL 18.6 qualification کرد؛ E1 callerهای cancellation و writerهای Store/Product را source-review کرد. هیچ چرخهٔ wait-for یا Deadlock اثبات نشده و FK مربوط به Product.store_id خارج از E0 باقی است.  
- کار باز: Recovery/Courier A0-I؛ wait-for graph یکپارچه و per-writer؛ تکمیل qualification اثر FK KEY SHARE در کنار unique-index و trigger waits؛ Handoff joined-lock SQL و phase order؛ ترتیب PK در Mission creation؛ ماتریس adversarial دو connection و trigger-behavior tests. E1 فعلاً source-level و read-only است؛ concurrency proof اجرا نشده است. OP-18 هنوز unimplemented/unqualified است.  
**وضعیت Gate:** Physical Design Freeze = **NO**؛ Implementation Authorization = **NO-GO** برای کارهای gated؛ V1 کامل یا Production-ready نیست.

## آخرین شواهد و سیاست CI

- Full Suite run 47110835411 روی PR head آزموده‌شده 0e2888ac84c38e909139ba6c9f66ab50c7a282c3 با 1,031 تست موفق بود؛ GEO skipped بود. این Run روی merge commit یا HEAD فعلی اجرا نشده است.
- Workflow-policy run 47132483380 روی c9e7a4e046eb9033433d96555743e09c63e9911f موفق بود؛ Full Suite دوم نبود.
- آخرین Logistics Validation موفق قابل مشاهده در زمان baseline، Run 47136457522 روی commit قدیمی‌تر 965fbda2cb45771e218c1fb2ba41ac14509c0c3d بود؛ آن را به HEAD 723c917 نسبت نده.
- LOG-857: Workflowها manual-dispatch only هستند. هیچ تست، CI یا SQL concurrency run بدون تأیید صریح مالک اجرا نمی‌شود. ابتدا کوچک‌ترین scope/labels و دلیل فنی پیشنهاد و تأیید گرفته شود. Full Suite نیازمند تأیید جداگانه است.
- Baseline HEAD پیش از این پاک‌سازی مستنداتی 723c9178c2cf2f5902d7fb8e1511081edd6a8635 بود و روی آن تستی ادعا نمی‌شود.

---

## 1. قواعد قطعی ادامه کار

1. پیش از هر نوبت، همین Roadmap، آخرین Decision Log و وضعیت CI مرتبط را بررسی کن.
2. Decision Log مرجع تصمیمات binding مالک است؛ تصمیم تأییدشده را دوباره باز نکن و تصمیم باز را حدس نزن.
3. **پیشرفت مرحله‌ای است، نه توقف سراسری.** مانع یک قابلیت مستقل یا Gate آینده، کار امن و مستقل را متوقف نمی‌کند. فقط پیش‌نیاز مستقیم ایمنی، صحت قرارداد/داده، تراکنش، runtime یا امنیت همان برش می‌تواند آن برش را متوقف کند.
4. مرز مالکیت حفظ شود: Orders مالک سفارش و وضعیت تجاری؛ Stores مالک داده و اختیار فروشگاه؛ Accounts مالک هویت؛ Geo مالک قراردادهای مکان؛ Logistics مالک Shipment، Mission، Assignment، Custody و عملیات حمل. Logistics مالک حسابداری فروشگاه یا موجودی نیست.
5. معماری V1 یک **Modular Monolith در Django app واحد `logistics`** است؛ نام قابلیت‌ها الزاماً به معنی ساخت Django app مستقل نیست.
6. تکمیل فقط با کد، evidence و معیار پذیرش قابل ردیابی اعلام می‌شود؛ تست موفق به‌تنهایی به معنی تکمیل دامنه نیست.
7. تست فقط برای فایل‌ها و رفتارهای تغییرکرده اجرا می‌شود؛ هیچ تست/CI بدون تأیید صریح مالک اجرا نمی‌شود. Full Suite نیازمند ضرورت فنی و تأیید جداگانه است.
8. Workflowها manual-only هستند؛ push/pull_request trigger خودکار اضافه نکن.
9. Publisher/Worker/Scheduler، systemd، providerهای بیرونی و دسترسی‌های عملیاتی تا عبور از Gate استقرار فعال فرض نمی‌شوند.
10. هر برش باید خروجی روشن داشته باشد: تغییر، شواهد واقعی، commit، به‌روزرسانی سند و یک گام بعدی مشخص.

## 2. وضعیت فعلی

| حوزه | وضعیت مستند |
|---|---|
| Shipment / Mission / Offer / Assignment | هسته عملیاتی پیاده‌سازی شده؛ پذیرش end-to-end و eligibility واقعی هنوز کامل نیست. |
| Orders / Stores integration | مالکیت دامنه‌ها حفظ شده؛ LOG-856 دو joined-lock target در Orders را اصلاح و regression-tested کرده است. |
| Recovery / Courier reconciliation | full-manifest scope مربوط به LOG-855 بسته است؛ A0-I و چند ترتیب/serialization gap در LOG-857 باز هستند. |
| Pickup / Custody / Handoff | مسیرهای پایه و بخش‌هایی از concurrency/database guards وجود دارند؛ OP-18 و qualification کامل Custody lineage باز است. |
| DeliveryProof / Recipient / OTP | سیاست‌های بخشی تصویب شده‌اند، اما provider و end-to-end implementation/qualification کامل نیست. |
| Geo / GPS / routing / tracking | پیاده‌سازی و قرارداد end-to-end کامل احراز نشده است. |
| Returns / Courier Finance / Support / Notifications | بخش‌هایی طراحی شده‌اند؛ تکمیل و launch decisionها باز هستند. |
| Deployment / Production | staging، workers، systemd، observability، security و pilot qualification اثبات نشده‌اند. |

جزئیات دقیق و شواهد هر قابلیت در LOGISTICS_IMPLEMENTATION_STATUS.md است. این جدول خلاصه است و جایگزین شواهد یا Decision Log نیست.

## 3. نقشه راه Gateها

Gateها ترتیب منطقی پذیرش‌اند، نه قفل سراسری. کار مستقل می‌تواند با فراهم بودن پیش‌نیاز مستقیم خودش موازی پیش برود.

### Gate A — Baseline، کنترل اسناد و Traceability

**هدف:** تصویر دقیق و بدون تناقض از پیاده‌سازی، شواهد و شکاف‌ها.

- [x] تثبیت مخزن/شاخه مرجع: `reza-7367/LOGISTICS / main` (به‌روزرسانی LOG-858؛ مخزن پیشین: `reza-bagheri66/LOGISTICS`).
- [x] تثبیت محدوده V1 و مرز مالکیت Orders، Stores، Accounts، Geo و Logistics.
- [x] تعیین Decision Log و Roadmap به‌عنوان مراجع جاری؛ Sessionهای قدیمی صرفاً provenance هستند.
- [x] اصلاح نگاشت OPها و جلوگیری از نسبت‌دادن اشتباه تست به سناریو (LOG-772).
- [x] ثبت شواهد LOG-773 برای handoff دو پیک و رگرسیون استقلال هر Shipment در batch (LOG-774).
- [x] بررسی CI مربوط به LOG-774: GitHub Actions run #75، شناسه `46928994931`، روی commit `a05696b3aae01ff9d1eeb08ed4f6b933b797b3e8` موفق شد؛ Django configuration، migration consistency و Logistics tests موفق بودند.
- [x] اصلاح crosswalk OP-15..OP-19 در `CANONICAL_PROOF_TRACEABILITY_INDEX.md`؛ ردیف قدیمی که وجود handoff implementation را انکار می‌کرد supersede شد.
- [x] اجرای focused PostgreSQL CI روی LOG-776 commit `5ec51826d59e8e58e70524639042c7697804dbbc`: Logistics run #77 (`46934231113`) با 101 تست و Orders/Shipment run #151 (`46934231116`) با 144 تست موفق شدند. Run #75 برای revision قبلی بود و به LOG-776 نسبت داده نشده است.
- [ ] تکمیل crosswalk فقط برای OPها/برش‌هایی که از آخرین ممیزی تغییر کرده‌اند؛ تست‌های قدیمی بدون تغییر مرتبط دوباره اجرا نشوند.
- [ ] دریافت و بررسی شواهد/تأییدهای بیرونی فقط برای قراردادهایی که واقعاً به مالک دیگر وابسته‌اند؛ نبود پاسخ بیرونی نباید کار مستقل Logistics را متوقف کند.

**معیار خروج:** HEAD و baseline مشخص؛ ادعاهای تکمیل به commit/test/CI محدود و قابل ردیابی؛ OPها با وضعیت واقعی OPEN/PARTIAL/DEFERRED/PASS؛ وابستگی‌های بیرونی نام‌گذاری شده. Gate A تأیید Production یا بسته‌شدن همه OPها نیست.

### Gate B — جریان اصلی سفارش تا تحویل

**آخرین یافتهٔ اجرایی LOG-812:** کنترل shipped→completed در Orders هنوز DeliveryProof/Recipient authorization را enforce نمی‌کند. این مسیر باید در برش بعدی، پس از qualification منبع Identity/OTP و Notification و با proof دقیق Shipment/Custody بسته شود؛ Store handover به‌تنهایی اثبات تحویل نهایی نیست.

**هدف:** مسیر سفارش PinMarket از ایجاد Shipment تا تحویل مستقل هر Shipment به دریافت‌کننده مجاز.

1. Shipment canonical برای هر VendorOrder واجد شرایط، snapshot معتبر، idempotency، replay/conflict و mapping وضعیت Orders.
2. اتصال readiness، ساعات کاری، زمان آماده‌سازی و Store handover به داده‌های معتبر و revisionهای منبع.
3. Courier eligibility واقعی و fail-closed: هویت، admission، activation، vehicle، محدودیت‌ها و Store nomination.
4. Mission/Manifest/Batch planning، dispatch، پذیرش هم‌زمان، تقسیم و reassignment با حفظ lineage و قیود چندفروشگاهی.
5. Pickup و Custody: arrival، Store handover، Courier receipt، handoff بین پیک‌ها، race/replay/conflict و recovery.
6. Recipient authority، مهمان/نماینده مجاز، OTP یک‌بارمصرف و Shipment-specific delivery proof.
7. failed delivery، no-answer/no-show، retry، cancellation cutoff و recovery؛ UNKNOWN نباید به تحویل/عدم تحویل قطعی تبدیل شود.

**معیار خروج:** سناریوهای اصلی تک‌فروشگاهی و چندفروشگاهی، با یک و چند پیک، از authorization تا delivery proof در محیط یکپارچه اثبات شوند؛ وضعیت تجاری در Orders درست و شواهد هر Shipment مستقل باشند.

### Gate C — Geo، External Navigation و Tracking

1. تثبیت قرارداد pickup point و destination snapshot و privacy پیش از افشای داده مکانی.
2. Geo مالک shared spatial/geographic primitives و facts باقی می‌ماند؛ Logistics از آن‌ها فقط در حدود قرارداد مجاز استفاده می‌کند.
3. Turn-by-turn navigation به اپ‌های نقشه بیرونی سپرده می‌شود. در Logistics موتور road-routing، route optimizer، route matrix یا road ETA ساخته نمی‌شود.
4. اگر محصول به GPS/live tracking نیاز دارد، آن را به‌عنوان قابلیت مستقل بررسی کن: source/provider، sequence/idempotency، offline buffer، accuracy، stale/late state، retention/deletion و دسترسی باید جداگانه تعیین شوند.
5. API/UI رهگیری برای Store، Courier، Buyer و Recipient فقط پس از تثبیت مجوز، purpose و freshness هر داده؛ نمایش چند Shipment/چند Courier با حداقل دسترسی لازم.
6. آزمون توقف، انحراف، قطع شبکه/GPS و داده دیررس فقط پس از تعیین منبع و سیاست‌های location privacy.

**معیار خروج:** منبع، کیفیت، تازگی و مجوز هر داده مکانی مشخص باشد؛ stale location قطعی نمایش داده نشود؛ turn-by-turn به external map app واگذار شود؛ هیچ road-routing engine داخلی ساخته نشود؛ privacy و retention آزموده شوند.

### Gate D — استثناها، برگشت و عملیات

1. return authorization و زنجیره Custody برگشت تا Store.
2. Store receipt، discrepancy، inspection و stock disposition acknowledgment با مالکیت Stores/Product؛ بدون mutation مستقیم stock در Logistics.
3. Operations: role separation، audit، queue visibility، reconciliation انسانی، alerting و runbook.
4. تصمیم مالک درباره شمول Courier Finance در V1؛ اگر داخل V1 است، ابتدا policyهای earning/ledger/adjustment/withdrawal/payout تعیین شوند.
5. استفاده از Notification مشترک PinMarket پس از ارائه قرارداد/provider معتبر؛ Logistics فقط event intent را تولید می‌کند. Support درون Logistics قرار دارد اما OP-31 workflow deferred است؛ نه sender موازی بساز و نه Support workflow را بدون فعال‌سازی scope اجرا کن.
6. تکمیل امنیت، دسترسی، چندمستاجری، secrets، rate limit و retention.

**معیار خروج:** هر exception مسیر مجاز، مالک، وضعیت نهایی، شواهد و روش reconciliation داشته باشد؛ اثر جانبی خارج از مالکیت دامنه ثبت نشود.

### Gate E — استقرار Linux، پذیرش و پایلوت V1

1. تعیین و تصویب مقادیر عملیاتی بر مبنای اندازه‌گیری: lease، batch size، timeoutها، cadence و concurrency.
2. اعتبارسنجی unitهای systemd با `systemd-analyze verify` روی توزیع Linux هدف.
3. آزمون staging برای start/stop، SIGTERM، forced termination، lease recovery، overlap، reboot، missed run و rollback.
4. بررسی امنیت، migration/rollback، performance و ظرفیت متناسب با بار.
5. اجرای فقط focused tests مرتبط با تغییرها؛ Full Suite صرفاً در صورت ضرورت فنی روشن و پس از تأیید جداگانه مالک. ثبت commit، test scope و Run ID.
6. pilot محدود با Store/Courier/Recipient واقعی، معیارهای موفقیت، runbook و شرایط توقف/rollback.
7. اعلام V1 complete فقط پس از عبور معیارهای پذیرش و تعیین تکلیف P0ها و تصمیمات launch-critical.

**معیار خروج:** محیط هدف و عملیات آن آزموده شده، پایلوت معیارهای از پیش تعیین‌شده را گذرانده و blocker بحرانی بی‌تصمیم باقی نمانده باشد. CI موفق به‌تنهایی Production readiness نیست.

## 4. ترتیب اجرایی فعلی — LOG-857

1. گزارش WP-01 و Addendum WP-01A (read-only) تحویل و توسط معمار بررسی شده‌اند و در LOG-858 تطبیق داده شده‌اند؛ qualification runtime آن‌ها هنوز باز است.
2. بستن توصیف دقیق Recovery: A0-U، A0-M، A0-I و ترتیب E2/E3.
3. بستن توصیف دقیق Courier reconciliation attestation: A0-U/A0-I و قفل‌کردن مجموعه دقیق Inbox event/replay پیش از قفل‌های دامنه.
4. qualification SQL و phase order برای Handoff joined-lock scopes؛ تعیین ترتیب صریح PK برای Shipment locks در Mission creation.
5. افزودن اثر implicit FK KEY SHARE، unique-index waits و trigger-acquired locks به graph؛ سپس استخراج ماتریس adversarial دو connection و تست‌های trigger مثبت/منفی.
6. حفظ مالکیت Accounts/Orders/Stores/Catalog برای سه constraint اعتبارسنجی‌نشده خارج Logistics؛ Logistics به‌تنهایی درباره آن‌ها تصمیم نگیرد.
7. پس از تکمیل طراحی و عبور از Gateهای مربوط، بسته‌های کوچک implementation تعریف شوند. هیچ‌یک از موارد بالا به‌تنهایی مجوز Physical Design Freeze یا Implementation Authorization نیست.

**ممنوعیت دوباره‌کاری:** catalog capture محلی PostgreSQL 18.6 و SQL qualification مسیرهای Orders CANCELLED/SHIPPED در LOG-856 انجام شده‌اند؛ بدون evidence متناقض تکرار نشوند. LOG-855 full-manifest implementation نیز بسته است.

## 4.1. Work Package Matrix — Cloud handoff

این بسته‌ها واحدهای مستقل برنامه‌ریزی‌اند؛ نام WP مجوز اجرای کد/Schema/تست نیست. وضعیت هر بسته باید با dependency و gateهای آن رعایت شود.

### WP-00 — Repository baseline and documentation control
**Status: DONE.** Baseline ثبت شد؛ اسناد مرجع و سیاست manual-only CI هماهنگ شدند؛ تاریخچه‌های تکمیل‌شده آرشیو شدند؛ Current Decision Disposition Register، source inventory و LOGISTICS_CLOUD_HANDOFF.md ثبت شده‌اند. Cloud باید از اسناد Canonical فعلی شروع کند و این ممیزی‌ها را تکرار نکند.

### WP-01 — Consolidated per-writer wait-for graph
**Status: REPORT + WP-01A ADDENDUM DELIVERED AND ARCHITECT-REVIEWED / READ-ONLY (LOG-858).** Canonical lock order فقط به‌صورت جزئی قابل استخراج است؛ P1/P2/P2b/P3/P4/P5 فرضیه‌اند و هیچ deadlock بازتولید نشده است. متن scope زیر سابقه بسته است و دستور اجرای دوباره نیست.
- Scope: Accounts, Orders, Stores, Logistics; تمام transaction roots و writers؛ explicit row locks، joined SELECT FOR UPDATE targets، FK KEY SHARE، unique/partial-unique waits، trigger locks، commit-time deferred checks و transaction boundaries.
- Required outputs: یک graph واحد با هر writer، root/phase order، row set، source owner، implicit waits، cross-domain edges و unresolved conflicts؛ جداکردن source facts از SQL/catalog proof و deadlock reproduction.
- Known inputs: LOG-855/856 completed evidence؛ Recovery/Courier A0-I؛ E2/E3؛ Handoff joined-lock scopes؛ Mission Shipment PK ordering.
- Restrictions: هیچ کد، migration، SQL execution، DML، test یا CI. Catalog capture و Orders SQL qualification تکمیل‌شده را تکرار نکن.

### WP-02 — PostgreSQL lock/trigger qualification and adversarial matrix
**Status: BLOCKED UNTIL THE OWNER EXPLICITLY APPROVES THE EXACT SMALLEST TEST/SQL SCOPE.**
- Scope: exact generated SQL/lock targets، FK/unique-index/trigger wait edges، deferred constraint matrix، two-connection T1–T13 adversarial cases و positive/negative trigger behavior.
- Acceptance: هر سناریو باید writerها، connection order، barrier، expected block/commit/rollback، invariant و evidence output مشخص داشته باشد.
- No tests/SQL concurrency run until the exact smallest scope and purpose are presented to the owner and explicitly approved. Physical Design Freeze remains NO.

### WP-03 — Recovery and Courier reconciliation A0-I correction
**Status: BLOCKED BY WP-01 DESIGN AND IMPLEMENTATION GATES.**
- Scope: Recovery A0-U/A0-M/A0-I; Courier attestation A0-U/A0-I; exact Inbox candidate/event set locking; exact Orders Authorization read-port locking; Recovery E2-before-E3; full-manifest consistency.
- Acceptance: one deterministic global order; no late non-locking Inbox authority check; source/Authorization/Shipment generation revalidation after locks; focused PostgreSQL regressions after authorization.
- Preserve LOG-855 full-manifest locking and already-locked closure helper; do not reopen them absent contradictory evidence.

### WP-04 — Handoff and Mission lock-scope correction
**Status: BLOCKED BY WP-01 / SQL QUALIFICATION.**
- Scope: Handoff initiation/assertion joined lock targets and phase ordering; explicit ascending-PK Shipment locks in Mission creation; remove implicit lock expansion only after exact SQL proof.
- Acceptance: source-level phase contract, exact SQL targets, no inversion with Assignment/ManifestRevision/Custody/Transfer; focused regressions only after implementation approval.

### WP-05 — Accounts User / Logistics Membership lifecycle
**Status: OWNER POLICY APPROVED / IMPLEMENTATION NOT DONE.**
- Binding policy: LOG-843. User deactivation atomically suspends retained Membership; User reactivation does not restore Logistics authority; separate active platform-superuser action is required.
- Dependencies: shared A0-M User→Membership lock protocol; Accounts transaction/lifecycle integration; last-effective-Admin protection.
- Acceptance: atomicity, retained role/history, no auto-reactivation, explicit reactivation authorization, deterministic lock order and two-connection proof. Do not implement before WP-01 resolves the shared lock protocol and required authorization is granted.

### WP-06 — Shipment-scoped final DeliveryProof
**Status: POLICY APPROVED / EXTERNAL SOURCE AND IMPLEMENTATION BLOCKED.**
- Binding policy: LOG-784. One purpose-bound challenge per Shipment; guest Recipient; explicit delegate grant; authenticated Courier must be the recognized Custody holder; OTP alone is insufficient.
- Dependencies: verified-phone/OTP authority, delegate-grant issuer, shared Notification contract/provider, private Recipient source and Orders completion guard.
- Acceptance: positive/negative/replay/expiry/attempt/delegate/Shipment-scope tests; Orders shipped→completed rejects absent/mismatched DeliveryProof. Never fake OTP or create a placeholder proof model.

### WP-07 — Structured destination preview and privacy-safe Mission projection
**Status: POLICY APPROVED / SOURCE CONTRACT PENDING.**
- Binding privacy: LOG-733. City/neighborhood/street/alley only when trusted and pinned; otherwise no preview. Never parse free text, reverse-geocode or expose building/unit/floor/access instructions/recipient PII/exact coordinates before acceptance.
- Dependencies: LOG-734/735 acceptance, Geo stable hierarchy/provider, Accounts address ownership, Orders versioned immutable preview snapshot, nested Logistics validation.
- Acceptance: strict allowlist per Shipment and pre/post-acceptance; cross-Courier/multi-Store isolation. Endpoint remains blocked until source contract and snapshot exist.

### WP-08 — Logistics delivery-pricing quote
**Status: OWNER BOUNDARY CLOSED / QUOTE CONTRACT OPEN.**
- Target: Logistics calculates a versioned fee quote; PinMarket Checkout/Orders collects and pins the accepted amount.
- Current gap: orders/views.py still calls stores.delivery.compute_delivery() and stores the result in VendorOrder.delivery_fee.
- Open design: pricing inputs and their source owner, distance basis, formula, quote identity/version, idempotency, expiry, recalculation, immutable checkout snapshot and compatibility with existing orders.
- Acceptance: one Logistics quote authority, deterministic/replay-safe quote, no double calculation, Checkout collection only. Do not move or duplicate the current calculator until this contract is reviewed and authorized.

### WP-09 — Fleet, Courier profile and authoritative eligibility
**Status: SOURCE DEPENDENCY OPEN.**
- Current eligibility port fails closed and has no configured provider.
- Required source facts: base identity, PinMarket admission, operational activation/suspension, Store nomination where applicable, vehicle identity/qualification/validity, capacity/availability and blocking restrictions.
- Acceptance: every predicate source-backed, freshness/versioned, attributable and revalidated at offer/acceptance; an active Accounts user alone is never a Courier.

### WP-10 — Returns and Exchanges
**Status: LOGISTICS WORKFLOW NOT IMPLEMENTED / OWNER POLICY PARTIAL.**
- Stores owns return receiving/inspection and Product stock/disposition. Logistics owns reverse transport, pickup, Courier/Custody lineage and handoff.
- Partial return is not approved by the current contract. Eligibility, exchange/refund, cost bearer, return windows, inspection outcomes and stock acknowledgement require explicit policy/contract.
- Do not let Logistics mutate Store stock or treat a Store receipt as proof of reverse transport.

### WP-11 — Delivery Tracking and GPS
**Status: NOT IMPLEMENTED / PRIVACY AND SOURCE CONTRACT OPEN.**
- Logistics may own Shipment/Assignment-scoped tracking authorization and consume permitted location facts.
- Geo owns shared spatial primitives. Turn-by-turn navigation uses external map apps; no custom road-routing engine, road ETA or route optimizer.
- GPS source/provider, accuracy/freshness, retention, access, battery behavior and stale-location policy remain open.

### WP-12 — Courier Earnings
**Status: LOGICAL PLACEMENT APPROVED / FINANCIAL POLICY OPEN.**
- Courier Earnings is an internal Logistics capability, separate from the independent Store/wholesaler Accounting app.
- Compensation basis, commissions, adjustments, disputes, settlement cadence, cash handling, payout ownership and tax/legal rules remain open.
- No ledger, payout or financial integration should be invented before policy and accounting boundaries are accepted.

### WP-13 — Shared Notifications
**Status: PINMARKET-WIDE OWNERSHIP CLOSED / PROVIDER NOT CONTRACTED.**
- PinMarket shared Notification owns channels, provider adapters/credentials, templates, receipts and retries. Logistics owns event intent only.
- LOG-786 recommends Arianet as first technical pilot candidate and Kavenegar fallback; neither is selected/contracted.
- No Logistics-local sender or provider SDK. Provider account, legal terms, egress, delivery semantics and real tests require owner approval.

### WP-14 — Support and Operations/SLA
**Status: SUPPORT PLACEMENT CLOSED / OP-31 DEFERRED; SLA POLICY OPEN.**
- Support belongs inside Logistics as an internal capability, not a separate Django app. OP-31 implementation remains deferred; do not create an empty package.
- Operations Membership and bounded Recovery exist. OP-18 manual Custody reconciliation remains unimplemented/unqualified.
- SLA metrics, targets, clocks, exclusions, escalation, penalties and operational ownership remain open.

### WP-15 — Production deployment and pilot
**Status: DEFERRED UNTIL CORE ACCEPTANCE.**
- Linux/Python virtualenv is the working direction; do not introduce Docker as a prerequisite.
- Workers, scheduler, systemd units, environment/secrets, PostgreSQL/PostGIS production configuration, backups, observability, alerts, staging, pilot, rollback and operational runbooks need separate qualification.
- Do not install/enable/start production services or claim readiness from CI alone.

### Cloud execution order and gate rules

1. WP-01/WP-01A are delivered and reviewed; do not repeat them absent contradictory evidence. No further Work Package starts automatically.
2. WP-02 may produce a test specification after WP-01; execution requires exact owner approval.
3. WP-03/WP-04/WP-05 are gated by the accepted lock graph, Physical Design Freeze where applicable, and explicit Implementation Authorization.
4. WP-06/WP-07/WP-09/WP-13 wait for named Identity/OTP/Notification/Geo/Courier source artifacts; do not simulate them.
5. WP-08 may prepare a logical quote contract, but no code migration until inputs and quote semantics are accepted.
6. WP-10/WP-11/WP-12/WP-14 remain separate future capability packages with explicit owner policy and acceptance criteria.
7. WP-15 starts only after the relevant V1 operational capabilities and security gates are qualified.

**Global rule:** Cloud may not infer implementation authorization from this matrix. No tests/CI without explicit approval; Full Suite requires separate approval. Keep the scope of each PR to one bounded Work Package and update only the relevant canonical evidence.


## 5. پروتکل هر نوبت کاری

**شروع:** Roadmap و آخرین Decision Log را بخوان؛ HEAD واقعی `main` و CI مرتبط را بررسی کن؛ وضعیت گام قبلی را تأیید کن.

**پایان:** وضعیت را با یکی از برچسب‌های `DONE + CI VERIFIED`، `IMPLEMENTED — CI PENDING`، `PARTIAL`، `BLOCKED BY NAMED DEPENDENCY`، `DEFERRED BY OWNER` یا `NOT STARTED` ثبت کن؛ evidence و commit/run دقیق را ذکر کن؛ Decision Log و این Roadmap را فقط به اندازه تغییر واقعی به‌روز کن؛ یک گام بعدی روشن ارائه بده.

## 6. تعریف نهایی تکمیل V1

V1 فقط وقتی کامل است که:
- جریان سفارش تا تحویل و exception برای تک‌فروشگاهی و چندفروشگاهی اثبات شده باشد.
- Shipment، Assignment، Custody و Delivery proof برای هر Shipment مستقل، idempotent و قابل audit باشند.
- recipient authority و OTP/proof امن و قابل اتکا باشند.
- eligibility پیک و Store nomination از source معتبر بیایند.
- GPS/live tracking فقط با داده معتبر و مجاز کار کند یا با تصمیم روشن خارج از launch scope باشد؛ turn-by-turn navigation به اپ‌های نقشه بیرونی واگذار شود و road-routing engine داخلی ساخته نشود.
- returns و stock disposition بین‌دامنه‌ای و بدون نقض مالکیت اجرا شوند.
- شمول Courier Earnings در V1 و قرارداد/provider اعلان مشترک PinMarket صریح باشد؛ OP-31 Support workflow همچنان deferred است و نباید بی‌مجوز وارد launch scope شود.
- امنیت، privacy، retention، audit، recovery و عملیات پشتیبانی آزموده شده باشند.
- Linux/systemd و workerهای لازم در staging اعتبارسنجی شده باشند.
- focused tests مرتبط موفق باشند؛ Full Suite فقط در صورت ضرورت فنی و با تأیید جداگانه مالک اجرا شود؛ pilot و rollback criteria نیز موفق باشند.
- هیچ P0 یا تصمیم/وابستگی launch-critical بی‌تعیین‌تکلیف باقی نماند.

**قاعده نهایی:** درصد پیشرفت یا تاریخ پایان بدون تخمین work packageها و شواهد provider/owner اعلام نمی‌شود. هدف این نقشه راه، پیشروی قابل‌اندازه‌گیری و بدون بازگشت‌های بی‌دلیل است؛ نه بازکردن دوباره تصمیم‌های بسته‌شده.


## LOG-776 — Assertion idempotency conflict regression (2026-12-02)

- [x] افزودن regression برای استفاده مجدد از یک assertion idempotency key با ورودی متفاوت (RELEASE سپس RECEIPT): درخواست دوم رد می‌شود، assertion اول و وضعیت PENDING بدون تغییر می‌مانند و Custody نزد دارنده قبلی باقی می‌ماند.
- [x] اثبات retry صحیح RECEIPT با کلید جدید و تکمیل عادی bilateral handoff.
- [x] بازبینی defensive branch تعارض assertion هم‌نوع؛ این شاخه با قید یکتایی، actor binding و digest deterministic از مسیر supported writes قابل دسترسی نیست. آن را با یک تست مصنوعی یا تغییر بی‌اثر به کد تبدیل نکن.
- [x] focused PostgreSQL CI برای LOG-776 انجام شد: Run #77 با 101 تست Logistics و Run #151 با 144 تست Orders/Shipment موفق شدند.

**وضعیت LOG-776:** `DONE + CI VERIFIED` (101 Logistics tests + 144 focused Orders/Shipment tests). **وضعیت جاری:** LOG-777 با وضعیت `IMPLEMENTED — CI PENDING`؛ Runs #78 و #152 در حال اجرا هستند. پس از CI، ممیزی باقیمانده OP-15..OP-19 را روی evidence واقعی تمام کن و سپس به نزدیک‌ترین برش مستقل Gate B برگرد؛ OP-18 manual Operations همچنان unimplemented/unqualified است.


### LOG-776 — verification completed (2026-12-02)

**DONE + CI VERIFIED.** Exact code/test commit: `5ec51826d59e8e58e70524639042c7697804dbbc`.
- Logistics Validation run #77 (`46934231113`): **101/101 Logistics tests passed**, Django configuration and migration consistency checks passed, PostgreSQL 18.6/PostGIS.
- Orders Logistics Focused Validation run #151 (`46934231116`): **144/144 focused integration tests passed**, including Orders/Stores/Shipment integration, PostgreSQL 18.6/PostGIS.

These are the selected focused workflows only; no Full Suite or Production readiness is claimed. LOG-775 and LOG-776 are now CI-verified on this commit. OP-15..OP-19 remains PARTIAL/OPEN because broader stress/soak and Operations reconciliation evidence are outstanding.


### LOG-777 — Append-only Custody evidence regression (2026-12-02)

**DONE + CI VERIFIED (focused workflows).** Added a focused test for rejected QuerySet update/delete on Handoff, Assertion and Transfer evidence, plus rejected instance identity mutation on Assertion and Transfer. The test verifies the stored Assertion and final recognized Custody holder remain unchanged after attempted tampering.

Code/test commit: `cb12188005703bef1a2e8a7ea888bcece06ebf8d`. Focused Logistics run #78 and Orders/Shipment run #152 both succeeded on this exact commit. OP-15..OP-19 remains PARTIAL/OPEN; this test adds an integrity proof, not end-to-end closure.


## LOG-776 — CI verified (2026-12-02)

- [x] Logistics Validation run `46934231113` روی commit `5ec51826d59e8e58e70524639042c7697804dbbc`: تنظیمات Django، migration consistency و **101 تست Logistics** موفق روی PostgreSQL 18.6/PostGIS.
- [x] Orders Logistics Focused Validation run `46934231116`: **144 تست یکپارچگی Orders/Stores/Shipment** موفق روی همان commit و PostgreSQL 18.6/PostGIS.
- [x] وضعیت LOG-776 از `IMPLEMENTED — CI PENDING` به `DONE + CI VERIFIED` ارتقا یافت؛ این دو workflow Full Suite یا Production qualification نیستند.
- [ ] ادامه ممیزی OP-15..OP-19 با تمرکز بر اثبات append-only بودن Handoff/Assertion/Transfer records.

## LOG-777 — Append-only Custody evidence regression (2026-12-02)

- [x] تست مستقیم رد تغییر و حذف Handoff، Assertion و Transfer از مسیرهای QuerySet.
- [x] تست رد تغییر identity در Assertion و Transfer از مسیر instance save.
- [x] بررسی حفظ holder نهایی پس از تلاش برای دست‌کاری سوابق.
- [x] CI متمرکز برای commit `cb12188005703bef1a2e8a7ea888bcece06ebf8d`؛ Logistics run #78 و Orders/Shipment run #152 هر دو موفق شدند.

**گام بعدی:** ممیزی OP-15..OP-19 را از مرزهای قابل دور زدن در سطح ORM/DB و semantics مسیرهای review ادامه بده؛ فقط شکاف‌های قابل دسترس از مسیرهای supported را به regression تبدیل کن. OP-18 manual Operations path همچنان پیاده‌سازی/تأیید نشده است.


### LOG-777 CI tracking (2026-12-02)

- Logistics Validation run #78: `46934618043` — `success`, head `cb12188005703bef1a2e8a7ea888bcece06ebf8d`.
- Orders Logistics Focused Validation run #152: `46934617910` — `success`, same head commit.
- No outcome is claimed until both exact-commit runs complete.


### LOG-777 — CI verification (2026-12-02)

**DONE + CI VERIFIED.** Exact code/test commit: `cb12188005703bef1a2e8a7ea888bcece06ebf8d`.
- Logistics Validation run #78 (`46934618043`): success.
- Orders Logistics Focused Validation run #152 (`46934617910`): success.

Both are focused workflows; this does not establish Full Suite or Production qualification. LOG-777 proves application-level rejection of supported ORM mutation/deletion attempts and preservation of recognized Custody state. OP-15..OP-19 remains PARTIAL/OPEN pending the remaining authority, review, operational and stress evidence.


## LOG-778 — Handoff completion transition guard (2026-12-02)

**Implemented — CI pending.** Audit of `CourierCustodyHandoff.save()` found that the model allowed a direct `PENDING → COMPLETED` ORM transition without a corresponding `CourierCustodyTransfer`. The supported handoff service creates the transfer first, so the model now requires an existing transfer and a completion timestamp before accepting `COMPLETED`; a non-completed handoff cannot carry `completed_at`. The regression also verifies Handoff instance identity immutability.

- Model commit: `4037bbea828b2bef5d71e9a4328b7f633b5f852c`.
- Test commit: `71dca4d650ffba0eeb8a16ab1944ab4efc3e22ed`.
- Focused CI: pending; verify exact head commit before claiming success.
- Boundary: this is an application/ORM guard, not a database-owner/raw-SQL immutability guarantee.

**Next:** verify focused CI, then audit whether a Transfer can be created through direct model save without the two matching authenticated assertions. Keep OP-15..OP-19 PARTIAL/OPEN until supported write-path integrity and broader evidence are established.


## LOG-779 — Direct Transfer creation requires bilateral proof (2026-12-02)

**Implemented — CI pending.** Audit found that `CourierCustodyTransfer.clean()` checked Shipment/predecessor consistency but did not independently require the two matching authenticated assertions. A caller using `CourierCustodyTransfer.objects.create()` could therefore attempt to bypass the handoff service. The model now validates the immutable handoff identities/lineage and requires exactly the RELEASE and RECEIPT assertions, each attributed to the exact named Courier, before a new Transfer can be saved. A focused regression attempts direct creation with no assertions and with RELEASE only; both must fail without changing the pending handoff or recognized holder.

- Model commit: `3fe82039d0e78803ad49fff69ffe3f92f69ad568`.
- Test commit: `39a1a3b68af3be770fd69810f1cab1177997b0a9`.
- Exact-commit focused CI: not yet visible in Actions; do not mark verified until run IDs and conclusions are checked.
- LOG-778 completion guard remains implemented; its original test commit `71dca4d650ffba0eeb8a16ab1944ab4efc3e22ed` also has no exact-commit workflow run visible.

**Next:** obtain focused CI for the latest test commit, then audit raw SQL/database constraints and review-state transitions. Application-level `full_clean()` is not a privileged database mutation barrier. OP-15..OP-19 remains PARTIAL/OPEN.


## LOG-780 — PostgreSQL row-lock scope correction (2026-12-02)

**IMPLEMENTED — GitHub Actions revalidation required.** Logistics Validation run #78 and Orders/Shipment run #152 previously verified LOG-777 only. A later Logistics Validation run #? on head `1d4bb1ba13e78e158dacf8ae150c1c763d1e56eb` failed: 97 tests ran, 6 errors in Courier Custody Handoff tests. PostgreSQL 18 rejected `FOR UPDATE` because `_current_lineage()` locked a Transfer queryset that selected the nullable self-referential `prior_transfer` through LEFT OUTER JOIN.

The service now uses `select_for_update(of=("self",))` for the latest Transfer row, retaining the row lock on the canonical Transfer while avoiding locking the nullable joined predecessor. This is a narrow PostgreSQL lock-target correction; it does not weaken the Shipment row lock or alter the custody lineage.

- Fix commit: `bd6a4256ef62047f80930a357eccf763cceb96b6`.
- Previous failing Logistics run: #? (`46926009729`), job `143621062351`; 97 tests, 6 errors. The focused Orders/Shipment workflow `46926009884` succeeded on head `1d4bb1ba13e78e158dacf8ae150c1c763d1e56eb`, but did not execute the Courier Custody Handoff module.
- Exact-commit CI for the fix is not visible yet. GitHub Contents API updates do not provide evidence that Actions ran; do not mark this fix verified until a run on the exact fix commit is inspected.
- Workflow coverage is being made explicit for `handoff_services.py` and `test_courier_custody_handoff.py` in both focused workflows.

**Next:** run the two focused GitHub Actions workflows on the fix commit; inspect only failed jobs if any. After green exact-commit evidence, continue raw-SQL/database constraint and review-state audit. OP-15..OP-19 remains PARTIAL/OPEN; no Full Suite or Production qualification is claimed.


**LOG-780 workflow wiring:** Logistics Validation explicitly includes `logistics/pickup/handoff_services.py` and `logistics/tests/test_courier_custody_handoff.py` (workflow commit `45a624f6963f76a15e7d11d46a8a195322c4a944`). Orders/Shipment Focused Validation now includes the same service and test module (workflow commit `c5af83094cc79379a2a9877d157256cf04eefe0b`). Both workflows retain `workflow_dispatch`. No run has appeared for these workflow/fix commits as of main `c5af83094cc79379a2a9877d157256cf04eefe0b`; exact-commit verification remains pending.


## LOG-780 verification update — 2026-12-02

<badge>FOCUSED CI VERIFIED</badge> GitHub Actions run **#155** — [Orders Logistics Focused Validation](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46935511781) — completed successfully on commit `c5af83094cc79379a2a9877d157256cf04eefe0b`. Its job `143655990040` ran **157 tests** against PostgreSQL 18/PostGIS; result: `Ran 157 tests ... OK`. The commit includes LOG-780 fix commit `bd6a4256ef62047f80930a357eccf763cceb96b6` in its ancestry.

The focused run explicitly executed all 13 tests in `logistics.tests.test_courier_custody_handoff`, including:
- direct Transfer creation requires both authenticated assertions;
- append-only mutation/deletion protection;
- sequential predecessor chain;
- one-sided assertion cannot transfer custody;
- concurrent initiation and concurrent RELEASE/RECEIPT completion;
- receiver assignment and exact Shipment manifest validation.

This verifies LOG-778/779/780 within the focused Orders/Shipment integration slice. It is **not** a full repository suite or a full Logistics app suite. The older Logistics Validation failure on `1d4bb1ba13e78e158dacf8ae150c1c763d1e56eb` remains historical evidence for the pre-fix nullable-join lock failure; it must not be presented as a failure of the corrected code.

The Logistics Validation workflow now also watches its own workflow file (commit `cb389f83907f64be7022c429b4b932ceaae1d73f`) so future workflow changes can trigger it. No run for this workflow-file-only commit is visible yet; broader Logistics Validation remains pending. Continue with database-level/raw-SQL mutation review and REVIEW_REQUIRED semantics after that separate gate is resolved. OP-15..OP-19 remain PARTIAL/OPEN.


## LOG-781 — Database-enforced Custody evidence integrity audit (2026-12-02)

**AUDIT FINDING — implementation required before claiming database-level append-only integrity.** Review of `logistics/migrations/0014_courier_custody_handoff.py` and `logistics/pickup/handoff_models.py` confirms that current protections are primarily Django/application-layer:
- custom QuerySet manager rejects ORM `update/delete/bulk_create/bulk_update`;
- model `save()/delete()` methods enforce identity immutability and allowed status transitions;
- `clean()` validates cross-table Transfer lineage and bilateral assertions;
- database migration currently installs uniqueness, partial uniqueness, and two Transfer CHECK constraints, but no PostgreSQL triggers for immutable evidence or cross-table invariants.

**Gap:** direct SQL / alternate database writers can bypass model methods and the custom manager. In particular, raw UPDATE/DELETE against Assertion/Transfer, handoff status rewrites, or direct Transfer INSERT can bypass Python validation. The existing DB constraints alone do not prove append-only evidence or the bilateral assertion protocol.

**Next implementation scope:** add PostgreSQL database triggers (migration-safe and reversible) for append-only Assertion/Transfer rows, immutable Handoff identity and terminal transitions, and direct Transfer insertion requirements (same Shipment, correct predecessor/sequence, exact source/receiver assignments and principals, and both authenticated RELEASE/RECEIPT assertions). Add PostgreSQL-only raw-SQL regression tests for rejected UPDATE/DELETE and invalid direct INSERT/state transitions. Keep Python validation as defense in depth. Explicitly handle non-PostgreSQL development databases rather than silently claiming equivalent guarantees.

This is an OPEN integrity gate; do not claim database-level append-only or tamper-proof evidence until the trigger migration and raw-SQL tests pass on PostgreSQL CI. Existing LOG-780 focused CI evidence remains valid for the application-layer flow. OP-15..OP-19 remain PARTIAL/OPEN.


## LOG-782 — PostgreSQL database guards for Courier Custody handoffs (2026-12-02)

**IMPLEMENTED — CI VERIFIED ON DESCENDANT REVISIONS.** Added migration `0015_courier_custody_database_guards.py`; GitHub Actions subsequently applied it successfully and passed the PostgreSQL regression tests on descendants of the code/test commit:
- append-only Assertion and Transfer rows (UPDATE/DELETE rejected);
- immutable Handoff identity and allowed PENDING → REVIEW_REQUIRED/COMPLETED transition;
- COMPLETED requires an existing Transfer and completion timestamp;
- Handoff source/root Custody, source/receiver Assignment principal binding, initiator-principal binding, and current predecessor lineage;
- Assertion insertion only for a PENDING handoff, matching Shipment, role-specific Courier principal and `asserted_by_id`;
- Transfer insertion only for a PENDING Handoff with exactly one matching RELEASE and RECEIPT assertion, matching Shipment/Assignments/principals, and a valid root or immediate predecessor sequence.

Raw-SQL PostgreSQL regression tests were added for Assertion/Transfer/Handoff UPDATE/DELETE, mismatched actor/principal assertion insertion, Transfer insertion without bilateral evidence, invalid direct completion, and REVIEW_REQUIRED fail-closed behavior.

**Trust boundary:** triggers verify persisted identity relationships; they do not authenticate the database client. A database principal with unrestricted direct INSERT rights could still forge an assertion row using the Courier's user ID. Authentication remains enforced by the trusted application/service boundary. Do not describe this as cryptographic/non-repudiable proof or protection against a privileged database owner. Non-PostgreSQL development databases intentionally skip these PostgreSQL triggers and retain only Django-layer protections.

- Migration commit: `4237cdd3654c421278150876a757e65ef7a072d7`; subsequent migration corrections: `6fcf32b3179df9d4c415a5f07172b4d5a87aa86a`, `8e9d3212b0c21599d42088ba2fcf875b1de8b897`, `98f8db00b72e4fc8ed223eda3ed559db56e355d0`.
- Raw-SQL tests: `c2575a02077ec76f1fe449dd80adf21c0b82e04a`, `dad4e422eec3ea8ad79934640020525692c3a8d4`, `4eec79c6a0076fad75f53e3401a673720906e0ec`.
- Logistics workflow now re-includes migration 0015 after its broad migration path exclusion: `e2e268384f2bad4be9894834a2059b748022329d`.
- Evidence: Logistics Validation run #91 (`46940754293`) on descendant `27e2145650ddb263b24f0d6ab0e6b6e261d8b5f3`, 106 tests passed; Orders Logistics Focused Validation run #163 (`46940761087`) on descendant `35397f6569726728c546f0e673d653035cda4793`, 160 tests passed. Both logs confirm `logistics.0015_courier_custody_database_guards... OK` and all three `test_database_triggers_*` regressions passed. The code/test commit is an ancestor of both run heads. This is descendant-revision CI evidence, not an exact-head run.

**Next gate:** retain the successful CI evidence and continue the broader OP-15..OP-19 proof work. Do not describe this as completion of all Courier Custody handoff proofs: LOG-782 database-guard implementation is CI VERIFIED on descendant revisions, while OP-15..OP-19 remains PARTIAL/OPEN.



## Repository branch reconciliation — 2026-12-02

Continue all Logistics development from the default branch `main` only. The historical `fix/log-757-recovery-evidence-manifest` branch has been fully reconciled against main: its eight branch-only changed paths were all inspected, no missing implementation or unique LOG identifier was found, and main contains the later code/test hardening and focused LOG-757 acceptance evidence. Do not merge or cherry-pick its 11 old commits. The branch remains untouched as a recovery reference; no destructive ref operation was performed. Full evidence is recorded in `LOGISTICS_DOCUMENT_INDEX.md` §13 and `LOGISTICS_DECISION_LOG.md`.


## LOG-783 — Recipient delivery-proof source audit (2026-12-02)

- [x] بررسی Orders _fulfillment_snapshot(): recipient name/phone/address و مختصات اختیاری در snapshot v1 ذخیره و hash می‌شوند.
- [x] بررسی Accounts User: mobile شناسه ورود است؛ verified-phone evidence/provenance در مدل مشاهده نشد.
- [x] بررسی Logistics tree/routes: DeliveryProof model/service/API در tree جاری مشاهده نشد.
- [x] بررسی Orders status guard: shipped → completed فاقد شرط DeliveryProof گیرنده‌محور است.
- [x] تفکیک final proof از Pickup/Store handover و حفظ Courier/Custody lineage. **Scope correction:** طبق LOG-599، Store-managed delivery در V1 نیست؛ mode split مطرح‌شده در ممیزی اولیه LOG-783 برای V1 superseded شد.
- [ ] بستن policy OTP purpose و guest/representative authority.
- [ ] شناسایی/تأیید source مالک Identity/OTP و Notification.
- [ ] تعریف evidence نهایی mode-aware و پیاده‌سازی Shipment-scoped DeliveryProof.
- [ ] اتصال guard تکمیل VendorOrder در Orders و اجرای focused PostgreSQL CI.

**نتیجه:** SOURCE AUDIT COMPLETE / IMPLEMENTATION OPEN. این مرحله read-only بود؛ کد، migration، تست یا CI جدیدی ایجاد/اجرا نشد. آخرین code slice همچنان LOG-782 است.


## LOG-784 — Recipient authority and delivery-proof policy (2026-12-02)

- [x] تأیید مالک: final-delivery OTP/credential یک‌بارمصرف و مقید به Shipment و purpose مستقل.
- [x] اگر رهگیری مهمان OTP لازم داشت، challenge و مصرف آن purpose جدا دارد؛ OTP تحویل برای tracking و برعکس قابل‌استفاده نیست.
- [x] Guest Recipient بدون اجبار به حساب کامل پشتیبانی می‌شود، با حداقل دسترسی همان Shipment.
- [x] Orderer، payer، buyer و Recipient نقش‌های مستقل‌اند؛ شماره تلفن/OTP به‌تنهایی نمایندگی ایجاد نمی‌کند.
- [x] Delegate فقط با grant صریح، قابل‌انتساب و قابل‌اثبات با scope/lifecycle محدود مجاز است.
- [x] اصلاح مرز delivery mode با LOG-599 / Architecture §124: V1 فقط PinMarket-managed Courier operation؛ Store-managed و third-party carrier mode پیش‌فرض V1 نیستند. Store handover proof با final delivery proof یکی نیست.
- [x] Final DeliveryProof باید Courier احراز‌شده را با CurrentCustody holder همان Shipment تطبیق دهد و recipient/delegate reference، زمان و مکان handoff را ثبت کند.
- [ ] شناسایی و تأیید owner/source واقعی Identity/OTP و verified-phone semantics.
- [ ] شناسایی و تأیید Notification owner/provider و receipt/retry semantics.
- [ ] بستن grant issuer/consent/revocation، OTP expiry/retry/rate-limit/fallback و privacy/retention با threat model.
- [ ] طراحی physical model/API فقط پس از gate مربوط؛ پیاده‌سازی DeliveryProof و Orders completion guard.
- [ ] اجرای OP-20..OP-24 و OP-35 proof matrix و focused PostgreSQL CI.

**Disposition:** logical policy approved; source/provider, physical design, implementation and CI remain OPEN. No code/test/migration/CI change in this stage.


**LOG-783 scope correction (LOG-784):** The earlier source-audit wording that suggested two V1 final-delivery modes (Store-managed and PinMarket-Courier) is superseded by the binding LOG-599 scope decision. V1 final delivery is performed by the PinMarket-managed Courier operation; Store readiness/handover remains a separate Pickup/Custody fact.


## LOG-785 — Identity / OTP / Notification source qualification

- [x] بازبینی source فعلی Accounts: User.mobile شناسه ورود رمزعبوری است؛ اعتبارسنجی شماره، مالکیت شماره را اثبات نمی‌کند.
- [x] بازبینی UserAddress.phone_number: داده تماس گیرنده است، نه verified identity.
- [x] بازبینی Accounts views/urls/managers/tests: جریان OTP یا verified-phone وجود ندارد.
- [x] بازبینی INSTALLED_APPS، URLs و requirements: Notification app/provider و SMS/OTP dependency ثبت نشده؛ email backend کنسول است.
- [x] تطبیق با dispatch tracker و archive: D-ID/D-NOT همچنان NOT_PREPARED؛ هیچ درخواست بیرونی ارسال/پاسخ‌گرفته نشده است.
- [ ] شناسایی مستند owner و مسیر مجاز Identity/OTP.
- [ ] شناسایی مستند owner و provider سرویس Notification.
- [ ] دریافت و qualification قراردادهای source و evidence مطابق LOG-518 / Session 02.74.
- [ ] پس از qualification، تکمیل security contract و سپس physical design/implementation DeliveryProof و Orders completion guard.

**Disposition:** repository source audit complete; external qualification blocked. No new repository-only owner search should be repeated absent new evidence. No code, test, migration or CI changed in LOG-785.

## LOG-786 — Iran SMS provider and shared Notification design

- [x] Owner authority recorded: PinMarket owner owns product decisions for shared Identity and Notification capabilities.
- [x] Initial SMS market confirmed: Iran.
- [x] Provider documentation reviewed: Arianet, Kavenegar, Mediana, FarazSMS/IPPanel, Ghasedak and Melipayamak.
- [x] Provisional technical pilot order: Arianet first; Kavenegar fallback. This is not a binding commercial/provider selection.
- [x] Provider-neutral internal Notification contract and ownership boundaries drafted.
- [ ] Owner-controlled Arianet account/identity activation and service line/template approval.
- [ ] Real delivery tests to MCI, MTN-Irancell and Rightel, including service/blacklist cases.
- [ ] Verify actual production host egress/API reachability, provider terms, support/SLA, price/refund, retention and security.
- [ ] Decide final vendor after evidence; then freeze provider adapter contract.
- [ ] Complete OTP threat model and approve exact challenge controls.
- [ ] Implement shared Notification source and Logistics DeliveryProof/Orders completion guard only after contract and physical-design gates.

**Disposition:** Arianet is the preferred technical pilot candidate, not selected or contracted. Kavenegar is fallback. No code/test/migration/CI changed in LOG-786.

## LOG-787 — Identity / Delivery Challenge / Notification contract definition (2026-12-03)

- [x] Preserve product/domain ownership: Accounts = account identity and verified-account-phone claims it actually proves; Orders = immutable Recipient snapshot and commercial status; Logistics = Shipment-scoped FINAL_DELIVERY challenge and DeliveryProof; shared Notification = channel transport/provider adapter/receipts/retry.
- [x] Define provider-neutral logical operations for verified-phone claim lookup, Shipment-scoped challenge issue/verify/consume, template submission, delivery-status lookup and authenticated provider callbacks.
- [x] Specify the end-to-end trust boundary: provider transport observations never establish Recipient authority, challenge validity, Custody or order completion.
- [x] Specify a deterministic, in-process, test-only Mock Provider with controlled success/failure/UNKNOWN/duplicate/replay scenarios and no network capability.
- [x] Specify fail-closed production configuration: Mock is never an automatic outage fallback and never counts as live provider evidence.
- [ ] Complete OTP/recipient/delegate threat model and decide entropy, expiry, attempts, cooldown, rate limits, invalidation and privacy/retention.
- [ ] Reconcile shared Notification deployment/package boundary in the integrated PinMarket architecture; do not create it inside Logistics by default.
- [ ] Obtain owner-controlled provider account/template activation and live operator/egress evidence before choosing a production SMS vendor.
- [ ] After the relevant contract and physical-design gates, implement the shared Notification capability in its approved product location and the Logistics DeliveryProof / Orders completion guard.
- [ ] Add contract tests for the real adapter against the Mock contract; execute focused PostgreSQL proof only after physical design is approved.

**Disposition:** logical contracts specified; not a frozen API, not a physical schema, and not implementation authorization. LOG-786 provider ranking remains provisional (Arianet pilot candidate, Kavenegar fallback). No code, migration, test or CI changed/run in LOG-787.

## LOG-788 — FINAL_DELIVERY OTP threat model and security baseline (2026-12-03)

- [x] Identify protected assets, trust boundaries and abuse cases: guessing, replay/concurrency, cross-Shipment/purpose substitution, recipient substitution, stolen Courier session, custody change, SIM swap, SMS bombing, provider ambiguity, forged webhook, data leakage and account enumeration.
- [x] Specify cryptographic generation, keyed-HMAC-at-rest, constant-time comparison, atomic attempt/consume and secret-store requirements.
- [x] Specify fail-closed provider outage/UNKNOWN behavior and challenge invalidation triggers.
- [x] Record a proposed baseline for owner review: 6-digit code; 5-minute expiry; 5 failed attempts/challenge; 60-second resend cooldown using same code/expiry; layered issuance/verification limits.
- [ ] Obtain explicit owner approval or revision of the proposed numeric baseline before implementation.
- [ ] Calibrate per-Courier, global provider throughput/spend and IP/destination aggregate limits against real operational volume.
- [ ] Complete DelegateGrant issuer, consent, revocation, expiry and phone-change authority contract.
- [ ] Complete Iran-specific privacy/legal review and category-based retention/deletion schedule.
- [ ] Reconcile integrated PinMarket Identity/Notification deployment boundary.
- [ ] Only after the above and physical-design approval, implement race-safe challenge/proof and shared Notification contracts with focused abuse/concurrency tests.

**Disposition:** threat model complete at logical level; numeric policy is PROPOSED / NOT OWNER-APPROVED. No code, migration, test or CI changed/run in LOG-788. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-789 — DelegateGrant lifecycle and third-party delivery authority (2026-12-03)

- [x] Define Recipient-vs-orderer/payer/buyer authority boundary and preserve Orders ownership of Recipient snapshots/amendments.
- [x] Specify explicit grantor action and delegate acceptance; PENDING_ACCEPTANCE has no delivery authority.
- [x] Specify Shipment/purpose scope, no re-delegation, recommended one-pending/one-active cardinality and replacement behavior.
- [x] Specify lifecycle, revocation, expiry, supersession and consumption only with successful DeliveryProof.
- [x] Define challenge-purpose separation and atomic grant/challenge/proof semantics; CurrentCustody change invalidates challenge, not grant.
- [ ] Obtain owner approval/revision of grantor eligibility, delegate consent, cardinality, one-level delegation and revocation rights.
- [ ] Qualify Orders contract for Recipient amendments and any representative authority.
- [ ] Qualify Accounts/Identity verified-phone provenance and guest Recipient authority capability.
- [ ] Define invitation and active-grant expiry windows after operational/privacy review.
- [ ] Qualify shared Notification ownership/deployment and invitation transport; no parallel Logistics sender.
- [ ] Complete legal/privacy retention review before physical design/implementation gates.

**Disposition:** logical lifecycle proposal documented; not owner-approved, executable API, physical schema or implementation authorization. No code, migration, test or CI changed/run in LOG-789. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-790 — Recipient Amendment and authority-version conflict design (2026-12-03)

- [x] Separate amendment request from Orders-authorized committed amendment; pending/rejected requests do not revoke current authority.
- [x] Preserve Orders as sole owner of Recipient snapshot/amendment and Logistics as consumer/enforcer.
- [x] Define invalidation of prior-version DelegateGrants and issued-but-unused FINAL_DELIVERY OTP challenges after committed amendment.
- [x] Bind new challenge/proof to current Recipient authority version and exact DelegateGrant when delegated.
- [x] Define in-flight Courier boundary: recipient authority changes, not Assignment/Custody; use existing exception/reconciliation path.
- [x] Define logical race winner: amendment-first rejects old proof; proof-first remains immutable; overlap requires cross-domain linearizable/fenced authority check.
- [x] Define per-Shipment scope and prohibit implicit Parent Order fan-out.
- [ ] Obtain Orders owner policy for amendment actors, timing/cutoff, consent and permitted fields.
- [ ] Qualify Orders authoritative amendment/event contract, monotonic version and delivery/replay guarantees.
- [ ] Define explicit multi-Store amendment fan-out semantics and in-flight Courier operational response.
- [ ] Qualify new Recipient account/guest authority proof after amendment.
- [ ] Design and approve cross-domain linearization/recovery only after verified platform baseline.
- [ ] Complete privacy/legal retention and subsequent physical/API gates.

**Disposition:** logical conflict model documented; not owner-approved Orders policy, frozen cross-domain contract, physical design or implementation authorization. No code, migration, test or CI changed/run in LOG-790. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-791 — Orders Recipient Amendment source qualification (2026-12-03)

- [x] Inspect current Product/Orders main models, checkout form/view, routes and Accounts User/UserAddress behavior.
- [x] Confirm recipient fields are created on parent Order from checkout; VendorOrder references the parent.
- [x] Confirm UserAddress edits are separate from existing Order recipient data.
- [x] Confirm no supported post-creation Recipient amendment endpoint/policy/versioned event was evidenced in inspected source.
- [x] Confirm buyer login is required by inspected checkout; nullable Order.user alone does not establish guest checkout.
- [x] Record source blob SHAs and boundary findings in Decision Log LOG-791 and Integration Contracts §148.
- [ ] Obtain Orders owner policy: actor authority, eligible states/cutoff, field scope, consent/acceptance and audit.
- [ ] Obtain per-VendorOrder/Shipment amendment scope and explicit multi-store fan-out semantics.
- [ ] Obtain authoritative monotonic amendment version/event contract, replay/idempotency and correction/dispute semantics.
- [ ] Qualify Identity verified-phone provenance and guest/Recipient capability separately.
- [ ] Only after the above, reconcile LOG-790's logical invalidation/race rules with the accepted source contract; physical design and implementation require separate gates.

**Disposition:** source qualification complete for inspected revision; no current amendment capability evidenced. No Product source changed; no Logistics code, model, endpoint, migration, test, CI or provider integration changed/run. OP-20..OP-24 and OP-35 remain open. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

**LOG-791 roadmap pointer:** Source qualification for Orders Recipient Amendment is complete for the inspected Product/Orders main revision. No amendment capability or owner policy was evidenced. The next stage is to prepare a bounded Orders owner decision/contract request (LOG-792), not to implement an assumed endpoint. See LOG-791 checklist below.


## LOG-792 — Recipient Amendment owner decision package (2026-12-03)

**PARTIAL — owner input required; no implementation authorized.**

- [x] بازخوانی invariants موجود در LOG-784 و LOG-787..LOG-790 در اسناد Logistics.
- [x] تفکیک درخواست تغییر از amendment نهایی و committed.
- [x] ثبت نه تصمیم مالک RA-01..RA-09 در Decision Log.
- [x] تعریف حداقل نیاز منطقی برای event: scope دقیق Shipment، نسخه قبلی/جدید monotonic، attribution، commit ordering، idempotency و fencing؛ بدون API/schema freeze.
- [x] دریافت و ثبت تصمیم مالک درباره RA-01 (LOG-793): گیرنده فعلی، خریدار/ثبت‌کننده سفارش و نماینده صریحاً مجاز می‌توانند درخواست را آغاز کنند؛ آغاز درخواست اختیار تأیید یا commit نیست.
- [x] دریافت و ثبت تصمیم مالک درباره RA-02 (LOG-794): هر چهار فیلد نام، تماس، نشانی و مختصات قابل درخواست تغییرند؛ اعتبارسنجی مستقل، سازگاری نشانی/مختصات و بررسی serviceability الزامی است.
- [ ] دریافت تصمیم مالک درباره RA-03..RA-09.
- [ ] پس از تصمیم مالک، تبدیل انتخاب‌ها به contract قابل review؛ سپس بررسی جداگانه physical design و authorization.

**گام بعدی:** RA-01 و RA-02 بسته شدند. گام بعدی دریافت تصمیم RA-03 است: تغییر گیرنده در کدام وضعیت‌های چرخه عمر سفارش و تحویل مجاز باشد؟


## LOG-793 — RA-01 owner decision recorded (2026-12-03)

**CLOSED:** current Recipient, buyer/orderer and explicitly authorized representative may initiate a request. Request initiation is not approval/commit; the authoritative order/fulfillment source validates authority and commits any accepted amendment. **OPEN:** RA-02..RA-09. Next owner gate: RA-02 (amendable fields and field-specific rules). No implementation or freeze authorization.


## LOG-794 — RA-02 owner decision recorded (2026-12-03)

**CLOSED:** Recipient name, contact/phone, delivery address and destination coordinates are amendable on request, subject to field-specific validation, independent new-contact validation, address/coordinate consistency and destination serviceability review before source commit. **OPEN:** RA-03..RA-09. Next owner gate: RA-03 (lifecycle cutoff and allowed states). No implementation or freeze authorization.


## LOG-795 — RA-03 owner decision recorded (2026-12-03)

**CLOSED:** The normal Recipient Amendment window runs from Order creation until verified physical Store-to-Courier package handover for the affected Shipment. Payment, Store acceptance/preparation, Courier assignment or Courier en-route status alone do not close it. Assigned/en-route changes require operational re-qualification against the active Mission/Assignment. After handover, normal amendment is prohibited; only a separately authorized, safety/feasibility-reviewed and audited Operations exception may be considered. After delivery, disputes/record corrections are separate and cannot rewrite delivery evidence. **OPEN:** RA-04..RA-09. Next owner gate: RA-04 (consent requirements when Recipient identity/contact changes). No implementation or freeze authorization.

## LOG-796 — RA-04 owner decision recorded (2026-12-03)

**CLOSED FOR V1 — DEFERRED:** A separate consent/acceptance workflow for a newly named Recipient or changed Recipient contact is not required in V1. Keep the flow minimal; do not add a dedicated approval step, challenge, endpoint or state machine. Existing requester authorization, authoritative source validation/commit, field-specific changed-contact validation and FINAL_DELIVERY controls remain mandatory. This deferral is not evidence of consent; revisit in a later version if operational/privacy/security/legal evidence requires it. **OPEN:** RA-05..RA-09. Next owner gate: RA-05 (scope of amendment across multi-Store Orders and Shipments). No implementation or freeze authorization.


## LOG-797 — RA-05 owner decision recorded (2026-12-03)

**CLOSED:** Recipient Amendment scope defaults to only the specifically affected Shipment, including within multi-Store parent Orders. No implicit propagation to sibling Shipments or Stores; the authoritative committed amendment fact must identify exact Shipment scope. Any future multi-Shipment operation requires explicit scope and a separately defined contract.

- [x] Record owner-approved default Shipment scope in Decision Log and canonical Architecture, Data Model and Integration Contracts sections.
- [x] Align roadmap, implementation status, project structure, document index and both READMEs.
- [ ] Obtain owner decisions RA-06..RA-09.
- [ ] After remaining owner decisions, reconcile the complete logical policy into a reviewable source/consumer contract; do not freeze API/schema or authorize implementation without separate gates.

**Disposition:** RA-01..RA-05 closed for V1 (RA-04 deferred); RA-06..RA-09 remain open. No code, schema, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next owner gate: RA-06.


## LOG-798 — RA-06 owner decision recorded (2026-12-03)

**CLOSED FOR V1:** Before Store-to-Courier handover, preserve Mission/Assignment and re-qualify an accepted amendment against the active mission and revised destination; never silently rewrite an in-flight instruction. After handover, normal amendment remains closed. Under a separately authorized Operations exception, stop delivery to the former Recipient/destination; the Courier retains the package and Custody while an authorized Operations decision-maker reviews safety and feasibility. Only that decision-maker may approve continuation to the amended destination, controlled route change or return. No automatic reassignment, Custody transfer, route change or return. Record authority, rationale, review and resulting actions.

- [x] Record RA-06 in Decision Log and canonical Architecture, Data Model and Integration Contracts.
- [x] Align implementation status, project structure, document index and both READMEs.
- [ ] Obtain owner decisions RA-07..RA-09.
- [ ] Reconcile approved decisions into a reviewable source/consumer contract; contract, physical-design and implementation gates remain separate.

**Disposition:** RA-01..RA-06 closed for V1 (RA-04 deferred); RA-07..RA-09 remain open. No code, schema, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next owner gate: RA-07.


## LOG-799 — RA-07 owner decision recorded (2026-12-03)

**CLOSED FOR V1 WITH RETENTION DURATION DEFERRED.** The owner approved attributable, append-only audit history covering requester identity/category and authority evidence; prior/resulting Recipient-authority versions; relevant timestamps; amendment reason; validation/review outcomes; decision result; decision-maker and authority; and Operations disposition/rationale/actions when applicable. Do not rewrite historical handover, Assignment, Custody or DeliveryProof facts. Exclude OTPs, passwords, secret keys, credentials and unnecessary raw personal/contact data from logs. Exact retention duration, deletion schedule and legal basis remain deferred to legal/regulatory and approved platform retention-policy review.

- [x] Record RA-07 audit principles in Decision Log and canonical Architecture, Data Model and Integration Contracts.
- [x] Align implementation status, project structure, document index and both READMEs.
- [ ] Obtain owner decisions RA-08..RA-09.
- [ ] Reconcile approved decisions into a reviewable source/consumer contract; contract, physical-design and implementation gates remain separate.

**Disposition:** RA-01..RA-07 closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis deferred); RA-09 remains open. No code, schema, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next owner gate: RA-08.



## LOG-800 — RA-08 owner decision recorded (2026-12-03)

**CLOSED FOR V1 — LOGICAL EVENT GUARANTEES APPROVED.** The owner approved all seven guarantees: unique event ID; exact Amendment and Shipment scope; comparable prior/resulting authority versions; publication only after authoritative commit; idempotent replay; authoritative commit ordering independent of message arrival time; and source-of-truth reconciliation of the current committed version/state. Physical realization is deferred to later contract and physical-design work.

- [x] Record RA-08 in Decision Log and canonical Architecture, Data Model and Integration Contracts.
- [x] Align implementation status, project structure, document index and both READMEs.
- [ ] Obtain owner decision RA-09.
- [ ] After RA-09, reconcile the complete approved policy into a reviewable source/consumer contract; keep contract, physical-design and implementation gates separate.

**Disposition:** RA-01..RA-08 closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis deferred); RA-09 remains open. No code, schema, migration, endpoint, event implementation, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next owner gate: RA-09.



## LOG-801 — RA-09 owner decision recorded (2026-12-03)

**CLOSED FOR V1.** The owner approved separate additive Correction Records and Dispute Cases for post-delivery handling. Corrections preserve original records and reference the exact Shipment; disputes reference Shipment and DeliveryProof, do not roll back delivery or invalidate proof, and receive a separately recorded authorized Operations outcome (substantiated, rejected or inconclusive/unresolved). Eligible submitters are buyer, current Recipient or explicitly authorized representative; submission is not acceptance. Refunds, compensation, liability allocation and financial remedies are out of scope. Filing windows and retention/legal basis remain deferred.

- [x] Record RA-09 in Decision Log and canonical Architecture, Data Model and Integration Contracts.
- [x] Align Implementation Status, Project Structure, Document Index and both READMEs.
- [ ] Reconcile RA-01..RA-09 into a reviewable source/consumer logical policy contract; keep contract, physical-design and implementation gates separate.
- [ ] Conduct cross-decision consistency review of the complete Recipient Amendment policy before proposing any Contract Freeze.

**Disposition:** RA-01..RA-09 closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis and RA-09 filing window/retention/legal basis deferred). No code, schema, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next work: logical policy reconciliation, not implementation.



## LOG-802 — Recipient Amendment reconciliation checkpoint (2026-12-03)

**POLICY CROSS-READ COMPLETE / NO DIRECT RA-01..RA-09 CONTRADICTION FOUND / SOURCE-CONSUMER CONTRACT NOT READY FOR FREEZE.** The approved policies form a coherent logical baseline. Four blocking items were identified and recorded in Decision Log LOG-802, Architecture §143, Data Model §141 and Integration Contracts §159:

- [x] Cross-read RA-01..RA-09 against LOG-790 stale-authority/final-delivery invariants.
- [x] Reconcile requester vs source approval/commit, exact Shipment scope, lifecycle cutoff, custody exception and post-delivery correction/dispute boundaries.
- [x] Identify current Orders source mismatch: parent-Order recipient attributes and no evidenced post-creation amendment/versioned event.
- [ ] Define authoritative parent Order ↔ Shipment recipient snapshot/version mapping with Orders owner.
- [ ] Define amendment-vs-DeliveryProof linearization/fencing and fail-closed behavior.
- [ ] Define Logistics destination-serviceability qualification freshness/binding before source commit.
- [ ] Define post-handover Operations disposition binding to authoritative Recipient version and final-delivery controls.
- [ ] Prepare the complete source/consumer logical contract for owner review after blockers are resolved.

**Disposition:** RA-01..RA-09 remain closed for V1 (RA-04 consent workflow deferred; RA-07 retention/legal basis deferred; RA-09 filing window/retention/legal basis deferred). LOG-802 adds reconciliation findings only, not new owner policy. No code, schema, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next stage: resolve the four blockers, then draft the logical source/consumer contract.



## LOG-803 — proposed resolution for blocker 1 (2026-12-03)

**PROPOSAL DRAFTED / OWNER CONFIRMATION PENDING.** Recommended logical model: Parent Order recipient fields remain the original checkout-time intent/snapshot; the authoritative Orders/fulfillment source establishes independent initial Recipient-authority snapshots/versions for each exact Shipment scope; amendments target and advance only one explicitly identified Shipment by default; Logistics consumes the source version as a projection and never becomes a competing authority. Requests received before an exact Shipment scope exists cannot yet commit/publish as Shipment amendments.

- [x] Re-read LOG-791 source qualification and RA-05/LOG-797 Shipment-scope policy.
- [x] Draft semantic separation between Parent Order checkout intent and per-Shipment authoritative Recipient authority.
- [x] Preserve no-implicit-sibling-fan-out and immutable original checkout snapshot.
- [ ] Obtain owner confirmation of this logical ownership/mapping proposal.
- [ ] Define stable source scope identity and lifecycle/mapping to Logistics Shipment.
- [ ] Confirm behavior for requests received before Shipment scope creation.
- [ ] Reassess blocker 1 in LOG-802; do not close until source capability and contract are evidenced.

No source repository outside LOGISTICS was modified. No API, schema, identifier, event, model, migration or implementation is selected. LOG-802 blockers 2–4 remain open; blocker 1 remains open pending owner confirmation and source capability evidence. All freeze/implementation gates remain NO-GO.


## LOG-804 — V1 scope reset: Recipient Amendment (2026-12-03)

**STATUS: OWNER-APPROVED V1 SIMPLIFICATION / COMPLEX AMENDMENT WORKSTREAM DEFERRED / NO NEW IMPLEMENTATION AUTHORIZATION.**

The Recipient Amendment workstream is removed from the V1 critical path. The V1 minimum is: (1) use the checkout Recipient facts owned by Orders; (2) allow only a narrow pre-verified-handover correction if the authoritative Orders source can provide the current instruction; (3) recheck destination feasibility/serviceability when destination changes; (4) close normal changes after verified physical Store-to-Courier handover; and (5) handle any exceptional post-handover case manually through authorized Operations with minimal audit, preserving Courier Custody and immutable handover/delivery evidence. If the authoritative current instruction cannot be established, do not apply the change.

Move the following to post-V1: post-delivery Correction Record and Dispute Case workflows; elaborate per-Shipment Recipient authority snapshots/versioning; dedicated amendment event ordering/fencing/reconciliation; detailed audit schema and retention/legal policy; and the LOG-803 Parent-Order-to-Shipment authority mapping as a V1 prerequisite. RA-01..RA-09 are retained as historical/future design decisions, not V1 implementation commitments. LOG-802's four amendment-contract blockers are removed from the V1 blocking path and may be revisited only if/when the advanced amendment capability is prioritized. Existing final-delivery authorization/proof controls and immutable physical handover/Custody/DeliveryProof invariants remain in force. This decision changes scope only; it does not authorize code, schema, API, event, migration, test or provider work.

**Next step:** resume the next independent V1 architecture item from the current Roadmap; do not continue LOG-803 mapping or LOG-802 amendment blocker closure as a V1 dependency.


## LOG-805 — OP-18 V1 scope review proposal (2026-12-03)

**STATUS: PROPOSAL ONLY / OWNER DECISION REQUIRED / NO IMPLEMENTATION AUTHORIZATION.**

The next independent V1 candidate is OP-18 emergency one-sided Custody reconciliation. The existing owner-approved policy requires Operations-only manual reconciliation after independent evidence review, authority, audit and separation of duties. That is a substantial exceptional workflow and requires a second Custody-transfer path beyond the existing bilateral assertion/trigger model.

**Recommended V1 boundary:** do not implement manual Custody override in V1. Keep the current safe behavior: one-sided/conflicting cases remain REVIEW_REQUIRED; the previous recognized Courier remains canonical; Operations may inspect, coordinate and escalate but may not transfer canonical Custody without bilateral authenticated RELEASE and RECEIPT. No timeout/GPS/Assignment/Operations request can finalize transfer. Defer override authority, evidence adjudication, maker-checker, immutable manual-resolution record and alternate transfer lineage to post-V1.

This is a proposal, not an owner decision. The 2026-12-02 OP-18 owner policy remains binding until explicitly changed. If approved, mark manual override DEFERRED beyond V1 while retaining fail-closed escalation. If not approved, define the minimum authority/evidence/separation-of-duties design before any physical implementation. Do not implement either path until the owner decision and separate design gates are satisfied. No code/schema/migration/test/CI changed or run for LOG-805.

**Next gate:** owner decision on whether V1 requires manual Custody override or accepts fail-closed unresolved escalation. Continue other independent V1 work while this is pending.


## LOG-806 — OP-14 focused Assignment/Custody regression (2026-12-03)

**STATUS: TEST ADDED / EXECUTION AND CI PENDING / OP-14 PARTIAL.**

Added `test_new_receiving_assignment_does_not_take_custody_or_authorize_its_courier` to `logistics/tests/test_courier_custody_handoff.py`. It establishes Courier A's initial Custody, verifies Courier B has an accepted Shipment-containing Assignment, then proves B cannot initiate a handoff as the current holder, no Handoff/Transfer is created, and A remains the recognized holder. Commit: `cccc3fb2c81cd92d17ee5ff1dadc454c310b721e`.

No test run or CI result is claimed. The audit also reconfirmed that the current tree has no DeliveryProof model/service/API or delivery-specific tests. Consequently OP-14's final-delivery half (rejecting Courier B as non-holder until a valid bilateral handoff) remains unimplemented/unverified and must stay open; it must not be fabricated as a test against a nonexistent feature.

**Next:** when a separately authorized DeliveryProof slice is reached, bind final proof to the recognized CurrentCustody holder for the exact Shipment and add a negative test for a newly assigned but non-custodial Courier. Until then, retain OP-14 as PARTIAL and continue with the next independent, evidence-backed V1 architecture item. No schema, migration, runtime behavior or delivery implementation was changed by LOG-806.


## LOG-807 — OP-15..OP-19 REVIEW_REQUIRED fail-closed regression (2026-12-03)

**STATUS: SOURCE AUDIT COMPLETE FOR REVIEW_REQUIRED SERVICE BOUNDARY / TEST ADDED / EXECUTION AND CI PENDING / OP-15..OP-19 PARTIAL.**

Audited `logistics/pickup/handoff_services.py`, `handoff_models.py` and the focused test suite. Supported Courier assertion submission requires PENDING status and exact named actor binding; Transfer creation requires both independent RELEASE and RECEIPT assertions and a matching current predecessor. The existing PostgreSQL raw-SQL regression rejects assertion and Transfer insertion when the handoff is REVIEW_REQUIRED. Added `test_review_required_handoff_rejects_both_assertions_and_preserves_current_holder`: both named Couriers are rejected, no assertions or Transfer are created, and the prior recognized holder remains canonical. Commit: `d16f4fdf40901d3666b357d4dc80d8101b698e5b`.

The defensive conflicting-same-kind assertion branch is not reachable through the supported authenticated write path: actor binding, deterministic digest, unique (handoff, kind) constraint and Shipment/Handoff row locks prevent a second differing assertion from being accepted. No extra repair/import mechanism is introduced. This is not proof of privileged database-owner immutability beyond the PostgreSQL trigger tests already recorded, nor randomized stress/soak evidence.

No test run or CI result is claimed for LOG-807. OP-18 manual Operations reconciliation remains NOT IMPLEMENTED / NOT QUALIFIED under the owner's existing approved policy; LOG-805 remains proposal-only and does not supersede it. Continue OP-15..OP-19 with bounded same-Shipment contention/replay and broader stress evidence, without inventing batch-level concurrency requirements. No schema, migration, runtime behavior or policy changed.

## LOG-808 — same-Shipment concurrent idempotency replay regression (2026-12-03)

**STATUS: SOURCE AUDIT COMPLETE / FOCUSED POSTGRESQL RACE TEST ADDED / EXECUTION AND CI PENDING / OP-15..OP-19 PARTIAL.**

Reviewed `handoff_services.py`, `handoff_models.py` and `test_courier_custody_handoff.py`. The suite already contains PostgreSQL TransactionTestCase coverage for (1) competing handoff initiation on one Shipment, (2) concurrent independent RELEASE and RECEIPT assertions completing exactly one Transfer, (3) ordinary assertion idempotency replay, (4) sequential transfer predecessor lineage, and (5) per-Shipment isolation. These existing tests were retained; no duplicate cases were added.

Added `test_concurrent_same_assertion_idempotency_replay_creates_one_evidence_row`: two independent connections submit the same RELEASE assertion with the same idempotency key concurrently. The expected oracle is one immutable assertion row returned to both callers, exactly one create and one replay, no duplicate assertion, no premature Transfer, and PENDING handoff state. Test commit: `3b461280f6beaf316e4aa9bc6a830e0956756c17`.

The service locks Shipment then Handoff before idempotency lookup and evidence insertion; the database also enforces unique assertion idempotency keys and unique (handoff, kind). Transfer sequence and predecessor uniqueness constrain the immutable chain. This source-level audit plus a newly authored test is not proof of runtime success: no test run or CI result is claimed. Broad randomized stress/soak, lock-timeout/deadlock characterization and OP-18 manual Operations reconciliation remain open. Do not invent cross-Shipment batch concurrency requirements absent a batch transaction/API.

**Next:** run this focused concurrency class against PostgreSQL in the supported project environment when test execution is available; if it passes, capture exact commit/CI evidence. Then continue only with bounded same-Shipment failure/retry or lock-contention evidence that corresponds to a supported API path. OP-15..OP-19 remain PARTIAL/OPEN. No schema, migration, service behavior, owner policy or provider integration changed.

## LOG-809 — repair CI failure in custody concurrency regression (2026-12-03)

**STATUS: TEST FIX COMMITTED / CI RERUN PENDING.**

Inspected both LOG-808 workflow logs. Logistics Validation #94 ran 109 tests and Orders/Shipment Focused Validation #166 ran 163 tests; each reported exactly one test error, the pre-existing LOG-806 test `test_new_receiving_assignment_does_not_take_custody_or_authorize_its_courier`. Root cause: the test invoked `self.assert_holders(...)`, but `CourierCustodyHandoffConcurrencyTests` did not define the helper. The new LOG-808 concurrent idempotency replay test passed in both runs, as did the other reported custody concurrency cases.

Added the missing read-only helper to the concurrency class. It resolves current holder from the latest immutable `CourierCustodyTransfer`, or from root `ShipmentCustody` if no transfer exists. Commit: `42a5df7aad941688b2db0a697bcf1f80768feaf9`. This is test-only; no application code, schema, migrations or owner policy changed. The two failed runs are historical evidence; fresh CI for the fix commit is pending.

The Orders/Shipment job's logged duplicate `event_id` database exception is emitted during an expected uniqueness/replay scenario; the Python test summary showed the same undefined-helper test as its sole reported test error. Do not treat that DB log line as a second failure without new evidence.

**Next:** inspect the two CI runs triggered by `42a5df7`; if green, retain exact run/test counts and proceed to bounded failure/retry tests. OP-15..OP-19 remain PARTIAL/OPEN; OP-18 policy remains unchanged.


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

## LOG-815 — قرارداد MediaAssets برای عکس‌های Evidence و گام بعدی (2026-12-03)

**انجام‌شده در این مرحله:** تصمیم مالک برای reuse زیرساخت خصوصی MediaAssets ثبت شد؛ مرز مسئولیت، جداسازی از Catalog/Store، اصل فایل/hash، دسترسی auditشده و محدودهٔ تصویری V1 مستند شد.

**گام بعدی پیشنهادی، پیش از کدنویسی OP-18:**
1. retention، legal hold، backup و deletion lifecycle را به تصمیم روشن تبدیل کن.
2. evidence classes و آستانهٔ admissibility را با سیاست مصوب OP-18 تطبیق بده؛ پیشنهادهای LOG-814 را بدون تأیید به policy قطعی تبدیل نکن.
3. قرارداد دقیق service/transaction را طراحی کن: private upload، asset ID، Logistics evidence link، read authorization، audit، idempotency و جبران شکست فایل/DB.
4. physical schema و migration plan برای مدل مستقل MediaAssets و ارجاع Logistics را تهیه کن؛ سپس owner review انجام شود.
5. بعد از بسته‌شدن Gateهای بالا، implementation را در batchهای محدود آغاز و تست‌های PostgreSQL focused را در هر مرز حساس اجرا کن.

OP-14/DeliveryProof مستقل باقی می‌ماند و تا تعیین Identity/OTP و Notification provider نباید placeholder یا OTP جعلی ساخته شود. Full Suite و Production readiness از focused CI قبلی نتیجه نمی‌شوند.



## LOG-817 — OP-18 retention policy approved

مالک سیاست V1 را تصویب کرد: شواهد تا زمان بازبودن پرونده نگهداری می‌شوند؛ پس از بسته‌شدن حداقل ۱۸۰ روز باقی می‌مانند؛ Legal Hold حذف را متوقف می‌کند؛ پس از دوره و در نبود Hold، حذف فقط با مجوز مدیریتی صریح و ثبت دلیل/Audit مجاز است. هیچ purge خودکاری در V1 وجود ندارد. فعال‌سازی/رفع Hold نیز باید actor، زمان و دلیل داشته باشد. این تصمیم Gate سیاست را می‌بندد، نه Gate طراحی فیزیکی یا مجوز پیاده‌سازی را.


## LOG-818 — OP-18 physical design draft

طرح فیزیکی محدود در LOG-818 به‌صورت draft ثبت شد: PrivateEvidenceAsset و AccessEvent در MediaAssets؛ Case، Evidence، Resolution و RetentionEvent در Logistics؛ منبع صریح NORMAL_HANDOFF/OPERATIONS_RECONCILIATION برای CustodyTransfer؛ استفاده از نقش‌های فعلی با permissionهای محدود و جداسازی ثبت‌کننده از resolver. این طرح هنوز Physical Design Freeze نیست. گام بعدی، بازبینی سازگاری PostgreSQL guards/migrations، field-verifier authority و شکست‌های storage/DB است. هیچ کد یا CI تغییر نکرده است.



## LOG-820 — Custody ledger source review completed; physical design remains open

Read-only review of current source and migrations confirms the ordinary handoff chain is guarded by Shipment locks, unique per-Shipment sequence, one exact predecessor, append-only records, bilateral authenticated assertions and PostgreSQL BEFORE triggers. Existing focused tests cover raw SQL, sequential chain, REVIEW_REQUIRED fail-closed behavior and concurrency; no tests were run in this stage.

**Newly identified design requirement:** migration 0015 does not enforce the reverse commit-time relation between Transfer insertion and terminal Handoff state. The service does both writes atomically, but a direct SQL transaction could insert a valid transfer and commit while its Handoff remains PENDING. Add deferred constraint triggers that validate both directions at commit, without weakening existing BEFORE triggers.

**Next design tasks (in order):**
1. Specify exact source-discriminated same-ledger schema: NORMAL_HANDOFF vs OPERATIONS_RECONCILIATION, exact-one-source CHECK, source-specific uniqueness and preserved per-Shipment sequence/predecessor constraints.
2. Define distinct Operations-resolved terminal Handoff state and commit-time invariants; COMPLETED remains reserved for bilateral normal handoff.
3. Specify canonical lineage projection so current-holder, predecessor and assignment-lineage readers consume both event sources consistently.
4. Specify deterministic migration: all pre-existing Transfer rows become NORMAL_HANDOFF; preserve sequence and predecessor links; no synthetic Operations history; root ShipmentCustody remains genesis.
5. Add adversarial PostgreSQL test matrix for deferred constraints, raw SQL, source mismatch, stale/forked lineage, KEEP_CURRENT_HOLDER, and concurrent resolution.
6. Then complete OP-18 permission wiring/separation-of-duties and private evidence upload/read/retention failure semantics. Do not implement until Physical Design Freeze and explicit implementation authorization.
\n\n
## LOG-821 — OP-18 same-ledger physical specification drafted

LOG-821 defines the proposed physical shape for Operations reconciliation without creating a parallel Custody chain. Extend CourierCustodyTransfer with source_kind NORMAL_HANDOFF / OPERATIONS_RECONCILIATION and exactly-one source reference (ordinary Handoff XOR immutable Resolution). Keep Shipment sequence, exact predecessor, Courier and Assignment fields common to both sources. Existing rows deterministically backfill as NORMAL_HANDOFF.

Handoff gains a distinct RESOLVED terminal state and resolved_at; COMPLETED remains reserved for normal bilateral RELEASE+RECEIPT. KEEP_CURRENT_HOLDER closes the Case without a Transfer; TRANSFER_TO_NAMED_RECEIVER adds exactly one Operations-sourced Transfer to the exact receiver already named by the disputed Handoff. All current-holder and Assignment-lineage readers consume the unified ledger.

**Critical DB requirement:** retain current BEFORE guards and add DEFERRABLE INITIALLY DEFERRED PostgreSQL constraint triggers in both directions, checking final Transfer↔Handoff/Case/Resolution state at commit. Reject orphan Transfers, terminal Handoffs without matching source, outcome/Transfer-count mismatch, cross-Shipment references and invalid predecessor continuity.

**Next:** (1) qualify exact PostgreSQL trigger SQL and constraint ordering against current schema; (2) qualify Operations membership/permissions and separation-of-duties; (3) finish private evidence upload/read/access-audit/retry/deletion and backup/restore semantics; (4) consolidate a Physical Design Freeze package for review. No code or tests changed/run. Do not implement before explicit Physical Design Freeze and Implementation Authorization.



## LOG-822 — OP-18 review-entry and evidence capability gaps found

Read-only source review found that REVIEW_REQUIRED has no qualified production entry workflow. The assertion-conflict branch writes REVIEW_REQUIRED and then raises inside an atomic service, so the status write rolls back. Current tests force the status directly. Ordinary model save and the current PostgreSQL guard permit PENDING -> REVIEW_REQUIRED without a Case, reason, authorized Operations actor or audit. This is not acceptable as the V1 operational workflow.

**Required:** a single `open_custody_reconciliation_case` command, active DISPATCH_SUPERVISOR/LOGISTICS_ADMIN plus `custody.case.open`, structured reason code + narrative, Shipment-first locking, and atomic Case creation + Handoff REVIEW_REQUIRED transition. Deferred DB validation must enforce exactly one OPEN Case for every REVIEW_REQUIRED Handoff and exact Case/Handoff/Shipment binding. Direct unpaired status mutation must be rejected.

Current Operations permission map has only dispatch.manage, assignment.close and audit.read. Proposed least-privilege OP-18 mapping: Admin/Supervisor open and record inspection; Admin alone resolves and manages retention; Admin/Auditor read evidence subject to scope; Dispatch Operator gets none. Resolver remains different from opener and all evidence recorders.

MediaAssets review confirms the existing MediaAsset pipeline is incompatible: it normalizes derivatives and rights-review state, and has no case-authorized private evidence streaming, per-read audit, Legal Hold or controlled deletion. Continue with an independent PrivateEvidenceAsset capability inside the same app, byte-preserving and without derivatives/public URLs; Logistics retains Case admissibility ownership.

**Next:** fold Case-entry + deferred state invariant into same-ledger spec; specify private evidence stream/access audit and failure recovery; then final SQL/permission/retention review. No code/tests changed/run; no Physical Design Freeze or implementation authorization.


## LOG-823 — OP-18 state-machine contract integrated (documentation-only)

The next design slice defines a closed Handoff / Case / Resolution / Transfer transition matrix:
- Handoff PENDING → COMPLETED only with bilateral RELEASE + RECEIPT and one normal Transfer.
- Handoff PENDING → REVIEW_REQUIRED only with atomic authorized Case opening.
- Handoff REVIEW_REQUIRED → RESOLVED only with one immutable Operations Resolution and Case closure.
- Case OPEN → CLOSED only with its one Resolution; no independent close/reopen.
- Resolution is immutable; KEEP_CURRENT_HOLDER emits no Transfer, while TRANSFER_TO_NAMED_RECEIVER emits exactly one Operations-sourced Transfer to the pre-named receiver.
- Transfer remains the single append-only holder ledger; no parallel Operations holder record.

Commands must be atomic and Shipment-first locked; a common stable lock order and post-lock lineage/assignment revalidation are specified in LOG-823. Deferred PostgreSQL constraints must validate final state across all source rows at commit, including prohibition of orphan Cases/Resolutions/Transfers and outcome/Transfer-count mismatch.

**Remaining design work:** exact PostgreSQL trigger SQL and migration sequence; precise conflict-to-Case initiation signals; Assignment eligibility at resolution; command idempotency/replay; scoped evidence read policy; private storage recovery plus backup/restore; adversarial PostgreSQL test matrix. No implementation is authorized before Physical Design Freeze and explicit Implementation Authorization.


## LOG-824 — PostgreSQL deferred-integrity review

Source review of migration 0015 confirms immediate BEFORE triggers enforce append-only records, identity, assertions and predecessor facts, but no deferred commit-time trigger validates the final Handoff↔Transfer relationship. Direct SQL can currently commit a valid Transfer while leaving its Handoff PENDING. The existing PENDING → REVIEW_REQUIRED path also lacks a Case invariant.

**Proposed design:** add DEFERRABLE INITIALLY DEFERRED constraint-trigger coverage to Handoff, Assertion and Transfer tables; extend it to Case and Resolution when those tables are introduced. Every event resolves the affected Handoff and invokes one final-state aggregate validator. The validator checks exact state/cardinality/source pairing by source FK, not Shipment-wide counts. Keep immediate BEFORE guards, CHECK and UNIQUE constraints; deferred triggers supplement rather than replace them.

**Required adversarial proof:** orphan Transfer, terminal Handoff without source, REVIEW_REQUIRED without exactly one OPEN Case, mismatched Case/Shipment, orphan Resolution, invalid outcome/Transfer count, source XOR violation, fork/gap/wrong predecessor, append-only mutation, deferred-trigger recheck after SET CONSTRAINTS IMMEDIATE, and competing raw-SQL writers for one Shipment.

**Concurrency caveat:** Shipment-first locking is an application command contract. A row-level BEFORE UPDATE trigger cannot acquire Shipment first after the target Handoff row is already locked. Direct-writer concurrency needs a separately proven DB privilege/serialization boundary; deferred integrity alone is not a concurrency-control strategy.

**Next:** specify the direct-DML privilege boundary and raw-writer serialization, then draft exact trigger SQL against the final Case/Resolution schema and migration graph. No implementation or tests are authorized yet.


## LOG-825 — OP-18 writer trust boundary

Read-only source review found that Logistics authorization is currently enforced in Python, while PostgreSQL custody triggers validate row/lineage facts but do not authenticate the caller or prove the permission check ran. The current settings use environment-configured DB credentials (local fallback `postgres`); no Logistics production role provisioning was identified.

The repository contains a disposable PostgreSQL privilege proof with NOLOGIN owner, separate migrator/runtime/verifier roles, signed SECURITY DEFINER commands and a lock-coordinator experiment. Its own documentation limits it to Catalog proof and explicitly says it is not application integration or production deployment. It is a precedent, not a reusable OP-18 implementation.

**Preferred bounded proposal:** revoke direct DML on OP-18 protected tables from the Django Runtime role; expose only narrow SECURITY DEFINER domain-command functions requiring short-lived signed, canonical, replay-protected envelopes; verify active actor/role/permission and command references; have each function lock Shipment first and perform the complete atomic write set. Keep deferred integrity triggers as defense-in-depth. Do not broaden this into a blanket privilege rewrite for all Django apps.

**Next design tasks:** define exact command/function inventory and envelope schema; signer/verifier key custody and rotation; DB-side permission revalidation; replay/idempotency; read grants; migration/bootstrap/rollback; migration of existing Courier assertion commands; disposable PostgreSQL 18 and two-connection race proof; independent security review. No code/SQL/tests changed. Freeze and implementation remain NO-GO.


## LOG-826 — OP-18 signed-command contract

Source review identified an existing Catalog Ed25519 envelope implementation and disposable PostgreSQL 18 / pgsodium proofs for canonical binary signing, public-key lifecycle, replay/idempotency, transaction rollback and concurrent duplicate/nonce handling. Reuse those cryptographic patterns, not the Catalog `PMCATSGN` wire format, Catalog operation registry, Scope fields or key namespace.

**Proposed Logistics contract:** independent `PMLOGSGN` domain prefix; canonical big-endian binary envelope; Ed25519 detached signature over exact envelope bytes; closed operation registry and typed versioned payloads; Accounts USER actor; Shipment aggregate ID; command UUID, random nonce, issued/expiry times and correlation UUID. Candidate validity bounds: five minutes maximum and 30-second future clock skew, checked against database time.

Eight operations are proposed: HANDOFF_INITIATE, HANDOFF_ASSERTION_RECORD, RECONCILIATION_CASE_OPEN, RECONCILIATION_EVIDENCE_ATTACH, PHYSICAL_INSPECTION_RECORD, RECONCILIATION_CASE_RESOLVE, LEGAL_HOLD_CHANGE and EVIDENCE_DELETE_AUTHORIZE. Transfer insertion is never a direct public command: it is produced atomically by bilateral assertions or authorized case resolution.

Django prechecks permissions; PostgreSQL independently rechecks active Accounts identity, current Logistics membership/role, command-specific permission and exact Shipment/Handoff/Assignment/Case relations. No caller-supplied role or permission is trusted. Runtime gets one fixed `consume_signed_command(envelope, signature)` entrypoint; no direct DML on OP-18 tables. Command UUID + exact envelope digest + globally unique nonce provide replay protection and exact-retry outcome return.

The replay-ledger reservation is a technical gate; Shipment remains the first domain row lock, followed by Handoff/Custody, Case/Resolution, Assignment and evidence references. The verifier performs the full command write set in one transaction. Ed25519 private key stays in the trusted application signer process; PostgreSQL stores public keys only. Full application-process compromise remains a trust-root risk. Physical presence is recorded as human attestation, not cryptographic proof.

**Next:** qualify exact field encodings/reason registries and the final actor/permission matrix; then design the Logistics-only verifier/key/replay schema and prove signature, key revocation, retry, rollback and concurrent Shipment/nonce behavior in a disposable PostgreSQL 18 environment. No code/SQL/tests changed. Owner approval, Physical Design Freeze and Implementation Authorization remain outstanding.

## LOG-827 — OP-18 authorization and concurrency qualification (2026-12-03)

**Completed as documentation/source review; no implementation.**
- Added role/permission matrix and command preconditions/effects to Decision Log LOG-827.
- Only explicit authorized Case opening may set Handoff REVIEW_REQUIRED; conflicting Courier assertion fails without unpaired status mutation.
- Evidence attachment identifies exact inspection Evidence; Handoff initiation returns generated Handoff UUID in durable outcome.
- Specified security lock/replay preamble and common Shipment-first domain lock order, including sorted multi-Shipment locking.
- Found two Assignment lifecycle defects before signed-command enablement: Mission/Assignment-before-Shipment lock inversion and root ShipmentCustody incorrectly treated as current holder after later Transfer.
- Private byte storage/deletion remains outside DB locks; Legal Hold/deletion linearization remains open.

### Next bounded stage — LOG-828
Prepare final OP-18 physical-design review: reconcile Assignment closure/current-holder lineage and lock order; resolve remaining owner-policy questions (receiver eligibility at resolution, Supervisor read scope, Legal Hold vs DELETE_PENDING); finalize Case/Evidence/Resolution/Retention and command-ledger schema; then draft deferred PostgreSQL constraints and Logistics-specific PostgreSQL 18 adversarial proof plan. Do not implement until Physical Design Freeze and explicit Implementation Authorization.

No code, migration, SQL, test or CI changed/ran in LOG-827. Latest existing focused CI remains LOG-811: Logistics Validation #98 (111 tests) and Orders/Shipment #170 (165 tests), exact tested commit 6043ee8f66e8382219df8f017ef84a43f63c47d3. These are not LOG-827 tests or OP-18 proof.

## LOG-828 — Shipment-first Assignment lifecycle correction (2026-12-03)

**Implementation source change committed; both focused CI workflows passed.**
- Assignment close/request now lock all manifest Shipments sorted by PK before Mission and Assignment.
- Assignment closure derives current holder from latest immutable Transfer, not the root ShipmentCustody row. Historical root/attempt evidence is ignored for a former holder only when the chain proves transfer out.
- Dispatch issue/accept, Pickup arrival/receipt/reconciliation and Orders revocation consumer were refactored to Shipment-first ordering.
- Added a regression for closure after confirmed Courier-to-Courier Transfer.
- Corrected Logistics Validation workflow path filters so these previously excluded source/test files trigger CI.

### CI results
- Logistics Validation #99 — run 47003431299 — 112 Logistics tests passed; Django configuration and migration consistency checks passed.
- Orders Logistics Focused Validation #171 — run 47003431289 — 166 focused Orders/Shipment tests passed.
- These are the exact test scopes executed, not a claim that the entire repository suite ran.

### Next bounded stage — LOG-829
1. Audit remaining cross-event locking in Orders revocation recovery, especially sibling Inbox event resolution.
2. Complete the owner-review contract for Assignment status at Handoff initiation/assertion/Operations resolution.
3. Finalize Supervisor Evidence read scope without introducing a Case-assignment subsystem.
4. Resolve the Legal Hold vs irreversible MediaAssets deletion boundary, preserving LOG-817's approved 180-day/no-auto-purge policy.
5. Complete OP-18 physical schema/constraint and PostgreSQL 18 adversarial proof design. No OP-18 implementation until Physical Design Freeze and explicit Implementation Authorization.

No model/migration/SQL/API or OP-18 code was added in LOG-828. Physical Design Freeze: NO. Implementation Authorization: NO-GO.

## LOG-829 — Orders sibling-event concurrency and OP-18 lifecycle qualification (2026-12-03)

**Source audit/design completed; no code or tests changed.**

Findings:
- Confirmed a sibling Inbox-event deadlock cycle in recovery: trigger event → Shipment/Mission/Assignment → sibling Inbox event. Two overlapping recoveries can each own a different Inbox event and wait on the other's shared Mission/Assignment.
- Confirmed handoff completion does not recheck receiver Assignment status/sealed manifest after initiation; current _complete_if_reconciled() can append a Transfer to a receiver that became ineligible.
- Found predecessor mismatch can leave Handoff REVIEW_REQUIRED without a Case, conflicting with the future atomic Case-open invariant.
- No dedicated integration/recovery tests found; workflow excludes logistics/integrations/** except the explicit consumer.py inclusion. Recovery code is not covered by LOG-828's focused CI evidence.
- LOG-817's retention policy is owner-approved; the exact deletion-claim/Legal Hold race cutoff is not.

Required next:
1. Implement preflight + sorted full Inbox-event lock set, then sorted full Shipment set, then Mission/Assignment/Pickup/evidence locks; revalidate after locks.
2. Add PostgreSQL two-connection deadlock/regression tests and include recovery source/test paths in CI filters.
3. Recheck receiver Assignment status, Accounts activity and exact sealed-manifest membership at RECEIPT and Operations transfer; preserve source CLOSING semantics.
4. Ensure no durable REVIEW_REQUIRED Handoff without exactly one matching Case.
5. Obtain owner decision on whether committed deletion claim is the cutoff for a later Legal Hold; only then freeze retention state machine.

Supervisor Evidence read recommendation: Admin/Auditor all Cases (Auditor read-only); Supervisor only opener/recorder; Operator denied. No Case-assignment subsystem.
Physical Design Freeze: NO. Implementation Authorization: NO-GO.

## LOG-830 — Implementation correction in progress (2026-12-03)

Completed:
1. Implemented Inbox-set-first recovery locking with deterministic PK order and fixed sibling lock set.
2. Implemented handoff receiver revalidation and source CLOSING semantics.
3. Removed the low-level predecessor-mismatch path that could leave REVIEW_REQUIRED without Case.
4. Added focused handoff regressions.
5. Updated Logistics Validation path filters to trigger on recovery.py.

Remaining:
- Add a real PostgreSQL two-connection overlapping-recovery regression.
- Run/observe CI for the current HEAD and inspect failures.
- Reconcile findings before declaring OP-18 physical design ready.

Next: LOG-831. Physical Design Freeze: NO. Implementation Authorization: NO-GO.

## LOG-831 — PostgreSQL concurrency regression added (2026-12-03)

Completed:
1. Centralized deterministic Inbox lock-set acquisition.
2. Added two-thread/two-connection PostgreSQL regression with intentionally opposite requested order.
3. Verified by source inspection that the test exercises the actual recovery lock helper.

Qualification remaining:
- Observe GitHub CI for HEAD 90d08b5556312c897a8ecac517500fc697cc1c0c.
- Resolve the Legal Hold/deletion-claim cutoff owner decision.

Next: CI qualification and OP-18 freeze review. Physical Design Freeze: NO. Implementation Authorization: NO-GO.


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


## LOG-834 — Recovery/Handoff CI remediation (2026-12-03)

Completed bounded code/test remediation for the six errors reported by CI run #116:
- Corrected Recovery's public Shipment reference to internal Shipment PK lookup before manifest Assignment discovery (five affected Recovery tests).
- Replaced direct receiver Assignment status mutation in the Handoff regression with the approved closure service and an authorized Dispatch Supervisor actor (one affected test).

Next gate: run the PostgreSQL-backed Logistics Validation workflow against the repaired HEAD and verify all tests, including the two-connection recovery lock-order regression. Do not mark this gate complete until GitHub reports a green run.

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


## LOG-839 — Architecture gate update (2026-12-03)

Cross-module source audit completed at `5ba22d4ce4fcae0c6a845d0e97a877379c8b0952`; see LOG-839 in `LOGISTICS_ARCHITECTURE.md`. Existing CI run [47014225540](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47014225540) passed 115 Logistics tests, but this is not OP-18 qualification. Remaining design blockers: canonical Accounts User/Membership authorization serialization; explicit Orders joined-Custody lock scope; normal Handoff/Assertion writer conformance to LOG-838; full FK/implicit PostgreSQL lock graph; deferred commit-time Transfer↔terminal-Handoff symmetry. No deadlock reproduced. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**. No code/migration/API/test work in this stage.


## LOG-840 — Deferred integrity design gate (2026-12-03)

The OP-18 final-state and deferred-trigger crosswalk is consolidated in LOG-840 of `LOGISTICS_ARCHITECTURE.md`. Remaining gates are: source-qualify exact PostgreSQL trigger implementation and migration order; complete canonical User/Membership and joined-row lock-scope design; define the narrow signed-command/Runtime-DML boundary; then run positive/negative and two-connection PostgreSQL 18 adversarial qualification after explicit implementation authorization. This is not a schema freeze or implementation authorization. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-841 — Architecture gate update (2026-12-03)

LOG-841 reconciles the authorization and database writer boundary. Before freeze: define Accounts User/Membership lifecycle and effective-admin behavior; correct recovery to lock the complete manifest Shipment set before Mission/Assignment and authorize before domain locks; normalize evidence lock order; align Handoff/Assignment writers to A0/A0-I/B/C1/C2/D/E/F/G/H/I; enumerate the exact signed command registry and protected table write sets; specify Logistics Runtime/owner/migrator/verifier grants and key/replay lifecycle; then qualify PostgreSQL 18 privilege denial and two-connection concurrency. The current CI passing 115 tests does not satisfy these gates. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-842 — Signed-command write-set and Accounts lifecycle stage (2026-12-03)

**Completed:** source-grounded mapping of all eight LOG-826/827 commands to intended domain write sets; separation of writes from read-lock/revalidation sets; identification of non-OP-18 Mission/Offer/Assignment writers that require protected capabilities; and reconciliation of Accounts User/Membership lifecycle.

**Exact baseline:** `88f4945da5d4f26081aa081502e3c6a1088b9f95`. Logistics Validation #137 (run 47017247978) passed 115 Logistics tests, Django configuration and migration consistency on PostgreSQL 18.6/PostGIS. This does not qualify OP-18 or least-privilege Runtime.

### Decisions not made

- Account deactivation/reactivation and whether Membership is suspended or only effectively disabled by User.is_active: OWNER-OPEN. Preferred recommendation is suspend Membership, retain the role row, and require explicit Membership reactivation after Accounts reactivation.
- Physical append-only representation of Evidence-to-private-asset attachment.
- Unified Custody lineage event representation for NORMAL_HANDOFF and OPERATIONS_RECONCILIATION; current CourierCustodyTransfer is insufficient for the latter.
- Denied-command audit policy and exact non-OP-18 protected writer capabilities.

### Next bounded package

1. Obtain owner disposition on account/Membership reactivation semantics; if deferred, keep policy open and do not implement it.
2. Close Evidence attachment and unified lineage logical design without mutable Evidence or fake RELEASE/RECEIPT assertions.
3. Enumerate Mission/MissionOffer/Assignment writer capabilities outside the eight OP-18 operations and reconcile each to A0/A0-I/B/C1/C2/D/E/F/G/H/I.
4. Finalize exact payload schemas, typed outcomes, key lifecycle, replay retention and denied-attempt audit.
5. Review deferred PostgreSQL final-state constraints and Runtime/owner/migrator/verifier grants as one coherent physical-design package.
6. Only after explicit owner decisions and explicit authorization, prepare Logistics-specific PostgreSQL 18 privilege-denial and two-connection adversarial qualification.

No code, SQL, migration, API, grants or tests are authorized by LOG-842. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-843 — Owner policy closure: Accounts / Logistics Membership lifecycle (2026-12-03)

**OWNER-APPROVED:** Accounts deactivation atomically suspends the retained Logistics Membership; Accounts reactivation restores login only; a platform superuser must separately reactivate the retained Membership after the account is active. The row and role/history are retained. Effective Logistics Admin/authority requires both Accounts User and Membership active.

**Closed:** product-policy decision.

**Still required:** implement through the shared A0-M User→Membership lock protocol only after implementation authorization; prove atomicity and concurrent deactivation/reactivation/grant/revoke/last-admin races; update tests and verify PostgreSQL behavior. No code/schema/SQL/migration/grants are authorized by this decision. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-844 — Protected Mission / Offer / Assignment writer audit (2026-12-03)

**Completed:** first-pass source inventory of six non-OP-18 custody-sensitive capabilities and identification of concrete lock-order gaps:
- Mission planning lacks explicit sorted Shipment lock order.
- Offer acceptance locks competing Offers after Assignment insert (C2/D inversion).
- Courier closure uses stale in-memory User state before A0 lock.
- Operations closure checks permission after domain locks.
- Orders recovery locks Membership after domain locks and can acquire sibling manifest Shipments late through nested closure helper.

**Not established:** a live deadlock or race reproduction. These are source-level ordering defects; two-connection qualification remains outstanding.

**Next package:** complete Pickup/Handoff/Orders Inbox writer audit; map all FK-induced PostgreSQL locks; define complete prelocked-scope helper contracts; reconcile all capabilities to A0/A0-M/A0-I/B/C1/C2/D/E/F/G/H/I. Account Membership policy is now owner-approved in LOG-843, but implementation and race qualification are still not authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-845 — Lock-graph audit progress (2026-12-03)

**Completed:** first-pass Pickup/Handoff/Orders Inbox/Outbox/Recovery/Store evidence source audit. See LOG-845 in `LOGISTICS_ARCHITECTURE.md`.

**Next bounded work packages:**
1. Build one writer-by-writer graph for OP-18, Mission/Offer/Assignment, Pickup, Handoff, Inbox consumer/receiver, recovery and Store evidence.
2. Normalize A0 User freshness and A0-M User→Membership authorization; put recovery A0-M before A0-I.
3. Define A0-I complete Inbox candidate + exact Orders Authorization acquisition, followed by complete sorted Shipment manifest set B.
4. Fix target phase contracts for Handoff: B → C1 → C2 (where relevant) → D → E → F → G → H; remove joined-row implicit locking and late Assignment acquisition.
5. Specify one deterministic E subphase for PickupAttempt, Store handover/non-handover, Courier attestation, Receipt and Custody.
6. Complete PostgreSQL FK constraint-catalog map and model every implicit KEY SHARE edge; then define helper prelocked-scope interfaces and concurrency proof cases.

Do not begin implementation, SQL, migrations, APIs or grants. Physical Design Freeze remains NO and Implementation Authorization remains NO-GO.


## LOG-846 — Unified lock graph and helper contracts (2026-12-03)

**Completed:** consolidated target graph and writer crosswalk across OP-18, Mission/Offer/Assignment, Pickup/Handoff, Orders Inbox/Recovery and Stores evidence. See LOG-846 in `LOGISTICS_ARCHITECTURE.md`.

**Next work package (read-only):**
1. Enumerate every concrete FK constraint from Logistics and referenced Accounts/Orders/Stores models; capture child/parent, nullable/deferrable, on-delete/update, and affected write entrypoints.
2. Map every INSERT/UPDATE to its FK parent phase, including implicit PostgreSQL KEY SHARE edges and parent UPDATE/DELETE conflicts.
3. Convert the graph into per-transaction wait-for diagrams for normal Pickup receipt, Handoff assertion completion, Offer acceptance, Inbox revocation consume, Operations recovery and OP-18 resolution.
4. Mark each current source edge PASS / GAP / UNKNOWN; do not label UNKNOWN as compliant.
5. Derive exact two-connection PostgreSQL 18 adversarial test scenarios, but do not implement/run them until implementation/test authorization is granted.

No code, SQL, migrations, API, grants or tests are authorized by this roadmap update. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-847 — Model/migration FK crosswalk and lock graph correction (2026-12-03)

**Completed:** model-declared FK inventory and relevant migration crosswalk for Mission/Manifest/Offer/Assignment, Pickup/Custody, Handoff/Transfer, Membership/RecoveryAudit, Orders Authorization/Outbox and Stores package evidence. See LOG-847 in LOGISTICS_ARCHITECTURE.md.

**Correction:** split Custody lineage into F0 (existing predecessor rows) and H2 (new Transfer append after Handoff G and Assertion/Case/Resolution H1). Add J for audit/outcome append. Refined order: A0-K → A0-U → A0-M → A0-R → A0-I → B → C1 → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J.

**Next work package:**
1. Complete migration-to-model reconciliation for every relevant FK and unique/partial constraint, including deferred constraints/triggers.
2. Build per-writer FK parent and unique-index wait edges, including scalar-reference boundaries.
3. Produce transaction wait-for diagrams for Pickup receipt, Handoff assertion/Transfer append, Mission Offer acceptance, Inbox revocation consumption, Operations Recovery and OP-18 Case resolution.
4. Mark every edge PASS/GAP/UNKNOWN; do not imply live PostgreSQL catalog verification until an authorized database is available.
5. Prepare, but do not run, adversarial two-connection PostgreSQL 18 test specifications until implementation/test authorization.

No implementation, SQL, migrations, API, grants or tests are authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-848 — Per-writer wait-for graph and source conformance (2026-12-03)

**Completed:** source-level wait-for diagrams and PASS/PARTIAL/GAP/UNKNOWN classification for Mission planning, Offer issue/accept, Courier closure, Operations closure, Pickup arrival/receipt/attestation, Handoff initiate/assertion, Inbox consumer, Recovery, Stores evidence and conceptual OP-18.

**New parent phase:** C1R ManifestRevision between C1 Mission and C2 Offer. Refined order: A0-K → A0-U → A0-M → A0-R → A0-I → B → C1 → C1R → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J.

**Next bounded package:**
1. Resolve C1R locking and sealed-manifest concurrency contract.
2. Define Handoff root transaction lock acquisition with separate B/C1/C1R/D/F0/G/H1/H2 scopes and no joined lock leakage.
3. Move Pickup receipt replay lock to E3 after Store evidence E2.
4. Normalize Recovery authorization, complete manifest B and E1/E2/E3 sets, remove nested lock expansion.
5. Decide exact Authorization and Inbox locking for consumer/attestation.
6. Prepare two-connection PostgreSQL 18 test scenarios only; do not run or implement without authorization.

No implementation/SQL/migration/API/grant/test authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-849 — ManifestRevision and custody-trigger qualification (2026-12-03)

**Completed:** reviewed Mission manifest source and migration 0015 PostgreSQL trigger lock edges.

**Open design blockers:** deterministic Shipment B in Mission planning; explicit C1R lock/revalidation; DB-enforced manifest immutability or strict Runtime DML denial; Handoff UPDATE B→G serialization; trigger/application wait-for proof.

**Next package:** design the C1/C1R/D prelocked helper contract and Handoff transaction-root acquisition sequence; map all migration triggers and constraints into per-writer wait-for graphs; then prepare direct-DML/application concurrency test cases without running them until authorized.

No implementation, SQL, migration, API, grant or test authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-850 — Transaction-root and PrelockedScope design (2026-12-03)

**Completed:** conceptual transaction-root and immutable PrelockedScope contract, including Handoff and Recovery sequences.

**Next bounded work:**
1. Resolve physical enforcement for sealed Manifest immutability and Handoff UPDATE B→G: database trigger plus Runtime DML denial is recommended defense in depth, but remains unapproved.
2. Turn the Handoff sequence into exact per-query lock targets and helper preconditions; eliminate joined lock leakage.
3. Normalize Recovery to one transaction root and remove nested public closure service invocation.
4. Specify exact A0-I Authorization lock for consumer and Courier attestation event lock.
5. Finish migration/model/trigger/unique-index map and produce the full wait-for graph.
6. Prepare concurrency tests; do not implement/run before explicit authorization.

No implementation, SQL, migration, API, grants or tests authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-851 — Handoff/Recovery source-conformance audit (2026-12-03)

**Completed:** read-only audit of current Handoff initiation/assertion and Orders revocation Recovery against LOG-850's transaction-root/PrelockedScope contract. Exact findings and target lock sequences are in LOG-851 of `LOGISTICS_ARCHITECTURE.md`.

**Confirmed gaps:** Handoff takes G before F0/D, omits A0-U/C1/C1R and leaks joined locks; assertion completion takes D/F0 after H1; Recovery acquires A0-M late, locks only the triggering Shipment, takes E3 before E2, re-locks E1 during evidence projection and calls a nested public closure root that can reacquire B/C1/D. The candidate Inbox set is correctly locked as a complete pre-discovered set before domain locks, but exact Authorization locking remains unresolved.

**Next bounded sequence:**
1. Qualify exact A0-I Authorization row locking and Courier attestation event/replay serialization from all relevant source writers.
2. Complete the model/migration/trigger/unique-index catalog crosswalk, including implicit FK KEY SHARE and trigger-acquired locks.
3. Produce the consolidated per-writer wait-for graph and PostgreSQL 18 two-connection adversarial test specification.
4. Present remaining physical enforcement choices for owner review. No code/SQL/migration/API/grants/tests before explicit Physical Design Freeze and Implementation Authorization.

No code, model, migration, SQL, API, grants, tests or workflow changed/run. CI #168 passed on the exact parent HEAD only. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-852 — A0-I and cross-module writer qualification (2026-12-03)

**Completed:** read-only audit of Orders' trusted Authorization read port, Inbox consumer, Recovery, Courier reconciliation attestation, Orders status writers and Store handover writers.

**Resolved:** the normal Inbox consumer already locks Inbox event → exact Authorization row through the Orders-owned read port. This closes the A0-I Authorization question for that path only.

**Open defects/risks:** Recovery omits the exact Authorization lock; Courier attestation performs a non-locking Inbox .exists() after B/C1/D/E1 and lacks A0-U/A0-I; Orders shipped-status proof may lock D/E1/E3/F0 through an unscoped Custody join before Store evidence E2; Orders cancellation may lock Authorization/VendorOrder implicitly through a Store handover join at E2.

**Next bounded sequence:**
1. Capture and qualify generated SQL/lock targets for the Orders shipped and cancelled status paths; determine whether self-only or non-locking immutable evidence reads preserve required business serialization.
2. Build the consolidated per-writer cross-module wait-for graph, including external Order→VendorOrder→Store→Authorization prefixes and implicit FK KEY SHARE edges.
3. Finalize PostgreSQL 18 two-connection adversarial scenarios for Handoff, Recovery, Courier attestation, Orders status transitions and Store evidence races.
4. Present physical enforcement choices for owner review; do not change source/SQL/migrations/grants/tests before explicit Physical Design Freeze and Implementation Authorization.

No code, model, migration, SQL, API, grants, tests or workflow changed/run. CI #169 passed on exact parent HEAD only. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-853 — Cross-domain lock qualification completed (2026-12-03)

**Completed read-only work:** Orders/Stores/Logistics writer sequences have been added to the unified lock graph, including Store evidence roots, Orders status proof joins, Courier receipt/attestation and Recovery. Source-level lock-target risks and eight PostgreSQL 18 two-connection scenarios are recorded in LOGISTICS_ARCHITECTURE.md.

**Next bounded work package (still read-only):**
1. Capture generated SQL for Orders shipped/cancelled proof queries on PostgreSQL 18 and record exact FOR UPDATE targets; do not infer them from nominal QuerySet model names.
2. Complete the FK/unique/trigger catalog crosswalk, including FK KEY SHARE, partial/conditional uniqueness and trigger-acquired locks.
3. Close Recovery A0-I by specifying exact Authorization lookup/lock through the Orders read port; define complete Inbox event set and Courier attestation A0-I set.
4. Normalize Recovery's complete manifest B set, E1/E2/E3 ordering and transaction-root ownership; remove nested public closure-root invocation in the future design.
5. Run no tests until explicit authorization; prepare the T1–T8 two-connection PostgreSQL 18 scenarios as specifications only.
6. Present only the remaining bounded physical-design choices for owner review; do not select or implement them unilaterally.

No implementation, SQL, migration, API, grant or test is authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-854 — Next read-only gate (2026-12-03)

Completed migration-source FK/unique/trigger crosswalk. Next: capture PostgreSQL 18 pg_constraint, pg_trigger, pg_proc and index metadata; verify FK actions, deferrability and validation; capture Orders status proof SQL and FOR UPDATE OF targets; extend T1–T8 with FK KEY SHARE, unique-index and trigger waits. No concurrency tests or implementation before explicit authorization. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-855 — PostgreSQL 18 catalog capture specification (2026-12-03)

Prepared the read-only capture package in LOGISTICS_ARCHITECTURE.md: server identity, pg_constraint/FK actions, index/partial predicates, user-defined and internal pg_trigger rows, trigger functions, and actual Django-generated Orders status proof SQL. It is intentionally unexecuted. The next evidence gate requires a PostgreSQL 18 connection to the intended database; catalog results must be reconciled before any physical-design choice. No DML, tests or implementation are authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-856 — Canonical documentation reconciliation (2026-12-03)

**Completed:** the initial root-document reconciliation was followed by the full LOG-856 evidence capture and PR #3 implementation. Local PostgreSQL 18.6/PostGIS 3.6.2 migrations and catalog were inspected; exact Orders SQL and query plans were captured; PR #3 narrowed the CANCELLED and SHIPPED row-lock targets and added regression tests. PR #3 merged at `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`.

**Current evidence boundary:** Full Suite run `47110835411` passed on tested PR head `0e2888ac84c38e909139ba6c9f66ab50c7a282c3` (1,031 tests; GEO skipped). Workflow-policy run `47132483380` passed on `c9e7a4e046eb9033433d96555743e09c63e9911f`. The live catalog, applied local migrations and exact Orders SQL capture are complete for the inspected development database. Recovery/Courier A0-I, the complete per-writer wait-for graph, adversarial two-connection qualification and trigger-behavior tests remain open. Three unvalidated constraints remain in Accounts/Stores/Catalog; none were found in Logistics.

**Next bounded work:** close the Recovery/Courier A0-I serialization gaps in the consolidated wait-for graph, map all explicit and implicit writer lock edges (including FK and trigger effects), then derive the minimal adversarial two-connection matrix. Do not repeat the completed catalog capture or Orders SQL compilation absent contradictory evidence.

No owner policy decision or Physical Design Freeze is made by this evidence update. OP-18 remains unimplemented/unqualified. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work. See `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`.


## LOG-855 addendum — generated lock SQL checkpoint (2026-12-03)

A local read-only Django SQL-compilation pass against PostgreSQL 18.6 settings completed on `pinmarket_logistics_local_dev` (`search_path=public`, PostGIS 3.6.2). The isolated database has no project tables and no project migrations were run. Reconstructed QuerySets compiled successfully inside a read-only transaction; no locking SELECT was executed.

**New evidence:** (1) the CANCELLED Handover-existence SQL joins StorePackageHandover to FulfillmentAuthorization and uses unqualified `FOR UPDATE`, so its lock footprint is not Handover-only; (2) the SHIPPED Custody SQL joins PickupAttempt, CourierReceipt and MissionAssignment and also uses unqualified `FOR UPDATE`, so those joined rows are part of the potential lock footprint. The Order→VendorOrder root order, Authorization→Shipment sequence, and self-only exact Handover proof SQL were also observed. These are SQL-shape/lock-scope findings, not proof of runtime waits or deadlocks, and the QuerySets still need exact call-site capture.

**Next bounded work:** compile/capture the exact source-call-site QuerySets and inspect Recovery plus Courier reconciliation lock SQL (Authorization A0-I, manifest/assignment, attestation and revocation). Then reconcile the unified wait-for graph and T1–T8 specifications. No migrations, DML, concurrency tests, grants, schema or application changes are authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


---

## LOG-855 addendum — Recovery/Courier lock-order checkpoint (2026-12-03)

Read-only SQL compilation completed for Consumer, Recovery, and Courier query shapes on the isolated PostgreSQL 18 local database. Project tables are absent, so this is SQL-shape evidence, not runtime lock/deadlock proof.

Source cross-check identified a high-priority Recovery lock-order inversion: Recovery locks Inbox -> only target Shipment -> Mission -> Assignment -> Operations membership, then later may call `close_assignment_before_pickup`, whose shared helper locks the complete manifest Shipment set (ascending PK) before Mission/Assignment. The evidence-manifest builder also locks PickupAttempts joined to Shipment across the manifest. This reverses the common Shipment(s) -> Mission -> Assignment order used by Courier/Assignment operations and creates a credible deadlock cycle when a sibling Shipment is concurrently held by Courier while Courier waits for Mission.

Required next step: refactor Recovery to lock the complete sealed-manifest Shipment set in ascending PK order after the complete Inbox lock set and before Mission/Assignment, for every outcome branch; reuse the shared assignment-scope lock protocol. Then recompile exact source SQL and plan a controlled populated-PostgreSQL concurrency test. No code change is authorized by this checkpoint.

Correction: the SQL pack's synthetic Handover JOIN was produced by adding `select_related("fulfillment_authorization")`; actual Recovery source does not use that join. The actual Handover query locks only StorePackageHandover directly; authorization access is a separate lazy read.

- Recovery/Courier lock-order audit: OPEN.
- Physical Design Freeze: NO.
- Implementation Authorization: NO-GO.


---

## LOG-855 — Shared Assignment lock-scope remediation design (2026-12-03)

The remediation design is defined, but not implemented:

- Preserve Inbox event-set lock first (ascending PK).
- Reuse one shared Assignment aggregate lock primitive for Recovery and normal Assignment/Courier paths.
- After Inbox, lock the complete sealed-manifest Shipment set in ascending PK order, validate exact membership, then lock Mission and Assignment and revalidate identities/state.
- Lock Operations Membership only after the aggregate scope; then PickupAttempts and physical evidence in deterministic order.
- Recovery must not lock only the triggering Shipment and then Mission/Assignment. It must use the shared full-manifest scope in every branch, including bilateral handover/custody.
- Provide a private already-locked-scope worker for `close_assignment_before_pickup` so Recovery does not reacquire the aggregate after later locks.
- Keep the actual Handover query free of the synthetic Authorization JOIN. The evidence-builder PickupAttempt/Shipment JOIN is acceptable only after the complete Shipment set is already locked.

Required validation: branch coverage for all Recovery outcomes, revalidation/fail-closed tests, SQL-shape checks, and a populated PostgreSQL concurrency test against a Courier operation on a sibling Shipment.

Status: design recorded; no code/migration change; lock-order audit OPEN; Physical Design Freeze NO; Implementation Authorization NO-GO.


---

## LOG-855 — Implementation package prepared (2026-12-03)

Detailed change boundaries and acceptance tests are now specified in `معماری/لجستیک/آرشیو/2026-12-02-documentation-consolidation/LOG-855_IMPLEMENTATION_PACKAGE.md`. Source reinspection confirmed Courier currently locks only target Shipment(s), while closure locks the full manifest; Recovery also locks only the triggering Shipment before Mission/Assignment. The actual Recovery Handover query joins Authorization under unqualified `FOR UPDATE`, so its lock target must be constrained explicitly. These corrections are included in the package.

Next: implement shared full-manifest scope across closure, Recovery and Courier; add already-locked closure worker; then run focused branch, revalidation, SQL-shape and populated PostgreSQL concurrency tests. No code change in this checkpoint. Physical Design Freeze NO; Implementation Authorization NO-GO.


---

## LOG-855 — Implementation merged and required CI qualified (2026-12-03)

**Disposition: IMPLEMENTED / MERGED / REQUIRED CI PASS.** PR #2 was marked ready after qualification and squash-merged to `main` as `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09`. The implementation head was `6e9e2c28c8cf5ff0cb2a1b17406bd20716a7aaf8`.

- Targeted PostgreSQL 18 lock workflow #5 / run `47088494248`: PASS, 38/38.
- Repository validation run `47088494281`: Full Suite DM-093 PASS.
- Django system check PASS; migration consistency PASS; no migration/schema change.
- Populated Recovery-vs-Courier sibling-Shipment concurrency proof PASS.
- GEO job was skipped by workflow conditions and is not counted as a GEO pass.
- `main` was verified at the squash merge commit above.

**Closed work:** LOG-855 shared full-sealed-manifest Shipment-first lock scope across Assignment closure, Recovery and Courier arrival/receipt/reconciliation; Recovery Inbox-set-first ordering across outcome branches; already-locked closure worker; explicit base-row lock targets for joined evidence queries; SQL-shape and populated PostgreSQL concurrency coverage. Do not reopen or repeat this implementation review without new contradictory evidence.

**Next work remains the LOG-856 live-evidence gate, not another LOG-855 lock-scope audit:** the LOG-855 Recovery/Assignment/Courier implementation package is closed; the separate catalog-query evidence item historically tracked under LOG-855 is still open. Obtain authorized read-only access to the relevant populated PostgreSQL 18 database; capture live catalog evidence and exact generated Orders status SQL; finish Recovery/Courier attestation A0-I and exact Orders joined-lock target analysis; then reconcile the per-writer wait-for graph. The CI #190 result on its parent commit is historical evidence and does not substitute for live catalog capture.

**Global gates unchanged:** V1 is not complete or production-ready. Physical Design Freeze = NO; Implementation Authorization = NO-GO for work that remains behind those gates. Continue implementation only for independently authorized slices whose direct safety and correctness prerequisites are satisfied.


---

## LOG-856 — Orders source call-sites identified; live SQL capture still pending (2026-12-03)

The actual Orders status writers are now located and inspected on main: VendorOrder.change_status() in orders/models.py and the authorization issue/revoke functions in orders/services.py. The CANCELLED Handover-existence query traverses FulfillmentAuthorization under unqualified select_for_update(); the SHIPPED Custody proof query joins PickupAttempt, CourierReceipt and MissionAssignment under unqualified select_for_update(). These are source-level lock-footprint findings, not generated-SQL or runtime-lock proof.

**Next:** use the existing LOG-855 catalog query pack and compile those exact call-site QuerySets against the authorized PostgreSQL 18 target in a read-only transaction. Capture server/database/role/search_path, catalog constraints/indexes/triggers/functions and emitted SQL/lock targets. Then reconcile the per-writer wait-for graph and T1–T8. No Orders code change is authorized by this source-only checkpoint.


---

## LOG-856 — Current evidence completed; wait-for graph remains next (2026-12-03)

**Completed since the earlier pending-SQL checkpoint:** local PostgreSQL 18.6/PostGIS 3.6.2 migrations and catalog inspection; actual Orders status SQL compilation and plan inspection; explicit lock-target correction in Orders; regression tests; PR #3 merge at `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`. Full Suite run `47110835411` passed on tested PR head `0e2888ac84c38e909139ba6c9f66ab50c7a282c3` (1,031 tests; GEO skipped). Workflow-policy validation `47132483380` passed on `c9e7a4e046eb9033433d96555743e09c63e9911f`.

Do not repeat LOG-855 full-manifest remediation, live local catalog capture, or Orders SQL compilation/lock-target review absent contradictory evidence. Next: consolidate per-writer wait-for graph including FK KEY SHARE, unique-index and trigger waits; close Recovery/Courier A0-I serialization; derive adversarial two-connection tests; test trigger behavior. Three non-Logistics unvalidated constraints remain with Accounts/Stores/Catalog owners. OP-18 remains unimplemented/unqualified. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work. Full evidence: `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`.


## LOG-857 — CI cost control and current lock-graph work (2026-12-03)

- CI is manual-only: no automatic push or pull_request test runs. The owner must explicitly authorize each run; the assistant first proposes the smallest named test scope. Full Suite remains deferred until the small-correction batch is complete and separately authorized.
- Three redundant automatic workflows were removed; .github/workflows/geo-tests.yml is the central guarded manual dispatcher. All remaining workflow files are workflow_dispatch-only, including branch-specific catalog/measurement and proof workflows.
- Continue the read-only per-writer wait-for graph from LOG-856/LOG-857. Prioritize Recovery A0-U/A0-M/A0-I, Courier attestation A0-U/A0-I, Recovery E2/E3 order, Handoff joined lock SQL/phase order, Mission creation PK ordering, FK KEY SHARE and unique-index waits, and the 13-scenario adversarial matrix.
- Do not repeat the completed local PostgreSQL catalog capture or Orders CANCELLED/SHIPPED SQL qualification. Do not run CI, SQL concurrency tests or Full Suite without explicit owner approval.
- No implementation or physical-design authorization is granted by this roadmap entry. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work.


## LOG-858 — تطبیق مستندات WP-01A (2026-12-05)

- **ماهیت:** فقط documentation reconciliation روی baseline `53ee352320f37653d9c60be1615a21e6f59d5a7a`. هیچ کد، schema، تست، SQL، دستور Django یا CI تغییر یا اجرا نشد.
- **تصمیم‌ها:** T12 (OWNER-APPROVED)، جهت معماری T13، قواعد Handoff replay و REVIEW_REQUIRED در Decision Log ثبت شدند. هیچ‌یک پیاده‌سازی‌شده اعلام نمی‌شود.
- **وابستگی‌های طراحی فیزیکی:** مکانیزم mutual exclusion بین Handover و Non-handover و bypass pathها؛ مسیر و audit lineage رویداد دیرهنگام T13؛ OP-18 Case/Resolution.
- **WP-02:** مسدود تا تأیید صریح مالک برای کوچک‌ترین scope دقیق تست/SQL. LOG-858 این تأیید نیست.
- **WP-03/WP-04:** همچنان gated؛ LOG-855 و LOG-856 دوباره باز نمی‌شوند.
- **گام پیشنهادی بعدی (نیازمند دستور معمار):** فقط تهیه پیشنهاد scope حداقلی WP-02 (specification)، بدون اجرا.
- **Gateها:** Physical Design Freeze = **NO**؛ Implementation Authorization = **NO-GO** برای کد/Schema gated.


## LOG-860 — WP-02-A E0 evidence و E1 source reconciliation (2026-12-05)

### E0 — نتیجهٔ واقعی PostgreSQL catalog preflight

- Workflow: `.github/workflows/wp02-e0-fk-catalog.yml`، manual-only و اجراشده روی `main` / commit `8b5a4a68ef3de087e1fef6198a364d42cc0804c7`.
- دو اجرای دستی موفق: Run `47515733463` (run #1) و Run `47515788652` (run #2). Job و همهٔ stepهای Run #2 موفق بودند.
- Run #2 از PostgreSQL `18.6` با PostGIS image `18-3.6` و دیتابیس disposable `test_pinmarket_wp02_disposable` استفاده کرد؛ preflight هویت هدف را کنترل کرد.
- دقیقاً ۱۸ migration از closure pin‌شده اعمال شد؛ نه Full Suite، نه migrationهای Catalog/Measurement/Logistics و نه دیتابیس دائمی.
- هر سه FK گزارش‌شده تک‌ستونی، `DEFERRABLE INITIALLY DEFERRED`، `VALIDATED` و `ENFORCED` بودند و مقصد واقعی مطابق انتظار بود:
  - `orders_vendororder.store_id → stores_store.id`
  - `orders_orderitem.product_id → stores_product.id`
  - `cart_cartitem.product_id → stores_product.id`
- هر سه قید `ON UPDATE NO ACTION` و `ON DELETE NO ACTION` دارند.
- Artifact: `wp02-e0-fk-catalog`، ID `15930294010`، SHA-256 `7d8a0db98ff8f09390ba4806a9625aafc00691ab5eababb7ae143fe6c95eb3a7`.
- این evidence فقط سه FK و migration closure مشخص را پوشش می‌دهد؛ catalog کامل همهٔ FKها، unique indexes، triggers/functions یا lock schedule runtime نیست.

### E1 — source-level reconciliation (read-only)

- Checkout در `orders/views.py`، Order/VendorOrder/OrderItem را در transaction نخست می‌سازد؛ VendorOrder به Store و OrderItem به Product ارجاع می‌دهد. این transaction قبل از transaction دومِ لغو سفارش‌های قبلی commit می‌شود.
- Payment در `orders/services.py::finalize_payment`، Order → VendorOrder (PK) → Store (PK) → Product (PK) را قفل می‌کند. Store سپس Product ترتیب صریح و مستندشدهٔ قفل منابع وابسته است.
- Cart persistence در `cart/cart.py::_persist`، در یک transaction اقلام قبلی را حذف و CartItemها را با ترتیب ورودی session دوباره درج می‌کند؛ قفل صریح Store/Product در این مسیر دیده نشد.
- پرداخت یک Order تازه‌ساخته‌شده پیش از commit تراکنش Checkout ممکن نیست؛ بنابراین هم‌زمانی Payment با همان Order قبل از عبور FK check در commit، از این مسیر به‌تنهایی حاصل نمی‌شود. تعارض بین تراکنش‌های مستقل روی Store/Product مشترک همچنان باید در wait-for graph ارزیابی شود.
- FKهای deferred می‌توانند بررسی ارجاع را تا انتهای تراکنش عقب بیندازند؛ E0 به‌تنهایی زمان دقیق هر trigger invocation در هر call-site یا وجود چرخهٔ انتظار را اثبات نمی‌کند.
- اصلاح طبقه‌بندی P2b: Checkout قبلی‌ها را صریحاً با `order__paid=False` فیلتر می‌کند؛ پس مسیر checkout replacement لغو سفارش پرداخت‌شده و restock چندسفارشی را اجرا نمی‌کند. restock پرداخت‌شده در `VendorOrder.change_status('cancelled')` برای همان VendorOrder و با Product PK order انجام می‌شود. callerهای مستقل آن و امکان interleaving چند VendorOrder هنوز باید جداگانه ردیابی شوند؛ فرضیهٔ قبلی «multi-order checkout cancellation» برای call-site فعلی تأیید نمی‌شود.
- نتیجهٔ E1: هیچ Deadlock یا چرخهٔ wait-for با این بررسی source-only اثبات نشده است. هیچ تست، SQL concurrency، Django command یا workflow جدیدی در E1 اجرا نشده است.

### گام بعدی

1. ادغام همین سه FK واقعی در wait-for graph به‌عنوان deferred commit-time referential checks؛ تمایز KEY SHARE مورد انتظار از lock modes اثبات‌شده در runtime حفظ شود.
2. تکمیل caller inventory برای paid VendorOrder cancellation/restock و تمام writerهای Store/Product که ممکن است در همان تراکنش row lock بگیرند.
3. فقط پس از تکمیل ماتریس نویسنده‌ها، سناریوهای دو-connection حداقلی را به‌صورت specification ارائه کن؛ اجرا نیازمند تأیید صریح جداگانه است.
4. هیچ Full Suite، CI، SQL concurrency یا schema/code change از این checkpoint مجاز نشده است.

**Gateها:** Physical Design Freeze = **NO**؛ Implementation Authorization = **NO-GO** برای کد/Schema gated.


## LOG-861 — Paid cancellation و Store/Product writer inventory (2026-12-05)

### هدف و دامنه

تکمیل بخش source-only از WP-02-A/E1 برای callerهای تغییر وضعیت VendorOrder، مسیرهای restock و نویسنده‌های Store/Product. فقط فایل‌های runtime مرتبط در Orders، Stores، Cart و command dispatch خوانده شدند؛ هیچ کد، Schema، تست، SQL یا Workflow اجرا/تغییر نشد.

### 1. Caller inventory برای VendorOrder cancellation

- `orders/views.py::vendor_order_status` تنها مسیر مشاهده‌شده برای لغو مستقیم یک VendorOrder پرداخت‌شده است. در هر درخواست فقط همان VendorOrder به `change_status('cancelled')` داده می‌شود.
- `orders/views.py` در Checkout replacement، VendorOrderهای قبلی را با `order__paid=False` و `status='pending'` فیلتر می‌کند؛ این مسیر paid restock را اجرا نمی‌کند.
- `orders/services.py::cancel_unpaid_order` ابتدا Order را قفل و در صورت paid بودن فوراً `False` برمی‌گرداند؛ فقط برای Order پرداخت‌نشده VendorOrderها را به ترتیب PK می‌خواند و لغو می‌کند. این helper در مسیر PaymentError استفاده می‌شود.
- در نتیجه، از callerهای runtime بررسی‌شده هیچ تراکنش واحدی برای لغو چند VendorOrder پرداخت‌شده و restock چندگانه پیدا نشد. عبارت قبلی P2b با عنوان «multi-order checkout cancellation» برای مسیر فعلی Checkout نادرست است و باید به رقابت‌های احتمالی روی Product در primitive تک‌مرسوله‌ای محدود شود.

### 2. Store/Product lock و write inventory

| مسیر | Store | Product | اثر بر گراف |
|---|---|---|---|
| `finalize_payment` | قفل صریح با ترتیب PK | قفل صریح با ترتیب PK پس از Store | Store → Product |
| `_fulfillment_snapshot` در صدور Authorization | Store قبلاً در زنجیره Order → VendorOrder → Store قفل شده | Productها با ترتیب PK قفل می‌شوند | Store → Product |
| paid `VendorOrder.change_status` | قفل Store ندارد | Productها با ترتیب PK قفل و stock افزایش می‌یابد | Product-only پس از Order → VendorOrder |
| `stores.views.product_edit` | عضویت خوانده می‌شود؛ Store row lock ندارد | ModelForm ذخیرهٔ Product را انجام می‌دهد؛ UPDATE دیتابیس قفل ردیف Product می‌گیرد | Product-only؛ بدون وارونگی Store/Product در source |
| `stores.views.add_product` | Product جدید با FK به Store درج می‌شود | INSERT Product | FK edge؛ deferrability این FK در E0 بررسی نشده |
| Store operational edit | Store با PK قفل می‌شود | Product دست‌کاری نمی‌شود | Store-only |
| Cart `_persist` | قفل صریح Store ندارد | قفل صریح Product ندارد؛ CartItemها درج می‌شوند | deferred CartItem→Product check؛ چرخه‌ای از این مسیر به‌تنهایی ثابت نیست |
| Store return receipt/inspection | شواهد مرجوعی ثبت می‌شوند | کد صریحاً stock را تغییر نمی‌دهد | بدون restock در Stores |
| Checkout | VendorOrder و OrderItem درج می‌شوند | Product row lock ندارد | FKهای E0 برای Store و Product در commit بررسی می‌شوند |

### 3. نتیجهٔ قفل و فرضیه‌ها

- در writerهای بررسی‌شده، مسیر صریحی که ابتدا Product را قفل کند و سپس Store را برای همان عملیات قفل کند پیدا نشد.
- Payment و fulfillment authorization ترتیب Store → Product دارند. paid cancellation و Product edit روی Product متمرکزند و Store را پس از Product قفل نمی‌کنند.
- رقابت Product بین Payment، paid cancellation و Product edit می‌تواند باعث انتظار روی همان Product شود؛ با ترتیب‌های مشاهده‌شده، این انتظار به‌تنهایی چرخهٔ wait-for ایجاد نمی‌کند.
- Cart persistence و Checkout ممکن است هنگام بررسی FKهای deferred منتظر قفل ردیف مرجع بمانند؛ مسیرهای مشاهده‌شده نشان نمی‌دهند Payment برای تکمیل خود به ردیفی نیاز داشته باشد که این تراکنش‌ها نگه داشته‌اند. این یک عدم اثبات چرخه است، نه اثبات نبود هرگونه چرخه در کل سامانه.
- E0 فقط سه FK را ثبت کرده است. FK مربوط به `stores_product.store_id → stores_store.id` در آن سه‌تایی نیست و deferrability/validation آن نباید حدس زده شود؛ باید در catalog scope تکمیلی به‌طور صریح capture شود.
- **P2:** از یک چرخهٔ Store↔Product در writerهای بررسی‌شده پشتیبانی نمی‌شود؛ به‌عنوان فرضیهٔ باز فقط تا تکمیل catalog و caller inventory سایر مسیرهای runtime نگه داشته شود.
- **P2b:** multi-order paid Checkout cancellation رد می‌شود؛ رقابت تک‌مرسوله‌ای Product-only باقی می‌ماند و با ترتیب PK فعلی، چرخه‌ای اثبات نشده است.
- **P5:** Cart persistence فقط FK-check روی Product را نشان می‌دهد و Product row lock صریح ندارد؛ فعلاً wait احتمالی است، نه deadlock path اثبات‌شده.

### گام بعدی محدود

1. E0 catalog scope تکمیلی را فقط برای FKهای مرتبط با Store/Product (به‌ویژه Product.store_id) و هر FK مرتبط دیگری که از writer inventory بیرون می‌آید، به‌صورت specification آماده کن؛ اجرا نیازمند تأیید صریح مالک است.
2. caller inventory را برای تمام تغییرات Product و Store در کل runtime (شامل هر مسیر مدیریتی یا integration خارج از فایل‌های بررسی‌شده) نهایی کن.
3. پس از آن، per-writer wait-for graph را به‌روزرسانی و فقط سناریوهای دارای دو سوی وابستگی را برای آزمایش دو اتصال پیشنهاد کن.

**Gateها:** Physical Design Freeze = **NO**؛ Implementation Authorization = **NO-GO** برای کد/Schema gated. هیچ تست، SQL concurrency، migration یا CI در LOG-861 اجرا نشده است.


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


## LOG-863 — WP-02-A E0 FK catalog extension (2026-12-06)

### Done

- Store/Product runtime writer inventory completed at source level (static search; limits in Architecture LOG-863).
- Explicit row locks, implicit write locks, FK checks and deferred commit-time checks separated in the analysis model.
- E0 report extended to all inbound and outbound FKs of `stores_store` and `stores_product` within the pinned 18-migration closure.
- Stale three-file workflow guard replaced by an application-source and migration drift guard.

### Not done

- The expanded E0 has not run; its evidence does not exist and E0 is not complete for this scope.
- FKs created after `stores.0001` are outside the closure.
- No new deadlock has been proven; no two-connection scenario is authorized.

### Next bounded steps

1. Architect decision: accept the closure-limited scope, or approve a wider pinned closure for the later Stores FKs.
2. Separate authorization for one manual E0 run.
3. Independent verification of the generated artifact before any completion claim.
4. Only then merge the verified edges into the per-writer wait-for graph.

**Gates:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO**.


## LOG-864 — Ownership-transfer lock graph and current-schema E0 plan (2026-12-06)

### Done

- Source-level lock sequence of `transfer_store_ownership`.
- Reverse-path audit across Accounts, StoreMembership services, Vendor creation, Checkout and relevant admin paths: candidates C1–C4 and open item O1.
- Separate 47-migration current-schema E0 proposal; the 18-migration E0 is unchanged.

### Open

- No candidate has runtime evidence; none is a proven deadlock.
- Global writer inventory is not complete; a sweep for joined `FOR UPDATE` locks and delete cascades across all domains is still needed.
- C2 depends on deferred-check firing order; O1 depends on within-statement lock order.

### Next bounded steps (each needs separate authorization)

1. Architect review of C1–C4 and O1, and which merit a two-connection specification.
2. Decision on implementing the current-schema E0 workflow (47 or the strict 46).
3. Execution of the extended (18) and/or current-schema E0, followed by independent artifact verification.
4. Any lock-order or locking-mechanism change only after an approved decision.

**Gates:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO**.


## LOG-865 — WP-02 specifications and current-schema E0 (2026-12-06)

### Done

- Two-connection specifications for C1, C3 and C4 (candidates, per architect disposition).
- Evidence requirements for C2 (deferred-check order) and O1 (joined row locks), both evidence-first.
- Separate manual-only current-schema E0 workflow on the decided 47-migration closure, with expanded FK and unique-index capture.

### Not done

- No workflow dispatch, test, SQL or database access.
- No deadlock is proven. Global Store/Product writer inventory is incomplete.

### Next bounded steps (each needs separate authorization)

1. Dispatch the current-schema E0 once, then verify the artifact independently.
2. Decide on the LOG-863 extended historical-closure capture.
3. Authorize implementation and execution of S.1–S.3 tests.
4. Authorize the C2 ordering probe and the O1 SQL / plan / lock observation.
5. Decide whether the `accounts_user` references outside the closure need a wider capture.

**Gates:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO**. (The latter is not lifted by the separately authorized E0 tooling.)


## LOG-867 — C1 runtime test (2026-12-06)

### Done (to the extent of the evidence)

- C1 test implemented, run once on a disposable PostgreSQL 18 / PostGIS 3.6 service, and classified **RUNTIME DEADLOCK PROVEN for the exact tested schedule** (run `47629454612`, artifact `15979535392`).

### Not done

- C2, C3, C4 and O1 have no runtime evidence. WP-02 and the global writer inventory are **not** complete.
- No remediation is designed, decided or authorized.

### Next bounded steps (each needs separate authorization)

1. Architect decision on how C1 is to be handled (a corrective design needs its own decision and authorization; none is made here).
2. Optionally, further two-connection tests (C3, C4) reusing the same harness, or the evidence-first probes for C2 and O1.
3. Re-test of C1 after any approved corrective change.

**Gates:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated changes.


## LOG-869 — بررسی معماری و تصمیم مالک درباره C1 (2026-12-06؛ ادغام‌شده در main)

**وضعیت:** بررسی معماری تکمیل و تصمیم مالک ثبت شده است. PR شمارهٔ ۴ در commit `837fcf14a9a2ec4dc59501d0292daef4de6c71a9` در شاخهٔ `main` ادغام شد.

**تصمیم قطعی مالک:** فقط قفل بازخوانی User مقصد در `transfer_store_ownership` از `FOR UPDATE` به `FOR NO KEY UPDATE` تغییر کند (Django: `select_for_update(no_key=True)`). شرط `is_active=True`، مرز تراکنش، ترتیب قفل Store/Membership، اعتبارسنجی مالکیت و رفتار Vendor `get_or_create` باید حفظ شوند.

**وضعیت پیاده‌سازی و شواهد:** تصمیم طراحی تأیید شده، اما کد هنوز تغییر نکرده و راهکار runtime-qualified نیست. current-schema E0 catalog capture برای FK و unique index مربوط به `stores_vendor.user_id` و regression دو connection برای schedule دقیق C1 اجرا نشده‌اند و هرکدام مجوز مستقل می‌خواهند.

**گام بعدی:** دریافت مجوز صریح و مستقل برای (1) E0 catalog capture محدود و (2) اصلاح/اجرای regression هدفمند C1 با capture SQL، بررسی انتظارها، موفقیت Commit هر دو تراکنش و assert وضعیت نهایی Vendor/Store/OWNER membership. تا آن زمان هیچ SQL، تست، Django یا CI اجرا نشود.

C2/C3/C4/O1 و inventory سراسری Store/Product همچنان بازند. Physical Design Freeze = **NO**؛ Implementation Authorization = **NO-GO**.

## LOG-869 — تصمیم مالک درباره C1 و مرحله بعد (2026-12-06)

**وضعیت:** تصمیم معماری `FOR NO KEY UPDATE` برای قفل User مقصد در `transfer_store_ownership` تأیید شد؛ این تأیید فقط طراحی را می‌بندد، نه اجرای کد را.

**گام بعدی:** پیش از هر اجرا، دامنه دقیق دو فعالیت مستقل برای تأیید مالک ارائه شود: (1) current-schema E0 catalog capture برای FK و unique index مربوط به `stores_vendor.user_id`؛ (2) اصلاح و اجرای regression هدفمند C1 با همان دو connection و همان schedule، capture SQL و assertهای commit و final state. تا دریافت مجوز، هیچ SQL، تست، Django یا CI اجرا نشود.

C2/C3/C4/O1 و inventory سراسری Store/Product همچنان بازند. Physical Design Freeze = **NO**؛ Implementation Authorization = **NO-GO**.


## LOG-870 — Initial preflight snapshot (historical; superseded)

This was the initial read-only checkpoint before the Product Owner's subsequent explicit authorization of the narrow C1 production edit. Its earlier statements that implementation authorization was still pending and that no code changes had been made are historical only. The authoritative current state is recorded in the following LOG-870 implementation/validation-preparation section and the linked LOG-870 report.

## LOG-870 — C1 implementation and E0/C1 validation preparation (2026-12-06)

The Product Owner subsequently authorized the single production edit already approved in LOG-869: the target User re-read in `stores.services.transfer_store_ownership` now uses `select_for_update(no_key=True)`, preserving `is_active=True` and all surrounding transaction/lock/ownership/Vendor behavior. At the time this preparation note was written, the edit was still on the LOG-870 PR branch; PR #5 was subsequently merged to `main` at `392ca9679dadb7e3886d7124aa1c830dcb6037e5` (see the post-merge checkpoint below).

The LOG-867 two-connection test has been converted into a positive regression for the same schedule. It requires the emitted `FOR NO KEY UPDATE` SQL, both transaction commits, no `40P01`/`55P03`/`57014`, one Vendor for N, both Stores referencing that Vendor, exactly one active OWNER membership for N on each Store, the old OWNER membership retained inactive, and seven weekly-hours rows for the newly registered Store. The server-log classifier fails closed on missing evidence or any deadlock marker.

E0 report capture is now limited to the Vendor-to-User FK and the immediate unique index on `stores_vendor(user_id)`. The baseline guard excludes test-only Python files but continues to guard production source and migrations. It also permits exactly the single authorized `stores/services.py` lock-strength line change and verifies the complete changed-line set; any other production change still fails. The pinned 47-migration disposable schema is retained only as the provisioning context.

At the time this preparation note was written, neither E0 nor C1 had run and PR #5 had not yet merged. This paragraph is historical; PR #5 is now merged. The runtime-validation statement remains current: neither E0 nor C1 has run after these changes, and no SQL, Django command, test, or Actions run is claimed. Do not treat source preparation as runtime validation. Exact change list and next execution sequence: `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.

C2/C3/C4/O1 remain open; global Store/Product writer inventory incomplete; Physical Design Freeze = NO; global Implementation Authorization remains NO-GO outside this specifically authorized C1 slice.


## LOG-870 — Post-merge checkpoint (2026-12-06)

- PR #5 (`LOG-870: implement approved C1 lock fix and narrow E0/C1 validation`) با روش Merge Commit ادغام شد: `392ca9679dadb7e3886d7124aa1c830dcb6037e5`.
- `main` پس از بررسی GitHub روی همین SHA قرار دارد؛ PR #5 بسته و merged است.
- C1 production edit فقط target User re-read در `stores.services.transfer_store_ownership` را به `select_for_update(no_key=True)` تغییر داده است؛ predicate فعال‌بودن، مرز تراکنش، ترتیب قفل Store/Membership، اعتبارسنجی مالکیت و Vendor `get_or_create` حفظ شده‌اند.
- E0 report/guard و C1 regression/classifier محدود به scope مجاز نیز merge شده‌اند.
- **اعتبارسنجی runtime هنوز انجام نشده است:** E0 workflow و C1 focused workflow اجرا نشده‌اند؛ هیچ SQL، Django command، migration، test یا Actions run پس از این تغییرات انجام نشده است. بنابراین C1 هنوز runtime-qualified نیست و E0 catalog evidence جدید در دست نیست.
- گام بعدی: dispatch هر دو workflow دستی، دقیقاً یک‌بار و فقط روی همین main SHA، سپس بررسی run ID، job logs و artifacts. ابزار متصل فعلی `workflow_dispatch` را ارائه نمی‌کند؛ اجرای Cloud لازم است. Full Suite و CI نامرتبط اجرا نشود.
- C2/C3/C4/O1 و global Store/Product writer inventory همچنان باز؛ Physical Design Freeze = **NO**؛ global Implementation Authorization = **NO-GO** خارج از برش محدود C1.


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

### Next bounded steps (each needs separate authorization)

1. Correct the E0 report-script quoting and dispatch E0 once.
2. After E0 passes, decide on closing LOG-870 and the next gate.

## LOG-870 — E0 report correction and validation status (2026-12-06)

### Completed

- Inspected failed E0 run `47668662236` and job `146142406654`: baseline guard, PostgreSQL 18.6 preflight, and all 47 pinned migrations passed; the report step failed while parsing a JSON literal in the SQL passed through Bash.
- Corrected the three FK/index JSONB array comparisons in `.github/scripts/wp02_e0_current_schema_report.sh` to use `jsonb_build_array(...)`. Commit: `8f18659252c2fa7880ae6aeb51b816f1d6fc808b`.
- Updated the LOG-870 blocker report and decision/roadmap status to distinguish the failed historical E0 attempt from the pending corrected validation.
- Preserved C1 run `47668831836` as passed for its exact schedule; no C1 rerun is authorized.

### Pending

- Exactly one manual run of `.github/workflows/wp02-e0-current-schema-fk-catalog.yml` on `main` at the corrected script commit (or documentation-only descendant).
- Independent verification of that run's exact commit, migration manifest, JSON report, FK attributes, unique-index attributes, and artifact.

### Execution boundary

The connected GitHub integration does not expose `workflow_dispatch`; no corrected E0 run has been started from this session. The previous E0 run must not be retried because it would execute the old script. Do not dispatch C1 again, run C1/C3/C4 tests, or run Full Suite. If the one authorized corrected E0 attempt has already been started manually, inspect that run rather than dispatching another.

**Gates:** E0 = **SCRIPT CORRECTED / RUNTIME EVIDENCE PENDING**. C1 = **PASSED FOR EXACT SCHEDULE**. Physical Design Freeze = **NO**. Global Implementation Authorization = **NO-GO** outside the narrow approved C1 slice.


## LOG-870 — corrected E0 runtime evidence (2026-12-06)

**Result: PASS for the exact authorized E0 scope.** Workflow run [47670969718](https://github.com/reza-7367/LOGISTICS/actions/runs/47670969718), attempt 1, was manually dispatched on `main` at commit `14ae0899ccdef18480813affb5ca3462b85aac26`. Job `146149744885` completed successfully; all workflow steps passed, including baseline-drift guard, PostgreSQL preflight, pinned migration application, report generation, and artifact upload.

**Artifact:** [`wp02-e0-current-schema-fk-catalog`](https://github.com/reza-7367/LOGISTICS/actions/runs/47670969718#artifacts) — artifact ID `15996627652`, 4,090 bytes, SHA-256 `36d6603f0ac90601653d9ce54fc51e98dc59a0920ebcc2bb2ffb4bb79a365fc0`. The downloaded ZIP was inspected directly; its `run-context.txt` identifies the same commit/run and `postgis/postgis:18-3.6` image.

**Provisioning evidence:** `pinned-manifest.json` and `migrate.log` agree on exactly 47 migrations, with Django 6.1.3 reporting “Applied exactly 47 migrations”. PostgreSQL reports version 18.6; PostGIS extension version is 3.6.4.

**FK evidence (only authorized relationship):** exactly one matching FK, `stores_vendor.user_id → accounts_user.id`, constraint `stores_vendor_user_id_fcfb54cc_fk_accounts_user_id`; one referencing and referenced column; `convalidated=true`, `conenforced=true`, `condeferrable=true`, `condeferred=true`, MATCH SIMPLE, and NO ACTION for update/delete. Definition: `FOREIGN KEY (user_id) REFERENCES accounts_user(id) DEFERRABLE INITIALLY DEFERRED`.

**Unique-index evidence (only authorized index):** `stores_vendor_user_id_key`, unique B-tree on `stores_vendor(user_id)`; one key column, no included columns, no predicate; `indisvalid=true`, `indisready=true`, `indislive=true`, `indimmediate=true`, not primary/exclusion, NULLS DISTINCT; backing constraint is validated, enforced, non-deferrable UNIQUE(user_id).

**Scope boundary:** this qualifies only the Vendor-to-User FK and Vendor.user_id unique index in the pinned disposable current-schema database. It does not capture Product.store_id, other FK/index relations, or prove the global Store/Product lock graph. C1 remains passed only for its exact tested schedule. C2, C3, C4 and O1 remain open; global writer inventory remains incomplete. Physical Design Freeze remains **NO** and global Implementation Authorization remains **NO-GO** outside the approved C1 slice. No additional tests or workflows were run.


## LOG-870 — closure of bounded C1/E0 validation package (2026-12-06)

**Disposition: CLOSED for its explicitly bounded scope.** The approved C1 production edit is merged and its exact positive two-connection regression passed (run `47668831836`). The authorized E0 current-schema catalog capture passed once (run `47670969718`, job `146149744885`, artifact `15996627652`) and independently verified the single Vendor-to-User FK and immediate unique index on `stores_vendor(user_id)` after exactly 47 pinned migrations on PostgreSQL 18.6 / PostGIS 3.6.4. The earlier failed E0 run `47668662236` is retained as historical evidence and is superseded by the corrected successful run; it was not retried.

**Closure boundary:** this closes only the LOG-870 C1 implementation plus its exact-schedule regression and the E0 catalog evidence task. It does not close WP-02, the global Store/Product writer inventory, C2/C3/C4/O1, Recovery/Courier A0-I, Handoff, deterministic Mission Shipment lock ordering, or OP-18. Physical Design Freeze = **NO**. Global Implementation Authorization = **NO-GO** outside the approved C1 slice.

**Next bounded stage:** conduct a read-only architect reconciliation of C2/C3/C4/O1: identify each candidate's exact source writer/call-site, relevant PostgreSQL FK/unique-index/join-induced lock edges, whether existing evidence already resolves it, and the minimum evidence needed. Do not run probes, tests, SQL, migrations, or CI in that audit. Present a separate owner authorization request before any execution.


## LOG-871 — گام بعدی پس از تطبیق C2/C3/C4/O1

- [x] بازبینی read-only source/call-siteهای Checkout، StoreAdmin deletion، UserAdmin deletion، membership services و Store edit-request review روی HEAD `b6e8b4312e01eb409c295f2c9f80cce219ed5b34`.
- [x] تفکیک C2/O1 به evidence-first و C3/C4 به candidateهای دو‌تراکنشی با preconditionهای صریح.
- [ ] تکمیل current-schema FK + RI-trigger catalog فقط پس از مجوز صریح مالک.
- [ ] اجرای C3/C4 فقط پس از مجوز جداگانه و با fixtureهای محدود LOG-865.
- [ ] ثبت SQL/EXPLAIN/lock-order برای O1 و deferred-check ordering برای C2، فقط با مجوز.
- [ ] تکمیل inventory مسیرهای indirect شامل signals، management commands و integrations؛ تا آن زمان WP-02 و global writer inventory بسته نیستند.

**هیچ تست، SQL، Django command یا CI در LOG-871 اجرا نشد.** Physical Design Freeze = **NO**؛ Global Implementation Authorization = **NO-GO** خارج از برش محدود C1.


## LOG-872 — Bounded evidence package design (2026-12-06)

- [x] Define exact FK and RI-trigger capture scope for C2/C3/C4; reuse LOG-870 E0 evidence without changing it.
- [x] Define separate O1 generated-SQL/EXPLAIN evidence requirements.
- [ ] Obtain explicit approval to create the separate manual-only E1 workflow/script/artifact.
- [ ] After E1 approval, create and review the evidence tooling; no automatic trigger, no production/shared DB, and no modification of E0.
- [ ] Obtain separate authorization for C2 A4 runtime lock observation.
- [ ] Obtain separate authorization for C3 S.2 and C4 S.3 two-connection tests.
- [ ] Review O1 SQL/plan before deciding whether A5 runtime lock probes are justified.

LOG-872 is a documentation/specification checkpoint only. No SQL, Django command, test, workflow or CI was run. C2/C3/C4/O1 remain open; global writer inventory remains incomplete; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside C1. See `LOG-872_BOUNDED_FK_TRIGGER_AND_O1_EVIDENCE_PLAN.md`.


## LOG-873 — E1 tooling merge and next action (2026-12-06)

- [x] Review PR #7 against LOG-872 scope and confirm the exact four-file change set.
- [x] Obtain Product Owner approval for merge.
- [x] Merge PR #7 to `main` at `86295b4ba1a26dc110360b22ce7aef9f354575b2`.
- [x] Dispatch the manual-only E1 workflow exactly once from `main` (run `47700284161`, head `c38626e9f8088256aa2e44579e323429fb88370f`).
- [x] Inspect the E1 evidence (via job log; artifact `16008453643` zip not downloadable from Cloud): five FK/RI-trigger captures, O1 SQL/EXPLAIN, 47-migration manifest, SHA-256 manifest.
- [x] Reconcile actual output against LOG-872 acceptance criteria (14/14 checks passed) and update implementation status.
- [ ] Keep A4, A5 lock probes, C3 S.2, C4 S.3 and Full Suite gated by separate explicit authorization.

**Disposition at merge time (historical):** E1 tooling was implemented and merged with runtime evidence pending. **Update 2026-12-07:** E1 executed once (run `47700284161`, job `146242530578`, success) and its bounded acceptance evidence is verified from the job log; see the E1 result section at the end of this document. Do not dispatch E1 a second time. C2/C3/C4/O1 remain open; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices. Detailed record: [LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md).


## LOG-873 — E1 execution result (2026-12-07)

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

### Next bounded steps (each needs separate owner authorization)

1. Architect review of the E1 evidence and decision on A4 (C2), A5 (O1), S.2 (C3) and S.3 (C4) runtime protocols.
2. Optional: owner downloads the artifact to complete the file-level SHA-256 comparison.


## LOG-874 — پیشنهاد گام بعد پس از E1 (2026-12-07؛ هنوز مجوز اجرا صادر نشده)

**پیشنهاد معماری:** ابتدا O1/A5 را به‌صورت یک مشاهدهٔ محدود lock-footprint روی دیتابیس disposable بررسی کنیم. Artifact واقعی نشان می‌دهد SQL مربوط به `review_store_edit_request` سه جدول `stores_storeeditrequest`، `stores_store` و `accounts_user` را join می‌کند و `FOR UPDATE` فاقد `OF` است؛ بنابراین هر سه رابطه در lock scope هستند. بااین‌حال SQL و EXPLAIN ترتیب اخذ row lock را ثابت نمی‌کنند. A5 باید با دو اتصال مستقل و probeهای کنترل‌شده مشخص کند آیا review درحالی‌که منتظر Store است، قبلاً User ارسال‌کننده را قفل کرده است یا نه. تا پیش از این مشاهده، تغییر به `of=(\"self\",)` یا تغییر ترتیب قفل توصیه/اجرا نمی‌شود.

**ترتیب پیشنهادی پس از O1/A5:**
1. C3/S.2 — آزمون دو‌تراکنشی StoreAdmin deletion در برابر membership service؛ با تأکید بر اینکه FK دیتابیس NO ACTION است و حذف CASCADE توسط Django Collector انجام می‌شود.
2. C4/S.3 — آزمون UserAdmin deletion در برابر ownership transfer، فقط با fixture محدود Vendor بدون Store/Membership و بدون PROTECT dependant.
3. C2/A4 — مشاهدهٔ deferred FK/User-lock در Checkout در برابر membership service، فقط پس از تکمیل پروتکل مستقل.

این ترتیب یک پیشنهاد برای طراحی مرحله است، نه مجوز اجرا. A5، S.2، S.3 و A4 هرکدام به تأیید صریح جداگانه نیاز دارند. هیچ Full Suite یا Workflow اضافی مجاز نیست. جزئیات E1 و محدودیت‌ها: [LOG-873 execution record](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md) §§5–6.

## LOG-874 — O1/A5 protocol prepared (2026-12-07; execution not authorized)

The Product Owner approved prioritizing O1/A5 and preparing its protocol. Current main source was rechecked: `stores.review_services.review_store_edit_request` still uses the joined `select_for_update().select_related("store", "submitted_by")` query, followed by a separate Store lock. LOG-873/E1 already captured its unqualified joined `FOR UPDATE`; no SQL/EXPLAIN recapture is needed.

The exact two-session protocol is recorded in [LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md](LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md). It contains two reciprocal holder/review-query observations on a disposable PostgreSQL 18.6 database: (A) hold Store S and NOWAIT-probe User N while the review query is blocked; (B) hold User N and NOWAIT-probe Store S while the review query is blocked. The protocol specifies fixture isolation, backend/blocker verification, savepoint handling for SQLSTATE 55P03, bounded cleanup, evidence artifacts and interpretation limits.

**Authorization boundary:** this approval covers protocol preparation and documentation only. Cloud must next prepare the harness/commands and provisioning/cleanup proposal for review. It must not execute either schedule, run SQL/Django/tests, dispatch Actions, or modify the ORM query until the Product Owner gives a separate explicit authorization for the exact A5 run. No `of=("self",)` change is authorized. A4, S.2, S.3 and Full Suite remain separately gated. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside previously approved narrow slices.

## LOG-874 — A5 proposal reviewed; implementation permission pending (2026-12-07)

Cloud's full proposal is archived at [LOG-874_A5_EXECUTION_PROPOSAL.md](LOG-874_A5_EXECUTION_PROPOSAL.md), and the architecture review is recorded at [LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md](LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md). The baseline was independently rechecked: main HEAD at review start was `d7a1a4acf35f7a7dbe0fa835bf13e72e38a2d90a`, and `stores/review_services.py` still had blob `0377c683baad74ccb93b12a04d2359879dda1938`.

The two-session reciprocal NOWAIT design is acceptable in principle. Required corrections are recorded in the review: do not require a visible granted tuple-lock row in `pg_locks` (PostgreSQL normally does not expose row-level locks there); use exact `pg_blocking_pids` plus the controlled H-held target row lock as primary blocker proof. Capture the runtime SQL hash once per schedule and one non-ANALYZE EXPLAIN per schedule as plan-only evidence; do not rerun E1 catalog evidence or infer lock order from EXPLAIN. `pgrowlocks` remains disabled; no automatic rerun after failure/INCONCLUSIVE.

**Next gate:** owner approval is pending for (a) implementing the four additive A5 harness/workflow files on a branch and opening a PR, after the required corrections are incorporated. PR merge (b) and one-time dispatch (c) are deliberately not pre-authorized; each requires review of the actual diff/final workflow and separate explicit owner approval. No A5 execution, SQL, Django command, test or workflow dispatch is authorized now. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO**.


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

### Next bounded steps (each needs separate owner authorization)

1. Owner/architect review of PR #8 diff (workflow permissions, service configuration, timeouts, cleanup, artifact handling).
2. Explicit merge authorization (not granted).
3. After merge: explicit authorization naming the workflow and a single dispatch (not granted).


## LOG-874 — PR #8 review gate (2026-12-07)

Static architecture/code review of PR #8 at branch head `3f8aea1a77556e37bbaf11859c681825874ff4bc` is complete for the four implementation files and relevant protocol/model contracts. The design is acceptable in principle, but the implementation is **NOT READY FOR MERGE APPROVAL** because the R rollback flag is inferred from thread termination rather than verified transaction rollback/idle state. The harness also needs to require the R query-start event and preserve/assert R's transaction isolation in the evidence.

**Next bounded step:** Cloud makes only these harness/evidence corrections on `cloud/log-874-a5-lock-footprint`, updates the review and status records, and returns the new PR diff for static re-review. No SQL, test, Django command, harness execution, workflow dispatch or merge is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO**.


## LOG-874 — PR #8 audit corrections implemented; re-review pending (2026-12-07)

**Corrections made on PR #8's branch** (implementation correction commit `a7bf6d976dca4ed6cf24071a180f247db4cfc049`, on top of audit head `1227ae2f09a26708d40757bcf4f43c4c1849d7bc`; files: `.github/scripts/wp02_o1_a5_harness.py` and `.github/scripts/wp02_o1_a5_run.sh` only):

- **P1 — R rollback is now evidenced.** *Before:* `r_rolled_back` was `thread ended AND local commit flag false`, so it did not prove that R left `atomic()` or that PostgreSQL rolled back. *After:* `r_rolled_back` is true only if all hold: R's thread finished; no commit was attempted (R's connection `commit` is replaced by a guard that records and raises, so a commit cannot silently succeed); R's `atomic()` block exited and Django reports `in_atomic_block == False`; R's PostgreSQL connection is `IDLE` after the block (captured on every path before the connection is closed); and the server reports R's transaction id as `aborted` (`pg_xact_status`, queried from H after R has ended). H's rollback is likewise true only when H's transaction is `IDLE` afterwards. Exception, timeout and termination paths leave the flags false unless the same evidence exists. If either rollback cannot be proven, a conclusive observation-time result is **withheld and the schedule is reported INCONCLUSIVE** (the withheld value is kept as `pre_cleanup_classification`, never used for acceptance). The run script's summary acceptance now checks the new evidence (server status `aborted`, idle states, no commit attempt).
- **P2 — query start.** The result of `query_started.wait()` is a required check; a missing signal within the 10 s deadline is INCONCLUSIVE with the reason recorded.
- **P2 — isolation.** R's isolation (read from R's own session, with application_name and the timeouts) and H's isolation are recorded in `result.json` (`r_session`, `h_session`) and asserted equal to `read committed`; the summary acceptance requires both.

No application code, ORM, model, migration or schema changed; E0 and E1 untouched; the queryset and `of=` usage unchanged.

**Static evidence examined (and only this):** Python `py_compile` of the harness, `bash -n` of the run script, and a jq evaluation of the summary logic on synthetic JSON — the positive case passes (20 checks), and cases with `server_xact_status = committed` or `r_commit_attempted = true` fail as intended. The harness code paths were read line by line against Django's `atomic()` exit semantics and psycopg 3 transaction-status API. **No SQL, Django command, test, harness run, workflow dispatch or workflow run occurred; nothing was executed against PostgreSQL.** The corrected harness has never run against Django/PostgreSQL.

**Status: P1/P2 CORRECTIONS IMPLEMENTED ON BRANCH / PR #8 OPEN / NOT MERGED / NOT DISPATCHED / RE-REVIEW REQUIRED.** Merge authorization: NOT GRANTED. Dispatch authorization: NOT GRANTED. O1/A5 remains OPEN. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices; A4/S.2/S.3/Full Suite not authorized.

### Next bounded steps (each needs separate owner authorization)

1. Architecture re-review of the corrected PR #8 diff.
2. Explicit merge authorization (not granted); then explicit one-time dispatch authorization (not granted).


## LOG-874 — PR #8 re-review gate: timeout and template cleanup (2026-12-07)

At branch head `ab64e984d42d1254e9befd33c7b552b3469d390b`, the earlier rollback-evidence P1 and query-start/isolation P2 findings are addressed by static review. Two P2 findings remain before merge approval: (1) outer `timeout --kill-after=10` is shorter than the harness's possible two-join teardown budget (~20 seconds plus overhead), so SIGKILL can pre-empt graceful evidence capture; (2) final jq acceptance records but does not require `template_dropped=true`.

**Next bounded step:** Cloud adjusts the timeout grace period to exceed the internal teardown bound with margin and adds a required template-drop acceptance check. Update the review/status/handoff/protocol/index records, then return the revised diff. No SQL, Django command, test, harness execution, workflow dispatch or merge is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO**.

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


## LOG-874 — A5 gate update (2026-12-08)

**Current gate: BLOCKED — harness recorder defect; no observation result.** The one authorized A5 run `47915191867` ended with both schedules INCONCLUSIVE/MISSING because `Recorder.event()` receives duplicate `name` arguments while recording rollback checks. Artifact integrity was verified, and disposable DB cleanup is recorded, but no lock-footprint or rollback evidence is admissible. Next bounded step: propose/review a recorder-only code correction; then obtain separate owner authorization before any new A5 dispatch. Do not rerun under the consumed one-time authorization. O1/A5 remains OPEN; Physical Design Freeze = **NO**. Full details: [LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md](LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md).

### LOG-875 — A5 Recorder correction (2026-12-08)

Cause of the earlier A5 failure (run `47915191867`): `Recorder.check()` called `self.event("check", name=name, passed=...)`, but `Recorder.event` was declared `event(self, name, **detail)`, so the keyword `name` collided with the positional parameter and raised `TypeError: Recorder.event() got multiple values for argument 'name'`. Change (`.github/scripts/wp02_o1_a5_harness.py` only, branch `cloud/log-875-a5-recorder-fix`, commit `9b458ff45c9f1f79f8608ce46ce47a3046e534fd`, base `main` `a50373243f069ee0e996caf912fc55227040c059`): the parameter is renamed `event_type`; the JSON timeline field remains `event`. All 15 `event` call sites (14 `rec.event(...)` plus the one in `check`) pass the event type positionally and their detail keywords are unchanged; the `check` call (detail key `name`) is now valid. Call-site review found no other collision (no call passes `event_type`, `self`, `ts` or `event`; the `**identity` keys do not collide). No other harness behavior changed: lock protocol, timeout, teardown and fail-closed logic, ORM/query/SQL/fixture/model/migration/schema, E0 and E1 are untouched. Validation: `python -m py_compile` syntax check only (passed) — this is not runtime correctness evidence; runtime validation has NOT been performed. The earlier A5 run remains invalid and INCONCLUSIVE/MISSING and is not evidence for or against the lock hypothesis. A new run needs separate owner authorization; none is granted. No workflow, test, SQL, Django command or A5 run was executed; main and PR #6 untouched. At the time this correction record was prepared, no PR had yet been created for this branch. PR #9 was subsequently opened for review.


## LOG-877 — PR #9 merged; A5 execution remains separately gated (2026-12-08)

PR #9, containing the narrowly scoped A5 Recorder keyword-collision correction and its documentation updates, was merged into `main` using a merge commit. Merge commit / current `main` checkpoint at merge: `05ea391dfdee3266ab62b6e6ff9bbe64e6acec41`.

This completes the authorized code-correction-and-merge slice only. It does not provide runtime evidence or change the O1 lock-design disposition. A5 run `47915191867` remains INCONCLUSIVE/MISSING; no A5 dispatch/rerun, tests, SQL, Django command or workflow execution occurred for this merge. Any new A5 attempt requires separate explicit Product Owner authorization. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside approved narrow slices.


## LOG-878 — Post-merge static audit disposition (2026-12-08)

Static inspection of the merged Recorder correction and the surrounding A5 evidence path found no blocking defect. All 15 event call sites were checked; current details do not collide with the reserved `event`/`ts` envelope keys. The worker rollback evidence, timeout/completion-marker gate, fail-closed classification downgrade, cleanup checks and final acceptance conditions remain consistent by source inspection. A low-priority future hardening note is recorded: reject reserved event-envelope keys in `detail` or ensure the envelope fields cannot be overwritten.

No runtime validation, test, SQL, Django command, workflow execution or A5 dispatch was performed. The prior run `47915191867` remains INCONCLUSIVE/MISSING. O1/A5 remains OPEN; a new run requires separate explicit Product Owner authorization. Physical Design Freeze = **NO**.


### LOG-879 — O1/A5 next step (2026-12-08)

The Product Owner has granted explicit authorization for one new A5 runtime attempt on the corrected `main`, followed by artifact review. The exact workflow is `.github/workflows/wp02-o1-a5-lock-footprint.yml`; its scope remains the two bounded joined-row-lock footprint schedules on disposable PostgreSQL databases. The current GitHub integration available in this session lacks a workflow-dispatch operation, so no run was started. Do not rerun historical run `47915191867`, which used the faulty Recorder revision. Authorization is **GRANTED / NOT YET EXERCISED**; O1/A5 remains OPEN and Physical Design Freeze remains **NO**. Next step: dispatch this workflow once using an authorized GitHub Actions interface and audit the resulting artifact. A4, S.2, S.3 and Full Suite remain outside this authorization.


### LOG-880 — A5 runtime result and next gate (2026-12-08)

Run [48002865210](https://github.com/reza-7367/LOGISTICS/actions/runs/48002865210), attempt 1, ran the exact manual A5 workflow on `main` at `0a9adcc2978a71993b2546222d8fb5b064f2b993`. Both schedules are **INCONCLUSIVE**. In each, `pg_blocking_pids(R)` correctly returned exactly H, but the subsequent `pg_stat_activity` snapshot did not include R. Static correlation identifies the cause: H had already queried `pg_stat_activity` earlier in its still-open transaction, before R existed; PostgreSQL 18 retains the current-activity snapshot for the transaction until `pg_stat_clear_snapshot()` is called. The narrow candidate correction is to clear that snapshot immediately before the activity observation, preserving the two-session invariant. Official reference: https://www.postgresql.org/docs/18/monitoring-stats.html.

The artifact (ID `16141689855`) confirms both rollback proofs, no R commit, zero residual backends, both disposable DBs dropped, and `template_dropped=true`. Pre-captured SQL hashes match E1; execution hash and NOWAIT probe were not reached/recorded. No deadlock/40P01 was recorded. This run does not qualify the lock footprint or establish a deadlock result. O1/A5 remains OPEN; Physical Design Freeze = **NO**. The one-run authorization is consumed; do not change code or dispatch another A5 run without a separate owner authorization. No production code/schema, ORM, migration or other workflow changed.


## LOG-880 — snapshot correction implementation (2026-12-08)

The owner authorized a narrow correction after run `48002865210` showed both A5 schedules INCONCLUSIVE because H reused a stale `pg_stat_activity` snapshot. The harness now calls `pg_stat_clear_snapshot()` immediately before the activity query in `snapshot()`. This clears H's transaction-local activity snapshot so the observation can see R; it does not alter the lock protocol or application behavior. The change is on `cloud/log-880-clear-pg-stat-snapshot`, commit `5c99d3c4700054c25afc625ada9e05bdbb4196f9`; supporting audit: `LOG-880_PG_STAT_ACTIVITY_SNAPSHOT_CORRECTION.md`.

The correction is merged by PR #10 / Merge Commit `6e9e5b7d5a3ab7fa8b4923cb978f6183c38e49d8`. It remains unvalidated at runtime and makes no lock-design decision. One corrected manual A5 dispatch is owner-authorized; however, the available GitHub integration exposes no workflow-dispatch action. The run and artifact must be independently audited when dispatched through an authorized GitHub Actions interface. Until a conclusive corrected run passes acceptance, O1/A5 remains OPEN and Physical Design Freeze = **NO**. A4, S.2, S.3, Full Suite, unrelated workflows and production changes remain outside scope.

## LOG-881 — A5 runtime result and next step (2026-12-08)

**A5 protocol: CLOSED for its bounded acceptance scope.** The corrected workflow run `48053725462` passed; artifact `16164666637` was independently downloaded, its ZIP digest matched GitHub's API digest, and all 29 internal file checksums passed. Both reciprocal schedules were conclusive (A = NOT_OBSERVED; B = OBSERVED), each with 36/36 checks; the overall summary passed 23/23 checks. The exact E1 SQL hash matched in both schedules. PostgreSQL 18.6 / PostGIS 3.6.4 / Django 6.1.3; 47 pinned migrations; READ COMMITTED sessions; rollback/abort and database cleanup proven; no deadlock recorded.

**Bounded finding:** the review query held Store S before submitter User N in the exact observed execution. Do not generalize this to every query plan, row set or writer. Do not change the ORM query based on EXPLAIN or this bounded experiment alone.

**Next step:** perform a read-only architecture reconciliation of the A5 Store-before-User result against the exact lock acquisition behavior of relevant writers and known plan variability. Record whether any additional bounded evidence is materially necessary before preparing a separate owner decision. No A4, S.2, S.3, Full Suite, unrelated workflow, production action or application change is included. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside approved narrow slices. Full result: [LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md](LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md).


## LOG-882 — O1 source reconciliation and next evidence gate (2026-12-08)

Read-only source review against main HEAD `5b3e31da08789b386e96f0aa13df71c2a16a54df` reconciled the LOG-881 A5 Store-before-User observation with named Store writers. Store edit-request submission, membership add/reactivation and ownership transfer use Store-first explicit prefixes. Checkout's first atomic block inserts optional UserAddress and Order rows referencing User before VendorOrder rows referencing Store. E1 confirms the relevant User and Store FKs are DEFERRABLE INITIALLY DEFERRED, but trigger firing/lock acquisition order remains unknown. Checkout is therefore a conditional reverse-edge candidate, not a proven wait edge or deadlock.

**Current gate:** A5 CLOSED for exact protocol/query/fixture/plan; O1 OPEN; C2 Checkout deferred-FK ordering OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices.

**Next bounded step:** use the existing LOG-865 A4 ordering observation on a disposable database, with and without saved-address insertion, only after separate explicit Product Owner authorization. Do not modify the O1 ORM query or claim universal lock order from A5. No A4, tests, SQL, Django command, workflow, production action or application change was executed in LOG-882. Full audit: [LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md](LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md).


## LOG-883 — A4 authorization and harness preparation (2026-12-08)

Owner authorization is granted for exactly two real Checkout variants: with and without the optional saved-address insert. A manual-only workflow and harness have been prepared on `cloud/log-883-a4-checkout-observation`. The harness uses the existing E1 pinned 47-migration provisioner and job-local PostgreSQL 18/PostGIS, rechecks the three C2 deferred FKs, runs the actual Checkout view, observes the COMMIT wait behind a Store holder, and probes the same buyer User using `FOR UPDATE NOWAIT`.

**Status:** AUTHORIZED / PREPARED / NOT EXECUTED. No PR merge, Python syntax check, Django command, SQL experiment, test or workflow dispatch has occurred. The GitHub integration in this session has no `workflow_dispatch` action. The next step is PR review/merge, followed by one manual dispatch on `main` and independent artifact verification. A5 remains closed only for its exact scope; O1/C2 remain open; no ORM change or deadlock test is authorized by this preparation. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. Full preparation record: [LOG-883_A4_EXECUTION_HARNESS.md](LOG-883_A4_EXECUTION_HARNESS.md).


## LOG-884 — A4 harness correction after first runtime attempt (2026-12-08)

The first owner-authorized A4 run is [GitHub Actions run 48061551859](https://github.com/reza-7367/LOGISTICS/actions/runs/48061551859), on `main` commit `707f6bdf6abb34e7785e5fc1da5791f12378159b`. The disposable PostgreSQL 18.6/PostGIS 3.6.4 service, pinned 47-migration provisioner, current-schema FK preflight and artifact upload completed. Both cases stopped before the real Checkout request: Django test-client `force_login` attempted to use the database-backed session table, but `django_session` is intentionally absent because the E1/A4 provisioner applies exactly the pinned 47-migration manifest and bypasses post-migrate handlers. Consequently `wait_observed=false`, `user_probe=null`, and neither case reached the intended COMMIT wait. This is a harness setup failure, not evidence about Checkout's lock order or application correctness.

A secondary report-finalization defect assumed `user_probe` was a dictionary even when the case ended before the probe. The LOG-884 harness-only correction therefore (1) selects Django's signed-cookie session backend inside the disposable observation process, so test-client login/cart state requires no additional database table and the pinned migration manifest/hash remains unchanged, and (2) treats absent probe results as `None` safely in both per-case acceptance and aggregate reporting. No application model, ORM, migration, production setting, schema, or lock behavior is changed.

**Evidence boundary:** run 48061551859 is FAILED / INCONCLUSIVE for both A4 cases; no User/Store acquisition-order result was obtained and no deadlock was reproduced or ruled out. Its artifact's catalog metadata remains evidence only for the exact three deferred FK declarations; it does not prove trigger execution order. The corrected harness is prepared on `cloud/log-884-a4-harness-session-fix`; it must be reviewed, merged, and manually dispatched once on `main`. The available GitHub connection has no workflow-dispatch operation, so the owner must start that manual run through GitHub Actions after merge. The rerun must retain the exact 47-migration manifest and produce a fresh independently audited artifact.

**Disposition:** O1/C2 remain OPEN / EVIDENCE-FIRST. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside separately authorized narrow slices. No reciprocal deadlock test, Full Suite, production action, or broad application change is authorized by this harness correction.


## LOG-885 — A4 cart-session persistence correction (2026-12-08)

The second A4 run is [GitHub Actions run 48117888919](https://github.com/reza-7367/LOGISTICS/actions/runs/48117888919), on merge commit `39a43c464f48bdb2bb8137d16bd66bb3e574c32c`. LOG-884's signed-cookie session change removed the missing-`django_session` exception: both test-client requests authenticated far enough to issue a User lookup. However, each request returned HTTP 302 to `/`, and the only captured request SQL was the authenticated User fetch. In `orders.views.order_create`, the first branch redirects to the store list when `len(Cart(request)) == 0`; therefore the synthetic cart was not present in the request session. Django's signed-cookie SessionStore does not persist post-login session mutations through the test client's `session.save()` in the way this harness assumed. Both cases remained `INCONCLUSIVE_CHECKOUT_REQUEST_NOT_SUCCESSFUL`, `wait_observed=false`, `user_probe=null`. No Checkout COMMIT wait, User/Store ordering observation, or deadlock conclusion exists.

The LOG-885 harness-only correction changes the temporary session engine to Django's cache backend, using the settings module's default process-local LocMemCache. This retains the exact pinned 47-migration schema and avoids creating `django_session`. It also adds a mandatory pre-request round-trip assertion: after force_login and cart insertion, a fresh `client.session` read must equal the exact expected cart; otherwise the harness fails at setup with an explicit diagnostic before starting the Checkout observation. No application model, view, ORM, migration, production setting, or schema is changed.

**Evidence boundary:** run 48117888919 confirms that the session-table setup error is gone, but it is still FAILED / INCONCLUSIVE. Its HTTP 302 behavior is consistent with the empty-cart guard and does not qualify as evidence for either lock order. O1/C2 remain OPEN / EVIDENCE-FIRST. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside separately approved narrow slices. After review and merge, one new manual A4 run is needed to evaluate the round-trip assertion and, only if it passes, the two bounded Checkout observations.


## LOG-892 — A4 repeat-run confirmation (2026-12-09)

A4 run [48275789724](https://github.com/reza-7367/LOGISTICS/actions/runs/48275789724) succeeded on `main` commit `fc10b192d019d0f79208cede3e01a558df86856c`. Both Checkout variants (with and without saved-address insertion) were observed waiting at COMMIT behind exactly the Store holder; both independent buyer-User NOWAIT probes returned `55P03`; both requests committed after Store release. The artifact ZIP digest and all seven internal checksums passed independent verification. A4 used its pinned 51-migration schema, PostgreSQL 18.6/PostGIS 3.6.4 and Django 6.1.3.

This confirms, but does not expand, the exact-scope C2 closure. It does not reproduce the reciprocal deadlock or establish `40P01`. LOG-888 remains the cross-workflow candidate reconciliation; the next execution gate is the already-authorized corrected LOG-889 reciprocal disposable-PostgreSQL workflow, manually dispatched by the owner on `main`. O1 broader inventory remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. Full record: [LOG-892_A4_REPEAT_RUN_AUDIT.md](LOG-892_A4_REPEAT_RUN_AUDIT.md).


## LOG-893 — LOG-889 reciprocal deadlock evidence (2026-12-09)

Run [48280684066](https://github.com/reza-7367/LOGISTICS/actions/runs/48280684066) on `main` commit `f955d218f2a589c9bfce5be1f4c472100b6a8eaa` produced independent PostgreSQL server-log proof of the controlled Checkout/Review reciprocal deadlock: processes 183 and 185 waited on each other's transactions and PostgreSQL raised SQLSTATE `40P01`. The real Review locking SQL SHA-256 exactly matched the pinned A5 query. The Actions run is nevertheless FAILED because the harness observer required the trailing `FOR UPDATE` text in `pg_stat_activity.query`, which was truncated at 1,023 characters. Both workers finished, no experiment backends remained, and disposable cleanup passed. The bounded proof does not establish natural production request timing.

A harness-only correction is prepared on `cloud/log-893-log889-query-truncation-fix`; it identifies the exact Review worker by PID/application name, wait/blocker and StoreEditRequest query marker, while retaining full worker-side SQL hash verification. Review/merge the correction, then manually dispatch LOG-889 once on `main` to capture the complete structured wait graph and lock snapshots. Full audit: [LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md](LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md).

**Disposition:** the exact controlled reciprocal deadlock is **PROVEN**; structured harness protocol is **INCOMPLETE / CORRECTION PENDING**. O1 remains OPEN; C3/C4 remain separate. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. No application/ORM/model/migration/production change or Full Suite was performed.


### LOG-894 — corrected LOG-889 run accepted

Run [48301763215](https://github.com/reza-7367/LOGISTICS/actions/runs/48301763215) passed; structured protocol and reciprocal deadlock are proven for the exact controlled interleaving. Artifact digest and seven internal checksums were independently verified. The deferred User FK is deliberately staged earlier than natural COMMIT timing; A4 separately observed the natural Checkout COMMIT wait prefix. This does not establish natural production timing. LOG-889 is closed for exact scope; O1 remains open, C3/C4 remain separate, and Physical Design Freeze remains **NO**. See [LOG-894_LOG889_CORRECTED_RECIPROCAL_DEADLOCK_RUN_AUDIT.md](LOG-894_LOG889_CORRECTED_RECIPROCAL_DEADLOCK_RUN_AUDIT.md).


## LOG-895 — expanded O1 writer inventory (2026-12-09)

Read-only source review on `main` HEAD `5bdb571547352562c4d0e5446a5d55f2e8c0d863` expanded the Store/User and Orders/Store writer map. Two additional conditional Store→User reverse-lock candidates were found in `add_store_member` and `reactivate_store_member` (Store `FOR UPDATE` followed by target User `FOR UPDATE`). Ownership transfer is distinct because it uses `FOR NO KEY UPDATE`, compatible with FK `KEY SHARE`. The previously identified S10/P1 return-inspection discrepancy remains open: joined Receipt/Store/VendorOrder/Authorization locks without first locking Order, unlike adjacent Order-first paths. Admin CRUD/deletion and User/address writers are recorded as privileged or unqualified lanes. No cycle is claimed for the new candidates; no code, SQL, tests or workflow were run. O1 remains OPEN; C3/C4 separate; Physical Design Freeze = **NO**. See [LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md](LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md).


## LOG-897 — next gate after Run #2

Run [48401582088](https://github.com/reza-7367/LOGISTICS/actions/runs/48401582088) completed successfully. The two membership paths (`add_store_member`, `reactivate_store_member`) each have PostgreSQL-confirmed reciprocal deadlock evidence for their exact controlled interleavings; see [LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md](LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md). Their bounded evidence slices are closed. Do not infer natural production frequency or authorize remediation from these experiments.

The return-inspection SQL/EXPLAIN audit is complete, but runtime row-lock footprint and the proposed one-way serialization observation remain the next bounded evidence question. Keep it separate; do not call it a deadlock absent a reverse wait edge. O1 remains PARTIALLY MAPPED / OPEN; C3/C4 remain separate; Physical Design Freeze NO; Global Implementation Authorization NO-GO; no Full Suite.

## LOG-898 — Return Inspection runtime result (2026-12-10)

Run [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) passed on `main` commit `8428b0827084fef029c25faeb10b72857d8b3d1f`. Artifact `16337035793` and all six payload checksums were independently verified. Runtime NOWAIT probes confirmed Receipt/Store/VendorOrder/Authorization locks, with parent Order available before the competing writer. The real Order-first return-receipt writer then waited on Inspection's VendorOrder lock while holding Order; Inspection had no wait edge back. Both services completed and cleanup passed. Result: `ONE_WAY_SERIALIZATION_OBSERVED`, not a deadlock proof.

## LOG-899 — Return Inspection reverse-edge source audit (2026-12-10)

Read-only review of the Inspection service and competing Store/Orders writers found no source-supported reverse request for the parent Order after Inspection acquires its joined Receipt/Store/VendorOrder/Authorization locks. The membership authorization query is read-only; inspection-table queries do not lock Order; the final insert references Receipt and actor User. The known Order-first writers can wait on VendorOrder, but the reviewed Inspection path does not then wait on their Order lock. Joined-row acquisition sequence, arbitrary direct SQL/admin maintenance and all production interleavings remain unqualified. S10/P1 is therefore narrowed from a presumed cycle to an observed one-way pair plus an unresolved lock-scope/business-invariant discrepancy; it remains OPEN pending owner decision and broader C3/C4/admin/cascade review. No code, SQL, test or workflow was executed in LOG-899. Full audit: [LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md](LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md).


## LOG-900 — C3/C4 deletion and cascade source audit (2026-12-12)

Read-only review of stores/admin.py, stores/models.py, accounts/admin.py, accounts/models.py, orders/admin.py and orders/models.py, reconciled with independently verified LOG-873/E1 and LOG-870/E0 catalog evidence. StoreAdmin and UserAdmin retain Django Collector deletion behavior; the StoreMembership→Store FK is deferred NO ACTION in PostgreSQL despite Django on_delete=CASCADE, so membership deletion is Collector-managed. User→Vendor is model CASCADE; Store→Vendor is PROTECT. Both C3 and C4 remain conditional candidates: Collector statement/lock order and reciprocal waits have not been observed. Recommended next stage is to prepare C3/S.2 first with a deletable Store fixture and empty PROTECT set, then C4/S.3 only with an account whose deletion set contains no Orders or historical PROTECT dependants. No SQL, command, test, workflow or database action was run. Full audit: [LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md](LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md).


## HISTORICAL — LOG-901 C3/S.2 initial runtime proposal (2026-12-12)

At initial package creation, the owner had approved one disposable run and the manual-only workflow/harness were ready but not yet dispatched. This historical pre-run status was superseded by Runs #1–#4 and the current harness-correction branch recorded in the latest checkpoint above. Full proposal and subsequent execution history: [LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md](LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md).


## HISTORICAL — LOG-901 C3/S.2 execution package before first dispatch (2026-12-12)

At this historical point the initial one-run approval had been received and the workflow/harness were ready but not dispatched. The subsequent execution records below supersede that pre-run status; see the latest checkpoint at the top of this document.


## LOG-901 update — second runtime failure and next gate (2026-12-12)

- Run [48966339066](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066) passed the pinned baseline, compile, disposable DB preflight, A4/E1 manifest checks and all 51 A4 migrations; the harness failed at Django bootstrap before fixture creation.
- Root cause: `django.setup()` ran before repository-root insertion into `sys.path`; `sys` was also not imported. No Collector operation, concurrency worker, wait graph or `40P01` was reached.
- Run #2 artifact [16613427315](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066/artifacts/16613427315), SHA-256 `0b248caecbb7e1699f10aec719e3bb9c08b8488359685e4b1afa4fd316ca9d5f`.
- Bounded correction on `cloud/log-901-run2-bootstrap-fix`: move root-path setup before Django setup, import `sys`, add a harness-native `bootstrap-check` and execute it before any DB preflight/migration/write.
- **No dispatch or runtime validation on this branch. The second-run authorization is consumed; a third run requires fresh explicit owner approval.** C3 remains OPEN / UNCLASSIFIED; C4/S.3 deferred. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO.

## LOG-901 — Run #3 failure and next gate (2026-12-12)

- Run [48973166179](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179) reached the disposable fixture and Collector preflight after all 51 pinned A4 migrations passed, but the Admin test client failed on missing `django_session` before the expected Membership DELETE. No membership-service worker, lock schedule, wait graph or PostgreSQL `40P01` was reached.
- Root cause: `Client.force_login()` used database-backed sessions although the pinned 51-migration experiment schema does not include the sessions table.
- A harness-only signed-cookie session correction is prepared on `cloud/log-901-run3-session-backend-fix`; no tests, Django/SQL commands, workflow run or dispatch occurred on that branch.
- The three-run authorization is consumed. **No fourth run or retry without fresh explicit owner approval.**
- C3 remains OPEN / NOT CLASSIFIED; C4/S.3 deferred; O1 PARTIALLY MAPPED / OPEN; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**.


## LOG-902 — C3/S.2 Store deletion remediation design (2026-12-12)

LOG-901 Run #5 [49018745720](https://github.com/reza-7367/LOGISTICS/actions/runs/49018745720) proved the exact reciprocal StoreAdmin Collector / `add_store_member` deadlock (both wait edges, PostgreSQL `40P01`, both PIDs in server log). Source review found membership services acquire Store `FOR UPDATE` before OWNER Membership `FOR UPDATE`, while StoreAdmin has no `delete_model` or `delete_queryset` override and therefore lets Collector reach Membership deletion without first acquiring the Store lock.

LOG-902 design: prefer a shared transaction-aware Store deletion service, called by both Admin single and bulk deletion callbacks. It must lock Store first with the same row lock as `_lock_store()`; bulk deletion must lock all selected Stores in ascending PK order before any Collector work. Expected result is one-way serialization whichever path wins the Store lock. Admin-only overrides are a smaller but less reusable alternative; advisory locks/schema changes are not recommended.

Design document: [LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md](LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md).

**Status:** design proposal only. No application code, models, migrations, schema, triggers, production settings, tests, Django commands, SQL experiments or workflows were changed/run. C3/S.2 is DEADLOCK PROVEN for the exact Run #5 interleaving; C4/S.3 remains DEFERRED; O1 remains PARTIALLY MAPPED / OPEN; Physical Design Freeze NO; Global Implementation Authorization NO-GO. A separate owner decision is required before implementation and any runtime validation.


## LOG-903 — Store deletion call-site and cascade audit (2026-12-12)

Follow-up to LOG-902 confirms StoreAdmin's default single and bulk Collector paths are the only explicit in-repository Store deletion entry points found in reviewed application source. No Store deletion service, direct Store instance `.delete()`, or Store queryset `.delete()` call was found in the inspected application modules. A future service wrapper must be used by all future supported callers; it does not intercept raw SQL or arbitrary direct ORM operations.

Material safety refinement: `orders.VendorOrder.store` is CASCADE (`orders/models.py:59-62`), so Store Collector deletion can collect VendorOrder and cascading item/status-log rows. Fulfillment authorization and Store operational evidence PROTECT relations block some cases, but do not assume all historical order data is protected. Preserve the Collector preview and require explicit review of the complete deletion set; whether any VendorOrder history should categorically prohibit Store deletion is a separate owner/business-policy decision.

Audit: [LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md](LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md). Design remains documentation-only; no app changes or runtime validation. C3 exact Run #5 interleaving remains proven; C4/S.3 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-904 — Store order-history retention policy (2026-12-13)

**Owner decision accepted:** A Store with any `VendorOrder` history is not physically deletable, irrespective of payment/status/age. It must be deactivated or retired instead, retaining all order and operational history.

Future implementation gate:
- enforce in both StoreAdmin single and bulk delete inside the Store-first transaction;
- ensure bulk selection cannot partially delete a history-bearing Store;
- retain Collector and PROTECT behavior for all other dependencies;
- prove concurrency safety against `orders/views.py:159-207` checkout VendorOrder creation, which currently has no explicit Store lock in that code path. Verify PostgreSQL FK row-lock semantics under deployed isolation or add a compatible Store-first checkout lock; do not rely on an unproven standalone existence check.
- decide separately whether existing `is_active=False` is the deactivation/retirement representation or a distinct lifecycle state is needed.

This is policy approval only, not implementation authorization. No code/schema/runtime validation. See LOG-904-D1 in the decision log and the updated LOG-902/LOG-903 design/audit documents. C3 proven for exact Run #5 schedule; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-905 — Store lifecycle and order-history retention design (2026-12-13)

LOG-905 reviews the current Store approval/open fields, public availability, management permissions, Admin Collector paths and Checkout transaction order. The accepted LOG-904-D1 rule remains: any Store with at least one VendorOrder is ineligible for physical deletion, regardless of order/payment state or age.

**Design recommendation, pending owner acceptance:** keep `Store.is_active` as admin approval/publication; introduce a separate lifecycle status (`ACTIVE`, `SUSPENDED`, `RETIRED`) and keep `is_open`/weekly hours independent. Do not infer retirement from existing `is_active=False` rows. Preserve authorized management access and processing of existing orders after suspension/retirement.

**Deletion protocol:** shared Store-first transaction; lock Store before checking VendorOrder history; reject single deletion with history; reject the entire bulk selection if any selected Store has history; retain Collector/PROTECT behavior for all eligible no-history Stores.

**Checkout concurrency protocol:** lock all included Stores in ascending PK order before UserAddress/Order/VendorOrder writes; revalidate locked Store state; use the same `FOR UPDATE` protocol as Store membership services. Confirm effective deployed PostgreSQL isolation and routing before claiming the post-lock history query is race-safe; REPEATABLE READ can retain a stale transaction snapshot. All supported VendorOrder writers must participate.

Full design: [LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md](LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md).

**Status:** design proposal only. No app code, model, migration, schema, trigger, production setting, test, SQL, Django command, workflow or runtime experiment changed/run. LOG-904-D1 policy accepted; lifecycle representation and bulk UX still require owner acceptance; implementation and runtime validation remain separately gated. C3 proven only for exact LOG-901 Run #5 schedule; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-906 — Accepted Store lifecycle model (2026-12-13)

Owner accepted LOG-906-D1: keep `Store.is_active` solely for admin approval/publication; introduce separate lifecycle status with exactly `ACTIVE`, `SUSPENDED`, `RETIRED`; retain `is_open` for the manual order-intake switch and weekly hours as independent availability controls. Do not infer retirement from legacy `is_active=False` rows. New public discovery/new checkout must require lifecycle ACTIVE alongside existing gates; preserve authorized management and existing order history after suspension/retirement.

This acceptance resolves LOG-905's lifecycle-state choice only. Retirement metadata, reactivation rules, bulk-delete UX, deployed PostgreSQL isolation qualification and implementation design details remain open. No app code/model/migration/schema/test/SQL/workflow/runtime action was authorized or performed. See LOG-906-D1 in the Decision Log and LOG-905 design.


## LOG-907 — Accepted retirement reactivation and lifecycle audit policy (2026-12-13)

Owner accepted LOG-907-D1: `RETIRED` is terminal for ordinary operations but may be reactivated to `ACTIVE` only through a specially authorized transition requiring a reason and recording the actor. Lifecycle transitions use a dedicated append-only-through-normal-application-paths `StoreLifecycleEvent` history with previous/new status, timestamp, actor reference and reason; `Store.lifecycle_status` remains the current-state authority. Prior events are never rewritten to conceal a retirement/reactivation. Exact schema, actor deletion behavior, event retention on permitted physical Store deletion and database-level immutability remain open.

This is a documentation/design decision only. No app code, model, migration, test, SQL, Django command, workflow or runtime experiment changed/run. Bulk-delete UX and deployed PostgreSQL isolation/router/FK qualification remain open; implementation and runtime validation require separate authorization. C3 exact LOG-901 Run #5 schedule only; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-908 — VendorOrder writer / PostgreSQL settings source audit (2026-12-13)

LOG-908 narrowed the reviewed in-repository VendorOrder creation path to `orders/views.py:191` in `order_create`. Checkout currently creates optional UserAddress and parent Order inside `transaction.atomic()` before VendorOrder rows and does not acquire Store locks first. `FreshMarket/settings.py` declares one `default` PostGIS database, with no `DATABASE_ROUTERS`, `ATOMIC_REQUESTS`, or explicit isolation override. This does not prove the deployed server's effective isolation or external connection configuration. Next bounded gate: obtain separately authorized runtime/configuration evidence for effective PostgreSQL isolation, DB alias, transaction boundaries and FK semantics; complete the cross-path lock graph before any implementation proposal. No code, tests, SQL, Django command, DB connection or workflow run occurred. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-909 — Lifecycle-event and Admin deletion source review (2026-12-13)

LOG-909 confirms the accepted lifecycle model is not implemented in the current source: Store still has only `is_active` and `is_open`, with no `lifecycle_status` or `StoreLifecycleEvent`. StoreAdmin still uses default single/bulk deletion (no `delete_model`/`delete_queryset` override). Existing `StoreOrderReadiness` has partial append-only guards, but its queryset does not block `bulk_update`/`bulk_create`; do not copy it unchanged as the LOG-907 audit-history implementation.

Open design gates: event retention after permitted deletion of a no-VendorOrder Store (recommended SET_NULL plus immutable Store identity snapshot), actor FK/identity retention, exact Django 6.1.3 Admin rejection UX, and LOG-908 runtime qualification of PostgreSQL isolation/alias/transaction/FK behavior. No code, tests, SQL, Django commands, DB connections or workflows were run. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-910 — Accepted lifecycle-event retention semantics (2026-12-13)

Owner accepted nullable `StoreLifecycleEvent.store` with `on_delete=SET_NULL` and an immutable Store identity snapshot preserving at least the historical Store PK. Lifecycle events therefore survive permitted deletion of a Store with no VendorOrder history. LOG-904-D1 remains unchanged: any Store with any VendorOrder cannot be physically deleted. Additional snapshot fields, actor retention, complete append-only enforcement, Admin bulk-rejection UX, and runtime PostgreSQL/lock-graph qualification remain open. Documentation only; no implementation/runtime action. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


### LOG-911 — Actor retention and append-only event design (proposal; 2026-12-13)

- **Completed:** documentation proposal for actor FK retention and full ordinary-path append-only controls.
- **Recommendation pending owner decision:** nullable actor FK with SET_NULL plus event-time actor PK and username/display-label snapshots; do not retain email/unrelated profile data; account deletion must not be blocked by audit history.
- **Enforcement design:** lifecycle transition service is the supported event insertion path; block ordinary event mutation/deletion across instance/queryset/bulk/Admin/API paths; prohibit ordinary bulk_create bypasses. Carefully permit only Store/actor FK-to-NULL referential actions required by SET_NULL, without changing immutable facts/snapshots. Qualify runtime DB role separation and any PostgreSQL trigger design.
- **Next gate:** owner accepts/revises LOG-911 recommendations; then complete Django 6.1.3 Admin bulk-delete rejection UX and the remaining transaction/isolation/lock-graph qualification. No implementation or runtime authorization is implied.


## LOG-911 — Accepted actor retention and append-only policy (2026-12-13)

Owner accepted LOG-911-D1:
- Nullable `StoreLifecycleEvent.actor` FK with `SET_NULL`; account deletion is not blocked and lifecycle history survives.
- Preserve historical actor PK and event-time username/stable display label; do not retain email or unrelated personal data. Document privacy purpose/access/retention.
- Lifecycle transition service is the only supported event insertion path; ordinary app/Admin/API paths cannot edit/delete events; ordinary bulk_create cannot bypass validation.
- Cover instance, queryset, bulk ORM, Admin and API mutation paths. Allow only the narrowly scoped Store/actor FK-to-NULL referential action required by SET_NULL, without changing event facts/snapshots.
- Prefer distinct runtime and migration/table-owner DB roles where feasible; qualify PostgreSQL permissions/triggers/FK/Collector behavior and state the threat boundary honestly.

**Next design gate:** complete the remaining Store snapshot fields, actor FK implementation details and Django 6.1.3-compatible all-or-nothing StoreAdmin bulk-delete rejection UX; then complete transaction/isolation/lock-graph qualification. This acceptance does not authorize app implementation or runtime validation. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**.


## LOG-912 — StoreLifecycleEvent final model/enforcement design (2026-12-13)

**Status: detailed design recommendation prepared; owner review and implementation gate remain open.** See [LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md](LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md).

- Proposed Store snapshot: historical PK, name and slug. Actor snapshot: historical PK plus non-contact event-time display label. Because this repository's User username is mobile, do not store username/mobile/email; use full name or neutral “کاربر”.
- Define transition matrix, mandatory reason, exceptional RETIRED→ACTIVE, same-transaction Store update + event insert, ORM append-only controls, and read-only Admin/API surfaces.
- Preserve Store/actor SET_NULL. Django Collector normally performs SET_NULL with UPDATE; allow only FK non-NULL-to-NULL and protect all facts/snapshots. Same-role PostgreSQL cannot prove Collector origin; direct INSERT cannot prove service origin. Stored-procedure-only insertion remains a stronger option requiring separate design.
- StoreAdmin single and bulk deletion must use shared Store-first service; bulk all-or-nothing when any selected Store has VendorOrder.
- Remaining gates: owner review of exact snapshot fields/privacy rule; decision on stored-procedure-only insertion; Django 6.1.3 Admin UX qualification; deployed PostgreSQL isolation/alias/transaction and full lock-graph qualification.

Documentation only. No app code, model, migration, test, SQL, Django command, DB connection, workflow or runtime experiment. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-913 — PostgreSQL event security boundaries (2026-12-13)

**Status: recommendation documented; owner acceptance pending.** Canonical analysis: [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md).

- **Insertion:** lifecycle service remains the only supported application insert path; runtime DB role is non-owner with SELECT/INSERT and no table UPDATE/DELETE. Do not add SECURITY DEFINER-only insert in this phase because shared backend DB credentials cannot independently authenticate the human actor. Residual: a compromised runtime credential can issue direct INSERT.
- **SET_NULL:** permit only live `store_id`/`actor_id` non-NULL→NULL changes via column-level grants and trigger protection. PostgreSQL cannot prove same-role nulling originated from Django Collector; premature nulling remains technically possible, but snapshots preserve event identity.
- **Before implementation:** confirm role separation, inspect actual grants/ownership/trigger rights and deployed PostgreSQL, inspect Django 6.1.3 Collector SQL, and run separately authorized disposable PostgreSQL tests.

No code, migration, test, SQL, Django command, DB connection or workflow run. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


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


## LOG-918 — Implementation merged; runtime qualification awaits owner dispatch approval (2026-12-13)

- Implementation PR [#61](https://github.com/reza-7367/LOGISTICS/pull/61) merged to `main` as `99f56d23152a82189f56d431551e2521f3ceb5c7`.
- Adds four real-path cases in `orders.tests.CheckoutStoreLockGraphConcurrencyTests`: Checkout vs StoreAdmin deletion in both lock orders, and Checkout vs the real Order-first fulfillment authorization service in both lock orders.
- Adds `.github/workflows/log-918-checkout-store-lock-graph.yml`, manual-only with one required allowlisted scope and exactly six test labels (the four new cases plus the two existing direct StoreOrderDeleteRaceTests regressions).
- The workflow uses disposable PostgreSQL 18/PostGIS, requires distinct backend PIDs and exact `pg_blocking_pids` evidence, and creates a test log, four per-race records, consolidated `lock_graph.json`, and SHA-256 manifest. Evidence validation fails closed.
- No tests, Django commands, migrations, SQL, database connections or Actions workflows were run/dispatched while implementing or merging.
- Next gate: obtain separate explicit owner approval for `workflow_dispatch` with `test_scope=log-918-four-real-path-races`; run only the exact six labels. The four real-path cases qualify READ COMMITTED only; the REPEATABLE READ case remains helper-level. StoreAdmin HTTP confirmation UI and production configuration are not qualified.
- Full implementation record: [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md). Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved slices.


## LOG-918 — First runtime attempt failed; test-harness correction open (2026-12-13)

- The one owner-approved dispatch, [run 49099715834](https://github.com/reza-7367/LOGISTICS/actions/runs/49099715834), used the exact six-label allowlisted scope on disposable PostgreSQL 18.6/PostGIS.
- Environment setup, PostGIS and migrations passed; the two existing Store lifecycle regression tests passed.
- All four new real-path cases timed out before signaling expected Store-lock acquisition. Their records are INCONCLUSIVE: no backend PIDs, isolation, blocker, wait-event or final-invariant evidence. PostgreSQL logged SQLSTATE 40001 for a Store SELECT FOR UPDATE. This is not evidence of a proven lock wait or deadlock.
- Source diagnosis: the new concurrent class inherited CheckoutDeliveryBase → BaseCase(TestCase), although the scenarios use separate worker-thread DB connections. TestCase's outer transaction is inappropriate; TransactionTestCase with committed fixtures is the corrective direction.
- Corrective PR [#62](https://github.com/reza-7367/LOGISTICS/pull/62) was merged as `a40ab3887293ff06aa5e6adc0061dc2d5b3791c9`; it switches to TransactionTestCase, recreates committed fixtures and improves worker error reporting. Static review only; runtime validation remains pending.
- The one-time dispatch approval is consumed. PR #62 is now merged; do not dispatch again until the owner gives a new explicit approval for the exact six-label workflow.
- Detailed evidence: [LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md](LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md). Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside approved slices.


### LOG-918 — second runtime result and fixture correction
- Run https://github.com/reza-7367/LOGISTICS/actions/runs/49125694733 passed both Store/Admin real-path races and both existing lifecycle regressions. The two Order-first authorization cases errored before lock setup because the TransactionTestCase class lacked the inherited make_order() helper.
- Corrective PR https://github.com/reza-7367/LOGISTICS/pull/63 adds that helper without reverting TransactionTestCase; merged as 92ae5641a22556d688f0033ba326fba44fe6fd1f. Static review only; runtime validation remains incomplete.
- Only 2/4 real-path races are qualified. A new exact-scope owner approval is required before another manual workflow dispatch. Detailed evidence is in LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md.


### LOG-918 — successful runtime qualification (run 49127283282)
- Owner-approved run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282) completed successfully on main commit `531f60a6975c94f998af719732231470085db459` with the exact allowlisted six-test scope and disposable PostgreSQL 18.6/PostGIS.
- All six tests passed. All four real-path race records are PASS; evidence is complete, with distinct backend PIDs, READ COMMITTED on both connections, and the expected blocker PID observed via `pg_blocking_pids()` in every race. No deadlock occurred.
- This resolves the two previously unqualified Order-first authorization interleavings as well as the two StoreAdmin/Checkout interleavings. Both existing lifecycle regressions passed; REPEATABLE READ remains helper-level only.
- Artifact ID `16681910768`; ZIP SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`. Full details: [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md) and [LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md](LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md).
- Bounded LOG-918 runtime qualification is complete for the exact six labels. This does not change Physical Design Freeze NO or Global Implementation Authorization NO-GO outside separately approved slices; production roles/configuration, full Admin HTTP UI and real-path REPEATABLE READ remain unqualified.


## LOG-921 — second runtime result and test-only correction (2026-12-14)

- Owner-run [run 49233228242](https://github.com/reza-7367/LOGISTICS/actions/runs/49233228242) executed on main commit 2e3f406232684f5965cd89a1e18424a4e833ea95; source manifest, environment, migrations and artifact upload passed.
- The real UserAdmin-delete vs ownership-transfer test passed. PostgreSQL 18.6 independently logged a two-backend reciprocal wait cycle and SQLSTATE 40P01 (PID 146 ownership transfer; PID 145 UserAdmin Collector). C4/S.3 is again PROVEN for this exact controlled READ COMMITTED schedule.
- The transfer-first negative control failed at accounts/tests_log921.py:559; only one of two expected evidence records was produced. Artifact ID 16726003608, SHA-256 b21c9b2693495410c32afd121f6f2c9669b130b1ed88aaefa985645103ebf047. Structured evidence is incomplete; the workflow remains red.
- PR [#69](https://github.com/reza-7367/LOGISTICS/pull/69) corrects the negative-control membership assertion and concrete-model identity matching; merged as 6a91ac7aa7ba331fb7e7d2744f94cfda2960a7a6. Test-only change, not runtime-validated yet.
- Next gate: separate explicit owner approval for a new manual run with input log-921-c4-user-delete-ownership-transfer. Do not dispatch automatically. Deadlock remediation remains a separate decision; Physical Design Freeze NO and Global Implementation Authorization NO-GO outside approved slices.


## LOG-922 — Logistics-first scope and execution direction (2026-12-14)

The owner has approved a Logistics-first focus. The remaining project plan is now explicitly centered on the Logistics business flow, not on redesigning PinMarket Accounts or Stores.

**Scope boundary**
- Accounts and Stores are treated as existing integration contracts. Read-only contract review and minimum integration fixes are in scope only when required by a Logistics acceptance criterion.
- Broad Accounts/Stores lifecycle, ownership-transfer, user-deletion and internal concurrency remediation are deferred to future PinMarket work.
- LOG-921 C4/S.3 remains a proven bounded deadlock finding, but its remediation is deferred. Reopen it inside LOGISTICS only if a reproducible direct blocker to a Logistics-owned flow is shown.
- Continue to analyze lock behavior of Logistics-owned transactions and cross-domain interactions that directly affect Logistics correctness. Prefer a bounded adapter/contract/workflow response over redesigning another domain.

**Execution sequence**
1. Define and qualify the canonical order-to-delivery acceptance flow and its state transitions.
2. Close the Logistics-owned concurrency and Recovery gaps that can violate that flow.
3. Complete Pickup/Custody lineage and DeliveryProof/recipient confirmation.
4. Integrate Geo, courier location and tracking into the same end-to-end flow.
5. Implement returns, failed-delivery and other operational exception paths.
6. Only after core acceptance, qualify staging, workers, observability, security, deployment and a limited pilot.

This scope decision does not change architecture or production readiness gates. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved narrow slices. Tests, SQL, Django commands and Actions runs remain manual-only and require fresh exact-scope owner approval.


## LOG-939 — PO-1 resolved: Store eligibility admission policy (2026-12-19)

PO-1 is owner-approved and closed. Mission Planning will accept only the Store-owned contract's explicit positive eligibility result; every ordinary non-positive/unknown/non-acceptable result is a non-audited conflict. Store eligibility is independent of LOG-929 readiness, and both must be positive. Unavailable or unclassified source errors roll back the complete WP-D transaction with no audit and map to 503. Logistics must not infer eligibility from Store internals. The exact Store-owned contract remains an integration prerequisite; no Stores work is authorized. LOG-941-D1 resolves persistence: the positive observation is stored once on `MissionPlanningRecord`, not duplicated in `MissionPlanningEvidence`; D-8 remains unchanged. Full decision: [LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md](LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md).


## PO-2 — VendorOrder operational-state admission policy (owner-approved, 2026-12-19)

**PO-2 is RESOLVED / OWNER-APPROVED as a Logistics policy only.** Mission Planning accepts only `processing`, and only when the consumed Orders contract guarantees that it means the Store has accepted the order and preparation has begun, before dispatch. `pending`, `shipped`, `completed`, `cancelled`, and ordinary unknown/missing/invalid/non-positive results are non-audited admission conflicts (409).

The state name alone is not sufficient. If the Orders contract cannot guarantee the required semantics, Logistics must fail closed; it must not infer acceptance from timestamps, labels, or Orders internals. The required typed VendorOrder operational-state source must be read-only, non-locking, same-connection/same-isolation and satisfy AR-2. The existing locking fulfillment authorization port is not a substitute and must not be called after phase B locks.

Source unavailable or unclassified errors abort the complete WP-D outer transaction, write no audit, and map to 503. This is a point-in-time observation; Pickup/Handover controls remain independent. No Orders work or implementation authorization is implied.

Authoritative policy: [LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md](LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md). PO-2 policy is closed; the exact Orders-owned source contract and non-locking port remain external integration prerequisites.
