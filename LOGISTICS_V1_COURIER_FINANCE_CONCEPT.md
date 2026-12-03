# طرح مفهومی Courier Finance برای Logistics V1

**وضعیت:** مبنای مفهومی تأییدشده؛ جزئیات اجرایی و قواعد مالی هنوز باز هستند  
**تاریخ:** 2026-11-28  
**مالک دامنه:** Logistics  
**ارتباط با Accounting فروشگاه‌ها:** ندارد

## 1. هدف و مرز

Courier Finance حساب عملیاتی کوچک هر پیک درون Logistics است. این بخش درآمد حاصل از مأموریت، پاداش، کسورات مجاز، مانده، درخواست برداشت و سوابق پرداخت پیک را مدیریت می‌کند.

این قابلیت بخشی از Accounting مستقل فروشگاه‌ها/عمده‌فروشان نیست و نباید به آن repository، مدل، API یا دفترکل وابسته شود. Courier Finance نیز حسابداری عمومی شرکت، مالیات، دفاتر قانونی یا حسابداری فروشگاه را جایگزین نمی‌کند.

## 2. اصول قطعی طراحی

1. **Single ownership:** مالک داده و قواعد مالی عملیاتی پیک، Logistics است.
2. **Mission-backed earnings:** هر earning باید به مأموریت/مرسوله و رویداد واجد شرایط قابل ردیابی متصل باشد.
3. **Append-only history:** رکورد مالی ثبت‌شده حذف یا overwrite نمی‌شود؛ اصلاح با reversal/adjustment جدید و دارای علت انجام می‌شود.
4. **Separate balances:** درآمد ثبت‌شده، درآمد واجد شرایط، مبلغ مسدود، مبلغ قابل برداشت، مبلغ در حال برداشت و مبلغ پرداخت‌شده مفاهیم جدا هستند.
5. **No implicit payout:** ایجاد earning یا تأیید درخواست برداشت به معنی انتقال وجه نیست.
6. **Idempotency:** تکرار event مأموریت، درخواست برداشت یا پاسخ پرداخت نباید earning یا پرداخت تکراری بسازد.
7. **Auditability:** هر تغییر باید actor/system source، زمان، دلیل، reference و correlation داشته باشد.
8. **No store-accounting coupling:** هیچ FK، event dependency یا integration contract با Accounting فروشگاه‌ها/عمده‌فروشان ایجاد نمی‌شود.
9. **Payment rail only:** اگر انتقال وجه الکترونیکی فعال شود، adapter فقط برای اجرای پرداخت و دریافت reference/status استفاده می‌شود؛ مالک ledger همچنان Courier Finance است.
10. **No premature schema:** این سند مدل مفهومی است و مجوز ساخت ORM، API، migration یا provider-specific integration نیست.

## 3. زیرقابلیت‌های V1

### 3.1 Earnings

- ایجاد earning از مأموریت واجد شرایط، بر اساس rule revision مشخص؛
- ثبت bonus یا incentive با منبع و دلیل؛
- ثبت deduction فقط با reason code و actor/approval مجاز؛
- جلوگیری از earning تکراری با unique business reference/idempotency؛
- نگهداری snapshot مبلغ، currency، rule revision و مرجع عملیات.

### 3.2 Courier Ledger

دفتر گردش مالی append-only مرجع عملیاتی مانده پیک است. رکوردها حداقل مفاهیم زیر را دارند:

- شناسه یکتا و Courier reference؛
- نوع entry و مبلغ signed یا جهت اثر مشخص؛
- currency و precision؛
- business reference به mission/shipment/withdrawal/payout؛
- زمان مؤثر و زمان ثبت؛
- علت، actor/source، rule revision و idempotency key؛
- reference رکوردی که اصلاح یا معکوس می‌شود، در صورت وجود.

مانده‌ها projection مشتق‌شده از ledger هستند؛ ذخیره balance قابل بازسازی نباید تنها مرجع حقیقت باشد.

### 3.3 Withdrawal

درخواست برداشت از پرداخت واقعی جداست. چرخه مفهومی:

`REQUESTED → UNDER_REVIEW / APPROVED → PROCESSING → PAID`

و مسیرهای نهایی جایگزین مانند `REJECTED`, `CANCELLED`, `FAILED` یا `UNKNOWN` فقط پس از تعریف دقیق قواعد و reconciliation نهایی می‌شوند.

هنگام ثبت درخواست، مبلغ باید از موجودی قابل برداشت رزرو شود تا درخواست‌های هم‌زمان نتوانند یک موجودی را دوبار مصرف کنند. رد/لغو درخواست باید رزرو را با entry جبرانی آزاد کند؛ حذف سابقه درخواست یا ledger مجاز نیست.

