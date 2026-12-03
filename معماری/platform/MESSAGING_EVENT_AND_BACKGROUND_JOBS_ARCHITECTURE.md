# PinMarket Messaging, Event Processing & Background Jobs Architecture

> **Status: ARCHITECTURE BASELINE CONSOLIDATION / IMPLEMENTATION CONTRACT IN PROGRESS**
>
> This document consolidates the existing PinMarket Technical Baseline into a cross-domain platform design. It is not evidence that a central Publisher, Worker, Scheduler, broker, or production runtime has already been deployed. Domain implementations must not activate transport until the relevant acceptance gates below are met.

## 1. Purpose

Define one shared platform capability for reliable asynchronous communication and background execution across PinMarket domains (Orders, Stores, Logistics, Catalog, Commerce, Accounting and future modules), while keeping business ownership inside each domain.

The target remains the approved Django modular monolith backed by PostgreSQL. This design does not introduce a microservice requirement and does not require a separate deployable application for every capability.

## 2. Existing architectural authority

The following existing decisions are the source of this design:

- `PINMARKET_CENTRAL_INFRASTRUCTURE_APPLICATIONS.md` identifies Messaging / Event Platform and Background Job / Scheduler Platform as shared platform dependencies. It explicitly says that listing a capability does not mean it is already implemented or must be a standalone application.
- `Technical-Baseline-English.md` defines the modular-monolith target and states that Redis and Celery are not prerequisites for the approved domain model.
- `DJANGO_POSTGRES_IMPLEMENTATION_ARCHITECTURE_v1.md`, Section 10, explicitly recommends a PostgreSQL-backed transactional Outbox and a retry-safe Django management-command worker / scheduled process for the initial implementation. The dispatch interface is to remain independent so a queue can be introduced later if measured operational load justifies it.

This document preserves those decisions. It does not select Redis, Celery, RabbitMQ, Kafka, or another broker for V1.

## 3. Ownership and boundaries

### 3.1 Platform owns shared execution mechanics

The shared platform capability owns:

- durable dispatch and job execution mechanics;
- worker claiming, leases, retry timing and recovery;
- message/job lifecycle state and operational visibility;
- common envelope validation and transport adapters;
- bounded concurrency, shutdown behavior and operational health;
- technical metrics, logs and tracing hooks.

### 3.2 Domain owns business meaning

Each domain owns:

- its event names, schemas and versioning policy;
- the transaction that creates its authoritative business fact and corresponding Outbox record;
- consumer behavior and business idempotency;
- authorization, business validation and domain-specific retryability;
- compensation, reconciliation and terminal business outcomes.

The platform must never infer or execute domain policy from event names.

### 3.3 No direct cross-domain ORM coupling

A producer publishes a versioned event contract, not another domain's ORM model or database row object. A consumer validates the envelope and calls its own application service / an explicitly owned trusted read port. Critical workflows must not be implemented through Django signals.

## 4. V1 deployment and technology direction

### 4.1 Initial execution model

The initial implementation direction is:

1. PostgreSQL transactional Outbox as the durable source of pending domain events.
2. A retry-safe Django management-command worker process that claims and dispatches pending Outbox records.
3. PostgreSQL-backed consumer Inbox / receipt records where durable deduplication and replay are required.
4. A scheduled process to invoke periodic maintenance and retry/recovery scans.
5. A transport/dispatch interface that hides the current PostgreSQL-backed implementation from domain code.

The worker is a separately operated process, not a request handler and not an in-process daemon started by Django web workers. Multiple worker instances may be supported only after claim/lease and concurrency behavior are proven safe.

### 4.2 Explicit non-requirements for V1

- Redis is not a prerequisite.
- Celery is not a prerequisite.
- A dedicated external message broker is not a prerequisite.
- Microservices are not required.
- A generic workflow engine is not required.
- Domain apps must not create their own competing Publisher / Scheduler frameworks.

A broker or task framework may be introduced later behind the stable dispatch interface, following measured throughput/latency/availability evidence and an explicit platform decision. It must not change event identity, consumer idempotency or domain ownership semantics.

