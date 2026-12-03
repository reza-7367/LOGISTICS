# Session 03.21 — Requirement-to-Proof Traceability Audit

- Date: 2026-11-30
- Repository: `reza-bagheri66/LOGISTICS`, branch `main`
- Baseline: `78785d9c5716de0080de12e64c98e1f978ae6bf2` (Session 03.20)
- Type: documentation-only traceability audit and cross-reference correction
- Canonical registers: P0 Test Case Register, Operational Proof Matrix, Source-Evidence Closure Plan, H4 PostgreSQL proof readiness, Cross-Domain Behavioral Proof Matrix
- Exclusions: no test implementation/execution, source owner contact, provider/sandbox inspection, PostgreSQL execution, API/schema/physical design or gate promotion.

## 1. Executive conclusion

The repository contains adequate logical proof inventories and per-case evidence-artifact descriptions for the six P0 packages. However, the traceability chain was not consistently explicit. In particular, three different identifier families were being referenced as though they were interchangeable:

1. `P01-Txx..P06-Txx`: package-specific proposed test cases in the canonical P0 Test Case Register.
2. `OP-01..OP-34`: cross-domain operational scenarios/invariants in the Operational Proof Matrix.
3. `CDP-001..CDP-038`, `XFI-01..XFI-12`, H4 PostgreSQL families, and `EXT-X01..03`: broader behavioral, failure-injection, database and external-evidence anchors.

They are different layers, not one shared test-number sequence. A P0 case is not proven merely because a similarly numbered OP case exists. A logical CDP/XFI or H4 family is not evidence of execution. A named external evidence family is not a provider acknowledgement.

A concrete cross-reference error was found and corrected: Source-Evidence Closure Plan P0-01 previously pointed to OP-01..03 as its readiness runtime evidence. In the canonical Operational Proof Matrix, OP-01..04 are Order eligibility/Shipment generation scenarios; OP-05 is Store-hours/preparation snapshot and OP-06 is readiness without completed Pickup. P0-01's direct operational anchors are therefore OP-05..06, supplemented by its own P01-T01..T06 cases. OP-01..04 belong to P0-02 generation/eligibility. This is a documentation mapping correction, not a change to policy or test status.

## 2. Identifier and evidence-layer contract

| Layer | Canonical identity | What it establishes | What it does not establish |
|---|---|---|---|
| P0 package case | P01-T01..P06-T06 | Concrete proposed test setup/action/oracle/artifact/owner dependency | Execution, pass, owner approval or source conformance |
| Operational behavior | OP-01..OP-34 | Logical operational scenario and forbidden outcome | One-to-one mapping to a P0 test or proof of execution |
| Cross-domain behavior | CDP-001..038 | Broader cross-domain interleaving and minimum oracle | Current Logistics V1 owner approval or execution |
| Failure injection | XFI-01..12 | Interruption point and recovery obligation | A successful recovery run |
| PostgreSQL first-wave family | H-A-01..05, FAC-01..02, GEN-01..02, CAN-01..03, AUD-01..02 | Database/concurrency proof family and its required oracle | A completed test or selected physical implementation |
| PostgreSQL status shorthand | PG-X01..X08 | Existing aggregate status references used by current gate summaries | A uniquely identified case-to-family mapping; do not infer one |
| External proof family | EXT-X01..03 | External owner/provider evidence lane referenced by existing gate summaries | Named provider, sandbox, owner response or executed proof |
| Evidence package | Source/owner/runtime/review artifact with provenance | A specific claim, source revision, authority and observed outcome, as applicable | Authority merely from a hash, source author, mock or green local test |

## 3. Corrected P0 requirement-to-proof crosswalk

