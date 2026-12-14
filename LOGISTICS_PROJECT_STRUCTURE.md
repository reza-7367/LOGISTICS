> **CURRENT IMPLEMENTATION MAP — LOG-926 (2026-12-15):** The approved structure remains one Django app, `logistics`, with internal packages. Actual current source packages are `shipments/`, `missions/`, `eligibility/`, `pickup/`, `integrations/`, and `operations/`; `logistics/models.py` explicitly registers their nested models. The older target tree below is a capability map, not a requirement to create every listed package. Do not create placeholder `couriers/`, `custody/`, `tracking/`, `pricing/`, `finance/`, `returns/` or separate Django apps merely to mirror the drawing. Add an internal package only when an approved implementation slice needs it. Current status and ordered work are in `LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md`.

---

# Logistics Project Structure

**Status:** Owner-approved target structure for the bounded Logistics implementation  
**Decision:** LOG-717  
**Repository:** `reza-7367/LOGISTICS` / `main`  
**Django application boundary:** one app, `logistics`  
**Historical implementation checkpoint — LOG-857:** no new Django app or internal package was introduced; LOG-855/LOG-856 changes remain within existing Logistics and Orders modules. The current lock-graph work does not authorize a structure change.

## 1. Binding structure decision

All Logistics-owned capabilities must be implemented inside the single top-level `logistics/` Django application package. Internal capability areas such as shipments, missions, couriers, custody, tracking, pricing and finance are ordinary Python packages/modules, **not separate Django applications**.

The existing `orders/` and `stores/` applications remain separate source-owner domains. Their presence beside `logistics/` does not make them Logistics sub-applications and does not transfer their authority to Logistics.

Create a package or module only when its first implementation slice needs it. Do not pre-create empty directories or placeholder modules merely to match this target map.

## 2. Target tree

```text
LOGISTICS/
├── FreshMarket/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── logistics/                         # The only Logistics Django app
│   ├── __init__.py
│   ├── apps.py
│   ├── admin.py
│   ├── urls.py
│   ├── permissions.py
│   ├── exceptions.py
│   ├── models.py                       # Explicit model-registration facade
│   │
│   ├── common/
│   │   ├── constants.py
│   │   ├── enums.py
│   │   ├── identifiers.py
│   │   ├── idempotency.py
│   │   └── events.py
│   │
│   ├── shipments/
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── selectors.py
│   │   ├── policies.py
│   │   ├── validators.py
│   │   └── api/
│   │
│   ├── missions/
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── selectors.py
│   │   ├── state_machine.py
│   │   ├── assignment.py
│   │   └── api/
│   │
│   ├── couriers/
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── selectors.py
│   │   ├── eligibility.py
│   │   ├── availability.py
│   │   └── api/
│   │
│   ├── custody/
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── pickup.py
│   │   ├── handover.py
│   │   ├── delivery.py
│   │   └── api/
│   │
│   ├── tracking/
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── location.py
│   │   └── api/
│   │
│   ├── pricing/
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── calculation.py
│   │   └── policies.py
│   │
│   ├── finance/
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── earnings.py
│   │   ├── ledger.py
│   │   └── withdrawals.py
│   │
│   ├── returns/                       # Future Logistics return transport/exchange capability
│   ├── support/                       # Owner-approved placement; OP-31 implementation deferred
│   ├── integrations/
│   │   ├── orders/
│   │   ├── stores/
│   │   ├── identity/
│   │   ├── notifications/
│   │   └── maps/
│   │
│   ├── migrations/
│   └── tests/
│       ├── common/
│       ├── shipments/
│       ├── missions/
│       ├── couriers/
│       ├── custody/
│       ├── tracking/
│       ├── pricing/
│       ├── finance/
│       └── integration/
│
├── orders/                             # Separate source-owner Django app
├── stores/                             # Separate source-owner Django app
├── manage.py
└── requirements.txt
```

This is a target map, not a claim that every listed directory or module already exists.

**Implementation alignment note (2026-12-02):** The approved target map remains the logical package boundary. The bounded Courier pickup/custody implementation currently realizes this concern under the existing `logistics/pickup/` package, while Courier eligibility is realized under `logistics/eligibility/`. This is an implementation realization of the approved logical boundaries, not a new Django-app boundary or a superseding owner decision. Do not create a second `custody` or `eligibility` Django app solely to match the target tree.

## 3. Django model discovery rule

Django discovers models through the installed app's model-loading mechanism; it does not automatically discover arbitrary nested `models.py` files. Therefore, when domain model modules are introduced, `logistics/models.py` must explicitly import/register each model module (or the implementation must adopt an equivalently explicit, tested registry). No model module may be left undiscovered by migrations or app loading.

The initial Shipment slice must establish and test this registration convention before additional model packages proliferate.

## 4. Domain ownership and dependency rules

- `orders/` owns commercial order state and fulfillment authorization.
- `stores/` owns Store operating hours/readiness, Courier nomination and Store-side handover assertions.
- `logistics/` owns shipment orchestration, Courier missions, Courier operational state and Logistics-side physical custody evidence.
- Logistics integrations are adapters/readers of upstream facts; they must not create shadow copies that become competing authorities.
- Internal Logistics packages may depend on shared Logistics primitives and explicit integration contracts. Avoid circular imports and cross-package direct mutation of another package's aggregate.
- Provider-dependent capabilities remain behind their existing feature gates; their future packages do not block the bounded core.

