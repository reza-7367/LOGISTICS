> **LATEST LOG-906 CHECKPOINT — 2026-12-13:** Owner accepted LOG-906-D1: keep `Store.is_active` exclusively for admin approval/publication; add separate lifecycle status `ACTIVE` / `SUSPENDED` / `RETIRED`; retain `is_open` as the manual order-intake switch. Legacy `is_active=False` must not imply RETIRED. This is a design decision only; no implementation/migration/runtime validation is authorized. LOG-904-D1 order-history retention remains binding; C3 proof is exact LOG-901 Run #5 schedule only; C4 deferred; O1 partially mapped/open; Physical Design Freeze NO; Global Implementation Authorization NO-GO.

**Date:** 2026-12-13  
**Repository:** `reza-7367/LOGISTICS`  
**Baseline:** `main` at `ed479a588c7941443757485cc4135dedc5d58e5c`  
**Scope:** documentation-only source/design review following LOG-904-D1.  
**Status:** proposed design; owner policy is accepted, but lifecycle representation, implementation and runtime validation remain separately gated.

## 1. Executive conclusion

LOG-904-D1 is binding: a Store with one or more `VendorOrder` rows must never be physically deleted, regardless of payment state, VendorOrder status or age. It must instead be deactivated or retired, preserving every order and operational record.

The current `Store.is_active` field should **not** be repurposed as the retirement state. Source review shows that it currently means admin approval/public availability, while `Store.is_open` is a separate order-intake switch. Reusing `is_active=False` for retirement would conflate approval, suspension and retirement, and would make historical lifecycle meaning ambiguous.

**Accepted lifecycle direction (LOG-906-D1):** retain `is_active` as the existing admin-approval/publication flag; introduce a separate Store lifecycle status with at least `ACTIVE`, `SUSPENDED` and `RETIRED`. Keep `is_open` and weekly hours as the independent temporary order-intake controls. The owner accepted this lifecycle representation on 2026-12-13. This accepts the design only; no model field or migration is authorized by this document.

The concurrency design should use one shared Store-first lock protocol for both checkout and deletion. Every participating path must lock Store rows with PostgreSQL `FOR UPDATE`, in ascending Store PK order for multi-Store operations. Checkout must acquire these locks before creating a UserAddress, Order or VendorOrder, so it does not first acquire a User FK lock and then request Store. Deletion must lock Store before checking history and before invoking Django Collector. The actual deployed transaction isolation and database alias must be confirmed before treating the existence check as race-safe.

## 2. Source baseline and findings

Reviewed at the baseline above:

- `stores/models.py`: `Store.is_active` is a Boolean with default `False` and verbose name “تأیید شده توسط ادمین”. `Store.is_open` is a separate Boolean describing whether the Store is open.
- `stores/admin.py`: `StoreAdmin.list_editable` includes `is_active`; no Store-specific `delete_model()` or `delete_queryset()` override is present. Django's default single and bulk Collector deletion paths therefore remain active.
- `stores/views.py`: public Store listing and detail queries filter on `is_active=True`.
- `cart/cart.py`: `get_product_problem()` rejects an inactive Product, an unapproved/inactive Store, or a Store whose `is_open` flag is false. It does not currently have a distinct retired/suspended predicate.
- `stores/permissions.py`: the documented management lookup deliberately does not require public Store approval; authorized active memberships can still manage a Store even when `Store.is_active=False`. Preserve this separation so a suspended/retired Store can still be managed for outstanding orders and history.
- `stores/services.py`: `_lock_store()` uses `Store.objects.select_for_update().get(pk=...)`; membership operations then lock OWNER membership rows. The Store-first order is material to the proven LOG-901 C3/S.2 cycle.
- `orders/views.py`: Checkout currently enters `transaction.atomic()`, may create a UserAddress, creates the parent Order, and then creates each VendorOrder. It does not explicitly lock the relevant Store rows first.
- `orders/models.py`: `VendorOrder.store` is a ForeignKey with Django `on_delete=CASCADE`; OrderItem and VendorOrder status-log rows cascade from VendorOrder. This is why the accepted history-retention rule must be enforced before Store Collector deletion.

The bounded LOG-903 audit found StoreAdmin's default single/bulk Collector paths as the only explicit in-repository Store deletion entry points in the reviewed application source. That finding does not cover external integrations, operator shells, private packages or arbitrary direct SQL/ORM calls.

## 3. Proposed separation of Store states

### 3.1 Keep the existing fields semantically stable

| Field | Existing / proposed meaning | Must not mean |
|---|---|---|
| `is_active` | Admin approval/publication eligibility, retaining current behavior | Retired, suspended or closed for today's business hours |
| `is_open` | Store's manual order-intake switch | Admin approval or permanent retirement |
| Weekly hours | Time-window availability | Lifecycle state |
| Proposed `lifecycle_status` | Store's durable operating lifecycle | Admin approval or today's opening-hours state |

### 3.2 Proposed lifecycle values

