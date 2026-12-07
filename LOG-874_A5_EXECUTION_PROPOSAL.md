# LOG-874 — پیشنهاد اجرایی O1/A5 (فقط برای بررسی مالک؛ اجرا مجاز نیست)

**Baseline:** `main` = `d7a1a4acf35f7a7dbe0fa835bf13e72e38a2d90a`
**منبع:** `stores/review_services.py` blob `0377c683baad74ccb93b12a04d2359879dda1938` (بازبینی شد؛ بدون تغییر)
**وضعیت:** پیشنهاد؛ هیچ SQL، Django command، تست یا workflow اجرا نشده و هیچ فایلی در مخزن تغییر نکرده است.

## ۰. تصمیم‌های لازم از مالک (پیش از هر اجرا)

1. **محل اجرا.** محیط Cloud فقط PostgreSQL 16 دارد و نصب بسته ممنوع است؛ پس PostgreSQL 18.6 / PostGIS 3.6.4 مطابق E1 فقط در GitHub Actions (service container `postgis/postgis:18-3.6`) در دسترس است. یعنی لازم است یک workflow دستی جدید اضافه شود. به‌خاطر محدودیت GitHub (E1: HTTP 404)، workflow باید قبل از dispatch روی `main` باشد. سه مجوز جداگانه لازم است: (الف) پیاده‌سازی فایل‌های harness روی branch و PR؛ (ب) ادغام PR؛ (ج) یک dispatch دقیقاً یک‌باره. می‌توانید هر سه را در یک پیام صریح بدهید.
2. **شواهد تکمیلی `pgrowlocks` (اختیاری، پیش‌فرض: خاموش).** قفل ردیف در `pg_locks` دیده نمی‌شود؛ فقط خودِ شکست NOWAIT قفل‌دار بودن را نشان می‌دهد. `CREATE EXTENSION pgrowlocks` در DB یک‌بارمصرف، شاهد مستقیم دوم می‌دهد، ولی یک شیء غیرپروژه‌ای به DB اضافه می‌کند.
3. **تناقض ظاهری پروتکل:** §2 می‌گوید SQL/EXPLAIN را دوباره تولید نکن، اما §7 بند ۴ آن را جزو bundle می‌خواهد. پیشنهاد: یک EXPLAIN برای هر fixture، با برچسب «plan evidence only».
4. **شکست یا INCONCLUSIVE:** پیش‌فرض این است که هیچ rerun خودکار نشود و منتظر تصمیم مالک بمانیم.

## ۱. فایل‌های جدید (فقط افزودنی؛ مدل/ORM/Migration/Schema/E0/E1 دست‌نخورده)

- `.github/workflows/wp02-o1-a5-lock-footprint.yml` — فقط `workflow_dispatch`، timeout کل ۱۰ دقیقه
- `.github/scripts/wp02_o1_a5_run.sh` — چرخهٔ DB، assertها، accept، checksum
- `.github/scripts/wp02_o1_a5_migrate.py` — کپی مستقل از migrate E1 با ثابت‌های A5 (همان Manifest و SHA-256 pinشده)
- `.github/scripts/wp02_o1_a5_harness.py` — fixture، دو session، polling، probe، snapshot، cleanup

Artifact: `wp02-o1-a5-lock-footprint-observation`، پوشه `o1-a5-output/`.

## ۲. محیط، DB و چرخهٔ حیات

