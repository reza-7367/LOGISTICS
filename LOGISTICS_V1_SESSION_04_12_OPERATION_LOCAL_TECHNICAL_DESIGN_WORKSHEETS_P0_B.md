# Session 04.12 — Operation-Local Technical Design Worksheets (P0-B)

- Date: 2026-11-30
- Repository/branch: `reza-bagheri66/LOGISTICS` / `main`
- Baseline: Session 04.10 and 04.11; Session 03.09/03.13/03.14/03.16/03.26; OP Matrix; Recipient Identity/Notification Contract; Return/Stock Disposition Contract; LOG-466 / LOG-579.
- Type: documentation-only, technology-neutral operation design
- Status: **WORKSHEETS PREPARED — PHYSICAL DESIGN NOT FROZEN — IMPLEMENTATION NOT AUTHORIZED**
- Scope: final recipient-bound delivery proof, physical return/Custody continuity, and FacilityHold cause/release concurrency.
- Exclusions: no code, API, payload, schema, ORM, SQL/DDL, Migration, database/transaction/lock choice, provider, retry/timeout numeric value, executable test, CI or runtime proof.

## 1. Purpose and non-duplication boundary

Session 04.11 prepared operation-local worksheets for Mission acceptance, Store Pickup/NO_HANDOVER and Courier-to-Courier handoff. This session completes the remaining three operation families identified in Session 04.10:
1. recipient-bound final Delivery Proof;
2. return transport, Custody continuity and Store physical receipt;
3. FacilityHold cause aggregation, resolution, release and movement races.

The canonical Operational Proof Matrix remains the only OP register. LOG-466 remains the canonical FacilityHold concurrency specification and its FH-C/FH-F identifiers remain the FacilityHold proof register. No new OP/FH/MAC/CF identifier, lifecycle, entity, status, event envelope, global idempotency key or parallel proof register is introduced.

Existing authority remains unchanged:
- Orders owns order-time recipient/contact/destination snapshots and commercial return/cancellation/refund decisions.
- Accounts/Identity owns authentication and verified identity claims actually supported by its source.
- Logistics owns Shipment-scoped authorization decisions, delivery/return transport, Mission/Assignment and Custody lineage.
- Stores owns receiving actor authority, physical receipt and inspection evidence.
- Stores/Product (current audited stock authority) owns stock/reservation disposition and acknowledgement.
- Cause source/qualification/disposition and FacilityHold authority remain governed by their existing owner/policy contracts; LOG-557 and related authority questions remain open.
- Finance owns earning, reversal/adjustment and payout operations.

These worksheets specify logical operation boundaries only. They do not prove source acceptance, provider capability, physical atomicity or execution.

---

## 2. Worksheet D — Recipient-bound final Delivery Proof

### 2.1 Existing proof anchors

- OP-20: final proof must match Shipment and the Courier who holds recognized Custody at proof time; qualifying earning attribution follows the pinned policy.
- OP-21: Assignment without recognized Custody cannot authorize final delivery or earning.
- OP-22: recipient challenge is Shipment-/purpose-scoped, current and unused; replay/expiry/rate-limit/wrong-Shipment are denied.
- OP-23: each Shipment in a Batch/Mission is independently delivered or failed; no sibling state/earning propagation.
- OP-24: duplicate or late proof after correction/return is idempotently reconciled; material conflict preserves history.
- OP-35: representative grant must be authoritative, attributable, scoped to recipient + Shipment + purpose + effective time, valid and unconsumed; phone/OTP possession alone is insufficient.
- Related existing contracts: Recipient Identity/OTP/Notification Contract §§1–9; Assignment/Custody Handoff Contract; Courier Finance Transaction Proof Specification CF-01..CF-20; Session 03.26 terminality and finance non-propagation.

### 2.2 Preconditions and authoritative facts

