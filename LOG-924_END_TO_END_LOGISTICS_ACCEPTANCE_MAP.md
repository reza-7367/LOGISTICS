# LOG-924 — End-to-End Logistics Acceptance Map

- Date: 2026-12-15
- Repository: `reza-7367/LOGISTICS`
- Documentation baseline: LOG-923 merge `ad449beecb403e0573cf86a64122d58227e9d8b7`
- Source-audit baseline: `323dfa7ce88df1924060820095ad8ef01cb3b815`
- Work type: documentation-only acceptance decomposition, based on LOG-923 source findings
- Scope: one VendorOrder fulfillment generation / one Shipment, with explicit parent-order and multi-Store boundaries
- Exclusions: no application code, schema, migrations, tests, Django commands, SQL, database connections, Actions dispatches, production or deployment operations

## 1. Purpose and acceptance unit

This document turns LOG-923's source audit into a reviewable V1 acceptance contract. It does not declare any stage complete merely because a model, service, test file or URL exists.

The smallest end-to-end acceptance unit is **one exact VendorOrder fulfillment generation mapped to one immutable Shipment**. A parent Order may contain multiple VendorOrders / Shipments. Parent completion is therefore a separate aggregation decision and must not be inferred from one Shipment's success.

The target journey is:

`Checkout → authorization → durable event → Shipment → Mission/Manifest → eligibility → Offer → Assignment → Pickup/Custody → recipient proof → VendorOrder completion`

Returns, failed delivery, GPS/tracking, road ETA and pilot operations are related but separately gated capabilities; they are not silently assumed to be part of the happy-path proof.

## 2. State and ownership map

