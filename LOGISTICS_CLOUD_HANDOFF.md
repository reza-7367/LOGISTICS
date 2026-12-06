# PinMarket Logistics — Cloud Coding Agent Handoff

**Canonical repository:** reza-7367/LOGISTICS (reza-bagheri66/LOGISTICS is historical provenance only)  
**Canonical branch:** main  
**Scope:** Logistics only, with read-only inspection of shared-domain source where needed to understand ownership and lock interactions.  
**Latest verified main baseline after LOG-869 / PR #4 merge:** `837fcf14a9a2ec4dc59501d0292daef4de6c71a9`. PR #4 merged as a documentation-only change. At every new task start, record actual main HEAD; do not assume this remains current.

## 1. Mission

Act as the implementation engineer under the repository owner's decisions and the architecture/Work Package plan. Do not redesign approved boundaries, reopen closed decisions, infer external contracts, or claim capabilities are complete without acceptance evidence.

The active checkpoint is LOG-869: the Product Owner has approved the narrow C1 design to use `select_for_update(no_key=True)` / PostgreSQL `FOR NO KEY UPDATE` for only the target User re-read in `transfer_store_ownership`. This is design approval only. Do not implement it, alter tests/workflows, run SQL/catalog capture or dispatch CI until separate explicit authorization is granted for each exact activity.

## 2. Required reading order

Read these files in order before inspecting code:

1. LOGISTICS_DOCUMENT_INDEX.md — complete root-only documentation inventory, authority hierarchy and supporting-specification map.
2. AGENTS.md — repository scope, owner-controlled test policy and reporting rules.
3. README-LOGISTICS.md — product scope and current entry point.
4. LOGISTICS_DECISION_LOG.md — especially the Current Decision Disposition Register and owner-approved architecture boundary addenda.
5. LOGISTICS_ROADMAP.md — especially section 4.1 Work Package Matrix and WP-01.
6. LOGISTICS_ARCHITECTURE.md — ownership, lifecycle, privacy and source-conformance matrices.
7. LOGISTICS_DATA_MODEL.md — logical entities and invariants.
8. LOGISTICS_INTEGRATION_CONTRACTS.md — cross-domain contracts and source ownership.
9. LOGISTICS_PROJECT_STRUCTURE.md — one-app package boundary and current-vs-target package mapping.
10. LOGISTICS_IMPLEMENTATION_STATUS.md — current source, evidence, gaps and readiness boundaries.
11. LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md — completed PostgreSQL catalog and Orders SQL evidence.

Supporting architecture, source-audit, lifecycle, Courier Finance, destination/privacy and proof documents are maintained as top-level files and indexed in `LOGISTICS_DOCUMENT_INDEX.md`. Follow only the supporting documents referenced by the canonical section under review; do not search for a second Logistics architecture tree or treat historical session snapshots as current execution instructions.

If two documents appear inconsistent, prefer the latest explicit owner decision and the Current Decision Disposition Register. Preserve older entries as historical evidence; do not treat an older interim status as current when a later decision/evidence entry supersedes it.

## 3. Repository and scope constraints

- Work only in reza-7367/LOGISTICS. Do not switch to pinmarket-product/Catalog or another repository.
- Logistics is one Django app and a modular monolith. Internal capabilities are packages inside logistics/, not separate Django apps.
- Orders owns Order, VendorOrder, commercial status, Fulfillment Authorization and its Outbox.
- Stores owns Store, Product/stock, readiness, Store Courier nomination, Store handover, return receipt and inspection.
- Accounts owns base User identity and login.
- Geo owns shared spatial/geographic primitives and facts.
- Logistics owns Shipment, Mission/Manifest, Offer, Assignment, Pickup/Custody/Handoff, logistics recovery/operations and the internal Courier capabilities.
- PinMarket shared Notification owns channels/providers/receipts/retries. Do not add a Logistics-local sender.
- V1 last-mile operations are PinMarket-managed Couriers, not a separate third-party Carrier domain by default.
- Support belongs inside Logistics, but OP-31 Support workflow implementation is deferred.
- Logistics owns delivery-fee calculation/quote; PinMarket Checkout/Orders collects it. The current Stores/Orders implementation is a documented migration gap, not an accepted ownership alternative.
- Turn-by-turn navigation is delegated to external map applications. Do not build a custom road-routing engine, route optimizer, route matrix or road ETA.
- Do not pre-create empty packages. Add an internal package only when an authorized implementation slice needs it.

