# Logistics V1 — Cross-App Contract Reconciliation

**Session:** 02.59  
**Date:** 2026-11-28  
**Baseline:** `reza-bagheri66/LOGISTICS@e13d5f06ae3f8b1ff61762b4686aecc680705ffc`  
**Status:** Source-evidence reconciliation and logical ownership boundary review; external-owner confirmation and runtime integration proof outstanding  
**Scope:** Customer-order store-to-customer delivery only

---

## 1. Purpose

Reconcile the Session 02.58 Mission / Assignment / Shipment / Custody contract with the V1 ownership boundaries and the previously recorded source audits. Identify cross-app obligations, current owner, evidence, failure semantics and blockers without inventing external services or claiming that an uninspected provider exists.

This review is based on repository documents and recorded source audits. It is not a fresh source-code test run and does not verify services outside this repository.

## 2. Governing decisions

1. Logistics owns Shipment, Mission, Assignment, Courier operational profile/eligibility, tracking, custody, delivery proof, exceptions and Courier Finance.
2. Orders owns Order/VendorOrder commercial lifecycle and recipient/order snapshots. Logistics consumes typed references and sends validated Shipment lifecycle outcomes; it does not mutate Order state directly.
3. Stores owns store operations, opening hours, preparation configuration and the current source-baseline Product stock owner. The reviewed repository has no separate Inventory app; any future Inventory extraction requires a separate decision.
4. Accounts owns base user identity/authentication. Logistics owns Courier operational profile and eligibility. Accounts baseline does not prove phone ownership by OTP.
5. Notifications owns message channels, provider delivery, retry and delivery receipts if/when a platform service is identified. No such app/provider was found in the reviewed source baseline.
6. Support owns tickets and case lifecycle if/when a platform support service is identified. No such app/provider was found in the reviewed source baseline.
7. Geo owns reusable spatial primitives/selectors. Logistics owns Courier GPS session/tracking privacy and dispatch use. A road-routing provider is not present in the audited baseline.
8. Courier Finance is internal to Logistics. Accounting for shops/wholesalers is not a participant. A payment rail/adapter, if later selected, only executes transfers and does not own Courier Finance ledger or policy.
9. No cross-app ORM/FK/Migration coupling is authorized. External references remain typed IDs behind versioned contracts.

## 3. Reconciled ownership matrix

Status:
- **CHANGE_REQUIRED:** source evidence shows a missing or incompatible capability.
- **PARTIAL:** semantic boundary exists, but required owner confirmation or contract proof is incomplete.
- **NO_CHANGE_REQUIRED:** existing reusable capability is sufficient for its narrow stated purpose.
- **DEFERRED:** no current V1 implementation dependency is approved; revisit only when owner/service is identified.

