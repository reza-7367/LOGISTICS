> **CURRENT SOURCE / MODEL OVERLAY — LOG-926 (2026-12-15):** This document remains the logical data-model authority; it is not a physical ERD or blanket schema/migration authorization. Current source implements Shipment, Mission/Manifest, Offer/Assignment, Inbox, Pickup/Custody, Courier handoff and Operations membership models under the single `logistics` app, with 15 Logistics migrations. The current model facade is `logistics/models.py`. Final recipient DeliveryProof and Logistics Facility/FacilityHold, Courier Finance, Tracking and Return-transport model packages are not present in the current Logistics source tree. Do not infer physical constraints or approved production DB mechanisms from logical entities. See `LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md`; broad OP/FH/CF proof obligations remain separately open.

---

> **HISTORICAL BASELINE — 2026-12-03 / LOG-857 (current source/status is reconciled by LOG-926):** This document remains the logical data model authority; LOG-857 made no logical entity, relationship, API or schema decision. The local PostgreSQL 18.6/PostGIS 3.6.2 catalog and Orders SQL qualification recorded by LOG-856 are complete for the inspected development database, superseding the earlier NOT RUN statements below. The remaining cross-domain wait-for graph, Recovery/Courier A0-I, implicit FK KEY SHARE/unique-index/trigger waits and adversarial two-connection matrix are engineering qualification work, not permission to infer new logical relationships or physical constraints. OP-18 remains unimplemented/unqualified. Physical Design Freeze = NO; Implementation Authorization = NO-GO. See LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md and LOGISTICS_ROADMAP.md.
> **LOG-822 data-model governance:** REVIEW_REQUIRED must have one authorized Case-opening command and deferred one-to-one Case/Handoff commit invariant; direct unpaired status mutation is prohibited. Existing MediaAsset workflow is not reusable for OP-18; separate byte-preserving private evidence/access-audit capability is required. No implementation authorization.
> **LOG-821 data-model governance:** LOG-821 یک Ledger واحد با منبع NORMAL_HANDOFF / OPERATIONS_RECONCILIATION، XOR منبع، وضعیت terminal مستقل RESOLVED و اعتبارسنجی Deferred در Commit را پیشنهاد می‌کند؛ این مشخصات هنوز physical freeze یا مجوز migration نیست.
> **LOG-819 data-model governance:** Owner approved no new Field Verifier role. Inspector identity and observed-at time must be recorded as evidence provenance; inspector must be a physically present active `DISPATCH_SUPERVISOR` or `LOGISTICS_ADMIN`. Case opener and evidence recorders cannot resolve the same case. If inspection is unavailable, the case remains unresolved. This policy does not itself freeze physical fields, constraints, or migrations. Current transfer source is a mandatory ordinary Handoff; any future Operations source requires an explicit source discriminator and exact-one-source database invariant without weakening normal RELEASE/RECEIPT rules.


> **Interpretation boundary:** this document defines logical entities, relationships and invariants only. It is not a physical ERD or Django model specification; no field, PK/FK, constraint, index, migration, transaction or locking mechanism is approved by the logical model alone.



## 123. V1 Physical Measurement & Freight Scope (01.75, 2026-11-27)

**Accepted logical scope under LOG-451. No concrete columns, precision declarations, FK/index/constraint, Django model or Migration is approved.**

### 123.1 Dimension and unit registry
V1 registry dimensions are MASS, LENGTH and VOLUME. COUNT is a discrete integer semantic family, not a fractional conversion dimension.

| Dimension | Canonical unit | V1 supported units | Exact relation to canonical |
|---|---|---|---|
| MASS | kg | g, kg, t | g = 1/1000 kg; t = 1000 kg |
| LENGTH | m | mm, cm, m | mm = 1/1000 m; cm = 1/100 m |
| VOLUME | m³ | L, m³ | L = 1/1000 m³ |
| COUNT | integer | semantic count/package code | nonnegative integer only; no fractional conversion |

Each UnitDefinition has a stable Logistics-owned identity and one or more immutable UnitDefinitionRevision records. The revision carries dimension, exact rational conversion definition, publication/effective state and content hash. A revision referenced by any persisted fact cannot be edited or deleted in place. Deprecation prevents new selection where policy requires; it does not invalidate historical references.

### 123.2 V1 entity and cardinality map
- **UnitDimension 1:N UnitDefinition; UnitDefinition 1:N UnitDefinitionRevision.** Exactly one canonical unit is designated per supported dimension/revision set. Canonical identity changes require an explicit migration/reconciliation plan, never an in-place reinterpretation.
- **QuantityPolicy 1:N QuantityPolicyRevision.** A policy revision is bound to a closed semantic field/operation code and one dimension or COUNT semantics. Existing facts retain their selected revision.
- **ProductPhysicalProfile** is a revisioned declaration for a typed product/source identity and optional packaging level. A source may have multiple historical revisions; the currently publishable revision is selected by explicit lifecycle, not by rewriting prior rows.
- **ProductPackageConfiguration** belongs to a profile revision and represents an explicit packaging level, parent/child package relation where needed, integer units-per-package and declared tare/gross/dimensions. V1 does not infer carton geometry from item geometry.
- **PackageMeasurement** is an append-only observation against one actual package/handling-unit identity. It contains observed gross/tare/net mass and length/width/height, each with local unit revision and field policy; method is MANUAL or DEVICE. Actor, instrument and evidence are typed optional provenance. A new observation may explicitly supersede an earlier observation but cannot mutate it.
- **ShipmentPhysicalSnapshot** pins the exact ProductPhysicalProfile revision, ProductPackageConfiguration revision (if used), selected PackageMeasurement observation(s), UnitDefinitionRevision IDs, QuantityPolicyRevision IDs and hashes. It is immutable after acceptance.
- **FreightRuleRevision** is immutable and scoped to a carrier/service/contract identity. Its fields include volumetric divisor and basis, chargeable-weight selection, quantization/rounding policy, minimum billable weight and dimensional/weight limits.
- **FreightCalculation** is append-only and binds one ShipmentPhysicalSnapshot to one FreightRuleRevision. It stores reproducible inputs/outputs, policy/rule versions, calculation implementation version, result and reason/provenance. Re-rating creates a new calculation identity with an explicit reason.

### 123.3 Field semantics and invariants
1. Gross mass = net mass + tare mass within the exact field policy; missing components are not fabricated.
2. Length, width and height are positive under their field policy; edge ordering/canonical orientation is not assumed unless a package rule explicitly defines it.
3. Volume is either supplied as a declared/observed fact or derived from the three pinned dimensions using exact arithmetic; derived volume records its source measurement and policy revisions.
4. MASS/LENGTH/VOLUME conversions require equal dimension and immutable local unit revisions. COUNT never converts to mass, length or volume.
5. COUNT and units-per-package are nonnegative integers with explicit bounds; no Decimal fractional count.
6. Product declarations, package observations, shipment snapshots and freight derivations are distinct fact types. No one may overwrite another.
7. Remeasurement and re-rating append new facts and retain prior provenance.
8. A snapshot and calculation are reproducible without querying the current product profile, current unit revision, current device or current tariff.
9. A change in unit revision, policy revision, source hash, measurement selection or FreightRuleRevision changes semantic calculation identity.
10. Freight chargeable weight is a tariff result, never a measured mass. Monetary amount and financial posting remain Finance-owned.

### 123.4 Numeric policy status
The exact precision, scale, accepted range, canonical decimal mode, rounding mode and quantization point remain OPEN for every field. The rational unit definitions do not imply that all persisted measurements can be represented at a single Decimal scale. No NUMERIC(p,s) tuple is inferred from conversion factors or a display unit.

### 123.5 V1 exclusions
Area, temperature, pressure, arbitrary compound/non-linear units, density-based conversion, automated calibration, package optimization, carrier invoice reconciliation and monetary billing are deferred. No Logistics inventory balance or duplicate custody-content quantity ledger is introduced.

### 123.6 Proof matrix
Required cases: exact rational conversions and round trips; unsupported/mismatched dimensions; stale/deprecated revision handling; gross/net/tare invariant; invalid/zero/negative dimensions; manual/device provenance parity; append-only remeasurement; snapshot pinning after source edits; deterministic freight result for identical snapshot/rule; changed rule produces new result; tariff rounding boundaries; duplicate/idempotent commands; replay with changed semantic hash; and Finance boundary rejection.

All proof cases remain NOT RUN. This logical scope does not approve implementation or Physical Design Freeze.


## 124. V1 Quantity Policy Field Matrix & Golden Vectors (01.76, 2026-11-27)

**Accepted semantic matrix under LOG-452. Numeric bounds/precision/scale remain OPEN; this is not a physical schema.**

### 124.1 Policy matrix

| Policy code (revision 1 candidate) | Field family | Sign / semantic rule | Unit / conversion | Rounding | Numeric closure |
|---|---|---|---|---|---|
| QP-PROFILE-MASS-01 | Declared product net/gross/tare mass | Nonnegative; gross/net/tare relationship validated when all are supplied | MASS local revision; exact rational only | Forbidden | min/max, precision, scale OPEN |
| QP-PROFILE-LENGTH-01 | Declared product/package L/W/H | Strictly positive when supplied | LENGTH local revision; exact rational only | Forbidden | min/max, precision, scale OPEN |
| QP-PROFILE-VOLUME-01 | Explicit declared package volume | Strictly positive when supplied | VOLUME local revision; exact rational only | Forbidden | min/max, precision, scale OPEN |
| QP-PACK-COUNT-01 | units-per-package and package cardinality | Nonnegative integer; fractional values rejected | COUNT semantic code; no fractional conversion | Forbidden | integer storage/business maximum OPEN |
| QP-PACK-MASS-01 | Declared package tare/gross mass | Nonnegative; gross >= tare when both defined | MASS local revision; exact rational only | Forbidden | min/max, precision, scale OPEN |
| QP-PACK-LENGTH-01 | Declared package L/W/H | Strictly positive when supplied | LENGTH local revision; exact rational only | Forbidden | min/max, precision, scale OPEN |
| QP-MEASURE-MASS-01 | Observed gross/tare/net mass | Nonnegative; gross = net + tare when all components are present under exact arithmetic | MASS local revision; exact rational only | Forbidden | min/max, precision, scale and instrument tolerance OPEN |
| QP-MEASURE-LENGTH-01 | Observed package L/W/H | Strictly positive | LENGTH local revision; exact rational only | Forbidden | min/max, precision, scale and instrument resolution OPEN |
| QP-MEASURE-VOLUME-01 | Explicitly observed package volume, if supported by a validated method | Strictly positive | VOLUME local revision; exact rational only | Forbidden | min/max, precision, scale and method tolerance OPEN |
| QP-DERIVED-VOLUME-01 | Volume derived from pinned L × W × H | Positive; provenance must identify all three dimensions | Exact product of canonical rational lengths; no intermediate rounding | Forbidden | output representation/scale OPEN; retain rational if not exact in target |
| QP-FREIGHT-DIVISOR-01 | Freight volumetric divisor and unit basis | Strictly positive; dimensionally valid against rule basis | Exact rational rule parameter; no generic unit conversion shortcut | Forbidden for divisor | allowed range/precision/scale OPEN; carrier evidence required |
| QP-FREIGHT-MINIMUM-01 | Minimum billable weight threshold | Nonnegative | MASS local revision pinned by FreightRuleRevision | Rule-defined only at named billing quantization point | bounds/precision/scale OPEN |
| QP-FREIGHT-LIMIT-01 | Carrier/service mass and dimension limits | Positive when a limit is configured | MASS or LENGTH local revision, as field declares | Forbidden | bounds/precision/scale OPEN |
| QP-FREIGHT-WEIGHT-01 | Actual, volumetric and chargeable weight outputs | Actual/volumetric are nonnegative; chargeable follows the pinned selection rule | MASS local revision and exact source/rule snapshots | Only chargeable result may apply explicit rule quantization | output precision/scale and rounding mode OPEN per rule |

The policy codes are semantic identities for V1 design and must be registered as closed codes before implementation. If later review splits a family by operation or source trust level, create a new code; do not reinterpret an existing policy revision.

### 124.2 Source representation and canonicalization
- Source values retain exact coefficient and scale, source unit identity/revision and source hash.
- Canonical comparison uses the dimension's canonical unit only when the operation requires it; the source value is never replaced.
- A canonical rational numerator/denominator is the exact intermediate. Reduction by greatest common divisor is allowed for deterministic serialization; converting to Decimal is allowed only if exact under the selected field policy.
- Negative values, exponent notation, NaN, Infinity, locale-formatted numbers and malformed coefficients are rejected at the boundary. A transport encoding must define one canonical decimal grammar before implementation.
- COUNT accepts integer syntax only; values such as 1.0 or 1.5 are not silently coerced to integer counts.

### 124.3 Validation matrix
- Missing optional declaration: allowed and remains unknown; do not infer from product dimensions.
- Missing measurement required by a selected freight rule: reject freight calculation with a stable missing-input error.
- Zero mass component: allowed where semantically valid; negative mass: reject.
- Zero or negative L/W/H: reject when dimensions are present.
- Gross < tare: reject. If net is supplied too, require exact gross = tare + net; do not apply tolerance unless a future field policy explicitly defines instrument uncertainty.
- Unit dimension mismatch, unknown/unpublished revision, unsupported unit or inexact conversion: reject.
- Overflow or value outside a closed policy bound: reject. Since bounds are not yet closed, no arbitrary maximum may be enforced by this architecture entry.
- Device measurement and manual measurement share the same domain validation; source method affects provenance/trust evidence, not arithmetic semantics.

### 124.4 Golden arithmetic vectors (NOT EXECUTED)
All expected values below are exact rational values. These vectors prove arithmetic semantics only and are not operational limits.

| ID | Input | Expected exact result | Expected behavior |
|---|---|---|---|
| GV76-01 | 250 g | 1/4 kg | exact conversion |
| GV76-02 | 2.5 t | 2500 kg | exact conversion |
| GV76-03 | 125 mm | 1/8 m | exact conversion |
| GV76-04 | 2.75 cm | 11/400 m | exact conversion |
| GV76-05 | 3 L | 3/1000 m³ | exact conversion |
| GV76-06 | 400 mm × 300 mm × 200 mm | 3/125 m³ | exact derived volume; no float |
| GV76-07 | gross 2 kg, tare 1/2 kg, net 3/2 kg | equality holds | accept invariant |
| GV76-08 | gross 2 kg, tare 3/2 kg, net 3/4 kg | gross != tare + net | reject |
| GV76-09 | units-per-package = 12 | integer 12 | accept |
| GV76-10 | units-per-package = 3/2 | fractional count | reject |
| GV76-11 | 100 cm to MASS | dimension mismatch | reject |
| GV76-12 | negative package edge length | negative physical dimension | reject |
| GV76-13 | zero package edge length | non-positive physical dimension | reject |
| GV76-14 | 1 kg converted to unsupported unit revision | unknown/unpublished revision | reject closed |
| GV76-15 | same pinned snapshot + same FreightRuleRevision | identical exact pre-quantization result | deterministic |
| GV76-16 | same snapshot + changed FreightRuleRevision | new calculation identity | do not overwrite prior result |

### 124.5 Still OPEN — required business evidence
1. Maximum/minimum product and package mass and dimensions by V1 customer segment.
2. Scale resolution, calibration/verification requirements and accepted uncertainty by manual/device measurement method.
3. Maximum package hierarchy depth, units-per-package and shipment package count.
4. Supported decimal grammar, maximum coefficient digits and source scale retention limits.
5. PostgreSQL/Django storage representation and overflow strategy after field maxima are approved.
6. Carrier-specific divisor, minimum billable weight, limits, rounding mode and quantization point.
7. Whether observed volume is in V1 mandatory scope or only derived from dimensions.

No arbitrary values are selected for these items. P76 golden vectors are design fixtures only; all remain NOT RUN until executable tests exist.


## 125. V1 Scenario-to-Evidence Matrix (01.77, 2026-11-27)

**LOG-453 accepts the scenario catalogue and evidence obligations only. No numeric limits are inferred from these archetypes.**

| Scenario ID | Operational archetype | Facts to capture | Evidence owner / source | Numeric decisions still OPEN |
|---|---|---|---|---|
| SC-77-01 | Small retailer, one parcel | product declaration, selected package level, manual gross/tare/net and L/W/H, carrier service | retailer operations; anonymized sample parcels | all min/max, increments, scale and storage |
| SC-77-02 | Wholesaler, nested packs/cases/pallets | explicit parent-child package graph, integer units-per-package, per-level dimensions/mass | wholesaler packaging catalogue and warehouse owner | hierarchy depth, count maxima, per-level ranges |
| SC-77-03 | Lightweight parcel | actual mass, dimensions, derived volume, selected service | scale record and carrier contract/rate guide | mass resolution, divisor, minimum, rounding |
| SC-77-04 | Bulky / low-density parcel | edge measurements, actual mass, dimensional eligibility and rejection | carrier/service dimensional restrictions | edge limits, combined limits, tolerance |
| SC-77-05 | Manual measurement | actor, timestamp, method, source entry, repeat reading and correction reason | operator workflow and audit sample | manual increment, acceptable discrepancy, input bounds |
| SC-77-06 | Device-assisted measurement | device/model/identity, raw output, resolution, calibration/verification evidence | instrument owner/supplier and device records | resolution, uncertainty, calibration interval |
| SC-77-07 | Multi-carrier comparison | same snapshot evaluated under distinct rule revisions | carrier contracts and effective service documents | each divisor, minimum, limit and quantization |
| SC-77-08 | Repack, damage, reweigh | old/new package identity, observation lineage, supersession reason | handling operation and exception record | thresholds that trigger remeasurement |
| SC-77-09 | Missing/stale source facts | absent fields, source revision/hash, stale and unknown-unit cases | source-system owner and integration samples | freshness windows and source-specific bounds |
| SC-77-10 | Multi-handling-unit shipment | per-unit facts, membership, aggregation and calculation lineage | dispatch manifest and carrier acceptance record | shipment count and aggregation limits |

### 125.1 Evidence record required for every candidate bound
A candidate bound is admissible only when its evidence record includes: field/policy code; scenario ID; value and unit; whether it is an observed sample, documented hard limit or proposed business limit; source identity/hash and effective date; accountable owner; sample coverage; instrument resolution/uncertainty if relevant; applicable carrier/service/contract; exception and overflow behavior; and reviewer disposition.

### 125.2 Decision rules
- Do not turn sample extrema into hard business bounds without explicit owner approval and coverage rationale.
- Do not equate instrument resolution with accuracy or tolerance.
- Do not generalize a carrier/service limit to another carrier, service or contract.
- Do not infer package geometry from child items or package levels.
- Do not make a missing optional product declaration a zero.
- A new observation or repack is append-only and must not rewrite an accepted snapshot.
- Numeric policy closure requires traceable evidence plus exact and adversarial vectors; otherwise the field remains OPEN.

### 125.3 Collection status
No merchant dataset, instrument specification, carrier contract or production measurement sample was supplied or independently verified in this session. SC-77-01..SC-77-10 are scenario coverage fixtures, not observed facts. All numeric bounds, resolution, tolerance and storage parameters remain OPEN. No executable tests were run.


## 126. Evidence Dossier Logical Record & Candidate Policy Gate (01.78, 2026-11-27)

**Logical information model only; no table, Django model, API schema or Migration is approved.**

### 126.1 Dossier record
A future EvidenceDossier groups immutable EvidenceRecord identities for one policy question and includes:
- dossier_id and revision;
- target field/policy code, operation, scenario IDs and applicability scope;
- accountable business owner, evidence steward and technical reviewer;
- status: DRAFT, COLLECTED, PROVENANCE_CHECKED, QUALIFIED, TECHNICALLY_REVIEWED, BUSINESS_APPROVED, POLICY_CANDIDATE, APPROVED, REJECTED or SUPERSEDED;
- collection protocol, population/frame, strata, period, sampling method and coverage statement;
- conflict register, limitations, decision rationale and review/freshness date;
- source/evidence hashes and supersession lineage.

### 126.2 EvidenceRecord
Each immutable record contains:
- evidence_id, dossier revision and source identity/hash;
- source class: OBSERVED_SAMPLE, CONTRACTUAL_LIMIT, INSTRUMENT_SPECIFICATION, BUSINESS_APPROVAL or TECHNICAL_CONSTRAINT;
- qualification Q0/Q1/Q2/Q3 and reviewer rationale;
- issuer/owner, source version, published/effective/expiry/collection dates;
- original value/coefficient/scale/unit revision where applicable;
- scenario, population stratum, package level, carrier/service/contract and instrument identity where applicable;
- observation method, actor role, device resolution, uncertainty/accuracy and calibration/verification status as separate optional facts;
- sample count, independent entity count, repeated-reading count, missingness, exclusions, outlier treatment and bias limitations;
- claim type (observed value, sample extremum, contractual hard limit, proposed business boundary or technical capacity), inclusivity and applicability;
- correction/supersession relation, conflict status and reviewer disposition.

### 126.3 Candidate QuantityPolicyRevision
A candidate policy revision references exact dossier/evidence revisions and declares field-specific sign, minimum/maximum, inclusivity, source scale/grammar, conversion behavior, rounding stage, overflow/rejection and effective scope. It remains a proposal until Q3 qualification, technical proof and explicit business-owner approval. A changed evidence set or scope creates a new candidate revision; it must not rewrite an approved revision.

### 126.4 Sampling integrity rules
- Distinguish independent merchants/parcels from repeated readings of the same entity.
- Preserve raw observations and document sampling frame, strata, exclusions, missingness and selection bias.
- Do not combine unlike carriers/services, device models, package levels or effective periods without a justified stratified analysis.
- No universal sample count or confidence threshold is fixed by this architecture entry; it must be justified for the decision risk and population by the responsible reviewer.
- Synthetic test fixtures are never evidence records for real-world bounds.

### 126.5 Evidence dossier review checklist
A dossier is incomplete if any applicable item is missing:
1. Target field/policy and scenario scope.
2. Identifiable source, issuer/owner, version/date and integrity hash.
3. Evidence class and claim type.
4. Exact value/unit/source representation.
5. Applicability/effective period.
6. Sampling population, method, coverage and limitations for samples.
7. Device resolution versus uncertainty/accuracy/calibration separation where applicable.
8. Carrier/service/contract scoping where applicable.
9. Conflicts, exceptions, overflow and rejection behavior.
10. Business-owner disposition, technical review and audit trail.

No qualifying external or operational evidence was supplied in Session 01.78. All business bounds, instrument properties, carrier parameters and storage tuples remain OPEN.


## 127. Evidence Dossier Worksheet and Registers (Session 01.79)

The blank controlled collection artifact is `EVIDENCE_DOSSIER_TEMPLATE.md`. It defines documentation-level registers for dossier identity, source and claim provenance, independent sampling units versus repeated readings, raw observations, instruments/calibration, carrier/service/contract revisions, conflicts, SC-77-01..SC-77-10 coverage, Q0–Q3 qualification, candidate field-policy mapping, privacy, rejection and append-only supersession.

These are logical record shapes for evidence collection, not approved persistence entities or database tables. No ORM model, key, FK, constraint, index, SQL/DDL, Migration or API schema is selected by this worksheet. Exact source lexical values and unit revisions must be retained; conversions require exact provenance. Unknowns stay OPEN. No empirical values or storage tuple were approved in Session 01.79.


## 128. Evidence Acquisition Queue and Source Provenance (Session 01.80)

The planning registers in `EVIDENCE_ACQUISITION_PLAN.md` define acquisition workstreams, scenario/source mapping, source status, authorization status, requested evidence, dossier linkage and blockers. These are planning records only, not persisted Logistics entities or approved database tables.

The evidence lifecycle remains: candidate discovery → authorization/protocol → controlled collection → provenance/applicability review → Q0–Q3 qualification → explicit business disposition → technical storage proof. Missing sources and permissions remain OPEN; no defaults or synthetic operational observations may fill gaps. No schema, ORM model, key, constraint or Migration is approved.


## §129. Evidence Source Intake Record Shape — Logical Governance Only (Session 01.81)

The source-request pack introduces a human-operable intake shape for future evidence collection. It does **not** define a persistence schema, ORM model, SQL table or migration.

A future Evidence Dossier must be able to associate each acquired claim with: acquisition ID, source role/identity, authorization state, scenario, field/policy scope, source artifact identity, issuer/revision/effective period where applicable, raw lexical value, original unit, measurement method, observation/package state, remeasurement lineage, instrument facts, carrier/service/contract scope, verification route, conflict state, Q0–Q3 qualification and separate technical/business disposition.

Source lifecycle states are explicitly distinct: DISCOVERED, CONTACTED, AUTHORIZED, DECLINED, UNAVAILABLE, RECEIVED, VERIFIED, QUALIFIED-Q2 and QUALIFIED-Q3.

Repeated readings must not be counted as independent entities merely because they have separate timestamps. Rejected or superseded evidence remains traceable rather than being silently overwritten.

No field type, key, precision/scale, range, digit ceiling, database storage tuple or retention implementation is approved by this section. No real evidence has been received or qualified in Session 01.81.


## §130. Evidence-to-Policy Closure Record — Logical Governance Only (Session 01.82)

Before a future numeric policy revision can be closed, its logical record must link the policy/field, operation, V1 scenario scope, population, evidence dossier and source claims, evidence class, exact raw value/unit, derived normalization where applicable, technical review, conflict state, business disposition, proposed revision, rejection/exception rules and storage-proof reference.

Closure states are: OPEN, EVIDENCE-PENDING, CANDIDATE, TECHNICALLY-REVIEWED, BUSINESS-APPROVED, STORAGE-PROVEN, CLOSED and REOPENED. State transitions do not bypass required reviews.

The closure matrix also requires adversarial checks for boundaries, signs, lexical forms, conversion, intermediate overflow, serialization, stale evidence, conflicting claims, carrier scope and incorrect interpretation of instrument resolution.

This is a logical governance record, not a database schema. No field type, key, precision/scale, range, digit ceiling, storage tuple or migration is approved by §130.


---

## §131 — Policy Revision Lineage & Implementation Requirement Boundary (LOG-459)

در مدل منطقی، هر field یا invariant قابل پیاده‌سازی که به یک operational/numeric policy وابسته است باید در آینده lineage صریح داشته باشد:

Evidence Dossier → Qualified Claim → Policy Revision → Implementation Requirement

### Binding model rules
- Policy Revision هویت نسخه‌دار policy است و با overwrite جایگزین نمی‌شود.
- Implementation Requirement باید به Policy Revision مشخص ارجاع دهد.
- Storage Proof باید قبل از تثبیت representation فیزیکی وجود داشته باشد.
- policyهای وابسته می‌توانند dependency صریح داشته باشند؛ dependency به معنی ادغام policyها نیست.
- conflict unresolved مانع بسته‌شدن policy وابسته است.
- successor revision باید predecessor و reason for supersession را نگه دارد.

### Physical-design implication
این قرارداد هنوز table/column/FK/index/check constraint، Django model، Migration، SQL/DDL یا numeric tuple انتخاب نمی‌کند. هدف آن این است که وقتی evidence واقعی policy را بست، انتقال از مدل منطقی به مدل فیزیکی بدون provenance gap انجام شود.

---

## §132 — Pilot Readiness & Claim Intake Boundary (LOG-460)

قبل از هر Evidence Intake واقعی، یک Pilot Readiness Record کنترل‌شده باید authority، roles، scope، collection method، permitted-use، retention، dossier و start decision را مشخص کند.

در سطح منطقی، observation raw باید از Claim و derived/normalized values متمایز بماند.

### Required lineage
**Raw Fact → Claim → Qualified Claim → Policy Revision**

