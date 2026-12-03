# طراحی دفتر مالی پیک — Courier Ledger V1

**وضعیت:** طراحی مفهومی و semantic contract؛ هنوز Physical Design / Contract Freeze نیست  
**تاریخ:** 2026-11-28  
**دامنه:** Courier Finance داخل Logistics  
**Accounting فروشگاه‌ها و عمده‌فروشان:** کاملاً خارج از دامنه

## 1. هدف و مرز

این سند دفتر عملیاتی درآمد و برداشت هر پیک را تعریف می‌کند. دفتر، مرجع تغییرات مالی عملیاتی پیک است؛ موجودی‌های نمایشی از روی آن و با projection قابل بازسازی به دست می‌آیند.

این دفتر:
- general ledger حسابداری PinMarket یا فروشگاه نیست؛
- کیف پول/پول الکترونیکی یا حساب بانکی محسوب نمی‌شود؛
- به Accounting فروشگاه‌ها/عمده‌فروشان FK، API، event یا dependency ندارد؛
- انتقال وجه را انجام نمی‌دهد؛ payment rail فقط اجرای payout و ارائه reference/acknowledgement است.

## 2. اصول معماری

1. **Append-only journal:** هیچ entry حذف، ویرایش یا overwrite نمی‌شود. اصلاح فقط با posting جبرانی جدید و ارجاع به entry اصلی است.
2. **Source of truth:** journal مرجع حقیقت است؛ balance projection صرفاً cache/read model قابل بازسازی است.
3. **Courier + currency isolation:** هر حساب عملیاتی به یک Courier و یک currency مشخص تعلق دارد. currency پس از اولین posting تغییر نمی‌کند. ارزهای مختلف هرگز در یک balance جمع نمی‌شوند.
4. **Positive amount + explicit movement:** مبلغ هر posting مثبت است؛ اثر آن از bucket مبدأ و مقصد فهمیده می‌شود. مقدار منفی و علامت ضمنی ممنوع است.
5. **No hidden transitions:** وضعیت Withdrawal/Payout با entryهای مشخص و قابل audit تغییر می‌کند؛ تغییر status به‌تنهایی موجودی را جابه‌جا نمی‌کند.
6. **Idempotency:** تمام postingهای ناشی از event، command یا payment acknowledgement دارای business idempotency identity هستند.
7. **No general-ledger expansion:** V1 یک subledger ساده و bucket-based است؛ حساب‌های بدهکار/بستانکار عمومی، chart of accounts، journal بین‌دامنه‌ای و قابلیت‌های حسابداری کامل خارج از scope هستند.

## 3. Account و currency scope

مفهوم دامنه‌ای پیشنهادی: CourierFinanceAccount با کلید معنایی (courier_id, currency).

- برای هر پیک و هر currency حداکثر یک حساب فعال وجود دارد.
- هر posting دقیقاً به یک حساب و همان currency تعلق دارد.
- currency conversion در V1 وجود ندارد؛ انتقال بین ارزها با جمع یا تبدیل ضمنی ممنوع است.
- currency code، minor unit، precision، rounding و محدودیت مبلغ هنوز OPEN هستند و باید پیش از Physical Design Freeze تعیین شوند.
- حساب بسته/مسدودشده نباید posting عملیاتی جدید بپذیرد، جز postingهای اصلاحی/تسویه‌ای که policy صریحاً مجاز کند.

این‌ها هویت‌های مفهومی‌اند؛ نام مدل، نوع کلید، constraint و schema هنوز تصویب نشده‌اند.

## 4. Bucket model — معنای مانده‌ها

هر حساب، balanceهای جداگانه دارد که از journal محاسبه می‌شوند:

| Bucket | معنا |
|---|---|
| PENDING | earning ثبت شده اما هنوز واجد برداشت نیست |
| AVAILABLE | مبلغ واجد شرایط و آزاد برای برداشت |
| HELD | مبلغ محدودشده به علت dispute، review یا hold مجاز |
| RESERVED | مبلغی که برای Withdrawal/Payout رزرو شده و دیگر قابل درخواست مجدد نیست |
| PAID | مبلغی که پرداخت آن با acknowledgement معتبر و reconciliation تأیید شده |
| DEDUCTED | مبلغی که طبق deduction مجاز از حساب عملیاتی خارج شده |
| VOID | مبلغی که با reversal معتبر از چرخه قابل پرداخت خارج شده است |

Bucketهای PAID، DEDUCTED و VOID terminal/reporting buckets هستند و جزو موجودی قابل برداشت نیستند. انتقال از این bucketها فقط با correction/reversal صریح و audit شده مجاز است؛ نه با ویرایش رکورد قبلی.

### 4.1 Balance projection

Projection برای هر account/currency باید حداقل این مقادیر را جداگانه ارائه کند:
- pending;
- available;
- held;
- reserved;
- cumulative paid;
- cumulative deducted;
- cumulative void/reversed.

فیلد balance واحد و مبهم که همه این مفاهیم را مخلوط کند، مرجع حقیقت نیست و نباید API یا UI را به آن وابسته کرد.

### 4.2 Conservation و عدم دوباره‌شماری

هر journal movement یک مبلغ را از یک bucket به bucket دیگر منتقل می‌کند؛ بنابراین انتقال‌هایی مانند release، hold، hold release و withdrawal reserve موجودی کل عملیاتی را خلق یا نابود نمی‌کنند.

ورود یا خروج از چرخه فقط با source/sink مشخص رخ می‌دهد:
- earning معتبر: source → PENDING؛
- deduction مصوب: AVAILABLE → DEDUCTED؛
- reversal معتبر: bucket مربوط → VOID یا bucket جبرانی تعریف‌شده؛
- payout تأییدشده: RESERVED → PAID.

جمع bucketها باید از postingهای journal بازسازی‌پذیر باشد. هیچ عملیات مجاز نیست با نوشتن مستقیم projection، journal را دور بزند.

## 5. Posting taxonomy و مجاز بودن حرکت‌ها

به‌جای نگهداری صرفاً یک enum بزرگ از وضعیت‌ها، هر posting یک movement صریح از bucket مبدأ به مقصد است. کدهای معنایی پیشنهادی:

| Posting code | Movement | شرط |
|---|---|---|
| EARNING_PENDING | SOURCE → PENDING | qualifying proof و earning snapshot معتبر |
| EARNING_RELEASE | PENDING → AVAILABLE | پایان کنترل/hold و eligibility معتبر |
| HOLD_PLACE | AVAILABLE → HELD | dispute/review یا دستور مجاز با scope و evidence |
| HOLD_RELEASE | HELD → AVAILABLE | رفع علت hold با actor/reason/audit |
| WITHDRAWAL_RESERVE | AVAILABLE → RESERVED | پذیرش اتمیک Withdrawal |
| WITHDRAWAL_RELEASE | RESERVED → AVAILABLE | رد/لغو قطعی یا payout ناموفقِ تأییدشده |
| PAYOUT_SETTLED | RESERVED → PAID | acknowledgement معتبر و reconciliation موفق |
| DEDUCTION | AVAILABLE → DEDUCTED | deduction مجاز، مستند و تأییدشده |
| EARNING_VOID | PENDING/AVAILABLE/HELD → VOID | reversal معتبر؛ برای RESERVED/PAID مسیر recovery جداگانه لازم است |
| ADJUSTMENT | فقط movement مجاز و صریح | correction با reason، evidence، approver و reference |

SOURCE و VOID/DEDUCTED نقش source/sink دارند و لزوماً حساب مستقل مالی نیستند. ADJUSTMENT مجوز posting آزاد و دلخواه نیست؛ هر adjustment باید movement، منشأ، دلیل و کنترل bucket را مشخص کند.

### 5.1 Hold جزئی

