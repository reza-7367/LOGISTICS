# Session 02.95 — Facility Relationship Decisions and Operational Authorization

**Date:** 2026-11-29  
**Status:** Accepted as a technology-neutral logical authorization contract only. No real-world role, source, legal policy, capability grant, offline privilege, cache duration, protocol or implementation is approved.

## 1. Purpose and boundary

Session 02.94 defined how Logistics receives and qualifies source assertions for FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment. This session defines the next boundary: how Logistics evaluates a qualified relationship when a particular actor attempts a particular operation.

The governing distinction is:

- a **source assertion** is what an external source claims;
- a **recognized relationship** is Logistics' versioned, qualified interpretation of that claim for a bounded subject, scope and time;
- an **authorization decision** is a decision about one actor attempting one action on one resource under one context;
- an **operation outcome** is the result of the domain command and its own business proof.

These are not interchangeable. A recognized relationship is not a reusable bearer permission. A successful authorization decision does not prove that an operation completed. A courier app's local display of a relationship or permission is not authoritative.

This contract is technology-neutral. It does not select RBAC/ABAC/ReBAC products, a policy engine, token format, cache, API, database structure, real-world roles or business/legal policy.

## 2. Authorization decision tuple

Every protected action must be evaluated against a complete, explicit decision context. At minimum the logical decision input contains:

1. authenticated actor identity and identity assurance/session state;
2. actor's relevant engagement/assignment/delegation context, if any;
3. action identifier with a stable semantic definition;
4. resource identity and resource type;
5. canonical Facility identity where the action is Facility-scoped;
6. exact function, area, unit, route/stop or other requested scope;
7. relevant recognized relationship identity and exact revision(s);
8. source, issuer and delegation qualification status supporting those revisions;
9. effective-time evaluation instant and Logistics-observed knowledge boundary;
10. relevant Mission, Shipment, Pickup/Delivery attempt and custody state/revision;
11. applicable separation-of-duties, conflict, suspension, revocation and restriction state;
12. required evidence/proof preconditions for the requested command;
13. policy version and decision procedure version;
14. request/operation identity and replay/idempotency context.

If a required element is absent, ambiguous, stale beyond the approved freshness policy, internally inconsistent or not verifiable, the affected protected action is denied or routed to explicit reconciliation. It is never granted by default.

The decision must not rely on a client-supplied role string, Facility ID, scope, relationship status, timestamp or capability claim without server-side validation and binding to authoritative state.

## 3. Recognized relationship lifecycle

A source assertion may progress through distinct qualification stages:

- **Received:** delivery/intake recorded; no authority implied.
- **Identity-mapped:** Facility and party mappings are unambiguous and evidenced.
- **Source-qualified:** source namespace and assertion/revision lineage are verified.
- **Issuer-qualified:** issuer and delegation authority are valid for this claim kind, subject, scope and relevant time.
- **Evidence-qualified:** required evidence checks pass under LOG-518 and applicable policy.
- **Semantically qualified:** the claim's meaning, scope, interval and relationship kind are understood without prohibited inference.
- **Recognized:** Logistics records a versioned relationship fact that may be considered by applicable authorization policies.
- **Contested / Suspended / Stale / Expired / Withdrawn / Superseded / Rejected:** explicit non-equivalent states with defined consumption rules.

These are conceptual qualification states, not a prescribed single database enum. Some source claims may remain evidence-only or pending review. A transition to Recognized must record the exact assertion revision, evidence revisions, qualification results, authority basis, reviewer/process and decision time.

Recognition does not mean that every action is allowed. The authorization policy must separately decide which capabilities, if any, may be derived from that relationship.

A relationship revision change creates a new recognizable decision basis. It must not rewrite earlier authorization decisions or operations that relied on a prior snapshot.

## 4. Action-specific capability derivation

Capabilities are action-specific, resource-bound and scope-bound. They are not generic role labels.

A policy must explicitly define:
- the protected action and its semantic effect;
- eligible actor/engagement types;
- required recognized relationship kind(s);
- required scope and relationship overlap rules;
- any independent identity, assignment, training, device or assurance prerequisites;
- separation-of-duties constraints;
- required evidence and command preconditions;
- whether authority must be checked at command acceptance, execution, completion or more than one point;
- revocation/staleness behavior and exception/escalation path.

Examples of action families to be specified individually (illustrative, not grants):
- view a minimum necessary subset of an assigned Mission;
- acknowledge or accept an offered Mission;
- declare arrival at a Pickup Stop;
- record a Store handover attestation;
- confirm Courier receipt of a CustodyUnit;
- record a Delivery attempt;
- capture proof of delivery or a failed-delivery reason;
- initiate a discrepancy/Cause report;
- request reassignment or cancellation;
- execute an authorized handoff or custody transition.

