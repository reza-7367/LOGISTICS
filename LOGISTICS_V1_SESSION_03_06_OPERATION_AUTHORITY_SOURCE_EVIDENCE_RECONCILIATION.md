# Session 03.06 — Operation Authority & Source-Evidence Reconciliation for Pickup/Cancellation

- Date: 2026-11-30
- Repository: reza-bagheri66/LOGISTICS
- Branch: main
- Baseline: 6ec34163f416fef1fbd3d0cc191733f8bb2a5ff0
- Type: documentation-only; authority/source-evidence contract reconciliation
- Depends on: LOG-482, LOG-464, LOG-466, LOG-473, LOG-527, LOG-566, LOG-567, LOG-569, LOG-573, LOG-575; OP-06..09, OP-25..26, OP-34; P0-02/P0-03; Sessions 02.61, 02.65, 02.96–02.99 and 03.01–03.05.

## 1. Purpose and boundary

This session reconciles the already-approved logical Pickup/Custody and cancellation rules with the minimum source facts, actor authority, revision binding and acknowledgements required before those rules can be treated as cross-domain contracts.

It does not set a new cancellation cutoff, create a new proof identifier, choose an API/event/transport, grant authority, identify or contact a real participant, qualify external evidence, select physical concurrency enforcement, or authorize implementation.

The review is confined to the independent Logistics repository. Inherited product-oriented files are not treated as an authoritative Logistics source target and are not modified.

## 2. Authority and source ownership crosswalk

| Fact / operation | Authoritative fact owner | Required evidence at the Logistics boundary | Logistics may do | Logistics must not do |
|---|---|---|---|---|
| Cancellation intent and commercial eligibility | Orders | Stable Order and VendorOrder identity; exact Shipment mapping; immutable cancellation operation identity; authoritative source revision; explicit owner decision/outcome and effective/cutoff disposition for that scope; supersession lineage; authenticated source/authority reference; acknowledgement or reconcilable UNKNOWN outcome | Validate and pin the received Orders decision to the exact Shipment/fulfillment generation; reconcile it against Pickup/Custody | Infer cancellation from UI, customer text, event arrival order, local cache, payment/status string, timestamp alone or a Logistics-local decision |
| Store readiness | Stores / authorized Store process | Exact Store, VendorOrder/Shipment and source revision; actor/process identity and action authority; readiness outcome | Consume as dispatch input | Treat readiness as arrival, handover, receipt or Custody |
| Courier arrival | Logistics (Courier operational assertion) | Authenticated assigned Courier; exact Store, Shipment, Assignment and Pickup-attempt identity; event-time claim plus server receipt time; source/evidence reference; current Assignment/actor eligibility | Record arrival as one independent Pickup fact | Treat GPS, geofence, photo, notification or arrival alone as Custody or as proof of Store release |
| Store handover | Stores | Authenticated Store actor; exact Store, Shipment and Pickup attempt; action-specific authority basis and revision recoverable at assertion time; explicit release/handover assertion and evidence lineage | Verify the assertion's contract shape and reconcile it with the other Pickup facts | Infer authority from account membership, job title, client role label, Courier assignment, GPS proximity or repository permission; manage Store membership/permissions |
| Courier receipt | Logistics (assigned Courier assertion) | Authenticated assigned Courier; exact Shipment, Assignment and Pickup attempt; explicit receipt assertion; actor eligibility/authority and evidence lineage | Record receipt independently and reconcile | Accept receipt from another Courier, stale Assignment or mismatched attempt; treat receipt alone as Custody |
| Recognized Store-to-Courier Custody transfer | Logistics | Three separately authenticated, mutually matching facts: Courier arrival, Store-authorized handover and assigned Courier receipt; all bound to the same Shipment, Store, Assignment and Pickup attempt; no unresolved conflict or UNKNOWN operation | Commit one recognized Custody transition only after reconciliation | Use last-write-wins, two-of-three evidence, inferred physical presence or a notification as transfer |
| Pre-Pickup NO_HANDOVER | Logistics, from reconciled authoritative Pickup operation/evidence | Exact Shipment and Pickup attempt; terminal barrier outcome; authoritative operation identity/revision; evidence that no physical handover/receipt occurred; all potentially accepted Pickup assertions/commands reconciled; no pending or UNKNOWN handover operation; auditable reason and supersession lineage | Issue a terminal, revision-bound NO_HANDOVER only when the evidence positively establishes non-handover | Infer NO_HANDOVER from missing event, timeout, cancellation request, Courier non-response, absent database row or incomplete/contradictory assertions |
| Stock/reservation effect | Stores/Product in the current audited ownership baseline | Stores/Product-owned stock operation identity, authority, eligibility, idempotency/revision and authoritative acknowledgement/result reference | Correlate and retain the returned outcome reference | Increment/decrement stock, release reservation, declare goods sellable or claim stock success |
| Post-Custody cancellation / return | Orders owns cancellation; Logistics owns physical return/Custody; Stores/Product owns receipt/inspection/disposition/stock | Orders cancellation revision; Logistics recognized Custody; authorized whole-Shipment return instruction; Courier/Store physical transfer evidence; Store receipt; separate inspection/disposition and stock-owner acknowledgement | Coordinate and record transport/Custody facts and references | Reverse Custody on cancellation, equate Courier arrival with Store receipt, or restore stock automatically |

