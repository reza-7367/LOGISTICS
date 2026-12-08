# LOG-874 — A5 execution proposal architecture review

**Review date:** 2026-12-07  
**Repository:** `reza-7367/LOGISTICS`  
**Branch:** `main`  
**Verified baseline HEAD:** `d7a1a4acf35f7a7dbe0fa835bf13e72e38a2d90a`  
**Verified source blob:** `stores/review_services.py` = `0377c683baad74ccb93b12a04d2359879dda1938`  
**Proposal:** [LOG-874_A5_EXECUTION_PROPOSAL.md](LOG-874_A5_EXECUTION_PROPOSAL.md)  
**Disposition:** ARCHITECTURALLY ACCEPTABLE WITH REQUIRED CORRECTIONS / OWNER AUTHORIZATION PENDING

## 1. Baseline verification

GitHub `main` was independently checked. HEAD matches the proposal's declared baseline exactly. The `stores/review_services.py` blob also matches the blob recorded in the LOG-874 protocol. The proposal is therefore based on the expected source revision.

No A5 execution, SQL probe, Django command, test, workflow dispatch or source-code change was performed during this review.

## 2. Review conclusion

The proposed two-session design is appropriate for the bounded O1/A5 question:

- Session H holds exactly one target row lock and performs the reciprocal NOWAIT probe.
- Session R uses a separate Django connection and executes the real joined locking queryset.
- `pg_blocking_pids(R_pid)` confirms the blocker relationship.
- The NOWAIT probe cannot make H wait for R; this is a one-way wait observation, not a deadlock reproduction.
- Fresh schedule databases cloned from a migrated, disconnected template isolate the two observations.
- Rollback, bounded timeouts, backend checks and forced database cleanup provide an acceptable disposable-run lifecycle.

The proposal's expected A/B outcomes are explicitly predictions, not evidence. The harness must classify only from observed runtime facts.

## 3. Required technical corrections before implementation

### 3.1 Do not require a visible granted tuple lock in `pg_locks`

The proposal currently makes a granted `tuple` lock row for Session R on the target relation a mandatory assertion. This is too strict and should be removed as an acceptance condition.

PostgreSQL documents that row-level lock information is stored on disk and normally does not appear in `pg_locks`; a process waiting for a row lock usually appears as waiting for the holder's transaction ID. See the official `pg_locks` documentation: https://www.postgresql.org/docs/current/view-pg-locks.html.

Required primary evidence should instead be:

1. `pg_blocking_pids(R_pid)` is exactly `[H_pid]`;
2. H is known from the harness to hold the only deliberately conflicting row lock in that schedule (Store S in A, User N in B);
3. R's wait is captured while the query is active, with the relevant ungranted transaction-ID wait recorded where visible;
4. no third client backend or other lock holder can contaminate the fixture.

Record tuple-lock rows if PostgreSQL exposes them, but their absence must not invalidate an otherwise confirmed schedule. `pg_locks` is corroborating evidence, not a complete row-lock inventory.

### 3.2 Resolve the SQL/EXPLAIN wording precisely

Keep the E1 catalog and E1 evidence immutable; do not rerun the E1 catalog procedure or claim a new E1 result.

A5 must nevertheless capture the actual SQL emitted by the Django execution wrapper once per schedule, because the proposal uses its normalized SQL hash as a runtime guard against query drift. A mismatch with the pinned E1 SQL hash must fail closed as INCONCLUSIVE.

Capture one non-ANALYZE `EXPLAIN (VERBOSE, COSTS, SETTINGS)` for each schedule fixture if the harness can do so without changing the locking query. Label it **plan evidence only**. Do not use `EXPLAIN ANALYZE`, and do not infer row-lock acquisition order from the plan.

Update LOG-874 protocol §2/§7 wording to make this distinction explicit before implementing the harness.

### 3.3 Keep the remaining boundaries