## 5. Implementation order

1. Shipment aggregate and immutable source identity/snapshot/idempotency boundary.
2. Mission aggregate, lifecycle/state transitions and assignment boundary.
3. Courier operational model and eligibility needed by the bounded core.
4. Pickup/custody evidence and cross-domain handoff checks.
5. Focused integration and PostgreSQL concurrency tests.
6. Tracking, pricing and finance packages only when their own authorized implementation slices begin.

## 6. Non-goals

This structure decision does not approve Production deployment configuration, external provider selection, GPS/live tracking, OTP, notification delivery, Store-nominated Courier admission, automated payouts, or a global Contract/Physical Design Freeze. Support placement inside Logistics is owner-approved, but OP-31 Support workflow implementation remains deferred. Road navigation is delegated to external map applications; no custom road-routing engine is approved. These implementation/launch matters remain separately gated.

It also does not authorize creating all target directories immediately. Only the packages required by the active implementation slice should be added.


## 7. First implemented package slice — LOG-718

The first package created from the target map is `logistics/shipments/`. Its `Shipment` model is explicitly imported by `logistics/models.py`; migration checks must prove Django sees it. The package contains only the Shipment model and source resolver needed by this slice. Other target packages remain uncreated until their own implementation slices begin.


## 8. First Mission package slice — LOG-719

The `logistics/missions/` package contains Mission identity, immutable manifest revision/items and transactional planning service. Models are explicitly registered through `logistics/models.py`. Courier offers and Assignment are deferred until eligibility, offer identity and concurrent acceptance are implemented and tested together.


## 10. Courier eligibility, Mission Offer and Assignment — LOG-720

- `logistics/eligibility/` defines a fail-closed source port and validates source-backed, current eligibility evidence for the exact Courier, Mission, sealed manifest and every Shipment.
- `logistics/missions/dispatch_models.py` stores immutable Mission offers and accepted whole-manifest Assignments.
- `logistics/missions/dispatch.py` issues an offer only after the injected eligibility provider passes every required predicate; it atomically accepts one offer under a Mission row lock.
- The default provider is deliberately unconfigured and rejects dispatch. No Accounts/Identity, admission, vehicle, Store nomination or notification source is fabricated.
- Acceptance is not Pickup or Custody. No reassignment, route planning, Stops or physical handover is implemented.


## LOG-784 — Recipient capability placement (2026-12-02)

LOG-784 does not change the approved one-app modular-monolith boundary (LOG-667/LOG-670). Recipient authorization evaluation, Shipment-scoped DeliveryChallenge purpose enforcement and final DeliveryProof remain capabilities inside the existing Logistics Django app; they do not justify a new Django app or a parallel Identity/Notification implementation.

Orders remains owner of immutable Recipient/contact/destination snapshots and commercial VendorOrder status. Accounts/Identity remains owner of account identity and any verified-phone/OTP capability it actually provides. A shared Notification owner/provider, once identified, remains owner of channel delivery/receipts/retry. Logistics consumes these source-owned capabilities through explicit contracts and owns only its Shipment-scoped authorization/proof semantics.

This is a package-boundary clarification only. No package, module, model, endpoint, migration or code was added; physical design and implementation remain gated.


## LOG-785 — Source-owner boundary qualification (2026-12-02)

The current repository confirms an existing accounts Django app for password/mobile account identity, but no verified-phone/OTP capability. No notifications app or provider is present; the configured email backend is console-only. This does not authorize a new sender or a duplicate identity subsystem inside Logistics. The approved one-app logistics boundary remains unchanged. Logistics may own Shipment-scoped authorization and final DeliveryProof semantics; it must consume only verified claims and notification transport contracts actually exposed by their source owners. D-ID/D-NOT remain NOT_PREPARED until external owners and approved routes are evidenced. No app/package/code was added.

## LOG-786 — Notification package boundary

Do not add a provider SDK or SMS sender to the existing Logistics Django app. The shared Notification capability is a PinMarket-wide owner boundary; its eventual deployment/package placement must be decided in the integrated PinMarket architecture. Logistics consumes an internal contract and owns only its Shipment-specific challenge/proof policy. No new app or package was created in this stage.

## LOG-787 — Notification and Mock Provider package placement boundary

The shared Notification capability is PinMarket-wide and must not be added as a vendor-specific sender inside the existing `logistics` Django app. Its final package/deployment placement is an integrated PinMarket architecture decision. Logistics may consume a narrow internal contract from that capability.

A deterministic in-process Mock Provider is a test double only. It belongs with the eventual contract/adapter test suite, not as a production service or an always-enabled runtime backend. It must have no network transport and must not be used as an outage fallback. No package, directory, dependency, module or runtime configuration was created in LOG-787.

## LOG-788 — Security implementation boundary (design only)

When implementation is authorized, challenge generation/verification and Shipment-scoped proof enforcement remain in the existing Logistics domain; shared Notification remains a PinMarket-wide capability outside the Logistics vendor adapter boundary. Secret material belongs in deployment secret storage, never source control or committed settings. Rate-limit and challenge logic must not be duplicated in the SMS provider adapter.

