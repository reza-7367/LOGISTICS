# Logistics V1 — Return, Inspection and Stock Disposition Contract

**Session:** 02.62  
**Date:** 2026-11-28  
**Status:** Logical ownership and safety contract; Stores/Product owner confirmation and runtime proof outstanding  
**Scope:** V1 return of customer-order goods after dispatch or delivery exception

## 1. Non-negotiable ownership boundary

- Logistics owns the return transport mission, Courier Assignment, physical Custody while in transit, per-Shipment return evidence and Store receipt evidence.
- Stores/Product is the stock authority in the reviewed source baseline. It owns inventory quantity and sellable/non-sellable disposition unless a future, explicit architecture decision assigns this to a dedicated Inventory service.
- Orders owns customer cancellation/refund/commercial order state.
- Logistics must never directly increment/decrement stock, release reservations, mark goods sellable, or infer stock disposition from a cancellation, failed delivery, Courier arrival or return intention.
- Shop Accounting is not involved in stock or Courier Finance ownership.

## 2. Separate return concepts

These facts must not be collapsed into a single "returned" boolean:

1. **Return requested:** authorized business decision to initiate return.
2. **Return authorized:** exact Shipment/item scope and destination approved.
3. **Return in transit:** Logistics has an active return execution.
4. **Courier arrival at Store:** presence assertion only.
5. **Store physical receipt:** authorized Store actor confirms actual parcel/item receipt and condition-at-receipt evidence.
6. **Inspection pending:** Stores/Product has received the goods but has not determined disposition.
7. **Disposition decided:** stock owner decides sellable, damaged, quarantine, supplier return, disposal or other supported state.
8. **Stock adjustment committed:** stock owner acknowledges the authoritative inventory effect.
9. **Commercial refund/cancellation:** Orders/payment domain decision, independent of physical return and stock disposition.

## 3. Return state and Custody

- Return is Shipment-scoped; where item-level return is supported, the exact item/quantity scope must be explicit and independently evidenced.
- A Batch return does not aggregate or transfer unconfirmed Shipments.
- Courier remains recognized holder until Store receipt is validly confirmed or another explicit Custody transfer is proven.
- Courier arrival, geofence, GPS, customer cancellation or a return label does not prove Store receipt.
- Store receipt must identify Shipment, Store, authorized receiving actor, received quantity/parcel scope, event time and discrepancy/condition evidence.
- If received quantity differs from expected quantity, only the physically confirmed scope may be marked received; discrepancy remains open.
- A Store receipt does not itself imply goods are sellable or stock has been restored.

## 4. Stock disposition contract

After physical receipt, Stores/Product (or future explicitly authorized stock owner) independently decides the disposition:
- return to sellable stock;
- damaged/non-sellable;
- quarantine/inspection pending;
- supplier return;
- disposal/write-off;
- partial disposition by item/quantity.

Any stock effect must be an owner-authorized, idempotent stock operation with stable source reference to the return receipt/disposition. Logistics only consumes the acknowledgement/reference if needed for operational closure.

A replay of the same return receipt/disposition must not double-adjust stock. A conflicting quantity, condition or disposition for the same source identity must be rejected or reconciled by the stock owner.

## 5. Cancellation and return safety matrix

| Situation | Logistics result | Stock owner result |
|---|---|---|
| Cancel before physical pickup | Close dispatch work after race reconciliation | Apply its own valid reservation release policy |
| Cancel after Courier pickup | Initiate controlled return/exception; Courier retains Custody | No automatic stock increase |
| Delivery failed, parcel remains with Courier | Record failure and return/retry path | No stock change |
| Courier arrives at Store but no receipt confirmation | Return remains incomplete | No stock change |
| Store confirms partial receipt | Close only received physical scope | Inspect and decide each received scope |
| Store receives damaged goods | Return transport may close | Damaged/quarantine disposition; no sellable increase unless owner approves |
| Store receives all goods, inspection pending | Logistics return complete physically | Stock remains pending inspection |
| Stock owner commits disposition | Logistics may record external disposition reference | Stock owner is authoritative for quantity/status |

## 6. Reconciliation and failure handling

- Timeout after Store may have accepted a return is UNKNOWN until the Store/stock owner reconciles by stable operation identity.
- Logistics must not blindly issue a second stock-affecting command.
- Store receipt and stock disposition are separate acknowledgements.
- A missing stock acknowledgement does not invalidate physical receipt; it leaves disposition reconciliation pending.
- Corrections preserve original receipt and disposition facts. Reversal/adjustment is a new stock-owner operation.
- If return destination changes, the authorized return instruction must be revised before the Courier is redirected; no silent destination overwrite.