### 3.4 Payout

Payout record سند تلاش برای انتقال وجه است، نه خودِ earning. هر payout باید شناسه یکتا، مبلغ/currency، روش پرداخت، مرجع خارجی (در صورت وجود)، idempotency key، وضعیت، زمان‌ها و نتیجه reconciliation داشته باشد.

Timeout یا پاسخ نامشخص به معنی failed یا paid نیست. وضعیت `UNKNOWN` باید با استعلام/تطبیق حل شود و تا آن زمان پرداخت تکراری ممنوع است.

## 4. جداسازی مفاهیم مالی

این مفاهیم نباید در یک مبلغ مبهم ادغام شوند:

- delivery fee دریافتی از مشتری؛
- earning و bonus پیک؛
- deduction پیک؛
- platform commission؛
- subsidy یا incentive تأمین‌شده توسط پلتفرم؛
- هزینه واقعی حمل/پرداخت؛
- مبلغ برداشت‌شده و payout پرداخت‌شده.

فرمول محاسبه earning و منبع تأمین مالی هر نوع incentive هنوز باید جداگانه تصویب شود.

## 5. جریان مفهومی

1. مأموریت/مرسوله به وضعیت واجد شرایط پرداخت می‌رسد.
2. Logistics با rule revision معتبر earning را محاسبه و با idempotency ثبت می‌کند.
3. earning وارد وضعیت ثبت‌شده/در انتظار eligibility می‌شود.
4. پس از شروط عملیاتی، مبلغ به available balance منتقل می‌شود؛ hold یا dispute می‌تواند آن را موقتاً محدود کند.
5. پیک درخواست برداشت می‌دهد؛ مبلغ به‌صورت اتمیک reserve می‌شود.
6. درخواست طبق سیاست تأیید می‌شود و payout record ساخته می‌شود.
7. payment rail وجه را منتقل می‌کند؛ پاسخ/مرجع دریافت و reconciliation انجام می‌شود.
8. تنها پس از تأیید معتبر، ledger و projection وضعیت paid را منعکس می‌کنند. هر برگشت/اصلاح بعدی entry جدید است.

## 6. مرزهای ماژولار

Courier Finance یک زیرماژول داخلی در Django app واحد `logistics` است، نه app جداگانه در V1. مرزهای مفهومی:

- `earnings`: قواعد و ثبت استحقاق؛
- `ledger`: entries و balance projections؛
- `withdrawals`: درخواست و رزرو مبلغ؛
- `payouts`: اجرای پرداخت و reconciliation؛
- `policies`: rule revisions و محدودیت‌ها (فقط در حد نیاز V1).

این نام‌ها مرز مفهومی‌اند، نه الزام قطعی به ایجاد package یا فایل جدا در همین مرحله.

## 7. امنیت و کنترل

- اطلاعات حساب بانکی/پرداخت حداقلی و با دسترسی محدود نگهداری شود؛ ترجیحاً token/reference ارائه‌دهنده به‌جای ذخیره داده حساس کامل.
- تغییر اطلاعات مقصد پرداخت، برداشت، تأیید و ثبت پرداخت باید audit شود.
- تفکیک دسترسی Courier، Operations، Finance/Admin و system actor لازم است.
- هرگونه تغییر دستی balance ممنوع؛ فقط adjustment ثبت‌شده با علت، actor و کنترل مجاز.
- جلوگیری از race condition در برداشت هم‌زمان و پرداخت تکراری جزء invariantهای ضروری است.
- اطلاعات مالی پیک فقط در scope مجاز خود پیک و نقش‌های عملیاتی مجاز قابل مشاهده باشد.

## 8. تصمیم‌های باز پیش از freeze اجرایی

1. روش پرداخت V1: دستی، انتقال بانکی ثبت‌شده، یا provider API؛
2. چرخه earning و لحظه eligibility: پس از pickup، تحویل موفق، پایان مهلت اعتراض یا ترکیبی؛
3. محاسبه کرایه/پاداش و owner تصویب rule revisions؛
4. سیاست deductions، جریمه‌ها، اعتراض و ممنوعیت کسورات خودکار؛
5. حداقل/حداکثر برداشت، سقف روزانه، کارمزد و زمان‌بندی؛
6. تأیید یک‌مرحله‌ای یا دومرحله‌ای برداشت و جداسازی maker/checker؛
7. مدیریت hold، dispute، negative balance و reversal پس از payout؛
8. currency/precision/rounding و قواعد مالیاتی/قانونی لازم؛
9. نیاز به پرداخت جزئی یا batch payout؛
10. retention، گزارش‌ها و دسترسی پیک به صورت‌حساب.

