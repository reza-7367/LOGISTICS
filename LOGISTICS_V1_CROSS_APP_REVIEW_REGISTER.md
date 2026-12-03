# Logistics V1 — Cross-App Review Register

**تاریخ ایجاد:** 2026-11-28  
**مخزن:** reza-bagheri66/LOGISTICS  
**وضعیت:** ثبت اولیه نیازهای بازنگری؛ هیچ تغییر یا تأییدی در اپ‌های دیگر انجام نشده است.  
**دامنه:** مواردی که برای اتصال عملیاتی Logistics V1 باید در مالکیت اپلیکیشن‌های دیگر PinMarket بررسی و در صورت نیاز اصلاح شوند.

> این سند فهرست کارهای بازنگری است، نه گزارش اثبات‌شده نقص در اپ‌های فعلی. تا زمان ممیزی کد، مدل‌ها، Migrationها و تست‌های اپ مالک، هیچ موردی نباید به‌عنوان باگ قطعی یا تغییر موردنیاز قطعی تلقی شود.

## 1. هدف و قواعد

هدف این است که Logistics درون محصول یکپارچه PinMarket، با مرزهای ماژولار روشن کار کند؛ بدون اینکه مالکیت Orders، Stores، Inventory، Accounts یا Accounting را تصاحب کند.

قواعد الزام‌آور:

1. هر اپ مالک داده و چرخه عمر دامنه خودش باقی می‌ماند.
2. Logistics از طریق قراردادهای روشن و شناسه‌های نوع‌دار با اپ‌های دیگر ارتباط می‌گیرد؛ وابستگی مستقیم ORM/FK یا Migration بین دامنه‌ها بدون تصمیم معماری مستند ایجاد نمی‌شود.
3. ابتدا وضع موجود اپ مالک ممیزی می‌شود؛ فقط شکاف اثبات‌شده به کار اصلاحی تبدیل می‌شود.
4. تغییرات هر اپ در محدوده و مستندات همان اپ انجام می‌شود؛ این سند صرفاً نیاز و معیار اتصال را ثبت می‌کند.
5. تصمیمات V1 باید سبک و متناسب با راه‌اندازی اولیه باشند؛ ساخت موتورهای عمومی و گردش‌کارهای پیچیده پیش‌فرض نیست.
6. وضعیت OPEN به معنی انجام‌نشدن بازنگری است، نه اینکه حتماً کد باید تغییر کند.

## 2. اولویت‌ها و وضعیت‌ها

- **P0 — پیش‌نیاز اتصال:** باید پیش از اتصال عملیاتی یا پیاده‌سازی جریان مربوط بررسی شود.
- **P1 — لازم برای بهره‌برداری V1:** باید پیش از فعال‌شدن قابلیت مربوط تعیین تکلیف شود.
- **P2 — بازنگری تکمیلی:** پس از تثبیت مسیر اصلی یا پیش از توسعه قابلیت مربوط.

وضعیت‌های مجاز: OPEN، AUDITING، CHANGE_REQUIRED، NO_CHANGE_REQUIRED، VERIFIED، DEFERRED.

تمام ردیف‌ها در زمان ایجاد این سند OPEN هستند؛ هیچ ممیزی یا اصلاحی در این ثبت اولیه ادعا نمی‌شود.

## 3. فهرست بازنگری بر اساس اپلیکیشن مالک

### 3.1 Orders — سفارش و آماده‌سازی فروشگاه

**اولویت کلی: P0**

مواردی که باید بررسی شوند:

- **تفکیک سفارش اصلی و بخش‌های فروشگاهی:** یک سفارش مشتری ممکن است از چند فروشگاه تشکیل شود. باید روشن شود هر بخش فروشگاهی چگونه شناسه مستقل و چرخه آماده‌سازی خود را دارد تا Logistics بتواند برای هر بخش/مرسوله مستقل برنامه‌ریزی کند.
- **چرخه آماده‌سازی:** وضعیت‌های انتظار آماده‌سازی، در حال آماده‌سازی، آماده تحویل به پیک و تحویل فیزیکی به پیک باید از وضعیت حمل و تحویل مشتری جدا باشند.
- **زمان آماده‌سازی Snapshot:** زمان تخمینی آماده‌سازی از تنظیم فروشگاه گرفته و در سفارش/بخش فروشگاهی ثبت شود تا تغییر تنظیمات آینده روی سفارش موجود اثر نگذارد. مالک ثبت و قرارداد snapshot باید با Stores و Orders تعیین شود.
- **مرز لغو:** سیاست فعلی V1 می‌گوید لغو عادی مشتری فقط تا پیش از پایان آماده‌سازی بخش مربوط ممکن است؛ پس از آماده‌شدن و به‌ویژه پس از تحویل فیزیکی به پیک، لغو عادی مجاز نیست. موارد استثنایی باید با مجوز و تعیین تکلیف فیزیکی انجام شوند.
- **وضعیت‌های حمل:** وضعیت‌هایی مانند shipped/completed نباید صرفاً با تغییر دستی فروشگاه یا سفارش‌دهنده، بدون اثبات رویداد حمل/تحویل، قطعی شوند.
- **نقش‌های اشخاص:** Orderer، Payer و Recipient ممکن است متفاوت باشند. اطلاعات تماس، مقصد و مجوزهای مشاهده باید نقش دریافت‌کننده را مستقل از سفارش‌دهنده پشتیبانی کنند.
- **سفارش چندفروشگاهی:** امکان لغو یا تغییر باید در سطح بخش فروشگاهی/مرسوله مربوط ارزیابی شود، نه اینکه الزاماً تمام سفارش یکجا تغییر کند.

**معیار خروج:** یک crosswalk روشن از وضعیت‌ها و فرمان‌های Orders به رویدادها/فرمان‌های موردنیاز Logistics، همراه با قواعد لغو و نمونه‌های چندفروشگاهی؛ بدون واگذاری مالکیت وضعیت سفارش به Logistics.

### 3.2 Stores — تنظیمات فروشگاه و عملیات آماده‌سازی

**اولویت کلی: P0**

موارد بازنگری:

- **ساعات کاری معمول:** وجود ساعات کاری در روزهای هفته بررسی و قرارداد خواندن آن برای برنامه‌ریزی تحویل مشخص شود.
- **تعطیلی استثنایی دستی:** علاوه بر ساعات معمول، فروشگاه باید بتواند با یک کنترل ساده برای روز/بازه خاص اعلام تعطیلی کند؛ این قابلیت جایگزین تقویم پیچیده تعطیلات نیست.
- **اولین زمان کاری بعدی:** اگر فروشگاه هنگام ثبت سفارش بسته باشد، امکان موکول‌کردن آماده‌سازی/ارسال به اولین ساعت کاری بعدی باید با اطلاع‌رسانی روشن به مشتری بررسی شود. سیاست نهایی زمان پذیرش سفارش و تعهد تحویل باید با Orders هماهنگ باشد.
- **زمان پیش‌فرض آماده‌سازی:** تنظیم پیش‌فرض هر فروشگاه باید قابل ثبت باشد و برای سفارش جدید به‌صورت snapshot در اختیار Orders قرار گیرد.
- **اعلام آمادگی بسته:** فروشگاه باید بتواند آماده‌بودن بسته برای تحویل به پیک را اعلام کند؛ این اعلام به‌تنهایی اثبات تحویل فیزیکی به پیک نیست.
- **تأیید تحویل فیزیکی:** سازگاری رابط/فرآیند فروشگاه با تأیید مستقل تحویل بسته، پس از ثبت رسیدن پیک و سپس تأیید دریافت پیک بررسی شود.
- **پیک اختصاصی فروشگاه:** اگر فروشگاه پیک خود را معرفی می‌کند، مرز مالکیت اطلاعات رابطه فروشگاه با پیک در Stores و احراز/تأیید صلاحیت و اجرای مأموریت در Logistics مشخص شود. ثبت معرفی فروشگاه به‌تنهایی نباید مجوز دریافت مأموریت تلقی شود.
- **نگهداری کوتاه‌مدت بسته:** فقط نیازهای ساده و عملیاتی لازم برای جلوگیری از آسیب کالا تا زمان تحویل (مثلاً دستور نگهداری اعلام‌شده برای بسته) بررسی شود؛ در V1 سامانه انبارداری یا مدیریت شرایط محیطی پیچیده ساخته نشود.

