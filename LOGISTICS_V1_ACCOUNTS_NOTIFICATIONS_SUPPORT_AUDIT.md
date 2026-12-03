# ممیزی منبع Accounts، Notifications و Support برای Logistics V1

- تاریخ: 2026-11-28
- مخزن: `reza-bagheri66/LOGISTICS`
- شاخه: `main`
- commit مبنای بررسی: `18cfa51420860df2c66e7bf07ccce2362361be2e`
- نوع بررسی: خواندن درخت مخزن، مدل‌ها، فرم‌ها، viewها، URLها، تنظیمات و تست‌های موجود
- اجرا: هیچ تستی اجرا نشده؛ هیچ کد یا migration تغییر نکرده است.

## 1. دامنه و baseline

در درخت مخزن، اپ `accounts` وجود دارد؛ اپ‌های مستقل `notifications`، `notification` و `support` وجود ندارند. در `INSTALLED_APPS` نیز فقط اپ‌های `common`, `geo`, `accounts`, `measurement`, `media_assets`, `catalog`, `stores`, `cart`, `orders` به‌علاوه Django contrib دیده می‌شوند.

فایل‌های اصلی بررسی‌شده:
- `accounts/models.py` — SHA: `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1`
- `accounts/managers.py` — SHA: `b241529ea583fa810ee5bc0f5a9c20c0d79d2517`
- `accounts/validators.py` — SHA: `088bf74c83e29a0d642f524ddfe1eba7da8a6961`
- `accounts/forms.py` — SHA: `e6f9ec626bdc5be06bf8d602b471b22f726a20ca`
- `accounts/views.py` — SHA: `00aac653f57379ffe5e7d76bdc0c531f83aca49c`
- `accounts/urls.py` — SHA: `13daa94d239b8a041bae63fc14753fd696179c33`
- `accounts/tests.py` — SHA: `7bc3bbcb8d0d95e8fbb4d4304c1b4a89836216d6`
- `FreshMarket/settings.py` — SHA: `18074b49b19c703474dcb6335b0920289d4b5383`
- `requirements.txt` — SHA: `ffe58384c6589147ecaf09e4c26c22e0097398e0`

## 2. Accounts — رفتار مشاهده‌شده

### 2.1 حساب و احراز هویت پایه
- مدل `User` مبتنی بر `AbstractBaseUser` و `PermissionsMixin` است؛ شماره موبایل unique و شناسه ورود است.
- شماره موبایل در source فعلی فقط قالب موبایل ایران (+98 / 09) را می‌پذیرد.
- `is_active`، `is_staff` و permissionهای Django وجود دارند.
- ورود فعلی با شماره موبایل و password است.
- ثبت‌نام پس از اعتبارسنجی فرم، کاربر را مستقیماً ایجاد و login می‌کند.
- هیچ فیلد/مدل/سرویس/URL برای OTP، challenge، phone_verified_at یا تأیید مالکیت شماره در Accounts مشاهده نشد.
- در `requirements.txt` وابستگی مشخصی برای SMS/OTP یا provider پیامک دیده نشد.

**نتیجه:** هویت حساب و ورود رمزعبوری وجود دارد، اما «شماره تأییدشده» از نظر فنی اثبات نمی‌شود. برای V1 نباید وجود شماره در User را معادل اثبات مالکیت شماره تلقی کرد.

### 2.2 Recipient و دسترسی سفارش
- `UserAddress` دارای full_name و phone_number مستقل از شماره ورود User است؛ این پایه مناسبی برای ذخیره اطلاعات گیرنده در دفترچه آدرس است.
- اما این مدل متعلق به حساب کاربر است و به‌تنهایی Recipient snapshot در هر سفارش، دسترسی OTP دریافت‌کننده یا مجوز مشاهده Shipment را فراهم نمی‌کند.
- در Accounts سرویس یا permission ویژه برای دسترسی دریافت‌کننده به سفارش/مرسوله مشاهده نشد.

**نتیجه:** مالکیت اطلاعات سفارش و snapshot گیرنده باید در Orders تعریف شود؛ Accounts فقط قابلیت احراز شماره/هویت و شناسه حساب را عرضه کند. OTP دریافت‌کننده نباید با حساب‌سازی اجباری برای او گره بخورد.

### 2.3 هویت و صلاحیت پیک
- در مدل‌های Accounts فقط User و UserAddress وجود دارند.
- پروفایل Courier، مدارک هویتی/گواهینامه، تأیید مدارک، صلاحیت عملیاتی، تعلیق پیک و وضعیت eligibility مشاهده نشد.
- `is_staff` و permissionهای عمومی Django جایگزین نقش‌های دامنه‌ای Courier یا Operations Manager نیستند.

