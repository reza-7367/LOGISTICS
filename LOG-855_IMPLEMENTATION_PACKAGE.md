# LOG-855 Implementation Package — Recovery / Assignment Lock Scope

Date: 2026-12-03  
Repository: `reza-bagheri66/LOGISTICS`  
Branch: `main`  
Status: IMPLEMENTED / CI-QUALIFIED / MERGED to main (2026-12-03); Physical Design Freeze remains NO.

## 1. Confirmed source-level baseline

The current source establishes the following facts:

- `logistics/missions/assignment_services.py::_lock_assignment_scope` already locks the complete manifest Shipment PK set in ascending order, then Mission, then MissionAssignment, and validates sealed-manifest membership.
- `logistics/pickup/services.py::_lock_assignment` currently locks only the requested Shipment subset, then Mission and MissionAssignment. It does not lock sibling Shipment rows in the same manifest. This is the key mismatch with the closure path.
- `logistics/integrations/recovery.py::recover_pre_pickup_revocation` currently locks the triggering Shipment first, then Mission and Assignment, rather than acquiring the complete manifest Shipment set before Mission/Assignment.
- Recovery then locks Operations Membership, PickupAttempt/evidence, and for pre-pickup / bilateral non-handover it calls the public `close_assignment_before_pickup`, which reacquires the aggregate scope after those later locks. The internal path must avoid that second acquisition.
- **Correction to the prior audit note:** the actual Recovery Store Handover queryset DOES call `.select_related("fulfillment_authorization")` together with `.select_for_update()`. Its generated SQL therefore joins Authorization and uses an unqualified `FOR UPDATE`; PostgreSQL can lock both Handover and Authorization rows. The earlier statement that this was only a synthetic query was incorrect. This must be fixed explicitly.
- Recovery's PickupAttempt evidence queryset uses `.select_related("shipment")` with `.select_for_update()`; its generated SQL also has an unqualified joined lock scope. Shipment rows should already be locked by the canonical aggregate scope, but the queryset should still use an explicit lock target to avoid accidental expansion.

## 2. Required code changes

### A. One canonical aggregate lock primitive

Refactor the existing `_lock_assignment_scope` into a shared internal primitive (preferably in `logistics/missions/assignment_services.py`, unless import-cycle validation shows a dedicated `assignment_locking.py` is safer).

Input: Assignment reference or immutable Assignment PK hint, plus optional expected Mission / ManifestRevision IDs for Recovery's preflight identity.

Return a private immutable scope value containing:
- locked Shipment objects and sorted Shipment PKs for the entire sealed manifest;
- locked Mission;
- locked MissionAssignment;
- locked ManifestRevision identity.

Acquisition and validation:
1. Read Assignment/manifest identity only as a non-locking hint.
2. Read the manifest Shipment PK set, deduplicate and sort ascending.
3. Lock every Shipment in that set, ascending PK; reject empty or incomplete sets.
4. Lock Mission.
5. Lock MissionAssignment constrained by the hinted PK and Mission; revalidate its ManifestRevision ID.
6. Revalidate ManifestRevision belongs to Mission, remains sealed, and its current item Shipment PK set exactly matches the locked Shipment PK set.
7. If Recovery supplied expected identities, reject any change from those identities.
8. Return the locked scope; never silently fall back to a partial target Shipment set.

Existing `_lock_assignment_scope` may remain as a compatibility adapter preserving its existing return shape.

### B. Assignment closure worker for an already-held scope

Split `close_assignment_before_pickup` into:
- public transactional wrapper: obtains the canonical scope, then delegates;
- private worker accepting the already locked scope and actor, performing the existing status / permission / custody-lineage / bilateral-evidence decisions without reacquiring Shipment, Mission or Assignment locks.

Recovery must call the private worker only after it has acquired the canonical scope and then the required Membership / PickupAttempt / physical evidence locks. The worker must preserve all current closure outcomes and model authorization guards.

### C. Courier pickup uses the same full-manifest scope

Refactor `logistics/pickup/services.py::_lock_assignment` to use the shared primitive. For arrival, receipt and reconciliation attestation, lock the full sealed-manifest Shipment set before Mission and Assignment, not only the target Shipment.

After locking, validate that the requested target Shipment is present in the returned scope and preserve all existing Courier identity, Assignment status, Mission state, idempotency and exact-attempt checks. Return the target Shipment object while retaining the full scope locks for the transaction.

This removes the sibling-Shipment gap between normal Courier work and Recovery/closure.

### D. Recovery adopts the canonical scope

In `recover_pre_pickup_revocation`:
- Keep preflight reads non-locking and use them only to discover candidate Inbox IDs and expected Assignment/Mission/Manifest identities.
- Lock the complete candidate Inbox set first, ascending PK, and revalidate the triggering event.
- Do not separately lock only the triggering Shipment, Mission or Assignment.
- Invoke the shared full-manifest primitive after Inbox locks, supplying expected identities; validate the triggering Shipment is in the locked manifest and its source identity still matches the event.
- Lock Operations Membership after the aggregate scope.
- Lock PickupAttempt and evidence rows after Membership, in deterministic order.
- Apply the same full-manifest scope to all branches: pre-pickup closure, bilateral non-handover closure, and bilateral handover/custody recovery.
- For closure branches, call the already-locked-scope worker; never call the public wrapper from inside Recovery.
- Keep sibling Inbox rows locked before sibling resolution and preserve audit/event idempotency behavior.

### E. Explicit joined-query lock targets

