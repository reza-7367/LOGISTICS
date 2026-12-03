> **CURRENT DISPOSITION — LOG-667 / Session 04.26:** Although the filename retains its historical “DRAFT” label, PS-01 was explicitly accepted and frozen by the owner as **APPROVED — LOGICAL STRUCTURE ONLY**. Do not reopen package names, package ownership, dependency direction, model-discovery convention or logical test placement without documented contradiction, changed owner decision or new authoritative evidence. This does not approve physical schema, migrations, API routes, workers, providers, CI/runtime topology or implementation. See [LOG-672 / Session 04.26](LOGISTICS_V1_SESSION_04_26_ONE_TIME_CLOSURE_EXECUTION_PLAN.md).

# Logistics V1 — Project Structure Architecture (Draft PS-01)

- Date: 2026-11-30
- Repository/branch: `reza-bagheri66/LOGISTICS` / `main`
- Baseline: Final Physical Design Review Session 04.20; `LOGISTICS_V1_MODULAR_ARCHITECTURE.md`; canonical logical cross-domain contract DRAFT-0.1; current Data Model, Integration Contracts and Decision Log.
- Status: **PROPOSED FOR OWNER REVIEW — PROJECT STRUCTURE NOT FROZEN — NO IMPLEMENTATION AUTHORIZED**
- Purpose: define a maintainable logical package/module layout for the intended single Django app `logistics`, preserving current ownership and lifecycle boundaries while avoiding premature physical persistence, runtime or provider decisions.

## 1. Decision boundary

This document proposes the internal project structure only.

It may define:
- the single Django-app boundary and internal package responsibilities;
- the dependency direction between entrypoints, application orchestration, domain packages and integration adapters;
- the placement of model declarations, commands, queries, policies, contracts and tests;
- the intended Django model-discovery and single-app migration boundary at a conceptual level;
- conditional locations for HTTP interfaces and operational tooling.

It does **not**:
- authorize creation of directories, Python modules, Django models, migrations, APIs, tasks or tests;
- freeze database tables, columns, keys, constraints, indexes or transaction/locking mechanisms;
- select a queue, worker, scheduler, broker, cache, provider, API transport or external service;
- create a Django app per business capability;
- change any Product, Orders, Stores, Accounts, Geo, Finance or other repository.

The proposal remains subject to owner review. Physical Design Freeze is NO-GO under Session 04.20, so any structure item that depends on a physical/runtime decision remains OPEN or CONDITIONAL.

## 2. Existing architecture decisions to preserve

The current canonical direction is **one modular Django app named `logistics`**, not a collection of Django apps per capability.

The structure must preserve these established boundaries:

1. Orders owns Parent Order/VendorOrder commercial facts, fulfillment authorization, recipient/destination authority and commercial cancellation.
2. Stores owns Store operating facts, preparation, physical handover, return receipt and inspection.
3. Identity owns account identity and only those verified-phone/identity claims it actually supports.
4. Logistics owns Shipment execution, Mission, Offer, Assignment, Courier operational admission/eligibility, Custody, delivery/return coordination, tracking and internal Courier Finance.
5. Stock Owner owns stock disposition; Logistics never mutates stock directly.
6. Finance owns monetary posting, adjustments and settlement. Courier Finance remains internal to Logistics; shop/wholesaler Accounting is not a dependency.
7. Geo primitives are reused; Logistics does not create a duplicate general geospatial engine.
8. Notifications, central Support, Verification/Onboarding, Files/Media and Geo are shared/external platform boundaries; Logistics consumes their approved contracts and must not create duplicate platform services.
11. Verification/Onboarding is a PinMarket-wide collaboration application and reviewer-workflow capability, not a Logistics package. It coordinates applications, reviewer assignment, review stages and attributable decisions, and supports multiple reviewers per domain. Each domain owner defines its own qualification criteria and retains authority over its domain decision. For Couriers, Logistics/Couriers owns operational admission, activation, suspension and operational qualification; the central workflow routes the case to authorized Logistics reviewers but does not itself grant Dispatch eligibility. Accounts/Identity remains responsible for identity claims, and Files/Media remains responsible for document storage.
9. Shipment, Mission, Assignment, Custody and FacilityHold remain distinct concepts/lifecycles.
10. No cross-app ORM import, FK or Migration dependency is assumed or authorized by this structure proposal.

