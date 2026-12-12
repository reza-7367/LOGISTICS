# LOG-902 — C3/S.2 Store Deletion vs Membership Remediation Design

**Date:** 2026-12-12  
**Repository baseline:** `main` at `288ddd868b8bb5f4a7873a3075aaac24130f5131` (LOG-901 Run #5 evidence merged)  
**Scope:** Architecture/source review and remediation design only.  
**Status:** DESIGN PROPOSAL — NOT IMPLEMENTED.

## 1. Decision summary

The preferred remediation is to make every supported Store deletion entry point acquire the Store row lock **before** Django's deletion Collector can delete StoreMembership rows. The lock must be the same PostgreSQL row-level `FOR UPDATE` lock already used by the membership services through `_lock_store()`.

The recommended implementation boundary is a small transaction-aware Store deletion service, called by both single-object and bulk StoreAdmin deletion hooks. This centralizes the protocol and avoids fixing only one Admin path.

No application code, model, migration, database schema, trigger, production setting, test, SQL experiment or workflow was changed or run for this design.

## 2. Source facts and proven cycle

### 2.1 Membership-side lock order

In `stores/services.py`:

- `_lock_store()` (line 25) obtains `Store.objects.select_for_update().get(...)`.
- `_require_owner()` (line 33) then locks the active OWNER `StoreMembership` row with `select_for_update()`.
- `add_store_member()` (line 309) calls those helpers in that order before it locks the target User or checks/creates the target membership.
- `reactivate_store_member()` (line 367), `update_store_member_role()` (line 417), `deactivate_store_member()` (line 455), and `transfer_store_ownership()` (line 490) also begin with the Store lock and then owner-membership authorization.

This establishes the intended membership writer prefix as:

```text
Store FOR UPDATE
    -> OWNER StoreMembership FOR UPDATE
    -> (where applicable) target User / target membership locks
```

### 2.2 Store deletion-side behavior

`stores/admin.py` defines `StoreAdmin` at line 38 but does not override `delete_model()` or `delete_queryset()`. It therefore leaves the default Django Admin deletion behavior in place.

The model declares `StoreMembership.store` as `on_delete=models.CASCADE` (`stores/models.py`, line 656 onward). In the pinned database schema used by LOG-901, the effective FK is deferred NO ACTION and Django's Collector issues the Membership DELETE as part of deleting the Store. Run #5 observed that actual order:

```text
Admin Collector:
DELETE OWNER StoreMembership (uncommitted)
    -> DELETE Store (waits for Store row lock)

Membership service:
LOCK Store
    -> LOCK OWNER StoreMembership (waits for Admin transaction)
```

Run #5 (GitHub Actions [49018745720](https://github.com/reza-7367/LOGISTICS/actions/runs/49018745720)) proved the reciprocal wait, PostgreSQL SQLSTATE `40P01`, and server-log DETAIL naming both PIDs. Full evidence: [LOG-901 Run #5 audit](LOG-901_RUN5_DEADLOCK_PROOF_AUDIT.md).

### 2.3 Root cause

The two paths acquire conflicting locks in opposite order:

- Admin/Collector: OWNER membership first, Store second.
- Membership service: Store first, OWNER membership second.

The missing operation is a Store row lock on the Admin deletion path **before** Collector begins deleting related membership rows.

## 3. Preferred remediation: service-mediated, Store-first deletion

Introduce a narrow deletion service in `stores/services.py` (names illustrative; final API should follow local conventions):

- Single deletion: inside `transaction.atomic(using=...)`, re-fetch the Store row with `select_for_update()`, then call `delete(using=...)` on that locked instance.
- Bulk deletion: normalize/deduplicate selected Store IDs, lock all extant Store rows in ascending primary-key order using `select_for_update().order_by("pk")`, then invoke one bulk Collector operation for exactly those locked IDs. Keep the entire lock-and-Collector sequence in one transaction.
- Preserve the database alias selected by Django's router / the incoming Admin queryset. Do not silently force the default database.
- Do not acquire Membership locks manually before the Store lock. Let the existing Collector perform its normal cascade after the Store lock is held.

Wire both Admin entry points to the service:

1. `StoreAdmin.delete_model(request, obj)` for the single-object confirmation path.
2. `StoreAdmin.delete_queryset(request, queryset)` for the built-in bulk `delete_selected` action.

Both paths must delegate to the same Store-first service protocol. The bulk path must lock every selected Store in deterministic PK order before invoking the Collector; locking one Store and deleting its children before locking the next would weaken the global ordering guarantee.

Django Admin's deletion log is written before the model deletion callback in the observed framework flow. That log write is not the reverse StoreMembership/Store edge in LOG-901; the critical requirement is that the Store lock is acquired before the Collector's Membership DELETE.

## 4. Expected concurrency behavior after remediation

### Case A — Admin obtains the Store lock first

1. Admin locks Store.
2. Membership service attempts `_lock_store()` and waits before it can lock OWNER membership.
3. Admin Collector deletes Membership and Store, then commits.
4. The membership service resumes; `_require_owner()` finds no active OWNER row / the Store no longer exists, and the operation fails through its normal not-authorized/not-found path.

There is only one wait direction; the service cannot hold the Store while waiting for the OWNER row because it has not acquired the Store yet.

### Case B — membership service obtains the Store lock first

1. Membership service locks Store, then OWNER membership.
2. Admin deletion waits on the Store row before Collector starts.
3. Membership service completes and commits.
4. Admin obtains the Store lock and runs Collector deletion.

Again, the paths serialize Store-first; the tested reciprocal cycle is removed for this interleaving.

## 5. Alternative designs considered

### A. Admin-only overrides (acceptable narrow patch, not preferred)

Implement the same Store-first lock directly in both `StoreAdmin.delete_model()` and `delete_queryset()`.

- **Pros:** smallest code surface; directly protects the current Admin entry points.
- **Cons:** protocol is coupled to the Admin class; future API, task, management command or service deletion entry points can bypass it; duplicated lock logic can drift.

This is acceptable only if repository-wide call-site inventory establishes that Admin is the sole supported deletion entry point and the project intentionally keeps deletion policy in Admin.

### B. Shared deletion service called by Admin (preferred)

- **Pros:** one lock protocol for single and bulk deletion; testable service boundary; future supported callers can reuse it; Admin stays an adapter.
- **Cons:** requires careful transaction/database-alias handling and exact bulk semantics; any direct ORM deletion can still bypass the service.

### C. PostgreSQL advisory lock or schema/trigger redesign (not recommended for this issue)

- An advisory lock would require every membership writer and every deletion caller to use the same advisory-key convention; it is less directly coupled to the existing row lock and easier to bypass.
- A trigger/schema change would broaden the change beyond the demonstrated application lock-order mismatch and is not justified by this evidence.

## 6. Required implementation safeguards

Before implementation is authorized:

1. Inventory all Store deletion call sites across the repository (Admin single delete, bulk action, services, views, tasks, management commands, signals, direct `.delete()`, and raw SQL). Route supported application paths through the shared service or explicitly document unsupported privileged bypasses.
2. Confirm exact Django version and Admin callback behavior in the project's pinned dependency set; preserve Admin permissions, confirmation, log entries, messages, and Collector semantics.
3. Use the same database alias for row locking and deletion.
4. For bulk operations, acquire all Store locks in ascending PK order before any Collector work.
5. Keep lock acquisition and deletion inside one transaction; nested atomic blocks must not release locks before the outer Admin transaction commits.
6. Re-fetch the Store under lock; do not trust a stale object passed from the confirmation GET.
7. Preserve existing protected-object behavior. If Collector reports protected dependants or permission requirements, abort as Django currently does; do not bypass PROTECT or permissions.
8. Avoid changing `add_store_member()`, `_require_owner()`, membership constraints, application migrations, or production schema as part of this narrow remediation unless a separate finding requires it.

## 7. Validation plan (not authorized or executed)

A future narrowly approved validation should include:

- Unit/service tests for single and bulk deletion, database alias handling, missing/deleted Store races, and exact deletion/PROTECT behavior.
- Admin integration tests proving both `delete_model` and `delete_queryset` acquire Store locks before Collector's Membership DELETE.
- A controlled disposable-PostgreSQL concurrency test for both lock winners:
  - Admin wins Store lock; membership worker must wait on Store and must not reach OWNER `SELECT FOR UPDATE` before release.
  - Membership service wins Store lock; Admin must wait before any Membership DELETE.
- Acceptance requires no reciprocal wait graph and no `40P01` for both corrected schedules, successful serialization/expected business outcome, and cleanup/checksum gates.
- Run the same pinned source/schema baseline and keep the experiment manual-only. No production/staging database.

A no-deadlock result in these two corrected schedules would validate only those exact schedules and entry points; it would not prove the absence of all Store-related deadlocks.

## 8. Scope and gates

- C3/S.2: **DEADLOCK PROVEN** for the exact LOG-901 Run #5 interleaving; remediation design now proposed.
- C4/S.3: **DEFERRED**; this design does not cover User deletion/ownership-transfer interactions.
- O1: remains **PARTIALLY MAPPED / OPEN**.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.
- No application implementation, test, Django command, SQL, migration, workflow dispatch, production/staging operation, schema or trigger change was performed for LOG-902.

## 9. Decision requested for a later implementation phase

Review and approve the service-mediated Store-first deletion design before any application code is changed. Approval of this design document alone is not an implementation or runtime-test authorization.


## LOG-903 supplement — deletion call-site and cascade inventory (2026-12-12)

The follow-up source inventory is recorded in [LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md](LOG-903_STORE_DELETE_CALLSITE_AND_CASCADE_AUDIT.md).

Key refinement:
- StoreAdmin is the only explicit in-repository Store deletion entry point found in the reviewed application source; its default single and bulk Collector paths are active because the class does not override `delete_model`/`delete_queryset` or disable actions.
- No direct Store instance/queryset deletion call or Store deletion service was found in the reviewed Store/Orders/views/services and other inspected application modules. Future supported callers must explicitly use the shared service; a service wrapper does not intercept arbitrary ORM/raw SQL.
- **Business-data safety:** `VendorOrder.store` is CASCADE (`orders/models.py:59-62`). A Store deletion may therefore collect VendorOrder and further order items/status logs. PROTECT dependencies (including fulfillment authorizations and Store operational evidence) block some deletion sets, but their absence is not by itself a policy approval to delete order history. Preserve the exact Collector preview and require explicit policy review of all collected order/evidence rows.
- UserAdmin is not a Store deletion path: `Store.vendor` is PROTECT.

This supplement narrows the initial design's scope to the confirmed StoreAdmin entry points and adds the order-history deletion-set gate. No implementation or validation was performed.


## LOG-904 accepted business-data policy — VendorOrder history blocks Store deletion (2026-12-13)

The owner accepted the following invariant: **a Store with one or more VendorOrder rows must never be physically deleted.** Any VendorOrder counts, regardless of payment or status. Deactivate or retire the Store instead, retaining all order and operational history.

Implementation consequences:
- Both Admin single and bulk deletion must enforce the invariant inside the Store-first transaction before Collector execution.
- Bulk deletion must not partially delete a Store selected alongside one or more history-bearing Stores; exact all-or-nothing UX and reporting remain to be designed.
- The check must be concurrency-safe against checkout creating VendorOrder. Current `orders/views.py:159-207` creates VendorOrder in an atomic block but does not explicitly lock Store in that path. Before implementation, prove that FK row-lock behavior under the actual PostgreSQL isolation/transaction semantics serializes this insert against the Store-first delete transaction, or add a compatible Store-first lock to checkout. Do not treat a plain `exists()` check as sufficient without the transaction/race analysis.
- For Stores without VendorOrder history, preserve Collector and PROTECT behavior; no bypass of other dependent evidence is authorized.

This is an accepted policy decision, not code approval. The existing `is_active` field may support deactivation, but whether a distinct retired state/timestamp is needed remains a separate lifecycle-design question. No schema or application behavior was changed.
