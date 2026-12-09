# LOG-895 — expanded O1 Store/User and order-writer inventory

**Date:** 2026-12-09  
**Repository / branch:** `reza-7367/LOGISTICS` / `main`  
**Reviewed main HEAD:** `5bdb571547352562c4d0e5446a5d55f2e8c0d863`  
**Review type:** read-only source inventory and lock-order reconciliation. No application code, SQL, Django command, test, workflow, database, production or runtime action was executed.

## 1. Executive disposition

**O1 remains OPEN / EVIDENCE-FIRST.** LOG-889 proves a reciprocal deadlock for its exact controlled Checkout/Review schedule. This expanded source pass identifies two additional Store-first/User-lock paths and one separate Store/Order lock-order anomaly that must be included before choosing a remediation.

New source-supported candidates:

1. `stores.services.add_store_member`: Store `FOR UPDATE` → owner-membership `FOR UPDATE` → target User `FOR UPDATE`. The target cannot be the actor or current Store owner, but source does not prohibit that target from simultaneously being a Checkout buyer.
2. `stores.services.reactivate_store_member`: same Store-first → target User `FOR UPDATE` pattern for an inactive existing membership. A Checkout buyer can be such a former member.
3. `stores.services.record_store_return_inspection`: starts with a `StoreReturnReceipt.select_for_update().select_related("store", "vendor_order", "fulfillment_authorization")` query. Its joined lock scope includes Store and VendorOrder but does not lock the parent Order first, unlike the Order → VendorOrder → Store sequence used by the adjacent return-receipt, readiness, handover, non-handover, payment and fulfillment paths. This is a separate lock-order risk (previously flagged as S10/P1); exact PostgreSQL acquisition order and a cycle remain unproven.

The ownership-transfer path is importantly different: `transfer_store_ownership` uses `select_for_update(no_key=True)` on the target User. PostgreSQL's `FOR NO KEY UPDATE` is compatible with the FK `KEY SHARE` lock implicated by Checkout, so it must not be grouped with the default `FOR UPDATE` paths above as the same reverse edge.

No ORM change, `of=("self",)`, `no_key=True` change, schema/migration change, or production remediation is proposed as an accepted decision in this audit.

## 2. Reviewed source baseline

The following current-main source files were inspected for row writes, lock acquisition, relationship joins, admin bypasses and transaction boundaries:

| File | Blob SHA |
|---|---|
| `stores/models.py` | `326ae776a51c46207907ad2e1825050a73669086` |
| `stores/services.py` | `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328` |
| `stores/review_services.py` | `0377c683baad74ccb93b12a04d2359879dda1938` |
| `stores/views.py` | `2f2af2a06187bb78e503209ddf8d6fd6fd6ebe07` |
| `stores/admin.py` | `85bea19547ea10c111408abad7067aaae56f06c5` |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` |
| `orders/services.py` | `d149e6de8becb0ce720b5b245e33054e6f3b3443` |
| `orders/views.py` | `15313bb5892f185fef0123410f17c1ce60a570cf` |
| `orders/outbox.py` | `b45ed1872821bf63dc77c9abb69af8740953df8b` |
| `orders/admin.py` | `87eac046f56c6fc0a8a4c689bad563ce335571da` |
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` |
| `accounts/views.py` | `00aac653f57379ffe5e7d76bdc0c531f83aca49c` |
| `accounts/admin.py` | `6b0aa68fb0c2b914aff170f486a8b0c37312099d` |
| `cart/cart.py` | `380d7add29798ac1ccd99c26de664886bcb1f51d` |

Also reviewed the relevant Logistics integration, Mission, Operations, Pickup and Shipment service/model modules for direct Store/User locking and Store-evidence interactions. This is a focused current-source inventory of the identified Store/User and Orders/Store surfaces, not a proof that every dynamic, external, shell, direct-SQL or deployment-specific writer in the whole repository is enumerated.

## 3. Lock-order inventory

### 3.1 Checkout and Review — accepted bounded evidence

**Checkout — `orders.views.order_create`**