هر Claim باید source artifact، scenario، scope و وضعیت qualification داشته باشد. REJECTED/SUPERSEDED history حذف نمی‌شود.

این بخش هنوز table/column/FK/index/check constraint، Django model، Migration، SQL/DDL یا numeric storage tuple را تعیین نمی‌کند.

## §133 — First Pilot Dossier Execution Records / LOG-461

این بخش رکوردهای **منطقی و موقتِ اجرای Evidence Dossier** را تعریف می‌کند؛ به معنی schema/table/model فیزیکی نیست.

### 1. Evidence Artifact Record

برای هر artifact دریافتی: Artifact ID، source owner/role، provenance، applicable scenario، carrier/service/contract revision در صورت ارتباط، authenticity status، integrity reference، permitted-use status و retention/disposal reference.

### 2. Raw Observation Record

برای هر مشاهده: Observation ID، scenario، package/handling-unit reference، raw lexical value، original unit، method، instrument reference در صورت مجاز بودن، timestamp/date با minimization، initial/remeasurement، remeasurement reason/lineage، operator role، package state و anomaly/missingness.

Raw fact جایگزین normalized/derived value نمی‌شود.

### 3. Claim Record

برای هر claim: Claim ID، dossier/pilot، scenario، claim statement، population/applicability، evidence class، artifact/observation references، source revision/effective period، exclusions، conflicts، Q-level، technical disposition، business disposition و policy/storage references.

### 4. Qualification invariants
- Q0/Q1/Q2/Q3 باید per-claim ثبت شوند.
- Q3 بدون Q2 basis، technical review لازم و business disposition صریح معتبر نیست.
- Q3 به‌تنهایی Policy Closure نیست.
- conflicting claims نباید با میانگین‌گیری یا انتخاب خاموش حذف شوند.
- pilot coverage نباید به کل V1 تعمیم داده شود مگر evidence و decision مستقل آن را ثابت کند.

### 5. Physical-design boundary
این رکوردها تا زمان Storage Proof و Physical Design Freeze صرفاً logical هستند. هیچ table name، PK/FK، index، SQL type، precision/scale یا migration از این بخش نتیجه‌گیری نمی‌شود.


## §134 — Physical Data Design Readiness / LOG-462

ماتریس LOG-462 وضعیت concernهای داده را از هم جدا می‌کند. این طبقه‌بندی مدل فیزیکی نیست.

### Structurally-ready semantics
- تفکیک ProductPhysicalProfile، PackageMeasurement، ShipmentPhysicalSnapshot و FreightCalculation؛
- حفظ raw lexical measurement و original unit در کنار هر derived/normalized value؛
- provenance و revision lineage؛
- immutable history و successor/supersession semantics؛
- evidence dossier / artifact / observation / claim به‌عنوان مفاهیم منطقی.

### Still gated
- physical key/FK strategy، cardinality، uniqueness و delete behavior؛
- numeric field types، precision/scale، range و digit ceiling؛
- persistence mechanism برای immutability؛
- transaction/locking/idempotency؛
- audit actor/approval enforcement؛
- privacy, retention, deletion و database/platform baseline.

این ماتریس هیچ table، column، index، SQL type، Django model یا Migration را تعیین نمی‌کند. وضعیت هر concern باید از PHYSICAL_DESIGN_READINESS_MATRIX.md خوانده شود.


## §135 — Logical Fact Lifecycle and Provenance / LOG-463

این بخش semantic lifecycle را تعریف می‌کند و physical data model نیست.

### Semantic separation
- Source Artifact: مدرک/مرجع منبع.
- Raw Observation: مشاهده با lexical value و original unit.
- Derived Fact: خروجی محاسبه با ارجاع به inputها و transformation revision.
- Domain Declaration: assertion اعلام‌شده توسط actor مجاز.
- Shipment Snapshot: مجموعه immutable از facts انتخاب‌شده در زمان capture.
- Freight Calculation: خروجی rule revision مشخص روی Snapshot مشخص.
- Claim/Policy Revision/Review: لایه‌های assertion، تصمیم و approval مستقل.

### Historical lineage
Correction، remeasurement، supersession و withdrawal باید به رکورد قبلی ارجاع دهند و رکورد successor مستقل داشته باشند. Superseded به‌معنی حذف یا بی‌اعتبار بودن تاریخی نیست. Derived values با تغییر input درجا recompute نمی‌شوند؛ successor derivation ساخته می‌شود.

### Selection and time
«آخرین رکورد» به‌تنهایی معیار انتخاب نیست. scope، status eligibility، source/policy revision، effective period و supersession chain باید مشخص باشند. Recorded time، observed time و effective time مفاهیم جدا هستند.

### Physical boundary
کلیدها، FK/cardinality، delete behavior، event sourcing، persistence، timestamp precision، SQL/Django types و migrations همچنان OPEN هستند. مرجع تفصیلی: `IMMUTABLE_FACT_LIFECYCLE_PROVENANCE.md`.


---

## §136 — Logical State Transition and Approval Model / LOG-464

این بخش مدل منطقی گذار و disposition است، نه schema یا state storage.

### Logical responsibilities
- Initiator / Domain Operator: آغاز transition در scope مجاز.
- Evidence Steward: intake، provenance و dossier completeness.
- Technical Reviewer: applicability، reproducibility، qualification و technical disposition.
- Accountable Business Owner: business approval و policy disposition.
- System Process: اجرای deterministic با حفظ initiating authority/context.
- Audit / Control Reviewer: بازبینی مستقل تصمیم‌های material.

### State semantics
Source Artifact، Raw Observation، Derived Fact، Domain Declaration، Shipment Snapshot، Freight Calculation، Claim، Policy Revision و Review/Disposition transitionهای مستقل دارند. جدول کامل from/to، guard و disposition در `STATE_TRANSITION_APPROVAL_MATRIX.md` است.

### Invariants
- state transition به‌تنهایی Q-level، accuracy، source authority یا approval را اثبات نمی‌کند.
- technical review و business approval مستقل‌اند؛ self-approval برای تصمیم‌های material ممنوع است.
- failed transition نباید partial state یا lineage بسازد.
- approval فقط برای object/revision/scope بررسی‌شده معتبر است و خودکار به successor منتقل نمی‌شود.
- rejected/withdrawn/superseded/out-of-scope records برای استفاده نامعتبرند، مگر disposition صریحاً کاربرد محدود دیگری را مجاز کند.
- اصلاح و recovery با successor/repair record و audit مستقل انجام می‌شود، نه overwrite.

### Physical boundary
Role mapping، principal identity، cardinality، transition history storage، state enforcement، transaction/locking/idempotency، audit integrity و retention همچنان OPEN هستند. هیچ table، column، key، constraint، ORM model یا Migration تصویب نشده است.


---

## §137 — Cross-Domain Consistency Proof Model / LOG-465

این بخش مجموعه invariants و proof obligations است، نه مدل فیزیکی یا schema پیام.

### Logical concepts
Logical Operation یک business intent با identity پایدار در میان attempts است؛ Attempt یک اجرای همان intent؛ Participant صاحب تصمیم/اثر؛ Acknowledgement پاسخ برای operation و revision دقیق؛ Unknown Outcome نتیجه نامشخص پس از timeout؛ Partial Completion یعنی حداقل یک participant commit کرده اما success predicate کامل نشده است. Compensation و Reconciliation action/disposition مستقل با lineage هستند.

### Invariants
- operation identity و causal lineage در تمام participant results حفظ می‌شود.
- local commit از global completion جداست.
- duplicate، retry، stale request و out-of-order event نباید duplicate effect یا state regression بسازند.
- unknown/partial/conflicting outcome باید قابل مشاهده و recoverable باشد.
- هر participant فقط facts تحت مالکیت خود را authoritative می‌کند.
- compensation و repair با actionهای جدید و مجاز انجام می‌شوند.
- H-A: برای هر CustodyUnit حداکثر یک FacilityHold فعال.

### Physical boundary
Operation IDs، message envelope، idempotency key، participant registry، transaction boundary، lock/isolation، outbox/inbox، event sourcing، audit store، retry/timeout و schema هنوز OPEN هستند. هیچ entity/table/column/constraint/ORM model/Migration تصویب نشده است.


---

## §138 — FacilityHold Logical Concurrency Model / LOG-466

این بخش proof semantics برای H-A است، نه schema یا پیشنهاد representation.

### Binding invariant
برای هر CustodyUnit حداکثر یک FacilityHold فعال وجود دارد. چند Hold Cause می‌توانند مبنای یک Hold باشند، اما نباید به چند active FacilityHold تبدیل شوند. حل یک cause به‌تنهایی Hold را آزاد نمی‌کند؛ هر cause blocking قابل‌اعمال باید disposition معتبر داشته باشد.

### Operation semantics
- Establish/Activate Hold: ایجاد یک Hold منطقی یا استفاده از Hold فعال موجود.
- Add Cause: ثبت cause جدید بدون overwrite و بدون ایجاد Hold فعال دوم.
- Resolve Cause: disposition فقط برای cause مشخص.
- Release Hold: فقط با authority و پس از رفع تمام blocking causeهای مرتبط.
- Contest/Withdraw/Supersede: عملیات متمایز با lineage؛ اثر آن‌ها بر eligibility نیازمند policy است.

### Unresolved model questions
Cause identity، deduplication/equivalence، reason representation، active boundary، state names، cardinality، transfer/re-scope، release authority و movement compatibility OPEN هستند. هیچ table، column، key، relation، constraint یا ORM model تعیین نشده است.


---

## §139 — Fulfillment-to-Shipment Logical Proof Model / LOG-467

این بخش مرز facts و proof obligations را تعریف می‌کند، نه entity/schema design.

### Owner facts
Order owns fulfillment intent and order revisions; Inventory owns stock/reservation/release decisions; Logistics owns shipment/handling-unit/snapshot/dispatch/custody facts. Carrier and Finance/Accounting retain their respective carrier and financial facts.

### Invariants
- Shipment authorization references exact Order and Inventory revisions/scopes.
- Reservation request/timeout is not reservation success.
- Partial Inventory outcome remains partial.
- Shipment snapshot is coherent across exact source revisions and immutable after capture.
- Duplicate intent/retry cannot create duplicate logical reservation or shipment.
- Cancellation/release/compensation facts remain with the owning domain.
- Shipment, dispatch, carrier delivery, Order completion and financial posting are distinct facts.

### Physical boundary
Reservation model, cardinality, keys, message identity, idempotency, transaction/locking, partial allocation, expiry and schema remain OPEN. No table, ORM model, migration or API is defined.


---

## §140 — Cross-Domain Contract Evidence and Acknowledgement Concepts / LOG-468

این بخش مفاهیم و invariants لازم برای بستن قرارداد را ثبت می‌کند؛ entity یا schema نیست.

### Logical references required
- originating business intent and revision;
- participant attempt and causal relation to the intent;
- exact Order revision and line/scope;
- exact Inventory decision and covered/uncovered scope;
- Logistics shipment/handling-unit facts and immutable snapshot source set;
- amendment/cancellation/release requests;
- owner-attributable acknowledgements and decisions;
- compensation, conflict and reconciliation lineage.

### Invariants
- هر acknowledgement باید به operation/revision/scope دقیق متصل و از نظر authority attributable باشد.
- partial، pending، unknown، rejected و completed outcomes مستقل باقی می‌مانند.
- timeout یا missing acknowledgement outcome را unknown می‌کند، نه success یا rejection.
- timestamp/insertion order به‌تنهایی برای انتخاب outcome معتبر نیست.
- source revisions در snapshot باید coherent باشند؛ تغییر بعدی successor fact می‌سازد.
- هر domain فقط facts خودش را authoritative می‌کند.
- H-A: حداکثر یک FacilityHold فعال به ازای هر CustodyUnit.

### Physical boundary
ID/key format، correlation envelope، cardinality، deduplication storage، message schema، FK، transaction، locking، persistence، retention و ORM/Migration همچنان OPEN هستند. CG-01..CG-20 در سند LOG-468 ثبت شده‌اند؛ هیچ data model فیزیکی تصویب نشده است.

---

## §141 — Contract Review and Clause Disposition Records / LOG-469

این بخش صرفاً فیلدهای معنایی لازم برای review record را فهرست می‌کند و schema نیست.

### Logical review information
Clause identity and proposed wording؛ domain owner role؛ technical reviewer role؛ authority basis؛ decision scope؛ disposition؛ rationale؛ evidence references؛ conditions/exclusions؛ conflict references؛ decision date/time؛ superseded clause/revision؛ reopen trigger.

### Invariants
- Disposition فقط برای clause/revision/scope بررسی‌شده معتبر است.
- عدم پاسخ معادل acceptance نیست.
- Business approval و technical review مستقل‌اند.
- Conflicting claims حفظ می‌شوند و بدون authority حذف/ادغام نمی‌شوند.
- Successor decision باید lineage و supersession را حفظ کند.

### Physical boundary
Reviewer identity storage، signatures, keys, workflow, schema, audit store, retention and authorization enforcement remain OPEN. No entity/table/column/key/ORM/Migration is approved.

---

## §142 — Proof Traceability Concepts / LOG-470

این بخش صرفاً مفاهیم traceability اثبات را ثبت می‌کند؛ schema یا data model نیست.

### Logical proof references
Proof ID/revision؛ invariant/claim؛ owner map و authority basis؛ initial source facts و revisions؛ operation/interleaving؛ failure point؛ allowed/forbidden outcomes؛ oracle؛ recovery disposition؛ evidence refs؛ verdict و supersession lineage.

### Invariants
- هر proof باید به contract clause و domain fact owner متصل باشد.
- BLOCKED-CONTRACT، INCONCLUSIVE و NOT-RUN هرگز PASS نیستند.
- timeout یا caller exception بدون بررسی authoritative owner facts oracle کافی نیست.
- duplicate/retry proof باید اثر authoritative و lineage را بررسی کند.
- partial proof باید covered/uncovered scope را مقایسه کند.
- compensation proof باید original و compensating facts را حفظ کند.

### Physical boundary
Proof storage، test artifact schema، execution environment، keys، relations، ORM، migrations و CI configuration در این تصمیم انتخاب نشده‌اند.

---

## §143 — Canonical Proof Reference and Coverage Lineage / LOG-471

این بخش فقط مفاهیم ردیابی را مشخص می‌کند و schema نیست.

### Logical traceability
Source document/revision؛ source proof ID؛ canonical cross-reference؛ invariant؛ domain owner؛ contract clause؛ evidence class؛ overlap classification؛ coverage gap؛ execution verdict؛ supersession lineage.

### Invariants
- Source IDs immutable references هستند؛ renumbering یا reuse ممنوع است.
- Crosswalk relation به معنی equivalence یا حذف source case نیست.
- هر proof به clause/owner/evidence dependency متصل می‌شود.
- NOT RUN، BLOCKED-CONTRACT و INCONCLUSIVE هرگز PASS نیستند.
- Added proof case policy یا owner decision را جعل نمی‌کند.

### Physical boundary
No proof registry entity/table/key/index, ORM, migration, storage schema or execution artifact format is selected.

## §144 — Contract Dependency Traceability Concepts / LOG-472

این بخش فقط مفاهیم منطقی traceability را ثبت می‌کند و schema/data model اجرایی نیست.

برای هر Contract Gap: gap ID؛ source proof references؛ accountable owner role؛ required acknowledgements؛ evidence classes؛ minimum closure artifact؛ implementation blocker؛ disposition state؛ authority/provenance؛ conflict/supersession lineage.

هیچ table، key، FK، field type، index، constraint، state enforcement یا persistence انتخاب نشده است. همه CGها OPEN و proofها NOT RUN هستند.


## §145 — Authority Verification and Decision-Binding Concepts / LOG-473

مرجع governance: `PARTICIPANT_AUTHORITY_VERIFICATION_PROTOCOL.md`.

این بخش صرفاً مفاهیم منطقی authority/provenance را ثبت می‌کند و data model یا schema اجرایی نیست.

### Logical authority reference
Authority record ID؛ respondent identity reference؛ represented participant/domain؛ role/responsibility source؛ authority artifact/revision/issuer؛ permitted action؛ delegation chain؛ decision scope؛ effective interval؛ verification status؛ independence/conflict review؛ reviewer reference؛ response binding؛ revalidation event؛ supersession/revocation lineage.

### Invariants
- Authority is action-, scope-, participant- and time-bounded; no blanket credential.
- A response must bind to exact clause revision and scope.
- Technical review does not equal business approval; information provision does not equal source attestation.
- Delegation must preserve chain, limits and permitted sub-delegation.
- Revocation/supersession does not erase historical decisions; impact is explicitly reviewed.
- Unknown authority fields remain unknown; no inferred identity, role or grant.
- Each participant dispositions only its own facts and obligations.

### Physical boundary
No authority entity/table/key/FK/index, identity provider, IAM/SSO/PKI/signature, schema, ORM, migration, API, audit store or retention mechanism is selected. No real authority evidence has been received or verified.


## §146 — Clause-Level Authority and Disposition References / LOG-474

این بخش فقط روابط منطقی میان gap، participant، action و disposition را ثبت می‌کند و schema اجرایی نیست.

### Logical references
Contract gap ID؛ clause/revision؛ fact-owning participant؛ respondent authority reference؛ permitted action؛ independent technical-review reference؛ consumer acknowledgement reference؛ evidence/dossier reference؛ scope/effective period؛ disposition; condition/exclusion; conflict/supersession lineage.

### Invariants
- یک clause ممکن است چند business owner disposition مستقل داشته باشد.
- هر disposition فقط به authority record و action/scope معتبر خودش bind می‌شود.
- Consumer acknowledgement مالکیت یا تأیید source fact را منتقل نمی‌کند.
- Technical review، business disposition و formal contract execution مستقل هستند.
- Missing owner disposition leaves the overall gap OPEN.
- Conditional/out-of-scope dispositions require explicit bounded scope and accountable condition/exclusion.
- Conflict preserves all assertions; no majority, arrival-order or silent-merge rule.

### Physical boundary
No gap registry, participant table, approval table, FK, key, schema, ORM, migration, API, workflow engine or storage mechanism is selected.


## §147 — Contract Closure and Freeze Decision References / LOG-475

مفاهیم منطقی صرفاً برای traceability؛ این بخش schema یا persistence design نیست.

### Logical closure references
Contract package/revision؛ CG ID/clause revision؛ participant and bounded scope؛ authority record/action؛ source evidence/dossier/claim؛ technical review؛ business disposition؛ consumer acknowledgement؛ condition/exclusion؛ conflict/reopen/supersession lineage؛ freeze decision؛ implementation authorization reference.

### Invariants
- Clause closure does not imply interface closure; interface closure does not imply whole-contract freeze.
- Freeze-candidate is not frozen; frozen contract is not implementation-authorized.
- Every required owner disposition and applicable consumer acknowledgement must be present and scope-bound.
- Missing/conflicted/unauthorized/expired response blocks affected closure.
- Conditional approval is not closure while conditions remain unresolved.
- Reopening preserves prior revision and lineage.
- No majority/percentage approval rule.

### Physical boundary
No closure-state table, approval entity, contract registry, key/FK/index, schema, ORM, migration, API, workflow engine or persistence mechanism is selected.


## §148 — Contract Closure and Revision Lineage Concepts / LOG-476

مفاهیم منطقی و غیر اجرایی:
- Gap ID و exact clause revision/scope؛ subclause identity؛ owner disposition references؛ authority references؛ evidence/qualification references؛ technical review؛ consumer acknowledgement؛ condition/exclusion records؛ proof-readiness/execution references؛ dependency closure references؛ closure/suspension/reopening/supersession lineage؛ independent closure decision.

Invariants:
- status dimensions مستقل هستند؛ یک status واحد نباید authority/evidence/review/proof/closure را ادغام کند.
- partial subclause closure، parent gap را نمی‌بندد.
- Conditional acceptance تا تحقق و تأیید condition، closure نیست.
- CLOSED فقط به revision/scope مشخص bind می‌شود.
- Reopen/supersede، رکورد تاریخی را حذف یا overwrite نمی‌کند.
- Proof READY با proof PASS و implementation authorization متفاوت است.
- Contract Freeze و Physical Design Freeze دو gate مستقل هستند.

No entity/table/key/FK/index/state-enforcement/schema/ORM/migration/SQL/DDL or storage design is selected.


## §149 — Canonical Contract Closure State Semantics / LOG-477

Logical state vocabulary reconciliation only:
- Canonical gap/clause lifecycle comes from LOG-476.
- LOG-475 term CLAUSE-CLOSED maps only to LOG-476 CLOSED for exact clause revision and scope.
- CLOSURE-PENDING, SUSPENDED, CONFLICTED, REOPENED, SUPERSEDED and OUT-OF-SCOPE-CLOSED retain distinct semantics.
- Conditional dispositions and conditions require independent records and explicit owner-authorized disposition; blocking invariants cannot be silently waived.
- No state table, entity, key, index, FK, constraint, schema, ORM, migration or persistence mechanism is selected.


## §150 — Numeric Adversarial Proof Catalogue / LOG-478 (Proposed)

The proposed document `V1_QUANTITY_FREIGHT_NUMERIC_ADVERSARIAL_PROOF_MATRIX.md` defines NAP-01..NAP-40 across lexical input, exact conversion, COUNT/package hierarchy, measurement facts, freight rules, snapshots, replay and immutable lineage.

This catalogue is a proof-design supplement to §§123–126. It does not close any field policy, evidence requirement, precision/scale, digit ceiling, rounding rule, storage tuple or platform choice. It does not authorize models, migrations, SQL/DDL, API contracts, implementation or Physical Design Freeze.

Every case is NOT-RUN or explicitly BLOCKED by policy, evidence, contract or platform dependency. Synthetic cases remain test fixtures, never operational evidence. LOG-478 remains Proposed pending review; LOG-451/452 accepted semantics and LOG-462 readiness classifications are unchanged.


## §151 — Snapshot-to-Freight Revision-Pinning Proof Catalogue / LOG-479 (Proposed)

The proposed `SNAPSHOT_TO_FREIGHT_REVISION_PINNING_PROOF_MATRIX.md` defines SFP-01..SFP-28 for source identity/eligibility, coherent capture, immutable shipment snapshot, correction/successor lineage and exact FreightRuleRevision binding.

This is a technology-neutral proof catalogue supplementing LOG-463/465/467/470/478. It does not select source-selection cutoff, temporal precedence, snapshot multiplicity, transaction/locking/isolation, idempotency key, retry/TTL, database, persistence, API or schema. It does not change numeric policy or storage decisions under LOG-451/452/478.

All cases are NOT-RUN or BLOCKED as marked. No participant owner disposition, operational evidence, executable test, CI, ORM model, migration, SQL/DDL, API, adapter or workflow was created. LOG-479 remains Proposed; Contract Freeze, implementation authorization and Physical Design Freeze remain NOT APPROVED.


## 152. Cross-Domain Structural Consistency Review / LOG-480 (02.04, 2026-11-27)

**Status: Proposed review artifact; no physical schema or implementation authorization.**

LOG-480 cross-checks ownership, fulfillment-to-shipment, Custody/FacilityHold, freight/accounting boundary, immutable lineage, temporal semantics, concurrency, approval separation and readiness classifications across the current proof/document set.

### 152.1 Findings
- Order ownership of order/line identity, revision, fulfillment intent, amendment and cancellation is consistent with Logistics consuming an exact eligible revision.
- Inventory ownership of stock, allocation, reservation, eligibility and release is consistent; requests are not authoritative outcomes.
- Logistics ownership of shipment, handling unit, package/measurement snapshot, dispatch and custody is consistent.
- Carrier acceptance/delivery and Finance/Accounting posting remain independent facts.
- H-A remains consistent: at most one ACTIVE FacilityHold per CustodyUnit; causes do not become separate active Holds.
- FreightCalculation remains a Logistics physical/tariff fact and does not become an Accounting payable, invoice, tax or settlement record.
- Snapshot-to-FreightRuleRevision lineage is structurally consistent, but temporal selection, cutoff and snapshot multiplicity remain open.
- Event/effective/observed/recorded times are distinct; insertion/arrival order cannot establish authority.
- Timeout/unknown, retry, compensation and reconciliation semantics remain consistent with LOG-465/467/479.

### 152.2 Explicit closure queue
SCR-G01 Order amendment/cancellation cutoff; SCR-G02 Inventory reservation/expiry/revalidation; SCR-G03 Accounting freight-evidence/posting/reconciliation boundary; SCR-G04 Carrier tariff authority and rerating; SCR-G05 snapshot temporal cutoff/multiplicity; SCR-G06 physical identity/cardinality; SCR-G07 audit/security/retention enforcement.

These are not resolved by this review. No new ownership decision or financial model is introduced. The detailed matrix is CROSS_DOMAIN_STRUCTURAL_CONSISTENCY_REVIEW.md.

### 152.3 Status
All LOG-480 review cases are documentation-level findings. No executable tests or CI were run. Contract Freeze, implementation authorization and Physical Design Freeze remain **NOT APPROVED**.


## 153. LOG-481 Accounting Freight Evidence Boundary

**Status: Proposed; semantic boundary only.**

LOG-481 establishes no Accounting entity in the Logistics data model. The only accepted logical direction is that Logistics can expose immutable FreightCalculation evidence with exact Shipment Snapshot and FreightRuleRevision lineage; Accounting separately owns acceptance and all financial facts.

### 153.1 Required lineage
A future cross-domain contract must be able to correlate one Logistics operation, Shipment, immutable Snapshot revision, exact FreightRuleRevision, FreightCalculation revision, source provenance and correction/supersession lineage. This is a semantic contract requirement, not a physical key/schema decision.

### 153.2 Prohibition
The presence, acceptance or correction of a FreightCalculation must not be modeled as a Logistics payable, receivable, invoice, tax, settlement or posting fact. Those remain outside V1 Logistics.

SCR-G03 remains OPEN/NOT CLOSED. No ORM model, migration or financial schema was created.


## 154. LOG-482 Order Cancellation / Amendment Boundary

**Status: Proposed; semantic boundary only.**

LOG-482 adds no Order entity to the Logistics data model. The logical requirement is traceability from each affected Logistics action to the exact authoritative Order revision, scope and applicability/cutoff decision consumed.

A later amendment/cancellation creates a new fact/lineage relationship where applicable; it does not mutate historical Shipment, Snapshot or Custody facts. Inventory release, stop/hold/return/recall and financial consequences remain owner-specific and are not inferred by Logistics.

SCR-G01 remains OPEN/NOT CLOSED. No ORM model, migration, FK, API or physical key was created.


## §155 — Inventory Reservation / Expiry / Revalidation Boundary / LOG-483

**Status: Proposed; semantic boundary only.**

LOG-483 adds no Inventory entity/table to the Logistics data model. The logical requirement is traceability from each affected Logistics action/snapshot to the exact Inventory reservation identity, revision, scope and authoritative eligibility/revalidation result consumed.

Reservation expiry, revalidation and release remain Inventory-owned facts. A later Inventory result does not mutate an immutable Logistics snapshot; it creates a new fact/successor lineage where applicable.

SCR-G02 remains OPEN/NOT CLOSED. No ORM model, migration, FK, API or physical key was created.

## §156 — Carrier Tariff / Rerating Boundary / LOG-484

LOG-484 هیچ Carrier entity یا tariff table به مدل Logistics اضافه نمی‌کند. Logistics فقط exact tariff/rule revision و scope مجاز را مصرف و FreightCalculation lineage را immutable نگه می‌دارد. Commercial pricing و Accounting effects خارج از این مدل هستند.
SCR-G04 OPEN/NOT CLOSED؛ هیچ ORM/migration/API/physical key ایجاد نشد.

## §157 — Snapshot Temporal Cutoff / Multiplicity / LOG-485

