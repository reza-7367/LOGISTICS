# LOG-872 — Bounded current-schema FK, RI-trigger and O1 query evidence plan

**Date:** 2026-12-06  
**Repository:** `reza-7367/LOGISTICS`  
**Branch:** `main`  
**Design baseline:** `c965a10e7550477641ab768636c289fe8a4c5602`  
**Scope:** evidence design only; no workflow, SQL, Django command, test or CI execution is authorized by this document.

## 1. Purpose

LOG-871 reconciled C2/C3/C4/O1 against source. The next evidence package must answer only the missing schema/query questions, without broadening the already closed LOG-870 E0 scope or claiming that catalog metadata proves a deadlock.

Create a separate manual-only evidence package (proposed identifier E1) rather than editing the successful LOG-870 E0 workflow or artifact. E0 remains immutable evidence for exactly:

- `stores_vendor.user_id → accounts_user.id`, validated/enforced/deferred FK;
- the immediate unique index on `stores_vendor(user_id)`.

E1 must use its own workflow name, script, output directory, artifact name and report schema. It may reuse the pinned 47-migration disposable schema definition, but must independently verify database identity, migration closure and the actual applied migration set. It must never connect to a shared or production database.

## 2. Exact relation scope

Discover constraints by relation OIDs and ordered column pairs, not by assuming generated constraint names. Include only these relationships:

| Candidate | Referencing relation.column | Referenced relation.column | Why included |
|---|---|---|---|
| C2 | `orders_order.user_id` | `accounts_user.id` | Order buyer FK check at Checkout commit |
| C2 | `accounts_useraddress.user_id` | `accounts_user.id` | Optional saved-address insert |
| C2 | `orders_vendororder.store_id` | `stores_store.id` | Store FK check at Checkout commit |
| C4 | `stores_store.vendor_id` | `stores_vendor.id` | Transfer's Store→Vendor deferred FK edge |
| C3 | `stores_storemembership.store_id` | `stores_store.id` | Membership cascade relation used by Collector deletion |

The already captured `stores_vendor.user_id → accounts_user.id` relation is an E0 input and must be cited/reused, not silently redefined as newly captured E1 evidence. If E1 independently reports it for cross-artifact integrity, label it explicitly as a repeat/consistency row.

Do not add Product FKs, unrelated Orders FKs, every Store FK, or all indexes to this package. Those belong to the incomplete global Store/Product writer inventory and require their own scope.

## 3. Catalog fields and acceptance

For every in-scope FK, capture:

- database identity: `current_database()`, `version()`, `server_version_num`, PostGIS extension version;
- referencing and referenced schema/table;
- ordered referencing/referenced column arrays (pair `conkey` and `confkey` through `unnest(... WITH ORDINALITY)`);
- constraint name and `pg_get_constraintdef`;
- `condeferrable`, `condeferred`, `convalidated`, `conenforced`;
- `confmatchtype`, `confupdtype`, `confdeltype`;
- presence/absence result for each required relationship, with zero matches treated as a report failure.

For each captured FK, enumerate its RI triggers from `pg_trigger` using `tgconstraint = pg_constraint.oid`, including:

- trigger name and relation;
- trigger function schema/name;
- `tgtype`, `tgenabled`, `tgdeferrable`, `tginitdeferred`;
- `pg_get_triggerdef(oid)`.

Also report the number of matching RI triggers per FK. Do not infer a trigger firing order from trigger OID, name, catalog row order, or deferrability flags. Catalog metadata establishes what is installed, not when a particular transaction fires each trigger or the order in which deferred checks acquire row locks.

The report must fail closed if a required relation is absent, a required FK has zero or multiple unexpected matches, a required trigger set is unexpectedly empty, the database identity is wrong, or the applied migration set differs from the exact 47-entry manifest. Do not assert an assumed global FK count.

## 4. C2 — deferred Checkout User-lock observation

E1 catalog results are necessary but not sufficient. C2 remains evidence-first after catalog capture.

Required FK set:
- `orders_order.user_id → accounts_user.id`;
- `accounts_useraddress.user_id → accounts_user.id`;
- `orders_vendororder.store_id → stores_store.id`.

Required runtime condition: while Checkout is blocked at COMMIT waiting on Store S, its backend must already hold a conflicting row lock on the same User N. If Store's deferred check waits first and the User lock is not yet held, the proposed reverse edge is absent for that observed schedule.