- `pgrowlocks` remains disabled by default; do not add an extension.
- No automatic rerun after failure or INCONCLUSIVE.
- Preserve the exact ORM queryset; do not add `of=("self",)`.
- No third observer connection, background writer, shared database or production access.
- No A4, S.2, S.3, Full Suite or EXPLAIN ANALYZE.
- Keep PostgreSQL 18.6 / PostGIS 3.6.4 / Django 6.1.3 and the exact 47-migration manifest assertions.
- Keep one manual workflow with a hard 10-minute job timeout and one-run-only dispatch after separate authorization.
- The `changes={}` fixture is acceptable for this observation because A5 executes only the locking SELECT, not the review decision path; the harness must still assert the expected request row, FK identities and pending status before starting H/R.

## 4. Authorization recommendation

The proposal requests three distinct owner permissions:

**(a) Implement on a branch and open a PR:** recommended for approval, after §3.1 and §3.2 are incorporated into the protocol/harness plan. This permission must cover only the four additive A5 files listed in the proposal plus the narrowly necessary documentation corrections. No application code, model, migration, schema, E0 or E1 change.

**(b) Merge the PR:** do not pre-authorize. Review the actual PR diff, workflow permissions, service configuration, timeouts, cleanup and artifact handling first. Obtain explicit owner approval after that review.

**(c) Dispatch exactly once:** do not pre-authorize. First verify the merged commit is on `main`, inspect the final workflow and run inputs, then obtain a separate explicit owner authorization naming the workflow and one-time dispatch. No rerun is implied.

This staged approach avoids authorizing an implementation or workflow that has not yet been inspected.

## 5. Current gates

- O1/A5: **OPEN / PROPOSAL REVIEWED / OWNER APPROVAL PENDING**
- Physical Design Freeze: **NO**
- Global Implementation Authorization: **NO-GO** outside previously approved narrow slices
- A4 / S.2 / S.3 / Full Suite: **NOT AUTHORIZED**

No implementation, merge or dispatch is authorized by this review record.


## 6. Implementation record (2026-12-07)

**Owner authorization:** implement the additive A5 harness on a dedicated branch and open a PR targeting `main` — **branch + PR only**. Merge authorization: **NOT GRANTED**. Dispatch authorization: **NOT GRANTED**.