LOG-485 هیچ snapshot cardinality یا temporal column strategy را freeze نمی‌کند. الزام منطقی فقط coherent immutable snapshot با source revision set و selection boundary قابل ردیابی است. Multiplicity و cutoff policy هنوز باز است.
SCR-G05 OPEN/NOT CLOSED؛ هیچ schema/constraint/transaction mechanism انتخاب نشد.

## §158 — Physical Identity / Cardinality / LOG-486

LOG-486 physical schema را تعریف نمی‌کند. identity class، cardinality، uniqueness scope، tenant scope، lifecycle و composite-key ordering باید قبل از freeze اثبات شوند. اختلاف "(facility_id,id)" و "(id,facility_id)" همچنان blocker است.
SCR-G06 OPEN/NOT CLOSED؛ هیچ PK/FK/index/constraint/DDL/ORM انتخاب نشد.

## §159 — Audit / Security / Retention / LOG-487

LOG-487 هیچ audit/security/retention table یا mechanism ایجاد نمی‌کند. actor/authority، delegation، tenant isolation، audit integrity، retention، legal hold، erasure و backup باید با policy/owner evidence تعیین شوند.
SCR-G07 OPEN/NOT CLOSED؛ هیچ compliance یا legal claim صادر نشد.


## §160 — Closure Readiness / LOG-488

LOG-488 does not add entities or relationships. It consolidates readiness across SCR-G01..G07. Logical ownership boundaries remain as previously documented; unresolved policy, cardinality and physical proof obligations remain open. No schema change is implied.

## §161 — Owner Disposition Evidence / LOG-489

LOG-489 introduces a governance/evidence register, not a Logistics domain model. It defines the information needed to substantiate external authority and clause-level dispositions. It does not assign domain ownership or create persisted entities.

## §162 — Implementation Promotion Gates / LOG-490

LOG-490 defines process gates P0–P9 only. It does not authorize ORM models, migrations, keys, APIs, events or workflows. Physical design remains gated by contract and proof outcomes.


## §163 — Order / Inventory Cross-Domain Proof / LOG-491

LOG-491 adds no entities or physical relationships. It specifies cross-domain proof obligations for Order revision/cancellation, Inventory reservation/expiry/release and Logistics shipment authorization. No FK or migration dependency is introduced.

## §164 — Carrier / Accounting Freight Handoff / LOG-492

LOG-492 adds no Carrier tariff or Accounting financial entities to the Logistics model. FreightCalculation remains a Logistics fact; financial acceptance/posting remains Accounting-owned. No schema or API is selected.

## §165 — Snapshot Source Revision Coherence / LOG-493

LOG-493 inventories candidate source families only. It does not establish mandatory snapshot membership, multiplicity, cutoff, clock strategy or temporal columns. No physical model change is implied.

## §166 — Evidence Availability / LOG-494

LOG-494 is an evidence classification artifact, not a domain model. No external owner evidence is treated as received or verified based solely on repository specifications.

## §167 — Test Readiness / LOG-495

LOG-495 defines proof layers and evidence records, not executable tests or persistence structures. No test framework, database isolation or implementation mechanism is selected.


## §168 — G01/G02 Clause Crosswalk / LOG-496

LOG-496 adds traceability only. It creates no domain entities, relations or persistence requirements. The Order and Inventory ownership boundaries remain unchanged; all mapped clauses remain contract-gated.

## §169 — Candidate Invariants / LOG-497

LOG-497 is a candidate review catalogue, not a model decision. No candidate is newly accepted and no table, key, relationship or state enum is introduced.

## §170 — Facility Key Impact / LOG-498

LOG-498 identifies physical evidence surfaces but does not select the Facility key order. No PK, FK, index, ORM relation, migration or DDL is changed.

## §171 — Evidence Intake / LOG-499

LOG-499 defines governance metadata for external source evidence. It does not create persisted Logistics entities or assert Order/Inventory evidence has been received.

## §172 — Facility Object Inventory / LOG-500

LOG-500 is a blank investigation worksheet. It does not assert that any specific physical object exists and creates no schema requirement.


## §173 — Order / Inventory Evidence Request / LOG-501

LOG-501 is an evidence-intake protocol only. It adds no Order or Inventory entity, state, field, relationship, FK, or event schema. No external evidence is claimed received.

## §174 — Facility Key Inspection / LOG-502

LOG-502 defines a read-only investigation procedure. It does not select a composite key order or assert the existence of any physical object.

## §175 — Cross-Domain Closure Dependencies / LOG-503

LOG-503 describes review dependencies only; it does not alter domain ownership, cardinality, lifecycle, or schema semantics.

## §176 — Test Fixture Provenance / LOG-504

LOG-504 defines evidence classes for test inputs and doubles. It does not create runtime entities or establish external conformance.

## §177 — Implementation Entry / LOG-505

LOG-505 is a promotion checklist, not a data-model approval. No ORM, DDL, API/event schema, or migration is authorized.


## §178 — Order / Inventory Trace Capture / LOG-506

LOG-506 defines evidence capture fields and scenarios only. It does not introduce event schemas, identifiers as persisted fields, or source-domain state transitions.

## §179 — Facility Identity / Cardinality / LOG-507

LOG-507 compares identity patterns and cardinality proof obligations. It selects no primary key, unique constraint, relationship, or tenant model.

## §180 — Security Threat / Control Traceability / LOG-508

LOG-508 is a governance catalogue; it does not define IAM roles, authorization states, retention durations, or audit schema.

## §181 — Evidence Package Integrity / LOG-509

LOG-509 defines evidence manifest metadata, not a Logistics runtime entity or storage model.

## §182 — Stage 5 Exit / Handoff / LOG-510

LOG-510 is a stage-gate document and does not alter domain entities, cardinality, or lifecycle semantics.


## 124. Stage 5 evidence governance (02.35–02.39, 2026-11-27)

LOG-511..LOG-515 add evidence qualification, layered Facility key reconciliation, adversarial scenario execution, contradiction tracking and Stage 5 exit audit. These do not select physical keys/FKs or business policies. The Facility composite-key order conflict remains unresolved; no migrations/DDL/ORM changes are authorized.


## 125. Evidence operations and proof readiness (02.40–02.44, 2026-11-27)

LOG-516..LOG-520 define owner dispatch tracking, read-only Facility evidence capture, qualification hard gates/scoring, adversarial fixture execution and dependency-ordered Stage 5 gates. They do not resolve Facility key order or approve domain policy. No source/database inspection, tests or migrations were performed.

## LOG-522 — Facility Key Evidence Correction and Repository Baseline (2026-11-27)

The GitHub tracked-tree review at `93ba12461c65ef0ef14c26276d403721cfd9de51` found no Logistics app, Facility model path or Logistics migration package. The inspected `stores/models.py` describes Store-related commerce/location models, not a Logistics Facility.

The two prose tuples `(facility_id,id)` and `(id,facility_id)` have no identified source/model/migration/catalog object behind them in the reviewed evidence. They must not be described as an observed source-level conflict. Their status is **UNSUBSTANTIATED DOCUMENTATION ASSERTION**; neither order is selected.

SCR-G06 remains OPEN for the full physical identity/cardinality/tenant/FK/lifecycle/concurrency obligations. This correction does not authorize a schema, ORM mapping, DDL, index, FK or migration. PostgreSQL catalog, deployed data and concurrency evidence remain NOT RUN.

The same audit identified PinMarket/FreshMarket product code and project-state artifacts in the LOGISTICS repository tree despite the stated isolation boundary. No files or history were cleaned; repository remediation requires explicit authorization. See `LOGISTICS_REPOSITORY_SCOPE_AND_SOURCE_BASELINE_AUDIT.md`.

## LOG-523 — Product Composition and Domain Boundary Decision (2026-11-27)

PinMarket is one integrated product; Logistics is a modular subsystem within it. A shared repository containing product modules is expected and is not a defect. Logistics must own its domain model, lifecycle and invariants while integrating with Orders, Stores, Accounts, Inventory and Accounting through explicit contracts, typed IDs, events and reviewed application boundaries. Avoid unreviewed direct ORM/FK/migration coupling. No separate product or repository is implied.

This decision retracts the prior LOG-522 suggestion that the presence of PinMarket/FreshMarket code requires repository separation. It does not change the finding that no Logistics app, Facility model path or Logistics migration package was found in the inspected tree. Facility tuple order remains unselected and SCR-G06 remains OPEN.


## §126. Bounded V1 Shipment Context and Domain Exclusions (LOG-525)

The only in-scope V1 shipment business purpose is a **customer order delivered from its originating store to the customer-requested destination**.

1. A Logistics shipment/handling-unit aggregate represents physical transport execution for an eligible customer-order scope; it is not a wholesale consignment, replenishment task or inventory-transfer record.
2. The exact Order revision/line or shipment scope, store origin, customer destination and fulfillment eligibility must be supplied through an authorized Orders-facing contract. The final field shape remains OPEN.
3. Store-side pickup readiness is an owner fact. Logistics may consume its authoritative result but cannot manufacture or infer it. Exact Stores source semantics remain OPEN.
4. Inventory stock, reservation, allocation and release remain Inventory-owned. There is no direct Logistics-to-Inventory model relationship or command requirement in this V1. Orders coordinates upstream Inventory decisions and only then issues an eligible fulfillment intent.
5. No Logistics stock balance, reservation, allocation, replenishment or inter-facility transfer ledger is introduced.
6. Accounting for shops/wholesalers is outside current Logistics V1. Freight calculation, if retained for carrier/service selection, remains a Logistics-owned transport calculation and is not an Accounting posting, invoice, payable or shop-book entry.
7. Wholesale transport, wholesaler-to-store movement, replenishment and inter-store/inter-warehouse transfers are excluded. Historical wholesale packaging scenarios do not widen this business scope.
8. Carrier delivery evidence is returned to Orders; Logistics does not independently finalize the customer Order.

No table, key, FK, index, check constraint, Django model, Migration, DDL or physical design is approved by this logical scope statement.


## §127 — Current Source Boundary Correction (LOG-526)

No `inventory` Django app exists in the current source baseline. Current stock is represented by `stores.Product.stock`; Orders currently coordinates payment decrement and cancellation restoration. Logistics V1 therefore has no direct Inventory aggregate, FK, query or command requirement. Any future Inventory domain/app is a separate evolution; no stock ledger/reservation model is to be introduced into Logistics from this audit.

The current `OrderItem` references `stores.Product`. Catalog package revisions carry package type/level/quantity/description but no evidenced physical mass/dimensions. Measurement provides versioned sale units and measurement dimensions, not a complete parcel specification. Do not model a Catalog/Measurement FK in Logistics unless a carrier-backed parcel data requirement and cross-domain contract justify it.

The existing VendorOrder status field cannot be assumed to be a Logistics custody state. In particular, paid shipped-order cancellation currently restores stock. Logistics shipment/custody records must not be designed to trigger that behavior implicitly. Store readiness, carrier acceptance, delivery evidence, cancellation and return-to-store remain separate logical facts; no physical model or state machine is approved.


## §128 — V1 Scope Precedence for Inventory and Measurement Boundaries (LOG-527)

No direct Inventory app integration is part of current V1. Older Inventory proof specifications remain historical/future-scope artifacts; Orders coordinates stock eligibility upstream. The separate Inventory architecture project under `معماری/inventory/` is not cancelled by this Logistics scope decision.

The Logistics-owned unit registry and physical-measurement core recorded under LOG-450 is not a FK or runtime dependency on product Catalog/Measurement. Current product Measurement sale units and Catalog package hierarchy do not replace Logistics package observations or immutable shipment snapshots. Any optional source integration requires a separate reviewed contract.


---

## V1 Source-to-Target Boundary Addendum — 2026-11-28

این سند مدل‌های تاریخی را حفظ می‌کند. مدل مفهومی جدید و مرز مالکیت داده در [معماری ماژولار Logistics V1](LOGISTICS_V1_MODULAR_ARCHITECTURE.md) تعریف شده است.

### Source baseline مشاهده‌شده در محصول
- `Order` مالک سفارش مادر است؛ `VendorOrder` بخش مستقل هر فروشگاه و `OrderItem` اقلام آن است.
- `VendorOrder` فعلی Shipment عملیاتی نیست؛ Mission نیز در Orders وجود ندارد.
- `Order` نام/شماره تماس/آدرس و مختصات یک مقصد را نگه می‌دارد، اما Recipient مستقل از Orderer و Payer مستقل مدل نشده‌اند.
- `VendorOrder` زمان آماده‌سازی تخمینی را snapshot نمی‌کند؛ `deliver_at_opening` فقط boolean است.
- stock در `stores.Product.stock` نگهداری می‌شود؛ اپ Inventory مستقل در baseline بررسی‌شده وجود ندارد.

### نگاشت مالکیت برای V1
- Order، VendorOrder و OrderItem: مالک Orders باقی می‌مانند.
- Shipment، Mission، Offer، Assignment و DeliveryProof: در Logistics جدید تعریف می‌شوند و با typed external IDs به Orders متصل می‌شوند.
- Product stock/reservation/return disposition: تا زمان ایجاد و تصویب دامنه مستقل Inventory، مالک فعلی Stores/Product؛ Logistics مستقیماً stock را تغییر نمی‌دهد.
- custody عملیاتی پیک و اثبات انتقال فیزیکی: Logistics؛ تصمیم قابل‌فروش‌شدن کالای برگشتی: مالک موجودی.

### منع انتقال ناخواسته مدل قدیمی
هیچ جدول/موجودیت قدیمی صرفاً به دلیل تشابه نام (به‌ویژه `VendorOrder` با Shipment) به مدل جدید کپی نمی‌شود. قبل از Migration باید cardinality و lifecycle جدید با قراردادهای اپ مالک تطبیق داده شوند.


---

## V1 Identity and Cross-Service Ownership Addendum (2026-11-28)

گزارش منبع: [ممیزی Accounts/Notifications/Support](LOGISTICS_V1_ACCOUNTS_NOTIFICATIONS_SUPPORT_AUDIT.md).

- `accounts.User`: هویت پایه و شناسه حساب؛ شماره موبایل فعلی به‌تنهایی verified تلقی نمی‌شود.
- `accounts.UserAddress`: دفترچه آدرس کاربر؛ منبع snapshot Recipient در هر سفارش نیست.
- `logistics.couriers`: مالک CourierProfile، مدارک، وسیله/صلاحیت و وضعیت عملیاتی؛ فقط typed user ID از Accounts.
- Recipient snapshot و مجوز مشاهده سفارش/مرسوله: در قرارداد Orders/Logistics؛ OTP باید مهمان را بدون الزام به ساخت حساب کامل احراز کند.
- OTP challenge/verification: متعلق به Identity/Accounts یا سرویس هویت مشترک منتخب؛ Logistics فقط نتیجه تأیید و subject محدودشده را مصرف می‌کند.
- اعلان: رویداد معنایی متعلق به Logistics؛ کانال، provider، delivery status و retry متعلق به Notification service.
- تیکت: مالکیت در Support service؛ Logistics فقط context references را نگه می‌دارد.

در baseline فعلی Notifications و Support app وجود ندارند؛ این بند target ownership است، نه ادعای وجود مدل‌های اجرایی.


---

## V1 Geo and Tracking Ownership Addendum (2026-11-28)

گزارش source: [ممیزی Geo/Routing](LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md).

- مختصات مرجع فروشگاه و آدرس در مدل‌های مالک خود باقی می‌مانند؛ Geo utilities مالک محاسبه/اعتبارسنجی مشترک است.
- Courier live position، timestamp، accuracy، mission scope و تاریخچه لازم برای audit در Logistics Tracking تعریف می‌شوند؛ از آدرس مشتری یا موقعیت فروشگاه برای جعل موقعیت پیک استفاده نمی‌شود.
- Route estimate باید source، road distance، duration و زمان محاسبه را مشخص کند؛ Haversine فقط straight-line distance است.
- موقعیت پیک آخرین مقدار دریافت‌شده است، نه الزاماً live؛ last_received_at و stale/disconnected state باید مدل شوند.
- هیچ GPS sample یا CourierPosition در source baseline موجود نیست؛ این موارد target design هستند، نه موجودیت‌های فعلی.


## §166 — Courier Operational Earnings and External Payout Boundary (2026-11-28)

گزارش source: [ممیزی اتصال مالی Logistics V1](LOGISTICS_V1_ACCOUNTING_INTEGRATION_SOURCE_AUDIT.md).

- Logistics مالک earning facts و دفتر عملیاتی append-only پیک است؛ محاسبه باید به مأموریت/مرسوله و نسخه قواعد مصوب قابل ردیابی باشد.
- هر اصلاح earning باید رکورد اصلاحی جدید ایجاد کند؛ تاریخچه قبلی overwrite یا حذف نشود.
- Withdrawal request و وضعیت عملیاتی آن از payout instruction و اثبات پرداخت واقعی جدا هستند.
- پرداخت واقعی، تأیید بانکی، دفترکل، سند حسابداری، مالیات و settlement نهایی متعلق به دامنه مالی/پرداخت صاحب آن است.
- Delivery fee مشتری، درآمد پیک، commission پلتفرم، subsidy، carrier cost و فروش کالا مفاهیم مالی جدا هستند و نباید در یک balance مبهم ادغام شوند.
- Accounting مستقل فروشگاه‌ها و عمده‌فروشان در مدل Logistics وارد نمی‌شود.

Source baseline هیچ earning/wallet/payout model یا adapter مالی اجرایی ندارد. این بند مرز مالکیت را ثبت می‌کند، نه مدل ORM یا schema نهایی؛ هیچ Migration یا API با آن مجاز نشده است.

## §167 — Courier Finance Internal Ledger Boundary (2026-11-28)

Courier Finance زیرسیستم داخلی Logistics است و مالک داده‌های عملیاتی مالی پیک خواهد بود:

- earning entries مبتنی بر mission/shipment completion و نسخه قواعد محاسبه؛
- bonus، adjustment، deduction و reversal با منبع و علت قابل ممیزی؛
- ledger append-only و balance projection قابل بازسازی؛
- تفکیک earned/accrued، eligible، held، available-to-withdraw، requested، paid و reversed؛
- withdrawal requests و payout records مستقل اما مرتبط با شناسه‌های یکتا؛
- payment reference و acknowledgement از payment rail.

این مفاهیم هنوز نام‌های دامنه‌ای پیشنهادی‌اند و enum/state machine یا ORM نهایی نیستند. Accounting فروشگاه‌ها/عمده‌فروشان هیچ FK، event یا integration dependency با Courier Finance ندارد. Payment rail صرفاً اجرای انتقال وجه است و مالک دفتر عملیاتی پیک نمی‌شود.

## §168 — Courier Finance Conceptual Data Invariants (2026-11-28)

مرجع مفهومی: [LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md](LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md).

- هر earning به Courier و mission/shipment و rule revision مشخص متصل و با business idempotency محافظت شود.
- Ledger entryها append-only باشند؛ adjustment/reversal رکورد مستقل با reference به رکورد اصلی است.
- balanceها projection قابل بازسازی از ledger هستند، نه مرجع حقیقت مستقل.
- withdrawal request مبلغ را به‌صورت اتمیک reserve می‌کند؛ reject/cancel با entry جبرانی آزادسازی انجام می‌دهد.
- payout record تلاش انتقال وجه را ثبت می‌کند؛ فقط تأیید معتبر و reconciliation اجازه paid شدن می‌دهد.
- timeout/unknown مانع retry کور و پرداخت تکراری است.
- هیچ FK یا cross-app dependency به Accounting فروشگاه‌ها وجود ندارد.

این‌ها invariantهای مفهومی‌اند، نه مدل ORM یا migration نهایی.

## §170 — Courier Earning Eligibility Invariants (2026-11-28)

مرجع: [LOGISTICS_V1_COURIER_EARNING_POLICY.md](LOGISTICS_V1_COURIER_EARNING_POLICY.md).

1. earning اصلی بر مبنای Shipment با proof معتبر تحویل ایجاد می‌شود؛ نه Mission acceptance یا pickup.
2. earning اصلی برای هر Shipment و earning type/rule revision یکتا است؛ replay رویداد نباید duplicate ایجاد کند.
3. تحویل جزئی در Batch به ازای Shipmentهای موفق مستقل محاسبه می‌شود.
4. attribution بر پایه custody history و proof است؛ handoff چندپیکی بدون allocation rule مصوب، earning split ایجاد نمی‌کند.
5. failed delivery، cancellation و return به‌طور پیش‌فرض earning اصلی ندارند؛ attempt/return compensation فقط با policy مستقل.
6. earning ابتدا pending و سپس eligible/available می‌شود؛ hold/dispute فقط بخش مورد اختلاف را محدود می‌کند.
7. deduction نیازمند reason، evidence، authorized actor و audit reference است.
8. نرخ‌ها، waiting window، allocation و withdrawal threshold هنوز policy decisions باز هستند.

این‌ها invariants مفهومی‌اند؛ مدل ORM/constraint/Migration هنوز طراحی نشده است.


## §171 — Courier Earning Calculation Snapshot Requirements (2026-11-28)

مرجع: [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md).

هر earning calculation باید اجزای مستقل و snapshot قابل بازسازی داشته باشد:
- policy revision و qualifying event؛
- component code، amount، currency و precision؛
- ورودی‌ها و unitها؛
- route provider/version/reference، route distance و timestamp برای distance component؛
- source/provenance، fallback mode و approval reference؛
- محاسبه قطعی برای input/revision یکسان.

Base per Shipment، route-distance، operational adjustment و incentive line itemهای جدا هستند. Haversine road distance نیست؛ نبود route معتبر نباید distance حدسی تولید کند. Travel-time multiplier در V1 استفاده نمی‌شود. Zone/waiting/bonus و rounding تا تصویب policy باز هستند.

این الزامات مفهومی‌اند؛ schema، decimal precision، constraints و migrations هنوز طراحی نشده‌اند.


## §172 — Courier Ledger Semantic Data Invariants (2026-11-28)

مرجع: [طراحی دفتر مالی پیک V1](LOGISTICS_V1_COURIER_LEDGER_DESIGN.md).

1. حساب عملیاتی با هویت Courier + currency scope می‌شود؛ currency پس از اولین posting تغییر نمی‌کند و تبدیل ارز ضمنی ممنوع است.
2. journal append-only منبع حقیقت است؛ projection مانده از journal بازسازی می‌شود و هرگز مستقل از آن authoritative نیست.
3. هر posting مبلغ مثبت، currency صریح، source/destination bucket، operation identity، idempotency key و provenance دارد.
4. bucketهای PENDING، AVAILABLE، HELD، RESERVED، PAID، DEDUCTED و VOID از هم مستقل‌اند؛ فقط AVAILABLE قابل درخواست برداشت است.
5. hold، release، reserve و payout settlement movementهای bucket هستند و نباید با تغییر status بدون posting مالی انجام شوند.
6. withdrawal باید در transaction اتمیک AVAILABLE را به RESERVED منتقل کند؛ replay همان درخواست رزرو دوم نمی‌سازد.
7. payout UNKNOWN/TIMEOUT در RESERVED باقی می‌ماند؛ فقط failure قطعی release و settlement معتبر انتقال به PAID ایجاد می‌کند.
8. partial payout فقط مبلغ تأییدشده را settle می‌کند و باقی‌مانده reserved می‌ماند.
9. deduction فقط از AVAILABLE، با reason/evidence/authorization و بدون negative balance مجاز است.
10. reversal پس از reserve یا paid به recovery/exception policy نیاز دارد؛ debt یا offset خودکار تصویب نشده است.
11. هیچ FK، event یا integration dependency به Accounting فروشگاه‌ها/عمده‌فروشان وجود ندارد.

این موارد semantic invariants هستند؛ schema، numeric precision، constraint، ORM و Migration هنوز تصویب نشده‌اند.

## §173 — Courier Withdrawal/Payout Lifecycle Invariants (2026-11-28)

مرجع: [LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md).

1. Withdrawal پذیرفته‌شده و posting رزرو آن یک عملیات اتمیک‌اند؛ درخواست پذیرفته‌شده بدون reservation وجود ندارد.
2. Withdrawal، reservation و هر Payout Attempt هویت مستقل و linkage قابل audit دارند.
3. برای مبلغ unresolved حداکثر یک attempt انتقالی باز وجود دارد؛ UNKNOWN/TIMEOUT رزرو را حفظ می‌کند و retry انتقال ممنوع است.
4. فقط failure/cancellation قطعی اجازه release و فقط settlement evidence معتبر اجازه انتقال به PAID می‌دهد.
5. partial settlement در سطح مبلغ است و برای هر Withdrawal برقرار است: requested = settled + reserved + released.
6. provider adapter مالک eligibility یا balance نیست؛ Support اجازه تغییر ledger ندارد.
7. manual adjustment/release/reconciliation override نیازمند actor، evidence، reason و maker/checker مستقل است.
8. provider event تکراری idempotent و payload متناقض quarantine/conflict می‌شود.

این‌ها semantic invariants هستند؛ schema، constraint، ORM، Migration و concurrency proof هنوز تصویب/اجرا نشده‌اند.


## §173 — Withdrawal / Payout Lifecycle Semantic Invariants (2026-11-28)

مرجع: [Courier Withdrawal & Payout Control V1](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_CONTROL.md).

- WithdrawalRequest، Reservation و PayoutAttempt هویت و lifecycle جدا دارند.
- هر Withdrawal پذیرفته‌شده به یک Courier + currency account و reservation lineage مشخص متصل است.
- مبلغ رزروشده فقط با posting قابل audit به PAID یا AVAILABLE منتقل می‌شود؛ status update به‌تنهایی اثر مالی ندارد.
- UNKNOWN در payout به معنی نه paid و نه failed است؛ مبلغ RESERVED باقی می‌ماند.
- partial settlement فقط برای مبلغی که provider acknowledgement/reconciliation آن معتبر است مجاز است؛ باقیمانده RESERVED می‌ماند.
- مجموع settlement از reservation و مبلغ Withdrawal تجاوز نمی‌کند؛ duplicate/out-of-order provider events idempotent و قابل تشخیص‌اند.
- authority، reason، evidence، actor و audit provenance برای عملیات حساس لازم‌اند.

این موارد semantic invariants هستند؛ state enum، schema، key/constraint، API و Migration هنوز freeze نشده‌اند.


## §174 — Courier Finance Transaction Proof Requirements (2026-11-28)

مرجع: [LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md](LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md).

- invariants مبلغ Withdrawal: paid + released + remaining reserved برابر reserve اولیه؛ هیچ جزء از مبلغ اصلی تجاوز نمی‌کند.
- operation identity، provider event identity و payload conflict باید مستقل و قابل audit باشند.
- durable dispatch intent باید با reservation در مرز اتمیک محلی ثبت شود؛ ارسال شبکه پس از commit انجام شود.
- UNKNOWN پس از احتمال submit، مبلغ را RESERVED نگه می‌دارد؛ provider فاقد idempotency، retry خودکار امن ندارد.
- 20 سناریوی CF-01 تا CF-20 معیار آزمون آینده هستند؛ هیچ‌یک در این مرحله اجرا نشده‌اند.

این موارد test requirements هستند؛ مدل فیزیکی، unique constraint، outbox implementation، locking و Migration هنوز freeze نشده‌اند.


## §175 — Courier Finance Semantic Crosswalk (Session 02.56)

مرجع: [LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md](LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md).

مدل مفهومی باید این تمایزها را حفظ کند: Shipment-level pinned policy revision؛ Assignment/courier/custody/proof lineage؛ earning snapshot و idempotency identity؛ PENDING eligibility gate؛ hold case؛ AVAILABLE/HELD/RESERVED/PAID journal movements؛ Withdrawal و PayoutAttempt مستقل. Pre-release hold در PENDING باقی می‌ماند و EARNING_RELEASE را مسدود می‌کند؛ post-release hold با posting به HELD منتقل می‌شود. این یادداشت schema یا field/constraint را freeze نمی‌کند.
## §176 — Assignment–Custody–Earning Conformance Findings (Session 02.57)

