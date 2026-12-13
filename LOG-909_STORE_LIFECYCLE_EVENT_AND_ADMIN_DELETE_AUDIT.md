# LOG-909 — StoreLifecycleEvent and StoreAdmin deletion-path design audit

**Date:** 2026-12-13  
**Repository:** `reza-7367/LOGISTICS`  
**Baseline:** `main` at `0edeb3bfea030c4686dd152fc36f24dae8fbb679`  
**Scope:** read-only source inspection following LOG-907 and LOG-908.  
**Status:** design audit only; no implementation or runtime validation.

## 1. Executive findings

1. `Store` currently has `is_active` (admin approval) and `is_open` (manual order intake), but no `lifecycle_status` field or `StoreLifecycleEvent` model. LOG-906/907 are accepted design decisions, not implemented schema.
2. `StoreAdmin` is a standard `admin.ModelAdmin`. It does not override `delete_model()` or `delete_queryset()`, and it does not replace the default deletion action. Its current `list_editable` includes `is_active`; this remains the existing approval switch and must not become the lifecycle control.
3. Django Admin therefore still owns the ordinary single-object and bulk deletion flow. The future history guard must cover both entry points while preserving permissions, confirmation preview, Collector semantics, and audit logging.
4. The repository has an existing partial append-only event pattern in `StoreOrderReadiness`, but it is not a complete template for the stronger LOG-907 requirement: the shared queryset blocks `update()` and `delete()`; the model blocks instance update through `save()` and instance `delete()`; the inspected manager/queryset does not block `bulk_update()` or `bulk_create()`.
5. The event-retention policy after physical deletion of a Store with no VendorOrders remains a real design choice. A normal FK with CASCADE would erase its lifecycle events; PROTECT would prevent that Store deletion; SET_NULL plus immutable Store identity snapshots can preserve the event while allowing deletion.

## 2. Store lifecycle source state

The current `Store` model in `stores/models.py` defines:
- `is_active`: Boolean, default false, verbose meaning “approved by admin”;
- `is_open`: Boolean, default true, used as the manual open/closed intake control.

The inspected model does not yet define `lifecycle_status`, lifecycle choices, retirement metadata, or a lifecycle-event relation. No migration for the accepted lifecycle model exists in the reviewed baseline.

The current StoreAdmin exposes `is_active` in its changelist as `list_editable`. Once lifecycle status is implemented, lifecycle transitions should not be folded into that approval toggle. In particular, reactivation from RETIRED should not be a generic list-editable operation.

## 3. Existing append-only event precedent and gaps

`stores/models.py` defines `ImmutableStoreEventQuerySet` and uses it for `StoreOrderReadiness`:
- queryset `update()` and `delete()` raise ValidationError;
- model `save()` rejects updates to an existing event;
- model instance `delete()` raises ValidationError;
- event relations to Store, fulfillment authorization, and recording actor use PROTECT.

This is useful precedent, but the inspected queryset/manager does not override `bulk_update()` or `bulk_create()`. Queryset-level bulk operations can bypass model `save()`; therefore copying this pattern unchanged would not fully enforce append-only behavior. A StoreLifecycleEvent design should explicitly cover:
- queryset `update()`, `delete()`, and `bulk_update()`;
- manager/queryset `bulk_create()` if creation must pass through one authorized service;
- model instance update and delete;
- admin add/change/delete surfaces;
- database-level enforcement/permissions if protection against privileged SQL is required.

Application-level guards do not make a table tamper-proof against database owners or superusers. Do not describe the event history as absolutely immutable until database privileges/constraints are separately designed and validated.

## 4. StoreAdmin deletion surfaces

The inspected `StoreAdmin` (class begins at `stores/admin.py:106`) does not define:
- `delete_model(request, obj)`;
- `delete_queryset(request, queryset)`;
- a custom Store deletion action.

Consequently, the default Django Admin single-object delete and bulk delete-selected paths remain active. The future LOG-904-D1 guard must cover both:
- single deletion through the ModelAdmin single-object hook;
- bulk deletion through the ModelAdmin queryset hook.

