> **CURRENT INTEGRATION / SOURCE STATUS — LOG-926 (2026-12-15):** The current repository contains the Orders fulfillment authorization read port, Outbox/Inbox, Logistics adapter, synchronous consumer and bounded revocation recovery. Logistics consumes source-owned Orders, Stores, Accounts and Geo facts; it must not create shadow authorities or redesign those domains. End-to-end publisher/worker activation is not demonstrated; Courier Eligibility provider configuration is absent; the HTTP surface is limited to Offer list/create and acceptance; final recipient DeliveryProof and exact-generation Orders completion acknowledgement are missing. Identity/OTP and Notification remain shared-owner/provider dependencies, not Logistics-local services. This overlay supersedes the older LOG-857 status paragraph below while preserving all historical contract clauses. See LOG-926 audit and LOG-925 source/authority preflight.

---

> **HISTORICAL IMPLEMENTATION / CONTRACT CHECKPOINT — 2026-12-03 / LOG-857 (current source/status is reconciled by LOG-926):** LOG-857 introduces no new API, event, schema or cross-domain ownership contract. LOG-815 remains the latest explicit MediaAssets placement decision for private Custody evidence photos; LOG-784 Recipient/DeliveryProof policy remains binding, while Identity/OTP and Notification source contracts are not qualified. The normal Inbox consumer's A0-I contract uses the Orders-owned locking read port; Recovery and Courier reconciliation still require exact event/Authorization serialization as recorded in LOG-857. LOG-856 Orders lock-target corrections are merged and do not transfer Orders ownership to Logistics. No contract or Physical Design Freeze is granted by this checkpoint; Implementation Authorization remains NO-GO for gated work.

 > **Contract boundary:** the logical contracts in this document do not constitute a binding cross-domain release. Effective shared contract version/date remains unset until authoritative source acceptance and the explicit release gate are satisfied.



## 103. V1 Measurement, Package Observation & Freight Command Contracts (01.75, 2026-11-27)

**Accepted logical Port contract under LOG-451. These are operation semantics, not published API schemas or implemented endpoints.**

### 103.1 Local unit and policy resolution
- ResolveLocalUnit(unit_code, requested_revision?) returns a Logistics-owned immutable UnitDefinitionRevision, dimension, exact rational canonical conversion and content hash.
- ResolveQuantityPolicy(field_code, requested_revision?) returns the immutable policy revision bound to that semantic field and dimension/COUNT behavior.
- A caller may select a published local revision but cannot submit or override its conversion formula, dimension or numeric policy.
- External unit mappings are optional source metadata. Import validates and maps to a local revision; runtime calculation never requires the provider.

### 103.2 Product declaration
PublishProductPhysicalProfile accepts a typed product/source reference, source revision/hash, declared mass and dimensions with local unit/policy revisions, and optional explicit ProductPackageConfiguration. The operation is idempotent by stable source/profile revision identity. A changed declaration creates a new revision. It does not mutate PackageMeasurement or an accepted ShipmentPhysicalSnapshot.

### 103.3 Actual package measurement
RecordPackageMeasurement accepts package/handling-unit identity, gross/tare/net mass observations, length/width/height, local unit and policy revisions, measured_at, method, actor, optional instrument/calibration reference and evidence. MANUAL is always supported. DEVICE input is validated under the same domain rules and is not inherently trusted.

ReconcilePackageMeasurement creates a new immutable observation and explicit supersession link. It cannot edit or delete the earlier observation. Missing/invalid provenance, incompatible units, invalid numeric values or failed gross/net/tare rules are rejected.

### 103.4 Shipment snapshot
CreateShipmentPhysicalSnapshot pins all selected profile, package configuration, measurement, unit revision and policy revision identities/hashes. It must not resolve "latest" again during later freight calculation. A changed source or observation requires a new snapshot identity; accepted snapshots are immutable.

### 103.5 Freight rule and calculation
PublishFreightRuleRevision creates an immutable carrier/service/contract rule with explicit volumetric divisor/basis, chargeable-weight selection, quantization/rounding and limits. CalculateFreight requires an accepted ShipmentPhysicalSnapshot and exact FreightRuleRevision. Same pinned inputs and calculation implementation version yield the same physical/tariff outputs.

RecalculateFreight creates a new FreightCalculation with a new operation identity and explicit reason. It never overwrites an accepted calculation or an accepted quote. Currency, monetary amount, tax, invoice and payment operations are not accepted by this contract.

### 103.6 Errors, idempotency and evidence
Stable rejection classes include UNKNOWN_UNIT_REVISION, UNKNOWN_POLICY_REVISION, DIMENSION_MISMATCH, UNIT_NOT_PUBLISHED, NON_EXACT_CONVERSION, QUANTITY_OUT_OF_RANGE, INVALID_PACKAGE_MEASUREMENT, GROSS_NET_TARE_MISMATCH, MISSING_REQUIRED_EVIDENCE, STALE_SOURCE_REVISION, SNAPSHOT_IMMUTABLE, FREIGHT_RULE_NOT_APPLICABLE and CALCULATION_INPUT_MISMATCH.

Commands use stable operation_id and owner-local IdempotencyRecord. Same operation/hash replays the prior result; changed semantic inputs under the same operation_id conflict. Source event consumers use InboxReceipt and invoke the same owner command. Audit/outbox writes are atomic with the owning fact.

No endpoint, serializer, schema registry, device adapter, SQL, DDL, Migration or test was implemented. All measurement/freight proofs remain NOT RUN.


## 104. Quantity Policy Resolution & Exact Numeric Envelope (01.76, 2026-11-27)

**Accepted semantic contract under LOG-452. No wire schema or serializer is implemented.**

### 104.1 Quantity envelope
A quantity-bearing input identifies:
- closed policy code and immutable policy revision;
- exact source coefficient and explicit decimal scale;
- Logistics-owned UnitDefinition identity/revision for MASS/LENGTH/VOLUME, or explicit COUNT semantic code;
- source issuer/revision/hash when source-authorized;
- optional exact normalized rational numerator/denominator and target local unit revision, only where the command requires normalization.

The source representation remains authoritative for source fidelity. Normalized values are derived evidence and cannot overwrite it.

### 104.2 Canonical decimal boundary
The future wire grammar must accept a finite base-10 coefficient/scale representation only. It must reject NaN, Infinity, locale separators, ambiguous exponent syntax, whitespace-padded values, malformed signs and fractional COUNT. The exact lexical grammar and coefficient digit ceiling remain OPEN until interoperability and storage evidence are reviewed.

### 104.3 Exact conversion and rounding
- Unit conversion resolves the immutable local revision and performs rational arithmetic.
- No float, approximate conversion or implicit rounding is allowed.
- If exact rational output cannot fit the field's approved representation, retain rational form or reject.
- Freight quantization is applied only by the pinned FreightRuleRevision at its explicit named stage; it cannot mutate actual or volumetric source facts.
- A changed policy revision, source coefficient/scale, unit revision, conversion snapshot, rule revision or calculation implementation version changes semantic request identity.

### 104.4 Policy lookup and fail-closed behavior
Unknown policy code/revision, dimension mismatch, unsupported or unpublished unit, invalid sign, fractional COUNT, missing required source, failed gross/net/tare relation or overflow returns a stable domain rejection. No default/global policy is inferred.

### 104.5 Evidence
GV76-01..GV76-16 in Data Model §124.4 are normative arithmetic fixtures for future tests, not executed results. Business numeric bounds and storage envelope remain OPEN.


## 105. Operational Scenario Evidence Intake Contract (01.77, 2026-11-27)

**Logical evidence contract under LOG-453; no API schema, endpoint, serializer or evidence repository is implemented.**

### 105.1 Evidence intake record
A candidate operational bound or policy revision must be submitted with:
- evidence_id, scenario_id and field/policy code;
- source_kind (OBSERVED_SAMPLE, CONTRACTUAL_LIMIT, INSTRUMENT_SPECIFICATION, BUSINESS_APPROVAL or TECHNICAL_CONSTRAINT);
- source issuer/owner, source document or record identity, content hash and effective/collection date;
- exact coefficient, explicit scale and local unit revision;
- sample coverage and observed minimum/maximum when the source is a sample;
- smallest meaningful increment, device resolution and uncertainty as separate attributes when applicable;
- carrier, service and contract revision when the evidence is carrier-scoped;
- proposed interpretation, exceptions, reviewer and disposition.

### 105.2 Evidence classification and precedence
Evidence classes are not interchangeable. An observed sample describes what was seen; a contract/instrument specification describes a documented external limit; a business approval establishes an intended V1 acceptance boundary; a technical constraint describes representational capacity. Conflicts are retained and escalated to the accountable owner rather than silently selecting the most permissive value.

### 105.3 Scenario execution records
A future scenario run references immutable input identities, selected ProductPhysicalProfile/PackageMeasurement/ShipmentPhysicalSnapshot revisions, unit and policy revisions, carrier/service FreightRuleRevision, expected outcome and observed outcome. Test fixtures must be explicitly marked synthetic; they cannot be presented as merchant or carrier evidence.

### 105.4 Change and provenance
Evidence corrections append a superseding evidence record with reason; they do not rewrite prior decisions or accepted physical facts. A policy revision references the evidence set and reviewer disposition that justified it. Reproducibility requires pinning evidence, policy, unit and rule revisions.

### 105.5 Fail-closed and privacy boundaries
Missing mandatory evidence, unverifiable source identity, expired/inapplicable carrier contract, unpublished unit/policy revision or conflicting unresolved evidence blocks numeric closure. Operational evidence must be minimized and anonymized; customer names, addresses, phone numbers and unrelated personal data are not required for quantity-policy calibration.

No external evidence was received in Session 01.77. No executable tests, CI, schema, endpoint or Migration were run or created.


## 106. Evidence Dossier Intake, Verification & Approval Contract (01.78, 2026-11-27)

**Logical workflow contract under LOG-454; not an implemented endpoint or wire schema.**

### 106.1 Commands / operations
- **OpenEvidenceDossier** creates a scoped dossier for one or more explicitly related field/scenario questions and assigns business owner, evidence steward and technical reviewer.
- **AttachEvidenceRecord** appends an immutable source record with source class, source identity/hash, issuer, revision/date, exact value/unit, scope and provenance.
- **QualifyEvidence** records Q0–Q3 disposition, applicability review, coverage, limitations and reviewer identity. It cannot promote evidence by changing a label without satisfying the class criteria.
- **RecordConflict** appends conflicting claims and their scope/revision; it never overwrites the earlier claim.
- **ResolveConflict** records the evidence-based rationale, authority/scope decision and accountable reviewer. Unresolved conflict blocks numeric closure.
- **ProposeQuantityPolicyRevision** binds a field-specific candidate to exact dossier/evidence revisions and proposed boundary/overflow semantics.
- **ApproveQuantityPolicyRevision** requires Q3 evidence, technical validation and explicit approval by the accountable business owner. Approval scope and effective period are mandatory.
- **SupersedeEvidence/Dossier/Policy** appends a successor with reason; accepted history remains immutable.

### 106.2 Idempotency and audit
Every command has stable operation_id, actor/role, timestamp, target revision and canonical request hash. Same operation/hash replays the original outcome; changed semantic content conflicts. Dossier status transitions and approval decisions are audited. Evidence attachment and audit/outbox events must be atomic when implemented.

### 106.3 Fail-closed conditions
Reject or hold for review when source identity/hash is absent or unverifiable, issuer authority is unclear, source is expired/out of scope, unit revision is unknown, sample coverage is materially biased/undocumented, repeated readings are misrepresented as independent samples, instrument resolution is conflated with accuracy, carrier scope is generalized, conflicts remain unresolved, or required business/technical approval is absent.

### 106.4 Approval separation
Evidence steward verifies provenance and completeness; technical reviewer validates semantics, exact arithmetic and storage safety; accountable business owner approves the operational boundary. No single automated source or technical reviewer may silently create a business acceptance limit.

### 106.5 Privacy and retention
The intake contract carries only anonymized/minimized operational facts. Personal delivery/customer identifiers and payment data are excluded. Source references may point to access-controlled originals; hashes establish integrity, not authenticity by themselves. Retention and deletion obligations must be agreed with the data owner before production intake.

No external evidence or dossier execution was performed in Session 01.78. No endpoint, serializer, schema, SQL/DDL, Migration, executable test or CI run was created.


## 107. Evidence Dossier Collection Pack Contract (Session 01.79)

**Documentation workflow only; no executable endpoint, serializer, wire schema or repository implementation is created.**

The controlled blank pack is `EVIDENCE_DOSSIER_TEMPLATE.md`. A dossier intake must capture: (a) scope and accountable roles; (b) source identity, issuer, revision, dates, verification route and integrity hash; (c) exact raw claim/value/scale/unit revision and claim class; (d) sampling frame, strata, independent entities, repeated readings, exclusions, missingness, outliers and bias; (e) anonymized observation facts; (f) instrument resolution separately from accuracy/uncertainty/calibration; (g) carrier/service/contract/jurisdiction/effective revision; (h) conflicts and their disposition; (i) scenario coverage; (j) Q0–Q3 review and separate steward/technical/business decisions; and (k) privacy, rejection, supersession and final disposition.

The pack is a human-operable collection standard. Blank or unknown fields remain OPEN. A content hash does not authenticate an issuer. Synthetic fixtures are not field evidence. Repeated readings do not inflate independent sample counts. Unresolved material conflicts or missing Q3/business/technical approval block numeric closure. No sample-size threshold, numeric bound, carrier constant, precision/scale, storage tuple or API contract is approved.

No real evidence was collected or verified and no executable tests or CI were run in Session 01.79.


## 108. Evidence Acquisition Workflow Contract (Session 01.80)

**Planning and governance contract only; no external integration, outreach automation, endpoint or ingestion adapter is implemented.**

The controlled acquisition plan is `EVIDENCE_ACQUISITION_PLAN.md`. Each source acquisition is tracked by a stable acquisition ID, scenario scope, source-owner role, candidate source, requested evidence, permission status, contact status, expected period, dossier reference and blocker/next action. Status must distinguish DISCOVERED, CONTACTED, AUTHORIZED, DECLINED, UNAVAILABLE and VERIFIED; none implies Q3 by itself.

Collection may begin only after source authority, permitted purpose, data minimization, transfer channel, retention and sampling protocol are established. Carrier material must be issuer/service/jurisdiction/contract/revision/effective-period scoped. Instrument evidence separates resolution, accuracy/uncertainty and calibration. Merchant observations distinguish declared profiles from actual package measurements and preserve remeasurement lineage.

No source has been contacted or verified in Session 01.80. No credentials, private portal access, confidential contract or personal dataset is ingested by this plan.


## 109. Evidence Source Request / Intake Contract (Session 01.81)

**Human-operable governance contract only; no executable endpoint, serializer, wire schema, ingestion adapter or external integration is created.**

The controlled artifact `EVIDENCE_SOURCE_REQUEST_PACK.md` defines request and intake semantics for future evidence acquisition.

A source request must identify the requested claim/scenario, source-owner role, permitted purpose, requested evidence, minimization rules and authorization conditions. A received artifact must retain provenance and applicability context. Merchant observations preserve raw lexical values and original units; remeasurement is linked to prior observations with explicit supersession reason. Carrier evidence is scoped to issuer, service, jurisdiction, contract/revision and effective period. Instrument evidence separates resolution, accuracy/uncertainty and calibration/verification.

The source lifecycle is explicit and does not imply qualification. Q2/Q3 qualification remains governed by LOG-454/455 and requires the applicable review and disposition gates.

The first-pilot gate blocks collection until an authorized source, responsible roles, controlled transfer, scope, retention rule, minimum request and corresponding dossier are established.

No numeric parameter, storage tuple, API contract, credential, endpoint or adapter is approved. No external source was contacted or verified in Session 01.81.


## 110. Evidence-to-Policy Closure Contract (Session 01.82)

**Governance contract only; no executable API, serializer, wire schema or storage implementation is created.**

A future policy closure must be traceable from a qualified evidence claim to a candidate policy, technical review, accountable business approval and storage proof. Evidence classes must remain distinguishable: observed, contractual, instrument, business, technical and derived.

Carrier rules remain service/contract/revision/effective-period scoped. Instrument resolution remains separate from accuracy/uncertainty. Derived values cannot masquerade as independent evidence. Material conflicts block closure until resolved or explicitly scoped.

The closure sequence is intentionally one-way for decision provenance: evidence first, policy second, storage proof third. A database type or preselected storage envelope cannot be used to manufacture an operational limit.

No numeric parameter, API contract, endpoint, adapter, credential or storage tuple is approved by this contract.


---

## §111 — Policy Provenance & Implementation Contract (LOG-459)

هر قرارداد اجرایی آینده که policy-bearing quantity یا physical rule را منتقل یا enforce کند باید بتواند provenance آن rule را تا Policy Revision دنبال کند.

### Contract requirements
- Policy Revision identifier باید در metadata/contract documentation قابل ردیابی باشد.
- Scope، effective revision و supersession باید صریح باشند.
- implementation requirement نباید numeric/business rule جدیدی خارج از Policy Revision وارد کند.
- serialization باید lexical/value semantics مصوب را حفظ کند.
- replay/idempotency behavior در صورت وابستگی به policy باید با همان revision قابل بازسازی باشد.
- تغییر carrier/service/instrument/business policy باید successor revision و در صورت لزوم successor contract behavior ایجاد کند.

### Boundary
این قرارداد هیچ API schema، endpoint، OpenAPI artifact، field width یا numeric value را هنوز تصویب نمی‌کند. این موارد پس از evidence-backed policy closure و storage proof تعیین خواهند شد.

---

## §112 — Pilot Evidence Intake Contract (LOG-460)

هر future evidence intake contract باید Pilot ID، source authority reference، scope، permitted-use، transfer route، dossier reference، request-pack revision و current state را قابل ردیابی کند.

برای physical observations، raw value، original unit و lexical representation نباید با normalized value جایگزین شوند. Derived values باید lineage به raw fact و unit revision داشته باشند.

Q-level باید از state collection جدا باشد؛ RECEIVED یا AUTHORIZED به‌تنهایی qualification نیست.

این contract هنوز API schema، endpoint، field width یا numeric value را تصویب نمی‌کند.

## §113 — First Pilot Dossier Execution Contract / LOG-461

### هدف
قرارداد منطقی intake و handoff برای Evidence واقعی، بدون ایجاد endpoint یا serializer اجرایی.

### Operations

1. **OpenDossier** — ایجاد dossier از Pilot Readiness Record.
2. **RegisterArtifact** — ثبت artifact و provenance.
3. **RegisterObservation** — ثبت raw observation با unit/method/lineage.
4. **FormClaim** — ساخت claim scoped از source facts.
5. **QualifyClaim** — تغییر Q-level فقط با evidence/review لازم.
6. **RecordConflict** — ثبت conflict بدون حذف source facts.
7. **ProposePolicyRevision** — mapping از qualified claim به candidate policy.
8. **RecordDisposition** — ثبت technical/business disposition.
9. **CloseDossier** — بستن dossier فقط پس از disposition کامل؛ این operation policy closure محسوب نمی‌شود.

### Contract invariants
- raw fact immutable in meaning و قابل trace است؛ correction/supersession باید append-only lineage داشته باشد.
- normalized/derived values بدون reference به source fact معتبر نیستند.
- idempotency و audit برای اجرای واقعی باید در implementation requirement بعدی مشخص شوند؛ این سند به‌تنهایی persistence design تعیین نمی‌کند.
- Q-level change باید actor، basis و review state قابل trace داشته باشد.
- conflict-open باید fail-closed نسبت به policy closure باشد.
- هیچ integration contract اجازه عبور از evidence به schema/implementation بدون Policy Revision نمی‌دهد.

### وضعیت
این قرارداد logical است؛ endpoint، serializer، message schema، database constraint یا adapter هنوز ایجاد نشده است.


## §114 — Physical Design Readiness and Integration Gates / LOG-462

Integration design در این مرحله فقط در سطح logical operation و ownership boundary پیش می‌رود.

### Structurally-ready
- مالکیت مستقل Logistics و تفکیک domain facts؛
- traceability از raw facts به claim/policy revision؛
- append-only correction/supersession semantics؛
- جداسازی technical review از business approval.

### Gated
- authentication/trust boundary و actor identity؛
- event delivery guarantees، retries و idempotency؛
- API/message versioning و consumer compatibility؛
- transaction boundaries و cross-service consistency؛
- audit integrity، retention و privacy enforcement.

هیچ endpoint، event schema، serializer، adapter یا delivery guarantee صرفاً از این readiness classification استنتاج نمی‌شود. قبل از implementation، هر contract باید consumer، trust boundary، failure semantics و proof obligations مشخص داشته باشد.


## §115 — Fact Lifecycle and Provenance Contract / LOG-463

### Logical operations
- RecordSourceArtifact / ReviewArtifact
- RecordObservation / ReviewObservation
- CreateDerivedFact / ReproduceDerivedFact
- SubmitDeclaration / ValidateDeclaration
- CaptureShipmentSnapshot
- CalculateFreight / ReRateFreight
- Correct / Supersede / Withdraw / Reject
- RecordReviewDisposition

این نام‌ها قرارداد معنایی هستند، نه endpoint یا command API مصوب.

### Mandatory invariants
- correction و remeasurement، رکورد successor مستقل می‌سازند؛ overwrite خاموش ممنوع است.
- Derived Fact، inputها و transformation revision را ارجاع می‌دهد.
- Shipment Snapshot immutable و Freight Calculation به Snapshot و rule revision دقیق وابسته است.
- هر transition باید actor/system principal، authority context، reason و prior/resulting state قابل audit داشته باشد.
- ambiguous selection، missing provenance یا scope mismatch باید برای عملیات حساس fail-closed باشد.
- عملیات retry/concurrency تا تعیین idempotency و transaction contract قابل پیاده‌سازی نیست.

### Deferred
Authentication، API/event envelope، delivery semantics، idempotency key، transaction boundary، persistence و audit tamper-evidence هنوز تعیین نشده‌اند. این بخش هیچ endpoint، serializer، adapter یا database contract ایجاد نمی‌کند.


---

## §116 — State Transition and Approval Contract / LOG-464

### Logical command intent
- RequestArtifactReceipt / ReviewArtifactIntake / VerifyArtifact
- RecordObservation / ReviewObservation / SupersedeObservation
- ProposeDerivedFact / ReproduceDerivedFact / ReviewDerivedFact
- SubmitDeclaration / ValidateDeclaration / WithdrawDeclaration
- CaptureShipmentSnapshot / RecordSnapshotConsumption
- RequestFreightCalculation / AcceptFreightCalculation / ReRateFreight
- SubmitClaim / QualifyClaim / RejectClaim
- ProposePolicyRevision / RecordTechnicalReview / RecordBusinessApproval / ProveStorage / ClosePolicy
- RequestReview / RecordReviewDisposition / ReopenReview

