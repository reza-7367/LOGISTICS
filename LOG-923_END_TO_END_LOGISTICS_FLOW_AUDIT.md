# LOG-923 — End-to-End Logistics Flow Audit

- Date: 2026-12-14
- Repository: `reza-7367/LOGISTICS`
- Branch audited: `main`
- Baseline commit: `323dfa7ce88df1924060820095ad8ef01cb3b815`
- Audit type: read-only source, URL, model/service and canonical-contract review
- Scope: one customer order / VendorOrder generation through Logistics Shipment, Mission, Courier Assignment, Pickup/Custody, final delivery and exceptions
- Exclusions: no code changes, migrations, tests, Django commands, SQL, database connections, Actions dispatch, production or deployment access

## 1. Executive result

The repository has a real Logistics implementation core, not merely design documents. It can resolve an authorized VendorOrder generation into an immutable Shipment, assemble Shipments into a sealed Mission manifest, issue and accept Courier offers, and record Store-to-Courier Custody using distinct evidence. It also contains Courier-to-Courier Custody handoff and a bounded Orders-revocation reconciliation path.

However, **the full customer order-to-delivery journey is not complete**. The most important break is after Courier Custody: the reviewed source has no Logistics final DeliveryProof model/service/API and the Orders completion transition has no corresponding final-proof guard. The system can establish that a Courier received a Shipment; that is not proof the customer received it.

The source audit is not a runtime qualification. It does not establish that all service paths are wired into workers/UI, configured in a deployed environment, or pass on the current HEAD.

## 2. Canonical flow map — current source

| Step | Domain owner | Current source path | Finding |
|---|---|---|---|
| 1. Checkout and commercial Order/VendorOrder | Orders | `orders/views.py`, `orders/services.py`, `orders/models.py` | Commercial order and payment flow exists. Multi-Store segmentation remains Orders-owned. |
| 2. Fulfillment authorization | Orders | `orders/fulfillment_read_port.py`, authorization model/service | Trusted read port locks the exact authorization and validates immutable snapshot identity/hash. |
| 3. Outbox → Logistics Inbox | Orders + Logistics adapter | `orders/outbox.py`, `logistics/integrations/inbox.py`, `consumer.py`, `dispatch.py` | Durable records, lease-aware adapter and synchronous consumer exist. The consumer explicitly says it is not a worker entry point; no automatic Publisher/scheduler activation is proven here. |
| 4. Shipment resolution | Logistics | `logistics/integrations/orders_fulfillment.py`, `logistics/shipments/services.py`, `shipments/models.py` | Exact ACTIVE authorization resolves to one immutable generation-scoped Shipment; idempotency/conflict checks exist. |
| 5. Mission and sealed manifest | Logistics | `logistics/missions/services.py`, `missions/models.py` | Service creates an idempotent Mission and immutable/sealed manifest. No route for Mission creation appears in Logistics URLconf. |
| 6. Eligibility, Offer issuance | Logistics + authoritative Courier source | `logistics/eligibility/ports.py`, `validation.py`, `missions/dispatch.py` | Snapshot validation is strict and fail-closed. Actual identity/admission/activation/vehicle/mission provider is external and not configured in tracked `FreshMarket/settings.py`. |
| 7. Courier acceptance / Assignment | Logistics | `missions/dispatch.py`, `dispatch_models.py`, `dispatch_views.py` | Exact offered Courier accepts the whole sealed manifest; one Mission has one Assignment. Authenticated Accounts User PK is used as Courier principal reference; a separate Courier profile/admission source is not present in the Logistics package. |
| 8. Courier arrival at Store | Logistics | `logistics/pickup/services.py` | Authenticated assigned Courier records immutable, idempotent arrival for one Shipment. |
| 9. Store handover + Courier receipt → Custody | Stores evidence + Logistics | `stores` handover service/model; `pickup/services.py`, `pickup/models.py` | Exact Store handover and Courier receipt must match Shipment, generation, attempt and Courier. Logistics creates one Shipment Custody record. Assignment acceptance alone is not Custody. |
| 10. Courier-to-Courier Custody handoff | Logistics | `logistics/pickup/handoff_models.py`, `handoff_services.py` | Immutable bilateral assertion/transfer path exists. No HTTP route is exposed in the current Logistics URLconf. |
| 11. Assignment closure / revocation recovery | Logistics + Orders source facts | `missions/assignment_services.py`, `integrations/consumer.py`, `integrations/recovery.py` | Closure requires Custody lineage release or matching Store/Courier non-handover evidence. Orders revocation recovery is bounded and audited; it is not a general-purpose exception/case system. |
| 12. Final recipient delivery | Logistics + recipient/Identity source | Expected under approved recipient policy | **Not implemented in reviewed source:** no DeliveryProof model/service/route was found. |
| 13. Orders completion acknowledgement | Orders, guarded by Logistics proof | `orders/models.py` VendorOrder status transition | `shipped` requires matching Logistics Custody. `shipped → completed` is allowed, but the reviewed transition has no final DeliveryProof guard. Cloud handoff also explicitly records this guard as missing. |
| 14. Tracking / GPS / road ETA | Geo + Logistics | `geo/routing.py`, Geo package | Geo has shared spatial helpers and a straight-line reference provider; duration is `None`. No Logistics GPS ingestion/live tracking package or road ETA provider was found. |
| 15. Return / receiving / stock disposition | Logistics transport; Stores/Product stock authority; Orders commercial result | Stores return receipt/inspection paths and Logistics contracts | Stores-side receipt/inspection evidence exists. A complete Logistics return transport/Custody workflow and end-to-end acknowledgement chain were not found. Logistics must not own stock changes. |

