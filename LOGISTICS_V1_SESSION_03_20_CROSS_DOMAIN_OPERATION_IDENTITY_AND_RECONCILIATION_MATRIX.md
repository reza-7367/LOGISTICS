# Session 03.20 — Cross-Domain Operation Identity & Reconciliation Matrix

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: Session 03.19 commit `7a43dc6c73f6a720613ecb7cdde5ec09a06d31a9`
- Type: documentation-only, technology-neutral contract consistency and dependency review
- Scope: Orders, Stores/Stores-Product, Identity/Authorization, Notification and Carrier boundaries; operation identity, source revision, acknowledgement, idempotency, ordering and UNKNOWN reconciliation
- Exclusions: no external source/repository/provider inspection, owner contact, interface/schema selection, executable implementation or runtime proof.

## 1. Executive conclusion

The existing V1 contracts have a coherent ownership model and already state the essential safety properties: exact business scope, source revision, stable operation identity, owner-specific acknowledgement, idempotent same-operation replay, conflict quarantine, no stale-state regression and UNKNOWN reconciliation against the original identity.

The remaining weakness is not a missing generic event envelope. It is the absence of a clause-by-clause, owner-approved mapping from each cross-domain operation to (a) the source-owned fact, (b) the operation identity issuer, (c) the canonical aggregate and revision, (d) the consumer's acknowledgement semantics, (e) replay/conflict/ordering rules, and (f) the evidence needed to prove the behavior. Session 03.20 supplies that mapping as a technology-neutral review aid. It does **not** create a wire schema or universal envelope.

No owner response, source-designated revision, provider route or runtime evidence was added. Existing OPEN/BLOCKED dispositions and all freeze gates remain unchanged.

## 2. Identity vocabulary — do not collapse identifiers

| Identity / datum | Meaning | Authority / rule |
|---|---|---|
| Canonical business identity | Stable typed reference to the domain aggregate, e.g. VendorOrder, Shipment, Store, recipient, Courier or stock item | Issued/owned by the aggregate's source domain; not a global ID shared by all domains |
| Source revision | Immutable revision/version of the authoritative source fact or decision | Issued by its source owner; consumer pins the exact revision it accepted |
| Operation identity | Identity of one intended state-changing business operation, including retries and reconciliation | Issued by the domain that owns/initiates that operation; retry after possible acceptance reuses it |
| Event/message identity | Identity of one published delivery record/message, if the eventual transport uses such a concept | Transport/publication concern; not interchangeable with operation identity or business identity |
| Aggregate sequence / ordering token | Owner-defined ordering evidence where the source contract guarantees it | No timestamp-only ordering or globally comparable sequence is assumed |
| Correlation identity | Groups related operations/traces for diagnosis | Does not establish causality, authority, deduplication or business identity |
| Causation identity | Points to the specific prior command/event that caused this fact | Must not be overloaded as a correlation ID or operation ID |
| Consumer receipt identity | Consumer-local record that it has received/processed a particular delivery identity | Does not become the source operation identity or source-of-truth fact |
| Result / acknowledgement reference | Stable reference to the source owner's accepted/rejected/completed/unknown outcome | Issued by the fact owner; consumer stores reference and interpretation, not a substitute fact |
| Evidence reference | Immutable or revision-bound proof record supporting an assertion | Hash alone is integrity metadata, not issuer authority or truth |

A future implementation may use fewer or more physical fields, but it must preserve these meanings wherever applicable. No common UUID namespace, universal event envelope, broker, transport, outbox/inbox schema, global sequence, timestamp ordering or idempotency-key format is selected.

## 3. Cross-domain operation matrix