- `ACTIVE`: Store may operate, subject to admin approval, `is_open`, weekly hours, Product availability and other checkout validations.
- `SUSPENDED`: temporarily unavailable for new orders; may return to ACTIVE through an authorized, audited transition.
- `RETIRED`: permanently withdrawn from new commercial activity. Treat as terminal unless the owner explicitly defines a controlled reactivation process.

For auditability, the design should also retain retirement metadata (at minimum timestamp, actor reference and reason). The final choice between dedicated fields and an immutable lifecycle-event record is not frozen here. If an actor FK is used, its deletion behavior must not create an unintended new blocker for deleting a Store that has no VendorOrder history.

### 3.3 Availability and management rules

A Store is eligible for a **new** checkout only when all existing and proposed gates pass:

1. admin approval `is_active=True`;
2. lifecycle status `ACTIVE`;
3. manual order-intake `is_open=True`;
4. weekly-hours / delivery checks pass;
5. Product is active and stock/price checks pass.

Public Store discovery and detail pages should require both admin approval and lifecycle status ACTIVE. Cart validation and the final Checkout transaction must enforce the same lifecycle rule; a stale cart must not bypass it.

Management authorization should remain separate. Existing active Store memberships must be able to access the Store's management/history surfaces after suspension or retirement, subject to the existing role checks. A lifecycle transition must not cancel, delete or rewrite existing VendorOrders. Outstanding orders must continue through their existing Orders-owned fulfillment and status lifecycle unless a separate business policy says otherwise.

### 3.4 Migration/backfill direction

If the owner accepts this model, add the lifecycle field additively. Existing Store rows should be backfilled to `ACTIVE` as a lifecycle value, including rows where `is_active=False`; those rows remain unapproved under the existing approval flag. Do not infer that any existing inactive Store is retired. New Store creation can default lifecycle to ACTIVE while `is_active=False` continues to keep it unpublished pending approval. No migration or backfill has been created or run.

## 4. Physical deletion guard

The accepted rule is based on the existence of **any** VendorOrder row for the Store. Do not filter by status, payment, creation date, cancellation or completion.

### 4.1 Single StoreAdmin deletion

The future shared deletion service should:

1. enter `transaction.atomic(using=...)` on the same database alias used by the Store queryset/router;
2. re-fetch the Store by PK on that alias and acquire `SELECT ... FOR UPDATE` before any child/Collector operation;
3. query for any VendorOrder referencing that Store on the same alias;
4. if one exists, abort physical deletion with a clear Admin-facing message directing the operator to suspend/retire the Store;
5. if none exists, invoke normal Django Collector deletion and preserve all existing PROTECT, permission, confirmation and deletion-log behavior.

The incoming Admin object is only an identifier; do not rely on its potentially stale in-memory state for the guard.

### 4.2 Bulk StoreAdmin deletion

The bulk operation should be **all-or-nothing**:

1. preserve the standard permission checks and delete-confirmation preview;
2. inside one transaction, snapshot the selected Store PKs and lock every selected Store row in ascending PK order;
3. verify the selected rows still exist and are still within the authorized queryset;
4. find all selected Stores that have at least one VendorOrder;
5. if even one selected Store has history, abort the entire bulk deletion before Collector runs, report the protected Store identities and explain that they must be suspended/retired;
6. only when every selected Store has zero VendorOrders, run one Collector deletion for the selected queryset.

Do not loop through the selection and delete eligible rows while skipping history-bearing rows: that would silently create a partial bulk deletion and violate the intended all-or-nothing behavior. The concrete Admin response/exception mechanism must be checked against Django 6.1.3 so the user sees a controlled message rather than an unhandled server error. Keep standard Admin deletion logging and the normal Collector preview.

The service should be the supported application entry point for Store deletion. It cannot intercept arbitrary direct `.delete()` calls or raw SQL; the source inventory must be revisited before implementation and all supported future callers must use the service.

## 5. Checkout/deletion concurrency protocol

A history check outside a proven serialization boundary is unsafe. The current Checkout code does not explicitly lock Store before it creates VendorOrder, and its optional UserAddress creation and parent Order creation can acquire User FK locks before the VendorOrder Store FK is reached.

### 5.1 Required common order

For all supported Checkout and Store deletion paths:

1. acquire Store row locks first, using the same strong `FOR UPDATE` mode as `stores.services._lock_store()`;
2. when more than one Store is involved, acquire all Store locks in ascending PK order before processing any Store;
3. only then proceed to UserAddress/Order/VendorOrder writes (Checkout) or history checks/Collector work (deletion).

Do not substitute `FOR NO KEY UPDATE` for this shared Store lock: the intended protocol is the same explicit Store serialization point used by the Store membership services.

### 5.2 Checkout path proposal

Inside Checkout's existing atomic block, before creating a UserAddress or Order:

- derive the distinct Store IDs for the included cart groups;
- lock and materialize those Store rows with `select_for_update().filter(pk__in=...).order_by("pk")` on the correct write database alias;
- fail closed if any expected Store disappeared;
- replace the group's stale Store object with the locked row and revalidate current admin approval, lifecycle status, manual order-intake and other checkout-critical Store predicates;
- create UserAddress, Order, VendorOrder and OrderItems only while those Store locks remain held through commit.

The lock must precede the optional UserAddress insert as well as Order creation; locking only immediately before VendorOrder creation would preserve the known User-before-Store prefix in the saved-address path. Review all VendorOrder creation call sites before implementation: every supported writer must participate in the same Store-first protocol.

### 5.3 Isolation and FK qualification

Do not claim that a Store lock plus a subsequent `VendorOrder.exists()` is universally race-safe without checking the actual PostgreSQL transaction isolation and transaction boundaries. Under READ COMMITTED, a deletion transaction that waits for Checkout's Store lock and then runs a new existence statement can observe the committed VendorOrder. A transaction using a transaction-wide snapshot (for example REPEATABLE READ) may not see a VendorOrder committed after its snapshot was established, even though it later acquires the Store lock. The deployed isolation setting is not established by this source-only review.

Before implementation is qualified, record the effective isolation for the deployed connection, router/database alias behavior, FK deferrability/validation behavior and whether any path uses nested/outer transactions or `ATOMIC_REQUESTS`. If the supported deployment is not READ COMMITTED, design a serialization mechanism that also invalidates or detects a stale snapshot (or enforce the invariant at the database boundary) and define retry behavior for serialization failures. Do not assume the FK's implicit KEY SHARE lock alone solves the race; the actual constraint and isolation semantics must be evidenced.

### 5.4 Expected interleavings

- Checkout obtains Store first: deletion waits. After Checkout commits, deletion's guarded history check must observe the new VendorOrder under the qualified isolation contract and reject deletion.
- Deletion obtains Store first: Checkout waits before creating its UserAddress/Order/VendorOrder. If the Store is deleted, Checkout must fail closed when it resumes and cannot create an orphaned commercial order.
- Membership service obtains Store first: both Checkout and deletion wait at the same Store serialization point rather than acquiring Membership/Store in opposite orders.
- Multi-Store Checkout and bulk deletion use ascending PK order to avoid introducing a new Store-to-Store inversion.

These are design expectations, not runtime-validated claims.

## 6. Required acceptance criteria for a future implementation

The future code slice is not complete until all of the following are satisfied:

- [ ] Owner accepts the separate lifecycle-state recommendation and its transition rules, or chooses another explicit lifecycle contract.
- [ ] All VendorOrder creation and Store deletion call sites are inventoried; every supported in-repository writer follows the common lock protocol.
- [ ] StoreAdmin single deletion refuses a Store with any VendorOrder and preserves standard Admin confirmation, permissions, Collector behavior and logging.
- [ ] StoreAdmin bulk deletion is all-or-nothing when any selected Store has history; no eligible Store is deleted as a side effect of a rejected selection.
- [ ] Stores with zero VendorOrders retain normal Collector/PROTECT behavior.
- [ ] Checkout locks all included Stores in ascending PK order before any UserAddress/Order/VendorOrder write, revalidates the locked Store state, and fails closed if a Store disappeared or became unavailable.
- [ ] Existing orders and operational evidence remain intact and manageable after Store suspension/retirement.
- [ ] Effective PostgreSQL isolation, database alias and FK semantics are recorded; a stale-snapshot race is either excluded by the supported isolation contract or addressed explicitly.
- [ ] Focused tests cover single delete, bulk all-or-nothing, history in every VendorOrder state, both checkout/delete lock winners, multi-Store lock ordering, and existing-order continuity.
- [ ] A separately authorized disposable PostgreSQL runtime experiment validates the relevant interleavings and cleanup. This document does not authorize that experiment.

## 7. Decisions still required

1. **Retirement metadata:** decide whether timestamp/actor/reason fields are sufficient or an immutable lifecycle-event record is required.
2. **Retirement reversibility:** confirm whether RETIRED is terminal or whether a controlled reactivation process exists.
3. **Bulk UX:** confirm the recommended all-or-nothing rejection and protected-Store message.
4. **Deployment isolation:** establish the effective PostgreSQL isolation and database routing/transaction configuration before locking in the race-prevention implementation.

No application code, model, migration, schema, trigger, production setting, test, SQL, Django command, workflow or runtime experiment was changed or executed for LOG-905.

## 8. Project gates

- C3/S.2: **PROVEN CANDIDATE CYCLE — REMEDIATION DESIGN REQUIRED**, for the exact LOG-901 Run #5 interleaving only.
- C4/S.3: **DEFERRED** pending separate owner decision and C3 remediation/design review.
- O1: **PARTIALLY MAPPED / OPEN**.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.
- LOG-904-D1 and LOG-906-D1 are accepted policy/design decisions. The implementation and concurrency qualification remain proposed and require separate explicit authorization.
