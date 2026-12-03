# Logistics V1 — Session 02.68 Source Evidence Findings

- Date: 2026-11-28
- Repository reviewed: `reza-bagheri66/LOGISTICS`, branch `main`
- Review type: bounded read-only source inspection
- Scope: P0-01..P0-06 and related P1 source indicators
- Code changes: NONE
- Tests executed: NONE
- Owner acknowledgements: NONE
- External provider verification: NONE

## 1. Evidence boundary

This review fetched the selected source files directly from the current `main` tree of the Logistics repository and inspected their contents. The files are the product-source snapshot already present in this repository; no separate PM repository was successfully retrieved through the connected GitHub account during this session. This is not a claim that the external PM repository is unavailable to its owner, nor permission to modify product code.

The source files reviewed include:
- `orders/models.py` — blob `90f5543c55097bd0f0433627b7ec4b8ae1558178`
- `orders/services.py` — blob `d5b257ca19ff6eb4811d56c63bcd23828e3bcd9e`
- `orders/views.py` — blob `085b090a5c066e430bf5e042f2a9666b5bab1b3d`
- `orders/tests.py` — blob `1c7879a19ace29fed3dde5bcd8f42360142ee557`
- `stores/models.py` — blob `da6a62d2a9ee4db2585a0e90b7ba96d16bbc2f69`
- `stores/permissions.py` — blob `4e95e44b90bcd4e166fddc036e3a6daea5e15f4d`
- `stores/views.py` — blob `75834b215db237b2c78778589400ce0208fb4dea`
- `stores/tests.py` — blob `f4c63629728ffc4c1b9ed00f258b9a1764edf6d0`
- `accounts/models.py` — blob `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1`
- `accounts/views.py` — blob `00aac653f57379ffe5e7d76bdc0c531f83aca49c`
- `FreshMarket/settings.py` — blob `18074b49b19c703474dcb6335b0920289d4b5383`

Blob identity is evidence of the exact inspected file content, not production deployment, runtime behavior, complete repository conformance or owner approval.

## 2. Findings by closure package

### P0-01 — Store operating commitment and readiness (XAPP-01)

**Directly observed**
- `StoreWeeklyHours` stores seven weekday rows, each CLOSED, OPEN_24H or REGULAR, with up to two shifts (`stores/models.py:433-479`).
- `Store._weekly_schedule()` treats the weekly schedule as active only when all seven days exist; otherwise it falls back to legacy opening/closing fields (`stores/models.py:197-202`).
- `Store.is_within_hours()` evaluates current and previous-day intervals, including overnight shifts (`stores/models.py:244-270`).
- `Store.is_open_now` combines the manual `Store.is_open` flag with scheduled hours (`stores/models.py:272-275`). `next_opening_datetime()` computes a next scheduled opening (`stores/models.py:308-352`).
- `VendorOrder` has `deliver_at_opening`, but no immutable preparation-duration/deadline snapshot or source configuration revision (`orders/models.py:52-70`).
- `finalize_payment()` checks `store.is_open`, not `store.is_open_now` (`orders/services.py:73-88`).

**Consequence / gap**
- Weekly opening hours and a manual open flag exist, but the audited path does not establish an immutable order-time preparation commitment.
- The distinction between manual open/closed and scheduled-hours acceptance is not consistently represented by the payment finalization predicate. This needs an Orders/Stores owner decision; do not infer that `is_open` is equivalent to `is_open_now`.
- No time-bounded exceptional closure record was found in the inspected Store model; the manual flag is a simple current-state control.

**Existing tests located, not run**
- `orders/tests.py::StoreHoursTests` — legacy/overnight hours and closed-store checkout choice.
- `orders/tests.py::StoreHoursTests.test_closed_store_wait_marks_vendor_order` verifies only the `deliver_at_opening` boolean.
- No test found proving an immutable preparation snapshot survives later Store configuration changes.

**Disposition:** P0 OPEN. Source behavior is confirmed; owner acknowledgement and OP-01..03 runtime proof are outstanding.

### P0-02 — VendorOrder eligibility, fulfillment generation and canonical Shipment (XAPP-02)

**Directly observed**
- `VendorOrder` is the existing per-store suborder, with states pending/processing/shipped/completed/cancelled (`orders/models.py:52-86`).
- No fulfillment-generation identifier, explicit Logistics eligibility fact, canonical Shipment identity or Shipment model was found in the inspected Orders source.
- `VendorOrder.change_status()` directly transitions the existing status and writes `VendorOrderStatusLog` (`orders/models.py:131-185`).
- `orders.views.vendor_order_status()` calls that method for status choices (`orders/views.py:461-483`). The route has membership resolution through `_own_paid_vendor_order()`; cancellation additionally requires MANAGER or the actual OWNER, while non-cancellation status changes do not apply a separate role restriction in this view (`orders/views.py:416-443,461-483`).