**معیار خروج:** قرارداد ساعات کاری/تعطیلی، زمان آماده‌سازی، اعلام آمادگی و تأیید تحویل به پیک مشخص باشد؛ مسئولیت Stores و Logistics از هم جدا بماند.

### 3.3 Stores/Product — موجودی، رزرو و تعیین تکلیف کالای برگشتی

**اولویت کلی: P0**

موارد بازنگری:

- **رزرو و آزادسازی:** رفتار رزرو موجودی هنگام ثبت سفارش، لغو پیش از آماده‌سازی و لغو/شکست تحویل پس از آماده‌سازی بررسی شود.
- **عدم بازگشت خودکار موجودی:** لغو سفارش یا مأموریت، به‌تنهایی مجوز افزایش موجودی قابل‌فروش نیست.
- **تحویل به پیک و custody:** نقطه‌ای که کالا از کنترل فروشگاه خارج و در اختیار پیک قرار می‌گیرد باید با رویدادهای تأیید فیزیکی Logistics سازگار باشد؛ Inventory نباید بر اساس صرف تغییر status فرض کند کالا جابه‌جا شده است.
- **مرجوعی:** بازگشت فیزیکی کالا به فروشگاه با تأیید سلامت، قابل‌فروش‌بودن و بازگشت به موجودی سه رویداد جدا هستند. بررسی کالا و تصمیم نهایی موجودی در مالکیت Stores/Product باقی بماند.
- **تعویض کالا:** برگشت کالای قبلی و ارسال کالای جایگزین دو چرخه عملیاتی مستقل‌اند؛ اثر موجودی هرکدام جداگانه بررسی شود.
- **تحویل جزئی/چندفروشگاهی:** اثر دریافت یا عدم دریافت هر مرسوله/بخش فروشگاهی بر رزرو و موجودی مستقل ارزیابی شود.

**معیار خروج:** ماتریس رویدادهای سفارش/مرسوله در برابر رزرو، آزادسازی، برگشت فیزیکی، بازرسی و بازگشت به موجودی؛ با idempotency و جلوگیری از دوباره‌اعمال‌شدن اثر موجودی.

### 3.4 Accounts / Identity & Access — هویت و دسترسی

**اولویت کلی: P1**

موارد بازنگری:

- **هویت پیک:** بررسی شود احراز هویت و ورود پیک چگونه با زیرساخت هویت PinMarket انجام می‌شود؛ Logistics نباید سیستم حساب کاربری موازی بسازد.
- **پروفایل و صلاحیت:** هویت حساب، پروفایل عملیاتی پیک، تأیید مدارک و صلاحیت وسیله نقلیه وضعیت‌های جدا هستند. مالک هرکدام و قرارداد تبادل وضعیت مشخص شود.
- **نقش مدیر عملیات:** مجوزهای مشاهده/تخصیص/تعلیق/لغو مأموریت و دسترسی به اطلاعات حساس تعریف شود.
- **دریافت‌کننده:** دسترسی به رهگیری و کد تحویل از طریق شماره تلفن تأییدشده و OTP انجام شود؛ دسترسی محدود به سفارش/مرسوله مربوط باشد و لینک عمومی قابل حدس نباشد.
- **حریم خصوصی:** دسترسی به شماره تماس، مقصد، GPS و اطلاعات پیک/مشتری به نقش و مأموریت مرتبط محدود شود.

**معیار خروج:** ماتریس هویت، نقش، مجوز و دامنه دسترسی برای پیک، مدیر، سفارش‌دهنده و دریافت‌کننده؛ بدون حساب یا نقش موازی غیرضروری.

### 3.5 Notifications — اعلان‌ها و پیامک

**اولویت کلی: P1**

موارد بازنگری:

- Logistics باید رویدادهای معتبر عملیاتی را تولید کند و ارسال اعلان از زیرساخت Notification موجود PinMarket انجام شود.
- کانال‌های in-app، push و SMS بر اساس امکانات و ترجیح کاربر انتخاب شوند.
- اعلان‌های کلیدی شامل پذیرش مأموریت، آماده‌بودن/تأخیر، حرکت پیک، تغییر ETA، تحویل ناموفق، تلاش مجدد، مرجوعی و تحویل نهایی بررسی شوند.
- کد تأیید تحویل برای دریافت‌کننده از کانال امن و تأییدشده ارسال شود.
- deduplication، شناسه رویداد، وضعیت ارسال/شکست و retry بررسی شود تا اعلان تکراری یا کد منقضی باعث ابهام نشود.
- ارسال اعلان به سفارش‌دهنده و دریافت‌کننده باید بر اساس نقش و مجوز دسترسی تفکیک شود.

**معیار خروج:** قرارداد رویداد به Notification، قواعد گیرنده/کانال، جلوگیری از تکرار و ثبت نتیجه ارسال.

### 3.6 Support — پشتیبانی PinMarket

**اولویت کلی: P1**

موارد بازنگری:

- درخواست‌های پیک (مشکل مأموریت، حادثه، خرابی وسیله، تحویل، تسویه، اعتراض) باید از سیستم پشتیبانی موجود استفاده کنند؛ سیستم تیکتینگ موازی در Logistics ساخته نشود.
- ثبت context مرتبط مانند mission/shipment/courier ID با حداقل اطلاعات لازم بررسی شود.
- امکان پیوست مدرک، ارجاع به تیم مسئول، اولویت و وضعیت پیگیری مشخص شود.
- عملیات تعلیق/لغو یا اختلاف custody نباید صرفاً با ثبت تیکت به‌صورت خودکار اجرا شود؛ اختیار عملیاتی جداگانه لازم است.

**معیار خروج:** مشخص‌شدن مالک فعلی Support، قرارداد ایجاد/به‌روزرسانی درخواست و پیوند امن به سوابق Logistics.

### 3.7 Accounting — بخش تاریخی؛ superseded by Courier Finance decision (2026-11-28)

**اولویت کلی: P1**

موارد بازنگری:

- Logistics فقط محاسبات مالی عملیاتی را مالک است: استحقاق ناخالص پیک، کمیسیون PinMarket، کسورات/پاداش‌های مجاز، خالص قابل‌پرداخت و وضعیت عملیاتی تسویه.
- Accounting مالک دفاتر، اسناد حسابداری، دریافت/پرداخت واقعی و ثبت نهایی تسویه باقی می‌ماند.
- قرارداد انتقال نتیجه مالی از Logistics به Accounting باید شناسه یکتا، مرجع مأموریت/دوره، مبلغ و واحد پول، نوع رویداد، idempotency و acknowledgement داشته باشد.
- درخواست برداشت پیک و وضعیت‌های ثبت/بررسی/تأیید/پرداخت/رد با مالکیت پرداخت واقعی در Accounting هماهنگ شود.
- کیف پول پیک در Logistics یک دفتر عملیاتی append-only برای استحقاق و مانده قابل برداشت است؛ نباید دفتر کل حسابداری یا پول الکترونیکی موازی ایجاد کند.
- هزینه مشتری، سهم فروشگاه، یارانه PinMarket، هزینه واقعی عملیات و دستمزد پیک باید از هم تفکیک شوند؛ سیاست قیمت‌گذاری نهایی ممکن است مالک جداگانه داشته باشد و باید شناسایی شود.

**معیار خروج:** قرارداد مالی با Accounting و تطبیق انتها‌به‌انتها، بدون ثبت دوباره یا دو دفتر مرجع.

### 3.8 Geo / Routing — موقعیت، نقشه و مسیر

**اولویت کلی: P1**

موارد بازنگری:

- قابلیت‌های مشترک مختصات، فاصله، PostGIS و Routing موجود شناسایی شود؛ منطق مکانی عمومی دوباره داخل Logistics ساخته نشود.
- مالکیت GPS لحظه‌ای پیک، cadence ارسال، نگهداری آخرین موقعیت و زمان کهنگی داده مشخص شود.
- موقعیت زنده فقط در بازه مأموریت مرتبط منتشر شود و مأموریت‌های دیگر پیک افشا نشوند.
- زمان تخمینی رسیدن (ETA) از مسیر و شرایط جاری به‌عنوان تخمین نمایش داده شود؛ مقدار قدیمی نباید live تلقی شود.
- محدوده کلی فعالیت PinMarket در V1 کافی است؛ تقسیم‌بندی پیچیده مناطق و شیفت‌بندی جغرافیایی در محدوده فعلی نیست.

**معیار خروج:** قرارداد مختصات/مسیر/GPS، مالکیت داده و قواعد دسترسی و تازگی موقعیت.

## 4. موارد بین‌اپلیکیشنی که باید با هم بررسی شوند

| شناسه | شرکت‌کنندگان | موضوع | اولویت |
|---|---|---|---|
| XAPP-01 | Orders + Stores + Logistics | ساعات کاری، تعطیلی دستی، زمان آماده‌سازی و snapshot | P0 |
| XAPP-02 | Orders + Logistics | تفکیک Order / بخش فروشگاهی / Shipment / Mission و وضعیت‌ها | P0 |
| XAPP-03 | Orders + Stores/Product + Logistics | لغو، رزرو، تحویل فیزیکی به پیک و بازگشت موجودی | P0 |
| XAPP-04 | Stores + Logistics | معرفی پیک اختصاصی فروشگاه، تأیید صلاحیت و اختیار عملیاتی | P1 |
| XAPP-05 | Orders + Accounts/Identity + Notifications + Logistics | دریافت‌کننده، OTP و رهگیری محدود | P0 |
| XAPP-06 | Logistics + Notifications | اعلان‌های مأموریت، ETA، کد تحویل و deduplication | P1 |
| XAPP-07 | Logistics + Support | تیکت پیک و پیوند امن به مأموریت/مرسوله | P1 |
| XAPP-08 | Logistics + Courier Finance (internal) | حساب عملیاتی پیک؛ بدون dependency به Accounting فروشگاه‌ها | INTERNAL — خارج از cross-app integration |
| XAPP-09 | Geo/Routing + Logistics | موقعیت زنده، مسیر، ETA و حریم خصوصی | P1 |
| XAPP-10 | Stores/Product + Logistics (Orders as commercial source) | بازگشت فیزیکی، بررسی کالا و تعیین تکلیف موجودی | P0 |

## 5. ترتیب پیشنهادی بازنگری

1. **گام اول — Orders، Stores و Inventory:** چون مرز آماده‌سازی، لغو، تحویل فیزیکی و موجودی مانع اصلی اتصال درست است.
2. **گام دوم — Accounts و Notifications:** برای هویت پیک، دریافت‌کننده، OTP و اطلاع‌رسانی.
3. **گام سوم — Geo/Routing و Support:** برای رهگیری و پشتیبانی عملیاتی.
4. **گام چهارم — Accounting:** برای قرارداد استحقاق، برداشت و تسویه واقعی.
5. پس از هر ممیزی، فقط شکاف‌های اثبات‌شده به کار اصلاحی اپ مالک تبدیل شوند و نتیجه در همین سند ثبت شود.

## 6. قالب ثبت نتیجه هر بازنگری

برای هر شناسه XAPP یا اپلیکیشن، این موارد تکمیل شوند:

- **Source baseline:** شاخه، commit، فایل‌ها/مدل‌ها/تست‌های بررسی‌شده.
- **Current behavior:** رفتار واقعی مشاهده‌شده؛ نه فرض معماری.
- **Gap:** شکاف اثبات‌شده یا «بدون شکاف».
- **Owner:** اپ و مسئول دامنه‌ای که تغییر باید در آن انجام شود.
- **Required contract/change:** قرارداد یا تغییر محدود و دقیق.
- **Decision:** تغییر لازم است / تغییر لازم نیست / به تصمیم محصول نیاز دارد.
- **Tests:** تست‌های موجود و تست‌های موردنیاز.
- **Status/evidence:** وضعیت و لینک شواهد/Commit.

## 7. محدودیت و وضعیت فعلی

- این ثبت اولیه بر تصمیمات محصولی تأییدشده در گفتگو و مرزهای شناخته‌شده اپ‌ها متکی است.
- در این مرحله ممیزی تازه کد اپ‌های دیگر انجام نشده است؛ بنابراین موارد بالا candidate review هستند.
- هیچ کد، مدل، Migration، تنظیمات یا داده‌ای در اپ‌های دیگر تغییر نکرده است.
- هیچ قرارداد integration در این سند به معنی قرارداد نهایی و منتشرشده نیست.
- پیش از هر اصلاح، باید شاخه و commit مبنای مخزن محصول، وضعیت محلی و PostgreSQL تأیید شود.

**قاعده ادامه:** در جلسات بعدی، این سند مرجع پیگیری بازنگری اپ‌های دیگر است. هر مورد پس از ممیزی باید با شواهد به یکی از وضعیت‌های CHANGE_REQUIRED، NO_CHANGE_REQUIRED، VERIFIED یا DEFERRED برسد؛ هیچ موردی صرفاً با گفتگو بسته نمی‌شود.


---

## 8. نتایج ممیزی منبع Orders و Stores — 2026-11-28

گزارش شواهد: [LOGISTICS_V1_ORDERS_STORES_SOURCE_AUDIT.md](LOGISTICS_V1_ORDERS_STORES_SOURCE_AUDIT.md)، baseline برابر `main@31323e5ec12cd4342b511fc1abfa68ce44eaa017`.

| شناسه | نتیجه ممیزی منبع | وضعیت پس از ممیزی |
|---|---|---|
| XAPP-01 | برنامه هفتگی و کنترل دستی کلی `Store.is_open` موجود است؛ زمان آماده‌سازی و snapshot زمان دقیق بازگشایی وجود ندارد. | CHANGE_REQUIRED |
| XAPP-02 | `Order` و `VendorOrder` موجودند؛ چرخه آماده‌سازی فاقد READY مستقل و وضعیت‌های حمل/تحویل فاقد اثبات Logistics هستند. | CHANGE_REQUIRED |
| XAPP-03 | اپ Inventory در baseline موجود نیست؛ stock در `stores.Product` است؛ لغو حتی از `shipped` موجودی را مستقیم افزایش می‌دهد. | CHANGE_REQUIRED — P0 |
| XAPP-04 | معرفی پیک اختصاصی فروشگاه و ارتباط Store-Courier در مدل Stores یافت نشد. | CHANGE_REQUIRED |
| XAPP-10 | بازگشت فیزیکی، دریافت فروشگاه، بازرسی و بازگشت به موجودی تفکیک نشده‌اند. | CHANGE_REQUIRED — P0 |

### محدودیت ممیزی
این وضعیت‌ها بر اساس خواندن کد، migrationها و تست‌های موجود است؛ تستی اجرا نشده و هیچ کد اپ‌های Orders/Stores تغییر نکرده است. در این مخزن، Inventory مستقل در tree و `INSTALLED_APPS` یافت نشد؛ مالک فعلی stock مدل Product در Stores است. XAPP-03 و XAPP-10 باید با مالک فعلی Stores/Product تعیین تکلیف شوند، نه با فرض وجود Inventory.

### اقدامات محدود موردنیاز
1. Orders: زمان آماده‌سازی snapshot، وضعیت آماده تحویل به پیک، تفکیک وضعیت حمل از وضعیت فروشگاه، Recipient مستقل و پذیرش رویدادهای معتبر Logistics.
2. Stores: زمان پیش‌فرض آماده‌سازی، اعلام آمادگی بسته، تأیید مستقل تحویل فروشگاه و قرارداد معرفی پیک اختصاصی در صورت فعال‌سازی.
3. Stores/Product (و در آینده Inventory اگر جداگانه تصویب شد): جلوگیری از افزایش stock در لغو پس از custody؛ stock قابل‌فروش فقط پس از برگشت فیزیکی و تعیین تکلیف مجاز.
4. تعیین اینکه کنترل دستی کلی `is_open` برای تعطیلی استثنایی V1 کافی است یا override زمان‌دار ساده لازم است.