No package, dependency, secret, settings value, model, migration or code was added in LOG-788. The numeric policy is proposed and requires owner approval before implementation.

## LOG-789 — DelegateGrant package-boundary confirmation

LOG-789 adds no Django app, package, service, sender or runtime component. DelegateGrant remains a logical Logistics-owned Shipment authorization/proof concern within the existing logistics app boundary. Orders remains authoritative for Recipient snapshots/amendments; Accounts/Identity owns only verified identity/phone claims it can prove; shared PinMarket Notification owns transport and provider receipts. The integrated Notification deployment location and authoritative Identity/Orders contracts remain open. No physical model or implementation is authorized.

## LOG-790 — Recipient amendment boundary

No new package, Django app, model, endpoint, event handler or runtime component is introduced by LOG-790. Orders remains the source owner of Recipient amendments/versioning; Logistics consumes an approved versioned authority fact and invalidates only its Shipment-scoped grants/challenges/proof eligibility. Cross-domain event/query adapter placement is deferred until the integrated PinMarket architecture and source contracts are approved. No physical implementation is authorized.

## LOG-791 — Project structure impact

No new Django app, package, model, endpoint, worker or event consumer is introduced. Current Product/Orders source has no Recipient Amendment command/event for Logistics to integrate. Keep future source adapter placement deferred until Orders owner approves the amendment contract and the integrated PinMarket boundary is agreed. No Logistics implementation is authorized.


## LOG-792 — No package-boundary change

Recipient Amendment remains a cross-domain source-owned fact consumed by the existing Logistics domain. LOG-792 adds no Django app, package, worker, sender, endpoint or adapter. Logistics continues to own only Shipment-scoped authorization/challenge/proof effects. Any future implementation must remain inside the approved modular-monolith boundary unless a separately approved architecture decision changes it.


## LOG-793 — no project-structure change

The owner-approved list of amendment request initiators introduces no new app, package, model, service, endpoint, worker or adapter. Request authorization/commit remains owned by the authoritative order/fulfillment source; Logistics consumes only its committed fact within the existing domain boundary. RA-02..RA-09 and source-contract details remain open. No implementation is authorized.


## LOG-794 — no project-structure change

The owner-approved amendment field set adds no app, package, model, service or runtime component. Field-specific validation and destination serviceability are logical requirements to be assigned within the existing approved domain boundaries after lifecycle and source contracts are resolved. No physical schema or implementation is authorized; RA-03..RA-09 remain open.


## LOG-795 — no project-structure change

The owner-approved lifecycle cutoff introduces no new app, package, model, service, endpoint, worker or adapter by itself. The pre-handover amendment path, in-flight Mission/Assignment re-qualification and separately controlled post-handover Operations exception remain logical responsibilities within existing domain boundaries. No physical schema or implementation is authorized; RA-04..RA-09 remain open.

## LOG-796 — no project-structure change

Deferring a separate new-Recipient consent workflow from V1 introduces no app, package, model, service, endpoint, worker, adapter or challenge component. Existing requester authorization, source-owned amendment validation/commit and FINAL_DELIVERY controls remain within their current domain boundaries. No physical schema or implementation is authorized; RA-05..RA-09 remain open.


## LOG-797 — no project-structure change

The Shipment-scoped Recipient Amendment default introduces no new app, package, model, service, endpoint, worker or adapter. Existing domain boundaries remain unchanged; the authoritative source identifies exact affected Shipment scope, and Logistics applies effects only within that scope. No physical schema or implementation is authorized; RA-06..RA-09 remain open.


## LOG-798 — no project-structure change

The RA-06 policy introduces no new Django app, package, model, service, endpoint, worker, adapter or runtime component. Re-qualification remains within existing Mission/Assignment operational boundaries; post-handover exception authority remains within the existing Logistics Operations boundary, and physical Custody remains explicit. Audit evidence remains within existing domain boundaries. No physical schema or implementation is authorized; RA-07..RA-09 remain open.


## LOG-799 — no project-structure change

The RA-07 audit policy introduces no new Django app, package, model, service, endpoint, worker or adapter. At this stage it defines logical audit content, append-only history and data-minimization requirements only. Physical audit storage, retention/deletion mechanism and access-control placement remain deferred to later approved design. No physical schema or implementation is authorized; RA-08..RA-09 remain open.



## LOG-800 — no project-structure change

The seven owner-approved RA-08 event guarantees introduce no new app, package, model, service, endpoint, worker, broker adapter or runtime component. They remain logical acceptance requirements. Their eventual allocation across the authoritative source boundary and Logistics consumer boundary must be decided during source/consumer contract and physical-design work. No physical schema or implementation is authorized; RA-09 remains open.



## LOG-801 — no project-structure change

The RA-09 policy introduces no new Django app, package, model, service, endpoint, worker or adapter. Correction Records and Dispute Cases are logical concepts only; their eventual physical allocation remains subject to later approved design. Existing Orders/Stores source ownership and Logistics Operations boundaries remain unchanged. No schema or implementation is authorized. RA-01..RA-09 are closed for V1; Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.



