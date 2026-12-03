# Session 04.08 — Orders and Stores Source-Contract Audit

- **Session:** 04.08
- **Date:** 2026-11-30
- **Scope:** New PinMarket Logistics V1; read-only audit of current Product/Orders/Stores source facts
- **Status:** SOURCE INSPECTION COMPLETE — SOURCE CONTRACT GAPS CONFIRMED

## 1. Purpose

Inspect current Product source artifacts for Orders/Stores facts required by the Logistics V1 contract. This session does not repeat the broad delivery policy review and does not infer a target schema from missing fields.

Product repository: `reza-7367/pinmarket-product`, branch `main`.

## 2. Source snapshot inspected

| File | Blob SHA | Inspection purpose |
|---|---|---|
| `stores/models.py` | `c1912811a263e00874874a8f028ae3247a2cae0a` | Store facts, weekly hours, fee settings and membership |
| `stores/permissions.py` | `4e95e44b90bcd4e166fddc036e3a6daea5e15f4d` | Active membership and OWNER/MANAGER/STAFF authorization |
| `stores/services.py` | `4d3651dcc1aabe52e35763169d6c4aac62e8c825` | Store creation/update and membership operations |
| `stores/views.py` | `75834b215db237b2c78778589400ce0208fb4dea` | Store dashboard access and hours/open-state update path |
| `orders/models.py` | `90f5543c55097bd0f0433627b7ec4b8ae1558178` | Parent Order and VendorOrder source facts |
| `orders/views.py` | `085b090a5c066e430bf5e042f2a9666b5bab1b3d` | Checkout VendorOrder creation and Store order actions |
| `orders/services.py` | `d5b257ca19ff6eb4811d56c63bcd23828e3bcd9e` | Payment finalization and unpaid cancellation |
| `orders/tests.py` | `1c7879a19ace29fed3dde5bcd8f42360142ee557` | Existing status/cancellation coverage |

Product delivery and lifecycle design addenda were updated to record these findings. The exact current Product main HEAD was subsequently verified after the documentation commits; the listed source-code blobs themselves were not changed.

## 3. Confirmed existing source facts

### 3.1 Store identity, status and membership

- Store has an admin approval flag `is_active` and a separate manual operating flag `is_open`.
- Membership roles are OWNER, MANAGER and STAFF. OWNER is validated against the actual `Vendor.user`; active membership is required.
- Current order cancellation authorization is limited to OWNER/MANAGER; STAFF cannot cancel.
- These roles establish Store access, not Courier identity, Courier admission or authority to accept physical Custody.

### 3.2 Weekly hours

- `StoreWeeklyHours` supports one row per weekday and statuses CLOSED, OPEN_24H and REGULAR.
- REGULAR supports up to two shifts, including cross-midnight handling in the Store's opening-time calculation.
- `Store.next_opening_datetime()` derives the next opening from weekly schedule facts.
- The manual `Store.is_open` flag remains separate from weekly hours and is updated through the Store management path.

### 3.3 Delivery fee and checkout

- `Store.delivery_mode` is currently `free` or `paid`; it controls legacy fee pricing, not the physical delivery-responsibility owner.
- Store delivery fee, per-kilometre fee, free threshold and radius are used by the checkout calculation.
- Checkout creates one VendorOrder per Store and records `deliver_at_opening`, `delivery_fee` and `delivery_distance_km`.
- Parent Order contains the current destination fields; the inspected VendorOrder has no explicit Courier responsibility snapshot or revisioned Logistics readiness snapshot.

### 3.4 Orders lifecycle

- VendorOrder status is pending → processing → shipped → completed, with cancellation permitted from each non-final state in the current code.
- Payment finalization locks Order, VendorOrders, Stores and Products and decrements stock transactionally.
- Unpaid parent cancellation refuses to proceed if payment already succeeded.
- Paid VendorOrder cancellation currently restores all item quantities without checking whether the previous status was shipped. This defect is separately documented in Sessions 04.03–04.05 and Product lifecycle Section 8; it is not duplicated as a new decision here.

## 4. Confirmed source-contract gaps

| Gap | Finding | Logistics impact |
|---|---|---|
| Store preparation lead time | No preparation-duration / ready-after field found in inspected Store model | The owner-approved Logistics requirement that Logistics read Store preparation time has no current source field to consume |
| Date-specific hours exceptions | No holiday/exception-date model found in inspected source; weekly schedule plus manual `is_open` only | Cannot represent a dated closure/reopening override as a revisioned source fact |
| Readiness revision | No immutable Store readiness/hours snapshot or source revision/acknowledgement contract found | Logistics cannot prove which exact Store facts were used for a dispatch decision |
| Courier responsibility | No explicit Store-vs-PinMarket Courier mode on Store/VendorOrder found | Do not overload `delivery_mode=free/paid` |
| Store-introduced Courier | No Courier identity/admission/qualification relation found in inspected Store model | Store membership cannot establish Courier admission or operational eligibility |
| Fulfillment snapshot | No explicit VendorOrder delivery-responsibility snapshot or fulfillment-generation revision field found | Orders source contract must define immutable authorization/snapshot identity before Shipment creation |

These are confirmed absences in the inspected source snapshot, not proof that no separate unpublished system exists. No new schema or field is proposed by this audit.

## 5. Required source-contract closure

1. **Orders:** define exact VendorOrder fulfillment generation, authorization revision, destination snapshot, responsibility mode, cancellation/amendment revision and owner-issued operation identity.
2. **Stores:** define preparation lead-time source, weekly-hours/manual-open interaction, date-specific exception semantics, immutable source revision and readiness acknowledgement.
3. **Courier introduction:** define how a Store nominates/introduces a Courier while Logistics independently controls identity recognition, admission, eligibility, assignment and Custody.
4. **Legacy fee separation:** preserve Store free/paid fee calculation and fee snapshots as a separate commercial dimension; do not reinterpret it as Courier mode.
5. **Compatibility:** historical Product Store-managed orders remain under Section 11 until the shared prospective contract boundary is formally effective.

The central owner may approve the business semantics, but source-specific technical evidence and each domain's recorded acceptance are still required.

## 6. Gate status

- Orders/Stores source inspection: COMPLETE for listed blobs.
- Orders source-contract acceptance: OPEN.
- Stores source-contract acceptance: OPEN.
- Store preparation lead-time source: MISSING IN INSPECTED MODEL.
- Date-specific hours exception source: MISSING IN INSPECTED MODEL.
- Courier responsibility / Store-introduced Courier source: MISSING IN INSPECTED MODEL.
- Product post-dispatch stock correction: NOT IMPLEMENTED.
- Physical schema / API / source adapters: NOT APPROVED.
- Shared Product/Orders–Logistics release: NO-GO.
- Contract Freeze / Physical Design Freeze / Implementation Authorization: NOT APPROVED.
- OP-01..OP-35: NOT EXECUTED.

No Product code, schema, migration or data was changed. No runtime, test, CI, provider or external-source proof was performed.

## 7. Next bounded activity

Session 04.09 — Source Contract Closure Pack. Prepare the minimum owner-approval clauses and evidence requests for the exact Orders and Stores gaps above, reusing existing Logistics contracts and without drafting new schema or repeating already approved delivery policy.
