# Logistics V1 — Store Pickup, Custody and Cancellation Contract

**Session:** 02.61  
**Date:** 2026-11-28  
**Status:** Logical lifecycle contract; operational owner confirmation and runtime proof outstanding  
**Scope:** V1 store-to-customer delivery

## 1. Ownership and terminology

- Stores owns store readiness, store hours and the authority to assert that a specific parcel was handed out by an authorized store actor.
- Logistics owns Courier, Assignment, Shipment execution state and recognized Custody lineage.
- Accounts/Identity authenticates the actor identity; Logistics authorizes the actor's operational role and Shipment scope.
- Orders owns customer cancellation intent and commercial order state.
- A Mission/Assignment is an execution commitment. It is not physical possession.
- Custody is the recognized physical holder of a Shipment. Exactly one current holder is recognized at a time.

## 2. Store pickup is a three-fact operation

The operation has three separately authenticated facts bound to the same Shipment and pickup attempt:

1. Courier arrival at the Store (presence/arrival assertion).
2. Authorized Store actor confirms release/handover of that Shipment.
3. Assigned Courier independently confirms receipt of that Shipment.

Only after all required facts reconcile may Logistics record Store-to-Courier Custody transfer.

Arrival alone, Store handover alone, Courier receipt alone, Mission acceptance, GPS proximity or a notification delivery receipt cannot transfer Custody.

If the store and courier facts disagree on Shipment, actor, Assignment, parcel identity or attempt, the operation is unresolved and must be reviewed. No last-write-wins rule.

## 3. Custody state transitions

| Before | Evidence | After | Prohibited inference |
|---|---|---|---|
| Store recognized holder | Arrival only | Store remains holder | Courier does not hold parcel |
| Store recognized holder | Store release only | Store remains holder / pending | Release is not completed receipt |
| Store recognized holder | Courier receipt only | Store remains holder / disputed | Receipt claim alone is insufficient |
| Store recognized holder | All three valid, matching facts | Assigned Courier becomes holder | No transfer to a different Courier |
| Courier A holder | New Mission accepted by B | A remains holder | Assignment does not transfer parcel |
| Courier A holder | A release + B receipt for same Shipment/handoff | B becomes holder after reconciliation | GPS/arrival alone is insufficient |
| Courier holder | Final valid Delivery Proof by current holder | Customer/authorized recipient becomes terminal recipient | Proof from non-holder is invalid |

For each Shipment, Custody history is append-only. Corrections add superseding/revocation facts with reason, actor and evidence; original facts are retained.

## 4. Assignment and pickup interaction

- Mission manifest freezes at accepted Assignment.
- Each Shipment resolves its Assignment membership and accepted-at fact independently.
- Before pickup, an Assignment may be closed by an authorized operation; closing it does not create earning or Custody transfer.
- After pickup, reassignment requires a custody-safe continuation: current holder remains responsible until valid courier-to-courier handoff, delivery, or a proven return/exception disposition.
- Partial Batch reassignment applies only to selected Shipments. Non-selected Shipments remain under their existing Assignment and Custody histories.
- A Shipment cannot have overlapping active operational responsibility for the same execution phase.

## 5. Cancellation matrix

| Cancellation timing | Orders authority | Logistics action | Custody/stock rule |
|---|---|---|---|
| Before Shipment creation | Orders | No Shipment exists | Stock handling belongs to stock owner |
| After Shipment creation, before Assignment | Orders intent; Logistics closes dispatch work | Close eligible unstarted work after reconciliation | No Custody transfer; Logistics does not alter stock |
| After Assignment, before pickup | Orders intent; Logistics closes Assignment/Mission work | Record closure; preserve Assignment history | No earning or Custody transfer |
| During pickup race | Orders + Logistics reconcile committed facts | Hold in exception/reconciliation until pickup facts resolve | Do not assume parcel stayed at Store or moved to Courier |
| After Store-to-Courier Custody transfer | Orders cancellation intent | Initiate controlled exception/return; do not erase execution | Courier remains holder until proven next transfer |
| After delivery proof | Orders handles commercial cancellation/refund policy | Logistics preserves delivery facts; exception only if authorized | No automatic reverse Custody or earning deletion |

