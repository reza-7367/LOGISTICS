> **LATEST LOG-912 CHECKPOINT — 2026-12-13:** Detailed StoreLifecycleEvent model/enforcement design prepared in [LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md](LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md). Defines Store/actor snapshots, privacy-safe actor label (never mobile/email), transition matrix, append-only ORM/PostgreSQL boundaries, SET_NULL Collector nuance, StoreAdmin all-or-nothing deletion and outstanding isolation/Admin qualification. Documentation only; no code, migration, tests, SQL, Django command, database connection or workflow run. Physical Design Freeze NO; Global Implementation Authorization NO-GO.

# LOG-911 — StoreLifecycleEvent actor retention and append-only enforcement design

**Date:** 2026-12-13  
**Repository:** `reza-7367/LOGISTICS`  
**Baseline:** `main` after LOG-910  
**Status:** owner-approved design decision (LOG-911-D1); documentation only. Implementation remains separately gated.

## 1. Purpose and boundary

LOG-910 accepted a nullable `StoreLifecycleEvent.store` FK with `on_delete=SET_NULL` and an immutable Store identity snapshot. This document resolves the next design questions as recommendations: how to retain actor attribution after account deletion, and how to prevent ordinary application paths from rewriting or deleting lifecycle history.

This is not an accepted owner policy and does not authorize implementation. The recommendations below must be reviewed before model/migration design is frozen.

## 2. Recommended actor-retention policy

Use a nullable actor FK with `on_delete=SET_NULL`, paired with immutable actor identity snapshots captured when the event is written.

Recommended minimum fields:
- `actor_id_snapshot`: the historical primary-key value serialized as text, independent of the live FK;
- `actor_label_snapshot`: the actor's username or stable administrative display identifier at event time, not an email address;
- nullable `actor` FK using `SET_NULL`.

The event must retain the snapshot after the User row is deleted or the account is otherwise removed. Account deletion must not be blocked merely because the user performed a lifecycle transition. A NULL live FK means the account no longer exists; it must not erase or rewrite the historical attribution.

Do not snapshot email, phone, address, authentication identifiers, or unrelated profile data. Treat the actor label as retained personal data: document its purpose, access controls, retention period and applicable deletion/privacy process before implementation. If the project requires a stricter data-minimization policy, the minimum fallback is the historical actor PK plus a non-reversible internal audit identifier; this is less human-readable and must be explicitly accepted.

The actor FK and Store FK are separate relationships and must not be conflated. The event should retain both identity snapshots even when either live relation becomes NULL.

## 3. Append-only enforcement model

The guarantee should be stated precisely: lifecycle events are append-only through supported application paths, with database-level defense in depth where deployment privileges permit. Do not claim absolute immutability against database owners, superusers, backups being rewritten, or privileged operators.

### 3.1 Supported application write path

- Only the lifecycle transition service creates a lifecycle event.
- The service performs authorization, validates the old/new state, locks the Store first, updates the authoritative lifecycle state, and inserts the event in the same transaction.
- Normal Admin and API surfaces are read-only for existing events; no ordinary add/change/delete controls should be exposed.
- No application workflow may edit or delete an existing event to “correct” history. Corrections must be represented by a new, separately attributable event or an explicit compensating record.

### 3.2 ORM-level protections

The detailed implementation should cover all ordinary Django mutation paths, not only the precedent in `StoreOrderReadiness`:
- reject instance updates in `save()` and reject instance `delete()`;
- reject queryset `update()`, `delete()`, and `bulk_update()`;
- reject or tightly constrain `bulk_create()` so callers cannot bypass lifecycle transition validation and event creation rules;
- prevent Admin add/change/delete and ensure API serializers/viewsets expose no mutation route;
- inspect alternate managers, raw queryset paths, Collector behavior and any internal maintenance commands.

A critical interaction must be handled deliberately: LOG-910 requires `StoreLifecycleEvent.store` to use `SET_NULL`. Django's deletion Collector must update the event's Store FK to NULL when an otherwise deletable Store is removed. A blanket ORM update prohibition would break that accepted retention behavior. The implementation must provide a narrowly scoped, tested allowance for the referential nulling operation while keeping all audit facts and snapshots immutable. The same issue applies to actor FK nulling if User deletion is allowed. Do not implement a broad “allow updates to FK fields” escape hatch.

`bulk_create()` does not mutate prior rows, but it can create fabricated or transition-inconsistent events outside the lifecycle service. The preferred policy is to prohibit ordinary bulk creation and route all event insertion through the transition service. If a framework/internal path needs bulk insertion, it must be narrowly private and separately validated.

### 3.3 Database-level defense in depth

Before implementation, qualify whether the deployed runtime database role can be separated from the migration/table-owner role. Prefer a runtime role that can SELECT and INSERT lifecycle events but cannot issue ordinary UPDATE or DELETE, with migrations performed by a separate owner role.

Because `SET_NULL` requires referential FK nulling, a blanket row-level trigger that rejects every UPDATE is incompatible unless it explicitly permits only the FK-to-NULL referential transition while rejecting changes to event facts and identity snapshots. Trigger semantics, FK actions, permissions and Django Collector behavior must be tested together on the supported PostgreSQL version. Do not assume a trigger or GRANT design is correct without that qualification.

