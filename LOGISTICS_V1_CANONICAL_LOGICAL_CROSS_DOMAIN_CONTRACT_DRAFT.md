> **CURRENT GATE OVERLAY — Session 04.26 / LOG-672 (2026-11-30):** This matrix's earlier sections are historical readiness classifications. Current authoritative status: PS-01 logical structure **APPROVED/CLOSED** (LOG-667); Contract Freeze **NO-GO**; Physical Design Freeze **NO-GO**; Implementation Authorization **NOT APPROVED**. ORD-SC-01..05 and STR-SC-01..07 remain OPEN; Product post-dispatch stock correction is NOT IMPLEMENTED/NOT PROVEN; PE-01/02 partial, PE-03/05 partial observations, PE-04 and PE-06..08 open, PE-09 owner target approved but runtime conformance open; D-ID/D-NOT blocking P0; P1-01/P1-02/payout feature-gated; privacy/security/legal approvals open; OP-01..OP-35 NOT EXECUTED; FH-C/FH-F NOT RUN. Use [Session 04.26](LOGISTICS_V1_SESSION_04_26_ONE_TIME_CLOSURE_EXECUTION_PLAN.md) as the sole closure sequence. Do not repeat completed reviews absent material new evidence.

# PinMarket Logistics V1 — Canonical Logical Cross-Domain Contract (DRAFT)

- **Document:** Canonical logical contract between Product, Orders, Stores, Identity, Logistics, Fleet Operations, Stock Ownership and Finance
- **Session:** 04.00
- **Decision record:** LOG-640
- **Date:** 2026-11-30
- **Repository / branch:** `reza-bagheri66/LOGISTICS` / `main`
- **Status:** **DRAFT — NOT BINDING — NOT FROZEN**
- **Contract version:** `DRAFT-0.1` (working identifier only; not an effective release)
- **Effective version/date for scoped Product-policy supersession:** **UNSET — must be explicitly populated in an approved shared contract release**
- **Scope:** New PinMarket Logistics V1 only

> This document consolidates owner-approved logical policy. It is not an API specification, database schema, event catalogue, implementation plan, legal opinion, provider contract or evidence that another repository or external party has accepted it. It does not authorize implementation.

## 1. Purpose, scope and interpretation

This contract defines the logical responsibilities and cross-domain invariants for V1 delivery of store orders placed by buyers through PinMarket. PinMarket provides the marketplace interface connecting buyers and stores. Logistics coordinates delivery; it does not become the owner of the underlying commercial order or the store's inventory.

A Parent Order may contain VendorOrders for multiple Stores. Each authorized VendorOrder fulfillment generation has its own Shipment identity. Shipment identity is not merged merely because multiple Shipments are transported together, share a Mission, use one Courier, or are represented together in a customer tracking experience.

V1 prioritizes Store-to-customer delivery. Wholesaler-to-Store delivery is outside this V1 contract and may be considered later under a separately approved scope.

### 1.1 Normative language

- **MUST / MUST NOT** states an approved V1 invariant.
- **SHOULD** states a default policy that may be departed from only through an explicitly authorized and recorded exception.
- **OPEN / DEFERRED** identifies a matter not settled by this draft.
- A logical rule does not imply a technical mechanism has been selected or implemented.

### 1.2 Source precedence

For the new Logistics V1 scope, this contract draft consolidates the latest explicit owner decisions recorded in Sessions 03.88–03.99 and LOG-628–LOG-639. The corresponding session records and decision log remain the decision history. If a wording conflict is found, the explicit approved decision record prevails until this contract is reconciled and approved as a shared version.

The older Store-managed-only Product delivery policy remains preserved as historical evidence. Its supersession for new Logistics V1 is approved as owner policy, but takes effect only from the effective contract version/date explicitly filled into an approved shared Product/Orders–Logistics contract. That field is intentionally unset in this draft. No retroactive change is implied.

## 2. Domain authority map

| Domain / role | Authoritative responsibility | Explicit boundary |
|---|---|---|
| Product | Marketplace product policy, buyer-facing experience and shared contract governance | UI state, payment presentation, readiness display or tracking presentation does not itself authorize fulfillment or change domain-owned facts. |
| Orders | Parent Order and VendorOrder commercial lifecycle; buyer/recipient and destination authority; fulfillment authorization and commercial cancellation/revocation | Orders does not assign Couriers, operate Missions or attest physical Custody. |
| Stores | Store operating facts; preparation; physical package readiness and handover; physical return receipt and inspection | Store readiness does not itself authorize a Shipment; receipt is not inspection or stock disposition. |
| Identity | PinMarket-recognized identity and the authoritative identity/relationship facts needed to establish an authorized buyer, recipient, delegate or Courier | An account or application alone does not grant Courier admission, operational activation or authority to receive a particular Shipment. |
| Logistics | Shipment, Mission, Assignment, operational eligibility, dispatch, delivery coordination, Custody lineage, operational proof and physical return/recovery coordination | Logistics does not own commercial cancellation/refund, Store inventory disposition or Finance posting. |
| Fleet Operations | Bounded, delegated and auditable operational intervention within Logistics authority | Cannot bypass Orders authorization, eligibility, physical Custody evidence, valid final proof or commercial/financial authority. |
| Stock Owner | Inventory disposition after the relevant physical receipt/inspection evidence | Does not infer disposition from Logistics status, return initiation or Store receipt alone. |
| Finance | Monetary recognition, posting, adjustment, refund, commission and settlement decisions within approved financial policy | Operational events do not automatically create, reverse or settle monetary entries. |

The same central PinMarket owner coordinates and approves cross-domain product decisions. This does not collapse the responsibilities above: each decision and fact remains attributable to its domain. External legal, regulatory, insurance, identity-source, payment-provider and settlement facts still require evidence from their authoritative sources where applicable.

## 3. Core logical entities and relationships

### 3.1 Parent Order and VendorOrder

- Parent Order represents the buyer's commercial purchase across one or more Stores.
- Each VendorOrder represents the commercial portion attributable to one Store.
- Orders owns the commercial status and fulfillment authorization of each relevant VendorOrder.
- A multi-Store Parent Order does not become one indivisible Logistics Shipment.

### 3.2 Fulfillment authorization and Shipment

- Each Shipment represents one Orders-authorized full-scope fulfillment generation for a specific VendorOrder.
- Orders MUST explicitly authorize the relevant generation. Payment success, UI readiness, Store preparation status, an existing Mission or a Logistics decision MUST NOT be interpreted as implicit authorization.
- Logistics evaluates operational eligibility separately after valid authorization.
- Retry, redelivery, Courier replacement and Mission reassignment remain within the same Shipment generation unless Orders explicitly authorizes a genuinely new fulfillment generation with immutable lineage and supersession.
- Physical packages are subordinate handling units; their count does not define Shipment identity.
- A new Shipment generation is not a casual retry mechanism and MUST have explicit Orders authorization.

### 3.3 Mission

- A Mission coordinates a fixed manifest of one or more Shipments.
- Mission grouping is an operational optimization only. It MUST NOT merge Shipment identities, commercial ownership, recipient/destination authority, delivery proof, Custody lineage or earning attribution.
- One Mission may be served by one Courier or, where operationally required, multiple Couriers and coordinated work.
- A Mission's manifest is fixed for the relevant manifest version. A material change requires controlled reevaluation and traceability; it must not silently rewrite the historical manifest.

### 3.4 Assignment

- Assignment records the responsibility of a Courier for a defined scope of work against a Mission/manifest version.
- Offer, offer delivery, acceptance, Assignment, Mission progression, Shipment outcome and Custody are separate concepts and facts.
- For a given responsibility scope and manifest version, there may be only one accepted active Assignment at a time.
- Concurrent offer acceptances must resolve to one authoritative winner. Ranking or proximity does not make an ineligible Courier eligible and does not itself create an Assignment.

### 3.5 Custody

- Custody records physical possession/control of the relevant package or Shipment scope and the evidenced transitions between custodians.
- Assignment does not establish physical possession. Assignment creation, replacement or closure alone MUST NOT transfer Custody.
- Store-to-Courier handover requires the applicable physical handover evidence.
- After Pickup, a Courier change requires an evidenced physical handoff or controlled recovery with linked Custody lineage. A status change, managerial approval or new Assignment alone is insufficient.
- Custody lineage must remain continuous, attributable and reconcilable across all relevant handovers.

## 4. Fulfillment-to-delivery lifecycle

The logical sequence is:

