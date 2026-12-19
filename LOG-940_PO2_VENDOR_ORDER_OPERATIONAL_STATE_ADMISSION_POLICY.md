# LOG-940 — PO-2 VendorOrder operational-state admission policy

Date: 2026-12-19  
Status: **OWNER-APPROVED — Logistics policy only**  
Scope: PinMarket / Logistics / Mission Planning

## 1. Decision

Mission Planning accepts a VendorOrder only when its current operational state is `processing`, provided the consumed Orders contract explicitly guarantees that `processing` means the Store has accepted the order and preparation has begun, before dispatch.

The admissibility matrix is:

| VendorOrder state | Logistics interpretation | Mission Planning |
|---|---|---|
| `pending` | Awaiting Store review/decision | Reject; ordinary non-audited conflict (409) |
| `processing` | Store accepted the order; preparation has begun; not yet dispatched | Accept, subject to the contract semantic guarantee above |
| `shipped` | Already entered dispatch/shipping | Reject; ordinary non-audited conflict (409) |
| `completed` | Order lifecycle completed | Reject; ordinary non-audited conflict (409) |
| `cancelled` | Order cancelled | Reject; ordinary non-audited conflict (409) |
| Unknown, missing, invalid, or otherwise non-positive ordinary result | No admissible operational state established | Reject; ordinary non-audited conflict (409) |

This is a Logistics admission policy, not a change to the Orders state machine.

## 2. Semantic guard / integration prerequisite

The decision is conditional on the consumed Orders contract defining `processing` as **accepted by the Store and preparation started, but not yet dispatched**. The state name alone is not sufficient evidence.

If the Orders contract does not guarantee this meaning, or if the source can return `processing` from order creation before Store acceptance, Mission Planning must fail closed and must not treat that observation as admissible until the contract discrepancy is resolved by its owning domain. Logistics will not infer acceptance from timestamps, labels, or other Orders internals.

The current source-contract requirement remains external to this Logistics decision. No Orders code, model, workflow, or documentation is changed by this record.

## 3. Read-port and transaction requirements

The VendorOrder fact must be supplied through a typed, read-only, non-locking source port satisfying AR-2: no new row lock, no write or side effect, no network/object-storage/callback, same caller connection and isolation, typed errors, fail-closed on unavailability, and no hidden lock-set expansion.

The existing Orders fulfillment authorization port is not a substitute: it locks the Authorization row and does not provide the required VendorOrder operational-state fact. It must not be called late in WP-D after Logistics has acquired phase B locks.

The result is a point-in-time observation only. It does not replace later Pickup/Handover controls.

## 4. Failure classification

- Any ordinary non-admissible state or ordinary missing/unknown/invalid/out-of-set result: non-audited admission conflict (409).
- Source unavailable or unclassified/infrastructure error: abort the complete WP-D outer transaction, persist no Planning Record/Evidence audit, and map to InfrastructureFailure (503).
- No rejected ordinary VendorOrder state reserves an idempotency key or creates ambiguity audit evidence.

## 5. Combined Mission Planning admission

VendorOrder admission is independent of Store eligibility and LOG-929 readiness. Each is a separate required predicate. In particular, a positive VendorOrder state does not imply Store eligibility or readiness, and neither of those implies VendorOrder acceptance.

No D-1..D-18, O-01..O-12, U-1..U-9, AR-1..AR-3, PO-1, or approved transaction boundary is changed. This decision does not authorize WP-C/WP-D implementation, Physical Design Freeze, tests, CI, SQL, Django commands, deployment, or changes in Orders or any other domain.

## 6. Remaining prerequisites

1. The Orders-owned consumed contract must formally guarantee the stated `processing` semantics.
2. A typed, read-only, non-locking VendorOrder operational-state port must be specified as an integration prerequisite and shown to satisfy AR-2.
3. The exact contract/source implementation remains outside this Logistics work scope.

See LOG-938 §18 and the matching entries in the Decision Log, Roadmap, Implementation Status, Architecture and Document Index.
