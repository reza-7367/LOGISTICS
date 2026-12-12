> **LATEST LOG-901 HARNESS CORRECTION — 2026-12-12:** Run #4 [48978921912](https://github.com/reza-7367/LOGISTICS/actions/runs/48978921912) failed before Collector/concurrency because the real StoreAdmin request attempted to write the missing `django_admin_log` table. A harness-only correction was merged to `main` via [PR #38](https://github.com/reza-7367/LOGISTICS/pull/38), commit `68d4ca753d87c9cb081e7ee96a8259da942e78ca`: after the exact A4 51-migration baseline, it applies only official `admin.0001_initial` with dependency/history/table-delta guards; the Membership DELETE observer now checks target table, affected rowcount, exact OWNER-row absence and the still-open Admin atomic transaction. Run #4 did not exercise the old observer because `log_deletions()` precedes Collector deletion. No tests, Django command, SQL or workflow were run while preparing the correction. No fifth attempt is authorized; the fourth-run approval is consumed. Full details: `LOG-901_RUN4_HARNESS_CORRECTION.md`. C3 OPEN / NOT CLASSIFIED; C4/S.3 deferred.

> **LOG-901 RUN #1 UPDATE — 2026-12-12:** The first authorized manual run [48962790234](https://github.com/reza-7367/LOGISTICS/actions/runs/48962790234) failed before migrations or the C3 schedule. Root causes: LOG-901 omitted the E1 base-manifest environment pair required by the A4 migration helper; the always-run finalizer also could not import `FreshMarket` because the repository root was absent from `sys.path`. Both bounded harness/workflow corrections are prepared on `cloud/log-901-first-run-fixes`; no retry has run. The original one-run authorization is consumed. A second run requires fresh explicit owner approval. Full audit: [LOG-901_RUN1_FAILURE_AUDIT.md](LOG-901_RUN1_FAILURE_AUDIT.md).

# LOG-901 — C3/S.2 StoreAdmin deletion vs membership service execution proposal

**Date:** 2026-12-12  
**Repository / branch:** `reza-7367/LOGISTICS` / `main`  
**Design baseline:** `a370b24d892e623c40c285aa19fb3c3aaf79db94`  
**Scope:** C3/S.2 disposable runtime evidence package, with manual-only workflow and harness-only corrections. Four owner-authorized runs have been consumed; no fifth run is authorized.

## 1. Decision and status

**Current status: FOUR RUNTIME ATTEMPTS FAILED / INCONCLUSIVE BEFORE CONCURRENCY; HARNESS CORRECTION PREPARED; FIFTH DISPATCH NOT AUTHORIZED.** Runs #1–#4 are documented in the corresponding failure audits. Run #4 passed all 51 A4 migrations and Collector preflight, then failed at the missing `django_admin_log` table before Collector deletion. The correction was merged via PR #38, commit `68d4ca753d87c9cb081e7ee96a8259da942e78ca`; see `LOG-901_RUN4_HARNESS_CORRECTION.md`.

The implementation remains limited to the disposable CI harness and manual-only workflow. No application code, ORM models, application migrations, production settings, or business-service behavior is changed. The official `admin.0001_initial` migration is added only as a guarded harness-support migration after the exact A4 51-migration baseline, with an asserted schema delta of one table.

**Question:** Can the real StoreAdmin deletion Collector and the real `add_store_member` service form a reciprocal row-lock wait when the Collector has deleted the Store's owner-membership row inside an uncommitted transaction, while the service has acquired the Store row and then needs that same owner-membership row?

Source supports the opposing prefixes:
- Collector candidate: Membership row DELETE (uncommitted) → later Store row DELETE.
- Service: Store `FOR UPDATE` → owner Membership `FOR UPDATE` via `_require_owner`.

The exact Collector statement order and lock edges remain unobserved. The E1 FK catalog row is deferred NO ACTION and does not prove the Collector order or a deadlock.

## 2. Source preconditions