1. **Commercial order exists:** Orders maintains Parent Order and its VendorOrders, buyer, authorized recipient/delegate and destination facts.
2. **Store preparation:** Stores performs preparation under its own operating rules and provides the relevant preparation/readiness facts. Preparation duration and weekly hours are Store-owned source facts read by Logistics; Logistics must not silently invent them.
3. **Explicit fulfillment authorization:** Orders authorizes the full-scope fulfillment generation for the VendorOrder. Logistics cannot create this authority.
4. **Shipment established:** Logistics recognizes the authorized Shipment generation and preserves its lineage to the VendorOrder and authorization revision.
5. **Operational eligibility:** Logistics evaluates Courier admission/activation, vehicle qualification, Mission-specific eligibility, goods compatibility, capacity, geography, operating hours and other approved constraints. Missing, stale, contradictory or UNKNOWN required facts fail closed.
6. **Dispatch offer and acceptance:** Logistics selects eligible candidates and issues Mission offers. A Courier must explicitly accept. Offer delivery/ranking is not Assignment. Concurrent acceptances resolve to one winner for the applicable scope.
7. **Assignment and Mission execution:** Logistics records the accepted responsibility and coordinates the fixed manifest. Fleet Operations may intervene only within delegated, auditable limits.
8. **Store arrival and handover:** Courier arrival assertion and Store package handover are distinct. Arrival does not establish package receipt. Custody begins/transfers only on the applicable handover evidence.
9. **In-transit tracking:** Buyer and authorized recipient may see scoped tracking for the relevant order/Shipments. A consolidated view must preserve per-Store Shipment and per-Mission distinctions.
10. **Final delivery:** Courier submits the required delivery proof bound to the authorized recipient and destination for the relevant Shipment generation. GPS, Courier button, arrival, Assignment completion or Mission closure alone is insufficient.
11. **Commercial outcome:** Orders alone controls Parent Order/VendorOrder commercial status and any commercial cancellation/refund decision.
12. **Financial outcome:** Finance independently determines whether Courier earning, platform commission, customer charge/refund, Store subsidy or adjustment is recognized and posted under approved policy.

This is a logical ordering, not a prescribed technical workflow or promise that every step is represented by a separate software screen or service.

## 5. Multi-Store and multi-Courier coordination

- A multi-Store Parent Order produces distinct VendorOrders and, after authorization, distinct Shipment generations.
- Logistics may group several Shipments in one Mission if the complete manifest is eligible and operationally feasible.
- A single Courier may serve multiple Shipments in one Mission; alternatively, multiple Couriers may coordinate the delivery where required by distance, timing, customer wait or operational constraints.
- Grouping must not collapse Shipment-level authorization, package custody, recipient/destination binding, proof, status authority or earning attribution.
- Tracking may provide a unified buyer experience but must make each relevant Store Shipment and Mission status distinguishable.
- No road distance, ETA, capacity or feasibility value may be invented from straight-line distance, GPS proximity, stop count or an unverified assumption. A routing/measurement source and its rules must be established separately before such values can be relied upon.

## 6. Courier model, admission and eligibility

- V1 supports PinMarket-managed Couriers and Store-introduced Couriers.
- A Store-introduced Courier must have PinMarket-recognized identity and pass the same Logistics admission, verification, activation, vehicle qualification and Mission-specific eligibility controls required for the applicable work.
- Application or account creation alone does not create Courier status, admission, activation or dispatch eligibility.
- V1 transport modes approved for operational scope are motorcycle and car. Bicycle/cargo bicycle is excluded from V1 operations and reserved for possible future scope.
- Vehicle registration, vehicle qualification and Mission-specific eligibility are separate.
- Motorcycle and car capacity must not be treated as identical.
- Required evidence must be source-backed, attributable, revision-aware and effective/expiry/revocation-aware. Reconciliation time does not extend the validity of an underlying fact.
- Missing, stale, contradictory, revoked or UNKNOWN required evidence fails closed.
- Admission or activation does not guarantee eligibility for every Mission.
- Ranking cannot override eligibility.

Exact documentary requirements, legal thresholds, insurance/inspection rules, numerical capacity, service geography, hours, availability freshness, SLA and external source/provider remain OPEN pending authoritative evidence and later design.

## 7. Replacement, incident and Fleet Operations authority

- Fleet Operations authority is bounded, delegated and auditable. It may inspect, contact, record evidence, propose or initiate an expressly approved operational replacement/recovery action within its delegation.
- Fleet Operations cannot bypass Orders authorization, eligibility, required proof, physical Custody, commercial cancellation/refund or Finance authority.
- A Courier unable to continue reports an incident. Logistics assesses the actual location, package Custody, Mission state and evidence. The report alone does not release the Mission or transfer Custody.
- Before Pickup, replacement requires definitive `NO_HANDOVER` for the same Pickup operation. If the result is UNKNOWN after a possible side effect, reconcile the original operation identity before any new action.
- After Pickup, replacement requires evidenced physical handover or controlled recovery and linked Custody lineage. Assignment change alone cannot transfer Custody.
- A material change in active-Mission eligibility triggers explicit cause-specific review and recovery assessment. There is no universal automatic stop, cancellation, reassignment or notification rule in this contract.
- Replacing a Courier MUST NOT create an additional charge to the customer solely because of the replacement.
- Detailed delegation matrix, escalation, safety procedures, active Mission response and exception playbooks remain deferred.

## 8. Cancellation, operational abort, failed delivery and return

These are distinct operations with distinct authorities; they are not one cascading command.

### 8.1 Commercial cancellation or fulfillment revocation

- Orders is the sole authority for commercial cancellation/revocation of Parent Order or VendorOrder and the relevant fulfillment authorization.
- Logistics receives/reconciles the authorized commercial decision and determines its operational consequences within Logistics authority.
- A Logistics operational state cannot itself cancel the commercial order.

### 8.2 Logistics operational abort/stop/closure

- Logistics owns operational abort, stop, Mission closure and delivery/recovery coordination within the scope authorized to it.
- An operational abort does not itself cancel the Parent Order/VendorOrder, release stock, refund the customer or reverse Finance entries.
- Cancellation is constrained by the approved physical barrier: it is not an arbitrary action after physical handover. Before-Pickup replacement or release requires definitive `NO_HANDOVER` for the same Pickup operation.

### 8.3 Failed delivery and recovery

- Failed delivery alone does not cancel the order, return goods, correct inventory or create a monetary entitlement.
- After Pickup, Custody must remain accounted for continuously through controlled continuation, handoff, recovery or return.
- UNKNOWN physical outcome requires reconciliation; it must not be interpreted as successful delivery, safe release or permission to abandon the goods.

### 8.4 Return and receipt

The V1 normal return baseline is the whole Shipment. The responsibilities are separate:

1. Logistics coordinates the return journey and physical Custody.
2. Stores attests physical receipt of the returned goods.
3. Stores performs inspection and records the relevant condition/discrepancy.
4. Stock Owner decides inventory disposition.
5. Orders decides commercial cancellation/refund outcome.
6. Finance determines monetary postings and adjustments.

Store receipt is not Store inspection. Inspection is not stock disposition. None of these automatically implies customer refund, Courier earning reversal or commission reversal. Partial receipt/discrepancy handling remains subject to controlled review and must not silently redefine the whole-Shipment return baseline.

## 9. Recipient, contact, tracking and delivery proof

- Buyer and recipient may be different people. Orders/Identity authority determines the authorized recipient and any permitted delegate for the relevant Shipment and destination.
- A final proof must be bound to the authorized recipient, destination and relevant Shipment generation.
- Delivery code is the primary V1 final proof method. The code process must be scoped to the authorized delivery context; exact issuance, secrecy, expiry, retry and recovery mechanics are deferred to technical/security design.
- GPS, Courier self-attestation, Mission completion, status transition or a generic image alone does not replace the required recipient-/destination-bound proof.
- Contact may use direct calling only when selected/permitted, or PinMarket relay without disclosing the underlying phone number. The customer's selected permitted method governs.
- Buyer and authorized recipient receive appropriately scoped tracking for the relevant order. Multi-Store Shipments and multiple Missions must remain distinguishable.
- Contact, precise location, delivery codes and proof evidence require purpose-specific access and retention rules. No universal retention duration is invented here.
- Evidence corrections or challenges are append-only and linked to original evidence. They do not overwrite history and do not automatically change Order status, Custody, earning, payout, refund or commission.
- The domain with authority over the affected fact determines its correction's effect.

