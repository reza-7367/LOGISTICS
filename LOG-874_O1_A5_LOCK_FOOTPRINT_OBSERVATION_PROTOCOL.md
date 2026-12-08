# LOG-874 — O1/A5 joined-row-lock footprint observation protocol

**Date:** 2026-12-07  
**Repository:** `reza-7367/LOGISTICS`  
**Branch:** `main`  
**Prepared against HEAD:** `e1ad648cbef136f6650adc889b1758b9f00ddec7`  
**Source baseline:** `stores/review_services.py` blob `0377c683baad74ccb93b12a04d2359879dda1938`  
**Related evidence:** LOG-871 §5; LOG-873 E1 artifact `16008453643`  
**Status:** PROTOCOL PREPARED / EXECUTION NOT AUTHORIZED

## 1. Purpose and exact question

Determine, using two PostgreSQL sessions and the real joined locking queryset used by `review_store_edit_request`, whether the review statement:

1. has already acquired a conflicting row lock on submitter User N when it is blocked waiting for Store S; and
2. has already acquired a conflicting row lock on Store S when it is blocked waiting for submitter User N.

The primary unresolved O1 hypothesis is the first condition: review may hold User N while waiting for Store S, opposite the Store → User prefix in the ownership-transfer writer. The reciprocal observation guards against inferring a lock order from SQL join order or EXPLAIN alone.

This protocol observes only the first joined SELECT. It does not invoke the complete review command, perform a review decision, update a Store, delete a file, or change application behavior.

## 2. Evidence already established (do not repeat)

LOG-873/E1 has already independently established:

- The generated query is an inner join of `stores_storeeditrequest`, `stores_store` and `accounts_user`.
- Its locking clause is unqualified `FOR UPDATE`, with no `OF` target.
- PostgreSQL therefore includes all lockable joined relations in the row-mark scope.
- The one-row fixture EXPLAIN contains `LockRows` above nested loops.
- The EXPLAIN plan does not establish row-lock acquisition order.

The current source still expresses the first query as:

```python
StoreEditRequest.objects.select_for_update().select_related(
    "store", "submitted_by"
).get(pk=request_id)
```

It is followed by a separate Store `select_for_update()`. The second statement is not part of this A5 observation. Do not recapture the E1 catalog or present a new EXPLAIN as replacement E1 evidence. A5 must capture the actual SQL emitted by Django once per schedule as a runtime query-drift/hash guard. Capture one non-ANALYZE `EXPLAIN (VERBOSE, COSTS, SETTINGS)` per schedule fixture only as supplemental **plan evidence only**; it does not establish row-lock acquisition order. Do not use `EXPLAIN ANALYZE` or alter the queryset before this observation.

## 3. Environment and fixture requirements

Use only a newly created, disposable local PostgreSQL database matching the already pinned E1 environment:

- PostgreSQL 18.6;
- PostGIS 3.6.4;
- Django 6.1.3;
- exact pinned 47-migration manifest and checksum from LOG-873;
- no shared, staging, or production database.

Before each schedule, record and assert database identity, server version, PostGIS version, applied migration count and manifest hash. Abort closed if any assertion differs.

Create the smallest valid fixture set:

- one Store S;
- one active OWNER or MANAGER User N who is the StoreEditRequest submitter;
- one pending StoreEditRequest R with `store_id=S` and `submitted_by_id=N`;
- any required category/other rows needed to create a valid request, without adding concurrent writers.

Record exact primary keys. Ensure no other worker, request, signal handler or background process touches S, N or R during the observation. No fixture may be shared outside the disposable database.

## 4. Two-session harness contract

Use exactly two PostgreSQL sessions:

- **Session H (holder/prober):** owns the deliberately held row lock and performs the NOWAIT probe in the same transaction.
- **Session R (review query):** executes the exact joined locking queryset inside its own transaction.

A separate observer connection is not required. Session H can inspect `pg_stat_activity`, `pg_locks` and `pg_blocking_pids(R_pid)` while Session R is waiting.

