# LOG-913 — PostgreSQL security boundary decisions for StoreLifecycleEvent

**Date:** 2026-12-13  
**Repository:** reza-7367/LOGISTICS  
**Baseline:** main at branch creation  
**Scope:** owner-approved security-boundary decision refining LOG-911-D1 and LOG-912.  
**Status:** owner-approved as LOG-913-D1; design decision only, not implementation authorization.

## 1. Executive recommendation

Resolve the two open LOG-912 questions as follows:

1. **Event insertion:** retain the lifecycle transition service as the only supported application insertion path, backed by a dedicated non-owner PostgreSQL runtime role with INSERT but no UPDATE/DELETE rights on the event table. Do **not** introduce a SECURITY DEFINER stored-procedure-only insertion boundary in this phase.
2. **SET_NULL:** explicitly accept a narrow live-reference mutation: the runtime role may update only `store_id` and `actor_id`, and only from a non-NULL value to NULL. Immutable event facts and snapshots remain protected by column privileges plus a database trigger. Accept that, under the same runtime role, PostgreSQL cannot prove that the nulling was caused specifically by Django's deletion Collector.

This is the simplest boundary that supports the already accepted account/Store retention policy without adding a privileged SQL API whose security value is limited by the fact that the application uses a shared database role. It protects against ordinary application misuse and unauthorized database roles; it does not claim to withstand compromise of the application process or its runtime database credential.

## 2. Decision A — supported event insertion boundary

### 2.1 Selected baseline

- The lifecycle transition service remains the only supported application API for creating events.
- It validates authorization, current Store state, transition matrix, reason and actor; it locks Store first and performs Store status update plus event insertion in one transaction on the same database alias.
- The event manager/queryset blocks ordinary model save/create, bulk_create and all update/delete/bulk mutation paths, except the service's narrowly scoped insert primitive.
- The application runtime DB role is not the table owner and has no UPDATE or DELETE privilege on the event table. It receives only the table privileges needed for normal application reads and the supported INSERT operation, plus the two narrowly scoped FK-column UPDATE privileges described in Decision B.
- Migration/table-owner privileges remain separate where deployment supports role separation. The runtime role must not own the table, alter schema, disable triggers or assume the owner role.
- No API, Admin action, management command or other ordinary application path may create events independently of the transition service.

### 2.2 Why not SECURITY DEFINER-only INSERT now?

A SECURITY DEFINER function can prevent direct table INSERT by revoking INSERT from the runtime role and granting EXECUTE on a narrow function. However, the application ordinarily connects with a shared service credential. PostgreSQL does not automatically know which authenticated human initiated the request. If the function accepts an actor ID and transition facts from that same shared-role caller, the caller can still misstate actor attribution unless the database has a separately trusted identity channel.

A database function would therefore add privileged SQL and migration/ownership complexity without independently replacing application authorization. It is not selected for this phase.

Reconsider a function-only boundary only if a future threat model requires defense against arbitrary SQL issued with the runtime credential and supplies a trustworthy, non-forgeable application-to-database actor context. That would be a separate security design and separately authorized implementation.

### 2.3 Honest security guarantee

This selected design guarantees by supported application contract and database grants that ordinary application code has one approved insertion path and that other database roles without INSERT cannot add events. It does **not** guarantee that malicious code or an attacker holding the application runtime credential cannot issue a direct INSERT. The runtime credential is a trusted backend secret; compromise of it is outside this phase's protection boundary and must be addressed through secret management, network controls, least privilege, monitoring and incident response.

Do not describe the event table as cryptographically tamper-proof or absolutely immutable against the runtime role, table owner, migration role, database superuser or privileged operator.

## 3. Decision B — narrow FK-to-NULL exception

### 3.1 Selected baseline

Accept the narrow exception already contemplated by LOG-911-D1:

- `store_id`: a non-NULL live Store FK may become NULL when its referenced Store is deleted through an allowed path.
- `actor_id`: a non-NULL live User FK may become NULL when its referenced account is deleted.
- Neither FK may be changed from NULL to a new relation.
- No event fact, status, reason, timestamp, identity snapshot or event primary key may change.
- Both FK snapshots remain unchanged after nulling.