## 3. Concrete integration and operability gaps

### 3.1 Eligibility provider is fail-closed but not configured

The dispatch view reads `settings.LOGISTICS_COURIER_ELIGIBILITY_PROVIDER` and returns 503 when it is absent. The tracked `FreshMarket/settings.py` has no such setting. The port's default provider raises `EligibilityUnavailable`. Therefore the code defines a contract and validation layer, but a real offer cannot be assumed operational until an authoritative provider and deployment configuration are supplied.

### 3.2 The HTTP surface is much smaller than the service layer

`FreshMarket/urls.py` mounts Logistics at `/logistics/`. The current `logistics/urls.py` exposes only:

- `dispatch/offers/` — GET list / POST issue offer;
- `dispatch/offers/<uuid>/accept/` — POST accept offer.

Shipment resolution, Mission creation, Pickup arrival/receipt, Courier handoff, Assignment closure and Recovery are service-layer functions without routes in this URL module. This may be intentional internal orchestration, but the operational caller/API/UI path must be specified and verified before calling the journey end-to-end.

### 3.3 Orders completion is not final-delivery proof

`VendorOrder.change_status()` enforces Logistics Custody before entering `shipped`, which is a useful physical boundary. But `shipped → completed` is allowed without the final recipient-bound proof guard in the reviewed method. Custody establishes possession by a Courier, not delivery to the customer. This is the highest-priority functional gap in the current order-to-delivery chain.

### 3.4 Pricing ownership mismatch

The accepted integration boundary says Logistics owns the delivery-fee quote and Orders/Checkout collects it. Current `orders/views.py` imports `stores.delivery.compute_delivery`. The current implementation is therefore not yet aligned with the accepted ownership boundary. Do not change Stores as part of this audit; design a bounded Logistics quote contract and migration when that slice is authorized.

### 3.5 Tracking and return paths remain partial

The Geo package's `StraightLineProvider` calculates Haversine distance and returns no duration. It is not road distance, ETA or live tracking. Stores owns return receipt/inspection facts; Logistics return movement, custody lineage and customer/Orders outcome acknowledgement need an explicit end-to-end implementation and proof.

## 4. Acceptance criteria for a complete single-Shipment journey

A complete V1 acceptance scenario must prove, at minimum:

1. Orders authorizes one exact VendorOrder fulfillment generation; duplicate/replay returns the same Shipment identity.
2. The source snapshot, generation and authorization identity are immutable and verifiable.
3. A Mission contains the exact Shipment in a sealed manifest; no other active Mission takes conflicting responsibility.
4. An authoritative Courier eligibility result covers the exact Courier, Mission, manifest and Shipment set and is still valid at offer time.
5. Only the offered authenticated Courier can accept; exactly one Assignment wins; acceptance does not create Custody.
6. Store readiness/handover, Courier arrival and Courier receipt are separate, attributable, matching facts; only their exact reconciliation creates Custody.
7. Every Courier-to-Courier transfer has bilateral release/receipt evidence; at all times exactly one current holder is recognized.
8. Final DeliveryProof is bound to the exact Shipment, authorized recipient/delegate, purpose-bound challenge, recognized Custody holder and immutable time/evidence. Duplicate proof is idempotent; conflicting/expired/replayed/UNKNOWN proof fails closed or enters reconciliation.
9. Orders can transition to completed only after the accepted Logistics final-proof acknowledgement for the same Shipment/VendorOrder generation; no parent Order is completed while a required sibling Shipment remains unresolved.
10. Failed delivery, cancellation after Custody, return authorization, physical Store receipt, inspection, stock disposition and Orders refund/cancellation remain distinct owner-authored facts; no Logistics inference or stock mutation.
11. Every step has an identified authenticated actor/service entry point, stable idempotency identity, audit lineage, failure outcome and bounded recovery path.
12. The integrated scenario is qualified on an explicitly approved disposable/staging environment and exact commit; this audit itself is not that qualification.

