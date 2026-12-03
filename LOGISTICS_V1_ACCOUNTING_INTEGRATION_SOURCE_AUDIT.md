# ممیزی منبع اتصال مالی Logistics V1 به Accounting

**تاریخ:** 2026-11-28  
**Repository:** `reza-bagheri66/LOGISTICS`  
**Branch:** `main`  
**Source baseline:** `39c4d7279d3718fe44e8988a30e1b750d7499289`  
**نوع ممیزی:** فقط خواندن Source و اسناد؛ بدون اجرای تست یا تغییر کد.

## 1. هدف و مرز ممیزی

این ممیزی بررسی می‌کند که آیا در source فعلی، دامنه Accounting/Finance، کیف پول/درآمد پیک، تسویه یا adapter اتصال مالی وجود دارد و مرز صحیح V1 چیست.

دو مفهوم نباید با هم ادغام شوند:

1. **Accounting محصول مستقل فروشگاه‌ها و عمده‌فروشان:** دفاتر و عملیات حسابداری کسب‌وکارها؛ خارج از دامنه فعلی Logistics V1 و بدون وابستگی اجباری.
2. **Courier operational earnings و payout:** محاسبه استحقاق پیک و دفتر عملیاتی درآمد در Logistics؛ پرداخت واقعی و ثبت مالی نهایی در دامنه مالی/پرداخت صاحب آن باقی می‌ماند.

بنابراین «عدم نیاز Logistics به Accounting فروشگاه‌ها» به معنی حذف نیاز به تعیین تکلیف پرداخت واقعی درآمد پیک نیست.

## 2. شواهد Source

### 2.1 ساختار پروژه و Django apps

- در درخت repository در baseline فوق، package یا Django app اجرایی با نام `accounting`، `finance` یا `logistics` یافت نشد.
- در `FreshMarket/settings.py`، فهرست `INSTALLED_APPS` شامل `accounts`, `measurement`, `media_assets`, `catalog`, `stores`, `cart`, `orders` و زیرساخت مشترک است؛ Accounting و Logistics در آن ثبت نشده‌اند.
- در مسیرهای اجرایی بررسی‌شده، adapter، outbox، consumer، webhook یا قرارداد wire-level برای انتقال استحقاق پیک/برداشت/پرداخت واقعی مشاهده نشد.
- این نتیجه فقط درباره همین repository و baseline است؛ نبودن package در این مخزن، وجود یا عدم وجود سرویس بیرونی یا قابلیت‌های repo مستقل Accounting را اثبات نمی‌کند. repo مستقل Accounting در این ممیزی تغییر داده یا ممیزی نشده است.

### 2.2 وضعیت پرداخت در Orders

- `Order.paid` یک Boolean است؛ مدل PaymentTransaction، settlement، payout یا accounting journal در مدل‌های بررسی‌شده مشاهده نشد.
- `FreshMarket/settings.py` متغیر `PAYMENT_SIMULATION` را برای شبیه‌ساز توسعه تعریف می‌کند و توضیح می‌دهد که در تولید باید درگاه واقعی متصل شود.
- `orders.services.finalize_payment()` در تراکنش اتمیک سفارش را قفل می‌کند، موجودی کالا را اعتبارسنجی/کسر می‌کند و سپس `Order.paid=True` می‌گذارد. این تابع به‌تنهایی اثبات پرداخت بانکی، ثبت دفترکل یا تسویه با ذی‌نفع نیست.
- در مدل `VendorOrder` هزینه ارسال (`delivery_fee`) وجود دارد، اما این فیلد معادل سهم پیک، درآمد پیک، کمیسیون پلتفرم یا پرداخت واقعی نیست.

### 2.3 قابلیت‌های مالی پیک

در source اجرایی baseline موارد زیر مشاهده نشد:
- Courier earnings ledger یا wallet عملیاتی append-only؛
- قواعد نسخه‌دار محاسبه استحقاق، کمیسیون، پاداش و کسورات پیک؛
- درخواست برداشت و lifecycle آن؛
- payout instruction/transaction و تأیید پرداخت واقعی؛
- reconciliation بین استحقاق Logistics و پرداخت ثبت‌شده در دامنه مالی؛
- idempotent adapter یا acknowledgement برای این handoff.

