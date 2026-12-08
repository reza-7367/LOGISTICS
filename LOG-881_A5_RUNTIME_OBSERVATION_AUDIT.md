# LOG-881 — A5 joined-row-lock runtime observation audit (2026-12-08)

## Executive disposition

**A5 ACCEPTED / CLOSED for the exact bounded protocol, query, fixture, database and observed plan.** Both reciprocal schedules produced conclusive classifications, all acceptance checks passed, the artifact ZIP digest matches GitHub's API digest, and all 29 files listed in `SHA256SUMS` verify.

The observations support **Store S before submitter User N** in the exact tested execution:
- Schedule A: `NOT_OBSERVED` — while R waited behind H's Store S lock, R's `FOR UPDATE NOWAIT` probe on User N succeeded.
- Schedule B: `OBSERVED` — while R waited behind H's User N lock, R's `FOR UPDATE NOWAIT` probe on Store S failed with SQLSTATE `55P03`, showing that R already held a conflicting Store S lock.

This does **not** establish a universal lock order across PostgreSQL plans, row counts, isolation contexts, data distributions or future query shapes. It is not a deadlock reproduction and does not prove that no other deadlock cycle exists. **O1's broader architectural disposition remains OPEN** pending review of this bounded result against the relevant writers and plan variability. No ORM/query change is authorized or implied. Physical Design Freeze = **NO**.

## Run and artifact identity

- Workflow run: [48053725462](https://github.com/reza-7367/LOGISTICS/actions/runs/48053725462), attempt 1, `workflow_dispatch`, branch `main`.
- Head commit: `d6935aaf7d9933091c6fb4212d3070b7bbaa0933` (includes the LOG-880 snapshot correction).
- Workflow: `.github/workflows/wp02-o1-a5-lock-footprint.yml`.
- Job: `147433727334`, conclusion `success`; both schedule steps and the final summary/acceptance/upload steps completed.
- Artifact: `wp02-o1-a5-lock-footprint-observation`, ID `16164666637`, 26,521 bytes.
- GitHub artifact digest: `sha256:b555cc197fa60c70e35bf40d7788d57cdb78bca2924debdabd0f7c79762ac6cc`.
- Independently downloaded ZIP SHA-256: the same `b555cc197fa60c70e35bf40d7788d57cdb78bca2924debdabd0f7c79762ac6cc`.
- The archive contains 30 entries; all 29 entries listed in `SHA256SUMS` passed `sha256sum -c`.

## Environment and pinned identity

- PostgreSQL 18.6; PostGIS 3.6.4; Django 6.1.3.
- Image: `postgis/postgis:18-3.6`.
- Exactly 47 pinned migrations; manifest SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`.
- Both H and R sessions used `read committed`.
- Both schedules used the same one-row fixture shape and the exact E1 SQL hash:
  `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`.
- The pre-captured SQL and SQL actually executed by R matched the E1 hash in both schedules.

## Schedule evidence

### Schedule A — H holds Store S; R waits on Store S; probe User N

- H PID 169; R PID 170.
- `pg_blocking_pids(R)` was exactly `[169]`.
- `pg_stat_activity`, after the LOG-880 `pg_stat_clear_snapshot()` correction, showed R as `active`, waiting on `Lock / transactionid`.
- The ungranted transaction-ID wait was attributable to H's transaction; no third client backend was present.
- R executed exactly one locking statement and its normalized SQL hash matched E1.
- Probe: `SELECT id FROM accounts_user WHERE id = 2 FOR UPDATE NOWAIT`.
- Probe outcome: **acquired**; savepoint recovery succeeded.
- Classification: **NOT_OBSERVED**. At this observation point, R did not already hold a conflicting lock on User N while blocked by H on Store S.
- Schedule checks: 36/36 passed.

### Schedule B — H holds User N; R waits on User N; probe Store S

- H PID 178; R PID 179.
- `pg_blocking_pids(R)` was exactly `[178]`.
- `pg_stat_activity` showed R as `active`, waiting on `Lock / transactionid`.
- The ungranted transaction-ID wait was attributable to H's transaction; no third client backend was present.
- R executed exactly one locking statement and its normalized SQL hash matched E1.
- Probe: `SELECT id FROM stores_store WHERE id = 1 FOR UPDATE NOWAIT`.
- Probe outcome: **lock_not_available**, SQLSTATE `55P03`; savepoint recovery succeeded.
- Classification: **OBSERVED**. R already held a conflicting lock on Store S while still blocked by H on User N.
- Schedule checks: 36/36 passed.

## Acceptance, cleanup and deadlock boundary

- Machine-readable summary: `overall_passed=true`; 23/23 summary checks passed.
- Both schedule classifications were conclusive; neither was INCONCLUSIVE.
- Both NOWAIT probes had valid outcomes and savepoint recovery.
- H rollback was confirmed with the connection transaction status `IDLE`.
- R's atomic block exited, its connection was `IDLE`, the server reported the R transaction `aborted`, and R never attempted commit.
- Both schedule harnesses exited 0 and wrote their completion markers; no residual client backends remained before database drop.
- Both disposable schedule databases and the template database were dropped; run context records `template_dropped=true`.
- PostgreSQL service log contains no `40P01` deadlock. Schedule B's `55P03` log entry is the expected NOWAIT probe failure, not a workflow or database-run failure.
- This protocol intentionally creates one-way waits and probes a second row. It does not create a cycle and must not be reported as a deadlock test.

## Interpretation and limits

The reciprocal observations are complementary, not contradictory:
1. When Store S is deliberately held by H, R is blocked on Store S and can still acquire User N with NOWAIT.
2. When User N is deliberately held by H, R is blocked on User N but cannot acquire Store S with NOWAIT because R already holds it.

Therefore, for this exact query, fixture and observed plan, the evidence supports Store S being locked before submitter User N. This resolves the specific A5 question about whether the reverse User-before-Store edge was observed: it was **not observed** in Schedule A; the reciprocal Store-before-User holding relationship was **observed** in Schedule B.

The result does not prove a global lock order for all rows in the joined query, all possible plans or all application writers. It does not independently qualify other code paths, deferred constraints, triggers, C2/C3/C4, or the full wait-for graph.

## Repository and gate update

- The LOG-880 correction remains a harness-only observation fix; this run provides its first runtime validation.
- No application source, ORM/query, model, migration, schema or production behavior changed in this run.
- A5 protocol acceptance is **CLOSED for this exact bounded evidence scope**.
- O1's broader architecture review remains **OPEN**: compare this observed Store-before-User relationship with the exact lock order of relevant writers, document plan/fixture limitations, and decide whether any further evidence is materially needed before considering an ORM lock-target change. Do not change the query merely because the plan contains `LockRows`.
- No A4, C2, C3/S.2, C4/S.3, Full Suite, unrelated workflow, production database action or application change is authorized by this result.
- Physical Design Freeze = **NO**; global Implementation Authorization remains **NO-GO** outside separately approved narrow slices.
