# Logistics V1 — Recipient Identity, OTP and Notification Contract

**Session:** 02.63  
**Date:** 2026-11-28  
**Status:** Provider-neutral logical contract; Identity/Notification owner identification and proof outstanding  
**Scope:** V1 recipient access and operational notifications

## 1. Ownership boundaries

- Orders owns order-time recipient identity/contact and delivery-destination snapshots, plus the relationship between recipient and Order/VendorOrder.
- Accounts/Identity owns account authentication and phone-verification claims where a verified identity service exists.
- Logistics owns Shipment-scoped authorization decisions, delivery proof requirements, Courier operational identity/eligibility and access audit.
- Notifications owns channel delivery, provider integration, retry, delivery receipts and channel security if/when an actual shared service is identified.
- Logistics owns the business meaning of a notification event, its audience eligibility and stable deduplication identity. It does not own a parallel SMS/push/email sender.
- The reviewed source baseline did not establish an OTP/verified-phone capability or a Notification provider. Their existence/ownership must not be assumed.

## 2. Recipient is not necessarily an account user

A recipient may be:
- an authenticated PinMarket user;
- a guest/customer without a full account;
- an authorized representative, where the order policy explicitly permits it.

The order-time recipient and destination snapshot must remain stable for the shipment commitment. A later account profile or address-book edit must not silently redirect an existing Shipment.

Orderer, Payer and Recipient remain distinct roles. A phone number alone does not prove that a person is the orderer, payer, recipient or authorized representative.

## 3. Shipment-scoped OTP challenge semantics

If OTP is selected as the V1 recipient access/delivery proof mechanism, it must be:
- bound to one Shipment and one purpose (access, delivery confirmation, or another explicitly defined purpose);
- bound to the recipient contact snapshot or a separately verified authorized representative;
- cryptographically random and stored only as a secure verifier/hash, never plaintext;
- short-lived under an approved expiry policy;
- single-use and atomically consumed;
- rate-limited by relevant dimensions (challenge, contact, Shipment, device/session and source risk signals as supported);
- protected against enumeration, replay, brute force and cross-Shipment reuse;
- invalidated/revoked when superseded, expired, consumed or when recipient authorization changes;
- fully audited without logging the secret itself.

A challenge valid for Shipment A cannot grant access to Shipment B. A delivery OTP is evidence of a recipient-controlled secret, not proof of Courier Custody lineage, parcel condition or successful physical transfer by itself.

Exact OTP length, expiry, retry thresholds, cooldown, delivery channel and cryptographic implementation are intentionally not frozen until the Identity/Notification owner and threat model are confirmed.

## 4. Authorization and least privilege

- A guest recipient may access only the minimum allowed view of the specific Shipment(s) associated with the verified contact and challenge.
- No guest access to account profile, unrelated Orders, payment instruments, other recipients or other Shipments.
- Courier access is limited to active/authorized assigned work and required recipient/destination details; after completion, access is restricted by retention/support policy.
- Store staff access is limited to the Store's own relevant Shipment and pickup/return operations.
- Support/operations access requires explicit capability, reason and audit; Support ticket access does not automatically authorize Custody or Finance mutation.
- A representative may act only when the order/recipient authorization policy provides a verifiable grant. Possession of a phone or OTP alone must not be treated as unrestricted representative authority.

## 5. Notification semantic contract

Logistics may request notifications for:
- Mission offer / assignment outcome to Courier;
- pickup or delivery operational updates to eligible recipients;
- delivery ETA/status updates where disclosure is authorized;
- recipient OTP challenge delivery, only through an approved secure OTP channel;
- return/failure exception updates.

Each request must have a stable semantic event identity, purpose, target identity/contact reference, Shipment/Mission scope, template/event revision, creation time and sensitivity classification. Exact payload schema is deferred.

Notification service acknowledgement states must be distinguished:
- accepted/queued;
- provider submitted;
- delivered (only if provider offers a trustworthy receipt);
- failed;
- unknown/reconciling.

