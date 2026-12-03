# LOG-728 — Minimal Assignment Closure and Shipment Custody Contract

**Repository:** `reza-bagheri66/LOGISTICS` / `main`  
**Status:** owner-approved V1 contract; bounded service and regression coverage committed; latest CI verification pending.

## Purpose

Keep Assignment and Shipment Custody separate without introducing a large workflow engine or a new state machine.

- **MissionAssignment** answers: which Courier currently owns the operational mission responsibility?
- **ShipmentCustody** answers: what physical handover evidence exists for this individual Shipment?

One Assignment may cover multiple Shipments. Closure must inspect every Shipment in its sealed manifest; a single unresolved Shipment prevents normal closure.

## Existing implementation boundary

The current `ShipmentCustody` row is an immutable confirmation of the initial Store-to-Courier receipt, backed by the exact PickupAttempt, CourierReceipt and Stores-owned StorePackageHandover. It is not yet a complete current-holder ledger and does not prove customer delivery, return receipt, settlement, or release of the Courier's physical responsibility.

Do not reinterpret the existing row as a complete custody lifecycle.

## Minimal V1 closure rules

1. **Before any recorded Courier arrival:** an Assignment may be closed as a pre-pickup termination only when every Shipment in its sealed manifest has no PickupAttempt and no ShipmentCustody. This is not a delivery or return claim.
2. **Arrival recorded, receipt/custody not confirmed:** normal closure is forbidden. Move the Assignment to the existing `RECONCILIATION_REQUIRED` state; do not infer that the Store still holds the package or that the Courier received it.
3. **Courier receipt and ShipmentCustody confirmed:** normal closure remains blocked until a separately evidenced delivery or return outcome is implemented. The current code has no such proof and must not silently release custody.
4. **Mixed multi-Shipment manifest:** evaluate each Shipment independently. Assignment closure is permitted only if every manifest Shipment satisfies the same closure condition. One unresolved Shipment blocks closure of the whole Assignment.
5. **Mission closure:** an ASSIGNED Mission may close only after its Assignment is CLOSED (LOG-727). Mission closure itself never changes Shipment Custody.

## State and complexity constraints

- Reuse the existing Assignment states: `ACCEPTED`, `ACTIVE`, `CLOSING`, `CLOSED`, `RECONCILIATION_REQUIRED`.
- Do not add a generic workflow engine, a separate custody-transfer orchestration service, or extra states for hypothetical future cases.
- Keep Custody evidence per Shipment; do not merge it into Assignment status.
- Any future courier-to-courier handoff or customer delivery/return proof must be added only when its owning operational slice is designed. It must be explicit, immutable and bound to the exact Shipment and actors.
- Unknown or incomplete evidence is never treated as successful delivery, returned stock, or released custody.

## Implementation sequence

1. The focused closure service and regression tests are implemented. Courier requests move eligible Assignments to `CLOSING`; Operations approval is fail-closed through an injected authorizer. Direct model transition to `CLOSED` is rejected unless the scoped closure-service authorization context is active. Confirmed per-Shipment Custody keeps the Assignment in `CLOSING`, including when Operations invokes closure directly. A focused regression covers this case; latest CI verification is pending.
2. Post-pickup Assignment closure remains blocked until delivery/return evidence exists; implement that evidence in its own bounded Pickup & Delivery slice.
3. Run only the focused Logistics test module(s) first, then the existing Logistics Validation CI job when the bounded slice is ready.

No migration, public API, new proof family, Contract Freeze, Physical Design Freeze, or Production approval is implied by this design.


## LOG-729 — Operations authorization ownership

**Owner-approved boundary:** Accounts authenticates the user and supplies the canonical user identity. Logistics owns the meaning, assignment and enforcement of Dispatch/Operations roles. Do not use generic Accounts flags, Store membership, Courier identity, or client-supplied role claims as Operations authority.

The bounded V1 role set is:

| Logistics role | V1 authority |
|---|---|
| `LOGISTICS_ADMIN` | Operational administration, dispatch, final pre-pickup closure approval, audit |
| `DISPATCH_OPERATOR` | Routine dispatch and assignment operations; cannot finally close an Assignment |
| `DISPATCH_SUPERVISOR` | Dispatch oversight and final pre-pickup closure approval |
| `LOGISTICS_AUDITOR` | Read-only audit access; no state-changing authority |

Courier is not an Operations staff role. Courier actions remain separately authorized by authenticated Accounts identity matched to the exact Assignment Courier principal.

Only an active Logistics membership grants the corresponding permissions. Final pre-pickup Assignment closure requires the dedicated closure permission, granted only to Logistics Admin and Dispatch Supervisor. Missing membership, inactive membership, unknown role, missing actor, or permission lookup failure must deny the action. The role model is Logistics-owned and references the Accounts user only as its identity principal; it does not add Dispatch roles to Accounts.

