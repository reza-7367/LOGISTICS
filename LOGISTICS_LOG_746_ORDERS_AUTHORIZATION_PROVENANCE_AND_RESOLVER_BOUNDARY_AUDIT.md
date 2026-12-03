# LOG-746 — Orders Authorization Provenance and Shipment Resolver Boundary Audit

**Date:** 2026-12-02  
**Status:** Source audit complete; physical integration remains blocked by domain-owner contract decisions.  
**Scope:** Current Orders fulfillment authorization and Logistics source-to-Shipment resolver. No new cross-domain interface is approved.

## 1. Executive finding

The Logistics resolver is a local persistence boundary, not a self-authenticating Orders integration. It accepts flattened values supplied by its caller: authorization reference/status, VendorOrder/Order/Store references, generation, idempotency key, snapshot and snapshot hash. It validates the supplied values and their internal consistency, but deliberately does not load the Orders authorization record.

This is consistent with the scalar-reference/no-cross-domain-FK design only if a trusted Orders-owned integration adapter supplies values from the exact persisted authorization record. The repository audit did not identify a concrete adapter/call path that performs this handoff. The current Shipment tests call the resolver directly with hand-built values; they do not prove the end-to-end persisted Orders authorization → Logistics Shipment path.

Therefore:
- Do not expose `resolve_or_create_shipment` as a public/client-callable endpoint.
- Do not treat a matching caller-supplied hash and `ACTIVE` string as independent proof of an Orders authorization.
- Do not implement an adapter, API, event, outbox/inbox, or status mapping until the Orders–Logistics owner decisions and physical interface contract are approved.
- Keep this resolver classified as an internal trusted-caller boundary, not a complete cross-domain authorization verifier.

## 2. Source evidence reviewed

- Orders `VendorOrderFulfillmentAuthorization` persists VendorOrder, generation, idempotency key, status, immutable snapshot and SHA-256, plus issuer/time and revocation evidence.
- Orders authorization creation computes the snapshot and its SHA-256 in `orders/services.py`; revocation changes status without rewriting the immutable source facts.
- Logistics `Shipment` stores scalar authorization/VendorOrder/Order/Store references, generation, idempotency key, schema, snapshot and hash; no Orders/Stores ORM foreign key is introduced.
- Logistics resolver recomputes the hash over the snapshot it receives, validates the schema and nested identity references, and enforces local idempotency/uniqueness.
- The resolver does not independently compare the supplied snapshot/hash/status/generation to a persisted `VendorOrderFulfillmentAuthorization`; that comparison belongs to the not-yet-proven trusted adapter.
- Existing `logistics/tests/test_shipments.py` covers the resolver in isolation. It does not construct a real Orders authorization and prove the adapter handoff.
- The logical Orders–Logistics contract remains non-binding; Session 03.53 records authorization source/authority, generation identity, status/evidence mapping and correction/reconciliation as open owner inputs. Session 04.17 records acceptance closure and implementation authorization as not approved.

## 3. Required future adapter proof (not implementation authorization)

When owners approve the physical boundary, the adapter proof must demonstrate that it:
1. Loads or receives one exact persisted Orders authorization, not caller-supplied independent fields.
2. Derives authorization reference, VendorOrder reference, Order reference, Store reference, generation, idempotency key, status, snapshot and source hash from that same record.
3. Verifies source snapshot hash against the persisted Orders hash using the agreed canonicalization contract.
4. Rejects REVOKED, missing, superseded, malformed or internally inconsistent authorization facts.
5. Passes only the validated immutable source facts to Logistics; no mutable profile enrichment or inferred source facts.
6. Preserves same-operation replay idempotency and quarantines conflicting facts.
7. Has focused integration tests for active authorization, revoked authorization, forged/mismatched snapshot, cross-VendorOrder/generation substitution, duplicate replay and concurrent retry.
8. Defines how revocation/correction after Shipment creation is reconciled; creation-time ACTIVE validation alone is not a continuing revocation protocol.

The exact adapter location, invocation direction, transport, transaction boundary, retry/outbox strategy, and revocation reconciliation remain undecided.

## 4. Related narrow hardening committed with this audit

The Logistics resolver previously coerced arbitrary source reference values with `str(value)` and assumed the idempotency key was already a string. It now:
- accepts source references only as strings or integers, explicitly rejecting booleans and compound/float values;
- requires the source idempotency key to be a non-empty string before trimming/length checks;
- includes negative tests for malformed values across all four source references and the idempotency key.

Code commit: `5d3de2c59efe72b6ab16db3b088b796a24af366c`  
Test commit: `bb1abb788cf7b2f45a8de9a356cfc957dcd6226b`  
CI run: `46818163592` — in progress at document creation. The service-only run was cancelled when the test commit superseded it; this is expected.

## 5. Explicit non-changes

No Orders/Stores source code, authorization schema, Logistics database schema, migration, public endpoint, API/event, adapter, status mapping, map preview, private-address access, routing provider or finance behavior changed. No owner decision is inferred or approved by this audit.

## 6. Exit

The local resolver input boundary is more strictly typed. The end-to-end Orders authorization provenance gate remains OPEN and must remain blocked pending explicit owner-approved physical integration contract and adapter proof.
