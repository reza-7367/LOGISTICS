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

Index: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md` now carries R1 corrections (§13) and R2 owner decisions (§14).

**Documentation only; no implementation authorization.** Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; implementation progress **40%**. No code, model, migration, SQL, setting, test, Django command, CI or workflow ran. `LOGISTICS_ARCHITECTURE.md` unchanged.

---

## LOG-938 — WP-C / WP-D design completion (2026-12-17)

Base: `main` @ `5f71930b04ebfe5956c6013b39c13675130789a8`. Canonical document: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md`.
Adds `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md` (11-section consolidated WP-C/WP-D design; supersedes nothing; LOG-931, LOG-934, LOG-936, LOG-937 remain authoritative for their approved content). Revision R1 adds a revision log (§13).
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

**Documents affected:** `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` §5.1; `LOG-931_WP_C_PHYSICAL_DESIGN.md` §10 and §10.1 (historical conflicting wording explicitly superseded); `LOGISTICS_ARCHITECTURE.md` writer-to-phase crosswalk for `MISSION_PLAN_CREATE`. LOG-934/LOG-935 is an owner-approved architecture decision; LOG-936 records the current source gaps. No implementation or tests authorized.

---

## LOG-933 — WP-C decisions D-12 (U-8 resolved) and D-13 (shared snapshot serialization) recorded (2026-12-16)

Documents: [LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md](LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md), [LOG-931_WP_C_PHYSICAL_DESIGN.md](LOG-931_WP_C_PHYSICAL_DESIGN.md). Base `main` @ `21639532c9af5cc1eb19498c79735c6480d897f9` (PR #81 merged). Authoritative documents: `LOG-931_WP_C_PHYSICAL_DESIGN.md` (§6.5, §10.1, §13, §11 items 12–13) and `LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md` (§9.1, §14.4). **Documentation only; these are design decisions, not implementation status.**

- **D-12 (owner-approved 2026-12-16) — U-8 RESOLVED:** the WP-C orchestration transaction uses PostgreSQL `READ COMMITTED`, limited to that transaction (global Django `DATABASES` and other modules unchanged); the level is set at transaction start before the first query; WP-C owns the transaction start and **fails closed** if nested in another transaction or if the level cannot be set first; the exact mechanism is for the WP-C implementation design (no code now). It does **not** guarantee stable Store readiness (the Read Port is non-locking); Offer-time (O-12) and Pickup/Handover controls remain required. The Read Port contract stays read-only, non-locking, transaction-free (U-9 preserved) and gives no isolation guarantee for standalone use; called from WP-C it follows the caller's isolation.
- **D-13 (owner-approved 2026-12-16) — shared SI-2 serialization:** one internal shared snapshot canonical-serialization implementation (proposed `logistics/shipments/snapshot_serialization.py`), used by `logistics/shipments/services.py` and by WP-C SI-2; internal, not public API; semantics unchanged (JSON-object validation, `ensure_ascii=False`, `sort_keys=True`, compact separators, `allow_nan=False`, UTF-8); SHA-256 over the same bytes; failure code `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; SI-3 unchanged; no copied serializer in WP-C. **Current code fact:** `_canonical_snapshot` (and `_assert_json_value`) are still private in `logistics/shipments/services.py`; the shared module does not exist.
- **Reconciliation:** D-7 serialization wording and every "U-8 open" statement are historical/superseded; no conflict with D-1..D-11; Stores, Orders and Accounts ownership unchanged; `LOGISTICS_ARCHITECTURE.md` unchanged (no conflict found); implementation percentage **not** increased.
- **Unchanged boundaries:** LOG-931 and the Read Port remain design proposals, **not implemented**. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; **WP-C implementation not authorized**; WP-D/WP-E not started. No code, migration 0016, SQL, settings change, test, CI, workflow, Django command or deployment.

---

## LOG-932 — WP-C owner decisions D-1..D-11 approved; Q-13 resolved (2026-12-16 index entry; decisions dated 2026-12-15)

> **Historical status reconciliation (2026-12-16; LOG-933):** this LOG-932 entry preserves the state and open questions as recorded on 2026-12-15. Its statement that U-8 remains OPEN was superseded by owner-approved D-12 (`READ COMMITTED` for the WP-C transaction only). Its statement that D-7 left Shipment snapshot serialization for a future decision was superseded by owner-approved D-13 (one shared internal Shipment snapshot serializer for SI-2). See the LOG-933 entry above and `LOG-931_WP_C_PHYSICAL_DESIGN.md` §§6.5 and 10.1. These later decisions remain design-only: WP-C implementation is not authorized, Physical Design Freeze is NO, and Global Implementation Authorization is NO-GO.

- **Documents:** [LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md](LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md) (§8.1, Q-13) and [LOG-931_WP_C_PHYSICAL_DESIGN.md](LOG-931_WP_C_PHYSICAL_DESIGN.md) (§5, §6, §13).
- **D-1..D-11 are owner-approved**, including D-2 = Option C (three Boolean mismatch fields).
- **Q-13 resolved:** five stable `ReadinessSourceInconsistent` Port reason codes (`AUTHORIZATION_STATUS_UNSUPPORTED`, `READINESS_ROW_STORE_MISMATCH`, `READINESS_ROW_STATUS_UNSUPPORTED`, `READINESS_ROW_REVISION_INVALID`, `READINESS_DUPLICATE_LATEST_REVISION`).
- **Catalogs separated:** record-level reason catalog (six codes) and evidence-level diagnostic catalog (ten codes plus empty) are distinct.
- **U-8 (isolation level) remains OPEN.** Physical Design Freeze **NO**. Global Implementation Authorization **NO-GO**. **WP-C implementation is not authorized**; WP-D/WP-E not started.
- Documentation only; no code, migration, SQL, test, CI or workflow. Nothing implemented.

---

## LOG-931 — architecture review corrections applied (2026-12-15)

> **Historical status note (added 2026-12-16):** the statements below that Q-13 is open and a blocking precondition describe the status **at the time of the initial LOG-931 recording** and are preserved as history. **Q-13 was resolved by the owner in LOG-932 (decision dated 2026-12-15)** with five stable Port reason codes (`LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md` §8.1). The **LOG-932 entry at the top of this document is the authoritative statement of current status.** This note is **not** an authorization to implement WP-C: Physical Design Freeze remains NO, Global Implementation Authorization remains NO-GO, and WP-C implementation is not authorized.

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

## LOG-930 — Mission Planning Record and Rejection Audit Design (2026-12-15)

- **Canonical document:** `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` (WP-C design preflight; proposal, nothing implemented).
- Covers the Planning Record/Evidence schema, O-10 rejection persistence, O-08 compatibility analysis, append-only limits, migration `0016` plan, lock-order risks and open questions Q-1..Q-14, including the LOG-941-D1 Store eligibility observation fields.
- Documentation only; no code, migration, SQL, test, CI or workflow ran.

---

## LOG-929 — Read Port Contract Design: decisions recorded (2026-12-15)

- **Updated canonical document:** `LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md` (§14.4 decision record, §14.5 deferred requirements).
- Records U-1..U-9 (U-8 open) and two clarifications; contract remains a design, nothing implemented.
- Documentation only; no code, schema, migration, test, CI, command, SQL or workflow was changed or run.

---

## LOG-929 — Stores Readiness Read Port Contract Design (2026-12-15)

**Historical status note (reconciled 2026-12-15):** the entry below is the initial proposal. Its wording that the contract, U-1..U-9 or the open questions await architecture review is historical; the section above (and §14.4 of the design) is the current authority.

- **New canonical document:** `LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md`.
- Contract proposal for the Stores-owned readiness Read Port: typed input and output, exact-generation rules, latest-revision semantics, failure semantics, non-locking and lock-order analysis, privacy, acceptance criteria and open questions U-1..U-9.
- Proposal only; nothing implemented. No code, schema, migration, test, CI, command, SQL or workflow was changed or run.

---

## LOG-928 WP-A — Decision Record for Mission Creation Entry Point (2026-12-15)

- **Updated canonical document:** `LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md` (§8.4 decision record, §7 work-package sequence).
- Classifies O-01..O-12 as decided, decided with design remaining, deferred, or requirement recorded; amends the LOG-846 lock-phase target for `MISSION_PLAN_CREATE` (reconciliation pending in WP-D).
- Documentation only; nothing implemented. No code, schema, migration, test, CI, command, SQL, workflow or production action.

---

## LOG-928 — Mission Orchestration and Operational Entry-Point Design (2026-12-15)

**Historical status note (reconciled 2026-12-15, WP-A):** this is the initial design-stage entry. Wording below that treats the proposals or the O-01..O-12 questions as awaiting architect approval is historical; the LOG-928 WP-A section above (and §8.4 of the design) is the current authority. WP-A was documentation only; nothing is implemented.

- **New canonical document:** `LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md`.
- Design proposal for the operator-triggered V1 Mission creation path, with verified current-state findings, design/code discrepancies, lock-order reasoning, a not-executed test specification and open architect questions.
- Proposals only; nothing implemented. No application code, schema or migration changed; no tests, CI, commands, SQL, database or production operations were run.

---

## LOG-926 — Repository-Wide Logistics Status and Progress Audit (2026-12-15)

- **New canonical audit:** LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md.
- Records the current implementation stage, repository inventory, implemented Logistics core, operational and product gaps, test/CI evidence boundaries, governance gates and prioritized next sequence.
- Clarifies that Logistics core implementation exists but the full end-to-end order-to-recipient-delivery vertical slice is incomplete.
- Reconciles stale status overlays without discarding historical decisions or proof records.
- No application code, schema or migration changed; no tests, CI, commands, SQL, database or production operations were run.

---

## LOG-925 — DeliveryProof Source and Authority Preflight (2026-12-15)

- **New canonical document:** `LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md`.
- Reconciles current source with prior recipient/Identity/OTP/Notification decisions and maps authority for recipient snapshot, delegate grant, current Custody holder, Notification, DeliveryProof and Orders completion acknowledgement.
- Confirms key source gaps and P0 owner/source prerequisites before LOG-926 design; no implementation or test authorization is implied.
- Read-only documentation/source audit; no tests, CI, application code or schema changed.

---

## LOG-924 — End-to-End Logistics Acceptance Map (2026-12-15)

- **New canonical document:** `LOG-924_END_TO_END_LOGISTICS_ACCEPTANCE_MAP.md`.
- Defines the single-VendorOrder-generation / single-Shipment acceptance unit, stage and domain-owner matrix, evidence requirements, invariants, negative/recovery cases, caller/provider prerequisites and prioritized work packages.
- Follow-up: LOG-925 source/authority preflight for DeliveryProof dependencies; no implementation or test authorization is implied.
- Documentation-only; no tests, CI, application code or schema changed.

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
**LATEST LOG-921 IMPLEMENTATION CHECKPOINT — 2026-12-13:** Owner-approved C4/S.3 implementation is on branch `cloud/log-921-c4-user-delete-ownership-transfer`. Added `accounts/tests_log921.py` with two focused real-path cases (UserAdmin delete-confirmation POST vs real ownership transfer, plus transfer-first PROTECT negative control) and `.github/workflows/log-921-c4-user-delete-ownership-transfer.yml`, manual-only/main-only with exact scope `log-921-c4-user-delete-ownership-transfer`, audited source manifest, disposable PostgreSQL 18/PostGIS, reciprocal wait/lock evidence and verbose server-log validation. No tests, SQL, Django commands, migrations, database connections or workflow dispatches were run. PR [#66](https://github.com/reza-7367/LOGISTICS/pull/66) is merged to `main` at `4e84fa4d6a7f7fd0bf8851783a1ed1dee65f4c64`; runtime qualification is still OPEN and needs separate exact owner approval. See [LOG-921](LOG-921_C4_S3_USER_DELETE_OWNERSHIP_TRANSFER_SOURCE_AUDIT_AND_RUNTIME_PROPOSAL.md).

**LATEST LOG-920 POST-REMEDIATION RUNTIME QUALIFICATION — 2026-12-13:** Manual workflow run [49146338690](https://github.com/reza-7367/LOGISTICS/actions/runs/49146338690) completed successfully on `main` commit `6d1e6d988ee3119e8e23c1618433fea875d6ee4d` (workflow_dispatch; exact scope `log-920-two-real-membership-admin-races`). Job `membership-admin-lock-graph` succeeded. Both exact real-path tests passed (2/2; exit code 0) on disposable PostgreSQL 18.6/PostGIS. Structured evidence contains exactly two PASS records, `evidence_complete=true`, no validation errors, and all artifact SHA-256 checks passed. Case A (membership service gets Store first): Admin deletion waited on the membership worker's Store lock (exact blocker PID 162); membership committed before deletion; Admin then deleted the Store. Case B (Admin gets Store first): membership worker waited on Admin's Store lock (exact blocker PID 166); after Admin deletion committed, membership returned the expected `Store.DoesNotExist`. Both schedules captured the intermediate OWNER-row barrier wait, distinct backend PIDs, READ COMMITTED on all three connections, PostgreSQL Lock/transactionid wait evidence, no SQLSTATE/40P01, all final invariants true, and worker connections closed. Artifact ID `16689378931`; ZIP SHA-256 `89d6324374955698b4b284e54fc123e46549ca313c079d8563855ed4fb33c470`. **Disposition:** C3/S.2 is runtime-qualified and CLOSED for these two named READ COMMITTED schedules only. This does not prove global absence of Store deadlocks, qualify REPEATABLE READ for this pair, or close C4/S.3, O1/global writer inventory, Physical Design Freeze, deployment/production-role qualification or Global Implementation Authorization. PostgreSQL emitted a non-fatal GDAL 3.8.4 security warning (3.9+ recommended); all workflow steps and evidence validation passed.

**LATEST LOG-920 POST-MERGE CHECKPOINT — 2026-12-13:** PR [#65](https://github.com/reza-7367/LOGISTICS/pull/65) merged into `main` at `82529f037617fe2fc9844449b60ef0e540e34272`. The two focused real-path membership/Admin deletion races are in `stores/tests_log920.py`; the dedicated manual-only workflow is [.github/workflows/log-920-membership-admin-lock-graph.yml](.github/workflows/log-920-membership-admin-lock-graph.yml), with exact scope `log-920-two-real-membership-admin-races`. It uses disposable PostgreSQL 18/PostGIS and validates both app lock-winner orders, exact blocker evidence, outcomes and worker cleanup. **No tests or workflow were run.** C3 is source-aligned and implementation-ready, but post-fix membership runtime qualification remains OPEN pending a separate explicit owner approval for one exact manual run. See [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md).

**LATEST LOG-920 IMPLEMENTATION CHECKPOINT — 2026-12-13:** On baseline `b336b8b15d62f6f2f97bbaeaaa00cd470710bbcc`, the C3 post-remediation qualification harness is now implemented on branch `cloud/log-920-c3-membership-admin-races`: `stores/tests_log920.py` contains two real-path schedules invoking `add_store_member()` and registered `StoreAdmin.delete_model()` in both lock-winner orders; `.github/workflows/log-920-membership-admin-lock-graph.yml` is manual-only with exact scope `log-920-two-real-membership-admin-races`, disposable PostgreSQL 18/PostGIS, blocker/wait/invariant validation and evidence artifact. The tests use a third transaction holding the OWNER membership row as a deterministic barrier, while observing the real app workers' blocker edges. No tests, Django commands, SQL, database connections or workflow dispatches were run. Runtime qualification remains OPEN; a separate owner approval is required to dispatch the exact workflow after merge. See [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md).

**PREVIOUS LOG-920 SOURCE AUDIT CHECKPOINT — 2026-12-13:** Read-only source audit on main `89aaff22cf630fd87c8a71be438c4f2c6c77efd7` found the LOG-902/LOG-915 Store-first deletion remediation already implemented: both StoreAdmin callbacks delegate to `delete_stores()`, which locks Stores in ascending PK order before VendorOrder history checks and Collector deletion; membership writers lock Store before OWNER membership. The original C3 Run #5 deadlock is pre-fix evidence. LOG-915's historical lifecycle run and LOG-918 Checkout/delete runs do not test post-fix real `add_store_member()` vs StoreAdmin deletion. C3 source alignment is confirmed, but its exact post-fix membership pair remains runtime-unqualified. No tests, SQL, Django commands, database connections or workflows were run. This was the initial source-audit checkpoint and is superseded by the implementation checkpoint above; the remaining gate is a separately approved post-merge manual runtime qualification. See [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md). Physical Design Freeze NO; Global Implementation Authorization NO-GO.

**LATEST LOG-919 CHECKPOINT — 2026-12-13:** LOG-918 is now CLOSED for its exact four real-path READ COMMITTED Checkout interleavings and two named lifecycle regressions. Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282), tested commit `531f60a6975c94f998af719732231470085db459`, passed all six tests; all four structured race records passed with distinct backend PIDs, expected `pg_blocking_pids()` blockers and final invariants. Two Checkout/StoreAdmin deletion races and two Checkout/fulfillment-authorization races showed expected one-way serialization; no deadlock occurred in these four tested cases. This does not qualify real-path REPEATABLE READ, full Admin HTTP confirmation UI, production or the global lock graph. LOG-919 reconciles prior exact-scope proofs: Checkout/Review (LOG-889/896), Checkout/add/reactivate membership (LOG-897), and real StoreAdmin Collector/add_store_member (C3/S.2, LOG-901 Run #5) each have a separate controlled PostgreSQL `40P01` deadlock proof. Return Inspection/receipt remains one-way serialization for its tested pair (LOG-898/899); LOG-916's Order/VendorOrder source finding remains bounded. C3/S.2 now requires remediation design; C4/S.3 remains deferred; O1/global writer inventory remains open. No tests or workflows were run for LOG-919. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-919](LOG-919_POST_LOG918_LOCK_GRAPH_EVIDENCE_RECONCILIATION.md).

**LATEST LOG-918 CHECKPOINT — 2026-12-13:** A focused manual-only PostgreSQL proposal is prepared for four real-path serialization cases: real Checkout vs StoreAdmin deletion in both lock orders, and real Checkout vs the existing Order-first fulfillment authorization service in both lock orders. Exact proposed labels are `orders.tests.CheckoutStoreLockGraphConcurrencyTests` plus the two directly related `StoreOrderDeleteRaceTests` regression labels (six cases total). The tests must prove the intended blocker with `pg_blocking_pids`, distinct backend PIDs, transaction isolation and final invariants. READ COMMITTED is the only proposed real-path qualification; existing REPEATABLE READ coverage remains helper-level only. Test code and dedicated manual-only workflow are not implemented; no tests/workflows were run or dispatched. Explicit approval for the exact run is still required under `AGENTS.md` / LOG-857. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md`.

**PREVIOUS LOG-917 CHECKPOINT — 2026-12-13:** Policy reconciliation found that `.github/workflows/log-915-store-lifecycle-postgres-tests.yml` had automatic `push` and `pull_request` triggers, contrary to `AGENTS.md` / LOG-857 manual-only CI policy. Historical run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) succeeded on commit `6105e7590b9cdb974afafad48d4d52e6f119bdd7` but was triggered by `pull_request`. Its exact scope included Django checks, migration drift, disposable PostgreSQL migrations/runtime-role grant-template validation, `stores.tests_lifecycle`, and `stores.tests orders.tests`. The lifecycle suite's Store/delete race tests qualify the helper-level writer/delete interleaving and stale `REPEATABLE READ` row-version failure, not an end-to-end real Checkout wait graph or production configuration. This PR removes automatic triggers and retains only `workflow_dispatch`; no workflow was dispatched or rerun. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md`.

