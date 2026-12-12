# LOG-901 Run #5 — C3/S.2 Deadlock Proof Audit

**Date:** 2026-12-12  
**Repository:** `reza-7367/LOGISTICS`  
**Branch / commit tested:** `main` / `6d591b59b959ce6b5ca82c61a6237394aebc958f`  
**Workflow:** `.github/workflows/wp02-log901-c3-store-delete-membership.yml`  
**Run:** [49018745720](https://github.com/reza-7367/LOGISTICS/actions/runs/49018745720), attempt 1  
**Job:** `150775022926`  
**Artifact:** [16635347343](https://github.com/reza-7367/LOGISTICS/actions/runs/49018745720/artifacts/16635347343)  
**Artifact SHA-256:** `ee38760aaac42c3b35a8cc609c1f57d32ae7e3eeec29cda0fb4add6cb6b74a0b`

## 1. Final classification

<badge>DEADLOCK_REPRODUCED</badge>

**C3/S.2 is now proven for the exact tested interleaving:** the real Django StoreAdmin deletion/Collector and the real `add_store_member` service formed a reciprocal transaction-lock wait on the pinned job-local PostgreSQL 18 disposable schema. PostgreSQL detected the cycle and raised SQLSTATE `40P01`. The finalizer independently confirmed both backend PIDs in the PostgreSQL server deadlock log, the worker SQLSTATE, and successful cleanup. Its final report records:

- `outcome = DEADLOCK_REPRODUCED`
- `deadlock_proven = true`
- `overall_audit_passed = true`
- `cleanup_passed = true`

The GitHub Actions Job conclusion is `success`: this means the experiment and evidence acceptance completed successfully. The application membership operation itself was the transaction selected as PostgreSQL's deadlock victim and raised `40P01`.

## 2. Preconditions and environment

- Required `main` ref and pinned source/schema baseline passed.
- Python setup, dependencies, compile and Django bootstrap checks passed.
- Disposable PostgreSQL service: `postgis/postgis:18-3.6`; server version in log: PostgreSQL 18.6.
- Database: `test_pinmarket_wp02_e1_disposable`, job-local only.
- Exactly the pinned A4 51 application migrations were applied; manifest SHA-256: `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.
- The guarded harness support migration `admin.0001_initial` added only `django_admin_log`. Evidence asserts the 51 application migration count remained unchanged, the migration plan was exactly that one support migration, the only added table was `django_admin_log`, and no tables were removed.
- Exact Collector preview passed: one `stores.Store`, one `stores.StoreMembership`, no protected objects, no missing permissions, and no unexpected fast-delete objects.

## 3. Observed schedule and lock cycle

The two independent PostgreSQL backends were:

- Admin / real StoreAdmin request: PID **178**
- Membership service / real `add_store_member`: PID **179**

Observed order:

1. The real StoreAdmin Collector issued the actual OWNER membership DELETE. The observer recorded `rowcount = 1` for membership ID 1, and the statement returned while the Admin transaction remained open.
2. The membership-service worker acquired the Store row lock.
3. The service entered the real `_require_owner()` path and attempted its `SELECT ... FOR UPDATE` on the OWNER membership row.
4. PostgreSQL wait-graph observation proved PID 179 was waiting for PID 178 (membership row / transaction dependency).
5. Only after recording that first edge, the harness released the Admin Collector barrier.
6. The Admin Collector proceeded to `DELETE FROM stores_store WHERE id IN (1)` and PostgreSQL wait-graph observation proved PID 178 was waiting for PID 179 (Store row / transaction dependency).
7. PostgreSQL detected the reciprocal cycle. PID 179's membership service raised `OperationalError` with SQLSTATE `40P01`; the real Admin request completed with HTTP 302.

The two independently sampled wait edges were:

| Edge | Waiter | Blocker | Observed statement |
|---|---:|---:|---|
| Membership waits for Admin transaction | 179 | 178 | OWNER membership `SELECT ... FOR UPDATE` |
| Admin Collector waits for Membership transaction | 178 | 179 | `DELETE FROM stores_store WHERE id IN (1)` |

The server log explicitly states:

- Process 179 waits for a ShareLock on transaction 878; blocked by process 178.
- Process 178 waits for a ShareLock on transaction 880; blocked by process 179.
- `ERROR: deadlock detected`.
- Both process IDs and both SQL statements are included in the server deadlock DETAIL.

This meets the proposal's strict proof gate: reciprocal wait graph + SQLSTATE `40P01` + server-log DETAIL naming both PIDs.

## 4. Worker outcomes and cleanup

- Admin request: HTTP 302; `membership_delete_seen = true`.
- Membership worker: SQLSTATE `40P01`, raised inside the real `add_store_member()` call at `_require_owner()`.
- Finalizer: `server_deadlock_log_pids = [178, 179]`; `server_log_contains_deadlock_detected = true`; `worker_sqlstates = ["40P01"]`.
- Cleanup gate: passed. Final report records the StoreMembership count as zero in the disposable fixture after the Admin deletion completed; no residual experiment backend was reported.
- PostgreSQL service container and job network were stopped and removed by the Actions job.
- All **11** entries in the artifact's internal `SHA256SUMS` manifest were independently verified.
- Downloaded ZIP SHA-256 matches GitHub's artifact digest exactly: `ee38760aaac42c3b35a8cc609c1f57d32ae7e3eeec29cda0fb4add6cb6b74a0b`.

## 5. What this proves — and what it does not

**Proven:** the exact real StoreAdmin/Collector + real `add_store_member` interleaving, on the pinned application schema plus the one guarded disposable Admin support table, can produce a PostgreSQL deadlock. The observed lock order is:

- Admin: delete OWNER membership (uncommitted) → delete Store.
- Membership service: lock Store → lock OWNER membership.

This is a concrete C3/S.2 deadlock, not merely a potential cycle.

**Scope limits:** one exact fixture, one deterministic schedule, the pinned source/migration closure, and PostgreSQL 18.6. This does not establish that every Store deletion or membership operation deadlocks, quantify production frequency, prove every deployment's schema/version behaves identically, or establish that a production incident has occurred. It does not itself authorize application changes, broad implementation, schema changes, or production operations.

## 6. Gate updates and next decision

- C3/S.2: **DEADLOCK PROVEN for the tested interleaving**; move from OPEN / NOT CLASSIFIED to **PROVEN CANDIDATE CYCLE — REMEDIATION DESIGN REQUIRED**.
- C4/S.3: remains **DEFERRED** pending a separate owner decision and C3 remediation/design review; this run says nothing about C4.
- C2 and O1 remain independently gated and unchanged.
- Physical Design Freeze remains **NO**.
- Global Implementation Authorization remains **NO-GO** outside separately approved narrow slices.
- No fifth-run retry is needed or authorized. The one approved fifth run completed and its authorization is consumed.
- No application code, models, production settings, application migrations, production schema, or triggers were changed by this experiment. No remediation was implemented in this run.

## 7. Files and execution record

Artifact files include the run context, A4 manifest, Admin support-migration evidence, fixture, Collector preflight, harness log, finalizer log, final JSON report, PostgreSQL service log, and checksum manifest.

No additional test, Django command, SQL operation, or workflow dispatch was run during this post-run review. The only post-run operations were downloading and inspecting the completed GitHub Actions logs/artifact and verifying archive/internal SHA-256 digests.
