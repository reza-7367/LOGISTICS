# LOG-903 — Repository-wide Store Deletion Call-Site and Cascade Audit

**Date:** 2026-12-12  
**Baseline:** `main` at `07dfc93851b042d1e7c0ed7ba93fb9938f59dbec` (LOG-902 merged)  
**Review type:** Read-only source/tree inspection.  
**Status:** BOUNDED SOURCE INVENTORY COMPLETE — IMPLEMENTATION NOT AUTHORIZED.

## 1. Executive result

The repository's only explicitly registered application deletion entry point for the `Store` model is Django Admin's `StoreAdmin`. It currently inherits Django's default single-object and bulk Collector deletion paths:

- `stores/admin.py:106` defines `StoreAdmin`.
- The class does not override `delete_model()` or `delete_queryset()`, does not disable the default `delete_selected` action, and does not define a custom Store deletion service.
- `Store` itself has no custom `delete()` override.
- In the production application source reviewed, no direct `Store.delete()`, `Store.objects...delete()`, or equivalent Store deletion call was found in views, services, tasks, management commands, or other application modules.

This supports a narrow first implementation boundary: make both StoreAdmin deletion callbacks acquire the Store row lock before Django Collector begins cascading. A shared service called by those two callbacks remains a good abstraction, but it does not automatically intercept arbitrary future direct ORM or raw-SQL deletion. New supported callers must explicitly use the service, or a separately designed ORM-wide guard must be considered.

**Important additional finding:** Store deletion is not merely deletion of memberships. `orders.VendorOrder.store` is `on_delete=CASCADE` (`orders/models.py:59-62`). A Store Collector can therefore collect VendorOrder rows and their cascading items/status logs. Fulfillment authorizations and multiple Store-owned operational evidence models use PROTECT and can block deletion, but a Store with no such PROTECT dependent may still have order-related rows in the Collector deletion set. The remediation must preserve Collector's existing PROTECT behavior and must not silently broaden deletion eligibility. The exact deletion preview must be treated as a business-data safety gate, not only a test-fixture convenience.

## 2. Scope and search method

Inspected the recursive repository tree and relevant production Python modules in the Store, Accounts, Orders, Cart, Catalog, Logistics, Common, Measurement, Media Assets and Geo areas, together with the Store/Admin/model/service/view modules, relevant management commands, and the previous LOG-900 cascade audit. Inspected `requirements.txt` and the current Store/Orders model relationships.

The search distinguished:
- Store model deletion from deletion of StoreMembership, StoreWeeklyHours, cart rows, user addresses, media files, and immutable event records.
- production application code from test cleanup and disposable workflow/harness code.
- Store deletion from User deletion (C4), which is a separate lifecycle path.

This is a source inventory, not proof about external callers, interactive shell use, third-party packages, production database triggers, or raw SQL outside this repository.

## 3. Confirmed Store deletion entry point

### 3.1 StoreAdmin

`stores/admin.py:105-106` registers `StoreAdmin`. The class configures form/list/search fields and display behavior, but has no `delete_model` or `delete_queryset` override and no `actions = None`.

Consequences:
- The normal Django Admin single-object confirmation flow reaches the default `ModelAdmin.delete_model()`, which calls the model instance deletion path.
- The built-in bulk `delete_selected` action reaches the default `ModelAdmin.delete_queryset()`, which invokes queryset deletion/Collector.
- The normal model delete permission gate remains in force; this audit does not propose changing permissions.

Pinned application dependency: `requirements.txt` declares Django `6.1.3`.

### 3.2 No second in-repository Store deletion caller found

The reviewed Store-facing modules have no Store delete view or service:
- `stores/views.py`: Store list/detail/update-related operations; no Store delete call.
- `stores/services.py`: create, membership and ownership operations; no Store delete service/call.
- `stores/review_services.py`: locks Store for review and deletes media-storage objects only; no Store row deletion.
- `stores/location_views.py` and `stores/permissions.py`: Store query/authorization paths only.
- `stores/forms.py:281-290`: `save_weekly_hours()` deletes existing `StoreWeeklyHours` rows, not the Store.
- `orders/services.py`: obtains Store locks for checkout/fulfillment operations; no Store deletion.
- No Store deletion was found in reviewed account, cart, catalog, logistics, common, measurement, media-assets or management-command application paths.

Other `.delete()` calls found are unrelated: UserAddress, cart items, StoreWeeklyHours, media storage objects, or explicit test cleanup.

## 4. Related deletion path: UserAdmin is not a Store deletion route

`accounts/admin.py` registers a UserAdmin deletion path, but `Store.vendor` is `on_delete=PROTECT` (`stores/models.py:70-76`). A Vendor owning a Store therefore blocks deletion of that Vendor/User through the normal Collector path; deleting the User does not silently cascade-delete its Store. This remains a separate C4 account/ownership-transfer concern and is not a substitute for the StoreAdmin lock-order correction.

## 5. Cascade and protected-data boundary

The Store Collector deletion set can include more than StoreMembership:

- `StoreMembership.store`: CASCADE (`stores/models.py:656-667`).
- `StoreWeeklyHours.store`: CASCADE (`stores/models.py:480-497`).
- Store-owned Product and category through rows: cascading/dependent rows.
- `VendorOrder.store`: CASCADE (`orders/models.py:59-62`); VendorOrder items and status logs have further CASCADE relationships.
- Store-owned durable evidence such as StoreOrderReadiness, StorePackageHandover, StoreReturnReceipt, StoreReturnInspection relationships, StorePackageNonHandoverAttestation and StoreCourierNomination contains PROTECT relationships that may block collection. Fulfillment authorization references VendorOrder with PROTECT (`orders/models.py:397-408`).