این گزارش هیچ قرارداد API یا migration نهایی را تصویب نمی‌کند.


---

## 9. نتایج ممیزی Accounts، Notifications و Support — 2026-11-28

گزارش شواهد: [LOGISTICS_V1_ACCOUNTS_NOTIFICATIONS_SUPPORT_AUDIT.md](LOGISTICS_V1_ACCOUNTS_NOTIFICATIONS_SUPPORT_AUDIT.md)، baseline برابر `main@18cfa51420860df2c66e7bf07ccce2362361be2e`.

| شناسه | یافته source | وضعیت |
|---|---|---|
| XAPP-05 | User و UserAddress وجود دارند؛ OTP/verified mobile، Recipient access و Courier eligibility در Accounts نیست. | CHANGE_REQUIRED — P0 |
| XAPP-06 | Notification app/provider در tree و INSTALLED_APPS نیست. | CHANGE_REQUIRED — P0 |
| XAPP-07 | Support app در tree و INSTALLED_APPS نیست؛ وجود سرویس بیرونی نامشخص است. | CHANGE_REQUIRED — P1 |

### اقدامات
1. تعیین مالک و قرارداد OTP/verified mobile و دسترسی مهمان Recipient.
2. شناسایی یا طراحی سرویس Notification مشترک؛ Logistics فقط رویداد معنایی تولید کند.
3. شناسایی Support owner؛ Logistics فقط ticket context و typed references ارائه دهد.
4. Courier profile/eligibility در Logistics باقی بماند و Accounts فقط هویت پایه را عرضه کند.

این ممیزی source-level است؛ وجود سرویس بیرونی را نفی نمی‌کند، تست اجرا نشده و هیچ کدی تغییر نکرده است.


---

## 10. نتیجه ممیزی Geo / Routing — 2026-11-28

گزارش: [LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md](LOGISTICS_V1_GEO_ROUTING_SOURCE_AUDIT.md)، baseline برابر `main@be3ce9cacec7e076d4a0d4730fc927b15710c6d5`.

| بخش XAPP-09 | یافته | وضعیت |
|---|---|---|
| Geo primitives / PostGIS / GiST / KNN | موجود و قابل استفاده مجدد | NO_CHANGE_REQUIRED |
| Haversine | موجود؛ فاصله خط مستقیم، نه ETA | NO_CHANGE_REQUIRED |
| Road routing / duration provider | interface و straight-line فقط؛ road provider واقعی نیست | CHANGE_REQUIRED |
| Courier GPS ingestion / live tracking | در source baseline وجود ندارد | CHANGE_REQUIRED |
| Stale data / mission privacy / cadence | در source baseline وجود ندارد | CHANGE_REQUIRED |

اقدام: reuse geo.spatial و geo.selectors؛ طراحی provider جاده‌ای و tracking پیک در Logistics. هیچ موتور عمومی routing یا optimization در این مرحله ساخته نمی‌شود. تستی اجرا نشده است.


---

## 11. نتیجه ممیزی اولیه Accounting / Courier Payout — تاریخی و superseded در بخش 12

گزارش: [LOGISTICS_V1_ACCOUNTING_INTEGRATION_SOURCE_AUDIT.md](LOGISTICS_V1_ACCOUNTING_INTEGRATION_SOURCE_AUDIT.md)، baseline برابر `main@39c4d7279d3718fe44e8988a30e1b750d7499289`.

| زیرموضوع XAPP-08 | یافته | وضعیت |
|---|---|---|
| دفاتر حسابداری فروشگاه/عمده‌فروش | Accounting مستقل محصول؛ خارج از Logistics V1 | DEFERRED / OUT OF SCOPE |
| محاسبه استحقاق و دفتر عملیاتی درآمد پیک | باید در Logistics باشد؛ در source baseline هنوز پیاده‌سازی نشده | CHANGE_REQUIRED |
| برداشت و پرداخت واقعی پیک | در baseline وجود نداشت؛ اکنون طبق تصمیم بخش 12 در Courier Finance داخلی طراحی می‌شود | HISTORICAL GAP — تصمیم اصلاحی در بخش 12 |
| ثبت نهایی و reconciliation | جزئیات payment rail/adapter هنوز طراحی نشده | INTERNAL DESIGN OPEN |

### تصمیم مرزی
1. Logistics earning calculation و append-only operational ledger را مالک می‌شود؛ ledger عملیاتی، پول الکترونیکی یا Accounting general ledger نیست.
2. Withdrawal request از payout execution جدا می‌ماند.
3. پرداخت واقعی و تأیید نهایی در دامنه مالی/پرداخت صاحب آن است؛ owner واقعی باید صریحاً شناسایی شود.
4. عدم وجود Accounting app در این repository، نبود سرویس خارجی را اثبات نمی‌کند. repo مستقل Accounting در این ممیزی بررسی یا تغییر داده نشده است.
5. هیچ API، event schema، migration یا کدی تصویب نشده؛ تست و CI اجرا نشده‌اند.

## 12. تصمیم اصلاحی Courier Finance — 2026-11-28

تصمیم کاربر، برداشت بخش XAPP-08 در بخش 11 را اصلاح می‌کند:

- **Accounting فروشگاه‌ها/عمده‌فروشان از XAPP-08 خارج است**؛ این محصول مستقل است و هیچ قرارداد یا وابستگی‌ای با امور مالی پیک ندارد.
- امور مالی پیک با نام Courier Finance یک زیرسیستم داخلی Logistics است؛ درآمد، پاداش، کسورات، ledger، مانده، برداشت و سوابق پرداخت در همین زیرسیستم مدیریت می‌شود.
- پرداخت وجه از طریق payment rail/adapter انجام می‌شود؛ این یک اتصال پرداخت فنی است، نه اتصال به Accounting فروشگاه‌ها.
- بنابراین XAPP-08 به‌عنوان cross-app dependency با Accounting بسته/حذف از دامنه integration می‌شود. کار طراحی داخلی Courier Finance در roadmap داخلی Logistics ادامه دارد و source baseline هنوز implementation ندارد.
- گزارش منبع و بخش تاریخی قبلی حفظ می‌شوند؛ این تصمیم، فرض قبلی درباره owner خارجی دفتر/پرداخت پیک را supersede می‌کند.

## 13. Courier Finance — مرز داخلی و حذف Accounting از وابستگی پیک

مرجع: [LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md](LOGISTICS_V1_COURIER_FINANCE_CONCEPT.md).

- اتصال به Accounting فروشگاه‌ها/عمده‌فروشان از دامنه پیک حذف است؛ XAPP-08 به‌عنوان dependency بین‌اپی Accounting بسته می‌شود.
- Courier Finance قابلیت داخلی Logistics است و ledger، earning، withdrawal و payout record پیک را مالک می‌شود.
- payment rail/adapter صرفاً انتقال وجه را اجرا می‌کند؛ این اتصال Accounting نیست.
- موارد باقی‌مانده Courier Finance در roadmap داخلی Logistics پیگیری می‌شوند و در Cross-App Register نباید به‌عنوان وابستگی به Accounting فروشگاه‌ها شمرده شوند.

## 14. Courier Finance — Earning Eligibility / Internal Logistics Policy

سند مرجع: [LOGISTICS_V1_COURIER_EARNING_POLICY.md](LOGISTICS_V1_COURIER_EARNING_POLICY.md).

این مورد وابستگی بین‌اپی جدیدی ایجاد نمی‌کند؛ قواعد داخلی Logistics هستند:
- earning اصلی با proof معتبر تحویل هر Shipment؛
- Batch و partial delivery مستقل در سطح Shipment؛
- attribution از custody/proof؛
- failed/return/cancel بدون policy مستقل فاقد earning اصلی؛
- deduction فقط با reason/evidence/approval؛
- allocation چندپیکی و نرخ‌های تجاری تا تصمیم صریح باز می‌مانند.

