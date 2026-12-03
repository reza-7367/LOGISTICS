# PinMarket Logistics — راهنمای شروع و مرجع جاری

این فایل نقطه ورود کوتاه برای مهندسان و عامل‌های کدنویس است. برای تصمیمات و شواهد جزئی، به اسناد Canonical زیر مراجعه کنید؛ تاریخچه‌های قدیمی را به‌عنوان دستور جاری تفسیر نکنید.

## محدوده و مالکیت

Logistics زیرسیستم داخلی PinMarket و یک Modular Monolith درون یک Django app است. زیرماژول‌های آن packageهای داخلی هستند، نه Django appهای مستقل.

- **Orders:** سفارش، وضعیت تجاری و Fulfillment Authorization.
- **Stores:** فروشگاه، readiness، nomination و Store handover evidence.
- **Accounts:** هویت و ورود.
- **Geo:** داده‌ها و قراردادهای جغرافیایی مشترک.
- **Logistics:** Shipment، Mission، Dispatch، Assignment، Pickup/Custody، عملیات حمل، Recovery و شواهد لجستیکی.

کاتالوگ و لجستیک دو بخش از محصول نهایی PinMarket هستند و در آینده یکپارچه خواهند شد؛ فایل‌ها و قراردادهای مشترک Orders و Stores باید با حفظ مالکیت فعلی هماهنگ شوند.

## وضعیت مهندسی جاری — LOG-857 (2026-12-03)

- LOG-855: قفل‌گذاری full-manifest برای Recovery/Assignment/Courier پیاده‌سازی، ادغام و CI-qualified شده است.
- LOG-856: اصلاح lock target در مسیرهای Orders CANCELLED/SHIPPED ادغام شده و regressionهای SQL آن ثبت شده‌اند.
- شواهد PostgreSQL 18.6/PostGIS 3.6.2 و SQL واقعی Orders برای دیتابیس توسعه در LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md ثبت شده‌اند.
- کار باز: تکمیل Recovery و Courier reconciliation در A0-I، یکپارچه‌سازی per-writer wait-for graph، بررسی FK KEY SHARE/unique-index/trigger waits، SQL qualification برای Handoff و ترتیب PK در Mission creation، و طراحی ماتریس adversarial دو connection.
- OP-18 هنوز پیاده‌سازی و qualification نشده است.
- **Physical Design Freeze = NO. Implementation Authorization = NO-GO برای کارهای gated. Logistics V1 کامل یا Production-ready نیست.**

Baseline مستنداتی این پاک‌سازی روی main با HEAD برابر 723c9178c2cf2f5902d7fb8e1511081edd6a8635 آغاز شد. آن HEAD تست نشده بود؛ آخرین Run موفق قابل مشاهده قبل از آن روی Commit قدیمی‌تر 965fbda... اجرا شده بود. این پاک‌سازی مستنداتی به‌تنهایی هیچ ادعای تست جدیدی ایجاد نمی‌کند.

## سیاست قطعی تست و CI — LOG-857

- Workflowها manual-dispatch only هستند؛ هیچ اجرای خودکار push/pull_request مجاز نیست.
- هیچ تست یا CI بدون تأیید صریح مالک اجرا نمی‌شود.
- پس از تغییر، فقط تست‌های مرتبط با فایل‌ها و رفتارهای تغییرکرده پیشنهاد/اجرا می‌شوند.
- Full Suite فقط با ضرورت فنی روشن و تأیید جداگانه مالک مجاز است.
- برای هر اجرای تأییدشده باید scope/labels، commit دقیق، Run ID، نتیجه و skipped jobs ثبت شود.

## مراجع Canonical

1. [دفتر تصمیمات مالک](LOGISTICS_DECISION_LOG.md) — تصمیمات binding و وضعیت آن‌ها.
2. [وضعیت پیاده‌سازی](LOGISTICS_IMPLEMENTATION_STATUS.md) — کد، شواهد، تست‌ها و شکاف‌های باقی‌مانده.
3. [نقشه راه](LOGISTICS_ROADMAP.md) — Gateها، ترتیب اجرا و گام بعدی.
4. [معماری](LOGISTICS_ARCHITECTURE.md) — دامنه‌ها، invariants و مرزهای مالکیت.
5. [مدل داده](LOGISTICS_DATA_MODEL.md) — موجودیت‌ها و روابط.
6. [قراردادهای یکپارچه‌سازی](LOGISTICS_INTEGRATION_CONTRACTS.md) — قراردادهای بین‌دامنه‌ای.
7. [ساختار پروژه](LOGISTICS_PROJECT_STRUCTURE.md) — ساختار packageها و قواعد وابستگی.
8. [فهرست اسناد](LOGISTICS_DOCUMENT_INDEX.md) — فهرست کامل اسناد مرجع و مشخصات پشتیبان در ریشه مخزن.
9. [تطبیق شواهد LOG-856](LOG-856_CURRENT_EVIDENCE_RECONCILIATION.md) — شواهد دقیق PostgreSQL، SQL و CI آن مرحله.
10. [دستورالعمل Cloud](LOGISTICS_CLOUD_HANDOFF.md) — ترتیب مطالعه، قواعد الزام‌آور و اولین وظیفه read-only عامل کدنویس.

## قواعد ادامه کار

- ابتدا این فایل، Decision Log، Roadmap و Implementation Status را بخوان.
- وضعیت واقعی main و شواهد مرتبط را بررسی کن؛ تاریخچه را با وضعیت جاری اشتباه نگیر.
- کار مستقل و ایمن را به‌خاطر Gate نامرتبط متوقف نکن، اما از Gateهای مستقیم امنیت/صحت عبور نکن.
- هیچ مالکیت یا قرارداد بین‌دامنه‌ای را حدس نزن.
- CI را اجرا نکن مگر مالک صریحاً همان اجرای مشخص را تأیید کرده باشد.
- تغییرات و شواهد را در اسناد Canonical ثبت کن؛ سند موازی یا Roadmap موازی نساز.
