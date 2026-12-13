# LOG-919 — Post-LOG-918 lock-graph evidence reconciliation

**Date:** 2026-12-13  
**Repository / branch:** `reza-7367/LOGISTICS` / `main`  
**Reviewed baseline:** `9ce56c5e1362492c998ed482615ee5a094019096`  
**Review type:** READ-ONLY EVIDENCE RECONCILIATION / NO NEW TEST OR DEADLOCK CLAIM

## 1. Executive disposition

LOG-918 closes its exact four real-path Checkout interleavings at PostgreSQL READ COMMITTED and its two named lifecycle regressions. It does not close the global lock graph.

The evidence now supports a mixed disposition:

- **Exact deadlock reproduced:** LOG-889 Checkout + Store edit-request Review under its documented controlled deferred-FK schedule; LOG-897 Checkout + `add_store_member` and `reactivate_store_member` under their own controlled schedules; LOG-901 C3/S.2 real StoreAdmin Collector + `add_store_member`.
- **Exact serialization observed, no deadlock:** LOG-918 Checkout vs StoreAdmin deletion (both lock orders), LOG-918 Checkout vs Order-first fulfillment authorization (both lock orders), and LOG-898 Return Inspection vs Order-first return receipt.
- **Source-level bounded no-cycle finding:** LOG-916 found no shared existing Order/VendorOrder reverse edge in the reviewed Checkout vs Order-first service paths; Checkout creates new Order/VendorOrder rows while those services lock existing ones.
- **Still open:** global O1 writer/trigger/admin inventory; business-level S10 decision; C4/S.3; other Collector/cascade and privileged write paths; isolation and production configuration; exhaustive lock graph and physical-design gates.

A green Actions run means the experiment and its acceptance checks passed. It does not mean every application transaction succeeded: in deadlock experiments the real service may correctly be selected as PostgreSQL's victim and raise `40P01`.

## 2. LOG-918 exact runtime qualification

