# LOG-917 — LOG-915 workflow policy reconciliation

**Date:** 2026-12-13  
**Classification:** WORKFLOW POLICY CORRECTION / HISTORICAL CI EVIDENCE RECONCILIATION  
**Repository baseline:** `reza-7367/LOGISTICS`  
**Main baseline:** `d3adc2cce435c05649650ad524914d63b4887527`

## 1. Finding

The LOG-915 workflow `.github/workflows/log-915-store-lifecycle-postgres-tests.yml` contains three triggers: `push`, `pull_request`, and `workflow_dispatch`. This conflicts with the binding repository policy in `AGENTS.md` and LOG-857: workflows are manual-dispatch only; no automatic push, pull-request, schedule or other CI trigger may be added unless the owner explicitly changes that policy.

The exact LOG-915 qualification run confirms the workflow was automatically triggered by a pull request:
- Run: [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005)
- Event: `pull_request`
- Tested commit: `6105e7590b9cdb974afafad48d4d52e6f119bdd7`
- Conclusion: `success`
- Run time: 2026-12-13 08:49–08:58 UTC.

The run is retained as historical evidence. This correction does not invalidate its technical result; it records that its trigger violated the repository's manual-only policy.

## 2. What the successful run actually qualified

The workflow ran:
1. Django system checks and migration drift check.
2. All migrations on a disposable PostgreSQL 18/PostGIS database.
3. Runtime-role grant-template validation on that disposable database.
4. `stores.tests_lifecycle`.
5. Existing `stores.tests` and `orders.tests`.

The lifecycle suite contains two focused Store deletion/order-writer concurrency tests:
- `StoreOrderDeleteRaceTests.test_order_writer_serializes_before_delete_history_check`
- `StoreOrderDeleteRaceTests.test_repeatable_read_stale_delete_fails_closed_after_store_row_version_bump`

The first test uses `lock_stores_for_vendor_order_creation` and then creates a VendorOrder in a separate transaction while Store deletion races; it is not an end-to-end invocation of the real Checkout view. The second test establishes a stale REPEATABLE READ snapshot and expects SQLSTATE `40001` after the compliant Store writer increments the row version. The successful run therefore qualifies these exact helper-level cases and the workflow's selected checks on the tested commit; it does not prove a real Checkout-vs-StoreAdmin runtime wait graph, deployed isolation settings, or production role configuration.

## 3. Correction

This PR removes the automatic `push` and `pull_request` triggers and retains only `workflow_dispatch`. The workflow remains available for an explicitly approved manual run. No job logic, test selection, database service, grant validation, or artifact behavior is changed.

## 4. Governance and evidence

- The prior successful run remains evidence only for commit `6105e7590b9cdb974afafad48d4d52e6f119bdd7` and its exact workflow scope.
- This PR does not dispatch or rerun the workflow.
- No tests, SQL, Django commands, database connections, migrations, production operations or deployment were performed for this correction.
- Future workflow dispatch requires explicit owner approval for the exact run scope under `AGENTS.md` / LOG-857.
- Physical Design Freeze remains NO; Global Implementation Authorization remains NO-GO outside separately approved slices.