## LOG-802 — no project-structure change

The Recipient Amendment cross-decision reconciliation introduces no new Django app, package, model, service, endpoint, worker, broker adapter or runtime component. The four LOG-802 blockers are source/consumer policy and contract requirements, not grounds to create parallel ownership or duplicate Orders data in Logistics. Orders remains authoritative for committed Recipient amendments; Logistics remains responsible for Shipment-scoped operational effects and DeliveryProof controls. No schema or implementation is authorized.



## LOG-803 — no project-structure change

The proposed separation between Parent Order checkout intent and per-Shipment Recipient authority does not justify a new Logistics app, package or duplicate authority service. Orders/fulfillment remains the authoritative source; Logistics consumes the mapped source scope/version. Stable identifiers and physical mapping are deferred to source/consumer contract design. No package, model, endpoint, worker, broker or runtime component is added or authorized.


## LOG-804 — no project-structure change (2026-12-03)

The V1 Recipient Amendment scope reduction creates no Django app, package, model, service, endpoint, worker, event consumer or adapter. Do not pre-create Recipient Amendment, Correction Record, Dispute Case or dedicated authority-version packages for V1. Orders remains the source owner; Logistics consumes only the authoritative delivery instruction through an approved existing/future narrow integration path. The advanced LOG-802/LOG-803 contract work is deferred. No physical implementation or package change is authorized.


## LOG-805 — no project-structure change (2026-12-03)

This proposal introduces no Django app, package, model, service, endpoint, worker or adapter. It recommends deferring any dedicated OP-18 manual override package/record/handler beyond V1. Existing handoff models and services remain the current implementation boundary; Operations review/escalation does not mutate Custody. This is not an owner-approved policy change and authorizes no implementation.


## LOG-806 — no structural change (2026-12-03)

The OP-14 regression adds no app, package, model, service or endpoint. It extends the existing `logistics/tests/test_courier_custody_handoff.py` suite to verify that Assignment B does not take Custody from Courier A and cannot initiate a further handoff until it becomes the recognized holder. DeliveryProof remains a separately authorized future capability; no DeliveryProof package or schema was added.


## LOG-807 — no structural change (2026-12-03)

The REVIEW_REQUIRED regression extends the existing `logistics/tests/test_courier_custody_handoff.py` suite only. No app, package, model, service, migration or endpoint was added. The normal handoff service remains within the existing Logistics app; OP-18 manual Operations reconciliation remains a separately gated future implementation.

## LOG-808 — no project-structure change (2026-12-03)

LOG-808 adds one focused test to the existing `logistics/tests/test_courier_custody_handoff.py` concurrency class. No app, package, model, service, endpoint, worker, migration or provider adapter was added. The runtime structure and Logistics modular-monolith boundary remain unchanged. Test commit `3b461280f6beaf316e4aa9bc6a830e0956756c17`; execution/CI pending.

## LOG-809 — test-only helper addition (2026-12-03)

Added a helper method inside the existing `CourierCustodyHandoffConcurrencyTests` class in `logistics/tests/test_courier_custody_handoff.py`. No package, app, model, service, endpoint, worker, migration or provider adapter was added. Commit `42a5df7aad941688b2db0a697bcf1f80768feaf9`; CI rerun pending.


## LOG-810 — Completed Custody assertion idempotency replay (2026-12-03)

A bounded service/test audit found that an exact retry of the receiving Courier's already-committed RECEIPT assertion was rejected after the matching RELEASE had completed the handoff. The service checked the handoff's PENDING state before looking up the assertion idempotency key, so a legitimate retry could not retrieve its immutable result.

Correction committed:
- Resolve an exact existing assertion idempotency key after authenticating the active actor and validating the handoff role, but before enforcing PENDING for a *new* assertion.
- New assertions remain accepted only while the handoff is PENDING; conflicting key reuse remains rejected.
- Added `test_completed_handoff_allows_exact_replay_of_committed_receipt_assertion`, proving the exact prior assertion and Transfer are returned, with no duplicate evidence or second Transfer.
- Service commit: `17e627b28d5e262e1e35952ced4b07bb77cd651d`; regression-test commit: `768990e71160632abf5d0ba7744b7bf3abdc0a0d`.

Verification status at documentation update: the prior Orders/Shipment focused workflow #167 passed all 163 tests on the preceding commit, including LOG-806/LOG-808 regressions. The new-code workflows are pending: Logistics Validation #96 (`46983833868`) and Orders Logistics Focused Validation #168 (`46983833793`). No test result is claimed for LOG-810 until those runs complete. The older Logistics Validation #95 (`46982564108`) was still in progress at last poll. No local test, Full Suite, Docker, schema, migration, API, or policy change was made.

Next bounded audit: verify retry behavior after a failed/rolled-back assertion attempt and confirm that conflicting idempotency-key reuse cannot leave partial state. Keep broader lock-timeout/deadlock stress and soak evidence explicitly open; do not infer it from the existing bounded concurrency tests.


### LOG-810 CI verification addendum (2026-12-03)

