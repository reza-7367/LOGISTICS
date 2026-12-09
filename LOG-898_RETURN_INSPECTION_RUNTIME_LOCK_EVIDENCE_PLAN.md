# LOG-898 — Return Inspection runtime lock-footprint and one-way serialization

**Date:** 2026-12-10  
**Repository / branch:** `reza-7367/LOGISTICS` / `main`  
**Scope:** disposable PostgreSQL runtime evidence for the existing Store Return Inspection and Order-first Store Return Receipt services.  
**Execution status:** merged and manually executed; accepted for the exact bounded runtime lock-footprint / one-way serialization scope. See the LOG-898 result below and the LOG-899 source audit.

**Current repository status (2026-12-10):** PR #32 merged to `main` with merge commit `2773b23cea1ea3eb9cc4b6b0530c8e7f28989d25`. The workflow is active at [wp02-log898-return-inspection-runtime](https://github.com/reza-7367/LOGISTICS/actions/workflows/wp02-log898-return-inspection-runtime.yml); owner-dispatched run [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185) succeeded.

## 1. Purpose and classification

LOG-897's corrected Run #2 established the generated SQL and plain EXPLAIN shape for the inspection query, but did not measure physical runtime row locks. LOG-898 qualifies that gap using the real services:

- `stores.services.record_store_return_inspection`
- `stores.services.record_store_return_receipt`

This is a **runtime lock-footprint and one-way serialization experiment**, not a deadlock reproduction. The intended observation is that the inspection transaction locks its receipt and joined Store, VendorOrder and fulfillment-authorization rows; a separate Order-first receipt writer can acquire the parent Order and then wait on the inspection-held VendorOrder. The inspection worker should have no wait edge on the parent Order.

A successful run supports only this exact disposable schedule. It does not prove that every production interleaving is safe, that no other writer creates a reverse edge, or that a deadlock is impossible elsewhere.

## 2. Disposable fixture

A fresh job-local PostgreSQL 18.6 / PostGIS 3.6 service is created for each workflow run. The workflow applies the pinned A4 51-migration manifest and refuses any database other than `test_pinmarket_wp02_e1_disposable` on `127.0.0.1`.

The harness seeds only disposable records:
- one active User who owns a Vendor and Store;
- one active OWNER StoreMembership for that User;
- one paid Order and a VendorOrder seeded in an already-shipped historical state;
- one ACTIVE fulfillment authorization with its normal activation outbox event;
- one StoreReturnReceipt attached to that VendorOrder and authorization.

The shipped state is a fixture precondition, not a test of the Logistics custody/shipping transition. No application endpoint or production database is used.

## 3. Phase A — SQL and plan

The harness compiles the same Django queryset used by the real inspection service:

```python
StoreReturnReceipt.objects.select_for_update().select_related(
    "store", "vendor_order", "fulfillment_authorization"
).filter(pk=receipt_id)
```

It records the exact SQL and SHA-256, and executes plain `EXPLAIN (FORMAT JSON, VERBOSE, COSTS, SETTINGS)` inside `transaction.atomic()`. `EXPLAIN ANALYZE` is disabled. The audit checks that the SQL contains the locking clause and the four expected joined relations, and does not explicitly join the parent Order.

SQL/plan output alone is not treated as proof of physical row locks.

## 4. Phase B — actual runtime lock footprint

Worker A invokes the real `record_store_return_inspection` service. A harness-only Django execute wrapper pauses immediately after the real joined `SELECT ... FOR UPDATE` has executed, leaving the service transaction open.

While A is paused, independent PostgreSQL connections issue `FOR UPDATE NOWAIT` probes against:
- StoreReturnReceipt;
- Store;
- VendorOrder;
- VendorOrderFulfillmentAuthorization;
- parent Order.

Expected footprint for this exact query: the four joined rows return SQLSTATE `55P03`; the parent Order probe acquires its lock and is rolled back. This directly measures the held rows rather than inferring them only from the SQL or EXPLAIN plan.

## 5. Phase C — Order-first serialization

While Worker A remains paused, Worker B invokes the real `record_store_return_receipt` service with a distinct shipment/attempt/idempotency tuple for the same Store, VendorOrder and active authorization.

