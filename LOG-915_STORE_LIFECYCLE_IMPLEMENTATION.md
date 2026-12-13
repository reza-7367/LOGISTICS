# LOG-915 — Store lifecycle implementation

## Scope

This implementation adds the owner-approved three-state Store lifecycle, append-only lifecycle evidence, Store-first order creation, and all-or-nothing Store deletion. It does not change Store.is_active semantics: that field remains admin approval/publication. Store.is_open and weekly hours remain independent controls.

## Lifecycle

- ACTIVE: may be discovered and accept new orders subject to existing approval/open/hours/product rules.
- SUSPENDED: hidden from public discovery and cannot accept new orders; existing VendorOrders remain available for processing/history.
- RETIRED: final in normal operation. Exceptional reactivation requires both stores.manage_store_lifecycle and stores.reactivate_retired_store, a reason, actor attribution, and a new event.
- Existing rows receive ACTIVE through the additive field default. is_active=False is not interpreted as retired.

change_store_lifecycle() is the supported application transition path. It locks Store first and writes the Store state and its event in one transaction. The event retains Store PK/name/slug and actor PK/display label at event time. The actor label uses get_full_name() or the neutral label "کاربر"; it never snapshots mobile, username, email, phone, address or unrelated profile data. The event's audit purpose is lifecycle accountability; access is limited to the view_storelifecycleevent permission. Account deletion nulls the live actor FK but preserves the event-time PK/label snapshot. A formal retention period and deletion schedule for the retained display label remain an explicit privacy-governance gate; no automatic purge is implemented.

## Event integrity

StoreLifecycleEvent uses nullable Store and actor foreign keys with SET_NULL; identity snapshots survive parent deletion. The ordinary manager blocks instance updates/deletes and queryset update/delete/bulk_update/bulk_create. Django's unfiltered _base_manager is deliberately separate because Collector uses it for SET_NULL; it is not itself a security boundary.

The PostgreSQL BEFORE UPDATE trigger covers every UPDATE statement. It permits only unchanged live FK values or non-NULL-to-NULL transitions for store_id and actor_id; every event fact, timestamp, PK and snapshot remains immutable. This does not prove that a same-role FK nulling originated from Django Collector. It also does not protect against table owner, migration role, superuser, privileged operator, or a compromised runtime credential with INSERT access.

## Runtime role provisioning

stores/sql/store_lifecycle_event_runtime_grants.sql is a deployment template for a pre-created pinmarket_runtime role. Run it as the event table owner only after confirming:
- runtime role is not table/schema owner, superuser, role creator, DB creator, replication or bypass-RLS;
- runtime role is not a member of owner/migration roles;
- no inherited/table-level grants give UPDATE, DELETE, TRUNCATE, TRIGGER or DDL rights;
- runtime uses an explicit non-owner login; migration runs separately as owner/migration role.

The script does not create a role or credentials and has not been applied to any production database. The dedicated PostgreSQL CI workflow applies it only to its disposable service database and fails closed if effective grants do not match the approved boundary. It revokes PUBLIC privileges and grants SELECT/INSERT plus column UPDATE on only store_id and actor_id. Review effective inherited grants and schema privileges in the actual deployment before enabling the runtime role.

## Store deletion and order writer serialization

delete_stores() locks every selected Store in ascending PK order, checks for any VendorOrder regardless of status/payment/age, and aborts the entire set if any history exists. Otherwise it delegates physical deletion to Django Collector, preserving other PROTECT/CASCADE behavior and lifecycle-event SET_NULL snapshots.

Checkout locks all included Stores in ascending PK order before writing address/order/order items. Each compliant VendorOrder writer increments vendor_order_write_revision while holding the Store lock. This row-version bump makes a stale REPEATABLE READ transaction fail with serialization failure when it attempts to lock a Store changed by a concurrent order writer, rather than silently proceeding with an old snapshot. Effective production isolation, DB aliases, transaction wrappers, pools/proxies and every external VendorOrder writer still require deployment qualification and source inventory.

StoreAdmin exposes a permission-gated lifecycle transition form and event history is read-only. Single and bulk deletion use the shared service. Bulk deletion is all-or-nothing. The public store list/detail and cart validation require lifecycle ACTIVE.

## Validation

The new PostgreSQL workflow runs:
- stores.tests_lifecycle including transition, permission, database status constraints, ORM immutability, trigger, SET_NULL retention, a separate non-owner runtime-login privilege test, all-or-nothing delete and a two-connection READ COMMITTED order/delete race and a stale REPEATABLE READ fail-closed race;
- existing stores.tests and orders.tests.

Workflow is configured on pull requests affecting the relevant source paths. It runs migrations, validates the exact grant template, and runs all tests against a disposable PostGIS service only. No production database, production role, deployed trigger or credentials are touched by CI.

## Known limitations / follow-up gates

- The lifecycle service is the supported app path; direct SQL by a privileged role can still alter Store lifecycle status. No cryptographic or superuser-proof claim is made.
- The runtime-grant SQL is a deployment template and must be adapted if the deployed runtime role is not named pinmarket_runtime.
- VendorOrder creation callsites outside the reviewed repository (integrations, private packages, raw SQL, operator scripts) must be audited and made Store-first before rollout.
- Payment finalization and other existing Order/VendorOrder/Store lock paths require a separate full lock-graph review.
- A successful CI run is required before merge. Physical Design Freeze remains NO until deployment isolation/roles, full lock graph, data retention and operational rollout are qualified. Global implementation remains NO-GO outside this approved slice.