## 5. Event delivery contract

### 5.1 Transactional Outbox

A producer writes the business state change and its Outbox event in the same database transaction. If either write fails, both roll back. An event must never be published for a business transaction that did not commit.

An Outbox event should have, at minimum, stable event identity, event type, schema version, aggregate identity, aggregate sequence/version where ordering is required, occurred-at timestamp, producer identity, canonical payload and integrity metadata. Exact field names and physical schema are defined in the implementation contract, not by this logical list.

Outbox records are immutable in event identity and payload after creation. Delivery metadata may change through guarded lifecycle transitions.

### 5.2 At-least-once transport

V1 transport is **at-least-once**, not exactly-once. A worker may publish an event and crash before recording successful publication; therefore the same event may be delivered more than once.

Every consumer must make duplicate delivery safe using durable event identity and an idempotent transaction. Do not promise exactly-once delivery across database and transport boundaries.

### 5.3 Consumer Inbox

A consumer that requires durable receipt records the event identity and immutable envelope before or as part of its processing boundary. Duplicate event identity with identical immutable content is a safe replay; reuse of the same identity with changed content is rejected/quarantined.

Inbox processing must have explicit states for received, processing/leased where asynchronous processing is used, processed, retryable failure and quarantined/terminal failure. State transitions and replay rules must be guarded and auditable.

Synchronous transaction-scoped consumers remain valid where latency and bounded work make them appropriate. The existence of an Inbox does not itself require a background worker.

### 5.4 Ordering

Do not assume global ordering across all events. Where order matters, define it per aggregate/authorization/stream with a monotonic sequence or lifecycle version and reject or defer stale/out-of-order transitions according to the domain contract.

A consumer must not infer that arrival order equals business order.

### 5.5 Retry and poison messages

- Retry only failures classified as transient.
- Use bounded attempts and bounded backoff; exact limits and intervals require operational evidence/configuration.
- Persist the next eligible attempt time; do not busy-loop.
- Preserve stable error classification without storing secrets or unnecessary personal data.
- After exhaustion or a non-retryable contract violation, quarantine/dead-letter the event with operator-visible reason and safe replay controls.
- Replay must preserve original event identity and payload; any corrected business fact must be represented by a new domain event, not mutation of historical payload.

### 5.6 Idempotency and side effects

Consumers must enforce idempotency at the database boundary (unique identity/constraints and transactional service behavior), not only with a pre-check. External side effects require their own idempotency key or an explicit reconciliation/compensation contract.

## 6. Background Job contract

Background Jobs execute work that should not run in a user-facing request or should be retried / scheduled independently.

A job definition is owned by the domain that needs it. The platform supplies execution mechanics.

A job execution record/claim mechanism, where required, must support:

- stable job identity and idempotency key;
- job type/version and minimal validated arguments;
- scheduled/available time;
- attempt count and bounded retry policy;
- lease owner, lease expiry and safe reclamation after worker crash;
- terminal success, retryable failure and terminal failure states;
- execution timestamps, duration and safe error classification;
- operator visibility and controlled retry/cancel where semantically safe.

Do not store arbitrary executable code or unvalidated serialized Python objects as job payloads. Job handlers are registered in code and accept versioned, validated arguments.

Jobs must be short and bounded where possible. Long-running work needs checkpoints, heartbeats/lease extension and cooperative shutdown. A worker must not hold database locks while performing slow external network calls.

## 7. Scheduler contract

The Scheduler decides when eligible work should be enqueued or invoked; it does not own the job's business logic.

V1 may use an operating-system/container scheduled invocation of a Django management command. The scheduling mechanism must be explicit, observable and deployment-managed; it must not depend on a web request arriving.

Scheduler requirements:

- timezone-aware schedules with a documented canonical timezone;
- no overlapping run for the same singleton schedule unless explicitly allowed;
- missed-run behavior defined per schedule (skip, coalesce or catch up);
- idempotent enqueue/claim behavior;
- bounded execution windows and graceful shutdown;
- observable last-run, next-run, duration and outcome;
- clock/time source consistency and tests around daylight-saving transitions where relevant.

