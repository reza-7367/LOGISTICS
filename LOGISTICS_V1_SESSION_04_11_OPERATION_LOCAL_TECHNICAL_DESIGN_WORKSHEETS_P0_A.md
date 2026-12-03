# Session 04.11 — Operation-Local Technical Design Worksheets (P0-A)

- Date: 2026-11-30
- Repository/branch: `reza-bagheri66/LOGISTICS` / `main`
- Baseline: Session 04.10; Session 03.20; Session 03.25; LOG-465; canonical Operational Proof Matrix; Assignment/Custody Handoff Contract; Pickup/Cancellation/Custody Contract.
- Type: documentation-only, technology-neutral operation design
- Status: **WORKSHEETS PREPARED — PHYSICAL DESIGN NOT FROZEN — IMPLEMENTATION NOT AUTHORIZED**
- Scope: three high-risk Logistics-owned operation families, using existing proof IDs only.
- Exclusions: no code, API, payload, schema, ORM, SQL/DDL, Migration, database/transaction/lock choice, provider, retry/timeout numeric value, executable test, CI or runtime proof.

## 1. Purpose and non-duplication boundary

Session 04.10 identified six operation families for bounded technical closure. This session advances the first three:
1. competing Mission/Assignment acceptance;
2. Store Pickup and terminal NO_HANDOVER;
3. Courier-to-Courier physical handoff.

The canonical Operational Proof Matrix remains the only OP register. No new proof ID, state machine, entity, event envelope, global sequence, global idempotency key or transport pattern is introduced. Session 03.20 remains authoritative for identity/revision/acknowledgement/UNKNOWN vocabulary; Session 03.25 and the existing contracts remain authoritative for lifecycle and Custody semantics; LOG-465 remains the cross-domain transaction/concurrency proof plan.

A worksheet specifies the required local facts and proof boundary. It does not assert that a source contract is accepted, a physical mechanism exists, or a proof has run.

## 2. Worksheet A — Competing Mission/Assignment acceptance

### 2.1 Existing proof anchors

- OP-03: accepted Assignment covers the complete immutable Mission manifest.
- OP-10: competing Couriers accepting the same offered Mission have exactly one winner.
- OP-11: accepted manifest cannot be changed in place.
- OP-12: partial Batch reassignment is Shipment-scoped and sequential.
- OP-13: pre-Pickup closure/reassignment preserves history and does not transfer Custody or create earning.
- OP-14: a new Assignment does not displace an existing physical Custody holder.
- Existing logical authority: Session 03.25; Assignment/Custody Handoff Contract §§2–3; LOG-465 dispatch/assignment concurrency cases.

### 2.2 Preconditions and authoritative inputs

Before an acceptance can be considered:
- the Mission exists in Logistics and is in an offerable condition under the approved dispatch policy;
- the offer identifies one exact Mission manifest revision, including the complete Shipment membership and the execution commitments visible to the Courier;
- every included Shipment is individually eligible for that offered work under the current Logistics decision and pinned source facts;
- the accepting Courier identity and current Logistics eligibility are authenticated and evaluated for the exact offer;
- the acceptance command is bound to the exact offer/manifest revision and one stable operation identity;
- expiry, revocation, suspension and material eligibility-change behavior must be resolved under the applicable owner policy; this worksheet does not invent an expiry or retroactive-revocation rule.

Orders remains authority for commercial VendorOrder/fulfillment facts. Stores remains authority for Store readiness and Store actor authority. Logistics owns the Mission offer, arbitration result and Assignment record.

### 2.3 Identity and ownership

| Item | Required authority |
|---|---|
| Mission identity and manifest revision | Logistics |
| Offer/acceptance opportunity identity | Logistics; one identity per actual offer opportunity |
| Acceptance operation identity | Logistics-owned operation; the client must preserve and reuse the issued identity for retry/reconciliation of that same acceptance |
| Courier principal/eligibility evidence | Identity and Logistics, within their respective authority |
| Assignment identity and accepted scope | Logistics |
| Shipment identity/source revision | Existing source domain and accepted Logistics snapshot; never reissued by Assignment |

