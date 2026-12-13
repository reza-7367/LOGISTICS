# LOG-918 — Real Checkout / Store deletion / Order-first service concurrency qualification proposal

**Date:** 2026-12-13  
**Classification:** TEST DESIGN / MANUAL-ONLY PROPOSAL / NOT AUTHORIZED FOR EXECUTION  
**Repository baseline:** reza-7367/LOGISTICS  
**Main baseline:** 48fe5d1eb142ea6d2a25dea00c5b7c495bcfe2e1  
**Scope:** Post-LOG-915 Store-first Checkout versus Store deletion and the real Order-first fulfillment authorization service.

## 1. Purpose and evidence question

LOG-916's source audit found no closed Order/VendorOrder/Store wait cycle in the reviewed paths, but it did not observe a real PostgreSQL wait graph. LOG-917 also clarified that the earlier successful lifecycle run exercised the Store lock helper and a direct VendorOrder insert, not the real Checkout view.

This proposal closes that precise evidence gap with four focused, two-connection PostgreSQL cases:

1. Real Checkout acquires Store first; StoreAdmin's deletion path must wait and then reject deletion after the Checkout commits a VendorOrder.
2. StoreAdmin's deletion path acquires Store first; real Checkout must wait and then fail closed after the Store is deleted, without creating an Order or VendorOrder.
3. Real Checkout acquires Store first; the real Order-first fulfillment authorization service must wait at Store, then complete after Checkout commits.
4. The real fulfillment authorization service acquires Order → VendorOrder → Store first; real Checkout must wait at Store, then complete after authorization commits.

The intended result is **one-way serialization**, not a deadlock. A 40P01 result is a failure requiring investigation, not a desired outcome.

## 2. Source baseline and existing behavior

Relevant current source at the baseline above:

- orders/views.py: order_create invokes lock_stores_for_vendor_order_creation before UserAddress/Order/VendorOrder writes.
- stores/lifecycle.py: the helper locks all selected Stores in ascending PK order and increments vendor_order_write_revision; delete_stores locks Stores in ascending PK order, rejects any Store with a VendorOrder, then deletes.
- stores/admin.py: StoreAdmin.delete_model and delete_queryset delegate to delete_stores.
- orders/services.py: authorize_vendor_order_fulfillment locks existing Order → VendorOrder → Store, then authorization rows and writes the authorization lifecycle evidence.
- stores/tests_lifecycle.py: existing StoreOrderDeleteRaceTests already cover the helper-level writer/delete interleaving and a stale REPEATABLE READ delete failing with SQLSTATE 40001.

## 3. Exact proposed test labels

Add one focused TransactionTestCase class to orders/tests.py:

orders.tests.CheckoutStoreLockGraphConcurrencyTests

Required methods:

1. test_real_checkout_store_lock_then_store_admin_delete_waits_and_is_rejected
2. test_store_admin_delete_lock_then_real_checkout_waits_and_fails_closed
3. test_real_checkout_store_lock_then_order_first_authorization_waits
4. test_order_first_authorization_lock_then_real_checkout_waits

Retain these two directly related existing regression tests:

- stores.tests_lifecycle.StoreOrderDeleteRaceTests.test_order_writer_serializes_before_delete_history_check
- stores.tests_lifecycle.StoreOrderDeleteRaceTests.test_repeatable_read_stale_delete_fails_closed_after_store_row_version_bump

**Exact test command proposed for the eventual approved run:**

```bash
python manage.py test \
  orders.tests.CheckoutStoreLockGraphConcurrencyTests \
  stores.tests_lifecycle.StoreOrderDeleteRaceTests.test_order_writer_serializes_before_delete_history_check \
  stores.tests_lifecycle.StoreOrderDeleteRaceTests.test_repeatable_read_stale_delete_fails_closed_after_store_row_version_bump \
  --verbosity 2
```

This is six test cases total: four new real-path cases plus the two existing direct regressions. Do not run stores.tests, all of orders.tests, all of stores.tests_lifecycle, or Full Suite as part of this qualification.

## 4. Fixture and operation requirements

### 4.1 Real Checkout fixture

