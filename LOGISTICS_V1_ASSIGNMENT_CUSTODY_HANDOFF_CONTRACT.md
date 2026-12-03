# Logistics V1 — Mission, Assignment, Shipment & Courier Custody Handoff Contract

**Session:** 02.58  
**Date:** 2026-11-28  
**Status:** Proposed semantic baseline accepted for continued architecture; not Contract Freeze, Physical Design Freeze, or Implementation Authorization  
**Scope:** V1 customer-order store-to-customer delivery  
**Supersedes:** Open semantic questions F-01, F-02 and F-03 in Session 02.57, subject to later source/runtime proof.

---

## 1. Purpose and governing separation

This contract closes the semantic relationship among Mission, Assignment, Shipment, physical Custody, Delivery Proof and Courier Earning.

The concepts are deliberately distinct:

| Concept | Meaning | Unit / scope |
|---|---|---|
| Shipment | One independently deliverable store-originating parcel/obligation | Per shipment |
| Mission | An operational task coordinating one courier's work, potentially across a batch | Mission |
| Assignment | One courier's accepted commitment to execute a Mission's frozen shipment scope | Mission acceptance, with shipment-level attribution |
| Custody | Proven physical possession/responsibility for a particular Shipment | Per shipment, at a time |
| Delivery Proof | Evidence that one Shipment was delivered to its recipient/authorized representative | Per shipment |
| Earning | Financial entitlement resulting from qualifying delivery under a pinned policy | Per shipment and earning type |

Mission acceptance is not physical pickup. Assignment responsibility is not Custody. Mission completion is not proof that every Shipment in the batch was delivered. Delivery Proof is not by itself proof of valid prior Custody unless the custody chain agrees.

## 2. Assignment scope and immutable Batch manifest

### 2.1 Assignment-to-Mission relationship

- One Assignment represents one Courier's acceptance of one Mission.
- A Mission can contain one or more Shipments.
- Before acceptance, the proposed Mission shipment manifest may be changed by authorized dispatch operations.
- At the instant a Courier's acceptance wins atomically, the Mission's exact Shipment membership becomes immutable for that Assignment.
- Acceptance is all-or-nothing for the frozen manifest. A Courier does not accept only an undisclosed subset of the Mission.
- The accepted Assignment and its frozen manifest provide an independently retrievable acceptance fact for every included Shipment. For each member Shipment, the same Assignment identity, Courier identity and accepted-at fact are attributable at Shipment scope.
- A Shipment's inclusion in a Mission after the Assignment has been accepted is prohibited. Adding work requires a separately accepted Mission/Assignment scope.
- Mission acceptance remains the single atomic winner among competing Courier offers. This contract does not weaken the existing first-valid-acceptance rule.

### 2.2 Why this is not one earning for the whole Mission

The Mission is only a coordination container. Every Shipment retains its own:
- delivery lifecycle and recipient proof;
- custody lineage;
- final Courier attribution;
- qualifying earning decision and idempotency identity.

A batch acceptance creates no Mission-level earning. Partial delivery qualifies only the individually proven delivered Shipments.

### 2.3 Shipment-level policy pinning

- For each Shipment, the first valid accepted Assignment whose frozen manifest contains that Shipment pins the earning policy revision for that Shipment.
- The policy revision, Assignment identity, Courier identity and acceptance time must remain auditable.
- Reassignment, a later Mission, a new attempt or a different Courier never silently changes the pinned revision.
- An accepted Assignment that later ends before pickup still remains the first accepted Assignment for policy pinning; it does not create an earning.
- If the exact first accepted Assignment cannot be established, earning remains PENDING/review. Looking up the currently active policy is not an allowed fallback.

## 3. Sequential Assignment and reassignment

A Shipment may have multiple sequential accepted Assignments over its lifecycle, but must never have overlapping active operational responsibility for the same execution phase.

### 3.1 Reassignment before physical pickup

If the Shipment has not entered Courier Custody:
- the current Assignment must be explicitly closed/withdrawn by an authorized dispatch transition;
- closure reason and actor are auditable;
- the Shipment may then be included in a new Mission and accepted by another Courier;
- the prior Assignment remains historical and continues to be the policy-pinning Assignment if it was the first valid acceptance;
- no Custody transfer or Courier earning is implied by reassignment.

A Courier cannot unilaterally abandon an accepted Assignment. Operational exception/dispatch authority is required.

### 3.2 Reassignment after physical pickup

If the Shipment is already in the Courier's physical Custody:
- changing Mission/Assignment does not transfer physical Custody;
- the current Courier remains the Custody holder until a valid physical handoff, recipient delivery, or authorized return/exception disposition is proven;
- a new Assignment may coordinate the next leg, but the new Courier cannot be treated as Custody holder until the handoff is completed;
- dispatch must not report the Shipment as safely reassigned while its physical Custody is unresolved.

### 3.3 Partial Batch reassignment

If only some Shipments in a Batch require reassignment:
- only those Shipments are selected into a new Mission with a new accepted Assignment;
- the original Assignment remains applicable to the unaffected Shipment members;
- the original Mission may finish its remaining scope independently;
- no member is silently removed from the historical accepted manifest;
- each Shipment's Assignment and Custody history remains independent.

