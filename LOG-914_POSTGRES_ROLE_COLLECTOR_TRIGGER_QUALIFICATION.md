# LOG-914 — PostgreSQL role, Django Collector and StoreLifecycleEvent trigger qualification

**Date:** 2026-12-13  
**Repository:** reza-7367/LOGISTICS  
**Baseline:** `main` at `a9781518e77912fb6f1a811378299d2d78190016`  
**Scope:** read-only source qualification and implementation-readiness design for LOG-913-D1.  
**Status:** STATIC QUALIFICATION COMPLETE; implementation remains blocked by environment qualification and separate authorization.

## 1. Executive conclusion

The accepted LOG-913-D1 design is technically compatible in principle with Django 6.1.3's standard `on_delete=SET_NULL` Collector path, provided the event table uses a row-level PostgreSQL `BEFORE UPDATE` trigger that allows only the two narrowly approved live-FK transitions and rejects every other row mutation.

The most important source-level finding is that Django 6.1.3 does **not** translate ordinary `on_delete=SET_NULL` into a native PostgreSQL `ON DELETE SET NULL` constraint. It schedules a Collector field update and executes SQL `UPDATE` before deleting the parent. Therefore the proposed trigger must accept that exact UPDATE shape. The existing model/manager immutability design must also account for the fact that Collector obtains related rows through the model's `_base_manager` and invokes its `QuerySet.update()` for the lazy-queryset path.

The repository is **not ready for implementation yet**:
- `StoreLifecycleEvent` and the Store lifecycle fields do not exist in current application models.
- `FreshMarket/settings.py` has one PostGIS `default` database connection and currently defaults `DB_USER` to `postgres` if the environment variable is absent. This is not an acceptable fail-closed production runtime-role configuration.
- Effective production DB role, memberships, table/schema ownership, grants, PostgreSQL version/settings, transaction isolation and connection-pool behavior have not been inspected.
- StoreAdmin still inherits Django's default single/bulk deletion behavior; the accepted Store-first deletion and VendorOrder-retention rules are not implemented.
- Checkout still creates VendorOrder rows without first acquiring the accepted Store-first lock protocol.

No application code, models, migrations, tests, SQL, Django commands, database connections, catalog queries, workflow dispatch or runtime experiments were performed.

## 2. Source baseline and exact findings

### 2.1 Repository versions and database configuration

The repository pins:
- Django **6.1.3** (`requirements.txt`, blob `ffe58384c6589147ecaf09e4c26c22e0097398e0`).
- psycopg **3.3.8**.
- PostGIS Django backend on the single `default` alias (`FreshMarket/settings.py`, blob `37453289d19012ff7fad4de96e5fe6f46a181da5`).

The reviewed settings file contains no `DATABASE_ROUTERS`, `ATOMIC_REQUESTS` or explicit transaction-isolation setting. Its connection `USER` is read as `os.environ.get('DB_USER', 'postgres')`. That fallback means a missing environment variable silently selects the conventional superuser name; whether the deployed environment overrides it is unknown. Before production rollout, the runtime DB identity must be explicit and least-privileged, and configuration must fail closed if it is missing. Do not infer the effective production role from this source file alone.

### 2.2 Event model and current lifecycle implementation

A source scan of `stores/models.py` confirms there is currently no `StoreLifecycleEvent`, no `Store.lifecycle_status`, and no implemented lifecycle service. The LOG-912 field contract and LOG-913-D1 security boundary remain design decisions only.

Current relevant relations:
- `StoreMembership.store` uses `on_delete=CASCADE`; `StoreMembership.user` uses `PROTECT` (`stores/models.py`, blob `326ae776a51c46207907ad2e1825050a73669086`).
- `VendorOrder.store` uses `on_delete=CASCADE`; VendorOrder items and status logs also cascade (`orders/models.py`, blob `c22700a6fd321ccb7b8e4da3d08f256614ee564e`).
- Store's Vendor relation uses `PROTECT`.

The existing StoreAdmin class in `stores/admin.py` (blob `85bea19547ea10c111408abad7067aaae56f06c5`) has no `delete_model()` or `delete_queryset()` override. It therefore still uses Django's normal Admin deletion flow. The lifecycle/retention implementation must replace neither confirmation nor permission checks and must add the agreed Store-first, VendorOrder-history gate to both single and bulk deletion.

The current checkout path in `orders/views.py` (blob `15313bb5892f185fef0123410f17c1ce60a570cf`) creates `VendorOrder` inside `transaction.atomic()` but does not explicitly lock all involved Stores first. This remains a separate required prerequisite from LOG-905/LOG-908; the event-trigger work must not be treated as resolving the Store-delete/order-creation race.