این نام‌ها صرفاً intentهای معنایی‌اند؛ endpoint، message schema یا command API مصوب نیستند.

### Mandatory contract invariants
- هر command باید expected prior state، initiating principal/authority، reason، scope و required provenance/review refs داشته باشد.
- commandهای حساس باید fail-closed باشند اگر actor، scope، provenance، reviewer یا current revision مبهم/نامعتبر است.
- operational transition، evidence qualification، technical review و business approval جدا هستند.
- هر correction/supersession نتیجه successor و lineage دارد؛ source facts و prior dispositions overwrite نمی‌شوند.
- system-triggered operation باید initiating authority را حفظ کند.
- concurrent duplicate/conflicting commands نباید به silent last-writer-wins یا دو successor ناسازگار منجر شوند.

### Deferred
Authentication/authorization، delegation، API/event envelope، delivery guarantees، idempotency keys، transaction boundaries، isolation/locking، audit tamper-evidence، retry/compensation و external side effects تا LOG-465 و platform proof باز می‌مانند. LOG-464 هیچ endpoint، serializer، adapter یا database contract ایجاد نمی‌کند.


---

## §117 — Cross-Domain Transaction & Concurrency Contract / LOG-465

### Required logical contract per operation
هر cross-domain operation باید intent، initiator/authority، exact scope/revision، participant owners، preconditions، success predicate، intermediate outcomes، duplicate semantics، ordering dependencies، failure semantics، recovery authority، audit lineage، privacy/retention و version compatibility را تعریف کند.

### Required invariants
- participant acknowledgement به operation و revision دقیق bind است.
- participant local commit، global completion محسوب نمی‌شود.
- timeout یا missing response به‌تنهایی failure یا success نیست؛ unknown outcome حفظ می‌شود.
- duplicate/retry و out-of-order messages نباید اثر تکراری یا lifecycle regression بسازند.
- compensation توسط owner دامنه مربوطه مجاز می‌شود و یک action جدید است.
- Logistics مجاز نیست Inventory، Order، Carrier یا Finance facts را بدون authority/acknowledgement همان دامنه ادعا کند.
- H-A، حداکثر یک FacilityHold فعال به ازای CustodyUnit، در هر coordination path باید حفظ شود.

### Deferred
Message/API schema، delivery guarantees، operation identity implementation، idempotency، transaction scope، Saga/outbox/inbox، isolation/locking، timeout/retry، reconciliation scheduling و compensation protocol هنوز OPEN هستند. این قرارداد هیچ endpoint، event schema یا adapter مصوبی ایجاد نمی‌کند.


---

## §118 — Custody / FacilityHold Operation Contract / LOG-466

### Logical intents
- EstablishOrActivateFacilityHold
- AddHoldCause
- ResolveHoldCause
- ContestHoldCause
- WithdrawOrSupersedeHoldCause
- RequestFacilityHoldRelease
- RecordFacilityHoldReleaseDisposition
- ReconcileFacilityHoldInvariant

این نام‌ها intent معنایی‌اند، نه API یا command schema مصوب.

### Required invariants
- هر intent به CustodyUnit و cause/hold identity دقیق و authority context متصل است.
- H-A در تمام interleavings حفظ می‌شود: حداکثر یک active FacilityHold به ازای هر CustodyUnit.
- افزودن cause به Hold فعال، Hold دوم ایجاد نمی‌کند.
- resolution فقط cause هدف را تغییر می‌دهد.
- release تا رفع همه blocking causeهای قابل‌اعمال مجاز نیست.
- duplicate/retry، add-vs-release race و repair-vs-live-processing باید outcome صریح و auditپذیر داشته باشند.
- movement/dispatch compatibility با active Hold هنوز نیازمند business disposition است؛ universal ban یا override فرض نمی‌شود.

### Deferred
Cause identity/equivalence، reason taxonomy، authority mapping، release approval، emergency exception، operation compatibility، request identity، idempotency، transaction/locking و schema همچنان OPEN هستند.


---

## §119 — Fulfillment-to-Shipment Integration Proof Contract / LOG-467

### Logical interaction intents
- SubmitFulfillmentIntent
- RequestInventoryDecision
- RecordInventoryDecision
- AuthorizeShipmentPreparation
- AssembleShipment
- CaptureShipmentSnapshot
- RequestDispatchOrCustodyProgression
- RecordOrderAmendmentOrCancellation
- ReconcileFulfillmentShipmentOutcome

These are semantic intents only, not approved endpoints or event names.

### Required contract invariants
- Order owner confirms fulfillment intent and exact order/line revision.
- Inventory owner confirms reservation/eligibility for exact scope; request dispatch is not acceptance.
- Logistics creates shipment only from eligible, coherent Order and Inventory references.
- Partial/unknown/rejected outcomes remain distinct and cannot be promoted to full success.
- Duplicate/retry and stale/out-of-order responses cannot create duplicate shipment/reservation effects or regress state.
- Snapshot references exact source revisions and is immutable.
- Cancellation, Inventory release and compensation require the owning domain's authority/acknowledgement.
- Shipment/dispatch/carrier delivery/Order completion/Finance posting are separate facts.

### Deferred
Participant API/message schema, operation identity/idempotency, partial reservation, expiry, cancellation cutoff, success predicate, transaction/coordination, retry and delivery guarantees remain OPEN.


---

## §120 — Order / Inventory / Logistics Contract Gap Register / LOG-468

مرجع تفصیلی: `ORDER_INVENTORY_LOGISTICS_CONTRACT_GAP_AUDIT.md`.

### Participant boundaries
- Order owns fulfillment intent, order/line revisions, amendment/cancellation and Order completion.
- Inventory owns reservation, eligibility, expiry/revalidation and release.
- Logistics owns shipment, handling-unit, snapshot, dispatch and custody.
- Carrier owns carrier acceptance/tracking/delivery assertions.
- Courier Finance داخل Logistics مالک دفتر عملیاتی و وضعیت پرداخت پیک است؛ Accounting فروشگاه‌ها خارج از این مرز است. Payment rail فقط اجرای انتقال وجه را انجام می‌دهد.

### Required acknowledgement semantics
1. Intent receipt is not acceptance; acceptance is not completion.
2. Reservation request is not reservation; release request is not release.
3. Acknowledgement binds exact operation, revision and scope and identifies the authoritative participant.
4. Partial, rejected, pending, unknown and completed remain distinct.
5. Timeout/missing response is unknown; stale/late responses cannot regress newer state.
6. Logistics reports only Logistics facts; Carrier acceptance/delivery and Order completion require their respective owners.
7. Compensation/reconciliation are explicit owner-authorized operations with lineage.

### Gap severity
CG-01..CG-20 are tracked in the audit. Blockers before broad implementation authorization: CG-01..CG-08, CG-12, CG-13, CG-16 and CG-17. Other gaps remain high risk and must be dispositioned for the applicable scope.

### Freeze gate
No participant contract is accepted until accountable owners and independent technical reviewers are identified and each applicable clause has explicit accept/reject/scope disposition. Silence is not approval. No API/event/message schema, transport, delivery guarantee, idempotency format, transaction, retry, timeout, TTL or storage mechanism is selected.

---

## §121 — Participant Contract Review and Decision Protocol / LOG-469

مرجع تفصیلی: `PARTICIPANT_CONTRACT_REVIEW_DECISION_PACK.md`.

### Review protocol
1. Identify authorized business owner and independent technical reviewer per participant.
2. Confirm authority and scope before accepting any response.
3. Review exact clauses and applicable scenarios.
4. Record explicit clause-level disposition and rationale.
5. Preserve conflicting claims and request owner-authorized resolution.
6. Cross-review shared operations and proof expectations.
7. Submit a separate contract-freeze decision with exact revision/scope.

### Binding review rules
- Silence, receipt, attendance and technical feasibility are not approval.
- NOT-AUTHORIZED respondents cannot approve a clause.
- OUT-OF-SCOPE requires explicit scope and rationale.
- ACCEPT-WITH-CONDITION requires testable conditions and owner.
- Conflict resolution must preserve provenance and decision lineage.
- No owner/contact has been contacted and no response has been received in Session 01.93.

This protocol does not define API/message formats, delivery guarantees, idempotency, retry, timeout, TTL, transactions or persistence.

---

## §122 — Cross-Domain Proof Preconditions and Oracles / LOG-470

مرجع: `CROSS_DOMAIN_BEHAVIORAL_PROOF_MATRIX.md`.

1. Expected outcomes از contract پذیرفته‌شده participant می‌آیند، نه convenience implementation.
2. هر response/acknowledgement باید با operation، revision و scope دقیق تطبیق یابد.
3. timeout/missing response = UNKNOWN تا بررسی fact owner؛ نه reject/rollback/success.
4. reservation/release request ≠ authoritative reservation/release.
5. partial، pending، rejected، unknown و completed جدا هستند.
6. Logistics dispatch ≠ Carrier acceptance/delivery؛ shipment ≠ Order completion؛ operational facts ≠ Finance posting.
7. failure injection باید commit boundaryهای واقعی هر participant را مشخص کند.
8. oracle باید authoritative facts، lineage، audit، scope و forbidden side effects را بررسی کند.
9. BLOCKED-CONTRACT و INCONCLUSIVE و NOT-RUN به‌عنوان PASS گزارش نمی‌شوند.
10. promotion به executable test پس از contract approval و implementation authorization انجام می‌شود.

CDP-001..CDP-038 و XFI-01..XFI-12 در سند LOG-470 ثبت شده‌اند. این بخش transport، delivery guarantee، transaction، retry، idempotency یا storage انتخاب نمی‌کند.

---

## §123 — Proof Crosswalk and Contract Dependency Traceability / LOG-471

مرجع: `CANONICAL_PROOF_TRACEABILITY_INDEX.md`.

1. Source proof identifiers remain stable; crosswalk links coverage but does not replace source cases.
2. LOG-465 legacy XDP-01..12 and LOG-470 CDP-001..038 occupy distinct namespaces.
3. Operation, concurrency and failure proofs may overlap intentionally and remain separately traceable.
4. Each proof must link to the applicable CG clause, accountable owner, evidence class and blocker.
5. TG-01..TG-07 identify remaining coverage/contract dependencies; adding a proof case does not close the dependency.
6. Finance-owned consumer idempotency/posting remains outside Logistics proof authority.
7. All proofs remain NOT RUN; no contract freeze or implementation authorization is implied.

## §124 — Contract Dependency Closure and Owner Disposition / LOG-472

مرجع: CONTRACT_DEPENDENCY_CLOSURE_MAP.md.

1. هر CG-01..CG-20 به proof IDs، owner role، acknowledgement، evidence class، minimum artifact و blocker نگاشت می‌شود.
2. owner role به معنی فرد/تیم واقعی یا authority اثبات‌شده نیست.
3. هیچ clause بدون response attributable و disposition صریح owner بسته نمی‌شود.
4. Business approval، technical review، evidence qualification و proof execution مستقل‌اند.
5. Conflict هر دو assertion را حفظ می‌کند؛ timestamp/arrival order برنده تعیین نمی‌کند.
6. Finance posting/replay و Carrier authenticity/delivery proofهای owner-specific خارج از اختیار Logistics باقی می‌مانند.
7. همه CGها OPEN؛ proofها NOT RUN؛ هیچ transport، API، transaction، retry یا idempotency mechanism انتخاب نشده است.


## §125 — Participant Authority Verification and Clause-Bound Disposition / LOG-473

مرجع: `PARTICIPANT_AUTHORITY_VERIFICATION_PROTOCOL.md`.

1. هر participant response باید به respondent identity، represented domain، authority source، permitted action، delegation chain و decision scope قابل ردیابی باشد.
2. authority فقط برای action و scope تأییدشده معتبر است؛ نقش فنی یا سازمانی به‌تنهایی business approval ایجاد نمی‌کند.
3. Information provision، source attestation، technical review، recommendation، business disposition و formal execution جدا هستند.
4. پاسخ باید به clause ID و revision دقیق bind شود؛ پاسخ خارج از scope، ناقص یا فاقد authority قابل اتکا نیست.
5. expiry، revocation، supersession و role/scope change پیش از reliance نیازمند revalidation هستند.
6. اختلاف authority sources وضعیت CONFLICTED ایجاد می‌کند؛ هر دو claim حفظ و reliance متوقف می‌شود.
7. هر participant فقط facts و obligations مالکیت خودش را تأیید می‌کند؛ یک domain نمی‌تواند جایگزین owner domain دیگر شود.
8. Silence، meeting attendance، technical feasibility یا receipt سند، approval محسوب نمی‌شود.
9. authority verification به‌تنهایی evidence qualification، contract closure، proof PASS یا implementation authorization نیست.
10. هیچ IAM/SSO/PKI/signature، API، message envelope، schema، persistence یا enforcement mechanism انتخاب نشده است.

All CG-01..CG-20 remain OPEN; all proof inventories remain NOT RUN; Contract Freeze and Physical Design Freeze remain NOT APPROVED.


## §126 — Clause-Level Authority and Participant Disposition Separation / LOG-474

مرجع: `CONTRACT_GAP_AUTHORITY_DISPOSITION_MATRIX.md`.

1. هر CG-01..CG-20 به actionهای لازم برای fact owner، technical reviewer، consumer و external authority تفکیک شده است.
2. INFO، ATTEST، TECH-REVIEW، RECOMMEND، BUSINESS-DISPOSITION، CONTRACT-EXECUTE، CONSUMER-ACK، SECURITY-REVIEW و EVIDENCE-STEWARD قابل جایگزینی با یکدیگر نیستند.
3. هر participant فقط facts/obligations متعلق به خود را disposition می‌کند؛ consumer acknowledgement، source approval نیست.
4. هر owner disposition به clause revision، respondent authority، action، participant و scope دقیق bind می‌شود.
5. Multi-owner clause فقط پس از تمام dispositionهای مستقل و معتبر قابل closure است؛ missing response یعنی OPEN.
6. Technical PASS business REJECT/DEFER را override نمی‌کند؛ business ACCEPT technical proof failure را PASS نمی‌کند.
7. Conditional acceptance و OUT-OF-SCOPE نیازمند condition/exclusion صریح، bounded و owner-approved هستند.
8. Carrier و Finance authority boundaries محفوظ‌اند؛ Logistics نمی‌تواند handoff را delivery یا evidence را financial posting تعبیر کند.
9. ADM-01..ADM-12 review scenarios هستند و NOT RUN باقی می‌مانند.
10. هیچ API، message schema، identity mechanism، workflow، transaction، persistence یا implementation انتخاب نشده است.

All CG-01..CG-20 remain OPEN; proofs remain NOT RUN; Contract Freeze and Physical Design Freeze remain NOT APPROVED.


## §127 — Contract Closure and Freeze Semantics / LOG-475

مرجع: `CROSS_DOMAIN_CONTRACT_CLOSURE_FREEZE_GATE.md`.

1. Clause, interface, whole-contract freeze candidacy, contract freeze و implementation authorization مراحل مستقل هستند.
2. هر CG فقط پس از exact clause/revision/scope، authority verification، تمام owner dispositions، independent technical review و سایر prerequisites مربوطه بسته می‌شود.
3. Consumer acknowledgement، source-owner approval نیست؛ technical review، business disposition نیست.
4. Missing response، unresolved conflict، expired/revoked authority، scope mismatch یا unresolved condition مانع closure است.
5. هیچ majority یا approval percentage جایگزین تمام required dependencies نمی‌شود.
6. Conditional acceptance فقط پس از resolution قابل closure است، مگر bounded exception/risk صریحاً توسط owner مجاز پذیرفته شده باشد.
7. Contract Freeze فقط exact package/revision/scope را پوشش می‌دهد و implementation، schema، API، pilot یا Physical Design Freeze را مجاز نمی‌کند.
8. Implementation authorization مستقل و پس از evidence/storage/security/concurrency/test/rollback gates لازم است.
9. Reopen/supersession باید lineage قبلی را حفظ کند.
10. CFG-01..CFG-16 future review/proof scenarios هستند؛ NOT RUN.

All CG-01..CG-20 remain OPEN; no interface is freeze-candidate; Contract Freeze and Physical Design Freeze remain NOT APPROVED.


## §128 — Contract Closure, Suspension and Reopening Semantics / LOG-476

مرجع: `CONTRACT_GAP_CLOSURE_REOPENING_PROTOCOL.md`؛ مکمل LOG-475.

1. Authority، evidence qualification، owner disposition، technical review، proof readiness، proof execution و gap closure جداگانه ثبت می‌شوند.
2. هر closure به CG ID، exact clause revision و bounded scope متصل است.
3. Multi-owner clause نیازمند تمام owner dispositions مستقل و معتبر است؛ consumer acknowledgement جای source-owner approval نیست.
4. Conditional acceptance تا verification و owner confirmation شرط، closure ایجاد نمی‌کند.
5. Partial subclause closure parent gap را نمی‌بندد.
6. CLOSED نیازمند authority verification، technical review، evidence qualification where required، conflict resolution، deterministic proof readiness، dependency disposition و independent closure review است.
7. Proof NOT-RUN را نباید PASS یا validated behavior معرفی کرد؛ proof readiness فقط readiness است.
8. Authority revocation، evidence withdrawal، scope change، conflict، dependency reopening یا failed proof می‌تواند suspension/reopening را trigger کند.
9. Historical decision حفظ می‌شود؛ successor disposition و impact analysis رکورد جدید می‌سازند.
10. Contract Freeze و Physical Design Freeze مستقل و نیازمند تصمیم صریح جداگانه هستند.

All CG-01..CG-20 remain OPEN; all proof cases remain NOT RUN; no contract or implementation is authorized.


## §129 — Canonical Closure State and Freeze-Gate Alignment / LOG-477

1. LOG-476 is canonical for clause/gap closure lifecycle semantics.
2. LOG-475 CLAUSE-CLOSED is a freeze-gate synonym for LOG-476 CLOSED only.
3. CLOSURE-PENDING is not closed and cannot satisfy a closed dependency.
4. SUSPENDED, CONFLICTED, REOPENED, SUPERSEDED and OUT-OF-SCOPE-CLOSED are not positive closure states.
5. Conditional acceptance is not closure; blocking conditions require evidence-backed discharge by the authorized owner.
6. A non-blocking condition requires explicit bounded owner disposition and independent technical review where required.
7. Safety, ownership and authority conditions are blocking by default; technical convenience cannot waive them.
8. Interface FREEZE-CANDIDATE, CONTRACT-FROZEN, implementation authorization and Physical Design Freeze remain independent gates.
9. CRS-01..CRS-10 are future review cases; NOT RUN.

All CG-01..CG-20 remain OPEN; no clause/interface/contract is frozen.

## §122 — Integrated Product Domain Boundary Crosswalk / LOG-524

مرجع cross-domain ownership map: `PINMARKET_LOGISTICS_DOMAIN_INTEGRATION_BOUNDARY_MATRIX.md`.

این ماتریس نمای واحدی از مرز Orders، Inventory، Logistics، Stores، Accounts/Identity، Geo capability، Accounting/Finance و Carrier ارائه می‌کند. اسناد تفصیلی موجود CG/SCR همچنان canonical هستند و با این crosswalk بسته یا supersede نمی‌شوند. مرز Stores و Accounts در حال حاضر proposed و نیازمند source-backed review و owner disposition است. Geo قابلیت فنی مشترک است و نباید با مالکیت business location اشتباه شود؛ Logistics از قابلیت `geo/` موجود استفاده می‌کند و spatial engine موازی نمی‌سازد.

§122 صرفاً logical boundary crosswalk است. هیچ participant contract، endpoint، event name/schema، transport، delivery guarantee، idempotency، transaction/Saga، FK، migration یا implementation را تصویب نمی‌کند. تمام freeze و implementation gates قبلی پابرجا هستند.



## §123 — Customer-Order Store-to-Customer Integration Boundary / LOG-525

The only current V1 Logistics workflow is customer-order delivery from the originating Store to the customer-requested destination.

### 123.1 Required and proposed participants
- **Orders (primary business integration):** provides an authorized fulfillment-eligible intent bound to exact Order revision and shipment scope, store origin and customer destination; receives Logistics progress and delivery evidence. Orders owns amendments/cancellation and final Order disposition.
- **Stores (proposed required context):** provides authoritative store identity, origin/location revision and pickup-ready/operational context. Exact source contract and freshness/revocation semantics require audit.
- **Accounts/Identity (proposed cross-cutting):** supplies or verifies actor/action/object/scope authorization and revocation semantics; source/security audit required.
- **Geo (shared capability):** Logistics reuses existing shared spatial operations where supported; no parallel engine and no authority inference from geometry.
- **Carrier (external):** accepts or rejects transport booking/handoff and supplies attributable tracking/delivery assertions; unknown outcomes require reconciliation.

### 123.2 Inventory is indirect, not a Logistics dependency
Inventory remains authoritative for stock, reservations, allocations and releases. Logistics has no direct Inventory command/query, ORM relationship or stock mutation requirement under LOG-525. Orders coordinates any Inventory workflow upstream. Logistics receives only the resulting fulfillment-eligible order intent and must not infer stock availability or reservation state.

### 123.3 Explicitly out of scope
Wholesale/wholesaler-to-store transport, replenishment, supplier inbound logistics, inter-store/inter-warehouse transfers and inventory balancing are excluded from current V1. Accounting for shop/wholesaler books is also excluded; previous freight/accounting evidence material is historical pending impact review and formal disposition.

### 123.4 Workflow boundary
Orders establishes the order scope and orchestrates upstream readiness; the authoritative Store/order workflow establishes pickup readiness; Logistics executes physical store-to-customer transport and returns progress/evidence; Orders determines final Order status. Carrier delivery does not automatically complete the Order.

This section does not freeze an endpoint, event, schema, transport, idempotency policy, transaction strategy, FK, migration or implementation. Existing CG/SCR artifacts must be reconciled against LOG-525 under closure governance; none is silently closed.


## §124 — Source-Backed Participant Boundary Correction (LOG-526)

The current source baseline `d8502bf68c841ba0fbc628ef8382f87402906aba` has no installed or present `inventory` Django app. Current stock is `stores.Product.stock`; payment and cancellation stock operations are performed through Orders workflow. Therefore the “Inventory owns stock” wording in earlier conceptual crosswalks is not a current-source fact. For Logistics V1, there is no direct Inventory app integration. Orders coordinates existing stock readiness upstream; Logistics receives an eligible order intent only.

Current source-backed participant classifications:
- Orders: primary business integration; `VendorOrder` is the current store-specific order/consignment-shaped record, but its status lifecycle is not yet a safe carrier custody contract.
- Stores: store identity, origin, opening hours, delivery settings and OWNER/MANAGER/STAFF membership.
- Accounts: User identity and customer UserAddress; Order copies destination fields at checkout.
- Geo: shared `geo/` capability; straight-line provider does not provide road routing or ETA.
- Carrier: external transport participant.
- Catalog/Measurement: conditional only. Current `OrderItem` references `stores.Product`; current package revision does not establish physical mass/dimensions.
- Accounting: out of current V1. Cart is upstream of Order creation. Media Assets has no current proof-of-delivery contract.

