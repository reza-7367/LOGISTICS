# LOG-894 — corrected LOG-889 reciprocal deadlock run: independent artifact audit

**Date:** 2026-12-09  
**Repository:** `reza-7367/LOGISTICS`  
**Workflow run:** [48301763215](https://github.com/reza-7367/LOGISTICS/actions/runs/48301763215) (run #4, attempt 1; manual dispatch)  
**Workflow conclusion:** SUCCESS  
**Source:** `main`, commit `0d4403ba4449d4039e6dbaea9ee2039449b3a408`  
**Job:** `148295634362` — LOG-889 real Checkout/review reciprocal lock schedule  
**Artifact:** `wp02-log889-reciprocal-deadlock-evidence`, ID `16283546838`  
**Artifact ZIP:** `LOG-889-run-48301763215.zip`  
**GitHub artifact digest / independently computed ZIP SHA-256:** `a981a95f0b5341f61b7398a8f223152ba8975c476a54c9a5dc804770cebe9c6b`

## 1. Executive result

**LOG-889 structured protocol: PASS. The exact controlled Checkout/Review reciprocal deadlock is PROVEN.** This corrected run closes the outstanding observer false-negative from LOG-893. The JSON report records `protocol_completed=true`, `deadlock_proven=true`, and `outcome=DEADLOCK_REPRODUCED`. All 16 substantive workflow steps completed successfully.

This is a bounded proof for the exact real Checkout view / real Store edit-request review service pair, fixture, pinned schema and deliberately coordinated interleaving. It is not a claim that ordinary production traffic naturally reaches the same timing, nor a global lock-order theorem.

## 2. Run, environment and artifact integrity

- PostgreSQL 18.6; PostGIS 3.6.4; Django 6.1.3; isolation READ COMMITTED.
- Disposable job-local database: `test_pinmarket_wp02_e1_disposable`.
- A4 manifest: 51 migrations; SHA-256 `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.
- Base E1 manifest SHA-256: `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`.
- The exact executed Review locking SQL hash is `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`, equal to the pinned A5 hash; `review_sql_matches_a5=true`, `executed_review_sql_matches_a5=true`, statement count = 1.
- ZIP size: 17,483 bytes. Independently computed SHA-256 matches GitHub's artifact digest exactly.
- All seven payload files listed in `SHA256SUMS` independently passed: schema manifest, harness log, migration log, PostgreSQL service log, reciprocal report, run-context JSON and run-context text.

## 3. Protocol evidence

- Fixture: one Store, buyer User also the active Store manager, no saved address; one edit request and one product.
- Checkout backend PID 180, transaction ID 876. Review backend PID 182, transaction ID 877.
- The harness deliberately executes the actual deferred `Order.user_id` FK check IMMEDIATE and then DEFERRED immediately before the actual VendorOrder INSERT, pausing Checkout at that point. This stages the real FK KEY SHARE lock earlier than its natural COMMIT timing; A4 separately observed the natural Checkout COMMIT wait prefix.
- Before Review starts, the independent buyer-User NOWAIT probe returns `55P03`, confirming Checkout's conflicting User lock.
- Review is observed active on a transaction-ID Lock wait, blocked by Checkout PID 180. The query activity text is truncated, but the corrected predicate no longer depends on the missing tail.
- While Review waits on User, the independent Store NOWAIT probe returns `55P03`, confirming Review already holds a conflicting Store lock.
- Checkout is then observed active at `COMMIT`, waiting on a transaction-ID lock and blocked by Review PID 182.
- The captured reciprocal graph is explicit: Review PID 182 waits for Checkout PID 180; Checkout PID 180 waits for Review PID 182. The lock snapshots record the corresponding ungranted ShareLock requests on transaction IDs 876 and 877.
- PostgreSQL server log independently records the reciprocal cycle and `ERROR: deadlock detected`. Review worker receives SQLSTATE `40P01`; Checkout worker completes its request with HTTP 302 to `/orders/payment/1/`.
- Both worker threads finish; `checkout_release_signal_sent=true`; no residual experiment backends remain; `cleanup_passed=true`.

The Review worker's `40P01` is the expected transaction victim outcome, not a harness failure. The report's `review_worker_completed_without_error=false` and worker error traceback are consistent with PostgreSQL aborting that transaction to resolve the proven deadlock.

## 4. Corrected observer assessment

The previous LOG-893 failure required `FOR UPDATE` to appear in the truncated `pg_stat_activity.query`. The corrected observer identifies the expected Review process by PID/application name, active Lock wait, Checkout blocker and StoreEditRequest query marker. The complete SQL is independently captured by the worker and still must match the pinned A5 SHA-256. The new run passes the full structured protocol, including both NOWAIT probes, Checkout COMMIT wait, reciprocal graph and lock snapshots.

## 5. Bounded disposition

| Item | Result |
|---|---|
| Corrected LOG-889 harness protocol | **PASS** |
| Reciprocal Checkout/Review wait graph | **PROVEN** |
| PostgreSQL deadlock detection / Review SQLSTATE | **40P01** |
| Exact Review SQL identity vs A5 | **MATCH** |
| User NOWAIT / Store NOWAIT | **55P03 / 55P03** |
| Checkout COMMIT wait blocked by Review | **OBSERVED** |
| Worker completion / residual backends / cleanup | **PASS** |
| Natural unmodified request timing | **NOT ESTABLISHED**; the harness deliberately stages the deferred User FK lock before the natural COMMIT point |
| O1 broader writer/architecture inventory | **OPEN** |
| C3/C4 and remaining global writer inventory | **SEPARATE / OPEN** |
| Physical Design Freeze | **NO** |
| Global Implementation Authorization | **NO-GO** outside separately approved narrow slices |

The controlled experiment proves that the tested real application paths can form this reciprocal deadlock under the specified interleaving. It does not by itself establish the frequency or natural reachability of that interleaving in production, a universal lock order, or the appropriate production remediation.

## 6. Change and execution boundary

This run validates the harness-only observer correction merged in PR #23. No application view/service, ORM query, model, migration, production setting, schema or production database was changed by this evidence run. No Full Suite was run. No additional workflow was dispatched as part of this audit.

## 7. Next gate

LOG-889's narrow controlled reproduction is accepted and closed for this exact scope. The next work is not an automatic ORM or schema change: continue the broader O1 writer/lock-graph reconciliation, separately track C3/C4, and prepare a remediation proposal only after the remaining relevant writer paths, trigger/FK behavior and natural execution conditions are assessed. Preserve **Physical Design Freeze = NO** and **Global Implementation Authorization = NO-GO** outside separately approved narrow slices.
