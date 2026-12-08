# LOG-887 — A4 runtime observation audit

**Date:** 2026-12-08  
**Repository:** `reza-7367/LOGISTICS`  
**Workflow:** `wp02-a4-checkout-deferred-fk-order-observation`  
**Run:** [48127446049](https://github.com/reza-7367/LOGISTICS/actions/runs/48127446049)  
**Run commit:** `eccd6d70814922f7066af4551e298c307b015c68`  
**Artifact ID:** `16198391334`  
**Artifact SHA-256 (GitHub API and downloaded ZIP):** `6c24f8e9b51c78365c42b34c4e132cd46fc3ddd99e9aebc3ae120b5f6570efc9`

## 1. Disposition

**A4 protocol PASSED in both authorized variants. C2's exact Checkout deferred User/Store ordering question is CLOSED for the tested source commit, fixture, 51-migration schema and PostgreSQL execution plan. A reverse User-before-Store lock edge was observed in both variants.**

This is an ordering observation, not a deadlock reproduction. O1's broader writer/architecture reconciliation remains OPEN; Physical Design Freeze remains **NO**; global Implementation Authorization remains **NO-GO** outside separately approved narrow slices.

## 2. Artifact integrity and environment

- GitHub Actions conclusion: `success`; all 14 principal workflow steps succeeded.
- PostgreSQL 18.6; PostGIS 3.6.4; Django 6.1.3.
- Exactly 51 migrations applied by the A4-only manifest.
- Original 47-migration base manifest SHA-256 unchanged: `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`.
- A4 51-migration manifest SHA-256: `4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.
- GitHub artifact ZIP digest matches the downloaded file's SHA-256.
- All seven entries listed in `SHA256SUMS` independently verify.

## 3. Runtime observations

Both variants reached the real `orders.views.order_create` path and entered `COMMIT`. In each case the checkout backend was actively waiting on a transaction-ID lock, and `pg_blocking_pids(checkout_pid)` identified exactly the Store-holder backend. The checkout PID matched the observed `pg_stat_activity` row. At the wait snapshot, the only client backends were the Store holder and the Checkout worker.

| Evidence | With saved address | Without saved address |
|---|---:|---:|
| Store holder PID | 169 | 174 |
| Checkout PID | 171 | 176 |
| COMMIT waiting on transactionid | Yes | Yes |
| Exact blocker is Store holder | Yes | Yes |
| Only expected client backends | Yes | Yes |
| User `FOR UPDATE NOWAIT` probe | SQLSTATE `55P03` | SQLSTATE `55P03` |
| Probe acquired User lock | No | No |
| Checkout completed after Store release | Yes | Yes |
| HTTP result | 302 to payment | 302 to payment |
| Orders for buyer | 1 | 1 |
| VendorOrders for Store/buyer | 1 | 1 |
| Saved addresses for buyer | 1 | 0 |

### Meaning of the NOWAIT result

The independent third connection attempted:

`SELECT id FROM accounts_user WHERE id=%s FOR UPDATE NOWAIT`

Both attempts failed with PostgreSQL `55P03`, meaning a conflicting lock on that buyer User existed at probe time. The pre-probe backend snapshot contained only two client backends: the Store holder and the Checkout worker. The holder's controlled role was to hold Store S; it was not a third User-locking transaction. Therefore the conflicting User lock was held by the in-flight Checkout transaction while that same transaction was waiting at COMMIT for the Store holder.

This is direct runtime evidence for a **User-before-Store wait prefix** in both tested Checkout variants. The optional saved-address insert is not required for this observation: the no-saved-address case also observes the conflict, leaving the common deferred `orders_order.user_id → accounts_user.id` path as the common User-FK candidate. The artifact does not instrument individual RI-trigger firing or prove a universal trigger order.

After the Store holder rolled back and released Store S, both Checkout workers finished successfully. The payment redirects and final row counts confirm one Order and one VendorOrder in each case, with exactly the expected saved-address count. No orphaned request or cleanup failure was reported.

## 4. Relationship to LOG-881 / O1

LOG-881/A5 observed Store-before-User for its exact joined review-query execution. LOG-887/A4 now observes the opposing User-before-Store prefix in the real Checkout transaction. These are bounded observations from different workflows and schedules. Together they establish an opposing lock-order pair worth treating as a concrete cross-workflow deadlock candidate when both paths contend for the same Store/User rows.

They do **not** prove that the two workflows have been executed concurrently in a reciprocal schedule, nor that PostgreSQL has produced a deadlock for this pair. No `40P01` was recorded, no reciprocal schedule was run, and this A4 workflow explicitly is not a deadlock test.

## 5. Scope and governance

- C2: **CLOSED for the exact two A4 Checkout variants, fixture, source commit, schema and observed PostgreSQL plan.**
- O1 broader writer/architecture reconciliation: **OPEN / EVIDENCE-FIRST**. The newly observed opposing prefix must be compared with the relevant Store-side writer/query path and any additional competing writers.
- C3/C4 and the wider global writer inventory remain separate.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.
- No application code, model, migration, ORM, production schema or production database changed.
- No Full Suite, production action, reciprocal deadlock test or unrelated workflow was run.

## 6. Next bounded step

Prepare a read-only, exact two-workflow lock-graph reconciliation using the A5 Store-before-User evidence and A4 Checkout User-before-Store evidence. Identify the common Store/User rows, actual lock modes, transaction boundaries and required preconditions. Only after that specification is reviewed should a separate reciprocal concurrency/deadlock reproduction be considered under its own explicit scope and execution gate. Do not infer that A4's success authorizes such a run.