Use independent Django database connections (or independent psycopg connections). Do not use a single connection across threads. Set an explicit bounded observation deadline and a statement timeout as a cleanup guard; timeout without a confirmed wait is INCONCLUSIVE, not a pass/fail result. Always roll back both sessions in a `finally` path.

The review query must be the exact source queryset above, with the same `request_id`. Do not replace it with a hand-written SQL query, a narrower `of=("self",)` query, or the later Store lock statement. Capture the actual SQL emitted by Django and verify it still matches the E1 joined query shape before interpreting results.

## 5. Schedule A — Does review hold User N while waiting for Store S?

1. Session H begins a transaction and locks only Store S using `SELECT id FROM stores_store WHERE id = %s FOR UPDATE`. Keep this transaction open.
2. Session R begins a transaction and executes the exact review queryset for R. It should block on the Store row held by H if the query attempts that row mark before completing.
3. Session H polls `pg_blocking_pids(R_pid)` until it confirms R is blocked by H. If this relationship is not confirmed within the bounded deadline, mark the schedule INCONCLUSIVE and clean up.
4. While still holding Store S, Session H attempts `SELECT id FROM accounts_user WHERE id = %s FOR UPDATE NOWAIT` for User N.
5. Execute the probe inside a savepoint. If PostgreSQL returns SQLSTATE `55P03`, roll back to the savepoint before any further query; the transaction must not remain in the aborted state. If it succeeds, release the savepoint normally.
6. Capture the probe result, SQLSTATE (if any), both backend PIDs, `pg_stat_activity`, `pg_blocking_pids(R_pid)`, and relevant `pg_locks` rows. Verify that the only possible competing lock holder on N is Session R; otherwise the observation is invalid.
7. Roll back Session R and Session H, releasing all locks.

**Interpretation:**

- **NOWAIT fails with 55P03**, while R is confirmed blocked by H on S and no third session can hold N: R has already acquired a conflicting lock on User N before it can finish waiting for Store S. The hypothesized O1 reverse edge is observed for this exact query, fixture and plan.
- **NOWAIT succeeds**, with the same confirmed R→H wait on S and no competing session: R has not acquired a conflicting lock on User N at that observation point. The hypothesized reverse edge is not observed for this schedule.
- Any timeout, unexpected blocker, extra session, fixture mismatch or unconfirmed wait makes the result **INCONCLUSIVE**.

## 6. Schedule B — Reciprocal observation: does review hold Store S while waiting for User N?

1. Recreate or reset the same isolated fixture and use fresh transactions.
2. Session H begins a transaction and locks only User N using `SELECT id FROM accounts_user WHERE id = %s FOR UPDATE`. Keep this transaction open.
3. Session R begins a transaction and executes the exact review queryset for R.
4. Session H confirms through `pg_blocking_pids(R_pid)` that R is blocked by H on User N.
5. While holding User N, Session H probes Store S with `SELECT id FROM stores_store WHERE id = %s FOR UPDATE NOWAIT`, again inside a savepoint.
6. Capture the same session, lock, blocker and SQLSTATE evidence as Schedule A. Verify no third session can hold S.
7. Roll back both sessions.

**Interpretation:**

- **NOWAIT fails with 55P03**, while R is confirmed blocked by H on N and no third session can hold S: R has already acquired a conflicting Store S lock before it waits on User N.
- **NOWAIT succeeds** under those same conditions: R has not acquired a conflicting Store S lock at that observation point.
- Any unconfirmed wait or contamination is **INCONCLUSIVE**.

The pair of schedules identifies which joined row lock is already held at each deliberately induced wait. It does not establish a universal lock order for every PostgreSQL plan, row count, isolation context or future query shape.

## 7. Required evidence bundle and acceptance

Cloud must prepare an evidence bundle containing:

