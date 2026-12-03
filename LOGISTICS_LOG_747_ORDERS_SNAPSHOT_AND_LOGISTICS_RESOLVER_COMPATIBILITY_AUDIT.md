# LOG-747 — Orders Snapshot and Logistics Resolver Compatibility Audit

Date: 2026-12-02  
Scope: Read-only source audit of the current Orders fulfillment authorization producer and Logistics Shipment resolver.  
Status: **AUDIT COMPLETE — INTEGRATION NOT PROVEN — NO IMPLEMENTATION AUTHORIZED**

## 1. Sources inspected

- `orders/services.py` — `_fulfillment_snapshot()`, `authorize_vendor_order_fulfillment()`, `revoke_vendor_order_fulfillment_authorization()`
- `orders/models.py` — `VendorOrderFulfillmentAuthorization`, immutable QuerySet/Manager and model guards
- `logistics/shipments/services.py` — `resolve_or_create_shipment()`
- `logistics/tests/test_shipments.py` — resolver contract tests

## 2. Producer-side facts confirmed

1. Orders creates an explicit `VendorOrderFulfillmentAuthorization` record only after payment and VendorOrder processing preconditions, with a monotonically assigned per-VendorOrder generation, idempotency key, ACTIVE status, immutable snapshot, SHA-256, actor and timestamp.
2. The authorization model has explicit ACTIVE/REVOKED states, unique (VendorOrder, generation), unique idempotency key and a conditional unique active authorization per VendorOrder.
3. The custom QuerySet rejects bulk update/delete/create/update operations; model save protects immutable identity/snapshot/attribution fields and model delete is rejected.
4. The v1 snapshot contains the schema marker, order object, vendor_order object, store object and items array. The three identity sections include the identifiers consumed by Logistics.
5. Orders canonicalizes the snapshot with sorted keys, compact separators and UTF-8 SHA-256. The present producer fields are JSON-native and the inspected construction path does not introduce non-finite float values. Logistics canonicalization is compatible for the inspected v1 payload shape.
6. Revocation marks the exact authorization REVOKED and currently blocks when a StorePackageHandover exists for that authorization, as well as when VendorOrder is shipped/completed. This is an Orders-side guard, not a demonstrated Logistics reconciliation mechanism.

## 3. Consumer-side facts confirmed

1. Logistics requires source status exactly ACTIVE, positive genuine integer generation, scalar source references, non-empty string idempotency key, canonical JSON snapshot, matching SHA-256, exact v1 schema marker, object identity sections, non-empty object items and matching order/vendor-order/store identity references.
2. It persists the source facts immutably and supports exact idempotent replay/conflict detection.
3. Its function contract explicitly describes the caller as a trusted Orders integration adapter and intentionally does not query or mutate Orders/Stores.

## 4. Compatibility result

**Payload-level compatibility: PASS for the inspected current v1 producer shape.** The schema marker, identity section names, item collection, canonical serialization and hash algorithm align.

**End-to-end authorization provenance: NOT PROVEN.** No concrete adapter/call path was identified in the tracked Logistics source. The resolver accepts flattened authorization reference, status, generation, idempotency key, source refs, snapshot and hash as arguments. A caller-provided ACTIVE value and matching hash prove internal consistency of the supplied payload, but do not independently prove that the exact persisted Orders authorization exists, is active, belongs to the supplied VendorOrder, or has not been revoked.

**Revocation propagation: NOT DEFINED/NOT PROVEN.** Orders revocation is persisted in Orders. The inspected Logistics resolver has no source-status refresh or revocation reconciliation path. The existing Orders StorePackageHandover check does not prove that a Logistics Shipment has not already been created, offered, assigned or picked up.

## 5. Required future adapter invariants (not implementation authorization)

When the domain owners approve the physical integration contract, an adapter must at minimum:
- load one exact persisted authorization by stable authorization identity;
- derive VendorOrder, Order, Store, generation, idempotency key, status, snapshot and stored hash from that same record and its locked/consistent source state;
- verify the persisted snapshot hash using the agreed canonicalization contract;
- reject revoked, missing, mismatched, superseded or internally inconsistent authorization facts;
- pass only those derived facts to the Logistics resolver; never accept these trust-bearing values from a client request;
- define transaction boundary, invocation direction, retry/idempotency semantics and behavior for a concurrent revoke/create race;
- define post-creation revocation/correction reconciliation, including what happens before offer, after offer, after assignment and after physical pickup;
- preserve the rule that Shipment creation, Mission assignment and physical Custody are distinct facts.

## 6. Explicitly unresolved owner decisions

The following remain open and cannot be inferred from this audit:
- adapter ownership/location and invocation direction;
- synchronous call vs outbox/inbox/event or another transport;
- transaction and consistency boundary across Orders and Logistics;
- authorization revocation/correction propagation and post-pickup physical recovery;
- stable authorization reference format and source contract versioning;
- whether snapshot hash canonicalization is formally frozen as a cross-domain contract;
- relevant Orders, Logistics, Stores and Platform owner acceptance.

## 7. Scope boundary

No source code, schema, migration, endpoint, event, adapter, provider, status mapping, map preview, exact-address disclosure, route/ETA or finance behavior was changed. No tests or CI were run for this docs-only audit. The previous LOG-746 code/test CI remains successful; it does not validate the missing end-to-end adapter.

## 8. Exit decision

LOG-747 closes the read-only producer/consumer compatibility inspection only. It does **not** close the Orders–Logistics integration gate, authorize an adapter, or unblock LOG-733 map preview / private destination access.