| ID | Domain pair | Authoritative owner(s) | Logistics responsibility | Evidence / current status | Required closure |
|---|---|---|---|---|---|
| XAPP-01 | Orders + Stores + Logistics | Stores: hours/preparation defaults; Orders: order-specific preparation snapshot and commercial order; Logistics: Shipment dispatch lifecycle | Consume effective opening/preparation snapshot; do not infer readiness from hours or mutate order | Weekly hours and manual open flag exist; preparation snapshot and time-specific exception closure are not evidenced. CHANGE_REQUIRED P0 | Define preparation snapshot owner/value/revision, ready-for-pickup command, next-opening behavior and effective-time semantics |
| XAPP-02 | Orders + Logistics | Orders: Order/VendorOrder; Logistics: Shipment/Mission/Assignment | Create Shipment from eligible VendorOrder; publish Shipment outcomes; preserve independent multi-store shipment status | Order/VendorOrder exists; READY-for-pickup, Shipment, Mission and proof-linked transport status are absent from source baseline. CHANGE_REQUIRED P0 | Define eligible-to-ship intent, Shipment identity/idempotency, status mapping, partial completion and event acknowledgement |
| XAPP-03 | Orders + Stores/Product + Logistics | Orders: order cancellation intent; Stores/Product: current stock authority in source baseline; Logistics: physical Custody/return mission | Never change stock; report physical handover/return facts only | Inventory app absent; stock in Product; paid VendorOrder cancellation from shipped may restore stock without physical return proof. CHANGE_REQUIRED P0 | Block automatic sellable-stock restoration after physical handoff; require physical return, store receipt, inspection and explicit stock disposition |
| XAPP-04 | Stores + Logistics | Stores: merchant's nominated courier relationship (if enabled); Logistics: Courier eligibility, approval and dispatch authority | Validate nominated Courier and apply operational eligibility; nomination is not authorization | No Store-Courier nomination model found in source audit. CHANGE_REQUIRED P1 | Define nomination, revocation, approval, suspension override and scope of store-specific permission |
| XAPP-05 | Orders + Accounts/Identity + Logistics | Orders: recipient snapshot/destination; Accounts/Identity: verified identity/phone proof; Logistics: shipment-scoped access policy and Courier identity | Consume verified claims and enforce least-privilege shipment access; own operational Courier eligibility | User/UserAddress exist; OTP, verified phone and guest-recipient access are absent. CHANGE_REQUIRED P0 | Identify identity/OTP owner; define guest OTP, recipient snapshot, authorization and privacy contract |
| XAPP-06 | Logistics + Notifications | Notifications: channel/provider/delivery/retry; Logistics: business event and recipient eligibility | Emit versioned semantic notifications with dedupe identity; never send directly from domain views | No Notification app/provider in source baseline. CHANGE_REQUIRED P0 | Identify actual service owner/provider; define event delivery, deduplication, retry, OTP channel and delivery-state acknowledgement |
| XAPP-07 | Logistics + Support | Support: ticket/case lifecycle; Logistics: typed operational context and evidence references | Provide scoped Shipment/Mission/Courier references; no parallel ticket database | No Support app/provider identified. DEFERRED pending owner discovery | Identify actual Support owner before adapter or endpoint design; operational exception authority remains separately controlled |
| XAPP-08 | Logistics Courier Finance + Accounting | Logistics exclusively owns Courier Finance; optional payment rail executes transfer | Own earning, journal, holds, withdrawal, payout record and reconciliation | Accepted internal ownership decision supersedes historical Accounting dependency. NO ACCOUNTING CROSS-APP DEPENDENCY | If payment rail needed, select provider/owner and prove rail contract; do not integrate shop Accounting |
| XAPP-09a | Geo primitives + Logistics | Geo: WGS84/PostGIS/spatial selectors; Logistics: use of primitives | Reuse shared primitives; distinguish straight-line distance from road distance | PostGIS, WGS84 and selectors exist; Haversine is straight-line only. NO_CHANGE_REQUIRED for primitives | No duplicate spatial engine; consumer contract only |
| XAPP-09b | Routing + Tracking + Logistics | Logistics owns Courier GPS and privacy; routing provider owner to be selected | Track active Courier missions; consume road route/duration only from real provider | Road provider, GPS ingestion, stale-state policy absent. CHANGE_REQUIRED P1 | Define provider selection, route result validity, GPS authorization/cadence, stale handling and customer visibility |
| XAPP-10 | Stores/Product + Logistics | Logistics: return mission and physical custody evidence; Stores/Product: inspection and sellable-stock decision | Coordinate physical return and record receipt evidence; never set stock or inspection outcome | Return receipt, inspection and restock are not separated in source baseline. CHANGE_REQUIRED P0 | Define per-item return receipt, discrepancy/inspection, disposition and idempotent stock authority command |

## 4. Consequences for Session 02.58 handoff contract

The Assignment/Custody contract is consistent with the ownership boundaries only under these rules:

- Assignment acceptance is an internal Logistics fact; it does not change Orders or Stores commercial status.
- Store-to-Courier handoff requires a Stores-authorized actor assertion plus Courier receipt, tied to a Shipment.
- Courier-to-Courier handoff is entirely Logistics-owned and Shipment-scoped; it does not require Stores or Accounts to assert physical custody.
- Final Delivery Proof is Logistics-owned; Orders consumes the resulting validated shipment outcome and maps it to its own commercial status.
- A return requires Logistics to prove physical receipt by the store. Stores/Product remains the only current authority to inspect and decide sellable stock.
- Recipient OTP is an identity/access proof, not a Notification delivery receipt and not a substitute for physical Custody lineage.
- GPS and route data may support operational decisions but cannot replace handoff assertions or delivery proof.

## 5. Contract operation boundaries

| Operation | Initiating authority | Domain fact owner | Success acknowledgement required from | Failure behavior |
|---|---|---|---|---|
| VendorOrder becomes eligible for shipment | Orders | Orders for eligibility; Logistics for created Shipment | Logistics returns stable Shipment reference | No Shipment on ambiguous/ineligible/duplicate-conflict input |
| Store marks parcel ready | Authorized Store actor | Stores for readiness; Logistics for dispatch eligibility snapshot | Logistics accepts readiness for exact Shipment | No courier assignment inferred |
| Store-to-Courier pickup | Authorized Store actor + Courier | Logistics for completed Custody transfer; Stores for store assertion | Both store handover and Courier receipt, plus arrival evidence | Custody remains with store / unresolved state |
| Courier-to-Courier handoff | Current Courier + receiving Courier | Logistics | Both authenticated assertions for same Shipment | Prior Custody holder remains recognized |
| Final delivery | Courier + recipient proof | Logistics for proof and Shipment; Orders for commercial order status | Logistics validates proof and custody lineage | Review/exception; no delivered event to Orders |
| Physical return | Authorized return instruction + Courier + Store receipt | Logistics for return transport; Stores/Product for inspection/stock disposition | Store confirms receipt; stock owner later decides disposition | No sellable stock increment on cancellation or courier arrival |
| Recipient access | Recipient OTP challenge | Identity service for phone proof; Orders for recipient snapshot; Logistics for shipment authorization | Valid challenge plus scoped authorization | Deny, rate-limit and audit |
| Mission/ETA notification | Logistics business event | Logistics for event; Notification owner for delivery | Notification service acknowledgement if available | Retry/deduplicate per provider contract; no false delivered notification |
| Support case | Courier/ops actor | Support for ticket; Logistics for operational facts | Support case reference | No assumed ticket creation if Support owner unavailable |

## 6. Source-level blockers and non-claims

- The audit documents are based on prior repository source inspection; no tests were executed in this session.
- No current source code or migration was changed.
- The external Notification, Support, identity OTP and road-routing providers are not identified or verified.
- The current stock owner in the inspected source baseline is Stores/Product, not a separate Inventory app.
- Accounting shop/wholesaler product is explicitly excluded from Courier Finance.
- This review does not approve API endpoints, event schemas, payloads, transports, adapters, ORM relations, database constraints, migrations or implementation.

## 7. Session 02.59 conclusion

Cross-app boundaries are now reconciled at the logical ownership level, and all known gaps are explicit. This is **not** evidence that every cross-app dependency is ready for integration. XAPP-01/02/03/05/06/10 remain P0 blockers; XAPP-04 and XAPP-09b remain P1; XAPP-07 is deferred pending owner discovery; XAPP-08 is internal to Logistics with no shop-Accounting dependency.

The next required artifact is the operation-level proof matrix. Physical Design and Implementation remain gated until required owners/contracts and proof obligations are closed.


## 8. Session 02.66 — Canonical Precedence and Readiness Gate

This section supersedes the Session 02.59 next-step statement in §7. The Operational Proof Matrix already exists; creating it is no longer the next artifact.

### Current canonical authority

1. Current semantic decisions and cross-app disposition are governed by the latest sections of the Cross-App Review Register, Orders/Shipment Contract, Pickup/Custody/Cancellation Contract, Return/Stock Contract, Recipient/Identity/Notification Contract, and Assignment/Custody/Handoff Contract.
2. The Operational Proof Matrix defines expected evidence only; it is not evidence of execution.
3. This reconciliation document records the Session 02.59 historical baseline and remains subordinate to later Session 02.64–02.66 clarifications.
4. Historical architecture plans and audit summaries cannot override the bounded Logistics V1 scope or later explicit ownership decisions.

