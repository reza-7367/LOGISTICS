# Logistics V1 — Courier-to-Courier Custody Handoff Physical Design

**Tracking:** LOG-773  
**Date:** 2026-12-02  
**Status:** BOUNDED IMPLEMENTATION COMPLETED FOR CORE BILATERAL HANDOFF — OP-18 POLICY OWNER-APPROVED; MANUAL RECONCILIATION NOT IMPLEMENTED  
**Scope:** OP-15..OP-19; Logistics-owned transfer of one Shipment's recognized physical Custody between two Couriers.  
**Repository:** `reza-bagheri66/LOGISTICS` / `main`

## 1. Purpose and authority

This design translates the accepted semantic rules in `LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md` and the canonical OP-15..OP-19 scenarios into a bounded PostgreSQL/Django persistence and transaction proposal.

It does not change Orders or Stores ownership, commercial order state, Store stock, delivery proof, recipient/OTP, Courier finance, GPS/routing, notifications, or Support. It does not authorize Production activation or promote Contract Freeze / global Physical Design Freeze.

The controlling invariant is: **the prior recognized Courier remains the Shipment's Custody holder until an authenticated release by that exact holder and an independently authenticated receipt by the exact named receiving Courier have both been reconciled for the same handoff and Shipment.** Assignment, proximity, timeout, one-sided evidence, or an Operations request alone never transfers Custody.

## 2. Current source baseline and identified gap

Current Logistics source has an immutable Store-to-Courier root record, `ShipmentCustody`, with one row per Shipment, plus `PickupAttempt` and `CourierReceipt`. This correctly represents the initial Store-to-Courier Custody acquisition.

There is currently no Courier-to-Courier handoff model, assertion service, transfer-history chain, or focused OP-15..OP-19 test module. Reusing or overwriting the initial `ShipmentCustody` row would destroy provenance and is explicitly rejected.

## 3. Proposed persistence boundary

Keep the existing `ShipmentCustody` as the immutable root of the Shipment's Courier Custody lineage. Add three Logistics-owned records:

### 3.1 `CourierCustodyHandoff` — one proposed physical handoff attempt

Proposed immutable identity fields:
- stable UUID `reference`;
- Shipment FK with PROTECT;
- exact releasing and receiving Courier principal references;
- source `ShipmentCustody` or prior completed transfer reference;
- releasing Assignment and receiving Assignment references;
- creator/initiator actor and server-created timestamp;
- unique idempotency key.

Lifecycle state is narrowly limited to `PENDING`, `REVIEW_REQUIRED`, `COMPLETED`, and an Operations-authorized `CANCELLED` only if a future approved closure rule permits it. No automatic expiry or timeout transition is proposed. A one-sided handoff remains PENDING and the prior holder remains current. A conflicting assertion moves the attempt to REVIEW_REQUIRED; it does not change Custody.

A conditional unique constraint permits at most one unresolved handoff attempt per Shipment. A new attempt cannot be opened while an earlier attempt is PENDING or REVIEW_REQUIRED.

### 3.2 `CourierCustodyHandoffAssertion` — immutable actor assertion

Each assertion is append-only and binds:
- exact handoff UUID and Shipment;
- assertion kind: `RELEASE` or `RECEIPT`;
- authenticated actor/principal;
- claimed releasing and receiving Courier references;
- idempotency key and server-recorded time;
- canonical request digest and validation disposition.

The service never accepts an actor identity from the request body as authentication. A release assertion is accepted only from the currently recognized holder; a receipt assertion only from the exact named receiver. A mismatched Shipment/receiver or conflicting replay is preserved as a rejected/conflicting assertion where safe to do so, and the attempt is routed to review. The two assertions are separate records; neither overwrites the other.

### 3.3 `CourierCustodyTransfer` — immutable completed transfer event

A transfer row is created only after both assertions reconcile. It records:
- Shipment and completed handoff;
- monotonically increasing per-Shipment sequence;
- prior root Custody or prior completed transfer;
- from/to Courier principal references;
- releasing/receiving Assignment references;
- authoritative server completion time.

Constraints proposed:
- unique `(shipment, sequence)`;
- unique handoff per completed transfer;
- exactly one predecessor: initial `ShipmentCustody` for the first transfer, or the previous `CourierCustodyTransfer` thereafter;
- a predecessor can have at most one successor;
- all referenced evidence must belong to the same Shipment.

The current holder is derived from the latest completed transfer's `to_courier_principal_ref`; if no completed transfer exists, it is the initial `ShipmentCustody.courier_principal_ref`. No mutable overwrite of historical Custody is required.

## 4. Receiving Courier authority — OWNER APPROVED

