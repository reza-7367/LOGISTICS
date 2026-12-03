# LOG-479 — Snapshot-to-Freight Revision-Pinning Structural Proof Matrix

**Status:** Proposed for architecture review; no persistence design, participant contract, or implementation authorization.  
**Session:** 02.03  
**Date:** 2026-11-27  
**Scope:** Coherent source selection, immutable shipment snapshot capture, exact revision pinning, and freight-calculation lineage.  
**Authority:** Supplements LOG-463, LOG-465, LOG-467, LOG-470, LOG-478 and LOG-471. It preserves all source case identifiers and does not replace their detailed oracles.

## 1. Purpose

LOG-479 isolates one high-risk structural seam: a shipment snapshot must represent one coherent, eligible set of source facts, and each freight calculation must remain bound to exactly one immutable snapshot and one applicable immutable freight-rule revision.

The matrix makes that seam reviewable across operation, concurrency, failure, correction and replay dimensions. It separates:
- source-fact eligibility from source selection;
- a coherent capture from a sequence of unrelated reads;
- a captured snapshot from later source changes;
- a freight calculation from the rule revision used to derive it;
- a retry of the same logical operation from a changed-payload conflict;
- a new successor fact from mutation of a historical fact.

This is a technology-neutral proof catalogue. It does not prescribe synchronous reads, locking, isolation, event sourcing, an outbox, a Saga, API shape, or a database mechanism.

## 2. Binding source semantics

1. LOG-463 remains authoritative for immutable fact identity, provenance, observation/recorded/effective time distinctions, correction, supersession and historical lineage.
2. LOG-467 remains authoritative for the Order → Inventory → Logistics fulfillment-to-shipment boundary and the still-open participant acknowledgement/success predicate.
3. LOG-465 remains authoritative for transaction/concurrency/failure proof obligations; no mechanism is selected.
4. LOG-470 remains authoritative for the expanded cross-domain behavioral catalogue CDP-001..038 and XFI-01..12.
5. LOG-478 remains authoritative for numeric quantity, unit conversion, measurement and freight arithmetic adversarial cases. LOG-479 does not redefine numeric policy.
6. A snapshot is immutable after capture. A freight calculation references one exact snapshot and one exact applicable FreightRuleRevision.
7. A source fact being present does not prove it is eligible, authoritative, current for the intended scope, or approved for use.
8. A payload hash or equal payload does not alone establish logical identity, authority or equivalence.
9. Historical snapshot/calculation facts are not silently rewritten when a source, policy or tariff changes.
10. Missing, ambiguous, contradictory, stale or ineligible inputs fail closed for sensitive capture/calculation unless a separately approved owner rule explicitly defines a safe alternative.

## 3. Verdict vocabulary

| Verdict | Meaning |
|---|---|
| NOT-RUN | Logical case specified; no execution evidence exists. |
| BLOCKED-CONTRACT | Exact behavior requires an unresolved Order, Inventory, Carrier or other participant clause/disposition. |
| BLOCKED-POLICY | Exact selection, eligibility or supersession behavior requires an unapproved Logistics policy. |
| BLOCKED-PLATFORM | Oracle depends on an unapproved persistence, transaction, clock or runtime baseline. |
| PASS | Executed against authorized design/implementation and exact oracle; authoritative facts, lineage and forbidden side effects inspected. |
| FAIL | Executed and a required invariant was violated. |
| INCONCLUSIVE | Execution did not establish the required oracle. |

No LOG-479 case is PASS. A thrown exception or a green unit test without authoritative-state and lineage inspection is not a PASS.

## 4. Structural proof catalogue

### 4.1 Source eligibility and selection

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| SFP-01 | Snapshot capture receives a source reference without exact source identity and revision | Reject incomplete reference; never resolve implicitly to “latest”. | NOT-RUN |
| SFP-02 | Source revision is rejected, withdrawn, superseded for this use, out of scope or provenance-invalid | Exclude it from eligible selection; preserve its historical record. | NOT-RUN |
| SFP-03 | Two source revisions are both apparently eligible but no deterministic owner-approved selection rule exists | Stop or request explicit disposition; no timestamp/PK/arrival-order tie-break. | BLOCKED-POLICY |
| SFP-04 | Required source fact is absent, partially acknowledged or has unknown status | Do not treat missing/unknown as accepted or zero; block the dependent capture. | BLOCKED-CONTRACT |
| SFP-05 | Source references span incompatible product, package, handling-unit, shipment or order-line scopes | Reject mixed scope; preserve the exact scope relationship required by the operation. | NOT-RUN |
| SFP-06 | A source claim is present but its authority or provenance cannot be verified | Do not elevate presence to authority; block use for sensitive capture. | BLOCKED-CONTRACT |
| SFP-07 | Source effective-time, observed-time and recorded-time ordering disagree | Preserve all time meanings; selection requires an explicit applicable temporal rule, not arrival order. | BLOCKED-POLICY |