The two CI workflows for the LOG-810 code/test commits completed successfully:
- Orders Logistics Focused Validation #168, run `46983833793`: **164 tests, OK** (job `143832012424`).
- Logistics Validation #96, run `46983833868`: **110 tests, OK** (job `143832134026`).

The exact-replay-after-completion regression and the updated Custody handoff focused suites therefore have successful CI evidence on the LOG-810 revision. This is focused CI evidence, not Full Suite, global V1 acceptance or Production readiness. Next work remains the bounded rollback/retry and partial-state audit recorded in LOG-810.


## LOG-811 — Custody transfer rollback and exact retry regression (2026-12-03)

**SOURCE AUDIT COMPLETE / REGRESSION ADDED / CI PENDING.**

A bounded transaction audit examined the assertion service's outer atomic boundary. The critical partial-state scenario is a failure after the CourierCustodyTransfer INSERT but before the handoff is persisted as COMPLETED. Added test_transfer_completion_failure_rolls_back_receipt_and_allows_exact_retry in logistics/tests/test_courier_custody_handoff.py.

The regression injects a database failure at the handoff completion save, then verifies that the transaction leaves:
- the handoff PENDING;
- the previously committed RELEASE assertion intact;
- no RECEIPT assertion from the failed transaction;
- no CourierCustodyTransfer row;
- the releasing Courier still canonical Custody holder.

It then retries the exact same RECEIPT idempotency key and verifies one committed RECEIPT, one Transfer, COMPLETED status and the receiving Courier as holder. This tests transaction rollback and retryability without changing application service behavior, schema, migration, API or policy.

Test commit: 6043ee8f66e8382219df8f017ef84a43f63c47d3. Focused CI completed successfully: Logistics Validation #98 (111 tests) and Orders Logistics Focused Validation #170 (165 tests), both on the exact LOG-811 commit; see the CI verification addendum. No local test, Full Suite, Docker or production runtime test is claimed. Conflicting idempotency-key reuse remains covered by the existing regression; broader lock-timeout/deadlock stress and soak evidence remain open. OP-14 and OP-15..OP-19 remain PARTIAL/OPEN; this regression does not qualify OP-18 manual Operations reconciliation.


## LOG-812 — OP-14 / final-delivery completion guard source audit (2026-12-03)

**SOURCE AUDIT COMPLETE / DELIVERYPROOF IMPLEMENTATION BLOCKED BY IDENTITY-OTP SOURCE QUALIFICATION / NO CODE CHANGE.**

Re-inspected the current Orders and Logistics source after LOG-811. Findings:
- `VendorOrder.change_status("shipped")` in `orders/models.py` requires an ACTIVE authorization for the exact VendorOrder generation and `_has_confirmed_logistics_custody(...)`, which binds Store handover, PickupAttempt, CourierReceipt and ShipmentCustody.
- The `shipped → completed` transition has no corresponding Logistics DeliveryProof lookup, no exact Shipment proof binding and no Recipient/delegate authorization check.
- Existing `orders/tests.py` scenarios explicitly complete a shipped VendorOrder after Store handover/Custody alone (including `test_multi_store_completion_is_isolated_to_completed_vendor_order` and the status lifecycle tests). These tests prove the current gap; they are not valid evidence of final-delivery acceptance under LOG-784.
- Current tree still has no DeliveryProof model, service, API or delivery-specific test. A valid final proof must be Logistics-owned, exact-Shipment-scoped, attributable to the authenticated physical Courier who is the recognized CurrentCustody holder, and bound to the authorized Recipient or a separately authorized delegate. OTP, GPS, Mission completion, Assignment closure, notification submission or Store handover alone cannot substitute.
- LOG-785 source qualification found no verified-phone/OTP capability in the inspected Accounts source and no Notification app/provider in this repository. This is repository-scoped evidence only; it does not prove that no external provider exists.

**Disposition:** OP-14 remains PARTIAL/OPEN; OP-20..OP-24 and OP-35 remain OPEN. Do not create a placeholder DeliveryProof or fake OTP/provider. Next safe prerequisite is authoritative Identity/OTP and Notification source/owner/contract qualification, followed by a bounded Shipment-scoped DeliveryProof + Orders completion-guard implementation and focused PostgreSQL tests. No code, schema, migration, API, policy or CI was changed by LOG-812. LOG-811 CI status remains separately tracked; Orders/Shipment #170 passed, Logistics #98 was still running at this audit checkpoint.


### LOG-811 CI verification addendum (2026-12-03)

Both focused workflows for commit 6043ee8f66e8382219df8f017ef84a43f63c47d3 completed successfully:
- Logistics Validation #98, run 46985130884: **111 tests, OK** (job 143836643587). The new rollback-after-Transfer-insert and exact-retry regression passed.
- Orders Logistics Focused Validation #170, run 46985131011: **165 tests, OK** (job 143836644227). The same regression passed in the integrated focused suite.

Django configuration and migration consistency checks also passed in both workflows. This is focused PostgreSQL CI evidence on the exact LOG-811 commit, not Full Suite, global V1 acceptance or Production readiness. Logged PostgreSQL ERROR lines correspond to deliberate negative trigger/uniqueness assertions; both Python test summaries completed successfully.


## LOG-813 — OP-18 Operations reconciliation authority/source audit (2026-12-03)

