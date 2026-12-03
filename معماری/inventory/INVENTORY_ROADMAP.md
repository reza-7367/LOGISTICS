# PinMarket — Inventory Architecture Roadmap
**Version:** 0.1 | **Status:** Planning baseline; implementation not started | **Date:** 2026-11-24

## Current status
- Inventory boundary is accepted in LOG-026 and LOG-193–202.
- Logical design has been discussed through stages 1–9 and consolidated in companion documents.
- Product.stock remains legacy source until controlled cutover.
- No Inventory Django app, schema, migration or cutover is claimed.
- B2C reservation follows LOG-194: pre-payment ACTIVE reservation with TTL and payment-state revalidation.

## Phases
| Phase | Scope | Exit criteria | Status |
|---|---|---|---|
| 0 | Read-only baseline audit | Stock consumers, schema, data, order states, backup/restore and PostgreSQL baseline recorded | Required |
| 1 | Domain/contract freeze | Architecture, ERD, state machines, authorization, events and conflicts reconciled | In progress |
| 2 | Inventory foundation | Item, Owner/Location, Balance, Transaction, Ledger and constraints | Not started |
| 3 | Reservation/concurrency | Reservation, Allocation, TTL, commit/release, idempotency, deterministic locks and PostgreSQL tests | Not started |
| 4 | Receiving/movement | ExpectedReceipt, GoodsReceipt, Hold, Adjustment, transfers and IN_TRANSIT reconciliation | Not started |
| 5 | Facilities/Fulfillment | Receiving, QA, picking, packing, staging and handover contracts | Not started |
| 6 | B2C/B2B/Procurement | Retail all-or-nothing, B2B phased supply by terms, PO receipt and source authorization | Not started |
| 7 | Traceability/returns | Lot, expiry, serial, recall, return quarantine and disposition | Not started |
| 8 | Finance integration | Valuation evidence, ownership-change evidence, accounting/reconciliation contract | Not started |
| 9 | Legacy migration/cutover | Snapshots, mapping ledger, opening balances, reconciliation, cutover and rollback proof | Not started |
| 10 | Hardening/operations | Load, security, observability, recovery, retention and runbooks | Not started |

## Hard gates
- Audit every Product.stock read/write path including forms, views, services, admin, tasks, signals, raw SQL, imports, templates, APIs and tests.
- Freeze physical ERD and exact precision, uniqueness, FK and authorization design.
- Verify isolated PostgreSQL backup/restore before migration.
- Prove no overselling, duplicate reservation, double issue, stale adjustment or loss of transit stock.
- Verify owner/facility/organization isolation and historical Order retention.
- No permanent dual-write. Each phase needs acceptance tests and rollback/recovery evidence.

## Early-release non-goals
No microservices or separate database by default; no Kafka/RabbitMQ by default (PostgreSQL Outbox + worker is sufficient initially); no automatic legal interpretation of consignment/title; no universal valuation/tax formula; no automatic PO from replenishment; no serial tracking for every category regardless of need.