### 4.2 Coherent snapshot capture

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| SFP-08 | Product profile changes between reading profile and package configuration | Capture one coherent, explicitly revision-pinned set or fail; never mix incompatible revisions. | BLOCKED-PLATFORM |
| SFP-09 | Package measurement is superseded while snapshot capture is in progress | Captured snapshot references one eligible observation revision according to an approved selection boundary, or capture fails. | BLOCKED-POLICY |
| SFP-10 | One of several required source reads fails after others succeeded | No partial/usable snapshot escapes; prior facts remain unchanged. | BLOCKED-PLATFORM |
| SFP-11 | Capture is retried after an unknown commit outcome | Same logical operation must converge according to a separately approved retry/identity contract; no duplicate logical shipment snapshot. | BLOCKED-CONTRACT |
| SFP-12 | Same operation identity is replayed with a changed source revision set or semantic payload | Detect conflict; never silently return or mutate the earlier snapshot as though inputs were identical. | BLOCKED-CONTRACT |
| SFP-13 | A snapshot contains references but omits a required source revision, policy revision or provenance edge | Snapshot is incomplete and ineligible for downstream freight calculation. | NOT-RUN |
| SFP-14 | Two concurrent captures target the same shipment/scope | Apply an explicit owner-approved multiplicity/successor rule; do not silently create competing current snapshots. | BLOCKED-POLICY |
| SFP-15 | Snapshot capture completes while an upstream amendment/cancellation is concurrently accepted | Resolve against the authoritative Order/Inventory acknowledgement and agreed cutoff; local request or stale view is insufficient. | BLOCKED-CONTRACT |

### 4.3 Immutability, correction and successor lineage

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| SFP-16 | Product profile, package config or measurement changes after snapshot capture | Existing snapshot remains byte/semantic stable; later source state cannot rewrite it. | NOT-RUN |
| SFP-17 | Captured source is later found invalid or withdrawn | Preserve snapshot and calculation history; create an authorized invalidation/successor disposition and assess downstream reliance. | BLOCKED-POLICY |
| SFP-18 | Repack or remeasurement requires a new operational snapshot | Create a new linked snapshot with explicit reason/predecessor and exact new source set; do not overwrite the old one. | NOT-RUN |
| SFP-19 | A correction is applied to an upstream fact after a freight calculation exists | Preserve prior calculation; any rerating/recalculation is a distinct successor with lineage and authorized reason. | BLOCKED-CONTRACT |
| SFP-20 | Privileged repair attempts to edit snapshot source references in place | Reject ordinary mutation; repair must use separately authorized, attributable successor/invalidation semantics. | BLOCKED-PLATFORM |

### 4.4 Freight rule pinning and calculation lineage

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| SFP-21 | Freight calculation receives a snapshot but no exact FreightRuleRevision | Block calculation; do not resolve a global/default/current tariff implicitly. | BLOCKED-CONTRACT |
| SFP-22 | FreightRuleRevision changes during calculation | Calculation uses one exact eligible revision throughout or fails; no mixed-rule result. | BLOCKED-PLATFORM |
| SFP-23 | Same snapshot is recalculated under a newly effective rule revision | Create a distinct calculation identity linked to the same snapshot and new exact rule revision; preserve prior result. | BLOCKED-CONTRACT |
| SFP-24 | Snapshot or rule revision is later superseded, withdrawn or invalidated | Historical calculation remains intact; current-use eligibility and any successor calculation are separately dispositioned. | BLOCKED-POLICY |
| SFP-25 | Calculation record references a snapshot from another shipment, handling unit or scope | Reject cross-scope reference; no calculation may borrow another shipment's snapshot. | NOT-RUN |
| SFP-26 | Calculation stores an output but loses the exact snapshot/rule/provenance references | Treat calculation as incomplete and unusable; output alone is not authoritative. | NOT-RUN |
| SFP-27 | Same calculation operation is retried with identical snapshot and rule revision after unknown commit | One logical calculation effect under the approved idempotency contract; inspect authoritative lineage for duplicates. | BLOCKED-CONTRACT |
| SFP-28 | Same calculation identity is replayed with a different snapshot or rule revision | Conflict or explicitly new operation; never silently reuse prior result. | BLOCKED-CONTRACT |

## 5. Required cross-case invariants

A future implementation and proof package must establish all applicable invariants:

1. **Exact reference:** every captured source is identified by exact logical identity and revision; no implicit “latest” resolution occurs at use time.
2. **Eligibility:** existence, authority, provenance, scope and lifecycle eligibility are independently evaluated.
3. **Coherence:** one snapshot represents a single approved source-revision set, not a torn mixture across changing sources.
4. **Completeness:** required source facts and provenance edges are present; unknown is not silently treated as accepted, zero or absent-by-default.
5. **Immutability:** capture freezes the snapshot's semantic content and source references; later source changes do not rewrite it.
6. **Correction lineage:** correction, withdrawal, invalidation and repack create governed successor/disposition records; historical facts remain inspectable.
7. **Rule pinning:** each freight calculation binds one exact snapshot and one exact applicable FreightRuleRevision.
8. **Determinism:** same approved semantic inputs and rule revision yield the same pre-quantization result; numeric arithmetic and rounding oracles remain governed by LOG-478 and the applicable closed policy.
9. **Scope isolation:** shipment, handling-unit, order-line and package references cannot be mixed across unrelated scopes.
10. **Retry safety:** unknown commit, duplicate request and changed-payload replay have distinct, explicit outcomes; exact keys, TTL and mechanisms remain open.
11. **Audit consistency:** state/disposition, source references and audit evidence cannot diverge on failure.
12. **No inferred authority:** local capture, timeout, delivery or a successful calculation does not establish Order, Inventory or Carrier acknowledgement.

## 6. Relationship to existing proof inventories

| Existing source | Related LOG-479 cases | Relationship |
|---|---|---|
| LOG-463 Immutable Fact Lifecycle & Provenance | SFP-01..07, 13, 16..20 | LOG-463 remains lifecycle/provenance authority; LOG-479 specializes shipment snapshot and freight lineage. |
| LOG-465 Transaction & Concurrency Proof Plan | SFP-08..15, 20, 22, 27..28 | Generic failure/concurrency obligations remain authoritative; LOG-479 supplies operation-specific oracles. |
| LOG-467 Fulfillment-to-Shipment | SFP-04..07, 11..15, 25 | Participant acknowledgements, cancellation/amendment and shipment scope remain owner/contract gated. |
| LOG-470 Cross-Domain Behavioral Proof Matrix | SFP-04..06, 11..12, 15, 19, 21, 23, 27..28 | Cross-domain outcomes overlap intentionally; source case IDs are not replaced. |
| LOG-478 Numeric Adversarial Proof Matrix | SFP-09, 13, 16, 21..24, 26 | LOG-478 owns numeric representation/arithmetic; LOG-479 owns coherent revision binding and lineage. |
| LOG-471 Canonical Proof Traceability Index | All SFP cases | Additive source inventory and crosswalk; no destructive consolidation. |

The cross-references indicate coverage relationships, not equivalence. All original proof cases remain in force.

## 7. Promotion and execution gates

A case may be promoted from logical specification to executable proof only after:
1. exact source identity, revision, scope and lifecycle eligibility are defined;
2. relevant Order/Inventory/Carrier owner clauses and authority are explicitly dispositioned;
3. deterministic selection, cutoff, invalidation and successor semantics are approved by the accountable owner;
4. the authoritative state oracle and forbidden side effects are defined;
5. the platform baseline and coherent-capture/transaction mechanism are separately selected and justified;
6. implementation authorization exists for the relevant scope;
7. failure injection, retry and concurrent-session evidence can be reproduced;
8. exact command, code revision, environment, results, skips/failures and artifacts are recorded;
9. independent review confirms the proof covers the exact revision and scope.

No case is executable merely because its logical oracle is written down.

## 8. Open dependencies

| Dependency | Cases blocked |
|---|---|
| Logistics owner disposition on eligible-source selection, multiple snapshots, invalidation and successor rules | SFP-03, 09, 14, 17, 18, 20, 24 |
| Order and Inventory authoritative amendment/cancellation and acknowledgement clauses | SFP-04, 11, 15, 19 |
| Carrier/service tariff authority, revision/effective selection and rerating contract | SFP-21, 23, 27, 28 |
| Approved transaction/persistence/runtime baseline and clock/temporal semantics | SFP-08, 10, 20, 22 |
| Approved identity/retry contract | SFP-11, 12, 27, 28 |
| Approved numeric field policies and arithmetic rules | Numeric oracle dependencies cross-reference LOG-478; no new numeric decision is made here. |

No participant owner was invented, contacted or treated as having approved a clause. No external evidence was added.

## 9. Session 02.03 disposition

- LOG-479 is **PROPOSED**, not Accepted.
- SFP-01..SFP-28 are logical structural proof specifications only; all are NOT-RUN or explicitly BLOCKED as marked.
- No owner disposition, external acknowledgement, operational evidence or carrier tariff was obtained.
- No selection cutoff, effective-time rule, snapshot multiplicity, idempotency key, retry policy, TTL, transaction, lock, isolation or persistence mechanism was selected.
- No numeric bound, precision/scale, rounding mode, tolerance or storage tuple was changed.
- No ORM model, migration, SQL/DDL, API, serializer, adapter or workflow was created.
- No executable tests or CI were run.
- Contract Freeze, implementation authorization and Physical Design Freeze remain **NOT APPROVED**.

## 10. Next gate

Continue with a narrowly scoped structural consistency review of the source documents and readiness classifications. Do not claim snapshot/freight behavior is closed or tested. External owner clauses and platform-gated cases remain blocked until their actual prerequisites are satisfied.
