# Session 04.09 — Orders/Stores Source-Contract Closure Pack

- Date: 2026-11-30
- Repository/branch: `reza-bagheri66/LOGISTICS` / `main`
- Scope: documentation-only closure pack for the exact source gaps recorded in Session 04.08.
- Status: **PREPARED — NOT SOURCE-ACCEPTED — NOT BINDING — NOT FROZEN**
- Authority: the central PinMarket owner coordinates and approves product policy across domains. Source facts, technical guarantees and evidence remain attributable to their authoritative domains.

## 1. Purpose and non-duplication boundary

This pack converts the confirmed Session 04.08 source gaps into a minimum set of approval clauses and evidence requests. It does not repeat the already approved delivery policy, create a second lifecycle, prescribe Product schema/API, or treat a missing field in the inspected snapshot as permission for Logistics to invent a substitute.

Canonical policy remains in `LOGISTICS_V1_CANONICAL_LOGICAL_CROSS_DOMAIN_CONTRACT_DRAFT.md`, especially §§2–4, 8, 10–13 and 19. Existing operation identity, UNKNOWN reconciliation, Pickup/Custody and return rules remain in their cited canonical artifacts. No new entity, status, event, operation ID, proof ID or global idempotency mechanism is introduced.

## 2. Minimum Orders source-acceptance clauses

The following clauses are the minimum logical source contract required from Orders. They restate authority already present in the canonical draft and identify source guarantees that still need confirmation.

| ID | Required clause | Evidence required to close |
|---|---|---|
| ORD-SC-01 | Orders remains the sole authority for Parent Order/VendorOrder commercial state, buyer/authorized recipient, destination, commercial cancellation/revocation and explicit fulfillment authorization. Logistics may consume these facts but cannot originate or override them. | Named source objects/fields or service boundaries; authoritative owner confirmation; examples for normal authorization and revocation. |
| ORD-SC-02 | Each Shipment must be traceable to exactly one Orders-authorized VendorOrder fulfillment generation. Authorization must be explicit, attributable and revision-aware; payment, UI readiness or Store preparation alone is not authorization. | Source representation of VendorOrder identity, generation/authorization identity and revision; confirmation of uniqueness and immutability guarantees. If not yet represented, record as a Product/Orders design gap rather than assuming a field. |
| ORD-SC-03 | A material change or revocation must be distinguishable from stale/replayed observations. Logistics must be able to reconcile the authoritative revision and determine whether an action is current. | Source revision semantics, ordering/acknowledgement guarantee, revocation visibility and recovery procedure for delayed/duplicate/out-of-order updates. |
| ORD-SC-04 | Commercial cancellation/revocation and physical return/stock disposition are separate. A shipped VendorOrder cancellation must not by itself imply physical receipt, inspection, stock restoration or Finance reversal. | Product/Orders remediation record, corrected implementation evidence and regression proof for shipped-to-cancelled and post-dispatch return paths. This remains a separate Product blocker; this pack does not modify Product code. |
| ORD-SC-05 | UNKNOWN outcomes for authorization, cancellation/revocation or other side-effecting Orders operations must be reconciled against the original operation identity before a new operation is attempted. | Existing operation-specific identity and acknowledgement contract mapping; timeout/retry and reconciliation behavior, including definitive negative and unresolved outcomes. |

**Orders acceptance record required:** accepted clause IDs, exceptions, source path/blob or contract reference, source revision semantics, evidence links, reviewer/owner capacity, decision timestamp and any effective boundary. A central owner policy approval alone does not prove that the source implementation currently satisfies the clause.

## 3. Minimum Stores source-acceptance clauses

| ID | Required clause | Evidence required to close |
|---|---|---|
| STR-SC-01 | Stores is authoritative for Store operating hours, manual open/closed state and the next valid opening calculation. Logistics consumes the current authoritative result and does not recreate or silently reinterpret Store hours. | Current source contract for weekly hours, manual closure precedence, timezone/calendar semantics and next-opening calculation; examples at overnight shifts and closed periods. |
| STR-SC-02 | Stores must provide an authoritative preparation/readiness estimate or explicit readiness fact suitable for Logistics planning. Logistics must not invent preparation duration. The owner must distinguish configured preparation lead-time from live readiness assertion. | Owner-approved semantic definition, source ownership, units/time basis, update authority, freshness/expiry and behavior when unknown or unavailable. The inspected Store model did not expose a preparation lead-time field. |
| STR-SC-03 | Date-specific closures/holidays/exceptions, if supported for V1, must have clear precedence against weekly hours and manual open/closed state. Until such source behavior is confirmed, Logistics must not infer exceptions from calendar assumptions. | Explicit decision whether date-specific exceptions are in V1; if yes, authoritative source, timezone, interval semantics, precedence, revision and expiry evidence. |
| STR-SC-04 | Store-introduced Couriers are not Store membership roles. Any Store introduction is only a referral/relationship fact; Courier identity, admission, verification, activation and Mission eligibility remain under PinMarket Identity/Logistics authority. | Identity/Courier source contract, relationship provenance and revocation behavior. No Store membership role may be treated as Courier qualification. |
| STR-SC-05 | Store delivery-fee pricing and Courier responsibility mode are distinct facts. Existing `delivery_mode=free/paid` must not be interpreted as Store-courier versus PinMarket-courier responsibility. | Store/Orders source representation or explicit declaration that responsibility choice is not yet persisted; owner and effective scope for any future representation. |
| STR-SC-06 | The selected delivery-responsibility choice and relevant Store operating/readiness facts must be attributable to the applicable VendorOrder fulfillment generation; later Store edits must not silently rewrite an already authorized fulfillment. | Snapshot/revision semantics, capture point, immutability and correction/supersession behavior. The inspected VendorOrder source did not expose the required responsibility/generation snapshot. |
| STR-SC-07 | Physical handover, return receipt and inspection remain separate Store attestations. Store receipt alone does not authorize Stock Owner disposition. | Existing handover/return source operations, actor authority, evidence, timestamps, duplicate handling and Stock Owner decision boundary. |

