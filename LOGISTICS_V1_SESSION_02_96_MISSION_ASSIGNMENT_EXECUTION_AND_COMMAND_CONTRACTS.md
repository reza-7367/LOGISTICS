# Logistics V1 — Mission, Assignment Execution and Command Contracts

**Session:** 02.96  
**Date:** 2026-11-29  
**Status:** Technology-neutral operational lifecycle and command contract; no API, physical design or implementation approved  
**Scope:** V1 customer-order delivery across multiple Stores/Facilities, Shipments, Pickup Stops and final recipient handoff

## 1. Purpose and binding baseline

This session connects the accepted Mission/Assignment/Custody semantics to executable command boundaries without selecting implementation technology.

Binding prior contracts:
- One Assignment is one Courier's acceptance of one Mission and its entire frozen Shipment manifest. Mission acceptance is not a custody transfer.
- Every Shipment retains independent lifecycle, stop progress, Pickup attempt, Custody lineage, Delivery Proof, return outcome and earning eligibility.
- Store pickup requires three separately authenticated, matching facts for the same Shipment and Pickup attempt: Courier arrival/presence, authorized Store handover, and assigned Courier receipt. Only their valid reconciliation transfers Store-to-Courier Custody.
- Reassignment is sequential. It never silently transfers Custody. A Courier already holding a Shipment remains its recognized holder until a valid handoff, delivery or proven return/disposition.
- Orders owns cancellation intent. The approved pre-pickup cancellation rule is preserved: reliable proof that no physical Custody transfer occurred permits the stock owner to perform its own eligible compensating release; Logistics never mutates stock. A cancellation/Pickup race or timeout with unknown outcome remains RECONCILIATION_REQUIRED; no stock release is allowed until reconciled.
- A Batch Mission does not merge Shipment identities, recipients, destinations, custody, proof or earning.
- Final Delivery Proof must identify the physical delivering Courier and agree with the Shipment's recognized Custody holder at proof time. Recipient/representative authorization and the Shipment-scoped proof path remain independently required.
- V1 return is whole-Shipment. Partial receipt is a discrepancy/review fact, not a normal partial-return completion.
- The Courier App, Store UI and Operations UI are untrusted clients. Notifications, GPS, QR, local state and client timestamps are not authoritative operation outcomes.

This session does not reopen those accepted rules.

## 2. Aggregate and identity boundaries

The following identities are conceptually distinct and must not be collapsed into a single status or identifier:

1. **Mission identity:** an operational work package that groups a set of Shipments for coordinated execution.
2. **Mission manifest revision:** the exact Shipment membership and relevant immutable execution commitments offered for acceptance. The accepted revision is frozen.
3. **Mission offer identity:** one delivery of an invitation to a Courier. Re-delivery of the same offer is not a new acceptance opportunity or a new Assignment.
4. **Assignment identity:** one Courier's accepted operational commitment to one Mission manifest revision.
5. **Shipment identity:** the canonical fulfillment identity created from one authorized VendorOrder fulfillment generation.
6. **Stop identity:** one planned operational visit/interaction at a Facility or recipient destination, with an explicit set of Shipment-scoped work items. A Stop is not a Shipment and does not own Custody.
7. **Attempt identity:** one bounded attempt to perform a specific Shipment-scoped operation at a specific Stop (for example Pickup, Delivery or Return receipt). A retry of the same command is not a new attempt.
8. **Command/operation identity:** one client-intended business operation, stable across network retries and delivery duplication.
9. **Evidence identity/revision:** an immutable evidence item and its attributable correction/supersession lineage.
10. **Custody transition identity:** one accepted physical-holder transition for one Shipment. It is not inferred from Mission, Assignment, Stop or Attempt status.

A Batch may contain multiple Shipments from the same Store and may visit the same Facility once for several Pickup work items. Grouping visits is an optimization of execution only: every Store handover and Courier receipt remains bound to each exact Shipment and Pickup attempt. A single Store-level readiness or arrival fact cannot substitute for the per-Shipment handover/receipt facts.

No physical cardinality, table, key, FK, identifier format or persistence model is selected.

## 3. Mission and offer lifecycle

Mission lifecycle is a conceptual state machine, not an approved database enum:

- **Draft / Prepared:** Logistics assembles candidate Shipments and a proposed stop plan. No Courier commitment exists.
- **Eligible for offer:** every included Shipment passes the current dispatch-eligibility checks; required Store readiness and source revisions are evaluated according to the dispatch policy. Eligibility is not a promise that a Courier has accepted.
- **Offered:** a specific Courier receives a bounded offer referencing one exact Mission manifest revision and offer identity. An offer is not an Assignment and grants no custody or unrestricted Facility authority.
- **Accepted:** one valid Courier acceptance wins for the exact offered manifest revision. Acceptance creates one Assignment and freezes that manifest. Acceptance is whole-manifest; partial acceptance is prohibited.
- **Execution in progress:** one or more Shipment-scoped work items have begun. Stop and Shipment progress may diverge.
- **Operationally complete:** all required Shipment work has reached a valid terminal outcome or an explicitly authorized exception disposition. Mission completion cannot be inferred from one Shipment's delivery.
- **Closed / Cancelled:** dispatch work is explicitly closed with attributable reason and reconciled Shipment/Assignment outcomes. Closure does not erase accepted history or reverse physical events.

Offer outcomes must distinguish accepted, rejected, expired, withdrawn, superseded and delivery-unknown. An expired or withdrawn offer cannot be accepted later merely because a stale client screen remains open. If acceptance and expiry/withdrawal race, one authoritative server-side ordering must decide; the losing command receives a stable conflict/reconciliation result. No time duration or winner-by-client-timestamp rule is selected here.

Only one accepted active Assignment may own the same Mission manifest revision. Concurrent Courier acceptances must converge to one accepted Assignment; losers must not receive an apparent success. A later Mission revision is not a silent mutation of an accepted manifest: it requires a separately authorized operational change or a new Mission, with prior history preserved.

## 4. Assignment lifecycle and reassignment

Assignment lifecycle is separate from Mission lifecycle and Custody:

- **Accepted:** Courier has accepted the entire frozen manifest.
- **Active:** Courier is the recognized operational assignee for the applicable execution phase.
- **Closure requested / Closing:** a valid close/reassignment request is being reconciled against outstanding commands, attempts and custody.
- **Closed:** no future work may be initiated under this Assignment; accepted historical actions remain.
- **Exception / Reconciliation required:** a material command, custody fact or remote side effect is unknown or contradictory.

An Assignment may not be silently reassigned by changing a Courier reference on a mutable Mission. Reassignment requires:
1. an authorized request identifying the exact Mission/Assignment and affected Shipments;
2. a per-Shipment assessment of whether work has started and whether physical Custody has transferred;
3. closure/reconciliation of unpicked work before a replacement Assignment can execute it;
4. preservation of the old Assignment and its accepted manifest;
5. creation of a distinct subsequent Assignment/mission commitment under an authorized workflow;
6. explicit custody-safe handoff for every Shipment held by the prior Courier before a new Courier becomes recognized holder.

Before Pickup, a Shipment may move to a replacement Assignment only after the prior Assignment's applicable work is authoritatively closed and no Pickup transfer is accepted or unresolved. If Pickup is unknown, reassignment is blocked for that Shipment until reconciliation. After Pickup, the prior Courier remains CurrentCustody holder until a valid Courier-to-Courier handoff or another proven disposition. Assignment closure does not itself release Custody.

Partial Batch reassignment affects only the explicitly selected Shipments. The original Mission manifest and Assignment history remain immutable; unaffected Shipments retain their existing Assignment and Custody lineage. The selected Shipments require their own new execution commitment. No Shipment may have overlapping active operational responsibility for the same phase.

## 5. Stops, Shipment work items and progression

A Mission stop plan is a coordination view over Shipment-scoped work, not a new owner of Shipment state.

A Pickup Stop may group several Shipments at one Store/Facility. Each Shipment work item independently tracks:
- exact Shipment and VendorOrder fulfillment identity;
- Store/Facility and immutable destination/recipient commitments as applicable;
- readiness source identity/revision and freshness result;
- Assignment/Courier identity applicable to the work;
- Pickup attempt identity;
- arrival assertion and evidence;
- Store handover assertion and Store actor authority snapshot;
- Courier receipt assertion;
- reconciled Custody transition or explicit pending/disputed outcome.

