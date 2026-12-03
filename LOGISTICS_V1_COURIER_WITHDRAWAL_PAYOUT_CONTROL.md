# کنترل چرخه عمر برداشت و پرداخت پیک — Courier Withdrawal & Payout Control V1

**وضعیت:** طراحی معنایی و کنترل عملیاتی؛ نه Contract Freeze، نه Physical Design Freeze  
**تاریخ:** 2026-11-28  
**دامنه:** Courier Finance داخل Logistics V1  
**Accounting فروشگاه‌ها/عمده‌فروشان:** خارج از دامنه و بدون dependency

## 1. هدف و مرز

این سند چرخه عمر درخواست برداشت (Withdrawal)، تلاش انتقال وجه (Payout Attempt)، رزرو Ledger و reconciliation را به هم متصل می‌کند؛ بدون آن‌که این مفاهیم یکی فرض شوند.

- Withdrawal یک درخواست پیک برای برداشت مبلغی از AVAILABLE است.
- Reservation یک movement مالی اتمیک از AVAILABLE به RESERVED است.
- Payout Attempt یک تلاش مشخص برای انتقال وجه از طریق payment rail است.
- Settlement فقط پس از تأیید معتبر انتقال و reconciliation ثبت می‌شود.
- وضعیت درخواست، به‌تنهایی هیچ اثر مالی ندارد؛ اثر مالی فقط با posting متناظر در journal ایجاد می‌شود.
- Logistics مالک lifecycle عملیاتی و Courier Ledger است؛ payment rail فقط اجرای انتقال و شواهد/شناسه‌های آن را فراهم می‌کند.
- هیچ ارتباطی با Accounting فروشگاه‌ها/عمده‌فروشان ایجاد نمی‌شود.

## 2. تفکیک سه lifecycle

### 2.1 WithdrawalRequest

چرخه وضعیت معنایی:

**SUBMITTED → VALIDATING → ACCEPTED → PAYOUT_PENDING → PROCESSING → SETTLED**

مسیرهای جایگزین:

- VALIDATING → REJECTED
- SUBMITTED → CANCELLED فقط پیش از reservation
- ACCEPTED → CANCELLED فقط در صورتی که reservation آزادسازی کنترل‌شده شود و هیچ payout مؤثر/نامشخصی وجود نداشته باشد.
- PAYOUT_PENDING / PROCESSING → UNKNOWN در صورت نامشخص بودن نتیجه rail.
- UNKNOWN → SETTLED پس از reconciliation موفق.
- UNKNOWN → PAYOUT_PENDING فقط پس از اثبات قطعی عدم انتقال و تعیین تکلیف attempt قبلی؛ نه با timeout ساده.
- PROCESSING → PARTIALLY_SETTLED فقط اگر rail واقعاً settlement جزئی را پشتیبانی کند.
- PARTIALLY_SETTLED → SETTLED برای تسویه باقیمانده، یا PARTIALLY_SETTLED با attempt جدید برای بخش باقی‌مانده.
- FAILED_CONFIRMED یا CANCELLED_CONFIRMED نتیجهٔ attempt است؛ درخواست تنها زمانی بسته می‌شود که تمام مبلغ آن یا settle شده یا با posting release آزاد شده باشد.

نام‌های بالا stateهای مفهومی‌اند؛ enum، مدل و state persistence هنوز freeze نشده‌اند.

### 2.2 PayoutAttempt

هر تلاش پرداخت شناسه مستقل و immutable دارد. Retry پس از failure قطعی، attempt جدید است و نباید هویت attempt قبلی را بازنویسی کند.

حالت‌های معنایی:

**CREATED → SUBMITTED → PROCESSING → SETTLED_CONFIRMED**

مسیرهای دیگر:

- SUBMITTED / PROCESSING → UNKNOWN
- UNKNOWN → SETTLED_CONFIRMED پس از تطبیق معتبر
- UNKNOWN → FAILED_CONFIRMED فقط با evidence قطعی از عدم انتقال
- CREATED → CANCELLED_CONFIRMED فقط اگر ارسال/انتقال هنوز ممکن نشده و این موضوع اثبات شده باشد.
- SETTLED_CONFIRMED terminal است؛ اصلاح آن فقط با reconciliation/correction record جدید و مسیر کنترل‌شده ممکن است.

Attempt ناموفق قطعی، باقیمانده رزرو را خودکار آزاد نمی‌کند مگر نتیجه برای همان مبلغ و همان reservation به‌طور کامل تعیین تکلیف شده باشد.

### 2.3 Ledger Reservation

رزرو، مستقل از stateهای UI/Workflow است:

- ایجاد رزرو: AVAILABLE → RESERVED با WITHDRAWAL_RESERVE.
- آزادسازی: RESERVED → AVAILABLE با WITHDRAWAL_RELEASE و فقط برای مبلغی که انتقال آن قطعاً انجام نشده است.
- تسویه: RESERVED → PAID با PAYOUT_SETTLED و فقط برای مبلغی که انتقالش تأیید و reconcile شده است.
- مبلغ نامشخص همواره RESERVED می‌ماند.
- در settlement جزئی، فقط مبلغ تأییدشده به PAID منتقل می‌شود؛ باقی‌مانده RESERVED می‌ماند.

هیچ status update بدون posting متناظر مجاز نیست و هیچ posting نباید صرفاً از روی status استنتاج شود.

## 3. قواعد پذیرش Withdrawal

پیش از رزرو باید تمام موارد زیر بررسی شوند:

1. حساب Courier + currency معتبر و قابل استفاده باشد.
2. هویت و مجوز درخواست‌کننده احراز شود.
3. مبلغ مثبت، در currency همان حساب و مطابق policy فعال باشد.
4. idempotency identity بررسی شود؛ تکرار همان درخواست نتیجه قبلی را برگرداند.
5. هرگونه account freeze، hold یا محدودیت عملیاتی مرتبط بررسی شود.
6. AVAILABLE در یک نقطهٔ سازگار و transaction اتمیک کافی باشد.
7. reservation و ارتباط آن با Withdrawal در یک مرز تراکنشی قابل اطمینان ثبت شوند.
8. درخواست پذیرفته‌شده به همان reservation متصل باشد؛ اتصال به reservation دیگری ممنوع است.

اگر هر شرط برقرار نباشد، درخواست رد می‌شود یا برای بررسی نگه داشته می‌شود؛ هیچ رزرو جزئی یا منفی‌کردن balance به‌عنوان fallback ضمنی مجاز نیست.

## 4. قاعده لغو و رد

### قبل از reservation
درخواست می‌تواند بدون posting مالی به CANCELLED یا REJECTED برسد؛ چون هنوز موجودی جابه‌جا نشده است.

### پس از reservation و قبل از ارسال payout
لغو فقط با WITHDRAWAL_RELEASE برای همان reservation و مبلغ آزادشونده مجاز است. این عملیات باید در برابر هم‌زمانی با شروع payout serialize شود.

### پس از ارسال payout
لغو محلی به‌تنهایی کافی نیست. ابتدا باید نتیجهٔ rail تعیین تکلیف شود:
- اگر انتقال انجام نشده و لغو مؤثر تأیید شده است، release مجاز است.
- اگر انتقال انجام شده است، settlement باید ثبت شود.
- اگر نتیجه نامشخص است، مبلغ RESERVED باقی می‌ماند و درخواست در مسیر UNKNOWN می‌ماند.

پشتیبانی یا operator نمی‌تواند با تغییر status، مبلغ را به AVAILABLE بازگرداند.

## 5. Partial settlement

Partial settlement در مدل معنایی پشتیبانی می‌شود، اما فعال‌سازی عملیاتی آن وابسته به قابلیت اثبات‌پذیر payment rail است.

برای مبلغ رزروشده R و مبلغ تسویه‌شده S:

- 0 < S ≤ R
- فقط S از RESERVED به PAID منتقل می‌شود.
- R - S تا تعیین تکلیف در RESERVED باقی می‌ماند.
- هر acknowledgement باید به attempt، currency، amount و external reference مشخص متصل باشد.
- acknowledgement تکراری برای همان settlement identity نباید posting جدید بسازد.
- مبلغ تسویه‌شده و باقیمانده باید در تمام گزارش‌ها جدا باشند.

اگر rail فقط پرداخت all-or-nothing را پشتیبانی کند، partial settlement در آن adapter غیرفعال می‌ماند؛ مدل نباید قابلیت provider را جعل کند.

## 6. UNKNOWN و reconciliation

UNKNOWN یک وضعیت حفاظتی است، نه خطای قابل retry کور.

محرک‌های UNKNOWN می‌توانند شامل timeout، قطع اتصال، پاسخ ناقص، پاسخ ناسازگار یا عدم تطبیق reference باشند.

رفتار اجباری:

1. reservation حفظ شود.
2. ارسال مجدد انتقال با همان مبلغ تا تعیین تکلیف attempt قبلی ممنوع باشد.
3. reconciliation از مسیر query رسمی rail، webhook امضاشده یا statement معتبر انجام شود؛ منبع نهایی باید برای هر provider مستند شود.
4. رویداد reconciliation باید provider identity، external reference، amount، currency، event/statement identity، زمان دریافت و نتیجه تطبیق را ثبت کند.
5. mismatch مبلغ، ارز، ذی‌نفع یا reference به exception/quarantine برود؛ settlement یا release خودکار نشود.
6. duplicate یا out-of-order provider event باید idempotent و قابل تشخیص باشد.
7. نبود پاسخ از rail به‌معنی failure نیست؛ reservation تا evidence معتبر باقی می‌ماند.

## 7. Authority & segregation-of-duties matrix

این ماتریس capabilityهای لازم را تعریف می‌کند، نه نام اشخاص یا نقش‌های سازمانی نهایی را.

| عملیات | capability لازم | کنترل حداقلی |
|---|---|---|
| ثبت درخواست برداشت | Courier self-service | فقط حساب متعلق به همان Courier؛ احراز هویت و idempotency |
| اعتبارسنجی و پذیرش | Withdrawal validation | قواعد سیستمی؛ عدم امکان تغییر مبلغ/ارز پس از reservation |
| رد درخواست پیش از رزرو | Withdrawal decision | reason code؛ actor و audit |
| ایجاد reservation | Ledger posting service | فقط transaction اتمیک؛ بدون دسترسی مستقیم UI/operator به journal |
| آغاز payout | Payout initiation | attempt یکتا؛ کنترل reservation باقیمانده و provider idempotency |
| لغو payout | Payout cancellation | نیازمند نتیجه قطعی rail؛ status محلی کافی نیست |
| reconciliation | Payout reconciliation | evidence منبع rail؛ idempotent؛ mismatch به quarantine |
| ثبت hold/release | Hold management | case/reference، scope مبلغ، reason، evidence و authority مستقل |
| deduction/adjustment | Financial adjustment | reason، evidence، approver مجاز و audit؛ عدم خودتأییدی پرریسک |
| freeze/unfreeze حساب | Account control | capability محدود، دلیل، scope و بازبینی مستقل |
| مشاهده دفتر | Courier / authorized operations | Courier فقط داده خود؛ operator فقط حداقل scope لازم |

### 7.1 تفکیک وظایف

- یک actor نباید بتواند بدون کنترل مستقل هم adjustment/deduction را ایجاد و هم همان مورد پرریسک را تأیید کند.
- شخص یا سرویس آغازکننده payout نباید بتواند با یک تغییر دستی، reconciliation موفق را جعل کند.
- Support فقط امکان مشاهده و ثبت case/درخواست بررسی دارد؛ حق تغییر balance یا posting ندارد.
- سیستم خودکار می‌تواند transitionهای deterministic را انجام دهد، اما فقط بر اساس policy و evidence معتبر.
- emergency access باید محدود، زمان‌دار، دلیل‌دار و قابل audit باشد؛ break-glass نباید راه عادی عملیات شود.
- حداقل برای Pilot، عملیات مالی حساس باید دارای maker/checker یا کنترل معادل مستقل باشد. اینکه کدام عملیات دقیقاً نیازمند دو تأیید انسانی است، OPEN و وابسته به risk/legal review است.

### 7.2 مواردی که عمداً تعیین نشده‌اند

نام نقش‌های واقعی، تعداد تأییدکنندگان، حد مبلغ برای approval دوم، ساعات پردازش، withdrawal fee، حداقل/حداکثر برداشت و SLA بررسی تعیین نشده‌اند. این موارد تصمیم سازمانی/تجاری/حقوقی‌اند و نباید از سوی طراحی فنی حدس زده شوند.

## 8. Invariants و transaction boundaries

1. هر Withdrawal پذیرفته‌شده دقیقاً به یک account/currency و reservation lineage متصل است.
2. مجموع reservationهای فعال هر account از AVAILABLE قابل رزرو بیشتر نمی‌شود.
3. هر payout attempt فقط به یک Withdrawal و یک مبلغ/currency مشخص متصل است.
4. مجموع PAID برای یک Withdrawal از مبلغ رزروشده آن بیشتر نمی‌شود.
5. مجموع RELEASED + PAID + RESERVED برای یک Withdrawal از مبلغ reserve اولیه بیشتر نمی‌شود؛ هر correction باید با lineage مستقل و قابل reconcile لحاظ شود.
6. یک مبلغ واحد نمی‌تواند هم‌زمان PAID و AVAILABLE یا PAID و RESERVED محسوب شود.
7. UNKNOWN مبلغ را در RESERVED نگه می‌دارد.
8. release فقط برای بخش اثبات‌شدهٔ پرداخت‌نشده مجاز است.
9. status transition و posting مالی باید در یک transaction یا الگوی قابل بازیابی با invariant قابل اثبات ثبت شوند.
10. provider event تکراری یا replayشده posting تکراری نمی‌سازد.
11. payload متفاوت با idempotency identity یکسان conflict است.
12. journal append-only باقی می‌ماند؛ correction با entry جدید و reference به علت/entry قبلی انجام می‌شود.

