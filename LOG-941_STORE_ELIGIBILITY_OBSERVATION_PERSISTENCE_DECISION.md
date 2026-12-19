# LOG-941 — Store eligibility observation persistence decision

- Repository: `reza-7367/LOGISTICS`
- Target branch: `main`
- Design branch: `cloud/log-938-wpc-wpd-design-completion`
- Date: 2026-12-19
- Status: **OWNER-APPROVED — Logistics persistence decision only**
- Decision ID: **LOG-941-D1**
- Related decisions: PO-1 (LOG-939), D-8, D-14..D-18, AR-2
- Related design: LOG-930, LOG-931, LOG-938

## 1. Decision

The positive Store eligibility observation required by PO-1 must be persisted once per Mission Planning decision in the Logistics-owned `MissionPlanningRecord`.

It must **not** be duplicated across the per-Shipment `MissionPlanningEvidence` rows. Store eligibility is a decision-level fact about the one Store being considered for the Mission; Evidence remains Shipment-level and continues to carry Shipment identity and readiness observations.

This decision closes the Logistics evidence-design question left open by LOG-939. It does not specify or implement the Store-owned source contract, invent its positive enum value or basis vocabulary, or authorize any change in Stores.

## 2. Record-level observation shape

The physical design is to add the following fields to `MissionPlanningRecord`. Names are the approved design names; exact database lengths and the final source contract compatibility must be confirmed before Physical Design Freeze.

| Field | Intended meaning |
|---|---|
| `store_eligibility_evaluation` | Closed state: `NOT_EVALUATED` or `EVALUATED_POSITIVE`. |
| `store_eligibility_store_ref` | Canonical Store reference supplied to the Store eligibility read and to which this observation applies. This is separate from `store_ref` so a positive observation can remain attributable on a rejected record without weakening D-8. |
| `store_eligibility_result_code` | Exact stable code/value of the one positive result defined by the Store-owned contract; Logistics stores it opaquely and does not invent or reinterpret it. |
| `store_eligibility_basis_code` | Stable basis code returned by the Store-owned contract. It must be versioned/semantically stable and retain its historical meaning. |
| `store_eligibility_contract_version` | Contract version that defines the result and basis semantics. |
| `store_eligibility_observed_at` | Timestamp at which Logistics observed the positive result. It is not a source-side evaluation timestamp. |

The result, basis and contract-version fields are bounded scalar codes, not free text. Proposed maximum lengths are provisional until the external contract is specified; values must never be truncated. The exact positive result and basis values remain owned by the Store contract.

## 3. State and consistency rules

1. `NOT_EVALUATED` means the eligibility source was not called for this planning attempt. In this state, `store_eligibility_store_ref`, result code, basis code, contract version and observed-at timestamp are all NULL.
2. `EVALUATED_POSITIVE` means Logistics actually received the explicit positive result required by PO-1. All five observation fields are required and must describe the same canonical Store input.
3. A `CREATED` record must be `EVALUATED_POSITIVE`; successful Mission admission cannot exist without the positive Store eligibility predicate.
4. A `REJECTED_AMBIGUOUS` record may be either state:
   - If ambiguity occurs before the eligibility read, persist `NOT_EVALUATED` and NULL observation fields.
   - If the positive eligibility result was already observed and a later auditable ambiguity occurs (for example in readiness evaluation), preserve that positive observation on the rejected record.
5. D-8 remains unchanged: `MissionPlanningRecord.store_ref` is NULL for every `REJECTED_AMBIGUOUS` record in V1. The separate `store_eligibility_store_ref` records only which Store was the subject of the actual positive eligibility observation; it does not assert that the rejected planning attempt established a valid Store identity for the overall decision.
6. For `CREATED`, `store_eligibility_store_ref` must equal `store_ref`. For a rejected record, it is populated only when the canonical Store input to the positive eligibility read was established from trusted Logistics Shipment identity before the read.
7. Ordinary negative, unknown, missing, invalid, duplicate or out-of-scope eligibility results remain non-audited conflicts under PO-1; no Planning Record or Evidence is created for them. Source unavailability or an unclassified source failure aborts the complete WP-D outer transaction, writes no audit and maps to 503.
8. No observation is fabricated. The evaluation state reflects what the orchestration actually did, not what it assumes the source would have returned.

## 4. Transaction and evidence boundary

The observation is captured in memory when the Store-owned read returns the positive result. It is written with the `MissionPlanningRecord` during the existing J-MP audit-finalization phase in the outer transaction. It does not move the D-15 savepoint, A0/B lock order, replay phases, or any transaction boundary.

A later rollback of the admission savepoint does not erase the in-memory positive observation. If the dedicated ambiguity path is subsequently committed, the record preserves the observation. If the outer transaction fails or commit fails, neither the record nor the observation persists.

No copy of these Store-level fields is added to `MissionPlanningEvidence`.

## 5. Data minimization and contract requirements

- Persist only canonical Store reference, stable result/basis codes, contract version and Logistics observation time.
- Do not persist raw response payloads, arbitrary text, exception messages, customer data, Store internals or a derived explanation.
- The consumed Store contract must provide a typed explicit positive result and a stable basis code with defined, versioned semantics. If it cannot provide those, WP-D cannot treat the contract as satisfying this evidence design; do not synthesize a basis in Logistics.
- `observed_at` is Logistics' observation time. If a source-side evaluation time is ever required, it must be separately named and explicitly added by a later decision.

## 6. Decisions unchanged

This decision does not change PO-1's admission policy, LOG-929 readiness, D-1..D-18, O-01..O-12, U-1..U-9, AR-1..AR-3, D-8, the approved transaction/lock boundaries, or ownership of Store data. Store eligibility remains a point-in-time predicate independent of readiness and VendorOrder operational-state admission. Pickup/Handover controls remain required.

## 7. Implementation and authorization status

This is a documentation/design decision only. It authorizes no model, migration, service, source-port implementation, SQL, test, Django command, CI/workflow, deployment or runtime operation. WP-C implementation, Physical Design Freeze and WP-D implementation remain separately gated. The exact Store-owned source contract remains an external integration prerequisite; no work in Stores is authorized.