### Readiness assessment

| Gate | Status | Reason |
|---|---|---|
| V1 scope boundary | ESTABLISHED | Customer last-mile only; no wholesale/facility platform scope |
| Logical domain ownership | DOCUMENTED / owner acknowledgement pending | Orders, Stores/Product, Logistics and shared identity/notification boundaries stated |
| Assignment/Custody/Earning semantics | DOCUMENTED / runtime proof pending | Handoff and per-Shipment attribution defined; OP-10..24 not executed |
| Cross-app contracts | DRAFTED / NOT FROZEN | Source commands, revisions, status mappings and external owners unresolved |
| Source conformance | PARTIAL / NOT VERIFIED | Audits identify source gaps; required corrections and tests not proven |
| Operational proof | SPECIFIED / NOT EXECUTED | OP-01..OP-34 all NOT EXECUTED |
| Physical design | NOT READY | Logical/source owner gates and concurrency/security proof prerequisites remain open |
| Implementation | NOT AUTHORIZED | No Contract Freeze or Physical Design Freeze |

### Next bounded stage

Session 02.67 should produce a source-evidence closure plan, not ORM or Migration code. It must map each P0/P1 blocker to: exact source owner, source files/behavior to verify, required owner acknowledgement, test/evidence artifact, and closure criterion. If the necessary source repository or owner confirmation is unavailable, retain the item OPEN; do not infer closure.

The following remain NOT APPROVED: Contract Freeze, Physical Design Freeze and Implementation Authorization.


## 9. Session 02.97 — Current P0 Reconciliation Addendum

The current cross-app command and evidence crosswalk is [Session 02.97](LOGISTICS_V1_SESSION_02_97_P0_CROSS_APP_CONTRACT_RECONCILIATION_AND_EVIDENCE_GATES.md). This addendum supersedes only the historical “next artifact” note in §7; it does not rewrite historical findings.

- P0-01/02/03/06 policy decisions remain CLOSED_WITH_GUARD; source/runtime evidence remains OPEN.
- P0-03 source remains CHANGE_REQUIRED in the audited baseline.
- P0-04 Identity/OTP and P0-05 Notifications remain OPEN_EXTERNAL/BLOCKED; actual owner/provider and approved route are not identified in repository evidence.
- P0 cross-domain acknowledgements must bind stable operation identity, canonical business identity, source revision, authoritative outcome and owner-side result reference; UNKNOWN must reconcile using the original identity.
- PG-X01..X08 and EXT-X01..X03 remain NOT RUN; OP-01..34 remain NOT EXECUTED.
- No clause or interface is closed/frozen by this addendum; H2 and H4-EXECUTE remain blocked, and all freeze gates remain NOT APPROVED.

## 10. Session 03.20 — Operation Identity / Revision / Acknowledgement Crosswalk

The operation-level cross-domain matrix is [Session 03.20](LOGISTICS_V1_SESSION_03_20_CROSS_DOMAIN_OPERATION_IDENTITY_AND_RECONCILIATION_MATRIX.md). It supplements (does not supersede) the historical XAPP ownership matrix and later P0 contract addenda.

It clarifies distinct canonical business, source revision, operation, message, correlation, causation, owner-scoped ordering, consumer receipt and result identities. Every state-changing operation must use its owning domain's stable identity; a timeout after possible acceptance is UNKNOWN and must reconcile with the same identity. Exact source revisions are pinned. A consumer acknowledgement cannot substitute for the source owner's fact or result. RECEIVED/VALIDATED/ACCEPTED/COMMITTED/REJECTED/UNKNOWN must not be collapsed.

No universal envelope, global idempotency format, broker, outbox/inbox schema, retry/timeout policy or transaction strategy is selected. Existing XAPP/P0/OP/PG/EXT anchors remain the only registers. P0-01..06 and source/owner/runtime gaps remain unchanged; no Contract Freeze or implementation authorization follows.
