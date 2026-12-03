# Logistics V1 — Session 02.69 Source Authority Reconciliation & Owner Decision Packet

- Date: 2026-11-28
- Logistics repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Authoritative product source reviewed: `reza-bagheri66/PM`, branch `architecture/reconciliation-v3.2`
- Cross-copy check: `reza-7367/PM`, branch `main`
- Review mode: read-only source reconciliation and decision preparation
- Product code changed: NO
- Tests executed: NO

## 1. Source authority correction

Session 02.68 initially inspected product-source snapshots stored inside the Logistics repository. During this session, both actual PM repositories were located and read directly.

The two PM repositories returned identical blob IDs for all selected files checked in this session, including Orders, Stores, Accounts and settings. Therefore, for these inspected paths, `reza-bagheri66/PM@architecture/reconciliation-v3.2` and `reza-7367/PM@main` currently contain identical file content.

### Current authoritative blob IDs

| File | Current PM blob |
|---|---|
| `orders/models.py` | `90f5543c55097bd0f0433627b7ec4b8ae1558178` |
| `orders/services.py` | `d5b257ca19ff6eb4811d56c63bcd23828e3bcd9e` |
| `orders/views.py` | `085b090a5c066e430bf5e042f2a9666b5bab1b3d` |
| `orders/tests.py` | `1cf265ae529ed5f088e5f67f5b38d675ae1cda33` |
| `stores/models.py` | `4945870873e39a6b233e09058ce8691a0c0f1b43` |
| `stores/services.py` | `ecfd6d5ec341243c3eb8644bb6d3601f6442327b` |
| `stores/delivery.py` | `56a29ed2be0df0354cdb0395f88a3c328e94b145` |
| `stores/permissions.py` | `4e95e44b90bcd4e166fddc036e3a6daea5e15f4d` |
| `stores/views.py` | `75834b215db237b2c78778589400ce0208fb4dea` |
| `stores/tests.py` | `f4c63629728ffc4c1b9ed00f258b9a1764edf6d0` |
| `accounts/models.py` | `da301f0f3e22970e8be507954efcc1b068ecb2b6` |
| `accounts/views.py` | `00aac653f57379ffe5e7d76bdc0c531f83aca49c` |
| `FreshMarket/settings.py` | `6d17d0ddf192ecf438072d27112dadf0fb7daf03` |

### Snapshot drift from Session 02.68

The following files inside the Logistics repository snapshot did not match the current PM source:
- `orders/tests.py`
- `stores/models.py`
- `stores/services.py`
- `stores/delivery.py`
- `accounts/models.py`
- `FreshMarket/settings.py`

The findings in Session 02.68 that relied on the behavior of these files were rechecked against actual PM source. The relevant conclusions remain supported: weekly hours/manual open distinction; no immutable preparation snapshot; paid cancellation stock restoration; no verified-phone/OTP model; and no Notification app in `INSTALLED_APPS`. However, Session 02.68's snapshot blob IDs must not be cited as current PM source identities. This document's table is the current source identity record.

## 2. Revalidated P0 source facts

### P0-01 — Store hours and preparation commitment
- `StoreWeeklyHours` has seven weekday rows with CLOSED, OPEN_24H and REGULAR modes and up to two shifts.
- `Store.is_within_hours()` evaluates weekly schedule, including overnight shifts.
- `Store.is_open_now` is `is_open and is_within_hours()`.
- `finalize_payment()` validates `store.is_open`, not `store.is_open_now`.
- `VendorOrder` has `deliver_at_opening`, but no immutable preparation-duration/deadline snapshot or source revision was found.

**Owner decision required:** define whether checkout/payment may be accepted outside scheduled hours when `deliver_at_opening` is selected, and define the exact immutable commitment snapshot captured for each VendorOrder.

### P0-02 — Fulfillment eligibility and canonical Shipment
- VendorOrder statuses remain pending/processing/shipped/completed/cancelled.
- No fulfillment-generation ID, explicit Logistics eligibility fact, or canonical Shipment identity exists in the inspected Orders model.
- Existing `tracking_code` is derived from VendorOrder ordering; it is not a canonical Logistics Shipment identity.
- Current status changes are not proof of courier custody or customer delivery.
- The status endpoint allows all active membership roles through its general membership lookup; only cancellation has a separate MANAGER/actual OWNER check.

**Owner decision required:** define the exact source transition/event that authorizes fulfillment, the immutable facts carried, replay/conflict semantics and per-action Store actor roles.

### P0-03 — Payment, cancellation and stock
- `finalize_payment()` locks Order, VendorOrder, Store and Product rows and decrements Product.stock in a transaction.
- No separate stock reservation model/lifecycle was found in the inspected source.
- `VendorOrder.change_status('cancelled')` on a paid Order restores stock regardless of whether current status is `shipped`, subject to allowed transition.
- Current test `StatusTests.test_cancel_after_payment_restores_stock` expects stock restoration; duplicate-cancel test ensures it happens only once.
- The inspected code does not require physical return receipt, inspection or stock disposition before restoring stock.

**Owner decision required:** define the pre-pickup cancellation rule and confirm that post-pickup cancellation must use Logistics return custody followed by Stores/Product inspection/disposition before stock is made sellable again.

### P0-04 — Recipient identity / OTP
- Current User model has a unique mobile identifier and password authentication.
- No phone-verification timestamp/claim or OTP challenge/consume model was found in `accounts/models.py` or `accounts/views.py`.
- UserAddress recipient phone is an address-book field, not a verified Shipment-scoped recipient authorization.

**Owner decision required:** identify an existing Identity/OTP owner/provider or explicitly authorize a new bounded capability in the owning product architecture. Do not assume SMS provider or phone verification exists.