Permission to view does not imply permission to mutate. Permission to prepare/attest readiness does not imply proof of physical handover. Permission to report a discrepancy does not imply authority to resolve a Cause. Permission to operate a Facility does not imply permission to release a FacilityHold or alter CurrentCustody outside the canonical transition contract.

No action matrix or actual actor-role mapping is approved by this illustrative list.

## 5. Separate relationship facts from operational proof

The following separations are mandatory:

- FacilityOwnership does not prove an actor may perform pickup, delivery, inspection or custody operations.
- FacilityTenantAssignment does not prove operator authority.
- FacilityOperatorAssignment is an input to a capability policy, not a universal permission.
- Courier engagement or Mission assignment does not prove Store handover or customer receipt.
- Arrival, GPS proximity, QR scan, photo capture or a client-side button press alone does not prove custody transfer.
- Authorization to submit a command does not establish that its business preconditions or evidence are satisfied.
- A valid command response does not by itself prove that a downstream asynchronous effect completed.

The custody transition continues to require its separately defined evidence/acceptance contract. No relationship authorization may bypass that contract.

## 6. Revocation, expiry, suspension and source staleness

Revocation and stale-source handling must distinguish:
- source assertion withdrawn/corrected;
- issuer authority revoked;
- delegation revoked;
- recognized relationship suspended/expired/contested;
- actor identity/session disabled;
- courier engagement or Mission assignment revoked;
- Facility operational availability changed;
- action-specific capability policy changed.

These events have different scopes and must not be collapsed into a generic "user disabled" state.

At each protected command, Logistics evaluates the current authoritative revision and relevant policy freshness. A prior grant is not permanent. A client cache, previously issued screen or long-lived session cannot preserve a revoked capability.

Source outage or inability to refresh does not automatically mean a relationship is revoked, but it also cannot be treated as proof that it remains valid indefinitely. The system must use a formally approved freshness/fallback policy. Until such policy exists, an action whose safety depends on current status fails closed or enters an explicit pending/reconciliation path.

Revocation after an operation's accepted linearization point does not retroactively erase the historical decision or invalidate an already completed physical fact. It may block subsequent commands and future actions. The exact linearization point and compensation policy for each command must be defined in its domain contract.

## 7. In-flight Mission and Assignment behavior

A change in relationship authority must trigger scoped impact evaluation, not blanket deletion or automatic reassignment.

For an affected in-flight Mission/Assignment, the decision process must:
1. identify the exact Facility, scope, actor, action and relationship revision affected;
2. determine whether the next planned action depends on the revoked/expired/contested authority;
3. distinguish actions already accepted, physically performed, merely prepared, queued, or not yet attempted;
4. preserve accepted historical commands and evidence;
5. block only the affected future action(s) unless a broader safety rule explicitly applies;
6. prevent new offers/acceptance or execution where required authority is absent;
7. place the work into a visible safe state (for example, authority review/reassignment required) without inventing a successful completion;
8. preserve CustodyUnit, Shipment, Cause and Hold lineage;
9. require an independently authorized reassignment/handoff and the normal custody proof before a new actor assumes physical custody;
10. notify the appropriate operational process through an owner-approved channel.

No automatic transfer of Mission, Assignment, CurrentCustody, stock or Facility control follows from relationship termination. Reassignment does not rewrite the prior actor's actions.

If the actor is physically holding a CustodyUnit when authority is revoked, Logistics must not pretend custody has disappeared. It must preserve the known CurrentCustody and invoke a safe, auditable exception/handoff procedure. The actual safe-harbor, emergency and legal policy remains owner-gated.

## 8. Decision snapshot, audit and explainability

For each material authorization decision, retain an immutable logical snapshot sufficient to reconstruct why it was allowed, denied or escalated. The snapshot must bind:

- actor and authentication/session context;
- action and resource;
- Facility and exact scope;
- relationship identity/revision(s);
- source assertion/revision and issuer/delegation qualification references;
- evidence revision references and qualification outcome;
- Mission/Shipment/attempt/custody revision context as applicable;
- policy and decision-procedure versions;
- freshness/known-at boundary and relevant time semantics;
- outcome (allow, deny, indeterminate/escalate) and reason codes;
- evaluator identity/version, correlation/causation context and operation identity;
- decision time and subsequent command outcome linkage.

Do not copy excessive sensitive evidence into the authorization log. Use controlled references and minimized decision facts under LOG-487/LOG-518.

A decision snapshot is an audit record, not a durable permission token. It does not bypass re-evaluation for a later action. Historical reconstruction must use the exact revisions known at the original decision time, not today's current state.

## 9. Indeterminate decisions and reason semantics

