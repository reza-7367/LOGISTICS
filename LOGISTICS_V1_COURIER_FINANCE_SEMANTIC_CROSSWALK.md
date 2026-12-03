# Courier Finance Semantic Crosswalk — Earning, Holds, Assignment & Payout (V1)

**Session:** 02.56  
**Date:** 2026-11-28  
**Status:** Semantic reconciliation baseline; not Contract Freeze, Physical Design Freeze, or Implementation Authorization  
**Scope:** Logistics V1 / Courier Finance only  
**Accounting فروشگاه‌ها و عمده‌فروشان:** خارج از دامنه و بدون dependency

## 1. هدف

این سند تعارض‌های معنایی میان Earning Policy، Calculation Framework، Courier Ledger، Hold/Deduction controls، Assignment lifecycle و Withdrawal/Payout را یک‌جا مشخص می‌کند. هدف تثبیت مرزهای تصمیم است؛ نه طراحی schema یا انتخاب روش locking.

## 2. مرجع هر تصمیم

| موضوع | مرجع/مالک |
|---|---|
| Shipment، Mission، Assignment، reassignment و custody | Logistics Dispatch / Assignment |
| proof نهایی تحویل هر Shipment | Logistics Delivery / Proof of Delivery |
| qualifying earning و courier attribution | Courier Earning Policy |
| نرخ، اجزا، policy revision و محاسبه | Earning Calculation Framework |
| PENDING / AVAILABLE / HELD / RESERVED / PAID و journal postings | Courier Ledger |
| درخواست برداشت، reservation و payout attempt | Withdrawal/Payout Control |
| انتقال وجه و evidence انتقال | payment rail/adapter؛ بدون مالکیت ledger |

هیچ‌یک از مفاهیم بالا نباید با status یک مفهوم دیگر جایگزین شود.

## 3. Assignment و policy revision pinning

1. Policy revision در سطح هر Shipment تثبیت می‌شود، نه در سطح Mission یا Batch.
2. نقطه pin پیشنهادی V1، اولین پذیرش معتبر Assignment برای همان Shipment است.
3. Assignment event باید هویت Shipment، Assignment، courier، زمان پذیرش و revision مؤثر را به‌شکل قابل audit قابل بازیابی کند.
4. reassignment، تغییر courier یا تشکیل Mission جدید، revision اقتصادی Shipment را خودکار تغییر نمی‌دهد.
5. Assignment پذیرفته‌شده‌ای که بعداً بدون تحویل خاتمه می‌یابد، به‌تنهایی earning ایجاد نمی‌کند.
6. اگر lifecycle اجرایی Assignment نتواند زمان/هویت اولین پذیرش معتبر را اثبات کند، محاسبه باید fail-closed و به review برود؛ انتخاب آخرین revision جاری به‌عنوان fallback ممنوع است.

## 4. Courier attribution در reassignment و handoff

مبنای جاری Earning Policy، تحویل‌دهنده نهایی با custody lineage معتبر است. برای رفع ابهام، baseline معنایی V1 چنین تفسیر می‌شود:

- در مسیر تک‌پیک با custody معتبر، کل earning اصلی Shipment به همان courier منتسب می‌شود.
- اگر Shipment بین چند courier جابه‌جا شود، courier دارای proof معتبر تحویل نهایی، courier پیش‌فرض earning اصلی است.
- courier قبلی که فقط pickup یا handoff انجام داده، به‌صورت خودکار earning کامل یا سهم درصدی نمی‌گیرد.
- تقسیم earning میان چند courier، فقط با allocation policy صریح، versioned و قابل audit مجاز است؛ تقسیم مساوی، حدسی یا بر اساس تعداد handoff پیش‌فرض نیست.
- اگر custody lineage ناقص/متناقض باشد یا proof نتواند courier نهایی را اثبات کند، earning به PENDING می‌رود و تا رفع ابهام آزاد نمی‌شود.
- هر earning اصلی برای هر Shipment و earning type فقط یک‌بار ایجاد می‌شود؛ reassignment یا replay نباید earning دوم بسازد.

این baseline با اصل فعلی «attribution بر اساس courier تحویل‌دهنده نهایی» سازگار است و حق مالی مستقلی برای courierهای قبلی ایجاد نمی‌کند. هرگونه split آینده نیازمند تصمیم تجاری/عملیاتی مستقل است.

## 5. Batch، route legs و double counting

1. Base component در سطح هر Shipment محاسبه می‌شود.
2. route distance فقط برای leg واقعی و قابل انتساب به Shipment و courier قابل محاسبه است.
3. یک route segment مشترک نباید برای چند Shipment به‌طور کامل تکرار شود.
4. تا زمانی که allocation معتبر route segment در Batch یا handoff تصویب نشده، distance component مربوط به آن بخش غیرفعال یا در review می‌ماند.
5. base-only mode فقط وقتی مجاز است که policy revision همان Shipment آن را صریحاً فعال کرده باشد؛ downgrade پنهانی ممنوع است.
6. route Haversine/straight-line جایگزین road distance نیست و زمان سفر در V1 ضریب مستقیم earning نیست.