**Critical lifecycle collision:** current VendorOrder permits `shipped → cancelled`; cancellation of a paid VendorOrder restores Product stock. The future Logistics handoff contract must separate store preparation/readiness, carrier acceptance/custody transfer, delivery attempt/evidence, cancellation and return-to-store. This section does not decide the replacement state machine or authorize any code/schema change.

Detailed evidence and questions: `PINMARKET_LOGISTICS_CURRENT_SOURCE_BOUNDARY_AUDIT.md`. This is source inspection only; no runtime/database/test/CI execution occurred. No contract is frozen.


## §125 — V1 Scope Precedence for Historical Participant Proofs (LOG-527)

LOG-525 is the accepted current V1 scope: customer orders from the originating Store to the customer destination. Earlier Order/Inventory/Logistics proof specifications and participant matrices (LOG-467/LOG-468/LOG-483/LOG-491 and supporting evidence/trace worksheets) are retained as broader/future-scope artifacts, but are not normative direct Inventory integration contracts for current V1. Orders coordinates any current stock eligibility upstream and issues a fulfillment-eligible customer-order intent to Logistics.

The repository contains separate Inventory architecture documents under `معماری/inventory/`; no executable Inventory Django app is currently installed. This source fact does not cancel the separate Inventory project.

LOG-450's Logistics-owned unit registry/physical measurement core is distinct from a dependency on the product `measurement` app or Catalog. The LOG-481 Accounting freight-evidence and Carrier/Accounting handoff artifacts are outside current V1 integration scope. Accounting for shop/wholesaler books is not a Logistics participant. All historical artifacts remain preserved; this amendment does not silently close any gap or proof obligation.


---

## V1 Orders / Stores Integration Contract — Source-Gap Register (2026-11-28)

این بخش **قرارداد نهایی API نیست**؛ فقط نیازهای قراردادی حاصل از ممیزی source را مشخص می‌کند. مشخصات wire format، endpoint و event schema تا زمان طراحی جداگانه باز هستند.

### Orders → Logistics (نیاز قراردادی)
- انتشار شناسه پایدار Order و VendorOrder و وضعیت پرداخت/آمادگی مجاز.
- snapshot زمان آماده‌سازی تخمینی و revision منبع.
- اعلام آمادگی بخش فروشگاهی برای تحویل به پیک.
- Recipient و مقصد مستقل با قواعد دسترسی.
- پذیرش رویدادهای حمل/تحویل Logistics با idempotency؛ status دستی فروشگاه نباید به‌تنهایی اثبات custody یا delivery محسوب شود.

### Logistics → Orders (نیاز قراردادی)
- رویدادهای Shipment lifecycle و وضعیت تجمیعی بخش فروشگاهی.
- نتیجه تحویل هر Shipment، partial delivery و delivery failure.
- درخواست/نتیجه استثناهای مجاز و تغییر زمان/مقصد با شناسه هم‌بستگی.
- هر پیام نسخه‌دار و idempotent؛ Logistics مالک Order status نیست.

### Stores → Logistics (نیاز قراردادی)
- ساعت کاری و وضعیت دستی پذیرش سفارش با زمان مؤثر.
- زمان پیش‌فرض آماده‌سازی و snapshot آن در سفارش.
- آماده‌بودن بسته و تأیید کاربر مجاز فروشگاه در handoff سه‌مرحله‌ای.
- معرفی پیک اختصاصی فروشگاه در صورت فعال‌سازی؛ معرفی به معنی صلاحیت یا تخصیص خودکار نیست.

### Logistics → Stores / Inventory owner (نیاز قراردادی)
- ثبت رسیدن پیک و درخواست تأیید handoff.
- ثبت تأیید دریافت فروشگاه در مرجوعی.
- اعلام نتیجه بازگشت فیزیکی؛ Logistics هرگز stock قابل‌فروش را مستقیم تغییر نمی‌دهد.

### خطر موجود در baseline
در Orders، لغو VendorOrder پرداخت‌شده از وضعیت shipped مستقیماً `Product.stock` را افزایش می‌دهد. این مسیر باید پیش از اتصال عملیاتی جایگزین گردش برگشت/تعیین تکلیف شود. در baseline مخزن Inventory app وجود ندارد و stock در Stores است.

جزئیات منبع و شکاف‌ها در [گزارش ممیزی Orders/Stores](LOGISTICS_V1_ORDERS_STORES_SOURCE_AUDIT.md) ثبت شده‌اند.


---

## V1 Identity, Notification and Support Contract Gap Register (2026-11-28)

این بخش نیازهای قراردادی است، نه API نهایی.

### Accounts / Identity → Logistics
- typed user ID، active status و نتیجه قابل‌اعتبارسنجی تأیید موبایل.
- OTP با expiry، one-time use، rate-limit، محدودیت تلاش و audit.
- احراز Recipient مهمان برای همان Shipment/Order بدون اجبار به ساخت حساب.
- اطلاعات شخصی حداقلی و فقط در scope مأموریت/سفارش مرتبط.

### Logistics → Notification service
- event type/version، recipient reference، template key و idempotency/deduplication key.
- Notification owner کانال SMS/push/in-app، provider، retry و delivery state است.
- OTP از مسیر سرویس هویت/Notification منتخب؛ کد OTP یا داده حساس نباید در log عمومی ثبت شود.

### Logistics ↔ Support
- ticket reference و typed context IDs برای shipment/mission/courier.
- Support owner status/priority/assignment/attachments/history است؛ Logistics فقط وضعیت ارجاع را در صورت نیاز snapshot می‌کند.

### Baseline gap
در source baseline هیچ Notifications یا Support app وجود ندارد و Accounts OTP ندارد. قبل از طراحی endpoint باید سرویس مالک و قرارداد واقعی آن شناسایی شود. ساخت inbox یا notification sender موازی در Logistics ممنوع است.

شواهد: [ممیزی Accounts، Notifications و Support](LOGISTICS_V1_ACCOUNTS_NOTIFICATIONS_SUPPORT_AUDIT.md).


---

## V1 Geo / Routing / Courier Tracking Contract Gap Register (2026-11-28)

### Geo → Logistics
- WGS84 validation و primitives مکانی مشترک reuse شوند.
- Routing result باید `source`، `distance_km`، `duration_min` و محاسبه‌پذیری/عدم دسترسی provider را مشخص کند.
- straight-line distance از road distance و ETA تفکیک شود؛ duration ناموجود نباید تخمین زده شود.

### Courier client → Logistics Tracking
- courier_id و mission_id معتبر، latitude/longitude، accuracy، device timestamp و server received_at.
- sequence/idempotency، rate limiting، replay protection و authorization برای mission فعال.
- دریافت موقعیت خارج از ماموریت یا از پیک معلق رد شود.

### Logistics → Customer / Recipient
- فقط پیک‌های مربوط به سفارش خود کاربر؛ نمایش mission-scoped location.
- نمایش last update و stale/disconnected state؛ عدم نمایش داده کهنه به‌عنوان live.
- نمایش مسیر/ETA به‌عنوان تخمین و نه تعهد قطعی؛ با پایان مأموریت live tracking متوقف شود.

جزئیات source و محدودیت‌ها: [ممیزی Geo/Routing](LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md). این قراردادها هنوز API نهایی نیستند.


## §126 — V1 Courier Earnings / External Payout Contract Gap (2026-11-28)

گزارش شواهد: [LOGISTICS_V1_ACCOUNTING_INTEGRATION_SOURCE_AUDIT.md](LOGISTICS_V1_ACCOUNTING_INTEGRATION_SOURCE_AUDIT.md).

### مالکیت و scope
- Logistics: earning calculation، earning adjustments، courier operational balance و withdrawal request lifecycle.
- External payment/financial owner: payout execution، bank/payment reference، confirmed payment state و financial posting/ledger.
- Accounting مستقل فروشگاه‌ها/عمده‌فروشان: خارج از current Logistics V1؛ هیچ dependency یا direct integration از این ممیزی ایجاد نمی‌شود.
- شناسایی owner واقعی payout الزامی است؛ نباید صرفاً از نام repo Accounting نتیجه گرفت که آن محصول مسئول پرداخت پیک است.

### حداقل قرارداد موردنیاز پیش از payout
- immutable earning/adjustment ID، courier typed ID، mission/shipment reference و earning period؛
- amount/currency، earning type، rule revision و provenance؛
- withdrawal request ID و lifecycle مستقل؛
- payout idempotency key، external payment reference، acknowledgement و final status؛
- timeout/unknown reconciliation؛ عدم دریافت پاسخ به معنی failed یا paid نیست؛
- append-only correction/reversal، audit، access control و retention؛
- تفکیک customer delivery fee، courier compensation، platform commission، subsidy و carrier cost.

این فهرست contract gap است و wire schema، transport، endpoint، retry policy، ORM/FK، migration یا implementation را freeze نمی‌کند. Source baseline فاقد earning/payout adapter است؛ تستی اجرا نشده است.

## §127 — Courier Finance Internal Ownership (Supersedes §126 external-accounting assumption)

تصمیم مصوب 2026-11-28: **Courier Finance داخل Logistics** مالک کامل حساب عملیاتی پیک است. Accounting مستقل فروشگاه‌ها/عمده‌فروشان participant این قرارداد نیست و هیچ اتصال یا وابستگی‌ای به آن ایجاد نمی‌شود.

### مرز داخلی
- Logistics/Courier Finance: محاسبه earning، bonus، مجاز deductions، append-only ledger، balance projection، withdrawal request، payout record و reconciliation عملیاتی.
- Payment rail/adapter: اجرای انتقال وجه و ارائه شناسه/نتیجه تراکنش؛ این لایه owner دفتر Courier Finance یا Accounting فروشگاه‌ها نیست.
- Accounting فروشگاه‌ها: خارج از قرارداد و خارج از scope.

### قرارداد فنی پرداخت که بعداً باید طراحی شود
- شناسه یکتا برای payout و idempotency؛
- external payment reference و acknowledgement؛
- حالت timeout/unknown و reconciliation بدون فرض paid/failed؛
- currency، precision/rounding و audit metadata؛
- روش پرداخت دستی/خودکار و کنترل دسترسی، در صورت تصویب.

این بند فقط مالکیت دامنه را تثبیت می‌کند؛ API، transport، schema، retry policy، مدل ORM و Migration هنوز freeze نشده‌اند.

## §128 — Courier Finance Internal Contract Baseline

مرجع مفهومی: [LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md](LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md).

Courier Finance قرارداد داخلی Logistics بین earnings، ledger، withdrawals و payouts را دنبال می‌کند. Accounting فروشگاه‌ها participant نیست. حداقل invariants:
- mission/shipment-backed earning و rule revision؛
- business idempotency برای earning و payout؛
- append-only ledger و correction/reversal references؛
- atomic withdrawal reservation/release؛
- payout state مستقل از withdrawal approval؛
- payment reference و reconciliation برای unknown/timeout؛
- جداسازی delivery fee، courier earning، platform commission و subsidy.

جزئیات endpoint، event transport، provider، retry schedule و wire schema تا انتخاب روش پرداخت و تکمیل policyها باز می‌مانند. این بند contract boundary مفهومی است، نه قرارداد API نهایی.

## §130 — Mission-to-Courier-Earning Semantic Contract

مرجع سیاست: [LOGISTICS_V1_COURIER_EARNING_POLICY.md](LOGISTICS_V1_COURIER_EARNING_POLICY.md).

- qualifying fact برای earning اصلی: proof معتبر تکمیل تحویل Shipment.
- event باید Shipment ID، courier typed ID، proof reference، custody context، event identity و occurrence time داشته باشد؛ payload نهایی هنوز طراحی نشده است.
- delivery replay باید idempotent باشد؛ هر Shipment حداکثر یک earning اصلی برای earning type/rule revision.
- Batch delivery event به earning مستقل هر Shipment منجر می‌شود؛ Mission aggregate به‌تنهایی earning نمی‌سازد.
- failed/return/cancelled فقط در صورت policy revision مستقل می‌توانند attempt/return compensation بسازند.
- correction/reversal باید به earning قبلی ارجاع دهد؛ overwrite ممنوع.
- attribution چندپیکی بدون allocation policy صریح ممنوع.

این قرارداد معنایی است؛ event schema، API، transport و unique constraint هنوز freeze نشده‌اند.


## §131 — Courier Earning Calculation Semantic Contract

مرجع: [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md).

محاسبه earning پس از qualifying delivery proof و با policy revision pin‌شده انجام می‌شود. اجزا به‌صورت line item مستقل‌اند: base per Shipment، route distance، approved operational adjustment و incentive. برای distance component، provider/version/reference، route distance/unit، timestamp و location snapshots باید قابل ردیابی باشند. Haversine road distance نیست؛ route unavailable فقط fallback versioned یا review را مجاز می‌کند. Travel-time multiplier در V1 وجود ندارد. تمام inputها، units، source references، rule revision و rounding باید snapshot شوند.

این قرارداد معنایی است؛ provider، payload، API، schema و نرخ‌ها هنوز freeze نشده‌اند.

## §132 — Courier Earning Calculation Snapshot Contract

مرجع: [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md).

ورودی معنایی محاسبه باید qualifying proof، Shipment، courier attribution، pinned policy revision و ورودی‌های normalized با unit/source مشخص را داشته باشد. خروجی باید component line items، provenance، route provider/version/reference در صورت استفاده، fallback mode، adjustment/incentive approval references، currency/rounding، calculation time و idempotency identity را قابل audit کند.

ترتیب محاسبه ثابت است و policy revision در اولین assignment پذیرفته‌شده پیشنهاد شده است. در Batch، distance component فقط با allocation اثبات‌پذیر و بدون double counting مجاز است؛ base-only fallback نیازمند فعال‌سازی صریح policy است. این قرارداد معنایی است؛ payload، endpoint، transport و schema نهایی نیست.


## §133 — Courier Ledger & Withdrawal Semantic Contract

مرجع: [طراحی دفتر مالی پیک V1](LOGISTICS_V1_COURIER_LEDGER_DESIGN.md).

قرارداد معنایی داخلی Courier Finance:
- هر posting به Courier + currency account، positive amount، source/destination bucket، unique operation identity و provenance متصل است.
- earning فقط از qualifying earning snapshot وارد PENDING می‌شود؛ release به AVAILABLE نیازمند eligibility؛ hold و release به reference و authority مشخص نیاز دارند.
- Withdrawal command مبلغ AVAILABLE را به‌صورت اتمیک و idempotent به RESERVED منتقل می‌کند. Status تغییر بدون posting رزرو، اثر مالی ندارد.
- payout attempt، withdrawal request و ledger reservation سه مفهوم جدا هستند. CREATED/PROCESSING/UNKNOWN موجودی را RESERVED نگه می‌دارند.
- فقط confirmed failure/cancellation اجازه WITHDRAWAL_RELEASE و فقط settlement acknowledgement/reconciliation اجازه PAYOUT_SETTLED می‌دهد.
- partial payout در سطح amount ثبت می‌شود؛ باقیمانده تا تعیین تکلیف در RESERVED می‌ماند.
- reversal/correction به entry اصلی ارجاع می‌دهد؛ recovery پس از payout نهایی تا تصویب policy جداگانه خارج از مسیر خودکار است.
- Accounting فروشگاه‌ها/عمده‌فروشان participant نیست؛ payment rail فقط مرجع انتقال وجه و reconciliation است.

این contract هنوز semantic است؛ event payload، endpoint، transport، provider، locking/isolation، schema و retry protocol نهایی نشده‌اند.

## §134 — Courier Withdrawal/Payout Lifecycle Semantic Contract

مرجع: [LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md).

- Withdrawal command باید courier/account، currency، amount، business idempotency identity و مجوز را حمل کند؛ پذیرش و reservation در یک مرز اتمیک‌اند.
- Payout Attempt مستقل است و internal attempt ID، Withdrawal reference، amount/currency، provider idempotency key و external reference دارد.
- UNKNOWN/timeout بدون انتقال bucket؛ query/reconciliation همان attempt مقدم بر هر retry انتقالی است.
- فقط failure/cancellation قطعی WITHDRAWAL_RELEASE و فقط settlement evidence معتبر PAYOUT_SETTLED را مجاز می‌کند.
- partial settlement فقط amount تأییدشده را settle می‌کند و remainder رزرو می‌ماند.
- provider adapter اختیار تغییر earning/ledger یا آزادسازی reservation ندارد؛ eventهای تکراری idempotent و متناقض quarantine می‌شوند.
- manual reconciliation/adjustment/release به evidence، actor، reason و maker/checker مستقل نیاز دارد.

این قرارداد semantic است؛ payload، endpoint، provider، retry schedule، auth protocol و transaction design هنوز freeze نشده‌اند.


## §134 — Withdrawal / Payout Lifecycle Semantic Contract

مرجع: [LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_CONTROL.md](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_CONTROL.md).

- Withdrawal، Ledger Reservation و Payout Attempt lifecycleهای مستقل دارند و با typed references به هم متصل می‌شوند.
- پذیرش Withdrawal باید account/currency، authorization، policy، idempotency و AVAILABLE را کنترل و رزرو را اتمیک انجام دهد.
- Payout attempt identity و external reference مستقل دارد؛ retry پس از failure قطعی attempt جدید است.
- UNKNOWN/TIMEOUT در RESERVED باقی می‌ماند؛ provider query/webhook/statement فقط پس از validation و reconciliation می‌تواند settlement/failure قطعی ایجاد کند.
- partial settlement فقط به اندازه acknowledgement معتبر PAID می‌شود؛ باقیمانده RESERVED می‌ماند.
- لغو پس از ارسال، تا تعیین تکلیف rail اثر مالی ندارد؛ Support حق posting یا balance mutation ندارد.
- provider event identity، external reference، amount و currency باید برای idempotency و mismatch detection قابل ردیابی باشند.

این contract معنایی است؛ provider، payload، endpoint، signature scheme، transport، retry protocol، schema و locking هنوز freeze نشده‌اند.


## §135 — Courier Finance Transaction & Provider Dispatch Semantic Contract

مرجع: [LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md](LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md).

- رزرو ledger و durable dispatch intent باید در یک مرز اتمیک محلی commit شوند.
- فراخوانی network/provider خارج از transaction مالی و پس از commit انجام می‌شود.
- provider idempotency key در صورت پشتیبانی باید برای همان attempt پایدار باشد؛ عدم پشتیبانی/ابهام، retry پس از timeout را به reconciliation مشروط می‌کند.
- provider response، webhook و statement evidence باید به attempt و external reference دقیق متصل و idempotently پردازش شوند.
- provider eventهای تکراری، out-of-order یا متناقض نباید posting مضاعف یا transition معکوس ایجاد کنند.
- CF-01 تا CF-20 معیارهای پذیرش آینده‌اند؛ payload، endpoint، provider، signature scheme و transport هنوز freeze نشده‌اند.


## §136 — Courier Finance Assignment / Hold / Payout Crosswalk

مرجع: [LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md](LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md).

- Assignment acceptance باید Shipment-scoped و قابل audit باشد تا policy revision در اولین پذیرش معتبر pin شود؛ reassignment revision را تغییر نمی‌دهد.
- qualifying earning به proof تحویل نهایی و custody lineage معتبر وابسته است؛ attribution پیش‌فرض با courier تحویل‌دهنده نهایی است.
- pre-release hold در PENDING release را متوقف می‌کند؛ post-release hold با posting به HELD منتقل می‌شود.
- deduction مستقل از hold و نیازمند reason/evidence/authorized approval/audit است.
- Withdrawal فقط از AVAILABLE رزرو می‌کند؛ UNKNOWN payout رزرو را حفظ می‌کند.
- route allocation در Batch و split earning چندپیک بدون policy صریح انجام نمی‌شوند.

این crosswalk معنایی است؛ event payload، API، transport، schema، provider و transaction design هنوز freeze نشده‌اند.
## §137 — Assignment–Custody–Earning Conformance Gate (Session 02.57)

See [LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md).

The current semantic contracts require Shipment-scoped policy pinning, final-Courier attribution, Shipment-specific Delivery Proof, and valid custody lineage. The current Mission contract separately defines atomic Mission acceptance. Their relationship is not yet sufficiently specified for a multi-Shipment Mission or sequential reassignment.

Courier-to-Courier handoff and proof of custody at final delivery remain OPEN. These gaps must be resolved at the semantic contract level before payload/schema design. No wire contract, endpoint, event schema, transport, or persistence shape is frozen.
## §138 — Mission / Assignment / Shipment / Courier Custody Handoff Contract (Session 02.58)

Normative semantic reference: [LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md).

- One accepted Assignment belongs to one Mission and one Courier; the accepted Mission manifest is immutable and acceptance applies to all its Shipment members.
- Each member Shipment independently resolves the accepted Assignment/Courier/accepted-at fact, preserving Shipment-scoped earning-policy pinning.
- Partial Batch reassignment creates a new Mission for the selected Shipments; original manifest/history and unaffected Shipment assignment remain intact.
- Assignment reassignment never transfers physical Custody. After pickup, Courier-to-Courier transfer requires Shipment-scoped authenticated release and receipt confirmations; prior Custody remains until both reconcile.
- Final Delivery Proof must match the Shipment's recognized Custody holder at delivery time.
- Duplicate, late, conflicting or incomplete facts cannot regress state or authorize earning release; ambiguity remains PENDING/review.

This closes the semantic questions only. It does not freeze cross-app wire contracts, event payloads, APIs, transport, schema, persistence, PostgreSQL locking or Migration. Contract Freeze remains NOT APPROVED.
## §139 — Cross-App Ownership Reconciliation and Operational Proof Gate (Session 02.59)

Canonical documents:
- [Cross-App Contract Reconciliation](LOGISTICS_V1_CROSS_APP_CONTRACT_RECONCILIATION.md)
- [Operational Proof Matrix OP-01..OP-34](LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md)

### Binding ownership corrections

1. The reviewed source baseline has no separate Inventory app. Current stock authority is Stores/Product. Logistics may report physical pickup/return evidence but must never mutate stock or declare returned goods sellable.
2. Courier Finance is internal to Logistics. Shop/wholesaler Accounting is not a participant or dependency. Any future payment rail is a transfer adapter only; its owner/provider is still TBD.
3. Accounts owns base identity; Logistics owns Courier operational profile/eligibility. OTP/verified-phone capability was not found in the reviewed Accounts source.
4. Notification and Support owners/providers were not identified in the reviewed source baseline. No parallel sender or ticket database may be created inside Logistics.
5. Geo primitives are reused. Haversine is straight-line only; road routing and Courier GPS/live tracking are not present in the audited baseline.

### Cross-app readiness