A final Delivery Proof may be considered only when all of the following are true for the exact Shipment:
- Orders' immutable order-time recipient/contact and destination snapshot is known and its source revision is accepted for the Shipment generation;
- the person receiving the goods is the authorized recipient or a representative with a verifiable grant from the authority designated by the approved recipient policy;
- the challenge/proof, if OTP is selected, is bound to this exact Shipment and explicit purpose, the recipient snapshot or approved representative, and current authorization;
- the Courier principal is authenticated and is the recognized current Custody holder immediately before delivery;
- the Shipment's Custody lineage is complete and reconciled, with no unresolved prior Pickup/handoff/return operation that could change the recognized holder;
- proof time and destination evidence satisfy the approved policy; a GPS point, Courier self-attestation, Mission completion or generic image alone is insufficient;
- the Shipment has not already reached a conflicting terminal physical outcome or unresolved correction/review state.

Buyer, orderer, payer and recipient remain distinct. A phone number or OTP does not independently establish recipient identity, representative authority, parcel condition or physical transfer.

### 2.3 Identity, scope and ownership

| Fact/operation | Authority |
|---|---|
| Order-time recipient/contact/destination snapshot and revision | Orders |
| Account authentication / verified-phone evidence, where supported | Accounts/Identity |
| Representative grant issuer, scope, validity and revocation | Owner designated by recipient authorization policy; currently OPEN |
| OTP challenge issuance/consumption and secure channel semantics | Identity/OTP owner if selected; not yet identified/verified |
| Courier principal and operational eligibility | Identity / Logistics within their boundaries |
| Recognized current Custody and delivery operation outcome | Logistics |
| Notification submission/delivery receipt | Notification owner/provider, not established |
| Earning posting/release/reversal | Finance |

The final-proof operation identity must be Logistics-owned and stable for one Shipment-specific delivery attempt/proof submission. A recipient challenge has its own purpose-bound identity and lifecycle under the eventual Identity contract. Neither identity is a global cross-domain key.

### 2.4 Local durable facts and atomicity boundary

The Logistics-owned accepted Delivery Proof outcome must logically bind:
- exact Shipment and fulfillment generation;
- recipient and destination snapshot references/revisions;
- authorized recipient or representative grant reference and decision;
- exact Courier principal and recognized prior Custody holder;
- exact delivery attempt and proof evidence references;
- challenge identity/purpose/consume result where OTP is selected;
- authoritative proof time and policy revision;
- resulting Shipment delivery fact and immutable provenance;
- a stable outcome discoverable after replay or lost acknowledgement.

The challenge owner must independently enforce single-use consumption. Logistics must not assume a distributed atomic transaction spanning Identity, Orders, Notification and Finance. If challenge consumption and Logistics proof acceptance cannot be committed together, the cross-domain protocol must define a safe pending/UNKNOWN reconciliation path that cannot consume a challenge for one Shipment and accidentally accept another, nor create two accepted proofs.

The exact local atomic unit, sequencing protocol and compensation/reconciliation mechanism are platform- and owner-dependent and remain unselected.

### 2.5 Linearization and competing outcomes

There must be one authoritative Logistics acceptance point for final proof of the exact Shipment generation and delivery attempt, guarded by the expected current Custody holder/revision and absence of a conflicting terminal physical outcome.

At that point:
- the proof's Courier must equal the recognized holder immediately before delivery;
- a competing return/receipt/correction or second final proof must not silently win through last-write-wins;
- the proof is scoped to one Shipment even when multiple Shipments share a Mission or Courier;
- the same accepted proof cannot create a second delivered outcome or second qualifying earning trigger.

OTP consumption has a separate Identity-owned single-use point. Its outcome is evidence consumed by the Logistics decision, not a substitute for Custody or physical delivery. The order and reconciliation rules between these owner-local points must be explicitly proven before implementation.

No DB isolation, lock, compare-and-set, outbox/inbox or provider sequence is selected here.

### 2.6 Replay, UNKNOWN and conflict

