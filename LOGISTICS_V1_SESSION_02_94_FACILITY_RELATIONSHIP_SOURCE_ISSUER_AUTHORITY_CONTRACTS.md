# Session 02.94 — Facility Relationship Source, Issuer and Authority Contracts

**Date:** 2026-11-29  
**Status:** Accepted as a technology-neutral logical contract framework only. No legal/business source, issuer, role assignment, exclusivity policy, wire protocol, physical design or implementation is approved.

## 1. Purpose and boundary

Session 02.93 separated Facility identity from ownership, operation, tenancy, physical premises and CurrentCustody. This session defines the minimum contract by which Logistics may receive and evaluate assertions about:

- `FacilityOwnership`: a claim concerning title, ownership or another explicitly classified ownership/economic interest;
- `FacilityOperatorAssignment`: a claim that a party is authorized/responsible to perform a defined operational function within a defined scope;
- `FacilityTenantAssignment`: a claim concerning occupancy, use or a contractual right over a defined scope.

These are three different relationship kinds. A source that can assert one kind does not thereby gain authority to assert the others. An assertion is not itself a Logistics permission, custody transfer, stock right, Hold decision or Facility lifecycle command.

This is a logical contract, not a claim that any government registry, corporate registry, landlord, store system, contract repository or other source exists, is authoritative, is accessible, or has agreed to participate.

## 2. Contract vocabulary and identity separation

Every accepted source assertion must preserve the following distinct identities:

1. **Source namespace** — stable identity of the source system/authority within a controlled namespace.
2. **Source assertion identity** — source-issued stable identity for the asserted relationship or claim.
3. **Source revision** — source-defined revision/version of that assertion; corrections must be linked to the prior revision.
4. **Delivery attempt identity** — identity of one transmission/retrieval attempt; retries do not create new source assertions.
5. **Logistics intake operation identity** — identity used to make local processing idempotent and auditable.
6. **Canonical Facility identity** — Logistics-owned identity; external IDs are namespaced references only.
7. **Party identity** — the exact subject party under a verified identity namespace; display name or free text is insufficient.
8. **Relationship identity** — the Logistics-recognized relationship lineage; it must not be confused with the source assertion or the Facility identity.
9. **Evidence identity/revision** — the exact supporting evidence object/version, independently traceable from the assertion.
10. **Authority/delegation identity** — the exact basis on which the issuer or actor may make this assertion for this source, relationship kind, subject and scope.

Correlation IDs, webhook IDs, transport message IDs, timestamps and local generated IDs cannot substitute for a stable source assertion identity.

If a source cannot supply a stable assertion identity and revision lineage, the intake must be classified as non-authoritative/unreconciled evidence. A locally generated ID may track the intake but cannot claim source-level deduplication or revision certainty.

## 3. Common assertion envelope

A source-family contract must define, at minimum, the following logical information. This list is a semantic requirement, not a proposed JSON payload or database column list.

| Contract element | Required meaning |
|---|---|
| Source namespace | Stable, controlled identity and source version/context |
| Assertion identity | Stable source-issued identity and its uniqueness scope |
| Assertion revision | Monotonic or otherwise source-defined revision semantics; explicit predecessor/supersession link |
| Relationship kind | Exactly one of Ownership, OperatorAssignment or TenantAssignment |
| Facility subject | Exact mapping to one canonical Logistics Facility, with mapping evidence and ambiguity handling |
| Party subject | Exact party identity and identity namespace; no name-only matching |
| Scope | Explicit covered functions/rights, areas/units or other bounded subject scope; unknown scope never expands to all Facilities |
| Claim semantics | What is asserted, what is expressly not asserted, and source-specific limitations |
| Issuer | Authenticated issuer identity and source-side role/mandate |
| Authority basis | Evidence of authority for this issuer, source, relationship kind, party, Facility, scope and effective interval |
| Effective time | Source claim about when the relationship begins/ends or applies |
| Recorded time | When the source recorded/issued the assertion |
| Observed/delivered time | When Logistics retrieved/received the assertion; distinct from effective and recorded time |
| Evidence | Exact evidence references, revisions, provenance and qualification status |
| Status/transition | Asserted, amended, suspended, terminated, withdrawn, contested or source-defined equivalent, with semantics |
| Correction lineage | Prior revision, reason, issuer and attributable correction/withdrawal link |
| Contest/reconciliation | How conflicts, disputed identity, missing evidence and stale assertions are handled |
| Integrity/provenance | Verifiable source provenance and payload/evidence integrity, without treating hashes as proof of truth or authority |

