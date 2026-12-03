# ممیزی منبع Geo و Routing برای Logistics V1

- تاریخ: 2026-11-28
- مخزن: `reza-bagheri66/LOGISTICS`
- شاخه: `main`
- commit مبنای بررسی: `be3ce9cacec7e076d4a0d4730fc927b15710c6d5`
- نوع: بررسی read-only کد، تنظیمات، تست‌ها و اسناد Geo
- تست‌ها: اجرا نشدند؛ فقط source و نام/محتوای تست‌ها بررسی شد.
- تغییر کد/مدل/Migration: هیچ.

## 1. منابع بررسی‌شده

| فایل | Blob SHA |
|---|---|
| `geo/distance.py` | `d4a80ae6cf10afac996fd13ae9040da10353a16d` |
| `geo/routing.py` | `df2327478aea4eb857f16a9dfaa0668c08a88d03` |
| `geo/selectors.py` | `67b6872f1aebcdaffc201957bcfa307882ccc1ab` |
| `geo/spatial.py` | `926ef05f4e1d69fd22499d2a41e40be78eab9946` |
| `common/geo.py` | `b8d0ec5e10e19747f0b7deaca912ffa9c3222704` |
| `common/routing.py` | `4f4d45eb6d5a909b5d4d47c1cd86a40d70fb9358` |
| `common/spatial.py` | `88f61b60eeac2fe645c655f27853667c7cd1d345` |
| `stores/location.py` | `ad1cc3f7729b117991cdbfbd60759a455596732f` |
| `stores/spatial.py` | `f35cc0324dadeb17bd755efd2a7f38f42a89dbc3` |
| `stores/location_views.py` | `b419ac326c74cf5c70ecfb3a5ffd55092eb5bec9` |
| `common/test_routing.py` | `0b561dc131e12602aa2b78d4416ca523e392ae1b` |
| `common/test_geo.py` | `e1048b8a7c086276bf5c67e097a1760092c01244` |
| `common/test_postgis.py` | `f4badb7eaa4d0869b1b140e27603b07c1c5f985f` |
| `stores/test_spatial_selectors.py` | `302855564692009c06b19a33903505ae5c54d9ec` |
| `stores/test_spatial_performance.py` | `2155ce2d6877e8a9252bf09ec3e17439ff28b4c9` |
| `FreshMarket/settings.py` | `18074b49b19c703474dcb6335b0920289d4b5383` |
| `معماری/geo/GEO_DECISION_RECORD_v1.md` | `d12db79f990a673e7b3ba3d014a52c6cf035f712` |
| `معماری/geo/README_GEO.md` | `75609757854f0b3f33f180bc65716baeff147461` |

## 2. قابلیت‌های موجود

### 2.1 زیرساخت PostGIS و مختصات
- Django database engine از `django.contrib.gis.db.backends.postgis` استفاده می‌کند و `django.contrib.gis` در INSTALLED_APPS فعال است.
- مختصات latitude/longitude منبع حقیقت‌اند؛ geography(Point,4326) به‌صورت GeneratedField از آن‌ها ساخته می‌شود.
- `geo.spatial` اعتبارسنجی WGS84 و ساخت نقطه جغرافیایی را فراهم می‌کند.
- `geo.selectors.nearest_stores` از dwithin و KNN/GiST برای انتخاب فروشگاه‌های نزدیک استفاده می‌کند.
- فاصله نمایشی و هزینه ارسال فعلی بر اساس Haversine باقی مانده‌اند؛ PostGIS selector برای پیدا کردن فروشگاه است، نه مسافت مسیر جاده‌ای.
- `stores.location` و موقعیت انتخاب‌شده مشتری در session/آدرس کاربر وجود دارند.

**نتیجه:** زیرساخت مشترک جغرافیا و انتخاب مکانی فروشگاه قابل استفاده مجدد است؛ Logistics نباید محاسبات PostGIS یا Haversine عمومی موازی بسازد.