- Same delivery operation identity + same immutable evidence: return/reference the original result; no second delivery or earning trigger.
- Same identity + altered Shipment, generation, Courier, recipient, destination, grant, purpose or proof: quarantine/conflict; never overwrite.
- Challenge already consumed, expired, revoked, superseded, wrong-purpose or wrong-Shipment: deny.
- Challenge consume acknowledgement UNKNOWN: do not mint an unrelated challenge or claim delivery; reconcile the original challenge identity with its owner.
- Logistics acknowledgement lost after possible commit: outcome UNKNOWN; reconcile the original delivery operation identity against Logistics' authoritative Shipment/Custody/proof lineage.
- A prior Courier Assignment without Custody is insufficient. A current Assignment that differs from recognized Custody is not enough to transfer or authorize delivery.
- A conflicting late proof after return/correction enters review with original and successor evidence preserved; it does not overwrite the return or correction.
- Representative grant UNKNOWN or unavailable remains pending/review; no fallback to phone/OTP-only authority.

### 2.7 Downstream effects and Finance boundary

Customer notification, tracking/map update and provider receipt are downstream effects. A queued/submitted notification is not delivered; delivery of an OTP message is not proof the recipient used it or received the parcel.

A valid final proof with complete Custody lineage may qualify the primary Courier earning under the pinned policy. Finance independently validates and records the earning in its own lifecycle (including PENDING versus AVAILABLE). Delivery Proof does not itself authorize payout, remove a Finance hold, refund the customer, reverse commission or split earnings among prior Couriers.

### 2.8 Reconciliation and adversarial cases

Logistics reconciles its delivery attempt, Shipment terminal fact and Custody lineage. Orders reconciles recipient/destination source corrections. Identity/authorized grant owner reconciles authentication, challenge and grant validity. Notification owner reconciles provider delivery. Finance reconciles earning/posting.

Required cases, reusing OP-20..OP-24, OP-35 and CF proof cases:
- current Custody holder submits valid recipient-bound proof;
- active Assignment Courier is not the recognized Custody holder;
- recipient differs from buyer/orderer/payer;
- guest recipient with only Shipment-scoped access;
- representative grant valid for a different Shipment, purpose or time;
- grant revoked/superseded while proof is pending;
- OTP replay, expiry, wrong purpose, wrong Shipment, rate limit or consume UNKNOWN;
- two final proof submissions race for one Shipment;
- proof races with authorized return initiation/transfer or a correction;
- one Shipment in a multi-Store Mission is delivered while a sibling fails/returns;
- proof commit succeeds but response is lost;
- late conflicting proof arrives after return or correction;
- Finance receives duplicate qualifying event or an UNKNOWN posting.

Required safe result: no delivery without recipient authorization and current recognized Courier Custody; no cross-Shipment access; no double proof/earning trigger; no batch-wide terminality; no automatic financial or stock side effect.

### 2.9 Platform/owner decisions left open

- Identity/OTP owner and verified-phone semantics;
- whether OTP is used for access, final proof or both with separate purposes;
- representative grant issuer, delegation policy and revocation/effective-time guarantee;
- provider delivery semantics and failure/reconciliation evidence;
- recipient/destination correction rules after dispatch;
- proof evidence and privacy retention policy;
- exact local physical atomicity and cross-owner reconciliation protocol;
- executable independent-connection, provider and replay proof.

No OTP parameter, provider, API, schema, retention period or implementation is selected.

---

## 3. Worksheet E — Return transport, Custody continuity and Store physical receipt

### 3.1 Existing proof anchors

- OP-25: pre-Custody cancellation requires Orders authority and terminal Logistics NO_HANDOVER before stock-owner effect.
- OP-26: post-Custody cancellation is controlled exception/return; recognized Custody remains with Courier until proven disposition.
- OP-27: Courier return arrival is not Store receipt; Store physical receipt must be confirmed.
- OP-28: Store receipt followed by damaged/unknown inspection does not create sellable stock.
- OP-29: return event/stock acknowledgement replay cannot duplicate stock effect; conflict belongs to stock owner.
- OP-34: timeout after possible acceptance remains UNKNOWN and is reconciled using original operation identity.
- Related existing contracts: Return/Inspection/Stock Disposition Contract §§1–10; Pickup/Cancellation/Custody Contract; Sessions 03.09, 03.14, 03.16 and 03.26; MAC-01..40 and existing CF crosswalk.

### 3.2 Preconditions and authority chain

A return transport must be initiated only from an Orders-owned authorized commercial instruction or another explicitly approved operational authority. The instruction must identify the exact Shipment generation, whole-Shipment scope under the conservative V1 baseline, authorized destination and revision.