The conformance audit is recorded in [LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md).

The logical requirements are retained, but physical representation is deliberately not selected. Mission acceptance is currently described at Mission level; Finance policy pinning requires the first valid accepted Assignment for each Shipment. The documents do not yet establish how the latter is derived for a multi-Shipment Mission. Courier-to-Courier handoff and proof that the final delivering Courier held custody at delivery time are also unresolved.

No Assignment/Custody cardinality, column, key, FK, index, constraint, Django model, or Migration is approved by this review. Physical Design remains gated.
## §177 — Assignment / Custody Semantic Boundaries (Session 02.58)

The semantic contract is documented in [LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md).

Logical requirements only:
- Mission has a frozen Shipment manifest at accepted Assignment time.
- One Assignment represents one Courier accepting one Mission; each Shipment in the manifest independently resolves that Assignment attribution for earning-policy pinning.
- Sequential reassignment and partial Batch reassignment preserve prior manifest and Assignment history.
- Assignment does not equal physical Custody. Courier-to-Courier Custody transfer requires two-party, Shipment-scoped release/receipt proof.
- Delivery Proof must agree with the recognized Custody holder at proof time.

This section deliberately does not select physical cardinalities, tables, columns, keys, FKs, indexes, constraints, Django models or Migration. Physical Design Freeze remains NOT APPROVED.

## §178 — V1 Cross-App Logical Data Invariants (Sessions 02.60–02.63)

Canonical logical contracts:
- [Orders / Shipment](LOGISTICS_V1_ORDERS_SHIPMENT_CONTRACT.md)
- [Pickup / Cancellation / Custody](LOGISTICS_V1_PICKUP_CANCELLATION_CUSTODY_CONTRACT.md)
- [Return / Stock Disposition](LOGISTICS_V1_RETURN_STOCK_DISPOSITION_CONTRACT.md)
- [Recipient / OTP / Notifications](LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md)

Data-model implications (logical only):
1. VendorOrder is the source fulfillment identity; Shipment identity is independent of parent Order, Mission and Assignment.
2. One fulfillment instance of an eligible VendorOrder resolves to one canonical Shipment; replay is idempotent and conflicting immutable snapshots are quarantined.
3. Order-time preparation, recipient and destination commitments are snapshots; mutable Store settings or user address-book changes do not rewrite them.
4. Readiness, Assignment acceptance, Store handover, Courier receipt, Courier-to-Courier handoff, final Delivery Proof, Store return receipt and stock disposition are distinct facts.
5. Custody history is per Shipment and append-only; one recognized current holder only.
6. Cancellation intent, physical return and stock disposition are separate owner facts.
7. Stores/Product owns current source-baseline stock. Logistics records return transport/receipt evidence but no stock balance or sellable status.
8. Recipient challenge identity/purpose/Shipment scope and consume/revoke outcome must be auditable; OTP secret is never stored or logged in plaintext.
9. Notification request and provider delivery receipt are separate facts; unknown provider outcome remains unknown.

No table, field, FK, index, constraint, event payload, ORM model or migration is selected by this addendum. These invariants must be translated into a physical proposal only after owner confirmation and proof.


## Session 02.65 — Additional Semantic Invariants (No Physical Design)

1. Preparation commitment is immutable at VendorOrder scope and records its Stores configuration provenance conceptually.
2. A canonical Shipment belongs to one explicitly authorized fulfillment generation; same-generation replay cannot create another Shipment.
3. Re-fulfillment requires explicit Orders authorization; cancellation, return, timeout or retry is insufficient.
4. Store handover authority is Store-scoped and action-specific; Logistics must preserve an auditable authority reference.
5. Physical Store receipt, inspection, stock disposition and stock mutation remain separate; partial return is not approved.
6. Identity/OTP and required Notification readiness are P0 gates, but provider/schema choices remain open.

These are semantic invariants only. No table, field, FK, index, constraint, ORM model or Migration is selected.

## Session 02.66 — Data Model Authorization Status

No physical data model is authorized. The logical contracts remain subject to owner/source conformance and operational proof. Do not infer fields for fulfillment generation, Store authority snapshots, OTP, notifications or return disposition from semantic documents. Contract Freeze and Physical Design Freeze remain NOT APPROVED; OP-01..OP-34 NOT EXECUTED.

## Session 02.93 — Facility Relationship and Lifecycle Invariants

Normative logical supplement: [Session 02.93 — Facility Relationships & Lifecycle Semantics](LOGISTICS_V1_SESSION_02_93_FACILITY_RELATIONSHIPS_AND_LIFECYCLE_SEMANTICS.md).

1. Facility identity is independent of ownership, operator, tenant, physical place/location and CurrentCustody.
2. FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment are distinct relationship kinds. Their scope, temporal validity, authority and overlap rules are relationship-specific.
3. No universal single-owner, single-operator or single-tenant cardinality is approved. Co-ownership, scoped operators, shared/partial tenancy and exclusive scopes require source-backed policy.
4. Relationship assertions preserve subject, Facility, scope, issuer/authority, evidence, effective-time claim, recorded-time fact, revision and supersession lineage. Corrections are attributable and do not erase history.
5. A relationship does not grant a universal permission. Actor identity, delegation, revocation and action-specific capability remain separate authorization checks.
6. CurrentCustody is a CustodyUnit-scoped recognized holder derived from custody lineage. Physical presence/location observation is not a custody transfer.
7. Facility identity continuity, operational availability and relationship lifecycles are independent. Suspension, closure or retirement does not cascade-delete history or automatically terminate unrelated relationships.
8. Retirement requires an explicit drain/disposition process for in-flight work, CustodyUnits, Causes, Holds and retained evidence; exact criteria and authority remain OPEN.
9. Reopening, relocation, split and merge require explicit continuity/successor decisions. Historical Facility, relationship, custody, Cause and Hold references are preserved.
10. Facility-to-physical-site cardinality, relationship exclusivity, temporal interval convention, source precedence and legal effect remain OPEN.
11. FAC-REL-01..18 define future proof oracles and are NOT RUN.

No table, field, key, FK, index, constraint, ORM model, Migration, DDL or physical cardinality is selected. LOG-557 remains OPEN; H-A remains one active FacilityHold per CustodyUnit; SCR-G06/SCR-G07 and Physical Design Freeze remain OPEN.


## Session 02.94 — Facility Relationship Source and Authority Invariants

- A source assertion, source revision, delivery attempt, local intake operation, canonical Facility/party identity, Logistics relationship lineage, evidence revision and issuer/delegation authority are distinct identities.
- Relationship facts are accepted only after separate evaluation of source authenticity, issuer authority, relationship-kind authority, exact subject/scope binding, temporal validity and evidence qualification.
- Ownership, operator assignment and tenant/use rights are not interchangeable and never imply CurrentCustody, stock ownership, universal operational permission, Cause resolution or FacilityHold release.
- Effective time, source-recorded time and Logistics-observed time are distinct; late correction cannot rewrite what was known at a prior decision time.
- Correction, withdrawal, suspension, termination and supersession preserve attributable prior revisions and do not silently mutate other domain lifecycles.
- Same source assertion/revision replay converges; same-revision conflicting payloads quarantine; cross-source claims remain separate until authorized adjudication.
- Missing/ambiguous Facility or party mapping, scope, authority, evidence or current source status cannot expand permission; affected operational authorization fails closed.
- FAC-SRC-01..26 are logical proof specifications only. No physical identity, state representation, schema, ORM, API, FK, index, constraint or Migration is selected.


## Session 02.95 — Authorization and Relationship Consumption Invariants

- Source assertion, recognized relationship, authorization decision and domain operation outcome are separate records/facts.
- A recognized relationship is not a bearer permission; every protected action is evaluated for exact actor, action, resource, Facility, scope, time, relationship revision, evidence/issuer qualification, operational state and policy version.
- Ownership, tenancy and operator assignment never substitute for each other or for action-specific Logistics capability.
- Authorization snapshots bind the exact revisions/policy known at decision time and remain immutable; they are audit records, not reusable grants.
- Revocation/expiry/staleness blocks or escalates affected future actions according to approved policy; it does not erase prior accepted operations or silently change CurrentCustody.
- If a courier physically holds a CustodyUnit when authority is lost, known custody remains recorded until an independently proven handoff; no fictional custody disappearance or automatic transfer.
- Offline evidence preparation is distinct from authorization and state transition. Queued client actions are not completed operations; server reconciliation is required.
- Authorization and command execution must use a coherent revision set; TOCTOU races, replay, timeout and duplicate delivery require deterministic proof.
- FAC-AUTH-01..28 are logical proof specifications only and NOT RUN. No physical state, schema, ORM, API, cache or transaction mechanism is selected.


## Session 02.96 — Mission / Assignment Execution Invariants

Normative logical supplement: [Session 02.96 — Mission / Assignment Execution and Command Contracts](LOGISTICS_V1_SESSION_02_96_MISSION_ASSIGNMENT_EXECUTION_AND_COMMAND_CONTRACTS.md).

1. Mission, offered manifest revision, offer, Assignment, Shipment, Stop, Shipment work item, Attempt, command operation, evidence revision and Custody transition have distinct identities.
2. Assignment acceptance is whole-manifest against one exact offered revision; accepted manifest history is immutable. A new execution commitment requires an authorized subsequent workflow.
3. Stops may group multiple Shipment work items at one Facility, but readiness, Pickup attempt, three-fact handover, Custody, Delivery, Return and earning are Shipment-scoped.
4. Stop-level and Mission-level progress are coordination aggregates; neither can override an unresolved Shipment work item or synthesize a Shipment transition.
5. Attempt identity is distinct from command retry identity. Network retry preserves the original operation/attempt; a genuinely new physical attempt requires an explicit transition and lineage to the prior attempt.
6. Same operation identity and same semantic request converge to one outcome/effect. Same identity with conflicting semantic content is quarantined as an integrity conflict.
7. Command authorization, revision checks, preconditions and the protected state transition must share a coherent authoritative decision context. ACCEPTED is not COMPLETED; timeout after possible acceptance is UNKNOWN until reconciled.
8. Reassignment is sequential and Shipment-scoped. It cannot erase the prior Assignment, mutate the accepted manifest or transfer CurrentCustody. Unknown Pickup blocks an unpicked assumption.
9. Pickup Custody changes only after matching arrival, authorized Store handover and Courier receipt facts for the same Shipment/attempt.
10. Delivery requires proof by the recognized CurrentCustody holder and valid Shipment-scoped recipient/representative evidence. Each Shipment in a Batch is evaluated independently.
11. Cancellation racing Pickup remains RECONCILIATION_REQUIRED until authoritative resolution; no stock release occurs while Pickup outcome is unknown. Stores/Product remains stock authority.
12. Return is whole-Shipment in V1; partial physical receipt is discrepancy/review. Store receipt, inspection, disposition and stock mutation remain separate.
13. MAC-01..40 are proof specifications only and NOT RUN; OP-01..34 remain NOT EXECUTED.

No table, field, enum, key, FK, index, constraint, idempotency storage, ORM, schema, Migration or transaction mechanism is selected. Contract Freeze and Physical Design Freeze remain NOT APPROVED.


## Session 02.97 — Cross-App Evidence and Acknowledgement Invariants

Normative supplement: [Session 02.97 — P0 Cross-App Contract Reconciliation and Evidence Gates](LOGISTICS_V1_SESSION_02_97_P0_CROSS_APP_CONTRACT_RECONCILIATION_AND_EVIDENCE_GATES.md).

1. Source evidence, accountable owner disposition and runtime proof are independent evidence classes; none substitutes for another.
2. Policy CLOSED_WITH_GUARD does not mean source-conformant, runtime-proven, clause CLOSED or implementation-ready.
3. Every side-effecting cross-domain command must be reconcilable by its original stable operation identity and bind canonical business identity, source revision, causal references, owner result identity/revision, authoritative outcome and correction lineage.
4. ACCEPTED is distinct from COMPLETED. PENDING/UNKNOWN cannot be treated as success, rejection, permission to retry with a new identity or permission to apply compensation.
5. P0-01/02/03/06 remain source/runtime OPEN; P0-03 has a known source CHANGE_REQUIRED finding. P0-04/05 remain externally blocked by unidentified Identity/OTP and Notification owners/providers.
6. PG-X01..X08 and EXT-X01..X03 are future proof specifications only; NOT RUN. OP-01..34 remain NOT EXECUTED.

No schema, identifier format, API, payload, idempotency store, transport, lock, isolation level, ORM, constraint or Migration is selected. All freeze/implementation gates remain unchanged.


## §179 — H4-EXECUTE Gate Dependencies and Logical/Physical Separation (Session 03.01)

This section adds no entity, attribute, identifier, relationship, key or schema decision.

1. Ownership remains as in §§177–178 and LOG-567: Orders owns commercial order/generation/cancellation facts; Stores/Product owns readiness/receiving/inspection/stock effects; Accounts/Identity owns identity facts; Notification owns provider delivery; Carrier owns booking status; Logistics owns its Shipment/Mission/Assignment/Custody/return coordination facts.
2. A Logistics acknowledgement cannot replace an authoritative owner result. Cross-domain side effects require stable operation identity, source revision, authoritative outcome, owner result reference and same-operation reconciliation.
3. H-A remains logical only: at most one active FacilityHold aggregate per CustodyUnit. Physical uniqueness/concurrency enforcement is not selected.
4. Facility, FacilityHold and Cause identities remain distinct. Facility-to-Hold scope/cardinality, physical keys, uniqueness, FK direction and lifecycle enforcement remain open under PD-13/SCR-G06.
5. Cause scope transition and Hold release remain distinct. LOG-557 owner disposition is open; movement/receipt alone does not silently change Cause scope or release a Hold.
6. Audit/security/retention, actor/delegation and tenant isolation remain cross-cutting prerequisites under SCR-G07/PD-16/17.
7. No quantity precision, scale, range, carrier divisor or freight rounding rule is inferred; PD-07/08/12 remain evidence-gated.
8. The historical tuple pair `(facility_id,id)` / `(id,facility_id)` was not evidenced as an actual source conflict (Session 02.84 / LOG-554). The open question is selection/proof of physical identity strategy, not repair of a confirmed source defect.

No physical persistence representation is selected. H4-EXECUTE remains NO-GO.


## Session 03.10 — Facility Identity / CustodyUnit / FacilityHold Canonical Consistency

Normative logical supplement: [Session 03.10 — Facility Identity / CustodyUnit / FacilityHold Canonical Consistency](LOGISTICS_V1_SESSION_03_10_FACILITY_IDENTITY_CUSTODYUNIT_HOLD_CANONICAL_CONSISTENCY.md).

1. Facility is a Logistics-recognized operational identity, distinct from physical premises/site, address, Store, owner, operator, tenant, external location references and CurrentCustody.
2. The leading logical candidate remains a globally stable opaque Logistics Facility identity, not a frozen/selected physical PK. Address/name/location/party/external-reference changes alone do not create a new identity; split/merge/retirement requires explicit governed continuity/successor handling.
3. FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment are distinct scoped temporal relationships. Historical multiplicity is allowed; active overlap is relationship/scope/time-specific and remains policy-gated. No universal exactly-one cardinality is inferred.
4. CurrentCustody is CustodyUnit-scoped. Facility presence, location or relationship does not transfer custody.
5. FacilityHold identity is logically anchored to CustodyUnit; H-A remains at most one active aggregate per CustodyUnit. Sequential historical Hold lifecycles are distinct.
6. Facility-to-Hold association/location/scope and movement behavior remain OPEN. Facility is not a required Hold identity component; no automatic Hold follow/expiry/transfer is inferred.
7. Cause identity and disposition lineage remain distinct from Hold identity; replay, distinct assertions and cross-lifecycle carry-forward follow LOG-554.

No table, field, PK, FK, index, constraint, ORM, Migration, physical cardinality or persistence representation is selected. LOG-557, SCR-G06/SCR-G07 and H4-EXECUTE remain OPEN/BLOCKED.

## Session 03.11 — Facility References in Mission / Assignment / Stop

Normative logical supplement: [Session 03.11 — Facility References in Mission / Assignment / Stop Execution Lifecycle Consistency](LOGISTICS_V1_SESSION_03_11_FACILITY_MISSION_ASSIGNMENT_STOP_CONSISTENCY.md).

1. A Stop's Facility reference identifies the recognized operational Facility boundary for coordination; it is not an owner of Facility identity and does not establish authorization, availability, physical presence, Shipment location or Custody.
2. Facility identity is not derived from Store, parties, address, coordinates, physical-site equality or external location ID. Multiple logical Facilities may exist at one site; address equality does not merge them.
3. Grouped Shipment work items must reference the same recognized Facility identity and compatible operation/scope. Each Shipment retains independent readiness, Assignment, Attempt, Pickup assertions, Custody lineage and outcome.
4. Facility availability, relationship recognition, action-specific authorization and Stop progression are independent facts. Availability or relationship changes do not themselves advance, complete, cancel or reassign a Stop/Shipment.
5. Each protected command re-evaluates the exact actor/action/Facility/scope and relevant source/relationship revisions, temporal validity, evidence, Assignment/Shipment/Attempt state and policy. A relationship is not a bearer permission.
6. Facility relocation, split, merge, retirement or successor mapping cannot silently rewrite accepted Mission/Stop references or Attempts. Affected work requires governed continuity and an authorized plan/command revision; prior references and evidence remain preserved.
7. Facility mapping, GPS/geofence/arrival, readiness, handover, Courier receipt, Custody transfer, recipient proof and delivery outcome remain non-substitutable facts. Stop/Mission completion is derived only from defined Shipment work-item criteria.
8. Existing FAC-REL-01..18, FAC-SRC-01..26, FAC-AUTH-01..28, PIC-01..10, MAC-01..40, OP-01..34 and PG-X04 are the only proof anchors referenced by this review; all retain their existing NOT RUN / NOT EXECUTED status.

No entity, field, key, FK, index, constraint, schema, ORM, Migration, route algorithm or transaction mechanism is selected. LOG-557/SCR-G06/SCR-G07 and all freeze/implementation gates remain OPEN/BLOCKED.

## Session 03.12 — Facility Authority Revocation with Active Assignment / Custody

Normative logical supplement: [Session 03.12 — Facility Authority Revocation with Active Assignment / Custody Consistency](LOGISTICS_V1_SESSION_03_12_FACILITY_AUTHORITY_REVOCATION_ACTIVE_ASSIGNMENT_CUSTODY_CONSISTENCY.md).

1. Facility relationship/source revision, action-specific authorization, Mission/Assignment responsibility and CurrentCustody remain distinct facts and lifecycles.
2. A qualified revocation/expiry/stale/contested relationship affects only future commands dependent on its exact Facility/relationship/scope/time. Every protected command is evaluated independently; no unrelated permission is inferred.
3. Mission offer/accepted Assignment grants neither Facility nor Store-side authority and does not transfer Custody. Facility relationship recognition grants neither Courier Assignment nor Custody.
4. A command authoritatively accepted at its decision point retains its attributable history. A potentially accepted command with lost acknowledgement remains UNKNOWN and is reconciled by its original stable operation identity.
5. Before proven Pickup, reassignment requires explicit prior Assignment closure/reconciliation. Partial/UNKNOWN Pickup blocks NO_HANDOVER and unsafe reassignment under OP-06..09/25..26/34.
6. After proven Pickup, authority revocation, Assignment closure, new Mission acceptance or Facility lifecycle change does not change the recognized Custody holder. The prior holder remains holder until a valid Shipment-scoped delivery, two-sided Courier handoff or independently authorized/proven return/disposition completes.
7. A new Assignment is not physical receipt. If a releasing Courier cannot confirm, the existing exceptional-handoff review boundary applies; no automatic takeover or emergency exception is selected.
8. Offline/delayed commands are not authorized by capture or stale snapshots. Current qualified source revisions, actor/session provenance, original operation identity, Assignment/Attempt revision and evidence lineage remain necessary; UNKNOWN is not permission to retry under a new identity.
9. Affected Stop work may be blocked/reconciled while unaffected scopes are independently evaluated. No automatic Mission-wide cancellation, Stop advancement, custody transfer, earning reassignment or stock effect is inferred.
10. Existing FAC-SRC-01..26, FAC-AUTH-01..28, MAC-01..40 and OP-01..34 are reused; all remain NOT RUN / NOT EXECUTED.

No entity, field, key, FK, index, constraint, schema, ORM, Migration, permission matrix, grace period, emergency process or transaction mechanism is selected. LOG-557/SCR-G06/SCR-G07 and all freeze/implementation gates remain OPEN/BLOCKED.


## Session 03.13 — Facility / Cause / Hold / Exception-Recovery Consistency

Normative logical supplement: [Session 03.13](LOGISTICS_V1_SESSION_03_13_FACILITY_CAUSE_HOLD_EXCEPTION_RECOVERY_CONSISTENCY.md).

1. Cause remains bound to exact CustodyUnit and immutable assertion/decision lineage. Facility scope is contextual and policy-qualified; it is not a substitute for CustodyUnit identity.
2. Assertion-time Facility, current Facility context and proposed destination Facility remain distinct facts. No address/location/party/external-reference change silently rebinds Cause.
3. FacilityHold remains logically anchored to CustodyUnit; H-A remains at most one active Hold per CustodyUnit. Facility is not introduced as a Hold identity component.
4. Cause resolution/scope disposition does not automatically release the aggregate Hold. Eligibility and confirmed release remain separate.
5. Exception/recovery records preserve references to the original Cause/Hold/CustodyUnit/Facility and operation lineage; a case status is not a domain transition or authorization grant.
6. No new entity, field, key, FK, index, constraint, schema, ORM or Migration is selected. LOG-557/SCR-G06/SCR-G07 remain OPEN.


## Session 03.14 — Return / Receiving / Facility Retirement Consistency

Normative supplement: [Session 03.14](LOGISTICS_V1_SESSION_03_14_RETURN_RECEIVING_FACILITY_RETIREMENT_CONSISTENCY.md).

1. Return instruction, return authorization, transport, arrival, Store receipt, inspection, stock disposition/acknowledgement and commercial refund remain distinct facts with existing domain ownership.
2. Facility retirement/closure is not a Shipment, Mission, Assignment, Custody, Cause, Hold or return transition. Historical Facility references in accepted Mission/Stop/Attempt lineage are preserved.
3. Successor Facility mapping does not prove physical movement, receipt or safe reassignment.
4. Whole-Shipment return remains the conservative V1 baseline; partial receipt is discrepancy/review, not an implicit partial return or stock mutation.
5. No retirement/drain entity, field, key, FK, index, constraint, schema, ORM or Migration is selected.


## Session 03.15 — Facility Retirement / Command / Audit / Exception Lineage

Normative supplement: [Session 03.15](LOGISTICS_V1_SESSION_03_15_FACILITY_RETIREMENT_COMMAND_AUDIT_EXCEPTION_LINEAGE.md).

1. Facility retirement request, command acceptance, lifecycle completion and operational drain remain separate semantic facts.
2. Material commands preserve actor/authority basis, stable operation identity, exact target Facility revision/scope, source provenance, outcome and correction lineage as logical obligations; no physical audit entity/field is selected.
3. Audit evidence does not grant authority or independently establish physical truth. Missing audit evidence does not prove absence of a possible side effect.
4. Exception/recovery references original command and affected domain lineage; case state is not a Facility, Mission, Shipment, Custody, Cause or Hold transition.
5. UNKNOWN reconciliation determines only the original operation's outcome. No new key, FK, index, constraint, schema, ORM or Migration is selected.

## Session 03.16 — Cause / Hold / Audit / Recovery / Custody Correction Lineage

Normative supplement: [Session 03.16](LOGISTICS_V1_SESSION_03_16_CAUSE_HOLD_AUDIT_RECOVERY_CUSTODY_CORRECTION.md).

1. Cause assertion, qualification, disposition, scope transition and correction/revocation remain distinct lineage facts. A correction references the exact prior assertion/decision and preserves its original evidence.
2. H-A remains at most one active FacilityHold per CustodyUnit. Cause correction or resolution does not automatically release/reopen the aggregate Hold; release is a separate authorized and revalidated operation.
3. Audit repair/reconstruction is distinguishable from contemporaneous capture and preserves repair provenance and references to original records. It cannot create authority, a Cause disposition, Hold release or physical event.
4. Exception/recovery case status is not a domain transition or capability. UNKNOWN reconciliation remains scoped to the original stable operation identity.
5. Shipment/Custody correction appends attributable lineage and preserves the last recognized CurrentCustody. A compensating action is a distinct authorized operation; no destructive rewrite or inferred handoff/NO_HANDOVER is permitted.
6. No new entity, field, key, FK, index, constraint, schema, ORM or Migration is selected. LOG-487/ASR and LOG-557/SCR-G06/SCR-G07 remain open.

## Session 03.19 — Facility Identity / Database Boundary Review

Normative logical consistency supplement: [Session 03.19](LOGISTICS_V1_SESSION_03_19_FACILITY_IDENTITY_DATABASE_BOUNDARY_REVIEW.md).

- Facility remains a Logistics-recognized operational identity; the globally stable opaque identity is a leading candidate only, not a selected physical PK.
- FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment remain distinct scoped/temporal relationships. No universal active cardinality or exclusivity is approved.
- CurrentCustody and FacilityHold remain CustodyUnit-anchored; H-A is binding logically, but physical uniqueness/concurrency enforcement is NOT RUN.
- Facility-to-site, Facility-to-Hold, Cause scope/movement and relationship overlap remain OPEN.
- The historical `(facility_id,id)` / `(id,facility_id)` pair is not an observed source/schema/catalog conflict; LOG-554 retracted that claim. Neither tuple is selected. The actual blocker is the unselected/unproven physical identity/key/cardinality/FK strategy.
- Cross-app Orders/Stores/Product/Identity/Notification facts retain typed-ID and versioned event/contract boundaries. No direct cross-app FK or migration dependency is approved.
- No physical field, PK/FK, index, constraint, ORM, schema or Migration is selected. SCR-G06/SCR-G07 and all freeze/implementation gates remain open.

## Session 03.25 — Logical Lifecycle and Identity Boundary (No Physical Model)

See [Session 03.25](LOGISTICS_V1_SESSION_03_25_SHIPMENT_MISSION_ASSIGNMENT_LIFECYCLE_MODEL.md).

Logical identity clarification:
- Shipment identity is one authorized VendorOrder fulfillment generation and is distinct from Order, Mission, Assignment, Stop, Attempt, Custody transition and physical HandlingUnit/Package identity.
- One Shipment may require multiple physical handling units; no physical cardinality, relation, key or split behavior is selected.
- Mission/manifest, Assignment, Shipment operational milestones and Custody are orthogonal lifecycles. Derived summary status must not replace their source facts.
- Shipment completion, Mission closure, Assignment closure, Custody transition, Store receipt/inspection, Stores/Product stock disposition and Orders commercial completion are distinct facts.
- Batch/Stop grouping cannot merge sibling Shipment identities or per-Shipment evidence.

This is conceptual model clarification only. No entity/table/field, PK/FK, relation cardinality, index, constraint, ORM, SQL/DDL or Migration is approved.


## 124. LOG-784 — Recipient and final DeliveryProof logical invariants

This is a logical-only supplement; it does not select tables, columns, keys, FKs, indexes, constraints, ORM models or Migrations.