Exact cadence, catch-up policy and singleton locking strategy are operational decisions and remain open until workload and deployment requirements are known.

## 8. Worker safety and operations

- Claim work atomically using database locking/conditional updates and a finite lease.
- A worker crash must not permanently strand a claimed event/job; expired leases must be safely reclaimable.
- Use bounded batch sizes and concurrency.
- Avoid holding row locks during network I/O.
- Acknowledge publication only after the dispatch adapter confirms the configured transport accepted the message; document the ambiguity window and rely on consumer idempotency.
- Graceful shutdown stops new claims and lets bounded in-flight work finish or expire safely.
- Separate worker process health from web process health.
- Provide metrics for pending age, queue depth, attempts, lease expiry, success/failure, quarantine/dead-letter count and processing latency.
- Logs must include correlation/event/job IDs but exclude secrets, OTPs, credentials and unnecessary customer PII.
- Database backup/restore and disaster-recovery procedures must include Outbox/Inbox/job state and define replay/reconciliation behavior.

## 9. Security and governance

- Only trusted platform processes may claim and publish Outbox records.
- Domain consumers validate producer identity, event type, schema version and payload shape.
- No client may directly publish trusted internal domain events.
- Job enqueue and operator replay/cancel actions require explicit authorization and audit.
- Payload minimization is mandatory; do not copy recipient/contact PII into event payloads unless the consumer contract requires it and the data owner approves.
- Secrets and credentials are referenced through approved secret management, never embedded in events or job arguments.
- Schema evolution must be backward-compatible during rolling deployments or use an explicit coordinated version transition.

## 10. V1 acceptance gates

The central capability is not considered implementation-ready until all applicable gates pass:

1. **Envelope contract:** canonical event envelope, identity, schema/version and aggregate ordering semantics documented.
2. **Outbox correctness:** atomic business-write + Outbox commit, immutability and concurrency-safe claim.
3. **Publisher recovery:** crash before publish, crash after publish/before acknowledgement, expired lease and duplicate dispatch are covered.
4. **Consumer correctness:** durable deduplication, idempotent side effects, stale/out-of-order event handling and quarantine are covered.
5. **Retry policy:** transient vs terminal classification, bounded backoff, poison-message handling and controlled replay are defined.
6. **Worker lifecycle:** multiple workers, lease expiry, shutdown, bounded batches and no lock-held network I/O are tested.
7. **Scheduler behavior:** duplicate invocation, missed run, overlap and timezone semantics are defined and tested.
8. **Operations:** metrics, structured logs, alerts, operator procedures, backup/restore and replay/reconciliation runbooks exist.
9. **Security/privacy:** producer trust, consumer authorization, payload minimization, secret handling and audit are reviewed.
10. **Deployment evidence:** worker and scheduler processes are deployed and observed independently of the web process in the target environment.

Passing unit tests alone does not prove production operation or deployment availability.

## 11. Current implementation inventory (as of 2026-12-02)

| Capability | Repository evidence | Status |
|---|---|---|
| Orders transactional Outbox record | Orders implementation and focused migration/integration work | Implemented for current Orders→Logistics lifecycle |
| Logistics durable Inbox receipt | Logistics implementation and focused CI | Implemented |
| Logistics synchronous Inbox Consumer | Transaction-scoped processing service invoked by internal dispatch adapter | Implemented; remains domain-owned and is not a worker |
| Logistics Recovery | Restricted audited recovery paths; full-manifest evidence audit and sibling replay; focused run 46858691030 | Implemented for the bounded LOG-756/757 recovery contract; focused CI verified |
| Orders Outbox claim / dispatch lifecycle | Outbox model has PENDING/LEASED/PUBLISHED/RETRY/QUARANTINED metadata; no guarded claim/ack/retry service found | Schema/producer implemented; lifecycle mechanics not implemented |\n| Orders→Logistics dispatch adapter / inbound delivery entry point | No caller of receive_orders_fulfillment_event or process_orders_fulfillment_inbox_event found in application source; no transport endpoint/adapter found | Not wired / not implemented |\n| One-shot Orders→Logistics worker command | `common/management/commands/dispatch_orders_outbox.py`; one bounded batch, explicit CLI policy inputs | Implemented in source; focused CI run 46863637933 pending; not scheduled/activated |\n| Central generic Publisher / dispatch worker | No shared multi-domain dispatcher or active process runtime | Not implemented / not activated |
| Central Background Job runner | No active shared job runner identified | Not implemented |
| Central Scheduler runtime | No deployed/active scheduler evidence identified | Not verified |
| External broker / Redis / Celery | Not required by current baseline; no V1 selection | Not selected |

