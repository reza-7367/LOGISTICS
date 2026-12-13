# LOG-912 — StoreLifecycleEvent final model and enforcement design

**Date:** 2026-12-13  
**Repository:** reza-7367/LOGISTICS  
**Baseline:** current main when branch cloud/log-912-store-lifecycle-event-final-design was created  
**Scope:** documentation-only final design, based on LOG-904 through LOG-911 and a bounded re-read of current source.  
**Status:** detailed design recommendation; owner approval and implementation authorization remain separate gates.

## 1. Executive conclusion

This document consolidates the accepted owner decisions into one implementable target for StoreLifecycleEvent. It does not create the model or authorize implementation.

Recommended design:
- one append-only event row for each accepted lifecycle transition;
- immutable Store and actor identity snapshots, independent of nullable live foreign keys;
- SET_NULL for both live Store and actor relations, preserving event history when a permitted Store or user deletion occurs;
- one lifecycle transition service as the only supported application write path;
- all-or-nothing StoreAdmin bulk deletion, with a Store-first lock protocol and an any-VendorOrder retention guard;
- application and PostgreSQL protections that distinguish immutable event facts from the two live FK columns that may be nulled by Django's deletion Collector.

**Repository-specific privacy finding:** the custom accounts.User model defines USERNAME_FIELD as mobile, its compatibility username property returns the mobile number, and __str__ also returns mobile. Therefore the generic “username snapshot” wording in LOG-911 must not be implemented literally here. Never copy mobile or email into the audit snapshot. Use a non-contact display label: the user's non-empty full name at event time; if absent, use a neutral label such as “کاربر”. The historical actor PK remains the stable attribution key.

## 2. Binding decisions preserved

This design does not revise:

- **LOG-904-D1:** any Store with at least one VendorOrder, regardless of status, payment state or age, is not physically deletable.
- **LOG-906-D1:** is_active remains admin approval/publication; lifecycle is separate with exactly ACTIVE, SUSPENDED, RETIRED; is_open and weekly hours remain independent.
- **LOG-907-D1:** RETIRED is terminal for ordinary transitions; reactivation to ACTIVE requires exceptional authorization, a mandatory reason and actor attribution. Lifecycle history is recorded in StoreLifecycleEvent.
- **LOG-910-D1:** nullable Store FK with on_delete=SET_NULL; retain immutable Store identity snapshot including historical PK; permitted deletion of a no-order Store must not erase its lifecycle events.
- **LOG-911-D1:** nullable actor FK with on_delete=SET_NULL; retain historical actor PK and safe event-time display label; no email, phone/mobile, address or unrelated profile data. The lifecycle service is the only supported application insertion path. Ordinary update/delete and bulk-create bypasses are prohibited. FK-to-NULL is the only allowed post-insert mutation, and event facts/snapshots remain immutable.

All decisions above are design/policy decisions, not implementation authorization.

## 3. Exact model contract

### 3.1 Proposed fields

| Field | Proposed Django type / behavior | Contract |
|---|---|---|
| id | Default project AutoField/BigAutoField primary key | Immutable event identity. |
| store | ForeignKey(Store, null=True, blank=True, on_delete=SET_NULL, related_name="lifecycle_events") | Live relation only; may become NULL through Store deletion Collector. |
| store_pk_snapshot | CharField(max_length=128) | Required string form of Store PK captured at event time; never changes. |
| store_name_snapshot | CharField(max_length=200) | Store name at transition time; never changes. |
| store_slug_snapshot | SlugField(max_length=50) | Store slug at transition time; never changes. |
| previous_status | CharField(max_length=16, choices=Store lifecycle choices) | State observed under Store row lock immediately before transition. |
| new_status | CharField(max_length=16, choices=Store lifecycle choices) | State committed to Store by the same transaction. |
| actor | ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=SET_NULL, related_name="store_lifecycle_events") | Live relation only; may become NULL when account is deleted. |
| actor_pk_snapshot | CharField(max_length=128) | Required string form of actor PK at event time; never changes. |
| actor_label_snapshot | CharField(max_length=301) | Non-contact display label captured at event time; full name if present, otherwise neutral label “کاربر”. Never use the repository's username compatibility property because it exposes mobile. |
| reason | TextField() | Required, non-whitespace explanation for every transition; especially mandatory for RETIRED reactivation. |
| created_at | DateTimeField(auto_now_add=True) | Server-side event creation time; immutable. |

Snapshot PKs are strings intentionally: they preserve the historical identifier without coupling the audit record to a future database PK field type. Store name and slug are sufficient historical display identity for this design. Do not copy Store address, phone, owner contact details, logo bytes, or vendor/user profile data into the event.

