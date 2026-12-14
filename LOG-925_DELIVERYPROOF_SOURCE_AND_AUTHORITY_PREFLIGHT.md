# LOG-925 — DeliveryProof Source and Authority Preflight

- Date: 2026-12-15
- Repository: `reza-7367/LOGISTICS`
- Branch: `main` read-only baseline
- Baseline HEAD: `61f0507f4504a7e62f4fc749844b6ddac0be17a6` (LOG-924 merge)
- Work type: read-only source and prior-decision reconciliation
- Scope: recipient snapshot/authority, delegate grant, Identity/OTP, current Custody holder, Notification, Logistics proof ownership and Orders completion acknowledgement
- Exclusions: no application code, schema, migrations, tests, Django commands, SQL, database connections, Actions dispatches, external provider calls, production or deployment operations

## 1. Executive disposition

**LOG-925 source preflight is complete for the current Logistics repository baseline. The authoritative logical policy is substantially documented, but the executable source dependencies are not available as a complete chain. DeliveryProof implementation remains blocked.**

The important distinction is:
- Orders already captures recipient contact and destination facts in an immutable, generation-scoped VendorOrder fulfillment snapshot.
- Logistics already persists that snapshot with the Shipment and has an existing source of truth for the current Courier Custody holder through the initial Custody plus completed bilateral handoff lineage.
- Accounts currently proves account/login identity, not verified phone possession; no OTP/Identity challenge service is present in the inspected repository.
- No DelegateGrant model/service or authoritative grant source is present.
- No shared Notification application/provider contract is wired in this repository.
- No Logistics DeliveryProof exists, and Orders' `shipped → completed` transition still has no matching recipient-bound proof guard.

This is not a new policy decision. LOG-784 and LOG-787 define the logical boundaries; LOG-785/786 already recorded repository/provider discovery; LOG-789 and later entries document delegate and amendment policy; LOG-812 confirmed the missing completion guard. This task rechecks the relevant current source after LOG-924 and consolidates the exact implementation preconditions rather than repeating those earlier audits.

## 2. Source and authority matrix

