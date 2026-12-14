## LOG-921 C4/S.3 — fifth runtime result: complete evidence contract PASS — 2026-12-14

Owner-approved manual run [49374729750](https://github.com/reza-7367/LOGISTICS/actions/runs/49374729750) completed successfully on `main` commit `e2802a4ae93b89cb83e54f8589c099a9bee7507c`; job [151956809710](https://github.com/reza-7367/LOGISTICS/actions/runs/49374729750/job/151956809710) completed SUCCESS. The exact two approved focused tests passed (2/2; command exit code 0). The summary reports `evidence_complete=true`, two expected/two observed records, and an empty `validation_errors` list. The transfer-first negative control is PASS: Admin confirmation and POST returned 200, Store protection was reported, Store remained with the target Vendor, neither target User nor Vendor was deleted, and prior owner membership history was preserved. The race record is `DEADLOCK_PROVEN`; all recorded invariants passed, including three distinct worker/observer PIDs, READ COMMITTED isolation, reciprocal waits, exactly one 40P01 victim, final-state consistency, and closed worker backends.

PostgreSQL 18.6 server log independently confirms the corrected exact parent-table order for UserAdmin Collector PID 171: `DELETE FROM "stores_vendor"` at 19:39:02.556 UTC, followed by `DELETE FROM "accounts_user"` at 19:39:02.614 UTC. Ownership-transfer PID 172 and UserAdmin PID 171 formed the reciprocal transaction-ID wait cycle; PostgreSQL raised SQLSTATE `40P01` at 19:39:07.607 UTC and selected ownership transfer as the victim. The UserAdmin request completed with HTTP 302 while ownership transfer rolled back with OperationalError/40P01. This proves the controlled C4/S.3 race and validates PR [#72](https://github.com/reza-7367/LOGISTICS/pull/72)'s exact-table validator correction at runtime.

Artifact [16801037543](https://github.com/reza-7367/LOGISTICS/actions/runs/49374729750/artifacts/16801037543), ZIP SHA-256 `12e0df9bd6e8422a7b7bbb9edc60b4ae7c50eb9631f5ff84dac36db5dc626380`; ZIP digest matches GitHub's published artifact digest. All seven entries in `SHA256SUMS` verified successfully. Source manifest identifies the tested commit above. PostgreSQL server log is present. One non-fatal environment warning remains: GDAL 3.8.4 does not provide the blocking file/network access protection available in GDAL 3.9+; it did not fail either focused test or the evidence contract.

**Disposition:** C4/S.3 runtime evidence contract = COMPLETE/PASS for the exact controlled schedule and test scope. This is not a global lock-graph proof or a production qualification. No deadlock remediation has been implemented or authorized by this run. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside separately approved narrow slices. Any remediation proposal must be separately reviewed and authorized before implementation.

## LOG-921 C4/S.3 — fourth runtime result and exact-DELETE validator correction — 2026-12-14

Owner-approved manual run [49373392337](https://github.com/reza-7367/LOGISTICS/actions/runs/49373392337) completed on `main` commit `c456fa23cd0b8934ca698627a5e54b674aec7221`; its only job completed with FAILURE in the final evidence-validation step. The two approved focused tests both passed (2/2; test command exit code 0). The transfer-first negative-control record is PASS, including the transfer-created OWNER membership PK (2), Store protection, retained User/Vendor and preserved prior membership history. The race record is `DEADLOCK_PROVEN`: PostgreSQL 18.6 / READ COMMITTED recorded reciprocal transaction-ID waits between UserAdmin/Django Collector PID 145 and real ownership-transfer PID 146; SQLSTATE `40P01`, with ownership-transfer as the victim. The exact Admin Collector statements in PID 145's server log are `DELETE FROM "stores_vendor"` at 19:32:01.316 UTC followed by `DELETE FROM "accounts_user"` at 19:32:01.355 UTC. Thus the intended SQL ordering is present in the raw evidence.

The sole summary validation error was `server log does not prove Vendor DELETE preceded User DELETE`. This was a validator false negative: its broad substring check for `accounts_user` classified earlier dependent-table cleanup statements (`accounts_user_groups`, `accounts_user_user_permissions`, `accounts_useraddress`) as the parent `accounts_user` DELETE. It compared those earlier statements against the Vendor DELETE and incorrectly rejected the correct order. Artifact [16799159621](https://github.com/reza-7367/LOGISTICS/actions/runs/49373392337/artifacts/16799159621), ZIP SHA-256 `c91826562b8fb85da4082c5d2ad2c339ed829666953b0a060596bdfcbbf32dea`; the downloaded ZIP digest matched GitHub's artifact digest and all seven internal SHA256SUMS entries verified.

Workflow-only correction PR [#72](https://github.com/reza-7367/LOGISTICS/pull/72) merged to `main` at `14369630592672b3f12bd72c5e2b536538d60113`. The validator now matches the exact quoted SQL fragments `delete from "stores_vendor"` and `delete from "accounts_user"`, excluding similarly prefixed dependent tables. No application code, schema, migrations or production behavior changed. No tests, Django commands, SQL, database connections or Actions runs were executed for PR #72. **Disposition:** real C4/S.3 deadlock remains PROVEN for the exact controlled schedule; both focused tests and both structured records passed, but the complete evidence contract remains RUNTIME OPEN because the validator correction has not yet been runtime-validated. A new exact-scope manual run requires separate explicit owner approval. No deadlock remediation is implemented or authorized. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved narrow slices.

# LOG-921 — C4/S.3 User deletion versus ownership-transfer source audit and runtime proposal

## LOG-921 C4/S.3 — third runtime result and evidence-recorder correction — 2026-12-14

Owner-approved manual run [49253069063](https://github.com/reza-7367/LOGISTICS/actions/runs/49253069063) completed on `main` commit `d9abdf01954c7bba2cef64a7943e69deea0c38b6`; the sole job's two focused cases both passed (2/2; focused test command exit code 0). The race case again proved a real PostgreSQL `40P01` two-way transaction-lock deadlock on disposable PostgreSQL 18.6 / READ COMMITTED: UserAdmin/Django Collector PID 180 and ownership-transfer PID 181 waited reciprocally; ownership-transfer was the victim. The transfer-first negative-control assertions also passed, including Store protection, User/Vendor retention, Admin confirmation GET/POST and old-owner membership history.

The workflow nevertheless concluded FAILURE because the final evidence validator found one false negative-control invariant: `transfer_created_target_owner_membership_before_isolation`. The artifact showed the transfer-created membership was found and removed, but the test serialized its Django model instance's `pk` after calling `Model.delete()`; Django clears that in-memory primary key, so the recorded PK became null and the invariant evaluated false. This is a test evidence-recorder defect, not a production-path or behavioral test failure. Both expected JSON records were present. Artifact [16735236016](https://github.com/reza-7367/LOGISTICS/actions/runs/49253069063/artifacts/16735236016), ZIP SHA-256 `922844e44399efd7584ae9a5fc77a9415cee420d37f7f47e11e6a23fc26f5fb3`; all seven internal SHA256SUMS entries verified. The downloaded ZIP digest matched GitHub's artifact digest.

Test-only correction PR [#71](https://github.com/reza-7367/LOGISTICS/pull/71) is merged at `5db770c18d65a7fe325887da0aad92bbede28cbf`: capture the membership PK before deletion, then use that immutable value for the absence assertion, structured record and invariant. No production code, schema, migration or workflow changed. No tests, Django commands, SQL, database connections or Actions runs were executed for PR #71. **Disposition:** C4/S.3 deadlock remains PROVEN for the exact controlled schedule; both focused test methods now pass, but the complete evidence contract remains RUNTIME OPEN until the corrected recorder is validated by a separately approved manual run. No deadlock remediation is implemented or authorized. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved narrow slices.


**Date:** 2026-12-13  
**Repository:** `reza-7367/LOGISTICS`  
**Branch:** `main`  
**Reviewed baseline:** `65cd0b932403e3be044983c508b7483b8510f52a`  
**Scope:** bounded source audit followed by owner-approved implementation of the two focused tests and manual-only workflow. No tests, Django commands, SQL, migrations, database connections or workflow dispatch were executed.

## 1. Executive disposition

C3/S.2 is now runtime-qualified only for its two named post-remediation READ COMMITTED schedules (LOG-920, run `49146338690`). C4/S.3 remains a separate, unproven candidate.

C4 concerns the real `accounts.admin.UserAdmin` deletion path racing the real `stores.services.transfer_store_ownership` service when the transfer target is an existing User with an existing Vendor row but that Vendor owns no Store.

The source still supports a conditional Vendor/User cycle:

1. Django's UserAdmin Collector may delete the target Vendor row before it deletes the target User row.
2. Ownership transfer locks the target User with `SELECT FOR NO KEY UPDATE`, obtains or reuses the target Vendor, and changes the Store's Vendor reference.
3. The Store→Vendor FK is deferred. Its check may wait on the Vendor row being deleted by the Collector.
4. The Collector may then wait to delete the User row held by the transfer.

This is not yet a proven lock graph. The exact Collector statement order and both reciprocal wait edges must be observed. No C4 remediation or lock-order change is recommended from source inspection alone.

**Disposition:** C4/S.3 = SOURCE-SUPPORTED / CONDITIONAL TWO-CONNECTION CANDIDATE / RUNTIME OPEN.  
**Next gate:** a separate exact owner approval is required before manually dispatching the implemented workflow.

## 2. Reviewed current source

The current `main` baseline was `65cd0b932403e3be044983c508b7483b8510f52a`.

| Path | Current blob SHA | Relevant finding |
|---|---|---|
| `accounts/admin.py` | `6b0aa68fb0c2b914aff170c486a8b0c37312099d` | `UserAdmin` subclasses Django `BaseUserAdmin`; it prevents self-deletion only. No custom delete/Collector lock protocol is present. |
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` | Custom User model; `UserAddress` is account-owned data to enumerate in the deletion preview. |
| `stores/models.py` | `2d35ddf17ba00c2e152541f61de81f3899915ba0` | `Vendor.user` is OneToOne/CASCADE; `Store.vendor` is PROTECT; several Store/business evidence models protect User actors. |
| `stores/services.py` | `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328` | Ownership transfer locks Store and old-owner membership, then target User with `select_for_update(no_key=True)`, then `Vendor.objects.get_or_create`, then updates `Store.vendor`. |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` | Fulfillment authorization actors have PROTECT references to User; those rows must be absent for the target account. |
| `AGENTS.md` | `912b2083568db96985613e38272d8122c2f823f6` | Focused tests and every manual workflow run require separate explicit owner approval; CI remains manual-only. |

### 2.1 UserAdmin deletion path

The registered `UserAdmin` inherits Django's standard delete view and Collector behavior. Its only custom delete guard rejects deletion of the requesting administrator's own account. For another target account, the ordinary delete permission and Collector path remain available.

The runtime proposal must use the real registered UserAdmin delete endpoint and its confirmation flow, not a direct `User.delete()`, queryset delete, mocked Collector, or hand-written DELETE statement.

### 2.2 Ownership-transfer lock prefix

The current service sequence is:

1. `_lock_store(store)`;
2. `_require_owner(actor, store)` (old-owner membership);
3. target User re-read under `select_for_update(no_key=True)`;
4. active OWNER membership consistency check and target membership lookup;
5. `Vendor.objects.get_or_create(user=new_owner)`;
6. old/target membership changes;
7. `store.vendor = new_vendor` and Store save.

The C1 change to `FOR NO KEY UPDATE` is already present. It addresses a different FK KEY SHARE compatibility issue; it does not by itself prove safety of the separate Vendor-row delete versus deferred Store→Vendor check.

## 3. Required schema evidence already available

The proposal relies on previously verified disposable-schema catalog captures, not on production assumptions:

- LOG-873/E1 run `47700284161`, exact 47-migration manifest, PostgreSQL 18.6/PostGIS 3.6.4, captured `stores_store.vendor_id → stores_vendor.id` as validated/enforced, DEFERRABLE INITIALLY DEFERRED, NO ACTION.
- LOG-870/E0 run `47670969718` captured `stores_vendor.user_id → accounts_user.id` as DEFERRABLE INITIALLY DEFERRED and the immediate unique index on `stores_vendor.user_id`.

These catalog facts establish the schema prerequisites in those disposable databases only. They do not prove Collector order, runtime waits, deployed schema identity, or a deadlock.

## 4. Strict fixture requirements

Use one job-local disposable database. The target account N must satisfy all of the following before the experiment:

- N exists and is active.
- N has exactly one existing Vendor row V.
- V owns no Store.
- N has no StoreMembership rows, StoreEditRequest actor references, StoreCourierNomination actor references, Store readiness/handover/return/non-handover actor references, fulfillment authorization actor references, Orders, or any other direct/transitive PROTECT dependant.
- Any UserAddress rows must either be absent or explicitly enumerated as expected CASCADE data.
- The real UserAdmin collector preview must show empty `protected` and `perms_needed`, and the exact User/Vendor plus explicitly allowed cascade rows only.
- No historical Order, fulfillment, return, custody, handover, courier, or other business evidence may be removed.
- The Store S being transferred must be a separate valid Store owned by a different Vendor, with one active OWNER membership for the transfer actor. The target account must not already have a membership in S.

If the collector preview contains any protected dependant, unexpected model count, or historical business record, stop before deletion. Do not weaken PROTECT relationships or broaden the fixture to force deletion.

## 5. Focused runtime harness — implemented, not executed

### Real application paths

- Deletion: registered `accounts.admin.UserAdmin` delete view and real Django Collector.
- Transfer: real `stores.services.transfer_store_ownership(actor=..., store=..., new_owner=...)`.
- Isolation: READ COMMITTED only for this initial qualification.
- Database: workflow-local disposable PostgreSQL 18/PostGIS.
- Connections: separate Admin and transfer worker connections plus a third scheduler/observer connection.
- No production/staging database, migration change, schema change, or live user/store data.

### Candidate schedule

1. A third connection establishes a deterministic gate for the target Vendor DELETE statement in the disposable database.
2. The real UserAdmin delete request starts and reaches the target Vendor DELETE. Capture the actual Collector SQL and confirm the Vendor tuple is locked before the User deletion statement.
3. Release the transfer worker. It must execute the real Store-first prefix, acquire the target User `FOR NO KEY UPDATE`, reuse the existing Vendor, update Store.vendor, and reach the deferred Store→Vendor FK check.
4. Observe the transfer worker waiting on the Admin worker's Vendor row using exact backend PID and `pg_blocking_pids()` evidence.
5. Release the Admin-side gate so the Collector proceeds to delete User N. Observe whether it waits on the transfer worker's User row, completing a reciprocal wait graph.
6. Accept a deadlock only if PostgreSQL server-log DETAIL names both backend PIDs and SQLSTATE `40P01` is captured. Otherwise classify only what the evidence supports: one-way serialization, not observed, or inconclusive.
7. Capture commit/rollback outcome, exact SQL, `pg_stat_activity`, `pg_locks`, all blocker edges, final User/Vendor/Store/membership rows, and prove no experiment backends remain.

The gate must not replace or mock the UserAdmin Collector, ownership-transfer service, target User lock, Vendor lookup, Store update, or deferred FK check. The implementation proposal must first prove that its gate pauses at the intended point after the Vendor row lock is acquired and does not change the production code path.

### Negative control / invariant case

A separate bounded control should let ownership transfer commit before attempting UserAdmin deletion. The admin collector preview must then report the target Vendor as protected by Store S, and the delete request must not remove User, Vendor, Store, or business history. This verifies the normal PROTECT boundary; it is not a deadlock test.

### Proposed test labels and workflow scope

If implementation is approved, keep the test module and workflow dedicated to C4:

- Module: `accounts/tests_log921.py`
- Class: `accounts.tests_log921.UserAdminDeleteOwnershipTransferRaceTests`
- Candidate race label: `accounts.tests_log921.UserAdminDeleteOwnershipTransferRaceTests.test_useradmin_vendor_delete_vs_real_ownership_transfer`
- Negative-control label: `accounts.tests_log921.UserAdminDeleteOwnershipTransferRaceTests.test_transfer_first_makes_target_vendor_protected`
- Manual-only workflow: `.github/workflows/log-921-c4-user-delete-ownership-transfer.yml`
- Exact allowlisted input: `log-921-c4-user-delete-ownership-transfer`

These exact labels and paths are now implemented on `cloud/log-921-c4-user-delete-ownership-transfer`. The workflow accepts only `workflow_dispatch`, is restricted to `main`, checks the audited source-file blob manifest, uses disposable PostgreSQL 18/PostGIS, validates structured evidence and the PostgreSQL server deadlock DETAIL, and uploads artifacts even after failure. The implementation has not been executed.

## 6. Acceptance and stop conditions

A valid run must include:

- successful exact baseline/source guard and disposable database setup;
- real UserAdmin collector preview with exact object IDs/counts and empty PROTECT/perms-needed sets;
- actual Collector SQL proving Vendor-before-User ordering (or proving that ordering does not occur);
- transfer SQL showing target User lock mode, Vendor reuse, Store.vendor update and deferred FK wait point;
- three distinct backend PIDs and exact `pg_blocking_pids()` edges;
- PostgreSQL server deadlock DETAIL with both PIDs and `40P01` if and only if a deadlock is claimed;
- final-state invariants, cleanup, no residual experiment backends, and evidence checksums.

Stop immediately if:
- any unexpected PROTECT dependency or business-history row appears;
- Collector SQL/order differs from the proposed schedule;
- the gate cannot prove it pauses after the Vendor row lock without changing the real path;
- the real Admin or transfer entry point is not reached;
- evidence lacks either reciprocal edge, final outcome, cleanup, or artifact integrity.

A timeout, a single wait edge, FK metadata, or a Collector preview alone is not a deadlock proof.

## 7. Governance and remaining gates

- C3/S.2: CLOSED only for LOG-920's two exact READ COMMITTED schedules.
- C4/S.3: SOURCE-SUPPORTED / CONDITIONAL TWO-CONNECTION CANDIDATE / RUNTIME OPEN.
- C2: OPEN / EVIDENCE-FIRST.
- O1 broader/global writer inventory: OPEN.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.
- No tests, SQL, Django commands, migrations, database connections or workflow dispatches were run for LOG-921.

**Implementation decision:** owner approval received. Implementation is merged to `main` via [PR #66](https://github.com/reza-7367/LOGISTICS/pull/66), commit `4e84fa4d6a7f7fd0bf8851783a1ed1dee65f4c64`. Approval to implement does not authorize dispatch; the exact runtime run needs its own separate approval.


## 8. Owner-approved implementation checkpoint — 2026-12-13

Implementation is present on branch `cloud/log-921-c4-user-delete-ownership-transfer`:

- `accounts/tests_log921.py` — `UserAdminDeleteOwnershipTransferRaceTests`.
- Race case: `test_useradmin_vendor_delete_vs_real_ownership_transfer`.
- Negative control: `test_transfer_first_makes_target_vendor_protected`.
- Workflow: `.github/workflows/log-921-c4-user-delete-ownership-transfer.yml`.
- Exact workflow input: `log-921-c4-user-delete-ownership-transfer`.

The race invokes the real registered UserAdmin delete-confirmation POST and the real ownership-transfer service on separate worker connections. The disposable-database-only gate is an `AFTER DELETE` trigger on the target Vendor: it pauses after the Vendor tuple has been deleted inside the still-uncommitted Collector transaction. A third observer connection holds/releases the advisory gate. The transfer worker must then be observed waiting at deferred FK commit; after gate release, the Admin worker must be observed waiting on the target User held by transfer. The test captures both `pg_blocking_pids()` edges, a `pg_locks` snapshot, READ COMMITTED, exact Collector/transfer SQL through PostgreSQL logs, SQLSTATE and final state. A deadlock is claimed only when exactly one worker receives `40P01`; the workflow separately validates verbose server-log DETAIL naming both PIDs and both reciprocal edges.

The negative control commits transfer first and first verifies that the real service created the target OWNER membership. Because that membership's own User FK is also PROTECT, the test then removes only this test-generated membership row to isolate the independent `Store.vendor=PROTECT` edge. The registered UserAdmin delete endpoint must report the exact Store in its protected preview, remain on the protected confirmation page, and preserve User, Vendor and Store. The old owner's inactive membership history remains intact. This is a disposable-test fixture isolation step, not an application behavior or production-data operation.

The workflow is manual-only and main-only, accepts only the exact allowlisted input, pins the source files audited in LOG-921 by Git blob SHA, uses disposable PostgreSQL 18/PostGIS, and uploads structured JSON, SQL/test/server logs and SHA-256 manifests.

**Execution status:** implementation only. No tests, Django commands, SQL, migrations, database connections or Actions dispatches were run. C4/S.3 remains runtime-open. A separate exact owner approval is required before the manual workflow run. No production/staging data, schema or configuration is touched.


## LOG-921 runtime evidence review and harness correction — 2026-12-14

The first owner-run manual workflow, [run 49157009578](https://github.com/reza-7367/LOGISTICS/actions/runs/49157009578), reproduced a real PostgreSQL two-backend deadlock: SQLSTATE `40P01`; UserAdmin/Django Collector backend PID 164 and ownership-transfer backend PID 165 formed reciprocal transaction-lock waits. This establishes the C4/S.3 deadlock for the controlled disposable PostgreSQL 18.6 / READ COMMITTED schedule. The workflow itself was red and its evidence package was incomplete because both focused test methods failed in post-schedule harness assertions; therefore the two-test workflow/evidence contract is not yet qualified.

The two test-only corrections were merged in [PR #67](https://github.com/reza-7367/LOGISTICS/pull/67), merge commit `a692c043a503f2e4eb70fc607639d5bf3cacc781`: (1) worker cleanup now checks only the two worker backend PIDs; the observer PID is the still-open test-runner connection and must not be required to close before TransactionTestCase teardown; (2) the negative control identifies the protected Store by its Django model label and primary key from raw `NestedObjects.protected` instances, rather than comparing localized/display-formatted strings. Production Admin, service, model, migration, schema and workflow scope are unchanged. No test, Django command, SQL, database connection or Actions workflow was run while preparing this correction.

**Disposition:** C4/S.3 deadlock = PROVEN for the exact observed controlled schedule. Test harness / structured artifact validation = OPEN pending a new separately approved manual run. The prior run is historical proof, not a passing workflow. No remediation has been implemented or authorized by this test-only correction. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved narrow slices.


## Second owner-run runtime result — 2026-12-14 (run 49233228242)

The second owner-run manual execution, [run 49233228242](https://github.com/reza-7367/LOGISTICS/actions/runs/49233228242), ran on main at exact commit 2e3f406232684f5965cd89a1e18424a4e833ea95. Source-manifest verification, environment setup, PostGIS, migrations, PostgreSQL log capture and artifact upload all passed. The focused command ran both approved tests (7.640 seconds): the real UserAdmin-delete/ownership-transfer race passed; the transfer-first negative control failed at accounts/tests_log921.py:559 while matching the protected Store identity. The test command exit code was 1.

The passing race test again proves the controlled C4/S.3 deadlock. PostgreSQL 18.6 logged SQLSTATE 40P01: ownership-transfer PID 146 waited on UserAdmin Collector PID 145, while PID 145 waited on PID 146. The server log identifies PID 146 at COMMIT and PID 145 executing the real DELETE FROM accounts_user; the deadlock context was the Vendor tuple lock. The structured race record confirms both reciprocal wait edges, both ungranted transaction-ID waits, READ COMMITTED, three distinct backend PIDs, closed worker backends and final-state invariants.

Artifact ID 16726003608; GitHub artifact SHA-256 b21c9b2693495410c32afd121f6f2c9669b130b1ed88aaefa985645103ebf047. The archive contains only one of the two expected records; evidence_complete=false, and the final validator correctly failed. The negative-control test deliberately removes the transfer-created target OWNER membership to isolate Store.vendor=PROTECT, but its post-Admin assertion incorrectly expected that deliberately deleted membership to exist again. PR [#69](https://github.com/reza-7367/LOGISTICS/pull/69), merged as 6a91ac7aa7ba331fb7e7d2744f94cfda2960a7a6, corrects that contradictory assertion, uses concrete-model identity labels and improves failure diagnostics. This is test-only; no production behavior, schema, migration or workflow changed. No tests were run while preparing PR #69.

**Disposition:** C4/S.3 deadlock = PROVEN again for the exact controlled schedule. The race test now passes. The negative control and two-record evidence contract remain OPEN pending a new separately approved manual run. PR #69 is merged but not yet runtime-validated. No deadlock remediation has been implemented or authorized. Physical Design Freeze = NO; Global Implementation Authorization = NO-GO outside approved narrow slices.


## LOG-922 — disposition after Logistics-first scope decision (2026-12-14)

The owner approved keeping the LOGISTICS project focused on Logistics. The LOG-921 C4/S.3 evidence remains valid for the exact controlled PostgreSQL 18.6 / READ COMMITTED UserAdmin deletion versus ownership-transfer schedule documented above. The evidence is preserved; no remediation is being implemented in this project now.

**Current disposition:** defer Accounts/Stores user-deletion and ownership-transfer remediation to future PinMarket Accounts/Stores redesign. Do not treat the finding as fixed, resolved, or globally irrelevant. Reopen within LOGISTICS only if a concrete, reproducible effect on a Logistics-owned acceptance flow is demonstrated. Minimal read-only contract inspection and bounded integration work remain allowed; broad Accounts/Stores redesign does not.

This is a project-scope decision only. No application behavior, schema, migration, workflow, test authorization, Physical Design Freeze, or global implementation authorization changes.