## 3. Three-fact Pickup authority and evidence requirements

### 3.1 Courier arrival

- The assertion is made by the Courier assigned to the exact Shipment under the current accepted Assignment and Pickup attempt.
- Identity authentication and operational eligibility are separate: Accounts/Identity authenticates the principal where supported; Logistics owns Courier operational profile/eligibility and the Shipment-scoped command decision.
- The assertion must preserve exact Shipment, Store, Assignment, attempt, actor, claimed event time, server receipt time, source revision/operation identity and evidence reference.
- GPS/geofence/photo may be supporting evidence only if a later approved policy defines its admissibility. They do not independently prove handover or receipt.
- Exact arrival evidence, location accuracy, clock-skew and offline acceptance remain OPEN; no threshold is selected here.

### 3.2 Store handover

- Stores is authoritative for Store membership/delegation and the action-specific permission to release the parcel.
- The handover claim must identify the Store actor and recoverable authority grant/revision, be scoped to the exact Store/Shipment/Pickup attempt, and be evaluated under the approved effective-time/revocation semantics.
- A generic Store membership, role label, Store login or a previous approval is insufficient unless the authoritative Stores contract proves the specific action and current validity.
- If authority is stale, revoked, unavailable, conflicting or not verifiable, the assertion cannot complete Custody; retain it for pending/review/reconciliation under the eventual owner-approved source contract.
- Exact permission source, delegation rules, revocation ordering and authority snapshot representation remain OPEN.

### 3.3 Courier receipt

- The assertion is independent of Store handover and must be submitted by the Courier assigned to the same Shipment/Pickup attempt.
- It must preserve the same Shipment, Store, Assignment and attempt identities plus actor, operation/source revision, event and receipt times, and evidence reference.
- A Courier receipt claim is not sufficient when the Assignment is stale, actor identity/eligibility is unresolved, or it conflicts with the Store-side assertion.
- The recognized Custody transition remains a Logistics-owned reconciliation result, not a fact created by either client assertion alone.

### 3.4 Reconciliation

The three assertions may arrive in any order. They are retained independently and reconciled by stable operation identity and exact scope. Same-identity/same-content replay converges on the original evidence lineage; same-identity/different-content is quarantined. No last-write-wins rule is permitted.

A positive Store handover claim, a positive Courier receipt claim, contradictory assertions, or an acknowledgement lost after possible acceptance makes the physical outcome potentially ambiguous. Until authoritative reconciliation resolves it, preserve the last recognized Custody fact and mark the operation UNKNOWN / RECONCILIATION_REQUIRED. Do not claim a completed pickup, safe non-handover, reassignment-as-if-unpicked or stock release.

## 4. Cancellation evidence and cutoff boundary

Orders must provide a source-owned cancellation decision, not merely a request or status label. At minimum the Logistics contract must be able to bind:

1. Order and VendorOrder identity, plus the exact canonical Shipment and fulfillment generation.
2. A stable cancellation operation/decision identity and immutable Orders source revision.
3. The scope of the decision and the owner-authorized effective/cutoff disposition applicable to that revision.
4. The authoritative decision outcome, including any rejection, acceptance, supersession or correction and its lineage.
5. Authenticated producer identity and recoverable action/authority basis.
6. Acknowledgement semantics that distinguish accepted, completed, rejected, pending and UNKNOWN; timeout after possible acceptance must reconcile using the original identity.

LOG-482 remains PROPOSED and Orders owner/authority evidence is not verified. Therefore this session does not decide the customer's cancellation right, universal cutoff, retroactivity, commercial consequence, or exact Orders command/event. A timestamp, event arrival order, local transaction or latest inserted record cannot substitute for the Orders-owned decision.

## 5. Terminal NO_HANDOVER contract boundary

NO_HANDOVER is a Logistics-owned, positive, terminal evidence outcome for one exact Shipment/Pickup attempt and barrier revision. It is not the absence of a Custody row or the absence of a received message.

A candidate NO_HANDOVER result must be withheld unless all of the following are established by the future approved contract:

- the exact Shipment, accepted Assignment and Pickup attempt are identified;
- the cancellation/Pickup barrier operation has a stable identity and terminal revision;
- every Pickup assertion/command that could have been accepted is reconciled, including delayed acknowledgements and retries;
- no Store release or Courier receipt occurred, and no positive or contradictory evidence leaves physical custody uncertain;
- no related command remains pending or UNKNOWN;
- the terminal outcome is auditable, attributable and replay-stable.

If Store handover may have occurred but Courier receipt is missing, or Courier receipt may have occurred but Store handover is missing, the evidence is not sufficient for NO_HANDOVER. The operation remains UNKNOWN / RECONCILIATION_REQUIRED until an authorized, evidence-backed adjudication resolves the physical facts. This session does not invent an adjudicator or emergency override.

