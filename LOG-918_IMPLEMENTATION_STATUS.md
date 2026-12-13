# LOG-918 — Implementation and runtime-qualification gate

**Date:** 2026-12-13  
**Classification:** IMPLEMENTED / NOT RUNTIME-QUALIFIED / MANUAL RUN APPROVAL REQUIRED  
**Repository:** reza-7367/LOGISTICS  
**Base:** `main`  
**Merge commit:** `99f56d23152a82189f56d431551e2521f3ceb5c7`  
**PR:** [#61](https://github.com/reza-7367/LOGISTICS/pull/61)

## 1. Implementation delivered

PR #61 adds exactly two implementation files:

- `orders/tests.py`: `orders.tests.CheckoutStoreLockGraphConcurrencyTests`, with four cases:
  1. `test_real_checkout_store_lock_then_store_admin_delete_waits_and_is_rejected`
  2. `test_store_admin_delete_lock_then_real_checkout_waits_and_fails_closed`
  3. `test_real_checkout_store_lock_then_order_first_authorization_waits`
  4. `test_order_first_authorization_lock_then_real_checkout_waits`
- `.github/workflows/log-918-checkout-store-lock-graph.yml`: dedicated manual-only workflow with one required allowlisted scope, `log-918-four-real-path-races`.

The four cases invoke the real Checkout view, StoreAdmin.delete_model/delete_stores boundary, and `authorize_vendor_order_fulfillment` service. Test-only hooks pause only after the actual Store lock has been acquired; they do not replace the real lock SQL or operation path. The delete-first case uses the proposal's explicitly bounded outer-transaction scheduler lock, then invokes the real StoreAdmin override/service in that same transaction. It does not claim coverage of the full Django Admin HTTP confirmation UI.

Each race uses independent worker connections, captures distinct backend PIDs and READ COMMITTED isolation, and requires the observer connection to see exactly the expected blocker through `pg_blocking_pids()` with a PostgreSQL Lock wait. Missing waits, unexpected blockers, timeouts, worker errors, unexpected SQLSTATEs or invariant failures fail the test. Per-race records are emitted for the artifact.

## 2. Exact workflow scope

The workflow accepts only `workflow_dispatch` with `test_scope=log-918-four-real-path-races`. It uses a disposable PostgreSQL 18/PostGIS service and applies repository migrations before running only these six labels:

```bash
python manage.py test \
  orders.tests.CheckoutStoreLockGraphConcurrencyTests \
  stores.tests_lifecycle.StoreOrderDeleteRaceTests.test_order_writer_serializes_before_delete_history_check \
  stores.tests_lifecycle.StoreOrderDeleteRaceTests.test_repeatable_read_stale_delete_fails_closed_after_store_row_version_bump \
  --verbosity 2
```

No automatic trigger, broad module fallback, or Full Suite path is present. The workflow retains the full test log, four structured real-path records, consolidated `lock_graph.json`, and SHA-256 manifest. The artifact aggregator fails closed if the six-case run, four race records, blocker/isolation/timestamp/invariant fields or checksums are incomplete.

## 3. Execution and evidence boundary

- Implementation merged: YES — PR #61, merge commit above.
- Static review of changed files/workflow: performed.
- Tests executed while preparing/merging: NO.
- Django commands/migrations executed: NO.
- SQL/database connections executed: NO.
- GitHub Actions dispatched: NO.
- Runtime wait graph observed: NO.
- Production DB role/configuration/isolation qualified: NO.
- The four real-path cases target READ COMMITTED only.
- The retained REPEATABLE READ case is helper-level regression evidence only; it does not qualify real Checkout/Admin paths under REPEATABLE READ.
- StoreAdmin coverage calls the actual `delete_model` override and service boundary, not the entire Admin HTTP confirmation flow.

## 4. Required next owner approval

Before dispatch, present and approve this exact workflow and six-label scope:

- Workflow: `.github/workflows/log-918-checkout-store-lock-graph.yml`
- Dispatch input: `test_scope=log-918-four-real-path-races`
- Database: job-local disposable PostgreSQL 18/PostGIS only
- Tests: exactly the six labels in Section 2
- Artifact: `test.log`, `lock_graph.json`, per-race records and `SHA256SUMS`

No test or workflow run is authorized by the implementation approval. Obtain a separate explicit owner approval for this exact dispatch under `AGENTS.md` / LOG-857.

## 5. Governance

This implementation slice does not change the broader authorization gates:

- Physical Design Freeze: NO.
- Global Implementation Authorization: NO-GO outside separately approved slices.
- Production deployment/configuration and live DB role provisioning: not performed or qualified.