### 2.3 Django 6.1.3 Collector implementation

The exact upstream source was inspected at the immutable Django tag `6.1.3`:
`django/db/models/deletion.py`, source commit/blob `c42c7e9861da7ebc99dcfb15dbb2f3dda50cdfee`.

Relevant behavior:
1. `SET_NULL(collector, field, sub_objs, using)` calls `collector.add_field_update(field, None, sub_objs)`.
2. `Collector.related_objects()` obtains the related queryset through `related_model._base_manager.using(self.using)`.
3. During `Collector.delete()`, scheduled field updates are applied before parent-row deletes. For lazy querysets, Django combines the querysets and calls `combined_updates.update(**{field.name: value})`; for materialized objects it uses `UpdateQuery.update_batch()`.
4. The general Collector delete path runs inside `transaction.atomic(using=self.using, savepoint=False)`; when an outer transaction exists, it joins that transaction.
5. `QuerySet.delete()` constructs the Collector using the queryset's database alias. The `SET_NULL` update and parent deletion therefore use the same Collector alias and transaction.

Consequences for the proposed event FKs:
- Deleting a Store should first issue an UPDATE setting matching `StoreLifecycleEvent.store_id` values to NULL, then delete the Store. Deleting a User should do the equivalent for `actor_id`.
- A PostgreSQL row-level `BEFORE UPDATE` trigger on the event table will see these Collector-issued updates.
- The trigger must be defined for **all UPDATE statements**, not only `UPDATE OF store_id, actor_id`, because it must also reject a statement that attempts to change an immutable field in the same statement.
- The trigger must permit only a live FK changing from non-NULL to NULL; it must reject FK reassignment to another non-NULL value and any simultaneous mutation of event facts or snapshots.
- The Collector update happens before the parent DELETE, but both are in the same transaction. If a later Collector operation or signal fails and the transaction rolls back, the FK nulling and parent deletion should both roll back. This must be tested with the exact app models and transaction boundaries.

### 2.4 Important ORM-manager interaction

The Collector does not necessarily use the event model's default `objects` manager for related-object discovery. It explicitly uses `_base_manager`. Its lazy SET_NULL path then calls `QuerySet.update()` on that base-manager queryset.

Therefore:
- A blanket `QuerySet.update()` prohibition on the manager used as `_base_manager` can break legitimate Store/User deletion and prevent the accepted SET_NULL behavior.
- A guarded default manager plus a deliberately Collector-compatible, unfiltered base manager is a viable design candidate. The base manager should be explicitly named/configured and reserved for framework Collector operations; ordinary application/Admin/API code should use the guarded default manager.
- This is not a hard security boundary: Python code can still deliberately access `_base_manager`. The PostgreSQL trigger and role privileges remain the authoritative protection for immutable event facts.
- Do not claim that a custom manager can prove that a narrow FK-to-NULL update originated from Collector. LOG-913-D1 explicitly accepts that PostgreSQL cannot prove this causal origin under the shared runtime role.
- Tests must cover the actual `_base_manager` chosen by Django 6.1.3, the lazy queryset update branch, and any materialized-object update branch reached by the project's signals/customizations.

The exact `SET_NULL` behavior above is confirmed by the pinned Django 6.1.3 source, not inferred from generic ORM expectations. Django 6.1 also introduces separate `DB_SET_NULL`/database-side deletion variants; changing to one would change the established Collector behavior and is **not** part of this design. Do not silently substitute `DB_SET_NULL` for the accepted `SET_NULL` decision.

## 3. PostgreSQL role topology

### 3.1 Recommended separation

Use distinct principals, with actual names chosen only after deployment review:

| Principal | Intended responsibility | Must not be available to |
|---|---|---|
| Table/schema owner (prefer NOLOGIN) | Own event table, trigger and trigger function; DDL/ownership | Application runtime |
| Migration operator/role | Controlled migration execution; may assume owner only during approved deployment | Normal web/worker runtime |
| Application runtime login | Normal app DML; event SELECT/INSERT and only the two approved FK-column UPDATE rights | Table ownership, DDL, trigger management, migration role |

The runtime login must not be a superuser, table owner, member of the owner/migration role, or able to `SET ROLE` to one. A `NOINHERIT` setting by itself is not a sufficient substitute for reviewing role membership and `SET ROLE` capability. Audit inherited grants, PUBLIC grants, default privileges and all role memberships.

### 3.2 Event-table grants