A queued/submitted notification is not delivered. Delivery of an OTP message is not proof that the OTP was used or that physical delivery occurred. Notification timeout after possible provider acceptance remains UNKNOWN and must be reconciled using the same stable event identity.

## 6. Security, privacy and retention

- Never expose full recipient phone/address to unrelated Couriers, Stores, customers or guest sessions.
- Mask contact data where full value is not operationally required.
- Do not place OTP secrets, full access tokens or unnecessary personal data in logs, analytics, push payloads or URLs.
- Avoid revealing whether a phone number or Shipment exists during unauthenticated challenge requests.
- Audit authorization decisions, challenge issue/consume/reject/revoke, notification requests and provider receipts.
- Define retention and deletion schedules with the data/privacy owner before production; do not invent a retention period here.
- Customer-facing tracking must use an explicitly approved field allowlist; internal GPS precision and Courier personal details are not exposed by default.

## 7. Failure behavior

- Identity/OTP owner unavailable: no insecure fallback to phone-number-only authorization.
- Notification provider unavailable: business state remains authoritative; message status is pending/unknown and may be retried idempotently.
- OTP provider timeout after possible send: do not create unbounded duplicate challenges; reconcile challenge/event identity and apply resend policy.
- Duplicate consume: first valid consume wins; subsequent uses are rejected and audited.
- Expired/revoked/wrong-purpose/wrong-Shipment challenge: deny.
- Conflicting recipient snapshot or destination: stop access/dispatch mutation and route to Orders-owned correction/reconciliation.

## 8. Open decisions before production

1. Identify actual Identity/OTP owner and its verified-phone evidence semantics.
2. Identify actual Notification service/provider and supported delivery receipts.
3. Decide whether OTP is used for access, final delivery proof, or both with separate purposes.
4. Approve guest recipient and authorized representative policy.
5. Approve OTP expiry, retry, rate-limit, resend, lockout and recovery controls through threat modeling.
6. Approve privacy fields, customer tracking allowlist and retention schedule.
7. Define fallback for users without SMS access without weakening authorization.

## 9. Proof mapping

OP-20..OP-24 and OP-30..OP-34, plus access-control/security tests. All remain NOT EXECUTED. External provider contracts and sandbox evidence are not available in this session.

## 10. Non-authorization

No provider, OTP parameters, API, payload, event schema, channel, transport, ORM, table, FK, index, migration or implementation is approved. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.


## 11. Session 02.65 — Identity and Notification Readiness Classification

1. Recipient authorization is a P0 production prerequisite, not an optional enhancement. Orders owns immutable Recipient/contact/destination snapshots; Accounts/Identity owns base account identity and any verified-phone evidence it actually supports; Logistics owns Shipment-scoped access decisions and delivery proof.
2. The audited source baseline did not demonstrate OTP or verified-phone evidence. This is a confirmed source gap in that baseline, not proof that no external Identity service exists.
3. No phone-number-only access, guessable public tracking URL or broad guest account access is an acceptable fallback.
4. OTP purpose must be explicit. If used both for tracking access and final delivery proof, separate purpose-bound challenges and consumption records are required. The exact choice remains open.
5. Notification delivery is also a P0 production readiness gate for required operational/customer communications. Logistics owns the semantic intent and stable event identity; an identified Notification owner owns channel delivery, provider receipts and retry mechanics.
6. No provider, delivery guarantee or external owner is assumed until verified. A queued/submitted notification is not proof of delivery; timeout after possible acceptance remains UNKNOWN and must reconcile by the same event identity.

Open gates: Identity/OTP owner and verified-phone semantics, guest/representative policy, OTP threat model and parameters, Notification owner/provider/receipt semantics, privacy allowlist and retention. OP-20..OP-24 and OP-30..OP-34 remain NOT EXECUTED. No provider/API/schema/ORM/Migration is approved.