Privacy/legal basis, access roles, consent/notice, data minimization, retention schedules, location precision, code lifecycle, proof dispute procedure and external compliance evidence remain OPEN.

## 10. Monetary boundaries

The following values and decisions are independent and MUST NOT be derived from one another without an explicitly approved formula:

1. Customer logistics charge.
2. Store-funded logistics subsidy/discount.
3. PinMarket commission/revenue.
4. Courier earning.

- A Store may subsidize logistics cost as an approved discount/option; the subsidy remains distinct from the customer's charge and the Courier's earning.
- PinMarket commission from the Courier is planned, but no rate or calculation is selected in this contract.
- Main Courier earning eligibility arises only after valid final proof bound to the authorized recipient/destination for the relevant Shipment generation and complete, valid, reconciled Custody lineage.
- Offer, acceptance, Assignment, Mission start, arrival, Pickup or partial work alone does not accrue the main delivery earning.
- Default main earning attribution is to the final delivering Courier with valid final proof and Custody lineage.
- **No separate waiting, abort, recovery or partial-work compensation category exists in V1 for earlier Couriers.** No automatic split of the main earning is permitted.
- Any future separate compensation requires a new, explicit policy defining eligible events, evidence, payer, calculation, limits, authorization and Finance posting.
- Customer refund/charge adjustment, Courier earning adjustment and PinMarket commission reversal are separate Finance-authorized operations.
- Failure, cancellation, return, Store receipt/inspection, proof correction or Mission closure does not automatically refund or reverse any monetary value.
- Finance owns monetary recognition, posting, adjustment and settlement. Logistics supplies attributable operational evidence but does not post money.

Rates, tax treatment, payer rules, formulas, rounding, payout timing, settlement provider, fees, invoice treatment and dispute accounting remain OPEN pending Finance and external evidence.

## 11. UNKNOWN outcomes, idempotency and reconciliation principles

These principles are approved at logical level; operation-specific technical mechanisms are deferred.

- An UNKNOWN result after a possible side effect is neither approval nor proof of failure and is never permission to create an independent retry.
- Reconciliation MUST use the original operation identity and its authoritative source/revision. A retry or recovery must not accidentally duplicate a physical handover, Assignment, return, refund or posting.
- The responsible domain reconciles its own fact and reports the attributable result to affected domains.
- Orders reconciles commercial authorization/cancellation; Logistics reconciles dispatch, Assignment, Mission, Pickup, Custody and delivery operations; Stores reconciles preparation, handover, receipt and inspection; Stock Owner reconciles inventory disposition; Finance reconciles monetary operations.
- Cross-domain state must not be inferred from a neighboring domain's status. In particular, UI state, payment status, Store readiness, Mission closure or a Logistics status does not substitute for Orders authorization or Finance posting.
- Conflicting, missing, stale or superseded source facts remain unresolved until reconciled by their authoritative owner. Fail closed where eligibility, authorization, custody or proof depends on the fact.
- Historical evidence is append-only where correction/challenge rules require it. Corrections link to original facts and preserve revision lineage.

No specific transport protocol, transaction boundary, event delivery guarantee, retry schedule, lock, idempotency key format, timeout, queue, API or database mechanism is selected here.

## 12. Source authority, revisions and effective time

- Every cross-domain fact relied upon for authorization, eligibility, recipient, destination, physical handover, proof or money must have an identifiable authoritative domain/source.
- Source facts must be attributable and revision-aware; where validity is time-bound, effective, expiry, revocation and supersession semantics must be preserved.
- A newer observation/reconciliation timestamp does not automatically make an expired or revoked source fact valid.
- Late-arriving older revisions must not silently overwrite a newer accepted revision.
- A material source change may require reevaluation of affected active operations, but the response is cause-specific; this contract does not invent a universal automatic stop/cancel/reassign behavior.
- Exact source owners, revision identifiers, conflict resolution and reconciliation guarantees must be documented in the relevant shared domain contracts before technical freeze.

## 13. Versioning and cross-repository change control

- This contract is intended to be a shared, versioned Product/Orders–Logistics logical contract, with linked domain obligations for Stores, Identity, Fleet Operations, Stock Owner and Finance.
- No affected domain contract may be silently changed or unilaterally reinterpreted. A change must identify affected domains, rationale, source/evidence, compatibility and effective boundary, and must be explicitly accepted by the central owner in each affected domain capacity.
- The old Store-managed-only Product policy remains historical. Its scoped supersession for new Logistics V1 takes effect only from the explicitly approved contract release boundary:
  - **Effective contract version:** UNSET
  - **Effective date/time:** UNSET
  - **Approval/reference for shared Product/Orders–Logistics release:** PENDING
- Until these fields are populated and the shared contract is approved, this draft must not be treated as binding evidence that the historical policy has been operationally superseded.
- No retroactive application to historical orders, prior releases or unrelated product scopes.
- Cross-repository documentation alignment must follow the relevant repository workflow. This Logistics record does not authorize a silent edit to Product or Orders repositories.

## 14. Approved policy versus deferred work

### 14.1 Approved policy consolidated here

- V1 Store-to-customer scope and multi-Store Parent Order model.
- Explicit Orders authorization per VendorOrder fulfillment generation and one full-scope Shipment per generation.
- Distinct Shipment, Mission, Assignment and Custody identities.
- Mission grouping without identity or evidence merging.
- Separate commercial, operational, physical, stock and financial authority.
- PinMarket-managed and qualified Store-introduced Couriers; motorcycle and car operational modes for V1.
- Eligibility fail-closed principles and evidence provenance.
- Pre-Pickup replacement after definitive `NO_HANDOVER`; post-Pickup replacement only with physical handoff/recovery and Custody lineage.
- Separate commercial cancellation, Logistics abort and physical return.
- Whole-Shipment normal return baseline and separate Store receipt/inspection/Stock disposition/Orders/Finance outcomes.
- Recipient-/destination-bound final proof; scoped tracking/contact; append-only evidence correction.
- Independent monetary values, final-delivering-Courier main earning attribution and no separate prior-Courier compensation in V1.
- UNKNOWN reconciliation, source revision and versioned change-control principles.
- Scoped supersession of historical Store-managed-only Product policy only at an explicit approved shared contract effective boundary.

### 14.2 Technical design later

- APIs, commands, events, payloads, schemas, identifiers and persistence model.
- State machines, transition tables, concurrency/atomicity design and idempotency mechanism.
- Dispatch ranking, fan-out, offer TTL, acceptance arbitration mechanics and capacity algorithm.
- Routing provider, road distance, ETA, geofencing and zone calculation.
- Numeric capacity, package/goods limits, SLA, service hours and operational thresholds.
- Courier availability freshness and active-Mission interruption mechanics.
- Delivery code lifecycle, proof evidence storage and dispute workflow implementation.
- Privacy access enforcement, retention implementation and audit architecture.
- Finance ledger mapping, formulas, rounding, payout and settlement integration.
- Monitoring, alerting, operational dashboards, exception queues and runbooks.

### 14.3 External evidence required

- Applicable legal/regulatory requirements for Courier admission and vehicle operation.
- Authoritative vehicle registration, permitted-use, insurance, inspection and qualification evidence, where required.
- Identity-source guarantees and recipient/delegate authority evidence.
- Privacy, security, contact relay, location processing and evidence retention obligations.
- Payment/settlement provider behavior, financial/legal/tax treatment and external contractual terms.
- Any third-party routing, maps, communications or other provider capabilities relied upon.

No provider, law, insurance requirement, numeric threshold, formula or external approval is asserted by this draft.

## 15. Adversarial consistency review — Session 04.00

A logical adversarial pass was performed against the consolidated approved decisions. This is a document-level review, not runtime, security, legal or independent external verification.