## 6. Earning eligibility و ledger buckets

برای جلوگیری از یکی‌شدن مفهوم eligibility و balance:

- **Qualifying event:** proof معتبر تحویل برای همان Shipment.
- **Accrual:** پس از اعتبارسنجی proof، Shipment، courier attribution، custody و policy revision، earning snapshot ساخته و posting به PENDING انجام می‌شود.
- **Eligibility:** کنترل‌های policy، calculation، provenance و risk/review باید موفق باشند.
- **Release:** فقط پس از واجدشرایط‌شدن و نبود hold فعال، posting مستقل PENDING → AVAILABLE انجام می‌شود.
- **Availability timing:** هیچ مدت ثابت یا dispute window عددی در V1 hard-code نمی‌شود. آزادسازی فوری فقط در صورتی مجاز است که policy revision فعال صریحاً آن را تعیین کرده و تمام کنترل‌ها پاس شده باشند.
- صرف ثبت proof به‌تنهایی مجوز برداشت نیست؛ تا پیش از posting release، مبلغ در PENDING باقی می‌ماند.

## 7. Hold پیش از release و پس از release

برای حل شکاف میان Earning Policy و Ledger:

- اگر اختلاف/بررسی پیش از release ایجاد شود، earning در PENDING باقی می‌ماند و یک hold case/control به همان earning و مبلغ مورد اختلاف متصل می‌شود؛ release آن مبلغ تا رفع hold ممنوع است. در این حالت هنوز bucket به HELD منتقل نشده، چون مبلغ هرگز AVAILABLE نبوده است.
- اگر مبلغ قبلاً AVAILABLE شده باشد، HOLD_PLACE همان مبلغ را از AVAILABLE به HELD منتقل می‌کند.
- Hold جزئی است؛ فقط بخش مورد اختلاف محدود می‌شود و سایر earningهای مستقل و بی‌اشکال قابل استفاده می‌مانند.
- رفع hold پیش از release فقط gate را باز می‌کند؛ eligibility دوباره ارزیابی می‌شود و سپس release عادی انجام می‌گیرد.
- رفع hold از HELD به AVAILABLE نیازمند reason، actor مجاز و audit است.
- Hold هیچ‌گاه به‌تنهایی deduction، reversal یا اثبات تقصیر courier محسوب نمی‌شود.

## 8. Deduction، reversal و correction

1. Deduction فقط پس از تصمیم قطعی و مجاز، با reason code، evidence، actor/approver و audit reference انجام می‌شود.
2. شکایت، تأخیر، failed delivery یا گزارش یک‌طرفه به‌تنهایی مجوز deduction نیست.
3. deduction از AVAILABLE انجام می‌شود و نباید balance را منفی کند؛ PENDING/HELD/RESERVED/PAID قابل برداشت مستقیم برای deduction نیستند.
4. اختلاف مورد رسیدگی تا تعیین تکلیف hold می‌شود؛ hold و deduction دو event جدا هستند.
5. earning یا posting قبلی overwrite/delete نمی‌شود؛ اصلاح با reversal/adjustment جدید و ارجاع به entry اصلی انجام می‌شود.
6. اگر earning مورد اختلاف قبلاً RESERVED یا PAID شده باشد، مسیر payout/recovery کنترل‌شده لازم است؛ release یا negative balance خودکار ممنوع است.

## 9. اتصال به Withdrawal/Payout

- فقط AVAILABLE می‌تواند مبنای Withdrawal باشد.
- ایجاد Withdrawal پذیرفته‌شده و رزرو AVAILABLE → RESERVED باید در یک مرز اتمیک انجام شود.
- Hold فعال، freeze یا محدودیت account باید پیش از reservation بررسی شود.
- UNKNOWN/TIMEOUT پس از احتمال submit، نه PAID است و نه FAILED؛ مبلغ unresolved در RESERVED می‌ماند.
- فقط settlement evidence معتبر و reconciliation مجاز، RESERVED → PAID را انجام می‌دهد.
- فقط failure/cancellation قطعی و اثبات‌شده، release مبلغ تعیین‌تکلیف‌شده را مجاز می‌کند.
- payout retry، earning idempotency و withdrawal idempotency سه هویت مستقل‌اند.

## 10. Invariants قابل آزمون