این‌ها شکاف‌های source هستند، نه تصمیم برای ساخت Accounting موازی در Logistics.

## 3. نتیجه مالکیت دامنه در V1

| موضوع | مالک پیشنهادی/مورد انتظار | مرز |
|---|---|---|
| استحقاق ناخالص پیک و قواعد محاسبه | Logistics | مبتنی بر شواهد تکمیل مأموریت و قواعد مصوب |
| کمیسیون، پاداش و کسورات عملیاتی پیک | Logistics | فقط اقلام مجاز و قابل ردیابی |
| دفتر عملیاتی درآمد/مانده پیک | Logistics | append-only؛ اصلاح با رکورد اصلاحی؛ نه پول الکترونیکی و نه دفترکل حسابداری |
| درخواست برداشت و وضعیت عملیاتی آن | Logistics | ثبت درخواست و کنترل eligibility؛ بدون ادعای پرداخت |
| پرداخت واقعی، انتقال وجه و تأیید بانکی | سرویس پرداخت/دامنه مالی صاحب پرداخت | منبع حقیقت وضعیت پرداخت |
| دفترکل، سند حسابداری، مالیات و ثبت نهایی | Accounting/Finance | مستقل از مدل عملیاتی Logistics |
| دفاتر روزمره فروشگاه و عمده‌فروش | محصول مستقل Accounting | خارج از دامنه یکپارچه‌سازی فعلی Logistics V1 |
| هزینه ارسال مشتری و قیمت‌گذاری | مالک Pricing/Orders که جداگانه تعیین می‌شود | با درآمد پیک و هزینه واقعی حمل یکی نیست |

## 4. شکاف‌های قراردادی XAPP-08

پیش از فعال‌سازی پرداخت واقعی پیک، حداقل موارد زیر باید با مالک مالی/پرداخت مشخص شوند:

1. شناسه یکتای earning و مرجع shipment/mission و دوره محاسبه؛
2. مبلغ، currency، نوع earning/adjustment و نسخه قاعده محاسبه؛
3. lifecycle استحقاق: accrued، eligible، held، payable، reversed؛ معانی دقیق باید با مالک کسب‌وکار تصویب شود؛
4. درخواست برداشت با شناسه یکتا، وضعیت و دلیل رد/تعلیق؛
5. payout reference، idempotency key، acknowledgement و وضعیت نهایی پرداخت؛
6. رفتار timeout/unknown و reconciliation؛ timeout نباید به‌تنهایی به معنی failed یا paid تلقی شود؛
7. برگشت وجه/اصلاح/chargeback و ارتباط آن با رکورد اصلاحی append-only؛
8. تفکیک earning پیک از delivery fee مشتری، سهم فروشگاه، subsidy، carrier cost و platform commission؛
9. دسترسی، audit، privacy، retention و محدودیت اطلاعات بانکی؛
10. مرجع قطعی برای currency، rounding، tax/withholding و زمان‌بندی تسویه.

هیچ endpoint، event schema، transport، API version، مدل ORM، FK یا migration در این ممیزی انتخاب نشده است.

## 5. تصمیم ممیزی و وضعیت XAPP-08

- Accounting فروشگاه‌ها/عمده‌فروشان: **OUT OF CURRENT LOGISTICS V1 SCOPE**؛ اتصال اجباری یا وابستگی مستقیم ایجاد نشود.
- Courier operational earnings: **LOGISTICS-OWNED V1 CAPABILITY**؛ در طراحی دامنه Logistics باقی بماند.
- پرداخت واقعی/ثبت نهایی درآمد پیک: **EXTERNAL FINANCIAL OWNER; CONTRACT GAP OPEN**؛ تا شناسایی و تأیید مالک پرداخت، پیاده‌سازی payout و ادعای تسویه ممنوع است.
- XAPP-08 به دو زیرموضوع تفکیک می‌شود: (الف) دفاتر Accounting کسب‌وکارها = DEFERRED/OUT OF SCOPE؛ (ب) handoff درآمد و پرداخت پیک = CHANGE_REQUIRED پیش از فعال‌سازی برداشت/پرداخت واقعی.
- این ممیزی به معنی آماده‌بودن سرویس Accounting مستقل یا تأیید API آن نیست. آن repository عمداً خارج از محدوده این ممیزی باقی مانده است.

