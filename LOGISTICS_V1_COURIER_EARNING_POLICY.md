# سیاست مفهومی تعلق درآمد پیک — Logistics V1

**وضعیت:** پیشنهاد معماری پیش‌فرض برای V1؛ مقادیر تجاری و موارد استثنا هنوز نیازمند تصویب  
**تاریخ:** 2026-11-28  
**مالک:** Logistics / Courier Finance  
**Accounting فروشگاه‌ها:** خارج از دامنه

## 1. هدف و دامنه

این سند تعیین می‌کند چه رویداد عملیاتی می‌تواند earning برای پیک ایجاد کند و چگونه از درآمد تکراری، بی‌پشتوانه یا منتسب به پیک اشتباه جلوگیری شود. این سیاست درباره حسابداری فروشگاه‌ها، قیمت‌گذاری سفارش یا انتقال وجه نیست.

## 2. اصل پایه پیشنهادی

**رویداد پایه earning اصلی: تحویل موفق و تأییدشده هر Shipment به دریافت‌کننده.**

- قبول Mission، رسیدن به فروشگاه، تأیید pickup یا آغاز مسیر به‌تنهایی earning اصلی ایجاد نمی‌کند.
- اثبات تحویل معتبر (از جمله OTP موفق یا روش جایگزین مجاز و audit‌شده) شرط ثبت earning اصلی است.
- Mission ممکن است چند Shipment داشته باشد؛ eligibility و earning هر Shipment جداگانه ارزیابی می‌شود.
- مبلغ و rule revision در لحظه‌ای که earning محاسبه و ثبت می‌شود snapshot می‌شوند؛ تغییر بعدی نرخ نباید earning قبلی را بازنویسی کند.

این انتخاب از آن جهت مناسب V1 است که درآمد را به خروجی قابل اثبات متصل می‌کند و با تحویل جزئی سازگار است.

## 3. ماتریس رویدادها

| وضعیت عملیاتی | earning اصلی | رفتار پیشنهادی |
|---|---|---|
| Mission پیشنهاد شده یا پذیرفته شده | خیر | هیچ earning قطعی ایجاد نشود |
| پیک به فروشگاه رسیده | خیر | فقط operational event |
| pickup سه‌مرحله‌ای تکمیل شده | خیر | custody منتقل می‌شود؛ earning هنوز ایجاد نمی‌شود |
| Shipment با proof معتبر تحویل شده | بله | earning اصلی یک‌بار ثبت شود |
| Batch با چند Shipment؛ بخشی تحویل شده | فقط برای تحویل‌های موفق | هر Shipment مستقل |
| تحویل ناموفق / مشتری در دسترس نیست | خیر، به‌صورت پیش‌فرض | هزینه تلاش فقط با policy مستقل و مصوب |
| لغو پیش از pickup | خیر | بدون earning اصلی |
| لغو پس از pickup / بازگشت کالا | خیر، به‌صورت خودکار | هزینه بازگشت/تلاش فقط با rule مستقل |
| تعویض کالا | نه به‌صورت خودکار | Shipment/leg جایگزین و earning مستقل یا adjustment طبق policy |
| تحویل مجدد پس از تلاش ناموفق | فقط یک earning اصلی | attempt قبلی دوباره earning اصلی نمی‌گیرد |
| مأموریت reassigned شده | برای پیک تحویل‌دهنده | attribution بر اساس Shipment و custody/proof واقعی |
| اصلاح proof یا dispute | hold/review | تا تعیین تکلیف از available balance خارج بماند |

## 4. Attribution در سناریوهای چندپیک

1. earning هر Shipment به courierی منتسب می‌شود که طبق custody history و proof معتبر، تحویل نهایی را انجام داده است.
2. پیکی که فقط pickup کرده و shipment را به پیک دیگر تحویل داده، earning کامل تحویل مشتری را خودکار دریافت نمی‌کند.
3. اگر V1 نیاز به تقسیم earning برای handoff چندپیکی داشته باشد، باید allocation rule مستقل، شفاف و نسخه‌دار تصویب شود؛ تقسیم درصدی حدسی یا مساوی ممنوع است.
4. در Batch Delivery، درآمد هر Shipment جداست؛ Mission container نباید سبب ایجاد earning تجمیعی تکراری شود.
5. reassignment پس از ایجاد earning، با حذف یا overwrite حل نمی‌شود؛ فقط با reversal و earning جدید قابل اصلاح است.

## 5. چرخه earning و balance

چرخه مفهومی پیشنهادی:

`NOT_CREATED → ACCRUED_PENDING_REVIEW → ELIGIBLE → AVAILABLE → RESERVED_FOR_WITHDRAWAL → PAID`