A stop can be partially serviced: some Shipment work items may complete Pickup while others remain not-ready, failed or under review. This does not authorize partial acceptance of the Mission manifest and does not merge Shipment states. Stop-level completion is derived only from its explicitly defined work-item completion criteria; it cannot override any Shipment-level gate.

A stop plan may be reordered before execution only through an authorized plan revision. Once a relevant attempt or physical operation has begun, a change must preserve the original plan/revision and record the reason, actor and affected work items. Client-side route reordering is advisory until the server accepts an authorized plan change. No routing algorithm, optimization objective, geofence or ETA threshold is selected.

The following are not equivalent:
- planned stop order;
- Courier navigation/arrival;
- Store readiness;
- Pickup handover;
- Courier receipt/Custody transfer;
- stop completion.

Delivery Stops follow the same separation: arrival, recipient challenge/proof, physical handoff and Shipment delivery outcome are distinct facts.

## 6. Attempt lifecycle and evidence binding

Each operational attempt is scoped to one Shipment, one operation kind, one relevant Stop and one Assignment context. An attempt is not created merely because a client retries a command.

Conceptual attempt outcomes:
- **Prepared:** the client or server has assembled the intended operation; no authoritative submission is confirmed.
- **Submitted:** command reached the service boundary or is being processed; completion is not implied.
- **Accepted / In progress:** the authoritative service accepted the command for processing under current authorization and preconditions.
- **Succeeded:** all domain-specific evidence and transition requirements are satisfied and the authoritative outcome is recorded.
- **Failed:** the service has a definitive rejection/failure outcome with a stable reason.
- **Disputed / Reconciliation required:** evidence conflicts, a side effect may have occurred, or the authoritative result cannot yet be established.
- **Superseded / Closed:** the attempt is no longer eligible for new commands; history remains queryable.

A new physical attempt is permitted only through a domain-approved transition after the prior attempt's outcome is known or explicitly adjudicated. A network retry retains the original operation identity and attempt identity. A genuinely new attempt receives a distinct identity and explicit linkage to the prior attempt/reason. A late event cannot reopen a closed attempt or overwrite a newer accepted outcome.

Every material assertion binds, as applicable:
- Shipment, Stop, Assignment and Attempt identities/revisions;
- authenticated actor and action-specific authority decision;
- operation identity and command schema/version reference;
- evidence identity/revision and integrity/provenance references;
- occurred-at claim, client capture time and server received/accepted time as distinct facts;
- source revision and supersession/correction relation;
- authoritative result and reason.

Client-provided time, GPS or photo metadata is evidence input, not the authoritative ordering key. If time uncertainty or out-of-order evidence prevents safe reconstruction, the attempt remains disputed/reconciliation-required.

## 7. Command acceptance and outcome contract

Every state-changing command follows this logical sequence:

1. **Authenticate:** resolve the actor/session through the identity boundary. Client role labels are not trusted.
2. **Authorize:** evaluate the exact action, resource, Facility/scope, relationship revisions, Assignment/Shipment/Attempt state, evidence requirements and current policy under Session 02.95.
3. **Validate identity and revision:** resolve stable Mission/Shipment/Stop/Attempt/operation identities and reject mismatched or stale revisions according to the command's contract.
4. **Validate preconditions:** verify the domain-specific state transition is currently eligible; authorization alone is insufficient.
5. **Deduplicate:** resolve the operation identity and compare the canonical semantic request. Same identity/same semantic content converges; same identity/different content is an integrity conflict and is quarantined.
6. **Commit one authoritative decision:** acceptance/rejection and its audit context must be consistent with the protected domain transition. No client-side optimistic state is authoritative.
7. **Publish/reconcile effects:** cross-domain commands or notifications are tracked separately. A committed Logistics fact is not proof that an external consumer accepted it.
8. **Return a typed outcome:** accepted, rejected, conflict, pending or unknown must be distinguishable. A successful HTTP/network response alone is not a business completion unless the command contract explicitly says so.

The command identity is stable across retries, transport redelivery and reconnect. It must not be derived solely from a transient request ID. The exact idempotency-key format, retention period, storage, transaction boundary and transport are not selected.