**Stores acceptance record required:** accepted clause IDs, exceptions, source path/blob or contract reference, source revision/freshness semantics, evidence links, reviewer/owner capacity, decision timestamp and any effective boundary. Where the source capability does not exist, record a bounded Product/Stores gap and owner, not a fictional acceptance.

## 4. Identity, Finance and external evidence intake

These are parallel evidence tracks and do not block preparation of the Orders/Stores clauses, but they remain release blockers where applicable.

### Identity / Courier admission
- Identify the authoritative PinMarket identity and Courier admission/activation source.
- Establish identity binding, Store-introduction provenance, verification status, vehicle qualification, revocation and freshness guarantees.
- Confirm recipient/delegate authority and the source of proof that a delivery code or equivalent is bound to the authorized recipient.
- Do not infer Courier eligibility from account existence or Store membership.

### Finance
- Confirm authoritative ownership of customer delivery charge, Store subsidy, Courier gross/net earning, platform commission, adjustment, refund, payout and settlement.
- Confirm which operational evidence Finance consumes and which independent financial decision it makes.
- Keep currency, tax, payable, invoice, ledger posting and settlement outside Logistics.
- Do not infer rates, formulas, rounding, tax treatment or provider behavior.

### External evidence
- Jurisdiction and applicable legal/vehicle/insurance/inspection requirements: **not selected or verified**.
- Identity/verification providers, payment/settlement providers, maps/routing, communications/contact relay: **not selected or verified**.
- Privacy/security, location processing, retention and deletion obligations: **not legally reviewed or verified**.
- Each item needs an authoritative source, jurisdiction/provider scope, retrieval date, evidence owner and applicability decision. Repository prose is not external evidence.

## 5. Cross-domain acceptance record — minimum fields

A future shared release record must contain, at minimum:
1. Stable contract/release ID and version (not the working label `DRAFT-0.1`).
2. Effective timestamp and timezone, plus prospective-only scope.
3. Exact accepted clause IDs and explicit exceptions per domain.
4. Product, Orders, Stores, Identity, Logistics and Finance acceptance in the relevant owner capacities.
5. Exact repository, branch, commit and blob references for each aligned artifact.
6. Source revision/acknowledgement guarantees and linked evidence references.
7. Compatibility treatment for historical and in-flight orders.
8. Approval reference and recorded decision timestamp.

No value is fabricated in this pack. The current effective version/date and shared approval reference remain **UNSET/PENDING**.

## 6. Workstream disposition

| Workstream | Disposition after Session 04.09 |
|---|---|
| Orders logical clauses | Prepared; authoritative source acceptance/evidence OPEN |
| Stores logical clauses | Prepared; authoritative source acceptance/evidence OPEN |
| Identity/Courier evidence | OPEN; can proceed in parallel |
| Finance boundary/evidence | OPEN; can proceed in parallel |
| External legal/provider/privacy evidence | OPEN; jurisdiction/provider applicability not established |
| Product post-dispatch stock correction | Separate Product/Orders blocker; NOT IMPLEMENTED / NOT PROVEN |
| Logistics technical operation/persistence/concurrency design | Deferred bounded work; existing logical artifacts reused |
| Shared cross-repository release | NO-GO until blockers, acceptance, version/effective boundary and exact alignment are closed |

## 7. Explicit non-claims and next step

This session changes documentation only. No Product code, schema, migration, database or data was changed. No test, CI, provider call, legal review, source-domain acceptance, runtime proof or external evidence verification was performed. No API, schema, field name, status, event, new entity or technical mechanism is approved.

**Current gates remain:** canonical contract DRAFT / NOT BINDING / NOT FROZEN; shared release NO-GO; Contract Freeze NOT APPROVED; Physical Design Freeze NOT APPROVED; Implementation Authorization NOT APPROVED; OP-01..OP-35 NOT EXECUTED.

**Next bounded step:** obtain/record actual Orders and Stores clause acceptance and source evidence where available, while preparing the Identity/Finance/external evidence register in parallel. Then design only the missing Logistics-owned technical mechanics, reusing existing canonical operation/lifecycle contracts.