## 6. اقدامات بعدی

1. در طراحی Logistics، earning ledger عملیاتی را از payment/payout و accounting posting جدا نگه داریم.
2. قبل از طراحی adapter، مالک واقعی payout و دامنه‌ای که پرداخت پیک را انجام می‌دهد شناسایی شود؛ نام محصول Accounting به‌تنهایی اثبات نمی‌کند که آن سرویس مسئول payout پیک است.
3. ابتدا lifecycle و invariants داخلی earning/adjustment/withdrawal را در سطح مفهومی تثبیت کنیم؛ سپس contract review با owner.
4. قرارداد idempotency، acknowledgement و reconciliation را پیش از هرگونه فعال‌سازی پرداخت واقعی ببندیم.
5. هیچ تغییری در repo مستقل Accounting یا PM/product در این مرحله انجام نشود.

## 7. محدودیت ممیزی

این کار source inspection و بررسی اسناد موجود بوده است. تست، migration check، runtime/database inspection، بررسی سرویس بیرونی، بررسی repository مستقل Accounting و CI اجرا نشده‌اند. هیچ کد یا schema تغییر نکرده است.

## 8. تصمیم تکمیلی و مصوب مالک محصول — Courier Finance (2026-11-28)

این بخش تصمیم قبلی گزارش را در مورد مرز مالی پیک روشن و supersede می‌کند:

- اپ Accounting فروشگاه‌ها/عمده‌فروشان در حال معماری مستقل است و **هیچ ارتباط دامنه‌ای با حساب پیک ندارد**. Logistics نباید به آن وابسته شود و آن محصول مسئول درآمد، برداشت یا پرداخت پیک نیست.
- Logistics یک زیرسیستم داخلی با نام **Courier Finance** خواهد داشت؛ حسابداری کوچک و عملیاتی خود پیک، مستقل از Accounting فروشگاه‌ها.
- Courier Finance مالک محاسبه درآمد مأموریت، پاداش، کسورات مجاز، مانده عملیاتی، دفتر گردش append-only، درخواست برداشت و سوابق/وضعیت پرداخت پیک است.
- پرداخت وجه می‌تواند با درگاه یا روش انتقال وجه انجام شود؛ این یک payment rail/adapter است، نه اتصال به Accounting فروشگاه‌ها. در صورت نبود درگاه، ثبت پرداخت دستی با مرجع و کنترل مجاز می‌تواند بعداً به‌عنوان روش عملیاتی بررسی شود.
- دفتر Courier Finance دفتر عملیاتی پیک است؛ قرار نیست حسابداری عمومی فروشگاه/شرکت، مالیات و دفاتر قانونی را جایگزین کند.
- اصلاحات مالی با تراکنش معکوس/اصلاحی جدید ثبت می‌شوند؛ رکوردهای دفتر قبلی حذف یا overwrite نمی‌شوند. موجودی قابل برداشت، درآمد تعهدشده و پرداخت‌شده باید از هم تفکیک شوند.

### اثر بر نتیجه source audit
یافته «نبود earning/payout در source» همچنان درست است؛ اما نتیجه قبلی مبنی بر نیاز به Accounting/Finance خارجی برای مالکیت دفتر پیک **رد و supersede** می‌شود. شکاف باقیمانده، طراحی داخلی Courier Finance و انتخاب روش پرداخت/adapter است، نه اتصال به Accounting فروشگاه‌ها.

این تصمیم، معماری مفهومی را تأیید می‌کند؛ جزئیات مدل، قواعد درآمد، سقف برداشت، تأییدها، روش‌های پرداخت، reconciliation، API یا Migration هنوز باید طراحی و تصویب شوند.
