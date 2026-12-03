# Logistics V1 — Orders, VendorOrder and Shipment Contract

**Session:** 02.60  
**Date:** 2026-11-28  
**Status:** Logical contract baseline; source-owner confirmation and runtime proof outstanding  
**Scope:** V1 customer orders, including multi-store orders

## 1. Ownership

- Orders owns Order, VendorOrder, commercial eligibility, payment/cancellation intent, recipient and destination order snapshots, and order-facing commercial status.
- Stores owns store operational configuration, working hours and preparation defaults.
- Orders owns the immutable order-time preparation commitment snapshot, populated from the applicable Stores configuration and order policy.
- Logistics owns Shipment, Shipment operational lifecycle, Mission, Assignment, Custody, delivery/return proof and Courier Finance.
- Logistics receives typed source references and validated facts. It does not directly mutate Orders or Stores records.

No ORM relationship, FK, shared table or migration dependency is authorized by this contract.

## 2. Shipment creation eligibility

A VendorOrder may produce a Shipment only when Orders has explicitly declared that VendorOrder eligible for fulfillment. Eligibility must be an affirmative, versioned source fact, not inferred by Logistics from payment status, generic processing status, a timer, Store opening hours or a customer-facing Order aggregate.

Minimum semantic eligibility facts:
1. Stable Order ID and VendorOrder ID.
2. Stable source revision / eligibility transition identity.
3. Store ID and immutable delivery destination reference/snapshot.
4. Recipient reference/snapshot sufficient for the selected delivery access policy.
5. Payment/fulfillment eligibility assertion from Orders.
6. Store preparation commitment snapshot or explicit statement that preparation is not yet ready.
7. Cancellation state/revision at the point of eligibility.
8. Currency and delivery-related commercial references only where required by the agreed V1 boundary; Logistics does not recalculate Order totals.

If any mandatory fact is missing, contradictory or stale, Shipment creation is rejected or left pending reconciliation. Logistics must not create a partially authoritative Shipment.

## 3. Idempotent source-to-Shipment identity

- The source identity is the VendorOrder, not the parent Order and not a Mission.
- At most one canonical Shipment may be created for one eligible VendorOrder fulfillment instance.
- Re-delivery of the same eligibility fact returns/resolves to the same Shipment.
- Same source identity with conflicting immutable facts is quarantined for reconciliation; it must not silently overwrite Shipment snapshots.
- A genuinely new fulfillment attempt after a completed cancellation/return is not assumed. It requires an explicit new source revision/attempt identity and an agreed business rule.
- Mission creation/assignment is downstream and cannot be used as the Shipment idempotency key.

## 4. Multi-store semantics

- One Order may contain multiple VendorOrders; each eligible VendorOrder maps to its own Shipment.
- Shipment readiness, pickup, delivery, failure, return, cancellation and proof are independent per Shipment.
- A parent Order status is a commercial aggregate owned by Orders. Logistics reports Shipment outcomes; it does not derive or write the parent Order status.
- A Batch Mission may carry multiple Shipments but never merges their identity, recipient/destination snapshots, Custody, delivery proof or earning.
- Partial readiness and partial delivery are first-class outcomes; one VendorOrder's state cannot advance another's Shipment.

## 5. Preparation and readiness contract

Stores owns preparation defaults and operating-hours configuration. Orders captures the effective commitment for each order/VendorOrder at order acceptance (including configuration revision, promised preparation duration/window and applicable opening/closure interpretation).

Readiness is a distinct operational assertion:
- Store-authorized actor or Store-owned process asserts the specific VendorOrder/Shipment is ready.
- The assertion is scoped to a stable source identity and revision/time.
- Logistics accepts readiness only for the matching Shipment and records it as dispatch eligibility input.
- Ready does not mean Courier assigned, Courier arrived, goods handed over or Custody transferred.
- A later change to Store hours or preparation defaults does not silently rewrite an already accepted order snapshot.
- If the Store cannot meet the commitment, Orders/Store must publish an explicit revised/cancelled/exception fact; Logistics must not infer one.

## 6. Status ownership crosswalk

| Business fact | Owner | Logistics interpretation |
|---|---|---|
| Order paid/eligible | Orders | Gate for Shipment creation |
| VendorOrder eligible for fulfillment | Orders | Create/resolve Shipment |
| Preparation commitment snapshot | Orders, derived from Stores defaults | Operational timing input |
| Store ready for pickup | Stores/authorized Store actor | Dispatch eligibility only |
| Mission accepted | Logistics | Courier commitment; no Custody |
| Pickup Custody transferred | Logistics, from Store + Courier evidence | Physical possession by Courier |
| Delivered / delivery failed / returned | Logistics | Shipment outcome fact for Orders |
| Parent Order completed/cancelled/refunded | Orders | Never directly set by Logistics |

No raw status-string coupling is approved. A later integration contract must use explicit semantic transitions and versioned identities.

## 7. Cancellation race and ordering

