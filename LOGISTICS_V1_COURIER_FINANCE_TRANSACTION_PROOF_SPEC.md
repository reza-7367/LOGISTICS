# مشخصات اثبات تراکنشی و سناریوهای خصمانه Courier Finance V1

**Session:** 02.55  
**تاریخ:** 2026-11-28  
**وضعیت:** Test/Proof Specification — طراحی؛ اجرا نشده  
**دامنه:** Courier Ledger، Withdrawal، Payout و Reconciliation در Logistics  
**خارج از دامنه:** Accounting فروشگاه‌ها/عمده‌فروشان، نرخ‌گذاری، انتخاب provider و implementation

## 1. هدف و invariants

این سند سناریوهای رقابتی و شکست را به پیش‌شرط، interleaving، نتیجه مورد انتظار، اثر journal و معیار قبولی تبدیل می‌کند. باید اثبات شود:

- هیچ balance منفی یا overspend از AVAILABLE رخ ندهد.
- یک business operation بیش از یک اثر مالی ایجاد نکند.
- payout نامشخص دوباره ارسال یا settle نشود.
- مبلغ واحد هم‌زمان AVAILABLE، RESERVED و PAID محسوب نشود.
- journal append-only و تمام اصلاحات قابل ردیابی بمانند.
- projection stale یا rebuild در حال اجرا، تصمیم مالی را آلوده نکند.
- عملیات خارج از authority رد و audit شوند.

این سند اثبات نمی‌کند که implementation موجود این خواص را دارد؛ معیار اثبات آینده را تعیین می‌کند.

## 2. مدل مرجع برای آزمون

### 2.1 واژه‌ها

- Account: حساب عملیاتی Courier در یک currency.
- Journal: منبع تغییرناپذیر movements.
- Projection: read model مشتق‌شده از journal؛ منبع تصمیم رزرو نیست مگر consistency آن در همان transaction اثبات شده باشد.
- Withdrawal: درخواست برداشت.
- Reservation: انتقال مبلغ از AVAILABLE به RESERVED.
- PayoutAttempt: تلاش مشخص برای انتقال وجه.
- Provider evidence: پاسخ، query، webhook یا statement قابل اعتبارسنجی از rail.
- Operation identity: هویت یکتای business command.
- Provider idempotency key: کلید ثابت همان عملیات بیرونی، در صورت پشتیبانی rail.

### 2.2 معادلات کنترل

برای هر Account + currency و در یک نقطهٔ سازگار:

- AVAILABLE >= 0
- RESERVED >= 0
- PAID >= 0
- HELD >= 0
- PENDING >= 0

برای هر Withdrawal با مبلغ reserve اولیه R:

- R = amount_paid + amount_released + amount_reserved_remaining
- 0 <= amount_paid <= R
- 0 <= amount_released <= R
- 0 <= amount_reserved_remaining <= R
- amount_paid + amount_released + amount_reserved_remaining = R

این معادله فقط برای principal همان Withdrawal است؛ fee یا adjustment باید movement مستقل با provenance خودش داشته باشد. اگر policy آینده هزینه را از مبلغ برداشت کم کند، gross request، fee و net payout باید پیش از implementation تفکیک شوند.

در سطح Account، مجموع reservationهای باز نباید از AVAILABLE قابل مصرف بیشتر شود. projection باید از replay کامل journal با ترتیب قطعی به دست آید. currencyهای مختلف هرگز با هم جمع نمی‌شوند.

### 2.3 مرز عملیات محلی و بیرونی

**مرز DB محلی:**
1. validate account، policy، authorization و idempotency؛
2. serialize عملیات مالی همان account؛
3. reserve journal movement؛
4. ثبت Withdrawal/Attempt و durable dispatch intent در همان مرز اتمیک؛
5. commit.

**مرز بیرونی:**
1. worker durable intent را claim می‌کند؛
2. با stable provider idempotency key ارسال می‌کند، اگر rail آن را پشتیبانی کند؛
3. response را به‌عنوان evidence ثبت می‌کند؛
4. settlement/release فقط در transaction محلی جدا و پس از validation evidence انجام می‌شود.

هیچ network call در حالی که transaction مالی PostgreSQL باز و lockها نگه داشته شده‌اند انجام نمی‌شود.

اگر provider idempotency نداشته باشد یا semantics آن نامعلوم باشد، timeout بعد از احتمال submit به معنی عدم امکان retry خودکار امن است؛ باید status query/statement reconciliation یا بررسی دستی معتبر انجام شود.

## 3. قواعد عمومی اجرای آزمون

1. هر سناریو با PostgreSQL هدف اجرا شود؛ SQLite جایگزین اثبات concurrency نیست.
2. هر worker در connection و transaction مستقل اجرا شود.
3. barrierهای آزمون interleaving را کنترل کنند؛ sleep تصادفی معیار اثبات نیست.
4. هم نتیجه نهایی و هم journal entries، operation identities، reservation lineage و provider attempts بررسی شوند.
5. شکست باید rollback، retry، worker restart و replay event مرتبط را نیز پوشش دهد.
6. idempotency هم با payload یکسان و هم متناقض با key یکسان آزموده شود.
7. مقادیر مالی با decimal/integer minor units مطابق precision نهایی policy سنجیده شوند؛ precision هنوز OPEN است.
8. invariantها از journal replay شده بررسی شوند؛ خواندن balance cache به‌تنهایی کافی نیست.