### Required outcome distinctions

- **REJECTED:** authoritative validation or authorization failed before the protected effect.
- **ACCEPTED:** the authoritative service committed acceptance of the command; downstream physical work or asynchronous effects may still be pending.
- **COMPLETED:** the domain-specific completion criteria are satisfied and the authoritative outcome is recorded.
- **CONFLICT:** the supplied identity/revision or semantic content conflicts with an existing authoritative fact.
- **PENDING / RECONCILIATION_REQUIRED:** the command is known but required facts or reconciliation are incomplete.
- **UNKNOWN:** caller cannot establish whether the service or external owner accepted the command. Unknown is not rejection, success or permission to create a new operation.

If the caller times out after possible acceptance, it must query/reconcile by the original operation identity. It must not generate a new operation identity to “try again”. The service must return the original result or a current reconciliation status when it can establish it. If it cannot, it preserves UNKNOWN and escalates rather than guessing.

## 8. Pickup command contract

Pickup remains the previously approved three-fact operation, now explicitly bound to one Pickup attempt.

1. Courier arrival/presence assertion for the exact Store/Facility, Shipment, Assignment and Pickup attempt.
2. Authorized Store actor handover assertion for the same Shipment and attempt, including recoverable Store authority/revision.
3. Assigned Courier receipt assertion for the same Shipment and attempt.

The three assertions may arrive in different orders. The service retains each independently and reconciles only when all required facts match and current preconditions/authority pass. A mismatch in Shipment, Store, Assignment, Courier, attempt, actor authority or evidence lineage yields disputed/reconciliation-required; it must not be “fixed” by choosing the latest assertion.

Only a valid reconciliation creates the Store-to-Courier Custody transition. The recognized Store holder remains current until that transition is accepted. A Store readiness assertion, Courier arrival, GPS point, QR scan, photo, Mission acceptance or notification is not a substitute.

If an attempt fails before any handover, the Store remains recognized holder. If the Store handover may have occurred but Courier receipt is absent or contradictory, physical custody is uncertain: do not claim either a completed pickup or a safe return to Store. Preserve the last recognized Custody fact and open an operational reconciliation. Do not release stock based on this uncertainty.

## 9. Delivery, recipient handoff and failure

Delivery is evaluated per Shipment, even when a Mission carries many Shipments to one customer or destination.

A successful delivery requires:
- a valid active execution context and current action authorization;
- exact Shipment and Delivery attempt binding;
- the physical Courier identified by the proof to be the recognized CurrentCustody holder at the relevant transition point;
- recipient identity or an explicitly V1-authorized representative bound to the Shipment's recipient/destination commitment;
- a valid Shipment-scoped proof path and authoritative validation outcome (OTP where that is the approved path);
- evidence and event lineage sufficient to reconstruct the handoff;
- no unresolved contradictory Custody, return or prior terminal outcome.

Recipient OTP is an access/proof factor, not a substitute for Courier identity, Custody or recipient authorization. A successful OTP for another Shipment, purpose or recipient cannot be reused. Notification delivery, GPS arrival, photograph or “delivered” client button alone is insufficient.

If delivery cannot be completed, the Courier submits a Shipment-scoped failed-delivery attempt and a reason/evidence reference. This does not automatically mean cancellation, return, a new attempt, stock release or a new Assignment. An authorized next action must be selected under the relevant Orders/Logistics/Store contracts. If the Courier still physically holds the Shipment, CurrentCustody remains with that Courier until a proven handoff/return.

For V1, return transport and Store receipt apply to the whole Shipment. If only some units/packages are physically presented or acknowledged, record a discrepancy and require review; do not mark a normal partial return or silently split the Shipment. Store receipt is distinct from inspection, disposition and stock mutation. Stores/Product remains the stock authority.

## 10. Cancellation, reassignment and terminal barriers

Orders remains authoritative for cancellation intent and its revision. Logistics evaluates cancellation against the Shipment's accepted command and Custody lineage.