**SOURCE AUDIT COMPLETE / MANUAL CUSTODY RECONCILIATION NOT IMPLEMENTED / NO CODE CHANGE.**

Reviewed logistics/operations/models.py, logistics/operations/services.py, logistics/tests/test_operations_authorization.py, and the current Custody handoff models/services.
- Existing Operations roles are LOGISTICS_ADMIN, DISPATCH_OPERATOR, DISPATCH_SUPERVISOR and LOGISTICS_AUDITOR. The permission map exposes dispatch.manage, assignment.close and audit.read only; there is no custody.reconcile permission or dedicated one-sided handoff authority.
- Existing LogisticsOperationsRecoveryAudit is OneToOne-bound to an Orders fulfillment inbox event and records assignment/mission/shipment/pickup references. It is not a Custody-handoff reconciliation record and cannot safely be repurposed to adjudicate a REVIEW_REQUIRED Courier-to-Courier handoff.
- Current handoff services deliberately reject new assertions once a handoff is REVIEW_REQUIRED; the previous recognized holder remains canonical. No Operations service changes that state or creates an alternate Custody transfer.
- Existing role tests prove the current dispatch/assignment/audit permission boundaries only. They do not establish authority, independent evidence admissibility, maker-checker separation or immutable manual Custody-resolution lineage.

**Disposition:** OP-18 remains POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED. LOG-805 remains proposal-only and does not supersede the owner-approved policy. Do not add a generic override, reuse the Orders inbox audit record, or let Logistics Admin/Dispatch Supervisor implicitly acquire Custody authority. Next design slice must define a dedicated permission/authority source, independent supporting-evidence classes, conflict/unknown adjudication, separation-of-duties (including who may request vs approve/execute), immutable resolution lineage linked to the exact Shipment and handoff, and database integrity compatibility before implementation. No code, schema, migration, API, policy or CI changed by LOG-813.


## LOG-814 — OP-18 manual Custody reconciliation technical design (2026-12-03)

**RECOMMENDED TECHNICAL DESIGN / NOT YET IMPLEMENTED / NO POLICY SUPERSESSION.**

This design translates the owner-approved OP-18 policy into a bounded implementation proposal. It does not approve new operational powers, change the evidence policy, or authorize code/schema/API/migration work by itself. LOG-805 remains proposal-only and does not supersede the owner-approved OP-18 policy.

### A. Authority and separation of duties
- Add two narrowly scoped Logistics Operations memberships/permissions: `CUSTODY_CASE_OPERATOR` (open a case and submit evidence) and `CUSTODY_RESOLVER` (independently adjudicate and execute a resolution). Neither role inherits dispatch, assignment-close, or broad administrator powers.
- The requester/evidence submitter and resolver must be different authenticated active Accounts principals. The resolver must hold the dedicated active resolver membership at decision time. Platform superuser membership administration remains the existing bootstrap path; superuser status alone must not grant case-resolution authority.
- `LOGISTICS_AUDITOR` remains read-only. Every view/action is attributable to the authenticated principal. No self-approval, no role inferred from display name, and no authority inferred from a Dispatch/Admin label.
- V1 minimum is two-person control: one case operator and one distinct resolver. A third independent auditor is read-only, not a mandatory third approval hop.

### B. Case and evidence model
- One `CustodyReconciliationCase` per exact `CourierCustodyHandoff`, unique by handoff; case creation is allowed only for `REVIEW_REQUIRED` handoffs.
- Evidence is a separate append-only `CustodyReconciliationEvidence` collection bound to the same case, Shipment and handoff. Each item records evidence class, originating source/observer, captured/observed time, submitted time, submitting principal, immutable external reference, content digest, and provenance/verification notes. Evidence content storage/retention must use an approved shared file/evidence owner; until that contract exists, do not invent a Logistics file store or accept an unverified URL as evidence.
- Proposed admissibility classes: (1) direct physical inspection by a separately authorized and attributable field verifier; (2) independently authenticated witness attestation from a non-involved person with first-hand observation; (3) source-authenticated tamper-evident scan/record only if its issuing system and integrity contract are verified. Courier statements, GPS/location traces, Mission/Assignment status, timestamps, timeout/SLA, Store handover and notifications may be context/corroboration only; none alone proves Courier-to-Courier physical Custody.
- Minimum evidence threshold proposed for V1: either one verified direct physical inspection by an independent authorized verifier, or two independently sourced first-hand witness/physical records, with no unresolved material contradiction. The requester and resolver cannot be the sole originators of the underlying evidence. If provenance, identity, time, Shipment association or actual physical holder is uncertain, the case remains unresolved.
- Store evidence and Courier assertions from the original failed handoff remain immutable source facts; Operations does not edit, delete, overwrite or relabel them.