### 2.2 Routing
- `geo.routing` قرارداد `RoutingProvider` و `RouteResult` دارد.
- تنها provider اجرایی موجود `StraightLineProvider` است که Haversine را برمی‌گرداند و `duration_min=None` دارد.
- `common.routing` یک compatibility wrapper محدود به محدوده ایران است.
- طبق GEO decision record، قرارداد RoutingProvider به delivery یا viewها متصل نشده و تنظیم/وابستگی موتور جاده‌ای وجود ندارد.
- تست صریح `test_contract_a_road_provider_can_implement` فقط قابلیت پیاده‌سازی provider جایگزین را نشان می‌دهد؛ وجود provider جاده‌ای واقعی را اثبات نمی‌کند.

**نتیجه:** مسیر جاده‌ای، زمان سفر، traffic-aware ETA یا ماتریس زمان/فاصله برای dispatch در baseline موجود نیست. Straight-line distance را نباید به‌عنوان ETA یا مسیر قابل پیمایش نمایش داد.

### 2.3 Courier GPS / Live Tracking
- در درخت مخزن اپ/مدل Courier یا مدل GPS sample، CourierPosition، LocationPing، tracking session یا مسیر مأموریت مشاهده نشد.
- endpointهای location موجود برای انتخاب موقعیت مشتری و nearby stores هستند؛ نه دریافت GPS پیک.
- هیچ سازوکار مشاهده‌شده‌ای برای cadence، retention، stale-position threshold، mission-scoped visibility یا انتشار موقعیت به مشتری وجود ندارد.

**نتیجه:** Live courier tracking در Logistics باید به‌عنوان قابلیت جدید در محدوده Logistics تعریف شود، اما سیاست نگهداری/نمایش آن باید با Privacy و قراردادهای Notification/Orders هماهنگ باشد. این قابلیت را با active customer location اشتباه نگیریم.

## 3. تست‌های موجود و محدودیت

تست‌های source شامل:
- Routing provider: برابری Haversine، نقاط برابر، رد مختصات نامعتبر، immutability و امکان پیاده‌سازی road provider.
- Geo bounds و تبدیل مختصات.
- PostGIS availability و مقایسه فاصله sphere/spheroid با Haversine.
- parity انتخاب فروشگاه، radius، ترتیب و رفتار فروشگاه‌های بدون مختصات.
- مقیاس ۳۰٬۰۰۰ فروشگاه، استفاده از GiST برای radius و KNN، و محدود بودن تعداد نتایج/کوئری.

این تست‌ها GPS پیک، road routing، ETA، traffic یا tracking privacy را پوشش نمی‌دهند. در این ممیزی هیچ تستی اجرا نشده است؛ ادعای قبولی CI فقط در اسناد Geo تاریخی گزارش شده و این ممیزی آن را دوباره اجرا/تأیید نکرده است.

## 4. ماتریس XAPP-09

| موضوع | وضعیت source | تصمیم | اولویت |
|---|---|---|---|
| مختصات WGS84 و PostGIS | موجود | استفاده مجدد از geo.spatial و مدل‌های location | NO_CHANGE_REQUIRED |
| انتخاب فروشگاه نزدیک | موجود با GiST/KNN | استفاده از selector موجود در دامنه Stores؛ Logistics فقط نیاز خودش را مصرف کند | NO_CHANGE_REQUIRED |
| Haversine | موجود | برای فاصله خط مستقیم/نمایشی؛ نه ETA | NO_CHANGE_REQUIRED |
| Road routing provider | فقط protocol و straight-line | انتخاب/اتصال provider جاده‌ای برای dispatch/ETA | CHANGE_REQUIRED |
| Courier GPS ingestion | وجود ندارد | ایجاد قابلیت مختص Logistics | CHANGE_REQUIRED |
| Live tracking privacy / stale data / cadence | وجود ندارد | طراحی policy مشخص V1 در Tracking | CHANGE_REQUIRED |
| Multi-stop route optimization | وجود ندارد | V1 ساده و محدود؛ ابتدا route estimate و ترتیب توقف قابل اتکا، نه موتور بهینه‌سازی عمومی | DEFERRED / حداقل نیاز dispatch بررسی شود |

## 5. قراردادهای لازم برای Logistics V1

