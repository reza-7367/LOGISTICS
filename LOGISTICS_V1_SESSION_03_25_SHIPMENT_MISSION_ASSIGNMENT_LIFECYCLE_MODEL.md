# Session 03.25 — Shipment, Mission, Assignment and Custody Lifecycle Model

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `68e5a4c4bf9fe95b4209929e55a57cb6db4ee48d` (Session 03.24)
- Type: documentation-only logical lifecycle consolidation
- Scope: Shipment lifecycle view; Mission and Assignment lifecycle boundaries; multi-Store isolation; Custody invariants and terminal/exception barriers.
- Exclusions: no API, event/payload/schema, ORM, FK, key, index, constraint, SQL/DDL, Migration, implementation, executable test, CI, PostgreSQL or runtime operation.

## 1. Outcome and identified gap

Existing contracts already define Mission and Assignment lifecycle, immutable Mission manifest, per-Shipment work items, independent Custody, sequential reassignment and multi-Store isolation. They do not, however, provide one concise Shipment lifecycle view that shows how those independently owned dimensions compose without collapsing into a universal status.

Session 03.25 consolidates the lifecycle as **orthogonal dimensions and guarded milestones**, not as one universal Shipment state enum. It also clarifies that a Shipment is the canonical VendorOrder fulfillment obligation/generation, not necessarily one physical parcel. One Shipment may require one or more physical handling units/packages; those units do not create new VendorOrder/Shipment identities or merge sibling Shipments. Physical handling-unit cardinality and representation remain unselected.

No prior Mission/Assignment/Custody policy is weakened.

## 2. Canonical aggregate and identity boundaries

| Concept | Canonical meaning | Owns / controls | Must not be treated as |
|---|---|---|---|
| Order | Customer's commercial aggregate, potentially spanning Stores | Orders-owned commercial status and disposition | One Logistics Shipment |
| VendorOrder | Store-specific commercial fulfillment segment | Orders-owned eligibility and fulfillment generation | A Mission or Courier commitment |
| Shipment | One canonical Logistics fulfillment obligation created from one explicitly authorized VendorOrder fulfillment generation | Per-fulfillment operational lifecycle, immutable source/recipient/destination commitments, work outcome and Shipment-scoped proof references | Parent Order, Mission, Assignment, physical parcel count or stock ledger |
| Handling Unit / Package | Physical package or unit carried/handled for a Shipment, where the operation requires it | Unit-level identity/condition/evidence only under a future approved contract | New Shipment or authority to split/complete commercial fulfillment |
| Mission | Logistics coordination work package containing one or more compatible Shipments | Proposed/accepted execution manifest and coordinated stop plan | Shipment lifecycle or Custody owner |
| Mission manifest revision | Exact Shipment membership and immutable execution commitments offered to a Courier | Scope of a single acceptance opportunity | Mutable live list after acceptance |
| Assignment | One Courier's accepted commitment to one exact Mission manifest revision | Operational responsibility for that accepted scope | Physical possession/Custody |
| Stop / work item | Planned Facility/recipient visit plus explicit Shipment-scoped work | Visit coordination and per-Shipment task progress | Shipment state or Custody |
| Attempt | One bounded Shipment-scoped physical/operational attempt | Attempt evidence and outcome | Network retry or a second Shipment |
| Custody | Recognized physical holder of one Shipment at a point in time | Physical possession lineage | Mission/Assignment/Stop status |

**Shipment identity rule:** same authorized VendorOrder fulfillment generation resolves to the same canonical Shipment. A new Shipment requires a distinct Orders-authorized generation after prior outcome reconciliation. A package split, new Mission, reassignment, retry, return or cancellation does not itself authorize a new Shipment.

## 3. Shipment lifecycle — orthogonal dimensions

A Shipment has one identity but several independently governed dimensions. A UI may derive a summary, but no derived summary can replace the source facts below.