**PREVIOUS LOG-916 CHECKPOINT — 2026-12-13:** Read-only source audit on post-LOG-915 main `b3bbf9a73cf67423351bffa275512c19b65513f8` reviewed Checkout, payment/cancellation, VendorOrder status, fulfillment authorization, Store readiness/receipt/handover, lifecycle transition and StoreAdmin deletion paths. No new Order/VendorOrder/Store deadlock is proven by source: Checkout locks Store(s) then creates new Order/VendorOrder rows, while inspected order-first services lock existing Order→VendorOrder→Store rows; the apparent order inversion lacks a shared existing Order/VendorOrder edge. Store deletion and Checkout serialize on Store and the deletion guard rejects Stores with any VendorOrder. This is bounded source reasoning, not a runtime wait-graph proof or exhaustive writer inventory. Post-merge Checkout/delete and Store/User runtime qualification remains open; no tests/workflows were run. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md`.

**HISTORICAL LOG-914 BASELINE — superseded by LOG-915 and LOG-916:** Static qualification against pinned Django 6.1.3 confirms `on_delete=SET_NULL` schedules a Collector SQL UPDATE before parent deletion, inside the Collector's same-alias atomic transaction; Collector obtains related rows through the model `_base_manager` and uses its `QuerySet.update()` path. Therefore the event row trigger must inspect every UPDATE, and a guarded default manager must not break Collector's base-manager path. Current settings default missing `DB_USER` to `postgres`; production runtime identity must be explicit/fail-closed. StoreLifecycleEvent/lifecycle fields are not implemented; StoreAdmin still has default delete paths and checkout lacks Store-first locking. Static/doc-only audit; no code, tests, SQL, migrations, DB connections, catalog queries, Django commands, workflows or runtime experiments. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md`.


> **LATEST O1 CHECKPOINT — LOG-899:** [LOG-898 run 48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) passed with exact-scope one-way serialization evidence. [LOG-899 source audit](LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md) found no reverse Order edge in the reviewed Inspection service path. S10/P1 remains open as a lock-scope/business-invariant question; O1 and C3/C4 remain open.
> **LATEST C3/C4 CHECKPOINT — LOG-900:** [LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md](LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md) records the current StoreAdmin/UserAdmin Collector paths and E0/E1 FK evidence. C3 and C4 remain conditional candidates; no runtime deadlock is proven. C3/S.2 proposal is next; C4/S.3 follows.

# Logistics Documentation Index

**Repository:** reza-7367/LOGISTICS (reza-bagheri66/LOGISTICS is historical provenance)  
**Branch:** main  
**Purpose:** single entry point for all Logistics architecture, owner decisions, implementation evidence, supporting specifications and Cloud handoff instructions.

## 0. Start here — current working set

Use these documents in this order; supporting LOG/session files below are evidence and detail, not competing current status pages.