Before a return Assignment/transport proceeds:
- the current recognized Custody holder and exact Shipment scope are known;
- any original Pickup/handoff/delivery operation with possible physical effect is reconciled;
- the return destination is authorized and its relevant Facility/Cause/Hold movement compatibility is known under approved policy;
- the return plan/Assignment is an explicit Logistics-owned operation, not a side effect of cancellation or Facility closure;
- any destination change is an authorized plan revision before redirection; prior plan and evidence remain immutable.

Orders owns commercial return/cancellation/refund. Logistics owns return transport, Assignment, Courier Custody while in transit and Shipment-scoped return evidence. Stores owns receiving actor authority, physical receipt and inspection. Stores/Product owns stock/reservation disposition and acknowledgement.

Whole-Shipment return remains the conservative V1 baseline. Partial receipt is a discrepancy/review, not an implicitly completed partial return or automatic stock adjustment.

### 3.3 Identity and operation ownership

| Operation/fact | Authority and identity |
|---|---|
| Commercial return/cancellation instruction | Orders-owned source identity and revision |
| Return authorization and exact Shipment/destination scope | Orders or other approved business authority; revision-bound |
| Return Mission/Assignment | Logistics-owned operation identity and immutable plan revision |
| Courier arrival at destination | Logistics assertion by authenticated assigned Courier; arrival only |
| Store physical receipt | Stores-owned action/receipt identity, exact Shipment/scope and authorized actor revision |
| Custody transfer to Store | Logistics decision based on valid Stores receipt and expected prior Courier Custody |
| Inspection/disposition | Stores/Product owner-local operation identity |
| Stock/reservation effect | Stores/Product stock-owner identity and acknowledgement |
| Customer refund/payment reversal | Orders/payment/Finance owner-local operation |

These identities are distinct. A return instruction does not act as a Store receipt; a Store receipt does not act as stock disposition; a stock acknowledgement does not close an Orders refund.

### 3.4 Local durable facts and Custody transition

Logistics must preserve:
- original Shipment and fulfillment generation;
- return instruction identity/revision and authorized scope;
- prior recognized Custody holder;
- return Mission/Assignment and plan revision;
- each arrival/transport assertion and its provenance;
- Stores receipt reference, authorized actor and physically confirmed scope;
- any discrepancy/exception reference;
- the exact Custody predecessor/successor and resulting recognized holder;
- UNKNOWN/replay/reconciliation history.

The physical Store receipt is recorded by Stores under its own authority. Logistics recognizes the Custody transfer only after consuming an authoritative, matching receipt fact and verifying that the expected prior Custody holder/revision is still current. Courier arrival, geofence, Store opening, notification or return intention cannot transfer Custody.

If Stores receipt is partial or quantity/condition differs, only the physically confirmed scope may be acknowledged by Stores; under the V1 whole-Shipment baseline, the Shipment return remains in discrepancy/review rather than silently closing as fully returned. The exact handling of physically separated parcels/items requires owner-approved granularity before any partial-return implementation.

### 3.5 Linearization and competing operations

There is one Logistics-owned Custody transition point from the recognized Courier holder to Store for the exact Shipment/scope. It must be guarded by the expected prior Custody revision and an authoritative Stores receipt.

The operation must arbitrate against:
- final delivery proof;
- another return/handoff attempt;
- Store receipt replay or conflicting receipt;
- destination revision/change;
- FacilityHold/Cause restriction or retirement/closure;
- delayed or UNKNOWN prior Pickup/handoff evidence.

No last-write-wins, arrival timestamp, GPS, return Mission closure or Orders cancellation may replace this Custody proof. If the prior operation is UNKNOWN, retain the last recognized holder and reconcile that operation before reassignment or downstream receipt/stock action.

Stores receipt and Logistics Custody transition are cross-owner facts and are not assumed to share one database transaction. A lost acknowledgement after possible Store acceptance must remain UNKNOWN until Stores and Logistics reconcile their original owner-local operation identities.

### 3.6 Replay, UNKNOWN and conflict