No shared/global idempotency namespace is required. A new offer opportunity is not a retry of the prior offer. A retry of one acceptance must not silently become a new acceptance operation.

### 2.4 Owning aggregate and durable facts

The arbitration boundary is the exact Mission offer and its manifest revision. The successful local outcome must durably establish, as one logically indivisible Logistics result:
- the winning acceptance operation and Courier;
- the exact accepted Mission manifest revision and complete Shipment scope;
- one canonical accepted Assignment reference and its initial status/history;
- the offer's consumed/closed-for-acceptance outcome, or an equivalent authoritative fact preventing a second winner;
- the decision's provenance and references to the eligibility/source revisions used.

A losing attempt may retain an auditable rejected/already-claimed outcome, but it must not create a second active accepted Assignment for the same offer. Physical persistence and the exact aggregate decomposition remain platform-dependent.

### 2.5 Linearization and competing writes

The operation requires one authoritative winner point for the exact offer. Two or more independent acceptance requests racing against the same offer must resolve to:
- one accepted Assignment for one Courier; and
- explicit losing outcomes for all other requests.

The winner decision must be atomic with the durable fact that prevents another acceptance from winning. A later Mission or offer revision is a distinct opportunity only if Logistics explicitly creates it under policy. A timestamp, notification order, UI display, request arrival order observed by one process, or client-side disable button is not a winner proof.

The physical linearization mechanism (constraint, serialization, lock, compare-and-set or another supported mechanism) is **NOT SELECTED** until the platform/database baseline is verified.

### 2.6 Replay, UNKNOWN and conflict

- Same operation identity + same immutable request: return/reference the original accepted or rejected outcome; never create another Assignment.
- Same operation identity + changed Courier, Mission, manifest revision or scope: conflict/quarantine; do not reinterpret it as a new acceptance.
- Different operation identities racing for one offer: one winner; losers receive an authoritative already-claimed/conflict result.
- Response lost after possible commit: outcome is UNKNOWN until the original operation identity is reconciled against Logistics' authoritative Assignment/offer facts.
- Client retry after UNKNOWN must reuse the original operation identity.
- A new Mission/offer cannot be used to bypass unresolved acceptance or to silently mutate an already accepted manifest.

### 2.7 External effects and reconciliation

Notifications, map updates and Courier UI refresh are downstream effects. They do not elect the winner and must not be part of the assumed atomic boundary unless a later platform/provider design proves otherwise. A stale notification must not create or revive an Assignment.

Logistics is the reconciliation authority for its acceptance and Assignment outcome. Identity is consulted for principal/eligibility facts within its authority; Orders/Stores are consulted only for source-owned facts. Reconciliation must preserve the accepted manifest revision and Assignment history.

### 2.8 Failure cases and proof obligations

Required adversarial cases, reusing OP-03 and OP-10..OP-14:
- simultaneous acceptance from independent clients/processes;
- commit succeeds but response is lost;
- duplicate same-operation request before and after the winner is visible;
- same operation identity replayed with altered Courier or manifest;
- losing Courier receives delayed notification after another Courier won;
- Mission manifest mutation attempted after acceptance;
- Shipment becomes individually blocked while a Batch Mission is being offered/accepted;
- Assignment closes before Pickup and a later Assignment is created;
- new Assignment is accepted while prior Courier still holds physical Custody.

Required safe result: no double winner, no mutable accepted manifest, no hidden reassignment, no inferred Custody transfer, no earning from acceptance, and no loss of historical Assignment lineage.

### 2.9 Platform-dependent decisions left open

- exact durable aggregate and transaction boundary;
- physical arbitration/linearization mechanism and isolation guarantees;
- unique constraints/indexes or equivalent enforcement;
- lock ordering/deadlock handling if locks are required;
- process crash/restart and recovery mechanism;
- operation-specific retry/escalation SLA;
- accepted-offer retention and audit/privacy policy.

No choice is made here.

---

## 3. Worksheet B — Store Pickup, Custody transfer and terminal NO_HANDOVER

### 3.1 Existing proof anchors

