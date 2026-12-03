# Assignment–Custody–Earning Conformance Review — Logistics V1

**Session:** 02.57  
**Date:** 2026-11-28  
**Repository baseline reviewed:** `reza-bagheri66/LOGISTICS@30051cb2f490678a96d45aa8ad2b625cba3936f8`  
**Status:** Source/document conformance audit; semantic gaps identified; no Contract Freeze, Physical Design Freeze, or Implementation Authorization  
**Scope:** Customer-order store-to-customer delivery in Logistics V1  
**Authority:** Current V1 modular baseline and accepted scope/decision records take precedence over historical design artifacts.

---

## 1. Purpose

This review tests whether the documented Mission, Assignment, Shipment, Custody, and Delivery Proof semantics can supply the facts required by the accepted Courier Finance policy.

The required business chain is:

`Shipment → accepted Assignment → courier responsibility → custody transfer(s) → final Delivery Proof → earning attribution`

This is a documentation/source conformance review. It does not create a database schema, ORM model, API, event payload, migration, or executable test.

## 2. Evidence reviewed

The following current repository artifacts were reviewed at the baseline above:

- `معماری/لجستیک/LOGISTICS_V1_MODULAR_ARCHITECTURE.md`
- `معماری/لجستیک/LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md`
- `معماری/لجستیک/LOGISTICS_V1_COURIER_EARNING_POLICY.md`
- `معماری/لجستیک/LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md`
- `LOGISTICS_INTEGRATION_CONTRACTS.md` §§130, 132, 136
- `LOGISTICS_ARCHITECTURE.md` §§150–162 and §163–164 Courier Finance decisions
- `LOGISTICS_DATA_MODEL.md` §§126–128 and §§166–175
- `LOGISTICS_DECISION_LOG.md` LOG-525 through LOG-528
- `معماری/لجستیک/LOGISTICS_V1_ACCOUNTS_NOTIFICATIONS_SUPPORT_AUDIT.md`
- `معماری/لجستیک/LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md`

The repository tree at the reviewed baseline contains no implemented `logistics` Django app, no Logistics Assignment/Mission/Courier/Custody/DeliveryProof model package, and no Logistics migrations. Therefore, this review can establish documented semantic coverage only; it cannot claim runtime or source-code conformance.

## 3. Authority and precedence

1. Current Logistics V1 is customer-order store-to-customer delivery. Wholesale transport and direct Logistics-to-Inventory integration are outside this V1 (LOG-525/LOG-527).
2. The current V1 modular architecture is the target baseline for Shipment, Mission, Dispatch, Courier, Tracking, Custody, Delivery Proof, Exceptions, and Earnings.
3. Courier Finance semantic decisions in LOG-528 and the current Courier Finance contracts govern earning attribution, policy pinning, holds, and payout semantics.
4. Older facility/freight/wholesale and store-managed-delivery documents are historical evidence only where inconsistent with the current V1 baseline. In particular, the older `DELIVERY_RESPONSIBILITY_AND_FULFILLMENT_DESIGN_v1.md` text that excludes platform courier integrations must not override the newer V1 customer-order courier scope.
5. The old LOG-467 Order/Inventory proof path is explicitly non-normative for current V1 under LOG-527. Orders remains the business authority; it coordinates any upstream stock workflow before issuing a Logistics-eligible intent.

## 4. Conformance matrix

Status meanings:
- **DOCUMENTED:** The semantic rule is stated in a current V1 artifact.
- **PARTIAL:** Some required facts or one leg of the lifecycle are documented, but the complete chain is not.
- **OPEN:** The required relationship or lifecycle rule is not sufficiently specified.
- **NOT IMPLEMENTED / NOT PROVEN:** No runtime model or executable proof exists in the reviewed repository baseline.