- Before Pickup, closure is allowed only when Logistics can authoritatively establish that no Store-to-Courier Custody transfer occurred and no pickup operation remains unknown.
- If cancellation races any of the three Pickup facts, or a command times out after possible acceptance, the Shipment enters RECONCILIATION_REQUIRED. No stock release, reassignment-as-if-unpicked or terminal cancellation claim is permitted until the race is resolved.
- If Pickup is confirmed, cancellation intent initiates the controlled return/exception path. It does not reverse Custody or restore stock.
- After valid delivery, a commercial cancellation/refund request remains an Orders-owned decision. Logistics preserves the physical delivery fact; it does not fabricate reverse Custody or erase proof.
- Reassignment before Pickup requires known closure of the prior execution context. Reassignment after Pickup requires valid physical handoff or another proven disposition.
- A terminal Shipment outcome cannot be reopened by replay, stale client state or late duplicate messages. A correction requires a separately authorized, attributable superseding/reconciliation operation; history is retained.

A cancellation response is not a stock command. Stores/Product independently decides and executes any eligible stock effect and acknowledges it through its own authoritative contract. Logistics records the correlation and outcome reference only.

## 11. Multi-Store and multi-Facility orchestration

A multi-store Order is represented by independent VendorOrder-derived Shipments. Mission planning may group compatible Pickup work at a Facility and coordinate a combined delivery route, but:
- each Shipment has its own readiness, Pickup attempt and three-fact handover;
- each Shipment has its own CurrentCustody and Custody history;
- one Store's readiness or handover cannot advance another Store's Shipment;
- a Facility/Stop may contain several work items, with per-item success/failure/dispute;
- a partial Pickup Stop does not imply all grouped Shipments were collected;
- a Batch reassignment selects exact Shipments and preserves all unaffected Assignment histories;
- each Shipment has its own recipient proof, delivery result, return/discrepancy and earning decision;
- Mission-level completion is a derived coordination result, never a substitute for Shipment outcomes.

No cross-Store Custody consolidation, shared stock, combined Shipment identity or parent-Order status mutation is introduced.

## 12. Client behavior and offline recovery

Courier App and Operations UI must expose authoritative distinctions rather than flattening them:
- Draft / Prepared;
- Queued locally (not accepted);
- Submitted;
- Accepted / In progress;
- Completed;
- Rejected;
- Conflict;
- Unknown / Reconciliation required.

Offline capture may preserve evidence only where a future command contract explicitly permits it. It does not authorize pickup, handoff, delivery, cancellation barrier, Hold release, Cause resolution or stock effects. On reconnect, the client submits the original operation identity, original capture-time claim, actor/session provenance, exact Shipment/Stop/Attempt/Assignment revisions and evidence lineage. Server acceptance time is recorded separately.

If current authority, Assignment, attempt or Shipment state has changed, the server re-evaluates the command. It may reject, accept evidence for review or require reconciliation; the client cannot force acceptance by replaying a cached state. No offline authorization grace, protected offline transition or automatic conflict winner is approved.

## 13. Cross-domain and ownership boundaries

- **Logistics:** Mission, offers, Assignments, Stops, attempts, command outcomes, Shipment execution and recognized Custody.
- **Orders:** Order/VendorOrder identity, fulfillment eligibility/generation, recipient/destination commercial commitments and cancellation intent/revision.
- **Stores:** Store actor authority, readiness/handover source facts, Store receipt/inspection/disposition and stock effects.
- **Accounts/Identity:** authentication and core identity/session assurance.
- **Carrier:** external booking/transport facts; CarrierBooking timeout remains UNKNOWN until reconciled with the carrier authority.
- **Notifications:** message transport and provider receipts only; delivery is not proof of the business operation.
- **Courier App / Operations UI:** untrusted clients that submit commands and display server outcomes.
- **Geo/Routing:** location/routing evidence and services under their own source/freshness contracts; GPS is not Custody proof.

No direct PM/Product/Stores/Accounts FK or migration dependency is introduced. No external command is considered complete merely because Logistics emitted an event or a notification was delivered.

## 14. Deterministic proof specifications

These are future proof oracles only. **All are NOT RUN.**