| Concern | Authoritative owner / intended source | Current source evidence at LOG-925 baseline | Disposition |
|---|---|---|---|
| Initial Recipient and contact | Orders | `Order` stores recipient first/last name, phone, address and optional coordinates. `orders.services._fulfillment_snapshot` copies these into the `order` section of the immutable VendorOrder authorization snapshot. | **Source facts exist.** This is checkout-time recipient intent, not verified identity or proof of channel control. |
| Shipment-scoped snapshot binding | Orders owns source facts; Logistics owns its immutable Shipment projection | Each VendorOrder authorization has a generation, stable authorization identity, snapshot and SHA-256. The Logistics resolver validates schema/hash and top-level Order/VendorOrder/Store identity, then persists the snapshot on the Shipment. | **Partial.** The generation and snapshot are bound, but no typed Recipient-authority reference/version is present; nested recipient field semantics are not fully validated by the resolver. |
| Recipient amendment | Orders | Prior source qualification LOG-791 found no supported post-creation amendment command/endpoint/event. LOG-804 reduced advanced amendment/version/fencing work out of V1; current checkout snapshot remains the baseline instruction. | **No current amendment source.** Logistics must not edit the snapshot or invent a new recipient. |
| Delegate / representative grant | An authoritative Recipient-scoped grant source; Logistics consumes and enforces the grant | LOG-784 requires an explicit verifiable Shipment/purpose-scoped grant. LOG-789 records a logical lifecycle proposal. No DelegateGrant model, service, endpoint, or grant-source contract was found in the current repository tree. | **Missing.** Do not treat OTP, phone possession, orderer/payer status, Store/Courier role or physical presence as grant authority. Delegation cannot be accepted until an authoritative grant source exists. |
| Account identity and verified phone | Accounts / shared PinMarket Identity | `accounts.User.mobile` is the normalized unique password-login identifier. `UserAddress.phone_number` is address-book recipient contact. No verified-phone claim, issuer/provenance, verification timestamp, OTP challenge or verification endpoint exists in inspected Accounts source. | **Identity/login exists; verified-phone and OTP source missing.** A guest Recipient remains supported by policy and must not be forced to create an account. |
| FINAL_DELIVERY challenge | Logistics owns Shipment-scoped challenge semantics; shared Identity may provide account-phone claims; Notification transports the message | LOG-784/787 specify one-time `FINAL_DELIVERY` purpose binding per Shipment and Recipient/delegate authority. No challenge model/service/route or challenge consumer was found in current Logistics source. | **Logical contract only.** Challenge lifecycle, atomic consume, secret handling, replay/rate limits and invalidation are not implemented. |
| Authenticated physical Courier | Accounts authentication + Logistics Assignment/Custody | Existing Pickup and handoff services bind actor identity to Assignment and Custody lineage. | **Partial source exists.** Final proof must independently authenticate the physical Courier and compare it with the recognized current holder at proof time. |
| Current Custody holder | Logistics | `logistics.pickup.handoff_services._current_lineage` derives the holder from root `ShipmentCustody` when no transfer exists, otherwise from the latest `CourierCustodyTransfer`; handoff services lock the Shipment and relevant lineage rows. | **Canonical lineage exists for handoff.** No dedicated delivery-proof read/guard exists. The proof path must reuse the same authoritative lineage rule under a race-safe transaction; Assignment alone or the initial root Custody is insufficient after a transfer. |
| Notification submission and receipts | Shared PinMarket Notification capability | No `notifications/` or `notification/` app, URL, service or configured production provider was found. Django email backend is console-only. LOG-786 records Arianet as a provisional technical pilot candidate and Kavenegar as a fallback candidate, not a contracted provider. | **Missing/uncontracted.** No live send, delivery guarantee, provider receipt or external owner acknowledgement is evidenced. |
| DeliveryProof evidence | Logistics | No DeliveryProof model, service, route or delivery-specific test is present in the current tree. | **Missing.** Logistics must own the final proof record, tied to exact Shipment/generation, authority, challenge consumption, current Courier/Custody holder and attributable handoff facts. |
| Orders completion acknowledgement | Orders owns commercial status; Logistics supplies proof reference | `VendorOrder.change_status` requires matching Logistics Custody for `processing → shipped`. The `shipped → completed` transition is allowed by the transition map and has no DeliveryProof lookup/acknowledgement guard. No Logistics proof acknowledgement port is present. | **Missing and acceptance-blocking.** Orders must reject completion without the matching Logistics proof for the exact Shipment and authorization generation. |
| Parent Order aggregation | Orders | The inspected `Order` model has no parent delivery-completion aggregation contract; VendorOrder status is managed independently. | **Not demonstrated.** One completed VendorOrder must not imply completion of a multi-VendorOrder parent Order. |

## 3. Important source details

### 3.1 Recipient snapshot is real, but not a verification claim

The current Orders snapshot builder writes:
- `recipient_first_name` and `recipient_last_name`;
- `recipient_phone`;
- `address_title`, exact free-form `address`;
- optional `latitude` and `longitude`.

The snapshot schema is `pinmarket.vendor-order-fulfillment/v1`. The authorization is bound to a specific VendorOrder generation and hash. Logistics copies the snapshot into the immutable Shipment source facts.

This is sufficient to identify the checkout-time contact/destination data that a future challenge must reference, subject to a stricter nested snapshot validation contract. It does **not** prove that the phone is controlled by the named Recipient, that the Recipient is the buyer, or that a later person has delegate authority. No profile/address-book lookup may replace the pinned snapshot for an existing Shipment.

### 3.2 Delegate authority is a separate missing fact

The approved logical policy requires an explicit grant by the authorized Recipient, scoped to the exact Shipment and final-delivery purpose, attributable and bounded by expiry/revocation/use semantics. A grant is authority only; it is not proof of delivery.

LOG-789 describes a lifecycle design, but it does not supply a current executable source. LOG-804 defers the advanced Recipient-amendment/versioning work beyond V1; it does not turn phone possession or an orderer role into delegate authority. Until a verifiable grant source is identified and accepted, the safe V1 behavior is to support only the designated Recipient and fail closed for an alleged delegate.