- Same return instruction identity/revision and same scope: idempotent; no second return plan effect.
- Changed destination/scope under same identity: conflict; requires authorized successor revision, not overwrite.
- Same Store receipt identity + same content: idempotent.
- Same Store receipt identity + changed Shipment, actor, scope, quantity, condition or destination: conflict/quarantine under Stores authority.
- Courier arrival only: arrival recorded, no Custody transfer.
- Store receipt possible but acknowledgement lost: UNKNOWN; no blind duplicate receipt/stock command and no inferred absence of receipt.
- Logistics Custody update possible but acknowledgement lost: UNKNOWN; reconcile original transition identity and lineage.
- Stock disposition/acknowledgement UNKNOWN: physical receipt remains distinct; do not retry as a new stock operation or infer stock outcome.
- Inspection pending/damaged/unknown: no sellable-stock inference.
- Commercial refund/cancellation remains independent; neither refund nor return transport rewrites the other domain's history.

### 3.7 External effects and finance boundary

Customer updates and Notifications are downstream effects. Finance may separately assess return/attempt compensation or reversal only under an approved policy and its own evidence. Return authorization, failed delivery, Store receipt, inspection or stock disposition does not automatically create/reverse Courier earning, PinMarket commission, customer refund or payout.

Logistics never mutates stock, releases reservation, declares goods sellable or posts financial entries.

### 3.8 Reconciliation and adversarial cases

Orders reconciles commercial instruction and refund. Logistics reconciles transport/Assignment/Custody. Stores reconciles receiving actor and physical receipt. Stores/Product reconciles inspection, disposition and stock operation. Finance reconciles any authorized earning/reversal/payout.

Required cases, reusing OP-25..OP-29/34 and existing MAC/CF anchors:
- cancellation/return requested before Pickup while Pickup is UNKNOWN;
- return initiated after recognized Courier Custody;
- Courier arrival with no Store receipt;
- Store receipt acknowledgement lost after possible acceptance;
- Stores actor is unauthorized, revoked or bound to another Store/Shipment;
- whole-Shipment expected but partial physical receipt observed;
- receipt quantity/condition differs from expected;
- Store receipt confirmed but inspection remains pending;
- damaged/quarantined/disposal disposition;
- stock owner command acknowledged, duplicated or UNKNOWN;
- destination changes while Courier is en route;
- active Cause/Hold makes destination or movement compatibility unknown;
- Facility closes/retires during return;
- delivery proof and return receipt race for the same Shipment;
- one Shipment in a Batch returns while sibling Shipments continue independently.

Required safe result: recognized Custody never disappears; no false Store receipt; no automatic stock or refund; no silent destination rewrite; no full-return inference from partial receipt; no cross-Shipment effect.

### 3.9 Platform/source decisions left open

- Orders return authorization source and revision guarantees;
- Stores receiving actor authority and immutable receipt evidence;
- whole-Shipment/partial-return capability beyond conservative V1 baseline;
- Store/Product inspection/disposition vocabulary and stock acknowledgement;
- platform-specific local atomicity and cross-owner reconciliation;
- Cause/Hold movement compatibility and destination approval;
- audit/privacy retention and correction authority;
- reproducible failure/replay/concurrency proof.

No stock API, destination schema, physical model, transaction or implementation is selected.

---

## 4. Worksheet F — FacilityHold cause aggregation, resolution, release and movement races

### 4.1 Existing proof anchors and binding invariant

- LOG-466 is the canonical operation-level FacilityHold proof specification.
- H-A is binding: **for each CustodyUnit, at most one FacilityHold may be active at any point in the logical domain history/current operational view.** Multiple causes may contribute to that one logical active hold.
- FH-C01..FH-C12 cover concurrent cause creation, duplicate causes, add/resolve races, concurrent resolutions, final-cause resolution versus new blocking cause, concurrent release, release/movement and activation/movement races, stale source notifications, delayed causes, reconciliation races and authority revocation.
- FH-F01..FH-F12 cover pre-acceptance, lost acknowledgements, partial cause/hold activation, audit/provenance failure, lost resolution/release acknowledgements, interrupted final resolution/release, new cause during release, process crash, reconciliation crash, duplicate source event and conflicting evidence.
- LOG-579 / Session 03.09 and Session 03.16 define non-substitution, Custody continuity and correction lineage. LOG-557 and related scope/movement policy remain OPEN.