### C. Decision and execution
- Resolver may decide only: `RETAIN_PREVIOUS_HOLDER`, `TRANSFER_TO_NAMED_RECEIVER`, or `UNRESOLVED`. No arbitrary third-party Courier assignment is allowed through this path.
- `TRANSFER_TO_NAMED_RECEIVER` requires the exact named receiver still to have an active, eligible Assignment whose sealed manifest contains this Shipment. The current predecessor Custody lineage and handoff identity must still match the case snapshot.
- `UNRESOLVED` preserves the prior canonical holder, keeps onward Custody-dependent actions blocked and leaves an auditable escalation.
- Approval is a single atomic command: lock Shipment, case, handoff and current Custody lineage; revalidate authority, distinct actors, evidence manifest/digests, status and predecessor; append the resolution/lineage event; then close the case and mark the handoff `RESOLVED_BY_OPERATIONS`. Any stale lineage, conflict, missing authority or write failure rolls back the entire operation.
- Resolution record is append-only and contains exact Shipment/handoff, prior and resulting holder, predecessor lineage version, outcome, reason, evidence manifest digest/references, requester, resolver, authority snapshot, decision time and unique idempotency key. No update/delete or silent second resolution.

### D. Required Custody lineage refactor (critical dependency)
The current canonical lineage is a chain of `CourierCustodyTransfer` rows whose predecessor is another transfer; normal transfer creation requires both independent RELEASE and RECEIPT assertions, and PostgreSQL guards intentionally reject transfers from `REVIEW_REQUIRED`. An Operations resolution must not bypass or weaken those guards.

Therefore, do **not** create a fake RELEASE/RECEIPT pair and do not insert an ordinary `CourierCustodyTransfer` without bilateral evidence. Before enabling manual resolution, introduce a single append-only Shipment-scoped Custody lineage-event chain (genesis remains the initial `ShipmentCustody`; subsequent events are either a bilateral Courier handoff or an approved Operations reconciliation). Both normal transfer detail and Operations resolution detail must reference one event; every event has one exact predecessor, a per-Shipment sequence and unique sequence constraint. Backfill existing transfer history deterministically, then update current-holder lookup and next-handoff predecessor checks to use the unified event chain. The Operations event type must require a linked immutable approved resolution record; ordinary handoff event type must continue requiring bilateral assertions. Preserve historical transfer rows and all existing PostgreSQL guard semantics during migration.

### E. Required acceptance tests and rollout
- Unauthorized/inactive/missing membership, platform superuser without resolver membership, requester=resolver, resolver self-submission, auditor write attempt and role changes between request and approval all fail closed.
- Missing, weak, unverified, duplicated, cross-Shipment, altered or materially conflicting evidence cannot resolve the case.
- Only the two allowed holder outcomes can change canonical Custody; unresolved and third-party-holder scenarios preserve the prior holder.
- Stale predecessor, concurrent resolution attempts, repeated idempotency key, duplicate case/resolution, and failure between lineage-event insert and handoff/case closure are atomic and replay-safe.
- Raw-SQL PostgreSQL tests must prove append-only evidence/decision/event rows, exact Shipment/predecessor links, one event per sequence, no ordinary Transfer from REVIEW_REQUIRED, and no Operations event without an approved resolution record. Application authorization remains at the trusted service boundary; database triggers do not authenticate the caller.
- Rollout remains disabled until the lineage migration, focused PostgreSQL CI, source/retention contract for evidence, and an operational runbook are all accepted. No feature flag or endpoint is presumed to exist today.

**Open design gate before implementation:** confirm the authoritative owner for evidence content storage/retention and the acceptable source types for field-inspection/witness evidence. The proposed threshold above is a recommendation for review, not a claim that an external evidence provider or file service exists. OP-18 remains POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED. OP-15..OP-19 remain PARTIAL/OPEN. No code, schema, migration, API, test or CI changed by LOG-814.


### LOG-814 source qualification addendum — shared MediaAssets boundary (2026-12-03)

A follow-up repository tree/source audit found a shared `media_assets` Django app with `MediaAsset`, `MediaDerivative`, `MediaAssetAuditEvent`, private filesystem storage, SHA-256 integrity metadata and append-only asset metadata/audit behavior. This refines, but does not close, the evidence-storage dependency:
- The current ingestion pipeline is explicitly image-only (JPEG/PNG/WebP), image-normalizing, quarantine/rights-review oriented, and its usage scopes are CATALOG/STORE/BOTH. It is not a generic document, video, witness-statement or operational-evidence service.
- The current app does not define Custody case/evidence ownership, field-verifier identity, evidence admissibility, operational access/retention/legal hold, or a Logistics-to-MediaAssets usage contract. Its catalog rights approval workflow is not equivalent to adjudicating physical Custody.
- Therefore, do not attach a Logistics evidence record to a Catalog media usage or treat any existing MediaAsset as automatically admissible Custody evidence. A still-photo reuse/extension may be evaluated later only after its owner approves operational usage, private retrieval/access control, retention and case-bound provenance; non-image evidence requires a separately qualified capability.
- The repository contains a reusable private image-storage foundation, but no currently qualified general-purpose operational evidence store. No source code, schema, migration, API, test or CI changed in this addendum.

The LOG-814 open gate is now precise: identify the authoritative owner and contract for operational evidence, and decide whether the existing image-only MediaAssets capability is to be extended for a restricted photo subset or whether a separate evidence service is required. The proposed OP-18 workflow remains a design recommendation, not implementation authorization.

## LOG-815 — جایگاه MediaAssets در ساختار ماژولار (2026-12-03)