The existing LOG-865 A4 observation protocol is the canonical protocol: disposable DB, holder connection locks Store S, real Checkout reaches COMMIT and waits, observer records `pg_stat_activity`, `pg_blocking_pids`, and `pg_locks`, then an independent probe attempts `SELECT ... FOR UPDATE NOWAIT` on User N and rolls back. Run separately with and without the saved-address insert. Record backend PIDs and exact statements. A `55P03` result from NOWAIT means the probe could not acquire the lock; success means it could. Confirm no other session holds User N. No race/deadlock test is justified unless the reverse User lock is actually observed.

## 5. C4 — Store→Vendor FK evidence

The existing E0 artifact already qualifies Vendor→User. E1 adds only `stores_store.vendor_id → stores_vendor.id` and its RI triggers, because this is the remaining schema edge in the LOG-865 S.3 proposed schedule.

The catalog cannot establish that the UserAdmin Collector has deleted/locked Vendor N before waiting on User N, nor that the transfer sees the uncommitted Vendor row and later waits at commit. Those remain runtime preconditions of S.3. Preserve all LOG-865 S.3 fixture assertions:

- target N has an existing Vendor;
- N owns no Store and has no StoreMembership;
- no other direct/transitive PROTECT dependent;
- Accounts admin `get_deleted_objects` reports empty `protected` and `perms_needed`;
- `model_count` contains only the expected User and Vendor (plus explicitly enumerated empty/cascade rows);
- capture exact Collector SQL and verify Vendor deletion occurs before User deletion.

Do not broaden this to users with Stores, memberships or protected dependants. Do not modify UserAdmin, Vendor or transfer code in this evidence package.

## 6. C3 — membership FK context

Capture `stores_storemembership.store_id → stores_store.id` to record the actual delete action and deferrability in the current schema. This is context for the already written LOG-865 S.2 candidate, not proof of Collector SQL order or a deadlock. The test remains conditional on a Store with no direct/transitive PROTECT dependants and an admin collector report with empty `protected` / `perms_needed`. No C3 test is authorized here.

## 7. O1 — SQL and plan evidence (separate artifact section)

Catalog FK/trigger evidence does not answer O1. On the disposable schema only:

1. Capture the exact SQL generated for `StoreEditRequest.objects.select_for_update().select_related("store", "submitted_by").get(pk=...)`, including parameter values/types with sensitive values redacted and the locking clause.
2. Capture `EXPLAIN (VERBOSE, COSTS, SETTINGS)` for the same query and fixture.
3. Record PostgreSQL version, relevant planner settings, fixture row counts and indexes used.
4. Describe LockRows placement and row marks. Explicitly state that a plan is not proof of row-lock acquisition order.
5. Do not change the ORM query to `of=("self",)`, reorder locks, or run the A5 reciprocal lock probes in this package. Those require a separate decision/authorization after the SQL and plan are reviewed.

## 8. Proposed execution artifact and workflow guardrails

Proposed names (not yet created):

- workflow: `.github/workflows/wp02-e1-c2-c4-fk-trigger-catalog.yml`;
- script: `.github/scripts/wp02_e1_c2_c4_fk_trigger_report.sh`;
- artifact: `wp02-e1-c2-c4-fk-trigger-catalog`;
- output directory: `e1-c2-c4-output/`.

The workflow must be `workflow_dispatch` only, use a job-local PostgreSQL 18/PostGIS disposable service, pin and verify the exact 47-migration closure, apply migrations once, set the catalog session read-only, verify `PGHOST=127.0.0.1` and the exact disposable database name, and upload run context, applied migration manifest, SQL/report output and hashes. It must not dispatch automatically on push or pull request. Keep LOG-870 E0 workflow/script/artifact unchanged.

No implementation or execution is authorized by this plan. Before creating the workflow/script or dispatching it, obtain separate explicit Product Owner approval naming the exact E1 artifact and scope. Before any A4 or A5 runtime lock observation or S.2/S.3 concurrency test, obtain a separate authorization for that specific runtime protocol. Full Suite remains separately gated.

## 9. Current disposition

| Item | State after LOG-872 planning |
|---|---|
| LOG-870 E0 | PASS, bounded to Vendor→User FK and Vendor.user_id unique index |
| C2 | OPEN; E1 catalog + A4 observation needed |
| C3 | OPEN; S.2 remains specification only |
| C4 | OPEN; E1 Store→Vendor FK + S.3 runtime preconditions needed |
| O1 | OPEN; generated SQL + EXPLAIN first, then separate A5 authorization if justified |
| Global Store/Product writer inventory | INCOMPLETE |
| Physical Design Freeze | **NO** |
| Global Implementation Authorization | **NO-GO** outside the approved C1 slice |

**No SQL, Django command, test, migration, workflow or CI was run for LOG-872.**