This is a semantic rule; it does not prescribe how membership or history is physically stored.

## 4. Courier-to-Courier physical handoff

Courier-to-Courier handoff is supported in V1 as an explicit, Shipment-scoped operation. It is not implied by reassignment, Mission cancellation, GPS proximity or a courier status change.

### 4.1 Normal handoff proof

For each Shipment transferred:
1. The currently recorded Custody holder (releasing Courier) identifies the exact Shipment and confirms release to the named receiving Courier.
2. The receiving Courier independently confirms physical receipt of that same Shipment.
3. Both confirmations are authenticated, attributable, auditable and bound to the same handoff attempt and Shipment.
4. The system records authoritative server-side ordering/time and retains both assertions and their evidence references.
5. Custody changes only when both sides' valid confirmations reconcile as one completed handoff.

The releasing Courier remains the recorded Custody holder until the handoff completes. A proposed or partially confirmed handoff does not create dual custody and does not transfer responsibility.

A handoff is per Shipment. A Batch handoff must explicitly cover each Shipment; confirming one does not transfer the others.

### 4.2 Failed, disputed or one-sided handoff

- If only one Courier confirms, the handoff remains incomplete and Custody stays with the prior holder.
- If the two assertions disagree on Shipment, receiving Courier, condition, or handoff identity, the handoff is disputed and Custody must not silently move.
- If the releasing Courier is unavailable/incapacitated or cannot confirm, no automatic handoff is inferred. An authorized operational exception requires independently reviewable evidence, a named authority, reason and audit trail; the case remains under review until Custody is authoritatively resolved.
- GPS/location can be supporting evidence but is not, by itself, proof that a physical handoff occurred.
- A Courier cannot create a handoff to themselves, backdate a transfer to bypass an intervening event, or confirm on behalf of the other Courier.

### 4.3 Custody invariant

For each Shipment at any point in its physical lifecycle:
- there is at most one recognized current Custody holder;
- a completed transfer has one releasing holder and one receiving holder;
- no gap is silently filled by assignment state or location inference;
- no overlap is silently accepted;
- unresolved evidence blocks final Courier attribution and earning release.

## 5. Final Delivery Proof and Courier identity

A qualifying final Delivery Proof must be bound to:
- exactly one Shipment;
- the Courier who physically completed the delivery;
- the recipient or V1-authorized representative;
- the Shipment-specific delivery credential/proof path (normally its one-time code);
- authoritative proof time and auditable validation outcome.

At the delivery instant, the Courier named in the proof must be the recognized current Custody holder for that Shipment. The proof must be consistent with the immediately preceding valid Custody lineage.

A Courier identity on a proof, a GPS point, a Mission assignment or a successful OTP in isolation is not sufficient to prove the complete chain. The facts must agree:
1. accepted Assignment history establishes the Courier's operational task;
2. store pickup or a completed Courier-to-Courier handoff establishes physical Custody;
3. no later valid transfer/return/revocation supersedes that Custody before delivery;
4. final proof identifies the same Shipment and the Courier who performed delivery.

A delivery performed by an actor who cannot be reconciled with the recognized Custody holder is not automatically attributed to the assigned Courier. It enters exception/review; the system must not fabricate a Custody transfer after the fact.

Delivery to a V1-authorized representative remains associated with the same Shipment and its recipient-specific proof path; representative delivery does not change Courier attribution.

## 6. Event ordering, duplicate and correction semantics

- Server-recognized ordering and validated transition lineage govern state progression; client timestamps or GPS arrival order alone cannot decide which conflicting assertion wins.
- Occurred-at time and recorded/received time are conceptually distinct. Material delay, offline evidence, or out-of-order arrival that prevents safe ordering is routed to review rather than silently reordered.
- Duplicate submissions are idempotent for the same business operation; they must not create a second Assignment acceptance, Custody transfer, Delivery Proof or earning.
- Conflicting assertions are preserved as evidence and quarantined/reviewed; the latest timestamp does not automatically overwrite an earlier accepted fact.
- Corrections, revocations and supersessions retain the original fact, actor, reason, evidence and authority. Historical Assignment, handoff or proof records are not deleted or rewritten.
- A correction to an operational fact must trigger a controlled reassessment of dependent delivery and earning eligibility. Any financial correction follows the append-only ledger reversal/adjustment policy.

No transport, outbox/inbox, locking, retry schedule, schema or storage mechanism is selected here.

## 7. Courier Earning conformance

The current Courier Finance policy is retained without modification:
- Mission acceptance, Assignment acceptance, arrival, pickup and handoff are not qualifying earning events.
- A valid final Delivery Proof for a Shipment, consistent with its Custody lineage, is the qualifying event for the primary earning.
- The default primary earning belongs to the final delivering Courier.
- Earlier Couriers receive no automatic full earning or split. Multi-Courier allocation requires a separate explicit, versioned policy and is not approved by this contract.
- Each Shipment is evaluated independently, including in Batch and partial-delivery scenarios.
- If Assignment, Custody or final proof lineage is missing, conflicting, late without sufficient evidence, or disputed, earning remains PENDING/review and cannot be released.
- The first valid accepted Assignment in the Shipment's frozen accepted manifest pins the policy revision. Reassignment does not repin it.

