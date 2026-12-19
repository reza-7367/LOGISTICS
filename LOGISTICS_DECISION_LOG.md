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

- **AD-1:** unique race → whole outer transaction rolls back; no replay in the damaged transaction; only constraint `log_mpr_actor_key_created_uniq` ⇒ `ConcurrentPlanningConflict` (HTTP 503, retry same key); everything else `InfrastructureFailure`; replay only in a new request; savepoint extension **rejected**. D-15/D-16 unchanged.
- **AD-2a:** per Shipment in manifest order SI-2 → SI-3 → canonical ref; any audited local failure ⇒ no Port call; then G-1, G-2, G-3, Port, G-5.
- **AD-2b:** any auditable ambiguous Port result ⇒ `REJECTED_AMBIGUOUS`, record code from first ambiguous result in manifest order; Evidence keeps each Shipment's genuine outcome; ordinary outcomes never become ambiguity; `ReadinessSourceUnavailable` unchanged.
- **AD-3:** add `order_by("pk")` to the legacy `create_mission_with_manifest` Shipment lock query after a bounded compatibility review; observable behaviour unchanged; characterization (T-12) needs separate authorization.
- **PO-4:** Shipment-major G-09 reconciliation with LOG-931 §6.3 approved.
- **PO-6:** WP-E HTTP contract 201/200/409/409/400/503/503; unknown commit outcome → no definitive persistence claim, client retries same actor/key/request.
- **Unchanged:** D-1..D-18, O-01..O-12, U-1..U-9. Still open: PO-1, PO-2, G-06 and the qualification gates.

**Documentation only; no implementation authorization.** Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; implementation progress **40%**. No code, model, migration, SQL, setting, test, Django command, CI or workflow ran. `LOGISTICS_ARCHITECTURE.md` unchanged.

---

## LOG-938 — WP-C / WP-D design completion (2026-12-17)

Base: `main` @ `5f71930b04ebfe5956c6013b39c13675130789a8`. Canonical document: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md`.
**No new decision is approved by LOG-938.** D-1..D-18, O-01..O-12 and U-1..U-9 are unchanged. LOG-938 records *proposals* only (G-09 multi-failure precedence, C1 transaction-neutral primitive, unique-race classification, D-12 mechanism candidate) and Product Owner questions PO-1..PO-6; none is a decision until the owner approves it. **R1 (LOG-938-R1):** the unique-race proposal was corrected so that no Mission/Manifest of a losing request can commit (whole outer rollback; replay only in a new transaction); the alternative that would alter the D-15/D-16 savepoint boundary is raised as architect question AD-1 and is **not** adopted. G-09 was reconciled to LOG-931 §6.3 (shipment-major); PO-5 withdrawn; PO-1/PO-2 limited to Logistics admission policy; PO-3 replaced by AD-3.
**Documentation only.** Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C implementation **not authorized**; WP-D/WP-E not started; implementation progress remains **40%**. No code, model, migration, SQL, setting, test, Django command, CI or workflow ran. Note: `LOG-930_WP_C_READINESS_AND_DECISION_RECONCILIATION.md` named in the work order does not exist; `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` was used.

---

## LOG-937 — D-18 Actor-scoped Mission Planning Idempotency approved (2026-12-17)

Base: LOG-937 design review on `main` @ `c05443201cbb4870e9850b8a0bb494cc6e6e857c`; recorded on PR #84 after explicit owner approval.
Canonical design: `LOG-937_WP_D_EXECUTION_DESIGN_AND_QUALIFICATION_GATES.md` §6.3.
**Owner-approved architecture decision; documentation only, not implementation authorization.**

- **D-18 — operator Mission Planning idempotency:** the client-supplied key is scoped to the authenticated Logistics Operations actor and stored on `MissionPlanningRecord.client_idempotency_key`. Only `CREATED` records reserve the key through the conditional unique constraint on `(actor, client_idempotency_key)`; rejected records do not reserve it.
- The existing global unique `Mission.idempotency_key`, the public `create_mission_with_manifest` direct-call signature, and its legacy global replay behavior remain unchanged. The new WP-D operator path generates a private server-side internal Mission key and never substitutes or exposes the client key as `Mission.idempotency_key`.
- **D-15 two-phase replay is clarified:** after A0-U/A0-M, the preliminary lookup finds a candidate `CREATED` Planning Record for the same actor/client key only. It does not return a replay yet. WP-D then resolves and locks the complete requested Shipment set B in ascending PK order; after B it verifies the exact ordered manifest snapshot and digest against the candidate Mission's sealed revision. Only an exact match returns the existing Mission and Planning Record without new admission, Mission creation or audit writes.
- Same actor + same key + same exact ordered request replays the existing result. Same actor + same key + changed request/fingerprint is an ordinary idempotency conflict; the stable HTTP error code is owned by WP-E's error contract. Different actors may independently use the same client key. A legacy Mission without a Planning Record is never attributed to an actor or matched by this operator lookup.
- A0-U/A0-M serialization and the partial unique index are concurrency safeguards, not runtime proof. Unique-index race handling, generated internal-key collision handling, and exact replay lock/wait behavior remain pre-freeze qualification gates.
- This decision resolves the global-vs-actor-scoped contradiction in LOG-930 §5.1/§7 and aligns LOG-934 with D-15's exact replay verification after B. It does not change legacy behavior.
- **Status:** Physical Design Freeze **NO**; WP-C/WP-D implementation **not authorized**; Global Implementation Authorization **NO-GO**. No code, model, migration, SQL, settings, test, CI, workflow, command or deployment was changed or run. Implementation progress remains **40%**.

---

## LOG-935 — WP-D transaction ownership and WP-C savepoint/lock-retention model approved (2026-12-16)

Base: `main` @ `3dfba36bb81dbb251bb8ad7e6c662ef575a74529`; recorded on the LOG-934 review branch after explicit owner approval.
Canonical design: `LOG-934_WP_C_TRANSACTION_BOUNDARY_AND_ROLLBACK_RECONCILIATION.md`.
**Owner-approved architecture decision; documentation only, not implementation authorization.**

- **D-14 — transaction ownership:** WP-D owns and starts the outermost Mission Planning orchestration transaction. WP-C owns the Planning Record/Evidence persistence schema and migration only. D-12's already-approved PostgreSQL `READ COMMITTED` requirement remains unchanged, but its earlier WP-C transaction-start ownership wording is superseded by this D-14 clarification. The isolation level must be set before the first query; nested/late setup fails closed; no global `DATABASES` setting change.
- **D-15 — canonical phase and lock boundary:** `A0-U → A0-M → replay-key lookup → B → exact replay verification / savepoint { admission + C1 creation } → rejection/success finalization → outer commit`. Perform preliminary key lookup after A0-U/A0-M; acquire the complete requested Shipment set B in ascending PK order; verify the exact ordered snapshot/digest after B; A0-U, A0-M and B remain held through savepoint rollback and rejection-audit persistence.
- **D-16 — ambiguity audit commit semantics:** only an explicitly classified ambiguous-source-data result may roll back the inner savepoint and then persist the rejected Planning Record/Evidence from captured in-memory observations in the still-open outer transaction. The outer transaction must commit before HTTP 409 is returned. Infrastructure, unclassified integrity, unexpected and commit failures roll back the outer transaction and must not be reported as durable audit records.
- **D-17 — qualification boundary:** this approval settles the architecture model and documentary contradictions only. It does not prove a deadlock-free wait graph, FK deferral behavior, idempotency-race safety, exact Django transaction mechanics, or compatibility of the existing nested-atomic Mission helper. These remain pre-freeze qualification gates.
- **Source-confirmed implementation gaps remain:** A0-U is not implemented; current Mission helper has `@transaction.atomic`; its Shipment re-lock query is unordered; WP-D orchestration/caller is not implemented. These are not represented as fixed.
- **Unchanged decisions:** D-1..D-13, O-01..O-12 and U-1..U-9 remain otherwise preserved; D-12's isolation level/scope/fail-closed requirement is retained. The WP-C transaction-owner phrase is superseded only as stated above.
- **Status:** Physical Design Freeze **NO**; WP-C implementation **not authorized**; WP-D/WP-E not started; Global Implementation Authorization **NO-GO**. No code, model, migration, SQL, settings, tests, CI, workflow, command or deployment was changed or run. Implementation progress remains **40%**; documentation/decision recording does not increase implementation progress.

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

## LOG-929 WP-B — Readiness Read Port contract decisions U-1..U-9 recorded (2026-12-15)

Recorded on the architect's instruction after review of PR #78. Canonical record: LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md §14.4–§14.5.

**Approved decisions (architecture review):** U-1 `AUTHORIZATION_NOT_ACTIVE` preserved (Orders owns the Authorization lifecycle; Stores only inspects its active state). U-2 `READY` means only that the latest committed Stores readiness assertion is READY and the Authorization is active; it does not imply Store active status, payment completion, current VendorOrder validity or courier responsibility, and Pickup/Handover stays an independent final gate. U-3 no per-request revision-gap detection; the unique (authorization, revision) constraint plus latest-revision lookup suffice, and sequential revision generation is application behaviour, not a database-enforced guarantee. U-4 maximum batch 100. U-5 module `stores/readiness_read_port.py`. U-6 `recorded_at` kept as audit/evidence metadata. U-7 scalar references must be canonical positive decimal strings, otherwise rejected. U-9 read-only, non-locking, no own transaction or savepoint, no outer transaction required. **Clarifications:** `NOT_RECORDED` has `revision=None`, `recorded_at=None` and `store_ref` only after identity validation; `ReadinessSourceUnavailable` is an infrastructure failure and is never converted to `NOT_READY`. **Open:** U-8 isolation-level decision (no stronger consistency is claimed than the implementation or database guarantees). **Deferred requirement (WP-D):** before Mission creation, Store active status (Stores) and current VendorOrder operational status (Orders) must each be validated independently through their owning domains; the Read Port's READY is not widened to cover them. Implementation status: **nothing is implemented**; no code, migration, SQL, test, CI, workflow or deployment was run. WP-C, WP-D, WP-E, O-09 and O-12 are not started; `LOGISTICS_ARCHITECTURE.md` is unchanged. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

---

## LOG-929 WP-B — Readiness Read Port contract proposed (2026-12-15 — initial proposal; superseded by the decisions entry above)

**Historical status note (reconciled 2026-12-15):** the entry below is the initial proposal. Its wording that the contract, U-1..U-9 or the open questions await architecture review is historical; the section above (and §14.4 of the design) is the current authority.

Base: `main` at 63ea99c2e9fd063b2b21954026dadd4a1db64ad1 (merge of PR #77). Canonical design: LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md.

Documentation-only contract **proposal** for the Stores-owned readiness Read Port (LOG-928 decisions O-01 and O-05), awaiting architecture review; **not implemented**. Proposed shape: a read-only, non-locking, batch-capable (bounded) function keyed by the stable authorization UUID; the caller also passes its Shipment's expected VendorOrder, Store and generation so exact-generation validation is a Stores-side check; frozen typed results returned in input order with outcomes READY, NOT_READY, NOT_RECORDED, UNKNOWN_AUTHORIZATION, IDENTITY_MISMATCH and AUTHORIZATION_NOT_ACTIVE; latest revision wins (a later NOT_READY supersedes an earlier READY); three fail-closed exception classes (invalid input, inconsistent Stores data, unavailable source), and only READY admits. The port takes no row locks, writes nothing, opens no transaction or savepoint and needs no surrounding transaction, so by source inference it adds no lock-graph edge and is safe after the Shipment locks; any locking variant is forbidden without a new lock-graph review. The result is a point-in-time input, not a guarantee against later change. Source findings: `StoreOrderReadiness` is append-only with a unique (authorization, revision) constraint and a latest-revision index; the writer serializes revisions under the authorization lock; the handover path already defines latest-is-authoritative; Logistics has no readiness consumer today. Nine open questions (U-1..U-9) are listed for the architect. No Python, model, migration, SQL, Django command, test, CI or workflow was changed or run; WP-C, WP-D and WP-E are not started; O-09 and O-12 are not designed here; `LOGISTICS_ARCHITECTURE.md` is unchanged. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

This records a design proposal applying the already-decided O-01 and O-05; it creates no owner policy and changes no domain ownership. Its choices (for example the extra outcomes, `recorded_at` exposure and batch bound) become decisions only after architecture review.

---

## LOG-928 WP-A — Mission creation entry-point decisions O-01..O-12 recorded (2026-12-15)

Recorded on the architect's instruction. Canonical record: LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md §8.4.

**DECIDED:** O-01 Stores-owned Read Port for readiness (Logistics does not own readiness data); O-03 lock the Operations Membership (A0-M) with A0-U and re-check authority inside the transaction; O-05 stable authorization UUID as identity reference; O-07 unknown request fields rejected; O-11 Candidate Listing protected by `DISPATCH_MANAGE`. **DECIDED — design remaining:** O-02 independent append-only Planning Record (actor, Store, per-Shipment readiness evidence; schema/migration in WP-C); O-04 default 20 Shipments per Mission enforced in the service layer, configurable and documented (WP-D); O-06 errors 400/409/503 with stable codes (catalog in WP-E); O-08 target actor-scoped idempotency, current global key unchanged until a compatibility/migration review (WP-C/D); O-10 ambiguous data rejected and recorded for operational review with no auto-correction (recording mechanism in WP-C). **DEFERRED:** O-09 operator Mission cancellation, a separate capability, not authorized. **REQUIREMENT RECORDED — design pending:** O-12 current Stores readiness must also be checked before Offer issuance; this needs its own package (Stores contract, lock order, provider interplay) and will change `issue_mission_offer`, an exception to the earlier "Offer path unchanged" constraint.

Effects: the LOG-846 crosswalk row for `MISSION_PLAN_CREATE` becomes `A0-U → A0-M → B → C1` and `LOGISTICS_ARCHITECTURE.md` remains unchanged until the WP-D design stage, where the effect of the lock-order change must be reviewed and reconciled; no earlier approved decision is otherwise reversed. Sequence: WP-A (this record) → WP-B Read Port contract → WP-C Planning Record and migration → WP-D orchestration service, lock order and focused tests → WP-E API, Candidate Listing and focused tests; each needs its own review and authorization. Nothing is implemented; no code, migration, SQL, test, CI, workflow or production action was performed. This supersedes the earlier "no decision approved" wording of the first LOG-928 entry. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

---

## LOG-928 — Mission orchestration entry-point design (2026-12-15 — initial design stage; decisions superseded by WP-A)

**Historical status note (reconciled 2026-12-15, WP-A):** this is the initial design-stage entry. Wording below that treats the proposals or the O-01..O-12 questions as awaiting architect approval is historical; the LOG-928 WP-A section above (and §8.4 of the design) is the current authority. WP-A was documentation only; nothing is implemented.

Design-only proposal for the operator-triggered V1 Mission creation entry point (P0 items 1 and 3 of LOG-926), built on the existing `create_mission_with_manifest`, Offer/Acceptance and Outbox/Inbox/consumer paths. Source findings: Mission creation has no production caller or route; the service enforces neither a single Store nor Stores readiness (a Shipment alone is not readiness); its Shipment lock query is unordered; `Mission` has no actor attribution; an Outbox one-shot command exists (scheduling external); Pickup already reads Stores handover evidence directly. Proposals P-01..P-09 (single-Store, Stores-READY-gated, first-leg-only, operator HTTP action, non-locking Inbox/readiness reads after the ascending-PK Shipment lock, no eligibility call, no Outbox/worker coupling) and open questions O-01..O-12 await architect approval; nothing is implemented, no code, schema, migration, SQL, test, CI or workflow was run, and the Eligibility provider remains fail-closed. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

This recorded a design proposal, not an approved decision, at the initial stage (decisions were later recorded in WP-A). It creates no owner policy, does not reopen PS-01, and changes no domain ownership. Canonical design: LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md.

---

## LOG-926 — Repository-wide Logistics status audit (2026-12-15; no new domain-policy decision)

A repository-wide bounded audit was performed against main HEAD 61f0507f4504a7e62f4fc749844b6ddac0be17a6. The audit inventoried the full tree, reviewed all Python files under logistics/, all Logistics test files and migrations, the Logistics URL/settings integration points, all 18 workflow trigger definitions, and the canonical architecture/status/proof documents.

Disposition: **Logistics core implemented; end-to-end operational vertical slice incomplete; physical-design and production gates open.** Implemented source includes Orders fulfillment integration, immutable generation-scoped Shipment, Mission/Manifest, Eligibility validation, Offer/Assignment, Pickup/Custody, bilateral Courier handoff, bounded closure/recovery and Operations membership. Major gaps are operational orchestration/caller mapping, configured Courier eligibility, limited HTTP surface, final recipient DeliveryProof, exact-generation Orders completion guard and complete vertical-slice acceptance. Returns, exceptions, quote ownership migration, Facility/FacilityHold and Courier Finance remain incomplete to differing degrees; Store-nominated Courier and tracking/routing remain feature-gated; automated payout remains disabled/deferred; Support is deferred.

This is a current status/evidence reconciliation only. It creates no new owner policy, does not reopen PS-01, does not authorize upstream Accounts/Stores/Orders/Geo redesign, does not select providers, and does not grant Contract Freeze, Physical Design Freeze, blanket Implementation Authorization or Production Release Authorization. No code, tests, CI, Django commands, SQL, database connections, migrations, provider calls, external outreach, production or deployment operations were performed.

The canonical report is LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md. Continue from its P0 vertical-slice sequence; do not restart generic architecture workshops or create duplicate proof registers.

---

## LOG-925 — DeliveryProof source and authority preflight (2026-12-15; no new policy decision)

A read-only recheck of current `main` at `61f0507f4504a7e62f4fc749844b6ddac0be17a6` reconciled the existing LOG-784/785/786/787/789/791..804/812 recipient, Identity, Notification, delegate and completion decisions with current Orders and Logistics source.

Findings: Orders has checkout-time Recipient/contact/destination facts in its immutable VendorOrder-generation snapshot; Logistics persists that snapshot with the Shipment. Accounts currently has password-login mobile identity but no verified-phone claim or OTP source. No DelegateGrant implementation/source or shared Notification service/provider is present in this repository. Logistics has initial Custody and bilateral handoff lineage from which the current Courier holder is derived, but no DeliveryProof path consumes it. Orders still has no recipient-bound proof acknowledgement/guard for `shipped → completed`; parent completion aggregation is not demonstrated.

This is a work/evidence record, not a new owner policy, owner appointment, provider selection, Contract Freeze, Physical Design Freeze or implementation authorization. Provider candidates remain uncontracted. Next bounded gate is to resolve P0 source/owner dependencies in `LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md` before LOG-926 design. No code, tests, CI, Django commands, SQL, DB, migrations, provider calls or external outreach were performed.

---

## LOG-924 — End-to-End Logistics acceptance map recorded (2026-12-15)

**Work record (not a new domain-policy decision):** The owner agreed to proceed with a documentation-only acceptance map following LOG-923. The resulting `LOG-924_END_TO_END_LOGISTICS_ACCEPTANCE_MAP.md` decomposes the source-derived single-VendorOrder-generation / single-Shipment journey into stages, owners, evidence, invariants, failure/recovery cases, operational callers and preconditions for DeliveryProof.

Key acceptance rules made explicit:
- Shipment identity and every downstream operation remain bound to the exact Orders authorization and VendorOrder generation.
- Assignment acceptance is not Custody; Custody is not final customer delivery.
- Only a recipient-authorized, immutable Logistics DeliveryProof for the exact Shipment/generation may support the Orders completion acknowledgement.
- Parent Order completion waits for all required child VendorOrders/Shipments.
- UNKNOWN/replayed physical or external outcomes require bounded reconciliation; they are not treated as success.
- Orders, Stores, Accounts, Geo and Logistics retain their established ownership boundaries.

This record does **not** declare these rules newly approved domain policy, does not alter application behavior, and does not authorize implementation, tests, SQL, database access, Actions dispatch, production or deployment. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside approved narrow slices.

**Next proposed package:** LOG-925 read-only source/authority preflight for recipient authority, delegate grant, Identity/OTP, Custody-holder source, Notification dependency and Orders acknowledgement contract.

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

**LATEST LOG-920 POST-MERGE DISPOSITION — 2026-12-13:** PR [#65](https://github.com/reza-7367/LOGISTICS/pull/65) merged to `main` at `82529f037617fe2fc9844449b60ef0e540e34272`. The focused two-direction tests invoking real `add_store_member()` and registered StoreAdmin deletion, plus the manual-only PostgreSQL 18/PostGIS workflow, are now in main. Exact scope: `log-920-two-real-membership-admin-races`. The implementation captures both intermediate scheduler waits and actual app-to-app blocker edges, distinct PIDs, transaction isolation, SQL targets and final outcomes. No tests, SQL, Django commands, DB connections or Actions dispatches were run. C3 remains IMPLEMENTED / SOURCE-ALIGNED / POST-FIX RUNTIME QUALIFICATION OPEN until a separately approved exact manual run passes. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md).

**LATEST LOG-920 IMPLEMENTATION DISPOSITION — 2026-12-13:** Following owner approval, the focused C3/S.2 post-remediation qualification harness has been implemented on `cloud/log-920-c3-membership-admin-races` (base `b336b8b15d62f6f2f97bbaeaaa00cd470710bbcc`). Two TransactionTestCase schedules invoke the real membership service and registered StoreAdmin single-delete callback in both Store-lock acquisition orders; a third connection's OWNER-membership row lock deterministically schedules the paths, while the tests verify the actual app-worker wait edges, backend PIDs, SQL targets, READ COMMITTED and final outcomes. A dedicated manual-only workflow allows only `log-920-two-real-membership-admin-races` against disposable PostgreSQL 18/PostGIS and validates structured artifacts. This is implementation, not runtime evidence: no tests, Django commands, SQL, DB connections or Actions dispatches were run. The separate approval for a manual workflow run has not been granted by this implementation approval. C3 remains IMPLEMENTED / SOURCE-ALIGNED / RUNTIME QUALIFICATION OPEN. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md).

**LATEST LOG-920 C3/S.2 DISPOSITION — 2026-12-13:** Source audit on main `89aaff22cf630fd87c8a71be438c4f2c6c77efd7` confirms the LOG-902/LOG-915 Store-first remediation is already implemented: both StoreAdmin delete callbacks route through `delete_stores()`, which locks all selected Store rows in ascending PK order before the VendorOrder history guard and Collector; membership services use the same Store-first `FOR UPDATE` prefix. This corrects the source-level inverse lock order. However, no reviewed post-fix run directly races real `add_store_member()` against the real StoreAdmin deletion callback. LOG-901 Run #5 remains the pre-fix deadlock proof; LOG-915's historical helper-level order-writer race and LOG-918's Checkout/delete schedules do not substitute for the C3 membership pair. Classification: IMPLEMENTED / SOURCE-ALIGNED / POST-FIX MEMBERSHIP RUNTIME QUALIFICATION OPEN. LOG-920 proposes two controlled READ COMMITTED schedules with real application entry points, distinct backend PIDs and exact `pg_blocking_pids()` blocker evidence. No tests, SQL, Django commands, DB connections or workflow dispatches were run. Any test implementation and manual-only dispatch require separate explicit owner approvals under AGENTS.md / LOG-857. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-920](LOG-920_C3_POST_REMEDIATION_MEMBERSHIP_LOCK_QUALIFICATION_PLAN.md).

**LATEST LOG-919 CHECKPOINT — 2026-12-13:** LOG-918 is now CLOSED for its exact four real-path READ COMMITTED Checkout interleavings and two named lifecycle regressions. Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282), tested commit `531f60a6975c94f998af719732231470085db459`, passed all six tests; all four structured race records passed with distinct backend PIDs, expected `pg_blocking_pids()` blockers and final invariants. Two Checkout/StoreAdmin deletion races and two Checkout/fulfillment-authorization races showed expected one-way serialization; no deadlock occurred in these four tested cases. This does not qualify real-path REPEATABLE READ, full Admin HTTP confirmation UI, production or the global lock graph. LOG-919 reconciles prior exact-scope proofs: Checkout/Review (LOG-889/896), Checkout/add/reactivate membership (LOG-897), and real StoreAdmin Collector/add_store_member (C3/S.2, LOG-901 Run #5) each have a separate controlled PostgreSQL `40P01` deadlock proof. Return Inspection/receipt remains one-way serialization for its tested pair (LOG-898/899); LOG-916's Order/VendorOrder source finding remains bounded. C3/S.2 now requires remediation design; C4/S.3 remains deferred; O1/global writer inventory remains open. No tests or workflows were run for LOG-919. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-919](LOG-919_POST_LOG918_LOCK_GRAPH_EVIDENCE_RECONCILIATION.md).

**LATEST LOG-918 CHECKPOINT — 2026-12-13:** A focused manual-only PostgreSQL proposal is prepared for four real-path serialization cases: real Checkout vs StoreAdmin deletion in both lock orders, and real Checkout vs the existing Order-first fulfillment authorization service in both lock orders. Exact proposed labels are `orders.tests.CheckoutStoreLockGraphConcurrencyTests` plus the two directly related `StoreOrderDeleteRaceTests` regression labels (six cases total). The tests must prove the intended blocker with `pg_blocking_pids`, distinct backend PIDs, transaction isolation and final invariants. READ COMMITTED is the only proposed real-path qualification; existing REPEATABLE READ coverage remains helper-level only. Test code and dedicated manual-only workflow are not implemented; no tests/workflows were run or dispatched. Explicit approval for the exact run is still required under `AGENTS.md` / LOG-857. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md`.

**PREVIOUS LOG-917 CHECKPOINT — 2026-12-13:** Policy reconciliation found that `.github/workflows/log-915-store-lifecycle-postgres-tests.yml` had automatic `push` and `pull_request` triggers, contrary to `AGENTS.md` / LOG-857 manual-only CI policy. Historical run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) succeeded on commit `6105e7590b9cdb974afafad48d4d52e6f119bdd7` but was triggered by `pull_request`. Its exact scope included Django checks, migration drift, disposable PostgreSQL migrations/runtime-role grant-template validation, `stores.tests_lifecycle`, and `stores.tests orders.tests`. The lifecycle suite's Store/delete race tests qualify the helper-level writer/delete interleaving and stale `REPEATABLE READ` row-version failure, not an end-to-end real Checkout wait graph or production configuration. This PR removes automatic triggers and retains only `workflow_dispatch`; no workflow was dispatched or rerun. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md`.

**PREVIOUS LOG-916 CHECKPOINT — 2026-12-13:** Read-only source audit on post-LOG-915 main `b3bbf9a73cf67423351bffa275512c19b65513f8` reviewed Checkout, payment/cancellation, VendorOrder status, fulfillment authorization, Store readiness/receipt/handover, lifecycle transition and StoreAdmin deletion paths. No new Order/VendorOrder/Store deadlock is proven by source: Checkout locks Store(s) then creates new Order/VendorOrder rows, while inspected order-first services lock existing Order→VendorOrder→Store rows; the apparent order inversion lacks a shared existing Order/VendorOrder edge. Store deletion and Checkout serialize on Store and the deletion guard rejects Stores with any VendorOrder. This is bounded source reasoning, not a runtime wait-graph proof or exhaustive writer inventory. Post-merge Checkout/delete and Store/User runtime qualification remains open; no tests/workflows were run. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md`.

**HISTORICAL LOG-914 BASELINE — superseded by LOG-915 and LOG-916:** Static qualification against pinned Django 6.1.3 confirms `on_delete=SET_NULL` schedules a Collector SQL UPDATE before parent deletion, inside the Collector's same-alias atomic transaction; Collector obtains related rows through the model `_base_manager` and uses its `QuerySet.update()` path. Therefore the event row trigger must inspect every UPDATE, and a guarded default manager must not break Collector's base-manager path. Current settings default missing `DB_USER` to `postgres`; production runtime identity must be explicit/fail-closed. StoreLifecycleEvent/lifecycle fields are not implemented; StoreAdmin still has default delete paths and checkout lacks Store-first locking. Static/doc-only audit; no code, tests, SQL, migrations, DB connections, catalog queries, Django commands, workflows or runtime experiments. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md`.


> **LATEST O1 DISPOSITION — LOG-898 / LOG-899 (2026-12-10):** Run [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) passed; exact-scope runtime evidence is one-way serialization, not a deadlock. LOG-899's read-only source audit found no reverse Order-lock request in the inspected Return Inspection transaction. S10/P1 remains open as a lock-scope/business-invariant and broader writer/admin/cascade question. O1 remains PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**. See `LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md`.
> **LATEST C3/C4 DISPOSITION — LOG-900 (2026-12-12):** C3 and C4 source/Collector paths reconciled with E1/E0 schema evidence. Both remain conditional two-connection candidates; no deadlock or reciprocal wait is proven. Prepare C3/S.2 first with a deletable Store and empty PROTECT set; C4/S.3 follows only with a User/Vendor target free of Orders and every PROTECT dependant. No runtime execution is authorized by this read-only audit. See [LOG-900](LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md).
> **C3 / LOG-901 RUN #1 DISPOSITION — 2026-12-12:** Run [48962790234](https://github.com/reza-7367/LOGISTICS/actions/runs/48962790234) failed before migration/experiment because the E1 manifest env pair was missing; finalizer also lacked repo-root import path. Fixes are prepared on `cloud/log-901-first-run-fixes`; see `LOG-901_RUN1_FAILURE_AUDIT.md`. One-run authorization consumed; no second dispatch without fresh approval. No deadlock conclusion; C3 OPEN / UNCLASSIFIED.

> **C3 ORIGINAL EXECUTION GATE (HISTORICAL) — LOG-901 (2026-12-12):** Owner approved one C3/S.2 run. The manual-only workflow and harness are committed and active (workflow ID `450995071`); see [LOG-901](LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md). Status is READY / NOT DISPATCHED because the available GitHub connection cannot invoke workflow_dispatch. Owner must click Run workflow once on main. No test or database action has run.

> **CURRENT O1 EXECUTION CHECKPOINT — 2026-12-09 / LOG-897 RUN #1:** Manual run [48350453240](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240) passed source-baseline guard, harness compilation, disposable PostgreSQL preflight and all 51 A4 migrations, but failed in the harness before either membership service was invoked. Both Checkout requests returned HTTP 200 without payment redirect; the deferred User FK was not staged, member workers/NOWAIT probes/wait graphs were not reached, and no PostgreSQL `40P01` was observed. The Return Inspection SQL audit separately raised Django `TransactionManagementError` because `select_for_update()` SQL compilation was outside `transaction.atomic()`. Artifact `16306214530` (ZIP SHA-256 `438a554e8493822f4553b8fac5f75abd7e062bcfc79defb83121a042334e57a8`) and internal checksums were verified. A bounded harness-only correction was merged via [PR #29](https://github.com/reza-7367/LOGISTICS/pull/29), merge commit `eb7a7cb908018266b57fffcbef0ba46fb0001796`; no rerun has been authorized or performed. No deadlock conclusion follows. O1 remains PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**.

> **CURRENT EVIDENCE POINTER — 2026-12-09 / LOG-896:** LOG-889 corrected run #5 independently confirms the exact controlled reciprocal deadlock between the real Checkout view and real Store edit-request review service. Manual Workflow run [48307525286](https://github.com/reza-7367/LOGISTICS/actions/runs/48307525286), main commit `5fcdfbb2840b8bf43b28ada4abc203ff54bbe919`, Job `148315797229`, Artifact `16286236924`; GitHub ZIP digest and all seven payload checksums verified. The report records `protocol_completed=true`, `deadlock_proven=true`, `outcome=DEADLOCK_REPRODUCED`, reciprocal waits (Review PID 242 blocked by Checkout PID 240; Checkout COMMIT PID 240 blocked by Review PID 242), PostgreSQL `40P01`, both NOWAIT probes `55P03`, and `cleanup_passed=true` with no residual experiment backends. This is a repeat proof only for the controlled interleaving: the harness stages the actual deferred Order.user_id FK check before VendorOrder INSERT, earlier than natural COMMIT timing; A4 separately observed the natural prefix. O1 remains OPEN / PARTIALLY MAPPED; C3/C4 remain separate; no production remediation is implied. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. See `LOG-896_LOG889_RUN5_INDEPENDENT_EVIDENCE_AUDIT.md`.

> **CURRENT GOVERNANCE POINTER — 2026-12-09 / LOG-895:** Read-only expanded O1 inventory on main HEAD `5bdb571547352562c4d0e5446a5d55f2e8c0d863` found two additional conditional Store→User candidates: `add_store_member` and `reactivate_store_member` lock Store then target User with default `FOR UPDATE`; the target may also be the Checkout buyer. Ownership transfer is distinct because it uses `FOR NO KEY UPDATE`, compatible with FK `KEY SHARE`. S10/P1 remains open: `record_store_return_inspection` locks receipt and joined Store/VendorOrder/authorization without first locking Order. These are source findings, not new runtime deadlock proofs. O1 remains PARTIALLY MAPPED / OPEN; C3/C4 remain separate; no ORM/schema/production change or runtime test/SQL/workflow was authorized/performed. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. See `LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md`.

> **CURRENT GOVERNANCE POINTER — 2026-12-09 / LOG-889 PREPARATION:** Product Owner authorized preparation of one bounded reciprocal deadlock reproduction. Workflow and harness were merged to `main` via PR #17 (merge commit `f8015dac81b3721abdf3df9d17e9d22cdfc5ec34`), manual-only and main-only, using a job-local disposable PostgreSQL service. It invokes the real Checkout view and real Store edit-request review service for the same Store/User, with a controlled harness timing hook that forces the real deferred Order-to-User FK check earlier than natural COMMIT timing, then pauses Checkout before VendorOrder INSERT; the real review query locks Store and waits for that same User, and Checkout resumes to its real deferred Store-FK COMMIT wait. This limitation is documented; it does not fabricate a row lock or replace either app path. It captures the actual SQLSTATE; `40P01` is not presumed. Status is MERGED TO MAIN / NOT DISPATCHED / NOT EXECUTED. Next step is owner manual dispatch from Actions on `main`; no run exists yet. This authorization covers this bounded disposable experiment only; it does not authorize Full Suite, production actions, ORM/schema changes or global implementation. A4/C2 and A5 remain exact-scope CLOSED; O1 broader writer inventory OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. See `LOG-889_RECIPROCAL_DEADLOCK_EXPERIMENT_DESIGN.md`.

> **CURRENT GOVERNANCE POINTER — 2026-12-08 / LOG-888:** Read-only reconciliation of A4/A5 and current application source establishes a concrete candidate cycle between Checkout's deferred User→Store FK-check prefix and Store edit-request review's joined Store→submitter-User `FOR UPDATE` prefix. The review service uses the same exact joined query captured by A5; the same submitter User can also be the Checkout buyer because Checkout has no Store-membership exclusion. This is a candidate, not a reproduced deadlock: observations came from separate disposable databases and one-way schedules; no reciprocal execution or `40P01` exists. A4/C2 and A5 are closed only for their exact scopes; O1 broader writer inventory remains OPEN. A dedicated reciprocal disposable-PostgreSQL reproduction requires separate owner authorization. No code, ORM, migration, test, workflow, Full Suite or production action was performed. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices. See `LOG-888_A4_A5_CROSS_WORKFLOW_LOCK_GRAPH_RECONCILIATION.md`.

> **CURRENT GOVERNANCE POINTER — 2026-12-08 / LOG-887:** A4 run `48127446049` (artifact `16198391334`) passed both authorized real-Checkout variants on main commit `eccd6d70814922f7066af4551e298c307b015c68`; artifact ZIP digest and all seven listed file checksums independently verified. In each variant Checkout was observed at `COMMIT`, blocked exactly by the Store holder, while an independent buyer-User `FOR UPDATE NOWAIT` probe returned `55P03`. At the wait snapshot only the Store holder and Checkout were client backends, so the conflicting User lock belonged to the in-flight Checkout transaction. Both workers committed after Store release with expected Order/VendorOrder/address counts. **C2 is CLOSED for the exact two A4 variants, fixture, schema and plan; the Checkout User-before-Store prefix is observed.** LOG-881/A5 had observed Store-before-User for its exact joined review-query scope. The opposing bounded prefixes form a concrete cross-workflow deadlock candidate, but no reciprocal schedule, actual deadlock or `40P01` has been demonstrated. O1 broader reconciliation remains OPEN / EVIDENCE-FIRST; C3/C4 and global writer inventory remain separate. No ORM/code/schema/production change or reciprocal test was performed. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. See `LOG-887_A4_RUNTIME_OBSERVATION_AUDIT.md`.

> **CURRENT GOVERNANCE POINTER — 2026-12-08 / LOG-882:** LOG-881/A5 is CLOSED for its exact bounded query/fixture/plan and supports Store-before-submitter-User in that execution. LOG-882 source reconciliation found Store-first explicit prefixes in the named Store services, but Checkout's deferred UserAddress/Order User FKs and VendorOrder Store FK leave a conditional User-before-Store edge unresolved because RI-trigger execution order is unknown. O1 remains OPEN; next evidence is the existing LOG-865 A4 Checkout ordering observation under separate authorization. No ORM change, A4 execution, test, SQL or workflow is authorized by LOG-882. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices.

> **PRECEDING CHECKPOINT — 2026-12-08 / LOG-880:** A5 run `48002865210` on `main` / `0a9adcc` is INCONCLUSIVE in both schedules because H's transaction reused a stale `pg_stat_activity` current-activity snapshot taken before R existed. `pg_blocking_pids(R)` did identify H. Both rollback proofs and disposable-database cleanup passed; no deadlock was recorded. O1/A5 remains OPEN; Physical Design Freeze = **NO**; one-run authorization consumed; further code change/dispatch requires separate owner authorization.

> **CURRENT GOVERNANCE POINTER — 2026-12-07 / LOG-873:** LOG-870 C1/E0 remains closed within its exact evidence boundaries. LOG-873 E1 was executed once and is now independently artifact-verified: run `47700284161`, artifact `16008453643`, ZIP SHA-256 matches GitHub API and all 12 file checksums pass. This is evidence only, not a new binding lock-design decision. O1 joined `FOR UPDATE` includes Store and submitter User in its lock scope, but acquisition order is unknown. C2/C3/C4/O1 remain open; A4/A5/S.2/S.3 and Full Suite remain separately gated. Global writer inventory incomplete. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices. Repository: reza-7367/LOGISTICS / main.
>
> **CURRENT GOVERNANCE POINTER — 2026-12-03 / LOG-857:** LOG-857 records the owner's binding manual-only CI instruction: no automatic push/pull_request runs and no test/CI dispatch without explicit owner approval; focused scope only, Full Suite separately approved. LOG-856 Orders lock-target hardening is merged at a06db640aafdefed5098d81ff8c3cb77e8a6dc02; local PostgreSQL catalog and exact Orders SQL evidence are recorded in LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md. Remaining technical gaps are Recovery/Courier A0-I, the consolidated wait-for graph, adversarial concurrency matrix and trigger-behavior tests. OP-18 remains unimplemented/unqualified. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work. Repository scope at that checkpoint: reza-bagheri66/LOGISTICS / main (superseded by LOG-858).


## LOG-819 — Field Verifier Authority and OP-18 Source Review (2026-12-03)

**Owner decision — APPROVED:** V1 introduces no new Field Verifier role. A physical inspection admissible for OP-18 may be performed only by an active `DISPATCH_SUPERVISOR` or `LOGISTICS_ADMIN` who is physically present at the relevant location and records the inspection under their own authenticated account, including inspector identity and observation time. The case opener and every evidence recorder are ineligible to resolve that same case. If no qualified, physically present inspector is available, the case remains open / `REVIEW_REQUIRED`; a photograph alone, remote assertion, or inference cannot establish Custody.

**Source review findings:** Current `LogisticsOperationsMembership` already defines `LOGISTICS_ADMIN`, `DISPATCH_SUPERVISOR`, and `LOGISTICS_AUDITOR`, but the existing permission map currently exposes only `dispatch.manage`, `assignment.close`, and `audit.read`; OP-18 permissions are not wired. Current `CourierCustodyTransfer` requires a one-to-one ordinary `CourierCustodyHandoff`; its model validation rejects Operations-review handoffs and requires independently authenticated RELEASE and RECEIPT assertions. Those invariants must remain intact for normal transfers. Current `MediaAsset` ingestion performs Catalog-specific derivative generation and rights review, so it must not be reused for Custody evidence; the separate byte-preserving private-evidence capability remains the approved direction.

**Gate status:** LOG-819 closes the owner-policy question for physical inspector eligibility only. It does not freeze the physical schema or authorize implementation. Still required before Physical Design Freeze: inspect existing migration/trigger coverage and backfill constraints; specify the source-discriminated transfer ledger with exactly-one-source database enforcement; qualify permission enforcement and separation-of-duties at service and database boundaries; verify private-storage retry/compensation and access-audit failure semantics; and review backup/restore retention alignment. No code, migration, API, or test was changed or run by LOG-819.

## LOG-720 — Courier Eligibility Port, Mission Offers and Atomic Assignment (2026-12-01)

Implemented a fail-closed Courier eligibility port, immutable MissionOffer, MissionAssignment and transactional issue/accept services. An offer is bound to one Courier, exact Mission and sealed manifest, source-backed eligibility evidence/hash, idempotency key and explicit expiry. The injected provider must attest identity verification, PinMarket admission, operational activation, vehicle qualification, blocking restrictions, per-Shipment dispatch eligibility, Mission compatibility and Store nomination applicability. The default provider remains unconfigured and refuses issuance; no external authority is simulated.

Acceptance locks Mission then Offer and commits one whole-manifest Assignment atomically. OneToOne constraints and Mission row serialization prevent two Couriers from winning. Assignment acceptance does not create Pickup or Custody. Physical design: `LOGISTICS_MISSION_OFFER_ASSIGNMENT_DESIGN.md`.

Validation: GitHub Actions run `46702511903` passed on commit `aa3a97383397e0ca121436c66d0b7b566b1b4818`; Django check, migration consistency and all 29 Logistics tests passed. Synthetic provider fixtures are test-only. No Full Suite.


## LOG-721 — Atomic withdrawal of competing Mission offers (2026-12-01)

On successful acceptance, the winning offer is marked ACCEPTED and every other still-ISSUED offer for the same Mission is marked WITHDRAWN in the same transaction as Assignment creation and Mission transition to ASSIGNED. The Mission row lock serializes this operation against offer issuance and competing acceptances. No offer fan-out or notification delivery is implied; this closes the persisted state of offers already issued.

Verification: GitHub Actions run `46703661444` passed on commit `bf2bd0d851bfc249e72fb6a25abaff1a07f2e2cd`. Django configuration check and migration consistency passed; all 29 Logistics tests passed, including PostgreSQL concurrent acceptance. Focused regression asserts the winning offer is ACCEPTED and the competing offer is WITHDRAWN. No Full Suite. This change does not qualify real Couriers or authorize production dispatch.

## LOG-722 — Pickup & Custody preflight (2026-12-01)

Read-only current-main inspection confirms the existing source-side prerequisites now present in this repository: Orders fulfillment authorization generations; Stores versioned Courier nomination; Store order-specific readiness; and immutable Store package-handover evidence bound to authorization generation, Shipment reference, Pickup-attempt reference and Courier principal. The Store service independently validates membership authority, current READY, active authorization, Store/VendorOrder consistency, pinned delivery responsibility and active Store nomination where applicable.

The Logistics application still has no Pickup/Custody persistence or services. It has no Courier-arrival or Courier-receipt assertion, no per-Shipment current Custody record/transition, and no Pickup tests. The Assignment Courier principal remains opaque; no verified mapping from authenticated accounts.User to that principal is implemented. Consequently, public arrival/receipt operations remain blocked until that trusted mapping is explicitly defined and enforced. Store handover alone is not Pickup/Custody.

A second integration gap is recorded: Orders currently permits the shipped transition after active fulfillment authorization plus Store handover, without requiring a completed three-part Logistics Pickup/Custody result. This must be corrected in the Orders-owned status guard as part of the integrated Pickup acceptance slice, without moving commercial status ownership into Logistics.

No code, migration, API, test or CI execution occurred in this read-only preflight. Existing proof identifiers OP-06..OP-09 and OP-25..OP-26 are reused; no new proof family is created. Global Contract/Physical Design Freeze and Production approval remain unchanged.

Next action: establish the trusted Accounts-principal-to-Courier-principal mapping, then implement the bounded Logistics Pickup/Custody slice and its Orders integration guard with focused PostgreSQL proof.

## LOG-723 — Owner decision: authenticated Accounts principal mapping (2026-12-01)

The Product Owner approved **Option A** for the Logistics Courier identity bridge:

- The canonical Logistics `courier_principal_ref` is the string representation of the authenticated internal `accounts.User.pk`.
- Courier arrival and receipt commands must receive the authenticated Accounts user/principal from the trusted request boundary and derive the reference server-side. A caller-supplied Courier reference, mobile number, Store membership, GPS coordinate or Store nomination is never authentication evidence.
- The mapping establishes identity correlation only. It does not prove identity verification, PinMarket Courier admission, operational activation, vehicle qualification, Store nomination applicability or dispatch eligibility; those remain separate source-backed predicates and the default eligibility adapter remains fail-closed.
- Store nomination and StorePackageHandover must use the same canonical principal reference for the nominated Courier. Existing opaque references require reconciliation; no automatic conversion or guessed mapping is permitted.

**Next bounded implementation:** Logistics PickupAttempt + Courier-arrival assertion + Store handover reconciliation + Courier-receipt assertion + one-per-Shipment Custody proof, followed by the Orders-owned `shipped` guard requiring that exact completed Custody proof. Preserve Orders commercial-state ownership and Stores handover ownership. Use focused PostgreSQL validation; do not run Full Suite without a specific cross-domain reason.


## LOG-724 — Pickup & Custody implementation (2026-12-01) — IMPLEMENTED / CI VERIFIED

Implemented the Logistics-owned physical pickup evidence slice using the LOG-723 owner-approved principal mapping:

- Pickup arrival is recorded only for the authenticated active Accounts user whose `str(user.pk)` matches the exact MissionAssignment Courier principal. The request never supplies a trusted Courier principal.
- The arrival is bound to the exact assigned Shipment and sealed Assignment manifest, with idempotent immutable PickupAttempt evidence.
- Courier receipt is accepted only after a Stores-owned StorePackageHandover is found for the exact Store, Orders authorization reference/generation, Logistics Shipment reference, PickupAttempt reference and Courier principal.
- Receipt is a separate immutable CourierReceipt assertion. A unique per-Shipment ShipmentCustody record is created atomically from the matching arrival + Store handover + receipt evidence.
- The Logistics services are internal service-layer operations only; no public endpoint or production identity/eligibility integration is introduced. Courier eligibility remains fail-closed at offer issuance.

Focused tests cover authenticated principal derivation, assignment/manifest binding, idempotency, missing handover rejection, exact handover matching and custody creation. GitHub Actions run `46707483533` passed on commit `f1b68dd13d6295277d94bb3d410a1af15a90320e` (29 Logistics tests).


## LOG-725 — Orders shipped guard requires confirmed Logistics Custody (2026-12-01) — CI VERIFIED

The Orders-owned `VendorOrder.change_status('shipped')` transition and available-actions projection now require confirmed Logistics `ShipmentCustody` for the exact active fulfillment authorization generation and its exact VendorOrder, Store and Shipment references. The guard verifies the complete evidence chain: matching MissionAssignment, PickupAttempt, authenticated arrival principal, CourierReceipt principal and Stores-owned StorePackageHandover reference. Store handover alone is insufficient and cannot expose or authorize the `shipped` action.

Positive Orders/Stores transition fixtures now construct the actual Logistics evidence chain. A negative regression test proves that a Store handover without Logistics Custody cannot ship the VendorOrder. User-facing validation wording preserves the Store handover explanation.

Verification: GitHub Actions run `46714621606` passed on commit `fca0508df663205336fb10f79cb725d2e64f9f0e`; the Orders and Stores PostGIS job completed successfully, including Django configuration and migration consistency checks and the focused Orders/Stores test suite. No Full Suite. Global Contract Freeze, Physical Design Freeze and Production approval remain NO-GO.


## LOG-726 — Prevent overlapping active Mission reservations for one Shipment (2026-12-01) — IMPLEMENTED / CI VERIFIED

The Mission manifest creation service now rejects a Shipment that is already a member of another non-terminal Mission in PREPARED, OFFERED or ASSIGNED state. This closes a lifecycle gap identified against the Session 03.25 invariant that a Shipment must not have overlapping active operational responsibility.

Terminal CANCELLED missions no longer reserve the Shipment, allowing a later explicitly created successor Mission after the prior operational context is closed. No new schema or proof family is introduced; this is a service-level lifecycle guard with focused regression coverage.

Next verification: Logistics-focused PostgreSQL CI on the commit containing this guard. Contract Freeze, Physical Design Freeze and Production approval remain unchanged.


**Implementation correction:** the reservation guard now locks the referenced Shipment rows with `select_for_update()` before evaluating active Mission membership. This serializes competing Mission creations for the same Shipment and closes the concurrency window between the membership check and manifest creation. Idempotent replay is evaluated against the exact reconstructed snapshot before the active-reservation rejection, so a legitimate same-key replay remains idempotent.


## LOG-727 — Guard Mission closure behind Assignment closure (2026-12-01) — IMPLEMENTED / CI VERIFIED

An ASSIGNED Mission may not transition to CLOSED while its MissionAssignment is absent or not CLOSED. This preserves the lifecycle boundary that Assignment closure is a separate responsibility transition and prevents Mission closure from orphaning an active/closing Assignment. The guard is model-level and covered by a focused regression test. Mission closure does not itself imply Shipment delivery, Custody release, return receipt, cancellation, or settlement.

Verification: GitHub Actions run 46720034501, Attempt 2, passed on commit 9d275152ca0fa27c4859dfda0114f1f26aa6e882. The Logistics Validation job, including Run Logistics tests, completed successfully. This is the Logistics application validation job, not a Full Suite.


## LOG-728 — Minimal Assignment closure and per-Shipment Custody boundary (2026-12-01) — OWNER-APPROVED DESIGN

The V1 contract deliberately keeps two concepts only: MissionAssignment owns operational responsibility for the whole mission; ShipmentCustody records physical handover evidence per Shipment. The existing ShipmentCustody row proves only the initial Store-to-Courier receipt and is not a complete current-holder ledger or proof of customer delivery/return.

Closure rules: (1) pre-pickup Assignment closure is allowed only when every sealed-manifest Shipment has no PickupAttempt and no ShipmentCustody; (2) arrival without confirmed receipt/custody requires RECONCILIATION_REQUIRED; (3) confirmed Courier custody cannot be normally closed until explicit delivery/return evidence exists; (4) every Shipment in a multi-Shipment manifest must independently satisfy the closure rule. Reuse existing states; add no workflow engine, speculative statuses, or generic transfer orchestration.

The detailed contract is LOGISTICS_ASSIGNMENT_CLOSURE_CONTRACT.md. This is design only: no Assignment closure service, migration, API, or new test has been implemented in LOG-728. Next bounded implementation is the focused pre-pickup closure service and regression tests; post-pickup closure remains blocked until the Pickup & Delivery evidence slice exists. No Contract Freeze, Physical Design Freeze, or Production approval is implied.


**LOG-728 implementation update (2026-12-01):** The bounded pre-pickup closure service and Courier closure-request service are committed. Courier request is limited to the assigned authenticated Courier; final closure requires an injected Operations authorizer and fails closed when no verified authorizer approves. Model-level direct transition to CLOSED is guarded by scoped service authorization. Receipt remains allowed while Assignment is CLOSING so an in-flight Store handover can complete. Arrival without confirmed receipt moves to RECONCILIATION_REQUIRED. Confirmed ShipmentCustody prevents closure and preserves CLOSING even when Operations invokes closure directly; a focused regression was added. Latest code/test commits: `47c75d80` and `e8b8bf1a`. CI for the latest test commit is pending. Real Operations role/permission source is not present in the inspected Accounts User model; production authorizer wiring and any public Operations endpoint remain blocked. No delivery/return proof, Custody release, global freeze, or production approval is implied.


## LOG-729 — Operations identity and Logistics-owned authorization (2026-12-01) — OWNER APPROVED

The Product Owner approved the boundary: **Accounts owns authentication and canonical user identity; Logistics owns operational roles and permissions.** Dispatch/Operations authority must not be inferred from generic Accounts flags such as `is_staff`, Store membership, Courier identity, or request-supplied role claims.

V1 authorization is intentionally small and Logistics-local:

- `LOGISTICS_ADMIN`: Logistics operational administration, dispatch authority, closure approval and audit access.
- `DISPATCH_OPERATOR`: routine dispatch/assignment operations; no final Assignment closure approval.
- `DISPATCH_SUPERVISOR`: dispatch oversight and final pre-pickup Assignment closure approval.
- `LOGISTICS_AUDITOR`: read-only operational audit access; no state-changing permission.
- Courier remains a distinct operational principal, not an Operations staff role. Courier self-service permissions continue to be enforced against the exact assigned `courier_principal_ref`.

Permission checks are server-side and fail-closed. Only an active Logistics membership grants permissions. The closure approval permission is limited to Logistics Admin and Dispatch Supervisor. No generic RBAC engine, public endpoint, automatic staff provisioning, or cross-domain Accounts role is introduced. The role model must retain the Accounts user as its identity foreign key while keeping all Logistics role semantics inside Logistics.

Verification: GitHub Actions run `46729973736` completed successfully on `25afcb2bf5da2d4cb8c5a894d3645ef99afad39b`; the focused Logistics Validation job, including the Logistics tests, passed. This verifies the preceding multi-Shipment unresolved-arrival regression, not the yet-to-be-implemented role model. Next bounded slice: implement the minimal Logistics membership/permission service and replace the injected closure-authorizer seam with the Logistics-owned permission check; add positive and negative role tests and a mixed-manifest confirmed-Custody regression. Keep public Operations endpoints blocked until that slice is verified. No global freeze or Production approval is implied.


### LOG-729 implementation update — Logistics-owned role enforcement (2026-12-01)

Implemented the minimal Logistics-owned Operations membership and permission boundary:

- Added `LogisticsOperationsMembership`, a one-to-one relation to the authenticated Accounts user with explicit V1 role and active flag; migration `0006_logistics_operations_membership` adds the table.
- Added a small fail-closed permission map: Logistics Admin and Dispatch Supervisor may approve pre-pickup Assignment closure; Dispatch Operator may manage dispatch but cannot close; Logistics Auditor is read-only.
- Registered the model in the Logistics model facade and replaced the injected closure-authorizer seam with a direct Logistics permission check. Missing/inactive user or membership and unknown roles deny closure.
- Added role-matrix, inactive/missing membership, operator-denial and mixed-manifest confirmed-Custody regressions. Updated the older Mission closure fixture to use a real supervisor membership.

CI run `46731245174` exposed one stale legacy test still passing the removed `operations_authorizer` argument; Django configuration and migration consistency passed, and the other 52 tests completed without failure. The stale fixture was corrected in commit `727574218f9ba2af91715dc333d2833f077e4b23`. Verification run `46731572216` is now in progress on that commit; do not claim this implementation CI-verified until its conclusion is success.

Provisioning/management of Operations memberships and any public Operations endpoint remain outside this slice. No automatic role assignment, generic RBAC engine, global freeze or Production approval is implied.


### LOG-729 CI verification — PASS

GitHub Actions run `46731572216` completed successfully on code commit `727574218f9ba2af91715dc333d2833f077e4b23`. The Logistics app checks job passed Django configuration, migration consistency and the complete Logistics test suite, including the Operations role matrix, the updated Mission closure fixture and mixed-manifest confirmed-Custody regression. This is the Logistics Validation job, not a repository-wide Full Suite. The subsequent commits in this update are documentation-only. The role-enforcement implementation is CI VERIFIED for this bounded slice; membership provisioning and public Operations endpoints remain out of scope. No global freeze or Production approval.


## LOG-730 — Controlled Operations membership provisioning (2026-12-01)

V1 membership administration is deliberately limited to Django Admin and active platform superusers. This is a bootstrap/administrative boundary only; `is_staff` does not grant Logistics operational permissions, and a platform superuser does not receive Dispatch permissions unless an explicit Logistics membership is granted. No public membership-management API or self-service role assignment is introduced.

Implementation committed:

- Added a single transactional `grant_or_update_membership` service. It accepts only an authenticated, active platform superuser, validates the explicit Logistics role, and refuses to activate a membership for an inactive Accounts user.
- Added a superuser-only Django Admin registration for Logistics membership. Existing membership identity is immutable in the change form; records cannot be deleted and are revoked by setting `is_active=False`.
- The service serializes active Logistics Admin demotion/deactivation checks and prevents removal of the last active Logistics Admin.
- Added tests for non-superuser and inactive-superuser denial, create/update, role validation, inactive Accounts users, last-admin protection, admin visibility and no-delete behavior.

Files: `logistics/operations/services.py`, `logistics/operations/admin.py`, `logistics/admin.py`, `logistics/tests/test_operations_membership_management.py`.

CI run `46732571181` completed successfully on code commit `5cf93bdc5db280b0aa888b9ac1f38f0d3ed75ac0`. The Logistics Validation job passed GDAL/GEOS/PROJ installation, dependency installation, Django configuration checks, migration consistency checks and the complete Logistics test suite. This verifies the bounded LOG-730 membership-provisioning slice; it is not a repository-wide Full Suite. No public Operations endpoint, Production approval or global freeze is implied.


## LOG-731 — Minimal authenticated Dispatch HTTP boundary (2026-12-02)

V1 Dispatch exposure is intentionally limited to two state-changing HTTP endpoints around the existing lifecycle services:

- POST /logistics/dispatch/offers/ — authenticated Logistics Operations users with dispatch.manage may issue a Mission offer to a selected Courier principal. The endpoint does not bypass source-backed eligibility; if the configured Courier eligibility provider is absent, the endpoint fails closed with service-unavailable semantics.
- POST /logistics/dispatch/offers/<offer_reference>/accept/ — an authenticated Courier may accept only an offer addressed to that Courier principal. The HTTP boundary derives courier_principal_ref from the authenticated Accounts user and does not accept it from the request body.

The endpoints are thin HTTP adapters over issue_mission_offer and accept_mission_offer; lifecycle invariants, idempotency and concurrency remain in the domain services. No generic API framework, public membership-management endpoint, or alternative state mutation path is introduced.

Focused endpoint regression tests cover Operations authorization, fail-closed eligibility configuration, Courier identity binding, wrong-Courier rejection and acceptance idempotency.

Implementation commits: c6bd0b1e9fa0a8a6d86a71bf4c54d84b3e872e48, 0857f339258ac6270dd9f5c8b3e9aa3ca20d8a8b, 7ca3c997b5149a7b0467c94261e7ca883db92ff0, d41997bc0d065dece3a4058a7153e53bd01a8ed8. CI verification is pending; do not claim LOG-731 verified until the Logistics Validation run completes successfully.


LOG-731 CI verification — PASS

GitHub Actions run `46810312086` completed successfully on code commit `66942060d615105822f553564a8ed57245a4d8ff`. The Logistics Validation job passed the Django/configuration and Logistics test checks, including the authenticated Dispatch HTTP boundary regressions. The endpoint tests now explicitly cover unauthenticated offer creation (`401`), malformed JSON (`400`), and rejection of caller-supplied Courier identity during acceptance. This verifies the bounded LOG-731 HTTP exposure slice only; no global freeze or Production approval is implied.

The next bounded step is a contract review of the two exposed endpoints: request/response fields, status/error mapping, authentication/authorization, idempotency and eligibility failure semantics. Further Dispatch surface should be added only if that review identifies a required V1 boundary.


## LOG-732 — Courier Offer Discovery Boundary (2026-12-02) — IMPLEMENTED / CI VERIFIED

The V1 Dispatch HTTP boundary now includes authenticated Courier offer discovery on the existing `/logistics/dispatch/offers/` collection path. GET derives `courier_principal_ref` from the authenticated Accounts user and returns only that Courier's non-expired `ISSUED` offers. The response contains the minimum actionable metadata: offer reference, Mission reference, sealed manifest revision reference, status, expiry/creation timestamps and Shipment count. Internal eligibility snapshots/hashes are intentionally excluded.

No pagination, history surface, generic filtering API, eligibility evidence exposure or alternate lifecycle mutation path is introduced. Accepted, withdrawn and expired offers are not returned by this actionable discovery view. This keeps V1 small while giving a Courier a server-authoritative list of offers that can be accepted through the existing acceptance endpoint.

Verification: GitHub Actions run `46811506355` passed on code commit `b0bdd0632bb27b4bccc7bc80491440bcf227a527`; Django configuration, migration consistency and the complete Logistics test job passed. No Full Suite.

Next: bounded review of whether a separate read-only Mission/manifest operational-detail boundary is needed for Courier decision-making. Routing/Planning and Pickup/Delivery HTTP surfaces remain separate bounded stages.


## LOG-733 — Courier Pre-Acceptance Mission Information Boundary (2026-12-02) — GAP ASSESSED / OWNER DECISION REQUIRED

Before adding a Courier Mission detail endpoint, the current source implementation was compared with the logical Orders/Shipment and Recipient contracts. The immutable Shipment snapshot currently exercised by Logistics contains Order/VendorOrder/Store identifiers and item Product IDs/quantities. The Shipment resolver validates those references and snapshot integrity, but does not require/preserve Store display/location, order-time recipient or delivery destination details. Orders and Stores models contain some address/location fields, but mutable source-model fields are not evidence that the authorized fulfillment snapshot carries pinned, owner-approved facts.

Decision: do not build a Mission detail endpoint yet. A useful pre-acceptance projection needs a source-backed per-Store pickup context and a privacy-approved destination disclosure level. Proposed least-privilege boundary withholds recipient full name/contact and exact destination by default; exact execution details after acceptance are limited to the authenticated Courier holding the active Assignment and must come from immutable order-time snapshots. The owner must choose A (no destination detail before acceptance), B (coarse area only; recommended when source-backed), or C (exact destination before acceptance, requiring explicit privacy/security approval). If coarse area cannot be sourced reliably, use A rather than deriving or guessing it.

Detailed assessment and prerequisites are recorded in `LOGISTICS_COURIER_PRE_ACCEPTANCE_INFORMATION_CONTRACT.md`. No endpoint, payload, schema, migration or code was introduced. Documentation-only change; no CI run was required. The detail endpoint remains blocked until the owner decision and Orders/Stores source snapshot conformance are established.


## LOG-733 — Owner decision: pre-acceptance destination disclosure (2026-12-02)

The Product/Domain Owner approved **Option B with mandatory Option A fallback** for V1 Courier offer context:

- Before acceptance, a coarse, non-identifying destination area may be disclosed only when Orders supplies it in a stable, trustworthy, immutable order-time fulfillment snapshot with source revision and integrity validation.
- If the area is absent, stale, ambiguous, conflicting, malformed or otherwise untrusted, disclose no destination information (Option A). Never infer or approximate an area from missing facts.
- Exact destination street address, exact coordinates and recipient contact remain withheld before acceptance. Option C is not approved.
- The decision applies per Shipment and must preserve multi-Store/multi-destination boundaries.

This closes the owner-decision dependency only. The Mission detail endpoint remains blocked until Orders/Stores provide owner-confirmed versioned source snapshots, Logistics validates and preserves them immutably, and the privacy allowlist plus cross-Courier/multi-Store regression tests are in place. No endpoint, payload, schema, migration or code was authorized by this decision. Documentation-only update; no CI run required.


## LOG-733 — Source snapshot evidence correction (2026-12-02)

Follow-up inspection of the actual `orders/services.py::_fulfillment_snapshot` corrected the initial fixture-only assessment. Orders already creates a generation-scoped immutable authorization snapshot containing recipient name/phone and exact address/optional coordinates; Store name/address/phone/optional coordinates, preparation minutes, operating-hours revision and weekly-hours rows; courier responsibility and optional Store Courier nomination; VendorOrder delivery fee/distance; and item details. Stores readiness remains a separate append-only authorization-generation-scoped event stream.

Logistics persists the supplied JSON snapshot and SHA-256 immutably and validates schema/hash plus top-level Order/VendorOrder/Store identity consistency. It does not yet validate the complete nested field schema/types/privacy classifications. The current Logistics dispatch test fixture is narrower than the actual Orders snapshot builder and must be aligned before endpoint implementation.

The approved B policy still has a concrete source gap: Orders does not currently provide an explicit coarse destination area/zone. Exact destination address/coordinates and `delivery_distance_km` are not a substitute; Logistics must not infer a zone from them. Until an Orders-owned, versioned coarse-area fact is added to the immutable snapshot, the mandatory A fallback applies (no destination detail before acceptance). Store readiness must not be inferred from preparation minutes or weekly hours.

This correction does not authorize a Mission detail endpoint. Next bounded work is to define the Orders-owned coarse-area field semantics and revision contract, then strengthen Logistics nested snapshot validation and pre/post-acceptance allowlists. Store phone, recipient PII, exact destination and raw snapshot JSON must never be exposed by the pre-acceptance projection. Documentation-only correction; no CI run required.


## LOG-733 — Owner refinement: street-level destination preview (2026-12-02)

Pre-acceptance Courier destination preview is approved to show city, neighborhood, street and alley when applicable, while withholding building number, apartment/unit, floor, entrance/access instructions, recipient name/phone and exact coordinates. The complete address is available only after acceptance to the authenticated Courier holding the active Assignment, subject to Recipient/Identity policy and audit.

Orders currently stores `Order.address` as free-form text plus optional exact coordinates; there are no structured city/neighborhood/street/alley components. Orders must define a structured validated address source and pin the preview components, stable source identifiers/revisions and captured display labels into a versioned immutable fulfillment snapshot. City, neighborhood and street are required; alley may be null only when explicitly not applicable. If required data is absent, invalid, stale or conflicting, Logistics must expose no destination preview (A fallback). It must not heuristically parse free-form address text or derive components from coordinates. The endpoint remains blocked pending source contract, nested snapshot validation, privacy allowlists and tests.



## LOG-734 — Structured Destination Address Contract (2026-12-02) — DRAFT / OWNER ACCEPTANCE PENDING

Read-only inspection of current `accounts.models.UserAddress`, `accounts.forms.UserAddressForm`, `orders.forms.OrderCreateForm`, `orders.views.order_create`, `orders.models.Order` and `orders.services._fulfillment_snapshot` confirms:
- saved UserAddress contains province/city as text, free-form address, recipient details, postal code and optional exact coordinates; it has no structured neighborhood/street/alley or stable geographic component references;
- checkout supports saved and one-off addresses, but the one-off path does not consistently capture province/city unless the user elects to save the address;
- Order stores free-form exact address and optional exact coordinates;
- fulfillment snapshot v1 pins exact address, recipient PII and optional coordinates, but has no separate preview-safe structured object;
- the geo package inspected provides spatial/coordinate helpers, not a geographic directory; Store.neighborhood is not a customer-address directory.

A draft ownership split is proposed: Accounts/address-book owner controls reusable personal addresses; Orders controls checkout-submitted destination facts and immutable generation snapshots; a platform-selected Geo/Location authority controls stable geographic IDs/hierarchy/revisions; Logistics consumes only the immutable validated snapshot and never parses free text or reverse-geocodes coordinates. This is a proposal only and does not constitute acceptance by those domain owners.

Proposed preview requires city, neighborhood and street. Alley is nullable only when the source explicitly confirms it does not apply. Stable IDs/revisions are required where supported; labels are pinned at authorization time. If required components are absent, unresolved, stale, conflicting or untrusted, LOG-733 Option A applies (no destination preview for that Shipment). Legacy v1 snapshots remain immutable and receive no reconstructed preview. A new snapshot schema version and migration sequencing are not yet selected.

Open owner/domain decisions: authoritative geographic directory/provider and owner; verification mechanism; Accounts vs dedicated Address domain ownership; whether user-entered but unresolved labels can ever qualify; concrete schema and new snapshot version/rollout; privacy/security acceptance. See `LOGISTICS_LOG_734_STRUCTURED_DESTINATION_ADDRESS_CONTRACT_DRAFT.md`.

No code, schema, migration, endpoint or API was changed. Documentation-only; no CI run applicable. LOG-733 Mission detail endpoint remains blocked.


## LOG-735 — Proposed Geo/Location domain boundary (2026-12-02) — DRAFT / OWNER ACCEPTANCE PENDING

Proposed that Geo/Location own authoritative geographic reference entities, supported hierarchy/relationships, stable IDs, aliases/localized labels, lifecycle/revision semantics, provenance and coverage metadata. It must remain country-agnostic and must not own personal saved addresses, recipient PII, building/unit/access details or private Order delivery pins. Accounts (or an appointed Address owner) retains reusable address-book ownership; Orders owns checkout-submitted destination facts and immutable generation snapshots; Logistics consumes only the pinned snapshot and must not reconstruct previews from mutable Geo/Accounts records or coordinates. No external provider/dataset, initial country coverage, deployable service boundary, schema or API transport is selected. Platform owner must appoint the Geo owner and approve the data-source strategy; Geo, Accounts, Orders and Privacy/Security acceptance remain pending. LOG-733's strict preview fallback remains unchanged: missing/untrusted required geographic components result in no pre-acceptance preview. Documentation-only; no code or CI change.


## LOG-736 — Geo/Location independent-domain ownership — OWNER APPROVED (2026-12-02)

The Product/Platform Owner explicitly approved defining Geo/Location as an independent domain in the PinMarket architecture and confirmed that the Product/Platform Owner retains ownership and decision authority. See `LOGISTICS_LOG_736_GEO_DOMAIN_OWNERSHIP_DECISION.md`. This approval establishes domain ownership, not blanket acceptance of the detailed LOG-735 contract or authority to implement changes in Accounts, Orders, Geo or Logistics. Geo/Location is expected to own geographic reference facts only; reusable personal addresses remain with Accounts or a separately appointed Address owner, Order-specific facts/snapshots with Orders, and Logistics consumes pinned snapshots. Provider/dataset, country coverage, licensing, schema, API and deployment topology remain undecided. LOG-734/735 cross-domain acceptance remains pending; LOG-733's strict no-preview fallback remains unchanged. Documentation-only; no CI run required.



## LOG-737 — V1 geographic requirements and Courier pre-acceptance map preview (2026-12-02)

The Product Owner approved a map-based preview in the Courier's pre-acceptance Mission context. The requirements baseline is recorded in `LOGISTICS_LOG_737_V1_GEO_REQUIREMENTS_AND_PRE_ACCEPTANCE_MAP.md`.

Before accepting an offer, the addressed Courier should be able to see:
- one source-backed pickup marker for each distinct Store location in the sealed Mission;
- one privacy-safe approximate destination-area marker per Shipment only when LOG-733's complete structured city/neighborhood/street/alley disclosure threshold is satisfied and approved Geo geometry/representative-point semantics exist;
- clear per-Stop/per-Shipment context for multi-Store missions;
- indicative route, road distance and ETA only when produced by an approved routing authority from valid points, explicitly labelled estimates; partial coverage must be disclosed.

The preview must not expose exact destination coordinates, building number, unit, floor, entrance/access instructions, recipient identity/contact or private delivery notes. Missing, stale, ambiguous, malformed or untrusted required destination facts mean no destination disclosure or map marker for that Shipment (LOG-733 Option A). No free-text parsing, reverse geocoding, coordinate-derived hierarchy or cross-Shipment inference is allowed. Store markers must likewise come from a source-backed, order-time Store location fact, not a mutable profile lookup.

The map is read-only and does not accept an offer, create an Assignment or authorize pickup. Post-acceptance exact execution details remain limited to the authenticated Courier holding the active Assignment and the separately approved privacy policy.

LOG-737 defines requirements only. Geo launch coverage, source/provider, routing authority, licensing, geometry semantics, Orders snapshot contract, Stores pickup-location contract and Privacy/Security acceptance remain pending. No endpoint, schema, migration, provider integration or code change is authorized. Documentation-only; no CI run applicable.



## LOG-738 — Map source readiness and cross-domain gap assessment (2026-12-02)

A read-only audit of current `orders/models.py`, `orders/services.py`, `stores/models.py` and `stores/location.py` is recorded in `LOGISTICS_LOG_738_MAP_SOURCE_READINESS_GAP_ASSESSMENT.md`.

Findings:
- Stores has optional latitude/longitude, coordinate-pair validation and a generated PostGIS geography point. The current Orders fulfillment snapshot copies Store coordinates, but does not pin dedicated pickup-point semantics, location revision, provenance or verification status. A present coordinate pair must not automatically be represented as a verified pickup entrance.
- Orders stores free-form exact address and optional exact destination coordinates; fulfillment snapshot v1 includes those private facts and recipient PII. It has no structured city/neighborhood/street/alley preview object, pinned Geo IDs/revisions/labels, or privacy-safe area geometry. Exact Order coordinates are not eligible for pre-acceptance Courier map disclosure.
- `VendorOrder.delivery_distance_km` and Store-ranking haversine distance are not route geometry, road distance, Mission total distance or ETA.
- Logistics still needs complete nested snapshot validation and explicit pre/post-acceptance allowlists before a Mission detail/map endpoint.

Disposition: Store markers are partial and require a Stores-owned pickup-location semantic/revision/provenance contract. Destination markers remain blocked on Orders + Geo structured preview-safe snapshot contract. Road route/distance/ETA remain blocked on an approved routing authority. No mutable-profile lookup, free-text parsing, reverse geocoding, exact-coordinate disclosure or fabricated geometry is permitted.

No code/schema/migration/API/provider changed. No tests/CI run; documentation-only. LOG-733 Mission detail endpoint remains blocked.



## LOG-739 — Store pickup and Orders destination preview contracts drafted (2026-12-02)

Two separate logical source contracts were drafted to close the source gaps identified by LOG-738:

- `LOGISTICS_LOG_739A_STORE_PICKUP_LOCATION_FACT_CONTRACT_DRAFT.md`: Stores-owned pickup-location identity, semantic type, precision, verification/provenance, revision lifecycle, deterministic per-order selection, Orders generation pinning, safe Courier marker projection and multi-pickup handling.
- `LOGISTICS_LOG_739B_ORDER_DESTINATION_PREVIEW_SNAPSHOT_CONTRACT_DRAFT.md`: a future Orders snapshot separation between an allowlisted privacy-safe destination preview and restricted exact execution details; pinned Geo IDs/revisions/labels/geometry; explicit alley applicability and unavailable states; immutable generation binding; per-Shipment isolation; pre/post-acceptance access boundaries.

Both are logical proposals only. Stores, Orders, Geo, Accounts and Privacy/Security acceptance remains pending. Exact schema/property names, version number, API/event transport, provider, launch coverage and migration sequence remain undecided. Existing v1 snapshots remain immutable and have no pre-acceptance destination preview. No code/schema/migration/API/provider change authorized; documentation-only, no CI run applicable. LOG-733 Mission detail endpoint remains blocked until source contracts, nested validation and privacy gates are accepted and evidenced.



## LOG-740 — Cross-domain contract reconciliation (2026-12-02)

The LOG-739A Store pickup-location fact draft and LOG-739B Orders destination-preview snapshot draft were reconciled in `LOGISTICS_LOG_740_CROSS_DOMAIN_CONTRACT_RECONCILIATION.md`.

No fundamental conflict was identified if ownership remains separated: Stores owns pickup facts; Orders owns checkout facts and immutable generation snapshots; Geo owns geographic reference facts and approved area geometry; Accounts owns reusable address-book records; Privacy/Security governs disclosure; Logistics validates pinned snapshots and creates explicit Courier projections only.

The reconciliation defines the Store and destination marker gates, strict pre/post-acceptance disclosure boundaries, legacy v1 fallback, a conflict register R1-R10, recommended V1 defaults and acceptance Gates A-D for Stores, Geo, Orders/Accounts and Privacy/Security. Recommended defaults are proposals, not owner approvals.

No code/schema/migration/API/provider changes authorized. No tests/CI run; documentation-only. LOG-733 Mission detail remains BLOCKED until source contracts and privacy gates are accepted and Logistics validation/projection evidence exists.



## LOG-741 — Cross-domain owner decision packet prepared (2026-12-02)

Created `LOGISTICS_LOG_741_DOMAIN_OWNER_DECISION_PACKET.md` to convert LOG-740's unresolved items into ten bounded decisions (D-741-01 through D-741-10), each with accountable owners, a recommended default, alternatives and required acceptance evidence.

The packet defines ACCEPT / ACCEPT WITH AMENDMENT / REJECT / DEFER response semantics, domain acceptance checklists and implementation gates. It explicitly prohibits inferring approval from silence or from a different domain owner's response. All proposals remain pending; no domain approval is recorded. No implementation is authorized. No code/schema/migration/API/provider changes; documentation-only, no CI run. LOG-733 Mission detail remains blocked.



## LOG-742 — Logistics preview/access readiness audit (2026-12-02)

Completed a read-only source audit documented in `LOGISTICS_LOG_742_LOGISTICS_PREVIEW_AND_ACCESS_READINESS_AUDIT.md`.

Inspected current offer URLs/views, Shipment snapshot service/model, Mission manifest service, Assignment/offer models, pickup/custody models and Orders snapshot source. Current HTTP surface exposes offer list/create and offer acceptance only; offer list is Courier-scoped metadata and acceptance returns Assignment metadata. No Mission detail, map preview or exact-destination endpoint is registered in the inspected Logistics URL module.

Shipment v1 canonical hash and immutable storage are present, but strict nested preview schema/privacy validation is not. Mission manifest is sealed and contains Shipment/source identity and hash references, not map projection data. Offer acceptance, Assignment and physical Custody remain distinct.

The audit identifies internal deny-by-default validator/projection interfaces and focused regression tests that can be prepared without final upstream schema fields, while keeping snapshot-v2, map/detail endpoints, exact-data access and routing blocked pending owner/Privacy acceptance. No code/schema/migration/API/provider/test changes; read-only documentation stage, no CI run. LOG-733 remains BLOCKED.


## LOG-743 — Schema-agnostic validation and safe projection design (2026-12-02) — INTERNAL DESIGN COMPLETE

Created `LOGISTICS_LOG_743_SCHEMA_AGNOSTIC_VALIDATION_AND_SAFE_PROJECTION_DESIGN.md`. The design separates snapshot integrity, explicit versioned semantic validation, per-Shipment projection, execution disclosure authorization and API serialization. It defines fail-closed outcomes, prohibits cross-Shipment borrowing and mutable-profile enrichment, preserves Assignment/Custody separation, and specifies focused validator/projection/authorization/non-disclosure test groups.

This is an internal Logistics design only. LOG-741 domain-owner decisions remain pending; no Orders v2/Stores/Geo schema, Privacy policy, public endpoint, provider, migration or source-code change is approved or introduced. No tests/CI run; documentation-only. Next: narrow source-level feasibility review to identify the smallest safe validator/serializer implementation slice. Mission detail/map preview and exact destination disclosure remain blocked.


## LOG-744 — Strict structural validation of v1 fulfillment snapshot (2026-12-02) — CI PENDING

A narrow source audit confirmed that Orders currently emits `pinmarket.vendor-order-fulfillment/v1` with `order`, `vendor_order`, `store` JSON objects and a non-empty `items` array of item objects. Logistics previously checked the three identity sections were objects but did not validate the items container/entry shape or reject malformed identity scalar values.

Changes committed on main:
- `logistics/shipments/services.py`: require non-empty `items` JSON array; require every item entry to be a JSON object; validate source identity values as non-empty string/integer scalars (reject booleans and compound values) before exact reference comparison.
- `logistics/tests/test_shipments.py`: add focused negative cases for malformed item containers/entries and malformed/missing identity values.

Commits: `96696a2445dfd59ba6e536790e1f2b203f4dc54f` (service), `aadee86df37578bd729742421c6112d8576581aa` (tests). Files were reread from main and blob SHAs verified. Workflow run `46817027311` targets the final test commit and was still in progress at log update time; the earlier run for the service-only commit was cancelled by the subsequent push. Do not mark LOG-744 CI-accepted until run 46817027311 completes successfully.

No migration, public API, endpoint, upstream schema, map projection or private-data disclosure behavior changed. LOG-741 domain decisions remain pending. No full-suite expansion beyond the repository's configured Logistics Validation workflow was requested.


## LOG-745 — Strict canonical JSON and source generation validation (2026-12-02) — CI PENDING

A narrow integrity-boundary audit found two coercion/canonicalization gaps in the Logistics intake service: Python's JSON encoder permits non-standard NaN/Infinity by default and permits non-string mapping keys to be coerced during serialization; additionally, `int(source_generation)` accepted booleans and truncated floating-point values (for example, 1.5 to 1).

Changes committed on main:
- `logistics/shipments/services.py`: recursively constrain snapshots to JSON-native values, require string object keys, reject non-finite floats, canonicalize with `allow_nan=False`, and require source generation to be a genuine positive integer (boolean and coercible values rejected).
- `logistics/tests/test_shipments.py`: add negative tests for NaN, Infinity, non-string nested keys, booleans, floats, strings, null and non-positive generations.

Commits: `5bc84839e8524a012062a9a738ec1055de51b74a` (service), `4de01553ec93212def85a094dd0220d46143ff2b` (tests). Files reread from main and blob SHAs verified. Workflow run `46817528055` targets the final test commit and was queued/in progress at the time of this entry. The service-only run was cancelled after the test commit was pushed; this is expected workflow supersession, not a test failure. Do not close LOG-745 until run 46817528055 completes successfully.

No database migration, public API, endpoint, upstream contract, map projection or private-data disclosure behavior changed. LOG-741 owner decisions remain pending. No full suite was manually launched; GitHub's configured Logistics Validation workflow is the CI gate.


## LOG-746 — Orders authorization provenance and resolver boundary audit (2026-12-02)

The source-to-Shipment resolver is a local trusted-caller boundary, not an independently self-authenticating Orders integration. It accepts flattened authorization status/reference, generation, source refs, snapshot and hash; it recomputes the supplied snapshot hash and validates local coherence but intentionally does not load the persisted Orders authorization. The repository audit did not identify a concrete Orders-owned adapter/call path; current Logistics tests exercise the resolver directly with hand-built values. Therefore the exact persisted authorization → adapter → Shipment proof remains OPEN. Do not expose the resolver as a client endpoint or claim a caller-supplied ACTIVE string/hash proves an Orders authorization.

The future adapter must derive all source facts from one exact persisted authorization, verify the persisted source hash, reject revoked/mismatched/superseded facts, preserve idempotency, and define post-creation revocation/correction reconciliation. Adapter location, invocation direction, transport, transaction/outbox strategy and revocation protocol remain undecided under the non-binding Orders–Logistics contract and owner gates in Sessions 03.53/04.17. No adapter/API/event/schema/migration/status mapping is authorized by this audit.

Additional resolver hardening: source references now accept only string/integer scalars (not bool/float/compound values); source idempotency key must be a non-empty string. Negative tests added. Commits: `5d3de2c59efe72b6ab16db3b088b796a24af366c`, `bb1abb788cf7b2f45a8de9a356cfc957dcd6226b`. CI run `46818163592` was in progress when recorded; await final result. Audit document: `LOGISTICS_LOG_746_ORDERS_AUTHORIZATION_PROVENANCE_AND_RESOLVER_BOUNDARY_AUDIT.md`.


## LOG-747 — Orders snapshot and Logistics resolver compatibility audit (2026-12-02)

Read-only comparison of the current Orders fulfillment snapshot producer/model and Logistics source-to-Shipment resolver is complete. Payload-level compatibility passes for the inspected v1 producer shape: schema marker, identity object names, non-empty items shape, canonical sorted/compact UTF-8 JSON and SHA-256 are aligned. The Orders authorization model has explicit ACTIVE/REVOKED states, unique generation/idempotency constraints, one-active-authorization constraint, bulk-write guards and immutable snapshot/identity fields.

End-to-end authorization provenance remains NOT PROVEN: the Logistics resolver accepts flattened facts from a trusted caller and does not query the exact persisted Orders authorization; no concrete adapter/call path was identified in tracked Logistics source. Orders revocation is persisted but Logistics-side propagation/reconciliation across offer, assignment and post-pickup stages is not defined/proven. A supplied ACTIVE value plus matching hash is not proof of a live persisted authorization.

Future adapter requirements and unresolved ownership/transport/transaction/revocation decisions are recorded in `LOGISTICS_LOG_747_ORDERS_SNAPSHOT_AND_LOGISTICS_RESOLVER_COMPATIBILITY_AUDIT.md`. No code, schema, migration, endpoint, event, adapter or tests changed in LOG-747; no tests/CI run for this docs-only audit. LOG-741 and Orders–Logistics physical integration gates remain open. This audit does not unblock LOG-733.


## LOG-748 — Orders–Logistics integration decision packet (2026-12-02)

Created `LOGISTICS_LOG_748_ORDERS_LOGISTICS_INTEGRATION_DECISION_PACKET.md` as a domain-owner proposal, not an accepted contract. It frames eight decisions: integration ownership/direction; transport and event envelope; lifecycle ordering/idempotency; revocation behavior by operational stage; transaction/race handling; stable identity/versioning; adapter trust boundary; and observability/manual recovery.

Recommended target is Orders transactional Outbox → Logistics idempotent Inbox → internal Shipment resolver, with at-least-once delivery and idempotent effects. Orders remains authoritative for authorization lifecycle; Logistics owns Shipment/Assignment/Custody. Revocation must never blindly erase or release physical Custody. A pre-pickup work item can be safely stopped only through controlled closure; uncertain pickup evidence requires reconciliation; confirmed courier custody remains with its current holder until valid handoff/delivery/return or governed physical recovery.

All eight decisions require explicit owner responses. This proposal does not authorize event schemas, Outbox/Inbox tables, migrations, APIs, adapters or implementation. It does not unblock LOG-733 destination preview/private-data access. No tests/CI were run (docs-only).


## LOG-748 — Orders–Logistics integration decisions — OWNER APPROVED (2026-12-02)

The Product/Platform Owner explicitly accepted all eight recommendations D-748-01..08 in the LOG-748 decision packet. This supersedes the earlier proposal-only status. The approved decisions establish: (1) Orders owns authorization lifecycle and event publication; Logistics owns durable consumption and Shipment creation; (2) transactional Outbox → at-least-once delivery → durable idempotent Inbox, subject to any mandated Platform equivalent with the same atomic-publication/deduplication guarantees; (3) generation-aware ordering and idempotent lifecycle effects, with stale/ambiguous events rejected or reconciled; (4) stage-specific revocation that never silently erases confirmed Courier Custody; (5) local transactions per domain, no distributed transaction, and fail-closed race handling; (6) stable authorization reference + positive generation, separate immutable source/event schema versions and strict canonical hash contract; (7) trusted Orders publisher and Logistics consumer/resolver boundary, never client-supplied authorization facts; and (8) correlated audit, restricted replay and governed reconciliation without fabricated physical evidence.

**Next gate:** proceed to Orders–Logistics Physical Design. This approval does not yet authorize implementation, concrete schema/migration/API/event payload or production rollout; these require detailed design and technical/security/privacy review. Preserve existing Assignment/Custody invariants. LOG-733 map/destination preview remains independently BLOCKED and is not unblocked by LOG-748.




## LOG-749 — Orders–Logistics Physical Design — DRAFT / OWNER CONFIRMATION REQUIRED (2026-12-02)

Updated `LOGISTICS_LOG_749_ORDERS_LOGISTICS_PHYSICAL_DESIGN_DRAFT.md` with a concrete proposed physical design for Orders Outbox → at-least-once delivery → Logistics durable Inbox → trusted Orders read port → internal Shipment resolver/reconciliation. It covers the event envelope, stable authorization identity, deduplication/order, revocation stages, local transaction/race behavior, retry/quarantine/recovery, migration sequence and focused verification.

**Governance clarification:** the owner's instruction “continue” was not an explicit approval of the five technical defaults. They remain proposed, not owner-approved:
1. DB-backed worker with Django management-command entry point, unless a mandatory Platform convention exists.
2. Immutable unique UUID authorization reference and deterministic backfill.
3. Separate durable Logistics Inbox with event-ID and logical-transition deduplication.
4. Same-database Orders-owned internal read port for the trusted Logistics adapter.
5. Bounded retry, quarantine and restricted audited recovery.

**Historical status at the time of this LOG-749 entry:** the five defaults were awaiting owner confirmation. This status was superseded by LOG-750 on 2026-12-02, when the Product/Platform Owner explicitly approved all five decisions. The current binding status and remaining implementation gates are recorded in LOG-750 and the updated LOG-749 physical-design document. Implementation authorization remains outstanding. Current Orders revocation guards after StorePackageHandover and shipped/completed remain binding.

No code, schema, migration, endpoint, publisher, consumer, worker or tests were introduced. Documentation-only; no CI/tests run. LOG-733 map/destination preview remains independently BLOCKED.


## LOG-750 — LOG-749 five physical-design decisions — OWNER APPROVED (2026-12-02)

The Product/Platform Owner explicitly approved all five physical-design decisions in LOG-749:
1. **Worker/transport:** mandatory applicable Platform dispatcher/worker convention takes precedence; only if none exists, use a DB-backed worker exposed through a Django management command in the current monolith. This is conditional and does not presume whether a Platform standard exists.
2. **Stable identity:** immutable unique UUID authorization reference in Orders, with deterministic/idempotent backfill and safe mapping to existing Shipment references; collision/missing-map detection must stop safely.
3. **Inbox:** separate durable Logistics-owned Inbox with event-ID and logical-transition deduplication.
4. **Trust boundary:** Orders-owned internal read port against the same application/database in the approved current monolith, called only by the trusted server-side Logistics adapter; never a client-facing resolver/endpoint.
5. **Recovery:** bounded retry, quarantine and restricted reasoned/audited replay/reconciliation; preserve original event identity/payload and never fabricate physical evidence.

These decisions settle the five owner-level design choices only. Before implementation, still verify the applicable Platform worker convention; enumerate every Orders authorization mutation path (including indirect VendorOrder status/cascade paths) and atomically emit an event for each transition; review UUID backfill/migration/rollback; obtain Platform/SRE and Privacy/Security approval for operational thresholds/access controls and trust/payload boundaries; and complete focused cross-domain tests/CI. No implementation authorization is granted by LOG-750. Existing Orders revocation guards and all LOG-748 invariants remain binding. LOG-733 remains independently BLOCKED.

Artifact updated: `LOGISTICS_LOG_749_ORDERS_LOGISTICS_PHYSICAL_DESIGN_DRAFT.md`. Documentation-only decision recording; no code, schema, migration, endpoint, worker or tests changed.


## LOG-751 — Incremental Orders → Logistics integration implementation (2026-12-02)

The Product/Platform Owner explicitly instructed implementation to begin and continue incrementally; new questions are to be reviewed at the point they arise, recorded, then implementation continues. This supersedes LOG-750's historical statement that separate implementation authorization was still outstanding; it does not reopen LOG-748/LOG-750 decisions.

First bounded source slice committed to `main`:
- Added immutable unique UUID reference to Orders `VendorOrderFulfillmentAuthorization`, with deterministic UUIDv5 backfill migration for existing rows and UUIDv4 for new rows.
- Added durable Orders Outbox event model, deterministic UUIDv5 event ID per authorization/lifecycle-version, event-ID and logical-transition uniqueness, immutable payload/hash, lifecycle/lease/retry/quarantine metadata.
- Activation and both revocation paths (explicit service and VendorOrder cancellation cascade) now persist Outbox events in the same local transaction as the authorization transition.
- Direct model creation and direct status changes are guarded; existing revoke-after-handover/shipped/completed protections remain unchanged.
- Event payload is PII-minimized; no raw snapshot, recipient contact, exact destination or coordinates are copied.
- Existing Logistics Shipment legacy `source_authorization_ref` is not rewritten. Future trusted adapter must resolve stable UUID to persisted Orders authorization and preserve compatibility with the current PK-string resolver/custody reference.

Source commits:
- `6978ffc57ee071ad2d5099ec81cd8915057de07c` — authorization UUID and Outbox model
- `6c1d3acf98678b5efb1a9b8964fce4d1a276640a` — activation/explicit-revocation event emission
- `265347e46fd8e4a1ae28500cf801d485fa66d69d` — UUID backfill and Outbox schema migration
- `e51fe5df0060c7188055e195f9b65e535fce79e2` — guarded authorization lifecycle writes and cancellation cascade
- `a93472e3cceba8004be0900509fe2f96ec958aca` — service uses guarded creation/revocation methods
- `aae4e3c70479353a095612a1ef9249f939bc8bf5` — focused regression tests added
- `d5b4dd6c1ce92e9fa024f2acd55e6e67fabaae0e` — deterministic event identity
- `9d1e688449ddbc0b5a2d85a06b8aaa717c4b2090` — deterministic event identity regression
- `c3515ab38880cee86e8e0cd489890e8fda0311f4` — stable transition timestamp fallback
- `a0aa38cf6095a7343293b76fd9e7c589b8eb0a6d` — replay regression without explicit timestamp

Worker evidence: no task framework/worker convention was found in the inspected Logistics monolith dependencies/apps/files. This is not proof that no mandatory Platform-wide convention exists outside this repository. No publisher/worker has been implemented or enabled; confirm the Platform convention before selecting the approved DB-backed management-command fallback.

Verification: source files were re-read from GitHub after commits. Focused tests are added but not run in this session; the final commit returned no combined status checks and no PR workflow run evidence. Do not mark CI/tests successful. Migration execution, focused tests, existing Logistics regression tests, Shipment legacy-reference coverage and rollback review remain open.

Next: validate the UUID-to-legacy-Shipment mapping and migration/rollback; then implement Logistics durable Inbox, trusted Orders read port and internal adapter. Keep Publisher disabled until consumer and recovery are ready. LOG-733 remains independently BLOCKED.


LOG-751 implementation note: event IDs are now deterministic UUIDv5 values scoped by the immutable authorization UUID and lifecycle version. Re-recording the same transition therefore resolves to the same event identity/payload rather than generating a conflicting event ID. The event timestamp defaults to the persisted authorization/revocation timestamp. Added a focused regression assertion; tests remain pending execution.

LOG-751 test follow-up: corrected the PII regression test to use unique recipient phone/address markers rather than the fixture's one-character address, avoiding a false-positive substring match against schema field names. Commit: `46041b24c9e6b73afdffec0b5b63c45d2e70e284`. Tests remain unexecuted pending an available test runner/CI result.


### LOG-751 verification follow-up — source audit (2026-12-02) — TESTS / MIGRATION NOT RUN

A focused read-only verification-routing and compatibility audit was performed against current `main`:

- `orders/migrations/0007_authorization_reference_and_outbox.py` adds a nullable UUID field, deterministically backfills existing Authorization rows with UUIDv5, then applies the unique/non-null field definition and creates the Outbox table/constraints. This is a source review only; the migration has not been executed against either an empty or populated database.
- Reverse migration uses `RunPython.noop`. Reversing 0007 therefore preserves the existing Authorization rows but removes their UUID column and drops the Outbox table/events. This is destructive to Outbox history and is acceptable only as a controlled pre-publication rollback while Publisher remains disabled; do not treat it as a lossless rollback or run it against published/operational events.
- Existing Logistics `Shipment.source_authorization_ref` is a unique CharField currently populated with the Authorization integer-PK string. Orders' custody/shipped guard still queries that same PK-string value. The future trusted adapter must resolve the incoming stable UUID to the exact persisted Authorization, then preserve the legacy PK-string identity when calling the current Shipment resolver/guard. Do not rewrite existing Shipment references or substitute the UUID string into the legacy custody lookup without a separately designed migration.
- The current `.github/workflows/logistics-validation.yml` push path filter does not include `orders/**` or `stores/**`, and its test command runs only `logistics.tests`. It therefore does not validate the LOG-751 Orders tests or the Orders migration. No Orders-specific workflow was found at the standard `orders-validation.yml` / `orders-tests.yml` paths inspected.
- GitHub Combined Status for final LOG-751 test commit `46041b24c9e6b73afdffec0b5b63c45d2e70e284` returned no statuses. No successful CI run is evidenced for this slice.

**Current verification status remains NOT VERIFIED:** tests are present in `orders/tests.py` (including `FulfillmentAuthorizationTests`) but have not been executed; MigrationExecutor/backfill/rollback coverage and UUID-to-legacy-Shipment compatibility coverage remain to be established. No migration, rollback, test, or workflow was executed/changed during this audit.

**Next bounded step:** add narrowly scoped migration/backfill/rollback and legacy-reference regression coverage, provide a dedicated focused Orders→Logistics validation path that runs only the relevant Orders authorization and Shipment tests, then execute that targeted validation once. Do not trigger the full Logistics suite or Full Suite for this slice. Publisher remains disabled until Inbox and recovery are ready.


LOG-751 verification tooling follow-up (2026-12-02): added `orders/tests_migrations.py` with a focused MigrationExecutor proof that creates pre-0007 Authorization rows, verifies deterministic UUIDv5 backfill, reverses 0007 while preserving Authorization rows and explicitly removing the Outbox table/UUID column, then reapplies 0007 and verifies the same UUIDs are reconstructed. Added `.github/workflows/orders-logistics-validation.yml`, a narrow PostGIS workflow triggered by Orders/Stores changes; it runs Django check, migration consistency, this migration test, `orders.tests.FulfillmentAuthorizationTests`, and `logistics.tests.test_shipments` only. It does not run Full Suite or the complete Logistics test module.

Commits: `e283cc6eab4b08c7881b19ab9d0c436365c7cac1` (migration test) and `2b2d9c5494cffae3452551f27e8c65439ba56d7d` (focused workflow). Both files were reread from GitHub. Combined Status for the workflow commit returned no statuses at the time of this check; execution/result is therefore still pending and no tests are claimed as passed. If the run does not appear, inspect Actions directly before manually dispatching anything; avoid duplicate runs.


## LOG-752 — Stable UUID mapping on existing Logistics Shipments (2026-12-02) — OWNER APPROVED / IMPLEMENTATION COMMITTED

The Product/Platform Owner explicitly approved preserving the legacy Orders integer-PK string while adding a separate immutable UUID identity to each Shipment.

- Shipment.source_authorization_ref remains unchanged and continues to support existing Orders custody/shipped checks and historical compatibility.
- Shipment.source_authorization_uuid_ref is the unique, immutable canonical cross-domain authorization identity.
- Migration logistics/migrations/0007_shipment_authorization_uuid.py depends on Orders migration 0007, maps each existing Shipment's exact legacy PK string to the corresponding persisted Orders authorization UUID, and fails closed on non-canonical, missing or duplicate mappings. It never rewrites the legacy field or snapshot.
- The internal resolver now requires both identities, checks UUID, legacy reference, VendorOrder-generation and idempotency matches together, rejects split/conflicting matches, and returns one existing Shipment only when every immutable source fact agrees.
- The Shipment model's save immutability guard includes the new UUID field. No Orders Custody guard was changed and no public resolver/adapter was introduced.

The populated-data migration proof creates legacy Authorization + Shipment rows, checks UUID mapping, verifies rollback leaves the legacy reference untouched, and verifies deterministic remapping on reapply. Resolver regressions cover matching identities, mismatched UUID/legacy references and UUID immutability. All resolver-caller fixtures now supply a stable UUID. CI verification: GitHub Actions run 46829613836 passed on commit 8b7f7903f81d73f4a884cbbdbdf82e99badfaac1. The focused job passed Django check, makemigrations consistency, populated-data Orders + Shipment migration/backfill/rollback/reapply proof, Orders FulfillmentAuthorization tests and the five resolver-dependent Logistics test modules (80 tests total). No Full Suite. LOG-752 is CI VERIFIED for this bounded mapping/resolver slice.

Publisher/worker activation remains disabled. The trusted Orders read port, Logistics adapter, Inbox, consumer, recovery and end-to-end event flow remain subsequent bounded slices. LOG-733 remains independently BLOCKED.


## LOG-753 — Orders trusted fulfillment read port + Logistics internal adapter (2026-12-02) — IMPLEMENTED / CI VERIFIED

The Orders-owned read boundary and Logistics-owned adapter are implemented as an internal service-layer path:

- Orders exposes read_fulfillment_authorization_for_logistics(authorization_reference), accepting only the stable Authorization UUID. It reads the exact persisted Authorization, requires ACTIVE status and a valid generation/idempotency identity, verifies the canonical snapshot SHA-256 and snapshot identity sections, and returns a frozen DTO rather than an ORM model.
- The read port requires an active transaction and locks only the Authorization row. It deliberately does not lock joined Order/VendorOrder/Store rows, preserving the established Orders lock order (Order → VendorOrder → Store → Authorization) and avoiding a reverse-order deadlock with revocation.
- Logistics exposes resolve_authorized_shipment(authorization_reference) as an internal adapter. It accepts no caller-supplied legacy PK, snapshot, VendorOrder or Store facts; it obtains all facts from the Orders port and passes the UUID and the legacy PK string from the same locked Authorization to the Shipment resolver in the same transaction.
- The adapter is not an API endpoint, is not called by an event Publisher, and does not activate Outbox delivery. Unknown, revoked and snapshot-hash-mismatched authorizations fail closed.
- Regression coverage verifies exact UUID/legacy mapping, idempotent replay, unknown/revoked rejection and persisted snapshot-hash mismatch rejection.

Verification: focused Orders/Logistics Workflow run 46830340068 passed 83 tests, including the three new adapter regressions, migration/backfill/rollback/reapply proof, Django check and makemigrations consistency. Separate Logistics app validation run 46830340132 passed all 80 Logistics tests. No full repository Suite was run.

The trusted read port + adapter slice is closed. Next: durable Logistics Inbox with event identity/deduplication and recovery semantics; keep Publisher disabled until Inbox, Consumer and Recovery are implemented and verified together. LOG-733 remains independently BLOCKED.


## LOG-754 — Durable Logistics Inbox receipt and deduplication (2026-12-02) — IMPLEMENTED / CI VERIFIED

Logistics now has a durable, PII-minimized Inbox receipt for the Orders fulfillment lifecycle envelope:

- OrdersFulfillmentInboxEvent persists the exact event identity, Authorization UUID, VendorOrder reference, generation, lifecycle version, event type/schema, occurred-at, source snapshot schema/hash, canonical payload and payload SHA-256. It has no Orders or Shipment foreign key and stores no recipient snapshot/PII.
- receive_orders_fulfillment_event validates the exact allowlisted payload keys, canonical UUIDs, event schema 1.0, event type ↔ lifecycle version (activation=1, revocation=2), timezone-aware occurred-at, source snapshot schema/hash and canonical payload hash before persistence.
- Same event_id + same immutable payload/hash is an idempotent replay. Reusing an event_id with changed content or using a second event_id for the same (authorization_ref, generation, lifecycle_version) is rejected. Extra fields (including PII), unsupported schema and hash mismatch fail closed.
- Inbox identity/payload are immutable; record deletion and QuerySet/bulk updates are blocked. A guarded status state machine and lease/result fields are present for the later Consumer/Recovery slices, but no Inbox worker/consumer or Publisher is active yet.
- Semantically invalid but safely identifiable events (valid payload hash, event UUID, Authorization UUID, generation and lifecycle version) are durably stored as QUARANTINED with stable error codes. Unsupported schema/type, lifecycle mismatch, unsupported snapshot schema/hash, invalid optional fields, extra keys/PII and duplicate logical transitions are quarantined. Extra/unapproved fields are stripped from the stored payload; payload_redacted marks sanitization while payload_sha256 retains the original canonical hash. Hash mismatch or missing/invalid core deduplication identity is rejected before persistence because it cannot be safely deduplicated.

Verification: focused Orders/Logistics run 46832023417 passed 89 tests, including quarantine regressions for unsupported schema, lifecycle mismatch, extra PII redaction, duplicate logical transitions, duplicate replay and immutable receipt. Django check and makemigrations consistency passed. The separate Logistics app suite passed 80 tests in run 46830340132. No full repository Suite was run.

Next: implement the Inbox Consumer/worker claim-and-process boundary, Activation → trusted Shipment adapter, and stage-aware Revocation reconciliation; then Recovery/replay and poison-event quarantine. Publisher remains disabled until Consumer and Recovery are verified together. LOG-733 remains independently BLOCKED.


## LOG-755 — Orders fulfillment Inbox Consumer and stage-aware revocation reconciliation (2026-12-02) — IMPLEMENTED / FOCUSED CI VERIFIED

A synchronous, transaction-scoped Inbox consumer now processes validated RECEIVED/RETRY events. It locks the Inbox event, reads the exact persisted Authorization lifecycle through the Orders-owned port, validates source UUID/VendorOrder/generation/snapshot identity, and applies idempotent activation or revocation handling. This is a domain service, not a background worker, scheduler, public endpoint or Publisher.

Activation creates/resolves a Shipment only while the exact persisted Authorization remains ACTIVE. An activation delivered after revocation is recorded as stale and cannot create a Shipment. A revocation received before Shipment creation is durably recorded; later activation is rejected as stale.

A durable fail-closed revocation guard blocks any later lifecycle version (version 2 or higher), including quarantined envelopes, for the exact Authorization UUID and generation. It is consulted by Mission creation, offer issuance/acceptance, Courier arrival and Courier receipt. Idempotent replays of already-created Mission/Offer/Assignment/Pickup/Custody records remain readable and do not create new work.

Stage-aware revocation behavior:
- No Shipment: PROCESSED / REVOCATION_BEFORE_SHIPMENT; later activation cannot create one.
- Pre-dispatch Mission (PREPARED/OFFERED), without Assignment, PickupAttempt or Custody: all still-issued offers are withdrawn and the sealed Mission is cancelled. If it contained other Shipments, those unaffected Shipments remain eligible for a new Mission/replan; the underlying Orders/Shipments are not cancelled.
- Accepted/active/closing Assignment without confirmed Custody: RECONCILIATION_REQUIRED / REVOCATION_AFTER_ASSIGNMENT. Assignment is not silently closed or reassigned; authorized Operations must use the existing pre-pickup closure contract.
- PickupAttempt without Custody: RECONCILIATION_REQUIRED / REVOCATION_AFTER_PICKUP_ARRIVAL. The physical state is not presumed free, and a new Courier receipt is blocked after revocation.
- Confirmed ShipmentCustody: PROCESSED / CUSTODY_PRESERVED. Assignment, current holder and all physical evidence remain intact; no silent release occurs.
- Terminal Mission: PROCESSED / REVOCATION_AFTER_TERMINAL; historical execution remains unchanged.
- Concurrent Mission creation discovered during reconciliation fails closed to RECONCILIATION_REQUIRED rather than taking locks in reverse order.

Orders' service-level revocation guard remains intact: once StorePackageHandover exists for the exact Authorization generation, the normal Orders revocation service refuses revocation. Consumer custody-preservation coverage simulates a late/out-of-band persisted revocation event through the model transition without weakening that service rule.

The consumer stores no additional recipient PII. Invalid source identity/state is quarantined with stable error codes. Publisher, transport worker, retry scheduler and Recovery/replay operator surface remain disabled/not implemented.

Verification: focused Orders/Logistics run 46835066732 passed 97 tests, including migration/backfill, Inbox quarantine/redaction, activation/idempotency, stale activation, pre-dispatch Mission/Offer cancellation, accepted-Assignment reconciliation, pickup-receipt blocking and confirmed-Custody preservation. Django check and makemigrations consistency passed. Separate Logistics app run 46830340132 passed 80 tests. No full repository Suite was run.

Next: implement restricted, audited Recovery/replay for RECONCILIATION_REQUIRED and transient processing outcomes; then review the Platform-wide worker convention. Publisher remains disabled until Consumer and Recovery are verified together. LOG-733 remains independently BLOCKED.


## LOG-756 — Audited pre-pickup revocation recovery (2026-12-02) — IMPLEMENTED / FOCUSED CI PENDING

The first restricted Recovery path handles only RECONCILIATION_REQUIRED revocation events with exact error code REVOCATION_AFTER_ASSIGNMENT, where the revoked Shipment belongs to exactly one active Assignment and the Mission remains ASSIGNED.

- Recovery requires an active Logistics Admin or Dispatch Supervisor (assignment.close) and a non-empty operator reason.
- The existing closure service rechecks the entire sealed multi-Shipment Assignment manifest under row locks. Any PickupAttempt or ShipmentCustody on any manifest Shipment aborts the entire transaction; no physical state is inferred.
- On a proven pre-pickup closure, the Assignment is closed through its guarded service, then the exact ASSIGNED Mission is closed. The Inbox event transitions to PROCESSED only in the same transaction.
- A one-to-one, append-only LogisticsOperationsRecoveryAudit records the Inbox event, actor, role snapshot, action, outcome, exact Assignment/Mission/Shipment references, reason and timestamp. Audit rows cannot be updated or deleted and are visible read-only in Django Admin.
- Idempotent replay returns the existing audit row without repeating lifecycle changes.
- RECONCILIATION_REQUIRED Assignment may transition to CLOSED only through the existing authorized closure service. No public recovery endpoint, generic workflow engine, background worker, retry scheduler or Publisher is introduced.

Unresolved PickupAttempt-without-Custody events remain RECONCILIATION_REQUIRED. This path intentionally does not decide whether the package remains with the Store or is held by the Courier; that requires separately defined, source-backed physical evidence and Operations reconciliation. Confirmed Custody remains untouched.

Focused regression coverage is added for successful pre-pickup recovery, Operations permission denial, physical-arrival refusal and idempotent replay. GitHub Actions verification is pending; no test pass is claimed until the focused Orders/Logistics run completes. Publisher remains disabled.


**LOG-756 verification update (2026-12-02):** focused Orders/Logistics PostGIS run 46836267536 passed on implementation commit 4288360e3e67f716c9919913c40e8a1eec3f3d6c: Django check, migration consistency and all 100 selected tests passed, including the three new pre-pickup recovery regressions. The broad Logistics app workflow was also automatically triggered by the pre-existing path filter and passed all 83 Logistics tests (run 46836267569); this was not a repository-wide Full Suite. The path filter was tightened in follow-up commit 09de6fd807d8668996e6fa554ab2715d62c79d55 so future Operations recovery changes route through focused validation rather than rerunning the complete Logistics app module. LOG-756 pre-pickup recovery is CI VERIFIED. Physical PickupAttempt-without-Custody reconciliation remains intentionally open; Publisher remains disabled.


## LOG-757 — Bilateral physical evidence for revoked Pickup reconciliation (2026-12-02) — IMPLEMENTED / FOCUSED CI PASSED; ACCEPTANCE FOLLOW-UP OPEN

The Store/Courier/Operations boundary is explicit:

- Stores owns an immutable StorePackageNonHandoverAttestation tied to Store, exact fulfillment authorization generation, Shipment reference, PickupAttempt reference, Courier principal, Store actor, reason, idempotency key and timestamp. It remains recordable after authorization revocation because it attests a historical physical fact; it does not re-authorize fulfillment.
- Logistics owns an immutable CourierPickupReconciliationAttestation tied to the exact PickupAttempt and assigned Courier. Only that authenticated Courier may attest RECEIVED or NOT_RECEIVED, and only while a matching revoked Inbox event is RECONCILIATION_REQUIRED.
- The NOT_RECEIVED resolution requires both Store NOT_HANDED_OVER and Courier NOT_RECEIVED evidence for the same Shipment/attempt/Courier, and absence of a positive StorePackageHandover. Every PickupAttempt across the sealed Assignment manifest must independently satisfy this bilateral proof before the existing Operations-authorized closure service may close the Assignment/Mission.
- The RECEIVED resolution requires the exact immutable StorePackageHandover and Courier RECEIVED attestation. Operations recovery then creates the immutable CourierReceipt and ShipmentCustody, moves Assignment to CLOSING through a scoped audited transition, and preserves the Mission/Courier responsibility for delivery or return.
- Any missing, duplicated, cross-generation, or contradictory evidence fails closed; event remains RECONCILIATION_REQUIRED. Evidence rows are append-only. Operations audit stores the exact PickupAttempt and Store/Courier evidence references.
- No Store or Courier attestation alone can change Assignment, Mission, or Custody state. No automatic physical inference, evidence deletion, Publisher, or Worker is introduced.

Focused regression tests cover Courier identity, immutable/idempotent attestation, Store evidence after revocation, and fail-closed recovery when the Store side is missing. Full CI verification is pending.


**LOG-757 verification update (2026-12-02):** GitHub Actions run `46840262562` completed successfully on `main` at commit `938bcf517a994a247b5c47d3706e046990c7cfaf` (`Reject unilateral Courier evidence in pickup recovery`). The focused Orders/Shipment PostGIS job completed dependency installation, Django system check, missing-migration check and all 123 selected Orders/Stores/Logistics integration tests; `Ran 123 tests` / `OK`, with zero failures. This is focused cross-domain evidence, not a repository-wide Full Suite. LOG-757 is CI VERIFIED for this bounded bilateral physical-evidence and Recovery slice. Publisher and Worker remain disabled pending the subsequent Platform worker-convention and activation-gate review.


**LOG-757 acceptance follow-up (2026-12-02):** A deeper source/test audit after the successful focused CI run found that the current regression set proves Courier attestation identity/idempotency and fail-closed behavior when Store evidence is absent, but does not yet exercise the complete successful bilateral Recovery path for a multi-Shipment Assignment. `LogisticsOperationsRecoveryAudit` currently stores singular PickupAttempt/Store/Courier evidence references, while Assignment closure evaluates every PickupAttempt in the sealed manifest. The follow-up must persist the complete evidence set used by the decision and cover already-reconciled sibling Inbox events without repeating physical state transitions. The 123-test run remains valid evidence that the selected tests passed; it is not sufficient by itself to close this uncovered acceptance boundary. Do not activate Publisher/Worker until this follow-up and the Platform worker convention gate are resolved.

**LOG-757 implementation follow-up (2026-12-02) — CODE STAGED / FOCUSED CI PENDING:** Added an immutable JSON evidence-manifest snapshot to `LogisticsOperationsRecoveryAudit`, containing every sealed-manifest Shipment and every PickupAttempt with exact Store non-handover, Store handover and Courier attestation references/outcome. Added guarded sibling revocation Inbox-event resolution only after the full Assignment closure service succeeds; each sibling event receives its own immutable Operations audit referencing the same manifest snapshot. Added migration `0013_recovery_evidence_manifest.py` and focused regressions for multi-Shipment audit completeness and sibling-event replay, including bilateral evidence on every manifest attempt. These changes are on `fix/log-757-recovery-evidence-manifest`; no CI result is claimed yet. LOG-757 remains acceptance-open until the focused PostgreSQL workflow passes and the implementation is reviewed against its logs. Publisher/Worker remain disabled.

**LOG-757 implementation follow-up (2026-12-02) — MERGED TO MAIN / FOCUSED CI NOT YET CONFIRMED:** The full-manifest immutable Recovery evidence snapshot, per-event sibling revocation Inbox audit/resolution, migration `0013_recovery_evidence_manifest.py`, and focused multi-Shipment regressions were merged by PR #1 (merge commit `7c133280eb93d36e955db8f6b2a6f97c599f99f8`). Follow-up hardening on `main` includes exact sibling source-snapshot identity validation and corrections to the bilateral evidence test fixtures; latest reviewed code commit: `9645b177020d08e10a9caeb043e31a3983c64935`. The 123-test run on the earlier implementation does not cover these changes. Focused PostgreSQL CI for this update is not yet confirmed, so LOG-757 acceptance remains OPEN. Publisher/Worker remain disabled.

**LOG-757 hardening update (2026-12-02):** Sibling Inbox resolution now also requires exact source-snapshot schema/hash identity and consistency between the sibling event's error stage and the manifest's PickupAttempt evidence (pre-assignment events must have no attempt; post-arrival events must have exactly one bilateral NOT_RECEIVED attempt with no positive handover). The multi-Shipment regression now checks both attempts, exact Store/authorization/Shipment/Courier query binding, sibling audit replay, and audit immutability. Latest implementation commit: `9346f55fcd83f9db04d08a71c124659bb696e1d7`. Focused CI is still not confirmed; keep LOG-757 OPEN.

**LOG-757 final source-hardening note (2026-12-02):** Sibling resolution result code is now neutral across the no-arrival and bilateral no-handover cases (`RECOVERED_SIBLING_EVENT_AFTER_FULL_MANIFEST_CLOSE`). Latest code/test commits are `3897d0c83ead74ad118158e856ae28126f75ce47` and `e9ffcb0313be08d13e94e31f9af6d50eb26fdf99`. Implementation remains merged to `main`; focused PostgreSQL CI for these new commits has not been independently confirmed. Keep acceptance OPEN.


## LOG-757 — Full-manifest Recovery acceptance closure (2026-12-02) — ACCEPTED / FOCUSED CI PASSED

The full-manifest Recovery evidence snapshot, immutable Operations audit, guarded sibling revocation Inbox-event resolution and migration `0013_recovery_evidence_manifest` are merged on `main`. Final focused GitHub Actions run **46858691030** (run #108) completed successfully on test commit `e9ffcb0313be08d13e94e31f9af6d50eb26fdf99`, including the immediately preceding implementation commit `3897d0c83ead74ad118158e856ae28126f75ce47`.

Evidence:
- PostgreSQL 18 / PostGIS 3.6 integration environment provisioned successfully.
- Django system check passed.
- `makemigrations --check --dry-run` reported `No changes detected`.
- Migration `logistics.0013_recovery_evidence_manifest` applied successfully.
- All **125 selected Orders, Stores and Logistics tests** passed (`Ran 125 tests`, `OK`).
- Positive multi-Shipment bilateral Recovery, full-manifest evidence capture, sibling Inbox resolution, audit immutability and exact Store/authorization/Shipment/Courier evidence binding passed.

LOG-757 is now **ACCEPTED / FOCUSED CI VERIFIED** for this bounded recovery contract. This is not a repository-wide Full Suite and does not close unrelated integration contracts or production-readiness gates. Publisher/Worker remain disabled pending the separate Platform contract reconciliation and explicit activation gate.


## LOG-758 — Orders Outbox / Logistics Inbox execution-boundary audit (2026-12-02) — SOURCE REVIEW COMPLETE / IMPLEMENTATION OPEN

Source review confirms:
- Orders authorization issuance/revocation and Outbox event creation are transactionally coupled; event identity is deterministic per lifecycle version and payload identity is immutable on guarded instance saves.
- Outbox delivery metadata exists, but no guarded claim/reclaim/ack/retry/quarantine service or Publisher was found.
- Logistics Inbox receipt is canonical-payload/hash validated and idempotent; duplicate logical transitions are quarantined.
- The synchronous Inbox Consumer exists as a transaction-scoped domain service, not a worker. Its PROCESSING lease is local to the transaction.
- No application-source transport caller/adapter was found connecting Outbox to Inbox receipt and Consumer. No Logistics worker command or Scheduler runtime was found.
- Inbox RETRY is modeled but no transient failure classification/backoff scheduler drives it. RECONCILIATION_REQUIRED remains a separate Operations/physical-evidence gate and must not be auto-retried.

**Next:** define guarded Outbox lifecycle and transport-neutral internal dispatch; wire durable Inbox receipt to the domain Consumer; then implement a retry-safe management-command worker and scheduled invocation after explicit operational policy decisions and acceptance tests. Attempt ceilings, backoff, lease duration, batch size, poll cadence and scheduler timezone remain OPEN. No runtime was activated.

## LOG-758 implementation progress (2026-12-02) — OUTBOX LIFECYCLE + INTERNAL DISPATCH CODED / CI PENDING

Orders now has a guarded Outbox lifecycle service for ordered atomic claims, expired-lease reclamation, lease-token acknowledgement, caller-supplied retry scheduling and bounded-attempt quarantine. Logistics now has an internal dispatch adapter that validates the exact lease, records the durable Inbox receipt, invokes the synchronous Consumer and acknowledges Outbox in the same database transaction. Outbox delivery-state direct/bulk mutation is blocked.

Focused PostGIS run 46860859323 is pending. No worker process, scheduler, broker or production runtime is active. Operational values remain caller-supplied and unapproved defaults are not embedded.


**LOG-758 CI infrastructure note (2026-12-02):** Focused run 46860859323 (run #114) failed before dependency installation completed: the Ubuntu apt install of GDAL/GEOS/PROJ hit its 600-second command timeout (exit 124). Django checks and tests were skipped; this is an infrastructure timeout, not a code/test failure. The focused workflow now allows 1200 seconds for that install and 45 minutes for the bounded job. Retry run #115: 46862843738 is queued. Implementation acceptance remains pending until this retry reaches the test steps.

**LOG-758 verification update (2026-12-02):** GitHub Actions run **46862843738** (run #115) passed on `d355fb9e12ff888182bf14659ef741ca2fa65972`: Django system check, `makemigrations --check --dry-run` with `No changes detected`, and 131 selected Orders/Stores/Logistics tests (`OK`). The passing slice includes guarded Outbox state, ordered atomic claims, lease reclamation/token ownership, bounded retry/quarantine and the internal transactional Orders→Logistics Inbox/Consumer adapter. The prior run #114 was an apt dependency timeout and skipped tests. No Full Suite, worker command, scheduler or production runtime is claimed.

**LOG-758 worker command implementation (2026-12-02) — SOURCE CODED / CI PENDING:** Added one-shot `common/management/commands/dispatch_orders_outbox.py`. It requires explicit batch/lease/max-attempt/retry-delay arguments, processes one bounded batch, uses the transactional internal adapter, schedules database-error retries, quarantines dispatch validation errors, and relies on finite lease expiry for unexpected failures. No operational defaults, continuous loop, scheduler, daemon or production activation. Focused run 46863637933 is pending.

**LOG-758 worker acceptance update (2026-12-02):** GitHub Actions run **46863637933** (run #117) passed on `47cb79889e758ee3e6df772dab74e74f0f3399f5`: Django system check, migration consistency check (`No changes detected`) and 134 selected Orders/Stores/Logistics tests (`OK`). One-shot worker success, transient database retry and validation quarantine tests passed. No Full Suite, Scheduler, daemon, broker or production activation is claimed.

**LOG-758 worker failure behavior verification (2026-12-02):** GitHub Actions run **46864320734** passed 135 selected Orders/Stores/Logistics tests, Django system check and migration consistency. Unexpected dispatch exceptions now produce a non-zero command exit while preserving the current finite lease for expiry/reclaim; the targeted regression passed. No Full Suite or Scheduler activation is claimed.


## LOG-758 deployment target decision — Linux / systemd direction (2026-12-02)

**Decision:** The product owner confirmed Linux as the target server environment. For the current one-shot Orders→Logistics Outbox worker, systemd is selected as the initial host-level scheduler/supervisor direction: a `Type=oneshot` service invoked by a separate timer.

**Boundary:** This is a deployment-architecture decision only. It does not install, enable or start systemd units and does not activate production dispatch. Verify systemd on the final Linux distribution before deployment. The worker remains a bounded Django management command; PostgreSQL Outbox claims and finite leases remain the correctness boundary.

**Open deployment inputs:** project and venv paths, dedicated non-root service account, secret/config injection, batch size, lease duration, max attempts, retry delay, timer cadence, boot delay, timezone/missed-run policy and alert routing. These must be explicitly configured; no values are inferred here.

**Reference:** `معماری/platform/SYSTEMD_SCHEDULER_DEPLOYMENT_CONTRACT.md`.

 
**Implementation follow-up:** Added a non-installable service example, a secret-free environment template and an operator runbook. They are documentation/deployment scaffolding only. Host-specific paths, service account, numeric worker policy, timer cadence and timezone remain deliberately unresolved; no timer/service is installed or enabled. See `SYSTEMD_WORKER_OPERATIONS_RUNBOOK.md` and `examples/`.

## LOG-759 — Inbox retry ownership and atomic dispatch boundary (2026-12-02)

**Decision:** For the current V1 single-database synchronous Orders→Logistics adapter, transient execution retry is owned by the Orders Outbox lifecycle. Inbox receipt, synchronous Consumer effects and Outbox acknowledgement commit in one transaction. An exception escaping dispatch rolls that transaction back; the Outbox worker schedules a bounded retry for database failures or relies on finite lease expiry/reclaim for unexpected process failures. Inbox receipt remains idempotent on replay.

**Inbox status boundary:** PROCESSED, QUARANTINED and RECONCILIATION_REQUIRED are durable outcomes. PROCESSING is transaction-scoped. RETRY is currently only a modeled compatibility state; it is not a separately scheduled queue and no current Consumer path writes it. Do not add a committed Inbox RETRY transition unless a dedicated Inbox claim/lease/retry worker and safe Outbox acknowledgement boundary are designed and accepted.

**Rationale:** A second Inbox worker would duplicate retry authority while processing is still atomic with Outbox dispatch. The Outbox replay plus Inbox deduplication is the simpler V1 mechanism. If processing is later decoupled into an asynchronous post-receipt workflow, reopen this decision and introduce Inbox-owned scheduling explicitly.

**Required verification:** focused tests must prove rollback of Inbox receipt and Outbox acknowledgement on transient Consumer failure, bounded Outbox retry/reclaim of the same event, and durable terminal handling of quarantine/reconciliation without automatic replay. No production activation is implied.

**LOG-759 verification update (2026-12-02):** Focused GitHub Actions run [46891729062](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46891729062) (run #121) passed on `66e6415e650c53e009090a3ebb6a91a1daaaf36a`: Django system check, migration consistency (`No changes detected`) and 136 selected Orders/Stores/Logistics tests. The added transient Consumer database-failure regression confirms that Inbox receipt and Outbox acknowledgement roll back together and the same immutable Outbox event is scheduled/reclaimed for retry. This is not Full Suite and does not activate production dispatch.


## LOG-760 — Outbox Worker per-event lease acquisition (2026-12-02)

**Decision:** The one-shot worker claims one Outbox event immediately before dispatch and repeats until the configured batch limit or no eligible event remains. It no longer leases the full batch up front. This keeps each finite lease aligned with the event's actual processing start and reduces avoidable expiry/reclaim for events waiting behind earlier batch items. On a transient database failure, the worker schedules the configured retry and stops the invocation; on an unexpected exception it preserves the finite lease and exits non-zero after stopping the batch.

**Verification:** focused run [46892658530](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46892658530) passed 136 selected Orders/Stores/Logistics tests, Django system check and migration consistency on `8070b9f6b156d7d85cc7b0249ebbfceecd300254`. No Full Suite or production activation is claimed.


## LOG-761 — One-shot worker interruption and lease safety (2026-12-02)

**Decision:** V1 interruption safety relies on atomic dispatch transactions plus finite Outbox leases, not a custom graceful-shutdown handler or lease heartbeat. If terminated after claim and before dispatch, the event is reclaimed after lease expiry. If terminated during dispatch, the DB transaction rolls back Inbox receipt, domain writes and Outbox acknowledgement. If dispatch has committed, the Outbox remains PUBLISHED. Per-event claiming minimizes lease aging within a sequential batch.

**Operational constraint:** the lease must exceed the evidence-based maximum duration of one event's synchronous dispatch with a safety margin; systemd stop timeout must be reviewed against that bound. If an old lease expires during dispatch and another worker reclaims it, the old token must not acknowledge and the old transaction must roll back. No numeric values, heartbeat or signal-handler implementation is selected.


**LOG-759 terminal acknowledgement verification (2026-12-02):** Run [46893988093](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46893988093) (run #126) passed 136 selected tests, Django system check and migration consistency on `4493c938626d406241551199275dbb2b9bfc7950`. The real dispatch-adapter regression verifies that an accepted-assignment revocation is durably recorded as RECONCILIATION_REQUIRED and the Outbox transport event is acknowledged as PUBLISHED. The reconciliation state remains a domain/Operations responsibility and is not automatically retried.


## LOG-762 — Expiry itself revokes Outbox lease ownership (2026-12-02)

**Decision:** An Outbox lease token is valid only while status is LEASED, token matches, and lease_expires_at > current operation time. Expiry invalidates ownership even before another worker reclaims the event. The guarded transition checks this under row lock. If expiry occurs during dispatch, final acknowledgement fails and the enclosing atomic Inbox/Consumer/Outbox transaction rolls back.

**Verification:** run [46895162847](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46895162847) (run #129) passed 138 selected tests, Django system check and migration consistency. Regressions cover expired-token acknowledgement before reclaim and transaction rollback when expiry occurs during dispatch. Multi-process competing-claim test and production host validation remain separate gates.


## LOG-763 — Competing PostgreSQL workers cannot claim one event twice (2026-12-02)

**Decision/evidence:** Retain row-level `select_for_update(skip_locked=True)` claiming and per-event claim/dispatch. The focused PostgreSQL regression starts two independent DB connections simultaneously against one due Outbox event. Exactly one claim succeeds; the other returns no event; attempt_count is incremented only once.

**Verification:** run [46896539810](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46896539810) (run #132) passed 139 selected Orders/Stores/Logistics tests, including the two-worker race, plus Django system check and migration consistency. Combined with LOG-762 expiry tests, this closes the focused lease ownership/concurrent claim gate. No Full Suite, load test or production multi-host validation is claimed.


## LOG-764 — Worker must not quarantine after losing its lease (2026-12-02)

**Decision/evidence:** If dispatch reports a non-retryable ValidationError but the lease expires before the worker can quarantine the event, the guarded quarantine operation must reject the stale token. The worker catches that ownership loss as deferred and does not mutate the row. Expiry/reclaim remains the recovery mechanism.

**Verification:** run [46897363795](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46897363795) (run #134) passed 140 selected tests, including the stale-lease rejection-handling regression and two-independent-connection claim race, plus Django system check and migration consistency. This is not Full Suite or production validation.


## LOG-765 — Concurrent same-token dispatch is single-effect (2026-12-02)

**Decision:** Dispatching one Outbox event concurrently with the same lease token from independent database connections must produce at most one committed domain execution. Inbox receipt serialization protects the event consumer; the guarded Outbox acknowledgement consumes the lease ownership. A competing invocation is rejected as lease-lost/already-published and cannot create a second Shipment or repeat domain effects.

**Verification:** run [46898666312](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46898666312) (run #136) passed 141 selected Orders/Stores/Logistics tests, including a barrier-synchronized two-connection PostgreSQL regression. It confirms one successful dispatch, one rejected competing invocation, one PROCESSED Inbox receipt, one Shipment, and one PUBLISHED Outbox event with attempt_count 1. Django system check and migration consistency passed. This closes focused duplicate-dispatch concurrency verification only; it is not Full Suite, load testing, or production multi-host validation.


## LOG-770 — Separate Outbox lease, systemd start and stop budgets (2026-12-02)

**Verification closure:** The SIGKILL child-process regression was repaired by closing Django/PostgreSQL connections before fork and establishing a child-owned connection. GitHub Actions run [46907892309](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46907892309) (run #144) passed the focused Orders/Shipment PostGIS job, including Django system check, migration consistency and selected Orders/Shipment integration tests. This closes the focused shutdown/rollback/reclaim test slice only; no Full Suite or production host validation is claimed.

**Operational contract clarification:** keep the following budgets distinct:

- D: approved per-event synchronous dispatch operating bound, including the adapter transaction.
- L: Outbox lease, which must exceed D plus the approved lease safety margin.
- S: systemd TimeoutStopSec, which must allow D plus transaction/connection cleanup margin after SIGTERM.
- T: systemd TimeoutStartSec, which must cover the whole oneshot batch: up to batch_size × D plus claim/loop and process overhead.

The service example now exposes explicit TimeoutStartSec and TimeoutStopSec placeholders. Deployment contract and runbook document derivation and validation. No numerical values are approved because current timing coverage is deterministic CI instrumentation, not representative workload measurement. All lease/timeout/batch/timer/host values remain OPEN; systemd units remain examples only and are not installed, enabled or started.

**Next:** collect representative non-production per-event and batch timing samples, approve margins and values with deployment context, render the units, run systemd-analyze verify on the target distribution, then execute non-production stop/reclaim/overlap/reboot tests. Production activation remains disabled.


## LOG-771 — V1 implementation evidence reconciliation and Gate A traceability (2026-12-02)

**Decision / disposition:** Keep the existing OP-01..OP-35 and canonical proof identifiers unchanged. The consolidated root audit is the current human-readable V1 status summary; it now records a narrow source/test/CI crosswalk and explicitly distinguishes (a) source-code/test anchors, (b) focused CI evidence, and (c) full OP acceptance. A code/test anchor or a successful focused workflow does not close an entire OP scenario unless its complete success and negative oracles, owner authority, provenance and required environment evidence are all covered.

**Verified repository baseline:** main HEAD is 2e697fb14df4fcb9932d91d5ab394280df20fe37 (documentation link commit); the LOG-770 implementation/documentation baseline is 4149462cf0101021eac47fb6b54799d9f3e0044e. Run #144 46907892309 ran on code/test commit 0816aa81cb14df9da0b618edd7bb4ba383ad277d, not on the documentation HEAD. Earlier focused worker runs #121/#124/#126/#129/#132/#134/#136 and cross-domain run #108 remain scoped evidence only.

**Source anchors inspected:** logistics/shipments/services.py and logistics/tests/test_shipments.py; logistics/missions/assignment_services.py, logistics/missions/dispatch.py and logistics/tests/test_missions.py; logistics/pickup/services.py and logistics/tests/test_pickup.py; orders/outbox.py and the focused Outbox tests/workflow. This source review is bounded and does not claim a line-by-line audit of every API, UI, provider or module.

**OP crosswalk outcome:** OP-01 has direct Shipment idempotency test anchors; OP-03/11 have sealed immutable Mission manifest anchors; OP-06..09 have Pickup arrival, exact Store handover/Courier receipt, Custody and replay anchors. These are partial direct anchors, not full OP closure. Outbox ordering, lease ownership, duplicate dispatch, retry, quarantine and SIGKILL recovery are verified slices relevant to OP-13/14 but do not close every late/out-of-order cross-domain scenario. OP-02, OP-04, OP-05, OP-07 full three-assertion variants, OP-10, OP-12..35 and all external-owner/field/UI scenarios remain individually open unless separately evidenced in their owning proof artifacts. The root audit records the exact conservative disposition.

**No behavior change:** this is documentation/traceability only. No test suite was rerun for this documentation update; no OP identifier is marked PASS; no Full Suite, production deployment, systemd host validation, load test or pilot acceptance is claimed. Publisher/Worker/Scheduler production activation remains disabled.


**LOG-771 source-map extension:** A second pass inspected logistics/tests/test_dispatch.py, logistics/tests/test_assignment_closure.py and the FulfillmentAuthorization/OperatingHours portions of orders/tests.py. Additional partial test anchors were found for OP-02 (payment/processing authorization and pinned recipient facts), OP-04 (Outbox predecessor ordering and stale activation rejection), OP-05 (operating-hours revision pinning), OP-10 (two-Courier acceptance race with one winner), and OP-25/26 safety boundaries (pre-pickup revocation/recovery and cancellation rejection after handover without stock restoration). These remain partial anchors; no new OP is closed and no CI run is attributed to a test unless the workflow's selected test list proves it.


## LOG-772 — Corrective OP identifier and source/test traceability (2026-12-02)

**Disposition:** The LOG-771 OP-to-test crosswalk was found to contain semantic misassignments. It incorrectly mapped Shipment idempotency to OP-01 and immutable Mission manifest to OP-03/11. The canonical operation-level scenarios and Session 03.21 cross-reference establish the scenario mapping: OP-01 duplicate eligible VendorOrder submission; OP-02 ineligible VendorOrder rejection; OP-03 independent VendorOrder readiness; OP-04 out-of-order Orders events; OP-05 Store operating/preparation snapshot; OP-06..09 Pickup; OP-10 concurrent Mission acceptance; OP-11 accepted Mission manifest immutability; OP-12..14 reassignment/Assignment-Custody boundaries; OP-15..19 Courier-to-Courier handoff; OP-20..24 delivery/recipient/earning; OP-25..29 cancellation/return/stock; OP-30 notifications; OP-31 deferred Support; OP-32..33 GPS/road routing; OP-34 UNKNOWN reconciliation; OP-35 authorized representative grant.

**Correction applied:** root V1 audit and Canonical Proof Traceability Index now use a case-by-case crosswalk aligned to the operation-level scenarios. The former §2 shared invariant table in the Operational Proof Matrix had reused the same OP labels with different meanings; it is now an unnumbered invariant layer. OP identifiers and historical proof results are unchanged.

**Evidence boundary:** Source/test anchors are partial only. OP-03, OP-12, OP-14..OP-24, OP-27..OP-30, OP-32..OP-33 and OP-35 have no complete directly attributable implementation/test proof in the inspected tree. OP-31 remains deferred. OP-01/02/04..11 and OP-25/26/34 have only the bounded anchors described in the root audit. OP-01..OP-35 remain NOT EXECUTED; no Full Suite or new test execution is claimed. Session 04.26's owner/platform/source evidence and freeze gates remain authoritative.


## LOG-773 — Courier-to-Courier Custody handoff physical design (2026-12-02)

**Disposition:** A bounded Logistics-owned physical-design proposal has been created for the canonical OP-15..OP-19 gap. The source currently models only the immutable initial Store-to-Courier `ShipmentCustody` root; it has no Courier-to-Courier handoff assertions or transfer lineage.

**Proposed invariant:** The current recognized holder remains unchanged until the exact holder's authenticated RELEASE and the exact named receiver's independently authenticated RECEIPT reconcile for the same Shipment and handoff attempt. One-sided evidence remains pending; conflict/UNKNOWN routes to review; timeout, Assignment acceptance, GPS or Operations request never transfers Custody. Completed transfer history is append-only and Shipment-scoped. Batch handoff is independently evaluated per Shipment.

**Artifact:** `LOGISTICS_COURIER_TO_COURIER_CUSTODY_HANDOFF_PHYSICAL_DESIGN.md`.

**Owner decision required:** choose whether a receiving Courier must already have an accepted, non-terminal MissionAssignment whose sealed manifest includes the exact Shipment (recommended fail-closed default), or identify the authoritative alternative Courier nomination/admission source. Without that source, an active Accounts user alone must not be treated as a qualified Courier.

**Boundary:** OP-18 emergency one-sided resolution remains deferred pending an approved evidence package and authority. This entry and design do not authorize schema/migration/source changes, do not close OP-15..OP-19, and do not promote Contract Freeze, global Physical Design Freeze or Production readiness. No tests/CI were run; documentation only.


## LOG-773 — Courier-to-Courier Custody handoff implementation (2026-12-02)

**Owner decision accepted:** the receiving Courier must already have an accepted, non-terminal Logistics `MissionAssignment` whose sealed manifest contains the exact Shipment. The assignment Courier principal must match the named receiver. An active Accounts user without this Assignment is not eligible to receive physical Custody.

**Implementation committed to `main`:**
- Added immutable `CourierCustodyHandoff`, `CourierCustodyHandoffAssertion`, and `CourierCustodyTransfer` persistence.
- Added Shipment-locked initiation and assertion services. Only the recognized current holder can initiate/release; only the exact named receiving Courier can assert receipt.
- Custody remains with the prior Courier until both independent assertions reconcile in one transaction.
- Completed transfers form a per-Shipment sequence with a single predecessor and immutable history; the original Store-to-Courier `ShipmentCustody` root is never overwritten.
- Added a partial unique constraint allowing at most one unresolved handoff per Shipment, assertion-kind uniqueness, transfer sequence uniqueness, one-successor predecessor links and exact-predecessor checks.
- Added focused tests for bilateral completion, one-sided assertion, replay idempotency, receiver manifest authority and authenticated actor binding.

**Deferred:** OP-18 emergency/one-sided resolution remains REVIEW/Operations-only design work and is not implemented. GPS, timeout, public API, UI, notifications and production activation are out of scope.

**Latest verification:** Logistics Validation run #74 (`46927264572`) passed on commit `143f64a52ebdc017a0afb343f307200d6c508287`: Django configuration check, migration consistency check and all 99 `logistics.tests` tests passed on PostgreSQL 18/PostGIS. This includes independent-connection race tests proving (1) competing handoff initiation creates at most one unresolved attempt and (2) concurrent RELEASE/RECEIPT assertions create exactly one transfer. Orders Logistics Focused Validation run #148 (`46927264482`) also passed on the same commit. The earlier run #72 failure was a PostgreSQL `FOR UPDATE` nullable-join issue; the join was removed and the corrected code is verified. No production qualification is claimed.


## LOG-774 — Independent per-Shipment batch handoff proof (2026-12-02) — IMPLEMENTED / CI PENDING

Added a focused regression to `logistics/tests/test_courier_custody_handoff.py` for a two-Shipment handoff batch. Both Shipments receive independent handoff attempts and distinct releasing/receiving Assignments. The test completes bilateral RELEASE/RECEIPT for the first Shipment while recording only RELEASE for the second, then asserts that exactly the first Shipment has a transfer and the second Shipment remains with its prior Custody holder in PENDING state.

This closes a missing source-level regression for OP-19's partial-batch isolation rule within the already owner-approved LOG-773 implementation boundary. It does not add a batch-level transfer API or imply that all OP-19 proof is complete. Broader randomized stress/soak, high-contention multi-Shipment workload and OP-18 emergency one-sided resolution remain open. Focused PostgreSQL CI is pending; no test pass is claimed yet.


## OP-18 — Emergency one-sided Courier-to-Courier Custody reconciliation (owner-approved, 2026-12-02)

**Owner decision:** Approved by the Product Owner. A Courier-to-Courier Custody transfer is final only after both independent, matching assertions are recorded for the same Shipment and handoff attempt: (1) authenticated release by the currently recognized holder and (2) authenticated receipt by the exact authorized receiving Courier.

- If only one side has asserted, the handoff remains unresolved and the previously recognized Courier remains the canonical Custody holder. The one-sided assertion is retained as evidence; it does not transfer Custody.
- A timeout, elapsed SLA, GPS observation, Assignment acceptance, Operations request, or inferred physical movement must never finalize a transfer by itself.
- Where evidence conflicts, is incomplete, or the parties cannot complete bilateral confirmation, the case remains in review. Only an authorized Operations role may perform a manual reconciliation after reviewing independent supporting evidence, recording the decision reason and audit trail, and preserving the original assertions/history. This is an exceptional reconciliation path, not an implicit or automatic transfer.
- The authority/permission source, evidence requirements, immutable reconciliation record, separation of duties, and API/UI implementation must be verified before enabling this manual path. Until then, fail closed: retain the prior holder and escalate for review; do not silently alter Custody.

**Scope:** This approves the policy for OP-18; it does not claim OP-18 implementation or PASS, does not authorize schema/API/UI changes by itself, and does not close OP-15..OP-19. Continue OP-19 independently. No test or CI result is implied by this decision.


### LOG-774 verification addendum — CI VERIFIED (2026-12-02)

The previously pending focused validation completed successfully: GitHub Actions Logistics Validation run #75 (`46928994931`) passed on code/test commit `a05696b3aae01ff9d1eeb08ed4f6b933b797b3e8`. The Django configuration, migration consistency and Logistics test job all succeeded, including the new two-Shipment partial-completion regression. This verifies the selected Logistics test job on that commit; it is not Full Suite, randomized stress/soak, high-contention workload validation or production qualification. OP-19 remains open for broader stress/race evidence.

### OP-18 policy addendum — supersedes prior DEFERRED policy status (2026-12-02)

The Product Owner has now approved the OP-18 policy recorded above. The former “owner decision required / deferred pending approval” status is superseded: policy is APPROVED, while the manual Operations reconciliation implementation remains NOT IMPLEMENTED / NOT QUALIFIED pending authority, evidence, immutable audit and separation-of-duties design. Until then, fail closed and retain the prior recognized Custody holder.


## LOG-775 — OP-19 deferred-member completion regression (2026-12-02) — IMPLEMENTED / CI PENDING

Extended `logistics/tests/test_courier_custody_handoff.py` so the existing two-Shipment partial-batch scenario now proves both phases: (1) Shipment A completes while Shipment B has only its release assertion and remains with its prior holder; then (2) Shipment B independently accepts its exact receiver's receipt assertion and completes its own sequence-1 transfer without changing Shipment A's completed transfer. The test checks B's prior-root predecessor, receiving Courier, terminal handoff status and one transfer per Shipment.

This strengthens OP-19's per-Shipment independence and resumability proof. It does not introduce a batch-level Custody record/API, does not prove multi-Shipment operations execute concurrently, and does not close OP-19. Broader stress/soak and multi-Shipment contention remain open. The code commit is `9add26ffce88b80a35cce6e1f7f2b60dcaf43be9`; focused CI for this new assertion sequence has not yet been found/verified. Do not infer CI success from LOG-774 run #75, which ran the prior test revision.


### LOG-775 OP-19 concurrency-boundary clarification (2026-12-02)

The canonical OP-19 oracle is per-Shipment independence: one Shipment may complete while another remains pending with its prior holder, and the pending Shipment may later complete independently. There is no batch-level Custody API or shared batch transaction in the current design. Therefore a synthetic cross-Shipment simultaneous-execution race is not a required acceptance test for the present bounded implementation. Keep PostgreSQL concurrency proof focused on same-Shipment serialization and bilateral assertion races already covered by LOG-773; add cross-Shipment concurrency tests only if a real batch orchestration/API is introduced. LOG-775 focused CI remains pending.


## LOG-776 — Assertion idempotency-key conflict regression (2026-12-02) — IMPLEMENTED / CI PENDING

Added a focused regression in `logistics/tests/test_courier_custody_handoff.py` proving that reusing an assertion idempotency key for a different assertion (RELEASE followed by RECEIPT) is rejected without mutating the original evidence or transferring Custody. The test then submits the legitimate RECEIPT under a fresh key and verifies that bilateral completion still succeeds. This covers a real caller-visible conflict path, distinct from ordinary same-payload replay.

**Defensive review finding:** the service's separate “existing assertion for same handoff/kind but different actor/digest” branch is not reachable through supported model/service writes: the database enforces one assertion per (handoff, kind), authenticated actor binding fixes the Courier principal, and the request digest is deterministic for those inputs. Direct database corruption/manual writes are outside the supported path. Do not treat the rollback behavior of that defensive branch as an ordinary user/API scenario; if a future repair interface permits such records, its review-state persistence must be designed explicitly outside the raising atomic boundary.

Code/test commit: `5ec51826d59e8e58e70524639042c7697804dbbc`. Focused PostgreSQL CI for this exact commit is pending; earlier run #75 and LOG-775 are not evidence for LOG-776. No Full Suite or production qualification is claimed.


### LOG-776 verification addendum — CI VERIFIED (2026-12-02)

Both workflows completed successfully on the exact LOG-776 code/test commit `5ec51826d59e8e58e70524639042c7697804dbbc`:
- Logistics Validation run #77 (`46934231113`): Django configuration, migration consistency and all **101 Logistics tests** passed on PostgreSQL 18.6/PostGIS.
- Orders Logistics Focused Validation run #151 (`46934231116`): all **144 focused Orders/Stores/Shipment integration tests** passed on PostgreSQL 18.6/PostGIS.

This is focused CI evidence for LOG-776, not Full Suite or Production qualification. The two runs also exercised the preceding LOG-775 regressions present in that commit.


## LOG-777 — Append-only Custody evidence regression (2026-12-02) — IMPLEMENTED / CI PENDING

Added a focused test proving that Handoff, Assertion and Transfer evidence reject QuerySet update/delete operations; Assertion and Transfer instance identity mutation is also rejected. The test confirms the persisted assertion and final Custody holder remain unchanged after rejected tampering attempts.

Code/test commit: `cb12188005703bef1a2e8a7ea888bcece06ebf8d`. Focused CI is pending. This is a regression for append-only evidence integrity; it does not close OP-15..OP-19 or qualify Production.


### LOG-776 — verification completed (2026-12-02)

**DONE + CI VERIFIED.** Exact code/test commit: `5ec51826d59e8e58e70524639042c7697804dbbc`.
- Logistics Validation run #77 (`46934231113`): **101/101 Logistics tests passed**, Django configuration and migration consistency checks passed, PostgreSQL 18.6/PostGIS.
- Orders Logistics Focused Validation run #151 (`46934231116`): **144/144 focused integration tests passed**, including Orders/Stores/Shipment integration, PostgreSQL 18.6/PostGIS.

These are the selected focused workflows only; no Full Suite or Production readiness is claimed. LOG-775 and LOG-776 are now CI-verified on this commit. OP-15..OP-19 remains PARTIAL/OPEN because broader stress/soak and Operations reconciliation evidence are outstanding.


### LOG-777 — Append-only Custody evidence regression (2026-12-02)

**Implemented — CI pending.** Added a focused test for rejected QuerySet update/delete on Handoff, Assertion and Transfer evidence, plus rejected instance identity mutation on Assertion and Transfer. The test verifies the stored Assertion and final recognized Custody holder remain unchanged after attempted tampering.

Code/test commit: `cb12188005703bef1a2e8a7ea888bcece06ebf8d`. Await the focused Logistics and Orders/Shipment CI results for this exact commit. OP-15..OP-19 remains PARTIAL/OPEN; this test adds an integrity proof, not end-to-end closure.


### LOG-777 CI tracking update (2026-12-02)

GitHub Actions has started both focused workflows on the exact LOG-777 code/test commit `cb12188005703bef1a2e8a7ea888bcece06ebf8d`:
- Logistics Validation run #78 (`46934618043`) — `in_progress`.
- Orders Logistics Focused Validation run #152 (`46934617910`) — `in_progress`.

These are not yet verification evidence. Keep LOG-777 as `IMPLEMENTED — CI PENDING` until both outcomes are checked. LOG-776 remains verified on runs #77/#151.


## LOG-777 — Append-only Custody evidence regression — CI VERIFIED (2026-12-02)

The focused regression `test_handoff_assertions_and_transfers_reject_mutation_and_deletion` is verified on exact code/test commit `cb12188005703bef1a2e8a7ea888bcece06ebf8d`:
- Logistics Validation run #78 (`46934618043`): **success**.
- Orders Logistics Focused Validation run #152 (`46934617910`): **success**.

The test rejects supported QuerySet update/delete attempts against Handoff, Assertion and Transfer records, rejects instance identity mutation for Assertion and Transfer, and verifies persisted evidence and the recognized final Custody holder remain intact. This is application-level focused evidence, not proof against privileged raw SQL/database-owner mutation. No Full Suite or Production qualification is claimed. OP-15..OP-19 remains PARTIAL/OPEN; OP-18 policy is approved but manual Operations reconciliation remains NOT IMPLEMENTED / NOT QUALIFIED.

## LOG-778 — Handoff completion must follow a persisted transfer (2026-12-02) — IMPLEMENTED / CI PENDING

The Handoff model previously permitted a direct ORM `PENDING → COMPLETED` transition without checking that a corresponding `CourierCustodyTransfer` existed. The supported service creates the transfer before marking the Handoff complete. The model now enforces that invariant and requires `completed_at` for COMPLETED; non-completed records cannot carry a completion timestamp. A regression also checks instance-level Handoff identity mutation.

Model commit: `4037bbea828b2bef5d71e9a4328b7f633b5f852c`; test commit: `71dca4d650ffba0eeb8a16ab1944ab4efc3e22ed`. Focused CI pending. This does not claim database-level protection against privileged SQL. Follow-up audit: direct Transfer model creation must be checked for bypass of the bilateral assertion service.


## LOG-779 — Direct Transfer creation requires bilateral authenticated proof (2026-12-02) — IMPLEMENTED / CI PENDING

`CourierCustodyTransfer.clean()` now independently validates that a new Transfer matches the immutable Handoff Shipment, Courier principals, Assignments and predecessor lineage, and that the Handoff contains exactly both RELEASE and RECEIPT assertions from the exact named Courier principals. This closes the ORM-level direct `objects.create()` bypass of the authenticated handoff service. Regression: direct creation with no assertions and with only RELEASE must raise `ValidationError`, leave no Transfer, keep Handoff PENDING and preserve the current recognized holder.

Model commit `3fe82039d0e78803ad49fff69ffe3f92f69ad568`; test commit `39a1a3b68af3be770fd69810f1cab1177997b0a9`. Exact-commit focused CI is not yet visible. This is application-level validation, not protection from privileged raw SQL/database-owner writes. OP-15..OP-19 remains PARTIAL/OPEN. LOG-778's completion-state guard is implemented, but its test commit `71dca4d650ffba0eeb8a16ab1944ab4efc3e22ed` likewise has no exact-commit workflow result currently visible.


## LOG-780 — PostgreSQL-safe row-lock scope for Custody lineage (2026-12-02)

**Implemented; exact-commit CI pending.** GitHub Actions Logistics Validation run `46926009729` on head `1d4bb1ba13e78e158dacf8ae150c1c763d1e56eb` failed with six errors across Courier Custody Handoff tests. All failures shared the PostgreSQL error `FOR UPDATE cannot be applied to the nullable side of an outer join`. The offending query was `_current_lineage()`: `select_for_update()` plus `select_related()` on the nullable self-FK `prior_transfer`.

The latest-Transfer query now scopes the lock to its base row with `select_for_update(of=("self",))`. This retains serialization on the Transfer row and avoids applying a row lock to the nullable LEFT OUTER JOIN target. The initial Shipment row lock remains unchanged.

Fix commit: `bd6a4256ef62047f80930a357eccf763cceb96b6`. Exact-commit Actions evidence is not yet available. The Orders/Shipment run `46926009884` was successful on the earlier head but did not include `logistics.tests.test_courier_custody_handoff`, so it is not evidence for this fix. LOG-778/779 remain implemented but unverified by exact-commit CI; OP-15..OP-19 remains PARTIAL/OPEN.


LOG-780 CI wiring follow-up: `.github/workflows/logistics-validation.yml` explicitly includes the handoff service and regression module (commit `45a624f6963f76a15e7d11d46a8a195322c4a944`). `.github/workflows/orders-stores-validation.yml` now includes the same service and test module in its selected test command (commit `c5af83094cc79379a2a9877d157256cf04eefe0b`). Both retain manual `workflow_dispatch`; however, no run is visible on these commits as of current main `c5af83094cc79379a2a9877d157256cf04eefe0b`. Do not infer CI execution from workflow-file commits.


## LOG-780 — CI verification follow-up (2026-12-02)

**FOCUSED CI VERIFIED.** GitHub Actions run #155 ([Orders Logistics Focused Validation](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46935511781)) succeeded on commit `c5af83094cc79379a2a9877d157256cf04eefe0b`. PostgreSQL 18/PostGIS job `143655990040` ran 157 tests and ended `OK`. All 13 tests in `logistics.tests.test_courier_custody_handoff` passed, including direct-transfer bilateral assertion enforcement, append-only protection, predecessor lineage, idempotency, and concurrency. The tested commit contains fix `bd6a4256ef62047f80930a357eccf763cceb96b6`.

This focused CI evidence verifies LOG-778/779/780 within the Orders/Shipment integration slice. It does not constitute the full Logistics app suite or repository Full Suite. The prior Logistics Validation failure (# associated with head `1d4bb1ba13e78e158dacf8ae150c1c763d1e56eb`) is a pre-fix regression result, not a failure of the corrected commit. The Logistics Validation workflow was updated in `cb389f83907f64be7022c429b4b932ceaae1d73f` to trigger on its own file changes; no run for that workflow-only commit is currently visible. OP-15..OP-19 remain PARTIAL/OPEN.


## LOG-781 — Database-layer integrity gap (2026-12-02)

**Audit result: OPEN / requires implementation.** Migration `0014_courier_custody_handoff.py` currently creates unique/partial-unique constraints and Transfer CHECK constraints, but no database triggers. `handoff_models.py` enforces append-only behavior through a custom QuerySet manager and model methods; cross-table assertion/lineage checks live in `clean()`. These protections can be bypassed by direct SQL or alternate writers.

Do not describe Assertion/Transfer evidence as database-enforced append-only. Next: PostgreSQL triggers for immutable Assertion/Transfer rows, Handoff identity and terminal state transitions, and Transfer INSERT validation against the exact Handoff, Shipment lineage, Assignment identities, and both authenticated assertions. Add raw-SQL PostgreSQL tests for UPDATE/DELETE/INSERT and invalid state changes. Keep model/service checks as defense in depth. Non-PostgreSQL behavior must be explicitly documented.

This audit does not invalidate LOG-780 focused CI pass; it identifies the next, stronger integrity boundary. No trigger or raw-SQL proof has been implemented yet.


## LOG-782 — PostgreSQL Custody evidence database guards (2026-12-02)

**Implemented; exact-head CI pending.** Migration `0015_courier_custody_database_guards.py` installs PostgreSQL triggers to reject UPDATE/DELETE of Assertion and Transfer evidence, freeze Handoff identity, constrain Handoff transitions/completion, require role-matching assertion rows before Transfer insertion, and validate root/immediate predecessor and Assignment principal relationships. Raw-SQL regression tests cover evidence mutation/deletion, forged principal/actor mismatch, Transfer insertion without both assertions, direct completion, and REVIEW_REQUIRED fail-closed behavior.

The trigger layer validates persisted actor-ID/principal-ID equality but does **not** authenticate the SQL client. A privileged DB role with direct INSERT permission could fabricate rows carrying another Courier's user ID. Authentication remains a trusted application/service responsibility; this is not cryptographic proof or protection against a privileged database owner. PostgreSQL triggers are intentionally skipped on non-PostgreSQL development DBs.

Code/test commits are in main ancestry through `4eec79c6a0076fad75f53e3401a673720906e0ec`. The Logistics workflow path filter includes migration 0015 (`e2e268384f2bad4be9894834a2059b748022329d`). Subsequent descendant runs verify the change: Logistics Validation #91 (`46940754293`, head `27e2145650ddb263b24f0d6ab0e6b6e261d8b5f3`, 106 tests) and Orders Logistics Focused Validation #163 (`46940761087`, head `35397f6569726728c546f0e673d653035cda4793`, 160 tests). Both applied migration 0015 successfully and passed all three PostgreSQL `test_database_triggers_*` raw-SQL regressions. The code/test commit is an ancestor of both heads. Status: **CI VERIFIED ON DESCENDANT REVISIONS**; no exact-head run is claimed.


### LOG-782 — CI trigger follow-up (2026-12-02)

LOG-782 code/test commit remains `4eec79c6a0076fad75f53e3401a673720906e0ec`. Comment-only push-trigger updates were made to `.github/workflows/logistics-validation.yml` (`27e2145650ddb263b24f0d6ab0e6b6e261d8b5f3`) and `.github/workflows/orders-stores-validation.yml` (`35397f6569726728c546f0e673d653035cda4793`). Follow-up inspection later found successful descendant runs: Logistics Validation #91 and Orders Logistics Focused Validation #163. Both passed their respective suites and explicitly applied migration 0015 and passed the three PostgreSQL raw-SQL trigger regressions. The code/test commit is an ancestor of both run heads. LOG-782 is therefore **CI VERIFIED ON DESCENDANT REVISIONS**; this does not claim an exact-head run or close the broader OP-15..OP-19 proof work. Workflow edits remain comment-only.



## Repository branch reconciliation — 2026-12-02

The canonical continuation branch for Logistics is the repository default `main`. The historical branch `fix/log-757-recovery-evidence-manifest` is a completed LOG-757 work branch; do not add commits to it, merge it again, or cherry-pick its 11 branch-only commits.

At the audit snapshot, GitHub reported common ancestor `290d51bd4c7ac3663348563cda016310c51fc8b9`, `main` HEAD `5b30693d72ad05cb7a04ff569f0f09d047af7ae3`, and historical branch HEAD `cfaadb80d5b46ea56007bb6d7639c76b1dcc0c85`. The refs diverged by 288 main-only and 11 fix-branch-only commits. A full compare identified exactly eight branch-only changed paths; all eight were fetched and compared on both refs.

No missing LOG-757 implementation was found:
- Migration `0013_recovery_evidence_manifest.py`, Operations admin and model files are byte-identical.
- Main's `recovery.py` includes stricter source-snapshot schema/hash identity checks, sibling event-stage/evidence consistency checks and a neutral sibling result code absent from the historical branch.
- Main's Assignment-closure tests include stronger exact Store/authorization/Shipment/Courier evidence binding and immutable-manifest assertions.
- Main's Decision Log, Roadmap and document-control index contain the later project record. Every LOG identifier found in the historical branch Roadmap (LOG-712/715 and LOG-720 through LOG-757) remains represented in the main Decision Log.
- PR #1 merged the full-manifest implementation through commit `7c133280eb93d36e955db8f6b2a6f97c599f99f8`; subsequent hardening and focused acceptance are recorded in the later main history. LOG-757 is ACCEPTED / FOCUSED CI VERIFIED on run `46858691030` (125 selected tests; not Full Suite).

The historical branch is intentionally preserved unchanged as a recovery reference. No force update, deletion, or destructive rewrite was performed. The available GitHub connection does not expose a branch-delete operation. All subsequent Logistics work must continue from `main` only. See `LOGISTICS_REPOSITORY_DOCUMENT_CONTROL_INDEX.md` §13 for the full path-by-path reconciliation.

## LOG-783 — Recipient delivery-proof source audit (2026-12-02)

**Status: SOURCE AUDIT COMPLETE / DELIVERY-PROOF POLICY AND IMPLEMENTATION OPEN.** This is an implementation-readiness finding, not a new owner decision and not a claim of code or CI completion.

### Verified source facts
- Orders _fulfillment_snapshot() persists schema pinmarket.vendor-order-fulfillment/v1 with the order-time recipient first/last name, phone, exact free-form address and optional exact coordinates. The snapshot is canonicalized and SHA-256 hashed as part of the immutable fulfillment authorization.
- The snapshot does not currently contain a separately identified, verifiable representative grant or a verified-phone assertion with issuer/source revision.
- The inspected accounts.User model uses mobile as its login identifier but has no verified-phone evidence field or verification provenance. No OTP/challenge provider or delivery channel was established in the inspected repository source.
- No Logistics DeliveryProof model/service/API or delivery-proof-specific test module exists in the current tree. logistics/urls.py currently exposes Dispatch offer creation and acceptance only.
- Orders permits shipped → completed in VendorOrder.ALLOWED_TRANSITIONS; available_actions() and change_status() enforce Logistics Custody for shipped, but do not currently require a recipient-bound final DeliveryProof for completed.
- The current status graph is shared at the VendorOrder level while the fulfillment snapshot distinguishes Store-managed and PinMarket-Courier responsibility. Final evidence must therefore be mode-aware: Logistics must not invent a Courier proof for Store-managed delivery, and Store-side evidence must not substitute for Logistics proof on a PinMarket-Courier Shipment.

### Safety disposition
1. Do not treat Courier button/GPS/Mission completion/Assignment closure/notification submission as final delivery proof.
2. Do not infer recipient authority from the buyer account, payer, phone possession or a mutable Accounts profile.
3. Do not select OTP purpose, expiry, retry/rate-limit values, channel/provider, representative-grant semantics or privacy retention without an explicit owner-approved contract and source evidence.
4. Until the proof contract is implemented and wired into the Orders-owned commercial transition, final completion must not be represented as proven by Logistics. Orders remains the only owner of VendorOrder commercial status.

### Next bounded work
Prepare the owner decision bundle for recipient authority and delivery proof: (a) whether OTP is required for final delivery proof, tracking access, or both with distinct purposes; (b) guest and representative authorization; (c) mode-specific completion evidence for Store-managed versus PinMarket-Courier delivery; and (d) the authoritative Identity/OTP and Notification source. Then implement the smallest provider-neutral, Shipment-scoped proof slice with focused PostgreSQL tests and an Orders completion guard. OP-20..OP-24 and OP-35 remain OPEN; no OP is marked PASS by this audit.

**Code change:** none. **Tests/CI:** not run; this stage was read-only source inspection. The latest code/evidence slice remains LOG-782, CI VERIFIED ON DESCENDANT REVISIONS (not exact-head).


**Supersession note (LOG-784):** The source-audit observation above that proposed mode-aware evidence for both Store-managed and PinMarket-Courier final delivery was a discovery hypothesis only. The binding LOG-599 / Architecture §124 scope controls V1: final delivery is performed by the PinMarket-managed Courier operation; Store handover is not a separate final-delivery mode. See LOG-784 below.

## LOG-784 — Owner approval: Recipient authority and final delivery-proof policy (2026-12-02)

**Status: LOGICAL V1 POLICY APPROVED BY OWNER / SOURCE, PROVIDER, PHYSICAL DESIGN AND IMPLEMENTATION OPEN.** The owner approved the proposed policy in this conversation. This entry records semantic rules only; it is not an external Identity/Notification owner acknowledgement, Contract Freeze, Physical Design Freeze or implementation authorization.

### Binding logical policy
1. **One final-delivery challenge per Shipment and purpose.** Final delivery proof for a PinMarket V1 Shipment requires a one-time verification credential/code bound to that exact Shipment, the FINAL_DELIVERY purpose and the authorized Recipient or separately authorized delegate. A credential for one Shipment or purpose cannot authorize another.
2. **Tracking access is a separate purpose.** OTP for guest tracking is not automatically required by this decision. If a future/approved tracking access flow uses OTP, it must use a separate purpose-bound challenge and consumption record; a tracking challenge can never satisfy final delivery proof, and a final-delivery challenge cannot grant tracking access.
3. **Orderer, payer, buyer/account holder and Recipient are distinct roles.** Account ownership, payment, phone possession, being the buyer, or being present at the destination does not by itself establish Recipient identity or delegate authority.
4. **Guest Recipient is supported without requiring a full PinMarket account.** Guest authorization remains limited to the exact Shipment(s) and approved minimum view associated with the verified contact/challenge; it does not grant account, payment, unrelated Order or other Shipment access.
5. **Delegate/representative delivery requires an explicit verifiable grant.** The grant must be scoped to the exact Shipment and delivery purpose, attributable to an authorized grantor, and have verifiable lifecycle/provenance (including expiry/revocation and one-time or otherwise bounded use). OTP/phone possession verifies control of a channel/credential; it does not create or broaden delegate authority. Exact grant issuer and Orders-side authorization contract remain to be confirmed.
6. **V1 delivery responsibility is PinMarket-managed Courier operation.** Under LOG-599 / Architecture §124, Store-managed and third-party-carrier delivery are not V1 default modes. Store staff provide readiness, pickup authorization and handover evidence; they do not provide a substitute final recipient-delivery proof. The final delivery proof is therefore Logistics-owned and Shipment-scoped for the recognized PinMarket Courier holder. A Store-nominated Courier, if eligible, remains within the PinMarket-managed Logistics operation and its Assignment/Custody/proof controls.
7. **Code success is necessary but not sufficient.** Final proof must independently bind the authenticated physical Courier to the recognized Custody holder for that Shipment at proof time, preserve valid Custody lineage, identify the authorized Recipient/delegate reference, and record attributable handoff time/location. GPS, Mission completion, Assignment closure, notification submission or OTP success alone is not delivery proof.
8. **One Shipment, one outcome/evidence chain.** A multi-Store parent Order may coordinate multiple Shipments, but each Shipment has independent recipient authorization, challenge consumption, delivery proof and outcome.

### Ownership and unresolved implementation dependencies
- Orders owns immutable order-time Recipient/contact/destination snapshots and the commercial VendorOrder status. Any change to the committed Recipient/authority must be an Orders-authorized revision/correction; Logistics cannot rewrite the snapshot.
- Logistics owns Shipment-scoped authorization evaluation, challenge-purpose enforcement at its boundary, Courier authentication context, Custody validation and final DeliveryProof evidence.
- Accounts/Identity owns account authentication and any verified-phone/OTP capability it actually provides. The inspected Accounts source does not currently demonstrate verified-phone provenance or OTP. No external Identity owner/service is assumed.
- The identified shared Notification owner/provider, if present, owns secure channel submission, provider receipts and delivery retry. Logistics must not create a parallel SMS/push sender. The current repository baseline does not identify that owner/provider.
- Exact OTP length, expiry, retry/lockout/cooldown/resend thresholds, cryptographic construction, channel, fallback for unreachable phone, delegate grant issuer/consent flow, privacy allowlist and retention schedule remain OPEN for threat-model and source-owner review.
- No physical entity/table/column/key/FK/index/constraint, endpoint, event payload, API transport, provider, ORM, Migration or executable adapter is selected.

### Acceptance/evidence disposition
- Policy approval advances the logical recipient-policy decision only; it does **not** close OP-20..OP-24 or OP-35.
- OP-20..OP-24 remain OPEN pending implementation and complete positive/negative/replay/authority/Custody proofs. OP-35 remains OPEN pending an actual verifiable grant source and its lifecycle proof.
- Orders currently permits shipped → completed without a recipient-bound DeliveryProof. This source gap remains CHANGE REQUIRED before V1 acceptance; the Orders-owned commercial transition must reject completion for a PinMarket-Courier Shipment without the matching final proof.
- No code, test, migration or CI changed in LOG-784. Next bounded stage: source-owner/contract discovery for Identity/OTP and Notification, then a provider-neutral executable contract only after the authoritative interfaces and physical-design gate are available.


## LOG-785 — Identity / OTP / Notification source qualification (2026-12-02)

**Disposition: SOURCE AUDIT COMPLETE / D-ID AND D-NOT NOT_PREPARED / EXTERNAL OWNER AND ROUTE NOT IDENTIFIED.** This is a repository-scoped evidence finding, not an owner approval, external-service non-existence claim, or implementation authorization.

### A. Current source evidence (Logistics main)
| Source | Current blob SHA | Qualified finding |
|---|---|---|
| accounts/models.py | 85b7cadd5d8bbf4f76aff5a02e68b157dda19be1 | User.mobile is unique login identity; password-based Django user. UserAddress.phone_number is recipient contact data. No verified-phone claim, verification timestamp/issuer, OTP challenge or recipient grant model. |
| accounts/views.py | 00aac653f57379ffe5e7d76bdc0c531f83aca49c | Registration/login/profile/address CRUD; no OTP or phone-verification workflow. |
| accounts/urls.py | 13daa94d239b8a041bae63fc14753fd696179c33 | Login/register/logout/profile/address-delete routes only. |
| accounts/managers.py | b241529ea583fa810ee5bc0f5a9c20c0d79d2517 | User creation and login lookup normalize mobile; no verification operation. |
| accounts/validators.py | 088bf74c83e29a0d642f524ddfe1eba7da8a6961 | Iran mobile-format validation/normalization only; syntax validity is not control/ownership proof. |
| accounts/tests.py | 7bc3bbcb8d0d95e8fbb4d4304c1b4a89836216d6 | Current tests concern profile/store membership; no OTP/verified-phone proof. Tests were inspected, not executed. |
| FreshMarket/settings.py | 37453289d19012ff7fad4de96e5fe6f46a181da5 | INSTALLED_APPS includes Accounts and Logistics, no Notifications app; EMAIL_BACKEND is Django console backend. |
| FreshMarket/urls.py | da783ef5e9914a525d94666651d6397ad75621c5 | No Notification URL include. |
| requirements.txt | ffe58384c6589147ecaf09e4c26c22e0097398e0 | No dedicated SMS/OTP/Notification provider dependency. |

The current recursive repository tree contains no notifications/, notification/ or support/ application directory. The only configured email backend is console output, not production delivery. These findings describe this repository revision only; they do not prove that no external PinMarket service exists.

### B. Owner and route qualification
- Existing archived owner-dispatch tracker records D-ID and D-NOT as NOT_PREPARED because accountable recipients and approved routes are not identified.
- The tracker explicitly records no external request sent, acknowledged or answered. This stage performed no external outreach and found no new attributable owner acknowledgement or approved route.
- A scoped repository search under the two known PinMarket GitHub owner namespaces did not identify a distinct Accounts/Identity or Notification repository. This is discovery evidence only, not an authoritative service inventory.
- The separate private PinMarket repository's discoverable branch is a historical backup/pre-permission-audit-20261114 branch; it is not promoted as current canonical source authority and contains no new evidence resolving D-ID/D-NOT.
- Do not invent a person, team, email, channel, provider, SLA or escalation route. Do not mark either request READY_TO_SEND or SENT.

### C. Binding consequences
1. Existing Accounts mobile login and mobile-format validation MUST NOT be interpreted as verified-phone evidence.
2. UserAddress.phone_number is contact data only; it does not establish recipient identity or delegate authority.
3. Logistics must not implement a parallel SMS/email/push sender or fabricate a provider adapter. Notification transport, receipts and retry remain with a real shared owner/provider once evidenced.
4. Keep the approved LOG-784 recipient policy intact: Shipment/purpose-bound final-delivery credential; tracking challenge separate if ever required; guest access least-privilege; delegate requires attributable grant; final proof must bind authenticated Courier to valid Custody holder.
5. No OTP length, expiry, retry/lockout/cooldown, provider, channel, API, event schema, retention period, physical table/column or migration is approved by this source audit.
6. No code, test, migration or CI was changed/run in LOG-785. OP-20..OP-24, OP-30..OP-34 and OP-35 remain OPEN / NOT EXECUTED as applicable. The Orders shipped → completed proof guard remains CHANGE REQUIRED.

### D. Stage exit and next dependency
Repository source qualification is complete. External owner qualification is BLOCKED / NOT PREPARED until an accountable Identity/OTP owner and Notification owner/provider, with approved routing authority, are identified. No further repository-only search should be repeated absent new evidence. The next actionable input is a verifiable owner/service artifact or an owner-authorized routing path; after receipt, qualify it clause-by-clause under the archived LOG-518 / Session 02.74 intake criteria before designing an adapter or physical schema.

## LOG-786 — Iran SMS provider qualification and shared messaging design (2026-12-02)

**Owner authority:** The user explicitly confirmed they are the PinMarket owner/product decision-maker. PinMarket is therefore the product owner for shared Identity/OTP and Notification capabilities. This resolves product accountability; it does not create an existing service, provider account, legal approval or delivery guarantee.

**Market scope:** Initial SMS market is Iran. Use domestic Iranian A2P/service messaging for OTP and transactional notifications. Do not use promotional/bulk marketing routes for authentication or delivery codes.

### A. Provider evidence review
| Candidate | Evidence from published documentation | Assessment for PinMarket |
|---|---|---|
| Arianet SMS | Current API docs: JSON/HTTPS, Bearer tokens, scoped permissions, templates, client_reference/idempotency, message and batch status, price lookup, signed HMAC-SHA256 webhooks with retry, and SMS region `iran-1`. Service-message activation is reviewed; only approved templates are sendable. | **Preferred technical pilot candidate, not yet selected/contracted.** Strongest documented fit for least-privilege tokens, traceability and webhook verification. Must verify account activation, sender-line eligibility, operator delivery and API reachability from the actual production host. |
| Kavenegar | Maintained public SDK/documentation exposes `VerifyLookup`, `Send`, message status/reporting and REST API; examples show template-based verification. | **Fallback candidate.** Clear verification-oriented API and mature SDK surface. Need current commercial terms, service-line/blacklist behavior, webhook/authentication and production egress qualification before approval. |
| Mediana | Public API docs show `POST /sms/v1/send/otp`, API-key authentication, pattern SMS and status lookup. | **Secondary candidate.** OTP-specific endpoint is documented, but delivery callback authenticity, retry/idempotency and operational terms need qualification. |
| FarazSMS / IPPanel | Public API docs show approved pattern creation and pattern sending; recipient and pattern parameters are documented. | **Secondary candidate.** Pattern workflow exists; further qualification needed for idempotency, signed callbacks, delivery-state semantics, account restrictions and current support contract. |
| Ghasedak | Public pages describe web-service/API access, sender lines and delivery reporting; the reviewed pages did not establish a sufficiently complete current OTP API contract. | **Not shortlisted for pilot yet.** Reconsider only after authoritative API/security documentation is obtained. |
| Melipayamak | A provider notice published through its Telegram channel states panel/API access is restricted to IPs inside Iran. | **Deployment-risk flag, not shortlisted now.** This is a provider-published operational notice, but must be reconfirmed directly before any future evaluation. |

Evidence URLs:
- Arianet SMS API: https://docs.ariaservice.net/en/sms/api
- Arianet SMS service / activation and templates: https://docs.ariaservice.net/en/panel/sms
- Kavenegar SDK/API guide: https://kavenegar.github.io/kavenegar_fa/
- Mediana API docs: https://apidoc.mediana.ir/
- FarazSMS pattern API: https://docs.iranpayamak.com/send-pattern-based-sms-13925177e0 and https://docs.iranpayamak.com/create-new-pattern-13925176e0
- Ghasedak service: https://ghasedaksms.com/ and API FAQ: https://ghasedaksms.com/question
- Melipayamak provider notice: https://t.me/s/melipayamak?before=1231

Provider claims above are documentation-level only. No account was created, no contract or price quote obtained, no API credential issued, no SMS sent, and no provider SLA or actual delivery rate independently verified. Do not compare quoted per-message prices from aggregators as authoritative.

### B. Provisional recommendation (not a binding vendor selection)
Use Arianet as the first technical pilot candidate because its current published API documents expose the most complete relevant control surface: scoped tokens, approved templates, client_reference idempotency, delivery status, price lookup, signed HMAC webhook and explicit Iran region. Keep Kavenegar as the first fallback candidate because its documented VerifyLookup flow is directly suited to verification messages. This is a qualification order, not permission to commit commercially or make it the production provider.

Before vendor selection, the owner must verify: legal entity/contract and data-processing terms; sender line and service/OTP template activation; delivery to MCI, MTN-Irancell and Rightel including filtered/blacklisted recipients; API access from the actual production egress IP/region; rate limits and throughput; support/escalation and outage notice; DLR semantics; retention/data location; pricing, refunds and balance controls; and a real test with owner-controlled numbers.

### C. Shared service and ownership design
1. PinMarket is the product owner of the shared Identity and Notification capabilities. This is a product-level responsibility, not a declaration that those services already exist in this Logistics repository.
2. Accounts owns account identity and account-phone verification claims. A normalized mobile number or a delivery address phone field is not a verified-phone claim.
3. Logistics owns the Shipment-scoped final-delivery challenge lifecycle and DeliveryProof policy. The challenge is generated and verified by PinMarket, not by the SMS vendor. Provider OTP endpoints must not become the source of truth for challenge validity.
4. A shared PinMarket Notification capability owns provider credentials, template registration, outbound transport, provider response mapping, delivery receipts, retry scheduling and provider-specific adapters. Logistics and Accounts call its internal contract; they do not contain vendor SDKs or API keys.
5. The provider receives only the minimum destination and rendered template variables needed to send. It never receives Shipment authority, Custody state, the right to mark an order complete, or the authoritative challenge record.

### D. Provider-neutral internal contract (logical, not yet an API freeze)
- `send_template(template_key, recipient, variables, idempotency_key, correlation_id)` → accepted/rejected/unknown plus provider message reference where available.
- `get_delivery_status(provider_message_reference)` → queued/sent/delivered/failed/unknown; preserve provider raw status only as restricted diagnostic metadata.
- `verify_webhook(raw_body, headers)` → authenticated provider event or reject. Verify signature over raw bytes, enforce replay/idempotency, and acknowledge only after durable event acceptance.
- `health_and_balance()` is operational/admin-only and not called by the delivery request path.
- Provider-specific statuses map into a small internal status vocabulary. `accepted`, `sent_to_operator` or `delivered` are transport observations only; none proves recipient possession, physical handoff or Shipment completion.
- All send operations carry an application-generated idempotency key and correlation reference. If a timeout leaves submission outcome unknown, query/reconcile by that reference before resending; do not generate a new challenge merely because a transport response timed out.
- Keep provider secrets in deployment secret storage, never repository files, settings committed to Git, logs or client applications. Use a least-privilege token; rotate and audit it.

### E. Security and operational constraints retained as OPEN
- Exact OTP length/entropy, expiry, attempt limit, resend cooldown, rate limits, lockout and challenge invalidation are not selected here; decide through the threat model and abuse-cost analysis.
- No OTP, complete phone number, provider API key or raw provider payload containing personal data in application logs. Restrict access and define retention/deletion.
- Do not expose whether a phone number belongs to an account through response differences or timing.
- Do not treat SMS delivery receipts as proof of successful delivery to a human; final DeliveryProof still requires the LOG-784 recipient/delegate authority, authenticated Courier, valid Custody holder and attributable handoff.
- A provider outage must not silently downgrade to an unverified/manual completion. Any operational exception must be an explicit, attributable policy and is outside this stage.
- SMS is not a high-assurance factor against SIM swap/number recycling; verified-phone status means control at verification time, not permanent identity proof.

### F. Stage disposition
**Source/provider desk qualification complete; provider selection remains CONDITIONAL / NOT CONTRACTED.** Arianet is the recommended first technical pilot candidate; Kavenegar is fallback. No provider account, API credential, production integration, code, migration, test or CI was changed/run in LOG-786. Actual provider qualification requires owner-controlled account setup and real tests. Contract Freeze and Physical Design Freeze remain NO-GO.

## LOG-787 — Internal Identity, Delivery Challenge and Notification contracts (2026-12-03)

**Stage disposition: LOGICAL CONTRACT SPECIFIED / OWNER REVIEW NOT REQUESTED / NO IMPLEMENTATION AUTHORIZED.** This stage converts the owner-approved product boundaries from LOG-784..LOG-786 into explicit provider-neutral internal contracts and a test-only Mock Provider strategy. It does not claim that shared Identity or Notification services already exist.

### A. Authority and ownership (binding boundary carried forward)
1. **PinMarket product ownership:** PinMarket owns the product requirements and prioritization for shared Identity and Notification capabilities.
2. **Accounts:** owns canonical account identity and may assert a verified-account-phone claim only when it has actually verified the number and can expose its provenance/status. Existing normalized User.mobile/password login is not such a claim. Accounts does not own the Shipment's final-delivery challenge.
3. **Orders:** owns the immutable order-time Recipient/contact/destination snapshot and commercial VendorOrder status. A guest Recipient remains valid without an Accounts user.
4. **Logistics:** owns Shipment-scoped FINAL_DELIVERY challenge issuance/consumption semantics, Recipient/delegate authorization, Courier/Custody matching and final DeliveryProof. It must not own a parallel SMS sender or account-phone verification subsystem.
5. **Shared Notification:** owns channel transport, provider adapters/credentials/templates, submission reconciliation, delivery receipts and retry orchestration. It has no authority over Recipient eligibility, OTP validity, Custody or Orders completion.
6. **SMS Provider:** is an untrusted transport processor. It receives only minimum destination/template data and never becomes the OTP source of truth.

### B. Logical internal contracts (not a frozen API or physical schema)
- **Identity claim read:** `get_verified_phone_claim(account_ref)` returns a typed claim state (VERIFIED / NOT_VERIFIED / UNAVAILABLE) plus issuer, verification time and claim version/reference where supported. It must not infer verification from formatting, login success or a delivery-address phone. A guest Recipient does not need this call.
- **Delivery challenge:** Logistics-only operations conceptually comprise `issue_delivery_challenge(shipment_ref, recipient_authority_ref, purpose=FINAL_DELIVERY)`, `verify_delivery_challenge(challenge_ref, submitted_code)` and a one-time consumption result. The authoritative challenge is bound to one Shipment, one purpose and one authorized Recipient/delegate authority. No numeric parameters, storage fields or API route are selected here.
- **Notification submission:** `send_template(template_key, recipient, variables, idempotency_key, correlation_id)` returns ACCEPTED / REJECTED / UNKNOWN and a provider message reference when available. ACCEPTED means transport submission accepted, not delivered to a human.
- **Delivery status:** `get_delivery_status(provider_message_reference)` returns QUEUED / SENT / DELIVERED / FAILED / UNKNOWN. Provider raw status is restricted diagnostic data, not business authority.
- **Provider callback:** `verify_webhook(raw_body, headers)` authenticates provider origin and returns a normalized event or rejection. Signature verification must use exact raw bytes where the provider supports it; replay protection and durable idempotent event acceptance precede successful acknowledgement.
- **Operational query:** provider health/balance is administrative/operational only and must not block the delivery request path.

### C. End-to-end boundary
1. Logistics verifies that the exact Shipment, Recipient/delegate authority and delivery purpose are eligible before requesting a notification.
2. Logistics creates and retains the authoritative challenge; Notification receives only a template key, minimum recipient destination, rendered variables, idempotency key and correlation reference. The provider does not receive the authoritative challenge record or Custody facts.
3. The Courier separately authenticates. Successful code verification is necessary but insufficient: final proof also matches the recognized current Custody holder and authorized Recipient/delegate and records attributable handoff time/location.
4. Notification submission, operator acceptance, DLR and provider callback never complete a Shipment or VendorOrder.
5. Orders alone owns the commercial shipped → completed guard and must consume the matching Logistics DeliveryProof.

### D. Test-only Mock Provider contract
- A deterministic in-process fake may be used in unit/contract tests to capture submitted template key, redacted destination fixture, variables fixture, idempotency key and correlation ID; it must never make network calls or send real SMS.
- It must support controlled outcomes: accepted, rejected, timeout/unknown, queued, delivered, failed, duplicate callback, invalid signature, replayed callback and out-of-order status observation.
- Repeating the same idempotency key must not create a second logical submission in the fake. A timeout/UNKNOWN test must exercise reconciliation before retry; it must not mint a new challenge.
- Fake delivery state is test fixture data only. It cannot be configured as a production backend, cannot satisfy live provider qualification and cannot simulate a verified phone claim or DeliveryProof.
- Production configuration must fail closed if no real approved provider adapter is configured; there is no automatic fallback from a real provider to Mock.

### E. Security, privacy and unresolved choices
Challenge entropy/length, expiry, attempts, cooldown, per-account/per-number/per-IP limits, abuse response, invalidation, secret hashing, delegate-grant issuer/consent/revocation, recipient data allowlist, retention/deletion, callback timestamp window and provider-specific timeout policy remain OPEN for threat-model and privacy review. Never log OTP values, complete phone numbers, credentials or raw personal provider payloads. Avoid account-enumeration differences. SMS is evidence of possible phone control at verification time, not strong identity proof.

### F. Stage result
Logical ownership and interaction contracts are now specified for review and future implementation planning. No source API was found or newly asserted. No package, module, code, migration, test, CI, account, credential or live SMS was created or executed. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next: complete threat-model decisions and identify the integrated PinMarket deployment boundary for the shared Notification capability; only then prepare bounded implementation and test contracts.

## LOG-788 — FINAL_DELIVERY OTP threat model and security baseline (2026-12-03)

**Stage result: THREAT MODEL AND PROPOSED BASELINE RECORDED / NUMERIC POLICY NOT YET OWNER-APPROVED / NO IMPLEMENTATION AUTHORIZED.** This stage concerns only the Logistics FINAL_DELIVERY challenge. It does not silently establish account-login OTP, phone-verification OTP or tracking OTP policy.

### A. Assets and trust boundaries
Assets: (1) authorized Recipient/delegate authority for one Shipment; (2) challenge secret and one-time consumption state; (3) authenticated Courier identity and CurrentCustody lineage; (4) order-time Recipient destination/contact snapshot; (5) SMS provider credentials and outbound message data; (6) rate-limit and audit evidence. Trust boundaries: buyer/orderer device, guest Recipient, Courier app/session, PinMarket application, Notification service, external SMS provider and mobile operator. SMS delivery and caller-supplied phone possession are not trusted proof of final handoff.

### B. Threats and required controls
| Threat | Required control |
|---|---|
| Online guessing / brute force | Cryptographically secure code generation; strict per-challenge attempts; aggregate limits by Shipment, destination, actor and IP; atomic verification |
| Replay / duplicate submit / concurrent verify | One-time consumption under transaction/compare-and-set semantics; a single successful proof binding; idempotent response handling without a second proof |
| Cross-Shipment or purpose substitution | Bind challenge to exact Shipment, FINAL_DELIVERY purpose, Recipient/delegate authority and challenge generation; never accept tracking/login OTP |
| Recipient/contact substitution | Use immutable order-time Recipient snapshot; changes require an authorized Orders amendment and invalidate outstanding challenge |
| Stolen Courier session / wrong Courier | Independently authenticate Courier and compare against exact recognized CurrentCustody holder at proof time; OTP alone is insufficient |
| Former Courier or custody handoff | Invalidate outstanding challenge on custody-holder change, shipment cancellation/supersession or authority revocation; require fresh authorized challenge |
| SMS interception, SIM swap, recycled number | Treat SMS as a possession signal at that time only; do not elevate it to identity or delegate authority; retain Courier/Custody/handoff proof requirements |
| SMS bombing / cost abuse / denial of service | Layered send limits, cooldown, idempotency, anomaly monitoring and provider spend/throughput guard; do not create indefinite Recipient account lockout |
| Provider timeout / duplicate send | Keep same challenge/code/expiry; reconcile the same idempotency/correlation identity before retry; never mint a new challenge solely because outcome is UNKNOWN |
| Fake/replayed webhook | Authenticate exact raw body/signature; verify timestamp if provider supplies a signed timestamp; deduplicate provider event ID; persist before acknowledge; reject invalid/replayed events |
| Logs, analytics or support leak | Never log OTP, complete phone, API secret or raw personal payload; redact destinations; restrict diagnostic access; audit privileged access |
| Account enumeration | Uniform external response and comparable timing for account/recipient existence; do not reveal whether a number maps to an account |
| Guessable challenge identifier | Use independently random, unguessable challenge references; challenge reference is not a bearer credential |

### C. Recommended starting policy (proposal, NOT approved/frozen)
These are conservative initial values for owner review and threat-model validation, not observed existing behavior:
- Code: 6 decimal digits, including leading zeroes; generate with a cryptographically secure random source. Six digits provide limited entropy, so the attempt and aggregate limits below are mandatory.
- Validity: 5 minutes from first issuance; resend does not extend expiry.
- Verification: at most 5 incorrect attempts for one challenge; the sixth attempt is not evaluated. Increment and consume atomically. Exhaustion invalidates that challenge, not the Recipient's account.
- Resend: 60-second cooldown. Resend the same still-valid code/challenge; do not reset attempts or expiry. A new challenge is generated only after expiry or explicit invalidation and must invalidate the prior challenge.
- Issuance limits: no more than 3 new challenge generations per Shipment in 30 minutes; no more than 5 new challenges per destination in 30 minutes and 10 in 24 hours. Resends of the same challenge do not count as new generations but remain subject to transport/send limits.
- Verification aggregate limits: no more than 10 failed attempts per Shipment in 15 minutes and 20 per destination in 15 minutes. Add a secondary IP limit (initial proposal: 30 verification attempts in 15 minutes) but do not rely on IP alone because of NAT/shared networks.
- Actor/operational limits: apply per-Courier and global provider throughput/spend controls; exact values should be calibrated against real mission volume and provider contract before production.
- Lockout: lock only the exhausted challenge and apply bounded progressive backoff to abusive sources. Do not impose an indefinite phone/account lockout that lets an attacker deny a legitimate Recipient service.
- Resend delivery: retain one challenge identity and code across retries/resends while valid. UNKNOWN provider submission is reconciled before resend. A new challenge must never be created as an automatic timeout workaround.

### D. Secret handling and atomicity
- Generate using an operating-system-backed cryptographically secure random generator; never use timestamps, sequential values or general-purpose non-cryptographic PRNG.
- Store only a keyed HMAC of the code, not plaintext and not a plain unsalted hash. The HMAC input must domain-separate challenge reference, Shipment reference, purpose, authority reference and code; keep the pepper/key in deployment secret storage, version it for rotation, and never commit it.
- Compare in constant time. Keep the code out of URLs, analytics, exception text, traces and application logs. Do not expose it to the Courier client or any party other than the intended Recipient via the approved Notification flow.
- Challenge issuance, attempt increment, expiry check, one-time consumption and successful proof linkage require race-safe transactional enforcement. Concurrent valid submissions must yield at most one consumption/proof.
- Invalidate on Shipment cancellation/supersession, authorized Recipient/contact amendment, delegate-grant expiry/revocation, and CurrentCustody holder change. Exact state transitions remain subject to the physical design.
- Do not retain OTP plaintext after transport submission; provider retention and message-content processing must be covered by vendor terms and privacy review.

### E. Failure behavior
- Provider unavailable: no unverified/manual success and no bypass of final proof. Keep the Shipment incomplete and surface an actionable operational failure.
- Send outcome UNKNOWN: query/reconcile by the same idempotency key/correlation reference; do not rotate code or extend expiry just because the response timed out.
- Delayed/failed SMS: allow bounded resend under the same challenge policy; after expiry issue a new challenge only through the normal authorized path.
- Rate limit exceeded: reject or defer without revealing account existence; record a privacy-safe security event.
- Webhook unavailable/invalid: never treat callback absence as delivery failure or success; status reconciliation is separate and provider transport status never authorizes completion.
- Support/manual intervention: no generic override. Any future exception requires separate attributable, auditable policy and must not fabricate OTP verification or DeliveryProof.

### F. Privacy and retention (OPEN)
Minimize phone and provider data; use a keyed destination fingerprint for rate-limit grouping. Define retention/deletion by data category (challenge metadata, failed attempts, security events, provider message references, delivery receipts and audit proof) only after Iran-specific legal/privacy review and integrated PinMarket policy. Do not choose a blanket retention duration here. Restrict provider payload access and define deletion/backup behavior.

### G. Stage disposition
The threat scenarios, controls and proposed starting values are documented. The numeric baseline is a recommendation for owner approval, not a binding product decision. Delegate-grant issuer/consent/revocation, phone-change process, exact privacy retention, provider callback replay window and actor/global rate-limit calibration remain OPEN. No code, schema, migration, test, CI, provider account, credential or real SMS changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next stage: reconcile the integrated PinMarket Identity/Notification deployment boundary and complete the delegate-authority lifecycle before physical design.

## LOG-789 — DelegateGrant lifecycle and third-party delivery authority (2026-12-03)

**Status: LOGICAL LIFECYCLE DESIGN DOCUMENTED / OWNER POLICY AND SOURCE CONTRACTS OPEN / NO IMPLEMENTATION AUTHORIZATION.** This refines LOG-784 and LOG-788; it is not a physical schema, frozen API or implementation approval.

### A. Governing invariants
Orders owns the immutable order-time Recipient/contact/destination snapshot and authorized amendments. Logistics owns Shipment-scoped delegate authorization, FINAL_DELIVERY challenge lifecycle and DeliveryProof. Orderer, payer, buyer/account holder, Store, Courier or support does not gain Recipient/delegation authority merely from role, payment, account ownership, phone/code possession or physical presence. A DelegateGrant is authority only, never delivery proof. Every Shipment in a multi-Store Order has its own grant/proof chain.

### B. Who may grant
1. Initial Recipient is designated through the Orders-owned order/fulfillment flow and recorded in its immutable snapshot. The orderer acts only within that flow's explicit authority; being orderer does not make them the Recipient.
2. After snapshot commitment, only the current authorized Recipient may initiate a DelegateGrant. A legal/organizational representative may do so only if Orders exposes a separate attributable representative-authority fact; none is currently evidenced.
3. Recipient/authority changes require an Orders-authorized amendment. Logistics rejects stale authority references.
4. No implied grant authority for payer, buyer, Store, Courier, support or anyone who merely knows/controls a phone number.
5. Delegation is one level only; delegates cannot re-delegate or transfer authority.

### C. Grantor proof and consent
Grant creation requires an affirmative, attributable action in a Shipment-scoped Recipient authorization context. For an account Recipient, the account reference must match the Orders snapshot and any phone step-up must rely on an actual verified-phone claim from authoritative Identity/Accounts. Password login and mobile-format validation are insufficient. For a guest Recipient, an authoritative least-privilege guest capability must be bound to the exact Shipment and Recipient snapshot; contact step-up may confirm channel control, but OTP/phone possession alone never creates authority. The explicit grant action within that scoped capability is the authorization fact. Current repository source evidences neither verified-phone provenance nor guest Recipient authority; if required proof is unavailable, self-service delegation is unavailable, with no manual/OTP-only bypass.

### D. Invitation and delegate acceptance
The Recipient creates one pending invitation for one intended delegate/contact and one Shipment. Shared PinMarket Notification transports it only after Logistics authorizes the grantor; Logistics must not implement a parallel sender. The intended delegate must explicitly accept and prove control of the exact nominated contact, bound to the invitation/grant reference. Contact changes require revoking the pending invitation and issuing a new one. Acceptance is separate from FINAL_DELIVERY; if challenge-based, use distinct DELEGATE_ACCEPT and, where needed, DELEGATE_GRANT purposes. Neither is interchangeable with login, tracking or FINAL_DELIVERY. PENDING_ACCEPTANCE grants no delivery, tracking, payment, account or unrelated Order access. Do not reveal whether the delegate contact maps to an existing account; guest delegate support remains subject to Identity qualification.

### E. Recommended V1 scope
One grant = one Shipment, one delegate, FINAL_DELIVERY only, one contact identity, no transfer/re-delegation, no parent-Order-wide authority. At most one pending invitation and one active delegate per Shipment. A pending replacement does not revoke the current active grant; on valid acceptance, the new grant activates and supersedes the previous active grant atomically. Grant expiry is explicit and cannot outlive Shipment cancellation/supersession or completion. Numeric invitation/active-grant validity windows remain OPEN for owner approval and operational calibration.

### F. Lifecycle
States: PENDING_ACCEPTANCE, ACTIVE, CONSUMED, REVOKED, EXPIRED, SUPERSEDED. PENDING_ACCEPTANCE has no authority. ACTIVE requires current Recipient authority and verified explicit acceptance. CONSUMED occurs only with durable successful DeliveryProof creation, not OTP success alone. Grantor and delegate may revoke while pending or active. Terminal states cannot reactivate. Shipment cancellation/supersession or Orders-authorized Recipient/contact/authority amendment invalidates pending/active grants. Delegate contact change requires a new grant. CurrentCustody holder change invalidates the outstanding FINAL_DELIVERY challenge, not the grant itself; Courier replacement does not change Recipient authority.

### G. Final delivery and atomicity
A FINAL_DELIVERY challenge may be issued to a delegate only for an ACTIVE, unexpired grant and current Recipient authority. It binds exact Shipment, purpose, Recipient authority and DelegateGrant. Invitation/acceptance credentials cannot satisfy final delivery. Grant consumption, one-time challenge consumption and append-only DeliveryProof creation form one race-safe logical operation. Proof identifies delegate/grant, independently authenticated Courier, exact CurrentCustody holder/lineage and attributable handoff time/location. Revocation-versus-delivery has one transactional winner: revocation first rejects delivery; proof/consumption first cannot be undone by later revocation. Orders alone owns shipped -> completed and consumes matching Logistics proof.

### H. Audit and privacy
Record attributable creation, invitation reference, acceptance, activation, revocation/withdrawal, expiry, supersession and consumption as append-only lifecycle evidence. Record actor/authority reference, Shipment, grant reference, reason and timestamp; never log OTP, full phone, invitation secret, provider credential or raw personal payload. Invitation reference is unguessable, one-time and scoped but is not a bearer grant; acceptance must also bind intended contact and explicit action. Support may assist through the authorized flow but cannot impersonate either party or bypass proof.

### I. Open decisions and stage disposition
Owner approval/revision remains required for grantor eligibility, explicit delegate acceptance, one-active/one-pending cardinality, one-level delegation and revocation rights. Orders representative/amendment contract, Accounts verified-phone and guest Recipient capability, shared Notification owner/deployment, numeric expiry, Iran-specific privacy retention, physical cardinality/locking, API, ORM and migrations remain open. Logical lifecycle is documented as a proposal, not owner-approved policy or frozen contract. No code, package, endpoint, schema, migration, test, CI, provider account, credential or live notification changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-790 — Recipient Amendment and DelegateGrant / FINAL_DELIVERY conflict model (2026-12-03)

**Status: LOGICAL CONFLICT MODEL DOCUMENTED / ORDERS POLICY AND CROSS-DOMAIN ATOMICITY OPEN / NO IMPLEMENTATION AUTHORIZATION.** This stage builds on LOG-784 and LOG-787..LOG-789. It does not approve who may request an amendment, when Orders may accept one, or a physical/API mechanism.

### A. Authority and command separation
1. Orders remains the sole authority for the current Recipient/contact/destination snapshot and its authorized amendment. Logistics never edits or independently chooses the Recipient.
2. Distinguish (a) amendment request, (b) Orders authorization/validation, and (c) committed authoritative amendment with a new monotonic Recipient snapshot/authority version. Only (c) changes current authority.
3. Buyer/orderer status, payment, account ownership, Store/Courier/support role or possession of an OTP is not by itself permission to amend. Orders must attribute the requester and prove the applicable amendment authority under its own policy. Representative authority must be explicit and source-backed.
4. A rejected, withdrawn, pending or unverified request must not invalidate current grants/challenges or pause a Shipment. This prevents denial-of-service through unauthorized amendment requests.
5. Orders must define eligible actors, permitted amendment fields, timing/cutoff, required consent and whether the Recipient must accept the change. These are OPEN; Logistics must not invent them.

### B. Commit effects and event contract
After Orders commits an amendment, it publishes an attributable, versioned, idempotent fact for the exact order/fulfillment generation and Shipment scope, including prior/new authority version references, effective sequence/time and amendment reference. Avoid copying unnecessary personal data into Logistics; resolve the current authorized snapshot through the approved Orders contract.
On acceptance of that authoritative fact, Logistics must:
- mark all PENDING_ACCEPTANCE and ACTIVE DelegateGrants tied to the prior Recipient authority as invalid/superseded (terminal lifecycle evidence; never silently reactivate);
- invalidate every outstanding FINAL_DELIVERY challenge bound to the old Recipient authority/version, including challenges whose OTP has been issued but not yet used;
- reject stale grant creation, delegate acceptance and final-delivery verification against the old version;
- retain historical grants/challenges/proofs as audit history without rewriting prior facts.
The amendment does not itself reassign Mission, Assignment, Courier or physical Custody. It changes recipient authority only. If the new authority cannot be reliably obtained/confirmed, final delivery fails closed pending reconciliation; no fallback to the old OTP or delegate is allowed.

### C. In-flight courier and operational response
A committed amendment received while a Courier is en route or holds Custody blocks final delivery under the old authority. It does not silently cancel Assignment, transfer Custody, or fabricate a return. Operations must follow the existing exception/reconciliation and safe-contact process; any new pause/hold state or courier rerouting policy requires a separate approved design. A new challenge may be issued only after the current Orders authority version is confirmed and a valid new Recipient/delegation context is established.

### D. OTP and DelegateGrant binding
Every FINAL_DELIVERY challenge must bind the exact Shipment, purpose, current Recipient authority/snapshot version, and (when delegated) exact ACTIVE DelegateGrant reference/version. Issuing an OTP before amendment does not preserve its validity. Committing an amendment invalidates the old challenge regardless of its nominal expiry or whether the SMS was delivered. A challenge for a direct Recipient cannot satisfy a delegate grant, and vice versa. DELEGATE_GRANT / DELEGATE_ACCEPT remain distinct purposes and cannot satisfy FINAL_DELIVERY.

### E. Race and single-winner rule
The logical winner is determined by authoritative commit order, not client request time, SMS delivery time, courier arrival time or eventual event arrival:
- If the Orders amendment becomes authoritative before the final DeliveryProof commit, proof against the old Recipient version is rejected.
- If a valid DeliveryProof is durably committed first against the then-current authority, a later amendment cannot retroactively erase or reassign that completed handoff. Subsequent correction/dispute is a separate Orders/support process and must preserve the original proof.
- If amendment and proof overlap, the cross-domain contract must provide a linearizable authority check/fencing rule so both cannot commit as valid against conflicting versions. A delayed/out-of-order event must not resurrect an older version; consumers apply only monotonic versions and deduplicate by event/amendment identity.
This is a logical consistency requirement only. The actual transaction, lock, shared database, synchronous query or outbox/inbox mechanism is NOT selected. If the platform cannot establish the winner reliably, final delivery must fail closed rather than assume either operation won.

### F. Multi-Store and lifecycle boundaries
An amendment is applied only to the exact affected fulfillment/Shipment scope defined by Orders; a Parent Order edit must not implicitly overwrite every VendorOrder/Shipment recipient. Every Shipment retains an independent authority version, challenge, grant and DeliveryProof chain. Orders must state whether one amendment fans out to multiple Shipments and provide explicit per-Shipment effects.
A completed DeliveryProof is immutable. Recipient amendment after completion cannot consume, revoke or rewrite a proof; it enters a separate dispute/correction path. Shipment cancellation/supersession continues to invalidate pending/active grants and challenges under LOG-789.

### G. Open decisions and disposition
OPEN: Orders amendment eligibility/cutoff/consent policy; source contract and event delivery/version guarantees; multi-Store scope semantics; in-flight Courier operational exception; Identity/guest authority re-establishment for the new Recipient; cross-domain linearization and recovery; privacy/audit retention; API, schema, locking and migrations. No numeric time window or physical mechanism is selected.
No code, package, endpoint, schema, migration, test, CI, provider account, credential or live notification changed/run. LOG-790 does not close OP-20..OP-24/35, does not approve Contract Freeze or Physical Design Freeze, and grants no Implementation Authorization.

## LOG-791 — Orders Recipient Amendment source qualification (2026-12-03)

**SOURCE QUALIFICATION COMPLETE FOR CURRENT MAIN / NO AMENDMENT CAPABILITY OR OWNER POLICY EVIDENCED / NO IMPLEMENTATION AUTHORIZATION.**

Inspected the current default-branch source of `reza-7367/pinmarket-product` (main; latest inspected commit `1e0a46d5f47fc2f76c32cdeab16694a169a1d576`), including:
- `orders/models.py` blob `90f5543c55097bd0f0433627b7ec4b8ae1558178`: Order stores recipient first/last name, phone, free-form address, optional coordinates and a nullable buyer/user FK; VendorOrder references the parent Order.
- `orders/views.py` blob `085b090a5c066e430bf5e042f2a9666b5bab1b3d`: supported checkout is login-required and creates a new Order from checkout input; no post-creation Recipient amendment handler was found in the inspected Orders routes/views.
- `orders/forms.py` blob `f87ad983146290c4f6120b9318c0e2fd195517bc`: OrderCreateForm exposes recipient/contact/destination only for order creation. Saved UserAddress data is copied into the new Order.
- `orders/urls.py` blob `323168bfac3176794b82d787a10d3bd93a6ddf67`: registered routes include create, track, payment, status, list and detail; no recipient-amendment route.
- `accounts/models.py` blob `ffccadd21902fab84ca337c4117e8b2fe57fb8ec`: User.mobile is login identity; no verified-phone provenance/claim field was found in this model.
- `accounts/views.py` blob `00aac653f57379ffe5e7d76bdc0c531f83aca49c`: user can edit their own UserAddress, but that is an address-book mutation, not an amendment to an existing Order snapshot.

### Verified findings
1. Recipient identity/contact is distinct from buyer identity in checkout: the buyer is authenticated, but the form accepts recipient name and phone independently.
2. A saved address is copied into the Order at creation. Later edits to UserAddress do not, in the inspected source, mutate the already-created Order.
3. No supported Orders command/endpoint, authorization policy, eligibility window, cutoff, consent protocol, amendment event/version, audit record or multi-VendorOrder fan-out rule for changing a committed Order Recipient was evidenced.
4. The nullable Order.user model field is not evidence of supported guest checkout: the inspected order_create view is login_required.
5. The inspected Accounts User model proves mobile login identity/format, not verified possession or recipient authority.

### Consequences for Logistics
- Do not treat buyer/orderer, store staff/owner, Courier, support or OTP possession as authority to amend Recipient.
- Do not invent an amendment endpoint, time window, cutoff, consent or post-payment/post-dispatch eligibility.
- Current source has no verified amendment command to consume. LOG-790's versioned committed-amendment behavior remains a required future cross-domain contract, not a currently available event.
- Until Orders provides an attributable authorized amendment fact, Logistics must continue using the last valid committed recipient snapshot and fail closed on conflicting/unverifiable authority; a mere request must not revoke grants or OTPs.
- Any future source change must define whether amendment is Order-wide or scoped to one/more VendorOrders/Shipments, and preserve the existing historical snapshot/proof.

### Open owner/source requirements
Orders owner must specify eligible requester(s), whether buyer can amend and under what authority, allowed fields, state/time cutoff, recipient consent/acceptance, pre/post-payment and pre/post-dispatch behavior, exact per-VendorOrder fan-out, audit/history, idempotent monotonic versioned event and correction/dispute path after completed proof. Identity must separately qualify verified-phone and guest/recipient capability. These remain OPEN; no policy decision is inferred.

Read-only source inspection only. No Product repository files changed. No Logistics code, endpoint, model, schema, migration, test, CI or provider integration changed/run. LOG-791 does not close OP-20..OP-24 or OP-35 and does not approve Contract Freeze, Physical Design Freeze or Implementation Authorization.


## LOG-792 — Recipient Authority Amendment: owner decision package (2026-12-03)

**Stage status: OWNER DECISION PACKAGE PREPARED / OWNER INPUT REQUIRED / NO NEW POLICY APPROVED / NO IMPLEMENTATION AUTHORIZED.**

This bounded stage is prepared solely from the canonical Logistics documents and the already-recorded logical requirements in LOG-784 and LOG-787..LOG-790. No other repository or external source was consulted. Its purpose is to identify the decisions Logistics needs from the owner of the order/fulfillment authority before any amendment-consumption contract can be frozen. It does not claim that an amendment command, endpoint, event or source capability currently exists.

### A. Non-negotiable Logistics invariants already recorded

1. The order/fulfillment authority remains the sole owner of the current Recipient/contact/destination snapshot and any committed amendment. Logistics must not edit, infer or independently select a Recipient.
2. A request, draft, pending approval, rejected or withdrawn request is not an amendment. Only a committed authoritative change may advance Recipient authority.
3. A committed change must be attributable, monotonic, idempotent and scoped to the exact affected fulfillment/Shipment(s).
4. A stale Recipient authority version cannot create/accept a DelegateGrant or complete FINAL_DELIVERY. All outstanding old-version final-delivery challenges, including issued-but-unused challenges, become invalid after the authoritative change is accepted.
5. A Recipient amendment does not silently transfer Courier Assignment or physical Custody. If authority cannot be confirmed, final delivery fails closed and enters an explicitly authorized reconciliation path.
6. A completed DeliveryProof is immutable. Any post-completion correction/dispute is a separate process.
7. A parent-order change must not silently fan out to every Shipment. Each Shipment retains its own authority version, grant, challenge and proof chain.
8. The cross-domain race must have one reliable winner. If the contract cannot establish whether amendment or DeliveryProof committed first, Logistics fails closed.

### B. Owner decisions required

The following are requests for explicit owner decisions. Recommendations are not binding decisions.

| ID | Decision required from owner | Bounded choices / clarification | Architecture recommendation (not approved) |
|---|---|---|---|
| RA-01 | **CLOSED — OWNER APPROVED (LOG-793).** Current Recipient, buyer/orderer, and explicitly authorized representative may each initiate a request. Request initiation is not approval or commitment. | The authoritative order/fulfillment source validates attributable authority for the exact scope and controls acceptance/commit. | Approved: allow all three categories to request, but do not infer authority from role/status alone; Logistics consumes only a source-committed authoritative amendment. |
| RA-02 | **CLOSED — OWNER APPROVED (LOG-794).** All four fields may be requested for amendment: Recipient name, contact/phone, destination address and destination coordinates. | Field-specific validation; new contact validation; address and coordinates must be mutually consistent; destination changes must be checked against serviceability. Request eligibility/commit remains source-owned. | Approved with independent field validation and paired address/coordinate consistency. No unrestricted whole-snapshot replacement; authority and commit remain source-controlled. |
| RA-03 | At which lifecycle points is amendment allowed? | Before/after payment; before/after Store acceptance; during preparation; after Courier assignment; after pickup/Custody; after delivery/completion. Define exact cutoff states. | Standard amendment before pickup/handoff; after recognized Courier Custody only through a separately approved Operations exception; after completed proof only through dispute/correction, never by rewriting the completed delivery. |
| RA-04 | Is acceptance by the new Recipient mandatory? | Always; only when identity/contact changes; or another explicit condition. Specify how consent is attributed. | Require explicit acceptance when the amendment changes the person who is entitled to receive the Shipment. Phone verification alone is not consent or authority. |
| RA-05 | What is the amendment scope in multi-Store orders? | Parent Order-wide; selected VendorOrder(s); selected Shipment(s); or explicit fan-out set. Define partial acceptance/failure. | Make the committed change explicitly Shipment-scoped (or carry an exact list of affected Shipments); never infer all-children fan-out from a parent edit. |
| RA-06 | What happens when a Courier is en route or already holds Custody? | Hold/pause; continue to safe reconciliation; return; reroute; or another approved operational path. State who may authorize it. | Invalidate old Recipient authority for final delivery, preserve actual Assignment/Custody facts, and require an Operations-approved reconciliation path. Do not silently reassign, transfer Custody or fabricate a return. |
| RA-07 | What audit and retention rules apply? | Required actor/authority evidence, reason codes, consent evidence, old/new versions, timestamps, retention period and access roles. | Store attributable references and immutable version history; minimize copied PII; never log OTPs, secrets or unnecessary raw contact data. Retention duration and legal basis require owner approval. |
| RA-08 | What authoritative event guarantees must be supplied? | Event identity, amendment identity, scope, prior/new monotonic versions, commit sequence/time, idempotency, ordering/replay, delivery/recovery and source-of-truth read semantics. | Emit only after commit; include exact scope and version transition; consumers deduplicate and apply monotonic versions only. Do not treat arrival time as commit order. |
| RA-09 | How are post-completion disputes handled? | Identify the owner, authorized actors, evidence, correction semantics and whether any commercial status correction is possible. | Preserve the original DeliveryProof and its authority version permanently; use a separate append-only dispute/correction record and never mutate the historical proof. |

### C. Minimum logical event envelope Logistics needs

This is a requirements list, not an API schema or frozen payload:
- stable event identity and amendment identity;
- exact order/fulfillment generation and explicit affected Shipment references;
- prior and new monotonic Recipient-authority version references;
- authoritative commit sequence/time (not merely request time or message arrival time);
- attributable actor and authority-evidence references;
- allowed-field change classification and reason/consent references where applicable;
- idempotent replay identity and an authoritative way to confirm the current version;
- no unnecessary Recipient PII, OTP, secret, or raw personal payload copied into Logistics.

The owner/source must also define how Logistics can safely establish the amendment-versus-DeliveryProof winner. An asynchronously delivered event alone is not proof of the original commit ordering. A synchronous fenced authority check, shared transactional boundary, or another source-approved mechanism remains a design choice; none is selected here.

### D. Explicitly not decided or authorized by LOG-792

No actor policy, field policy, lifecycle cutoff, consent rule, multi-Store fan-out rule, retention period, API, event schema, transaction/locking mechanism, database model, migration, endpoint, code, test, CI, provider integration or deployment behavior is approved by this record. No Contract Freeze, Physical Design Freeze or Implementation Authorization is granted.

### E. Owner coordination gate

**Owner input is required before this contract can be frozen.** RA-01 was resolved by owner approval in LOG-793. Resolve RA-02 through RA-09 next. Until those decisions are explicit, Logistics preserves the last confirmed Recipient authority and rejects stale or unverifiable final-delivery authority. Existing LOG-790 race and invalidation invariants remain the logical safety baseline; this package does not replace them.


## LOG-793 — Owner decision RA-01: amendment request initiators (2026-12-03)

**OWNER APPROVED.** The Product Owner approves all three actor categories as eligible to initiate a Recipient-amendment request: (1) the current Recipient, (2) the buyer/orderer who placed or registered the order, and (3) an explicitly authorized representative. This permission is limited to initiating a request; it does not confer approval authority or the power to commit an amendment.

The authoritative order/fulfillment source must validate the requester's attributable authority for the exact order/fulfillment scope and decide whether the request may be accepted and committed. Buyer status, account ownership, payment, Store/Courier/support role, phone possession or OTP alone must not be treated by Logistics as sufficient amendment authority. Logistics consumes only the source's committed, authoritative amendment fact; pending, rejected, withdrawn or otherwise uncommitted requests do not change Recipient authority or invalidate grants/challenges.

RA-01 is CLOSED by owner decision. RA-02..RA-09 remain OPEN. This decision does not approve an amendment endpoint/event, field policy, cutoff, consent rule, fan-out, audit retention, API/schema, physical mechanism or implementation. No code, schema, migration, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-794 — Owner decision RA-02: amendable Recipient fields (2026-12-03)

**OWNER APPROVED.** All four Recipient/destination fields may be requested for amendment: (1) Recipient name, (2) Recipient contact/phone, (3) delivery address, and (4) destination coordinates. Their validation rules are field-specific rather than one unrestricted snapshot replacement. A changed phone/contact requires its own validation; address and coordinates must describe the same destination; and a destination change must be checked for Logistics serviceability before the authoritative source commits it. The approval does not bypass RA-01 requester authority, source-owned acceptance/commit, lifecycle cutoff, any required new-Recipient consent, or Shipment-scope rules.

RA-02 is CLOSED by owner decision. RA-01 and RA-02 are CLOSED; RA-03..RA-09 remain OPEN. No API, payload schema, physical data model, migration, endpoint, code, test, CI or provider integration is approved or changed. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-795 — Recipient Amendment RA-03 owner decision (2026-12-03)

**OWNER APPROVED.** The normal Recipient Amendment window opens after Order creation and closes at the verified physical handover of the package from Store to Courier for the affected Shipment. Payment completion, Store acceptance/preparation, Courier assignment and Courier en-route status do not by themselves close the normal amendment window.

If a Courier has already been assigned or is en route, an accepted amendment must be re-qualified against the active Mission/Assignment and operational feasibility; it must not silently alter an in-flight instruction. After physical Store-to-Courier handover, a normal amendment is prohibited. A post-handover exception may be considered only through an explicit Operations-controlled exception path with authorization, feasibility/safety review and audit; it is not a routine Recipient amendment. After confirmed delivery completion, Recipient amendment is prohibited; any correction or complaint belongs to a separate dispute/record-correction process and must not rewrite immutable delivery evidence.

RA-03 is CLOSED by owner decision. RA-01..RA-03 are CLOSED; RA-04..RA-09 remain OPEN. This is a logical policy decision only: no endpoint, payload, schema, migration, code, test, CI or provider integration is approved or changed. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-796 — Recipient Amendment RA-04 owner decision (2026-12-03)

**OWNER DECISION — DEFERRED FROM V1.** A separate consent/acceptance workflow for a newly named Recipient or changed Recipient contact is not required in V1. Keep the amendment flow minimal; do not add a new-Recipient approval step, challenge, endpoint or state machine solely for this purpose.

This deferral does not waive the existing requirements: the amendment requester must still be authorized under RA-01; the authoritative order/fulfillment source alone validates and commits accepted amendments; changed contact data remains subject to the ordinary field-specific validation already required by RA-02; and FINAL_DELIVERY authority/proof controls remain unchanged. No inference of Recipient consent may be made from the mere absence of a separate consent workflow. Revisit explicit new-Recipient consent in a later version if operational, privacy, security or legal evidence requires it.

RA-04 is CLOSED for V1 scope as DEFERRED. RA-01..RA-04 are closed for V1; RA-05..RA-09 remain OPEN. Logical scope decision only: no API, payload, schema, migration, code, test, CI or provider integration is approved or changed. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-797 — Recipient Amendment RA-05 owner decision: Shipment scope (2026-12-03)

**OWNER APPROVED.** For a multi-Store Order, a Recipient Amendment applies by default only to the specific affected Shipment. It must not automatically fan out to other Shipments or Stores belonging to the same parent Order. The authoritative order/fulfillment source must identify the exact affected Shipment scope in any committed amendment fact consumed by Logistics.

This decision is consistent with the existing Shipment-scoped Recipient authority/version model: authority changes, grant/challenge invalidation and operational re-qualification are limited to the explicitly identified Shipment(s). A broader multi-Shipment change would require explicit scope rather than being inferred from a parent-Order edit. This default does not itself define a bulk-amendment feature or authorize parent-order fan-out.

RA-05 is CLOSED by owner decision. RA-01..RA-05 are closed for V1 (RA-04 deferred); RA-06..RA-09 remain OPEN. Logical policy decision only: no API, payload schema, event guarantee, physical data model, migration, endpoint, code, test, CI or provider integration is approved or changed. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-798 — Recipient Amendment RA-06 owner decision: in-flight Courier and custody handling (2026-12-03)

**OWNER APPROVED.** Before package handover to the Courier, preserve the existing Mission and Assignment; re-qualify the accepted amendment against the active Mission/Assignment, revised destination and operational feasibility. Never silently replace an in-flight instruction.

After physical Store-to-Courier handover, the normal amendment window remains closed under RA-03. If a separately authorized post-handover Operations exception is considered, stop delivery to the former Recipient/destination. The Courier retains the package and current operational responsibility pending an authorized Operations decision-maker. Only that authorized decision-maker, after safety and feasibility review, may approve continuation to the amended destination, a controlled route change, or return of the package. No automatic reassignment, Custody transfer, route change or return is permitted. Record the decision-maker, authority, rationale, review and resulting actions in an auditable manner.

This does not reopen the normal amendment window or authorize an endpoint, event, schema, state machine or implementation. Assignment and physical Custody remain explicit until a separately authorized transition is evidenced. RA-06 is CLOSED for V1; RA-01..RA-06 are closed (RA-04 deferred); RA-07..RA-09 remain OPEN. No code, schema, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-799 — Recipient Amendment RA-07 owner decision: audit and retention policy (2026-12-03)

**OWNER APPROVED FOR V1, WITH RETENTION DURATION DEFERRED.** The owner approved the following audit principles for Recipient Amendment and related Operations exception handling:

1. Preserve attributable requester identity, requester category/authority and a reference to the evidence supporting that authority.
2. Record the prior and resulting Recipient-authority versions, relevant event/decision timestamps, amendment reason, validation/review outcomes, decision result, responsible decision-maker and authority reference.
3. Record the Operations disposition and the rationale/review evidence where a post-handover exception is considered, together with resulting operational actions.
4. Keep audit history append-only and tamper-evident in its eventual implementation; do not rewrite historical handover, Assignment, Custody or DeliveryProof facts.
5. Do not place OTPs, passwords, secret keys, authentication credentials or unnecessary raw personal/contact data in application logs. Store only the minimum attributable references and data needed for the approved purpose.

**Deferred:** No exact retention period, deletion schedule or legal basis is selected by this decision. These require review against applicable legal/regulatory obligations and the platform's approved data-retention policy before physical design or implementation.

This decision defines logical audit requirements only. It does not select a storage model, audit technology, cryptographic mechanism, schema, endpoint, event envelope, access-control matrix or implementation. RA-07 is CLOSED for V1 subject to the explicit retention-duration deferral. RA-01..RA-07 are closed for V1 (RA-04 deferred; RA-07 retention duration deferred); RA-08..RA-09 remain OPEN. No code, schema, migration, endpoint, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.



## LOG-800 — Recipient Amendment RA-08 owner decision: event guarantees (2026-12-03)

**OWNER APPROVED FOR V1 — LOGICAL GUARANTEES ONLY.** Any future committed Recipient Amendment fact consumed by Logistics must satisfy all seven guarantees:

1. Carry a unique event identifier so duplicate delivery can be recognized.
2. Identify the exact Amendment and affected Shipment scope.
3. Make the prior and resulting Recipient-authority versions explicit and comparable.
4. Be published/eligible for consumption only after the authoritative source has committed the amendment.
5. Support idempotent consumption so replay cannot apply the same amendment more than once.
6. Preserve authoritative commit ordering; message arrival time alone is not a valid ordering authority.
7. Allow Logistics to reconcile uncertainty by querying the authoritative source for the current committed version/state.

These are logical acceptance requirements, not a selection of transport, broker, outbox, API, schema, payload envelope, version representation, fencing/CAS mechanism, retry policy or storage technology. Those physical and contract details remain for the later source/consumer contract and physical-design stages.

RA-08 is CLOSED for V1. RA-01..RA-08 are closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis deferred); RA-09 remains OPEN. No code, schema, migration, endpoint, event implementation, test, CI or provider integration changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.



## LOG-801 — Recipient Amendment post-delivery correction and dispute policy (2026-12-03)

**OWNER APPROVED FOR V1 — RA-09 CLOSED.** After a Shipment has a recorded delivery, the normal Recipient Amendment path is closed. Post-delivery handling is separated into two independent concepts:

1. **Correction Record:** for correcting administrative or informational errors. It references the original record and affected Shipment, records the prior and corrected information, reason, requester, authorized reviewer/decision and timestamp, and never overwrites the original order, event, handover, Custody or DeliveryProof history. A correction is not proof of a recipient identity change or of delivery to another person.
2. **Dispute Case:** for claims such as non-receipt, delivery to an allegedly unauthorized person, or disagreement with recorded delivery. It references the original Shipment and DeliveryProof. Opening a dispute does not roll back delivery status, delete/invalidate the DeliveryProof or rewrite historical evidence. Authorized Operations reviews available evidence and records a separate outcome: SUBSTANTIATED, REJECTED or INCONCLUSIVE/UNRESOLVED.

The buyer, current Recipient or an explicitly authorized representative may submit a correction request or dispute; submission is not acceptance. Final disposition belongs to an authorized Operations authority, not solely to the Courier or Store. A dispute outcome may inform later support or commercial handling, but compensation, refund, liability allocation and financial remedies are outside RA-09 and require separate policy decisions.

No numeric filing window, case-retention period or legal conclusion is set here; these require applicable legal/regulatory and approved platform-policy review. Correction, Dispute and Recipient Amendment remain distinct concepts. This is a logical policy only: no model, table, field, endpoint, workflow engine, event, evidence technology or implementation is selected.

RA-01..RA-09 are now closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis deferred). Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. No code, schema, migration, endpoint, test, CI or provider integration changed/run.



## LOG-802 — Recipient Amendment cross-decision reconciliation (2026-12-03)

**RECONCILIATION FINDINGS — NO NEW OWNER POLICY DECISION / CONTRACT FREEZE NOT APPROVED.** A cross-read of owner decisions RA-01..RA-09 (LOG-793..LOG-801), the pre-existing LOG-790 stale-authority/final-delivery race invariants, and the Orders source qualification (LOG-791) found no direct contradiction among the approved owner policies. The policies form a coherent logical baseline: request initiation is distinct from source approval/commit; only committed source facts advance Shipment-scoped authority; normal changes stop at verified physical handover; post-handover handling is an Operations exception; post-delivery correction/dispute never rewrites DeliveryProof.

Four blocking contract gaps remain before a source/consumer contract can be proposed for freeze:

1. **Order-to-Shipment authority mapping:** the inspected Orders source stores recipient attributes on the parent Order and exposes no evidenced post-creation amendment capability or versioned event, while V1 policy requires exact Shipment-scoped amendments. Orders must define the authoritative Shipment-level scope/snapshot mapping and how a parent-owned source record represents an amendment affecting one Shipment without implicit sibling fan-out. This is a source capability gap, not permission to change another repository in this stage.
2. **Amendment-versus-DeliveryProof linearization:** LOG-800 event ordering/idempotency/reconciliation does not by itself close the LOG-790 concurrent commit race. The future source/consumer contract must establish one authoritative durable winner between amendment commit and final DeliveryProof creation; delayed event arrival cannot decide the winner. If a safe cross-domain fencing/current-version guarantee cannot be established, final delivery must fail closed.
3. **Destination serviceability qualification:** Logistics must qualify a changed destination before the authoritative source commits it. The contract still needs a freshness/validity rule and a way to bind the Logistics qualification to the exact Shipment, destination/version and source commit attempt, preventing stale or substituted qualification from authorizing commit.
4. **Post-handover exception authority:** RA-06 allows an authorized Operations disposition after handover, but the contract must define how an approved continue/reroute/return disposition relates to authoritative Recipient authority/version and final-delivery proof. Operations must not silently bypass Orders ownership, mutate historical custody, or create an unversioned alternate Recipient authority.

Additional boundary clarification: post-delivery Correction Records are additive annotations/corrections with references; they do not directly overwrite Orders-owned facts. Any correction to an Orders-owned fact must be represented/accepted by its authoritative owner while preserving the original historical value. Dispute adjudication remains an Operations responsibility; financial remedies remain out of scope.

These are unresolved contract-design requirements, not new owner decisions. No API, event envelope, payload, database schema, transaction/lock/fencing mechanism, endpoint, model, migration, code, test, CI, provider integration or deployment behavior is selected or authorized. RA-01..RA-09 remain closed for V1 with their documented deferrals. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO. Next gate: resolve the four contract gaps and produce a source/consumer logical contract for review.



## LOG-803 — Proposed logical mapping: Parent Order recipient intent to Shipment authority (2026-12-03)

**PROPOSAL FOR OWNER REVIEW — NOT AN OWNER-APPROVED POLICY OR FROZEN CONTRACT.** To reconcile the existing parent-Order recipient fields with RA-05's exact Shipment scope, recommend the following logical ownership model:

1. Recipient data captured at checkout remains the Parent Order's original order-level recipient intent/snapshot. It is not a mutable shared pointer that continuously governs every child Shipment after fulfillment partitioning.
2. When the authoritative Orders/fulfillment source establishes each fulfillment unit/Shipment scope, it establishes an independent initial Recipient-authority snapshot/version for that exact scope, derived from the Order's initial recipient intent unless an explicitly authorized change applies.
3. Each Shipment has its own independently versioned Recipient-authority history in the authoritative source. A committed amendment targets one exact Shipment scope and advances only that scope's version. Sibling Shipment snapshots/versions remain unchanged unless a separately authorized future multi-Shipment scope explicitly identifies them.
4. Logistics maps its operational Shipment to the corresponding authoritative source fulfillment/Shipment reference and consumes only that source's committed snapshot/version. Logistics' local representation is a consumer projection, not a competing authority or amendment command source.
5. A request may be initiated before the exact Shipment scope exists, but it must not be committed/published as a Shipment amendment or advance Logistics authority until the source can identify the exact affected Shipment scope. The source must define the stable scope identity and mapping; no specific identifier/table/1:1 physical relationship is selected here.
6. Parent Order checkout data remains historically attributable as originally submitted. A Shipment-scoped amendment does not rewrite that original Order snapshot. Conversely, a later parent-level display/edit must not silently overwrite already-established Shipment authority snapshots.

**Why this is recommended:** it preserves the existing checkout record, satisfies RA-05's no-implicit-fan-out rule, permits different recipients/destinations for different Store shipments, and maintains Orders as the sole owner of committed recipient authority. It also avoids making Logistics the authority for recipient changes.

**Open owner/contract confirmation required:** confirm that the Parent Order fields are the immutable-at-checkout baseline and that the authoritative Orders/fulfillment source will own independent Shipment-scoped authority snapshots/versions and stable scope mapping. This proposal does not assert that the current Orders implementation already supports this capability; LOG-791 found no post-creation amendment capability or versioned event in the inspected revision.

No physical table, column, identifier, API, event envelope, payload, endpoint, relation, transaction, migration, code or implementation is selected or authorized. LOG-803 is a recommendation awaiting owner confirmation; LOG-802's four blockers remain open and all freeze/implementation gates remain NO-GO.


## LOG-804 — Recipient Amendment scope reduced for V1 (2026-12-03)

**OWNER-APPROVED SCOPE DECISION / V1 SIMPLIFICATION / ADVANCED AMENDMENT WORKSTREAM DEFERRED / NO IMPLEMENTATION AUTHORIZATION.**

The owner approved reducing the Recipient Amendment scope because the full RA-01..RA-09 package and LOG-802/LOG-803 contract work would add disproportionate complexity to the initial release.

**V1 minimum policy**
1. Orders remains the sole authoritative owner of order and Recipient facts; Logistics must not create a competing editable Recipient authority.
2. Checkout-time Recipient details are the baseline delivery instruction.
3. A narrow correction before verified physical Store-to-Courier handover may be supported only if Orders can supply the authoritative current instruction. A changed destination requires a basic Logistics feasibility/serviceability recheck.
4. After verified handover, normal Recipient changes are closed. Any necessary exception is manual, Operations-authorized and minimally audited; preserve the current Courier's Custody and do not silently rewrite handover, Custody or DeliveryProof history.
5. If the authoritative current instruction cannot be established, do not apply the change.

**Deferred beyond V1**
- Post-delivery Correction Record and Dispute Case workflows (RA-09).
- Elaborate per-Shipment Recipient authority snapshots/version histories and the LOG-803 mapping proposal as a V1 requirement.
- Dedicated amendment event ordering, fencing, replay/reconciliation and related cross-domain race protocol (LOG-802 blockers).
- Extensive amendment audit schema, retention/deletion schedule and legal-basis workflow (beyond a minimal attributable operational record where an exception is handled).
- Any dedicated consent/acceptance workflow remains deferred; existing FINAL_DELIVERY safeguards are unchanged.

**Supersession and historical status:** LOG-804 supersedes earlier statements in LOG-796..LOG-801 that described the advanced RA package as V1 commitments. Those decisions remain valid historical/future design inputs but are not requirements to implement in V1. LOG-802's four blockers are no longer V1 blockers. LOG-803 remains an unapproved proposal and is deferred; it must not be treated as accepted or implemented. No Orders capability is assumed to exist. No API, schema, model, event, migration, code, test, CI or provider integration is authorized or changed by this decision.


## LOG-805 — OP-18 V1 emergency override scope proposal (2026-12-03)

**STATUS: PROPOSED / NOT OWNER-APPROVED / NO IMPLEMENTATION AUTHORIZATION.**

Proposal: simplify OP-18 for V1 by retaining the bilateral authenticated RELEASE + RECEIPT as the sole Custody-transfer mechanism. A one-sided, conflicting or unknown handoff remains REVIEW_REQUIRED; the previously recognized Courier remains canonical. Operations may inspect, coordinate, record escalation and prevent unsafe onward progression through existing controls, but may not manually advance canonical Custody without bilateral assertions. Timeout, GPS, Assignment acceptance, elapsed SLA or Operations request never substitutes for the missing assertion.

Defer beyond V1: dedicated emergency override permission source/matrix; evidence admissibility and adjudication workflow; maker-checker approval; immutable manual-resolution record; and alternate/manual Custody-transfer lineage that would need to coexist with the current model and PostgreSQL trigger guards.

**Rationale:** the override is an exceptional recovery workflow, not required for the normal V1 store-to-customer path. Building it now would require additional authority, evidence, audit, separation-of-duties and database-integrity mechanisms. The existing fail-closed behavior preserves a clear Custody truth and avoids falsely assigning the package to a receiver without corroboration.

**Important:** this proposal does not supersede the Product Owner's OP-18 policy approved on 2026-12-02. That decision explicitly allows manual Operations reconciliation after independent supporting evidence and requires authority/evidence/immutable audit/separation-of-duties verification before enabling it. Only an explicit owner decision can defer that capability beyond V1. No model, schema, API, endpoint, migration, code, test, CI or implementation is authorized by LOG-805.


## LOG-806 — OP-14 Assignment/Custody boundary evidence (2026-12-03)

**TEST ADDED / EXECUTION AND CI PENDING / OP-14 PARTIAL / NO DELIVERY IMPLEMENTATION AUTHORIZATION.**

Added a regression proving that a newly accepted receiving Assignment for a Shipment does not transfer physical Custody. Given Courier A as the initial recognized holder and Courier B as the accepted receiving Assignment holder, B cannot initiate a subsequent handoff as current holder; the attempt is rejected, no Handoff or Transfer is created, and A remains canonical. The test is `logistics/tests/test_courier_custody_handoff.py::CourierCustodyHandoffTests.test_new_receiving_assignment_does_not_take_custody_or_authorize_its_courier`; commit `cccc3fb2c81cd92d17ee5ff1dadc454c310b721e`.

The repository still has no DeliveryProof model, service, API or delivery-specific tests (confirmed by the implementation-status audit). Therefore the other half of OP-14—proving that a non-holder Assignment Courier is denied final delivery until bilateral handoff completes—cannot yet be tested against a supported path. Keep OP-14 PARTIAL; do not mark PASS. No test execution, CI, model, schema, migration, endpoint or delivery implementation is claimed.


## LOG-807 — OP-15..OP-19 REVIEW_REQUIRED audit evidence (2026-12-03)

**SOURCE AUDIT COMPLETE FOR THE NORMAL REVIEW-STATE BOUNDARY / REGRESSION ADDED / EXECUTION AND CI PENDING / NO POLICY CHANGE.**

The supported handoff service accepts Courier assertions only while PENDING and only from the exact named releasing/receiving Courier. A Transfer requires both independently authenticated RELEASE and RECEIPT assertions plus matching Shipment/predecessor lineage. Existing PostgreSQL raw-SQL tests reject Assertion and Transfer insertion while REVIEW_REQUIRED. Added a service-level test proving that both named Couriers are rejected from a REVIEW_REQUIRED handoff, no assertion or Transfer is created, and the prior recognized Custody holder remains canonical. Test commit `d16f4fdf40901d3666b357d4dc80d8101b698e5b`; execution/CI pending.

The defensive conflicting-same-kind branch is not reachable via supported authenticated writes given exact actor binding, deterministic digest, uniqueness on (handoff, kind) and locked serialization. No new write/repair path is authorized or needed by this evidence. OP-18 owner-approved manual Operations reconciliation remains unimplemented pending its own authority/evidence/immutable-audit/separation-of-duties design; LOG-805 remains a proposal only. OP-15..OP-19 remain PARTIAL/OPEN. No schema, migration, API, production policy or runtime implementation changed.

## LOG-808 — same-Shipment concurrent idempotency replay test (2026-12-03)

**TEST ADDED / EXECUTION AND CI PENDING / NO POLICY OR RUNTIME CHANGE.**

Source review found that the existing PostgreSQL concurrency suite already covers competing handoff initiation, concurrent opposite-kind RELEASE/RECEIPT completion, ordinary idempotency replay, sequential transfer lineage and per-Shipment isolation. A duplicate test for those cases was not added.

Added `CourierCustodyHandoffConcurrencyTests.test_concurrent_same_assertion_idempotency_replay_creates_one_evidence_row` in `logistics/tests/test_courier_custody_handoff.py`. Two independent connections submit the same authenticated RELEASE assertion with the same idempotency key. Acceptance oracle: one assertion row only; both callers receive that same row; one result reports created and the other replayed; no Transfer is created from one-sided evidence; handoff remains PENDING. Commit: `3b461280f6beaf316e4aa9bc6a830e0956756c17`.

The service's Shipment/Handoff row locks and database uniqueness constraints were reviewed as the relevant serialization boundary. This is source inspection and test authoring only. No test execution, CI success, randomized stress/soak, lock-timeout characterization or production qualification is claimed. OP-15..OP-19 remain PARTIAL/OPEN; OP-18 manual Operations reconciliation remains separately governed by the existing owner-approved policy and is not implemented by LOG-808. No model, schema, migration, endpoint, runtime behavior or owner decision changed.

## LOG-809 — CI test-helper correction (2026-12-03)

**TEST-ONLY FIX COMMITTED / CI RERUN PENDING.**

LOG-808 workflow logs showed the newly added concurrent same-idempotency-key assertion test passing in both workflows. Both workflows failed on the prior LOG-806 concurrency regression because its test class called `assert_holders` without defining it. Added a local read-only helper resolving holder from latest transfer or root custody. Commit `42a5df7aad941688b2db0a697bcf1f80768feaf9`. No runtime, schema, migration, policy or domain decision changed. Historical workflow counts: Logistics 109 tests / one error; Orders/Shipment focused 163 tests / one error. Fresh CI pending.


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

## LOG-815 — تصمیم مالک دربارهٔ استفاده از MediaAssets برای عکس‌های Custody (2026-12-03)

**تصمیم: APPROVED — reuse زیرساخت ذخیره‌سازی خصوصی با capability مستقل Evidence.**

مالک تأیید کرد که زیرساخت مشترک `media_assets` برای نگهداری خصوصی عکس‌های ثابت مرتبط با شواهد عملیاتی Custody توسعه یابد، مشروط بر اینکه:
1. مالکیت پرونده، Evidence، admissibility و تصمیم Custody در Logistics بماند.
2. مدل و rights-review pipeline فعلی Catalog/Store مستقیماً reuse یا با Logistics scope آلوده نشود؛ capability مجزایی مانند `PrivateEvidenceAsset` در MediaAssets طراحی شود.
3. اصل فایل بدون تغییر حفظ و SHA-256 روی بایت اصلی ثبت شود؛ derivative احتمالی منبع اثباتی نیست.
4. دسترسی خصوصی و auditشده باشد؛ public URL/storage path صادر نشود؛ هر asset فقط به یک Evidence/Case متصل شود.
5. retention، legal hold و حذف تا تصویب سیاست مربوطه باز بماند.
6. پذیرش Evidence توسط Logistics انجام شود؛ ثبت فایل در MediaAssets به معنی کفایت یا اعتبار شاهد نیست.

این تصمیم فقط جهت معماری و استفاده از زیرساخت مشترک را تأیید می‌کند؛ مجوز عمومی برای سند، ویدئو، صوت یا PDF و نیز مجوز نهایی مسیر دستی Operations نیست. OP-18 همچنان POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED باقی می‌ماند. OP-14 مستقل و باز است. هیچ کد، Migration، API، تست یا CI تغییر نکرده است.



## LOG-816 — OP-18 evidence-storage boundary refinement (2026-12-03)

**SOURCE-COMPATIBILITY AUDIT COMPLETE / IMPLEMENTATION STILL BLOCKED BY RETENTION POLICY / NO CODE CHANGE.**

A direct review of `media_assets/models.py` and `media_assets/services.py` confirms that the existing `MediaAsset` ingestion path is not reusable for Custody evidence, even though its private storage backend and integrity primitives are useful:
- It requires Catalog-style quarantine, a normalized WebP derivative and a separate rights-approval transition before READY. Its processing pipeline is not a byte-preserving evidence workflow.
- Its usage scopes are only CATALOG/STORE/BOTH, and its rights fields/reviewer semantics do not represent Custody provenance, case admissibility or Operations authority.
- Existing asset/derivative/audit records are append-only and delete-protected; this is useful precedent, but it does not provide Custody case access checks, one-case/one-evidence binding, operational access audit or legal hold.

**Refined implementation boundary:**
1. Keep current `MediaAsset` models, ingestion, derivative and rights-review workflow unchanged.
2. Add a separate private-evidence capability inside the existing `media_assets` app (not a new Django app and not a Catalog/Store usage scope). It may reuse the configured private storage backend, but needs its own service entry point, namespace, metadata/audit records and read-authorization contract.
3. Preserve uploaded JPEG/PNG/WebP originals byte-for-byte; compute SHA-256 over those exact bytes. Do not create a derivative or normalize/re-encode evidence images in V1. Reuse the current 10 MiB and 40-million-pixel limits only as provisional safe defaults pending focused validation of the new path; do not inherit the Catalog derivative requirement.
4. Logistics owns Case, Evidence, admissibility, actor/Shipment/Handoff provenance and resolution. Its evidence row stores only an opaque asset identifier and immutable digest snapshot. The asset service must not decide Custody or infer admissibility.
5. Private reads are authorized by Logistics first, then performed through the private-evidence service with authenticated actor/context; record each successful read. Never expose storage keys, filesystem paths or public URLs.
6. File/DB atomicity is compensating, not distributed: persist a pending upload intent, write the private object, finalize metadata/evidence link idempotently, and clean abandoned objects through bounded reconciliation. A failed DB commit must not leave a silently admissible evidence row; orphan cleanup must never delete a file referenced by a committed Evidence row.

**V1 admissibility simplification recommended:** an image is corroboration, not proof by itself. The minimum positive path should be a recorded, attributable, independent physical inspection by an authorized field verifier, bound to the exact Shipment and handoff, with observed time and structured findings; a photo is optional supporting material. If such an inspection cannot be established, keep the case unresolved. Courier statements, GPS, Assignment state, timeout and Store handover remain contextual only. This avoids a general-purpose witness/document workflow in V1. The resolver remains a distinct second active principal and independently re-checks evidence and lineage before deciding.

**Retention remains an owner policy gate:** do not invent a legal duration or enable automatic deletion. Until a duration and legal-hold rule are approved, keep evidence private, retain it while the case is open, provide no automatic purge or public deletion endpoint, and keep deletion disabled. This is a temporary fail-closed implementation restriction, not a decision for indefinite retention.

No code, model, migration, API, test or CI changed in LOG-816. OP-18 remains POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED. The only remaining owner decision before physical design is the retention schedule and who may place/release a legal hold; source compatibility and the minimal evidence path are now technically specified.


## LOG-817 — تصویب سیاست نگهداری شواهد OP-18 (2026-12-03)

**تصمیم مالک: APPROVED برای V1.**

1. تا زمانی که پروندهٔ Custody باز است، شواهد آن قابل حذف نیستند.
2. پس از بسته‌شدن پرونده، شواهد حداقل ۱۸۰ روز از زمان بسته‌شدن نگهداری می‌شوند.
3. Legal Hold فعال، هرگونه حذف را متوقف می‌کند؛ پایان ۱۸۰ روز به‌تنهایی مجوز حذف نیست.
4. پس از سپری‌شدن حداقل ۱۸۰ روز و در نبود Legal Hold، حذف فقط با مجوز مدیریتی صریح، ثبت دلیل و ثبت رخداد Audit مجاز است. حذف خودکار زمان‌بندی‌شده در V1 وجود ندارد.
5. فعال‌سازی/رفع Legal Hold و هر اقدام حذف باید actor، زمان و دلیل ثبت‌شده داشته باشد. رفع Hold نیز باید با مجوز مدیریتی و Audit انجام شود.
6. این سیاست retention را برای Evidence پرونده‌های OP-18 تعیین می‌کند؛ مدت نگهداری سایر داده‌ها یا Backupهای عمومی را تغییر نمی‌دهد. پیاده‌سازی باید پیش از حذف فایل، نبود ارجاع فعال و نبود Hold را بررسی کند و حذف metadata/audit trail را از حذف بایت فایل جدا نگه دارد.

این تصمیم، Gate سیاست نگهداری را می‌بندد؛ اما به‌تنهایی Physical Design Freeze یا Implementation Authorization نیست. transaction choreography، private access audit، schema و lineage باید طراحی و بازبینی شوند. OP-18 تا عبور از این مراحل همچنان IMPLEMENTATION NOT QUALIFIED است.


## LOG-818 — OP-18 bounded physical-design proposal (2026-12-03)

**DESIGN DRAFT / NOT PHYSICAL-DESIGN-FROZEN / NO IMPLEMENTATION AUTHORIZATION.** The following is the smallest physical shape consistent with LOG-814..LOG-817 and the current source. It deliberately reuses the existing Ops membership and private storage backend; it does not add a generic workflow engine or a new Django app.

### Proposed records

**MediaAssets capability (same app, separate from MediaAsset):**
- `PrivateEvidenceAsset`: UUID; immutable storage key in a dedicated private namespace; detected MIME; byte size; dimensions; SHA-256 of original bytes; uploader; created timestamp; lifecycle state PENDING/READY/DELETE_PENDING/DELETED. Original bytes only; no derivative. Never expose storage key/path/URL.
- `PrivateEvidenceAssetAccessEvent`: append-only asset, actor, action, timestamp and purpose/case reference supplied as opaque context. The service records every successful read. It does not own or interpret the Case.

**Logistics records:**
- `CustodyReconciliationCase`: one-to-one with the exact `CourierCustodyHandoff`; state OPEN/RESOLVED; opened_by, reason, created_at, closed_at. Shipment is derived through the Handoff to avoid duplicated identity.
- `CustodyReconciliationEvidence`: append-only, case-bound physical-inspection record with inspector identity, observed_at, recorded_by, structured findings and optional unique opaque `private_evidence_asset_id`. The photo is optional corroboration; it is never admissible by itself. No generic file/document/witness subsystem in V1.
- `CustodyReconciliationResolution`: one-to-one with Case; immutable resolver, outcome KEEP_CURRENT_HOLDER or TRANSFER_TO_NAMED_RECEIVER, reason and timestamp. Only the receiver already named on the exact Handoff is an allowed transfer target; unknown/third-party custody remains unresolved.
- `CustodyEvidenceRetentionEvent`: append-only HOLD_PLACED, HOLD_RELEASED, DELETE_AUTHORIZED and FILE_DELETED events with actor, reason and timestamp. Current hold state is derived from the event sequence; do not store an unaudited mutable boolean.

### Custody lineage integration (critical)

The current `CourierCustodyTransfer` requires a normal Handoff and its two authenticated RELEASE/RECEIPT assertions; it explicitly rejects an Operations-review Handoff. Do not bypass that guard or create a transfer through raw SQL. Physical design should extend the same transfer ledger with an explicit source discriminator (NORMAL_HANDOFF / OPERATIONS_RECONCILIATION), preserving exactly one source reference and the same Shipment sequence/append-only invariants. A reconciliation-origin transfer must reference its immutable Resolution and exact named receiver. KEEP_CURRENT_HOLDER creates no transfer row; it records the resolution and leaves the existing holder/sequence unchanged. Add an explicit RESOLVED handoff state rather than overloading COMPLETED, which continues to mean the normal two-sided assertion path.

### Authorization proposal using existing roles

- Add narrow permissions: `custody.case.open`, `custody.case.resolve`, `custody.evidence.read`, `custody.retention.manage`.
- `DISPATCH_SUPERVISOR`: open case and record inspection/evidence; may not resolve a case they opened or recorded evidence for.
- `LOGISTICS_ADMIN`: may open and resolve, but resolver must be a different active user from opener and every evidence recorder; may manage Legal Hold and approve deletion.
- `LOGISTICS_AUDITOR`: read-only evidence/audit access; no case mutation, resolution, hold or deletion.
- `DISPATCH_OPERATOR`: no OP-18 authority.

This reuses the existing membership table; no new role or membership service is proposed. Exact permission wiring and whether the owner wants a field-verifier credential beyond the current Ops roles must be validated before implementation. The physical model must capture the actual inspecting person separately from the account that records the inspection if they differ.

### Upload, read and deletion choreography

1. Create a committed PENDING asset intent before writing bytes. Use an idempotent opaque key in the dedicated private namespace.
2. Validate JPEG/PNG/WebP, reject animation, enforce bounded byte/pixel limits, preserve original bytes, compute SHA-256; write to private storage.
3. In a new DB transaction, verify stored bytes/hash and finalize READY. Attach the opaque asset ID to one Evidence row in a separate Logistics transaction; a uniqueness constraint prevents reuse. Failed steps remain non-admissible and retry/reconciliation-safe.
4. For reads, Logistics first verifies case membership and `custody.evidence.read`; MediaAssets then streams privately and appends an access event. No direct storage access from client.
5. Deletion requires closed case, at least 180 days since `closed_at`, no active Legal Hold, no other Evidence reference, and an explicit managerial authorization event. Mark DELETE_PENDING, delete bytes idempotently, then mark DELETED; preserve metadata and audit events. No scheduled purge.
6. Reconciliation may remove abandoned PENDING objects only after proving they are not linked to a committed Evidence record; it must never delete READY evidence. Storage/DB are not one atomic transaction.

**Open design checks before Physical Design Freeze:** PostgreSQL trigger/constraint coverage for the source-discriminated transfer ledger; existing handoff state transition and migration/backfill compatibility; exact permission wiring; byte-preserving image validation; storage failure/retry/compensation; access-audit failure behavior; backup restore and retention alignment. The field-verifier authorization model is not yet proven by current source.

No source, model, migration, API, test or CI changed in LOG-818. This is a bounded design proposal for owner review, not approval to implement.



## LOG-820 — Custody transfer ledger and Handoff lifecycle source review (2026-12-03)

**READ-ONLY SOURCE REVIEW COMPLETE / DESIGN GATE STILL OPEN / NO IMPLEMENTATION AUTHORIZED.** Reviewed current-main source in `handoff_models.py`, `handoff_services.py`, `lineage.py`, `pickup/models.py`, `pickup/services.py`, Operations permission map, migrations `0014`–`0015`, and the focused handoff test module.

### Verified existing protections
- Normal Custody transfer is one-to-one with an ordinary `CourierCustodyHandoff`; the model and PostgreSQL trigger require two distinct authenticated RELEASE/RECEIPT assertions by the exact named Couriers. Operations-review handoffs are rejected by the model and transfer trigger.
- Shipment row locking serializes handoff initiation/assertion/transfer paths. The partial unique constraint permits at most one PENDING/REVIEW_REQUIRED handoff per Shipment; transfer sequence is unique per Shipment; predecessor is exactly one of root Custody or prior Transfer; transfer rows and assertions are append-only.
- PostgreSQL migration 0015 installs BEFORE triggers for handoff, assertion and transfer DML. Existing tests include raw-SQL mutation/deletion/unproven-transfer cases, REVIEW_REQUIRED fail-closed behavior, sequential lineage and concurrent initiation/assertion cases. These are existing tests, not tests executed during LOG-820.
- Migration 0014 creates the transfer ledger from scratch; there is no earlier Logistics CourierCustodyTransfer table to backfill. Existing initial ShipmentCustody rows are the genesis points. When the ledger is extended, existing transfer rows must be explicitly classified NORMAL_HANDOFF (safe deterministic backfill), never inferred as Operations resolutions.

### Material gaps to close before Physical Design Freeze
1. **Commit-time lifecycle symmetry:** the BEFORE transfer trigger accepts a valid transfer while its Handoff is PENDING; the application service subsequently marks it COMPLETED in the same atomic service. The database does not currently have a deferred commit-time invariant proving that every inserted normal transfer ends with a COMPLETED Handoff, and that no PENDING/REVIEW_REQUIRED Handoff can commit with a transfer. Add deferred constraint-trigger coverage in both directions; preserve current BEFORE guards.
2. **Unified lineage read path:** `lineage.py` and current-holder calculation derive the latest holder solely from CourierCustodyTransfer. Introducing Operations reconciliation as another source requires one canonical ordered event/transfer projection for current holder, predecessor, sequence and accepted-assignment lineage. Do not create a parallel Operations-only holder lookup.
3. **Explicit source discriminator:** extend the same per-Shipment sequence ledger with NORMAL_HANDOFF and OPERATIONS_RECONCILIATION. Keep source references nullable only as required by the discriminator and enforce an exact-one-source CHECK plus per-source uniqueness. NORMAL_HANDOFF must still require one ordinary Handoff and both assertions; OPERATIONS_RECONCILIATION must require one immutable approved Resolution and a named eligible receiver. KEEP_CURRENT_HOLDER creates no new transfer and leaves sequence/holder unchanged.
4. **Lifecycle state distinction:** add a distinct resolved-by-Operations Handoff state (or equally explicit terminal state) rather than overloading COMPLETED. REVIEW_REQUIRED remains fail-closed until the Case/Resolution command atomically commits. A transfer sourced from Operations must never satisfy ordinary Handoff completion semantics.
5. **Cross-row integrity:** retain Shipment row serialization and add deferred commit-time checks for source/status/sequence consistency, exactly-one source, resolution-to-case-to-handoff-to-shipment identity, receiver assignment/manifest, and transfer↔terminal Handoff lifecycle. Existing rows backfill to NORMAL_HANDOFF; root ShipmentCustody remains genesis.

### Migration and test plan (design only)
- Migration: add discriminator with deterministic default NORMAL_HANDOFF; add nullable Resolution OneToOne; make ordinary Handoff source nullable; add CHECK enforcing discriminator/source XOR; retain unique (shipment, sequence), predecessor shape and append-only guards; install revised PostgreSQL triggers. No data backfill from Operations is permitted. Validate row counts and lineage continuity before/after migration.
- Tests: deferred-trigger transaction-commit failures for orphan transfer and terminal handoff without correct source; both source variants; wrong Shipment/Handoff/Resolution/receiver; skipped/forked/stale predecessor; KEEP_CURRENT_HOLDER no transfer; normal bilateral assertion regression; raw SQL bypass; concurrent normal vs Operations resolution; migration preservation of existing normal transfer rows.
- Application authorization remains service-layer responsibility; PostgreSQL triggers enforce integrity, not user authentication.

**Disposition:** LOG-820 closes the read-only source inspection subtask, not the physical design. Physical Design Freeze and implementation authorization remain NO-GO. No code, model, migration, API or test was changed or run. Next: specify exact source-discriminated schema and deferred trigger semantics, then qualify permission and private-evidence transaction boundaries before requesting final freeze review.
\n\n
## LOG-821 — OP-18 source-discriminated Custody ledger physical specification (2026-12-03)

**DESIGN SPECIFICATION / NOT FROZEN / NO IMPLEMENTATION AUTHORIZATION.** This stage converts LOG-820 source findings into a bounded schema and invariant specification. Reviewed current Handoff, Assertion, Transfer, handoff services, lineage reader, migrations 0014/0015 and Operations permission map.

### A. One ledger, two explicit source kinds
Extend the existing CourierCustodyTransfer; do not create an Operations-only transfer table or current-holder lookup.
- Add immutable source_kind: NORMAL_HANDOFF or OPERATIONS_RECONCILIATION.
- Change handoff from mandatory OneToOne to nullable OneToOne; add nullable OneToOne resolution FK to immutable CustodyReconciliationResolution.
- PostgreSQL CHECK enforces exact XOR: NORMAL_HANDOFF => handoff non-null and resolution null; OPERATIONS_RECONCILIATION => handoff null and resolution non-null. OneToOne/UNIQUE keeps each source referenced at most once.
- Keep existing immutable Shipment, sequence, predecessor, from/to Courier and releasing/receiving Assignment fields common to both source kinds.
- Keep predecessor XOR: exactly one of prior_custody or prior_transfer. Sequence 1 follows root ShipmentCustody; sequence N follows the immediately preceding transfer at N-1. No forks, skips, self-transfer or cross-Shipment references.

### B. Case and Resolution binding
- CustodyReconciliationCase is one-to-one with the exact CourierCustodyHandoff and carries the same Shipment identity (cross-row equality is trigger-enforced). It starts OPEN and closes only with one immutable Resolution.
- Case may open only for a REVIEW_REQUIRED Handoff. Its identity (Handoff, Shipment, opener, reason, opened_at) is immutable.
- Resolution is one-to-one with Case and immutable; it records resolver, outcome, reason and resolved_at. Resolver is active and distinct from opener and every Evidence recorder. Owner-approved inspection remains limited to an active, physically present DISPATCH_SUPERVISOR or LOGISTICS_ADMIN, self-attributed with observed_at; opener/evidence recorder cannot resolve.
- KEEP_CURRENT_HOLDER: closes Case and moves Handoff to distinct RESOLVED terminal state; creates NO Transfer, does not increment sequence and leaves holder/Assignment lineage unchanged.
- TRANSFER_TO_NAMED_RECEIVER: target is exactly the receiver Assignment/Courier already named by this immutable Handoff, still eligible/accepted/active with the exact Shipment in its sealed manifest. Create exactly one OPERATIONS_RECONCILIATION Transfer from the releasing/current holder to that receiver, using the Handoff's existing predecessor. No third-party or free-text receiver.
- Add Handoff status RESOLVED plus immutable resolved_at; keep COMPLETED/completed_at exclusively for normal bilateral RELEASE+RECEIPT handoffs. REVIEW_REQUIRED can become RESOLVED only through one Case+Resolution transaction.

### C. PostgreSQL integrity model
Retain all current migration-0015 BEFORE guards for append-only records, same-Shipment identity, exact Assignment/Courier identity, bilateral assertions and predecessor checks. Extend source-specific validation; never disable or bypass these guards.
Add PostgreSQL AFTER ROW constraint triggers, DEFERRABLE INITIALLY DEFERRED, validating final transaction state:
1. Transfer -> source terminal: every NORMAL_HANDOFF Transfer must end with its exact Handoff COMPLETED, matching identity, timestamp and both assertions; every OPERATIONS_RECONCILIATION Transfer must end with its exact Case/Resolution and Handoff RESOLVED, outcome TRANSFER_TO_NAMED_RECEIVER, exact named receiver and matching Shipment/predecessor/Assignment identities.
2. Terminal source -> Transfer: a Handoff cannot commit COMPLETED without exactly one NORMAL_HANDOFF Transfer; a Handoff cannot commit RESOLVED without exactly one closed Case/Resolution and outcome-consistent Transfer count (zero for KEEP_CURRENT_HOLDER, exactly one for TRANSFER_TO_NAMED_RECEIVER).
3. A Case cannot commit closed without exactly one immutable Resolution, nor open while its Handoff is terminal. A Resolution cannot commit without exact Case/Handoff/Shipment binding and terminal Handoff.
4. Enforce source XOR, per-source uniqueness, sequence continuity, predecessor chain, same-Shipment identity and source-specific status by CHECK/UNIQUE/FK where possible and deferred triggers for cross-row facts.
Deferred trigger functions must be idempotent under multiple queued row events and query final rows by stable PK. They must accept both insertion orders used by the atomic service while rejecting inconsistent commit state. Triggers enforce integrity, not human authentication/authorization; service permission checks remain mandatory.

### D. Unified read/write and lock contract
- Canonical holder = root ShipmentCustody when no Transfer exists; otherwise to_courier_principal_ref and receiving_assignment_id of the highest-sequence Transfer in the unified ledger.
- custody_assignment_lineage_ids includes root Assignment plus releasing/receiving Assignments of every Transfer, regardless of source kind. All current-holder, predecessor and Assignment-lineage readers use this one projection.
- Normal handoff and Operations resolution both lock Shipment first. Resolution then locks Handoff, Case, relevant Assignments and evidence/resolution rows in a documented stable order. Shipment lock serializes competing normal and Operations transitions; re-check latest sequence/current holder after acquiring it.
- Operations resolution writes Resolution, optional Transfer, Handoff terminal state and Case closure atomically. Any failed invariant rolls back all writes. Idempotency replay returns same Resolution/outcome; conflicting replay fails closed.

### E. Migration and adversarial validation plan
- Add source_kind with deterministic default NORMAL_HANDOFF; existing Handoff references remain mapped; add nullable Resolution, relax Handoff nullability, add exact-source CHECK and source-specific uniqueness; add RESOLVED/resolved_at; replace PostgreSQL guards with expanded BEFORE + deferred constraint triggers.
- Migration 0014 created the Transfer table, so every existing row is a normal handoff; preserve IDs, Handoff references, Shipment, sequence and predecessor links. No historical Operations row is fabricated. ShipmentCustody remains genesis.
- Tests: both source kinds; XOR violations; missing/duplicate/mismatched source; Transfer without terminal Handoff; terminal Handoff without Transfer; KEEP with accidental Transfer; TRANSFER without exactly one Transfer; wrong Case/Handoff/Shipment/receiver/Assignment; stale/forked/skipped predecessor; self-transfer; direct SQL updates/deletes; deferred commit rollback; both authorized insertion orders; concurrent normal-vs-Operations race; idempotent replay; migration preservation of every existing normal row.

**Disposition:** LOG-821 completes a proposed physical specification for review, not a Physical Design Freeze. Exact SQL trigger implementation, constraints against current DB schema, permissions, evidence storage failure/retention behavior and restore alignment still need final source-level qualification. No source code, model, migration, API or test was changed or executed.



## LOG-822 — OP-18 review-entry, Operations authority and private-evidence capability qualification (2026-12-03)

**READ-ONLY SOURCE QUALIFICATION / DESIGN GAP FOUND / NO IMPLEMENTATION AUTHORIZED.** Reviewed current `handoff_services.py`, `handoff_models.py`, `lineage.py`, PostgreSQL migration 0015, handoff tests, Operations membership/permission map, and MediaAssets models/services/storage.

### 1. REVIEW_REQUIRED has no qualified operational entry command
- Current `initiate_courier_custody_handoff` creates PENDING only. The only service transitions to REVIEW_REQUIRED are defensive branches in `_complete_if_reconciled` and a conflicting-assertion branch.
- The assertion model and PostgreSQL trigger require each assertion to match the exact named Courier and Shipment. The conflicting-assertion branch updates status then raises ValidationError inside `@transaction.atomic`; that status update rolls back. The defensive identity mismatch branch is therefore not a supported operational escalation path.
- Current tests directly set `handoff.status = REVIEW_REQUIRED`; this proves fail-closed behavior after the state is forced, not a production entry workflow.
- The model currently permits PENDING -> REVIEW_REQUIRED through ordinary model save without an Operations permission, reason, Case, actor/time audit or dedicated service. Migration 0015's status guard permits that transition too. A review handoff can therefore exist without a Case or attributable escalation.
- **Required design:** one dedicated authenticated `open_custody_reconciliation_case` command is the only supported PENDING -> REVIEW_REQUIRED transition. It must lock Shipment first, then Handoff; require active `DISPATCH_SUPERVISOR` or `LOGISTICS_ADMIN` membership and `custody.case.open`; require a structured reason code and non-empty narrative; atomically create the unique Case and move Handoff to REVIEW_REQUIRED; record opener/time and immutable trigger provenance. No direct status update path. Case and Handoff state must be commit-consistent under deferred DB validation.
- Suggested bounded V1 reason codes: `CONFLICTING_CUSTODY_CLAIM`, `PHYSICAL_HANDOFF_DISPUTE`, `LINEAGE_OR_ASSIGNMENT_MISMATCH`, `OPERATIONS_INTERVENTION`. Do not build a generic workflow engine. A failed escalation leaves Handoff PENDING and reports failure; it must not silently change holder.

### 2. Operations permissions and separation of duties
Current roles exist: LOGISTICS_ADMIN, DISPATCH_OPERATOR, DISPATCH_SUPERVISOR, LOGISTICS_AUDITOR. Current permission map exposes only `dispatch.manage`, `assignment.close`, `audit.read`; no OP-18 permission is wired.
- `custody.case.open`: LOGISTICS_ADMIN and DISPATCH_SUPERVISOR.
- `custody.evidence.record`: LOGISTICS_ADMIN and DISPATCH_SUPERVISOR, subject to inspector self-attribution and physical-presence policy.
- `custody.case.resolve`: LOGISTICS_ADMIN only for V1.
- `custody.evidence.read`: LOGISTICS_ADMIN and LOGISTICS_AUDITOR; supervisor access only when assigned to the same case/inspection task (least privilege; exact scope to be specified in the access service).
- `custody.retention.manage`: LOGISTICS_ADMIN only.
- DISPATCH_OPERATOR receives no OP-18 permission. LOGISTICS_AUDITOR remains read-only and cannot open, record, resolve, place/release Hold or delete.
- Resolver must be active, distinct from Case opener and every Evidence recorder. A resolver cannot self-approve evidence. Physical inspection can only be recorded by an active physically present DISPATCH_SUPERVISOR or LOGISTICS_ADMIN under their own authenticated account, with observed_at. If no qualified inspector exists, Case stays open/unresolved.
- Permission names and role mapping are a proposal consistent with owner-approved policy; no new role or membership model is needed.

### 3. MediaAssets source compatibility confirmed
- Existing `MediaAsset` is a catalog/store rights-reviewed object: QUARANTINED/READY/REJECTED, immutable metadata, rights approval, normalized WebP derivative, and catalog processing metadata. It cannot be reused or relabelled as OP-18 evidence.
- Existing `media_assets.services` provides catalog ingestion and rights review; it does not provide the required OP-18 byte-preserving original upload, case-authorized private read/stream, per-read access audit, legal hold, controlled deletion or evidence retention lifecycle.
- Existing `PrivateMediaStorage` is a private filesystem backend with no direct public URL, but that alone is not an access-control or evidence-lifecycle service.
- Continue with a separate PrivateEvidenceAsset capability inside the same `media_assets` Django app, independent of MediaAsset and its derivatives. Preserve original JPEG/PNG/WebP bytes exactly, SHA-256 and detected MIME; reject animation; no WebP derivative or rights approval. Store no public URL/path/key in Logistics. Logistics owns Evidence-to-Case admissibility and references only opaque asset ID + digest snapshot.
- MediaAssets must expose authenticated private stream through an explicit authorization callback/verified case context and append-only per-access audit. It must not decide whether evidence is admissible or whether a Case can resolve.
- Storage/DB dual-write must use PENDING intent -> private write -> verified READY finalize; compensating cleanup and retry/reconciliation must distinguish uncommitted PENDING orphans from READY assets. Deletion remains explicit, after Case closure + 180 days + no Legal Hold + no active references + manager authorization/audit; no automatic purge.

### 4. Gate correction
LOG-821's same-ledger proposal remains valid as a target, but it cannot be finalized until the Case-opening command and DB invariant are specified. Deferred checks must also reject (a) REVIEW_REQUIRED Handoff without exactly one OPEN Case, and (b) Case without matching REVIEW_REQUIRED Handoff. Case opening and status transition must commit together. Existing PENDING -> REVIEW_REQUIRED direct mutation must be removed from model/service surface and blocked by PostgreSQL guard except the trusted Case-opening transaction.

**Disposition:** LOG-822 completes a source-level qualification and identifies an operational entry gap plus MediaAssets access/lifecycle gaps. No code, model, migration, API or test changed or executed. Physical Design Freeze and Implementation Authorization remain NO-GO. Next: integrate the sole Case-opening command and its deferred invariants into the LOG-821 physical specification, then finalize exact PostgreSQL trigger order and private-evidence access/recovery contract.


## LOG-823 — OP-18 Handoff / Case / Resolution state machine and transition authority (design-only)

Read-only source qualification of `handoff_models.py`, `handoff_services.py`, `lineage.py` and migration `0015` confirms the current Handoff enum is PENDING / REVIEW_REQUIRED / COMPLETED; model and BEFORE-trigger guards currently permit PENDING → REVIEW_REQUIRED without a Case; the normal assertion service creates a Transfer while Handoff is still PENDING and then changes it to COMPLETED in the same atomic transaction. There is no Operations Case/Resolution implementation and no deferred commit-time pairing constraint.

**Proposed closed V1 state machine (not owner-approved physical freeze):**
- Handoff: PENDING → COMPLETED only through exact authenticated RELEASE + RECEIPT and one NORMAL_HANDOFF Transfer; or PENDING → REVIEW_REQUIRED only through the sole authorized `open_custody_reconciliation_case` command; then REVIEW_REQUIRED → RESOLVED only through one authorized immutable Resolution and Case closure. No other transition, reopening, terminal-to-terminal transition or direct status mutation.
- Case: created OPEN atomically with Handoff REVIEW_REQUIRED; OPEN → CLOSED only with exactly one Resolution. No delete, reopen, independent close or Case without its matching REVIEW_REQUIRED Handoff.
- Resolution: immutable, exactly one per Case; outcomes are KEEP_CURRENT_HOLDER or TRANSFER_TO_NAMED_RECEIVER. It records resolver, timestamp, reason and evidence/inspection references. Resolver must be active LOGISTICS_ADMIN and differ from opener and every evidence recorder.
- Transfer: append-only and created only as part of a normal bilateral completion or an Operations Resolution with TRANSFER_TO_NAMED_RECEIVER. KEEP_CURRENT_HOLDER creates no Transfer and does not advance sequence. One shared per-Shipment ledger remains authoritative.

**Atomic command boundaries:** normal assertion completion commits both assertions, exactly one NORMAL_HANDOFF Transfer and Handoff COMPLETED together; case opening commits exactly one Case and Handoff REVIEW_REQUIRED together; Operations resolution commits Resolution, optional single Operations Transfer, Handoff RESOLVED and Case CLOSED together. Any exception rolls the entire command back. Assertion conflict itself must not attempt an unpaired status write; it returns/reports conflict and Operations opens a Case through the authorized command.

**Lock and revalidation proposal:** Shipment row is always the first lock. Then lock the target Handoff, its Case when present, root ShipmentCustody and current/latest Transfer lineage, relevant MissionAssignments in ascending primary-key order, then assertion/evidence/resolution rows in stable primary-key order. Re-read current holder, latest sequence/predecessor, exact assignment eligibility, Case state and separation-of-duties after locks. All writer commands use the same order; no network/storage I/O while DB locks are held. Private file write remains a separate PENDING-intent/verify/finalize workflow with compensating reconciliation.

**Commit-time database matrix:** deferred constraints must enforce (1) REVIEW_REQUIRED iff exactly one OPEN Case matches exact Handoff and Shipment; (2) COMPLETED iff exactly one normal Transfer and both exact independent assertions exist; (3) RESOLVED iff exactly one closed Case and one Resolution exist; (4) KEEP_CURRENT_HOLDER iff zero Operations Transfers and holder/sequence remain unchanged; (5) TRANSFER_TO_NAMED_RECEIVER iff exactly one Operations Transfer targets the exact Assignment/Courier captured by the Handoff; (6) no PENDING Handoff commits with any Transfer/Case/Resolution; (7) source XOR, same-Shipment identity, predecessor continuity and sequence uniqueness hold. DB guards enforce relational facts, not user authentication or role authorization.

**Explicitly not decided:** exact trigger SQL/event coverage and migration order; whether Case opening may be initiated from each conflict signal; scoped evidence-read rules; exact Assignment status policy at resolution time; retry/idempotency contract for every Operations command; backup/restore and private-storage reconciliation proof. These remain design work, not implied approvals.

No code, model, migration, API or tests changed/run. Physical Design Freeze and Implementation Authorization remain NO-GO; OP-18 remains unimplemented/unqualified.


## LOG-824 — PostgreSQL deferred-integrity adversarial review (design-only)

Read-only review of current `handoff_models.py`, `handoff_services.py` and migration `0015_courier_custody_database_guards.py` confirms three immediate BEFORE-row guards:
- Handoff: insert begins PENDING; immutable identity and predecessor/current-holder checks; update allows PENDING → REVIEW_REQUIRED or COMPLETED; COMPLETED requires timestamp and an existing Transfer.
- Assertion: insert only while the matching Handoff is PENDING; exact Shipment, RELEASE/RECEIPT principal and asserted actor checks; append-only.
- Transfer: insert only while Handoff is PENDING; exact Handoff/Assignment/Courier identity, exactly one matching assertion of each kind, and predecessor/sequence checks; append-only.

**Verified gap:** the Transfer BEFORE trigger intentionally accepts a PENDING Handoff because the service inserts Transfer and changes Handoff to COMPLETED in one transaction. There is no DEFERRABLE commit-time constraint trigger. A direct SQL transaction can therefore insert a valid Transfer and commit while leaving its Handoff PENDING. Conversely, current Handoff/DB guards permit PENDING → REVIEW_REQUIRED without a Case. These are source-confirmed gaps, not hypothetical model-only concerns.

### Deferred-trigger architecture proposal
Use PostgreSQL `CREATE CONSTRAINT TRIGGER ... AFTER ... FOR EACH ROW DEFERRABLE INITIALLY DEFERRED`. Trigger functions must query the final persisted transaction state by stable primary key at execution time; they must not decide validity from a stale NEW/OLD snapshot. Install coverage on every table whose mutation can change the aggregate invariant:
1. Handoff INSERT/UPDATE (and DELETE defensively, although the BEFORE guard rejects it).
2. Assertion INSERT (and UPDATE/DELETE defensively).
3. Transfer INSERT (and UPDATE/DELETE defensively).
4. After OP-18 tables exist: Case INSERT/UPDATE/DELETE and Resolution INSERT/UPDATE/DELETE.
For each event derive the affected Handoff ID, resolve it through Resolution → Case for Operations-sourced Transfer events, then call one shared aggregate validator. Affected Handoff IDs from both OLD and NEW must be checked if a future supported update can move a reference; preferred design is to make those references immutable and reject such updates. Deferred event handlers may run more than once; validation must be idempotent and inspect current rows, not event order.

### Final-state predicate matrix
- PENDING: zero Transfer sourced from this Handoff, zero Case, zero Resolution; zero Operations transfer associated through this Case.
- REVIEW_REQUIRED: exactly one OPEN Case bound to the same Handoff and Shipment; zero Resolution and zero Transfer for this Handoff.
- COMPLETED: exactly one NORMAL_HANDOFF Transfer bound to this Handoff/Shipment, exactly one matching RELEASE and one matching RECEIPT assertion, exact Courier/Assignment endpoints, completion timestamp; no Case/Resolution.
- RESOLVED: exactly one CLOSED Case and one immutable Resolution bound to the same Handoff/Shipment; no normal Transfer. KEEP_CURRENT_HOLDER has zero Operations Transfer; TRANSFER_TO_NAMED_RECEIVER has exactly one matching Operations Transfer. Distinct resolved_at is required.
- All Transfer rows: exact source XOR, unique source, unique per-Shipment sequence, exact predecessor and same-Shipment lineage. No Transfer can be orphaned from a terminal source; no terminal source can lack its required Transfer where the outcome requires one.

The aggregate validator must count by exact source FK, not by Shipment-wide Transfer count: a Shipment legitimately has many historical transfers from prior Handoffs. Use `IS DISTINCT FROM` for nullable comparisons and explicit cardinality checks; avoid SQL three-valued-logic holes in CHECK/trigger predicates. CHECK/source-XOR and UNIQUE constraints should enforce local facts; deferred triggers enforce cross-row final-state facts.

### Adversarial scenarios required before freeze
1. Insert valid assertions + Transfer but leave Handoff PENDING; COMMIT must fail.
2. Set Handoff COMPLETED without Transfer; COMMIT must fail.
3. Set Handoff REVIEW_REQUIRED without exactly one OPEN Case; COMMIT must fail.
4. Create Case without matching REVIEW_REQUIRED Handoff, or with another Shipment; COMMIT must fail.
5. Create Resolution without Case closure / RESOLVED Handoff; COMMIT must fail.
6. KEEP_CURRENT_HOLDER with any Operations Transfer, or TRANSFER_TO_NAMED_RECEIVER with zero/two transfers or wrong receiver; COMMIT must fail.
7. Transfer with wrong source discriminator, both/neither source FK, wrong Shipment, wrong predecessor, skipped sequence, fork or wrong Assignment; fail via CHECK/UNIQUE/deferred validation.
8. Mutate/delete append-only assertions, transfers, Cases or Resolutions; immediate guards must reject.
9. Force deferred constraints IMMEDIATE mid-transaction, then attempt a later invalid mutation; later mutation must enqueue and fail its own validation.
10. Two concurrent raw-SQL transactions attempting competing transitions for one Shipment; exactly one may commit, with no fork or split-brain holder.

### Concurrency and authority caveat
Application services must lock Shipment first and then acquire the documented child-row locks; deferred triggers provide final relational validation, not authentication or authorization. A row-level BEFORE UPDATE trigger cannot retroactively acquire Shipment as the first lock after PostgreSQL has already locked the target Handoff row. Therefore the raw-SQL concurrency test is a separate gate: either enforce a DB write boundary/privilege model or prove a safe serialization strategy for every direct writer. Do not claim Shipment-first lock order is database-enforced by the current triggers. A deadlock is fail-safe for integrity but is not proof of the intended single-winner behavior.

**Not yet frozen:** exact executable trigger SQL and trigger naming/order; supported DB roles and direct-DML privilege boundary; isolation/serialization approach for raw concurrent writers; final Case/Resolution schema; migration and rollback ordering. No code, model, migration, API or tests changed/run. Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-825 — OP-18 database writer trust boundary and least-privilege proposal (design-only)

Source review covered `FreshMarket/settings.py`, Logistics Operations membership/permission services, migration 0015, and the existing `devtools/postgres_privilege_proof` harness.

### What current source establishes
- The current Django default database login is environment-configured `DB_USER`, with a local fallback of `postgres`; no repository-level production role provisioning for Logistics was found in the reviewed settings.
- Application authorization is in Python: Logistics Operations membership and role permissions are evaluated by `has_permission`. PostgreSQL's current custody triggers validate relational/identity facts but cannot authenticate the caller or prove the Python permission check occurred.
- Existing disposable PostgreSQL privilege proof demonstrates a candidate split among NOLOGIN owner, migration login, runtime login and verifier; it also experiments with fixed SECURITY DEFINER lock coordination and signed commands. Its own README explicitly says it is Catalog-focused disposable proof, not application integration or production deployment. Do not reuse its Catalog routine/schema as an OP-18 implementation.
- Current OP-18 code does not have Case/Resolution tables or command functions; current Django ORM writes directly to the ordinary Handoff/Assertion/Transfer tables.

### Proposed narrow boundary (preferred over a whole-platform rewrite)
1. Keep the general Django Runtime DB role for existing application tables, but remove direct INSERT/UPDATE/DELETE/TRUNCATE privileges on the OP-18 protected write tables (Handoff, Assertion, Transfer, and future Case/Resolution). Runtime may receive only the minimum SELECT privileges required by application read paths.
2. All OP-18 writes go through a small, explicit set of PostgreSQL SECURITY DEFINER command functions. The functions are not generic table-write APIs; each represents one domain command: initiate handoff, record assertion, open reconciliation case, record evidence metadata, resolve case, manage legal hold/retention.
3. Function calls require a short-lived, versioned, canonical signed command envelope. The verifier checks signature, expiry, unique command ID/replay, actor active state, exact actor/role/permission, and command-specific immutable references. A caller-supplied actor ID or role alone is never authority. The app must perform domain authorization before signing; the DB verifier independently validates the authorization facts available in DB.
4. The SECURITY DEFINER function itself locks Shipment first, then performs the complete command write set in the same transaction. This makes Shipment-first serialization a property of the only permitted write entrypoint rather than an expectation placed on arbitrary row triggers.
5. Functions use a dedicated non-login owner, fixed safe search_path, fully qualified object references, narrowly granted EXECUTE, and no PUBLIC execute. Runtime cannot SET ROLE owner/verifier/migrator, CREATE objects in trusted schemas, or read signing material. Signing/verifier key custody, rotation, compromise response and replay retention require separate design.
6. Keep immediate BEFORE guards and deferred aggregate constraints as defense-in-depth. They validate final relational state; they do not replace the signed command boundary or business authorization.

### Why not blanket-revoke all Runtime DML?
A full least-privilege rewrite of every Django domain would be a broad cross-platform migration and is not required to close this OP-18 gap. The proposed boundary is limited to custody-sensitive tables and their command entrypoints. It must not silently change Orders, Stores, Catalog or unrelated Logistics write models.

### Operational and trust assumptions
- Database superuser/host administrator and the trusted application signer remain explicit trust roots; no in-database privilege model protects against their compromise.
- SQL injection or arbitrary SQL under the Runtime identity must not be able to write OP-18 tables or mint a valid signed envelope. Key isolation must be stronger than a freely accessible DB session variable or caller-supplied HMAC.
- Reads are separate from writes: Runtime read access does not confer authority to resolve or mutate a case. Private evidence bytes remain behind the MediaAssets authorization and audit path.
- Migration identity is separate from Runtime. Schema changes run under migrator/owner only; Runtime never receives ownership, role membership or DDL privileges.

### Scope and evidence limitations
The repository's disposable proof is a useful design precedent only. Its documented scope is Catalog governance and its own README explicitly disclaims production/application integration. It does not prove an OP-18 writer boundary, Logistics role verification, Handoff serialization, or any production grants. The current `postgres-privilege-proof.yml` trigger is scoped to older architecture branches and workflow_dispatch; no run was started or claimed here.

### Still OPEN before freeze
Exact function inventory and command payload schemas; canonical serialization/signature algorithm and signer key custody; DB-side permission/membership revalidation; replay retention; error/idempotency contract; read grants; migration bootstrap/rollback; whether existing Courier assertion commands can be moved behind the same boundary without breaking ordinary handoff; disposable PostgreSQL 18 proof and two-connection race tests; independent security review.

This is a design recommendation, not an owner approval or implementation authorization. No code, SQL, migration, API or tests changed/run. Physical Design Freeze and Implementation Authorization remain NO-GO.


## LOG-826 — OP-18 signed-command envelope and authorization contract (proposal)

### Source review and reuse boundary
The repository already contains a substantial Ed25519 command-envelope implementation/proof for Catalog:
- `catalog/security/envelope.py`: canonical binary envelope, closed operation/type registries, exact parsing and trailing-byte rejection.
- `catalog/security/signing.py` and `catalog/security/product_create.py`: process-held private seed, detached Ed25519 signatures, operation-restricted signer.
- `catalog/services/signed_product_create.py`: Django adapter that performs application preflight and calls a fixed PostgreSQL verifier entrypoint.
- `devtools/ed25519_envelope_proof`: PostgreSQL 18 / pgsodium disposable proofs for signature verification, key lifecycle, replay/idempotency, rollback and concurrent duplicate/nonce handling. Its README records successful CI proof runs, while explicitly limiting them to synthetic proof data.

Do not reuse Catalog's `PMCATSGN` envelope unchanged: its closed operation registry, Catalog target types and mandatory Catalog Scope fields are domain-specific. Do not add Logistics operations to Catalog's registry or share signing keys/key IDs across domains. Reuse the cryptographic algorithm and proven design patterns only; define an independent Logistics domain separator, registry, key namespace and verifier boundary.

### Proposed Logistics wire contract v1
A strict binary format, not JSON:
1. 8-byte domain prefix `PMLOGSGN`.
2. Unsigned 16-bit envelope version = 1; unsigned 8-bit algorithm = Ed25519.
3. Unsigned 16-bit key-ID length (1..64) and ASCII key ID.
4. Unsigned 16-bit closed operation code.
5. Signed 64-bit Unix-microsecond issued-at and expires-at.
6. Non-zero 16-byte command UUID; non-zero 16-byte cryptographically random nonce.
7. Actor type = USER only in V1; positive Accounts user ID in unsigned 64-bit wire field (bounded to signed 64-bit DB IDs).
8. Positive Shipment aggregate ID.
9. Non-zero 16-byte correlation UUID.
10. Unsigned 16-bit operation payload schema version; unsigned 32-bit payload length; exact payload bytes.
11. Detached 64-byte Ed25519 signature over the complete exact envelope bytes.

All integers are network byte order (big-endian); UUIDs use RFC 4122/network byte order. No padding, optional extension fields, duplicate fields or trailing bytes. The parser rejects unknown versions, algorithms, operation codes, malformed lengths, invalid UTF-8/NFC text fields, out-of-range IDs and unsupported payload schema versions. Each operation has a closed, typed payload codec; no arbitrary JSON payload or generic SQL command.

Candidate limits to carry forward from the existing proof (still subject to final qualification): maximum lifetime five minutes; database time is authoritative; reject issued-at more than 30 seconds in the future; expiry is exclusive. The verifier locks the selected public-key row `FOR SHARE` through the command transaction so key revocation/retirement races have deterministic ordering.

### Closed V1 operation registry
| Code | Operation | Authorized actor / effect |
|---|---|---|
| 1 | `HANDOFF_INITIATE` | Current Shipment Custody holder; creates one PENDING Handoff for a named eligible receiving Assignment |
| 2 | `HANDOFF_ASSERTION_RECORD` | Exact releasing or receiving Courier; appends RELEASE/RECEIPT. When both exact assertions exist, creates the NORMAL_HANDOFF Transfer and marks Handoff COMPLETED in the same transaction |
| 3 | `RECONCILIATION_CASE_OPEN` | Active LOGISTICS_ADMIN or DISPATCH_SUPERVISOR with `custody.case.open`; creates exactly one Case and changes Handoff to REVIEW_REQUIRED atomically |
| 4 | `RECONCILIATION_EVIDENCE_ATTACH` | Active LOGISTICS_ADMIN or DISPATCH_SUPERVISOR with `custody.evidence.record`; attaches only a READY private evidence asset by opaque ID and digest snapshot; file bytes never travel in the envelope |
| 5 | `PHYSICAL_INSPECTION_RECORD` | Active, self-attributed LOGISTICS_ADMIN or DISPATCH_SUPERVISOR physically present; records inspector and observed_at. Database can preserve the attestation and identity, but cannot cryptographically prove physical presence |
| 6 | `RECONCILIATION_CASE_RESOLVE` | Active LOGISTICS_ADMIN only with `custody.case.resolve`; records KEEP_CURRENT_HOLDER or TRANSFER_TO_NAMED_RECEIVER. The latter creates exactly one Operations-sourced Transfer to the exact named Assignment/Courier |
| 7 | `LEGAL_HOLD_CHANGE` | Active LOGISTICS_ADMIN only with `custody.retention.manage`; typed action SET or RELEASE, mandatory reason and immutable actor/time audit |
| 8 | `EVIDENCE_DELETE_AUTHORIZE` | Active LOGISTICS_ADMIN only with `custody.retention.manage`; authorizes one explicit evidence deletion only after Case closure + 180 days, no Legal Hold, no active reference and audit/reason checks |

There is deliberately no direct `TRANSFER_APPEND` operation: normal transfer is a consequence of the second valid bilateral assertion; Operations transfer is a consequence of the authorized Resolution. There is no generic arbitrary command, no SYSTEM actor and no automatic deletion in V1.

### Payload boundaries
- `HANDOFF_INITIATE`: Handoff UUID/reference, receiving Assignment ID/reference, correlation UUID. Actor and Shipment come only from the signed header; current holder is derived and revalidated in DB.
- `HANDOFF_ASSERTION_RECORD`: Handoff reference and closed assertion kind RELEASE/RECEIPT. Courier principal is derived from actor and immutable Handoff fields, never trusted from a caller-supplied role/principal string.
- `RECONCILIATION_CASE_OPEN`: Handoff reference, closed reason code and bounded normalized narrative.
- `RECONCILIATION_EVIDENCE_ATTACH`: Case reference, opaque READY asset UUID, SHA-256 digest snapshot and closed evidence kind. MediaAssets remains owner of private bytes and stream authorization; Logistics owns admissibility and case linkage.
- `PHYSICAL_INSPECTION_RECORD`: Case reference, observed_at and bounded inspection result/attestation; inspector identity comes from header.
- `RECONCILIATION_CASE_RESOLVE`: Case reference, closed resolution code; receiver Assignment is required only for TRANSFER_TO_NAMED_RECEIVER and forbidden for KEEP_CURRENT_HOLDER.
- `LEGAL_HOLD_CHANGE`: Case/evidence scope, SET or RELEASE, mandatory reason and optional hold reference according to the final model.
- `EVIDENCE_DELETE_AUTHORIZE`: Evidence reference and mandatory deletion reason. File deletion remains a separate MediaAssets operation after the DB authorization is committed; retry must be safe and audit must survive byte deletion.

Exact field widths, reason-code values, canonical text limits, and final opaque asset reference contract remain part of physical design, not implementation.

### Authorization contract
- Django performs an early authorization check for useful application errors, then uses a command-specific signer method. That check is not authoritative for database mutation.
- PostgreSQL verifier independently checks Accounts user exists and is active, reads current LogisticsOperationsMembership and current role, maps role to the exact permission, and validates the command-specific actor/Shipment/Handoff/Assignment/Case relationships. The signed envelope contains no caller-asserted role or permission.
- Courier handoff commands require the authenticated Accounts actor ID to match the exact Courier principal reference named by the current holder or receiving Assignment.
- Operations mapping remains consistent with prior decisions: Admin + Supervisor may open/record evidence; Admin alone resolves; Admin alone manages Legal Hold and deletion. DISPATCH_OPERATOR and LOGISTICS_AUDITOR cannot mutate OP-18.
- Resolver must be active and distinct from opener and all evidence recorders. Physical inspection remains limited to active Supervisor/Admin who personally attends and self-records; remote claims and photos alone cannot establish physical Custody.

### Replay and idempotency contract
- A verifier-owned append-only command ledger uses command UUID as primary key, SHA-256 of the exact envelope bytes, globally unique nonce, key ID and operation code; a durable typed outcome is committed with the domain mutation.
- Exact retry (same command ID and same exact envelope digest) returns the original durable outcome without repeating the mutation.
- Same command ID with different bytes is rejected. Reuse of a nonce by a different command is rejected.
- First-use reservation, domain mutation, Audit/outcome writes and ledger completion share one transaction. A failed domain transaction rolls back its reservation; any retry is revalidated against current key, actor, permission and aggregate state and must still be within its validity window.
- No silent idempotency based on a caller-chosen free-form key; existing Handoff/Assertion idempotency fields can store the canonical command UUID string or be replaced by a typed command reference after schema review.

### PostgreSQL entrypoint and lock contract
Expose one Runtime-callable entrypoint only: `logistics_security.consume_signed_command(envelope_bytes, signature_bytes)`. It verifies/parses the exact envelope, applies closed operation dispatch, and returns a typed durable outcome. Internal operation functions, key registry, replay ledger and audit helpers are not executable/readable by Runtime.

The command ledger's unique-key reservation is a technical replay gate, not a domain aggregate lock. Among domain rows the order remains Shipment first, then Handoff/Custody lineage, Case/Resolution, Assignment and evidence references in the stable order defined by LOG-823. The verifier itself acquires Shipment lock and executes the complete command write set atomically; no application-side DML is allowed on protected OP-18 tables.

SECURITY DEFINER hardening follows PostgreSQL's documented requirements: dedicated non-login owner, safe fixed search_path excluding untrusted writable schemas (with `pg_temp` last where used), schema-qualified references, no dynamic SQL from payload text, PUBLIC EXECUTE revoked in the same provisioning transaction, and narrowly granted Runtime EXECUTE. Private signing seed stays outside PostgreSQL; only public verification keys are stored in a verifier-owned inaccessible registry.

### Trust boundaries and limitations
The private signing key is available to the trusted application signer process (deployment secret environment or a future managed secret service); it is never supplied by the browser, stored in PostgreSQL or exposed to arbitrary SQL. A database-only SQL injection under Runtime cannot mint Ed25519 signatures. Full compromise of the trusted application process or its signer remains a trust-root compromise and is not prevented by this boundary. Physical presence remains a human/operational attestation, not a cryptographic location proof.

The existing Catalog Ed25519 proof is a strong reusable reference for canonical binary signing, key rotation, verifier isolation, replay semantics and two-connection races, but its successful runs do not prove the proposed Logistics contract. Logistics needs its own disposable PostgreSQL 18 proof and independent security review before freeze.

This LOG-826 is a proposal only. No owner approval is inferred; no code, SQL, migration, API or tests changed/run. Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-827 — OP-18 command authorization, transaction and concurrency qualification

**READ-ONLY SOURCE REVIEW COMPLETE / CONTRACT PROPOSAL / NO OWNER APPROVAL INFERRED / NO IMPLEMENTATION AUTHORIZED.** Baseline: main at 35a63a98cc3c8d2535ae29e17e2b47319f6fb965. Reviewed Handoff/Assertion/Transfer models and services, Operations membership/permissions, Assignment lifecycle, Shipment/Assignment models, migrations 0014–0015, Custody lineage reader and Catalog Ed25519 proofs.

### Source facts and material corrections
1. Existing OP-18 write models are Handoff, HandoffAssertion and Transfer. Case, Evidence, Resolution, retention events, Logistics key registry and replay ledger do not yet exist. LOG-826 commands are proposals, not existing endpoints/functions.
2. Current Operations roles are Admin, Supervisor, Operator and Auditor. ROLE_PERMISSIONS currently contains only dispatch.manage, assignment.close and audit.read; no custody.* permission is wired.
3. handoff_services.py writes directly through Django ORM. Its assertion-conflict branch changes Handoff to REVIEW_REQUIRED and then raises inside atomic transaction, so the status change rolls back. Only explicit authorized Case opening may make PENDING → REVIEW_REQUIRED.
4. **New lock-order conflict:** close_assignment_before_pickup locks Mission, then Assignment, then Shipment rows, opposite to proposed Shipment-first Custody commands. This must be corrected before signed-command enablement. request_assignment_closure also changes Assignment state without coordinating on affected Shipment rows.
5. **New current-holder correctness gap:** close_assignment_before_pickup treats any root ShipmentCustody row as proof that its Assignment still holds Custody. After a later Transfer, that root row remains attached to the original Assignment; a former Courier may remain stuck in CLOSING. Closure must consult latest canonical Transfer lineage.
6. Migration 0015 guards row/lineage facts but does not authenticate DB caller or provide deferred commit-time source/state symmetry.
7. Catalog Ed25519 code/proofs are precedents for algorithm, canonical encoding, key lifecycle, signature, replay and race semantics only; Catalog envelope, keys, registry, SQL and grants are not Logistics implementation evidence.

### V1 authorization matrix
| Permission | LOGISTICS_ADMIN | DISPATCH_SUPERVISOR | LOGISTICS_AUDITOR | DISPATCH_OPERATOR |
|---|---|---|---|---|
| custody.case.open | Allow | Allow | Deny | Deny |
| custody.evidence.record | Allow | Allow | Deny | Deny |
| custody.case.resolve | Allow | Deny | Deny | Deny |
| custody.evidence.read | Allow | Same assigned Case/inspection task only | Allow, read-only | Deny |
| custody.retention.manage | Allow | Deny | Deny | Deny |

PostgreSQL rechecks and locks active Accounts user and current LogisticsOperationsMembership. Platform superuser alone is not OP-18 authority. Courier commands require active Accounts USER whose ID equals the exact Courier principal bound to locked Assignment/Handoff; no caller-supplied Courier ID, role or permission is trusted. Physical inspector is the authenticated active Admin/Supervisor, self-attributed and physically present; cannot be either Courier in the disputed handoff and, as Evidence recorder, cannot resolve. Resolver is active Admin and differs from Case opener and every Evidence recorder. No SYSTEM actor.

### Eight-command acceptance matrix
| Command | Actor / permission | Required predicates | Atomic effect / rejection |
|---|---|---|---|
| HANDOFF_INITIATE | Active Courier; actor is current holder | Shipment exists; holder derives from root Custody + latest unified Transfer; source Assignment matches lineage; receiver Assignment eligible and sealed manifest contains Shipment | Create one PENDING Handoff; no Transfer. Command UUID is idempotency identity; generated Handoff UUID is returned in durable outcome. Reject stale holder, self-transfer, open Handoff or ineligible receiver. |
| HANDOFF_ASSERTION_RECORD | Active Courier; exact releasing principal for RELEASE or receiving principal for RECEIPT | Handoff PENDING and bound to header Shipment; max one assertion per kind; exact Assignment/principal/Shipment; receiver remains ACCEPTED/ACTIVE with sealed manifest | Append assertion. Only after both exact independent assertions, append one NORMAL_HANDOFF Transfer and mark Handoff COMPLETED atomically. Exact retry returns prior outcome. Conflicting same-kind assertion rejects without status mutation. |
| RECONCILIATION_CASE_OPEN | Active Admin/Supervisor; custody.case.open | Exact Handoff PENDING; no Transfer/Case; current lineage matches | Create one OPEN Case and set Handoff REVIEW_REQUIRED atomically. Require closed reason code + bounded narrative. LOG-822 candidates: CONFLICTING_CUSTODY_CLAIM, PHYSICAL_HANDOFF_DISPUTE, LINEAGE_OR_ASSIGNMENT_MISMATCH, OPERATIONS_INTERVENTION. |
| RECONCILIATION_EVIDENCE_ATTACH | Active Admin/Supervisor; custody.evidence.record | Case OPEN; exact inspection Evidence belongs to Case/Shipment; asset READY; digest matches; asset not linked elsewhere | Attach opaque private asset to exact inspection Evidence. No bytes/path/key/public URL in envelope or Logistics row. |
| PHYSICAL_INSPECTION_RECORD | Active Admin/Supervisor; custody.evidence.record | Case OPEN; exact Handoff/Shipment; inspector not either involved Courier | Append immutable inspection Evidence with inspector, observed_at and bounded findings. Photo optional corroboration, never proof alone. Without qualified inspection, Case remains OPEN. |
| RECONCILIATION_CASE_RESOLVE | Active Admin; custody.case.resolve | Case OPEN and Handoff REVIEW_REQUIRED; resolver differs from opener and all Evidence recorders; revalidate holder/predecessor/evidence | Append immutable Resolution. KEEP_CURRENT_HOLDER closes Case/Handoff with no Transfer. TRANSFER_TO_NAMED_RECEIVER creates exactly one OPERATIONS_RECONCILIATION Transfer to receiver already named by Handoff. No third-party/free-text receiver. Insufficient evidence means do not resolve. |
| LEGAL_HOLD_CHANGE | Active Admin; custody.retention.manage | Exact Case/Evidence scope locked; current Hold derived from immutable events | Append HOLD_PLACED or HOLD_RELEASED with actor/time/reason. SET requires no active Hold; RELEASE requires active Hold. Case-level Hold protects all Evidence in that Case. |
| EVIDENCE_DELETE_AUTHORIZE | Active Admin; custody.retention.manage | Case CLOSED; 180 days since closed_at; no active Hold/reference; asset lifecycle permits deletion | Append explicit authorization/reason/audit. This authorizes but does not prove bytes deleted. MediaAssets performs idempotent deletion separately; Logistics preserves metadata/audit. No scheduled purge. |

**Payload correction to LOG-826:** PHYSICAL_INSPECTION_RECORD creates a case-bound inspection Evidence reference. RECONCILIATION_EVIDENCE_ATTACH must identify that exact Evidence reference as well as Case, opaque asset UUID and SHA-256; Case alone is ambiguous if multiple inspections exist. HANDOFF_INITIATE payload contains receiver Assignment UUID; Handoff UUID is generated in transaction and returned in durable outcome. Public domain references use UUIDs; internal positive Shipment DB ID remains in signed header.

**Assignment eligibility recommendation for owner review:** at initiation, source/current and receiving Assignments are ACCEPTED or ACTIVE and sealed manifests contain Shipment. At assertion/Operations resolution, receiver remains ACCEPTED/ACTIVE. Source remains exact current-lineage Assignment and must not be CLOSED; CLOSING alone does not prove Custody released because a Courier may request closure while holding the package. For KEEP_CURRENT_HOLDER, receiver eligibility is irrelevant. Proposal only, not owner decision.

### Security, replay and transaction boundary
Security preamble: parse bounded exact envelope; verify Ed25519 over exact bytes; lock selected public-key row FOR SHARE through commit and enforce key lifecycle; lock Accounts user FOR SHARE and verify active; for Operations lock exact membership FOR SHARE and derive permission; then apply replay gate. Ledger stores command UUID, exact-envelope SHA-256, globally unique nonce, key ID, operation, actor, Shipment, typed outcome/resource ref and committed time. Same ID/same bytes returns minimal prior outcome; same ID/different bytes and nonce reuse fail. Failed transaction rolls reservation back. Exact committed retry still checks key policy and current actor authorization before disclosing outcome, but does not re-execute aggregate mutation.

Domain lock order, skipping inapplicable rows:
1. All affected Shipment rows FOR UPDATE, ascending PK (first domain lock).
2. Mission rows, ascending PK.
3. Handoff rows, ascending PK.
4. Case rows, ascending PK.
5. Root ShipmentCustody and latest canonical Transfer lineage.
6. MissionAssignments, ascending PK; revalidate status, Courier, sealed manifest and Shipment membership.
7. Assertion, Evidence, Resolution and retention-event rows, ascending PK.
8. Private asset metadata rows. Never lock/read file bytes here.

Multi-Shipment operations lock all affected Shipment rows sorted before Mission/Assignment. Current close_assignment_before_pickup order must change; request_assignment_closure must coordinate with affected Shipment rows. Holder/closure checks use latest Transfer projection; root ShipmentCustody is genesis, not necessarily current holder. No filesystem/object-storage/HTTP/SMS/notification I/O while domain locks are held.

### Required concurrency outcomes
- Same command UUID + exact bytes: one mutation, other returns same outcome.
- Same UUID/different bytes or same nonce/different UUID: reject conflict.
- Two initiations for one Shipment: one PENDING Handoff.
- RELEASE/RECEIPT race: sequentially serialized, exactly one Transfer and COMPLETED transition.
- Case open vs final assertion: one valid ordering wins; no mixed state.
- Receiver Assignment closure vs receipt/Operations transfer: common Shipment→Mission→Assignment locks and post-lock revalidation determine winner.
- Membership revoke vs Operations command and key revoke vs command: row locks linearize outcomes.
- Legal Hold vs deletion: Case/Evidence locks serialize, but exact irreversible deletion point and Hold after authorization/before physical deletion remain open.

### Runtime/database boundary
One Runtime-callable function: logistics_security.consume_signed_command(bytea, bytea). Runtime cannot execute parser/key/replay/mutation helpers. Revoke direct Runtime INSERT/UPDATE/DELETE/TRUNCATE on protected Handoff, Assertion, Transfer and future Case/Evidence/Resolution/Retention tables; retain minimum read grants. Replace all Django ORM OP-18 writes, including Courier initiation/assertion, with command-specific signer adapters before revoking grants; no direct-write fallback. Use dedicated NOLOGIN owner/verifier, separate migrator, schema-qualified references, fixed safe search_path, no payload-driven dynamic SQL, PUBLIC EXECUTE revoked and narrowly granted Runtime EXECUTE. Logistics private signing seed/key namespace remains separate from Catalog. Candidate lifetime five minutes, future skew 30 seconds, DB time authoritative, expiry exclusive; recheck after lock waits. Logistics-specific PostgreSQL 18/pgsodium proof is mandatory; Catalog proof is not Logistics proof.

### Remaining gates
- Correct Assignment closure lock order/current-holder calculation and add former-root-Courier regressions.
- Confirm Assignment status rules at initiation/assertion/resolution.
- Define Operations conflict signal/queue; invalid Courier commands do not silently open Case.
- Finalize inspection Evidence/photo relationship.
- Prove Legal Hold vs DELETE_PENDING/byte-deletion race and idempotent FILE_DELETED acknowledgement.
- Finalize Supervisor evidence-read scope/access-audit failure behavior.
- Finalize key bootstrap/rotation, PostgreSQL extension, DB role provisioning/rollback, binary widths/reason registry/text bounds/isolation/retry/outcome schema.
- Decide whether denied attempts need separate durable security audit.

**Stage result:** LOG-827 completes source-level command/permission/transaction/concurrency qualification. Proposal only; no owner approval or Physical Design Freeze. No code/model/migration/SQL/API/test/CI changed or ran. OP-18 remains IMPLEMENTATION NOT QUALIFIED; Implementation Authorization NO-GO.

## LOG-828 — Shipment-first Assignment lifecycle correction (2026-12-03)

**CODE CHANGE COMMITTED / BOTH FOCUSED CI WORKFLOWS PASSED / NO OP-18 IMPLEMENTATION AUTHORIZED.** Implementation commit: 96eb301acf7b38ff19e19218fd77c3ea5ed184a1. This stage expanded beyond the two initial functions after a complete select_for_update() scan showed other Mission/Assignment paths participating in the same lock inversion.

### 1. Root-cause confirmation
- close_assignment_before_pickup previously locked Mission → Assignment → Shipment, then used any root ShipmentCustody row attached to the Assignment as proof that it remained current holder. The root row is genesis evidence and is immutable; it does not move when later Transfers happen.
- request_assignment_closure locked Mission/Assignment without coordinating on any Shipment in the Assignment's sealed manifest.
- Dispatch issuance/acceptance locked Mission before manifest Shipments.
- Courier arrival/receipt/reconciliation locked Mission/Assignment before the exact Shipment.
- Orders revocation reconciliation locked Mission/Offer/Assignment/PickupAttempt before Shipment.
- Custody handoff services and Mission manifest creation already acquired Shipment first. The mixed ordering created real cross-path deadlock risk.

### 2. Implemented changes
The following paths now use Shipment-first ordering:
1. Assignment close/request: pre-read immutable sealed-manifest membership, lock every affected Shipment in ascending PK order, then lock Mission and Assignment; revalidate manifest identity/seal.
2. Dispatch offer issuance/acceptance: pre-read the immutable offer/manifest membership, lock all Shipment rows in ascending PK order, then Mission, Offer and Assignment; revalidate the latest manifest after locks.
3. Pickup arrival, receipt and Courier reconciliation: resolve the exact Shipment from immutable attempt/reference hints, lock Shipment first, then Mission, Assignment and attempt/evidence rows; revalidate Assignment manifest membership and status.
4. Orders revocation consumer: lock exact Shipment before Mission(s), Offer(s), Assignment(s) and PickupAttempt(s). Inbox event remains the outer integration lock, consistent with the existing recovery path.
5. Assignment closure now derives current holder as latest Transfer receiver, falling back to root ShipmentCustody assignment only when no Transfer exists. An Assignment is treated as having safely relinquished custody only when immutable Transfer lineage proves it released the Shipment and another Assignment is now current holder. If any manifest Shipment remains with this Assignment, it stays CLOSING. Pre-pickup ambiguity still requires the existing bilateral non-handover evidence.

### 3. Regression and CI
- Added test_assignment_closes_after_custody_transfers_out_of_its_root_lineage to prove the original Courier can close after a confirmed transfer to the next Assignment while the immutable root ShipmentCustody still points to the original Assignment.
- Updated .github/workflows/logistics-validation.yml path filters to re-include the touched dispatch, assignment, pickup, consumer and regression-test files. They were previously explicitly excluded, so those changes would not have triggered the Logistics validation workflow.
- **CI PASSED:** Logistics Validation #99 (run 47003431299) — 112 Logistics tests; Orders Logistics Focused Validation #171 (run 47003431289) — 166 focused Orders/Shipment tests. Django configuration and migration-consistency checks passed in the Logistics workflow. These are the exact scopes run; this is not a claim that the entire repository test suite ran.

### 4. Deliberately unchanged
No Django model or migration changed. No OP-18 Case/Evidence/Resolution/Retention schema, signed-envelope verifier, permission registry, replay ledger or SQL function was implemented. The change fixes the current application-level Shipment/Assignment lock inversion and current-holder closure bug; it does not claim that PostgreSQL raw-SQL writer isolation or the future OP-18 SECURITY DEFINER boundary is complete.

### 5. Remaining design/owner gates
- Assignment status policy proposal: initiation requires source/current and receiving Assignments ACCEPTED/ACTIVE. If the source requests closure after a Handoff is already initiated, its CLOSING state should not erase the pending physical duty; it may still submit its exact RELEASE. The receiver must remain ACCEPTED/ACTIVE at RECEIPT and at Operations transfer. A failed receiver eligibility check must not create a Transfer. This policy is not yet enforced by the signed-command path.
- Evidence read scope proposal: Admin and Auditor may read all Case evidence (Auditor read-only); Supervisor may read only a Case they opened or for which they recorded Evidence; Operator has no access. This avoids introducing a separate Case-assignment model in V1. This refines LOG-827's "assigned Case" wording because no Case-assignment entity exists in current source.
- Legal Hold/deletion race proposal: preserve the owner-approved LOG-817 policy (open Case + at least 180 days after closure; active Hold blocks deletion; explicit managerial authorization; no automatic purge). To linearize the irreversible operation, propose that the MediaAssets worker and Hold command lock Case → Evidence → private asset metadata in the same order. Transition to DELETING is the irreversible deletion claim: if Hold commits first, deletion is blocked; if DELETING commits first, a new Hold is rejected and audited. The exact point-of-no-return policy requires owner approval before Physical Design Freeze.
- Cross-event sibling-reconciliation locking, evidence-read audit failure behavior, denied-command security audit, key lifecycle/bootstrap, exact envelope widths and Logistics-specific PostgreSQL 18 proof remain to be finalized.

**Stage result:** the Assignment/Dispatch/Pickup/Orders-consumer application paths now share Shipment-first aggregate locking, and the root-Custody/current-holder defect is corrected in source. Both focused CI workflows passed. Physical Design Freeze remains NO; Implementation Authorization remains NO-GO.

## LOG-829 — Orders sibling-event concurrency, Assignment eligibility and evidence lifecycle qualification (2026-12-03)

**SOURCE AUDIT AND DESIGN QUALIFICATION COMPLETE / NEW DEADLOCK AND HANDOFF GATES FOUND / NO CODE OR TESTS CHANGED.** Baseline commit: 6e600933e2a4807ff9b6498bfc6dabd2f14f2c4b.

### 1. Orders revocation sibling-event deadlock — confirmed
Source: logistics/integrations/recovery.py, especially recover_pre_pickup_revocation() and _resolve_sibling_revocation_events().

The current recovery transaction locks the triggering Inbox event, then Shipment → Mission → Assignment → Pickup/evidence. After those domain locks, it queries and SELECT FOR UPDATE-locks sibling Inbox events belonging to the same sealed Assignment manifest. Two concurrent recoveries can deadlock:
- Transaction A owns Inbox event A, Shipment A and the shared Mission/Assignment, then waits for sibling Inbox event B.
- Transaction B owns Inbox event B and Shipment B, then waits for the same Mission/Assignment held by A.
- A waits for B's Inbox row while B waits for A's domain lock: a cycle.

This is not hypothetical ordering ambiguity; the two paths acquire the same lock classes in opposite order. LOG-828's ordinary single-event consumer order (Inbox event → Shipment → Mission...) is compatible with the following recovery-specific multi-event protocol.

**Required repair protocol (not yet implemented):**
1. Read immutable hints without row locks: triggering event, exact active Assignment, sealed manifest Shipment IDs, and candidate sibling Inbox event IDs. This is discovery only; none of these reads authorizes mutation.
2. Lock the complete candidate Inbox event set, including the trigger, in one global deterministic order by Inbox primary key. Do not lock any Shipment/Mission/Assignment before this step.
3. Lock every Shipment in the sealed manifest in ascending internal PK order.
4. Lock Mission rows, Assignment rows, PickupAttempt rows, and supporting Store/Courier evidence rows in ascending PK order within each class.
5. Revalidate after locks: exact trigger event state/source identity, active Assignment and sealed-manifest identity, all Shipment identities, each sibling's exact authorization/generation/vendor-order/snapshot digest, status/error eligibility, and absence of an existing recovery audit.
6. Update only the already-locked sibling event set. Never acquire a new Inbox row lock after acquiring a domain lock. A sibling event discovered after the preflight set is locked remains unresolved for a later recovery; do not expand the lock set mid-transaction.
7. Persist the triggering and sibling recovery audits and event transitions in the same transaction. A stale or conflicting sibling is skipped, not force-resolved.

The ordinary consumer continues to lock one Inbox event before its single Shipment. Concurrent recovery now takes the Inbox set first, so the common prefix is compatible. All multi-Shipment locks are sorted. Recovery still requires bilateral, exact, immutable physical non-handover evidence; this lock repair does not broaden its authority.

### 2. Current Courier handoff eligibility gap
Source: logistics/pickup/handoff_services.py.
- Initiation validates the current source Assignment as ACCEPTED/ACTIVE and the receiver as ACCEPTED/ACTIVE with the exact Shipment in its sealed manifest.
- At second assertion completion, _complete_if_reconciled() checks the two principal-bound assertions and predecessor Transfer, but does not revalidate the receiver Assignment's current status or sealed-manifest membership. A receiver that became CLOSED/otherwise ineligible after initiation could still become the Transfer receiver.
- Source Assignment may legitimately become CLOSING after requesting closure while a pending physical handoff remains. CLOSING must not cancel its obligation or prevent its exact RELEASE. CLOSED or RECONCILIATION_REQUIRED must not be treated as a valid releasing state.
- Receiver must still be ACCEPTED/ACTIVE, active as an Accounts principal, and contain the exact Shipment in its sealed manifest at RECEIPT/Transfer commit. If not, record the physical assertion as immutable evidence, do not append Transfer, and route the handoff to controlled reconciliation once the Case command exists.
- Operations TRANSFER_TO_NAMED_RECEIVER must repeat the same receiver eligibility checks at resolution time. KEEP_CURRENT_HOLDER does not depend on receiver eligibility.

A second related gap: _complete_if_reconciled() can commit Handoff REVIEW_REQUIRED on predecessor mismatch without a Case. Future OP-18 invariant requires the only supported PENDING → REVIEW_REQUIRED transition to be atomic with authorized Case creation. This must be reconciled before the deferred Case/Handoff constraint is frozen. The conflicting same-kind assertion branch raises inside atomic after setting REVIEW_REQUIRED, so that attempted status mutation rolls back; do not mistake it for a durable Case-opening path.

### 3. Operations Evidence read scope — recommended V1 rule
No Case-assignment entity exists in current source. Avoid creating one just for read filtering.
- LOGISTICS_ADMIN: read all Case Evidence; may mutate only according to the separately defined command permissions.
- LOGISTICS_AUDITOR: read all Case Evidence and audit records, read-only.
- DISPATCH_SUPERVISOR: read a Case only if they are its opener or an immutable Evidence/inspection recorder on that Case.
- DISPATCH_OPERATOR: no OP-18 Evidence read or write authority.
- No matching opener/recorder relationship means deny. Every attempted private stream must be authorized by Logistics and audited by MediaAssets. If the access-audit append fails, fail closed before streaming any bytes.

This is a least-privilege design recommendation, not an additional owner-approved policy decision. It refines LOG-827's earlier "assigned Case/inspection task" language; no implicit assignment model is assumed.

### 4. Legal Hold versus physical deletion — LOG-817 policy preserved; race semantics still require owner review
Owner-approved policy remains unchanged: retain while Case is open; retain at least 180 days after closure; Legal Hold blocks deletion; explicit managerial authorization with reason/audit; no automatic purge. Hold SET/RELEASE must be append-only and record actor, time and reason.

The current media_assets app does not implement the required operational evidence lifecycle or a deletion worker. Existing MediaAsset is a separate Catalog/Store image-processing and rights-review object; it must not be reused as OP-18 evidence. Continue with a separate byte-preserving PrivateEvidenceAsset capability inside media_assets, preserving original bytes and SHA-256, no derivative, no public URL, and independent per-read audit/retention.

**Proposed race protocol for owner review:**
- DELETE_PENDING is a cancellable queue state, not the point of no return.
- Hold command and deletion worker serialize on Case → Evidence → PrivateEvidenceAsset rows, with asset rows sorted by ID.
- The worker rechecks Case closure + 180 days, no active Hold, no active reference and exact manager authorization, then commits an immutable deletion-claim event/state while holding the shared lock set.
- Only after that claim commits does it perform idempotent external byte deletion outside DB locks; final FILE_DELETED acknowledgement is a separate durable event. A failed storage delete retries the same claim; it does not create a second authorization.
- To avoid pretending a database transaction can atomically lock external storage, the proposed point of no return is the committed deletion claim. A Hold SET that commits before the claim blocks it. A Hold request after claim would be rejected and separately audited/alerted because bytes may already be irreversibly deleting.

**Owner decision still required:** whether a committed deletion claim is the accepted cutoff after which a new Legal Hold cannot be honored, or whether the product must provide a different stronger legal-hold guarantee. Do not implement this race policy or call DELETE_PENDING irreversible before that decision. LOG-817 itself approved retention/hold/manual authorization/no-auto-purge, not this exact race cutoff.

### 5. Test and workflow coverage gap
- No dedicated Logistics integrations/recovery test module was found in the repository tree. Existing Logistics tests cover Dispatch, Assignment, Pickup, Operations membership and normal Courier handoff, but not the sibling-event recovery transaction described above.
- .github/workflows/logistics-validation.yml excludes logistics/integrations/** by default and only re-includes consumer.py; recovery.py and a future integration recovery test path are not explicitly included.
- LOG-828's 112 Logistics and 166 Orders/Shipment focused tests did not validate this recovery deadlock or the receiver-status-at-RECEIPT gap. Those passing results remain valid for their executed scopes, not evidence for these uncovered paths.

**Required LOG-830 regression suite:** two-connection PostgreSQL test for overlapping sibling recoveries and deterministic event/Shipment lock acquisition; stale/new sibling discovered after preflight; source snapshot mismatch; already-audited sibling; receiver Assignment closed/deactivated/manifest changed between handoff initiation and receipt; source Assignment CLOSING allowed to release but CLOSED/RECONCILIATION_REQUIRED denied; no Transfer on failed receiver eligibility; no durable REVIEW_REQUIRED without exactly one matching Case; Legal Hold/deletion race only after owner decision.

### 6. Stage disposition
LOG-829 completes the source-level audit and records the deterministic correction and owner-review choices. **No source, model, migration, SQL, tests or workflow changed; no CI was run.** Physical Design Freeze remains NO. Implementation Authorization remains NO-GO. Next: LOG-830, implement the Inbox-set-first recovery lock protocol and handoff eligibility/Case-transition fixes with focused PostgreSQL regressions; resolve the deletion-claim cutoff with the owner before freezing retention DDL.

## LOG-830 — Implement recovery lock-set correction and handoff eligibility guards (2026-12-03)

**IMPLEMENTATION PARTIAL / CODE AND REGRESSION TESTS CHANGED / CI NOT YET OBSERVED.**

Implemented:
- Orders recovery now performs non-authoritative preflight discovery, locks the complete candidate Inbox-event set in ascending PK order before Shipment/domain locks, and passes that fixed lock set into sibling resolution.
- Courier handoff completion now locks source/receiver Assignments in deterministic PK order, permits source CLOSING for its exact RELEASE, rejects CLOSED/RECONCILIATION_REQUIRED source completion, and revalidates receiver ACCEPTED/ACTIVE plus sealed-manifest membership before Transfer creation.
- Automatic predecessor mismatch no longer writes an unpaired durable REVIEW_REQUIRED state.
- Added handoff regressions for receiver closure after initiation and source CLOSING release.
- Validation workflow now explicitly triggers on recovery.py changes.

Not yet closed:
- No dedicated two-connection PostgreSQL regression for overlapping sibling recovery transactions has been added yet.
- No CI run was observed for HEAD 592bd7f21b9f6d2f5df6ded13383b87b9ab34022.
- Legal Hold/deletion-claim cutoff remains an owner decision.

Stage disposition: Physical Design Freeze remains NO. Next: LOG-831.

## LOG-831 — PostgreSQL recovery lock-order regression added (2026-12-03)

Implemented:
- Centralized the recovery Inbox lock-set operation in _lock_recovery_inbox_set().
- Added a real PostgreSQL TransactionTestCase using two concurrent database connections/threads. Both callers intentionally provide the same Inbox rows in opposite input order; the recovery helper must acquire them in one deterministic PK order.
- The test asserts both transactions complete and both observe the same sorted lock order.

Qualification:
- The regression is present in the repository, but no GitHub Workflow Run is currently observable for HEAD 90d08b5556312c897a8ecac517500fc697cc1c0c. Therefore CI execution is not claimed.
- OP-18 Legal Hold/deletion-claim cutoff remains an owner decision.
- Physical Design Freeze remains NO; Implementation Authorization remains NO-GO.

Next: inspect actual CI when available, then close any failure before OP-18 freeze.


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


## LOG-834 — Recovery Shipment identity lookup and Handoff regression repair (2026-12-03)

The failed PostgreSQL CI run #116 executed 115 tests and reported six errors. Five Recovery tests shared one defect: the preflight Assignment query compared the Inbox's public shipment_reference with the manifest relation's internal shipment_id primary key. The recovery command now resolves the Shipment by its immutable public reference during non-locking preflight and filters the manifest by the resulting internal PK. The Shipment row itself is still locked only after the complete deterministic Inbox lock set, preserving the approved lock order.

The sixth error was a test bypassing the Assignment lifecycle boundary by directly saving CLOSED. The Handoff regression now closes the receiver Assignment through close_assignment_before_pickup() with a Dispatch Supervisor membership, then verifies that receipt is rejected and custody remains with the releasing Courier.

Code commit: 31ffbbf60221b3db6260d4902e0756a28d100bbf. Test commit: 450a0336c78e34329c4ecfc541ece3b890d21dc7.

These are bounded correctness/test repairs, not a relaxation of recovery eligibility or custody controls. No schema or migration change was made. CI for the repaired HEAD remains pending; no passing result is claimed.

## LOG-834 CI verification addendum (2026-12-03)

The repaired main HEAD `4ed2e2884ac125b260282b4efe7fa5e6e4c109a9` passed GitHub Actions Logistics Validation #127 (run `47009329075`, job `143925172107`). The job completed Django configuration and migration-consistency checks and ran 115 Logistics tests successfully on PostgreSQL 18.6 + PostGIS. The two-connection deterministic Inbox lock-order regression passed. This confirms the bounded LOG-834 Recovery/Handoff repairs on this exact HEAD; it does not claim Full Suite, Orders-focused workflow, Production, or pilot qualification. No owner policy or OP-18 implementation authorization is created by this CI result.


## OP-18 owner decision — Legal Hold / deletion-claim cutoff (2026-12-03)

**OWNER-APPROVED.** The committed deletion claim is the point of no return for V1 evidence deletion. Before `DELETE_CLAIMED` commits, a new Legal Hold request may be accepted; the deletion worker must serialize the Hold and claim through the shared Case → Evidence → private-asset metadata lock set and recheck all eligibility predicates. If the Hold commits first, deletion is blocked. If `DELETE_CLAIMED` commits first, a subsequent Legal Hold request cannot stop that already-claimed deletion and must be rejected with actor, time, reason and audit/alert record. The claim is recorded only after case-closure/180-day retention, no active Hold/reference, and explicit managerial authorization with reason have been verified. External byte deletion occurs outside database locks and is idempotent/retryable; a separate `FILE_DELETED` acknowledgement records confirmed completion. A failed or uncertain storage operation remains recoverable and must not be falsely marked deleted. Existing LOG-817 retention policy remains unchanged: retain while Case is open and at least 180 days after closure; active Hold blocks deletion; no automatic purge.

This decision closes only the owner-policy question. It does **not** itself freeze OP-18 physical design or authorize implementation. Remaining design proof includes shared lock protocol, worker retry/reconciliation semantics, immutable audit, access control and adversarial concurrency tests.

## CI #128 verification (2026-12-03)

GitHub Actions Logistics Validation #128 completed successfully on exact documentation HEAD `8feb5e43793e959d1630808cd651727e163e1f57` (run ID `47011303151`, job ID `143929574152`). Django configuration checks and migration consistency passed; PostgreSQL 18.6 + PostGIS Logistics suite passed **115 tests in 49.789s**, including `test_two_postgresql_recovery_lockers_use_one_deterministic_inbox_order`. This validates the Logistics workflow on this commit; it is not Full Suite, Orders-focused CI, production or pilot qualification.


## LOG-835 — OP-18 final physical-design source audit (2026-12-03)

**READ-ONLY SOURCE AUDIT / DESIGN FINDINGS ONLY / NO IMPLEMENTATION AUTHORIZATION.** Baseline: `f87b6c7fa4f3ae57051ea4c1f030c31c2cfc5b80`. Reviewed current main source for `logistics/operations/{models,services}.py`, `logistics/pickup/{handoff_models,handoff_services}.py`, migration `0015_courier_custody_database_guards.py`, `media_assets/{models,services,storage}.py`, existing Custody and Operations authorization tests, and the OP-18 root contracts.

### Verified implementation boundary
1. Current Logistics Operations membership roles are Admin, Dispatch Operator, Dispatch Supervisor and Auditor. The live permission map exposes only `dispatch.manage`, `assignment.close`, and `audit.read`; none of the proposed `custody.*` permissions is wired.
2. Current source has Handoff, HandoffAssertion and normal CourierCustodyTransfer only. No OP-18 Case, Evidence, Resolution, Hold/Retention event, PrivateEvidenceAsset, Logistics signing-key registry or command replay ledger exists.
3. Normal Handoff/Assertion writes are direct Django ORM transactions. Migration 0015 installs immediate PostgreSQL BEFORE triggers for append-only and local lineage facts, but no deferred commit-time Transfer↔terminal-Handoff symmetry, no authenticated DB command boundary, and no Runtime DML revocation is implemented.
4. Existing MediaAsset is image-only, derivative-producing and rights-review governed. It is not operational evidence storage. Current media_assets source has no OP-18 per-read access audit or deletion worker. The private storage backend is only a storage foundation, not a qualified evidence lifecycle.

### Lock-order conformance finding
The documented OP-18 domain order remains a proposal, not a source-proven invariant. Current Handoff initiation locks Shipment, then an existing Handoff idempotency row, then root/latest Custody lineage, then receiving Assignment; it does not explicitly lock the relevant Mission row. Assertion recording locks Shipment → Handoff → Assertion idempotency/evidence row, and only then the completion helper locks Assignments and latest Transfer; it also does not explicitly lock Mission. This differs from the proposed common order (Shipment → Mission → Handoff → Case → Custody lineage → Assignment → assertion/evidence/retention → private asset). This is a lock-order conformance gap and potential inversion surface; it is not a claim that a particular deadlock was reproduced.

Before Freeze, define one exact lock protocol for every Custody writer and lifecycle command. Recommended: authenticate/verify command and lock key/user/membership rows; reserve or resolve the independent command-replay record; then lock all Shipment rows sorted, all affected Mission rows sorted, Handoff rows sorted, Case rows sorted, Custody root/latest Transfer lineage, Assignment rows sorted, then assertion/Evidence/Resolution/Retention rows sorted, and finally private-asset metadata rows sorted. Never access file bytes or perform network/storage I/O while domain locks are held. The command ledger is a separate pre-domain serialization class and must not be confused with Assertion/Evidence rows. All normal Courier commands must be migrated to the same command boundary before direct Runtime DML is revoked from Handoff/Assertion/Transfer tables.

### Deletion/Hold concurrency refinement
The owner-approved `DELETE_CLAIMED` cutoff is retained. The shared serialization set must cover the Case, all Evidence in scope, and the exact PrivateEvidenceAsset metadata row(s); every path that can place/release a Hold, attach/detach an asset, close/reopen a Case, authorize deletion, claim deletion, or acknowledge deletion must use a compatible lock order and revalidate references after locking. The claim transaction must persist immutable claim identity, asset digest/version, authorization reference, and an outbox/work item atomically. The external worker performs idempotent byte deletion outside DB locks, then records `FILE_DELETED` only after positively confirming absence/deletion. Retry must target the same claim; ambiguous storage outcomes remain pending/reconcilable, never falsely deleted. Backup/restore must preserve claim and audit state and must not resurrect deleted bytes as an accessible asset.

### Access and authorization design recommendation (not owner-approved yet)
- Admin: read all Case Evidence; mutation only through command-specific permissions.
- Auditor: read all Evidence/audit, read-only.
- Supervisor: read only Cases they opened or for which they recorded immutable Evidence/inspection; no new Case-assignment subsystem in V1.
- Operator: no OP-18 Evidence read/write.
Every stream attempt is authorized by Logistics and independently access-audited by the evidence capability; if the access-audit append fails, fail closed before returning bytes. The opener and every Evidence recorder are ineligible to resolve that Case. Inspector is an active, physically present Admin/Supervisor, self-attributed, and not either Courier in the disputed handoff. Resolver is a different active Admin.

### Freeze blockers after this audit
A. Reconcile all Custody writers to one lock protocol, including Assignment closure and membership/key revocation interactions; add two-connection adversarial tests.
B. Finalize and prove the deferred PostgreSQL commit-time invariant matrix for source XOR, Handoff/Case/Resolution cardinality, terminal outcomes, Shipment binding, receiver binding and predecessor continuity.
C. Decide the least-privilege Evidence read policy and specify read-audit failure behavior.
D. Specify command-key bootstrap/rotation/revocation, replay ledger schema/retention, exact canonical envelope limits, signer custody and PostgreSQL role/extension provisioning/rollback. Catalog proofs remain precedent only.
E. Specify private evidence ingest/attach/read/delete, claim outbox, idempotent worker, uncertain failure recovery, backup/restore and orphan cleanup.
F. Produce Logistics-specific PostgreSQL 18 adversarial test plan and execute it only after implementation authorization.

**Stage outcome:** OP-18 policy gate is closed for the owner-approved deletion-claim cutoff. Physical Design Freeze remains **NO**. Implementation Authorization remains **NO-GO**. No code, model, migration, SQL, API or test was changed or run in LOG-835.


## OP-18 owner decision — Evidence access policy (2026-12-03)

**OWNER APPROVED.** The owner approved the following least-privilege V1 policy:
- `LOGISTICS_ADMIN`: may read all OP-18 Case Evidence; mutations remain limited to explicit command permissions.
- `LOGISTICS_AUDITOR`: read-only access to all Evidence and associated audit records.
- `DISPATCH_SUPERVISOR`: may read Evidence only for Cases they opened or for which they recorded immutable Evidence/inspection; no separate Case-assignment subsystem is introduced in V1.
- `DISPATCH_OPERATOR`: no OP-18 Evidence read or write access.

Every Evidence access attempt must be access-audited. If the audit append fails, access fails closed before any bytes are returned. This is an owner-approved policy decision, not an implemented capability or a Freeze/Implementation authorization.


## CI #130 result (2026-12-03)

Workflow run #130: [Logistics app checks](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47012259398), run ID `47012259398`, job ID `143932851688`, commit `bdc0f9cb34f21931ff6a2393a42150d2b423b016`. Result: **completed / success**. Python 3.14.10; PostgreSQL 18.6 with PostGIS 3.6; Django configuration check PASS; migration consistency check PASS; Logistics test suite **115 tests, OK, 36.789s**. The suite includes the existing competing-handoff, concurrent RELEASE/RECEIPT, idempotent assertion replay, and PostgreSQL two-connection recovery lock-order tests. CI emitted expected database error log entries from negative-path guard tests; the test suite passed. This is the existing Logistics app validation workflow, not OP-18 feature qualification, not a full-platform suite, and not Production/Pilot qualification. No OP-18 code was introduced by this documentation-only change.


## LOG-836 — Owner approval and CI #130 evidence (2026-12-03)

Owner decision: approve the V1 Evidence access matrix and fail-closed access-audit rule recorded above. Supervisor read scope is limited to Cases opened by that Supervisor or in which that Supervisor recorded immutable Evidence/inspection; no assignment subsystem is added. Auditor is read-only across all Evidence/audit; Admin reads all Evidence; Operator is denied. All reads must be access-audited, and audit append failure blocks byte delivery.

CI #130 succeeded on LOG-835 commit `bdc0f9cb34f21931ff6a2393a42150d2b423b016`: Python 3.14.10, PostgreSQL 18.6/PostGIS 3.6, Django checks PASS, migration consistency PASS, 115 Logistics tests PASS in 36.789s. Existing concurrency/recovery regressions passed. This CI does not exercise the newly approved OP-18 policy because that policy remains documentation-only and no OP-18 implementation exists.

**Gate status unchanged:** owner policy decision closed; Physical Design Freeze **NO**; Implementation Authorization **NO-GO**. Remaining blockers include unified lock protocol across all Custody writers and Assignment closure, deferred commit-time PostgreSQL invariants, Logistics-specific signed-command/key/replay/DB-role design, private evidence lifecycle and worker recovery, and adversarial PostgreSQL 18 qualification.

## LOG-837 — Custody/Assignment lock-graph source audit (2026-12-03)

**Scope:** read-only audit of the current `main` source at `1fb265d60ee6cb1b30c61ee6beabe495ebc925e5`; no application code, migration, SQL, API, or tests were changed or executed in this stage.

**Confirmed existing paths:** Pickup and Assignment closure/request paths use ascending Shipment PKs, then Mission, then Assignment. Dispatch offer issue/accept uses Shipment(s) then Mission then Offer/Assignment. The Store handover writer has its own order (Order → VendorOrder → Store → Fulfillment Authorization → Readiness/Nomination → StorePackageHandover); the Logistics receipt path reaches the Store handover only after Shipment → Mission → Assignment → PickupAttempt. The inspected Store writer does not lock Logistics Shipment/Mission/Assignment rows, so no reverse edge was found in that pair of paths.

**Custody-path divergences:** Handoff initiation locks Shipment, then idempotency/Handoff and Custody lineage, and only later the receiving Assignment; it does not explicitly lock the involved Mission rows. Assertion recording locks Shipment and Handoff before its replay/assertion rows; its completion helper then locks source/receiver Assignments and the latest Transfer. In addition, `ShipmentCustody.select_for_update().select_related("assignment")` and Handoff `select_for_update()` queries joined to Assignment/Custody can implicitly lock joined rows unless lock targets are scoped. Thus the effective lock set/order is broader and less explicit than the source line order suggests. This is a lock-order conformance gap, not a reproduced deadlock.

**Recommended common domain order (design proposal, not yet implementation authorization):** (1) for privileged Operations commands only, lock and re-check the authenticated Accounts User and its Logistics Operations Membership before domain locks; (2) lock all involved Shipment rows in ascending PK order; (3) all involved Mission rows in ascending PK order; (4) all involved Assignment rows in ascending PK order; (5) PickupAttempt/Receipt and any Store-side handover row required by that command, in the existing scoped order; (6) Custody root and existing Transfer lineage rows in deterministic order; (7) Handoff rows; (8) assertion and OP-18 Case/Resolution/Retention rows; (9) private-evidence asset metadata rows. For initial Pickup, create the root Custody only after its PickupAttempt, Store handover and CourierReceipt prerequisites have been locked/validated; for a Courier-to-Courier Handoff, lock the existing Custody/Transfer lineage before the Handoff and its Assertions. Re-read eligibility and lineage predicates after acquiring the complete relevant lock set. Keep external storage/network I/O outside domain locks.

Use `select_for_update(of=("self",))` whenever joined objects are only being loaded and are not deliberately part of the lock set. This applies not only to the Custody-root and Handoff queries identified above, but also to Assignment queries joined to ManifestRevision. Explicitly lock any joined Mission/Assignment/Custody rows at their designated phase rather than relying on ORM join-lock side effects. Inserts also invoke PostgreSQL FK checks (KEY SHARE on referenced parent rows); the design must account for these implicit FK locks and keep parent rows acquired in the same canonical order before child inserts.

**Authorization race:** `has_permission()` currently reads Membership without `FOR UPDATE`, and Assignment closure checks that permission after domain locks have already been acquired. Membership grant/update serializes active-admin rows and target Membership rows, but does not acquire Logistics domain locks. A privileged OP-18 command therefore needs a fresh, locked User/Membership authorization check before Shipment locks; otherwise a concurrent membership deactivation/demotion may race with command authorization. The Accounts User active flag is also not locked by the current permission helper. No Logistics signing-key registry or key-revocation ledger exists in the audited source; that remains a separate OP-18 design item.

**Status:** source graph reviewed; common ordering is a recommended target, not an approved physical design. Physical Design Freeze remains **NO** and Implementation Authorization remains **NO-GO**. Next design work: map every OP-18 command and all normal Custody writers onto this order, resolve any remaining cross-module lock edges, then specify the deferred PostgreSQL invariant matrix. No new CI result is claimed for this documentation update.


## LOG-839 — Cross-module lock-graph evidence (2026-12-03)

Read-only audit base: `5ba22d4ce4fcae0c6a845d0e97a877379c8b0952`. CI run [47014225540](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47014225540) passed 115 existing Logistics tests on PostgreSQL 18.6/PostGIS; this does not qualify OP-18.

The audit records no new owner/product decision. It identifies design gaps: Accounts User activation/deactivation has no shared lock-aware lifecycle service in the inspected source; privileged Operations permission and membership mutation do not lock/revalidate User rows; Orders shipped-state Custody verification uses joined `select_for_update()` without explicit lock scope; Handoff/Assertion/Transfer writers are not yet aligned to LOG-838's canonical phases; and migration 0015 lacks deferred commit-time Transfer↔COMPLETED-Handoff symmetry. Store/Orders use Order → VendorOrder → Store → Authorization → evidence ordering, while Shipment's Orders/Store source identities are scalar references rather than FKs. No deadlock was reproduced.

No implementation authorization is implied. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**. The next design task is to finish the canonical actor User/Membership protocol, all FK/implicit lock edges and the deferred invariant matrix.


## LOG-840 — OP-18 deferred final-state matrix (design consolidation)

LOG-840 records no new product decision; it consolidates the existing same-ledger and outcome semantics. Normal handoff completion requires exactly one NORMAL_HANDOFF Transfer and both exact authenticated assertions. Operations Case opening requires exactly one OPEN Case while Handoff is REVIEW_REQUIRED and no Transfer/Resolution. Resolution outcomes remain KEEP_CURRENT_HOLDER (closed Case/Resolution, zero Operations Transfer) or TRANSFER_TO_NAMED_RECEIVER (closed Case/Resolution, exactly one Operations-sourced Transfer to the Handoff's immutable named receiver). An unresolved case remains open; it is not a third Resolution outcome. The complete source-XOR, predecessor, sequence, same-Shipment, Case/Resolution cardinality, deferred-trigger coverage and qualification matrix is in LOGISTICS_ARCHITECTURE.md under LOG-840.

This is not a physical schema approval. No code/SQL/migration/API/test changed or ran. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-841 — Authorization and writer-boundary source findings

LOG-841 makes no new owner/product decision. It records the required shared User/Membership serialization, effective-admin counting alignment, account lifecycle and reactivation policy gap, privileged recovery lock-order mismatch, exact A0/A0-I/B/C1/C2/D/E/F/G/H/I target order, and the Logistics-specific PostgreSQL signed-command boundary blockers. The exact account reactivation/membership retention semantics remain open for owner disposition. No code/SQL/migration/API/tests changed. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-842 — OP-18 command write-set and Accounts lifecycle reconciliation (2026-12-03)

**Status: SOURCE-GROUNDED DESIGN PROPOSAL / OWNER POLICY OPEN / NO IMPLEMENTATION AUTHORIZED.** Baseline `88f4945da5d4f26081aa081502e3c6a1088b9f95`; exact-HEAD Logistics Validation #137 passed 115 tests on PostgreSQL 18.6/PostGIS, Django configuration and migration consistency. This does not qualify OP-18 or least-privilege Runtime behavior.

### Canonical write-set disposition

| Command | Domain writes | Must not write |
|---|---|---|
| HANDOFF_INITIATE | Insert `CourierCustodyHandoff` | Shipment, Mission, MissionOffer, Assignment, genesis Custody, Transfer |
| HANDOFF_ASSERTION_RECORD | Insert `CourierCustodyHandoffAssertion`; on second valid independent assertion, insert one normal Transfer and update Handoff to COMPLETED | Mission/Assignment or unrelated Shipment state |
| RECONCILIATION_CASE_OPEN | Insert OPEN Case; update exact Handoff to REVIEW_REQUIRED | Transfer, Assignment, Mission |
| RECONCILIATION_EVIDENCE_ATTACH | Append immutable Evidence-to-private-asset attachment relation | Mutate immutable Evidence; write bytes, URL/path/storage key or MediaAssets-owned asset state |
| PHYSICAL_INSPECTION_RECORD | Append immutable Case-bound inspection Evidence | Handoff/Case status, Transfer, Assignment, asset bytes |
| RECONCILIATION_CASE_RESOLVE | Append Resolution; close Case; set Handoff RESOLVED; optionally append exactly one Operations-sourced Custody lineage event for TRANSFER_TO_NAMED_RECEIVER | Assignment/Mission changes; arbitrary receiver; fake RELEASE/RECEIPT assertions |
| LEGAL_HOLD_CHANGE | Append HOLD_PLACED/HOLD_RELEASED retention event | Mutable Hold snapshot as sole truth; external storage I/O |
| EVIDENCE_DELETE_AUTHORIZE | Append deletion-authorization record | Claiming bytes deleted; direct byte deletion or MediaAssets mutation |

Every successful command also completes its command-ledger/outcome record in the same transaction. Denied-attempt audit remains open. Future Case/Evidence/Resolution/attachment/Retention/security names are conceptual, not frozen table names.

### Authority and payload rules

- Courier commands: active Accounts USER bound to exact Courier principal and locked Assignment/Handoff; no Operations Membership.
- Operations Case/Evidence commands: Admin/Supervisor with proposed `custody.case.open` or `custody.evidence.record`; resolve/retention: Admin with `custody.case.resolve` or `custody.retention.manage`. Auditor remains read-only; Operator has no OP-18 evidence access/write. Previously owner-approved Evidence read scope is unchanged.
- Do not trust caller-supplied actor role/permission. PostgreSQL rechecks current Accounts User and, for privileged commands, current Membership.
- HANDOFF_INITIATE names receiver Assignment UUID; generated Handoff UUID is returned in durable outcome.
- PHYSICAL_INSPECTION_RECORD creates the exact Evidence reference. RECONCILIATION_EVIDENCE_ATTACH names that Evidence plus opaque asset UUID and SHA-256; Case-only attachment is ambiguous.
- RECONCILIATION_CASE_RESOLVE cannot use current `CourierCustodyTransfer` for an Operations transfer without redesign: current Transfer is one-to-one with Handoff and requires exact bilateral Courier assertions. A unified append-only Shipment lineage event must represent both sources.

### Account lifecycle and effective Admin invariant

Current UserAdmin changes `is_active`/`is_superuser` through default save; membership service does not lock/re-read actor and target Users; permission helper reads stale User state and unlocked Membership. Required A0-M protocol: lock relevant User rows sorted by PK first, then corresponding Membership rows sorted by PK, then re-read. Effective Logistics Admin requires both Accounts User and Membership active.

**OWNER DECISION REQUIRED:** behavior of Logistics Membership when an Accounts User is disabled and later reactivated. Recommended least-privilege option: suspend Membership atomically on deactivation, retain role/history row, and require explicit platform-superuser reactivation after Accounts is restored. Recommendation only; no policy approved by LOG-842.

### Remaining open items

1. Owner decision on account deactivation/reactivation and Membership retention.
2. Append-only Evidence attachment representation.
3. Unified Custody lineage event for NORMAL_HANDOFF and OPERATIONS_RECONCILIATION.
4. Protected Mission/MissionOffer/Assignment writer capabilities outside the eight OP-18 commands.
5. Whether denied signed-command attempts require durable audit.
6. Logistics key/replay/Runtime grants and PostgreSQL 18 privilege/two-connection proof.

No code, migration, SQL, API, grants or tests changed/run. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-843 — Accounts deactivation and Logistics Membership reactivation policy (2026-12-03) — OWNER APPROVED

**Owner decision:** Approved explicitly by the product owner in this conversation.

1. When an Accounts User is deactivated, the user's Logistics Operations Membership is suspended atomically in the same transaction.
2. The Membership row and its existing role/history are retained; do not delete it or silently replace it.
3. Reactivating the Accounts User restores Accounts login only. It does **not** reactivate Logistics authority.
4. Restoring Logistics operational access requires a separate explicit action by a platform superuser, reactivating the retained Membership after the Accounts User is active.
5. Effective Logistics authority requires both `Accounts.User.is_active = true` and `LogisticsOperationsMembership.is_active = true`.

**Required implementation/consistency contract (not yet implemented):** account deactivation and Membership suspension must be atomic and use the shared A0-M lock protocol: relevant Accounts User rows sorted by PK first, then corresponding Membership rows sorted by PK, followed by fresh state/authority revalidation. Reactivation of the Accounts User must not change Membership state. Explicit Membership reactivation must recheck that the target Accounts User is active and that the acting platform superuser is currently authorized. Last-effective-Logistics-Admin protection must count only rows whose User and Membership are both active.

**Scope:** this decision governs the Accounts ↔ Logistics Operations Membership lifecycle only. It does not define other platform membership types or authorize implementation of OP-18, SQL, migrations, grants or Runtime security changes.

**Status:** owner policy CLOSED. Implementation and concurrency qualification remain NOT DONE. Physical Design Freeze remains **NO**; Implementation Authorization remains **NO-GO**.


## LOG-844 — Mission / Offer / Assignment protected-writer audit (2026-12-03)

**Status: SOURCE AUDIT / DESIGN FINDINGS; no implementation authorized.**

The eight OP-18 signed commands remain separate from the following protected lifecycle capabilities: Mission plan creation; offer issuance; offer acceptance; Courier closure request; Operations closure; Orders revocation recovery. These capability labels are not new API or signed-command names.

Source audit findings:
1. `create_mission_with_manifest` locks Shipment rows without explicit PK ordering; canonical B acquisition must be deterministic.
2. `accept_mission_offer` inserts Assignment before locking the complete set of competing issued MissionOffers. This is a C2→D phase inversion; lock all affected Offers before any Assignment write.
3. `request_assignment_closure` checks caller's in-memory active flag before Shipment/Mission/Assignment locks; it needs a fresh A0 locked Accounts User check.
4. `close_assignment_before_pickup` checks Operations permission after domain locks and reads unlocked Membership. Operations authority must be validated under A0/A0-M before B.
5. `recover_pre_pickup_revocation` locks Membership after Shipment/Mission/Assignment; it must authorize in A0/A0-M before domain phases.
6. Recovery can call full-manifest `close_assignment_before_pickup` after it already holds Mission/Assignment and the triggering Shipment. That nested helper may acquire other manifest Shipment rows late, violating B-before-C1/D. Pre-lock the full manifest Shipment set before domain locks and pass the already locked scope to a non-locking internal helper, or restructure the transaction boundary.

These are source-order findings, not evidence that a production deadlock has occurred. No two-connection adversarial test was run.

Required next: audit all Pickup/Handoff/Orders Inbox writers and FK KEY SHARE effects; define one global lock graph and explicit prelocked-scope helper contracts; then design the A0-M account lifecycle implementation/qualification. No code, SQL, migration, API or grants changed.


## LOG-845 — Pickup / Handoff / Orders Inbox source audit (2026-12-03)

**Status: SOURCE AUDIT / DESIGN FINDINGS; no owner decision requested or implied.**

The read-only audit inspected Pickup arrival/receipt/reconciliation, Courier-to-Courier Handoff initiation/assertion/completion, Orders Inbox receive/consume/dispatch, Orders Authorization read port, Outbox lease transitions, Orders recovery and Store handover evidence writers.

Confirmed findings:
1. Pickup/Handoff Courier paths validate `actor.is_active` from the in-memory User object; they need A0 locked User freshness before Shipment locks.
2. Handoff initiation takes Handoff/Custody/implicitly joined Assignment locks before explicit Mission/Assignment phases; assertion completion locks Handoff/Assertion before acquiring Assignment rows. This is a confirmed source-level phase inversion / joined-lock-scope gap.
3. Handoff does not explicitly lock all involved Mission rows before Assignment/Custody/Handoff work.
4. Recovery locks Inbox candidates, then only the triggering Shipment, Mission and Assignment, then Membership; it must move A0-M before A0-I and prelock the full manifest Shipment set before Mission/Assignment/evidence.
5. Recovery main path and manifest evidence helper use different E-subphase acquisition order for PickupAttempt, Store evidence and Courier attestation.
6. Normal Inbox consumer order (Inbox event → exact Orders Authorization → Shipment → Mission → MissionOffer → Assignment → PickupAttempt) aligns with A0-I/B/C1/C2/D/E in direction; complete-set revalidation is still required.
7. Store handover writer keeps Order → VendorOrder → Store → Authorization → readiness/nomination → Store evidence. No direct reverse Logistics row-lock edge was identified in the inspected receipt/handover pair.
8. PostgreSQL FK KEY SHARE locks must be included for every child insert; a full constraint-catalog inventory remains outstanding.

These are source-order findings, not a reproduced deadlock. No two-connection test, schema/catalog audit, code, SQL, migration, API, grants or test change was performed. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-846 — Unified lock graph and prelocked helper design contract (2026-12-03)

**Status: consolidated source-derived architecture contract; no new owner/product decision.**

LOG-846 unifies the ordering requirements for OP-18, Mission/Offer/Assignment, Pickup/Handoff, Orders Inbox/Recovery, and Stores evidence. Canonical phases:

A0-K signing key (signed commands only) → A0-U Accounts User → A0-M Operations Membership (privileged Operations only) → A0-R replay reservation → A0-I complete Inbox candidates + exact Fulfillment Authorization → B complete Shipment set → C1 Mission → C2 all affected MissionOffers → D Assignment → E1 PickupAttempt → E2 Store handover/non-handover evidence → E3 Courier attestation/receipt → F Custody/Transfer → G Handoff → H Assertion/Case/Resolution/Evidence/retention → I private asset metadata.

Recovery must use A0-U → A0-M → A0-I before B and prelock the entire manifest Shipment set. Normal Inbox consumer uses A0-I before B. Courier paths use A0-U but do not require Operations Membership. All sets are complete-discovered, PK-sorted, locked, then revalidated.

The explicit E sub-order resolves LOG-845: PickupAttempt → Stores-owned handover evidence → Courier attestation/receipt → Custody. Stores evidence is read-only from Logistics. Outbox lease locks must not be held across consumer/Logistics calls.

Internal helpers must receive a transaction-bound immutable prelocked scope with exact IDs and reached phases. Helpers cannot acquire locks, expand the scope, call transaction-root services, lock joined relations implicitly, or acquire an earlier phase. The transaction root owns discovery, sorted locks and revalidation. Joined queries use `select_for_update(of=("self",))` where appropriate.

Every FK-changing child write must account for PostgreSQL KEY SHARE on the referenced parent; complete concrete FK catalog mapping remains open. This graph does not claim all conceptual OP-18 tables exist and does not freeze physical schema.

No deadlock was reproduced; no two-connection test, SQL/catalog query, code, migration, API, grant or Runtime change was performed. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-847 — Model-declared FK inventory and Transfer append ordering correction (2026-12-03)

**Status: source/migration audit and design correction; no owner decision or implementation authorization.**

The read-only crosswalk of custody-critical models and relevant migrations confirms the parent relationships recorded in LOG-847 of LOGISTICS_ARCHITECTURE.md. All inspected Logistics custody/mission FKs use PROTECT; relevant Accounts User, Orders Authorization/VendorOrder, Store and Store evidence FKs also use PROTECT, except separate base Order/VendorOrder lifecycle relations in their owning models.

Important scalar-reference boundaries: Shipment→Orders source identities, Inbox→Authorization identity, and Store evidence→Shipment/PickupAttempt identities are scalar fields, not FK constraints. Logistics RecoveryAudit is an exception: it has actual OneToOne Inbox Event and FK Accounts User parents.

**Correction to LOG-846:** new CourierCustodyTransfer has a required FK to Handoff. Therefore existing predecessor Custody/Transfer locks are F0; Handoff is G; Assertion/Case/Resolution is H1; new Transfer append is H2. Audit/outcome append is J. Refined target order: A0-K → A0-U → A0-M → A0-R → A0-I → B → C1 → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J. Transfer must not be inserted in F0 before its Handoff parent is locked.

Store evidence writer order is Order → VendorOrder → Store → Authorization → Store evidence; Logistics receipt order is Shipment → Mission → Assignment → PickupAttempt → exact Store handover evidence → Receipt/Custody. The inspected writers do not lock each other's Shipment vs Order/VendorOrder/Store parents, and Store evidence references Shipment/PickupAttempt only as scalar strings. No direct reverse row-lock edge was found in the inspected pair.

The migration crosswalk is not a live PostgreSQL catalog proof. Exact deployed constraint names, deferrability, validation, actions and unique-index wait paths remain open. No code, SQL, catalog query, migration, API, grants or tests changed/run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-848 — Per-writer wait-for graph and source conformance (2026-12-03)

**Status: source audit / design requirements; no owner decision.**

Added C1R for MissionManifestRevision after Mission and before Offer/Assignment, because it is a real FK parent and remains mutable until sealed. Refined full target order: A0-K → A0-U → A0-M → A0-R → A0-I → B → C1 → C1R → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J.

Domain idempotency rows are acquired in their own phases (PickupAttempt E1, CourierReceipt E3, Handoff G, Assertion H1, Offer C2); A0-R is only signed-command replay reservation.

Confirmed source gaps: Offer acceptance C2/D inversion; Pickup receipt E3 replay lock before E2 Store evidence; Handoff initiation locks Handoff replay before F0 and implicitly locks Assignment/ManifestRevision through joins; Handoff assertion locks Assignment/Custody through joins at G and later locks Assignment/F0 after H1; Recovery acquires Membership after B/C1/D, omits complete-manifest Shipment B, and acquires E3 before E2. Courier Pickup/Handoff still lack A0-U. Inbox consumer has mostly aligned B/C1/C2/D/E sets, but exact Authorization row lock remains unresolved. OP-18 physical paths remain UNKNOWN / NOT IMPLEMENTED.

A nullable select_related Authorization join in Recovery's StorePackageHandover select_for_update query may be incompatible with PostgreSQL FOR UPDATE; use explicit A0-I parent lock and self-only lock scope, subject to version-specific verification.

No deadlock was reproduced; no two-connection test, code, SQL, catalog query, migration, API, grants or tests changed/run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-849 — ManifestRevision concurrency and custody-trigger lock audit (2026-12-03)

**Status: source/migration audit; no owner decision requested.**

C1R is mandatory: lock/re-read exact ManifestRevision after Mission C1 and before Offer C2/Assignment D. Mission creation should lock all Shipment parents in ascending PK, then create Mission, ManifestRevision, ManifestItems and seal. Current create_mission_with_manifest has no explicit order_by("pk") on its Shipment select_for_update query; deterministic B remains a confirmed gap. Offer issue/accept do not explicitly lock C1R.

ManifestRevision/ManifestItem have Python immutability guards but no PostgreSQL manifest trigger was found in inspected migrations. DB-enforced seal/membership immutability is therefore UNKNOWN until Runtime DML restrictions or a DB guard is designed and qualified.

Migration 0015 triggers establish B→G on Handoff, Assertion and Transfer INSERT. Handoff UPDATE/DELETE validation does not explicitly lock Shipment B; application service currently locks B, but direct SQL update does not inherit that prefix. Triggers do not authenticate the DB client or lock A0/C1/C1R/D/F0 parents.

No owner choice is implied between DB trigger enforcement and strict Runtime DML denial. No code, SQL, migration, API, grants, catalog query or tests changed/run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-850 — Transaction-root and PrelockedScope helper contract (2026-12-03)

**Status: design proposal; no owner decision and no implementation authorization.**

Each public state-changing operation has one transaction-root lock coordinator. It performs non-locking preflight discovery, acquires complete sorted phase sets, re-reads/revalidates, creates immutable PrelockedScope and passes it to internal helpers. Helpers cannot acquire locks, expand scope, issue joined FOR UPDATE queries, open independent transactions, call public transaction roots or acquire earlier phases.

The scope includes transaction identity, reached phases, sorted PK tuples, fresh A0 actor/Membership authorization, exact A0-I Inbox/Authorization, complete sealed Manifest identity/membership and declared capability/write set. Changed membership or missing scope fails closed; no late locks.

Handoff target: A0-U→B→C1→C1R→D→F0→G for initiation; assertion adds H1 then H2 Transfer append. Recovery target: A0-U→A0-M→A0-I→complete B→C1/C1R/C2/D→E1/E2/E3/F0→J. The exact helper and recovery composition contract is in LOG-850 of LOGISTICS_ARCHITECTURE.md.

Recommended defense in depth is database immutability/aggregate triggers plus Runtime DML denial and separate owner/migrator/verifier roles. This is recommendation only; no physical design approval requested or implied. No code, SQL, migration, API, grants or tests changed/run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-851 — Source-conformance findings; no owner policy decision (2026-12-03)

The read-only audit of current Handoff and Operations Recovery source confirms phase inversions beyond the conceptual LOG-850 target:
1. Handoff initiation takes G before F0/D and can implicitly take D through the Custody→Assignment join; it omits explicit C1/C1R and A0-U.
2. Handoff assertion takes G/H1 before explicit D/F0; joined Handoff loading can leak D/F0 locks, and the completion helper then locks Assignments and Transfer after H1. A defensive mismatch branch can persist REVIEW_REQUIRED without a Case.
3. Recovery takes A0-I Inbox rows before A0-U/A0-M, omits exact Authorization locking and full-manifest B, takes E3 before E2, and invokes a nested public Assignment-closure transaction root that can reacquire B/C1/D late.
4. Evidence-manifest construction re-locks E1 and evidence rows rather than projecting from one fixed PrelockedScope.

Required correction is the exact target sequence and helper boundary recorded in LOG-851 of LOGISTICS_ARCHITECTURE.md. The Handoff UPDATE database guard versus strict Runtime DML denial, exact A0-I Authorization owner/lock contract, and any broader DB enforcement remain unresolved; LOG-851 makes no owner decision. No code/SQL/migration/API/grant/test changed/run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-852 — A0-I source qualification and cross-module lock risks (2026-12-03)

**No owner policy decision is made in this stage.**

Resolved source question: the normal Orders Inbox consumer does lock the exact Fulfillment Authorization through the Orders-owned read port after locking the Inbox event. This read port locks only the Authorization row and verifies its immutable snapshot. Recovery does not call it, and Courier reconciliation attestation checks Inbox with non-locking .exists() after B/C1/D/E1; both require A0-I conformance.

New source-level risk: Orders change_status("shipped") locks Custody with joined PickupAttempt/CourierReceipt/Assignment and later locks Store handover, potentially reversing E2/E3/F0. Orders change_status("cancelled") locks Store handover through Authorization/VendorOrder joins without self-only lock scope, potentially reversing E2/A0-I. The exact PostgreSQL SQL/lock footprint must be captured before selecting a fix. Store handover writers use Order→VendorOrder→Store→Authorization and do not lock Logistics Shipment in inspected paths.

Next: qualify exact SQL and wait-for edges for both Orders status branches; complete the per-writer cross-module graph; then update the adversarial PostgreSQL 18 test specification. No code/SQL/migration/API/grant/test changed/run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-853 — Cross-domain lock findings (2026-12-03)

**Disposition: source-audit findings recorded; no new owner policy or physical design decision is approved.**

- Preserve Orders ownership of Order/VendorOrder/FulfillmentAuthorization and Stores ownership of Store readiness/handover/non-handover assertions.
- Require Logistics Recovery and Courier reconciliation attestation to consume exact Inbox/Authorization facts through the locking source-owned boundary at A0-I; non-locking exists() after domain locks is insufficient.
- Treat joined Orders select_for_update() proof queries as lock-scope risks until generated PostgreSQL 18 SQL identifies the exact lock target list. Do not assume a self-only lock.
- Include implicit FK KEY SHARE, unique-index and trigger waits in the unified graph. No deployed-catalog completeness claim is made.
- Keep any proposed use of of=self, non-locking immutable reads, new transaction roots, or changed query order as candidates for owner review, not accepted implementation decisions.

No source, schema, migration, SQL, API, grants or tests changed. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-854 — Recorded facts, no new decision (2026-12-03)

Treat FK KEY SHARE, OneToOne uniqueness, partial-unique conflicts and trigger-issued locks as wait-for edges. Scalar cross-domain identifiers do not provide FK serialization. Preserve Shipment→Handoff trigger INSERT order. Do not infer deployed FK actions or deferrability from migration source. No new policy, schema or implementation choice approved. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-856 — Canonical documentation reconciliation (2026-12-03)

**Completed:** the initial root-document reconciliation was followed by the full LOG-856 evidence capture and PR #3 implementation. Local PostgreSQL 18.6/PostGIS 3.6.2 migrations and catalog were inspected; exact Orders SQL and query plans were captured; PR #3 narrowed the CANCELLED and SHIPPED row-lock targets and added regression tests. PR #3 merged at `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`.

**Current evidence boundary:** Full Suite run `47110835411` passed on tested PR head `0e2888ac84c38e909139ba6c9f66ab50c7a282c3` (1,031 tests; GEO skipped). Workflow-policy run `47132483380` passed on `c9e7a4e046eb9033433d96555743e09c63e9911f`. The live catalog, applied local migrations and exact Orders SQL capture are complete for the inspected development database. Recovery/Courier A0-I, the complete per-writer wait-for graph, adversarial two-connection qualification and trigger-behavior tests remain open. Three unvalidated constraints remain in Accounts/Stores/Catalog; none were found in Logistics.

**Next bounded work:** close the Recovery/Courier A0-I serialization gaps in the consolidated wait-for graph, map all explicit and implicit writer lock edges (including FK and trigger effects), then derive the minimal adversarial two-connection matrix. Do not repeat the completed catalog capture or Orders SQL compilation absent contradictory evidence.

No owner policy decision or Physical Design Freeze is made by this evidence update. OP-18 remains unimplemented/unqualified. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work. See `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`.


## LOG-855 addendum — generated lock SQL evidence (2026-12-03)

**Recorded technical findings; no owner policy or implementation decision is made here.** A read-only Django SQL-compilation pass on PostgreSQL 18.6 settings (`pinmarket_logistics_local_dev`, `search_path=public`, PostGIS 3.6.2) compiled reconstructed QuerySets inside a read-only transaction. The database contains no project tables; no locking SELECT, migration, DML, test or schema change was performed. This is SQL-shape evidence, not runtime lock/deadlock evidence or exact call-site capture.

- Orders transaction roots compile as Order then VendorOrder.
- CANCELLED Handover-existence query compiles to a JOIN between StorePackageHandover and FulfillmentAuthorization with unqualified `FOR UPDATE`; do not treat it as a Handover-only lock. Potential lock-order interaction with Authorization-first paths remains to be checked.
- SHIPPED Custody query compiles with JOINs to PickupAttempt, CourierReceipt and MissionAssignment and unqualified `FOR UPDATE`; do not treat it as a Custody-only lock.
- SHIPPED Authorization→Shipment lock sequence and the no-JOIN exact Handover proof query were also confirmed at SQL-compilation level.

These two joined-query lock footprints are risk edges, not confirmed defects or deadlocks. Before selecting a fix, capture exact source-call-site SQL and compare with Recovery and Courier reconciliation (Authorization A0-I, manifest/assignment, attestation/revocation). Preserve the current NO-GO gates: Physical Design Freeze = NO; Implementation Authorization = NO-GO. No change to code, model, migration, SQL, API, grants or tests is approved by this record.


---

## LOG-855 addendum — Recovery/Courier lock-order evidence (2026-12-03)

This is a technical audit finding, not a product-policy decision or authorization to modify code.

Read-only PostgreSQL 18 SQL compilation plus source review confirms that the Recovery path locks the Inbox candidate set, then only the target Shipment, Mission, Assignment, Operations membership, and target PickupAttempts. Later, `close_assignment_before_pickup` may invoke the shared assignment-scope helper, which locks every Shipment in the sealed manifest (ascending PK) before Mission and Assignment. The evidence-manifest builder also locks PickupAttempts joined to Shipment across the manifest. This is inconsistent with the common Shipment(s) -> Mission -> Assignment ordering and creates a credible deadlock risk against concurrent Courier operations on a sibling manifest Shipment.

Required resolution: Recovery must acquire the complete sealed-manifest Shipment lock set in ascending PK order before Mission/Assignment, in all outcome branches, while retaining the Inbox-set-before-aggregate order. Reuse the shared lock-scope protocol, then regenerate SQL and test on a populated PostgreSQL database under controlled concurrency. No implementation or physical-design approval is granted.

Correction to the synthetic SQL pack: its Handover-with-Authorization JOIN is not present in actual Recovery source; the source query locks StorePackageHandover directly without `select_related`. Do not treat that synthetic JOIN as an actual Recovery lock scope.

The Consumer's Assignment query joins ManifestRevision and the Recovery evidence-manifest query joins Shipment under unqualified `FOR UPDATE`; joined lock targets must remain part of future lock-scope analysis.

Status: Recovery/Courier lock-order audit OPEN; Physical Design Freeze NO; Implementation Authorization NO-GO.


---

## LOG-855 — Shared Assignment lock-scope remediation design (2026-12-03)

Technical design (not implementation authorization):

The canonical aggregate order is Inbox event set (when applicable) -> all Shipment rows in the sealed Assignment manifest ordered by PK -> Mission -> MissionAssignment -> Operations Membership (when applicable) -> PickupAttempt rows ordered by Shipment/PK -> physical evidence rows. Recovery must acquire this full scope after locking its complete Inbox candidate set and before any Mission/Assignment lock. It must apply to pre-pickup closure, bilateral non-handover, and bilateral handover/custody outcomes.

A shared internal lock-scope primitive in `logistics/missions/assignment_services.py` will serve both existing Assignment operations and Recovery. Recovery will pass its preflight Assignment identity into the primitive and revalidate the sealed manifest and triggering Shipment membership. The close operation will expose a private worker for an already-acquired scope to avoid re-locking after Operations/evidence locks.

The design preserves Orders authorization ownership and current physical evidence rules. Required proof includes branch/revalidation tests, SQL-shape assertions, and a populated PostgreSQL concurrency test against Courier work on a sibling Shipment.

Status: design recorded only; no code change. Recovery/Courier audit OPEN; Physical Design Freeze NO; Implementation Authorization NO-GO.


---

## LOG-855 — Implementation package and corrected source findings (2026-12-03)

The detailed technical implementation and acceptance package is recorded in `LOG-855_IMPLEMENTATION_PACKAGE.md`.

Corrected findings from direct source inspection: Courier `_lock_assignment` locks only the requested Shipment subset; Recovery locks the triggering Shipment and then Mission/Assignment rather than the complete manifest; Recovery's actual Handover queryset includes `select_related("fulfillment_authorization")` under unqualified `select_for_update()`, which can also lock Orders Authorization. The remediation therefore requires full-manifest locking in Courier and Recovery, a private already-locked closure worker, and explicit lock targets for joined evidence querysets.

This is a technical implementation specification, not authorization to modify application code. No code/schema change. Physical Design Freeze NO; Implementation Authorization NO-GO.


---

## LOG-855 — Technical implementation disposition (2026-12-03; no new owner policy)

This entry records implementation evidence and does not create or revise a product-owner policy decision.

**Disposition: IMPLEMENTED / REQUIRED CI PASS / MERGED TO MAIN.** PR #2 (`fix/logistics: unify Recovery and Courier manifest lock scope`) was squash-merged as commit `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09`; qualified source head `6e9e2c28c8cf5ff0cb2a1b17406bd20716a7aaf8`.

1. Canonical aggregate order: complete Inbox event set when applicable -> every Shipment in the sealed Assignment manifest ordered by PK -> Mission -> MissionAssignment -> Operations Membership when applicable -> PickupAttempt rows in deterministic Shipment/PK order -> physical evidence rows.
2. Recovery takes the complete Inbox lock set before the full manifest Shipment set and uses this order in every outcome branch. It cannot postpone the full-manifest scope until a later closure helper.
3. Assignment closure exposes an internal already-locked-scope worker; public behavior remains intact and Recovery avoids reacquiring earlier aggregate locks after later evidence locks.
4. Courier arrival, receipt and reconciliation use the same full-manifest scope, including sibling Shipments not directly targeted by the current operation.
5. Joined evidence locking is explicit and limited to base rows where required; Orders authorization ownership and commercial status ownership are unchanged.
6. No schema or Migration change was made.

**Evidence:** targeted PostgreSQL 18 run `47088494248` passed 38/38; required Full Suite DM-093 run `47088494281` passed; Django system check and migration consistency passed; populated PostgreSQL Recovery-vs-Courier sibling-Shipment concurrency proof passed. GEO job was skipped by workflow conditions, not passed. Main commit is `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09`.

**Closure:** LOG-855's implementation and CI acceptance gate are closed. The broader Physical Design Freeze remains NO and the remaining Implementation Authorization gates remain NO-GO. Outstanding LOG-856 work (live catalog, generated Orders status SQL, attestation A0-I and consolidated wait-for graph) remains open. This technical disposition does not silently approve those gates or alter existing owner decisions.


---

## LOG-856 — Orders source-call-site evidence (2026-12-03; no owner policy)

This is a technical source finding only and makes no product-owner decision. Canonical main source inspection located the real status writers in orders/models.py::VendorOrder.change_status() and the authorization issue/revoke functions in orders/services.py.

- CANCELLED locks StorePackageHandover through a filter traversing fulfillment_authorization__vendor_order; the query uses unqualified select_for_update() across a JOIN.
- SHIPPED locks the active Authorization, then Shipment rows, then a ShipmentCustody queryset joined to PickupAttempt, CourierReceipt and MissionAssignment with unqualified select_for_update().
- Authorization issue/revoke uses Order -> VendorOrder -> Store -> Authorization roots; revoke then locks Handover.

These findings confirm source-level joined-lock edges only. Exact generated SQL, FOR UPDATE OF targets, deployed catalog constraints/triggers and the consolidated wait-for graph remain open pending authorized read-only PostgreSQL 18 capture. No Orders code, schema, Migration, API, grants or tests changed. Physical Design Freeze = NO; Implementation Authorization remains NO-GO for this gated work.


---

## LOG-856 — Evidence reconciliation disposition (2026-12-03; no new owner policy)

This entry corrects technical status only; it creates no product-owner policy and grants no Physical Design Freeze. PR #3 is merged at `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`. Orders CANCELLED and SHIPPED joined lock footprints are explicitly scoped to StorePackageHandover and ShipmentCustody respectively, with regression tests. Full Suite run `47110835411` passed on tested PR head `0e2888ac84c38e909139ba6c9f66ab50c7a282c3` (1,031 tests; GEO skipped); workflow-policy validation `47132483380` passed on `c9e7a4e046eb9033433d96555743e09c63e9911f`.

Local PostgreSQL 18.6/PostGIS 3.6.2 catalog and migrations are qualified as detailed in `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`. Earlier LOG-856 statements that catalog capture and generated Orders SQL were NOT RUN are superseded. Remaining technical work: consolidated wait-for graph; Recovery/Courier A0-I; adversarial concurrency matrix; trigger behavior tests; resolution of non-Logistics unvalidated constraints. OP-18 remains unimplemented/unqualified. Physical Design Freeze = NO; Implementation Authorization remains NO-GO for gated work.


## LOG-857 — Owner instruction: manual-only CI and bounded lock-graph continuation (2026-12-03)

**Owner instruction recorded:** GitHub Actions must not consume CI quota through automatic push or pull_request test runs. No CI test—limited or Full Suite—may be started without explicit coordination with the owner. When a test is technically necessary, explain the exact test labels, purpose and scope first, then wait for approval. Full Suite is deferred until the current small-correction batch is complete and separately authorized.

**Workflow change on main:** the central .github/workflows/geo-tests.yml is now workflow_dispatch only, defaults to a guarded targeted mode, and refuses targeted execution without explicit test labels. Full Suite is an explicit manual option. Removed redundant automatic workflows: logistics-validation.yml, orders-stores-validation.yml, and log-855-targeted.yml. All remaining workflows are also workflow_dispatch-only, including branch-specific catalog/measurement and proof workflows. No push or pull_request trigger remains in .github/workflows. No Actions run was initiated by these changes.

**Lock-graph continuation:** see LOG-857 in LOGISTICS_ARCHITECTURE.md. Current source confirms normal Inbox event → exact Orders Authorization locking; Recovery still lacks A0-U and exact Authorization A0-I, and takes A0-M late; Courier attestation still reads Inbox non-lockingly after Shipment/Assignment/Pickup locks; Recovery evidence currently takes E3 before E2; Handoff joined lock scopes remain unqualified; Mission creation does not explicitly order its Shipment locks by PK. LOG-855 full-manifest Recovery/Courier scope and already-locked closure worker remain implemented and are not reopened.

No code, schema, SQL or test changes were made. No CI test was run. Physical Design Freeze remains NO; Implementation Authorization remains NO-GO for gated work.


## Owner-approved architecture boundary reconciliation — 2026-12-03

This addendum records previously approved product-owner boundaries in one place for implementation and Cloud-agent handoff. It does not create an API/schema contract, Physical Design Freeze, or implementation authorization.

1. **One Logistics application:** Dispatch & Assignment, Routing & Planning, Pickup & Delivery, Fleet & Courier, Courier Earnings, Returns & Exchanges, Delivery Tracking, Operations & SLA, and Support are internal Logistics capabilities/packages within the single Logistics Django app. Do not split them into separate Django apps.
2. **Support placement:** Support belongs inside Logistics, not in a separate platform Support app for this subsystem. This is a placement/ownership decision only. OP-31 Support workflow implementation remains deferred; do not build it as part of the current V1 core or pre-create an empty package.
3. **Delivery pricing:** Logistics owns calculation of the delivery fee/quote and supplies the result to PinMarket Checkout; Checkout/Orders collects it as part of payment. The exact quote payload, pricing inputs, versioning and recalculation contract are not frozen. Current code still computes the fee in Stores/Orders; this is a known implementation-boundary gap, not an accepted alternative ownership model.
4. **Navigation:** Do not build a custom road-routing engine or turn-by-turn navigation subsystem in Logistics. Use external map/navigation applications for navigation. Geo remains the shared owner of geographic/spatial primitives; straight-line distance must not be presented as road distance or ETA.
5. **Notifications:** Logistics owns the semantic notification intent/events; PinMarket's shared Notification capability owns channels, providers, delivery receipts and retry. Do not add a parallel SMS/email/push sender inside Logistics.
6. **Cross-domain ownership:** Orders owns commercial Order/VendorOrder state, Fulfillment Authorization and its Outbox; Stores owns Store readiness, Courier nomination, Store handover/return inspection and Product stock; Accounts owns base User identity/login; Geo owns shared geographic facts; Logistics owns Shipment/Mission/Assignment/Pickup/Custody/Handoff and Logistics operations/recovery.
7. **V1 Courier operator:** generic Carrier references in older taxonomy sections do not create a separate third-party carrier domain for V1. The accepted V1 operator is PinMarket-managed Courier operation (LOG-599 / §124 and LOG-784); Store-managed and third-party carrier delivery are not the V1 default.

These boundaries distinguish package placement from launch scope. A capability may be owned by Logistics while its implementation remains deferred or blocked on source contracts. No empty package, endpoint, provider, migration, or code change is authorized by this reconciliation alone.


## LOG-858 — WP-01A documentation reconciliation and approved architecture dispositions (2026-12-05)

**Type:** documentation-only reconciliation plus owner-approved decisions. **Source baseline reviewed:** `53ee352320f37653d9c60be1615a21e6f59d5a7a`. The architect reviewed the full WP-01 report and the WP-01A read-only Addendum against that source. No application source, model, migration, test, workflow, setting, dependency, database object or SQL was changed; no test, Django command, SQL, catalog query, concurrency experiment or CI run was executed.

**Naming note:** "T12" and "T13" below name the decision topics raised by the LOG-857 adversarial scenarios T12 and T13. Recording a decision does not execute or pass either scenario.

### Repository identity — OWNER INSTRUCTION

The canonical operational repository is `reza-7367/LOGISTICS`, branch `main`. `reza-bagheri66/LOGISTICS` is historical provenance: earlier entries, commit/run URLs and point-in-time audits that cite it are retained unchanged.

### T12 — Store Handover and Non-handover evidence contract — OWNER-APPROVED

1. Store Non-handover is an independent immutable assertion about the physical fact that a specific package was not handed to the assigned Courier for a specific PickupAttempt.
2. It may be recorded after the associated Fulfillment Authorization has been revoked.
3. It is not conditional on `Order.paid`, `VendorOrder.status == processing`, `Authorization.status == ACTIVE`, `Store.is_active`, or the latest Store Readiness being READY.
4. The record must still bind exactly to Store, VendorOrder, the exact Fulfillment Authorization and generation, Shipment reference, PickupAttempt reference and Courier principal reference.
5. The recording actor must have a valid active Store membership and an authorized Store role.
6. The reason remains mandatory and bounded.
7. Positive Handover and Non-handover are mutually exclusive for the same exact PickupAttempt.
8. Idempotent replay must match the complete original evidence request. Reuse of a key with conflicting inputs must fail.
9. Stores owns the assertion and its validation. Logistics consumes the assertion and must validate its exact binding against the immutable Shipment source identity and PickupAttempt/Courier identity.
10. A revoked Authorization does not invalidate historical evidence tied to that exact generation. A later Authorization generation must never be substituted for the Shipment's original generation.

**Implementation boundary:** current source keeps two separate evidence tables whose unique constraints are per table and do not establish cross-table mutual exclusion. Item 7 is a required invariant. Its physical mechanism (common serialized write protocol, database enforcement, bypass-path analysis) is NOT selected and remains physical-design work.

### T13 — Late sibling revocation after successful Recovery — APPROVED ARCHITECTURE DIRECTION

Preserve the LOG-855 full-manifest lock protocol and the implemented already-locked closure worker.

1. Recovery continues to lock and process the complete relevant Inbox candidate set before the full-manifest Shipment aggregate, following LOG-855.
2. Sibling events already included in the locked candidate set continue to use the existing full-manifest resolution path.
3. A sibling revocation arriving after the successful Recovery transaction has committed is a distinct late-event case.
4. A late event must be matched to the exact immutable Shipment source identity and generation; the exact sealed Assignment manifest revision; the corresponding item in the prior immutable Recovery evidence manifest; and the exact PickupAttempt and physical evidence references, if any.
5. A prior Recovery that closed the Assignment must not be undone. Do not reopen the Assignment or Mission and do not rewrite historical Offer states.
6. If the prior manifest snapshot proves no PickupAttempt existed, verify that no later valid PickupAttempt, Receipt, Handover or Custody has appeared.
7. If the snapshot contains exactly one PickupAttempt, the late-event path requires the exact Store Non-handover assertion and Courier `NOT_RECEIVED` attestation, with no positive Handover, Receipt or Custody.
8. A valid late event requires a new authorized Operations action with an attributable actor and reason, and a new event-specific immutable audit record traceable to the prior Recovery audit.
9. The Consumer must not silently mark a late event PROCESSED merely because a previous Recovery audit exists.
10. If the previous Recovery preserved real Courier Custody, preserve the current holder. Do not use the pre-pickup close path.
11. If the prior audit is missing, the evidence snapshot is incomplete, the source generation differs, or evidence is contradictory, keep the event unresolved and fail closed. Do not manufacture a successful recovery outcome.
12. `LogisticsOperationsRecoveryAudit` has no explicit prior-audit relation. This is a physical-design dependency; no new schema or JSON convention is defined here.

The existing `REVOCATION_OFFER_ACCEPTANCE_UNCERTAIN` path is not proof of physical Courier Custody. An ACCEPTED Offer is a historical dispatch fact, not physical receipt. The late-event path is NOT IMPLEMENTED.

**Architect review clarification (2026-12-05) — late events and `CUSTODY_PRESERVED`:**

- Existing Custody must be preserved. A late event must not release, transfer or rewrite Custody.
- `CUSTODY_PRESERVED` alone does not prove that a late event related to a prior Recovery has been fully resolved.
- A late sibling revocation from the manifest of a prior Recovery must not be marked PROCESSED automatically merely because ShipmentCustody exists.
- Such an event requires an authorized Operations action with actor and reason, and an independent audit record traceable to the prior Recovery.
- A closed Assignment or Mission is not reopened and Offer history is not changed.
- If the relationship to the prior Recovery or the required evidence cannot be proven, the event stays unresolved and fails closed.
- The general `CUSTODY_PRESERVED` path for other events is not to be changed without an impact analysis.

This clarification is documentation only. It selects no prior-audit relation or JSON structure; T13 physical design remains OPEN.

### Handoff initiation replay — APPROVED ARCHITECTURE RULE

- Replay identity includes the exact Shipment, initiating actor, receiving Assignment and idempotency key.
- Reusing the same key with a different receiver or any other conflicting input must fail.
- Exact replay of the original command returns the original Handoff result, including after completion.
- A replay is not a new Handoff command; an exact historical replay is not rejected solely because mutable eligibility or Assignment status changed after the original commit.
- New Handoff initiation still requires the current custody holder and a currently eligible receiving Assignment.

**Clarification of the rule above (2026-12-05; not a new decision and not implementation authorization):**

- An active Account for the actor is an Identity/Security gate and remains mandatory, including on replay.
- That gate does not conflict with the rule against rejecting an exact replay because operational eligibility changed.
- After authentication, and on a match of actor, Shipment, receiving Assignment and idempotency key, an exact replay returns the original result.
- A change in Handoff status or in the Assignment's operational eligibility does not turn an exact replay into a new operation.
- A different receiver or any conflicting input is rejected.

### REVIEW_REQUIRED — APPROVED ARCHITECTURE RULE

- A durable `REVIEW_REQUIRED` state must be paired with a real, auditable Operations Case under the approved OP-18 workflow.
- A transaction that saves REVIEW_REQUIRED and then raises has not persisted that state; it rolls back.
- Until the OP-18 Case/Resolution capability is implemented and qualified, low-level Handoff paths must fail closed and preserve the previously recognized Custody holder.
- No placeholder Case, fake review record or new OP-18 schema is created.

### Recovery custody branch — PRESERVE

`RECOVERED_COURIER_CUSTODY_CONFIRMED` is retained as a protective branch. Source-level reachability inference (INF): positive Handover and revocation are mutually constrained through normal service paths, so its triggering combination does not appear reachable there. This is not proof that the branch is useless. Do not delete it.

### WP-01A reconciliation disposition

The corrected writer inventory, hypothesis set P1/P2/P2b/P3/P4/P5, LOG-848 omissions and source conformance of the decisions above are recorded in the LOG-858 sections of `LOGISTICS_ARCHITECTURE.md` and `LOGISTICS_IMPLEMENTATION_STATUS.md`. All six concurrency claims remain HYPOTHESIS; no deadlock was reproduced. LOG-855 and LOG-856 are not reopened.

**Gates:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated code/schema work. WP-02 execution remains blocked until the owner explicitly approves the exact smallest test/SQL scope.


## Current decision disposition register — 2026-12-03, updated 2026-12-05 (LOG-858)

**Purpose:** This register consolidates the latest owner decisions and active blockers for implementation/Cloud handoff. It supersedes earlier interim status statements in historical entries where a later owner decision or evidence record explicitly closed the question. Historical entries are retained as provenance and must not be read as the current disposition.

### 1. Closed owner decisions — do not reopen without new owner instruction

| Topic | Binding disposition | Canonical record |
|---|---|---|
| Logistics application boundary | One Django Logistics app; internal packages for Dispatch & Assignment, Routing & Planning, Pickup & Delivery, Fleet & Courier, Courier Earnings, Returns & Exchanges, Delivery Tracking, Operations & SLA and Support. | Owner-approved architecture reconciliation at end of this log |
| V1 delivery operator | PinMarket-managed Courier operation; Store-managed and third-party-carrier delivery are not the V1 default. | LOG-599 / LOG-784 |
| Receiving Courier eligibility for handoff | Receiver must have an accepted, non-terminal Logistics MissionAssignment whose sealed manifest includes the exact Shipment; an active Accounts user alone is insufficient. | LOG-773 implementation/owner-acceptance entry |
| Pre-acceptance privacy | Option B with mandatory Option A fallback; street-level preview may include city/neighborhood/street/alley only when source-backed and trusted. Missing/invalid components mean no preview. No building/unit/floor/access instructions, recipient PII or exact coordinates before acceptance. | LOG-733 owner decision/refinement |
| Geo domain ownership | Geo/Location is an independent domain owned by the Product/Platform Owner; this does not approve the detailed LOG-734/735 source/schema contract. | LOG-736 |
| Final delivery proof policy | One Shipment/purpose-bound challenge; guest Recipient supported; delegate requires explicit verifiable grant; OTP alone is insufficient; proof must bind authenticated physical Courier to the recognized Custody holder. | LOG-784 |
| Recipient Amendment V1 scope | Simplified V1 policy is accepted; advanced amendment workflow/event/fencing is deferred. RA-01..RA-09 are closed for V1 with the explicit LOG-804 deferrals; do not implement the advanced RA-01..09 package as a V1 prerequisite. | LOG-793..LOG-804 |
| OP-18 policy | Bilateral RELEASE+RECEIPT remains the normal transfer rule; one-sided/conflicting evidence retains the prior holder and requires manual authorized review. Evidence retention, Legal Hold, DELETE_CLAIMED cutoff and least-privilege read/access-audit policy are owner-approved. | OP-18 owner decisions; LOG-817; LOG-835/836; DELETE_CLAIMED owner decision |
| Accounts deactivation | Deactivation must atomically suspend retained Logistics Membership; User reactivation alone must not restore Logistics authority; explicit platform-superuser Membership reactivation is required. | LOG-843 |
| CI/test execution | Manual-only CI; no test/CI dispatch without explicit owner approval; focused tests only for changed files/behaviors; Full Suite separately approved. | LOG-857 |
| Pricing ownership | Logistics calculates the delivery-fee quote; PinMarket Checkout/Orders collects it. Exact input/quote contract remains open. | Owner-approved architecture reconciliation at end of this log |
| Navigation | Use external map/navigation applications; do not build a custom road-routing or turn-by-turn engine in Logistics. | Owner-approved architecture reconciliation at end of this log |
| T12 Store Handover / Non-handover evidence | Non-handover is an independent immutable physical assertion, recordable after revocation, exactly bound to Store/VendorOrder/Authorization generation/Shipment/PickupAttempt/Courier; mutually exclusive with positive Handover for the same PickupAttempt; full-request replay. Stores owns; Logistics validates binding. | LOG-858 |
| T13 late sibling revocation (architecture direction) | Locked siblings keep the LOG-855 path; late events need a new authorized, audited, exact-generation-bound Operations action; existing Custody is preserved and `CUSTODY_PRESERVED` alone does not resolve a late sibling; never reopen a closed Assignment/Mission; fail closed. | LOG-858 |
| Handoff initiation replay | Identity = Shipment + initiating actor + receiving Assignment + key; active actor Account remains a security gate; conflicts fail; exact replay returns the original result. | LOG-858 |
| REVIEW_REQUIRED persistence | Durable only when paired with an auditable OP-18 Operations Case; until then fail closed and keep the recognized Custody holder. | LOG-858 |
| Recovery custody branch | Keep `RECOVERED_COURIER_CUSTODY_CONFIRMED` as a protective branch. | LOG-858 |
| Canonical repository | `reza-7367/LOGISTICS` / `main`; the previous repository is historical provenance. | LOG-858 |
| Support placement | Support belongs inside Logistics, not a separate Django app. OP-31 Support workflow implementation remains deferred. | Owner-approved architecture reconciliation at end of this log |
| Notifications | PinMarket-wide shared Notification owns channels/providers/receipts/retry; Logistics owns business notification intent and must not add a parallel sender. | LOG-786 and owner-approved architecture reconciliation |

### 2. Owner-approved policies whose implementation or qualification remains open

| Topic | What is approved | What remains incomplete |
|---|---|---|
| Destination preview | LOG-733 disclosure/privacy policy | Orders/Geo structured address source, versioned immutable preview snapshot, nested Logistics validation and allowlisted endpoint. LOG-734/735 remain draft/pending. |
| DeliveryProof | LOG-784 logical proof/Recipient/Courier/Custody semantics | Verified-phone/OTP source, delegate grant source, challenge service, DeliveryProof model/service, proof audit and Orders shipped→completed guard. |
| Accounts ↔ Logistics Membership | LOG-843 lifecycle semantics | Atomic deactivation+suspension, no automatic reactivation, explicit reactivation command, A0-M lock protocol and concurrency proof. |
| OP-18 Custody reconciliation | Policy, retention/hold, deletion cutoff and evidence read policy | Case/Resolution/Evidence/private asset model, command authority, permission wiring, per-read audit, separation of duties, deferred DB invariants, signed-command/key/replay/Runtime role design, worker recovery and adversarial PostgreSQL qualification. |
| T12 evidence contract | LOG-858 contract | Cross-table mutual-exclusion mechanism (physical design, bypass paths); validation of Shipment/PickupAttempt/Courier references. Not implemented as a whole. |
| T13 late sibling revocation | LOG-858 direction | Late-event Operations action, event-specific audit, prior-audit relation (physical-design dependency), evidence-snapshot sufficiency. Not implemented. |
| Handoff initiation replay | LOG-858 rule | Current source does not compare the receiving Assignment on replay. |
| REVIEW_REQUIRED | LOG-858 rule under OP-18 | No Case capability; one low-level branch can save REVIEW_REQUIRED without a Case. |
| Courier eligibility | Accepted-assignment requirement for handoff receiver | Authoritative Courier identity/admission/active-status/vehicle/availability/capacity sources and configured provider. |
| Delivery pricing | Logistics owns quote calculation; Checkout collects | Pricing inputs, formula/rules, quote identity/version, idempotency, expiry, snapshot pinning, recalculation and compatibility contract. |
| Support | Internal Logistics placement | OP-31 workflow remains deferred; no implementation authorization. |

### 3. External/domain dependencies — do not simulate or invent

1. **Accounts/Identity:** the current repository does not evidence verified-phone provenance, OTP challenge authority or a verifiable delegate-grant issuer.
2. **PinMarket Notification:** PinMarket owns the shared capability, but no qualified provider/account/production contract is present here. LOG-786 recommends Arianet as first technical pilot candidate and Kavenegar as fallback; neither is selected or contracted.
3. **Geo/Address:** Geo domain ownership is approved, but LOG-734/735 source/provider, stable hierarchy/IDs, country coverage, licensing, validation, deployment and Accounts-versus-Address ownership remain pending.
4. **Courier/Fleet:** authoritative source for Courier admission, operational activation, vehicle identity/qualification, insurance/inspection, capacity and availability is not qualified.
5. **Stores:** Stores remains authoritative for readiness, Courier nomination, Store handover, return receiving/inspection and Product stock. Logistics consumes those assertions; it must not duplicate them.
6. **Private evidence:** current MediaAsset is not a Custody evidence service. The accountable private-evidence capability/owner and its byte-preserving, access-audited lifecycle remain unqualified.

### 4. Active internal technical gates

- Per-writer wait-for graph: WP-01 report and WP-01A Addendum delivered and architect-reviewed (LOG-858). LOG-867 proves C1 deadlock for its exact tested schedule. The Product Owner approved the narrow target-User `FOR NO KEY UPDATE` design in LOG-869; it is not implemented. Still open: separately authorized current-schema FK/unique-index catalog evidence, focused C1 regression qualification, a complete canonical lock order and runtime qualification of other FK KEY SHARE, unique-index and trigger-acquired lock edges.
- Recovery A0-U/A0-M/A0-I and E2/E3 order; Courier attestation A0-U/A0-I and exact Inbox event/replay serialization.
- LOG-848 omissions: Courier receipt replay E3/E2 ordering; Offer issuance and acceptance ordering.
- Concurrency hypotheses P1, P2, P2b, P3, P4, P5 (LOG-858): unvalidated; runtime evidence requires an explicitly approved scope.
- Physical design for the LOG-858 T12 invariant and T13 late-event audit lineage.
- Handoff joined-lock SQL/phase order; explicit PK ordering for Mission-creation Shipment locks.
- Minimal adversarial two-connection matrix and positive/negative trigger-behavior qualification.
- OP-18 deferred PostgreSQL final-state constraints, unified Custody/Transfer lineage, protected command write sets, key/replay/Runtime role lifecycle, private evidence worker and backup/restore.
- DeliveryProof and the Orders completion guard.
- Three unvalidated constraints owned by Accounts, Stores and Catalog; Logistics must not change another domain's constraint without its owner.
- Delivery pricing migration from current Stores/Orders calculation to the Logistics-owned quote boundary.
- Logistics return transport/Custody; Courier Earnings/settlement; GPS/live tracking; SLA definitions; production workers/observability/deployment. These are not implemented merely because their logical module placement is approved.

### 5. Product/owner inputs still required when the relevant workstream is activated

- Acceptance of the detailed LOG-734/735 structured destination/Geo contract and selection of authoritative source/provider/coverage.
- Actual Identity/OTP and Notification provider/account/contract qualification.
- Courier/Fleet source ownership and business qualification criteria.
- Delivery pricing inputs and commercial formula, including treatment of Store-configured delivery rules, distance basis and quote expiry/recalculation.
- Returns policy: eligible return/exchange cases, partial-return policy, cost bearer, reverse transport, inspection/disposition and customer refund authority. Partial return is not approved by the current contract.
- Courier Earnings rules: compensation basis, commission, settlement cadence, adjustment/dispute and payout ownership.
- SLA targets/windows/escalation and GPS location precision/freshness/retention/access rules.
- Production operational thresholds (lease/batch/timeout/provider retry) require measured non-production evidence and owner/platform approval.

### 6. Supersession map for historical entries

- The initial LOG-733 “owner decision required” heading is superseded by the later LOG-733 Option B owner decision and street-level refinement. The structured address contract LOG-734 and detailed Geo contract LOG-735 remain pending.
- The initial LOG-773 receiver-eligibility owner question is superseded by the later accepted-assignment decision and implementation.
- LOG-842 account reactivation “owner decision required” is superseded by owner-approved LOG-843. Implementation remains open.
- Earlier OP-18 deletion-cutoff owner questions are superseded by the owner-approved DELETE_CLAIMED cutoff. Physical design and implementation remain open.
- LOG-835's then-unapproved Evidence read recommendation is superseded by the owner-approved Evidence access policy and LOG-836. Implementation remains open.
- Earlier LOG-856 statements that local PostgreSQL catalog and Orders SQL capture were not run are superseded by LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md and the merged PR #3 evidence.
- LOG-855 full-manifest implementation and LOG-856 Orders lock-target correction are closed; do not repeat those audits absent contradictory evidence.
- Statements that WP-01 is pending, unreviewed or ready to start are superseded by LOG-858: the WP-01 report and WP-01A Addendum were submitted and architect-reviewed.

### 7. Cloud-agent execution rule

Implement only work whose owner policy is closed, direct source dependencies are present, and required gates are satisfied. For an OPEN owner/domain/provider dependency, stop only that dependent slice and report the exact missing artifact; do not invent a provider, payload, authority, permission, state, price or proof. Do not reopen closed decisions, create empty placeholder packages, run CI without explicit approval, or claim V1/Production readiness while the stated gates remain open.

**Current global gate:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated work. This register is a status consolidation, not a new authorization.


## LOG-869 — C1 remediation architecture review and owner decision (2026-12-06; DESIGN APPROVED, IMPLEMENTATION NOT AUTHORIZED)

This entry records the architect's technical recommendation and the subsequent Product Owner decision: **the narrow C1 design is APPROVED; implementation and validation are not authorized by this decision**. LOG-867 proves a reciprocal wait for one exact schedule: registration inserts a new Vendor for User N and pauses before commit; ownership transfer holds User N with `FOR UPDATE` and waits on the uncommitted unique Vendor key; registration's deferred FK check then waits on User N. The approved narrow design is to change only the target-User re-read in `transfer_store_ownership` to Django `select_for_update(no_key=True)` (PostgreSQL `FOR NO KEY UPDATE`). This is compatible with the FK `KEY SHARE` check while retaining conflict with ordinary non-key updates such as `User.is_active`, preserving the locked active-account revalidation intent.

No code, model, migration, SQL, test or workflow changed; no catalog query, test, Django command, SQL experiment or CI was run. The design approval is recorded above. Before implementation, current-schema verification of `stores_vendor.user_id → accounts_user.id` and its unique index is still required, as is a separately authorized focused C1 regression that asserts both transactions commit and final ownership/membership invariants. It does not close C2/C3/C4/O1; C4 remains a separate open deletion path. Full rationale and alternatives: [LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md](LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md).

**Gates unchanged:** Physical Design Freeze = **NO**; Implementation Authorization = **NO-GO**.


## OWNER DECISION — LOG-869 / C1 target-User lock strength (2026-12-06)

**Product Owner decision — APPROVED:** The narrow C1 remediation design is approved: in `stores.services.transfer_store_ownership`, change only the target-User locked re-read from Django `select_for_update()` to `select_for_update(no_key=True)`, generating PostgreSQL `FOR NO KEY UPDATE`. Preserve the `is_active=True` predicate, existing transaction boundary, Store and Membership lock order, ownership validation, and Vendor `get_or_create` behavior.

**Decision rationale:** For the exact LOG-867 cycle, PostgreSQL `FOR NO KEY UPDATE` is compatible with the deferred FK check's `KEY SHARE` lock, while continuing to conflict with the `NO KEY UPDATE` row lock taken by ordinary non-key updates such as `User.is_active`. This retains the intended serialization of the fresh active-account re-read while removing the specific incompatible lock edge identified in C1.

**Scope and limits:** This is approval of the architecture/design choice only. It is not authorization to modify application code, tests, SQL, migrations, database objects or workflows. It does not prove the fix for all schedules and does not close C2, C3, C4 or O1. C4's User/Vendor deletion path remains independent and open. Physical Design Freeze remains **NO** and Implementation Authorization remains **NO-GO**.

**Separate validation permissions still required:**
1. The existing manual current-schema E0 catalog capture for the exact `stores_vendor.user_id → accounts_user.id` FK attributes and unique index.
2. The bounded two-connection C1 regression/classifier update and execution, preserving the LOG-867 schedule and asserting SQL lock mode, both commits, absence of `40P01`/`55P03`/`57014`, and final Vendor/Store/OWNER-membership invariants.

No catalog capture, test, SQL, Django command or CI run is authorized by this decision. Full rationale: [LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md](LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md).



## LOG-870 — Initial preflight disposition (historical; superseded)

The initial checkpoint recorded the E0 scope mismatch and C1 implementation/test gaps before the subsequent explicit owner authorization. Its statement that the production edit was still unauthorized and that no code changes had occurred is superseded by the following owner-authorization decision and the current implementation status in `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.

## LOG-870 — Owner authorization for the narrow C1 implementation (2026-12-06)

After the earlier E0/C1 validation authorization, the Product Owner explicitly authorized the one-line C1 production implementation: in `stores.services.transfer_store_ownership`, change only the target User re-read to Django `select_for_update(no_key=True)` / PostgreSQL `FOR NO KEY UPDATE`. Preserve the `is_active=True` predicate, transaction boundary, Store/Membership lock order, ownership validation, and Vendor `get_or_create` behavior. The change is now prepared on the LOG-870 PR branch and is not yet merged or runtime-qualified.

The E0 capture and C1 regression were narrowed/prepared under their existing authorizations. E0 emits only the Vendor-to-User FK and Vendor user unique index. C1 asserts the same LOG-867 schedule's positive post-fix contract. Neither validation has run; no runtime success is claimed. The exact status and evidence requirements are in `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.

## LOG-870 — E0 report correction and one-time rerun boundary (2026-12-06)

The Product Owner authorized correction of the E0 report script, reconciliation of LOG-870 documentation, and exactly one corrected E0 execution. The report script was corrected on `main` in commit `8f18659252c2fa7880ae6aeb51b816f1d6fc808b`: three JSON-text comparisons for FK/index column arrays now use `jsonb_build_array('user_id')` / `jsonb_build_array('id')`. Scope remains limited to `stores_vendor.user_id → accounts_user.id` and the immediate unique index on `stores_vendor(user_id)`; no production code, migration, schema, or catalog scope changed.

The prior E0 run `47668662236` failed only at report generation after successful PostgreSQL 18.6 preflight and 47-migration provisioning; it yielded no valid FK/index evidence. C1 run `47668831836` passed its exact two-connection schedule and must not be repeated. The connected GitHub integration has no Actions `workflow_dispatch` operation, so the corrected E0 run has **not** been dispatched from this session. The one authorized E0 run remains pending manual dispatch and artifact verification. Do not rerun the prior E0 attempt (it would use the old commit), do not dispatch C1, and do not run C1/C3/C4 tests or Full Suite.

**Current gates:** E0 = **SCRIPT CORRECTED / RUNTIME EVIDENCE PENDING**; C1 = **PASSED FOR EXACT SCHEDULE**; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the narrow approved C1 slice. LOG-870 remains open until corrected E0 evidence is verified.

## LOG-870 — corrected E0 runtime evidence (2026-12-06)

**Result: PASS for the exact authorized E0 scope.** Workflow run [47670969718](https://github.com/reza-7367/LOGISTICS/actions/runs/47670969718), attempt 1, was manually dispatched on `main` at commit `14ae0899ccdef18480813affb5ca3462b85aac26`. Job `146149744885` completed successfully; all workflow steps passed, including baseline-drift guard, PostgreSQL preflight, pinned migration application, report generation, and artifact upload.

**Artifact:** [`wp02-e0-current-schema-fk-catalog`](https://github.com/reza-7367/LOGISTICS/actions/runs/47670969718#artifacts) — artifact ID `15996627652`, 4,090 bytes, SHA-256 `36d6603f0ac90601653d9ce54fc51e98dc59a0920ebcc2bb2ffb4bb79a365fc0`. The downloaded ZIP was inspected directly; its `run-context.txt` identifies the same commit/run and `postgis/postgis:18-3.6` image.

**Provisioning evidence:** `pinned-manifest.json` and `migrate.log` agree on exactly 47 migrations, with Django 6.1.3 reporting “Applied exactly 47 migrations”. PostgreSQL reports version 18.6; PostGIS extension version is 3.6.4.

**FK evidence (only authorized relationship):** exactly one matching FK, `stores_vendor.user_id → accounts_user.id`, constraint `stores_vendor_user_id_fcfb54cc_fk_accounts_user_id`; one referencing and referenced column; `convalidated=true`, `conenforced=true`, `condeferrable=true`, `condeferred=true`, MATCH SIMPLE, and NO ACTION for update/delete. Definition: `FOREIGN KEY (user_id) REFERENCES accounts_user(id) DEFERRABLE INITIALLY DEFERRED`.

**Unique-index evidence (only authorized index):** `stores_vendor_user_id_key`, unique B-tree on `stores_vendor(user_id)`; one key column, no included columns, no predicate; `indisvalid=true`, `indisready=true`, `indislive=true`, `indimmediate=true`, not primary/exclusion, NULLS DISTINCT; backing constraint is validated, enforced, non-deferrable UNIQUE(user_id).

**Scope boundary:** this qualifies only the Vendor-to-User FK and Vendor.user_id unique index in the pinned disposable current-schema database. It does not capture Product.store_id, other FK/index relations, or prove the global Store/Product lock graph. C1 remains passed only for its exact tested schedule. C2, C3, C4 and O1 remain open; global writer inventory remains incomplete. Physical Design Freeze remains **NO** and global Implementation Authorization remains **NO-GO** outside the approved C1 slice. No additional tests or workflows were run.


## LOG-870 — bounded package closure (2026-12-06)

**Disposition: CLOSED for the approved bounded scope.** C1's exact two-connection positive regression passed (run `47668831836`); the corrected E0 catalog capture passed once (run `47670969718`, job `146149744885`, artifact `15996627652`). E0 verified only `stores_vendor.user_id → accounts_user.id` as a validated, enforced, deferred FK and `stores_vendor_user_id_key` as the valid/ready/live immediate unique index on `stores_vendor(user_id)`, after exactly 47 pinned migrations on PostgreSQL 18.6 / PostGIS 3.6.4. The failed earlier E0 run `47668662236` remains historical and is superseded by the successful corrected run.

This closure applies only to the C1 remediation and exact-schedule regression plus the bounded E0 FK/index evidence. It does not close WP-02 or the global Store/Product writer inventory, nor C2/C3/C4/O1, A0-I, Handoff, Mission PK ordering or OP-18. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the approved C1 slice. Next action is a read-only architect reconciliation of C2/C3/C4/O1; any runtime probe or test requires separate explicit authorization.


## LOG-871 — C2/C3/C4/O1 read-only reconciliation (2026-12-06)

The current source paths were re-fetched from `main` at `b6e8b4312e01eb409c295f2c9f80cce219ed5b34`. Disposition: **C2 evidence-first** because the C1 `FOR NO KEY UPDATE` change removes the old User-FK conflict on ownership transfer, while `add_store_member` / `reactivate_store_member` still take target User `FOR UPDATE`; current LOG-870 E0 does not include Checkout's User and Store FKs or RI trigger ordering; **C3 two-connection candidate** only for a Store deletable by the StoreAdmin collector with no relevant direct/transitive PROTECT dependants; **C4 two-connection candidate** only for a target User with an existing Vendor and no Store, StoreMembership or other PROTECT dependant; **O1 evidence-first** because joined `select_for_update()` source does not prove row-lock acquisition order. No deadlock is claimed for any of these paths.

The exact source paths, lock dependencies, evidence requirements and preconditions are recorded in `LOG-871_C2_C3_C4_O1_READ_ONLY_RECONCILIATION.md`. This is a source/document reconciliation only. No SQL/catalog/trigger probe, Django command, test, workflow, CI, application code, model or migration was changed or executed. Existing owner decisions and manual-only CI policy remain unchanged. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the narrow approved C1 slice.


## LOG-872 — E1 evidence package design (2026-12-06)

LOG-872 defines, but does not authorize implementation or execution of, a separate manual-only E1 current-schema package. Scope is limited to the three C2 Checkout FKs, the C4 Store→Vendor FK, the C3 StoreMembership→Store FK, and RI trigger metadata for those exact constraints. LOG-870 E0 remains unchanged and is the evidence source for Vendor→User FK and Vendor.user_id unique index. O1 is a separate generated-SQL/EXPLAIN evidence section. Catalog metadata alone does not prove deferred-trigger firing order or row-lock acquisition order. No workflow, script, SQL, Django command, test or CI was created/run. Creating E1 requires separate explicit owner approval naming its artifact/scope; A4/A5 observations and S.2/S.3 concurrency tests each require their own authorization. Full scope and acceptance criteria: `LOG-872_BOUNDED_FK_TRIGGER_AND_O1_EVIDENCE_PLAN.md`.


## OWNER DECISION — LOG-873 / merge E1 evidence tooling (2026-12-06)

**Product Owner approval received:** merge PR #7 at the exact reviewed head `0df999b7846776348bad4a450ea5fa1c1d8f6323` into `main`. GitHub confirms squash merge commit `86295b4ba1a26dc110360b22ce7aef9f354575b2`. Scope is limited to the four manual-only E1 tooling files; no production application/model/migration/schema change and no E0 modification.

This approval includes the one-time E1 workflow dispatch and artifact verification as the next evidence step, but does not approve A4/A5 lock probes, C3 S.2, C4 S.3, Full Suite or unrelated workflows. E1 must not be called passed until the run on the merged `main` commit and its artifact are independently inspected. The connected GitHub integration in the review session has no workflow-dispatch operation; the dispatch remains pending Cloud execution. See [LOG-873 execution record](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md).

**Gates unchanged:** C2/C3/C4/O1 remain open; global writer inventory incomplete; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside previously approved narrow slices.


## LOG-873 — E1 execution record (2026-12-07; no new binding decision)

E1 was dispatched once on `main` at `c38626e9f8088256aa2e44579e323429fb88370f` (run `47700284161`, job `146242530578`, success; artifact `16008453643`). Its bounded evidence satisfied the LOG-872 acceptance criteria as verified from the job log (14/14 checks; artifact zip not independently downloaded). This records evidence only: no architectural decision changed, and C2 A4, O1 A5, C3 S.2, C4 S.3 and Full Suite remain separately gated. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices. Details: [LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md) §5.


## LOG-873 — E1 artifact verification addendum (2026-12-07; evidence only, no binding design decision)

The Product Owner authorized the one-time E1 run after PR #7 merge. Run `47700284161`, attempt 1, succeeded on `main` at `c38626e9f8088256aa2e44579e323429fb88370f`; job `146242530578` completed successfully. Artifact `16008453643` was subsequently downloaded independently (16,374 bytes); its SHA-256 `f1819b5be39f1119ddc334d6c2a3ac085498e71132b76b92e0195d74a48bbe2f` matches the GitHub API digest, and all 12 files listed in `SHA256SUMS` verify successfully.

The artifact confirms five exact, validated/enforced, DEFERRABLE INITIALLY DEFERRED FKs, each with four enabled deferred RI triggers, and the O1 generated SQL/EXPLAIN. The StoreMembership→Store FK is database NO ACTION; Django Collector implements the model-level cascade. O1's unqualified joined `FOR UPDATE` includes StoreEditRequest, Store and submitter User in the lock scope; row-lock acquisition order remains unknown. No trigger firing order, wait-for edge or deadlock is established.

This addendum records verified evidence only. It does not approve any code change or A4/A5/S.2/S.3/Full Suite execution. Proposed next evidence step: separate O1/A5 lock-footprint observation, subject to explicit owner authorization. C2/C3/C4/O1 remain open; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices.

## LOG-874 — O1/A5 protocol-preparation authorization (2026-12-07; no new lock-design decision)

**Product Owner approval received:** prioritize O1/A5 and prepare a bounded lock-footprint observation protocol. This authorization covers source reinspection, protocol drafting and documentation updates only.

The protocol is recorded in `LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md`. It specifies two reciprocal observations with exactly two PostgreSQL sessions on a pinned disposable database. Schedule A holds Store S and probes User N with `FOR UPDATE NOWAIT` while the exact joined review query is confirmed waiting on Store. Schedule B holds User N and probes Store S while that same query is confirmed waiting on User. A NOWAIT conflict is interpreted only after the blocker PID and fixture isolation are verified.

**Explicit exclusions:** this is not authorization to execute either schedule, SQL, Django commands, tests or GitHub Actions; not authorization to change `review_store_edit_request` or add `of=("self",)`; and not authorization for A4, S.2, S.3 or Full Suite. Cloud must first submit its harness/command and disposable database provisioning/cleanup proposal. A separate explicit Product Owner approval is required for the exact A5 execution. No binding lock-design decision is made by this record.

Gates remain: O1/A5 = **OPEN / PROTOCOL PREPARED**; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside previously approved narrow slices.

## LOG-874 — A5 proposal review and staged authorization recommendation (2026-12-07)

The Product Owner supplied Cloud's execution proposal, now archived as `LOG-874_A5_EXECUTION_PROPOSAL.md`. The architecture review is in `LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md`. Review-start baseline was verified as main HEAD `d7a1a4acf35f7a7dbe0fa835bf13e72e38a2d90a`; source blob `stores/review_services.py` remained `0377c683baad74ccb93b12a04d2359879dda1938`.

The two-session reciprocal NOWAIT design is accepted in principle, subject to the documented corrections: no mandatory tuple-lock row in `pg_locks`; use `pg_blocking_pids` and the controlled H-held target row lock as primary blocker proof; capture actual SQL per schedule as a runtime hash guard; capture non-ANALYZE EXPLAIN per schedule only as plan evidence. `pgrowlocks` stays disabled. No automatic rerun is permitted.

**Authorization status:** no implementation/merge/dispatch permission has yet been granted by this record. Recommended next approval is limited to (a) additive branch + PR implementation of the four proposed files and required documentation corrections. (b) PR merge and (c) the exact one-time workflow dispatch remain separate, later approvals after the actual diff and final workflow are inspected. No A5 execution, SQL, Django command, test or workflow run is authorized.

O1/A5 remains OPEN / PROPOSAL REVIEWED / OWNER AUTHORIZATION PENDING. Physical Design Freeze = NO. Global Implementation Authorization = NO-GO outside approved narrow slices.


## LOG-874 — A5 implementation permission record (2026-12-07; no new lock-design decision)

The Product Owner authorized implementation of the additive A5 harness on a branch and a PR only, after the architecture review's staged recommendation (a). Merge (b) and dispatch (c) were not authorized. Cloud opened PR #8 from `cloud/log-874-a5-lock-footprint` (implementation commit `6885c44143280ce24a81d6abb27fd767bd7ea8aa`; four additive files; base `1aa7fef69c9dc1d81f7a5aa87aa9f24dfb1ce1b2`). No application code, ORM, model, migration, schema, E0 or E1 file changed, and nothing was executed. The two required evidence corrections (no mandatory tuple-lock row; E1 SQL-hash guard with plan-only EXPLAIN) are implemented as review-specified. Gates unchanged: O1/A5 OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices; A4/S.2/S.3/Full Suite not authorized.


## LOG-874 — PR #8 static review disposition (2026-12-07; no lock-design decision)

The Product Owner's branch/PR-only authorization remains limited to additive A5 implementation and documentation. Static review of PR #8 at head `3f8aea1a77556e37bbaf11859c681825874ff4bc` found one P1 evidence gap and two P2 evidence improvements; this entry records review disposition only and makes no new lock-order or physical-design decision.

- **P1:** R rollback is not mechanically established by the current `r_rolled_back` flag, which is derived from thread termination and a commit-attempt flag rather than an explicit post-atomic rollback/idle-state confirmation. The final acceptance summary relies on this flag. Cloud must make the confirmation explicit and fail closed to INCONCLUSIVE if it cannot be verified.
- **P2:** require the R query-start event wait to succeed; include and assert R's transaction isolation in the evidence.
- Other reviewed elements (two-session topology, blocker attribution, NOWAIT/savepoint, SQL hash, plan-only EXPLAIN, fixture/model fit, migration manifest, cleanup shell and manual-only workflow) had no additional blocking finding in this static pass.

**Disposition:** PR #8 remains open and is not ready for merge approval. No SQL, Django command, test, harness or workflow execution is authorized. Merge and one-time dispatch remain separate explicit owner gates. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO**.


## LOG-874 — PR #8 audit correction record (2026-12-07; no new lock-design decision)

The architecture static audit of PR #8 (P1 rollback evidence; P2 query-start wait; P2 isolation) was addressed on the same branch by correction commit `a7bf6d976dca4ed6cf24071a180f247db4cfc049` (harness and run script only). Rollback of R and H is now acceptance-relevant only when evidenced (idle connection states, server-reported `aborted` for R's transaction id, no commit attempt); an unprovable rollback makes the schedule INCONCLUSIVE. Query start is a required check and isolation is asserted `read committed` for both sessions. No lock-design decision changed; no application code, ORM, model, migration, schema, E0 or E1 change; nothing executed, merged or dispatched. Gates unchanged: O1/A5 OPEN; Physical Design Freeze = **NO**; Implementation Authorization = **NO-GO** outside approved narrow slices.


## LOG-874 — second PR #8 static re-review (2026-12-07; no lock-design decision)

Static re-review at branch head `ab64e984d42d1254e9befd33c7b552b3469d390b` finds the earlier rollback proof P1 and query-start/isolation P2 corrections addressed. Two new P2 evidence/cleanup issues remain: the external `timeout --kill-after=10` may pre-empt the harness's possible ~20-second teardown sequence; and final jq acceptance does not require the recorded `template_dropped=true` result. These are execution-harness/cleanup quality issues only and make no new lock-design decision.

PR #8 remains open and is not ready for merge approval. Cloud is to make only the bounded timeout-grace and template-drop acceptance corrections, then return the updated diff. No SQL, Django command, test, harness, workflow execution, merge or dispatch is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices.

## LOG-874 — second-review cleanup corrections implemented (2026-12-07; no lock-design decision)

Cloud implemented the two P2 cleanup corrections on PR #8 (`d8ced1b`): kill-after sized to the harness teardown budget with SIGKILL forced to INCONCLUSIVE, and a mandatory `template_dropped=true` acceptance check. No architectural or lock-design decision changed; PR #8 remains open and unmerged pending static re-review and separate owner authorization.


## LOG-874 — PR #8 third static re-review: timeout grace remains insufficient (2026-12-07)

Reviewed against the GitHub branch head `2072e3a41424e3072dbfcfff975bf060d104218c`; PR #8 remains open and unmerged. The earlier P2-B template cleanup acceptance gap is **ADDRESSED IN STATIC REVIEW**: `finalize()` requires the exact `template_dropped=true` run-context line and includes an independent mandatory jq summary check, so false or missing evidence makes `overall_passed=false`.

**P2-A — timeout grace is improved but not yet proven sufficient.** The shell now derives a 30-second grace from two 10-second R-thread joins plus a 10-second floor/margin. However, the actual teardown path is not limited to those joins: after the first join it can execute `pg_terminate_backend()` through H (H's `statement_timeout` is 5 seconds), perform the second 10-second join, then query `pg_xact_status()` through H (again subject to the 5-second statement timeout), roll back/close H, write result and cleanup JSON, and flush the timeline. The two joins plus the two bounded SQL calls alone can consume the full 30 seconds, before rollback/close and evidence serialization overhead. Therefore `--kill-after=30` is not demonstrably greater than the full teardown budget and does not provide the stated margin. The current comment that the remaining statements are “a few short statements” does not establish a bound.

**Required narrow correction:** make the full teardown path explicitly bounded and derive `kill-after` from all bounded waits/SQL timeouts plus a real margin (or otherwise reduce the internal waits). Keep the 90-second harness limit and 10-minute workflow timeout unchanged. Preserve fail-closed behavior: any forced kill or incomplete cleanup/evidence must remain INCONCLUSIVE; database force-drop is containment, not rollback proof. Also ensure the shell's SIGKILL detection and missing/partial artifact handling cannot allow a conclusive classification after interrupted teardown.

No other new finding was identified in the reviewed run-script changes. The harness source itself remains unchanged from the prior reviewed version. Review was static only; no SQL, Django command, test, harness, workflow dispatch or workflow run was executed.

**Disposition: PR #8 NOT READY FOR MERGE APPROVAL.** P2-B is addressed; P2-A remains OPEN. No application code, ORM, model, migration, schema, E0 or E1 change is requested. No merge, dispatch or execution is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**.

## LOG-874 — third-review teardown-budget correction implemented (2026-12-07; no lock-design decision)

Cloud implemented the P2-A correction on PR #8 (`aa29b0e`): kill-after derived from the full teardown budget (50 s + 15 s margin = 65 s) and every non-clean or incomplete harness path forced to INCONCLUSIVE with a mandatory completion check. No architectural or lock-design decision changed; PR #8 remains open and unmerged pending static re-review and separate owner authorization.


## LOG-874 — PR #8 fourth static re-review: P2-A addressed (2026-12-07)

Reviewed the live GitHub branch `cloud/log-874-a5-lock-footprint` at head `d3b82221a5fcef0d20ea9301ca1e85cee7f51b8f`; PR #8 is open and unmerged. Branch comparison: 29 commits ahead of `main`, 0 behind. Review was static only.

**P2-A — teardown budget: ADDRESSED IN STATIC REVIEW.** The harness now declares plain numeric constants `R_RELEASE_WAIT_S=10`, `H_STATEMENT_TIMEOUT_S=5`, `TEARDOWN_JOINS=2`, and `TEARDOWN_H_ROUNDTRIPS=6`. The run script extracts these values from the harness and derives a 50-second teardown allowance plus a 15-second margin, for `timeout --kill-after=65`. H's psycopg connection builds its server-side `statement_timeout` from the same five-second constant. The two bounded joins account for up to 20 seconds; the six five-second slots conservatively cover the H rollback/terminate/status operations and connection close (the close itself is local and does not require a server response, so this accounting overestimates rather than understates the network round trips). The 90-second command timeout and 10-minute workflow timeout are unchanged.

**Fail-closed completion: ADDRESSED IN STATIC REVIEW.** The harness writes the per-schedule completion marker only after result, cleanup and timeline evidence have been written. The shell accepts completion only when exit code is zero and the marker's schedule/classification match the result. Any non-zero exit, missing/mismatched marker or missing/invalid result leaves the schedule non-conclusive; the summary independently requires `harness_completed == true`, `harness_sigkilled == false`, successful exit and cleanup/rollback evidence. A timeout/crash path therefore cannot pass acceptance merely because an earlier result file contained OBSERVED/NOT_OBSERVED. A forced database drop remains containment, not rollback evidence. Network stalls that exceed server-side bounds may still cause SIGKILL, but such a path fails closed.

**P2-B — template cleanup:** remains ADDRESSED; exact `template_dropped=true` is required by the final summary.

**Disposition:** the timeout/cleanup findings from the previous review are addressed in static review. No new blocking issue was identified in the reviewed changes. This is not runtime validation: the harness has not been run against Django/PostgreSQL. Cloud-reported `bash -n`, `py_compile` and synthetic jq checks are recorded as reported evidence, not independently rerun in this review. No SQL, test, Django command, harness, workflow dispatch/run, merge or schema/ORM/migration change was performed or authorized by this review. PR #8 remains open and unmerged; merge and dispatch still require separate explicit owner authorization. O1/A5 remains OPEN pending the owner's next gate decision; Physical Design Freeze = **NO**.


## LOG-874 — A5 runtime evidence disposition (2026-12-08; no lock-design decision)

The one-time A5 run `47915191867` on `526ac2983f329eb1a87c39c6c9b86b816e09dbb8` is **INCONCLUSIVE / MISSING** for both schedules. The artifact's ZIP digest and all listed file hashes were independently verified. Both harnesses terminate in the recorder with `TypeError: Recorder.event() got multiple values for argument 'name'`; therefore no admissible lock-footprint, SQL-hash, NOWAIT, EXPLAIN, blocker-attribution or rollback evidence exists. The wrapper confirms zero residual backends before dropping each disposable schedule DB and confirms the template DB was dropped, but forced drop is not rollback proof. No lock-design or ORM decision is made. O1/A5 remains OPEN; Physical Design Freeze = **NO**. The one-time dispatch authorization is consumed; any further A5 execution requires a narrow recorder correction, review, and separate explicit owner authorization. See [LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md](LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md).

## LOG-875 — A5 Recorder correction recorded (2026-12-08; no lock-design decision)

Cloud renamed `Recorder.event`'s first parameter to `event_type` on `cloud/log-875-a5-recorder-fix` (`9b458ff`) to remove the `name` keyword collision that caused the earlier A5 run's TypeError. Syntax-checked only; runtime validation not performed. The earlier run stays INCONCLUSIVE/MISSING; a new run requires separate owner authorization. No architectural decision changed.


## LOG-876 — PR #9 static review disposition (2026-12-08; no merge or runtime authorization)

Reviewed PR #9 at head `31f22206a1535f4a69aeaf866d37af9636fa11dd` against base `main` (`a50373243f069ee0e996caf912fc55227040c059`). The PR contains four commits and six changed files: the A5 harness plus five documentation files. The code diff is limited to renaming the first parameter of `Recorder.event` from `name` to `event_type`, while retaining the serialized timeline key `event`.

Independent static call-site inspection found 14 `rec.event(...)` calls plus the single `self.event(...)` call in `Recorder.check`. No current call supplies `event_type`, `self`, `ts`, or `event` as a detail keyword; the `identity` mapping keys also do not collide. The documentation preserves the prior evidence boundary: run `47915191867` remains INCONCLUSIVE/MISSING, no lock-design conclusion is drawn, and any new A5 runtime attempt requires separate explicit owner authorization. No blocking defect was found in the reviewed diff.

A GitHub COMMENT review was submitted (review ID `6235277544`), not an approval. At review time GitHub reported zero check runs and zero `pull_request` workflow runs for the head commit; the commit status was `pending`. Inspection of all nine workflow definitions showed they are intentionally manual-only (`workflow_dispatch`); none has a `pull_request` trigger. Therefore, the absence of automatic PR checks is expected and is not a failed CI result. Review was static only: no tests, SQL, Django command, workflow execution, or A5 runtime attempt was performed or authorized. PR #9 is not approved for merge by this review. Repository branch-protection requirements could not be verified with the available GitHub permissions. O1/A5 remains OPEN; Physical Design Freeze = **NO**.


## LOG-877 — PR #9 merge authorization exercised (2026-12-08; no lock-design or runtime decision)

After the LOG-876 static COMMENT review and the subsequent final owner authorization, PR #9 was merged into `main` using the **merge commit** method. PR #9 is now closed/merged. Merge commit and resulting `main` HEAD: `05ea391dfdee3266ab62b6e6ff9bbe64e6acec41`.

The merged code change remains narrowly limited to renaming the first parameter of `Recorder.event` from `name` to `event_type`, while preserving the serialized timeline key `event`. The PR also carries the five agreed documentation updates. LOG-876's statement that merge was not authorized accurately described the state at the time of that review; this LOG-877 entry records the later, separate owner authorization and its execution.

**Validation boundary:** the merge is not runtime validation. The earlier A5 run `47915191867` remains INCONCLUSIVE/MISSING and does not establish a lock footprint, rollback proof, or lock-design conclusion. No A5 dispatch/rerun, test, SQL, Django command, or workflow execution was performed for this merge. Any new A5 runtime attempt requires separate explicit Product Owner authorization. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside approved narrow slices.


## LOG-878 — Post-merge Recorder and A5 evidence-path static audit (2026-12-08; no runtime or lock-design decision)

Static review was performed against merged PR #9 on `main` (merge commit `05ea391dfdee3266ab62b6e6ff9bbe64e6acec41`). Reviewed the harness Recorder, all 15 event call sites, the two-session worker/teardown rollback evidence path, shell timeout/completion-marker handling, final jq acceptance, and the manual-only workflow.

The `event_type` rename resolves the original duplicate-`name` argument failure while retaining the serialized `event` field. No current event call site supplies `event` or `ts` as detail keys. The teardown and wrapper remain fail-closed by source inspection: rollback must be evidenced, the completion marker must match the result and be written last, incomplete/non-zero runs are downgraded, and forced database drop is not treated as rollback proof. Final acceptance requires the full set of per-schedule evidence and cleanup checks.

**Disposition:** no blocking defect found in this static pass. **Non-blocking hardening note:** because `{"ts": ..., "event": event_type, **detail}` permits mapping expansion to overwrite reserved envelope keys, a future caller could corrupt event metadata by supplying `event` or `ts`; no current caller does so. Consider rejecting these keys or making the envelope authoritative in a separately reviewed change.

No Python execution, tests, SQL, Django commands, workflow dispatch/run, or A5 runtime attempt was performed. This does not validate runtime behavior or change the prior A5 evidence disposition: run `47915191867` remains INCONCLUSIVE/MISSING. O1/A5 remains OPEN; a new runtime attempt requires separate explicit Product Owner authorization. Physical Design Freeze remains **NO**.


### LOG-878 publication correction note (2026-12-08)

During publication of the LOG-878 audit record, an unintended trailing literal token was briefly appended to the harness file by the documentation update operation. It was removed immediately in the next commit. The final harness blob was re-fetched and verified to have the exact same Git blob SHA as the reviewed pre-publication source (`01869b9d0b33ada2748d107aa710e2160b3f90ec`); therefore the net source state is unchanged from the audited revision. No harness, test, SQL, Django command or workflow was executed during this correction.


## LOG-879 — A5 execution authorization received; dispatch capability unavailable (2026-12-08)

The Product Owner explicitly authorized proceeding with the necessary work, including a new bounded A5 runtime attempt after the LOG-875 Recorder correction, PR #9 merge and LOG-878 static audit. The authorized next execution is one manual dispatch of `.github/workflows/wp02-o1-a5-lock-footprint.yml` from the corrected `main`, then independent artifact and run-log review. This does not authorize A4, C3 S.2, C4 S.3, Full Suite, unrelated workflows, production schema changes or a global implementation/physical-design freeze.

The current GitHub integration has no workflow-dispatch/create-run operation. It can read workflow definitions, runs, jobs, logs and artifacts, and can rerun existing jobs/runs; rerunning historical run `47915191867` is not a valid substitute because it uses the pre-fix Recorder revision. Therefore no dispatch or runtime execution was performed in this session. Current `main` was verified at `65c37158aa7732025fdf82aab8083ffb7d6bdd8c`; corrected workflow/harness/runner were inspected. No test, Python harness, Django command or SQL was executed.

Authorization is recorded as **GRANTED / NOT YET EXERCISED**. O1/A5 remains OPEN; the historical run remains INCONCLUSIVE/MISSING; Physical Design Freeze = **NO**. Next step: use an authorized GitHub Actions interface to dispatch the exact workflow once on current `main`, then audit the resulting run and artifact. No other execution scope is implied.


### LOG-880 — A5 runtime result and next gate (2026-12-08)

Run [48002865210](https://github.com/reza-7367/LOGISTICS/actions/runs/48002865210), attempt 1, ran the exact manual A5 workflow on `main` at `0a9adcc2978a71993b2546222d8fb5b064f2b993`. Both schedules are **INCONCLUSIVE**. In each, `pg_blocking_pids(R)` correctly returned exactly H, but the subsequent `pg_stat_activity` snapshot did not include R. Static correlation identifies the cause: H had already queried `pg_stat_activity` earlier in its still-open transaction, before R existed; PostgreSQL 18 retains the current-activity snapshot for the transaction until `pg_stat_clear_snapshot()` is called. The narrow candidate correction is to clear that snapshot immediately before the activity observation, preserving the two-session invariant. Official reference: https://www.postgresql.org/docs/18/monitoring-stats.html.

The artifact (ID `16141689855`) confirms both rollback proofs, no R commit, zero residual backends, both disposable DBs dropped, and `template_dropped=true`. Pre-captured SQL hashes match E1; execution hash and NOWAIT probe were not reached/recorded. No deadlock/40P01 was recorded. This run does not qualify the lock footprint or establish a deadlock result. O1/A5 remains OPEN; Physical Design Freeze = **NO**. The one-run authorization is consumed; do not change code or dispatch another A5 run without a separate owner authorization. No production code/schema, ORM, migration or other workflow changed.


## LOG-880 — snapshot correction implementation (2026-12-08)

The owner authorized a narrow correction after run `48002865210` showed both A5 schedules INCONCLUSIVE because H reused a stale `pg_stat_activity` snapshot. The harness now calls `pg_stat_clear_snapshot()` immediately before the activity query in `snapshot()`. This clears H's transaction-local activity snapshot so the observation can see R; it does not alter the lock protocol or application behavior. The change is on `cloud/log-880-clear-pg-stat-snapshot`, commit `5c99d3c4700054c25afc625ada9e05bdbb4196f9`; supporting audit: `LOG-880_PG_STAT_ACTIVITY_SNAPSHOT_CORRECTION.md`.

The correction is merged by PR #10 / Merge Commit `6e9e5b7d5a3ab7fa8b4923cb978f6183c38e49d8`. It remains unvalidated at runtime and makes no lock-design decision. One corrected manual A5 dispatch is owner-authorized; however, the available GitHub integration exposes no workflow-dispatch action. The run and artifact must be independently audited when dispatched through an authorized GitHub Actions interface. Until a conclusive corrected run passes acceptance, O1/A5 remains OPEN and Physical Design Freeze = **NO**. A4, S.2, S.3, Full Suite, unrelated workflows and production changes remain outside scope.

## LOG-881 — A5 joined-row-lock runtime observation accepted (2026-12-08)

The corrected manual workflow [run 48053725462](https://github.com/reza-7367/LOGISTICS/actions/runs/48053725462), attempt 1, ran on `main` at `d6935aaf7d9933091c6fb4212d3070b7bbaa0933`. Job `147433727334` succeeded. Artifact `16164666637` (`wp02-o1-a5-lock-footprint-observation`, 26,521 bytes) was independently downloaded. Its ZIP SHA-256 `b555cc197fa60c70e35bf40d7788d57cdb78bca2924debdabd0f7c79762ac6cc` matches the GitHub API digest; all 29 entries in `SHA256SUMS` passed. The machine summary reports `overall_passed=true` (23/23 checks); each schedule passed all 36 checks.

**Schedule A — NOT_OBSERVED:** H (PID 169) held Store S; R (PID 170) was confirmed waiting on H by `pg_blocking_pids(R)=[169]`, and `pg_stat_activity` showed R active on a transaction-ID Lock wait. No third client backend existed. R's exact E1-hash query was verified. The User N `FOR UPDATE NOWAIT` probe acquired the row and recovered its savepoint. Thus R had not acquired a conflicting User N lock at that observation point while waiting on Store S.

**Schedule B — OBSERVED:** H (PID 178) held User N; R (PID 179) was confirmed waiting on H by `pg_blocking_pids(R)=[178]`, and live `pg_stat_activity` showed R active on a transaction-ID Lock wait. No third client backend existed. R's exact E1-hash query was verified. The Store S `FOR UPDATE NOWAIT` probe failed with SQLSTATE `55P03` and recovered its savepoint. Thus R already held a conflicting Store S lock while waiting on User N.

The reciprocal results support **Store S before submitter User N** for this exact query, fixture and observed PostgreSQL plan. They are complementary, not contradictory. The LOG-880 `pg_stat_clear_snapshot()` correction worked: both snapshots captured R. Both sessions used READ COMMITTED; H rollback and R server-confirmed abort/no-commit were evidenced; both disposable schedule databases and the template were dropped; no residual client backends remained; no `40P01` deadlock was recorded. The expected Schedule B `55P03` is a NOWAIT probe result, not a deadlock.

**Disposition:** A5 protocol acceptance is **CLOSED for this bounded scope**. This does not establish a universal lock order, a full joined-query lock order across every relation, or absence of other deadlock cycles. O1's broader architecture review remains OPEN to compare this bounded result with relevant writer lock orders and plan variability. No ORM/query change follows automatically. C2/C3/C4, A4, S.2/S.3, Full Suite and other gated work remain separately authorized. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside approved narrow slices. Full evidence: [LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md](LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md).


## LOG-882 — O1 review-query and competing-writer reconciliation (2026-12-08)

LOG-882 performs a read-only source audit against main HEAD `5b3e31da08789b386e96f0aa13df71c2a16a54df`. LOG-881's reciprocal A5 observations support Store S before submitter User N for the exact review query, fixture and observed plan. The named Store-side service paths (`submit_store_edit_request`, `add_store_member`, `reactivate_store_member`, and `transfer_store_ownership`) have Store-first prefixes; role update/deactivation lock Store and membership without explicitly locking the target User.

The first Checkout atomic block in `orders.views.order_create` inserts optional UserAddress and Order rows referencing User before inserting VendorOrder rows referencing Store. E1 proves the relevant three FKs are DEFERRABLE INITIALLY DEFERRED, but does not prove deferred RI-trigger execution order. Therefore Checkout remains a conditional User-before-Store candidate; no reverse edge or deadlock is claimed. This leaves O1 OPEN / EVIDENCE-FIRST. The next bounded step is the existing LOG-865 A4 disposable-database ordering observation, with and without saved-address insertion, under separate explicit owner authorization. No A4, SQL, Django command, test, workflow, ORM/query change or production action was executed or authorized by this source audit. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices. Full audit: [LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md](LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md).


## LOG-883 — A4 owner authorization and harness preparation (2026-12-08)

The Product Owner explicitly authorized the bounded A4 observation in two cases: real Checkout with the optional saved-address insert and real Checkout without it. The observation must hold Store S, observe the real Checkout request waiting at COMMIT behind that holder, and use an independent `FOR UPDATE NOWAIT` probe on the same buyer User N. It is an ordering observation, not a deadlock reproduction.

A manual-only workflow and harness were prepared on `cloud/log-883-a4-checkout-observation`:
- `.github/workflows/wp02-a4-checkout-deferred-fk-order-observation.yml`;
- `.github/scripts/wp02_a4_checkout_fk_order_observation.py`;
- [LOG-883_A4_EXECUTION_HARNESS.md](LOG-883_A4_EXECUTION_HARNESS.md).

The harness reuses the pinned E1 47-migration disposable database provisioner, rechecks the exact three deferred C2 FKs, invokes the real `orders.views.order_create` through Django's test Client, records the backend/wait/lock evidence, and requires both Checkout requests to commit after Store release. Either NOWAIT outcome is a valid observation; protocol acceptance is not a claim that the reverse edge was found.

**Execution status:** harness prepared on branch only; PR review/merge and manual dispatch on `main` remain pending. The GitHub integration available in this session has no `workflow_dispatch` operation, so no workflow was dispatched. No Python syntax check, Django command, SQL experiment, test, workflow, application code or production database action was executed. Do not report A4 as run or validated. O1 and C2 remain OPEN; no ORM/query change follows automatically. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside separately approved narrow slices.


## LOG-884 — A4 first runtime attempt and harness-only correction (2026-12-08)

The first owner-authorized A4 run, [48061551859](https://github.com/reza-7367/LOGISTICS/actions/runs/48061551859), ran on main commit `707f6bdf6abb34e7785e5fc1da5791f12378159b`. Both variants stopped before Checkout reached the intended COMMIT wait because Django test-client `force_login` required the `django_session` table, which is intentionally absent from the pinned 47-migration disposable schema. Both cases are INCONCLUSIVE; no lock-order observation was made. A secondary aggregate-reporting `None` dereference also surfaced.

The narrow correction on `cloud/log-884-a4-harness-session-fix` uses signed-cookie sessions for synthetic test-client login/cart state and makes nullable `user_probe` reads safe in per-case acceptance and aggregate reporting. It leaves the migration manifest/hash and all application code unchanged. This correction does not change any binding lock-order or physical-design decision. After review and merge, one manual A4 rerun on main is required; the connected GitHub integration cannot dispatch workflows. O1/C2 remain OPEN / EVIDENCE-FIRST. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices.


## LOG-885 — A4 cart-session persistence correction (2026-12-08)

The second A4 run is [GitHub Actions run 48117888919](https://github.com/reza-7367/LOGISTICS/actions/runs/48117888919), on merge commit `39a43c464f48bdb2bb8137d16bd66bb3e574c32c`. LOG-884's signed-cookie session change removed the missing-`django_session` exception: both test-client requests authenticated far enough to issue a User lookup. However, each request returned HTTP 302 to `/`, and the only captured request SQL was the authenticated User fetch. In `orders.views.order_create`, the first branch redirects to the store list when `len(Cart(request)) == 0`; therefore the synthetic cart was not present in the request session. Django's signed-cookie SessionStore does not persist post-login session mutations through the test client's `session.save()` in the way this harness assumed. Both cases remained `INCONCLUSIVE_CHECKOUT_REQUEST_NOT_SUCCESSFUL`, `wait_observed=false`, `user_probe=null`. No Checkout COMMIT wait, User/Store ordering observation, or deadlock conclusion exists.

The LOG-885 harness-only correction changes the temporary session engine to Django's cache backend, using the settings module's default process-local LocMemCache. This retains the exact pinned 47-migration schema and avoids creating `django_session`. It also adds a mandatory pre-request round-trip assertion: after force_login and cart insertion, a fresh `client.session` read must equal the exact expected cart; otherwise the harness fails at setup with an explicit diagnostic before starting the Checkout observation. No application model, view, ORM, migration, production setting, or schema is changed.

**Evidence boundary:** run 48117888919 confirms that the session-table setup error is gone, but it is still FAILED / INCONCLUSIVE. Its HTTP 302 behavior is consistent with the empty-cart guard and does not qualify as evidence for either lock order. O1/C2 remain OPEN / EVIDENCE-FIRST. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside separately approved narrow slices. After review and merge, one new manual A4 run is needed to evaluate the round-trip assertion and, only if it passes, the two bounded Checkout observations.


## LOG-892 — A4 repeat-run evidence confirmation (2026-12-09)

Manual A4 run [48275789724](https://github.com/reza-7367/LOGISTICS/actions/runs/48275789724) succeeded on `main` commit `fc10b192d019d0f79208cede3e01a558df86856c`. Both real Checkout variants (with and without saved-address insertion) were observed at COMMIT waiting behind exactly the Store holder; independent buyer-User `FOR UPDATE NOWAIT` probes returned SQLSTATE `55P03` in both cases. Both Checkout requests committed after Store release with expected row counts. The independently downloaded artifact ZIP digest matched GitHub's digest and all seven internal SHA-256 entries passed. The run used PostgreSQL 18.6/PostGIS 3.6.4/Django 6.1.3 and the A4-specific 51-migration manifest SHA `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.

This independently repeats the LOG-887 A4 result; it does not broaden C2 beyond the exact two variants/fixture/schema/plan and does not prove a reciprocal deadlock or `40P01`. The no-address variant shows that the optional UserAddress insert is not necessary for the observed conflicting User lock; the common deferred Order.user→User FK remains the common candidate source. A4/A5 continue to support the bounded cross-workflow candidate documented in LOG-888. O1 broader writer inventory remains OPEN; C3/C4 remain separate. Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. No application/ORM/schema/production change or Full Suite was performed. Full audit: [LOG-892_A4_REPEAT_RUN_AUDIT.md](LOG-892_A4_REPEAT_RUN_AUDIT.md).


## LOG-893 — bounded reciprocal deadlock proof and observer false negative (2026-12-09)

Run [48280684066](https://github.com/reza-7367/LOGISTICS/actions/runs/48280684066) independently proves a PostgreSQL deadlock for the exact controlled real Checkout/Store-review interleaving. PostgreSQL's server log records process 183 waiting for Review transaction 877 while process 185 waits for Checkout transaction 876; PostgreSQL reports `deadlock detected`, and the Checkout worker receives `40P01`. The executed Review SQL hash exactly matches A5. The run used the job-local PostgreSQL 18.6/PostGIS 3.6.4 disposable database with the pinned 51-migration A4 schema.

The Workflow is marked FAILED and its JSON report says INCONCLUSIVE because the harness predicate required `FOR UPDATE` in the `pg_stat_activity.query` field. That field was truncated at 1,023 characters before the clause. This is a demonstrated observer false negative, not an absence of the deadlock. Both workers completed, residual experiment backends were empty and cleanup passed; artifact ZIP digest and all seven payload checksums verified.

A harness-only correction removes reliance on the truncated SQL tail and keeps exact PID/blocker/application-name identification plus complete worker-side A5 SQL hash validation. It is prepared on `cloud/log-893-log889-query-truncation-fix`. The exact controlled deadlock is **PROVEN**; the structured protocol remains **INCOMPLETE pending corrected rerun**. Natural production timing, universal lock ordering, Physical Design Freeze and global implementation authorization are not established. O1 remains OPEN; C3/C4 remain separate. No application/ORM/schema/production change or Full Suite. Full audit: [LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md](LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md).


## LOG-894 — LOG-889 controlled reciprocal deadlock accepted (2026-12-09)

The corrected manual LOG-889 workflow [48301763215](https://github.com/reza-7367/LOGISTICS/actions/runs/48301763215) passed on `main` commit `0d4403ba4449d4039e6dbaea9ee2039449b3a408`. Independent artifact verification confirms GitHub digest / ZIP SHA-256 `a981a95f0b5341f61b7398a8f223152ba8975c476a54c9a5dc804770cebe9c6b` and all seven internal checksums. Structured report: `protocol_completed=true`, `deadlock_proven=true`, `DEADLOCK_REPRODUCED`.

The exact bounded schedule recorded Review waiting on Checkout's User transaction and Checkout waiting at COMMIT on Review; both NOWAIT probes returned `55P03`; PostgreSQL logged the reciprocal deadlock and Review received `40P01`. The full Review SQL hash matches A5. Cleanup passed with zero residual experiment backends. LOG-889 is **CLOSED / PASS for the exact controlled protocol and fixture**.

**Qualification limit:** the harness deliberately stages the actual deferred User FK check IMMEDIATE then DEFERRED immediately before VendorOrder insertion, earlier than natural COMMIT timing; A4 separately observed the natural Checkout COMMIT wait prefix. This does not prove that ordinary production traffic naturally realizes the exact interleaving. O1 remains OPEN; C3/C4 remain separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. No application/ORM/model/migration/production change or Full Suite is authorized by this result. See [LOG-894_LOG889_CORRECTED_RECIPROCAL_DEADLOCK_RUN_AUDIT.md](LOG-894_LOG889_CORRECTED_RECIPROCAL_DEADLOCK_RUN_AUDIT.md).


## LOG-895 — Expanded O1 writer inventory (2026-12-09)

**Binding disposition:** O1 remains **OPEN / EVIDENCE-FIRST**. LOG-889 remains accepted only for its exact controlled Checkout/Review interleaving. Source review adds `add_store_member` and `reactivate_store_member` as conditional Store→User `FOR UPDATE` candidates and preserves S10/P1 return-inspection lock-order discrepancy. `transfer_store_ownership` uses `FOR NO KEY UPDATE` and is not the same FK `KEY SHARE` conflict edge. No remediation is approved. No ORM, schema, migration, SQL, test, workflow or production action is authorized by this source audit. C3/C4 remain separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. Full audit: [LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md](LOG-895_EXPANDED_O1_STORE_USER_AND_ORDER_WRITER_INVENTORY.md).


## LOG-897 Run #1 — harness failure disposition (2026-12-09)

Run [48350453240](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240) is **FAILED / NO LOCK EXPERIMENT CONCLUSION**. Setup, baseline guard, Python compilation, disposable PostgreSQL preflight and 51 pinned migrations passed. Both real Checkout requests returned HTTP 200 with no payment redirect, so neither deferred User FK staging nor either member service was reached; there is no reciprocal wait graph, NOWAIT probe or `40P01` evidence. The Return Inspection SQL audit failed because Django `select_for_update()` SQL compilation was outside `transaction.atomic()`. The artifact and all internal checksums were verified; both reports show no residual experiment backends, but their cleanup flags remain false because the harness did not record worker-finished flags on this exception path. See [LOG-897_RUN1_FAILURE_AUDIT.md](LOG-897_RUN1_FAILURE_AUDIT.md). A harness-only correction is merged via [PR #29](https://github.com/reza-7367/LOGISTICS/pull/29); no application/schema remediation is implied and no rerun is authorized by this audit.


## LOG-897 — bounded membership deadlock evidence (Run #2, 2026-12-09)

Accepted evidence: [LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md](LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md), run `48401582088`. The real `add_store_member` and `reactivate_store_member` paths each produced a PostgreSQL-confirmed reciprocal deadlock (`40P01`) with real Checkout under the exact controlled deferred-User-FK staging schedule. These are separate proofs and do not establish spontaneous production timing or frequency. The return-inspection SQL/EXPLAIN query audit passed, but no runtime lock footprint or reciprocal cycle was tested. No remediation or implementation authorization follows. O1 remains PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze NO; Global Implementation Authorization NO-GO.

## LOG-898 / LOG-899 — Return Inspection evidence disposition (2026-12-10)

The owner manually ran LOG-898 workflow [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) on `main` commit `8428b0827084fef029c25faeb10b72857d8b3d1f`. The job passed on disposable PostgreSQL 18.6/PostGIS 3.6.4 with the pinned A4 51-migration schema. Artifact `16337035793` ZIP SHA-256 `fd09e9cf49aaae4f7579a34fd5f4abbea1166fb696f75f5eb50a9d8c6ac2967c` and all six internal checksums were verified. The actual Inspection service held Receipt, Store, VendorOrder and Authorization; parent Order remained acquirable. The real Order-first receipt writer then waited on the inspection-held VendorOrder while holding Order; Inspection had no blocker. Both services completed and cleanup passed. This is **ONE_WAY_SERIALIZATION_OBSERVED**, not a deadlock proof; no `40P01` or reciprocal wait graph was reported.

LOG-899's read-only source audit reviewed the complete Inspection transaction and competing Store/Orders writers. No source-supported reverse Order-lock request exists in the Inspection path after its joined lock query: membership authorization is read-only, inspection-row checks do not lock Order, and the final insert references Receipt and actor User. Other parent-first writers can be blocked at VendorOrder, but the reviewed Inspection path does not then request their Order lock. This narrows the S10/P1 hypothesis for the exact inspected pair; it does not certify joined-row acquisition order, arbitrary direct-SQL/admin writers, all production interleavings or global safety.

**Binding disposition:** LOG-898 is CLOSED / PASS for exact lock footprint and one-way schedule. S10/P1 remains OPEN as a lock-scope/order and business-invariant question, not a proven deadlock. Do not add an Order lock, change the query to `of=("self",)`, or change FK/schema behavior from this evidence alone. Next gate: owner review of whether inspection must serialize with Order state transitions, plus separate C3/C4/admin/cascade qualification. O1 remains PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. No code, ORM, model, migration, SQL, test, workflow, schema, trigger or production-setting change was made in LOG-899. Full source audit: [LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md](LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md).


## LOG-900 — C3/C4 deletion and cascade source audit (2026-12-12)

Read-only source review and E1/E0 catalog reconciliation found that StoreAdmin and UserAdmin retain Django Collector deletion behavior. For C3, StoreMembership.store is Django CASCADE while the actual E1 database FK is deferred NO ACTION; Collector SQL ordering and its lock sequence are not known. Store deletion is only a valid candidate fixture when the collector preview has empty protected/perms_needed and the deletion set contains only expected cascade rows. For C4, User→Vendor is Django CASCADE, Store→Vendor is PROTECT, and E0/E1 establish the deferred Vendor→User and Store→Vendor FK metadata. The proposed Vendor-row/User-row cycle remains unobserved; a valid target must own no Store, have no Membership, Order or any other PROTECT-dependent business history, and the admin collector set must be exact.

**Decision:** keep C3 and C4 OPEN / TWO-CONNECTION CANDIDATES. Prepare C3/S.2 first because its fixture is narrower; prepare C4/S.3 only after C3 is classified. No SQL, Django command, test, workflow, database, model, migration, admin or production change was made or executed. Do not change on_delete or lock behavior from catalog/source evidence alone. C2 remains EVIDENCE-FIRST; O1 runtime lock-order question remains separately gated; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**. Full audit: [LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md](LOG-900_C3_C4_DELETION_CASCADE_SOURCE_AUDIT.md).


## HISTORICAL — LOG-901 C3/S.2 Store deletion runtime proposal before first dispatch (2026-12-12)

At this historical pre-dispatch point, the owner had approved one run and the manual-only workflow/harness were ready. The later four execution records and current correction branch supersede that status. Full proposal and implementation record: [LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md](LOG-901_C3_S2_STORE_DELETE_MEMBERSHIP_RUNTIME_PROPOSAL.md).


## HISTORICAL — LOG-901 C3/S.2 initial approval and dispatch state (2026-12-12)

This is the original pre-dispatch snapshot. It was superseded by the four owner-approved runs documented below and the latest harness-correction status at the top of this decision log.


## LOG-901-D2 — Bootstrap correction and dispatch gate (2026-12-12)

**Decision:** Treat Run #2 as a harness bootstrap failure, not a C3 result. The run passed the disposable PostgreSQL preflight and all 51 pinned A4 migrations, but the LOG-901 script called `django.setup()` before adding the repository root to `sys.path`; it also lacked `import sys`. No fixture or concurrency schedule ran, so no deadlock/no-deadlock conclusion is admissible.

**Approved work in current continuation:** prepare a harness-only correction and documentation update. The correction moves root-path setup before Django initialization, imports `sys`, and adds a harness-native bootstrap smoke command wired before database preflight/migration. It must not alter application code, schema, migrations or schedule.

**Authorization boundary:** the explicit authorization for Run #2 has been consumed. No third dispatch, tests, SQL, Django DB commands or database writes are authorized without a fresh explicit owner decision. C3 remains OPEN / UNCLASSIFIED; C4/S.3 remains deferred.

Evidence: [Run #2](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066), [LOG-901_RUN2_FAILURE_AUDIT.md](LOG-901_RUN2_FAILURE_AUDIT.md).

## LOG-901 — Run #3 disposition and authorization boundary (2026-12-12)

Run [48973166179](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179) is classified **INCONCLUSIVE / FAILED BEFORE CONCURRENCY**. The pinned schema and fixture/Collector preflight succeeded, but Django's Admin test client attempted database-backed session access to the absent `django_session` table before the StoreAdmin Collector issued the expected Membership DELETE. No service worker, wait graph, reciprocal wait or PostgreSQL `40P01` was observed. The evidence and limits are recorded in [LOG-901_RUN3_FAILURE_AUDIT.md](LOG-901_RUN3_FAILURE_AUDIT.md).

A signed-cookie session backend scoped only to the disposable test client is the proposed harness-only correction. It does not alter production settings, application code, models, migrations, schema, or the experiment schedule. The correction branch has not been tested or dispatched. The owner authorization for three attempts is exhausted; a fourth dispatch/retry requires a new explicit decision. C3 remains OPEN / NOT CLASSIFIED; C4/S.3 deferred; O1 PARTIALLY MAPPED / OPEN; Physical Design Freeze = NO; Global Implementation Authorization = NO-GO.


## LOG-902-D1 — C3/S.2 Store-first deletion remediation design (2026-12-12)

**Evidence:** LOG-901 Run #5 [49018745720](https://github.com/reza-7367/LOGISTICS/actions/runs/49018745720) proved a reciprocal lock cycle between the real StoreAdmin Collector deletion and real `add_store_member` service. Admin deleted OWNER Membership before requesting the Store row; membership service held Store and waited for OWNER Membership. PostgreSQL emitted `40P01` and logged both backend PIDs.

**Source finding:** membership services consistently begin with `_lock_store()` (`SELECT ... FOR UPDATE`) and then lock the active OWNER Membership. `StoreAdmin` currently has no `delete_model` or `delete_queryset` override; Collector can therefore delete Membership before the Store lock is acquired.

**Design decision proposed (not yet implementation-approved):** prefer one shared transaction-aware Store deletion service. Single and bulk Admin callbacks delegate to it. It locks Store row(s) first using the same `FOR UPDATE` protocol; bulk IDs are locked in ascending PK order before a single Collector deletion. This makes both lock-winner cases serialize Store-first. Admin-only overrides are a narrower fallback but risk future callers bypassing the protocol. Advisory locks and schema/trigger changes are not justified.

**Boundaries:** LOG-902 changed documentation only. No app code, tests, Django commands, SQL, migrations, schema, triggers, production settings or workflow runs. The design requires a further source-wide deletion-callsite inventory and separate owner approval before implementation; any runtime validation also requires explicit approval. C3/S.2 DEADLOCK PROVEN for exact Run #5 schedule; C4/S.3 DEFERRED; O1 PARTIALLY MAPPED / OPEN; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-903-D1 — Store deletion call-site and cascade boundary (2026-12-12)

**Finding:** StoreAdmin's default single and bulk Collector paths are the only explicit in-repository Store deletion entry points found in the reviewed application source. No direct Store instance/queryset deletion or Store deletion service was found in the inspected modules. Keep the LOG-902 shared Store-first service as the proposed Admin adapter target; future supported callers must use it. It does not guard raw SQL or arbitrary direct ORM deletion.

**Safety qualification:** `VendorOrder.store` is CASCADE. Store deletion can therefore collect VendorOrder and cascading order-item/status-log rows. PROTECT dependencies, including fulfillment authorization and Store operational evidence, block some deletion sets, but cannot be treated as a blanket order-history retention guarantee. The exact Admin Collector preview and all collected model counts/PKs must remain a business-data gate. Whether Store deletion is forbidden whenever VendorOrder history exists is not decided by this audit.

Evidence: [LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md](LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md). No code or runtime validation. C3 proven for exact Run #5 schedule; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-904-D1 — Store order-history retention policy (2026-12-13)

**Decision: ACCEPTED BY OWNER.**

A Store with at least one `VendorOrder` row must not be physically deleted, regardless of VendorOrder status, payment state, or age. The Store may be deactivated or retired instead; all VendorOrder, OrderItem, status-log, fulfillment-authorization, and related operational history must remain.

Enforcement must cover StoreAdmin single and bulk deletion and run inside the Store-first transaction before Collector execution. Bulk deletion must not partially delete a Store with history. For Stores without VendorOrder history, existing Collector and PROTECT semantics remain mandatory.

**Concurrency requirement:** `orders/views.py:159-207` creates VendorOrder in an atomic block without an explicit Store row lock in that code path. Before implementation, prove that the Store FK's database locking serializes checkout insertion against Store deletion under the deployed PostgreSQL isolation/transaction behavior, or add a compatible Store-first lock to checkout. A standalone `exists()` check is not sufficient unless its race safety is proven.

The policy is approved; implementation, schema changes, and runtime validation are not. Whether deactivation uses existing `is_active=False` or needs a distinct retirement state/timestamp remains open.

Evidence/design: [LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md](LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md) and [LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md](LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md). C3 remains proven for exact Run #5 schedule; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-905-D1 — Proposed Store lifecycle representation and concurrency design (2026-12-13)

**Status: DESIGN RECOMMENDATION — PENDING OWNER ACCEPTANCE. Not a binding implementation decision.**

Following accepted LOG-904-D1, source review finds that `Store.is_active` currently represents admin approval/publication and is consumed by public discovery and cart validation; `Store.is_open` separately controls order intake. Existing Store membership management deliberately does not require public approval. Repurposing `is_active=False` as retirement would conflate distinct states.

**Recommendation:** retain `is_active` as admin approval/publication and introduce a separate lifecycle status with `ACTIVE`, `SUSPENDED` and `RETIRED`; add auditable retirement metadata. Keep `is_open` and weekly hours as separate order-intake controls. A suspended/retired Store should not accept new orders or appear in public discovery, but existing authorized management and processing of already-created VendorOrders should remain available. Existing `is_active=False` rows must not be automatically classified as retired.

**Deletion recommendation:** shared Store-first transaction for Admin single/bulk paths; any VendorOrder blocks physical deletion; bulk selection is all-or-nothing; normal Collector/PROTECT behavior remains for Stores without VendorOrder history.

**Checkout concurrency recommendation:** Checkout locks all included Stores in ascending PK order before any UserAddress/Order/VendorOrder write, using the same `FOR UPDATE` protocol as Store membership services. Effective deployed PostgreSQL isolation and FK/transaction semantics must be established before relying on a history existence query; a transaction-wide stale snapshot is a known design risk.

Full design: [LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md](LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md).

This recommendation does not authorize app code, model/schema/migration changes, tests, SQL, Django commands, workflows or runtime experiments. Implementation and validation require separate explicit authorization. LOG-904-D1 remains the only accepted policy decision in this slice.


## LOG-906-D1 — Separate Store lifecycle status accepted (2026-12-13)

**Status: ACCEPTED OWNER DECISION.** The owner accepted the LOG-905 recommendation to keep `Store.is_active` exclusively for admin approval/publication and add a distinct Store lifecycle status with exactly three values: `ACTIVE`, `SUSPENDED`, and `RETIRED`. The existing `is_open` field remains the separate manual order-intake switch; weekly hours remain independent availability controls.

Consequences recorded:
- Do not interpret or backfill legacy `is_active=False` rows as retired; lifecycle backfill must preserve the distinction between unapproved and retired Stores.
- New-order/public-discovery eligibility must include lifecycle ACTIVE in addition to the existing approval/open/hours/product checks.
- Suspension/retirement must not delete existing VendorOrders or remove authorized management/history access.
- The RETIRED reactivation policy and exact retirement audit metadata (timestamp/actor/reason vs immutable event history) remain open design details; this approval does not decide them.
- LOG-904-D1 remains binding: any Store with at least one VendorOrder cannot be physically deleted. The LOG-905 Store-first concurrency and all-or-nothing bulk-delete design remains subject to implementation review and isolation qualification.

This is a lifecycle-model decision only. It does **not** authorize model/code changes, migrations, tests, SQL, Django commands, workflow dispatch or runtime validation. Each implementation/runtime slice remains separately gated. See [LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md](LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md).


## LOG-907 — Accepted retirement reactivation and lifecycle audit design (2026-12-13)

**Accepted owner decision LOG-907-D1:**

1. **Controlled reactivation:** `RETIRED` is terminal for ordinary lifecycle operations. It may return to `ACTIVE` only through a separately authorized, privileged operation that requires a non-empty reason and records the actor and transition. No ordinary edit, routine un-suspension, or generic status update may reactivate a retired Store. The transition must be explicit and auditable; it must not rewrite or erase prior retirement events.
2. **Independent lifecycle history:** use a dedicated `StoreLifecycleEvent` model as the design direction. Each transition records at least previous status, new status, timestamp, acting user/reference, and reason. The current `Store.lifecycle_status` remains the authoritative current state; the event stream is the historical audit record. Normal application paths must not offer update/delete operations for recorded events; corrections, if ever needed, should be represented by a new compensating event rather than rewriting history.

The event model's exact schema, actor-reference deletion behavior, retention when a Store with no VendorOrders is physically deleted, database-level immutability/permissions, and Admin/API authorization surfaces remain design details for a later review. Do not assume application-level append-only behavior alone is tamper-proof against database operators.

This decision does not change LOG-904-D1: a Store with any VendorOrder cannot be physically deleted. It also does not authorize implementation, model changes, migrations, tests, SQL, Django commands, workflow dispatch or runtime validation. Remaining LOG-905 gates include the all-or-nothing bulk-delete UX and qualification of effective PostgreSQL isolation, database routing, FK semantics and all VendorOrder writers. C3/S.2 remains proven only for the exact LOG-901 Run #5 interleaving; C4/S.3 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-908 — Source-audit observations (2026-12-13; not a new owner decision)

The bounded static audit found Checkout's `order_create` in `orders/views.py` as the only explicit VendorOrder creation path in the reviewed application modules. It currently writes optional UserAddress and parent Order before VendorOrder and does not lock Store first. `FreshMarket/settings.py` contains no explicit transaction-isolation override, router, or `ATOMIC_REQUESTS`; this does not establish deployed PostgreSQL isolation. These are source findings, not owner-approved implementation choices. LOG-904-D1 and LOG-906-D1/LOG-907-D1 remain binding; no implementation/runtime authorization is implied. Full record: `LOG-908_VENDORORDER_CREATION_AND_POSTGRES_TRANSACTION_SETTINGS_AUDIT.md`.


## LOG-909 — Design observations (2026-12-13; no new owner decision)

Source review found that `StoreLifecycleEvent` and `Store.lifecycle_status` are not yet implemented, and StoreAdmin still uses default single/bulk deletion paths. Existing `StoreOrderReadiness` guards are incomplete for bulk ORM operations and should not be copied unchanged. LOG-909 recommends owner review of Store event retention via nullable SET_NULL Store FK plus immutable identity snapshot; actor deletion semantics and Django 6.1.3 Admin rejection UX remain open. This is a recommendation, not an accepted decision. LOG-904-D1 and LOG-907-D1 remain binding; no implementation/runtime authorization is implied.


## LOG-910-D1 — Accepted lifecycle-event retention semantics (2026-12-13)

Owner accepted a nullable `StoreLifecycleEvent.store` FK with `on_delete=SET_NULL`, plus immutable Store identity snapshot data preserving at least the historical Store PK, so lifecycle events survive permitted physical deletion of a Store with no VendorOrder history. Additional snapshot fields remain to be finalized. This does not weaken LOG-904-D1: any Store with any VendorOrder remains ineligible for physical deletion. See `LOG-910_ACCEPT_STORE_LIFECYCLE_EVENT_RETENTION.md`.

Actor FK/identity retention and complete append-only enforcement remain open. This is a documentation/design decision only; no code, migration, tests, SQL, Django commands, database or workflow execution is authorized. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-911 — Actor retention and append-only controls (2026-12-13; proposal only)

Following accepted LOG-910 Store-event retention semantics, LOG-911 proposes (not yet owner-accepted) a nullable `StoreLifecycleEvent.actor` FK with `on_delete=SET_NULL`, plus immutable event-time actor PK and username/display-label snapshots. Account deletion should not be blocked by lifecycle history; avoid retaining email or unrelated profile data. The label is personal data and requires a documented purpose/access/retention policy.

The proposal makes the lifecycle transition service the only supported event-insert path; ordinary Admin/API/app paths must not edit/delete events, and ordinary `bulk_create` must not bypass transition validation. ORM protections must cover instance save/delete, queryset update/delete and bulk_update. Critical compatibility point: the accepted Store FK SET_NULL (and proposed actor FK SET_NULL) necessarily nulls a live FK, so blanket update guards/triggers would break retention. Permit only the narrowly qualified FK-to-NULL referential transition while keeping event facts and snapshots immutable. Prefer distinct runtime and migration/table-owner DB roles where feasible; qualify PostgreSQL trigger/privilege behavior rather than claiming absolute immutability.

Owner decision remains required. See [LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md](LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md). No code, tests, SQL, Django commands, database connection, workflow or runtime experiment was performed. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-911-D1 — Accepted actor retention and append-only controls (2026-12-13)

Owner accepted the LOG-911 recommendations:

1. `StoreLifecycleEvent.actor` is nullable with `on_delete=SET_NULL`; account deletion is not blocked by lifecycle history and must not delete the event.
2. Preserve the actor's historical primary-key value and username/stable display label captured at event time. Do not retain email, phone, address, authentication identifiers or unrelated profile data. The display label is retained personal data and its purpose, access controls, retention and privacy/deletion handling must be documented.
3. The lifecycle transition service is the only supported application path for event insertion. Ordinary app/Admin/API paths cannot edit or delete existing events; ordinary `bulk_create` cannot bypass transition validation. Corrections require a new attributable event/compensating record.
4. Append-only protections must cover instance save/delete, queryset update/delete, bulk_update/bulk_create, Admin and API paths.
5. The accepted Store and actor SET_NULL relationships require a narrowly scoped FK-to-NULL referential action. Only those live FK values may be nulled; immutable event facts and identity snapshots must not change. No broad FK-update exception.
6. Prefer separate runtime and migration/table-owner DB roles where feasible. Qualify PostgreSQL permissions, triggers, FK actions and Django Collector behavior together; do not claim absolute immutability against database owners/superusers or privileged operators.

LOG-911-D1 is a design decision only. It does not authorize implementation, model/code changes, migrations, tests, SQL, Django commands, DB connections, workflow dispatch or runtime validation. LOG-910 Store retention and LOG-904-D1 VendorOrder retention remain binding. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**. Full design: [LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md](LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md).


## LOG-912 — Detailed StoreLifecycleEvent final model/enforcement design (2026-12-13; recommendation, not owner decision)

LOG-912 consolidates LOG-904-D1 through LOG-911-D1 into a detailed target model. Proposed fields: nullable Store FK SET_NULL; immutable Store PK/name/slug snapshots; previous/new lifecycle status; nullable actor FK SET_NULL; immutable actor PK and privacy-safe event-time display label; required reason; immutable creation timestamp. Store and actor snapshot PKs are stored as strings to preserve historical identity independently of live FK deletion. Store history index: (store_pk_snapshot, id).

Repository-specific privacy constraint: accounts.User uses mobile as USERNAME_FIELD and its username compatibility property and __str__ expose mobile. Never snapshot username, mobile, email or str(actor). Snapshot non-empty full name; otherwise neutral “کاربر”; retain actor PK separately.

The service derives previous_status while holding the Store row lock, validates the transition/permission/reason, updates Store.lifecycle_status and inserts the event atomically. RETIRED→ACTIVE remains exceptional only. Ordinary event instance save/delete, queryset update/delete/bulk_update, bulk_create, Admin and API mutation paths are prohibited.

Critical technical qualification: Django on_delete=SET_NULL is normally implemented by the Django deletion Collector issuing UPDATE, not necessarily by a PostgreSQL-native FK action. Only store_id/actor_id non-NULL-to-NULL changes may be permitted; event facts/snapshots remain immutable. Same-role column grants/triggers cannot prove the FK-null UPDATE was Collector-originated. Direct INSERT permission likewise cannot prove Python-service origin; a stored-procedure-only insertion boundary is a possible stronger design and remains undecided.

StoreAdmin single/bulk paths use a shared Store-first service. Bulk is all-or-nothing if any selected Store has any VendorOrder. Exact Django 6.1.3 Admin response behavior and deployed PostgreSQL isolation/transaction semantics remain open qualification gates. Full details: [LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md](LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md).

This is not a new owner decision and does not authorize implementation, model changes, migrations, tests, SQL, Django commands, database connections, workflow dispatch or runtime validation. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-913 — PostgreSQL event security-boundary resolution (2026-12-13; recommendation pending owner acceptance)

LOG-913 recommends two explicit trade-offs for `StoreLifecycleEvent`:

1. Keep the lifecycle transition service as the only supported application insertion path. Use a non-owner runtime DB role with SELECT/INSERT but no table UPDATE/DELETE. Do not add a SECURITY DEFINER-only insertion API in this phase: the shared backend DB credential cannot independently authenticate the human actor, so the function would add privileged SQL complexity without replacing application authorization. Explicit residual: compromise of the runtime credential can issue direct INSERT.
2. Accept only non-NULL→NULL updates to live `store_id` and `actor_id`, using column-level UPDATE grants plus a trigger that rejects changes to all event facts/snapshots and rejects FK reassignment to a non-NULL value. Explicit residual: PostgreSQL cannot prove that a same-role FK nulling came from Django Collector; premature nulling remains technically possible, while immutable snapshots preserve historical identity.

This recommendation keeps Django Collector behavior and accepted SET_NULL retention semantics. Stronger database-function deletion or native FK action would require separate migration/privilege design and runtime qualification. Owner acceptance remains required; no new binding policy is created by LOG-913. Full analysis: [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md).

Documentation only. No application code, models, migrations, tests, SQL, Django commands, database connections or workflow dispatch. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**.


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

## LOG-915-D1 — Implementation slice initiated (2026-12-13)

Owner authorized implementation and the defined PostgreSQL validation scope for Store lifecycle, event retention/integrity, Store-first Checkout, and all-or-nothing Store deletion. This does not authorize production database access, production role changes, deployment, or release. Runtime role provisioning remains a reviewed deployment operation. The accepted LOG-904 through LOG-913 design decisions remain in force.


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


## LOG-918 — Implementation disposition (2026-12-13; no new architecture decision)

- The previously approved bounded test design is implemented in PR [#61](https://github.com/reza-7367/LOGISTICS/pull/61), merged as `99f56d23152a82189f56d431551e2521f3ceb5c7`.
- Four real-path concurrency tests and a dedicated manual-only, six-label PostgreSQL workflow are now present. This records implementation state only; it does not change the Store lifecycle, lock-order or ownership decisions.
- No runtime evidence has been produced: no tests, SQL, Django commands, DB connections, migrations or workflow dispatch occurred during implementation.
- Before execution, obtain explicit owner approval for the exact workflow input `test_scope=log-918-four-real-path-races`. Expected qualification is READ COMMITTED for the four real paths; the existing REPEATABLE READ regression remains helper-level only.
- Implementation details and limits: [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md). Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved slices.


### LOG-918 runtime qualification update — run 49125694733
- Two Store/Admin READ COMMITTED real-path interleavings now have runtime evidence: both passed with the expected PostgreSQL blocker PID and final invariants.
- The two Order-first authorization interleavings did not reach lock observation; both errored because the TransactionTestCase class lacked make_order(). No conclusion is made for those two paths.
- PR #63 restored the local fixture helper and merged as 92ae5641a22556d688f0033ba326fba44fe6fd1f. Runtime revalidation requires a new explicit owner approval. This update does not change architecture or global authorization decisions.


## LOG-918 — runtime qualification complete for bounded six-test scope (2026-12-13)

- Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282) passed all six exact allowlisted tests on main commit `531f60a6975c94f998af719732231470085db459` with disposable PostgreSQL 18.6/PostGIS.
- Four real-path races (Checkout/StoreAdmin in both lock orders; Checkout/Order-first authorization in both lock orders) all passed with distinct backend PIDs, READ COMMITTED isolation, expected `pg_blocking_pids()` blocker and `Lock/transactionid` wait evidence. No deadlock occurred.
- Both existing Store lifecycle regressions passed, including the helper-level REPEATABLE READ case. The latter does not extend REPEATABLE READ qualification to the four real paths.
- Artifact ID `16681910768`, ZIP SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`; consolidated evidence is complete and contains four PASS records.
- Bounded LOG-918 runtime qualification is complete. This is not a global lock-graph proof or production qualification; Physical Design Freeze remains NO and Global Implementation Authorization remains NO-GO outside separately approved slices.


## LOG-921 — second runtime result and harness correction

- [Run 49233228242](https://github.com/reza-7367/LOGISTICS/actions/runs/49233228242): real race test PASS; negative-control test FAIL at accounts/tests_log921.py:559; focused command exit code 1.
- PostgreSQL logged a real reciprocal two-backend deadlock, SQLSTATE 40P01 (PID 146 ownership transfer; PID 145 UserAdmin Collector). C4/S.3 remains proven for the exact controlled READ COMMITTED schedule.
- Artifact ID 16726003608, SHA-256 b21c9b2693495410c32afd121f6f2c9669b130b1ed88aaefa985645103ebf047; only one of two expected records, so evidence validation is incomplete.
- PR [#69](https://github.com/reza-7367/LOGISTICS/pull/69) merged as 6a91ac7aa7ba331fb7e7d2744f94cfda2960a7a6; it corrects the test-only negative-control assertion. Await a new exact-scope owner approval before manual rerun.


## LOG-922 — Logistics-first project scope decision (2026-12-14)

**Owner decision:** The LOGISTICS project is focused on delivering the logistics domain and its end-to-end operational flow. Structural redesign or remediation of the PinMarket Accounts and Stores domains is deferred to their future, separately scoped work.

- Treat Accounts and Stores as existing external/domain contracts for LOGISTICS. Read-only inspection and narrowly bounded integration work remain permitted where required to validate Logistics behavior.
- Do not expand LOGISTICS work into redesigning Accounts or Stores internals, their user lifecycle, store ownership lifecycle, or their general-purpose concurrency behavior.
- Preserve LOG-921 C4/S.3 as a proven, bounded PostgreSQL deadlock finding for the tested UserAdmin deletion versus ownership-transfer schedule. Defer its remediation to future Accounts/Stores work; it is not a Logistics implementation task unless a concrete direct Logistics blocker is demonstrated.
- This scope boundary does not exempt Logistics-owned transactions from lock-order, consistency, or concurrency analysis. If a cross-domain interaction directly blocks a Logistics flow, document the minimum reproducible dependency and propose a bounded integration-level response without broad Accounts/Stores redesign.
- This decision changes project priority and scope only. It does not declare Accounts/Stores risk fixed, does not alter application behavior, and does not grant test, SQL, database, workflow-dispatch, production, or deployment authorization.

**Priority order:** (1) establish the end-to-end order-to-delivery path; (2) close Recovery, Pickup/Custody and DeliveryProof integrity gaps; (3) complete Geo/tracking integration; (4) implement returns and operational exceptions; (5) qualify staging, deployment and a controlled pilot.


## LOG-939 / PO-1 — Store eligibility admission policy (2026-12-19)

**Owner-approved Logistics decision.** Mission Planning accepts Store eligibility only when the Store-owned closed typed contract returns its one explicit positive result, semantically meaning that the Store is currently eligible to serve the planned Mission. The exact enum/code is not invented here; the authoritative source contract remains an integration prerequisite.

Every ordinary non-positive result—including ineligible, unknown Store, missing/invalid/duplicate/out-of-scope result—is a normal non-audited admission conflict (409). Logistics must not infer eligibility from Store internals or combine `is_active`, `lifecycle_status`, membership, hours, or other Store-owned facts.

Store eligibility and LOG-929 readiness are independent predicates; both must be positive (`StoreEligible` AND `ReadinessOutcome == READY`). Source unavailable or unclassified errors abort/roll back the entire WP-D outer transaction, write no audit record/evidence, and map to InfrastructureFailure/503; they must not be translated into a business rejection. Eligibility is a point-in-time observation, not a continuing guarantee; downstream Pickup/Handover checks remain.

LOG-941-D1 resolves the persistence question: the positive Store eligibility observation is stored once on `MissionPlanningRecord`, not duplicated in `MissionPlanningEvidence`. D-8 remains unchanged. See [LOG-941](LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md). This decision does not change Stores, Orders, Accounts, D-1..D-18, AR-1..AR-3, the LOG-929 readiness contract, transaction boundaries, or implementation authorization. Full decision: [LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md](LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md).


## PO-2 — VendorOrder operational-state admission policy (owner-approved, 2026-12-19)

**PO-2 is RESOLVED / OWNER-APPROVED as a Logistics policy only.** Mission Planning accepts only `processing`, and only when the consumed Orders contract guarantees that it means the Store has accepted the order and preparation has begun, before dispatch. `pending`, `shipped`, `completed`, `cancelled`, and ordinary unknown/missing/invalid/non-positive results are non-audited admission conflicts (409).

The state name alone is not sufficient. If the Orders contract cannot guarantee the required semantics, Logistics must fail closed; it must not infer acceptance from timestamps, labels, or Orders internals. The required typed VendorOrder operational-state source must be read-only, non-locking, same-connection/same-isolation and satisfy AR-2. The existing locking fulfillment authorization port is not a substitute and must not be called after phase B locks.

Source unavailable or unclassified errors abort the complete WP-D outer transaction, write no audit, and map to 503. This is a point-in-time observation; Pickup/Handover controls remain independent. No Orders work or implementation authorization is implied.

Authoritative policy: [LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md](LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md). PO-2 policy is closed; the exact Orders-owned source contract and non-locking port remain external integration prerequisites.