## 3. Proposed single-app topology

The proposed root is:

```text
logistics/
    __init__.py
    apps.py
    admin.py
    urls.py
    models.py
    migrations/
    shipments/
    dispatch/
    couriers/
    custody/
    facilities/
    returns/
    recovery/
    tracking/
    courier_finance/
    freight/
    application/
    integrations/
    common/
    tests/
```

All named subdirectories are **internal Python packages**, not Django apps. They share the one `logistics` Django app configuration and one app-level migration namespace.

The package list is a logical ownership proposal. A package directory or module should be created only when it has a real responsibility and implementation need; do not generate empty scaffolding.

## 4. Internal package responsibility map

| Package | Responsibility it owns | Explicit non-responsibility |
|---|---|---|
| `shipments` | Shipment identity and lifecycle; Orders-authorized fulfillment generation reference; immutable source/readiness/operational snapshots; per-Store Shipment boundary | Parent Order/VendorOrder commercial state; Mission/Assignment; Custody; stock; refund |
| `dispatch` | Mission and manifest coordination; Offer; acceptance arbitration; Assignment responsibility; dispatch eligibility orchestration | Shipment commercial authorization; physical Custody transfer; delivery proof; Courier identity base |
| `couriers` | Logistics Courier operational profile; domain-owned operational admission/activation/suspension; Store nomination relation as accepted source evidence becomes available; vehicle/mode qualification; Mission-specific eligibility inputs; specialist review criteria and domain decision inputs for Courier operational qualification | Accounts principal/authentication; central application/reviewer workflow engine; external document issuer facts; Store membership as a substitute for Courier admission |
| `custody` | CustodyUnit/holder lineage; Store pickup evidence; Courier-to-Courier release/receipt; final Delivery Proof acceptance; recognized physical holder | Assignment ownership; commercial Order status; inventory disposition; Finance posting |
| `facilities` | Facility identity and operational references; FacilityHold; Cause association and facility-level restrictions under existing LOG-466/LOG-579 semantics | Generic ticketing; Custody transfer; automatic earning hold or payout mutation |
| `returns` | Return instruction/coordination; return transport progression; whole-Shipment V1 return workflow; Store receipt evidence hand-off | Store inspection; stock disposition; Orders refund/cancellation; automatic earning reversal |
| `recovery` | Operational incident/recovery cases and authorized recovery actions; exception coordination and auditable intervention | A second universal lifecycle; silent Assignment/Custody rewrite; commercial or financial authority |
| `tracking` | Courier location samples/session semantics when approved; Mission-scoped tracking projection; buyer/recipient-visible tracking data allowlist and freshness evaluation | Custody or Delivery Proof authority; road-routing engine; general Geo ownership |
| `courier_finance` | Courier earning eligibility/calculation; append-only Courier ledger; holds/deductions; withdrawal reservation; payout attempts and reconciliation | Shop/wholesaler Accounting; customer logistics charge or Product payment ownership; payment rail as ledger owner |
| `freight` | Logistics-owned unit registry and quantity policy; product/package physical profiles; package observations; Shipment physical snapshots; carrier/service FreightRuleRevision and FreightCalculation | Monetary billing, tax, invoice or Finance posting; general Pricing engine |
| `application` | Cross-package use-case orchestration only where a workflow genuinely spans multiple Logistics packages; command/query coordination and transaction intent at the logical level | A second domain model; duplicate business rules; global state machine |
| `integrations` | Provider-neutral ports/contracts and adapters for Orders, Stores, Identity, Notifications, Geo and payment rail; typed mapping, provenance and external outcome reconciliation | Owning another domain's facts; importing foreign ORM models; pretending an unqualified provider exists |
| `common` | Small, genuinely cross-cutting primitives such as typed shared errors, clock/time helpers and non-domain utilities | Generic dumping ground, business policies, shared mutable domain models or universal event/idempotency service |
| `tests` | Cross-package contract, integration, concurrency and security proof suites that cannot live meaningfully inside one domain package | A duplicate proof register or a replacement for existing OP/FH identifiers |

### 4.1 Key placement clarifications

