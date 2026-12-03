# Logistics V1 — Session 02.73: Identity/OTP and Notification Owner Discovery; P0 Test Decomposition

- Date: 2026-11-28
- Repository / sole source of truth: `reza-bagheri66/LOGISTICS@main`
- Baseline HEAD at start: `2a98aa3ecad4141266627a6c9c4bcd3e2ec1b3a5`
- Scope: LOGISTICS-only repository inspection and documentation; no external repository/provider lookup
- Code / ORM / API / schema / Migration changes: NONE
- Tests executed: NONE
- Owner/provider outreach: NONE
- Implementation authorization: NONE

## 1. Executive result

The Logistics repository does not identify an accountable real-world owner or an operating external provider for either Identity/OTP or Notifications.

This is a repository-evidence result, not a claim that no service exists outside this repository.

| Decision | Logical responsibility already defined | Actual accountable owner/provider | Current evidence | Status |
|---|---|---|---|---|
| OD-06 Identity / OTP | Accounts/Identity owns account identity and any verified-phone claim it actually provides; Orders owns recipient/contact snapshot; Logistics owns Shipment-scoped authorization and access audit | NOT IDENTIFIED | Current Accounts source supports mobile/password login and UserAddress; no OTP challenge or verified-phone claim was found. No owner response or provider contract is recorded. | OPEN / BLOCKING P0 |
| OD-07 Notification | Logistics owns semantic event/audience/stable event identity; Notification service owns channel delivery, provider receipt and retry | NOT IDENTIFIED | No Notification app/module/provider/queue/receipt/retry implementation appears in current repository tree or installed apps. Email backend is console. No owner response or provider contract is recorded. | OPEN / BLOCKING P0 |

No candidate person, team, provider, vendor, channel, SLA or response date is nominated by this session.

## 2. Current source evidence — fetched from LOGISTICS main

### 2.1 Repository tree and runtime configuration

- Current repository tree has `accounts/`, but no top-level `notifications/`, `notification/` or `support/` app directory.
- Current `FreshMarket/settings.py` blob: `18074b49b19c703474dcb6335b0920289d4b5383`. `INSTALLED_APPS` contains Accounts and the existing business apps, but no Notifications app.
- Same settings blob configures `django.core.mail.backends.console.EmailBackend`; this is not evidence of production email, SMS, push or in-app delivery.
- Current `FreshMarket/urls.py` blob: `f71a4f9d701bf7bb1e7c6f40f87943a314080206`; it includes Accounts, Orders, Cart and Stores URLs, with no Notification route.
- Current `requirements.txt` blob: `ffe58384c6589147ecaf09e4c26c22e0097398e0`; no dedicated SMS/OTP/notification provider dependency is present.

### 2.2 Accounts / Identity