XAPP-01/02/03/05/06/10 remain P0 CHANGE_REQUIRED. XAPP-04 and XAPP-09b remain P1 CHANGE_REQUIRED. XAPP-07 is DEFERRED pending Support owner discovery. XAPP-08 is closed as an Accounting cross-app dependency; Courier Finance remains internal. XAPP-09a is NO_CHANGE_REQUIRED for reuse of Geo primitives.

The 34 OP scenarios are specifications only and remain NOT EXECUTED. No endpoint, payload, event schema, transport, adapter, ORM relation, FK, index, constraint, Migration or implementation is frozen by this section.

## §140 — Sessions 02.60–02.63: P0 Logical Contract Drafts

Canonical detailed contracts:
- [Orders / VendorOrder / Shipment](LOGISTICS_V1_ORDERS_SHIPMENT_CONTRACT.md)
- [Store Pickup / Custody / Cancellation](LOGISTICS_V1_PICKUP_CANCELLATION_CUSTODY_CONTRACT.md)
- [Return / Inspection / Stock Disposition](LOGISTICS_V1_RETURN_STOCK_DISPOSITION_CONTRACT.md)
- [Recipient Identity / OTP / Notifications](LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md)

### Binding logical boundaries

1. Orders explicitly asserts VendorOrder fulfillment eligibility; Logistics does not infer it from payment, generic status, elapsed time or Store opening hours.
2. One eligible VendorOrder maps to at most one canonical Shipment per fulfillment instance. Duplicate identical source facts resolve to the same Shipment; conflicting immutable facts are quarantined.
3. Preparation commitment is captured at order time by Orders from the applicable Stores configuration. Store readiness is a separate explicit assertion and does not imply Courier assignment or Custody.
4. Store-to-Courier Custody requires matching arrival, authorized Store handover and Courier receipt facts for the same Shipment/attempt.
5. Cancellation is an Orders-owned commercial intent. After physical pickup it initiates controlled exception/return; it does not erase Custody or authorize stock restoration.
6. Logistics owns return transport and Store receipt evidence. Stores/Product is the current source-baseline stock authority and alone decides inspection/disposition/stock effects.
7. Recipient identity and destination are order-time snapshots. OTP, if approved, is scoped, single-use, expiring, rate-limited and securely verifiable; OTP alone is not Custody proof.
8. Logistics owns notification semantics; an identified shared Notification service owns channel delivery/receipts. Queued/submitted is not delivered; timeout remains UNKNOWN until reconciliation.
9. No direct cross-app ORM/FK/Migration dependency or direct stock/Order mutation is authorized.

### Readiness and outstanding proof

The four documents are logical contract drafts, not owner-signed interface specifications. Exact provider, API, event payload, status mapping, timeout values, OTP parameters and physical implementation remain OPEN. OP-01..OP-34 remain NOT EXECUTED; Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.


## Session 02.65 — Integration Contract Clarifications

- Orders→Logistics: VendorOrder-level immutable preparation commitment; explicit fulfillment-generation identity; one Shipment per generation; same-generation retry idempotency; new generation requires explicit Orders authorization.
- Stores→Logistics: Store actor authority is sourced from Stores and validated for the exact Store/action before pickup handover is recognized.
- Stores/Product↔Logistics: Logistics supplies return/custody evidence only; Stores/Product owns inspection, disposition and stock effects. Partial return is not approved.
- Identity/Notification: both remain P0 readiness gates; actual owner/provider and external contract remain unverified.

No API, payload, transport, provider, ORM, FK, Migration or implementation is approved. Owner acknowledgement and OP-01..OP-34 execution remain outstanding.

## Session 02.66 — Integration Readiness

Cross-app contracts remain drafts, not owner-signed integration specifications. Required Notifications are P0; Support remains deferred pending owner discovery; Geo/Tracking/Road Routing are P1; OP-34 is prioritized by side-effect risk. Exact source commands, provider contracts, revisions, payloads, retry semantics and acknowledgements remain open. No API, event schema, adapter, FK, ORM or Migration is approved.


## Session 02.67 — Integration Evidence Gate

The current per-boundary source, owner, proof and acceptance criteria are maintained in LOGISTICS_V1_SOURCE_EVIDENCE_CLOSURE_PLAN.md. Logical contracts remain drafts until the authoritative source owners acknowledge command/status/revision semantics and the required runtime/provider proofs pass. No provider or integration transport is selected by this addendum.

## Session 02.93 — Facility Relationship Source and Integration Boundary

Normative logical supplement: [Session 02.93 — Facility Relationships & Lifecycle Semantics](LOGISTICS_V1_SESSION_02_93_FACILITY_RELATIONSHIPS_AND_LIFECYCLE_SEMANTICS.md).

Any future source integration that asserts Facility ownership, operator assignment or tenant assignment must provide, at minimum, a source-qualified assertion identity, exact Facility subject binding, relationship kind, party identity, scope, issuer/authority basis, effective-time claim, recorded/delivery time, revision/correction lineage, evidence reference and a defined contest/reconciliation path.

Additional boundaries:
- External Facility identifiers are namespaced references; they do not replace canonical Logistics Facility identity.
- Source authentication, issuer authority, evidence qualification, business/legal classification and Logistics action authorization are separate checks.
- A source assertion or source-side termination is not by itself an instruction to mutate CurrentCustody, Facility lifecycle, Cause disposition or FacilityHold.
- Conflicting claims from different sources preserve both lineages and require authorized adjudication; no source-count or last-write-wins heuristic.
- Relationship events must be scoped to the affected Facility and relationship scope. A broad party-level assertion must not silently grant access to every Facility.
- Logistics consumes authorized relationship facts; it does not become the legal registry for title, lease or corporate authority.
- No real source, issuer, provider, API, event payload, transport, webhook, polling method or source owner is identified or approved by this session.

No wire contract, endpoint, payload schema, adapter, ORM relation, FK, Migration or implementation is frozen. Owner/source/legal confirmation remains required.


## Session 02.94 — Facility Relationship Source/Issuer Integration Contract

A source integration for FacilityOwnership, FacilityOperatorAssignment or FacilityTenantAssignment must define a source-qualified assertion identity and revision; exact canonical Facility and party mapping; one relationship kind; bounded scope; authenticated issuer; issuer mandate/delegation; effective, source-recorded and Logistics-observed times; evidence references/revisions; correction/withdrawal/suspension/termination semantics; and a contest/reconciliation path.

Integration rules:
- Source authentication and issuer authority are independent checks. Authority is specific to source, issuer, relationship kind, subject, scope, action and time.
- A source may report a claim without being authorized to make a binding relationship assertion. Such material remains evidence/unverified intake.
- Ownership, operator and tenant assertions cannot be substituted for one another. None grants universal Logistics action permission or changes CurrentCustody.
- Stable assertion identity/revision is required for replay-safe authoritative intake. Delivery IDs and locally generated IDs cannot substitute for source identity.
- Same-revision payload conflict is quarantined; out-of-order revisions are retained without rollback; corrections and withdrawals preserve lineage.
- Cross-source conflicts are not resolved by recency, source count or last-write-wins. Both lineages remain available for scoped authorized reconciliation.
- Missing or ambiguous subject/scope/authority/evidence fails closed for the affected action; broad party-level claims do not imply Facility-wide access.
- Source-side relationship changes do not directly mutate Facility lifecycle, Mission, Shipment, CurrentCustody, Cause, FacilityHold or stock.

No source/provider, endpoint, event schema, payload, transport, webhook/polling mechanism, API, adapter, owner acknowledgement or physical implementation is selected. FAC-SRC-01..26 remain NOT RUN.


## Session 02.95 — Relationship Recognition and Operational Authorization Boundary

The Logistics backend consumes qualified source assertions and produces versioned recognized relationship facts. For each protected command it separately evaluates an action-specific authorization decision. The decision must bind authenticated actor, action/resource, exact Facility/scope, relationship and evidence revisions, source/issuer/delegation qualification, effective/freshness time, relevant Mission/Shipment/attempt/Custody state, policy version and operation identity.

Integration rules:
- Recognized relationships are not bearer permissions; client-provided roles, scopes and capabilities are untrusted hints and never authoritative grants.
- Authorization outcome (ALLOW/DENY/INDETERMINATE/ESCALATE) is distinct from command acceptance and operation completion.
- Revocation, expiry, contest and stale-source state are evaluated for each protected action. No indefinite cache or implicit grace period is assumed.
- In-flight work is evaluated by affected Facility/scope/action. Preserve accepted history; block affected future commands; do not auto-transfer Mission, Assignment or CurrentCustody.
- Offline client capture/preparation is distinct from offline authorization. Queued events retain capture provenance and operation identity, and require server reconciliation; no offline custody/Hold/Cause/cancellation/stock transition is approved.
- Decision snapshots preserve exact relationship/evidence/policy revisions known at decision time; they are not reusable permissions.
- Command authorization and protected transition must be consistent against concurrent revocation/reassignment; physical concurrency strategy remains unselected pending proof.
- Notifications, GPS, QR, local UI state or device storage are not proof of authorization or operation completion.

No role/capability matrix, token, policy engine, endpoint, payload, cache/freshness duration, transaction/locking strategy or adapter is selected. FAC-AUTH-01..28 remain NOT RUN.


## Session 02.96 — Operational Command and Cross-App Integration Boundary

Normative supplement: [Session 02.96 — Mission / Assignment Execution and Command Contracts](LOGISTICS_V1_SESSION_02_96_MISSION_ASSIGNMENT_EXECUTION_AND_COMMAND_CONTRACTS.md).

- Logistics owns Mission offers, accepted Assignment, Stop/Attempt execution, command outcomes and recognized Shipment Custody. Orders continues to own cancellation intent and fulfillment-generation authorization.
- Stores remains authoritative for Store actor/action authority, Store readiness/handover assertions, physical return receipt, inspection/disposition and stock effects. Logistics consumes Store evidence; it does not manage Store staff or mutate stock.
- Accounts/Identity authenticates actors; Logistics separately evaluates action-specific authorization under Session 02.95. Client-supplied role/scope is not authority.
- Pickup evidence is three separately authenticated assertions for the same Shipment and Pickup attempt: Courier arrival, authorized Store handover and Courier receipt. Only Logistics reconciliation creates the Custody transition.
- Recipient/OTP proof is bound to exact Shipment, purpose and authorized recipient/representative; it does not replace Courier identity or Custody lineage.
- Every state-changing command carries stable operation identity and exact domain identity/revision context. Same-key same-content is idempotent; same-key conflicting content is quarantined.
- A timeout after possible owner acceptance remains UNKNOWN. Reconcile using the original operation identity and the owning domain's authoritative acknowledgement; do not blindly resend as a new operation.
- Notification delivery is not proof of command acceptance/completion. CarrierBooking timeout remains UNKNOWN until Carrier reconciliation.
- Cancellation/Pickup race blocks stock release and pre-Pickup reassignment until reconciled. Stores/Product alone executes stock compensation.
- Multi-Store grouping is coordination only; each Shipment's readiness, Pickup, Custody, Delivery, Return and earning remain independent.
- MAC-01..40 extend the future proof set; all NOT RUN. OP-01..34 remain NOT EXECUTED.

No endpoint, wire payload, event name, transport, provider, API, adapter, FK, ORM, schema, transaction/locking mechanism or Migration is selected. Owner acknowledgements and runtime conformance remain outstanding.


## Session 02.97 — P0 Cross-App Acknowledgement and Evidence Gate

Normative supplement: [Session 02.97 — P0 Cross-App Contract Reconciliation and Evidence Gates](LOGISTICS_V1_SESSION_02_97_P0_CROSS_APP_CONTRACT_RECONCILIATION_AND_EVIDENCE_GATES.md).

- Orders owns VendorOrder eligibility/generation and cancellation intent; Logistics owns Shipment identity, Pickup/Custody and the serialized cancellation barrier; Stores/Product owns stock/reservation effects.
- Stores owns Store schedule/configuration, readiness and Store-side handover/receiving assertions; Orders owns immutable VendorOrder-time commitment snapshot.
- Orders owns Recipient/contact/destination snapshots; Identity owns only identity/verified-phone/OTP capabilities it actually supports; Logistics owns Shipment-scoped access decisions and delivery proof.
- Logistics owns semantic Notification event identity; the identified Notification service/provider must own channel submission, provider receipts and delivery retry. Owner/provider remain unidentified.
- Logistics owns return transport/Custody; Stores owns physical receipt/receiving authority; Stores/Product owns inspection/disposition/stock; Orders owns commercial refund/cancellation.
- Cross-domain acknowledgement must expose stable operation identity, canonical business identity, source revision, authoritative outcome, owner result reference and same-identity reconciliation. This is a semantic checklist, not a wire schema.
- P0-01/02/03/06 policy is CLOSED_WITH_GUARD only; source/runtime open, P0-03 source CHANGE_REQUIRED. P0-04/05 OPEN_EXTERNAL/BLOCKED.
- PG-X01..X08 and EXT-X01..X03 remain NOT RUN; OP-01..34 NOT EXECUTED.

No endpoint, payload, event name, provider, transport, adapter, ORM, FK, schema, constraint, transaction/locking mechanism or Migration is selected. Owner acknowledgements and runtime conformance remain outstanding.


## Session 03.13 — Facility / Cause / Hold / Exception-Recovery Consistency

Normative supplement: [Session 03.13](LOGISTICS_V1_SESSION_03_13_FACILITY_CAUSE_HOLD_EXCEPTION_RECOVERY_CONSISTENCY.md).

- Facility identity/lifecycle, Cause source/disposition/scope, FacilityHold, CurrentCustody and exception/recovery are independent semantic facts.
- Cross-domain references preserve exact CustodyUnit, Cause/Hold lineage, Facility context, Shipment/Attempt (where applicable) and original stable operation identity.
- Recovery/reconciliation may establish the outcome of the original operation only; it does not grant authority, resolve Cause, release Hold, authorize movement or transfer Custody.
- UNKNOWN uses the original operation identity; conflicting same-identity content is quarantined. No replacement operation may bypass uncertainty or revocation.
- LOG-557 remains OPEN; no A/B/C movement policy, destination receipt rule, emergency override, endpoint, payload, provider, transport or adapter is selected.
- All existing FAC/FH/CDL/SFA/CEB/MAC/OP/PG proof statuses remain NOT RUN / NOT EXECUTED.


## Session 03.14 — Return / Receiving / Facility Retirement Consistency

Normative supplement: [Session 03.14](LOGISTICS_V1_SESSION_03_14_RETURN_RECEIVING_FACILITY_RETIREMENT_CONSISTENCY.md).

- Orders owns commercial return/cancellation/refund instruction; Logistics owns return transport and Custody; Stores owns receiving authority, physical receipt and inspection; Stores/Product owns stock disposition and stock acknowledgement.
- Facility closure/retirement does not grant receiving authority or authorize return/movement. Successor mapping does not rewrite accepted Mission/Stop/Attempt history.
- Courier arrival is not Store receipt; receipt is not inspection; inspection is not stock mutation.
- Partial receipt remains discrepancy/review under the conservative whole-Shipment V1 baseline.
- Cause/Hold restrictions remain separately governed; LOG-557 is OPEN and no destination/movement exception is selected.
- No endpoint, payload, API, adapter, provider or implementation is selected.


## Session 03.15 — Facility Retirement / Command / Audit / Exception Lineage

Normative supplement: [Session 03.15](LOGISTICS_V1_SESSION_03_15_FACILITY_RETIREMENT_COMMAND_AUDIT_EXCEPTION_LINEAGE.md).

- Protected Facility lifecycle commands require independently qualified actor/action/scope authority and exact target revision; actual owner/source policy remains OPEN.
- Accepted command is not completed drain. Command UNKNOWN uses original stable operation identity and authoritative reconciliation.
- Audit record/write is not an authority grant or proof of command completion; audit absence is not evidence that no side effect occurred.
- Recovery/case closure cannot imply Facility retirement, Mission cancellation, NO_HANDOVER, Custody transfer, Store receipt or Hold release.
- LOG-487, ASR-01..12, SCR-G06/SCR-G07 remain open; no audit failure semantics, retention, endpoint, payload, provider or implementation is selected.

## Session 03.16 — Cause / Hold / Audit / Recovery / Custody Correction Lineage

Normative supplement: [Session 03.16](LOGISTICS_V1_SESSION_03_16_CAUSE_HOLD_AUDIT_RECOVERY_CUSTODY_CORRECTION.md).

- Cause assertion/qualification/disposition/correction remain separate and append-only; corrections preserve original and contradictory evidence.
- Cause correction does not automatically release FacilityHold. H-A remains one active aggregate Hold per CustodyUnit; release requires a separate authorized operation and current-state revalidation.
- Audit repair is explicitly distinguishable from original capture and cannot substitute for domain-owner acknowledgement, authority or physical evidence.
- Recovery-case closure does not resolve UNKNOWN or change domain state. The original stable operation identity remains the reconciliation key.
- Shipment/Custody correction preserves original event lineage and last recognized CurrentCustody. Compensating operations have their own authority and identity.
- No endpoint, payload, event name, provider, adapter, schema, transaction mechanism or Migration is selected. LOG-487/ASR, LOG-557/SCR-G06/SCR-G07 and all related proof statuses remain open / not run.

## Session 03.17 — Evidence Requirements Are Cumulative

See [Session 03.17](LOGISTICS_V1_SESSION_03_17_CLOSURE_READINESS_CROSSWALK.md).

Cross-app closure requires cumulative evidence: (1) authorized policy disposition, (2) attributable acknowledgement by the actual owner of the source/service boundary, (3) pinned source conformance and an owner-approved versioned semantic contract, (4) PostgreSQL/provider runtime proof where side effects, races, replay, timeout or external delivery are claimed, and (5) independent review. None substitutes for another. P0-01..P0-06 retain their existing OPEN dispositions; no owner acknowledgement or provider is inferred from documentation. No endpoint, wire payload, provider, adapter, schema or implementation is selected.

## Session 03.19 — Cross-App Persistence Boundary

See [Session 03.19](LOGISTICS_V1_SESSION_03_19_FACILITY_IDENTITY_DATABASE_BOUNDARY_REVIEW.md).

Preserve source-domain ownership and typed external identifiers/versioned event or contract boundaries for Orders, Stores/Product, Identity and Notification facts. Logistics must not introduce direct cross-app FK or migration dependencies as a shortcut to source authority or consistency. Each consumed fact still requires source revision, owner-approved contract, idempotency/reconciliation semantics and runtime evidence appropriate to its side effects. This does not select wire payloads, endpoints, schema or implementation.

## Session 03.20 — Cross-Domain Operation Identity & Reconciliation Matrix

The normative technology-neutral crosswalk is [Session 03.20](LOGISTICS_V1_SESSION_03_20_CROSS_DOMAIN_OPERATION_IDENTITY_AND_RECONCILIATION_MATRIX.md).

Preserve distinct meanings for canonical business identity, source revision, operation identity, event/message identity, owner-scoped ordering token, correlation identity, causation identity, consumer receipt and owner result/evidence references. They are not interchangeable. The operation owner issues its own stable operation identity; same semantic replay uses that identity, changed semantics under it conflict, and UNKNOWN after possible acceptance reconciles against the original identity. Consumers pin exact source revisions and must not regress on stale/out-of-order facts. RECEIVED, VALIDATED, ACCEPTED_FOR_PROCESSING, COMMITTED/COMPLETED, REJECTED and UNKNOWN are distinct stages; exact vocabulary remains operation-specific.

This is not a universal envelope or global idempotency policy. No event schema, endpoint, transport/broker, outbox/inbox schema, delivery guarantee, retry schedule, timeout/TTL, transaction/Saga strategy, API or Migration is selected. Existing P0/OP/PG/EXT registers remain canonical; owner/source/runtime gaps and all freeze gates remain open.

## §141 — Session 03.23: Cross-Domain Fact Ownership and Dependency Precedence

See [Session 03.23](LOGISTICS_V1_SESSION_03_23_CROSS_DOMAIN_FACT_OWNERSHIP_AND_DEPENDENCY_AUDIT.md).

For current V1, source-domain fact ownership is explicit: Orders owns commercial Order/VendorOrder eligibility, generation, cancellation and final disposition; Stores owns Store facts, readiness and Store actor authority; Stores/Product owns the current stock fact and stock-side disposition; Orders coordinates the existing upstream stock workflow; Accounts/Identity owns principal and authorization facts; Notification provider owns channel delivery/receipt; Carrier owns its booking and transport assertions; Geo provides shared spatial primitives; Logistics owns Shipment/Mission/Assignment/Custody and transport evidence plus its internal Courier operational/finance subdomain.

**Precedence correction:** the historical phrase in §123.2, “Inventory remains authoritative” for current stock, is superseded for current-source V1 ownership by LOG-526/LOG-527 and the current domain boundary matrix. The reviewed source baseline has no installed Inventory Django app; current stock is `stores.Product.stock`. The legacy Orders/Stores source-gap register heading “Logistics → Stores / Inventory owner” is descriptive historical wording only and must be read as a Stores/Product receiving/disposition evidence boundary, not as an Inventory app command, owner or direct Logistics integration. The separate Inventory architecture remains intact and outside this Logistics V1 dependency boundary.

No direct cross-app FK/Migration dependency, new owner, API/event/payload schema or provider is approved. P0/owner/source/runtime/freeze statuses remain unchanged.

## 107. V1 PinMarket Courier Delivery Participant Contract (LOG-599, Session 03.29, 2026-11-30)

**Accepted scope/ownership contract; not a wire schema, endpoint or owner-acknowledged executable interface.**

### 107.1 Participant and source ownership
- V1 last-mile transport participant: PinMarket-managed Courier operation.
- Orders is authoritative for customer Order/VendorOrder eligibility, fulfillment generation, cancellation and refund intent.
- Stores is authoritative for Store readiness, pickup authorization, Store-to-courier handover, receiving authority and physical receipt/inspection.
- Stores/Product is authoritative for stock and stock disposition.
- Logistics is authoritative for its Shipment, Mission, Assignment, recognized Custody, transport attempts, delivery/return evidence and internal Courier operational/earning facts.
- Store open/closed, weekly hours, seller-entered VendorOrder status, Store delivery fee and notifications are not substitutes for readiness, pickup authorization, handover, carrier acceptance, custody or delivery proof.

### 107.2 Shipment and Mission
An eligible VendorOrder fulfillment generation from Orders maps idempotently to one canonical Shipment identity. Multi-Store parent Orders retain separate Shipment identities and evidence. Mission may group compatible Shipments for courier route coordination, but cannot merge Shipment, Custody, recipient proof, return result or earning facts.

### 107.3 Pickup and Courier replacement
- Pickup requires distinct source-authorized Store readiness/pickup authorization/handover facts and authenticated Courier arrival/receipt evidence under the existing Pickup/Custody contract.
- Before-pickup replacement requires terminal, authoritative NO_HANDOVER for the exact original pickup operation and source revision. Missing/late/conflicting evidence or UNKNOWN blocks reassignment.
- After-pickup replacement is not a Custody transition. It requires a separately authorized and attributable physical courier-to-courier handover, with the old and new holder identities and event time/location, then Logistics reconciliation. Until then, the last recognized Custody holder remains authoritative.
- Replacement must not create an additional customer charge. This does not decide the base delivery price, fee beneficiary, courier pay, commission or subsidy.

