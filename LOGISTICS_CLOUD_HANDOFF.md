# PinMarket Logistics — Cloud Coding Agent Handoff

**Canonical repository:** reza-bagheri66/LOGISTICS  
**Canonical branch:** main  
**Scope:** Logistics only, with read-only inspection of shared-domain source where needed to understand ownership and lock interactions.  
**Baseline before this handoff document:** 375e69e9919462801455e7fc388f61ec0642c783. At task start, record the actual current main HEAD; do not assume the baseline remains HEAD after this document is merged.

## 1. Mission

Act as the implementation engineer under the repository owner's decisions and the architecture/Work Package plan. Do not redesign approved boundaries, reopen closed decisions, infer external contracts, or claim capabilities are complete without acceptance evidence.

The active task is WP-01 only: produce a complete, read-only per-writer wait-for graph across Accounts, Orders, Stores and Logistics. Do not begin implementation or WP-02.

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

- Work only in reza-bagheri66/LOGISTICS. Do not switch to pinmarket-product/Catalog or another repository.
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

- LOG-855 full-manifest Shipment-first locking is implemented, merged and CI-qualified. Preserve the existing full-manifest locking and already-locked closure helper.
- LOG-856 Orders CANCELLED/SHIPPED lock-target hardening is merged and regression-qualified on its exact tested revision.
- Local PostgreSQL 18.6/PostGIS 3.6.2 catalog capture and exact Orders SQL/lock-target qualification are complete for the inspected development database/source revision.
- Do not repeat the completed catalog capture or Orders CANCELLED/SHIPPED SQL compilation absent contradictory evidence.
- The last historical successful CI runs do not establish that the current main HEAD was tested. Always record the exact tested commit and run ID.

## 6. WP-01 task — read-only per-writer wait-for graph

### Inspect

For every relevant writer/transaction root across Accounts, Orders, Stores and Logistics, identify:

- command/service entry point and authenticated actor;
- transaction.atomic boundary and nested transaction/savepoint behavior;
- exact rows and tables acquired in each phase;
- explicit select_for_update / FOR UPDATE scope, including joined targets and ordering;
- implicit FK KEY SHARE waits, unique/partial-unique index waits and deferred constraint checks;
- trigger-acquired locks and their row/table order;
- cross-domain source-owned reads and locking read ports;
- append-only event/audit writes and transaction commit boundaries;
- retries, leases, replay tokens and idempotency state;
- every possible wait-for edge and the writer pair that can create it.

### Mandatory WP-01 focus areas

1. Recovery: A0-U, A0-M, A0-I, complete Inbox candidate/event set, exact Orders Authorization read-port locking, and the E2/E3 phase inversion.
2. Courier reconciliation attestation: A0-U/A0-I, pre-discovery and locking of the exact revoked Inbox event/replay set, and removal of any late non-locking Inbox existence probe as an authority check.
3. Handoff: joined select_for_update lock targets, exact FOR UPDATE OF scope, assertion/Transfer lineage and phase ordering.
4. Mission creation: explicit ascending-PK order for all Shipment locks.
5. Orders/Stores interactions: preserve the LOG-856 narrow CANCELLED/SHIPPED lock targets; inspect only other relevant writers and cross-domain edges.
6. Implicit waits: FK KEY SHARE, unique-index/partial-unique waits, trigger locks and deferred commit-time constraints.
7. Accounts Membership: User→Membership A0-M lock order and lifecycle integration as an identified dependency; do not implement it in WP-01.

### Do not do

- Do not modify application code, models, migrations, SQL, database objects, tests, workflows, settings or dependencies.
- Do not execute SQL, DML, catalog queries, concurrency experiments or Django management commands.
- Do not run unit tests, Django checks, migration checks, GitHub Actions or Full Suite.
- Do not change another domain's code; inspect shared-domain source read-only only.
- Do not repeat LOG-855 or LOG-856 work.
- Do not assert a deadlock or actual wait was reproduced unless an authorized two-connection execution proves it.
- Do not treat source ordering, generated SQL, live catalog facts, executed tests and reproduced waits as interchangeable evidence.

## 7. Required WP-01 deliverables

Return a concise but complete report containing:

1. **Writer inventory:** each writer, owning domain, entry point and transaction root.
2. **Per-writer phase table:** ordered phases, rows/tables, lock modes, explicit/implicit acquisition, source owner and evidence type.
3. **Wait-for graph:** directed wait edges, cycles or potential cycles, root causes, and whether each edge is source-inferred, SQL-confirmed, catalog-confirmed or runtime-reproduced.
4. **Canonical lock order proposal:** one deterministic order, including all cross-domain and implicit lock effects; label any unqualified assumption.
5. **Open gaps:** A0-U/A0-M/A0-I, E2/E3, Handoff SQL/phase order, Mission PK ordering, FK/unique/trigger waits and the three non-Logistics unvalidated constraints.
6. **Adversarial test specification:** minimal two-connection scenarios with writers, barriers, expected block/commit/rollback, invariant and evidence capture. Specification only; do not execute.
7. **External owner dependencies:** identify exact missing source contract or owner input without inventing a substitute.
8. **Files changed:** none. State explicitly that WP-01 is read-only and no tests/CI/SQL were run.

Update only the relevant canonical documentation after producing the graph. Do not create a parallel roadmap, decision log or architecture file. If documentation changes are needed, use one focused branch/PR for WP-01 and wait for owner review.

## 8. Test and CI policy

This policy is binding:

- GitHub Actions workflows are manual-dispatch only.
- No test, Django check, migration check, SQL concurrency test or CI run without explicit owner approval.
- If a later Work Package needs tests, first propose the exact smallest relevant test labels/scope and explain why; wait for approval.
- Full Suite is exceptional and requires separate explicit approval.
- Do not enable push, pull_request, schedule or other automatic test triggers.
- Record exact commit, scope, Run ID, result, test count and skipped jobs for every approved run.

## 9. Git workflow and stopping point

- Record the actual main HEAD at task start.
- Use a dedicated branch, recommended name: cloud/wp-01-lock-graph.
- Do not push directly to main or merge your own PR.
- Keep the PR limited to WP-01 documentation/evidence.
- Do not begin WP-02, implementation, SQL qualification or another Work Package.
- After WP-01 is complete, stop and wait for the owner/architect to review the graph and authorize the next step.

## 10. Required final report format

- Baseline HEAD:
- Writers inspected:
- Confirmed source facts:
- SQL/catalog/runtime evidence available:
- Wait-for edges and cycles:
- Proposed global lock order:
- Open owner/external dependencies:
- Adversarial scenarios specified (not executed):
- Files changed:
- Tests/CI/SQL executed: NONE
- Remaining gates:
- Recommended next bounded Work Package:

**Global gate at handoff:** Physical Design Freeze = NO. Implementation Authorization = NO-GO for gated work. This handoff grants no additional authorization.