1. run context: commit SHA, database identity, PG/PostGIS/Django versions, migration count and manifest SHA-256;
2. fixture identities (Store S, User N, request R) and proof of isolated disposable scope;
3. exact Django-generated SQL and parameter types (redact values not needed for reproduction);
4. `EXPLAIN (VERBOSE, COSTS, SETTINGS)` for the same query/fixture, explicitly labelled as plan evidence only;
5. Session H and Session R backend PIDs;
6. for each schedule: exact holder statement, review-query start/wait, `pg_blocking_pids`, relevant `pg_stat_activity` and `pg_locks` snapshots, NOWAIT statement/result/SQLSTATE, and cleanup outcome;
7. a machine-readable result for Schedule A and Schedule B: `OBSERVED`, `NOT_OBSERVED` or `INCONCLUSIVE`;
8. checksums for every artifact file.

Acceptance requires both schedules to have a confirmed blocker relationship, a clean NOWAIT probe result, no third-party lock contamination and successful rollback/cleanup. If either schedule is inconclusive, do not claim A5 closed. Do not report a deadlock: this protocol intentionally induces a one-way wait and probes the other row lock; it is not a deadlock reproduction.

A result is scoped to the exact source commit, query, fixture, database and observed plan. If the two schedules produce contradictory or non-repeatable results, preserve all observations and classify A5 as unresolved pending architecture review; do not average or select the convenient result.

## 8. Prohibited actions and separate authorization gate

This document authorizes preparation of the protocol only. It does **not** authorize Cloud or any operator to:

- run either schedule, SQL probe, Django command, test, or concurrency harness;
- dispatch a GitHub Actions workflow or add/enable a workflow;
- change `review_store_edit_request`, add `of=("self",)`, change lock order, or modify any application/model/migration/schema;
- run C2/A4, C3/S.2, C4/S.3, Full Suite, or any unrelated test/CI;
- connect to a shared or production database.

Before execution, Cloud must return the proposed harness implementation/commands, exact disposable-database provisioning and cleanup plan, bounded timeouts, expected evidence files and resource impact for owner review. The Product Owner must then grant a separate explicit authorization for the exact A5 execution scope. No implied authorization is created by approval of this protocol.

## 9. Decision after evidence

- If Schedule A observes User N held while review waits for Store S, retain O1 as an observed reverse edge and prepare a separate narrow remediation proposal. Do not automatically change the query.
- If Schedule A does not observe the User edge, record that the hypothesized reverse edge was not observed for this exact schedule; O1 remains open until the reciprocal result and architecture review are complete.
- If Schedule B observes Store S held while review waits for User N, record that as the reciprocal joined-lock observation; assess whether it is consistent with the Store-first path and whether any relevant writer creates a reverse edge.
- Only after both observations are reviewed may a separate owner decision consider narrowing the first query's lock target (for example, `of=("self",)`). Any change requires its own implementation and focused regression authorization.

**Gate remains:** O1/A5 = OPEN / PROTOCOL PREPARED; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside already approved narrow slices.


## 10. LOG-874 proposal-review clarifications (2026-12-07)

The owner-provided execution proposal and architecture review clarify two evidence requirements:

1. **SQL and EXPLAIN:** capture the actual Django-emitted SQL once per schedule to verify the pinned E1 SQL hash as a runtime drift guard. This is not a rerun of the E1 evidence exercise. Capture one non-ANALYZE EXPLAIN per schedule fixture, labelled plan evidence only; do not treat it as lock-order evidence or as a replacement for E1.
2. **pg_locks tuple rows:** a visible granted `tuple` lock row for Session R is not a mandatory acceptance condition. PostgreSQL documents that row-level lock information is stored on disk and normally does not appear in `pg_locks`; a process waiting for a row lock usually appears waiting for the holder's transaction ID. The primary schedule confirmation is `pg_blocking_pids(R_pid) = [H_pid]`, combined with the harness proof that H deliberately holds the only conflicting target-row lock in that schedule and that no third backend can contaminate the observation. Record tuple-lock rows if present, but their absence does not invalidate an otherwise confirmed schedule. See https://www.postgresql.org/docs/current/view-pg-locks.html.

Other proposal boundaries are accepted for planning: `pgrowlocks` remains off; no automatic reruns; the workflow is manual-only; and branch/PR implementation, PR merge and one-time dispatch remain separate authorization gates. This addendum does not grant any of those permissions.

