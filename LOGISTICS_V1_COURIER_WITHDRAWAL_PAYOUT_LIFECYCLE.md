# چرخه عمر برداشت و پرداخت پیک — Courier Withdrawal & Payout Lifecycle V1

**وضعیت:** طراحی معنایی و کنترل‌های عملیاتی؛ Contract Freeze / Physical Design Freeze تصویب نشده  
**تاریخ:** 2026-11-28  
**مالک دامنه:** Logistics / Courier Finance  
**Accounting فروشگاه‌ها و عمده‌فروشان:** خارج از دامنه و بدون dependency

## 1. هدف و مرز

این سند چرخه عمر درخواست برداشت (Withdrawal Request)، تلاش انتقال وجه (Payout Attempt) و اثر مالی آن‌ها در Courier Ledger را از هم جدا می‌کند. هدف، جلوگیری از برداشت تکراری، آزادسازی زودهنگام رزرو، تسویه بدون مدرک و مداخله مالی بدون اختیار است.

- Withdrawal درخواست پیک برای استفاده از بخشی از AVAILABLE است.
- Reservation اثر مالی اتمیک پذیرش درخواست و انتقال AVAILABLE → RESERVED است.
- Payout Attempt تلاش مستقل برای انتقال یک مبلغ رزروشده از طریق payment rail است.
- Provider acknowledgement/reconciliation مدرک نتیجه انتقال است؛ پاسخ HTTP یا timeout به‌تنهایی نتیجه مالی محسوب نمی‌شود.
- Courier Ledger تنها مرجع تغییر مانده عملیاتی پیک است.

این چرخه نه کیف پول/پول الکترونیکی است و نه general ledger. هیچ ارتباطی با Accounting فروشگاه‌ها/عمده‌فروشان ندارد.

## 2. Invariants غیرقابل‌مذاکره

1. هیچ Withdrawal پذیرفته‌شده‌ای بدون reservation متناظر وجود ندارد؛ ایجاد درخواست پذیرفته‌شده و posting رزرو باید در یک مرز تراکنشی اتمیک انجام شوند.
2. فقط AVAILABLE قابل رزرو است؛ PENDING، HELD، RESERVED، PAID، DEDUCTED و VOID قابل برداشت نیستند.
3. مجموع reservationهای باز و settlementهای قبلی یک Withdrawal هرگز از مبلغ پذیرفته‌شده آن بیشتر نمی‌شود.
4. برای هر tranche رزروشده، حداکثر یک Payout Attempt انتقالی unresolved می‌تواند وجود داشته باشد؛ تلاش موازی برای همان مبلغ ممنوع است.
5. UNKNOWN/TIMEOUT/connection loss وضعیت unresolved است؛ رزرو حفظ می‌شود و انتقال مجدد همان مبلغ ممنوع است.
6. آزادسازی رزرو فقط پس از اثبات عدم انتقال وجه و تأیید قطعی failure/cancellation مجاز است.
7. انتقال به PAID فقط پس از acknowledgement معتبر و reconciliation قابل اتکا مجاز است.
8. partial settlement فقط مبلغ تأییدشده را به PAID منتقل می‌کند؛ باقی‌مانده RESERVED می‌ماند تا settle یا release قطعی شود.
9. status به‌تنهایی اثر مالی ندارد؛ هر تغییر bucket باید journal posting یکتا و قابل audit داشته باشد.
10. تمام commandها، provider events و reconciliationها idempotent هستند؛ payload متفاوت با identity یکسان conflict است.
11. اصلاح سابقه با append-only reversal/adjustment انجام می‌شود؛ حذف یا overwrite ممنوع.
12. هیچ actor واحدی نباید بدون کنترل مستقل، هم درخواست مالی حساس را ایجاد کند و هم همان را approve کند.

## 3. Withdrawal Request lifecycle

### 3.1 ایجاد و پذیرش

درخواست برداشت باید شامل courier/account، currency، amount، client/business idempotency identity، زمان درخواست و روش/مقصد پرداختِ مجاز به‌صورت reference امن باشد. اطلاعات حساس مقصد پرداخت نباید در journal کپی شود.