### Geo → Logistics
- اعتبارسنجی/نمایش مختصات WGS84 و در صورت نیاز تبدیل مشترک.
- سرویس route provider با مشخص بودن source، distance، duration و unavailable/error.
- تمایز صریح straight-line distance از road distance و estimated duration.

### Courier app → Logistics
- دریافت موقعیت فقط هنگام mission فعال و در بازه مجاز.
- server timestamp و device timestamp مجزا، accuracy، sequence/idempotency و آخرین زمان دریافت.
- rate limit، جلوگیری از replay و اعتبارسنجی courier/mission authorization.
- قطع GPS/شبکه نباید موقعیت قدیمی را live نشان دهد.

### Logistics → Customer/Recipient
- نمایش موقعیت فقط برای سفارش/مرسوله مجاز و از شروع حرکت واقعی به سمت فروشگاه تا پایان مأموریت.
- مأموریت‌های دیگر پیک و اطلاعات مشتریان دیگر افشا نشوند.
- آخرین timestamp و stale/disconnected state آشکار باشد؛ مسیر/ETA تخمینی به‌عنوان تضمین قطعی نمایش داده نشود.

## 6. نتیجه و محدودیت

زیرساخت Geo در این baseline قابل استفاده مجدد و از نظر PostGIS/selectorهای فروشگاه نسبتاً بالغ است. اما این بلوغ به معنی آماده‌بودن Routing و Live Tracking برای لجستیک نیست. تنها provider موجود خط مستقیم است؛ GPS پیک و ETA جاده‌ای وجود ندارند. پس XAPP-09 باید به دو بخش تقسیم شود: «استفاده مجدد از Geo موجود» (بدون تغییر) و «قابلیت‌های جدید Logistics Tracking/Routing» (نیازمند طراحی/پیاده‌سازی).

هیچ کد، migration یا تنظیماتی در این ممیزی تغییر نکرده است.


## 7. Session 04.27 — Approved Live Location Ownership Boundary

**Decision status:** OWNER-APPROVED ARCHITECTURAL BOUNDARY  
**Decision date:** 2026-11-30  
**Scope:** ownership and privacy boundary only; not a GPS ingestion/API/event/physical-design specification and not implementation authorization.

The product owner approved the following:

1. Logistics is the authoritative owner of courier operational-location data used for dispatch, mission execution and delivery tracking.
2. Courier location collection is mission/work-state scoped. It must not be continuous, unconditional background surveillance; collection is permitted only while the courier is in an explicitly authorized working state or has an active eligible mission.
3. Logistics owns the business access policy for operational location: which actor classes may view a courier's location, for which mission/order, and during which operational state. Any customer/recipient, store or operator visibility must be explicitly authorized by Logistics policy; shared Geo infrastructure must not bypass that policy.
4. Shared PinMarket Geo/Maps infrastructure supplies reusable spatial primitives and map/routing presentation capabilities. It does not become the owner of Logistics courier-location facts or Logistics visibility decisions.
5. Live Location and Location History are distinct data purposes and must not be treated as one undifferentiated retention stream.
6. No numeric location-history retention period is approved in this decision. It remains subject to operational necessity, the central PinMarket privacy/retention framework and applicable legal requirements.

**Boundary summary:** Geo/Maps infrastructure = central PinMarket; courier operational location and mission-scoped access policy = Logistics; privacy/retention baseline = centrally governed and applied in coordination with Logistics.

**Explicitly OPEN (not decided here):** GPS sampling cadence, upload cadence, accuracy thresholds, stale-position threshold and UI treatment, exact viewer matrix per mission state, start/stop transition definitions, offline buffering, location-history granularity, retention classes/durations, deletion/legal-hold/backup behavior, and technical storage/event/API design.

This approval does not close the source-audit gaps in Sections 4–6, select a road-routing provider, authorize implementation, or claim tests/CI were run.


## 8. Session 04.28 — Approved Adaptive Courier GPS Update Principle

**Decision status:** OWNER-APPROVED ARCHITECTURAL PRINCIPLE  
**Decision date:** 2026-11-30  
**Scope:** adaptive update behavior only; exact numeric cadence and implementation remain OPEN.