No updated_at, mutable status field, duplicate retired_at, or editable current-state field belongs on the event. The authoritative current state remains Store.lifecycle_status; the event stream is history.

### 3.2 Indexes and ordering

- Add a composite B-tree index on (store_pk_snapshot, id) for historical lookup after store_id has been SET NULL.
- Retain the ordinary FK indexes on live store_id and actor_id.
- Do not add an actor snapshot index unless a concrete audit query requires it.
- Default history ordering should be created_at, id; consumers needing a stable per-Store sequence should use id as the tie-breaker. Timestamps alone are not a unique sequence.

### 3.3 Transition rules

The service must lock the Store row first, read the current status under that lock, verify caller authority and reason, update the Store and insert the event in one transaction. Reject stale caller-supplied previous_status; derive it from the locked row.

| From | To | Rule |
|---|---|---|
| ACTIVE | SUSPENDED | Ordinary authorized lifecycle transition; reason required. |
| ACTIVE | RETIRED | Ordinary authorized retirement; reason required. |
| SUSPENDED | ACTIVE | Ordinary authorized reactivation; reason required. |
| SUSPENDED | RETIRED | Ordinary authorized retirement; reason required. |
| RETIRED | ACTIVE | Exceptional permission only; mandatory reason and actor; separately attributable event. |
| RETIRED | SUSPENDED | Forbidden. |
| Any state | Same state | Reject/no-op; do not create an event. |

The exact permission codename/group wiring for exceptional reactivation remains an implementation detail, but it must not be a generic Store change permission or a list-editable field. No ordinary Admin form/API serializer may directly edit lifecycle_status.

## 4. Actor snapshot and privacy

The current custom User model defines USERNAME_FIELD = mobile; its username compatibility property returns a formatted mobile number, and __str__ also returns mobile. Consequently:

1. Never use str(actor), actor.username, actor.mobile, or actor.email for actor_label_snapshot.
2. Use actor.get_full_name().strip() only when non-empty.
3. Otherwise store the neutral label “کاربر”; actor_pk_snapshot preserves attribution without copying a login/contact identifier.
4. Do not store first/last name in separate fields; the single event-time label is the minimum human-readable display snapshot accepted by LOG-911-D1.
5. Restrict event-history visibility to authorized operational/admin roles and document retention, purpose limitation, access logging and privacy/deletion handling before production implementation.

The live actor FK is nullable solely to support account deletion. Account deletion must not delete or rewrite the event or either actor snapshot.

## 5. Append-only enforcement contract

### 5.1 Application/ORM layer

Implement a dedicated manager/queryset and model behavior with these rules:

- Existing event instance save() is rejected; instance delete() is rejected.
- QuerySet update(), delete(), and bulk_update() are rejected for ordinary callers.
- Ordinary bulk_create() is rejected. No public manager create()/model save(force_insert=True) path may bypass lifecycle validation.
- A private service-only insertion primitive is used after the Store transition has been validated and written in the same transaction.atomic(using=...).
- Admin event pages are read-only: no add/change/delete permissions, no delete-selected action, and no editable inline.
- No API serializer/viewset/endpoint exposes event create/update/delete.
- Corrections are new attributable events or compensating records; never rewrite an existing row.

A private Python capability/context flag is an accidental-misuse guard, not a security boundary against arbitrary code running in the same process. Database privileges/constraints must be evaluated separately.

### 5.2 Crucial Django SET_NULL behavior

Do not assume Django's on_delete=SET_NULL is automatically a PostgreSQL-native ON DELETE SET NULL constraint. Django's deletion Collector normally performs the SET_NULL operation itself as an UPDATE before deleting the referenced row. Therefore:

- a blanket ORM or database UPDATE prohibition can break the accepted Store/actor retention behavior;
- the permitted update surface must be limited to store_id and actor_id, each only from non-NULL to NULL;
- every snapshot and every other event fact must remain unchanged;
- no FK may be changed from NULL to a new non-NULL relation after event insertion.

The implementation must inspect the exact Django 6.1.3 Collector SQL path and test both Store and User deletion. Do not assume a PostgreSQL FK action will perform the nulling without an application-issued UPDATE.

### 5.3 PostgreSQL defense in depth

Preferred qualification target:

1. Use distinct migration/table-owner and application runtime roles where deployment permits.
2. Runtime role has SELECT and INSERT rights required by the approved event service, but no general table-level UPDATE or DELETE.
3. If Django Collector must null the two live FKs using the runtime connection, grant UPDATE only on store_id and actor_id columns, not on event facts/snapshots.
4. A BEFORE UPDATE trigger rejects any change to event facts/snapshots, rejects any FK change to a non-NULL value, and accepts only a non-NULL-to-NULL transition of one or both live FK columns.
5. Runtime role cannot own the table, disable triggers, alter schema, or assume the migration/table-owner role. Break-glass operations must be separately controlled and audited.

**Security limitation:** with the same database role, PostgreSQL cannot infer whether a permitted FK-to-NULL UPDATE was emitted by Django Collector or by another SQL statement. Column-level grants plus a trigger can guarantee “only live FK columns may be nulled; immutable facts cannot change”; they cannot prove the UPDATE was caused specifically by a deletion Collector. If that causal distinction is a hard requirement, a separately designed privileged database function/custom deletion integration is required before implementation. Do not claim stronger enforcement than the chosen mechanism provides.

The same issue exists for event insertion: if the runtime role has direct INSERT permission, database privileges alone cannot prove the row was inserted by the Python lifecycle service. A stored-procedure-only insert boundary (revoke direct INSERT and grant EXECUTE on a carefully validated SECURITY DEFINER function) is a possible stronger design, but requires a separate SQL/privilege design and explicit authorization. Until then, “service-only” is the supported application contract, not a guarantee against arbitrary SQL from the same runtime role.

## 6. StoreAdmin deletion design

### 6.1 Single deletion

Both Admin single and bulk deletion must call one shared deletion service. Single deletion:

1. preserve standard Django Admin permission and confirmation checks;
2. enter transaction.atomic(using=the queryset/router alias);
3. re-fetch Store by PK on that alias and acquire select_for_update() before child/history queries;
4. check for any VendorOrder on the same alias, without status/payment/date filters;
5. if any exists, perform no Collector deletion and present a controlled Admin error explaining that the Store must be suspended/retired;
6. otherwise run the normal Django Collector so existing PROTECT behavior and deletion logs are preserved; the Collector SET_NULL update must retain lifecycle events.

### 6.2 Bulk deletion

Bulk deletion is all-or-nothing:

1. preserve permission checks and a confirmation preview;
2. capture selected PKs from the authorized queryset;
3. lock all selected Store rows in ascending PK order in one transaction;
4. verify every selected row still exists and remains inside the authorized queryset;
5. query all VendorOrders for the selected IDs;
6. if one or more Stores have any VendorOrder, delete none; report the protected Store identities and direct operators to suspend/retire them;
7. only when none have history, run one Collector deletion for the selected queryset.

Do not partially delete eligible rows and skip protected rows. Do not replace the standard preview with an unreviewed shortcut.

### 6.3 Django 6.1.3 Admin response remains a qualification gate

Current StoreAdmin has no delete_model() or delete_queryset() override, and is_active is currently list-editable. The implementation must keep is_active as approval only and must not make lifecycle status list-editable.

A controlled rejection must return a visible Admin message and safe redirect, not an uncaught 500 and not a misleading “successfully deleted” message. The exact hook design must be verified against pinned Django 6.1.3 source and focused tests. Likely implementation shape: a guarded single-delete response path plus a custom delete-selected action preserving Django's confirmation template/preview and reporting all-or-nothing rejection. Do not assume that merely returning from delete_queryset() suppresses Django's built-in success message.

## 7. Store-first lock and history-race contract

- All supported Store lifecycle transitions and Store deletion paths lock Store first with SELECT FOR UPDATE.
- Multi-Store Checkout and bulk deletion lock every involved Store in ascending PK order before processing any Store.
- Checkout must acquire Store locks before optional UserAddress, parent Order, VendorOrder or OrderItem writes, then revalidate approval, lifecycle ACTIVE, is_open, hours and relevant product/checkout predicates on locked rows.
- Deletion must lock Store before checking for any VendorOrder and before Collector work.
- The source audit found the explicit VendorOrder writer in orders/views.py; payment finalization also has a distinct Order/VendorOrder/Store lock path and must remain in the full lock-graph review.
- Effective deployed PostgreSQL isolation, database alias, outer/nested transaction boundaries, connection proxy/pool behavior and FK semantics are not yet qualified. Under READ COMMITTED, a fresh post-lock history query can observe a just-committed VendorOrder; under REPEATABLE READ a transaction-wide stale snapshot may remain. Do not freeze or implement the existence-check protocol until the deployed isolation contract is evidenced or an alternative serialization design is accepted.
- The exact LOG-901 C3 proof is limited to its tested Admin Collector / add_store_member interleaving. It does not prove all Store deletion paths deadlock.