| Dimension | Logical milestones (not physical enum values) | Authority / evidence |
|---|---|---|
| Fulfillment authorization | Not eligible → eligible generation authorized → Shipment created/resolved | Orders issues exact VendorOrder generation, eligibility and source revision; Logistics creates/resolves canonical Shipment |
| Preparation / dispatch eligibility | Awaiting preparation evidence → readiness consumed/validated → dispatch eligible or blocked | Stores owns readiness facts; Orders owns order-time preparation commitment snapshot; Logistics evaluates dispatch eligibility |
| Execution coordination | Not planned → included in proposed Mission → offered → accepted Assignment → executing → closed/exception | Logistics owns Mission/offer/Assignment and manifest revisions |
| Pickup / physical possession | Store recognized holder → Pickup pending → three facts reconciled → Courier recognized holder | Stores-authorized handover + assigned Courier arrival + assigned Courier receipt; Logistics commits Shipment Custody transition |
| Delivery | Delivery pending → attempt/evidence pending → delivered or failed/review | Shipment-scoped recipient/representative proof and valid physical handoff; Logistics owns operational outcome |
| Return | Return authorized/pending → return in transit → Store receipt recorded → inspection/disposition pending or complete | Orders owns commercial instruction; Logistics owns return transport/Custody; Stores owns physical receipt/inspection; Stores/Product owns stock effect |
| Exception / reconciliation | Clear → pending, disputed, blocked, UNKNOWN or reconciliation required → resolved by attributable owner result | Relevant fact owner and Logistics for its own operational/Custody facts; no inferred transition |

These dimensions are not required to advance together. For example:
- A Shipment can be dispatch-eligible but not assigned.
- An Assignment can be accepted while the Store still physically holds the Shipment.
- A Pickup Stop can be partially serviced while some member Shipments remain not ready.
- A Courier can hold a Shipment while its Mission/Assignment is closing or being replaced.
- A delivery attempt can fail while Courier Custody remains current.
- A Shipment can be physically returned to Store while inspection, stock disposition or Orders refund remains pending.
- A sibling Shipment may be delivered while another Shipment under the same Order is still in transit or under review.

## 4. Shipment milestone transition guards

| From / condition | Permitted next milestone | Mandatory guard | Forbidden shortcut |
|---|---|---|---|
| Authorized VendorOrder generation | Shipment created/resolved | Exact eligible source revision, stable generation/operation identity, immutable scope and same-generation idempotency | Create from parent Order status, payment alone, Mission or notification |
| Shipment exists | Dispatch eligible | Matching Store readiness and order-time preparation snapshot; source revision freshness; no blocking cancellation/exception | Treat opening hours, GPS or readiness message as Pickup |
| Dispatch eligible | Mission proposed/offered | Shipment is eligible for the exact proposed manifest revision; compatibility and authority checks | Offer stale or contradictory source facts as current |
| Mission offered | Assignment accepted | One valid acceptance wins for exact offer and frozen manifest revision; all-or-nothing manifest acceptance | Partial hidden acceptance or multiple winning Couriers |
| Assignment accepted | Pickup attempt may proceed | Current Assignment, exact Shipment/Store/Facility/attempt and authority; required readiness | Assignment acceptance creates Custody |
| Pickup pending | Courier Custody recognized | All three matching assertions: Courier arrival, authorized Store handover, assigned Courier receipt; current authority and exact attempt | One/two assertions, Stop completion, Store-level bulk signal or GPS |
| Courier Custody recognized | Delivery attempt | Same Shipment and valid active execution/action context; recognized holder and recipient-scoped proof | Assignment change or Mission completion changes holder |
| Delivery pending | Delivered | Complete valid Shipment-scoped proof and physical handoff by recognized holder; no unresolved conflicting Custody/return/terminal result | Client button, OTP alone, notification, GPS or carrier assertion alone |
| Delivery pending | Failed / review | Shipment-scoped attempt and attributable reason/evidence; preserve Custody | Failure implies cancellation, return, new attempt or stock release |
| Courier Custody recognized | Return in progress | Orders-authorized return/cancellation path and Logistics return operation; preserve holder lineage | Cancellation reverses Custody |
| Return in progress | Store physical receipt | Authorized Store receiver and exact Shipment/return attempt/quantity-condition evidence | Courier arrival or carrier delivered callback is Store receipt |
| Store receipt | Inspection / stock disposition | Stores inspection fact; separate Stores/Product stock operation and acknowledgement | Receipt or inspection automatically mutates stock |
| Any uncertain command/physical outcome | Reconciliation required | Preserve original operation/attempt identity and last recognized Custody; query authoritative owner | Retry under new identity, terminal inference or silent repair |

A new physical attempt is distinct from a network retry. A late event cannot reopen a terminal outcome or overwrite a later accepted result; corrections require an attributable superseding/reconciliation operation.

## 5. Mission lifecycle remains a coordination lifecycle

The existing conceptual Mission milestones remain:

1. **Draft / Prepared:** candidate Shipment set and proposed stop plan; no Courier commitment.
2. **Eligible for offer:** every included Shipment passes the applicable dispatch eligibility checks for the proposed manifest revision.
3. **Offered:** bounded offer to a specific Courier for an exact manifest revision and offer identity.
4. **Accepted:** one valid Courier acceptance wins; exactly one Assignment is created for the frozen whole manifest.
5. **Execution in progress:** Shipment work items and Stops progress independently.
6. **Operationally complete:** every required Shipment work item has a valid terminal operational outcome or an explicitly authorized exception disposition.
7. **Closed / Cancelled:** dispatch work is explicitly closed with reason and reconciled Assignment/Shipment outcomes; history and physical facts remain.

Mission completion is a derived coordination result. It cannot mark a Shipment delivered, returned, cancelled or transferred in Custody. A partially serviced Stop or one delivered Shipment cannot complete a Mission with unresolved required work.

A manifest change after acceptance is not an in-place mutation. It requires an authorized successor operational commitment or new Mission, preserving the accepted manifest and its history.

## 6. Assignment lifecycle remains a responsibility lifecycle

- **Accepted:** Courier accepted the exact whole frozen Mission manifest.
- **Active:** Courier is the recognized operational assignee for the applicable phase.
- **Closure requested / Closing:** closure or reassignment is being reconciled against outstanding commands, attempts and every member Shipment's Custody.
- **Closed:** no new work may be initiated under this Assignment; historical acceptance and actions remain.
- **Exception / Reconciliation required:** material command, physical/Custody fact or remote side effect remains unknown or contradictory.

Assignment closure is not Shipment cancellation, Custody release, return receipt or earning settlement.

Reassignment is sequential and Shipment-scoped:
- Before Pickup, replacement work is allowed only after the prior execution context is authoritatively closed and no Pickup is accepted or unresolved.
- If Pickup is UNKNOWN, reassignment-as-if-unpicked is blocked.
- After Pickup, the prior Courier remains recognized holder until a valid Shipment-scoped handoff, recipient delivery or proven authorized return/disposition.
- Partial Batch reassignment selects exact Shipments; unaffected Shipment members retain their original Assignment/Custody lineage.
- No Shipment may have overlapping active operational responsibility for the same phase.

## 7. Custody is an independent physical-holder lifecycle

Custody is not a substate inferred from Mission, Assignment, Stop or Shipment dispatch eligibility.

Binding invariants:
1. Custody is Shipment-scoped; each Shipment has its own lineage even within a Batch.
2. At most one recognized current holder exists for a Shipment at a point in time; unresolved evidence is not silently converted to dual custody or no custody.
3. Assignment acceptance/activation/closure never transfers or releases physical possession.
4. Pickup requires the established three-fact Store-to-Courier reconciliation.
5. Courier-to-Courier transfer requires the established two-sided, same-Shipment handoff; prior holder remains current until valid reconciliation.
6. Delivery changes the operational possession outcome only with valid recipient proof and physical handoff from the recognized holder.
7. Return changes Custody only through the authorized, evidenced return/handover operation; Store receipt remains a separate Store-owned fact.
8. Timeout, conflicting assertions, revoked authority or incomplete handoff preserve the last recognized Custody and block unsafe terminal/reassignment/stock effects.
9. Custody correction is append-only/lineage-preserving; no destructive rewrite or inferred holder change.

## 8. Multi-Store isolation and parent Order aggregation

For an Order containing several VendorOrders:
- each eligible VendorOrder fulfillment generation creates/resolves its own canonical Shipment;
- readiness, source revision, dispatch eligibility, Assignment attribution, Pickup attempt, Custody, recipient proof, delivery/return result and earning decision remain Shipment-scoped;
- Mission may group compatible work for efficiency, but never merges Shipment identities or evidence;
- a Facility/Stop can group several work items only for the same recognized Facility and compatible operation scope;
- Store-level readiness, arrival, receipt or inspection does not substitute for per-Shipment evidence;
- partial outcomes remain partial; no sibling Shipment inherits another's success/failure;
- Logistics reports Shipment outcomes and does not derive or mutate the parent Order's commercial status;
- Orders alone determines parent Order completion/cancellation/refund from its commercial rules and the authoritative per-VendorOrder/Shipment outcomes it consumes.

## 9. Operational completion versus commercial and stock completion

These completion claims must remain separate:

| Claim | Owner |
|---|---|
| Shipment delivery/failed-delivery/return-transport operational outcome | Logistics |
| Mission operational completion/closure | Logistics |
| Assignment closure and Courier responsibility history | Logistics |
| CurrentCustody and Custody transitions | Logistics, from required physical assertions |
| Store physical return receipt and inspection | Stores |
| Stock/reservation disposition and committed stock effect | Stores/Product under the current source baseline |
| VendorOrder/parent Order completion, cancellation or refund | Orders |
| Carrier booking/tracking/delivery assertions | Carrier |
| Notification provider delivery receipt | Notification |

