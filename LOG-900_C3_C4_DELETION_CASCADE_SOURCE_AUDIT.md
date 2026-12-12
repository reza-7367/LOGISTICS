# LOG-900 — C3/C4 deletion, Collector and cascade source audit

**Date:** 2026-12-12  
**Repository / branch:** `reza-7367/LOGISTICS` / `main`  
**Reviewed HEAD:** `a370b24d892e623c40c285aa19fb3c3aaf79db94`  
**Review type:** read-only source and prior E1 catalog-evidence reconciliation. No SQL, Django command, test, workflow, database, application or production action was performed.

## 1. Executive disposition

C3 and C4 remain **conditional two-connection candidates**, not proven deadlocks. The current source and the independently verified E1 catalog evidence establish the relevant application deletion policies and FK metadata, but neither establishes Django Collector statement order, lock acquisition order, or a reciprocal wait graph.

**Recommended sequence: prepare C3/S.2 first, then C4/S.3.** C3 is the narrower fixture: one deletable Store and its StoreMembership rows, with all PROTECT dependants excluded. C4 involves deleting a User and its Vendor row and therefore has a larger account/history cascade surface; it should follow only after C3 is classified and the C4 fixture's deletion set is proven minimal.

No runtime execution is authorized by this audit. Each two-connection schedule still requires its own explicit owner approval before a workflow dispatch or any database/test execution.

## 2. Reviewed source and evidence identities

Source blobs fetched from the reviewed `main` revision:

| Path | Blob SHA |
|---|---|
| `stores/models.py` | `326ae776a51c46207907ad2e1825050a73669086` |
| `stores/admin.py` | `85bea19547ea10c111408abad7067aaae56f06c5` |
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` |
| `accounts/admin.py` | `6b0aa68fb0c2b914aff170c486a8b0c37312099d` |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` |
| `orders/admin.py` | `87eac046f56c6fc0a8a4c689bad563ce335571da` |