فرمان پذیرش در یک transaction منطقی:
1. هویت و مجوز پیک بررسی شود.
2. account فعال و currency ثابت بررسی شود.
3. idempotency identity بررسی شود؛ payload یکسان نتیجه قبلی را برمی‌گرداند و payload متفاوت conflict است.
4. سیاست‌های فعال برداشت (در صورت تصویب) و محدودیت‌های account بررسی شوند.
5. AVAILABLE قابل اتکا در نقطه serialize بررسی شود.
6. فقط در صورت کفایت AVAILABLE، Withdrawal Request و posting یکتای AVAILABLE → RESERVED با هم ثبت شوند.
7. reference رزرو به درخواست متصل شود و projection سازگار/قابل‌بازیابی بماند.

اگر هر شرط رد شود، درخواست رد می‌شود و هیچ posting مالی یا رزروی ایجاد نمی‌شود. نباید رکورد پذیرفته‌شده‌ای با مبلغی که هنوز رزرو نشده، به‌عنوان برداشت موفق نمایش داده شود.

### 3.2 وضعیت‌های معنایی Withdrawal

| وضعیت | معنا | اثر Ledger |
|---|---|---|
| REJECTED | درخواست پیش از reservation رد شده است | بدون movement |
| RESERVED | کل مبلغ پذیرفته‌شده رزرو شده است | AVAILABLE → RESERVED |
| PROCESSING | حداقل یک attempt ارسال/در حال پردازش است | بدون movement جدید |
| RECONCILIATION_REQUIRED | نتیجه یک attempt نامعلوم است | مبلغ unresolved در RESERVED |
| PARTIALLY_SETTLED_OPEN | بخشی PAID و باقیمانده هنوز رزرو/نامعلوم است | فقط بخش تأییدشده RESERVED → PAID |
| PARTIALLY_SETTLED_CLOSED | بخشی PAID و باقیمانده با failure قطعی آزاد شده است | PAID برای بخش موفق؛ remainder به AVAILABLE |
| SETTLED | کل مبلغ پذیرفته‌شده با مدرک معتبر پرداخت شده است | کل مبلغ RESERVED → PAID |
| RELEASED | هیچ مبلغی پرداخت نشده و تمام reservation با نتیجه قطعی آزاد شده است | RESERVED → AVAILABLE |
| CANCEL_REQUESTED | درخواست لغو ثبت شده، اما نتیجه انتقال هنوز قطعی نیست | بدون release تا تأیید قطعی |

وضعیت‌های aggregate مانند PARTIALLY_SETTLED_OPEN/CLOSED از مبلغ‌های settled، reserved و released مشتق می‌شوند؛ آن‌ها نباید جایگزین journal شوند. REJECTED پیش از reservation است و با RELEASED پس از reservation یکسان نیست.

### 3.3 لغو

- پیش از ایجاد Payout Attempt، لغو می‌تواند با کنترل مجوز انجام شود؛ reservation فقط در همان transaction با WITHDRAWAL_RELEASE آزاد می‌شود.
- پس از submit شدن به provider، درخواست لغو صرفاً یک command است؛ تا زمانی که provider عدم انتقال و cancellation مؤثر را تأیید نکرده، مبلغ RESERVED می‌ماند.
- اگر هم‌زمان پاسخ settlement و cancellation برسند، نتیجه با external reference و reconciliation حل می‌شود؛ هیچ‌کدام صرفاً بر اساس زمان دریافت، بر دیگری غلبه نمی‌کند.
- لغو پس از پرداخت کامل، لغو مالی نیست؛ فقط مسیر پشتیبانی/اصلاح جداگانه و policy recovery مصوب می‌تواند مطرح شود.

## 4. Payout Attempt lifecycle

هر attempt شناسه داخلی مستقل، Withdrawal reference، مبلغ و currency، payment rail/provider، idempotency identity مخصوص provider، زمان‌های submit/response، external reference و آخرین reconciliation evidence دارد.