This inventory is repository evidence, not a claim about infrastructure outside this repository.

## 12. Integration sequence for Logistics

1. Close LOG-757 acceptance follow-up: complete successful multi-Shipment bilateral Recovery evidence manifest and sibling Inbox-event replay coverage.
2. Reconcile the Logistics Outbox/Inbox contracts with this platform event envelope and idempotency contract.
3. Implement the shared Publisher/worker only after its bounded claim/lease, retry, dispatch and crash-recovery tests pass.
4. Connect Orders Outbox to the shared dispatch interface; keep Logistics Inbox consumer behavior domain-owned.
5. Add scheduler invocation and operational visibility; do not embed a scheduler loop inside Django web workers.
6. Enable production dispatch only after deployment, security, observability and recovery gates are explicitly accepted.

Do not activate a partial publisher before consumers and recovery behavior are ready.

## 13. Open implementation decisions

These are intentionally not guessed in this architecture document:

- exact event envelope field names and canonical serialization;
- aggregate sequence strategy for each producer;
- Outbox/Inbox retention and archival periods;
- retry attempt counts, backoff intervals and dead-letter thresholds;
- worker polling cadence, batch size and concurrency;
- lease duration and heartbeat policy;
- scheduler technology, timezone and missed-run policy;
- deployment topology, process supervision and high availability;
- alert thresholds, SLOs and operational ownership;
- whether measured future load justifies an external broker or dedicated task framework.

Each decision must be recorded with evidence, owner and acceptance criteria before it becomes a binding implementation setting.

## 14. Explicit non-goals

This design does not authorize:

- enabling Publisher/Worker in the current Logistics code immediately;
- claiming that an external central platform service already exists;
- adding Redis/Celery or another broker without measured need and approval;
- moving domain business rules into a generic platform workflow engine;
- replacing synchronous transactional domain services indiscriminately;
- promising exactly-once delivery;
- production deployment or readiness approval.

## 15. Source-level reconciliation findings — 2026-12-02 (LOG-758)

The repository review confirms a producer-side transactional foundation, but not an end-to-end event delivery path:

- Orders authorization create/revoke services are atomic; the authorization lifecycle event is recorded in the same transaction. Event identity is deterministic per authorization lifecycle version, and payload identity/hash fields are immutable through instance save guards.
- `VendorOrderFulfillmentOutboxEvent` contains delivery-state metadata (PENDING, LEASED, PUBLISHED, RETRY, QUARANTINED; attempt count; available time; lease token/expiry), but the reviewed source has no guarded transition service, atomic claim/reclaim implementation, acknowledgement service, retry classifier/backoff service or operator replay workflow. Metadata fields alone do not implement a Publisher.
- Logistics `receive_orders_fulfillment_event` provides durable, payload-hash-validated, idempotent Inbox receipt and duplicate logical-transition quarantine.
- `process_orders_fulfillment_inbox_event` is a transaction-scoped synchronous domain service. It is not a worker; its PROCESSING lease is intentionally scoped to the current DB transaction and is not a persistent claim/recovery lease.
- No application-source caller/transport adapter was found for `receive_orders_fulfillment_event` or `process_orders_fulfillment_inbox_event`. The reviewed tree contains no Logistics management command, Publisher, scheduled invocation or active broker integration.
- Inbox RETRY is a modeled state but the current consumer does not classify transient failures or schedule bounded retries. QUARANTINED and RECONCILIATION_REQUIRED are intentionally distinct; the latter requires Operations evidence/recovery and must not be auto-retried as a transient delivery failure.