Reviewed current source:
- `stores.admin.StoreAdmin` uses standard Django ModelAdmin deletion; no custom delete lock protocol.
- `stores.services.add_store_member` is atomic and calls `_lock_store(store)`, then `_require_owner(actor, store)`; `_require_owner` selects the active OWNER membership with `select_for_update()`. It then validates and locks the target User before checking/creating the target membership.
- `StoreMembership.store` is model `on_delete=CASCADE`; `StoreMembership.user` is `PROTECT`.
- LOG-873/E1 found the Membership→Store FK in the pinned disposable schema to be validated/enforced, DEFERRABLE INITIALLY DEFERRED, with `confdeltype='a'` (NO ACTION). Django Collector, not database ON DELETE CASCADE, performs the model-level deletion.

## 3. Exact fixture

Create a fresh job-local disposable database from the pinned A4 51-migration closure (or the then-current approved manifest if the source baseline changes; any change must be reviewed before dispatch). Never connect to shared, staging, or production databases.

Create only:
- one Store S and its Vendor V;
- one active owner User O, with exactly one active OWNER StoreMembership M for S;
- one distinct active target User T, with no membership in S;
- only the minimum categories/required Store fields needed for a valid Store row and admin display.

Keep the Store deletable:
- no VendorOrder, Order, Product, StoreCourierNomination, StoreOrderReadiness, StorePackageHandover, StoreReturnReceipt, StorePackageNonHandoverAttestation or any other direct/transitive PROTECT dependent;
- no StoreEditRequest or StoreWeeklyHours unless deliberately included and their expected cascade effects are explicitly recorded;
- no other membership row; a single OWNER membership makes the exact contended row unambiguous;
- no additional object that would cause `protected` or `perms_needed`.

Before the concurrency schedule, call the real admin collector preview for Store S and assert:
- `protected == []`;
- `perms_needed == []`;
- exact object/model counts match the fixture manifest;
- the only StoreMembership scheduled for deletion is M;
- no unlisted object is in the Collector deletion set.

If any assertion fails, stop before concurrency.

## 4. Real operations and deterministic schedule

Use two independent Django connections/backends, separate worker threads/processes, and the real application operations.

**Admin worker A**
1. Authenticate a test superuser with only the permissions required to access the StoreAdmin delete view.
2. Submit the real StoreAdmin delete POST for Store S.
3. Instrument only the disposable test harness connection using Django's connection execute wrapper. Observe the actual Collector DELETE statement for the exact `stores_storemembership` row M.
4. After that DELETE statement returns, but before the Collector proceeds to delete Store S, signal the barrier and pause A without committing or rolling back its transaction.
5. Record the exact SQL, backend PID, transaction ID and timestamp. Do not synthesize a replacement DELETE or bypass the admin view.

**Membership worker B**
1. Start the real `add_store_member(actor=O, store=S, mobile=T.mobile, role=MANAGER)` call on its independent connection only after A's membership-delete barrier is reached.
2. Record the actual SQL and backend PID. It must successfully acquire Store S before attempting the owner-membership query.
3. Observe whether B blocks on M while holding the Store row lock. Use `pg_stat_activity`, `pg_locks` and `pg_blocking_pids`; do not infer a lock edge from elapsed time alone.
4. Once the B→A edge is independently recorded, release A. Observe whether A then blocks on Store S held by B, establishing the reverse A→B edge.
5. Let PostgreSQL's deadlock detector decide the outcome. Do not manually cancel either backend before evidence capture.

**Important:** The barrier is only a deterministic scheduler for this exact disposable schedule. It must not introduce a database lock that participates in the candidate cycle. The harness must assert that the pause itself is outside the database lock graph (for example, a process/thread event, not an advisory lock or table row).

## 5. Evidence and classification