The first order-creation atomic block inserts optional `UserAddress(user=buyer)`, then `Order(user=buyer)`, then `VendorOrder(store=...)`, then OrderItems. It has no explicit User/Store `select_for_update()` in that block. A4 observed the real Checkout request at COMMIT waiting behind a Store holder while an independent buyer-User `FOR UPDATE NOWAIT` probe returned `55P03`, with and without the optional saved-address insert. LOG-889 then proved a reciprocal deadlock with the real Review service under its controlled interleaving. The harness deliberately stages the real deferred Order.user FK check IMMEDIATE then DEFERRED before VendorOrder insertion; natural unmodified timing is not established.

**Review — `stores.review_services.review_store_edit_request`**

Its first locking query is `StoreEditRequest.objects.select_for_update().select_related("store", "submitted_by").get(...)`, with no `of=` target. It then explicitly locks Store again. A5 observed Store-before-submitter-User for the exact query, fixture and plan. LOG-889 proves the controlled reciprocal Checkout/Review cycle, but not natural production timing.

### 3.2 Additional Store-first/User-lock candidates

| Writer | Source lock prefix | Assessment |
|---|---|---|
| `add_store_member` | `_lock_store` (Store `FOR UPDATE`) → owner membership `FOR UPDATE` → target User default `FOR UPDATE` → target membership | **Conditional reverse-edge candidate.** Default User `FOR UPDATE` conflicts with Checkout's FK `KEY SHARE`. Target may be a buyer; source excludes actor and current owner only. |
| `reactivate_store_member` | Store `FOR UPDATE` → owner membership `FOR UPDATE` → target User default `FOR UPDATE` → target membership | **Conditional reverse-edge candidate.** Same lock-mode conflict; target must have inactive membership and may also be the Checkout buyer. |
| `transfer_store_ownership` | Store `FOR UPDATE` → owner membership → target User `FOR NO KEY UPDATE` → memberships/vendor | **Not the same FK reverse edge.** `no_key=True` uses the weaker row-lock mode compatible with FK `KEY SHARE`; this distinction is already intentional in the C1 remediation. Other lock interactions are not certified by this observation. |
| `submit_store_edit_request` / `store_edit` | Store `FOR UPDATE` → membership read / pending-request check → StoreEditRequest insert | Store-first, but no explicit User `FOR UPDATE`. The insert references `submitted_by`; no runtime lock-mode/timing qualification for this FK is claimed here. |
| `nominate_store_courier` / `revoke_store_courier` | Store `FOR UPDATE` → owner membership / nomination rows | No explicit User row `FOR UPDATE`; actor is stored as a User FK. Do not equate this with the add/reactivate candidate without lock-mode evidence. |
| `update_store_member_role` / `deactivate_store_member` | Store `FOR UPDATE` → membership `FOR UPDATE` | Target User row is not explicitly locked. These paths remain in the broader membership inventory but are not the same User-row reverse edge. |

The add/reactivate source guards do not establish that the target User is not concurrently buying from the same Store. Therefore these two services must be included in the next bounded writer-pair qualification; the LOG-889 result cannot be assumed to cover them.

### 3.3 Order-first Store writers

The following Store-side transactional services explicitly follow the common prefix:

- `record_store_order_readiness`: Order → VendorOrder → Store → fulfillment authorization → readiness event.
- `record_store_return_receipt`: Order → VendorOrder → Store → authorization → receipt.
- `record_store_package_handover`: Order → VendorOrder → Store → authorization → handover evidence.
- `record_store_package_nonhandover_attestation`: Order → VendorOrder → Store → authorization → non-handover evidence.

Orders-side services align with the same broad prefix:

- `finalize_payment`: Order → VendorOrders (ordered by pk) → Stores (ordered by pk) → Products (ordered by pk).
- `authorize_vendor_order_fulfillment` and `revoke_vendor_order_fulfillment_authorization`: Order → VendorOrder → Store → authorization.
- `VendorOrder.change_status`: Order → VendorOrder before authorization, handover/custody and (for cancellation) Product work.
- `cancel_unpaid_order`: Order → VendorOrders, then the VendorOrder status transition path.
  