**Status:** source-level contract reconciliation identified the missing execution/wiring layer. No Publisher, Worker, Scheduler, broker or runtime was activated by this review. Operational values (attempt ceiling, backoff, lease duration, batch size, polling cadence, scheduler timezone/missed-run policy) remain OPEN and must not be guessed.

## 15.2 Outbox lifecycle and internal dispatch implementation — 2026-12-02

Added `orders/outbox.py` with guarded status transitions, atomic `select_for_update(skip_locked=True)` claims, per-authorization lifecycle ordering, expired-lease reclamation, lease-token acknowledgement, caller-supplied retry scheduling and bounded-attempt quarantine. Direct/bulk delivery-state mutation is blocked by the Outbox model manager and save guard.

Added `logistics/integrations/dispatch.py` as the internal single-database adapter: validate exact Outbox lease, persist/deduplicate the Inbox receipt, invoke the synchronous Logistics domain Consumer, then acknowledge the Outbox event in the same transaction. A durable `RECONCILIATION_REQUIRED` or `QUARANTINED` outcome remains a domain/Operations state, not a transport retry. No broker, network endpoint, worker command or scheduler is activated.

Focused PostgreSQL run **46860859323** is pending for this implementation at the time of this update. Retry limits, delay, lease duration and batch size are required caller-supplied settings; no operational defaults have been chosen.

## 15.3 Outbox lifecycle and internal dispatch verification — 2026-12-02