## 9. Adversarial scenarios برای اثبات بعدی

- لغو Withdrawal هم‌زمان با آغاز payout؛ دقیقاً یکی باید برنده شود و نتیجه دیگر conflict/refresh بگیرد.
- دو درخواست برداشت هم‌زمان با مجموع بیشتر از AVAILABLE؛ overspend نباید رخ دهد.
- timeout پس از آن‌که provider انتقال را انجام داده ولی پاسخ به Logistics نرسیده است؛ مبلغ نباید دوباره پرداخت شود.
- webhook settlement پیش از پاسخ synchronous؛ event باید idempotent باشد.
- دو webhook یکسان یا out-of-order؛ فقط یک اثر مالی.
- external reference تکراری با amount/currency متفاوت؛ quarantine و بدون posting.
- partial settlement چندمرحله‌ای؛ مجموع settlement از reservation تجاوز نکند.
- failure قطعی برای attempt اول و retry با attempt دوم؛ attempt lineage حفظ شود.
- cancellation provider در حالی که transfer قبلاً settle شده؛ تناقض به reconciliation exception برود.
- account freeze هم‌زمان با request؛ ترتیب و نتیجه قطعی باشد.
- operator غیرمجاز تلاش کند hold، release، deduction یا manual settlement ثبت کند؛ رد و audit شود.
- projection عقب‌مانده یا rebuild در زمان withdrawal؛ تصمیم reserve بر مبنای مانده stale انجام نشود.
- correction برای earning پرداخت‌شده؛ به recovery review برود و debt خودکار نسازد.

این موارد test specifications هستند؛ هنوز اجرا نشده‌اند.

## 10. Open decisions و freeze blockers

1. بازار/حوزه قضایی، currency و الزامات مجوز/مالیاتی/نگهداری سوابق.
2. payment rail/provider، قابلیت idempotency، query status، cancellation، webhook signature و statement reconciliation.
3. اینکه payout all-or-nothing است یا partial واقعی پشتیبانی می‌شود.
4. withdrawal schedule، limits، fees، eligibility و SLA.
5. authority matrix نهایی، maker/checker scope و emergency access.
6. grounds و authority برای hold، deduction و recovery.
7. privacy، retention، data residency و حذف/محدودسازی داده provider.
8. transaction isolation/locking و projection persistence در PostgreSQL.
9. نحوه رسیدگی به اختلاف میان provider statement، webhook و وضعیت داخلی.
10. فرآیند dispute و اعتراض پیک.

## 11. وضعیت و مجوز

این سند فقط semantic lifecycle و کنترل‌های لازم را تعریف می‌کند.

- Contract Freeze: NOT APPROVED
- Physical Design Freeze: NOT APPROVED
- Implementation Authorization: NOT APPROVED
- Payment provider/rail selection: NOT APPROVED
- Legal/financial policy approval: NOT PROVIDED
- PostgreSQL concurrency proof: NOT RUN
- Automated tests / CI: NOT RUN

هیچ ORM، API، event payload، Migration، payment adapter یا اتصال به Accounting فروشگاه‌ها با این سند ایجاد یا مجاز نشده است.


## 12. Transaction Proof Specification Linkage — Session 02.55

سناریوهای هم‌زمانی cancel/payout، timeout، worker crash، duplicate/out-of-order provider events، partial settlement، freeze/hold و authority abuse در [LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md](LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md) تعریف شده‌اند. این‌ها test specifications هستند؛ هیچ تستی در Session 02.55 اجرا نشده است.


## 13. Earning / Hold Gate Crosswalk — Session 02.56

مرجع: [Courier Finance Semantic Crosswalk](LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md).

- فقط AVAILABLE قابل برداشت و رزرو است.
- earning در PENDING تا زمانی می‌ماند که proof، attribution، custody، policy و eligibility checks معتبر باشند.
- hold پیش از release مانع انتقال PENDING → AVAILABLE می‌شود؛ hold پس از release با posting، AVAILABLE → HELD انجام می‌شود.
- هر hold/freeze مرتبط باید پیش از withdrawal reservation بررسی شود؛ هیچ مبلغ HELD یا PENDING قابل reserve نیست.
- شکایت یا hold، failure قطعی payout یا مجوز deduction محسوب نمی‌شود.
