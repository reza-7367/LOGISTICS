# LOG-918 — First runtime attempt analysis (run 49099715834)

Date: 2026-12-13

## 1. Run identity and scope

- Workflow: `.github/workflows/log-918-checkout-store-lock-graph.yml`
- Run: [49099715834](https://github.com/reza-7367/LOGISTICS/actions/runs/49099715834)
- Event: `workflow_dispatch`
- Branch / tested commit: `main` / `baa3e53995e03e197cb0c80778d6a2843a7a63a8`
- Scope: `log-918-four-real-path-races`
- PostgreSQL: 18.6 with PostGIS 3.6
- Conclusion: FAILURE

This was the single explicitly approved dispatch. That approval is consumed; it does not authorize another run or a rerun.

## 2. What succeeded

- Disposable PostgreSQL/PostGIS service became healthy.
- Allowlisted invocation guard passed.
- Exact commit checkout passed.
- Python and native GIS dependencies installed.
- PostGIS initialization passed.
- Repository migrations completed successfully.
- The two existing `StoreOrderDeleteRaceTests` cases passed:
  - `test_order_writer_serializes_before_delete_history_check`
  - `test_repeatable_read_stale_delete_fails_closed_after_store_row_version_bump`
- Artifact upload succeeded.

## 3. What failed

The four new `CheckoutStoreLockGraphConcurrencyTests` cases failed before their intended lock-wait observations:

- Checkout holder did not signal acquisition of the Store lock in the Checkout → StoreAdmin case.
- StoreAdmin holder did not signal acquisition in the StoreAdmin → Checkout case.
- Checkout holder did not signal acquisition in the Checkout → authorization case.
- Authorization holder did not signal acquisition in the authorization → Checkout case.

Each failure was an event timeout (10 seconds). The focused test command ended with 4 failures and 2 passes. No expected blocker was observed. All four structured records are `INCONCLUSIVE`, with no backend PID, isolation, blocker, wait-event, outcome or final-invariant evidence. Therefore this run proves neither a successful lock wait nor a deadlock.

PostgreSQL's service log also recorded SQLSTATE `40001` (`could not serialize access due to concurrent update`) for a Store `SELECT ... FOR UPDATE`. The original worker exception was not surfaced by the test method because the main thread failed immediately on the event timeout.

Artifact:
- Artifact ID: `16669274791`
- Name: `log-918-lock-graph-49099715834`
- ZIP digest: `sha256:0c38082d8bc2880b3953d04ebde9cb54d5c548c28b378521a1fb3a60b89c1306`
- Contents: `test.log`, `lock_graph.json`, four per-race JSON records, `test_exit_code.txt`, `SHA256SUMS`.

## 4. Source-level diagnosis

The new concurrency class inherited `CheckoutDeliveryBase`, which inherits `BaseCase(TestCase)`. Django `TestCase` wraps each test in an outer transaction. The LOG-918 scenarios, however, intentionally use separate worker threads and separate database connections. This is the wrong transaction-test base for a multi-connection race: setup rows and transaction snapshots are not governed by the same committed boundary as a `TransactionTestCase` concurrency test.

The two existing Store lifecycle concurrency regressions that passed are implemented as `TransactionTestCase`, which is consistent with the required model.

This is the leading source-level diagnosis, not a runtime-confirmed root cause. The first run did not capture worker exceptions or enough connection metadata to establish the exact failing statement in each case.

## 5. Corrective change proposed

PR [#62](https://github.com/reza-7367/LOGISTICS/pull/62), branch `cloud/log-918-transaction-testcase-fix`:

- Changes the LOG-918 test class to inherit directly from `TransactionTestCase`.
- Recreates the Checkout fixture setup so rows are committed and visible to independent worker connections.
- Improves event-timeout diagnostics to surface worker exceptions and whether the worker remains alive.

PR #62 was merged to `main` as `a40ab3887293ff06aa5e6adc0061dc2d5b3791c9` after static diff review. No tests, Django commands, SQL, database connections, migrations or Actions runs were executed while preparing the correction. The merged change remains runtime-unvalidated.

## 6. Next gate and limits

- Do not rerun or rerun-failed-jobs for run 49099715834. The correction is merged; a fresh exact-scope owner approval is required for a new run.
- PR #62 is now merged. Do not dispatch another workflow until the owner explicitly approves a new, exact run against the corrected `main` commit.
- The intended future scope remains only the six allowlisted labels in the manual-only workflow and a disposable PostgreSQL 18/PostGIS database.
- No production database, production role, deployment or configuration was touched.
- Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices.


## 7. Second runtime attempt — 49125694733

Run https://github.com/reza-7367/LOGISTICS/actions/runs/49125694733 used main commit 6d0ee5fdd1df8da05d9d62b25a913fbc7fac2a2e, the allowlisted six-test scope, and disposable PostgreSQL 18.6/PostGIS. The workflow completed with failure.

- PASS: Checkout holds the Store lock; StoreAdmin waits and is rejected. Distinct backend PIDs, READ COMMITTED on both connections, and the expected Checkout blocker PID were observed. One Order and one VendorOrder remained; Store was retained.
- PASS: StoreAdmin holds the Store lock; Checkout waits and fails closed. Distinct PIDs, READ COMMITTED, and the expected StoreAdmin blocker were observed. Admin deletion completed; Checkout returned 200 and created no Order/VendorOrder.
- PASS: both existing Store lifecycle regression tests, including the helper-level REPEATABLE READ regression.
- ERROR: both Order-first authorization tests failed before concurrency setup with AttributeError because CheckoutStoreLockGraphConcurrencyTests had no make_order() method. That method had been inherited from BaseCase before the class switched to direct TransactionTestCase inheritance.

Only two of four real-path races are qualified. No conclusion is made for either authorization interleaving, and this run does not establish a deadlock or its absence for those paths.

Artifact ID 16680847693; name log-918-lock-graph-49125694733; ZIP SHA-256 7ee1c12820c63a9618b3bd265a7b3321a347914068dc7281c624367787ef56fd.

Corrective PR https://github.com/reza-7367/LOGISTICS/pull/63 adds a local helper mirroring BaseCase.make_order() while preserving TransactionTestCase. Merged to main as 92ae5641a22556d688f0033ba326fba44fe6fd1f. Static review only; no tests or workflow were run. Do not dispatch another run without a new explicit owner approval for the exact six-test scope.


## Third runtime attempt — successful revalidation (2026-12-13)

Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282) tested main commit `531f60a6975c94f998af719732231470085db459` using the exact allowlisted six-test scope and disposable PostgreSQL 18.6/PostGIS. Workflow and job conclusion were `success`.

`test.log` reports six tests found and all six `ok`, with `Ran 6 tests ... OK` and test exit code 0. All four per-race JSON records are `PASS`; consolidated `lock_graph.json` has `evidence_complete=true`, four records, and no validation errors. In every real-path case, distinct backend PIDs were captured, both connections were READ COMMITTED, `pg_blocking_pids()` returned the expected blocker PID, and the wait event was `Lock/transactionid`. No deadlock occurred.

The two previously unqualified Order-first authorization interleavings now both pass:
- Checkout holds Store lock → Order-first authorization waits behind Checkout; Checkout returns 302; authorization ends ACTIVE; invariants hold.
- Order-first authorization holds Store lock → Checkout waits behind authorization; authorization ends ACTIVE; Checkout returns 302; invariants hold.

The two StoreAdmin/Checkout interleavings also pass, as do both lifecycle regressions. The helper-level REPEATABLE READ regression passes, but the four real-path races remain qualified only at READ COMMITTED. StoreAdmin coverage invokes the actual `delete_model`/service boundary, not the full Admin HTTP confirmation UI.

Artifact ID `16681910768`, ZIP SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`. Artifact contents include the complete test log, four race records, consolidated evidence, exit code and SHA-256 manifest. A PostgreSQL `40001` message appeared in the service log during the expected helper-level REPEATABLE READ regression; that regression passed. It is not a deadlock and does not negate the successful test result.

Bounded LOG-918 runtime qualification is now complete for these six labels. Remaining exclusions: real-path REPEATABLE READ, full StoreAdmin HTTP confirmation flow, production DB roles/configuration, exhaustive global lock graph, and production deployment. Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices.