The product owner approved an adaptive, mission-state-dependent location update approach for V1:

1. During an active eligible mission, courier location is refreshed periodically.
2. While the courier is stationary or movement is not operationally significant, update frequency may be reduced.
3. During movement and operationally sensitive phases (including approach to pickup or delivery), update frequency may be increased where justified.
4. If connectivity is unavailable, the system may retain/display the last received location only with its observation/receipt time and an explicit stale or disconnected indication. It must not present stale data as live.
5. Exact intervals, movement thresholds and phase-specific rates are deliberately not fixed in this decision. They require later evaluation against battery consumption, network conditions, tracking usefulness and operational needs.

This principle is subordinate to the Session 04.27 mission/work-state collection boundary: adaptive updates do not authorize continuous tracking outside an explicitly authorized working state or eligible active mission.

**Still OPEN:** exact sampling versus upload cadence, movement/stationary thresholds, phase transitions, accuracy filtering, stale threshold and UI wording, offline buffering/replay rules, battery/network safeguards and adversarial validation.

No GPS ingestion implementation, API/event schema, storage design, numeric policy, tests or CI execution is approved or claimed by this decision.


## 9. Session 04.29 — Approved GPS/Network Unavailability Presentation

**Decision status:** OWNER-APPROVED V1 BEHAVIOR  
**Decision date:** 2026-11-30  
**Scope:** user-facing tracking behavior during unavailable GPS/connectivity; exact thresholds and implementation remain OPEN.

The product owner approved the following behavior for Logistics V1:

1. If GPS is disabled, network connectivity is lost, or no sufficiently recent location update is received, the system may continue to show the last valid location only together with its last-received/observation timestamp.
2. The tracking experience must clearly indicate that the location is not currently updating, using an explicit state such as "Not updating" or "Connection lost". Exact localized copy remains a UI decision.
3. A stale location must never be represented or styled as a live/current position.
4. If the underlying location/routing inputs are no longer sufficiently current or reliable, ETA must be marked uncertain/unavailable rather than presented as a definite, current estimate. The exact invalidation threshold and fallback policy remain OPEN.
5. When connectivity and valid location updates resume, the tracking state must recover using newly received data; the old location must not silently regain a live status.

This decision complements Session 04.28's adaptive update principle and remains subordinate to Session 04.27's mission/work-state-scoped collection and access boundary.

**Still OPEN:** stale-age threshold, GPS accuracy threshold, exact ETA invalidation/fallback rules, offline buffering and replay behavior, UI state taxonomy/localized wording, and recovery/transition details.

No API, event schema, storage model, implementation, tests or CI execution is approved or claimed by this decision.


## 10. Session 04.30 — Approved Temporary Offline Location Buffering

**Decision status:** OWNER-APPROVED V1 ARCHITECTURAL BEHAVIOR  
**Decision date:** 2026-11-30  
**Scope:** temporary device-side buffering during connectivity loss and controlled synchronization after reconnection; exact limits and implementation remain OPEN.

The product owner approved the following behavior for Logistics V1:

1. When connectivity is unavailable during an otherwise authorized location-collection period, the courier device may temporarily retain eligible location samples locally, subject to the mission/work-state collection boundary in Session 04.27.
2. Locally buffered samples must be protected against unauthorized access. The eventual design must define bounded storage, retention/expiry and deletion behavior; no numeric capacity or duration is approved here.
3. After connectivity returns, buffered samples may be uploaded for operational history/audit purposes only when they remain authorized and valid under the applicable mission and retention rules.
4. Backfilled samples must retain their original observation/device timestamps and be distinguishable from newly received live updates. They must never be replayed or presented as the courier's current live position.
5. Synchronization must safely handle duplicate, delayed and out-of-order submissions. The technical mechanism (for example sequence identifiers and idempotent ingestion) remains a design requirement, not an implementation decision in this session.
6. Buffered data must be deleted after successful synchronization or expiry under the approved retention policy, subject to any applicable legal hold or centrally governed retention requirement. Exact deletion and failure-retry behavior remain OPEN.
7. If the mission has ended, authorization has been revoked, or the samples are no longer eligible, the system must not upload them merely because connectivity has returned.