- OP-06: Store readiness alone does not establish completed Pickup/Custody.
- OP-07: Courier arrival + Store handover without Courier receipt is incomplete.
- OP-08: the three matching facts complete Store-to-Courier Custody transfer.
- OP-09: same-content replay is idempotent; conflicting same-identity evidence is quarantined.
- OP-25: pre-Custody cancellation requires Orders authority and terminal Logistics NO_HANDOVER before any independent stock-owner effect.
- OP-26: post-Custody cancellation follows controlled exception/return; Custody remains with the Courier until proven disposition.
- Related OP-29/OP-34 remain in the canonical matrix and are not redefined here.
- Existing authority: Pickup/Cancellation/Custody Contract §§2–4 and its authority/NO_HANDOVER addenda; Session 03.20; LOG-465; LOG-579 clarification.

### 3.2 Preconditions and exact scope

Every Pickup attempt must be bound to the same:
- Shipment and its canonical fulfillment generation;
- Store;
- active Assignment and assigned Courier;
- Pickup attempt identity;
- source and authority revisions required by the accepted contract.

Readiness is a dispatch input, not a physical transfer. The three distinct assertions remain:
1. assigned Courier arrival;
2. Store-authorized release/handover;
3. assigned Courier receipt.

The Store actor's action-specific authority and its effective-time/revocation basis are Stores-owned. Courier authentication and Assignment validity are evaluated by Identity/Logistics within their boundaries. Logistics owns reconciliation and the Custody transition.

### 3.3 Identity issuers and facts

| Assertion/operation | Identity authority | Required binding |
|---|---|---|
| Courier arrival assertion | Logistics operation, attributable to authenticated assigned Courier | Shipment + Store + Assignment + Pickup attempt |
| Store release assertion | Stores-owned assertion/authority record, consumed by Logistics | Same Shipment + Store + Assignment + Pickup attempt + actor/grant revision |
| Courier receipt assertion | Logistics operation, attributable to authenticated assigned Courier | Same Shipment + Store + Assignment + Pickup attempt |
| Custody transition/reconciliation | Logistics | Exact three assertions and expected prior Custody revision |
| NO_HANDOVER adjudication | Logistics | Exact Shipment/Pickup attempt plus barrier/reconciliation revision |
| Cancellation decision | Orders | Exact Order/VendorOrder/Shipment generation and Orders source revision |
| Stock/reservation effect | Stores/Product (Stock Owner) | Independent owner-issued stock operation and acknowledgement |

No assertion may be replaced by GPS, geofence, photo, Store opening state, readiness, notification, membership label or one/two of the three required facts.

### 3.4 Local atomic units and durable outcomes

The cross-domain assertions are not one distributed transaction. Each owner records its own attributable assertion. Logistics then evaluates the complete matching evidence set against the expected current Custody and Assignment facts.

The Logistics Custody transition must establish, as one local logical result:
- exact Shipment and Pickup attempt;
- exact prior recognized holder (normally Store for initial pickup);
- exact receiving Courier and Assignment;
- references to all three valid matching assertions and their source revisions;
- one resulting recognized Custody holder and immutable lineage;
- an auditable outcome for the Pickup operation.

If any assertion is missing, mismatched, stale, revoked, contradictory or UNKNOWN, the transition is not complete and the last recognized Custody remains authoritative.

### 3.5 Linearization and cancellation race

The Custody transfer has one Logistics-owned commit point guarded by the expected prior Custody and the exact evidence set. The cancellation barrier is not a competing way to rewrite Custody: Orders owns commercial cancellation; Logistics determines its physical operational consequence.

A pre-Custody cancellation may proceed to its permitted terminal operational outcome only after every potentially accepted Pickup operation for the exact attempt is reconciled and Logistics records a positive, terminal, revision-bound NO_HANDOVER. Absence of events, elapsed time, Courier silence, cancellation intent or a failed UI request is not NO_HANDOVER.

If a positive Store release or Courier receipt may have been accepted, or an operation remains UNKNOWN/conflicted, terminal NO_HANDOVER is blocked. The prior recognized Custody fact is preserved until authoritative reconciliation. If the three facts reconcile positively, the Shipment has transferred Custody and post-Custody cancellation must use the controlled exception/return path.

The exact physical transaction/locking mechanism and the platform's ability to arbitrate concurrent Pickup/cancellation processing remain open.

