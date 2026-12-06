# LOG-869 — C1 Remediation Architecture Review

**Project:** PinMarket  
**Active domain:** Logistics  
**Repository:** `reza-7367/LOGISTICS`  
**Branch:** `main` (review baseline)  
**Review baseline:** `2a88229eef4485c8d54d090f71aadddb8aecdfca`  
**Date:** 2026-12-06  
**Classification:** Architecture review; narrow C1 design approved by Product Owner on 2026-12-06; implementation and validation not authorized.

## 1. Purpose and scope

This review follows the independently reviewed and merged LOG-868 documentation reconciliation. It evaluates the smallest plausible correction for the C1 deadlock proven by LOG-867. The review is source- and evidence-based only.

No application code, model, migration, SQL, database object, test, workflow, setting or dependency was changed. No test, Django command, SQL statement, catalog query, concurrency experiment or GitHub Actions workflow was executed for LOG-869.

## 2. Verified evidence and source path

LOG-867 proves a deadlock for one exact PostgreSQL 18.6 / READ COMMITTED schedule:

- Runtime run: `47629454612`; job: `146018383186`; artifact: `15979535392`.
- The registration transaction R inserted `Vendor(user=N)`, then created Store, membership and weekly-hours rows, and paused before the outer transaction committed.
- The ownership-transfer transaction T locked Store S, the current owner membership, and target User N with `SELECT ... FOR UPDATE`; it then attempted to insert the same unique `Vendor.user_id=N` and waited on R's uncommitted unique-index entry.
- When R was released, its commit waited on T's User N row lock. PostgreSQL sampled both wait edges and raised SQLSTATE `40P01` in T. R committed.
- PostgreSQL's server-log DETAIL named both recorded backends and their reciprocal waits. The result is valid for that schedule only.

Current source confirms the relevant sequence:

1. `stores.views.store_register` opens an atomic transaction, calls `Vendor.objects.get_or_create(user=request.user)`, then calls `create_store`. The nested service atomic block is a savepoint; the Vendor FK check is deferred until the outer transaction commits.
2. `stores.services.transfer_store_ownership` locks Store and owner membership, re-reads target User with `select_for_update().get(pk=..., is_active=True)`, then calls `Vendor.objects.get_or_create(user=new_owner)`.
3. `Vendor.user` is a OneToOne FK to Accounts User; `Vendor.user_id` has a unique index. LOG-867's server log identifies the unique index involved as `stores_vendor_user_id_key`.

The observed cycle is therefore:

- T → R: T's Vendor insert waits for R's uncommitted unique `Vendor.user_id` entry.
- R → T: R's deferred Vendor→User FK check at commit waits on target User N, which T holds with `FOR UPDATE`.

The runtime record is strong evidence of the cycle. The exact FK lock mode was not captured directly in the test; the commit-time User wait is consistent with PostgreSQL's FK `KEY SHARE` check. The current-schema E0 catalog workflow is implemented but has not been executed, so catalog-level deferrability evidence must not be claimed.

## 3. Recommended narrow remediation candidate

**Recommendation for owner review:** change only the target-User lock in `transfer_store_ownership` from:

```python
User.objects.select_for_update().get(
    pk=new_owner.pk,
    is_active=True,
)
```

to the PostgreSQL-specific weaker row lock:

```python
User.objects.select_for_update(no_key=True).get(
    pk=new_owner.pk,
    is_active=True,
)
```

This requests `FOR NO KEY UPDATE` rather than `FOR UPDATE`.

### Why this is the preferred candidate

- PostgreSQL's FK `KEY SHARE` lock is compatible with `FOR NO KEY UPDATE`, so the deferred FK check at R's commit should no longer wait on T's target-User lock.
- `FOR NO KEY UPDATE` still conflicts with another `FOR NO KEY UPDATE` lock. An ordinary update of the non-key `User.is_active` column takes this row-lock strength, so concurrent account deactivation remains serialized with the transfer's fresh `is_active=True` read.
- A User deletion or key-changing update still conflicts with this lock.
- The existing `is_active=True` predicate, same transaction boundary, Store-first and Membership locking, ownership checks, and unique Vendor handling remain unchanged.
- No schema or migration change is expected for this candidate.

This is a reasoned PostgreSQL lock-mode proposal, not proof that the correction is safe for every caller or schedule. The exact generated SQL and behavior must be verified on the supported PostgreSQL version.

## 4. Alternatives considered