Cancellation is not a physical return. Refund, stock disposition and courier earning reversal are separate decisions owned by their respective domains.

## 6. Failure and exception behavior

- Missing second/third pickup fact: remain pending; retry or operational review.
- Conflicting evidence: disputed state; preserve current recognized holder.
- Actor authentication unavailable: no implicit acceptance; use only an explicitly authorized, evidence-backed emergency process once separately approved.
- Courier unreachable after pickup: Custody does not disappear; controlled search/return/incident procedure is required.
- Customer cancellation after pickup: return instruction must identify Shipment and authorized destination; it does not itself prove return.
- Duplicate identical assertion: idempotent.
- Same operation identity with different content: quarantine.
- Late/out-of-order evidence: reconcile by immutable operation identity and authoritative evidence; never regress Custody silently.

## 7. Required audit facts

For every assertion record: Shipment identity, operation/attempt identity, asserted actor and authenticated identity reference, actor role/authority snapshot, event time and server receipt time, source revision, evidence reference, result, correction/revocation relation and reviewer when applicable. Exact physical storage is deferred.

## 8. Proof mapping

OP-06..OP-19 and OP-25..OP-26. All remain NOT EXECUTED. Concurrency proofs must eventually use independent PostgreSQL connections; this document does not select a lock or transaction design.

## 9. Open decisions

- Store actor authorization source and revocation semantics.
- Exact arrival evidence and acceptable clock-skew treatment.
- Emergency pickup/handoff procedure when one actor cannot authenticate.
- Offline pickup/handoff evidence policy.
- Timeout/SLA and escalation policy for incomplete handoff.
- Final authorized recipient proof and any representative authorization.

## 10. Non-authorization

No endpoint, payload, database model, FK, lock, constraint, index, Migration, API or implementation is approved. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.


## 11. Session 02.65 — Store Actor Authority Clarification

1. Stores is the authority for which actors are associated with a Store and which Store-side actions they may perform.
2. Logistics must not infer handover authority from possession of a Store account, Courier assignment, GPS proximity or a client-supplied role label.
3. A valid Store handover assertion must be authenticated and bound to the relevant Store, Shipment, pickup attempt and action. The authority basis (or immutable reference/revision sufficient to audit it) must be recoverable.
4. If authority is revoked, stale, unavailable or conflicting at assertion time, handover remains pending/review; no Custody transfer is inferred.
5. Exact Stores permission source, revocation ordering, delegated roles, emergency/offline evidence and authority snapshot representation remain open pending source-owner confirmation.

This clarification does not define a cross-app permission API or grant Logistics authority to manage Store staff. OP-06..OP-09 remain NOT EXECUTED; no schema/API/Migration or implementation is authorized.


## 12. Session 03.06 — Operation Authority & Source-Evidence Reconciliation

This addendum is subordinate to the ownership and three-fact Pickup contract above and records the minimum evidence boundary without selecting a cross-app API or physical design.