This decision complements Sessions 04.27–04.29. It does not extend location collection beyond an explicitly authorized working state/eligible active mission, does not authorize stale points to appear live, and does not establish a numeric retention period.

**Still OPEN:** encryption and device-protection specifics, local buffer size and expiry, eligibility checks at synchronization, sequence/idempotency contract, retry/backoff policy, partial-upload handling, deletion verification, legal-hold interaction and test scenarios.

No API, event schema, storage model, implementation, tests or CI execution is approved or claimed by this decision.


## 11. Session 04.31 — Approved Server Validation of Backfilled Location Samples

**Decision status:** OWNER-APPROVED V1 VALIDATION REQUIREMENT  
**Decision date:** 2026-11-30  
**Scope:** eligibility and integrity validation before accepting device-buffered location samples into authoritative operational history; detailed anti-fraud mechanisms remain OPEN.

The product owner approved the following requirements for Logistics V1:

1. The server must validate each backfilled sample before accepting it into authoritative operational location history. Client-side checks alone are insufficient.
2. The sample must be associated with an authenticated courier and the correct mission/work context. The server must verify that the courier was authorized to collect the location at the sample's observation time and that the sample is still eligible for synchronization under the applicable mission, privacy and retention rules.
3. Device observation time and server receipt time must remain distinct. The server must validate timestamps for plausibility and policy compliance; a device-provided timestamp must not be treated as independently trusted proof.
4. Ordering and uniqueness metadata (such as a per-session sequence or idempotency identifier) must be checked to detect duplicate, replayed, delayed or out-of-order submissions. Exact conflict and ordering rules remain OPEN.
5. Coordinates and associated metadata must pass structural and plausibility validation, including supported coordinate bounds and any later-approved accuracy, speed or movement checks. These checks must not be represented as perfect proof against GPS spoofing.
6. Samples that fail authorization, integrity or plausibility checks must not enter the authoritative location history or live-tracking stream. They should be rejected or quarantined according to a future-defined safe handling policy, with an auditable reason that does not expose sensitive details to unauthorized actors.
7. Accepted backfilled samples must remain explicitly historical/backfilled. Their acceptance must not make them eligible for display as the courier's current live position.

This decision complements Session 04.30 and preserves the distinction between trusted server receipt and device-reported observation. It does not define a complete fraud-detection system or authorize continuous location collection.

**Still OPEN:** timestamp tolerance and clock-skew policy, sequence scope and reset rules, idempotency key design, coordinate/accuracy thresholds, plausibility heuristics, quarantine and review workflow, rejection responses, audit-event schema, rate limits, and adversarial test coverage.

No API, event schema, storage model, implementation, tests or CI execution is approved or claimed by this decision.


## 12. Session 04.32 — Approved Location Collection Stop at Work/Mission End

**Decision status:** OWNER-APPROVED V1 PRIVACY AND LIFECYCLE RULE  
**Decision date:** 2026-11-30  
**Scope:** stopping courier location collection and customer tracking access when the authorized work state or eligible mission ends; exact transition triggers remain subject to the Logistics state model.

The product owner approved the following rules for Logistics V1:

1. Location collection must stop when the courier leaves the explicitly authorized working state or when the eligible mission reaches its defined terminal/end state.
2. After collection is stopped, the client must not continue creating or submitting new location samples for that ended authorization context.
3. Customer/recipient live-tracking access for the completed or otherwise ended mission must be revoked/closed at the corresponding lifecycle transition. Any access needed for a separate, still-active mission must be independently authorized and scoped.
4. Previously collected and valid operational records may remain in location history only under the applicable Logistics retention policy and central PinMarket privacy/legal requirements. Ending a mission does not itself authorize indefinite retention.
5. Locally buffered samples must not be uploaded merely because the device reconnects after the mission or work authorization has ended. They remain subject to Session 04.30 eligibility and Session 04.31 server validation.
6. A later mission or a new working session requires a fresh valid authorization context; it must not silently reactivate the previous mission's tracking session.

This rule complements Sessions 04.27–04.31. It prevents post-mission tracking and does not alter the distinction between historical records and live location.

