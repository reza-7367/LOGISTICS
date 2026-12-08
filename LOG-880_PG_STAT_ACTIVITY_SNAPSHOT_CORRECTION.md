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
- The existing run remains INCONCLUSIVE. A5 must be run only against the corrected revision; historical run `47915191867` and run `48002865210` are not substitutes.
- The owner authorized one corrected manual A5 dispatch. PR #10 has now been reviewed and merged to `main` by Merge Commit `6e9e5b7d5a3ab7fa8b4923cb978f6183c38e49d8`. The available GitHub integration has no workflow-dispatch operation, so the exact manual workflow `.github/workflows/wp02-o1-a5-lock-footprint.yml` remains to be dispatched once through an authorized GitHub Actions interface; its resulting run and artifact must be independently audited.

## Gate status

O1/A5 remains OPEN pending a valid corrected run and artifact review. The correction is merged but not runtime-validated. C2/C3/C4 and all other gates are unchanged. Physical Design Freeze = **NO**. Global Implementation Authorization remains **NO-GO** outside separately approved narrow slices. A4, C3 S.2, C4 S.3, Full Suite, unrelated workflows and production changes are outside this authorization.