Accounting فروشگاه‌ها participant این جریان نیست.


## 15. Courier Earning Calculation — Internal Policy Boundary

مرجع: [LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md](LOGISTICS_V1_COURIER_EARNING_CALCULATION_FRAMEWORK.md).

این چارچوب داخلی Courier Finance است و dependency جدید بین‌اپی ایجاد نمی‌کند. Geo/Routing صرفاً منبع فنی route distance معتبر خواهد بود؛ Logistics مالک policy revision، محاسبه earning و snapshot است. Haversine جایگزین road distance نیست و provider/fallback باید پیش از فعال شدن distance-based pay تعیین شود. Accounting فروشگاه‌ها participant نیست.
## 16. Session 02.59 — Cross-App Reconciliation and Proof Gate (2026-11-28)

Canonical reconciliation: [LOGISTICS_V1_CROSS_APP_CONTRACT_RECONCILIATION.md](LOGISTICS_V1_CROSS_APP_CONTRACT_RECONCILIATION.md). Operation proof specification: [LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md](LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md).

| ID | Reconciled disposition | Current gate |
|---|---|---|
| XAPP-01 | CHANGE_REQUIRED — preparation snapshot owner/value/revision, effective opening/exception and ready-for-pickup contract incomplete | P0 |
| XAPP-02 | CHANGE_REQUIRED — Order/VendorOrder → Shipment eligibility/idempotency and status crosswalk incomplete | P0 |
| XAPP-03 | CHANGE_REQUIRED — stock is Stores/Product in reviewed baseline; no Inventory app; shipped cancellation must not restore sellable stock without physical return and owner disposition | P0 |
| XAPP-04 | CHANGE_REQUIRED — Store courier nomination and Logistics eligibility/approval boundary not source-verified | P1 |
| XAPP-05 | CHANGE_REQUIRED — Accounts OTP/verified phone and guest Recipient access absent from reviewed source | P0 |
| XAPP-06 | CHANGE_REQUIRED — Notification owner/provider not identified in reviewed source; no parallel sender in Logistics | P0 |
| XAPP-07 | DEFERRED — Support owner/provider not identified; typed context only until owner is confirmed | P1 / owner discovery |
| XAPP-08 | CLOSED AS CROSS-APP DEPENDENCY — Courier Finance is internal to Logistics; shop/wholesaler Accounting is excluded; optional payment rail is a separate technical adapter | Internal Logistics |
| XAPP-09a | NO_CHANGE_REQUIRED — reuse Geo WGS84/PostGIS/spatial selectors and Haversine only as straight-line distance | Reuse |
| XAPP-09b | CHANGE_REQUIRED — road-routing provider, Courier GPS ingestion, stale-state and privacy policy absent | P1 |
| XAPP-10 | CHANGE_REQUIRED — physical return receipt, inspection and stock disposition are not separated in source baseline | P0 |

### Corrections to canonical ownership

- The current source baseline has no separate Inventory app; stock is owned by Stores/Product. Do not write a Logistics dependency on a presumed Inventory app.
- Courier Finance is internal to Logistics. The historical Accounting crosswalk in earlier sections remains preserved as history but is not current integration authority.
- Payment rail/adapter is not yet selected; do not infer that shop Accounting is its owner.
- Notifications and Support are not found in the audited source baseline; external existence/ownership remains unverified, not assumed absent globally.

### Proof coverage

The 34 scenarios OP-01..OP-34 are specified in the Operational Proof Matrix and are all NOT EXECUTED. They cover source Shipment creation, readiness, Store/Courier pickup, atomic Mission acceptance, partial Batch reassignment, Courier handoff, final proof/earning, OTP, return/stock, Notifications, Support and Geo/Tracking.

No XAPP item is marked VERIFIED from documentation alone. Cross-app source/runtime tests and external-owner acknowledgement remain outstanding.

## 17. Sessions 02.60–02.63 — P0 Contract Drafts (2026-11-28)

The following logical contracts are now documented:
- [Orders / VendorOrder / Shipment](LOGISTICS_V1_ORDERS_SHIPMENT_CONTRACT.md) — Session 02.60.
- [Store Pickup / Custody / Cancellation](LOGISTICS_V1_PICKUP_CANCELLATION_CUSTODY_CONTRACT.md) — Session 02.61.
- [Return / Inspection / Stock Disposition](LOGISTICS_V1_RETURN_STOCK_DISPOSITION_CONTRACT.md) — Session 02.62.
- [Recipient Identity / OTP / Notifications](LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md) — Session 02.63.

### Updated disposition

| XAPP | Logical contract progress | Remaining gate |
|---|---|---|
| XAPP-01 | Preparation snapshot, readiness and Store-hours ownership documented | Orders/Stores owner confirmation, source alignment and OP proof — P0 OPEN |
| XAPP-02 | VendorOrder eligibility, per-VendorOrder Shipment identity, idempotency and outcome acknowledgement documented | Orders owner confirmation, status mapping and concurrency/replay proof — P0 OPEN |
| XAPP-03 | Cancellation after pickup cannot restock; Stores/Product remains stock authority | Source behavior change/owner contract and cancellation race proof — P0 OPEN |
| XAPP-04 | Store assertion and Logistics Courier eligibility boundary clarified in pickup contract | Store nomination/approval/revocation policy remains P1 OPEN |
| XAPP-05 | Guest Recipient, Shipment-scoped OTP, least privilege and proof limitations documented | Identity owner, representative policy and security parameters — P0 OPEN |
| XAPP-06 | Notification semantic event, delivery-state distinction and idempotent retry documented | Actual Notification owner/provider and sandbox proof — P0 OPEN |
| XAPP-07 | No change; typed Support context only | Support owner discovery — DEFERRED |
| XAPP-08 | Courier Finance remains internal; no shop Accounting dependency | Closed as cross-app dependency |
| XAPP-09a | Geo primitive reuse | NO_CHANGE_REQUIRED |
| XAPP-09b | GPS/road-routing gap unchanged | P1 OPEN |
| XAPP-10 | Return receipt, inspection and stock disposition separated | Stores/Product owner confirmation and OP-27..29 proof — P0 OPEN |

**Important:** Contract documents reduce semantic ambiguity; they do not close owner approval, implementation or runtime proof. All related OP scenarios remain NOT EXECUTED.


## 18. Session 02.64 — Canonical Register Reconciliation (2026-11-28)

این بخش، وضعیت جاری و مرجع را برای ادامه V1 مشخص می‌کند و هر جدول/شرح خلاصه قدیمی‌تر در همین سند را که با آن تعارض دارد supersede می‌کند. گزارش‌های source audit و تصمیم‌های تاریخی حذف نشده‌اند.

### Canonical cross-app register