A Shipment's Logistics operational lifecycle may be complete while Orders commercial disposition or Stores/Product stock disposition remains pending. Such pending cross-domain work must remain visible as separate unresolved obligations; it must not be hidden by a single “complete” label.

## 10. Existing proof crosswalk — no new proof identifiers

| Concern | Existing anchors |
|---|---|
| VendorOrder eligibility, generation and Shipment uniqueness | P0-02; P02-T01..T06; OP-01..04/34 |
| Preparation snapshot/readiness | P0-01; P01-T01..T06; OP-05..06; CDP-015 where applicable |
| Mission offer/acceptance concurrency and manifest freeze | MAC-01..05; PG-X04 |
| Stop grouping, partial work and Shipment isolation | MAC-06..08, MAC-31 |
| Pickup assertions and Custody | MAC-09..20; OP-06..09 |
| Delivery, recipient proof and Custody holder | MAC-21..29; OP-10..24 |
| Stop plan revision/reordering | MAC-30, MAC-32, MAC-35, MAC-39, MAC-40 |
| Cancellation, return, Store receipt and stock boundary | P0-03/P0-06; OP-25..29/34 |
| UNKNOWN and command reconciliation | OP-34; existing P0 and cross-domain operation-identity proofs |
| Assignment closure, reassignment and handoff | Existing Session 02.96 command contract and Assignment/Custody handoff contract |

No test case, proof ID, owner, gate or package disposition is added or promoted. All existing proof execution states remain unchanged.

## 11. Open questions deliberately not decided

- Physical Shipment-to-HandlingUnit/package cardinality and whether one or multiple units are required for specific Store/customer flows.
- Whether a Shipment can be operationally split after creation; current V1 baseline forbids implicit split and treats partial return as discrepancy/review.
- Exact terminal outcome taxonomy and the policy for exceptional closure where physical facts are incomplete.
- Mission composition compatibility policy, capacity/route optimization and whether a Mission may be revised/reissued under bounded circumstances.
- Exact command/API/event vocabulary, source revision fields, idempotency representation and acknowledgement transport.
- Physical key/FK/cardinality, database constraints, transaction/locking, outbox/inbox, retry/timeout, ORM and Migration.
- Owner-approved Orders/Stores/Identity/Notification/Carrier interfaces and runtime conformance.

These require bounded policy decisions, owner evidence and proof. This session does not invent defaults.

## 12. Gate disposition and non-actions

- P0-01..P0-06 retain existing dispositions; P0-03 remains SOURCE CHANGE REQUIRED; P0-04/P0-05 remain OPEN_EXTERNAL/BLOCKED.
- P1-01/P1-02 remain OPEN; Support remains DEFERRED.
- G3/G4 NO-GO; G5 PARTIAL; G8/G10/G12 NO-GO; G11 NOT RUN.
- H4-PREPARE remains documentation-only; H4-EXECUTE NO-GO.
- H5 Contract Freeze, H6 Physical Design Freeze and H7 Implementation Authorization remain NOT APPROVED.
- OP-01..OP-34 remain NOT EXECUTED; MAC/FAC/PIC/PG proof families remain NOT RUN; P01-Txx..P06-Txx proposed/not implemented; PG-X01..X08 and EXT-X01..03 NOT RUN.
- No owner/provider was contacted; no external source/repository was inspected.
- No code, API, payload, event schema, ORM, FK, index, constraint, SQL/DDL, Migration, test, CI, PostgreSQL or runtime operation was created/executed.

## 13. Next bounded step

Do not draft another generic state machine. Next, reconcile Shipment-level exception and terminal outcome semantics against the existing Cancellation/Return, Cause/FacilityHold and Courier Finance contracts, identifying only genuine conflicting terminal claims or missing owner boundaries. Preserve the orthogonal lifecycle model and all current gates.

## Session 03.26 — Terminal and Exception Precedence Addendum

See [Session 03.26](LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md).

The orthogonal lifecycle model is retained. Terminality applies only to the exact dimension/owner: Mission closure is not Shipment delivery; Shipment delivery is not parent Order completion; Store receipt is not inspection/stock disposition; earning PENDING is not AVAILABLE or PAID. Cancellation after Pickup preserves recognized Custody until proven transfer/return. A Cause/FacilityHold does not itself move Custody or imply an earning hold. Failed delivery, cancellation, return and Store receipt do not automatically create primary earning or financial reversal. No existing Shipment/Mission/Assignment/Custody milestone or proof status is changed.