**Still OPEN:** exact state-machine events that constitute mission end, cancellation, pause, handoff and work-session end; race handling for in-flight samples; revocation propagation latency; treatment of multi-leg/multi-courier missions; and retention/deletion schedules.

No API, event schema, storage model, implementation, tests or CI execution is approved or claimed by this decision.


## 13. Session 04.33 — Approved Location Behavior During Mission Pause

**Decision status:** OWNER-APPROVED V1 LIFECYCLE RULE  
**Decision date:** 2026-11-30  
**Scope:** location collection and live-tracking behavior while a mission is explicitly paused; detailed pause/resume state transitions remain part of the Logistics state-machine design.

The product owner approved the following rules for Logistics V1:

1. When a mission enters an explicitly defined paused/suspended state, courier location collection for that mission must stop.
2. Live location visibility for the paused mission must be suspended. The customer/recipient may be shown a clear paused/not-updating state, but the last known point must not be presented as current.
3. On an authorized resume, location collection and live tracking may restart only after the mission is validly returned to an eligible active state.
4. Location samples from the paused interval must not be fabricated, interpolated or presented as live. Any locally buffered samples from before the pause remain subject to Sessions 04.30–04.31 and must not imply tracking during the pause.
5. The pause rule does not itself define customer messaging, pause reasons, timeout policy or whether every operational interruption is represented as a formal mission pause. Those belong to the Logistics mission state model and product workflow.

This rule complements Session 04.32: a pause suspends collection temporarily, while mission/work authorization end terminates the prior tracking context. It remains subordinate to Session 04.27's mission/work-state collection boundary.

**Still OPEN for the consolidated state-machine design:** formal pause/resume triggers, treatment of short transient GPS/network outages versus an operational pause, in-flight sample race handling, and exact UI wording.

No API, event schema, storage model, implementation, tests or CI execution is approved or claimed by this decision.


## 14. Session 04.34 — Consolidated V1 Courier Location Policy Defaults

**Decision status:** OWNER-DELEGATED / APPROVED V1 POLICY BASELINE  
**Decision date:** 2026-11-30  
**Scope:** closure of the remaining product and architecture policy questions raised in Sessions 04.27–04.33. This session establishes behavioral defaults; it does not freeze numeric tuning or implementation design.

The product owner delegated approval of the remaining V1 location-policy defaults. The following defaults are approved:

### A. Collection, transmission and adaptive behavior

1. Location sampling and network transmission are separate concerns. The device may sample locally and transmit updates according to connectivity and operational urgency; the system must not confuse delayed transmission with a current observation.
2. Collection is permitted only within an authorized courier work context and an eligible active mission, as defined by Sessions 04.27 and 04.32. No background or continuous collection outside that boundary is permitted.
3. Sampling/transmission behavior should adapt to meaningful movement and mission phase. Mission lifecycle transitions are the authoritative source for phase changes; proximity or movement heuristics may refine behavior but must not independently authorize tracking.
4. Live-tracking updates take priority over historical backfill when bandwidth is constrained. Backfill must never delay or overwrite a newer live observation.
5. Numeric cadence, movement thresholds, phase-specific rates and battery/network limits are engineering configuration values to be calibrated and tested; they are not product-level decisions in this session.

### B. Freshness, accuracy and ETA

1. Every location observation must carry sufficient time and quality metadata to distinguish observation time from server receipt time and to assess freshness.
2. A location is stale when it exceeds a configured freshness window derived from the applicable update policy and a safety allowance. The exact duration is an engineering parameter, not a fixed product promise.
3. Stale, low-quality or unavailable location data must be visibly distinguished from live data. The interface may show the last valid point with its timestamp, but must not imply current movement.
4. ETA may be shown as an estimate only when the required location and routing inputs are sufficiently fresh and reliable. Otherwise it must be marked uncertain or unavailable; a straight-line distance must not be presented as road travel time.
5. Structurally invalid coordinates must be rejected. Accuracy and plausibility metadata must be evaluated; low-confidence samples must not drive dispatch or ETA decisions as if they were reliable. Exact accuracy thresholds and filtering parameters remain engineering configuration.

