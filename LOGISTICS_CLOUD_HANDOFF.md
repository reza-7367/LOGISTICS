## LOG-933 — WP-C decisions D-12 (U-8 resolved) and D-13 (shared snapshot serialization) recorded (2026-12-16)

Base `main` @ `21639532c9af5cc1eb19498c79735c6480d897f9` (PR #81 merged). Authoritative documents: `LOG-931_WP_C_PHYSICAL_DESIGN.md` (§6.5, §10.1, §13, §11 items 12–13) and `LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md` (§9.1, §14.4). **Documentation only; these are design decisions, not implementation status.**

- **D-12 (owner-approved 2026-12-16) — U-8 RESOLVED:** the WP-C orchestration transaction uses PostgreSQL `READ COMMITTED`, limited to that transaction (global Django `DATABASES` and other modules unchanged); the level is set at transaction start before the first query; WP-C owns the transaction start and **fails closed** if nested in another transaction or if the level cannot be set first; the exact mechanism is for the WP-C implementation design (no code now). It does **not** guarantee stable Store readiness (the Read Port is non-locking); Offer-time (O-12) and Pickup/Handover controls remain required. The Read Port contract stays read-only, non-locking, transaction-free (U-9 preserved) and gives no isolation guarantee for standalone use; called from WP-C it follows the caller's isolation.
- **D-13 (owner-approved 2026-12-16) — shared SI-2 serialization:** one internal shared snapshot canonical-serialization implementation (proposed `logistics/shipments/snapshot_serialization.py`), used by `logistics/shipments/services.py` and by WP-C SI-2; internal, not public API; semantics unchanged (JSON-object validation, `ensure_ascii=False`, `sort_keys=True`, compact separators, `allow_nan=False`, UTF-8); SHA-256 over the same bytes; failure code `SHIPMENT_SNAPSHOT_HASH_MISMATCH`; SI-3 unchanged; no copied serializer in WP-C. **Current code fact:** `_canonical_snapshot` (and `_assert_json_value`) are still private in `logistics/shipments/services.py`; the shared module does not exist.
- **Reconciliation:** D-7 serialization wording and every "U-8 open" statement are historical/superseded; no conflict with D-1..D-11; Stores, Orders and Accounts ownership unchanged; `LOGISTICS_ARCHITECTURE.md` unchanged (no conflict found); implementation percentage **not** increased.
- **Unchanged boundaries:** LOG-931 and the Read Port remain design proposals, **not implemented**. Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; **WP-C implementation not authorized**; WP-D/WP-E not started. No code, migration 0016, SQL, settings change, test, CI, workflow, Django command or deployment.

- **Directives for future execution prompts:** any WP-C implementation prompt must (a) specify how the transaction sets `READ COMMITTED` before its first query and fails closed when nested, without touching `DATABASES`; (b) require a single shared serialization module with characterization tests proving byte-identical behaviour before moving `_canonical_snapshot`; (c) address that Django `TestCase` wraps tests in a transaction (use a suitable non-wrapping class for D-12 behaviour); (d) not start before a separate WP-C authorization.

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

## LOG-929 WP-B — Cloud handoff: Read Port contract decisions recorded (2026-12-15)

Canonical record: LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md §14.4–§14.5.

**Approved decisions (architecture review):** U-1 `AUTHORIZATION_NOT_ACTIVE` preserved (Orders owns the Authorization lifecycle; Stores only inspects its active state). U-2 `READY` means only that the latest committed Stores readiness assertion is READY and the Authorization is active; it does not imply Store active status, payment completion, current VendorOrder validity or courier responsibility, and Pickup/Handover stays an independent final gate. U-3 no per-request revision-gap detection; the unique (authorization, revision) constraint plus latest-revision lookup suffice, and sequential revision generation is application behaviour, not a database-enforced guarantee. U-4 maximum batch 100. U-5 module `stores/readiness_read_port.py`. U-6 `recorded_at` kept as audit/evidence metadata. U-7 scalar references must be canonical positive decimal strings, otherwise rejected. U-9 read-only, non-locking, no own transaction or savepoint, no outer transaction required. **Clarifications:** `NOT_RECORDED` has `revision=None`, `recorded_at=None` and `store_ref` only after identity validation; `ReadinessSourceUnavailable` is an infrastructure failure and is never converted to `NOT_READY`. **Open:** U-8 isolation-level decision (no stronger consistency is claimed than the implementation or database guarantees). **Deferred requirement (WP-D):** before Mission creation, Store active status (Stores) and current VendorOrder operational status (Orders) must each be validated independently through their owning domains; the Read Port's READY is not widened to cover them. Implementation status: **nothing is implemented**; no code, migration, SQL, test, CI, workflow or deployment was run. WP-C, WP-D, WP-E, O-09 and O-12 are not started; `LOGISTICS_ARCHITECTURE.md` is unchanged. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

**Cloud must not implement the Read Port** or start WP-C, WP-D or WP-E without an explicit work-package authorization.

---

## LOG-929 WP-B — Cloud handoff after the Read Port contract design (2026-12-15)

**Historical status note (reconciled 2026-12-15):** the entry below is the initial proposal. Its wording that the contract, U-1..U-9 or the open questions await architecture review is historical; the section above (and §14.4 of the design) is the current authority.

Base: `main` at 63ea99c2e9fd063b2b21954026dadd4a1db64ad1 (merge of PR #77). Canonical design: LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md.

Documentation-only contract **proposal** for the Stores-owned readiness Read Port (LOG-928 decisions O-01 and O-05), awaiting architecture review; **not implemented**. Proposed shape: a read-only, non-locking, batch-capable (bounded) function keyed by the stable authorization UUID; the caller also passes its Shipment's expected VendorOrder, Store and generation so exact-generation validation is a Stores-side check; frozen typed results returned in input order with outcomes READY, NOT_READY, NOT_RECORDED, UNKNOWN_AUTHORIZATION, IDENTITY_MISMATCH and AUTHORIZATION_NOT_ACTIVE; latest revision wins (a later NOT_READY supersedes an earlier READY); three fail-closed exception classes (invalid input, inconsistent Stores data, unavailable source), and only READY admits. The port takes no row locks, writes nothing, opens no transaction or savepoint and needs no surrounding transaction, so by source inference it adds no lock-graph edge and is safe after the Shipment locks; any locking variant is forbidden without a new lock-graph review. The result is a point-in-time input, not a guarantee against later change. Source findings: `StoreOrderReadiness` is append-only with a unique (authorization, revision) constraint and a latest-revision index; the writer serializes revisions under the authorization lock; the handover path already defines latest-is-authoritative; Logistics has no readiness consumer today. Nine open questions (U-1..U-9) are listed for the architect. No Python, model, migration, SQL, Django command, test, CI or workflow was changed or run; WP-C, WP-D and WP-E are not started; O-09 and O-12 are not designed here; `LOGISTICS_ARCHITECTURE.md` is unchanged. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

**Cloud must not implement the port** or start WP-C, WP-D or WP-E until the architect has reviewed the contract and authorized a specific work package.

---

## LOG-928 WP-A — Cloud handoff after decisions (2026-12-15)

Canonical record: LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md §8.4.

**DECIDED:** O-01 Stores-owned Read Port for readiness (Logistics does not own readiness data); O-03 lock the Operations Membership (A0-M) with A0-U and re-check authority inside the transaction; O-05 stable authorization UUID as identity reference; O-07 unknown request fields rejected; O-11 Candidate Listing protected by `DISPATCH_MANAGE`. **DECIDED — design remaining:** O-02 independent append-only Planning Record (actor, Store, per-Shipment readiness evidence; schema/migration in WP-C); O-04 default 20 Shipments per Mission enforced in the service layer, configurable and documented (WP-D); O-06 errors 400/409/503 with stable codes (catalog in WP-E); O-08 target actor-scoped idempotency, current global key unchanged until a compatibility/migration review (WP-C/D); O-10 ambiguous data rejected and recorded for operational review with no auto-correction (recording mechanism in WP-C). **DEFERRED:** O-09 operator Mission cancellation, a separate capability, not authorized. **REQUIREMENT RECORDED — design pending:** O-12 current Stores readiness must also be checked before Offer issuance; this needs its own package (Stores contract, lock order, provider interplay) and will change `issue_mission_offer`, an exception to the earlier "Offer path unchanged" constraint.

Effects: the LOG-846 crosswalk row for `MISSION_PLAN_CREATE` becomes `A0-U → A0-M → B → C1` and `LOGISTICS_ARCHITECTURE.md` remains unchanged until the WP-D design stage, where the effect of the lock-order change must be reviewed and reconciled; no earlier approved decision is otherwise reversed. Sequence: WP-A (this record) → WP-B Read Port contract → WP-C Planning Record and migration → WP-D orchestration service, lock order and focused tests → WP-E API, Candidate Listing and focused tests; each needs its own review and authorization. Nothing is implemented; no code, migration, SQL, test, CI, workflow or production action was performed. This supersedes the earlier "no decision approved" wording of the first LOG-928 entry. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

**Cloud next:** do not start WP-B..WP-E or the separate packages without an explicit work-package authorization.

---

## LOG-928 — Cloud handoff: Mission creation entry-point design (2026-12-15)

**Historical status note (reconciled 2026-12-15, WP-A):** this is the initial design-stage entry. Wording below that treats the proposals or the O-01..O-12 questions as awaiting architect approval is historical; the LOG-928 WP-A section above (and §8.4 of the design) is the current authority. WP-A was documentation only; nothing is implemented.

**Baseline:** main HEAD 6e06576bb9e7d85adbc79f9153896b9284ecf52b. Canonical design: LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md.

Design-only proposal for the operator-triggered V1 Mission creation entry point (P0 items 1 and 3 of LOG-926), built on the existing `create_mission_with_manifest`, Offer/Acceptance and Outbox/Inbox/consumer paths. Source findings: Mission creation has no production caller or route; the service enforces neither a single Store nor Stores readiness (a Shipment alone is not readiness); its Shipment lock query is unordered; `Mission` has no actor attribution; an Outbox one-shot command exists (scheduling external); Pickup already reads Stores handover evidence directly. Proposals P-01..P-09 (single-Store, Stores-READY-gated, first-leg-only, operator HTTP action, non-locking Inbox/readiness reads after the ascending-PK Shipment lock, no eligibility call, no Outbox/worker coupling) and open questions O-01..O-12 await architect approval; nothing is implemented, no code, schema, migration, SQL, test, CI or workflow was run, and the Eligibility provider remains fail-closed. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved bounded slices.

**Historical (answers since recorded in WP-A):** Cloud must not start API or service implementation until the architect has answered the §8 questions and approved a bounded work package — the questions are answered, but no work package beyond WP-A is authorized; the first implementation packages (readiness access, planning-record schema) also need their own approvals. No workflow, test, Django command, SQL, migration or production action was performed.

---

## LOG-926 — Active Cloud handoff: repository-wide Logistics status and next work (2026-12-15)

**Baseline:** main HEAD 61f0507f4504a7e62f4fc749844b6ddac0be17a6. Canonical audit: LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md.

**Project stage:** Logistics core implemented; the end-to-end operational vertical slice is incomplete. Do not restart architecture or PS-01. Keep work Logistics-first and use Orders, Stores, Accounts and Geo only through their source-owned contracts; no broad upstream-domain redesign.

**Implemented:** Orders fulfillment integration, immutable Shipment resolution, Mission/Manifest, Eligibility validation, Offer/Assignment, Pickup/Custody, bilateral Courier handoff, bounded closure/recovery and Operations membership.

**Next P0 sequence:** (1) map operational callers and choose the minimal approved orchestration/activation path; (2) establish and configure authoritative fail-closed Courier eligibility; (3) define the secure caller/API surface for existing services; (4) resolve all P0 source/authority dependencies in `LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md`; (5) only after those dependencies and a separately reviewed design are approved, implement recipient DeliveryProof and the exact-generation Orders completion guard; (6) qualify one complete VendorOrder-generation-to-delivery vertical slice.

**After the vertical slice:** returns/return Custody and exception handling; Logistics-owned delivery quote migration; Facility/FacilityHold; Courier Finance earning/ledger/withdrawal request. Automated payout stays disabled/deferred. GPS/road ETA and Store-nominated Courier remain feature-gated; Support stays deferred.

**Restrictions:** all 18 current workflows are manual-dispatch only; follow AGENTS.md and obtain exact-scope owner approval before any test/CI execution. No workflow dispatch, test, Django command, SQL, DB connection, migration, provider call, production or deployment was performed for LOG-926. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside approved bounded slices.


**Handoff precedence:** this LOG-926 section is the sole active Cloud handoff. All older LOG-925/924/923 and earlier work-package sections below are historical records; their "next task" instructions have been completed or superseded unless explicitly restated here.


---

## LOG-925 — historical focused DeliveryProof source/authority preflight (completed; superseded by LOG-926)

**Baseline:** main `61f0507f4504a7e62f4fc749844b6ddac0be17a6` (LOG-924 merge). Canonical report: `LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md`.

**Result:** current Orders source supplies recipient name/contact/destination in an immutable VendorOrder-generation snapshot; Logistics persists it on Shipment. Current Courier Custody holder is derived from root ShipmentCustody or latest completed bilateral CourierCustodyTransfer. Existing logical policy remains LOG-784/787: one FINAL_DELIVERY challenge per Shipment/purpose, guest Recipient supported, explicit delegate grant required, OTP alone insufficient, authenticated physical Courier must match current Custody holder.

**Blocking source gaps:** Accounts has no verified-phone claim or OTP; no DelegateGrant model/service/source exists; no shared Notification app/provider or external owner route is evidenced; no Logistics DeliveryProof; no proof acknowledgement or `shipped → completed` guard in Orders. Parent aggregation also remains unqualified. Provider candidates from prior LOG-786 research are not selected or contracted.

**Disposition:** this was the focused source/authority preflight and it is complete. Its P0 dependencies remain prerequisites before any future DeliveryProof design or implementation. LOG-926 is the repository-wide Logistics status audit, not that design package. Do not treat this historical handoff as the active task. No tests, commands, SQL, DB, migrations, Actions, provider calls or external outreach were performed. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside approved slices.

---

## LOG-924 — historical Cloud handoff: end-to-end acceptance map (completed; superseded by LOG-926)

**Baseline:** LOG-923 was merged as `ad449beecb403e0573cf86a64122d58227e9d8b7`. Acceptance map artifact: `LOG-924_END_TO_END_LOGISTICS_ACCEPTANCE_MAP.md`.

**Current deliverable:** documentation-only stage/owner/evidence matrix for one exact VendorOrder fulfillment generation and Shipment. It distinguishes Assignment, Custody and final delivery; defines idempotency, single-holder, parent-order aggregation, UNKNOWN/replay and cross-domain ownership invariants; lists negative/recovery cases and caller/provider gaps.

**Current source-derived gap:** no Logistics final DeliveryProof model/service/route and no Orders `shipped → completed` proof guard were found by LOG-923. This acceptance map does not prove implementation or runtime behavior.

**Outcome:** the proposed read-only source/authority preflight was completed as LOG-925. The resulting source/owner matrix and unresolved prerequisites are retained in `LOG-925_DELIVERYPROOF_SOURCE_AND_AUTHORITY_PREFLIGHT.md`. This historical section no longer assigns the active task.

**Restrictions:** no tests, Django commands, SQL, database connections, workflow dispatches, production or deployment operations without separate exact-scope owner approval. Implementation requires a later explicit bounded-scope approval after the source/authority preflight and design review. Keep Accounts and Stores as existing contracts; no broad redesign. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside approved slices.

---

## LOG-923 — historical Cloud handoff: read-only end-to-end Logistics audit (completed; superseded by LOG-924/925/926)

**Owner-approved scope:** Logistics-first. Accounts and Stores remain existing contracts; no broad redesign of those domains. This task is a read-only audit of the canonical customer-order-to-delivery path.

**Baseline:** `main` commit `323dfa7ce88df1924060820095ad8ef01cb3b815`.

**Result:** source code contains Orders authorization/Outbox-Inbox integration, immutable Shipment resolution, Mission/Manifest, fail-closed eligibility, Offer/Assignment, Pickup/Custody, Courier-to-Courier handoff and bounded revocation recovery. The chain is not end-to-end complete: final DeliveryProof and the Orders completion guard are missing from reviewed source; GPS/tracking, full Logistics return transport and deployment/pilot remain open. The offer view requires `LOGISTICS_COURIER_ELIGIBILITY_PROVIDER`, not configured in tracked settings. Logistics URLconf currently exposes only offer list/create and acceptance. Checkout still calls Stores-owned `compute_delivery`, contrary to the approved Logistics-owned quote boundary.

**Next action:** maintain the canonical flow/acceptance map and propose a narrow DeliveryProof + Orders completion-guard design, including recipient authority, recognized Custody holder, immutable evidence, idempotency, UNKNOWN/replay behavior and cross-domain owner prerequisites. Do not implement or test until a separate exact-scope slice is approved.

**Restrictions:** no tests, Django commands, SQL, database connections, migrations, workflow dispatches, production or deployment operations without separate exact-scope owner approval. Do not repeat completed lock/deadlock audits absent a direct Logistics blocker. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside approved narrow slices.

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

**LATEST LOG-921 IMPLEMENTATION CHECKPOINT — 2026-12-13:** Following the owner's approval, the focused C4/S.3 harness is implemented on branch `cloud/log-921-c4-user-delete-ownership-transfer`. `accounts/tests_log921.py` adds exactly two cases: the registered `accounts.admin.UserAdmin` delete-confirmation POST racing the real `stores.services.transfer_store_ownership()`, and a transfer-first negative control proving the target Vendor is protected by `Store.vendor=PROTECT`. The race uses a disposable-database-only `AFTER DELETE` trigger to pause after the Vendor tuple has been deleted but remains uncommitted, a third observer connection holding an advisory gate, then captures both reciprocal `pg_blocking_pids()` edges, `pg_locks`, actual Collector SQL order, transfer SQL, final state and worker cleanup. The manual-only workflow `.github/workflows/log-921-c4-user-delete-ownership-transfer.yml` accepts only `log-921-c4-user-delete-ownership-transfer`, is main-only, pins the audited source-file blob manifest, provisions disposable PostgreSQL 18/PostGIS, collects verbose server deadlock logs and uploads structured evidence. **Implementation only:** no tests, Django commands, SQL, database connections, migrations or Actions dispatches were run. PR [#66](https://github.com/reza-7367/LOGISTICS/pull/66) is merged to `main` at `4e84fa4d6a7f7fd0bf8851783a1ed1dee65f4c64`. C4/S.3 remains RUNTIME OPEN until the exact manual run is separately approved and produces validated evidence; this implementation approval does not authorize dispatch. C2 and O1/global writer inventory remain open; Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-921](LOG-921_C4_S3_USER_DELETE_OWNERSHIP_TRANSFER_SOURCE_AUDIT_AND_RUNTIME_PROPOSAL.md).

**LATEST LOG-920 POST-REMEDIATION RUNTIME QUALIFICATION — 2026-12-13:** Manual workflow run [49146338690](https://github.com/reza-7367/LOGISTICS/actions/runs/49146338690) completed successfully on `main` commit `6d1e6d988ee3119e8e23c1618433fea875d6ee4d` (workflow_dispatch; exact scope `log-920-two-real-membership-admin-races`). Job `membership-admin-lock-graph` succeeded. Both exact real-path tests passed (2/2; exit code 0) on disposable PostgreSQL 18.6/PostGIS. Structured evidence contains exactly two PASS records, `evidence_complete=true`, no validation errors, and all artifact SHA-256 checks passed. Case A (membership service gets Store first): Admin deletion waited on the membership worker's Store lock (exact blocker PID 162); membership committed before deletion; Admin then deleted the Store. Case B (Admin gets Store first): membership worker waited on Admin's Store lock (exact blocker PID 166); after Admin deletion committed, membership returned the expected `Store.DoesNotExist`. Both schedules captured the intermediate OWNER-row barrier wait, distinct backend PIDs, READ COMMITTED on all three connections, PostgreSQL Lock/transactionid wait evidence, no SQLSTATE/40P01, all final invariants true, and worker connections closed. Artifact ID `16689378931`; ZIP SHA-256 `89d6324374955698b4b284e54fc123e46549ca313c079d8563855ed4fb33c470`. **Disposition:** C3/S.2 is runtime-qualified and CLOSED for these two named READ COMMITTED schedules only. This does not prove global absence of Store deadlocks, qualify REPEATABLE READ for this pair, or close C4/S.3, O1/global writer inventory, Physical Design Freeze, deployment/production-role qualification or Global Implementation Authorization. PostgreSQL emitted a non-fatal GDAL 3.8.4 security warning (3.9+ recommended); all workflow steps and evidence validation passed.

**LATEST LOG-920 POST-MERGE HANDOFF — 2026-12-13:** PR [#65](https://github.com/reza-7367/LOGISTICS/pull/65) merged into `main` at `82529f037617fe2fc9844449b60ef0e540e34272`. Main now contains `stores/tests_log920.py` / `StoreMembershipAdminDeleteRaceTests` and [.github/workflows/log-920-membership-admin-lock-graph.yml](.github/workflows/log-920-membership-admin-lock-graph.yml). Exact workflow input: `log-920-two-real-membership-admin-races`. It runs only the two real-path READ COMMITTED schedules on disposable PostgreSQL 18/PostGIS and validates structured blocker/wait/invariant evidence. No tests or workflow were run. **Do not dispatch without separate explicit owner approval for this exact scope.** C3 remains runtime-unqualified until the run passes.

**LATEST LOG-920 IMPLEMENTATION HANDOFF — 2026-12-13:** Owner approved implementation of two C3/S.2 post-remediation real-path race tests plus a manual-only workflow. Current branch: `cloud/log-920-c3-membership-admin-races`, based on `b336b8b15d62f6f2f97bbaeaaa00cd470710bbcc`. Added `stores/tests_log920.py` / `StoreMembershipAdminDeleteRaceTests` and `.github/workflows/log-920-membership-admin-lock-graph.yml`. Both tests invoke real `add_store_member()` and registered `StoreAdmin.delete_model()`, with independent PostgreSQL worker connections, a third OWNER-membership row-lock scheduler, exact blocker PID/SQL-target checks, READ COMMITTED capture and final state assertions. Workflow has only `workflow_dispatch` and exact input `log-920-two-real-membership-admin-races`; it uses disposable PostgreSQL 18/PostGIS and uploads structured evidence. No tests, Django commands, SQL, database connections or workflow dispatches were run. **Do not dispatch yet:** implementation is pending review/merge, and a separate explicit owner approval is required for the exact manual run. C3 remains runtime-unqualified until evidence passes.

**LATEST LOG-920 C3/S.2 HANDOFF — 2026-12-13:** Current main `89aaff22cf630fd87c8a71be438c4f2c6c77efd7` already contains the LOG-915 Store-first deletion implementation. `StoreAdmin.delete_model` and `delete_queryset` both delegate to `stores.lifecycle.delete_stores`; that service locks selected Stores in ascending PK order before the VendorOrder-history guard and Collector. `add_store_member` locks Store before OWNER membership, so the former inverse prefix is source-corrected. Do not treat LOG-901 Run #5 as post-fix evidence; it proves the pre-fix cycle. LOG-915's historical lifecycle run covers helper-level order-writer/delete races, and LOG-918 covers Checkout/delete, not real `add_store_member` vs StoreAdmin deletion. C3-specific post-fix runtime qualification remains OPEN. LOG-920 records the two exact proposed schedules and acceptance requirements. No code/tests/SQL/Django commands/DB connections/workflows were run for this audit. Next step requires explicit owner approval for implementing the two real-path tests and manual-only workflow; a separate exact approval is required before dispatch.

**LATEST LOG-918 RUNTIME CONFIRMATION — 2026-12-13:** A second exact-scope run, [49137105791](https://github.com/reza-7367/LOGISTICS/actions/runs/49137105791), passed all six allowlisted tests on `main` commit `dbb401d14c89117346c5121128a0546fd059b910` using disposable PostgreSQL 18/PostGIS. All four structured real-path records were PASS: distinct backend PIDs, READ COMMITTED, exact expected blocker observed via `pg_blocking_pids()`, Lock/transactionid wait, and final invariants; no 40P01. This independently reconfirms LOG-918's bounded four real-path interleavings. Artifact 16686216111 (ZIP SHA-256 `e7b3d1e23cf0cbc576a3029270620a1a194b0617598693ac8bde7e96f476c3fe`). Real-path REPEATABLE READ, full Admin HTTP UI, production configuration/roles and global lock graph remain out of scope. See [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md).

**LATEST LOG-919 CHECKPOINT — 2026-12-13:** LOG-918 is now CLOSED for its exact four real-path READ COMMITTED Checkout interleavings and two named lifecycle regressions. Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282), tested commit `531f60a6975c94f998af719732231470085db459`, passed all six tests; all four structured race records passed with distinct backend PIDs, expected `pg_blocking_pids()` blockers and final invariants. Two Checkout/StoreAdmin deletion races and two Checkout/fulfillment-authorization races showed expected one-way serialization; no deadlock occurred in these four tested cases. This does not qualify real-path REPEATABLE READ, full Admin HTTP confirmation UI, production or the global lock graph. LOG-919 reconciles prior exact-scope proofs: Checkout/Review (LOG-889/896), Checkout/add/reactivate membership (LOG-897), and real StoreAdmin Collector/add_store_member (C3/S.2, LOG-901 Run #5) each have a separate controlled PostgreSQL `40P01` deadlock proof. Return Inspection/receipt remains one-way serialization for its tested pair (LOG-898/899); LOG-916's Order/VendorOrder source finding remains bounded. C3/S.2 now requires remediation design; C4/S.3 remains deferred; O1/global writer inventory remains open. No tests or workflows were run for LOG-919. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-919](LOG-919_POST_LOG918_LOCK_GRAPH_EVIDENCE_RECONCILIATION.md).

**LATEST LOG-918 CHECKPOINT — 2026-12-13:** A focused manual-only PostgreSQL proposal is prepared for four real-path serialization cases: real Checkout vs StoreAdmin deletion in both lock orders, and real Checkout vs the existing Order-first fulfillment authorization service in both lock orders. Exact proposed labels are `orders.tests.CheckoutStoreLockGraphConcurrencyTests` plus the two directly related `StoreOrderDeleteRaceTests` regression labels (six cases total). The tests must prove the intended blocker with `pg_blocking_pids`, distinct backend PIDs, transaction isolation and final invariants. READ COMMITTED is the only proposed real-path qualification; existing REPEATABLE READ coverage remains helper-level only. Test code and dedicated manual-only workflow are not implemented; no tests/workflows were run or dispatched. Explicit approval for the exact run is still required under `AGENTS.md` / LOG-857. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md`.

**PREVIOUS LOG-917 CHECKPOINT — 2026-12-13:** Policy reconciliation found that `.github/workflows/log-915-store-lifecycle-postgres-tests.yml` had automatic `push` and `pull_request` triggers, contrary to `AGENTS.md` / LOG-857 manual-only CI policy. Historical run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) succeeded on commit `6105e7590b9cdb974afafad48d4d52e6f119bdd7` but was triggered by `pull_request`. Its exact scope included Django checks, migration drift, disposable PostgreSQL migrations/runtime-role grant-template validation, `stores.tests_lifecycle`, and `stores.tests orders.tests`. The lifecycle suite's Store/delete race tests qualify the helper-level writer/delete interleaving and stale `REPEATABLE READ` row-version failure, not an end-to-end real Checkout wait graph or production configuration. This PR removes automatic triggers and retains only `workflow_dispatch`; no workflow was dispatched or rerun. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md`.

**PREVIOUS LOG-916 CHECKPOINT — 2026-12-13:** Read-only source audit on post-LOG-915 main `b3bbf9a73cf67423351bffa275512c19b65513f8` reviewed Checkout, payment/cancellation, VendorOrder status, fulfillment authorization, Store readiness/receipt/handover, lifecycle transition and StoreAdmin deletion paths. No new Order/VendorOrder/Store deadlock is proven by source: Checkout locks Store(s) then creates new Order/VendorOrder rows, while inspected order-first services lock existing Order→VendorOrder→Store rows; the apparent order inversion lacks a shared existing Order/VendorOrder edge. Store deletion and Checkout serialize on Store and the deletion guard rejects Stores with any VendorOrder. This is bounded source reasoning, not a runtime wait-graph proof or exhaustive writer inventory. Post-merge Checkout/delete and Store/User runtime qualification remains open; no tests/workflows were run. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md`.

**HISTORICAL LOG-914 BASELINE — superseded by LOG-915 and LOG-916:** Static qualification against pinned Django 6.1.3 confirms `on_delete=SET_NULL` schedules a Collector SQL UPDATE before parent deletion, inside the Collector's same-alias atomic transaction; Collector obtains related rows through the model `_base_manager` and uses its `QuerySet.update()` path. Therefore the event row trigger must inspect every UPDATE, and a guarded default manager must not break Collector's base-manager path. Current settings default missing `DB_USER` to `postgres`; production runtime identity must be explicit/fail-closed. StoreLifecycleEvent/lifecycle fields are not implemented; StoreAdmin still has default delete paths and checkout lacks Store-first locking. Static/doc-only audit; no code, tests, SQL, migrations, DB connections, catalog queries, Django commands, workflows or runtime experiments. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md`.


> **LATEST LOG-901 HANDOFF — RUN #4 + HARNESS CORRECTION (2026-12-12):** [Run 48978921912](https://github.com/reza-7367/LOGISTICS/actions/runs/48978921912) passed baseline/bootstrap, disposable PostgreSQL preflight, all 51 pinned A4 migrations and Collector preflight, then failed before Collector deletion because the disposable schema lacked `django_admin_log`. No membership worker, wait graph or 40P01 was reached; Run #4 did not exercise the old DELETE observer. Artifact [16618926635](https://github.com/reza-7367/LOGISTICS/actions/runs/48978921912/artifacts/16618926635), ZIP SHA-256 `ea7ecf258d5c298c71d1fff0dc2af6f3dac890d19bc34eb10634b13f1e070e6b`; all nine checksums verified. Harness-only correction is merged via [PR #38](https://github.com/reza-7367/LOGISTICS/pull/38), commit `68d4ca753d87c9cb081e7ee96a8259da942e78ca`: guarded `admin.0001_initial` adds only `django_admin_log` after exact A4/51 history; observer matches the target table, requires one affected row, verifies the exact OWNER row is absent and checks the outer atomic transaction remains open. No tests, Django commands, SQL or workflow were run while preparing. Full correction record: `LOG-901_RUN4_HARNESS_CORRECTION.md`; failure audit: `LOG-901_RUN4_FAILURE_AUDIT.md`. Fourth-run approval consumed; a fifth attempt requires fresh explicit approval. C3 OPEN / NOT CLASSIFIED; C4/S.3 deferred; Physical Design Freeze = NO; Global Implementation Authorization = NO-GO.

**Canonical repository:** reza-7367/LOGISTICS (reza-bagheri66/LOGISTICS is historical provenance only)  
**Canonical branch:** main  
**Scope:** Logistics only, with read-only inspection of shared-domain source where needed to understand ownership and lock interactions.  
**Latest verified main HEAD at LOG-880 documentation start:** `0a9adcc2978a71993b2546222d8fb5b064f2b993` (LOG-870 / PR #5 merge commit, 2026-12-06). PR #5 is merged. C1 narrow production edit and E0/C1 validation preparation are in main; post-merge runs: C1 passed for its exact schedule (run `47668831836`); E0 failed in its report step (run `47668662236`) and is not validated. Latest verified main HEAD at the time of those runs: `c0b777504e5d8af1902d67ad365c1fbdb96a0d7c`. At every new task start, record actual main HEAD; do not assume this remains current.

## 1. Mission

Act as the implementation engineer under the repository owner's decisions and the architecture/Work Package plan. Do not redesign approved boundaries, reopen closed decisions, infer external contracts, or claim capabilities are complete without acceptance evidence.

The active checkpoint is LOG-870. The owner-authorized narrow C1 edit, focused positive regression/classifier and exact-scope E0 capture/guard have been merged in PR #5 at `392ca9679dadb7e3886d7124aa1c830dcb6037e5`. (Superseded by section 14: both workflows were later dispatched once each.) E0 and C1 runtime workflows had not run at the time of the merge. The next bounded task was to dispatch each manual workflow exactly once and inspect its logs/artifacts. Do not run Full Suite or unrelated CI; the current ChatGPT GitHub connector does not expose `workflow_dispatch`, so Cloud must perform those dispatches.

## 2. Required reading order

Read these files in order before inspecting code:

1. LOGISTICS_DOCUMENT_INDEX.md — complete root-only documentation inventory, authority hierarchy and supporting-specification map.
2. AGENTS.md — repository scope, owner-controlled test policy and reporting rules.
3. README-LOGISTICS.md — product scope and current entry point.
4. LOGISTICS_DECISION_LOG.md — especially the Current Decision Disposition Register and owner-approved architecture boundary addenda.
5. LOGISTICS_ROADMAP.md — especially section 4.1 Work Package Matrix and WP-01.
6. LOGISTICS_ARCHITECTURE.md — ownership, lifecycle, privacy and source-conformance matrices.
7. LOGISTICS_DATA_MODEL.md — logical entities and invariants.
8. LOGISTICS_INTEGRATION_CONTRACTS.md — cross-domain contracts and source ownership.
9. LOGISTICS_PROJECT_STRUCTURE.md — one-app package boundary and current-vs-target package mapping.
10. LOGISTICS_IMPLEMENTATION_STATUS.md — current source, evidence, gaps and readiness boundaries.
11. LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md — completed PostgreSQL catalog and Orders SQL evidence.

Supporting architecture, source-audit, lifecycle, Courier Finance, destination/privacy and proof documents are maintained as top-level files and indexed in `LOGISTICS_DOCUMENT_INDEX.md`. Follow only the supporting documents referenced by the canonical section under review; do not search for a second Logistics architecture tree or treat historical session snapshots as current execution instructions.

If two documents appear inconsistent, prefer the latest explicit owner decision and the Current Decision Disposition Register. Preserve older entries as historical evidence; do not treat an older interim status as current when a later decision/evidence entry supersedes it.

## 3. Repository and scope constraints

- Work only in reza-7367/LOGISTICS. Do not switch to pinmarket-product/Catalog or another repository.
- Logistics is one Django app and a modular monolith. Internal capabilities are packages inside logistics/, not separate Django apps.
- Orders owns Order, VendorOrder, commercial status, Fulfillment Authorization and its Outbox.
- Stores owns Store, Product/stock, readiness, Store Courier nomination, Store handover, return receipt and inspection.
- Accounts owns base User identity and login.
- Geo owns shared spatial/geographic primitives and facts.
- Logistics owns Shipment, Mission/Manifest, Offer, Assignment, Pickup/Custody/Handoff, logistics recovery/operations and the internal Courier capabilities.
- PinMarket shared Notification owns channels/providers/receipts/retries. Do not add a Logistics-local sender.
- V1 last-mile operations are PinMarket-managed Couriers, not a separate third-party Carrier domain by default.
- Support belongs inside Logistics, but OP-31 Support workflow implementation is deferred.
- Logistics owns delivery-fee calculation/quote; PinMarket Checkout/Orders collects it. The current Stores/Orders implementation is a documented migration gap, not an accepted ownership alternative.
- Turn-by-turn navigation is delegated to external map applications. Do not build a custom road-routing engine, route optimizer, route matrix or road ETA.
- Do not pre-create empty packages. Add an internal package only when an authorized implementation slice needs it.

## 4. Binding owner decisions and non-negotiable invariants

- Pre-acceptance destination projection: only trusted city/neighborhood/street/alley components when present in a source-owned structured snapshot; otherwise expose no preview. Never parse free text, reverse-geocode, or expose building/unit/floor/access instructions, recipient PII or exact coordinates before acceptance.
- After acceptance, exact destination access remains scoped to the accepted active Assignment and authorized Courier.
- DeliveryProof follows LOG-784: one purpose-bound challenge per Shipment; guest Recipient is supported; delegate requires an explicit verifiable grant; OTP alone is insufficient; the authenticated physical Courier must match the recognized Custody holder.
- Orders shipped-to-completed must not be accepted without the matching recipient-bound DeliveryProof. This guard is currently missing; do not claim completion.
- LOG-843: Accounts User deactivation atomically suspends retained Logistics Membership. User reactivation alone must not restore Logistics authority; explicit platform-superuser Membership reactivation is required. Current code does not implement this lifecycle.
- OP-18 policy is approved, but its Case/Resolution/private-evidence/access-audit/retention/command implementation is not. Current MediaAsset is not a suitable Custody evidence service.
- Store readiness, nomination, handover, receipt/inspection and stock assertions remain Stores-owned. Do not duplicate or mutate them from Logistics.
- Shipment is an immutable source-generation obligation and has no standalone status enum in current source. Do not invent a parallel Shipment state machine.
- A Store handover, Courier arrival, Courier receipt, Custody, Mission closure, GPS location or OTP success alone is not final delivery proof.

## 5. Current verified work — do not repeat

- WP-01 (LOG-857 read-only lock graph) and the WP-01A corrections are delivered and architect-reviewed; reconciled findings are in the LOG-858 sections of the Architecture and Implementation Status. P1/P2/P2b/P3/P4/P5 remain hypotheses.
- LOG-867 proves C1 deadlock only for its exact tested registration/transfer schedule (run 47629454612; SQLSTATE 40P01); no production lock change was included.
- LOG-868 documentation reconciliation was merged by PR #3; merge commit 2a88229eef4485c8d54d090f71aadddb8aecdfca.
- LOG-869 owner-approved C1 design documentation was merged by PR #4; merge commit 837fcf14a9a2ec4dc59501d0292daef4de6c71a9.
- LOG-869's narrow `FOR NO KEY UPDATE` design for the target User lock in `transfer_store_ownership` is Product Owner-approved; implementation and validation are not authorized.
- LOG-858 approved dispositions (T12, T13 direction, Handoff replay, REVIEW_REQUIRED) are in the Decision Log; none is implemented.
- LOG-855 full-manifest Shipment-first locking is implemented, merged and CI-qualified. Preserve the existing full-manifest locking and already-locked closure helper.
- LOG-856 Orders CANCELLED/SHIPPED lock-target hardening is merged and regression-qualified on its exact tested revision.
- Local PostgreSQL 18.6/PostGIS 3.6.2 catalog capture and exact Orders SQL/lock-target qualification are complete for the inspected development database/source revision.
- Do not repeat the completed catalog capture or Orders CANCELLED/SHIPPED SQL compilation absent contradictory evidence.
- The last historical successful CI runs do not establish that the current main HEAD was tested. Always record the exact tested commit and run ID.

## 6. Current task — LOG-869 C1 design approved; validation authorization pending

The Product Owner approved the narrow design: only the target User re-read in `transfer_store_ownership` changes to Django `select_for_update(no_key=True)` / PostgreSQL `FOR NO KEY UPDATE`. Preserve the `is_active=True` predicate, transaction boundary, Store/Membership lock order and Vendor uniqueness behavior. This does not authorize implementation or validation.

### Current technical disposition

- C1: runtime deadlock proven for the exact LOG-867 schedule.
- Owner-approved design: target User re-read in `transfer_store_ownership` uses Django `select_for_update(no_key=True)` (PostgreSQL `FOR NO KEY UPDATE`), preserving the `is_active=True` predicate, transaction boundary and Store/Membership lock order.
- Current-schema E0 FK/unique-index catalog capture is implemented but not executed.
- C2, C3, C4 and O1 remain open; global Store/Product writer inventory remains incomplete.
- Physical Design Freeze = NO; Implementation Authorization = NO-GO.

### Do not do

- Do not modify application code, models, migrations, SQL, database objects, tests, workflows, settings or dependencies.
- Do not execute SQL, DML, catalog queries, concurrency experiments or Django management commands.
- Do not run tests, Django checks, migration checks, GitHub Actions or Full Suite without a separate explicit owner approval for the exact scope.
- Do not change Accounts or Stores ownership boundaries or infer that LOG-843 lifecycle is implemented.
- Do not claim the approved lock mode is runtime-qualified or resolves C2/C3/C4/O1 or all schedules.
- Do not repeat LOG-855, LOG-856, WP-01/WP-01A or LOG-867 evidence collection absent contradictory evidence.

### Required next authorization

Before implementation or validation, obtain separate explicit owner authorization for (a) the existing manual current-schema E0 catalog capture and (b) the revised focused C1 regression/classifier and its execution. The design approval does not authorize either activity. The proposed regression must assert both transactions commit, no deadlock/timeout SQLSTATE occurs, captured SQL uses `FOR NO KEY UPDATE`, and final Vendor/Store/OWNER-membership invariants hold.

## 7. LOG-869 documentation deliverables — COMPLETE

The documentation-only PR #4 records the C1 diagnosis, alternatives, invariants and Product Owner-approved design. It was merged to `main` as commit `837fcf14a9a2ec4dc59501d0292daef4de6c71a9`. No application or test changes were included.

## 8. Test and CI policy

This policy is binding:

- GitHub Actions workflows are manual-dispatch only.
- No test, Django check, migration check, SQL concurrency test or CI run without explicit owner approval.
- If a later Work Package needs tests, first propose the exact smallest relevant test labels/scope and explain why; wait for approval.
- Full Suite is exceptional and requires separate explicit approval.
- Do not enable push, pull_request, schedule or other automatic test triggers.
- Record exact commit, scope, Run ID, result, test count and skipped jobs for every approved run.

## 9. Git workflow and stopping point

- Record the actual main HEAD at task start and verify it against the instructed baseline.
- Historical documentation branch: `architecture/log-869-c1-remediation-review` (PR #4 merged; closed workstream).
- Do not push directly to main. Use a focused branch and PR for future changes; do not merge without explicit owner approval.
- Keep documentation-only and implementation changes in separately reviewable scopes.
- Do not begin C1 implementation, SQL/catalog qualification, test execution or another Work Package.
- LOG-869 PR #4 is merged. Stop before any C1 implementation, SQL/catalog qualification, test execution or new Work Package until the owner explicitly authorizes the exact next scope.

## 10. Required final report format

- Baseline HEAD:
- Branch name:
- PR number and URL:
- Files changed:
- C1 diagnosis and proposed lock mode:
- Owner approval status: C1 `FOR NO KEY UPDATE` design APPROVED; implementation/validation NOT AUTHORIZED
- Catalog/test/SQL/Django/CI executed: NONE unless separately authorized and evidenced
- C2/C3/C4/O1 status:
- Physical Design Freeze: NO
- Implementation Authorization: NO-GO
- Remaining technical gates:
- Recommended next bounded stage:

**Global gate at handoff:** Physical Design Freeze = NO. Implementation Authorization = NO-GO for gated code/schema work. This handoff grants no additional authorization.


## 11. LOG-869 owner decision and next gate

The owner-approved design is limited to the target User re-read lock strength (`select_for_update(no_key=True)`). Cloud must not modify code or tests, run the E0 catalog capture, execute SQL/Django commands or dispatch CI until separate explicit approval identifies the exact activity and scope. The next handoff is to propose the smallest validation plan: current-schema FK/unique-index catalog capture and the existing two-connection C1 regression/classifier. C2/C3/C4/O1 and global Store/Product writer inventory remain open. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## 12. LOG-870 — Initial preflight snapshot (historical; superseded)

This preflight was written before the Product Owner's subsequent explicit authorization of the narrow C1 production edit. Its statements that no code/test/script changes had been made and that separate production authorization was still pending are historical only. The current working branch and exact next validation sequence are recorded in the following LOG-870 section and `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.


## 13. LOG-870 — Prepared C1 implementation and exact-scope validation

The Product Owner has now explicitly authorized the single C1 production edit. On the LOG-870 PR branch, `stores.services.transfer_store_ownership` changes only the target User re-read to `select_for_update(no_key=True)`; preserve `is_active=True`, the existing transaction boundary, Store/Membership lock order, ownership checks and Vendor `get_or_create` behavior. No other production behavior is intended to change.

The existing C1 two-connection test is now a positive regression preserving the LOG-867 schedule. It must prove the target `accounts_user` SQL includes `FOR NO KEY UPDATE`; R registration and T transfer both commit; neither transaction has an error or SQLSTATE `40P01`, `55P03`, or `57014`; exactly one Vendor exists for N; both Stores point to that Vendor; each Store has exactly one active OWNER membership for N; A's old OWNER membership on S remains but inactive; and the newly registered Store has seven weekly-hours rows. The classifier must return `C1_REMEDIATION_PASSED` only with all acceptance evidence and no PostgreSQL deadlock marker/DETAIL.

E0's report now captures only `stores_vendor.user_id → accounts_user.id` and the valid/ready/live/immediate one-column unique index on `stores_vendor(user_id)`. Its baseline guard excludes only test-only Python files and continues protecting production application files and migrations. The only production-source exception is the exact approved target-User line change in `stores/services.py`; the guard compares its changed lines against that two-line old/new pair and fails on any additional diff. The pinned disposable PostgreSQL 18/PostGIS 3.6 setup and 47-migration manifest remain.

**Execution is still pending.** No E0 or C1 workflow, SQL, Django command or test has run after these edits. The current ChatGPT GitHub connector does not expose `workflow_dispatch`; do not report the checks as passed. After PR review/merge, dispatch each manual workflow exactly once, then inspect the run's exact commit, ID, job logs and artifact. Do not run Full Suite or other CI. Update Roadmap, Implementation Status and this handoff from the actual results. Full record: `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.

C2/C3/C4/O1 remain open; global Store/Product writer inventory incomplete; Physical Design Freeze = NO; global Implementation Authorization remains NO-GO outside this bounded C1 change.


## 14. LOG-870 — Post-merge runtime validation results

Sections 12–13 are preserved as historical. Cloud dispatched each workflow exactly once.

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

Next bounded action for Cloud: wait for owner authorization of the E0 report-script correction and its single re-dispatch; do not start C2/C3/C4/O1.


## 15. LOG-873 — E1 execution result (2026-12-07)

Baseline at task start: `main` = `c38626e9f8088256aa2e44579e323429fb88370f` (latest verified main HEAD for this task; earlier HEAD notes above are historical). E1 workflow dispatched exactly once by Cloud; no code, migration, SQL, E0 or other workflow was changed or run.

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

Next bounded action for Cloud: wait for the architect's decision; do not start A4/A5/S.2/S.3 or re-run E1.

## 15. LOG-874 — active Cloud instruction: prepare O1/A5 harness proposal only

**Latest verified main HEAD before this documentation update:** `e1ad648cbef136f6650adc889b1758b9f00ddec7`. The current branch was rechecked at task start. The current `stores/review_services.py` blob remains `0377c683baad74ccb93b12a04d2359879dda1938`.

Read [LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md](LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md) in full. The Product Owner approved preparation of the A5 protocol, not execution.

Cloud's next deliverable is a review-only proposal containing:
1. exact harness design and commands for the two reciprocal schedules;
2. disposable DB creation, identity/version/47-migration-manifest assertions and teardown;
3. fixture creation and isolation proof;
4. two-session orchestration, bounded wait/statement timeouts, NOWAIT savepoint recovery and guaranteed rollback;
5. exact evidence filenames, checksums and resource/runtime estimate;
6. explicit confirmation that no third connection, background writer, shared DB or production resource is involved.

**STOP:** Do not run the harness or any SQL/Django command/test; do not dispatch or add a workflow; do not change source, ORM locking, models, migrations or schema. Do not execute A4, S.2, S.3 or Full Suite. Return the proposal for owner review and wait for a separate explicit authorization naming the exact A5 execution scope. This instruction supersedes the older "wait for architect" next-action text in the historical LOG-873 section above.

O1/A5 remains OPEN / PROTOCOL PREPARED. Physical Design Freeze = NO. Global Implementation Authorization = NO-GO outside previously approved narrow slices.

## 16. LOG-874 — A5 proposal reviewed; wait for staged owner authorization

Read these documents:
- [LOG-874_A5_EXECUTION_PROPOSAL.md](LOG-874_A5_EXECUTION_PROPOSAL.md)
- [LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md](LOG-874_A5_EXECUTION_PROPOSAL_REVIEW.md)
- [LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md](LOG-874_O1_A5_LOCK_FOOTPRINT_OBSERVATION_PROTOCOL.md), including §10.

Review-start baseline was verified at main HEAD `d7a1a4acf35f7a7dbe0fa835bf13e72e38a2d90a`; `stores/review_services.py` blob remained `0377c683baad74ccb93b12a04d2359879dda1938`.

The architecture review accepts the proposed two-session reciprocal NOWAIT design in principle, subject to two evidence corrections:
1. Do not require a visible granted tuple-lock row in `pg_locks`; row-level locks normally do not appear there. Use exact `pg_blocking_pids(R_pid)=[H_pid]`, the controlled H-held target row lock and isolation proof as primary blocker evidence. Tuple rows are supplemental.
2. Capture actual SQL once per schedule for the pinned E1 hash guard; capture one non-ANALYZE EXPLAIN per schedule as plan-only evidence. Do not rerun E1 catalog evidence or infer row-lock order from EXPLAIN.

Keep `pgrowlocks` disabled and no automatic rerun. Preserve all other scope limits.

**STOP / authorization state:** No implementation, merge or dispatch has been authorized yet. Wait for explicit owner approval for (a) additive implementation on a branch and opening a PR. Even if (a) is approved, do not merge until the PR diff and workflow are reviewed and owner approval (b) is received. Do not dispatch until the merged workflow is re-inspected and the owner explicitly authorizes exactly one dispatch (c). No SQL, Django command, test, workflow run, A4, S.2, S.3 or Full Suite may be executed meanwhile. No app code, ORM, model, migration or schema change is permitted.

O1/A5 remains OPEN / PROPOSAL REVIEWED / OWNER AUTHORIZATION PENDING. Physical Design Freeze = NO. Global Implementation Authorization = NO-GO.


## 17. LOG-874 — A5 harness implemented on branch; PR #8 open, wait for review

**Owner authorization:** implement the additive A5 harness on a dedicated branch and open a PR targeting `main` — **branch + PR only**. Merge authorization: **NOT GRANTED**. Dispatch authorization: **NOT GRANTED**.

**Implementation record.** Base `main` HEAD `1aa7fef69c9dc1d81f7a5aa87aa9f24dfb1ce1b2`; `stores/review_services.py` blob `0377c683baad74ccb93b12a04d2359879dda1938` (unchanged). Branch `cloud/log-874-a5-lock-footprint`; implementation commit `6885c44143280ce24a81d6abb27fd767bd7ea8aa`; PR [#8](https://github.com/reza-7367/LOGISTICS/pull/8) (open, unmerged). PR #6 and its branch were not touched. Four additive files only:
- `.github/workflows/wp02-o1-a5-lock-footprint.yml` (manual `workflow_dispatch` only, 10-minute job timeout, `postgis/postgis:18-3.6`)
- `.github/scripts/wp02_o1_a5_run.sh`
- `.github/scripts/wp02_o1_a5_migrate.py`
- `.github/scripts/wp02_o1_a5_harness.py`

Design as implemented: a migrated template database (the pinned 47-migration manifest, SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`, applied once) and one fresh database cloned from it per schedule; one Python process per schedule; Session H (psycopg) and Session R (Django connection in its own thread, never commits) only; NOWAIT probe inside a savepoint; bounded timeouts and guaranteed rollback/teardown; no third observer connection, no background writer, no `pgrowlocks`, no automatic rerun. Evidence corrections incorporated: (1) primary blocker evidence is `pg_blocking_pids(R) == [H]` plus the harness-known H-held target row lock, a wait attributable to H's transaction id or the target relation, and no third client backend — a granted `tuple` row in `pg_locks` is recorded when present but never required; (2) the Django-emitted SQL (pre-captured without execution and as executed by R) must match the E1 SQL SHA-256 `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`, a mismatch is INCONCLUSIVE; one non-ANALYZE EXPLAIN per schedule is labelled "plan evidence only". The ORM queryset is unchanged (no `of=("self",)`). Expected A/B outcomes in the proposal remain predictions.

**Static inspection performed (and only this):** Python `py_compile` of both scripts, `bash -n` of the orchestration script, YAML parsing of the workflow (triggers: `workflow_dispatch` only; timeout 10), confirmation that the SQL normalization reproduces the E1 hash from the E1 job log's SQL text, and a jq evaluation of the summary logic on synthetic JSON (positive and INCONCLUSIVE cases). Result: no syntax errors; the summary logic classifies as intended. **No SQL, Django command, test, workflow dispatch or workflow run occurred; nothing was executed against PostgreSQL.** The Python harness has therefore never run against Django/PostgreSQL; its first execution will be the authorized run.

**Status: IMPLEMENTED ON BRANCH / PR OPEN / NOT MERGED / NOT DISPATCHED. A5 was neither executed nor validated.** O1/A5 remains OPEN pending PR review and a later, separately authorized merge and one-time dispatch. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices; A4/S.2/S.3/Full Suite not authorized.

Next bounded action for Cloud: wait for owner review; do not merge, do not dispatch, do not run any SQL/test/harness.


## 18. LOG-874 — PR #8 static review findings (2026-12-07)

PR #8 was reviewed statically at head `3f8aea1a77556e37bbaf11859c681825874ff4bc`. Do not merge or dispatch.

**Required P1 correction:** in `.github/scripts/wp02_o1_a5_harness.py`, replace the inferred `r_rolled_back` flag (thread ended + commit-attempt flag false) with explicit evidence that R's `atomic()` block exited and the connection is idle after rollback. If rollback cannot be verified on any path, classify the schedule INCONCLUSIVE. Preserve the no-commit behavior and bounded teardown.

**P2 corrections:** (1) require the boolean result of `query_started.wait(...)`; a missing signal is INCONCLUSIVE; (2) include R's transaction-isolation value in the evidence and assert the intended setting.

The rest of the reviewed two-session design, blocker evidence, NOWAIT/savepoint handling, SQL hash guard, plan-only EXPLAIN, fixture, migration checks, shell cleanup and workflow configuration had no additional blocking finding in this static pass.

**Cloud action:** make only these narrow changes on the existing PR branch, update the review/status/roadmap/handoff documentation, and return the revised diff. No SQL, Django command, test, harness, workflow run, dispatch or merge. O1/A5 remains OPEN; Physical Design Freeze = NO; global Implementation Authorization = NO-GO.


## 18. LOG-874 — PR #8 corrections done; wait for re-review

**Corrections made on PR #8's branch** (implementation correction commit `a7bf6d976dca4ed6cf24071a180f247db4cfc049`, on top of audit head `1227ae2f09a26708d40757bcf4f43c4c1849d7bc`; files: `.github/scripts/wp02_o1_a5_harness.py` and `.github/scripts/wp02_o1_a5_run.sh` only):

- **P1 — R rollback is now evidenced.** *Before:* `r_rolled_back` was `thread ended AND local commit flag false`, so it did not prove that R left `atomic()` or that PostgreSQL rolled back. *After:* `r_rolled_back` is true only if all hold: R's thread finished; no commit was attempted (R's connection `commit` is replaced by a guard that records and raises, so a commit cannot silently succeed); R's `atomic()` block exited and Django reports `in_atomic_block == False`; R's PostgreSQL connection is `IDLE` after the block (captured on every path before the connection is closed); and the server reports R's transaction id as `aborted` (`pg_xact_status`, queried from H after R has ended). H's rollback is likewise true only when H's transaction is `IDLE` afterwards. Exception, timeout and termination paths leave the flags false unless the same evidence exists. If either rollback cannot be proven, a conclusive observation-time result is **withheld and the schedule is reported INCONCLUSIVE** (the withheld value is kept as `pre_cleanup_classification`, never used for acceptance). The run script's summary acceptance now checks the new evidence (server status `aborted`, idle states, no commit attempt).
- **P2 — query start.** The result of `query_started.wait()` is a required check; a missing signal within the 10 s deadline is INCONCLUSIVE with the reason recorded.
- **P2 — isolation.** R's isolation (read from R's own session, with application_name and the timeouts) and H's isolation are recorded in `result.json` (`r_session`, `h_session`) and asserted equal to `read committed`; the summary acceptance requires both.

No application code, ORM, model, migration or schema changed; E0 and E1 untouched; the queryset and `of=` usage unchanged.

**Static evidence examined (and only this):** Python `py_compile` of the harness, `bash -n` of the run script, and a jq evaluation of the summary logic on synthetic JSON — the positive case passes (20 checks), and cases with `server_xact_status = committed` or `r_commit_attempted = true` fail as intended. The harness code paths were read line by line against Django's `atomic()` exit semantics and psycopg 3 transaction-status API. **No SQL, Django command, test, harness run, workflow dispatch or workflow run occurred; nothing was executed against PostgreSQL.** The corrected harness has never run against Django/PostgreSQL.

**Status: P1/P2 CORRECTIONS IMPLEMENTED ON BRANCH / PR #8 OPEN / NOT MERGED / NOT DISPATCHED / RE-REVIEW REQUIRED.** Merge authorization: NOT GRANTED. Dispatch authorization: NOT GRANTED. O1/A5 remains OPEN. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices; A4/S.2/S.3/Full Suite not authorized.

Next bounded action for Cloud: wait for re-review; do not merge, dispatch or run anything.


## 19. LOG-874 — second static re-review findings (2026-12-07)

Reviewed PR #8 at `ab64e984d42d1254e9befd33c7b552b3469d390b`. The earlier P1 rollback proof and P2 query-start/isolation findings are addressed in static review. Two P2 corrections remain:

1. In `.github/scripts/wp02_o1_a5_run.sh`, `timeout --kill-after=10` is shorter than the harness's possible two sequential 10-second R-thread joins in teardown. Increase the grace period beyond the full teardown bound plus margin (or reduce and formally bound the internal waits). A forced kill must remain INCONCLUSIVE; it is not rollback evidence.
2. In `finalize()`, require `template_dropped=true` in the jq acceptance summary. It is currently recorded in run context but not checked, allowing cleanup failure to coexist with an otherwise passing summary.

Make only these bounded harness/orchestration/evidence changes on the existing PR branch and align review/status/roadmap/protocol/index documents. No SQL, Django command, test, harness run, workflow run, dispatch or merge. PR #8 remains open. O1/A5 remains OPEN; Physical Design Freeze = NO; global Implementation Authorization = NO-GO.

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


## LOG-874 — post-run Cloud handoff (2026-12-08; no execution authorization)

The one-time A5 run `47915191867` failed closed due to the recorder argument collision documented in [LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md](LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md). **Requested next code slice (not yet authorized for implementation):** change only the event recorder parameter/detail naming so `Recorder.check()` can record a check named `name` without colliding with the event-type parameter. Prefer renaming `Recorder.event(self, name, **detail)` to `Recorder.event(self, event_type, **detail)` while preserving the serialized `event` field, or use a distinct detail key. Do not change observation SQL, ORM/query, fixtures, migrations, schema, manifest, timeout policy, or lock protocol. Return exact diff/commit and static validation results; do not dispatch, rerun, run additional tests/SQL/Django commands, or modify other workflows. The previous one-time A5 authorization has been consumed; a new runtime attempt requires separate explicit owner approval after review.

### LOG-875 — A5 Recorder correction (2026-12-08)

Cause of the earlier A5 failure (run `47915191867`): `Recorder.check()` called `self.event("check", name=name, passed=...)`, but `Recorder.event` was declared `event(self, name, **detail)`, so the keyword `name` collided with the positional parameter and raised `TypeError: Recorder.event() got multiple values for argument 'name'`. Change (`.github/scripts/wp02_o1_a5_harness.py` only, branch `cloud/log-875-a5-recorder-fix`, commit `9b458ff45c9f1f79f8608ce46ce47a3046e534fd`, base `main` `a50373243f069ee0e996caf912fc55227040c059`): the parameter is renamed `event_type`; the JSON timeline field remains `event`. All 15 `event` call sites (14 `rec.event(...)` plus the one in `check`) pass the event type positionally and their detail keywords are unchanged; the `check` call (detail key `name`) is now valid. Call-site review found no other collision (no call passes `event_type`, `self`, `ts` or `event`; the `**identity` keys do not collide). No other harness behavior changed: lock protocol, timeout, teardown and fail-closed logic, ORM/query/SQL/fixture/model/migration/schema, E0 and E1 are untouched. Validation: `python -m py_compile` syntax check only (passed) — this is not runtime correctness evidence; runtime validation has NOT been performed. The earlier A5 run remains invalid and INCONCLUSIVE/MISSING and is not evidence for or against the lock hypothesis. A new run needs separate owner authorization; none is granted. No workflow, test, SQL, Django command or A5 run was executed; main and PR #6 untouched. At the time this correction record was prepared, no PR had yet been created for this branch. PR #9 was subsequently opened for review.


## LOG-877 — PR #9 merge handoff update (2026-12-08)

PR #9 was merged into `main` after explicit Product Owner authorization. Merge method: **merge commit**. Merge commit: `05ea391dfdee3266ab62b6e6ff9bbe64e6acec41`. The merged change is limited to the Recorder parameter rename (`name` → `event_type`, serialized timeline key remains `event`) and the PR's documentation updates.

The prior LOG-876 static review was a COMMENT, not an approval; its statement that merge was not authorized described the state at review time. The owner subsequently gave separate explicit merge authorization, which was exercised for PR #9 only. This authorization did not include A5 runtime execution. Do not dispatch/rerun A5, run tests, SQL, Django commands or workflows without separate explicit authorization. The earlier A5 run `47915191867` remains INCONCLUSIVE/MISSING; O1/A5 remains OPEN and Physical Design Freeze remains **NO**.


## LOG-878 — Post-merge Recorder/evidence-path static review (2026-12-08)

Static review of the merged `wp02_o1_a5_harness.py`, its 15 event call sites, `wp02_o1_a5_run.sh`, and the manual-only A5 workflow found no blocking defect in the Recorder correction or the fail-closed evidence-finalization path. The earlier duplicate-`name` failure is corrected. The completion marker, rollback evidence, wrapper downgrade and final acceptance gates remain in place by source inspection.

Non-blocking future hardening: prevent `detail` from overriding the reserved `event` and `ts` fields; no current call site supplies either key. No code change was made. This was static review only; no test, SQL, Django command, workflow run or A5 dispatch occurred. The previous A5 run remains INCONCLUSIVE/MISSING. A new runtime attempt requires separate explicit owner authorization.


### LOG-878 publication correction note (2026-12-08)

A transient accidental trailing token was introduced while publishing the audit documentation and removed immediately in the following commit. The final harness blob was independently re-fetched and its Git blob SHA verified identical to the reviewed source (`01869b9d0b33ada2748d107aa710e2160b3f90ec`). No net harness source change remains; no runtime/test/SQL/Django/workflow execution occurred.


## LOG-879 — Owner authorization received; manual A5 dispatch required (2026-12-08)

Owner authorization is now explicit for one new A5 execution after the merged Recorder fix and LOG-878 static audit. Dispatch only `.github/workflows/wp02-o1-a5-lock-footprint.yml` from the corrected current `main`, then inspect the resulting run and artifact. Do not rerun historical run `47915191867` because it used the faulty Recorder revision. The current session's GitHub integration does not expose workflow dispatch/create-run, so no execution occurred here. Current `main` was verified at `65c37158aa7732025fdf82aab8083ffb7d6bdd8c`. Authorization status: **GRANTED / NOT YET EXERCISED**. No tests, SQL, Django command or harness execution occurred. O1/A5 remains OPEN; Physical Design Freeze = **NO**. A4, S.2, S.3 and Full Suite are not authorized by this record.


### LOG-880 — A5 runtime result and next gate (2026-12-08)

Run [48002865210](https://github.com/reza-7367/LOGISTICS/actions/runs/48002865210), attempt 1, ran the exact manual A5 workflow on `main` at `0a9adcc2978a71993b2546222d8fb5b064f2b993`. Both schedules are **INCONCLUSIVE**. In each, `pg_blocking_pids(R)` correctly returned exactly H, but the subsequent `pg_stat_activity` snapshot did not include R. Static correlation identifies the cause: H had already queried `pg_stat_activity` earlier in its still-open transaction, before R existed; PostgreSQL 18 retains the current-activity snapshot for the transaction until `pg_stat_clear_snapshot()` is called. The narrow candidate correction is to clear that snapshot immediately before the activity observation, preserving the two-session invariant. Official reference: https://www.postgresql.org/docs/18/monitoring-stats.html.

The artifact (ID `16141689855`) confirms both rollback proofs, no R commit, zero residual backends, both disposable DBs dropped, and `template_dropped=true`. Pre-captured SQL hashes match E1; execution hash and NOWAIT probe were not reached/recorded. No deadlock/40P01 was recorded. This run does not qualify the lock footprint or establish a deadlock result. O1/A5 remains OPEN; Physical Design Freeze = **NO**. The one-run authorization is consumed; do not change code or dispatch another A5 run without a separate owner authorization. No production code/schema, ORM, migration or other workflow changed.

## LOG-901 — Run #3 handoff (2026-12-12)

Run [48973166179](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179) passed the pinned baseline, compile, disposable PostgreSQL preflight, 51 A4 migrations, fixture creation and Collector preflight. It failed before the concurrency schedule because `Client.force_login()` used the database session backend and queried the absent `django_session` table. The Admin delete view therefore did not issue the expected Membership DELETE; the membership-service worker did not start. No wait graph or PostgreSQL `40P01` was observed. See [LOG-901_RUN3_FAILURE_AUDIT.md](LOG-901_RUN3_FAILURE_AUDIT.md); artifact ZIP SHA-256 `5fb73e03084b00b17d0d1bd589d4fb3b6ce9711369e6445316ec160ee07acf57`.

The harness-only signed-cookie correction is on `cloud/log-901-run3-session-backend-fix`, limited to the disposable Admin test client. No app, production settings, schema, migrations or schedule changed; no validation or dispatch was performed. The three-run authorization is exhausted. Do not dispatch a fourth run or retry until fresh explicit owner approval. C3 remains OPEN / NOT CLASSIFIED; C4/S.3 deferred; O1 PARTIALLY MAPPED / OPEN; Physical Design Freeze = NO; Global Implementation Authorization = NO-GO.


## LOG-902 handoff — C3/S.2 remediation design (2026-12-12)

LOG-901 Run #5 [49018745720](https://github.com/reza-7367/LOGISTICS/actions/runs/49018745720) conclusively reproduced the exact StoreAdmin Collector / `add_store_member` deadlock: Admin Collector deletes OWNER Membership then requests Store; membership service locks Store then requests OWNER Membership. PostgreSQL recorded reciprocal waits, both PIDs and SQLSTATE `40P01`.

Read-only source review: `stores/services.py` uses `_lock_store()` (`SELECT FOR UPDATE`) before OWNER membership authorization; `stores/admin.py` StoreAdmin has no `delete_model` or `delete_queryset` overrides. Proposed remediation is a shared transaction-aware Store-first deletion service used by both single and bulk Admin callbacks. Bulk deletion locks all selected Store rows in ascending PK order before Collector work. Full design and lock-winner analysis: [LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md](LOG-902_C3_STORE_DELETE_MEMBERSHIP_REMEDIATION_DESIGN.md).

Branch `cloud/log-902-c3-store-delete-remediation-design`; design and documentation only. No application code, tests, Django commands, SQL, migration, schema, trigger, production setting, or workflow execution. Do not treat this as implementation approval. Next gate: finish repository-wide Store deletion call-site inventory and obtain explicit owner approval before code changes; obtain separate explicit approval for any runtime experiment. C4/S.3 remains deferred; O1 remains partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-903 handoff — Store deletion call-site audit (2026-12-12)

LOG-903's bounded source inventory found StoreAdmin's default single/bulk Collector paths as the only explicit in-repository Store deletion entry points in reviewed application source. No direct Store deletion service or Store instance/queryset `.delete()` call was found in inspected modules. The LOG-902 shared Store-first service remains a suitable target for both Admin callbacks, but it does not intercept arbitrary direct ORM/raw-SQL callers; future supported callers must opt into it.

Important newly highlighted policy gate: `VendorOrder.store` is CASCADE, so Store deletion can collect VendorOrder and cascading order items/status logs. PROTECT relations block some deletion sets but do not guarantee all order history is protected. Preserve Collector preview and review the exact deletion set; owner decision needed if any VendorOrder history must categorically block Store deletion.

Audit: [LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md](LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md). No app changes, tests, Django commands, SQL, migrations, database operations or workflow runs. Implementation and runtime validation remain separately gated.


## LOG-904 handoff — Store order-history retention decision (2026-12-13)

Owner accepted: **any Store with one or more VendorOrder rows is ineligible for physical deletion**, regardless of order status/payment/age. Deactivate or retire the Store and retain all order/operational history.

Implementation remains gated. Enforce in both StoreAdmin single/bulk paths inside the Store-first transaction; bulk selection must not partially delete history-bearing Stores. Keep Collector/PROTECT semantics for other dependencies. A race analysis is required: checkout in `orders/views.py:159-207` creates VendorOrder atomically without an explicit Store lock. Prove PostgreSQL FK row-lock serialization for the actual deployed isolation/transaction path or add a compatible Store-first lock to checkout before relying on the existence check. A plain check outside a proven serialization boundary is insufficient.

Open lifecycle question: use current `is_active=False` for deactivation/retirement, or design a distinct retired state/timestamp. No app/schema changes or runtime validation authorized by this decision. See LOG-904-D1 and updated LOG-902/LOG-903 docs.


## LOG-905 handoff — Store lifecycle and order-history retention design (2026-12-13)

Baseline at task start: `main` = `ed479a588c7941443757485cc4135dedc5d58e5c`. LOG-905 is a documentation-only design following the accepted LOG-904-D1 policy.

- Any Store with one or more VendorOrder rows must not be physically deleted, regardless of order/payment status or age.
- Current `Store.is_active` means admin approval/publication; `is_open` separately controls order intake. Do not repurpose `is_active=False` as retirement. LOG-905 recommends a separate `lifecycle_status` (`ACTIVE`, `SUSPENDED`, `RETIRED`) plus retirement metadata, pending owner acceptance.
- Preserve authorized management access and processing of existing VendorOrders after suspension/retirement; block public discovery and new checkout for non-ACTIVE lifecycle states.
- Both Admin single and bulk deletion must use a Store-first transaction and a history guard. Bulk deletion is all-or-nothing if any selected Store has history. Preserve Collector/PROTECT behavior when all selected Stores have no VendorOrders.
- Checkout should lock all included Stores in ascending PK order before any UserAddress/Order/VendorOrder writes, revalidate the locked Store rows, and use the same `FOR UPDATE` mode as Store membership services. Confirm effective deployed PostgreSQL isolation, router/database alias and FK behavior before qualification; do not assume a post-lock `exists()` is safe under a transaction-wide stale snapshot.
- Inventory all VendorOrder creation paths and supported Store deletion callers before implementation.

Design: [LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md](LOG-905_STORE_LIFECYCLE_AND_ORDER_RETENTION_DESIGN.md).

**Current gate:** policy accepted; lifecycle schema/transition model and bulk UX are recommendations only. No app code, models, migrations, schema, triggers, production settings, tests, SQL, Django commands, workflow dispatch or runtime experiment changed/run. Any application implementation and any runtime validation require separate explicit owner authorization. C3/S.2 remains proven for exact LOG-901 Run #5 interleaving; C4/S.3 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-906 handoff — accepted lifecycle model (2026-12-13)

Owner accepted LOG-906-D1: `is_active` = admin approval/publication only; separate lifecycle status = `ACTIVE`, `SUSPENDED`, or `RETIRED`; `is_open` = manual order-intake switch. Do not classify legacy `is_active=False` rows as retired. Public discovery/new checkout must require lifecycle ACTIVE alongside existing gates; authorized management and existing VendorOrder history remain available after suspension/retirement.

Open design details: retirement audit metadata; whether RETIRED is terminal; bulk-delete UX; effective PostgreSQL isolation/router/FK qualification. LOG-904-D1 still prohibits physical deletion for any Store with VendorOrder history. This owner decision does not authorize implementation, migrations, tests, SQL, workflow dispatch or runtime validation.


## LOG-907 handoff — accepted retirement and audit policy (2026-12-13)

Owner accepted LOG-907-D1:
- `RETIRED` is terminal for ordinary operations; only a specially authorized transition may reactivate it to `ACTIVE`, with a mandatory reason and actor attribution.
- Use a dedicated `StoreLifecycleEvent` audit history recording previous/new status, timestamp, actor reference and reason. The current `Store.lifecycle_status` is authoritative; normal application paths must not rewrite/delete historical events.
- Exact event schema, actor FK deletion behavior, event retention when a no-order Store is physically deleted, and database-level immutability/permissions remain open.

No app code/model/migration/test/SQL/Django command/workflow/runtime action was performed or authorized. Remaining gates: bulk-delete UX and effective PostgreSQL isolation/router/FK/all-writer qualification. LOG-904-D1 remains binding; C3 exact LOG-901 Run #5 schedule only; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-908 handoff — VendorOrder writer and PostgreSQL transaction-settings audit (2026-12-13)

Read `LOG-908_VENDORORDER_CREATION_AND_POSTGRES_TRANSACTION_SETTINGS_AUDIT.md`. The bounded source inventory found Checkout (`orders/views.py:191`) as the only explicit VendorOrder creation path in reviewed application modules. It currently creates optional UserAddress and parent Order before VendorOrder and lacks a Store-first lock. Settings source has one default PostGIS alias and no router, `ATOMIC_REQUESTS`, or explicit isolation override; effective deployed PostgreSQL isolation is still unknown.

**Next gate:** before code changes, obtain separately authorized runtime/configuration evidence for effective PostgreSQL isolation, database alias, role/database defaults, transaction boundaries, connection pooling/proxy behavior and FK semantics; then reconcile the full lock graph including payment finalization and Store deletion. Do not execute SQL, Django commands, tests, database connections or workflows without fresh explicit authorization. No application implementation is authorized. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-909 handoff — lifecycle event and StoreAdmin deletion audit (2026-12-13)

Read `LOG-909_STORE_LIFECYCLE_EVENT_AND_ADMIN_DELETE_AUDIT.md`. Store still has no lifecycle field/event model. StoreAdmin has no custom `delete_model`/`delete_queryset`, so default single/bulk deletion remains. Existing StoreOrderReadiness append-only guards do not cover `bulk_update`/`bulk_create` and are not a complete template. LOG-909 recommends owner review of SET_NULL plus immutable Store identity snapshot for event retention after permitted no-order Store deletion; actor retention and exact Django 6.1.3 Admin rejection UX remain open.

No code/tests/SQL/Django commands/database connections/workflow run. Continue static design only until owner decisions and separate implementation/runtime authorizations. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-910 handoff — accepted lifecycle-event retention semantics (2026-12-13)

Owner accepted nullable `StoreLifecycleEvent.store` with `on_delete=SET_NULL` plus immutable Store identity snapshot preserving at least historical Store PK. Events survive permitted deletion of no-VendorOrder Stores; LOG-904-D1 still blocks deletion of any Store with VendorOrder history. See `LOG-910_ACCEPT_STORE_LIFECYCLE_EVENT_RETENTION.md`.

Still open: actor FK/identity retention, exact extra Store snapshot fields, complete append-only enforcement, Django 6.1.3 Admin bulk-delete rejection UX, and separately authorized runtime qualification of PostgreSQL isolation/alias/transaction/FK/lock-graph behavior. No code/tests/SQL/Django commands/database/workflow run. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-911 handoff — actor retention and append-only event design (2026-12-13)

LOG-911 documents a proposal, not an accepted owner policy: nullable `StoreLifecycleEvent.actor` FK with SET_NULL plus immutable event-time actor PK and username/display-label snapshots; no email/unrelated profile data; account deletion should not be blocked. The lifecycle transition service is the only supported event insertion path. Ordinary app/Admin/API paths must not edit/delete events, and bulk_create must not bypass transition validation. ORM/database controls must allow only the narrowly scoped Store/actor FK-to-NULL referential action required by SET_NULL while preserving immutable event facts/snapshots. Prefer distinct runtime and migration/table-owner roles where feasible; PostgreSQL trigger/permission semantics require qualification.

Owner decision pending. Design file: [LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md](LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md). No code, tests, SQL, Django commands, DB connections, workflows or runtime experiments were performed. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-911 handoff — owner-approved actor retention and append-only policy (2026-12-13)

Owner accepted LOG-911-D1. `StoreLifecycleEvent.actor` is nullable with SET_NULL; deleting an account does not block deletion or erase lifecycle history. Retain historical actor PK and event-time username/stable display label, but not email or unrelated profile data; document privacy/access/retention controls. Lifecycle transition service is the only supported insertion path. Ordinary app/Admin/API paths cannot edit/delete events or bypass validation via bulk_create. ORM protections cover instance, queryset and bulk mutation paths. Store/actor SET_NULL may null only the live FK; event facts and identity snapshots remain immutable. Prefer separate runtime and migration/table-owner roles where feasible and qualify PostgreSQL permissions/triggers/FK/Collector behavior.

Decision: LOG-911-D1. Design only; no application code, model, migration, test, SQL, Django command, database connection, workflow or runtime experiment was performed or authorized. Remaining gates include exact additional Store snapshot fields, Django 6.1.3 Admin bulk-delete rejection UX, and runtime PostgreSQL isolation/alias/transaction/FK/lock-graph qualification. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See [LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md](LOG-911_ACTOR_RETENTION_AND_APPEND_ONLY_DESIGN.md).


## LOG-912 — Current handoff: StoreLifecycleEvent final design

Read [LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md](LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md) before proposing implementation. The current task is design-only. Do not edit application code/models, create migrations, run tests/SQL/Django commands, connect to databases, dispatch workflows or perform runtime experiments without separate explicit owner authorization.

Important repository-specific privacy rule: User.USERNAME_FIELD is mobile and its username compatibility property exposes mobile. Never snapshot username/mobile/email/str(actor); snapshot non-empty full name or neutral “کاربر”, plus actor PK. Store identity snapshot is PK/name/slug. Django Collector SET_NULL UPDATE behavior, same-role trigger limitations, optional procedure-only insertion boundary, Django 6.1.3 Admin all-or-nothing UX and deployed PostgreSQL isolation/lock graph all require qualification before implementation. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-913 handoff — PostgreSQL event security boundaries (2026-12-13)

Read [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md) alongside LOG-912. Current recommendation: retain the lifecycle service as the only supported application insert path and use a non-owner runtime DB role with SELECT/INSERT but no table UPDATE/DELETE; do not add a SECURITY DEFINER-only insert function yet because the shared backend credential cannot independently authenticate the human actor. Explicit residual: compromised runtime credentials can issue direct INSERT.

Accept only non-NULL→NULL updates to live store_id/actor_id using column-level grants and a trigger protecting all event facts/snapshots. Explicit residual: PostgreSQL cannot prove same-role FK nulling originated from Django Collector, so premature nulling is technically possible. Immutable snapshots retain durable audit identity. Both recommendations require owner acceptance. Before implementation, qualify actual DB role separation/grants, deployed PostgreSQL and exact Django 6.1.3 Collector SQL; separately authorize disposable PostgreSQL tests. No code/tests/SQL/migrations/DB connections/workflow ran. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


## LOG-913-D1 — Owner-approved PostgreSQL event security boundaries (2026-12-13)

Owner explicitly accepted both LOG-913 recommendations:

1. **Event insertion:** the lifecycle transition service is the only supported application insertion path. The non-owner runtime DB role may retain direct INSERT privilege; no SECURITY DEFINER-only insertion function is required in this phase. Accepted residual: compromise of the runtime credential can permit direct/fabricated INSERT.
2. **SET_NULL:** only live `store_id` and `actor_id` may change from non-NULL to NULL. FK reassignment to another non-NULL value and changes to event facts/snapshots remain prohibited. Accepted residual: PostgreSQL cannot prove that a same-role FK nulling originated from Django Collector; premature nulling remains technically possible.

These boundaries define the accepted design threat model, not absolute immutability or protection against runtime credential compromise, table owner, migration role, superuser or privileged operator. The decision does not authorize implementation, model/code changes, migrations, tests, SQL, Django commands, database connections, workflow dispatch or runtime validation.

See [LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md](LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md) and [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md). Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**.


## LOG-913-D1 handoff — owner approval received (2026-12-13)

Owner accepted both security recommendations. Use [LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md](LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md) as the binding decision record:

- Supported application insertion remains exclusively through the lifecycle transition service. Runtime DB role may directly INSERT; no SECURITY DEFINER-only function is required in this phase. Runtime credential compromise can still permit fabricated INSERT.
- Runtime role may null only live `store_id` / `actor_id` (non-NULL→NULL). PostgreSQL cannot prove the same-role update came from Django Collector; early nulling is technically possible. All event facts/snapshots remain protected.

This is design acceptance only. It does not authorize application code, models, migrations, tests, SQL, Django commands, DB connections, workflow dispatch or runtime validation. Before implementation, qualify role separation/grants, trigger behavior, exact Django 6.1.3 Collector SQL and deployed PostgreSQL. Physical Design Freeze NO; Global Implementation Authorization NO-GO.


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


## LOG-916 handoff — post-LOG-915 Order / VendorOrder / Store lock graph

Current main baseline: `b3bbf9a73cf67423351bffa275512c19b65513f8`. Read [LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md](LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md) before further work.

The inspected source does not prove a new Order/VendorOrder/Store deadlock: Checkout takes Store locks in ascending PK order and creates new Order/VendorOrder rows; order-first services lock existing Order → VendorOrder → Store rows. The apparent inversion lacks a shared existing Order/VendorOrder row edge in the reviewed paths. Store deletion serializes on Store and rejects deletion when any VendorOrder exists. This is not a runtime wait-graph proof, not an exhaustive writer inventory, and does not close the prior Store/User candidate.

Next bounded work: prepare (do not dispatch) a focused manual-only PostgreSQL qualification proposal for Checkout vs Store deletion in both lock-acquisition orders and Checkout vs the existing Order-first Store-scoped service path under supported isolation configurations. State exact test labels, fixture invariants, expected wait/serialization outcomes and artifact contract. Per AGENTS.md / LOG-857, obtain explicit owner approval for the exact run before dispatch. No automatic CI, Full Suite, production DB access, or deployment.


## LOG-917 handoff — manual-only CI policy correction

Read [LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md](LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md). The LOG-915 lifecycle workflow previously included automatic `push` and `pull_request` triggers. The correction retains only `workflow_dispatch`, consistent with `AGENTS.md` / LOG-857. Historical run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) succeeded on commit `6105e7590b9cdb974afafad48d4d52e6f119bdd7` with event `pull_request`; preserve it as exact-commit historical evidence, not a reason to keep automatic triggers.

The run exercised Store lifecycle/deletion helper-level races and the existing Store/Orders regression modules. It did not invoke the real Checkout view in the Store deletion race or qualify production DB roles/isolation. No rerun is authorized by this correction. Every future manual workflow run still requires explicit owner approval for its exact scope.


## LOG-918 handoff — real Checkout / Store lock-graph qualification proposal

Read [LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md](LOG-918_CHECKOUT_STORE_LOCK_GRAPH_RUNTIME_PROPOSAL.md) before implementation. The proposal defines four real-path two-connection cases: Checkout vs StoreAdmin deletion in both lock orders and Checkout vs real Order-first fulfillment authorization in both orders. It specifies six exact test labels (the new four-case class plus two existing StoreOrderDeleteRaceTests regression methods), pg_blocking_pids evidence, distinct backend PIDs, isolation capture, final invariants and artifact contract.

Only READ COMMITTED is proposed for the four real-path cases. The existing REPEATABLE READ case is helper-level only. No test code or workflow has been created and no test/CI run has been dispatched. Next bounded step: implement only the proposed test class and dedicated manual-only workflow, then review the exact code/workflow and request explicit owner approval for the exact six-label run. Do not run broad stores/orders modules or Full Suite. No production DB/config access.


## LOG-918 handoff — implementation merged; await exact runtime-run approval

Implementation is merged in [PR #61](https://github.com/reza-7367/LOGISTICS/pull/61), commit `99f56d23152a82189f56d431551e2521f3ceb5c7`. Read [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md) for the exact paths, scope and evidence limits.

Four new tests now exercise the real Checkout view, StoreAdmin.delete_model/delete_stores boundary, and real Order-first fulfillment authorization service in both lock-acquisition orders. The dedicated workflow `.github/workflows/log-918-checkout-store-lock-graph.yml` is manual-only, accepts only `log-918-four-real-path-races`, uses disposable PostgreSQL 18/PostGIS, and runs exactly six labels (four new plus two direct regressions). It captures the test log, per-race blocker evidence, consolidated JSON and SHA-256 manifest.

No tests, Django commands, SQL, database connections, migrations or workflow runs were executed during implementation. Do not dispatch yet. Obtain separate explicit owner approval for the exact six-label workflow input. The four real-path cases target READ COMMITTED only; the existing REPEATABLE READ case is helper-level. StoreAdmin's HTTP confirmation UI, production DB roles/isolation and deployment remain outside this qualification. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved slices.


## LOG-918 handoff — failed first run; harness correction merged, runtime re-approval pending

The one explicitly approved dispatch completed as [run 49099715834](https://github.com/reza-7367/LOGISTICS/actions/runs/49099715834). PostgreSQL/PostGIS setup and migrations passed; the two existing Store lifecycle regression cases passed. All four new real-path cases timed out before their expected Store-lock acquisition events. Their records are INCONCLUSIVE and show no proven blocker/wait graph. PostgreSQL logged SQLSTATE 40001 for a Store SELECT FOR UPDATE.

Static source review found that `CheckoutStoreLockGraphConcurrencyTests` inherited `CheckoutDeliveryBase` → `BaseCase(TestCase)` while using separate worker-thread DB connections. The correction is to use `TransactionTestCase` with committed fixtures. PR [#62](https://github.com/reza-7367/LOGISTICS/pull/62) implements that and improves worker-error diagnostics; it was merged as `a40ab3887293ff06aa5e6adc0061dc2d5b3791c9` and has not been runtime-tested.

Do not rerun the failed workflow or dispatch another run yet. The prior one-time approval is consumed. Request a new explicit owner approval for the exact six-label manual workflow before another dispatch. Detailed record: [LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md](LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md). No production DB/config/deployment access was performed.


### LOG-918 latest runtime handoff
Run https://github.com/reza-7367/LOGISTICS/actions/runs/49125694733 qualified the two Store/Admin READ COMMITTED races and passed both existing lifecycle regressions. The two Order-first authorization cases failed before lock setup with missing make_order() on the direct TransactionTestCase class. PR #63 restored the helper and merged as 92ae5641a22556d688f0033ba326fba44fe6fd1f. No runtime test was run for PR #63. Only two of four real-path races are currently qualified; obtain a new explicit owner approval for the exact six-test manual workflow before the next dispatch. Artifact ID 16680847693; ZIP SHA-256 7ee1c12820c63a9618b3bd265a7b3321a347914068dc7281c624367787ef56fd.

## LOG-918 handoff — successful bounded runtime qualification

Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282) passed all six exact allowlisted tests on main commit `531f60a6975c94f998af719732231470085db459`, using disposable PostgreSQL 18.6/PostGIS. All four real-path races passed with distinct backend PIDs, READ COMMITTED isolation, the expected blocker observed via `pg_blocking_pids()`, and `Lock/transactionid` wait evidence. Both Store/Admin interleavings and both Checkout/Order-first authorization interleavings are now qualified at READ COMMITTED; no deadlock occurred. Both Store lifecycle regressions passed, including the helper-level REPEATABLE READ test (which does not qualify the four real paths at REPEATABLE READ).

Artifact ID `16681910768`, ZIP SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`. See `LOG-918_IMPLEMENTATION_STATUS.md` and `LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md` for detailed records. Remaining exclusions: full StoreAdmin HTTP confirmation UI, real-path REPEATABLE READ, production DB roles/configuration, exhaustive global lock graph and production deployment. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices.


## LOG-921 runtime evidence review and harness correction — 2026-12-14

The first owner-run manual workflow, [run 49157009578](https://github.com/reza-7367/LOGISTICS/actions/runs/49157009578), reproduced a real PostgreSQL two-backend deadlock: SQLSTATE `40P01`; UserAdmin/Django Collector backend PID 164 and ownership-transfer backend PID 165 formed reciprocal transaction-lock waits. This establishes the C4/S.3 deadlock for the controlled disposable PostgreSQL 18.6 / READ COMMITTED schedule. The workflow itself was red and its evidence package was incomplete because both focused test methods failed in post-schedule harness assertions; therefore the two-test workflow/evidence contract is not yet qualified.

The two test-only corrections were merged in [PR #67](https://github.com/reza-7367/LOGISTICS/pull/67), merge commit `a692c043a503f2e4eb70fc607639d5bf3cacc781`: (1) worker cleanup now checks only the two worker backend PIDs; the observer PID is the still-open test-runner connection and must not be required to close before TransactionTestCase teardown; (2) the negative control identifies the protected Store by its Django model label and primary key from raw `NestedObjects.protected` instances, rather than comparing localized/display-formatted strings. Production Admin, service, model, migration, schema and workflow scope are unchanged. No test, Django command, SQL, database connection or Actions workflow was run while preparing this correction.

**Disposition:** C4/S.3 deadlock = PROVEN for the exact observed controlled schedule. Test harness / structured artifact validation = OPEN pending a new separately approved manual run. The prior run is historical proof, not a passing workflow. No remediation has been implemented or authorized by this test-only correction. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved narrow slices.

**Current next action:** review PR for the two test-only corrections. After merge, request explicit owner approval for the exact manual workflow input `log-921-c4-user-delete-ownership-transfer`; do not run it automatically.


## LOG-921 latest runtime handoff — run 49233228242

Run [49233228242](https://github.com/reza-7367/LOGISTICS/actions/runs/49233228242) completed on main commit 2e3f406232684f5965cd89a1e18424a4e833ea95 with workflow conclusion FAILURE. Setup, source-manifest verification, migrations and artifact upload passed. The race case passed and PostgreSQL 18.6 logged a reciprocal two-backend deadlock with SQLSTATE 40P01 (PID 146 ownership transfer; PID 145 real UserAdmin Collector delete). This is a second independent runtime proof for the exact controlled READ COMMITTED schedule.

The transfer-first negative control failed at accounts/tests_log921.py:559. The test removes the target OWNER membership to isolate Store.vendor=PROTECT, but then incorrectly asserted that this removed membership existed after the Admin POST. The Collector identity assertion also failed. Artifact ID 16726003608, SHA-256 b21c9b2693495410c32afd121f6f2c9669b130b1ed88aaefa985645103ebf047; one of two expected records was present and evidence_complete=false.

PR [#69](https://github.com/reza-7367/LOGISTICS/pull/69) has been merged as 6a91ac7aa7ba331fb7e7d2744f94cfda2960a7a6. It fixes the contradictory membership expectation, compares concrete-model identity labels and adds diagnostic context. Test-only change; not yet runtime-validated. Do not dispatch another run until a new explicit owner approval is received for the exact input log-921-c4-user-delete-ownership-transfer. No production remediation has been implemented. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside approved slices.


## LOG-922 — current handoff: Logistics-first focus (2026-12-14)

The owner approved a Logistics-first scope. Continue work on the logistics domain's end-to-end order-to-delivery flow. Treat Accounts and Stores as existing contracts; read-only review and the minimum integration changes needed for Logistics acceptance are allowed. Do not redesign Accounts/Stores internals or pursue general user deletion, store ownership-transfer, or lifecycle remediation in this project.

LOG-921 C4/S.3 remains proven for its exact controlled UserAdmin-delete versus ownership-transfer schedule. Its remediation is deferred to future PinMarket Accounts/Stores work unless a concrete direct Logistics blocker is reproduced. Do not describe the finding as fixed or harmless. Continue analyzing Logistics-owned locks and any cross-domain effects that directly affect Logistics.

**Recommended next work package:** produce a focused end-to-end order-to-delivery acceptance map: actors, state transitions, domain ownership, service entry points, invariants, failure/recovery transitions, and exact acceptance criteria. Use this map to prioritize existing gaps in Recovery, Pickup/Custody and DeliveryProof before expanding Geo/tracking, returns, and operational exceptions. No test, Django command, SQL, database connection, workflow dispatch, production or deployment action is authorized by this scope decision; each remains subject to separate exact-scope approval.