| Attack / ambiguity | Required invariant | Result |
|---|---|---|
| One Parent Order contains several Stores; one Courier handles all | Separate VendorOrders/Shipment generations; Mission grouping does not merge them | PASS |
| One Mission contains Shipments with different recipients/destinations | Proof and tracking remain Shipment/recipient/destination scoped | PASS |
| Two Couriers accept the same responsibility concurrently | One accepted Assignment winner for the same scope/version | PASS at policy level; arbitration mechanism deferred |
| Courier is replaced before Pickup while handover result is UNKNOWN | No replacement/release until original Pickup operation is reconciled to definitive NO_HANDOVER | PASS |
| Courier is replaced after Pickup by changing Assignment only | Custody remains with evidenced physical custodian until handoff/recovery is proven | PASS |
| Orders cancels while Logistics has active work | Orders owns commercial decision; Logistics reconciles operational effects without claiming commercial authority | PASS at authority level; race/ordering mechanics deferred |
| Failed delivery is interpreted as automatic cancellation/refund | Failure does not itself cancel, return, adjust stock or post/reverse money | PASS |
| Store receives a return but has not inspected it | Receipt, inspection and Stock disposition remain distinct | PASS |
| Mission closes but one Shipment lacks valid final proof | Mission closure cannot substitute for Shipment proof or create earning | PASS |
| GPS shows courier at destination but recipient proof is absent | GPS/status alone cannot establish valid final delivery | PASS |
| Proof is challenged after earning eligibility is evaluated | Append-only correction; Finance determines any monetary adjustment; no automatic overwrite/reversal | PASS at policy level; dispute workflow deferred |
| Previous Courier completed partial work | No separate V1 compensation or automatic split; main earning follows final valid delivery lineage | PASS |
| Eligibility evidence is stale/revoked during active Mission | Explicit cause-specific review; no universal automatic stop/reassign behavior invented | PASS; operational response remains open |
| Product's old Store-managed-only rule conflicts with new Logistics V1 | Preserve historical rule; scoped supersession only from approved effective contract boundary | PASS with release-boundary blocker |
| UNKNOWN refund/settlement/handover result is retried as a new operation | Reconcile using original operation identity; UNKNOWN is not permission to retry independently | PASS at policy level; mechanisms deferred |

### 15.1 Review findings and residual blockers

No direct logical contradiction was found among the consolidated approved decisions. The following are not defects in the policy baseline, but they prevent a binding Contract Freeze:

1. Effective shared contract version/date and approval reference remain unset.
2. The Product/Orders shared contract release and cross-repository documentation alignment have not been completed.
3. External legal, vehicle, identity, privacy/security and payment/settlement evidence has not been supplied or verified.
4. Source-specific revision, revocation and reconciliation guarantees require authoritative evidence.
5. Technical arbitration, operation identity, concurrency, state transitions and recovery mechanics are not designed.
6. Finance rates, formulas, settlement, tax and payout rules remain unspecified.
7. Fleet Operations delegation, safety/recovery runbooks and active-Mission responses require later detailed disposition.

**Review result: LOGICAL CONSISTENCY PASS WITH OPEN RELEASE, EXTERNAL-EVIDENCE AND TECHNICAL-DESIGN GAPS.** This result is not Contract Freeze approval.

## 16. Contract gates and current disposition

| Gate | Status |
|---|---|
| Owner-approved policy consolidation | COMPLETE within the recorded scope |
| Canonical logical contract draft | CREATED — DRAFT |
| Adversarial document-level consistency review | PASS WITH OPEN GAPS |
| Effective shared contract version/date | NOT SET |
| Product/Orders shared contract release alignment | PENDING |
| Required external evidence | OPEN |
| Technical/physical design | DEFERRED |
| Contract Freeze | **NOT APPROVED** |
| Physical Design Freeze | **NOT APPROVED** |
| Implementation Authorization | **NOT APPROVED** |
| OP-01..OP-35 | **NOT EXECUTED** |

## 17. Next bounded steps

1. Review this logical draft and resolve any remaining owner-level ambiguity without reopening decisions already approved in Sessions 03.88–03.99.
2. Populate the effective contract version/date and approval reference only when the shared Product/Orders–Logistics release is explicitly approved.
3. Complete the external evidence register with authoritative sources and actual evidence; do not infer evidence from repository prose.
4. Reconcile cross-domain source/revision and exception semantics.
5. Perform a separate Contract Freeze readiness review. Only after an explicit gate decision may physical/technical design proceed.

**Final status for Session 04.00:** Canonical logical contract draft created and adversarially reviewed; **DRAFT / NOT BINDING / NOT FROZEN**. No external acceptance, legal conclusion, provider selection, API/schema, implementation, runtime proof or test execution is claimed.


## 18. Existing technical-design artifact crosswalk — Session 04.06

The technical work deferred in §14.2 is not a blank slate. Existing logical contracts and proof specifications already cover Shipment identity, orthogonal Shipment/Mission/Assignment/Custody lifecycles, owner-local operation identity, UNKNOWN reconciliation, Pickup, return and Stock Owner boundaries. The no-duplication audit is recorded in [Session 04.06 — Technical Design Inventory and No-Duplication Audit](LOGISTICS_V1_SESSION_04_06_TECHNICAL_DESIGN_INVENTORY_AND_NO_DUPLICATION_AUDIT.md).

Use the existing artifacts as the canonical sources:
- Session 03.20 and Integration Contracts §§116–117 for operation identity, acknowledgements, idempotency and cross-domain reconciliation;
- Session 03.25, Orders/Shipment Contract and Data Model §139 for Shipment/Mission/Assignment/Custody lifecycle and per-Shipment isolation;
- Pickup/Cancellation/Custody Contract and Integration Contracts §118 for physical handover and Custody;
- Return/Stock Disposition Contract and Session 03.16 for return receipt, inspection, stock disposition, correction and recovery lineage.

No duplicate state machine, global operation envelope, universal idempotency key or new proof ID is required. Concrete persistence, transaction boundaries, concurrency/locking, source-specific acknowledgement, timeout/retry and runtime mechanisms remain open for a later bounded technical design. This crosswalk does not change any policy, source authority, gate or implementation status.


## 19. Orders/Stores source-contract gap register — Session 04.08

The read-only Product source inspection and exact blob references are recorded in [Session 04.08 — Orders and Stores Source-Contract Audit](LOGISTICS_V1_SESSION_04_08_ORDERS_STORES_SOURCE_CONTRACT_AUDIT.md). The inspected Store model has weekly hours and a manual open/closed flag but no preparation lead-time, date-specific exception schedule or immutable readiness revision. The legacy `delivery_mode=free/paid` field represents fee pricing, not Courier responsibility. No Store-introduced Courier identity/qualification relation or VendorOrder Courier-responsibility/fulfillment-generation snapshot was found in the inspected source. Orders/Stores source acceptance remains OPEN. These gaps require owner/source closure; this draft does not prescribe a Product schema or infer that missing fields can be supplied by Logistics.


## 20. Source-contract closure clauses — Session 04.09

Session 04.09 converts the exact Orders/Stores gaps in §19 into minimum acceptance clauses and evidence requests. See [Session 04.09 — Source-Contract Closure Pack](LOGISTICS_V1_SESSION_04_09_SOURCE_CONTRACT_CLOSURE_PACK.md).

- Orders clauses ORD-SC-01..05 cover commercial/fulfillment authority, explicit revision-aware authorization per VendorOrder generation, revocation/reconciliation, separation of commercial cancellation from physical return/Stock disposition, and UNKNOWN handling against the original operation identity.
- Stores clauses STR-SC-01..07 cover authoritative hours/open-state semantics, preparation/readiness facts, date-specific exceptions if in V1, Store-introduced Courier relationship boundaries, separation of fee pricing from Courier responsibility, VendorOrder-generation snapshot/revision semantics, and physical handover/return/inspection attestations.
- Identity/Courier admission, Finance and external legal/provider/privacy evidence are parallel evidence tracks with explicit non-inference requirements.
- A shared release must record stable ID/version, effective timestamp/timezone, accepted clause IDs and exceptions, domain-capacity approvals, exact commit/blob references, source guarantees, compatibility and approval reference.

This section is a closure checklist, not evidence that any source domain has accepted the clauses or that the inspected Product source already implements them. No Product schema, field, API or technical mechanism is prescribed. Orders/Stores acceptance remains OPEN; Product post-dispatch stock correction remains a separate blocker.

**Session 04.09 disposition:** clause pack PREPARED; DRAFT / NOT BINDING / NOT FROZEN; shared release NO-GO; Contract Freeze, Physical Design Freeze and Implementation Authorization NOT APPROVED; OP-01..OP-35 NOT EXECUTED.


## 21. Technical design readiness and no-duplication audit — Session 04.10

The bounded readiness audit is recorded in [Session 04.10 — Technical Design Readiness & No-Duplication Audit](LOGISTICS_V1_SESSION_04_10_TECHNICAL_DESIGN_READINESS_AND_NO_DUPLICATION_AUDIT.md).