Required artifact contents:
- run-context with repository commit, workflow/run/attempt, database identity, PostgreSQL/PostGIS versions, pinned migration manifest hash and applied migration list;
- fixture manifest with exact PKs and preflight Collector `protected`, `perms_needed`, model counts and object set;
- admin and membership worker event timelines;
- exact relevant SQL statements and parameter types (sensitive values redacted);
- backend PIDs, transaction IDs, `pg_stat_activity`, `pg_locks`, `pg_blocking_pids` snapshots showing both edges or their absence;
- PostgreSQL server log excerpt and SQLSTATE;
- worker outcomes, rollback/commit proof, final Store/Membership/User row counts;
- proof of no residual experiment backends and successful disposable database teardown;
- SHA-256 manifest for every payload file and archive digest.

Classify only as:
- `DEADLOCK_REPRODUCED`: reciprocal wait graph plus PostgreSQL SQLSTATE `40P01` and server-log DETAIL naming both involved PIDs;
- `ONE_WAY_SERIALIZATION`: one blocking edge observed, but no reverse edge before bounded completion;
- `NOT_OBSERVED`: schedule completed without the candidate blocking edge and all evidence/cleanup gates pass;
- `INCONCLUSIVE`: missing SQL/lock evidence, unexpected Collector set, timeout/forced cancellation before classification, worker/cleanup failure, or checksum/identity mismatch.

A timeout is not a deadlock proof. A wrapper step that reports success is not sufficient if the underlying harness did not complete and write all evidence.

## 6. Boundedness and failure policy

- Manual-only `workflow_dispatch`; no push, PR, schedule or automatic trigger.
- Fresh job-local disposable PostgreSQL/PostGIS service; assert exact host and database name before any fixture writes.
- Pin and verify migration closure before the run.
- Hard upper bounds on each worker wait and the whole job; fail closed if any barrier or SQL identity check is missed.
- On unexpected state, release process barriers, rollback both worker transactions, terminate only the harness-owned disposable backends if necessary, verify no residual backends, and drop only the job-local disposable database.
- No retry or second dispatch if the one-run attempt is inconclusive; diagnose and obtain a new explicit owner decision first.
- No application-code, model, real Admin behavior, application-migration, application-schema, trigger or production change. The only schema addition is the guarded harness-support table in the job-local disposable database. Do not modify the real StoreAdmin or membership service to make the experiment pass.

## 7. Approval and execution status

**Owner approvals / execution history:** Four separate owner-approved manual attempts were executed on 2026-12-12: #1 `48962790234`, #2 `48966339066`, #3 `48973166179`, and #4 `48978921912`. All four authorizations are consumed. Run #4 failed before Collector/concurrency because the admin log table was missing; see `LOG-901_RUN4_FAILURE_AUDIT.md`.

Implementation committed:
- Workflow: `.github/workflows/wp02-log901-c3-store-delete-membership.yml` (GitHub workflow ID `450995071`, state `active`, trigger `workflow_dispatch` only).
- Harness: `.github/scripts/wp02_log901_c3_store_delete_membership.py`.
- The workflow requires `refs/heads/main`, pins the application/migration source blobs and the A4 51-migration manifest, creates only a job-local PostgreSQL 18/PostGIS service, and uploads a checksummed evidence artifact.

**Current dispatch status:** No fifth run has been dispatched or authorized. The harness correction is merged to `main` via PR #38, commit `68d4ca753d87c9cb081e7ee96a8259da942e78ca`. The available GitHub connection does not expose a workflow-dispatch operation. A fifth attempt requires fresh explicit owner approval, and then must be manually dispatched from `main` if no dispatch action becomes available.

No authorization is requested or implied for C4/S.3, C2/A4, O1/A5, Full Suite, production actions, or application/schema remediation.

## 8. Expected decision value

A valid run answers only whether this exact StoreAdmin/Collector + `add_store_member` interleaving produces a reciprocal wait/deadlock on the pinned schema and fixture. It does not certify every Store deletion path, every membership service, all Collector versions/plans, other DB versions, or production interleavings.

**Current gates:** C3 OPEN / NOT CLASSIFIED; C4/S.3 DEFERRED pending C3 classification; C2 OPEN / EVIDENCE-FIRST; O1 runtime lock-order question separately gated; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**.


## 9. Implementation record — 2026-12-12