**نتیجه:** داده و چرخه صلاحیت پیک باید در ماژول `logistics.couriers` مالکیت شود. Accounts فقط هویت پایه و شناسه User را ارائه کند. اگر در آینده KYC مشترک برای دامنه‌های دیگر لازم شد، استخراج سرویس مشترک جداگانه بررسی می‌شود؛ فعلاً abstraction عمومی KYC نسازیم.

## 3. Notifications — وضعیت source baseline

- هیچ اپ/ماژول Notifications در درخت مخزن یا `INSTALLED_APPS` پیدا نشد.
- backend ایمیل تنظیم‌شده `django.core.mail.backends.console.EmailBackend` است؛ این تنظیم برای محیط توسعه/نمایش است و زیرساخت ارسال واقعی push/SMS/in-app محسوب نمی‌شود.
- URL، مدل، صف، provider، delivery receipt، retry یا deduplication اعلان در این baseline مشاهده نشد.
- هیچ قرارداد قابل استنادی برای ارسال OTP یا اعلان سفارش در مخزن وجود ندارد.

**نتیجه:** زیرساخت اعلان مشترک در این source baseline موجود نیست. Logistics نباید سامانه اعلان موازی بسازد. پیش از بهره‌برداری واقعی، اپ/سرویس Notification پلتفرم باید جداگانه طراحی/انتخاب و مالک آن مشخص شود. تا آن زمان، قرارداد خروجی رویدادهای Logistics را می‌توان مستقل و provider-neutral تعریف کرد؛ ارسال واقعی و OTP عملیاتی dependency مسدودکننده است.

## 4. Support — وضعیت source baseline

- اپ یا ماژول Support در درخت مخزن و `INSTALLED_APPS` وجود ندارد.
- مدل Ticket، assignment، priority، attachment، status history یا رابط پشتیبانی عمومی در این baseline مشاهده نشد.

**نتیجه:** نیاز محصولی به پشتیبانی پیک پابرجاست، اما سیستم عمومی پشتیبانی در این مخزن هنوز قابل استفاده/ارجاع نیست. در Logistics فقط شناسه context و قرارداد ارجاع تیکت در نظر گرفته شود؛ سیستم تیکت موازی داخل Logistics ساخته نشود. وجود سامانه پشتیبانی بیرون از این مخزن هنوز تأیید نشده است.

## 5. ماتریس تصمیم و اولویت

| شناسه | یافته | اقدام لازم | اولویت | وضعیت |
|---|---|---|---|---|
| XAPP-05 | User و UserAddress وجود دارند؛ OTP و verified mobile و Recipient access وجود ندارد | تأیید موبایل و قرارداد OTP/دسترسی گیرنده با مالک Accounts/Identity | P0 | CHANGE_REQUIRED |
| XAPP-06 | Notification app/provider وجود ندارد | تعیین مالک سرویس مشترک و قرارداد event/delivery/OTP؛ بدون ساخت notification موازی در Logistics | P0 | CHANGE_REQUIRED |
| XAPP-07 | Support app در source baseline وجود ندارد | تعیین منبع واقعی سیستم پشتیبانی و قرارداد ارجاع؛ adapter در Logistics فقط پس از شناسایی مالک | P1 | CHANGE_REQUIRED |

## 6. حداقل نیازهای قراردادی V1

### Accounts / Identity
- شناسه پایدار User و وضعیت فعال‌بودن حساب.
- عملیات تأیید شماره با OTP، انقضا، rate limit، محدودیت تلاش، مصرف یک‌باره و audit.
- قابلیت بررسی verified بودن شماره؛ ورود password به‌تنهایی این شرط را تأمین نمی‌کند.
- هویت پایه پیک در Accounts باقی می‌ماند؛ مدارک و صلاحیت عملیاتی پیک در Logistics.
- برای گیرنده مهمان، OTP باید بدون الزام به ایجاد حساب کامل امکان احراز دسترسی به همان سفارش/مرسوله را بدهد.
- مجوز دسترسی بر اساس شماره تأییدشده، شناسه مرسوله، نقش گیرنده و بازه زمانی محدود؛ token عمومی قابل حدس ممنوع.

