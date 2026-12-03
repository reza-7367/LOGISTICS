# Session 03.28 — Current PinMarket Source & Delivery-Policy Reconciliation Audit

**Date:** 2026-11-30  
**Logistics repository:** `reza-bagheri66/LOGISTICS`, `main`  
**Logistics parent baseline:** `e3c27cd027dfa93760fd3114412ed54c4662f143`  
**Informational source reviewed:** `reza-7367/pinmarket-product`, `main` at `4ec77d9d0e9bcb4b24ee74b864741dbe54825427`  
**Method:** read-only GitHub source and documentation inspection. No files in the Product repository were changed.

## 1. Executive result

The user-designated current Product source was inspected. It confirms the earlier Orders/Stores boundary findings and exposes a product-policy conflict that must be resolved before Logistics can freeze its participant contracts:

1. The current Product repository's approved V1 delivery policy is **Store-managed delivery only**. Platform fleet and third-party courier integrations are explicitly deferred.
2. The Logistics V1 architecture contains platform courier operations (Mission, Assignment, Custody, courier lifecycle and Courier Finance). Those capabilities cannot be treated as compatible with the existing Product delivery policy without an explicit product-scope decision.
3. The current Orders implementation still permits cancellation from `shipped` and restores paid quantities directly to `stores.Product.stock` on any cancellation. The Product repository's approved lifecycle-remediation design says post-dispatch cancellation must not restock; physical return/receipt and inspection are required first. The remediation is documented as implementation-pending.
4. Stores has location, opening-hours, open/closed and delivery-pricing facts, but the inspected source does not expose a distinct, durable package-ready / pickup-authorized / Store-to-courier handover operation.
5. Current stock is held by `stores.Product.stock`; no executable Inventory Django app was present in the inspected source tree. Orders coordinates current stock checks and mutations. Under LOG-525, Logistics remains outside direct stock/reservation mutation.

**Disposition:** useful current-source evidence has been gathered, but no participant contract, owner approval, runtime proof, source conformance, gate promotion or implementation authorization is claimed. A product decision on delivery responsibility is now the next high-value decision.

## 2. Source provenance and reviewed files

The Product source baseline is the repository's current `main` head at the time of inspection. The exact commit is recorded above. Relevant file blob identities:

| Source file | Blob SHA |
|---|---|
| `orders/models.py` | `90f5543c55097bd0f0433627b7ec4b8ae1558178` |
| `orders/services.py` | `d5b257ca19ff6eb4811d56c63bcd23828e3bcd9e` |
| `orders/views.py` | `085b090a5c066e430bf5e042f2a9666b5bab1b3d` |
| `orders/tests.py` | `1c7879a19ace29fed3dde5bcd8f42360142ee557` |
| `stores/models.py` | `c1912811a263e00874874a8f028ae3247a2cae0a` |
| `stores/services.py` | `4d3651dcc1aabe52e35763169d6c4aac62e8c825` |
| `stores/permissions.py` | `4e95e44b90bcd4e166fddc036e3a6daea5e15f4d` |
| `stores/delivery.py` | `56a29ed2be0df035c4db0395f88a3c328e94b145` |
| `DELIVERY_RESPONSIBILITY_AND_FULFILLMENT_DESIGN_v1.md` | `a0bed5b1dc6d7c6a14674ef989f9e23c1cdf4548` |
| `VENDOR_STATUS_AND_ORDER_LIFECYCLE_REMEDIATION_DESIGN_v1.md` | `0f69893f4d8f32208944014884edd06c7a1746b1` |
| `ARCHITECTURE_DECISION_QUEUE_v1.md` | `979f2be693102c2224947f00a335a9e86263ec58` |

This is a user-directed read-only source review. It does not by itself establish the authority of every domain owner, approve a published integration contract, or prove deployed/runtime behavior.

## 3. Orders — current source facts

### 3.1 Order and VendorOrder boundary

- One parent `Order` can contain one `VendorOrder` per Store.
- `OrderItem` references the legacy `stores.Product` and snapshots price and quantity.
- `VendorOrder` currently has `pending`, `processing`, `shipped`, `completed`, and `cancelled` states.
- Store members operate the VendorOrder workflow. OWNER/MANAGER/STAFF can access their Store's paid VendorOrders; only the real OWNER or MANAGER can cancel. The ordinary status transitions are initiated through the seller-facing status view.
- `shipped` is currently a Store-side status transition. It is not evidence of a separate carrier acceptance, physical custody transfer, or delivery proof.

### 3.2 Critical cancellation / stock mismatch

Current `VendorOrder.ALLOWED_TRANSITIONS` permits `shipped → cancelled`. In `VendorOrder.change_status()`, when the parent Order is paid and the new status is `cancelled`, item quantities are added back to `Product.stock` without checking the prior VendorOrder state or proving physical return/inspection.

The current tests include generic paid-cancellation stock restoration and duplicate-cancellation idempotency. They do not establish the required post-dispatch return/inspection boundary. Test source was read; tests were **not run**.

This conflicts with the approved Product remediation design:
- paid cancellation before dispatch may restore the committed quantity once;
- shipped/post-dispatch cancellation must not immediately restore sellable stock;
- a separate return/recovery case and physical receipt/inspection are required;
- only the accepted sellable quantity may be restocked;
- damaged/unsellable goods must not enter sellable stock.

The remediation document explicitly states that implementation is pending. Therefore this is a confirmed current-code/policy mismatch, not a completed upstream fix.