- **Pickup, handoff and Delivery Proof belong to `custody`, not `tracking`.** Tracking may display their accepted outcomes, but location/status presentation does not establish physical possession or delivery.
- **Return workflow belongs to `returns`; physical holder lineage remains in `custody`.** Store receipt, inspection, stock disposition and refund remain separate owner facts.
- **FacilityHold and Cause belong to `facilities`; recovery actions belong to `recovery`.** Cause resolution, Hold release and movement authorization remain distinct.
- **Courier Finance is `courier_finance`, not a narrow `earnings` package.** Earning, ledger, withdrawal, payout and reconciliation are one internal Finance boundary with separate sub-responsibilities.
- **Physical measurement and tariff-derived freight belong to `freight`.** Monetary charge/payment/accounting remains outside that package.
- **`dispatch` owns Assignment responsibility, while `custody` owns physical possession.** Neither package may collapse the two.

## 5. Package-internal file convention

Use a small, consistent pattern only when the package needs each concern:

```text
<package>/
    __init__.py
    models.py       # only this package's owned Django model declarations
    services.py     # authorized state-changing domain operations
    selectors.py    # read/query paths; no hidden mutations
    policies.py     # domain rules and eligibility/decision predicates
    types.py        # package-specific value types and typed inputs/results
    tests/
```

Not every package must contain every file. Avoid empty modules and avoid splitting one small rule into multiple abstractions without a real reason.

Cross-package workflows that genuinely coordinate multiple owners belong in `application/workflows/`, not in an arbitrary domain package and not in Django signals.

## 6. Django app integration boundary

### 6.1 App registration

The intended future app is registered once as `logistics` (or its explicit AppConfig path). The inspected current host does not yet include it in `INSTALLED_APPS`; this document does not claim that the app exists or is deployable.

### 6.2 Model discovery

If model declarations are distributed across internal packages, the single app-level `logistics/models.py` is the explicit discovery/registration aggregator that imports the model modules required by Django. It must not contain a second copy of model logic.

This is a proposed Python/Django organization rule, not approval of any model, field, relationship or schema.

### 6.3 Migrations

There is one Django app migration namespace: `logistics/migrations/`. Internal packages do not own separate Django migration histories.

No migration files, migration graph, table names or migration order are selected. Physical schema and migration authorization remain gated by Session 04.20.

### 6.4 Admin and URLs

- `admin.py` is the app-level registration entrypoint; package-specific admin definitions may be imported explicitly when they exist.
- `urls.py` remains the app-level URL inclusion point only for approved internal/admin or host-integration wiring; it does not make Logistics the owner of PinMarket's public API surface.
- **Accepted owner decision (LOG-663):** public HTTP/API entrypoints are owned by PinMarket's central API/application layer. That layer authenticates/authorizes the caller as appropriate and invokes Logistics only through explicitly published, provider-neutral application/service contracts.
- Logistics owns its domain operations, validation, state transitions and operational outcomes. It must not expose its private ORM models, package-private services, tables or internal implementation details to the central API layer.
- The central layer must not bypass Logistics domain rules with direct database/ORM access. Request/response DTOs, operation names, versioning, error semantics and authorization context must be defined in the relevant cross-domain/API contracts before implementation.
- No endpoint tree, OpenAPI document, transport implementation, API framework choice or runtime integration is selected by this structural decision.

## 7. Dependency direction

The proposed dependency direction is:

```text
Central PinMarket API / Admin / Management entrypoints (conditional)
                    |
                    v
          application workflows
                    |
          +---------+----------+
          |                    |
          v                    v
   domain packages        integration ports
          |                    ^
          v                    |
       common             external adapters
```

Binding structure rules proposed for review:

1. Domain packages depend only on their own implementation, small shared primitives and explicitly published public interfaces of other Logistics packages.
2. A package must not import another package's private model/service module or mutate its private state.
3. Cross-package orchestration belongs in `application/workflows`; orchestration must not become a generic workflow engine.
4. Integration adapters implement explicit ports and map external data into typed, versioned Logistics contracts.
5. Domain packages do not import concrete provider adapters. The application boundary selects/invokes an adapter.
6. No foreign app ORM model import, direct database write or implicit FK/Migration dependency.
7. No cyclic package dependencies. If a cycle appears, move orchestration to the application layer or revise the public interface.
8. No hidden business side effects in Django signals. State-changing operations must be explicit, attributable and idempotent.
9. No generic event bus, universal event envelope or global idempotency service is introduced by this structure.
10. A local transaction boundary is an operation design concern; the package tree does not decide the physical transaction or lock mechanism.

