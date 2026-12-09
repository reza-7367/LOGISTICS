# LOG-899 — Return Inspection reverse-edge and competing-writer source audit

**Date:** 2026-12-10  
**Repository / branch:** `reza-7367/LOGISTICS` / `main`  
**Reviewed HEAD:** `8428b0827084fef029c25faeb10b72857d8b3d1f`  
**Review type:** read-only source/lock-graph reconciliation after LOG-898. No code, SQL, test, Django command, workflow dispatch, database or production action was performed.

## 1. Executive disposition

**LOG-898 is accepted for its exact runtime scope.** Run [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) passed on the reviewed HEAD. The independently inspected evidence artifact is `16337035793`; its ZIP SHA-256 is `fd09e9cf49aaae4f7579a34fd5f4abbea1166fb696f75f5eb50a9d8c6ac2967c`, and all six payload entries in `SHA256SUMS` verified.

The actual Return Inspection service held the Receipt, Store, VendorOrder and fulfillment-authorization rows. The parent Order was not held by that transaction. The actual Order-first return-receipt writer acquired Order and waited on the inspection-held VendorOrder; the inspection transaction had no observed wait edge back to Order. Both services completed after release and cleanup passed. PostgreSQL did **not** report a deadlock; the report explicitly sets `deadlock_claim=false`.

This follow-up reviewed the remaining application paths that can overlap those resources. **No source-supported reverse edge from Return Inspection back to the parent Order was found.** The current evidence therefore supports a bounded one-way serialization observation plus a source-visible lock-scope/order discrepancy; it does not support calling Return Inspection a reproduced deadlock. S10/P1 is narrowed but remains OPEN pending a deliberate business-invariant/physical-design decision and broader writer/trigger qualification.

## 2. Baseline and inspected source identities