## 4. Binding owner decisions and non-negotiable invariants

- Pre-acceptance destination projection: only trusted city/neighborhood/street/alley components when present in a source-owned structured snapshot; otherwise expose no preview. Never parse free text, reverse-geocode, or expose building/unit/floor/access instructions, recipient PII or exact coordinates before acceptance.
- After acceptance, exact destination access remains scoped to the accepted active Assignment and authorized Courier.
- DeliveryProof follows LOG-784: one purpose-bound challenge per Shipment; guest Recipient is supported; delegate requires an explicit verifiable grant; OTP alone is insufficient; the authenticated physical Courier must match the recognized Custody holder.
- Orders shipped-to-completed must not be accepted without the matching recipient-bound DeliveryProof. This guard is currently missing; do not claim completion.
- LOG-843: Accounts User deactivation atomically suspends retained Logistics Membership. User reactivation alone must not restore Logistics authority; explicit platform-superuser Membership reactivation is required. Current code does not implement this lifecycle.
- OP-18 policy is approved, but its Case/Resolution/private-evidence/access-audit/retention/command implementation is not. Current MediaAsset is not a suitable Custody evidence service.
- Store readiness, nomination, handover, receipt/inspection and stock assertions remain Stores-owned. Do not duplicate or mutate them from Logistics.
- Shipment is an immutable source-generation obligation and has no standalone status enum in current source. Do not invent a parallel Shipment state machine.
- A Store handover, Courier arrival, Courier receipt, Custody, Mission closure, GPS location or OTP success alone is not final delivery proof.

## 5. Current verified work — do not repeat

- WP-01 (LOG-857 read-only lock graph) and the WP-01A corrections are delivered and architect-reviewed; reconciled findings are in the LOG-858 sections of the Architecture and Implementation Status. P1/P2/P2b/P3/P4/P5 remain hypotheses.
- LOG-867 proves C1 deadlock only for its exact tested registration/transfer schedule (run 47629454612; SQLSTATE 40P01); no production lock change was included.
- LOG-868 documentation reconciliation was merged by PR #3; merge commit 2a88229eef4485c8d54d090f71aadddb8aecdfca.
- LOG-869 owner-approved C1 design documentation was merged by PR #4; merge commit 837fcf14a9a2ec4dc59501d0292daef4de6c71a9.
- LOG-869's narrow `FOR NO KEY UPDATE` design for the target User lock in `transfer_store_ownership` is Product Owner-approved; implementation and validation are not authorized.
- LOG-858 approved dispositions (T12, T13 direction, Handoff replay, REVIEW_REQUIRED) are in the Decision Log; none is implemented.
- LOG-855 full-manifest Shipment-first locking is implemented, merged and CI-qualified. Preserve the existing full-manifest locking and already-locked closure helper.
- LOG-856 Orders CANCELLED/SHIPPED lock-target hardening is merged and regression-qualified on its exact tested revision.
- Local PostgreSQL 18.6/PostGIS 3.6.2 catalog capture and exact Orders SQL/lock-target qualification are complete for the inspected development database/source revision.
- Do not repeat the completed catalog capture or Orders CANCELLED/SHIPPED SQL compilation absent contradictory evidence.
- The last historical successful CI runs do not establish that the current main HEAD was tested. Always record the exact tested commit and run ID.

## 6. Current task — LOG-869 C1 design approved; validation authorization pending

The Product Owner approved the narrow design: only the target User re-read in `transfer_store_ownership` changes to Django `select_for_update(no_key=True)` / PostgreSQL `FOR NO KEY UPDATE`. Preserve the `is_active=True` predicate, transaction boundary, Store/Membership lock order and Vendor uniqueness behavior. This does not authorize implementation or validation.

