# LOG-870 — C1 Remediation Implementation and E0/C1 Validation Preparation

**Date:** 2026-12-06  
**Repository:** `reza-7367/LOGISTICS`  
**Target branch:** `main`  
**Merged PR:** [#5](https://github.com/reza-7367/LOGISTICS/pull/5)  
**Merged main HEAD:** `392ca9679dadb7e3886d7124aa1c830dcb6037e5`  
**Pre-merge main baseline reviewed:** `7f7fb6c8e00f9efca3f139e77f67e004bbfb4f76`  
**Previous checkpoint:** LOG-869 / PR #4 merged; C1 `FOR NO KEY UPDATE` design owner-approved.

## 1. Owner authorizations

The Product Owner authorized:

1. E0 current-schema catalog capture limited to:
   - FK `stores_vendor.user_id → accounts_user.id`;
   - unique index on `stores_vendor.user_id`.
2. Focused C1 two-connection regression/classifier work preserving the LOG-867 schedule and checking:
   - emitted target-User lock SQL;
   - successful commit of both transactions;
   - absence of SQLSTATE `40P01`, `55P03`, and `57014`;
   - final Vendor, Store and active OWNER-membership invariants.
3. In the subsequent explicit approval, the single production implementation change:
   - only the target User re-read in `stores.services.transfer_store_ownership` changes to `select_for_update(no_key=True)`;
   - preserve `is_active=True`, transaction boundary, Store/Membership lock order, ownership validation, and Vendor `get_or_create` behavior.

No Full Suite, unrelated tests, unrelated catalog capture, schema/data change, or broad implementation work was authorized.

## 2. Verified implementation prepared on the working branch

### C1 production edit

The target User query in `stores.services.transfer_store_ownership` now uses:

```python
User.objects.select_for_update(no_key=True).get(
    pk=new_owner.pk,
    is_active=True,
)
```

No other production logic in the function was intentionally changed. This maps to PostgreSQL `FOR NO KEY UPDATE` and is limited to the exact C1 design approved by the Product Owner.

### C1 focused regression and classifier

The existing LOG-867 test module now preserves the same two-connection schedule:
- R performs the real `store_register` POST as target user N and pauses after the final weekly-hours INSERT, before its atomic block commits.
- T performs the real ownership transfer of Store S to N and must reach the Vendor unique-key wait while R is paused.
- R is released and must commit; T must resume and commit.

The positive acceptance assertions now require:
- the target `accounts_user` query emitted by T contains `FOR NO KEY UPDATE`;
- both transactions complete successfully (registration redirect and transfer result);
- no SQLSTATE `40P01`, `55P03`, or `57014`, and no other transaction error;
- exactly one Vendor exists for N;
- both the original Store S and newly registered Store R reference that Vendor;
- each Store has exactly one active OWNER membership for N;
- A's prior OWNER membership for Store S remains present but inactive;
- Store R has seven weekly-hours rows.

The server-log classifier now fails closed unless all positive evidence is present and no PostgreSQL deadlock marker/DETAIL is found. It does not claim that this exact schedule proves all C1-like schedules safe.

### E0 exact-scope report and baseline guard

The existing manual E0 workflow remains pinned to its disposable PostgreSQL 18/PostGIS 3.6 service and 47-migration manifest. Its report query and assertions have been narrowed to:
- the single FK `stores_vendor.user_id → accounts_user.id`;
- the valid, ready, live, immediate one-column unique index on `stores_vendor(user_id)`.

No other FK or index relation is emitted. The migration manifest remains as the schema-provisioning dependency, not as permission to broaden catalog capture.

The E0 baseline drift guard still protects production application files and migrations, including newly located Python/migration paths. It excludes test-only files (`test_*.py`, `*_tests.py`, and `tests/` trees) and allows exactly one production-source difference in `stores/services.py`: the approved `select_for_update()` → `select_for_update(no_key=True)` target-User lock edit. It verifies the changed lines exactly; any additional change in that file or any other production/migration drift fails the guard.

## 3. Execution disposition

**Neither E0 nor C1 has been executed after these changes.**

The connected GitHub tools available in this session can inspect and update repository files and manage pull requests, but expose no GitHub Actions `workflow_dispatch` operation. No workflow run, SQL/catalog query, Django command, or test was started. The old LOG-867 run was not rerun because it predates the remediation.

No migration, schema, database data, or unrelated application code was changed.

## 4. Repository change set

All changes are on the working branch and are included in the updated PR #5:
- `stores/services.py` — the single approved `no_key=True` lock-mode change;
- `stores/test_ownership_transfer_concurrency.py` — positive C1 regression;
- `.github/scripts/c1_server_log_check.py` — positive evidence classifier;
- `.github/workflows/c1-registration-vs-transfer.yml` — focused workflow labels;
- `.github/scripts/wp02_e0_current_schema_report.sh` — Vendor-only catalog capture;
- `.github/workflows/wp02-e0-current-schema-fk-catalog.yml` — production-only baseline guard exclusions;
- root status, roadmap, decision, handoff, and index documents.

PR #5 was merged by Merge Commit `392ca9679dadb7e3886d7124aa1c830dcb6037e5`; GitHub confirms `main` points to that SHA and PR #5 is closed/merged. The changes are now present on `main`. E0 and C1 runtime validation remain pending; no success is claimed until their exact run IDs, logs and artifacts are inspected.

## 5. Remaining gates

- C1 design: **OWNER-APPROVED**.
- C1 narrow production implementation: **OWNER-AUTHORIZED; PREPARED ON PR BRANCH; NOT RUNTIME-VALIDATED**.
- C1 positive regression/classifier: **PREPARED; NOT EXECUTED**.
- E0 exact-scope capture: **AUTHORIZED; REPORT AND GUARD NARROWED; NOT EXECUTED**.
- C2/C3/C4/O1: **OPEN**.
- Global Store/Product writer inventory: **INCOMPLETE**.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** beyond this explicitly authorized narrow C1 change.

## 6. Next execution sequence

1. **Completed:** PR #5 merged to `main` at `392ca9679dadb7e3886d7124aa1c830dcb6037e5`.
2. Dispatch the manual E0 workflow once on that exact main SHA; inspect its artifact and verify it contains only the authorized Vendor FK and unique index, with exact run commit and migration manifest.
3. Dispatch the manual C1 workflow once on that exact main SHA; inspect the exact run commit, job logs, test evidence, PostgreSQL log, and final classifier.
4. Only if both evidence sets satisfy their acceptance contracts, update the status and determine the next gate. Do not run Full Suite or unrelated workflows.