Use a TransactionTestCase fixture equivalent to the existing CheckoutDeliveryBase setup:

- Buyer account, Store owner account, Vendor, active Store, StoreMembership owner, Product with sufficient stock.
- Store latitude/longitude and paid delivery configuration sufficient for Checkout's delivery calculation.
- A saved UserAddress with coordinates.
- A separate Django Client per worker thread; authenticate the buyer and add the Product to that client's cart before entering the synchronized Checkout POST.
- Invoke the actual orders:order_create view with the saved address. Do not replace Checkout with a direct call to lock_stores_for_vendor_order_creation or direct VendorOrder.objects.create.

The test-only synchronization seam may wrap the imported Store-lock helper in orders.views and pause immediately after the real helper returns while the outer Checkout transaction still owns its Store lock. It must not replace the helper's actual SQL or bypass the real view.

### 4.2 Store deletion fixture and path

- Use a Store with no pre-existing VendorOrder for the delete-first case.
- Invoke the actual StoreAdmin.delete_model override (which delegates to delete_stores) or the exact admin deletion service it delegates to; record which boundary the test exercises.
- For deterministic delete-first ordering, a test-only outer transaction may acquire the same Store row lock, signal the barrier, and then invoke the real Admin override/service in that same connection/transaction. The extra lock is only a deterministic scheduler; the deletion itself must still pass through delete_stores.
- For Checkout-first ordering, start the actual Admin deletion path on its own connection after Checkout's real Store lock has been acquired.

Expected final states:
- Checkout-first: Checkout commits one new Order and VendorOrder; deletion receives the service's history ValidationError; Store and VendorOrder remain.
- Delete-first: deletion commits; Checkout's waiting Store lookup fails closed; no new Order or VendorOrder is committed. The response may render the Checkout form with a validation message; assert the database invariant, not a brittle template string.

Do not claim the full Django Admin HTTP confirmation page is covered unless the test actually submits that view. Calling StoreAdmin.delete_model covers the override and transactional service boundary, not the entire admin UI.

### 4.3 Real Order-first service fixture

Create an existing, paid Order and a VendorOrder in processing for the same Store, with a valid OrderItem. Configure the Store's courier responsibility, preparation duration and weekly hours so that the existing helper authorize_vendor_order_shipment (or its exact service equivalent) can call the real authorize_vendor_order_fulfillment successfully.

Invoke authorize_vendor_order_fulfillment(actor=owner, vendor_order=existing_vendor_order, idempotency_key=unique_key) in its own thread/connection. Do not emulate the service with handwritten lock statements.

For deterministic authorization-first ordering, a test-only wrapper around the Store select_for_update().get() evaluation in orders.services may signal and pause after the real Store row has been locked. The real service must have already acquired its Order and VendorOrder locks before this signal. For Checkout-first ordering, use the Checkout helper seam described above.

Expected final state in both orders:
- Both operations finish without deadlock or timeout.
- The existing VendorOrder has exactly one active fulfillment authorization.
- The independent Checkout creates exactly one new Order and one new VendorOrder.
- No existing Order/VendorOrder is mutated by Checkout.

## 5. Concurrency evidence required in every case

Use separate PostgreSQL connections and assert distinct pg_backend_pid() values.

Before releasing the first transaction's barrier, the test must prove the second transaction is waiting on the intended blocker:

- Read pg_blocking_pids(waiting_pid) from a third observer connection.
- Assert the returned blocker list contains exactly the expected holder PID (or document any PostgreSQL-version-specific additional blocker and fail closed if unexplained).
- Capture the waiting backend's wait_event_type, wait_event, current query fingerprint/text sufficient to identify the Store lock operation, and application_name.
- Read SHOW transaction_isolation on both participating sessions and assert the expected value.
- Record timestamps for lock acquired, waiter observed, release, transaction completion.
- Use bounded event waits, bounded joins, and a cleanup path that always releases barriers and closes thread-local connections.
- Treat a missing wait observation, unexpected blocker, thread timeout, unexpected SQLSTATE, or unclassified outcome as INCONCLUSIVE/FAIL; never translate it into a pass.