### Current technical disposition

- C1: runtime deadlock proven for the exact LOG-867 schedule.
- Owner-approved design: target User re-read in `transfer_store_ownership` uses Django `select_for_update(no_key=True)` (PostgreSQL `FOR NO KEY UPDATE`), preserving the `is_active=True` predicate, transaction boundary and Store/Membership lock order.
- Current-schema E0 FK/unique-index catalog capture is implemented but not executed.
- C2, C3, C4 and O1 remain open; global Store/Product writer inventory remains incomplete.
- Physical Design Freeze = NO; Implementation Authorization = NO-GO.

### Do not do

- Do not modify application code, models, migrations, SQL, database objects, tests, workflows, settings or dependencies.
- Do not execute SQL, DML, catalog queries, concurrency experiments or Django management commands.
- Do not run tests, Django checks, migration checks, GitHub Actions or Full Suite without a separate explicit owner approval for the exact scope.
- Do not change Accounts or Stores ownership boundaries or infer that LOG-843 lifecycle is implemented.
- Do not claim the approved lock mode is runtime-qualified or resolves C2/C3/C4/O1 or all schedules.
- Do not repeat LOG-855, LOG-856, WP-01/WP-01A or LOG-867 evidence collection absent contradictory evidence.

### Required next authorization

Before implementation or validation, obtain separate explicit owner authorization for (a) the existing manual current-schema E0 catalog capture and (b) the revised focused C1 regression/classifier and its execution. The design approval does not authorize either activity. The proposed regression must assert both transactions commit, no deadlock/timeout SQLSTATE occurs, captured SQL uses `FOR NO KEY UPDATE`, and final Vendor/Store/OWNER-membership invariants hold.

## 7. LOG-869 documentation deliverables — COMPLETE

The documentation-only PR #4 records the C1 diagnosis, alternatives, invariants and Product Owner-approved design. It was merged to `main` as commit `837fcf14a9a2ec4dc59501d0292daef4de6c71a9`. No application or test changes were included.

## 8. Test and CI policy

This policy is binding:

- GitHub Actions workflows are manual-dispatch only.
- No test, Django check, migration check, SQL concurrency test or CI run without explicit owner approval.
- If a later Work Package needs tests, first propose the exact smallest relevant test labels/scope and explain why; wait for approval.
- Full Suite is exceptional and requires separate explicit approval.
- Do not enable push, pull_request, schedule or other automatic test triggers.
- Record exact commit, scope, Run ID, result, test count and skipped jobs for every approved run.

## 9. Git workflow and stopping point

