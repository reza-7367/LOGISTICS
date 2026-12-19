## LOG-941-D1 — Store eligibility observation persistence (2026-12-19)

Owner-approved Logistics decision: persist the explicit positive Store eligibility observation once on `MissionPlanningRecord`, not in per-Shipment `MissionPlanningEvidence`. Store the evaluation state (`NOT_EVALUATED` / `EVALUATED_POSITIVE`), canonical subject Store ref, opaque positive result code, stable basis code, contract version and Logistics observation timestamp. A CREATED record requires a positive observation; a REJECTED_AMBIGUOUS record preserves it only if actually observed before the later ambiguity. D-8 is unchanged: `store_ref` remains NULL on rejected records; the separate subject-ref field is provenance for the positive source observation. Ordinary non-positive results remain non-audited conflicts; source failures roll back without audit. Exact Store source contract remains an external prerequisite; no Stores work or implementation authorization is implied.

Canonical decision: [LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md](LOG-941_STORE_ELIGIBILITY_OBSERVATION_PERSISTENCE_DECISION.md). Consolidated design: LOG-931 and LOG-938 §19. Documentation only; no code, migration, tests, CI or runtime operation.

---

# اصل حاکم بر تکمیل دامنه و یکپارچه‌سازی Logistics

> **وضعیت: دستور جاری و الزام‌آور مالک پروژه؛ مقدم بر برنامه‌ها و پیشنهادهای تاریخی متعارض.**

## هدف

ابتدا باید خود دامنهٔ Logistics به‌صورت مستقل، منسجم و end-to-end کامل و آماده شود. خروجی این مرحله باید شامل قابلیت‌های لجستیکی، مدل‌ها و مالکیت داده، سرویس‌ها و گردش‌کارها، مرزهای تراکنش و هم‌زمانی، امنیت و مجوزها، مدیریت خطا و بازیابی، شواهد و معیارهای پذیرش باشد. «کامل» بودن باید با پیاده‌سازی و شواهد واقعی هر قابلیت سنجیده شود؛ صرف وجود سند یا تست‌نوشته‌شده به معنی تکمیل نیست.

## محدودهٔ مجاز فعلی

1. تحلیل، طراحی، پیاده‌سازی، ممیزی و تست هدفمند فقط برای Logistics انجام می‌شود.
2. Orders، Stores، Accounts، Geo و سایر ماژول‌های بیرونی برای برنامهٔ فعلی کامل و آماده فرض می‌شوند. مسئولیت‌های داخلی و پیاده‌سازی آن‌ها موضوع این برنامه نیست.
3. Logistics از قراردادها و read portهای متعلق به دامنه‌های مالک مصرف می‌کند؛ قراردادها را از سمت مصرف‌کنندهٔ Logistics مشخص و پیاده‌سازی می‌کنیم، بدون تغییر در ماژول مالک.
4. اگر یک قرارداد مصرفی در منبع فعلی موجود یا قابل استفاده نباشد، آن را به‌عنوان وابستگی/درخواست یکپارچه‌سازی ثبت می‌کنیم و اثر آن بر قابلیت Logistics را توضیح می‌دهیم. این موضوع مجوز اصلاح یا توسعهٔ ماژول مالک نیست.
5. مشکلات احتمالی مشاهده‌شده در ماژول‌های بیرونی فقط به‌صورت یافته و ریسک وابستگی گزارش می‌شوند؛ برای آن‌ها کار اجرایی یا بازطراحی تعریف نمی‌شود.

## خروجی الزامی پیش از یکپارچه‌سازی

یک **دفتر وابستگی‌های یکپارچه‌سازی Logistics** باید نیازهای بیرونی را به‌صورت قابل اقدام ثبت کند. برای هر مورد حداقل این فیلدها لازم است: قابلیت Logistics وابسته؛ دامنه و مالک قرارداد؛ داده/عملیات موردنیاز؛ ورودی و خروجی و معنای وضعیت‌ها؛ تضمین‌های سازگاری، idempotency و تراکنش در صورت نیاز؛ رفتار خطا و دسترس‌ناپذیری؛ مجوز و هویت موردنیاز؛ نسخه/سازگاری قرارداد؛ معیار پذیرش و شواهد لازم؛ اولویت و زمان درخواست.

این دفتر، فهرست درخواست‌های آینده به مالکان دامنه‌هاست؛ نه backlog توسعهٔ آن ماژول‌ها در این مخزن.

## ترتیب اجرای برنامه

Logistics domain completion → Logistics-owned acceptance and evidence → external dependency register → cross-domain integration.

هیچ مرحلهٔ یکپارچه‌سازی نباید بهانه‌ای برای گسترش محدوده به بازطراحی Orders، Stores، Accounts یا سایر دامنه‌ها شود. هر تغییر آینده در دامنهٔ بیرونی نیازمند تصمیم و مجوز مستقل مالک آن دامنه خواهد بود.

---

## LOG-938-R4 — owner architecture decisions AR-1, AR-2, AR-3 (2026-12-19)

**Status: owner-approved architecture decisions; documentation only, nothing implemented.** Canonical record: `LOG-938_WP_C_WP_D_DESIGN_COMPLETION.md` §16. These decisions do not reopen D-1..D-18, O-01..O-12, U-1..U-9, AD-1, AD-2a, AD-2b, AD-3, PO-4 or PO-6.

- **AR-1 (Actor identity FK).** A Logistics model may hold an FK to `settings.AUTH_USER_MODEL` only to record the acting user's identity in audit/operational records, with `on_delete=PROTECT`. No FK to Membership, Profile, Permission or other internal Accounts models. Accounts keeps ownership of identity, authentication and account state. (Exception text added at the cross-app facts clarification.)
- **AR-2 (Read ports under Logistics locks).** An owning domain's internal read port may be called under Logistics locks only if read-only, no new row lock, no write/side effect, no network/object-storage/external callback, same connection and caller isolation, typed errors, fail-closed on unavailability, and no hidden lock-set expansion. Result = observation at evaluation time, not a lasting readiness guarantee; Pickup/Handover controls remain. Defines no work in other domains; PO-1 and PO-2 policies are owner-approved; the exact Store-owned and Orders-owned source contracts remain external prerequisites. (Exception text added to the transaction-boundary rule 8.)
- **AR-3 (Mission Planning phases).** **MP-R0** — preliminary replay candidate read: after A0-M, before B, unlocked read-only, declares no definitive replay (that happens after B and exact request matching); it is not A0-R and creates no reservation. **C1/C1R** — Mission and Manifest insertion within the approved D-15 savepoint boundary (unchanged). **J-MP** — Mission Planning audit finalization: insert Planning Record and Evidence as the audit-append phase; parent identities already locked/created; Evidence inserted in ascending Shipment PK order; `position` preserves the manifest order; J-MP is an independent, limited subtype and does not change the meaning of the existing Recovery phase J. (Crosswalk row for `MISSION_PLAN_CREATE` updated.)
- **Status unchanged:** Physical Design Freeze **NO**; Global Implementation Authorization **NO-GO**; WP-C/WP-D/WP-E not authorized or started; progress **40%**. No code, model, migration, SQL, setting, test, Django command, CI or workflow ran.

---

## LOG-934 — WP-C / WP-D transaction-boundary reconciliation (2026-12-16)

**Status: owner-approved architecture target (LOG-935 / D-14..D-17); documentation only, not implemented.** This entry is an explicit reconciliation overlay for the transaction/savepoint boundary. It does not reopen D-1..D-13, O-01..O-12 or U-1..U-9, and it does not authorize implementation or tests.

Canonical proposal: `LOG-934_WP_C_TRANSACTION_BOUNDARY_AND_ROLLBACK_RECONCILIATION.md`.

- WP-C owns the Planning Record/Evidence persistence schema and migration design.
- WP-D owns the Mission Planning orchestration operation and its outermost PostgreSQL `READ COMMITTED` transaction. D-12's isolation rule applies to that WP-D operation using WP-C persistence; it does not make the WP-C model layer the transaction owner.
- Target phase order: `A0-U → A0-M → replay-key lookup → B → exact replay verification / savepoint { admission + C1 creation } → rejection/success finalization → outer commit`; the preliminary key lookup follows authority validation, and exact snapshot/digest verification follows B.
- Acquire and verify the complete Shipment set B in ascending PK order **before** the admission/creation savepoint. A0-U, A0-M and B remain held if that savepoint rolls back.
- On the specifically classified ambiguous-data path, roll back only the savepoint, write the rejected Planning Record and Evidence from captured in-memory observations in the still-open outer transaction, commit, and only then return HTTP 409.
- On infrastructure, unclassified integrity, unexpected or commit failure, roll back the outer transaction; do not claim a durable audit record.
- This is an owner-approved target design, not current implementation. The existing Mission helper's nested `@transaction.atomic`, unordered Shipment re-lock query, and missing A0-U implementation remain source-confirmed gaps for WP-D to reconcile.
- PostgreSQL savepoint/FK behavior does not prove a deadlock-free wait graph. Migration 0016's generated DDL/catalog, FK deferral, unique-index waits and commit-time behavior remain qualification gates.
- **Physical Design Freeze: NO. WP-C implementation: not authorized. WP-D/WP-E: not started. Global Implementation Authorization: NO-GO.** No code, migration, SQL, test, CI, workflow, command or deployment was changed or run.

---

> **CURRENT PROJECT OVERLAY — LOG-926 (2026-12-15):** Use `LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md` for current implementation stage and next work. Logistics is now a one-app Modular Monolith with implemented source packages for Shipment, Mission/Manifest, Eligibility, Offer/Assignment, Pickup/Custody, bilateral handoff, integration and bounded recovery. The end-to-end operational path is still incomplete: caller/orchestration and eligibility-provider activation are not demonstrated; final recipient DeliveryProof and the exact-generation Orders completion guard are missing. PS-01 is APPROVED/CLOSED; Contract Freeze NO-GO; Physical Design Freeze NO; Global Implementation Authorization NO-GO outside exact bounded approvals; production/pilot not verified. The checkpoint below and older sections are historical evidence, not the current task queue. Do not reopen closed architecture decisions or broadly redesign Accounts/Stores/Orders/Geo.

---

**HISTORICAL LOG-917 CHECKPOINT — 2026-12-13 (superseded by LOG-926 for overall current project status):** Policy reconciliation found that `.github/workflows/log-915-store-lifecycle-postgres-tests.yml` had automatic `push` and `pull_request` triggers, contrary to `AGENTS.md` / LOG-857 manual-only CI policy. Historical run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) succeeded on commit `6105e7590b9cdb974afafad48d4d52e6f119bdd7` but was triggered by `pull_request`. Its exact scope included Django checks, migration drift, disposable PostgreSQL migrations/runtime-role grant-template validation, `stores.tests_lifecycle`, and `stores.tests orders.tests`. The lifecycle suite's Store/delete race tests qualify the helper-level writer/delete interleaving and stale `REPEATABLE READ` row-version failure, not an end-to-end real Checkout wait graph or production configuration. This PR removes automatic triggers and retains only `workflow_dispatch`; no workflow was dispatched or rerun. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md`.

**PREVIOUS LOG-916 CHECKPOINT — 2026-12-13:** Read-only source audit on post-LOG-915 main `b3bbf9a73cf67423351bffa275512c19b65513f8` reviewed Checkout, payment/cancellation, VendorOrder status, fulfillment authorization, Store readiness/receipt/handover, lifecycle transition and StoreAdmin deletion paths. No new Order/VendorOrder/Store deadlock is proven by source: Checkout locks Store(s) then creates new Order/VendorOrder rows, while inspected order-first services lock existing Order→VendorOrder→Store rows; the apparent order inversion lacks a shared existing Order/VendorOrder edge. Store deletion and Checkout serialize on Store and the deletion guard rejects Stores with any VendorOrder. This is bounded source reasoning, not a runtime wait-graph proof or exhaustive writer inventory. Post-merge Checkout/delete and Store/User runtime qualification remains open; no tests/workflows were run. Physical Design Freeze NO; Global Implementation Authorization NO-GO. See `LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md`.

> **PREVIOUS ARCHITECTURE STATUS — 2026-12-09 / LOG-889 MERGED, PRE-RUN:** A bounded reciprocal experiment has been merged to `main` via PR #17 (not yet dispatched or executed) to test the LOG-888 candidate cycle using the real Checkout view and real Store edit-request review service concurrently against one disposable Store/User pair. It stages the interleaving by running the real deferred Order-to-User FK check IMMEDIATE then DEFERRED just before the real VendorOrder INSERT, retaining the resulting KEY SHARE lock while pausing Checkout; review then locks Store and waits for that User, after which Checkout resumes into its real Store-FK COMMIT wait. This moves the FK check earlier than natural COMMIT timing and is recorded as a controlled-interleaving limitation. No deadlock is claimed until SQLSTATE `40P01` is captured. This experiment does not authorize application/ORM/schema changes or Physical Design Freeze; global Implementation Authorization remains NO-GO. O1 broader writer inventory remains OPEN.
>
> **PREVIOUS ARCHITECTURE STATUS — 2026-12-08 / LOG-888:** A4 and A5 are accepted only for their exact bounded evidence scopes. Read-only reconciliation confirms that the real Store edit-request review service uses the A5 joined `FOR UPDATE` over Store + submitter User, while real Checkout can hold a conflicting buyer-User FK lock while waiting for the same Store's deferred FK check. The same User can be a Store OWNER/MANAGER submitter and Checkout buyer under current source guards. This is a concrete cross-workflow deadlock candidate, not a reproduced deadlock; no reciprocal schedule or `40P01` exists. O1 broader writer inventory remains OPEN; C3/C4 remain separate. No ORM change or Physical Design Freeze is approved; global Implementation Authorization = NO-GO outside separately approved narrow slices.
>
> **HISTORICAL STATE — 2026-12-03 / LOG-857 (superseded by LOG-867/LOG-869):** LOG-855 full-manifest Shipment-first locking and LOG-856 Orders CANCELLED/SHIPPED lock-target hardening are implemented, merged and qualified on their exact tested revisions. Local PostgreSQL 18.6/PostGIS 3.6.2 catalog and exact Orders SQL evidence are complete for the inspected development database. LOG-857 is a read-only source reconciliation: Recovery A0-U/A0-M/A0-I, Courier attestation A0-U/A0-I, Recovery E2/E3, ManifestRevision C1R, Handoff joined-lock SQL/phase order, Mission Shipment PK ordering, FK KEY SHARE/unique-index/trigger waits and adversarial T1–T13 remain to be closed. No tests, SQL capture, DML or workflow execution were performed for LOG-857. CI is manual-only and owner-controlled. Physical Design Freeze = NO; Implementation Authorization = NO-GO. See LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md and the LOG-857 section below.
> **LOG-822 architecture governance:** REVIEW_REQUIRED currently has no qualified authorized entry command; one conflict branch rolls back its own status write, while direct model status updates can create an unpaired review state. Require atomic Case + status command and deferred pairing constraint. Existing MediaAsset workflow is catalog-only; separate private evidence streaming/access-audit capability is required. No implementation authorization.
> **LOG-819 architecture governance:** Field inspection authority is owner-approved without adding a role: physically present active `DISPATCH_SUPERVISOR` or `LOGISTICS_ADMIN`, authenticated self-attribution, inspector/time provenance, and strict opener/evidence-recorder versus resolver separation. No qualified inspector means fail closed and leave the case unresolved. Existing role membership does not currently imply OP-18 permissions; dedicated least-privilege permissions must be wired. The current transfer model remains normal-handoff-only and must not be bypassed. This is not Physical Design Freeze or implementation authorization.




## 123. V1 Physical Measurement Scope & Exact Unit Semantics (01.75, 2026-11-27)

**Accepted architecture scope under LOG-451. This is a V1 boundary and logical contract, not a physical schema, numeric-bound approval or implementation.**

### 123.1 V1 dimension boundary
V1 physical measurement supports three convertible physical dimensions:
- **MASS** — package/product mass and freight weight.
- **LENGTH** — package edge measurements.
- **VOLUME** — declared/observed package volume and volumetric-weight input.

Discrete package/item/handling-unit counts use **COUNT** integer semantics and are not fractional physical quantities. COUNT is not a conversion dimension for package hierarchy: each/carton/pallet relationships are explicit packaging configuration facts.

Area, temperature, pressure, density as an independently entered measure, energy, arbitrary compound units and non-linear/contextual conversions are outside V1. Density may be derived only in a later explicit feature; it is not inferred as a generic conversion bridge between mass and volume.

### 123.2 Seeded local unit vocabulary
The standalone seed set for V1 is:
- MASS canonical unit kilogram (kg); supported units gram (g), kilogram (kg), metric tonne (t).
- LENGTH canonical unit metre (m); supported units millimetre (mm), centimetre (cm), metre (m).
- VOLUME canonical unit cubic metre (m³); supported units litre (L), cubic metre (m³).
- COUNT uses nonnegative integer cardinalities and a semantic package/count code where needed; no fractional conversion.

The seed set is owned and versioned by Logistics. Display symbols are labels, never identifiers. Unit identity is stable; conversion changes create immutable UnitDefinitionRevision records.

### 123.3 Exact conversion semantics
All seeded conversions are exact rational relationships to the dimension's canonical unit. Conversion definitions must be represented without binary floating point and must be deterministic across platforms. A conversion result is accepted only when the field's QuantityPolicy permits the target representation and its exactness/quantization rule is satisfied.

This does not authorize a global Decimal precision, scale or rounding mode. Numeric storage bounds, input ranges, canonical scale and quantization points remain OPEN until field-specific V1 workloads and maximum business values are documented. An inexact conversion must reject or retain an exact rational intermediate; it must not silently round.

### 123.4 V1 workflow boundary
- ProductPhysicalProfile stores declared product characteristics and optional packaging-level declarations. It is not an observation of an actual parcel.
- ProductPackageConfiguration describes explicit package levels and integer units-per-package. It does not infer physical dimensions by adding item dimensions.
- PackageMeasurement records actual packed-package mass and three edge lengths, plus method, timestamp, actor/instrument provenance and evidence. Manual entry is a first-class path.
- Re-measurement appends a new observation and explicit supersession/reconciliation link; it never overwrites the prior measurement.
- ShipmentPhysicalSnapshot pins the selected profile/configuration and actual measurement revisions, unit revisions, policy versions and source hashes for the transport decision.
- FreightCalculation derives volumetric and chargeable weight only from a pinned snapshot and immutable FreightRuleRevision. It is not a physical measurement and does not post money.

### 123.5 Freight calculation boundary
A FreightRuleRevision is scoped to a carrier/service/contract and explicitly defines the dimensional divisor and basis, weight selection, permitted rounding mode and quantization point, minimum billable weight, dimensional/weight restrictions and rule version. No universal volumetric divisor or chargeable-weight rule exists.

V1 calculation outputs are physical/tariff measures (actual, volumetric and chargeable weight) plus validation outcomes and provenance. Currency, amount, tax, payable, invoice and financial posting remain outside Logistics and Finance-owned. Capacity eligibility and freight billability remain separate decisions even when both consume mass/volume inputs.

### 123.6 Explicit non-goals and proof gates
No device driver, calibration service, external unit-provider dependency, automatic product-catalogue dependency, carrier billing integration, currency calculation, warehouse stock mutation or package-geometry optimizer is required for standalone V1.

Before physical freeze, each in-scope field must have a signed-off QuantityPolicyRevision with precision/range/sign/scale/overflow rules. Golden and adversarial proofs must cover exact unit conversion, dimension mismatch, unsupported units, package-level measurement, remeasurement immutability, snapshot pinning, freight-rule versioning, deterministic recalculation, rounding boundaries and rejection of stale/unverified inputs.

LOG-451 accepts only this architectural V1 boundary. Numeric policy values, schema, models, constraints, migrations, executable tests and Physical Design Freeze remain NOT APPROVED.


## 124. V1 Quantity Policy Matrix & Numeric Evidence Gate (01.76, 2026-11-27)

**Accepted semantic policy framework under LOG-452. No numeric storage tuple, operational maximum, database constraint or implementation is approved.**

### 124.1 Binding representation rules
1. Preserve every source decimal as its exact signed coefficient plus explicit scale. Do not normalize away source representation when source fidelity is required.
2. Convert only through a pinned immutable UnitDefinitionRevision using exact rational arithmetic. Binary floating point is prohibited.
3. Persisted normalized values must be exact at the chosen representation. If a rational result cannot be represented under the field policy, retain the exact rational intermediate or reject; never silently round.
4. Physical observations and declared values are nonnegative; dimensional edge lengths and physical volume must be strictly positive when present. Zero is permitted only for fields whose semantic definition explicitly allows it, such as a tare/net component or a minimum threshold.
5. COUNT and units-per-package are integer-only and nonnegative. Fractional counts are always rejected.
6. Freight tariff quantization is the only V1 context in which rounding may occur, and only under an immutable FreightRuleRevision naming the rounding mode and quantization point. It never changes the measured actual mass or the exact volumetric intermediate.
7. No global precision, scale, Decimal context, maximum weight, maximum edge, package count or carrier limit is defined.

### 124.2 Field-specific policy matrix
The authoritative V1 field matrix is Data Model §124. It distinguishes declared profile values, package configuration, actual observations, derived volume, freight-rule parameters and calculation outputs. Policy codes are closed semantic identities; each has immutable revisions. A policy cannot be reused merely because two fields share a unit dimension.

### 124.3 Evidence required to close numeric bounds
A numeric policy may be closed only with:
- documented V1 operating scenario and responsible business owner;
- source instrument/catalogue capability and resolution where applicable;
- smallest meaningful increment and maximum credible value;
- carrier/service/package constraints where applicable;
- overflow and rejection behavior;
- exact conversion and quantization test vectors;
- review of historical/source values and migration compatibility.

Until those inputs exist, precision, scale, maximum/minimum numeric bounds and instrument tolerance remain OPEN. The design must not confuse a database representational maximum with a business acceptance limit or a device's display resolution.

### 124.4 Golden-vector convention
Golden vectors use exact integer/rational expected results, never binary floats. Vectors are normative arithmetic examples only; they do not establish allowed business maxima or storage precision. The initial vector catalogue is Data Model §124.4 and all execution statuses are NOT RUN.

LOG-452 accepts the semantic policy framework and evidence gate only. No numeric tuple, SQL/DDL, Django field, check constraint, Migration, test result or Physical Design Freeze is approved.


## 125. V1 Operational Scenario Taxonomy & Evidence Gate (01.77, 2026-11-27)

**Scenario coverage accepted under LOG-453. These are architecture test archetypes, not claims about measured market distributions or approved numeric limits.**

### 125.1 Scenario families
1. **Small retailer / single parcel:** a seller declares product facts, selects an explicit package configuration, manually measures the packed parcel and requests a carrier/service calculation. Missing optional product declarations remain unknown; required shipment observations cannot be inferred.
2. **Wholesaler / multi-level packaging:** item → inner pack → case → pallet or another explicitly configured hierarchy. Each level has an integer count relation and its own declared or observed physical facts. Geometry is measured at the handling-unit level; it is never synthesized by summing child dimensions.
3. **Lightweight parcel:** low actual mass may coexist with non-trivial package volume. Actual and volumetric mass remain separate exact outputs until the pinned carrier rule selects a chargeable basis.
4. **Bulky / low-density parcel:** large dimensions may trigger carrier/service restrictions even when actual mass is low. Dimensional eligibility and chargeable-weight calculation are separate outcomes.
5. **Manual measurement station:** operator records mass and dimensions, timestamp, actor, method and available evidence. The workflow must remain complete without a connected instrument.
6. **Device-assisted measurement:** instrument observations add device identity, measurement method, resolution/capability and calibration/verification evidence where available. Device-originated values are not trusted merely because they came from a device.
7. **Multi-carrier / multi-service comparison:** one immutable shipment snapshot is evaluated against separate carrier/service/contract FreightRuleRevisions. Divisor, minimum, limits and quantization are rule-specific; no cross-carrier universal constant is inferred.
8. **Repack / damage / remeasurement:** a changed package or new observation creates a new immutable measurement and explicit supersession/reason. Earlier snapshots and calculations remain reproducible.
9. **Incomplete or stale source facts:** absent optional profile data stays unknown; a stale source revision, missing mandatory measurement or unpublished unit/policy revision fails closed with a stable error.
10. **Mixed shipment / multiple handling units:** each handling unit retains its own identity, package level, measurement provenance and snapshot membership; aggregation rules must be explicit and must not erase per-unit facts.

### 125.2 Evidence ownership
- Customer segment and operational workflow: V1 product/business owner and participating retailer/wholesaler.
- Package hierarchy and count semantics: merchant operations owner and representative packaging catalogue.
- Scale/dimension device capability: instrument owner or supplier documentation, plus observed device output and verification/calibration records where applicable.
- Carrier/service restrictions and tariffs: carrier-issued contract, service guide or authenticated rate specification, scoped by effective date and service.
- Historical extrema and source formatting: authorized, anonymized operational records with source revision and collection period.
- Storage envelope: derived only after the above evidence is normalized and reviewed; database capacity is not a substitute for business limits.

### 125.3 Numeric closure gate
For each field and scenario, capture source document/record identity, owner, effective date, observed minimum/maximum, smallest meaningful increment, measurement resolution and uncertainty, unit/policy revision, exception behavior and confidence/coverage. Separate:
- observed sample extrema;
- documented contractual or instrument limits;
- approved V1 business acceptance limits;
- technical storage/transport limits.

These are different facts and must never be substituted for one another. A sample maximum is not automatically a business maximum; display resolution is not automatically measurement accuracy; a carrier's limit is not a universal package limit.

### 125.4 Explicitly OPEN
No empirical scenario distribution, maximum/minimum mass or dimension, hierarchy depth, package count, decimal grammar/digit ceiling, instrument tolerance, device resolution, carrier divisor, service limit, rounding mode, coefficient/scale tuple or PostgreSQL/Django storage tuple is approved by this taxonomy. Missing evidence remains OPEN and blocks numeric policy closure and Physical Design Freeze.

LOG-453 accepts scenario coverage and evidence collection requirements only. It does not approve schema, models, constraints, migrations, implementation or test success.


## 126. Evidence Dossier, Qualification & Approval Workflow (01.78, 2026-11-27)

**LOG-454 accepts the evidence-governance method only. It does not accept any empirical quantity bound, policy revision, storage tuple or implementation.**

### 126.1 Evidence dossier structure
Each candidate quantity-policy change is evaluated through a dossier that binds:
1. **Question and scope:** field/policy code, affected operation, scenario IDs, customer segment, package/handling-unit level and (where relevant) carrier/service/contract.
2. **Source identity:** issuer/owner, document or record identifier, source location or acquisition method, content hash, version, publication/effective/expiry dates and retrieval timestamp.
3. **Claim classification:** observed sample, contractual limit, instrument specification, business acceptance proposal or technical constraint. One record must not silently change class.
4. **Exact quantity:** original lexical value/coefficient and scale, unit and immutable UnitDefinitionRevision; normalized rational value is additional evidence, not a replacement.
5. **Coverage:** collection period, population/frame, inclusion/exclusion criteria, sampling method, sample count, missingness, strata and known selection bias.
6. **Measurement quality:** method, actor/device, device identity, resolution, uncertainty/accuracy evidence, calibration or verification status and repeatability evidence, as applicable.
7. **Interpretation:** candidate lower/upper boundary, whether inclusive, operational consequence, exceptions, overflow/rejection behavior and unresolved contradictions.
8. **Decision record:** accountable business owner, technical reviewer, evidence steward, approvals/rejections, rationale, decision date and supersession links.

### 126.2 Evidence qualification classes
- **Q0 — Unverified lead:** hearsay, unsupported spreadsheet, screenshot without provenance or a source whose issuer/version cannot be established. Discovery only; cannot support a bound.
- **Q1 — Traceable source:** source identity, issuer, version/date and integrity are recorded. It may support investigation but not by itself prove an operational distribution or approved business limit.
- **Q2 — Qualified evidence:** Q1 plus applicability to the target scenario, scope/effective period, method/coverage and limitations reviewed by a responsible evidence steward. Eligible for a candidate policy proposal, not automatic approval.
- **Q3 — Approved basis:** Q2 plus explicit business-owner disposition, technical review, conflict resolution, exact arithmetic/adversarial vectors and recorded rationale. Only this status may support closing the relevant policy field, within the approved scope and effective period.

A source can be authoritative for one claim and irrelevant for another. A carrier service guide may prove a carrier restriction, but it does not establish a universal merchant package maximum.

### 126.3 Collection and sampling protocol
1. Define the target population and operational strata before collecting values: customer segment, scenario, package level, measurement method, carrier/service and relevant season/region where these change applicability.
2. Prefer source-system exports or original documents with provenance over manually retyped summaries. Preserve original source values and anonymize unrelated personal data.
3. Record all eligible observations or use a documented sampling design. Explain convenience sampling, exclusions, duplicates, missing values and outliers; do not silently discard unusual values.
4. Determine sample size from population variability, risk of an incorrect bound, required confidence/precision and collection cost with the business owner/statistical reviewer. No universal sample count is prescribed here.
5. Separate repeated readings of one parcel/device from independent parcels and independent merchants. Repeats inform repeatability; they do not inflate independent population coverage.
6. Stratify or separately qualify evidence when carriers, services, instruments, package levels or effective periods differ. Do not pool incompatible populations.
7. Preserve raw observations immutably; corrections append a corrected record and reason. Record collection period and evidence freshness review date.

### 126.4 Source verification by evidence type
- **Carrier/service:** verify issuer and document authenticity through an official carrier channel or contract owner; capture contract/service identity, jurisdiction, effective/expiry dates, revision, units, dimensional basis, exceptions and whether limits are hard acceptance restrictions or billing rules.
- **Instrument:** capture manufacturer/model/serial or stable device identity, specification revision, measurement range, display increment/resolution, stated accuracy/uncertainty, calibration certificate or verification evidence, date/status and environmental/operating conditions. Resolution is not accuracy.
- **Merchant/warehouse sample:** capture operational owner, source-system export identity/hash, population and period, package-level identity, method, unit, missingness and representativeness limitations.
- **Business acceptance:** record the named accountable owner, intended V1 population, risk rationale, exceptions, effective date and explicit approval. A business decision must not be presented as a measured physical fact.
- **Technical storage:** derive only after business/instrument/carrier semantics are qualified; document transport/database limits and overflow strategy separately from business acceptance.

### 126.5 Conflict resolution and approval
Conflicting claims are retained as separate evidence records. Resolve by checking scope, issuer authority, revision/effective period, measurement method and applicability; never choose the largest or most permissive value automatically. If unresolved, the affected policy field remains OPEN or is explicitly restricted to a narrower proven scope.

Required disposition sequence:
**Collected → Provenance checked → Applicability/coverage reviewed → Technical validation → Business-owner decision → Policy candidate → Approved or Rejected.**
The evidence steward may return a dossier for missing provenance; the technical reviewer may reject unsafe representation; only the accountable business owner approves an operational acceptance boundary. Approval is scoped and time-bounded, not global.

### 126.6 Policy and storage closure gate
A candidate QuantityPolicyRevision may be proposed only when the dossier identifies Q3 evidence for the specific field/scenario and:
- exact source representation and unit semantics are unambiguous;
- minimum/maximum and inclusivity are justified for the intended scope;
- instrument resolution and uncertainty are separately assessed where applicable;
- contractual limits and effective dates are pinned where applicable;
- overflow, invalid input, stale evidence and exception behavior are defined;
- golden, boundary, conflict, replay and adversarial vectors are specified and executed before implementation freeze.

The storage envelope is then checked against the approved business envelope with explicit headroom/overflow behavior. It must not define or silently widen the business envelope. Fields without Q3 evidence remain OPEN; a partial freeze is allowed only if its exact field/scope exclusions are explicit.

### 126.7 Privacy, retention and audit
Collect only data necessary to validate quantity policy. Remove names, phone numbers, precise delivery addresses, payment details and unrelated customer identifiers before evidence review. Keep source hashes and restricted source references where the original must remain access-controlled. Retention, deletion and access rules must be documented by the data owner before production collection. Every approval and supersession is auditable.

LOG-454 accepts this dossier and governance framework only. No real evidence was supplied in Session 01.78; no numeric bound, QuantityPolicyRevision, database tuple, model, constraint, Migration or Physical Design Freeze is approved.


## 127. Evidence Dossier Collection Pack (Session 01.79)

LOG-455 accepts a practical, blank evidence-collection pack as the operational documentation companion to the governance method in LOG-454. The controlled template is `EVIDENCE_DOSSIER_TEMPLATE.md` at the repository root.

The pack standardizes dossier control, decision scope, source provenance, exact claim capture, sampling/coverage, anonymized observations, instrument/calibration facts, carrier/service/contract scope, conflicts, scenario coverage, Q0–Q3 review, candidate policy mapping, gated storage assessment, privacy, rejection criteria, append-only supersession and final disposition.

The template contains no actual merchant, parcel, instrument or carrier data. Empty fields remain OPEN; illustrative/synthetic values are not operational evidence. The pack does not change domain ownership, quantity semantics, numeric bounds, schema design or implementation authorization. Physical Design Freeze remains NOT APPROVED.


## 128. Evidence Acquisition Operating Plan (Session 01.80)

LOG-456 accepts the controlled source-acquisition method documented in `EVIDENCE_ACQUISITION_PLAN.md`. The plan maps the ten SC-77 scenarios to candidate source-owner roles and evidence categories; defines discovery, permission, collection, qualification, business-decision and technical-freeze gates; and specifies source-specific verification for merchants/warehouses, carriers, instruments and technical storage claims.

No named organization or source is presumed engaged or verified. Collection requires authorization, minimization, provenance and controlled transfer. Sample adequacy is claim-specific; no universal sample count or confidence threshold is introduced. This plan does not create operational limits or authorize implementation. Physical Design Freeze remains NOT APPROVED.


## §129. Evidence Source Request & First-Pilot Gate (Session 01.81)

The controlled artifact `EVIDENCE_SOURCE_REQUEST_PACK.md` defines how future real-world evidence requests may be prepared without treating a candidate source as engaged or qualified.

The pack separates source discovery, authorization, collection, verification and Q0–Q3 qualification. It requires source-role identification, purpose/scope, minimization, controlled transfer, retention conditions and claim-specific scenario mapping before collection. It provides request forms for merchant/warehouse observations, carrier/service/contract evidence and instrument/calibration evidence.

Operational observations must preserve raw value, original unit, measurement method, package state and remeasurement lineage. Carrier evidence remains scoped to issuer, service, jurisdiction, contract/revision and effective period. Instrument resolution remains distinct from accuracy/uncertainty and calibration/verification.

The first-pilot gate requires an authorized source owner, evidence steward, technical reviewer, accountable business owner, permitted collection route, defined claim/scenario scope, retention rule, minimum request and blank dossier before collection starts.

This is an evidence-acquisition control, not a schema or implementation approval. No numeric value, precision/scale, storage tuple, carrier parameter, instrument tolerance or Physical Design Freeze is approved by §129. No real source was contacted or verified in Session 01.81.


## §130. Evidence-to-Policy Closure Gate (Session 01.82)

The controlled artifact `EVIDENCE_POLICY_CLOSURE_MATRIX.md` defines the analytical bridge from qualified evidence to field-scoped V1 policy closure.

The binding sequence is: real evidence → qualified claim → candidate policy → technical review → business approval → storage proof → policy closure. Database representation must not be selected first and then used to invent an operational limit.

The matrix keeps observed extrema, contractual rules, instrument facts, business acceptance and technical storage capacity as separate evidence classes. It also requires explicit conflict handling, adversarial boundary checks and successor revisions when a closed policy is reopened.

This section is governance only. It introduces no numeric value, precision/scale, storage tuple, model, schema, SQL/DDL, Migration or Physical Design Freeze approval. No policy row is closed by Session 01.82.


---

## §131 — Policy Revision Lineage & Implementation Gate (LOG-459)

Session 01.83 یک governance bridge الزام‌آور بین evidence، policy و implementation اضافه کرد.

### Canonical lineage

Source Artifact → Claim → Evidence Dossier → Qualified Claim → Policy Revision → Technical Review → Business Approval → Storage Proof → Implementation Requirement → Implementation Proof

### Architectural invariants
1. Policy Revision منبع حقیقت operational boundary است؛ implementation منبع حقیقت جدید برای policy نیست.
2. Storage representation فقط پس از کافی‌بودن operational domain و Storage Proof انتخاب می‌شود.
3. ORM validation، database constraint، serializer و service rule باید به Policy Revision قابل ردیابی باشند.
4. successor policy revision جایگزین overwrite تاریخچه می‌شود.
5. cross-field dependency باید explicit باشد و policyهای مستقل را به یک numeric tuple مشترک تبدیل نکند.
6. conflict unresolved، policy را OPEN نگه می‌دارد.
7. synthetic/golden test data evidence واقعی محسوب نمی‌شود.

### Implementation gate
قبل از طراحی model/Migration/DDL/serializer برای fieldهای policy-bearing باید policy identity، scope، domain، unit semantics، rounding، provenance، persistence proof، concurrency/idempotency requirements و test obligations مشخص باشند.

این بخش هیچ schema، numeric value یا Physical Design Freeze را تصویب نمی‌کند.

---

## §132 — First Pilot Readiness & Evidence Intake Gate (LOG-460)

LOG-460 یک operational gate بین Evidence Acquisition Plan و اولین collection واقعی ایجاد می‌کند.

### Binding state machine
**DRAFT → READY-FOR-AUTHORIZATION → AUTHORIZED → READY-TO-COLLECT → COLLECTING → RECEIVED → VERIFICATION → QUALIFICATION → DISPOSITION → CLOSED / REJECTED**

### Architectural invariants
1. AUTHORIZED فقط authority و permitted-use را ثابت می‌کند، نه Q-level را.
2. READY-TO-COLLECT فقط readiness است و evidence را ثابت نمی‌کند.
3. raw observation و normalized/derived value باید provenance جداگانه داشته باشند.
4. Claim formation نیازمند scope، provenance و scenario linkage است.
5. Q3 هنوز Policy Closure نیست.
6. Pilot coverage باید claim-scoped باشد و به کل V1 تعمیم ضمنی داده نشود.
7. INSUFFICIENT EVIDENCE یک disposition معتبر است.
8. rejection تاریخچه را حذف نمی‌کند.

این gate هیچ source واقعی، numeric policy، schema یا Physical Design Freeze را ایجاد نمی‌کند.

## §133 — First Pilot Dossier Execution Control / LOG-461

LOG-461 یک کنترل اجرایی برای Evidence Pipeline تعریف می‌کند تا پس از عبور از Pilot Readiness، داده واقعی بدون از دست دادن provenance به Claim و سپس qualification منتقل شود.

### اصل معماری
منبع حقیقت در این مرحله **Source Artifact / Raw Observation** است. هر Normalized یا Derived Value باید به raw fact، واحد اصلی و revision تبدیل مربوط trace شود. Claim یک بیان scoped است و نباید از یک observed value، business limit یا storage limit را بدون تصمیم مستقل نتیجه‌گیری کند.

### Pipeline

**Pilot Readiness → Dossier → Artifact Register → Observation Register → Claim → Q0/Q1/Q2/Q3 → Candidate Policy Revision → Technical Review → Business Approval → Storage Proof → Implementation Requirement → Implementation Proof**

### تفکیک مسئولیت
- Evidence Steward: completeness/provenance intake و dossier integrity.
- Technical Reviewer: applicability، technical qualification، conflicts و storage implications.
- Accountable Business Owner: business disposition و approval لازم.
- Implementation بعدی فقط از Policy Revision بسته‌شده requirement می‌گیرد؛ implementation source of truth نیست.

### توقف اجباری
Broken provenance، scope mismatch، unverifiable authority، missing raw fact، unresolved material conflict، wrong carrier/service scope، یا privacy/security violation باید pipeline را متوقف و claim را OPEN/REJECTED نگه دارد.

LOG-461 هیچ مدل فیزیکی، storage type، numeric bound، API یا implementation را تأیید نمی‌کند.


## §134 — Physical Design Readiness Classification / LOG-462

LOG-462 آمادگی طراحی فیزیکی را per-concern طبقه‌بندی می‌کند؛ نه به‌صورت یک وضعیت واحد برای کل برنامه.

### Readiness classes
- STRUCTURALLY-READY: semantic invariant برای specification فناوری‌خنثی کافی است؛ به‌تنهایی مجوز schema یا implementation نیست.
- DESIGN-CANDIDATE: گزینه‌های طراحی قابل بررسی‌اند، اما dependencies/proof بازند.
- EVIDENCE-GATED: بستن concern نیازمند evidence عملیاتی، قراردادی، instrument یا business است.
- CROSS-CUTTING-GATED: تصمیم به platform، security، transaction، concurrency، retention یا integration وابسته است.
- NOT-IN-SCOPE-V1: خارج از دامنه پذیرفته‌شده V1.

### Architectural consequence
Raw fact preservation، semantic separation of fact categories، policy lineage و append-only/successor semantics می‌توانند در سطح logical/technology-neutral دقیق‌تر شوند. Numeric storage، carrier rules، instrument bounds، physical keys/cardinality، transaction implementation، audit enforcement و retention implementation همچنان gated هستند.

### Partial freeze
Partial freeze فقط برای concernهای مشخص و دارای dependency/proof روشن ممکن است؛ status باید شامل موارد داخل و خارج از freeze باشد. Partial freeze هرگز به‌معنی freeze کل schema نیست.

مرجع تفصیلی: PHYSICAL_DESIGN_READINESS_MATRIX.md. LOG-462 هیچ Physical Design Freeze یا implementation را تصویب نمی‌کند.


## §135 — Immutable Fact Lifecycle & Provenance / LOG-463

مرجع تفصیلی چرخه عمر و provenance در `IMMUTABLE_FACT_LIFECYCLE_PROVENANCE.md` است.

### Binding semantics
1. هر semantic class چرخه عمر مستقل دارد؛ universal status field مجاز نیست.
2. Source Artifact، Raw Observation، Derived Fact، Domain Declaration، Shipment Snapshot، Freight Calculation، Claim، Policy Revision و Review/Disposition از هم متمایزند.
3. correction/re-measurement/supersession/withdrawal/rejection با ثبت رابطه جدید انجام می‌شود؛ تاریخچه قبلی در جریان عادی overwrite نمی‌شود.
4. Derived Fact باید source inputs و transformation revision قابل بازتولید داشته باشد.
5. Shipment Snapshot پس از capture immutable است؛ تغییرات بعدی Snapshot successor ایجاد می‌کنند.
6. Freight Calculation باید به Snapshot و rule revision دقیق خود متصل باشد؛ rerating یک calculation جدید می‌سازد.
7. Lifecycle state به‌تنهایی authority، accuracy، Q-level یا business approval را اثبات نمی‌کند.
8. انتخاب رکورد جاری نیازمند scope، effective period، eligibility و supersession chain مشخص است؛ انتخاب بر اساس آخرین insertion ممنوع است.

### Deferred architecture choices
Event sourcing در برابر append-only record یا hybrid، physical identity، key strategy، persistence، temporal encoding، transaction/locking، audit integrity و retention همچنان OPEN هستند. LOG-463 هیچ Physical Design Freeze یا implementation را تصویب نمی‌کند.


---

## §136 — State Transition & Approval Semantics / LOG-464

مرجع تفصیلی: `STATE_TRANSITION_APPROVAL_MATRIX.md`.

### Binding semantics
1. هر semantic class lifecycle و transitionهای مخصوص خود را دارد؛ universal status/state machine فرض نمی‌شود.
2. هر transition حساس باید initiator، authority basis، prior/resulting state، reason، scope و provenance/review references قابل audit داشته باشد.
3. Evidence Steward، Technical Reviewer و Accountable Business Owner مسئولیت‌های مستقل‌اند؛ intake یا operational execution به‌تنهایی qualification یا approval نیست.
4. Q0–Q3، lifecycle state، technical review، business approval و policy closure مستقل‌اند.
5. Missing authority/provenance، scope mismatch، stale input، unresolved material conflict یا ambiguous current/successor record برای عملیات حساس fail-closed است.
6. Correction، supersession، withdrawal و rejection تاریخچه را overwrite نمی‌کنند؛ successor و lineage صریح لازم است.
7. Shipment Snapshot و Freight Calculation پس از ثبت immutable هستند؛ تغییرات به successor record منتهی می‌شوند.
8. self-approval برای material technical qualification و business policy approval ممنوع است؛ نقش‌ها مفهومی‌اند و هنوز به IAM/RBAC نگاشت نشده‌اند.

### Deferred architecture choices
Principal/role/delegation، reviewer qualification، appeal، state enforcement، persistence، audit integrity، transaction boundaries، idempotency، lock/isolation strategy، retention و snapshot void/cancellation semantics همچنان OPEN هستند. LOG-464 هیچ implementation یا Physical Design Freeze را تصویب نمی‌کند.


---

## §137 — Cross-Domain Transaction & Concurrency Semantics / LOG-465

مرجع تفصیلی: `CROSS_DOMAIN_TRANSACTION_CONCURRENCY_PROOF_PLAN.md`.

### Binding proof requirements
1. مالکیت هر fact در دامنه صاحب آن باقی می‌ماند؛ acknowledgement به operation، revision و scope دقیق متصل است.
2. Local commit یک participant به معنی completion کل عملیات نیست؛ success predicate بین‌دامنه‌ای باید صریح باشد.
3. Timeout/connection loss outcome را unknown می‌کند، نه الزاماً failed؛ duplicate retry نباید اثر منطقی تکراری ایجاد کند.
4. partial completion، rejection، compensation و reconciliation باید صریح و قابل audit باشند.
5. عملیات ناسازگار هم‌زمان نباید هر دو authoritative شوند؛ stale request و out-of-order notification نباید state را regress کنند.
6. Compensation یک action جدید با authority و lineage است؛ rollback تاریخی یا حذف fact نیست.
7. H-A پابرجاست: حداکثر یک FacilityHold فعال به ازای هر CustodyUnit.

### Deferred architecture choices
Local transaction scope، distributed coordination، Saga/orchestration/choreography، message delivery guarantees، idempotency representation، isolation/locking، retry/timeouts، reconciliation cadence و persistence همگی OPEN هستند. LOG-465 هیچ Physical Design Freeze یا implementation را تصویب نمی‌کند.


---

## §138 — Custody / FacilityHold Concurrency Proof Semantics / LOG-466

مرجع تفصیلی: `CUSTODY_FACILITY_HOLD_CONCURRENCY_PROOF.md`.

### Binding
1. H-A: برای هر CustodyUnit حداکثر یک FacilityHold فعال.
2. چند cause به چند Hold فعال تبدیل نمی‌شوند.
3. resolve یک cause، causeهای دیگر را resolve نمی‌کند.
4. تا وقتی cause blocking قابل‌اعمال حل‌نشده باقی است، Hold نباید release شود.
5. duplicate/retry نباید cause یا release effect تکراری ایجاد کند.
6. race میان افزودن cause و release باید یک outcome صریح و auditپذیر داشته باشد.
7. مشاهده بیش از یک active Hold، invariant breach است؛ حذف/ادغام خاموش مجاز نیست.

### OPEN
Cause identity/equivalence، reason taxonomy، lifecycle boundary، authority، release approval، movement compatibility، emergency exception و representation/enforcement همچنان OPEN هستند. LOG-466 هیچ data model یا implementation را تصویب نمی‌کند.


---

## §139 — Fulfillment-to-Shipment Cross-Domain Semantics / LOG-467

مرجع تفصیلی: `FULFILLMENT_TO_SHIPMENT_PROOF_SPECIFICATION.md`.

### Domain ownership
- Order: order/line identity، fulfillment intent، amendment و cancellation.
- Inventory: stock، allocation، reservation، release و reservation eligibility.
- Logistics: shipment، handling unit، package/measurement snapshot، dispatch و custody.
- Carrier: carrier acceptance/tracking/delivery assertions.
- Finance/Accounting: posting، payable، invoice، tax و settlement.

### Binding proof requirements
1. Reservation request، reservation نیست؛ فقط Inventory owner می‌تواند reservation outcome را تأیید کند.
2. Logistics shipment باید به exact eligible Order revision و Inventory decision/scope ارجاع دهد.
3. Partial reservation/fulfillment به full scope ارتقا داده نمی‌شود.
4. Snapshot باید coherent و immutable باشد و mixed source revisions نداشته باشد.
5. Timeout و missing acknowledgement به‌معنی failure یا success نیست؛ unknown outcome باقی می‌ماند.
6. Shipment/dispatch/carrier/Order completion/Finance posting facts از یکدیگر مستقل‌اند.
7. Cancellation و compensation توسط owner دامنه مربوطه مجاز و ثبت می‌شوند.

### Deferred
Partial allocation، reservation expiry، cancellation cutoff، completion predicate، participant API/message contracts، idempotency، transaction و retry mechanism همچنان OPEN هستند. LOG-467 implementation را مجاز نمی‌کند.


---

## §140 — Order / Inventory / Logistics Contract Gap Semantics / LOG-468

مرجع تفصیلی: `ORDER_INVENTORY_LOGISTICS_CONTRACT_GAP_AUDIT.md`.

### Ownership
- Order: order/line identity and revisions, fulfillment intent, amendment, cancellation and Order completion.
- Inventory: stock, allocation, reservation, eligibility, expiry/revalidation and release.
- Logistics: shipment, handling unit, package/measurement snapshot, dispatch and custody.
- Carrier: carrier acceptance/tracking/delivery assertions.
- Finance/Accounting: posting, payable, invoice, tax and settlement.

### Binding semantic requirements
1. Request is not decision: reservation/release request does not establish Inventory outcome.
2. Every acknowledgement is attributable and bound to exact operation, revision and scope.
3. Full, partial, rejected, pending, unknown and conflicting outcomes remain distinct.
4. Shipment authorization requires exact eligible Order and Inventory facts; stale/mismatched inputs fail closed.
5. Shipment/dispatch/custody, Carrier acceptance/delivery, Order completion and financial posting remain separate facts.
6. Late/stale acknowledgements retain lineage and cannot silently overwrite newer outcomes.
7. Compensation and reconciliation are new authorized facts, not deletion or assumed rollback.
8. H-A remains binding: at most one active FacilityHold per CustodyUnit; movement compatibility is operation-specific.

### Contract gaps
The audit registers CG-01..CG-20, including revision binding, partial reservation, expiry/revalidation, cancellation, release acknowledgement, shipment uniqueness, snapshot coherence, shared traceability, retry/out-of-order semantics, completion predicate and privacy/audit sharing. Blockers are CG-01..CG-08, CG-12, CG-13, CG-16 and CG-17.

### Deferred
Named owners, participant acknowledgement, partial policy, expiry/TTL, cancellation cutoff, API/message schema, transport/delivery guarantees, idempotency, transaction/locking, persistence and schema remain OPEN. LOG-468 is not a contract freeze or implementation authorization.

---

## §141 — Participant Contract Review Governance / LOG-469

مرجع تفصیلی: `PARTICIPANT_CONTRACT_REVIEW_DECISION_PACK.md`.

1. Contract review باید به accountable business owner و technical reviewer واقعی و دارای authority متصل باشد.
2. Business approval و technical review مستقل باقی می‌مانند.
3. Disposition هر clause صریح است؛ silence، document receipt یا meeting attendance به معنی acceptance نیست.
4. Conflictها با حفظ همه claimها ثبت می‌شوند؛ timestamp/arrival order یا averaging مبنای حل نیست.
5. ACCEPT-WITH-CONDITION، REJECT، DEFER، OUT-OF-SCOPE، NEEDS-EVIDENCE، CONFLICT، NOT-REVIEWED و NOT-AUTHORIZED معانی متمایز دارند.
6. Contract freeze نیازمند decision مستقل با revision/scope دقیق است؛ checklist یا review pack به‌تنهایی freeze نیست.

هیچ owner/contact واقعی شناسایی یا contacted نشده؛ هیچ participant response دریافت نشده است. LOG-469 governance و review artifact است، نه contract/API/implementation.

---

## §142 — Cross-Domain Behavioral Proof Matrix / LOG-470

مرجع تفصیلی: `CROSS_DOMAIN_BEHAVIORAL_PROOF_MATRIX.md`.

- ۳۸ proof case با شناسه CDP-001..CDP-038 و ۱۲ failure injection با شناسه XFI-01..XFI-12 تعریف شده‌اند.
- هر case باید claim falsifiable، مالک fact، authority، revision/scope، interleaving، allowed/forbidden outcomes، oracle، recovery، evidence و verdict داشته باشد.
- Verdictها: PASS، FAIL، INCONCLUSIVE، BLOCKED-CONTRACT و NOT-RUN؛ هیچ verdict از exception یا timeout به‌تنهایی استنباط نمی‌شود.
- Contract-dependent cases تا approval واقعی ownerها BLOCKED-CONTRACT می‌مانند.
- Promotion از logical proof به executable test نیازمند contract binding، deterministic oracle، environment proof plan، implementation authorization، execution evidence و independent review است.
- LOG-470 مجوز implementation یا انتخاب mechanism نیست؛ Physical Design Freeze همچنان NOT APPROVED است.

---

## §143 — Canonical Proof Traceability Governance / LOG-471

مرجع تفصیلی: `CANONICAL_PROOF_TRACEABILITY_INDEX.md`.

- شناسه‌های source proof حفظ می‌شوند؛ crosswalk به معنی equivalence یا مجوز حذف نیست.
- LOG-465 XDP-01..12 با LOG-470 CDP-001..038 متفاوت‌اند.
- overlap میان operation، concurrency و failure عمداً حفظ می‌شود؛ حذف/ادغام نیازمند proof preservation review مستقل است.
- TG-01..TG-07 شکاف‌های باقی‌مانده را ثبت می‌کنند؛ افزوده‌شدن CDP case به معنی بسته‌شدن policy/contract dependency نیست.
- LOG-466 منبع تفصیلی H-A باقی می‌ماند؛ LOG-470 آن را جایگزین نمی‌کند.
- تمام proofها NOT RUN هستند و این نمایه مجوز implementation یا Physical Design Freeze نیست.

## §144 — Contract Dependency Closure Governance / LOG-472

مرجع تفصیلی: CONTRACT_DEPENDENCY_CLOSURE_MAP.md.

- CG-01..CG-20 به proofهای منبع LOG-465/466/467/470، نقش accountable owner، acknowledgement، evidence class و blocker نگاشت شده‌اند.
- ownerها نقش‌های لازم‌اند، نه اشخاص شناسایی‌شده؛ هیچ درخواست یا acknowledgement واقعی ثبت نشده است.
- dependency ordering، disposition lifecycle و proof promotion gates صرفاً منطقی‌اند.
- هیچ owner clause بسته نشده؛ همه CGها OPEN و تمام proofها NOT RUN هستند.
- این سند قرارداد، implementation یا Physical Design Freeze را تأیید نمی‌کند.


## §145 — Participant Authority Verification Governance / LOG-473

مرجع تفصیلی: `PARTICIPANT_AUTHORITY_VERIFICATION_PROTOCOL.md`.

- authority فقط برای action، participant/domain، clause revision، operational scope و effective period مشخص معتبر است.
- identity attribution، organizational role، authority source، delegation chain، independence، conflict و decision-time validity جداگانه بررسی می‌شوند.
- information provision، source attestation، technical review، recommendation، business disposition، contractual execution و operational execution معانی مستقل دارند.
- authority status blanket credential نیست؛ VERIFIED-LIMITED و VERIFIED-CURRENT به record و scope دقیق bind می‌شوند.
- expiry/revocation/supersession یا scope change نیازمند revalidation است؛ historical decision silently حذف نمی‌شود.
- هر domain فقط facts و obligations تحت مالکیت خودش را disposition می‌کند؛ Carrier و Finance boundaries حفظ می‌شوند.
- هیچ owner یا authority واقعی احراز نشده؛ CG-01..CG-20 OPEN و proofها NOT RUN هستند.
- پروتکل technology-neutral است؛ IAM/SSO/PKI/signature، API، schema یا enforcement mechanism انتخاب نشده است.
- Contract Freeze و Physical Design Freeze همچنان NOT APPROVED هستند.


## §146 — Contract Gap Authority-to-Disposition Governance / LOG-474

مرجع تفصیلی: `CONTRACT_GAP_AUTHORITY_DISPOSITION_MATRIX.md`.

- برای هر CG-01..CG-20 نقش owner-side business disposition، independent technical review، consumer acknowledgement و external/restricted authority مشخص شده است.
- INFO، ATTEST، TECH-REVIEW، RECOMMEND، BUSINESS-DISPOSITION، CONTRACT-EXECUTE، CONSUMER-ACK، SECURITY-REVIEW و EVIDENCE-STEWARD اقدامات متمایزند.
- یک respondent یا domain نمی‌تواند با یک approval کلی چند fact owner یا چند authority scope را جایگزین کند.
- پاسخ consumer، source owner approval نیست؛ technical PASS جای business approval را نمی‌گیرد و business ACCEPT نیز technical failure را PASS نمی‌کند.
- multi-owner clause فقط پس از dispositionهای مستقل و معتبر تمام ownerهای لازم قابل closure است.
- ۱۲ adversarial scenario با شناسه ADM-01..ADM-12 ثبت شدند؛ NOT RUN.
- هیچ authority واقعی احراز نشده؛ تمام CGها OPEN و proofها NOT RUN هستند؛ هیچ mechanism یا implementation انتخاب نشده است.


## §147 — Cross-Domain Contract Closure & Freeze Governance / LOG-475

مرجع: `CROSS_DOMAIN_CONTRACT_CLOSURE_FREEZE_GATE.md`.

- clause closure، interface closure، freeze candidacy، contract freeze و implementation authorization مراحل مستقل‌اند.
- closure مستلزم exact revision/scope، verified authority، تمام owner dispositions، independent technical review، evidence qualification در صورت نیاز، consumer acknowledgement و conflict-free acceptance semantics است.
- هر یک از CG-01..CG-20 معیار closure اختصاصی دارد.
- silence، partial approval، technical PASS یا consumer acknowledgement نمی‌تواند جایگزین owner disposition شود.
- هیچ درصد/اکثریت رأی جایگزین closure تمام dependencies نیست.
- freeze یک interface محدود فقط با bounded scope و owner-approved exclusions ممکن است؛ هیچ partial freeze اکنون تأیید نشده.
- Contract Freeze مجوز schema، API، implementation یا Physical Design Freeze نیست.
- CFG-01..CFG-16 آینده‌نگر و NOT RUN هستند؛ تمام CGها OPEN و proofها NOT RUN باقی مانده‌اند.


## §148 — Contract Gap Closure and Reopening Governance / LOG-476

مرجع: `CONTRACT_GAP_CLOSURE_REOPENING_PROTOCOL.md`؛ مکمل دروازه Freeze در LOG-475.

- authority، evidence qualification، owner disposition، technical review، proof readiness، proof execution و gap closure وضعیت‌های مستقل‌اند.
- CLOSURE-PENDING فقط پس از تکمیل تمام owner dispositions معتبر، authority/scope، independent technical review، evidence، conflict resolution، deterministic proof readiness، dependencies و independent closure review مجاز است.
- Conditional acceptance به‌تنهایی closure نیست؛ parent CG تا تعیین تکلیف تمام subclauseها باز می‌ماند.
- CLOSED فقط برای clause revision و scope دقیق معتبر است؛ SUSPENDED، REOPENED، SUPERSEDED و OUT-OF-SCOPE-CLOSED معنای جدا دارند.
- authority revocation، evidence withdrawal، scope change، failed proof، conflict یا dependency reopening می‌تواند trigger بازنگری باشد.
- historical decision حذف یا overwrite نمی‌شود؛ impact propagation نیازمند بررسی owner و scope است.
- Contract Freeze و Physical Design Freeze مستقل‌اند؛ هیچ‌کدام با status tracker خودکار حاصل نمی‌شوند.
- CG-01..CG-20 OPEN و proofs NOT RUN باقی می‌مانند.


## §149 — Closure/Freeze Semantic Reconciliation / LOG-477

مرجع: `CONTRACT_CLOSURE_FREEZE_SEMANTIC_RECONCILIATION.md`.

- LOG-476 canonical lifecycle states govern clause/gap closure; LOG-475 CLAUSE-CLOSED is only a synonym for LOG-476 CLOSED.
- CLOSURE-PENDING is not closed and cannot satisfy a closed dependency.
- SUSPENDED, CONFLICTED, REOPENED, SUPERSEDED و OUT-OF-SCOPE-CLOSED با CLOSED قابل جایگزینی نیستند.
- Conditional disposition is not closure. Blocking conditions require evidence-backed discharge by the authorized owner.
- Non-blocking classification requires explicit bounded owner disposition and independent technical review where applicable; safety/ownership/authority invariants remain blocking by default.
- CRS-01..CRS-10 are future review scenarios; NOT RUN.
- Contract Freeze and Physical Design Freeze remain separate gates; all CGs remain OPEN.


## §150 — Bounded Customer-Order Last-Mile Scope / LOG-525

**Accepted V1 business scope:** Logistics transports customer orders from the originating store to the customer-requested delivery location only.

- Orders owns customer-order identity/revisions, fulfillment intent, amendment/cancellation and final order disposition. Orders is the primary business integration and orchestrates any upstream stock workflow.
- Stores is the proposed owner of store identity, origin/location and operational context. A source-backed Stores audit must define the authoritative pickup-ready signal and location revision/freshness semantics.
- Inventory remains the owner of stock/reservation/allocation/release. It is **not a direct Logistics dependency**. Logistics must not query or mutate stock, reserve/release inventory or infer availability. Any required Inventory decision is completed upstream under Orders orchestration before Logistics receives an eligible fulfillment intent.
- Accounts/Identity is a proposed cross-cutting authorization boundary, subject to source/security review. Geo is a shared capability; reuse existing shared operations. Carrier is an external transport participant.
- Wholesaler-to-store transport, wholesale distribution, replenishment and inter-store/inter-warehouse transfers are outside current V1.
- Accounting for shops and wholesalers is outside current Logistics V1 scope and is not a required participant. Earlier freight/accounting artifacts remain historical until formally dispositioned; no record is deleted or silently closed.
- Logistics reports transport progress and attributable delivery evidence. Orders, not Logistics or Carrier, owns final Order completion.

LOG-525 narrows scope only. It does not approve participant schemas, API/event transport, direct ORM/FK relations, migrations, DDL, implementation or any freeze gate. Source audits, owner dispositions, tests and CI remain outstanding.


## §151 — Current Source Boundary Correction (LOG-526)

The source baseline audit found no `inventory` Django app in the repository tree or `INSTALLED_APPS`. Current stock is `stores.Product.stock`, and Orders currently orchestrates stock decrement/restoration during payment/cancellation. Accordingly, LOG-525's exclusion of direct Logistics stock integration remains valid, but “Inventory owns stock” is not an accurate description of the current source. Use “current Stores Product stock + Orders orchestration”; a future Inventory app/domain extraction is a separate product decision.

The audit confirms Orders as primary business boundary; Stores as store-origin/operational authority; Accounts as identity/customer-address source; Geo as shared capability; Carrier as external. Catalog/Measurement remain conditional, not direct current dependencies, because current OrderItem points to `stores.Product` and the inspected package revision lacks physical mass/dimensions.

Existing VendorOrder status transitions are not equivalent to carrier custody. In particular, `shipped → cancelled` can currently restore stock for a paid order. This is a critical integration collision requiring a separately reviewed handoff/cancellation/return state model before carrier integration. No replacement lifecycle is approved by LOG-526.


## §152 — V1 Scope Precedence for Historical Inventory and Accounting Artifacts (LOG-527)

LOG-525 governs the current V1. Earlier Order/Inventory/Logistics proofs (LOG-467/LOG-468/LOG-483/LOG-491) are preserved as broader/future-scope material, not current direct Inventory integration requirements. The repository has Inventory architecture documents under `معماری/inventory/`, but no executable Inventory app is installed; this does not cancel that separate project. Orders coordinates stock eligibility upstream for V1.

LOG-450's Logistics-owned physical measurement/unit registry remains an internal Logistics domain design and is not a dependency on product Catalog/Measurement apps. LOG-481 and Carrier/Accounting freight handoff artifacts are out of current V1; shop/wholesaler Accounting is not a Logistics participant. Historical proof artifacts remain preserved and are not silently closed.


---

## V1 Architecture Authority Note — 2026-11-28

برای طراحی جدید Logistics V1، سند [معماری ماژولار V1](LOGISTICS_V1_MODULAR_ARCHITECTURE.md) مبنای جاری است. این سند ریشه و محتوای تاریخی آن بدون حذف حفظ شده‌اند؛ بخش‌ها و تصمیم‌های معماری قدیمی صرفاً سابقه/منبع اکتشافی‌اند و به‌تنهایی مجوز ساخت مدل، Migration یا موتورهای عمومی نیستند. در تعارض با نیازهای تأییدشده V1، baseline جدید اولویت دارد تا زمانی که انتقال کنترل‌شده و بازنویسی بخش‌های canonical تصویب شود.

ممیزی منبع Orders/Stores در [گزارش ممیزی V1](LOGISTICS_V1_ORDERS_STORES_SOURCE_AUDIT.md) ثبت شده است. یافته مهم: وضعیت `shipped` فعلی VendorOrder با تحویل فیزیکی اثبات‌شده معادل نیست و لغو آن در کد فعلی stock را مستقیم افزایش می‌دهد؛ این رفتار پیش از اتصال Logistics باید در مالک فعلی موجودی اصلاح شود.


---

## V1 Cross-App Audit Addendum — Accounts, Notifications, Support (2026-11-28)

گزارش شواهد: [ممیزی Accounts، Notifications و Support](LOGISTICS_V1_ACCOUNTS_NOTIFICATIONS_SUPPORT_AUDIT.md).

- Accounts فعلی User و ورود رمزعبوری دارد، اما OTP/verified-mobile و صلاحیت Courier را ندارد.
- Notifications و Support در tree و `INSTALLED_APPS` baseline بررسی‌شده وجود ندارند.
- Logistics مالک صلاحیت عملیاتی پیک و رویداد معنایی اعلان است؛ Accounts مالک هویت پایه؛ سرویس Notification مالک کانال و تحویل پیام؛ سامانه Support مالک تیکت.
- تا شناسایی/ایجاد سرویس‌های مشترک، هیچ Notification یا Ticket engine موازی در Logistics ساخته نشود.
- OTP و دسترسی امن Recipient و سرویس Notification برای بهره‌برداری واقعی V1 پیش‌نیاز P0 هستند.

این یافته‌ها source-level هستند و وجود سرویس بیرونی را رد نمی‌کنند. اسناد معماری قدیمی همچنان سابقه‌اند؛ مبنای جاری V1 همان سند معماری ماژولار است.


---

## V1 Geo / Routing / Tracking Audit Addendum — 2026-11-28

گزارش: [ممیزی Geo و Routing](LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md).

- زیرساخت WGS84، PostGIS، geography و انتخاب فروشگاه با GiST/KNN موجود است؛ باید reuse شود.
- `geo.routing` فقط قرارداد provider و StraightLineProvider دارد؛ duration برابر null است و provider جاده‌ای واقعی به delivery متصل نیست.
- GPS پیک، ingestion موقعیت، stale state و mission-scoped live tracking در source وجود ندارد.
- بنابراین Logistics Tracking یک قابلیت واقعی جدید است؛ از Geo برای primitives مکانی استفاده می‌کند، اما نباید straight-line را ETA یا route جاده‌ای بنامد.


## §153 — Courier Earnings / Accounting Boundary Source Audit (2026-11-28)

گزارش: [ممیزی منبع اتصال مالی Logistics V1](LOGISTICS_V1_ACCOUNTING_INTEGRATION_SOURCE_AUDIT.md)، baseline برابر `main@39c4d7279d3718fe44e8988a30e1b750d7499289`.

- Accounting مستقل فروشگاه‌ها و عمده‌فروشان خارج از دامنه یکپارچه‌سازی فعلی Logistics V1 است؛ این موضوع نباید با نیاز عملیاتی درآمد پیک اشتباه شود.
- Logistics مالک محاسبه استحقاق، کمیسیون/پاداش/کسورات مجاز و دفتر عملیاتی append-only درآمد پیک است؛ این دفتر، دفترکل حسابداری یا پول الکترونیکی نیست.
- پرداخت واقعی و ثبت نهایی مالی در اختیار owner دامنه پرداخت/Accounting باقی می‌ماند. وجود repo مستقل Accounting به‌تنهایی ثابت نمی‌کند که آن سرویس مسئول payout پیک است.
- Source baseline فاقد Django appهای اجرایی Logistics و Accounting و فاقد courier earnings ledger، withdrawal/payout و adapter مالی است. Orders فعلی فقط `Order.paid` و جریان شبیه‌ساز/نهایی‌سازی سفارش دارد؛ این‌ها اثبات تسویه یا ثبت دفترکل نیستند.
- XAPP-08 تفکیک می‌شود: دفاتر فروشگاه/عمده‌فروش = خارج از scope؛ handoff درآمد و پرداخت واقعی پیک = شکاف قراردادی باز، پیش از فعال‌سازی برداشت/پرداخت باید بسته شود.

هیچ API، schema، ORM/FK، migration یا پیاده‌سازی با این ممیزی تصویب نشده است. تست و CI اجرا نشده‌اند.

## §154 — تصمیم مصوب Courier Finance مستقل از Accounting فروشگاه‌ها (2026-11-28)

- یک زیرسیستم داخلی به نام **Courier Finance** درون Logistics طراحی می‌شود؛ حسابداری کوچک و عملیاتی پیک است، نه اپ Accounting فروشگاه‌ها.
- مالکیت Courier Finance شامل محاسبه درآمد مأموریت، پاداش، کسورات مجاز، مانده، دفتر append-only، درخواست برداشت و ثبت/وضعیت پرداخت پیک است.
- پرداخت وجه از طریق payment rail/adapter یا روش پرداخت مجاز انجام می‌شود؛ هیچ اتصال دامنه‌ای به Accounting فروشگاه‌ها/عمده‌فروشان ایجاد نمی‌شود.
- دفتر پیک مرجع عملیاتی درآمد و برداشت خود اوست؛ جایگزین حسابداری عمومی یا دفاتر قانونی PinMarket نیست.
- سابقه درآمد/پرداخت حذف یا overwrite نمی‌شود؛ اصلاح با رکورد اصلاحی مستقل انجام می‌شود. درآمد تعهدشده، قابل برداشت و پرداخت‌شده باید جدا باشند.
- این تصمیم، برداشت قبلی از XAPP-08 که Accounting فروشگاه‌ها را owner پرداخت پیک فرض می‌کرد، supersede می‌کند. Source baseline فاقد implementation است؛ تصمیم حاضر مجوز Migration یا API زودهنگام نیست.

## §155 — Courier Finance V1 Concept Baseline (2026-11-28)

طرح مفهومی مصوب در [LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md](LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md) ثبت شد. Courier Finance زیرسیستم داخلی Logistics برای earning، bonus، deductions مجاز، append-only ledger، balance projections، withdrawal و payout records است. Accounting فروشگاه‌ها/عمده‌فروشان هیچ وابستگی یا نقشی در این جریان ندارد. انتقال وجه از payment rail/adapter انجام می‌شود، ولی مالک دفتر عملیاتی پیک باقی می‌ماند Logistics.

اصول کلیدی: mission-backed earning، idempotency، تفکیک earned/eligible/held/available/requested/paid، رزرو اتمیک موجودی هنگام برداشت، unknown-state reconciliation و اصلاحات append-only. این baseline مفهومی است؛ روش پرداخت، قواعد earning، approval، limits و schema/API هنوز باز هستند و تا تکمیل تصمیم‌ها کد/Migration ایجاد نمی‌شود.

## §157 — Courier Earning Eligibility Policy V1 (2026-11-28)

سند سیاست: [LOGISTICS_V1_COURIER_EARNING_POLICY.md](LOGISTICS_V1_COURIER_EARNING_POLICY.md).

پیش‌فرض معماری: earning اصلی فقط پس از proof معتبر تحویل هر Shipment به Recipient ایجاد می‌شود. Mission acceptance، arrival و pickup به‌تنهایی earning اصلی نیستند. در Batch هر Shipment مستقل است؛ تحویل جزئی فقط برای Shipment موفق earning ایجاد می‌کند. failed delivery، cancellation و return بدون policy مستقل earning اصلی ندارند. attribution بر اساس custody history و proof معتبر است؛ تقسیم earning چندپیکی بدون allocation rule مصوب ممنوع است. earning ابتدا pending و پس از کنترل‌ها eligible/available می‌شود؛ هیچ dispute window عددی یا نرخ تجاری hard-code نشده است. deduction خودکار بدون reason/evidence/authorized approval ممنوع است.


## §158 — Courier Earning Calculation Framework (2026-11-28)

مرجع: [چارچوب محاسبه درآمد پیک V1](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md).

ساختار محاسبه پیشنهادی: base per Shipment + road-route distance component معتبر + تعدیل عملیاتی مصوب + incentive مستقل. زمان سفر ضریب مستقیم earning نیست؛ waiting compensation به policy و evidence مستقل نیاز دارد. Haversine/فاصله مستقیم road distance نیست. نبود route معتبر نباید به عدد حدسی منجر شود؛ fallback باید versioned باشد یا مورد برای review نگه داشته شود. نرخ‌ها، provider، zone، waiting threshold، bonus، currency و rounding هنوز باز هستند.

## §159 — Deterministic Courier Earning Calculation & Activation Boundary (2026-11-28)

مرجع: [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md).

- ترتیب محاسبه: qualifying proof → policy revision pin → normalize/validate inputs → base per Shipment → distance eligibility → approved adjustments → incentives → rounding → immutable snapshot/ledger.
- پیشنهاد pinning: revision اقتصادی هر Shipment در اولین پذیرش assignment معتبر pin شود و reassignment آن را خودکار تغییر ندهد؛ این تصمیم باید با lifecycle نهایی Assignment تطبیق داده شود.
- در Batch، route segment مشترک نباید برای هر Shipment کامل شمرده شود. تا تصویب allocation معتبر، distance component آن Batch غیرفعال یا review می‌شود.
- base-only فقط وقتی مجاز است که policy revision صریحاً آن را فعال کرده باشد؛ downgrade خاموش از distance-based ممنوع.
- نرخ‌ها، currency/precision، provider، batch allocation و مجوز base-only برای Pilot هنوز بازند. این چارچوب مجوز schema یا implementation نیست.


## §160 — Courier Ledger V1 Semantic Design (2026-11-28)

مرجع: [طراحی دفتر مالی پیک V1](LOGISTICS_V1_COURIER_LEDGER_DESIGN.md).

- Journal مالی پیک append-only و source of truth است؛ balance projection فقط read model قابل بازسازی است.
- Account در سطح Courier + currency جدا می‌شود؛ currency conversion و جمع چند ارز در V1 وجود ندارد.
- bucketهای PENDING، AVAILABLE، HELD، RESERVED، PAID، DEDUCTED و VOID معنای مستقل دارند؛ فیلد balance واحد و مبهم مرجع حقیقت نیست.
- postingها movement صریح با مبلغ مثبت هستند؛ earning به PENDING، release به AVAILABLE، hold به HELD، withdrawal به RESERVED و payout تأییدشده به PAID منتقل می‌شود.
- پذیرش Withdrawal نیازمند رزرو اتمیک AVAILABLE → RESERVED است؛ دو درخواست هم‌زمان نمی‌توانند موجودی را دوبار مصرف کنند.
- timeout/unknown در payout مبلغ را RESERVED نگه می‌دارد؛ release فقط پس از failure/cancellation قطعی و settlement فقط پس از acknowledgement/reconciliation معتبر.
- partial payout در سطح مبلغ تفکیک می‌شود؛ reversal پس از reserve/paid بدون recovery policy مصوب به exception می‌رود و negative balance خودکار ممنوع است.
- هیچ dependency به Accounting فروشگاه‌ها/عمده‌فروشان ایجاد نمی‌شود.

این مرحله semantic design است؛ Contract Freeze، Physical Design Freeze، schema/API، ORM، Migration، payment integration و Implementation Authorization همچنان NOT APPROVED هستند. PostgreSQL concurrency proof و تست‌ها اجرا نشده‌اند.

## §161 — Courier Withdrawal/Payout Lifecycle & Authority Boundary (2026-11-28)

مرجع: [طراحی چرخه عمر برداشت و پرداخت پیک V1](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md).

- Withdrawal Request، رزرو ledger و Payout Attempt سه مفهوم مستقل‌اند؛ پذیرش درخواست و AVAILABLE → RESERVED اتمیک هستند.
- UNKNOWN/TIMEOUT unresolved است؛ reservation حفظ می‌شود و انتقال مجدد همان مبلغ تا reconciliation/failure قطعی ممنوع است.
- settlement فقط با acknowledgement/reconciliation معتبر؛ release فقط با اثبات عدم انتقال؛ partial payout در سطح مبلغ.
- payment adapter حق تعیین earning، تغییر balance یا آزادسازی مستقل reservation ندارد.
- Support فقط مشاهده محدود/ارجاع بررسی؛ دستکاری ledger ممنوع. عملیات دستی حساس مشمول maker/checker مستقل است.
- approval thresholds، provider، currency، limits و legal/privacy requirements باز هستند.

این مرحله semantic design است؛ Contract Freeze، Physical Design Freeze و Implementation Authorization همچنان NOT APPROVED هستند.


## §161 — Courier Withdrawal / Payout Lifecycle & Authority Controls (2026-11-28)

مرجع: [کنترل چرخه عمر برداشت و پرداخت پیک V1](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_CONTROL.md).

- WithdrawalRequest، Ledger Reservation و PayoutAttempt سه lifecycle مستقل‌اند؛ status به‌تنهایی اثر مالی ندارد.
- رزرو فقط با posting اتمیک AVAILABLE → RESERVED انجام می‌شود؛ لغو پس از شروع انتقال نیازمند تعیین تکلیف rail است.
- UNKNOWN/TIMEOUT مبلغ را RESERVED نگه می‌دارد؛ retry کور و release بدون اثبات قطعی عدم انتقال ممنوع است.
- partial settlement فقط به میزان مبلغ تأییدشده RESERVED → PAID می‌کند؛ باقیمانده رزرو می‌ماند و قابلیت provider باید اثبات شود.
- authority matrix capability-based است؛ Support حق mutation دفتر ندارد و عملیات حساس باید دارای تفکیک وظایف و audit باشد.
- حوزه قضایی، provider، limits/fees، approval thresholds و legal policy باز هستند.

این گام semantic design است؛ schema/API، ORM، Migration، payment integration و Implementation Authorization صادر نشده‌اند.


## §162 — Courier Finance Transaction Proof Specification (2026-11-28)

مرجع: [مشخصات اثبات تراکنشی Courier Finance V1](LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md).

- بیست سناریوی deterministic برای رقابت Withdrawal، cancel/payout، provider timeout، webhook replay/order، partial settlement، freeze/hold، projection rebuild و authority abuse تعریف شد.
- مرز DB و provider تفکیک شد: رزرو و durable dispatch intent در transaction محلی؛ network call پس از commit و خارج از transaction مالی.
- در provider فاقد idempotency قابل اتکا، timeout پس از احتمال submit مانع retry خودکار امن است؛ reconciliation مقدم است.
- اثبات concurrency باید با PostgreSQL واقعی و چند connection مستقل انجام شود؛ SQLite/mock جایگزین نیست.
- Proof Specification تکمیل شده؛ تست‌ها اجرا نشده‌اند و هیچ freeze یا implementation authorization صادر نشده است.


## §163 — Courier Finance Semantic Crosswalk (Session 02.56)

مرجع: [LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md](LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md).

Courier Finance به Assignment، custody/proof، earning calculation، ledger hold و payout lifecycle متصل است، اما این‌ها lifecycleهای مستقل‌اند. Policy revision در سطح Shipment با اولین Assignment پذیرفته‌شده pin می‌شود؛ earning اصلی پس از proof معتبر تحویل نهایی و با attribution مبتنی بر custody ایجاد می‌شود. Hold پیش از release، PENDING را از آزادسازی بازمی‌دارد؛ hold پس از release مبلغ را AVAILABLE → HELD می‌برد. Hold deduction نیست. جزئیات و invariants در crosswalk ثبت شده‌اند.

این reconciliation صرفاً semantic است؛ Assignment conformance proof، Contract Freeze، Physical Design Freeze و Implementation Authorization انجام/تصویب نشده‌اند.
## §164 — Assignment–Custody–Earning Conformance Audit (Session 02.57)

Review: [LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md).

The audit finds partial conformance between the V1 Mission/Assignment/Custody baseline and Courier Finance. The accepted Finance policy is retained: first valid accepted Assignment pins policy per Shipment; primary earning belongs to the final delivering Courier only with valid Delivery Proof and custody lineage; no automatic multi-Courier split.

Three semantic blockers remain: (1) Mission-level atomic acceptance versus Shipment-scoped first Assignment; (2) missing Courier-to-Courier handoff semantics; (3) no complete proof that the Courier named by final Delivery Proof held custody at delivery time. Ambiguity remains PENDING/review. No schema, API, Migration, Contract Freeze, Physical Design Freeze, or implementation is approved.
## §165 — Mission / Assignment / Custody Handoff Semantic Contract (Session 02.58)

See [LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md).

The V1 semantic contract is:
- Assignment is one Courier's acceptance of one Mission. The Mission Shipment manifest freezes at acceptance and is accepted as a whole; each Shipment independently resolves the Assignment/Courier/accepted-at fact for policy pinning.
- Reassignment is sequential and never transfers physical Custody. Before pickup, authorized closure precedes reassignment; after pickup, physical handoff or another proven disposition is required.
- Partial Batch reassignment moves only selected Shipments into a new Mission while preserving the original manifest and unaffected members.
- Courier-to-Courier handoff requires both authenticated release and receipt confirmations for the same Shipment. The prior Custody holder remains recognized until completion.
- Final Delivery Proof must identify the physical delivering Courier and match the Shipment's recognized Custody holder at proof time.
- Unresolved lineage blocks earning release; no automatic multi-Courier split.

Semantic questions from Session 02.57 are closed by contract. Cross-app reconciliation and operation-level proof remain outstanding. No schema, ORM, API, Migration, Contract Freeze, Physical Design Freeze or Implementation Authorization is approved.
## §166 — Session 02.59 Cross-App Ownership Reconciliation

Canonical references:
- [LOGISTICS_V1_CROSS_APP_CONTRACT_RECONCILIATION.md](LOGISTICS_V1_CROSS_APP_CONTRACT_RECONCILIATION.md)
- [LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md](LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md)

Important canonical corrections:
- Current source-baseline stock owner is Stores/Product; there is no separate Inventory app in the audited repository. Logistics never mutates stock or declares returned goods sellable.
- Courier Finance is internal to Logistics; Accounting for shops/wholesalers is not a dependency. A future payment rail is a transfer adapter only and remains unselected.
- Accounts base identity, Logistics Courier operational eligibility, Notifications, Support, and Geo/Routing ownership boundaries are explicitly separated. Notification/Support owners and OTP/road-routing providers are not source-verified.
- Geo spatial primitives are reused; straight-line Haversine is not road routing or ETA.

XAPP-01/02/03/05/06/10 remain P0 blockers; XAPP-04 and XAPP-09b remain P1; XAPP-07 is deferred pending owner discovery; XAPP-08 is internal Courier Finance; XAPP-09a is reuse/no-change. OP-01..OP-34 are NOT EXECUTED. No Contract Freeze, Physical Design Freeze or Implementation Authorization is granted.

## §167 — V1 P0 Cross-App Contract Drafts (Sessions 02.60–02.63)

The current V1 logical contracts are:
- [Orders / Shipment](LOGISTICS_V1_ORDERS_SHIPMENT_CONTRACT.md)
- [Pickup / Cancellation / Custody](LOGISTICS_V1_PICKUP_CANCELLATION_CUSTODY_CONTRACT.md)
- [Return / Stock Disposition](LOGISTICS_V1_RETURN_STOCK_DISPOSITION_CONTRACT.md)
- [Recipient / OTP / Notifications](LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md)

These documents clarify domain ownership and expected semantics: Orders controls eligibility and commercial cancellation; Logistics owns Shipment and physical Custody; Stores/Product remains stock authority; OTP is scoped recipient evidence and not Custody proof; Notification delivery is distinct from business event creation. They do not prove that external owners/providers exist or have accepted the contracts.

All OP scenarios remain NOT EXECUTED. P0 owner confirmation, source conformance and runtime proof remain open. No Contract Freeze, Physical Design Freeze or Implementation Authorization is granted.


## Session 02.65 — Cross-App Semantic Clarifications

Preparation commitment is an immutable VendorOrder-level Orders snapshot sourced from Stores configuration. A VendorOrder fulfillment generation resolves to one canonical Shipment; retry is idempotent and a new generation requires explicit Orders authorization after prior-generation reconciliation. Stores owns Store actor authority; Logistics validates the actor's scoped authority before recognizing handover. Stores/Product remains stock authority; partial return is not approved. Identity/OTP and required Notification readiness are P0 gates, with owners/providers still unverified. No ORM/API/schema/Migration or implementation is authorized; all OP scenarios remain NOT EXECUTED.

## Session 02.66 — Readiness Gate

The current V1 architecture is not ready for Physical Design. The next stage is evidence closure for P0/P1 source-owner blockers, not ORM/API/schema work. Stores/Product is the audited stock authority; Courier Finance is internal; required Notifications are P0; Support is deferred; Geo/Tracking/Road Routing are P1. OP-01..OP-34 remain NOT EXECUTED. See the canonical Cross-App Review Register and Operational Proof Matrix.

## Session 02.93 — Facility Relationships & Lifecycle Semantics

Normative logical supplement: [Session 02.93 — Facility Relationships & Lifecycle Semantics](LOGISTICS_V1_SESSION_02_93_FACILITY_RELATIONSHIPS_AND_LIFECYCLE_SEMANTICS.md).

- Facility is a Logistics-recognized operational node/boundary, not an owner, operator, tenant, Store, physical address, Geo point, stock ledger or CurrentCustody identity. Its exact relationship to physical premises remains OPEN.
- FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment are independent, scoped and temporal relationship concepts. No universal one-owner/one-operator/one-tenant rule is inferred.
- CurrentCustody remains CustodyUnit-scoped and changes only through established custody-transfer proof. Facility presence/location, assignment, ownership, tenancy or operational status does not transfer custody.
- Facility identity continuity, operational availability and each relationship lifecycle are separate dimensions. Closure/retirement does not delete history, transfer custody, resolve Cause or release FacilityHold.
- Reopening, relocation, split and merge require explicit continuity/successor decisions; predecessor history and references remain preserved.
- Relationship overlap is evaluated by relationship kind, scope, capability and effective time. Conflicts are adjudicated; no last-write-wins or implicit permission is allowed.
- FAC-REL-01..18 are deterministic proof specifications only; all NOT RUN.

This is a semantic boundary/proof framework, not legal/business policy approval or physical design. LOG-557, SCR-G06/SCR-G07 and all freeze/implementation gates remain unchanged.


## Session 02.94 — Facility Relationship Source and Authority Contract

Normative logical supplement: [Session 02.94 — Facility Relationship Source, Issuer and Authority Contracts](LOGISTICS_V1_SESSION_02_94_FACILITY_RELATIONSHIP_SOURCE_ISSUER_AUTHORITY_CONTRACTS.md).

- A source assertion is qualified separately for source authenticity, issuer authority, relationship kind, exact Facility/party/scope, effective interval and evidence; authentication alone is not authority.
- FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment require distinct claim semantics. Ownership is not operational authority; tenancy is not operator assignment; operator assignment is not ownership or custody.
- Source namespace, assertion identity/revision, delivery attempt, Logistics intake operation, canonical Facility/party identity, relationship lineage, evidence revision and authority/delegation identity remain distinct.
- Effective time, source-recorded time and Logistics-observed time remain distinct. Corrections, withdrawal, suspension, termination and supersession are attributable revisions; no silent overwrite.
- Conflicts preserve all source lineages and require scoped authorized reconciliation; no last-write-wins, source-count or newest-delivery heuristic.
- FAC-SRC-01..26 are proof specifications only and NOT RUN. Actual source, issuer, legal meaning, delegation, overlap policy and evidence acceptance remain owner-gated.
- No API, payload, transport, ORM, schema, FK, index, constraint, Migration or implementation is authorized. LOG-557, H-A, SCR-G06/SCR-G07 and all freeze gates remain unchanged.


## Session 02.95 — Facility Relationship Decisions and Operational Authorization

Normative supplement: [Session 02.95 — Facility Relationship Decisions and Operational Authorization](LOGISTICS_V1_SESSION_02_95_FACILITY_RELATIONSHIP_DECISIONS_AND_OPERATIONAL_AUTHORIZATION.md).

- Distinguishes source assertion, Logistics-recognized relationship, action-specific authorization decision and operation outcome.
- Every protected action is evaluated against authenticated actor, action/resource, exact Facility/scope, relationship/source/evidence revisions, temporal freshness, operational state, policy version and operation identity.
- Recognized ownership/operator/tenant relationships are not bearer permissions. Capabilities are action-, resource-, scope- and time-specific; no role matrix or real-world grant is approved.
- Revocation/staleness triggers scoped evaluation of future work; it does not erase accepted history or silently transfer Mission, Assignment or CurrentCustody.
- Authorization snapshots preserve the exact revisions and policy known at decision time. A snapshot is audit evidence, not a durable permission token.
- Courier App is an untrusted client. Offline preparation/evidence capture is distinct from authorization; no offline protected transition is approved.
- FAC-AUTH-01..28 are proof specifications only and NOT RUN. No policy engine, API, payload, cache, transaction strategy or implementation is selected.
- LOG-557, H-A, SCR-G06/SCR-G07 and all freeze gates remain unchanged.


## §168 — Mission, Assignment Execution and Command Contracts (Session 02.96)

Normative supplement: [Session 02.96 — Mission / Assignment Execution and Command Contracts](LOGISTICS_V1_SESSION_02_96_MISSION_ASSIGNMENT_EXECUTION_AND_COMMAND_CONTRACTS.md).

- Mission offer, accepted Assignment, Stop, Shipment work item, Attempt, command operation and Custody transition are distinct identities and lifecycles.
- Assignment acceptance remains whole-manifest and freezes the offered Shipment manifest; every Shipment's progress, Pickup, Custody, Delivery, Return and earning remain independent.
- Offer delivery is not Assignment acceptance. Concurrent acceptance must yield one accepted Assignment; stale/expired/withdrawn offers cannot be accepted by a stale client.
- Stop grouping at one Store/Facility is coordination only. Every Shipment requires its own Pickup attempt and matching arrival, authorized Store handover and Courier receipt facts.
- Reassignment is sequential, preserves prior manifest/history and never transfers physical Custody. Unknown Pickup blocks pre-Pickup reassignment; after Pickup a proven handoff/disposition is required.
- Commands bind stable operation identity to Mission/Shipment/Stop/Attempt/Assignment revisions, authenticated actor, authorization, preconditions and evidence. Same identity/same semantic request converges; same identity/different content is quarantined.
- ACCEPTED, COMPLETED, REJECTED, CONFLICT, PENDING/RECONCILIATION_REQUIRED and UNKNOWN are distinct. Timeout after possible acceptance is reconciled by the original operation identity, never by blind new operation.
- Pickup's existing three-fact rule and cancellation-vs-Pickup barrier are preserved. UNKNOWN means no stock release or assumed reassignment.
- Delivery proof must match the physical CurrentCustody holder and authorized Shipment recipient/representative. Whole-Shipment return remains V1; partial receipt is discrepancy/review.
- MAC-01..40 are future proof specifications only; all NOT RUN. OP-01..34 remain NOT EXECUTED.

This is an operational logical contract only. No API, payload, state enum, identifier format, idempotency store, transport, lock, schema, ORM, Migration or implementation is selected. LOG-557, H-A, SCR-G06/SCR-G07, H2/H4 and all freeze/implementation gates remain unchanged.


## §169 — P0 Cross-App Contract Reconciliation and Evidence Gates (Session 02.97)

Normative supplement: [Session 02.97 — P0 Cross-App Contract Reconciliation and Evidence Gates](LOGISTICS_V1_SESSION_02_97_P0_CROSS_APP_CONTRACT_RECONCILIATION_AND_EVIDENCE_GATES.md).

- Reconciles P0-01..P0-06 across authoritative fact ownership, Logistics responsibility, acknowledgement semantics and source/owner/runtime proof.
- OD-01..OD-05 and OD-08 remain logical/business-policy approvals only. They do not prove source conformance or runtime behavior.
- P0-01/02/03/06 policy is CLOSED_WITH_GUARD; source/runtime remains OPEN. P0-03 source remains CHANGE_REQUIRED in the audited baseline.
- P0-04 Identity/OTP and P0-05 Notifications remain OPEN_EXTERNAL/BLOCKED; OD-06/OD-07 owner/provider are NOT IDENTIFIED.
- Cross-domain commands require stable operation identity, source revision, causal lineage, authoritative outcome, owner result reference and reconciliation by the original identity. ACCEPTED is not COMPLETED; UNKNOWN is not rejection or success.
- PG-X01..X08 and EXT-X01..X03 are proof requirements only and NOT RUN. OP-01..34 remain NOT EXECUTED.
- No new owner request/acknowledgement, provider response, source audit, PostgreSQL query/test or CI occurred.

LOG-557 remains OPEN; H-A unchanged; SCR-G06/SCR-G07 OPEN; H2 externally blocked; H4-EXECUTE BLOCKED. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED. No API, payload, ORM, schema, Migration or implementation was selected or created.


## §170 — Evidence Dispatch Readiness and ST-2 Implementation Target Preflight (Session 03.00)

Normative governance supplement: [Session 03.00 — Evidence Dispatch Readiness and Implementation Target Preflight](LOGISTICS_V1_SESSION_03_00_EVIDENCE_DISPATCH_AND_IMPLEMENTATION_TARGET_PREFLIGHT.md).

- All existing LOG-516 dispatch rows remain NOT_PREPARED. D-ORD is a bounded Orders-domain candidate but lacks a verified accountable recipient and approved route.
- D-INV is not a current V1 direct participant under LOG-527 and cannot substitute for Stores/Product authority. D-PHY does not establish Store readiness, receiving or stock-operation authority.
- No Stores/Product route for P0-01/03/06, Identity/OTP owner for P0-04, Notification owner/provider for P0-05, or Carrier provider/sandbox is verified.
- A future ST-2 Logistics implementation target requires explicit scope/authority, immutable repository/revision identity, a separately approved technical baseline, satisfied P0/physical-design prerequisites, reproducible PostgreSQL/runtime environment and source-to-build provenance.
- Framework, runtime, PostgreSQL version/extensions, isolation/locking, migration workflow, test runner and provider remain unselected.
- H4-PREPARE advanced only at documentation level; H4-EXECUTE remains BLOCKED. H2 remains BLOCKED. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.
- No owner was contacted; no request sent; no source retrieved from another repository; no evidence qualified; no implementation/test/schema/API/ORM/Migration/CI/runtime action occurred.


## §171 — H4-EXECUTE Readiness Decision (Session 03.01)

Normative gate consolidation: [Session 03.01 — H4-EXECUTE Go/No-Go and Evidence Closure Checklist](LOGISTICS_V1_SESSION_03_01_H4_EXECUTE_GO_NO_GO_AND_EVIDENCE_CLOSURE_CHECKLIST.md).

- Overall H4-EXECUTE is NO-GO; H4-PREPARE may continue at documentation level.
- Logical ownership and command semantics are stable with guards, but do not prove source conformance, owner acknowledgement or runtime behavior.
- P0-01/02/03/06 policy remains CLOSED_WITH_GUARD only; source/owner/runtime open. P0-03 source remains CHANGE_REQUIRED. P0-04/05 remain OPEN_EXTERNAL/BLOCKED.
- PD-13/SCR-G06, LOG-557, physical H-A enforcement, SCR-G07, PD-15/19 and numeric evidence gates remain open.
- **Historical correction:** Session 02.84 / LOG-554 found no source/schema/catalog evidence for the alleged `(facility_id,id)` vs `(id,facility_id)` conflict. It is not a verified source conflict. No physical key strategy has been selected; that is the actual open issue.
- PG-X01..X08, EXT-X01..X03 and OP-01..34 remain NOT RUN/NOT EXECUTED. No PostgreSQL/runtime baseline is selected.
- No ST-2 target or H7 authorization exists. H5/H6/H7 remain NOT APPROVED.


## Session 03.10 — Facility Identity / CustodyUnit / FacilityHold Canonical Consistency

Normative logical supplement: [Session 03.10 — Facility Identity / CustodyUnit / FacilityHold Canonical Consistency](LOGISTICS_V1_SESSION_03_10_FACILITY_IDENTITY_CUSTODYUNIT_HOLD_CANONICAL_CONSISTENCY.md).

- Facility remains a Logistics-recognized operational identity, distinct from physical premises, address, Store, owner, operator, tenant, external location references and CurrentCustody.
- A globally stable opaque Facility identity remains the leading logical candidate only; it is not a selected/frozen physical primary key. Address/party/reference changes do not alone create a new identity; split/merge/retirement require governed continuity/successor decisions.
- FacilityOwnership, FacilityOperatorAssignment and FacilityTenantAssignment remain separate scoped temporal relationships. No universal active-one cardinality is inferred; overlap policy remains relationship/scope-specific and OPEN.
- CurrentCustody and FacilityHold remain CustodyUnit-anchored. H-A remains at most one active Hold per CustodyUnit; sequential historical Hold lifecycles are distinct.
- Facility-to-Hold location/scope and movement behavior remain OPEN. Cause remains distinct from Hold; no automatic Hold transfer/expiry or Custody change is inferred.
- No normative contradiction was found. No key, FK, index, uniqueness rule, schema, ORM, Migration or proof was selected/executed. LOG-557/SCR-G06/SCR-G07 and all gates remain unchanged.

## Session 03.11 — Facility References in Mission / Assignment / Stop Execution Lifecycle Consistency

Normative logical supplement: [Session 03.11 — Facility References in Mission / Assignment / Stop Execution Lifecycle Consistency](LOGISTICS_V1_SESSION_03_11_FACILITY_MISSION_ASSIGNMENT_STOP_CONSISTENCY.md).

- A Stop-to-Facility reference identifies the operational Facility boundary only; it is not proof of authorization, availability, physical presence, Shipment location or Custody.
- Stop grouping requires the same recognized Facility identity and compatible operation/scope; equal Store labels, addresses, coordinates or external references do not merge Facility identities.
- Facility availability and relationship/authorization lifecycles remain separate from Mission/Assignment/Stop and Shipment work-item progression.
- Facility split/merge/relocation/retirement or successor mapping cannot silently rewrite an accepted manifest, Stop plan or Attempt; affected work requires governed continuity and authorized revision with history preserved.
- Stop/Mission progress remains derived coordination state; Shipment work items, Pickup assertions, Custody, recipient handoff and Shipment outcomes remain independent.
- Existing FAC-REL/FAC-SRC/FAC-AUTH/PIC/MAC/OP/PG proof anchors are cross-referenced; no proof ID was added or executed. LOG-557/SCR-G06/SCR-G07 and all gates remain unchanged.

This is a logical consistency clarification only. No physical Facility key/cardinality, API, schema, ORM, Migration, route policy or implementation is approved.

## Session 03.12 — Facility Authority Revocation with Active Assignment / Custody

Normative logical supplement: [Session 03.12 — Facility Authority Revocation with Active Assignment / Custody Consistency](LOGISTICS_V1_SESSION_03_12_FACILITY_AUTHORITY_REVOCATION_ACTIVE_ASSIGNMENT_CUSTODY_CONSISTENCY.md).

- Facility relationship/source revocation affects only future protected commands whose exact capability/scope depends on that qualified relationship; it does not retroactively erase accepted outcomes or automatically cancel a Mission.
- Mission/Assignment is an operational task commitment, not Facility permission, Store handover or physical Custody.
- Partial/UNKNOWN Pickup blocks NO_HANDOVER and unsafe reassignment; original operation identity must be reconciled.
- If a Courier already holds recognized Custody, authority loss does not abandon or transfer the Shipment. Custody changes only through the established Shipment-scoped delivery, two-sided handoff or separately authorized/proven return path.
- New Assignment, Facility closure, GPS/location or stale/offline client state cannot substitute for handoff, receipt or command authorization.
- Existing FAC-SRC/FAC-AUTH/MAC/OP anchors are cross-referenced; no proof ID or emergency exception is added. LOG-557/SCR-G06/SCR-G07 and all gates remain unchanged.

This is a logical consistency clarification only. No revocation grace, emergency authority, permission matrix, physical concurrency, API/schema or implementation is approved.


## Session 03.13 — Facility / Cause / Hold / Exception-Recovery Consistency

Normative logical supplement: [Session 03.13 — Facility / Cause / Hold / Exception-Recovery Consistency](LOGISTICS_V1_SESSION_03_13_FACILITY_CAUSE_HOLD_EXCEPTION_RECOVERY_CONSISTENCY.md).

- No normative contradiction was established across Facility identity/lifecycle, Cause lineage/scope, FacilityHold, CurrentCustody and exception/recovery.
- Cause remains CustodyUnit-bound; assertion-time Facility, current Facility context and proposed destination remain separate. Facility identity or location changes do not rebind or resolve a Cause.
- FacilityHold remains CustodyUnit-anchored; H-A remains at most one active Hold per CustodyUnit. Cause disposition and Hold release remain separate.
- Recovery/reconciliation is not authority, Cause disposition, Hold release, movement approval or Custody transfer. UNKNOWN is reconciled only against the original operation identity.
- LOG-557/SCR-G06/SCR-G07 remain OPEN; Option C remains recommendation only; all gates and proof statuses remain unchanged.
- Documentation-only. No schema, key, FK, index, constraint, ORM, API, Migration, test or implementation was selected or executed.


## Session 03.14 — Return / Receiving / Facility Retirement Consistency

Normative logical supplement: [Session 03.14](LOGISTICS_V1_SESSION_03_14_RETURN_RECEIVING_FACILITY_RETIREMENT_CONSISTENCY.md).

- Return instruction, Logistics transport/Custody, Store receiving/inspection and Stores/Product stock disposition/acknowledgement remain separate.
- Facility closure/retirement does not cancel Assignment, move Shipment, transfer Custody, resolve Cause, release Hold or authorize return.
- Accepted Mission/Stop/Attempt Facility references remain historical lineage; successor mapping cannot silently rewrite them.
- Whole-Shipment return remains the conservative V1 baseline; partial receipt is discrepancy/review only.
- LOG-557/SCR-G06/SCR-G07 remain OPEN; no retirement drain, destination, emergency or movement policy is selected.
- Documentation-only; no proof, physical design or implementation gate advanced.


## Session 03.15 — Facility Retirement / Command / Audit / Exception Lineage

Normative logical supplement: [Session 03.15](LOGISTICS_V1_SESSION_03_15_FACILITY_RETIREMENT_COMMAND_AUDIT_EXCEPTION_LINEAGE.md).

- Facility retirement request, qualified authority, accepted command, completed lifecycle transition and operational drain are distinct facts.
- Command outcome and Facility/Shipment/Custody lifecycle remain separate. UNKNOWN is reconciled only against the original stable operation identity.
- Audit provenance records evidence and lineage; it is not operational authority or proof of unverified physical facts. Audit success does not prove command completion; audit absence does not prove no side effect occurred.
- Exception/recovery is a review path, not retirement, NO_HANDOVER, movement, Custody transfer, Store receipt or Hold release.
- LOG-487/ASR-01..12 and SCR-G07 remain open; no audit outage, retention, retirement or emergency policy is selected.
- Documentation-only; no schema, API, proof execution or implementation gate advanced.

## Session 03.16 — Cause / Hold / Audit / Recovery / Custody Correction Lineage

Normative logical supplement: [Session 03.16](LOGISTICS_V1_SESSION_03_16_CAUSE_HOLD_AUDIT_RECOVERY_CUSTODY_CORRECTION.md).

- Cause assertion, qualification, disposition and correction remain separate attributable facts; corrections preserve original and contradictory evidence.
- H-A remains at most one active FacilityHold per CustodyUnit. Cause correction/resolution does not automatically release the aggregate Hold; release requires a separate authorized operation and current revalidation.
- Audit repair is distinguishable from original capture and cannot create authority, domain completion or physical truth. LOG-487 remains PROPOSED; ASR-01..12 NOT RUN / BLOCKED-POLICY.
- Recovery-case closure is not a domain transition. UNKNOWN remains bound to the original stable operation identity.
- Shipment/Custody corrections append lineage and preserve last recognized CurrentCustody; compensating actions require their own authorization and operation identity.
- LOG-557/SCR-G06/SCR-G07 remain OPEN. No correction authority, Hold release, audit outage/retention or movement policy is selected.
- Documentation-only; no schema, API, proof execution or implementation gate advanced.

## Session 03.17 — V1 Closure Readiness

Normative readiness crosswalk: [Session 03.17](LOGISTICS_V1_SESSION_03_17_CLOSURE_READINESS_CROSSWALK.md).

- Existing Source-Evidence Closure Plan and Operational Proof Matrix remain the sole canonical evidence/proof registers; no duplicate tracker is introduced.
- P0-01..P0-06 remain OPEN under existing dispositions. Policy, owner, source, contract, runtime and independent-review evidence are cumulative and cannot substitute for one another.
- P1-01/P1-02 remain OPEN; Support remains DEFERRED. Accounting is not a Logistics dependency.
- Facility/Cause/Hold/Audit/Custody closure uses existing proof anchors only. LOG-557/SCR-G06/SCR-G07 remain OPEN; LOG-487 PROPOSED; ASR-01..12 NOT RUN / BLOCKED-POLICY.
- No gate advanced: H4-EXECUTE NO-GO; H5/H6/H7 NOT APPROVED; Contract Freeze, Physical Design Freeze and Implementation Authorization NOT APPROVED.

## Session 03.19 — Facility Identity and Persistence Boundaries

See [Session 03.19](LOGISTICS_V1_SESSION_03_19_FACILITY_IDENTITY_DATABASE_BOUNDARY_REVIEW.md).

Facility is a Logistics-recognized operational identity distinct from premises, Store, parties, tenant, external location IDs and CurrentCustody. A globally stable opaque identity remains a candidate only. Ownership, operator and tenant are separate scoped/temporal relationships; CurrentCustody and FacilityHold remain CustodyUnit-anchored. H-A is a logical invariant, not yet a physical constraint.

The former `(facility_id,id)` / `(id,facility_id)` discrepancy is not a verified source conflict (LOG-554); neither key order is selected. The remaining blocker is the absence of an approved and evidenced physical identity/cardinality/FK strategy.

Cross-app facts remain owned by their source domains and cross the Logistics boundary through typed identifiers and versioned contracts/events; no direct FK or migration dependency on Orders, Stores/Product, Accounts/Identity or Notification is approved. No physical design, schema, ORM, Migration or gate promotion follows from this clarification. **Limited exception (owner decision AR-1, LOG-938-R4):** a Logistics model may hold a foreign key to `settings.AUTH_USER_MODEL` solely to record the identity of the acting user in Logistics audit and operational records, and that FK must use `on_delete=PROTECT`. The exception does not permit an FK to Membership, Profile, Permission or any other internal Accounts model, and does not move identity, authentication or account-state ownership out of Accounts.

## Session 03.23 — Cross-Domain Fact Ownership and Dependency Precedence

See [Session 03.23](LOGISTICS_V1_SESSION_03_23_CROSS_DOMAIN_FACT_OWNERSHIP_AND_DEPENDENCY_AUDIT.md).

Current V1 fact ownership is reaffirmed: Orders owns commercial order intent and final Order disposition; Stores owns Store identity/readiness/receiving authority; Stores/Product owns current stock facts and stock-side effects while Orders coordinates the existing upstream workflow; Accounts/Identity owns principal and authorization; Notification owns provider delivery; Carrier owns carrier assertions; Geo supplies shared spatial primitives; Logistics owns transport/Custody facts and internal Courier operational/finance semantics.

The legacy “Inventory remains authoritative” phrase in Integration Contracts §123.2 is superseded for current-source V1 by LOG-526/LOG-527: the reviewed source baseline has no installed Inventory Django app and stock resides in `stores.Product.stock`. The separate Inventory architecture is unaffected, but Logistics has no direct Inventory dependency or stock authority. No API, schema, FK, Migration, source approval, proof or implementation is selected by this correction.

## Session 03.25 — Shipment / Mission / Assignment / Custody Lifecycle

See [Session 03.25](LOGISTICS_V1_SESSION_03_25_SHIPMENT_MISSION_ASSIGNMENT_LIFECYCLE_MODEL.md).

The V1 lifecycle is explicitly orthogonal rather than one universal status:
- Shipment is one canonical VendorOrder fulfillment obligation/generation, not a physical parcel count; handling-unit cardinality remains open.
- Shipment milestones cover authorization, preparation/dispatch eligibility, execution coordination, Pickup/Custody, Delivery, Return and exception/reconciliation.
- Mission coordinates a frozen Shipment manifest and stop plan; Assignment records one Courier's accepted responsibility for that manifest.
- Custody remains a separately evidenced, Shipment-scoped physical-holder lifecycle. Assignment acceptance/closure, Stop completion or Mission closure cannot transfer or release it.
- Multi-Store sibling Shipments retain independent readiness, attempts, Custody, delivery/return and earning outcomes. Mission/Stop grouping is coordination only.
- Logistics operational completion, Stores receipt/inspection, Stores/Product stock effect and Orders commercial completion remain separate owner facts.

No universal Shipment enum, package cardinality/split policy, API/schema, ORM, FK, constraint, Migration, test or implementation is selected. Existing P0/gate dispositions are unchanged.

## Session 03.26 — Terminal Outcome and Hold Boundaries

See [Session 03.26](LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md).

Operational Cause/FacilityHold, Courier earning hold and payout reservation/UNKNOWN are separate controls with separate identities, authorities and scopes. They do not automatically propagate into one another. Shipment operational outcomes, Store receipt/inspection/stock, Orders commercial disposition and Courier Finance postings remain distinct terminal facts. Valid final delivery proof plus complete Custody lineage remains the earning trigger; accrual is PENDING, not immediately AVAILABLE. Existing policies and all P0/gate dispositions remain unchanged.

## 124. V1 Delivery Responsibility — PinMarket Courier Operation (LOG-599, Session 03.29, 2026-11-30)

**Accepted owner scope decision.** For PinMarket V1 customer orders, the last-mile physical delivery operator is the PinMarket-managed courier operation. This supersedes the Store-managed-only V1 policy observed in the separate Product source during Session 03.28. The historical source observation remains true for its pinned commit; Product-side policy and code must be revised independently.

### 124.1 Operational boundary
- Orders owns commercial eligibility, VendorOrder generation, cancellation and refund intent.
- Each eligible VendorOrder fulfillment generation maps to its own canonical Logistics Shipment. A multi-Store parent Order may coordinate multiple independent Shipments.
- Logistics owns Mission coordination, Courier Assignment, recognized Shipment Custody, delivery/return transport evidence and Courier operational/earning facts.
- Stores owns Store readiness, pickup authorization, handover and receiving/inspection facts. Stores/Product owns stock and stock disposition.
- Store hours/open status, VendorOrder processing/shipped labels, delivery fee and notification delivery are not package readiness, pickup authorization, carrier acceptance, Custody transfer or delivery proof.
- Store-managed and third-party carrier delivery are not the V1 default. The legal employment/contracting model of PinMarket couriers is not selected by this decision.

### 124.2 Assignment replacement and custody safety
- Mission coordinates a frozen manifest; Assignment expresses courier responsibility; Custody expresses the recognized physical holder. These are orthogonal facts.
- Before Pickup, replacement requires authoritative terminal NO_HANDOVER for the original pickup operation. UNKNOWN, timeout, silence or missing evidence is fail-closed.
- After Pickup, Assignment replacement does not transfer Custody. A distinct attributable physical courier-to-courier handover and Logistics reconciliation are required before the new courier becomes recognized holder.
- Customer must not be charged an additional replacement surcharge. Base delivery price, Store fee, courier compensation, platform commission and subsidy are separate policies and remain OPEN unless independently decided.

### 124.3 Recipient and delivery proof
Delivery to an authorized representative/delegate is permitted. Proof is Shipment-scoped and must independently verify the delivery purpose/code, preserve courier authentication and Custody lineage, and record the permitted delegate/recipient reference, handoff time and location. OTP/code success alone is not a Custody transition or proof that the authenticated courier performed the handoff.

### 124.4 Scope and implementation non-claims
LOG-599 does not approve Product source changes, Orders/Stores owner contracts, endpoints, event schemas, provider integrations, physical keys, FK/ORM/schema/DDL, Migrations, tests, runtime proof or implementation. P0 and all existing evidence/freeze gates retain their prior status. Product repository changes remain outside this repository/workstream.


## 125. V1 Hybrid Courier Dispatch Policy (LOG-600, Session 03.34, 2026-11-30)

**Accepted owner policy; logical behavior only, not a provider contract or implementation.**

1. Logistics automatically evaluates source-backed Courier eligibility and produces an ordered candidate set for a dispatchable Mission.
2. The system issues an offer to a candidate. Offer creation, delivery, candidate ranking and notification are not Assignment acceptance. An authoritative explicit Courier acceptance is required under the existing Mission/Assignment contract.
3. Courier decline and offer expiry use the existing operation identity and reconciliation model. TTL, offer fan-out, sequencing/concurrency, notification channel and retry schedule remain OPEN.
4. An authorized Fleet Operations operator may intervene only through a separately attributable and auditable command for an exceptional case. This command cannot bypass source-backed eligibility, action-specific authority, frozen Mission manifest, accepted-assignment uniqueness, Pickup/NO_HANDOVER or Custody invariants.
5. Missing, stale, contradictory or UNKNOWN eligibility/authority facts fail closed for the affected candidate/action. Ranking is not a substitute for qualification.
6. No scoring weights, fairness policy, capacity numbers, geography, hours, staffing, SLA, compensation or pricing are selected.

The policy reuses the existing Session 02.96 Mission/Assignment/offer/acceptance semantics and does not create a parallel state machine. LOG-599 and all Pickup/Custody replacement safeguards remain binding. OP-01..OP-35, P0/P1, source/owner/runtime and all freeze/implementation gates retain their previous status. No source/provider contract, API, payload, schema, ORM, Migration, test or implementation is approved.


## 126. V1 Courier Recruitment, Admission and Operational Activation (LOG-601, Session 03.35)

**Accepted owner direction; logical admission boundary only.**

- V1 Couriers are recruited through a PinMarket-controlled collaboration/application process. The PinMarket website is the proposed public entry point.
- Application or account creation is not Courier approval, operational activation, Dispatch eligibility or authority to accept Missions.
- Keep these facts separate: application; identity/document verification; authorized PinMarket admission decision; operational activation; current Mission-specific Dispatch eligibility; Mission offer acceptance.
- Only an explicitly approved and operationally activated Courier may enter the candidate pool. Mission-specific eligibility must still be checked using current, authoritative facts.
- Authorized decisions to decline, suspend or deactivate operational eligibility must be attributable and auditable. Appeal/reinstatement policy remains OPEN.
- No required document, age, vehicle, licence, insurance, background-check, training, safety, legal engagement, compensation, privacy/retention, provider, reviewer SLA or numeric eligibility criterion is selected.
- Do not collect sensitive/excessive applicant data without defined purpose, lawful basis, minimization, access, retention and accountable Legal/Privacy/Identity review.
- LOG-601 does not imply website/Accounts/Identity implementation; those changes belong to the separately governed Product workstream. LOG-599/600 and all Mission/Assignment/Pickup/Custody invariants remain binding. Proof, source, gate, freeze and implementation status remain unchanged.


## 127. V1 Courier Transport-Mode Scope (LOG-602, Session 03.36, 2026-11-30)

**Accepted owner scope decision; logical boundary only, not vehicle qualification policy or implementation.**

- V1 PinMarket-managed Courier operations include **motorcycles and cars**.
- **Bicycles and cargo bicycles are outside V1 operational scope**. They must not be offered, assigned or silently treated as a fallback. Future architectural extensibility is retained without committing to a future launch.
- Keep Transport Mode separate from Vehicle Registration/Qualification and from Mission-specific Courier Eligibility.
- Motorcycle and car capacity, supported goods, equipment, geography, operating hours and safety constraints are separate evidence-backed policy inputs. No shared capacity assumption or numeric threshold is approved.
- A vehicle record or uploaded document does not prove legal qualification, current validity, ownership/permission, insurance or safety compliance.
- LOG-601 admission/activation and an approved mode do not guarantee eligibility for a specific Mission; current authoritative predicates remain required under LOG-600.
- Licence, age, insurance, inspection, training, legal engagement, compensation, privacy/retention, provider and numeric operating criteria remain OPEN for their accountable owners.
- LOG-599/600/601 and all Shipment/Mission/Assignment/Pickup/NO_HANDOVER/Custody invariants remain unchanged. OP/P0/Gate/Freeze/Implementation statuses remain unchanged; no Product source or implementation artifact was changed.


## 128. V1 Courier Eligibility Policy Framework (LOG-603, Session 03.37, 2026-11-30)

**Accepted policy framework; logical eligibility boundary only, not a legal/vehicle qualification specification or implementation.**

V1 Dispatch eligibility is layered:

1. Application received.
2. Authoritative identity/verification result sufficient for the approved operational purpose.
3. Authorized PinMarket admission approval.
4. Explicit operational activation.
5. Current vehicle/mode qualification for an approved V1 mode (motorcycle or car).
6. No effective suspension/deactivation or other authoritative blocking state.
7. Current Mission-specific eligibility.
8. Separate explicit Offer acceptance before Assignment.

Universal logical safeguards:
- application/account existence, uploaded documents, ranking score or previous Mission acceptance cannot imply admission or eligibility;
- admission/activation must be attributable, authorized, current and auditable;
- vehicle registration/recording does not itself prove qualification or legal validity;
- required stale/missing/contradictory/UNKNOWN facts fail closed;
- a Courier may be active yet ineligible for a specific Mission;
- future contracts must preserve source revision, effective time, expiry/revocation and reconciliation semantics.

Motorcycle and car qualification inputs remain separate. Capacity, goods compatibility, equipment, geography, hours and safety constraints require separate owner-approved, evidence-backed policies. No legal or numeric criterion is selected. LOG-602's bicycle exclusion remains binding.

LOG-603 does not authorize Product/Identity implementation, data collection, legal policy, API/schema/ORM/Migration, tests or runtime proof. All existing proof/gate/freeze/implementation statuses remain unchanged.



## 129. V1 Vehicle Qualification for Motorcycle and Car (LOG-604, Session 03.38, 2026-11-30)

**Accepted qualification framework; logical boundary only, not a legal specification or physical implementation.**

Vehicle qualification is a distinct layer between vehicle registration/recording and Mission-specific Courier eligibility.

Required semantic evidence categories:
- stable vehicle identity and approved V1 transport mode;
- authoritative ownership or permitted-use authority where applicable;
- current validity/effective period;
- separately approved inspection/roadworthiness evidence where required;
- separately approved insurance evidence where required;
- separately approved mode-specific equipment/fitness evidence where required;
- effective suspension/revocation/blocking state.

Each source-backed fact must preserve issuer/source, revision, effective time, expiry when applicable, revocation/supersession and reconciliation lineage. Missing, stale, contradictory or UNKNOWN required facts fail closed.

Motorcycle and car remain separate qualification policies even if they share the same semantic evidence categories. A qualified vehicle does not automatically satisfy Mission-specific capacity, goods compatibility, equipment, geography, hours or other constraints.

LOG-604 does not select age, licence class, insurance type/coverage, inspection frequency, training/background, legal engagement, numeric capacity, geography, hours, SLA, compensation, provider, privacy/legal basis or retention. It also does not authorize API/wire schema, ORM, FK/index/check constraints, Migration, tests or runtime implementation.

LOG-602 and LOG-603 remain binding. OP-01..OP-35 and all P0/P1/Gate/Freeze/Implementation statuses remain unchanged.



## 130. Vehicle Qualification Source / Owner Contract (LOG-605, Session 03.39)

**Accepted source/owner boundary; not an external source acknowledgement or implementation.**

Vehicle qualification facts consumed by Logistics must be attributable to an accountable authoritative source. The contract boundary preserves:

- stable Courier principal and vehicle references;
- approved transport mode and fact type;
- source/issuer and source revision/version;
- effective-from and expiry where applicable;
- revocation/supersession;
- reconciliation timestamp and lineage;
- correction/replacement history.

A reconciliation timestamp proves only when Logistics observed/reconciled a source state; it does not extend the source fact's validity.

Freshness is source/owner-defined. No TTL is invented where the source provides no expiry. Conflicting required facts remain UNKNOWN/invalid until authoritative resolution, and an older late-arriving revision cannot overwrite a newer authoritative revision. Effective suspension/revocation/blocking fails the affected qualification predicate.

A source outage without current authoritative evidence does not justify fabricated current qualification. Vehicle qualification remains separate from Courier admission, operational activation, Mission eligibility, Offer acceptance, Assignment and Custody.

LOG-605 does not select any external provider, governmental/insurance source, legal threshold, freshness window, API/wire schema, database design, Migration, test or runtime implementation. LOG-604/603/602 remain binding.


## 131. Vehicle Qualification Evidence Intake Outcome (Session 03.40)

Session 03.40 performed the evidence-intake step required by LOG-605 against the authorized Logistics canonical documents and the current Product decision record. No authoritative, attributable source evidence was found that closes any required vehicle-qualification dependency.

Accordingly, the following remain **OPEN_EXTERNAL**: vehicle identity/registration source, ownership/permitted-use authority, validity/expiry, inspection/roadworthiness, insurance, mode-specific equipment/fitness, suspension/revocation/blocking source, source revision contract and freshness policy.

Product's DM-058/DM-059 delivery-pricing decisions are not vehicle-qualification evidence. Generic courier/shipping references do not establish a legal or operational vehicle policy. No provider, governmental registry, insurer, inspection authority, licence rule, legal threshold or TTL is inferred.

LOG-602/603/604/605 remain binding. Mission-specific capacity, goods compatibility, geography and operating-hours decisions may proceed as owner-policy questions, but executable/current eligibility still requires source-backed facts before implementation. No API/schema/ORM/Migration/test/runtime implementation or Product modification is authorized by this session.


## 126. LOG-784 — Recipient authority and final DeliveryProof policy

**Owner-approved logical policy; no physical model or implementation authorization.**

- Final delivery for each PinMarket V1 Shipment requires a one-time, Shipment- and FINAL_DELIVERY-purpose-bound credential for the authorized Recipient or a separately authorized delegate.
- Tracking OTP, if required by a future access policy, is a distinct purpose and cannot be substituted for final-delivery proof. Tracking OTP is not mandated by this decision.
- Guest Recipient is supported with least-privilege access to the exact Shipment. Orderer, payer, buyer/account holder and Recipient remain distinct.
- Delegate delivery requires an attributable, verifiable and bounded Shipment/purpose grant. OTP/phone possession alone does not confer delegate authority.
- **V1 mode follows LOG-599 / §124:** the last-mile operator is the PinMarket-managed Courier operation. Store-managed delivery is not a V1 mode. Store readiness, pickup authorization and handover are Store-owned facts, not final delivery proof. A Store-nominated Courier remains governed by Logistics eligibility, Assignment, Custody and proof.
- Logistics final DeliveryProof must separately authenticate the Courier, match the recognized CurrentCustody holder at proof time, preserve Custody lineage, identify the permitted Recipient/delegate reference, and record attributable handoff time/location. Code success, GPS, Mission completion or Assignment closure alone is insufficient.
- Orders retains commercial VendorOrder status and immutable Recipient snapshots; Logistics owns Shipment-scoped final proof. Orders completion must be guarded by matching authoritative proof.

Identity/OTP and Notification source owners/providers, delegate grant issuer/consent, threat-model parameters, privacy/retention, physical schema and API remain open. This policy does not close OP-20..OP-24/35, approve Contract/Physical Design Freeze, or authorize implementation.


## 127. LOG-785 — Identity / OTP / Notification source qualification

The current Accounts implementation provides password login using a normalized Iranian mobile identifier. Format validation is not verified-phone evidence. The UserAddress.phone_number field is contact data, not recipient identity proof. The current Django settings, URL map, requirements and repository tree do not evidence a Notification app/provider; the configured email backend is console-only. These are repository-scoped findings, not proof that no external service exists.

The existing modular-monolith boundary is unchanged: Accounts remains the source owner of base account identity and only verified-phone claims it actually exposes; Orders owns order-time Recipient snapshots; Logistics owns Shipment-scoped authorization and DeliveryProof; a real shared Notification service owns channel transport/receipts/retry. Logistics must not create a parallel sender or simulate phone verification. External owners and approved routes are not identified, so D-ID/D-NOT remain NOT_PREPARED. No physical design or implementation is authorized by this audit.

## 128. LOG-786 — Iran SMS and shared Notification architecture

PinMarket owns the shared product capabilities Identity and Notification. Accounts owns account-phone verification; Logistics owns Shipment-scoped final-delivery challenge and DeliveryProof; Notification owns provider adapters, credentials, templates, outbound transport, delivery receipts and retries. These are logical boundaries; no additional Django app or service is authorized by this decision.

Initial SMS market is Iran. Arianet is the preferred technical pilot candidate, Kavenegar fallback, neither selected or contracted. Keep provider integration behind a shared provider-neutral interface. Challenge generation, validity, expiry, attempts and consumption remain in PinMarket application state; the SMS vendor is a transport only. Transport acceptance or delivery receipts do not constitute recipient proof or Shipment completion. Do not create a parallel SMS sender inside Logistics.

Provider selection and physical implementation remain conditional on owner-controlled account activation, service-line/template approval, actual multi-operator delivery tests, production egress reachability, contractual/security/privacy review and threat-model approval.

## 129. LOG-787 — Internal Identity / Delivery Challenge / Notification boundaries

This logical boundary refines LOG-784..LOG-786 without changing the approved Logistics one-app modular-monolith architecture.

- **Accounts** owns account identity and verified-account-phone claims only when actually verified and attributable. Existing mobile-format validation or password login is not proof of phone control.
- **Orders** owns immutable Recipient/contact/destination snapshots and commercial VendorOrder status; a guest Recipient need not be an Accounts user.
- **Logistics** owns the Shipment-specific FINAL_DELIVERY challenge lifecycle, Recipient/delegate authorization and final DeliveryProof. It separately authenticates the Courier and matches the exact recognized CurrentCustody holder.
- **Shared PinMarket Notification** owns outbound channel transport, provider adapters/credentials, templates, delivery receipt normalization and retries. It is a product-wide capability whose package/deployment location must be decided in integrated PinMarket architecture, not presumed to be a new Logistics app.
- **Provider** is an untrusted transport boundary. It cannot own OTP validity, Recipient authority, Custody or commercial status.

A test-only Mock Provider is permitted as a deterministic in-process contract-test double. It has no network behavior, cannot be a production fallback and cannot satisfy external-provider evidence. Missing production provider configuration fails closed.

No package placement, API endpoint, physical entity, schema, migration, secret mechanism or global freeze is selected by this logical clarification.

## 130. LOG-788 — FINAL_DELIVERY OTP threat model and security baseline

The FINAL_DELIVERY challenge is a Shipment-bound proof factor, not an account-login factor and not a substitute for Recipient authority or physical handoff evidence.

Threat coverage includes online guessing, replay and concurrent verification, purpose/Shipment substitution, Recipient/contact changes, compromised Courier sessions, Custody changes, SIM swap/number recycling, SMS bombing, provider ambiguity, forged callbacks, privacy leakage and account enumeration.

Proposed starting values (not owner-approved): six decimal digits generated cryptographically; five-minute expiry; five incorrect attempts per challenge; 60-second resend cooldown reusing the same active code and expiry; bounded generation and verification limits across Shipment, destination, actor and IP. Numeric limits are recorded in LOG-788 and require owner approval and operational calibration.

Mandatory controls: keyed HMAC storage with secret pepper, constant-time comparison, unguessable challenge reference, atomic attempt/one-time consumption, invalidation on Shipment/Recipient/delegate/Custody authority changes, privacy-safe logging and fail-closed provider outage behavior. SMS is only a time-bound phone-possession signal; it is not strong identity proof. Notification/Provider transport status cannot create DeliveryProof or complete Orders.

No physical model, endpoint, key storage implementation, retention duration or numeric production policy is frozen. No code or tests were authorized in this stage.

## 131. LOG-789 — DelegateGrant authority and lifecycle boundary

DelegateGrant is a Shipment-scoped, purpose-limited authority fact, not a phone-verification result or delivery evidence. Only the current Recipient authority represented by the Orders-owned snapshot (or a separately evidenced Orders-authorized representative) may initiate it. Orderer, payer, buyer/account holder, Store, Courier and support have no implied grant authority. Logistics evaluates and enforces the grant; Orders remains source owner for Recipient snapshots and amendments.

The proposed V1 flow is explicit grantor action -> contact-bound delegate invitation -> explicit delegate acceptance -> ACTIVE grant. PENDING_ACCEPTANCE confers no authority. Account and guest Recipient paths require an attributable Shipment-scoped authority context; OTP/phone possession alone cannot create authority. Current Accounts source does not provide verified-phone provenance or a guest Recipient capability, so these are logical requirements pending source-owner contracts.

Recommended scope: one Shipment, one delegate, FINAL_DELIVERY only, no re-delegation, at most one pending invitation and one active delegate. A replacement activates only after acceptance and atomically supersedes the prior active grant. Grantor and delegate may revoke before consumption. Expiry windows remain OPEN.

At final delivery, the challenge binds the active grant; grant consumption, one-time challenge consumption and DeliveryProof creation must be atomic. CurrentCustody change invalidates the challenge but does not by itself revoke Recipient delegation. No package, physical schema, API, migration or implementation is approved. See Decision Log LOG-789 and Integration Contracts §146.

## 132. LOG-790 — Recipient Amendment authority and stale-proof prevention

Orders alone commits the authoritative Recipient/contact/destination amendment and advances its authority/snapshot version. A user request is not an amendment: pending, rejected or unverified requests do not invalidate existing grants/challenges or pause delivery. Requester eligibility, cutoff, consent and field-level policy remain Orders-owned OPEN decisions.

Once a valid amendment is committed for a Shipment, Logistics invalidates prior-version PENDING/ACTIVE DelegateGrants and every outstanding FINAL_DELIVERY challenge, including already-issued OTPs. New proof must bind the current Recipient authority version and, if delegated, the exact ACTIVE DelegateGrant. Stale versions fail closed. The change does not reassign Courier, Mission, Assignment or Custody; an in-flight Courier follows existing exception/reconciliation handling pending separately approved operational policy.

Race rule: the first authoritative durable commit wins. Amendment first means old-version DeliveryProof is rejected; DeliveryProof first remains immutable and cannot be retroactively erased by a later amendment. Overlap requires a cross-domain linearizable/fenced authority check; delayed events must be monotonic and idempotent. No physical mechanism is selected. See Decision Log LOG-790 and Integration Contracts §147.

## 133. LOG-791 — Orders Recipient Amendment source boundary

Current Product/Orders main source (qualified at commit `1e0a46d5f47fc2f76c32cdeab16694a169a1d576`) creates Order with recipient name, phone, address and optional coordinates from a login-required checkout. The data is copied from checkout/UserAddress into the Order; later UserAddress edits are not an Order amendment. The inspected Order routes expose no post-creation Recipient amendment operation, authorization policy, cutoff, consent, version/event or per-VendorOrder fan-out contract. Accounts User.mobile is a login identifier, not verified-phone evidence.

Therefore LOGISTICS cannot implement or consume a Recipient Amendment today. Keep LOG-790's committed-amendment invalidation rules as future contract requirements only. A mere request or address-book edit does not change authority or revoke DelegateGrant/OTP. Until Orders publishes a verified authorized amendment fact, preserve the last committed Order recipient snapshot and fail closed on unresolved conflicts. See Decision Log LOG-791 and Integration Contracts §148. No implementation authorized.


## §133 — Recipient Amendment consumption boundary (LOG-792)

The amendment policy belongs to the authoritative order/fulfillment domain, not Logistics. Logistics consumes only a committed, attributable, monotonic, idempotent fact scoped to the exact affected Shipment(s). A pending/requested/rejected/withdrawn amendment has no effect on Recipient authority, DelegateGrant or FINAL_DELIVERY challenges.

On an accepted committed amendment, Logistics invalidates old-authority grants and outstanding final-delivery challenges, rejects stale authority, preserves historical evidence, and does not silently change Mission, Assignment or physical Custody. Parent-order edits do not imply fan-out to every Shipment. Completed DeliveryProof remains immutable; post-completion correction is a separate process.

LOG-792 is an owner decision package, not approval of requester eligibility, fields, cutoff, consent, fan-out, retention, event/API schema or physical mechanism. Owner input is required before Contract Freeze. No implementation authorization is granted.


## §134 — LOG-793: approved amendment-request initiators

The owner approved three categories that may initiate a Recipient-amendment request: the current Recipient, the buyer/orderer, and an explicitly authorized representative. This is request-initiation permission only, not authority to approve or commit an amendment. The authoritative order/fulfillment source must validate attributable authority for the exact scope and alone determines whether the amendment is committed. Logistics consumes only the committed authoritative fact; uncommitted requests do not alter Recipient authority or invalidate grants/challenges. RA-02..RA-09 remain open. No API, source event, schema, physical mechanism or implementation is approved. See Decision Log LOG-793.


## §135 — LOG-794: owner-approved amendable Recipient fields

The owner approved amendment requests for Recipient name, contact/phone, delivery address and destination coordinates. These are not an unrestricted replacement of the full Recipient snapshot: each field/group requires its own validation. A new contact must be validated independently; address and coordinates must be mutually consistent; and destination changes must pass a Logistics serviceability check before the authoritative order/fulfillment source commits them. This approval does not alter requester authority, source ownership, lifecycle cutoff, new-Recipient consent or Shipment scope. RA-03..RA-09 remain open. No API/schema or implementation is authorized. See Decision Log LOG-794.


## §136 — LOG-795: Recipient Amendment lifecycle cutoff (owner-approved)

The normal amendment window starts after Order creation and ends at verified physical Store-to-Courier package handover for the affected Shipment. Payment, Store acceptance/preparation, Courier assignment and Courier en-route status alone do not close the window. When a Courier is assigned or en route, any accepted change must be re-qualified against the active Mission/Assignment and operational feasibility; it cannot silently rewrite an in-flight instruction.

After Store-to-Courier handover, normal amendment is prohibited. A post-handover change can only be considered through an explicit Operations-controlled exception path with authorization, safety/feasibility review and audit. After confirmed delivery, amendment is prohibited; disputes and record corrections are separate processes and cannot rewrite immutable delivery evidence. RA-01..RA-03 are closed; RA-04..RA-09 remain open. No API or implementation is authorized.


## §137 — LOG-796: no separate new-Recipient consent workflow in V1

The owner deferred a separate consent/acceptance step for a newly named Recipient or changed Recipient contact from V1. Do not add a dedicated approval workflow, challenge, endpoint or state machine solely for new-Recipient consent.

This is a scope deferral, not a waiver of requester authorization, authoritative source-owned validation/commit, RA-02 field-specific validation of changed contact data, or existing FINAL_DELIVERY authority and proof controls. The system must not interpret the absence of a separate workflow as evidence that the new Recipient consented. Reassess in a later version if operational, privacy, security or legal evidence requires it. RA-01..RA-04 are closed for V1 (RA-04 deferred); RA-05..RA-09 remain open. No implementation is authorized.


## §138 — LOG-797: Recipient Amendment is Shipment-scoped by default

For a multi-Store parent Order, an accepted Recipient Amendment affects only the specifically identified Shipment by default. It does not automatically propagate to sibling Shipments or other Stores. The authoritative order/fulfillment source must explicitly identify the affected Shipment scope in its committed amendment fact; Logistics must not infer parent-Order-wide fan-out.

Recipient-authority version advancement, invalidation of prior-version DelegateGrants and outstanding FINAL_DELIVERY challenges, and any active Mission/Assignment re-qualification remain limited to that explicit Shipment scope. Any future broader multi-Shipment operation would require an explicit, separately defined scope; it is not implied by this V1 default. RA-01..RA-05 are closed for V1 (RA-04 deferred); RA-06..RA-09 remain open. No API, schema or implementation is authorized.


## §139 — LOG-798: owner-approved in-flight Courier / Custody handling

Before physical Store-to-Courier handover, preserve the existing Mission and Assignment and re-qualify an accepted amendment against the active Mission/Assignment, revised destination and operational feasibility. Never silently rewrite an in-flight instruction.

After handover, the normal amendment window is closed under RA-03. If a separately authorized post-handover Operations exception is considered, stop delivery to the former Recipient/destination. The Courier retains the package and operational responsibility pending an authorized Operations decision. Only an authorized Operations decision-maker, after safety and feasibility review, may approve continuation to the amended destination, controlled route change or return. Automatic reassignment, Custody transfer, route change or return is prohibited. Record the authority, rationale, review and resulting actions for audit. No new state machine, API, endpoint, event, schema or implementation is defined. RA-01..RA-06 are closed for V1 (RA-04 deferred); RA-07..RA-09 remain open. No freeze or implementation authorization is implied.


## §140 — LOG-799: owner-approved Recipient Amendment audit principles

Recipient Amendment and related Operations exception decisions require attributable, append-only audit history. At the logical level, preserve requester identity/category and authority-evidence reference; prior/resulting Recipient-authority versions; relevant timestamps; reason; validation and review outcomes; decision result; responsible decision-maker and authority reference; and any Operations disposition, rationale and resulting actions. Preserve historical handover, Assignment, Custody and DeliveryProof facts rather than rewriting them.

Application logs must not contain OTPs, passwords, secret keys, authentication credentials or unnecessary raw personal/contact data. Retain only minimum data and attributable references required for the approved purpose.

The exact retention period, deletion schedule and legal basis are explicitly deferred pending applicable legal/regulatory and approved platform retention-policy review. This is a logical policy decision only: no storage/audit technology, cryptographic mechanism, physical schema, endpoint, event envelope, access matrix or implementation is selected. RA-01..RA-07 are closed for V1 (RA-04 deferred; RA-07 retention duration deferred); RA-08..RA-09 remain open. No freeze or implementation authorization is implied.



## §141 — LOG-800: owner-approved Recipient Amendment event guarantees

A future committed Recipient Amendment fact consumed by Logistics must have a unique event identity; identify the exact Amendment and Shipment scope; expose comparable prior/resulting Recipient-authority versions; become consumable only after authoritative commit; support idempotent replay; preserve authoritative commit order independently of message arrival order; and permit reconciliation against the authoritative current committed version/state.

These are logical guarantees only. They do not select an event transport, broker, outbox, API, schema, payload envelope, version encoding, fencing/CAS mechanism, retry policy or storage technology. Those choices belong to the later source/consumer contract and physical-design work. RA-01..RA-08 are closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis deferred); RA-09 remains open. No freeze or implementation authorization is implied.



## §142 — LOG-801: post-delivery correction and dispute boundaries

Once delivery is recorded for a Shipment, the normal Recipient Amendment path is closed. Post-delivery handling has two distinct logical paths:

- **Correction Record** handles administrative/informational errors. It references the original record and exact Shipment, preserves prior and corrected values with reason, requester, authorized reviewer/decision and timestamp, and never overwrites the original order/event/handover/Custody/DeliveryProof history. A correction does not establish a recipient identity change or prove delivery to another person.
- **Dispute Case** handles claims such as non-receipt, delivery to an allegedly unauthorized person or disagreement with recorded delivery. It references the original Shipment and DeliveryProof. Opening it does not reverse delivery status, delete/invalidate proof or rewrite evidence. Authorized Operations reviews available evidence and records a separate outcome: substantiated, rejected or inconclusive/unresolved.

The buyer, current Recipient or explicitly authorized representative may submit either request; submission is not acceptance. Final disposition is reserved to authorized Operations, not the Courier or Store acting alone. Outcomes may inform later support/commercial handling, while refunds, compensation, liability allocation and financial remedies remain outside RA-09 and need separate policy decisions. Filing windows, case retention and legal conclusions remain deferred to legal/regulatory and approved platform-policy review.

Correction, Dispute and Recipient Amendment are separate concepts. This section defines logical boundaries only; it selects no model, schema, endpoint, workflow engine, evidence technology or implementation. RA-01..RA-09 are closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis deferred). No freeze or implementation authorization is implied.



## §143 — LOG-802: Recipient Amendment cross-decision reconciliation and blockers

The owner-approved RA-01..RA-09 policies are mutually consistent at the logical level. The coherent flow is: eligible actors may initiate requests but do not approve them; the authoritative order/fulfillment source alone validates and commits; committed changes identify exact Shipment scope and advance its authority version; Logistics consumes committed facts and applies only the Shipment-scoped effects; normal amendment ends at verified physical Store-to-Courier handover; post-handover handling requires an explicit Operations exception; after delivery, additive Correction Records and separate Dispute Cases preserve original DeliveryProof.

The following blockers prevent a reviewable/frozen source-consumer contract:

1. **Source scope mismatch:** current Orders source qualification (LOG-791 / Integration Contracts §148) found recipient attributes on the parent Order, no evidenced post-creation amendment operation, and no versioned amendment event. V1 requires Shipment-specific scope. Orders must define the authoritative mapping/snapshot semantics for a Shipment-scoped amendment without implicit parent fan-out.
2. **Final-delivery race:** LOG-800 logical event guarantees do not replace LOG-790's cross-domain linearization requirement. A durable authoritative winner must be established between amendment commit and final DeliveryProof creation; arrival order is insufficient. If fencing/current-version validation cannot guarantee a single winner, final delivery fails closed.
3. **Serviceability qualification freshness:** Logistics must qualify destination serviceability before source commit. The future contract must bind qualification to the exact Shipment and destination/version and define its validity/freshness against the source commit attempt.
4. **Post-handover exception authority:** the future contract must bind an authorized Operations disposition (continue, controlled route change, return) to the authoritative Recipient authority/version and final-delivery controls without bypassing Orders ownership or rewriting Custody/DeliveryProof history.

Post-delivery Correction Records are additive references/annotations. They cannot overwrite Orders-owned facts; correction of an Orders-owned fact must be accepted by its authoritative owner while retaining the original historical value. Dispute adjudication remains within authorized Operations; financial remedies remain separate.

No new owner policy is introduced by LOG-802. No physical mechanism, endpoint, schema, event envelope, model or implementation is selected. RA-01..RA-09 remain closed for V1 with explicit deferrals. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.



## §144 — LOG-803: proposed Parent Order to Shipment Recipient authority mapping

**PROPOSED LOGICAL MODEL — OWNER REVIEW REQUIRED; NOT FROZEN.** Treat Recipient data captured at checkout as the Parent Order's original order-level intent/snapshot. When Orders/fulfillment establishes each exact fulfillment unit/Shipment scope, the authoritative source establishes an independent initial Recipient-authority snapshot/version for that scope. Each Shipment's authority history is independent. A committed amendment identifies one exact source Shipment/fulfillment scope and advances only that scope; no sibling Shipment or Store is implicitly changed. Parent Order checkout history remains unchanged by Shipment-scoped amendments.

Logistics maps its operational Shipment to the corresponding authoritative source scope and consumes its committed snapshot/version as a projection only. It does not author or independently commit Recipient authority. If a request arrives before the exact scope exists, it may remain a request but cannot be committed/published as a Shipment amendment or advance Logistics authority until the source can identify the exact scope. The stable scope identity and mapping remain to be defined by the source/consumer contract; no physical identifier or 1:1 database relationship is selected.

This proposal resolves the semantic mismatch without claiming that the current Orders source already implements it; LOG-791 found no post-creation amendment capability/versioned event in the inspected source revision. Confirm with the owner before treating this mapping as approved. No physical design or implementation is authorized.


## LOG-804 — V1 Recipient-change scope reduction (2026-12-03)

### V1 rule

- Orders remains the sole authoritative owner of order and Recipient facts. Logistics consumes delivery instructions and must not maintain a competing editable Recipient authority.
- V1 starts with the Recipient details committed at checkout.
- A narrow correction before verified physical Store-to-Courier handover may be supported only when Orders can provide the authoritative current instruction. A changed destination must pass a basic Logistics feasibility/serviceability recheck before it is acted upon.
- After verified handover, the normal change path is closed. An exceptional operational response, if needed, is manual, explicitly Operations-authorized and minimally audited; it must preserve current Courier Custody and must not silently rewrite handover or delivery evidence.
- If the authoritative current Recipient/destination cannot be established, fail closed and do not apply the requested change.

### Explicitly deferred beyond V1

Dedicated post-delivery Correction Record and Dispute Case workflows; elaborate per-Shipment Recipient authority/version histories; amendment-specific event ordering, fencing and reconciliation machinery; extensive audit schema/retention/legal workflows; and the proposed LOG-803 Parent-Order-to-Shipment authority mapping as a required V1 capability. RA-01..RA-09 remain preserved as future design history and do not impose V1 implementation obligations. This scope reduction does not weaken existing FINAL_DELIVERY controls, authorization/proof requirements, or immutability of physical handover, Custody and DeliveryProof facts. No new schema, endpoint, event, model or implementation is authorized by LOG-804.


## LOG-805 — OP-18 emergency reconciliation: V1 scope proposal (2026-12-03)

**Status: PROPOSAL ONLY — owner decision required; no policy supersession or implementation authorization.**

To keep V1 small and safe, retain the existing bilateral Custody-transfer rule as the only way to advance canonical Custody. For a one-sided, conflicting or otherwise unresolved handoff:
- Keep the handoff unresolved / REVIEW_REQUIRED; do not infer completion from timeout, GPS, Assignment, elapsed SLA or Operations request.
- Keep the previously recognized Courier as canonical Custody holder.
- Allow Operations to inspect the case, contact/coordinate the involved parties, record an operational escalation and prevent unsafe onward progression using existing controls; these actions do not transfer Custody.
- Do not introduce a manual Custody override in V1. If the evidence cannot be completed bilaterally, the case remains unresolved and fail-closed.

Defer the dedicated emergency override capability to post-V1: explicit override authority source/permission matrix, evidence admissibility/adjudication, maker-checker approval, immutable manual-resolution record and the alternate transfer lineage needed to preserve the existing bilateral-proof guarantees. This proposal does not weaken append-only assertions/transfers, PostgreSQL guards or the existing rule that Operations cannot create a transfer from a REVIEW_REQUIRED handoff. It does not supersede the owner-approved OP-18 policy from 2026-12-02; explicit owner approval is required before changing that policy's V1 scope. No schema, endpoint, model, migration, code, test or implementation is authorized.


## LOG-806 — OP-14 Assignment is not Custody (2026-12-03)

A targeted regression has been added for the precise Assignment/Custody boundary: with Courier A as the initial recognized Shipment Custody holder and Courier B holding an accepted Assignment whose sealed manifest contains the same Shipment, B's Assignment does not transfer Custody. B cannot initiate a further handoff as the current holder; no Handoff or Transfer is created, and A remains canonical. Only completion of the existing Shipment-scoped bilateral RELEASE/RECEIPT handoff can advance the recognized holder. Test path: `logistics/tests/test_courier_custody_handoff.py`; test commit `cccc3fb2c81cd92d17ee5ff1dadc454c310b721e`. Test execution and CI are pending. OP-14 is only partially evidenced: final DeliveryProof does not yet exist in the inspected tree, so a test proving that B is denied final delivery before valid handoff cannot yet be authored against a real supported final-delivery path. Do not treat Assignment acceptance as proof of pickup, receipt, Custody or delivery.


## LOG-807 — fail-closed REVIEW_REQUIRED boundary (2026-12-03)

Audit of `handoff_services.py`, `handoff_models.py` and the focused custody tests found the supported service path accepts assertions only while a handoff is PENDING and only from the exact named releasing/receiving Courier. Both independent RELEASE and RECEIPT assertions are required before a Transfer is created. A REVIEW_REQUIRED handoff is terminal for ordinary Courier assertion submission; it cannot progress through the normal service path. PostgreSQL raw-SQL tests also reject Assertion/Transfer insertion for REVIEW_REQUIRED. Added a service-level regression proving both named Couriers are rejected, no assertions/Transfer are created, and the previous holder remains canonical. Test commit `d16f4fdf40901d3666b357d4dc80d8101b698e5b`; execution/CI pending.

A defensive same-kind conflicting-assertion branch exists in the service, but the supported actor binding, deterministic request digest, per-handoff/kind uniqueness and row-locked serialization make that branch unavailable through normal authenticated writes. No new mutation or repair path is justified by this audit. OP-18's approved manual Operations reconciliation remains a separate, unimplemented authority/evidence/audit/separation-of-duties workflow. OP-15..OP-19 remain PARTIAL/OPEN; no policy was changed.

## LOG-808 — same-Shipment idempotency race evidence (2026-12-03)

The existing service serializes assertion submissions by locking the Shipment and Handoff before checking the idempotency key and the unique (handoff, kind) assertion slot. Existing PostgreSQL concurrency tests cover competing initiation and simultaneous opposite-kind RELEASE/RECEIPT completion. Added a further regression for two concurrent, identical RELEASE submissions with the same idempotency key. Its oracle is one immutable Assertion row returned to both callers (one create, one replay), no duplicate evidence, no premature Transfer, and the handoff remains PENDING. Test path: `logistics/tests/test_courier_custody_handoff.py::CourierCustodyHandoffConcurrencyTests.test_concurrent_same_assertion_idempotency_replay_creates_one_evidence_row`; commit `3b461280f6beaf316e4aa9bc6a830e0956756c17`. Test execution and CI are pending. This adds test coverage only, not a new runtime guarantee claim or schema change; randomized stress/soak remains open.

## LOG-809 — test-only correction for custody-holder oracle (2026-12-03)

The LOG-808 workflows confirmed the new same-key concurrent assertion replay test itself passed. They failed on a prior test-only regression because its concurrency test class lacked the `assert_holders` helper. Added a read-only helper that resolves the current canonical holder from the latest transfer, falling back to root ShipmentCustody. This changes no domain rule or production behavior. Commit `42a5df7aad941688b2db0a697bcf1f80768feaf9`; CI rerun pending.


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

## LOG-815 — مالکیت و قرارداد شواهد تصویری خصوصی با زیرساخت MediaAssets (2026-12-03)

**تصمیم مالک:** استفاده از زیرساخت ذخیره‌سازی خصوصی مشترک `media_assets` برای عکس‌های ثابتِ مرتبط با شواهد عملیاتی Custody تأیید شد؛ با جداسازی کامل چرخهٔ عمر و مسئولیت‌های آن از دارایی‌های Catalog/Store. این تصمیم به‌تنهایی مجوز نهایی برای پذیرش یک عکس به‌عنوان دلیل کافی حل اختلاف یا فعال‌سازی مسیر دستی Operations نیست.

### قرارداد مالکیت و مرز دامنه
- `media_assets` مالک دریافت فایل، ذخیره‌سازی خصوصی، صحت بایت‌ها، SHA-256، ثبت رخداد فایل و ارائهٔ دسترسی خصوصی است.
- Logistics مالک `CustodyReconciliationCase`، `CustodyReconciliationEvidence`، هویت و اختیار ثبت‌کننده/تأییدکننده، منشأ و طبقه‌بندی شواهد، ارزیابی قابلیت پذیرش و تصمیم Custody است.
- `media_assets` نباید مدل، import، FK یا منطق دامنه‌ای وابسته به Logistics داشته باشد. Logistics فقط شناسهٔ opaque دارایی خصوصی را در رکورد Evidence خود نگه می‌دارد.
- ثبت موفق فایل در MediaAssets به معنی معتبر، مستقل یا کافی‌بودن آن به‌عنوان شاهد نیست. فقط Logistics می‌تواند دربارهٔ admissibility تصمیم بگیرد.
- هر فایل عملیاتی باید به دقیقاً یک رکورد Evidence و یک پروندهٔ مشخص متصل شود؛ استفادهٔ مجدد از همان asset در پرونده یا Shipment دیگر مجاز نیست.

### جداسازی از MediaAsset فعلی
ممیزی منبع نشان داد `MediaAsset` فعلی برای Catalog/Store طراحی شده است: `UsageScope` فعلی فقط CATALOG/STORE/BOTH است، مسیر ingestion دارای حقوق/بازبینی مستقل است و pipeline یک derivative نرمال‌شدهٔ WebP نیز می‌سازد. بنابراین:
- مقدار Logistics را به `MediaAsset.UsageScope` اضافه نکنیم و از چرخهٔ حقوق/READY مربوط به Catalog برای اثبات Custody استفاده نکنیم.
- به‌جای آن، در همان app یک capability/model جدا و purpose-isolated مانند `PrivateEvidenceAsset` با service contract مستقل طراحی شود؛ فقط backend ذخیره‌سازی خصوصی و اجزای امن اعتبارسنجی تصویر می‌توانند reuse شوند.
- اصل فایل باید byte-for-byte حفظ و SHA-256 روی همان بایت‌های دریافتی محاسبه شود. derivative یا preview احتمالی هرگز منبع اثباتی نیست؛ برای V1 پیشنهاد می‌شود اصلاً derivative تولید نشود.
- مسیر ذخیره‌سازی و دسترسی Evidence باید namespace جدا داشته باشد و هیچ فایل عملیاتی وارد Catalog/Store usage یا URL عمومی نشود.

### محدودهٔ فایل در V1
- فقط عکس ثابت raster با فرمت JPEG/PNG/WebP؛ ویدئو، صوت، PDF و سند متنی خارج از این قراردادند.
- منبع فعلی محدودیت 10 MiB و 40 میلیون pixel و رد تصویر animated را اعمال می‌کند. استفادهٔ مجدد از این حدود برای مسیر Evidence پیشنهاد می‌شود، مشروط به تست امنیتی و تأیید در طراحی پیاده‌سازی؛ این اعداد هنوز به‌عنوان سقف عملیاتی نهایی تصویب نشده‌اند.
- متادیتای لازم: شناسهٔ asset، uploader فعال و احراز‌شده، زمان ثبت، MIME تشخیص‌داده‌شده، اندازه، ابعاد، SHA-256 و رخدادهای append-only ثبت/دسترسی.
- هیچ public URL، مسیر filesystem یا storage key به کلاینت داده نشود. بازیابی فقط از مسیر خصوصی و پس از مجوزدهی Logistics انجام شود؛ خواندن فایل نیز باید قابل ممیزی باشد.
- متن شاهد، مشخصات بازرسی میدانی و ارجاع به منبع خارجی در مدل ساختاریافتهٔ Logistics ثبت می‌شوند، نه به‌عنوان فایل عمومی در MediaAssets. این قرارداد، admissibility آن منابع را تعیین نمی‌کند.

### تراکنش، نگهداری و محدودیت‌های باز
- ذخیره‌سازی فایل و پایگاه داده یک تراکنش اتمیک مشترک ذاتی ندارند. پیاده‌سازی باید ایجاد رکورد Evidence و asset را با یک orchestration تراکنشی، idempotency و جبران فایل orphan در شکست/rollback پوشش دهد؛ صرف وجود `transaction.atomic` برای اثبات اتمیک‌بودن فایل کافی نیست.
- سیاست retention، legal hold، چرخهٔ backup، مدت نگهداری audit و شرایط حذف قانونی هنوز تعیین نشده است. تا تصویب این سیاست، endpoint حذف یا پاک‌سازی خودکار برای Evidence فعال نشود؛ این به معنی تصویب نگهداری نامحدود نیست.
- MediaAssets فقط اصالت فایل ذخیره‌شده را بررسی می‌کند؛ Logistics باید provenance، هویت مشاهده‌گر، زمان، ارتباط با Shipment/Handoff و کفایت شاهد را مستقلاً ارزیابی کند.
- شواهد GPS، Mission/Assignment، timeout، Store handover یا ادعای Courier به‌تنهایی اثبات انتقال فیزیکی Custody نیستند. سیاست شواهد و آستانهٔ حل اختلاف LOG-814 همچنان پیشنهاد فنی است و با این تصمیم تغییر نمی‌کند.

**وضعیت:** جهت استفاده از زیرساخت مشترک برای عکس‌های عملیاتی توسط مالک تأیید شد؛ قرارداد فنی فوق مبنای طراحی پیاده‌سازی است. هیچ کد، مدل، Migration، API، تست یا CI در LOG-815 تغییر نکرده است. OP-18 همچنان POLICY APPROVED / IMPLEMENTATION NOT QUALIFIED و OP-14 همچنان PARTIAL/OPEN است.


## LOG-817 — OP-18 evidence retention and lifecycle boundary

The V1 retention policy is owner-approved: retain evidence while the case is open and at least 180 days after closure; Legal Hold blocks deletion; after expiry, deletion requires explicit managerial authorization, a reason and an audit event. Automatic purge is prohibited in V1. Placement/release of Legal Hold is also authorized and audited. Physical design must ensure active evidence references and holds are checked before file deletion and must preserve the audit trail separately. This policy closes the retention decision only; it does not authorize implementation or production use.


## LOG-818 — OP-18 physical design draft

The bounded physical proposal is recorded in LOG-818 of the Decision Log and the corresponding logical/physical boundary in the Data Model. It reuses existing Logistics Operations memberships and the private storage backend, but introduces a separate private-evidence capability and append-only access/retention events. The current Custody transfer model must be extended with an explicit reconciliation source; raw-SQL bypass is prohibited. Roles proposed: Dispatch Supervisor may open/record; Logistics Admin may resolve and manage retention; distinct active principals required; Logistics Auditor remains read-only. Field-verifier authority remains unqualified. This draft does not authorize schema migrations or implementation.



## LOG-820 — Custody transfer ledger and Handoff lifecycle source review

### Verified current source behavior
The normal Courier-to-Courier Custody flow is already strongly constrained: service commands lock Shipment, Handoff, Assignment and assertions; one unresolved Handoff per Shipment is enforced by a partial unique constraint; the transfer sequence is unique per Shipment; each transfer has exactly one predecessor (genesis ShipmentCustody or previous transfer); normal transfer requires independently authenticated RELEASE and RECEIPT assertions; and migration 0015 installs PostgreSQL BEFORE triggers to reject mutation/deletion and invalid cross-row lineage. Existing focused tests cover direct SQL attacks, REVIEW_REQUIRED fail-closed behavior, sequential transfer chains and concurrency. These tests were inspected, not executed in LOG-820.

### Database integrity gap
A normal Transfer is inserted while its Handoff is PENDING, then the service changes the Handoff to COMPLETED in the same atomic transaction. The current BEFORE trigger verifies that a completed Handoff has a Transfer, but there is no deferred commit-time constraint proving the reverse. A direct SQL transaction can therefore attempt to commit a Transfer while leaving its Handoff PENDING. Physical design must add deferred constraint-trigger validation in both directions and preserve all current BEFORE guards.

### Required same-ledger source design
Extend the existing Shipment-scoped sequence ledger, not a second holder mechanism:
- `NORMAL_HANDOFF`: exactly one ordinary Handoff; both exact authenticated assertions remain mandatory.
- `OPERATIONS_RECONCILIATION`: exactly one immutable approved Resolution; exact Case/Handoff/Shipment and eligible named receiver must match.
- Enforce source-kind/source-reference XOR, per-source uniqueness, same-Shipment identity, exact predecessor, unique sequence, and source-specific terminal Handoff state at DB level.
- Keep `COMPLETED` exclusively for normal bilateral handoff. Operations uses a distinct resolved terminal state. `KEEP_CURRENT_HOLDER` does not create a transfer.
- Refactor all current-holder, predecessor and assignment-lineage reads to the unified ledger projection.

### Migration compatibility
Migration 0014 created the transfer table; there is no pre-existing CourierCustodyTransfer population from before that migration. Existing rows are all normal handoffs and can be deterministically marked `NORMAL_HANDOFF` while adding the nullable Operations Resolution source and exact-one-source constraint. Preserve every existing sequence, predecessor, Handoff and transfer identity. ShipmentCustody remains the genesis record.

**Gate:** LOG-820 completes source inspection only. Exact physical schema, deferred-trigger SQL, migration ordering, permission wiring and private-evidence recovery semantics still require design review. No implementation, migration or test execution is authorized.
\n\n
## LOG-821 — OP-18 source-discriminated Custody ledger (proposed physical contract)

The existing CourierCustodyTransfer is the authoritative Shipment-scoped holder ledger. Operations reconciliation must extend this same ledger; a second Operations-only transfer table or current-holder resolver would create competing truths and is prohibited.

### Source model
Each Transfer has immutable source_kind and exactly one source reference:
- NORMAL_HANDOFF: ordinary Handoff source, exact authenticated RELEASE and RECEIPT assertions; terminal Handoff state COMPLETED.
- OPERATIONS_RECONCILIATION: immutable Resolution source, bound through one Case to the exact REVIEW_REQUIRED Handoff; terminal Handoff state RESOLVED.

The existing Shipment, sequence, predecessor, from/to Courier and releasing/receiving Assignment fields are shared. Source XOR is a PostgreSQL CHECK; source reference uniqueness is OneToOne/UNIQUE. Keep the exact-one predecessor rule, positive sequence, unique (Shipment, sequence), same-Shipment identity and append-only history.

### Operations outcome semantics
A Case is one-to-one with its Handoff and remains OPEN until one immutable Resolution is committed. Resolution is independent from opener and all evidence recorders. Owner-approved physical inspection authority remains active physically present DISPATCH_SUPERVISOR or LOGISTICS_ADMIN, self-attributed; no new role.
- KEEP_CURRENT_HOLDER closes Case and moves Handoff to RESOLVED without adding a Transfer; current holder and sequence remain unchanged.
- TRANSFER_TO_NAMED_RECEIVER closes Case and moves Handoff to RESOLVED while inserting exactly one Operations-sourced Transfer to the exact receiver Assignment/Courier already named by the Handoff. No arbitrary third party.
- COMPLETED/completed_at stays exclusive to the normal bilateral handoff path. RESOLVED/resolved_at is the separate Operations terminal state.

### Deferred database integrity
Keep migration-0015 BEFORE guards for append-only and source facts. Add DEFERRABLE INITIALLY DEFERRED PostgreSQL constraint triggers to validate final transaction state in both directions: every Transfer has its correct terminal source; every terminal Handoff/Case/Resolution has the outcome-consistent Transfer count; source XOR, same-Shipment identity, exact receiver and predecessor/sequence remain valid. This closes the current gap where a valid Transfer may be inserted while Handoff is PENDING without a database commit-time guarantee that the Handoff becomes terminal.

### Unified lineage and transaction order
All holder, predecessor and accepted-Assignment lineage reads consume the single ordered Transfer ledger, irrespective of source_kind. Root ShipmentCustody is genesis. Both normal handoff and Operations resolution acquire Shipment lock first, then lock Handoff/Case/Assignments/evidence in a stable documented order and revalidate the latest sequence under lock. Operations writes Resolution, optional Transfer, Handoff terminal state and Case closure in one atomic transaction; any failure rolls back all writes.

### Compatibility and status
Migration backfills all existing Transfer rows to NORMAL_HANDOFF because migration 0014 introduced the table; preserve IDs and predecessor chains exactly. No historical Operations transfers are inferred. This is a proposed physical contract only. Exact PostgreSQL SQL, permission implementation, private evidence storage failure semantics and backup/restore alignment remain open. No code, migration, API or test changed/run. Physical Design Freeze and Implementation Authorization remain NO-GO.



## LOG-822 — OP-18 operational entry and evidence access boundary

### Review Case must have a real, authorized entry path
The current source does not provide a qualified Operations command for entering REVIEW_REQUIRED. The service's conflict branch updates the status and raises within an atomic transaction, which rolls the update back; tests directly set the status. The model and PostgreSQL guard currently allow PENDING -> REVIEW_REQUIRED without a Case, reason, Operations authority or audit. Therefore REVIEW_REQUIRED is not yet a valid operational workflow.

The V1 design must make one command the only entry: `open_custody_reconciliation_case`. It locks Shipment first, then Handoff; requires active Supervisor/Admin membership and `custody.case.open`; records reason code, narrative, opener and time; creates exactly one Case and transitions Handoff to REVIEW_REQUIRED atomically. Deferred database constraints enforce REVIEW_REQUIRED ↔ exactly one OPEN Case and exact Handoff/Shipment binding. Direct unpaired status changes are rejected. If the transaction fails, Handoff remains PENDING.

### Operations authority
Existing roles are sufficient; no new role. Existing permission map has no OP-18 keys. Proposed V1 grants: Admin/Supervisor open Case and record inspection; Admin alone resolve and manage retention; Admin/Auditor read evidence subject to scope; Operator no OP-18 access. Resolver differs from opener and all evidence recorders. Field inspection remains active physically present Supervisor/Admin, self-attributed and timestamped.

### MediaAssets isolation
The existing MediaAsset pipeline is for catalog/store images: normalization, derivative creation and rights review. It lacks case-authorized private streaming, per-read access audit, Legal Hold and controlled evidence deletion. Keep it untouched. Implement a separate byte-preserving PrivateEvidenceAsset capability in the same app, with no derivatives or public URLs; MediaAssets enforces private byte storage/access audit, while Logistics owns case admissibility and authorization context.

**Status:** LOG-822 is source qualification and a design correction only. No code, model, migration, API or tests changed/run. The Case-entry contract, exact PostgreSQL deferred trigger SQL, scoped read policy and storage recovery/restore semantics still need integration before Physical Design Freeze. Implementation remains unauthorized.


> **LOG-823 state-machine contract:** OP-18 target states are now expressed as a closed transition matrix: Handoff PENDING → COMPLETED only for bilateral normal transfer; PENDING → REVIEW_REQUIRED only with atomic authorized Case opening; REVIEW_REQUIRED → RESOLVED only with immutable Resolution and Case closure. KEEP_CURRENT_HOLDER creates no Transfer; TRANSFER_TO_NAMED_RECEIVER creates exactly one Operations-sourced Transfer in the shared ledger. Shipment-first common lock order and deferred commit-time source/state pairing are specified. This remains a proposal: exact SQL, migration, conflict routing, evidence-read scope, idempotency and storage/restore proofs remain open. No code/tests changed; Physical Design Freeze and Implementation Authorization remain NO-GO.


> **LOG-824 PostgreSQL integrity review:** migration 0015 currently provides immediate BEFORE-row guards but no deferred commit-time Handoff↔Transfer validation. Direct SQL can commit a Transfer with its Handoff still PENDING; REVIEW_REQUIRED also lacks a Case invariant. Proposed remedy is deferred aggregate validation on every relevant source table, re-querying final transaction state and enforcing exact state/source/cardinality rules. A separate raw-writer concurrency/privilege boundary is required: Shipment-first locking is an application contract, not something the current Handoff BEFORE UPDATE trigger can enforce after the target row is already locked. Exact SQL, migration order and concurrency proof remain open; no implementation or tests have run.


> **LOG-825 writer boundary:** OP-18 cannot rely on Python role checks plus row triggers to protect against arbitrary SQL under the Django Runtime identity. Proposed bounded design revokes direct Runtime DML only on custody-sensitive tables and exposes narrow SECURITY DEFINER domain commands that verify a short-lived signed/replay-protected envelope, validate actor/permission/reference facts, lock Shipment first and commit the complete command write set. A separate NOLOGIN owner/verifier and migrator identity isolate DDL and key material. Keep deferred constraints as defense-in-depth; do not turn this into a blanket rewrite of every app's DB privileges. Existing disposable privilege proof is Catalog-scoped and is not production or OP-18 evidence. Exact commands, signing/key lifecycle, grants, migration and race proof remain open. No implementation or tests were run.


> **LOG-826 — Signed command boundary proposal:** Use a Logistics-specific `PMLOGSGN` canonical binary envelope and Ed25519 detached signature, borrowing proven cryptographic/replay patterns from the existing Catalog proof but not its `PMCATSGN` domain, operation registry, Scope semantics or keys. V1 uses a closed set of eight typed commands; PostgreSQL rechecks current Accounts/Logistics membership and command-specific authority and exposes only `logistics_security.consume_signed_command(envelope, signature)` to Runtime. Exact retries return the original outcome; altered command-ID bytes and nonce reuse fail. The command ledger is only a replay gate; Shipment remains the first domain row lock. Private signing seed stays outside DB; physical presence remains a human attestation. This remains proposal-only: no code/tests, owner approval, Physical Design Freeze or Implementation Authorization.

## LOG-827 — OP-18 authorization and transaction invariants

The signed-command proposal is qualified against actual source. Existing OP-18 write models are Handoff, HandoffAssertion and Transfer; Case, Evidence, Resolution, retention events, key registry and replay ledger remain future design entities. Existing Operations roles suffice; no new role is proposed.

Admin + Supervisor open Case and record inspection/evidence; Admin alone resolves and manages retention; Admin + Auditor read Evidence, with Supervisor read limited to the same assigned Case/inspection task; Operator has no OP-18 authority. Courier commands use active Accounts USER whose ID matches exact Courier principal in locked Assignment/Handoff. No caller-supplied role/permission is trusted.

Only explicit authorized RECONCILIATION_CASE_OPEN may move PENDING to REVIEW_REQUIRED; conflicting Courier assertion rejects without unpaired status update. Transfer is derived only from bilateral RELEASE+RECEIPT or valid Operations Resolution.

**Transaction order:** security key/user/membership locks and replay reservation precede domain work; Shipment rows (all affected IDs sorted) are first domain locks, followed by Mission, Handoff, Case, Custody/Transfer lineage, Assignment, Assertion/Evidence/Resolution/retention and private-asset metadata. Revalidate after locks. No external storage I/O while locks are held.

**New Logistics source findings:** Assignment closure locks Mission/Assignment before Shipment, conflicting with Shipment-first Custody commands. It also treats root ShipmentCustody as current-holder proof after later Transfer, potentially leaving former Courier Assignment stuck in CLOSING. Correct and test before signed-command enablement. All holder/closure decisions use canonical latest Transfer lineage.

Private-evidence deletion/Hold race, Assignment status policy, evidence-read scope, payload finalization, DB role provisioning and Logistics PostgreSQL 18 proof remain open. No code/migration/SQL/tests changed. Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-828 — Shipment-first Assignment lifecycle correction

The application-level aggregate lock protocol is now applied consistently across the identified Logistics lifecycle paths: lock the complete affected Shipment set in ascending PK order first; then acquire Mission, Offer, Assignment and dependent Pickup/Custody evidence locks in the path-specific order. This applies to Assignment close/request, Dispatch offer issuance/acceptance, Courier arrival/receipt/reconciliation and Orders revocation consumption. Existing Custody handoff and Mission manifest creation already lock Shipment first.

Assignment closure no longer treats the immutable root ShipmentCustody row as proof of current ownership. Current holder is the latest CourierCustodyTransfer receiving Assignment, or the root Assignment only when no Transfer exists. A former holder can close only when the immutable chain proves it released the Shipment; any Shipment still currently held by that Assignment keeps it in CLOSING. Multi-Shipment Assignment operations lock all manifest Shipments sorted by PK.

The regression test_assignment_closes_after_custody_transfers_out_of_its_root_lineage was added. The Logistics validation workflow path filter now explicitly includes the touched files that had previously been excluded. **CI PASSED:** Logistics Validation #99 (run 47003431299) — 112 Logistics tests; Orders Logistics Focused Validation #171 (run 47003431289) — 166 focused Orders/Shipment tests. Django configuration and migration-consistency checks passed in the Logistics workflow. These are the exact scopes run; this is not a claim that the entire repository test suite ran.

This is an application-source correction, not the OP-18 database security boundary. No models, migrations, SQL functions or signed commands changed. Raw-SQL isolation, deferred constraints, OP-18 physical design and PostgreSQL 18 adversarial proof remain open. Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-829 — Multi-event recovery serialization and OP-18 lifecycle qualifications

### Orders sibling-event recovery
The current recovery service locks the triggering Inbox event, then Shipment/Mission/Assignment, and only afterward locks sibling Inbox events. Concurrent recoveries for different Shipments in the same Assignment manifest can deadlock (A holds event A + shared Mission and waits for event B; B holds event B and waits for the shared Mission/Assignment).

Required protocol: discover immutable event/Assignment/manifest hints without locks; lock the complete candidate Inbox event set, including trigger, sorted by Inbox PK; then lock all manifest Shipments sorted by internal PK; then Mission, Assignment, PickupAttempt and evidence rows sorted by PK. Revalidate every hint and sibling identity/status after locks. Never acquire a new Inbox lock after a domain lock. Events arriving after preflight remain unresolved for a later pass. This is a design requirement, not yet implemented.

### Handoff eligibility at completion
Normal initiation requires current source and receiving Assignments ACCEPTED/ACTIVE. At second assertion/Transfer commit, receiver eligibility and sealed-manifest membership must be rechecked. Source CLOSING remains eligible to submit its pending RELEASE because it has not relinquished physical Custody; CLOSED or RECONCILIATION_REQUIRED is not eligible. Operations transfer repeats receiver checks at resolution. No Transfer may be appended for an ineligible receiver.

A predecessor mismatch currently can commit REVIEW_REQUIRED without an associated Case. The future OP-18 invariant must make authorized Case creation and PENDING → REVIEW_REQUIRED atomic; no unpaired status transition may survive.

### Evidence read and retention
Recommended V1 read scope: Admin and Auditor read all Case Evidence (Auditor read-only); Supervisor reads only Cases they opened or where they recorded Evidence; Operator has no access. No Case-assignment subsystem is introduced. Private stream access is denied if the required access-audit event cannot be committed.

LOG-817's owner-approved retention policy remains: open Cases retain all Evidence; at least 180 days after closure; active Legal Hold blocks deletion; explicit managerial authorization and audit; no automatic purge. The precise race cutoff is not yet approved. DELETE_PENDING is cancellable; proposed deletion worker claims deletion only after locking Case → Evidence → private asset metadata and rechecking all predicates. A committed deletion claim would be the point after which new Hold requests are rejected/audited; this cutoff requires owner approval. External byte I/O remains outside DB locks.

Existing media_assets.MediaAsset remains incompatible with OP-18 evidence; use a separate byte-preserving PrivateEvidenceAsset capability within the app, no derivatives/public URL and independent access audit.

No source/schema/test changed in LOG-829. Physical Design Freeze and Implementation Authorization remain NO-GO.

## LOG-830 — Implemented recovery lock-set and handoff eligibility correction

Recovery now preflights the exact Assignment manifest and candidate sibling Inbox events without row locks, then acquires the complete candidate Inbox set sorted by PK before Shipment/Mission/Assignment locks. The fixed event-ID set is carried into sibling resolution, preventing a newly discovered Inbox row from being locked after domain locks.

Courier handoff completion now acquires source/receiver Assignment locks in deterministic PK order after Shipment/Handoff locks. Source CLOSING is valid for its exact RELEASE; CLOSED and RECONCILIATION_REQUIRED are rejected. Receiver ACCEPTED/ACTIVE status and exact sealed-manifest membership are rechecked before Transfer creation.

Automatic predecessor mismatch fails closed instead of creating an unpaired REVIEW_REQUIRED state. The eventual Case-opening command remains the only allowed owner of the atomic Case + REVIEW_REQUIRED transition.

A focused handoff regression suite was extended. A real two-connection PostgreSQL recovery deadlock test remains outstanding. Physical Design Freeze remains NO.

## LOG-831 — PostgreSQL recovery lock-order regression

The recovery lock-set operation is now centralized and covered by a real PostgreSQL two-connection concurrency regression. Two transactions request the same Inbox set in opposite input order, while the helper deterministically locks by PK. This directly exercises the deadlock-prevention invariant rather than merely checking source text.

No physical schema or migration changed. Physical Design Freeze remains NO pending CI qualification and the unresolved Legal Hold/deletion-claim cutoff owner decision.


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


## LOG-834 — Recovery/Handoff correctness repair (2026-12-03)

Recovery preflight now translates the Inbox's public Shipment reference to the internal Shipment PK before querying manifest membership. This fixes the reference-domain mismatch without moving the Shipment lock ahead of the deterministic Inbox lock set. The Handoff receiver-closure regression now uses the approved Assignment closure service rather than directly mutating lifecycle state. The intended invariant remains unchanged: a receiver that is no longer ACCEPTED/ACTIVE cannot complete custody transfer.

No domain boundary, state transition policy, or schema changed. See the LOG-834 decision-log entry for commits and CI qualification status.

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

# ACTIVE DESIGN WORKING MATRIX — CUSTODY / ASSIGNMENT LOCKING (LOG-838)

**Purpose and status.** This is the visible working reference for the next Logistics architecture sessions. It maps the source paths inspected on 2026-12-03 and the proposed common lock protocol. It is a design target, not implemented behavior, not a PostgreSQL-qualified lock graph, and not owner authorization to change code. Physical Design Freeze remains **NO**; Implementation Authorization remains **NO-GO**. Update this matrix before any implementation decision.

## Canonical target phases

A. **Authorization boundary (privileged Operations commands only):** authenticate actor; lock/revalidate the actor's active Accounts user and relevant Operations Membership/permission before domain locks. The exact Accounts-user and membership revocation lock contract still requires source-level confirmation against every writer. Do not apply this phase blindly to courier self-service commands.

B. **Shipment set:** discover IDs without locking, then lock every involved Shipment in ascending primary-key order.

C. **Mission set:** lock all involved Missions in ascending primary-key order.

D. **Assignment set:** lock all involved Assignments (source, receiver, and any affected sibling assignments) in ascending primary-key order.

E. **Pickup evidence set:** where the command concerns initial pickup, lock PickupAttempt and the exact Store-side handover / fulfillment evidence in a documented cross-module order; then lock/create CourierReceipt as appropriate. The Store writer has its own Order → VendorOrder → Store → Fulfillment Authorization → Readiness/Nomination order and currently does not lock Logistics Shipment/Mission/Assignment rows. This cross-module boundary must be preserved and rechecked before changing either side.

F. **Custody lineage:** lock ShipmentCustody root and existing CourierCustodyTransfer rows in deterministic sequence/PK order; re-read the current holder and predecessor after locks.

G. **Handoff and assertions:** lock Handoff rows in deterministic order, then assertion/replay rows. For commands starting from a Handoff reference, first read a non-locking hint to discover Shipment/Mission/Assignment IDs; do not lock Handoff before phases B–F.

H. **Operations Case / Resolution / Hold / Retention / Evidence records:** lock rows in deterministic type and PK order after their owning Shipment/Custody lineage. Exact row classes and ordering remain to be finalized with the OP-18 schema.

I. **Private evidence asset metadata:** lock metadata last. Never perform network, object-storage, or file-byte I/O while domain locks are held. Persist deletion claim/outbox identity transactionally; perform external deletion asynchronously and idempotently.

For ORM queries with joins, use select_for_update(of=("self",)) when joined rows are only being read. Lock joined Mission, Assignment, Custody, or Manifest rows explicitly in their designated phase. Account for PostgreSQL FK checks (including implicit KEY SHARE locks on referenced parents) before child inserts; parent rows must already be acquired in canonical order.

## Command-by-command working matrix

| Command / path | Current source behavior observed | Required target lock sequence | Revalidation / open point |
|---|---|---|---|
| Issue Mission Offer — logistics/missions/dispatch.py: issue_mission_offer | Locks Shipment set, then Mission; creates Offer | B → C → Offer/idempotency row | Recheck mission state, shipment membership and offer eligibility after locks |
| Accept Mission Offer — logistics/missions/dispatch.py: accept_mission_offer | Locks Shipment set, Mission, Offer; reads Custody lineage before creating Assignment | B → C → D (existing affected assignments) → F (lineage) → Offer/replay rows → create Assignment | Ensure lineage query does not acquire out-of-order implicit locks; sibling offer updates deterministic |
| Record Courier Arrival — logistics/pickup/services.py: record_courier_arrival | _lock_assignment locks Shipment(s) → Mission → Assignment; then PickupAttempt replay/create | B → C → D → PickupAttempt/replay | Revalidate assignment status, courier identity, manifest membership and absence of existing Custody |
| Record Courier Receipt — logistics/pickup/services.py: record_courier_receipt | B/C/D via _lock_assignment → PickupAttempt → CourierReceipt replay; then StorePackageHandover lookup; creates CourierReceipt and ShipmentCustody | B → C → D → E (PickupAttempt + Store evidence + Receipt) → F (Custody root create) | Pin exact handover/authorization and courier/attempt binding; settle cross-module FK and lock interaction before implementation |
| Courier Pickup Reconciliation Attestation — logistics/pickup/services.py | B/C/D → PickupAttempt → Inbox/replay/attestation rows | B → C → D → PickupAttempt → reconciliation inbox/replay/evidence | Confirm no Custody transfer occurs from attestation alone; preserve fail-closed semantics |
| Initiate Courier Custody Handoff — logistics/pickup/handoff_services.py | Shipment → Handoff idempotency row → Custody lineage → receiver Assignment; Mission is not explicitly locked | Non-locking hint → B → C (both Missions) → D (source + receiver Assignments sorted) → F → G (Handoff/replay) | Derive source Assignment from locked lineage; verify both assignments and manifests after locks; unique unresolved-handoff constraint remains final race guard |
| Record Handoff RELEASE / RECEIPT Assertion — handoff_services.py | Shipment → Handoff (joined source/receiver/Custody) → assertion replay/existing row; completion helper later locks Assignments and Transfer | Non-locking Handoff hint → B → C → D (source + receiver sorted) → F → G (Handoff then assertion/replay); create Transfer only after both valid assertions | Replay lookup must remain idempotent; joined lock scope must be explicit; validate both assignments and predecessor after complete lock set |
| Complete Custody Transfer (inside assertion completion helper) | Locks assertion rows, then Assignments, then latest Transfer, then creates Transfer and completes Handoff | B → C → D → F → G (assertions/Handoff); transfer insert after predecessor revalidation | No direct callable bypass; terminal Handoff and Transfer cardinality must later be enforced at deferred DB boundary |
| Request Assignment Closure — assignment_services.py | Shipment set → Mission → Assignment; self-service courier check; status mutation | B → C → D → F (read/lock all relevant Custody lineage) → Pickup/closure evidence | Recompute current Custody holder for every shipment after locks; never close an Assignment that remains holder |
| Close Assignment Before Pickup — assignment_services.py | Shipment set → Mission → Assignment; Operations permission check currently occurs after domain locks; reads Custody/Transfer lineage and closure evidence | A → B → C → D → F → relevant Pickup/closure evidence | Move privileged authorization check before domain locks; lock/revalidate Membership; check all shipment lineages and release evidence |
| Grant / Update Operations Membership — operations/services.py | Locks active admin membership rows, then target membership rows; no Logistics domain rows | Authorization/admin membership rows only; no Shipment locks | Must serialize with privileged command's authorization boundary; verify exact actor/target/user row lock ordering and Accounts deactivation path |
| OP-18 open Case / attach Evidence / inspect / resolve | No OP-18 Case/Evidence/Resolution implementation exists in audited source | A → B → C → D → F → G as applicable → H → I only when asset metadata is touched | Define each command's exact aggregate scope, actor/key/replay locks, and Case/Evidence row ordering before physical design |
| OP-18 Legal Hold / release Hold / claim deletion / acknowledge deletion | No OP-18 Hold/Retention/claim worker implementation exists in audited source | A → owning Shipment/Custody scope → H (Case + all scoped Evidence + Hold/Retention) → I (all exact asset metadata rows) | Shared serialization set; recheck references/eligibility after locks; DELETE_CLAIMED is cutoff; external bytes deletion outside locks; FILE_DELETED only after confirmed outcome |

## Cross-cutting rules

1. Resolve identifiers with non-locking hints first; then acquire the complete lock set in the canonical phase order. Never discover a newly required lower-phase row after taking a higher-phase lock; restart the transaction or redesign the hint/lock set.
2. Lock multiple rows of the same class in ascending primary-key order. Where multiple classes share a phase, publish their explicit class order rather than relying on incidental query order.
3. Revalidate all mutable eligibility, authorization, predecessor, status, and ownership predicates only after the relevant rows are locked.
4. Avoid accidental joined-row locks. Explicitly name the lock target with of=("self",) and separately lock rows in their canonical phase.
5. Include FK-induced parent locks and uniqueness-conflict paths in the graph; inspect actual PostgreSQL lock modes, not only Django ORM calls.
6. No storage/network I/O under domain locks. Use transactional outbox/claim records and idempotent workers for external effects.
7. Every command must be tested against every other command that can touch an overlapping row set using PostgreSQL two-connection adversarial tests before Freeze.

## Evidence boundary

Source review confirmed the current normal Pickup, Assignment, Offer and Courier Handoff/Assertion paths described above. The Store handover writer uses a separate Order → VendorOrder → Store → Fulfillment Authorization → Readiness/Nomination order. No reverse Shipment/Mission/Assignment lock edge was found in the inspected Store/Logistics pair, but FK lock interactions and all Orders/Stores writers still require a full cross-module review. Membership grant/update and Accounts user deactivation/revocation require further lock-order confirmation. No Logistics signing-key registry or key-revocation ledger exists in the audited source.

**Next design task:** complete the cross-module lock graph (including every Accounts membership/user revocation writer, Orders/Stores FK path, and all Custody writers), then freeze the exact deferred PostgreSQL invariant matrix. Do not change application code, migrations, SQL, APIs, or tests until Implementation Authorization is explicitly granted.


## LOG-839 — Cross-module authorization, FK and Custody lock-graph audit (2026-12-03)

**Audit base:** `5ba22d4ce4fcae0c6a845d0e97a877379c8b0952` (the exact `main` HEAD reviewed). This is a read-only source audit and design record. No application code, migration, SQL, API, or tests were changed or run in this stage.

**CI evidence:** Logistics workflow run [47014225540](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47014225540) completed successfully on this exact commit. Django configuration and migration consistency checks passed; the PostgreSQL 18.6/PostGIS Logistics suite passed **115 tests** in 49.57 seconds. This is the existing Logistics validation workflow, not OP-18 qualification or Production/Pilot approval.

### Accounts and operational membership

- `accounts/admin.py` exposes `User.is_active` for privileged UserAdmin edits. No dedicated Accounts user activation/deactivation service or shared row-lock protocol was found in the inspected Accounts source. The User model itself does not serialize deactivation with Logistics authorization.
- `logistics.operations.services.has_permission()` checks the supplied actor's in-memory `is_active` flag and reads `LogisticsOperationsMembership` without `select_for_update()`. The privileged membership grant/update service locks active-admin membership rows (ordered by PK) and then the target membership, but does not lock/revalidate the target Accounts User row or the actor User row inside the transaction.
- The Operations admin correctly routes membership changes through `grant_or_update_membership()`; delete is disabled. This does not close the Accounts User activation/deactivation race.
- Design consequence: before privileged Operations commands acquire Logistics domain rows, the future protocol needs a fresh database-backed actor User lock/recheck and Membership lock/recheck. The User activation/deactivation path must participate in the same serialization rule. Define deterministic ordering when actor and target Users overlap. This is a required design item, not an instruction to add a new product role.

### Orders, Stores and integration paths

- Store readiness and package handover writers use the explicit cross-module order `Order → VendorOrder → Store → Fulfillment Authorization → Readiness / Nomination / Handover evidence`. Fulfillment authorization/revocation uses `Order → VendorOrder → Store → Authorization`; revocation additionally checks the exact generation's Store handover before revoking.
- The Orders trusted Logistics read port locks the exact Authorization row. Shipment resolution therefore follows `Authorization → Shipment creation`. The Orders lifecycle inbox consumer locks its Inbox event, then Authorization, then the Shipment aggregate; its revocation reconciliation continues through sorted Missions, Offers, Assignments and PickupAttempts.
- Normal Dispatch/Pickup/Assignment/Handoff commands use Shipment-first aggregate locking. `assert_shipment_not_revoked()` checks the durable Inbox lifecycle state; it does not take an Authorization row lock. No reverse Authorization↔Shipment lock edge was established in the inspected paths.
- The Orders `VendorOrder.change_status('shipped')` path locks Order → VendorOrder → active Authorization → matching Shipment rows → Custody evidence. Its Custody query combines `select_related(pickup_attempt, courier_receipt, assignment)` with `select_for_update()` and no explicit `of=("self",)`; PostgreSQL may therefore lock joined rows as well. The effective lock set must be made explicit and aligned with the shared Shipment/Mission/Assignment/Custody protocol before Freeze. The cancellation path locks Store handover evidence but returns from that branch before acquiring Shipment/Custody locks.
- Cross-module FK boundary: Logistics Shipment stores Orders authorization/VendorOrder/Order/Store identities as immutable scalar references, not database ForeignKeys. StorePackageHandover has actual Store and FulfillmentAuthorization ForeignKeys, while its Shipment/PickupAttempt identities are scalar references. Thus those scalar source references do not themselves create cross-module FK KEY SHARE locks. Actual FK parent locks still apply to the internal Logistics Custody/Handoff graph and to Store/Orders evidence relations.
- Store handover writers do not lock Shipment/Mission/Assignment rows in the inspected paths. No direct reverse Store-writer → Logistics-domain lock edge was found. This is a source-level finding only; all remaining writers and actual PostgreSQL lock modes still require adversarial verification.

### Complete normal Custody writer inventory found in source

1. Initial root Custody is created by `record_courier_receipt()`: Shipment → Mission → Assignment → PickupAttempt → CourierReceipt replay → exact StorePackageHandover → create CourierReceipt and ShipmentCustody.
2. Courier-to-Courier Transfer is created only in `_complete_if_reconciled()` in `logistics/pickup/handoff_services.py`, after RELEASE and RECEIPT assertions. The helper currently locks assertion rows, then source/receiver Assignments, then latest Transfer; this does not yet match the proposed full canonical phase order.
3. Handoff initiation currently locks Shipment, Handoff idempotency/replay, Custody lineage (including a joined Assignment query), then receiver Assignment; involved Missions are not explicitly locked at their canonical phase.
4. Handoff assertion currently locks Shipment, then Handoff joined to source/receiver Assignment and source Custody, then replay/assertion rows; completion later locks both Assignments and Transfer. Joined-row lock scope is not explicit in these queries.
5. Assignment closure and Dispatch use Shipment(s) sorted by PK → Mission → Assignment. Pickup arrival/receipt use the same core prefix. Operations recovery does not yet implement OP-18 Case/Custody transfer commands.
6. Migration `0015_courier_custody_database_guards.py` installs immediate PostgreSQL BEFORE triggers. They lock Shipment and Handoff in the trigger paths and enforce important row-level handoff/assertion/transfer checks. They are not deferred constraint triggers. In particular, the current trigger set does not enforce at transaction commit that a newly inserted Transfer must be paired with the Handoff becoming COMPLETED in that same transaction; a Transfer can otherwise be inserted while its Handoff remains PENDING. A deferred cross-row invariant is therefore still required. Existing unique/check constraints and immediate guards remain useful but do not replace commit-time symmetry/cardinality enforcement.

### FK and lock-scope implications

- ShipmentCustody references Shipment, PickupAttempt, CourierReceipt and MissionAssignment. CourierReceipt references PickupAttempt and Accounts actor. CourierCustodyHandoff/Assertion/Transfer reference their Shipment, Custody, Assignment, predecessor and actor/evidence rows. Inserts acquire PostgreSQL FK parent-key locks; these must be included in the final graph, alongside explicit `FOR UPDATE` locks and uniqueness-conflict paths.
- Several joined `select_for_update()` queries in Orders and Logistics load related Assignment/Custody/Manifest rows without `of=("self",)`. Replace accidental join locking with explicit phase-ordered locks in the eventual implementation design; do not infer the physical order solely from the Python queryset chain.
- The audit found lock-order conformance gaps and implicit lock-scope expansion. It did **not** reproduce a deadlock and does not claim that one has occurred.

### Gate and next work

- LOG-838 remains the active command-level working matrix; LOG-839 supplements it with the Accounts/Orders/Stores/FK and database-trigger findings above. Neither document is a physical design freeze.
- Next combined design package: (a) settle the canonical User/Membership authorization protocol and its Accounts admin lifecycle boundary; (b) map every Orders/Stores integration and FK-induced parent lock into the same graph; (c) rewrite each normal Custody writer against the canonical phases, including explicit joined-row scopes; and (d) specify the deferred commit-time invariant matrix for source/outcome/cardinality, Shipment and receiver binding, predecessor continuity, and terminal Handoff↔Transfer symmetry.
- **Physical Design Freeze: NO. Implementation Authorization: NO-GO.** No code, migration, SQL, API or test changes are authorized by this audit. PostgreSQL two-connection adversarial tests remain a later proof gate after design and explicit implementation authorization.


## LOG-840 — OP-18 deferred commit-time invariant crosswalk (design proposal; not frozen)

**Base:** `6b90d02746c6b0b679b41b10579a71bdb0b0c63c`. This stage consolidates the previously recorded LOG-821/823/824 source-discriminated ledger and state-machine decisions into an explicit final-state matrix and trigger coverage crosswalk. It is a design specification only. No model, SQL, migration, API, code or test was changed or run.

### 1. Allowed final aggregate states

All predicates below are evaluated against the final persisted state at transaction commit, not intermediate statements inside the atomic command.

| Handoff final status | Case cardinality/state | Resolution cardinality/outcome | Transfer cardinality/source | Holder effect |
|---|---|---|---|---|
| `PENDING` | 0 | 0 | 0 | Current holder unchanged; no transfer committed |
| `REVIEW_REQUIRED` | exactly 1 `OPEN` Case | 0 | 0 | Prior canonical holder remains authoritative; onward custody-dependent actions blocked |
| `COMPLETED` | 0 | 0 | exactly 1 `NORMAL_HANDOFF` Transfer | Bilateral RELEASE + RECEIPT handoff changes holder to exact receiver |
| `RESOLVED` + `KEEP_CURRENT_HOLDER` | exactly 1 `CLOSED` Case | exactly 1 matching Resolution | 0 Operations Transfers for that Resolution | Prior holder and sequence remain unchanged |
| `RESOLVED` + `TRANSFER_TO_NAMED_RECEIVER` | exactly 1 `CLOSED` Case | exactly 1 matching Resolution | exactly 1 `OPERATIONS_RECONCILIATION` Transfer | Holder changes only to the receiver already named by the immutable Handoff |

No third terminal resolution outcome is introduced. An unresolved decision leaves the Case open and the Handoff in `REVIEW_REQUIRED`; it is not a Resolution outcome. `COMPLETED/completed_at` remains exclusive to normal bilateral handoff. `RESOLVED/resolved_at` is exclusive to Operations disposition.

### 2. Transfer row invariants

- Source discriminator is closed: `NORMAL_HANDOFF` or `OPERATIONS_RECONCILIATION` only.
- Exact-source XOR: NORMAL requires one non-null Handoff source and null Resolution source; OPERATIONS requires one non-null Resolution source and null Handoff source. Both-null and both-present are invalid.
- Each source reference is unique (one Transfer per source); `(shipment_id, sequence)` is unique; sequence is positive.
- Exactly one predecessor: sequence 1 references the ShipmentCustody genesis row and no prior Transfer; sequence greater than 1 references one prior Transfer and no genesis row.
- Predecessor belongs to the same Shipment and has sequence exactly one less. Its receiving Courier/Assignment must equal this Transfer's releasing Courier/Assignment. From and to Courier must differ.
- NORMAL source: exact Handoff and Shipment match; Handoff final status is COMPLETED; both exact authenticated RELEASE and RECEIPT assertions exist once each; source/receiver Assignment and Courier identities match Handoff; predecessor matches Handoff's captured predecessor.
- OPERATIONS source: exact Resolution → Case → Handoff → Shipment chain matches; Case is CLOSED; Handoff is RESOLVED; Resolution outcome is TRANSFER_TO_NAMED_RECEIVER; Transfer's from/predecessor identity matches the prior canonical holder and its destination matches the exact named receiving Assignment/Courier on Handoff. No arbitrary receiver is allowed.

### 3. Case and Resolution invariants

- At most one Case exists per Handoff; a Case can only be created for the exact Shipment-bound Handoff transitioning PENDING → REVIEW_REQUIRED.
- REVIEW_REQUIRED iff exactly one matching OPEN Case exists and no Resolution or Transfer exists for that Handoff.
- PENDING has no Case or Resolution. COMPLETED has no Case or Resolution. RESOLVED has exactly one matching CLOSED Case and exactly one immutable Resolution.
- An OPEN Case has no Resolution. A CLOSED Case has exactly one Resolution. Resolution is one-to-one with Case and immutable; it must repeat the exact Handoff and Shipment identity.
- Resolution actor must differ from Case opener and every Evidence/inspection recorder, per approved separation-of-duties policy. This is an application/command authorization predicate, not a relational CHECK substitute.
- KEEP_CURRENT_HOLDER requires zero Operations Transfer and leaves the last lineage holder/sequence unchanged. TRANSFER_TO_NAMED_RECEIVER requires exactly one Operations Transfer as defined above.
- Case/Handoff/Shipment references, Resolution/Case/Handoff references, and every source discriminator/reference pair must agree exactly.

### 4. Deferred trigger coverage crosswalk

Use PostgreSQL `DEFERRABLE INITIALLY DEFERRED` constraint triggers, retaining migration-0015 immediate BEFORE guards. Every deferred event resolves the affected Handoff ID and validates the complete final aggregate. At minimum, register coverage for:

| Changed table | Deferred event to cover | Final aggregate predicates rechecked |
|---|---|---|
| CourierCustodyHandoff | INSERT and status/timestamp UPDATE | Handoff status ↔ Case/Resolution/Transfer cardinality; exact Shipment and terminal timestamp/source |
| CourierCustodyHandoffAssertion | INSERT | Assertion belongs to exact Handoff/Shipment; exactly one authenticated RELEASE and RECEIPT for a COMPLETED normal transfer; no Operations bypass |
| CourierCustodyTransfer | INSERT | Source XOR, source-specific terminal state, unique source, same Shipment, exact endpoints, predecessor and sequence continuity |
| CustodyReconciliationCase (future OP-18 model) | INSERT and OPEN→CLOSED UPDATE | REVIEW_REQUIRED ↔ one OPEN Case; RESOLVED ↔ one CLOSED Case + one Resolution; no Case for PENDING/COMPLETED |
| CustodyReconciliationResolution (future OP-18 model) | INSERT | Exactly one immutable Resolution per Case; outcome-specific zero/one Operations Transfer; exact Case/Handoff/Shipment and named receiver |

Append-only rows remain protected by immediate guards/privileges. Deferred validators must query the final transaction state so a valid multi-row atomic command can temporarily pass through intermediate states without being rejected. They must also reject partial raw-SQL transactions at commit. Exact SQL function structure, trigger naming, event-column handling, migration ordering and query/index strategy remain to be source-qualified before physical freeze.

### 5. Security and concurrency boundary

Deferred constraints prove relational final-state integrity; they do not authenticate the actor, validate OP-18 role policy, or independently guarantee a Shipment-first lock order against arbitrary raw SQL. The previously proposed bounded Logistics writer boundary remains required: Runtime must not have direct DML on custody-sensitive write tables; narrow SECURITY DEFINER commands verify the signed/replay-protected command envelope and current Accounts/Operations authority, then lock Shipment first and perform the complete atomic write set. Keep deferred triggers as defense-in-depth, not as a replacement for the command boundary.

The validator must be invoked from every table whose final-state change can create or break the aggregate relation. Concurrent commands must serialize on the Shipment aggregate before Case/Handoff/lineage rows; otherwise deferred checks alone are not a complete race proof. Existing immediate BEFORE triggers must not be weakened to make the new deferred design pass.

### 6. Qualification scenarios required later

Positive transactions: normal bilateral handoff; open Case; resolve KEEP_CURRENT_HOLDER; resolve TRANSFER_TO_NAMED_RECEIVER; multi-hop mixed-source lineage.

Negative commit attempts: Transfer with Handoff left PENDING; REVIEW_REQUIRED without exactly one OPEN Case; REVIEW_REQUIRED with a Transfer; COMPLETED without exactly one NORMAL Transfer or without both assertions; COMPLETED with Case/Resolution; RESOLVED without closed Case/Resolution; KEEP with any Operations Transfer; TRANSFER outcome with zero or two Transfers; wrong source discriminator/reference pairing; cross-Shipment source/predecessor; wrong receiver Assignment/Courier; sequence gap/duplicate; Case/Resolution duplicate; Case/Handoff/Shipment identity mismatch; attempted terminal timestamp/state mismatch.

Concurrency qualification: two raw writers targeting the same Shipment with conflicting Case/Resolution/Transfer outcomes; normal handoff assertion racing Operations Case opening; Operations resolution racing a new normal Handoff; exact retry versus altered command ID/nonce. Use separate PostgreSQL connections and verify both committed state and lock behavior. These tests are a later gate after physical design and explicit implementation authorization.

**Status:** this matrix consolidates existing approved product semantics and prior physical-design proposals; it does not approve a physical schema. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-841 — Canonical authorization prelude, recovery lock reconciliation and PostgreSQL writer boundary (2026-12-03)

**Audit base:** `70ee6a1ddd12603de0246f8e39af136db59da610`. Read-only source/design audit of Accounts lifecycle, Operations membership, recovery, Dispatch, Pickup, Assignment, Custody/Handoff and PostgreSQL execution boundary. No application code, SQL, migration, API, role/grant, credential or test was changed or run.

**Exact-commit CI:** Logistics Validation run [47015619643](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47015619643), job 143944352045, completed successfully. Django configuration passed; `makemigrations --check --dry-run` reported “No changes detected”; migrations applied on the CI PostgreSQL 18.6/PostGIS service; Logistics suite **115 tests passed** in 49.200s. This does not qualify OP-18 or the Runtime privilege boundary.

### 1. Accounts User lifecycle and Membership findings

- `accounts/admin.py::UserAdmin` exposes `is_active`, `is_staff` and `is_superuser` for editing another user. It uses the default ModelAdmin save path; no Accounts activation/deactivation service, explicit User row lock, or shared lifecycle transaction was found in the inspected Accounts source. Self-edit of those three fields is read-only, but that does not serialize edits to another account.
- `logistics.operations.services.has_permission()` trusts the passed actor object's in-memory `is_active` and reads the one-to-one `LogisticsOperationsMembership` without a row lock or fresh User read.
- `grant_or_update_membership()` checks the passed actor/target objects before locking. It locks active LOGISTICS_ADMIN Membership rows ordered by PK, then locks the target Membership. It does not lock/re-read the actor User or target User. Its last-admin count counts active Membership rows without requiring their Accounts User to be active, although permission checks require an active Accounts User. This can make the “last active Logistics Admin” invariant disagree with effective authority.
- `close_assignment_before_pickup()` obtains Shipment → Mission → Assignment locks and only then calls `can_close_assignment()`. `recover_pre_pickup_revocation()` locks the Inbox set, Shipment, Mission and Assignment, then locks the Operations Membership and checks permission. Both violate LOG-838's privileged Authorization-before-domain requirement. The latter also needs to lock/revalidate the actor Accounts User before the Inbox/domain lock set.
- Existing tests cover role mapping, inactive-user fail-closed behavior, last active Membership prevention and deterministic two-event Inbox ordering. They do not prove concurrent User deactivation vs Membership grant/revoke vs privileged command authorization.

### 2. Proposed canonical authorization/lifecycle contract

This is a design target, not an owner-approved physical schema or implementation authorization.

**A0 — Signed-command security prelude (all signed commands):**
1. Resolve command/key/actor IDs from the verified envelope; never trust caller-supplied role or permission labels.
2. Lock and re-read the exact Accounts User row for the actor; require current `is_active = true` and bind its PK to the authenticated actor/Courier principal. A stale Django request User object is not authoritative at commit time.
3. For privileged Operations commands only, lock and re-read the actor's exact Operations Membership row and derive permission from the current role/permission map. Courier self-service commands do not acquire an Operations Membership lock; they still require the active Accounts User/principal binding.
4. Lock/validate the active signing-key registry row and reserve the signed command ID/nonce in the replay ledger in a deterministic, documented order. Exact same command/hash returns its original outcome; same ID with changed semantic bytes and nonce reuse are rejected. Key registry and replay ledger are future Logistics security objects, not present source tables.
5. Only after this prelude may the command acquire domain locks. Any signature, key, actor, membership or replay failure aborts before Shipment locks.

**A0-M — Rare authority/lifecycle mutations (Membership grant/update and Accounts security-field changes):**
- Use one shared lock protocol across Logistics Membership administration and Accounts changes to `is_active` / `is_superuser` (and any field that can remove the actor's platform authority).
- Pre-discover actor, target and currently effective Logistics Admin User IDs without locks; lock the complete relevant Accounts User set in ascending User PK order; then lock the corresponding active-admin Membership rows plus target Membership in ascending Membership PK order. Re-read the set and target after locks; if the relevant set changed, expand/restart rather than taking a newly discovered lower-phase lock late.
- Count an *effective* active Logistics Admin only when both Accounts User and Membership are active. This aligns last-admin protection with the existing fail-closed permission predicate. The exact deactivation/reactivation policy for retaining or suspending a person's Logistics Membership is still an owner policy point; do not silently delete membership history or create a new role.
- Accounts UserAdmin must eventually route security-field changes through the shared lifecycle service rather than the default direct save path. User profile-only edits need not acquire this rare authority lock set.

### 3. Recovery and command lock-order reconciliation

- LOG-829's complete candidate Inbox-event set remains a pre-domain lock set for recovery: discover all sibling event IDs and immutable Assignment/manifest hints without locks; lock the complete Inbox event set in ascending PK order; then lock the **complete Assignment manifest Shipment set** in ascending PK order; then Mission, MissionOffer where applicable, Assignment, and evidence. Never acquire a new Inbox event after a Shipment/domain lock.
- Current `recover_pre_pickup_revocation()` does lock sibling Inbox rows first, but then locks only the triggering Shipment before Mission/Assignment. For pre-pickup close it later calls `close_assignment_before_pickup()`, whose helper discovers and locks every Shipment in the manifest after Mission/Assignment are already held. This is a concrete lock-order conformance defect in the current source and reopens the LOG-829 multi-Shipment deadlock surface; it is not a claim that a deadlock was reproduced. Pre-discover and lock the complete manifest Shipment set before Mission/Assignment in the eventual correction.
- Recovery currently locks the Operations Membership after Shipment/Mission/Assignment. Move the complete A0 authorization prelude before the Inbox set and all domain locks. Revalidate membership and active User after locks. The nested close helper must consume the already-authorized context/locked set, not perform a late independent authorization lookup.
- Recovery evidence acquisition is not yet one consistent order: the main path locks PickupAttempt → Courier attestation → Store non-handover → Store handover, while the evidence-manifest helper locks PickupAttempt → Store non-handover → Store handover → Courier attestation. Consolidate to one published evidence class order; all rows of each class sorted by PK. Store's independent writer order (Order → VendorOrder → Store → Fulfillment Authorization → Readiness/Nomination/Handover) remains separate and must not start locking Logistics Shipment/Mission/Assignment rows.

### 4. Refined canonical lock phases (supersedes conflicting earlier sub-order notes)

| Phase | Canonical order | Applicability / rule |
|---|---|---|
| A0 | signing-key registry → actor Accounts User(s) → Operations Membership(s), if privileged → signed-command replay reservation | Security prelude; User and Membership IDs sorted by PK. Membership is not locked for Courier self-service. Key/replay tables are future design entities. |
| A0-I | complete Orders Inbox event set → exact Fulfillment Authorization, where lifecycle consumer requires it | Integration/recovery event envelope is acquired before Shipment. Sibling Inbox rows sorted by PK; no late Inbox acquisition. Existing activation/revocation consumer keeps Inbox → Authorization → Shipment. |
| B | all affected Shipment rows | Ascending PK; discover complete set without locks first. For recovery this is the union of every Shipment in the exact sealed Assignment manifest, not only the triggering Shipment. |
| C1 | all involved Mission rows | Ascending PK. |
| C2 | all involved MissionOffer rows | Ascending PK, after Mission and before Assignment. This explicit subphase aligns accept/withdraw/revocation paths; do not lock Offer after Assignment in a path that another path locks Offer before Assignment. |
| D | all involved Assignment rows | Source, receiver and affected siblings, ascending PK. Revalidate exact manifests and current statuses. |
| E1 | PickupAttempt rows | Ascending PK. |
| E2 | Store-side non-handover and handover evidence | Fixed class order: StorePackageNonHandoverAttestation → StorePackageHandover; rows sorted by PK. Preserve the Store writer's independent parent-lock order. |
| E3 | Courier pickup reconciliation attestation / CourierReceipt | Ascending PK. Receipt is created only after exact attempt and Store handover are validated. |
| F | ShipmentCustody genesis row → existing CourierCustodyTransfer lineage | Lock root, then all existing Transfers by sequence/PK; recompute holder/predecessor after locks. Do not use root alone as current holder after Transfers exist. |
| G1 | CourierCustodyHandoff rows | Ascending PK; only after B–F. |
| G2 | Handoff assertions and domain idempotency/replay rows | Deterministic class order, then PK. This is distinct from the signed-command replay reservation in A0. |
| G3 | append the new Transfer and terminal Handoff update | Only after G2 assertions and F predecessor have been revalidated; all in one transaction. |
| H | OP-18 Case → Resolution → Hold/Retention → Evidence records | Exact order and rows after physical model is specified; no status transition without complete aggregate locks. |
| I | private evidence asset metadata | Last. No storage/network/byte I/O under domain locks; deletion claim/outbox in transaction, external deletion async/idempotent. |

The MissionOffer C2 subphase and the A0/A0-I distinction refine LOG-838/LOG-829; they do not change the Shipment-first domain rule. For ordinary non-signed internal background commands, omit A0 only where no actor/key authorization is involved; retain A0-I when processing Orders lifecycle Inbox events.

### 5. Command-path conformance findings against this target

- **Issue Mission Offer:** currently B → C1 → create Offer. Target B → C1 → C2; no Assignment lock is needed when issuing. Revalidate manifest and mission after B/C1.
- **Accept Mission Offer:** currently B → C1 → Offer → read lineage without locking complete existing Assignment/Custody rows → create Assignment → withdraw sibling Offers. Target B → C1 → C2 → D (existing relevant Assignments) → F (lineage where present) → create Assignment / update Offer and sibling Offers within the documented C2/D write set. Exact Offer-vs-Assignment write scope must be kept consistent with revocation.
- **Arrival / Receipt / Courier pickup attestation:** core B → C1 → D prefix is sound. Arrival/receipt then use E. Receipt creates genesis Custody only after PickupAttempt, exact Store handover and CourierReceipt prerequisites. Make Store and Courier evidence sub-order explicit and use `of=("self",)` on joined reads unless those rows were already locked in their phase.
- **Assignment closure:** currently B → C1 → D, then reads Custody/Transfer lineage without row locks and checks Operations permission late. Target A0 → B → C1 → D → F (lock complete lineage) → E (exact unresolved pickup/closure evidence) → status mutation. Recompute holder for every manifest Shipment after F locks. Courier closure request is self-service: A0 actor User binding, no Operations Membership; then B/C1/D/F and required evidence.
- **Handoff initiation:** currently Shipment → Handoff idempotency row → root/Transfer lineage (root query joins Assignment) → receiver Assignment; source/receiver Missions are not explicitly locked. Target A0 actor User binding → B → C1 (both Missions) → D (source/receiver Assignments sorted) → F → G1/G2. Derive source Assignment from locked lineage; no Handoff/idempotency row lock before F.
- **Handoff assertion:** currently Shipment → Handoff joined to Assignment/Custody → assertion replay/row → helper locks Assignments and latest Transfer. Target A0 actor User binding → B → C1 → D → F → G1 → G2 → G3. The Transfer append follows both assertions and the locked predecessor. Scope all joined locks explicitly; avoid `select_for_update()` with unscoped `select_related()`.
- **Orders lifecycle consumer:** preserve A0-I Inbox → exact Authorization → B Shipment → C1 Mission → C2 Offer → D Assignment → E PickupAttempt. For a multi-event recovery, lock the complete Inbox set and complete manifest Shipment set before Mission/Assignment.
- **Operations recovery:** current Membership-after-domain and late complete-manifest Shipment locking are both blockers; target A0 → A0-I (all candidate Inbox events) → B (all manifest Shipments) → C1 → C2 if needed → D → E/F as required → H/audit append. Do not invoke a helper that expands B after C/D.

### 6. PostgreSQL Runtime writer-boundary qualification

- Existing `logistics/migrations/0015_courier_custody_database_guards.py` installs immediate BEFORE triggers and useful relational/append-only checks. The trigger file itself states that it does not authenticate the database client. A raw SQL caller able to DML can supply an `asserted_by_id`/actor identity matching the Courier principal; that equality is not proof of authentication.
- The Handoff UPDATE trigger can acquire the Shipment lock only after PostgreSQL has already selected/locked the Handoff row for UPDATE. Therefore the trigger cannot guarantee Shipment-first order for arbitrary raw SQL. Deferred constraints from LOG-840 do not solve that authorization/lock-order problem.
- No Logistics `logistics_security` schema, signed-command verifier, key registry, replay ledger, Runtime DML revocation or least-privilege grant migration exists in the audited source. The repository's PostgreSQL privilege and Ed25519 proofs are Catalog-scoped disposable mechanisms; their own documentation explicitly says they do not prove Logistics integration.
- `FreshMarket/settings.py` defaults `DB_USER` to `postgres` and password to empty; the Logistics CI workflow explicitly uses `DB_USER=postgres`. These are repository development/CI configuration facts, **not evidence about an external production deployment**. Current CI therefore does not prove the Logistics code works under the intended least-privilege Runtime role.
- LOG-825/LOG-826 already establish the proposed direction: protect only custody-sensitive write capabilities (not a blanket app-wide privilege rewrite), use a Logistics-specific `PMLOGSGN` Ed25519 envelope, and expose a narrow signed command consumer with a closed typed command allowlist. However, the root proposal says “eight typed commands” without enumerating all eight exact command names/payload schemas or closing the protected-table/write-set inventory. The exact command registry, affected tables (including Assignment/Mission lifecycle mutations that affect Custody authority), verifier ownership/grants, fixed search path, key lifecycle/rotation/revocation, nonce retention and actual Runtime denial matrix remain freeze blockers.
- Threat model remains arbitrary SQL under ordinary Runtime identity, not full Django process/host/signer compromise. The signing seed must remain outside PostgreSQL; verifier keys and replay state must be isolated; the DB command must re-read current actor/User/Membership and acquire the complete canonical lock set itself. Deferred constraints remain defense-in-depth, not authorization.

### 7. Required qualification before Physical Design Freeze

1. Finalize UserAdmin/account deactivation/reactivation semantics and the shared User/Membership lock protocol; include concurrent active-admin removal/grant and actor authority revocation tests.
2. Correct the recovery complete-manifest Shipment lock acquisition and move privileged authorization ahead of Inbox/domain locks; standardize recovery evidence lock class order.
3. Reconcile every command to A0/A0-I/B/C1/C2/D/E/F/G/H/I and make every joined `select_for_update(of=("self",))` scope explicit.
4. Enumerate the exact eight (or revised, explicitly justified count of) signed command operations and their canonical payload fields, exact affected table write sets, idempotency/replay semantics and permission predicates.
5. Specify Runtime/owner/migrator/verifier roles, protected-table DML denial, SECURITY DEFINER ownership/search_path/grants and key/replay lifecycle for Logistics specifically. Do not treat Catalog proof as Logistics proof.
6. Add Logistics-specific PostgreSQL 18 privilege-denial and two-connection adversarial tests covering account/membership races, Inbox recovery across multi-Shipment manifests, normal Handoff vs Operations Case, Assignment closure vs Handoff, replay vs changed payload, and every overlapping command pair.

**Status:** LOG-841 is a source-grounded design reconciliation, not a physical freeze. No new owner/product decision is made here. The account reactivation/membership retention policy remains explicitly open. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-842 — Signed-command write-set and Accounts authority lifecycle reconciliation (2026-12-03)

**Baseline:** `88f4945da5d4f26081aa081502e3c6a1088b9f95`. Read-only source/design reconciliation of LOG-826/827/841 against current Accounts, Operations, Handoff, Assignment and recovery source. No application code, SQL, migration, API, role/grant, credential or test was changed or run.

**Exact baseline CI:** Logistics Validation #137, run [47017247978](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/47017247978), job 143949701160, succeeded for this exact HEAD. Django configuration and migration consistency passed; PostgreSQL 18.6/PostGIS Logistics suite: **115 tests passed** (58.113s). This is not OP-18, least-privilege Runtime, full-platform, production or pilot qualification.

### 1. Exact domain write sets of the eight LOG-826/827 commands

Future Case/Evidence/Resolution/Retention/security record names below are conceptual, not frozen Django model or SQL table names.

| Command | Actor / permission | Domain writes in one transaction | Explicit non-writes / required locked reads |
|---|---|---|---|
| `HANDOFF_INITIATE` | Active Accounts USER bound to current-holder Courier; no Operations Membership | Insert one existing `CourierCustodyHandoff`; successful command ledger/outcome and required audit | No Shipment, Mission, MissionOffer, Assignment, genesis Custody or Transfer mutation. Lock/revalidate Shipment, involved Missions, source/receiver Assignments and complete Custody lineage. Return generated Handoff UUID. |
| `HANDOFF_ASSERTION_RECORD` | Active Accounts USER bound to exact releasing Courier (RELEASE) or named receiving Courier (RECEIPT); no Operations Membership | Insert one immutable existing `CourierCustodyHandoffAssertion`; if this is the second valid independent assertion, append exactly one normal Transfer and update Handoff to COMPLETED; command ledger/outcome | No Mission/Assignment mutation. Lock/revalidate Shipment, Missions, both Assignments, Custody predecessor, Handoff and assertions. Conflict must fail without leaving REVIEW_REQUIRED; only Case opening may create that state. |
| `RECONCILIATION_CASE_OPEN` | Active Admin/Supervisor; `custody.case.open` | Insert one OPEN Case; update exact Handoff PENDING → REVIEW_REQUIRED; command ledger/outcome and audit | No Transfer, Assignment or Mission mutation. Require exact Shipment/Handoff/current-lineage binding, no existing Case/Transfer, reason code and bounded narrative. |
| `RECONCILIATION_EVIDENCE_ATTACH` | Active Admin/Supervisor; `custody.evidence.record` | Append immutable attachment/link record from exact inspection Evidence to opaque READY private-asset reference; command ledger/outcome and audit | Do not mutate immutable Evidence to add a file pointer. No file bytes, path, URL, storage key or MediaAssets-owned asset state is written by Logistics. Attachment relation is a future conceptual entity; schema remains open. |
| `PHYSICAL_INSPECTION_RECORD` | Active Admin/Supervisor; `custody.evidence.record`; inspector is neither involved Courier | Append immutable Case-bound inspection Evidence; command ledger/outcome and audit | No Case/Handoff status, Transfer, Assignment or asset-byte mutation. Photo is optional corroboration, never proof alone. |
| `RECONCILIATION_CASE_RESOLVE` | Active Admin; `custody.case.resolve`; resolver differs from opener and every Evidence recorder | Append immutable Resolution; close Case; set Handoff RESOLVED; for TRANSFER_TO_NAMED_RECEIVER append exactly one Operations-sourced Custody lineage event; for KEEP_CURRENT_HOLDER append no holder event; command ledger/outcome | No Assignment/Mission mutation, arbitrary receiver or free-text holder. Current `CourierCustodyTransfer` is bilateral-Handoff-specific and cannot simply be reused for Operations transfer; unified lineage design is required first. |
| `LEGAL_HOLD_CHANGE` | Active Admin; `custody.retention.manage` | Append immutable HOLD_PLACED or HOLD_RELEASED event; command ledger/outcome and audit | Do not use a mutable Hold flag as source of truth. Lock Case, all in-scope Evidence and private-asset metadata; derive active Hold from event history. |
| `EVIDENCE_DELETE_AUTHORIZE` | Active Admin; `custody.retention.manage` | Append immutable deletion-authorization record with actor/reason; command ledger/outcome and audit | Authorization is not deletion or deletion claim. No storage I/O or MediaAssets byte/asset mutation. Separate worker performs DELETE_CLAIMED, idempotent external deletion and positive FILE_DELETED acknowledgement. |

Every successful command also completes its replay-ledger/outcome record in the same transaction. Exact same command ID + exact envelope digest returns prior outcome after current key/actor/permission checks; changed bytes under same ID and nonce reuse reject. Whether denied attempts need a separate durable audit stream remains open.

### 2. Protected writers outside the eight OP-18 commands

The eight-command registry is not the whole custody-sensitive write boundary. `Mission`, `MissionOffer`, and `MissionAssignment` are not direct write targets of these eight commands, but their lifecycle changes affect Custody eligibility and therefore require narrow trusted writer capabilities; they must not be arbitrary Runtime DML. `ShipmentCustody` remains immutable genesis evidence. Existing `CourierCustodyHandoff`, `CourierCustodyHandoffAssertion`, and `CourierCustodyTransfer` are protected writers. Future Case/Evidence/attachment/Resolution/Retention/deletion-authorization/key/replay records are also protected. A command write-set is not the same as its read-lock set; no blanket rewrite of unrelated Logistics tables is proposed.

### 3. Envelope and canonical lock prelude

LOG-826 remains the proposal: independent `PMLOGSGN` domain prefix; bounded canonical big-endian envelope; Ed25519 detached signature over exact bytes; closed operation registry; typed versioned payload; authenticated Accounts USER actor; internal Shipment aggregate ID; command UUID; random globally unique nonce; key ID; issued/expiry timestamps; correlation UUID. Five-minute maximum lifetime and 30-second future skew are candidate bounds, not approved constants. Database time is authoritative. Private signing seed stays outside PostgreSQL; only public verification material is stored there.

A0 order: signing-key registry → actor Accounts User rows → Membership rows for privileged Operations commands → signed-command replay reservation. User/Membership sets are sorted by PK. Courier commands lock/re-read active User but do not lock Operations Membership. A0 completes before domain locks. For Orders recovery, A0-I locks the complete candidate Inbox set and exact Fulfillment Authorization before B.

Domain phases: B all affected Shipments (ascending PK) → C1 Missions → C2 MissionOffers → D Assignments → E Pickup/Store/Courier evidence in fixed class order → F genesis Custody and complete Transfer lineage → G1 Handoffs → G2 Assertions/domain idempotency rows → G3 new Transfer + terminal Handoff update → H Case/Resolution/Retention/Evidence → I private-asset metadata. Pre-discover complete row sets; never acquire an earlier-phase row late. Use `select_for_update(of=("self",))` for read-only joins. Include PostgreSQL FK KEY SHARE effects in physical lock proof.

### 4. Accounts User / Operations Membership lifecycle

Current source facts: UserAdmin edits `is_active`/`is_superuser` through default save; no shared account-security lifecycle service or explicit User row lock exists. `has_permission()` trusts the passed in-memory User state and reads Membership unlocked. Membership grant/update checks actor/target before locks, then locks active Admin Membership rows and target Membership, but not actor/target User rows. Its last-admin count does not require the related Accounts User to be active. Existing tests are sequential and do not prove concurrent account/Membership authority revocation.

Required A0-M target: pre-discover actor, target and currently effective Admin User IDs; lock the complete relevant User set ascending by PK; then lock corresponding Admin Membership rows plus target Membership ascending by PK; re-read and validate after locks. If the effective set changed, restart/expand before taking a later-phase lock. Effective Admin requires both `User.is_active=true` and `Membership.is_active=true`. Membership grant/update and Accounts changes to `is_active`/`is_superuser` must share this protocol. Profile-only edits need not use it. Last-platform-superuser protection is not currently implemented and remains a separate platform bootstrap policy.

**Account deactivation/reactivation is OWNER-OPEN.** Recommended least-privilege option for review: deactivation atomically disables the account and suspends any Logistics Membership while retaining its row and role; reactivation restores Accounts login only and does not silently reactivate Logistics authority; a platform superuser must explicitly reactivate the retained Membership. This is a recommendation, not an approved decision. Alternative: retain Membership.is_active and let User.is_active alone suspend effective authority, thereby restoring old role on account reactivation; that also requires an explicit owner choice.

### 5. Remaining design gaps

1. Evidence attachment must not mutate an immutable Evidence row; use an append-only attachment relation or create Evidence and attachment together.
2. Case resolution requires Handoff RESOLVED and an Operations-sourced lineage event. Current Handoff has no RESOLVED state and current Transfer requires bilateral assertions; unified lineage must resolve this before freeze.
3. Eight OP-18 commands do not cover Mission/Offer/Assignment lifecycle writes; enumerate their protected writer capabilities separately.
4. A0-M must serialize account/Membership authority mutations against command authorization.
5. No Logistics signer/verifier/key registry/replay ledger or least-privilege Runtime boundary exists. Catalog proofs are patterns only.

**Stage result:** source/write-set mapping completed as proposal. Account policy, attachment representation, unified lineage, denied-attempt audit and non-OP-18 protected-writer capabilities remain open. No code, SQL, migration, API, grants or tests changed/run. Physical Design Freeze **NO**; Implementation Authorization **NO-GO**.


## LOG-843 — Owner-approved Accounts / Logistics Membership lifecycle policy (2026-12-03)

The owner approved this policy:

- Accounts deactivation atomically suspends the user's Logistics Operations Membership in the same transaction.
- Preserve the Membership row and its role/history; do not delete it.
- Accounts reactivation restores login only and must not restore Logistics operational authority.
- A platform superuser must explicitly reactivate the retained Membership as a separate action, after confirming the Accounts User is active.
- Effective Logistics authority requires both Accounts User and Membership active.

The shared A0-M protocol is mandatory: lock the complete relevant Accounts User set in ascending PK order, then corresponding Membership rows in ascending PK order, then re-read and validate. Deactivation and Membership suspension are one atomic unit. User reactivation does not mutate Membership. Explicit Membership reactivation checks target User active and current actor authority. Last-effective-Admin counts require both active flags.

**Owner policy is CLOSED; implementation and concurrent race qualification are NOT DONE.** This decision does not authorize code/SQL/migration/grant changes. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-844 — Mission / Offer / Assignment protected-writer and lock-order audit (2026-12-03)

**Scope:** read-only source audit of `logistics/missions/services.py`, `dispatch.py`, `assignment_services.py`, `integrations/recovery.py`, and Operations authority services after owner approval in LOG-843. No source code, SQL, migration, API, grants or tests changed.

### Writer capability inventory

| Capability / entrypoint | Records written | Lock phases observed | Audit disposition |
|---|---|---|---|
| Mission planning — `create_mission_with_manifest` | New Mission, ManifestRevision, ManifestItems; seal revision | Shipment rows are locked before inserts, but no explicit PK ordering is present in the Shipment locking query | B-order is not deterministic; must order by Shipment PK and revalidate exact set before writes. |
| Offer issuance — `issue_mission_offer` | New MissionOffer; Mission PREPARED→OFFERED | Shipment(s) → Mission → insert Offer | Broad order is consistent with B→C1→C2, but existing idempotency Offer is read without row lock; concurrent same-key behavior depends on uniqueness/transaction retry. Eligibility provider work currently occurs while domain locks are held and must be reviewed for external I/O/latency before physical freeze. |
| Offer acceptance — `accept_mission_offer` | New Assignment; accepted Offer update; competing Offers withdrawn; Mission→ASSIGNED | Shipment(s) → Mission → selected Offer; Assignment insert; only then lock competing Offers | **Confirmed phase inversion:** C2 sibling Offer locks occur after D Assignment insert. Pre-discover and lock the complete affected Offer set before any Assignment insert/update. Account/User authentication freshness is outside this function's current contract and must be supplied by trusted entrypoint. |
| Courier closure request — `request_assignment_closure` | Assignment→CLOSING | Caller-supplied actor active check → Shipment(s) → Mission → Assignment | Courier self-authority is checked using the in-memory User before domain locks; no fresh locked Accounts User validation. Must use A0 User lock/recheck before B. |
| Operations closure — `close_assignment_before_pickup` | Assignment→CLOSING / RECONCILIATION_REQUIRED / CLOSED | Shipment(s) → Mission → Assignment; then unlocked evidence/lineage reads; permission check occurs after domain locks | **A0 ordering gap:** Operations permission check is after B/C1/D and is not a fresh locked User+Membership check. It must be performed at A0/A0-M before domain locks. Evidence is read-only here; its append-only writers must serialize through the same Shipment aggregate root. |
| Orders recovery — `recover_pre_pickup_revocation` | Assignment, Mission, CourierReceipt, ShipmentCustody, RecoveryAudit, Inbox event/sibling Inbox events | Candidate Inbox set → triggering Shipment → Mission → Assignment → Membership → Pickup/Store evidence; in some branches nested full-manifest Assignment closure | **Two confirmed order defects:** (1) Membership authorization is acquired after Shipment/Mission/Assignment rather than in A0/A0-M; (2) nested `close_assignment_before_pickup` can acquire sibling manifest Shipment locks after Mission/Assignment locks have already been acquired. The complete Shipment set must be pre-discovered and locked before entering domain phases; do not call a helper that acquires earlier-phase locks late. |

### Canonical protected-writer capabilities outside OP-18

The eight signed OP-18 commands remain a closed, separate registry. These lifecycle capabilities are not to be silently added to that registry:

1. `MISSION_PLAN_CREATE`: create Mission + sealed immutable manifest from exact Shipment set.
2. `MISSION_OFFER_ISSUE`: issue idempotent offer and transition Mission PREPARED→OFFERED.
3. `MISSION_OFFER_ACCEPT`: accept exact offer, create Assignment, withdraw all competing issued offers, transition Mission→ASSIGNED.
4. `COURIER_ASSIGNMENT_CLOSE_REQUEST`: authenticated assigned Courier requests CLOSING.
5. `OPERATIONS_ASSIGNMENT_CLOSE`: Operations Admin/Supervisor closes only after complete-manifest responsibility/evidence checks.
6. `ORDERS_REVOCATION_RECOVERY`: privileged recovery across complete Inbox set, Shipment manifest, Assignment, Pickup/Store evidence, Custody genesis, Mission and immutable audit.

These names are capability labels for architecture mapping, not approved signed command names, API names, or frozen function/table names. Each needs its own actor/permission predicate, exact write set, idempotency contract, and canonical lock-set definition.

### Required lock placement

- A0: current authenticated Accounts User (Courier or Operations actor); signing key/replay only for signed commands.
- A0-M: for privileged Operations actions, actor User and all relevant active Admin User rows sorted by User PK, then corresponding Membership rows sorted by Membership PK; revalidate actor superuser/role and effective Admin set.
- A0-I: recovery's complete candidate Inbox event set and exact Fulfillment Authorization before B.
- B: complete affected Shipment set sorted by PK; Mission planning must add explicit ordering.
- C1: Mission rows sorted by PK.
- C2: complete selected + competing MissionOffer rows sorted by PK, all acquired before Assignment writes.
- D: Assignment rows sorted by PK; new Assignment inserts only after earlier phases are complete.
- E/F/G/H/I: evidence and Custody lineage phases as already specified; no late acquisition of an earlier phase.

### LOG-843 policy integration

The approved account policy means account deactivation must lock/revalidate the target Accounts User, then its Logistics Membership, suspend Membership atomically, and preserve the row/role. Account reactivation changes only Accounts User; explicit Membership reactivation separately locks actor/target Users before Membership rows, requires a currently authorized platform superuser and an active target User. The existing membership service does not yet implement this A0-M protocol.

**Stage result:** first-pass writer inventory and concrete lock-order gaps identified. This is not proof of a live deadlock; no concurrent two-connection reproduction was run. Remaining work: inspect all Pickup/Handoff/Orders Inbox writers and implicit FK locks, reconcile every capability to a single global lock graph, and define safe helper composition so no nested service acquires an earlier-phase lock. No implementation is authorized. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-845 — Pickup / Handoff / Orders Inbox lock-order audit (2026-12-03)

**Scope:** first-pass read-only inspection of `logistics/pickup/services.py`, `handoff_services.py`, `lineage.py`, `integrations/inbox.py`, `consumer.py`, `dispatch.py`, `recovery.py`, `orders/fulfillment_read_port.py`, `orders/outbox.py`, and the Store handover/non-handover writers in `stores/services.py`. No code, SQL, migration, API, grants or tests changed or ran.

### Confirmed Pickup writer behavior

- Arrival: authenticated actor is checked from the in-memory `actor.is_active`; then exact Shipment → Mission → Assignment → PickupAttempt idempotency row; insert PickupAttempt.
- Receipt: exact Shipment → Mission → Assignment → PickupAttempt → CourierReceipt replay → StorePackageHandover; then insert CourierReceipt and immutable ShipmentCustody.
- Courier reconciliation attestation: Shipment → Mission → Assignment → PickupAttempt → existing Courier attestation; it reads the matching Inbox event without locking it, then appends immutable Courier evidence.
- The shared helper sorts the requested Shipment PK set, then locks Mission and Assignment, but current Pickup callers pass only the one triggering Shipment. It does not acquire A0 User freshness, and it does not explicitly lock joined Mission/Assignment relations via a uniform scope contract.
- Store handover is independently written in Orders/Stores order: Order → VendorOrder → Store → Fulfillment Authorization → Store readiness / optional Courier nomination → StorePackageHandover. The Logistics receipt path reaches the Store handover only after Shipment → Mission → Assignment → PickupAttempt. The Store writer does not lock Logistics Shipment/Mission/Assignment rows; no direct reverse row-lock edge was identified in this inspected pair. The cross-module FK and retry boundary still needs explicit qualification.

### Confirmed Handoff writer behavior

- Initiation: Shipment → idempotency/Handoff replay row → ShipmentCustody query joined to Assignment (default `FOR UPDATE` may lock both) → Transfer lineage → receiving Assignment (joined to ManifestRevision). It does not explicitly lock the involved Mission rows; it acquires Handoff before the canonical Custody/Assignment phases and may implicitly lock Assignment before Mission.
- Assertion: Shipment → Handoff query joined to source Assignment, receiving Assignment and ShipmentCustody (default joined-row locking) → assertion replay/existing Assertion → insert Assertion. If this is the second assertion, `_complete_if_reconciled` then locks Assertions, then source/receiver Assignments, then latest Transfer, inserts Transfer and updates Handoff. **Confirmed late lower-phase acquisition:** Assignment D is acquired after Handoff/Assertion rows; the path also omits explicit Mission C1 locks.
- `_current_lineage` and completion correctly scope the nullable self-referential Transfer query with `of=("self",)`; this does not fix the unscoped ShipmentCustody/Handoff joins or late Assignment locks.
- The current Transfer insert references Shipment, Handoff, predecessor Custody/Transfer and both Assignments. Those parent rows must be part of the explicitly acquired, canonical lock set before the insert; FK KEY SHARE effects are not a substitute for the protocol.

### Orders Inbox and Outbox writer inventory

| Entry point | Lock/write behavior | Audit result |
|---|---|---|
| `receive_orders_fulfillment_event` | Locks exact Inbox event ID; for valid receipt may lock an existing logical-transition Inbox row; inserts Received/Quarantined event | Inbox-local serialization; logical-transition uniqueness race is handled through savepoint/constraint fallback. |
| `process_orders_fulfillment_inbox_event` | Locks the Inbox event first; Orders read port then locks exact Fulfillment Authorization; revocation consumer locks Shipment → Mission(s) → MissionOffer(s) → Assignment(s) → PickupAttempt(s) | The A0-I prefix and B/C1/C2/D/E order are directionally consistent for this consumer. Mission/Offer/Assignment sets must be revalidated as complete after preflight. |
| `dispatch_orders_outbox_event_to_logistics` | Reads Outbox lease, receives/consumes Inbox event, then acknowledges Outbox through a separately locked lease transition | No reverse Outbox→Logistics lock edge was found in inspected Outbox claim/transition services; keep Outbox lease code transport-only and prohibit callbacks into Logistics while holding its row lock. |
| `recover_pre_pickup_revocation` | Locks candidate Inbox rows, then triggering Shipment → Mission → Assignment; only afterward locks Operations Membership; later locks Pickup/Store evidence and may lock PickupAttempt rows across the whole manifest | A0/A0-M still occurs too late; only the triggering Shipment is locked before manifest-wide evidence work; nested full-manifest closure remains an earlier-phase lock hazard. Recovery does not yet lock/revalidate the exact Orders Authorization as part of A0-I. |
| `_resolve_sibling_revocation_events` | Updates sibling Inbox events already selected into the prelocked candidate set | Safe only if the candidate set is complete and immutable for the transaction; any newly discovered sibling must not be locked after B. |

### Actor, helper and phase findings

1. Pickup and Handoff Courier entry points rely on a previously loaded `actor.is_active`; they need A0 User row lock + fresh re-read before Shipment locks. This is an authorization freshness gap, not a finding that a Courier requires Operations Membership.
2. Operations recovery must perform the approved A0-M sequence (actor/target Users sorted, then Membership rows sorted) before A0-I and before any Shipment lock. LOG-843 policy is owner-approved but not implemented.
3. Handoff initiation and assertion must pre-discover all involved Shipment, Mission and Assignment rows; acquire B → C1 → C2 (if applicable) → D before E/F/G/H. Do not let `_current_lineage` or `_complete_if_reconciled` acquire Assignment after Custody/Handoff/Assertion locks.
4. Pickup's current single-Shipment path can use a bounded prelocked scope, but recovery/closure needs the entire sealed manifest Shipment set. A helper must declare its required prelocked IDs and must not silently expand the lock set.
5. Recovery's evidence-manifest helper reacquires PickupAttempt rows and Store/Courier evidence after Mission/Assignment; the main recovery path and evidence-manifest helper do not share one explicit E-subphase order. Define one deterministic order for PickupAttempt, Store handover/non-handover, Courier attestation, Receipt and Custody.
6. All helper entry points need explicit transaction ownership, required lock-set declaration, row-scope declaration (`of=("self",)` when joined rows are not part of the phase), and a prohibition on acquiring any earlier phase.

### PostgreSQL FK lock implications — initial map

- PickupAttempt inserts reference Shipment, MissionAssignment and Accounts User; CourierReceipt references PickupAttempt and Accounts User; ShipmentCustody references Shipment, PickupAttempt, CourierReceipt and MissionAssignment.
- Handoff inserts reference Shipment, ShipmentCustody, predecessor Transfer, source/receiving Assignments and Accounts User; Assertion references Handoff, Shipment and Accounts User; Transfer references Shipment, Handoff, predecessor Custody/Transfer and both Assignments.
- Recovery audit references Inbox, actor and domain identities; inbox rows reference their persisted source identities according to the existing model.
- Store handover / non-handover evidence references Store, Fulfillment Authorization and actor; its external Shipment/Pickup identifiers are scalar references in the inspected service contract.
- PostgreSQL FK checks acquire KEY SHARE locks on referenced parent rows. The physical protocol must pre-acquire referenced parent rows in the global phase order before child inserts, and must explicitly account for KEY SHARE conflicts with concurrent parent UPDATE/DELETE/FOR UPDATE. A FK check does not provide deterministic set ordering, freshness revalidation, or a substitute for a deliberate row lock.

### LOG-845 disposition

Confirmed source-level lock-order defects: Handoff initiation/assertion (joined/late Assignment and missing Mission phases), stale User active checks in Pickup/Handoff, and Operations recovery A0-M/A0-I placement plus incomplete manifest Shipment locking. The Inbox consumer's event → Authorization → Shipment → Mission → Offer → Assignment → PickupAttempt progression is a useful aligned path, subject to complete-set revalidation. The Store handover writer retains its own Order → VendorOrder → Store → Authorization ordering and showed no direct reverse lock edge with the inspected Logistics receipt writer.

No production deadlock is claimed or reproduced. No two-connection test was run. This is a first-pass source audit, not a complete database catalog/FK constraint audit. Next: construct the unified lock graph, resolve the E subphase and Orders Outbox boundary, define prelocked helper contracts, then perform a catalog-backed FK map and later adversarial PostgreSQL 18 qualification. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-846 — Unified protected-writer lock graph and prelocked helper contract (2026-12-03)

**Status: consolidated design contract / source-derived proposal; not a physical schema or implementation authorization.** This graph reconciles the eight OP-18 signed commands, six Mission/Offer/Assignment/Recovery capabilities, Pickup/Handoff writers, Orders Inbox receive/consume/recovery, and the Stores evidence boundary. It supersedes the separate per-flow ordering sketches as the single target ordering for future qualification. Existing source still violates several edges listed below.

### 1. Global phase graph

The required acquisition order for a transaction that touches the corresponding phases is:

| Phase | Canonical lock set | Rules |
|---|---|---|
| A0-K | Signing-key registry rows (signed OP-18 commands only) | Resolve and lock exact key/version before trusting signature state; deterministic key identity order. |
| A0-U | All relevant Accounts User rows | Actor and target Users, complete set discovered first, ascending PK; lock then re-read active/superuser state. Applies to Courier and Operations entrypoints. |
| A0-M | Operations Membership rows (privileged Operations flows only) | After all relevant User locks, lock Membership rows ascending PK; re-read actor role, active state and effective-admin invariant. LOG-843 owner policy governs lifecycle. |
| A0-R | Replay reservation / command identity rows | Reserve exact command identity after key and actor authority are current; unique-conflict path must resolve without acquiring earlier phases late. |
| A0-I | Complete candidate Orders Inbox event set and exact Orders Fulfillment Authorization | Recovery: A0-M precedes A0-I. Lock all candidate/sibling events and the exact Authorization before any Shipment. Normal consumer: event then exact Authorization. No late sibling discovery/lock after B. |
| B | Complete affected Shipment set | Discover complete set (including all sealed Manifest members); lock ascending Shipment PK; re-read state and relationship membership. |
| C1 | Complete affected Mission set | Lock ascending Mission PK after B. |
| C2 | Complete affected MissionOffer set | Selected and every competing/withdrawn Offer, ascending PK, after C1 and before any Assignment insert/update. |
| D | Complete existing Assignment set | Lock ascending Assignment PK after C2; new Assignment inserts only after B/C1/C2 are complete. |
| E1 | PickupAttempt and its replay/idempotency rows | Complete exact set, deterministic model/PK order. |
| E2 | Stores-owned StorePackageHandover / StorePackageNonHandover evidence rows, when needed | Read/lock only the exact evidence required; never mutate Stores-owned evidence from Logistics. |
| E3 | CourierPickupReconciliationAttestation and CourierReceipt rows | Deterministic model/PK order; receipt depends on exact PickupAttempt and Store handover evidence. |
| F | ShipmentCustody genesis and existing Custody/Transfer lineage | Lock exact lineage rows in deterministic sequence/PK order; append only after parents are locked. |
| G | CourierCustodyHandoff rows | Exact Handoff rows, deterministic PK order. |
| H | Handoff Assertions, Reconciliation Case/Resolution, inspection Evidence, retention/authorization records | Deterministic model then PK order; append-only records remain immutable. |
| I | Private asset metadata / Evidence attachment relation | Lock metadata only after its owning Evidence/Case phase; no file-byte I/O under database locks. |

A transaction skips phases it does not need but MUST NOT reverse or revisit a completed phase. A0-M is a child of A0-U and must precede A0-I in privileged recovery. For non-Operations Courier commands, A0-M is absent; do not impose an Operations Membership requirement on Courier authority.

### 2. Writer-to-phase crosswalk

| Writer / capability | Required lock prefix and domain phases | Intended writes |
|---|---|---|
| `MISSION_PLAN_CREATE` | A0-U → A0-M → **MP-R0** (preliminary replay candidate read) → B → exact replay verification / savepoint { admission + **C1/C1R** } → **J-MP** (audit/success finalization) | WP-D owns outermost D-12 READ COMMITTED transaction; exact replay digest is checked after B is locked; A0-U/A0-M and complete Shipment set B remain held through savepoint rollback and rejection-audit persistence. Owner-approved target (LOG-935; phase labels per AR-3, LOG-938-R4), not implemented; see LOG-936. |
| `MISSION_OFFER_ISSUE` | A0-U → B → C1 → C2 | Offer insert and Mission PREPARED→OFFERED. |
| `MISSION_OFFER_ACCEPT` | A0-U → B → C1 → C2 (all competing Offers) → D | Assignment insert, selected Offer acceptance, competing Offer withdrawal, Mission→ASSIGNED. |
| `COURIER_ASSIGNMENT_CLOSE_REQUEST` | A0-U → B → C1 → D | Assignment→CLOSING. |
| `OPERATIONS_ASSIGNMENT_CLOSE` | A0-U → A0-M → B → C1 → D → E/F read/revalidation | Assignment closure state only after complete-manifest responsibility/evidence checks. |
| `ORDERS_REVOCATION_RECOVERY` | A0-U → A0-M → A0-I → B → C1 → C2 → D → E → F | Recovery state, evidence/Custody reconciliation, sibling Inbox outcomes and immutable audit. |
| Pickup arrival | A0-U → B → C1 → D → E1 | PickupAttempt insert. |
| Pickup receipt | A0-U → B → C1 → D → E1 → E2 → E3 → F | CourierReceipt and ShipmentCustody append. |
| Pickup reconciliation attestation | A0-U → B → C1 → D → E1 → E3 | Immutable Courier attestation; if Inbox event state is a write precondition, include its exact event in A0-I rather than reading an unlocked mutable state. |
| Handoff initiation | A0-U → B → C1 → D → E/F → G | Handoff insert only as defined by OP-18 write-set; no implicit joined Assignment lock after G. |
| Handoff assertion / normal completion | A0-U → B → C1 → D → E/F → G → H | Assertion append; on second independent valid assertion, exactly one normal Transfer and Handoff completion. |
| OP-18 Case open | A0-K → A0-U → A0-M → A0-R → B/C1/D as needed → F/G → H | Case insert and exact Handoff REVIEW_REQUIRED transition. |
| OP-18 Evidence attach / physical inspection | A0-K → A0-U → A0-M → A0-R → H → I | Append immutable Evidence or Evidence-to-opaque-asset relation; no byte writes. |
| OP-18 Case resolve | A0-K → A0-U → A0-M → A0-R → B/C1/D/F/G → H | Resolution append, Case close, Handoff RESOLVED; optional one Operations-sourced Custody lineage event. |
| OP-18 Legal hold / delete authorization | A0-K → A0-U → A0-M → A0-R → H → I (if asset metadata is involved) | Append retention or deletion authorization only; never claim storage bytes were changed. |
| Orders Inbox receive | Inbox-local exact event/transition serialization | Insert Received/Quarantined receipt; no Logistics domain locks. |
| Normal Orders Inbox consume | A0-I → B → C1 → C2 → D → E1 | Consumer state plus permitted revocation effects; no Operations Membership unless the actor is actually invoking a privileged Operations capability. |

This crosswalk is about acquisition and write boundaries, not an assertion that all referenced tables currently exist. OP-18 conceptual Case/Evidence/Resolution/asset records remain unfrozen.

### 3. Explicit E-phase sub-order

To remove the inconsistency identified in LOG-845, use one E sequence for every Pickup/recovery path:

1. E1: exact PickupAttempt and attempt/replay rows.
2. E2: exact Stores-owned handover/non-handover evidence needed to establish whether the package was handed over; Logistics reads it but does not write it.
3. E3: Courier reconciliation attestation and CourierReceipt rows.
4. F: ShipmentCustody genesis / Custody and Transfer lineage.

Recovery must pre-discover the complete E1/E2/E3 sets for the complete Shipment manifest before acquiring E1. It must not lock E2/E3 and later discover another E1. Any source predicate that depends on a mutable Inbox event must also lock/revalidate that exact event in A0-I; immutable event payload may be read without a row lock only when no mutable Inbox state is an authorization or state-transition precondition.

### 4. Prelocked-scope helper contract

All transaction-root services become the only lock coordinators. Internal helpers receive a typed, immutable conceptual `PrelockedScope` containing:
- transaction identity / active-transaction assertion;
- phase reached and exact phase set acquired;
- complete sorted primary-key tuples for Shipment, Mission, MissionOffer, Assignment, PickupAttempt, Store evidence, Courier evidence, Custody/Transfer, Handoff and OP-18 records as applicable;
- freshly re-read actor and (where applicable) Membership authorization snapshot;
- exact Inbox event and Fulfillment Authorization IDs for A0-I consumers.

Mandatory helper rules:
1. A helper declares its minimum required phases and exact IDs before the transaction-root acquires locks.
2. It may read/use only rows present in the supplied scope; missing IDs cause a fail-closed scope error, never an internal query that expands the lock set.
3. It must not call `select_for_update`, lock a related row through a join, or call a public transaction-root service.
4. It may append/update only its declared write set and only after all parent/FK target rows are in scope.
5. It must not acquire any phase earlier than the caller's current phase. No helper may perform a hidden B/C1/C2/D lock after E/F/G/H.
6. Querysets that intentionally lock only one model use `select_for_update(of=("self",))`; joined relations are separately discovered and locked in their own phase.
7. Every set is complete-discovered, sorted by stable PK, locked, and revalidated after locking. A changed membership/manifest set causes bounded retry or safe abort; never late-lock a newly discovered member.
8. Transaction boundaries are explicit. No network, object-storage, user callback, or cross-module service call executes while holding Logistics domain locks. **Limited exception (owner decision AR-2, LOG-938-R4):** a call to an owning domain's internal read port is permitted while holding Logistics locks only if it (1) is strictly read-only, (2) acquires no new row lock, (3) performs no write and has no side effect, (4) performs no network, object-storage or external-callback work, (5) runs on the same DB connection and within the isolation of the caller's transaction, (6) raises typed, classifiable errors, (7) fails closed when the source is unavailable, and (8) does not silently expand any lock set or scope. Its result is an observation at evaluation time only, not a lasting guarantee of Store readiness or order state; Pickup/Handover controls remain in force. The exception defines no work in Stores, Orders or Accounts. PO-1 (Store eligibility admission policy) and PO-2 (VendorOrder operational-state admission policy) are owner-approved. The exact Store-owned and Orders-owned source contracts remain external prerequisites.
9. Helpers receive already locked model instances or scope-resolved references; they do not trust stale actor/User/Membership objects supplied by the request layer.

This is a design contract, not a currently implemented Python type or API.

### 5. Cross-module and transport boundaries

- Stores remains owner of Order → VendorOrder → Store → Fulfillment Authorization → readiness/nomination → Store handover/non-handover evidence. Logistics must not mutate that evidence.
- Do not introduce a cross-module callback from Stores while holding Store locks into Logistics Shipment/Mission/Assignment locks, or vice versa. If a future single transaction truly requires both domains, a separately approved global cross-domain order and two-connection proof are mandatory; the current source audit found no direct reverse row-lock edge in the inspected pair.
- Orders Outbox lease/claim is transport-only. Do not hold an Outbox row lock while invoking Inbox consumption or Logistics domain work. Preserve consume first, acknowledge lease in a separate short transaction; no callback from Logistics back into an Outbox-held transaction.
- Inbox receive is Inbox-local. Consumer and recovery own A0-I; sibling Inbox events must be fully selected before B.

### 6. PostgreSQL FK KEY SHARE rule

Every child INSERT/UPDATE that changes an FK must list its referenced parent rows in the transaction's prelocked scope and identify the parent's global phase. PostgreSQL FK validation may acquire KEY SHARE on referenced parent tuples. That implicit lock:
- is not a deterministic set lock and does not prove that the caller acquired the complete parent set;
- does not refresh authorization or mutable business state;
- can conflict with concurrent parent UPDATE/DELETE or stronger row locks;
- can introduce a wait edge to a transaction that already holds a later-phase row.

Therefore parent rows must be explicitly acquired in the global phase order before the child write. The remaining catalog-backed task is to enumerate every concrete FK constraint, its child/parent table, nullability/deferrability, on-delete/update action, and every write path that can trigger it. This LOG-846 graph is not a substitute for that catalog proof.

### 7. Closure criteria and non-claims

LOG-846 consolidates source-derived ordering requirements; it does not fix current source defects. The known implementation blockers remain: Handoff joined/late Assignment locks; C2/D inversion in Offer acceptance; stale User authorization in Courier paths; A0-M/A0-I and complete-manifest defects in recovery; inconsistent Pickup E sub-order; and incomplete FK catalog inventory.

No production deadlock is claimed or reproduced. No two-connection test, SQL/catalog query, code, migration, API, grant or runtime change was performed. The next technical package is a concrete model/FK catalog crosswalk and adversarial lock-wait graph, followed by owner review of the resulting physical design. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-847 — Model-declared FK graph and lineage write-phase correction (2026-12-03)

**Scope:** read-only model + migration source crosswalk for custody-critical Logistics models and the Orders/Stores parents they reference. Inspected current model declarations and relevant migrations through Logistics 0015, Orders 0007, and Stores 0024. This is not a live PostgreSQL constraint-catalog query and does not prove deployed schema drift is absent.

### 1. Concrete model-declared FK inventory

| Child model | FK / OneToOne parent | on_delete | Lock phase / significance |
|---|---|---|---|
| MissionManifestRevision | Mission | PROTECT | C1 parent before revision insert |
| MissionManifestItem | ManifestRevision; Shipment | PROTECT | C1 + B parents before item insert |
| MissionOffer | Mission; ManifestRevision | PROTECT | C1 parents before C2 offer insert |
| MissionAssignment | Mission (OneToOne); ManifestRevision; MissionOffer (OneToOne) | PROTECT | C1/C2 parents before D insert |
| PickupAttempt | Shipment; MissionAssignment; Accounts User (arrived_by) | PROTECT | B/D/A0-U before E1 insert |
| CourierReceipt | PickupAttempt (OneToOne); Accounts User (received_by) | PROTECT | E1/A0-U before E3 insert |
| ShipmentCustody | Shipment (OneToOne); PickupAttempt (OneToOne); CourierReceipt (OneToOne); MissionAssignment | PROTECT | B/E1/E3/D before F0 insert |
| CourierPickupReconciliationAttestation | PickupAttempt (OneToOne); Accounts User (attested_by) | PROTECT | E1/A0-U before E3 insert |
| CourierCustodyHandoff | Shipment; ShipmentCustody; optional predecessor Transfer; source and receiving Assignments; Accounts User (initiated_by) | PROTECT | B/F0/D/A0-U before G insert |
| CourierCustodyHandoffAssertion | Handoff; Shipment; Accounts User (asserted_by) | PROTECT | G/B/A0-U before H1 insert |
| CourierCustodyTransfer | Shipment; Handoff (OneToOne); optional prior Custody (OneToOne); optional prior Transfer (OneToOne self); releasing and receiving Assignments | PROTECT | B/G/F0/D before H2 append |
| LogisticsOperationsMembership | Accounts User (OneToOne) | PROTECT | A0-U before A0-M lifecycle change |
| LogisticsOperationsRecoveryAudit | Inbox Event (OneToOne); Accounts User (actor) | PROTECT | A0-I/A0-U before J append |
| VendorOrderFulfillmentAuthorization | VendorOrder; Accounts User (authorized_by, optional revoked_by) | PROTECT | Orders-owned parent graph; A0-I locks exact Authorization for Logistics |
| VendorOrderFulfillmentOutboxEvent | Fulfillment Authorization | PROTECT | Orders transport/outbox lifecycle |
| StoreOrderReadiness | Store; Fulfillment Authorization; Accounts User (recorded_by) | PROTECT | Stores-owned evidence |
| StorePackageHandover | Store; optional Fulfillment Authorization; Accounts User (handed_over_by) | PROTECT | Stores-owned evidence; Shipment/PickupAttempt are scalar refs |
| StorePackageNonHandoverAttestation | Store; Fulfillment Authorization; Accounts User (attested_by) | PROTECT | Stores-owned evidence; Shipment/PickupAttempt are scalar refs |

OneToOne relations are FK constraints plus uniqueness constraints. Unique/idempotency and partial unique indexes create additional concurrent wait/IntegrityError paths that must be covered separately from FK KEY SHARE edges.

### 2. Deliberate scalar-reference boundaries

- Logistics Shipment has no database FK to Orders Authorization, VendorOrder, Order or Store. It stores source identity/generation as scalar values.
- OrdersFulfillmentInboxEvent has no FK to VendorOrderFulfillmentAuthorization; authorization_ref and related source identifiers are scalar event identity.
- StorePackageHandover and StorePackageNonHandoverAttestation store shipment_ref and pickup_attempt_ref as scalar strings, not Logistics FKs.
- LogisticsOperationsRecoveryAudit does have real FK relations to Inbox Event and Accounts User; Assignment/Mission/Shipment/Pickup references in the audit are scalar identifiers.
- Orders Outbox Event has a real FK to its Orders Authorization, separate from the Logistics Inbox scalar reference.

These are deliberate decoupling boundaries in the current model declarations; do not silently replace them with cross-app FKs in physical design.

### 3. Stores ↔ Orders ↔ Logistics wait-edge reconciliation

The Store package evidence writer locks Order → VendorOrder → Store → exact Fulfillment Authorization, then replay/duplicate Store evidence and readiness rows. Orders authorization writer follows Order → VendorOrder → Store → Authorization. Authorization has a VendorOrder FK and actor User FKs. Store evidence children reference Store, Authorization and actor User with PROTECT, while Shipment/PickupAttempt identifiers are scalar.

Logistics Pickup receipt locks Shipment → Mission → Assignment → PickupAttempt, then the exact StorePackageHandover row, then inserts CourierReceipt and ShipmentCustody. It does not lock Order, VendorOrder or Store, and the inspected Store writer does not lock Shipment/PickupAttempt. The Logistics query locks only the StorePackageHandover row, not its Store/Authorization parents. Recovery's A0-I Authorization lock followed by E2 evidence read/lock shares the Authorization → evidence suffix with the Store writer.

**Disposition:** no direct reverse row-lock edge between the inspected Store evidence writer and Logistics receipt/recovery was identified. This is a source-level finding, not proof against all application paths or unique-index waits. Preserve the scalar-reference boundary and prohibit cross-module callbacks while holding domain locks.

### 4. Critical correction: separate lineage-parent locks from Transfer append

LOG-846's single F label was too broad: an existing CourierCustodyTransfer is a predecessor parent, but a new Transfer row has a required FK to its Handoff. In the two-assertion completion path, Handoff must already be locked (G) and both Assertions checked/locked (H1) before Transfer append. Refined lineage subphases:

- **F0 — existing lineage parents:** ShipmentCustody genesis and predecessor Custody/Transfer rows, before Handoff.
- **G — Handoff:** exact Handoff rows locked/created.
- **H1 — assertion / Case / Resolution:** exact assertions and OP-18 Case/Evidence/Resolution/retention rows.
- **H2 — lineage append:** insert new CourierCustodyTransfer or Operations-sourced lineage event only after its Handoff/Resolution source is locked and validated. All B/D/F0/G/H1 parents must already be in scope. Updating an already-locked Handoff after assertion verification does not reacquire G.
- **I — private asset metadata.**
- **J — immutable audit/outcome append:** append RecoveryAudit and command outcome using already prelocked A0-U/A0-I/A0-R identities; no new parent lock at J.

Refined full target order: A0-K → A0-U → A0-M (privileged only) → A0-R → A0-I → B → C1 → C2 → D → E1 → E2 → E3 → F0 → G → H1 → H2 → I → J. A0-M remains before A0-I in privileged Recovery. E2 Store evidence is immutable Stores-owned fact; lock it only where current concurrency/idempotency semantics require, otherwise verify read-only under exact Authorization and rely on its unique constraints for conflict detection.

### 5. FK lock implications by insert

- Manifest revision/item, Offer and Assignment inserts reference already locked Mission, Shipment, ManifestRevision and Offer parents in their canonical phases.
- PickupAttempt, Receipt, Custody and Courier attestation inserts reference the prelocked parents listed above; actor User is always A0-U.
- Handoff insert references B/D/F0/A0-U; Assertion insert references B/G/A0-U; Transfer append references B/D/F0/G and occurs at H2.
- RecoveryAudit append references the prelocked Inbox Event and actor User; it must not discover/lock either at J.
- Store evidence inserts are Stores-owned and reference Store, Authorization and actor User. Their FK checks do not refer to Logistics Shipment/PickupAttempt because those identifiers are scalar.

### 6. Remaining verification

The inspected migration files declare the listed FK relations with PROTECT for custody-critical links. This does not establish deployed PostgreSQL constraint names, validation state, deferrability, indexes, or absence of out-of-band schema changes. A live catalog comparison remains required, including every FK, unique/partial index, deferred trigger and actual delete/update actions.

No code, SQL, live catalog query, migration, API, grants or tests changed/ran. No deadlock was reproduced. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-848 — Per-writer wait-for diagrams and source conformance (2026-12-03)

**Scope:** read-only source review of Pickup, Handoff, Mission Dispatch, Assignment closure, Orders consumer and Operations Recovery against the refined LOG-847 FK graph. No code or tests changed/run.

### 1. Final refined target graph

LOG-847 needs one more parent phase: MissionManifestRevision is an actual FK parent for MissionManifestItem, MissionOffer and MissionAssignment. It remains mutable until sealed and must be explicitly included before dependent writes.

A0-K → A0-U → A0-M (privileged Operations only) → A0-R (signed-command replay only) → A0-I (Inbox + exact Authorization) → B (Shipment) → C1 (Mission) → C1R (ManifestRevision) → C2 (all affected MissionOffers) → D (Assignment) → E1 (PickupAttempt) → E2 (Store evidence) → E3 (Courier attestation/receipt) → F0 (existing Custody/predecessor Transfer) → G (Handoff) → H1 (Assertion/Case/Resolution) → H2 (new Transfer append) → I (private asset metadata) → J (audit/outcome append).

For non-signed lifecycle capabilities, idempotency rows belong to their domain phase: PickupAttempt E1, CourierReceipt E3, Handoff G, Assertion H1, Offer C2. Do not treat these as A0-R. A0-R is reserved for signed-command ledger reservation. Preflight may read a replay hint; its row lock is acquired only in its owning phase.

### 2. Per-writer wait-for diagrams

Notation: X → Y means the transaction acquires/holds X before it can wait for Y. These are source-derived sequences, not reproduced database waits.

**Pickup receipt**
- Target: A0-U → B → C1 → C1R → D → E1 → E2 → E3 → F0.
- Current: stale actor check → B → C1 → D → E1 → E3 replay-row lock → E2 StorePackageHandover lock → E3 inserts → F0 insert.
- GAP: A0-U absent; CourierReceipt replay row is locked before E2 Store evidence, violating E2→E3. ShipmentCustody uniqueness and CourierReceipt OneToOne race paths need wait/retry proof. Store evidence is Stores-owned.

**Handoff initiation**
- Target: A0-U → B → C1 → C1R → D → F0 predecessor locks → G replay/Handoff.
- Current: B → G replay lock → F0 root Custody joined to Assignment (implicit D) → D receiving Assignment joined to ManifestRevision (implicit C1R).
- GAP: G acquired before F0/D; Assignment and ManifestRevision can be implicitly locked through joins at later phases; Mission C1 is not explicitly acquired. _current_lineage uses unscoped select_for_update with select_related(assignment); receiver query joins ManifestRevision without explicit lock scope.

**Handoff assertion and Transfer completion**
- Target: A0-U → B → C1 → C1R → D → F0 → G Handoff → H1 Assertions → H2 Transfer append.
- Current: B → G Handoff query joined to source/receiver Assignment and Custody (implicit D/F0) → H1 assertion replay/existing/insert → completion locks H1 Assertions, then D Assignments, then F0 latest Transfer, then inserts H2 Transfer.
- GAP: missing explicit C1/C1R; joined-row locking acquires D/F0 during G; D and F0 are acquired again/late after H1. Transfer append itself is correctly after Handoff and both assertions, but its parent lock set is not pre-acquired in canonical order.

**Mission Offer acceptance**
- Target: A0-U → B complete manifest Shipment set → C1 Mission → C1R ManifestRevision → C2 selected + all competing Offers → D Assignment.
- Current: B sorted → C1 Mission → C2 selected Offer → D Assignment insert and selected Offer update → C2 competing Offers lock/update.
- GAP: confirmed C2→D→C2 inversion. Pre-discover and lock every competing Offer before any Assignment write. ManifestRevision must be included in C1R before Offer/Assignment insert.

**Mission Offer issuance**
- Target: A0-U → B sorted → C1 → C1R → C2 replay/Offer insert.
- Current: B sorted → C1 → sealed ManifestRevision read/revalidation → existing Offer replay read (not locked) → Offer insert.
- PARTIAL: broad order aligns, but C1R is not explicitly locked; same-key concurrent issuance relies on uniqueness conflict handling. Revalidate complete manifest set after locks.

**Normal Orders Inbox revocation consumption**
- Target: A0-I event → exact Orders Authorization → B triggering Shipment → C1 all affected Missions → C1R if mutable/relevant → C2 all Offers for those Missions → D all affected Assignments → E1 PickupAttempts for triggering Shipment.
- Current: event locked first; Orders read port resolves/reads exact Authorization; Shipment locked; Mission/Offer/Assignment/PickupAttempt sets ordered by PK and current Mission set revalidated.
- PARTIAL: direction is aligned and affected sets are enumerated. Exact Authorization row-lock status through the Orders read port is not proven. Current consumer only changes the triggering Shipment's Mission/Offers/Assignments; it does not close sibling manifest Shipments, so single-Shipment B matches its current write set.

**Operations revocation Recovery**
- Target: A0-U → A0-M → A0-I complete Inbox candidates + exact Authorization → B complete Manifest Shipment set → C1 → C1R → C2 → D → E1 → E2 → E3 → F0 → H/J append.
- Current: candidate Inbox rows sorted/locked → triggering Shipment only → C1 Mission → D Assignment → A0-M Membership → E1 PickupAttempts → E3 Courier attestation → E2 Store evidence; nested closure helper can re-enter B/C1/D.
- GAP: A0-M after A0-I/B/C1/D; exact Authorization not locked as A0-I; B is not complete Manifest set; E3 precedes E2 in main Recovery; nested helper may reacquire earlier phases. Separate evidence-manifest helper uses E1→E2→E3, unlike main path.

**OP-18 Case / Evidence / Resolution**
- Target: A0-K → A0-U → A0-M → A0-R → relevant B/C1/C1R/D/F0/G → H1 → H2 (if transfer outcome) → I → J.
- Current source: NOT IMPLEMENTED. Case/Evidence/Resolution tables, signed verifier/key registry/replay ledger and least-privilege Runtime boundary remain conceptual/absent. Mark physical/write edges UNKNOWN, not PASS.

### 3. Joined-row lock scope findings

- Handoff _current_lineage: ShipmentCustody select_for_update plus select_related(assignment) can lock Assignment during F0; use separate D and F0 locks, or scope the root query to self after D.
- Handoff receiver Assignment query select_for_update plus select_related(manifest_revision) can lock ManifestRevision after D; acquire C1R first and scope joined locking to self.
- Handoff assertion query joins source Assignment, receiving Assignment and source Custody under default select_for_update; this implicitly acquires D/F0 at G. Split parent discovery/locking into B/C1/C1R/D/F0, then lock only Handoff at G.
- Recovery StorePackageHandover query uses select_for_update plus select_related(fulfillment_authorization) although that FK is nullable. PostgreSQL may reject FOR UPDATE across a nullable outer-join side; use explicit A0-I Authorization lock and of=("self",) for evidence row if a row lock is still required. Verify against exact deployed Django/PostgreSQL version before implementation.
- Any select_for_update with joins must explicitly declare intended lock targets; default joined-row locking is not accepted as phase control.

### 4. Current conformance matrix

| Writer | Status | Main reason |
|---|---|---|
| Mission plan create | PARTIAL | Shipment PK order exists; ManifestRevision/parent FK scope still needs C1R contract |
| Offer issue | PARTIAL | B/C1 aligns; ManifestRevision and idempotency serialization incomplete |
| Offer accept | GAP | Competing C2 Offers locked after D Assignment insert |
| Courier close request | GAP | A0-U stale actor; otherwise B/C1/D helper order |
| Operations close | GAP | A0-M authorization after domain locks |
| Pickup arrival | GAP | A0-U absent; B/C1/D/E1 otherwise aligned |
| Pickup receipt | GAP | A0-U absent; E3 replay locked before E2 Store evidence |
| Pickup attestation | GAP | A0-U absent; Inbox mutable state read without A0-I lock |
| Handoff initiate | GAP | G before F0/D; joined Assignment/ManifestRevision lock; no C1 |
| Handoff assertion | GAP | joined D/F0 at G; D/F0 acquired again after H1; no C1 |
| Inbox consumer | PARTIAL | A0-I Authorization lock unresolved; B/C1/C2/D/E mostly aligned |
| Operations Recovery | GAP | A0-M/A0-I order, complete-manifest B, E2/E3 order, nested helper |
| Stores handover writer | SOURCE-ALIGNED / SEPARATE DOMAIN | Order→VendorOrder→Store→Authorization→evidence; no reverse Shipment edge found |
| OP-18 commands | UNKNOWN / NOT IMPLEMENTED | Physical models, signer/replay and Runtime boundary absent |

No row marked PASS means a full two-connection proof exists; PARTIAL means only inspected source ordering aligns in part.

### 5. Next resolution package

1. Define C1R ManifestRevision lock and sealed-manifest immutability/revalidation contract.
2. Rewrite Handoff transaction-root acquisition order conceptually, eliminating joined-row locks and late D/F0.
3. Move domain idempotency replay locks to E1/E3/G/H1/C2 as appropriate; keep signed command replay reservation at A0-R.
4. Normalize Recovery to A0-U→A0-M→A0-I→complete B→C1/C1R/C2/D→E1/E2/E3→F0 and pass one PrelockedScope to closure/evidence helpers.
5. Resolve whether normal Inbox consumer must lock Authorization, and whether Courier attestation must lock exact revocation Inbox event as A0-I.
6. Produce adversarial two-connection test specifications, but do not implement/run without explicit authorization.

No code, SQL, catalog query, migration, API, grants or tests changed/run. No deadlock is claimed or reproduced. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-849 — ManifestRevision concurrency and database-trigger lock audit (2026-12-03)

**Scope:** read-only review of Mission creation/manifest models and migrations, plus PostgreSQL custody triggers in Logistics migration 0015. No code, SQL, migration or tests changed/run.

### 1. C1R contract refined

MissionManifestRevision is the mutable-until-sealed parent for ManifestItems, Offers and Assignments. Required application acquisition:
- B: lock every requested Shipment in ascending PK order.
- C1: lock/create Mission.
- C1R: lock/create exact ManifestRevision; re-read mission_id, revision, is_sealed, snapshot/hash.
- ManifestItem writes only while revision is unsealed, after B+C1R parents are locked.
- On consumers, lock the exact Mission and ManifestRevision at C1/C1R, then re-read sealed state and compare the complete ManifestItem membership against the B set before C2/D.
- Once sealed, membership and snapshot are immutable. No writer may add an item or change the revision after seal.

**Current source gap:** create_mission_with_manifest locks Shipment with filter(reference__in=refs) but no order_by("pk"); it reconstructs input order only after DB locks have been acquired. This is the LOG-844 deterministic-B gap, not a pass. It creates Mission → ManifestRevision → ManifestItems → seals revision, which is the correct parent-before-child write sequence after B. Offer issue/accept currently read the ManifestRevision without a dedicated C1R row lock. MissionManifestItem.save checks is_sealed in Python but there is no corresponding PostgreSQL manifest trigger in the inspected migration set; direct SQL protection therefore depends on future Runtime privilege restrictions or a DB guard.

### 2. PostgreSQL custody trigger lock edges (migration 0015)

The PostgreSQL migration defines three BEFORE triggers:
- Handoff INSERT: explicitly SELECT FOR UPDATE on Shipment (B), then validates source Custody, predecessor Transfer and source/receiver Assignment identity.
- Assertion INSERT: locks Shipment (B), then exact Handoff (G), then validates assertion kind/principal.
- Transfer INSERT: locks Shipment (B), then exact Handoff (G), then validates assignment identities, both assertions and predecessor lineage.
- Handoff UPDATE/DELETE branch validates immutable identity and allowed status/completion transitions, but does not explicitly lock Shipment B in that branch. The application service currently locks Shipment before changing Handoff; direct SQL update would not follow the full B→G contract.

The trigger lock prefix B→G is consistent with the intended aggregate root for INSERTs and provides useful protection for direct DML, but it does not acquire A0-U, C1/C1R, D or F0 as explicit row locks and does not authenticate the database client. Its SELECTs of Assignment/Custody/Transfer are validation reads, not row locks. The trigger does not replace the application PrelockedScope contract.

Because the trigger's B/G locks are reentrant in the same transaction, an application writer that already holds B and G can safely execute the INSERT trigger without acquiring a new earlier phase. Direct SQL Handoff UPDATE remains a distinct lock-prefix gap. Least-privilege Runtime denial is still not implemented.

### 3. Updated source conformance corrections

- Mission planning B is NOT deterministic today; no explicit Shipment order_by exists.
- Mission creation's child-write sequence Mission→ManifestRevision→ManifestItems→seal is structurally parent-first, but C1R must be an explicit concurrency phase and manifest immutability is not DB-enforced by the inspected migrations.
- Offer issue/accept must lock C1R before Offer/Assignment writes.
- PostgreSQL Handoff/Assertion/Transfer INSERT triggers enforce B→G; Handoff UPDATE trigger path does not explicitly lock B.
- Handoff application services still violate the broader B→C1→C1R→D→F0→G order through joined locks and late locks, even though DB triggers re-lock B/G for INSERT.

### 4. Required next design decisions (no owner choice implied)

1. Choose physical enforcement for sealed manifest immutability: PostgreSQL trigger/constraints versus strict Runtime table/column DML denial with trusted service boundary. The architecture cannot claim DB-enforced immutability until one is designed and qualified.
2. Require every Handoff UPDATE path, including direct DML guard, to serialize through Shipment B before Handoff G.
3. Make C1R a first-class prelocked scope component; no join may implicitly lock it after D.
4. Fix Mission creation B ordering and prove manifest membership cannot change after seal.
5. Include trigger-issued B/G locks in future two-connection wait-for tests, including application-vs-trigger and direct-DML cases.

No production deadlock was reproduced. No SQL/catalog query, code, migration, API, grants or tests changed/run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.

## LOG-850 — Transaction-root acquisition and immutable prelocked-scope contract (2026-12-03)

**Status: design proposal derived from LOG-844..849; no owner policy decision and no implementation authorization.**

### 1. Sole lock-coordinator rule

Each public state-changing operation has exactly one transaction-root coordinator. It owns one outer atomic transaction and is the only layer allowed to:
- perform non-locking preflight discovery;
- calculate the complete lock ID set for every needed phase;
- acquire phase locks in the global order;
- re-read/revalidate state after each phase;
- construct and pass the immutable PrelockedScope;
- commit the complete write set and append audit/outcome.

Internal domain helpers are not transaction roots. They do not open independent transactions, call public service entrypoints, execute select_for_update, expand the scope, or call another helper that might acquire locks.

### 2. Preflight and acquisition algorithm

1. **Non-locking discovery:** resolve actor/target User IDs, exact Shipment(s), complete sealed Manifest member IDs, Mission IDs, ManifestRevision IDs, affected Offer IDs (if any), Assignment IDs, exact Inbox event candidates/Authorization (if relevant), PickupAttempt/evidence IDs, Custody/predecessor Transfer IDs, Handoff/Assertion/Case IDs. Discovery is only a hint; no authorization or mutable state is trusted yet.
2. **A0-K/A0-U/A0-M/A0-R/A0-I:** lock and re-read in order. For Operations Recovery, lock all actor/target Users, then Membership rows, then complete Inbox candidates and exact Orders Authorization. For Courier operations, A0-U only; never require Operations Membership.
3. **B:** lock complete Shipment set sorted by PK. Recovery/closure uses every member of the sealed manifest, not only the triggering Shipment. Re-read each Shipment identity and compare to preflight.
4. **C1/C1R:** lock all relevant Missions sorted by PK, then exact ManifestRevision rows sorted by PK. Re-read revision owner, seal flag, snapshot/hash and complete ManifestItem membership. If membership differs from the discovered set, abort/retry the entire outer transaction; never acquire a newly discovered Shipment late.
5. **C2/D:** where the write set touches Offers, lock selected plus all competing Offers sorted by PK, then lock existing Assignments sorted by PK. For an Assignment insert, every FK parent Mission, ManifestRevision and Offer must already be in scope.
6. **E1/E2/E3/F0/G/H1:** lock complete evidence/lineage sets in the refined order; immutable Store evidence can be read without row lock when uniqueness/immutability and exact Authorization revalidation suffice. If a Store evidence row is locked, use self-only row locking and do not lock its nullable Authorization join here.
7. **H2/I/J:** append new Transfer only after its Handoff and Assertion/Resolution source are locked/validated; then handle asset metadata; append audit/outcome using A0 parents already in scope.
8. **Commit:** no external I/O, network, object storage, event publication, or user callback while domain locks are held. Outbox acknowledgement is a separate short transaction after consumer work.

### 3. Immutable PrelockedScope shape

Conceptual fields:
- transaction token / outer-atomic assertion;
- highest acquired phase and immutable phase-presence set;
- sorted exact PK tuples per phase: Users, Memberships, Inbox Events, Authorization, Shipments, Missions, ManifestRevisions, Offers, Assignments, PickupAttempts, Store evidence, Courier evidence, Custody, Transfers, Handoffs, Assertions, Cases, private assets;
- fresh actor authorization snapshot and exact Operations Membership snapshot where privileged;
- exact immutable manifest identity (Mission ID, revision ID, sealed flag, snapshot hash, sorted Shipment PK/reference/hash tuple);
- exact declared write-set capability and idempotency identity.

A helper's contract declares required phases and IDs. It may only access rows already contained in scope. A missing ID, phase, changed manifest or stale actor state fails closed. It cannot query for a missing row under FOR UPDATE or silently broaden the scope.

### 4. Query and helper discipline

- Use separate phase queries. Any joined query with FOR UPDATE must explicitly scope lock targets with of=("self",) when related rows belong to other phases.
- Prefer select_related only after locks are acquired, for read hydration; do not combine it with an unscoped lock query.
- No helper may lock a parent row by following a ForeignKey descriptor.
- Parent FK rows and unique/idempotency conflict rows are explicitly mapped to their owning phase.
- A helper may perform ordinary reads of already locked rows and append its declared child records; it cannot alter another capability's write set.
- Public transaction roots call helpers in phase order; helpers never call transaction roots.
- Deadlock/serialization retry, if later authorized, restarts the whole outer transaction from preflight; no partial helper retry inside a transaction.

### 5. Handoff coordinator target

For initiate:
- preflight exact Shipment, source Custody/predecessor Transfer, source Assignment/Mission/ManifestRevision and receiving Assignment/Mission/ManifestRevision;
- A0-U, then B, C1, C1R, D, F0;
- only then lock Handoff idempotency/replay and unresolved Handoff state at G;
- insert Handoff at G. The insert trigger's B→G locks are reentrant and already held.

For assertion:
- preflight exact Handoff, Shipment, both Assignments/Missions/ManifestRevisions, current predecessor lineage and assertion/replay identities;
- A0-U, B, C1, C1R, D, F0, G;
- lock assertion replay/existing kind at H1, validate independent actor and exact Handoff state;
- on second valid assertion, append exactly one Transfer at H2 and update the already-locked Handoff G row;
- the Transfer trigger's B→G locks are reentrant and already held.

No Handoff query may lock source/receiver Assignments or Custody via select_related. No completion helper may acquire D/F0 after H1.

### 6. Recovery coordinator target

- Preflight complete candidate Inbox set, exact Fulfillment Authorization, actor/target User, full sealed Manifest, all Mission/Revision/Offer/Assignment IDs, and all E1/E2/E3/F0 evidence IDs.
- Acquire A0-U → A0-M → A0-I → B(full manifest) → C1 → C1R → C2(if changed) → D → E1 → E2 → E3 → F0.
- Only after scope is complete, call a non-locking internal recovery evaluator/writer. It must not call close_assignment_before_pickup as a public transaction root. Reuse the prelocked scope to update Assignment/Mission and append RecoveryAudit J.
- A sibling Inbox event discovered after B is a fail-closed retry/abort, not a late A0-I lock.

### 7. Enforcement recommendation and unresolved owner choice

Recommended defense in depth for sealed manifest and custody integrity:
- database constraints/triggers enforce append-only identity, seal immutability and aggregate-root lock prefixes against accidental or direct SQL mutation;
- Runtime role is denied direct DML on protected tables and may execute only trusted service/verifier pathways;
- owner/migrator/verifier roles remain separate and audited.

This is a recommendation, not an approved physical design. Exact trigger/grant split, key/replay ownership, OP-18 verifier boundary and Operations policy grants still require physical design and owner review. Handoff UPDATE should acquire Shipment B in its trigger if direct UPDATE remains possible; otherwise Runtime DML must deny direct Handoff updates and the service must be the sole permitted writer.

### 8. Status and non-claims

LOG-850 defines helper and transaction-root contracts only. It does not change source, schema, grants or CI behavior. It does not claim the current code conforms. No production deadlock or two-connection proof exists. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-851 — Handoff and Recovery transaction-root source-conformance audit (2026-12-03)

**READ-ONLY SOURCE AUDIT / CONCRETE LOCK-PHASE VIOLATIONS CONFIRMED / NO IMPLEMENTATION AUTHORIZATION.** Audited exact HEAD `bbbbefeb32e3dadfd25f75f9432e3e7d0933cd0b`: `logistics/pickup/handoff_services.py`, `logistics/pickup/lineage.py`, `logistics/integrations/recovery.py`, `logistics/missions/assignment_services.py`, `logistics/operations/services.py`, and migration `0015_courier_custody_database_guards.py`.

### 1. Handoff initiation — actual order and defects

Current source order is effectively: stale actor check → Shipment B → Handoff idempotency/replay G → Custody/current Transfer F0 (with implicit Assignment D through a joined root query) → receiving Assignment D → Handoff INSERT G. It does not explicitly lock source/receiver Mission C1 or ManifestRevision C1R.

Confirmed details:
- `_actor_ref()` trusts the supplied Accounts User object's cached `is_active`; no A0-U row lock and fresh read precede Shipment B.
- Handoff replay is row-locked at G before the current Custody/predecessor lineage at F0 and before receiver Assignment D.
- `ShipmentCustody.select_for_update().select_related("assignment")` can lock the joined Assignment at the F0 query, silently acquiring D before the intended explicit D phase.
- The receiver Assignment query joins ManifestRevision while using `select_for_update()`; it can silently acquire C1R from the D query.
- Source and receiver Mission rows are not explicitly locked at C1.
- The receiver Assignment is acquired after G/F0, not as part of the complete D set.

### 2. Handoff assertion/completion — actual order and defects

Current source order is effectively: stale actor check → Shipment B → Handoff G (joined source/receiver Assignment and source Custody) → assertion replay/existing-kind H1 → completion helper locks Assertions H1 → Assignments D → latest Transfer F0 → Transfer append H2 → Handoff update G.

Confirmed details:
- `_actor_ref()` again lacks A0-U fresh locked authorization.
- Handoff `select_for_update().select_related("source_assignment", "receiving_assignment", "source_custody")` leaks D/F0 locks into G unless lock targets are restricted.
- `_complete_if_reconciled()` acquires D and F0 after H1. This is a definite source-level phase inversion, even though no production deadlock has been reproduced.
- Mission C1 and ManifestRevision C1R are not explicitly acquired/revalidated.
- The defensive mismatch branch in `_complete_if_reconciled()` still writes `REVIEW_REQUIRED` without atomically creating a Case. Under the LOG-822/823 pairing rule, a low-level assertion helper must fail/raise without persisting this status; only the authorized Case-opening transaction root may pair Case creation with REVIEW_REQUIRED.
- The existing conflict branch that sets REVIEW_REQUIRED and then raises inside the atomic command rolls back that status write; it is not a durable Case-opening path.

### 3. Recovery — actual order and defects

Current source locks the candidate Inbox event set in deterministic PK order first, then only the triggering Shipment, Mission and Assignment; it locks Operations Membership after those domain rows, then PickupAttempt, Courier attestation E3, and Store evidence E2. It later calls the public `close_assignment_before_pickup()` transaction-root and then builds a manifest evidence snapshot that re-locks all manifest PickupAttempts and evidence.

Confirmed details:
- Recovery has no A0-U lock/fresh Accounts User read. A0-M Membership is acquired after B/C1/D, contrary to the approved LOG-843 lifecycle and LOG-850 target.
- The candidate Inbox event set is pre-discovered and locked before domain locks, which is directionally correct; however the exact Orders Fulfillment Authorization row is not explicitly locked at A0-I.
- Only the triggering Shipment is locked at B. The complete sealed Assignment manifest Shipment set is discovered/read after B/C1/D; sibling Shipment rows are not prelocked as a complete ascending-PK set.
- Mission C1 and Assignment D are locked, but exact ManifestRevision C1R is not explicitly locked/revalidated; the complete affected Offer C2 set is not established where relevant to the command's write set.
- The triggering PickupAttempt is locked at E1, then Courier attestation E3 is locked before Store handover/non-handover E2. This reverses E2→E3.
- `_build_assignment_evidence_manifest()` subsequently locks every manifest PickupAttempt at E1 after later evidence phases may already have been reached, and obtains Store/Courier evidence again. It is not a read-only serializer over an already locked scope.
- Calling public `close_assignment_before_pickup()` from Recovery nests another public transaction root and re-acquires the complete manifest Shipment B, Mission C1 and Assignment D after Recovery has already acquired later phases. The nested atomic block does not make this lock order safe.
- Recovery should retain the already-locked Inbox candidate set; any sibling event outside that fixed set must cause fail-closed retry/abort, never late A0-I expansion.

### 4. Required transaction-root sequences

**Courier Handoff initiation:** A0-U → B → C1 → C1R → D → F0 → G. Preflight must resolve the target Shipment, both Assignments/Missions/revisions, root Custody, exact current predecessor Transfer, unresolved Handoff and idempotency-key identity. Acquire complete per-phase sets in ascending PK order, then re-read actor state, sealed manifest membership, Assignment status, current holder and predecessor. Handoff replay/unresolved-state rows are acquired only at G.

**Courier Handoff assertion:** A0-U → B → C1 → C1R → D → F0 → G → H1 → H2 (only when the second valid independent assertion completes the transfer). Preflight includes the Handoff, both principals/Assignments/Missions/revisions, Custody/predecessor lineage, replay key and existing assertion kind. Handoff and Assertions are explicitly locked at G/H1; Transfer is appended at H2. The completion helper receives PrelockedScope and performs no query that locks D/F0/H1.

**Operations Recovery:** A0-U → A0-M → A0-I (complete candidate Inbox set plus exact Authorization lock, once its owning contract is confirmed) → B (all Shipments in the complete sealed manifest) → C1 → C1R → C2 where the write set touches Offers → D → E1 (all relevant PickupAttempts) → E2 (all exact Store evidence) → E3 (all Courier attestations/receipts) → F0 (existing Custody/predecessor lineage) → J (RecoveryAudit/outcomes). Revalidate every event/source identity, Authorization generation, manifest seal/membership, Membership authority, evidence pairing and current Custody after the complete locks.

### 5. Helper contract refinement

- Public Handoff/Recovery/Assignment operations remain transaction roots; exactly one outer coordinator per command.
- Replace lock-taking `_current_lineage` / `_complete_if_reconciled` behavior with pure evaluators over explicit locked rows in PrelockedScope.
- Add an internal closure evaluator/writer that accepts the Recovery PrelockedScope. It must not call the public `close_assignment_before_pickup()`, open a new transaction root, or execute `select_for_update()`.
- Evidence-manifest construction becomes a pure projection over prelocked E1/E2/E3 records; it cannot re-query and lock earlier phases.
- Every `select_for_update()` query must name the intended phase and use self-only lock scope where joins are only for loading. Explicitly lock Mission, ManifestRevision, Assignment and Custody at their designated phases.
- PostgreSQL trigger B→G INSERT prefixes remain reentrant when B and G are already held. Handoff UPDATE still lacks an explicit Shipment B lock in migration 0015; DB guard versus Runtime DML denial remains an open physical-enforcement choice.

### 6. Disposition and non-claims

LOG-851 is a source-level conformance audit and target-contract refinement only. No code, model, migration, SQL, API, grants, test or workflow file changed; no two-connection deadlock test or live PostgreSQL catalog query was run. CI #168 passed on the exact parent HEAD `bbbbefeb32e3dadfd25f75f9432e3e7d0933cd0b` (115 Logistics tests plus Django configuration and migration-consistency checks); it does not qualify LOG-851's findings or OP-18. Physical Design Freeze = **NO**; Implementation Authorization = **NO-GO**.

## LOG-852 — A0-I authorization/event serialization and Orders writer lock audit (2026-12-03)

**READ-ONLY CROSS-MODULE SOURCE AUDIT / A0-I PARTIALLY QUALIFIED / NEW ORDERS LOCK-LEAKAGE RISKS FOUND.** Audited exact parent HEAD 610f91fd521f7404f3f600d5434cfc9eb986403e: Orders fulfillment read port, Logistics Inbox consumer/Recovery/Courier attestation, Orders status writers, Store handover writers and their models.

### 1. Exact A0-I Authorization lock — normal Inbox consumer is confirmed

The Orders-owned read_fulfillment_authorization_lifecycle_for_logistics() delegates to _read_fulfillment_authorization_lifecycle(), which requires an atomic transaction, resolves the exact stable Authorization UUID, locks the Authorization row itself with select_for_update(), and validates ACTIVE/REVOKED status, generation, stable identity, snapshot schema and canonical SHA-256. It does not join-lock VendorOrder/Order/Store.

process_orders_fulfillment_inbox_event() first locks the exact Inbox event, then invokes this read port before Shipment resolution/reconciliation. Therefore the normal consumer's A0-I suborder is evidenced as **Inbox event → exact Authorization row**, followed by B. This closes LOG-848's open question for the normal consumer; it does not qualify Recovery or Courier attestation.

### 2. Recovery A0-I remains incomplete

recover_pre_pickup_revocation() locks the complete pre-discovered Inbox candidate set in ascending PK order, but does not call the Orders read port and does not lock the exact Authorization row. It validates the event against Shipment scalar source fields only after Shipment B. Target correction: after A0-U/A0-M and the complete Inbox event set, invoke the trusted Orders read port for the event's exact Authorization UUID, compare event/Shipment generation, VendorOrder, snapshot schema/hash and status, and only then acquire B. Do not re-read or lock Authorization later.

### 3. Courier reconciliation attestation lacks A0-I event serialization

record_courier_reconciliation_attestation() currently checks the actor's cached active flag before any locked User refresh; locks Shipment → Mission → Assignment → PickupAttempt; checks for a matching revoked Inbox event using a non-locking .exists(); and only afterward locks attestation replay/one-to-one rows at E3.

The event is therefore not part of the transaction's locked scope. Target correction: preflight the exact matching revocation Inbox event ID(s) using Authorization UUID, VendorOrder ref, generation, event type, status/error and Shipment reference; lock the complete candidate event set in PK order at A0-I; lock/read the exact Authorization through the Orders read port; revalidate all source facts; then proceed A0-U → A0-I → B → C1 → C1R → D → E1 → E2 (empty if no Store row is required) → E3. The exact event must remain RECONCILIATION_REQUIRED for the expected pickup-arrival reason. A missing, duplicate or changed candidate fails closed. No late Inbox lock is permitted.

### 4. Orders status writer — joined Custody lock leakage and phase inversion

In VendorOrder._has_confirmed_logistics_custody(lock=True), called by change_status("shipped"), Orders already holds Order and VendorOrder, then locks the exact ACTIVE Authorization; it locks matching Shipment rows in PK order (B); it runs ShipmentCustody.objects.select_for_update().select_related("pickup_attempt", "courier_receipt", "assignment") without of=("self",); it then locks the exact StorePackageHandover row.

The Custody query's joined lock scope can implicitly acquire Assignment D, PickupAttempt E1 and CourierReceipt E3 while at the Custody/F0 query; Store handover E2 is then acquired after those rows. This conflicts with the target D → E1 → E2 → E3 → F0 ordering. It is a concrete ORM lock-scope/order risk; exact emitted SQL and PostgreSQL relation lock modes still require qualification. Because this is a read-only eligibility proof under the already-held Authorization and Shipment aggregate locks, the preferred design candidate is to avoid locking joined evidence rows (or explicitly acquire each required row at its designated phase), and make immutable evidence reads self-only/non-locking where B + Authorization already serialize supported writers.

### 5. Orders cancellation query — potential E2/A0-I joined-lock inversion

In VendorOrder.change_status("cancelled"), after Order and VendorOrder are locked, source executes StorePackageHandover.objects.select_for_update().filter(fulfillment_authorization__vendor_order=current).exists().

The filter traverses StorePackageHandover → FulfillmentAuthorization → VendorOrder, while the lock is not scoped with of=("self",). PostgreSQL's default FOR UPDATE relation scope may therefore lock joined Authorization/VendorOrder rows together with the Store handover. This can introduce an E2→A0-I lock edge opposite to Recovery's A0-I→…→E2 path. Treat the exact joined-row lock footprint as a high-priority SQL qualification item. Candidate containment is a self-only lock or a non-locking existence read where the already-held Order/VendorOrder roots and Store writer's common Order→VendorOrder prefix provide serialization; do not change source until generated SQL and race semantics are reviewed.

### 6. Store writer boundary

The inspected Store handover and non-handover writers use an Orders/Stores-owned prefix (Order → VendorOrder → Store → exact Authorization) before appending immutable Store evidence. They do not acquire Logistics Shipment/Mission/Assignment locks in the inspected paths. No direct Store-writer → Logistics B reverse edge was found. Their Authorization/Store/User FK references and corresponding implicit KEY SHARE checks remain part of the physical catalog proof.

### 7. Refined A0-I contract and disposition

- A0-I suborder for Logistics consumers: complete Inbox event set sorted by PK, then exact Authorization row through the Orders-owned self-row read port. This is source-confirmed for the normal consumer and a target requirement for Recovery/Courier attestation.
- A0-U precedes A0-I for Courier/Operations actor commands; privileged Recovery also acquires A0-M before A0-I.
- Orders-owned commands may have an external Order → VendorOrder prefix before Authorization; this must be shown explicitly in the cross-module wait-for graph. Logistics must not acquire Order/VendorOrder locks.
- The Courier attestation's Inbox event and Authorization locks must be acquired before Shipment B, not queried after E1.
- Orders change_status joined queries must be included in the global wait-for graph; no assumption that "read-only validation" means lock-free is valid.

LOG-852 is a source/ORM audit and design recommendation only. No code, model, migration, SQL, API, grants, test or workflow file changed; no SQL capture or PostgreSQL two-connection test was run. CI #169 passed for exact parent HEAD 610f91fd521f7404f3f600d5434cfc9eb986403e (115 Logistics tests, Django configuration and migration consistency); this is not LOG-852 runtime qualification. Physical Design Freeze = **NO**; Implementation Authorization = **NO-GO**.


## LOG-853 — Cross-domain Orders/Stores/Logistics lock graph qualification (2026-12-03)

**Scope:** read-only source audit of the Orders status writers, Orders fulfillment authorization read port, Store readiness/handover/non-handover writers, Logistics Pickup receipt/reconciliation attestation, and Logistics Recovery. No generated SQL was executed and no live PostgreSQL lock catalog was queried; lock targets below are ORM/source-derived expectations, not runtime-proven SQL facts.

### External domain prefixes and observed writer sequences

| Writer | Source-observed acquisition sequence | Classification |
|---|---|---|
| Store readiness | Orders Order → Orders VendorOrder → Stores Store → Orders FulfillmentAuthorization → StoreReadiness replay/append | Explicit, ordered; membership authorization is checked after these locks through the Store permission port. |
| Store package handover | Orders Order → Orders VendorOrder → Stores Store → Orders FulfillmentAuthorization → StoreHandover replay/uniqueness → StoreReadiness → optional StoreCourierNomination → StoreHandover append | Explicit sequence. Store evidence is Store-owned; it does not lock Logistics Shipment. |
| Store non-handover attestation | Orders Order → Orders VendorOrder → Stores Store → Orders FulfillmentAuthorization → StoreNonHandover replay/uniqueness → append | Explicit sequence; no Logistics Shipment lock. |
| Logistics Courier receipt | Shipment → Mission → Assignment → PickupAttempt → StorePackageHandover → CourierReceipt append → ShipmentCustody append | Existing shared Shipment aggregate prefix is present. Authorization is checked through the handover relation but is not explicitly locked through the Orders read port in this writer. FK inserts can acquire implicit parent KEY SHARE locks. |
| Logistics Courier reconciliation attestation | Shipment → Mission → Assignment → PickupAttempt → non-locking Inbox existence check → attestation replay/uniqueness → append | GAP: Inbox authority/replay serialization is not acquired at A0-I; a post-domain-lock exists() is not a lock. |
| Orders VendorOrder.change_status(shipped) | Order → VendorOrder → Authorization → Shipment(s) → ShipmentCustody query with select_related(Assignment, PickupAttempt, CourierReceipt) and select_for_update() → StoreHandover query with select_for_update() | GAP: joined lock scope is broader than the named root model unless explicitly narrowed with of=self. Assignment/Pickup/Receipt can be locked after the intended D/E ordering; the final StoreHandover proof is acquired after those rows. Exact emitted SQL remains to be captured on PostgreSQL 18. |
| Orders VendorOrder.change_status(cancelled) | Order → VendorOrder → StoreHandover query joined through FulfillmentAuthorization/VendorOrder → Product(s) if paid → VendorOrder status update → active Authorization rows | GAP: the joined StoreHandover select_for_update() may lock Authorization and VendorOrder join rows as well as StoreHandover; Authorization is later explicitly locked again. Exact emitted SQL and FOR UPDATE target list remain unverified. |
| Orders authorization/revocation | Order → VendorOrder → Store → authorization replay/active or exact Authorization → StoreHandover check on revoke | Explicit service order; authorization is locked through Orders-owned code. This is the authoritative read/write port to reuse from Logistics rather than a non-locking ORM probe. |
| Logistics Recovery | Inbox candidate set → Shipment(trigger only) → Mission → Assignment → Operations Membership → PickupAttempt → Courier attestation → Store non-handover/Store handover → receipt/Custody writes; then nested public Assignment closure path | GAPs retained from LOG-851/852: A0-M/A0-I incomplete/late; complete manifest Shipment set not locked; E3 before E2; nested closure may expand/reacquire B/C1/D. Recovery does not currently lock the exact Orders Authorization through the Orders read port. |

### Cross-domain conclusions

1. Store evidence writers intentionally serialize through Order/VendorOrder/Store/Authorization before their Store-owned evidence rows. They do not directly lock Logistics Shipment. Treat the Order/VendorOrder/Store prefix as an external domain prefix, not as a replacement for Logistics B→J.
2. The normal Inbox consumer's event → exact Authorization read-port lock remains PASS for that path only. Recovery must use the same exact-Authorization read port after the complete pre-discovered Inbox set and before B. Courier reconciliation attestation must pre-discover and lock its exact Inbox event/replay set at A0-I; checking exists() after E1 is not equivalent.
3. Orders shipped and cancelled status methods use joined select_for_update() queries without explicit of=self in the identified proof paths. Django/PostgreSQL may lock joined rows as well as the nominal model. Do not claim exact runtime lock targets until the generated SQL is captured on PostgreSQL 18. The likely overreach is a material source-level risk because it can acquire Assignment/Pickup/Receipt/Authorization locks outside the global phase order.
4. The Store handover writer's explicit prefix is Order → VendorOrder → Store → Authorization. Existing Orders status methods begin Order → VendorOrder and then use Authorization/Store evidence. Since Order/VendorOrder serialize same-order/same-VendorOrder operations, this is not by itself proof of a cycle; cross-order shared-Store and FK/unique-index waits still require adversarial scenarios.
5. INSERTs into CourierReceipt, ShipmentCustody and Store evidence tables can create implicit FK KEY SHARE waits against referenced parent rows. Include these edges in the wait-for graph; a source-level create() is not lock-free. This audit did not verify all deployed constraints, trigger behavior, deferrability or catalog-level FK actions.
6. Recovery's helper and public closure root remain an unresolved lock-expansion boundary. A future root must own the complete manifest and all B/C/D/E evidence scopes; helpers must consume prelocked records only and must not call another public transaction root.

### LOG-853 writer matrix

| Edge | Status | Evidence / next proof |
|---|---|---|
| Store readiness/handover Order→VendorOrder→Store→Authorization | PASS (source order only) | Verify Store membership permission query and generated SQL; add Store-vs-Orders race scenario. |
| Store handover → Logistics receipt evidence | PARTIAL | Store writer creates independent evidence; Courier receipt later locks the exact handover. Need concurrent handover/revoke/receipt proof. |
| Inbox consumer event→exact Authorization | PASS (consumer only) | Existing Orders read port; preserve this path. |
| Recovery → exact Authorization | GAP | Add exact Authorization preflight + lock/read-port acquisition at A0-I before B; revalidate immutable source identity. |
| Courier attestation → Inbox event | GAP | Replace post-E1 non-locking existence probe with complete pre-discovered event set locked at A0-I. |
| Orders shipped proof joins | GAP / SQL UNKNOWN | Qualify generated SQL and explicit lock target list; avoid locking Assignment/Pickup/Receipt via joined proof reads after Authorization/B. |
| Orders cancelled proof joins | GAP / SQL UNKNOWN | Qualify joined lock scope; use a non-locking immutable read or narrow self-only lock where business serialization permits. |
| FK KEY SHARE and trigger edges | UNKNOWN (catalog) | Inventory every live FK/unique/trigger edge and validate against PostgreSQL 18 catalog and raw-SQL tests. |
| Full cross-domain wait-for graph | PARTIAL | Add Store shared-row, Orders status, Recovery, receipt and attestation races to two-connection scenarios. |

### Required PostgreSQL 18 proof scenarios (specification only; not run)

- T1 Store handover vs Orders revocation for the same Authorization: verify Order→VendorOrder→Store→Authorization serialization and that no Store evidence is committed after revocation.
- T2 Store handover vs Logistics Courier receipt: race the evidence insert and exact handover lookup; require one coherent outcome and no partial receipt/Custody.
- T3 Logistics Courier receipt vs Orders shipped: prove the proof reader cannot create a reverse edge by locking Assignment/Pickup/Receipt through joins after the Shipment phase.
- T4 Orders cancelled vs Store handover: prove cancellation and handover serialize and identify the exact rows locked by the generated SQL.
- T5 Recovery vs Inbox consumer and Courier attestation: lock all candidate Inbox events and exact Authorization in A0-I before Shipment; no late event lock or exists() authority check.
- T6 Recovery vs another Shipment in the same sealed manifest: prove the complete Shipment set is acquired in ascending PK order before Mission/Assignment/evidence.
- T7 FK parent update/delete vs CourierReceipt/ShipmentCustody/Store evidence inserts: verify implicit KEY SHARE waits, trigger-added locks and rollback behavior.
- T8 two Orders status writers across different VendorOrders sharing one Store: test whether the Order/VendorOrder/Store prefix can form a cycle under current Store evidence queries.

**No implementation authorization:** this is a source qualification package only. No code, model, migration, SQL, API, grant, test, workflow or database was changed or run. Physical Design Freeze = NO; Implementation Authorization = NO-GO. The next gate is exact PostgreSQL 18 generated-SQL/catalog capture and completion of the two-connection scenario specification, then owner review of bounded lock-target corrections.


## LOG-854 — Migration/FK/trigger crosswalk (2026-12-03)

Read-only inspection of the Accounts, Orders, Stores and Logistics migration chains. This is migration-source evidence, not a live PostgreSQL catalog export; no SQL or tests were run.

### Logistics relationships and constraints

- Shipment source VendorOrder and Store references are scalar identifiers. MissionManifestRevision has FK Mission PROTECT and unique (mission, revision). ManifestItem has FKs to revision and Shipment, with unique (revision, Shipment) and (revision, position).
- MissionOffer has FKs to Mission and ManifestRevision. MissionAssignment has OneToOne Mission and Offer plus FK ManifestRevision.
- PickupAttempt has FKs to actor User, Assignment and Shipment. CourierReceipt has OneToOne PickupAttempt and FK actor. ShipmentCustody has OneToOne Shipment, PickupAttempt and CourierReceipt plus FK Assignment.
- OperationsMembership has OneToOne User. Inbox Event has no Orders FK: Authorization references are UUID/scalar; event_id is unique and (authorization_ref, generation, lifecycle_version) is partially unique for non-QUARANTINED rows.
- RecoveryAudit has FK actor and OneToOne Inbox Event. Courier reconciliation attestation has OneToOne PickupAttempt and FK actor; it has no FK to Inbox Event.
- Handoff has FKs to actor, source/receiving Assignment, Shipment and source Custody; one open handoff per Shipment is enforced by a partial unique constraint. Assertion has FKs to actor, Handoff and Shipment, with unique (handoff, kind). Transfer has OneToOne Handoff and predecessor Custody/Transfer, FKs to assignments and Shipment, unique (shipment, sequence), positive sequence and exactly-one-predecessor checks.

### Orders and Stores relationships

- Order references User by FK. VendorOrder references Order and Store by FK. OrderItem references VendorOrder and Product by FK.
- FulfillmentAuthorization references VendorOrder, authorized_by User and optional revoked_by User; unique idempotency key, unique (vendor_order, generation), and partial unique active authorization per VendorOrder.
- Outbox Event references Authorization by FK and has unique event_id and (authorization, lifecycle_version); its authorization_ref is scalar.
- StoreMembership references Store and User; unique (store,user) and partial unique active OWNER per Store. StoreCourierNomination references Store, actor Users and optional self-supersession; unique version per Store and partial unique active nomination.
- StorePackageHandover references Store, actor and optional Authorization by FK, but Shipment/PickupAttempt references are scalar; unique (store,shipment_ref,pickup_attempt_ref) and idempotency key. Store readiness references Authorization, actor and Store, with unique authorization/revision and idempotency key. Non-handover attestation references actor, Authorization and Store by FK, while Shipment/Pickup references are scalar.
- Return receipt/inspection adds FK edges to Authorization, User, Store, VendorOrder and receipt. Include these in the graph if return workflows are in the freeze scope.

### PostgreSQL trigger inventory

Logistics migration 0015 installs three row-level BEFORE triggers:
1. Handoff guard on INSERT/UPDATE/DELETE: DELETE rejected; INSERT explicitly locks Shipment FOR UPDATE, then reads source Custody and Assignments without explicit row locks. UPDATE validates immutable identity/status; trigger body does not explicitly lock Shipment (the UPDATE target row is already locked by PostgreSQL).
2. Assertion guard on INSERT/UPDATE/DELETE: UPDATE/DELETE rejected; INSERT explicitly locks Shipment FOR UPDATE, then Handoff FOR UPDATE.
3. Transfer guard on INSERT/UPDATE/DELETE: UPDATE/DELETE rejected; INSERT explicitly locks Shipment FOR UPDATE, then Handoff FOR UPDATE; it reads Assignments, Assertions and predecessor Transfer without explicit row locks.

The three INSERT paths therefore encode Shipment → Handoff, consistent with B before G. Their FK checks and unique indexes still add implicit waits. The Handoff UPDATE path is not equivalent to its INSERT path and must be represented separately. No additional custom trigger/function definition was found in the inspected Accounts, Orders or Stores migration chains. Accounts migration 0005 adds a NOT VALID coordinate check via RunSQL, not a row trigger.

### Lock-graph implications and limits

- FK child INSERT/UPDATE checks can take implicit parent KEY SHARE locks. OneToOne is FK plus uniqueness. Unique and partial-unique index conflicts can wait without application select_for_update().
- Scalar references and JSON snapshots do not create FK locks; explicit source-owned locking/read-port validation is required.
- No explicit Deferrable declaration was found in the inspected Orders/Stores/Logistics unique constraints. Treat these as immediate unless the live catalog proves otherwise.
- Django on_delete PROTECT/CASCADE/SET_NULL is an ORM deletion policy; it is not proof of the deployed database ON DELETE action. Confirm actual pg_constraint delete/update actions, deferrability and validation flags.
- Migration source cannot prove deployed schema state, catalog drift, exact trigger definitions as installed, partial index predicates, or exact SQL/FOR UPDATE OF targets.

**Disposition:** migration-source crosswalk completed; live PostgreSQL 18 pg_constraint/pg_trigger/pg_proc/index capture and generated SQL remain open. No code, model, migration, SQL, API, grant, test, workflow or database was changed or run. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


### LOG-854 addendum — remaining Accounts/Stores migration edges

The remaining Accounts and Stores migrations were also checked. UserAddress has an FK to Accounts User. Store Vendor is OneToOne with User; Store references Vendor by FK PROTECT (the earlier direct Store.owner relationship was removed). StoreWeeklyHours has FK Store, unique (store, day_of_week) and a day-range check. StoreEditRequest has FKs to Store and submitting/reviewing Users, plus a partial unique pending request per Store. StoreCategory adds a Store M2M join table and optional primary-category FK; Store category/product references use SET_NULL where declared. These are additional parent/unique wait edges if Store profile, hours, membership or configuration writers are included in the frozen writer set. No custom triggers were found in these remaining migrations; the RunPython operations are migration-time data backfills, not runtime triggers.


## LOG-855 — PostgreSQL 18 read-only catalog capture package (2026-12-03)

**Purpose:** define the exact read-only evidence required to promote the migration-source crosswalk to a deployed-catalog crosswalk. This is a capture specification only; the queries below have not been executed.

### 1. Environment identity

```sql
SELECT current_database() AS database_name,
       current_user AS database_role,
       current_setting('server_version') AS server_version,
       current_setting('server_version_num') AS server_version_num,
       current_setting('transaction_isolation') AS transaction_isolation;
```

### 2. Constraints and FK actions

```sql
SELECT
    ns.nspname AS table_schema,
    cls.relname AS table_name,
    con.conname,
    con.contype,
    refns.nspname AS referenced_schema,
    refcls.relname AS referenced_table,
    con.convalidated,
    con.condeferrable,
    con.condeferred,
    con.confupdtype,
    con.confdeltype,
    pg_get_constraintdef(con.oid, true) AS definition
FROM pg_constraint AS con
JOIN pg_class AS cls ON cls.oid = con.conrelid
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
LEFT JOIN pg_class AS refcls ON refcls.oid = con.confrelid
LEFT JOIN pg_namespace AS refns ON refns.oid = refcls.relnamespace
WHERE ns.nspname = 'public'
  AND (split_part(cls.relname, '_', 1) IN ('accounts', 'orders', 'stores', 'logistics')
       OR (refns.nspname = 'public' AND split_part(refcls.relname, '_', 1) IN ('accounts', 'orders', 'stores', 'logistics')))
ORDER BY ns.nspname, cls.relname, con.conname;
```

### 3. Index definitions and predicates

```sql
SELECT
    ns.nspname AS table_schema,
    tbl.relname AS table_name,
    idx.relname AS index_name,
    i.indisunique,
    i.indisprimary,
    i.indisvalid,
    i.indisready,
    pg_get_expr(i.indpred, i.indrelid) AS predicate,
    pg_get_indexdef(i.indexrelid) AS index_definition
FROM pg_index AS i
JOIN pg_class AS tbl ON tbl.oid = i.indrelid
JOIN pg_namespace AS ns ON ns.oid = tbl.relnamespace
JOIN pg_class AS idx ON idx.oid = i.indexrelid
WHERE ns.nspname = 'public'
  AND split_part(tbl.relname, '_', 1) IN ('accounts', 'orders', 'stores', 'logistics')
ORDER BY ns.nspname, tbl.relname, idx.relname;
```

### 4. User-defined and internal triggers

```sql
SELECT
    ns.nspname AS table_schema,
    tbl.relname AS table_name,
    trg.tgname,
    trg.tgenabled,
    trg.tgisinternal,
    con.conname AS backing_constraint,
    pg_get_triggerdef(trg.oid, true) AS trigger_definition,
    proc.oid::regprocedure AS trigger_function,
    pg_get_functiondef(proc.oid) AS function_definition
FROM pg_trigger AS trg
JOIN pg_class AS tbl ON tbl.oid = trg.tgrelid
JOIN pg_namespace AS ns ON ns.oid = tbl.relnamespace
JOIN pg_proc AS proc ON proc.oid = trg.tgfoid
LEFT JOIN pg_constraint AS con ON con.oid = trg.tgconstraint
WHERE ns.nspname = 'public'
  AND split_part(tbl.relname, '_', 1) IN ('accounts', 'orders', 'stores', 'logistics')
  AND NOT trg.tgisinternal
ORDER BY ns.nspname, tbl.relname, trg.tgname;
```

Capture internal FK/constraint triggers separately:

```sql
SELECT
    ns.nspname AS table_schema,
    tbl.relname AS table_name,
    trg.tgname,
    trg.tgenabled,
    con.conname AS backing_constraint,
    pg_get_triggerdef(trg.oid, true) AS trigger_definition,
    proc.oid::regprocedure AS trigger_function
FROM pg_trigger AS trg
JOIN pg_class AS tbl ON tbl.oid = trg.tgrelid
JOIN pg_namespace AS ns ON ns.oid = tbl.relnamespace
JOIN pg_proc AS proc ON proc.oid = trg.tgfoid
LEFT JOIN pg_constraint AS con ON con.oid = trg.tgconstraint
WHERE ns.nspname = 'public'
  AND split_part(tbl.relname, '_', 1) IN ('accounts', 'orders', 'stores', 'logistics')
  AND trg.tgisinternal
ORDER BY ns.nspname, tbl.relname, trg.tgname;
```

### 5. Django-generated lock SQL

Capture the actual QuerySets used by Orders shipped/cancelled proof paths from their real service call sites, not reconstructed approximations. Compile each QuerySet against the PostgreSQL 18 connection inside a read-only transaction context and retain:
- full SQL including every JOIN and FOR UPDATE clause;
- parameter values/types with sensitive values redacted;
- Django model/query call site and transaction-root name;
- explicit of= target list, if any;
- nullable outer joins or select_related joins that affect lockability/targets.

SQL compilation identifies generated lock targets; it does not execute the SELECT or prove runtime wait behavior. Do not run UPDATE/INSERT/DELETE or two-connection tests in this capture stage.

### Acceptance checklist

- [ ] Server confirms PostgreSQL 18 and expected database.
- [ ] Every migration-declared FK/unique/check constraint appears in the catalog or is explained.
- [ ] FK actions, deferrability, validation state and partial predicates are captured.
- [ ] Every user-defined and internal trigger is listed; user-defined function bodies are retained.
- [ ] Generated SQL for both Orders status proof paths is captured with exact FOR UPDATE targets.
- [ ] Catalog drift or unexpected trigger/FK edges are recorded before changing the Lock Graph.

**Gate:** catalog capture NOT RUN. This is not a test run and does not authorize schema/code changes. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


### LOG-855 correction — Django schema qualification (2026-12-03)

A source-settings cross-check found that this repository configures PostgreSQL with `search_path=public` (`FreshMarket/settings.py`, `DATABASES.default.OPTIONS`). Django app labels are not PostgreSQL schema names. The original LOG-855 query predicates that treated `accounts`, `orders`, `stores` and `logistics` as schema names would therefore miss the project's ordinary Django tables. The catalog pack above is corrected to inspect `public` and select relevant tables by Django table-name prefix (`accounts_*`, `orders_*`, `stores_*`, `logistics_*`); the constraints query also includes constraints on public tables that reference one of those app tables. This is a source-configuration correction, not live-catalog evidence. Reconfirm the target database's actual schema/search_path at capture time.


### LOG-855 addendum — PostgreSQL 18 generated lock SQL observations (2026-12-03)

**Environment observed by the local read-only compilation session:** database `pinmarket_logistics_local_dev`, role `pinmarket_product_dev`, PostgreSQL `18.6`, `search_path=public`, current schema `public`, PostGIS `3.6.2`. The project's prefixed tables were absent (`PROJECT TABLES: []`); no migrations had been applied to this isolated database. The SQL below was compiled inside a `transaction.atomic()` block after `SET TRANSACTION READ ONLY`. No SELECT containing `FOR UPDATE` was executed, and no schema/data mutation occurred.

**Evidence classification:** these are Django-generated SQL shapes from reconstructed QuerySets reflecting the inspected source patterns, not execution against populated project tables and not yet a capture from each exact production call site. They identify generated JOIN and lock-scope behavior; they do not prove runtime blocking or deadlock.

#### Observed lock SQL and implications

1. **Orders roots:** generated SQL locks `orders_order` first and `orders_vendororder` second, consistent with the inspected `Order → VendorOrder` transaction-root sequence.
2. **CANCELLED handover existence query:** generated SQL joins `stores_storepackagehandover` to `orders_vendororderfulfillmentauthorization` and ends in an unqualified `FOR UPDATE`. PostgreSQL's default lock target for this joined locking SELECT includes lockable rows from both joined relations (subject to PostgreSQL's row-locking rules); it is not a Handover-only lock. This creates a concrete potential lock-order interaction with paths that acquire Authorization before Handover. It is a risk edge, not a proven deadlock.
3. **CANCELLED active Authorizations:** the subsequent active-Authorization QuerySet separately emits `FOR UPDATE`, ordered by VendorOrder then descending generation. The joined Handover query therefore occurs before this explicit active-authorization iteration in the inspected cancellation flow.
4. **SHIPPED Authorization and Shipment:** generated SQL locks the active Authorization row, then the ordered Shipment set using `FOR UPDATE`.
5. **SHIPPED Custody query:** generated SQL joins `ShipmentCustody` to `PickupAttempt`, `CourierReceipt`, and `MissionAssignment`, then emits unqualified `FOR UPDATE`. The lock scope is not limited to Custody; lockable rows from the joined relations are also candidates. This exposes an implicit Custody/Assignment/Pickup/Receipt lock footprint that must be included in the wait-for graph.
6. **SHIPPED exact Handover proof:** generated SQL has no JOIN and locks only the Handover relation.

**Current assessment:** the two principal newly confirmed SQL-shape risks are (a) CANCELLED's joined Handover/Authorization locking query and (b) SHIPPED's joined Custody/PickupAttempt/CourierReceipt/Assignment locking query. Neither is classified as a confirmed defect or deadlock. The source call sites must still be captured exactly, and Recovery/Reconciliation must be compared against these footprints before proposing a lock-scope/order change.

**Next:** compile the exact QuerySets at their real source call sites where feasible; then capture Recovery and Courier reconciliation lock SQL, especially Authorization A0-I, manifest/assignment locks, and attestation/revocation ordering. Only after that update the unified wait-for graph and the T1–T8 two-connection PostgreSQL 18 test specifications. No migrations, DML, concurrency tests, grants, application code or schema changes are authorized by this addendum. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


---

## LOG-855 addendum — Recovery/Courier lock-order reconciliation (2026-12-03)

### Evidence scope and correction

The local PostgreSQL 18 read-only SQL compilation completed for the Consumer, Recovery, and Courier query shapes. The database is `pinmarket_logistics_local_dev`; project tables are still absent. These results establish generated SQL shape only, not runtime lock waits or an observed deadlock.

Source was cross-checked against `logistics/integrations/consumer.py`, `logistics/integrations/recovery.py`, `logistics/pickup/services.py`, and `logistics/missions/assignment_services.py`.

Important correction to the synthetic SQL pack: its `RECOVERY: Store Handover with Authorization JOIN` query deliberately added `select_related("fulfillment_authorization")`, but the actual Recovery source does **not** call `select_related` on that Handover queryset. Therefore that JOIN/expanded lock target is not evidence for the actual Recovery path. The actual Handover query is a direct StorePackageHandover `select_for_update()`; subsequent access to `fulfillment_authorization` is a separate lazy read, not a joined row lock. Do not carry the synthetic JOIN finding forward as an actual Recovery lock.

### Confirmed source/SQL lock shapes

- Normal revocation Consumer: Inbox event row -> exact Shipment -> Missions ordered by PK -> MissionOffers ordered by PK -> MissionAssignments ordered by PK -> PickupAttempts ordered by PK. The MissionAssignment SQL filters through ManifestRevision, producing a JOIN; PostgreSQL's unqualified `FOR UPDATE` can lock both the selected Assignment rows and lockable joined ManifestRevision rows.
- Courier pickup/reconciliation: target Shipment row(s) ordered by PK -> Mission -> Assignment -> PickupAttempt. Idempotency replay rows (PickupAttempt, CourierReceipt, or CourierPickupReconciliationAttestation) are then locked by their respective queries.
- Recovery preflight uses non-locking hints. Its actual locking path is Inbox candidate set ordered by PK -> only the triggering Shipment -> Mission -> Assignment -> Operations membership -> target PickupAttempt(s). Store non-handover, Store Handover, and Courier attestation evidence are then selected with direct row locks. The evidence-manifest builder later selects all Assignment PickupAttempts with `select_related("shipment")`, ordered by Shipment ID and attempt PK; that generated query has an unqualified `FOR UPDATE` over PickupAttempt joined to Shipment.
- `close_assignment_before_pickup` calls `_lock_assignment_scope`, whose documented and implemented order is complete manifest Shipment set ordered by PK -> Mission -> Assignment. It is invoked from Recovery after Recovery has already locked Mission and Assignment in its earlier path.

### High-priority lock-order risk

Recovery does not acquire the complete Assignment manifest Shipment set before taking Mission/Assignment locks. In branches that call `close_assignment_before_pickup`, the helper subsequently attempts to acquire all manifest Shipment locks while Recovery already holds Mission and Assignment. The evidence-manifest builder also locks PickupAttempts joined to Shipment for the complete manifest after the earlier Recovery locks.

This creates a credible lock-order inversion against Courier/Assignment operations that acquire Shipment(s) first and then wait for Mission/Assignment. Example cycle: Recovery holds Mission (and Assignment) and waits for a sibling manifest Shipment; a Courier transaction holds that Shipment and waits for the same Mission. This is a **source-derived deadlock risk**, not a deadlock observed on the empty local database.

### Required remediation direction (not yet implemented)

Before implementation authorization, Recovery must acquire the complete sealed-manifest Shipment set in ascending PK order **before** Mission and Assignment, consistently across every Recovery outcome branch, including the bilateral handover/custody branch. Reuse or extract the shared assignment-scope lock protocol so that later calls to `close_assignment_before_pickup` and evidence-manifest collection do not introduce a reverse lock acquisition. Preserve the required Inbox candidate-set lock before the Shipment aggregate. Recompile the exact source QuerySets after any change and only then design a controlled populated-PostgreSQL concurrency test.

Courier reconciliation's revocation Inbox existence check and Receipt/Custody existence checks are non-locking reads. This alone does not establish a defect or deadlock; they must be evaluated as read guards under the existing Shipment aggregate lock and tested against event/recovery interleavings.

### Gate

- Recovery/Courier lock-order audit: **OPEN — high-priority remediation required**.
- Physical Design Freeze: **NO**.
- Implementation Authorization: **NO-GO**.
- No application code, migrations, schema, or data were changed by this evidence pass.


---

## LOG-855 — Shared Assignment lock-scope remediation design (2026-12-03)

### Objective

Remove Recovery's reverse lock acquisition without weakening the Inbox-first revocation protocol or changing domain outcomes. This is a design checkpoint only; implementation remains unauthorized while Physical Design Freeze is NO-GO.

### Canonical aggregate lock protocol

1. Acquire the complete relevant Orders Inbox event set first, in ascending Inbox PK order, when the operation participates in Inbox recovery/revocation.
2. Resolve the immutable sealed ManifestRevision identity using a non-locking hint.
3. Acquire every Shipment row in that sealed manifest, in ascending Shipment PK order. Validate that the locked PK set exactly equals the manifest Shipment PK set.
4. Acquire Mission.
5. Acquire MissionAssignment and revalidate its Mission and ManifestRevision identities, sealed state, and manifest membership.
6. Acquire Operations Membership only after the Assignment scope when the caller requires Operations authorization.
7. Acquire PickupAttempt rows in deterministic (shipment_id, pk) order.
8. Acquire Store and Courier evidence rows in a deterministic per-attempt order; do not add a joined lock target accidentally. Keep Orders authorization lifecycle access behind its existing Orders read port.

Non-locking preflight reads may discover IDs and candidate event IDs, but all identity, status, sealed-manifest and membership predicates must be revalidated after the corresponding locks are acquired.

### Shared helper/API design

Extract aggregate lock acquisition from `_lock_assignment_scope` into one shared internal primitive in `logistics/missions/assignment_services.py`, parameterized by immutable Assignment identity/hint and returning a lock-scope value containing locked Shipment objects/IDs, Mission, Assignment, and ManifestRevision identity.

- Existing `_lock_assignment_scope(assignment_reference=...)` becomes a thin adapter over this primitive, preserving current callers and return contract where feasible.
- Recovery calls the same primitive only after `_lock_recovery_inbox_set` has locked the complete candidate Inbox set.
- Recovery passes the Assignment identity discovered during preflight, then verifies that the triggering Shipment is in the returned locked manifest and that the Assignment still has an eligible status.
- Recovery must not separately lock the triggering Shipment, Mission, or Assignment before the shared primitive.
- Recovery then locks Operations Membership and PickupAttempt/evidence rows.
- `close_assignment_before_pickup` must support an internal already-locked-scope path (or a private locked-scope worker) so Recovery does not reacquire the same aggregate lock set after taking Membership/evidence locks. The public transactional entry point continues to acquire the canonical scope itself.
- The bilateral handover/custody branch must use the same full-manifest scope even though it does not call `close_assignment_before_pickup`.

### Recovery evidence query correction

After the complete Shipment set is locked, the evidence builder may lock PickupAttempt rows ordered by `(shipment_id, pk)`. Its `select_related("shipment")` generates an unqualified `FOR UPDATE` over PickupAttempt and Shipment; those Shipment locks are already held in canonical order. Preserve this invariant or change the query to an explicit lock target (for example, `of=("self",)`) if supported and verified by configured PostgreSQL/Django versions.

Actual Recovery Store Handover selection does not use `select_related("fulfillment_authorization")`; retain that direct lock shape. Do not add authorization joins to the Handover lock query.

### Required tests before authorization

- Recovery locks every Shipment in the sealed manifest, not only the triggering Shipment.
- Manifest changed/unsealed, missing Shipment, changed Assignment/Mission identity, and triggering Shipment absent from manifest all fail closed.
- Pre-pickup close, bilateral non-handover close, and bilateral handover/custody all acquire the same canonical Shipment-first aggregate scope.
- Public `close_assignment_before_pickup` retains existing behavior; Recovery's internal locked-scope worker does not perform a later reverse lock acquisition.
- SQL-shape tests verify deterministic Shipment PK ordering and explicit lock targets for joined querysets.
- Populated PostgreSQL concurrency test: Recovery versus Courier operation on a sibling Shipment in the same manifest; assert completion without deadlock and verify invariants. Empty-database compilation is not sufficient.

### Non-goals

No change to Orders ownership of fulfillment authorization, evidence semantics, event eligibility/status policy, or physical evidence requirements. No schema or migration change is expected.

### Status

Design recorded; code not changed. Recovery/Courier lock-order audit remains OPEN until implementation, targeted tests, and populated PostgreSQL concurrency evidence pass. Physical Design Freeze NO; Implementation Authorization NO-GO.


---

## LOG-855 — Implementation package and source-baseline correction (2026-12-03)

The detailed implementation package and acceptance matrix are maintained in root file `LOG-855_IMPLEMENTATION_PACKAGE.md`.

Source reinspection corrected two earlier assumptions:
- Courier `_lock_assignment` currently locks only target Shipment IDs, unlike Assignment closure's full-manifest lock scope. Courier arrival, receipt and reconciliation must adopt the shared full-manifest scope.
- Recovery's actual Store Handover queryset DOES use `select_related("fulfillment_authorization")` with `select_for_update()`; its unqualified joined lock may include Orders Authorization. The prior note describing this as synthetic was incorrect. Implementation must make the lock target explicit (base Handover only) or remove the join and use an Orders-owned read path. Recovery's PickupAttempt/Shipment joined lock also needs an explicit base-table lock target or join removal.

The package specifies shared lock-scope extraction, an already-locked closure worker, Recovery and Courier adoption, branch/revalidation/SQL-shape tests, and populated PostgreSQL concurrency proof. No application code or schema has changed in this package commit. Physical Design Freeze NO; Implementation Authorization NO-GO.


---

## LOG-855 — Shared Recovery / Assignment / Courier manifest lock protocol: IMPLEMENTED AND CI-QUALIFIED (2026-12-03)

**Implementation merged to `main`:** PR #2, squash commit `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09`. Source implementation head qualified by CI: `6e9e2c28c8cf5ff0cb2a1b17406bd20716a7aaf8`.

### Binding technical outcome

- One canonical full-sealed-manifest lock primitive now locks every Shipment in ascending PK order before Mission and MissionAssignment, then revalidates the sealed-manifest identity and exact Shipment set.
- Recovery obtains its complete Inbox candidate set first, then the full manifest Shipment set, Mission, Assignment, Operations Membership, and finally PickupAttempt / physical evidence rows. This order applies across Recovery outcome branches; it does not defer aggregate locking until the closure branch.
- Assignment closure retains its public API and exposes a private already-locked-scope worker so Recovery does not reacquire aggregate locks after Membership/evidence locks.
- Courier arrival, receipt and reconciliation use the same full-manifest lock scope even when the requested operation targets only one Shipment.
- Joined evidence queries constrain `FOR UPDATE` to the base evidence row where required (`of=("self",)`), avoiding accidental locks on nullable/joined Orders or related rows.
- Orders continues to own fulfillment authorization and commercial status. No schema change or Migration was introduced.

### Verification evidence

- Targeted PostgreSQL 18 lock-order workflow: PASS, 38/38 tests (run `47088494248`).
- Required repository Full Suite DM-093: PASS (run `47088494281`).
- Django system check: PASS.
- Migration consistency: PASS; no migration required.
- Populated PostgreSQL Recovery-vs-Courier sibling-Shipment concurrency proof: PASS.
- GEO job was skipped by workflow conditions; this is not reported as a GEO test pass.
- PR #2 merged; `main` verified at `4ba8e6d70ddf82ed2da8d62cb561ec23f0f4ca09`.

### Scope boundary

LOG-855 closes the Recovery/Assignment/Courier shared manifest lock remediation and its CI gate. It does **not** close the broader Recovery/Courier attestation A0-I, exact Orders joined-lock SQL, live PostgreSQL catalog capture, consolidated per-writer wait-for graph, OP-18, or other architecture gates. **Physical Design Freeze remains NO; Implementation Authorization for unrelated/gated work remains NO-GO.** Continue from the current LOG-856 evidence sequence; do not repeat the LOG-855 source audit or implementation.


---

## LOG-856 — Orders shipped/cancelled source-call-site cross-check (2026-12-03)

**Evidence type: source-level only; generated PostgreSQL SQL and deployed catalog remain NOT RUN.** The exact call sites were inspected on canonical main:

- orders/models.py (blob 58840318fda5472d638c102ce50610a3aba0322b), VendorOrder.change_status():
  - Common transaction roots: Order.select_for_update() then VendorOrder.select_for_update().
  - CANCELLED path: StorePackageHandover.objects.select_for_update().filter(fulfillment_authorization__vendor_order=current).exists(). The relation traversal introduces a JOIN to FulfillmentAuthorization while the locking clause is unqualified; source-level lock scope is therefore not safely described as Handover-only.
  - SHIPPED path: locks the active FulfillmentAuthorization, then calls _has_confirmed_logistics_custody(..., lock=True).
- The same file's _has_confirmed_logistics_custody() locks the matching Shipment queryset ordered by PK, then locks a ShipmentCustody queryset with select_related("pickup_attempt", "courier_receipt", "assignment") and unqualified select_for_update(). This is a joined lock query, not demonstrably Custody-only. The subsequent Handover queryset is separately locked.
- orders/services.py (blob d149e6de8becb0ce720b5b245e33054e6f3b3443) confirms the authorization issue/revoke roots also follow Order -> VendorOrder -> Store -> Authorization; revocation then locks Handover. This writer must be represented in the per-writer graph.

**What this closes:** identification of the actual Orders status QuerySet call sites and their source-level JOIN/locking structure. **What remains open:** compile these exact QuerySets on the intended PostgreSQL 18 connection, record emitted SQL and exact FOR UPDATE OF targets, capture the live catalog (constraints/actions/deferrability/validation/indexes/triggers/functions), then reconcile the full writer graph and T1–T8. Do not change Orders lock targets based only on source inspection; preserve Orders ownership and wait for the required physical evidence/authorization.


---

## LOG-856 — Live catalog, Orders SQL and merged lock-scope correction (2026-12-03)

**Supersedes the evidence boundary in the earlier LOG-856 source-only checkpoint.** The isolated local PostgreSQL 18.6/PostGIS 3.6.2 development database `pinmarket_logistics_local_dev` was migrated successfully. All installed migrations are applied; migration check, `makemigrations --check --dry-run`, and Django system check pass. The live `public` catalog contains 16 Logistics tables; all inspected Logistics indexes are valid/ready; all inspected Logistics constraints are validated; Logistics FKs are DEFERRABLE INITIALLY DEFERRED; and three custody guard triggers are present. Trigger behavior has not yet been independently qualified. Three unvalidated constraints remain in Accounts, Stores and Catalog, not Logistics.

Actual Orders call-site SQL and query plans were compiled/inspected. PR #3, merged as `a06db640aafdefed5098d81ff8c3cb77e8a6dc02`, fixes the two joined lock-scope leaks: CANCELLED handover probe now locks only `stores_storepackagehandover` and uses `.first()` to preserve `FOR UPDATE OF`; SHIPPED custody proof locks only `logistics_shipmentcustody`. Captured regression tests assert both targets. Full Suite run `47110835411` passed on tested PR head `0e2888ac84c38e909139ba6c9f66ab50c7a282c3` (1,031 tests); GEO was skipped. Workflow-policy validation `47132483380` passed on `c9e7a4e046eb9033433d96555743e09c63e9911f`; it is not a second Full Suite.

**Still open:** consolidated per-writer wait-for graph; Recovery and Courier reconciliation A0-I serialization; adversarial two-connection matrix; trigger behavior tests; three external unvalidated constraints; OP-18 implementation qualification. Physical Design Freeze = NO. See `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md` for the full evidence boundary and next bounded task.


## LOG-857 — Current cross-domain lock-graph reconciliation and CI cost policy (2026-12-03)

**READ-ONLY SOURCE AUDIT / NO TESTS RUN / NO CODE OR SCHEMA CHANGE.** This section reconciles current main source after LOG-855/LOG-856. It supersedes stale LOG-853/LOG-851 statements where those historical entries describe Recovery as locking only the triggering Shipment or calling the public closure root: current Recovery now locks the complete manifest Shipment set through the shared helper and uses the already-locked closure worker.

### Current writer graph (source-derived)

| Writer | Current acquisition order / finding |
|---|---|
| Orders payment finalization | Order → VendorOrders (PK order) → Stores (PK order) → Products (PK order). |
| Orders authorization issue/revoke | Order → VendorOrder → Store → Authorization; issue additionally reads/locks nomination and Products; revoke checks exact Store Handover. |
| Store readiness / handover / non-handover | Order → VendorOrder → Store → exact Authorization → Store-owned replay/evidence rows. Store evidence writers do not acquire Logistics Shipment/Mission locks. |
| Orders SHIPPED | Order → VendorOrder → active Authorization → matching Shipments (PK order) → ShipmentCustody self-row only → exact Store Handover. The narrow joined-row lock target is already SQL/test-qualified by PR #3. |
| Orders CANCELLED | Order → VendorOrder → Store Handover self-row probe → Products (if paid) → status write → remaining active Authorization rows. The narrow Handover target is already SQL/test-qualified by PR #3. |
| Normal Inbox consumer | Inbox event → exact Orders Authorization through the locking read port → target Shipment → Missions (PK order) → Offers (PK order) → Assignments (PK order) → PickupAttempts. This path's A0-I is source-confirmed. |
| Operations Recovery | Preflight hints → complete candidate Inbox set (PK order) → full sealed-manifest Shipments (PK order) → Mission → Assignment → Operations Membership → all manifest PickupAttempts → Courier evidence E3 → Store evidence E2 → recovery writes/audit. Current code uses the private already-locked closure helper; it no longer reacquires the public aggregate root. |
| Courier reconciliation attestation | Cached actor-active check → preflight Pickup/Assignment hints → full manifest Shipment set → Mission → Assignment → PickupAttempt → non-locking exact Inbox exists() → attestation replay/append. The Inbox event and exact Authorization are not locked at A0-I; Accounts User freshness A0-U is also absent. |
| Courier arrival / receipt | Authenticated actor check → full manifest Shipment set → Mission → Assignment → PickupAttempt → (receipt path) Store Handover → CourierReceipt/Custody. These paths use the shared full-manifest scope. Revocation checks are non-locking Inbox reads; receipt additionally relies on the Store Handover boundary that prevents a valid later Orders revocation. |
| Mission creation | Shipment set is locked using the Shipment model's default ordering (created_at, pk), not an explicit canonical order_by(pk). This is inconsistent with other multi-Shipment lock paths and should be normalized. |
| Handoff initiation | Shipment → Handoff idempotency/replay → Custody lineage query (joined Assignment under unscoped select_for_update) → Transfer → receiving Assignment → Handoff append. Mission/ManifestRevision phases are not explicitly locked; D/F0 acquisition is not aligned with the target sequence. |
| Handoff assertion/completion | Shipment → Handoff joined to source/receiver Assignments and Custody under unscoped select_for_update → assertion replay/row → completion helper locks Assignments and latest Transfer. This can acquire joined D/F0 rows at the H1 query; exact SQL lock targets remain unqualified. |

### Confirmed remaining gaps

1. **Recovery A0-U/A0-M/A0-I:** Recovery does not lock/refresh the Accounts User row (A0-U); it locks Operations Membership only after Mission/Assignment (late A0-M); and it does not call the Orders read port to lock and validate the exact Authorization after the complete Inbox set (A0-I). The normal Inbox consumer already performs Inbox → exact Authorization correctly.
2. **Courier attestation A0-U/A0-I:** the actor's is_active value is read from the supplied model instance; the exact revoked Inbox event is checked only after B/C1/D/E1 with a non-locking exists(). Pre-discover and lock the complete exact event set at A0-I, lock/read the exact Authorization through the Orders port, and revalidate source identity before Shipment locks. No late Inbox lock is acceptable.
3. **Recovery evidence phase order:** current source locks Courier attestation E3 before Store evidence E2. The target order is E1 → E2 → E3 → F0. The evidence-manifest builder also repeats select_for_update() reads over already-held PickupAttempts/evidence; convert this to a pure projection over one prelocked scope.
4. **Manifest phase:** the shared Assignment helper locks Shipment(s), Mission and Assignment and revalidates the sealed manifest, but does not explicitly lock ManifestRevision C1R. Mission/Offer/Handoff paths also need their C1R/D acquisition reconciled against the target order. Recovery does not write Offers, so C2 is not part of its current write set.
5. **Handoff joined-lock leakage:** _current_lineage() and the Handoff assertion query use joined select_for_update() without of=("self",). Qualify exact SQL before changing; then acquire Mission, ManifestRevision, Assignment and Custody/Transfer rows explicitly in their designated phases. Migration 0015's assertion/transfer triggers explicitly lock Shipment then Handoff; the Handoff INSERT trigger explicitly locks Shipment. Trigger reads of Assignment/Custody/Transfer are otherwise plain reads.
6. **Mission creation order:** add explicit order_by("pk") to its multi-Shipment select_for_update() query while preserving caller manifest position separately.
7. **Accounts/Operations freshness:** has_permission() and Courier actor helpers rely on the passed User object's is_active; Operations Membership administration locks active admin memberships in PK order and then the target Membership, but does not lock the target Accounts User. Model/admin deactivation races remain in the A0-U qualification scope.

### PostgreSQL wait edges to retain

- Logistics foreign keys were observed in the local PostgreSQL catalog as DEFERRABLE INITIALLY DEFERRED. Child inserts can therefore wait on referenced parent rows through FK KEY SHARE checks at constraint-check/commit time. Include User, Shipment, Mission, ManifestRevision, Offer, Assignment, PickupAttempt, Receipt, Custody, Handoff, Inbox and Store/Authorization parents as applicable; do not treat ORM create() as lock-free.
- Unique/partial unique indexes can create waits even where no explicit row lock is taken: Inbox logical transition, Authorization generation/active row, global idempotency keys, PickupAttempt/Receipt/Custody one-to-one identities, Store evidence identities, one open Handoff per Shipment, Handoff assertion kind, and Transfer sequence/predecessor.
- Migration 0015 triggers add explicit reentrant Shipment locks; Assertion and Transfer triggers also lock Handoff. The trigger behavior itself has not been exercised by a dedicated raw-SQL test in this stage.
- Handoff joined ORM lock targets and trigger-added waits are source-level risks until exact SQL/catalog/behavior evidence is collected. No deadlock is claimed as reproduced.

### Test evidence correction and adversarial matrix

The existing test_log855_lock_concurrency.py test named Recovery/Courier manifest concurrency runs record_courier_arrival() on a sibling Shipment; it does not exercise record_courier_reconciliation_attestation() or A0-I. test_log855_lock_sql.py currently covers only the self-only PickupAttempt and Store Handover query shapes. The earlier populated Recovery-vs-Courier-arrival proof remains valid for that scenario only.

Retain T1–T8 from LOG-853 and add:
- **T9:** Mission creation versus Dispatch/Recovery with deliberately different Shipment PK and manifest-position order.
- **T10:** Handoff initiation and second assertion versus Assignment closure/Recovery, including trigger locks and joined SQL targets.
- **T11:** Accounts User deactivation and Operations Membership demotion versus Courier commands and Recovery.
- **T12:** Store positive Handover versus Store non-handover attestation and Recovery/Assignment closure; verify contradictory cross-table evidence cannot win by timing.
- **T13:** Recovery versus a sibling Inbox event still RECEIVED/PROCESSING, proving the pre-discovered event set is complete and no sibling event escapes the fixed A0-I scope.

**No tests, SQL capture, DML or workflow execution were performed for LOG-857.** This is source-level reconciliation only. Existing PostgreSQL catalog and Orders SQL evidence are reused, not repeated. Physical Design Freeze remains **NO**; Implementation Authorization remains **NO-GO** for gated work.

### Owner CI instruction — effective immediately

No GitHub Actions workflow may run automatically on push or pull_request. CI execution requires an explicit manual dispatch approved by the project owner. Use only the smallest named test labels required for the current correction. Do not run Full Suite until the small correction batch is complete and the owner explicitly authorizes it. The central manual workflow is .github/workflows/geo-tests.yml; three redundant automatic workflows were removed. All remaining workflow files are also workflow_dispatch-only; no push or pull_request trigger remains anywhere in .github/workflows.


## Owner-approved V1 capability and ownership reconciliation — 2026-12-03

This section reconciles current V1 product boundaries with the source tree. It is an owner-decision restatement and source-conformance note, not a physical design or implementation authorization.

### Capability placement inside the single Logistics app

| Owner capability | Current code realization | Current disposition |
|---|---|---|
| Dispatch & Assignment | logistics/missions/ plus dispatch_views.py | Mission, Offer, Assignment and dispatch slices exist; source-backed Courier eligibility remains incomplete. |
| Routing & Planning | Mission planning in logistics/missions/; shared primitives in geo/ | Mission planning is internal. Turn-by-turn navigation is delegated to external map apps; no custom road-routing engine, road ETA or route optimizer is authorized. |
| Pickup & Delivery | logistics/pickup/ | PickupAttempt, CourierReceipt, ShipmentCustody and bilateral Handoff exist. Final DeliveryProof is not implemented. |
| Fleet & Courier | logistics/eligibility/ | A fail-closed eligibility port/validator exists; the provider is unconfigured. Courier profile, operational availability/capacity and vehicle qualification sources are not implemented/qualified. |
| Courier Earnings | No Logistics package/model yet | Logistics-owned capability; not implemented. It is not the independent Store/wholesaler Accounting app. |
| Returns & Exchanges | No Logistics return workflow yet; Stores has StoreReturnReceipt and StoreReturnInspection | Logistics return transport/Custody remains open. Stores retains receiving/inspection and stock disposition authority. |
| Delivery Tracking | No Logistics GPS/live-tracking package yet | GPS ingestion, freshness and mission-scoped tracking are not implemented. |
| Operations & SLA | logistics/operations/ plus integrations/recovery.py | Membership, permission checks and Orders-fulfillment recovery audit exist. A complete SLA engine is not implemented. OP-18 manual Custody reconciliation remains unimplemented/unqualified. |
| Support | No package currently exists | Owner-approved placement is inside Logistics; OP-31 workflow implementation remains deferred. Do not create a separate Support Django app. |
| Delivery pricing | No Logistics pricing package yet | Logistics owns the target fee calculation/quote; current Stores/Orders calculation is a source-conformance gap described in Implementation Status. |
| Notifications | No Logistics sender/provider | PinMarket-wide shared Notification owns delivery transport; Logistics must not duplicate it. |

The approved capability names above are logical ownership areas. Existing package names are retained where they already realize a capability; do not create duplicate packages merely to match a conceptual label. Create a new internal package only when its authorized implementation slice begins.

### Cross-domain ownership

Historical generic Carrier labels in earlier taxonomy sections are not a separate third-party carrier owner for V1. LOG-599 / §124 and LOG-784 establish the PinMarket-managed Courier operation as the V1 last-mile operator; Store-managed and third-party carrier delivery are not the V1 default. Preserve the historical generic taxonomy as context only and follow the later V1 decision.

- **Orders:** Order, VendorOrder, commercial status, Fulfillment Authorization, immutable fulfillment snapshot and Outbox.
- **Stores:** Store, Product/stock, readiness, Store Courier nomination, StorePackageHandover, non-handover evidence, return receipt and return inspection.
- **Accounts:** base User identity and login; verified-phone/OTP authority only if an actual source contract is provided.
- **Geo:** shared WGS84/PostGIS/spatial primitives and approved geographic reference facts; not recipient PII or mutable Order destination authority.
- **Logistics:** Shipment, Mission/manifest, Offer, Assignment, Pickup/Custody/Handoff, logistics recovery, operational eligibility consumption, delivery proof and internal Courier Finance.
- **PinMarket Notification:** shared channel/provider transport, delivery receipts and retries.

### Delivery price and checkout boundary

The owner-approved target is Logistics-calculated delivery pricing supplied to PinMarket Checkout for collection. The current implementation does not conform: orders/views.py imports stores.delivery.compute_delivery(), and that function uses Store delivery configuration plus Geo Haversine straight-line distance; the result is persisted in VendorOrder.delivery_fee. No Logistics pricing package/quote service currently exists. Do not silently move or duplicate this code during unrelated changes. A bounded migration must define input ownership, quote identity/version, snapshot pinning, recalculation and compatibility with existing VendorOrder records.

### Navigation boundary

The Geo routing module currently exposes a generic RoutingProvider and StraightLineProvider; its duration is null. Straight-line distance is not road distance or ETA. Logistics must hand permitted origin/destination references to an external navigation app rather than implement turn-by-turn or road-network routing. Any distance input used for delivery pricing is a separate pricing contract and must not be confused with navigation.

### Recipient privacy boundary

Before Courier acceptance, any destination preview is limited to validated city, neighborhood, street and alley when applicable. Building number, unit/apartment, floor, entrance/access instructions, recipient name/phone and exact coordinates remain withheld. If Orders does not supply a trusted structured preview snapshot, no preview is exposed; do not parse free-form addresses or reverse-geocode coordinates. Exact destination access is post-acceptance and assignment-scoped under the approved policy.

### Readiness boundary

A logical owner/package decision does not mean the capability exists. V1 is not complete or Production-ready. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work. See the current Implementation Status and Roadmap for the open source, security, privacy and concurrency gates.


### Lifecycle/source conformance matrix — 2026-12-03

This matrix records the present source lifecycle and the owner boundary. It is not permission to add a parallel state machine or to treat missing final stages as complete.

| Lifecycle | Authoritative owner | Current source lifecycle | Conformance / open boundary |
|---|---|---|---|
| Commercial VendorOrder | Orders | pending → processing → shipped → completed; cancellation is allowed only before the shipped/physical-handover boundary. | The shipped transition requires an active Fulfillment Authorization and exact Shipment Custody evidence. The shipped → completed transition currently has no recipient-bound DeliveryProof guard; this is CHANGE REQUIRED before V1 acceptance. |
| Fulfillment Authorization | Orders | Per-generation immutable snapshot; ACTIVE → REVOKED; lifecycle event is emitted through Orders Outbox. | Logistics consumes durable Inbox events. Recovery and Courier reconciliation still need the exact A0-I event/Authorization serialization in LOG-857. |
| Shipment | Logistics | Immutable source-generation obligation, idempotency identity and snapshot/hash. | Shipment has no standalone status enum in current source; do not invent one merely to mirror VendorOrder status. Physical progress is evidenced by related Mission/Assignment/Pickup/Custody/Delivery records. |
| Mission and Manifest | Logistics | Mission: PREPARED → OFFERED → ASSIGNED → CLOSED, with PREPARED/OFFERED cancellation/closure paths. Manifest revisions are immutable and may be sealed. | An ASSIGNED Mission cannot close until its Assignment is CLOSED. Manifest identity/order is immutable once sealed. |
| Offer | Logistics | ISSUED → ACCEPTED, DECLINED, EXPIRED, WITHDRAWN or DELIVERY_UNKNOWN. | Offer evidence, manifest revision, Courier principal and expiry are immutable. DELIVERY_UNKNOWN is not proof of acceptance or physical custody. |
| Assignment | Logistics | ACCEPTED → ACTIVE/CLOSING/CLOSED/RECONCILIATION_REQUIRED; ACTIVE/CLOSING can enter reconciliation; audited reconciliation may resume closure. | Closure and reconciliation must use their authorized services. Recovery/Courier A0-I and lock ordering remain open. |
| Pickup / initial Custody | Logistics + Stores | Append-only PickupAttempt arrival; immutable CourierReceipt tied to the exact Store handover; one ShipmentCustody root per Shipment. | Store readiness and handover remain Stores-owned. Courier arrival, Store handover, Courier receipt and recognized Custody are separate assertions; none may be inferred from another. |
| Courier-to-Courier Handoff | Logistics | PENDING → COMPLETED or REVIEW_REQUIRED; a Transfer requires independent authenticated RELEASE and RECEIPT and preserves predecessor lineage. | REVIEW_REQUIRED has no complete OP-18 Case/RESOLVED lifecycle or qualified Case-opening command. OP-18 remains unimplemented/unqualified. |
| Returns / Exchanges | Stores for receiving/inspection/stock; Logistics for return transport/Custody | Stores has immutable StoreReturnReceipt and StoreReturnInspection. | Logistics return authorization, pickup, reverse transport, Custody lineage and cross-domain disposition acknowledgement are not implemented. Receipt/inspection alone do not mutate stock. |
| Final delivery | Logistics for Shipment-scoped DeliveryProof; Orders for commercial completion | LOG-784 policy exists; no complete DeliveryProof model/service is present in current Logistics source. | Orders currently permits shipped → completed without matching recipient-bound proof. This remains a V1 blocker; Mission completion, Assignment closure, GPS or OTP alone cannot substitute. |
| Orders Inbox | Logistics | RECEIVED → PROCESSING → PROCESSED/RETRY/QUARANTINED/RECONCILIATION_REQUIRED with lease/token controls. | RECONCILIATION_REQUIRED must be resolved only through the authorized recovery path; exact A0-I serialization gaps remain. |
| Tracking / GPS | Logistics consumes authorized location facts; Geo owns shared spatial primitives | No Logistics GPS ingestion or live-tracking lifecycle is present. | Do not treat StraightLineProvider or map URL generation as live tracking, road routing or ETA. External navigation apps handle turn-by-turn navigation. |

**Implementation rule:** maintain one source-owned lifecycle per domain. Logistics may consume Orders/Stores assertions through explicit contracts, but must not duplicate or mutate their commercial, readiness, handover, stock or identity state. Missing capabilities remain OPEN; do not fill them with inferred states or synthetic evidence.


## Security and privacy architecture boundary — 2026-12-03

The binding policies remain LOG-733 (strict pre-acceptance destination projection), LOG-784 (Recipient authority and final DeliveryProof), LOG-843 (Accounts deactivation suspends Logistics Membership atomically and reactivation does not restore it), and the OP-18 owner-approved evidence-access/retention decisions. These policies are not implementation evidence.

Current source gaps are recorded in LOGISTICS_IMPLEMENTATION_STATUS.md: no structured preview-safe destination snapshot; no verified-phone/OTP or delegate-grant source; no DeliveryProof model/service or Orders completion guard; no atomic Accounts→Membership deactivation lifecycle/A0-M lock protocol; no OP-18 Case/Resolution/PrivateEvidenceAsset, case-scoped read authorization or per-access audit. Existing MediaAsset remains a catalog/store rights-reviewed derivative pipeline and must not be repurposed as OP-18 evidence.

Do not infer that existing active-user checks, append-only domain evidence or private filesystem storage satisfy these missing controls. Physical Design Freeze = NO; Implementation Authorization = NO-GO for gated work.


---

## LOG-858 — WP-01A reconciliation of the lock graph and evidence contracts (2026-12-05)

**Documentation only.** Source baseline `53ee352320f37653d9c60be1615a21e6f59d5a7a`. This section corrects and extends the LOG-857 summary above; it does not replace the LOG-855/LOG-856 records and does not reproduce the full WP-01 report. Evidence labels are not interchangeable: **SRC** source inspection; **DOC** recorded documentation; **INF** inference from source or database semantics; **RUN** executed runtime evidence; **OPEN** unresolved; **HYPOTHESIS** unvalidated concurrency claim. SRC is not generated SQL, catalog evidence, runtime proof or a reproduced deadlock. No new RUN evidence exists for anything below.

### Corrections to the LOG-857 summary (SRC)

- **Writer table coverage:** the LOG-857 table is not exhaustive. It omits Offer issuance/acceptance, Assignment closure, Inbox receipt, the Outbox claim/dispatcher writers, Stores configuration writers and multi-order checkout cancellation.
- **Inbox consumer:** "Inbox event → exact Orders Authorization → Shipment → Mission → Offer → Assignment → PickupAttempt" describes the **revocation** path. The activation path is Inbox event → exact Authorization → Shipment **INSERT**, with no Shipment `FOR UPDATE`.
- **Shipment-first scope:** Shipment-first applies to Assignment closure, Pickup (arrival/receipt/attestation), Handoff and Offer issuance/acceptance. It is not global: the consumer takes Inbox → Authorization before Shipment, and Recovery takes the complete Inbox set (PK order) before the Shipment-first aggregate.
- **Outbox/dispatcher:** the Outbox claim is its own transaction (Outbox rows, skip-locked). The dispatch transaction reads the Outbox row without locking, performs Inbox receipt and processing, and locks the Outbox row **last** to mark it published.
- **Canonical order:** only a partial order is derivable: Order → VendorOrder → Store → Authorization; Store → Product (PK); Inbox → Authorization → Shipment; Shipment (PK) → Mission → Offer → Assignment → PickupAttempt; Shipment → Handoff; Outbox last on dispatch. The relative position of User, Membership, Product versus Authorization, E2/E3 and ManifestRevision in one global order is OPEN.

### Writer inventory additions

"Caller found" means a non-test caller exists in source. It is neither runtime execution evidence nor proof of production reachability.

| Writer | Source write path (SRC) | Non-test caller found (SRC) |
|---|---|---|
| Cart synchronization (`cart.Cart._persist`) | Atomic: get/create DB cart, delete its items, `bulk_create` CartItems in session-cart order; CartItem has a Product FK | Cart add/update/remove views; payment views removing cart lines |
| Cart merge on login/registration (`merge_carts_on_login`) | Merges session and DB cart | Accounts login/registration views |
| Accounts user creation and login | Registration, user-creation helper, `make_superuser` command, Django `last_login` update | HTTP and management command |
| Standard Django Admin writes | User and Membership administration; Product (including its Store field), Store and Category changes; superuser deletes | Admin |

Writers with **no non-test caller found** at this baseline: Store Handover, Store Non-handover, Store return receipt, Store return inspection, Mission creation with manifest, Assignment closure, Courier arrival, Courier receipt, Courier reconciliation attestation, Handoff initiation, Handoff assertion/completion and Operations Recovery. Their source writer exists; reachability is not claimed.

### Concurrency hypotheses (all HYPOTHESIS; none reproduced)

| ID | Claim under test | Boundary of the claim |
|---|---|---|
| P1 | Store return inspection's `select_for_update().select_related(...)` without `of=` may lock Store/VendorOrder without the Order prefix and invert against Order → VendorOrder → Store writers | Source path exists; no non-test caller found; generated SQL not captured |
| P2 | Checkout deferred FK checks, in session-cart Store order, against multi-Store payment finalization | Only **Store↔Store** remains against `finalize_payment`; the earlier Product↔Store / Product↔Product variants against payment are withdrawn. Depends on deferred-check ordering inside one commit (INF) and one multi-row lock statement; Orders/Stores FK deferrability is INF |
| P2b | Paid multi-order cancellation restock (locks Products without a Store lock) versus checkout inserting references to the same Products in another order | Product↔Product; runtime behavior unvalidated |
| P3 | Mission creation locks Shipments in model default order (`created_at`, `pk`) rather than PK order | No non-test caller found |
| P4 | Multi-order checkout cancellation does not revalidate paid state under lock, and accumulates Product locks across orders without a global order | Source revalidation gap; the resulting interleaving is unvalidated |
| P5 | Cart synchronization FK locks on Products, acquired in cart order, versus writers locking Products `FOR UPDATE` in PK order | Source fact: delete and bulk-create in cart order; CartItem has a Product FK. Lock interaction unvalidated |

`FOR UPDATE` conflicting with FK `FOR KEY SHARE` follows PostgreSQL documented lock semantics; whether any listed schedule occurs here needs the exact relevant runtime evidence.

### LOG-848 omissions made explicit (OPEN)

- **Courier receipt replay E3/E2:** the receipt replay path locks Courier-side evidence (E3) before the exact Store Handover (E2).
- **Offer acceptance:** acquisition runs C2 (Offer) → D (Assignment) → C2 (competing Offers).
- **Offer issuance:** ordering is only partially covered; ManifestRevision is not locked and the replay read is unlocked.

Listing these does not close them.

### T12 — evidence contract versus source (policy: LOG-858, OWNER-APPROVED)

Non-handover states a physical fact about one PickupAttempt. It is independent of commercial Authorization/Order state: revocation, unpaid order, non-processing VendorOrder, inactive Store or non-READY readiness do not block it, while it stays bound to the exact original Authorization generation. A later generation is never substituted.

| Aspect | Current source (SRC) | Conformance |
|---|---|---|
| Lock prefix | Handover and Non-handover both lock Order → VendorOrder → Store → exact Authorization | Existing |
| Independence from commercial state | Non-handover service and model `save()` require none of those conditions; positive Handover requires them | Matches |
| Actor | Active Store membership in any of the three roles | Present; no narrower role decision is recorded here |
| Binding | Store/VendorOrder/Authorization match is validated; Shipment, PickupAttempt and Courier references are free strings not validated against Logistics at write time; Recovery looks evidence up by exact Store, Authorization, Shipment, PickupAttempt and Courier values | Partial |
| Reason and replay | Mandatory reason (≤1000); Non-handover replay compares Authorization, three references, actor and reason within the Store key scope | Matches for the assertion itself |
| Mutual exclusion | Each writer checks only its own table; unique constraints are per table. While Authorization is ACTIVE both can be recorded, in either order; after revocation only Non-handover can. Courier receipt does not check for Non-handover; closure and Recovery fail closed on the evidence they check | **Invariant required; NOT enforced** |

No physical mechanism for the invariant is selected. A common serialized write protocol, database enforcement and bypass-path analysis (model `save()`, bulk operations, Admin, raw SQL) are physical-design work.

### T13 — locked siblings versus late events (direction: LOG-858)

- **Locked sibling:** an eligible sibling event inside Recovery's fixed, locked candidate set is resolved by the existing full-manifest path (SRC). Current resolution covers only sibling codes `REVOCATION_AFTER_ASSIGNMENT` / `REVOCATION_AFTER_PICKUP_ARRIVAL` after the two closing outcomes.
- **Late event:** one arriving after Recovery commits is a distinct case requiring a new authorized, attributable, event-specific audited action bound to the exact source generation, manifest revision and prior evidence item; the closed Assignment/Mission are not reopened and Offer history is not rewritten. NOT IMPLEMENTED.
- **Current behavior (SRC/INF):** after a closing Recovery, a late revocation for a sibling can be classified `REVOCATION_OFFER_ACCEPTANCE_UNCERTAIN` from the historical ACCEPTED Offer. That code is not proof of physical Custody and is not eligible for the current Recovery path, so the event stays unresolved. A sibling that commits between the candidate query and lock acquisition stays outside the locked set.
- **Late events and Custody (architect review clarification, 2026-12-05):** existing Custody is preserved; a late event never releases, transfers or rewrites it. `CUSTODY_PRESERVED` alone does not prove that a late event tied to a prior Recovery is resolved. A late sibling from that Recovery's manifest must not become PROCESSED merely because ShipmentCustody exists; it needs an authorized Operations action (actor, reason) with an independent audit traceable to the prior Recovery, without reopening a closed Assignment/Mission or changing Offer history. If the relationship or required evidence cannot be proven, it stays unresolved (fail closed).
- **Custody path versus that clarification (SRC):** the consumer's revocation path finishes any event that passes the earlier source checks as PROCESSED with result `CUSTODY_PRESERVED` when ShipmentCustody exists for the Shipment, without checking for a prior Recovery or manifest relationship. This does not conform for a late sibling (GAP, NOT IMPLEMENTED). The general path for other events is not to be changed without an impact analysis.
- **Physical-design dependencies:** no prior-audit relation on `LogisticsOperationsRecoveryAudit`; the current evidence manifest records assignment, manifest revision, item positions, Shipment references and per-attempt Courier/Store evidence references, but no explicit Receipt/Custody facts or per-item source generation. Whether it is sufficient for T13 matching is OPEN.

T9–T13 remain specifications only. LOG-858 defines the policy expectation for T12/T13 but selects no mechanism and runs no scenario.

### Recovery custody branch (INF)

`RECOVERED_COURIER_CUSTODY_CONFIRMED` needs a revocation event together with a positive Store Handover. A recorded Handover blocks authorization revocation and VendorOrder cancellation, the two service callers of revocation, and Handover requires an ACTIVE Authorization. The combination therefore does not appear reachable through normal service paths. This source-level inference does not show the branch is useless; it is preserved as protective.

### Handoff replay and REVIEW_REQUIRED (rules: LOG-858)

- **Replay identity:** Shipment, initiating actor, receiving Assignment, key. Current initiation replay compares only Shipment and initiator and returns before the receiver is resolved, so a different receiver is not rejected (gap). Returning the original result regardless of current Handoff status matches the rule. The authenticated, active actor Account check that precedes replay is a retained Identity/Security gate, not an operational-eligibility rejection (clarification 2026-12-05); after it, a match of actor, Shipment, receiving Assignment and key returns the original result, and changed Handoff status or Assignment eligibility does not make it a new operation. Assertion replay compares Handoff, kind, principal and digest.
- **REVIEW_REQUIRED:** durable only with an auditable OP-18 Case. Current source (SRC): the conflicting-assertion branch saves the status then raises, so nothing persists; the predecessor-changed path raises without a state change; the completion mismatch branch can save REVIEW_REQUIRED without a Case (appears practically unreachable, INF) and does not conform. Until OP-18 exists, low-level paths must fail closed and keep the recognized Custody holder.
- **Related OPEN observation (SRC/INF):** Assignment closure does not check for a PENDING Handoff and no cancel path exists, so a receiver's closure can leave a Handoff PENDING indefinitely.

**Gates:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated code/schema work.


## LOG-860 — Deferred FK evidence and Checkout/Payment source reconciliation (2026-12-05)

### E0 catalog evidence boundary

Two manual runs of .github/workflows/wp02-e0-fk-catalog.yml succeeded on main commit 8b5a4a68ef3de087e1fef6198a364d42cc0804c7: Run 47515733463 and Run 47515788652. Run #2 inspected a disposable PostgreSQL 18.6 database with PostGIS 3.6 and applied exactly 18 pinned migrations. Its artifact is wp02-e0-fk-catalog (ID 15930294010). The three inspected constraints are:

| Source FK | Referenced key | Actual catalog properties |
|---|---|---|
| orders_vendororder.store_id | stores_store.id | single column; DEFERRABLE INITIALLY DEFERRED; validated; enforced; NO ACTION update/delete |
| orders_orderitem.product_id | stores_product.id | same |
| cart_cartitem.product_id | stores_product.id | same |

This is not a full repository catalog. It does not inspect every FK, unique index, trigger/function, nor does it prove the runtime lock mode or any concurrency schedule. In particular, deferred referential checks should be modeled as commit-time edges in the wait-for analysis; do not label an observed KEY SHARE wait unless runtime evidence captures it.

### E1 source and transaction-boundary findings

**Checkout (orders/views.py)**

- The first transaction.atomic() creates the Order, then each VendorOrder (FK to Store), then OrderItems (FK to Product).
- The first transaction exits before a second transaction.atomic() begins to cancel previous pending VendorOrders. That second query explicitly filters order__paid=False, excludes the new Order, and orders by order_id, pk.
- Therefore the current Checkout replacement path is not a paid multi-order cancellation/restock path. A new Order is not available to Payment before the first Checkout transaction commits. Do not model a Payment-vs-uncommitted-same-Order race from this call-site.

**Payment (orders/services.py::finalize_payment)**

- One atomic transaction locks Order, VendorOrders ordered by PK, then Store rows ordered by PK, then Product rows ordered by PK.
- Product stock updates occur after those locks and the Order paid flag is saved before commit.
- The Store→Product resource order is explicit in source.

**Cart persistence (cart/cart.py::_persist)**

- One atomic transaction obtains/creates the user's Cart, deletes existing CartItems, then bulk-creates positive-quantity CartItems in session iteration order.
- No explicit Store/Product row locks are taken in this method. E0 shows the CartItem→Product FK is deferred, so its referential check belongs at transaction completion; no reverse dependency or cycle is established by this path alone.

**Paid cancellation/restock (orders/models.py::VendorOrder.change_status)**

- Paid restock is executed per VendorOrder call, after Order and VendorOrder locks; Product IDs are sorted and locked in PK order before stock increments.
- The Checkout replacement caller filters paid=False, so it does not invoke this paid-restock branch for paid historical orders. The full set of other callers and cross-VendorOrder interleavings remains to be inventoried before retaining or rejecting a broader P2b hypothesis.

### E1 disposition

- **P2:** retain only as a hypothesis about independent transactions touching common Store/Product rows and deferred FK checks. E0 proves deferrability, not a cycle. Same-new-Order Checkout/Payment overlap before Checkout commit is not supported by current transaction visibility.
- **P2b:** correct the previous label. The current Checkout replacement is unpaid-only; the actual paid-restock primitive is one VendorOrder at a time with sorted Product locks. Continue by enumerating its callers and any transaction that spans multiple VendorOrders.
- **P5:** Cart persistence can interact with Product writers at deferred FK-check time, but no cycle is proven because this source path has no explicit Product lock. The opposing writer's complete lock prefix is required before specifying a concurrency scenario.
- No Deadlock has been reproduced or proven. E1 performed source review only: no tests, SQL, Django commands, database changes, migrations, or workflow runs.

**Next bounded read-only work:** (1) inventory every caller of paid VendorOrder cancellation/restock and transaction nesting; (2) enumerate Store/Product writers with explicit row locks and their lock prefixes; (3) merge the three E0 FK edges into the per-writer graph, marking deferred checks separately from proven runtime locks; (4) prepare only the minimal two-connection scenario specifications. Execution remains separately gated by explicit owner approval.

**Gates:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated code/schema work.


## LOG-861 — Paid cancellation and Store/Product writer lock graph (2026-12-05)

### Cancellation callers

The inspected runtime call sites distinguish three operations:

- `orders/views.py::vendor_order_status` calls `change_status` for one VendorOrder; this is the paid cancellation/restock entry point.
- Checkout replacement calls `change_status` only for prior VendorOrders filtered by `order__paid=False` and `status='pending'`.
- `orders/services.py::cancel_unpaid_order` locks the parent Order and returns without cancellation if paid; for unpaid Orders it locks all VendorOrders in PK order and loops over cancellation. It is used in the payment-failure cleanup.
- Therefore the inspected code has no multi-VendorOrder paid Checkout cancellation transaction. Paid restock is a single-VendorOrder operation in the inspected user-facing path.

### Store/Product writers and lock prefixes

| Writer | Store lock | Product lock/write | Prefix / notes |
|---|---|---|---|
| Payment `finalize_payment` | explicit, PK order | explicit, PK order; decrement | Order → VendorOrders → Store → Product |
| Fulfillment snapshot during authorization | already locked | explicit, PK order | Order → VendorOrder → Store → nomination → Product |
| Paid VendorOrder cancellation | none after Order/VO | explicit, PK order; increment | Order → VendorOrder → Product |
| Product edit | no explicit Store row lock | ModelForm UPDATE of Product | Membership lookup is read-only; Product row is implicitly write-locked by UPDATE |
| Product creation | inserts Product referencing Store | Product INSERT | Store FK behavior not captured in E0 |
| Store operational edit | explicit Store lock | no Product write | Store-only |
| Cart persistence | no explicit Store lock | no explicit Product lock; CartItem insert | deferred CartItem→Product FK confirmed by E0 |
| Checkout | no explicit Store/Product row locks | OrderItem insert | deferred VendorOrder→Store and OrderItem→Product FKs confirmed by E0 |
| Store return receipt/inspection | Store/receipt evidence locks | no stock mutation | Explicit service contract says no stock mutation |

### Wait-for analysis

- The paired explicit Store/Product lock order in the inspected paths is Store → Product. No Product → Store explicit lock prefix was found.
- Paid cancellation and Product edit may serialize on Product, but neither inspected path takes a subsequent Store row lock. This is contention, not a demonstrated cycle.
- Cart persistence can wait at deferred Product FK validation while another transaction holds a conflicting Product row lock. The inspected Cart path does not request a resource that Payment needs in return, so this edge alone is not a cycle.
- Checkout inserts VendorOrder before OrderItems; its E0-confirmed deferred FK relations are encountered in source order Store then Product. This is consistent with Payment's Store→Product prefix at the source level, but does not substitute for observing PostgreSQL trigger/lock scheduling.
- Product creation also references Store. The `stores_product.store_id → stores_store.id` constraint was not among E0's three captured FKs; no deferrability or runtime lock claim is made for it.
- **P2:** no Store↔Product cycle is supported by the inspected writer prefixes; retain only as an open hypothesis until complete runtime caller inventory and omitted FK catalog evidence are closed.
- **P2b:** reject the specific multi-order paid Checkout cancellation premise. The observed paid-restock entry point is one VendorOrder at a time, Product PK order; no cycle is proven.
- **P5:** possible deferred FK wait from CartItem to Product, but no reverse dependency is identified; not a demonstrated deadlock.

### Evidence limits and next step

This is source-level lock-prefix analysis, not a runtime wait-for graph. The inventory is limited to inspected runtime paths; remaining admin/integration callers must be checked before global closure. Next: specify a bounded catalog capture for Store/Product-related FKs omitted from E0 (especially Product.store_id), complete any remaining Product/Store writer caller inventory, then update the consolidated graph. No concurrency test or SQL execution is authorized by this entry.

**Gates:** Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated code/schema work.


## LOG-862 — Store/Product administrative writer inventory and FK catalog scope (2026-12-05)

### Additional source inventory

This checkpoint extends LOG-861 with the administrative and review paths found in the current source files. It is source inspection only; caller reachability beyond the inspected files is not claimed.

| Writer | Source path | Transaction / lock observations | Store/Product effect |
|---|---|---|---|
| Product creation | `stores.views.add_product` | Form save with `commit=False`, assign resolved Store, then `Product.save()`; no explicit atomic block or row lock in this view | INSERT Product with Store and Category references |
| Product edit | `stores.views.product_edit` | ModelForm `form.save()`; no explicit atomic block or Store/Product `select_for_update()` | UPDATE Product; database write lock is implicit |
| Product administration | `stores.admin.ProductAdmin` | Standard Django ModelAdmin; no custom lock protocol or service delegation in this class | Administrative create/change/delete; Store FK is part of the model form unless excluded by admin defaults |
| Store creation | `stores.services.create_store` via `stores.views.store_register` | `transaction.atomic`; inserts Store, sets M2M categories, creates owner membership and weekly-hours rows | INSERT Store; references Vendor and primary StoreCategory |
| Store operational edit | `stores.views.store_edit` | Atomic block; locks Store first; applies operational fields; weekly-hours changes follow; submits edit request within the same transaction | UPDATE Store; no Product write |
| Store edit-request review | `stores.review_services.review_store_edit_request` | Atomic; locks StoreEditRequest then Store; applies normalized Store fields and category relations | UPDATE Store; no Product write |
| Store administration | `stores.admin.StoreAdmin` | Standard ModelAdmin; no custom row-lock protocol or service delegation; `is_active` is list-editable | Administrative Store create/change/delete |

The ordinary vendor Product form does not expose the Store FK: creation assigns the resolved Store in the view, and edit resolves Product by both ID and selected Store slug. ProductAdmin is a separate administrative path and must be considered independently. Standard admin writes and ordinary ORM UPDATEs acquire database write locks, but this source review does not claim a particular PostgreSQL lock schedule or a cycle.

### Updated source-level disposition

- The inspected service path for Payment/fulfillment retains Store → Product ordering.
- Product edit and ProductAdmin can write Product without first taking an explicit Store row lock; neither inspected Product path subsequently requests a Store row lock. This adds a Product-writer edge, not a demonstrated Product → Store cycle.
- StoreAdmin can write Store without the Store service's explicit `select_for_update()` protocol. Its interaction with other transactions remains an open writer-inventory item; no Product lock acquisition was found in the inspected StoreAdmin class.
- Store edit-request review has the explicit prefix StoreEditRequest → Store. The vendor edit path locks Store and creates a new edit request in the same transaction; no same-row reverse lock cycle is established by these paths alone.
- No newly inspected path changes Product stock except the previously documented Payment and paid VendorOrder cancellation writers. Product creation/edit and admin remain general Product writers; their complete cross-caller schedule is not established.
- These findings do not close global caller inventory: remaining management-command, integration, signal, and other indirect writers must still be checked before claiming repository-wide completeness.

### Minimal E0 catalog-capture specification (NOT EXECUTED)

Extend the disposable PostgreSQL catalog capture by selecting every FK whose referencing or referenced relation is `stores_store` or `stores_product`. At minimum, explicitly verify:

- `stores_product.store_id → stores_store.id`;
- `stores_product.category_id → stores_category.id`;
- `stores_store.vendor_id → stores_vendor.id`;
- `stores_store.primary_category_id → stores_storecategory.id`;
- incoming FKs to `stores_store` and `stores_product`, including the already captured Orders/Cart edges, so the result is a complete inbound/outbound relation set for those two tables.

For each constraint, capture source/target relation and ordered columns, constraint name, `pg_get_constraintdef`, deferrable/initially-deferred flags, validation/enforcement state, and update/delete actions. Preserve the exact pinned migration closure and PostgreSQL version as evidence metadata. Do not infer missing properties from Django model declarations. This is a specification only; no SQL/catalog command or workflow is authorized by this entry.

### Gate and next bounded work

1. Complete read-only inspection of remaining management-command, signal, integration and indirect Store/Product writers; mark any inaccessible or unindexed search surface as a coverage limitation, not as proof of absence.
2. Obtain explicit owner approval before running the minimal catalog capture; keep it manual-only and limited to the disposable database and pinned migration closure.
3. Merge catalog evidence with the now-expanded writer inventory and distinguish explicit row locks, implicit UPDATE/DELETE locks, FK-check edges and commit-time deferred checks.
4. Only then decide whether any two-connection scenario has both dependency directions supported by evidence.

No code, schema, migration, SQL, test or CI change/run was made for LOG-862. **Physical Design Freeze = NO; Implementation Authorization = NO-GO** for gated code/schema work.


## LOG-863 — Store/Product writer inventory closure and extended FK catalog scope (2026-12-06)

### Runtime writer inventory (SRC, static search at bb7ef3c)

The Store/Product runtime writer inventory is complete **at source level within this search surface**: tracked Python files excluding tests, migrations and `.github`, searched for ORM writes, signals, management commands, admin classes and raw SQL that reach `stores.Store` or `stores.Product`. It adds to LOG-861/LOG-862:

| Writer | Source path | Transaction / lock observations | Store/Product effect |
|---|---|---|---|
| Ownership transfer | `stores.services.transfer_store_ownership`, called from `stores.views` | `transaction.atomic`; Store `FOR UPDATE` → target User `FOR UPDATE` → StoreMembership rows `FOR UPDATE`; Vendor `get_or_create` | UPDATE `Store.vendor` |
| Referential delete actions | model `on_delete` declarations, reachable through ORM/admin deletes | performed by Django's delete collector; no custom lock protocol | deleting a StoreCategory can UPDATE `Store.primary_category`; deleting a Category can UPDATE `Product.category`; deleting a Store cascades to Product and VendorOrder unless a PROTECT relation blocks it; deleting a Product cascades to CartItem and OrderItem |

No signal receiver, no management command writing Store/Product and no raw SQL writing `stores_store`/`stores_product` was found. This is a pattern-based static search: it does not exclude dynamically dispatched writes, shell or direct database access, and it does not prove production reachability. The ownership-transfer Store → User prefix has not been reconciled against every Accounts writer (OPEN).

### Four kinds of dependency edge

| Kind | Where it comes from | When it applies | Evidence needed to claim it at runtime |
|---|---|---|---|
| Explicit row lock | `select_for_update()` in source | at the locking statement | generated SQL and observed wait |
| Implicit write lock | row UPDATE/DELETE (ORM, admin, delete collector) | at the writing statement | observed lock/wait; mode depends on the columns changed |
| Immediate FK check | non-deferred constraint | at the end of the referencing statement | catalog flags plus observed wait |
| Deferred FK check | `DEFERRABLE INITIALLY DEFERRED` constraint | at commit (or `SET CONSTRAINTS`) | catalog flags plus observed wait |

Catalog flags establish only when a referential check may run. They do not show that a referential lock was waited on, or that a cycle exists.

### Extended FK catalog scope (implemented, NOT EXECUTED)

The manual E0 report now selects every FK whose referencing or referenced relation is `public.stores_store` or `public.stores_product`, with ordered column lists paired through `unnest(conkey, confkey) WITH ORDINALITY`, and records database identity, server version, target relation existence and the `django_migrations` list. No constraint count is assumed.

**Coverage boundary:** the pinned 18-migration closure contains only `stores.0001` from Stores. Its schema is not the repository head:

- by static reading, the closure should contain `stores_store.owner_id`, `stores_product.store_id`, `stores_product.category_id` and the three Orders/Cart edges (SRC, not catalog evidence);
- `stores_store.owner_id` exists only in this historical schema; `stores.0008` removes it;
- FKs introduced later cannot appear: `Store.vendor`, `Store.primary_category`, the `Store.categories` join table, and the Store references from membership, weekly hours, edit request, courier nomination, package handover, readiness, return receipt and non-handover attestation.

The LOG-862 minimum list therefore cannot be fully verified under this closure (`stores_store.vendor_id` and `primary_category_id` are absent). Extending the closure needs a separate decision (OPEN).

### Workflow baseline guard

The former guard required exactly three changed files since the baseline and became stale after documentation merges. It now requires the baseline to be an ancestor of HEAD and fails on any difference in application directories, `manage.py`, `requirements.txt`, any `*.py` file or any `migrations/` path outside `.github`. Documentation changes do not trip it. The workflow remains `workflow_dispatch` only.

### Disposition

No new deadlock has been proven or reproduced. The expanded E0 evidence does not exist yet; E0 is not complete for this extended scope. **Physical Design Freeze = NO. Implementation Authorization = NO-GO.**


## LOG-864 — Ownership-transfer lock graph and current-schema E0 proposal (2026-12-06)

Source reading at c4e9ad0 plus Django 6.1.3 source. No execution. Evidence labels: SRC (project or Django source/migrations), DOC (documented PostgreSQL behaviour), INF (inference), OPEN.

### A.1 `transfer_store_ownership` lock sequence

One `transaction.atomic`. S = Store, A = acting owner, N = new owner.

| # | Statement | Explicit `FOR UPDATE` | Implicit write lock | Insert / uniqueness | FK dependency |
|---|---|---|---|---|---|
| 1 | `_lock_store` | Store S | — | — | — |
| 2 | `_require_owner` | membership (S, A, OWNER, active); `store.vendor` is then read without a lock | — | — | — |
| 3 | User re-read | User N | — | — | — |
| 4 | active owners | OWNER memberships of S | — | — | — |
| 5 | target membership | membership (S, N), if present | — | — | — |
| 6 | `Vendor.get_or_create(user=N)` | — | — | INSERT Vendor if none is visible; waits on an uncommitted row with the same unique `user_id` (DOC) | new Vendor → User N, checked at commit |
| 7 | deactivate old owner | — | UPDATE membership (S, A) | partial unique `unique_store_owner` | key columns unchanged; no new check expected (INF) |
| 8 | promote or create new owner | — | UPDATE membership (S, N), or INSERT | `unique_store_membership`, `unique_store_owner` | on INSERT → Store S and User N, at commit |
| 9 | `store.save(["vendor"])` | — | UPDATE Store S | — | → Vendor of N, `FOR KEY SHARE` at commit |

FK timing: Django 6.1.3 creates PostgreSQL FKs `DEFERRABLE INITIALLY DEFERRED` (SRC: `DatabaseOperations.deferrable_sql`). Of the FKs used here, none is catalog-verified; E0 verified only three other edges.

Cascades: the transfer deletes nothing, so it triggers no cascade. Cascade effects matter only on the opposing delete paths below.

### A.2 Reverse-path audit

| Path | Needs something the transfer holds | Holds something the transfer then needs | Result |
|---|---|---|---|
| add / reactivate / update role / deactivate member, courier nomination | Store S first | no | serialized on S; no reverse edge found, including across different Stores |
| register, login (`last_login`), profile and address edits, `make_superuser` | User N | no (no Store, membership or Vendor acquisition) | wait only |
| Accounts admin change / deactivate User | User N | no | wait only |
| `bootstrap_catalog_admin` | User N | no Store-domain resource | wait only |
| StoreAdmin change | Store S | no | wait only |
| Logistics operations membership | — | no | not involved |
| `store_register` by N | User N (commit check) | unique `Vendor.user_id = N` | **candidate cycle C1** |
| Checkout by N containing S | Store S (commit check) | `KEY SHARE` on User N | **candidate cycle C2** (conditional) |
| StoreAdmin delete of S | Store S | membership rows of S | **candidate cycle C3** |
| Accounts admin delete of N | User N | delete lock on N's Vendor | **candidate cycle C4** |
| `review_store_edit_request` submitted by N | Store S | possibly User N | **OPEN O1** |

**No deadlock is proven or reproduced.** C1–C4 are wait-for cycles supported by source and schema declarations; any `40P01` outcome is INF until runtime evidence exists.

- **C1 — first-Store registration versus transfer to the same user.** N has no Vendor. R (`stores.views.store_register`, one transaction) inserts Vendor(user=N); its FK check is deferred. T locks S and then User N, finds no visible Vendor, inserts one and waits on R's uncommitted unique key. R commits; its deferred check needs `KEY SHARE` on User N, held `FOR UPDATE` by T. Both directions: SRC + DOC.
- **C2 — Checkout by the target user.** Checkout's first transaction inserts rows referencing User N (`UserAddress` optionally, then `Order`) before `VendorOrder` referencing S; all checks are at commit (`VendorOrder.store_id` is catalog-verified deferred; the User FKs are SRC). If, at commit, the User check has taken `KEY SHARE` on N and the Store check waits on T, then T's `FOR UPDATE` of User N waits on Checkout. Condition: deferred RI checks fire in the order the rows were queued (INF; must be observed). The same Store → User prefix exists in `add_store_member` and `reactivate_store_member` for their target user.
- **C3 — membership services versus Store deletion.** StoreAdmin keeps the default delete permission. Django's collector deletes the Store's memberships before the Store row (SRC). If the delete has removed the actor's membership but not yet the Store, a service that locks S and then that membership waits on the delete, and the delete waits on S. Applies to every `_lock_store` + `_require_owner` service. Only for Stores without direct or transitive PROTECT dependants (direct: courier nomination, readiness, package handover, return receipt, non-handover attestation).
- **C4 — Accounts admin deletion of the target.** Preconditions: N owns a Vendor but no Store, has no StoreMembership row and no other PROTECT dependant (reachable, for example, after an admin Store deletion). The collector deletes the Vendor before the User (SRC). T, holding User N, can still see the Vendor and takes `KEY SHARE` on it at commit; the delete holds the Vendor and waits on User N.
- **O1 — edit-request review.** `review_store_edit_request` runs `select_for_update().select_related("store", "submitted_by")` without `of=`, so it locks the request, the Store **and the submitter's User row** (SRC). This corrects the LOG-862 prefix "StoreEditRequest → Store". A cycle needs User N to be locked before Store S within that one statement; the order is not established. Needs generated SQL and plan evidence.

Choosing a lock order, lock strength or other mechanism for any of these is not decided here.

### A.3 Inventory status

The global Store/Product writer inventory is **not complete**. This audit found a locking path (the joined User lock in O1) that the LOG-863 static search did not record, so the LOG-863 "completed at source level" statement is withdrawn as a closure claim. Its listed writers remain valid.

## LOG-864 — Current-schema E0 proposal (PROPOSAL; not implemented, not executed)

### Target state

Heads of the apps that own the Store/Product tables and every FK referencing them: `stores.0024_store_nonhandover_attestation`, `orders.0007_authorization_reference_and_outbox`, `cart.0001_initial`.

`orders.0007` is not needed for the Store/Product FK set (`stores.0020`–`0024` require `orders.0006`); it is included so Orders is at head. Without it the strictly required closure is 46 migrations; the proposal is 47.

### Exact closure (47 migrations; computed statically from `dependencies`)

- `accounts.0001_initial`
- `auth.0001_initial`
- `auth.0002_alter_permission_name_max_length`
- `auth.0003_alter_user_email_max_length`
- `auth.0004_alter_user_username_opts`
- `auth.0005_alter_user_last_login_null`
- `auth.0006_require_contenttypes_0002`
- `auth.0007_alter_validators_add_error_messages`
- `auth.0008_alter_user_username_max_length`
- `auth.0009_alter_user_last_name_max_length`
- `auth.0010_alter_group_name_max_length`
- `auth.0011_update_proxy_permissions`
- `auth.0012_alter_user_first_name_max_length`
- `cart.0001_initial`
- `contenttypes.0001_initial`
- `contenttypes.0002_remove_content_type_name`
- `orders.0001_initial`
- `orders.0002_vendororder_deliver_at_opening`
- `orders.0003_delivery_fields`
- `orders.0004_address_title_status_log`
- `orders.0005_vendororder_cancel_reason`
- `orders.0006_vendororderfulfillmentauthorization`
- `orders.0007_authorization_reference_and_outbox`
- `stores.0001_initial`
- `stores.0002_store_hours_location`
- `stores.0003_alter_store_options`
- `stores.0004_store_delivery_settings`
- `stores.0005_store_second_shift`
- `stores.0006_category_unit`
- `stores.0007_store_delivery_mode`
- `stores.0008_remove_store_owner_vendor_store_vendor`
- `stores.0009_alter_store_vendor`
- `stores.0010_storemembership`
- `stores.0011_remove_storemembership_unique_store_owner_and_more`
- `stores.0012_storecategory_store_categories_and_more`
- `stores.0013_storeweeklyhours`
- `stores.0014_storeeditrequest`
- `stores.0015_store_location_generated`
- `stores.0016_store_coordinates_check_not_valid`
- `stores.0017_store_preparation_and_courier_responsibility`
- `stores.0018_storecouriernomination`
- `stores.0019_storepackagehandover`
- `stores.0020_storehandover_fulfillment_authorization`
- `stores.0021_storeorderreadiness`
- `stores.0022_store_operating_hours_revision`
- `stores.0023_storereturnreceipt_storereturninspection`
- `stores.0024_store_nonhandover_attestation`

It is a superset of the historical 18, adding 29 (`stores.0002`–`0024`, `orders.0002`–`0007`).

| App | Count | Why |
|---|---|---|
| contenttypes | 2 | required by auth |
| auth | 12 | required by `accounts.0001` (groups, permissions) |
| accounts | 1 | the custom user referenced by Stores, Orders and Cart; later Accounts migrations change only address data and are not dependencies |
| stores | 24 | owns `stores_store` / `stores_product` and most referencing tables |
| orders | 7 | VendorOrder and OrderItem FKs; authorization tables referenced by Stores evidence |
| cart | 1 | CartItem → Product |

Catalog, Measurement, Media Assets, Logistics, admin and sessions are **not** dependencies. No migration outside this closure was found creating or altering a Store/Product FK.

Non-schema operations in the closure: `RunPython` in `contenttypes.0002` (forward no-op), `auth.0011`, `stores.0013` (copies legacy hours; no rows on an empty database) and `orders.0007` (backfill; no rows); `RunSQL` in `stores.0016` (`NOT VALID` CHECK, not an FK).

Extensions: PostGIS is required (`stores.0015` generated geography column and GiST index). The migration does not create it; the disposable `postgis/postgis:18-3.6` image and `connection.prepare_database()` provide it. No other extension operation was found in the closure.

### Expected FK set (static expectation, never to be asserted as evidence)

16 constraints: out of `stores_store` — vendor, primary_category; out of `stores_product` — store, category; into `stores_store` — categories join table, membership, weekly hours, edit request, courier nomination, package handover, readiness, return receipt, non-handover attestation, VendorOrder (plus Product.store above); into `stores_product` — OrderItem, CartItem.

### Evidence separation

| Evidence | Closure | State |
|---|---|---|
| Historical E0 (LOG-860) | 18, three FKs, runs 47515733463 and 47515788652 | exists; unchanged |
| Extended E0 (LOG-863) | same 18, all Store/Product FKs of that historical schema | implemented, not executed |
| Current-schema E0 (LOG-864) | 47 as listed | proposal only |

The proposal would use separate files and names so that neither historical evidence nor the 18-migration pin changes: a new manual-only workflow (for example `wp02-e0-current-schema-fk-catalog.yml`), its own pinned list, its own disposable database name, artifact name and `schema_scope` text, and the LOG-863 query. It needs explicit approval before implementation and again before execution.


## LOG-865 — Two-connection test specifications (2026-12-06; SPECIFICATION ONLY)

Nothing below is implemented or executed. Architect disposition: **C1, C3 and C4 are candidates for two-connection specifications; C2 and O1 are evidence-first.** Implementing or running any test needs separate authorization. No deadlock is proven.

### S.0 Common harness requirements

- Disposable PostgreSQL 18 / PostGIS database only, with the target database name verified from the server before any statement.
- Real commits (`TransactionTestCase` or equivalent), one thread and one database connection per transaction, plus an observer connection. `READ COMMITTED` (confirm in evidence).
- Application code is not modified. Pauses are made with a test-side `connection.execute_wrapper` on the paused thread: run the matched statement, set an event, wait for release. A pause "before COMMIT" is placed after the last statement of the transaction body.
- Record each connection's `pg_backend_pid()` and all statements actually issued. The SQL shapes below are derived from source and must be confirmed from that capture.
- Observer, before releasing a pause: `pg_stat_activity` (`state`, `wait_event_type`, `wait_event`, `query`), `pg_blocking_pids(pid)` for both backends, and `pg_locks` rows for both.
- Server evidence: `log_lock_waits = on`; a `deadlock_timeout` long enough to sample both wait edges (setting it needs the corresponding server privilege); the server log.
- Every wait has a bounded harness timeout. A harness, `lock_timeout` (`55P03`) or `statement_timeout` (`57014`) expiry is **inconclusive**, never a deadlock.

**Evidence that establishes a deadlock:** SQLSTATE `40P01` raised in exactly one of the two threads, and a server-log `deadlock detected` DETAIL naming both recorded backends, each blocked by the other, with their statements. A sampled mutual `pg_blocking_pids` relation corroborates it. The victim is not to be asserted.

**Ordinary blocking:** only one backend appears in the other's `pg_blocking_pids`; it resumes when the blocker commits or rolls back; no `40P01`. A domain error or `IntegrityError` without `40P01` is not a deadlock. A schedule that completes without a cycle rejects the cycle **for that schedule only**.

### S.1 C1 — first-Store registration (R) versus ownership transfer (T)

**State (committed):** active users A and N; Vendor(A); Store S with `vendor = Vendor(A)`; one active OWNER membership (S, A); no Vendor for N; no membership (S, N); an active StoreCategory for R's form. Assert all of these before starting.

**R** = `stores.views.store_register` POST by N with a valid form (invoking the view keeps the real transaction boundary). Expected statements: `SELECT` Vendor by `user_id = N`; (savepoint) `INSERT stores_vendor`; category `SELECT`s; `INSERT stores_store`; category join rows; `INSERT stores_storemembership` (new Store, N, OWNER); `INSERT stores_storeweeklyhours`; `COMMIT`.

**T** = `transfer_store_ownership(actor=A, store=S, new_owner=N)`. Expected: Store S `FOR UPDATE`; membership (S, A) `FOR UPDATE`; Vendor(A) `SELECT`; User N `FOR UPDATE`; OWNER memberships of S `FOR UPDATE`; membership (S, N) `FOR UPDATE`; `SELECT` Vendor by `user_id = N`; `INSERT stores_vendor`; membership writes; `UPDATE stores_store`; `COMMIT`.

**Schedule:**
1. R runs and pauses after the weekly-hours `INSERT`, before `COMMIT`.
2. T runs. Expected: acquires S and User N, sees no Vendor(N), blocks in `INSERT stores_vendor`.
3. Observer confirms R ∈ `pg_blocking_pids(T)` and that T's current statement is that `INSERT`.
4. Release R. Expected: R blocks at `COMMIT` in the deferred FK check (`FOR KEY SHARE` on User N), while T still waits on R.

**Expected graph:** T → R (uncommitted unique key `user_id = N`); R → T (User N row).

**Possible outcomes:** `40P01` in R (registration rolls back; T's insert then proceeds); `40P01` in T (transfer rolls back; R commits); no cycle — R commits, T receives a unique violation which `get_or_create` should resolve by re-reading, or another error to be recorded. If instead T blocks at the User lock in step 2, the FK took an immediate lock: the premise is false and C1 is rejected as stated.

**Prerequisite evidence:** current-schema capture of `stores_vendor.user_id → accounts_user` (deferrability) and of the unique index on `stores_vendor.user_id`.

### S.2 C3 — StoreAdmin deletion (D) versus a membership service (M)

**State:** superuser P (admin); Vendor(A); Store S; active OWNER membership (S, A); active STAFF membership (S, B). S has **no** direct PROTECT dependant (`StoreCourierNomination`, `StoreOrderReadiness`, `StorePackageHandover`, `StoreReturnReceipt`, `StorePackageNonHandoverAttestation`) and, in this minimal fixture, **no Product and no VendorOrder**, so no transitive PROTECT path (for example VendorOrder → fulfillment authorization) can exist. Precondition check inside the test: the admin's `get_deleted_objects([S], request)` returns empty `protected` and empty `perms_needed`, and `model_count` lists only the expected rows. The scenario says nothing about Stores that cannot be deleted.

**D** = POST to the `StoreAdmin` delete view by P (the view is one transaction). Django 6.1.3 order: `get_object`; `get_deleted_objects` (reads); `log_deletions` (`INSERT django_admin_log`); `delete_model` → `Collector.delete`: fast deletes of rows without further dependants (including `DELETE FROM stores_storemembership WHERE store_id IN (S)`, also category join rows and other empty child sets), then field updates, then instance deletes ending in `DELETE FROM stores_store`. The exact statement list must be taken from the capture.

**M** = `update_store_member_role(actor=A, store=S, member_user=B, role=MANAGER)`: Store S `FOR UPDATE`; membership (S, A) `FOR UPDATE`; membership (S, B) `FOR UPDATE`; `UPDATE`; `COMMIT`.

**Schedule:**
1. D pauses immediately after the membership `DELETE`. Verify from the capture that no earlier statement of D locked the Store row.
2. M runs. Expected: gets S, blocks on the owner membership row.
3. Observer confirms D ∈ `pg_blocking_pids(M)`.
4. Release D. Expected: D's `DELETE FROM stores_store` (or an earlier statement needing S) blocks on M.

**Expected graph:** M → D (membership row); D → M (Store row).

**Establish:** `40P01` plus the two-sided log DETAIL. **Reject for this schedule:** M does not block at step 2, or D completes after release while M still waits (M then finds no owner membership and should raise `PermissionDenied`). Also record if D had locked S before step 1, which would make M block on S: ordinary blocking.

### S.3 C4 — Accounts admin deletion of N (D) versus transfer to N (T)

**State, built explicitly:** superuser P ≠ N; users A and N (N active, newly created, no groups or permissions); Vendor(A), Store S, OWNER membership (S, A); `Vendor(user=N)` created directly through the ORM with nothing else. This does not rely on any particular user journey having produced the state. Assert before the race: zero Stores with `vendor = Vendor(N)`; zero StoreMembership rows for N; and the Accounts admin's `get_deleted_objects([N], request)` returns empty `protected` (covers direct and transitive PROTECT), empty `perms_needed`, and a `model_count` containing only the User and the Vendor. Any other CASCADE row (Order, Cart, UserAddress, admin log entries of N) must be absent.

**D** = POST to the `UserAdmin` delete view by P: reads; `INSERT django_admin_log` (user = P); `Collector.delete`: any fast deletes / `SET NULL` updates over empty sets; `DELETE FROM stores_vendor` (Vendor N); `DELETE FROM accounts_user` (N); `COMMIT` with deferred checks.

**T** = transfer (A, S, N). Its dependency on D: `get_or_create` reads Vendor(N) (still visible while D is uncommitted), `UPDATE stores_store SET vendor_id = Vendor(N)`, and the deferred FK check at `COMMIT` takes `FOR KEY SHARE` on that Vendor row.

**Schedule:**
1. T pauses immediately after User N `FOR UPDATE`.
2. D runs. Expected: deletes the Vendor row, then blocks in `DELETE FROM accounts_user`.
3. Observer confirms T ∈ `pg_blocking_pids(D)` and D's current statement; the capture shows the Vendor delete already executed.
4. Release T. Expected: T completes its writes and blocks at `COMMIT` on D.

**Expected graph:** D → T (User N row); T → D (Vendor N row, deferred FK check).

**Possible outcomes:** `40P01` in D (user and vendor survive; T commits) or in T (transfer rolls back; D completes); no cycle, with whatever FK or domain error results, recorded verbatim. If D blocks before the Vendor delete, or T's `SELECT` does not see the Vendor, C4 is rejected for this schedule.

**Prerequisite evidence:** current-schema capture of `stores_store.vendor_id → stores_vendor` and `stores_vendor.user_id → accounts_user`.

## LOG-865 — Evidence-first items

### A4. C2 — deferred FK order at Checkout (no concurrency test written)

Source: the first transaction of `orders.views.order_create` inserts `UserAddress` (optional), `Order`, then per Store `VendorOrder` and `OrderItem`; it issues no explicit lock.

**Condition to establish:** while Checkout's `COMMIT` is waiting for Store S, its backend **already holds** `KEY SHARE` on User N. If the Store check runs and waits first, this reverse edge does not exist.

| Evidence | Establishes | Sufficient alone |
|---|---|---|
| FK catalog (`condeferrable`, `condeferred`) for `orders_order.user_id`, `accounts_useraddress.user_id`, `orders_vendororder.store_id` (in the LOG-865 capture) | the checks wait until commit | no |
| Trigger catalog (`pg_trigger` rows of the RI constraints: name, function, `tgdeferrable`, `tginitdeferred`) | which triggers exist | no; **not** in the LOG-865 capture scope |
| Generated SQL of a real Checkout | the actual insert order | no |
| Runtime observation | order of deferred checks | **required** |

Proposed observation (needs separate authorization; it is an ordering probe, not a deadlock test): a holder connection locks Store S `FOR UPDATE`; Checkout runs to `COMMIT` and is observed waiting on the holder; a third connection tries `SELECT … FROM accounts_user WHERE id = N FOR UPDATE NOWAIT` and rolls back. `55P03` (with the holder not touching User N and no other session) shows Checkout already holds a lock on N; success shows it does not. Repeat with and without the saved-address insert. Only if the condition holds should a C2 two-connection test be proposed.

### A5. O1 — `review_store_edit_request`

Source (`stores/review_services.py`, function at line 195): `StoreEditRequest.objects.select_for_update().select_related("store", "submitted_by").get(pk=…)`, no `of=`; then Store `FOR UPDATE`. `submit_store_edit_request` accepts an active OWNER **or MANAGER**, so a pending request on S submitted by the transfer target N is an ordinary state.

Needed, in this order:
1. **Generated SQL** (captured): confirm one statement joining the three tables, bare `FOR UPDATE`, and any `LIMIT`.
2. **Query plan** (`EXPLAIN (VERBOSE)` on the disposable database): where `LockRows` sits and which row marks it carries. A plan depends on data and statistics and does not by itself prove acquisition order.
3. **Database-level observation** (required): (a) holder locks Store S; run the review; while it waits, probe User N and the request row with `FOR UPDATE NOWAIT` from a third connection; (b) holder locks User N; probe Store S likewise. Record `pg_locks` / `pg_stat_activity`.

**Concrete reverse dependency** = the review is observed waiting for Store S while holding User N (T holds S and then wants N). Only then write a two-connection specification. The ORM expression and join order are not evidence of row-lock order.

## LOG-865 — Current-schema E0 (implemented, NOT executed)

Architect decision: the **47-migration** closure. Files: `.github/workflows/wp02-e0-current-schema-fk-catalog.yml` (`workflow_dispatch` only), `.github/scripts/wp02_e0_current_schema_manifest.json`, `…_migrate.py`, `…_report.sh`. Database `test_pinmarket_wp02_current_disposable`; artifact `wp02-e0-current-schema-fk-catalog`; image `postgis/postgis:18-3.6`. The drift guard uses the same application baseline `53ee352…` as the historical workflow.

The closure was recomputed independently from migration `dependencies` (same set and count, 47, as LOG-864) and ordered with Django 6.1.3's forward-plan algorithm. The job fails if the targets are no longer app heads or if Django's plan differs from the manifest in content **or order**. Django applies the planned set in its full-graph order, so the apply order recorded from `django_migrations` is reported separately and compared as a set.

Pinned manifest (plan order):

1. `contenttypes.0001_initial`
2. `contenttypes.0002_remove_content_type_name`
3. `auth.0001_initial`
4. `auth.0002_alter_permission_name_max_length`
5. `auth.0003_alter_user_email_max_length`
6. `auth.0004_alter_user_username_opts`
7. `auth.0005_alter_user_last_login_null`
8. `auth.0006_require_contenttypes_0002`
9. `auth.0007_alter_validators_add_error_messages`
10. `auth.0008_alter_user_username_max_length`
11. `auth.0009_alter_user_last_name_max_length`
12. `auth.0010_alter_group_name_max_length`
13. `auth.0011_update_proxy_permissions`
14. `auth.0012_alter_user_first_name_max_length`
15. `accounts.0001_initial`
16. `stores.0001_initial`
17. `stores.0002_store_hours_location`
18. `stores.0003_alter_store_options`
19. `stores.0004_store_delivery_settings`
20. `stores.0005_store_second_shift`
21. `stores.0006_category_unit`
22. `stores.0007_store_delivery_mode`
23. `stores.0008_remove_store_owner_vendor_store_vendor`
24. `stores.0009_alter_store_vendor`
25. `stores.0010_storemembership`
26. `stores.0011_remove_storemembership_unique_store_owner_and_more`
27. `stores.0012_storecategory_store_categories_and_more`
28. `stores.0013_storeweeklyhours`
29. `stores.0014_storeeditrequest`
30. `stores.0015_store_location_generated`
31. `stores.0016_store_coordinates_check_not_valid`
32. `stores.0017_store_preparation_and_courier_responsibility`
33. `stores.0018_storecouriernomination`
34. `stores.0019_storepackagehandover`
35. `orders.0001_initial`
36. `orders.0002_vendororder_deliver_at_opening`
37. `orders.0003_delivery_fields`
38. `orders.0004_address_title_status_log`
39. `orders.0005_vendororder_cancel_reason`
40. `orders.0006_vendororderfulfillmentauthorization`
41. `stores.0020_storehandover_fulfillment_authorization`
42. `stores.0021_storeorderreadiness`
43. `stores.0022_store_operating_hours_revision`
44. `stores.0023_storereturnreceipt_storereturninspection`
45. `stores.0024_store_nonhandover_attestation`
46. `orders.0007_authorization_reference_and_outbox`
47. `cart.0001_initial`

### Capture scope

- Every inbound and outbound FK of `stores_store`, `stores_product`, `accounts_user`, `stores_vendor`, with constraint name, schemas, tables, ordered columns, definition, deferrable / initially deferred, validated, enforced, match type, update and delete actions. No count is asserted.
- `required_relationships`: `stores_vendor.user_id → accounts_user.id` and `orders_order.user_id → accounts_user.id`; the job fails if either is not found.
- Every unique or exclusion index of those four tables and `stores_storemembership`, from `pg_index`: key and included columns, predicate, definition, validity flags, `NULLS NOT DISTINCT`, and any backing constraint. The job fails if the unique index on `stores_vendor(user_id)`, `unique_store_membership` or the partial `unique_store_owner` is not found.
- PostgreSQL version, PostGIS extension and full version, all installed extensions, commit and run identifiers.

### Scope limitation — "every FK" means every FK in this 47-migration database

By static reading of migrations, **inbound references to `accounts_user` from apps outside the closure will be absent**: catalog 47, logistics 7, measurement 2, media_assets 3 and `django.contrib.admin` 1 (60 fields; raw-SQL constraints were only searched textually). No such outside reference to `stores_store`, `stores_product` or `stores_vendor` was found. The `accounts_user` capture is therefore **not** complete for the repository head schema. `accounts` is applied only to `0001`; `accounts.0002`–`0005` change only `UserAddress` columns and a check constraint.

### Evidence separation

| Evidence | Schema | State |
|---|---|---|
| Historical E0 (LOG-860) | 18 migrations, three FKs | executed; unchanged |
| Extended historical-closure capture (LOG-863) | same 18, all Store/Product FKs | implemented, not executed |
| Current-schema E0 (LOG-865) | 47 migrations, four relations plus unique indexes | implemented, **not executed** |

A catalog capture cannot prove a runtime deadlock, a lock schedule or trigger execution order. The global Store/Product writer inventory remains **incomplete**.


## LOG-867 — C1 first-Store registration versus ownership transfer: runtime result (2026-12-06)

Result: **RUNTIME DEADLOCK PROVEN for this exact schedule** (SQLSTATE `40P01` plus a server-log DETAIL naming both recorded backends). LOG-865 S.1 is preserved unchanged as the specification; this section records what was executed.

### Executed artefacts

| Item | Value |
|---|---|
| Test | `stores/test_ownership_transfer_concurrency.py`, class `C1RegistrationVersusTransferTests`, one test |
| Workflow | `.github/workflows/c1-registration-vs-transfer.yml` (`workflow_dispatch` only), classifier `.github/scripts/c1_server_log_check.py` |
| Commit that contained them | `a11092aa553ae4f4168bcc68bb8eb0a190a046b6` (no application, model or migration change) |
| Run / job | run `47629454612`, job `146018383186`, conclusion `success`; `Ran 1 test … OK` |
| Artifact | `c1-registration-vs-transfer-evidence`, id `15979535392` |
| Server | PostgreSQL 18.6, PostGIS 3.6.4, `log_lock_waits=on`, `deadlock_timeout=10s`, `read committed`; disposable service database, test database `test_pinmarket_wp02_c1` |
| Schema | all repository migrations applied by the Django test runner (not the 47-migration E0 closure) |

The workflow ran once. Only this test label was run. No other workflow was run.

### What was executed

- Fixture, asserted before either transaction started: active users A (pk 1) and N (pk 2); Vendor(A); Store S owned by Vendor(A) with exactly one active OWNER membership (S, A); no Vendor(N); no membership (S, N); seven weekly-hours rows; one active StoreCategory; the registration form valid.
- **R** = the real `stores.views.store_register` view called with a valid POST built by `RequestFactory`, `request.user = N` (middleware, session and CSRF were therefore not exercised; the view's own `transaction.atomic()` and `create_store` were).
- **T** = the real `transfer_store_ownership(actor=A, store=S, new_owner=N)`.
- Observer = a third independent psycopg connection.

### Observed schedule (pids: R = 190, T = 191)

1. R executed, in order: category reads, Vendor `SELECT` (none), `SAVEPOINT`, `INSERT stores_vendor`, `RELEASE SAVEPOINT`, `SAVEPOINT`, `INSERT stores_store`, category join rows, `INSERT stores_storemembership`, `INSERT stores_storeweeklyhours`. It paused there; the observer saw R `idle in transaction`. `RELEASE SAVEPOINT` and the commit came after the pause.
2. T executed Store `FOR UPDATE`, owner membership `FOR UPDATE`, Vendor(A) read, **User N `FOR UPDATE`**, owner memberships `FOR UPDATE`, membership (S, N) `FOR UPDATE`, Vendor-by-`user_id` read (none), `SAVEPOINT`, then blocked in `INSERT INTO "stores_vendor" … user_id = 2`. The C1 premise held: T reached the Vendor INSERT after taking the Store and User N locks.
3. **First edge sampled:** T `active`, `wait_event_type = Lock`, `wait_event = transactionid`, `pg_blocking_pids(191) = [190]`; `pg_locks` shows T with an ungranted `ShareLock` on transaction 1055 (R's). `FOR UPDATE NOWAIT` probes from a separate connection returned `55P03` for `stores_store` id 1 and `accounts_user` id 2.
4. R was released. **Second edge sampled:** R `active` in `COMMIT`, `Lock` / `transactionid`, `pg_blocking_pids(190) = [191]`; `pg_locks` shows R with an ungranted `ShareLock` on transaction 1058 (T's) and a tuple lock on `accounts_user` (page 0, tuple 2); T still waiting on 1055. Both samples are in the artifact.
5. PostgreSQL's detector decided about 10 s after T began waiting. **T received `40P01`** (`psycopg.errors.DeadlockDetected`, context `while inserting index tuple in relation "stores_vendor_user_id_key"`); **R committed** (the view returned a 302). The victim was not assumed in advance.
6. Server log, same record pair: `ERROR: deadlock detected`, DETAIL `Process 191 waits for ShareLock on transaction 1055; blocked by process 190. Process 190 waits for ShareLock on transaction 1058; blocked by process 191. Process 191: INSERT INTO "stores_vendor" …; Process 190: COMMIT`. The classifier required exactly the two recorded backends, each blocked by the other, with a statement for each: satisfied.
7. Final state: Vendors 1 (user 1) and 2 (user 2); Stores 1 (`c1-store-s`, vendor 1) and 2 (`c1-store-r`, vendor 2); memberships (1, 1, OWNER) and (2, 2, OWNER); seven weekly-hours rows per Store. Store S was **not** transferred; the registration committed.

### Interpretation and limits

- The second wait is consistent with the deferred foreign-key check at commit taking a row lock on User N, which T holds `FOR UPDATE`; the exact lock mode requested by the check was not captured (the sample shows a tuple lock and a wait on T's transaction).
- The result applies to **this schedule only**: R paused before commit, T already past User N. It does not give a frequency, a victim policy, or any statement about other interleavings.
- The test does not establish deadlock behaviour of C2, C3, C4 or O1; they remain open and unevidenced.
- No production lock-order change is made or authorized by this result.
- The artifact could not be downloaded from the execution environment (the host serving artifact blobs is blocked by the network policy). The same evidence JSON and the classifier output were printed to the job log and read from there; artifact existence and size were confirmed through the API.
- Physical Design Freeze = **NO**. Implementation Authorization = **NO-GO** for gated changes. The global Store/Product writer inventory remains incomplete.


## LOG-869 — C1 remediation architecture review and owner-approved design (2026-12-06)

LOG-867 proves the reciprocal wait and SQLSTATE `40P01` for its exact tested registration/ownership-transfer schedule. The Product Owner subsequently **approved** the narrow C1 design: change only the target User re-read in `transfer_store_ownership` to Django `select_for_update(no_key=True)` / PostgreSQL `FOR NO KEY UPDATE`. Preserve `is_active=True`, the transaction boundary, Store/Membership lock order, ownership validation and Vendor `get_or_create` behavior. This design is expected to remove the specific FK `KEY SHARE` wait edge while retaining serialization against ordinary non-key User updates; it is not yet runtime-qualified and must not be generalized to all schedules. The current-schema E0 FK/unique-index catalog capture and focused two-connection C1 regression remain unexecuted and require separate explicit authorization. C2/C3/C4/O1 remain open; C4 is independent and is not resolved by this decision. No code or test change is authorized by the design approval. Full rationale and acceptance criteria: [LOG-869 review](LOG-869_C1_REMEDIATION_ARCHITECTURE_REVIEW.md). **Physical Design Freeze = NO; Implementation Authorization = NO-GO.**


## LOG-869 owner decision addendum — C1 target-User lock strength (2026-12-06)

The Product Owner approved the narrow design to change only the target-User re-read in `transfer_store_ownership` to Django `select_for_update(no_key=True)` (PostgreSQL `FOR NO KEY UPDATE`). Preserve the `is_active=True` predicate, transaction boundary, Store/Membership lock ordering and Vendor uniqueness behavior. The decision addresses the exact C1 lock edge; it is not proof for all schedules and does not close C2/C3/C4/O1. Implementation, current-schema catalog capture, SQL, tests and CI remain unauthorized pending separate approval. Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-870 follow-up — C1 implementation authorization (2026-12-06)

The LOG-869 approval above was design-only at the time it was recorded. The Product Owner subsequently gave separate explicit authorization for the single target-User query change and the bounded E0/C1 validation work. Accordingly, the one-line `select_for_update(no_key=True)` implementation and positive C1 regression are now prepared on PR #5, not yet merged or runtime-qualified. The E0 report is narrowed to the Vendor-to-User FK and Vendor user unique index. This later authorization does not alter the LOG-869 design constraints, resolve C2/C3/C4/O1, or approve Physical Design Freeze. Current implementation and execution status: `LOG-870_OWNER_AUTHORIZATION_AND_VALIDATION_BLOCKERS.md`.


## LOG-871 — Current-source reconciliation of C2/C3/C4/O1 (2026-12-06)

This addendum checks the LOG-864/LOG-865 candidates against current `main` source at `b6e8b4312e01eb409c295f2c9f80cce219ed5b34`:

- **C2 Checkout by target User:** `orders.views.order_create` inserts optional UserAddress, Order, VendorOrder and OrderItem in one atomic block without explicit User/Store row locks. The C1 `FOR NO KEY UPDATE` change makes the old User-FK `KEY SHARE` edge compatible for `transfer_store_ownership`, so that old C2 formulation must not be carried forward for this writer. `add_store_member` and `reactivate_store_member` still lock Store then target User with default `FOR UPDATE`; Checkout by that same target User could retain a conditional reverse edge if deferred User checks occur before the Store check. Current LOG-870 E0 does not cover the Checkout User FKs, `VendorOrder.store_id`, or RI trigger order. Keep evidence-first; no race test until the reverse User lock is observed.
- **C3 StoreAdmin deletion:** standard StoreAdmin deletion remains in place; StoreMembership is CASCADE and membership services lock Store before membership. The candidate requires a Store that is actually deletable, with no direct/transitive PROTECT dependants. Existing LOG-865 S.2 remains specification only.
- **C4 UserAdmin deletion:** custom UserAdmin only prevents self-deletion; other collector behavior is inherited. Vendor.user is CASCADE while Store.vendor and StoreMembership.user are PROTECT. Candidate requires a target Vendor with no Store, membership or other protected dependent. Existing LOG-865 S.3 remains specification only. This candidate is independent of the bounded C1 fix.
- **O1 review joined lock:** `review_store_edit_request` uses joined `select_for_update().select_related("store", "submitted_by")` without `of=`, then explicitly locks Store. Whether the first query has already locked User before waiting on Store is not established by ORM source or join order. Require generated SQL, EXPLAIN VERBOSE and database lock observation before designing a race test.

All four remain open. No lock order or lock strength change is approved by this audit. No application code, SQL, migration, database, test or CI was changed or executed. The complete writer inventory remains open, including indirect management-command, signal and integration surfaces. Full evidence and precise preconditions: `LOG-871_C2_C3_C4_O1_READ_ONLY_RECONCILIATION.md`.


## LOG-872 — Bounded E1 FK/RI-trigger and O1 evidence design (2026-12-06)

The LOG-871 source audit is followed by a strictly bounded evidence design. E1 is proposed as a separate manual-only package for the current-schema relationships `orders_order.user_id → accounts_user.id`, `accounts_useraddress.user_id → accounts_user.id`, `orders_vendororder.store_id → stores_store.id`, `stores_store.vendor_id → stores_vendor.id`, and `stores_storemembership.store_id → stores_store.id`, plus the RI triggers attached to those exact constraints. LOG-870 E0 remains the sole qualified source for `stores_vendor.user_id → accounts_user.id` and its unique index; do not mutate or broaden E0. Catalog fields include ordered FK columns, deferrability/initial state, validation/enforcement, actions, and attached RI trigger metadata. These catalog fields do not prove trigger firing order or lock acquisition order.

O1 is separately scoped to generated SQL and `EXPLAIN (VERBOSE)` for the joined StoreEditRequest review query on the disposable schema. The plan cannot prove lock acquisition order. C2 still needs the A4 observation of whether Checkout already holds User N while waiting on Store S. C3/C4 remain bounded two-connection candidates with the strict LOG-865 S.2/S.3 fixtures. E1 tooling creation, E1 dispatch, A4/A5 probes, and S.2/S.3 tests each remain gated by separate explicit owner authorization. No code, SQL, workflow, test or CI was changed or executed in LOG-872. Full specification: `LOG-872_BOUNDED_FK_TRIGGER_AND_O1_EVIDENCE_PLAN.md`.


## LOG-873 — E1 tooling integration boundary (2026-12-06)

The LOG-873 merge adds evidence tooling only. It does not alter the Logistics domain model, ownership boundaries, runtime application behavior, migrations, or database schema. E1 reads catalog metadata for the five exact FK relationships in LOG-872 and collects the O1 generated SQL/EXPLAIN evidence on a disposable migrated schema. It must not be interpreted as proof of deferred-trigger firing order or actual row-lock acquisition order. The existing cross-domain ownership rules and all physical-design gates remain unchanged. Runtime qualification is pending the one-time manual workflow execution and artifact review; see [LOG-873 execution record](LOG-873_E1_TOOLING_MERGE_AND_DISPATCH_STATUS.md).


## LOG-873 — Verified database lock-footprint evidence (2026-12-07)

The E1 catalog is evidence for the exact five FK relationships only. Deferrability, trigger enablement and trigger metadata do not establish deferred-trigger firing order or runtime wait behavior. In particular, Store deletion's ORM-level `on_delete=CASCADE` must be reasoned about through Django Collector, not inferred as a database `ON DELETE CASCADE`.

The O1 query uses joined `FOR UPDATE` without `OF`, placing the StoreEditRequest, Store and submitted_by User relations in the lock scope. The EXPLAIN plan contains `LockRows` but does not prove row-lock acquisition order. No ORM lock-target adjustment is approved by this evidence. A5 lock-footprint observation remains the proposed next bounded evidence step, subject to explicit Product Owner authorization.


## LOG-882 — O1 joined-review lock and competing-writer reconciliation (2026-12-08)

LOG-881's reciprocal A5 runtime evidence supports Store S before submitter User N for the exact joined review query, fixture and observed plan. This does not establish the order of StoreEditRequest relative to the other joined rows, a universal order across PostgreSQL plans, or the absence of another wait-for cycle.

The current Store-side service source uses Store-first prefixes in `submit_store_edit_request`, `add_store_member`, `reactivate_store_member` and `transfer_store_ownership`. Membership role update/deactivation also lock Store before membership and do not explicitly lock the target User. The important unresolved counterparty is Checkout: `orders.views.order_create` inserts optional UserAddress and Order references before VendorOrder references Store in one atomic block. E1 verifies the relevant UserAddress→User, Order→User and VendorOrder→Store FKs are DEFERRABLE INITIALLY DEFERRED, but neither trigger metadata nor source insert order proves the order of deferred RI checks at COMMIT. If Checkout holds KEY SHARE on User N while waiting on Store S, it creates the reverse prefix against the bounded A5 Store-before-User review observation and may also interact with Store-first membership services. This remains conditional and unobserved.

**Architecture disposition:** O1 remains OPEN / EVIDENCE-FIRST; C2 Checkout deferred-check ordering remains OPEN. The existing LOG-865 A4 ordering observation is the next material evidence step and requires separate owner authorization. No ORM `of=("self",)` change, lock-strength change or concurrency test is authorized by this source audit. Full source record: [LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md](LOG-882_O1_WRITER_LOCK_ORDER_RECONCILIATION.md). No code, SQL, test, Django command, workflow or production database action was executed.


## LOG-883 — A4 evidence preparation boundary (2026-12-08)

The Product Owner authorized exactly the two A4 Checkout variants, with and without the optional saved-address insert. A manual-only workflow and harness are prepared on `cloud/log-883-a4-checkout-observation`; no application model, migration, service or query is changed. The harness invokes the actual Checkout view on a job-local PostgreSQL 18/PostGIS disposable database, verifies the three deferred C2 FKs, observes the request's COMMIT wait behind a Store holder, and probes the same buyer User with NOWAIT. It does not construct a deadlock cycle.

No PR merge, Python syntax check, Django command, SQL experiment, test or workflow dispatch has occurred; the connected GitHub integration exposes no `workflow_dispatch` operation. Therefore no runtime inference is available. After review/merge and a manual one-time dispatch on `main`, the result must be interpreted only for the exact source commit, fixture and plan. A NOWAIT result does not by itself establish a deadlock. O1/C2 remain OPEN until the runtime artifact is independently audited. Full record: [LOG-883_A4_EXECUTION_HARNESS.md](LOG-883_A4_EXECUTION_HARNESS.md).


## LOG-916 — Post-LOG-915 Order / VendorOrder / Store lock-graph status

The bounded source audit at [LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md](LOG-916_POST_LOG915_ORDER_STORE_LOCK_GRAPH_AUDIT.md) found no new closed Order/VendorOrder/Store wait cycle in the reviewed paths. Checkout creates new Order/VendorOrder rows after ascending-PK Store locks; existing order-first operations lock existing Order → VendorOrder → Store. Store deletion serializes on Store and rejects Stores with VendorOrder history. This does not constitute runtime deadlock proof, complete writer inventory, closure of the prior Store/User candidate, or Physical Design Freeze. Runtime qualification remains owner-controlled.


## LOG-917 — Manual-only lifecycle workflow policy

The LOG-915 PostgreSQL workflow's automatic `push` / `pull_request` triggers conflicted with the binding `AGENTS.md` / LOG-857 manual-only policy. LOG-917 retains `workflow_dispatch` only. Historical PR-triggered run [49089174005](https://github.com/reza-7367/LOGISTICS/actions/runs/49089174005) remains exact-commit evidence; its Store/delete concurrency tests cover the helper-level interleaving, not a real Checkout view wait graph or production configuration. Full record: [LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md](LOG-917_LOG915_WORKFLOW_POLICY_RECONCILIATION.md).


## LOG-939 — Owner-approved PO-1 Store eligibility admission policy (2026-12-19)

Mission Planning consumes Store eligibility only through the Store-owned closed typed contract and accepts only its one explicit positive eligibility result. Logistics must not infer eligibility from Store internals (`is_active`, `lifecycle_status`, membership, hours, or combinations of facts). All ordinary non-positive or non-acceptable results are non-audited business conflicts; unavailable/unclassified source failures abort the outer transaction without audit and map to InfrastructureFailure/503.

Store eligibility and LOG-929 readiness are independent gates; both must be positive. The observation is point-in-time and does not replace downstream Pickup/Handover checks. The exact source value/port contract is an external integration prerequisite, not a Stores implementation task. LOG-941-D1 resolves evidence persistence: the positive observation is stored once on `MissionPlanningRecord`, not duplicated in `MissionPlanningEvidence`; D-8 remains unchanged. See [LOG-939](LOG-939_PO1_STORE_ELIGIBILITY_ADMISSION_POLICY.md). No implementation authorization is implied.


## PO-2 — VendorOrder operational-state admission policy (owner-approved, 2026-12-19)

**PO-2 is RESOLVED / OWNER-APPROVED as a Logistics policy only.** Mission Planning accepts only `processing`, and only when the consumed Orders contract guarantees that it means the Store has accepted the order and preparation has begun, before dispatch. `pending`, `shipped`, `completed`, `cancelled`, and ordinary unknown/missing/invalid/non-positive results are non-audited admission conflicts (409).

The state name alone is not sufficient. If the Orders contract cannot guarantee the required semantics, Logistics must fail closed; it must not infer acceptance from timestamps, labels, or Orders internals. The required typed VendorOrder operational-state source must be read-only, non-locking, same-connection/same-isolation and satisfy AR-2. The existing locking fulfillment authorization port is not a substitute and must not be called after phase B locks.

Source unavailable or unclassified errors abort the complete WP-D outer transaction, write no audit, and map to 503. This is a point-in-time observation; Pickup/Handover controls remain independent. No Orders work or implementation authorization is implied.

Authoritative policy: [LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md](LOG-940_PO2_VENDOR_ORDER_OPERATIONAL_STATE_ADMISSION_POLICY.md). PO-2 policy is closed; the exact Orders-owned source contract and non-locking port remain external integration prerequisites.