Some Store-side evidence and Orders history models override instance `delete()` or queryset `delete()` to reject ordinary direct deletion. Django's Collector performs cascade deletion through its own collection/batch-delete path; it does not call each collected object's model-instance `delete()` override. Consequently, those instance guards alone must not be treated as a guarantee that a parent Store deletion preserves all descendant history. The effective protection is the full Collector graph, especially PROTECT relations, plus any database-level constraints/triggers. The deletion preview must be inspected for every operation.

### Required business-data gate

Before a Store is deleted, the existing Admin Collector preview must continue to be honored:
- non-empty `protected` or missing required permissions must block deletion;
- the full object set and per-model counts must be reviewed;
- any VendorOrder, OrderItem, status-log, fulfillment, return, readiness, handover, courier, or other historical evidence in the deletion set requires an explicit policy decision; do not assume that absence of a PROTECT error means deletion is acceptable;
- do not bypass Collector, PROTECT, or existing permissions as a shortcut to make the concurrency test pass.

Whether Store deletion should be categorically prohibited when any VendorOrder/order history exists is a separate business-policy decision. LOG-903 does not decide it.

## 6. Remediation design impact

The LOG-902 proposal remains directionally sound, with a more precise scope:

1. Implement a shared transaction-aware Store-first deletion service.
2. Wire both `StoreAdmin.delete_model()` and `StoreAdmin.delete_queryset()` to it.
3. For single deletion, re-fetch and lock the current Store row with the same database alias before invoking the Collector.
4. For bulk deletion, identify the exact target IDs, lock all extant Store rows in ascending PK order before any Collector work, and then invoke one Collector operation for exactly that selected set.
5. Keep lock acquisition and Collector deletion in one transaction on the same database alias.
6. Preserve Admin confirmation, permissions, audit log, messages, protected-object handling and Collector preview behavior.
7. Document that any future in-repository deletion caller must call this service. If the project needs protection against arbitrary direct ORM deletion, design that as a separate model/queryset-manager boundary; do not assume an ordinary service function intercepts direct `.delete()` calls.

A service-only wrapper around the current Admin callbacks addresses the only confirmed in-repository Store deletion entry point. It does not guard raw SQL, direct ORM calls from future code, or privileged shell operations.

## 7. Remaining limits

- No source scan can discover callers in external deployment scripts, private plugins, operator shells, third-party packages, or services outside this repository.
- No raw-SQL Store DELETE was found in the reviewed application/workflow source, but this is not a database-wide trigger audit.
- This was a static review only. No tests, Django commands, SQL, database, migrations, workflow dispatch, or production/staging operations were executed.
- C4/S.3 remains deferred and unchanged.

## 8. Disposition and next gate

- Confirmed in-repository Store deletion entry point: StoreAdmin single + bulk default Collector paths.
- Other in-repository Store deletion call sites: none found in reviewed production source.
- Store cascade safety: requires explicit per-operation Collector object-set review; VendorOrder CASCADE is a material business-data consideration.
- C3/S.2: DEADLOCK PROVEN for exact LOG-901 Run #5 interleaving; Store-first remediation design remains the proposed correction.
- C4/S.3: DEFERRED.
- O1: PARTIALLY MAPPED / OPEN.
- Physical Design Freeze: **NO**.
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.

**No application code, models, migrations, schema, triggers, production settings, tests, Django commands, SQL experiments, workflow runs, or database operations were changed or executed for LOG-903.** A separate owner decision is required before implementation or runtime validation.


## LOG-904 owner decision — retain Store when VendorOrder history exists (2026-12-13)

**Decision: ACCEPTED.** The project owner approved this rule:

> If a Store has at least one `VendorOrder` row, physical deletion of that Store is prohibited. The Store may instead be deactivated or retired; its order and operational history must remain.

This is an existence rule, not a status rule: pending, cancelled, completed, paid, unpaid, or otherwise historical VendorOrders all count. No age-based or status-based exception is implied.

### Enforcement requirements for a future implementation

- Check the existence of any `VendorOrder` for the Store while executing the deletion decision inside the same transaction and after acquiring the Store-first row lock.
- If any row exists, reject physical deletion with a clear Admin-facing explanation and direct the operator to the deactivation/retirement path.
- Apply the same rule to both Admin single and bulk deletion; a bulk request containing even one Store with VendorOrder history must not partially delete the protected Store. The exact all-or-nothing or per-row bulk UX must be designed explicitly, without weakening the policy.
- Keep Django Collector and PROTECT semantics for Stores with no VendorOrder history; this decision does not authorize bypassing any other protected dependency.
- Review concurrency between checkout's VendorOrder creation and Store deletion. Current `orders/views.py:159-207` creates VendorOrder rows inside an atomic block but does not explicitly acquire a Store row lock in that code path. The implementation must verify the database FK/row-lock serialization behavior for the actual deployed isolation and transaction path, or add a compatible Store-first lock to order creation. Do not assume the history check is race-safe without proving this boundary.
- Deactivation/retirement must preserve Store, VendorOrder, OrderItem, status logs, fulfillment authorizations, and related evidence. A separate lifecycle design must specify whether retirement is represented by existing `is_active=False` or requires a distinct state/timestamp; LOG-904 does not add schema or define that lifecycle.

The policy is now an accepted owner decision, but it is **not implemented**. Application changes and runtime validation remain separately gated.