| ID | Invariant |
|---|---|
| CF-XW-01 | هر Shipment حداکثر یک policy revision pin‌شده برای earning اصلی دارد؛ reassignment آن را تغییر نمی‌دهد. |
| CF-XW-02 | Mission acceptance، pickup و handoff به‌تنهایی earning اصلی ایجاد نمی‌کنند. |
| CF-XW-03 | فقط proof معتبر تحویل نهایی، با custody lineage معتبر، qualifying earning ایجاد می‌کند. |
| CF-XW-04 | attribution پیش‌فرض earning اصلی با courier تحویل‌دهنده نهایی است؛ سهم courier قبلی بدون allocation policy ایجاد نمی‌شود. |
| CF-XW-05 | تحویل جزئی فقط Shipmentهای دارای proof معتبر را واجد earning می‌کند. |
| CF-XW-06 | route segment مشترک در Batch دوباره‌شماری نمی‌شود. |
| CF-XW-07 | earning تا زمان release در PENDING است و قابل برداشت نیست. |
| CF-XW-08 | hold پیش از release مانع PENDING → AVAILABLE می‌شود؛ hold پس از release مبلغ را AVAILABLE → HELD می‌برد. |
| CF-XW-09 | Hold به‌تنهایی Deduction نیست و شکایت/تأخیر به‌تنهایی posting کاهنده نمی‌سازد. |
| CF-XW-10 | Deduction نیازمند reason/evidence/authority/audit و مانده AVAILABLE کافی است. |
| CF-XW-11 | earning، ledger correction و payout هیچ‌گاه با overwrite اصلاح نمی‌شوند. |
| CF-XW-12 | فقط AVAILABLE قابل reserve است؛ UNKNOWN payout همچنان RESERVED می‌ماند. |
| CF-XW-13 | currency و idempotency identity در تمام postingها و انتقال‌های مربوط حفظ می‌شوند. |
| CF-XW-14 | accounting فروشگاه‌ها/عمده‌فروشان در هیچ مسیر earning، hold، deduction، withdrawal یا payout participant نیست. |

## 11. موارد باز و مرز تصمیم

این موارد همچنان نیازمند داده یا تصمیم مستقل‌اند و این crosswalk آن‌ها را عددگذاری نمی‌کند:

- نرخ base، distance bands، incentive و waiting compensation؛
- release timing دقیق و risk controls؛
- allocation چندپیک در صورت تغییر مدل کسب‌وکار از attribution به courier نهایی؛
- route segment allocation برای Batch و handoff؛
- reason codeهای deduction و مرجع/سطح approval؛
- hold authority، dispute SLA و retention؛
- currency، precision، rounding، limits/fees و payment rail؛
- مدل فیزیکی، transaction isolation، lock ordering، unique constraints و outbox.

## 12. وضعیت و مجوزها

- Semantic crosswalk: **COMPLETED FOR CURRENT BASELINE**
- Assignment source/contract conformance proof: **NOT RUN**
- PostgreSQL concurrency proof: **NOT RUN**
- Provider sandbox/reconciliation proof: **NOT RUN**
- Contract Freeze: **NOT APPROVED**
- Physical Design Freeze: **NOT APPROVED**
- ORM/API/Migration/implementation: **NOT AUTHORIZED**

این سند مجوز ساخت schema، API، ORM، Migration، payment adapter یا اتصال به Accounting فروشگاه‌ها نیست.
## 13. Session 02.58 Assignment and Custody contract reconciliation

The Shipment-scoped first-Assignment pinning rule is implemented semantically as follows: one accepted Assignment belongs to one Mission; the Mission's Shipment manifest freezes at acceptance; the acceptance fact (Assignment, Courier, accepted-at) is independently attributable to every Shipment in that immutable manifest. Each Shipment pins its earning policy from its first such valid accepted Assignment. A later reassignment never repins it.

Courier-to-Courier handoff is a separate Shipment-scoped physical Custody operation, not an Assignment transition. It requires authenticated release by the current holder and receipt by the named next Courier. Custody remains with the prior holder until both confirmations reconcile. Final Delivery Proof must identify the physical delivering Courier and agree with the recognized Custody holder at proof time.

The complete semantic contract and invariants are in [LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md). The earning policy is unchanged: final delivering Courier receives the primary earning only with valid proof and custody lineage; previous Couriers receive no automatic split; ambiguity remains PENDING/review.

No physical representation, schema, event payload, API, locking or Migration is selected. Contract Freeze and Physical Design Freeze remain NOT APPROVED.

## Session 03.26 — Operational Hold / Earning Hold / Payout Reservation Separation

See [Session 03.26](LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md).

The terms "hold" and "pending" refer to distinct scopes and owners:
- Cause/FacilityHold: Logistics operational restriction, aggregate Hold anchored to CustodyUnit under H-A and applicable Cause scope.
- Earning hold: Courier Finance control on an exact earning/amount; blocks PENDING→AVAILABLE or moves AVAILABLE→HELD.
- Withdrawal reservation / payout UNKNOWN: exact withdrawal amount remains RESERVED pending payout reconciliation.

No automatic propagation exists among these controls. Cause/FacilityHold does not automatically freeze Courier balance or create a deduction; earning dispute does not create physical movement restriction; payout UNKNOWN does not affect Shipment/Custody. Any cross-domain consequence requires its own authorized, scoped, attributable decision. Delivered Shipment and earning history are not erased by later Orders cancellation/refund; correction is append-only with separately authorized reversal/adjustment where warranted. Existing CF-XW-01..14 and all execution/gate states remain unchanged.
