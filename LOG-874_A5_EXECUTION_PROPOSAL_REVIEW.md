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