| P0 package | Package-specific proposed cases | Operational scenarios | Additional logical/failure anchors | Named PostgreSQL / external anchors | Principal fact owners |
|---|---|---|---|---|---|
| P0-01 Store operating commitment/readiness | P01-T01..T06 | OP-05..06 | CDP-015 where coherent snapshot-vs-amendment race is applicable; other schedule/DST behavior is directly specified by P01 cases | P01-T05/T06 require approved PostgreSQL environment/race evidence; no specific PG-X mapping assigned | Stores: schedule/config; Orders: VendorOrder-time commitment; Logistics: consumption/dispatch eligibility |
| P0-02 VendorOrder eligibility/generation/Shipment | P02-T01..T06 | OP-01..04, OP-34 | CDP-001..004, CDP-013, CDP-025..028; XFI-01..03 and XFI-06 as applicable | GEN-01/GEN-02; PG-X01..08 aggregate status only, no per-case mapping; no EXT family unless a separate provider is actually in scope | Orders: eligibility/generation; Logistics: Shipment |
| P0-03 cancellation/Pickup/stock safety | P03-T01..T06 | OP-06..09, OP-25..29, OP-34 | CDP-005, CDP-021..028; XFI-01..03, XFI-08, XFI-10, XFI-12 as applicable | CAN-01..03; PG-X01..08 aggregate status only; Stores/Product external owner evidence remains required | Orders: cancellation; Logistics: Pickup/Custody; Stores/Product: reservation/stock effect; Stores: actor authority |
| P0-04 recipient identity/Shipment-scoped OTP | P04-T01..T06 | OP-20..24 and OTP-related OP-34 | CDP-036 where authority revocation/expiry races apply; XFI-01..03/XFI-12 as applicable | AUD-01 where database-backed authority race is in scope; EXT-X01 identity/OTP lane | Orders: recipient snapshot; Identity: principal/verified-phone/OTP; Logistics: scoped access/delivery proof |
| P0-05 Notification ownership/delivery | P05-T01..T06 | OP-30 and notification path of OP-34 | CDP-026..028 and XFI-01..03/XFI-12 as applicable | EXT-X02 Notification/provider lane; no specific PostgreSQL family assigned | Logistics: semantic business event/audience; Notification: channel/provider/receipt |
| P0-06 return receipt/inspection/stock disposition | P06-T01..T06 | OP-25..29, OP-34 | CDP-021..028 and XFI-08/XFI-10/XFI-12 as applicable | CAN-03 where stock-owner duplicate/timeout behavior is under PostgreSQL proof; EXT-X03 only if a Carrier assertion/provider is part of the actual return path | Orders: refund/cancellation; Logistics: return transport/Custody; Stores: receiving/inspection; Stores/Product: disposition/stock |

### 3.1 Explicit correction to P0-01 / P0-02 references

- P0-01 must not use OP-01..03 as its direct Store-readiness runtime anchor. Those are Order eligibility/Shipment-generation cases in the Operational Proof Matrix.
- P0-01 direct OP anchors are OP-05 (pinned Store preparation/opening snapshot) and OP-06 (readiness does not itself transfer Custody or establish Pickup).
- P0-01's actual proposed schedule, timezone, DST, manual closure, snapshot and transaction-race tests remain P01-T01..T06.
- P0-02 uses OP-01..04 and OP-34, with its concrete proposed test cases P02-T01..T06.
- The P0-02 source plan's previous OP-01..05 range was too broad because OP-05 is the Store schedule snapshot case, not a Shipment-generation case. It is removed from the direct P0-02 OP mapping.
- This correction does not change any OP or P0 test identifier, expected behavior, policy decision or execution state.

## 4. Case-level artifact and owner accountability

The P0 Test Case Register already defines the per-case evidence artifact. The table below summarizes the evidence families without replacing the canonical per-case rows.