A source contract must define field semantics and absence behavior. Missing, ambiguous, malformed, stale or contradictory values cannot be interpreted as broad permission or affirmative authority.

## 4. Issuer and authority qualification

Authentication answers **who sent the assertion**. Authority answers **whether that issuer may assert this exact fact**. They are separate gates.

Before an assertion can be treated as an authoritative relationship fact, Logistics must be able to evaluate:

- source authenticity and namespace binding;
- issuer identity and the issuer's source-side role;
- the authority instrument/delegation and its provenance;
- relationship kind covered by that authority;
- exact Facility and party/subject scope;
- territorial, functional, contractual or other applicable scope;
- effective interval of the issuer's authority;
- whether delegation is permitted, and the complete delegation chain if used;
- revocation, suspension, expiry and supersession status at the relevant decision time;
- whether the issuer may create, amend, suspend, terminate or merely report the claim;
- whether independent verification or review is required for the action being considered.

Authority is action-specific. Permission to report a source record does not automatically confer authority to create a binding relationship, adjudicate a dispute, grant operational access, release a Hold or change custody.

No role, legal instrument, jurisdiction, source, provider, trust anchor, credential technology or delegation policy is selected in this session. The applicable owner/legal authority must provide those facts.

## 5. Relationship-kind-specific claim boundaries

### 5.1 FacilityOwnership

The source contract must say whether the claim means legal title, beneficial ownership, fractional interest, economic interest, management interest or another explicitly named concept. These meanings must not be collapsed into a generic boolean "owner".

It must define:
- parties and any fractional/undivided interests, if applicable;
- affected Facility and the exact property/operational subject mapping;
- whether the assertion is current, historical, pending, disputed or subject to conditions;
- co-ownership and overlapping-interest semantics;
- source authority to attest title versus merely report a record;
- effective and recorded time, transfer/supersession lineage and contest path.

Ownership alone does not grant operational access, operator authority, tenant rights, custody, stock rights, permission to resolve Cause/release Hold or authority to change Facility identity. Ownership transfer does not rewrite historical custody or operational events.

### 5.2 FacilityOperatorAssignment

The source contract must define the operational responsibility being assigned, not merely name a party as "operator".

It must define:
- permitted functions/capabilities and prohibited or excluded functions;
- exact Facility and operational scope (including partial areas/functions where applicable);
- whether the assignment is primary, shared, delegated, temporary or otherwise qualified;
- assignment authority and delegation lineage;
- start/end, suspension, revocation and handover semantics;
- overlap/conflict behavior for same or incompatible scopes;
- whether the source attests assignment only or also verifies the party's current eligibility.

An operator assignment does not imply ownership, tenancy, universal/exclusive control, custody, stock ownership, authority to resolve Cause/release Hold or permission for every Logistics action. Operational action authorization remains a separate Logistics check against the action-specific policy.

### 5.3 FacilityTenantAssignment

The source contract must identify the exact occupancy/use/contractual right asserted and its bounded scope.

It must define:
- the right type and the relevant contractual/occupancy instrument;
- Facility and exact occupied/usable scope;
- exclusive, shared, partial or time-limited nature, if applicable;
- grantor/issuer authority and any subletting/delegation chain;
- effective interval, renewal, suspension, expiry and termination;
- restrictions, conditions and dispute status.

