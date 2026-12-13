# LOG-910 — Accepted StoreLifecycleEvent retention semantics

**Date:** 2026-12-13  
**Repository:** `reza-7367/LOGISTICS`  
**Decision type:** owner-approved architecture decision  
**Status:** accepted; documentation only.

## Owner decision

The owner accepted the recommendation that Store lifecycle events survive permitted physical deletion of a Store that has no VendorOrder history.

The accepted relationship/retention semantics are:

1. `StoreLifecycleEvent.store` will be a nullable foreign key using `on_delete=SET_NULL`.
2. Each event will retain an immutable snapshot of the Store identity sufficient to identify the historical subject after the FK becomes NULL. At minimum, the schema design must preserve the Store's historical primary-key value; the exact additional identity fields (such as name/slug) remain to be finalized during detailed model design.
3. Deleting a Store with no VendorOrder history may null the FK while preserving its lifecycle events.
4. This does **not** weaken LOG-904-D1: a Store with any VendorOrder, regardless of status, payment state, or age, must not be physically deleted.
5. The event remains append-only through ordinary application paths. The detailed ORM guards, admin/API surfaces, database permissions and threat model remain to be designed; this decision does not claim protection against privileged database operators.

## Transactional lifecycle write contract

A lifecycle transition service must, in one transaction:
- lock the Store row first;
- authorize and validate the transition;
- update the authoritative `Store.lifecycle_status`;
- append the corresponding event with the immutable identity snapshot, actor, timestamp, and reason.

The exceptional `RETIRED` → `ACTIVE` transition still requires special authorization, a mandatory reason, and actor attribution as accepted in LOG-907-D1.

## Still open

- Actor FK deletion behavior and minimum actor identity snapshot/retention.
- Exact Store snapshot fields beyond the historical PK.
- Complete append-only enforcement, including bulk ORM operations and admin/API surfaces.
- Django 6.1.3-compatible all-or-nothing StoreAdmin bulk-delete rejection UX.
- Runtime qualification of deployed PostgreSQL isolation, database alias, transaction boundaries, FK semantics, and the complete lock graph.
- Physical implementation and migration plan.

## Execution boundary

This decision authorizes documentation only. No application code, models, migrations, tests, SQL, Django commands, database connections, production settings, workflow dispatch, or runtime experiments were changed or run. Implementation and runtime validation require separate explicit authorization.

Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**.