| P0 cases | Minimum observable artifact family | Fact owner(s) required to interpret/approve the artifact | Current artifact state |
|---|---|---|---|
| P01-T01..T04 | Decision table, schedule/timezone trace, TZ database/version trace, state/decision trace | Stores; Orders for order-time commitment | Not generated; cases proposed/not implemented |
| P01-T05..T06 | Snapshot/source-revision trace; SQL/transaction trace for competing changes | Stores + Orders; approved PostgreSQL reviewer | Not generated; environment-dependent |
| P02-T01..T06 | Command/event identity trace; unique/transaction trace; conflict/audit artifact; source-to-Shipment mapping; generation history; request/receipt/reconciliation trace | Orders + Logistics; PostgreSQL reviewer where applicable | Not generated; owner/environment dependent |
| P03-T01..T06 | Stock ledger/status/audit; Custody + stock trace; return/Custody trace; receipt + stock ledger; stock-owner acknowledgement/idempotency trace; actor/transaction audit | Orders, Stores, Stores/Product, Logistics | Not generated; owner/environment dependent |
| P04-T01..T06 | Claim/challenge audit; challenge state; scope/purpose binding; authorization audit; rate-limit/security trace; provider request/receipt trace | Identity owner, Orders for recipient scope, Logistics for access decision, security reviewer, Notification/provider only for send path | Not generated; external-owner/sandbox dependent |
| P05-T01..T06 | Semantic event/outbox/provider trace; provider timeline; receipt fixtures/state trace; failure-injection trace; redaction/security evidence; template revision/hash trace | Logistics for semantic event; Notification owner/provider for delivery; security/privacy reviewer | Not generated; external-owner/sandbox dependent |
| P06-T01..T06 | Custody event trace; Store receipt/audit; inspection trace; inspection/disposition evidence; stock acknowledgement trace; rejection/audit evidence for unsupported partial return | Logistics, Stores, Stores/Product, Orders | Not generated; owner/environment dependent |

An evidence artifact is admissible only when its claim, exact scope, source revision, issuer/actor authority, capture point, environment and reviewer are recorded as relevant. A screenshot or hash without attributable source and authority is not sufficient. A source-code excerpt proves what the inspected source contains, not that an accountable domain owner approved it. A mock proves only the tested mock behavior, not an external provider contract.

## 5. PostgreSQL and external evidence reconciliation

### 5.1 PostgreSQL

The H4 PostgreSQL readiness catalogue contains named first-wave families:
- H-A-01..05: FacilityHold/cause/release/custody race and crash behavior.
- FAC-01..02: Facility identity/cardinality and key/index/catalog reconciliation.
- GEN-01..02: concurrent identical generation and conflicting immutable facts.
- CAN-01..03: cancellation/Pickup arbitration, UNKNOWN, and stock-owner duplicate/acknowledgement.
- AUD-01..02: authority revocation/delegation race and audit-persistence failure.

For this P0 crosswalk, GEN-01/02 directly support P0-02; CAN-01..03 directly support P0-03, with CAN-03 also relevant to P0-06 stock acknowledgement. AUD-01 may support P0-04 authority-revocation race only if the final approved Identity/authorization implementation places that proof within the Logistics PostgreSQL target. H-A and FAC families are not substitutes for P0 package cases; they belong to Facility/Hold/physical-design proof.

The labels PG-X01..X08 remain referenced by gate summaries as an aggregate execution status. The reviewed canonical H4 catalogue does not provide a verified one-to-one mapping from each PG-X label to each named family above. Therefore this session does not invent or backfill such a mapping. The named family IDs and PG-X shorthand must remain distinct until the canonical proof owner publishes an explicit mapping.

P01-T05/T06, P02-T02/T06, P03 concurrency/timeout cases and P06-T05 require PostgreSQL evidence where their stated race/transaction oracle applies. That requirement does not imply a selected schema, constraint, isolation level, lock strategy or completed run.

### 5.2 External evidence

- EXT-X01: Identity/OTP owner, source, challenge contract and approved sandbox evidence.
- EXT-X02: Notification owner/provider, receipt semantics, idempotency/retry/UNKNOWN contract and approved sandbox evidence.
- EXT-X03: Carrier owner/service identity, callback authenticity and approved contract/sandbox evidence.

These are evidence lanes, not concrete providers or test IDs. P0-04 and P0-05 depend on EXT-X01/02 respectively. EXT-X03 applies only when a Carrier operation/assertion is actually in the tested scope; it must not be added as a blanket P0-06 dependency without an approved Carrier return contract. All EXT-X01..03 remain NOT RUN.

## 6. Cross-domain behavioral matrix applicability limits