## 8. Integration package layout

The following are proposed boundary folders, not selected providers or implemented clients:

```text
integrations/
    orders/
    stores/
    identity/
    notifications/
    verification_onboarding/
    support/
    files_media/
    geo/
    payment_rail/
```

Each boundary may later contain:
- a provider-neutral port/interface;
- versioned typed request/response DTOs;
- mapping and provenance validation;
- one or more explicitly selected adapters;
- error classification and timeout/UNKNOWN reconciliation.

No concrete provider/client, credential, transport, endpoint, payload schema, retry policy or webhook mechanism is selected. `verification_onboarding/`, `support/` and `files_media/` are reserved provider-neutral boundaries only; their external owner contracts and runtime implementations are not selected. If a source-owner adapter belongs in another authoritative application, Logistics consumes its published contract rather than copying its models or implementation.

Support is a shared PinMarket capability. The accepted organizational model is central Support plus a Logistics-specialist Support function. The Logistics function handles operational investigation and authorized recovery coordination, while the central Support capability owns customer-facing cases/tickets and cross-domain routing. D-01 keeps Support implementation DEFERRED for V1: this proposal does not create a Logistics ticket database, ticketing engine or parallel customer-support system. A narrow `support/` integration boundary is reserved for a future approved contract.

Verification/Onboarding is likewise a shared PinMarket capability, not an internal Logistics domain package. It may route Courier applications to authorized Logistics reviewers. Logistics/Couriers remains the authority for Courier operational admission and eligibility; central workflow status alone never implies activation or Dispatch eligibility. The central capability may serve Stores, Couriers, wholesalers, carriers and future collaboration categories without duplicating domain qualification rules.

## 9. Testing layout and proof traceability

Recommended placement:

- **Package unit tests:** inside the relevant package's `tests/` directory, close to the owned rules.
- **Cross-package contract tests:** `tests/contracts/`.
- **Owner-boundary and adapter tests:** `tests/integration/`.
- **Race, locking, replay and UNKNOWN tests:** `tests/concurrency/`, using the existing OP/FH identifiers.
- **Authorization, PII redaction and privacy tests:** `tests/security/`.

Existing identifiers remain canonical:
- OP-01..OP-35;
- FH-C01..FH-C12 and FH-F01..FH-F12;
- CF-01..CF-20;
- D-ID / ID-C01..12 and D-NOT / NOT-C01..12;
- PE-01..PE-09, ORD-SC-01..05 and STR-SC-01..07.

This layout does not assert that any test exists or has run. Tests are not created or executed by this draft.

## 10. Conditional and intentionally absent packages

| Candidate | Treatment | Reason |
|---|---|---|
| `notifications` | No internal domain package; only an integration boundary | Shared Notification owner/provider not identified; Logistics owns event meaning, not channel delivery |
| `verification_onboarding` | No internal Logistics domain package; shared PinMarket integration boundary | Central application/reviewer workflow is cross-platform; each domain owns its qualification criteria and final domain decision |
| `support` | Shared central Support owner; reserve only an integration port; Logistics has a specialist operational Support function but no parallel ticketing system. V1 implementation remains deferred under D-01. | Central customer-support cases, ticketing and cross-domain routing belong to PinMarket Support; Logistics supplies operational evidence and performs authorized logistics-side investigation/recovery. |
| `inventory` | Omit | Logistics does not own stock; current audited source authority is Stores/Product |
| `orders` / `stores` | Omit as internal Logistics domains | External source authorities; consume versioned contracts/typed references |
| `accounts` / `identity` | Omit as internal identity system | Accounts/Identity owns base identity; Logistics owns Courier operational admission |
| `geo` | Omit as a duplicate engine | Reuse shared Geo primitives; road routing/GPS provider remains open |
| `files_media` | No internal Logistics file store; shared integration boundary | Files/Media owns secure file storage and lifecycle; Couriers owns required-document policy and operational review outcome |
| `pricing` | Omit as a general engine | Customer charge, subsidy, commission, Courier earning and freight tariff are distinct concerns; no generic pricing engine approved |
| `tasks` / `workers` / `scheduler` | Conditional only | PE-07 has not established an approved async execution platform or V1 need |
| `events` / `event_bus` | Do not create | Existing owner-local operation identity, outbox/inbox candidates and UNKNOWN rules are sufficient; no universal event platform approved |
| Separate Django apps per package | Prohibited by current target | One modular Django app `logistics`; no demonstrated need for multiple app configs |
| Generic `repositories` layer | Not default | Avoid duplicating Django ORM without a proven abstraction need |
| Generic `workflow_engine` / `policy_engine` | Omit | Business-specific orchestration and policies remain owned by their domain packages |