| Flow / operation | Fact owner and identity issuer | Required input binding | Acknowledgement meaning | Replay / conflict / UNKNOWN rule | Existing anchors and open dependency |
|---|---|---|---|---|---|
| Orders → Logistics: fulfillment eligibility / Shipment generation (P0-02) | Orders owns eligibility, VendorOrder generation, source revision and commercial intent; Logistics owns canonical Shipment and creation outcome | Exact Order/VendorOrder identity, eligible source revision, generation/attempt identity, Store origin and destination snapshots/revisions, immutable scope | Logistics acknowledgement returns stable Shipment reference and outcome revision; acceptance is not physical dispatch | Same generation/operation replay resolves to same Shipment; changed immutable facts under same identity conflict/quarantine; timeout after possible acceptance remains UNKNOWN and reconciles with original identity; new generation requires explicit Orders authorization | Orders/Shipment contract; LOG-482; P0-02; OP-01..05/34. Orders owner/source route and source conformance OPEN |
| Stores → Logistics: readiness / Store-origin snapshot (P0-01) | Stores owns Store profile, operating/readiness facts and Store actor authority; Orders owns order-specific preparation commitment/snapshot; Logistics owns its dispatch-eligibility decision | Exact Store and Shipment/VendorOrder scope; Store location/config revision; readiness assertion identity and effective-time/revocation basis; Orders snapshot revision | Logistics records only that it consumed/accepted the exact readiness fact for the specified Shipment; not a Stores readiness mutation | Same assertion replay is idempotent; stale/revoked/contradictory readiness cannot be silently reused; UNKNOWN owner command reconciles by original identity; readiness cannot be inferred from opening hours or GPS | XAPP-01; LOG-576; P0-01; OP-01..03/06..09. Stores/Orders owner disposition and source evidence OPEN |
| Stores actor → Logistics: physical Store handover (P0-03) | Stores owns actor association/delegation and release authority; Logistics owns completed Custody transfer; assigned Courier owns its authenticated receipt assertion | Exact Store, Shipment, Assignment and Pickup attempt; Store actor identity + authority grant/revision/effective time; separate Courier arrival and receipt identities | A Store release assertion alone is not completed handover; Logistics reconciles Store release + assigned Courier arrival + assigned Courier receipt | Duplicate same assertions converge; conflict for same operation quarantines; revocation/time races remain pending; any possible accepted positive assertion or UNKNOWN blocks terminal NO_HANDOVER and preserves last recognized Custody | Pickup/Cancellation/Custody contract; LOG-576; P0-03; OP-06..09/25..26/29/34. Stores authority and runtime proof OPEN |
| Orders → Logistics: cancellation / amendment (P0-03) | Orders owns commercial decision, authority, scope, revision, effective/cutoff disposition and cancellation operation identity; Logistics owns transport/Custody consequences | Exact Order/VendorOrder/Shipment generation and source revision; operation identity; effective time/cutoff; authority evidence; supersession lineage | Logistics acknowledgement describes only its own accepted/pending/rejected operational effect; it is not Orders cancellation approval or stock acknowledgement | Race with pickup is resolved against committed facts; timeout remains UNKNOWN; no new operation identity to bypass uncertain prior attempt; no automatic stock mutation/restoration | LOG-482 remains PROPOSED; C-02 OPEN; P0-03 SOURCE CHANGE REQUIRED; OP-06..09/25..26/29/34 NOT EXECUTED |
| Logistics → Stores/Product: stock/reservation request or reference (P0-03/P0-06) | Stores/Product owns stock/reservation state and its operation identity/result; Orders owns commercial intent; Logistics owns physical evidence/correlation only | Exact stock item/scope, source cancellation/return/receipt/disposition reference and source revision; owner-approved request authority and eligibility | Only Stores/Product acknowledgement proves its own committed stock/reservation outcome; Logistics records the result reference | Same stock operation replay must not double-adjust; changed quantity/condition/disposition conflicts; timeout after possible commit remains UNKNOWN and reconciles at Stores/Product using original operation identity; Logistics never retries under a fresh identity | Return/Stock contract; XAPP-03/XAPP-10; P0-03/P0-06; OP-25..29/34; PG-X02/X03/X07. Stores/Product route and source correction OPEN |
| Stores → Logistics: return receipt / inspection evidence (P0-06) | Stores owns receiving actor authority, physical receipt and inspection; Logistics owns return transport/Custody; Stores/Product owns stock disposition | Exact return Shipment/scope, Store, assigned receiver, return attempt, received quantity/condition and evidence; receipt and inspection are separate source facts/revisions | Receipt acknowledgement proves physical receipt only; inspection acknowledgement proves condition assessment only; neither proves stock adjustment | Duplicate same receipt is idempotent; conflicting quantity/condition is reconciled by Stores; timeout after possible receipt is UNKNOWN; no stock effect or Hold/Cause transition inferred | Return/Stock contract; LOG-576; P0-06; OP-25..29/34. Owner authority and runtime proof OPEN |
| Identity/Authorization → Logistics: principal, verified-phone and action grant (P0-04) | Identity owns principal/authentication and verified-phone proof; relevant business owner (Orders/Stores/Logistics) owns action entitlement within its domain | Principal reference, proof/grant reference and revision, action, object, scope, validity and revocation basis; guest/recipient snapshot is Orders-owned | Authentication or verified phone is not automatically authorization; Logistics evaluates shipment-scoped operational access under its policy | Revoked/stale/unavailable/contradictory claims fail closed; challenge timeout reconciles same challenge identity; no phone-only fallback; challenge replay cannot create unbounded duplicate challenge effects | Recipient/Identity/Notification contract; P0-04; OP-20..24; EXT-X01. Identity/OTP owner and approved route OPEN_EXTERNAL/BLOCKED |
| Logistics → Notification: semantic event delivery (P0-05) | Logistics owns business event meaning, audience eligibility and stable semantic notification identity; Notification owner owns channel/provider delivery and receipts | Exact Shipment/Mission scope, target identity/contact reference, purpose, template/event revision, sensitivity classification and dedupe identity | QUEUED/SUBMITTED is not DELIVERED; provider receipt is not physical delivery or business completion | Retry/replay uses same semantic event identity under provider's approved contract; timeout after possible provider acceptance remains UNKNOWN; no direct sender or unbounded duplicate OTP challenge | Recipient/Identity/Notification contract; P0-05; OP-30..34; EXT-X02. Provider/owner/route OPEN_EXTERNAL/BLOCKED |
| Carrier ↔ Logistics: booking, handoff, tracking and delivery assertion | Carrier owns its acceptance/booking/tracking/delivery assertions; Logistics owns its request, Shipment/Custody interpretation and reconciliation | Carrier/service/contract scope, carrier operation/reference, Logistics Shipment and handoff identity, source revision/time and attributable evidence | Carrier acceptance is not physical Store handover; carrier delivered assertion is evidence to validate, not automatic Orders completion | Same carrier operation/reference is reconciled; timeout after possible acceptance remains UNKNOWN; duplicate/out-of-order/conflicting carrier assertions are verified and quarantined, not guessed; provider callback authenticity is required | Carrier boundary/XAPP carrier row; P0 external participant; carrier owner/authentication/sandbox and OP/EXT proof OPEN |
| Geo shared capability → Logistics | Geo owns reusable spatial primitive semantics; Logistics owns dispatch interpretation and Courier GPS privacy; address owner remains Orders/Stores | Coordinate reference system, input/source location revision, operation and algorithm/provider version where available | Spatial result is a calculation/observation, not address ownership, Store readiness, serviceability, handover or delivery proof | Stale or incompatible location revisions are not silently mixed; provider absence/failure remains explicit; no inferred road distance from straight-line calculation | XAPP-09a NO_CHANGE_REQUIRED for primitives; XAPP-09b routing/tracking P1 OPEN; no new direct business-data dependency |