Tenancy does not imply ownership, operator authority, custody, stock ownership or permission to execute Logistics actions. A tenant cannot be treated as an operator merely because it occupies a Facility.

## 6. Time and temporal claims

Three clocks must remain distinct:

- **Effective time:** when the source claims the relationship applies in the real world.
- **Source-recorded time:** when the source recorded or issued the assertion/revision.
- **Logistics-observed time:** when Logistics obtained and durably recorded that revision.

Late-arriving evidence must not overwrite the historical fact of what Logistics knew at an earlier decision time. A correction with an earlier effective date is a new attributable revision, not silent mutation of prior records.

The source contract must specify timezone/clock semantics, precision, interval boundary convention, ordering guarantees, backdating permissions, future-dated claims, clock uncertainty and how missing/invalid time is handled. No timezone, precision, interval convention or retention duration is selected here.

An expired or revoked issuer credential is evaluated against the authority interval and relevant decision time; it cannot be treated as currently valid solely because the assertion was delivered later.

## 7. Evidence qualification

Evidence is evaluated against the precise claim it purports to support. The contract must identify:

- evidence type and issuer/creator;
- source/provenance and acquisition path;
- exact document/object identity and revision;
- subject/Facility/party/scope binding;
- effective and recorded time;
- authenticity/integrity verification method and its limits;
- completeness, legibility and any redaction;
- expiry, withdrawal, supersession or legal dispute;
- access, privacy, retention and legal-hold restrictions;
- independent corroboration or review requirement, where applicable.

A document's existence or cryptographic hash alone does not prove authenticity, legal effect, issuer authority, admissibility or truth. Evidence qualification and authority qualification are separate. A source assertion without sufficient evidence may be retained as an unverified claim but must not be promoted to authoritative permission.

Reuse LOG-487 audit/security/retention and LOG-518 evidence qualification gates; this session does not weaken or replace them.

## 8. Correction, withdrawal, suspension and termination

Source-side transitions must be represented as attributable, revisioned assertions with explicit semantics:

- **Correction:** identifies the corrected prior assertion/revision and explains what fact is corrected.
- **Withdrawal:** states whether the source retracts the assertion, disputes its validity or merely stops maintaining it. These meanings are not interchangeable.
- **Suspension:** defines the affected rights/functions and the interval/conditions of suspension.
- **Termination/expiry:** defines the relationship end claim and effective time; it does not erase the prior relationship.
- **Supersession:** links a new assertion to its predecessor without deleting historical lineage.

No source transition may silently mutate or delete previously observed assertions or Logistics decisions. Logistics preserves both the earlier and later versions and records which revision was known at each decision point.

A source-side correction, withdrawal, suspension or termination does not automatically:
- transfer CurrentCustody;
- close, suspend or retire the Facility;
- cancel or reassign a Mission/Shipment;
- resolve a Cause or release FacilityHold;
- mutate Store stock or inventory;
- grant a different party operational authority.

Any such effect requires a separate authorized Logistics transition and its own evidence/proof.

## 9. Contest, conflicts and reconciliation

Conflicts are not resolved by last-write-wins, source count, newest delivery timestamp, majority vote or convenience.

The reconciliation process must:
1. preserve each source assertion and revision independently;
2. classify the conflict (identity mapping, issuer authority, relationship kind, subject, scope, time, evidence or substantive claim);
3. determine whether the sources are actually addressing the same Facility, party, right and interval;
4. verify issuer authority for the exact disputed claim;
5. obtain qualified evidence and any required independent/legal/business disposition;
6. record the adjudicator's capability, scope, rationale, evidence and decision time;
7. preserve unresolved/disputed status until the authorized disposition is complete;
8. publish any resulting Logistics-recognized relationship revision with traceable source lineage.

A source's authority may be limited to its own registry or contract. Two apparently conflicting sources may be describing different rights or scopes; Logistics must not infer a universal precedence hierarchy. Precedence rules, adjudicator and legal effect are owner-gated.