| Alternative | Assessment |
|---|---|
| Remove the target User lock | Rejected: it weakens the fresh active-account check and can introduce a race with account deactivation. |
| Split Vendor creation into a separate committed transaction | Rejected: it breaks the existing atomic registration boundary and can leave a Vendor without its intended Store when later validation or creation fails. |
| Move Vendor creation before the target User lock | Not selected: it changes the lock graph and needs a broader review of User deletion, Vendor deletion, FK checks and all Vendor writers. |
| Weaken the target User lock to `FOR NO KEY UPDATE` | Preferred candidate: smallest change to lock strength while retaining the fresh User-row serialization needed by the current service. |

## 5. Invariants and residual risks

The implementation candidate must preserve:

- The target Account exists and is active at the point the transfer is authorized.
- Concurrent changes to `User.is_active` serialize with the transfer's locked re-read.
- Store S and its active owner membership remain locked and validated before transfer.
- Exactly one active OWNER membership remains, and it agrees with `Store.vendor.user_id`.
- Vendor uniqueness and `get_or_create` race recovery remain intact.
- Old membership history is retained; the old owner is deactivated before the target membership is promoted/created; Store ownership changes atomically.

This proposal does **not** close C2, C3, C4 or O1. In particular, the User-delete/Vendor-delete candidate C4 has a different lock path and remains open. The global Store/Product writer inventory remains incomplete. Accounts' LOG-843 lifecycle policy is still not implemented; this review does not authorize changes to Accounts or its admin path.

## 6. Required acceptance sequence before implementation

1. **Owner decision — COMPLETE:** Product Owner approved the narrow `FOR NO KEY UPDATE` design on 2026-12-06. This closes the design-approval prerequisite only; it does not authorize code or validation.
2. **Catalog prerequisite:** authorize and run only the existing manual current-schema E0 catalog capture needed to verify the actual `stores_vendor.user_id → accounts_user.id` FK attributes and the unique index on `stores_vendor.user_id`. No such run was initiated here.
3. **Focused regression authorization:** authorize an update to the existing C1 test and its server-log classifier. Preserve the same two-connection schedule and assert:
   - T still reaches the Vendor unique-conflict wait while R is paused;
   - after R is released, R commits without a reverse wait on T;
   - T resolves the concurrent `get_or_create` and commits;
   - neither transaction receives `40P01`, `55P03` or `57014`;
   - final Vendor, Store and OWNER-membership state satisfies the invariants above;
   - captured SQL confirms `FOR NO KEY UPDATE` on target User N.
4. **Review the exact result:** inspect the run, SQL capture, wait snapshots, server logs and final rows against the exact tested commit. A successful test is evidence for that schedule only.
5. Only after this bounded review may the architecture gate be reconsidered. No Physical Design Freeze or implementation authorization is granted by LOG-869.

## 7. Current disposition

- C1: runtime deadlock proven for the exact LOG-867 schedule; narrow `FOR NO KEY UPDATE` design owner-approved; not implemented.
- C2, C3, C4, O1: open.
- Global Store/Product writer inventory: incomplete.
- Physical Design Freeze: **NO**.
- Implementation Authorization: **NO-GO** for gated code/schema work.
- Tests / SQL / Django / CI in LOG-869: **NONE**.

**Next bounded action:** obtain separate owner authorization for the existing current-schema E0 catalog capture and for the focused C1 regression/classifier update and execution. The approved design alone does not authorize either activity.


## 8. Product Owner disposition (2026-12-06)

**APPROVED — design only.** The target-User re-read in `transfer_store_ownership` is to use Django `select_for_update(no_key=True)` / PostgreSQL `FOR NO KEY UPDATE`, with the `is_active=True` predicate, transaction boundary, Store/Membership locking and Vendor uniqueness behavior preserved. This decision does not authorize implementation, test changes, catalog/SQL execution, Django commands or CI. C2/C3/C4/O1 remain open; Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## 9. LOG-870 follow-up — subsequent owner authorization (2026-12-06)

The LOG-869 disposition above accurately records the design-only decision at that checkpoint. The Product Owner subsequently authorized the single production lock-strength edit, the positive C1 regression/classifier work, and the exact-scope E0 capture. The implementation and validation preparation are now on PR #5; neither E0 nor C1 has been run after those changes. The later authorization does not broaden the approved source edit, qualify the runtime result, or close C2/C3/C4/O1. Physical Design Freeze remains **NO**. See `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md` for current status.