| File | Blob SHA |
|---|---|
| `stores/services.py` | `9260c4a839b596e9f2d1c7b48bb38f54ee0fc328` |
| `stores/models.py` | `326ae776a51c46207907ad2e1825050a73669086` |
| `stores/permissions.py` | fetched from reviewed HEAD; read-only permission query |
| `orders/services.py` | `d149e6de8becb0ce720b5b245e33054e6f3b3443` |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` |
| `stores/admin.py` | fetched from reviewed HEAD; no Return Receipt/Inspection admin writer found |
| `orders/admin.py` | fetched from reviewed HEAD; Order deletion is superuser-only |

The source review focused on `record_store_return_inspection`, `record_store_return_receipt`, Store readiness/handover/non-handover writers, Orders fulfillment authorization/revocation, `VendorOrder.change_status`, Return Receipt/Inspection model constraints, permission lookup behavior and admin write surfaces.

## 3. Exact runtime evidence carried forward from LOG-898

- Workflow: [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185), SUCCESS; commit `8428b0827084fef029c25faeb10b72857d8b3d1f`.
- Environment: PostgreSQL 18.6 / PostGIS 3.6.4; pinned A4 51-migration disposable schema.
- Artifact: `16337035793`; ZIP SHA-256 `fd09e9cf49aaae4f7579a34fd5f4abbea1166fb696f75f5eb50a9d8c6ac2967c`; all six internal checksums pass.
- NOWAIT footprint while inspection was paused: Receipt `55P03`, Store `55P03`, VendorOrder `55P03`, Authorization `55P03`, parent Order `ACQUIRED`.
- Writer wait: the real Order-first receipt writer waited on the inspection backend while its SQL targeted `orders_vendororder`; it held the parent Order (`55P03` from the independent Order probe). The inspection backend had no blocker/wait edge.
- Both workers completed; expected receipt/inspection counts matched; no residual experiment backend; cleanup passed.
- Classification: `ONE_WAY_SERIALIZATION_OBSERVED`; not a deadlock reproduction and not a universal safety claim.

## 4. Return Inspection's complete service path

The transaction in `record_store_return_inspection` proceeds as follows:

1. One joined `StoreReturnReceipt.select_for_update().select_related("store", "vendor_order", "fulfillment_authorization")` query locks the receipt and lockable joined rows. The parent Order is not joined or explicitly locked.
2. `get_store_membership_or_404` reads the actor's active StoreMembership with related Store/User/Vendor data. It does not use `select_for_update()`.
3. The service validates the result and idempotency key.
4. It reads any existing StoreReturnInspection by idempotency key, then checks whether one already exists for the receipt. Those queries use `select_for_update()` on the inspection table, but they do not acquire a parent Order lock.
5. It inserts one immutable StoreReturnInspection row. Its FKs are to the already locked receipt and the inspecting User; its one-to-one receipt constraint and unique idempotency key enforce uniqueness. The model's save/delete guards prohibit ordinary update/delete.

No later service step reads or locks the parent Order, VendorOrder, Store or authorization in a new reverse order. The permission query is a read, not a row-locking membership writer.

## 5. Competing writer map

| Concurrent path | Source lock prefix / behavior | Relevance to Inspection |
|---|---|---|
| `record_store_return_receipt` | Order → VendorOrder → Store → Authorization → receipt checks/insert | **Runtime-qualified by LOG-898:** waits at VendorOrder while Inspection holds VendorOrder; no reverse wait observed. |
| `record_store_order_readiness` | Order → VendorOrder → Store → Authorization → readiness evidence | Same parent-first prefix. Its normal business precondition is VendorOrder `processing`, whereas Return Inspection requires a receipt created after shipment; state/fixture compatibility must be established before treating it as a live same-row contender. |
| `record_store_package_handover` | Order → VendorOrder → Store → Authorization → readiness/nomination/evidence | Same parent-first prefix; normal `processing` precondition makes overlap with a post-shipment return inspection conditional rather than assumed. |
| `record_store_package_nonhandover_attestation` | Order → VendorOrder → Store → Authorization → attestation | Same parent-first prefix; the same lifecycle compatibility caveat applies. |
| `authorize_vendor_order_fulfillment` / `revoke_vendor_order_fulfillment_authorization` | Order → VendorOrder → Store → Authorization | Parent-first. Authorization/revocation is tied to pre-dispatch/processing lifecycle; no Inspection→Order reverse edge is present in Inspection itself. |
| `VendorOrder.change_status("completed")` | Order → VendorOrder; completion transition does not then acquire Store | Can overlap a shipped receipt/inspection lifecycle. It can wait behind Inspection's VendorOrder lock, but the inspected service does not then request Order. |
| `add_store_member` / `reactivate_store_member` | Store → membership → target User, with target User `FOR UPDATE` | These are proven reciprocal deadlock candidates with Checkout in their own exact LOG-897 schedules. Inspection holds Store, but its membership authorization query is read-only and its insert's User FK lock occurs after it already holds Store. The membership writer must obtain Store before its target User lock, so the reviewed source does not establish a cycle with Inspection. |
| Store/User/Order admin CRUD and deletion | Privileged default admin/collector paths, not governed by the explicit service lock protocol | Separate privileged/cascade lane. Return Receipt's Store/VendorOrder/Authorization FKs and Inspection's receipt FK use `PROTECT`; Order deletion is superuser-only. These paths are not certified by LOG-898 and remain part of the broader C3/C4/admin inventory. |

No ReturnReceipt/ReturnInspection admin class is registered in the inspected `stores/admin.py`. The current service path is therefore the identified ordinary application writer for inspection evidence; this is not a proof against arbitrary shell/direct-SQL/maintenance writers or unreviewed deployment code.

## 6. Lock-graph interpretation

The supported bounded edge is:

`Order-first writer: Order held → waits for VendorOrder held by Inspection`

The reverse edge required for a deadlock would have to arise after Inspection acquired its joined locks and then attempted to acquire a resource held by the Order-first writer. The reviewed Inspection service does not subsequently lock Order. Its membership check is a normal read; its inspection-table queries are scoped to inspection rows; and its insert references the receipt and actor User. LOG-898 directly observed no Inspection blocker while the Order-first writer waited.

The joined SELECT's physical acquisition sequence among Receipt, Store, VendorOrder and Authorization is **not** proven by table order in the SQL text or by the NOWAIT set-membership probes. LOG-898 confirms which rows were held, not a total row-lock ordering. Nor does one observed schedule cover all plans, isolation/trigger paths, direct writes, admin cascades or future callers.

## 7. Conclusions and open questions

1. **Closed for exact scope:** LOG-898 runtime lock-footprint and one-way serialization acceptance.
2. **Not proven:** a Return Inspection ↔ Order-first writer deadlock; no PostgreSQL `40P01` or reciprocal wait graph exists for this workflow.
3. **Narrowed but open:** S10/P1 is a lock-scope/order discrepancy. The specific Order-first return-receipt interaction is observed to serialize one-way; the service source does not expose a reverse Order lock request. This removes the basis for treating that exact pair as a demonstrated deadlock, but does not establish global safety or resolve the design question of whether inspection should serialize on Order as a business invariant.
4. **Still separate:** C3/C4 deletion/cascade and privileged maintenance paths; broader O1 writer/trigger inventory; the already proven Checkout/Review and Checkout/member controlled cycles.
5. **No remediation decision:** do not add an Order lock, change joined locking to `of=("self",)`, or alter FK/constraint behavior based only on these observations.

## 8. Next gate

No additional Return Inspection deadlock workflow is justified by the currently identified ordinary service paths: the candidate reverse edge is absent from the inspected transaction path. The next useful step is a read-only business-invariant review with the owner: decide whether an inspection must serialize against Order state transitions even when it does not mutate Order, and separately close the C3/C4/admin/cascade inventory. If a concrete reverse-edge writer or required invariant is identified, prepare a new minimal disposable-only experiment with exact source and fixture preconditions and obtain its own explicit authorization before running it.

**Global gates remain unchanged:** O1 PARTIALLY MAPPED / OPEN; C3/C4 separate; Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO** outside separately approved narrow slices. No code, ORM, model, migration, SQL, test, workflow, schema, trigger or production setting was changed or executed in LOG-899.