### P0-05 — Notifications
- Current `INSTALLED_APPS` includes Accounts, Measurement, Media Assets, Catalog, Stores, Cart and Orders; no Notification app is configured.
- `EMAIL_BACKEND` is Django console backend.
- This source does not identify a production SMS/push/in-app notification provider, delivery receipts, retries or unknown-outcome reconciliation.

**Owner decision required:** identify the actual notification service/provider and its owner, or explicitly decide that no such service currently exists and authorize a separate architecture decision.

### P0-06 — Returns and stock disposition
- No complete return receipt → inspection → disposition → stock-owner acknowledgement flow was found in inspected Orders/Stores source.
- The paid-cancellation stock increment bypasses those physical-return facts.

**Owner decision required:** confirm receiving authority, inspection responsibility and the exact Store/Product disposition that alone can restore sellable stock.

## 3. Decision recommendations (not approved)

These are proposed defaults for owner review, not adopted decisions:

1. **Preparation:** capture an immutable per-VendorOrder snapshot at order authorization: preparation duration/target, scheduled-opening deferral choice, relevant timezone/instant, source configuration revision and snapshot timestamp. Never recalculate an existing commitment from later Store settings.
2. **Eligibility:** issue one explicit, idempotent fulfillment-eligibility fact only after Orders confirms payment and all required order/vendor facts. Do not infer eligibility from generic `processing` or `shipped` status.
3. **Store actor authority:** define action-specific permissions. Proposed baseline: active MANAGER/actual OWNER can authorize readiness and cancellation; active STAFF may confirm physical handover only if the Store owner explicitly delegates that operation and the action is bound to the assigned Shipment/Courier. All actions must re-check active membership at execution.
4. **Stock:** payment-time decrement is the current behavior, not a separately modelled reservation. Pre-pickup cancellation may restore stock only after an atomic check that no handover/custody transfer occurred. After pickup, no automatic stock restoration; require return custody, Store receipt and inspection/disposition.
5. **OTP:** OTP must be Shipment- and purpose-scoped, short-lived, one-time, rate-limited and auditable; only secure verifier/hash is stored. Actual provider and owner remain an explicit unresolved decision.
6. **Notifications:** required notification outcomes must distinguish queued/submitted/delivered/failed/unknown; timeout-after-submission must reconcile before retry to prevent duplicates.
7. **Returns:** V1 baseline remains whole-Shipment return; partial returns require a separate explicit scope decision.

## 4. Owner decision register

| ID | Decision needed | Suggested default | Status |
|---|---|---|---|
| OD-01 | Checkout outside Store hours / `deliver_at_opening` semantics | Schedule-aware deferred commitment, including overnight/exceptional closure | APPROVED — Session 02.70 |
| OD-02 | Immutable preparation snapshot fields | Per-VendorOrder snapshot at authorization; immutable thereafter | APPROVED — Session 02.70 |
| OD-03 | Fulfillment eligibility source fact | Explicit authoritative, idempotent Orders fact; no status inference | APPROVED — Session 02.70 |
| OD-04 | Store actor permissions per operation | Action-specific active authority; STAFF handover only by explicit delegation | APPROVED — Session 02.70 |
| OD-05 | Pre-/post-pickup cancellation stock rule | Atomic no-handover check before restore; post-pickup return+inspection+disposition | APPROVED — Session 02.70 |
| OD-06 | Identity/OTP owner and provider | Identify existing service; otherwise separate approval | NOT IDENTIFIED |
| OD-07 | Notification owner and provider | Identify existing service; otherwise separate approval | NOT IDENTIFIED |
| OD-08 | Return receiving and stock disposition authority | Stores/Product receipt + inspection + explicit disposition; no automatic sellable stock | APPROVED — Session 02.70 |

## 5. Gates and next work

- Source facts in this packet are verified against the current PM source branches listed above.
- No tests were executed. OP-01..OP-34 remain NOT EXECUTED.
- No owner decision is treated as approved merely because a recommendation is documented.
- No product code was changed.
- No ORM/API/schema/FK/index/constraint/Migration work is authorized.
- All P0 packages remain OPEN; P1-01/P1-02 remain OPEN; Support remains DEFERRED.
- Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.

**Session 02.69 conclusion:** authoritative PM source access and snapshot reconciliation are complete for the selected paths. The main blockers are now explicit owner decisions and unidentified Identity/OTP and Notification ownership, not uncertainty about the selected source files.


## 6. Session 02.70 — Owner decision outcome

The product owner approved OD-01..OD-05 and OD-08, including schedule-aware deferral for overnight/exceptional closures and the rule that physical return does not make stock sellable before inspection and explicit Stores/Product disposition. See [Session 02.70 owner decisions](LOGISTICS_V1_SESSION_02_70_OWNER_DECISIONS.md).

OD-06 Identity/OTP owner/provider and OD-07 Notification owner/provider remain NOT IDENTIFIED and OPEN. These approvals settle logical/business policy only; source conformance, owner/provider discovery, runtime proof and all implementation/freeze gates remain open. No code, schema, API or Migration is authorized.


## 7. Authority correction — superseded by LOGISTICS-only policy (Session 02.72)

This document preserves the historical record of the earlier review process. Its former external source-authority framing is **not current project authority** and must not be used as a source baseline for future Logistics work.

The sole source of truth for Logistics work is `reza-bagheri66/LOGISTICS@main`. Current code files must be fetched and inspected directly from this repository. The corrected Session 02.71 matrix lists current Logistics code blob identities and replaces the earlier matrix's source basis. If this historical packet conflicts with current Logistics code or current Logistics architecture records, current `LOGISTICS@main` wins. No other repository is to be consulted.