The exact evidence sources, terminalization authority, revocation ordering, barrier serialization semantics and owner acknowledgements remain OPEN under P0-03 / LOG-482 / LOG-571. This section states the minimum safety shape for contract closure; it does not select a physical lock, transaction or storage design.

## 6. Stores/Product stock boundary

The operation sequence is strictly separated:

1. Orders decides cancellation and provides its authoritative revision-bound decision.
2. Logistics reconciles Pickup/Custody and, only when positively established, supplies terminal NO_HANDOVER or the recognized Custody/return facts.
3. Stores/Product independently validates its stock/reservation policy, executes its own idempotent operation and returns an authoritative acknowledgement/result reference.
4. Logistics records correlation only; it does not execute or infer the stock effect.

Cancellation is not a stock command. NO_HANDOVER is necessary evidence for the pre-Custody path but is not itself a Stores/Product authorization or stock acknowledgement. UNKNOWN at any possible side-effect boundary blocks stock release. The current V1 contract does not add Inventory as a direct participant; Stores/Product remains the source-baseline stock owner under LOG-527.

## 7. Evidence admission and owner routing

Evidence is admissible only when its source identity, issuer, exact revision, scope, effective period, authenticity, completeness and permitted use can be verified. An artifact hash establishes byte identity, not authority or truth.

- Orders: D-ORD remains a candidate route only; accountable recipient, authority basis and approved route are not verified.
- Stores/Product: routing for P0-01/P0-03/P0-06 remains unverified. D-INV is not a substitute under LOG-527; D-PHY does not establish Store stock/receiving authority.
- Identity: Accounts/Identity authentication capabilities must not be overstated; no verified OTP/phone-ownership provider is identified by this session.
- Logistics: repository ownership does not prove that a deployed Logistics implementation/source target exists; no ST-2 target is admitted.
- Courier and Store actors: role categories are not real accountable owner identities and do not replace domain-level source-owner acknowledgement.

LOG-473 governs authority qualification. LOG-573's route finding remains unchanged: no owner/provider route is dispatchable. No participant was contacted and no request or dispatch was sent.

## 8. Existing proof mapping and disposition

| Existing ID | Required source/authority evidence | Logical disposition | Current execution / closure |
|---|---|---|---|
| OP-06..09 | Three Pickup facts, exact scope, actor/Assignment authority, stable operation identity, replay/conflict and UNKNOWN reconciliation | Logical oracle retained under LOG-575; source-bound | NOT EXECUTED; G3/G4/G8/G10/G11 remain blockers as applicable |
| OP-25 | Orders cancellation revision and cutoff disposition; Logistics terminal NO_HANDOVER for exact attempt; Stores/Product stock-owner command/acknowledgement | Conditional; owner contracts not frozen | NOT EXECUTED; P0-03 OPEN for source/owner/runtime |
| OP-26 | Orders cancellation revision; recognized Custody; authorized return; whole-Shipment Store receipt; separate inspection/disposition/stock acknowledgement | Logical exception/return guard retained | NOT EXECUTED; P0-06 source/owner/runtime OPEN |
| OP-34 | Stable original operation identity and authoritative reconciliation result after timeout/possible acceptance | Fail-closed UNKNOWN oracle retained | NOT EXECUTED |
| LOG-482 / P0-03 | Orders revision/cutoff authority and cross-domain barrier/stock acknowledgements | LOG-482 remains PROPOSED; P0-03 policy CLOSED_WITH_GUARD only | No owner disposition or source proof |

No proof IDs are added, removed, renamed or promoted. The proof matrix and traceability index receive navigation-only addenda.

## 9. Gate and work disposition

- G0/G1 remain PASS WITH GUARDS.
- G2 remains PARTIAL.
- G3 Source Conformance and G4 Owner Evidence/Routing remain NO-GO.
- G5 Cross-Domain Contracts remains PARTIAL / NOT FROZEN.
- G8 Audit/Security/Privacy/Retention and G10 Platform/Transactions remain NO-GO.
- G11 Runtime Proof remains NOT RUN; G12 ST-2/H7 Authorization remains NO-GO.
- H4-PREPARE remains documentation-only; H4-EXECUTE remains NO-GO.
- H5 Contract Freeze, H6 Physical Design Freeze and H7 Implementation Authorization remain NOT APPROVED.

No owner/provider was contacted; no external source or connected application was queried; no evidence was received or qualified; no test, CI, PostgreSQL proof, code, API, schema, ORM, SQL/DDL, Migration or runtime operation was created or executed.

## 10. Next bounded work

Continue H4-PREPARE with the already-existing owner/source evidence intake artifacts for P0-02/P0-03 and Stores/Product P0-06. Do not create another P0 register, proof family, owner request pack, recipient or dispatch route. If no verified owner authority and approved route become available, retain the blocker and proceed only with independent documentation work that does not assume the missing owner decision.