Schema evidence carried forward from LOG-873/E1:
- Run [47700284161](https://github.com/reza-7367/LOGISTICS/actions/runs/47700284161), commit `c38626e9f8088256aa2e44579e323429fb88370f`, PostgreSQL 18.6 / PostGIS 3.6.4, exact 47-migration manifest.
- Artifact `16008453643`; archive digest `f1819b5be39f1119ddc334d6c2a3ac085498e71132b76b92e0195d74a48bbe2f`; all 12 payload checksums independently verified.
- E1 captured `stores_storemembership.store_id → stores_store.id` and `stores_store.vendor_id → stores_vendor.id`. Both are validated/enforced, DEFERRABLE INITIALLY DEFERRED, and `NO ACTION` for UPDATE and DELETE. Each had four enabled, deferrable, initially-deferred internal RI triggers in that disposable schema.
- E0 separately captured `stores_vendor.user_id → accounts_user.id` as DEFERRABLE INITIALLY DEFERRED and the immediate unique index on `stores_vendor.user_id`.
- The E1 catalog evidence describes the schema used by that workflow's disposable database; it is not a runtime observation of the Collector or a production database.

## 3. C3 — StoreAdmin deletion versus StoreMembership service

### 3.1 Current source facts

- `StoreAdmin` is a plain `admin.ModelAdmin`. It does not override `has_delete_permission`, `delete_model`, `delete_queryset`, or supply a custom deletion transaction/lock protocol. The standard Django admin deletion/Collector path therefore remains available to staff who have the applicable delete permission.
- `StoreMembership.store` declares `on_delete=models.CASCADE`; `StoreMembership.user` declares `on_delete=models.PROTECT`.
- `StoreWeeklyHours.store` and `StoreEditRequest.store` also declare CASCADE. Store-owned Product and the Store-category through rows are additional cascade/dependent data to account for in the deletion set.
- Multiple durable business records have `Store → PROTECT` dependencies, including StoreCourierNomination, StoreOrderReadiness, StorePackageHandover, StoreReturnReceipt and StorePackageNonHandoverAttestation. Orders' VendorOrder Store relation is also a dependent path in the wider graph; fulfillment authorization, return and other evidence can transitively protect it.
- E1 shows the Membership→Store database FK itself is deferred NO ACTION, not database ON DELETE CASCADE. Django's Collector is responsible for applying the model-level cascade by deleting Membership rows; catalog metadata does not tell us the order of those DELETE statements or their row locks.
- The ordinary membership service prefix remains Store-first: `_lock_store(store)` precedes membership row lookup/locking and the subsequent authorization/update path.

### 3.2 Candidate graph and limits

The existing S.2 hypothesis is conditional: if the admin Collector locks/deletes a Membership row before it acquires the Store row lock, a concurrent membership service could acquire Store and then wait on that Membership row. If the Collector subsequently needs Store, a reciprocal wait may form. This sequence is **not established** by `on_delete=models.CASCADE`, FK deferrability, or source declaration order.

A valid test fixture must be a Store that the Collector can actually delete. The collector preview must show:
- `protected` is empty;
- `perms_needed` is empty;
- the deletion set contains only the named Store and explicitly expected cascade rows (Membership, weekly-hours, edit-request, category through rows, and any deliberately created Store-owned Product rows);
- no unexpected VendorOrder, authorization, return, readiness, handover, courier nomination, non-handover or other PROTECT dependant.

Do not infer that every Store is deletable. Stores with any blocking PROTECT dependant are outside S.2's fixture and should remain undeletable.

### 3.3 Minimum admissible runtime evidence

If separately approved, use one disposable database and the real StoreAdmin delete view plus one real membership service. Capture:
1. `get_deleted_objects` output before deletion: `protected`, `perms_needed`, model counts and exact object set.
2. Actual Collector SQL and transaction boundaries, with a deterministic pause at the agreed point immediately after the Membership deletion statement (not a guessed point).
3. The membership service's exact SQL and transaction boundary.
4. Both backend PIDs, `pg_stat_activity`, `pg_locks`, `pg_blocking_pids`, and the precise wait edges at each stage.
5. Completion/rollback evidence, final row counts, no residual experiment backends, and disposable database cleanup.
6. PostgreSQL deadlock server-log DETAIL naming both PIDs and SQLSTATE `40P01` before calling it a reproduced deadlock.

A one-way block, timeout, collector preview, SQL statement order without reciprocal wait evidence, or a missing completion/rollback record is not a deadlock proof.

**C3 disposition:** OPEN / TWO-CONNECTION CANDIDATE. No runtime wait edge or deadlock proven.

## 4. C4 — UserAdmin deletion versus Store ownership transfer

### 4.1 Current source facts

- `UserAdmin` subclasses Django's `BaseUserAdmin`. It prevents a user from deleting their own account, but otherwise retains the base admin delete/Collector path for permitted users.
- `Vendor.user` is a OneToOne relation with `on_delete=models.CASCADE`; deleting a User can collect its Vendor.
- `Store.vendor` is `on_delete=models.PROTECT`; a Vendor that owns a Store is not eligible for the narrow C4 deletion fixture.
- `StoreMembership.user`, StoreEditRequest submitter/reviewer, StoreCourierNomination actors, Store readiness/handover/return actors, VendorOrder fulfillment authorization actors and other business evidence have PROTECT references to User. Those dependencies must be absent for the target account or the admin collector will reject the deletion.
- `transfer_store_ownership` is a Store-first service. It locks Store and old-owner membership before it locks the target User with `select_for_update(no_key=True)`; it then obtains/creates the target Vendor and changes the Store's Vendor reference. The C1 lock mode change does not remove the separate Vendor-row dependency in the C4 hypothesis.
- E0 establishes the deferred Vendor→User FK and its unique index. E1 establishes the deferred Store→Vendor FK. These catalog records are necessary schema context but do not establish which row the Collector deletes/locks first, or when the transfer's deferred FK check waits.

### 4.2 Candidate graph and strict fixture

The existing S.3 hypothesis requires a target User N with an existing Vendor row but no Store, no StoreMembership, and no other direct or transitive PROTECT dependant. The hypothesized cycle is:
- UserAdmin Collector deletes/locks Vendor N, then needs User N;
- ownership transfer holds User N, reads/uses Vendor N and updates Store S to reference Vendor N;
- the deferred Store→Vendor check waits on the Vendor row held by deletion.

This remains a hypothesis until both edges are observed. The C1 `FOR NO KEY UPDATE` compatibility finding is not sufficient to accept or reject this distinct Vendor-row cycle.

Before any test, require the real admin collector preview to show:
- `protected` empty and `perms_needed` empty;
- exactly the target User and its one Vendor, plus only explicitly enumerated empty/cascade rows;
- target Vendor owns no Store;
- target User has no StoreMembership, Order, StoreEditRequest, return/fulfillment/courier/readiness/handover evidence, or any other PROTECT dependant;
- no unrelated account-owned data will be removed. UserAddress rows should either be absent or explicitly enumerated as expected cascade data.

If the collector would delete any Order or historical business record, or if any protected dependant exists, this is not the S.3 fixture and the test must not proceed.

### 4.3 Minimum admissible runtime evidence

If separately approved, use a disposable database, the real UserAdmin delete view, and the real ownership-transfer service. Capture:
1. Admin `get_deleted_objects` preview, `protected`, `perms_needed`, exact model counts and exact PK set.
2. Exact Collector SQL, with evidence of Vendor deletion/row lock before the User deletion/lock.
3. Transfer's Store, membership and target User lock SQL, Vendor lookup/get-or-create, Store update and commit.
4. Both backend PIDs, `pg_stat_activity`, `pg_locks`, `pg_blocking_pids`, and both wait edges.
5. PostgreSQL server deadlock DETAIL naming both PIDs and SQLSTATE `40P01`, successful cleanup, final row counts, and no residual experiment backends.

A lock wait on User alone, a deferred FK catalog row, or a Collector preview does not prove the cycle. No destructive operation may be pointed at a shared or production database.

**C4 disposition:** OPEN / TWO-CONNECTION CANDIDATE. No runtime wait edge or deadlock proven.

## 5. Admin and indirect-writer boundary

This review directly fetched the Store, Accounts and Orders model/admin modules and the three AppConfig modules. The inspected Store and User admin classes retain the default Collector deletion behavior described above; Orders admin is read-only for change/add but permits superuser deletion of Order and VendorOrder. The current AppConfig modules do not import a signal module. The recursive repository file listing contains no `signals.py` module; the only discovered management command is `catalog/management/commands/bootstrap_catalog_admin.py`.

This is a bounded repository-tree/source check, not a proof that no indirect deletion writer exists. Runtime imports, third-party packages, shell/maintenance scripts, raw SQL, database triggers outside the captured E1 FK RI set, deployment tooling and external integrations remain outside this audit. The E1 trigger inventory is only the five explicitly named FK relationships, not every trigger in the database.

## 6. Recommended next sequence

1. **Prepare C3/S.2 execution proposal only.** Pin the fixture exclusions, real admin endpoint, membership service, deterministic pause, exact evidence schema and bounded teardown. Do not execute it until separately authorized.
2. Review the proposal and, if the owner approves, run it once on the job-local disposable database. Do not rerun an inconclusive one-run attempt without a new decision.
3. Classify C3 as DEADLOCK_REPRODUCED, ONE_WAY_SERIALIZATION, NOT_OBSERVED or INCONCLUSIVE strictly from captured evidence.
4. Only then prepare C4/S.3 as a separate proposal. Keep account deletion fixture completely free of historical Orders and all PROTECT dependants.
5. Do not alter `on_delete`, FK actions, admin permissions, ownership-transfer locks or model code from this source audit alone.

## 7. Global gates

- C3: OPEN / TWO-CONNECTION CANDIDATE.
- C4: OPEN / TWO-CONNECTION CANDIDATE.
- C2: OPEN / EVIDENCE-FIRST.
- O1: source and E1 SQL/plan evidence complete; runtime lock-order question remains separately gated/qualified.
- O1 broader/global writer inventory: OPEN.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.

**No code, ORM, model, migration, SQL, Django command, test, workflow, database, trigger or production-setting change was made or executed in LOG-900.**