That service's source lock order is Order → VendorOrder → Store → Authorization. The observer records:
- B's actual wait event, blocking SQL targeting `orders_vendororder`, and `pg_blocking_pids`;
- whether A is the blocker;
- whether A itself has any blocker;
- B's parent-Order lock while B is waiting;
- PID-scoped `pg_locks` rows and PostgreSQL service logs.

After evidence capture, the harness releases A. Both real service calls must complete, leaving exactly two receipts and one inspection for the original receipt.

### Acceptance

Classify as `ONE_WAY_SERIALIZATION_OBSERVED` only if all of these are true:
1. the real inspection joined locking SELECT is observed and paused;
2. NOWAIT probes confirm locks on Receipt, Store, VendorOrder and Authorization;
3. the parent Order NOWAIT probe succeeds before Worker B starts;
4. the real Order-first receipt writer is observed waiting on Worker A specifically while its blocking SQL targets `orders_vendororder`;
5. Worker A has no observed wait edge back to the parent Order / Worker B;
6. Worker B is shown to hold the parent Order while waiting;
7. both real services complete successfully after release;
8. the final fixture evidence counts match expectations and cleanup leaves no experiment backends.

Any missing probe, missing wait edge, service error, timeout, unexpected count, checksum failure or cleanup failure is inconclusive/fail-closed. A green workflow means this bounded acceptance contract passed; it is not a general deadlock-safety certification.

## 6. Workflow and evidence handling

Proposed workflow:
`.github/workflows/wp02-log898-return-inspection-runtime.yml`

Harness:
`.github/scripts/wp02_log898_return_inspection_runtime.py`

Controls:
- `workflow_dispatch` only; no push, pull_request, schedule or automatic dispatch trigger;
- explicit `refs/heads/main` guard;
- pinned LOG-897 application/migration baseline and source blob hashes;
- one job-local disposable PostgreSQL/PostGIS service;
- A4's exact 51 migrations and manifest hash;
- Python compilation before database migration;
- bounded lock wait logging, worker timeouts and backend cleanup;
- always-uploaded evidence artifact with internal SHA256SUMS;
- no Full Suite, production DB, application code, ORM, model, migration, schema, trigger or production-setting changes.

The workflow is manual-only and main-only. The owner manually dispatched it on `main`; run `48408339185` completed successfully. No repeat dispatch is needed for this accepted evidence.

## 7. Governance

LOG-898 does not authorize a remediation or physical-design change. In particular, it does not authorize adding an Order lock to inspection or restricting the joined lock target with `of=("self",)`. Any proposed code change requires a separate business-invariant review and explicit approval.

O1 remains **PARTIALLY MAPPED / OPEN**. C3/C4 remain separate. Physical Design Freeze remains **NO**. Global Implementation Authorization remains **NO-GO** outside separately approved narrow slices.


## 8. LOG-898 accepted execution result (2026-12-10)

Run [48408339185](https://github.com/reza-7367/LOGISTICS/actions/runs/48408339185), attempt 1, succeeded on `main` commit `8428b0827084fef029c25faeb10b72857d8b3d1f`. PostgreSQL 18.6 / PostGIS 3.6.4 and the exact A4 51-migration manifest were used. Artifact `16337035793` has ZIP SHA-256 `fd09e9cf49aaae4f7579a34fd5f4abbea1166fb696f75f5eb50a9d8c6ac2967c`; all six payload checksums passed.

The runtime NOWAIT probes confirmed locks on Receipt, Store, VendorOrder and Authorization (`55P03`) while the parent Order remained acquirable. The real Order-first receipt writer then waited on the inspection-held VendorOrder while holding Order; Inspection had no observed blocker. Both services completed, final fixture counts matched and cleanup passed. Classification: `ONE_WAY_SERIALIZATION_OBSERVED`; `deadlock_claim=false`. This is not a reciprocal deadlock proof or a universal safety claim. LOG-899's read-only follow-up found no source-supported reverse Order edge in the inspected Return Inspection service path. See [LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md](LOG-899_RETURN_INSPECTION_REVERSE_EDGE_SOURCE_AUDIT.md).

**Disposition:** LOG-898 CLOSED / PASS for exact runtime footprint and one-way schedule only. S10/P1 is narrowed but remains open for business-invariant/physical-design review and broader writer/admin/cascade qualification. No remediation or global implementation authorization follows.