When no authoritative reconciliation path exists, the claim remains disputed/unverified. For operational authorization, missing or conflicting operator authority fails closed for the affected action/scope. It must not silently disable unrelated ownership/tenancy facts or rewrite custody.

## 10. Intake, replay and reconciliation behavior

- Same source namespace + assertion identity + revision + same semantic payload must converge to one logical source revision under replay.
- Same identity/revision with a different semantic payload is an integrity conflict and must be quarantined for reconciliation.
- A new revision must link to its predecessor and preserve the prior version.
- A delivery retry is not a new revision.
- An out-of-order older revision is retained as historical evidence and cannot roll back a newer accepted revision.
- A missing revision gap triggers reconciliation according to source guarantees; do not assume the latest delivered revision is complete.
- Cross-source assertions remain distinct even when they appear semantically identical.
- A single source assertion affecting multiple Facilities or parties must be decomposed into separately subject-bound claim instances while retaining the common source incident lineage.
- Ambiguous external-to-canonical Facility or party mapping is not auto-merged; it enters a mapping review state.
- A source with no stable assertion ID may be retained as an evidence submission, but it cannot be treated as replay-safe authoritative state.

No algorithm, transport, queue, API, payload schema, retry count, timeout, polling cadence or physical idempotency key is selected.

## 11. Logistics consumption and action authorization

The integration boundary is read/consume of relationship facts, not delegation of domain ownership to the source.

Before a Logistics action relies on an operator relationship, the action authorization check must evaluate:
- the exact Facility, party, function and scope;
- the relationship revision and effective interval at action time;
- issuer/source qualification and evidence state;
- delegation chain and revocation state;
- action-specific Logistics capability and separation-of-duties requirements;
- any conflicting or contested relationship;
- whether the operation's own proof requirements are met.

An ownership or tenant claim may be relevant context but cannot satisfy an operator capability check by implication.

A relationship update is not an instruction to mutate CurrentCustody, Facility lifecycle, Shipment, Mission, Cause, Hold or stock. The responsible domain transition must remain independently authorized.

## 12. Privacy, security and audit

Only fields necessary to identify the parties, Facility, right/scope, authority and evidence should be consumed. Sensitive contract/document contents should not be copied wholesale when a verifiable reference and qualified extract suffice.

Every material intake, verification, correction, contest, adjudication and action authorization must be attributable to an actor/process, authority basis, exact source revision, evidence revision, operation and time. Access revocation, redaction lineage, legal hold, retention and evidence-unavailable behavior remain governed by LOG-487/LOG-518 and actual applicable policy; no durations or technology are selected.

## 13. Deterministic proof specifications

The following are future proof oracles only; all are **NOT RUN**.