## 4. سناریوهای الزامی

### CF-01 — دو Withdrawal با مجموع بیشتر از AVAILABLE
**پیش‌شرط:** AVAILABLE=100؛ دو درخواست مستقل 70 و 60.  
**Interleaving:** دو transaction مستقل هم‌زمان validation و reserve را اجرا می‌کنند.  
**انتظار:** دقیقاً یکی موفق؛ دیگری insufficient funds/conflict؛ مجموع reserve حداکثر 100؛ بدون negative balance یا duplicate posting.  
**قبولی:** replay journal، AVAILABLE >= 0 و reserved <= 100 را نشان دهد.

### CF-02 — درخواست یکسان با idempotency key یکسان
دو ارسال هم‌زمان با account/amount/currency/key یکسان فقط یک Withdrawal، یک reservation و یک dispatch intent بسازند. پاسخ دوم باید همان operation reference را بازگرداند.

### CF-03 — key یکسان با payload متفاوت
همان key با مبلغ یا currency متفاوت باید conflict/security event باشد؛ payload دوم نباید عملیات اول را overwrite کند و posting جدید ایجاد نشود.

### CF-04 — Cancel در برابر Payout initiation
در دو transaction هم‌زمان، لغو/release و شروع payout برای همان Withdrawal رقابت کنند. فقط یکی از transitionهای ناسازگار برنده شود. اگر release commit شد، payout intent قابل ارسال نباشد. اگر payout initiation commit شد، reserve تا تعیین تکلیف rail آزاد نشود. حالت «مبلغ آزادشده ولی payout ارسال‌شده» ممنوع است.

### CF-05 — Crash پس از commit رزرو و پیش از ارسال
reservation و durable dispatch intent commit شده‌اند؛ worker قبل از ارسال crash می‌کند. پس از restart intent بازیابی شود؛ reservation دوم ساخته نشود؛ attempt identity و provider idempotency key پایدار بمانند.

### CF-06 — Provider انتقال را انجام می‌دهد ولی پاسخ گم می‌شود
Withdrawal/Attempt به UNKNOWN برود؛ مبلغ RESERVED بماند؛ retry انتقال با operation جدید ممنوع باشد؛ query/webhook/statement معتبر attempt قبلی را resolve کند؛ دقیقاً یک settlement posting ایجاد شود. اگر provider idempotency ندارد، retry خودکار باید متوقف بماند.

### CF-07 — Worker crash پس از submit و پیش از ثبت response
Recovery همان attempt را بررسی کند؛ attempt جدید تا تعیین تکلیف قبلی ارسال نشود. در provider غیر-idempotent، reconciliation مقدم بر resend است.

### CF-08 — Webhook settlement قبل از پاسخ synchronous
هر دو evidence به همان attempt متصل شوند؛ فقط یک settlement برای settlement identity ایجاد شود؛ ترتیب دریافت پیام‌ها نتیجه مالی را تغییر ندهد.

### CF-09 — Webhook تکراری و replay
event identity تکراری اثر مالی دوم نسازد؛ signature و provider identity بررسی شود؛ payload متفاوت با event identity یکسان quarantine شود؛ replay بعد از restart نیز idempotent بماند.

### CF-10 — Provider event خارج از ترتیب
PROCESSING پس از SETTLED یا FAILED پس از settlement نباید state را به عقب برگرداند یا posting دوم/release بسازد؛ تناقض به reconciliation exception برود.

### CF-11 — Partial settlement چندمرحله‌ای
برای reserve=100 و settlementهای معتبر 40 و 60: پس از اول PAID=40 و RESERVED=60؛ پس از دوم PAID=100 و RESERVED=0. replay اول بی‌اثر؛ settlement مجموع 101 یا currency متفاوت رد/quarantine شود.

### CF-12 — Release و settlement هم‌زمان
یک مبلغ واحد نمی‌تواند هم release و هم settle شود. نتیجه باید به serialization و evidence معتبر وابسته باشد. paid + released از reserve اولیه تجاوز نکند.

### CF-13 — Freeze account در برابر Withdrawal
freeze و reserve هم‌زمان اجرا شوند. اگر freeze زودتر serialize شد، reserve رد شود. اگر reserve قبلاً commit شده، freeze بعدی طبق policy مشخص payout را متوقف یا review کند؛ posting گذشته حذف نشود. معنای freeze برای payout درحال ارسال پیش از physical freeze نهایی شود.

### CF-14 — Hold در برابر release و withdrawal
hold فقط scope و مبلغ مشخص را محدود کند. hold هم‌زمان با release/withdrawal نباید همان مبلغ را دوباره قابل مصرف کند. case، reason، authority و idempotency لازم است؛ dispute جزئی نباید بدون policy کل حساب را ببندد.