| # | Stage / owner | Source-derived current position (LOG-923) | Required acceptance evidence | Current disposition |
|---|---|---|---|---|
| 1 | Checkout and commercial Order — Orders | Order/VendorOrder and payment flow exists; multi-Store segmentation is Orders-owned. | A committed VendorOrder identity, exact fulfillment generation and stable commercial snapshot; parent-child relationship retained. | Existing; end-to-end evidence not qualified here. |
| 2 | Fulfillment authorization — Orders | Trusted read port locks and validates exact authorization identity/hash and immutable snapshot. | Authorization is ACTIVE for the exact VendorOrder generation; revoked, stale, mismatched or superseded generations cannot create new responsibility. | Service/contract exists; needs journey qualification. |
| 3 | Outbox → Inbox — Orders + Logistics adapter | Durable Outbox/Inbox records and lease-aware synchronous consumer exist; consumer is not itself a worker entry point. | Event identity is durable; duplicate delivery is idempotent; lease/retry/replay behavior is bounded; poison/UNKNOWN outcomes are visible; actual publisher/worker activation and caller are identified. | Adapter exists; automatic publisher/scheduler activation not demonstrated. |
| 4 | Shipment resolution — Logistics | Immutable, generation-scoped idempotent resolver exists. | Exactly one Shipment for the authorized generation; duplicate request returns same identity; conflicting snapshot or generation fails closed; lineage points back to authorization. | Core service/model exists; operational caller must be mapped. |
| 5 | Mission + sealed Manifest — Logistics | Idempotent Mission creation and sealed manifest persistence exist. | Manifest contains the exact eligible Shipment set; membership is immutable after sealing; duplicate creation is stable; no conflicting active Mission responsibility. | Core service/model exists; operational entry point not mapped in URLconf. |
| 6 | Courier eligibility — Logistics + authoritative Courier source | Fail-closed validation exists; provider is external and the expected setting was absent from audited tracked settings. | Authoritative provider returns a fresh, attributable decision covering Courier, Mission, manifest and exact Shipment set; missing/stale/partial provider data blocks dispatch. | Contract/validator exists; provider/configuration gap. |
| 7 | Offer + acceptance / Assignment — Logistics | Offer and acceptance services/views exist; exact offered authenticated Courier accepts whole sealed manifest; Mission has one Assignment. | Only the intended authenticated principal can accept; competing acceptances resolve to one winner; idempotent retry returns same result; offer expiry/revocation is enforced; acceptance alone never creates Custody. | Partial HTTP surface exists; full orchestration/eligibility remains gated. |
| 8 | Arrival at Store — Logistics | Authenticated assigned Courier can record immutable, idempotent arrival for a Shipment. | Actor, Assignment, Shipment generation, Store and attempt correlate; duplicate arrival is idempotent; wrong actor or stale attempt is rejected. | Service exists; caller/route not exposed in audited URLconf. |
| 9 | Store handover + Courier receipt → Custody — Stores evidence + Logistics | Store handover and Courier receipt are separate matching facts; Logistics creates Shipment Custody. | Exact Store, Shipment, generation, attempt and Courier agree; evidence is attributable and immutable; only reconciled evidence creates one Custody; Assignment is not treated as possession. | Core paths exist; journey qualification and operational entry point remain open. |
| 10 | Courier-to-Courier handoff — Logistics | Bilateral handoff model/service exists; no route was exposed in audited Logistics URLconf. | Current holder releases and next Courier accepts the same Shipment/attempt; no overlapping recognized holders; retry/replay cannot duplicate transfer; UNKNOWN outcome is reconciled before another transfer. | Service/model exists; operational exposure/caller gap. |
| 11 | Assignment closure + revocation recovery — Logistics, using Orders facts | Closure and bounded Orders-revocation recovery exist; not a general exception/case system. | Closure proves either custody lineage release or matching non-handover evidence; revocation is bound to exact generation; replay is idempotent; unresolved custody cannot be silently discarded. | Bounded paths exist; full exception lifecycle remains open. |
| 12 | Final recipient delivery proof — Logistics + authoritative recipient/Identity source | No final DeliveryProof model/service/route was found in the audited source. | Proof binds exact Shipment and generation, authorized recipient/delegate, purpose-bound challenge, recognized current Custody holder, immutable timestamp/evidence and idempotency key. | **Missing; highest-priority functional gap.** |
| 13 | VendorOrder completion — Orders, guarded by Logistics proof | `shipped` requires matching Custody; reviewed `shipped → completed` transition lacks final DeliveryProof guard. | Orders accepts only an authenticated Logistics proof acknowledgement for the same Shipment/generation; duplicate acknowledgement is idempotent; proof mismatch, UNKNOWN or revocation blocks completion. | **Missing completion guard.** |
| 14 | Parent Order aggregation — Orders | Parent order is Orders-owned; multi-Store segmentation remains there. | Parent Order completes only when every required child VendorOrder/Shipment reaches its own valid terminal success or explicitly approved alternate commercial outcome. One delivered child cannot complete unresolved siblings. | Acceptance rule; requires Orders-owner contract confirmation. |
| 15 | GPS / tracking / ETA — Geo + Logistics | Shared Geo helpers and straight-line reference distance exist; no duration/ETA and no Logistics GPS ingestion/live tracking were found. | Authenticated location source, freshness/accuracy policy, privacy boundary, event ordering, retention and road ETA provider are defined and tested separately. | Not part of minimum delivery-proof gate; future work. |
| 16 | Returns / failed delivery / receiving — Logistics transport; Stores stock authority; Orders commercial outcome | Stores-side return receipt/inspection evidence exists; complete Logistics return transport/Custody and acknowledgement chain not found. | Failed attempt, return authorization, reverse Custody, Store receipt, inspection, stock disposition and refund/cancellation are distinct owner-authored facts with their own idempotency and audit chain. Logistics never mutates stock or invents refund outcomes. | Incomplete; separate workflow acceptance required. |

## 3. Non-negotiable invariants

1. **Generation identity:** every operation is tied to one exact VendorOrder fulfillment generation and its immutable authorization snapshot.
2. **Single responsibility:** one Shipment generation has one unambiguous active operational responsibility; manifest and Assignment conflicts fail closed.
3. **Actor authority:** every mutation is attributable to an authenticated actor or explicitly trusted service principal with a narrowly scoped authority.
4. **Assignment ≠ Custody:** accepting an Offer does not prove physical possession. Custody requires matching Store handover and Courier receipt.
5. **One current holder:** after each completed handoff, exactly one Courier is recognized as current Custody holder; uncertain transfers are reconciled, not guessed.
6. **Delivery ≠ Custody:** Courier possession is not customer receipt. Only accepted recipient-bound DeliveryProof can authorize successful VendorOrder completion.
7. **Parent aggregation:** a parent Order cannot become completed while any required child fulfillment remains unresolved.
8. **Owner boundaries:** Orders owns commercial status/refund; Stores owns Store authority/readiness and stock facts; Accounts owns identity/login; Geo owns shared geographic contracts; Logistics owns shipment/mission/dispatch/pickup/custody/delivery evidence and operational recovery.
9. **Idempotency and replay safety:** each externally retriable command/event has a stable identity; duplicate requests return the original result or a deterministic conflict, never a second physical responsibility.
10. **UNKNOWN is not success:** timeouts, lost responses and ambiguous external outcomes must enter a bounded reconciliation path. Do not retry an irreversible physical action blindly.
11. **Evidence immutability:** custody and delivery evidence is append-only/auditable; correction is represented by a compensating or superseding fact, not silent mutation.
12. **No cross-domain inference:** Logistics cannot infer Store stock disposition, Orders refund, recipient authority or Account identity from unrelated records.