1. **Recipient authority is distinct from account identity.** Orderer, payer, buyer/account holder and Recipient are separate role references. A guest Recipient need not have a full Accounts record; access is still Shipment-scoped and least-privilege.
2. **DelegateGrant is a logical authority fact, not a phone claim.** A delegate must be backed by an attributable grant from an authorized grantor, scoped to the exact Shipment and delivery purpose, with verifiable lifecycle (expiry/revocation/consumption). Exact grant issuer and Orders contract remain OPEN.
3. **DeliveryChallenge is purpose-bound.** Final-delivery challenge is one-time and bound to exact Shipment, FINAL_DELIVERY purpose and authorized Recipient/delegate. Any tracking challenge is a separate purpose and consumption record; neither can satisfy the other.
4. **DeliveryProof is Shipment-scoped and append-only evidence.** It references the authorized Recipient/delegate, independently authenticated physical Courier, recognized Custody holder/lineage at proof time, successful purpose-bound credential verification, handoff time and location. Rejected/expired/replayed attempts must not become successful proof.
5. **Custody and delivery proof are independent but mutually constrained.** Valid code consumption alone does not transfer Custody or prove physical handoff. The Courier authenticated in DeliveryProof must be the recognized CurrentCustody holder for that Shipment at proof time.
6. **V1 delivery mode:** under LOG-599 / Architecture §124, final delivery is performed by the PinMarket-managed Courier operation. Store handover is a Pickup/Custody fact, not a final Store-managed delivery proof. Store-nominated Couriers remain subject to Logistics control.
7. **Commercial status ownership remains Orders.** Logistics records authoritative final proof; Orders consumes the matching Shipment proof before allowing VendorOrder shipped → completed. Logistics does not directly mutate the commercial status.
8. **Mission grouping does not merge recipient evidence.** Every Shipment in a multi-Store Order has independent Recipient authority, challenge consumption, DeliveryProof and completion outcome.

Provider ownership, challenge parameters, delegate grant source, physical cardinality, schema and transaction enforcement remain open. OP-20..OP-24 and OP-35 remain unproven/open.


## 125. LOG-785 — Source qualification constraints on recipient data

No new entity is approved. Existing User.mobile is a login identifier and UserAddress.phone_number is contact data; neither is a verified-phone claim. No current source model establishes OTP challenge lifecycle or delegate authority. The configured console email backend and absence of a Notifications app/provider do not establish a durable Notification delivery entity or receipt contract. Do not infer or add physical fields/tables for verification, challenge, grant, notification or provider receipt until the authoritative owner contracts and physical-design gate are satisfied. LOG-784 logical invariants remain in force; D-ID/D-NOT remain NOT_PREPARED.

## 126. LOG-786 — SMS provider neutrality (no physical schema approval)

No new table, field or persisted provider entity is approved. The logical Notification contract requires an application correlation/idempotency reference, provider message reference where returned, normalized transport state and authenticated event handling. The authoritative DeliveryChallenge/DeliveryProof lifecycle remains owned by PinMarket application domains, not by provider OTP state. Provider delivery metadata must not be treated as Recipient authority or final proof. Provider selection, exact OTP controls, retention and physical representation remain OPEN pending security and physical-design gates.

## 127. LOG-787 — Logical Identity / Challenge / Notification data boundaries (no physical schema)

- An account verified-phone claim is a source-owned Identity fact with provenance/version and verification status; it is not inferred from User.mobile formatting, login, or UserAddress.phone_number.
- The order-time Recipient/contact/destination snapshot remains Orders-owned and immutable for the fulfillment generation. A guest Recipient does not require an Accounts identity row.
- DeliveryChallenge remains a Logistics-owned logical fact scoped to exact Shipment, authorized Recipient/delegate and FINAL_DELIVERY purpose, with one-time consumption semantics. Tracking challenge, if ever required, is a separate purpose and cannot be substituted.
- DeliveryProof remains an append-only Logistics logical fact that binds the challenge result to the authenticated Courier, exact CurrentCustody holder/lineage, authorized Recipient/delegate, handoff time and location.
- Notification submission/receipt metadata belongs to the shared Notification capability, not to the Logistics challenge as a source of truth. Correlation/idempotency identity and provider message reference are transport metadata.
- A Mock Provider stores only ephemeral test-fixture state and is not a production entity or source of business truth.

No tables, columns, PK/FK, indexes, constraints, ORM models, retention fields or migrations are selected. Cross-app references remain typed contract references pending physical design.

## 128. LOG-788 — Logical challenge security properties (no physical schema)

- DeliveryChallenge has a cryptographically random, unguessable reference and is scoped to exact Shipment, FINAL_DELIVERY purpose and Recipient/delegate authority.
- Only a keyed HMAC of the one-time code is retained; plaintext code and plain unsalted hash are prohibited. The HMAC key/pepper is held outside the repository in deployment secret storage and supports key-version/rotation handling.
- Challenge validity and consumption are single-use and race-safe. Failed-attempt accounting must be atomic; concurrent successful verification cannot create more than one consumption or DeliveryProof.
- Proposed (not owner-approved) baseline: 6 decimal digits; 5-minute expiry; 5 failed attempts; 60-second resend cooldown reusing same code/expiry; layered rate limits. Full proposed values are in LOG-788 / Integration Contracts §145.
- Resend does not reset attempts or extend expiry. An UNKNOWN transport outcome is reconciled under the same challenge/idempotency identity.
- Challenge invalidation is required when Shipment is cancelled/superseded, authorized Recipient/contact changes, delegate grant expires/revokes, or CurrentCustody holder changes.
- Destination fingerprints for rate limiting must be keyed, not raw phone numbers in logs. No OTP, full phone or provider secret is exposed in application telemetry.

No fields, tables, key IDs, indexes, constraints, ORM models or migrations are selected. Retention and exact concurrency enforcement remain for physical design after policy approval.

## 129. LOG-789 — DelegateGrant logical lifecycle (no physical schema)

DelegateGrant is a logical Shipment-scoped authority fact with verifiable grantor, intended delegate, explicit acceptance, bounded purpose, validity window, lifecycle provenance and optional consumption by one DeliveryProof. It is distinct from Recipient identity, verified-phone claims, Notification transport, DeliveryChallenge and DeliveryProof.

States: PENDING_ACCEPTANCE, ACTIVE, CONSUMED, REVOKED, EXPIRED and SUPERSEDED. PENDING_ACCEPTANCE has no authority. ACTIVE requires current Recipient authority plus explicit delegate acceptance. CONSUMED occurs only with atomic durable creation of the matching DeliveryProof; OTP success alone does not consume the grant. Terminal states cannot reactivate.

Recommended V1 scope/cardinality: one Shipment, one delegate, FINAL_DELIVERY only, no re-delegation, at most one pending invitation and one active delegate. A replacement supersedes the old active grant only when accepted. Grantor and delegate may revoke before consumption. Shipment cancellation/supersession and Orders-authorized Recipient/contact/authority amendment invalidate pending/active grants. CurrentCustody change invalidates the outstanding DeliveryChallenge but does not by itself revoke the DelegateGrant.

Grantor authority must match the current Recipient reference in the Orders snapshot or a separately evidenced Orders-authorized representative. Account proof requires authoritative verified-phone provenance where phone step-up is used. Guest proof requires a least-privilege Shipment-scoped guest authority capability. Phone possession/OTP alone never creates delegation authority. Acceptance is explicit and bound to the nominated contact.

The FINAL_DELIVERY challenge binds exact Shipment, Recipient authority and DelegateGrant. Revocation and proof consumption require race-safe single-winner semantics. No entity/table, field, key, FK, index, constraint, ORM, retention field or Migration is selected. Exact authority source, expiry durations, physical cardinality and transaction enforcement remain OPEN.

## 130. LOG-790 — Recipient authority version and amendment effects (logical only)

The Orders-owned Recipient snapshot has a monotonically advancing authority/version reference per affected fulfillment/Shipment scope. An amendment request is not a committed snapshot and has no effect on Logistics authority. Only an Orders-authorized, committed amendment advances current authority.

Logical effects: prior-version PENDING_ACCEPTANCE/ACTIVE DelegateGrants become invalid terminal history; outstanding FINAL_DELIVERY challenges bound to the prior version become unusable even if their OTP was already sent or remains within nominal expiry. New challenges/proofs bind the current authority version and exact active DelegateGrant where applicable. Existing DeliveryProof is append-only and cannot be retroactively rewritten by amendment.

A multi-Store Parent Order change must not implicitly change every Shipment; Orders must provide explicit affected Shipment/fulfillment scope. No field, table, key, FK, index, constraint, event schema, ORM model or migration is approved. Version transport, cross-domain linearization and physical concurrency enforcement remain OPEN.

## 131. LOG-791 — Recipient source capability qualification (logical)

The inspected Orders source persists Recipient fields on the parent Order and creates them at checkout; each VendorOrder references that parent. The checkout form accepts recipient name/phone/address independently from the authenticated buyer and copies selected UserAddress fields into the Order. No supported post-creation amendment endpoint or event/version contract was found in the inspected routes/views. Editing UserAddress later is not a mutation of the already-created Order.

No RecipientAmendment table, version column, event, audit record, actor grant, consent evidence or per-VendorOrder scope is evidenced. This section records source findings only; it does not propose a physical schema or assert database immutability. Existing model fields are mutable at ORM/database level unless separately guarded. Physical design remains unapproved.


## §131 — Recipient authority amendment versioning (LOG-792)

Logical-only requirements:
- Each Shipment has a current Recipient-authority version/reference derived from the authoritative order/fulfillment source.
- A committed amendment advances that version monotonically for only its explicit Shipment scope.
- A request or uncommitted proposal does not advance the version or invalidate grants/challenges.
- DelegateGrant, FINAL_DELIVERY challenge and DeliveryProof bind to the exact authority version used at their creation/consumption.
- On accepted version advancement, old pending/active grants and outstanding old-version FINAL_DELIVERY challenges become invalid; historical records remain immutable.
- A completed DeliveryProof is never rewritten by a later amendment. Dispute/correction evidence is separate.
- No parent-order fan-out is inferred; affected Shipment references must be explicit.

No physical table, column, index, API payload, lock, transaction or migration is selected. Owner policy for actors, fields, cutoff, consent, multi-Store scope and retention remains open under LOG-792.


## §132 — LOG-793: requester authority is not amendment authority (logical only)

The owner-approved requester categories are current Recipient, buyer/orderer, and explicitly authorized representative. A requester identity/authority reference may be relevant to audit and source validation, but request creation does not itself advance the Recipient-authority version. Only the authoritative order/fulfillment source's committed amendment advances that version. Logistics must not derive approval from requester category, account ownership, payment, operational role, phone possession or OTP. No requester table, field, relation, event payload or migration is selected. RA-02..RA-09 remain open.


## §133 — LOG-794: logical amendable-field groups

Owner-approved amendable fields are Recipient name, Recipient contact/phone, delivery address and destination coordinates. Validation is field-specific; contact replacement requires independent validation; address and coordinates must represent one consistent destination. A destination change requires serviceability qualification before source commit. The current Recipient authority version still advances only on an authoritative committed amendment. This is a logical rule only: no columns, types, constraints, payload or migration are selected. RA-03..RA-09 remain open.


## §134 — LOG-795: logical Recipient Amendment lifecycle boundary

The owner-approved normal amendment cutoff is the verified physical Store-to-Courier handover for the affected Shipment, not payment, Store acceptance/preparation, Courier assignment or en-route status. Assigned/en-route changes require operational re-qualification against the active Mission/Assignment. Post-handover changes are excluded from the normal amendment model and may only enter a separately authorized, audited Operations exception process. Post-delivery disputes/record corrections are separate and cannot mutate immutable delivery evidence. This is a logical lifecycle rule only; no fields, columns, constraints or migrations are selected. RA-01..RA-03 are closed; RA-04..RA-09 remain open.


## §135 — LOG-796: V1 consent-workflow deferral

No separate new-Recipient consent/acceptance workflow is required in V1 for a Recipient-name or contact amendment. This is a deliberate scope deferral, not an assertion that consent has been obtained. Existing requester authorization, authoritative source validation/commit, field-specific contact validation and FINAL_DELIVERY controls remain mandatory. No consent field, state, relation, challenge or migration is selected. RA-04 is closed for V1 as DEFERRED; RA-05..RA-09 remain open.


## §136 — LOG-797: explicit Shipment scope for Recipient Amendment

The logical amendment scope is one specifically identified Shipment by default, including when that Shipment belongs to a multi-Store parent Order. A parent-Order-level change must not be interpreted as an implicit update to every Shipment. The authoritative source's committed amendment fact must identify the affected Shipment scope, and only those Shipment-scoped Recipient authority versions and dependent grants/challenges may be advanced or invalidated.

This rule selects no physical column, relation, table, key, event payload, constraint or migration. Multi-Shipment/bulk amendment behavior is not defined by this decision and requires explicit future policy. RA-01..RA-05 are closed for V1 (RA-04 deferred); RA-06..RA-09 remain open.


## §137 — LOG-798: logical evidence requirements for in-flight amendment handling

Logical requirements only:
- Before physical Store-to-Courier handover, an accepted amendment affecting an assigned/en-route Courier requires re-qualification against the exact active Mission/Assignment and revised destination. Preserve the existing Assignment unless a separately authorized operational action changes it.
- After handover, the normal amendment window is closed. Under a separately authorized Operations exception, stop delivery to the former Recipient/destination; retain the Courier as the recorded Custody holder and responsible party pending decision.
- The Operations decision must identify the authorized decision-maker, authority, rationale, safety/feasibility review outcome and disposition (continue to amended destination, controlled route change, or return).
- No automatic Assignment replacement, Custody transfer, route change or return is inferred. Any physical transfer or terminal disposition requires its own explicit authorization and evidence.
- Audit history is append-only; do not rewrite prior handover, Assignment or delivery evidence.

No table, field, enum, relation, event payload, constraint, transaction or migration is selected. RA-01..RA-06 are closed for V1 (RA-04 deferred); RA-07..RA-09 remain open.


## §138 — LOG-799: logical audit information requirements

Recipient Amendment and associated Operations exception history must logically retain attributable references for:
- requester identity/category and evidence of authority;
- prior and resulting Recipient-authority version references;
- relevant request, validation, commit, review and decision timestamps;
- amendment reason and validation/review outcomes;
- decision result, responsible decision-maker and authority reference;
- Operations disposition, rationale and resulting actions, where applicable.

Audit history is append-only and must not overwrite historical Store-to-Courier handover, Assignment, Custody or DeliveryProof facts. Minimize personal data: do not store OTPs, passwords, secret keys, credentials or unnecessary raw contact data in logs. Prefer references and the minimum information necessary for accountability.

Exact retention duration, deletion schedule and legal basis are deferred to legal/regulatory and approved platform retention-policy review. No table, field, index, relation, audit technology, encryption scheme, retention job, constraint or migration is selected by LOG-799.



## §139 — LOG-800: logical event identity, scope and version requirements

A future committed Recipient Amendment fact must logically expose: a unique event identifier; exact Amendment identity; exact affected Shipment scope; prior and resulting Recipient-authority version references that can be compared; authoritative commit ordering information; and enough source identity/reference to reconcile the current committed version/state. Consumption must be idempotent, and publication/eligibility for consumption must follow authoritative commit.

This section defines information requirements only. It does not select columns, types, constraints, indexes, event envelope, outbox, broker, transport, sequence mechanism, transaction boundary, persistence model or migration. RA-01..RA-08 are closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis deferred); RA-09 remains open.



## §140 — LOG-801: logical post-delivery Correction and Dispute records

Post-delivery handling must distinguish two logical records without selecting physical persistence:

- A **Correction Record** references the original record and exact Shipment and logically preserves the prior value, corrected value, reason, requester, authorized reviewer/decision and timestamp. It is additive; it must not mutate the original order/event/handover/Custody/DeliveryProof facts. It must not be treated as evidence of recipient identity change or delivery to another person.
- A **Dispute Case** references the original Shipment and DeliveryProof and records the claim category, submitted basis/evidence references, authorized Operations review and a separate outcome: SUBSTANTIATED, REJECTED or INCONCLUSIVE/UNRESOLVED. Opening or resolving a case does not erase or rewrite the original DeliveryProof or silently reverse the historical delivery fact.

Requester eligibility is the buyer, current Recipient or explicitly authorized representative; submission is not approval. Final disposition is attributable to authorized Operations. Refunds, compensation, liability allocation and financial remedies are explicitly outside RA-09. Filing windows, retention duration and legal basis remain deferred to legal/regulatory and approved platform-policy review. No table, field, relation, index, constraint, status machine, retention job or migration is selected by LOG-801.



## §141 — LOG-802: Recipient Amendment cross-domain consistency requirements

The combined RA-01..RA-09 logical model is internally consistent, subject to unresolved source/consumer mapping and concurrency details. Before physical design, the logical data contract must preserve these distinctions:

- Requester/request is not an approved amendment; only a committed authoritative source fact advances the exact Shipment's Recipient-authority version.
- The amendment fact must bind exact Shipment scope and comparable prior/resulting versions; dependent DelegateGrant and FINAL_DELIVERY challenge authority is Shipment- and version-bound.
- A pre-handover amendment affecting an assigned/en-route mission requires re-qualification; after handover only an explicit Operations exception is possible; after delivery only additive Correction/Dispute records are allowed.
- Correction records must not overwrite source-owned historical facts. Corrections to Orders-owned data require an authoritative-owner decision and an additive correction history.
- Dispute outcomes are separate from the historical delivery fact and must not erase or mutate DeliveryProof.

Unresolved logical data requirements: (1) exact mapping between parent Order recipient data and independently scoped Shipment authority snapshots; (2) a durable linearization reference/winner for amendment versus final DeliveryProof; (3) a freshness/binding reference for destination serviceability qualification; and (4) an authoritative Recipient-version reference for post-handover Operations dispositions. These are requirements only; no table, field, type, key, relation, index, constraint, transaction or migration is selected by LOG-802.



## §142 — LOG-803: proposed logical separation of Order recipient intent and Shipment authority

**PROPOSED ONLY — PENDING OWNER CONFIRMATION.** Distinguish two logical concepts:

- **Parent Order recipient intent:** the original recipient/destination information captured at checkout, retained as historical order-level context.
- **Shipment Recipient authority:** an independent authoritative snapshot/version for each exact fulfillment/Shipment scope, established by the Orders/fulfillment source when that scope is created and advanced only by a committed amendment explicitly targeting it.

A Shipment-scoped amendment advances only its target authority history; sibling Shipment histories and the original Parent Order snapshot remain unchanged. Logistics holds/consumes a projection mapped to the authoritative source scope; it does not become a second authority. A request without an identifiable exact Shipment scope cannot yet become a committed Shipment amendment or advance the consumer version.

This is a semantic separation only. It selects no table, column, identifier, key, relation, constraint, event payload, API, transaction or migration. The source scope identity/mapping and source capability remain open; owner confirmation is required.


## LOG-804 — Recipient data model scope for V1 (2026-12-03)

For V1, do not introduce a dedicated Recipient Amendment aggregate, independent per-Shipment Recipient authority version store, Correction Record entity or Dispute Case entity. Orders remains authoritative for the order's checkout Recipient facts and any accepted pre-handover correction it actually supports. Logistics consumes the current authoritative delivery instruction through an approved source path and may keep only the minimum operational snapshot/projection required by the existing Shipment design; that projection is not a competing source of truth. A destination correction must be rechecked for basic Logistics feasibility before operational use. After verified physical handover, normal amendment is closed; exceptional handling is operational/manual and minimally audited without rewriting handover, Custody or DeliveryProof facts. If current source authority cannot be resolved, do not apply the change. Detailed per-Shipment authority histories, amendment event/fencing records, post-delivery correction/dispute entities and retention machinery are deferred beyond V1. Existing final-delivery proof and immutable custody facts remain unchanged. No physical schema or migration is authorized by LOG-804.


## LOG-805 — OP-18 V1 model scope proposal (2026-12-03)

Proposal only: do not add a manual Custody override record or alternate transfer lineage for V1. Continue using the existing logical facts: immutable handoff, immutable RELEASE/RECEIPT assertions, bilateral transfer and REVIEW_REQUIRED for unresolved cases. Operations review/escalation is not itself a Custody transition. When bilateral evidence is incomplete or conflicting, the prior recognized holder remains canonical. Dedicated override decision/evidence/approver records and an alternate manually authorized transfer fact are deferred to post-V1, subject to explicit owner approval of this scope change. The current owner-approved OP-18 policy remains binding until then. No physical model/schema/migration is authorized.


## LOG-806 — OP-14 model boundary clarification (2026-12-03)

No data-model change is needed for the Assignment/Custody invariant. An accepted Assignment for a Shipment is operational authority to perform assigned work, not physical possession. The recognized Custody holder remains derived from the root ShipmentCustody and completed immutable CourierCustodyTransfer lineage; a newly accepted Assignment cannot create or supersede that lineage. The new regression proves the receiver cannot act as current holder before a bilateral handoff. Final DeliveryProof's binding to CurrentCustody remains unimplemented because no DeliveryProof model/service exists in the inspected tree. No schema or migration is authorized by LOG-806.


## LOG-807 — REVIEW_REQUIRED data-state boundary (2026-12-03)

No data-model change is required. REVIEW_REQUIRED is an unresolved handoff state, not a Custody-transfer state. Ordinary Courier assertions are accepted only while PENDING; a Transfer must have both independent RELEASE and RECEIPT evidence and a valid predecessor chain. PostgreSQL guards reject assertion/Transfer inserts for REVIEW_REQUIRED, preserving the previous recognized holder. A new service-level regression verifies both named Couriers are rejected and no evidence/Transfer is added. Test commit `d16f4fdf40901d3666b357d4dc80d8101b698e5b`; execution/CI pending. Manual Operations resolution is a separate owner-approved policy capability, not implemented by this change.

## LOG-808 — idempotency uniqueness and concurrent replay test (2026-12-03)

No data-model change is required. Existing physical constraints include a unique Assertion idempotency key, unique (handoff, kind), at most one unresolved handoff per Shipment, and unique Shipment transfer sequence/predecessor links. The service locks the Shipment and Handoff before assertion replay lookup/insertion. Added a PostgreSQL concurrency regression proving that identical concurrent submissions resolve to one immutable Assertion row (one create, one replay), with no duplicate evidence or premature Transfer. Test commit `3b461280f6beaf316e4aa9bc6a830e0956756c17`; execution/CI pending. No schema or migration change.

## LOG-809 — test helper alignment with canonical Custody model (2026-12-03)

No data-model change. The concurrency regression helper now derives the canonical holder using the same model rule as the rest of the custody tests: latest immutable transfer recipient, or root ShipmentCustody holder when no transfer exists. This corrects a missing test-class helper only. Commit `42a5df7aad941688b2db0a697bcf1f80768feaf9`; CI rerun pending.


## LOG-810 — Completed Custody assertion idempotency replay (2026-12-03)

A bounded service/test audit found that an exact retry of the receiving Courier's already-committed RECEIPT assertion was rejected after the matching RELEASE had completed the handoff. The service checked the handoff's PENDING state before looking up the assertion idempotency key, so a legitimate retry could not retrieve its immutable result.

Correction committed:
- Resolve an exact existing assertion idempotency key after authenticating the active actor and validating the handoff role, but before enforcing PENDING for a *new* assertion.
- New assertions remain accepted only while the handoff is PENDING; conflicting key reuse remains rejected.
- Added `test_completed_handoff_allows_exact_replay_of_committed_receipt_assertion`, proving the exact prior assertion and Transfer are returned, with no duplicate evidence or second Transfer.
- Service commit: `17e627b28d5e262e1e35952ced4b07bb77cd651d`; regression-test commit: `768990e71160632abf5d0ba7744b7bf3abdc0a0d`.

Verification status at documentation update: the prior Orders/Shipment focused workflow #167 passed all 163 tests on the preceding commit, including LOG-806/LOG-808 regressions. The new-code workflows are pending: Logistics Validation #96 (`46983833868`) and Orders Logistics Focused Validation #168 (`46983833793`). No test result is claimed for LOG-810 until those runs complete. The older Logistics Validation #95 (`46982564108`) was still in progress at last poll. No local test, Full Suite, Docker, schema, migration, API, or policy change was made.

Next bounded audit: verify retry behavior after a failed/rolled-back assertion attempt and confirm that conflicting idempotency-key reuse cannot leave partial state. Keep broader lock-timeout/deadlock stress and soak evidence explicitly open; do not infer it from the existing bounded concurrency tests.


### LOG-810 CI verification addendum (2026-12-03)

The two CI workflows for the LOG-810 code/test commits completed successfully:
- Orders Logistics Focused Validation #168, run `46983833793`: **164 tests, OK** (job `143832012424`).
- Logistics Validation #96, run `46983833868`: **110 tests, OK** (job `143832134026`).

The exact-replay-after-completion regression and the updated Custody handoff focused suites therefore have successful CI evidence on the LOG-810 revision. This is focused CI evidence, not Full Suite, global V1 acceptance or Production readiness. Next work remains the bounded rollback/retry and partial-state audit recorded in LOG-810.


## LOG-811 — Custody transfer rollback and exact retry regression (2026-12-03)

**SOURCE AUDIT COMPLETE / REGRESSION ADDED / CI PENDING.**

A bounded transaction audit examined the assertion service's outer atomic boundary. The critical partial-state scenario is a failure after the CourierCustodyTransfer INSERT but before the handoff is persisted as COMPLETED. Added test_transfer_completion_failure_rolls_back_receipt_and_allows_exact_retry in logistics/tests/test_courier_custody_handoff.py.

The regression injects a database failure at the handoff completion save, then verifies that the transaction leaves:
- the handoff PENDING;
- the previously committed RELEASE assertion intact;
- no RECEIPT assertion from the failed transaction;
- no CourierCustodyTransfer row;
- the releasing Courier still canonical Custody holder.

It then retries the exact same RECEIPT idempotency key and verifies one committed RECEIPT, one Transfer, COMPLETED status and the receiving Courier as holder. This tests transaction rollback and retryability without changing application service behavior, schema, migration, API or policy.

Test commit: 6043ee8f66e8382219df8f017ef84a43f63c47d3. Focused CI completed successfully: Logistics Validation #98 (111 tests) and Orders Logistics Focused Validation #170 (165 tests), both on the exact LOG-811 commit; see the CI verification addendum. No local test, Full Suite, Docker or production runtime test is claimed. Conflicting idempotency-key reuse remains covered by the existing regression; broader lock-timeout/deadlock stress and soak evidence remain open. OP-14 and OP-15..OP-19 remain PARTIAL/OPEN; this regression does not qualify OP-18 manual Operations reconciliation.


## LOG-812 — OP-14 / final-delivery completion guard source audit (2026-12-03)

**SOURCE AUDIT COMPLETE / DELIVERYPROOF IMPLEMENTATION BLOCKED BY IDENTITY-OTP SOURCE QUALIFICATION / NO CODE CHANGE.**

Re-inspected the current Orders and Logistics source after LOG-811. Findings:
- `VendorOrder.change_status("shipped")` in `orders/models.py` requires an ACTIVE authorization for the exact VendorOrder generation and `_has_confirmed_logistics_custody(...)`, which binds Store handover, PickupAttempt, CourierReceipt and ShipmentCustody.
- The `shipped → completed` transition has no corresponding Logistics DeliveryProof lookup, no exact Shipment proof binding and no Recipient/delegate authorization check.
- Existing `orders/tests.py` scenarios explicitly complete a shipped VendorOrder after Store handover/Custody alone (including `test_multi_store_completion_is_isolated_to_completed_vendor_order` and the status lifecycle tests). These tests prove the current gap; they are not valid evidence of final-delivery acceptance under LOG-784.
- Current tree still has no DeliveryProof model, service, API or delivery-specific test. A valid final proof must be Logistics-owned, exact-Shipment-scoped, attributable to the authenticated physical Courier who is the recognized CurrentCustody holder, and bound to the authorized Recipient or a separately authorized delegate. OTP, GPS, Mission completion, Assignment closure, notification submission or Store handover alone cannot substitute.
- LOG-785 source qualification found no verified-phone/OTP capability in the inspected Accounts source and no Notification app/provider in this repository. This is repository-scoped evidence only; it does not prove that no external provider exists.