## 4. Cross-cutting reconciliation rules

1. **Owner-specific operation identity.** The domain that owns a state-changing operation issues its stable identity. A consumer must not replace it with a new identity when retrying or reconciling a possible prior acceptance.
2. **No universal idempotency policy.** Idempotency scope, key derivation, retention, conflict semantics and replay result belong to each operation owner and must be explicitly agreed. Correlation IDs, message IDs and business IDs are not substitutes.
3. **Same identity, same semantics.** Same identity plus same canonical semantic request returns/references the prior outcome. Same identity with changed semantic input is a conflict, not a second operation.
4. **Source revision pinning.** A consumer records the exact source revision it used. “Latest” is not re-resolved during retry/replay. A newer revision is a new source fact and must follow the owner-defined transition/supersession rule.
5. **Ordering is owner-scoped.** Use an owner-provided aggregate sequence/revision only if the owner guarantees its meaning. Wall-clock timestamps, message arrival order and a consumer's local sequence do not establish source ordering.
6. **Acknowledgement stages are distinct.** RECEIVED, VALIDATED, ACCEPTED_FOR_PROCESSING, COMMITTED/COMPLETED, REJECTED and UNKNOWN are not interchangeable. The exact vocabulary is operation-specific and remains to be approved.
7. **UNKNOWN is not failure.** After a timeout or lost response where side effects may have occurred, preserve UNKNOWN and reconcile using the original operation identity and authoritative owner result. Do not blindly retry under a new identity.
8. **Partial outcomes stay partial.** A multi-Store Order, multi-Shipment delivery, partial receipt, or partial stock result must not be promoted to whole-Order/whole-Shipment completion without an explicit owner rule.
9. **Corrections are lineage-preserving.** Preserve original source revision, assertion, actor, authority and result; correction/supersession is a new attributable fact. Do not rewrite prior facts to make a later state appear contemporaneous.
10. **Outbox/inbox is a proof obligation, not a technology decision.** If implementation uses asynchronous delivery, prove atomic publication relative to the owning fact and consumer duplicate handling. This session does not select a broker, outbox/inbox schema, transaction boundary or delivery guarantee.
11. **Authority is not transport metadata.** Authentication, message signature, receipt, correlation and hash do not by themselves establish business authority, permission scope, source authenticity or physical truth.
12. **Data minimization.** Exchange only fields necessary for the exact operation. Identity/OTP and Notification contracts must not leak secrets or unnecessary recipient PII into event logs or unrelated consumers.

## 5. Existing contract and proof crosswalk

