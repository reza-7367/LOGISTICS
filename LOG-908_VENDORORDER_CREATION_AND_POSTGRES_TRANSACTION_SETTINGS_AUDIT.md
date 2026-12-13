# LOG-908 — VendorOrder creation and PostgreSQL transaction-settings source audit

**Date:** 2026-12-13  
**Repository:** `reza-7367/LOGISTICS`  
**Baseline:** `main` at `860847dab3f368cea57259e06e35e22416fb6192`  
**Scope:** bounded, read-only source inspection for LOG-904/905/906/907 implementation readiness.  
**Status:** documentation-only audit. No application changes or runtime qualification.

## 1. Executive findings

1. The only explicit production `VendorOrder` creation call found in the reviewed application paths is `VendorOrder.objects.create(...)` in `orders/views.py:191`, inside `order_create`.
2. Checkout wraps creation in `transaction.atomic()`, but does not explicitly lock the participating Store rows before writes. The optional `UserAddress` insert and parent `Order` insert occur before the VendorOrder loop. Therefore the current source does not satisfy the proposed Store-first protocol.
3. `VendorOrder.store` is a ForeignKey to Store with Django `on_delete=models.CASCADE` in `orders/models.py`. OrderItems are then inserted with `bulk_create` after each VendorOrder.
4. `FreshMarket/settings.py` defines one `default` PostGIS database. Its `OPTIONS` only sets `search_path=public`. No `DATABASE_ROUTERS`, `ATOMIC_REQUESTS`, explicit transaction isolation setting, or connection-level isolation override is declared in this settings file.
5. The source configuration does **not** establish the effective PostgreSQL isolation level on the deployed server. Role/database defaults, deployment environment, connection proxies/pools, and external settings can change runtime behavior. This audit did not connect to PostgreSQL or execute `SHOW transaction_isolation`.

## 2. Source evidence

### 2.1 VendorOrder writer

In `orders/views.py`, `order_create`:

- Checkout calculates cart groups and included Stores before entering the write transaction.
- Inside `transaction.atomic()`, it may create a `UserAddress` first.
- It then creates the parent `Order`.
- It iterates included Store groups and calls `VendorOrder.objects.create(order=master_order, store=g['store'], ...)`.
- It creates each group’s `OrderItem` rows through `OrderItem.objects.bulk_create(...)`.
- There is no preceding `Store.objects.select_for_update()` in this transaction and no explicit re-fetch/revalidation of the Store rows under a Store lock.

This means the existing checkout source acquires its write/FK dependencies before it has established the proposed Store-first serialization point. A future implementation must lock every distinct included Store in ascending PK order at the start of the atomic block, before optional address or Order writes; use the correct write database alias; fail closed if any Store disappeared; and revalidate approval, lifecycle, `is_open`, and other checkout-critical predicates on the locked rows.

### 2.2 Other reviewed paths

The following production paths were inspected for explicit VendorOrder creation patterns and no additional explicit creation call was found in the reviewed files:

- `accounts/models.py`, `accounts/views.py`
- `cart/cart.py`, `cart/views.py`
- `stores/views.py`, `stores/services.py`, `stores/review_services.py`
- `logistics/integrations/consumer.py`, `dispatch.py`, `inbox.py`, `recovery.py`, `revocation.py`
- `logistics/dispatch_views.py`, `logistics/missions/services.py`, `logistics/shipments/services.py`
- `common/management/commands/dispatch_orders_outbox.py`
- `orders/models.py`, `orders/services.py`, `orders/outbox.py`, `orders/fulfillment_read_port.py`, `orders/admin.py`

This is a bounded source inventory, not proof that external integrations, private packages, raw SQL, operator scripts, or unreviewed modules cannot write the table. Re-run a repository-wide writer inventory before implementation if the codebase or integrations change.

### 2.3 Related order-processing locks

`orders/services.py` payment finalization locks the parent Order, then its VendorOrders, then referenced Stores and Products. This is a separate processing path, not a VendorOrder creation path. It should remain in the broader lock-graph review; this audit does not claim that all Orders lock paths are globally compatible with the proposed Store-first Checkout/deletion protocol.

### 2.4 Schema and dependency facts

- `orders/models.py`: `VendorOrder.store` references Store with `on_delete=models.CASCADE`.
- `requirements.txt`: Django `6.1.3`; psycopg `3.3.8`.
- The current settings file declares only the `default` database alias and no router. Runtime routers or deployment overrides are not established by this repository source alone.

## 3. PostgreSQL isolation qualification

The settings file contains no explicit isolation override. Django/PostgreSQL defaults may apply in a conventional deployment, but the effective server-side value is not proven here.

Before treating a Store lock followed by a VendorOrder existence check as race-safe, a separately authorized qualification must establish at least:

- actual connection target and database alias used by Checkout and StoreAdmin;
- effective `SHOW transaction_isolation` on the application connection;
- database and role defaults (including any `ALTER DATABASE` / `ALTER ROLE` configuration);
- connection pool/proxy behavior and whether it changes session settings;
- transaction nesting, `ATOMIC_REQUESTS`, and any outer transaction boundary in the deployed request path;
- FK constraint validation/deferrability and actual PostgreSQL row-lock behavior.

Under READ COMMITTED, a new existence query after waiting for the Store lock can see a VendorOrder committed by the transaction that previously held that lock. Under REPEATABLE READ, a transaction-wide snapshot may not see a VendorOrder committed after its snapshot was established; a plain post-lock `exists()` must not be assumed sufficient. The exact deployed isolation and transaction path must be evidenced before selecting the final invariant-enforcement mechanism.

## 4. Required design direction (not implementation authorization)

- Checkout and Store deletion must share one Store-first serialization point.
- Checkout must lock all included Stores in ascending PK order before creating UserAddress, Order, VendorOrder, or OrderItem rows.
- Store deletion must lock Store first, then evaluate the all-status/all-age VendorOrder history rule, and only then consider Django Collector deletion.
- The lock and existence check must use the same database alias.
- The locked Store rows must be revalidated against admin approval, lifecycle ACTIVE, manual `is_open`, and existing business rules.
- Existing Order/payment/fulfillment lock paths must be included in the later cross-path lock graph; this source audit does not approve changing them.
- No implementation or runtime experiment is authorized by this audit.

## 5. Execution boundary and remaining gates

**Performed:** GitHub source reads only; bounded static inspection of source and settings.  
**Not performed:** application code/model/migration changes; tests; Django checks/commands; SQL; database connections; PostgreSQL catalog queries; workflow dispatch/run; production setting changes.

**Disposition:** VendorOrder writer inventory is substantially narrowed to the Checkout path in reviewed application source, and the settings file contains no explicit isolation override. Effective deployed isolation, DB alias, transaction boundaries, FK semantics, and the full cross-path lock graph remain unqualified. Physical Design Freeze remains **NO**; Global Implementation Authorization remains **NO-GO**. Any code implementation and any runtime/database validation require separate explicit owner authorization.