**Current gate:** O1/A5 = OPEN / PROPOSAL REVIEWED / OWNER AUTHORIZATION PENDING.


## 11. Clarifications required by the proposal review (2026-12-07)

These clarify §2, §5, §6 and §7 and apply to the harness in PR #8:

1. **Blocker evidence (replaces any requirement for a tuple-lock row).** PostgreSQL stores row-level locks on disk, so they normally do not appear in `pg_locks`. Primary evidence per schedule is `pg_blocking_pids(R_pid) == [H_pid]`, the harness-known fact that H holds the only deliberately conflicting target row lock, R's wait captured while its query is active (its ungranted transaction-id wait, or a tuple-lock row for the target relation, recorded where visible) and the absence of any third client backend. Tuple rows are corroboration only; their absence does not invalidate a schedule.
2. **SQL and EXPLAIN (resolves the §2/§7 wording).** The E1 catalog and E1 evidence stay immutable and are not recaptured. A5 nevertheless captures the SQL Django actually emits (once pre-captured without execution, and as executed by R) solely as a query-drift guard: its normalized SHA-256 must equal the E1 hash `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`, otherwise the schedule is INCONCLUSIVE. One non-ANALYZE `EXPLAIN (VERBOSE, COSTS, SETTINGS)` per schedule fixture is recorded and labelled "plan evidence only"; it is never used to infer lock order.
3. Implementation status: the harness is implemented on branch `cloud/log-874-a5-lock-footprint` in PR #8 (commit `6885c44143280ce24a81d6abb27fd767bd7ea8aa`), unmerged and never run. Execution remains **NOT AUTHORIZED**; merge and a one-time dispatch each need separate explicit owner authorization.


## 12. PR #8 implementation review — rollback evidence gate (2026-12-07)

The static review of PR #8 found that the current cleanup field `r_rolled_back` is inferred from the R worker thread ending and a local commit-attempt flag remaining false. This does not independently prove that R exited its atomic block and that its PostgreSQL transaction was rolled back/idle. Because §7 requires successful rollback/cleanup of both sessions, the harness must record an explicit R rollback-completed outcome only after verifying the post-atomic connection/transaction state. If that cannot be confirmed (including timeout/termination/error paths), the schedule is INCONCLUSIVE and must not satisfy acceptance.

The harness must also require a successful R query-start event wait and include/assert R's transaction isolation in the evidence bundle. These are evidence-quality corrections only; they do not change the protocol's lock hypothesis, SQL, ORM, or lock design.

**Gate:** PR #8 is not ready for merge approval until the P1 correction is implemented and reviewed. No merge, dispatch, SQL, Django command, test or workflow execution is authorized. O1/A5 remains OPEN.


## 13. Implemented cleanup behavior (aligned with the corrected harness, 2026-12-07)