- Record the actual main HEAD at task start and verify it against the instructed baseline.
- Historical documentation branch: `architecture/log-869-c1-remediation-review` (PR #4 merged; closed workstream).
- Do not push directly to main. Use a focused branch and PR for future changes; do not merge without explicit owner approval.
- Keep documentation-only and implementation changes in separately reviewable scopes.
- Do not begin C1 implementation, SQL/catalog qualification, test execution or another Work Package.
- LOG-869 PR #4 is merged. Stop before any C1 implementation, SQL/catalog qualification, test execution or new Work Package until the owner explicitly authorizes the exact next scope.

## 10. Required final report format

- Baseline HEAD:
- Branch name:
- PR number and URL:
- Files changed:
- C1 diagnosis and proposed lock mode:
- Owner approval status: C1 `FOR NO KEY UPDATE` design APPROVED; implementation/validation NOT AUTHORIZED
- Catalog/test/SQL/Django/CI executed: NONE unless separately authorized and evidenced
- C2/C3/C4/O1 status:
- Physical Design Freeze: NO
- Implementation Authorization: NO-GO
- Remaining technical gates:
- Recommended next bounded stage:

**Global gate at handoff:** Physical Design Freeze = NO. Implementation Authorization = NO-GO for gated code/schema work. This handoff grants no additional authorization.


## 11. LOG-869 owner decision and next gate

The owner-approved design is limited to the target User re-read lock strength (`select_for_update(no_key=True)`). Cloud must not modify code or tests, run the E0 catalog capture, execute SQL/Django commands or dispatch CI until separate explicit approval identifies the exact activity and scope. The next handoff is to propose the smallest validation plan: current-schema FK/unique-index catalog capture and the existing two-connection C1 regression/classifier. C2/C3/C4/O1 and global Store/Product writer inventory remain open. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## 12. LOG-870 — Owner authorization received; preflight blockers

The Product Owner has now authorized the exact E0 capture limited to `stores_vendor.user_id → accounts_user.id` and the unique index on `stores_vendor.user_id`, plus focused C1 regression/classifier work preserving the LOG-867 schedule and asserting the positive post-fix contract.

Before dispatch, narrow `.github/scripts/wp02_e0_current_schema_report.sh`: its current output includes additional Store/Product/Accounts FK targets, `orders_order.user_id`, and StoreMembership indexes outside the authorized scope. Do not run the current workflow unchanged. Its baseline drift guard also compares the entire `stores` directory and therefore flags the post-baseline C1 test file `stores/test_ownership_transfer_concurrency.py` as application drift. Narrow the guard to exclude test-only files while preserving fail-closed production-source and migration checks.

C1 source inspection on main `7f7fb6c8e00f9efca3f139e77f67e004bbfb4f76` confirms the target User query still uses `select_for_update()` rather than `select_for_update(no_key=True)`. The current test/classifier remains the LOG-867 deadlock reproducer and does not assert both successful commits, the emitted `FOR NO KEY UPDATE` SQL, or final post-fix state. The focused regression/classifier authorization does not silently authorize a production code change: obtain separate explicit owner approval for the single target-User lock-mode edit before implementing it.

No E0, SQL, Django, test or CI execution occurred in this preflight. The GitHub connector available in this session has no `workflow_dispatch` action; do not substitute a rerun of the old LOG-867 execution. No code, test, script, workflow, schema or data changed. Full details: `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.

C2/C3/C4/O1 remain open; global Store/Product writer inventory incomplete; Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## 13. LOG-870 — Prepared C1 implementation and exact-scope validation

The Product Owner has now explicitly authorized the single C1 production edit. On the LOG-870 PR branch, `stores.services.transfer_store_ownership` changes only the target User re-read to `select_for_update(no_key=True)`; preserve `is_active=True`, the existing transaction boundary, Store/Membership lock order, ownership checks and Vendor `get_or_create` behavior. No other production behavior is intended to change.

The existing C1 two-connection test is now a positive regression preserving the LOG-867 schedule. It must prove the target `accounts_user` SQL includes `FOR NO KEY UPDATE`; R registration and T transfer both commit; neither transaction has an error or SQLSTATE `40P01`, `55P03`, or `57014`; exactly one Vendor exists for N; both Stores point to that Vendor; each Store has exactly one active OWNER membership for N; A's old OWNER membership on S remains but inactive; and the newly registered Store has seven weekly-hours rows. The classifier must return `C1_REMEDIATION_PASSED` only with all acceptance evidence and no PostgreSQL deadlock marker/DETAIL.

E0's report now captures only `stores_vendor.user_id → accounts_user.id` and the valid/ready/live/immediate one-column unique index on `stores_vendor(user_id)`. Its baseline guard excludes only test-only Python files and continues protecting production application files and migrations. The only production-source exception is the exact approved target-User line change in `stores/services.py`; the guard compares its changed lines against that two-line old/new pair and fails on any additional diff. The pinned disposable PostgreSQL 18/PostGIS 3.6 setup and 47-migration manifest remain.

**Execution is still pending.** No E0 or C1 workflow, SQL, Django command or test has run after these edits. The current ChatGPT GitHub connector does not expose `workflow_dispatch`; do not report the checks as passed. After PR review/merge, dispatch each manual workflow exactly once, then inspect the run's exact commit, ID, job logs and artifact. Do not run Full Suite or other CI. Update Roadmap, Implementation Status and this handoff from the actual results. Full record: `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.

C2/C3/C4/O1 remain open; global Store/Product writer inventory incomplete; Physical Design Freeze = NO; global Implementation Authorization remains NO-GO outside this bounded C1 change.