1. [README-LOGISTICS.md](README-LOGISTICS.md) — short project introduction, ownership boundaries, current stage and working rules.
2. [LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md](LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md) — latest repository-wide assessment: what is implemented, what is missing and the recommended execution sequence.
3. [LOGISTICS_ROADMAP.md](LOGISTICS_ROADMAP.md) — current work order and gates.
4. [LOGISTICS_IMPLEMENTATION_STATUS.md](LOGISTICS_IMPLEMENTATION_STATUS.md) — current source/implementation status and the exact evidence recorded so far.
5. [LOGISTICS_DECISION_LOG.md](LOGISTICS_DECISION_LOG.md) — binding owner decisions; this is not a substitute for source or runtime evidence.
6. [LOG-924_END_TO_END_LOGISTICS_ACCEPTANCE_MAP.md](LOG-924_END_TO_END_LOGISTICS_ACCEPTANCE_MAP.md) and [LOG-923_END_TO_END_LOGISTICS_FLOW_AUDIT.md](LOG-923_END_TO_END_LOGISTICS_FLOW_AUDIT.md) — current end-to-end target and source-derived current flow.
7. [LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md](LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md) — focused evidence/authority preflight for final delivery proof; a supporting slice of the wider Logistics project, not the whole roadmap.
8. [LOGISTICS_ARCHITECTURE.md](LOGISTICS_ARCHITECTURE.md), [LOGISTICS_DATA_MODEL.md](LOGISTICS_DATA_MODEL.md), [LOGISTICS_INTEGRATION_CONTRACTS.md](LOGISTICS_INTEGRATION_CONTRACTS.md) and [LOGISTICS_PROJECT_STRUCTURE.md](LOGISTICS_PROJECT_STRUCTURE.md) — stable design authorities and ownership rules.
9. [CANONICAL_PROOF_TRACEABILITY_INDEX.md](CANONICAL_PROOF_TRACEABILITY_INDEX.md), [LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md](LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md) and [PHYSICAL_DESIGN_READINESS_MATRIX.md](PHYSICAL_DESIGN_READINESS_MATRIX.md) — proof catalogues and readiness gates, not current work queues.
10. [LOGISTICS_CLOUD_HANDOFF.md](LOGISTICS_CLOUD_HANDOFF.md) and [AGENTS.md](AGENTS.md) — mandatory execution rules and active handoff.

**Authority rule:** if an older session or support record conflicts with current state, preserve it as historical evidence and follow the current Decision Log, Implementation Status and Roadmap. Do not silently rewrite old test results, owner decisions or proof IDs.

**File-location rule:** retain current Logistics documentation at repository root as required by the existing root-only policy. Do not move or rename historical evidence simply to make the tree look smaller; update this index instead.


## 1. Canonical control documents

- [LOG-923_END_TO_END_LOGISTICS_FLOW_AUDIT.md](LOG-923_END_TO_END_LOGISTICS_FLOW_AUDIT.md) — current read-only source map from Orders authorization through Shipment, Mission, Assignment, Pickup/Custody, and the missing final-delivery/Tracking/Return integration gates.

- [LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md) — C3 source audit, implemented two-direction real-path membership/Admin race harness, manual-only workflow and remaining runtime gate.
- [LOG-921_C4_S3_USER_DELETE_OWNERSHIP_TRANSFER_SOURCE_AUDIT_AND_RUNTIME_PROPOSAL.md](LOG-921_C4_S3_USER_DELETE_OWNERSHIP_TRANSFER_SOURCE_AUDIT_AND_RUNTIME_PROPOSAL.md) — post-C3 bounded C4 source audit, UserAdmin/ownership-transfer lock hypothesis, strict fixture exclusions, real-path runtime proposal and owner-approval gates.
- `accounts/tests_log921.py` — two focused C4 tests: real registered UserAdmin delete endpoint versus real ownership-transfer service, and the transfer-first PROTECT negative control.
- Workflow: `.github/workflows/log-921-c4-user-delete-ownership-transfer.yml` — manual-only, main-only, exact scope `log-921-c4-user-delete-ownership-transfer`, disposable PostgreSQL 18/PostGIS, source-manifest guard and reciprocal deadlock evidence validation.


- [LOG-919_POST_LOG918_LOCK_GRAPH_EVIDENCE_RECONCILIATION.md](LOG-919_POST_LOG918_LOCK_GRAPH_EVIDENCE_RECONCILIATION.md) — consolidated post-LOG-918 classification of exact deadlock proofs, one-way serialization evidence, bounded source findings, open C3/C4/O1/S10 questions and next remediation-design gate.

- [LOG-897_O1_MEMBERSHIP_AND_RETURN_INSPECTION_EVIDENCE_PLAN.md](LOG-897_O1_MEMBERSHIP_AND_RETURN_INSPECTION_EVIDENCE_PLAN.md) — source-level O1 plan, owner-approved Harness/Workflow scope and execution history.
- [LOG-897_RUN1_FAILURE_AUDIT.md](LOG-897_RUN1_FAILURE_AUDIT.md) — independent Run #1 artifact/log audit: setup and 51 migrations passed; both membership cases stopped before FK staging; SQL audit failed outside atomic; bounded correction scope and no-deadlock conclusion.
- Workflow: `.github/workflows/wp02-log897-membership-return-inspection.yml` — manual-only, main-only, disposable PostgreSQL; no automatic dispatch.
- Harness: `.github/scripts/wp02_log897_membership_return_inspection.py` — two independent real Checkout + add/reactivate Store-member cases and return-inspection SQL/EXPLAIN without ANALYZE. Run #1 failed before lock testing; harness-only correction merged via [PR #29](https://github.com/reza-7367/LOGISTICS/pull/29).
- [LOG-896_LOG889_RUN5_INDEPENDENT_EVIDENCE_AUDIT.md](LOG-896_LOG889_RUN5_INDEPENDENT_EVIDENCE_AUDIT.md) — independently verified fifth manual run: structured reciprocal-wait protocol PASS, PostgreSQL `40P01`, both `55P03` probes, artifact digest and seven payload checksums, and explicit controlled-interleaving limitation.
- [LOG-891_LOG889_SECOND_RUN_EVIDENCE_AND_HARNESS_TIMING_CORRECTION.md](LOG-891_LOG889_SECOND_RUN_EVIDENCE_AND_HARNESS_TIMING_CORRECTION.md) — second LOG-889 run: PostgreSQL `40P01` proof, observer timeout/cleanup-marker diagnosis, verified artifact and bounded harness correction.
- [LOG-890_LOG889_HARNESS_COORDINATION_FAILURE_ANALYSIS.md](LOG-890_LOG889_HARNESS_COORDINATION_FAILURE_ANALYSIS.md) — first LOG-889 run evidence reconciliation, observer/pause coordination failure, PID-scoped harness correction, and next manual-dispatch gate.
- [LOG-889_RECIPROCAL_DEADLOCK_EXPERIMENT_DESIGN.md](LOG-889_RECIPROCAL_DEADLOCK_EXPERIMENT_DESIGN.md) — bounded reciprocal deadlock experiment design, real application entrypoints, controlled interleaving protocol, acceptance classifications, safety boundary and manual-dispatch instructions.
- Workflow: `.github/workflows/wp02-log889-reciprocal-deadlock-reproduction.yml` (manual-only, main-only, disposable PostgreSQL).
- Harness: `.github/scripts/wp02_log889_reciprocal_deadlock.py` (real Checkout + real Store review service; captures blocker graph, locks, SQLSTATE and cleanup). Merged to `main` via PR #17; observer/coordination corrections were merged through PRs #20, #21 and #23. LOG-889 run #4 (`48301763215`) and run #5 (`48307525286`) both completed the corrected structured protocol and independently proved the reciprocal deadlock for the exact controlled interleaving; run #5 artifact `16286236924` and all seven payload checksums are verified. See LOG-894 and LOG-896. The workflow remains manual-only and main-only; no automatic dispatch.