### 3.3 Payment / eligibility limitations

- `finalize_payment()` locks Order, VendorOrder, Store and Product rows in deterministic order, validates the complete set, decrements stock all-or-nothing and then marks the parent Order paid.
- The current source uses a Boolean `Order.paid`; README states that payment is still a simulator and a real gateway is not connected.
- The inspected payment validation checks Product active and Store active/open. The approved remediation document also notes that `Vendor.is_active` is not currently enforced consistently in discovery/detail/payment paths.
- A Logistics eligibility contract must not interpret a seller-entered status or the simulator's Boolean as carrier handover evidence.

## 4. Stores and Product — current source facts

- `Store` owns its Vendor link, origin address/coordinates, generated geography location, approval state, manual open/closed switch, weekly hours and store delivery configuration.
- `StoreMembership` has OWNER, MANAGER and STAFF roles. OWNER validity is checked against the current Vendor owner.
- `Product` is a Store-owned model in `stores/models.py`; its mutable stock balance is `Product.stock`.
- No executable `inventory` Django app/package was present in the inspected application tree. Separate Inventory architecture material, if present elsewhere in the Product repository, does not constitute an installed runtime participant.
- The inspected Store/Product source does not expose a distinct durable readiness assertion for a specific order/package, a pickup authorization, or an independently recorded Store-to-courier handover.
- `Store.is_open`, weekly schedule, `VendorOrder.processing`, delivery radius and delivery fee are not substitutes for package readiness or pickup authorization.
- The Store delivery calculation is based on Store-configured free/paid mode, base fee and straight-line distance. It is a Store delivery-pricing rule, not a Carrier booking quote, courier payable or Logistics freight tariff.

## 5. Product delivery policy — blocking scope conflict

The current Product repository contains an owner-delegated and approved V1 policy in `DELIVERY_RESPONSIBILITY_AND_FULFILLMENT_DESIGN_v1.md` and `ARCHITECTURE_DECISION_QUEUE_v1.md`:

- Store-managed delivery only in V1;
- Store remains responsible for packing, dispatch, delivery execution and customer coordination;
- no platform fleet, no third-party courier integration and no customer pickup in V1;
- Store receives the delivery fee as a pass-through, excluded from platform commission;
- no partial shipment in V1.

The Logistics architecture, in contrast, designs platform courier Missions, Assignments, Custody, delivery evidence and internal Courier Finance. LOG-525 limits Logistics to store-to-customer customer-order transport but does not itself record an explicit supersession of the Product repository's Store-managed-only delivery decision.

This is a product-scope conflict, not a technical detail that can safely be resolved by silently choosing one side.

### Required product-owner disposition

Choose one:

**A. Preserve the existing Store-managed V1 policy.** Logistics courier fleet/dispatch/assignment/Courier Finance operations must be deferred or reframed. Logistics may only provide the explicitly approved platform recordkeeping/orchestration that does not take over physical delivery responsibility.

**B. Supersede the existing Store-managed V1 policy and approve platform-managed PinMarket courier delivery.** The Product delivery policy and Orders/Stores contracts must then be revised by their authorized owners in the Product workstream. Logistics must not edit those Product files or assume the change is already implemented.

No choice is inferred in this audit.

## 6. Logistics boundary and impact

The findings are consistent with the existing Logistics domain ownership decisions:
- Orders owns Order/VendorOrder identity, commercial fulfillment intent, cancellation and parent-order completion.
- Stores owns Store identity, origin and Store operational/readiness facts.
- Current stock remains in Stores Product and is coordinated upstream by Orders.
- Logistics owns only its own Shipment/Mission/Assignment/Custody/transport facts and must not mutate Product stock or independently cancel/complete Orders.
- A physical handover must be a distinct attributable fact; a Store status label is not sufficient.
- Post-dispatch return, Store receipt, inspection, stock disposition and refund are separate owner facts.

P0 dispositions are not promoted by this audit. In particular:
- P0-03 remains **SOURCE CHANGE REQUIRED** until the upstream shipped-cancellation stock behavior is corrected under its owner and backed by appropriate evidence.
- P0-01/P0-02 remain open for exact Orders eligibility/readiness/authority contracts and proof.
- P0-06 remains open for return, receiving, inspection and stock-disposition authority/contracts.
- G3/G4 and H4 execution/freeze/implementation gates remain as recorded in Session 03.27.

## 7. Verification and non-claims

- Product repository tree and the listed current source/document files: **INSPECTED READ-ONLY**.
- Product source commit: recorded as `4ec77d9d0e9bcb4b24ee74b864741dbe54825427`.
- Tests: **NOT RUN**.
- GitHub Actions / CI: **NOT RUN**.
- PostgreSQL catalog, deployed database and concurrency behavior: **NOT INSPECTED / NOT RUN**.
- Provider sandbox / real payment / carrier runtime: **NOT RUN**.
- Product repository code, migrations, data, branches and Git history: **NOT MODIFIED**.
- Logistics API/event schemas, ORM, FK, SQL/DDL, migrations and application code: **NOT CREATED OR MODIFIED**.
- No domain-owner acknowledgement, external evidence package, contract freeze, physical design freeze or implementation authorization was obtained.

## 8. Next action

The next step is not another broad repository audit. It is the explicit product-owner decision in §5 on whether Logistics V1 is allowed to take over physical delivery from the Store. After that decision, review only the contracts and upstream changes affected by the selected mode. Preserve all existing proof IDs and gate dispositions.