حالات کنترلی:
- `ON_HOLD`: مبلغ در بررسی یا اختلاف است و قابل برداشت نیست.
- `REVERSED`: earning قبلی با entry معکوس اصلاح شده است.
- `ADJUSTED`: تغییر با entry مستقل و reference ثبت شده است.

توجه: این‌ها statusهای مفهومی‌اند؛ لازم نیست همه به‌صورت status column ذخیره شوند. ledger entries و projections باید منبع قابل audit باشند.

### پیشنهاد مهم

- با proof معتبر تحویل، earning به‌صورت pending ثبت شود.
- پس از کنترل‌های خودکار و نبود hold/dispute فعال، eligible/available شود.
- V1 نباید زمان انتظار ثابت یا dispute window عددی را بدون داده و تصمیم عملیاتی hard-code کند.
- در صورت dispute، فقط مبلغ/Shipment مورد اختلاف hold شود؛ درآمد سایر Shipmentهای بی‌اشکال پیک مسدود نشود.

## 6. اجزای earning

هر earning باید اجزای مستقل و قابل گزارش داشته باشد:
- base delivery compensation؛
- distance/zone/time component فقط در صورت وجود policy و داده معتبر؛
- bonus/incentive با منبع تأمین و دلیل مشخص؛
- approved adjustment؛
- deductions فقط با reason code، مبنای مجاز و approval ثبت‌شده.

هزینه ارسال دریافتی از مشتری برابر با earning پیک فرض نمی‌شود. پلتفرم می‌تواند بخشی از هزینه را subsidy کند یا هزینه‌های متفاوتی داشته باشد؛ این محاسبات باید جدا ثبت شوند.

## 7. کسورات و مانده منفی

پیشنهاد محافظه‌کارانه V1:
- هیچ جریمه یا deduction خودکاری صرفاً با گزارش شکایت، تأخیر یا شکست تحویل اعمال نشود.
- هر deduction نیازمند reason code، شواهد، actor مجاز و ثبت audit است.
- اعتراض پیک باید امکان‌پذیر باشد؛ تا تعیین تکلیف، مبلغ مورد اختلاف hold شود نه اینکه به‌طور قطعی کسر شود.
- مانده منفی فقط از reversal معتبر earning قبلی یا adjustment دارای مبنای مصوب ایجاد شود؛ هرگز با ویرایش دستی balance.
- برداشت از درآمدهای آینده برای پوشش مانده منفی، نیازمند سیاست صریح و کنترل قانونی/عملیاتی جداست؛ پیش‌فرض V1 این است که خودکار انجام نشود.

## 8. Idempotency و یکتایی

- کلید کسب‌وکاری earning اصلی بر پایه Shipment و earning type و rule revision تعریف شود؛ جزئیات unique constraint تا مدل فیزیکی باز است.
- duplicate delivery event یا replay webhook نباید earning دوم بسازد.
- اگر یک proof correction event برسد، ابتدا همان business reference بررسی شود؛ correction نباید earning جدید ناخواسته ایجاد کند.
- هر reversal باید به earning اصلی و علت مشخص ارجاع دهد.
- هر payout idempotency مستقل از earning idempotency دارد.

## 9. تصمیم‌های باز که عدد/سیاست تجاری می‌خواهند

1. فرمول base compensation: مبلغ ثابت، zone-based، distance/time-based یا ترکیبی؛
2. نرخ‌های zone/distance/time و منبع معتبر route/distance؛
3. bonus/incentive و بودجه/تأمین‌کننده آن؛
4. هل دادن earning به available: پس از proof فوری با risk checks، یا پس از بازه زمانی مشخص؛
5. پرداخت به پیک‌های handoff/reassignment در صورت تقسیم کار؛
6. attempt/return compensation در شکست، لغو پس از pickup و مرجوعی؛
7. انواع deductions مجاز و فرایند اعتراض؛
8. حداقل برداشت، سقف‌ها، cadence و روش پرداخت.

تا تعیین این موارد، سیستم می‌تواند از نظر معماری تعریف شود اما نرخ و محاسبه نهایی قابل پیاده‌سازی نیست.

## 10. معیارهای پذیرش

- قبول Mission یا pickup به‌تنهایی earning اصلی ایجاد نکند.
- هر Shipment موفق حداکثر یک earning اصلی برای rule revision مربوط داشته باشد.
- تحویل جزئی earning را فقط برای Shipmentهای دارای proof معتبر ایجاد کند.
- failed delivery و return بدون policy مستقل earning اصلی نسازند.
- attribution به courier با custody/proof قابل اثبات باشد.
- dispute فقط بخش مورد اختلاف را hold کند.
- deduction بدون reason/evidence/authorized actor رد شود.
- replay رویدادها و retry درخواست‌ها موجب duplicate earning یا payout نشود.
- earning قبلی با overwrite اصلاح نشود؛ reversal/adjustment مستقل ثبت شود.