- [README-LOGISTICS.md](README-LOGISTICS.md) — concise project entry point.
- [LOGISTICS_DECISION_LOG.md](LOGISTICS_DECISION_LOG.md) — binding owner decisions and current dispositions.
- [LOGISTICS_IMPLEMENTATION_STATUS.md](LOGISTICS_IMPLEMENTATION_STATUS.md) — implemented behavior, exact evidence, remaining gaps and readiness.
- [LOGISTICS_ROADMAP.md](LOGISTICS_ROADMAP.md) — current gates, execution sequence and next bounded work package.
- [LOGISTICS_ARCHITECTURE.md](LOGISTICS_ARCHITECTURE.md) — domain boundaries, ownership and invariants.
- [LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md](LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md) — C1 deadlock diagnosis, Product Owner-approved narrow `FOR NO KEY UPDATE` design, and separate implementation/validation gates.
- [LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md](LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md) — owner authorizations, merged narrow C1 implementation (PR #5), exact-scope C1/E0 runtime evidence, and remaining LOG-870 blockers.
- [LOG-871_C2_C3_C4_O1_READ_ONLY_RECONCILIATION.md](LOG-871_C2_C3_C4_O1_READ_ONLY_RECONCILIATION.md) — current-source reconciliation, lock-edge hypotheses, preconditions and minimum evidence for C2/C3/C4/O1.
- [LOG-872_BOUNDED_FK_TRIGGER_AND_O1_EVIDENCE_PLAN.md](LOG-872_BOUNDED_FK_TRIGGER_AND_O1_EVIDENCE_PLAN.md) — exact current-schema FK/RI-trigger scope, O1 SQL/EXPLAIN requirements, acceptance criteria and separate authorization gates.
- [LOG-880_PG_STAT_ACTIVITY_SNAPSHOT_CORRECTION.md](LOG-880_PG_STAT_ACTIVITY_SNAPSHOT_CORRECTION.md) — A5 run `48002865210` runtime audit, PostgreSQL statistics-snapshot root cause, narrow harness correction, validation limits and next execution gate.
- [LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md](LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md) — corrected A5 run `48053725462`, independently verified artifact/digest and all 29 checksums, both reciprocal schedule observations, bounded Store-before-User conclusion, cleanup evidence and remaining O1 limits.
- [LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md](LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md) — read-only comparison of the bounded A5 review-query result with Store edit/member/ownership writers and Checkout's deferred User/Store FK path; records the conditional reverse-edge gap.
- [LOG-883_A4_EXECUTION_HARNESS.md](LOG-883_A4_EXECUTION_HARNESS.md) — owner authorization, exact two-case A4 scope, manual-only workflow/harness preparation, evidence contract, execution status and dispatch boundary.
- [LOG-884_A4_HARNESS_CORRECTION.md](LOG-884_A4_HARNESS_CORRECTION.md) — first A4 run failure analysis, signed-cookie session correction, null-safe reporting fix, unchanged 47-migration boundary and manual rerun gate.
- [LOG-885_A4_CART_SESSION_CORRECTION.md](LOG-885_A4_CART_SESSION_CORRECTION.md) — second A4 run analysis: signed-cookie cart mutation was not carried into the request; cache-backed harness session and pre-request cart round-trip assertion, with unchanged application/schema boundary.
- [LOG-886_A4_SCHEMA_CLOSURE_CORRECTION.md](LOG-886_A4_SCHEMA_CLOSURE_CORRECTION.md) — third A4 run `48122390961` analysis: missing Accounts `UserAddress.location` because the A4 schema stopped at `accounts.0001`; dedicated 51-migration A4 manifest and disposable-only schema correction, preserving the original 47-migration base.
- [LOG-888_A4_A5_CROSS_WORKFLOW_LOCK_GRAPH_RECONCILIATION.md](LOG-888_A4_A5_CROSS_WORKFLOW_LOCK_GRAPH_RECONCILIATION.md) — read-only exact cross-workflow lock-graph reconciliation: real review service + Checkout source, bounded A4/A5 runtime edges, same-user/Store preconditions, candidate cycle and reciprocal-test gate.
- [LOG-887_A4_RUNTIME_OBSERVATION_AUDIT.md](LOG-887_A4_RUNTIME_OBSERVATION_AUDIT.md) — successful A4 run `48127446049`: both Checkout variants waited at COMMIT behind Store while holding a conflicting buyer-User lock (`55P03` NOWAIT); C2 closed for exact scope and opposing A4/A5 lock prefixes recorded as a deadlock candidate, not a reproduced deadlock.
- [LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md](LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md) — two-session reciprocal O1/A5 protocol, acceptance rules and §16 LOG-881 runtime disposition (A5 accepted for the exact bounded query/fixture/plan; broader O1 review remains open).
- [LOG-874_A5_EXECUTION_PROPOSAL.md](LOG-874_A5_EXECUTION_PROPOSAL.md) — Cloud's owner-review proposal for the manual PostgreSQL 18.6 A5 workflow, two schedules, disposable databases, artifact plan and requested permissions.
- [LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md](LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md) (implementation record in §6: PR #8, branch `cloud/log-874-a5-lock-footprint`, commit `6885c44…`, four additive files, not merged, not dispatched) — architecture review, required evidence corrections, §7 PR #8 static audit (rollback evidence P1 and two P2 items), §8 Cloud correction record (commit `a7bf6d9…`), §9 second static re-review (two P2 cleanup/timeout findings remain; PR not ready for merge), §16 third-review P2-A correction record (commit `aa29b0e…`: kill-after from full teardown budget, completion marker, fail-closed), §15 Cloud correction record (commit `d8ced1b…`: timeout/template corrections), §16 third static re-review (template cleanup addressed; timeout grace remained insufficient), §17 fourth static re-review (P2-A/P2-B addressed in static review; runtime validation and owner gates remain open), and staged authorization recommendation.
- [LOGISTICS_DATA_MODEL.md](LOGISTICS_DATA_MODEL.md) — logical entities, relationships and data invariants.
- [LOGISTICS_INTEGRATION_CONTRACTS.md](LOGISTICS_INTEGRATION_CONTRACTS.md) — cross-domain contracts and ownership.
- [LOGISTICS_PROJECT_STRUCTURE.md](LOGISTICS_PROJECT_STRUCTURE.md) — approved one-app modular-monolith structure.
- [LOGISTICS_CLOUD_HANDOFF.md](LOGISTICS_CLOUD_HANDOFF.md) — mandatory Cloud reading order, constraints and active work instruction.
- [AGENTS.md](AGENTS.md) — repository-wide execution and owner-controlled test policy.
- [LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md](LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md) — PostgreSQL catalog, Orders SQL and LOG-856 qualification evidence.
- [LOGISTICS_REPOSITORY_DOCUMENT_CONTROL_INDEX.md](LOGISTICS_REPOSITORY_DOCUMENT_CONTROL_INDEX.md) — document authority, precedence and historical provenance.
- [LOGISTICS_IMPLEMENTATION_ENTRY_CRITERIA.md](LOGISTICS_IMPLEMENTATION_ENTRY_CRITERIA.md) — entry and authorization criteria.
- [LOG-855_IMPLEMENTATION_PACKAGE.md](LOG-855_IMPLEMENTATION_PACKAGE.md) — completed LOG-855 implementation and acceptance evidence.
- [LOGISTICS_ASSIGNMENT_CLOSURE_CONTRACT.md](LOGISTICS_ASSIGNMENT_CLOSURE_CONTRACT.md) — Assignment closure boundary and constraints.
- [LOGISTICS_V1_SESSION_04_26_ONE_TIME_CLOSURE_EXECUTION_PLAN.md](LOGISTICS_V1_SESSION_04_26_ONE_TIME_CLOSURE_EXECUTION_PLAN.md) — one-time evidence and gate closure record; use the current Roadmap/Cloud Handoff for active work.

## 1A. Current validation evidence\n\n- LOG-870 C1: run `47668831836`, passed for its exact two-connection schedule.\n- LOG-870 E0: run `47670969718`, passed; artifact `15996627652` records the exact Vendor-to-User FK and Vendor.user_id unique index from the pinned 47-migration disposable schema. Full evidence and limitations are recorded in `LOGISTICS_IMPLEMENTATION_STATUS.md` and `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.\n\n## 1G. LOG-888 A4/A5 cross-workflow lock graph

- [LOG-888_A4_A5_CROSS_WORKFLOW_LOCK_GRAPH_RECONCILIATION.md](LOG-888_A4_A5_CROSS_WORKFLOW_LOCK_GRAPH_RECONCILIATION.md) — exact A4/A5 source + artifact reconciliation; records the candidate Checkout User→Store and review Store→submitter User cycle without claiming a reproduced deadlock.
- Current disposition: A4/C2 and A5 CLOSED only for their exact evidence scopes; cross-workflow candidate documented; O1 broader writer inventory OPEN; reciprocal disposable-PostgreSQL reproduction requires separate owner authorization.

## 1F. LOG-882 O1 source reconciliation

- [LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md](LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md) — current-main source baseline, exact source blob identities, bounded A5 interpretation, Store-first service prefixes, Checkout's unresolved deferred-FK ordering, explicit limitations and A4 next-step authorization boundary.
- Current disposition: A5 CLOSED for its exact protocol scope; O1 OPEN / EVIDENCE-FIRST; C2 Checkout ordering OPEN. No ORM change, A4 execution or broader implementation authorization follows from this read-only audit.

## 2. Supporting specifications retained at repository root

The following records were promoted without content reduction from the former `معماری/لجستیک/آرشیو/2026-12-02-documentation-consolidation/` working set because canonical root documents cite them or depend on their detailed clauses. They are supporting records; they do not supersede later owner decisions, the current Decision Disposition Register, Implementation Status or Roadmap. Point-in-time source audits and session records must be interpreted with their recorded baseline and date.

### Architecture and source audits

- [LOGISTICS_V1_MODULAR_ARCHITECTURE.md](LOGISTICS_V1_MODULAR_ARCHITECTURE.md)
- [LOGISTICS_V1_ORDERS_STORES_SOURCE_AUDIT.md](LOGISTICS_V1_ORDERS_STORES_SOURCE_AUDIT.md)
- [LOGISTICS_V1_ACCOUNTS_NOTIFICATIONS_SUPPORT_AUDIT.md](LOGISTICS_V1_ACCOUNTS_NOTIFICATIONS_SUPPORT_AUDIT.md)
- [LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md](LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md)
- [LOGISTICS_V1_ACCOUNTING_INTEGRATION_SOURCE_AUDIT.md](LOGISTICS_V1_ACCOUNTING_INTEGRATION_SOURCE_AUDIT.md)

### Orders, Stores, identity and cross-domain contracts

- [LOGISTICS_V1_ORDERS_SHIPMENT_CONTRACT.md](LOGISTICS_V1_ORDERS_SHIPMENT_CONTRACT.md)
- [LOGISTICS_V1_PICKUP_CANCELLATION_CUSTODY_CONTRACT.md](LOGISTICS_V1_PICKUP_CANCELLATION_CUSTODY_CONTRACT.md)
- [LOGISTICS_V1_RETURN_STOCK_DISPOSITION_CONTRACT.md](LOGISTICS_V1_RETURN_STOCK_DISPOSITION_CONTRACT.md)
- [LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md](LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md)
- [LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md)
- [LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md)
- [LOGISTICS_V1_CROSS_APP_CONTRACT_RECONCILIATION.md](LOGISTICS_V1_CROSS_APP_CONTRACT_RECONCILIATION.md)
- [LOGISTICS_V1_CROSS_APP_REVIEW_REGISTER.md](LOGISTICS_V1_CROSS_APP_REVIEW_REGISTER.md)
- [LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md](LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md)

### Courier Finance specifications

- [LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md](LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md)
- [LOGISTICS_V1_COURIER_EARNING_POLICY.md](LOGISTICS_V1_COURIER_EARNING_POLICY.md)
- [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md)
- [LOGISTICS_V1_COURIER_LEDGER_DESIGN.md](LOGISTICS_V1_COURIER_LEDGER_DESIGN.md)
- [LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md)
- [LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_CONTROL.md](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_CONTROL.md)
- [LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md](LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md)
- [LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md](LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md)

### Facility, custody, lifecycle and closure records

- [LOGISTICS_V1_SESSION_02_93_FACILITY_RELATIONSHIPS_AND_LIFECYCLE_SEMANTICS.md](LOGISTICS_V1_SESSION_02_93_FACILITY_RELATIONSHIPS_AND_LIFECYCLE_SEMANTICS.md)
- [LOGISTICS_V1_SESSION_02_94_FACILITY_RELATIONSHIP_SOURCE_ISSUER_AUTHORITY_CONTRACTS.md](LOGISTICS_V1_SESSION_02_94_FACILITY_RELATIONSHIP_SOURCE_ISSUER_AUTHORITY_CONTRACTS.md)
- [LOGISTICS_V1_SESSION_02_95_FACILITY_RELATIONSHIP_DECISIONS_AND_OPERATIONAL_AUTHORIZATION.md](LOGISTICS_V1_SESSION_02_95_FACILITY_RELATIONSHIP_DECISIONS_AND_OPERATIONAL_AUTHORIZATION.md)
- [LOGISTICS_V1_SESSION_02_96_MISSION_ASSIGNMENT_EXECUTION_AND_COMMAND_CONTRACTS.md](LOGISTICS_V1_SESSION_02_96_MISSION_ASSIGNMENT_EXECUTION_AND_COMMAND_CONTRACTS.md)
- [LOGISTICS_V1_SESSION_02_97_P0_CROSS_APP_CONTRACT_RECONCILIATION_AND_EVIDENCE_GATES.md](LOGISTICS_V1_SESSION_02_97_P0_CROSS_APP_CONTRACT_RECONCILIATION_AND_EVIDENCE_GATES.md)
- [LOGISTICS_V1_SESSION_03_00_EVIDENCE_DISPATCH_AND_IMPLEMENTATION_TARGET_PREFLIGHT.md](LOGISTICS_V1_SESSION_03_00_EVIDENCE_DISPATCH_AND_IMPLEMENTATION_TARGET_PREFLIGHT.md)
- [LOGISTICS_V1_SESSION_03_01_H4_EXECUTE_GO_NO_GO_AND_EVIDENCE_CLOSURE_CHECKLIST.md](LOGISTICS_V1_SESSION_03_01_H4_EXECUTE_GO_NO_GO_AND_EVIDENCE_CLOSURE_CHECKLIST.md)
- [LOGISTICS_V1_SESSION_03_10_FACILITY_IDENTITY_CUSTODYUNIT_HOLD_CANONICAL_CONSISTENCY.md](LOGISTICS_V1_SESSION_03_10_FACILITY_IDENTITY_CUSTODYUNIT_HOLD_CANONICAL_CONSISTENCY.md)
- [LOGISTICS_V1_SESSION_03_11_FACILITY_MISSION_ASSIGNMENT_STOP_CONSISTENCY.md](LOGISTICS_V1_SESSION_03_11_FACILITY_MISSION_ASSIGNMENT_STOP_CONSISTENCY.md)
- [LOGISTICS_V1_SESSION_03_12_FACILITY_AUTHORITY_REVOCATION_ACTIVE_ASSIGNMENT_CUSTODY_CONSISTENCY.md](LOGISTICS_V1_SESSION_03_12_FACILITY_AUTHORITY_REVOCATION_ACTIVE_ASSIGNMENT_CUSTODY_CONSISTENCY.md)
- [LOGISTICS_V1_SESSION_03_13_FACILITY_CAUSE_HOLD_EXCEPTION_RECOVERY_CONSISTENCY.md](LOGISTICS_V1_SESSION_03_13_FACILITY_CAUSE_HOLD_EXCEPTION_RECOVERY_CONSISTENCY.md)
- [LOGISTICS_V1_SESSION_03_14_RETURN_RECEIVING_FACILITY_RETIREMENT_CONSISTENCY.md](LOGISTICS_V1_SESSION_03_14_RETURN_RECEIVING_FACILITY_RETIREMENT_CONSISTENCY.md)
- [LOGISTICS_V1_SESSION_03_15_FACILITY_RETIREMENT_COMMAND_AUDIT_EXCEPTION_LINEAGE.md](LOGISTICS_V1_SESSION_03_15_FACILITY_RETIREMENT_COMMAND_AUDIT_EXCEPTION_LINEAGE.md)
- [LOGISTICS_V1_SESSION_03_16_CAUSE_HOLD_AUDIT_RECOVERY_CUSTODY_CORRECTION.md](LOGISTICS_V1_SESSION_03_16_CAUSE_HOLD_AUDIT_RECOVERY_CUSTODY_CORRECTION.md)
- [LOGISTICS_V1_SESSION_03_17_CLOSURE_READINESS_CROSSWALK.md](LOGISTICS_V1_SESSION_03_17_CLOSURE_READINESS_CROSSWALK.md)
- [LOGISTICS_V1_SESSION_03_19_FACILITY_IDENTITY_DATABASE_BOUNDARY_REVIEW.md](LOGISTICS_V1_SESSION_03_19_FACILITY_IDENTITY_DATABASE_BOUNDARY_REVIEW.md)
- [LOGISTICS_V1_SESSION_03_20_CROSS_DOMAIN_OPERATION_IDENTITY_AND_RECONCILIATION_MATRIX.md](LOGISTICS_V1_SESSION_03_20_CROSS_DOMAIN_OPERATION_IDENTITY_AND_RECONCILIATION_MATRIX.md)
- [LOGISTICS_V1_SESSION_03_23_CROSS_DOMAIN_FACT_OWNERSHIP_AND_DEPENDENCY_AUDIT.md](LOGISTICS_V1_SESSION_03_23_CROSS_DOMAIN_FACT_OWNERSHIP_AND_DEPENDENCY_AUDIT.md)
- [LOGISTICS_V1_SESSION_03_25_SHIPMENT_MISSION_ASSIGNMENT_LIFECYCLE_MODEL.md](LOGISTICS_V1_SESSION_03_25_SHIPMENT_MISSION_ASSIGNMENT_LIFECYCLE_MODEL.md)
- [LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md](LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md)

### Geo, destination privacy and cross-domain decisions

- [LOGISTICS_COURIER_PRE_ACCEPTANCE_INFORMATION_CONTRACT.md](LOGISTICS_COURIER_PRE_ACCEPTANCE_INFORMATION_CONTRACT.md)
- [LOGISTICS_COURIER_TO_COURIER_CUSTODY_HANDOFF_PHYSICAL_DESIGN.md](LOGISTICS_COURIER_TO_COURIER_CUSTODY_HANDOFF_PHYSICAL_DESIGN.md)
- [LOGISTICS_LOG_734_STRUCTURED_DESTINATION_ADDRESS_CONTRACT_DRAFT.md](LOGISTICS_LOG_734_STRUCTURED_DESTINATION_ADDRESS_CONTRACT_DRAFT.md)
- [LOGISTICS_LOG_736_GEO_DOMAIN_OWNERSHIP_DECISION.md](LOGISTICS_LOG_736_GEO_DOMAIN_OWNERSHIP_DECISION.md)
- [LOGISTICS_LOG_737_V1_GEO_REQUIREMENTS_AND_PRE_ACCEPTANCE_MAP.md](LOGISTICS_LOG_737_V1_GEO_REQUIREMENTS_AND_PRE_ACCEPTANCE_MAP.md)
- [LOGISTICS_LOG_738_MAP_SOURCE_READINESS_GAP_ASSESSMENT.md](LOGISTICS_LOG_738_MAP_SOURCE_READINESS_GAP_ASSESSMENT.md)
- [LOGISTICS_LOG_739A_STORE_PICKUP_LOCATION_FACT_CONTRACT_DRAFT.md](LOGISTICS_LOG_739A_STORE_PICKUP_LOCATION_FACT_CONTRACT_DRAFT.md)
- [LOGISTICS_LOG_739B_ORDER_DESTINATION_PREVIEW_SNAPSHOT_CONTRACT_DRAFT.md](LOGISTICS_LOG_739B_ORDER_DESTINATION_PREVIEW_SNAPSHOT_CONTRACT_DRAFT.md)
- [LOGISTICS_LOG_740_CROSS_DOMAIN_CONTRACT_RECONCILIATION.md](LOGISTICS_LOG_740_CROSS_DOMAIN_CONTRACT_RECONCILIATION.md)
- [LOGISTICS_LOG_741_DOMAIN_OWNER_DECISION_PACKET.md](LOGISTICS_LOG_741_DOMAIN_OWNER_DECISION_PACKET.md)
- [LOGISTICS_LOG_742_LOGISTICS_PREVIEW_AND_ACCESS_READINESS_AUDIT.md](LOGISTICS_LOG_742_LOGISTICS_PREVIEW_AND_ACCESS_READINESS_AUDIT.md)
- [LOGISTICS_LOG_743_SCHEMA_AGNOSTIC_VALIDATION_AND_SAFE_PROJECTION_DESIGN.md](LOGISTICS_LOG_743_SCHEMA_AGNOSTIC_VALIDATION_AND_SAFE_PROJECTION_DESIGN.md)
- [LOGISTICS_LOG_746_ORDERS_AUTHORIZATION_PROVENANCE_AND_RESOLVER_BOUNDARY_AUDIT.md](LOGISTICS_LOG_746_ORDERS_AUTHORIZATION_PROVENANCE_AND_RESOLVER_BOUNDARY_AUDIT.md)
- [LOGISTICS_LOG_747_ORDERS_SNAPSHOT_AND_LOGISTICS_RESOLVER_COMPATIBILITY_AUDIT.md](LOGISTICS_LOG_747_ORDERS_SNAPSHOT_AND_LOGISTICS_RESOLVER_COMPATIBILITY_AUDIT.md)
- [LOGISTICS_LOG_748_ORDERS_LOGISTICS_INTEGRATION_DECISION_PACKET.md](LOGISTICS_LOG_748_ORDERS_LOGISTICS_INTEGRATION_DECISION_PACKET.md)
- [LOGISTICS_LOG_749_ORDERS_LOGISTICS_PHYSICAL_DESIGN_DRAFT.md](LOGISTICS_LOG_749_ORDERS_LOGISTICS_PHYSICAL_DESIGN_DRAFT.md)
- [LOGISTICS_MISSION_OFFER_ASSIGNMENT_DESIGN.md](LOGISTICS_MISSION_OFFER_ASSIGNMENT_DESIGN.md)

### Governance and implementation evidence

- [PHYSICAL_DESIGN_READINESS_MATRIX.md](PHYSICAL_DESIGN_READINESS_MATRIX.md)
- [LOGISTICS_V1_CANONICAL_LOGICAL_CROSS_DOMAIN_CONTRACT_DRAFT.md](LOGISTICS_V1_CANONICAL_LOGICAL_CROSS_DOMAIN_CONTRACT_DRAFT.md)
- [LOGISTICS_V1_PROJECT_STRUCTURE_ARCHITECTURE_DRAFT.md](LOGISTICS_V1_PROJECT_STRUCTURE_ARCHITECTURE_DRAFT.md)
- [CANONICAL_PROOF_TRACEABILITY_INDEX.md](CANONICAL_PROOF_TRACEABILITY_INDEX.md)

### Additional proof, readiness and source-closure records

- [LOGISTICS_V1_SESSION_02_99_SOURCE_TARGET_ADMISSIBILITY_AND_CLAUSE_INTAKE_GATE.md](LOGISTICS_V1_SESSION_02_99_SOURCE_TARGET_ADMISSIBILITY_AND_CLAUSE_INTAKE_GATE.md)
- [LOGISTICS_V1_SESSION_03_02_CLAUSE_TO_PROOF_CLOSURE_LEDGER.md](LOGISTICS_V1_SESSION_03_02_CLAUSE_TO_PROOF_CLOSURE_LEDGER.md)
- [LOGISTICS_V1_SESSION_03_04_H4_PREPARE_DEPENDENCY_ORDERING.md](LOGISTICS_V1_SESSION_03_04_H4_PREPARE_DEPENDENCY_ORDERING.md)
- [LOGISTICS_V1_SESSION_04_06_TECHNICAL_DESIGN_INVENTORY_AND_NO_DUPLICATION_AUDIT.md](LOGISTICS_V1_SESSION_04_06_TECHNICAL_DESIGN_INVENTORY_AND_NO_DUPLICATION_AUDIT.md)
- [LOGISTICS_V1_SESSION_04_08_ORDERS_STORES_SOURCE_CONTRACT_AUDIT.md](LOGISTICS_V1_SESSION_04_08_ORDERS_STORES_SOURCE_CONTRACT_AUDIT.md)
- [LOGISTICS_V1_SESSION_04_09_SOURCE_CONTRACT_CLOSURE_PACK.md](LOGISTICS_V1_SESSION_04_09_SOURCE_CONTRACT_CLOSURE_PACK.md)
- [LOGISTICS_V1_SESSION_04_10_TECHNICAL_DESIGN_READINESS_AND_NO_DUPLICATION_AUDIT.md](LOGISTICS_V1_SESSION_04_10_TECHNICAL_DESIGN_READINESS_AND_NO_DUPLICATION_AUDIT.md)
- [LOGISTICS_V1_SESSION_04_11_OPERATION_LOCAL_TECHNICAL_DESIGN_WORKSHEETS_P0_A.md](LOGISTICS_V1_SESSION_04_11_OPERATION_LOCAL_TECHNICAL_DESIGN_WORKSHEETS_P0_A.md)
- [LOGISTICS_V1_SESSION_04_12_OPERATION_LOCAL_TECHNICAL_DESIGN_WORKSHEETS_P0_B.md](LOGISTICS_V1_SESSION_04_12_OPERATION_LOCAL_TECHNICAL_DESIGN_WORKSHEETS_P0_B.md)
- [LOGISTICS_V1_SESSION_04_13_DEPENDENCY_AND_EVIDENCE_CLOSURE_RECONCILIATION.md](LOGISTICS_V1_SESSION_04_13_DEPENDENCY_AND_EVIDENCE_CLOSURE_RECONCILIATION.md)
- [LOGISTICS_V1_SESSION_04_14_PLATFORM_BASELINE_EVIDENCE_AUDIT.md](LOGISTICS_V1_SESSION_04_14_PLATFORM_BASELINE_EVIDENCE_AUDIT.md)
- [LOGISTICS_V1_SESSION_04_19_CROSS_DOMAIN_CONTRACT_RECONCILIATION.md](LOGISTICS_V1_SESSION_04_19_CROSS_DOMAIN_CONTRACT_RECONCILIATION.md)
- [LOGISTICS_V1_SESSION_04_20_FINAL_PHYSICAL_DESIGN_REVIEW.md](LOGISTICS_V1_SESSION_04_20_FINAL_PHYSICAL_DESIGN_REVIEW.md)
- [V1_QUANTITY_FREIGHT_NUMERIC_ADVERSARIAL_PROOF_MATRIX.md](V1_QUANTITY_FREIGHT_NUMERIC_ADVERSARIAL_PROOF_MATRIX.md)
- [SNAPSHOT_TO_FREIGHT_REVISION_PINNING_PROOF_MATRIX.md](SNAPSHOT_TO_FREIGHT_REVISION_PINNING_PROOF_MATRIX.md)

- [LOGISTICS_V1_SOURCE_EVIDENCE_CLOSURE_PLAN.md](LOGISTICS_V1_SOURCE_EVIDENCE_CLOSURE_PLAN.md)

### Transitive source, decision and proof references

- [LOGISTICS_V1_SESSION_02_68_SOURCE_EVIDENCE_FINDINGS.md](LOGISTICS_V1_SESSION_02_68_SOURCE_EVIDENCE_FINDINGS.md)
- [LOGISTICS_V1_SESSION_02_69_SOURCE_AUTHORITY_AND_OWNER_DECISIONS.md](LOGISTICS_V1_SESSION_02_69_SOURCE_AUTHORITY_AND_OWNER_DECISIONS.md)
- [LOGISTICS_V1_SESSION_02_70_OWNER_DECISIONS.md](LOGISTICS_V1_SESSION_02_70_OWNER_DECISIONS.md)
- [LOGISTICS_V1_SESSION_02_71_APPROVED_DECISION_EVIDENCE_MATRIX.md](LOGISTICS_V1_SESSION_02_71_APPROVED_DECISION_EVIDENCE_MATRIX.md)
- [LOGISTICS_V1_SESSION_02_73_IDENTITY_NOTIFICATION_AND_P0_TEST_DECOMPOSITION.md](LOGISTICS_V1_SESSION_02_73_IDENTITY_NOTIFICATION_AND_P0_TEST_DECOMPOSITION.md)
- [LOGISTICS_V1_SESSION_02_75_FINAL_DECISION_CLOSURE_MATRIX.md](LOGISTICS_V1_SESSION_02_75_FINAL_DECISION_CLOSURE_MATRIX.md)
- [LOGISTICS_V1_SESSION_02_77_ROADMAP_HANDOFF.md](LOGISTICS_V1_SESSION_02_77_ROADMAP_HANDOFF.md)
- [LOGISTICS_V1_SESSION_03_06_OPERATION_AUTHORITY_SOURCE_EVIDENCE_RECONCILIATION.md](LOGISTICS_V1_SESSION_03_06_OPERATION_AUTHORITY_SOURCE_EVIDENCE_RECONCILIATION.md)
- [LOGISTICS_V1_SESSION_03_21_REQUIREMENT_TO_PROOF_TRACEABILITY_AUDIT.md](LOGISTICS_V1_SESSION_03_21_REQUIREMENT_TO_PROOF_TRACEABILITY_AUDIT.md)
- [LOGISTICS_V1_SESSION_03_24_OPERATION_ACCEPTANCE_AND_SOURCE_REVISION_AUDIT.md](LOGISTICS_V1_SESSION_03_24_OPERATION_ACCEPTANCE_AND_SOURCE_REVISION_AUDIT.md)
- [LOGISTICS_V1_SESSION_03_28_CURRENT_PINMARKET_SOURCE_CONTRACT_AUDIT.md](LOGISTICS_V1_SESSION_03_28_CURRENT_PINMARKET_SOURCE_CONTRACT_AUDIT.md)

- [LOGISTICS_V1_SESSION_02_76_BOUNDED_ARCHITECTURE_CLOSEOUT.md](LOGISTICS_V1_SESSION_02_76_BOUNDED_ARCHITECTURE_CLOSEOUT.md)
- [LOGISTICS_V1_SESSION_03_18_OWNER_SOURCE_EVIDENCE_INTAKE_AUDIT.md](LOGISTICS_V1_SESSION_03_18_OWNER_SOURCE_EVIDENCE_INTAKE_AUDIT.md)
- [LOGISTICS_V1_SESSION_03_22_EVIDENCE_INTAKE_STOP_GO_AND_EXTERNAL_DEPENDENCY_BOUNDARY.md](LOGISTICS_V1_SESSION_03_22_EVIDENCE_INTAKE_STOP_GO_AND_EXTERNAL_DEPENDENCY_BOUNDARY.md)
- [LOGISTICS_V1_SESSION_03_27_SOURCE_EVIDENCE_CLOSURE_READINESS_AUDIT.md](LOGISTICS_V1_SESSION_03_27_SOURCE_EVIDENCE_CLOSURE_READINESS_AUDIT.md)

**Unique supporting records:** 94. Their content is preserved verbatim apart from rewriting old archive-directory references to root-relative links. In total, 99 new top-level files were added: these 94 unique supporting records plus five control/evidence records already listed in §1.

## 3. Authority and precedence

1. Latest explicit Product Owner decision and current Decision Disposition Register.
2. Current Implementation Status for what is actually implemented and what has evidence.
3. Roadmap and current Work Package / gate instruction for what may happen next.
4. Canonical Architecture, Data Model and Integration Contracts for current system boundaries and logical contracts.
5. Supporting specifications above for detailed clauses, scenarios, source audits and proof obligations, subject to the authority rules in items 1–4.
6. Older session records are evidence of what was reviewed at their recorded point in time; they are not automatically current status or implementation authorization.

If records conflict, do not silently choose an older proposal. Apply the current owner decision and record a correction in the relevant canonical document.

## 4. Engineering and CI discipline

- Work only in the Logistics repository unless the owner explicitly changes scope.
- Logistics remains one Django app with internal packages.
- Do not reopen closed reviews or duplicate evidence collection without material new evidence.
- Do not run tests, Django checks, SQL experiments or GitHub Actions without explicit owner approval.
- Full Suite requires separate explicit approval.
- Record exact commit and evidence scope for every authorized validation.

## 5. Root-only documentation policy

All current Logistics architecture and its directly referenced supporting specifications are maintained as top-level repository files. No current Logistics document depends on a file under `معماری/لجستیک/`. The former working-set directory is not a current documentation location.

Historical and superseded material is not promoted merely to preserve obsolete proposals or duplicate session notes. Its original content remains recoverable from Git history. The root files listed above are the complete maintained documentation surface for the current Logistics workstream.


## 1B. LOG-873 E1 tooling merge and execution status

- [LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md) — exact PR/merge identity, four-file scope, pre-merge validation limits, the executed one-time E1 run (run `47700284161`, success) with its artifact identity, evidence summary and verification limits (§5), and unchanged authorization gates.
- E1 tooling is merged at `86295b4ba1a26dc110360b22ce7aef9f354575b2`; runtime evidence is **pending**, not PASS.


## 1C. LOG-873 E1 execution and independent artifact audit

- [LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md) — PR #7 merge, exact one-time E1 run, independently downloaded artifact ZIP, verified ZIP digest and all 12 file checksums, FK/RI-trigger facts, O1 joined-lock footprint, evidence limits and proposed next gate.
- Current E1 disposition: **CLOSED for bounded catalog + O1 SQL/EXPLAIN evidence only**. C2/C3/C4/O1 remain open; A4/A5/S.2/S.3 require separate authorization.


## 1D. LOG-874 A5 one-time runtime execution audit

- [LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md](LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md) — run `47915191867` (attempt 1), exact commit and environment, independently verified artifact and SHA-256 manifest, root cause of both schedule failures, evidence limits, current gate disposition and bounded next-step requirements.
- Historical A5 run `47915191867`: **INCONCLUSIVE / MISSING** due to Recorder argument collision; superseded by later correction and run.
- Current A5 disposition (LOG-881): **CLOSED / ACCEPTED for the exact bounded protocol**; run `48053725462`, artifact `16164666637`, all checksums verified. Schedule A = NOT_OBSERVED; Schedule B = OBSERVED; Store-before-User supported only for the exact tested query/fixture/plan. Broader O1 architecture review remains OPEN; Physical Design Freeze = **NO**.


## 1E. LOG-881 A5 runtime observation audit

- [LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md](LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md) — run `48053725462`, corrected main commit, job/artifact identity, ZIP digest and 29 verified file checksums, exact A/B blocker and NOWAIT evidence, rollback/cleanup, bounded lock-order interpretation and remaining O1 review boundary.
- A5 protocol acceptance is **CLOSED for the exact tested scope**. Do not infer a universal lock order or deadlock absence. Broader O1 review remains OPEN; Physical Design Freeze = **NO**.


## 1G. LOG-883 A4 Checkout observation — historical preparation record

- [LOG-883_A4_EXECUTION_HARNESS.md](LOG-883_A4_EXECUTION_HARNESS.md) — original owner authorization and harness-preparation record; its execution-status section is historical and superseded by LOG-887 and LOG-892.
- Workflow: `.github/workflows/wp02-a4-checkout-deferred-fk-order-observation.yml` (manual-only; requires `main`).
- Harness: `.github/scripts/wp02_a4_checkout_fk_order_observation.py` (real Checkout view, Store holder, COMMIT wait observation, independent User NOWAIT probe).
- Current A4/C2 evidence: [LOG-887_A4_RUNTIME_OBSERVATION_AUDIT.md](LOG-887_A4_RUNTIME_OBSERVATION_AUDIT.md) and its LOG-892 repeat-run addendum. C2 is CLOSED only for the exact two variants/fixture/schema/plan; no reciprocal deadlock is claimed.


## 1H. LOG-892 A4 repeat-run artifact audit

- [LOG-892_A4_REPEAT_RUN_AUDIT.md](LOG-892_A4_REPEAT_RUN_AUDIT.md) — run `48275789724` (A4 run #5), source commit, PostgreSQL/PostGIS/Django environment, A4 51-migration manifest, independently verified ZIP digest and seven internal checksums, both Checkout COMMIT waits, User `55P03` probes, committed row counts, bounded interpretation and remaining reciprocal-test gate.
- This run independently repeats the accepted LOG-887 A4/C2 observation; it does not broaden the exact-scope closure or prove a reciprocal deadlock. O1 remains OPEN; Physical Design Freeze remains **NO**.


## 1I. LOG-893 LOG-889 reciprocal deadlock evidence and observer correction

- [LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md](LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md) — run `48280684066`, PostgreSQL's reciprocal transaction wait DETAIL and `40P01`, exact A5 Review SQL hash, independently verified artifact digest/checksums, the 1,023-character `pg_stat_activity.query` truncation false negative, successful worker cleanup, bounded proof scope and prepared harness-only correction.
- Exact controlled Checkout/Review deadlock: **PROVEN by PostgreSQL**. Structured harness protocol: **INCOMPLETE pending correction and manual rerun**. No production lock-order or physical-design authorization follows.


## 1J. LOG-894 corrected LOG-889 reciprocal deadlock run

- [LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md](LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md) — expanded read-only Store/User/Orders writer map, add/reactivate reverse-lock candidates, distinction of `FOR NO KEY UPDATE`, S10/P1 return-inspection lock-scope anomaly, admin/account/cascade lanes, and next bounded evidence plan.
- [LOG-894_LOG889_CORRECTED_RECIPROCAL_DEADLOCK_RUN_AUDIT.md](LOG-894_LOG889_CORRECTED_RECIPROCAL_DEADLOCK_RUN_AUDIT.md) — run `48301763215`, job/artifact identity, independently verified ZIP digest and seven internal checksums, full structured protocol, reciprocal wait graph and lock snapshots, both NOWAIT probes, PostgreSQL `40P01`, cleanup and the crucial controlled-interleaving limitation.
- LOG-889 corrected observer protocol: **PASS / CLOSED for exact scope**. The reciprocal deadlock is proven for the deliberately staged interleaving; natural production timing is not established. O1 remains OPEN; C3/C4 remain separate; Physical Design Freeze = **NO**.


## 1K. LOG-895 expanded O1 writer inventory

- [LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md](LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md) — source baseline, current Checkout/Review bounded evidence, two additional Store→User `FOR UPDATE` candidates in member add/reactivate, the intentional `FOR NO KEY UPDATE` distinction in ownership transfer, Store/Order lock-order map, S10/P1 return-inspection anomaly, admin/account/cascade writers, unqualified schema/trigger boundaries and proposed next evidence slices.
- O1 is **PARTIALLY MAPPED / OPEN**. No new runtime cycle was tested or proven. C3/C4 remain separate; Physical Design Freeze = **NO**.


## 1L. LOG-897 Run #1 execution audit

- Run [48350453240](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240), job `148469225880`, artifact `16306214530`.
- Setup, baseline guard, compile, disposable PostgreSQL preflight and all 51 A4 migrations passed. Both Checkout requests returned HTTP 200/no payment redirect; no member service, FK staging, NOWAIT or reciprocal wait graph was reached. No `40P01` was observed.
- Return-inspection SQL compilation failed because `select_for_update()` was compiled outside `transaction.atomic()`. Artifact ZIP SHA-256 and internal checksums verified. Full record: [LOG-897_RUN1_FAILURE_AUDIT.md](LOG-897_RUN1_FAILURE_AUDIT.md).


## 1P. LOG-901 C3/S.2 Store deletion runtime package

- [LOG-901_RUN1_FAILURE_AUDIT.md](LOG-901_RUN1_FAILURE_AUDIT.md) — run 48962790234 audit: baseline/compile/preflight passed; migration stopped on missing E1 manifest environment; finalizer import-path defect; artifact digest; no concurrency experiment; original one-run authorization consumed; bounded fixes prepared, second run requires fresh approval.
- Branch `cloud/log-901-first-run-fixes`: workflow now supplies the pinned E1 manifest pair; harness inserts repository root before Django setup. No app/schema/migration change. Not dispatched; no second run authorized.


- [LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md](LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md) — approved one-run C3/S.2 design and execution record, strict Collector preflight, process-only pause, reciprocal wait graph and SQLSTATE 40P01 acceptance. Status READY / NOT DISPATCHED.
- [.github/workflows/wp02-log901-c3-store-delete-membership.yml](.github/workflows/wp02-log901-c3-store-delete-membership.yml) — active manual-only GitHub Actions workflow (ID 450995071), main-only, disposable PostgreSQL 18/PostGIS.
- [.github/scripts/wp02_log901_c3_store_delete_membership.py](.github/scripts/wp02_log901_c3_store_delete_membership.py) — real StoreAdmin delete-view + add_store_member concurrency harness; writes run report, wait graph and cleanup evidence. No run has been dispatched.

## 1O. LOG-900 C3/C4 deletion and cascade source audit

- [LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md](LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md) — current StoreAdmin/UserAdmin delete behavior, Django Collector and model on_delete relationships, E0/E1 FK/RI-trigger evidence, narrow C3/C4 fixture exclusions, runtime acceptance requirements and recommended C3-first sequence.
- C3 and C4 remain conditional two-connection candidates; no Collector lock order, reciprocal wait graph or deadlock is proven. LOG-900 is read-only. C3/S.2 proposal is next; C4/S.3 follows. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO.

## 1N. LOG-899 Return Inspection reverse-edge source audit

- [LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md](LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md) — reviewed HEAD, exact LOG-898 run/artifact/checksum evidence, complete Return Inspection service path, competing Store/Orders writers, one-way wait graph, absent source-supported reverse Order edge, S10/P1 narrowed disposition and next owner/business-invariant gate.
- LOG-898 is CLOSED / PASS only for the exact runtime lock footprint and one-way schedule. No deadlock was proven. LOG-899 is read-only; no code, SQL, tests or workflow were run. S10/P1 remains OPEN; O1 PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze = NO.

## 1M. LOG-897 corrected Run #2 evidence audit

- [LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md](LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md) — run `48401582088`, job/artifact identity, verified ZIP digest and seven internal checksums, two independent real Checkout + membership-service reciprocal deadlocks with PostgreSQL `40P01`, successful worker cleanup, read-only return-inspection SQL/EXPLAIN audit and exact controlled-interleaving limits.
- `add_store_member` and `reactivate_store_member` are **PROVEN only for their exact staged schedules**. Return-inspection runtime lock-footprint/one-way serialization remains open; no return-inspection deadlock is claimed. O1 remains PARTIALLY MAPPED / OPEN; Physical Design Freeze NO.

## 1Q. LOG-901 Run #2 failure audit and bootstrap gate

- [LOG-901_RUN2_FAILURE_AUDIT.md](LOG-901_RUN2_FAILURE_AUDIT.md) — run 48966339066 passed disposable preflight and all 51 A4 migrations, then failed at Django initialization because repository-root `sys.path` setup occurred after `django.setup()` and `sys` was not imported. Artifact 16613427315 and SHA-256 recorded; no fixture/concurrency/wait graph/40P01.
- Current correction branch `cloud/log-901-run2-bootstrap-fix` moves path setup before Django, imports `sys`, and adds a harness-native bootstrap check before DB preflight and migrations. Not dispatched; second-run authorization consumed; third run requires fresh explicit approval.

## 1R. LOG-901 Run #3 failure audit and session correction

- [LOG-901_RUN3_FAILURE_AUDIT.md](LOG-901_RUN3_FAILURE_AUDIT.md) — run `48973166179`, job `150628435180`, artifact `16615834989`; all 51 A4 migrations and exact Collector preflight passed, but Django Admin test-client session lookup failed because `django_session` is absent from the pinned schema. No Membership DELETE, member worker, wait graph or `40P01` was reached. Artifact ZIP SHA-256 and all nine internal checksums verified.
- Branch `cloud/log-901-run3-session-backend-fix` scopes signed-cookie sessions to the Admin test client only; no application/schema/migration/schedule change and no test/dispatch occurred. Three-run authorization consumed; fourth attempt requires fresh explicit approval. C3 remains OPEN / NOT CLASSIFIED; C4/S.3 deferred; Physical Design Freeze = NO.

## LOG-901 Run #4 failure audit

- `LOG-901_RUN4_FAILURE_AUDIT.md` — run 48978921912: all 51 pinned A4 migrations and Collector preflight passed; StoreAdmin failed at missing `django_admin_log` before Collector execution. No membership worker, wait graph, reciprocal wait or 40P01. Artifact 16618926635 and all nine internal checksums verified. Fourth-run approval consumed; a fifth run requires fresh approval.
- `LOG-901_RUN4_HARNESS_CORRECTION.md` — harness-only correction: guarded `admin.0001_initial` adds only the disposable `django_admin_log` table after exact A4/51 history; observer requires one affected Membership row, confirms the exact OWNER row is absent, and checks StoreAdmin's outer atomic transaction remains open. No tests, commands, SQL or workflow dispatch were run.


## LOG-902 — C3/S.2 Store deletion remediation design

- [LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md](LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md) — source-grounded remediation design after LOG-901 Run #5 proved the exact StoreAdmin Collector / `add_store_member` reciprocal deadlock. Recommends a shared Store-first deletion service used by both Admin single and bulk deletion callbacks; includes lock-winner analysis, alternatives, safeguards and a future validation plan. Design only; no application code or runtime validation.


## LOG-903 — Store deletion call-site and cascade audit

- [LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md](LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md) — bounded source inventory after LOG-902. StoreAdmin's default single/bulk Collector paths are the only explicit in-repository Store deletion entry points found in reviewed application source; no direct Store delete call/service found. Highlights the material `VendorOrder.store CASCADE` order-history risk and requires exact Collector deletion-set review. Static only; no code or runtime action.


## LOG-904 — Store order-history retention decision

- LOG-904-D1 in [LOGISTICS_DECISION_LOG.md](LOGISTICS_DECISION_LOG.md) records the owner's accepted rule: any Store with at least one VendorOrder cannot be physically deleted; deactivate/retire it and retain all order history.
- Updated [LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md](LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md) and [LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md](LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md) with enforcement and checkout/delete concurrency requirements. Policy only; not implemented.


## 1S. LOG-905 Store lifecycle and order-history retention design

- [LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md](LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md) — source-grounded design following accepted LOG-904-D1. Recommends keeping `is_active` as admin approval, adding a separate lifecycle status, enforcing all-or-nothing single/bulk deletion guards, and using a common Store-first lock protocol in Checkout and deletion. Includes the PostgreSQL isolation/stale-snapshot caveat, future acceptance criteria and owner decisions still required. Documentation-only; no code or runtime validation.


## LOG-906 — Accepted Store lifecycle model

- LOG-906-D1 in [LOGISTICS_DECISION_LOG.md](LOGISTICS_DECISION_LOG.md) records owner acceptance of the separate `ACTIVE` / `SUSPENDED` / `RETIRED` lifecycle status, keeping `is_active` as admin approval and `is_open` as manual order-intake control. This is a design decision only; no model/migration implementation or runtime validation is authorized.


## LOG-907 — Accepted lifecycle audit policy

- LOG-907-D1 in [LOGISTICS_DECISION_LOG.md](LOGISTICS_DECISION_LOG.md) accepts controlled-only reactivation from `RETIRED` to `ACTIVE` (special authorization, mandatory reason and actor attribution) and a dedicated `StoreLifecycleEvent` audit history (previous/new state, timestamp, actor, reason). Current `Store.lifecycle_status` remains authoritative; ordinary application paths must not edit/delete historical events.
- Exact event schema, actor-reference deletion behavior, event retention on permitted Store deletion and database-level immutability remain open. This is design only; no implementation or runtime validation is authorized.


## LOG-908 — VendorOrder writer and PostgreSQL transaction-settings audit

- [LOG-908_VENDORORDER_CREATION_AND_POSTGRES_TRANSACTION_SETTINGS_AUDIT.md](LOG-908_VENDORORDER_CREATION_AND_POSTGRES_TRANSACTION_SETTINGS_AUDIT.md) — bounded read-only source inventory: the only explicit VendorOrder creation call found in reviewed application paths is Checkout in `orders/views.py`; it creates optional UserAddress and Order before VendorOrder and does not lock Store first. `FreshMarket/settings.py` defines one default PostGIS alias with no router, `ATOMIC_REQUESTS`, or explicit isolation override. Effective deployed PostgreSQL isolation, database/role defaults, transaction boundaries, FK semantics and broader lock graph remain unqualified. No code/tests/SQL/Django commands/database/workflow executed.


## LOG-909 — StoreLifecycleEvent and StoreAdmin deletion-path audit

- [LOG-909_STORE_LIFECYCLE_EVENT_AND_ADMIN_DELETE_AUDIT.md](LOG-909_STORE_LIFECYCLE_EVENT_AND_ADMIN_DELETE_AUDIT.md) — source review confirms lifecycle field/event model are not yet implemented; StoreAdmin still uses default single/bulk deletion; existing StoreOrderReadiness event guard is only partially append-only (does not block bulk_update/bulk_create). Recommends considering SET_NULL plus immutable Store identity snapshots to retain lifecycle events without preventing deletion of no-order Stores. Actor retention and exact Django 6.1.3 Admin error UX remain open. No code or runtime work.


## LOG-910 — Accepted StoreLifecycleEvent retention semantics

- [LOG-910_ACCEPT_STORE_LIFECYCLE_EVENT_RETENTION.md](LOG-910_ACCEPT_STORE_LIFECYCLE_EVENT_RETENTION.md) — owner-approved nullable Store FK with `SET_NULL` and immutable Store identity snapshot (at least historical PK), preserving lifecycle events after permitted deletion of Stores with no VendorOrder history. LOG-904-D1 remains unchanged. Actor retention and detailed enforcement remain open.


## LOG-911 — Actor retention and append-only enforcement design

- [LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md](LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md) — proposed actor FK deletion/identity retention semantics, supported event insertion path, ORM/Admin/API append-only protections, SET_NULL compatibility constraints, database-role/trigger defense in depth, and required future tests. Proposal only; owner decision pending.


## LOG-911 — Accepted actor retention and append-only policy

- LOG-911-D1 in [LOGISTICS_DECISION_LOG.md](LOGISTICS_DECISION_LOG.md) accepts nullable actor FK with SET_NULL, event-time actor PK/display-label snapshots, service-only event insertion, ordinary-path append-only controls and the narrowly scoped FK nulling required by SET_NULL. Full technical design and required qualifications: [LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md](LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md). Design only; no implementation/runtime authorization.


### LOG-912 — StoreLifecycleEvent final model and enforcement

- [LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md](LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md) — consolidated proposed model fields, Store/actor identity snapshots, repository-specific privacy-safe actor label, transition matrix, append-only ORM/PostgreSQL boundaries, Django Collector SET_NULL nuance, StoreAdmin single/bulk deletion contract, lock/isolation gates and acceptance tests. Design only; no implementation/runtime authorization.


### LOG-913 — PostgreSQL event security-boundary decisions

- [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md) — recommends the supported service-only insertion path with a non-owner runtime role (no SECURITY DEFINER insert boundary in this phase), and accepts narrowly scoped non-NULL→NULL updates to live Store/actor FKs. Explicitly documents residual risks: compromised runtime credentials can INSERT; same-role FK nulling cannot be proven Collector-originated. Recommendation only; owner acceptance and runtime qualification pending.


## LOG-913-D1 — Accepted PostgreSQL event security boundaries

- [LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md](LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md) — binding owner decision accepting the supported event insertion trust boundary and narrow SET_NULL FK-to-NULL exception, including explicit residual risks.
- [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md) — full security-boundary analysis and implementation prerequisites.


## LOG-914 — PostgreSQL role / Collector / trigger qualification

- [LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md](LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md) — read-only qualification of PostgreSQL runtime/migration roles, Django 6.1.3 SET_NULL Collector behavior, base-manager interaction, trigger contract, configuration gaps and the separately authorized validation matrix.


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


## LOG-916 — Post-LOG-915 Order / VendorOrder / Store lock-graph audit

- [LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md](LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md) — bounded read-only source audit of Checkout, Order/VendorOrder services, Store lifecycle and Store deletion lock prefixes; distinguishes apparent prefix inversion from a closed wait cycle and records the remaining runtime/exhaustiveness gates.


## LOG-917 — LOG-915 workflow policy reconciliation

- [LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md](LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md) — records the automatic-trigger policy mismatch, exact historical PR-triggered run and its scope, test evidence limits, and the correction to manual-only `workflow_dispatch`.


## LOG-918 — Real Checkout / Store lock-graph runtime proposal

- [LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md](LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md) — defines four real-path concurrency cases, exact six-label scope, pg_blocking_pids evidence, READ COMMITTED boundary, artifact contract and manual-only workflow requirements. Proposal only; no tests or workflow dispatched.


## LOG-918 — Real Checkout / Store lock-graph qualification

- [LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md](LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md) — original four-race design, exact six-label scope, evidence contract and isolation limits.
- [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md) — implementation PR/merge, test and workflow paths, artifact contract, explicit no-run status and next owner approval gate.
- Implementation files: `orders/tests.py` (`CheckoutStoreLockGraphConcurrencyTests`) and `.github/workflows/log-918-checkout-store-lock-graph.yml` (manual-only, allowlisted scope).


## LOG-918 — First runtime attempt and corrective test-harness change

- [LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md](LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md) — records the one approved run, successful environment/migration setup, four inconclusive real-path failures, artifact identity, source-level TestCase/worker-connection diagnosis, and the next approval gate.
- Corrective implementation: [PR #62](https://github.com/reza-7367/LOGISTICS/pull/62), merged as `a40ab3887293ff06aa5e6adc0061dc2d5b3791c9` — switches the concurrency class to TransactionTestCase and improves worker-error diagnostics; runtime validation pending.


## LOG-918 — second runtime attempt and fixture correction
- LOG-918_IMPLEMENTATION_STATUS.md — run 49125694733 result: two Store/Admin races passed; two authorization races errored on missing make_order(); PR #63 merged to restore the helper.
- LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md — includes both runtime attempts, artifact identity, evidence and qualification limits.
- PR #63 merged as 92ae5641a22556d688f0033ba326fba44fe6fd1f; correction has static review only and awaits a separately approved runtime validation.


## LOG-918 — successful runtime evidence (2026-12-13)

- [Run 49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282) passed all six approved tests on main commit `531f60a6975c94f998af719732231470085db459`; the workflow used disposable PostgreSQL 18.6/PostGIS and the exact `log-918-four-real-path-races` scope.
- All four real-path race records are PASS with distinct backend PIDs, READ COMMITTED isolation, and the expected blocker PID confirmed by `pg_blocking_pids()`. The two Order-first authorization paths now qualify. No deadlock occurred.
- Both existing Store lifecycle regressions passed. REPEATABLE READ remains helper-level; StoreAdmin's full HTTP confirmation UI and production DB roles/configuration remain outside scope.
- Artifact ID `16681910768`, SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`. See `LOG-918_IMPLEMENTATION_STATUS.md` and `LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md`.
- The bounded LOG-918 run is complete. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices. No production DB/config/deployment access occurred.


## LOG-921 — second runtime result and next validation gate

- [Run 49233228242](https://github.com/reza-7367/LOGISTICS/actions/runs/49233228242) — race test passed and PostgreSQL proved the C4/S.3 two-backend deadlock (40P01); negative control failed, leaving the artifact incomplete.
- Artifact ID 16726003608; SHA-256 b21c9b2693495410c32afd121f6f2c9669b130b1ed88aaefa985645103ebf047.
- Test-only PR [#69](https://github.com/reza-7367/LOGISTICS/pull/69) merged as 6a91ac7aa7ba331fb7e7d2744f94cfda2960a7a6. New manual execution requires separate exact-scope owner approval.


## LOG-922 — Logistics-first scope decision (2026-12-14)

- Record the owner-approved project boundary: LOGISTICS prioritizes the logistics domain and its end-to-end order-to-delivery flow. Accounts and Stores are treated as existing integration contracts.
- Accounts/Stores structural redesign and broad user/store lifecycle or internal concurrency remediation are deferred to future PinMarket work. Only read-only contract review and minimal integration work required by a Logistics acceptance criterion remain in scope.
- LOG-921 C4/S.3 is a proven bounded deadlock result; remediation is deferred unless a direct, reproducible Logistics blocker is demonstrated.
- Keep Logistics-owned concurrency, Recovery, Pickup/Custody, DeliveryProof, Geo/tracking, returns/exceptions and eventual staging/pilot qualification in the active roadmap.
- See the matching LOG-922 sections in the Decision Log, Roadmap, Implementation Status, Cloud Handoff, and LOG-921 evidence proposal for the scope boundary and execution order.


## LOG-939 — PO-1 Store eligibility admission policy (2026-12-19)

- [LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md](LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md) — owner-approved Logistics Mission Planning admission policy: explicit positive Store eligibility only; independent conjunction with LOG-929 readiness; ordinary non-positive results are non-audited conflicts; source failures roll back the outer transaction and map to 503. No Stores implementation or change is authorized. The exact Store-owned source contract remains an integration prerequisite. LOG-941-D1 separately resolves persistence of the positive observation on MissionPlanningRecord.
- PO-1 is resolved in LOG-938 §17 and recorded in the Decision Log, Architecture, Roadmap and Implementation Status.


## LOG-940 — PO-2 VendorOrder operational-state admission policy (2026-12-19)

- [LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md](LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md) — owner-approved Logistics policy: only `processing` is admissible, conditional on the Orders contract guaranteeing Store acceptance and preparation started before dispatch; all other ordinary states/results are non-audited conflicts; source failures roll back the outer transaction and map to 503.
- PO-2 is resolved in LOG-938 §18 and recorded in the Decision Log, Roadmap, Architecture and Implementation Status. The exact Orders-owned contract and non-locking read port remain external integration prerequisites; no Orders work is authorized.


## LOG-941 — Store eligibility observation persistence decision (2026-12-19)

- [LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md](LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md) — owner-approved Logistics decision: persist the positive Store eligibility result/basis, contract version, canonical subject Store ref and Logistics observation time once on `MissionPlanningRecord`; never duplicate in per-Shipment Evidence. Explicit `NOT_EVALUATED` / `EVALUATED_POSITIVE` states; preserve a positive observation on a later ambiguity only if it was actually observed; D-8 remains unchanged. Exact Store source contract remains an external prerequisite; no Stores work or implementation authorization.
- LOG-930, LOG-931 and LOG-938 §19 carry the reconciled design. Documentation only; no code, model, migration, SQL, test, CI or runtime work.