Hold می‌تواند جزئی باشد. مبلغ مورد اختلاف از AVAILABLE به HELD منتقل می‌شود؛ بخش غیرمورد اختلاف AVAILABLE باقی می‌ماند. hold تکراری برای همان dispute/amount نباید مبلغ را دوباره مسدود کند. هر hold دارای case/reference، amount، currency، reason code، actor، evidence و lifecycle است.

### 5.2 Deduction و جلوگیری از منفی‌شدن

- deduction فقط از AVAILABLE انجام می‌شود؛ نه از PENDING یا HELD و نه از RESERVED/PAID.
- deduction بدون reason code، evidence، authorized actor و audit reference رد می‌شود.
- deduction نباید AVAILABLE را منفی کند.
- اگر مبلغ مجاز برای deduction از AVAILABLE بیشتر باشد، فقط در صورت وجود policy صریح می‌توان بخش مجاز را ثبت کرد؛ ایجاد بدهی/negative balance در V1 به‌صورت پیش‌فرض ممنوع است.
- بازیابی مبلغی که قبلاً PAID شده، تصمیم policy/legal جداگانه می‌خواهد و نباید با deduction پنهان یا balance منفی شبیه‌سازی شود.

### 5.3 Reversal پس از reserve یا payout

اگر earning مورد نظر قبلاً reserve یا paid شده باشد، reversal ساده از bucketهای قابل پرداخت کافی نیست:
- اگر هنوز RESERVED است، payout باید طبق قواعد provider ابتدا متوقف/لغو قطعی شود؛ سپس reservation آزاد یا با posting جبرانی اصلاح شود.
- اگر PAID شده، recovery از پیک یا offset درآمدهای آینده فقط با policy مستقل، اختیار قانونی/قراردادی و approval صریح ممکن است.
- تا تصویب این policy، سیستم باید مورد را به review/exception ببرد و نباید negative balance یا deduction خودکار بسازد.

## 6. Withdrawal reservation — invariant اتمیک

WithdrawalRequest یک درخواست عملیاتی است؛ posting رزرو، اثر مالی آن را ایجاد می‌کند. درخواست صرفاً با status تغییر balance نمی‌دهد.

برای پذیرش درخواست به مبلغ A:
1. account/currency مشخص و فعال باشد؛
2. idempotency key درخواست بررسی شود؛
3. عملیات در یک transaction اتمیک account را serialize/lock کند؛
4. AVAILABLE projection یا مجموع journal تا همان نقطه محاسبه/کنترل شود؛
5. فقط اگر available >= A است، posting یکتای AVAILABLE → RESERVED ثبت شود؛
6. WithdrawalRequest و reference رزرو در همان transaction به هم متصل شوند؛
7. projection در همان transaction به‌روزرسانی شود یا بعداً به شکل قابل بازیابی و با ترتیب قطعی rebuild شود.

دو درخواست هم‌زمان نباید بتوانند یک موجودی را دوبار رزرو کنند. استفاده از row lock یا conditional update/compare-and-set جزئیات Physical Design است؛ اما invariant اتمیک فوق الزام قطعی است.

- مبلغ درخواست مثبت و در currency حساب است.
- درخواست تکراری با همان idempotency identity باید نتیجه قبلی را برگرداند، نه رزرو جدید.
- درخواست جدید با کلید متفاوت فقط از AVAILABLE باقی‌مانده قابل پذیرش است.
- cancel/reject پس از رزرو، با WITHDRAWAL_RELEASE رزرو را آزاد می‌کند؛ حذف درخواست یا entry ممنوع است.
- statusهای درخواست و journal postings باید سازگار باشند؛ هر transition دارای command identity و audit trail است.

## 7. Payout lifecycle و وضعیت UNKNOWN

PayoutAttempt از WithdrawalRequest و reservation متمایز است. هر attempt دارای شناسه داخلی یکتا، idempotency identity، payment rail، external reference در صورت دریافت، مبلغ، currency و timeline است.