| وضعیت Attempt | تفسیر | رفتار رزرو |
|---|---|---|
| CREATED | attempt ساخته شده ولی هنوز ارسال نشده | RESERVED |
| SUBMITTED | درخواست انتقال به provider ارسال شده | RESERVED |
| PROCESSING | provider در حال پردازش است | RESERVED |
| UNKNOWN | timeout، پاسخ ناقص یا نتیجه نامعلوم | RESERVED؛ retry انتقال ممنوع |
| SETTLED_CONFIRMED | انتقال این مبلغ با مدرک معتبر تأیید شده | همان مبلغ به PAID |
| FAILED_CONFIRMED | عدم انتقال با مدرک معتبر تأیید شده | مبلغ مربوط می‌تواند آزاد شود |
| CANCELLED_CONFIRMED | لغو مؤثر و عدم انتقال تأیید شده | مبلغ مربوط می‌تواند آزاد شود |
| PARTIALLY_SETTLED | بخشی از مبلغ انتقال یافته و باقیمانده تعیین تکلیف نشده | settled به PAID؛ remainder در RESERVED |

### 4.1 Retry policy

- Retry فنیِ ارسال همان command فقط با همان provider idempotency key و فقط وقتی قرارداد provider تضمین کند درخواست تکراری انتقال دوم ایجاد نمی‌کند مجاز است.
- پس از UNKNOWN، ابتدا query/reconciliation همان attempt انجام می‌شود؛ ساخت attempt انتقالی جدید برای همان مبلغ ممنوع است.
- attempt جدید فقط پس از FAILED_CONFIRMED یا CANCELLED_CONFIRMED برای attempt قبلی و تعیین تکلیف کامل مبلغ unresolved مجاز است.
- attempt جدید شناسه و idempotency identity مستقل دارد، اما به همان Withdrawal و reservation lineage ارجاع می‌دهد.
- retry schedule، تعداد retry و provider-specific protocol تا انتخاب rail باز است؛ هیچ زمان‌بندی عمومی hard-code نمی‌شود.

## 5. Partial settlement و amount accounting

برای هر Withdrawal باید مبالغ زیر قابل محاسبه و تطبیق باشند:

- requested_amount: مبلغ اولیه پذیرفته‌شده؛
- settled_amount: مجموع مبالغی که با مدرک معتبر به PAID منتقل شده‌اند؛
- reserved_amount: مبلغ unresolved یا در حال پرداخت؛
- released_amount: مبلغی که پس از failure/cancellation قطعی به AVAILABLE برگشته است.

در هر نقطه journal-consistent:

requested_amount = settled_amount + reserved_amount + released_amount

همه مبالغ در همان currency هستند؛ تبدیل ارز یا جمع ارزهای مختلف ممنوع است. هر movement باید به tranche/attempt/withdrawal مربوط متصل باشد تا settlement یا release دوباره‌شماری نشود.

اگر provider فقط بخشی را settle کند:
- فقط مقدار تأییدشده به PAID منتقل می‌شود؛
- باقیمانده RESERVED می‌ماند؛
- باقی‌مانده تنها با settlement معتبر یا failure/cancellation قطعی تعیین تکلیف می‌شود؛
- برداشت جدید برای مبلغ unresolved مجاز نیست.

## 6. Reconciliation contract boundary

Reconciliation باید attempt و external reference را با شواهد معتبر provider/rail تطبیق دهد. حداقل داده قابل ردیابی:
- provider/rail identity و نسخه قرارداد؛
- internal attempt ID و Withdrawal ID؛
- provider idempotency key و external reference؛
- مبلغ و currency درخواستی و مبلغ/currency نتیجه؛
- provider status/code و occurrence time؛
- زمان دریافت و زمان reconciliation؛
- evidence/source reference و نتیجه تطبیق؛
- actor یا system principal و correlation/causation identity.