| ID | Scenario | Required oracle |
|---|---|---|
| FAC-SRC-01 | Same assertion/revision delivered repeatedly | One logical revision; delivery attempts remain traceable |
| FAC-SRC-02 | Same assertion/revision, conflicting payload | Integrity conflict; neither payload silently overwrites the other |
| FAC-SRC-03 | New revision corrects prior claim | Both revisions and predecessor link preserved |
| FAC-SRC-04 | Older revision arrives after newer revision | Historical retention; no rollback |
| FAC-SRC-05 | Issuer authenticated but authority expired | Assertion not promoted as currently authoritative |
| FAC-SRC-06 | Issuer may report but not create binding assignment | Retain report; deny binding promotion |
| FAC-SRC-07 | Delegated issuer lacks valid delegation chain | Authority check fails closed |
| FAC-SRC-08 | Authority covers operator assignment but assertion says ownership | Kind mismatch rejected/quarantined |
| FAC-SRC-09 | Party name matches but identity namespace differs | No automatic party merge |
| FAC-SRC-10 | External Facility reference maps to multiple Facilities | No automatic mapping; review required |
| FAC-SRC-11 | Broad party-level claim omits Facility/scope | No global Facility permission inferred |
| FAC-SRC-12 | Operator assignment covers only one function/area | Authorization cannot expand beyond that scope |
| FAC-SRC-13 | Tenant claim presented as operator authority | Operator action denied absent separate operator assignment |
| FAC-SRC-14 | Ownership transfer asserted | No automatic custody, operator or tenant change |
| FAC-SRC-15 | Source withdraws an assertion | Withdrawal meaning evaluated; history preserved; no automatic domain side effects |
| FAC-SRC-16 | Late correction backdates effective time | Effective/recorded/observed times and prior decision knowledge preserved |
| FAC-SRC-17 | Two sources conflict on same apparent relationship | Both lineages preserved; no timestamp/source-count winner |
| FAC-SRC-18 | Sources describe different scopes or right types | No false conflict collapse; claims remain separately classified |
| FAC-SRC-19 | Relationship is contested during action authorization | Affected action fails closed/escalates; unrelated facts remain intact |
| FAC-SRC-20 | Issuer delegation revoked after assertion | Historical assertion retained; future reliance revalidates authority |
| FAC-SRC-21 | Tenant/operator/owner relationship terminates | Other relationship kinds and CurrentCustody remain unchanged |
| FAC-SRC-22 | Source outage or revision gap | State marked stale/unknown per contract; no fabricated current authority |
| FAC-SRC-23 | Evidence hash valid but issuer authenticity absent | Integrity alone does not qualify authenticity/authority |
| FAC-SRC-24 | Evidence access revoked or document unavailable | Prior audit lineage remains; current decision follows evidence policy |
| FAC-SRC-25 | Duplicate delivery races across independent workers | One logical revision; no duplicate relationship effect |
| FAC-SRC-26 | Conflicting updates race with an operational action | Action uses one verified revision/snapshot or fails closed; no mixed-version decision |

## 14. Open owner/source decisions

The following remain explicitly OPEN and must not be invented by architecture:

- actual authoritative source(s) for each relationship kind and jurisdiction;
- legal meaning of ownership, beneficial/fractional interests and competing title claims;
- operator assignment source and who may grant/revoke operational responsibility;
- tenant/occupancy/use-right semantics and subletting/delegation;
- issuer identities, mandates, delegation rules and revocation source;
- accepted evidence classes, independent verification and adjudication authority;
- Facility-to-premises mapping authority and canonical party identity source;
- overlap/exclusivity rules for co-owners, operators and tenants;
- time, backdating, clock and interval semantics;
- privacy, retention, legal hold and access policy;
- freshness expectations, source outage and reconciliation service levels;
- required Logistics actions that must be blocked during a dispute.

No external owner has been identified/contacted and no legal review or source acknowledgement has occurred.

## 15. Gate and implementation status

- LOG-563 remains the accepted semantic boundary for Facility relationships/lifecycle.
- This session adds a source/issuer/authority contract framework only.
- LOG-557 remains OPEN and unchanged; no A/B/C option or destination receipt policy is inferred.
- H-A remains at most one active FacilityHold per CustodyUnit.
- SCR-G06 and SCR-G07 remain OPEN.
- H2 remains externally blocked for actual Identity/OTP and Notifications owner/provider.
- H4-EXECUTE remains BLOCKED; no Logistics executable target/approved physical candidate is established.
- FAC-REL-01..18 and FAC-SRC-01..26 are proof specifications only; all NOT RUN.
- Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.
- No source code, ORM, API, wire payload, schema, key, FK, index, constraint, Migration, database query, executable test or CI run was created/performed.

## 16. Next stage — Session 02.95

Define the Logistics-side **relationship decision and operational authorization contract**: how a verified ownership/operator/tenant assertion becomes a time-bounded, scoped recognized relationship; how action-specific capabilities consume it; how revocation and stale-source status affect already accepted Missions/Assignments; and how authorization decisions are snapshotted and audited without turning a relationship into universal permission. Keep all actual legal/business role assignments and source selection owner-gated.