Existing artifacts already specify the logical and operation-level obligations for operation identity/reconciliation (Session 03.20), Shipment/Mission/Assignment/Custody (Session 03.25 and the Assignment/Custody Handoff Contract), cross-domain atomicity/concurrency/failure recovery (LOG-465), FacilityHold H-A and cause-level concurrency (LOG-466/LOG-579), and Courier Finance proof cases (CF-01..CF-20). These remain specifications, not evidence of implementation or successful execution.

No duplicate state machine, universal event envelope, global idempotency key, entity, status, or proof register is introduced. Remaining technical closure is conditional on: (a) an evidenced platform/runtime/database baseline; (b) source-owner acceptance and revision/acknowledgement guarantees; (c) operation-local atomicity and linearization design; (d) physical constraints/locking/durable external-effect mechanism justified against the actual platform; and (e) deterministic executable proof with reproducible artifacts.

Priority operation worksheets reuse existing contracts and proof identifiers for Assignment acceptance, Pickup/NO_HANDOVER, Courier-to-Courier handoff, recipient-bound final delivery, return/Custody continuity and FacilityHold races. Finance/provider/privacy proof remains dependent on its own authoritative decisions and evidence.

**Session 04.10 disposition:** readiness audit COMPLETE; technical design readiness PARTIAL; Orders/Stores acceptance OPEN; Product post-dispatch stock correction NOT IMPLEMENTED / NOT PROVEN; external evidence OPEN; platform and physical mechanisms NOT SELECTED; shared release NO-GO; Contract Freeze, Physical Design Freeze and Implementation Authorization NOT APPROVED; OP-01..OP-35 NOT EXECUTED. No implementation or test execution is claimed.


## 22. Operation-local technical worksheets — Session 04.11

The operation-local design worksheets are recorded in [Session 04.11 — P0 Operation-Local Technical Design Worksheets](LOGISTICS_V1_SESSION_04_11_OPERATION_LOCAL_TECHNICAL_DESIGN_WORKSHEETS_P0_A.md).

The worksheets cover competing Mission/Assignment acceptance (OP-03, OP-10..OP-14), Store Pickup/Custody and terminal NO_HANDOVER (OP-06..OP-09, OP-25..OP-26), and Courier-to-Courier physical handoff (OP-06..OP-07, OP-12..OP-19). They reuse existing proof IDs and authoritative lifecycle/identity contracts; they do not add a state machine, entity, event envelope, global idempotency key or proof register.

The required technical shape is operation-specific: exact source/manifest/authority revision; owner-local operation identity; local durable outcome; one authoritative linearization point for contested writes; same-operation replay; explicit conflict quarantine; UNKNOWN reconciliation against the original identity; and a named domain reconciliation authority. Assignment acceptance does not transfer Custody. Store Pickup requires the three matching Courier-arrival, Stores-authorized handover and Courier-receipt assertions. Courier-to-Courier handoff requires both independently authenticated release and receipt assertions for the same Shipment/handoff attempt. Every Custody transition remains Shipment-scoped and preserves the prior recognized holder until the new transition is proven.

These worksheets are logical design aids only. Actual platform/database capabilities, transaction boundaries, isolation, constraints/locks, durable external-effect mechanism, retry/timeout values and schema remain unselected pending an evidenced platform baseline. Orders/Stores source acceptance, external identity/courier evidence and Product stock correction remain open blockers.

**Session 04.11 disposition:** worksheets PREPARED; Contract Freeze, Physical Design Freeze and Implementation Authorization NOT APPROVED; shared release NO-GO; OP-01..OP-35 NOT EXECUTED. No implementation or test execution is claimed.


## 23. Remaining P0 operation-local worksheets — Session 04.12

The remaining operation-local technical worksheets are recorded in [Session 04.12 — P0 Operation-Local Technical Design Worksheets](LOGISTICS_V1_SESSION_04_12_OPERATION_LOCAL_TECHNICAL_DESIGN_WORKSHEETS_P0_B.md).

The worksheets cover:
- recipient-/destination-bound final Delivery Proof (OP-20..OP-24, OP-35);
- return transport, Custody continuity and Store physical receipt (OP-25..OP-29, OP-34);
- FacilityHold cause aggregation, cause resolution, release and movement races (LOG-466 H-A, FH-C01..FH-C12, FH-F01..FH-F12).

Delivery Proof requires the authorized recipient/destination and the recognized current Courier Custody holder; Assignment alone, phone/OTP possession, GPS or Mission completion is insufficient. Recipient challenge consumption and Logistics proof acceptance remain separate owner-local facts pending an evidenced cross-owner protocol. Earning and payout remain Finance-owned.

Return preserves the last recognized Custody until an authoritative Store physical receipt and Logistics Custody transition are reconciled. Whole-Shipment return remains the conservative V1 baseline; partial physical receipt is discrepancy/review. Store receipt, inspection, stock disposition/acknowledgement and Orders refund are distinct facts. Logistics does not mutate stock or money.

H-A remains binding: at most one active FacilityHold per CustodyUnit. Cause resolution is not Hold release; release eligibility is not release; a release must revalidate the complete current applicable cause set and required authority. LOG-466 leaves movement compatibility open; no universal movement ban or permission, scope transition, emergency exception or destination rule is invented.

No new proof identifiers/register, lifecycle, entity, status, event envelope or global idempotency key is added. Platform/database/transaction/isolation/lock/outbox/inbox/schema/retry/timeout/provider choices remain unselected pending authoritative evidence.

**Session 04.12 disposition:** worksheets PREPARED; Orders/Stores/Identity/Notification/Finance and Cause/Facility evidence OPEN; Product post-dispatch stock correction NOT IMPLEMENTED / NOT PROVEN; shared release NO-GO; Contract Freeze, Physical Design Freeze and Implementation Authorization NOT APPROVED; OP-01..OP-35 NOT EXECUTED; FH-C/FH-F NOT RUN. No implementation or test execution is claimed.


## §24 — Dependency and Evidence Closure Reconciliation (Session 04.13)

Session 04.13 maps the release and technical blockers to the existing Source-Evidence Closure Plan. It does not create a second work-package register, proof register or lifecycle model.

- Orders source acceptance (ORD-SC-01..05) and Stores source acceptance (STR-SC-01..07) are separate, parallel owner-evidence streams. Neither is accepted merely because its source was inspected.
- Product post-dispatch stock correction remains a Product/Orders/Stock Owner change in its owning repository. After recognized Courier custody, cancellation must not directly restore sellable stock; physical receipt, inspection and stock-owner disposition remain distinct.
- Identity/recipient/OTP, Notification, Finance/payment, privacy/security and routing/GPS evidence remain owner/provider-dependent. Central Product Owner coordination does not constitute external approval or runtime evidence.
- Sessions 04.11–04.12 operation-local worksheets are logical designs only. Physical transaction, constraint, lock, retry, timeout and reconciliation choices require a verified platform/runtime/database baseline and separate execution evidence.
- Existing OP-01..OP-35 and LOG-466 FH-C/FH-F anchors remain authoritative. No new proof identifiers, state machine, universal event envelope or global idempotency key is introduced.
- Shared release remains NO-GO. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED. No Product repository change, implementation, migration, test, CI, provider call or runtime proof is claimed.

This section is a non-binding coordination crosswalk. It does not amend the historic Product delivery policy, set a shared effective date, accept an external owner, select a provider or authorize implementation. See [Session 04.13](LOGISTICS_V1_SESSION_04_13_DEPENDENCY_AND_EVIDENCE_CLOSURE_RECONCILIATION.md).


## §25 — Platform Baseline Evidence Boundary (Session 04.14)

The repository audit identifies a Django/PostgreSQL/PostGIS CI target, not a verified deployed runtime:

- Python 3.12 is selected in the inspected Django CI workflows; `requirements.txt` pins Django 6.1.3 and psycopg 3.3.8.
- Django settings select `django.contrib.gis.db.backends.postgis`.
- Geo and Catalog CI workflows provision PostgreSQL 18 with PostGIS 3.6.x and check the PostGIS series.
- The Logistics V1 target remains one modular Django app named `logistics`; the current inspected `INSTALLED_APPS` does not include that app.

These facts do not establish the deployed database version/extensions, runtime image, hosting/process topology, transaction isolation, lock/timeout policy, connection pool, background worker/queue, backup/recovery or operational monitoring. PostgreSQL 18/PostGIS 3.6.x is therefore a provisional CI compatibility target only, pending platform-owner confirmation.