Keep the implementation deliberately small: a Logistics-local membership record, a small explicit role-to-permission map, and focused tests. No generic RBAC framework, public Operations endpoint, or automatic provisioning is part of this slice.

**Verification update:** GitHub Actions run `46729973736` passed on `25afcb2bf5da2d4cb8c5a894d3645ef99afad39b`, including the current Logistics test job and the multi-Shipment unresolved-arrival regression. The approved role model and its integration into the closure service are the next implementation slice and are not yet claimed as implemented.


## LOG-729 implementation update — authorization enforced by Logistics

The Logistics-owned role model and permission service are now implemented. `LogisticsOperationsMembership` references the Accounts user as identity only; role semantics remain inside Logistics. The closure service no longer accepts an injected authorizer: it directly requires the Logistics `assignment.close` permission. Only active Logistics Admin or Dispatch Supervisor membership grants this permission. Dispatch Operator, Auditor, missing membership, inactive membership, inactive Accounts user and unknown roles fail closed.

A migration, permission matrix tests, closure integration tests and mixed-manifest confirmed-Custody regression are committed. The first CI attempt caught and identified one stale legacy test fixture still using the removed authorizer argument; that fixture was updated. Latest verification run `46731572216` is in progress on commit `727574218f9ba2af91715dc333d2833f077e4b23`. This implementation remains CI-pending until that run succeeds.

Membership provisioning and public Operations endpoints are not part of this slice. Do not expose a state-changing endpoint until an approved, controlled membership-provisioning path is defined and the current CI run passes.


## LOG-729 verification — CI PASSED

GitHub Actions run `46731572216` passed on code commit `727574218f9ba2af91715dc333d2833f077e4b23`. Django configuration, migration consistency and the complete Logistics test job passed, including the role permission matrix, closure-service integration, legacy Mission closure fixture and mixed-manifest confirmed-Custody test. Later commits only synchronized documentation. This closes the bounded role-enforcement verification; it does not authorize a public endpoint or Production use.


## LOG-730 — Controlled membership administration

V1 Logistics Operations membership is managed only through Django Admin by an active platform superuser. This superuser privilege is a controlled bootstrap/admin authority, not an operational Dispatch permission; `is_staff` alone grants no Logistics role. The user must receive an explicit active Logistics membership to exercise operational permissions.

Membership create/update runs through a transactional service with explicit role validation. Inactive Accounts users cannot receive active memberships. Membership identity cannot be changed after creation in the admin form; deletion is disabled and revocation uses `is_active=False`. The last active Logistics Admin cannot be demoted or deactivated. There is no public membership-management API or self-service role assignment in V1.

Implementation is committed in the Logistics Operations service/admin and regression tests. GitHub Actions run `46732571181` completed successfully on `5cf93bdc5db280b0aa888b9ac1f38f0d3ed75ac0`. The Logistics Validation job passed Django configuration, migration consistency and the complete Logistics test suite. This closes LOG-730 verification for the bounded membership-administration slice; it does not authorize a public Operations endpoint or Production use.


## LOG-731 — Dispatch endpoint boundary

The Dispatch HTTP layer is now a thin authenticated adapter over the existing offer/acceptance services. It does not alter Assignment/Custody ownership or lifecycle rules. Offer issuance requires the Logistics-owned dispatch.manage permission; offer acceptance derives the Courier principal from the authenticated Accounts user. The endpoint layer therefore cannot substitute arbitrary Courier identity in the acceptance request.

The offer endpoint also remains fail-closed when no source-backed Courier eligibility provider is configured. No endpoint bypasses the Mission/Manifest/Assignment service invariants or introduces a second lifecycle transition path. CI verification for this slice is pending.


## LOG-731 — Dispatch HTTP boundary verification

The first state-changing Dispatch HTTP boundary is implemented as a thin adapter over the existing domain services. `POST /logistics/dispatch/offers/` requires authenticated Logistics Operations dispatch permission and delegates offer creation to the existing Mission dispatch service. `POST /logistics/dispatch/offers/<offer_reference>/accept/` requires authentication and derives the Courier principal from `request.user.pk`; caller-supplied Courier identity is not authoritative.

The boundary rejects unauthenticated access, malformed/non-object JSON and missing required idempotency data at the HTTP layer, while domain validation remains in the underlying services. Missing Courier eligibility configuration fails closed with HTTP 503. Successful first mutations return 201; idempotent replays return 200 where the underlying service reports an existing result. No alternate lifecycle mutation or Custody transition is introduced.

GitHub Actions run `46810312086` completed successfully on commit `66942060d615105822f553564a8ed57245a4d8ff`. This verifies the bounded HTTP adapter and its focused regression coverage; it does not constitute a global architecture or Production freeze.