1. **Courier arrival:** asserted by the authenticated Courier assigned to the exact Shipment/Assignment/Pickup attempt. Logistics owns Courier operational eligibility and records the assertion; GPS/geofence/photo are not independently sufficient.
2. **Store handover:** Stores owns Store actor membership/delegation and action-specific release authority. The assertion must bind the exact Store, Shipment and Pickup attempt and preserve a recoverable authority grant/revision plus effective-time/revocation basis. Account membership or a client-supplied role label is insufficient.
3. **Courier receipt:** asserted independently by the authenticated assigned Courier for the same Shipment, Assignment and Pickup attempt. It is not implied by arrival or Store release.
4. **Custody reconciliation:** all three matching facts are required. Same-content replay converges; conflicting same-identity content is quarantined. Any positive/possibly accepted handover or receipt, unresolved conflict or UNKNOWN command preserves the last recognized Custody fact and blocks a claim of completed pickup or NO_HANDOVER.
5. **Orders cancellation:** Orders must supply an attributable decision for the exact Order/VendorOrder/Shipment scope, immutable source revision, cancellation operation identity, owner-approved effective/cutoff disposition, authority basis and acknowledgement/reconciliation semantics. LOG-482 remains PROPOSED; this addendum does not choose the cutoff or commercial cancellation rights.
6. **Terminal NO_HANDOVER:** a positive terminal Logistics outcome bound to the exact Shipment/Pickup attempt and barrier revision. Missing events, timeout, Courier silence, cancellation intent, or incomplete/contradictory assertions are insufficient. Every potentially accepted Pickup operation must be reconciled and no handover may remain physically uncertain.
7. **Stock boundary:** Stores/Product independently owns and acknowledges any stock/reservation effect. NO_HANDOVER is evidence, not a stock command. Logistics only records correlation and the owner result reference.
8. **Post-Custody cancellation:** controlled exception/whole-Shipment return; recognized Custody and history remain; Store receipt, inspection/disposition and stock effect remain separate.
9. Exact Store permission source, Courier arrival admissibility/clock skew, revocation ordering, terminal adjudication authority, barrier serialization and owner acknowledgements remain OPEN. No emergency/offline override is introduced.
10. OP-06..09, OP-25..26 and OP-34 remain NOT EXECUTED. No API, payload, schema, ORM, constraint, lock, Migration or implementation is approved.

See [Session 03.06](LOGISTICS_V1_SESSION_03_06_OPERATION_AUTHORITY_SOURCE_EVIDENCE_RECONCILIATION.md) and [LOG-576](../../LOGISTICS_DECISION_LOG.md).


## Session 03.08 — Consistency Confirmation (LOG-578)

The review confirms no conflict between the three-fact Pickup rule, cancellation barrier, Custody preservation and independent stock-owner effect. Assigned Courier arrival, Stores-authorized handover and assigned Courier receipt remain separate and must match the same Shipment/Store/Assignment/attempt. NO_HANDOVER remains a positive terminal Logistics result, never an absence-of-event inference or stock command. LOG-482/C-02 remain open/proposed; Stores/Product authority and stock acknowledgement remain unverified. OP-06..09/25..26/34 remain NOT EXECUTED.


## Session 03.09 — FacilityHold/Cause Consistency (LOG-579)

FacilityHold/Cause status does not replace Pickup or Custody proof. The three matching Pickup facts remain mandatory; facility presence, location, relationship change, dispatch, Cause resolution, scope transition or Hold release cannot substitute for them. Conversely, confirmed Pickup/Custody transfer does not itself resolve Cause or release Hold. NO_HANDOVER remains positive, terminal and revision-bound; UNKNOWN remains fail-closed. OP-06..09/25..26/29/34 remain NOT EXECUTED.

## Session 03.26 — Terminal Outcome / Cause-Hold / Finance Boundary

See [Session 03.26](LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md).

The review confirms the existing cancellation/pickup rules remain unchanged. Dispatch closure before Pickup, positive terminal NO_HANDOVER, Pickup/Custody transfer, Delivery, post-Custody cancellation/return and Store receipt are distinct per-Shipment outcomes. NO_HANDOVER requires a positive terminal Logistics adjudication after every potentially accepted Pickup operation is reconciled; timeout, silence, cancellation intent or missing facts are insufficient.

Cause/FacilityHold is an operational restriction anchored to CustodyUnit and applicable Cause scope, not a financial earning hold. Neither Cause/Hold existence nor resolution/release automatically creates or releases an earning hold, deduction, reversal or payout freeze. FacilityHold does not transfer Custody; a physical handoff does not resolve Cause or release Hold. Existing LOG-482/C-02, LOG-557 and owner-evidence gates remain open.