No transaction, isolation, row-lock, advisory-lock, outbox/inbox, worker, retry or timeout mechanism is selected by this section. Existing operation-local worksheets remain logical specifications until the actual supported platform and database behavior are evidenced. Physical Design Freeze and Implementation Authorization remain NOT APPROVED. See [Session 04.14](LOGISTICS_V1_SESSION_04_14_PLATFORM_BASELINE_EVIDENCE_AUDIT.md).


## §26 — Cross-Domain Contract Reconciliation (Session 04.19)

**Reconciliation record only; no normative policy amendment.**

Session 04.19 compared the already-approved owner-policy decisions and this canonical logical contract against the closure findings in Sessions 04.17–04.18.

- Result: **LOGICAL CONSISTENCY PASS WITH OPEN SOURCE / RELEASE / EXTERNAL / RUNTIME GAPS**. No new contradiction among the recorded approved logical policy decisions was identified.
- Product delivery-policy supersession remains prospective only for new Logistics V1 and is effective only from an explicitly approved shared Product/Orders–Logistics contract version/date. That effective boundary remains **UNSET**.
- ORD-SC-01..05 and STR-SC-01..07 remain OPEN; Product post-dispatch stock correction remains NOT IMPLEMENTED / NOT PROVEN from Logistics evidence.
- D-ID / P0-04 and D-NOT / P0-05 remain NOT_PREPARED / BLOCKING; Store-nominated Courier P1-01, routing/GPS P1-02, Courier payout provider and privacy/security/legal approvals remain OPEN.
- PE-01..PE-09 remain a separate parallel evidence stream. OP-01..OP-35 remain NOT EXECUTED; FH-C/FH-F remain NOT RUN.
- Courier Finance remains internal to Logistics; shop/wholesaler Accounting is not a dependency. Support remains DEFERRED.
- Contract identifier remains working draft `DRAFT-0.1`; this document remains **DRAFT / NOT BINDING / NOT FROZEN**. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.

This reconciliation does not change any approved policy, fill the effective version/date, qualify a source/provider, approve legal/privacy matters, select a physical mechanism, or authorize API/schema/ORM/Migration or implementation. See [Session 04.19 — Cross-Domain Contract Reconciliation](LOGISTICS_V1_SESSION_04_19_CROSS_DOMAIN_CONTRACT_RECONCILIATION.md) for the full matrix and blocker disposition.

**Next review:** Session 04.20 — Final Physical Design Review.


## §27 — Final Physical Design Review (Session 04.20)

**Gate outcome: PHYSICAL DESIGN FREEZE NO-GO. No normative logical-policy amendment.**

Session 04.20 completed the final evidence-based review of the physical-design candidate mapping.

- Logical operation boundaries and invariants remain sufficiently established for continued architecture work.
- The physical-design candidate mapping in Session 04.16 remains a candidate design only.
- Deployed/approved runtime, actual PostgreSQL/PostGIS baseline, transaction/isolation/lock/timeout policy, connection management and serving/worker topology remain unverified (PE-01..PE-09).
- ORD-SC-01..05 and STR-SC-01..07 remain OPEN; Product post-dispatch stock correction remains NOT IMPLEMENTED / NOT PROVEN from Logistics evidence.
- D-ID/D-NOT, P1-01/P1-02, payout provider and privacy/security/legal approvals remain open.
- OP-01..OP-35 remain NOT EXECUTED; FH-C/FH-F remain NOT RUN.

**Decision:** Physical Design Freeze **NO-GO / NOT APPROVED**. Contract Freeze remains NOT APPROVED; Implementation Authorization remains NOT APPROVED; shared Product/Orders–Logistics release remains NO-GO.

This review authorizes no table/column/key/index/constraint, transaction/locking/retry/timeout/worker/provider choice, API, ORM, schema, Migration or implementation. The next permitted architecture activity is Project Structure Design at the logical package/module level only; unresolved physical/runtime/provider decisions must remain conditional and linked to existing evidence gates.

See [Session 04.20 — Final Physical Design Review](LOGISTICS_V1_SESSION_04_20_FINAL_PHYSICAL_DESIGN_REVIEW.md).


## §28 — Current status reconciliation (Session 04.26 / LOG-672)

This draft remains **DRAFT-0.1 / NOT BINDING / NOT FROZEN**. Its approved logical policy content is preserved; this section does not alter any accepted policy or retroactively change historical Product/Orders behavior.

- PS-01 logical Project Structure Freeze is APPROVED/CLOSED under LOG-667; host target is owner-approved under LOG-670, with runtime conformance still open.
- ORD-SC-01..05 and STR-SC-01..07 remain OPEN pending attributable source-owner acceptance and exact source revisions.
- Product post-dispatch stock correction remains NOT IMPLEMENTED / NOT PROVEN CLOSED in the Product owner repository.
- D-ID/D-NOT remain blocking P0 evidence dependencies; P1-01/P1-02 and payout remain feature-gated; scoped privacy/security/legal approvals remain OPEN.
- PE-01..PE-09 retain the Session 04.25 dispositions; local observations are not approved-host evidence.
- OP-01..OP-35 remain NOT EXECUTED; FH-C/FH-F remain NOT RUN; CF-01..CF-20 remain NOT EXECUTED.
- Contract Freeze and shared release remain NO-GO; Physical Design Freeze remains NO-GO; Implementation Authorization remains NOT APPROVED.

The only current closure sequence is [Session 04.26](LOGISTICS_V1_SESSION_04_26_ONE_TIME_CLOSURE_EXECUTION_PLAN.md). No repeat of Sessions 04.17–04.20, no new proof IDs and no duplicate contract are authorized. This reconciliation does not claim new source acceptance, external approval, provider qualification or runtime evidence.


## §29 — Product Owner policy approval and V1 feature disposition (LOG-673, 2026-11-30)

**Owner policy direction: APPROVED. Contract status: DRAFT-0.1 / NOT BINDING / NOT FROZEN.**

The Product Owner has explicitly approved the cross-domain policy package recorded in LOG-673. This approval closes the owner-level policy choices; it does not assert that every source implementation, provider, approved runtime or qualified reviewer has supplied evidence.

- **Orders:** Orders owns commercial order state and contents. Logistics owns delivery mission lifecycle and physical custody. Prepared ORD-SC-01..05 acceptance direction is owner-approved; exact source revision, conformance and prospective effective contract version/date remain to be evidenced.
- **Stores:** Stores owns store hours/next-opening information, preparation time, courier nomination/revocation and store-side handover confirmation. Prepared STR-SC-01..07 acceptance direction is owner-approved; exact source revision and conformance remain to be evidenced.
- **P1-01:** Store-nominated Courier remains in V1, subject to PinMarket identity, Logistics admission/eligibility, suspension and applicable vehicle qualification.
- **P1-02:** Road routing, GPS and live tracking remain in V1, subject to qualified sources, freshness/stale behavior, mission-scoped visibility and privacy/security controls. Stale/unavailable data must not be presented as live.
- **D-ID:** Central PinMarket Identity/Accounts owns identity/authentication. Logistics owns delivery-specific recipient/delegate authorization and shipment-bound delivery-proof semantics. No parallel Logistics identity/OTP authority.
- **D-NOT:** Central PinMarket Notifications owns message transport and delivery. Logistics owns business events and their meaning. No parallel sender.
- **Courier Finance:** Courier earnings, ledger, withdrawal requests and payout reconciliation are within Logistics; shop/wholesaler Accounting remains separate.
- **Automated payout:** Disabled/deferred from V1 execution until the rail/provider and end-to-end evidence are qualified. Earnings and withdrawal-request records remain in V1. No manual settlement procedure is implied.
- **D-01 Support:** Deferred; central Support with Logistics specialist handling remains the V1 boundary.
- **Product stock safety:** The Product owner repository must implement and prove shipped/post-custody cancellation, return receipt, inspection and stock disposition. Logistics must not implement a shadow correction.
- **Security/Privacy/Legal:** Scoped approvals remain mandatory for the defined sensitive processing areas; Product Owner policy acknowledgement is not a substitute for qualified legal/security review.

This section is an approved owner-policy crosswalk, not a binding inter-repository contract release. No historical Product/Orders behavior is changed retroactively. A prospective effective version/date, exact source revisions, source conformance, provider/runtime evidence and applicable scoped approvals are still required before Contract Freeze or shared release. Physical Design Freeze and Implementation Authorization remain NOT APPROVED.


## §30 — Product post-dispatch stock-safety corrective patch status (LOG-674, 2026-11-30)