### 107.4 Delivery and delegate handoff
Delivery may be made to the customer or an authorized delegate. The proof must be bound to the exact Shipment and delivery purpose, use an independent verification code/credential, authenticate the Courier separately, and record the permitted recipient/delegate reference, time and location. Code validation alone is insufficient to infer Courier identity, physical handoff or Custody transition.

### 107.5 External service boundary
Third-party carrier booking is not a default V1 path. Identity/OTP, Notification, GPS/Geo, routing and maps remain separate source/provider capabilities; their owner, exact versioned contract, failure/retry behavior, privacy controls and runtime evidence must be established before integration. No provider, API, payload, event name, transport, SLA or implementation is selected here.

### 107.6 Product-workstream dependency and non-claims
LOG-598's read-only Product source finding remains historically valid at its pinned commit, but its Store-managed-only policy conclusion is superseded for V1 by LOG-599. The Product repository must independently revise its delivery policy and Orders/Stores contracts. No Product file was changed by this Logistics session. P0-01..P0-06 and all source/owner/runtime/freeze gates retain prior status; this section is not owner acknowledgement or executable contract approval.


## 108. V1 Hybrid Courier Dispatch Offer and Operator Intervention Contract (LOG-600, Session 03.34)

**Accepted logical contract; not an executable API, wire schema or source-owner acknowledgement.**

- Candidate evaluation consumes qualified, attributable and sufficiently current Courier eligibility facts. Candidate ranking may order only candidates that satisfy the applicable eligibility and authority predicates; it cannot grant eligibility.
- Create/issue offer is distinct from Courier acceptance. Offer delivery/notification is not proof of receipt, acceptance or Assignment. Assignment acceptance requires the authoritative Courier response under the existing Session 02.96 command semantics.
- Decline, expiry, timeout and late response must reconcile against the original stable offer operation identity. UNKNOWN cannot be converted into a fresh offer/Assignment merely by retrying under a new identity.
- Authorized operator intervention is a distinct actor-attributed and audited command with action/resource/scope authorization. It must preserve the same eligibility, Mission-manifest, accepted-assignment, Pickup, NO_HANDOVER and Custody invariants as the automated path.
- The contract does not define offer TTL, candidate fan-out, sequencing/concurrency, retry cadence, ranking formula, fairness, notification provider, route/capacity data source or operational staffing.
- Source ownership and proof remain required for Courier identity, active eligibility, availability/capacity, operator authority, offer delivery and acceptance acknowledgement. No source/provider, endpoint, payload, event name, transport, API, schema, adapter or Migration is selected.
- LOG-599's PinMarket courier delivery boundary and existing Shipment/Mission/Assignment/Custody ownership remain unchanged. All OP/P0/Gate/Freeze/Implementation dispositions remain unchanged; no runtime proof or implementation was executed.


## 109. V1 Courier Application, Admission and Activation Boundary (LOG-601, Session 03.35)

**Accepted logical boundary; not an executable Product/Identity contract or API schema.**

- A PinMarket website application is an application/request only. It must not create an operational Courier or Dispatch eligibility as a side effect of account creation or form submission.
- Identity/document verification is a distinct source-owned result. Logistics must consume only an attributable, appropriately scoped and current admission/activation assertion from its authorized owner; it must not independently verify identity or infer approval from uploaded documents.
- PinMarket admission approval and operational activation are distinct from application receipt and from Mission-specific eligibility. A candidate is dispatchable only when the applicable admission/activation and current mission predicates are satisfied.
- Decline, suspension and deactivation require authorized, attributable and auditable owner decisions. Their effective time, scope, revocation and stale-event handling must be specified in the future source contract.
- Mission offer and explicit acceptance remain governed by LOG-600 and Session 02.96. Admission never creates an Assignment, and Assignment never substitutes for Custody.
- Product website, Accounts, Identity/OTP, document verification, privacy/retention, legal engagement and notification contracts require their own accountable owners and source evidence. No endpoint, event, payload, API, provider, schema, adapter or Migration is selected.
- Personal data collection is subject to purpose limitation, minimization, lawful basis, access controls and retention/deletion rules. No particular data field or sensitive document is approved here.
- No source acknowledgement, implementation, runtime proof or gate promotion is claimed; all prior OP/P0/Gate/Freeze/Implementation dispositions remain unchanged.


## 110. V1 Courier Transport-Mode and Vehicle Qualification Boundary (LOG-602, Session 03.36)

**Accepted logical scope contract; not an executable vehicle/identity/legal interface or API schema.**

- V1 dispatch transport modes are motorcycle and car. Bicycle and cargo bicycle are excluded from V1 operational offers and assignments; future extensibility does not authorize current operation.
- The consumer must distinguish a Courier's admitted/activated status, declared Transport Mode, vehicle registration/qualification evidence and current Mission-specific eligibility. None is inferred from another.
- Vehicle/qualification facts must be attributable to their authoritative owner, scoped to the Courier and vehicle, versioned/current, and subject to expiry/revocation/reconciliation semantics in a future owner-approved contract.
- Motorcycle and car use separately qualified capacity, goods compatibility, equipment, service geography, hours and safety inputs. No numeric capacity or operating threshold is selected, and ranking cannot manufacture eligibility.
- Legal licence/insurance/inspection requirements, age, training, background checks, engagement form, compensation, privacy/retention and verification providers require accountable owner review and source evidence.
- LOG-600 offer/acceptance and operator authority remain unchanged. Admission or vehicle qualification never creates an Assignment; Assignment never substitutes for Pickup evidence or Custody.
- No owner acknowledgement, source contract, endpoint, event, payload, provider, API, schema, adapter, Migration, test or runtime proof is established. OP/P0/Gate/Freeze/Implementation dispositions remain unchanged.


## 111. V1 Courier Eligibility Layering Contract (LOG-603, Session 03.37)

**Accepted logical contract; not an executable Identity/Vehicle/Legal API or wire schema.**

### 111.1 Eligibility chain
The future source contracts must expose distinguishable facts for: application receipt; identity/verification result; PinMarket admission; operational activation; vehicle/mode qualification; blocking suspension/deactivation; Mission-specific eligibility; and Offer acceptance. A downstream consumer must not collapse these facts into an undifferentiated boolean when reconciliation or authority depends on the distinction.

### 111.2 Authority and freshness
Each consumed eligibility fact must be attributable to its authoritative owner, scoped to the relevant principal/Courier and vehicle where applicable, and carry enough revision/effective-time/expiry/revocation information to reject stale or contradictory input. UNKNOWN is not equivalent to approval.

### 111.3 Vehicle and Mission predicates
V1 operational modes are motorcycle and car. Vehicle qualification is distinct from mode declaration and from Mission eligibility. Mission evaluation may consume current mode/qualification, capacity/goods compatibility, equipment, geography, hours and operational restrictions only after those inputs are owner-approved and source-backed.

### 111.4 Dispatch safety
Ranking may order candidates only after required eligibility predicates pass. Offer delivery does not create Assignment. Explicit Courier acceptance remains governed by LOG-600. Admission or vehicle qualification never creates Custody, and Assignment never substitutes for Pickup/Custody evidence.

### 111.5 Open owner/provider dependencies
Age, licence, insurance, inspection, training/background checks, legal engagement, compensation/tax, privacy/retention, verification provider, numeric capacity/geography/hours, SLA and notification/Offer parameters remain OPEN. No endpoint, event, payload, provider, API, schema, adapter, Migration, test or runtime proof is selected.



## 129. Vehicle Qualification Contract Boundary (LOG-604, Session 03.38)

The future Logistics vehicle-qualification contract must distinguish, at minimum:

1. vehicle identity/registration and approved mode;
2. ownership or permitted-use authority;
3. current validity/effective period;
4. inspection/roadworthiness evidence when separately required;
5. insurance evidence when separately required;
6. mode-specific equipment/fitness evidence when separately required;
7. suspension/revocation/blocking state.

For each required source-backed fact, the contract must preserve source/issuer, revision, effective time, expiry where applicable, revocation/supersession and reconciliation lineage. A stale, missing, contradictory or UNKNOWN required fact is not accepted as proof of current qualification.

Motorcycle and car qualification are separate policy scopes. Vehicle qualification is not Mission eligibility and must not be represented as such. Mission-specific capacity, goods compatibility, equipment, geography and operating-hours predicates remain separate.

LOG-604 does not define endpoint names, payload schemas, database keys, FK/ORM/constraints, Migration, provider identity, legal requirements or numeric operating limits. Existing Shipment/Mission/Assignment/Pickup/Custody contracts are unchanged.



## 130. Vehicle Qualification Source / Owner Contract Boundary (LOG-605, Session 03.39)

The future integration contract must require an authoritative source boundary for every required vehicle-qualification fact. At minimum, each fact carries:

- Courier principal reference;
- vehicle reference;
- transport mode;
- fact type;
- source/issuer;
- source revision/version;
- effective time;
- expiry when applicable;
- revocation/supersession state;
- reconciliation timestamp and lineage.

Freshness must be defined by the accountable owner/source. Logistics must not invent a TTL or extend validity from reconciliation time.

Conflict semantics are fail-closed for affected required predicates: incompatible observations are retained for reconciliation, not merged; a late older revision cannot overwrite a newer authoritative revision; source outage does not manufacture current qualification.

No provider, endpoint, payload, transport, API, database schema, ORM, Migration or external source identity is selected. Vehicle qualification remains a distinct input to Mission-specific eligibility.


## 132. Vehicle Qualification Evidence Intake Boundary (Session 03.40)

The evidence-intake result is negative: the reviewed authorized repositories do not currently expose an attributable authoritative source contract for the vehicle-qualification facts required by LOG-604/605.

The future integration boundary therefore remains source-neutral and fail-closed. Logistics must not treat Product delivery pricing, local vehicle records, uploaded documents, cache state, ranking or historical observations as authoritative vehicle qualification. Until an accountable owner/source contract is established, the required predicates remain UNKNOWN/OPEN_EXTERNAL.

No provider, endpoint, event, payload, transport, API, database schema, ORM, Migration or executable proof is selected by Session 03.40. Mission-specific Fleet policy questions (capacity, goods compatibility, geography and hours) are separate from this unresolved source dependency.


## LOG-757 acceptance status — 2026-12-02

The multi-Shipment Recovery acceptance follow-up is closed for the bounded contract. Focused PostGIS run [46858691030](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46858691030) passed all 125 selected tests and applied migration `0013_recovery_evidence_manifest`. This does not constitute Full Suite or Production approval.

**Next:** reconcile this Orders Outbox / Logistics Inbox-Consumer / Recovery implementation with the shared Platform Messaging/Event contract, including retry and lease ownership, duplicate delivery, poison events, worker restart/shutdown, observability and scheduler invocation. Publisher and background Worker remain disabled until a separate explicit activation gate is satisfied.

## LOG-758 — Orders Outbox / Logistics Inbox execution-boundary audit (2026-12-02)

**Status: SOURCE REVIEW COMPLETE / DELIVERY RUNTIME NOT IMPLEMENTED.**

Verified source facts:
1. Orders authorization issuance and revocation are wrapped in atomic domain services; lifecycle Outbox creation occurs in the same transaction as the authorization fact.
2. Outbox event identity is deterministic per authorization lifecycle version, and immutable event payload/hash fields are protected on instance save. The Outbox model has delivery metadata, but no guarded claim/lease/ack/retry/quarantine service was found.
3. Logistics Inbox receipt validates canonical payload/hash and event identity, persists idempotently, and quarantines conflicting logical transitions.
4. The Logistics synchronous Consumer is a domain service, not a worker. Its PROCESSING lease is transaction-scoped; no persistent worker lease or expired-lease reclamation exists.
5. No application-source call path or transport adapter was found wiring the Orders Outbox to Inbox receipt and synchronous consumption. No Publisher, Logistics management command, Scheduler invocation or broker runtime was found.
6. RETRY exists as a modeled Inbox state but no transient-error classification/backoff scheduler is implemented. QUARANTINED and RECONCILIATION_REQUIRED must remain separate: the latter is an Operations/physical-evidence gate, not an automatic retry queue.

**Required next implementation slice:** define guarded Outbox state transitions and atomic claim/reclaim/ack/retry services; add a transport-neutral internal dispatch adapter; wire Inbox receipt to the synchronous domain Consumer; then add a retry-safe Django management-command worker and externally scheduled invocation. Do not choose attempt ceilings, backoff intervals, lease duration, batch size, poll cadence or scheduler timezone without an explicit evidence-backed operational decision. Publisher/Worker/Scheduler remain disabled until the shared acceptance gates pass.

## LOG-758 implementation progress — 2026-12-02 — CODE ON MAIN / FOCUSED CI PENDING

Implemented:
- Guarded Outbox delivery-state transitions; direct and bulk state mutation/deletion blocked.
- Atomic ordered claim/reclaim with finite lease and token ownership.
- Lease-token acknowledgement, caller-supplied retry time and maximum attempts, terminal quarantine.
- Internal Orders→Logistics adapter that validates the lease, persists the idempotent Inbox receipt, invokes the synchronous domain Consumer, and acknowledges Outbox in one database transaction.

Code/test commits: `d30c118c90f10f064950d93c6e217efd2d82f681`, `b1ec09449c416b8de69378089940679ab7ce7c3c`, `c6d248d02328bfbb5d2dc90e85125884872d5108`, `88665f9615c46b44b2e70aee82774241b258087a`, `c76a2112024a807cf02e7b523ce9502a7e0bd483`, `0438e7b42b419dda6e9d245dfb932fe75a462f35`.

Focused PostGIS run [46860859323](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46860859323) is pending. No external broker, Publisher process, worker command, scheduler or production runtime has been activated. Operational retry/lease/batch values remain explicit inputs and are not hardcoded.


**Focused CI note — 2026-12-02:** Run [46860859323](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46860859323) stopped during GDAL/GEOS/PROJ package installation because the 600-second apt install timeout was reached (exit 124). Dependency installation, Django checks and tests were skipped; this is not a code/test failure. The workflow now allows a 1200-second apt install and 45-minute job. Retry [46862843738](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46862843738) is queued. Do not claim CI verification until the focused test step completes.

**LOG-758 execution-layer verification — 2026-12-02:** Focused PostGIS run [46862843738](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46862843738) passed **131 selected tests**, Django system check and migration consistency check (`No changes detected`). Tests cover Outbox ordering/claim/reclaim/ack/retry/quarantine guards and internal transactional delivery into the Logistics Inbox plus synchronous Consumer. Run #114's apt dependency timeout was infrastructure-only; run #115 completed successfully. This is not Full Suite. No worker command or scheduler runtime is active yet.

## LOG-758 worker-command progress — 2026-12-02 — SOURCE IMPLEMENTED / FOCUSED CI PENDING

Added `common/management/commands/dispatch_orders_outbox.py`, a one-shot bounded worker command. It requires explicit `--batch-size`, `--lease-seconds`, `--max-attempts` and `--retry-delay-seconds` values; no policy defaults are hardcoded. It dispatches claimed events through the internal transactional adapter, schedules retry for database failures, quarantines dispatch contract validation failures, and leaves unexpected failures to finite-lease expiry/reclaim. It exits after one batch and is not scheduled or running as a daemon.

Focused PostGIS run [46863637933](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46863637933) is pending and includes worker success/retry/quarantine tests. Scheduler runtime remains unimplemented.

**LOG-758 worker verification — 2026-12-02:** Run [46863637933](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46863637933) passed 134 selected Orders/Stores/Logistics tests, Django system check and migration consistency. One-shot command success, transient database retry and validation quarantine tests all passed. The command is not scheduled or running continuously. No Scheduler runtime, broker or production activation is present.

**Worker failure observability update — 2026-12-02:** The one-shot command now exits non-zero when an unexpected exception occurs after writing a safe event/type diagnostic; the event remains under its finite lease and is recovered by expiry/reclaim. Run [46864320734](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46864320734) passed 135 selected tests, Django system check and migration consistency. The unexpected-failure regression passed. Still no scheduler/runtime activation.

## LOG-759 — Inbox retry ownership and transactional failure boundary (2026-12-02)

**Status: SOURCE AUDIT COMPLETE / V1 RETRY OWNERSHIP DECIDED.** The current Orders→Logistics path is a single-database, synchronous, transaction-scoped dispatch: dispatch_orders_outbox_event_to_logistics wraps durable Inbox receipt, the domain Consumer, and Outbox acknowledgement in one outer transaction. The Consumer's PROCESSING state is only an in-transaction marker; it is not committed as a persistent work claim.

**V1 decision:** transient execution failures are retried by the Orders Outbox lifecycle, not by a second independent Inbox worker. A database exception escaping the adapter rolls back the entire dispatch transaction, so no partial Inbox receipt/Consumer side effect/Outbox acknowledgement is committed. The one-shot Outbox worker then schedules a bounded retry for DatabaseError or leaves an unexpected failure under its finite lease for expiry/reclaim. Outbox attempt ceiling, delay, lease and batch values remain caller-supplied deployment policy.

**Inbox status ownership:**
- PROCESSED, QUARANTINED and RECONCILIATION_REQUIRED are durable terminal outcomes for this adapter. The latter two are not transient retries: quarantine requires controlled contract/operator resolution; reconciliation requires domain/physical-evidence Operations handling.
- RECEIVED is consumed synchronously in the same dispatch transaction.
- PROCESSING is transaction-scoped and must not be treated as a separately scheduled queue state.
- RETRY remains a modeled compatibility state but is not an active V1 scheduling queue and has no independent retry runner. No current Consumer path writes it. It must not be introduced as a durable post-commit state without a separately approved Inbox claim/lease/retry worker and an adapter acknowledgement rule that cannot mark unfinished work as delivered.

**Why no Inbox worker now:** a second worker would duplicate the retry authority for the same synchronous atomic operation. The current transaction already provides all-or-nothing receipt, domain processing and Outbox acknowledgement; retrying the Outbox replays the immutable event and Inbox deduplication protects against duplicate receipt. A separate Inbox runner becomes necessary only if domain processing is intentionally decoupled from the Outbox transaction or Inbox RETRY becomes a committed state.

**Required regression/acceptance evidence:** prove that a transient database failure during Consumer execution rolls back Inbox receipt and Outbox acknowledgement, and that the worker schedules/reclaims the same immutable Outbox event; prove that terminal QUARANTINED and RECONCILIATION_REQUIRED outcomes are durably acknowledged without automatic business replay; retain duplicate-delivery and idempotent Consumer coverage. This is a focused integration slice, not Full Suite.

No timer, broker, independent Inbox worker or production dispatch is activated by this decision.