**Consequence / gap**
- Current VendorOrder identity is not evidence of an authorized fulfillment generation or one canonical Shipment per generation.
- `shipped` and `completed` are currently ordinary VendorOrder status transitions, not proof-backed Logistics custody/delivery events.
- Role authority for non-cancellation transitions requires explicit Stores/Orders owner review before mapping these actions to Logistics commands.

**Existing tests located, not run**
- `orders/tests.py::StatusTests` covers allowed transitions, stale instances and duplicate cancellation.
- No test found for generation identity, canonical Shipment creation, replay/conflicting source facts or Logistics command authorization.

**Disposition:** P0 OPEN. OP-01..05 and OP-34 remain NOT EXECUTED.

### P0-03 — Cancellation, stock reservation and post-pickup stock safety (XAPP-03)

**Directly observed**
- `finalize_payment()` locks Order, VendorOrder, Store and Product rows, validates the order and decrements Product.stock inside one transaction (`orders/services.py:17-111`).
- No separate stock-reservation entity/lifecycle was found in the inspected Orders/Stores source.
- `VendorOrder.change_status()` allows cancellation from shipped and, when the Order is paid, increments `Product.stock` before persisting the cancelled state (`orders/models.py:76-86,131-185`).
- `cancel_unpaid_order()` protects the unpaid-order cancellation path by locking the Order and returning false if payment already succeeded (`orders/services.py:114-134`). This does not remove the separate paid VendorOrder cancellation path.
- `orders/tests.py::StatusTests.test_cancel_after_payment_restores_stock` explicitly expects stock restoration after paid cancellation.
- `orders/tests.py::StatusTests.test_duplicate_cancellation_does_not_restore_stock_twice_or_log_twice` verifies same-state replay does not apply the increment twice.

**Consequence / gap**
- The current test suite codifies stock restoration on paid cancellation, including a state path that permits cancellation from shipped. It does not require physical return, Store receipt, inspection or Stores/Product disposition before stock becomes sellable again.
- Transactional locking and duplicate-cancel protection do not make the business rule safe after physical handover.

**Disposition:** P0 OPEN — confirmed CHANGE_REQUIRED. Any correction belongs to the product stock owner, not Logistics. OP-25..26, OP-29 and OP-34 remain NOT EXECUTED.

### P0-04 — Recipient identity, verified phone and Shipment-scoped OTP (XAPP-05)

**Directly observed**
- `accounts.User` uses a unique E.164 mobile number and password authentication; no verified-phone timestamp/claim or OTP challenge model was found in the inspected `accounts/models.py`.
- `UserAddress` stores recipient name and phone as address-book fields, but is attached to an authenticated user and is not a Shipment-scoped guest authorization record.
- `accounts.views` contains registration/login/profile/address flows; no OTP challenge/consume endpoint was found in the inspected file.
- Current mobile validation is Iran-specific in the account model/validator path.
- `FreshMarket/settings.py` includes Accounts and product apps but no Logistics, Notification or dedicated Identity/OTP app in `INSTALLED_APPS`.

**Consequence / gap**
- A phone number on Order/UserAddress is not proof of phone verification, recipient identity or permission to access a specific Shipment.
- The actual Identity/OTP owner and any external provider remain NOT IDENTIFIED.

**Existing tests located, not run**
- Accounts tests are listed in the prior Accounts audit; no OTP/verified-phone implementation was identified in the inspected source.

**Disposition:** P0 OPEN. OP-20..24 and provider/security evidence remain outstanding.

### P0-05 — Required Notification ownership and delivery semantics (XAPP-06)

**Directly observed**
- The current `INSTALLED_APPS` list and repository tree inspected for this review do not show a Notification app or provider integration.
- `EMAIL_BACKEND` is Django's console backend in `FreshMarket/settings.py`; this is not evidence of production SMS, push or in-app delivery.
- No notification queue, provider receipt, retry, deduplication or unknown-outcome reconciliation path was found in the inspected baseline.

**Consequence / gap**
- Logistics cannot assume that required operational/customer notifications can be delivered through an identified service.
- Notification owner/provider and delivery semantics remain NOT IDENTIFIED.

**Disposition:** P0 OPEN. OP-30 and notification side effects in OP-34 remain NOT EXECUTED.

### P0-06 — Return receiving, inspection and stock disposition (XAPP-10)