**Implementation record.** Base `main` HEAD `1aa7fef69c9dc1d81f7a5aa87aa9f24dfb1ce1b2`; `stores/review_services.py` blob `0377c683baad74ccb93b12a04d2359879dda1938` (unchanged). Branch `cloud/log-874-a5-lock-footprint`; implementation commit `6885c44143280ce24a81d6abb27fd767bd7ea8aa`; PR [#8](https://github.com/reza-7367/LOGISTICS/pull/8) (open, unmerged). PR #6 and its branch were not touched. Four additive files only:
- `.github/workflows/wp02-o1-a5-lock-footprint.yml` (manual `workflow_dispatch` only, 10-minute job timeout, `postgis/postgis:18-3.6`)
- `.github/scripts/wp02_o1_a5_run.sh`
- `.github/scripts/wp02_o1_a5_migrate.py`
- `.github/scripts/wp02_o1_a5_harness.py`

Design as implemented: a migrated template database (the pinned 47-migration manifest, SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`, applied once) and one fresh database cloned from it per schedule; one Python process per schedule; Session H (psycopg) and Session R (Django connection in its own thread, never commits) only; NOWAIT probe inside a savepoint; bounded timeouts and guaranteed rollback/teardown; no third observer connection, no background writer, no `pgrowlocks`, no automatic rerun. Evidence corrections incorporated: (1) primary blocker evidence is `pg_blocking_pids(R) == [H]` plus the harness-known H-held target row lock, a wait attributable to H's transaction id or the target relation, and no third client backend — a granted `tuple` row in `pg_locks` is recorded when present but never required; (2) the Django-emitted SQL (pre-captured without execution and as executed by R) must match the E1 SQL SHA-256 `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`, a mismatch is INCONCLUSIVE; one non-ANALYZE EXPLAIN per schedule is labelled "plan evidence only". The ORM queryset is unchanged (no `of=("self",)`). Expected A/B outcomes in the proposal remain predictions.

**Static inspection performed (and only this):** Python `py_compile` of both scripts, `bash -n` of the orchestration script, YAML parsing of the workflow (triggers: `workflow_dispatch` only; timeout 10), confirmation that the SQL normalization reproduces the E1 hash from the E1 job log's SQL text, and a jq evaluation of the summary logic on synthetic JSON (positive and INCONCLUSIVE cases). Result: no syntax errors; the summary logic classifies as intended. **No SQL, Django command, test, workflow dispatch or workflow run occurred; nothing was executed against PostgreSQL.** The Python harness has therefore never run against Django/PostgreSQL; its first execution will be the authorized run.

**Status: IMPLEMENTED ON BRANCH / PR OPEN / NOT MERGED / NOT DISPATCHED. A5 was neither executed nor validated.** O1/A5 remains OPEN pending PR review and a later, separately authorized merge and one-time dispatch. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices; A4/S.2/S.3/Full Suite not authorized.


## 7. Static implementation audit — PR #8 (2026-12-07)

**Reviewed source:** PR #8, branch `cloud/log-874-a5-lock-footprint`, head `3f8aea1a77556e37bbaf11859c681825874ff4bc`. The four implementation files and the relevant protocol, model and status documentation were read from GitHub. This was a source review only: no SQL, Django command, test, harness, workflow dispatch or workflow run was executed.

### 7.1 Findings

**P1 — R rollback is not mechanically evidenced by the cleanup flag.**

In `.github/scripts/wp02_o1_a5_harness.py`, `teardown()` currently assigns:

```python
cleanup["r_rolled_back"] = (not thread.is_alive()) and cleanup["r_commit_attempted"] is False
```

The flag therefore means that the worker thread ended and the local commit-attempt flag remained false. It does not itself verify that R exited its `atomic()` block, that Django left no active atomic block, or that the PostgreSQL connection reached an idle transaction state after rollback. The worker currently requests rollback on its normal path, and the reviewed code contains no R commit call; nevertheless, the artifact's positive rollback assertion is stronger than the evidence recorded for it.

This is an acceptance-path gap because `wp02_o1_a5_run.sh finalize` treats `r_rolled_back == true` as proof that both sessions rolled back. Before approval, make the R worker report an explicit rollback-completed/transaction-idle outcome only after the atomic block has exited and the connection state has been checked. On exception and termination paths, record the actual outcome conservatively; if rollback cannot be confirmed, leave the schedule INCONCLUSIVE. Preserve the no-commit invariant.

**P2 — preserve the R query-start wait result explicitly.**

The return value of `r_state["query_started"].wait(timeout=OBSERVE_DEADLINE_S)` is currently ignored. Later blocker and activity checks appear to fail closed if R never reaches the query, so this is not presently a demonstrated false-pass path. Still, make the wait itself a required check and classify a missing signal as INCONCLUSIVE with a specific reason; this improves determinism and evidence clarity.

**P2 — include R transaction settings in the evidence result.**

The worker records R's transaction isolation in `r_state["settings"]`, but that value is not included in the final result/identity artifact and is not asserted. Include it in the evidence and explicitly check the intended isolation setting, or document why the default is sufficient. Do not infer it from the setup connection's isolation value.

### 7.2 Areas reviewed without a blocking finding

- The two-session H/R topology and separate Django thread connection follow the protocol; H does not wait for R.
- The blocker test uses `pg_blocking_pids(R) == [H]`, checks R is active on a Lock wait, attributes the ungranted wait to H's xid or the intended target relation, and does not require a visible tuple-lock row.
- The reciprocal NOWAIT probes use a savepoint and require SQLSTATE `55P03` for the lock-conflict outcome, followed by savepoint recovery.
- The pre-captured and R-executed SQL hashes are both checked against the pinned E1 hash; EXPLAIN is non-ANALYZE and labelled plan-only.
- The synthetic fixture fields and membership/status assertions were cross-checked against the current `stores/models.py` and `accounts/models.py`.
- The migration script pins the manifest digest, verifies migration graph ordering and exact planned/applied migration membership.
- The shell orchestration records residual backends, force-drops schedule databases, and the final jq acceptance requires both schedules, SQL hashes, probe validity, cleanup flags and no deadlock marker.
- The workflow is manual-only, has read-only repository permissions, uses an isolated job-local PostgreSQL service, and has a ten-minute job timeout.

### 7.3 Disposition and required next action

**PR #8 is NOT READY for merge approval until P1 is corrected and reviewed.** P2 items should be addressed in the same bounded correction because they affect the reliability and completeness of the evidence bundle. This review does not authorize merge, dispatch, or execution. Keep PR #8 open; do not run the harness, SQL, tests or workflow. Cloud should make the narrow harness/evidence correction on the same branch, update the relevant docs, and return the new diff for review.

O1/A5 remains OPEN. Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside previously approved narrow slices.


## 8. Cloud correction record for the §7 findings (2026-12-07)

**Corrections made on PR #8's branch** (implementation correction commit `a7bf6d976dca4ed6cf24071a180f247db4cfc049`, on top of audit head `1227ae2f09a26708d40757bcf4f43c4c1849d7bc`; files: `.github/scripts/wp02_o1_a5_harness.py` and `.github/scripts/wp02_o1_a5_run.sh` only):

- **P1 — R rollback is now evidenced.** *Before:* `r_rolled_back` was `thread ended AND local commit flag false`, so it did not prove that R left `atomic()` or that PostgreSQL rolled back. *After:* `r_rolled_back` is true only if all hold: R's thread finished; no commit was attempted (R's connection `commit` is replaced by a guard that records and raises, so a commit cannot silently succeed); R's `atomic()` block exited and Django reports `in_atomic_block == False`; R's PostgreSQL connection is `IDLE` after the block (captured on every path before the connection is closed); and the server reports R's transaction id as `aborted` (`pg_xact_status`, queried from H after R has ended). H's rollback is likewise true only when H's transaction is `IDLE` afterwards. Exception, timeout and termination paths leave the flags false unless the same evidence exists. If either rollback cannot be proven, a conclusive observation-time result is **withheld and the schedule is reported INCONCLUSIVE** (the withheld value is kept as `pre_cleanup_classification`, never used for acceptance). The run script's summary acceptance now checks the new evidence (server status `aborted`, idle states, no commit attempt).
- **P2 — query start.** The result of `query_started.wait()` is a required check; a missing signal within the 10 s deadline is INCONCLUSIVE with the reason recorded.
- **P2 — isolation.** R's isolation (read from R's own session, with application_name and the timeouts) and H's isolation are recorded in `result.json` (`r_session`, `h_session`) and asserted equal to `read committed`; the summary acceptance requires both.

No application code, ORM, model, migration or schema changed; E0 and E1 untouched; the queryset and `of=` usage unchanged.

**Static evidence examined (and only this):** Python `py_compile` of the harness, `bash -n` of the run script, and a jq evaluation of the summary logic on synthetic JSON — the positive case passes (20 checks), and cases with `server_xact_status = committed` or `r_commit_attempted = true` fail as intended. The harness code paths were read line by line against Django's `atomic()` exit semantics and psycopg 3 transaction-status API. **No SQL, Django command, test, harness run, workflow dispatch or workflow run occurred; nothing was executed against PostgreSQL.** The corrected harness has never run against Django/PostgreSQL.

**Status: P1/P2 CORRECTIONS IMPLEMENTED ON BRANCH / PR #8 OPEN / NOT MERGED / NOT DISPATCHED / RE-REVIEW REQUIRED.** Merge authorization: NOT GRANTED. Dispatch authorization: NOT GRANTED. O1/A5 remains OPEN. Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside approved narrow slices; A4/S.2/S.3/Full Suite not authorized.


## 9. Re-review of Cloud's P1/P2 corrections (2026-12-07)

**Reviewed branch head:** `ab64e984d42d1254e9befd33c7b552b3469d390b` (PR #8; branch `cloud/log-874-a5-lock-footprint`). The PR is open and unmerged. Review was static only; no SQL, Django command, test, harness, workflow dispatch or workflow run was performed.

### 9.1 Prior findings

- **P1 — R rollback evidence: ADDRESSED IN STATIC REVIEW.** The prior thread-ended/local-flag shortcut is replaced by evidence requiring a finished R thread, no commit attempt, Django outside atomic, an open R connection observed at PostgreSQL transaction state IDLE after the atomic block, and server-reported `aborted` status for R's xid. H rollback is checked for IDLE. The final jq gate checks the critical fields and makes an unproven rollback fail acceptance.
- **P2 — query-start signal: ADDRESSED.** The return value of `query_started.wait()` is required and a missing signal is INCONCLUSIVE.
- **P2 — isolation: ADDRESSED.** H and R isolation are recorded and asserted as `read committed`; final acceptance checks both.

### 9.2 New P2 findings

**P2-A — external timeout can pre-empt the harness's own teardown budget.**

The harness uses `R_RELEASE_WAIT_S = 10` and can perform two sequential joins (initial release wait, then a second wait after `pg_terminate_backend`), for up to approximately 20 seconds plus database/serialization overhead. The shell wraps it with `timeout --signal=INT --kill-after=10 90`. If the first join consumes its full 10 seconds, the external timeout may send SIGKILL as the harness is only beginning its termination fallback; the harness then cannot finish recording rollback evidence or its cleanup artifact. The later forced database drop and acceptance failure make this fail closed rather than a false positive, but the documented graceful-cleanup guarantee is not met on this path.

**Required correction:** align the outer kill-after grace period with the full internal teardown bound plus margin (for example, at least 30 seconds), or reduce and formally bound the internal waits so the external grace period exceeds them. Keep the overall workflow within its existing job timeout. Document that a forced kill is INCONCLUSIVE and rely on the outer database cleanup only as containment, not as proof of R rollback.

**P2-B — template database cleanup is recorded but not an acceptance condition.**

`finalize()` records `template_dropped=true|false` in `run-context.txt`, but the jq summary does not assert that value. A run could therefore satisfy `overall_passed` while template cleanup was reported false. The service is job-local and ephemeral, so this is not a persistent production-resource leak, but the evidence bundle must not claim cleanup acceptance without checking its recorded result.

**Required correction:** add a required summary check that `template_dropped=true` is present in run context. If false or missing, overall acceptance must fail. Preserve the evidence that the service itself is job-local.

### 9.3 Disposition

The previous P1 and two P2 findings are addressed by static inspection. The two new P2 cleanup/timeout findings remain open. **PR #8 is still NOT READY for merge approval** until these narrow corrections are implemented and statically re-reviewed. No application code, ORM, model, migration, schema, E0 or E1 changes are requested. No execution, merge or dispatch is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside previously approved narrow slices.

## 15. Cloud correction record for the §14 findings (2026-12-07)

Cloud correction commit `d8ced1b` (file: `.github/scripts/wp02_o1_a5_run.sh` only). (1) The outer `timeout --kill-after` is now derived from the harness: teardown budget = 2 x `R_RELEASE_WAIT_S` (two sequential R-thread joins = 20 s, read from the harness by `sed` so the two cannot drift), kill-after = budget + 10 s = 30 s (never below 30); the 90 s run limit and the 10-minute workflow limit are unchanged, and SIGINT still lets the harness `finally`/`teardown` run first. If the process exits 137 (SIGKILL) the schedule result is forced to INCONCLUSIVE (`pre_kill_classification` retained, `harness_sigkilled=true` in the cleanup record) and the later `DROP DATABASE ... WITH (FORCE)` is containment only, never proof of R's rollback. (2) `finalize()` reads `template_dropped` from `run-context.txt` (exact line `template_dropped=true`) and adds an independent mandatory summary check "template database dropped"; `false` or an absent value yields `overall_passed=false`, and the check is visible in `a5-summary.json`. Static evidence only: `bash -n`, `sed` extraction (returns 10), jq synthetic evaluation (true->passed, false/absent->failed; SIGKILL override), and a read of the harness (`except BaseException` + `finally: teardown`). No SQL, Django command, test, harness run, workflow dispatch or run; no ORM/model/migration/schema/E0/E1 change; PR #8 open and unmerged; merge and dispatch not authorized; O1/A5 OPEN; Physical Design Freeze = NO.


## LOG-874 — PR #8 third static re-review: timeout grace remains insufficient (2026-12-07)

Reviewed against the GitHub branch head `2072e3a41424e3072dbfcfff975bf060d104218c`; PR #8 remains open and unmerged. The earlier P2-B template cleanup acceptance gap is **ADDRESSED IN STATIC REVIEW**: `finalize()` requires the exact `template_dropped=true` run-context line and includes an independent mandatory jq summary check, so false or missing evidence makes `overall_passed=false`.

**P2-A — timeout grace is improved but not yet proven sufficient.** The shell now derives a 30-second grace from two 10-second R-thread joins plus a 10-second floor/margin. However, the actual teardown path is not limited to those joins: after the first join it can execute `pg_terminate_backend()` through H (H's `statement_timeout` is 5 seconds), perform the second 10-second join, then query `pg_xact_status()` through H (again subject to the 5-second statement timeout), roll back/close H, write result and cleanup JSON, and flush the timeline. The two joins plus the two bounded SQL calls alone can consume the full 30 seconds, before rollback/close and evidence serialization overhead. Therefore `--kill-after=30` is not demonstrably greater than the full teardown budget and does not provide the stated margin. The current comment that the remaining statements are “a few short statements” does not establish a bound.

**Required narrow correction:** make the full teardown path explicitly bounded and derive `kill-after` from all bounded waits/SQL timeouts plus a real margin (or otherwise reduce the internal waits). Keep the 90-second harness limit and 10-minute workflow timeout unchanged. Preserve fail-closed behavior: any forced kill or incomplete cleanup/evidence must remain INCONCLUSIVE; database force-drop is containment, not rollback proof. Also ensure the shell's SIGKILL detection and missing/partial artifact handling cannot allow a conclusive classification after interrupted teardown.

No other new finding was identified in the reviewed run-script changes. The harness source itself remains unchanged from the prior reviewed version. Review was static only; no SQL, Django command, test, harness, workflow dispatch or workflow run was executed.

**Disposition: PR #8 NOT READY FOR MERGE APPROVAL.** P2-B is addressed; P2-A remains OPEN. No application code, ORM, model, migration, schema, E0 or E1 change is requested. No merge, dispatch or execution is authorized. O1/A5 remains OPEN; Physical Design Freeze = **NO**.

## 16. Cloud correction record for the third-review P2-A (2026-12-07)

Cloud correction commit `aa29b0e` (files: `.github/scripts/wp02_o1_a5_harness.py`, `.github/scripts/wp02_o1_a5_run.sh`; no ORM/model/migration/schema/E0/E1 change). **Teardown budget (traceable constants in the harness, read by the run script with `sed`):** two thread joins = `TEARDOWN_JOINS` 2 x `R_RELEASE_WAIT_S` 10 s = 20 s; six server round trips on H (rollback; `pg_terminate_backend`; rollback after it; `pg_xact_status`; rollback after it; connection close) = `TEARDOWN_H_ROUNDTRIPS` 6 x `H_STATEMENT_TIMEOUT_S` 5 s = 30 s, each now capped server-side by H's `statement_timeout`, which is built from the same constant; total 50 s. Local timeline/result/cleanup file writes are not network bound and are covered by the margin. **kill-after = 50 s + 15 s margin = 65 s.** The 90 s run limit and 10-minute workflow limit are unchanged (worst case per schedule 90 + 65 = 155 s, two schedules 310 s, before provisioning); SIGINT still lets `finally`/`teardown` run. Residual: a hung network connection that statement_timeout cannot cap would hit SIGKILL, which is fail-closed. **Fail-closed:** the harness writes `sched-x-complete.json` last. After the process, any non-zero exit (124 timeout, 137 SIGKILL, crash) or a missing/mismatched completion marker forces the result to INCONCLUSIVE (`pre_incomplete_classification` kept; a missing result stays MISSING); `harness_completed`/`harness_sigkilled` are recorded, and a new mandatory per-schedule summary check requires `harness_completed == true`. A missing or empty cleanup/result artifact already fails the existing checks, so no interrupted path can reach `overall_passed=true`. Forced database drop is containment only. Static evidence only: `bash -n`, `py_compile`, constant extraction (10/5/2/6; a missing constant fails closed), budget arithmetic (50 / 65), jq synthetic evaluation (clean case passes; incomplete, SIGKILL and forced-INCONCLUSIVE cases fail; marker match/mismatch/missing). No SQL, Django command, test, harness run, workflow dispatch or run; PR #8 open and unmerged; merge and dispatch not authorized; O1/A5 OPEN; Physical Design Freeze = NO.


## LOG-874 — PR #8 fourth static re-review: P2-A addressed (2026-12-07)

Reviewed the live GitHub branch `cloud/log-874-a5-lock-footprint` at head `d3b82221a5fcef0d20ea9301ca1e85cee7f51b8f`; PR #8 is open and unmerged. Branch comparison: 29 commits ahead of `main`, 0 behind. Review was static only.

**P2-A — teardown budget: ADDRESSED IN STATIC REVIEW.** The harness now declares plain numeric constants `R_RELEASE_WAIT_S=10`, `H_STATEMENT_TIMEOUT_S=5`, `TEARDOWN_JOINS=2`, and `TEARDOWN_H_ROUNDTRIPS=6`. The run script extracts these values from the harness and derives a 50-second teardown allowance plus a 15-second margin, for `timeout --kill-after=65`. H's psycopg connection builds its server-side `statement_timeout` from the same five-second constant. The two bounded joins account for up to 20 seconds; the six five-second slots conservatively cover the H rollback/terminate/status operations and connection close (the close itself is local and does not require a server response, so this accounting overestimates rather than understates the network round trips). The 90-second command timeout and 10-minute workflow timeout are unchanged.

**Fail-closed completion: ADDRESSED IN STATIC REVIEW.** The harness writes the per-schedule completion marker only after result, cleanup and timeline evidence have been written. The shell accepts completion only when exit code is zero and the marker's schedule/classification match the result. Any non-zero exit, missing/mismatched marker or missing/invalid result leaves the schedule non-conclusive; the summary independently requires `harness_completed == true`, `harness_sigkilled == false`, successful exit and cleanup/rollback evidence. A timeout/crash path therefore cannot pass acceptance merely because an earlier result file contained OBSERVED/NOT_OBSERVED. A forced database drop remains containment, not rollback evidence. Network stalls that exceed server-side bounds may still cause SIGKILL, but such a path fails closed.

**P2-B — template cleanup:** remains ADDRESSED; exact `template_dropped=true` is required by the final summary.

**Disposition:** the timeout/cleanup findings from the previous review are addressed in static review. No new blocking issue was identified in the reviewed changes. This is not runtime validation: the harness has not been run against Django/PostgreSQL. Cloud-reported `bash -n`, `py_compile` and synthetic jq checks are recorded as reported evidence, not independently rerun in this review. No SQL, test, Django command, harness, workflow dispatch/run, merge or schema/ORM/migration change was performed or authorized by this review. PR #8 remains open and unmerged; merge and dispatch still require separate explicit owner authorization. O1/A5 remains OPEN pending the owner's next gate decision; Physical Design Freeze = **NO**.


## LOG-874 — one-time A5 runtime execution audit (2026-12-08)

The approved one-time A5 run is recorded in [LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md](LOG-874_A5_RUNTIME_EXECUTION_AUDIT.md). Run `47915191867`, attempt 1, tested `main` at `526ac2983f329eb1a87c39c6c9b86b816e09dbb8`; artifact `16103371541` passed independent ZIP and per-file SHA-256 verification. Both schedules are **INCONCLUSIVE / MISSING**, not OBSERVED or NOT_OBSERVED. The harness fails in `Recorder.check()`: `self.event("check", name=name, passed=...)` conflicts with `Recorder.event(self, name, **detail)`, raising `TypeError: Recorder.event() got multiple values for argument 'name'` in the finally/rollback-evidence path. No admissible SQL/EXPLAIN, blocker, NOWAIT, or rollback evidence was produced. Disposable template/schedule DB cleanup is recorded, but does not prove H/R rollback. No rerun is authorized; the one-time authorization is consumed. O1/A5 remains OPEN; Physical Design Freeze = **NO**. A narrow recorder-only code correction and a separate owner authorization are required before another dispatch. This runtime record supersedes the earlier pre-execution statements in this file that PR #8 was still open/unmerged or that A5 had not yet been run.