- Cancellation intent is owned by Orders.
- Before physical Store-to-Courier Custody transfer, cancellation may close unpicked operational work once Logistics has reconciled that no pickup transfer exists.
- After physical transfer, cancellation is a request to initiate a controlled exception/return path; it does not erase the Shipment, Assignment or Custody facts.
- If cancellation and pickup assertions race, the outcome must be reconciled against the authoritative committed facts. Neither side may assume the other's event did not occur.
- Until the race is resolved, Shipment remains in a non-terminal exception/reconciliation state; no automatic stock restoration or delivery earning is permitted.

## 8. Required acknowledgements and recovery

- Shipment creation acknowledgement includes the stable Shipment reference and source identity.
- Readiness acknowledgement confirms the exact Shipment/revision accepted.
- Shipment outcome acknowledgement to Orders identifies Shipment, source VendorOrder, outcome revision and proof/exception reference.
- A timeout after possible acceptance is UNKNOWN; retry uses the same stable operation identity and must reconcile, not create another Shipment.
- Duplicate identical messages are idempotent. Conflicting messages for the same source revision are quarantined and audited.
- Out-of-order source revisions cannot regress authoritative state.

## 9. Open decisions before Contract Freeze

1. Exact Orders owner command/event and authorization boundary.
2. Exact preparation snapshot fields and whether snapshot is at Order or VendorOrder granularity (recommended: VendorOrder-level where store commitments differ).
3. Exact source revision and idempotency identity generation.
4. Re-fulfillment after cancellation/return semantics.
5. Owner-approved status transition mapping and acknowledgement/reconciliation SLA.
6. Source/runtime proof of payment and cancellation race behavior.

## 10. Proof mapping

Required proof scenarios: OP-01..OP-05, OP-25..OP-26, OP-34. All remain NOT EXECUTED.

## 11. Non-authorization

This contract does not approve API paths, payload schemas, broker/transport, ORM, FK, schema, constraints, indexes, lock strategy, migrations, provider selection or code. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.


## 12. Session 02.65 — Preparation Snapshot and Fulfillment Generation Clarification

### Binding semantic clarification

1. Preparation commitment is captured immutably at **VendorOrder scope** at order acceptance/creation, because different Store segments may have different preparation commitments. Stores owns the default configuration and working-hours facts; Orders owns the commercial order-time snapshot; Logistics consumes the snapshot and does not recalculate it from current Store settings.
2. A retry for the same authorized VendorOrder fulfillment generation resolves to the same canonical Shipment. It must not create a second Shipment.
3. Cancellation, return, timeout, delivery failure or a replay does not itself authorize a new Shipment.
4. Re-fulfillment requires an explicit Orders-owned authorization after the prior generation has been reconciled to a terminal/eligible outcome. The new generation receives a distinct source identity while the prior Shipment and its history remain immutable.
5. Until Orders supplies and confirms the exact generation identity and authorization command, this remains a semantic rule only; no generation field, API, event, schema or migration is selected.

### Proof and owner gates

- Orders/Stores must confirm snapshot timing, fields, source revision and Store configuration provenance.
- Prove same-generation retry idempotency and conflicting-generation quarantine.
- Prove that cancellation/return cannot implicitly create a replacement Shipment.
- OP-01..OP-05 and OP-25..OP-26 remain NOT EXECUTED.

No API, ORM, FK, schema, index, constraint, lock strategy, Migration, Contract Freeze or Implementation Authorization is approved.


## Session 03.08 — Consistency Confirmation (LOG-578)

The reviewed Orders-owned eligibility/generation and cancellation/return decisions remain separate from Logistics-owned canonical Shipment and execution outcomes. Same-generation retry, conflict quarantine, sibling isolation and UNKNOWN reconciliation remain consistent with owner-evidence requirements. No owner-approved source revision, command, generation identity or versioned interface has been received; this is a logical consistency confirmation only. OP-01..05/25..26/34 remain NOT EXECUTED; Contract Freeze remains NOT APPROVED.

## Session 03.25 — Shipment Identity and Operational Lifecycle Precedence

See [Session 03.25 — Shipment, Mission, Assignment and Custody Lifecycle Model](LOGISTICS_V1_SESSION_03_25_SHIPMENT_MISSION_ASSIGNMENT_LIFECYCLE_MODEL.md).

For V1, Shipment is the canonical Logistics fulfillment obligation created from one explicitly authorized VendorOrder fulfillment generation. It is not the parent Order, Mission, Assignment, physical parcel count or stock ledger. A Shipment may require one or more physical handling units/packages; physical cardinality and representation remain unselected. Package split, retry, reassignment, return or cancellation does not itself create a new Shipment.

Shipment operational lifecycle is evaluated through orthogonal dimensions: fulfillment authorization, preparation/dispatch eligibility, execution coordination, Pickup/Custody, Delivery, Return and exception/reconciliation. No single universal status may collapse these facts. Mission/Assignment and Custody remain separate lifecycles; parent Order completion/cancellation/refund remains Orders-owned. See Session 03.25 for milestone guards, multi-Store isolation and non-decisions.
