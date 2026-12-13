# LOG-918 — Implementation and runtime-qualification gate

**Date:** 2026-12-13  
**Classification:** IMPLEMENTED / RUNTIME-QUALIFIED FOR EXACT FOUR READ COMMITTED INTERLEAVINGS / CLOSED WITHIN SCOPE  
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

Before the first dispatch, the owner approved the exact six-label scope once. That approval was consumed by run [49099715834](https://github.com/reza-7367/LOGISTICS/actions/runs/49099715834), which completed with failure. It does not authorize another dispatch or rerun. After reviewing and merging corrective PR [#62](https://github.com/reza-7367/LOGISTICS/pull/62), obtain a new explicit owner approval before any further workflow run. The exact intended scope remains:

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


## 6. First runtime attempt — failed / inconclusive (2026-12-13)

The single owner-approved dispatch was run [49099715834](https://github.com/reza-7367/LOGISTICS/actions/runs/49099715834) against commit `baa3e53995e03e197cb0c80778d6a2843a7a63a8`, using the exact allowlisted scope and disposable PostgreSQL 18.6/PostGIS.

Environment setup, PostGIS initialization and all migrations passed. The two existing Store lifecycle regression tests passed. All four new real-path cases failed before signaling acquisition of their expected Store lock (10-second event timeouts). Their four structured records are `INCONCLUSIVE`: no backend PID, isolation, expected blocker, observed blocker, wait event, outcomes or final invariants were captured. PostgreSQL also logged SQLSTATE `40001` for a Store `SELECT ... FOR UPDATE`. This run proves neither a successful lock wait nor a deadlock.

Source review identified a test-harness mismatch: the new class inherited `CheckoutDeliveryBase` → `BaseCase(TestCase)`, despite using independent worker-thread database connections. Django `TestCase`'s outer transaction is inappropriate for this concurrency setup. The leading diagnosis is that these tests need committed fixtures under `TransactionTestCase`; the first run did not capture worker exceptions sufficiently to confirm every failing statement.

Corrective PR [#62](https://github.com/reza-7367/LOGISTICS/pull/62) was merged to `main` as `a40ab3887293ff06aa5e6adc0061dc2d5b3791c9`. It changes the class to `TransactionTestCase`, recreates committed Checkout fixtures, and improves worker-timeout diagnostics. Static review only; no tests or workflow were run while preparing the correction. Runtime validation is still pending a new explicit owner approval.

Detailed evidence and limits: [LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md](LOG-918_RUNTIME_RUN_49099715834_ANALYSIS.md).


## Second runtime attempt — run 49125694733

The owner approved a fresh run after PR #62. Run https://github.com/reza-7367/LOGISTICS/actions/runs/49125694733 completed with failure on main commit 6d0ee5fdd1df8da05d9d62b25a913fbc7fac2a2e, using disposable PostgreSQL 18.6/PostGIS.

- Both Store/Admin real-path races passed with distinct backend PIDs, READ COMMITTED isolation, and the expected blocker PID observed through pg_blocking_pids().
- Both existing Store lifecycle regression tests passed, including the helper-level REPEATABLE READ case.
- Both Order-first authorization cases errored before reaching their lock interleavings: AttributeError: CheckoutStoreLockGraphConcurrencyTests has no attribute make_order. The helper had been inherited from BaseCase before the class changed to TransactionTestCase; the correction recreated fixture setup but omitted this helper.
- Therefore two of four real-path races are qualified; the other two remain unqualified. No deadlock conclusion can be drawn from those two cases.
- Artifact ID 16680847693, name log-918-lock-graph-49125694733, ZIP SHA-256 7ee1c12820c63a9618b3bd265a7b3321a347914068dc7281c624367787ef56fd.

Corrective PR https://github.com/reza-7367/LOGISTICS/pull/63 adds a local make_order() fixture helper while retaining TransactionTestCase. It merged to main as 92ae5641a22556d688f0033ba326fba44fe6fd1f. Static review only: no tests, Django commands, SQL, database connections, migrations, or workflow dispatches were run for this correction. A new exact-scope owner approval is required before the next runtime attempt.


## Third runtime attempt — successful qualification (2026-12-13)

Owner-approved run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282) completed successfully on `main` commit `531f60a6975c94f998af719732231470085db459`, with event `workflow_dispatch`, scope `log-918-four-real-path-races`, and disposable PostgreSQL 18.6/PostGIS.

- All six exact test labels passed: four real-path concurrency cases and both existing Store lifecycle regression cases. `test.log` reports `Ran 6 tests ... OK`; test command exit code is 0.
- All four real-path records are `PASS`; consolidated `lock_graph.json` reports `evidence_complete=true`, `record_count=4`, and no validation errors.
- Each race used distinct backend PIDs, READ COMMITTED isolation, and observed exactly the expected blocker PID through `pg_blocking_pids()`. Wait events were `Lock/transactionid`. No 40P01 deadlock was reported.
- Checkout → StoreAdmin delete: Admin waited behind Checkout, then was rejected for existing order history; Checkout returned 302; one Order and one VendorOrder remained and Store was retained.
- StoreAdmin delete → Checkout: Checkout waited behind Admin; Admin deletion completed; Checkout returned 200 and created no Order/VendorOrder; Store was deleted.
- Checkout → Order-first authorization: authorization waited behind Checkout; Checkout returned 302; authorization ended ACTIVE; invariants for the new Checkout Order and one active existing authorization held.
- Order-first authorization → Checkout: Checkout waited behind authorization; authorization ended ACTIVE; Checkout returned 302; the same invariants held.
- Both Store lifecycle regressions passed, including the helper-level REPEATABLE READ stale-delete case. This does not qualify the four real paths under REPEATABLE READ.
- Artifact ID `16681910768`, name `log-918-lock-graph-49127283282`, ZIP SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`. `lock_graph.json` SHA-256 `27df7b30262bcf39bba8afb4de5eb55cc009f362bcc32d68d497e48e5ad0e46f`.

This closes the bounded LOG-918 runtime qualification for the four real-path interleavings at READ COMMITTED and the two named regressions. It does not qualify StoreAdmin's full HTTP confirmation UI, real-path REPEATABLE READ, production configuration/roles, exhaustive global lock graph, or production deployment. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices.


## 6. Final runtime qualification — Run 49127283282

The owner manually dispatched the exact allowlisted scope after a separate explicit approval. The approval is consumed; no further dispatch or rerun is authorized by it.

- Run: [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282)
- Job: `151121921356`
- Tested commit: `531f60a6975c94f998af719732231470085db459`
- Environment: disposable PostgreSQL 18.6 / PostGIS; no production database.
- Exact six-test command: six tests found; all six passed; `Ran 6 tests ... OK`; exit code 0.
- Four real-path records: all `PASS`; consolidated evidence `evidence_complete=true`, `record_count=4`, no validation errors.
- Each race observed distinct backend PIDs, READ COMMITTED on both connections, the exact expected blocker from `pg_blocking_pids()`, and `Lock/transactionid` wait.
- Checkout→StoreAdmin delete: deletion waited, Checkout completed, deletion rejected due to order history; Store retained.
- StoreAdmin delete→Checkout: Checkout waited, deletion completed, Checkout failed closed; no Order/VendorOrder created.
- Checkout→Order-first fulfillment authorization: authorization waited; expected Checkout and authorization invariants held.
- Order-first authorization→Checkout: Checkout waited; expected authorization and Checkout invariants held.
- Both existing lifecycle regression tests passed. The REPEATABLE READ test remains helper-level only.
- Artifact: `16681910768`; ZIP SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`.
- `lock_graph.json` SHA-256: `27df7b30262bcf39bba8afb4de5eb55cc009f362bcc32d68d497e48e5ad0e46f`.

A PostgreSQL `40001` occurred during the expected helper-level REPEATABLE READ regression; that test passed. This is a serialization failure, not a deadlock.

## 7. Final disposition and limits

- LOG-918: **CLOSED / PASS** for the four named real-path READ COMMITTED interleavings and two named lifecycle regressions.
- No deadlock occurred in these four tested interleavings.
- No claim is made for real-path REPEATABLE READ, the full Admin HTTP confirmation UI, unreviewed writers, global deadlock absence, production roles/configuration/isolation, or deployment.
- StoreAdmin test coverage invokes the actual `delete_model` / `delete_stores` boundary, not the full Admin confirmation UI.
- No application code, ORM, model, migration or workflow was changed in the final evidence review. No additional tests or Actions runs were executed.
- See [LOG-919](LOG-919_POST_LOG918_LOCK_GRAPH_EVIDENCE_RECONCILIATION.md) for consolidated lock-graph status.


## 8. Independent successful rerun — Run 49137105791 (2026-12-13)

After the prior successful qualification, the owner approved one additional exact-scope dispatch following the current correction sequence. Run [49137105791](https://github.com/reza-7367/LOGISTICS/actions/runs/49137105791) completed successfully on `main` commit `dbb401d14c89117346c5121128a0546fd059b910` (workflow_dispatch; job `151153303860`). The job used disposable PostgreSQL 18/PostGIS, applied migrations, and ran only the six allowlisted test labels.

- Django output: `Ran 6 tests ... OK`; exit code 0. All six labels passed, including all four real-path races and both Store lifecycle regression cases.
- Consolidated evidence: `evidence_complete=true`; four real-path records, all `PASS`; all expected fields and invariants present.
- Each race used distinct backend PIDs and READ COMMITTED isolation on both connections. The observer saw exactly the expected blocker PID via `pg_blocking_pids()`; wait type/event was `Lock/transactionid`. No deadlock SQLSTATE (40P01) occurred.
- Checkout→StoreAdmin delete: Admin waited on Checkout; Checkout returned 302; Admin rejected deletion for existing order history; Store retained with one Order and one VendorOrder.
- StoreAdmin delete→Checkout: Checkout waited on Admin; Admin deleted Store; Checkout returned 200 and created no Order/VendorOrder; Store remained deleted.
- Checkout→Order-first fulfillment authorization: authorization waited on Checkout; Checkout returned 302; authorization ended ACTIVE; new Checkout Order and one active existing authorization invariants held.
- Order-first fulfillment authorization→Checkout: Checkout waited on authorization; authorization ended ACTIVE; Checkout returned 302; the same invariants held.
- Both lifecycle regressions passed. The REPEATABLE READ case remains helper-level evidence only; it does not qualify the four real paths under REPEATABLE READ.
- Artifact: [16686216111](https://github.com/reza-7367/LOGISTICS/actions/runs/49137105791/artifacts/16686216111), `log-918-lock-graph-49137105791`, ZIP digest `sha256:e7b3d1e23cf0cbc576a3029270620a1a194b0617598693ac8bde7e96f476c3fe`.

This is a second successful exact-scope runtime qualification run, independently confirming the same four READ COMMITTED interleavings. It does not expand the qualification boundary: full Admin HTTP confirmation UI, real-path REPEATABLE READ, production roles/configuration/isolation, exhaustive global lock graph and production deployment remain unqualified. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices. No code or schema changes were made as part of this evidence review.