**Directly observed**
- The inspected Store/Product and Orders source provides Product.stock and order cancellation/payment paths, but no complete return receipt → inspection → disposition → stock-owner acknowledgement workflow was found.
- No Logistics return-custody integration or dedicated receiving/inspection authority was found in the inspected Store source.
- The paid-cancellation stock increment described in P0-03 bypasses those missing physical-return stages.

**Consequence / gap**
- Cancellation, physical receipt, inspection, sellable/non-sellable disposition and stock mutation are not represented as distinct proven facts in the audited source path.

**Disposition:** P0 OPEN. OP-25..29 and OP-34 remain NOT EXECUTED.

## 3. Related P1 source indicators

### P1-01 — Store-nominated Courier (XAPP-04)
No Store-nominated courier relationship, courier identity/profile, eligibility or revocation source was found in the inspected Store models/services. This is a bounded source-tree observation, not proof that no external courier process exists. P1 OPEN.

### P1-02 — Road routing/GPS (XAPP-09b)
This session did not repeat the Geo source audit. The prior Geo audit remains the evidence source: reusable spatial primitives exist, while road routing, Courier GPS samples, freshness/stale-state and tracking privacy remain unproven. P1 OPEN.

## 4. Store actor authority — cross-cutting finding

- `StoreMembership` supports OWNER, MANAGER and STAFF with active/inactive membership (`stores/models.py:609-654`).
- `get_store_membership_or_404()` requires active membership and validates OWNER against `store.vendor.user_id` (`stores/permissions.py:85-115`).
- Cancellation is restricted to MANAGER or the actual OWNER (`orders/views.py:431-442,468-472`).
- Non-cancellation VendorOrder status transitions do not have an additional role check in `vendor_order_status()` beyond membership resolution (`orders/views.py:461-483`).
- Membership helper tests cover valid roles, inactive membership, invalid owner/vendor match and role filtering (`stores/tests.py:552-745`); they do not prove authority for each operational shipment action.

**Required owner decision:** define, per command, which Store actor roles may assert readiness, handover, corrections and cancellation; bind authorization to active membership and Store/Shipment/action; define revocation race semantics. Do not silently map every active membership to operational authority.

## 5. Evidence classification and gates

| Evidence class | Result |
|---|---|
| Selected source content fetched from current repository main | CONFIRMED for files listed in §1 |
| Exact source behavior and code locations | CONFIRMED for findings in §2–§4 |
| Full source audit of every related file | NOT CLAIMED |
| Source-owner acknowledgement | NOT OBTAINED |
| External Identity/OTP/Notification/Support/provider identification | NOT IDENTIFIED |
| Runtime tests / PostgreSQL concurrency / race proof | NOT EXECUTED |
| Production/deployed-state verification | NOT PERFORMED |
| OP-01..OP-34 | NOT EXECUTED |
| Contract Freeze | NOT APPROVED |
| Physical Design Freeze | NOT APPROVED |
| Implementation Authorization | NOT APPROVED |

## 6. Next actions

1. Obtain explicit Orders and Stores owner decisions for eligibility, readiness, Store actor authority and stock disposition.
2. Identify the actual Identity/OTP and Notification owners/providers; if no service exists, record that as an explicit product dependency decision rather than inventing a provider.
3. Resolve whether the current Product.stock payment decrement is intended as immediate stock consumption or a reservation-like operation; do not assume a reservation subsystem exists.
4. Prepare owner-approved corrections in the owning product repository only after the user explicitly authorizes that separate work. No changes are made by this Logistics review.
5. Execute the relevant OP scenarios only in the authorized environment; tests in this document are references, not executed evidence.

**Session 02.68 conclusion:** bounded source evidence was acquired. The evidence confirms material gaps in preparation snapshotting, Shipment generation, post-shipped cancellation/stock restoration, OTP/recipient authorization, notification ownership and return disposition. No P0/P1 item is closed; no implementation or physical design is authorized.

## 7. Session 02.69 source-authority correction

The actual PM repositories were subsequently located and inspected directly: `reza-bagheri66/PM@architecture/reconciliation-v3.2` and `reza-7367/PM@main`. The selected current source files match between those two PM refs. Several snapshot blob IDs previously listed in §1 do not match current PM blobs; therefore those snapshot IDs are not authoritative PM identities. The authoritative current blob table and the revalidation are recorded in [LOGISTICS_V1_SESSION_02_69_SOURCE_AUTHORITY_AND_OWNER_DECISIONS.md](LOGISTICS_V1_SESSION_02_69_SOURCE_AUTHORITY_AND_OWNER_DECISIONS.md).

The behavior-level conclusions in this report were rechecked against the actual PM source for the selected paths and remain supported. This correction supersedes the earlier implication that every selected Logistics snapshot blob was identical to current PM. It does not establish full-repository conformance, owner acknowledgement, production deployment or runtime test results.