### 3.6 Replay, UNKNOWN and conflict

- Same assertion identity + same content: idempotent replay, retaining one logical assertion.
- Same assertion identity + changed actor, Shipment, Store, Assignment, attempt, authority revision or content: quarantine/conflict; no overwrite.
- One or two positive assertions: pending/incomplete; no Custody transfer.
- Three matching valid assertions: eligible for one Logistics Custody transition.
- Acknowledgement lost after possible Logistics commit: UNKNOWN; reconcile by original Pickup operation identity and current Custody lineage.
- Any possible positive/accepted handover or receipt prevents NO_HANDOVER until resolved.
- Stale or revoked Store authority cannot be silently accepted; the applicable effective-time policy must be explicit in the accepted Stores contract.
- No retry may mint a fresh operation identity to escape an unresolved prior attempt.

### 3.7 External effects and stock boundary

Customer/store notifications, tracking updates and map changes are downstream effects; none proves physical handover. Logistics does not mutate stock, release reservations or declare returned goods sellable.

After a valid pre-Custody cancellation and terminal NO_HANDOVER, Orders' commercial decision and the Stock Owner's independently authorized stock/reservation operation remain separate. The Stock Owner's acknowledgement—not Logistics' NO_HANDOVER—is evidence of the stock outcome. After Custody transfer, a cancellation request cannot automatically restore stock and must follow OP-26/return policy.

### 3.8 Reconciliation and failure cases

Logistics reconciles Pickup/Custody and its NO_HANDOVER barrier. Stores reconciles its own actor authority and release assertion. Orders reconciles commercial cancellation. Stores/Product reconciles any stock operation.

Required adversarial cases, reusing OP-06..OP-09 and OP-25..OP-26:
- Courier arrival only; Store release only; receipt only; each possible two-of-three combination;
- all three assertions but one refers to a different attempt, Assignment, Store or Shipment;
- Store actor authority revoked or source unavailable around release;
- duplicate same-content and conflicting same-identity assertions;
- Pickup and cancellation concurrent;
- cancellation arrives while one Pickup assertion has an UNKNOWN acknowledgement;
- Custody commit succeeds but acknowledgement is lost;
- delayed positive assertion arrives after a proposed NO_HANDOVER;
- NO_HANDOVER followed by a late message that indicates a potentially accepted physical effect;
- Stock Owner acknowledgement delayed or unknown after valid NO_HANDOVER.

Required safe result: no false Pickup, no false NO_HANDOVER, no double Custody holder, no cancellation-based custody erasure, no Logistics stock mutation and no unproven stock restoration.

### 3.9 Platform/source-dependent decisions left open

- Stores' accepted source interface, revision and authority/revocation guarantee;
- exact Logistics local atomic unit for assertion reconciliation and Custody transition;
- physical concurrency enforcement and expected-Custody compare mechanism;
- durable evidence retention and correction controls;
- recovery and escalation SLA for unresolved physical uncertainty;
- Orders/Stores/Product owner acceptance and source conformance evidence;
- platform-supported transaction semantics and independent-connection proof.

No schema, API or source-owner acceptance is inferred.

---

## 4. Worksheet C — Courier-to-Courier physical handoff

### 4.1 Existing proof anchors

- OP-06: one recognized current Custody holder per Shipment.
- OP-07: Custody changes only after both valid release and receipt assertions reconcile.
- OP-12..OP-14: partial Batch reassignment and Assignment changes do not transfer Custody.
- OP-15: matching release and receipt transfer Custody exactly once.
- OP-16: one-sided confirmation leaves prior Courier as holder.
- OP-17: conflicting Shipment/receiver assertions remain disputed.
- OP-18: exceptional resolution requires named authority, independent evidence and audit.
- OP-19: Batch handoff is evaluated independently per Shipment.
- Existing authority: Assignment/Custody Handoff Contract §§3–4; Session 03.25; LOG-465; Session 03.20.

### 4.2 Preconditions and exact scope

A handoff is an explicit Shipment-scoped physical operation. It is not implied by reassignment, Mission closure, GPS proximity, map status, Courier status, or a new Assignment.

