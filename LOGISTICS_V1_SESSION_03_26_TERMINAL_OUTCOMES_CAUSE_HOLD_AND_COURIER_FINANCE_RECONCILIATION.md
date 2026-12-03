# Session 03.26 — Shipment Terminal Outcomes, Cause/Hold and Courier Finance Reconciliation

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `191b46ed6adb176301e1784acc2b2b57300fc0f4` (Session 03.25)
- Type: documentation-only cross-contract reconciliation
- Reviewed: Session 03.25 lifecycle model; Pickup/Cancellation/Custody; Return/Stock Disposition; Cause/Hold lifecycle, scope, authority, exception/recovery and correction lineage; Courier Earning Policy, Calculation Framework, Ledger, Finance Semantic Crosswalk, Assignment/Custody/Earning Conformance, Withdrawal/Payout.
- Exclusions: no new proof identifiers, policy values, API/event/schema, ORM, FK, index, constraint, SQL/DDL, Migration, implementation, executable test, CI, PostgreSQL, provider or runtime operation.

## 1. Outcome

No normative contradiction was found between the current V1 contracts when their distinct ownership and scope rules are applied. The actual risk was semantic conflation across three different kinds of "hold" and multiple meanings of "complete":

1. **Operational Cause / FacilityHold:** safety/operational restriction associated with a CustodyUnit and applicable Cause scope. H-A remains one active aggregate FacilityHold per CustodyUnit; the exact movement/scope policy is still OPEN.
2. **Courier earning hold:** financial control on a specific earning amount/entry, which blocks release or moves AVAILABLE to HELD under the Courier Finance rules.
3. **Withdrawal/payout reservation or UNKNOWN:** control of a specific withdrawal amount and payment attempt. UNKNOWN after possible submission remains RESERVED pending reconciliation.

These are not interchangeable, do not share an implied identity, and do not automatically create/release one another.

Session 03.26 therefore records a cross-contract precedence clarification, not a new operational or financial policy.

## 2. Three distinct hold/control domains

| Control | Scope / owner | What it may restrict | What it cannot establish |
|---|---|---|---|
| Cause | Exact CustodyUnit and immutable assertion/decision lineage; Facility is contextual/applicability scope | A qualified, authorized Cause may contribute to an aggregate operational restriction under an approved policy | Cause assertion alone is not qualified truth, disposition, Hold release, safe movement or earning deduction |
| FacilityHold | Aggregate Hold anchored to CustodyUnit under H-A; Logistics | Applicable physical movement/handling actions only as defined by still-open Cause/scope/movement policy | It is not a Courier Finance hold, does not identify a Shipment by itself, and does not freeze all Courier earnings or payout |
| Earning review/hold | Exact earning/amount and Courier Finance ledger; Logistics Courier Finance | Blocks PENDING→AVAILABLE, or moves disputed AVAILABLE amount to HELD | It does not stop a Courier, transfer Custody, cancel a Shipment, or prove misconduct |
| Withdrawal reservation | Exact withdrawal and reserved amount; Courier Finance | Keeps funds RESERVED while payout outcome is unresolved | It is not an operational FacilityHold and is not PAID |
| Payout UNKNOWN | Original payout attempt/operation identity; payout rail evidence reconciled by Finance | Prevents unsafe retry, duplicate payout or release of the reserved amount | It does not prove success or failure and does not change Shipment/Custody |

**Binding non-propagation:** Cause/FacilityHold must not automatically create an earning hold, deduction, reversal or payout freeze. A Courier earning dispute must not automatically create a Cause, FacilityHold or movement restriction. A payout UNKNOWN must not affect physical Shipment/Custody. Cross-domain effect requires a separately owned, scoped, authorized decision with evidence and its own identity.

## 3. Shipment terminal outcomes are not one universal terminal state

The following are distinct per-Shipment operational outcomes or milestones. Their precise storage vocabulary remains unselected.

