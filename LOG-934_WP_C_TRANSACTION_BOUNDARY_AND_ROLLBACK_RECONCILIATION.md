# LOG-934 — WP-C Transaction Boundary, Lock Retention and Rollback Reconciliation

Status: **OWNER-APPROVED ARCHITECTURE DECISION (LOG-935) — NOT IMPLEMENTATION AUTHORIZATION**.
Date: 2026-12-16.
Base: `main` @ `3dfba36bb81dbb251bb8ad7e6c662ef575a74529` (LOG-933 merged).
Scope: WP-C Mission Planning persistence design and its WP-D orchestration boundary only.

> **Authority:** This document reconciles the transaction/savepoint and lock-retention descriptions in LOG-930 §5.1 and LOG-931 §10. It does not reopen owner-approved D-1..D-13, O-01..O-12 or LOG-929 U-1..U-9. Where this document explicitly supersedes earlier transaction-boundary wording, this reconciliation is the current owner-approved architecture decision (LOG-935, D-14..D-17), while implementation and Physical Design Freeze remain unauthorized. No code, migration, SQL, test, CI, workflow, command or deployment is authorized or performed by this document.

## 1. Executive finding

The previous descriptions were internally inconsistent:

- LOG-930 §5.1 placed actor/membership locks, Shipment locks and C1 before the nested savepoint, while also saying the savepoint encloses admission and Mission creation.
- LOG-931 §10.3–10.4 described Shipment locks as acquired inside a rolled-back savepoint and therefore released before rejected Evidence insertion.
- LOG-931 §10.1 and LOGISTICS_ARCHITECTURE.md used different descriptions of the target lock prefix and transaction owner.

The conflict is material. PostgreSQL releases row locks acquired after a savepoint when that savepoint is rolled back; locks acquired before it remain held by the outer transaction. The implementation must not rely on both descriptions simultaneously.

**Recommended single model:** the orchestration operation in WP-D owns one outermost transaction at PostgreSQL READ COMMITTED. It acquires A0-U, A0-M, then the complete Shipment set B in ascending PK order **before** entering the admission/creation savepoint. The savepoint contains admission checks, C1 Mission/Manifest creation and any nested atomic block used by the existing Mission service. On an explicitly classified ambiguous-data result, the savepoint rolls back; A0 and B locks remain held. The service then writes the rejected Planning Record and Evidence from the captured in-memory observations in the still-open outer transaction and returns a structured rejection result. The outer transaction commits normally; only after commit may the HTTP layer return the 409 response.

This model avoids relying on a post-savepoint re-acquisition of Shipment locks for Evidence FK writes. It also makes the intended relationship between D-12 and the future WP-D orchestration explicit.

## 2. Canonical transaction ownership and sequence

### 2.1 Ownership

- **WP-C owns the persistence schema:** Planning Record, Evidence, constraints and migration 0016.
- **WP-D owns the orchestration operation and its outer transaction:** authorization, lock acquisition, admission, Mission creation, rejection audit persistence and commit boundary.
- The D-12 isolation requirement applies to this single WP-D orchestration transaction that uses WP-C persistence. It does not mean the WP-C model module or Readiness Port starts a transaction.
- The orchestration entry point must own the outermost transaction. If called inside an existing transaction, or if READ COMMITTED cannot be established before the first database operation, it fails closed with no partial effect.
- The view must not wrap this operation in an enclosing transaction. It maps the returned result to HTTP only after the orchestration transaction has exited successfully.

### 2.2 Canonical phase order

`A0-U → A0-M → replay-key lookup → B → exact replay verification / savepoint { admission + C1 creation } → rejection/success finalization → outer commit`

1. **A0-U:** lock and refresh the actor Accounts User row; verify active state under lock.
2. **A0-M:** lock the applicable Logistics Operations Membership row(s) in the established deterministic order; revalidate role and permission under lock. This phase is required for the privileged Operations actor, not ordinary Courier authority.
3. **Preliminary replay lookup (D-18):** after the authority locks, look up a candidate CREATED Planning Record by `(locked actor, client_idempotency_key)`. This is not yet a replay result and must not return before B.
4. **B and exact replay verification:** resolve the complete requested Shipment set, lock it with `select_for_update().filter(pk__in=...).order_by("pk")`, and verify that the locked set exactly matches the resolved set. Keep the requested manifest order separately as `position`. After B, compare the candidate's versioned request fingerprint and exact ordered manifest snapshot/digest. Return an exact replay only after this comparison; a changed request is an ordinary idempotency conflict.
5. **Savepoint:** run the explicit admission checks, readiness evaluation, SI-2/SI-3 and C1 Mission/Manifest creation. The existing `create_mission_with_manifest` currently has `@transaction.atomic`; when called from this operation it must be treated as a nested savepoint, and its unordered Shipment query must only re-lock rows already held in B. WP-D must verify this behavior and avoid allowing the helper to become an alternate transaction owner.
6. **Successful path:** retain the created Mission and sealed Manifest; write the CREATED Planning Record and Evidence in the outer transaction using captured values; commit.
7. **Ambiguous-data path:** catch only the dedicated ambiguity exception outside the savepoint, after rollback. A0 and B locks remain held. Write the REJECTED_AMBIGUOUS Planning Record and Evidence from captured in-memory values; return a structured rejection result; commit.
8. **Other failures:** ordinary business rejection follows its documented non-audited mapping. ReadinessSourceUnavailable, unexpected exceptions, integrity failures not explicitly classified as idempotency races, and commit failures abort the outer transaction. They must not be converted into audited ambiguity.

