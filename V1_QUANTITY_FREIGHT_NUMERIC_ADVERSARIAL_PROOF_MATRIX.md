# LOG-478 — V1 Quantity & Freight Numeric Adversarial Proof Matrix

**Status:** Proposed for architecture review; not an accepted numeric policy, storage design, or implementation authorization.  
**Session:** 02.02  
**Date:** 2026-11-27  
**Scope:** Adversarial proof obligations for LOG-451/452 V1 measurement, unit conversion, package quantities, shipment snapshots and freight calculation.  
**Authority:** Complements Data Model §§123–126 and LOG-462 readiness classification. It does not replace their source decisions.

## 1. Purpose and non-goals

LOG-478 turns the accepted semantic quantity-policy matrix and golden arithmetic examples into a field-aware adversarial proof catalogue. It identifies what future executable tests must challenge before a field policy or storage tuple can be closed.

This document deliberately does not:
- choose min/max bounds, coefficient digit ceilings, precision, scale, Decimal context, rounding mode or quantization point;
- infer instrument accuracy, tolerance, calibration interval or carrier limits;
- select PostgreSQL/Django types, schema, columns, indexes, constraints, ORM models or migrations;
- convert synthetic vectors into operational evidence;
- authorize implementation, contract freeze or Physical Design Freeze.

All cases are specifications only. They are NOT RUN unless a later execution record provides the exact code revision, environment, command, result and reproducible artifact.

## 2. Binding semantic baseline

1. V1 quantity domains are MASS, LENGTH and VOLUME; COUNT is nonnegative integer-only.
2. Unit conversions use exact rational relations. Binary floating point and silent rounding are prohibited.
3. Source lexical value, coefficient/scale, original unit identity/revision and provenance are preserved.
4. A normalized or derived value never replaces its source fact.
5. Product declarations, package configuration, actual package observations, shipment snapshots and freight calculations are distinct fact classes.
6. Gross/net/tare equality is exact when all required components are present; no implicit measurement tolerance exists.
7. Freight divisor, minimum, limits, chargeable-weight selection and quantization are scoped to an immutable carrier/service/contract rule revision.
8. Only a rule-authorized freight output may be quantized at its explicitly named stage; no universal rounding behavior is inferred.
9. A new observation, snapshot or calculation is a new immutable fact with lineage; prior facts are not overwritten.
10. Finance-owned currency, payable, invoice, tax, settlement and posting behavior remains outside Logistics V1.

## 3. Proof verdict vocabulary

| Verdict | Meaning |
|---|---|
| NOT-RUN | No execution has occurred. |
| BLOCKED-POLICY | Expected result depends on an unapproved field policy or numeric parameter. |
| BLOCKED-CONTRACT | Expected result depends on an external participant contract or owner disposition. |
| BLOCKED-PLATFORM | Expected result depends on an unapproved database/runtime/storage baseline. |
| PASS | Executed against the exact approved policy and environment; authoritative facts and forbidden side effects inspected. |
| FAIL | Executed and a specified invariant was violated. |
| INCONCLUSIVE | Execution did not establish the required oracle. |

A test exception alone is not PASS. Every executed case must inspect authoritative facts, provenance, revision and side effects.

## 4. Adversarial proof catalogue

### 4.1 Lexical input and source preservation

| ID | Adversarial input / condition | Required oracle | Current status |
|---|---|---|---|
| NAP-01 | Negative sign on a nonnegative quantity field | Reject at the field-policy boundary; retain attributable rejection reason. | NOT-RUN |
| NAP-02 | Leading/trailing whitespace or locale-specific separators | Apply only the approved canonical grammar; never silently normalize locale input. | BLOCKED-POLICY |
| NAP-03 | Exponent notation, NaN, Infinity or malformed coefficient | Reject unless a later field-specific grammar explicitly admits it; no float coercion. | NOT-RUN |
| NAP-04 | Same magnitude with lexical scales such as "1", "1.0", "1.00" | Preserve original lexical/coefficient/scale distinction; equality must not erase source representation. | NOT-RUN |
| NAP-05 | Negative zero or signed zero representation | Preserve or reject according to an explicit grammar; never let runtime normalization decide implicitly. | BLOCKED-POLICY |
| NAP-06 | Source value exceeds a future coefficient-digit or scale limit | Reject without truncation or rounding; exact limit remains field-policy-specific. | BLOCKED-POLICY |