Run [49127283282](https://github.com/reza-7367/LOGISTICS/actions/runs/49127283282), job `151121921356`, tested commit `531f60a6975c94f998af719732231470085db459` on disposable PostgreSQL 18.6/PostGIS.

- Exact six-label command: six tests found; all six passed; test exit code 0.
- Four structured real-path records: all PASS; `evidence_complete=true`; four records; no validation errors.
- Every race observed distinct backend PIDs, READ COMMITTED on both connections, exactly the expected blocker from `pg_blocking_pids()`, and `Lock/transactionid` wait.
- Checkout → StoreAdmin deletion: deletion waited; Checkout committed; deletion rejected due to order history; Store retained.
- StoreAdmin deletion → Checkout: Checkout waited; deletion committed; Checkout failed closed; no Order/VendorOrder created.
- Checkout → fulfillment authorization: authorization waited; both operations completed with expected authorization/Checkout invariants.
- Fulfillment authorization → Checkout: Checkout waited; both operations completed with expected invariants.
- Both lifecycle regressions passed. The REPEATABLE READ stale-delete test is helper-level regression evidence only; it is not a real-path REPEATABLE READ qualification.
- Artifact `16681910768`; ZIP SHA-256 `8dd32387039875b139b55bf1495e81dc0264c864cc9f7a211473baf0b62cbf69`; `lock_graph.json` SHA-256 `27df7b30262bcf39bba8afb4de5eb55cc009f362bcc32d68d497e48e5ad0e46f`.
- A PostgreSQL `40001` appeared during the expected helper-level REPEATABLE READ regression and that regression passed. It is a serialization failure, not a deadlock.

**Acceptance:** LOG-918 is CLOSED for its four named READ COMMITTED interleavings and two named regressions only. StoreAdmin coverage invokes the real `delete_model` / service boundary, not the full Admin HTTP confirmation UI. No production database, role, isolation or deployment was qualified.

## 3. Consolidated evidence matrix

| Area / pair | Evidence | Current classification |
|---|---|---|
| Checkout ↔ Store edit-request Review | LOG-889 / LOG-896 reciprocal waits and PostgreSQL `40P01`; deferred Order.user FK is deliberately staged earlier than natural COMMIT timing | DEADLOCK REPRODUCED — exact controlled schedule |
| Checkout ↔ `add_store_member` | LOG-897 Run #2, `48401582088`, reciprocal wait graph and `40P01` | DEADLOCK REPRODUCED — exact controlled schedule |
| Checkout ↔ `reactivate_store_member` | LOG-897 Run #2, `48401582088`, separate reciprocal wait graph and `40P01` | DEADLOCK REPRODUCED — exact controlled schedule |
| StoreAdmin Collector ↔ `add_store_member` | LOG-901 Run #5, `49018745720`, PIDs 178/179, reciprocal waits, server-log deadlock DETAIL and `40P01` | DEADLOCK REPRODUCED — exact C3/S.2 schedule |
| Checkout ↔ StoreAdmin deletion | LOG-918 Run `49127283282`, both lock orders, expected blocker and final invariants | ONE-WAY SERIALIZATION / FAIL-CLOSED OUTCOMES — exact READ COMMITTED scope |
| Checkout ↔ fulfillment authorization | LOG-918 Run `49127283282`, both lock orders, expected blocker and final invariants | ONE-WAY SERIALIZATION — exact READ COMMITTED scope |
| Return Inspection ↔ return receipt writer | LOG-898 Run `48408339185`; Order-first writer waited on Inspection-held VendorOrder; no reverse wait; LOG-899 found no source reverse Order edge | ONE-WAY SERIALIZATION — exact schedule; S10 business invariant remains open |
| Checkout ↔ inspected Order-first Order/VendorOrder services | LOG-916 bounded source audit | No new deadlock established by reviewed source; not runtime/global proof |
| C4 UserAdmin deletion ↔ ownership transfer | LOG-900 source/Collector analysis | CONDITIONAL CANDIDATE / NOT RUNTIME-CLASSIFIED |
| Remaining global writers, triggers, admin/cascade and direct SQL | Incomplete inventory | OPEN |

## 4. Interpretation and boundaries

1. The three deadlock findings are separate exact interleavings. They must not be collapsed into a claim that all Checkout or membership operations deadlock.
2. LOG-918's four successful serialization races do not contradict earlier deadlock proofs: the competing transaction pairs and lock resources differ.
3. LOG-916's Order/VendorOrder/Store conclusion is bounded to reviewed paths. It does not override the independently proven Checkout/User cycles or C3 Collector cycle.
4. LOG-898/LOG-899 narrow the Return Inspection concern: the tested receipt writer waits one-way, and the reviewed inspection service does not subsequently request Order. The business decision whether inspection must serialize against Order state transitions remains for the owner.
5. C3/S.2 is no longer merely a candidate: LOG-901 Run #5 proved the exact real Admin Collector + `add_store_member` cycle. Remediation design is required before considering implementation. C4/S.3 remains deferred.
6. None of these disposable runs establishes production frequency, deployed database roles, production isolation, global absence of deadlocks, or readiness for Physical Design Freeze.

## 5. Recommended next bounded work

**Next: prepare a read-only C3/S.2 remediation design review.** Start from the proven cycle and the LOG-902 design record; compare the narrowest viable options against the retention, Store-first service, Django Collector and audit invariants. Do not change ORM, admin behavior, migrations, triggers, SQL or production configuration in that review. Present trade-offs and the exact invariant each option preserves, then obtain the owner's decision before implementation.

After C3 remediation design is reviewed, handle C4/S.3 as a separate owner-gated question. Keep O1's broader writer inventory and S10's business invariant separate; do not run another LOG-918 workflow because its exact scope is already qualified.

## 6. Work performed for LOG-919

- Read current `main`, `AGENTS.md`, LOG-916, LOG-895, LOG-897, LOG-899, LOG-900, LOG-901 Run #5, LOG-918 runtime evidence and canonical status documents.
- No application code, ORM, model, migration, workflow, SQL, Django command, database connection, test or Actions run was changed or executed.
- This document reconciles existing evidence only; it creates no new architecture or implementation authorization.
- Global status remains: O1 PARTIALLY MAPPED / OPEN; C3/S.2 DEADLOCK PROVEN / REMEDIATION DESIGN REQUIRED; C4/S.3 DEFERRED; Physical Design Freeze NO; Global Implementation Authorization NO-GO outside separately approved slices.