| وضعیت مفهومی | اثر بر ledger |
|---|---|
| CREATED / SUBMITTED | مبلغ در RESERVED باقی می‌ماند |
| PROCESSING | مبلغ در RESERVED باقی می‌ماند |
| UNKNOWN / TIMEOUT | مبلغ در RESERVED باقی می‌ماند؛ retry کور ممنوع |
| FAILED_CONFIRMED | فقط پس از اثبات عدم انتقال، WITHDRAWAL_RELEASE |
| CANCELLED_CONFIRMED | فقط پس از تأیید لغو مؤثر و عدم انتقال، release |
| SETTLED_CONFIRMED | پس از acknowledgement/reconciliation معتبر، PAYOUT_SETTLED |
| PARTIALLY_SETTLED | بخش تأییدشده به PAID؛ باقیمانده همچنان RESERVED تا تعیین تکلیف |

Timeout، قطع شبکه، پاسخ ناقص یا HTTP error به‌تنهایی اثبات failure نیست. UNKNOWN نه paid است و نه failed. در این حالت:
- reservation حفظ می‌شود؛
- payout جدید برای همان مبلغ ایجاد نمی‌شود؛
- وضعیت از طریق query/reconciliation با payment rail بررسی می‌شود؛
- هر نتیجه باید به همان attempt و external reference متصل شود.

Partial payout باید amount-level باشد: مبلغ settled و remaining reserved جداگانه نگهداری شوند. فقط بخش باقی‌مانده پس از failure قطعی می‌تواند release شود. یک attempt ناموفق قطعی و attempt بعدی باید شناسه و idempotency مستقل اما linkage به همان Withdrawal داشته باشند.

## 8. Idempotency و ordering

Idempotency باید در سطح business operation تعریف شود، نه صرفاً HTTP request:
- earning: ترکیب هویت qualifying Shipment event، earning type و policy revision؛
- release/hold/deduction/adjustment: command/case identity به‌علاوه operation identity؛
- withdrawal: client/business request identity در scope Courier + currency؛
- payout: payout attempt identity و idempotency key ارسال‌شده به payment rail؛
- settlement/reconciliation: external reference و provider event/statement identity.

برای یک idempotency identity، payload یکسان باید همان نتیجه قبلی را بدهد. payload متفاوت با همان identity باید conflict ایجاد کند و هرگز posting دوم نسازد.

رویدادهای خارج از ترتیب باید با source event identity، occurrence time و processing time قابل تشخیص باشند. timestamp به‌تنهایی کلید یکتایی یا ترتیب قطعی نیست. correction رویداد دیررس باید با posting جدید و reference به posting/operation قبلی انجام شود.

## 9. Journal entry حداقل provenance

هر posting مفهومی باید این داده‌ها را قابل audit کند:
- immutable entry ID و account/courier/currency؛
- posting code و source/destination bucket؛
- positive amount و currency؛
- business operation identity و idempotency key؛
- source type + typed source ID (Shipment, proof, withdrawal, payout, dispute یا adjustment)؛
- causal/original entry reference برای reversal/correction؛
- reason code، evidence reference و actor/system principal؛
- occurred_at و recorded_at؛
- policy/rule revision در صورت ارتباط؛
- transaction/group identity برای postingهای مرتبط؛
- audit metadata و correlation/causation reference.

داده حساس پرداخت نباید بی‌دلیل در journal تکثیر شود؛ token، شماره کامل کارت/حساب یا secret provider در دفتر ذخیره نمی‌شود.

## 10. Projection rebuild و consistency

- projection از journal و ترتیب ثبت معتبر بازسازی می‌شود.
- هر projection باید آخرین journal sequence/version اعمال‌شده را نگه دارد.
- rebuild باید idempotent باشد و با اجرای مجدد همان نتیجه را بدهد.
- در صورت اختلاف projection و journal، journal authoritative است؛ projection quarantine/rebuild می‌شود.
- عملیات رزرو نمی‌تواند بر projection stale یا غیرقابل اعتماد تکیه کند؛ باید version/freshness را کنترل کند یا در transaction از journal/مانده serialize‌شده تصمیم بگیرد.
- هر posting باید journal و projection را به‌صورت transactional یا با الگوی قابل بازیابی ثبت کند؛ وضعیت نیمه‌کاره نباید به برداشت اضافه منجر شود.

