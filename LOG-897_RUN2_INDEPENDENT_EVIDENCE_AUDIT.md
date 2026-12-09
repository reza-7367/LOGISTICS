# LOG-897 — Run #2 independent evidence audit

**Date:** 2026-12-09  
**Run:** [48401582088](https://github.com/reza-7367/LOGISTICS/actions/runs/48401582088) (manual workflow_dispatch, run #2)  
**Commit:** `01647ed5b18705509ae2a7c214e55636469ff46f`  
**Job:** `148652475114` — all steps completed successfully  
**Artifact:** `wp02-log897-membership-return-inspection-evidence`, ID `16333640773`  
**Artifact ZIP SHA-256:** `b153eb4ea28e7619145d454d19c48bab3053c21c845209ab13829f2c7de43b7f`

## 1. Disposition

Run #2 is **PASS for the two exact controlled membership interleavings and the read-only return-inspection SQL/EXPLAIN audit**. The report sets `overall_audit_passed=true`, `overall_cleanup_passed=true`, and `deadlock_proofs=true` for both membership cases.

This is materially different from Run #1: both real Checkout requests reached the successful payment redirect, both real membership service paths ran, and PostgreSQL independently recorded reciprocal transaction waits followed by `40P01`. This does **not** establish natural production frequency or reachability: the harness deliberately stages the deferred Order.user FK check IMMEDIATE then DEFERRED before VendorOrder INSERT, earlier than its natural COMMIT timing.

## 2. Environment and artifact integrity

- Branch `main`; source commit exactly `01647ed5b18705509ae2a7c214e55636469ff46f`.
- PostgreSQL 18.6 / PostGIS 3.6.4; disposable database `test_pinmarket_wp02_e1_disposable`.
- Exactly 51 pinned A4 migrations applied; manifest SHA-256 `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.
- Artifact ZIP SHA-256 verified against GitHub artifact digest.
- All seven payload files match `SHA256SUMS`; manifest, case reports, logs and run context were independently hashed.
- Job, artifact upload, PostgreSQL service shutdown and cleanup completed successfully.

## 3. Case A — real Checkout + add_store_member

**Outcome:** `DEADLOCK_REPRODUCED_CONTROLLED_INTERLEAVING`.

- Checkout PID 199 / transaction 871; member-service PID 201 / transaction 872.
- Real Checkout returned HTTP 302 to `/orders/payment/1/`; deferred User FK staging succeeded.
- The actual `add_store_member` service was invoked for the same buyer User.
- Independent User and Store `FOR UPDATE NOWAIT` probes both returned SQLSTATE `55P03`.
- At the captured wait graph, Checkout was blocked by PID 201 and member service by PID 199; both waited on transaction IDs.
- PostgreSQL log records `deadlock detected`; member worker received SQLSTATE `40P01`.
- Both worker threads finished; no residual experiment backends; `cleanup_passed=true`.

## 4. Case B — real Checkout + reactivate_store_member

**Outcome:** `DEADLOCK_REPRODUCED_CONTROLLED_INTERLEAVING`.

- Checkout PID 215 / transaction 875; member-service PID 217 / transaction 876.
- Real Checkout returned HTTP 302 to `/orders/payment/2/`; deferred User FK staging succeeded.
- The actual `reactivate_store_member` service was invoked for the same buyer User.
- Independent User and Store `FOR UPDATE NOWAIT` probes both returned SQLSTATE `55P03`.
- Captured reciprocal wait graph: Checkout blocked by PID 217 and member service blocked by PID 215.
- PostgreSQL log records `deadlock detected`; member worker received SQLSTATE `40P01`.
- Both worker threads finished; no residual experiment backends; `cleanup_passed=true`.

**Interpretation:** these are two independent, PostgreSQL-confirmed deadlocks for the exact staged schedules. They substantiate the source-level reverse-lock concern for both services. They do not prove that the same interleaving occurs spontaneously in production, nor estimate its frequency.

## 5. Return-inspection SQL/EXPLAIN audit

The corrected read-only audit succeeded. It compiled the actual joined ORM query inside `transaction.atomic()` and executed plain `EXPLAIN (FORMAT JSON, VERBOSE, COSTS, SETTINGS)`; `EXPLAIN ANALYZE` was disabled. No inspection service call or runtime row-lock observation was performed.

- SQL SHA-256: `044c1ec219c82b0f504df719bdfba56e32c3e2a0567fdd99114a4a3727acb103`.
- Joined models: `StoreReturnReceipt`, `Store`, `VendorOrder`, `VendorOrderFulfillmentAuthorization`.
- Plan root includes PostgreSQL `LockRows`; the generated SQL uses unrestricted `FOR UPDATE` (no `OF` restriction) over the joined query.
- Parent `Order` is not explicitly joined: `parent_order_explicitly_joined=false`.

This confirms the SQL/plan shape, not which physical rows were actually locked in a live service transaction or the lock acquisition order. The earlier conclusion remains: an Order-first writer may encounter one-way blocking behind joined rows, but without an inspection→Order reverse wait this alone is not a reciprocal deadlock. A separate disposable runtime lock-footprint/serialization observation would be needed to qualify that behavior.

## 6. Scope, limits and governance

- No application source, ORM behavior, model, migration, production setting, schema or trigger was changed by this run.
- No Full Suite, production database, deployment or remediation was performed.
- LOG-897 membership proof is accepted only for the two exact controlled schedules described above.
- O1 remains **PARTIALLY MAPPED / OPEN**; this run closes only these two bounded membership evidence slices.
- Return-inspection runtime row-lock footprint and one-way serialization remain **OPEN**.
- C3/C4 deletion/cascade review remains separate/open.
- Physical Design Freeze = **NO**.
- Global Implementation Authorization = **NO-GO** outside separately approved narrow slices.

## 7. Run #1 relationship

Run #1 [48350453240](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240) remains a genuine failed/inconclusive historical run and is not overwritten. Its root causes were addressed in the merged harness correction; Run #2 now supplies the missing evidence. See [LOG-897_RUN1_FAILURE_AUDIT.md](LOG-897_RUN1_FAILURE_AUDIT.md).