**Approved fail-closed rule (2026-12-02):** the receiving Courier must already have an accepted, non-terminal Logistics `MissionAssignment` whose sealed manifest includes the exact Shipment, and the assignment's Courier principal must equal the named receiver. This gives Logistics a source-backed, in-repository Courier/Shipment relationship without inventing a Courier registry or treating an Accounts user as a Courier merely because the account is active.

The releasing Assignment is taken from the current Custody root/preceding transfer lineage. The receiver's Assignment is a coordination/next-leg fact only; it does not grant Custody before transfer completion.

If the owner wants handoff to a nominated Courier before that Courier has an accepted Assignment, a separate authoritative Courier admission/eligibility source and its contract are required. This design does not invent that source. The Product Owner approved this rule on 2026-12-02. The implementation below enforces it; no separate Courier registry/admission source is inferred.

## 5. Transaction and locking protocol

All state-changing services run in a short `transaction.atomic()` block against PostgreSQL:

1. Lock the Shipment row first; all handoff operations use the same lock order.
2. Lock/read the initial Custody root and completed transfer chain; derive the current holder from the latest committed transfer.
3. Lock the unresolved handoff attempt, if any.
4. For initiation, verify the authenticated initiator is the current holder, the receiver differs from the holder, the receiver Assignment is eligible under §4, and no unresolved attempt exists; then create one immutable attempt.
5. For each assertion, authenticate the actor independently, lock the Shipment and attempt, validate exact Shipment/receiver/holder bindings, and append the immutable assertion.
6. If both unique, matching assertions exist, revalidate that the prior transfer is still the latest predecessor; create exactly one `CourierCustodyTransfer` and mark the attempt COMPLETED in the same transaction.
7. If evidence conflicts or predecessor lineage changed, preserve evidence, mark REVIEW_REQUIRED, and leave the current holder unchanged.

The Shipment row lock serializes competing handoff creation/completion for that Shipment. Database uniqueness remains the final protection against duplicate sequence, duplicate handoff completion, duplicate predecessor successor, and duplicate idempotency key. No distributed transaction or external broker is introduced.

## 6. Scenario mapping

| Scenario | Required behavior |
|---|---|
| OP-15 | Matching authenticated release + receipt creates exactly one transfer; current holder becomes receiver. |
| OP-16 | One-sided assertion remains PENDING; prior holder remains current; timeout does not transfer Custody. |
| OP-17 | Wrong Shipment/receiver, conflicting assertion or stale predecessor is rejected/preserved for review; no last-write-wins. |
| OP-18 | Owner-approved policy: one-sided evidence never transfers Custody; prior holder remains canonical. Exceptional manual reconciliation requires authorized Operations, independent evidence and an audited reason; implementation remains gated on authority/evidence/audit design. |
| OP-19 | One handoff attempt per Shipment; only Shipments with both assertions transfer. Unconfirmed batch members remain with their prior holders. |

No batch-level Custody transfer record is proposed. Batch operations are orchestration only; every Shipment has an independent handoff, assertion pair, predecessor chain and result.

## 7. Focused test plan and current coverage

- authenticated current-holder release and named-receiver receipt complete exactly one transfer;
- release-only and receipt-only remain pending and preserve the prior holder;
- receipt-before-release is supported without premature transfer;
- duplicate same-content assertion is idempotent; same key with changed content is rejected;
- wrong actor, wrong receiver, wrong Shipment, self-handoff and non-member receiving Assignment fail closed;
- concurrent handoff attempts on one Shipment produce at most one unresolved attempt;
- concurrent completion/replay produces one transfer and one successor;
- a stale attempt cannot transfer after a newer predecessor or another valid transition exists;
- REVIEW_REQUIRED never changes the current holder;
- multi-Shipment partial handoff proves independent transfer outcomes (OP-19).

PostgreSQL independent-connection tests with deterministic barriers are required for the concurrency claims. SQLite or mocked locks are not acceptable evidence for those claims.

## 8. Explicitly deferred

- OP-18 manual Operations reconciliation path: policy approved 2026-12-02; authority/evidence/audit design, implementation and focused proof remain outstanding;
- offline proof acceptance, timeout/SLA, escalation and automatic expiry;
- condition/discrepancy capture pending owner policy;
- delivery proof, recipient grants/OTP and earning release;
- Courier registry/admission/vehicle qualification beyond the accepted Assignment source;
- public API, mobile UI, notifications, GPS/geofence or routing;
- systemd/worker/publisher activation.

## 9. Original implementation gate — satisfied for bounded LOG-773 scope