## 11. Reconciliation with the earlier modular package list

The earlier `LOGISTICS_V1_MODULAR_ARCHITECTURE.md` lists `shipments`, `dispatch`, `couriers`, `tracking`, `exceptions` and `earnings` as logical internal modules. This proposal preserves their intent while refining ownership based on later accepted decisions:

- `shipments`, `dispatch` and `couriers` remain.
- `tracking` is narrowed to location/freshness/visibility; physical pickup, handoff and final Delivery Proof are placed in `custody`.
- `exceptions` is narrowed to incident/recovery coordination; return coordination is separated into `returns`, and FacilityHold/Cause remains in `facilities`.
- `earnings` is expanded/renamed conceptually to `courier_finance` to cover the full internal ledger/withdrawal/payout boundary.
- `facilities`, `custody`, `returns`, `recovery` and `freight` are explicit packages because later accepted logical contracts now define these as distinct responsibilities.
- The package refinement does not imply separate Django apps or separate databases.

The historical Stage 1 wording in the Master Roadmap that lists domain apps under `logistics/` is a conceptual module list and must not be interpreted as permission to create multiple Django apps. The current target remains one Django app with internal packages; the detailed proposed map is this draft.

## 12. Reconciled disposition of Project Structure review items

This section is the single current status register for PS-01 review items. It supersedes the stale open-question list previously published in this draft. Accepted decisions are not reopened merely because a later stage depends on them.

| # | Topic | Current disposition | Authority / next handling |
|---|---|---|---|
| 1 | Package names and responsibility boundaries in §4 | **RESOLVED — OWNER REVIEW ACCEPTED** | The package map and ownership boundaries have been reviewed through the owner's accepted package decisions recorded in this draft and LOG-661..LOG-664. No further package-by-package re-review is required. |
| 2 | returns versus recovery | **RESOLVED — ACCEPTED** | returns owns the commercial/operational return flow; recovery owns incident recovery and authorized intervention. See §4 and the accepted owner review record. |
| 3 | HTTP/API entrypoint and host ownership | **RESOLVED — ACCEPTED** | Public HTTP/API entrypoints belong to PinMarket's central API/application layer. Logistics exposes explicit provider-neutral application contracts; no direct private ORM access. See LOG-663. |
| 4 | Django model discovery and migration namespace | **RESOLVED — ACCEPTED** | Root logistics/models.py is the model-discovery aggregator; package-owned model declarations remain in their owning packages under one app and one migration namespace. See LOG-664. |
| 5 | Freight implementation sequencing | **RESOLVED AS A STRUCTURAL BOUNDARY** | freight remains a distinct logical package. Its implementation timing is governed by the already-approved V1 scope and implementation planning; this is not reopened as a PS-01 owner question. |
| 6 | Tracking/live-GPS sequencing | **RESOLVED AS A STRUCTURAL BOUNDARY** | tracking remains a distinct logical package. Live-GPS/provider/privacy execution remains subject to existing evidence gates; this is not reopened as a package-structure decision. |
| 7 | Exact package-level public interfaces and dependency rules | **REMAINING ARCHITECTURE WORK — NOT AN OWNER-DECISION LOOP** | Produce one consolidated package contract/dependency specification from the accepted responsibility map. Do not ask the owner to re-approve already accepted boundaries. Only a genuine unresolved business-policy choice may be escalated. |
| 8 | Test runner, discovery and CI layout | **CONDITIONAL — PLATFORM EVIDENCE DEPENDENT** | Preserve the logical test placement in §4. Final runner/discovery/CI configuration is deferred until the host/runtime and CI evidence is available. No test framework or CI platform is inferred here. |
| 9 | Detailed central Verification/Onboarding workflow | **OUT OF SCOPE FOR THIS LOGISTICS STRUCTURE REVIEW** | The shared workflow boundary and Logistics domain decision authority are accepted under LOG-662. Detailed states, reviewer matrix, appeals, service levels and legal/privacy retention belong to the platform-wide workstream; do not duplicate them in Logistics. |
| 10 | Support-to-Logistics handoff details | **DEFERRED — D-01** | The central Support + Logistics specialist-support boundary is accepted under LOG-662. Detailed case handoff and escalation contract is deferred until D-01 is formally reopened; no Logistics ticket engine is authorized. |