The expected lock observation is a PostgreSQL lock wait attributable to the Store row. Do not require a visible tuple-lock row in pg_locks; pg_blocking_pids is the primary blocker evidence.

## 6. Isolation scope and explicit limits

The dedicated disposable PostgreSQL workflow currently does not set a non-default transaction isolation level; PostgreSQL's default is READ COMMITTED. The four real-path cases should assert and qualify READ COMMITTED only.

The existing test_repeatable_read_stale_delete_fails_closed_after_store_row_version_bump remains in the exact test command as the separate helper-level REPEATABLE READ regression. It does not establish that the real Checkout/Admin paths have been qualified under REPEATABLE READ.

Do not claim deployed production isolation, database alias, pooling/proxy behavior, role grants or runtime configuration from this CI run. Those remain separate deployment evidence gates. If production is later found to use REPEATABLE READ or another setting, prepare a separately scoped test and obtain fresh owner approval.

## 7. Result and artifact contract

The eventual manual workflow must upload one run artifact containing:

- Exact tested commit SHA, workflow run ID, selected test scope and PostgreSQL server version.
- Test log with the six exact labels and final result for each.
- Structured lock_graph.json with, per race: test label, transaction roles, backend PIDs, isolation, expected blocker PID, observed pg_blocking_pids, wait event, relevant SQLSTATE (or null), barrier timestamps, final operation outcomes, and invariant assertions.
- A SHA-256 manifest for all artifact files.

The test suite must fail closed if any expected field is absent. Artifact presence alone is not proof; independently inspect the run's exact commit, job log, structured result and checksums.

## 8. Manual-only workflow specification

Create a dedicated workflow, separate from the broader LOG-915 lifecycle workflow:

.github/workflows/log-918-checkout-store-lock-graph.yml

Requirements:

- workflow_dispatch only. No push, pull_request, schedule or other automatic trigger.
- Required test_scope choice input with exactly one allowlisted value: log-918-four-real-path-races. Missing or unknown scope must fail before migrations/tests.
- Job-local disposable PostgreSQL 18/PostGIS service; never a production or shared database.
- Apply the pinned repository migrations and run only the six exact labels in Section 3.
- Upload the artifact contract in Section 7 even on test failure, when the artifact directory exists.
- No default broad suite and no fallback to orders.tests, stores.tests or Full Suite.

The workflow and test code are not created by this proposal. They are a later implementation batch and must be reviewed before any run.

## 9. Approval boundary

This document is a proposal only. It does not authorize implementation, test execution, SQL, database connections, migration changes, workflow dispatch, deployment or production access.

Before any run, present the exact workflow file, exact test labels, disposable database boundary and artifact contract, then obtain the owner's explicit approval for that exact run under AGENTS.md / LOG-857.

## 10. Original proposal disposition (historical; superseded by Section 11)

At proposal creation: four real-path cases designed; exact six-label scope specified; runtime wait graph not observed; implementation and workflow not yet created; no workflow dispatched; production configuration not qualified. Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved slices.




## 11. Implementation and current execution gate (2026-12-13)

The design in this proposal has now been implemented and merged in [PR #61](https://github.com/reza-7367/LOGISTICS/pull/61), merge commit `99f56d23152a82189f56d431551e2521f3ceb5c7`.

- Four new real-path cases exist in `orders.tests.CheckoutStoreLockGraphConcurrencyTests`.
- Dedicated workflow exists at `.github/workflows/log-918-checkout-store-lock-graph.yml`; it is manual-only and accepts only `log-918-four-real-path-races`.
- The workflow's exact six-label command and artifact validation are recorded in [LOG-918_IMPLEMENTATION_STATUS.md](LOG-918_IMPLEMENTATION_STATUS.md).
- No tests, Django commands, migrations, SQL, database connections or workflow dispatch have been executed. Runtime wait-graph evidence remains NO.
- A separate explicit owner approval is required before dispatching that exact six-label scope.
- The four real-path cases target READ COMMITTED only. The existing REPEATABLE READ case remains helper-level. StoreAdmin HTTP confirmation UI and production database configuration are not qualified.

Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices.
