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


## 7. Post-merge runtime validation results (2026-12-06)

Sections 3–6 above describe the state before these runs and are preserved as historical. The next-sequence items 2 and 3 were executed once each.

| Item | Result |
|---|---|
| Main HEAD used by both runs | `c0b777504e5d8af1902d67ad365c1fbdb96a0d7c` (differs from merged implementation commit `392ca96…` only in documentation files) |
| **E0 run** | `47668662236`, job `146142406654`, conclusion **failure**; artifact `15995329812` (`wp02-e0-current-schema-fk-catalog`, 2,140 bytes; contents not downloadable from the execution environment) |
| E0 steps that passed | baseline-drift guard ("Only the approved C1 production edit and test-only files differ from the pinned baseline"), preflight on PostgreSQL 18.6, migration of exactly 47 migrations with Django 6.1.3 |
| E0 failing step | report: `ERROR: invalid input syntax for type json … LINE 44: AND k.referencing_columns = '[user_id]'::jsonb … Token "user_id" is invalid`. Cause (source reading): the report SQL is inside a bash double-quoted string, so the double quotes of the literals `'["user_id"]'` / `'["id"]'` / `'["user_id"]'` were removed by the shell. This is a defect in the report script, not a database finding |
| E0 evidence obtained | **none** for the Vendor FK or the unique index; the report emitted no JSON |
| **C1 run** | `47668831836`, job `146142945654`, conclusion **success**; artifact `15995553079` (`c1-registration-vs-transfer-evidence`, 12,752 bytes; evidence read from the job log, which prints the evidence JSON and the classifier output) |
| C1 schedule | unchanged from LOG-867: R (real `store_register`) paused after its final weekly-hours INSERT; T (real transfer) blocked at `INSERT INTO "stores_vendor"` with `pg_blocking_pids = [R]`; R released |
| C1 target-User SQL | `… FROM "accounts_user" WHERE ("accounts_user"."is_active" AND "accounts_user"."id" = %s) LIMIT 21 FOR NO KEY UPDATE` |
| C1 outcome | R returned 302 and T returned Store S; SQLSTATEs of both are none (no `40P01`, `55P03`, `57014`, no other error); `Ran 1 test … OK` |
| C1 final state | one Vendor for N; Stores S and the registered Store both reference it; each has exactly one active OWNER membership for N; A's OWNER membership on S present and inactive; seven weekly-hours rows for the registered Store |
| C1 server log / classifier | no `deadlock detected` marker in the PostgreSQL server log; all seven acceptance checks true; `final_classification = C1_REMEDIATION_PASSED` |

**Scope and limits.** The C1 pass covers the exact two-connection schedule above only; it does not show that other registration or ownership-transfer interleavings are safe. The earlier LOG-867 deadlock remains historical evidence for the pre-change code. The new test records only T's own wait observation (the evidence has no `t_pid` field); the first wait edge is nevertheless shown by `pg_blocking_pids = [193]` for the T backend in the snapshot.

**E0 is not validated.** Per the task, neither workflow was repeated and no script was changed. A correction of the report script (for example building the JSON comparison values with `jsonb_build_array` instead of quoted literals) and a single re-dispatch need separate owner authorization.

C2, C3, C4 and O1 remain open. The global Store/Product writer inventory remains incomplete. No Full Suite or unrelated workflow was run. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the authorized C1 slice.

### Remaining blockers

1. E0 report-script quoting defect (above): correction and one re-dispatch need owner authorization.
2. Closing LOG-870 as a whole needs the E0 evidence; the C1 acceptance evidence has passed for its exact schedule.

## 8. LOG-870 E0 report correction — owner-authorized follow-up (2026-12-06)

The Product Owner explicitly authorized (a) correction of the E0 report script, (b) reconciliation of contradictory LOG-870 status documentation, and (c) exactly one subsequent E0 execution. C1 must not be dispatched again; no C1/C3/C4 tests or Full Suite are authorized.

### Script correction committed

- Corrected `.github/scripts/wp02_e0_current_schema_report.sh` on `main`.
- Replaced the three JSON-text comparisons for ordered FK/index column arrays with PostgreSQL-native constructors:
  - `k.referencing_columns = jsonb_build_array('user_id')`
  - `k.referenced_columns = jsonb_build_array('id')`
  - `k.key_columns = jsonb_build_array('user_id')`
- This removes dependence on JSON double-quote characters surviving the Bash double-quoted SQL argument. It does not change catalog scope, migrations, schema, production application code, or the E0 assertions.
- Correction commit: `8f18659252c2fa7880ae6aeb51b816f1d6fc808b`.

### Execution status and hard boundary

The connected GitHub integration exposes read operations and repository-file writes, but no Actions `workflow_dispatch` operation. Therefore this session has **not** dispatched E0 and has not claimed a rerun. The authorized one-time rerun remains pending a manual dispatch of `.github/workflows/wp02-e0-current-schema-fk-catalog.yml` on `main` at the corrected commit (or its documentation-only descendant), followed by independent inspection of that single run's job log and artifact.

Do not dispatch C1 again. Do not use `rerun_failed_workflow_run_jobs` on the prior E0 run: that would rerun the old commit and would not test the corrected script. Do not start a second E0 attempt if the one authorized attempt has already been dispatched elsewhere.