### C. Offline buffering and synchronization

1. Device-side buffering is allowed only during an authorized collection interval and must be bounded, protected against unauthorized access and subject to an expiry policy.
2. Samples observed before a pause may be synchronized later only if they were authorized when observed and remain eligible under mission, privacy and retention rules. No samples may be collected for the paused interval.
3. Samples observed before a terminal mission/work-state transition must not be uploaded after that authorization has ended unless an explicitly approved retention/legal workflow requires preservation; ordinary reconnection is not sufficient authorization.
4. Synchronization must be idempotent and tolerate duplicate, delayed, partial and out-of-order delivery. A per-tracking-session ordering scope is the default; exact identifiers and protocol remain technical design.
5. Historical backfill must be stored and presented as historical data only. It must not replace a newer live point, reopen a closed tracking session or be replayed as current.
6. Retry behavior must be bounded and use backoff. Expired, unauthorized or irrecoverably invalid samples must be discarded or quarantined according to the retention and audit policy. Exact retry limits and buffer bounds remain engineering parameters.

### D. Validation, integrity and suspicious samples

1. Server-side validation is authoritative. Client validation is a usability aid only.
2. The server must validate courier identity, mission/session association, authorization at observation time, timestamp plausibility, coordinate structure, ordering/idempotency and applicable retention eligibility.
3. Implausible jumps, speeds, accuracy claims or replay patterns should be flagged and excluded from authoritative live position until resolved by the defined validation policy.
4. Automated GPS plausibility checks are risk signals, not conclusive proof of fraud. V1 must fail safely without claiming perfect spoofing detection.
5. Rejected or suspicious samples must not enter the live stream. Quarantine/rejection outcomes must be auditable while sensitive detection details remain restricted.
6. Exact timestamp tolerances, plausibility thresholds, rate limits and review tooling are technical/security parameters to be designed and tested, not separately approved product rules.

### E. Pause, interruption, terminal transitions and concurrency

1. An explicit operational mission pause is different from temporary GPS or network unavailability. Network loss alone does not change the mission into a paused business state; it produces a degraded/stale tracking state.
2. During an explicit pause, collection and customer live visibility for that mission are suspended. Resume requires a valid transition back to an eligible active state and a fresh location observation before live status is restored.
3. Terminal mission/work-state end or authorization revocation takes precedence over pause/resume and closes the relevant tracking authorization context.
4. In-flight and delayed samples must be evaluated against the authorization and mission state applicable to their observation time. A race or late arrival must never reactivate a closed session or create live visibility after pause/end.
5. Each courier assigned to a multi-courier or multi-leg mission has a separately scoped tracking context. Access to one courier's location must not implicitly grant access to another courier's location; customer presentation follows the mission's authorized dispatch/tracking policy.
6. Exact state names, transition events, race-resolution mechanics and revocation propagation guarantees belong in the consolidated Logistics mission state-machine and technical contract design.

### F. Retention and access

1. Live location and historical location records remain separate data purposes with separate access behavior.
2. Access is mission-scoped and role/purpose-limited. Customer/recipient access ends or suspends with the relevant mission lifecycle state; operational access must also follow authorized role and purpose.
3. Historical retention must be bounded by the applicable central PinMarket privacy/legal retention framework and Logistics operational requirements. No indefinite retention is authorized by default.
4. Legal holds or mandatory retention requirements, where applicable, must be handled through the centrally governed policy rather than ad hoc Logistics retention.
5. Exact retention periods, access matrix and deletion verification are to be aligned with the central privacy/security baseline during cross-domain design.

**Closure statement:** The product-level behavioral defaults above are approved for V1 and should not be reopened without new evidence, a material safety/privacy issue or an explicit product change. Numeric thresholds, provider selection, API/event contracts, storage schemas, encryption mechanisms, detailed state-machine transitions, implementation, tests and CI remain engineering/design work. This approval does not claim that any such implementation or test has been completed.

This session consolidates and narrows the OPEN lists in Sessions 04.27–04.33; it does not create a requirement to split each technical parameter into a separate approval session.