### 2.3 Savepoint lock-retention table

| Lock / row | Acquired | After admission savepoint rollback |
|---|---|---|
| Actor User (A0-U) | Before savepoint | Retained |
| Operations Membership (A0-M) | Before savepoint | Retained |
| Complete Shipment set (B) | Before savepoint | Retained |
| Newly inserted Mission / Manifest rows (C1) | Inside savepoint | Rolled back; their locks/rows do not survive |
| Planning Record / Evidence rejection rows | After rollback, in outer transaction | Persist if and only if outer commit succeeds |

The savepoint boundary is therefore deliberate: it rolls back tentative Mission/Manifest creation, not the actor, membership or Shipment serialization locks needed to persist the rejection audit consistently.

## 3. Evidence persistence and PostgreSQL foreign keys

### 3.1 Required invariant

Rejected Evidence is written only after the admission savepoint has rolled back and only while the same outer transaction still holds A0 and B. Evidence values come from the captured Shipment and Readiness Port observations; do not re-read mutable source state to reconstruct the rejected attempt.

The `shipment` FK therefore refers to a Shipment whose row lock was acquired before the savepoint and remains held. The `actor` FK refers to the User row held in A0-U. The `planning_record` FK refers to a row inserted in the same outer transaction.

### 3.2 Deferred constraints and commit behavior

The repository's architecture audit records that existing Logistics foreign keys were observed as `DEFERRABLE INITIALLY DEFERRED` in the local PostgreSQL catalog. That observation is not, by itself, proof of the exact DDL generated for the proposed migration 0016 or for every new FK.

Accordingly, the implementation design must not assume that an FK check occurs only at INSERT time. It must explicitly inspect the generated migration SQL / PostgreSQL catalog for each new FK and record whether it is immediate or deferred.

If a new FK is deferred, its validation may occur at outer commit. Under the recommended model, the referenced actor and Shipment rows remain locked by the same outer transaction through commit; newly inserted Planning Record and Mission rows are also part of that transaction. The FK validation is not a reason to release and reacquire B after savepoint rollback.

**No claim is made here that the full wait graph is deadlock-free.** FK checks, unique indexes, triggers and concurrent writers remain part of WP-D's lock-graph review. Any generated DDL that differs from the intended assumption must be reconciled before implementation approval.

### 3.3 Evidence write ordering

- Preserve caller manifest order in `position`.
- For deterministic database writes, insert Evidence rows in ascending Shipment PK order, independently of `position`.
- Write the Planning Record before its Evidence rows.
- Do not use insertion order as a substitute for explicit row locking.
- Do not issue a late Shipment lock after entering a later phase.

The ascending-PK insert order is a deterministic write discipline, not proof that deferred FK validation itself runs in that order.

## 4. READ COMMITTED and the operation boundary (D-12 clarification)

D-12 remains unchanged: PostgreSQL READ COMMITTED applies only to the Mission Planning orchestration transaction; global Django DATABASES settings and other modules remain untouched.

For clarity, the transaction is **started and owned by the WP-D orchestration service**, not by the WP-C model layer, migration or Stores Readiness Port. The isolation setting must be applied before the first query or database operation in that outer transaction. The exact Django/PostgreSQL mechanism remains an implementation-design task.

The Stores Readiness Port remains read-only, non-locking, transaction-free and makes no standalone isolation guarantee. READ COMMITTED does not freeze Store readiness until commit. O-12 offer-time revalidation and the final Pickup/Handover checks remain independent gates.

## 5. Error and commit semantics

| Condition | Outer transaction | Persisted audit | HTTP/result |
|---|---|---|---|
| Explicit ambiguous source data | Savepoint rollback only; outer transaction continues | Rejected Record + Evidence, if outer commit succeeds | Return structured rejection; HTTP 409 after commit |
| Valid admission / Mission creation | Commit success path | CREATED Record + Evidence | Success after commit |
| NOT_READY / NOT_RECORDED / AUTHORIZATION_NOT_ACTIVE or other ordinary business rejection | No ambiguous audit; follow explicit business rejection path | None | Existing approved business mapping |
| ReadinessSourceUnavailable | Full outer rollback | None | 503 |
| Unexpected error / unclassified IntegrityError | Full outer rollback | None | 503 or existing safe error mapping; never classify as ambiguity |
| Deferred FK or other commit failure | Commit fails; transaction rolls back | No durable audit claim | 503; response must not claim a record exists |

The service must return a structured result from inside the transaction and the HTTP layer must send the response only after the transaction exits. Do not raise a DRF APIException from inside an enclosing atomic block to represent a successfully persisted rejection.