At minimum distinguish:
- **DENY:** policy or required precondition explicitly fails;
- **INDETERMINATE:** required fact/source/policy/evidence is missing, stale or cannot be evaluated;
- **ESCALATE / RECONCILIATION_REQUIRED:** an authorized human or source reconciliation path is required;
- **ALLOW:** all applicable checks pass for this exact action/resource/scope/context.

Indeterminate must never be converted to allow by client retry, timeout, offline mode, fallback role, stale cache or optimistic UI. A transport timeout after command submission is an unknown command outcome, not an authorization result; the client must reconcile using the operation identity before retrying a non-idempotent action.

Reason codes should be stable and safe for clients. They must not disclose sensitive source documents, internal security rules or another party's private data.

## 10. Courier app and offline behavior

The Courier App is an untrusted operational client, even when authenticated. It may:
- display the minimum necessary server-provided Mission snapshot;
- prepare a command and attach locally captured evidence;
- queue an operation only where its command contract explicitly supports offline capture;
- show that a submission is pending, unconfirmed or requires reconciliation.

It may not:
- independently derive or extend Facility authority;
- treat cached relationship/role data as current permission;
- declare custody transferred solely because a local action was recorded;
- turn a queued command into a confirmed server-side state transition;
- allow an expired session or revoked assignment to continue mutating protected state;
- infer permission from GPS location, QR data, device ownership or local storage.

Offline capture and offline authorization are separate. A future offline policy may allow narrowly defined evidence capture or preparation, but protected irreversible transitions (including custody transfer, Hold release, Cause resolution, cancellation barriers and stock-affecting outcomes) remain server-authoritative unless a separately approved risk policy defines otherwise.

When connectivity returns, queued commands must be submitted with stable operation identity, original capture time, actor/session provenance, relevant Mission/attempt revision and evidence lineage. Server reconciliation must check current authorization and command preconditions. Late arrival does not make the original capture time equal to server acceptance time.

The UI must clearly distinguish Draft/Queued, Submitted, Accepted, Rejected, Unknown/Reconciling and Completed. It must never show a queued local event as a confirmed completed operation.

## 11. Concurrency and consistency requirements

Authorization must be consistent with the domain command it protects. The design must prevent a time-of-check/time-of-use gap in which authority is revoked or scope changes between authorization and the protected state transition.

The eventual physical design must prove:
- the authorization snapshot and command preconditions refer to a coherent revision set;
- revocation/change racing with command acceptance has a deterministic serialization/linearization outcome;
- duplicate requests do not create duplicate decisions with duplicate business effects;
- a retry after timeout reconciles the original operation identity;
- relationship/policy revisions cannot be mixed across a single decision;
- an old cached snapshot cannot overwrite newer server state;
- simultaneous reassignment and custody handoff cannot create two recognized current holders;
- denial/indeterminate paths do not partially execute protected side effects.

No transaction isolation level, row/advisory lock, version column, constraint, queue, cache invalidation protocol, lease, timeout or retry strategy is selected. Those belong to Physical Design and must be proven against the actual Logistics-owned implementation.

## 12. Cross-domain boundaries

- Logistics owns operational authorization for Logistics commands and its own Mission/Shipment/Custody transitions.
- Accounts/Identity owns authentication and core identity assurance; Logistics consumes an approved contract and does not create a parallel identity authority.
- The source domain/authority owns its source records; Logistics preserves qualified references and its own recognition decisions.
- Stores/Product retains ownership of Store-side stock and disposition actions. Logistics authorization cannot directly mutate stock.
- Orders remains owner of order records and cancellation intent. Logistics enforces its own pickup/custody barriers and emits the required authoritative outcome through the agreed contract.
- Carrier owns external booking/transport facts; Logistics does not infer carrier-side success from an app display.
- Notifications transport approved messages; notification delivery is not proof that an authorization or operation succeeded.
- Courier App and Operations UI are clients, not authorization authorities.

No direct PM/Product/Stores/Accounts model dependency or FK is introduced by this contract.

## 13. Deterministic proof specifications

The following are future proof oracles only; all are **NOT RUN**.