These source prefixes are consistent at the named parent-resource boundary. This does not certify every joined-query lock target, trigger, FK check, sibling-resource ordering or cross-domain wait edge.

### 3.4 Return-inspection anomaly — separate P1 candidate

`record_store_return_inspection` currently does:

```python
locked_receipt = StoreReturnReceipt.objects.select_for_update().select_related(
    "store", "vendor_order", "fulfillment_authorization"
).get(pk=receipt.pk)
```

The query locks the receipt and, absent an `of=` restriction, its lockable joined rows. The related model fields are direct FKs to Store, VendorOrder and fulfillment authorization. It does **not** first lock the parent Order. By contrast, receipt creation and the neighboring readiness/handover/non-handover and Orders fulfillment paths lock Order before VendorOrder and Store.

This is a source-visible lock-scope/order discrepancy, not proof of a deadlock. PostgreSQL's actual row acquisition order for the joined statement, and whether a conflicting concurrent workflow reaches the necessary wait point, have not been observed in a dedicated experiment. Keep the prior S10/P1 concern OPEN. Do not assume changing the joined query to `of=("self",)` alone is a complete fix; the service still needs a deliberate parent-resource serialization strategy if concurrency evidence confirms the risk.

### 3.5 Account, cart, admin and command writers

- `accounts.profile_view` updates the authenticated User via ModelForm and creates/updates/deletes UserAddress rows. The default-address path performs bulk `is_default=False` updates before saving the selected address. These paths do not acquire a Store row lock or an explicit User `FOR UPDATE`; they can be blockers or race participants but are not by themselves a Store→User reverse-lock cycle.
- `UserAdmin` permits ordinary admin changes and deletion of users other than the acting admin's own account (subject to Django Collector and database PROTECT relationships). `UserAddressAdmin` uses default ModelAdmin CRUD. These are privileged direct-write surfaces outside the explicit service lock protocol.
- `StoreAdmin` exposes `list_editable=("is_active",)` and default add/change/delete behavior; existing-object editing hides `vendor`, but StoreAdmin writes do not call the Store service lock protocol. The default delete action can invoke Django Collector across Store dependents. Treat this as a privileged maintenance/deletion lane, not as evidence of a globally enforced lock order. `ProductAdmin` also provides direct Product CRUD.
- `StoreEditRequestAdmin` disables add/delete and routes review POSTs through `review_store_edit_request`. Courier nomination and Store handover/non-handover evidence admins are read-only.
- `OrderAdmin` disables add/change but permits superuser deletion; `VendorOrderAdmin` disables add/change/delete. This deletion lane belongs in the separate C3/C4/cascade review.
- Cart persistence writes the user's database Cart and CartItems in a transaction, but does not explicitly lock Store or User rows. The Outbox worker changes Orders Outbox delivery state through its guarded service and does not directly lock Store/User.
- The inspected Logistics services principally lock Shipment, Mission, Assignment, Pickup and Inbox resources. Store-side handover/return evidence is written through the Store services described above; no additional direct Store/User row-lock prefix was established by this pass.

### 3.6 Schema/trigger qualification boundary

This pass reads Django model declarations and application source. It does not infer that every User/Store FK is deferred, immediate, or acquired in a particular trigger order. A4/E1/LOG-889 runtime evidence applies only to the exact captured constraints and controlled schedule. StoreMembership, StoreEditRequest, StoreCourierNomination and Store evidence FK timing/trigger behavior require separate catalog/runtime qualification before they are used as hard edges in a wait-for graph.

## 4. Consolidated candidate graph