**Disposition:** OP-14 remains PARTIAL/OPEN; OP-20..OP-24 and OP-35 remain OPEN. Do not create a placeholder DeliveryProof or fake OTP/provider. Next safe prerequisite is authoritative Identity/OTP and Notification source/owner/contract qualification, followed by a bounded Shipment-scoped DeliveryProof + Orders completion-guard implementation and focused PostgreSQL tests. No code, schema, migration, API, policy or CI was changed by LOG-812. LOG-811 CI status remains separately tracked; Orders/Shipment #170 passed, Logistics #98 was still running at this audit checkpoint.


### LOG-811 CI verification addendum (2026-12-03)

Both focused workflows for commit 6043ee8f66e8382219df8f017ef84a43f63c47d3 completed successfully:
- Logistics Validation #98, run 46985130884: **111 tests, OK** (job 143836643587). The new rollback-after-Transfer-insert and exact-retry regression passed.
- Orders Logistics Focused Validation #170, run 46985131011: **165 tests, OK** (job 143836644227). The same regression passed in the integrated focused suite.

Django configuration and migration consistency checks also passed in both workflows. This is focused PostgreSQL CI evidence on the exact LOG-811 commit, not Full Suite, global V1 acceptance or Production readiness. Logged PostgreSQL ERROR lines correspond to deliberate negative trigger/uniqueness assertions; both Python test summaries completed successfully.


## LOG-813 — OP-18 Operations reconciliation authority/source audit (2026-12-03)

**SOURCE AUDIT COMPLETE / MANUAL CUSTODY RECONCILIATION NOT IMPLEMENTED / NO CODE CHANGE.**

Reviewed logistics/operations/models.py, logistics/operations/services.py, logistics/tests/test_operations_authorization.py, and the current Custody handoff models/services.
- Existing Operations roles are LOGISTICS_ADMIN, DISPATCH_OPERATOR, DISPATCH_SUPERVISOR and LOGISTICS_AUDITOR. The permission map exposes dispatch.manage, assignment.close and audit.read only; there is no custody.reconcile permission or dedicated one-sided handoff authority.
- Existing LogisticsOperationsRecoveryAudit is OneToOne-bound to an Orders fulfillment inbox event and records assignment/mission/shipment/pickup references. It is not a Custody-handoff reconciliation record and cannot safely be repurposed to adjudicate a REVIEW_REQUIRED Courier-to-Courier handoff.
- Current handoff services deliberately reject new assertions once a handoff is REVIEW_REQUIRED; the previous recognized holder remains canonical. No Operations service changes that state or creates an alternate Custody transfer.
- Existing role tests prove the current dispatch/assignment/audit permission boundaries only. They do not establish authority, independent evidence admissibility, maker-checker separation or immutable manual Custody-resolution lineage.

**Disposition:** OP-18 remains POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED. LOG-805 remains proposal-only and does not supersede the owner-approved policy. Do not add a generic override, reuse the Orders inbox audit record, or let Logistics Admin/Dispatch Supervisor implicitly acquire Custody authority. Next design slice must define a dedicated permission/authority source, independent supporting-evidence classes, conflict/unknown adjudication, separation-of-duties (including who may request vs approve/execute), immutable resolution lineage linked to the exact Shipment and handoff, and database integrity compatibility before implementation. No code, schema, migration, API, policy or CI changed by LOG-813.


## LOG-814 — OP-18 manual Custody reconciliation technical design (2026-12-03)

**RECOMMENDED TECHNICAL DESIGN / NOT YET IMPLEMENTED / NO POLICY SUPERSESSION.**

This design translates the owner-approved OP-18 policy into a bounded implementation proposal. It does not approve new operational powers, change the evidence policy, or authorize code/schema/API/migration work by itself. LOG-805 remains proposal-only and does not supersede the owner-approved OP-18 policy.

### A. Authority and separation of duties
- Add two narrowly scoped Logistics Operations memberships/permissions: `CUSTODY_CASE_OPERATOR` (open a case and submit evidence) and `CUSTODY_RESOLVER` (independently adjudicate and execute a resolution). Neither role inherits dispatch, assignment-close, or broad administrator powers.
- The requester/evidence submitter and resolver must be different authenticated active Accounts principals. The resolver must hold the dedicated active resolver membership at decision time. Platform superuser membership administration remains the existing bootstrap path; superuser status alone must not grant case-resolution authority.
- `LOGISTICS_AUDITOR` remains read-only. Every view/action is attributable to the authenticated principal. No self-approval, no role inferred from display name, and no authority inferred from a Dispatch/Admin label.
- V1 minimum is two-person control: one case operator and one distinct resolver. A third independent auditor is read-only, not a mandatory third approval hop.

### B. Case and evidence model
- One `CustodyReconciliationCase` per exact `CourierCustodyHandoff`, unique by handoff; case creation is allowed only for `REVIEW_REQUIRED` handoffs.
- Evidence is a separate append-only `CustodyReconciliationEvidence` collection bound to the same case, Shipment and handoff. Each item records evidence class, originating source/observer, captured/observed time, submitted time, submitting principal, immutable external reference, content digest, and provenance/verification notes. Evidence content storage/retention must use an approved shared file/evidence owner; until that contract exists, do not invent a Logistics file store or accept an unverified URL as evidence.
- Proposed admissibility classes: (1) direct physical inspection by a separately authorized and attributable field verifier; (2) independently authenticated witness attestation from a non-involved person with first-hand observation; (3) source-authenticated tamper-evident scan/record only if its issuing system and integrity contract are verified. Courier statements, GPS/location traces, Mission/Assignment status, timestamps, timeout/SLA, Store handover and notifications may be context/corroboration only; none alone proves Courier-to-Courier physical Custody.
- Minimum evidence threshold proposed for V1: either one verified direct physical inspection by an independent authorized verifier, or two independently sourced first-hand witness/physical records, with no unresolved material contradiction. The requester and resolver cannot be the sole originators of the underlying evidence. If provenance, identity, time, Shipment association or actual physical holder is uncertain, the case remains unresolved.
- Store evidence and Courier assertions from the original failed handoff remain immutable source facts; Operations does not edit, delete, overwrite or relabel them.

### C. Decision and execution
- Resolver may decide only: `RETAIN_PREVIOUS_HOLDER`, `TRANSFER_TO_NAMED_RECEIVER`, or `UNRESOLVED`. No arbitrary third-party Courier assignment is allowed through this path.
- `TRANSFER_TO_NAMED_RECEIVER` requires the exact named receiver still to have an active, eligible Assignment whose sealed manifest contains this Shipment. The current predecessor Custody lineage and handoff identity must still match the case snapshot.
- `UNRESOLVED` preserves the prior canonical holder, keeps onward Custody-dependent actions blocked and leaves an auditable escalation.
- Approval is a single atomic command: lock Shipment, case, handoff and current Custody lineage; revalidate authority, distinct actors, evidence manifest/digests, status and predecessor; append the resolution/lineage event; then close the case and mark the handoff `RESOLVED_BY_OPERATIONS`. Any stale lineage, conflict, missing authority or write failure rolls back the entire operation.
- Resolution record is append-only and contains exact Shipment/handoff, prior and resulting holder, predecessor lineage version, outcome, reason, evidence manifest digest/references, requester, resolver, authority snapshot, decision time and unique idempotency key. No update/delete or silent second resolution.

### D. Required Custody lineage refactor (critical dependency)
The current canonical lineage is a chain of `CourierCustodyTransfer` rows whose predecessor is another transfer; normal transfer creation requires both independent RELEASE and RECEIPT assertions, and PostgreSQL guards intentionally reject transfers from `REVIEW_REQUIRED`. An Operations resolution must not bypass or weaken those guards.

Therefore, do **not** create a fake RELEASE/RECEIPT pair and do not insert an ordinary `CourierCustodyTransfer` without bilateral evidence. Before enabling manual resolution, introduce a single append-only Shipment-scoped Custody lineage-event chain (genesis remains the initial `ShipmentCustody`; subsequent events are either a bilateral Courier handoff or an approved Operations reconciliation). Both normal transfer detail and Operations resolution detail must reference one event; every event has one exact predecessor, a per-Shipment sequence and unique sequence constraint. Backfill existing transfer history deterministically, then update current-holder lookup and next-handoff predecessor checks to use the unified event chain. The Operations event type must require a linked immutable approved resolution record; ordinary handoff event type must continue requiring bilateral assertions. Preserve historical transfer rows and all existing PostgreSQL guard semantics during migration.

### E. Required acceptance tests and rollout
- Unauthorized/inactive/missing membership, platform superuser without resolver membership, requester=resolver, resolver self-submission, auditor write attempt and role changes between request and approval all fail closed.
- Missing, weak, unverified, duplicated, cross-Shipment, altered or materially conflicting evidence cannot resolve the case.
- Only the two allowed holder outcomes can change canonical Custody; unresolved and third-party-holder scenarios preserve the prior holder.
- Stale predecessor, concurrent resolution attempts, repeated idempotency key, duplicate case/resolution, and failure between lineage-event insert and handoff/case closure are atomic and replay-safe.
- Raw-SQL PostgreSQL tests must prove append-only evidence/decision/event rows, exact Shipment/predecessor links, one event per sequence, no ordinary Transfer from REVIEW_REQUIRED, and no Operations event without an approved resolution record. Application authorization remains at the trusted service boundary; database triggers do not authenticate the caller.
- Rollout remains disabled until the lineage migration, focused PostgreSQL CI, source/retention contract for evidence, and an operational runbook are all accepted. No feature flag or endpoint is presumed to exist today.

**Open design gate before implementation:** confirm the authoritative owner for evidence content storage/retention and the acceptable source types for field-inspection/witness evidence. The proposed threshold above is a recommendation for review, not a claim that an external evidence provider or file service exists. OP-18 remains POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED. OP-15..OP-19 remain PARTIAL/OPEN. No code, schema, migration, API, test or CI changed by LOG-814.


### LOG-814 source qualification addendum — shared MediaAssets boundary (2026-12-03)

A follow-up repository tree/source audit found a shared `media_assets` Django app with `MediaAsset`, `MediaDerivative`, `MediaAssetAuditEvent`, private filesystem storage, SHA-256 integrity metadata and append-only asset metadata/audit behavior. This refines, but does not close, the evidence-storage dependency:
- The current ingestion pipeline is explicitly image-only (JPEG/PNG/WebP), image-normalizing, quarantine/rights-review oriented, and its usage scopes are CATALOG/STORE/BOTH. It is not a generic document, video, witness-statement or operational-evidence service.
- The current app does not define Custody case/evidence ownership, field-verifier identity, evidence admissibility, operational access/retention/legal hold, or a Logistics-to-MediaAssets usage contract. Its catalog rights approval workflow is not equivalent to adjudicating physical Custody.
- Therefore, do not attach a Logistics evidence record to a Catalog media usage or treat any existing MediaAsset as automatically admissible Custody evidence. A still-photo reuse/extension may be evaluated later only after its owner approves operational usage, private retrieval/access control, retention and case-bound provenance; non-image evidence requires a separately qualified capability.
- The repository contains a reusable private image-storage foundation, but no currently qualified general-purpose operational evidence store. No source code, schema, migration, API, test or CI changed in this addendum.

The LOG-814 open gate is now precise: identify the authoritative owner and contract for operational evidence, and decide whether the existing image-only MediaAssets capability is to be extended for a restricted photo subset or whether a separate evidence service is required. The proposed OP-18 workflow remains a design recommendation, not implementation authorization.

## LOG-815 — مدل منطقی Evidence Asset و مرز مالکیت (2026-12-03)

**تصمیم مالک:** استفاده از زیرساخت خصوصی مشترک MediaAssets برای عکس‌های ثابت Custody تأیید شد؛ مدل/چرخهٔ فعلی Catalog/Store نباید reuse مستقیم شود.

### موجودیت‌ها و رابطه‌ها
- `PrivateEvidenceAsset` (در دامنهٔ MediaAssets): مرجع immutable فایل اصلی، شناسه، MIME تشخیص‌داده‌شده، byte size، ابعاد، SHA-256، uploader و زمان ثبت. مدل نباید به Logistics یا Shipment وابستگی FK/import داشته باشد.
- `CustodyReconciliationEvidence` (در دامنهٔ Logistics): رکورد append-only شامل پرونده، Shipment، Handoff دقیق، کلاس شاهد، مشاهده‌گر/منبع، زمان مشاهده و ثبت، ثبت‌کننده، provenance و نتیجهٔ بررسی. برای evidence تصویری یک شناسهٔ opaque به `PrivateEvidenceAsset` دارد؛ برای evidence غیرتصویری می‌تواند metadata و مرجع منبع معتبر داشته باشد.
- رابطهٔ فایل به Evidence باید یک‌به‌یک باشد تا asset بین پرونده‌ها/Shipmentها reuse نشود. فایل به‌تنهایی Evidence قابل‌قبول یا تصمیم Custody ایجاد نمی‌کند.
- `CustodyReconciliationCase` همچنان دقیقاً به یک Handoff در وضعیت REVIEW_REQUIRED متصل است. پرونده، Evidence و تصمیم همچنان Logistics-owned هستند.

### قیود مدل
- حفظ بایت اصلی و hash دقیق همان فایل؛ derivative/preview احتمالی صرفاً نمایشی و غیراثباتی است. V1 ترجیحاً derivative نسازد.
- فایل فقط از مسیر private MediaAssets قابل بازیابی است؛ مجوز مشاهده و دسترسی پرونده را Logistics اعمال می‌کند و access event باید ثبت شود.
- MediaAssets نباید FK به Case/Handoff/Shipment داشته باشد. Logistics فقط asset ID را مصرف می‌کند.
- فرمت‌های فایل در این تصمیم به عکس ثابت JPEG/PNG/WebP محدودند؛ متن شاهد و دادهٔ بازرسی ساختاریافته در Logistics باقی می‌مانند.

این سند مدل منطقی است و فیلد فیزیکی، نوع FK، constraint، index یا Migration را تصویب نمی‌کند. سیاست retention/legal hold طبق LOG-817 تصویب شده است: نگهداری تا زمان بازبودن پرونده و حداقل ۱۸۰ روز پس از بسته‌شدن؛ Legal Hold مانع حذف؛ حذف فقط با مجوز مدیریتی و Audit و بدون purge خودکار. transaction choreography و جزئیات فیزیکی هنوز Gate هستند. هیچ کد یا تستی تغییر نکرده است.



## LOG-817 — OP-18 retention logical invariant

Custody evidence is retained while its reconciliation case is open and for at least 180 days after case closure. An active Legal Hold prevents deletion. After the minimum retention period, deletion requires explicit managerial authorization, a recorded reason and an audit event; V1 has no automatic purge. Hold placement/release is also authorized and audited. This is a logical lifecycle rule; physical fields, constraints and transaction choreography remain subject to physical design review.


## LOG-818 — OP-18 proposed physical record map (draft only)

| Domain | Proposed record | Responsibility |
|---|---|---|
| MediaAssets | PrivateEvidenceAsset | Private original bytes, SHA-256, uploader, lifecycle state; isolated from Catalog MediaAsset |
| MediaAssets | PrivateEvidenceAssetAccessEvent | Append-only successful private reads |
| Logistics | CustodyReconciliationCase | Exactly one REVIEW_REQUIRED Handoff; open/closed lifecycle |
| Logistics | CustodyReconciliationEvidence | Append-only physical inspection facts; optional one-to-one opaque photo asset ID |
| Logistics | CustodyReconciliationResolution | Immutable second-person decision: keep current holder or transfer to exact named receiver |
| Logistics | CustodyEvidenceRetentionEvent | Append-only Legal Hold and deletion authorization/execution events |

Proposed custody transfer ledger change: add explicit NORMAL_HANDOFF / OPERATIONS_RECONCILIATION source semantics with exactly one source reference. Reconciliation transfer must reference a Resolution; normal transfer continues to require both authenticated assertions. KEEP_CURRENT_HOLDER creates no transfer. Add a distinct RESOLVED Handoff state; do not overload COMPLETED. Exact FK/nullability/check/unique constraints and PostgreSQL triggers are not frozen.

Retention invariant: while Case OPEN, no deletion; after closure, at least 180 days; active Legal Hold blocks deletion; afterward only explicit manager authorization with audit; no automatic purge. This table is a physical-design proposal, not an approved physical schema.



## LOG-820 — Existing Custody lineage constraints and required extension (design review)

### Existing persisted structure (verified)
- `ShipmentCustody` is the one-per-Shipment genesis record for initial Store-to-Courier custody.
- `CourierCustodyHandoff` records a proposed normal Courier-to-Courier handoff; `CourierCustodyHandoffAssertion` stores unique RELEASE and RECEIPT assertions; `CourierCustodyTransfer` is the immutable ordered transfer row.
- Transfer has unique (Shipment, sequence), exactly one predecessor (root ShipmentCustody for sequence 1 or prior Transfer thereafter), and one-to-one ordinary Handoff source. Migration 0015 adds PostgreSQL BEFORE triggers for append-only behavior and cross-row identity/lineage validation.
- Existing lineage readers currently derive holder/assignment lineage from normal Transfer rows only.

### Required physical extension — not frozen
Use the same Shipment-scoped ordered ledger for both source types; do not create a parallel Operations holder chain:

| Source kind | Required source reference | Required evidence | Result |
|---|---|---|---|
| `NORMAL_HANDOFF` | Exactly one ordinary Handoff | Exact RELEASE and RECEIPT assertions | New holder is named receiver |
| `OPERATIONS_RECONCILIATION` | Exactly one immutable approved Resolution | Closed Case, valid evidence manifest, independent resolver, named eligible receiver | New holder is exact receiver |

- Enforce source XOR in PostgreSQL: normal source requires Handoff non-null and Resolution null; Operations source requires Resolution non-null and Handoff null. Each source reference must be unique.
- Keep unique (Shipment, sequence), exact predecessor, sequence continuity, no self-transfer, same-Shipment references and immutable rows.
- Existing Transfer rows deterministically backfill to `NORMAL_HANDOFF`; migration 0014 introduced the table, so no earlier Transfer history requires inferred backfill. Preserve root ShipmentCustody and all existing sequence/predecessor IDs.
- Introduce a distinct Operations-resolved terminal Handoff state; `COMPLETED` remains the outcome of bilateral normal handoff only.
- Canonical current-holder/predecessor/assignment-lineage queries must read the unified ledger. `KEEP_CURRENT_HOLDER` records a Resolution but emits no transfer and does not increment sequence.

### Deferred commit-time invariant
Current BEFORE triggers reject invalid normal transfers and require a PENDING Handoff during transfer insertion. The service completes that Handoff in the same transaction, but database enforcement is asymmetric. Add deferred constraint triggers validating at transaction commit that (a) every normal Transfer has its Handoff in COMPLETED with matching identity and assertions, and (b) no Handoff commits as PENDING/REVIEW_REQUIRED while a normal Transfer exists; Operations source/terminal state receives its own matching deferred validation. This is a design requirement, not current behavior.

No schema, migration or code is authorized by LOG-820.
\n\n
## LOG-821 — OP-18 proposed physical Custody ledger contract (not frozen)

### Transfer source discriminator
Extend existing CourierCustodyTransfer; no second Operations transfer model:

| Field | Proposed shape | Invariant |
|---|---|---|
| source_kind | enum: NORMAL_HANDOFF / OPERATIONS_RECONCILIATION | required, immutable |
| handoff | nullable OneToOne FK | required only for NORMAL_HANDOFF |
| resolution | nullable OneToOne FK to immutable CustodyReconciliationResolution | required only for OPERATIONS_RECONCILIATION |
| shipment, sequence | existing FK + positive integer | unique per Shipment; immutable |
| prior_custody, prior_transfer | existing nullable OneToOne predecessor FKs | exactly one; sequence 1 uses root, N uses N-1 |
| from/to Courier, releasing/receiving Assignment | existing immutable fields | exact source/receiver identities for either source kind |

DB CHECK enforces source XOR: (NORMAL_HANDOFF AND handoff non-null AND resolution null) OR (OPERATIONS_RECONCILIATION AND handoff null AND resolution non-null). OneToOne/unique references enforce one Transfer per source. Existing per-Shipment sequence and predecessor constraints remain.

### Handoff / Case / Resolution
- Handoff statuses: PENDING, REVIEW_REQUIRED, COMPLETED, RESOLVED. COMPLETED + completed_at is normal bilateral handoff only; RESOLVED + resolved_at is Operations disposition only. Distinct timestamps prevent semantic overloading.
- One Case per exact REVIEW_REQUIRED Handoff; same Shipment ID is trigger-verified. Case OPEN until exactly one immutable Resolution closes it.
- Resolution outcomes: KEEP_CURRENT_HOLDER or TRANSFER_TO_NAMED_RECEIVER. The latter can name only the receiving Assignment/Courier already captured by the immutable Handoff; the Assignment must remain eligible and include the exact Shipment in its sealed manifest.
- KEEP_CURRENT_HOLDER: RESOLVED Handoff, closed Case, no Transfer row. The last Transfer/root holder remains current.
- TRANSFER_TO_NAMED_RECEIVER: RESOLVED Handoff, closed Case, exactly one OPERATIONS_RECONCILIATION Transfer with the same Shipment, predecessor, releasing holder/Assignment and exact named receiving Assignment/Courier.

### Commit-time invariants
Use PostgreSQL DEFERRABLE INITIALLY DEFERRED constraint triggers alongside—not instead of—the existing BEFORE guards. At commit verify: NORMAL Transfer ↔ COMPLETED Handoff; Operations Transfer ↔ closed Case + Resolution(TRANSFER_TO_NAMED_RECEIVER) + RESOLVED Handoff; KEEP resolution ↔ RESOLVED Handoff + zero Transfer; transfer count and source XOR; same-Shipment and exact Handoff/Case/Resolution/Assignment identities; exact predecessor and sequence continuity. Also reject PENDING/REVIEW_REQUIRED Handoff with a committed Transfer and terminal Handoff without its required source. Application service performs authorization; DB triggers enforce relational integrity only.

### Unified lineage
Current holder is the root ShipmentCustody holder when no Transfer exists, otherwise the destination Courier/Assignment of the highest-sequence Transfer, regardless of source_kind. Assignment lineage includes root Assignment and both Assignment endpoints of every Transfer. No parallel Operations holder projection is allowed. Both transition paths lock Shipment first and revalidate latest predecessor/current holder under that lock.

### Migration
Migration 0014 introduced CourierCustodyTransfer; all existing rows are ordinary handoffs. Add source_kind default NORMAL_HANDOFF and nullable Resolution source; relax Handoff FK nullability; add exact-source CHECK/uniqueness; add RESOLVED/resolved_at and deferred trigger functions. Preserve every existing row ID, sequence, predecessor, Handoff, Shipment and Assignment. ShipmentCustody remains genesis. Exact DDL/trigger SQL remains unapproved until PostgreSQL source qualification.



## LOG-822 — OP-18 Case-entry and evidence-access physical requirements (not frozen)

### Sole REVIEW_REQUIRED entry
Current source has no qualified Operations Case-opening command. The conflicting-assertion branch updates Handoff then raises inside an atomic transaction, rolling back the status change; current tests set REVIEW_REQUIRED directly. Ordinary model save and existing PostgreSQL guard permit an unpaired PENDING -> REVIEW_REQUIRED transition. Replace this with one authorized command:
- `open_custody_reconciliation_case(actor, handoff_reference, reason_code, reason)`
- lock Shipment first, then Handoff; revalidate PENDING state and current holder/predecessor.
- require active Operations membership and `custody.case.open` (proposed Admin/Supervisor).
- create exactly one immutable Case with opener, reason code/narrative and opened_at; update Handoff to REVIEW_REQUIRED in the same transaction.
- deferred DB constraint: REVIEW_REQUIRED Handoff iff exactly one OPEN Case exists for the same Handoff/Shipment; no Case may exist for PENDING or terminal Handoff. Case/Handoff/Shipment references must agree.
- no direct status mutation from ordinary application code. Failed Case creation leaves Handoff PENDING. This is a bounded V1 command, not a workflow engine.

Suggested reason codes: CONFLICTING_CUSTODY_CLAIM, PHYSICAL_HANDOFF_DISPUTE, LINEAGE_OR_ASSIGNMENT_MISMATCH, OPERATIONS_INTERVENTION. Require a human-readable reason; preserve exact actor/time provenance.

### OP-18 permission mapping (proposed, existing roles only)
| Permission | LOGISTICS_ADMIN | DISPATCH_SUPERVISOR | DISPATCH_OPERATOR | LOGISTICS_AUDITOR |
|---|---|---|---|---|
| custody.case.open | yes | yes | no | no |
| custody.evidence.record | yes | yes | no | no |
| custody.case.resolve | yes | no | no | no |
| custody.evidence.read | yes | scoped | no | read-only |
| custody.retention.manage | yes | no | no | no |

The resolver must be active and distinct from opener and every evidence recorder. Physical inspection remains restricted to physically present active Supervisor/Admin, self-attributed with observed_at. The table is a design proposal; existing source has no OP-18 permission keys.

### Private evidence capability boundary
MediaAsset remains catalog/store media only; it normalizes derivatives and requires rights review. PrivateMediaStorage is only a private filesystem backend and does not itself authorize reads. Add separate PrivateEvidenceAsset/AccessEvent capability in the same media_assets app:
- byte-preserving JPEG/PNG/WebP original; SHA-256, detected MIME, size/dimensions; reject animation; no derivative and no rights workflow.
- private stream endpoint/service requires case authorization from Logistics and records each successful read in append-only access audit; no public URL/path/key.
- Logistics owns Case/Evidence admissibility and stores only opaque asset UUID + digest snapshot.
- PENDING intent -> write -> verify -> READY; retry-safe compensation/reconciliation for orphan PENDING records. Never garbage-collect READY referenced evidence.
- controlled deletion only after closed + 180 days + no active Hold + no active reference + explicit Admin authorization/reason/audit; no automatic deletion in V1.

These requirements supplement LOG-821 and remain unfrozen. No model/migration/API is authorized.


## LOG-823 — OP-18 closed state and transition matrix (proposal; not frozen)

| Aggregate / record | State | Allowed transition | Sole command / write set |
|---|---|---|---|
| CourierCustodyHandoff | PENDING | COMPLETED | Normal assertion command; exact RELEASE + RECEIPT, one NORMAL_HANDOFF Transfer, completion timestamp, all in one transaction |
| CourierCustodyHandoff | PENDING | REVIEW_REQUIRED | `open_custody_reconciliation_case`; one OPEN Case + Handoff state change in one transaction |
| CourierCustodyHandoff | REVIEW_REQUIRED | RESOLVED | Operations resolution command; one Resolution + Case CLOSED + Handoff terminal state, plus zero or one Operations Transfer according to outcome |
| CourierCustodyHandoff | COMPLETED / RESOLVED | none | Terminal; immutable state |
| CustodyReconciliationCase | OPEN | CLOSED | Only with its unique immutable Resolution in the same transaction |
| CustodyReconciliationResolution | absent | created once | Only by active authorized Admin resolver, distinct from opener and all evidence recorders; immutable thereafter |
| CourierCustodyTransfer | absent | append once | Normal completion or Operations transfer outcome only; immutable; shared sequence ledger |

