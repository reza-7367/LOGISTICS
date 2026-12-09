# LOG-892 — A4 repeat-run artifact audit

**Date:** 2026-12-09  
**Repository:** `reza-7367/LOGISTICS`  
**Workflow run:** [48275789724](https://github.com/reza-7367/LOGISTICS/actions/runs/48275789724) (A4 run #5, attempt 1)  
**Run conclusion:** SUCCESS / BOTH A4 CASES PASSED / REVERSE USER EDGE OBSERVED IN BOTH  
**Source commit:** `fc10b192d019d0f79208cede3e01a558df86856c` on `refs/heads/main`

## 1. Execution identity and environment

- Workflow: `wp02-a4-checkout-deferred-fk-order-observation`.
- Job: `A4 real Checkout deferred User/Store FK ordering`, job ID `148205087249`.
- Run was manually dispatched against `main`; run status `completed`, conclusion `success`.
- All job steps succeeded, including baseline/source-drift guard, Python compilation, disposable DB proof, schema migration, both observations, manifest finalization and artifact upload.
- Disposable database: `test_pinmarket_wp02_e1_disposable`; `PGHOST=127.0.0.1`.
- PostgreSQL 18.6, server version number 180006; PostGIS 3.6.4; Django 6.1.3.
- A4-specific migration count: 51.
- A4 migration-manifest SHA-256: `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.
- The three required FKs were rechecked as validated, enforced and `DEFERRABLE INITIALLY DEFERRED`: Order.user→User, UserAddress.user→User, VendorOrder.store→Store.

This A4-specific 51-migration manifest supersedes the older harness-preparation description that referred to the 47-migration E1 base manifest. The E1 base manifest SHA remains `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`; the A4 workflow applied its separately pinned 51-migration schema.

## 2. Artifact integrity

Artifact: `wp02-a4-checkout-deferred-fk-order-observation`  
Artifact ID: `16268747501`  
ZIP size: 10,413 bytes  
GitHub artifact digest and independently downloaded ZIP SHA-256:

`1cbbaa2c3713db8b60edced37691e77347b01b2b40946c48208e7070dfa862bf`

All seven files listed in `SHA256SUMS` independently verified successfully:
- `a4-current-schema-fk-preflight.json`
- `a4-observation-report.json`
- `a4-schema-manifest.json`
- `a4-step.log`
- `migrate.log`
- `run-context.json`
- `run-context.txt`

No checksum mismatch was found.

## 3. Runtime observations

Both cases invoked the real `orders.views.order_create` view through Django's test Client. At the observed wait:
- Checkout was active on `COMMIT`, waiting on a PostgreSQL `transactionid` lock.
- `pg_blocking_pids(Checkout)` identified exactly the independent Store holder.
- Checkout backend PID matched the observed backend; only the expected Store-holder and Checkout client backends were present.
- The independent buyer-User `SELECT ... FOR UPDATE NOWAIT` probe failed with SQLSTATE `55P03`.
- The PostgreSQL lock snapshot showed Checkout waiting on the Store holder's transaction while retaining its own transaction. The User probe's `55P03`, with only the expected two client backends, establishes that Checkout already held a conflicting buyer-User row lock at that observation point. The artifact does not directly instrument the precise row-lock mode or identify the exact deferred RI trigger execution order.

| Variant | Checkout PID | Store holder PID | User NOWAIT | HTTP result | Committed rows |
|---|---:|---:|---|---|---|
| With saved address | 188 | 186 | `55P03` | 302 to `/orders/payment/1/` | 1 Order, 1 VendorOrder, 1 UserAddress |
| Without saved address | 193 | 191 | `55P03` | 302 to `/orders/payment/2/` | 1 Order, 1 VendorOrder, 0 UserAddress |

Both Checkout workers completed after Store release. Both protocol cases passed. The report has `overall_passed=true` and `reverse_user_edge_observed=true`.

The no-saved-address case is especially useful: the optional UserAddress insert is not required for the observed conflicting User lock. The common Order.user→User deferred FK is the common candidate source; the VendorOrder.store→Store deferred FK is consistent with the Store-side COMMIT wait. This is a bounded observation, not direct instrumentation of trigger firing order.

## 4. Interpretation and limits

- A4/C2 remains **CLOSED for the exact two Checkout variants, synthetic fixture, source commit, A4 schema and observed PostgreSQL plan**. This run independently repeats and corroborates the earlier accepted A4 result; it does not broaden the closure.
- Checkout's User-before-Store conflicting-lock/wait prefix is observed in both variants.
- Combined with the separate A5 Store-before-User observation, this supports the concrete cross-workflow candidate documented in LOG-888.
- This run did **not** execute the reciprocal Checkout/review schedule. It did not produce SQLSTATE `40P01` and does not prove a deadlock.
- The two observations use a disposable job-local PostgreSQL service, which is destroyed with the job.
- No application code, ORM query, model, migration, production schema or production database was changed.
- No Full Suite or unrelated workflow was run.

## 5. Gate disposition and next step

| Gate | Disposition |
|---|---|
| A4 protocol | **PASS** for both exact variants |
| C2 Checkout deferred-FK ordering | **CLOSED** for exact bounded scope |
| Cross-workflow A4/A5 candidate | **CONFIRMED as a candidate; not a reproduced deadlock by this run** |
| O1 broader writer/architecture inventory | **OPEN / EVIDENCE-FIRST** |
| C3/C4 and global writer inventory | **SEPARATE / OPEN** |
| Physical Design Freeze | **NO** |
| Global Implementation Authorization | **NO-GO** outside separately approved narrow slices |

The next bounded evidence gate remains the separately authorized LOG-889 reciprocal disposable-PostgreSQL experiment. Its corrected workflow/harness was merged via PR #21; the owner must manually dispatch the corrected workflow on `main`. Do not infer the reciprocal result from A4/A5 one-way observations.