Subject to exact table/sequence names and migration design:
- Grant the runtime role the SELECT and INSERT privileges required by the app.
- Do not grant table-level UPDATE or DELETE.
- Grant column-level UPDATE only on `store_id` and `actor_id`.
- Do not grant TRUNCATE, TRIGGER, REFERENCES, schema CREATE, table ownership or DDL rights.
- Check for inherited/table-level UPDATE privileges: a table-level grant from any role defeats the intended narrow column boundary.
- Ensure the runtime role cannot alter/drop the trigger, alter the table, change its owner, disable user triggers, or assume a role that can do so.
- Keep the runtime role's event INSERT ability explicit. Direct INSERT remains a consciously accepted LOG-913-D1 residual, not something the trigger can authenticate as service-originated.

A table owner inherently has ownership powers; PostgreSQL object ownership is not neutralized by revoking ordinary table privileges. This is why the runtime principal must not own the table. The owner/migration role and privileged operator remain outside the protection guarantee.

### 3.3 Configuration issue to resolve

The current settings fallback `DB_USER=postgres` is a concrete implementation-readiness concern. Production configuration should require an explicit runtime login and fail at startup/deployment validation if it is absent. Verify the actual `session_user`, `current_user`, `rolsuper`, role memberships, object ownership and effective privileges on every deployed web/worker connection pool. Do not connect or inspect the live database as part of this static task.

## 4. Trigger design contract

A row-level `BEFORE UPDATE ON StoreLifecycleEvent` trigger should compare OLD and NEW and enforce the following:

1. All event columns are immutable except the live `store_id` and `actor_id` references.
2. Each live FK may remain unchanged or change from non-NULL to NULL.
3. A NULL-to-non-NULL transition, reassignment to a different non-NULL key, or any other mutation is rejected.
4. Any statement that changes a live FK and also changes a snapshot, status, reason, timestamp or event PK is rejected.
5. If both live FKs are being nulled in one update, each transition must independently satisfy the same rule.
6. No-op updates should be handled deliberately and tested; they must never create a route to mutate an immutable field.
7. The trigger function should be simple and use no elevated database privileges. Avoid SECURITY DEFINER unless a separately reviewed need arises. Schema-qualify referenced objects and avoid dynamic SQL.
8. The trigger must not rely on a caller-set custom GUC, request header or application flag as proof of Collector origin; the runtime credential can set caller-controlled context unless a separately trusted mechanism exists.

Prefer explicit field-by-field `IS DISTINCT FROM` comparisons for immutable fields, plus explicit predicates for the two allowed FK transitions. Do not rely only on a column-specific `UPDATE OF` trigger: that form can miss a mutation if the trigger is not declared for all relevant update statements. PostgreSQL supports row-level BEFORE triggers with OLD/NEW row values; the exact trigger should be migration-owned and runtime tests must verify its behavior.

The trigger does not by itself protect against:
- direct INSERT with fabricated event facts (accepted LOG-913-D1 risk);
- table owner, migration role, superuser or privileged operator;
- TRUNCATE unless privilege is separately denied;
- trigger suppression by a privileged session/configuration such as replication-role changes. The runtime principal must not have the privilege needed to bypass the trigger, and the deployed replication/restore process must be qualified.

## 5. Required qualification matrix before implementation

| Area | Static finding | Required next qualification |
|---|---|---|
| Django version | Pin is 6.1.3 | Keep the exact version in test environment; re-check source if pin changes. |
| Store FK SET_NULL | Collector field update before parent delete | Exercise actual Store deletion with event rows; assert FK NULL and snapshots unchanged. |
| Actor FK SET_NULL | Same Collector mechanism | Exercise actual User deletion; assert actor FK NULL and actor snapshots retained. |
| Transaction | Collector uses atomic on same alias | Test outer atomic, nested atomic/savepoint behavior and rollback after FK update. |
| ORM managers | Collector uses `_base_manager`; lazy path calls `QuerySet.update()` | Test guarded default manager and Collector-compatible base manager; ensure no ordinary app/Admin/API bypass. |
| Runtime role | Actual deployed grants unknown; settings fallback is `postgres` | Inspect runtime identity, role memberships, ownership, inherited/table/column grants and sequence access. |
| Trigger | Not implemented | Test every permitted and rejected mutation, including mixed-column updates and multi-row updates. |
| TRUNCATE/DELETE | Not tested; grants unknown | Verify runtime cannot DELETE/TRUNCATE or disable/alter trigger. |
| Replication/session settings | Deployment unknown | Verify runtime cannot change `session_replication_role`; qualify backup/restore/replication behavior. |
| Store delete policy | StoreAdmin still uses default deletion; Store VendorOrder FK cascades | Implement only after Store-first service and no-order retention checks are separately authorized and tested. |
| Checkout lock order | VendorOrder writer currently does not lock Stores first | Reconcile and implement the approved Store-first writer protocol before claiming delete/order race closed. |
| Database topology | One default alias in repository settings; deployed topology unknown | Confirm actual alias, routers, pools/proxies, isolation and transaction boundaries. |