### Outcome cardinality
- `KEEP_CURRENT_HOLDER`: exactly one Resolution, Case CLOSED, Handoff RESOLVED, zero Operations Transfer; holder and sequence unchanged.
- `TRANSFER_TO_NAMED_RECEIVER`: exactly one Resolution, Case CLOSED, Handoff RESOLVED, exactly one Operations Transfer to the exact receiver Assignment/Courier already named by the Handoff.
- Normal completion: exactly one NORMAL_HANDOFF Transfer and both independently authenticated assertions. `COMPLETED` is never used for Operations reconciliation.
- No Case or Resolution may exist for a PENDING, COMPLETED or otherwise non-REVIEW_REQUIRED Handoff. No Transfer may commit against PENDING or REVIEW_REQUIRED.

### Transaction and lock protocol (proposal)
Every command locks Shipment first. Stable subsequent order: Handoff; Case if present; root ShipmentCustody and current/latest Transfer lineage; relevant MissionAssignments sorted by primary key; then assertion, evidence and Resolution rows in stable primary-key order. Revalidate current holder, predecessor/sequence, assignment membership/eligibility, Case state, and separation-of-duties after locks. Keep external storage/network operations outside the DB transaction. Any failure rolls back the complete logical write set.

### Deferred constraints
Retain existing BEFORE guards and add deferred commit-time checks in both directions. Validate exact source XOR, source-to-terminal-state pairing, Case/Handoff/Shipment binding, assertion cardinality and identity, Resolution outcome/Transfer cardinality, named receiver, predecessor and sequence. These are relational integrity constraints; application services still own authentication and permission checks. Exact SQL and trigger event/order remain OPEN.

### Source compatibility note
Current code does not implement Case or Resolution. Existing Handoff enum lacks RESOLVED; model and migration-0015 guard permit unpaired PENDING → REVIEW_REQUIRED. Normal assertion service currently attempts a conflicting status write then raises inside `transaction.atomic`, so the write rolls back; its ordinary success path creates the Transfer and marks Handoff COMPLETED in one transaction. The proposed state machine is therefore a target contract, not current runtime behavior.


## LOG-824 — Deferred PostgreSQL integrity contract (proposal; not frozen)

### Trigger coverage and evaluation
Create row-level PostgreSQL constraint triggers using `AFTER ... FOR EACH ROW DEFERRABLE INITIALLY DEFERRED`. Cover Handoff INSERT/UPDATE, Assertion INSERT, Transfer INSERT, and later Case/Resolution INSERT/UPDATE; include defensive UPDATE/DELETE events where relevant. Existing BEFORE triggers remain responsible for immediate append-only and row-local checks. Deferred functions query final persisted rows by stable IDs at trigger execution; they must not rely on the queued event's stale NEW/OLD state. Each event resolves its affected Handoff ID; an Operations Transfer resolves through Resolution → Case → Handoff. References should be immutable; if a reference can change, validate both old and new aggregate IDs.

### Aggregate final-state rules
| Handoff state | Required final rows | Forbidden final rows |
|---|---|---|
| PENDING | none beyond Handoff; zero Transfer, Case, Resolution | any source Transfer, Case or Resolution |
| REVIEW_REQUIRED | exactly one OPEN Case with exact Handoff + Shipment | Transfer, Resolution, second Case |
| COMPLETED | exactly one NORMAL_HANDOFF Transfer; one exact RELEASE + one exact RECEIPT; completed_at | Case, Resolution, Operations Transfer |
| RESOLVED | exactly one CLOSED Case + one Resolution; resolved_at | normal Transfer; outcome-inconsistent Operations Transfer |

For RESOLVED outcomes: KEEP_CURRENT_HOLDER requires zero Operations Transfers and unchanged holder/sequence; TRANSFER_TO_NAMED_RECEIVER requires exactly one Operations Transfer to the exact receiver Assignment/Courier in the immutable Handoff. A Transfer must always have exactly one source; source-specific unique constraints prevent duplicate Transfer per Handoff or Resolution. Count Transfers by their source FK, never by Shipment alone, because a Shipment has a legitimate historical chain.

### Local constraints versus cross-row constraints
- CHECK: source discriminator XOR, positive sequence, exact predecessor-column XOR, non-null/shape rules.
- UNIQUE / OneToOne: per-Shipment sequence, one Transfer per source, one Case per Handoff, one Resolution per Case, one successor per predecessor.
- FK / PROTECT: same-table references and deletion protection.
- Immediate BEFORE triggers: append-only identity and row-local source/actor/assignment checks.
- Deferred constraint triggers: final state/cardinality across Handoff, assertions, Case, Resolution and Transfer; exact Shipment binding; terminal source/outcome pairing; no orphan or split aggregate.

Use explicit `IS DISTINCT FROM` and explicit counts to avoid NULL/three-valued-logic bypasses. Deferred triggers should be safe to run repeatedly and in any queued order; each must re-query the final aggregate. Ensure a later mutation after `SET CONSTRAINTS ... IMMEDIATE` queues another validation event and is rejected if it makes the final state invalid.

### Concurrency boundary
The service contract locks Shipment before child rows. This is not currently guaranteed for arbitrary direct UPDATE statements: PostgreSQL locks the target Handoff row before its row-level BEFORE trigger runs. Deferred constraints prove relational validity at commit but do not alone serialize competing raw writers. Before freeze, define DB roles/privileges or another proven serialization boundary and test two concurrent direct-SQL transactions against one Shipment. Deadlock/serialization failure may preserve integrity, but must not be misreported as proof of deterministic single-winner behavior.

### Current-source gap
Migration 0015 contains immediate BEFORE triggers only; no deferred constraint triggers. A valid Transfer can be inserted while its Handoff is PENDING and committed without the service's subsequent COMPLETED update. Current PENDING → REVIEW_REQUIRED also lacks a Case. This proposal closes those gaps only after the future Case/Resolution schema and trigger SQL are implemented and tested.


## LOG-825 — Database command boundary (proposal; not frozen)

### Roles and grants
- `pinmarket_owner`: NOLOGIN owner of protected objects and schemas.
- `pinmarket_migrator`: separate migration identity with only required ability to SET ROLE owner; never used by web/worker Runtime.
- `pinmarket_runtime`: normal Django runtime; no owner/verifier/migrator membership, no schema CREATE, no DDL. For OP-18 tables, no direct INSERT/UPDATE/DELETE/TRUNCATE.
- `pinmarket_verifier`: NOLOGIN owner of private verifier/key state and narrowly scoped command functions; never assumed by Runtime.
- Runtime receives only required SELECT grants on custody records. Read grants are not write authority and do not bypass API/private-evidence authorization.

### OP-18 command entrypoints
Expose only domain-specific SECURITY DEFINER functions, not generic write helpers:
- `custody_initiate_handoff`
- `custody_record_assertion`
- `custody_open_reconciliation_case`
- `custody_record_evidence_reference`
- `custody_resolve_reconciliation_case`
- `custody_set_legal_hold` / `custody_release_legal_hold`
- `custody_authorize_evidence_deletion` (only after retention and no-reference checks)

Each command verifies a canonical, versioned, short-lived signed envelope, unique command ID, replay protection, actor active state, exact permission/role and immutable target references. The caller cannot authorize itself by supplying an actor ID, role name or mutable session GUC. Exact envelope fields, signing algorithm, key custody and DB-side permission query remain OPEN.

### Transaction and serialization
Each function locks the Shipment row first, then locks required aggregate rows in the LOG-823 stable order, revalidates state/holder/assignment and performs the entire logical write set in one transaction. No application-side direct writes to protected OP-18 tables. This prevents untrusted Runtime SQL from taking a child-row lock before Shipment because direct table DML is denied; competing function calls serialize on the Shipment lock. Deferred aggregate triggers still recheck final state at commit.

### Security-definer hardening
Use a dedicated non-login function owner; fixed safe `search_path` (prefer `pg_catalog` plus explicitly trusted schemas); schema-qualify all objects; revoke EXECUTE from PUBLIC; grant EXECUTE only to Runtime; ensure Runtime cannot create objects in any searched schema or SET ROLE to owner/verifier; keep signing material in a private schema inaccessible to Runtime. Functions must reject expired, malformed, mismatched and replayed envelopes.

### Boundaries and caveats
The signer and database superuser remain trust roots. A signed envelope is not safe if the signing key is directly available to arbitrary SQL under the Runtime connection or if a mutable caller-set GUC can impersonate the verifier. The existing disposable Catalog proof is not an OP-18 implementation and cannot be copied verbatim. Do not revoke unrelated Logistics/Orders/Stores DML as part of this bounded change. Exact read grants and private-evidence read authorization remain separate.

This is a proposed boundary only; exact function/payload design, key management, role bootstrap and PostgreSQL concurrency proof remain open.


## LOG-826 — Proposed Logistics command envelope and payload contract (not frozen)

### Envelope v1
- Domain separator: 8-byte ASCII `PMLOGSGN`; independent from Catalog `PMCATSGN`.
- Version: unsigned 16-bit = 1; algorithm: unsigned 8-bit = Ed25519.
- Key ID: ASCII, length-prefixed, 1..64 bytes.
- Operation: unsigned 16-bit closed Logistics registry.
- issued_at / expires_at: signed 64-bit Unix microseconds; candidate maximum lifetime 300 seconds; candidate future skew 30 seconds; DB clock authoritative.
- command_id: non-zero UUID; nonce: 16 cryptographically random non-zero bytes.
- actor_type: USER only in V1; actor_id: positive Accounts user ID.
- shipment_id: positive Shipment aggregate ID.
- correlation_id: non-zero UUID.
- payload_schema_version: non-zero unsigned 16-bit; payload length unsigned 32-bit; payload is exact typed bytes.
- Signature: detached 64-byte Ed25519 signature over every envelope byte, including prefix and payload.
- Network byte order; UUID RFC 4122 byte order; no padding, optional fields, duplicate fields or trailing bytes. Reject unknown codes/versions and malformed or oversized input. Operation payloads use fixed binary layouts and bounded UTF-8 NFC text; not generic JSON.

### Operation registry and actor rules
| Code | Operation | Principal authorization |
|---|---|---|
| 1 | HANDOFF_INITIATE | Current Custody-holder Courier |
| 2 | HANDOFF_ASSERTION_RECORD | Exact releasing or receiving Courier |
| 3 | RECONCILIATION_CASE_OPEN | Admin or Supervisor, `custody.case.open` |
| 4 | RECONCILIATION_EVIDENCE_ATTACH | Admin or Supervisor, `custody.evidence.record` |
| 5 | PHYSICAL_INSPECTION_RECORD | Active Admin or Supervisor, self-attributed physical inspection |
| 6 | RECONCILIATION_CASE_RESOLVE | Admin only, `custody.case.resolve` |
| 7 | LEGAL_HOLD_CHANGE | Admin only, `custody.retention.manage` |
| 8 | EVIDENCE_DELETE_AUTHORIZE | Admin only, `custody.retention.manage` |

All actors are Accounts users. DB verifies active user and current membership/role at command consumption time. The role/permission is never accepted from payload or header. Courier actor ID must match the exact Courier principal reference in the immutable handoff/assignment. Resolver must differ from Case opener and all evidence recorders. No SYSTEM actor or auto-purge command in V1.

### Payload v1 logical shapes
- HANDOFF_INITIATE: handoff reference + receiving Assignment reference.
- HANDOFF_ASSERTION_RECORD: handoff reference + RELEASE/RECEIPT enum.
- RECONCILIATION_CASE_OPEN: handoff reference + reason-code enum + bounded narrative.
- RECONCILIATION_EVIDENCE_ATTACH: Case reference + opaque READY private-asset UUID + SHA-256 digest snapshot + evidence-kind enum.
- PHYSICAL_INSPECTION_RECORD: Case reference + observed_at + bounded inspection result/attestation.
- RECONCILIATION_CASE_RESOLVE: Case reference + KEEP_CURRENT_HOLDER / TRANSFER_TO_NAMED_RECEIVER enum + receiver Assignment only for the latter.
- LEGAL_HOLD_CHANGE: Case/evidence scope + SET/RELEASE enum + mandatory reason.
- EVIDENCE_DELETE_AUTHORIZE: evidence reference + mandatory reason; requires closed Case, 180-day minimum, no Legal Hold and no active reference. MediaAssets performs byte deletion separately after authorization is committed.

No public Transfer-append payload exists. Normal Transfer is derived from the second exact bilateral assertion; Operations Transfer is derived from Resolution. Private evidence bytes are not embedded in the command.

### Replay ledger
Verifier-owned append-only ledger: command_id PK; SHA-256 exact-envelope digest; globally unique nonce; key ID; operation code; typed durable outcome; created_at. Exact same command bytes return the original outcome. Same command ID with different bytes fails. Nonce reuse with another command fails. Reservation and domain write share one transaction; failed transaction rolls back reservation and a retry is revalidated against current permissions, aggregate state and expiry.

### PostgreSQL API / lock sequence
Runtime may execute only `logistics_security.consume_signed_command(bytea, bytea)`. Internal key policy, parser, operation functions, replay tables and Audit helpers remain inaccessible. The verifier verifies signature/key/time, handles the replay gate, locks Shipment first among domain rows, then Handoff/Custody, Case/Resolution, Assignment and evidence references in stable order, and commits the complete operation plus typed outcome atomically. Deferred constraints remain defense-in-depth.

The public-key registry supports PENDING/ACTIVE/RETIRING/REVOKED lifecycle; key identity/public material/validity bounds are immutable. Verification locks key row FOR SHARE through the transaction. Private seed is process-held outside DB; public keys are verifier-owned and inaccessible to Runtime.

This is a proposal; exact field sizes, reason-code registry, key bootstrap/rotation runbook, replay retention and MediaAssets READY reference verification remain open.

## LOG-827 — OP-18 command identity, payload and transaction data requirements

Logical refinement only; no physical model or migration approved.

### Command identity and replay
Verifier-owned ledger keyed by non-zero command UUID stores exact-envelope SHA-256, globally unique nonce, key ID, operation, actor USER ID, Shipment ID, correlation UUID, typed outcome/resource reference and committed time. Same UUID/same bytes returns prior minimal outcome; same UUID/different bytes and nonce reuse fail. Failed transaction rolls reservation back. Current key policy and actor authorization are checked before disclosing committed replay outcome.

### Corrected payload references
- HANDOFF_INITIATE: receiving Assignment UUID; generated Handoff UUID is returned in durable outcome.
- HANDOFF_ASSERTION_RECORD: Handoff UUID + RELEASE/RECEIPT.
- RECONCILIATION_CASE_OPEN: Handoff UUID + closed reason code + bounded narrative.
- PHYSICAL_INSPECTION_RECORD: Case UUID + observed_at + bounded findings; creates immutable inspection Evidence UUID.
- RECONCILIATION_EVIDENCE_ATTACH: Case UUID + exact inspection Evidence UUID + opaque READY asset UUID + SHA-256 snapshot.
- RECONCILIATION_CASE_RESOLVE: Case UUID + KEEP_CURRENT_HOLDER / TRANSFER_TO_NAMED_RECEIVER; receiver Assignment UUID only for latter and must equal Handoff's named receiver.
- LEGAL_HOLD_CHANGE: Case UUID + SET/RELEASE + mandatory reason; Case-level Hold protects all Case Evidence.
- EVIDENCE_DELETE_AUTHORIZE: Evidence UUID + mandatory reason; authorization only, not proof bytes deleted.

Use public UUID references in payload and positive internal Shipment DB ID in signed header. No arbitrary JSON, role, permission, Courier override, raw bytes, storage key or public URL.

### Authorization and evidence records
Existing LogisticsOperationsMembership remains role source. Proposed permissions: custody.case.open, custody.evidence.record, custody.evidence.read, custody.case.resolve, custody.retention.manage. Inspection is self-attributed to active physically present Admin/Supervisor; Evidence recorder cannot resolve. Resolver differs from Case opener and all Evidence recorders.

Retention append-only events HOLD_PLACED/HOLD_RELEASED and DELETE_AUTHORIZED/FILE_DELETED preserve actor/time/reason. No unaudited mutable is_on_hold flag or automatic purge. Authorization is not equivalent to completed byte deletion.

### Canonical row-lock order
After key/user/membership verification and replay reservation: affected Shipment rows sorted by PK → Mission → Handoff → Case → root ShipmentCustody/latest Transfer lineage → MissionAssignments sorted by PK → Assertion/Evidence/Resolution/retention rows sorted by PK → private asset metadata. Shipment is first domain lock. External file I/O is outside transaction.

Assignment closure currently violates this order and its root-Custody check ignores later Transfer lineage. Correct/test these source defects before physical implementation. Exact physical fields, indexes, deferred triggers, deletion/Hold linearization and payload byte widths remain open.

## LOG-828 — Assignment closure and canonical current-holder projection

No physical schema change is introduced. The current-holder projection used by Assignment closure is now explicitly:

- If no root ShipmentCustody exists: there is no confirmed Courier Custody holder.
- If no CourierCustodyTransfer exists: current Assignment is ShipmentCustody.assignment_id.
- Otherwise: current Assignment is the receiver Assignment of the highest per-Shipment Transfer sequence (sequence is unique per Shipment).

A prior Assignment is considered to have relinquished Custody only when it is the root Assignment or a Transfer releasing Assignment in that Shipment's immutable lineage, and the latest holder is a different Assignment. A prior Assignment's historical PickupAttempt/root row does not override a later Transfer. Any manifest Shipment whose current Assignment is the closing Assignment prevents closure.

All manifest Shipment IDs are sorted by PK and locked before Mission/Assignment. The closure query uses a correlated latest-Transfer projection; no new mutable current-holder column or denormalized state is introduced.

Dispatch, Pickup and Orders revocation consumers now acquire the same Shipment-first aggregate lock before their Mission/Offer/Assignment/PickupAttempt writes. No migration or model changes were made.

The future OP-18 physical model remains separate: unified source-discriminated Transfer/Resolution lineage, Case, Evidence, Resolution, append-only Retention events, private evidence asset reference and replay ledger still require Physical Design Freeze. The proposed deletion boundary DELETING and Assignment eligibility rules remain owner-review items.

**CI PASSED:** Logistics Validation #99 (run 47003431299) — 112 Logistics tests; Orders Logistics Focused Validation #171 (run 47003431289) — 166 focused Orders/Shipment tests. Django configuration and migration-consistency checks passed in the Logistics workflow. These are the exact scopes run; this is not a claim that the entire repository test suite ran.

## LOG-829 — Recovery serialization, Assignment eligibility and retention state qualifications

No physical schema change is introduced in this stage.

### Recovery lock set
A recovery touching sibling Inbox events must acquire its full event lock set before any Shipment/domain lock:
1. Candidate OrdersFulfillmentInboxEvent rows sorted by PK, including trigger.
2. All Shipment rows in the exact sealed Assignment manifest sorted by PK.
3. Mission rows sorted by PK.
4. Assignment rows sorted by PK.
5. PickupAttempt and Store/Courier supporting evidence rows sorted by PK.
6. Recovery audit rows and event state updates, all in the same transaction.

Discovery reads before step 1 are hints only. Revalidate exact event source identity, current status, sealed-manifest revision and audit absence after acquiring locks. Never expand the Inbox lock set after acquiring Shipment/domain locks. Late sibling events remain pending for another recovery pass.

### Assignment/Handoff state predicates
- Handoff initiation: current holder Assignment ACCEPTED/ACTIVE; receiver Assignment ACCEPTED/ACTIVE; exact Shipment in both sealed manifests.
- Pending source may transition to CLOSING after requesting closure and still submit its exact RELEASE. CLOSING is not a physical custody release.
- At RECEIPT/normal Transfer commit: receiver must remain ACCEPTED/ACTIVE, active Accounts principal and exact sealed-manifest member. Otherwise no Transfer.
- At Operations TRANSFER_TO_NAMED_RECEIVER resolution: recheck the same receiver predicates. KEEP_CURRENT_HOLDER does not require receiver eligibility.
- A predecessor mismatch or invalid receiver must not create an unpaired durable REVIEW_REQUIRED state. In OP-18, only the authorized Case-opening command may atomically create Case and move Handoff to REVIEW_REQUIRED.

### Retention/deletion lifecycle proposal
LOG-817 policy fields/events remain: Case open retention; closed_at + 180 days minimum; append-only Hold SET/RELEASE actor/time/reason; explicit manager authorization; no auto purge. DELETE_PENDING is cancellable. A worker's separately committed deletion-claim event is proposed as the point of no return, after rechecking Case, Evidence, Hold and reference state under the shared Case → Evidence → asset lock order. Physical deletion and FILE_DELETED acknowledgement are separate idempotent steps. Whether a new Hold must be rejected after claim is an owner decision, not a schema fact.

No deletion-state table, PrivateEvidenceAsset table or Case/Evidence model was created. Existing Catalog MediaAsset schema is not reused.

## LOG-830 — Runtime state predicates implemented; physical schema unchanged

No migration or physical schema change was introduced.

Runtime predicates now enforce source CLOSING semantics, receiver ACCEPTED/ACTIVE plus exact sealed-manifest membership at Transfer commit, and fail-closed predecessor mismatch. Recovery Inbox candidates are fixed and locked as one sorted set before Shipment/domain locks.

The OP-18 Case/Evidence/Resolution/Retention physical schema is still not frozen. Legal Hold deletion-claim cutoff remains an owner decision.

## LOG-831 — Runtime lock-order proof added; physical schema unchanged

No migration or physical schema change was introduced.

The recovery lock protocol now has a dedicated deterministic lock-set helper and a PostgreSQL TransactionTestCase exercising concurrent access through two database connections. The invariant is that every recovery transaction acquires the candidate Inbox set in ascending PK order regardless of discovery/input order.

OP-18 physical schema remains unfrozen.


## LOG-832 — Recovery/Handoff lock-order audit and CI qualification gate (2026-12-03)

**Source audit completed; no new code/schema/migration change in this slice.**

### Lock-order audit result

Reviewed the current implementation paths for:
- `logistics/integrations/recovery.py`
- `logistics/integrations/consumer.py`
- `logistics/missions/assignment_services.py`
- `logistics/pickup/handoff_services.py`

The qualified common domain order remains **Shipment → Mission → Assignment → Pickup/evidence**, with deterministic ascending PK ordering for multi-row sets. The recovery path intentionally adds a complete deterministic **Inbox-event set lock before the domain aggregate** because sibling Inbox rows are part of its cross-event serialization boundary. The audit did not identify a new cross-path lock inversion in the reviewed code.

The recovery helper now locks the complete candidate Inbox set in ascending PK order; the subsequent Shipment/Mission/Assignment/Pickup/evidence acquisition follows the established order. Late sibling events are deliberately left for a subsequent recovery pass rather than being locked after the domain lock set.

Handoff paths lock Shipment before Assignment state used for completion. Assignment lifecycle paths lock the complete sealed-manifest Shipment set before Mission/Assignment. Re-entry into the same Shipment lock inside an already-held transaction is intentional and does not create a cross-transaction inversion.

### CI qualification

GitHub Actions was queried for the exact current documentation HEAD:
`1f675d38cd53580a31daebbba256ec327a47a898`.

No push workflow run was observable for that exact commit at this review point. Therefore **CI PASS is not claimed**. The PostgreSQL two-connection regression added in LOG-831 remains an unverified CI gate until GitHub executes/reports it.

### Remaining OP-18 gate

The Legal Hold versus committed deletion-claim cutoff remains an owner-policy decision and is **not implemented**. Physical Design Freeze therefore remains **NO**, and Implementation Authorization remains **NO-GO**.

### Next bounded action

Wait for/observe CI on the exact tested code HEAD. If CI is green, perform the final OP-18 physical-design package review covering deferred PostgreSQL constraints, command trust boundary, permission/separation-of-duties, evidence access/retention and adversarial concurrency proof. No implementation beyond already-authorized bounded corrections is implied by this audit.


## LOG-833 — CI trigger qualification and final lock-order gate (2026-12-03)

The lock-order audit from LOG-832 remains clean. No new application code or database schema change was required.

### CI trigger qualification

The current `main` history after the tested code HEAD `90d08b5556312c897a8ecac517500fc697cc1c0c` consists of documentation commits plus the CI workflow-path correction in LOG-833. The previous root-document commits did not trigger the Logistics validation workflow because the workflow path filter did not include the root architecture/status documents.

LOG-833 corrected that workflow path filter so changes to the nine root release-gate documents trigger the same PostgreSQL-backed Logistics validation workflow.

**CI PASS is still not claimed at this exact documentation update point.** GitHub Actions must execute the newly triggered run and report its result before the PostgreSQL concurrency gate is considered qualified.

### Design conclusion

The Recovery/Handoff lock-order audit has no newly identified inversion. The remaining work is therefore verification/qualification rather than another speculative concurrency redesign.

Physical Design Freeze remains **NO** until:
1. the PostgreSQL validation workflow reports green for the current release-gate state; and
2. the unresolved Legal Hold/deletion-claim policy receives the owner's final decision.

Implementation Authorization remains **NO-GO** until that freeze gate is explicitly closed.


## LOG-834 — Data-model verification note (2026-12-03)

No data model or migration change was required. The Recovery defect was a query-key mismatch between Inbox shipment_reference (public immutable reference) and manifest shipment_id (internal relational PK). Recovery now resolves the Shipment reference first and uses its PK for manifest lookup. The Handoff regression closes the receiving Assignment through the existing lifecycle service; it does not add or bypass a status transition.

No schema changes or migrations were introduced. CI for the repaired code is pending.

## LOG-834 CI verification boundary (2026-12-03)

The Recovery/Handoff corrections documented for LOG-834 are verified on exact main HEAD `4ed2e2884ac125b260282b4efe7fa5e6e4c109a9` by Logistics Validation #127 (run `47009329075`): 115 Logistics tests passed, including the PostgreSQL two-connection recovery lock-order regression; Django configuration and migration consistency checks also passed on PostgreSQL 18.6 + PostGIS. This is verification evidence only. It does not alter the logical architecture, data model, cross-domain ownership, OP-18 policy, or authorize OP-18 implementation; Full Suite and Production qualification remain unclaimed.


## OP-18 owner decision and CI verification update — 2026-12-03

## Latest owner decision and CI — 2026-12-03

OP-18 Legal Hold/deletion-claim cutoff is now **OWNER-APPROVED**: committed `DELETE_CLAIMED` is the V1 point of no return; a Hold committed before it blocks deletion, while a new Hold after it is rejected and audited. The claim is permitted only after retention, no-Hold/no-reference and explicit managerial-authorization checks. External byte deletion is outside DB locks, idempotent/retryable, and confirmed separately by `FILE_DELETED`. LOG-817's 180-day minimum, open-Case retention, managerial authorization and no-auto-purge policy remain unchanged. This decision does not grant implementation authorization.

Logistics Validation #128 passed on HEAD `8feb5e43793e959d1630808cd651727e163e1f57`: 115 tests (49.789s), Django configuration and migration consistency checks, PostgreSQL 18.6 + PostGIS. Run `47011303151`, job `143929574152`. Logistics-only validation; no Full Suite/Production claim. OP-18 Physical Design Freeze remains **NO** pending final physical-design proof; Implementation Authorization remains **NO-GO**.


## OP-18 LOG-835 source-audit status (2026-12-03)

Read-only audit confirms OP-18 remains design-only: no Case/Evidence/Resolution/Hold/PrivateEvidenceAsset, no custody.* permissions, no Logistics command key/replay ledger, and no Runtime DML isolation. Migration 0015 contains immediate BEFORE guards only, not deferred commit-time source/state symmetry. Existing Handoff ORM paths do not yet conform to the proposed common lock order: initiation locks Shipment → Handoff idempotency → Custody lineage → Assignment; assertion locks Shipment → Handoff → Assertion row → Assignment/Transfer; neither explicitly locks Mission. This is a conformance gap/potential inversion surface, not a reproduced deadlock.