### Current classification

- E0 script: **CORRECTED; NOT RUNTIME-REVALIDATED**.
- Prior E0 run `47668662236`: remains a failed historical run caused by report serialization/quoting; it produced no valid FK/index evidence.
- C1 run `47668831836`: remains **PASSED for its exact tested schedule**; no rerun authorized.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside the explicitly approved narrow C1 implementation.
- LOG-870 cannot be closed until the one corrected E0 run succeeds and its artifact is independently verified.


## LOG-870 — corrected E0 runtime evidence (2026-12-06)

**Result: PASS for the exact authorized E0 scope.** Workflow run [47670969718](https://github.com/reza-7367/LOGISTICS/actions/runs/47670969718), attempt 1, was manually dispatched on `main` at commit `14ae0899ccdef18480813affb5ca3462b85aac26`. Job `146149744885` completed successfully; all workflow steps passed, including baseline-drift guard, PostgreSQL preflight, pinned migration application, report generation, and artifact upload.

**Artifact:** [`wp02-e0-current-schema-fk-catalog`](https://github.com/reza-7367/LOGISTICS/actions/runs/47670969718#artifacts) — artifact ID `15996627652`, 4,090 bytes, SHA-256 `36d6603f0ac90601653d9ce54fc51e98dc59a0920ebcc2bb2ffb4bb79a365fc0`. The downloaded ZIP was inspected directly; its `run-context.txt` identifies the same commit/run and `postgis/postgis:18-3.6` image.

**Provisioning evidence:** `pinned-manifest.json` and `migrate.log` agree on exactly 47 migrations, with Django 6.1.3 reporting “Applied exactly 47 migrations”. PostgreSQL reports version 18.6; PostGIS extension version is 3.6.4.

**FK evidence (only authorized relationship):** exactly one matching FK, `stores_vendor.user_id → accounts_user.id`, constraint `stores_vendor_user_id_fcfb54cc_fk_accounts_user_id`; one referencing and referenced column; `convalidated=true`, `conenforced=true`, `condeferrable=true`, `condeferred=true`, MATCH SIMPLE, and NO ACTION for update/delete. Definition: `FOREIGN KEY (user_id) REFERENCES accounts_user(id) DEFERRABLE INITIALLY DEFERRED`.

**Unique-index evidence (only authorized index):** `stores_vendor_user_id_key`, unique B-tree on `stores_vendor(user_id)`; one key column, no included columns, no predicate; `indisvalid=true`, `indisready=true`, `indislive=true`, `indimmediate=true`, not primary/exclusion, NULLS DISTINCT; backing constraint is validated, enforced, non-deferrable UNIQUE(user_id).

**Scope boundary:** this qualifies only the Vendor-to-User FK and Vendor.user_id unique index in the pinned disposable current-schema database. It does not capture Product.store_id, other FK/index relations, or prove the global Store/Product lock graph. C1 remains passed only for its exact tested schedule. C2, C3, C4 and O1 remain open; global writer inventory remains incomplete. Physical Design Freeze remains **NO** and global Implementation Authorization remains **NO-GO** outside the approved C1 slice. No additional tests or workflows were run.


## 10. Final disposition — LOG-870 bounded scope closed (2026-12-06)

**Status: CLOSED for the explicitly authorized C1 + E0 scope.**

- C1 positive regression: PASS for the exact LOG-867 two-connection schedule, run `47668831836`, job `146142945654`, classifier `C1_REMEDIATION_PASSED`.
- Corrected E0 current-schema catalog capture: PASS, exactly once, run `47670969718`, attempt 1, job `146149744885`, artifact `15996627652`.
- E0 artifact SHA-256: `36d6603f0ac90601653d9ce54fc51e98dc59a0920ebcc2bb2ffb4bb79a365fc0`.
- E0 provisioned exactly the pinned 47-migration manifest with Django 6.1.3 on PostgreSQL 18.6 / PostGIS 3.6.4.
- Verified FK: `stores_vendor.user_id → accounts_user.id`, validated, enforced, DEFERRABLE INITIALLY DEFERRED, MATCH SIMPLE, NO ACTION on update/delete.
- Verified unique index: `stores_vendor_user_id_key` on `stores_vendor(user_id)`, unique B-tree, valid/ready/live, immediate, one key column, no predicate or included columns; backing UNIQUE constraint validated, enforced and non-deferrable.

The earlier E0 run `47668662236` is retained as a failed historical attempt and is superseded by the successful corrected run. No second E0 run was dispatched; C1 was not rerun. No Full Suite or unrelated workflow was run.

**Not implied by closure:** WP-02 and the global Store/Product writer inventory remain incomplete; C2, C3, C4 and O1 remain open; Recovery/Courier A0-I, Handoff, deterministic Mission Shipment lock ordering and OP-18 remain unresolved. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside the approved C1 slice.

**Next bounded stage:** read-only architect reconciliation of C2/C3/C4/O1, identifying source paths, exact lock edges and minimum evidence per candidate. No SQL/probe/test/CI is authorized by this closure; request separate owner approval before execution.