| ID | Participants / owner boundary | Current disposition | Priority / gate |
|---|---|---|---|
| XAPP-01 | Orders + Stores + Logistics | قرارداد snapshot زمان آماده‌سازی و readiness تدوین شده؛ granularity در سطح VendorOrder مبنا قرار می‌گیرد؛ source/owner conformance هنوز اثبات نشده | P0 OPEN |
| XAPP-02 | Orders + Logistics | eligibility و Shipment مستقل هر VendorOrder و retry idempotent مستند شده؛ generation و source command هنوز باید در Orders تأیید شود | P0 OPEN |
| XAPP-03 | Orders + Stores/Product + Logistics | stock در baseline بررسی‌شده متعلق به Stores/Product است؛ Logistics stock را تغییر نمی‌دهد؛ رفتار لغو shipped باید اصلاح/اثبات شود | P0 OPEN |
| XAPP-04 | Stores + Logistics | Stores معرفی/اختیار رابطه فروشگاه را تعیین می‌کند؛ Logistics صلاحیت و پذیرش Courier را کنترل می‌کند | P1 OPEN |
| XAPP-05 | Orders + Accounts/Identity + Logistics (+ Notifications for delivery channel) | Orders recipient snapshot؛ Accounts base identity؛ Logistics Shipment-scoped authorization/proof؛ OTP owner/provider نامشخص | P0 OPEN |
| XAPP-06 | Logistics + identified Notification owner | Logistics semantic notification intent؛ سرویس Notification مسئول channel/provider/receipt؛ owner/provider هنوز unverified | P0 OPEN |
| XAPP-07 | Logistics + Support owner | فقط typed context؛ Support owner/provider در baseline شناسایی نشده | DEFERRED |
| XAPP-08 | Logistics internal Courier Finance | Accounting فروشگاه/عمده‌فروش dependency نیست؛ payment rail آینده adapter فنی مستقل است | CLOSED as cross-app dependency |
| XAPP-09a | Shared Geo primitives + Logistics | reuse WGS84/PostGIS/spatial selectors؛ Haversine فقط straight-line | NO_CHANGE_REQUIRED |
| XAPP-09b | Routing/GPS provider + Logistics | road routing، GPS ingestion، stale-state و privacy هنوز حل نشده | P1 OPEN |
| XAPP-10 | Stores/Product + Logistics (Orders commercial intent) | return transit/receipt/inspection/disposition/stock mutation جدا؛ stock authority فقط Stores/Product | P0 OPEN |

### Reconciled semantic decisions

1. **Preparation snapshot:** مقدار commitment در زمان ثبت سفارش immutable است و در سطح VendorOrder نگهداری می‌شود، چون هر بخش فروشگاهی ممکن است زمان آماده‌سازی متفاوت داشته باشد. Stores مالک تنظیمات پیش‌فرض/ساعات کاری است؛ Orders مالک snapshot تجاری سفارش است؛ Logistics فقط commitment را مصرف می‌کند. این تصمیم هنوز owner/source conformance محسوب نمی‌شود.
2. **Shipment identity:** هر fulfillment generation مجاز از یک VendorOrder دقیقاً یک canonical Shipment دارد. Retry همان generation باید همان identity را resolve کند. Conflicting immutable source facts به quarantine/review می‌روند.
3. **Re-fulfillment:** لغو، return یا timeout به‌تنهایی مجوز ساخت Shipment جدید نیست. نسل جدید فقط با فرمان/مجوز صریح Orders و پس از تعیین تکلیف نسل قبلی ایجاد می‌شود؛ نسل قبلی و تاریخچه آن حفظ می‌شود. generation identifier و فرمان دقیق source هنوز physical/API design نشده‌اند.
4. **Cancellation/pickup race:** فقط facts معتبر و commit‌شده pickup می‌توانند Custody را منتقل کنند. تا reconciliation، وضعیت non-terminal/review است؛ نه auto-restock، نه earning release و نه فرض عدم وقوع pickup.
5. **Store actor authority:** Stores مالک انتساب/اختیار کاربر در فروشگاه است؛ Logistics باید در زمان handover احراز کند actor برای همان Store و همان عمل مجاز بوده است و مرجع/نسخه اختیار را در audit fact نگه دارد. revocation race و source mechanism هنوز باز است.
6. **Recipient/OTP:** XAPP-05 P0 است؛ نبود OTP در source audit به معنی انتخاب provider نیست. هیچ phone-only fallback مجاز نیست.
7. **Notifications:** تا شناسایی سرویس و owner، فقط semantic contract و proof obligations؛ هیچ sender موازی در Logistics ساخته نمی‌شود.
8. **Inventory naming:** در baseline ممیزی‌شده اپ مستقل Inventory وجود نداشت؛ اصطلاح جاری این register برای stock authority برابر Stores/Product است. اگر بعداً سرویس Inventory مستقل تصویب شود، تغییر مالکیت نیازمند تصمیم جدید است.
9. **Courier Finance:** داخلی Logistics؛ بخش‌های تاریخی Accounting در سند صرفاً تاریخچه‌اند و هیچ dependency جاری ایجاد نمی‌کنند.

### Explicitly unresolved — not closed by documentation

- Orders/Stores owner acknowledgement و source-level command/status mapping.
- fulfillment generation source identity و re-fulfillment authorization command.
- اجرای اصلاح و proof رفتار stock در cancellation از وضعیت‌های پس از pickup.
- Store actor authorization/revocation source و emergency/offline evidence.
- Identity/OTP owner/provider، threat model و پارامترهای امنیتی.
- Notification owner/provider و delivery receipt guarantees.
- Stores/Product return receiving authority، return granularity و disposition vocabulary.
- OP-01..OP-34 execution؛ همه همچنان NOT EXECUTED.

### Gate status

Logical semantic ambiguities کاهش یافته‌اند؛ هیچ XAPP صرفاً با نوشتن سند VERIFIED نمی‌شود. Contract Freeze، Physical Design Freeze و Implementation Authorization همچنان NOT APPROVED هستند.

## 19. Session 02.66 — Readiness and Evidence Closure Decision

This section is the current gate summary and supersedes earlier next-step wording in historical sections.

### Consolidated status

| Area | Status | Required next evidence |
|---|---|---|
| XAPP-01 Orders/Stores preparation and readiness | P0 OPEN | Owner confirmation of VendorOrder snapshot source, configuration revision, readiness command and ordering |
| XAPP-02 Orders/Logistics Shipment | P0 OPEN | Exact eligibility command/event, fulfillment generation identity, status/revision mapping and concurrent idempotency proof |
| XAPP-03 Orders/Stores-Product stock | P0 OPEN | Source correction/proof that post-custody cancellation cannot restore sellable stock; reservation lifecycle and reconciliation |
| XAPP-04 Store-specific Courier | P1 OPEN | Store nomination and Logistics approval/eligibility authority evidence |
| XAPP-05 Recipient/Identity/OTP | P0 OPEN | Identity owner/provider, verified-phone semantics, guest/representative scope, OTP threat model and tests |
| XAPP-06 Notifications | P0 OPEN | Notification owner/provider, event identity, receipt/retry semantics and sandbox proof |
| XAPP-07 Support | DEFERRED | Identify actual Support owner before defining integration |
| XAPP-08 Courier Finance | CLOSED as external dependency | Remains internal Logistics; no shop Accounting integration |
| XAPP-09a Geo primitives | REUSE | Existing WGS84/PostGIS/spatial selectors; Haversine is not road distance |
| XAPP-09b Road routing/GPS | P1 OPEN | Provider selection, GPS ingestion, stale-state, privacy/retention and ETA evidence |
| XAPP-10 Return/inspection/stock | P0 OPEN | Stores receiving authority, whole-Shipment baseline confirmation, disposition/reservation lifecycle and stock-owner acknowledgement |

### Proof and release gates

- OP-01..OP-34: NOT EXECUTED.
- Source owner acknowledgement: NOT COMPLETE.
- Cross-app Contract Freeze: NOT APPROVED.
- Physical Design Freeze: NOT APPROVED.
- Implementation Authorization: NOT APPROVED.

### Decision for next session

Proceed to Session 02.67 source-evidence closure planning. Do not create ORM/API/schema/Migrations or code changes. Documentation-only closure is allowed only when it records verifiable evidence; an unresolved owner or missing source artifact remains OPEN.


## 20. Session 02.67 — Source-Evidence Closure Plan

The detailed work-package matrix is maintained in [LOGISTICS_V1_SOURCE_EVIDENCE_CLOSURE_PLAN.md](LOGISTICS_V1_SOURCE_EVIDENCE_CLOSURE_PLAN.md).