| # | Required capability | Current evidence | Assessment | Gap / consequence |
|---|---|---|---|---|
| 1 | Assignment identifies the exact Shipment and Courier | Finance Crosswalk §3 requires Shipment ID, Assignment ID, Courier ID, accepted time, and effective policy revision to be auditable. Contract §136 requires Shipment-scoped acceptance. | PARTIAL | Required semantic attributes are named, but no canonical Assignment aggregate/record contract or executable source exists. |
| 2 | Mission acceptance is atomic across competing Couriers | Modular Architecture §§5.1–5.2 defines Mission states and first-valid-acceptance wins atomically. | DOCUMENTED (Mission level) | This does not itself prove a separate accepted Assignment for every Shipment inside a multi-Shipment Mission. |
| 3 | A Shipment may be carried through sequential Missions / reassignment | Modular Architecture §5.3 says one Shipment may have more than one Mission sequentially, while a Mission may carry multiple Shipments. | PARTIAL | Sequential Mission membership is stated, but per-Shipment Assignment history, active responsibility cutoff, and reassignment outcome are not fully specified. |
| 4 | First accepted Assignment is identifiable per Shipment | LOG-528 pins the economic policy revision on the first valid accepted Assignment for that Shipment. | OPEN | Mission-level acceptance and Shipment-level policy pinning have not been reconciled into one unambiguous rule. A Batch Mission may contain multiple Shipments; the documents do not yet prove how each Shipment receives its own first-acceptance fact. |
| 5 | Store-to-Courier custody transfer is evidenced | Modular Architecture §6.1 requires courier arrival, authorized store handover, and courier pickup confirmation for the same Shipment; all three are required. | DOCUMENTED (store → courier) | This establishes the initial store-to-courier handover only. It does not define later courier-to-courier transfers. |
| 6 | Courier-to-Courier handoff is evidenced | Finance Crosswalk §4 requires valid custody lineage for final attribution and sends incomplete/conflicting lineage to review. | OPEN | No complete operational handoff contract was found defining releasing Courier, receiving Courier, Shipment scope, mutual confirmation/evidence, effective time, and the exact point responsibility changes. |
| 7 | Final delivery proof is Shipment-scoped | Modular Architecture §6.2 requires a separate one-time delivery code per Shipment. Contract §130 requires Shipment ID and proof reference. | DOCUMENTED (semantic requirement) | The concrete proof record/contract and its validation/authority rules are not frozen or implemented. |
| 8 | Final delivery proof identifies the Courier who physically completed delivery | Contract §130 requires a typed Courier ID in the qualifying delivery event; Finance Crosswalk §4 attributes earning to the Courier with valid final-delivery proof and custody lineage. | PARTIAL | The required association is stated, but no end-to-end proof establishes that the named Courier held valid custody at the delivery time. |
| 9 | Custody history can establish the final responsible Courier | Earning Policy and Finance Crosswalk require attribution from custody history and valid proof; ambiguity must fail closed to PENDING/review. | PARTIAL | The requirement is clear; the event ordering, custody predecessor/successor rules, correction semantics, and queryable lineage are not fully specified. |
| 10 | Reassignment does not change the Shipment's pinned economic policy | Finance Crosswalk §3 and LOG-528 state that reassignment does not silently change the pinned revision. | DOCUMENTED (policy rule) | Depends on resolving row 4: the first Shipment-scoped accepted Assignment must be uniquely identifiable. |
| 11 | Previous Couriers do not receive automatic earning or split | Finance Crosswalk §4 and LOG-528 assign default primary earning to the final delivering Courier; split requires a separately approved, versioned allocation policy. | DOCUMENTED (policy rule) | The operational evidence needed to identify the final Courier remains open (rows 6–9). No multi-Courier split policy is approved. |
| 12 | Duplicate/replayed proof cannot create duplicate earning | Earning Policy §8 and Contract §130 require idempotency and one primary earning per Shipment/earning type. | DOCUMENTED (semantic requirement) | The business identity is described; physical uniqueness and replay tests remain unapproved/unexecuted. |
| 13 | Batch delivery preserves per-Shipment earning independence | Contract §130 and Finance Crosswalk §§4–5 state that Mission aggregate does not create earning; each Shipment is evaluated independently. | DOCUMENTED (policy rule) | Per-Shipment Assignment acceptance and final custody attribution still need the resolution above. |
| 14 | Route distance is not double-counted across Batch or handoff | Finance Crosswalk §5 and Calculation Framework §12.2 require a provable leg-to-Shipment/Courier allocation; otherwise distance component is disabled/review. | DOCUMENTED (safe fallback) | Allocation policy remains open; this does not block base earning where the pinned policy explicitly allows base-only. |
| 15 | Ambiguous custody or proof blocks release | Finance Crosswalk §§4, 6–7 requires PENDING/review and prohibits release while applicable hold/review remains. | DOCUMENTED (fail-closed policy) | Depends on implementing and proving the custody/proof lineage. |
| 16 | Corrections preserve historical facts | Finance policy and Ledger design require reversal/adjustment entries rather than overwriting earning history. | DOCUMENTED (financial correction rule) | Operational corrections to Assignment, handoff, and Delivery Proof need corresponding append-only/supersession semantics and are not yet fully cross-referenced. |