## 4. Minimum single-Shipment acceptance scenario

A V1 scenario is accepted only when all of the following are demonstrated on an explicitly approved disposable/staging environment and exact commit:

- One Checkout creates a parent Order and the exact VendorOrder generation under test.
- Orders issues one active immutable fulfillment authorization; its identity, generation and snapshot hash are recorded.
- The Outbox event is delivered to the Logistics Inbox; duplicate/replayed delivery does not create another Shipment.
- Shipment resolution returns exactly one immutable Shipment for that generation.
- A Mission is created with a sealed manifest containing that Shipment and no conflicting active assignment.
- A configured authoritative eligibility provider returns a fresh positive decision for the exact Courier/Mission/manifest/Shipment set.
- One Offer is issued and accepted by the exact authenticated Courier; competing/replayed acceptances cannot create another Assignment.
- The Courier records arrival; Store handover and Courier receipt independently match the same Shipment, generation, attempt and Courier; one Custody record is created.
- If a handoff occurs, bilateral release/receipt establishes the next and only recognized holder.
- The recognized current holder completes a recipient-authorized challenge; Logistics records immutable DeliveryProof for the exact Shipment/generation.
- Logistics sends an idempotent proof acknowledgement; Orders rejects completion without it and accepts completion only for the matching VendorOrder generation.
- Parent Order aggregation waits for all required child fulfillments.
- The evidence bundle includes actor identities, event/command IDs, generation, timestamps, state transitions, proof references, replay behavior and bounded failure/recovery outcomes.
- The focused acceptance tests and runtime scenario are run only after separate exact-scope owner approval; record exact commit, run, scope, result and skipped checks.

This is a target acceptance contract, not a claim that the current repository passes it.

## 5. Required negative and recovery cases

| Case | Required behavior |
|---|---|
| Duplicate Checkout event / Outbox replay | Same authorization and Shipment identity; no duplicate responsibility. |
| Revoked or superseded authorization | Shipment creation/dispatch for that generation is blocked or moved through bounded recovery; no stale authorization accepted. |
| Eligibility provider missing, stale or UNKNOWN | Fail closed; no Offer is issued. |
| Wrong Courier or competing acceptance | Reject wrong actor; exactly one Assignment wins. |
| Courier arrival without matching Store handover | No Custody is created. |
| Store handover and Courier receipt mismatch | No Custody; preserve evidence and surface reconciliation. |
| Handoff response lost / UNKNOWN | Do not assume release or receipt; reconcile authoritative handoff state before another transfer. |
| Assignment closed while Courier still holds Custody | Reject closure unless valid release/non-handover evidence meets the exact closure rule. |
| Delivery challenge expired, replayed, wrong recipient or wrong Shipment | Reject proof; do not complete VendorOrder. |
| Proof acknowledgement lost / duplicated | Retry idempotently; Orders state and proof reference converge to one result. |
| One child VendorOrder delivered while sibling unresolved | Parent Order remains non-completed. |
| Failed delivery / return | Separate forward and reverse Custody, Store receipt/inspection, stock and commercial outcomes; no inferred stock/refund changes. |

## 6. Operational entry-point and provider inventory

LOG-923 found that the current Logistics URLconf exposes only Offer list/create and Offer acceptance. Shipment resolution, Mission creation, Pickup arrival/receipt, Courier handoff, Assignment closure and Recovery exist as service-layer paths without routes in that URL module. This is not automatically a defect if a trusted internal orchestrator is intended, but each must have a named caller and an operational execution path before end-to-end acceptance.

Before implementation qualification, produce an explicit caller matrix:

- Outbox publisher / scheduler / worker → Inbox consumer → Shipment resolver.
- Trusted orchestrator / worker → Mission and sealed Manifest creation.
- Eligibility provider + configuration → Offer issuance.
- Authenticated Courier interface → Offer acceptance, arrival, receipt and handoff.
- Store-authorized interface/service → handover evidence.
- Recipient challenge provider (Identity/OTP owner) → recipient authorization result.
- Logistics DeliveryProof service → Orders completion acknowledgement.
- Recovery worker/operator → bounded reconciliation for UNKNOWN, revocation and failed operations.

The existence of a service function is not evidence that a worker, UI, API or scheduler invokes it.

## 7. DeliveryProof design preconditions

Do not start implementation until these contracts are source-backed and owner-confirmed:

1. **Recipient authority:** what Orders snapshot identifies the intended recipient and what policy makes that snapshot authoritative for the exact VendorOrder generation?
2. **Delegate grant:** whether another person may receive; who grants it, its scope, expiry, revocation and audit record.
3. **Identity/OTP:** authoritative challenge issuance and verification source, purpose binding, expiry, attempt limits, replay protection and verification reference. Logistics must not invent or store an independent identity authority.
4. **Current Custody holder:** exact source-of-truth query and concurrency rule for the recognized holder at proof time.
5. **Proof record:** immutable fields, evidence classification, timestamp source, retention/privacy policy and correction/supersession semantics.
6. **Idempotency / UNKNOWN:** stable proof and acknowledgement keys; behavior when verification succeeds but the response is lost; reconciliation source and operator action.
7. **Orders acknowledgement:** narrow port/contract that accepts a proof reference only for the exact VendorOrder generation and enforces the `shipped → completed` guard.
8. **Notifications:** whether notification is required for challenge delivery, which provider owns it, and how provider failure affects proof issuance (never treat notification delivery as proof).
9. **Authorization / API exposure:** actor permissions and minimal route/service entry points for Courier and recipient without exposing unrelated customer data.
10. **Focused test plan:** only after design review, list exact tests for authorization, replay, mismatch, expired challenge, concurrent proof, lost acknowledgement and parent aggregation. Separate owner approval is required before execution.

## 8. Prioritized work packages and gates

| Order | Work package | Deliverable | Gate / dependency |
|---|---|---|---|
| 1 | LOG-924 acceptance map | This state/ownership/invariant/negative-case contract. | Documentation review only. |
| 2 | LOG-925 DeliveryProof source/authority preflight | Exact source paths and owners for recipient snapshot, delegate grant, OTP, Custody holder, Notification and Orders acknowledgement. | No implementation; resolve all authoritative dependencies. |
| 3 | LOG-926 DeliveryProof + completion guard design | Minimal Logistics evidence model/service/API and Orders-owned transition guard/ack contract, including UNKNOWN and replay semantics. | Separate design approval before code. |
| 4 | LOG-927 caller/provider wiring plan | Named worker/UI/API callers and authoritative Courier eligibility configuration; route gaps resolved with minimal Logistics-owned interfaces. | No broad Accounts/Stores redesign. |
| 5 | Focused implementation and qualification | Smallest code/test slices with exact acceptance evidence. | Each test/CI run requires separate exact-scope owner approval. |
| 6 | Broader operations | Pricing quote alignment, tracking/ETA, returns/exceptions, staging/pilot. | Only after core single-Shipment acceptance and separate approvals. |

## 9. Current disposition and limits

- LOG-923 was a read-only source audit; this map is a documentation decomposition of those findings.
- No tests, Django commands, SQL, database connections, migrations, Actions dispatches, production or deployment operations were performed for LOG-924.
- No application behavior or schema was changed.
- Physical Design Freeze remains **NO**.
- Global Implementation Authorization remains **NO-GO** outside separately approved narrow slices.
- Manual CI remains owner-controlled. This document does not authorize tests, workflow dispatches or implementation.
- Source-derived findings refer to LOG-923's audited baseline. Any code change since that baseline requires a focused source recheck before implementation.

## 10. References

- `LOG-923_END_TO_END_LOGISTICS_FLOW_AUDIT.md` — source findings and blob inventory.
- `LOGISTICS_DECISION_LOG.md` — LOG-922 Logistics-first scope decision.
- `LOGISTICS_ROADMAP.md` and `LOGISTICS_IMPLEMENTATION_STATUS.md` — active priorities and gates.
- `AGENTS.md` — repository execution, testing and ownership rules.