## 7. Required proof and audit

Required evidence: return authorization, Shipment/item scope, current Courier Custody, return Assignment, Courier arrival, Store receiving actor, received quantity, discrepancy/condition, disposition decision, stock-owner acknowledgement, source identities and reconciliation history.

Proof mapping: OP-25..OP-29 and OP-34. All remain NOT EXECUTED.

## 8. Open decisions

- Whether V1 return is whole-Shipment only or supports item/quantity partial returns.
- Exact Store receiving role/authorization and evidence requirements.
- Supported condition/disposition vocabulary in Stores/Product.
- Reservation lifecycle before physical pickup and after cancellation.
- Whether stock owner is the existing Stores/Product code or a future Inventory service (no such app was found in the audited source baseline).
- Reconciliation ownership and timeouts.

## 9. Non-authorization

No stock API, event schema, table, FK, ORM, transaction, migration, endpoint, or stock mutation by Logistics is authorized. No automatic restock is permitted by this contract. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.


## 10. Session 02.65 — Return Scope and Owner Boundary Clarification

1. V1 requires a provable physical return and Store receipt before any stock owner may consider a stock disposition. Courier arrival, return authorization and Store receipt are distinct facts.
2. Stores/Product remains the stock authority in the audited baseline. Logistics records transport and custody evidence only; it cannot issue stock increments, release reservations or decide sellability.
3. Whole-Shipment return is the conservative initial operational baseline. Item/quantity partial return is **not approved** until Orders/Stores source capabilities and receiving/inspection semantics are confirmed. A partial physical receipt must be represented as a discrepancy/review, not silently treated as full return.
4. Store receiving actor authority must be checked under Stores ownership and bound to the received Shipment/scope.
5. Whether reservation is released, stock is restored, quarantined or disposed is a Stores/Product decision backed by its own idempotent operation and acknowledgement.
6. Reconciliation timeout after possible Store acceptance remains UNKNOWN; no blind retry of a stock-affecting operation.

Open gates: source-owner confirmation, receiving authority, disposition vocabulary, reservation lifecycle, return granularity approval and OP-25..OP-29/OP-34 proof. No stock API/schema/ORM/Migration or Logistics stock mutation is approved.


## Session 03.08 — Consistency Confirmation (LOG-578)

Return boundaries remain consistent: Orders owns commercial instruction; Logistics owns transport/Custody; Stores owns physical receiving authority, receipt and inspection; Stores/Product owns stock disposition and acknowledgement. Courier arrival is not Store receipt; receipt is not inspection; inspection is not stock mutation. Whole-Shipment return remains the conservative V1 baseline; partial receipt is a discrepancy/review, not an implicit stock restoration. No owner evidence or runtime proof was added; OP-25..29/34 remain NOT EXECUTED.


## Session 03.09 — FacilityHold/Cause and Return Consistency (LOG-579)

A Cause/Hold does not create an Orders return/refund instruction or authorize a destination. Orders commercial instruction, Logistics return transport/Custody, Stores receiving authority/physical receipt/inspection and Stores/Product stock disposition/acknowledgement remain separate. Any return/quarantine/inspection movement needs its own authority and cause-specific compatibility; destination safety is not inferred. UNKNOWN arrival/receipt does not change Cause scope, release Hold or restore stock. No automatic restock or Logistics stock mutation is authorized; OP-25..29/34 remain NOT EXECUTED.

## Session 03.26 — Return Terminality and Finance Non-Propagation

See [Session 03.26](LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md).

Return authorization, return transit, Store physical receipt, inspection, stock disposition/acknowledgement and Orders refund remain distinct facts. Whole-Shipment return remains the conservative V1 baseline; partial physical receipt remains discrepancy/review and does not imply full return or stock restoration.

Courier primary earning is not created by Pickup, failed delivery, cancellation, return authorization, Store receipt or Assignment/Mission closure. Valid final delivery proof with complete Custody lineage is the qualifying event; earning accrues PENDING and requires separate Finance release controls. Post-delivery commercial cancellation/refund does not erase delivery or earning history; any financial reversal/adjustment requires a separately authorized, evidenced Finance operation. Cause/Hold and Finance earning hold do not propagate automatically.