Cleanup in the harness (commit `a7bf6d9…` on PR #8) follows this order and evidence rule, which supersedes any looser reading of §6/§7:

1. H is rolled back first (releasing the held row lock); H's rollback counts as confirmed only if its transaction is idle afterwards.
2. R then completes its query, records its transaction id and leaves `atomic()` through a rollback; R's connection can never commit (a guard on its `commit` records and raises). If R does not exit within 10 s, H terminates it with `pg_terminate_backend`; this path leaves R's rollback unconfirmed unless the evidence below still exists.
3. R's rollback counts as confirmed only if the thread finished, no commit was attempted, `atomic()` exited with Django not in an atomic block, R's PostgreSQL connection was idle (captured before closing), and the server reports R's transaction id as `aborted` (`pg_xact_status`, queried from H).
4. Unproven H or R rollback converts a conclusive result to INCONCLUSIVE; `OBSERVED`/`NOT_OBSERVED` is kept only as `pre_cleanup_classification`. The shell then records residual backends, force-drops the schedule database and verifies it is gone.
5. R's and H's isolation (`read committed`) and R's query-start signal are required evidence checks.


## 14. Re-review clarification — teardown deadline and template cleanup (2026-12-07)

The corrected R rollback evidence is accepted in static review, as are the mandatory query-start signal and H/R isolation checks. Two operational cleanup requirements remain before the harness can be approved:

1. The outer process timeout's SIGKILL grace period must exceed the maximum internal teardown sequence (two R-thread joins, currently up to 20 seconds) plus a safety margin. If the process is forcibly killed, the schedule is INCONCLUSIVE; a later forced database drop is containment only and must not be represented as proof that R rollback was observed.
2. The final acceptance summary must require the template database cleanup record `template_dropped=true`. Recording the value without asserting it is insufficient for cleanup acceptance.

These requirements do not alter the observed query, lock hypothesis, ORM or schema. PR #8 remains unapproved for merge pending these corrections and another static review. No SQL, Django command, test or workflow execution is authorized.

## 15. Implemented timeout grace and template acceptance (2026-12-07)

Cloud correction commit `d8ced1b` (file: `.github/scripts/wp02_o1_a5_run.sh` only). (1) The outer `timeout --kill-after` is now derived from the harness: teardown budget = 2 x `R_RELEASE_WAIT_S` (two sequential R-thread joins = 20 s, read from the harness by `sed` so the two cannot drift), kill-after = budget + 10 s = 30 s (never below 30); the 90 s run limit and the 10-minute workflow limit are unchanged, and SIGINT still lets the harness `finally`/`teardown` run first. If the process exits 137 (SIGKILL) the schedule result is forced to INCONCLUSIVE (`pre_kill_classification` retained, `harness_sigkilled=true` in the cleanup record) and the later `DROP DATABASE ... WITH (FORCE)` is containment only, never proof of R's rollback. (2) `finalize()` reads `template_dropped` from `run-context.txt` (exact line `template_dropped=true`) and adds an independent mandatory summary check "template database dropped"; `false` or an absent value yields `overall_passed=false`, and the check is visible in `a5-summary.json`. Static evidence only: `bash -n`, `sed` extraction (returns 10), jq synthetic evaluation (true->passed, false/absent->failed; SIGKILL override), and a read of the harness (`except BaseException` + `finally: teardown`). No SQL, Django command, test, harness run, workflow dispatch or run; no ORM/model/migration/schema/E0/E1 change; PR #8 open and unmerged; merge and dispatch not authorized; O1/A5 OPEN; Physical Design Freeze = NO.


## LOG-874 — PR #8 third static re-review: timeout grace remains insufficient (2026-12-07)

Reviewed against the GitHub branch head `2072e3a41424e3072dbfcfff975bf060d104218c`; PR #8 remains open and unmerged. The earlier P2-B template cleanup acceptance gap is **ADDRESSED IN STATIC REVIEW**: `finalize()` requires the exact `template_dropped=true` run-context line and includes an independent mandatory jq summary check, so false or missing evidence makes `overall_passed=false`.

**P2-A — timeout grace is improved but not yet proven sufficient.** The shell now derives a 30-second grace from two 10-second R-thread joins plus a 10-second floor/margin. However, the actual teardown path is not limited to those joins: after the first join it can execute `pg_terminate_backend()` through H (H's `statement_timeout` is 5 seconds), perform the second 10-second join, then query `pg_xact_status()` through H (again subject to the 5-second statement timeout), roll back/close H, write result and cleanup JSON, and flush the timeline. The two joins plus the two bounded SQL calls alone can consume the full 30 seconds, before rollback/close and evidence serialization overhead. Therefore `--kill-after=30` is not demonstrably greater than the full teardown budget and does not provide the stated margin. The current comment that the remaining statements are “a few short statements” does not establish a bound.

**Required narrow correction:** make the full teardown path explicitly bounded and derive `kill-after` from all bounded waits/SQL timeouts plus a real margin (or otherwise reduce the internal waits). Keep the 90-second harness limit and 10-minute workflow timeout unchanged. Preserve fail-closed behavior: any forced kill or incomplete cleanup/evidence must remain INCONCLUSIVE; database force-drop is containment, not rollback proof. Also ensure the shell's SIGKILL detection and missing/partial artifact handling cannot allow a conclusive classification after interrupted teardown.

No other new finding was identified in the reviewed run-script changes. The harness source itself remains unchanged from the prior reviewed version. Review was static only; no SQL, Django command, test, harness, workflow dispatch or workflow run was executed.

**Disposition: PR #8 NOT READY FOR MERGE APPROVAL.** P2-B is addressed; P2-A remains OPEN. No application code, ORM, model, migration, schema, E0 or E1 change is requested. No merge, dispatch or execution is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**.

## 16. Full teardown budget and fail-closed completion (2026-12-07)

Cloud correction commit `aa29b0e` (files: `.github/scripts/wp02_o1_a5_harness.py`, `.github/scripts/wp02_o1_a5_run.sh`; no ORM/model/migration/schema/E0/E1 change). **Teardown budget (traceable constants in the harness, read by the run script with `sed`):** two thread joins = `TEARDOWN_JOINS` 2 x `R_RELEASE_WAIT_S` 10 s = 20 s; six server round trips on H (rollback; `pg_terminate_backend`; rollback after it; `pg_xact_status`; rollback after it; connection close) = `TEARDOWN_H_ROUNDTRIPS` 6 x `H_STATEMENT_TIMEOUT_S` 5 s = 30 s, each now capped server-side by H's `statement_timeout`, which is built from the same constant; total 50 s. Local timeline/result/cleanup file writes are not network bound and are covered by the margin. **kill-after = 50 s + 15 s margin = 65 s.** The 90 s run limit and 10-minute workflow limit are unchanged (worst case per schedule 90 + 65 = 155 s, two schedules 310 s, before provisioning); SIGINT still lets `finally`/`teardown` run. Residual: a hung network connection that statement_timeout cannot cap would hit SIGKILL, which is fail-closed. **Fail-closed:** the harness writes `sched-x-complete.json` last. After the process, any non-zero exit (124 timeout, 137 SIGKILL, crash) or a missing/mismatched completion marker forces the result to INCONCLUSIVE (`pre_incomplete_classification` kept; a missing result stays MISSING); `harness_completed`/`harness_sigkilled` are recorded, and a new mandatory per-schedule summary check requires `harness_completed == true`. A missing or empty cleanup/result artifact already fails the existing checks, so no interrupted path can reach `overall_passed=true`. Forced database drop is containment only. Static evidence only: `bash -n`, `py_compile`, constant extraction (10/5/2/6; a missing constant fails closed), budget arithmetic (50 / 65), jq synthetic evaluation (clean case passes; incomplete, SIGKILL and forced-INCONCLUSIVE cases fail; marker match/mismatch/missing). No SQL, Django command, test, harness run, workflow dispatch or run; PR #8 open and unmerged; merge and dispatch not authorized; O1/A5 OPEN; Physical Design Freeze = NO.


## LOG-874 — PR #8 fourth static re-review: P2-A addressed (2026-12-07)

Reviewed the live GitHub branch `cloud/log-874-a5-lock-footprint` at head `d3b82221a5fcef0d20ea9301ca1e85cee7f51b8f`; PR #8 is open and unmerged. Branch comparison: 29 commits ahead of `main`, 0 behind. Review was static only.

**P2-A — teardown budget: ADDRESSED IN STATIC REVIEW.** The harness now declares plain numeric constants `R_RELEASE_WAIT_S=10`, `H_STATEMENT_TIMEOUT_S=5`, `TEARDOWN_JOINS=2`, and `TEARDOWN_H_ROUNDTRIPS=6`. The run script extracts these values from the harness and derives a 50-second teardown allowance plus a 15-second margin, for `timeout --kill-after=65`. H's psycopg connection builds its server-side `statement_timeout` from the same five-second constant. The two bounded joins account for up to 20 seconds; the six five-second slots conservatively cover the H rollback/terminate/status operations and connection close (the close itself is local and does not require a server response, so this accounting overestimates rather than understates the network round trips). The 90-second command timeout and 10-minute workflow timeout are unchanged.

**Fail-closed completion: ADDRESSED IN STATIC REVIEW.** The harness writes the per-schedule completion marker only after result, cleanup and timeline evidence have been written. The shell accepts completion only when exit code is zero and the marker's schedule/classification match the result. Any non-zero exit, missing/mismatched marker or missing/invalid result leaves the schedule non-conclusive; the summary independently requires `harness_completed == true`, `harness_sigkilled == false`, successful exit and cleanup/rollback evidence. A timeout/crash path therefore cannot pass acceptance merely because an earlier result file contained OBSERVED/NOT_OBSERVED. A forced database drop remains containment, not rollback evidence. Network stalls that exceed server-side bounds may still cause SIGKILL, but such a path fails closed.

**P2-B — template cleanup:** remains ADDRESSED; exact `template_dropped=true` is required by the final summary.

**Disposition:** the timeout/cleanup findings from the previous review are addressed in static review. No new blocking issue was identified in the reviewed changes. This is not runtime validation: the harness has not been run against Django/PostgreSQL. Cloud-reported `bash -n`, `py_compile` and synthetic jq checks are recorded as reported evidence, not independently rerun in this review. No SQL, test, Django command, harness, workflow dispatch/run, merge or schema/ORM/migration change was performed or authorized by this review. PR #8 remains open and unmerged; merge and dispatch still require separate explicit owner authorization. O1/A5 remains OPEN pending the owner's next gate decision; Physical Design Freeze = **NO**.


## LOG-874 — runtime observation result (2026-12-08)

The single authorized run `47915191867` did not produce an admissible observation. Both schedules are **INCONCLUSIVE / MISSING** due to a `Recorder.event()` argument-name collision in the harness's rollback-check recording path. The artifact and checksums were independently verified; however, schedule result/SQL/EXPLAIN/blocker/NOWAIT/rollback evidence is absent or invalid. Database cleanup does not establish rollback. The protocol itself and expected outcomes are not validated by this run. See [LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md](LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md). No rerun is authorized; the one-time authorization is consumed. O1/A5 OPEN; Physical Design Freeze = **NO**.


## 16. LOG-881 — corrected A5 runtime observation result (2026-12-08)

The corrected manual workflow [run 48053725462](https://github.com/reza-7367/LOGISTICS/actions/runs/48053725462), attempt 1, ran on `main` commit `d6935aaf7d9933091c6fb4212d3070b7bbaa0933`. Both schedules produced conclusive results and all protocol acceptance conditions passed. Artifact `16164666637` was independently downloaded; its ZIP SHA-256 matches GitHub's API digest and all 29 entries in `SHA256SUMS` passed. The machine summary passed 23/23 checks; each schedule passed 36/36 checks. Full evidence: [LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md](LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md).

- **Schedule A — NOT_OBSERVED:** H held Store S; R was confirmed blocked by H and actively waiting on a transaction-ID lock. The User N `FOR UPDATE NOWAIT` probe acquired successfully. R did not already hold a conflicting User N lock at that observation point.
- **Schedule B — OBSERVED:** H held User N; R was confirmed blocked by H and actively waiting on a transaction-ID lock. The Store S `FOR UPDATE NOWAIT` probe returned SQLSTATE `55P03`, showing that R already held a conflicting Store S lock.
- Both schedules used the exact E1 SQL hash, READ COMMITTED sessions, no third client backend, and the corrected live `pg_stat_activity` observation. H rollback, R server-confirmed abort/no-commit, disposable database cleanup and template drop passed. No `40P01` deadlock was recorded.

**Protocol disposition:** A5 acceptance is **CLOSED for this exact source commit, query, fixture, database and observed plan**. The reciprocal evidence supports Store S before submitter User N in this tested execution and does not observe the hypothesized reverse User-before-Store edge. This is not a universal lock-order guarantee, does not establish a total order across every joined relation, and is not a deadlock reproduction. The broader O1 architecture review remains OPEN pending reconciliation with relevant writer lock orders and plan variability. No ORM/query change is authorized or implied; Physical Design Freeze remains **NO**.