### Closure rule

- Items marked RESOLVED are closed and must not be re-reviewed in routine stage transitions.
- Conditional or deferred items remain visible as dependencies, not as reasons to restart PS-01 package review.
- Item 7 is completed as one bounded architecture deliverable and then recorded once; it is not a recurring review cycle.
- Any reopening requires a specific new contradiction, changed owner decision, or new authoritative evidence, with the reason and impact recorded in the Decision Log.

## 13. Acceptance checklist for this proposal

Before Project Structure is marked frozen, the owner review should confirm:

- one Django app `logistics`, with internal Python packages only;
- package responsibility map and the treatment of `custody`, `facilities`, `returns`, `recovery`, `courier_finance` and `freight`;
- dependency direction and no cross-package private-model access;
- integration boundary without foreign ORM imports;
- model discovery and one app-level migration namespace;
- test layout and reuse of existing OP/FH/CF identifiers;
- conditional treatment of API, async workers, provider adapters and operational tooling;
- explicit statement that no code or directories are created until separate implementation authorization.

## 14. Current disposition

- Project Structure Architecture: **OWNER-ACCEPTED — LOGICAL PACKAGE/DEPENDENCY BASELINE FROZEN** under LOG-667.
- Project Structure Freeze: **APPROVED — LOGICAL STRUCTURE ONLY**. The frozen scope is the single Django app/internal-package map, package ownership, public collaboration contracts, dependency direction, central API/integration boundary, model-discovery convention and logical test placement in §§4, 12, 15 and 16.
- Physical Design Freeze: **NO-GO / NOT APPROVED** under Session 04.20 / LOG-660.
- Contract Freeze: **NO-GO / NOT APPROVED**.
- Implementation Authorization: **NOT APPROVED**.
- No code, directory, Python module, model, migration, API, task, test, CI configuration or provider adapter was created.

**Next step:** proceed to the next authorized architecture workstream without reopening accepted PS-01 items. Physical design, binding cross-domain contract freeze, external/runtime evidence closure and implementation authorization remain separate gates.
## 15. Accepted owner decision — Django model discovery (LOG-664)

The owner accepts the single-app root `logistics/models.py` as the explicit Django model-discovery/registration aggregator. Model declarations remain in the internal package that owns each model (for example, `couriers/models.py`, `shipments/models.py` and `custody/models.py`). The root aggregator explicitly imports the required package model modules so Django discovers them under the one `logistics` app and its single migration namespace. The aggregator contains no duplicate model definitions or domain logic.

This is a structural convention only. It does not authorize creation of model files, models, fields, relationships, schema, migrations or implementation scaffolding. Project Structure Architecture remains IN REVIEW; Project Structure Freeze is NOT APPROVED; Physical Design Freeze remains NO-GO under Session 04.20; Contract Freeze and Implementation Authorization remain NOT APPROVED.


## 16. Package contracts and dependency rules — consolidated PS-01 design

**Status:** architecture specification complete for owner acceptance. This section defines logical package boundaries and allowed collaboration; it does not define concrete Python symbols, Django models, HTTP routes, message broker, worker runtime or provider implementation.

### 16.1 Public collaboration rule

1. Each domain package owns its entities, invariants, state transitions and persistence. Other packages may request an operation or consume a published read/result contract; they may not mutate the owner's private models or tables.
2. A package's public surface consists only of explicitly named application commands/queries or typed domain facts that the owning package publishes. Internal helpers, ORM managers/querysets, model methods and repository details are private.
3. Cross-package calls must carry the minimum typed identifiers, actor/authorization context, operation identity and source/version evidence required by the owning contract. A caller cannot supply a replacement for an authoritative fact owned elsewhere.
4. The owner package validates every command and performs its own state transition. A successful call returns an explicit outcome; callers must not infer success from a request being sent.
5. No package may reach into another package's ORM model, table, migration, private service or filesystem module. No cross-package foreign-key ownership is introduced merely for convenience.
6. Multi-package use cases are orchestrated by `application` through the public contracts of the participating packages. `application` coordinates but does not become owner of their domain facts or duplicate their rules.
7. Local atomicity is confined to the owning operation/transaction boundary. Do not assume one transaction spans another PinMarket app, provider, queue or external service. Existing UNKNOWN/reconciliation and idempotency contracts remain authoritative.