## 11. حداقل reconciliation equations

برای هر account و currency، در یک نقطهٔ journal-consistent:

- Pending = Σ inflows to PENDING − Σ outflows from PENDING
- Available = Σ inflows to AVAILABLE − Σ outflows from AVAILABLE
- Held = Σ inflows to HELD − Σ outflows from HELD
- Reserved = Σ inflows to RESERVED − Σ outflows from RESERVED
- Paid = cumulative net inflows to PAID
- Deducted = cumulative net inflows to DEDUCTED
- Void = cumulative net inflows to VOID

موجودی قابل درخواست برداشت فقط Available است. Pending + Held + Reserved + Paid نباید به‌عنوان Available نمایش داده شود. مبلغ payout ناشناخته در Reserved می‌ماند و در Available قابل استفاده نیست.

## 12. Security، authorization و audit

- پیک فقط ledger و درخواست‌های متعلق به Courier ID خودش را می‌بیند؛ typed ID به‌تنهایی مجوز دسترسی نیست.
- عملیات hold، release، deduction، adjustment، payout reconciliation و account freeze نیازمند role/capability مجزا و actor ثبت‌شده‌اند.
- هیچ operator نباید هم‌زمان بدون کنترل مستقل هم مبلغ را تغییر دهد و هم approval همان تغییر را صادر کند؛ تفکیک وظایف و approval matrix باید پیش از Pilot تعیین شود.
- تمام دسترسی‌های حساس و تلاش‌های ناموفق باید audit شوند.
- پشتیبانی نباید با ویرایش balance یا حذف ledger entry مشکل را حل کند.

## 13. V1 acceptance / adversarial proof matrix

پیش از Physical Design Freeze باید حداقل این سناریوها اثبات شوند:

1. earning event replay‌شده، duplicate posting نمی‌سازد.
2. release تکراری از PENDING بیشتر از earning اولیه AVAILABLE نمی‌سازد.
3. hold جزئی فقط مبلغ مورد اختلاف را جابه‌جا می‌کند.
4. hold/release تکراری و out-of-order، مانده را خراب نمی‌کند.
5. deduction بدون evidence/approval رد می‌شود و AVAILABLE منفی نمی‌شود.
6. دو withdrawal هم‌زمان که مجموعشان از AVAILABLE بیشتر است، حداکثر تا موجودی واقعی پذیرفته می‌شوند.
7. retry همان withdrawal idempotent است؛ کلید یکسان با مبلغ متفاوت conflict می‌دهد.
8. reject/cancel فقط reservation همان request را release می‌کند.
9. payout timeout/unknown reservation را حفظ می‌کند و retry کور ندارد.
10. payout acknowledgement تکراری فقط یک بار settle می‌شود.
11. partial payout فقط مبلغ تأییدشده را PAID و باقیمانده را RESERVED نگه می‌دارد.
12. failure بدون تأیید provider موجب release نمی‌شود.
13. reversal earning پس از reserve/paid به مسیر exception/recovery می‌رود و negative balance پنهان نمی‌سازد.
14. projection rebuild از journal همان نتیجه را بازتولید می‌کند.
15. currencyهای مختلف جدا می‌مانند و conversion ضمنی رخ نمی‌دهد.
16. unauthorized courier/operator به حساب یا عملیات دیگران دسترسی ندارد.

این‌ها test requirements هستند؛ هیچ‌کدام هنوز اجرا نشده‌اند.

## 14. تصمیم‌های بسته‌شده در این مرحله

- journal append-only منبع حقیقت است؛ projection مرجع حقیقت نیست.
- حساب به Courier + currency scope دارد.
- posting مبلغ مثبت و bucket movement صریح دارد.
- pending/available/held/reserved/paid/deducted/void از هم جدا هستند.
- withdrawal فقط با reservation اتمیک از AVAILABLE پذیرفته می‌شود.
- payout unknown مبلغ را در RESERVED نگه می‌دارد؛ retry کور ممنوع.
- payout settlement فقط با acknowledgement معتبر/reconciliation انجام می‌شود.
- partial payout در سطح مبلغ مدیریت می‌شود.
- correction با reversal/adjustment جدید است؛ overwrite/delete ممنوع.
- Accounting فروشگاه‌ها/عمده‌فروشان هیچ وابستگی یا participant نیستند.

