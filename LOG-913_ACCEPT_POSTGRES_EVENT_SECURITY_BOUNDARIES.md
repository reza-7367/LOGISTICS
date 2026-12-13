# LOG-913-D1 — Owner-approved PostgreSQL event security boundaries

**Date:** 2026-12-13  
**Repository:** reza-7367/LOGISTICS  
**Decision:** LOG-913-D1  
**Status:** ACCEPTED — design decision only; implementation remains separately gated.

## Context

LOG-912 defined the StoreLifecycleEvent model and append-only design. LOG-913 evaluated two remaining PostgreSQL security-boundary choices. The owner explicitly approved both recommendations on 2026-12-13.

## Decision A — event insertion trust boundary

1. The lifecycle transition service is the only supported application path for creating StoreLifecycleEvent records. It must continue to validate the actor, authorization, transition, reason, Store-first locking and atomic status/event write.
2. The non-owner PostgreSQL runtime role may retain direct INSERT privilege on the event table. A SECURITY DEFINER-only insertion function is not required in this phase.
3. Runtime role must not own the table and must not have table UPDATE/DELETE, schema-alteration, trigger-disable or migration-owner privileges. Separate runtime and migration/table-owner roles are preferred where feasible.
4. Ordinary app/Admin/API/management-command code must not bypass the lifecycle service.
5. **Accepted residual risk:** PostgreSQL cannot distinguish a legitimate service INSERT from a direct INSERT issued by malicious code holding the shared runtime credential. Compromise of the application process/runtime credential can therefore permit fabricated events. This phase does not protect against that threat.

## Decision B — narrow SET_NULL exception

1. The runtime role may update only live `store_id` and `actor_id` columns, with column-level UPDATE privileges only.
2. Each permitted live FK change is strictly non-NULL→NULL. Reassignment to another non-NULL FK value is prohibited.
3. All other event columns remain immutable: event PK, Store/actor identity snapshots, old/new status, reason and timestamp.
4. A database trigger must compare OLD/NEW and reject any mutation outside the narrow exception. ORM/model/queryset/Admin/API paths must reject unsupported caller-issued event mutation. Django Collector SET_NULL remains the supported application use of the exception.
5. **Accepted residual risk:** PostgreSQL sees SQL and database role, not the Python call stack. With the shared runtime role, it cannot prove that a non-NULL→NULL FK update originated from Django Collector. The runtime role can technically null a live FK early. This may remove live navigation but does not erase immutable snapshots or event facts.

## Security boundary and exclusions

The accepted design is not cryptographically tamper-proof and does not guarantee protection against a compromised runtime credential, table owner, migration role, database superuser or privileged operator. Those principals require separate operational controls, audit and monitoring.

This decision does not alter LOG-904-D1 through LOG-912 accepted policies. In particular, Store/actor SET_NULL retention and immutable event facts/snapshots remain required.

## Implementation and validation gates

This is a design decision only. It does **not** authorize:
- application code, models or service implementation;
- migrations, schema or trigger creation;
- tests, SQL, Django commands or database connections;
- workflow dispatch or runtime experiments.

Before implementation, separately qualify actual runtime/migration role separation, grants and ownership; deployed PostgreSQL version and effective settings; trigger privileges/behavior; exact Django 6.1.3 Collector SQL for Store and User deletion; transaction/rollback behavior; and disposable PostgreSQL tests. Document privacy, access, retention, monitoring and incident response. Reconcile the full Store-first lock graph.

**Physical Design Freeze: NO.**  
**Global Implementation Authorization: NO-GO.**