- Service container: `postgis/postgis:18-3.6`، `POSTGRES_DB=postgres`، فقط `127.0.0.1`، بدون Secret و بدون DB مشترک.
- **ساخت (یک‌بار):** `CREATE DATABASE test_pinmarket_wp02_o1_a5_template;`، سپس اعمال دقیقاً ۴۷ Migration با Manifest (SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`) روی همین template، با همان guardهای E1 (پایهٔ grep drift، DAG، plan = manifest، history = manifest).
- **برای هر Schedule یک DB تازه:**
  `CREATE DATABASE test_pinmarket_wp02_o1_a5_sched_a TEMPLATE test_pinmarket_wp02_o1_a5_template;` (و `_sched_b`). template در آن لحظه هیچ اتصالی ندارد. DB تازه یعنی Fixture بازنشانی‌شده و migration دوباره اعمال نمی‌شود.
- **حذف بعد از هر Schedule:** `DROP DATABASE IF EXISTS test_pinmarket_wp02_o1_a5_sched_a WITH (FORCE);` سپس تأیید نبودن ردیف در `pg_database`. در پایان template هم حذف می‌شود. container job-local است و در پایان job نابود می‌شود.
- همهٔ دستورات `CREATE/DROP DATABASE` با `psql` از شل و **پیش از/پس از** harness (ترتیبی، نه هم‌زمان) اجرا می‌شوند؛ پس در زمان مشاهده هیچ اتصال زیرساختی دیگری وجود ندارد.
- هر Schedule در یک **process پایتون جدا** اجرا می‌شود (`DB_NAME` متفاوت، `timeout 90`).

## ۳. Assertهای هویت (قبل از هر Schedule؛ fail-closed)

- `current_database()` = نام Schedule، `PGHOST=127.0.0.1`.
- `server_version` شروع با `18.6`، PostGIS extversion `3.6.4`، Django `6.1.3`.
- `django_migrations` = دقیقاً ۴۷ ردیف و برابر Manifest؛ SHA-256 Manifest = مقدار pin.
- `pg_stat_activity`: در DB هیچ client backend دیگری نیست (قبل از باز شدن H/R).
- **انطباق SQL:** SQL واقعی که R می‌فرستد (قالب `%s`، با newline پایانی) باید SHA-256 برابر `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b` داشته باشد، یعنی همان `o1-generated-sql.sql` اجرای E1 (run `47700284161`). اختلاف = INCONCLUSIVE.

## ۴. Fixture (کوچک‌ترین مجموعهٔ معتبر؛ داده‌های مصنوعی)

از ORM در یک تراکنش commit‌شده، قبل از باز شدن H/R، سپس بسته‌شدن همهٔ اتصال‌ها:

- User A (مالک Vendor)، User N (ثبت‌کننده؛ `create_user` با mobile مصنوعی)
- `Vendor(user=A)`، `Store S` (فیلدهای حداقلی مثل E1)، `StoreMembership(store=S, user=N, role=MANAGER, is_active=True)`
- `StoreEditRequest R(store=S, submitted_by=N, status=PENDING, changes={})` بدون `pending_logo`
- سپس `ANALYZE` روی چهار جدول (فقط آمار؛ مثل E1)، برای شکل Plan قابل‌مقایسه.
- PKهای S، N، R، A در `*-fixture.json` ثبت می‌شود. هیچ signal ای روی این مدل‌ها در `stores`/`accounts` نیست (grep قبلی)، پس نویسندهٔ پس‌زمینه‌ای وجود ندارد.

## ۵. دو اتصال مستقل

- **H (holder/prober):** اتصال `psycopg` مستقیم، `autocommit=False`، `application_name='a5-H'`.
- **R (review):** thread جدا با اتصال Django مخصوص همان thread، `application_name='a5-R'`. دقیقاً همان queryset منبع اجرا می‌شود:
  `StoreEditRequest.objects.select_for_update().select_related("store","submitted_by").get(pk=R)` داخل `transaction.atomic()`. اجرای واقعی با `connection.execute_wrapper` ثبت می‌شود (فقط ثبت، بدون تغییر query).
- هیچ اتصالی بین thread‌ها مشترک نیست. R بعد از برگشتن query روی یک `Event` منتظر می‌ماند و سپس با `transaction.set_rollback(True)` خارج می‌شود؛ **commit هرگز انجام نمی‌شود** و هیچ نوشتنی وجود ندارد.
- فقط دو session در طول مشاهده: H و R. (اتصال fixture پیش از آن بسته شده.)

### Schedule A (آیا R هنگام انتظار برای S، قفل N را دارد؟)
1. H: `SELECT id FROM stores_store WHERE id=%s FOR UPDATE` (تراکنش باز می‌ماند).
2. R thread شروع می‌شود؛ pid آن با `SELECT pg_backend_pid()` (بدون قفل) ثبت می‌شود، سپس query اصلی.
3. H هر ۱۰۰ms، حداکثر ۱۰ ثانیه، `pg_blocking_pids(R_pid)` را می‌پرسد تا دقیقاً `[H_pid]` شود. در `pg_locks` باید ردیف `transactionid` ناgranted برای xid مربوط به H و `tuple` granted برای R روی رابطهٔ `stores_store` دیده شود (اثبات اینکه R روی S منتظر است نه جای دیگر). اگر R پیش از تأیید تمام شد، یا مهلت گذشت: INCONCLUSIVE.
4. snapshot از `pg_stat_activity` و `pg_locks`؛ سپس **probe در savepoint:**
   `SAVEPOINT a5_probe;` → `SELECT id FROM accounts_user WHERE id=%s FOR UPDATE NOWAIT;`
   - SQLSTATE `55P03` → `ROLLBACK TO SAVEPOINT a5_probe;` و تأیید اینکه تراکنش H سالم است (`transaction_status = INTRANS` و `SELECT 1` موفق)، نتیجه **OBSERVED**.
   - موفقیت → `RELEASE SAVEPOINT a5_probe;`، نتیجه **NOT_OBSERVED**.
   - هر خطای دیگر (از جمله `40P01`, `57014`) → INCONCLUSIVE.
5. بازبینی آلودگی: هیچ backend سومی در DB نباشد؛ فقط H و R (client backend) باقی باشند.
6. cleanup (بخش ۷).

### Schedule B (متقابل)
همان ساختار روی DB تازهٔ B، با نقش‌ها عوض‌شده: H روی `accounts_user` ردیف N با `FOR UPDATE`؛ تأیید blocker روی رابطهٔ `accounts_user`؛ probe با `SELECT id FROM stores_store WHERE id=%s FOR UPDATE NOWAIT`.

**چرا NOWAIT امن است:** H هرگز منتظر R نمی‌ماند؛ پس هیچ یال wait-for از H به R وجود ندارد و چرخه/deadlock ممکن نیست. این آزمون deadlock بازتولید نمی‌کند و هیچ ادعای deadlock مطرح نخواهد شد.

**Timeoutها:** مهلت تأیید wait ۱۰s؛ `statement_timeout` روی H ‏۵s و روی R ‏۴۰s؛ `lock_timeout` روی R ‏۴۰s؛ `idle_in_transaction_session_timeout=60s` روی هر دو (پشتوانهٔ سمت سرور)؛ `timeout 90` روی هر process؛ timeout کل job ‏۱۰ دقیقه. `deadlock_timeout` پیش‌فرض (۱s)، ثبت می‌شود و `log_lock_waits=on` (job-local) برای تطبیق لاگ.

## ۶. طبقه‌بندی ماشینی و پیش‌ثبت انتظار

هر Schedule: `OBSERVED` / `NOT_OBSERVED` / `INCONCLUSIVE` فقط با قاعدهٔ بخش ۵ و فهرست شروط اعتبار (blocker دقیقاً H و روی رابطهٔ درست، بدون سومین backend، SQL با hash E1، همهٔ Assertها، cleanup موفق). نتیجه‌ها هرگز میانگین یا انتخاب نمی‌شوند.

**انتظار (استنتاج منبع‌محور از رفتار executor، نه شاهد):** به‌نظر می‌رسد LockRows علامت‌های ردیف را به ترتیب رابطه‌ها در FROM (request، store، user) بگیرد؛ در این صورت A = NOT_OBSERVED و B = OBSERVED. harness این را فرض نمی‌کند و صرفاً مکانیکی طبقه‌بندی می‌کند.

## ۷. Cleanup و جلوگیری از باقی‌ماندن Lock

۱) `finally`: ابتدا ROLLBACK روی H، که قفل را آزاد می‌کند؛ R بعد از اتمام query به Event می‌رسد و rollback می‌شود. ۲) اگر R تا ۱۰s خارج نشد: `SELECT pg_terminate_backend(R_pid)` از H. ۳) تأیید صفر بودن backendها در DB. ۴) `DROP DATABASE … WITH (FORCE)` از شل و تأیید حذف. ۵) پشتوانه‌ها: timeoutهای سمت سرور، `timeout 90` و نابودی container در پایان job. نتیجهٔ هر مرحله در `*-cleanup.json` ثبت می‌شود.

## ۸. Artifactها (نام‌گذاری ساده؛ `SHA256SUMS` برای همه)

عمومی: `run-context.txt` (commit، run id/attempt، image، نسخه‌ها، migration count، manifest SHA-256)، `pinned-manifest.json`، `migrate.log`، `postgres-service.log` (برای اطمینان از نبودن `deadlock detected`)، `a5-summary.json`، `SHA256SUMS`.
برای هر Schedule با پیشوند `sched-a-` / `sched-b-`: `fixture.json`، `orm-sql.json` (SQL واقعی، نوع پارامترها، مقدار redact)، `explain.txt` (برچسب plan-only)، `timeline.jsonl`، `pg-stat-activity.json`، `pg-locks.json`، `blocking.json`، `probe.json` (statement/نتیجه/SQLSTATE)، `result.json`، `cleanup.json`.

## ۹. زمان و منابع

E1 تمام job را در ۷۴ ثانیه انجام داد (نصب GDAL/pip بخش عمدهٔ آن). برآورد A5: ۲٫۵ تا ۳٫۵ دقیقه (provisioning مثل E1 + ساخت دو DB از template حدود ۱–۲s هرکدام + هر Schedule حدود ۳–۵s و حداکثر ۲۵s)؛ سقف سخت ۱۰ دقیقه. منابع: یک runner، یک container، حداکثر ۲ اتصال هم‌زمان در مشاهده، artifact زیر ~۱۰۰KB.

## ۱۰. تأیید مرزها

هیچ اتصال سوم، writer پس‌زمینه، DB مشترک یا production وجود ندارد. query تغییر نمی‌کند (`of=("self",)` اضافه نمی‌شود)؛ A4/S.2/S.3/Full Suite و EXPLAIN ANALYZE اجرا نمی‌شود؛ نتیجه فقط برای همین commit، query، fixture و plan معتبر است.

## ۱۱. نیازمند مجوز صریح مالک

(الف) پیاده‌سازی روی branch + PR، (ب) ادغام PR، (ج) یک dispatch یک‌باره، و پاسخ به تصمیم‌های بخش ۰. O1/A5 تا آن‌زمان OPEN است؛ Physical Design Freeze = NO؛ Implementation Authorization = NO-GO بیرون از برش‌های تأییدشده.