### Current disposition
- P0-01 Preparation/readiness (XAPP-01): OPEN — source behavior identified; Stores/Orders owner acknowledgement and OP-01..03 proof missing.
- P0-02 Shipment generation (XAPP-02): OPEN — Orders eligibility/generation command and OP-01..05/OP-34 proof missing.
- P0-03 Cancellation/stock (XAPP-03): OPEN — unsafe shipped-cancellation stock path identified; owner correction and OP-25..26/29/34 proof missing.
- P0-04 Recipient/OTP (XAPP-05): OPEN — OTP/verified-phone implementation and actual Identity owner/provider not identified; OP-20..24 proof missing.
- P0-05 Notifications (XAPP-06): OPEN — actual Notification owner/provider not identified; OP-30/34 proof missing.
- P0-06 Return/disposition (XAPP-10): OPEN — receiving authority, inspection/disposition and stock-owner acknowledgement unproven; OP-25..29/34 proof missing.
- P1-01 Store-nominated Courier (XAPP-04): OPEN — nomination/revocation and Logistics eligibility authority need source/owner evidence.
- P1-02 Road routing/GPS (XAPP-09b): OPEN — Geo primitives are reusable; road provider, Courier GPS, freshness and privacy remain unproven.
- D-01 Support (XAPP-07): DEFERRED pending identification of a real owner/service.
- XAPP-08 remains CLOSED as an external shop-Accounting dependency; Courier Finance is internal Logistics.

### Evidence integrity
Selected audited Orders/Stores, Accounts/settings and Geo source blob hashes were compared with current main and matched. This is selected-file identity evidence only; no tests were executed and no production or external-provider status is inferred.

### Gate
All P0/P1 packages remain open as applicable. OP-01..OP-34 remain NOT EXECUTED. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED. Session 02.68 must pursue only bounded read-only evidence acquisition/owner discovery or record blockers; no source changes outside Logistics and no physical design are authorized.

## 21. Session 02.68 — Bounded Source Evidence Acquisition

Detailed findings: [LOGISTICS_V1_SESSION_02_68_SOURCE_EVIDENCE_FINDINGS.md](LOGISTICS_V1_SESSION_02_68_SOURCE_EVIDENCE_FINDINGS.md).

### Updated source-evidence disposition
- XAPP-01 / P0-01: OPEN — weekly hours and manual open flag exist; no immutable preparation snapshot; payment finalization checks `is_open`, not `is_open_now`.
- XAPP-02 / P0-02: OPEN — VendorOrder has no fulfillment-generation identity or canonical Shipment; current status transitions are not custody/delivery proof. Non-cancellation operational status changes need an explicit actor-role decision.
- XAPP-03 / P0-03: OPEN, CHANGE_REQUIRED — paid cancellation from `shipped` directly restores Product.stock; current tests explicitly expect that behavior. No physical-return/inspection gate.
- XAPP-05 / P0-04: OPEN — no verified-phone claim, OTP challenge or Shipment-scoped guest authorization found in inspected Accounts source.
- XAPP-06 / P0-05: OPEN — no Notification app/provider delivery path found in inspected source tree; console email only.
- XAPP-10 / P0-06: OPEN — no complete return receipt/inspection/disposition/stock acknowledgement path found.
- XAPP-04 / P1-01: OPEN — no Store-nominated Courier relationship or eligibility path found in inspected Store source.
- XAPP-09b / P1-02: OPEN — no new Geo audit in this session; prior Geo/Routing audit remains the source.
- XAPP-07 remains DEFERRED; XAPP-08 remains CLOSED as a shop-Accounting dependency.

### Cross-cutting Store actor authority
Active OWNER/MANAGER/STAFF membership is resolved; OWNER is checked against the actual Vendor owner. Cancellation is MANAGER/actual OWNER only, but non-cancellation VendorOrder status changes have no additional role check in the inspected endpoint. The per-action authority and membership-revocation race remain owner decisions.

### Evidence gate
Source findings are confirmed only for the selected current-main files and locations in the Session 02.68 findings document. No owner acknowledgement or runtime proof was obtained. Tests were not run; OP-01..OP-34 remain NOT EXECUTED. All P0/P1 packages remain OPEN. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.

## 22. Session 02.69 — PM Source Authority and Owner Decision Register

Authoritative source reconciliation and decision packet: [LOGISTICS_V1_SESSION_02_69_SOURCE_AUTHORITY_AND_OWNER_DECISIONS.md](LOGISTICS_V1_SESSION_02_69_SOURCE_AUTHORITY_AND_OWNER_DECISIONS.md).

- Both PM refs (`reza-bagheri66/PM@architecture/reconciliation-v3.2` and `reza-7367/PM@main`) were directly inspected; selected Orders/Stores/Accounts/settings file blobs match between them.
- Some Logistics-embedded source snapshots differ from current PM blobs. Session 02.68 source identity wording is corrected; its selected behavior findings were revalidated against PM source.
- P0-01: explicit Store-hours/deferred-order semantics and immutable preparation snapshot fields await owner decision.
- P0-02: fulfillment eligibility source fact, canonical generation semantics and per-action Store actor roles await owner decision.
- P0-03: pre-/post-pickup cancellation and stock disposition rule awaits owner decision; current paid shipped-cancellation path restores stock without return inspection.
- P0-04: actual Identity/OTP owner/provider NOT IDENTIFIED.
- P0-05: actual Notification owner/provider NOT IDENTIFIED.
- P0-06: return receiving, inspection and stock disposition authority awaits owner decision.
- No owner decision is approved by documenting a recommendation. No tests were run; OP-01..OP-34 remain NOT EXECUTED. All P0/P1 items remain OPEN.
- Session 02.70 supersedes the pending status: OD-01..OD-05 and OD-08 are APPROVED at the logical/business level; OD-06 and OD-07 remain NOT IDENTIFIED / OPEN. See [Session 02.70 owner decisions](LOGISTICS_V1_SESSION_02_70_OWNER_DECISIONS.md).


## 23. Session 02.70 — Owner decisions recorded

The product owner approved OD-01..OD-05 and OD-08. OD-01 includes schedule-aware deferral, overnight-shift handling and exceptional/manual closure; if no valid window can be established, the system must not invent a commitment. OD-05/OD-08 explicitly prohibit making returned goods sellable merely on cancellation, courier return status or Store arrival: Stores/Product receipt, inspection and explicit disposition are required.

- OD-01..OD-05: APPROVED — policy decision only; source conformance/runtime proof remain OPEN.
- OD-08: APPROVED — policy decision only; return receipt/inspection/disposition implementation proof remains OPEN.
- OD-06 Identity/OTP owner/provider: NOT IDENTIFIED — OPEN.
- OD-07 Notification owner/provider: NOT IDENTIFIED — OPEN.
- P0-01/P0-02/P0-03/P0-06 owner-policy questions are decided, but their evidence packages are not thereby closed.
- P0-04/P0-05 remain OPEN; P1-01/P1-02 remain OPEN; Support remains DEFERRED.
- OP-01..OP-34 remain NOT EXECUTED. No Contract Freeze, Physical Design Freeze or Implementation Authorization.
- No PM code or Logistics implementation was changed.


## 24. Session 02.71 — Approved-decision source/runtime evidence mapping

The bounded clause-to-source matrix is recorded in [Session 02.71](LOGISTICS_V1_SESSION_02_71_APPROVED_DECISION_EVIDENCE_MATRIX.md). Directly fetched PM source blobs match the Session 02.69 identity baseline for selected Orders/Stores/Accounts files.

- OD-01/OD-02 (P0-01): weekly hours and overnight intervals exist; checkout stores only `deliver_at_opening`; payment checks `store.is_open`, not `is_open_now`; no immutable preparation snapshot exists. Manual `is_open=False` has no reopening instant, so no commitment/ETA may be invented until explicitly reopened or a separately authorized bounded closure capability exists.
- OD-03 (P0-02): no explicit fulfillment eligibility fact, generation identity or canonical Shipment identity found.
- OD-04 (P0-02/P0-01): cancellation is MANAGER/actual OWNER only, but non-cancellation status transitions are available to all active roles including STAFF; no explicit STAFF handover delegation found. Revocation race is not proven safe.
- OD-05 (P0-03): paid cancellation from `shipped` restores Product.stock; an existing test asserts this. No custody-aware pre-handover gate exists.
- OD-08 (P0-06): no complete return receipt/inspection/disposition workflow found.
- Existing StoreHours and cancellation tests are identified in the matrix but were NOT RUN in this session. OP-01..OP-34 remain NOT EXECUTED.
- All EVD-01..EVD-07 and P0 packages remain OPEN. P1-01/P1-02 remain OPEN; Support remains DEFERRED. No code or implementation is authorized.