This worksheet does not redefine H-A, create a second FacilityHold lifecycle or choose how causes/holds are physically represented.

### 4.2 Preconditions and authoritative inputs

Every cause operation must bind to:
- one unambiguous CustodyUnit identity;
- one source/incident/inspection/quality event identity and revision, where applicable;
- cause identity, class, provenance, scope and effective basis;
- actor identity and cause-class-specific authority;
- current cause/hold aggregate view and expected revision;
- any independent evidence/review required by the approved authority policy.

A cause assertion is a claim, not qualified truth. Qualification, disposition, scope transition, correction/revocation and applicability remain separate facts. Arrival order does not supersede source revision or authority.

The active hold remains a single logical aggregate per CustodyUnit. Distinct valid causes must remain distinguishable; duplicate delivery of one logical cause must not multiply its effect.

### 4.3 Identity, ownership and local operation boundaries

| Operation | Required owner-local identity/facts |
|---|---|
| Assert/qualify a Cause | Cause source/authorized reviewer; exact CustodyUnit, cause identity, source revision, provenance and scope |
| Create/activate or add to FacilityHold | Logistics-owned hold operation against one CustodyUnit and expected aggregate view; H-A enforced |
| Resolve/contest/withdraw/supersede a Cause | Authorized cause owner/reviewer; exact Cause identity/revision and distinct disposition |
| Determine release eligibility | Logistics evaluates complete current applicable blocking-cause set; eligibility is not release |
| Release FacilityHold | Separately authorized Logistics operation with actor, reason, independent review where required and expected aggregate revision |
| Reconcile invariant breach | Named authorized independent reviewer and append-only repair lineage; never silent merge/delete |
| Permit a Shipment/Custody movement | Existing operation owner plus approved cause/scope/movement policy; hold state is an input, not a Custody transition |

No global operation identity is introduced. Each cause assertion/disposition, hold activation/release and movement operation retains its own stable identity and source lineage.

### 4.4 Durable facts and local atomic units

For a cause addition to an existing active hold, the logical result must preserve the existing sole active hold and add the new distinguishable cause without overwriting existing causes.

For first activation, the logical result must establish one active hold and its initiating cause/provenance without leaving a partially active, untraceable state.

For cause resolution, only the addressed Cause receives a new disposition. Sibling Causes remain unchanged. The aggregate remains active while any applicable blocking Cause remains unresolved.

For hold release, the logical result must prove:
- exactly one active hold for the CustodyUnit was evaluated;
- complete current cause set and any correction/supersession lineage were revalidated;
- no applicable blocking cause remains unresolved;
- release actor, authority, reason and required independent review are present;
- no competing cause addition or source revision invalidated the eligibility view;
- one release disposition is recorded, preserving all prior causes and hold history.

A release-eligibility calculation is not itself a release. A cause resolution is not itself a release. A FacilityHold does not transfer Custody or itself prove that any physical movement occurred.

The exact physical aggregate, transaction boundary and enforcement mechanism remain unselected.

### 4.5 Linearization and concurrency

The operation-level proof must preserve H-A under independent concurrent requests. For each CustodyUnit:
- two different causes arriving concurrently with no active hold converge on one active hold with both valid causes retained;
- duplicate same-cause requests create one logical cause effect;
- concurrent cause additions and resolutions preserve all authoritative outcomes;
- final blocking-cause resolution racing with a new blocking cause must not release on a stale cause set;
- concurrent release attempts produce at most one logical release;
- cause/hold activation or release racing with dispatch, handoff, return or other Custody movement cannot be evaluated against a stale "no hold"/"released" view.

The exact linearization point and movement cut-off predicate must be operation-specific and justified against the actual platform. LOG-466 expressly leaves open which movement types a Hold blocks. No universal movement ban or blanket movement permission is inferred.

