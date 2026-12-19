# LOG-939 — PO-1: Store eligibility admission policy

- Repository: `reza-7367/LOGISTICS`
- Target branch: `main`
- Working branch: `cloud/log-938-wpc-wpd-design-completion`
- Date: 2026-12-19
- Decision status: **OWNER-APPROVED**
- Scope: Logistics admission policy only; documentation-only decision.

## 1. Decision

For Mission Planning, Logistics accepts a Store as eligible only when the Store-owned, closed typed contract returns an explicit positive result whose defined meaning is that the Store is currently eligible to serve the planned Mission.

The exact enum/code name is deliberately not invented here. The consuming Logistics contract must use the positive value defined by the authoritative Store-owned port contract. The existence and exact shape of that eligibility port remain an integration-contract prerequisite; this decision does not implement or modify Stores.

Every ordinary non-positive result is a normal, non-audited admission rejection mapped by the Logistics adapter to conflict (HTTP 409), including:
- an explicit ineligible result;
- an unknown Store;
- an absent, invalid, duplicate, out-of-scope, or otherwise non-acceptable result;
- any result that is not the contract's one explicit positive eligibility value.

Logistics must not infer eligibility by reading or combining Store internals such as `is_active`, `lifecycle_status`, membership, opening hours, or other Store-owned facts. Eligibility is a Store-owned domain fact exposed through its published contract.

## 2. Separation from readiness

Store eligibility and order readiness are independent predicates. Both must be positive for this portion of Mission admission:

`Mission admission requires StoreEligible AND ReadinessOutcome == READY`

The readiness outcomes and errors remain those defined by LOG-929. A readiness outcome other than `READY` is not made acceptable by positive Store eligibility, and positive readiness does not make an ineligible Store acceptable.

This conjunction describes only these two admission gates, not the complete Mission Planning admission policy.

## 3. Error and transaction behavior

- Ordinary typed non-positive eligibility outcomes: normal business rejection; no `MissionPlanningRecord` or `MissionPlanningEvidence` audit is written; WP-E maps the conflict to HTTP 409.
- Source unavailable, timeout/unavailability represented by the port, or an unclassified source error: abort and roll back the complete WP-D outer transaction; write no audit record/evidence; return `InfrastructureFailure` (HTTP 503 through WP-E).
- Source unavailability must never be translated into `NOT_READY`, `INELIGIBLE`, or another business outcome.
- The read remains a point-in-time observation under AR-2: read-only, non-locking, no side effects or external network/callbacks, on the caller's database connection and transaction. It does not guarantee continuing eligibility after the observation.

## 4. Operational revalidation

A positive eligibility observation is not a permanent guarantee. Existing downstream Pickup/Handover controls remain necessary and must continue to validate the applicable operational conditions at their own boundaries.

## 5. Evidence and implementation boundary

The Store contract's stable result/basis is required for a typed, explainable decision. PO-1 itself did not decide the persistence schema. That question was subsequently resolved by owner-approved LOG-941-D1: the positive eligibility observation is stored once on `MissionPlanningRecord`, not duplicated in per-Shipment `MissionPlanningEvidence`. The exact Store-owned result/basis vocabulary remains an external integration prerequisite; the approved persistence design does not authorize implementation or silently expand the schema beyond LOG-941-D1.

This is a policy decision only. It does not authorize:
- changes to Stores, Orders, Accounts, or any other external module;
- a new Store model, enum, port implementation, or migration;
- WP-C/WP-D implementation, Physical Design Freeze, or global implementation authorization;
- tests, SQL, Django commands, CI, workflows, deployment, or production operations.

## 6. Relationship to existing decisions

PO-1 resolves only the Logistics admission-policy question recorded in LOG-938 §10. It does not alter D-1..D-18, O-01..O-12, U-1..U-9, AR-1..AR-3, D-15/D-16 transaction boundaries, or the LOG-929 readiness contract. The exact Store eligibility source contract remains an external integration prerequisite; Logistics consumes it but does not own or implement it.