| Existing canonical artifact | What this session reuses | No new register / disposition |
|---|---|---|
| Orders/Shipment contract; LOG-482; P0 canonical test register | eligibility, generation identity, immutable source revision, Shipment acknowledgement, UNKNOWN and re-fulfillment | P0-02 OPEN; OP-01..05/34 NOT EXECUTED |
| Pickup/Cancellation/Custody contract; LOG-576 | three-fact pickup, Store authority, cancellation barrier, terminal NO_HANDOVER and Custody preservation | P0-03 OPEN / SOURCE CHANGE REQUIRED; OP-06..09/25..26/29/34 NOT EXECUTED |
| Return/Stock Disposition contract | receipt vs inspection vs stock disposition, stock-owner idempotency and acknowledgement | P0-06 OPEN; OP-25..29/34 NOT EXECUTED |
| Recipient/Identity/Notification contract | scoped identity proof, OTP challenge identity, semantic notification dedupe and provider UNKNOWN | P0-04/P0-05 OPEN_EXTERNAL/BLOCKED; OP-20..24/30..34 and EXT-X01/X02 NOT RUN |
| Carrier boundary / external proof anchors | carrier-owned acceptance and delivery assertions; authenticity and reconciliation | External carrier evidence and EXT-X03 NOT RUN |
| LOG-516 owner dispatch tracker / LOG-518 qualification standard | authority, source and route admission | no new contact/route/request; current states unchanged |
| Source-Evidence Closure Plan / Operational Proof Matrix | proof ownership, acceptance criteria and runtime evidence | sole canonical registers retained; no proof ID created |

## 6. Findings and non-findings

- No new normative contradiction was established among the reviewed logical contracts.
- The identity vocabulary was implicit across multiple artifacts; this matrix makes the distinctions explicit without prescribing a universal envelope.
- The operation-specific idempotency/reconciliation requirements are already substantially present in the canonical contracts. The remaining closure is owner/source approval and operation-level proof, not another duplicate policy document.
- P0-01..P0-06 remain OPEN under existing dispositions. P0-03 remains SOURCE CHANGE REQUIRED. P0-04/P0-05 remain OPEN_EXTERNAL/BLOCKED. P1-01/P1-02 remain OPEN; Support remains DEFERRED; Accounting remains out of V1.
- No new owner, source target, contract gap, contradiction, proof ID, dispatch ID or external provider is created.
- No source owner has approved the operation identity issuer, wire semantics, acknowledgement vocabulary, revision model or retry contract in this session.

## 7. Gate disposition

- G3 Source conformance: NO-GO; no ST-1 owner-designated source admitted.
- G4 Owner evidence/routing: NO-GO; no qualified route or acknowledgement.
- G5 remains PARTIAL; G8/G10/G12 NO-GO; G11 NOT RUN.
- H4-PREPARE remains documentation/evidence planning only; H4-EXECUTE NO-GO.
- H5 Contract Freeze, H6 Physical Design Freeze and H7 Implementation Authorization remain NOT APPROVED.
- OP-01..OP-34 remain NOT EXECUTED; PG-X01..X08 and EXT-X01..X03 remain NOT RUN.
- No endpoint, event name, payload, broker, delivery guarantee, retry schedule, timeout/TTL, global idempotency key, outbox/inbox, transaction/Saga strategy, schema, ORM, FK, index, constraint or Migration is approved.

## 8. Non-actions

No external repository, connected app, provider, directory or owner was queried/contacted. No source evidence was received or qualified. No code, API, event schema, transport, provider, database, SQL/DDL, ORM, Migration, test, CI or runtime operation was created or executed.

## 9. Next bounded stage

Perform a narrow **operation-to-proof traceability audit** against the existing P0 canonical test register and Operational Proof Matrix: verify that each operation row above maps to existing OP/PG/EXT cases and that every acceptance assertion has an observable artifact and accountable fact owner. Reuse existing IDs; create no duplicate proof register. Keep source/owner/runtime gaps open until admissible evidence arrives.

## Session 03.24 — Superseding P0-to-OP Cross-Reference Correction

See [Session 03.24](LOGISTICS_V1_SESSION_03_24_OPERATION_ACCEPTANCE_AND_SOURCE_REVISION_AUDIT.md).

The historical P0-to-OP references in §§3 and 5 above predate Session 03.21 and are superseded:
- P0-01 Store preparation/readiness: OP-05..06 (not OP-01..03/06..09).
- P0-02 Order eligibility/Shipment generation: OP-01..04 and OP-34 (not OP-01..05/34).
- P0-03: OP-06..09, OP-25..29 and OP-34.
- P0-04: OP-20..24 and OTP-related OP-34; EXT-X01.
- P0-05: OP-30 and Notification path of OP-34; EXT-X02.
- P0-06: OP-25..29 and OP-34; EXT-X03 only if Carrier assertion is actually in approved return scope.

Session 03.21 and Session 03.24 are the binding cross-reference authority. Historical rows are retained for audit chronology only; no OP identifier or execution status changes.