### Notifications
- فرمان ارسال OTP و اعلان business event از طریق سرویس مشترک.
- deduplication key و idempotency برای جلوگیری از پیام تکراری.
- وضعیت queued/sent/delivered/failed در حدی که provider پشتیبانی کند؛ retry کنترل‌شده و عدم افشای اطلاعات حساس.
- Logistics مالک رویداد معنایی است؛ Notification مالک کانال و تحویل پیام.
- در صورت نبود سرویس، محیط production نباید با console email یا ارسال مستقیم از viewها تلقی شود که اعلان واقعی فعال است.

### Support
- ticket context با shipment_id، mission_id، courier_id و نوع رخداد؛ فقط typed IDs.
- پشتیبانی از priority، status، assignee، attachment و audit در سامانه مالک Support.
- عدم ایجاد ticket database یا inbox موازی در Logistics.

## 7. محدودیت شواهد و موارد باز

- این ممیزی فقط source repository در commit مبنا را پوشش می‌دهد؛ سرویس‌های بیرونی، پنل‌های خارج مخزن یا providerهای عملیاتی را نفی نمی‌کند.
- تست‌های Accounts فقط از روی فایل خوانده شده‌اند و اجرا نشده‌اند.
- باید مشخص شود آیا Notifications و Support در مخزن/سرویس دیگری از PinMarket پیاده شده‌اند یا هنوز ایجاد نشده‌اند.
- کشور/قالب موبایل فعلی Accounts ایران‌محور است؛ این محدودیت باید پیش از راه‌اندازی در حوزه‌های جغرافیایی دیگر جداگانه بررسی شود.
- سیاست امنیتی OTP، مدت اعتبار و نرخ محدودیت باید در طراحی امنیتی تعیین شود؛ اعداد فعلاً به‌صورت حدس تثبیت نمی‌شوند.

## 8. جمع‌بندی

Accounts پایه هویت و ورود رمزعبوری را دارد، اما مالکیت شماره موبایل با OTP تأیید نمی‌شود و نقش/صلاحیت Courier نیز در آن وجود ندارد. مدل UserAddress اطلاعات گیرنده را برای آدرس ذخیره می‌کند، ولی جایگزین snapshot گیرنده در سفارش و دسترسی کنترل‌شده به مرسوله نیست.

در source baseline هیچ Notification یا Support app وجود ندارد. بنابراین XAPP-05 و XAPP-06 پیش‌نیازهای P0 برای OTP و اطلاع‌رسانی واقعی‌اند؛ XAPP-07 تا شناسایی سرویس Support مالک، در حد قرارداد/ارجاع باقی می‌ماند. هیچ کد یا migration در این ممیزی تغییر نکرده است.


## 9. Session 02.73 — Current-main revalidation

This historical source audit is now revalidated against the current Logistics `main` source anchors fetched in Session 02.73. The prior audit conclusions remain supported by the current inspected files:

| Current source | Blob SHA | Revalidation result |
|---|---|---|
| `accounts/models.py` | `85b7cadd5d8bbf4f76aff5a02e68b157dda19be1` | Mobile/password account identity and UserAddress; no verified-phone/OTP model claim found |
| `accounts/views.py` | `00aac653f57379ffe5e7d76bdc0c531f83aca49c` | No OTP flow identified |
| `accounts/urls.py` | `13daa94d239b8a041bae63fc14753fd696179c33` | Login/register/logout/profile/address-delete routes only |
| `accounts/managers.py` | `b241529ea583fa810ee5bc0f5a9c20c0d79d2517` | Password-based user creation; no phone verification workflow |
| `accounts/validators.py` | `088bf74c83e29a0d642f524ddfe1eba7da8a6961` | Iran-specific mobile format validation; not ownership verification |
| `FreshMarket/settings.py` | `18074b49b19c703474dcb6335b0920289d4b5383` | No Notifications app in INSTALLED_APPS; console email backend |
| `FreshMarket/urls.py` | `f71a4f9d701bf7bb1e7c6f40f87943a314080206` | No Notification URL include |
| `requirements.txt` | `ffe58384c6589147ecaf09e4c26c22e0097398e0` | No dedicated SMS/OTP/notification provider dependency |

Current root tree also contains no `notifications/`, `notification/` or `support/` app directory. This is a repository-scoped absence finding only; it does not establish that no external service exists.

The actual Identity/OTP owner and Notification owner/provider remain NOT IDENTIFIED. The dispatch tracker still says no request has been sent; no external outreach was performed in Session 02.73. See [Session 02.73 owner discovery and proof decomposition](LOGISTICS_V1_SESSION_02_73_IDENTITY_NOTIFICATION_AND_P0_TEST_DECOMPOSITION.md).
