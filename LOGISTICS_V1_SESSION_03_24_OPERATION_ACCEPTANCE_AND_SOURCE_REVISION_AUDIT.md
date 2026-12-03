# Session 03.24 — Operation Acceptance and Source Revision Audit

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `f5d07ca839464f1f9a3652f47ca3281edb23b65a` (Session 03.23)
- Type: documentation-only contract/proof audit
- Scope: audit operation acceptance stages, authoritative source revision pinning, and existing P0/OP proof cross-references.
- Exclusions: no external repository/provider/owner inspection or contact; no API/event/payload/schema selection; no code, ORM, FK, migration, SQL, database, test, CI or runtime execution.

## 1. Executive conclusion

The semantic acceptance rules are already substantially present in the canonical contracts and Session 03.20. A new generic acknowledgement vocabulary or universal event envelope is not required. The audit found **stale proof cross-references** in earlier sections of the canonical Operational Proof Matrix and Session 03.20 that predate Session 03.21's correction. The later Session 03.21 mapping is correct and is reaffirmed as the sole current P0-to-OP mapping.

This is a documentation precedence/traceability correction. No business policy, operation identity, owner, test case, proof ID, package disposition or gate changes.

## 2. Binding acceptance-stage semantics

These are semantic distinctions, not proposed wire enum values. A future operation contract may use different terms only if it preserves the distinctions.

| Stage | What is established | What is not established |
|---|---|---|
| ISSUED / DECIDED BY OWNER | The authoritative owner created a decision/assertion with identifiable scope, authority and source revision | Delivery to consumer, validation or downstream effect |
| RECEIVED | The consumer/transport received a message or assertion | Authenticity, authorization, semantic validity or committed effect |
| VALIDATED | Identity, authority, scope, revision, preconditions and admissibility passed the consumer's checks | The operation's side effect is committed |
| ACCEPTED_FOR_PROCESSING | The responsible consumer accepted responsibility to process the valid operation | Durable completion, physical action or another domain's effect |
| COMMITTED / COMPLETED | The fact-owning domain durably committed the exact operation result and can return its authoritative result reference/revision | Physical events or downstream owner effects not included in that transaction |
| PHYSICAL ASSERTION RECORDED | A responsible actor/provider asserted a physical event with scope, time, identity and evidence | That all required counterpart assertions or Custody transitions have reconciled |
| RECONCILED | The consumer matched the original operation identity to the authoritative owner outcome and resolved prior uncertainty | A new operation or a different source revision |
| REJECTED | The authoritative decision-maker rejected the exact operation under stated revision/reason | That no side effect occurred unless the owner explicitly guarantees rejection-before-effect |
| UNKNOWN | A possible prior acceptance/effect cannot yet be determined | Failure, success, safe retry under a new identity, terminal NO_HANDOVER or permission to release a dependent hold |

**Rule:** acknowledgement is scoped to the acknowledging domain's own operation and fact. It never silently acknowledges another domain's fact.

## 3. Operation-specific acceptance and source-revision matrix