| Current source | Blob SHA | Finding |
|---|---|---|
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` | User uses unique mobile as username/login identity; no verified-phone claim, OTP challenge or verification timestamp in the model. UserAddress stores recipient name/phone/address fields. |
| `accounts/views.py` | `00aac653f57379ffe5e7d76bdc0c531f83aca49c` | Existing account view module; no OTP flow was identified in the source review. |
| `accounts/urls.py` | `13daa94d239b8a041bae63fc14753fd696179c33` | Routes only login, register, logout, profile and address deletion. |
| `accounts/managers.py` | `b241529ea583fa810ee5bc0f5a9c20c0d79d2517` | User creation and password setup; no phone-verification workflow. |
| `accounts/validators.py` | `088bf74c83e29a0d642f524ddfe1eba7da8a6961` | Mobile normalization/validation is Iran-specific; validation of format is not proof of phone ownership. |

**Qualified conclusion:** the current repository supports a mobile-number login identifier and password authentication. It does not establish that the mobile number is controlled by the account holder. UserAddress.phone_number is recipient contact data, not a verified identity assertion. Guest Shipment-scoped OTP access is not implemented in this source baseline.

### 2.3 Notification

**Qualified conclusion:** no shared Notification application/provider implementation is evidenced in this repository. Console email configuration cannot satisfy production notification requirements. Do not create a second sender inside Logistics. The provider-neutral contract in `LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md` remains the intended logical boundary, not an implementation or provider selection.

## 3. Existing owner-evidence records and dispatch readiness

The following LOGISTICS documents were inspected:

- `DOMAIN_OWNER_EVIDENCE_DISPATCH_AND_RESPONSE_TRACKER.md`: explicitly says no request has been sent; a confirmed recipient must be identified before dispatch. Existing D-ORD/D-INV/D-CAR/D-ACC/D-PHY/D-SEC are NOT_PREPARED.
- `CONTRACT_OWNER_DISPOSITION_EVIDENCE_REGISTER.md`: no owner approvals/evidence asserted; G01..G07 are NOT REQUESTED / NOT CLOSED in that register.
- `LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md`: provider-neutral logical contract; actual Identity/OTP and Notification owner identification/proof remain outstanding.
- `LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md`: OP-20..OP-24 and OP-30..OP-34 remain NOT EXECUTED.

No external outreach, provider query, or owner acknowledgement occurred during this session. A repository-only review cannot identify a real person/team if no authorized directory or owner record is present.

### 3.1 Dispatch rows to add to the controlled tracker

| Request ID | Domain | Target role required before dispatch | Required response | Current status |
|---|---|---|---|---|
| D-ID | Identity / Accounts / OTP | Authorized owner of account identity and phone verification; exact person/team NOT IDENTIFIED | Identity authority, verified-phone claim semantics, guest recipient support, supported geography, OTP ownership and security policy | NOT_PREPARED — recipient missing |
| D-NOT | Notifications | Authorized owner of shared Notification service/provider; exact person/team NOT IDENTIFIED | Service identity, supported channels, idempotency key, receipt semantics, retry/timeout reconciliation, security/privacy and operational ownership | NOT_PREPARED — recipient missing |

The tracker must not mark either request SENT until an authorized recipient and approved delivery channel are established. Do not invent an SLA or escalation route.

## 4. Decision and ownership boundaries retained

1. Orders owns immutable order-time recipient/contact/destination snapshots and their relation to Order/VendorOrder.
2. Accounts/Identity owns account authentication and only those verified-phone claims it demonstrably supports.
3. Logistics owns Shipment-scoped access decisions, purpose binding, recipient proof acceptance and access audit.
4. Notification owns transport/channel delivery, provider integration, provider receipts and delivery retry once a real service is identified.
5. Logistics owns notification meaning, audience eligibility and stable semantic event identity; it must not become a parallel SMS/email/push sender.
6. OTP is not proof of physical custody. Notification delivery is not proof of OTP use or physical delivery.
7. Queued/submitted is not delivered. Provider timeout after possible acceptance remains UNKNOWN pending reconciliation.
8. No phone-only authorization, guessable tracking URL, plaintext OTP storage or guest access to unrelated Shipments is acceptable.

These boundaries are logical design requirements only; no provider, API, event schema, OTP length, expiry, retry threshold, lockout, retention period or delivery guarantee is approved.

## 5. Exact P0 proof decomposition

The cases below refine existing OP scenarios; they are test specifications, not executed tests. Keep test names illustrative until the actual test package and test harness are approved.

### 5.1 OD-06 — Identity / OTP / Recipient authorization

| Proposed case | Setup/action | Required result |
|---|---|---|
| ID-01 | Guest recipient requests access without challenge | Deny; no phone/Shipment existence enumeration |
| ID-02 | Correct OTP for Shipment A and purpose ACCESS | Grant only the minimum approved view of Shipment A |
| ID-03 | Reuse Shipment A challenge against Shipment B | Deny; no cross-Shipment access |
| ID-04 | Use ACCESS challenge as DELIVERY proof (or vice versa) | Deny; purpose binding enforced |
| ID-05 | Expired, revoked or superseded challenge | Deny and audit |
| ID-06 | Two concurrent consumes of same challenge | Exactly one consume succeeds; second is rejected |
| ID-07 | Same challenge/operation replay | Idempotent/rejected according to the approved consume contract; never a second authorization side effect |
| ID-08 | Invalid attempts exceed approved rate policy | Throttle/deny under owner-approved thresholds; no hard-coded unapproved values |
| ID-09 | OTP send times out after provider may have accepted | Remain UNKNOWN; reconcile same challenge/event identity; no unbounded duplicate sends |
| ID-10 | OTP challenge issued/consumed/rejected/revoked | Audit actor, Shipment, purpose, result and time; never log OTP or verifier secret |
| ID-11 | Guest recipient attempts profile, unrelated Order, payment or another Recipient's Shipment | Deny all out-of-scope access |
| ID-12 | Recipient contact snapshot changes after order authorization | Existing Shipment continues using its pinned snapshot until Orders-authorized correction/reconciliation |
| ID-13 | Account mobile exists but no verified-phone evidence | Do not treat it as verified |
| ID-14 | Courier/Store/Support actor tries to use recipient OTP as custody authority | Deny; OTP never substitutes for CustodyTransfer evidence |

**External prerequisites:** actual Identity/OTP owner, verified-phone assertion contract, guest/representative policy, OTP security policy, supported geography and provider sandbox. Without them, numeric thresholds and provider behavior are not test oracles.

### 5.2 OD-07 — Notifications

| Proposed case | Setup/action | Required result |
|---|---|---|
| NOT-01 | Logistics emits one semantic event | Stable event identity and purpose are preserved |
| NOT-02 | Same event is submitted twice | One logical notification effect; duplicate resolves by idempotency contract |
| NOT-03 | Provider accepts then request times out | Status remains UNKNOWN; reconcile same event identity |
| NOT-04 | Provider unavailable before acceptance | Event remains pending/failed according to authoritative acknowledgement; business state is unchanged |
| NOT-05 | Duplicate/out-of-order provider receipts | No status regression; conflicting receipt quarantined/reconciled |
| NOT-06 | Provider reports queued/submitted only | Must not mark delivered |
| NOT-07 | Provider offers trustworthy delivery receipt | Record delivery only under verified receipt semantics |
| NOT-08 | Retry after transient failure | Bounded, owner-approved retry; same semantic identity; no duplicate business event |
| NOT-09 | OTP notification payload | No OTP secret in logs, analytics, URLs or non-secure channels |
| NOT-10 | Recipient/Shipment sensitive fields in template | Only approved audience and field allowlist; mask unnecessary PII |
| NOT-11 | Template/event revision changes | Preserve revision used by the original request; no silent mutation of an already issued event |
| NOT-12 | Notification delivery succeeds but OTP is never consumed | Notification delivered only; no access/delivery/custody state transition |
| NOT-13 | Notification service unavailable during business transition | Business source of truth remains unchanged; no false claim of recipient notification |
| NOT-14 | Reconciliation finds conflicting provider state | UNKNOWN/review until authoritative resolution; no last-write-wins assumption |

**External prerequisites:** actual Notification owner/provider, channel contract, acknowledgement definitions, idempotency/retry contract, provider sandbox and privacy/security approval.

### 5.3 Existing cross-domain proof mapping

- OP-20..OP-24 cover final delivery, recipient OTP scope, replay and proof integrity.
- OP-30 covers Notification service unavailability and semantic-event retry.
- OP-34 covers timeout after possible external acceptance and reconciliation.
- Security controls include enumeration resistance, least privilege, audit integrity, secret redaction and retention.
- All OP-01..OP-34 remain NOT EXECUTED.

## 6. P0-01..P0-06 test decomposition crosswalk

| Package | Source anchors in current LOGISTICS | Proposed proof slices | Current status |
|---|---|---|---|
| P0-01 Store schedule/preparation | `stores/models.py`, `stores/delivery.py`, `stores/services.py`, `orders/models.py`, `orders/services.py`, existing Orders/Stores tests | Schedule matrix, overnight/DST, manual closure, timezone, immutable snapshot, configuration revision, multi-VendorOrder independence, schedule/payment race | SOURCE GAP; tests not run |
| P0-02 Eligibility/Shipment generation | `orders/models.py`, `orders/services.py`, `orders/views.py`, `orders/tests.py`, Orders/Shipment contract | Explicit eligibility fact, generation identity, replay, conflicting payload, concurrent creation, multi-store separation, cancellation/re-fulfillment | SOURCE GAP; tests not run |
| P0-03 Cancellation/stock | `orders/models.py`, `orders/services.py`, `stores/models.py`, `stores/services.py`, Orders/Stores tests | Pre-handover atomic cancellation, handover race, post-pickup no-restock, duplicate cancellation, stock-owner timeout/reconciliation | UNSAFE SOURCE PATH; tests not run |
| P0-04 Recipient/Identity | `accounts/models.py`, `accounts/views.py`, `accounts/urls.py`, `accounts/validators.py`, `FreshMarket/settings.py`, recipient contract | ID-01..ID-14 and OP-20..OP-24 | OWNER/PROVIDER NOT IDENTIFIED |
| P0-05 Notification | repository tree, `FreshMarket/settings.py`, `FreshMarket/urls.py`, `requirements.txt`, recipient contract | NOT-01..NOT-14 and OP-30/34 | OWNER/PROVIDER NOT IDENTIFIED |
| P0-06 Return/disposition | `orders/models.py`, `orders/services.py`, `stores/models.py`, `stores/services.py`, return/stock contract | Custody return, Store receipt, inspection, disposition, acknowledgement, replay and partial discrepancy | SOURCE GAP; tests not run |

The current code anchors are identified for test design only. This session does not assert that all listed test functions already exist, and does not claim any test was executed.

## 7. Open decisions / no-go conditions

Before OD-06 can close:
- identify and verify the actual accountable Identity owner;
- obtain authoritative verified-phone semantics and scope;
- approve guest/representative authority policy;
- decide whether access OTP and delivery OTP are separate purposes;
- approve threat model, expiry, retry, rate-limit, resend, lockout and recovery policy;
- establish provider sandbox and privacy/retention approval.

Before OD-07 can close:
- identify and verify actual Notification service owner/provider;
- establish channels, acceptance and delivery receipt semantics;
- establish stable idempotency identity, retry bounds and timeout reconciliation;
- establish PII/secret handling, template ownership, audit and retention;
- obtain sandbox evidence and owner acknowledgement.

Until then:
- no provider selection or integration;
- no new notification sender inside Logistics;
- no OTP implementation or assumed numeric settings;
- no production guest-recipient access;
- no false delivery status;
- no Contract Freeze, Physical Design Freeze or Implementation Authorization.

## 8. Session 02.73 disposition

- Repository-only owner discovery completed; actual accountable owners/providers remain NOT IDENTIFIED.
- Current Accounts and Notification source baseline revalidated from current Logistics main.
- D-ID and D-NOT are added as NOT_PREPARED dispatch rows; no outreach was sent.
- ID-01..ID-14 and NOT-01..NOT-14 are proposed proof cases; not executed.
- P0-01..P0-06 proof decomposition is recorded.
- OP-01..OP-34 remain NOT EXECUTED.
- No code, API, ORM, schema, FK, index, constraint, Migration or tests changed/executed.
- All P0 evidence packages remain OPEN; all freeze and implementation gates remain NOT APPROVED.

**Next session:** Session 02.74 — create an evidence qualification worksheet for D-ID/D-NOT and the P0 test-case register, then verify exact current source/test paths for P0-01..P0-06. Remain documentation-only unless owner evidence and explicit implementation authorization arrive.
