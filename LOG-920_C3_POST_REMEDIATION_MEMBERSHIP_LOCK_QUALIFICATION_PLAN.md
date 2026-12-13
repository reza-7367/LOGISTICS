# LOG-920 — C3/S.2 Remediation Source Audit and Runtime Qualification Plan

**Date:** 2026-12-13  
**Repository:** `reza-7367/LOGISTICS`  
**Reviewed baseline:** `main` at `89aaff22cf630fd87c8a71be438c4f2c6c77efd7`  
**Scope:** read-only source audit and narrowly scoped post-remediation qualification plan.  
**Status:** REMEDIATION ALREADY IMPLEMENTED ON MAIN / C3-SPECIFIC POST-FIX RUNTIME QUALIFICATION OPEN.

## 1. Executive conclusion

The LOG-902 Store-first remediation is no longer merely a proposal: the relevant implementation is already present on current `main` through LOG-915.

- `StoreAdmin.delete_model()` and `StoreAdmin.delete_queryset()` both delegate to `stores.lifecycle.delete_stores()`.
- `delete_stores()` starts an atomic transaction on the selected database alias, normalizes/deduplicates IDs, locks every selected Store in ascending PK order with `SELECT ... FOR UPDATE`, rejects missing selected rows, rejects the entire set if any selected Store has any `VendorOrder`, and only then invokes Django Collector deletion.
- Membership writers such as `add_store_member()` acquire the same Store `FOR UPDATE` lock through `_lock_store()` before locking the OWNER membership row.

This aligns the two paths at the Store serialization point and removes the specific reverse StoreMembership/Store lock prefix that produced LOG-901 Run #5's deadlock, provided all relevant operations use the same database and the supported deletion callbacks continue to route through the service.

**Important distinction:** source conformance and the LOG-918 Checkout-vs-StoreAdmin runtime results do not independently qualify the original C3 pair after remediation. The existing lifecycle race tests exercise the order-writer/delete helper pair; LOG-918 exercises Checkout/delete. Neither is a post-fix, two-connection execution of real `add_store_member()` against the real StoreAdmin deletion callback. C3's exact post-remediation membership pair therefore remains runtime-unqualified.

## 2. Source facts at the reviewed baseline

### 2.1 StoreAdmin entry points

In `stores/admin.py`:

- `delete_model(request, obj)` calls `delete_stores(store_ids=[obj.pk], using=obj._state.db)`.
- `delete_queryset(request, queryset)` calls `delete_stores(store_ids=..., using=queryset.db)`.
- The bulk `response_action()` path wraps the confirmed `delete_selected` operation in an atomic block. The current repository settings define one default PostGIS database and no database router; the alias behavior should be revisited before any future multi-database deployment.

The default Django Collector remains responsible for cascade/protect behavior after the Store lock and history gate. No membership row is manually deleted before acquiring the Store lock.

### 2.2 Shared deletion service

In `stores/lifecycle.py`, `delete_stores()`:

1. chooses the supplied alias (or the Store write router);
2. opens `transaction.atomic(using=alias)`;
3. sorts and deduplicates selected IDs;
4. locks all extant Store rows in ascending PK order with `select_for_update()`;
5. fails closed if any selected Store disappeared;
6. checks for any `VendorOrder` among the selected Stores, independent of status/payment/age, and rejects the whole operation if history exists;
7. performs one queryset Collector deletion for exactly the selected IDs.

The all-or-nothing VendorOrder rule implements LOG-904-D1. A C3 concurrency fixture intended to reach Collector must therefore contain **zero VendorOrder rows** and no PROTECT dependants; otherwise the business-data guard correctly stops before Collector.

### 2.3 Membership writer

In `stores/services.py`:

- `_lock_store()` re-fetches the Store using `select_for_update()`.
- `_require_owner()` then locks the active OWNER `StoreMembership`.
- `add_store_member()` follows that order before target-user/membership work.

The relevant common prefix is now:

```text
StoreAdmin deletion:
    Store FOR UPDATE
    -> VendorOrder history guard
    -> Django Collector deletes StoreMembership
    -> Store delete

Membership writer:
    Store FOR UPDATE
    -> OWNER StoreMembership FOR UPDATE
    -> target-user / target-membership work
```

The two paths no longer request Store and OWNER membership in opposite order. If one path wins the Store lock, the other must wait at Store before it can enter the conflicting downstream operation.

## 3. Existing evidence and its limits

- LOG-901 Run #5 (`49018745720`) is the pre-remediation proof: real StoreAdmin Collector deletion and real `add_store_member()` formed a reciprocal wait and PostgreSQL raised `40P01`. It establishes the original failure, not the corrected behavior.
- LOG-915's historical workflow run `49089174005` passed its selected lifecycle suite, including `test_order_writer_serializes_before_delete_history_check` and the helper-level stale REPEATABLE READ deletion regression. It did not run a real `add_store_member()` vs StoreAdmin deletion concurrency pair. The workflow's automatic trigger was subsequently removed under LOG-917.
- LOG-918 runs `49127283282` and `49137105791` independently passed the real Checkout/StoreAdmin deletion schedules at READ COMMITTED. They validate Checkout/delete, not membership-service/delete.
- No post-remediation C3-specific reciprocal-wait graph, exact blocker observation or real membership-service outcome has been identified in the reviewed records.

