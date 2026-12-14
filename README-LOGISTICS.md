# PinMarket Logistics — راهنمای شروع و وضعیت جاری

این فایل نقطهٔ ورود مهندسان و عامل‌های کدنویس است. وضعیت کامل پروژه، شکاف‌ها و ترتیب ادامه در گزارش LOG-926 و اسناد Canonical زیر ثبت شده است.

## محدوده و مالکیت

Logistics یک Modular Monolith درون یک Django app با نام logistics است. زیرماژول‌ها packageهای داخلی هستند، نه Django app مستقل.

- **Orders:** سفارش تجاری، VendorOrder، وضعیت و Fulfillment Authorization.
- **Stores:** اطلاعات فروشگاه، readiness، nomination و handover evidence.
- **Accounts:** هویت پایه و ورود.
- **Geo:** داده‌ها و قراردادهای جغرافیایی مشترک.
- **Logistics:** Shipment، Mission، Dispatch، Assignment، Pickup/Custody، عملیات حمل، Recovery و شواهد لجستیکی.

این مرزبندی به معنی بازطراحی Accounts یا Stores در کار Logistics نیست؛ Logistics باید از قراردادها و sourceهای مالک آن دامنه‌ها استفاده کند.

## وضعیت مهندسی جاری — LOG-926 (2026-12-15)

**مرحلهٔ فعلی: هستهٔ Logistics پیاده‌سازی شده؛ جریان عملیاتی کامل تا تحویل نهایی هنوز بسته نشده است.**

هستهٔ پیاده‌سازی‌شده:
- اتصال Orders fulfillment به Logistics از طریق Authorization، Outbox/Inbox و consumer؛
- Shipment تغییرناپذیر و generation-scoped؛
- Mission و sealed Manifest؛
- Eligibility validation، Offer و Assignment؛
- Pickup arrival، Store handover، Courier receipt و Custody؛
- Courier-to-Courier Custody handoff با شواهد دوطرفه و PostgreSQL guards؛
- Assignment closure، بازیابی محدود و Operations membership.

شکاف‌های P0:
- caller/orchestration عملیاتی و Publisher/worker activation؛
- منبع واقعی و تنظیم‌شدهٔ Courier eligibility؛
- کامل نبودن route/callerهای عملیاتی سرویس‌ها؛
- نبود DeliveryProof نهایی و گارد exact-generation برای shipped → completed؛
- نبود قبولی یک vertical slice کامل از authorization تا تحویل گیرنده.

کارهای بعد از بستن مسیر اصلی: return transport/Custody و exception handling، مهاجرت quote به قرارداد Logistics، Facility/FacilityHold و Courier Finance. GPS/road ETA و Store-nominated Courier feature-gated هستند؛ automated payout برای V1 اولیه DISABLED/DEFERRED است؛ Support deferred است.

برای نقشهٔ کامل به LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md مراجعه کنید.

## Gateها

- PS-01 ساختار منطقی: APPROVED / CLOSED.
- End-to-end acceptance: NOT COMPLETE.
- Contract Freeze: NO-GO.
- Physical Design Freeze: NO.
- Global Implementation Authorization: NO-GO خارج از برش‌های دقیقاً مجاز.
- Production/pilot: NOT VERIFIED / NOT APPROVED.

## سیاست تست و CI

- Workflowها manual-dispatch only هستند.
- هیچ تست یا CI بدون approval صریح مالک و scope دقیق اجرا نمی‌شود.
- فقط تست‌های مرتبط با رفتار تغییرکرده پیشنهاد/اجرا می‌شوند.
- Full Suite فقط با ضرورت فنی روشن و approval جداگانه مجاز است.
- برای هر اجرا، commit دقیق، Run ID، scope، نتیجه و skipped jobs ثبت شود.

## مراجع Canonical

1. LOGISTICS_DECISION_LOG.md — تصمیمات مالک و وضعیت binding.
2. LOGISTICS_ROADMAP.md — ترتیب کار و gateهای جاری.
3. LOGISTICS_IMPLEMENTATION_STATUS.md — کد، شواهد و شکاف‌ها.
4. LOG-926_REPOSITORY_WIDE_LOGISTICS_STATUS_AUDIT.md — ممیزی جامع فعلی و نقشهٔ ادامه.
5. LOGISTICS_ARCHITECTURE.md — مرزها و invariants معماری.
6. LOGISTICS_DATA_MODEL.md — مدل منطقی داده.
7. LOGISTICS_INTEGRATION_CONTRACTS.md — قراردادهای بین‌دامنه‌ای.
8. LOGISTICS_PROJECT_STRUCTURE.md — ساختار packageها.
9. LOGISTICS_DOCUMENT_INDEX.md — فهرست اسناد Canonical و پشتیبان.
10. LOGISTICS_CLOUD_HANDOFF.md — دستورالعمل جاری برای ادامهٔ کار.

## قواعد ادامه

- معماری یک Django app / Modular Monolith را دوباره از صفر باز نکن.
- Logistics-first کار کن؛ Orders، Stores، Accounts و Geo فقط از مسیر قراردادهای مالکیتی خودشان مصرف شوند.
- تست‌نوشته‌شده را تست‌اجراشده و test pass محدود را end-to-end acceptance تلقی نکن.
- هیچ provider، worker، production behavior یا feature-gate را بدون evidence/configuration واقعی مفروض نگیر.
- CI را بدون approval دقیق مالک اجرا نکن.
- تغییرات و شواهد را در اسناد Canonical ثبت کن؛ سند موازی یا proof register تکراری نساز.
