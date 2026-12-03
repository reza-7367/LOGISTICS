# Logistics V1 — Session 02.71 Corrected LOGISTICS-Only Source and Runtime Evidence Matrix

- Date: 2026-11-28
- Sole project repository and source of truth: `reza-bagheri66/LOGISTICS`, branch `main`
- Evidence scope: files fetched directly from this repository's current `main`
- Review type: read-only source-to-policy conformance mapping
- Code changed: NO
- Tests executed: NO
- Implementation authorization: NONE

## 0. Authority correction — supersedes the earlier Session 02.71 matrix basis

This corrected edition replaces the earlier edition's external-repository source references and source-authority framing. The earlier edition must not be used as a source baseline.

1. `reza-bagheri66/LOGISTICS@main` is the only repository used for Logistics design, source inspection, evidence, decisions, implementation and Git operations.
2. The Logistics repository contains the project source and canonical architecture/audit/contract records required for this work.
3. All source findings below are based on files fetched directly from current Logistics `main`.
4. If source code and an older audit document disagree, current Logistics source is re-inspected and the discrepancy is recorded. No external repository is consulted.
5. The historical Session 02.69 packet is retained only as history; its earlier source-authority framing is superseded.

## 1. Evidence labels and limits

- **LOGISTICS-SOURCE-CONFIRMED:** directly observed in a file fetched from current `LOGISTICS@main`; current blob listed in §2.
- **LOGISTICS-SOURCE-GAP:** an approved policy capability is absent or current Logistics source behavior conflicts with it.
- **TEST-LOCATED-NOT-RUN:** test exists in current source; it was not executed in this session.
- **RUNTIME-NOT-PROVEN:** no local runtime execution or deployed-production evidence was collected.
- **OWNER-APPROVED:** policy approval recorded in Session 02.70; not implementation approval.

Absence findings are bounded to inspected repository paths. They do not prove that no external provider exists. No tests are claimed to pass.

## 2. Current Logistics source identity

These files were fetched directly from `reza-bagheri66/LOGISTICS@main` during this correction.

