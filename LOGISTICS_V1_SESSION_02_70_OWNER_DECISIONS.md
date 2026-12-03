# Logistics V1 — Session 02.70 Owner Decisions and Architecture Disposition

- Date: 2026-11-28
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Authority: explicit product-owner approval in the current ChatGPT session
- Scope: OD-01..OD-05 and OD-08
- Product/Logistics code changed: NO
- Tests executed: NO

## 1. Approved owner decisions

The product owner approved OD-01 through OD-05 and OD-08 at the logical/business level, including the additional safeguards below. Approval does not authorize changes to PM source, ORM, API, schema, FK, index, constraint, Migration or implementation.

| ID | Decision | Approved disposition |
|---|---|---|
| OD-01 | Checkout outside Store hours / `deliver_at_opening` | An order need not be rejected solely because the Store is outside scheduled hours. Preparation must be deferred and calculated against the actual Store schedule, including overnight shifts and exceptional/manual closure. If no valid opening window can be resolved, fail closed rather than inventing a commitment or ETA. |
| OD-02 | Immutable preparation snapshot | Capture a per-VendorOrder snapshot at order authorization: preparation duration/target, deferral-to-opening choice, relevant timezone and calculated instant, source configuration revision and snapshot timestamp. Later Store setting changes must not rewrite an existing commitment. |
| OD-03 | Fulfillment eligibility source fact | Logistics eligibility requires an explicit, authoritative, idempotent Orders fact after payment and all required order/vendor conditions are satisfied. Generic statuses such as `paid`, `processing` or `shipped` are not sufficient authorization or custody proof. |
| OD-04 | Store actor permissions | Permissions are action-specific. Active membership and actual authority must be revalidated at execution. Readiness authorization and cancellation require MANAGER/actual OWNER authority. STAFF may confirm physical handover only with explicit Store-owner delegation, bound to the relevant Shipment and assigned Courier. |
| OD-05 | Cancellation and stock | Before physical handover/custody transfer, stock restoration is allowed only after an atomic check proves no handover/custody transfer occurred. After pickup, cancellation must not automatically restore sellable stock; physical return, Store receipt, inspection and explicit Stores/Product disposition are required first. |
| OD-08 | Return receiving and stock disposition | Logistics owns return transport and custody evidence. Stores/Product owns physical receipt, inspection and stock disposition. Returned goods are not sellable merely because they reached the Store; they remain unavailable until inspection and explicit disposition authorize the stock treatment. |

## 2. Additional safeguards

1. OD-01 schedule calculation must handle overnight shifts and exceptional/manual closure. If no valid opening window can be resolved, the system must not invent an ETA or commitment.
2. OD-05/OD-08 distinguish physical return, Store receipt, inspection and return-to-sellable-stock as separate facts. Cancellation, failed delivery, courier return status or Store arrival alone must not increase sellable stock.
3. The V1 whole-Shipment return baseline remains unchanged; partial-Shipment returns are not approved by this decision.

## 3. Explicitly unresolved decisions

| ID | Subject | Status | Required next evidence |
|---|---|---|---|
| OD-06 | Recipient Identity / verified phone / OTP owner and provider | NOT IDENTIFIED — OPEN | Identify the accountable owner and deployed provider/capability, or prepare a separately approved bounded architecture proposal. Do not assume SMS or verified-phone capability exists. |
| OD-07 | Notification owner and provider | NOT IDENTIFIED — OPEN | Identify the accountable owner and production provider, including delivery receipt, retry and unknown-outcome semantics; otherwise prepare a separately approved architecture proposal. |

No new Identity/OTP or Notification service is authorized by this decision record.

## 4. Cross-app gates

- The owner-policy portion of P0-01, P0-02, P0-03 and P0-06 is DECIDED.
- Source implementation/conformance and runtime proof for those packages remain OPEN.
- OD-04 establishes the intended permission rule; implementation in an owning product repository requires a separately authorized plan and verification.
- OD-06 and OD-07 remain P0 blockers for recipient access and required notification flows.
- P0-04/P0-05 remain OPEN; P1-01 Store-nominated Courier and P1-02 road routing/GPS/stale/privacy remain OPEN.
- Support remains DEFERRED. OP-01..OP-34 remain NOT EXECUTED.
- Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.

## 5. Repository boundary

This session updates documentation only in the independent Logistics repository. It does not modify either PM repository, product code, database structures, APIs, migrations, provider integrations or local files. Future implementation in an owning product repository requires separate explicit authorization.

**Session 02.70 conclusion:** six owner decisions are approved at the logical/business level; Identity/OTP and Notification ownership remain unidentified. Source/runtime closure is the next task; physical design and implementation remain unauthorized.


## 6. Repository boundary clarification (Session 02.72)

All future Logistics source inspection, architecture, evidence, implementation and Git operations use only `reza-bagheri66/LOGISTICS@main`. This repository is the sole source of truth. The decisions in this document remain unchanged; this clarification changes no product policy and grants no implementation authority.
