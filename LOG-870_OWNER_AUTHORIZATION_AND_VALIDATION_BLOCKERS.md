# LOG-870 — Owner Authorization Reconciliation and Validation Blockers

**Date:** 2026-12-06  
**Repository:** `reza-7367/LOGISTICS`  
**Branch baseline:** `main`  
**Baseline HEAD reviewed:** `7f7fb6c8e00f9efca3f139e77f67e004bbfb4f76`  
**Previous checkpoint:** LOG-869 / PR #4 merged; C1 `FOR NO KEY UPDATE` design is owner-approved.

## 1. Owner authorization received

The Product Owner authorized the two bounded activities proposed after LOG-869:

1. E0 current-schema catalog capture limited to:
   - the FK `stores_vendor.user_id → accounts_user.id`;
   - the unique index on `stores_vendor.user_id`.
2. Focused C1 two-connection regression/classifier work, preserving the LOG-867 schedule and checking:
   - emitted target-User lock SQL;
   - successful commit of both transactions;
   - absence of SQLSTATE `40P01`, `55P03`, and `57014`;
   - final Vendor, Store and active OWNER-membership invariants.

This authorization does **not** authorize Full Suite, unrelated tests, unrelated catalog capture, or changes to other application behavior.

## 2. Actual main state verified

The current `main` HEAD is `7f7fb6c8e00f9efca3f139e77f67e004bbfb4f76` (commit message: `docs(LOG-869): reconcile owner decision across current status`). The following current files were inspected directly from `main`:

- `stores/services.py`
- `stores/test_ownership_transfer_concurrency.py`
- `.github/workflows/c1-registration-vs-transfer.yml`
- `.github/scripts/c1_server_log_check.py`
- `.github/workflows/wp02-e0-current-schema-fk-catalog.yml`
- `.github/scripts/wp02_e0_current_schema_manifest.json`
- `.github/scripts/wp02_e0_current_schema_report.sh`

### C1 implementation status

The production service still uses:

```python
User.objects.select_for_update().get(
    pk=new_owner.pk,
    is_active=True,
)
```

It has **not** been changed to `select_for_update(no_key=True)`.

The existing C1 test is still the LOG-867 deadlock-reproduction/classification test. It samples the two wait edges and records SQLSTATE/server evidence, but it does not yet assert the post-remediation acceptance contract (both commits succeed, emitted SQL uses `FOR NO KEY UPDATE`, and final business state is correct). The existing classifier is also oriented around classifying the original deadlock reproduction, not a positive post-fix regression.

Therefore, dispatching the unchanged C1 workflow would repeat the old reproduction against unchanged production code; it would not qualify the approved remediation. No such redundant run was started.

### E0 scope mismatch

The existing manual current-schema E0 workflow uses a pinned 47-migration disposable PostgreSQL 18 schema. Its current report script is broader than the newly authorized capture. It currently reports:
- inbound/outbound FKs for `stores_store`, `stores_product`, `accounts_user`, and `stores_vendor`;
- unique/exclusion indexes for those relations plus `stores_storemembership`;
- required relationships including both `stores_vendor.user_id → accounts_user.id` and `orders_order.user_id → accounts_user.id`;
- additional StoreMembership unique-index assertions.

Only the Vendor-to-User FK and the Vendor user unique index are within the present authorization. Running the workflow unchanged would collect additional catalog evidence outside the approved scope. The report script must first be narrowed to the two authorized objects; the disposable database/migration setup can remain pinned if still required by the FK dependency.


### Additional E0 baseline-guard blocker

The E0 workflow's baseline guard also compares the entire `stores` directory and all repository `*.py` files against baseline `53ee352320f37653d9c60be1615a21e6f59d5a7a`. The verified baseline-to-current-main comparison shows the C1 test file `stores/test_ownership_transfer_concurrency.py` was added after that baseline. Because it is inside the guarded `stores` path, the current E0 workflow will classify this test-only addition as application-source drift and stop before catalog capture. No production source or migration file appears as changed in that comparison. The guard must be narrowed to exclude test-only files while continuing to fail closed on production source and migration drift.

## 3. Execution disposition

**Neither E0 nor C1 was executed in this session.**

The connected GitHub toolset available to this session can inspect repository files and create branches/PRs, but it exposes no GitHub Actions `workflow_dispatch` operation. The read-only GitHub fetch interface cannot dispatch a workflow. Re-running the historical LOG-867 run was deliberately not used as a substitute because it would execute the old test against unchanged code and would not validate the approved design.

No SQL, catalog query, Django command, test, workflow, or CI job was run. No application code, test, workflow, script, schema, migration, or data was changed in this checkpoint.

## 4. Required next bounded actions

1. Narrow `.github/scripts/wp02_e0_current_schema_report.sh` so the E0 artifact contains only the authorized `stores_vendor.user_id → accounts_user.id` FK attributes and the valid unique index on `stores_vendor(user_id)`. Keep the output self-identifying (PostgreSQL/PostGIS version, database, migration manifest and exact main commit). Then dispatch the existing manual E0 workflow once and independently inspect its artifact.
2. Before changing production code, obtain explicit authorization for the single approved implementation edit in `stores.services.transfer_store_ownership`: change only the target User re-read to `select_for_update(no_key=True)`, preserving `is_active=True`, transaction boundary, Store/Membership lock order, ownership validation and Vendor `get_or_create`.
3. In the same focused C1 implementation slice, update the existing regression/classifier to assert the post-fix contract. Dispatch only `c1-registration-vs-transfer.yml` once after the implementation is present. Do not run Full Suite or unrelated workflows.
4. Reassess the C1 result only from the exact run commit, run ID, job logs and uploaded artifact. Do not infer success from source changes alone.

## 5. Gates remain unchanged

- C1 design: **OWNER-APPROVED**.
- C1 production implementation: **NOT IMPLEMENTED**; separate implementation authorization is still required.
- E0 exact-scope capture: **AUTHORIZED, NOT EXECUTED**; current workflow report scope must be narrowed first.
- C1 positive regression: **AUTHORIZED IN PRINCIPLE, NOT UPDATED OR EXECUTED**; it depends on the separately authorized production edit.
- C2/C3/C4/O1: **OPEN**.
- Global Store/Product writer inventory: **INCOMPLETE**.
- Physical Design Freeze: **NO**.
- Implementation Authorization: **NO-GO** for gated code/schema work.

This record documents the authorization and the verified blockers. It is not evidence that either validation passed.