The Product owner repository has a corrective patch under review in isolated draft PR [#1](https://github.com/reza-7367/pinmarket-product/pull/1), branch `fix/logistics-post-dispatch-stock-safety`, head `d30ae5f6e61a52db396d85c2408a125117466986`.

The patch restricts paid-order stock restoration to pre-dispatch `pending` / `processing` cancellation and prevents a shipped cancellation/refusal record from restoring sellable stock. It adds regression tests for pre-dispatch restoration, post-dispatch non-restoration and duplicate cancellation.

The dedicated PostgreSQL workflow ended before any job step was recorded; therefore no Django test result is available. The PR is draft/open and unmerged. This patch is not yet accepted as Product source evidence, and the post-dispatch stock-safety gate remains OPEN-BLOCKING until tests execute successfully and the correction is merged into the authoritative Product integration branch.

A shipped return still requires separate physical receipt and inspection evidence before sellable stock can be restored. This section does not implement or freeze the future return/inventory-ledger mechanism.


## §31 — Product source capability gaps confirmed (LOG-675, 2026-11-30)

Inspection of the Product integration branch `feature/f1-provisioning-installer` at `5ecc946254c5d4293f17687fd59c5d04bafb0eb8` found:

- Accounts supports mobile/password authentication but no verified-phone/OTP challenge flow.
- No central Notifications app is registered in the inspected Django project.
- Current Geo utilities calculate Haversine straight-line distance only; road routing, road ETA and courier live-GPS session capability are not evidenced.
- Product CI targets Python 3.12, Django 6.1.3 and PostgreSQL 18/PostGIS 3.6.x; local runtime observations do not establish approved deployment conformance.

The LOG-673 ownership decisions remain approved. Before the P0 Identity/Notifications and P1-02 features can be activated, the Product Owner must identify an existing central Notifications service or approve a central app in the existing monolith, select/identify the SMS/OTP provider, select/identify the road-routing provider/hosting model and confirm the approved runtime baseline. No parallel Logistics-local Identity or Notifications sender is permitted.

This evidence does not freeze providers or physical mechanisms and does not grant Contract Freeze, Physical Design Freeze or Implementation Authorization.


## §30 — Orders / Stores Corrective Implementation Handoff & Acceptance Tests (LOG-677, 2026-12-01)

**Purpose:** convert the already owner-approved ORD-SC-01..05 and STR-SC-01..07 policy direction into an implementation handoff and deterministic acceptance criteria for the accountable source-domain owners. This section does not create new policy, duplicate proof IDs, prescribe Product/Orders/Stores schema or authorize work in another repository.

### 30.1 Authority and release boundary

- Orders remains authoritative for commercial Order/VendorOrder contents, status, fulfillment-generation authorization/revocation, cancellation/refund intent and the source-side stock workflow.
- Stores remains authoritative for store operating hours/next-opening, preparation/readiness facts, Store courier nomination/revocation and Store-side physical handover/return/inspection attestations.
- Stores/Product remains authoritative for the current stock fact and stock-side disposition. Logistics never directly restores sellable stock and never creates a shadow stock ledger.
- Logistics remains authoritative for Shipment, Mission, Assignment, recognized physical Custody, transport attempts and Logistics-side evidence.
- A Parent Order containing multiple Stores must retain separate VendorOrder fulfillment generations and Shipment identities. A Mission may group compatible Shipments but cannot merge their authority, custody, recipient proof or final outcomes.
- The accepted owner policy in LOG-673 is CLOSED. The source implementation, source revision, owner acknowledgement, effective shared contract version/date and test evidence remain OPEN until supplied by the responsible owners.
- The assistant's repository-operation boundary remains exclusively `reza-bagheri66/LOGISTICS` / `main`. This handoff is not authorization to inspect, edit, test or trigger CI in Orders, Stores, Product or any other repository.

### 30.2 Orders corrective implementation requirements

| ID | Required behavior | Minimum acceptance evidence |
|---|---|---|
| OI-01 | Orders issues an explicit, attributable fulfillment authorization for one exact VendorOrder fulfillment generation; eligibility cannot be inferred by Logistics from a status label, payment alone or Parent Order state. | Authorized/unauthorized transition tests; exact VendorOrder and generation identity; source revision and actor/authority evidence. |
| OI-02 | The authorization pins the commercial content/revision and the Store/responsibility facts required for that generation. A later edit creates a distinguishable successor or is rejected after the applicable cutoff; Logistics must not silently read mutable “latest” content. | Snapshot/revision immutability and stale-revision tests; multi-Store isolation test. |
| OI-03 | Generation creation and downstream delivery handoff are idempotent. Same operation identity and same semantic request replay the original outcome; changed semantics under that identity conflict. UNKNOWN is reconciled against the original identity, never retried as a fresh generation. | Duplicate delivery/replay, changed-payload conflict, timeout-after-commit and UNKNOWN reconciliation tests; no duplicate Shipment authorization. |
| OI-04 | Revocation/amendment is an Orders-owned commercial command with an explicit cutoff and revision. If Logistics may already have active work, Orders and Logistics reconcile operational consequences; Orders does not claim physical cancellation or Custody release. | Before/after-handoff race tests; stale/out-of-order revision tests; proof that a commercial update cannot erase recognized Custody. |
| OI-05 | Commercial cancellation/refund intent is distinct from physical return, inspection and stock disposition. After recognized Courier handover/dispatch, cancellation/refusal must not automatically restore sellable stock. A stock return requires authoritative physical receipt, inspection and stock-owner disposition; refund remains a separate Orders decision. | Pre-dispatch cancellation regression; post-handover/shipped cancellation non-restoration; duplicate cancellation; return-received-but-uninspected non-restoration; inspected disposition cases; independent refund outcome. |
| OI-06 | Parent Order and per-Store VendorOrder outcomes remain correctly isolated when only one Store shipment is cancelled, delayed, returned or completed. | Multi-Store partial cancellation/return/completion matrix; no cross-VendorOrder stock/status mutation. |

**Mandatory stock-safety blocker:** the post-dispatch stock-restoration defect is not fixed in the restored source baseline. It remains OPEN-BLOCKING until the accountable source owner implements the correction in the owning repository, executes successful regression tests, integrates the correction into the authoritative branch and supplies exact commit/blob/test-run evidence. Logistics must not implement a workaround.

### 30.3 Stores corrective implementation requirements

| ID | Required behavior | Minimum acceptance evidence |
|---|---|---|
| SI-01 | Stores publishes authoritative operating-hours facts with explicit weekly schedule semantics, current open/closed state and next-opening result. A manual closed/holiday exception must not corrupt the recurring weekly schedule. | CLOSED / OPEN_24H / REGULAR tests; boundary/time-zone/DST tests; manual exception and next-opening tests; stale schedule revision test. |
| SI-02 | Stores exposes a source-owned preparation-duration fact and order-specific readiness/pickup-authorization result. `is_open`, a seller-entered status or delivery-fee value is not proof that a package is ready. | Preparation duration persistence/validation; not-ready/ready transitions; changed preparation estimate; closed-but-next-opening and open-but-not-ready cases. |
| SI-03 | Store courier nomination is a versioned relationship to a PinMarket Courier principal, with explicit nomination, replacement and revocation semantics. Nomination does not itself establish Identity verification, Logistics admission, activation, vehicle qualification or Mission eligibility. | Valid/invalid identity reference; nominate/replace/revoke; revoked/stale nomination; Logistics eligibility remains independently required. |
| SI-04 | Courier responsibility is represented independently from delivery-fee pricing. Legacy `delivery_mode=free/paid` or an amount/discount cannot be interpreted as “Store courier” versus “PinMarket handles delivery”. | Cross-product matrix proving responsibility choice and fee/subsidy are independent; reject ambiguous legacy inference. |
| SI-05 | Store-side package handover is an explicit, attributable assertion bound to the exact VendorOrder generation, Shipment/pickup attempt and authorized Store actor. It is distinct from Courier-arrival and Courier-receipt assertions. | Wrong Store/order/attempt/actor rejection; duplicate same-operation replay; changed-operation conflict; late/stale assertion; no inferred handover from Store open/status. |
| SI-06 | Store return receipt and inspection remain separate attestations. Receipt alone does not establish sellable stock or authorize Logistics/Orders to mutate stock. | Received-not-inspected, inspection-passed/failed and stock-owner disposition separation tests. |

### 30.4 Cross-domain pickup and custody acceptance

The Pickup proof must correlate three distinct assertions for the same Shipment and pickup attempt:

1. authenticated Courier arrival at the Store;
2. Stores-authorized package handover;
3. Courier receipt/acceptance of the package.

No single assertion substitutes for the others. Assignment, offer acceptance, Store open status, VendorOrder status, GPS proximity or a Store's handover assertion alone does not transfer recognized Custody. A definitive NO_HANDOVER is required before a pre-pickup Courier replacement can release the prior attempt. UNKNOWN, missing or conflicting evidence blocks replacement until reconciled against the original operation identity. Once handover is recognized, commercial cancellation cannot erase physical Custody.

### 30.5 Required test layers and scenario coverage

The source owners must provide all applicable layers; a green unit-test suite alone is not sufficient for cross-domain side-effect and race claims.

- **Domain/unit:** transition guards, authorization, schedule semantics, preparation/readiness, nomination/revocation, fee/responsibility separation and stock-disposition guards.
- **Persistence/integration:** committed source revisions, atomicity of owner fact plus audit/outbox where applicable, durable idempotency, uniqueness/cardinality and correct owner references. The mechanism is selected by the source owner against its actual platform; this contract does not prescribe ORM/SQL design.
- **Cross-domain contract:** exact source revision, event/command identity, stale/out-of-order handling, acknowledgement and reconciliation; consumer must not regress on older source facts.
- **Concurrency/failure:** two competing generation requests; duplicate deliveries; timeout after source commit; UNKNOWN result; concurrent cancellation and handover; revocation concurrent with dispatch; duplicate/late Store handover; process retry and recovery.
- **End-to-end:** single-Store order; multi-Store order with independent VendorOrders; Store courier nominated and eligible; nominated courier revoked/ineligible; PinMarket courier fallback; store closed/not ready; pre-pickup NO_HANDOVER/replacement; successful three-party Pickup; post-pickup cancellation/refusal; physical return received but not inspected; inspected return with separately authorized stock disposition.
- **Negative assertions:** no Logistics-side stock write; no stock restoration from shipped/post-handover cancellation; no Shipment duplication; no cross-Store leakage; no custody transfer from Assignment/GPS/status alone; no fee-to-courier-responsibility inference.

### 30.6 Required evidence bundle and acceptance gate

For each ORD-SC / STR-SC clause, the responsible owner must supply:

1. authoritative repository, branch and integrated commit SHA;
2. exact source file paths and blob SHAs implementing the behavior;
3. source contract identifier/version, effective timestamp and timezone, accepted clause IDs and explicit exceptions;
4. successful test-run URL/ID, tested commit SHA, workflow/job names and test counts/results; logs must show the test command actually executed (a runner-provisioning failure or empty job is NOT a test result);
5. reproducible fixtures/results for relevant negative, replay, race and multi-Store cases;
6. owner acknowledgement that the published behavior and compatibility/revocation guarantees are authoritative.

A test result from an unmerged branch, a documentation statement, a failed job with zero executed steps, or an earlier inspected source SHA is not proof that the current authoritative source conforms. A source change after inspection requires a successor revision/conformance check, not reuse of stale evidence.

### 30.7 Gate disposition

- ORD-SC-01..05 and STR-SC-01..07 policy direction: **OWNER-APPROVED / CLOSED under LOG-673**.
- Orders and Stores corrective source implementation: **OWNER-DOMAIN WORK REQUIRED / NOT VERIFIED**.
- Post-dispatch stock safety: **OPEN-BLOCKING / NOT IMPLEMENTED IN RESTORED BASELINE**.
- Source-owner test evidence and shared effective contract version/date: **OPEN**.
- Contract Freeze, Physical Design Freeze and Implementation Authorization: **NO-GO / NOT APPROVED**.
- No Logistics implementation, schema, migration or test is authorized by this handoff. Logistics implementation remains blocked on the required source contracts and existing Session 04.26 closure gates.

This section supersedes earlier current-status wording that described ORD-SC/STR-SC policy direction itself as undecided. It does not supersede the source-conformance and evidence requirements or alter any historic record.


### 30.8 Owner authorization for same-repository Orders / Stores corrective implementation — LOG-678

On 2026-12-01 the owner clarified the execution location: corrective Orders and Stores code and tests are to be performed in the existing `orders/` and `stores/` apps inside `reza-bagheri66/LOGISTICS` / `main`. This is a repository-location clarification, not a transfer of domain ownership.

- The assistant is authorized to change the existing Orders/Stores source, their tests and necessary migrations in this repository, and to run their GitHub Actions validation.
- The Product repository and Product-owned source are explicitly out of scope. No other repository may be inspected, edited, tested or used to trigger CI. The `catalog/` app is not part of this authorization.
- Orders remains authoritative for commercial Order/VendorOrder and fulfillment authorization; Stores remains authoritative for hours, preparation/readiness, Store Courier nomination, handover and return/inspection attestations.
- Logistics must not directly restore sellable stock or create a shadow stock ledger. No Logistics app implementation, new Logistics packages or Logistics schema is authorized by LOG-678.
- The OI/SI requirements and evidence bundle in §§30.2–30.6 remain binding. A partial source change does not close an entire clause.

**Initial OI-05 source correction:** the existing Orders implementation now rejects `shipped -> cancelled`, removes that action from the transition/UI map and preserves the pre-dispatch cancellation path. A regression test checks unchanged shipped status, unchanged deducted stock and absence of a cancellation log. This blocks automatic stock restoration after dispatch but does not implement return receipt, inspection, stock-owner disposition or a separate refund record; OI-05 remains PARTIAL / NOT CLOSED.

A focused PostGIS workflow was added at `.github/workflows/orders-stores-validation.yml`. On commit `6d6f82a4650dce1e5bc9bf71945a99f35965bc7e`, targeted run `46581375614` and full-suite/Geo run `46581375631` were IN_PROGRESS. No test pass is claimed until their actual results are checked.

This section supersedes only the previous handoff's statements that Orders/Stores source implementation must occur in another repository and that no same-repository Orders/Stores changes are authorized. All domain authority, test requirements, external evidence gates and NO-GO freeze decisions remain unchanged.


## 30.7 — Current Orders/Stores source implementation status (LOG-679)

This subsection records implementation evidence only; it does not weaken the acceptance criteria in §§30.2–30.6.

| Contract slice | Current source implementation | Current disposition |
|---|---|---|
| SI-03 Store Courier nomination | Versioned nomination lifecycle, owner controls, stale-version rejection, current nomination checked against the authorization snapshot at handover | PARTIAL — central identity and Logistics eligibility are not verified here |
| OI-01 fulfillment authorization | Explicit per-VendorOrder generation, attributable actor, immutable source snapshot/hash, owner/manager UI | PARTIAL — no Logistics consumer/dispatch enforcement yet |
| OI-02 generation snapshot | Recipient, destination, items, delivery fee/distance, Store hours/preparation/responsibility and nominated Courier reference/version are pinned | PARTIAL — readiness fact and complete external source revision evidence remain open |
| OI-03 idempotency | Unique operation key and same-actor/same-VendorOrder replay behavior; Store handover replay and duplicate-attempt rejection | PARTIAL — concurrency/failure replay proof still required |
| OI-04 revocation | Exact-generation pre-dispatch revocation; later generation increments | PARTIAL — courier-arrival and post-assignment reconciliation gates remain open |
| SI-05 Store handover | Immutable Store assertion bound to exact fulfillment authorization generation, shipment ref and pickup-attempt ref | PARTIAL — Logistics courier-arrival and courier-receipt assertions are separate and not implemented |

### Evidence pointer

See LOG-679 in `LOGISTICS_DECISION_LOG.md`. Commit `f7103287746fa6ab02c952302514340168838694` contains the generation-bound handover correction and the HTTP 403 test correction. Geo tests passed on run `46587712526`; targeted run `46587712506` and full suite were in progress at record time. Earlier verified baselines: 409 targeted tests on `c7efaad`, 419 targeted and 820 full-suite tests on `1843ac6`.

### Explicit non-claims

- A Store handover assertion is not courier arrival, courier receipt or proof of customer delivery.
- A nominated Courier reference is not proof of Identity verification, active Logistics admission or Mission eligibility.
- An authorization snapshot is not a readiness event and does not imply that preparation has finished.
- A status label alone is not an authorization or custody proof.
- No stock restoration, return disposition or refund outcome is implied by these source records.

All OI/SI acceptance requirements remain open until owner-side source tests, cross-domain contract tests, concurrency/failure tests and E2E evidence pass. Freeze and implementation gates remain NO-GO.