## 25. Session 02.72 — LOGISTICS-only source authority correction

The corrected Session 02.71 matrix replaces the earlier matrix source basis and identifies current code blobs fetched directly from this repository's `main`.

- Sole source of truth for all Logistics work: `reza-bagheri66/LOGISTICS@main`.
- No other repository is an audit source, comparison source or fallback source.
- Current code is inspected directly in this repository; older audit snapshots are historical evidence only when they differ from current code.
- OD-01..OD-05 and OD-08 remain owner-approved at policy level; source/runtime closure remains OPEN.
- No tests executed; OP-01..OP-34 remain NOT EXECUTED. No implementation/freeze authorization.


## 26. Session 02.73 — Identity/Notification owner discovery and proof decomposition

- XAPP-05 / OD-06: current Accounts source has mobile/password identity and UserAddress, but no OTP challenge or verified-phone claim. Actual accountable Identity/OTP owner remains NOT IDENTIFIED. Status: OPEN / BLOCKING P0.
- XAPP-06 / OD-07: no Notification app/provider/queue/receipt/retry implementation appears in current Logistics tree/configuration. Actual service owner/provider remains NOT IDENTIFIED. Console email is not production delivery. Status: OPEN / BLOCKING P0.
- D-ID and D-NOT are recorded as NOT_PREPARED because recipient identity is not known; no outreach has been sent.
- ID-01..ID-14 and NOT-01..NOT-14 are proposed proof cases in Session 02.73; none executed.
- P0-01..P0-06 test decomposition is recorded in Session 02.73. OP-01..OP-34 remain NOT EXECUTED.
- Logical ownership boundaries remain unchanged. No provider, API, schema, OTP parameters, retry schedule, implementation or freeze is approved.

**Authority correction:** the Session 02.71 historical entry in §24 is superseded by the corrected LOGISTICS-only matrix and the Session 02.72 correction. Its former external-source attribution is not valid current evidence. Current Logistics `main` is the only source baseline.


## 27. Session 02.74 — Exact test inventory and canonical P0 register

- Current-main test tree and exact Accounts/Orders/Stores test paths were inspected.
- Existing StoreHours, weekly schedule, payment, cancellation and address tests are recorded as EXISTS_UNRUN or PARTIAL_COVERAGE_UNRUN in LOGISTICS_V1_P0_CANONICAL_TEST_CASE_REGISTER.md.
- No fulfillment-generation/Shipment test, OTP/verified-phone test, Notifications provider test or complete return/disposition test was identified in the current tree.
- The existing StatusTests.test_cancel_after_payment_restores_stock expectation conflicts with approved OD-05; it is not valid proof of post-custody stock safety.
- Proposed P0 case specifications are not implemented or executed. OP-01..OP-34 remain NOT EXECUTED.
- D-ID/D-NOT evidence clauses are detailed in the Session 02.74 intake worksheet; both remain NOT_PREPARED.
- P0-01..P0-06 remain OPEN. P0-03 remains CHANGE_REQUIRED; P0-04/P0-05 remain BLOCKED on owner/provider identification.
- No source implementation, test code, schema or migration changed. No freeze/implementation authorization.


## Session 02.75 — Decision Closure and Current V1 Applicability

The canonical decision-by-decision classification is [Session 02.75 Final Decision-Closure Matrix](LOGISTICS_V1_SESSION_02_75_FINAL_DECISION_CLOSURE_MATRIX.md). Apply the following precedence:

- LOG-525 governs current V1: customer orders from each originating Store to the customer destination, including multi-store order coordination.
- LOG-526/527 govern participant applicability: Orders is the upstream business boundary; Stores supplies Store/actor/stock facts; Accounts supplies base identity; Geo is a shared technical capability; Carrier is external. Direct Inventory and shop/wholesaler Accounting integration are not current V1 dependencies.
- OD-01..OD-05 and OD-08 are approved policy decisions only; their source conformance and runtime evidence remain OPEN.
- OD-06/OD-07 remain OPEN_EXTERNAL. D-ID/D-NOT are NOT_PREPARED; no owner request was sent.
- P0-01/02/03/06 remain open for source/contract/proof closure. P0-03 is CHANGE_REQUIRED because current paid-shipped cancellation restores Product.stock contrary to OD-05. P0-04/05 remain blocked on actual owner/provider identification.
- H-A remains a binding logical invariant; physical uniqueness/locking enforcement is not proven.
- The Facility tuple-order conflict is not evidenced as a source-level conflict. The prior assertion is unsubstantiated; neither tuple is selected. Broader Facility identity/cardinality/tenant/FK proof remains open.
- XAPP-09a remains reuse/no-change for shared Geo primitives. Road routing, Courier GPS freshness and privacy remain P1.
- Historical SCR/CG Order-Inventory/Accounting artifacts are preserved as broader/future-scope proof obligations, not current V1 participant contracts under LOG-525/527. They are not silently marked CLOSED.

## Sessions 02.76–02.77 — Handoff state

Architecture-design workstream closeout is RECOMMENDED conditionally, subject to product-owner acceptance. This does not close P0/P1 evidence packages or grant Contract Freeze, Physical Design Freeze or Implementation Authorization. Use the H0–H7 sequence in [Session 02.77 Roadmap Handoff](LOGISTICS_V1_SESSION_02_77_ROADMAP_HANDOFF.md); do not repeat broad audits without a specific unresolved clause.



## Session 03.28 — Current Product Source Reconciliation (2026-11-30)

Source baseline: `reza-7367/pinmarket-product` `main@4ec77d9d0e9bcb4b24ee74b864741dbe54825427`. Read-only review only; Product repository was not modified.

| Boundary / XAPP | Current source finding | Disposition |
|---|---|---|
| Orders / XAPP-02 | VendorOrder remains a coarse seller workflow (`pending/processing/shipped/completed/cancelled)); `shipped` is not carrier acceptance or physical custody proof. No independent Logistics handover contract was found. | CHANGE_REQUIRED |
| Stores / XAPP-01 | Store origin, open/closed and weekly hours exist; no durable order/package readiness or pickup authorization fact was found in the inspected source. | CHANGE_REQUIRED |
| Orders + Stores/Product / XAPP-03 | Paid cancellation from `shipped` still restores `Product.stock` immediately. Approved remediation requires a post-dispatch return/receipt/inspection before restock. | SOURCE CHANGE REQUIRED — P0-03 |
| Stores/Product / XAPP-10 | Product stock remains on `stores.Product`; no executable Inventory app and no implemented return receipt/inspection/stock disposition flow were found in the inspected application tree/files. | CHANGE_REQUIRED — P0-06 |
| Delivery responsibility | Product's approved V1 policy is Store-managed only; Logistics Courier/Mission/Assignment/Courier Finance design assumes platform courier operations. | PRODUCT DECISION REQUIRED |

Additional findings:
- Current stock owner is Stores Product; Orders coordinates payment-time all-or-nothing decrement. Logistics remains outside direct stock mutation/reservation under LOG-525.
- Store delivery fee/radius is Store-configured commercial delivery policy, not a Carrier quote or Logistics freight tariff.
- Existing `Vendor.is_active` is not consistently enforced in the inspected discovery/payment paths; keep this as an Orders/Stores eligibility issue, not a Logistics-owned fact.
- Product remediation documents are approved but explicitly implementation-pending. Reading test source is not test execution; tests and CI were not run.

**Required next step:** product-owner disposition between preserving Store-managed V1 (defer/reframe platform courier operations) and explicitly superseding it with platform-managed PinMarket courier delivery. No gate, P0 status or implementation authorization is promoted by this review.

Full evidence and exact blob identities: [Session 03.28 audit](LOGISTICS_V1_SESSION_03_28_CURRENT_PINMARKET_SOURCE_CONTRACT_AUDIT.md).