### 16.2 Package-to-package collaboration map

| Caller / coordinator | Allowed collaboration | Contract purpose and limit |
|---|---|---|
| `application` | Public contracts of `shipments`, `dispatch`, `couriers`, `custody`, `facilities`, `returns`, `recovery`, `tracking`, `courier_finance` and `freight` | Coordinates cross-package use cases; no independent domain ownership and no direct ORM access. |
| `shipments` | `freight` published calculation/snapshot capability; `dispatch` mission request/eligibility handoff; `custody` accepted physical facts only through explicit references | Owns Shipment and fulfillment snapshot. Does not create Missions, assert physical custody or post Courier Finance. |
| `dispatch` | `shipments` eligible Shipment reference; `couriers` eligibility/capacity decision; `facilities` operational availability/hold facts; `tracking` mission-scoped tracking context | Owns Mission, Offer and Assignment. Assignment is not proof of physical possession. |
| `couriers` | Central Accounts/Identity and Files/Media through `integrations`; Verification/Onboarding workflow through its shared boundary; `dispatch` consumes published eligibility | Owns Logistics operational admission and eligibility decision, not principal identity or file storage. |
| `custody` | `shipments` and `dispatch` through stable Shipment/Mission/Assignment references; `facilities` hold/release authorization facts; `returns` authorized return references | Owns physical holder lineage and pickup/handoff/delivery evidence. It does not own commercial order state or tracking location. |
| `facilities` | `dispatch` availability facts; `custody` hold/release and movement authorization facts; `recovery` authorized facility-related action | Owns facility and FacilityHold facts. It cannot silently transfer custody or mutate earning/payout. |
| `returns` | `shipments` source reference; `custody` physical return custody; `recovery` incident coordination where needed; external Orders/Inventory through `integrations` | Owns return instruction and transport progression. Store inspection, stock disposition, refund and cancellation remain external owner decisions. |
| `recovery` | Relevant public contracts of `shipments`, `dispatch`, `custody`, `facilities`, `returns` and `tracking` | Coordinates auditable, authorized operational intervention. Cannot silently rewrite another package's state or create a universal lifecycle. |
| `tracking` | `dispatch` Mission/Assignment scope; `custody` accepted pickup/delivery outcome references; Geo through `integrations` | Owns location samples/session and tracking projection. Location never proves custody or delivery. |
| `courier_finance` | Accepted delivery/custody and earning-source facts through published contracts; payout rail through `integrations` | Owns Courier ledger, earning, holds, withdrawal and payout reconciliation. Does not own customer charge, payment collection or shop Accounting. |
| `freight` | Shipment/product physical source facts through typed snapshots and source integration contracts | Owns physical unit/quantity policy, package observation, immutable physical snapshot and FreightRule/Calculation. No monetary billing, tax, invoice or payment. |
| `integrations` | Called by owning packages/application as an anti-corruption boundary; adapters call external PinMarket domains/providers | Maps typed provider-neutral contracts and provenance. It owns no foreign business facts and imports no foreign ORM models. |
| `common` | Shared by packages only for genuinely generic primitives | No domain entities, shared mutable state, policy or orchestration. Keep dependencies minimal and acyclic. |

### 16.3 Dependency direction

Allowed dependency direction is inward to the owning package's published contract, not sideways into its internals:

- `application` may depend on public package contracts; domain packages must not depend on `application` for their core rules.
- Domain packages may depend on narrowly scoped shared primitives from `common`; `common` must not depend on any domain package.
- Domain packages do not directly depend on external PinMarket Django apps or provider SDKs. External communication is routed through `integrations` ports/adapters.
- `integrations` may depend on provider SDKs and transport libraries once separately approved; domain packages depend only on provider-neutral port definitions and typed results.
- No circular package dependency is allowed. If two packages appear to require each other's internals, move coordination to `application` or define a stable owner-published fact/contract; do not create a shared mutable model.
- `tests` may import public contracts from multiple packages for cross-package proofs. Production packages must never import `tests`.