Focused GitHub Actions run [46862843738](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46862843738) (run #115) passed on commit `d355fb9e12ff888182bf14659ef741ca2fa65972`. It completed dependency installation, Django system check, `makemigrations --check --dry-run` (`No changes detected`) and **131 selected Orders/Stores/Logistics tests** (`Ran 131 tests`, `OK`). The passing tests include ordered Outbox claims, expired-lease reclamation, stale-token rejection, bounded retry/quarantine, direct/bulk mutation guards and the transactional Outbox→Inbox→Consumer adapter. This is focused validation, not Full Suite.

## 15.4 One-shot worker command — IMPLEMENTED IN SOURCE / CI PENDING (2026-12-02)

Added `common/management/commands/dispatch_orders_outbox.py`. It processes one bounded batch and exits; batch size, lease duration, maximum attempts and retry delay are mandatory CLI arguments with no embedded operational defaults. Database failures schedule a bounded caller-configured retry; dispatch contract validation failures quarantine the Outbox event; unexpected failures leave the finite lease for safe expiry/reclaim. No loop, scheduler, daemon or production activation is included.

Focused workflow run **46863637933** is pending for this command and its failure-path tests.

## 15.5 One-shot worker command verification — 2026-12-02

Focused GitHub Actions run [46863637933](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46863637933) (run #117) passed on workflow commit `47cb79889e758ee3e6df772dab74e74f0f3399f5`: Django system check, `makemigrations --check --dry-run` (`No changes detected`) and **134 selected Orders/Stores/Logistics tests** (`Ran 134 tests`, `OK`). The worker command's one-batch success, database retry scheduling and contract-rejection quarantine tests passed. The command is one-shot only; no scheduler, daemon or production dispatch activation is configured.

## 15.6 Worker failure observability verification — 2026-12-02

The one-shot worker now exits non-zero after reporting unexpected dispatch exceptions, while leaving the current finite lease untouched for safe expiry/reclaim. Focused run [46864320734](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46864320734) (run #120) passed on test commit `046ef9c912fdfebf1c8825bfe78c07f12671695e`: Django system check, `makemigrations --check --dry-run` (`No changes detected`) and **135 selected Orders/Stores/Logistics tests** (`OK`). The unexpected-error exit/lease-preservation regression passed.


## 15.7 Linux deployment direction — systemd selected (2026-12-02)

The product owner confirmed Linux as the target server environment. The initial scheduling/supervision direction is a **systemd oneshot service + systemd timer**, subject to verifying that the chosen Linux distribution uses systemd.

The service will invoke the existing bounded Django management command `dispatch_orders_outbox` with explicit worker policy arguments and then exit. systemd owns process invocation and host-level supervision; PostgreSQL Outbox claim/lease state remains the durable work and concurrency authority. The worker must run under a dedicated non-root account, use absolute project/venv paths, and receive secrets only through deployment-managed configuration.

No unit has been installed, enabled or started. No production runtime is active. Project/venv paths, service account, secret injection, batch/lease/retry values, timer cadence, timezone, missed-run policy and alert routing remain deployment inputs. See `معماری/platform/SYSTEMD_SCHEDULER_DEPLOYMENT_CONTRACT.md`.

The systemd direction does not authorize a daemon loop, immediate restart loop, multiple uncoordinated timer definitions, or production dispatch. Database claim/lease correctness remains mandatory even when systemd serializes the same service unit.

## 15.8 systemd deployment artifacts and operational procedure — DRAFT (2026-12-02)

Added a non-installable `Type=oneshot` service example, a secret-free environment example, and a draft operator runbook. The service template requires replacement of all host-specific markers and all four explicit worker policy values; it deliberately does not choose timer cadence or install a timer unit. The actual environment file must remain outside Git.

The deployment contract now links these artifacts. No systemd host was available for parser/runtime validation, no timer/service was installed or enabled, and production dispatch remains inactive. Documentation-only changes; no application tests were run.

## 15.9 V1 Logistics Inbox retry ownership clarification — LOG-759 (2026-12-02)

The current Orders→Logistics adapter is a single-database atomic dispatch: Inbox receipt, synchronous domain Consumer and Outbox acknowledgement share one transaction. For this implementation, transient execution retry is owned by the producer-side Orders Outbox lifecycle. A database/unexpected exception that escapes dispatch rolls back the complete transaction; the Outbox worker schedules a bounded retry or recovers the finite lease. Idempotent Inbox receipt protects safe replay.

The Logistics Inbox RETRY status is modeled but is not an active V1 work queue and has no independent runner. PROCESSING is transaction-scoped. The current Consumer does not commit either state as durable pending work. QUARANTINED and RECONCILIATION_REQUIRED are durable terminal outcomes for transport acknowledgement, but retain distinct domain/operator semantics and are never automatically retried as transient failures.

Do not introduce a committed Inbox RETRY state or a second Inbox worker while the synchronous atomic boundary remains in force. If future architecture decouples receipt from domain processing, reopen the decision and define Inbox claim/lease, bounded retry, acknowledgement ordering, crash recovery and operator replay as a separate domain-owned workflow. Focused failure tests must prove rollback of receipt and Outbox acknowledgement on transient Consumer failure and safe replay of the same immutable event.

This clarification does not activate a Publisher, scheduler, broker, Inbox worker or production runtime.

## 15.10 LOG-759 focused failure-boundary verification (2026-12-02)

Focused run [46891729062](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46891729062) (run #121) passed on test commit `66e6415e650c53e009090a3ebb6a91a1daaaf36a`: Django system check, migration consistency (`No changes detected`) and **136 selected Orders/Stores/Logistics tests**. The added regression proves that a transient Consumer database exception rolls back Inbox receipt and the complete dispatch transaction; the one-shot Outbox worker schedules the same immutable event for retry and it can be reclaimed with the original payload hash. This is focused CI evidence, not Full Suite, deployment validation or production approval.


## 15.11 Per-event Outbox lease acquisition — LOG-760 (2026-12-02)

The one-shot worker now claims one eligible Outbox event immediately before dispatch, repeating up to the configured batch limit. It does not lease all events at the beginning of a sequential batch. This reduces the chance that later events' finite leases expire while they wait for earlier events to finish. The batch-size argument remains a hard upper bound on claims per invocation. A transient database failure schedules the configured retry and ends the current invocation to avoid immediately stressing the database; an unexpected exception leaves the finite lease for expiry/reclaim and also ends the invocation with a non-zero result.

Focused run [46892658530](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46892658530) (run #124) passed **136 selected Orders/Stores/Logistics tests**, Django system check and migration consistency (`No changes detected`) on commit `8070b9f6b156d7d85cc7b0249ebbfceecd300254`. This is focused evidence only; no Full Suite, systemd timer or production runtime was exercised.


## 15.12 Worker interruption and lease recovery boundary — LOG-761 (2026-12-02)

The current one-shot command has no cooperative SIGTERM drain handler and no lease heartbeat. Its safe interruption contract is transaction/lease based: termination after claim but before dispatch leaves a finite lease for expiry/reclaim; termination during dispatch rolls back the atomic Inbox/Consumer/Outbox-ack transaction; termination after commit leaves the Outbox PUBLISHED. Per-event claiming prevents later items in a sequential batch from aging before their dispatch begins.

The lease must be configured above the evidence-based maximum duration of one synchronous event dispatch with a safety margin. If it expires during a still-running dispatch, the newer token owns the Outbox; the old acknowledgement must fail and its enclosing dispatch transaction must roll back. The systemd service stop timeout must be reviewed against the same execution bound. Numeric values, heartbeat support and a cooperative signal handler remain unselected. This is not host validation or production activation.


## 15.13 Terminal reconciliation acknowledgement verification — LOG-759 (2026-12-02)

Run [46893988093](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46893988093) (run #126) passed **136 selected Orders/Stores/Logistics tests**, Django system check and migration consistency on commit `4493c938626d406241551199275dbb2b9bfc7950`. The accepted-assignment revocation test now traverses the actual Outbox→Inbox→Consumer adapter and verifies that the Inbox retains RECONCILIATION_REQUIRED while Outbox is durably acknowledged as PUBLISHED. This confirms transport delivery completion is distinct from domain reconciliation completion. Focused CI only; no Full Suite or production activation.


## 15.14 Lease expiry is an ownership boundary — LOG-762 (2026-12-02)

The Outbox transition guard now rejects a lease when its expiry timestamp is at or before the current operation time, even if no competing worker has reclaimed it yet. Token equality alone is insufficient. The guarded row-lock check applies to acknowledgement and other lease-owned transitions. If expiry occurs during the synchronous adapter's Inbox/Consumer transaction, the final acknowledgement fails and the complete transaction rolls back; a later claimant can recover the event.

Focused run [46895162847](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46895162847) (run #129) passed 138 selected tests, Django system check and migration consistency. New tests cover expiry before reclaim and rollback when expiry occurs during dispatch. This is not Full Suite or a multi-process concurrency acceptance test.


## 15.15 Competing PostgreSQL worker claim verification — LOG-763 (2026-12-02)

The focused PostgreSQL workflow explicitly runs a TransactionTestCase with two independent database connections synchronized to compete for one due Outbox event. Exactly one worker obtains the claim; the other obtains none; the event's attempt_count is incremented once. This validates the row-lock/skip-locked claim boundary at the integration-test level.

Run [46896539810](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46896539810) (run #132) passed **139 selected tests**, including the two-worker race, Django system check and migration consistency. Combined with LOG-762, expired tokens are rejected before reclaim and dispatch that crosses lease expiry rolls back atomically. This is focused CI evidence, not Full Suite, load testing, or production multi-host proof.


## 15.16 Worker handling after lease loss — LOG-764 (2026-12-02)

If dispatch returns a non-retryable contract ValidationError but the lease expires before quarantine is attempted, the quarantine transition rejects the now-expired token. The worker treats this as deferred ownership loss and does not overwrite the lease or status; finite expiry/reclaim remains the recovery path. This prevents an old worker from quarantining an event after its ownership window has ended.

Run [46897363795](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46897363795) (run #134) passed **140 selected tests**, including this regression and the two-connection PostgreSQL competing-claim test, plus Django system check and migration consistency. Focused CI only; not Full Suite or production acceptance.
