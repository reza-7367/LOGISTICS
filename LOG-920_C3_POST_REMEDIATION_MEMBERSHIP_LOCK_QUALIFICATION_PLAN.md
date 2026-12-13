**LATEST LOG-920 POST-REMEDIATION RUNTIME QUALIFICATION — 2026-12-13:** Manual workflow run [49146338690](https://github.com/reza-7367/LOGISTICS/actions/runs/49146338690) completed successfully on `main` commit `6d1e6d988ee3119e8e23c1618433fea875d6ee4d` (workflow_dispatch; exact scope `log-920-two-real-membership-admin-races`). Job `membership-admin-lock-graph` succeeded. Both exact real-path tests passed (2/2; exit code 0) on disposable PostgreSQL 18.6/PostGIS. Structured evidence contains exactly two PASS records, `evidence_complete=true`, no validation errors, and all artifact SHA-256 checks passed. Case A (membership service gets Store first): Admin deletion waited on the membership worker's Store lock (exact blocker PID 162); membership committed before deletion; Admin then deleted the Store. Case B (Admin gets Store first): membership worker waited on Admin's Store lock (exact blocker PID 166); after Admin deletion committed, membership returned the expected `Store.DoesNotExist`. Both schedules captured the intermediate OWNER-row barrier wait, distinct backend PIDs, READ COMMITTED on all three connections, PostgreSQL Lock/transactionid wait evidence, no SQLSTATE/40P01, all final invariants true, and worker connections closed. Artifact ID `16689378931`; ZIP SHA-256 `89d6324374955698b4b284e54fc123e46549ca313c079d8563855ed4fb33c470`. **Disposition:** C3/S.2 is runtime-qualified and CLOSED for these two named READ COMMITTED schedules only. This does not prove global absence of Store deadlocks, qualify REPEATABLE READ for this pair, or close C4/S.3, O1/global writer inventory, Physical Design Freeze, deployment/production-role qualification or Global Implementation Authorization. PostgreSQL emitted a non-fatal GDAL 3.8.4 security warning (3.9+ recommended); all workflow steps and evidence validation passed.

# LOG-920 — C3/S.2 Remediation Source Audit and Runtime Qualification Plan

**Date:** 2026-12-13  
**Repository:** `reza-7367/LOGISTICS`  
**Reviewed baseline:** `main` at `b336b8b15d62f6f2f97bbaeaaa00cd470710bbcc`  
**Scope:** source audit plus two focused real-path concurrency tests and a manual-only disposable-PostgreSQL workflow.  
**Status:** SOURCE REMEDIATION IMPLEMENTED / TWO POST-FIX REAL-PATH READ COMMITTED SCHEDULES PASSED / C3-S.2 BOUNDED RUNTIME QUALIFICATION CLOSED.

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

## 4. Implemented post-fix qualification harness (not yet executed)

A focused test module and dedicated manual-only workflow have been added on the LOG-920 branch.

- Test module: `stores/tests_log920.py`
- Test class: `stores.tests_log920.StoreMembershipAdminDeleteRaceTests`
- Workflow: `.github/workflows/log-920-membership-admin-lock-graph.yml`
- Exact workflow scope: `log-920-two-real-membership-admin-races`
- Backend: job-local disposable PostgreSQL 18/PostGIS; no production/staging database.

Both tests invoke the real `add_store_member()` service and the registered `StoreAdmin.delete_model()` callback. The callback delegates to the real `delete_stores()` service and Django Collector. The harness uses a third independent transaction to hold the actual OWNER membership row as a deterministic scheduling barrier. It does not replace or mock the Store `SELECT FOR UPDATE`, membership service, Admin callback or Collector. Each application worker is run inside a real outer transaction, matching the Admin request transaction boundary and measuring isolation from inside that transaction.

### Case A — Admin deletion acquires Store first

1. A third connection locks the fixture's active OWNER membership row.
2. The real StoreAdmin callback acquires the Store `FOR UPDATE` lock, reaches Collector and waits on the barrier's OWNER membership row. The harness observes the Admin backend blocked by the barrier backend on SQL involving `stores_storemembership`.
3. The real `add_store_member()` worker starts and must wait on the Store row held by Admin. The harness requires the membership worker's exact blocker list to contain only the Admin PID, with a PostgreSQL `Lock` wait and SQL involving `stores_store`.
4. The barrier is released. Admin completes deletion and commits; the membership service resumes and fails with the expected Store.DoesNotExist outcome.
5. Final invariants: Store absent, all StoreMembership rows absent, no target membership created, three distinct backend PIDs, READ COMMITTED on all three transactions, no `40P01`.

### Case B — Membership service acquires Store first

1. A third connection locks the fixture's active OWNER membership row.
2. The real `add_store_member()` worker acquires Store `FOR UPDATE` and waits for the OWNER membership row. The harness observes the membership backend blocked by the barrier backend on SQL involving `stores_storemembership`.
3. The real StoreAdmin callback starts and must wait on the Store row held by the membership worker. The harness requires the Admin worker's exact blocker list to contain only the membership PID, with a PostgreSQL `Lock` wait and SQL involving `stores_store`.
4. The barrier is released. Membership creation completes and commits; Admin resumes, runs the normal Collector deletion and commits.
5. Final invariants: membership creation returned successfully before deletion, Store absent, all StoreMembership rows absent, three distinct backend PIDs, READ COMMITTED on all three transactions, no `40P01`.

### Evidence and fail-closed requirements

- Each test records backend PIDs, transaction isolation, exact primary blocker, intermediate scheduler blocker, PostgreSQL wait event and waiting SQL, outcomes, timestamps and final invariants.
- The workflow requires exactly two JSON race records, exact test labels, three distinct PIDs per case, READ COMMITTED, exact blocker matches, Lock wait evidence, no SQLSTATE, all invariants true and test exit code zero.
- Missing records, unexpected labels, missing/extra blockers, wrong SQL target, timeout, unexpected worker exception, SQLSTATE or invariant mismatch fail the qualification.
- Both tests release the scheduling barrier in `finally`, join all worker threads, explicitly close each worker connection and query `pg_stat_activity` to prove that no worker backend remains.
- The workflow has only `workflow_dispatch`, an exact allowlisted input, a job-local disposable PostgreSQL service, and artifact upload even on failure. No automatic triggers were added.

## 5. Scope, risks and exclusions

- This proposal qualifies only the StoreAdmin single-delete / `add_store_member()` pair for the two named READ COMMITTED schedules. It does not prove global absence of Store-related deadlocks.
- The existing LOG-918 Checkout/delete qualification is complementary and must remain separately cited.
- Real-path REPEATABLE READ for this exact membership/Admin pair is not qualified by the helper-level stale-snapshot test.
- The current single-default-database source configuration supports the reviewed alias path; future routers, multiple aliases, `ATOMIC_REQUESTS`, external connection pools and deployed isolation settings require separate deployment evidence.
- Direct privileged ORM/SQL deletion outside the supported StoreAdmin/service path is not intercepted by a Python service wrapper.
- C4/S.3, O1/global writer inventory, Physical Design Freeze and deployment qualification remain separate gates.

## 6. Governance and execution status

- Source audit: completed.
- Two focused real-path concurrency tests and the dedicated manual-only workflow: implemented on the LOG-920 branch, awaiting review/merge.
- No tests, Django commands, SQL, database connections or Actions workflows were run or dispatched while preparing this batch.
- The owner's approval in this task authorizes this code/test/workflow implementation only. A separate explicit approval is still required before dispatching the exact workflow scope `log-920-two-real-membership-admin-races`.
- Application runtime code, models, migrations, schema and triggers: unchanged.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved slices.

**Next bounded action:** review and merge the focused code/workflow batch; then request a separate explicit approval for one manual disposable-PostgreSQL dispatch of the exact two-test scope.