| ID | Scenario | Required oracle |
|---|---|---|
| MAC-01 | Two Couriers accept the same offer concurrently | Exactly one accepted Assignment; the loser receives conflict, no duplicate active Assignment |
| MAC-02 | Acceptance references an expired/withdrawn offer | Rejected or reconciled under authoritative ordering; stale screen cannot create Assignment |
| MAC-03 | Same acceptance command is replayed | Same Assignment/result returned; no duplicate acceptance |
| MAC-04 | Same operation identity carries different Courier/manifest content | Integrity conflict quarantined; no mutation |
| MAC-05 | Mission manifest changes after acceptance | Accepted manifest remains immutable; change requires separately authorized revision/workflow |
| MAC-06 | One Shipment in a Batch is not ready | No silent partial Assignment acceptance; per-Stop work remains independently blocked |
| MAC-07 | Same Facility Stop groups multiple Shipments | Each Shipment requires its own matching Pickup evidence and Custody transition |
| MAC-08 | Store readiness arrives after offer/acceptance | Readiness updates only its exact Shipment/revision; it does not prove handover |
| MAC-09 | Pickup arrival alone | No Custody transfer |
| MAC-10 | Store handover alone | No Custody transfer |
| MAC-11 | Courier receipt alone | No Custody transfer |
| MAC-12 | Three Pickup facts match exact Shipment/attempt/actors/authority | Exactly one Store-to-Courier Custody transition |
| MAC-13 | Three facts refer to different attempts or Shipments | Disputed/reconciliation-required; no last-write-wins |
| MAC-14 | Pickup command times out after possible acceptance | UNKNOWN until operation-identity reconciliation; no new attempt/stock release |
| MAC-15 | Cancellation races Pickup | RECONCILIATION_REQUIRED until authoritative resolution; no stock release |
| MAC-16 | Cancellation is confirmed before any Pickup | Close eligible unpicked work; Stores/Product alone executes any stock compensation |
| MAC-17 | Assignment is closed after Pickup | CurrentCustody remains with prior Courier until proven handoff/disposition |
| MAC-18 | Partial Batch reassignment | Only selected Shipments move; original manifest and unaffected histories remain intact |
| MAC-19 | Two replacement Couriers race to accept reassignment | One authorized sequential successor; no overlapping active phase or custody transfer |
| MAC-20 | Courier A releases and Courier B receives same Shipment handoff | B becomes holder only after both confirmations reconcile; otherwise A remains recognized holder |
| MAC-21 | Delivery proof submitted by assigned Courier who is not Custody holder | Rejected/disputed; no delivery completion or earning attribution |
| MAC-22 | Delivery proof names actual CurrentCustody Courier with valid recipient proof | One Shipment delivery outcome; proof bound to that Courier and Custody lineage |
| MAC-23 | OTP is replayed or bound to another Shipment/purpose | Rejected; no recipient handoff |
| MAC-24 | One Shipment in Batch delivered, another fails | Independent outcomes; Mission aggregate does not mark both delivered |
| MAC-25 | Duplicate Delivery Proof | Idempotent; no second completion or earning |
| MAC-26 | Late delivery proof conflicts with accepted return/terminal fact | Preserve both lineages; reconciliation; no automatic terminal reversal |
| MAC-27 | Partial physical return/receipt | Discrepancy/review; no normal partial-return completion or stock mutation |
| MAC-28 | Store confirms return receipt | Logistics return transport may complete; inspection/disposition/stock remain Store-owned |
| MAC-29 | Offline queued pickup/delivery arrives after Assignment or authority revocation | Re-evaluate current authority/state; no automatic transition from cached authorization |
| MAC-30 | Stop plan reordered after attempt starts | Preserve prior plan/attempt lineage; require authorized revision and impact evaluation |
| MAC-31 | One Pickup work item at a multi-Shipment Stop is disputed | Other items remain independently evaluable; Stop/Mission cannot falsely claim full completion |
| MAC-32 | Client clock/GPS order conflicts with server-recognized lineage | No timestamp-only winner; preserve and reconcile conflict |
| MAC-33 | Notification delivery succeeds while command is rejected/unknown | Notification does not change command outcome |
| MAC-34 | Carrier booking times out after possible acceptance | CarrierBooking remains UNKNOWN until carrier reconciliation |
| MAC-35 | Terminal Shipment receives stale duplicate command | No reopening or duplicate side effect; correction requires authorized superseding operation |
| MAC-36 | Authorization revoked concurrently with command acceptance | One deterministic serialization result under future proven physical design; no mixed authorization/state revision |
| MAC-37 | Same operation identity is retried after service restart | Original outcome recovered or remains UNKNOWN; no duplicate effect |
| MAC-38 | Store handover authority is stale/unavailable | No Custody transition; pending/review according to approved source policy |
| MAC-39 | Mission completion requested while one Shipment remains unresolved | Mission cannot be represented as fully operationally complete |
| MAC-40 | Courier physically holds Shipment after Assignment/authority loss | Known Custody preserved; safe, auditable handoff/disposition required |