The runtime role receives column-level UPDATE privilege on only `store_id` and `actor_id`, not table-level UPDATE. A BEFORE UPDATE trigger compares OLD and NEW and rejects every change except one or both live FK columns changing non-NULL → NULL while all other columns remain identical. Ordinary ORM manager/queryset paths also reject caller-issued updates; the deletion Collector path is the only supported application use of the exception.

### 3.2 Explicit residual risk

PostgreSQL sees the SQL statement and database role, not the Python call stack. With one shared runtime role, a direct SQL statement can null a live FK early even if no parent deletion is taking place. Column-level grants and a trigger can prove that only the two live references were nulled and that immutable event facts were preserved; they cannot prove Collector causality.

This residual ability is explicitly accepted in the selected baseline because the live FK is a convenience relation, while the immutable PK/name/slug and actor PK/label snapshots are the durable audit identity. Premature nulling may reduce navigation to the live related object, but it does not erase or rewrite the event history. It must still be logged/monitored as an operationally sensitive database capability.

### 3.3 Why not force a custom deletion function now?

A stricter causal guarantee would require a controlled database deletion function or another trusted deletion integration that performs parent deletion and FK nulling in one privileged operation, or a separately engineered native PostgreSQL ON DELETE SET NULL constraint with corresponding Django model/Collector semantics. Either route changes the established Django SET_NULL implementation path and needs dedicated migration design, privilege analysis, deletion-Collector compatibility tests and PostgreSQL runtime validation.

That additional complexity is not justified for the current accepted threat boundary. Keep the standard Django Collector and narrow FK-null exception for the first implementation, then revisit only if security review requires proof of deletion causality.

## 4. Required database enforcement shape

Subject to separate implementation authorization and Django 6.1.3/PostgreSQL qualification:

1. Separate runtime role from table owner/migration role.
2. Runtime role: SELECT and INSERT on event table; no table-level UPDATE/DELETE; column-level UPDATE only on `store_id` and `actor_id`.
3. Trigger rejects changes to event identity, snapshots, statuses, reason and creation timestamp.
4. Trigger rejects FK reassignment to any non-NULL value and rejects changes to more than the permitted non-NULL-to-NULL live-reference transition.
5. Runtime role cannot disable triggers, alter table/schema, own the table or assume migration role.
6. Owner/migration role and emergency administrative actions are separately controlled and audited.
7. Test actual Django Collector behavior for Store deletion and User deletion, including transaction rollback and all event facts remaining unchanged.

Do not assume Django's `on_delete=SET_NULL` maps to a native PostgreSQL FK action. In the current Django design, the Collector's UPDATE behavior must be tested with the exact deployed Django version and schema.

## 5. Threat boundary summary

| Threat / actor | Selected design protection |
|---|---|
| Ordinary application code accidentally calls update/delete/bulk_create | ORM/service guards reject unsupported paths. |
| Ordinary application code bypasses ORM to update event facts | Runtime DB role has no table UPDATE; trigger protects facts. |
| Different DB role without event INSERT privilege | Cannot insert events. |
| Runtime role attempts to alter snapshots/status/reason/time | No column privilege; trigger rejects. |
| Runtime role reassigns Store/actor FK to another row | Column trigger rejects non-NULL reassignment. |
| Runtime role directly nulls store_id/actor_id | Technically possible under the accepted narrow exception; cannot be distinguished from Collector with the same role. |
| Compromised application runtime credential issues direct INSERT | Not prevented by selected baseline; this is an explicit trusted-backend boundary. |
| Table owner, migration role, DB superuser or privileged operator | Outside append-only guarantee; protect through separation, approval, audit and operational controls. |

## 6. Consequences and implementation prerequisites

Benefits:
- preserves account/Store deletion behavior accepted in LOG-910-D1 and LOG-911-D1;
- avoids a new SECURITY DEFINER API and its ownership/search_path/actor-context risks;
- keeps Django Collector semantics intact;
- provides clear, testable guarantees about immutable facts and permitted FK nulling;
- makes the residual trust in the application runtime credential explicit.

Costs/limitations:
- compromised runtime credentials can directly insert fabricated rows;
- compromised runtime credentials can null live FKs early;
- database-owner/superuser privileges can bypass ordinary controls;
- actual role grants, trigger behavior and Collector SQL must be tested before production use.