## 5. Prioritization recommendation

1. **First:** complete the single-Shipment acceptance map and state/ownership matrix, including all actual callers and route/UI/worker entry points.
2. **Second:** design the minimal DeliveryProof + Orders completion guard using the already approved recipient policy. Resolve Identity/OTP source-owner, delegate grant and Notification prerequisites before implementation.
3. **Third:** qualify the real Courier eligibility provider and expose the required Mission/Pickup/handoff operations through approved service/API orchestration.
4. **Fourth:** align delivery pricing with the accepted Logistics-owned quote contract.
5. **Fifth:** implement GPS ingestion/tracking and road-routing integration as separate Geo/provider-gated work.
6. **Sixth:** complete return transport, custody, Store receipt/inspection and Orders/stock-owner acknowledgement.
7. **Last:** staging, workers, observability, security, deployment and controlled pilot.

This order prioritizes closing the current broken point in the core order-to-delivery journey before adding broader tracking or exception capabilities. It is a recommendation, not an implementation authorization.

## 6. Source inventory reviewed

Key source blobs at the audited baseline:

| Path | Blob SHA |
|---|---|
| `FreshMarket/urls.py` | `da783ef5e9914a525d94666651d6397ad75621c5` |
| `FreshMarket/settings.py` | `58f73a893cb087c862207e18add4f1b7cd321a41` |
| `logistics/urls.py` | `bdefefc6831ed22ba44fbc0a46472422633d0e83` |
| `logistics/dispatch_views.py` | `181026c8f39253de49278e11265b1fa1381f577d` |
| `logistics/shipments/models.py` | `150ddd5d23f35673b5ae9da24c68cb8224458fd2` |
| `logistics/shipments/services.py` | `588dc54e40d136aac2e49e114c4b5a9a562946b2` |
| `logistics/missions/models.py` | `f75bc8099e4f5c1194626202c5b4045c55170f82` |
| `logistics/missions/services.py` | `fe570b0401fee34f484e09607a5f5d9273a13e23` |
| `logistics/missions/dispatch.py` | `b1c2831e267ef959cd597f0074588ccc60e7d814` |
| `logistics/missions/dispatch_models.py` | `5abc9ccc3cbc77b8106f00209a8e7de632a7fe0e` |
| `logistics/pickup/models.py` | `29d611ca4fc7bce43df4111276f7f83608a62fdf` |
| `logistics/pickup/services.py` | `0216dab8dba98ba748158fb43894bed6b3615caf` |
| `logistics/pickup/handoff_services.py` | `f5088e9182c9d69de35f948c2de542ffcdeef9ad` |
| `logistics/integrations/orders_fulfillment.py` | `594831367648f57f05b187890ae37ed88444a671` |
| `logistics/integrations/consumer.py` | `da31a424f691307f9e0a37093e36fd9e7d2d37ee` |
| `logistics/integrations/dispatch.py` | `b0ca7f8eaf50a73e2759d6004519e42580d8390b` |
| `logistics/integrations/recovery.py` | `fcef5fa6f58da7f444b817b356483f147fcf3133` |
| `orders/fulfillment_read_port.py` | `a3b3208c503ac1deca6dd6bc6f0566e51fc16be2` |
| `orders/outbox.py` | `b45ed1872821bf63dc77c9abb69af8740953df8b` |
| `orders/models.py` | `c22700a6fd321ccb7b8e4da3d08f256614ee564e` |
| `orders/views.py` | `bdc43819736d4a5d912ff2d27809416986cf985e` |
| `geo/routing.py` | `df2327478aea4eb857f16a9dfaa0668c08a88d03` |

## 7. Test and evidence boundary

- No tests or CI were run during LOG-923.
- Existing test files exist for Shipment, Mission, Dispatch, Pickup, Assignment closure and related concurrency slices. Their presence is not a pass on the audited HEAD.
- The latest LOG-921 run 49374729750 tested commit `e2802a4ae93b89cb83e54f8589c099a9bee7507c`, not the later documentation-only baseline `323dfa7ce88df1924060820095ad8ef01cb3b815`; it is unrelated to end-to-end delivery acceptance.
- Physical Design Freeze remains NO. Global Implementation Authorization remains NO-GO outside separately approved narrow slices.

## 8. Audit conclusion

The next meaningful milestone is not another Store/Accounts lock experiment. It is to close the missing customer-delivery proof segment and connect the existing service-layer capabilities into one accepted operational path. The DeliveryProof design must remain gated by the already-approved recipient policy and authoritative Identity/OTP evidence. No code change is recommended before that source/authority preflight is complete.