قواعد:
1. مبلغ، currency، مقصد امن و شناسه‌ها باید با attempt مورد انتظار تطبیق کنند.
2. event تکراری با همان identity و payload برابر no-op است؛ payload متناقض conflict و quarantine می‌شود.
3. event خارج از ترتیب باید با query/reconciliation حل شود؛ آخرین timestamp به‌تنهایی تعیین‌کننده نیست.
4. پاسخ موفق بدون external reference یا evidence کافی، برای posting به PAID کافی نیست.
5. اگر provider وضعیت قطعی ارائه نکند، UNKNOWN حفظ می‌شود و مورد در صف reconciliation می‌ماند.
6. reconciliation دستی باید evidence و actor داشته باشد و مشمول approval matrix باشد؛ تغییر مستقیم bucket ممنوع است.

## 7. Authority و separation-of-duties baseline

این ماتریس capability را مشخص می‌کند، نه نام اشخاص یا ساختار سازمانی نهایی را:

| نقش/Actor مفهومی | مجاز | غیرمجاز |
|---|---|---|
| Courier | ایجاد درخواست، مشاهده ledger/withdrawal خودش، درخواست لغو | تغییر ledger، approve کردن درخواست خود، مشاهده حساب دیگران |
| Courier Finance service | validate policy، رزرو اتمیک، ساخت attempt، ثبت event معتبر و projection | ساخت earning بدون qualifying proof، تغییر دستی مانده |
| Payment adapter | submit/query/cancel طبق قرارداد، تحویل provider response | تعیین eligibility، تغییر earning، آزادسازی مستقل رزرو یا تغییر bucket |
| Reconciliation service/operator | تطبیق attempt و evidence، ثبت نتیجه با identity/audit | اعلام paid/failed بدون evidence معتبر، حذف attempt |
| Finance operations reviewer | بررسی exception و تأیید عملیات مجاز طبق policy | تأیید تغییر مالی‌ای که خودش بدون کنترل مستقل ایجاد کرده است |
| Support operator | مشاهده محدود و ثبت درخواست بررسی/لغو | ویرایش مانده، approve deduction، force-settle یا release |
| Security/admin authority | freeze/unfreeze و کنترل دسترسی طبق policy مصوب | حذف تاریخچه یا bypass کردن journal |

حداقل کنترل V1 پیشنهادی:
- هر manual adjustment، deduction استثنایی، release دستی و reconciliation override باید maker/checker مستقل داشته باشد.
- creator و approver یک عملیات حساس نمی‌توانند یک principal باشند.
- خودکارسازی provider acknowledgement فقط در صورت تطبیق دقیق identity، amount، currency و evidence مجاز است.
- account freeze اختیار محدود، reason-coded، زمان‌دار/قابل بازبینی و audit‌شده می‌خواهد.
- پیک هرگز به حساب/درخواست پیک دیگر دسترسی ندارد؛ دسترسی staff نیز least-privilege و scope-limited است.

نام roleها، سقف approval، آستانه‌های maker/checker و اختیار نهایی freeze تا تعیین ساختار عملیاتی و الزامات قانونی باز می‌مانند.

## 8. Exceptions و recovery boundary

- اختلاف مبلغ/currency، external reference تکراری با payload متفاوت، provider event متناقض و missing evidence باید به exception/quarantine بروند.
- reversal earning پیش از payout می‌تواند فقط با movement مجاز از bucket فعلی انجام شود.
- reversal پس از reserve نیازمند تعیین تکلیف attempt و reservation است.
- reversal پس از PAID به‌صورت خودکار deduction یا negative balance نمی‌سازد؛ recovery/offset آینده خارج از V1 تا تصویب policy قانونی/قراردادی است.
- chargeback یا برگشت وجه provider، یک رخداد جدید reconciliation است؛ نباید PAID تاریخی را overwrite کند.
- account freeze مانع عملیات خروجی جدید می‌شود، اما نباید postingهای لازم برای ثبت settlement واقعی یا correction مجاز را مسدود کند.

## 9. Adversarial scenarios و معیار پذیرش

پیش از Contract/Physical Freeze باید دست‌کم این سناریوها با test vectors و در مرحله بعد PostgreSQL concurrency proof پوشش داده شوند:

1. دو درخواست هم‌زمان با مجموع بیش از AVAILABLE؛ overspend رخ ندهد.
2. همان idempotency key و payload برابر؛ یک Withdrawal و یک reservation.
3. همان idempotency key با amount/currency متفاوت؛ conflict، بدون posting دوم.
4. crash میان ساخت request و reservation؛ یا هر دو commit شوند یا هیچ‌کدام.
5. crash پس از reservation و پیش از provider submit؛ مبلغ محفوظ و recovery قابل ادامه باشد.
6. timeout پس از آن‌که provider وجه را منتقل کرده؛ مبلغ RESERVED بماند و duplicate transfer رخ ندهد.
7. cancellation request هم‌زمان با settlement؛ reconciliation نتیجه واحد تعیین کند.
8. duplicate success acknowledgement؛ فقط یک settlement posting.
9. success acknowledgement با amount/currency/reference نامنطبق؛ quarantine، بدون PAID.
10. partial settlement و duplicate partial event؛ فقط amount یکتا settle شود.
11. partial settlement همراه با failure remainder؛ فقط remainder آزاد شود.
12. failure پاسخ HTTP بدون evidence عدم انتقال؛ release انجام نشود.
13. retry attempt جدید پیش از final failure attempt قبلی؛ رد شود.
14. provider event خارج از ترتیب؛ journal و aggregate status سازگار بمانند.
15. دستی‌کاری Support برای balance؛ مجوز/مسیر وجود نداشته باشد.
16. creator=approver برای manual correction؛ رد شود.
17. account freeze هم‌زمان با withdrawal؛ ترتیب تراکنشی و نتیجه قطعی باشد.
18. rebuild projection پس از مجموعه eventهای تکراری/خارج از ترتیب؛ نتیجه با journal یکسان باشد.

این‌ها معیارهای طراحی/تست هستند؛ هنوز اجرا نشده‌اند.

## 10. تصمیم‌های بسته‌شده در این مرحله

- Withdrawal Request، reservation و Payout Attempt مفاهیم مستقل‌اند.
- پذیرش Withdrawal و reservation اتمیک‌اند؛ درخواست پذیرفته‌شده بدون رزرو وجود ندارد.
- UNKNOWN/TIMEOUT به‌معنی unresolved است؛ reservation حفظ می‌شود و انتقال مجدد همان مبلغ تا reconciliation/failure قطعی ممنوع است.
- attempt جدید فقط پس از failure/cancellation قطعی attempt قبلی مجاز است.
- partial settlement به تفکیک مبلغ و با conservation equation مدیریت می‌شود.
- settlement و release فقط با evidence قطعی و idempotent posting انجام می‌شوند.
- payment adapter اختیار تعیین earning، تغییر balance یا release مستقل ندارد.
- maker/checker برای عملیات دستی حساس لازم است؛ Support مجوز دستکاری ledger ندارد.
- هیچ dependency به Accounting فروشگاه‌ها/عمده‌فروشان ایجاد نمی‌شود.

## 11. موارد باز و freeze blockers

1. payment rail/provider، semantics idempotency، query، cancel و settlement evidence؛
2. currency بازار، minor unit، precision، rounding و حدهای مبلغ؛
3. حداقل/حداکثر برداشت، schedule، fee و تعداد درخواست؛
4. approval matrix نهایی، maker/checker thresholds و account freeze authority؛
5. مقصد پرداخت و الزامات verification/privacy/security؛
6. مهلت reconciliation و SLA بررسی UNKNOWN؛
7. پذیرش و رفتار واقعی partial payout در provider منتخب؛
8. retention، privacy، مالیات و الزامات قانونی/قراردادی؛
9. transaction isolation/locking و الگوی projection persistence؛
10. recovery پس از payout نهایی و هرگونه offset آینده.

## 12. وضعیت

**Withdrawal/Payout Lifecycle Semantic Design: تکمیل مفهومی اولیه.**  
**Contract Freeze: NOT APPROVED. Physical Design Freeze: NOT APPROVED. Implementation Authorization: NOT APPROVED.**  
هیچ provider، نرخ، حد برداشت، schema، ORM، API، Migration یا payment integration تصویب نشده است. هیچ تست یا PostgreSQL concurrency proof اجرا نشده است.
