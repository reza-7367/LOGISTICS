# LOG-874 — A5 one-time runtime execution audit

**Date:** 2026-12-08  
**Project:** PinMarket  
**Active area:** Logistics  
**Repository:** `reza-7367/LOGISTICS`  
**Branch:** `main`  
**Workflow:** `wp02-o1-a5-lock-footprint` (`.github/workflows/wp02-o1-a5-lock-footprint.yml`)  
**Workflow ID:** `444577403`  
**Run:** [`47915191867`](https://github.com/reza-7367/LOGISTICS/actions/runs/47915191867)  
**Run attempt:** 1  
**Run event/ref:** `workflow_dispatch` / `refs/heads/main`  
**Commit under test:** `526ac2983f329eb1a87c39c6c9b86b816e09dbb8`

## 1. Disposition

**A5 result: INCONCLUSIVE / MISSING. Acceptance failed closed.** Neither Schedule A nor Schedule B produced an admissible `OBSERVED` or `NOT_OBSERVED` classification. This run does not establish a joined-row-lock footprint, a lock order, or the absence/presence of a deadlock. O1/A5 remains OPEN. Physical Design Freeze remains **NO**.

The workflow completed its job with conclusion `failure`; the failure occurred at **Summary, acceptance and SHA-256 manifest**. The Schedule A and Schedule B workflow steps themselves completed as wrapper steps, but each underlying Python harness process exited with code 1.

## 2. Run identity and environment

GitHub metadata independently confirms:
- Run ID `47915191867`, attempt `1`, event `workflow_dispatch`.
- Branch `main`, tested commit `526ac2983f329eb1a87c39c6c9b86b816e09dbb8`.
- Workflow path and ID match the approved A5 workflow.
- One run attempt is recorded; no rerun was performed during this audit.

The artifact's `run-context.txt` records:
- PostgreSQL `18.6`, server version number `180006`.
- PostGIS available version `3.6.4`.
- Image `postgis/postgis:18-3.6`.
- Pinned migration manifest SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`.
- Exactly 47 pinned migrations were applied to the disposable template database; `migrate.log` records successful completion.
- `template_dropped=true`.

These are environment/provisioning facts only, not A5 observation evidence.

## 3. Root cause

Both `sched-a-harness.log` and `sched-b-harness.log` contain the same traceback:

```text
File ".github/scripts/wp02_o1_a5_harness.py", line 83, in check
    self.event("check", name=name, passed=bool(passed))
TypeError: Recorder.event() got multiple values for argument 'name'
```

The current source defines `Recorder.event(self, name, **detail)`. The positional string `"check"` already binds the parameter `name`; passing `name=name` again as a keyword causes the `TypeError`. The collision occurs while recording the rollback check in the harness's `finally` block, after `teardown(...)` has been called. It prevents the remaining result/cleanup/timeline/completion evidence from being written.

This is a defect in the A5 evidence recorder, not evidence of a PostgreSQL lock behavior. The same defect is reached in both schedules.

## 4. Artifact and schedule evidence

Artifact:
- ID: `16103371541`
- Name: `wp02-o1-a5-lock-footprint-observation`
- GitHub-reported ZIP digest: `sha256:2489146369f6483e58d1f6dde2ef959e7b7f35cc2cdccdf2d5d22e418f85472c`
- Independently computed ZIP digest matched the GitHub digest.
- Every entry listed in the artifact's `SHA256SUMS` was independently hashed and matched.

Both schedule cleanup records show:
- `harness_exit_code=1`
- `harness_completed=false`
- `harness_sigkilled=false`
- `residual_backends_before_drop=0`
- `database_dropped=true`

Both result records were synthesized by the wrapper as `classification=MISSING`, with the reason that the harness did not complete cleanly and rollback/evidence are unproven. Both `sched-*-orm-sql.json` files are empty objects. The final summary classifies both schedules as `MISSING`; EXPLAIN evidence is absent; SQL hash, blocker attribution, NOWAIT, session isolation, rollback proof and completion checks do not pass.

**Important cleanup distinction:** zero residual backends and successful force-drop of the disposable schedule databases are containment/cleanup facts. They do not prove the harness's H/R rollback conditions. The artifact does not contain admissible rollback evidence.

The captured PostgreSQL service log contains no recorded deadlock marker, but because neither schedule produced valid observation evidence, this must not be interpreted as a successful negative deadlock or lock-footprint result.

## 5. Scope and safety

- No rerun or second A5 dispatch was performed.
- No application code, ORM, model, migration, production schema, E0 or E1 artifact was changed by this audit.
- The 47 migrations ran only while provisioning the disposable PostgreSQL template used by this workflow.
- No Full Suite, A4, S.2, S.3, or unrelated workflow was run.
- PR #6 and its branch remain outside this work.
- The A5 harness source was inspected read-only; it was not modified here.

## 6. Required correction and next gate

A narrowly scoped harness correction is required before another A5 attempt. The recorder API must avoid reusing the same parameter name for the event type and a detail field. A robust form is to rename the positional parameter to `event_type` and retain the serialized `"event"` property, or to use a distinct detail key such as `check_name`. The change must preserve the evidence schema and must not alter the observation SQL, ORM query, fixture, migration manifest, database plan, timeout policy or lock protocol.

Before any new runtime attempt:
1. Cloud should implement only the recorder collision correction and provide the exact commit/diff.
2. Review the corrected source and confirm that all evidence-writing and fail-closed paths remain intact.
3. Obtain a separate explicit owner authorization for a new A5 dispatch. The earlier one-time execution authorization has been consumed; no rerun is authorized by this record.
4. If separately authorized, execute only the corrected A5 workflow once and audit its artifact.

Until those gates are met, **do not dispatch or rerun A5**. No architecture/physical-design conclusion is changed by this run.

## 7. Cloud correction record — LOG-875 Recorder fix (2026-12-08)

Cause of the earlier A5 failure (run `47915191867`): `Recorder.check()` called `self.event("check", name=name, passed=...)`, but `Recorder.event` was declared `event(self, name, **detail)`, so the keyword `name` collided with the positional parameter and raised `TypeError: Recorder.event() got multiple values for argument 'name'`. Change (`.github/scripts/wp02_o1_a5_harness.py` only, branch `cloud/log-875-a5-recorder-fix`, commit `9b458ff45c9f1f79f8608ce46ce47a3046e534fd`, base `main` `a50373243f069ee0e996caf912fc55227040c059`): the parameter is renamed `event_type`; the JSON timeline field remains `event`. All 15 `event` call sites (14 `rec.event(...)` plus the one in `check`) pass the event type positionally and their detail keywords are unchanged; the `check` call (detail key `name`) is now valid. Call-site review found no other collision (no call passes `event_type`, `self`, `ts` or `event`; the `**identity` keys do not collide). No other harness behavior changed: lock protocol, timeout, teardown and fail-closed logic, ORM/query/SQL/fixture/model/migration/schema, E0 and E1 are untouched. Validation: `python -m py_compile` syntax check only (passed) — this is not runtime correctness evidence; runtime validation has NOT been performed. The earlier A5 run remains invalid and INCONCLUSIVE/MISSING and is not evidence for or against the lock hypothesis. A new run needs separate owner authorization; none is granted. No workflow, test, SQL, Django command or A5 run was executed; main and PR #6 untouched. At the time this correction record was prepared, no PR had yet been created for this branch. PR #9 was subsequently opened for review.


## LOG-877 — PR #9 merged; runtime evidence boundary unchanged (2026-12-08)

With explicit Product Owner authorization, PR #9 was merged into `main` using the **merge commit** method. PR #9 is closed/merged; merge commit and new `main` HEAD are `05ea391dfdee3266ab62b6e6ff9bbe64e6acec41`. The merged scope is the narrowly reviewed `Recorder.event` parameter rename (`name` → `event_type`, preserving serialized key `event`) plus the PR's documentation updates.

This merge does **not** rehabilitate A5 run `47915191867`: both schedules remain INCONCLUSIVE/MISSING, and no lock-footprint or rollback conclusion follows. No A5 dispatch/rerun, test, SQL, Django command, or workflow was executed as part of this merge. A new A5 runtime attempt still requires separate explicit Product Owner authorization. O1/A5 remains OPEN; Physical Design Freeze = **NO**.


## LOG-878 — Post-merge static audit of Recorder and A5 evidence-finalization path (2026-12-08)

**Reviewed revision:** merged PR #9 code on `main`; merge commit `05ea391dfdee3266ab62b6e6ff9bbe64e6acec41`. The current branch may contain later documentation-only commits; the reviewed harness blob is `01869b9d0b33ada2748d107aa710e2160b3f90ec`, and the reviewed runner blob is `b0af2de97b1c506a2c25f5a413338d113badd5de`.

**Scope:** static source inspection only, covering `Recorder.event/check`, all event call sites, the two-session worker/teardown evidence path, the schedule wrapper's timeout/completion-marker handling, final jq acceptance, and the manual-only workflow definition. No Python execution, tests, SQL, Django command, workflow dispatch/run, or A5 runtime attempt was performed.

**Findings:**
- The merged correction is present: `Recorder.event(self, event_type, **detail)` serializes the event type under the existing JSON key `event`. The former duplicate-`name` call in `Recorder.check` is now valid.
- All 15 event call sites were inspected (14 `rec.event` and one `self.event`). Current static call sites do not supply reserved detail keys `event` or `ts`; the `identity` mapping also contains no collision with the event envelope. No current call-site regression was identified.
- The worker's no-commit guard, atomic rollback, post-atomic connection-state capture, server-side `pg_xact_status` check, and H transaction-idle check remain represented in the evidence and required by final acceptance.
- The shell wrapper requires exit code zero plus a matching completion marker written last. Missing/mismatched completion or non-zero exit downgrades a prior conclusive classification to INCONCLUSIVE/MISSING. Force-dropping disposable databases is treated as containment, not rollback proof.
- Final acceptance independently requires conclusive schedule classifications, all validity checks, matching SQL hashes, clean NOWAIT/savepoint recovery, successful completion, zero residual backends, database cleanup, both rollback proofs, read-committed isolation, absence of SQLSTATE 40P01, PostgreSQL log capture, plan-only EXPLAIN labels, and template cleanup.
- The A5 workflow remains manual-only (`workflow_dispatch`); this review did not dispatch it.

**Low-priority hardening note (not a current blocker):** `Recorder.event` currently constructs `{"ts": now(), "event": event_type, **detail}`. Python mapping expansion allows a future caller to override the reserved `event` or `ts` fields if those keys are ever added to `detail`. No current call site does so. Consider rejecting reserved keys or making the envelope fields authoritative in a future separately reviewed change; no code change is requested or made by this audit.

**Disposition:** no blocking defect was found in the merged Recorder correction or the statically inspected fail-closed evidence path. This is not runtime validation and does not rehabilitate A5 run `47915191867`, which remains INCONCLUSIVE/MISSING. O1/A5 remains OPEN; a new A5 execution still requires separate explicit Product Owner authorization. Physical Design Freeze remains **NO**.


## LOG-879 — Owner authorization received; dispatch blocked by integration capability (2026-12-08)

The Product Owner explicitly authorized proceeding with the necessary work after LOG-878, including a new A5 runtime attempt. The intended bounded execution is exactly one dispatch of `.github/workflows/wp02-o1-a5-lock-footprint.yml` from `main` at the corrected Recorder revision, followed by independent artifact/log review. The workflow is manual-only and provisions a job-local PostgreSQL 18.6 + PostGIS 3.6.4 service, applies the pinned 47-migration manifest to a disposable template, creates one disposable database per schedule, runs Schedule A and Schedule B, then performs cleanup and evidence acceptance. No production/shared database is referenced by the workflow.

**Execution blocker:** the GitHub integration available in this session exposes repository/file reads, workflow-run/log/artifact reads, and rerun operations for existing runs, but exposes no `workflow_dispatch` / create-workflow-run operation. The prior run `47915191867` cannot be rerun as a substitute: it targets the old faulty Recorder revision and would not validate the merged fix. No alternate dispatch mechanism is available in this session.

**What happened:** current `main` was re-read and confirmed at `65c37158aa7732025fdf82aab8083ffb7d6bdd8c`; the workflow definition and corrected harness/runner were inspected. No workflow was dispatched or rerun; no tests, Python harness, Django command, SQL probe, or PostgreSQL execution was performed. No lock-footprint result or rollback proof is claimed.

**Disposition:** owner authorization is received but remains unexercised because the required GitHub dispatch capability is unavailable. O1/A5 remains OPEN; run `47915191867` remains INCONCLUSIVE/MISSING; Physical Design Freeze remains **NO**. The next operational step is to dispatch this exact workflow once from `main` using an authorized GitHub Actions interface, then independently inspect its run and artifact. Do not rerun the historical failed run.


## LOG-880 — A5 runtime observation: stale pg_stat_activity snapshot (2026-12-08)

**Run:** [48002865210](https://github.com/reza-7367/LOGISTICS/actions/runs/48002865210) · attempt 1 · `workflow_dispatch` · `main` · commit `0a9adcc2978a71993b2546222d8fb5b064f2b993` · workflow `.github/workflows/wp02-o1-a5-lock-footprint.yml`.

**Disposition: INCONCLUSIVE / acceptance failed closed.** Schedule A and Schedule B both reached the blocker check, but both failed the subsequent `pg_stat_activity` validation. In each schedule, `pg_blocking_pids(R)` returned exactly `[H]`; the next activity snapshot did not contain R, so the check “R is active and waiting on a Lock event” received a null activity row. Both schedules were therefore classified INCONCLUSIVE. This run does not establish the joined-row-lock footprint, a lock acquisition order, or a deadlock result. O1/A5 remains OPEN; Physical Design Freeze = **NO**.

**Root cause identified from the artifact and source:** H's psycopg connection is opened with `autocommit=False`. Before R is created, H runs `h_settings` and the “no other client backend before H locks” query against `pg_stat_activity`, thereby requesting current-activity information inside H's still-open transaction while R does not yet exist. After R connects and becomes blocked, the later `snapshot()` query reads `pg_stat_activity` again from that same transaction. PostgreSQL 18 documents that information about current queries of all sessions is collected on its first request within a transaction and the same information is displayed throughout that transaction; `pg_stat_clear_snapshot()` discards the cached information. This explains why the activity query could omit the newly created R backend while the independent `pg_blocking_pids(R)` call still identified H. See the PostgreSQL 18 monitoring documentation: https://www.postgresql.org/docs/18/monitoring-stats.html and run-time statistics configuration: https://www.postgresql.org/docs/18/runtime-config-statistics.html.

**Artifact:** `wp02-o1-a5-lock-footprint-observation`, artifact ID `16141689855`, GitHub ZIP digest `sha256:102d379da34ff9821a8f20f67c8c379d92566d77563d9f2f9834e3036cf5339d`. Environment: PostgreSQL 18.6, PostGIS 3.6.4, Django 6.1.3; exactly 47 pinned migrations; manifest SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`. Pre-captured SQL hash matched E1 (`9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`) in both schedules. The harness aborted at the activity-row validation before it wrote the executed-SQL hash or reached the NOWAIT probe; those fields remain unset and must not be inferred as passing.

**Cleanup and safety evidence:** both H and R rollback proofs passed: H was IDLE after rollback; R exited `atomic()`, was IDLE with autocommit restored, server-side `pg_xact_status` reported `aborted`, and no commit was attempted. Both schedules had zero residual backends before database drop; both disposable schedule databases were dropped; `template_dropped=true`. Each Python harness returned its designed INCONCLUSIVE exit code 3 and wrote a completion marker; the shell wrapper intentionally treats nonzero exit as not clean completion, so `harness_completed=false` and final acceptance remains failed. PostgreSQL logs contain no 40P01/deadlock marker. These cleanup facts do not convert either schedule into a conclusive observation.

**Narrow corrective direction (not implemented by LOG-880):** refresh the current-activity snapshot on H immediately before the `pg_stat_activity` observation (e.g. call `pg_stat_clear_snapshot()` before taking the snapshot), or redesign the monitor so it obtains a fresh activity view without reusing H's transaction snapshot while preserving the two-session/no-third-client invariant. Keep the independent `pg_blocking_pids`, blocker attribution, SQL-hash, NOWAIT/savepoint, rollback, completion-marker and cleanup gates. A source change and any further A5 dispatch are separate actions; this one-run authorization is consumed. No code, SQL, ORM, migration, production schema, test, Django command, or additional workflow was changed or run during this audit.