## 6. Reconciliations required in source documents

The following targeted source-document corrections have been applied on the LOG-934 review branch and verified:

1. **LOG-930 §5.1:** clarify that A0-U, A0-M and B are acquired in the outer transaction before the savepoint; C1 creation is inside the savepoint. Remove the implication that B is acquired inside the savepoint.
2. **LOG-931 §10 items 3–5:** supersede the statement that Shipment locks are released by savepoint rollback and that Evidence FK checks reacquire B without the earlier FOR UPDATE. Under this model B is acquired before the savepoint and remains held. Retain the caveat that FK deferral and commit checks must be verified against migration 0016's actual DDL.
3. **LOG-931 §10.1 and §11 acceptance criterion 12:** describe the D-12 transaction as the WP-D Mission Planning orchestration transaction using WP-C persistence; do not assign transaction-start ownership to the WP-C schema/model layer. The acceptance criterion must use the same proposed WP-D owner while preserving D-12's already-approved READ COMMITTED and fail-closed constraints.
4. **LOGISTICS_ARCHITECTURE.md:** update the `MISSION_PLAN_CREATE` prefix to `A0-U → A0-M → replay-key lookup → B → exact replay verification / savepoint { admission + C1 }` and state that the savepoint encloses admission/C1 creation while A0 and B remain held through rejection-audit persistence. This is a target design, not a statement about current code.
5. Keep existing source-confirmed facts distinct from target design: current Mission service still has its own `@transaction.atomic` plus an inner atomic block, current Shipment lock query is not explicitly ordered, the preliminary idempotency-key lookup precedes B while exact replay verification follows B, and A0-U/A0-M are not implemented. LOG-936 confirms there is no WP-D route/caller, no D-12 isolation setup, and no WP-C migration 0016. WP-D must reconcile those facts without claiming they are already fixed.

## 7. Remaining qualification gates before Physical Design Freeze

The recommended transaction/savepoint model resolves the documentary contradiction, but it does **not** by itself justify Physical Design Freeze. The following must be qualified before a freeze decision:

- Review the exact WP-D call graph and prove no request middleware, view, decorator or caller opens an outer transaction before the isolation-setting boundary.
- Define and review the exact READ COMMITTED setup mechanism and its fail-closed behavior, including the first-query rule.
- Confirm the exact SQL lock target for A0-U and A0-M and the deterministic Membership lock order.
- Confirm B resolves the full set before locking, locks exactly that set in ascending PK order, and retains those locks outside the savepoint.
- Reconcile the existing nested-atomic Mission helper and its unordered re-lock query with the prelocked B set; do not alter global Mission behavior without a bounded compatibility review.
- Inspect generated migration 0016 SQL and catalog semantics for every FK, unique index and check constraint; document immediate/deferred behavior and commit-time waits.
- Review all unique-index and FK wait edges for both CREATED and REJECTED_AMBIGUOUS paths.
- Specify the idempotency-race savepoint separately so an IntegrityError cannot poison the outer transaction or be mistaken for ambiguous data.
- Specify rollback behavior for failures during Planning Record/Evidence insertion and at outer commit.
- Reconcile the lock crosswalk and acceptance criteria in LOGISTICS_ARCHITECTURE.md and LOG-931.
- Keep the adversarial two-transaction specification and targeted runtime validation as separately authorized WP-D work; no test/CI execution is authorized by this design review.

## 8. Decision status

- D-1..D-13: preserved; not reopened except D-12's earlier transaction-owner wording, superseded narrowly by D-14; its READ COMMITTED requirement remains unchanged.
- D-14..D-17: owner-approved in LOG-935.
- D-18: owner-approved in LOG-937; actor-scoped operator client key, private generated Mission key, legacy global Mission-key behavior preserved, candidate lookup before B and exact replay verification after B.
- O-01..O-12 and LOG-929 U-1..U-9: preserved; not reopened.
- Transaction/savepoint reconciliation: **owner-approved architecture decision (LOG-935 / D-14..D-17)**; source-document reconciliation completed on the LOG-934 review branch.
- D-18 idempotency reconciliation: **owner-approved architecture decision**; documented in LOG-937 and applied to this phase-order description.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO**.
- WP-C implementation: **not authorized**.
- WP-D/WP-E: not started.
- Code, migration 0016, SQL, tests, CI, workflows, commands and deployment: **not changed or run**.
- Logistics implementation progress: **40%**; documentation work does not increase implementation progress.

## 9. Review references

- `LOG-930_MISSION_PLANNING_RECORD_AND_REJECTION_AUDIT_DESIGN.md` §§5.1–5.4.
- `LOG-931_WP_C_PHYSICAL_DESIGN.md` §§6.5, 10, 10.1, 11 and 13.
- `LOG-929_STORES_READINESS_READ_PORT_CONTRACT_DESIGN.md` §§9.1 and 14.4.
- `LOGISTICS_ARCHITECTURE.md` §2 writer-to-phase crosswalk and the confirmed remaining gaps.
- LOG-933 merged on `main` at `3dfba36bb81dbb251bb8ad7e6c662ef575a74529`.