| Outcome / milestone | Preconditions and meaning | What it does not mean |
|---|---|---|
| Dispatch closed before Pickup | Orders-authorized cancellation/closure intent; Logistics reconciles all pickup races and closes unstarted dispatch work | No physical return, no delivery, no earning, no automatic stock effect |
| NO_HANDOVER | Positive terminal Logistics adjudication for exact Shipment/Pickup attempt and barrier revision, after all potentially accepted pickup operations are reconciled and no handover remains uncertain | Not absence of events, timeout, silence, cancellation intent or a Store stock command |
| Pickup / Courier Custody recognized | All three matching Courier arrival, authorized Store handover and assigned Courier receipt facts reconcile | Not delivery or primary earning |
| Delivery failed / review | Exact Shipment attempt has attributable failed outcome; recognized Custody remains unchanged unless separately transferred | Not cancellation, return, NO_HANDOVER, stock release or automatic earning |
| Delivered | Valid Shipment-scoped recipient proof and physical handoff by recognized current holder, with no unresolved contradictory Custody/terminal evidence | Not commercial Order completion, refund settlement, Store stock effect or immediate earning availability |
| Return authorized / in transit | Orders-authorized return instruction and Logistics return execution; current holder lineage preserved | Not Store receipt, inspection, stock restoration or refund |
| Store physically received | Authorized Store actor confirms exact Shipment/return receipt and received scope | Not inspection, sellability, stock posting, Hold release or commercial refund |
| Inspection / stock disposition pending | Stores owns inspection; Stores/Product owns stock effect | Not a Logistics return transport task or earning reversal |
| Exceptional closure / review | Explicit attributable disposition of bounded operational work while preserving unresolved facts and holder history | Not permission to invent missing physical evidence, erase UNKNOWN, release Hold or mark sibling Shipments complete |

A parent Order may remain commercially open after one Shipment is operationally delivered or returned. Conversely, Orders may record a commercial cancellation/refund while physical return and Store receipt remain unresolved. Logistics must preserve both truths without fabricating a single combined terminal status.

## 4. Cancellation / return / earning crosswalk

| Scenario | Logistics / Custody result | Courier Finance result | Other owner boundary |
|---|---|---|---|
| Cancellation before Shipment creation | No Shipment exists | No earning | Orders/stock owner handles its own commercial/reservation policy |
| Shipment created, no Assignment | Close dispatch after source and race reconciliation | No primary earning | No Logistics stock mutation |
| Assignment accepted, no Pickup | Close Assignment/Mission only after outstanding command reconciliation | No primary earning; no automatic attempt fee | Any attempt compensation needs separate approved policy |
| Pickup operation UNKNOWN | Preserve last recognized Custody; no NO_HANDOVER inference/reassignment-as-if-unpicked | No earning from pickup; any disputed financial item remains separately reviewed | Reconcile original Pickup operation identity |
| Pickup complete, cancellation/return requested | Courier remains recognized holder until proven transfer/Store receipt | No automatic primary earning; return/attempt compensation only under separate policy | Orders authorizes commercial instruction; Logistics owns return transport; Stores receipt/inspection; Stores/Product stock effect |
| Delivery failed, Courier retains Shipment | Failure attempt recorded; Custody remains Courier | No primary earning by default; no automatic deduction; attempt fee requires separate policy | Orders controls cancellation/retry instruction |
| Delivered with valid proof and Custody lineage | Shipment operationally delivered | Qualifying earning may accrue PENDING after attribution, policy pin and calculation validation | PENDING is not AVAILABLE; risk/review/hold checks remain |
| Delivered, then commercial cancellation/refund | Preserve delivery and Custody history; no reverse Custody | Do not delete/overwrite earning; reversal/adjustment only under separately authorized, evidenced Finance decision | Orders owns refund; Logistics delivery fact remains |
| Return received by Store | Logistics physical return may close for confirmed scope; Store becomes recognized holder only after valid receipt/transfer proof | No automatic earning reversal or Courier deduction | Inspection and stock disposition remain Stores/Product-owned |
| Cause/FacilityHold appears during work | Restrict only actions actually covered by qualified Cause, scope and approved movement policy; unresolved policy fails closed for protected action | No automatic earning hold or deduction | Cause qualification, applicability and release are separate from physical Custody |
| Cause/FacilityHold resolved/released | Only exact Cause/Hold lifecycle changes under its own authority; movement eligibility re-evaluated | No automatic release of earning review/hold | Finance hold release has its own authority and ledger action |
| Earning proof disputed | Shipment physical state changes only if an independently authorized Logistics adjudication establishes correction/revocation | Hold only affected earning amount; no deduction until final authorized decision | Preserve original proof and append correction lineage |
| Payout UNKNOWN after submit | No Shipment/Custody effect | Exact withdrawal remains RESERVED until authoritative payout reconciliation | No blind retry or release |