| Operation / proof package | Source owner and pinned revision | What counts as consumer acceptance | What counts as authoritative completion | Non-equivalent outcomes / required reconciliation |
|---|---|---|---|---|
| Orders eligibility → Shipment generation (P0-02; OP-01..04/34) | Orders: exact Order/VendorOrder eligibility, generation authorization, source revision and immutable fulfillment scope | Logistics validates exact generation identity/revision and accepts the command for processing | Logistics commits one canonical Shipment for that generation and returns stable Shipment/result reference and Logistics outcome revision | RECEIVED or ACCEPTED is not Shipment creation, dispatch, pickup or delivery. Timeout after possible create remains UNKNOWN; reconcile same generation/operation identity |
| Store preparation/readiness (P0-01; OP-05..06) | Stores: Store schedule/config/location/readiness revision; Orders: order-time preparation commitment/snapshot revision | Logistics records consumption of the exact scoped snapshot/assertion for the Shipment/VendorOrder | Only Logistics may commit its own dispatch-eligibility decision; Stores remains owner of Store readiness | Snapshot consumption is not a Store readiness mutation, physical handover or Custody transfer. Later source revision is not silently substituted |
| Store-to-Courier pickup (P0-03; OP-06..09) | Stores: action-specific handover authority/revision; assigned Courier: arrival and receipt assertions; Logistics: Assignment/Pickup scope and Custody lineage | Each assertion is separately received/validated against same Store, Shipment, Assignment and Pickup attempt | Logistics commits Custody transfer only after all three required facts reconcile | One or two assertions, arrival, GPS, readiness, or Store release alone are not completed Pickup. Conflicts/revocation race remain pending/review; UNKNOWN blocks terminal NO_HANDOVER |
| Orders cancellation/amendment (P0-03; OP-25..26/29/34) | Orders: cancellation decision, authority, source revision, effective/cutoff time and supersession lineage | Logistics accepts the exact cancellation instruction for operational evaluation | Orders commits the commercial cancellation; Logistics separately commits its own transport/Custody consequence; Stores/Product separately commits any stock effect | Logistics acknowledgement is not Orders cancellation approval or stock acknowledgement. Post-Custody cancellation is not reverse Custody or automatic stock restoration |
| Return transport and Store receipt/inspection (P0-06; OP-25..29/34) | Orders: return/refund instruction; Logistics: return Shipment/Custody; Stores: receiving authority, receipt and inspection revisions; Stores/Product: disposition/stock operation | Each owner validates only its own instruction/assertion and exact return scope | Logistics completes return transport/Custody; Stores commits physical receipt and inspection as separate facts; Stores/Product commits stock disposition/effect; Orders commits commercial refund/cancellation separately | Carrier return, Courier arrival, Store receipt, inspection, stock adjustment and refund are distinct. Timeout after possible stock commit remains UNKNOWN at Stores/Product using original stock operation identity |
| Identity / recipient challenge (P0-04; OP-20..24/34; EXT-X01) | Identity: principal/verified-phone/challenge proof and revision; Orders: recipient snapshot; business owner: action entitlement | Challenge/claim is validated for exact subject, Shipment, purpose, validity and revocation | Identity owner commits/attests challenge consumption or proof result; Logistics separately authorizes the scoped operational action under its policy | OTP send acceptance is not message delivery; phone verification is not Shipment authorization; challenge consumption is not Custody or delivery proof |
| Notification (P0-05; OP-30/34; EXT-X02) | Logistics: semantic event and audience/template revision; Notification provider: provider message/receipt revision/reference | Notification owner/provider accepts the exact semantic event for dispatch | Provider receipt proves only the provider-defined delivery state; Logistics records that result without claiming more than the receipt guarantees | QUEUED/SUBMITTED is not DELIVERED; provider delivery is not physical handover or business completion; timeout remains UNKNOWN on same semantic event identity |
| Carrier booking/tracking/assertion (conditional external) | Carrier: service/contract revision, carrier operation/reference and authenticated assertion | Carrier's explicit acceptance of the booking/request under its contract | Carrier owns its booking/tracking/delivery assertion; Logistics separately validates and records transport/Custody interpretation | Carrier acceptance is not Store handover; carrier delivered assertion is not automatic Orders completion or Logistics Delivery Proof |
| Geo calculation / routing (P1) | Address/location owner revision plus Geo primitive/provider/algorithm revision where supplied | Geo accepts a bounded calculation request | Geo returns a calculation result with provenance; Logistics decides its operational interpretation | Calculation is not address ownership, serviceability, readiness, ETA guarantee, Custody or delivery proof |

## 4. Source revision pinning rules

1. Pin the exact owner-issued source revision and effective scope used for each decision. A mutable “latest” pointer is not a reproducible source revision.
2. Keep source fact revision, operation identity, delivery/message identity, consumer receipt identity, aggregate ordering token, result/acknowledgement reference and evidence reference distinct, as defined in Session 03.20.
3. Retries and reconciliation of a possibly accepted operation use the original operation identity and the same semantic request. They do not silently adopt a newer source revision.
4. A changed source revision is a new fact. Apply only the source owner's explicit supersession, amendment, revocation or effective-time rule.
5. A consumer's receipt timestamp, local sequence or message arrival order is not a source revision or authoritative ordering token.
6. If the owner has not defined a stable revision/ordering guarantee, mark that contract clause OPEN; do not manufacture a revision from a hash, timestamp or local counter.
7. Corrections preserve original assertion, revision, actor, authority and outcome. The correction carries explicit lineage and does not rewrite history.
8. The acknowledgement must identify the exact operation and source revision it addresses. A generic “success” with no attributable scope is insufficient proof.
9. A durable result reference must be issued by the domain that owns the committed fact. A consumer's local record is not a substitute for that result.
10. If an operation spans multiple owners, maintain separate owner acknowledgements and reconcile them; do not invent a cross-domain atomic completion claim.