## 8. Required focused acceptance tests before implementation can be considered complete

A separately authorized implementation/test slice must cover at least:

1. Every allowed transition and every forbidden transition, including RETIRED reactivation permission and mandatory reason.
2. Store status update and event insertion commit/rollback atomically.
3. Actor full-name snapshot; missing-name neutral fallback; assert mobile/email never appear in event columns.
4. Store PK/name/slug snapshots remain after permitted Store deletion and live store_id becomes NULL.
5. Actor PK/label snapshots remain after User deletion and live actor_id becomes NULL.
6. Existing event instance save/delete and queryset update/delete/bulk_update are rejected.
7. Ordinary bulk_create/direct create cannot bypass the service contract.
8. Admin and API add/change/delete surfaces are unavailable.
9. Django 6.1.3 Collector can perform only the allowed FK-to-NULL changes; all event facts remain unchanged.
10. PostgreSQL runtime-role grants/trigger behavior: fact/snapshot update rejected; FK non-NULL reassignment rejected; FK-to-NULL accepted; table ownership/trigger bypass unavailable to runtime role.
11. StoreAdmin single delete rejects every Store with any VendorOrder.
12. StoreAdmin bulk deletion rejects the entire selection if any selected Store has history; no partial deletion and no misleading success message.
13. A no-order Store can be deleted when other PROTECT dependencies permit it, and its lifecycle event remains.
14. Checkout/delete lock-winner cases, multi-Store ordering, effective isolation and rollback/cleanup behavior.
15. Existing VendorOrder processing and authorized Store management remain available after SUSPENDED/RETIRED.

Runtime PostgreSQL qualification requires separate explicit authorization. This document does not authorize tests, SQL, Django commands, migrations or workflow execution.

## 9. Remaining design/qualification gates

1. Owner review of this exact model/snapshot contract, especially Store name/slug snapshots and the safe actor-label rule.
2. Decide whether the stronger stored-procedure-only INSERT boundary is required, or whether the accepted service-only application contract plus runtime-role controls is sufficient.
3. Confirm whether FK-to-NULL is permitted as a narrow live-reference mutation even though PostgreSQL cannot distinguish Collector cause under the same runtime role; if not, design a controlled deletion integration.
4. Qualify Django 6.1.3 Admin rejection/confirmation behavior with tests before implementation.
5. Establish effective deployed PostgreSQL isolation, alias and transaction/pooling semantics; reconcile the complete Checkout/payment/membership/deletion lock graph.
6. Inventory all supported Store deletion and VendorOrder writer paths again immediately before implementation.

## 10. Execution boundary and project gates

This is documentation-only. No application code, models, migrations, tests, SQL, Django commands, database connections, PostgreSQL catalog queries, production settings, workflow dispatch or runtime experiments were changed or run.

- C3/S.2: **PROVEN CANDIDATE CYCLE — REMEDIATION DESIGN REQUIRED**, exact LOG-901 Run #5 schedule only.
- C4/S.3: **DEFERRED**.
- O1: **PARTIALLY MAPPED / OPEN**.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.

LOG-904-D1 through LOG-911-D1 remain binding. LOG-912 is a detailed design recommendation, not a new owner decision and not implementation authorization.


## 11. LOG-913 — Resolution proposal for the two PostgreSQL security boundaries (2026-12-13)

LOG-913 recommends retaining the lifecycle service as the only supported application insertion path, with a non-owner runtime DB role allowed SELECT/INSERT but not table UPDATE/DELETE. A SECURITY DEFINER-only insert function is not selected for this phase because a shared application DB credential cannot independently authenticate the human actor; it would add privileged SQL complexity without replacing application authorization. This leaves an explicit trust boundary: compromise of the runtime credential can issue direct INSERT.

LOG-913 also recommends accepting the narrow FK exception: runtime may null only live `store_id` or `actor_id`, each only non-NULL→NULL. Column-level grants and a trigger protect every other event fact and reject FK reassignment to a non-NULL value. The known residual is explicit: PostgreSQL cannot distinguish Collector-originated nulling from direct SQL by the same runtime role, so premature FK nulling remains technically possible. Immutable snapshots preserve durable audit identity.

These are recommendations pending owner acceptance, not new binding decisions. See [LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md](LOG-913_POSTGRES_EVENT_SECURITY_BOUNDARY_DECISIONS.md). No code, tests, SQL, migrations, DB connection or workflow was executed.