### 3.3 Custody lineage is available, but not a DeliveryProof boundary

The current holder is:
1. the Courier referenced by the initial `ShipmentCustody`, if no completed transfer exists; or
2. the receiving Courier of the latest completed `CourierCustodyTransfer`.

The current implementation computes this through the handoff lineage helper. It is not safe for a future proof endpoint to read the original Custody Courier or current Assignment and assume that identity remains the holder. A handoff can change the holder without changing the historical root Custody.

The DeliveryProof design must define how this same lineage is checked atomically with proof creation, including the race where a handoff and a delivery attempt overlap. A lost/UNKNOWN handoff outcome must be reconciled before proof is accepted.

### 3.4 Orders completion remains an explicit cross-domain gate

Orders currently owns the commercial status transition. The existing Custody check protects `processing → shipped`; it does not protect final customer receipt. The future boundary must be narrow:
- Logistics records immutable DeliveryProof for the exact Shipment and generation.
- Logistics provides an authenticated, idempotent acknowledgement/reference.
- Orders validates that reference against the exact VendorOrder authorization generation before accepting `shipped → completed`.
- A mismatched, revoked, stale, missing or UNKNOWN proof must block completion.
- Parent Order completion is an Orders-owned aggregation over every required child VendorOrder/Shipment.

Do not move commercial status ownership into Logistics and do not let an SMS provider or Notification callback complete an Order.

## 4. Prior decisions reused (not reopened)

- **LOG-784:** one FINAL_DELIVERY challenge per Shipment and purpose; guest Recipient allowed; delegate requires explicit verifiable grant; OTP alone is insufficient; authenticated physical Courier must match recognized Custody holder; Orders owns recipient snapshot and commercial status; Logistics owns DeliveryProof.
- **LOG-785:** repository source audit found no verified-phone/OTP capability in Accounts and no Notification app/provider in the inspected baseline; no external owner/route was identified.
- **LOG-786/787:** provider desk review and provider-neutral Identity/Notification contracts; provider candidates are not a provider selection or contract.
- **LOG-789:** logical DelegateGrant lifecycle; no executable source/owner contract.
- **LOG-791..804:** Recipient-amendment source/policy reconciliation; advanced amendment machinery is deferred for V1 by LOG-804.
- **LOG-812:** Orders shipped-to-completed DeliveryProof guard absent; OP-14 remains partial.

These decisions remain historical/active inputs according to their recorded status. LOG-925 does not reopen owner policy, choose a provider, appoint an external owner, or freeze a contract.

## 5. Blocking dependencies before any future DeliveryProof design

| Priority | Required resolution | Required evidence / owner |
|---|---|---|
| P0 | Confirm the authoritative Identity capability boundary and whether Accounts can expose a verified-phone claim with issuer, time and version/reference. | Current source/contract and accountable Identity/Accounts owner acknowledgement. Guest Recipient path must remain possible without an Accounts user. |
| P0 | Identify who can issue and verify the authoritative FINAL_DELIVERY challenge. | Confirm Logistics-owned challenge authority, security contract and source boundary; no SMS-provider OTP endpoint may become the source of truth. |
| P0 | Resolve delegate grant source or explicitly keep V1 delivery limited to the designated Recipient. | A verifiable grant issuer/source and lifecycle contract, or an explicit no-delegate V1 fallback. |
| P0 | Confirm shared Notification owner, internal route, provider contract and delivery/UNKNOWN semantics. | Attributable owner acknowledgement and source/API contract; candidate vendors are not evidence of deployment readiness. |
| P0 | Define the Custody-holder read/serialization boundary for proof time. | Current-holder rule grounded in root Custody + latest completed Transfer; concurrency and UNKNOWN-handoff behavior specified. |
| P0 | Define Logistics-to-Orders proof acknowledgement contract and completion guard. | Orders owner acceptance of exact Shipment/generation matching, idempotency, revocation/mismatch behavior and parent aggregation. |
| P1 | Freeze nested Recipient snapshot validation and privacy allowlist. | Orders source contract + Logistics validation rules; no mutable profile lookup or pre-acceptance PII disclosure. |
| P1 | Define evidence fields, timestamp/location provenance, correction/supersession and retention. | Logistics policy plus privacy/data-retention owner decision; do not invent retention duration or claim GPS as proof. |