- For Recovery PickupAttempt + `select_related("shipment")`, use `select_for_update(of=("self",))` (or remove the join and resolve Shipment from the already locked scope). Confirm generated PostgreSQL SQL is `FOR UPDATE OF` PickupAttempt only.
- For Recovery Store Handover + `select_related("fulfillment_authorization")`, use `select_for_update(of=("self",))` if the related Authorization must remain eagerly loaded. Generated SQL must explicitly lock only Handover. Alternatively remove `select_related` and use an Orders-owned read port for authorization lifecycle reads; do not accidentally lock Authorization from the Logistics evidence query.
- Do not weaken the independent Orders authorization lifecycle lock protocol or move authorization ownership into Logistics.

## 3. Acceptance test matrix

Add focused tests to existing test modules; do not create a parallel duplicate test suite.

### `logistics/tests/test_assignment_closure.py`
1. Existing public closure behavior remains unchanged (already-covered closure, permission, custody-lineage and replay cases remain green).
2. A multi-Shipment manifest closure locks every Shipment in ascending PK order before Mission and Assignment.
3. The private already-locked-scope worker completes closure without issuing a second Shipment/Mission/Assignment `SELECT FOR UPDATE`.
4. Fail closed if manifest becomes unsealed, membership changes, a Shipment is missing, or Assignment/Mission/Manifest identity differs from the supplied scope.

### `logistics/tests/test_pickup.py`
5. Arrival on one Shipment in a multi-Shipment manifest acquires the complete manifest Shipment lock set, then Mission and Assignment.
6. Receipt and Courier reconciliation attestation use the same complete lock scope.
7. Target Shipment absent from the locked manifest is rejected; existing Courier ownership, allowed-status, replay and physical-evidence tests remain green.

### `logistics/tests/test_assignment_closure.py` (Recovery cases)
8. Recovery acquires complete Inbox candidate set first, then every Shipment in the Assignment manifest in ascending PK order, then Mission and Assignment, then Membership and evidence.
9. Pre-pickup, bilateral non-handover, and bilateral handover/custody branches all use the same full-manifest lock scope.
10. Recovery rejects stale preflight identity, changed/unsealed manifest, missing manifest Shipment, and a triggering Shipment no longer in the exact manifest.
11. Recovery's closure path uses the private already-locked-scope worker and does not reacquire the aggregate.
12. Sibling event resolution, event status, audit record, and idempotent replay semantics remain unchanged.

### SQL-shape assertions
13. Query compilation asserts full Shipment PK ordering and lock order in each path.
14. Joined PickupAttempt and Store Handover querysets explicitly lock only their base evidence table (`FOR UPDATE OF <base table>`), not Shipment or Orders Authorization.
15. No query after Membership/evidence acquisition reacquires Shipment, Mission or Assignment locks.

### Populated PostgreSQL concurrency proof
16. Use `TransactionTestCase` (not `TestCase`) with a real two-or-more-Shipment sealed manifest and populated rows. Run Recovery on Shipment A concurrently with Courier arrival/receipt/reconciliation on sibling Shipment B in the same Assignment. Assert both transactions finish within bounded time, no deadlock/lock-timeout occurs, and all event/assignment/custody invariants hold.
17. Include reversed worker start order / barrier scheduling so both paths contend on the same manifest and demonstrate deterministic Shipment PK ordering.

The concurrency test is PostgreSQL-only and must be run against the populated project schema. SQL compilation against the currently empty local database is useful for SQL shape only; it is not a substitute.

## 4. Targeted validation sequence

1. Django system check and import/compile checks.
2. `logistics.tests.test_assignment_closure`
3. `logistics.tests.test_pickup`
4. `logistics.tests.test_operations_authorization` (Inbox lock regression)
5. New focused PostgreSQL `TransactionTestCase` concurrency test.
6. `makemigrations --check --dry-run` to confirm no schema change.
7. Only the targeted GitHub Actions workflow required by these tests; do not run the Full Suite unless a regression requires it.

## 5. Non-goals and invariants

- No schema or migration change expected.
- No change to Orders ownership of authorization lifecycle or its read/lock port.
- No relaxation of physical evidence, custody, courier identity, event eligibility, audit, or idempotency rules.
- No change to Catalog or unrelated shared Stores/Orders behavior.
- No claim of deadlock freedom until the populated PostgreSQL concurrency test passes.

## 6. Exit criteria

All LOG-855 Recovery/Courier lock-scope exit criteria are now met: acceptance tests passed, populated PostgreSQL concurrency proof passed, SQL lock targets were verified, and the root documents record the exact implementation commit and CI evidence. PR #2 was squash-merged to main as `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09`. This closes this implementation package only; Physical Design Freeze remains NO and unrelated gated work remains NO-GO.


## 7. Final implementation disposition (2026-12-03)

**COMPLETE / MERGED / REQUIRED CI PASS.** PR #2, `fix/log-855-shared-manifest-lock-scope`, was marked ready after CI qualification and squash-merged to `main`.

- Merge commit: `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09`.
- Qualified implementation head: `6e9e2c28c8cf5ff0cb2a1b17406bd20716a7aaf8`.
- Targeted PostgreSQL 18 workflow run `47088494248`: 38/38 PASS.
- Required Full Suite DM-093 run `47088494281`: PASS.
- Django system check and migration consistency: PASS.
- Populated Recovery-vs-Courier sibling-Shipment concurrency proof: PASS.
- GEO job skipped by workflow conditions; not counted as a pass.
- No schema change and no Migration.

The package is closed. Do not repeat its audit or implementation unless new contradictory source/runtime evidence appears. The separate live catalog and generated Orders SQL evidence gate remains open under the current LOG-856 roadmap. Physical Design Freeze remains NO.