The operation must identify:
- exact Shipment;
- currently recognized releasing Courier;
- intended receiving Courier;
- exact handoff attempt;
- expected prior Custody revision/holder;
- relevant active/next Assignment references and authority basis;
- any required condition/evidence captured under the approved policy.

For a Batch handoff, each Shipment has its own complete evidence and outcome. A batch envelope or one Courier confirmation cannot transfer sibling Shipments.

### 4.3 Identity and assertion ownership

Logistics issues or recognizes one stable handoff-attempt identity per Shipment and intended pair. The releasing Courier's authenticated release assertion and receiving Courier's independently authenticated receipt assertion must both bind to that same identity and exact Shipment/receiver. The operation identity is not a universal message ID and must be reused for retry/reconciliation of that same handoff.

Logistics owns the recognized Custody transition and lineage. Identity owns authentication/principal evidence. A nominated Assignment coordinates the next work but does not confer possession.

### 4.4 Local atomic unit and durable facts

The handoff is cross-actor evidence followed by a Logistics-owned Custody decision. The local transition must durably establish:
- exact handoff attempt and Shipment;
- prior recognized holder and receiving Courier;
- both independently authenticated, matching assertions and their provenance;
- condition/discrepancy references required by the applicable policy;
- one resulting Custody holder and an immutable predecessor/successor lineage;
- a stable completed, pending, disputed or exception outcome.

The transition must be guarded by the expected prior holder/revision. It cannot create dual Custody. The exact data decomposition is not selected.

### 4.5 Linearization and concurrency

There is one Logistics-owned Custody transfer point per Shipment/handoff attempt. Only the complete matching release+receipt pair can make the receiving Courier the recognized holder. Concurrent or delayed operations must not overwrite a later valid Custody transition.

The following races must be explicitly proved:
- duplicate confirmations from either Courier;
- two receiving Couriers nominated for one releasing holder/Shipment;
- two handoff attempts competing against the same current Custody revision;
- handoff racing with final delivery, authorized return or controlled recovery;
- stale Assignment/offer after the physical handoff;
- Batch handoff where only a subset has both confirmations.

The system must resolve against the expected current Custody and operation lineage, not wall-clock order, GPS distance, last-write-wins or UI action order. Physical arbitration remains platform-dependent.

### 4.6 Replay, UNKNOWN and conflict

- Same identity + same assertion: idempotent replay.
- Same identity + changed Shipment, releasing Courier, receiving Courier, condition or assertion: conflict/quarantine.
- Release only or receipt only: pending; prior holder remains recognized.
- Both matching assertions but Logistics commit response lost: UNKNOWN; reconcile the original handoff identity and Custody lineage.
- Different attempt against stale prior Custody: reject or route to controlled reconciliation; do not silently transfer.
- Conflicting evidence: disputed; preserve prior recognized holder pending authorized resolution.
- Emergency/incapacity exception: no automatic inference. A named authority, independent evidence, reason and auditable disposition are required under an approved policy.

### 4.7 External effects and reconciliation

Tracking, notifications and Mission/Assignment display are downstream effects. The receiving Courier must not be shown as physical holder until the Logistics Custody transition is recognized. No earning, fee split or payout effect is inferred from handoff alone.

Logistics reconciles its Custody and handoff outcome. Each Courier's assertion must remain attributable to its authenticated principal. Exceptional handoff authority and evidence standards remain open policy/evidence dependencies.

### 4.8 Failure cases and proof obligations

Required adversarial cases, reusing OP-06..OP-07 and OP-12..OP-19:
- releasing Courier confirms but receiver does not;
- receiver confirms but releasing Courier does not;
- matching pair arrives in reverse order;
- same assertion is replayed; altered assertion reuses same identity;
- receiver differs between the two confirmations;
- prior Custody changes before delayed confirmation arrives;
- Logistics commits transfer but acknowledgement is lost;
- two handoff attempts race for one prior Custody holder;
- delivery or return races with handoff;
- releasing Courier becomes unavailable;
- Batch handoff has mixed complete/incomplete Shipments.

Required safe result: one recognized holder per Shipment; no transfer on one-sided, mismatched or uncertain evidence; no silent reassignment; no false delivery/earning; immutable Custody lineage.

