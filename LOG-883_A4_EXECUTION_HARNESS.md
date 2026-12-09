# LOG-883 — A4 Checkout deferred User/Store FK-order observation harness

**Date:** 2026-12-08  
**Repository:** `reza-7367/LOGISTICS`  
**Baseline main HEAD:** `fd6157d52ee1b700730a4fdf4ad3fc8365fcff8a` (LOG-882 documentation checkpoint)  
**Preparation branch:** `cloud/log-883-a4-checkout-observation`  
**Owner authorization:** The Product Owner explicitly authorized the bounded A4 observation on 2026-12-08, repeated with and without the optional saved-address insert.  
**Execution status:** HARNESS PREPARED / NOT DISPATCHED / NO RUNTIME RESULT.

## 1. Purpose and exact boundary

LOG-883 prepares the previously specified LOG-865 A4 observation to determine whether the real Checkout transaction already holds a conflicting row lock on buyer User N while its deferred Store S FK check is blocked at COMMIT.

Exactly two variants are included:

1. Checkout inserts the optional `UserAddress` before `Order` and `VendorOrder`.
2. Checkout omits the optional `UserAddress` insert and creates `Order` and `VendorOrder`.

For each variant:
- a holder connection locks the fixture Store S using `SELECT ... FOR UPDATE`;
- the real `orders.views.order_create` view is invoked through Django's test Client;
- the Checkout backend must be observed waiting at COMMIT, with `pg_stat_activity` showing a Lock wait and `pg_blocking_pids(Checkout)` identifying exactly the Store holder;
- an independent observer records `pg_locks` and probes the same buyer User N using `SELECT ... FOR UPDATE NOWAIT`;
- the Store holder is released, after which the real Checkout request must finish successfully and the expected Order/VendorOrder/(optional) UserAddress rows must exist.

The probe outcomes are both valid observations:
- acquisition succeeds: no conflicting User lock was present at that observation point;
- SQLSTATE `55P03`: a conflicting User lock was present at that observation point.

A `55P03` observation is not a deadlock. The harness does not create a reciprocal cycle or attempt to reproduce SQLSTATE `40P01`.

## 2. Evidence and database controls

- Uses a job-local `postgis/postgis:18-3.6` service only.
- Requires `PGHOST=127.0.0.1` and the pinned disposable database `test_pinmarket_wp02_e1_disposable`.
- Reuses the existing E1 provisioner and exact pinned 47-migration manifest; manifest SHA-256 is `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`.
- Before running A4, rechecks the exact three C2 FK relationships:
  - `orders_order.user_id → accounts_user.id`;
  - `accounts_useraddress.user_id → accounts_user.id`;
  - `orders_vendororder.store_id → stores_store.id`.
- Each must be exactly one FK, validated, enforced and DEFERRABLE INITIALLY DEFERRED.
- Fixture users, vendor, Store and Product use synthetic values only.
- Checkout SQL is captured with parameter values redacted; backend identities, wait state, blocking PIDs, lock rows, probe outcome, post-request counts and artifact checksums are recorded.
- The workflow requires `main` and has only a `workflow_dispatch` trigger. It has no push, pull_request or schedule trigger.
- No secrets or external database endpoint are used.

## 3. Files prepared

- `.github/scripts/wp02_a4_checkout_fk_order_observation.py` — two-case real-Checkout harness, Store holder, independent User NOWAIT probe, backend identity checks, SQL trace and JSON evidence.
- `.github/workflows/wp02-a4-checkout-deferred-fk-order-observation.yml` — manual-only workflow, baseline guard, job-local PostgreSQL/PostGIS, pinned migrations and evidence artifact upload.

Artifact name:
`wp02-a4-checkout-deferred-fk-order-observation`

Expected report:
`a4-observation-report.json`

The report's `overall_passed` means only that both protocol cases were observed correctly and each Checkout committed after the holder released Store S. It does not mean the reverse User edge was or was not observed. That conclusion is the separate `reverse_user_edge_observed` field plus each case's NOWAIT result.

## 4. Static review and limitations

The source and workflow were reviewed against:
- `orders.views.order_create` and its actual first `transaction.atomic()`;
- `Cart` session structure and the real `OrderCreateForm` fields;
- current Store/Product eligibility and delivery behavior;
- the E1 FK catalog and migration provisioner;
- repository manual-only CI and pinned-baseline rules.

**No Python syntax check, Django command, SQL experiment, test, workflow dispatch or runtime validation has been performed.** The connected GitHub integration exposes no `workflow_dispatch` action. Therefore this branch must not be described as a completed A4 execution or as runtime-validated harness.

The harness intentionally stops as inconclusive if:
- the request does not reach a verified COMMIT wait behind the exact holder;
- the blocker set or client-backend set is unexpected;
- the independent NOWAIT probe does not return one of the two expected outcomes;
- Checkout does not finish successfully after Store release;
- the expected committed rows do not match the case.

The job-local PostgreSQL service is disposable and is destroyed with the Actions job.

## 5. Gate disposition and next action

| Gate | Disposition |
|---|---|
| A4 owner authorization | **GRANTED** for exactly the two variants above |
| Harness source preparation | **PREPARED on this branch** |
| Static/runtime validation | **NOT RUN** |
| A4 workflow dispatch | **NOT DISPATCHED** |
| A4 runtime conclusion | **NONE / PENDING** |
| O1 broader architecture review | **OPEN / EVIDENCE-FIRST** |
| C2 Checkout deferred-FK ordering | **OPEN** |
| ORM query change | **NOT PROPOSED / NOT AUTHORIZED** |
| Physical Design Freeze | **NO** |
| Global Implementation Authorization | **NO-GO** outside separately approved narrow slices |

Next: review and merge the harness PR, then manually dispatch the workflow exactly once on `main`. After the run, independently inspect its job log, `a4-observation-report.json`, both case records, and every artifact checksum. Do not start a reciprocal deadlock test or change application code based solely on a NOWAIT result; first reconcile the observed result with the named Store writers and the exact Checkout plan.



## 6. Historical status correction — runtime execution supersedes preparation (2026-12-09)

This file is the original LOG-883 preparation record. Its §1–§5 accurately preserve what was authorized and prepared on 2026-12-08, but its "NOT DISPATCHED / NO RUNTIME RESULT" status is historical and is no longer the current project status.

The harness was merged to `main` via PR #11. The initial runs exposed harness/session and schema-closure issues, which were corrected in subsequent bounded changes. The accepted A4 runtime observation is recorded in [LOG-887_A4_RUNTIME_OBSERVATION_AUDIT.md](LOG-887_A4_RUNTIME_OBSERVATION_AUDIT.md); the independent repeat run and checksum verification are recorded in [LOG-892_A4_REPEAT_RUN_AUDIT.md](LOG-892_A4_REPEAT_RUN_AUDIT.md).

The final accepted A4 workflow used the A4-specific 51-migration manifest, not the original 47-migration E1 base manifest described in this preparation snapshot. The exact final manifest hash, run identity and evidence limits are in LOG-892. Do not use this preparation document's old pending status or 47-migration description as current execution state.