All MAC-01..40 are specifications, not executed tests. Existing OP-01..OP-34 remain NOT EXECUTED; this session adds coverage and does not mark any prior proof passed.

## 15. Owner-gated decisions and non-decisions

Still requiring explicit accountable owners:
- offer eligibility, expiry, withdrawal, acceptance conflict and dispatch priority policy;
- stop planning/reordering authority and operational exception policy;
- exact Store readiness/handover source and authority freshness/revocation behavior;
- recipient/representative authorization and delivery evidence policy;
- failed-delivery retry limits, timeout/SLA and human escalation;
- emergency handoff when one actor cannot authenticate;
- offline evidence classes and any exceptional offline operation;
- terminal correction/adjudication authority;
- operational notifications and customer communication requirements.

This session does not select:
- state enums or transition tables as physical representations;
- API endpoints, request/response payloads, event names, broker, webhook or polling;
- idempotency key format/retention, outbox/inbox, queue or retry schedule;
- PostgreSQL isolation, row/advisory locks, constraints, indexes, keys, FK or schema;
- Django models, migrations, cache, token, policy engine or deployment topology;
- route algorithm, geofence, GPS accuracy threshold, ETA or timeouts;
- stock, payment, refund or earning mutations outside their owning contracts.

## 16. Gate status and next session

- Session 02.96 adds operational lifecycle and command semantics only.
- LOG-557 remains OPEN; no A/B/C option or destination receipt policy is inferred.
- H-A remains at most one active FacilityHold per CustodyUnit.
- SCR-G06 and SCR-G07 remain OPEN.
- H2 remains externally blocked for actual Identity/OTP and Notifications owner/provider.
- H4-EXECUTE remains BLOCKED; no Logistics executable target or approved physical candidate is established.
- FAC-REL-01..18, FAC-SRC-01..26, FAC-AUTH-01..28, MAC-01..40 and OP-01..34 remain NOT RUN / NOT EXECUTED.
- Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.
- No code, API, wire payload, ORM, schema, key, FK, index, constraint, Migration, executable test, database query or CI run was created/performed.

**Next Session 02.97:** reconcile the complete operational command contract against the canonical Orders/Stores/Identity/OTP/Notifications/Carrier contracts and extend the P0 proof crosswalk with exact owner evidence, acceptance acknowledgements, timeout/replay and independent PostgreSQL concurrency proof requirements. Do not promote any gate without source/owner evidence.

## Session 03.25 — Consolidated Shipment Lifecycle Cross-Reference

See [Session 03.25](LOGISTICS_V1_SESSION_03_25_SHIPMENT_MISSION_ASSIGNMENT_LIFECYCLE_MODEL.md) for the consolidated Shipment/Mission/Assignment/Custody lifecycle view.

This addendum does not replace the detailed command contracts above. It makes explicit that Shipment lifecycle is a set of orthogonal dimensions (fulfillment authorization, readiness/dispatch eligibility, execution coordination, Pickup/Custody, Delivery, Return and exception/reconciliation), not one universal state machine. Mission is a coordination lifecycle; Assignment is an accepted operational responsibility lifecycle; Custody is the independently evidenced physical-holder lifecycle.

Shipment identity remains one authorized VendorOrder fulfillment generation. It is not a physical package count; one Shipment may contain one or more handling units under a future approved handling-unit contract. No package cardinality or split policy is selected. Mission, Assignment, Stop, Attempt and Custody must not advance or merge sibling Shipment facts. All original MAC/OP proof IDs and execution dispositions remain unchanged.