| Source file | Current Logistics blob SHA | Relevance |
|---|---|---|
| `orders/models.py` | `90f5543c55097bd0f0433627b7ec4b8ae1558178` | Order/VendorOrder states, transitions and stock restoration |
| `orders/services.py` | `d5b257ca19ff6eb4811d56c63bcd23828e3bcd9e` | Payment finalization and stock decrement |
| `orders/views.py` | `085b090a5c066e430bf5e042f2a9666b5bab1b3d` | VendorOrder actor access, cancellation permission and status endpoint |
| `orders/tests.py` | `1c7879a19ace29fed3dde5bcd8f42360142ee557` | Existing Store-hours and cancellation tests |
| `stores/models.py` | `da6a62d2a9ee4db2585a0e90b7ba96d16bbc2f69` | Weekly schedule, overnight intervals and manual open flag |
| `stores/services.py` | `4d3651dcc1aabe52e35763169d6c4aac62e8c825` | Store membership and owner service rules |
| `stores/permissions.py` | `4e95e44b90bcd4e166fddc036e3a6daea5e15f4d` | Active membership and actual OWNER validation |
| `stores/views.py` | `75834b215db237b2c78778589400ce0208fb4dea` | Store operations and membership routes |
| `stores/tests.py` | `f4c63629728ffc4c1b9ed00f258b9a1764edf6d0` | Store permissions/services/hours tests |
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` | User mobile and UserAddress |
| `accounts/views.py` | `00aac653f57379ffe5e7d76bdc0c531f83aca49c` | Registration/login/address flows |
| `FreshMarket/settings.py` | `18074b49b19c703474dcb6335b0920289d4b5383` | Installed apps, database and email backend |

Current source files are the active anchors. Older audit documents are historical evidence; when they differ from current code, current Logistics source wins.

## 3. Decision-by-decision conformance matrix

### OD-01 — Schedule-aware deferred preparation

**Owner status:** APPROVED — Session 02.70.

**LOGISTICS source-confirmed**
- `StoreWeeklyHours` models seven weekdays, CLOSED / OPEN_24H / REGULAR and up to two shifts.
- `Store._weekly_schedule()` accepts weekly hours only when all seven weekdays are present; otherwise it falls back to legacy opening/closing fields.
- `is_within_hours()` checks current-day and previous-day intervals, including overnight shifts.
- `Store.is_open_now` combines manual `is_open` with scheduled hours.
- `finalize_payment()` checks `store.is_open`, not `store.is_open_now`.
- `next_opening_datetime()` calculates scheduled openings, but the inspected Store model has no time-bounded manual-closure record with an explicit reopening instant.

**Gaps / risk**
- Checkout/payment do not share one demonstrated schedule-and-exception decision.
- Manual closure has no reopening instant; while manually closed, fail closed for commitment/ETA unless an explicit valid reopening fact exists.
- No immutable preparation commitment is created at order authorization.

**Tests located, not run**
- `StoreHoursTests.test_hours_and_overnight`
- `StoreHoursTests.test_no_hours_means_always_open`
- `StoreHoursTests.test_closed_store_requires_choice`
- `StoreHoursTests.test_closed_store_wait_marks_vendor_order`
- `StoreHoursTests.test_closed_store_remove_creates_no_order`

**Required runtime proof**
1. Complete schedule matrix: regular, split shifts, closed day, OPEN_24H, overnight, previous-day continuation and incomplete weekly rows/fallback.
2. Manual closure overrides scheduled opening; no commitment/ETA while reopening is unknown.
3. Checkout-to-payment schedule/closure race cannot authorize a contradictory commitment.
4. Reopening restores schedule calculation without changing earlier order snapshots.
5. Store timezone and DST boundaries are explicit and tested.

**Closure criteria:** authoritative schedule/exception policy, immutable snapshot under OD-02, supported PostgreSQL tests pass, no invented ETA.

### OD-02 — Immutable per-VendorOrder preparation snapshot

**Owner status:** APPROVED — Session 02.70.

**LOGISTICS source-confirmed:** current `VendorOrder` stores `deliver_at_opening`, status, creation time, delivery fee and distance. No preparation duration, target instant, timezone, configuration revision or immutable snapshot timestamp was found in the current model or inspected order-creation path.

**Gap:** only the deferral boolean is persisted; immutable order-time preparation commitment is absent.

**Required runtime proof**
1. Snapshot created exactly once at the approved order-authorization point for each VendorOrder.
2. Fields include preparation duration/target, deferral choice, relevant timezone and calculated instant, source configuration revision and snapshot timestamp.
3. Later Store setting changes do not rewrite an existing snapshot.
4. Retry/replay does not create a conflicting second snapshot.
5. Invalid/missing schedule or timezone data fails closed and is observable.

**Closure criteria:** Store configuration/revision owner and Orders capture point are explicit; snapshot immutability/idempotency tests pass.

### OD-03 — Explicit Orders fulfillment eligibility fact

**Owner status:** APPROVED — Session 02.70.

**LOGISTICS source-confirmed**
- VendorOrder states are pending/processing/shipped/completed/cancelled.
- Payment is represented at parent Order level.
- No fulfillment-generation identity, explicit Logistics eligibility fact or canonical Shipment identity was found in current Orders model/services/views.
- `tracking_code` is a display code derived from parent order and VendorOrder ordering, not canonical Shipment identity.
- Generic VendorOrder status changes do not prove Courier custody or customer delivery.

**Gap:** explicit authoritative, idempotent fulfillment authorization is absent.

**Required runtime proof**
1. Eligibility only after payment and every required commercial condition.
2. Duplicate/replayed fact resolves to same Shipment.
3. Conflicting immutable payload for one generation is quarantined/rejected.
4. At most one canonical Shipment per authorized VendorOrder generation.
5. Multi-store parent Order produces independently eligible Shipments; parent commercial state remains Orders-owned.
6. Cancellation/eligibility race cannot create unauthorized fulfillment.

**Closure criteria:** explicit source fact, generation identity, replay/conflict semantics and PostgreSQL race tests. No inference from paid/processing/shipped.

### OD-04 — Action-specific Store actor authority

**Owner status:** APPROVED — Session 02.70.

**LOGISTICS source-confirmed**
- Common membership lookup requires active membership.
- OWNER access is accepted only when Store Vendor ownership matches the actor.
- Cancellation endpoint separately requires MANAGER or actual OWNER.
- General VendorOrder status endpoint resolves all active membership roles; non-cancellation transitions have no separate role restriction.
- `VendorOrder.change_status()` itself does not enforce action-specific actor roles.
- Store services include owner checks and row locking for some Store-management operations; this does not establish atomic revocation semantics for VendorOrder actions.

**Gap / risk**
- Active STAFF can currently reach non-cancellation status transitions, broader than the approved policy.
- No explicit Store-owner STAFF handover delegation bound to Shipment/Courier was found.
- Authorization revalidation and membership-revocation race at the status-operation boundary are not proven.

**Required runtime proof**
1. Active actual OWNER and MANAGER can perform only approved actions.
2. Mismatched OWNER/Vendor ownership is rejected.
3. STAFF cannot authorize readiness or cancellation.
4. STAFF handover is rejected without explicit active delegation and accepted only when bound to Shipment/Courier/action.
5. Inactive membership and revoked delegation are rejected.
6. Concurrent revoke-vs-action has one deterministic winner.
7. Service/model entry points cannot bypass action authorization.

**Closure criteria:** Stores owner approves action matrix, delegation and revocation semantics; endpoint and service-layer tests pass.

### OD-05 — Cancellation and stock safety

**Owner status:** APPROVED — Session 02.70.

**LOGISTICS source-confirmed**
- `finalize_payment()` uses a transaction, locks Order/VendorOrder/Store/Product rows and decrements Product.stock.
- No separate stock-reservation lifecycle was found in inspected Orders/Stores source.
- `VendorOrder.change_status('cancelled')` restores Product.stock for a paid Order regardless of whether current state is pending, processing or shipped, provided transition is allowed.
- The method locks Order, VendorOrder and Product rows but has no Logistics handover/custody fact to distinguish pre-handover cancellation from post-pickup return.
- `orders/tests.py::StatusTests.test_cancel_after_payment_restores_stock` explicitly expects stock restoration.
- Duplicate-cancel test confirms same-state replay does not increment stock twice; this does not make post-pickup restoration safe.

**Gap:** current paid-cancellation behavior conflicts with OD-05 after physical handover.

**Required runtime proof**
1. Pre-handover cancellation restores stock only with atomic proof no handover/custody transfer occurred.
2. Concurrent handover-vs-cancellation cannot both win.
3. After pickup, cancellation never increases sellable stock.
4. Return receipt, inspection and explicit Stores/Product disposition precede stock restoration.
5. Duplicate/replayed cancellation, receipt and disposition cannot duplicate stock adjustment.
6. Missing/conflicting custody facts leave stock unavailable and route to review.
7. Replace unconditional restoration test with policy-aligned cases only after separately authorized implementation.

**Closure criteria:** custody-aware cancellation contract, race proof, auditable stock correction and PostgreSQL concurrency tests pass.

### OD-08 — Return receiving, inspection and stock disposition

**Owner status:** APPROVED — Session 02.70.

**LOGISTICS source-confirmed:** current inspected Orders/Stores source does not demonstrate a complete return transport → Store receiving → inspection → explicit disposition → stock acknowledgement workflow. Product stock remains represented on Stores.Product.

**Required runtime proof**
1. Logistics records return transport/custody evidence and does not mutate Product.stock.
2. Authorized Store actor records physical receipt tied to correct Shipment/return.
3. Inspection records condition and received quantity.
4. Stores/Product explicitly records sellable, damaged/quarantined or other approved disposition.
5. Only approved sellable disposition may increase sellable stock.
6. Receipt, inspection and disposition are idempotent under replay.
7. Partial return remains unsupported in V1; whole-Shipment return is the approved baseline.
8. Disputed quantity or broken custody lineage remains held for review.

**Closure criteria:** receiving/inspection actor authority and stock disposition ownership are explicit; custody and stock ledgers reconcile; PostgreSQL transaction/replay tests pass.

## 4. P0 evidence work packages

| Package | Decisions | Current result | Priority | Required next evidence |
|---|---|---|---|---|
| EVD-01 Schedule and commitment | OD-01/OD-02 | LOGISTICS-SOURCE-GAP | P0 | Schedule/exception semantics, immutable snapshot, boundary/race tests |
| EVD-02 Fulfillment eligibility | OD-03 | LOGISTICS-SOURCE-GAP | P0 | Explicit eligibility fact, generation identity, replay/conflict and multi-store tests |
| EVD-03 Store actor authority | OD-04 | LOGISTICS-SOURCE-GAP | P0 | Action matrix, STAFF delegation, service enforcement, revoke-race tests |
| EVD-04 Cancellation and stock | OD-05 | LOGISTICS-SOURCE-GAP / unsafe current behavior | P0 | Atomic no-handover proof, post-pickup no-restock, PostgreSQL races |
| EVD-05 Return receiving/disposition | OD-08 | LOGISTICS-SOURCE-GAP | P0 | Receipt/inspection/disposition ownership, idempotency and reconciliation |
| EVD-06 Identity/OTP owner | OD-06 | NOT IDENTIFIED | P0 | Identify actual accountable owner/capability; no assumed provider |
| EVD-07 Notification owner | OD-07 | NOT IDENTIFIED | P0 | Identify actual accountable owner/provider and delivery/retry/unknown contract |

## 5. Gates and non-claims

- All source references in this matrix are current files fetched from `reza-bagheri66/LOGISTICS@main`.
- Existing tests are located, not executed. No test pass is claimed.
- OP-01..OP-34 remain NOT EXECUTED.
- No deployed runtime, external-provider availability or owner acknowledgement is claimed.
- EVD-01..EVD-07 and all P0 packages remain OPEN.
- P1-01 Store-nominated Courier and P1-02 road routing/GPS/stale/privacy remain OPEN; Support remains DEFERRED.
- Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.
- No code, API, ORM, schema, FK, index, constraint or Migration changed or was authorized.

**Corrected Session 02.71 conclusion:** the six approved owner decisions are mapped against current Logistics source. The main source mismatches remain payment's incomplete Store-hours predicate, absent immutable preparation snapshot and explicit fulfillment eligibility, broad STAFF status-transition access, unsafe paid cancellation stock restoration after `shipped`, and absent return disposition workflow. The next stage is to identify real OD-06/OD-07 owners/providers from Logistics-held documentation/evidence only, while decomposing EVD-01..EVD-05 into executable test cases.