## 5. Key findings

### F-01 — Mission acceptance and Shipment-scoped Assignment are different concepts

The current modular baseline makes Mission acceptance atomic and permits a Mission to contain multiple Shipments. It also permits one Shipment to participate in multiple sequential Missions. Courier Finance, however, requires the first valid accepted Assignment **for each Shipment**.

These rules are compatible only if the domain can unambiguously derive and preserve a Shipment-scoped acceptance fact from a Mission-level assignment. The current documents do not yet specify that derivation.

**Disposition:** OPEN — semantic contract required before physical design. Do not assume that one Mission acceptance automatically pins every Shipment unless the accepted assignment scope and membership are explicit and immutable for that acceptance.

### F-02 — Store handoff does not prove courier-to-courier handoff

The three-party confirmation rule covers Store → Courier. It does not cover Courier A → Courier B after reassignment, breakdown, route split, or other operational transfer.

**Disposition:** OPEN — define the business handoff rule and evidence/authority semantics before selecting storage or state fields.

### F-03 — Final delivery proof requirement is stronger than the current evidence chain

The earning contract requires a typed Courier identity and proof reference for a Shipment. The Finance policy additionally requires valid custody lineage. The reviewed documents do not yet prove that the Courier identified by the final proof is the Courier who held valid custody immediately before the delivery event.

**Disposition:** OPEN — the proof-to-custody relationship and time/order semantics must be specified. A Courier ID on a proof by itself is not sufficient evidence of custody.

### F-04 — The default final-Courier earning rule is accepted but not yet operationally provable

The default rule remains: one primary earning per Shipment goes to the Courier with valid final-delivery proof and complete custody lineage. Earlier Couriers do not receive an automatic share. Multi-Courier allocation requires a separate versioned policy.

**Disposition:** KEEP THE POLICY; do not weaken it. Until F-01 through F-03 are resolved, ambiguous cases remain PENDING/review and cannot be released.

### F-05 — Legacy documents must not reintroduce superseded scope or ownership

The older store-managed-delivery document and earlier Courier Finance wording that assigns payment/accounting ownership externally conflict with newer decisions. LOG-525/LOG-527 and the later Courier Finance decisions take precedence. Historical artifacts are preserved but are not implementation authority.

**Disposition:** Historical-only where superseded; do not import their legacy state machines or cross-app dependencies into the current V1.

## 6. Minimum semantic closure required before Physical Design

The following questions must be answered at the business/contract level first:

1. Is an Assignment always scoped to one Mission, one Shipment, or can one Assignment explicitly cover a set of Shipments? If it covers a set, how is each Shipment's accepted-assignment fact independently established?
2. When a Mission is accepted for a Batch, does every Shipment in its immutable accepted scope receive the same acceptance timestamp and Courier attribution, or can membership/acceptance be partial? Define the exact business rule.
3. Can a Shipment have multiple sequential accepted Assignments? Define which event closes the prior Courier's active responsibility and what happens if reassignment occurs before pickup, after pickup, or during transit.
4. Is courier-to-courier physical handoff supported in V1? If yes, define the two parties' confirmation/evidence and the responsibility-transfer point. If no, define the safe operational disposition for a Shipment that cannot remain with its current Courier.
5. What evidence proves the final delivering Courier had valid custody at the delivery time?
6. How are late, duplicated, corrected, disputed, or out-of-order Assignment, custody, handoff, and Delivery Proof facts reconciled without rewriting history?
7. Which exact accepted Assignment establishes the Shipment's immutable earning-policy revision when more than one Mission/Assignment is involved?

These are semantic questions, not a request to choose columns, foreign keys, tables, database constraints, or API payloads.

## 7. Explicit non-decisions

This review does **not**:
- choose Mission/Assignment cardinality or a database representation;
- approve a courier-to-courier handoff workflow;
- authorize multi-Courier earning allocation;
- select ORM models, fields, FK paths, indexes, constraints, migrations, APIs, event schemas, or transport;
- claim runtime source conformance or successful tests;
- approve Contract Freeze, Physical Design Freeze, or Implementation Authorization.

## 8. Stage conclusion

**Session 02.57 result:** the Courier Finance policy is semantically coherent at the policy level, but the Assignment–Custody–Delivery Proof chain is only partially conformant. F-01, F-02, and F-03 are the principal blockers for deterministic final-Courier attribution. The safe current behavior is fail-closed: no earning release when Shipment-scoped assignment history, custody continuity, or final Courier identity cannot be proven.

**Next step:** resolve the seven semantic questions in §6 against the current V1 modular baseline, record only the necessary decisions, and then update the canonical modular architecture and contracts. Physical design remains gated until those semantic contracts are closed.
## 9. Session 02.58 disposition — semantic closure

The detailed semantic resolution is recorded in [LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md).

The prior findings are resolved at the **business-contract level**, not at runtime/source-proof level:

- **F-01 — Mission acceptance vs Shipment-level policy pinning:** one Assignment accepts one Mission with an immutable Shipment manifest. Acceptance applies to every member; each Shipment independently resolves that Assignment/Courier/accepted-at fact for its policy pin. Partial acceptance and post-acceptance manifest mutation are prohibited.
- **F-02 — Courier-to-Courier handoff:** V1 supports explicit Shipment-scoped release and receipt confirmations by both Couriers. The prior holder remains Custody holder until both confirmations reconcile. Reassignment alone never transfers Custody.
- **F-03 — final Courier proof:** final Delivery Proof must identify the Shipment and physical delivering Courier and agree with the recognized Custody holder at proof time. Missing/conflicting lineage fails closed to PENDING/review.

Sequential reassignment, partial Batch reassignment, late/duplicate/conflicting facts, correction lineage and 18 semantic invariants are defined in the Session 02.58 contract.

**Important status distinction:** the semantic questions are closed by this contract, but runtime/source conformance, operation-level concurrency proof and cross-app contract reconciliation are NOT RUN / NOT COMPLETE. This is not Contract Freeze, Physical Design Freeze or Implementation Authorization. No schema, API, ORM, event payload or Migration is approved.

## Session 03.26 — Terminal and Hold Cross-Domain Reconciliation

See [Session 03.26](LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md).

The existing semantic conformance findings are not promoted to runtime/source conformance. Terminal physical outcomes (NO_HANDOVER, Pickup, Delivery, return receipt), operational Cause/FacilityHold, Finance earning hold and payout reservation remain distinct. The qualifying earning remains valid final Delivery Proof with matching final Courier and recognized Custody lineage; accrual is PENDING, not AVAILABLE. No automatic earning/financial effect follows from Cause/Hold, cancellation, failed delivery, return or Assignment/Mission closure. Proof IDs and statuses remain unchanged; F-01..F-03 and source/runtime/PostgreSQL evidence status are not reclassified by this session.