Both should call one shared transaction-aware Store deletion service. The service must lock Store rows first, use the same database alias as the selected queryset/router, and check for **any** VendorOrder without filtering by status, payment state, or age. If one selected Store has history, the bulk operation must abort as a whole before Collector deletion. Stores with no VendorOrders should retain normal Collector and PROTECT behavior unless another retained audit record intentionally blocks deletion.

The exact Admin-facing failure/message mechanism must be checked against the pinned Django 6.1.3 behavior before implementation. A raw ValidationError or custom exception must not be allowed to become an unhandled 500 or bypass normal Admin logging/confirmation.

## 5. StoreLifecycleEvent retention and actor identity — unresolved schema decision

LOG-907-D1 accepts the event facts: previous status, new status, timestamp, actor reference, and reason. It does not yet settle the FK deletion behavior.

Three Store relation options have materially different semantics:

| Store FK behavior | Consequence |
|---|---|
| CASCADE | Deleting an otherwise eligible no-order Store also deletes lifecycle history. This conflicts with a strong long-term audit-retention goal. |
| PROTECT | Lifecycle history survives, but any Store with an event becomes physically undeletable, even if it has no VendorOrders. |
| SET_NULL + immutable Store identity snapshot | Event survives Store deletion while retaining the historical Store identity; allows physical deletion when other guards permit it. |

**Recommended direction for owner review:** nullable `store` FK with `SET_NULL`, plus immutable `store_id_snapshot` and appropriate historical identity fields (for example Store name/slug at event time). This preserves lifecycle evidence without silently widening the physical-deletion prohibition to every Store that ever changed lifecycle state.

Actor retention is a separate choice. A nullable actor FK with SET_NULL plus an immutable actor identifier/snapshot preserves attribution if a user is later removed, while PROTECT preserves the relation but may block user deletion. Avoid copying unnecessary personal data into snapshots; define the minimum stable audit identity and retention policy.

The event should be created through one lifecycle service in the same transaction as the Store status change. The service must lock Store first, validate the transition and permission (especially the exceptional RETIRED→ACTIVE transition), update the current status, and append the event atomically. The current Store field remains authoritative; event rows provide history.

## 6. Bulk-delete UX and acceptance contract

The owner-approved history invariant is all-or-nothing for bulk deletion:
- if any selected Store has any VendorOrder, delete none of the selected Stores;
- report which Store(s) are protected and direct the operator to suspend/retire them;
- otherwise run one Collector deletion for the selected queryset;
- retain standard confirmation preview, permission checks, deletion logs, and PROTECT behavior.

The implementation design still needs a concrete Django 6.1.3-compatible Admin response path for a rejected bulk operation. Do not silently skip protected rows and partially delete the rest.

## 7. Execution boundary and remaining gates

**Performed:** GitHub source reads only; inspection of Store model, StoreAdmin, existing StoreOrderReadiness event guard, and initial VendorOrder migration declaration.  
**Not performed:** application code/model/migration changes; tests; Django checks/commands; SQL; database connections; PostgreSQL catalog queries; workflow dispatch/run; production setting changes.

**Open before implementation:**
- approve or revise the recommended SET_NULL + identity-snapshot retention semantics for StoreLifecycleEvent;
- decide actor FK deletion/identity retention semantics;
- complete the exact Django 6.1.3 Admin error/message design;
- qualify deployed PostgreSQL isolation, database alias, transaction boundaries and FK semantics as recorded in LOG-908;
- reconcile the full lock graph, including payment finalization and Store deletion.

Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**. No code or runtime authorization is implied.


## 8. Owner decision update — LOG-910

The owner has accepted the Store lifecycle-event retention direction: nullable `StoreLifecycleEvent.store` FK with `on_delete=SET_NULL`, plus an immutable Store identity snapshot preserving at least the historical Store primary-key value. The exact additional snapshot fields remain open. This allows lifecycle events to survive permitted deletion of a Store with no VendorOrder history and does not change LOG-904-D1's prohibition on deleting any Store with any VendorOrder. See `LOG-910_ACCEPT_STORE_LIFECYCLE_EVENT_RETENTION.md`.

Actor FK/identity retention, complete append-only enforcement, exact Django 6.1.3 Admin bulk-rejection UX, and runtime transaction/FK/lock-graph qualification remain open. No implementation or runtime authorization is implied.