Until the cause-specific movement compatibility and authority policy is approved, an operation whose safety depends on unknown Hold compatibility remains blocked/escalated. This is a fail-closed design stance, not a new business policy that every movement is prohibited.

### 4.6 Replay, UNKNOWN and conflict

- Same cause operation identity + same source/revision/content: idempotent; one logical cause.
- Same identity + altered CustodyUnit, source, scope, actor or evidence: quarantine/conflict.
- Distinct causes from distinct authoritative sources remain distinct even if semantically similar; equivalence/deduplication policy remains owner-dependent.
- Cause resolution replay returns the same disposition; stale revision cannot overwrite a newer disposition.
- Cause resolution never implies aggregate Hold release.
- Hold release acknowledgement UNKNOWN: Hold is not presumed released; reconcile original release identity and current cause set.
- New blocking cause during release: stale release cannot silently defeat the cause; resolve under one authoritative ordering.
- Multiple active Holds observed for one CustodyUnit: declare H-A invariant breach; preserve all records, block affected operations, appoint authorized review and record an append-only reconciliation successor. Do not select by insertion order, delete, merge or silently choose oldest/newest.
- Audit repair or recovery-case closure is not Cause disposition, Hold release, Custody transfer or operation success.

### 4.7 Custody and movement interaction

FacilityHold is an operational restriction, not a physical holder. It does not move a Shipment or CustodyUnit, and physical arrival does not resolve a Cause or release a Hold.

Before a movement proceeds, the responsible operation must evaluate:
- exact CustodyUnit and applicable Cause scope;
- movement class (dispatch, facility-internal movement, inter-facility transfer, Courier handoff, inspection/repack, return/recall, emergency safety movement);
- approved compatibility for each applicable cause class;
- required authority, destination safety and independent review;
- current Hold/cause revision and any competing operation.

LOG-466 leaves movement classes and cause-specific permissions open. LOG-557 leaves scope transition/destination receipt policy open. This worksheet therefore does not select a movement matrix, exception authority, emergency override or automatic Hold migration.

### 4.8 Reconciliation and adversarial cases

Logistics reconciles its aggregate active-Hold view and operational movement gating. The authoritative cause source/reviewer reconciles cause facts and dispositions. An independent authorized reviewer handles H-A invariant breaches and append-only repair.

Required cases, reusing FH-C01..FH-C12 and FH-F01..FH-F12:
- two distinct cause assertions race when no active Hold exists;
- same cause is concurrently duplicated;
- a cause is added while another is resolved;
- two causes resolve concurrently;
- final blocking cause resolves while new blocking cause is added;
- two release attempts race;
- release races with dispatch/Custody transfer;
- activation races with dispatch/Custody transfer;
- delayed stale cause arrives after a newer disposition;
- actor authority is revoked during resolution/release;
- release commits but acknowledgement is lost;
- cause/hold activation and audit recording fail at different boundaries;
- process or reconciliation crashes during repair;
- two active Holds are observed for one CustodyUnit;
- movement compatibility or destination scope is unknown.

Required safe result: H-A preserved or explicitly declared breached; no lost Cause; no premature release; no stale movement authorization; no silent history rewrite; no inferred Custody transfer.

### 4.9 Platform/policy decisions left open

- canonical Cause identity/equivalence and active-Hold lifecycle semantics;
- cause-class authority, independent review, delegation and conflict-of-interest rules;
- LOG-557 scope transition, Facility-local/unit-wide applicability and destination receipt;
- operation-specific movement compatibility and emergency exceptions;
- physical aggregate/transaction/constraint/locking mechanism after platform baseline;
- audit/provenance outage, repair authority and retention policy (LOG-487/ASR remain open);
- exact retry/escalation SLA and reconciliation staffing;
- executable independent-connection concurrency and crash/recovery proof.

No schema, status enum, table cardinality, database, lock, retention duration or implementation is selected.

---

## 5. Cross-worksheet invariants and dependencies