- `media_assets` یک قابلیت مشترک پلتفرم برای نگهداری خصوصی فایل و integrity است؛ قابلیت Evidence عملیاتی باید در همین app ولی در مدل/service جدا از pipeline فعلی Catalog/Store قرار گیرد.
- `logistics` مصرف‌کنندهٔ این قابلیت است و مالکیت پرونده، Evidence، authorization، admissibility، adjudication و Custody lineage را حفظ می‌کند.
- `media_assets` نباید به `logistics` import/FK وابسته شود. جهت وابستگی فقط از Logistics به port عمومی MediaAssets است.
- این تصمیم ساختار یک-app Modular Monolith برای دامنه Logistics را تغییر نمی‌دهد و app جدیدی برای Custody Evidence ایجاد نمی‌کند.
- Catalog و Store نباید از مفهوم Custody case یا permissionهای Operations آگاه شوند. asset عملیاتی در scope و usage آن‌ها قرار نمی‌گیرد.
- V1 فقط عکس ثابت است؛ اسناد و متن witness در Logistics به‌صورت ساختاریافته یا source reference باقی می‌مانند.

این تغییر ساختاری فعلاً مستنداتی است؛ مدل، Migration یا service هنوز ایجاد نشده است.



## LOG-842 — Future security boundary placement (proposal only)

Current source contains `logistics/operations/`, `logistics/pickup/`, `logistics/missions/` and `accounts/`. It does **not** contain a Logistics signed-command verifier, key registry, replay ledger or OP-18 Case/Evidence/Resolution/Retention models.

Logical future ownership (names/paths not frozen):
- Accounts owns authenticated User identity and security-field lifecycle.
- Logistics Operations owns operational Membership and permission mapping.
- A Logistics-owned security capability may contain the PMLOGSGN envelope parser/verifier adapter, closed command registry, key/replay/outcome contracts and DB entrypoint integration.
- Custody/OP-18 domain services own Handoff, Case, Evidence, Resolution and retention commands.
- MediaAssets owns private bytes and asset lifecycle; Logistics owns only opaque references, digests, provenance and domain attachment/retention records.

Do not add files/directories based on this proposal. The eight OP-18 commands do not absorb Mission/Offer/Assignment lifecycle writers; those require separately documented narrow capabilities. No code/schema/SQL or structure change is authorized.


## LOG-856 — Current implementation boundary (2026-12-03)

No new Django app or package was introduced by LOG-855/LOG-856. The merged work remains within existing Logistics and Orders modules: the canonical full-manifest lock scope is in Logistics; Orders owns the two status-proof lock-target corrections. PR #3 is merged at `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`. OP-18 remains a design/policy-approved but not implementation-qualified capability; do not infer its future packages, models or services from this structure document. Current evidence and remaining gates: `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`.


## LOG-857 — Current package boundary confirmation (2026-12-03)

The LOG-857 read-only lock-graph reconciliation introduces no new Django app, package, model, migration or ownership boundary. Keep the approved single-app Logistics Modular Monolith. The current work remains source-level qualification only; Physical Design Freeze = NO and Implementation Authorization = NO-GO for gated work.


## Owner-approved capability map and current package conformance — 2026-12-03

The following logical capability areas all remain inside the single Logistics Django app. This table prevents duplicate packages and distinguishes the approved target from what currently exists.

| Logical capability | Current package/file realization | Status / rule |
|---|---|---|
| Dispatch & Assignment | missions/, missions/dispatch.py, missions/dispatch_models.py, dispatch_views.py | Existing core; do not create a parallel dispatch or assignment app. |
| Routing & Planning | Mission planning in missions/; Geo primitives in geo/ | Planning remains Logistics-owned. Navigation uses external map apps; no custom road-routing engine. |
| Pickup & Delivery | pickup/ and pickup/handoff_models.py, pickup/handoff_services.py | Pickup, receipt, custody and bilateral handoff exist; final DeliveryProof remains open. |
| Fleet & Courier | eligibility/ | Eligibility port/validator only; provider is unconfigured. No complete Courier profile, vehicle, availability or capacity subsystem yet. |
| Courier Earnings | Not implemented | Future Logistics-owned capability; separate from Store/wholesaler Accounting. |
| Returns & Exchanges | No Logistics package; Stores has StoreReturnReceipt and StoreReturnInspection | Logistics return transport/Custody is open; Stores retains receiving/inspection and stock effects. |
| Delivery Tracking | Not implemented | No GPS ingestion or live tracking. |
| Operations & SLA | operations/ and integrations/recovery.py | Membership, permissions and fulfillment recovery audit exist; full SLA and OP-18 manual Custody reconciliation are not implemented. |
| Support | Not implemented | Owner-approved placement is within Logistics; OP-31 workflow remains deferred. Create no empty package until an authorized slice begins. |
| Delivery pricing | Not implemented in Logistics | Logistics owns target fee calculation/quote; current Stores/Orders implementation is a documented gap. |

Existing package names are deliberate implementation realizations. Do not rename or split them simply to mirror the logical capability names. Add a new internal package only when its first authorized implementation slice requires it. Notifications remain a PinMarket-wide shared capability and must not become a Logistics-local sender.