**LOG-759 focused verification — 2026-12-02:** GitHub Actions run [46891729062](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46891729062) (run #121) passed on test commit `66e6415e650c53e009090a3ebb6a91a1daaaf36a`. Django system check passed; `makemigrations --check --dry-run` reported `No changes detected`; **136 selected Orders/Stores/Logistics tests** passed (`Ran 136 tests`, `OK`). The new regression `test_consumer_database_failure_rolls_back_inbox_and_retries_same_outbox_event` passed: a transient Consumer database failure rolls back the Inbox receipt and dispatch transaction, then the one-shot worker schedules the same Outbox event for retry and the event can be reclaimed with its original payload hash. This is focused validation, not Full Suite and not production acceptance.


**LOG-760 — Worker lease-window hardening (2026-12-02):** The one-shot Outbox worker now claims one event immediately before dispatch instead of leasing the entire batch at invocation start. This prevents later events in a sequential batch from consuming most of their lease while waiting behind earlier work. A transient database failure schedules its configured retry and stops the current invocation as a conservative database-pressure circuit breaker; an unexpected failure leaves its finite lease for expiry/reclaim and also stops the invocation. The configured batch size remains a strict maximum number of per-event claims per run.

**Verification:** run [46892658530](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46892658530) (run #124) passed 136 selected Orders/Stores/Logistics tests, Django system check and migration consistency. The worker regression verifies per-event claim size and the prior LOG-759 rollback/retry regression also passed. This is focused CI, not Full Suite or production deployment evidence.


**LOG-759/760/761 terminal-outcome and worker-boundary verification — 2026-12-02:** Focused run [46893988093](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46893988093) (run #126) passed on test commit `4493c938626d406241551199275dbb2b9bfc7950`: **136 selected Orders/Stores/Logistics tests**, Django system check and migration consistency (`No changes detected`). The accepted-assignment revocation regression now uses the actual Outbox→Inbox→Consumer adapter and confirms that RECONCILIATION_REQUIRED is durably retained while the corresponding Outbox event is marked PUBLISHED. This proves transport acknowledgement does not erase or auto-retry the domain reconciliation state. Focused CI only; not Full Suite or production readiness.


## LOG-762 — Lease expiry invalidates the token even before reclaim (2026-12-02)

**Decision/implementation:** A lease token is valid only while the row is LEASED, the token matches, and lease_expires_at is strictly later than the database-operation time. Expiry itself ends ownership; a replacement claim is not required to invalidate the old worker. The check is performed under select_for_update in the guarded Outbox transition, so acknowledgement/retry/quarantine cannot succeed with an expired token.

**Atomic dispatch consequence:** If a lease expires during synchronous Inbox/Consumer work, the final Outbox acknowledgement fails inside the same outer transaction. The Inbox receipt and domain writes therefore roll back together; the row remains recoverable through expiry/reclaim. A stale worker cannot publish after expiry merely because no successor has claimed yet.

**Verification:** run [46895162847](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46895162847) (run #129) passed 138 selected Orders/Stores/Logistics tests, Django system check and migration consistency. New regressions verify that (1) an expired token cannot acknowledge before reclaim and (2) dispatch whose lease expires before acknowledgement rolls back Inbox receipt and domain work. Focused CI only; not Full Suite, multi-process race proof or production validation.


**LOG-763 — Competing-worker claim verification (2026-12-02):** The focused PostgreSQL workflow now explicitly includes `orders.tests.OutboxClaimConcurrencyTests`. Run [46896539810](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46896539810) (run #132) passed **139 selected tests**, including `test_two_workers_cannot_claim_the_same_unexpired_event`, using two independent PostgreSQL backend connections synchronized at a barrier. Exactly one worker claimed the event; the second received no claim; persisted attempt_count remained 1. Django system check and migration consistency also passed. Together with LOG-762, this verifies competing claims and expired-token rollback at the focused integration level. It is not Full Suite, load testing or multi-host production validation.


**LOG-764 — Worker behavior after lease loss during rejection handling (2026-12-02):** Run [46897363795](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46897363795) (run #134) passed **140 selected Orders/Stores/Logistics tests**, including the new regression that advances the operation clock beyond the lease after a non-retryable dispatch rejection. The worker's quarantine attempt is rejected by the strict lease guard; it leaves the row LEASED with the original attempt count/token unchanged and reports the event as deferred rather than mutating another worker's ownership. The same run includes the independent two-connection PostgreSQL claim race. Django system check and migration consistency passed. Focused CI only.


## LOG-765 — Concurrent duplicate dispatch with the same lease token (2026-12-02)

**Decision/evidence:** The internal dispatch adapter must remain safe when the same Outbox event and lease token are presented concurrently from independent workers/connections. Inbox receipt serialization and the guarded Outbox acknowledgement together ensure only one invocation can commit the domain processing and publish the Outbox event. The competing invocation cannot acknowledge after ownership has been consumed; it must not create duplicate domain effects.

**Verification:** run [46898666312](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46898666312) (run #136) passed **141 selected Orders/Stores/Logistics tests**, including `test_concurrent_dispatch_with_same_lease_processes_domain_event_once`. The regression uses two independent PostgreSQL backend connections synchronized at the Inbox receipt boundary and verifies one successful dispatch, one lease-lost/already-published rejection, one processed Inbox receipt, one Shipment, and a single Outbox attempt/publication. Django system check and migration consistency (`No changes detected`) also passed. Focused CI only; not Full Suite, load testing, or production multi-host validation.


## §141 — LOG-784 Owner-approved Recipient Authority and Final DeliveryProof Policy

**Binding logical policy approval; not a source-owner acknowledgement or executable interface contract.**

1. Final delivery requires a one-time credential/challenge scoped to the exact Shipment and FINAL_DELIVERY purpose, bound to the order-time authorized Recipient or a separately authorized delegate.
2. Tracking access is a separate purpose. OTP is not automatically required for tracking; if introduced, tracking and final-delivery challenges and consumption records are independent and non-substitutable.
3. Orderer, payer, buyer/account holder and Recipient are distinct. Guest Recipient is supported without a full account, but receives only the approved minimum view for the exact Shipment(s).
4. Delegate delivery requires an attributable and verifiable grant, scoped to the exact Shipment and delivery purpose, with bounded lifecycle and verifiable expiry/revocation/consumption. Phone possession or OTP alone never creates delegate authority.
5. **V1 delivery-mode correction:** LOG-599 / Architecture §124 makes the PinMarket-managed Courier operation the V1 last-mile operator. Store-managed and third-party-carrier delivery are not V1 default modes. Stores owns readiness, pickup authorization and handover; those facts are not final recipient delivery proof. A Store-nominated Courier remains subject to PinMarket Logistics eligibility, Assignment, Custody and final-proof controls.
6. Final DeliveryProof is Logistics-owned and Shipment-scoped. It must validate the FINAL_DELIVERY credential, separately authenticate the Courier, match that Courier to the recognized CurrentCustody holder at proof time, preserve valid Custody lineage, and record the permitted Recipient/delegate reference, attributable handoff time and location. OTP/code, GPS, Mission completion, Assignment closure or Notification submission alone is insufficient.
7. Orders owns immutable Recipient/contact/destination snapshots and the commercial VendorOrder status. Logistics cannot rewrite those facts or directly mutate Orders status. The Orders-owned shipped → completed transition must require the matching authoritative Logistics final proof for PinMarket-Courier delivery.
8. Identity/Accounts owns only verified-phone/OTP capabilities it actually exposes; Notification owns channel/provider delivery, receipts and retry. Logistics owns semantic challenge purpose, Shipment-level authorization/proof and notification intent, not a parallel sender.
9. Exact OTP parameters, fallback, grant issuer/consent, endpoint/payload/provider, privacy allowlist, retention, physical schema and transaction strategy remain open pending source-owner evidence, threat model and design gates.

**Evidence disposition:** owner approval is recorded as LOG-784. OP-20..OP-24 and OP-35 remain OPEN; no implementation, source-owner acceptance, physical design, migration, test or CI is implied. The inspected Orders source still allows shipped → completed without DeliveryProof; this remains CHANGE REQUIRED.


## §142 — LOG-785 Source Qualification: Identity / OTP / Notification

**Evidence status: current repository source qualified; external service contracts not qualified.**

- Accounts source (accounts/models.py, views.py, urls.py, managers.py, validators.py) demonstrates a password-authenticated User keyed by normalized Iranian mobile number. It does not demonstrate verified-phone provenance, OTP issuance/verification, challenge consumption, guest recipient authorization or delegate grants.
- UserAddress.phone_number is a delivery contact field and must not be treated as verified identity or authority.
- FreshMarket/settings.py contains no Notification app in INSTALLED_APPS; FreshMarket/urls.py has no Notification route; EMAIL_BACKEND is Django's console EmailBackend; requirements.txt has no dedicated OTP/SMS/Notification provider dependency.
- No notifications/, notification/ or support/ app directory is present in the current repository tree. This does not rule out an external service.
- Existing owner-dispatch records show D-ID/D-NOT NOT_PREPARED: no verified accountable recipient or approved route; no request sent/acknowledged. No owner or provider may be inferred from the code or repository name.
- Preserve LOG-784 semantics. Do not create a second sender in Logistics, do not assume OTP from password login, and do not select numeric OTP/security parameters, provider, channel, API, payload, schema, retention or retry behavior before authoritative evidence and threat-model approval.

The next source-contract step is blocked until a verifiable owner/service artifact or owner-authorized routing path is supplied. No implementation, migration, test or CI is implied by this section.

## §143 — LOG-786: Iran SMS provider and shared Notification logical contract

PinMarket is the product owner of shared Identity and Notification capabilities. Accounts owns account identity and verified-account-phone claims; Logistics owns Shipment-scoped final-delivery challenge and DeliveryProof; shared Notification owns transport/provider credentials/templates/receipts/retry. This is a logical ownership allocation and does not assert these services are already implemented in this repository.

Logical internal operation: `send_template(template_key, recipient, variables, idempotency_key, correlation_id)` and `get_delivery_status(provider_message_reference)`. Provider events must be authenticated (signature over raw body where supported), replay/idempotency protected and durably accepted before acknowledgement. Unknown submission outcome must be reconciled by idempotency/correlation reference before retry. Provider status never authorizes delivery completion.

Provider evaluation: Arianet is the first technical pilot candidate; Kavenegar is fallback. The provider is not selected, contracted or production-qualified. Arianet's published API documents scoped Bearer tokens, template sending, `client_reference` deduplication, message/batch status, price lookup and HMAC-SHA256 webhook signatures. Verify activation and actual delivery/egress before selection. See LOG-786 in Decision Log for candidate matrix and source URLs.

Do not put provider SDK/API keys in Logistics or Accounts; do not make the provider the source of truth for OTP validity; do not let Notification mark Shipment complete. Exact OTP controls, vendor contract, operational SLA, data retention and physical schema remain OPEN.

## §144 — LOG-787 Internal Identity, Delivery Challenge and Notification contracts

**Logical contract specification only — not an executable API, source-owner acceptance, schema or freeze.**

### Ownership
- Accounts is authoritative for canonical account identity and verified-account-phone claims it can prove. Login mobile normalization and successful password login are not verification evidence.
- Orders is authoritative for the immutable order-time Recipient/contact/destination snapshot and VendorOrder commercial status. Guest Recipient is supported.
- Logistics is authoritative for Shipment-scoped FINAL_DELIVERY challenge purpose/lifecycle, Recipient/delegate authorization, Courier/Custody matching and final DeliveryProof.
- Shared PinMarket Notification is authoritative for channel submission, provider adapters and credentials, template registry, submission reconciliation, delivery receipts and transport retries.
- SMS Provider is transport only; it has no authority to issue the authoritative challenge, validate Recipient/delegate rights, mutate Custody or complete Orders.

### Logical operation signatures
1. Identity read: `get_verified_phone_claim(account_ref)` → VERIFIED / NOT_VERIFIED / UNAVAILABLE with provenance/version metadata when available. A missing claim is not silently promoted.
2. Logistics challenge: `issue_delivery_challenge(shipment_ref, recipient_authority_ref, purpose=FINAL_DELIVERY)`; `verify_delivery_challenge(challenge_ref, submitted_code)`; one-time consumption. Exact payloads and parameters remain undecided.
3. Notification send: `send_template(template_key, recipient, variables, idempotency_key, correlation_id)` → ACCEPTED / REJECTED / UNKNOWN and optional provider reference.
4. Delivery query: `get_delivery_status(provider_message_reference)` → QUEUED / SENT / DELIVERED / FAILED / UNKNOWN.
5. Callback verification: `verify_webhook(raw_body, headers)` → authenticated normalized event or rejection; verify raw-body signature, replay/idempotency and durable acceptance before acknowledging.

### Interaction and safety invariants
- Logistics must authorize the Shipment and Recipient/delegate before requesting a notification. Notification receives only minimum destination/template variables and correlation/idempotency references.
- An UNKNOWN submission outcome is reconciled using the same idempotency/correlation identity before any resend. It does not justify generating a new challenge.
- Provider acceptance, SENT, DELIVERED, DLR or webhook event is transport evidence only. It never proves human possession, Recipient authority, physical handoff or order completion.
- Final DeliveryProof still requires the LOG-784 one-time FINAL_DELIVERY challenge, independently authenticated Courier, exact recognized CurrentCustody holder, authorized Recipient/delegate and attributable handoff time/location.
- Orders alone owns the shipped → completed transition and consumes the matching Logistics proof.

### Mock Provider test contract
A deterministic in-process fake may capture test submissions and return controlled ACCEPTED, REJECTED, UNKNOWN, QUEUED, DELIVERED and FAILED outcomes. It must support duplicate/replayed/out-of-order callbacks and invalid signatures for negative tests, and enforce logical idempotency. It performs no network request and sends no SMS. It cannot assert real delivery, verified-phone status, or final proof. It must never be the production fallback; production without an approved provider adapter fails closed.

### Open security and deployment decisions
OTP entropy/length, expiry, attempt/cooldown/rate limits, lockout/invalidation, secret hashing, delegate-grant source/consent/revocation, privacy allowlist/retention, callback replay window and exact timeout/reconciliation policy remain OPEN. The shared Notification package/deployment location must be determined in integrated PinMarket architecture; it is not automatically part of the Logistics Django app. No API version, payload schema, endpoint, ORM or migration is approved.

## §145 — LOG-788 FINAL_DELIVERY OTP threat model and proposed security controls

**Logical security requirements and proposed values only; not an approved/frozen executable contract.**

### Threat coverage
Protect the Shipment/Recipient authority, one-time challenge secret and consumption state, authenticated Courier and CurrentCustody lineage, immutable Recipient snapshot, provider credentials and privacy-sensitive transport/audit metadata. Threats include online guessing, replay/concurrent verification, cross-Shipment or purpose substitution, Recipient/contact substitution, stolen Courier sessions, former-Courier use after Custody change, SIM swap/number recycling, SMS bombing/cost abuse, provider timeout/duplicate submission, forged/replayed callbacks, log/support leakage and account enumeration.

### Proposed challenge policy (owner approval required)
- 6 decimal digits, including leading zeroes, generated with an OS-backed cryptographically secure random source.
- Expires 5 minutes after first issue; resend does not extend expiry.
- Maximum 5 incorrect attempts per challenge; atomic counter and one-time consume.
- Resend cooldown 60 seconds; resend the same active code/challenge and do not reset attempts or expiry.
- Proposed new-generation limits: 3 per Shipment / 30 minutes; 5 per destination / 30 minutes and 10 / 24 hours.
- Proposed aggregate verification limits: 10 failed attempts per Shipment / 15 minutes; 20 per destination / 15 minutes; secondary IP limit 30 / 15 minutes. IP is supplementary because NAT/shared networks can create false positives. Per-Courier and global provider/spend limits require operational calibration.
- Lock only the exhausted challenge; use bounded progressive backoff rather than indefinite Recipient/account lockout.
- These values are a starting recommendation, not owner-approved behavior. Calibrate against expected Courier stop volume, abuse cost and provider limits before implementation.

### Cryptographic and concurrency requirements
Generate from a cryptographically secure source. Persist only keyed HMAC(code) with domain-separated challenge/Shipment/purpose/authority inputs; never persist plaintext or a plain unsalted hash. Keep HMAC pepper in deployment secret storage with key versioning/rotation. Compare in constant time. Challenge references must be unguessable and are not bearer credentials. Attempt increment, expiry check, consumption and successful proof linkage must be race-safe; concurrent submissions may create at most one successful consumption/proof.

### Lifecycle and invalidation
The challenge is Shipment-, FINAL_DELIVERY-purpose- and Recipient/delegate-authority-bound. Invalidate on expiry, Shipment cancellation/supersession, authorized Recipient/contact amendment, delegate grant expiry/revocation and CurrentCustody holder change. Tracking/login/account-verification codes are non-interchangeable. A resend while active reuses the same code and expiry; an UNKNOWN transport result is reconciled before retry and does not mint a new code.

### Provider and failure behavior
No provider outage, timeout, missing DLR or failed callback permits manual/unverified completion. Keep the Shipment incomplete and surface an operational failure. Provider acceptance/delivery remains transport evidence only. Authenticate callbacks over exact raw body where supported, verify signed timestamp when provided, deduplicate event IDs and persist before acknowledgement. Provider-specific replay window and timeout values remain OPEN until final vendor contract.

### Privacy
Never log OTP, full phone, provider secret or raw personal payload. Use keyed destination fingerprints for rate-limit grouping; restrict diagnostic and support access. Retention/deletion duration for challenge metadata, security events, provider references, DLR and audit evidence remains OPEN pending Iran-specific legal/privacy review. No blanket retention period is selected.

## §146 — LOG-789 DelegateGrant lifecycle and authorization contract (logical only)

**Status: proposed logical contract; not owner-approved, source-owner accepted, API-frozen or physically designed.**

### Authority
Orders supplies current immutable Recipient authority reference/version for the exact Shipment and any authorized amendment. Only that current Recipient may grant, unless Orders exposes a separately attributable representative-authority fact. Orderer, payer, buyer/account holder, Store, Courier and support have no implied authority. Accounts/Identity must provide verified account-phone provenance where account step-up is used; a guest Recipient requires an authoritative Shipment-scoped guest capability. Neither capability is evidenced in current source. OTP/phone possession is a channel-control factor only; explicit grant action in a valid Recipient context creates authority.

### Conceptual operations (not API signatures)
1. create_delegate_invitation(shipment_ref, recipient_authority_ref, delegate_contact_ref, expiry): authorize current Recipient, enforce one pending invitation and emit minimum-data Notification intent.
2. accept_delegate_invitation(invitation_ref, delegate_contact_proof): bind explicit acceptance to nominated contact; activate only if Shipment and grantor authority remain current.
3. revoke_delegate_grant(grant_ref, actor_authority_ref, reason): grantor or delegate may withdraw before consumption; no support impersonation.
4. get_active_delegate_authority(shipment_ref): return only current grant needed for final-delivery authorization.
5. consume_delegate_grant_with_delivery_proof(grant_ref, challenge_ref, courier_auth_ref, custody_ref, handoff_evidence): atomically verify grant/challenge/Custody and persist exactly one DeliveryProof.

### Invitation and acceptance security
Invitation is bound to one Shipment, intended contact and grant reference; its reference is unguessable, one-time and not sufficient as a bearer credential. Delegate explicitly accepts and proves control of nominated contact. PENDING_ACCEPTANCE conveys no access or delivery authority. If challenge-based, use separate DELEGATE_GRANT and DELEGATE_ACCEPT purposes; neither substitutes for FINAL_DELIVERY, tracking, login or account verification. Shared Notification transports only after Logistics authorization. UNKNOWN send outcomes reconcile under the same idempotency/correlation identity; do not mint duplicate grants/tokens because a provider response is ambiguous. Do not reveal whether nominated contact maps to an existing account.

### Lifecycle and delivery
States: PENDING_ACCEPTANCE -> ACTIVE -> CONSUMED, with REVOKED, EXPIRED and SUPERSEDED terminal alternatives. Recommended scope: one Shipment, one delegate, FINAL_DELIVERY only, no re-delegation; one pending and one active at a time. Pending replacement does not revoke current active grant; valid acceptance atomically activates replacement and supersedes old grant. Grantor/delegate may revoke before consumption. Recipient/authority amendment, Shipment cancellation/supersession and expiry invalidate pending/active grants. Delegate contact change requires a new grant. CurrentCustody change invalidates the outstanding FINAL_DELIVERY challenge, not the grant itself. Grant consumption occurs only with durable DeliveryProof creation; revocation-versus-consumption and concurrent proofs require one transactional winner.

A delegated proof references exact active DelegateGrant and Recipient authority, FINAL_DELIVERY challenge, independently authenticated Courier, recognized CurrentCustody holder/lineage and attributable handoff time/location. OTP, invitation acceptance, provider delivery status or GPS alone is insufficient. Orders remains sole owner of commercial shipped -> completed.

No physical model, endpoint, API payload, transport, provider, key, migration, test or implementation is selected. Authority source, numeric expiry, legal/privacy retention and deployment boundary remain OPEN.

## §147 — LOG-790 Recipient Amendment and stale authority contract (logical only)

**Status: proposed logical consistency contract; Orders policy/source acceptance and physical concurrency design OPEN.**

### Request versus committed amendment
Orders is the only authority that validates and commits a Recipient amendment. The request, approval decision and committed amendment are distinct. Pending/rejected/withdrawn requests have no effect on Logistics grants, challenges, Assignment or Custody. Orders must attribute the requester and enforce its own eligibility, timing, consent and field-scope policy; buyer/orderer/payment/account status alone is not proof of amendment authority.

### Authoritative amendment fact
The committed fact is scoped to the exact fulfillment/Shipment and carries a monotonic Recipient authority version, amendment reference, prior-version reference and idempotent event identity. Logistics consumes only committed authoritative facts, rejects stale/out-of-order versions and never edits Orders snapshots. Do not copy unnecessary Recipient personal data into Logistics.

### Invalidation and reauthorization
On committed version change, invalidate old-version pending/active DelegateGrants and all outstanding FINAL_DELIVERY challenges, including issued-but-unused OTPs. New challenges bind Shipment + purpose + current Recipient authority version + exact DelegateGrant when delegated. OTP possession, SMS delivery or an invitation cannot revive old authority. New Recipient authority must be established through the approved Orders/Identity path before a new challenge/grant is allowed.

### In-flight custody and proof race
Amendment does not transfer Mission, Assignment, Courier or Custody. If a Courier is en route/holding Custody, old-authority delivery is blocked and the existing exception/reconciliation path applies; any new hold/reroute status requires separate approval.
The linearization rule is authoritative durable commit order: amendment first rejects old-version proof; proof first remains immutable and a later amendment cannot rewrite it. Concurrent overlap requires a cross-domain fencing/linearizable current-version check. If that guarantee cannot be established, fail closed. Event consumers are monotonic/idempotent and cannot let delayed events restore old authority. The physical mechanism (transaction, lock, shared database, synchronous source check or outbox/inbox) is not selected.

### Scope and open matters
Orders must explicitly define which Shipment(s) an amendment affects; Parent Order edits do not silently fan out to all VendorOrders/Shipments. Post-completion correction/dispute is separate from amendment and preserves original DeliveryProof. Actor eligibility, cutoff, consent, representative authority, event guarantees, multi-Store scope, in-flight operational handling, new Recipient identity proof, retention, API and physical design remain OPEN. No schema, endpoint, migration, test or implementation is approved.

## §148 — LOG-791 Orders Recipient Amendment source qualification

**Status: source inspection complete for the current Product/Orders main revision; amendment capability not evidenced; owner contract OPEN.**

Inspected Product/Orders main commit `1e0a46d5f47fc2f76c32cdeab16694a169a1d576`:
- Order model stores recipient first/last name, phone, address and optional coordinates on the parent Order; VendorOrder points to Order.
- Login-required checkout creates the Order and copies recipient details from the submitted form or the buyer's selected UserAddress.
- UserAddress edit operations modify the address book; no propagation into existing Orders was found.
- Inspected Orders routes/views expose no post-creation Recipient amendment command, policy or versioned event.
- Accounts User.mobile is a login identifier; no verified-phone provenance field was found in the inspected model.

**Contract consequence:** Logistics has no authoritative amendment command/event to consume today. LOG-790 remains a required future contract: only a validated, committed, attributable Orders amendment may advance recipient authority and invalidate prior DelegateGrant/FINAL_DELIVERY challenge versions. Do not infer amendment authority from buyer identity, store role, Courier, support, phone format or OTP possession. Do not treat a UserAddress edit or unapproved request as amendment.

**Required Orders owner decisions:** authorized requester(s) and evidence; buyer authority; allowed fields; cutoff by order/payment/fulfillment state; recipient consent/acceptance; per-VendorOrder/Shipment scope and multi-store fan-out; audit/history; monotonic version and idempotent event/replay contract; post-completion correction/dispute path. These remain OPEN. Guest checkout is not evidenced by the nullable Order.user field because the inspected checkout view requires login.

This is read-only source qualification, not API/schema design or implementation. Product repository untouched; no Logistics code/schema/migration/test/CI changed/run. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NO-GO.


## §149 — Recipient Amendment owner decision and consumption requirements (LOG-792)

**Status: REQUIREMENTS PACKAGE / OWNER DECISIONS OPEN / NO FROZEN CONTRACT.**

The authoritative order/fulfillment domain owns amendment eligibility, fields, lifecycle cutoff, consent, committed snapshot and event publication. Logistics owns only the effects on its Shipment-scoped Recipient authority, DelegateGrant, FINAL_DELIVERY challenge and DeliveryProof. Logistics must not create an alternate amendment command or treat an uncommitted request as authoritative.

The minimum source fact must identify the committed amendment, exact affected Shipment scope, prior/new monotonic authority versions, attributable actor/authority evidence, authoritative commit ordering and stable idempotency/replay identity. It must not copy unnecessary personal data. The source must provide a reliable fencing/linearization contract for races with final DeliveryProof; delayed event arrival cannot be substituted for commit order.

Owner decisions RA-01..RA-09 are listed in LOGISTICS_DECISION_LOG.md LOG-792. Until those are answered, actor policy, field policy, cutoff, consent, multi-Store fan-out, in-flight Operations path, retention, event guarantees and physical mechanism remain OPEN. No endpoint, schema, API, migration, test, CI or implementation is authorized.


## §150 — LOG-793: owner-approved amendment request initiators

The source-owned amendment policy may accept requests initiated by the current Recipient, buyer/orderer, or an explicitly authorized representative. These categories are permitted to initiate requests only; they do not independently approve or commit a change. The authoritative order/fulfillment source validates attributable authority for the exact order/fulfillment scope and publishes/ exposes only the committed authoritative amendment fact to Logistics. Logistics must ignore pending, rejected, withdrawn and uncommitted requests for authority-version and challenge/grant invalidation purposes. Exact authority evidence representation and source contract remain to be defined; RA-02..RA-09 remain open. No endpoint, payload schema, event guarantee, API or implementation is frozen.


## §151 — LOG-794: amendable-field validation requirements

The owner-approved amendment field set is Recipient name, Recipient contact/phone, delivery address and destination coordinates. The source contract must represent the intended field/group change without treating it as unrestricted replacement of the Recipient snapshot. A changed contact requires independent validation evidence. Address and coordinates must be coherent as one destination, and a destination change must be checked against Logistics serviceability before the authoritative order/fulfillment source commits the amendment. Exact validation evidence, serviceability response semantics and payload shape remain undefined and are not frozen here. RA-03..RA-09 remain open; no endpoint/schema/API or implementation is authorized.


## §152 — LOG-795: Recipient Amendment cutoff and in-flight contract requirements

The source contract must distinguish normal amendments committed before verified Store-to-Courier handover from exceptional post-handover Operations handling. Payment, Store acceptance/preparation, Courier assignment or en-route status alone must not be treated as the cutoff. For an assigned/en-route Courier, the consumer contract must provide enough authoritative change/version context to re-qualify the active Mission/Assignment and prevent silent instruction replacement. After physical handover, no normal amendment event is accepted; any separately authorized Operations exception requires explicit authority, feasibility/safety review and audit. After delivery completion, only a separate dispute/record-correction process may apply, without rewriting immutable delivery evidence. Exact event, fencing, payload and exception semantics remain undefined and unfrozen. RA-01..RA-03 are closed; RA-04..RA-09 remain open.


## §153 — LOG-796: no separate new-Recipient consent contract in V1

The V1 integration contract must not introduce a dedicated new-Recipient consent/acceptance handshake, challenge, endpoint or event solely for a Recipient-name/contact amendment. This deferral does not remove requester-authorization checks, source-owned validation and commit, or ordinary field-specific validation for changed contact data. Absence of a separate consent flow must not be represented as proof of consent. Existing FINAL_DELIVERY authority and proof contracts remain unchanged. Reassessment is deferred to a later version if supported by operational, privacy, security or legal evidence. No payload or event shape is frozen; RA-05..RA-09 remain open.


## §154 — LOG-797: committed amendment must carry explicit Shipment scope

For V1, the source-owned committed Recipient Amendment fact consumed by Logistics must identify the exact affected Shipment scope. The default is the single Shipment to which the amendment request relates. A parent Order containing multiple Stores/Shipments does not authorize implicit fan-out to sibling Shipments.

Logistics applies authority-version advancement, stale-grant/challenge invalidation and in-flight operational re-qualification only to the explicitly identified Shipment scope. Any future amendment affecting multiple Shipments must explicitly enumerate/identify that scope under a separately approved contract; no such bulk contract is frozen here. Exact event/payload representation and source fencing semantics remain undefined. RA-01..RA-05 are closed for V1 (RA-04 deferred); RA-06..RA-09 remain open. No endpoint, schema or implementation is authorized.


## §155 — LOG-798: in-flight and post-handover amendment exception requirements

Before verified Store-to-Courier handover, a committed amendment affecting an assigned/en-route Courier must carry sufficient authoritative version/scope context for Logistics to re-qualify the exact active Mission/Assignment and revised destination. An in-flight instruction must not be silently replaced.

After handover, the normal amendment path is closed. Any exceptional post-handover change must be explicitly authorized through Operations. Until that decision is made, stop delivery to the former Recipient/destination and preserve the Courier as current Custody holder. The decision must be attributable to an authorized decision-maker and include safety/feasibility review, selected disposition (continue to amended destination, controlled route change, or return), rationale and audit evidence. No integration may infer automatic reassignment, Custody transfer, route change or return; each requires separate explicit authorization and evidence.

This does not freeze an event/payload, endpoint, state machine, physical mechanism or source-side amendment capability. RA-01..RA-06 are closed for V1 (RA-04 deferred); RA-07..RA-09 remain open. Contract Freeze and implementation authorization remain NO-GO.


## §156 — LOG-799: audit and data-minimization contract requirements

Any future source/consumer integration supporting Recipient Amendment and Operations exceptions must provide sufficient attributable references for audit: requester identity/category and authority evidence; prior/resulting authority versions; relevant timestamps; reason and validation/review outcomes; decision result; responsible decision-maker and authority; and Operations disposition/rationale/actions when applicable.

Audit history must be append-only and must not rewrite prior handover, Assignment, Custody or DeliveryProof facts. Integration payloads and application logs must exclude OTPs, passwords, secret keys, authentication credentials and unnecessary raw personal/contact data. Use minimum necessary data and attributable references.

No retention duration, deletion schedule or legal basis is approved here; these remain subject to applicable legal/regulatory requirements and the platform's approved retention policy. No payload schema, API, storage mechanism, security technology or implementation is frozen. RA-01..RA-07 are closed for V1 (RA-04 deferred; RA-07 retention duration deferred); RA-08..RA-09 remain open. Contract Freeze remains NO-GO.



## §157 — LOG-800: minimum Recipient Amendment event-consumption guarantees

A future source/consumer contract for committed Recipient Amendment facts must guarantee:

- unique event identity and exact Amendment identity;
- explicit, exact Shipment scope;
- comparable prior and resulting Recipient-authority versions;
- publication/consumer visibility only after authoritative source commit;
- idempotent consumer behavior under duplicate delivery/replay;
- authoritative commit ordering that does not rely on message arrival time;
- a source-of-truth reconciliation path for the current committed version/state.

These are mandatory logical acceptance criteria. The source and Logistics owners must define the concrete event/payload representation, ordering/fencing semantics, reconciliation query, retry behavior and transport in a later contract-design stage. No API, schema, broker, outbox, transport or implementation is frozen by LOG-800. RA-01..RA-08 are closed for V1 (RA-04 consent workflow deferred; RA-07 retention duration/legal basis deferred); RA-09 remains open. Contract Freeze remains NO-GO.



## §158 — LOG-801: post-delivery Correction and Dispute integration requirements

Any future integration supporting post-delivery handling must preserve the distinction between:

- **Correction Record:** additive correction referencing the original record and exact Shipment, with prior/corrected information, reason, requester, authorized reviewer/decision and timestamp. It must not mutate historical order/event/handover/Custody/DeliveryProof facts or be interpreted as proof of recipient identity change or delivery to another person.
- **Dispute Case:** claim referencing the original Shipment and DeliveryProof, with claim category, evidence references, authorized Operations review and separately recorded outcome (SUBSTANTIATED, REJECTED or INCONCLUSIVE/UNRESOLVED). Opening/resolving a dispute must not delete/invalidate proof or silently reverse the historical delivery fact.

Buyer, current Recipient or explicitly authorized representative may submit; submission is not acceptance. Final disposition requires authorized Operations authority. Refund, compensation, liability allocation and financial remedy integrations are out of scope for RA-09. No API, event, payload, schema, transport, workflow or implementation is frozen. Filing window, retention duration and legal basis remain deferred. Contract Freeze remains NO-GO.



## §159 — LOG-802: Recipient Amendment source/consumer reconciliation blockers

RA-01..RA-09 and LOG-790 have been reconciled into a consistent logical baseline, but the source/consumer contract is not ready for freeze. It must resolve all four blockers:

1. **Order-to-Shipment mapping and source capability:** the source qualification in §148 found parent-Order recipient attributes, no evidenced post-creation amendment command and no versioned amendment event. Orders must define how the exact affected Shipment's authoritative recipient snapshot/version is represented and committed, with no implicit sibling fan-out.
2. **Amendment/DeliveryProof linearization:** event ID, commit-after-publication, ordering, idempotency and reconciliation from §157 are necessary but insufficient. The source and Logistics must establish a single durable winner between amendment commit and final DeliveryProof creation under concurrent overlap. Arrival order is not authoritative; fail closed if fencing/current-version proof is unavailable.
3. **Destination serviceability handshake:** Logistics qualification must be bound to the exact Shipment, candidate destination and relevant version/commit attempt, with explicit freshness/expiry/revalidation semantics before Orders accepts the amendment.
4. **Post-handover exception authority:** an Operations disposition must be attributable, scoped and bound to the authoritative Recipient authority/version and subsequent final-delivery proof rules. It must not bypass Orders ownership, silently transfer Custody or rewrite prior history.

Post-delivery corrections are additive and cannot overwrite Orders-owned source facts; such a correction must be accepted by the authoritative owner while retaining the original historical value. Dispute cases remain separate Operations adjudications; financial remedies are out of scope.

No API, endpoint, event envelope, payload schema, transport, broker/outbox, fencing implementation, transaction, model, migration or code is frozen or authorized. Contract Freeze remains NO-GO pending resolution and owner review of these four items.



## §160 — LOG-803: proposed source/consumer mapping for Parent Order and Shipment Recipient authority

**PROPOSED LOGICAL CONTRACT — OWNER CONFIRMATION REQUIRED; NOT FROZEN.** Recommended source semantics:

1. Parent Order recipient fields represent the original checkout-time recipient intent/snapshot and remain historically attributable.
2. The authoritative Orders/fulfillment source establishes an independent initial Recipient-authority snapshot/version for each exact fulfillment/Shipment scope when that scope is established.
3. Every committed amendment must identify exactly one affected source Shipment/fulfillment scope by default and advance only that scope's authority version. No implicit parent-order fan-out or sibling update is permitted.
4. Logistics binds its operational Shipment to the source's stable scope reference and consumes only committed source snapshots/versions. Its local data is a projection, not an alternate authority.
5. A request submitted before the exact Shipment scope can be identified may be retained as a request, but must not be committed/published as a Shipment amendment or advance Logistics authority until the source resolves the exact scope.
6. A later parent-level edit/display update must not silently overwrite Shipment-scoped authority already established; a Shipment amendment must not rewrite the original checkout snapshot.

The source must define the stable scope identity, mapping lifecycle and behavior when a request predates Shipment creation. This does not assume the current Orders code supports the capability: the source inspection recorded in §148 found no post-creation amendment command/versioned event. No identifier format, endpoint, payload, event envelope, schema, transaction, transport or implementation is selected.


## LOG-804 — V1 Orders ↔ Logistics Recipient instruction boundary (2026-12-03)

The V1 integration requirement is intentionally narrow: Orders is the source of truth for checkout Recipient details and for any pre-handover correction it accepts. Logistics must consume only the current authoritative delivery instruction available through an approved source path; it must not invent an amendment endpoint/event, infer a new Orders capability, or maintain a competing editable authority. If the destination changes, Logistics performs a basic feasibility/serviceability recheck before acting. Once verified physical Store-to-Courier handover occurs, normal changes stop; an exceptional operational response is manual, Operations-authorized and minimally audited while preserving Courier Custody and immutable handover/DeliveryProof evidence. If the current authoritative instruction or its applicability cannot be established, fail closed.

Deferred beyond V1: dedicated Recipient Amendment command/event contract; per-Shipment authority version/snapshot mapping as a formal cross-domain requirement; amendment-vs-DeliveryProof fencing/linearization protocol; detailed freshness tokens/qualification bindings; post-delivery Correction Record/Dispute Case integrations; and extensive amendment audit-retention/legal contracts. LOG-802's four blockers and LOG-803's proposed mapping are not V1 contract-freeze blockers. Revisit only if advanced amendment is prioritized. No endpoint, payload, schema, transport, outbox/broker, adapter or implementation is selected or authorized.


## LOG-805 — OP-18 V1 integration scope proposal (2026-12-03)

Proposal only: V1 requires no new external Operations override API, event, notification or cross-domain integration for one-sided Courier handoff. Existing bilateral authenticated RELEASE/RECEIPT remains the only Custody-transfer evidence. An unresolved case stays REVIEW_REQUIRED and the prior recognized Courier remains canonical. Operations may review and coordinate via existing authorized operational processes, but an Operations request/result alone cannot advance Custody. Defer any override command/event, evidence-adjudication contract, independent approver identity, manual-resolution record and alternate transfer lineage to post-V1. This proposal does not supersede the 2026-12-02 owner-approved OP-18 policy; explicit owner decision required. No contract/API/payload/transport/schema or implementation is frozen.


## LOG-806 — OP-14 Assignment/Custody contract evidence (2026-12-03)

The current internal boundary is confirmed by a focused regression: accepting an Assignment for Courier B does not change Shipment Custody from Courier A, and B cannot initiate a further handoff as current holder. Only the existing bilateral authenticated RELEASE/RECEIPT process can advance Custody. No new cross-domain contract is required for this assertion. Final delivery must eventually bind to the exact Shipment's recognized CurrentCustody holder, but the current tree has no DeliveryProof path to integrate or test; that contract remains a separate future Gate. Test commit `cccc3fb2c81cd92d17ee5ff1dadc454c310b721e`; execution and CI pending.


## LOG-807 — REVIEW_REQUIRED integration boundary (2026-12-03)

No new cross-domain integration is introduced. The Logistics handoff service enforces PENDING-only assertion submission from the exact named Couriers and requires both RELEASE and RECEIPT before Custody transfer. REVIEW_REQUIRED cannot be advanced through ordinary Courier submissions; the prior holder remains canonical. PostgreSQL raw-SQL tests and a new service-path regression cover this fail-closed behavior. Test commit `d16f4fdf40901d3666b357d4dc80d8101b698e5b`; execution/CI pending. The separate OP-18 manual Operations path still requires its approved authority/evidence/audit/separation-of-duties design and is not implemented.

## LOG-808 — concurrent assertion idempotency contract evidence (2026-12-03)

No external or cross-domain contract changes. The internal service contract remains idempotent for an exact repeated assertion request: concurrent identical requests using the same idempotency key should resolve to the same immutable evidence row, not duplicate evidence. A new PostgreSQL race test captures this oracle, including one create/one replay and no Transfer from a one-sided assertion. Test commit `3b461280f6beaf316e4aa9bc6a830e0956756c17`; execution/CI pending. This does not claim a test pass or alter the supported request payload, API, transport or schema.

## LOG-809 — CI test-only correction (2026-12-03)

No cross-domain contract change. The two LOG-808 workflows both passed the newly added same-key concurrent replay test but failed on the prior concurrency regression's missing local holder assertion helper. Added the helper to the test class; commit `42a5df7aad941688b2db0a697bcf1f80768feaf9`. CI rerun pending. No Orders, Stores, Accounts or Notification integration behavior changed.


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

## LOG-815 — قرارداد مصرف خصوصی Evidence بین Logistics و MediaAssets (2026-12-03)

**قرارداد منطقی پیشنهادی بر اساس تصمیم مالک؛ هنوز API/serializer/schema منتشرشده یا پیاده‌سازی‌شده نیست.**

### MediaAssets provider contract
- قابلیت جداگانه‌ای مانند `PrivateEvidenceAsset` و service port مستقل ارائه کند؛ از `MediaAsset` فعلی و مسیر Catalog rights review استفاده نشود.
- ورودی V1: تصویر ثابت JPEG/PNG/WebP. فایل اصلی بدون normalization/re-encoding ذخیره و SHA-256، MIME تشخیص‌داده‌شده، byte size، ابعاد، uploader و timestamp ثبت شود.
- از private storage backend مشترک استفاده شود، اما namespace و lifecycle فایل Evidence مستقل باشد. derivative/preview در V1 لازم نیست؛ در صورت افزودن بعدی باید غیراثباتی و جدا از original معرفی شود.
- عملیات ingest باید active authenticated actor را ثبت کند. read باید فقط از service خصوصی و با actor/context ثبت‌شده انجام شود. storage key، مسیر filesystem، public URL و URL پایدار مستقیم افشا نشود.
- metadata و access audit append-only باشند. حذف تنها از retention workflow مصوب؛ تا پیش از سیاست retention/legal hold، حذف خودکار یا endpoint حذف فعال نشود.

### Logistics consumer contract
- Logistics قبل از هر read، مجوز مربوط به پرونده و رابطهٔ کاربر با آن را بررسی می‌کند؛ MediaAssets مجوز Custody را تفسیر نمی‌کند.
- `CustodyReconciliationEvidence` شناسهٔ opaque asset را نگه می‌دارد و provenance، evidence class، observed_at، submitted_at، observer و submitting principal را ثبت می‌کند.
- هر asset دقیقاً یک Evidence record و یک Case را پشتیبانی می‌کند؛ reuse بین Shipmentها/پرونده‌ها ممنوع است.
- MediaAssets اصالت بایت ذخیره‌شده را فراهم می‌کند؛ Logistics تطبیق hash snapshot، منشأ، هویت، زمان، ارتباط Shipment/Handoff و admissibility را کنترل می‌کند.
- فایل تصویر فقط یک ضمیمهٔ قابل بررسی است و به‌تنهایی شاهد کافی یا انتقال Custody محسوب نمی‌شود. GPS، Mission، Assignment، timeout، Store handover و Courier assertion به‌تنهایی proof نیستند.

### خطایابی و اتمیک‌بودن
- فایل‌سیستم و DB تراکنش مشترک ندارند. پیاده‌سازی باید idempotency، transaction orchestration و compensating cleanup برای شکست قبل/هنگام commit را مشخص کند؛ orphan scan/reconciliation نیز باید قابل آزمون باشد.
- تست‌ها باید hash اصل فایل، عدم re-encode، MIME spoofing، تصویر خراب/animated/pixel bomb، سقف اندازه، unauthorized read، cross-case reuse، عدم public exposure، append-only audit، DB mutation/deletion و cleanup در rollback را پوشش دهند.
- هیچ endpoint یا API contract اجرایی در LOG-815 ادعا نمی‌شود. retention، legal hold و admissibility classes همچنان gate هستند.

## LOG-827 — OP-18 command authorization and cross-domain transaction contract

### Authorization source
Accounts owns identity. Signed header carries USER actor ID; PostgreSQL rechecks active Accounts state. Courier commands require actor ID to match exact Courier principal on locked Handoff/Assignment. Operations commands lock and re-read current LogisticsOperationsMembership; caller-supplied roles/permissions are never trusted.

Admin/Supervisor open Case and record inspection/evidence; Admin alone resolves and manages retention; Admin/Auditor read Evidence, with Supervisor read only for same assigned Case/inspection task; Operator has no OP-18 authority. No new role or cross-domain sender is added.

### MediaAssets boundary
Logistics owns Case, inspection Evidence, admissibility, Shipment/Handoff provenance, resolution and deletion authorization. MediaAssets owns private original bytes, READY state, digest integrity, private stream, per-read access audit and idempotent physical deletion. RECONCILIATION_EVIDENCE_ATTACH references exact inspection Evidence plus opaque asset UUID and digest; bytes do not move into Logistics. Existing Catalog/Store MediaAsset and rights-review workflow is not reused.

### Atomicity and failure
Signed command transaction writes Logistics domain state, append-only audit/retention facts and durable command outcome together. No filesystem/object-storage I/O inside it. Upload remains PENDING intent → private byte write/validation → READY finalization → Evidence attach, with compensating cleanup/orphan reconciliation. Deletion remains explicit authorization → MediaAssets recheck of Case closure/180-day retention/active Hold/references → DELETE_PENDING → idempotent byte deletion → FILE_DELETED acknowledgement. Crash after byte deletion but before acknowledgement must be retryable. Exact race between new Legal Hold and deletion entering DELETE_PENDING remains open before Physical Design Freeze.

### Shared lock order and source mismatch
Affected Shipment rows lock first in ascending PK order, then Mission, Handoff, Case, Custody/Transfer lineage, Assignment, Evidence/Resolution/retention and private asset metadata. Current Assignment closure locks Mission/Assignment before Shipment and must be refactored before signed boundary is enabled. It must derive current holder from latest Transfer, not root ShipmentCustody alone. No Orders/Stores/Catalog ownership changes.

### Runtime trust boundary
Existing Django Handoff ORM writes cannot coexist with revoked direct Runtime DML. Replace all OP-18 write paths, including Courier initiation/assertion, with command-specific signer adapters before revoking DML on protected tables. Runtime gets only EXECUTE on logistics_security.consume_signed_command(bytea, bytea) and minimum read grants. Dedicated NOLOGIN verifier/owner, separate migrator, fixed safe search_path and no PUBLIC EXECUTE are required. Catalog proof is precedent only; Logistics needs its own PostgreSQL 18 proof and role provisioning.

## LOG-828 — Shared Shipment-first locking across Logistics integration paths

For a Shipment-affecting transaction, the owning service must resolve immutable identifiers without locking dependent rows, then lock all affected Shipment rows in ascending internal PK order before locking Mission/Offer/Assignment or Pickup/Custody dependent rows. After acquiring locks, revalidate the exact manifest/Shipment membership and status.

- Dispatch offer issue/accept: Shipment set → Mission → Offer → Assignment.
- Assignment closure/request: complete sealed-manifest Shipment set → Mission → Assignment.
- Courier arrival/receipt/reconciliation: exact Shipment → Mission → Assignment → PickupAttempt/evidence.
- Orders revocation consumer: Inbox event → exact Shipment → Mission(s) → Offer(s) → Assignment(s) → PickupAttempt(s).
- Custody handoff: Shipment → handoff/lineage/replay-related rows.
- Mission manifest creation already locks its referenced Shipment set before creating Mission/manifest records.

Multi-Shipment operations must sort Shipment PKs ascending. An immutable root ShipmentCustody is genesis evidence; current holder is the latest Transfer receiver. External file/object-storage I/O remains outside the database transaction.

This protocol removes the previously observed application-level lock inversions in the reviewed paths. It does not authenticate arbitrary SQL writers or replace the future OP-18 Runtime DML boundary, deferred constraints or two-connection PostgreSQL proof. The Inbox event is intentionally the outer integration lock for both revocation consumption and recovery; sibling-event cross-lock behavior remains a separate audit item.

**CI PASSED:** Logistics Validation #99 (run 47003431299) — 112 Logistics tests; Orders Logistics Focused Validation #171 (run 47003431289) — 166 focused Orders/Shipment tests. Django configuration and migration-consistency checks passed in the Logistics workflow. These are the exact scopes run; this is not a claim that the entire repository test suite ran.

## LOG-829 — Orders recovery and OP-18 cross-service contracts

### Orders sibling revocation recovery
A multi-event recovery must lock all candidate Inbox rows first (sorted by Inbox PK), then all affected Shipment rows (sorted by internal PK), then Mission, Assignment, PickupAttempt and supporting evidence rows (each class sorted). Preflight reads are non-authoritative; revalidate event payload identity, source authorization UUID, generation, vendor order, snapshot schema/digest, event status/error, exact sealed manifest and prior audit after locks. No new Inbox row may be locked after Shipment/domain locks. Late arrivals remain unresolved for a later pass. This is required to remove the current event→domain→sibling-event deadlock cycle.

Ordinary event consumption remains one Inbox row → one Shipment → Mission/Offer/Assignment/PickupAttempt and is compatible with the multi-event prefix.

### Courier handoff
The releasing Assignment may be CLOSING after a close request and still provide its exact RELEASE while it remains the current holder. It must not be CLOSED or RECONCILIATION_REQUIRED. The receiver must remain ACCEPTED/ACTIVE, have an active Accounts principal and retain the exact Shipment in its sealed manifest at RECEIPT/Transfer commit. Operations transfer repeats receiver eligibility at resolution. If the receiver is no longer eligible, retain the physical assertion but do not append Transfer; route to the authorized Case flow once available.

Only the authorized Case-open command may atomically move PENDING Handoff to REVIEW_REQUIRED. A stale predecessor/eligibility conflict cannot leave a REVIEW_REQUIRED Handoff without exactly one matching Case.

### MediaAssets evidence contract and deletion race
Existing Catalog MediaAsset/derivative/right-review pipeline is not the OP-18 evidence store. Use separate byte-preserving PrivateEvidenceAsset capability; preserve original bytes/hash, no derivative/public URL, and per-read audit. Logistics authorizes case access; MediaAssets streams and audits. Failure to persist the access audit must fail closed before streaming.

LOG-817 retention policy is unchanged. DELETE_PENDING is cancellable; the proposed worker claim and external idempotent deletion are separate. A committed deletion claim as the cutoff after which new Legal Hold is rejected remains pending owner decision. Never hold database row locks during external storage I/O.

## LOG-830 — Recovery and Courier handoff runtime contract corrections

Orders recovery now uses a fixed candidate Inbox lock set before Shipment/domain locks. Sibling processing is restricted to those already locked event IDs; late events are deferred.

At Courier handoff completion, the receiving Assignment is revalidated for active status and exact sealed-manifest membership. The releasing Assignment may be CLOSING but not CLOSED/RECONCILIATION_REQUIRED. No Transfer is appended when receiver eligibility fails.

Predecessor mismatch now fails closed rather than persisting REVIEW_REQUIRED without a Case. The workflow explicitly includes recovery.py as a trigger. A real PostgreSQL two-connection recovery regression remains required.

## LOG-831 — Recovery lock-order regression contract

Recovery now exposes one internal lock-set operation that acquires the complete candidate Inbox IDs in deterministic PK order. A PostgreSQL concurrency regression verifies opposite caller ordering cannot create the previous A-waits-for-B / B-waits-for-A Inbox-lock cycle.

CI execution is still pending observation for the current HEAD. No deletion-claim race policy was implemented.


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


## LOG-834 — Orders revocation recovery identity correction (2026-12-03)

The Orders Inbox continues to identify a Shipment by its public reference. Recovery now explicitly resolves that reference to the Logistics Shipment row and uses the internal PK only for relational manifest membership queries. The resolution is a non-locking preflight read; the complete Inbox candidate set is still locked first in deterministic PK order, followed by Shipment and downstream domain locks. Source identity is revalidated after locks are acquired.

This correction does not change the Orders event contract or relax evidence requirements. The Handoff receiver regression now uses the approved Assignment closure service. CI qualification for the repaired HEAD is pending.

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


## LOG-839 — Cross-module lock boundary clarification (2026-12-03)

The audited Orders→Logistics adapter locks the exact Orders Fulfillment Authorization before resolving/creating a Shipment; revocation Inbox consumption locks Inbox event → Authorization → Shipment → sorted Logistics aggregate rows. Normal Dispatch/Pickup commands lock Shipment before their Logistics aggregate. The Logistics revocation guard reads durable Inbox lifecycle state without taking an Authorization row lock; no reverse Authorization↔Shipment lock edge was established in the inspected paths. Shipment's Orders/Store source identities are scalar references, not FKs. StorePackageHandover uses Store and FulfillmentAuthorization FKs, so those parent FK locks remain part of the Store evidence graph. See LOG-839 in `LOGISTICS_ARCHITECTURE.md` for the complete source audit and remaining caveats. This is not a physical design freeze or implementation authorization.


## LOG-840 — OP-18 commit-time contract crosswalk

At transaction commit, the proposed DB integrity layer validates the complete Shipment aggregate: Handoff final state, Case cardinality/status, Resolution cardinality/outcome, Transfer source XOR/cardinality, exact Shipment/Handoff/Case/Resolution/Assignment/Courier identity, authenticated bilateral assertions for normal transfers, and predecessor/sequence continuity. Required deferred trigger sources are Handoff, HandoffAssertion, Transfer, and the future Case and Resolution tables. The validator is relational defense-in-depth only; actor authorization and Shipment-first serialization remain the responsibility of the bounded signed-command/Runtime-DML boundary. See LOG-840 in `LOGISTICS_ARCHITECTURE.md`. No API or schema is frozen.


## LOG-841 — Cross-module event and authorization order

For Orders lifecycle processing preserve Inbox event → exact Fulfillment Authorization → Shipment → Mission → MissionOffer → Assignment → Pickup evidence. For privileged Operations recovery, first lock/revalidate actor User and Operations Membership, then the complete sibling Inbox event set, then every Shipment in the sealed Assignment manifest before Mission/Assignment. Store's independent Order → VendorOrder → Store → Authorization → readiness/handover order remains separate and Store writers must not acquire Logistics Shipment/Mission/Assignment locks. See LOG-841 in `LOGISTICS_ARCHITECTURE.md`; no cross-module API or schema is frozen.


## LOG-842 — Signed OP-18 command and authority lifecycle contract

### Runtime entrypoint

Proposed single Runtime-callable entrypoint: `logistics_security.consume_signed_command(envelope_bytes, signature_bytes)`. No direct Runtime DML on protected Custody/OP-18 records and no callable per-operation SQL functions. The verifier validates exact canonical bytes, Ed25519 signature, closed operation/version registry, key lifecycle, current actor authority, replay state and command-specific relational predicates; it executes the complete write set atomically and returns a typed durable outcome.

Envelope proposal: `PMLOGSGN` domain separation, canonical bounded big-endian encoding, operation/version, key ID, authenticated Accounts USER ID, internal Shipment aggregate ID, command UUID, globally unique random nonce, issued/expiry timestamps, correlation UUID and typed operation payload. Five-minute maximum validity and 30-second future skew remain candidate values pending qualification. Database time is authoritative.

### Eight operation boundaries

The eight commands and exact intended domain write sets are specified in LOG-842 of `LOGISTICS_ARCHITECTURE.md` and `LOGISTICS_DECISION_LOG.md`. No command directly mutates Mission, MissionOffer or Assignment. These remain separately controlled lifecycle writers; their records are locked/revalidated by Custody commands when relevant.

### Authorization lifecycle

A0 locks signing-key registry, actor Accounts User rows, Membership rows for privileged Operations commands, then reserves command UUID/digest/nonce. Courier commands do not lock Operations Membership. A0-M authority mutations lock the complete relevant User set sorted by PK, then corresponding Membership rows sorted by PK; actor/target and effective Admin set are re-read after locks.

Accounts deactivation/reactivation remains owner-open. Preferred proposal: suspend Membership on account deactivation but retain its row and role; reactivation of Accounts alone does not restore Logistics Membership. This is not approved. Effective Admin requires both User and Membership active.

### Cross-domain ownership

Private evidence bytes and asset lifecycle remain MediaAssets-owned. Logistics stores only opaque references, digest/provenance and append-only attachment/retention records. No storage/network I/O occurs under Shipment/Custody locks. DELETE_CLAIMED and FILE_DELETED are separate worker outcomes; authorization is not deletion.

### Required qualification

Exact binary widths/reason registries/payload schemas; key bootstrap/rotation/revocation; replay exact-retry, changed-payload, nonce collision, rollback and concurrent reservation; User/Membership revocation races; protected Runtime DML denial and SECURITY DEFINER hardening; overlapping command-pair and PostgreSQL 18 two-connection tests; independent security review. No OP-18 command or Logistics Runtime security capability is implemented by this contract.


## LOG-843 — Approved Accounts authority lifecycle contract (2026-12-03)

Owner-approved behavior: disabling an Accounts User atomically suspends the retained Logistics Operations Membership; re-enabling the Accounts User restores login only and does not reactivate Logistics access. A platform superuser must separately reactivate the retained Membership after verifying the target User is active. Membership row/role history is retained. Every authorization decision requires both User.is_active and Membership.is_active.

Account deactivation + Membership suspension share one transaction and the A0-M lock order (sorted User rows, then sorted Membership rows, then fresh validation). Accounts reactivation does not write Membership. Explicit Membership reactivation checks current superuser authority and target User active. This contract is approved policy; implementation, race tests and DB enforcement remain outstanding.


## LOG-844 — Protected lifecycle writer capabilities (design inventory)

The six custody-sensitive lifecycle capabilities identified in LOG-844 are Mission plan creation, Offer issuance, Offer acceptance, Courier Assignment closure request, Operations Assignment closure, and Orders revocation recovery. They remain distinct from the eight OP-18 signed commands. Their actor predicates, write sets, idempotency behavior and complete lock sets must be specified before physical design freeze.

Current source gaps include unsorted Shipment locking in Mission creation, late competing-Offer locks after Assignment insert, stale User checks for Courier closure, Operations permission checks after domain locks, and late Membership / sibling Shipment locks in recovery. See LOG-844 in the architecture and decision log for the source-grounded details. These are not proof of a live deadlock.


## LOG-845 — Orders / Stores / Logistics writer-boundary reconciliation

- Orders Inbox receive is a durable idempotent receipt; Inbox consume locks the event and then uses the Orders-owned read port to lock the exact Fulfillment Authorization. The revocation consumer proceeds Shipment → Mission → MissionOffer → Assignment → PickupAttempt and does not grant human Operations authority.
- Orders Outbox dispatch receives/consumes the Inbox event before acknowledging the leased Outbox row. Inspected Outbox claim/transition code does not call into Logistics while holding an Outbox row lock. Preserve this transport-only boundary; do not introduce an Outbox→Inbox/domain callback while retaining the current post-consumption acknowledgement order.
- Operations revocation recovery is distinct from normal event consumption: it requires A0-M actor authorization, complete A0-I candidate Inbox + exact Authorization locks, then complete manifest Shipment locks before Mission/Offer/Assignment/evidence.
- Store handover/non-handover evidence remains Stores-owned and uses Order → VendorOrder → Store → Authorization → readiness/nomination → evidence. Logistics validates exact Store evidence after its Shipment/Mission/Assignment/PickupAttempt scope; it must not mutate Store evidence.
- All these cross-module contracts remain design findings until one global lock graph and PostgreSQL FK KEY SHARE map are approved and qualified.


## LOG-846 — Cross-module lock and transaction boundary

- Accounts: all actor/target User rows A0-U sorted first; privileged Operations Membership rows A0-M second. Courier commands require fresh active User but not Operations Membership.
- Orders: Inbox event candidates and exact Fulfillment Authorization are A0-I, before Shipment. Recovery uses A0-M before A0-I; normal consumer uses A0-I before B. Outbox lease rows are never held across Logistics work; acknowledge after consumption in a separate short transaction.
- Stores: Store handover/non-handover evidence remains Stores-owned and follows Orders/Stores order. Logistics only reads exact evidence in E2 after PickupAttempt E1; no cross-module callback while holding either domain's locks. A future shared transaction requires a separately approved cross-domain graph and concurrent proof.
- Logistics: B/C1/C2/D are complete parent sets before Pickup/Handoff evidence. E1→E2→E3→F is the canonical Pickup sequence. Handoff and OP-18 writers follow the same global phases and consume a prelocked scope.
- PostgreSQL: child FK writes require parent rows to be present in the prelocked scope at the parent's phase; implicit KEY SHARE is modeled as an additional wait edge, never as the protocol itself.

## LOG-847 — Concrete FK and scalar-reference boundary

Orders Authorization is FK-bound to VendorOrder and actor Users; Orders Outbox is FK-bound to Authorization. Stores readiness/handover/non-handover evidence is FK-bound to Store, Authorization and actor User, but Shipment/PickupAttempt identifiers are scalar. Logistics Shipment's Orders source identities and Orders Inbox's Authorization identity are scalar; Logistics RecoveryAudit alone has a real FK to Inbox Event plus actor User.

Store writer sequence is Order → VendorOrder → Store → Authorization → Store evidence. Logistics receipt sequence is Shipment → Mission → Assignment → PickupAttempt → exact Store handover evidence → CourierReceipt → Custody. Neither inspected path locks the other's aggregate parents; no direct reverse lock edge was identified. Preserve this decoupling and do not add cross-module callbacks while domain locks are held.

Transfer lineage append is H2, after its Handoff parent G and Assertion/Resolution validation H1; F0 is only existing predecessor lineage locks.

## LOG-848 — Cross-module writer conformance

- MissionManifestRevision is a real mutable-until-sealed FK parent; lock/revalidate at C1R before Offer C2 or Assignment D.
- Domain idempotency rows are acquired in their owning phases; signed OP-18 replay reservation alone belongs at A0-R.
- Pickup receipt currently locks CourierReceipt replay E3 before StorePackageHandover E2; target must be E2 then E3.
- Recovery StorePackageHandover query joins nullable Fulfillment Authorization under select_for_update; exact Authorization belongs at A0-I, and evidence lock should target self only if required.
- CourierPickupReconciliationAttestation currently reads a mutable Inbox event predicate without locking it; if event status authorizes the write, lock the exact event in A0-I.
- Normal Inbox consumer locks event and resolves source Authorization, but the read port's exact row-lock behavior must be made explicit.

## LOG-849 — Manifest and custody-trigger contract

Manifest-dependent writers must lock Shipment B sorted by PK, then Mission C1, then exact ManifestRevision C1R; only then may they lock Offers C2 or Assignments D. Re-read sealed state and complete manifest membership after the locks. Mission planning must sort its Shipment lock query explicitly.

PostgreSQL custody INSERT triggers currently lock Shipment B then Handoff G. This is an additional DB-level lock edge and must remain aligned with application order. Handoff UPDATE trigger path lacks explicit B acquisition; direct DML must be denied or the trigger contract amended before physical freeze. Triggers do not replace actor authorization, prelocked scopes or least-privilege Runtime grants.

## LOG-850 — Transaction-root boundary across modules

Every state-changing cross-module workflow has one transaction root. Orders Inbox/Authorization, Accounts User/Membership and Stores evidence are pre-discovered and acquired in their designated A0 phases; Logistics internal helpers receive exact prelocked scope and cannot call back into Orders/Stores/Accounts services while locks are held.

Recovery uses one root for A0-U→A0-M→A0-I→complete manifest B→C1/C1R/C2/D→E1/E2/E3/F0. It must not call the public Assignment closure transaction root from inside this transaction. Store evidence is read-only to Logistics; Outbox ack is separate after consume.


## LOG-851 — Transaction-root and helper contracts for Handoff/Recovery

**Handoff initiation coordinator**
1. Non-locking preflight resolves the target Shipment; source/receiver Assignment, Mission and ManifestRevision IDs; root Custody; exact current predecessor Transfer; unresolved Handoff; and idempotency-key row identity.
2. Lock fresh actor Accounts User at A0-U.
3. Lock complete affected Shipment set at B, Missions at C1, ManifestRevisions at C1R, Assignments at D, Custody/predecessor lineage at F0, then Handoff/replay rows at G.
4. Re-read every predicate after locks. No joined FOR UPDATE may implicitly acquire a row from a later/earlier phase.

**Handoff assertion coordinator**
1. Preflight Handoff, Shipment, both Assignments/Missions/revisions, root/predecessor lineage, assertion/replay identities.
2. Acquire A0-U → B → C1 → C1R → D → F0 → G → H1.
3. The completion evaluator consumes the locked Handoff, both assertions, Assignments and predecessor; it performs no locking query. On the second valid assertion only, append one Transfer at H2 and update the already-locked Handoff.

**Recovery coordinator**
1. Preflight actor/target User, Membership, trigger and complete candidate Inbox set, exact Authorization, full sealed manifest, all Missions/Revisions/affected Offers/Assignments, all PickupAttempts and Store/Courier evidence, and Custody/predecessor lineage.
2. Acquire A0-U → A0-M → A0-I → B(full manifest) → C1 → C1R → C2(if in write set) → D → E1 → E2 → E3 → F0 → J.
3. Revalidate all source identities and authorization after locks. Use an internal closure evaluator that consumes this same scope; never invoke public `close_assignment_before_pickup()` from inside Recovery.
4. Evidence snapshot creation is a pure projection of locked rows. No late Inbox, Shipment, Mission, Revision, Offer, Assignment, PickupAttempt or evidence locks are allowed.

**Unresolved integration contract:** the exact row-lock semantics and owning transaction for Orders Fulfillment Authorization at A0-I, plus the event/replay serialization contract for Courier reconciliation attestation, must be source-qualified before the graph is frozen.

## LOG-852 — A0-I event/Authorization contract and cross-module lock edges

**Confirmed normal consumer contract:** within one atomic transaction, lock the Inbox event row(s) in ascending PK order, then call the Orders-owned read_fulfillment_authorization_lifecycle_for_logistics() to lock/read the exact Authorization row. The port locks Authorization only (no joined Order/VendorOrder/Store rows), validates ACTIVE/REVOKED lifecycle and canonical snapshot hash, and must remain inside the same transaction through Shipment resolution.

**Recovery target:** after A0-U and A0-M, lock the complete candidate Inbox event set, then exact Authorization via the same Orders read port; only after both may B be acquired. Revalidate event, Authorization, Shipment source identity and snapshot hash after locks.

**Courier attestation target:** preflight the exact matching revoked Inbox event ID set from immutable Shipment/Attempt hints; lock it at A0-I in PK order; lock/read the exact Authorization through the read port; revalidate RECONCILIATION_REQUIRED + expected error/source generation; then proceed to B → C1 → C1R → D → E1 → E2 → E3. Do not query Inbox with .exists() after E1 as the authority check.

**Orders writer edges to include:** change_status("shipped") currently locks B then unscoped Custody joined to Assignment/PickupAttempt/Receipt and subsequently Store handover E2; change_status("cancelled") locks Store handover through Authorization/VendorOrder joins without self-only scope. These are cross-module lock-scope risks requiring generated-SQL qualification before a fix is selected. Store writers use Order → VendorOrder → Store → Authorization → Store evidence and do not lock Logistics Shipment in the inspected paths.


## LOG-853 — Orders/Stores/Logistics lock boundary addendum (2026-12-03)

- Orders remains the owner of Order, VendorOrder and FulfillmentAuthorization. Logistics must obtain the exact Authorization using the Orders-owned locking read port; it must not duplicate Authorization locking semantics or rely on a non-locking exists() probe.
- Stores remains the owner of StorePackageHandover, StorePackageNonHandoverAttestation and StoreOrderReadiness. These are independent Store assertions, not Logistics Custody. Logistics may consume their exact immutable references only after its own B/D/E scopes are acquired in the approved order.
- Store evidence writers currently acquire Order → VendorOrder → Store → Authorization before Store evidence. Logistics receipt currently acquires Shipment → Mission → Assignment → PickupAttempt → exact Store handover before CourierReceipt/ShipmentCustody inserts. The cross-domain race between these roots remains a PostgreSQL 18 proof requirement.
- Recovery must pre-discover and lock the complete Inbox candidate set, then lock exact Authorization through the Orders read port at A0-I, then the complete Shipment manifest set at B and subsequent phases. Courier reconciliation attestation must similarly lock the exact Inbox event/replay set at A0-I before B/C/D/E; a late non-locking existence query is not an authority check.
- Orders status proof methods must not silently expand their lock scope through joined select_for_update() queries. The precise SQL and FOR UPDATE target list must be captured before choosing a correction; no speculative source change is authorized by this addendum.

No API/event/schema contract changed. Source qualification only; Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-854 — Cross-domain reference contract (2026-12-03)

Orders Inbox Authorization UUID, Shipment source Order/Store identifiers, and Store Handover Shipment/Pickup references are scalar, not FKs; they do not serialize the source row. Use source-owned locking read ports and explicit A0-I locking. Logistics custody INSERT triggers lock Shipment then Handoff; preserve B→G. Live FK actions/catalog remain unverified. No API/event/schema contract changed; Physical Design Freeze = NO; Implementation Authorization = NO-GO.


## LOG-856 — Orders row-lock boundary correction (2026-12-03)

PR #3 merged as `a06db640aafdefed5098d81ff8c3cb77e8a6dc02` narrows Orders status proof lock targets. The CANCELLED handover probe uses `select_for_update(of=("self",))` and `.first()` so only StorePackageHandover is locked; `.exists()` was found to drop the explicit OF clause for this joined query. The SHIPPED custody proof scopes the lock to ShipmentCustody only while related PickupAttempt, CourierReceipt and MissionAssignment rows are loaded for evidence validation. Tests assert actual emitted `FOR UPDATE OF` targets. Orders remains owner of Order/VendorOrder/FulfillmentAuthorization; Logistics does not take ownership of these rows.

This closes the two Orders joined-lock leakage findings from LOG-852/LOG-856. It does not close Recovery/Courier A0-I, the full per-writer wait-for graph, implicit FK/trigger waits, or the adversarial PostgreSQL concurrency matrix. See `LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md`.


## Owner-approved integration boundary reconciliation — 2026-12-03

This addendum records logical integration boundaries only. No payload schema, endpoint, event version, API, provider, database field or migration is frozen here.

### Delivery pricing quote

- Logistics owns the delivery-fee calculation and produces the quote consumed by PinMarket Checkout.
- PinMarket Checkout/Orders owns collection/payment and must pin the accepted fee to the relevant VendorOrder/fulfillment generation.
- The exact quote input contract, source ownership of Store delivery configuration, quote version/idempotency, expiry/recalculation and immutable snapshot shape remain to be designed.
- Current source is not conformant: orders/views.py calls stores.delivery.compute_delivery(), which uses Store-owned delivery settings and Geo Haversine straight-line distance. Treat this as a migration gap, not the target contract.
- Straight-line distance must not be described as road distance or ETA.

### Navigation and Geo

- Geo owns shared spatial/geographic primitives and authoritative geographic facts within its approved scope.
- Logistics does not own a road network, route optimizer or turn-by-turn navigation engine. Courier navigation is handed to an external map/navigation application using only the location detail the Courier is authorized to see.
- No external map provider is selected by this addendum. No road distance/ETA provider contract is approved for pricing.

### Notification

PinMarket's shared Notification capability owns provider/channel delivery, callbacks/receipts and retry. Logistics owns the business event/notification intent and consumes the shared capability. No sender or provider SDK is to be duplicated inside Logistics.

### Support

Support is placed within the Logistics subsystem as an internal capability, not a separate Django app. OP-31 remains deferred; no Support workflow, ticket model, endpoint, external provider or operational SLA is authorized by this placement note.

### Recipient privacy

Pre-acceptance destination projection may expose only validated city/neighborhood/street/alley fields when the required source-owned structured snapshot is present. Building/unit/floor/access instructions, recipient PII and exact coordinates remain restricted until the Courier has accepted the relevant Assignment. Missing or untrusted structured fields produce no preview. This is not permission to parse free text or reverse-geocode coordinates.