## 5. Corrected P0-to-OP precedence — Session 03.21 is binding

The Session 03.21 audit corrected two erroneous historical mappings. The following table is authoritative for all current registers:

| P0 package | Concrete P0 cases | Direct operational scenarios | Additional qualification |
|---|---|---|---|
| P0-01 Store preparation/readiness | P01-T01..T06 | OP-05..06 | CDP-015 only where the coherent snapshot/amendment race applies |
| P0-02 Order eligibility/Shipment generation | P02-T01..T06 | OP-01..04 and OP-34 | OP-05 is not Shipment generation |
| P0-03 cancellation/Pickup/stock safety | P03-T01..T06 | OP-06..09, OP-25..29 and OP-34 | Preserve distinct cancellation, pickup, return and stock-owner facts |
| P0-04 recipient identity/OTP | P04-T01..T06 | OP-20..24 and OTP-related OP-34 | EXT-X01 |
| P0-05 Notification | P05-T01..T06 | OP-30 and Notification path of OP-34 | EXT-X02 |
| P0-06 return receipt/inspection/stock disposition | P06-T01..T06 | OP-25..29 and OP-34 | EXT-X03 only if an actual Carrier assertion is in the approved return path |

### Historical references explicitly superseded

- Session 03.20 §3 row for P0-02 and §5 previously included OP-05. Remove OP-05 from the direct P0-02 mapping; use OP-01..04/34.
- Session 03.20 §3 row for P0-01 previously pointed to OP-01..03/06..09. Replace the direct mapping with OP-05..06.
- Operational Proof Matrix Session 03.07/03.08 P0-02 references to OP-01..05 are historical; OP-05 is excluded.
- Operational Proof Matrix §3.17 and Session 03.07/03.08 closure rows predate the corrected P0-01 row and must not be used to revive OP-01..03 as P0-01 evidence.
- Session 03.21's corrected table and this addendum supersede those older cross-references without deleting historical audit chronology.

## 6. Proof artifact sufficiency

A future operation proof package must identify, where applicable:

- exact source revision and its issuer/authority;
- original operation identity and semantic request fingerprint/content;
- received/validated/accepted/committed/rejected/UNKNOWN transitions with actor and time;
- authoritative owner result reference and result revision;
- consumer receipt and reconciliation evidence;
- duplicate/replay and same-identity conflicting-input result;
- out-of-order/stale/revoked source handling;
- side-effect evidence from the domain that owns the side effect;
- partial outcome and correction/supersession lineage;
- independent reviewer and environment provenance.

A source excerpt proves code content, not owner approval. A mock proves only the local test double. A hash proves artifact integrity, not authority or truth. A receipt proves only the receipt stage defined by its issuer. A test specification is not execution evidence.

## 7. Gate disposition and non-actions

- P0-01..P0-06 retain existing dispositions; P0-03 remains SOURCE CHANGE REQUIRED; P0-04/P0-05 remain OPEN_EXTERNAL/BLOCKED.
- P1-01/P1-02 remain OPEN; Support remains DEFERRED.
- G3/G4 NO-GO; G5 PARTIAL; G8/G10/G12 NO-GO; G11 NOT RUN.
- H4-PREPARE remains documentation-only; H4-EXECUTE NO-GO.
- H5 Contract Freeze, H6 Physical Design Freeze and H7 Implementation Authorization remain NOT APPROVED.
- OP-01..OP-34 NOT EXECUTED; P01-Txx..P06-Txx proposed/not implemented; PG-X01..X08 and EXT-X01..03 NOT RUN.
- No new owner, source target, operation, test case, proof ID, dispatch ID or provider is created.
- No API, payload, event schema, acknowledgement enum, broker, delivery guarantee, retry schedule, timeout/TTL, global idempotency key, outbox/inbox, transaction/Saga strategy, ORM, FK, index, constraint, SQL/DDL, model or Migration is selected.
- No owner/provider was contacted; no external source or other repository was inspected; no tests, CI, PostgreSQL, sandbox or runtime operation was run.

## 8. Next action

The P0-to-OP traceability issue is corrected by precedence notes in the canonical registers. Do not repeat this audit. The next valid progress input is an owner-approved source revision/contract or an authorized ST-2 implementation target. Until such input exists, further generic acknowledgement/schema drafting or repository-only re-auditing is not productive.