| Candidate edge | Evidence | Current status |
|---|---|---|
| Checkout buyer User → Store | A4 natural Checkout COMMIT wait prefix; LOG-889 controlled deadlock schedule | **Observed / controlled deadlock proven** |
| Review Store → submitter User | A5 exact joined-query NOWAIT observations; LOG-889 reciprocal schedule | **Observed / controlled deadlock proven** |
| add/reactivate Store → target User | Direct source `FOR UPDATE` after Store lock; target may be Checkout buyer | **Source candidate only; runtime unqualified** |
| Return inspection receipt/joined Store+VendorOrder without Order → Order-first paths | Direct joined `FOR UPDATE` source shape; known S10/P1 | **Source candidate only; runtime unqualified** |
| Transfer Store → target User `NO KEY UPDATE` | Explicit `no_key=True` | **Not an FK KEY SHARE conflict edge** |
| Account profile/admin User updates | Direct User writes, no Store lock prefix | **Writer surface; not a demonstrated cycle** |
| Store admin CRUD / Store deletion | Direct privileged Store writes / Collector path | **Unqualified maintenance and cascade lane; C3/C4 separate** |

## 5. Remediation hypotheses — not decisions

The source evidence suggests three narrow hypotheses to test, not immediate changes:

1. **Review query lock scope:** test whether locking only the StoreEditRequest row in the joined query (for example a scoped row mark) while retaining the later explicit Store lock removes the unnecessary submitter-User edge without weakening request/store serialization. The LOG-889 result alone does not establish that this is sufficient for all writers.
2. **Membership target User lock mode/order:** test whether the add/reactivate service truly needs default `FOR UPDATE`, or whether `FOR NO KEY UPDATE` is sufficient to revalidate `is_active` while avoiding conflict with FK `KEY SHARE`. Alternatively evaluate a consistent User-before-Store acquisition order. Any choice must account for owner authorization, account deactivation/deletion and all other Store writers.
3. **Return inspection parent serialization:** compare the current receipt-joined lock scope with an explicit Order → VendorOrder → Store → Authorization → Receipt sequence. Preserve receipt idempotency, append-only evidence and the invariant that inspection does not mutate stock.

No hypothesis is accepted. Do not change ORM, models, migrations, triggers, constraints, production configuration or database design until focused concurrency evidence and a complete relevant-writer review support a specific remedy.

## 6. Next bounded evidence plan

Subject to the applicable owner execution gate, the smallest useful next evidence slices are:

1. **Membership candidate A:** disposable PostgreSQL two-worker test using the real Checkout view and real `add_store_member` service, with the Checkout buyer as the target member; capture exact User/Store row identities, SQL, lock modes, `pg_blocking_pids`, NOWAIT probes, server deadlock report and cleanup.
2. **Membership candidate B:** same protocol using a pre-existing inactive membership and the real `reactivate_store_member` service. Keep it a separate case so one result does not stand in for the other.
3. **Return-inspection S10:** a separate two-worker schedule that exercises the real `record_store_return_inspection` path against an Order-first operation for the same VendorOrder. First capture the joined SQL and all row-mark targets; only then decide whether a controlled wait-for experiment is well-defined.

These are not authorized by this read-only source audit. No SQL, Django command, test or workflow was run here. The next experiment proposal must specify exact fixtures, actor/target relationships, lock expectations, timeouts, rollback proofs and teardown before dispatch.

## 7. Gate disposition

| Gate | Status |
|---|---|
| A4 / C2 | CLOSED for exact saved-address and no-address Checkout observations |
| A5 | CLOSED for exact review query/fixture/plan |
| LOG-889 | CLOSED / PASS for exact controlled Checkout/Review interleaving |
| O1 expanded source inventory | **PARTIALLY MAPPED / OPEN** |
| add/reactivate candidate runtime qualification | OPEN |
| S10 return-inspection lock-order qualification | OPEN / P1 |
| C3/C4 cascade/deletion review | Separate / OPEN |
| Physical Design Freeze | **NO** |
| Global Implementation Authorization | **NO-GO** outside separately approved narrow slices |

## 8. Conclusion

LOG-889 establishes one real, controlled reciprocal deadlock, but it does not close O1. The source inventory adds two more plausible Store→User reverse-lock candidates and retains the previously identified return-inspection parent-lock discrepancy. The current evidence supports investigation of the Review joined lock scope, membership User lock mode, and return-inspection serialization as three distinct questions. It does not support an immediate ORM or schema patch, nor a claim that the global Store/User/Order lock graph is complete.