این موارد نباید با حدس به مدل یا کد تبدیل شوند؛ موارد ضروری V1 پیش از implementation تعیین تکلیف می‌شوند.

## 9. معیارهای پذیرش مفهومی

- یک mission/shipment واجد شرایط حداکثر یک earning اصلی برای همان rule revision ایجاد کند.
- هر earning/adjustment/reversal قابل ردیابی و غیرقابل حذف باشد.
- مانده از ledger قابل بازسازی و با projection قابل تطبیق باشد.
- برداشت هم‌زمان نتواند از مبلغ قابل برداشت بیشتر رزرو کند.
- درخواست برداشت بدون payout confirmation هرگز paid نشود.
- timeout/unknown موجب پرداخت دوباره نشود.
- Accounting فروشگاه‌ها هیچ dependency در این جریان نداشته باشد.
- همه مبالغ و رویدادهای مالی currency، actor/source و audit reference روشن داشته باشند.

## 10. وضعیت پیاده‌سازی

این سند فقط طراحی مفهومی است. در زمان ثبت:
- هیچ مدل، migration، endpoint یا adapter پرداختی ایجاد نشده؛
- هیچ تست یا CI برای Courier Finance اجرا نشده؛
- هیچ provider یا روش پرداختی انتخاب نشده؛
- Accounting فروشگاه‌ها کاملاً مستقل باقی می‌ماند.

## 11. Earning Eligibility Policy Addendum — 2026-11-28

سیاست تفصیلی در [LOGISTICS_V1_COURIER_EARNING_POLICY.md](LOGISTICS_V1_COURIER_EARNING_POLICY.md) ثبت شد.

پیش‌فرض معماری V1: earning اصلی فقط برای Shipment دارای proof معتبر تحویل به دریافت‌کننده ایجاد می‌شود؛ پذیرش Mission، حضور در فروشگاه و pickup به‌تنهایی earning اصلی نیست. در Batch، هر Shipment مستقل است و تحویل جزئی فقط برای Shipmentهای موفق earning می‌سازد. تحویل ناموفق، لغو و بازگشت بدون policy مستقل، earning اصلی ایجاد نمی‌کنند.

earning پس از proof ابتدا pending می‌شود و پس از کنترل‌ها/نبود hold به eligible/available می‌رسد؛ مدت انتظار ثابت، نرخ‌ها و قواعد تجاری هنوز تعیین نشده‌اند. dispute باید فقط مبلغ مورد اختلاف را hold کند. attribution بر اساس custody history و proof واقعی است؛ تقسیم earning بین چند پیک بدون allocation rule مصوب ممنوع است. deduction خودکار بدون reason/evidence/authorized approval ممنوع است.

این baseline سیاستی، نرخ و زمان‌بندی تجاری را freeze نمی‌کند و مجوز پیاده‌سازی یا Migration نیست.


## 12. Earning Calculation Framework — 2026-11-28

مرجع: [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md).

ساختار پیشنهادی earning شامل base per Shipment، route-distance component با داده معتبر، approved operational adjustments و incentives مستقل است. زمان سفر ضریب مستقیم earning نیست؛ waiting compensation فقط با event evidence و policy مستقل قابل فعال‌سازی است. Haversine جایگزین road distance نمی‌شود و نبود route معتبر نباید مقدار حدسی بسازد. Base، distance، zone، bonus و سایر اجزا باید line item و snapshot versioned داشته باشند.

هیچ نرخ یا provider انتخاب نشده؛ currency/precision/rounding و fallback نیز پیش از physical design باید تعیین شوند.


## 13. Calculation Determinism Linkage

محاسبه earning فقط بعد از qualifying proof و طبق ترتیب deterministic انجام می‌شود. policy revision، input provenance و component line items در snapshot immutable ثبت می‌شوند. برای Batch، distance allocation بدون double counting شرط فعال‌سازی است؛ base-only fallback نیازمند مجوز صریح policy است. مرجع: [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md).


## 14. Courier Ledger Design Linkage — 2026-11-28

جزئیات دفتر append-only، bucketها، posting taxonomy، رزرو اتمیک برداشت، payout UNKNOWN/partial settlement، reconciliation و adversarial proof در [LOGISTICS_V1_COURIER_LEDGER_DESIGN.md](LOGISTICS_V1_COURIER_LEDGER_DESIGN.md) تثبیت شده است. این سند مرجع جزئیات Ledger است؛ این concept همچنان مرجع مرز کلی Courier Finance باقی می‌ماند. Freeze و implementation همچنان مجاز نشده‌اند.