### 16.4 Integration boundary and central API

- Public client HTTP/API entrypoints remain in the central PinMarket API/application layer under LOG-663. No public `interfaces/http` package is introduced inside Logistics by this structure.
- The central layer authenticates/authorizes the caller and invokes a published Logistics application contract. Logistics revalidates domain-specific authority and business invariants; central API code must not bypass these through ORM access.
- `integrations` contains ports and adapters for Orders, Stores, Accounts/Identity, Notifications, Geo, Files/Media, Verification/Onboarding and payment transfer rails as applicable. A port is not evidence that a provider or external owner has been qualified.
- Synchronous request/response is limited to decisions/data required immediately. Lifecycle notifications and external outcomes use the already-defined versioned, retryable and idempotent contract patterns; this section does not select a broker or delivery mechanism.
- No direct foreign ORM import, cross-app migration dependency, shared database table ownership or hidden provider-specific behavior is permitted.

### 16.5 Test placement and proof ownership

- Package-local unit tests live with the package they prove; they verify that package's own rules and state transitions.
- Cross-package contract, integration, concurrency and security proofs live under the logical `tests` package and call public contracts only.
- Existing OP, FH and CF identifiers remain the canonical proof references. This structure creates no duplicate proof register and does not claim any proof has been executed.
- Test runner, discovery plugin, CI workflow, database service and environment matrix remain conditional on authoritative host/runtime/CI evidence. No framework or CI platform is selected here.

### 16.6 Explicitly excluded from this structure freeze candidate

This specification does not select or authorize concrete model fields/relations, database constraints or indexes, migration content, transaction isolation/locking, API framework/routes/OpenAPI, queue/broker/scheduler, worker topology, provider SDKs, secrets/configuration, deployment topology, retention periods or legal/security approvals. Those remain governed by the existing Contract, Physical Design, external evidence and implementation gates.

### 16.7 Completion statement

The previously open PS-01 item 7 is now addressed by §§16.1–16.6. Package boundaries, public collaboration rules, dependency direction, integration boundary and test placement are specified as one coherent logical structure. Platform-dependent test/CI configuration and D-01 Support handoff remain explicit external/deferred dependencies; they do not require reopening the package map.

**Owner action:** review and accept or amend this complete PS-01 logical structure once. Upon owner acceptance, the Project Structure baseline may be frozen as a logical package/dependency baseline, explicitly excluding all physical/runtime items listed in §16.6.

## 17. Owner acceptance and Project Structure Freeze (LOG-667)

On 2026-11-30, the product owner explicitly approved the complete PS-01 proposal, including the accepted package map and responsibility boundaries, package collaboration contracts, dependency rules, central API ownership, integration boundary, Django model-discovery convention and logical test placement.

### Freeze scope

- **APPROVED / FROZEN:** logical project structure only — one Django app `logistics`, internal packages, package ownership and boundaries, public package collaboration rules, acyclic dependency direction, `application` orchestration boundary, provider-neutral `integrations` boundary, `common` restrictions, central API ownership, model-discovery convention and logical test placement.
- **No re-review loop:** accepted items in §12 and LOG-661..LOG-666 remain closed. Reopening requires a documented contradiction, changed owner decision or new authoritative evidence.
- **Not included in this freeze:** physical ORM/schema design, concrete fields/relations/constraints/indexes, migrations, transaction/locking implementation, API framework/routes/OpenAPI, queue/broker/workers, CI/test runner selection, provider selection/adapters, deployment/runtime topology, security/privacy/legal approval, unresolved external evidence and operational proof execution.
- **Physical Design Freeze:** remains **NO-GO / NOT APPROVED** under Session 04.20 / LOG-660.
- **Contract Freeze:** remains **NO-GO / NOT APPROVED**.
- **Implementation Authorization:** remains **NOT APPROVED**. This freeze does not authorize creation of code, directories, modules, models, migrations, APIs, tasks, tests, CI configuration or provider adapters.

**Result:** PS-01 Project Structure logical baseline is frozen by owner approval. All excluded physical, contract, evidence and implementation gates retain their previous status.