### 4.9 Platform and policy decisions left open

- exact Logistics local atomic unit and physical arbitration mechanism;
- transaction/locking/isolation behavior after platform baseline;
- correction and evidence-retention rules;
- emergency/incapacity and offline handoff policy;
- handoff pending timeout/escalation SLA;
- Courier identity assurance and revocation evidence;
- any condition/photographic evidence policy and privacy retention;
- deterministic independent-connection concurrency and crash/restart proof.

No provider, numeric SLA, schema or implementation is selected.

---

## 5. Cross-worksheet invariants

1. **Assignment is not Custody.** Assignment acceptance never changes the recognized physical holder.
2. **Custody is per Shipment.** A Mission or Batch aggregate cannot transfer sibling Shipments by implication.
3. **One current holder.** Every Custody-changing operation is guarded by the expected prior holder/revision and creates one successor lineage.
4. **Operation identity is owner-local.** Retries and UNKNOWN reconciliation reuse the original operation identity; no global key is introduced.
5. **UNKNOWN is non-terminal.** Timeout or missing acknowledgement proves neither success nor failure.
6. **Conflicts remain visible.** Same-identity altered facts, mismatched actors/scope or competing physical assertions are not resolved by last-write-wins.
7. **External effects are not atomic by assumption.** Notification, map, provider, stock and financial effects remain owned and acknowledged by their respective domains.
8. **Source authority is not borrowed.** Orders, Stores, Identity, Stock Owner and Finance retain their respective authoritative facts.
9. **No history rewrite.** Corrections and exception dispositions preserve original assertions, provenance and Custody lineage.
10. **No implementation inference.** Logical completeness does not prove a physical transaction, constraint, lock, provider or runtime behavior.

## 6. Dependency and closure register

| Dependency | Needed from | Current disposition |
|---|---|---|
| Actual runtime/database/service topology and documented transaction/concurrency guarantees | Platform/technical owner | OPEN — not supplied/verified in this session |
| Orders source acceptance and fulfillment/cancellation revision guarantees | Orders source owner | OPEN; ORD-SC-01..05 not accepted |
| Stores readiness, action-specific authority, release and revision/revocation guarantees | Stores source owner | OPEN; STR-SC-01..07 not accepted |
| Identity principal, authentication and revocation evidence | Identity owner | OPEN |
| Courier admission/eligibility and exceptional handoff authority | Logistics/Courier governance owner | OPEN |
| Stock operation acknowledgement and post-dispatch correction | Stores/Product Stock Owner and Product repository | Separate blocker; NOT IMPLEMENTED / NOT PROVEN |
| Physical transaction/concurrency proof | Logistics + platform owner | NOT DESIGNED AGAINST VERIFIED BASELINE / NOT RUN |
| OP proof execution | Approved runtime and independent reviewer | OP-01..OP-35 remain NOT EXECUTED |

## 7. Session 04.11 disposition

- Three operation-local worksheets prepared: Assignment acceptance, Store Pickup/NO_HANDOVER, and Courier-to-Courier handoff.
- Existing proof IDs OP-03, OP-06..OP-19 and OP-25..OP-26 reused; no new proof ID created.
- No duplicate lifecycle, status, entity, event envelope, global idempotency key or concurrency register created.
- Platform, database, transaction boundary, isolation, locking, outbox/inbox, retry/timeout values and schema remain NOT SELECTED.
- Orders/Stores source acceptance remains OPEN.
- Product post-dispatch stock correction remains NOT IMPLEMENTED / NOT PROVEN.
- External Identity/Courier/Finance/privacy/provider evidence remains OPEN.
- Shared release remains NO-GO.
- Contract Freeze: NOT APPROVED.
- Physical Design Freeze: NOT APPROVED.
- Implementation Authorization: NOT APPROVED.
- OP-01..OP-35: NOT EXECUTED.
- No code, API, schema, migration, test, CI, provider call or runtime proof was performed.

**Next bounded work:** prepare the remaining operation-local worksheets for recipient-bound final delivery proof, return/Custody continuity, and FacilityHold cause/release races, while separately collecting the actual platform baseline and Orders/Stores source acceptance. Do not select physical mechanisms until those inputs are evidenced.