### Focused test cases required under separate authorization

1. Runtime can SELECT and INSERT; cannot UPDATE immutable columns, DELETE, TRUNCATE, ALTER, DROP, disable triggers or SET ROLE to owner.
2. Runtime UPDATE of `store_id = NULL` succeeds only when the rest of the row is unchanged.
3. Runtime UPDATE of `actor_id = NULL` succeeds only when the rest of the row is unchanged.
4. FK reassignment to a different non-NULL value fails.
5. NULL-to-non-NULL reassignment fails.
6. Changing reason/status/snapshots/timestamp/PK fails, including when combined with an otherwise permitted FK nulling in the same SQL statement.
7. Store deletion through the real Django Collector preserves the event row and immutable Store snapshots while setting only `store_id` to NULL.
8. User deletion through the real Django Collector preserves the event row and actor snapshots while setting only `actor_id` to NULL.
9. If a later Collector operation or signal fails, transaction rollback restores both the parent row and the event FK.
10. Exercise single and bulk parent deletion, multiple events, both FK fields, nested transactions and all supported DB aliases.
11. Verify Admin confirmation/preview and deletion behavior still preserve LOG-904-D1 all-or-nothing VendorOrder retention and Store-first locking.
12. Test using the actual runtime role, not the migration/table-owner role.

## 6. Implementation order recommended after authorization

1. Resolve production configuration so runtime DB login is explicit and fail-closed; document actual role topology.
2. Implement Store lifecycle model/event model and service only under a separately approved code scope.
3. Implement a guarded default manager and a Collector-compatible unfiltered base manager; preserve the narrow DB-level exception.
4. Add migration-owned grants and trigger, with runtime role denied ownership/DDL/trigger control.
5. Implement StoreAdmin single/bulk deletion through the approved Store-first service and VendorOrder retention policy.
6. Implement Store-first locking for every VendorOrder writer, including checkout; re-inventory writer paths.
7. Run focused disposable PostgreSQL tests with the actual Django/psycopg pins and role separation; then perform a separate deployment qualification before production rollout.

Do not combine all these changes into one unreviewable implementation. Keep the role/trigger work, lifecycle service, Store deletion policy and checkout lock-order remediation as separately reviewable slices.

## 7. Decision status and gates

LOG-913-D1 remains accepted without change. LOG-914 adds technical qualifications; it does not revise the accepted threat model.

- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO**.
- Application code/model changes: not authorized by this audit.
- Migrations/trigger/grants/SQL: not authorized by this audit.
- Tests/Django commands/database connections/catalog inspection: not performed and not authorized by this audit.
- Workflow dispatch/runtime experiment: not performed and not authorized by this audit.

The next decision needed is not another abstract security preference. It is a scoped owner authorization for the first implementation/qualification slice, after the production DB role and deployment facts are supplied or inspected under separate authorization.

## 8. Source references

### Repository source inspected
- `requirements.txt` — Django 6.1.3 / psycopg 3.3.8.
- `FreshMarket/settings.py` — one default PostGIS alias, environment-driven DB user with `postgres` fallback.
- `stores/models.py` — current Store and StoreMembership relations; no lifecycle event model yet.
- `stores/admin.py` — StoreAdmin has no delete overrides.
- `stores/services.py` — Store-first membership locking.
- `orders/views.py` — checkout creates VendorOrder without Store-first lock.
- `orders/models.py` — VendorOrder.store CASCADE.

### Pinned upstream implementation inspected
- Django 6.1.3 `django/db/models/deletion.py`, tag `6.1.3`, blob `c42c7e9861da7ebc99dcfb15dbb2f3dda50cdfee`.
- Django 6.1.3 `QuerySet.delete()` and `QuerySet.update()` implementation in the same pinned source distribution.

### PostgreSQL documentation
- PostgreSQL 18, privileges: https://www.postgresql.org/docs/18/ddl-priv.html
- PostgreSQL 18, CREATE TRIGGER: https://www.postgresql.org/docs/18/sql-createtrigger.html
- PostgreSQL 18, ALTER TABLE / trigger control: https://www.postgresql.org/docs/18/sql-altertable.html
- PostgreSQL 18, trigger behavior: https://www.postgresql.org/docs/18/trigger-definition.html