## 8. Semantic invariants

| ID | Invariant |
|---|---|
| MCA-01 | One accepted Assignment belongs to exactly one Mission and one Courier. |
| MCA-02 | The Mission's Shipment manifest is immutable at acceptance. |
| MCA-03 | Acceptance applies to the complete frozen manifest; no silent partial acceptance. |
| MCA-04 | Each Shipment in the accepted manifest has a retrievable Shipment-scoped Assignment attribution. |
| MCA-05 | A Shipment's first valid accepted Assignment pins its earning policy revision permanently for that earning lifecycle. |
| MCA-06 | Mission/Assignment acceptance does not itself transfer physical Custody. |
| MCA-07 | A Shipment can have sequential accepted Assignments, but no overlapping active operational responsibility for the same phase. |
| MCA-08 | Reassignment before pickup requires explicit closure; after pickup it does not transfer Custody. |
| MCA-09 | Partial Batch reassignment affects only explicitly selected Shipments and preserves the original manifest/history. |
| MCA-10 | Courier-to-Courier handoff requires authenticated release and receipt confirmations for the same Shipment. |
| MCA-11 | Until a valid handoff completes, the prior recognized Custody holder remains the holder. |
| MCA-12 | At most one recognized current Custody holder exists per Shipment. |
| MCA-13 | Final Delivery Proof must identify the Shipment and physical delivering Courier and agree with Custody at proof time. |
| MCA-14 | A proof/custody mismatch, missing lineage or unresolved conflict blocks earning release. |
| MCA-15 | Duplicate/out-of-order/conflicting facts cannot create duplicate or regressive transitions. |
| MCA-16 | Corrections preserve original facts and lineage; financial corrections use ledger reversal/adjustment. |
| MCA-17 | No automatic earning split is created for previous Couriers. |
| MCA-18 | Each Shipment in a Batch has independent delivery proof, custody lineage and earning outcome. |

## 9. Open operational policy (not blockers to the semantic relationship)

These require later business/operations approval, but do not change the invariants above:
- evidence package and authorized decision-maker for an emergency handoff when one Courier cannot confirm;
- whether and under what controls an offline handoff proof can be accepted;
- operational timeouts and escalation SLA for a pending handoff;
- condition/discrepancy capture at courier-to-courier transfer;
- future multi-Courier earning allocation, if the business model explicitly adopts it.

Until these policies are approved, exceptional handoffs stay under review; no automatic Custody transfer or earning split is permitted.

## 10. Explicit non-decisions and gates

This contract does not select:
- ORM entities, columns, relation cardinalities at the physical level, keys, FKs, indexes or constraints;
- API endpoints, event names/payloads, transport, outbox/inbox or provider;
- PostgreSQL isolation/locking or transaction implementation;
- GPS/geofence thresholds, OTP expiry/rate numbers, or emergency handoff SLA;
- multi-Courier earning split or rates.

**Contract Freeze:** NOT APPROVED pending cross-app review and operation-level proof.  
**Physical Design Freeze:** NOT APPROVED.  
**Implementation Authorization:** NOT APPROVED.  
**Runtime/source conformance and PostgreSQL tests:** NOT RUN.

## 11. Session 02.58 conclusion

The semantic relationship is now defined sufficiently to proceed to cross-app contract reconciliation and operation-level proof design:

- Mission acceptance is atomic for an immutable Batch manifest.
- Assignment is Mission-scoped, while its accepted fact is independently attributable to every Shipment in that manifest.
- Reassignment is sequential and does not rewrite the first accepted Assignment or policy pin.
- Physical Custody changes only through proven store pickup, Courier-to-Courier handoff, authorized return, or recipient delivery.
- Final Delivery Proof must match the recognized Custody holder at delivery time.
- Earning remains per Shipment and is attributed to the final delivering Courier only when the complete chain is valid.

The next gate is to reconcile these rules with the cross-app contracts and define operation-level proof scenarios. No physical schema or implementation is authorized.

## Session 03.25 — Lifecycle Boundary Clarification

See [Session 03.25](LOGISTICS_V1_SESSION_03_25_SHIPMENT_MISSION_ASSIGNMENT_LIFECYCLE_MODEL.md).

Assignment is a Courier's operational commitment to a frozen Mission manifest; it is not the Shipment's delivery lifecycle and never establishes physical possession. Assignment closure/reassignment does not transfer or release Custody. Each Shipment retains its own Custody, delivery/return result and earning attribution even when a Mission batches several Shipments or only a subset is reassigned.

Shipment denotes the VendorOrder fulfillment obligation/generation, not necessarily one physical package. Handling-unit cardinality and any physical split policy remain open. No existing two-sided Courier handoff, recognized-holder, earning or exception rule is weakened.