| ID | Scenario | Required oracle |
|---|---|---|
| FAC-AUTH-01 | Recognized owner claim attempts operator-only action | Denied absent separate operator capability |
| FAC-AUTH-02 | Tenant claim attempts operator-only action | Denied |
| FAC-AUTH-03 | Operator assignment covers only one function | Other function denied |
| FAC-AUTH-04 | Operator assignment is contested | Affected protected action indeterminate/denied per policy; no implicit allow |
| FAC-AUTH-05 | Issuer delegation revoked before command acceptance | New command denied/indeterminate |
| FAC-AUTH-06 | Relationship expires before action | Action denied absent valid replacement |
| FAC-AUTH-07 | Source becomes stale beyond approved freshness bound | No allow from stale cache; fail closed/escalate |
| FAC-AUTH-08 | Actor session/identity disabled | Protected command denied independently of Facility relationship |
| FAC-AUTH-09 | Mission assignment revoked | Future actor commands blocked; historical actions preserved |
| FAC-AUTH-10 | Authority revoked after command linearization | Historical accepted outcome preserved; later actions re-evaluated |
| FAC-AUTH-11 | Revocation races command acceptance | One deterministic serialization result; no mixed revision |
| FAC-AUTH-12 | Revocation occurs while courier holds CustodyUnit | CurrentCustody preserved; safe handoff/reconciliation required |
| FAC-AUTH-13 | Mission reassignment after operator revocation | No automatic custody transfer; new actor requires authorized handoff |
| FAC-AUTH-14 | GPS proximity/QR/photo without required handover proof | No custody transition |
| FAC-AUTH-15 | Client submits fabricated role/scope/capability | Server ignores untrusted claim and evaluates authoritative context |
| FAC-AUTH-16 | Authorization decision is later audited | Exact historical revisions/policy and decision reason reconstructable |
| FAC-AUTH-17 | Policy changes after prior decision | Prior snapshot immutable; new action uses applicable new policy |
| FAC-AUTH-18 | Timeout after protected command submission | Outcome remains unknown until operation-identity reconciliation |
| FAC-AUTH-19 | Offline queued custody command arrives after authority revocation | No automatic acceptance; reconcile under current policy and preserve capture provenance |
| FAC-AUTH-20 | Offline evidence capture without transition authority | Evidence may be queued if contract permits; custody remains unchanged |
| FAC-AUTH-21 | Duplicate queued command replay | One business effect; stable operation lineage |
| FAC-AUTH-22 | Old cached permission arrives after newer revocation | Cache cannot restore permission or overwrite server state |
| FAC-AUTH-23 | Authorization depends on multiple relationship revisions | One coherent snapshot; no mixed-version grant |
| FAC-AUTH-24 | Missing policy version or evaluator unavailable | Indeterminate/deny; never permissive fallback |
| FAC-AUTH-25 | Notification reports success but command was denied | Notification cannot change command outcome |
| FAC-AUTH-26 | Authorization allowed but business proof fails | Command does not complete protected transition |
| FAC-AUTH-27 | Relationship ends while Mission has future stops at other Facilities | Only affected scopes/actions blocked; unaffected work is evaluated independently |
| FAC-AUTH-28 | Two actors concurrently claim authority after reassignment | No overlapping grant beyond approved policy; custody remains single-holder under existing invariant |

## 14. Owner-gated policy decisions

The following require explicit business/legal/security owners and are not decided here:

- real actor classes, roles, engagements and delegation authority;
- action-by-action capability matrix and separation-of-duties policy;
- which Facility relationship kinds are relevant to each action;
- acceptable identity assurance and session/device requirements;
- source freshness bounds and outage/fallback behavior;
- exact revocation effective-time and in-flight grace/emergency policy;
- safe-harbor procedure when a courier physically holds goods after authority loss;
- which actions may be captured offline and which must be online-only;
- any offline authorization exception and its risk owner;
- evidence classes, retention, privacy and audit access;
- human escalation/adjudication authority and operational service levels;
- user-visible reason codes and notification recipients.

No owner has approved an offline grant, stale-data grace period, emergency override or legal safe harbor.

## 15. Gate and implementation status

- LOG-563 remains the accepted semantic boundary for Facility relationship/lifecycle.
- LOG-564 remains the source/issuer/authority contract framework.
- This session adds only Logistics-side relationship recognition and action-specific authorization semantics.
- LOG-557 remains OPEN; no A/B/C option or destination receipt policy is inferred.
- H-A remains at most one active FacilityHold per CustodyUnit.
- SCR-G06 and SCR-G07 remain OPEN.
- H2 remains externally blocked for actual Identity/OTP and Notifications owner/provider.
- H4-EXECUTE remains BLOCKED; no Logistics executable target/approved physical candidate is established.
- FAC-REL-01..18, FAC-SRC-01..26 and FAC-AUTH-01..28 are proof specifications only; all NOT RUN.
- Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.
- No source code, API, wire payload, policy engine, ORM, schema, key, FK, index, constraint, Migration, database query, executable test or CI run was created/performed.

## 16. Next stage — Session 02.96

Define the operational lifecycle and command contracts for Mission/Assignment execution across multi-Facility Pickup and Delivery: command acceptance, stop progression, attempt identity, idempotency, unknown outcomes, cancellation/reassignment barriers, custody proof binding and customer handoff. Reconcile the already accepted P0 cancellation/pickup and Store/Courier handover rules; do not reopen accepted decisions without concrete contradiction evidence.
