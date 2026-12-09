# LOG-897 — Run #1 failure audit and bounded harness correction

**Date:** 2026-12-09  
**Run:** [48350453240](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240)  
**Run commit:** `08cf98afeaa8876f4aa8d548bae6bfa5ad7ac54a`  
**Job:** `148469225880`  
**Artifact:** [wp02-log897-membership-return-inspection-evidence](https://github.com/reza-7367/LOGISTICS/actions/runs/48350453240/artifacts/16306214530) (ID `16306214530`)  
**Artifact ZIP SHA-256:** `438a554e8493822f4553b8fac5f75abd7e062bcfc79defb83121a042334e57a8`

## 1. Disposition

Run #1 **FAILED / NO LOCK EXPERIMENT CONCLUSION**. The workflow correctly passed its source-baseline guard, Python compilation, disposable-database preflight, PostgreSQL service startup, and all 51 pinned A4 migrations. It then failed in the dedicated harness. Neither membership case reached the controlled concurrency schedule, and the return-inspection SQL audit did not produce a query plan.

This run provides **no evidence for or against a deadlock** in `add_store_member` or `reactivate_store_member`. No application remediation or schema change follows from it.

## 2. Verified setup

- Manual `workflow_dispatch` on `refs/heads/main`, commit `08cf98afeaa8876f4aa8d548bae6bfa5ad7ac54a`.
- PostgreSQL 18.6 / PostGIS 3.6.4 in a job-local disposable service.
- A4 migration manifest SHA-256: `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.
- Exactly 51 migrations applied successfully.
- Source-baseline and no-application-drift guard passed.
- Harness Python compilation passed.
- Internal artifact checksums all verified against `SHA256SUMS`.

## 3. Membership cases — blocked before lock staging

Both case reports have the same shape:

| Evidence | `add_store_member` | `reactivate_store_member` |
|---|---:|---:|
| Checkout HTTP response | 200 | 200 |
| Payment redirect | none | none |
| Deferred User FK staged | false | false |
| Member worker started | no | no |
| Reciprocal wait graph | not reached | not reached |
| NOWAIT lock probes | not reached | not reached |
| PostgreSQL `40P01` | not observed | not observed |
| Residual experiment backends | none | none |
| Report cleanup flag | false | false |

The Checkout view returned its normal rendered-page status (HTTP 200), rather than the expected 302 redirect to `/orders/payment/...`. Therefore the request did not reach the Order/VendorOrder insert sequence where the harness stages the deferred User FK. The member service was never invoked in either case.

The initial harness used Latin-only test names (`LOG`, `897`) and an English placeholder address (`Disposable test address`). The established A4 Checkout harness uses the known-good Persian form payload. The 200 response is consistent with Checkout form validation, but Run #1 did not capture form errors, so the exact validation error is **not independently established**.

The report's `cleanup_passed=false` is conservative: the exception path did not populate the worker-finished flags before evaluating cleanup. Both case reports nevertheless show an empty residual-backend list, and the job's PostgreSQL container was stopped by GitHub Actions. This does not upgrade the harness cleanup flag to PASS.

## 4. Return-inspection SQL audit — transaction-context defect

The harness failed at:

```text
django.db.transaction.TransactionManagementError:
select_for_update cannot be used outside of a transaction.
```

Django requires compilation of a `select_for_update()` queryset inside `transaction.atomic()`, even when the intended operation is only to render SQL and run `EXPLAIN`. The harness attempted `qs.query.sql_with_params()` outside an atomic block. Consequently no SQL/EXPLAIN plan was captured and no return-inspection lock footprint may be inferred from this run.

PostgreSQL's service log contains no `deadlock detected` record and no experiment lock-wait/deadlock evidence.

## 5. Bounded correction prepared

The follow-up harness correction:

1. Uses the exact known-good A4 Persian Checkout form payload.
2. Enables Django test response context capture and records form/cart errors if Checkout does not redirect.
3. Reports an early Checkout precondition failure with the worker's HTTP status and redirect details instead of presenting it as an FK-staging timeout.
4. Records thread termination independently from whether a worker was started, so a clean precondition failure is not mislabeled as a resource leak.
5. Compiles the joined `select_for_update()` queryset and runs plain `EXPLAIN (FORMAT JSON, VERBOSE, COSTS, SETTINGS)` inside `transaction.atomic()`. `ANALYZE` remains disabled; the service is not called and no physical row-lock acquisition is claimed.

The correction changes only the dedicated LOG-897 harness and its documentation. Application source, ORM behavior, models, migrations, production settings, and schema remain unchanged.

## 6. Authorization and next gate

- The harness-only correction was merged through [PR #29](https://github.com/reza-7367/LOGISTICS/pull/29), merge commit `eb7a7cb908018266b57fffcbef0ba46fb0001796`.
- No workflow was rerun by the assistant after the correction merge.
- Any next manual dispatch remains a separate explicit owner action after the correction is merged.
- Even if a corrected run completes, a deadlock is proven only by the actual reciprocal wait graph plus PostgreSQL `40P01` and the required lock probes.
- Any proof remains limited to the exact staged interleaving; the deferred User FK is forced IMMEDIATE then DEFERRED earlier than its natural COMMIT timing.
- O1 remains **PARTIALLY MAPPED / OPEN**. C3/C4 remain separate. Physical Design Freeze = **NO**. Global Implementation Authorization = **NO-GO**. No Full Suite.


## 7. Superseding corrected execution — Run #2

Run #1 remains FAILED / NO LOCK EXPERIMENT CONCLUSION. The corrected harness was manually executed in [Run #2](https://github.com/reza-7367/LOGISTICS/actions/runs/48401582088), which passed and produced independent evidence for both real membership service paths. See [LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md](LOG-897_RUN2_INDEPENDENT_EVIDENCE_AUDIT.md). Run #2 does not retroactively change Run #1's outcome.