### 4.2 Unit identity, exact conversion and dimensional correctness

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| NAP-07 | Numerically plausible value paired with a unit from another dimension | Reject dimension mismatch before arithmetic. | NOT-RUN |
| NAP-08 | Unknown, unpublished, expired or wrong-scope UnitDefinitionRevision | Reject new selection; historical facts keep their exact revision reference. | NOT-RUN |
| NAP-09 | Equivalent conversion paths produce the same rational result | Canonical rational result is deterministic and path-independent. | NOT-RUN |
| NAP-10 | Conversion factor produces a non-terminating decimal expansion | Keep exact rational intermediate; do not round merely to fit Decimal. | NOT-RUN |
| NAP-11 | Round-trip conversion through supported units | Exact rational round trip returns the original quantity; no precision loss. | NOT-RUN |
| NAP-12 | Canonical unit revision is superseded after a fact was recorded | Existing fact retains original revision; new selection follows explicit current policy. | NOT-RUN |
| NAP-13 | Conversion intermediate is outside a future storage range although the final simplified rational is representable | No premature fixed-scale conversion; storage decision waits for approved tuple and proof. | BLOCKED-PLATFORM |

### 4.3 COUNT and package hierarchy

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| NAP-14 | Fractional COUNT such as 1.5 | Reject; never coerce or round to an integer. | NOT-RUN |
| NAP-15 | Decimal-looking integral COUNT such as 1.0 | Accept or reject only according to explicit canonical integer grammar; no implicit cast. | BLOCKED-POLICY |
| NAP-16 | Zero units-per-package or negative package cardinality | Reject under nonnegative integer semantics and package-specific required-positive rule where applicable. | NOT-RUN |
| NAP-17 | Deeply nested package configuration or cyclic parent relation | Enforce an explicitly approved hierarchy/cycle policy; hierarchy depth remains OPEN. | BLOCKED-POLICY |
| NAP-18 | Aggregated package count exceeds a future configured bound | Reject or route to explicit exception; do not overflow, wrap or truncate. | BLOCKED-POLICY |

### 4.4 Measurement facts and derived values

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| NAP-19 | Gross < tare | Reject exact invariant violation. | NOT-RUN |
| NAP-20 | Gross, tare and net supplied but gross ≠ tare + net | Reject exact arithmetic mismatch; no implicit tolerance. | NOT-RUN |
| NAP-21 | One component is absent | Do not synthesize a missing component or treat unknown as zero. | NOT-RUN |
| NAP-22 | Zero or negative L/W/H where dimensions are present | Reject non-positive dimensions. | NOT-RUN |
| NAP-23 | Derived volume from three exact dimensions | Exact rational product, pinned source revisions and no intermediate rounding. | NOT-RUN |
| NAP-24 | Same package remeasured after repack/damage | Append a new observation with reason and successor lineage; prior observation remains unchanged. | NOT-RUN |
| NAP-25 | Instrument resolution presented as accuracy/tolerance | Keep resolution, uncertainty, accuracy and calibration as separate claims; no automatic tolerance. | BLOCKED-EVIDENCE |
| NAP-26 | Manual and device observations of the same package disagree | Preserve both observations and conflict; no silent averaging or source-method preference. | BLOCKED-EVIDENCE |

### 4.5 Freight rule and calculation

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| NAP-27 | Freight divisor has wrong dimension or unit basis | Reject rule revision as dimensionally invalid. | NOT-RUN |
| NAP-28 | Freight divisor/minimum/limit is missing or sourced from another carrier/service/contract | Do not borrow a global/default value; calculation is blocked. | BLOCKED-CONTRACT |
| NAP-29 | Same immutable snapshot and same FreightRuleRevision are recalculated | Deterministic exact pre-quantization result and stable lineage. | NOT-RUN |
| NAP-30 | Same snapshot evaluated under a new FreightRuleRevision | Create a new calculation identity; preserve prior calculation. | NOT-RUN |
| NAP-31 | Value lies below, exactly on, or above a future configured boundary | Test all three positions and inclusivity only after the owner-approved bound exists. | BLOCKED-POLICY |
| NAP-32 | Value is exactly at a rounding tie or just either side of it | Apply only the named rule's approved mode and quantization stage; no global rounding default. | BLOCKED-CONTRACT |
| NAP-33 | Actual, volumetric and chargeable weights are confused or substituted | Preserve each semantic result and apply only the pinned chargeable-weight selection rule. | NOT-RUN |
| NAP-34 | Freight calculation attempts currency, payable, tax or invoice posting | Reject/out-of-scope at Logistics boundary; do not create Finance-owned facts. | NOT-RUN |

### 4.6 Snapshot, replay and immutable lineage

| ID | Adversarial condition | Required oracle | Current status |
|---|---|---|---|
| NAP-35 | Source profile/measurement changes during snapshot capture | Capture one coherent exact source-revision set or fail explicitly; never mix revisions. | NOT-RUN |
| NAP-36 | Duplicate calculation request with identical operation identity and semantic input hash | One logical calculation effect; retries converge without duplicate facts. | BLOCKED-POLICY |
| NAP-37 | Same operation identity is replayed with a changed semantic input hash | Reject as conflict or create an explicitly new operation under approved identity rules; never silently reuse prior result. | BLOCKED-POLICY |
| NAP-38 | Correction or supersession arrives after downstream calculation | Preserve old calculation and snapshot; create linked successor only when authorized. | NOT-RUN |
| NAP-39 | Historical policy/unit revision is edited or deleted | Prevent mutation; preserve historical reference and audit evidence. | BLOCKED-PLATFORM |
| NAP-40 | Serialization/deserialization changes exact value, unit revision or scale | Round-trip must preserve approved canonical representation and source provenance. | BLOCKED-PLATFORM |