Before implementation:
1. confirm production can separate runtime and migration/table-owner roles;
2. inspect the effective DB role grants, schema ownership, trigger privileges and deployed PostgreSQL version;
3. inspect the exact Django 6.1.3 Collector SQL for both FK deletion paths;
4. create focused disposable PostgreSQL tests for insert/update/delete grants, trigger rejection and FK nulling;
5. document retention/access/monitoring and incident response for lifecycle audit data;
6. reconcile the full Store-first lock graph and effective transaction isolation.

## 7. Owner decision — LOG-913-D1 (accepted 2026-12-13)

The owner explicitly accepted both recommendations in this document:

- **Insertion boundary accepted:** the lifecycle transition service remains the only supported application insertion path. The non-owner runtime role may have direct INSERT privilege; a SECURITY DEFINER-only insertion function is not required in this phase. The owner accepts the stated residual that a compromised runtime credential can issue direct INSERT and fabricate events.
- **FK-null boundary accepted:** the runtime role may update only live `store_id` and `actor_id`, and only from non-NULL to NULL. No FK reassignment to another non-NULL value and no change to event facts or snapshots is permitted. The owner accepts that PostgreSQL cannot prove that a same-role FK nulling was caused specifically by Django's deletion Collector.
- These guarantees and residuals are accepted as the current design threat boundary. They do not claim cryptographic tamper-proofing or protection against a compromised runtime credential, table owner, migration role, database superuser or privileged operator.

Decision identifier: **LOG-913-D1**. See [LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md](LOG-913_ACCEPT_POSTGRES_EVENT_SECURITY_BOUNDARIES.md).

## 8. Implementation prerequisites and project gates

The accepted design remains subject to these prerequisites before implementation:

1. Confirm production can separate the runtime role from the migration/table-owner role.
2. Inspect effective database role grants, schema ownership, trigger privileges and deployed PostgreSQL version.
3. Inspect the exact Django 6.1.3 Collector SQL for both Store and User FK deletion paths.
4. Build focused disposable PostgreSQL tests for insert/update/delete grants, trigger rejection, FK nulling and rollback behavior.
5. Document retention, access control, monitoring, privacy and incident response for lifecycle audit data.
6. Reconcile the full Store-first lock graph and effective transaction isolation.

These are qualification tasks, not unresolved owner decisions.

## 9. Execution boundary and project gates

Documentation only. No application code, models, migrations, tests, SQL, Django commands, database connections, PostgreSQL catalog queries, workflow dispatch or runtime experiments were performed.

LOG-904-D1 through LOG-913-D1 remain binding. LOG-913-D1 accepts the two security boundaries above but does not authorize implementation, migrations, tests, SQL, Django commands, database connections, workflow dispatch or runtime validation.

- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.
- C3/S.2 remains proven only for the exact LOG-901 Run #5 schedule; C4/S.3 deferred; O1 partially mapped/open.


## 10. LOG-914 technical qualification (2026-12-13)

The owner-approved LOG-913-D1 boundaries remain unchanged. The pinned Django 6.1.3 Collector implementation was inspected at tag `6.1.3`: `SET_NULL` schedules a field UPDATE before parent deletion in the same alias/atomic transaction. Collector uses the related model's `_base_manager` and invokes `QuerySet.update()` for its lazy-queryset path. Therefore a guarded default manager must not inadvertently block the base-manager Collector operation; a guarded default manager plus an explicitly Collector-compatible unfiltered base manager is the current design candidate, with the PostgreSQL trigger as the authoritative immutable-field guard.

The trigger must be row-level `BEFORE UPDATE ON` for all UPDATE statements and compare every immutable field, permitting only non-NULL→NULL on live `store_id` / `actor_id`. The current repository settings also default an absent `DB_USER` to `postgres`; production runtime identity must be explicit and fail-closed. Actual production role memberships/grants, ownership, isolation, connection pool and PostgreSQL settings remain unqualified. Current application code still lacks StoreLifecycleEvent/lifecycle fields; StoreAdmin deletion and checkout Store-first locking remain implementation blockers.

Full static qualification and test matrix: [LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md](LOG-914_POSTGRES_ROLE_COLLECTOR_TRIGGER_QUALIFICATION.md). No implementation or runtime qualification was performed or authorized by this audit.