Database owners and superusers can bypass ordinary runtime restrictions. The documented guarantee must identify the threat boundary and operational break-glass/audit procedure.

## 4. Event facts that must remain immutable

At minimum, after insertion the following must not change:
- previous lifecycle status and new lifecycle status;
- event timestamp;
- actor identity snapshot;
- Store identity snapshot;
- reason and transition metadata.

The live `store_id` and `actor_id` may transition from a valid FK value to NULL only as a consequence of the accepted SET_NULL retention behavior. No other change to those FK values should be treated as an ordinary edit.

## 5. Required tests and qualification before implementation approval

A future implementation proposal must include tests proving:
1. lifecycle state change and event insert commit or roll back atomically;
2. direct instance save/update/delete are rejected;
3. queryset update/delete and bulk_update are rejected;
4. ordinary bulk_create cannot bypass the service contract;
5. Admin and API mutation paths are unavailable;
6. deleting an eligible no-order Store preserves its event, nulls only `store_id`, and leaves every snapshot/fact unchanged;
7. deleting an actor account preserves the event, nulls only `actor_id`, and leaves actor snapshot/facts unchanged;
8. the Store with any VendorOrder remains undeletable under LOG-904-D1;
9. runtime-role permissions and any trigger allow the required FK nulling while rejecting changes to audit facts;
10. failure at any point rolls back the status change and event insert together.

Tests must include Django 6.1.3 Collector behavior and the actual supported PostgreSQL version/role arrangement. Runtime qualification requires separate explicit authorization.

## 6. Accepted owner decision — LOG-911-D1 (2026-12-13)

The owner accepted the following design decisions:

- **Actor FK and account deletion:** `StoreLifecycleEvent.actor` is nullable and uses `on_delete=SET_NULL`. Deleting a user account must not be blocked by lifecycle history, and must not delete the event.
- **Actor identity snapshot:** retain the historical actor primary-key value and the username/stable display label as they were at event time. Do not retain email, phone, address, authentication identifiers, or unrelated profile data. The display label is retained personal data; implementation must document purpose, access control, retention and applicable privacy/deletion handling.
- **Single supported insertion path:** the lifecycle transition service is the only supported application path for creating events. Ordinary application, Admin and API paths must not edit or delete existing events. Ordinary `bulk_create` must not bypass service validation.
- **Append-only protections:** cover instance save/delete, queryset update/delete, bulk_update, bulk_create, Admin and API surfaces. Corrections are represented by a new attributable event/compensating record, never by rewriting history.
- **SET_NULL compatibility:** permit only the narrowly scoped Store/actor FK-to-NULL referential transition required by the accepted SET_NULL relationships; all event facts and identity snapshots remain immutable. No broad FK-update exemption is allowed.
- **Database defense in depth:** use separate runtime and migration/table-owner roles where feasible. Qualify PostgreSQL grants, trigger behavior, FK actions and Django Collector interaction together. The guarantee is not absolute against database owners/superusers or privileged operators.

This is a design decision only. It does not authorize implementation, model changes, migrations, tests, SQL, Django commands, database connections, workflow dispatch or runtime validation. Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**.

## 7. Execution boundary and project gates

This is a documentation-only proposal. No application code, models, migrations, tests, SQL, Django commands, database connections, PostgreSQL catalog queries, production settings, workflow dispatch, or runtime experiments were changed or run.

LOG-904-D1 remains binding: any Store with any VendorOrder cannot be physically deleted. LOG-906/907 lifecycle decisions and LOG-910 Store-event retention decision remain accepted. LOG-901 C3/S.2 proof applies only to its exact Run #5 schedule. C4/S.3 remains deferred; O1 remains partially mapped/open. Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**.


## 8. LOG-912 — Repository-specific actor snapshot and enforcement refinement (2026-12-13)

LOG-912 refines the generic actor-label recommendation against the actual custom User source. accounts.User has USERNAME_FIELD = mobile, username compatibility property returns mobile, and __str__ returns mobile. Therefore never snapshot actor.username, str(actor), mobile or email. Use the event-time non-empty full name; if absent, use neutral “کاربر”. Retain actor_pk_snapshot separately. This avoids copying the login/contact identifier into lifecycle history while satisfying LOG-911-D1's stable attribution requirement.

LOG-912 also specifies the Store snapshot as historical PK, name and slug; details the transition matrix; and explains that Django Collector performs SET_NULL as an UPDATE. Only the live FK columns may be nulled; all event facts and snapshots remain immutable. A same-role PostgreSQL UPDATE cannot be proven to originate specifically from Collector, and direct INSERT permission cannot prove Python service origin. Stronger database-function-only insertion remains an explicit design option, not an implemented control.

See [LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md](LOG-912_STORE_LIFECYCLE_EVENT_FINAL_MODEL_AND_ENFORCEMENT_DESIGN.md). No code, tests, SQL, migrations, Django commands, database connection or workflow was run.