## 15. تصمیم‌های باز و freeze blockers

1. currency بازار V1، minor unit، precision، rounding و سقف‌های عددی؛
2. روش برداشت و payment rail/provider و قرارداد settlement/reconciliation؛
3. زمان‌بندی برداشت، حداقل/حداکثر، fee و تعداد درخواست مجاز؛
4. approval matrix، تفکیک وظایف و account freeze authority؛
5. policy dispute/hold، مدت بررسی و release authority؛
6. deduction grounds و مبنای قانونی/قراردادی؛
7. recovery پس از payout نهایی و مجاز بودن offset درآمدهای آینده؛
8. partial payout و providerهای واقعاً پشتیبانی‌شده؛
9. retention، privacy و الزامات قانونی/مالی حوزه فعالیت؛
10. transaction isolation/locking و projection persistence در Physical Design؛
11. policyهای earnings/adjustment که به ledger postings منجر می‌شوند.

تا بسته شدن موارد لازم، هیچ schema، ORM، API، Migration، payment integration یا Implementation Authorization صادر نمی‌شود.

## 16. وضعیت

**Courier Ledger Semantic Design: تکمیل مفهومی اولیه.**  
**Contract Freeze: NOT APPROVED. Physical Design Freeze: NOT APPROVED. Implementation Authorization: NOT APPROVED.**  
تست‌ها و PostgreSQL concurrency proof اجرا نشده‌اند. این سند هیچ تغییر اجرایی در Logistics ایجاد نمی‌کند.

## 17. Withdrawal/Payout Lifecycle Linkage — 2026-11-28

چرخه عمر Withdrawal Request، Payout Attempt، partial settlement، reconciliation و authority matrix در [LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md](LOGISTICS_V1_COURIER_WITHDRAWAL_PAYOUT_LIFECYCLE.md) تکمیل شده است. پذیرش درخواست و reservation اتمیک‌اند؛ UNKNOWN رزرو را حفظ می‌کند؛ release/settlement فقط با evidence قطعی انجام می‌شود. این linkage تصمیم‌های bucket/journal این سند را تغییر نمی‌دهد و مجوز implementation نیست.


## 15. Transaction Proof Specification Linkage — Session 02.55

اثبات concurrency، idempotency، amount conservation، reservation، provider dispatch و journal replay در [LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md](LOGISTICS_V1_COURIER_FINANCE_TRANSACTION_PROOF_SPEC.md) تعریف شده است. این سند Ledger همچنان semantic baseline است؛ آزمون‌های PostgreSQL اجرا نشده‌اند و هیچ physical design یا implementation مجاز نشده است.


## 16. Pre-release Hold and Eligibility Reconciliation — Session 02.56

مرجع: [Courier Finance Semantic Crosswalk](LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md).

برای تفکیک hold از bucket movement:
- اگر hold پیش از release ایجاد شود، مبلغ در PENDING باقی می‌ماند و hold control/case همان مبلغ، posting آن به AVAILABLE را مسدود می‌کند؛ هنوز انتقال به HELD رخ نداده است.
- اگر مبلغ قبلاً AVAILABLE شده باشد، HOLD_PLACE آن را به HELD منتقل می‌کند.
- رفع pre-release hold فقط gate را باز می‌کند؛ eligibility باید دوباره ارزیابی شود و سپس EARNING_RELEASE انجام شود.
- hold جزئی است و فقط مبلغ مورد اختلاف را محدود می‌کند.
- hold به‌تنهایی deduction نیست؛ deduction فقط پس از تصمیم قطعی و مجاز، از AVAILABLE و با evidence/approval/audit انجام می‌شود.