## 5. Promotion requirements

A case may move from this catalogue to an executable test only after all applicable gates pass:

1. **Policy binding:** exact field-policy code/revision, lexical grammar, sign, bounds, inclusivity, source scale, conversion and rounding stage are closed by the accountable owner.
2. **Evidence qualification:** any operational bound or instrument/carrier claim has attributable evidence, scope, effective period and required Q-level; synthetic fixtures do not qualify.
3. **Technical review:** independent reviewer verifies arithmetic, boundary oracle, representation and adversarial coverage.
4. **Business disposition:** accountable owner approves exact operational policy and scope; technical review cannot substitute.
5. **Platform proof:** actual database/runtime baseline and representation are approved; overflow, serialization and migration behavior are reproducible.
6. **Implementation authorization:** separate explicit authorization exists for the relevant physical design and code.
7. **Execution record:** exact command, code revision, environment, result, skips/failures and artifact are recorded.
8. **Independent closure review:** a green test does not close an untested field, scope or adversarial case.

## 6. Policy-to-proof coverage map

| Policy family | Primary cases | External/evidence dependency |
|---|---|---|
| QP-PROFILE-MASS-01 / QP-PACK-MASS-01 | NAP-01..06, 08..13, 19..21, 31 | Product/package operational bounds and lexical policy |
| QP-PROFILE-LENGTH-01 / QP-PACK-LENGTH-01 | NAP-01..13, 22..24, 31 | Package bounds, hierarchy and source grammar |
| QP-PROFILE-VOLUME-01 / QP-MEASURE-VOLUME-01 | NAP-01..13, 22..26, 31 | Whether observed volume is in V1; method evidence |
| QP-PACK-COUNT-01 | NAP-14..18 | Integer grammar, cardinality and hierarchy bounds |
| QP-MEASURE-MASS-01 / QP-MEASURE-LENGTH-01 | NAP-19..26, 35, 40 | Instrument/operator evidence and tolerance policy |
| QP-DERIVED-VOLUME-01 | NAP-09..13, 23, 35, 40 | Exact arithmetic and representation proof |
| QP-FREIGHT-DIVISOR-01 | NAP-07..13, 27..32 | Carrier/service/contract rule evidence |
| QP-FREIGHT-MINIMUM-01 / QP-FREIGHT-LIMIT-01 | NAP-27..34 | Owner-approved carrier limits and boundary semantics |
| QP-FREIGHT-WEIGHT-01 | NAP-27..34, 36..38 | Rule revision, selection and quantization contract |

This crosswalk is a coverage aid, not a declaration that a policy is closed.

## 7. Open dependency register

| Dependency | Blocks |
|---|---|
| Real merchant/package population and authorized source | Operational min/max, hierarchy and count bounds |
| Instrument model/specification and calibration/verification records | Resolution, uncertainty, tolerance and measurement acceptance |
| Carrier/service/contract revisions and attributable owner authority | Divisor, minimum, limits, chargeable-weight rule, rounding and quantization |
| Accountable business-owner identity and scoped disposition | Policy closure and approval |
| Approved database/runtime baseline | Precision/scale, digit ceiling, storage tuple and overflow proof |
| Approved operation identity/retry contract | Duplicate and changed-payload replay proof |
| Approved privacy/retention/access policy | Evidence persistence and audit representation |

No owner, source, carrier contract or instrument has been invented or contacted. These dependencies remain OPEN.

## 8. Session 02.02 disposition

- LOG-478 is **PROPOSED**, not Accepted.
- NAP-01..NAP-40 are logical adversarial proof specifications only; all are NOT-RUN, BLOCKED-POLICY, BLOCKED-CONTRACT, BLOCKED-EVIDENCE or BLOCKED-PLATFORM as marked.
- No numeric bound, precision, scale, digit ceiling, rounding mode, tolerance or storage tuple was selected.
- No real operational evidence was added or qualified.
- No participant owner or authority was invented, verified or contacted.
- No ORM model, migration, SQL/DDL, API, serializer, adapter or workflow implementation was created.
- No executable tests or CI were run.
- Contract Freeze, implementation authorization and Physical Design Freeze remain **NOT APPROVED**.

## 9. Next gate

Continue only with policy-independent structural proof review. For every policy-dependent case, obtain the actual accountable owner, authority source and applicable evidence before closing expected outcomes. Do not promote blocked cases to executable tests and do not start numeric-field physical implementation.