### CF-15 — Projection stale یا rebuild هم‌زمان با reserve
تصمیم reserve فقط از state سازگار و authoritative استفاده کند. projection قدیمی overspend نسازد؛ rebuild posting را حذف/تکرار نکند؛ پس از replay کامل projection با journal برابر باشد.

### CF-16 — Unauthorized manual posting
actor فاقد capability برای reserve/release/settlement/deduction/hold رد شود؛ هیچ journal row مالی نسازد؛ security audit با actor، operation و target ثبت شود. Support فقط مشاهده/case دارد.

### CF-17 — Maker/Checker self-approval
ایجادکننده adjustment حساس نتواند همان مورد را با همان authority تأیید کند، مگر استثنای policy صریح باشد. approval به amount/currency/reason/evidence دقیق متصل باشد؛ تغییر payload approval را باطل کند.

### CF-18 — Currency mismatch و cross-account reference
event با currency/account/courier متفاوت رد یا quarantine شود. reference متعلق به Courier دیگر در حساب هدف اثر نگذارد. conversion ضمنی ممنوع بماند.

### CF-19 — Duplicate external reference با مبلغ/ارز متفاوت
تناقض provider identity/reference کشف و quarantine شود؛ settlement خودکار نشود؛ evidence اصلی overwrite نشود.

### CF-20 — Correction پس از PAID
paid entry حذف یا ویرایش نشود. correction با reference به original و reason/evidence ثبت شود. recovery/debt/offset خودکار تا تصویب policy جداگانه فعال نشود.

## 5. Property-based و replay checks

علاوه بر سناریوهای ثابت، generator sequenceهایی از submit withdrawal، retry، reserve، cancel، payout initiation، crash/restart، timeout، provider success/failure، duplicate/out-of-order webhook، partial settlement، hold/release، freeze/unfreeze، projection rebuild و unauthorized mutation بسازد.

پس از هر sequence، invariantهای بخش 2 روی journal replay شده بررسی شوند. Seed، sequence commandها و snapshot شکست برای بازتولید ذخیره شوند. این آزمون‌ها مکمل CF-01 تا CF-20 هستند، نه جایگزین آن‌ها.

## 6. Observability و شواهد آزمون

هر آزمون باید با correlation/operation identity به account/currency، Withdrawal، reservation lineage، PayoutAttempt، provider/external reference، idempotency identity، journal entries، actor/capability، approval evidence، transaction outcome، retry count و reconciliation evidence برسد.

اطلاعات حساس provider یا داده شخصی در log خام افشا نشود. audit باید حداقل لازم، دسترسی کنترل‌شده و retention policy مصوب داشته باشد.

## 7. تصمیم‌های Physical Design که هنوز بازند

- row-level lock، conditional update، account sequence یا ترکیب کنترل‌شده؛
- isolation level و retry روی serialization/deadlock failure؛
- unique identities برای journal operation، withdrawal، attempt و provider event؛
- transactional outbox یا الگوی durable dispatch هم‌ارز؛
- projection sync/async و rebuild بدون race؛
- locking order ثابت برای account، withdrawal، reservation و attempt؛
- handling برای deadlock، connection loss و commit outcome unknown.

انتخاب روش باید با proof روی PostgreSQL هدف و چند connection مستقل پشتیبانی شود؛ نام یک تکنیک به‌تنهایی اثبات نیست.

## 8. ترتیب اثبات آینده

1. unit/property tests برای pure invariants و amount conservation؛
2. PostgreSQL integration tests برای journal، unique identity و transaction boundaries؛
3. multi-connection concurrency tests برای CF-01، CF-04، CF-12 تا CF-15؛
4. worker crash/restart و durable dispatch tests برای CF-05 تا CF-10؛
5. authorization/audit tests برای CF-16 تا CF-18؛
6. replay/rebuild tests؛
7. fault injection و provider simulator؛
8. در صورت انتخاب provider واقعی، sandbox contract و reconciliation tests.

## 9. Exit criteria

Proof Stage فقط وقتی قابل قبول است که:
- تمام CF-01 تا CF-20 آزمون deterministic داشته باشند؛
- concurrency روی PostgreSQL واقعی و چند connection اجرا شود؛
- invariantها پس از journal replay برقرار باشند؛
- no duplicate reserve/settlement و no overspend اثبات شود؛
- UNKNOWN و provider بدون idempotency رفتار fail-safe داشته باشند؛
- crash/restart و duplicate/out-of-order evidence پوشش داده شوند؛
- unauthorized mutation و maker/checker violations رد شوند؛
- projection rebuild با journal سازگار باشد؛
- mock تنها به‌عنوان اثبات DB concurrency معرفی نشود.

## 10. وضعیت و مجوز

- Test/Proof Specification: DRAFT COMPLETE
- Tests implemented: NOT STARTED
- PostgreSQL concurrency proof: NOT RUN
- Provider sandbox proof: NOT RUN
- Contract Freeze: NOT APPROVED
- Physical Design Freeze: NOT APPROVED
- Implementation Authorization: NOT APPROVED

هیچ schema، ORM، API، Migration، payment provider یا integration با Accounting فروشگاه‌ها در این مرحله ایجاد یا مجاز نشده است.
