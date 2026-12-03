# LOG-856 — Current Evidence Reconciliation

Date: 2026-12-03  
Repository: `reza-bagheri66/LOGISTICS`  
Branch baseline: `main` at merge commit `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`

## Authority and correction

This is the current consolidated technical evidence record. It supersedes earlier LOG-856 statements that live PostgreSQL catalog capture, exact Orders SQL, or Orders joined-lock targets remained uninspected. Earlier checkpoints remain historical. This report creates no owner policy and does not grant Physical Design Freeze.

## 1. Merged source state

- LOG-855 shared full-sealed-manifest Shipment-first locking remains implemented and CI-qualified, merged in PR #2 at `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09`.
- PR #3 / LOG-856 Orders lock-footprint hardening is merged to `main` at `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`.
- CANCELLED handover probe now uses `select_for_update(of=("self",))` and `.first()`, so only StorePackageHandover is locked. PostgreSQL/Django `.exists()` rewrote this joined query and dropped its explicit `OF` target.
- SHIPPED custody proof now scopes row locking to ShipmentCustody only; PickupAttempt, CourierReceipt and MissionAssignment remain joined for evidence validation, not as implicit lock targets.
- New Orders regressions capture actual `change_status()` SQL and assert exact `FOR UPDATE OF` targets.

## 2. CI evidence — exact tested HEADs