## 5. Cause / FacilityHold interaction with Shipment and Custody

The Cause/Hold contracts establish:
- Cause assertion, qualification, disposition, scope transition and correction are separate facts.
- H-A remains one aggregate active FacilityHold per CustodyUnit; multiple Causes may contribute.
- Cause resolution or scope change does not automatically release aggregate Hold.
- Hold release eligibility is not a release event; release requires a separate authorized operation and current aggregate revalidation.
- Facility identity, GPS, arrival, dispatch, recovery-case closure and return arrival do not establish Cause disposition, Hold release or Custody transfer.
- The Facility-local versus unit-wide scope policy, movement compatibility, destination safety and emergency exception remain OPEN (LOG-557 and related gates).

Therefore, this session does not assert a universal Shipment↔CustodyUnit↔FacilityHold mapping or infer that every active FacilityHold blocks every Shipment action. A protected movement must be evaluated against the exact CustodyUnit, applicable Cause scope, authorized movement policy and destination evidence. Where the required policy/evidence is absent, do not proceed with the protected movement; preserve the last recognized Custody and enter the existing review path.

A FacilityHold is not itself a physical holder and cannot move goods to a safe location. Conversely, a valid physical handoff does not resolve a Cause or release a Hold.

## 6. Courier earning and final-Courier attribution boundaries

The current Courier Finance baseline remains:
1. Qualifying event is valid final delivery proof for the exact Shipment, with complete Custody lineage and proof-to-holder agreement.
2. The earning policy revision is pinned per Shipment at its first valid accepted Assignment; reassignment does not repin it.
3. Default primary earning attribution is to the Courier with valid final-delivery proof and recognized Custody immediately before delivery.
4. Earlier Couriers receive no automatic share; split requires a separately approved, versioned allocation policy.
5. Valid proof creates an earning snapshot/posting in PENDING, not AVAILABLE.
6. Release to AVAILABLE requires policy/calculation/provenance/risk eligibility and no active hold on that earning.
7. A disputed earning hold is amount-scoped. It is not a deduction or finding of fault.
8. Correction uses append-only proof adjudication plus separately referenced reversal/adjustment; never overwrite/delete.
9. Failed delivery, pickup, cancellation, return, Store receipt or Mission/Assignment closure does not automatically create primary earning or attempt/return compensation.
10. Payout has separate withdrawal identity and state; UNKNOWN after possible submit remains RESERVED until reconciliation.

A Cause/Hold can affect earning only indirectly if an authorized, attributable adjudication changes the validity of the qualifying proof/Custody lineage or a separate Finance review decision places a specific earning on hold. The mere existence, correction or release of a Cause/FacilityHold is not such an adjudication.

## 7. Terminality, late evidence and correction precedence

- Terminal means terminal only for the exact dimension and owner that declared it. Mission closure is not Shipment delivery; Shipment delivery is not Order completion; Store receipt is not stock disposition; earning PENDING is not payout.
- A terminal physical outcome cannot be reopened by late replay. New contradictory evidence enters reconciliation and, if warranted, an attributable superseding adjudication.
- A correction/revocation preserves original assertion, proof, source revision, actor, operation identity and contradictory evidence.
- A compensating action is a new separately authorized operation; it does not rewrite history or prove the original action never occurred.
- UNKNOWN on a potentially accepted physical operation preserves last recognized Custody and blocks unsafe reassignment, NO_HANDOVER, delivery, Store receipt or stock effect until original operation identity is reconciled.
- UNKNOWN on earning/ledger posting or payout is resolved within the Finance operation identity and does not change physical Shipment/Custody.
- No single recovery-case closure, audit repair, Cause resolution, Hold release or Order refund substitutes for the other owners' terminal facts.

## 8. Existing proof crosswalk — no new IDs

