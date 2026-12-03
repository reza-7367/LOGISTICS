# PinMarket Central Infrastructure Applications — Reference List

> This document records the central PinMarket infrastructure/application boundaries identified during the Logistics V1 architecture review.
> It does **not** mean that all items must be implemented immediately or as separate deployable applications.

## 1. Central platform applications/services

| # | Application / Service | Primary responsibility | Logistics V1 |
|---|---|---|---|
| 1 | Identity & Access Service | Identity, authentication, sessions, MFA, central user access | Dependency |
| 2 | Notification Service | Push/SMS/email notification delivery and device/channel management | Dependency |
| 3 | Communication Service | Call routing/masking and communication infrastructure | Dependency |
| 4 | Geo / Maps Service | Shared maps, geocoding, location infrastructure and provider integration | Dependency |
| 5 | File / Object Storage Service | Central secure file/object storage and access control | Dependency |
| 6 | Payment / Settlement Platform | Payment infrastructure, gateway integration and settlement primitives | Dependency |
| 7 | Messaging / Event Platform | Message transport, event envelope, durable dispatch, delivery/retry and consumer deduplication | Shared platform capability; V1 design baseline defined, runtime not implemented |
| 8 | Background Job / Scheduler Platform | Durable asynchronous execution, scheduled invocation, retries, leases and execution control | Shared platform capability; V1 design baseline defined, runtime not implemented |
| 9 | Observability Platform | Central logs, metrics, tracing, monitoring and alerting | Platform dependency; planned separately |
| 10 | API Gateway / Edge Platform | API ingress, routing, rate limiting and common edge security | Platform dependency; planned separately |

## 2. Shared infrastructure capabilities

These are important platform capabilities, but they should not automatically be treated as separate business applications:

- Configuration Management
- Secrets Management
- Feature Flag Management
- Cache Infrastructure
- Search Infrastructure
- Security / Threat Detection Platform
- CI/CD and Release Infrastructure

These may be implemented by existing infrastructure products or shared platform components rather than custom PinMarket applications.

## 3. Ownership rule

Central infrastructure owns the **shared technical capability**.

The domain that uses the capability owns its **business rules, domain events, policies, and operational decisions**.

For Logistics this means, for example:

- Notification Service sends; Logistics decides what notification is required.
- Geo/Maps Service provides shared location capability; Logistics owns courier assignment and routing rules.
- Payment Platform processes payment/settlement primitives; Logistics owns delivery-fee and courier-commission calculations.
- Messaging Platform transports events; Logistics owns Logistics domain events.
- Background Job Platform executes jobs; Logistics owns the job's business logic.

## 4. Scope rule

No item in this document is a commitment to build a custom standalone application now.

Before implementation, each capability must be classified as:

1. existing PinMarket platform capability,
2. shared platform project to be built later,
3. external managed service,
4. reusable infrastructure component,
5. or out of scope for Logistics V1.

The Logistics V1 implementation must not recreate central PinMarket infrastructure locally.

## 5. Messaging and Background Execution — current baseline

The platform-wide technical direction is recorded in:

- [Messaging, Event Processing & Background Jobs Architecture](MESSAGING_EVENT_AND_BACKGROUND_JOBS_ARCHITECTURE.md)
- [Technical Baseline — Django/PostgreSQL implementation choices](Technical-Baseline-English.md), especially the approved modular-monolith baseline and the initial PostgreSQL Outbox + retry-safe Django management-command worker / scheduled-process recommendation.
- [Django/PostgreSQL Implementation Architecture v1](DJANGO_POSTGRES_IMPLEMENTATION_ARCHITECTURE_v1.md), Section 10.

The current V1 direction is a PostgreSQL-backed transactional Outbox, durable consumer Inbox where required, a separately operated retry-safe Django management-command worker, and an explicit scheduled invocation. The dispatch interface must remain transport-neutral.

Redis, Celery and an external broker are not V1 prerequisites and have not been selected. This is an architectural implementation direction, not proof of a deployed Publisher, Worker or Scheduler. Runtime deployment, operational policies, observability and recovery acceptance remain separate gates.

The central capability must be implemented once and reused by domains. Logistics must not activate a local competing Publisher or Worker.