- Run [47110835411](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47110835411): required `full suite (required, DM-093)` passed on PR head `0e2888ac84c38e909139ba6c9f66ab50c7a282c3`; 1,031 tests passed. GEO job was skipped, not passed.
- Run [47132483380](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47132483380): workflow-policy validation passed on `c9e7a4e046eb9033433d96555743e09c63e9911f). This is not a second Full Suite.
- PR #3 was merged after those checks. Do not describe run 47110835411 as having run on merge commit `a06db640...`.

## 3. Local PostgreSQL 18.6 / PostGIS 3.6.2 catalog and migrations

Target: user-created development/test database `pinmarket_logistics_local_dev`, role `pinmarket_product_dev`, schema `public`. This is not production.

- All installed app migrations were applied successfully, including Accounts, Stores, Orders and Logistics. `showmigrations` showed all applied; `migrate --check` found no pending migrations; `makemigrations --check --dry-run` reported no changes; Django `check` reported no issues.
- Extensions observed: plpgsql and PostGIS 3.6.2.
- Exactly 16 Logistics tables were present.
- Three custody guard triggers were present on CourierCustodyHandoff, CourierCustodyHandoffAssertion and CourierCustodyTransfer. Catalog presence does not qualify trigger behavior.
- Every inspected Logistics index was `indisvalid=true` and `indisready=true`.
- All inspected Logistics CHECK/UNIQUE/PK/EXCLUDE constraints were validated. No unvalidated Logistics constraints were found.
- Every inspected Logistics FK was `DEFERRABLE INITIALLY DEFERRED`.
- Three unvalidated constraints remain outside Logistics: Accounts UserAddress WGS84 check, Stores Store WGS84 check, and Catalog Product category-required check. Their owning domains must determine validation policy.
- Four redundant `>=0` checks coexist with stronger `>=1` checks on Shipment generation, ManifestRevision revision, ManifestItem position and CustodyTransfer sequence. They are valid; no cleanup migration is justified solely for this redundancy.
- Catalog inspection was read-only. No DML or runtime `SELECT FOR UPDATE` was executed during catalog capture. Successful local migration application is not production deployment evidence.

## 4. Exact Orders SQL and lock footprint

The actual Orders call-site QuerySets were compiled; emitted SQL and plans were inspected inside `transaction.atomic()`.

- Before the fix, CANCELLED's joined unqualified `FOR UPDATE` could lock both StorePackageHandover and FulfillmentAuthorization. Merged code locks only `stores_storepackagehandover`; `.first()` preserves the explicit target.
- Before the fix, SHIPPED's joined unqualified `FOR UPDATE` could lock ShipmentCustody, PickupAttempt, CourierReceipt and MissionAssignment. Merged code locks only `logistics_shipmentcustody`.
- Captured regression tests assert these exact targets through actual status-change flows.
- Shipment rows remain locked in ascending PK order. Orders retains ownership of commercial status and FulfillmentAuthorization.
- SQL compilation, EXPLAIN without ANALYZE and captured test SQL are query-shape/plan evidence, not evidence of a production workload or a reproduced deadlock.

## 5. Closed work

- LOG-855 shared full-manifest Shipment-first locking across Assignment closure, Recovery and Courier arrival/receipt/reconciliation: implemented, merged and CI-qualified. Do not repeat its audit absent contradictory evidence.
- LOG-856 Orders joined-lock leakage in CANCELLED and SHIPPED status proof paths: fixed, regression-tested and merged.
- Local PostgreSQL catalog capture, migration-derived FK/unique/trigger crosswalk, and exact Orders SQL/lock-target qualification are complete for the inspected development schema and source revision.

## 6. Remaining open work

1. Consolidate the complete per-writer lock-order / wait-for graph across Accounts, Orders, Stores and Logistics, including implicit FK KEY SHARE waits, uniqueness/index waits, trigger-acquired locks and transaction boundaries.
2. Complete Recovery and Courier reconciliation A0-I serialization. Normal Inbox consumption source-confirms Inbox Event → exact Authorization through the Orders locking read port. Recovery still needs exact Authorization serialization at A0-I; Courier reconciliation still needs its exact revoked Inbox event/replay set pre-discovered and locked at A0-I before later domain phases.
3. Derive and run the minimal adversarial PostgreSQL two-connection matrix; distinguish source ordering, catalog facts, generated SQL and actually reproduced waits/deadlocks.
4. Test trigger behavior with explicit positive/negative PostgreSQL tests; trigger presence alone is insufficient.
5. Resolve the three non-Logistics unvalidated constraints with their owning domains.
6. OP-18 remains not implemented / not qualified. Owner-approved policy is not implementation authorization.
7. Physical Design Freeze remains **NO**. Implementation Authorization remains **NO-GO** for work behind that gate. This does not block independently safe slices already authorized by the owner.

## 7. CI policy — historical LOG-856 evidence and current superseding instruction

The workflow-policy validation run 47132483380 passed on commit c9e7a4e046eb9033433d96555743e09c63e9911f. It is evidence for that workflow-policy revision only; it is not a test of the current main HEAD.

**Superseding owner instruction — LOG-857 (2026-12-03):**

- All remaining workflows are manual-dispatch only; no automatic push or pull_request test runs.
- No CI, focused test, SQL concurrency test or Full Suite may be started without the owner's explicit approval.
- Before a proposed run, state the exact smallest useful test labels/scope and wait for approval.
- Targeted dispatch requires explicit labels and fails closed when they are absent.
- Full Suite is deferred until the small-correction batch is complete and separately authorized.

This report remains the evidence record for LOG-856. The current execution policy is recorded in LOG-857 of LOGISTICS_DECISION_LOG.md, LOGISTICS_ROADMAP.md and LOGISTICS_ARCHITECTURE.md. AGENTS.md must follow LOG-857, not the superseded PR-selected CI policy.

## 8. Next bounded task

Continue the read-only per-writer wait-for graph from LOG-857. Prioritize Recovery A0-U/A0-M/A0-I, Courier attestation A0-U/A0-I, Recovery E2/E3 ordering, Handoff joined-lock SQL/phase order, Mission creation Shipment PK ordering, implicit FK KEY SHARE and unique-index waits, trigger-acquired locks, and the adversarial two-connection matrix.

Do not repeat the completed local PostgreSQL catalog capture or Orders CANCELLED/SHIPPED SQL qualification. Do not run tests, CI or SQL concurrency experiments without explicit owner approval. Physical Design Freeze remains **NO**; Implementation Authorization remains **NO-GO** for gated work.