CDP/XFI are broader logical inventories. Their original matrix includes historical Inventory participant terminology. Current V1 Logistics source-baseline applicability is governed by the Source-Evidence Closure Plan and Session 02.75: Stores Product is the current stock baseline, and a separate Inventory Django app is not a direct Logistics V1 participant. Therefore:
- CDP-005..012/021..024 may inform cancellation/reservation/release invariants only after translating the fact owner to current Stores/Product; they do not reinstate Inventory as a direct participant.
- CDP-013/015 and CDP-025..028 can support Shipment lineage, coherent snapshots, stale acknowledgement and reconciliation reasoning.
- CDP-036 supports scoped authority/revocation proof.
- Other CDP cases outside the P0 operation scope remain broader/historical obligations, not automatic P0 blockers.
- XFI cases are failure-injection shapes; they require a concrete owner-approved operation and known commit boundary before execution.

## 7. Traceability gaps and disposition

| Gap | Finding | Disposition |
|---|---|---|
| P0-01 OP mapping | Source closure plan pointed to OP-01..03, which are generation cases | Corrected to OP-05..06; P01-T01..06 retained |
| P0-02 OP mapping | OP-01..05 included unrelated OP-05 Store schedule scenario | Corrected to OP-01..04 + OP-34; P02-T01..06 retained |
| P0 case ↔ artifact | Per-case artifact descriptions exist in P0 register | Sufficient at specification level; no artifacts generated |
| Artifact ↔ accountable owner | Source closure plan names logical owners; actual authority/acknowledgement absent | OPEN; logical owner label is not owner acknowledgement |
| P0 ↔ PostgreSQL family | GEN/CAN/AUD named families exist; PG-X01..08 not mapped one-to-one | Partial; do not infer mappings or status |
| P0 ↔ external proof | EXT-X01..03 referenced by gate summaries but no owner/provider/sandbox evidence received | OPEN_EXTERNAL / NOT RUN |
| CDP/XFI ↔ current V1 | Some historical Inventory terminology exceeds current V1 participant boundary | Conditional reuse only; Stores/Product remains current stock owner |
| Execution/result evidence | No test or runtime artifact was produced in this session | All existing execution statuses unchanged |

No new OP, P0, CDP, XFI, PG, EXT, EVD, dispatch, owner or source ID is created.

## 8. Gate and execution status

- P0-01..P0-06 remain OPEN under their existing dispositions; P0-03 remains SOURCE CHANGE REQUIRED; P0-04/P0-05 remain OPEN_EXTERNAL/BLOCKED.
- P1-01/P1-02 remain OPEN; Support remains DEFERRED.
- G3/G4 NO-GO; G5 remains PARTIAL; G8/G10/G12 NO-GO; G11 NOT RUN.
- H4-PREPARE remains documentation/evidence planning only; H4-EXECUTE NO-GO.
- H5 Contract Freeze, H6 Physical Design Freeze and H7 Implementation Authorization remain NOT APPROVED.
- OP-01..OP-34 NOT EXECUTED; P01-T01..P06-T06 remain proposed/not implemented; CDP/XFI NOT RUN; named PostgreSQL and EXT families NOT RUN.
- No tests, CI, PostgreSQL, provider sandbox, source-owner response or runtime operation was executed/received.
- No API, payload, event schema, provider, broker, ORM, table, key, FK, index, constraint, transaction design or Migration is selected.

## 9. Non-actions

This was a read-only repository documentation audit followed by documentation-only corrections. No external repository, connected app, owner, provider or directory was queried/contacted. No source owner evidence was received or qualified. No code, tests, CI, database, SQL/DDL, Migration or runtime operation was created or executed.

## 10. Next bounded stage

Continue H4-PREPARE only: reconcile the exact source-owner clause questions and the existing owner evidence dispatch tracker against this corrected P0 traceability chain. Do not repeat owner discovery, create another request pack or create new proof IDs without new verified authority/evidence. H4-EXECUTE remains blocked until source conformance, owner evidence, approved environment, implementation target and independent proof review are all admitted.