The approved DELETE_CLAIMED cutoff stands. The shared lock/recheck protocol must cover Case, all in-scope Evidence, and private-asset metadata across Hold, attach/detach, closure, authorization, claim and acknowledgement. External deletion remains idempotent and outside DB locks; FILE_DELETED requires positive confirmation. Access policy remains a proposal pending owner approval: Admin all, Auditor read-only all, Supervisor opener/recorder only, Operator denied; failed read-audit append fails closed.

Freeze blockers: unified lock protocol and Assignment closure integration; deferred PostgreSQL final-state constraints; owner approval of Evidence read scope; Logistics key/replay/DB-role lifecycle; private evidence worker/outbox/backup recovery; Logistics-specific PostgreSQL 18 adversarial proof. No implementation or tests were run. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## OP-18 owner decision — Evidence access policy (2026-12-03)

**OWNER APPROVED.** The owner approved the following least-privilege V1 policy:
- `LOGISTICS_ADMIN`: may read all OP-18 Case Evidence; mutations remain limited to explicit command permissions.
- `LOGISTICS_AUDITOR`: read-only access to all Evidence and associated audit records.
- `DISPATCH_SUPERVISOR`: may read Evidence only for Cases they opened or for which they recorded immutable Evidence/inspection; no separate Case-assignment subsystem is introduced in V1.
- `DISPATCH_OPERATOR`: no OP-18 Evidence read or write access.

Every Evidence access attempt must be access-audited. If the audit append fails, access fails closed before any bytes are returned. This is an owner-approved policy decision, not an implemented capability or a Freeze/Implementation authorization.


## CI #130 result (2026-12-03)

Workflow run #130: [Logistics app checks](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47012259398), run ID `47012259398`, job ID `143932851688`, commit `bdc0f9cb34f21931ff6a2393a42150d2b423b016`. Result: **completed / success**. Python 3.14.10; PostgreSQL 18.6 with PostGIS 3.6; Django configuration check PASS; migration consistency check PASS; Logistics test suite **115 tests, OK, 36.789s**. The suite includes the existing competing-handoff, concurrent RELEASE/RECEIPT, idempotent assertion replay, and PostgreSQL two-connection recovery lock-order tests. CI emitted expected database error log entries from negative-path guard tests; the test suite passed. This is the existing Logistics app validation workflow, not OP-18 feature qualification, not a full-platform suite, and not Production/Pilot qualification. No OP-18 code was introduced by this documentation-only change.

## LOG-837 — Custody/Assignment lock-graph source audit (2026-12-03)

**Scope:** read-only audit of the current `main` source at `1fb265d60ee6cb1b30c61ee6beabe495ebc925e5`; no application code, migration, SQL, API, or tests were changed or executed in this stage.

**Confirmed existing paths:** Pickup and Assignment closure/request paths use ascending Shipment PKs, then Mission, then Assignment. Dispatch offer issue/accept uses Shipment(s) then Mission then Offer/Assignment. The Store handover writer has its own order (Order → VendorOrder → Store → Fulfillment Authorization → Readiness/Nomination → StorePackageHandover); the Logistics receipt path reaches the Store handover only after Shipment → Mission → Assignment → PickupAttempt. The inspected Store writer does not lock Logistics Shipment/Mission/Assignment rows, so no reverse edge was found in that pair of paths.

**Custody-path divergences:** Handoff initiation locks Shipment, then idempotency/Handoff and Custody lineage, and only later the receiving Assignment; it does not explicitly lock the involved Mission rows. Assertion recording locks Shipment and Handoff before its replay/assertion rows; its completion helper then locks source/receiver Assignments and the latest Transfer. In addition, `ShipmentCustody.select_for_update().select_related("assignment")` and Handoff `select_for_update()` queries joined to Assignment/Custody can implicitly lock joined rows unless lock targets are scoped. Thus the effective lock set/order is broader and less explicit than the source line order suggests. This is a lock-order conformance gap, not a reproduced deadlock.

**Recommended common domain order (design proposal, not yet implementation authorization):** (1) for privileged Operations commands only, lock and re-check the authenticated Accounts User and its Logistics Operations Membership before domain locks; (2) lock all involved Shipment rows in ascending PK order; (3) all involved Mission rows in ascending PK order; (4) all involved Assignment rows in ascending PK order; (5) PickupAttempt/Receipt and any Store-side handover row required by that command, in the existing scoped order; (6) Custody root and existing Transfer lineage rows in deterministic order; (7) Handoff rows; (8) assertion and OP-18 Case/Resolution/Retention rows; (9) private-evidence asset metadata rows. For initial Pickup, create the root Custody only after its PickupAttempt, Store handover and CourierReceipt prerequisites have been locked/validated; for a Courier-to-Courier Handoff, lock the existing Custody/Transfer lineage before the Handoff and its Assertions. Re-read eligibility and lineage predicates after acquiring the complete relevant lock set. Keep external storage/network I/O outside domain locks.

Use `select_for_update(of=("self",))` whenever joined objects are only being loaded and are not deliberately part of the lock set. This applies not only to the Custody-root and Handoff queries identified above, but also to Assignment queries joined to ManifestRevision. Explicitly lock any joined Mission/Assignment/Custody rows at their designated phase rather than relying on ORM join-lock side effects. Inserts also invoke PostgreSQL FK checks (KEY SHARE on referenced parent rows); the design must account for these implicit FK locks and keep parent rows acquired in the same canonical order before child inserts.

**Authorization race:** `has_permission()` currently reads Membership without `FOR UPDATE`, and Assignment closure checks that permission after domain locks have already been acquired. Membership grant/update serializes active-admin rows and target Membership rows, but does not acquire Logistics domain locks. A privileged OP-18 command therefore needs a fresh, locked User/Membership authorization check before Shipment locks; otherwise a concurrent membership deactivation/demotion may race with command authorization. The Accounts User active flag is also not locked by the current permission helper. No Logistics signing-key registry or key-revocation ledger exists in the audited source; that remains a separate OP-18 design item.

**Status:** source graph reviewed; common ordering is a recommended target, not an approved physical design. Physical Design Freeze remains **NO** and Implementation Authorization remains **NO-GO**. Next design work: map every OP-18 command and all normal Custody writers onto this order, resolve any remaining cross-module lock edges, then specify the deferred PostgreSQL invariant matrix. No new CI result is claimed for this documentation update.


## LOG-839 — FK and custody persistence audit (2026-12-03)

The source audit confirms Logistics Shipment stores Orders authorization/VendorOrder/Order/Store identifiers as immutable scalar references rather than database ForeignKeys. StorePackageHandover has actual Store and FulfillmentAuthorization FKs; Shipment/PickupAttempt references on that evidence are scalar. ShipmentCustody, CourierReceipt, CourierCustodyHandoff, Assertion and Transfer form the internal FK-linked Custody graph, so PostgreSQL FK parent-key locks and uniqueness-conflict paths must be included in the final lock protocol. Migration 0015's immediate BEFORE guards are not deferred commit-time constraints and do not enforce symmetric Transfer insertion + Handoff COMPLETED state at commit. See LOG-839 in `LOGISTICS_ARCHITECTURE.md`. No schema or migration was changed.


## LOG-840 — OP-18 Custody final-state invariants (logical/physical proposal)

The shared Custody ledger has two mutually exclusive sources: NORMAL_HANDOFF or OPERATIONS_RECONCILIATION. Exact source XOR, one-to-one source reference, unique (Shipment, sequence), positive sequence, exactly one predecessor, same-Shipment continuity and exact Courier/Assignment endpoint binding are required. Normal source terminates in COMPLETED with two exact authenticated assertions. Operations source terminates in RESOLVED and must reference the exact closed Case/Resolution with outcome TRANSFER_TO_NAMED_RECEIVER. KEEP_CURRENT_HOLDER records a closed Case/Resolution but no Transfer and does not advance the holder sequence. REVIEW_REQUIRED has exactly one OPEN Case and no Resolution/Transfer. Full deferred trigger crosswalk is in LOG-840 of `LOGISTICS_ARCHITECTURE.md`. This is not a physical ERD or migration approval; no schema changed.


## LOG-841 — Custody writer authority and lock boundary

The source audit confirms that root Custody and Transfer lineage correctness depends not only on Handoff/Transfer tables but also on Assignment and Mission lifecycle state, PickupAttempt/Receipt, Operations Membership, and Store handover evidence. The exact protected PostgreSQL write-set must therefore be derived from the finalized signed-command registry; protecting only Transfer while leaving authority-affecting Assignment/Mission mutations unrestricted would be incomplete. Current migration 0015 guards enforce relational checks but do not authenticate raw SQL. No schema or migration was changed. See LOG-841 in `LOGISTICS_ARCHITECTURE.md`.


## LOG-842 — OP-18 command ownership and protected write-set crosswalk

Logical write-set crosswalk only; no physical models/tables are created or frozen. Baseline: `88f4945da5d4f26081aa081502e3c6a1088b9f95`.

| Logical record / current model | Owner | Writer(s) | Mutability / notes |
|---|---|---|---|
| Accounts `User` | Accounts | Shared account-security lifecycle service (future) | Security fields `is_active`/`is_superuser` require A0-M User→Membership lock protocol. |
| `LogisticsOperationsMembership` | Logistics Operations | Existing grant/update service, to be reconciled to A0-M | Retained one-to-one role row; no deletion. Effective authority requires active User AND active Membership. Reactivation semantics remain owner-open. |
| `Mission`, `MissionOffer`, `MissionAssignment` | Logistics Missions | Existing lifecycle/dispatch services behind narrow trusted writer capabilities | Not direct write targets of the eight OP-18 commands, but protected because they affect Assignment eligibility and Custody authority. |
| `ShipmentCustody` | Logistics Pickup/Custody | Initial pickup/receipt service | Immutable genesis Custody; never treat it alone as current holder after a Transfer. |
| `CourierCustodyHandoff` | Logistics Custody | HANDOFF_INITIATE; HANDOFF_ASSERTION_RECORD; RECONCILIATION_CASE_OPEN; RECONCILIATION_CASE_RESOLVE | Existing model supports PENDING/REVIEW_REQUIRED/COMPLETED only; RESOLVED is future design. |
| `CourierCustodyHandoffAssertion` | Logistics Custody | HANDOFF_ASSERTION_RECORD only | Append-only RELEASE/RECEIPT evidence; exactly one per kind. |
| `CourierCustodyTransfer` | Logistics Custody | Normal bilateral assertion completion only in current source | Append-only normal handoff transfer; current one-to-one Handoff relation is insufficient for Operations reconciliation. |
| Case | OP-18 / Logistics Custody | RECONCILIATION_CASE_OPEN; RECONCILIATION_CASE_RESOLVE | Future controlled Case entity; physical table not frozen. |
| Evidence | OP-18 / Logistics Custody | PHYSICAL_INSPECTION_RECORD | Future append-only Case/Handoff/Shipment-bound evidence record. |
| Evidence attachment | OP-18 relation to MediaAssets-owned private asset | RECONCILIATION_EVIDENCE_ATTACH | Future append-only relation; must not mutate immutable Evidence or own file bytes. |
| Resolution | OP-18 / Logistics Custody | RECONCILIATION_CASE_RESOLVE | Future immutable decision record; outcome determines whether lineage event is appended. |
| Hold/Retention event | OP-18 / Logistics Custody | LEGAL_HOLD_CHANGE | Future append-only event chain; active Hold derived from events. |
| Deletion authorization | OP-18 / Logistics Custody | EVIDENCE_DELETE_AUTHORIZE | Future immutable authorization; distinct from DELETE_CLAIMED and FILE_DELETED. |
| Signing-key registry / replay ledger / durable outcome | Logistics Security | Fixed signed-command verifier only | Future verifier-owned records; not directly readable/writable by Runtime. |

### Command write-set boundary

- HANDOFF_INITIATE: Handoff insert only.
- HANDOFF_ASSERTION_RECORD: Assertion insert; conditionally normal Transfer insert + Handoff terminal update, atomically.
- RECONCILIATION_CASE_OPEN: Case insert + Handoff REVIEW_REQUIRED update.
- RECONCILIATION_EVIDENCE_ATTACH: append attachment relation only.
- PHYSICAL_INSPECTION_RECORD: Evidence insert only.
- RECONCILIATION_CASE_RESOLVE: Resolution insert + Case close + Handoff RESOLVED; optional Operations Custody lineage event.
- LEGAL_HOLD_CHANGE: retention event insert only.
- EVIDENCE_DELETE_AUTHORIZE: deletion-authorization insert only.

Every successful command also writes its replay/outcome record. No OP-18 command directly changes Mission, MissionOffer or Assignment. Those models still require separate restricted lifecycle writer capabilities because their state influences Custody.

**Open physical-design issue:** Evidence attachment must remain append-only, and normal/Operations Custody transfers must share one canonical lineage without forged RELEASE/RECEIPT assertions. No model or migration is authorized by this crosswalk.


## LOG-843 — Approved Membership lifecycle invariant (2026-12-03)

Owner-approved logical invariant:
- Accounts User deactivation → atomically set the retained Logistics Membership inactive.
- Accounts User reactivation → leave Membership inactive.
- Separate authorized platform-superuser action → may reactivate the retained Membership only when the Accounts User is active.
- Never delete/recreate the Membership merely to suspend or restore access; preserve its role/history.
- Effective authority = Accounts User active AND Logistics Membership active.

This is a logical lifecycle contract, not a physical schema or migration approval. Account and Membership changes must share the User-then-Membership A0-M row-lock protocol and be concurrency-qualified before physical freeze.


## LOG-844 — Mission lifecycle write ownership crosswalk

Mission, MissionManifestRevision and MissionManifestItem are created/sealed by the Mission planning capability. MissionOffer is created by offer issuance and status-updated by offer acceptance/withdrawal. MissionAssignment is inserted by offer acceptance and status-updated by Courier/Operations closure and Orders recovery. Mission state is updated by offer issuance, offer acceptance and recovery. These are protected lifecycle writes outside OP-18; they must not become arbitrary Runtime DML. Complete lock and authorization contracts are recorded in LOG-844 of the architecture document.


## LOG-845 — Pickup / Handoff / Inbox lock and writer crosswalk

The source audit distinguishes immutable physical evidence from its serialization rows:

- PickupAttempt, CourierReceipt, ShipmentCustody and CourierPickupReconciliationAttestation are separate append-only facts; each writer must serialize on the Shipment aggregate and acquire Mission/Assignment parents before evidence rows.
- CourierCustodyHandoff and its Assertions are lifecycle/evidence rows; CourierCustodyTransfer is the resulting immutable lineage edge. Handoff completion must not lock Assertions and then acquire Assignment rows: Shipment → Mission → Assignment → Pickup evidence → Custody/Transfer lineage → Handoff → Assertion is the target phase direction, with exact pre-discovery and revalidation.
- OrdersFulfillmentInboxEvent is the durable transport receipt and consumer state. Recovery must prelock its complete candidate event set before domain rows; normal consumer processing locks Inbox then the exact Orders Fulfillment Authorization before Shipment/Mission/Offer/Assignment/Pickup.
- StorePackageHandover and StorePackageNonHandoverAttestation remain Stores-owned evidence. Their parent order is Order → VendorOrder → Store → Fulfillment Authorization → readiness/nomination → Store evidence. Do not make Logistics own or rewrite these facts.

FK-dependent inserts must account for PostgreSQL KEY SHARE locks on Shipment, MissionAssignment, PickupAttempt, Custody, Handoff, Transfer, Accounts User, Inbox, Store and Authorization parents. This is a lock-protocol requirement, not a new data-model or schema approval. See LOG-845 in the architecture document for the inspected entrypoints and confirmed ordering defects.


## LOG-846 — Canonical lock and helper contract for custody-related records

The canonical target order is A0-K (signed key) → A0-U (Accounts User) → A0-M (Operations Membership when privileged) → A0-R (signed replay) → A0-I (Inbox + exact Fulfillment Authorization when relevant) → B Shipment → C1 Mission → C2 MissionOffer → D Assignment → E1 PickupAttempt → E2 Stores-owned handover evidence → E3 Courier evidence/receipt → F Custody/Transfer → G Handoff → H Assertions/Case/Resolution/Evidence/retention → I private asset metadata.

This is an acquisition order, not a data ownership change. Stores evidence remains Stores-owned; Orders Inbox/Authorization remain Orders-owned; Accounts User remains Accounts-owned. Logistics may read/serialize against those records only through the declared cross-module contract. Full details and writer crosswalk are in LOG-846 of `LOGISTICS_ARCHITECTURE.md`.

Every child write must account for PostgreSQL FK KEY SHARE against its parent. The parent must already be included in the prelocked scope at its own phase. A helper may not discover or lock missing parents after its caller has advanced to a later phase.

## LOG-847 — Model-declared FK graph and lineage phase refinement

The model/migration source crosswalk identifies custody-critical FK edges: ManifestRevision→Mission; ManifestItem→ManifestRevision+Shipment; Offer→Mission+ManifestRevision; Assignment→Mission+ManifestRevision+Offer; PickupAttempt→Shipment+Assignment+Accounts User; Receipt→PickupAttempt+User; Custody→Shipment+PickupAttempt+Receipt+Assignment; Courier attestation→PickupAttempt+User; Handoff→Shipment+Custody+predecessor Transfer+two Assignments+User; Assertion→Handoff+Shipment+User; Transfer→Shipment+Handoff+predecessor Custody/Transfer+two Assignments; Membership→User; RecoveryAudit→Inbox Event+User.

Orders Authorization→VendorOrder+actor Users; Outbox→Authorization. Stores readiness/handover/non-handover evidence→Store+Authorization+actor User. Store evidence Shipment/PickupAttempt references and Logistics Shipment source Authorization/VendorOrder/Store references are scalar, not FKs. Orders Inbox Authorization reference is also scalar. These boundaries intentionally avoid cross-app FK coupling.

**Lineage phase refinement:** F0 locks existing Custody/predecessor Transfer parents; G locks Handoff; H1 locks Assertions/Case/Resolution; H2 appends the new Transfer after Handoff and its Assertions/Resolution are locked and validated; I handles private asset metadata; J appends audit/outcome using already locked A0 identities. See LOG-847 in LOGISTICS_ARCHITECTURE.md.

## LOG-848 — Writer conformance and C1R / H2 lock refinement

MissionManifestRevision is a real FK parent for ManifestItem, MissionOffer and MissionAssignment, and its sealed flag is one-way mutable. Add C1R after C1 Mission and before C2 Offer/D Assignment. Lock/revalidate the exact revision at C1R; do not implicitly lock it through a D Assignment query.

Refined target: A0-K → A0-U → A0-M → A0-R → A0-I → B → C1 → C1R → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J.

Domain idempotency rows are locked at their own phases: PickupAttempt E1, CourierReceipt E3, Handoff G, Assertion H1, Offer C2. A0-R is reserved for signed command ledger reservation.

Source conformance findings: Offer acceptance locks competing Offers after Assignment insert (C2/D inversion); Pickup receipt locks CourierReceipt replay before Store handover evidence (E3/E2 inversion); Handoff joins implicitly lock Assignment/Custody and later reacquire D/F0 after G/H1; Recovery acquires Membership after B/C1/D, omits complete manifest Shipment set, and uses E3 before E2. Normal Inbox consumer is directionally aligned but exact Authorization row-lock status remains unresolved. See LOG-848 in LOGISTICS_ARCHITECTURE.md.

## LOG-849 — Manifest seal and database-trigger lock implications

Mission creation's intended parent-first write order is B Shipment → C1 Mission → C1R ManifestRevision → ManifestItems → seal. Current service locks Shipment without explicit PK order; consumers do not explicitly lock the exact ManifestRevision. C1R must be a first-class prelocked phase and membership must be revalidated after locks.

ManifestRevision and ManifestItem Python guards prevent ordinary ORM mutation but the inspected PostgreSQL migrations contain no manifest immutability trigger. Direct SQL protection therefore remains dependent on unimplemented least-privilege Runtime grants or a future database guard. Do not claim database-enforced seal/membership immutability yet.

Migration 0015 custody triggers lock Shipment B then Handoff G on Handoff/Assertion/Transfer INSERT. Handoff UPDATE validates status/identity but does not explicitly acquire Shipment B. These trigger locks are part of the physical wait-for graph; they do not supply actor authorization or C1/C1R/D/F0 locks.

## LOG-850 — PrelockedScope and transaction-root contract

The transaction root is the sole lock coordinator: preflight all IDs, acquire every complete phase set in global order, re-read/revalidate, construct immutable PrelockedScope, and pass it to non-locking helpers. Helpers cannot select_for_update, expand IDs, lock joined relations, call public services or acquire an earlier phase.

The scope records transaction/atomic identity, reached phases, sorted PK sets, current actor and Membership authorization, exact Inbox/Authorization, sealed Manifest identity/membership, and declared capability/write set. Missing IDs, changed membership or stale authority fail closed; no late locks.

Handoff initiate target: A0-U → B → C1 → C1R → D → F0 → G. Assertion target: same prefix → H1 → H2 Transfer append. Recovery target: A0-U → A0-M → A0-I → complete B → C1/C1R/C2/D → E1/E2/E3/F0 → J. See LOG-850 in LOGISTICS_ARCHITECTURE.md.


## LOG-851 — Handoff/Recovery lock-phase data requirements

The logical phase graph remains A0-K → A0-U → A0-M → A0-R → A0-I → B → C1 → C1R → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J. LOG-851 confirms the following row-set requirements against current source:

- Handoff initiation D set includes both source and receiving Assignments; C1 includes both Missions; C1R includes both exact ManifestRevisions; F0 includes source root Custody and exact current predecessor Transfer.
- Handoff assertion uses the same B/C1/C1R/D/F0 prefix, then locks Handoff at G and all relevant replay/assertion rows at H1; only the second valid independent assertion permits one H2 Transfer append.
- Recovery B is the complete sealed Assignment manifest, not only the triggering Shipment. C1/C1R/D and any affected C2 rows are discovered before acquisition and revalidated after locks.
- Recovery E1/E2/E3 sets must be complete for the manifest and acquired once in order: PickupAttempt, Store handover/non-handover evidence, then Courier attestation/receipt. Evidence snapshot serialization is not a new lock phase.
- A0-U is required for fresh actor state; privileged Recovery additionally requires A0-M before A0-I and domain locks. A0-I must identify the exact Authorization row as well as the complete candidate Inbox event set, subject to the unresolved Orders lock contract.
- PrelockedScope must carry exact sorted row identities for each phase and evidence-to-Shipment/Attempt relationships. Helpers may not expand or re-lock these sets.

These are source-derived design requirements, not a physical schema approval. No new FK, field, index, constraint or model is selected by LOG-851.

## LOG-852 — A0-I and cross-module lock requirements

The Orders trusted read port is confirmed to lock the exact VendorOrderFulfillmentAuthorization row itself and validate its immutable source snapshot. The normal Inbox consumer locks Inbox event → Authorization → Shipment. Recovery must add the same exact Authorization lock after its complete sorted Inbox set and before B. Courier reconciliation attestation must pre-discover and lock its exact revoked Inbox event set plus Authorization at A0-I before B/C1/D/E1; its current .exists() read after E1 is insufficient serialization.

Cross-module source additions to the lock inventory:
- Orders VendorOrder.change_status("shipped"): Order → VendorOrder → Authorization → Shipment B → Custody query joined to PickupAttempt, CourierReceipt and Assignment → StorePackageHandover. The unscoped joined FOR UPDATE can leak D/E1/E3 at the Custody query and acquire E2 afterward.
- Orders change_status("cancelled"): after Order/VendorOrder, StorePackageHandover is locked through a filter join to Authorization/VendorOrder without self-only scope; possible joined-row E2/A0-I inversion requires generated-SQL qualification.
- Store handover/non-handover writers use Order → VendorOrder → Store → Authorization → Store evidence. No reverse Logistics Shipment lock was found in inspected Store paths.

These are source-level lock requirements and risks, not a change to logical ownership or an approved physical schema. PostgreSQL SQL/lock-mode proof remains outstanding.


## LOG-853 — Cross-domain FK and lock-target implications (2026-12-03)

Read-only source qualification adds the following model/relationship implications to the global Lock Graph:
- StorePackageHandover and StorePackageNonHandoverAttestation are Stores-owned evidence records with FK relationships to Store, Orders FulfillmentAuthorization and actor identity; Logistics Shipment/Pickup references in these evidence records are scalar references. Their creation can acquire implicit FK parent KEY SHARE locks even though they do not FK-lock Logistics Shipment.
- CourierReceipt references PickupAttempt and actor; ShipmentCustody references Shipment, PickupAttempt, CourierReceipt and Assignment. Their inserts therefore have implicit FK parent-lock edges in addition to explicit service select_for_update() rows.
- Orders' status proof query joins ShipmentCustody to Assignment/PickupAttempt/CourierReceipt and StorePackageHandover to FulfillmentAuthorization/VendorOrder. select_for_update() without an explicit of=self can include joined rows in PostgreSQL lock scope. This is an ORM-derived risk, not a generated-SQL/catalog confirmation.
- Do not infer FK, uniqueness, deferrability, trigger or ON DELETE semantics from model declarations alone. The complete migration/catalog crosswalk remains open, especially trigger-acquired rows and implicit FK waits.

LOG-853 status: source-level relationship qualification only; no schema, migration, SQL or test change. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-854 — Migration-derived relationship summary (2026-12-03)

- Shipment source VendorOrder/Store references and Store Handover Shipment/Pickup references are scalar; Inbox Authorization references are UUID/scalar, not an Orders FK.
- Logistics Pickup/Receipt/Custody/Handoff/Assertion/Transfer have FK/OneToOne parents; FK KEY SHARE and unique-index waits belong in the Lock Graph.
- Three Logistics custody triggers explicitly lock Shipment then Handoff on INSERT paths. Live catalog and generated SQL remain unverified.
- Full migration-derived crosswalk is in LOGISTICS_ARCHITECTURE.md. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


### LOG-854 addendum — ancillary Store and Accounts relations

Store Vendor is OneToOne User and Store has an FK to Vendor; StoreWeeklyHours references Store with unique (store, weekday); StoreEditRequest references Store and actor Users with one pending request per Store; StoreCategory adds an M2M relation and optional primary-category FK. Accounts UserAddress references User. Include these rows in the graph when Store profile, hours or membership/configuration writers participate in a transaction.


## LOG-856 — Live schema cross-check and Orders lock-target correction (2026-12-03)

The local development schema `pinmarket_logistics_local_dev` was migrated through all installed migrations on PostgreSQL 18.6/PostGIS 3.6.2. All Logistics constraints inspected are validated; all Logistics indexes are valid and ready; all Logistics FKs are DEFERRABLE INITIALLY DEFERRED; 16 Logistics tables and three custody guard triggers are present. No unvalidated Logistics constraint was found. Accounts UserAddress, Stores Store and Catalog Product each have one unvalidated constraint; their owning-domain validation policy remains open. Four redundant nonnegative checks coexist with stronger positive checks and do not justify cleanup migration by themselves.

Orders lock target correction merged in PR #3 (`a06db640aafdefed5098d81ff8c3cb77e8a6dc02`): CANCELLED locks only StorePackageHandover; SHIPPED locks only ShipmentCustody despite joined evidence reads. Exact SQL and regression assertions are recorded in `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`. FK deferrability and trigger presence must still be represented as implicit wait/lock edges in the consolidated graph; catalog presence is not trigger-behavior proof.