1. **Delivery proof requires recognized Custody.** Assignment is not possession; only the current recognized Courier holder may be attributed final delivery under the approved recipient proof.
2. **Recipient authorization is independent.** OTP/phone possession alone is not identity, representative authority, Custody or physical-delivery proof.
3. **Shipment scope remains isolated.** Delivery, failure, return, receipt and proof correction are evaluated per Shipment; Mission/Batch completion cannot infer sibling outcomes.
4. **Return does not erase Custody.** The last recognized holder remains authoritative until a valid Shipment-scoped receipt/handoff/delivery transition is proven.
5. **Receipt is not disposition.** Store receipt, inspection, stock disposition/acknowledgement and Orders refund remain distinct owner facts.
6. **FacilityHold does not move goods.** H-A governs one active Hold per CustodyUnit; Cause resolution, release eligibility, actual release and movement authorization remain separate.
7. **UNKNOWN is non-terminal.** Lost acknowledgement or timeout after possible acceptance is reconciled using the original owner-local operation identity.
8. **No silent correction.** Original proof, cause, receipt, Custody and audit facts remain preserved; corrections are attributable successors.
9. **No cross-domain transaction assumption.** Orders, Identity, Logistics, Stores/Product, Notification and Finance own separate facts and acknowledgements.
10. **No technology inference.** Logical requirements do not establish database isolation, locks, outbox/inbox, provider delivery or runtime correctness.

| Dependency | Needed from | Current disposition |
|---|---|---|
| Actual runtime/database/topology and transaction guarantees | Platform/technical owner | OPEN — not verified |
| Orders recipient/destination and return-instruction source acceptance | Orders source owner | OPEN |
| Identity authentication, verified-phone, OTP and representative grant guarantees | Identity/recipient policy owner | OPEN |
| Notification provider/receipt semantics | Notification owner | OPEN |
| Stores receiving actor, receipt and inspection source acceptance | Stores source owner | OPEN |
| Stock disposition and acknowledgement; post-dispatch stock correction | Stores/Product Stock Owner | Separate blocker; NOT IMPLEMENTED / NOT PROVEN |
| Cause source, scope, authority and movement compatibility | Cause/Facility policy owners | OPEN; LOG-557 remains OPEN |
| FacilityHold physical enforcement and audit/repair authority | Logistics/platform/control owners | NOT DESIGNED AGAINST VERIFIED BASELINE / NOT RUN |
| Finance earning/reversal/payout conformance | Finance owner | OPEN |
| Proof execution | Approved runtime and independent reviewer | OP-01..OP-35 and FH-C/FH-F remain NOT EXECUTED / NOT RUN |

## 6. Session 04.12 disposition

- Three operation-local worksheets prepared: recipient-bound final Delivery Proof; return transport/Custody continuity/Store receipt; FacilityHold cause aggregation/resolution/release and movement races.
- Existing OP-20..OP-29, OP-34, OP-35, FH-C01..FH-C12 and FH-F01..FH-F12 reused; no new proof identifier/register created.
- LOG-466 H-A remains unchanged and binding.
- Whole-Shipment return remains conservative V1 baseline; partial receipt remains discrepancy/review, not an approved partial-return feature.
- Recipient OTP/provider and representative-grant policies remain owner-dependent and unapproved.
- Cause scope, movement compatibility, destination safety and emergency exception remain open; no universal movement ban is asserted.
- Platform/database/transaction/isolation/lock/outbox/inbox/schema/retry/timeout values NOT SELECTED.
- Orders/Stores/Identity/Notification/Finance and Cause/Facility owner evidence remains OPEN.
- Product post-dispatch stock correction remains NOT IMPLEMENTED / NOT PROVEN.
- Shared release remains NO-GO.
- Contract Freeze: NOT APPROVED.
- Physical Design Freeze: NOT APPROVED.
- Implementation Authorization: NOT APPROVED.
- OP-01..OP-35: NOT EXECUTED; FH-C/FH-F: NOT RUN.
- Documentation only: no code, API, schema, migration, test, CI, provider call or runtime proof performed.

**Next bounded step:** perform a consolidated dependency/evidence closure board across Sessions 04.05–04.12, mapping each existing blocker to its exact source owner, evidence artifact and acceptance condition. In parallel, obtain the actual platform baseline. Do not draft more generic lifecycle documents or select physical mechanisms until the evidence is available.