Accordingly, C3/S.2 should be classified as **IMPLEMENTED / SOURCE-ALIGNED / POST-FIX MEMBERSHIP RUNTIME QUALIFICATION OPEN**, not as fully runtime-closed.

## 4. Focused post-fix qualification proposal

Prepare a dedicated manual-only, main-only workflow against a job-local disposable PostgreSQL 18/PostGIS database. Do not reuse the pre-fix LOG-901 harness schedule as proof without changing its assertions to expect one-way serialization and the corrected outcomes.

### Case A — Admin deletion acquires Store first

1. Use a committed fixture containing one Store, its active OWNER membership and no VendorOrder/PROTECT dependants.
2. Start the real StoreAdmin single-delete callback on one independent connection.
3. Pause the test worker only after the actual `delete_stores()` Store `FOR UPDATE` has been acquired and before Collector work.
4. Start the real `add_store_member()` service on a second connection.
5. Require a distinct backend PID and observe the membership worker blocked by the Admin PID through `pg_blocking_pids()`; capture the PostgreSQL lock wait.
6. Release the Admin worker. It completes Collector deletion and commits. The membership worker resumes and fails closed because the Store no longer exists.
7. Assert Store and memberships are absent; no target membership was created; no worker error other than the expected missing/deleted Store outcome occurred; no SQLSTATE `40P01`.

### Case B — Membership service acquires Store first

1. Use the same clean, committed fixture.
2. Start the real `add_store_member()` service on one independent connection.
3. Pause only after its real Store `FOR UPDATE` acquisition and before the OWNER/target membership work completes.
4. Start the real StoreAdmin single-delete callback on a second connection.
5. Require the Admin backend to wait on the membership backend at the Store lock, verified with `pg_blocking_pids()` and distinct backend PIDs. Confirm Collector membership DELETE has not begun while Admin is blocked at Store.
6. Release the membership worker; it creates the target membership and commits. Admin then acquires Store and performs the normal Collector deletion.
7. Assert the membership operation completed successfully before deletion, then Store and all StoreMembership rows are absent after Admin commits; no `40P01`.

The exact test hook must be test-only and must not replace the real `select_for_update()`, the service call, the Admin callback or Collector operation. If a safe hook cannot be placed without changing production behavior, use a deterministic external scheduler lock and prove the actual application blocker separately; do not fabricate the expected wait edge.

### Shared acceptance requirements

For each schedule:

- separate PostgreSQL connections and distinct backend PIDs;
- record actual transaction isolation on both application connections;
- observe exactly the expected blocker PID through `pg_blocking_pids()` and a PostgreSQL Lock wait;
- capture the relevant SQL statements/phase markers;
- fail closed on missing/extra blockers, timeout, unexpected worker exception, unexpected SQLSTATE or invariant mismatch;
- explicitly assert no `40P01`;
- always release barriers and prove cleanup/no residual worker backends.

Add a bounded Admin bulk-path assertion that both selected Stores are locked in ascending PK order before the single Collector operation, and retain the existing all-or-nothing VendorOrder-history regression. Do not broaden this into Full Suite.

## 5. Scope, risks and exclusions

- This proposal qualifies only the StoreAdmin single-delete / `add_store_member()` pair for the two named READ COMMITTED schedules. It does not prove global absence of Store-related deadlocks.
- The existing LOG-918 Checkout/delete qualification is complementary and must remain separately cited.
- Real-path REPEATABLE READ for this exact membership/Admin pair is not qualified by the helper-level stale-snapshot test.
- The current single-default-database source configuration supports the reviewed alias path; future routers, multiple aliases, `ATOMIC_REQUESTS`, external connection pools and deployed isolation settings require separate deployment evidence.
- Direct privileged ORM/SQL deletion outside the supported StoreAdmin/service path is not intercepted by a Python service wrapper.
- C4/S.3, O1/global writer inventory, Physical Design Freeze and deployment qualification remain separate gates.

## 6. Governance and execution status

- Source audit: completed, read-only.
- Application code/model/migration/schema/trigger: unchanged.
- Tests, Django commands, SQL, database connections and Actions workflows: not run or dispatched for LOG-920.
- A future test implementation or workflow change is a separate code/CI batch. Under `AGENTS.md` / LOG-857, any test or workflow dispatch requires explicit owner approval for the exact labels and manual-only run.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved slices.

**Next bounded action:** owner approval for implementation of the two C3-specific real-path concurrency tests and a manual-only workflow; after review/merge, obtain a separate explicit approval for one exact disposable-PostgreSQL dispatch.