## 11. محدودیت و وضعیت

این سند policy baseline مفهومی است؛ هیچ نرخ، زمان انتظار، درصد تقسیم، حد برداشت یا provider تعیین نمی‌کند. مدل ORM، API، Migration، تست و implementation هنوز شروع نشده است. Accounting فروشگاه‌ها هیچ وابستگی‌ای در این چرخه ندارد.


## 12. Calculation Framework Linkage — 2026-11-28

جزئیات اجزای محاسبه و provenance در [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md) ثبت شد.

چارچوب پیشنهادی V1: base component در سطح هر Shipment + مؤلفه مسافت فقط با road-route معتبر + تعدیل عملیاتی مصوب + incentive مستقل. زمان سفر ضریب مستقیم earning نیست؛ waiting compensation فقط با threshold و evidence مستقل و پس از تصویب policy ممکن است. Haversine/فاصله مستقیم road distance محسوب نمی‌شود. نبود route معتبر به تخمین ساختگی منجر نمی‌شود؛ فقط fallback versioned یا review مجاز است.

نرخ‌ها، distance bands، provider، waiting threshold، zone، bonus، currency و rounding هنوز تصمیم‌های باز هستند. این چارچوب مجوز implementation نیست.


## 13. Calculation Framework Execution Linkage

ترتیب اجرای محاسبه، pinning revision، کنترل double counting مسیر Batch و مرز base-only fallback در [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md) تعریف شده است. eligibility همچنان از proof معتبر تحویل Shipment آغاز می‌شود؛ چارچوب محاسبه این شرط را تغییر نمی‌دهد.


## 14. Ledger Posting Linkage — 2026-11-28

تبدیل earning به مانده‌های عملیاتی و قواعد release/hold/reversal در [LOGISTICS_V1_COURIER_LEDGER_DESIGN.md](LOGISTICS_V1_COURIER_LEDGER_DESIGN.md) تعریف شده است. qualifying proof همچنان شرط ایجاد earning اصلی است؛ این سند Ledger زمان eligibility یا payout را بدون policy جداگانه تغییر نمی‌دهد.


## 15. Assignment / Hold Semantic Crosswalk — Session 02.56

مرجع تطبیق: [Courier Finance Semantic Crosswalk](LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md).

- policy revision در سطح هر Shipment و در اولین پذیرش معتبر Assignment pin می‌شود؛ reassignment آن را تغییر نمی‌دهد.
- attribution پیش‌فرض earning اصلی با courier دارای proof معتبر تحویل نهایی و custody lineage معتبر است. courier قبلی صرفاً به‌علت pickup/handoff سهم خودکار ندارد؛ split نیازمند allocation policy صریح است.
- earning پس از qualifying proof ابتدا PENDING می‌شود. proof به‌تنهایی مجوز برداشت نیست؛ release به AVAILABLE پس از کنترل eligibility و نبود hold فعال انجام می‌شود.
- hold پیش از release مانع release همان مبلغ در PENDING می‌شود؛ hold پس از release مبلغ مورد اختلاف را AVAILABLE → HELD منتقل می‌کند.
- hold با deduction متفاوت است؛ شکایت/تأخیر به‌تنهایی deduction ایجاد نمی‌کند.
- موارد عددی، allocation چندپیک، release timing و authority همچنان بازند؛ implementation مجاز نشده است.

## Session 03.26 — Operational Cause/Hold Non-Propagation

See [Session 03.26](LOGISTICS_V1_SESSION_03_26_TERMINAL_OUTCOMES_CAUSE_HOLD_AND_COURIER_FINANCE_RECONCILIATION.md).

The qualifying earning baseline remains valid final Shipment delivery proof with complete recognized Custody lineage and final-Courier attribution. Accrual is PENDING; release to AVAILABLE remains subject to policy/calculation/provenance/risk checks and absence of an active hold on the exact earning.

A Cause or FacilityHold is an operational restriction, not a Courier Finance hold. Its existence, correction, resolution or release does not automatically create/release an earning hold, deduction, reversal or payout freeze. A Finance hold is amount-scoped and does not stop physical movement or change Custody. Only a separate attributable adjudication affecting proof/Custody validity, or a separately authorized Finance review decision, may place the affected earning under review. Existing rate, timing, attempt/return compensation, multi-Courier allocation and deduction decisions remain open.