**Recommendation:** do not implement a DeliveryProof placeholder while these dependencies are unresolved. If the external shared Identity/Notification source cannot be identified for this release, keep the integration ports provider-neutral and leave final delivery disabled/fail-closed rather than inventing a local SMS sender or treating a phone field as verified.

## 6. Proposed next bounded step

The next focused DeliveryProof design must be a separately scoped task after the P0 owner/source questions above are resolved. LOG-926 is the repository-wide Logistics status audit, not the DeliveryProof design package. A future design must specify:
1. the minimal Logistics DeliveryProof logical record and state transitions;
2. the exact challenge issue/verify/consume contract and recipient/delegate authority input;
3. atomic current-Custody-holder validation and handoff race behavior;
4. the narrow Logistics → Orders proof acknowledgement and `shipped → completed` guard;
5. idempotency, replay, revocation, UNKNOWN and parent aggregation behavior;
6. the focused test matrix, without executing it.

If owner/source evidence is unavailable, that future design task must record the unresolved blocker and stop short of physical schema or implementation.

## 7. Source inventory (main at `61f0507f4504a7e62f4fc749844b6ddac0be17a6`)

| Source | Blob SHA | Why reviewed |
|---|---|---|
| `AGENTS.md` | `912b2083568db96985613e38272d8122c2f823f6` | Repository scope, owner-controlled testing/CI, domain boundaries |
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` | User login identity and UserAddress contact |
| `accounts/views.py` | `00aac653f57379ffe5e7d76bdc0c531f83aca49c` | Existing account routes and operations |
| `accounts/urls.py` | `13daa94d239b8a041bae63fc14753fd696179c33` | No OTP/verification route |
| `FreshMarket/settings.py` | `58f73a893cb087c862207e18add4f1b7cd321a41` | Installed apps and console email backend |
| `orders/services.py` | `d149e6de8becb0ce720b5b245e33054e6f3b3443` | Immutable order-time recipient snapshot builder |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` | VendorOrder status and existing Custody guard |
| `orders/fulfillment_read_port.py` | `a3b3208c503ac1deca6dd6bc6f0566e51fc16be2` | Trusted authorization/snapshot read boundary |
| `logistics/shipments/models.py` | `150ddd5d23f35673b5ae9da24c68cb8224458fd2` | Immutable Shipment source snapshot fields |
| `logistics/shipments/services.py` | `588dc54e40d136aac2e49e114c4b5a9a562946b2` | Snapshot validation and Shipment resolution |
| `logistics/pickup/models.py` | `29d611ca4fc7bce43df4111276f7f83608a62fdf` | Initial Custody and Courier receipt facts |
| `logistics/pickup/handoff_services.py` | `f5088e9182c9d69de35f948c2de542ffcdeef9ad` | Current holder lineage and bilateral handoff |
| `logistics/pickup/handoff_models.py` | `f1382d1782a61b5b5bcbf982cab15c836a40f696` | Transfer/assertion evidence model |
| `logistics/urls.py` | `bdefefc6831ed22ba44fbc0a46472422633d0e83` | Current exposed Logistics routes |
| `LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md` | `c987a84cf45af365ef3838ae7529a7af70c03a23` | Existing provider-neutral logical contract |

## 8. Evidence boundary

- Read-only inspection of current source, repository tree and prior decision records only.
- No tests or CI were run; no workflow was dispatched.
- No Django commands, SQL, database connections, migrations, code, schema, provider calls or external outreach occurred.
- No provider, external owner, verified-phone service or DelegateGrant source was invented or assumed.
- Physical Design Freeze remains **NO**.
- Global Implementation Authorization remains **NO-GO** outside separately approved narrow slices.
- This report is a source/authority preflight, not a claim that the current implementation passes end-to-end acceptance.