| Concern | Existing anchors | Session 03.26 interpretation |
|---|---|---|
| Cancellation cutoff and pickup race / NO_HANDOVER | ORDER_CANCELLATION_AMENDMENT_CUTOFF_PROOF_SPECIFICATION; Pickup/Cancellation contract; OP-06..09/25..26/34 | Existing positive terminal barrier remains; LOG-482/C-02 and owner source evidence remain open |
| Return authorization, Store receipt, inspection and stock | Return/Stock Disposition contract; P0-03/P0-06; OP-25..29/34 | Whole-Shipment return remains conservative V1 baseline; partial receipt is discrepancy/review |
| Cause/Hold qualification, scope, release and recovery | CDL; CEB; SFA; FH-C/FH-F; H-A; LOG-557/LOG-579/LOG-585 | Operational Hold is CustodyUnit-anchored; movement policy and scope remain open |
| Custody continuity, correction and terminal physical outcomes | MAC-01..40; Session 03.16; OP-06..09/25..29/34 | Preserve last recognized holder; original UNKNOWN operation remains controlling |
| Qualifying earning and final Courier attribution | Earning Policy; Finance Crosswalk CF-XW-01..14; LOG-528 | Valid delivery proof + Custody lineage; per-Shipment final-Courier rule remains |
| Earning hold/release/reversal | Courier Ledger; Finance Crosswalk §§6–8 | Amount-scoped financial control; separate from FacilityHold and deduction |
| Withdrawal / payout | Withdrawal/Payout Control and Lifecycle; Finance Crosswalk §9 | UNKNOWN remains RESERVED; independent payout identity |
| Assignment/Custody/earning proof conformance | LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE; MAC-01..40; PG-X01..08 | Semantic rules do not imply source/runtime conformance |

No proof, test, gate, owner request or dispatch identifier is added, renamed, executed, closed or promoted.

## 9. Remaining open decisions / evidence

- LOG-482 / C-02: Orders cancellation cutoff, effective disposition and source acknowledgement.
- LOG-557: Cause scope transition, Facility-local/unit-wide applicability, movement compatibility and destination receipt.
- Cause/Hold authority and current aggregate revalidation; H-A physical concurrency enforcement.
- Orders/Stores/Product owner-approved return granularity, Store receiving authority, inspection and stock acknowledgement.
- Exact terminal/exception disposition taxonomy and exceptional closure policy.
- Courier earning rates, attempt/return compensation, release timing, hold authority, dispute SLA, multi-Courier allocation and deductions.
- Assignment/Custody/Delivery Proof source conformance and PostgreSQL/provider proof.
- Audit/security/retention and correction authority.
- All API/event vocabulary, physical data model, locking, constraints and migration decisions.

These are not silently resolved by this session.

## 10. Decision and gate disposition

**LOG-596 — Cross-domain terminal outcome and hold non-propagation precedence.**

Accepted semantic clarification:
- operational Cause/FacilityHold, Courier earning hold and payout reservation/UNKNOWN are separate controls with separate identities, authorities and scopes;
- no automatic cross-propagation among them;
- Shipment operational outcomes, Store receipt/inspection/stock, Orders commercial disposition and Courier Finance postings remain distinct;
- existing terminal proof, Custody, earning and payout rules remain unchanged.

Status: documentation/precedence only. No new business policy, owner approval, runtime proof or implementation authorization.

All prior package/gate states remain unchanged: P0-03 SOURCE CHANGE REQUIRED; P0-04/P0-05 OPEN_EXTERNAL/BLOCKED; G3/G4 NO-GO; G5 PARTIAL; G8/G10/G12 NO-GO; G11 NOT RUN; H4-PREPARE documentation-only; H4-EXECUTE NO-GO; H5/H6/H7 NOT APPROVED. OP-01..34, MAC/FAC/FH/CDL/CEB/SFA/ASR/PG and EXT proof families remain NOT EXECUTED / NOT RUN as previously recorded.

No owner/source/provider was contacted; no external evidence was received. No code, API, schema, ORM, FK, index, constraint, SQL/DDL, Migration, test, CI, PostgreSQL or runtime operation was created/executed.

## 11. Next bounded step

Do not draft another generic terminal state machine. Next, perform a **source-evidence closure readiness audit** for the exact blockers listed in §9: separate owner decisions/evidence still missing from internal semantic proof that can be completed without owners. Reuse existing identifiers only; do not promote gates or infer approvals.