This section records the original pre-implementation gate. It has been satisfied for the bounded Logistics-owned handoff package: the Product Owner approved the accepted receiver-Assignment rule; the append-only lineage and database constraints were implemented; and the implementation was recorded under LOG-773. This does not grant global architecture freeze or production approval. Do not reopen the completed gate absent a concrete defect.


## 10. Implementation record — LOG-773 (2026-12-02)

The owner-approved receiver-authority rule is implemented in the Logistics source:

- `logistics/pickup/handoff_models.py`: append-only handoff, bilateral assertion and transfer-lineage records.
- `logistics/pickup/handoff_services.py`: authenticated initiator/assertion services; Shipment row lock; accepted non-terminal receiver Assignment; sealed-manifest membership; idempotent assertions; atomic completion only after both independent assertions.
- `logistics/migrations/0014_courier_custody_handoff.py`: persistence and database constraints.
- `logistics/tests/test_courier_custody_handoff.py`: focused service tests for bilateral completion, one-sided custody preservation, idempotency, exact receiver authorization and actor binding.

The initial `ShipmentCustody` row remains immutable. Each completed handoff creates a separate sequence-linked `CourierCustodyTransfer`; the next holder is derived from the latest transfer. A single unresolved handoff is permitted per Shipment. No timeout, GPS-only transfer or one-sided automatic override is implemented. OP-18 policy is now owner-approved: a manual Operations reconciliation is permitted only after independent evidence review and an audited reason; that exceptional path is not yet implemented or qualified.

**Verification status at LOG-773:** superseded by the later §11 evidence. See LOG-774/LOG-775 below for batch-per-Shipment proof status.


## 11. Mission-planning integration and CI verification

The first CI execution showed that the existing active-Mission duplicate guard prevented creation of the receiver's next-leg Mission while the current Courier still held Custody. The guard has been refined, without removing the duplicate protection:

- Existing active Assignments are treated as historical/valid for this Shipment only when their Assignment IDs are already present in the immutable Custody lineage.
- A current Custody holder may therefore coordinate one next-leg Mission for a receiving Courier.
- Acceptance checks for any already accepted Assignment outside that lineage and fails closed if one exists.
- After a transfer completes, the receiver Assignment joins the Custody lineage and can itself coordinate a subsequent next-leg Mission.

The first PostgreSQL CI run exposed `FOR UPDATE cannot be applied to the nullable side of an outer join`; the nullable predecessor join was removed from the locked query. Logistics Validation run #74 (`46927264572`) passed all 99 Logistics tests, Django checks and migration consistency checks on PostgreSQL 18/PostGIS. Independent-connection tests prove at-most-one unresolved handoff under competing initiation and exactly one transfer under concurrent RELEASE/RECEIPT. Orders Logistics Focused Validation run #148 (`46927264482`) also passed.

Run #75 (`46928994931`) then passed on LOG-774's code/test commit `a05696b3aae01ff9d1eeb08ed4f6b933b797b3e8`, including the partial-batch test. LOG-775 subsequently extended that test to complete the deferred Shipment independently after the first transfer. The LOG-775 code commit is `9add26ffce88b80a35cce6e1f7f2b60dcaf43be9`; its focused CI is pending and run #75 does not verify this later revision. Still required: focused PostgreSQL validation of LOG-775, broader stress/soak and complex multi-Shipment contention proof. OP-18 policy is owner-approved; its manual Operations reconciliation implementation remains unimplemented/unqualified pending authority/evidence/audit design.


## 12. Current evidence reconciliation — LOG-774 / LOG-775 (2026-12-02)

The initial proposal's statements in §§2, 7, 9 and 10 describe the pre-LOG-773 state and are superseded by the implementation record below.

- LOG-774: one two-Shipment test creates independent attempts, completes Shipment A, and leaves Shipment B with only a RELEASE assertion and its prior holder. GitHub Actions Logistics Validation run #75 (`46928994931`) passed on commit `a05696b3aae01ff9d1eeb08ed4f6b933b797b3e8`; Django configuration, migration consistency and Logistics tests succeeded.
- LOG-775: the same scenario now resumes Shipment B with the exact receiver's RECEIPT assertion and completes B's own sequence-1 transfer while preserving A's completed transfer. Code commit `9add26ffce88b80a35cce6e1f7f2b60dcaf43be9`. Focused CI for this exact revision remains pending; do not attribute run #75 to it.
- OP-19 remains OPEN pending LOG-775 CI and a decision on whether the canonical oracle requires an additional true cross-Shipment concurrent-contention test. Sequential independence/resumability is not proof of concurrent execution independence.
- OP-18 policy is OWNER-APPROVED. Manual Operations reconciliation is not implemented/qualified; until its authority source, independent evidence standard, immutable audit and separation-of-duties controls are tested, the system must fail closed and retain the prior recognized holder.