The manual-only workflow and Python harness were added to the repository. This paragraph records the original pre-run package design; execution history and subsequent corrections are recorded below. The workflow is active and manual-only. No application/schema/production change was part of the original package.


## 8. Subsequent execution status — Run #2 failure (2026-12-12)

Run [48966339066](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066) passed the baseline guard, dependency setup, compile, disposable PostgreSQL preflight, and application of all 51 pinned A4 migrations. It then failed before fixture creation because the repository-root `sys.path` insertion was below module-level `django.setup()` and `sys` was not imported. No C3 concurrency worker, wait graph or SQLSTATE 40P01 was reached. Artifact [16613427315](https://github.com/reza-7367/LOGISTICS/actions/runs/48966339066/artifacts/16613427315), SHA-256 `0b248caecbb7e1699f10aec719e3bb9c08b8488359685e4b1afa4fd316ca9d5f`. The second-run authorization is consumed.

The next correction is limited to moving repository-root setup before Django initialization, importing `sys`, and adding a harness-native `bootstrap-check` step before DB preflight/migrations. This check imports the same Django settings, models and service but performs no DB query/write. Branch: `cloud/log-901-run2-bootstrap-fix`. **Not dispatched; no third run is authorized.** C3 remains OPEN / UNCLASSIFIED; C4/S.3 deferred.

## Run #3 update — 2026-12-12

Run [48973166179](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179) passed the baseline, compile, disposable PostgreSQL preflight, all 51 pinned A4 migrations, fixture creation and exact Collector preflight. It then failed before the C3 schedule: the Admin test client's `force_login()` attempted to query the absent `django_session` table, so the real StoreAdmin request never reached the expected Membership DELETE. The membership-service worker did not start; no wait edge or `40P01` was observed. Artifact [16615834989](https://github.com/reza-7367/LOGISTICS/actions/runs/48973166179), ZIP SHA-256 `5fb73e03084b00b17d0d1bd589d4fb3b6ce9711369e6445316ec160ee07acf57`; all nine internal checksums verified. Full audit: [LOG-901_RUN3_FAILURE_AUDIT.md](LOG-901_RUN3_FAILURE_AUDIT.md).

A bounded harness-only correction is prepared on `cloud/log-901-run3-session-backend-fix`: use signed-cookie sessions only for the disposable Admin test client, leaving the real Admin view, authentication and Collector path intact. No app/settings/schema/migration/schedule change and no validation or dispatch occurred on the branch. **The third-run authorization is consumed; a fourth run requires fresh explicit owner approval.** C3 remains OPEN / NOT CLASSIFIED; C4/S.3 remains deferred.


## Run #4 and current harness correction — 2026-12-12

Run #4 [48978921912](https://github.com/reza-7367/LOGISTICS/actions/runs/48978921912) passed baseline/bootstrap, disposable PostgreSQL preflight, all 51 pinned A4 migrations, fixture creation and exact Collector preflight. It then failed before Collector deletion because Django's real Admin deletion view first writes `django_admin_log` in `log_deletions()`. No Membership DELETE, membership-service worker, wait graph or SQLSTATE `40P01` was observed. Artifact [16618926635](https://github.com/reza-7367/LOGISTICS/actions/runs/48978921912/artifacts/16618926635); ZIP SHA-256 `ea7ecf258d5c298c71d1fff0dc2af6f3dac890d19bc34eb10634b13f1e070e6b`; all nine internal checksums verified.

The correction merged via PR #38 (commit `68d4ca753d87c9cb081e7ee96a8259da942e78ca`) adds a guarded support step applying only official `admin.0001_initial` after exact A4/51 history and asserts that the only new database table is `django_admin_log`. The observer no longer depends on the Membership PK being a bound SQL parameter; it requires target table + rowcount one + absence of the exact OWNER row + the Admin outer atomic transaction still open. Run #4 did not test the old observer because execution never reached Collector deletion. No tests, `py_compile`, Django command, SQL or workflow were run while preparing the correction. A fifth runtime attempt is not authorized.
