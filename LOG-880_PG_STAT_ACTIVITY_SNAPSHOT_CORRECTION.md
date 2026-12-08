# LOG-880 — PostgreSQL activity snapshot correction (2026-12-08)

## Runtime finding

A5 run [48002865210](https://github.com/reza-7367/LOGISTICS/actions/runs/48002865210), attempt 1, ran on `main` at `0a9adcc2978a71993b2546222d8fb5b064f2b993`. Both schedules were INCONCLUSIVE. The artifact (ID `16141689855`) shows:

- `pg_blocking_pids(R)` returned exactly H in both schedules.
- The following `pg_stat_activity` read by H did not return R; `wait_event_type` was therefore unavailable.
- The recorder stopped before executed-SQL hash verification and NOWAIT probing.
- H and R rollback evidence passed; R never attempted commit; there were zero residual client backends before each disposable database was dropped; the template database was dropped.
- No `40P01` deadlock was recorded.

This is not evidence for or against the joined-row-lock footprint and is not a deadlock reproduction.

## Root cause and narrow correction

H queried `pg_stat_activity` earlier in the same still-open transaction, before R existed. PostgreSQL may retain the current-activity statistics snapshot for the transaction. Re-reading `pg_stat_activity` without clearing that snapshot can therefore omit R even though `pg_blocking_pids(R)` reports H.

The correction adds `SELECT pg_stat_clear_snapshot()` immediately before the `pg_stat_activity` observation inside the harness's `snapshot()` function. It does not change the two-session protocol, SQL/query, fixture, lock targets, probe, timeouts, teardown, application source, ORM, models, migrations or schema.

Official reference: https://www.postgresql.org/docs/18/monitoring-stats.html

## Change and validation boundary

- Branch: `cloud/log-880-clear-pg-stat-snapshot`
- Base: `main` at `32976dbef58a240ec82da3b68227f61fcb2254b3` (the latest main commit when the correction branch was created)
- Correction commit: `5c99d3c4700054c25afc625ada9e05bdbb4196f9`
- Merged PR: [#10](https://github.com/reza-7367/LOGISTICS/pull/10)
- Merge commit / current `main` HEAD at reconciliation: `6e9e5b7d5a3ab7fa8b4923cb978f6183c38e49d8`
- Changed runtime file: `.github/scripts/wp02_o1_a5_harness.py` only.
- This is a harness observation fix, not a lock-design decision.
- No workflow, SQL, Django command, database migration, test or application behavior was run or changed as part of this correction.
- At the time this correction record was written, runtime validation was pending. It was subsequently completed by corrected run `48053725462` on `main`; see [LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md](LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md) for the independently verified result.
- PR #10 was merged by Merge Commit `6e9e5b7d5a3ab7fa8b4923cb978f6183c38e49d8`. The corrected manual workflow ran once on commit `d6935aaf7d9933091c6fb4212d3070b7bbaa0933`; the LOG-880 snapshot correction worked in both schedules.

## Gate status

The correction is now runtime-validated by run `48053725462`; A5 acceptance is CLOSED for the exact bounded protocol, with Schedule A = NOT_OBSERVED and Schedule B = OBSERVED. The result supports Store-before-User only for the exact tested query, fixture and plan. Broader O1 architecture review remains OPEN; C2/C3/C4 and all other gates are unchanged. Physical Design Freeze = **NO**. Global Implementation Authorization remains **NO-GO** outside separately approved narrow slices. A4, C3 S.2, C4 S.3, Full Suite, unrelated workflows and production changes remain separately gated.


## Corrected runtime validation — LOG-881 (2026-12-08)

Run [48053725462](https://github.com/reza-7367/LOGISTICS/actions/runs/48053725462) on corrected `main` commit `d6935aaf7d9933091c6fb4212d3070b7bbaa0933` completed successfully. Artifact `16164666637` was independently downloaded; ZIP digest `b555cc197fa60c70e35bf40d7788d57cdb78bca2924debdabd0f7c79762ac6cc` matches the GitHub API digest and all 29 SHA256SUMS entries pass. Both live `pg_stat_activity` snapshots include R, confirming the stale-snapshot issue is corrected at runtime.

Schedule A is NOT_OBSERVED: R waited on H's Store S lock and acquired User N with NOWAIT. Schedule B is OBSERVED: R waited on H's User N lock and Store S NOWAIT returned `55P03`. Each schedule passed 36/36 checks; the summary passed 23/23. Both sessions' rollback/abort evidence, no-commit condition, no-third-backend condition, disposable database cleanup and template drop passed. No `40P01` deadlock was recorded. The exact bounded result supports Store-before-User; it is not a universal lock-order or deadlock proof. Full evidence and limits: [LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md](LOG-881_A5_RUNTIME_OBSERVATION_AUDIT.md).
