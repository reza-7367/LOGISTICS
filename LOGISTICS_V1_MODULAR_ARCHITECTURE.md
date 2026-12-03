# معماری پایه ماژولار Logistics V1

- تاریخ: 2026-11-28
- وضعیت: **Baseline معماری پیشنهادی برای V1؛ مبنای طراحی تفصیلی بعدی**
- دامنه: تحویل سفارش مشتری PinMarket از یک یا چند فروشگاه به یک دریافت‌کننده و مقصد مشخص
- اصل حاکم: سادگی عملیاتی، مرزبندی روشن مالکیت داده و قابلیت بهره‌برداری واقعی

> این سند نقطه شروع معماری جدید V1 است. اسناد و طراحی‌های قدیمی حذف یا بازنویسی نمی‌شوند، اما صرفاً سابقه و منبع اکتشافی‌اند و هیچ مدل، قرارداد، موتور یا پیچیدگی قدیمی بدون اثبات نیاز V1 الزام‌آور نیست. پنج سند اصلی ریشه مخزن تا زمان تصویب برنامه انتقال کنترل‌شده، اسناد legacy محسوب می‌شوند و نباید با این baseline در تعارض به‌صورت خودکار ادغام شوند.

## 1. تصمیم معماری

V1 به‌صورت **Modular Monolith در یک Django app با نام `logistics`** ساخته می‌شود. ماژول‌ها مرز کد و مسئولیت مستقل دارند، اما برای هر قابلیت Django app جداگانه ایجاد نمی‌شود.

- یک استقرار و یک پایگاه داده عملیاتی برای Logistics.
- تراکنش‌های محلی Django برای invariants داخل Logistics.
- ارتباط با اپ‌های دیگر از طریق قراردادهای service/API و پیام/رویدادهای نسخه‌دار؛ نه import کردن مدل‌های ORM آن‌ها و نه FK یا Migration dependency بین اپ‌ها.
- فراخوانی‌های هم‌زمان فقط برای داده/تصمیمی که پاسخ فوری لازم دارد؛ تغییرات lifecycle بین‌دامنه‌ای با پیام/رویداد قابل تکرار و idempotent.
- ثبت رویدادهای عملیاتی و audit trail هدفمند؛ **نه Event Sourcing**.
- استفاده از transaction و قیدهای دیتابیس برای جلوگیری از تخصیص دوگانه؛ نه اتکا به قفل در سطح UI.
- توسعه تدریجی: ابتدا قراردادها و lifecycle ضروری، سپس قابلیت‌های تکمیلی V1.

## 2. نقشه ماژول‌ها

| ماژول داخلی | مسئولیت اصلی | مالک داده‌های اصلی |
|---|---|---|
| `shipments` | ساخت مرسوله از بخش قابل ارسال سفارش، snapshot عملیاتی، وضعیت مرسوله و ارتباط آن با فروشگاه | Shipment |
| `dispatch` | ساخت Mission، پیشنهاد به پیک‌ها، پذیرش اتمیک، تخصیص/تغییر پیک و تجمیع Batch | Mission، Offer، Assignment |
| `couriers` | پروفایل عملیاتی پیک، مدارک و صلاحیت، وضعیت دسترسی، وسایل نقلیه و ظرفیت | Courier، CourierDocument، Vehicle |
| `tracking` | مراحل حرکت، GPS مرتبط با مأموریت، رسیدن، تحویل فیزیکی سه‌مرحله‌ای و اثبات تحویل مشتری | TrackingSample، PickupHandoff، DeliveryProof |
| `exceptions` | تحویل ناموفق، retry، لغو عملیاتی، حادثه، درخواست تغییر و گردش مرجوعی/تعویض | DeliveryAttempt، ExceptionCase، Return/Exchange Mission |
| `earnings` | استحقاق درآمد پیک، سهم‌ها و کسورات عملیاتی، کیف پول داخلی و درخواست برداشت | EarningEntry، CourierWallet، WithdrawalRequest |

این‌ها مرزهای مفهومی و packageهای داخلی‌اند؛ نام دقیق فایل‌ها و تقسیم‌بندی مدل‌ها در طراحی فیزیکی تثبیت می‌شود. هر ماژول فقط از public service/interface ماژول دیگر استفاده می‌کند. مدل خصوصی ماژول دیگر مستقیماً دستکاری نمی‌شود.

### 2.1 مواردی که ماژول مستقل در V1 نیستند

- Pricing engine عمومی: هزینه‌گذاری نهایی در زیرسیستم/مالک Pricing بیرون از Logistics است؛ Logistics فقط داده‌های عملیاتی و اجزای محاسبه مورد توافق را ارائه می‌کند.
- Support: سامانه پشتیبانی عمومی PinMarket مالک تیکت است؛ Logistics فقط شناسه‌ها و context مأموریت/مرسوله را فراهم می‌کند.
- Notifications: ارسال کانال‌ها و تنظیمات کاربر متعلق به PinMarket است؛ Logistics رویداد معتبر تولید می‌کند.
- Insurance: اطلاعات پوشش و رخداد خسارت در حد نیاز دامنه ثبت/ارجاع می‌شود؛ خرید و مدیریت عمومی بیمه در V1 موتور مستقل نمی‌خواهد.
- Geo/Routing: قابلیت مشترک موقعیت و مسیر در صورت وجود از قرارداد مشترک مصرف می‌شود؛ منطق مختص Logistics فقط در حد نیاز تخصیص، ETA و رهگیری باقی می‌ماند.
- Settings: فقط تنظیمات محدود و صریح عملیاتی لازم است؛ policy engine یا workflow engine عمومی ساخته نمی‌شود.

## 3. مالکیت داده و مرز بین اپ‌ها

| مفهوم | مالک قطعی / وضعیت source baseline | نقش Logistics |
|---|---|---|
| Order و وضعیت تجاری سفارش | Orders | مصرف typed ID و snapshot/رویدادهای مجاز؛ بدون تغییر مستقیم Order |
| VendorOrder / بخش فروشگاهی سفارش | Orders | مرجع ساخت Shipment برای بخش واجد شرایط |
| آماده‌سازی و snapshot زمان آماده‌سازی | Orders مالک snapshot سفارش؛ Stores مالک پیش‌فرض/عملیات آماده‌سازی | مصرف snapshot و وضعیت آمادگی معتبر |
| ساعات کاری و تعطیلی فروشگاه | Stores | دریافت زمان مؤثر مجاز مراجعه/آماده‌سازی |
| Shipment | Logistics | مالک lifecycle مرسوله |
| Mission، Offer و Assignment | Logistics | مالک dispatch و تعهد اجرایی پیک |
| Courier، Vehicle و صلاحیت عملیاتی | Logistics؛ هویت پایه در Accounts | مالک پروفایل عملیاتی و eligibility؛ Accounts فقط هویت پایه |
| Custody، handoff و Delivery Proof | Logistics؛ Store assertion برای handoff فروشگاه | مالک زنجیره فیزیکی و شواهد تحویل |
| موجودی و stock فعلی | **Stores/Product در source baseline**؛ Inventory app مستقل در baseline وجود ندارد | فقط مصرف قرارداد/نتیجه مالک موجودی؛ هرگز تغییر مستقیم stock |
| بازرسی و قابلیت فروش کالای برگشتی | Stores/Product در baseline فعلی؛ مالک آینده فقط با تصمیم جداگانه | ثبت رسید فیزیکی برگشت؛ بدون تصمیم درباره سلامت یا restock |
| هویت حساب و تأیید شماره/OTP | Accounts/Identity؛ OTP عملیاتی در source baseline مشاهده نشده | مصرف نتیجه معتبر هویت/تأیید؛ Courier eligibility داخلی Logistics |
| ارسال اعلان | Notification service مشترک، اگر مالک/سرویس شناسایی شود؛ در source baseline یافت نشد | تولید رویداد معنایی و dedupe identity؛ بدون sender موازی |
| تیکت پشتیبانی | Support service، اگر مالک/سرویس شناسایی شود؛ در source baseline یافت نشد | ارائه typed context و ارجاع؛ بدون ticket database موازی |
| Courier Finance | **زیرسیستم داخلی Logistics** | مالک earning، ledger، withdrawal، payout record و reconciliation عملیاتی |
| انتقال وجه | Payment rail/adapter منتخب در آینده؛ provider هنوز شناسایی نشده | درخواست/پیگیری انتقال و reconcile نتیجه؛ rail مالک دفتر Courier Finance نیست |

**مرزهای قطعی:**
- Accounting فروشگاه‌ها/عمده‌فروشان participant یا dependency در Courier Finance نیست.
- عدم وجود Inventory، Notifications یا Support در source baseline به معنی وجود سرویس خارجی نیست؛ owner/provider تا زمان تأیید صریح OPEN می‌ماند.
- Logistics هیچ‌گاه مستقیماً stock، Order commercial status یا Support ticket state را تغییر نمی‌دهد.
- برای موجودیت‌های بیرونی فقط typed IDs و قراردادهای نسخه‌دار استفاده می‌شوند؛ در V1 هیچ FK یا Migration dependency به اپ‌های خارجی ایجاد نمی‌شود.

## 4. رابطه Shipment و Mission

- هر بخش فروشگاهی قابل ارسال (VendorOrder) پس از احراز شرایط آماده‌سازی، یک Shipment مستقل در Logistics ایجاد می‌کند.
- سفارش چندفروشگاهی به چند Shipment مستقل منجر می‌شود؛ سفارش اصلی همچنان متعلق به Orders است.
- Shipment نماینده بسته/تعهد تحویل یک بخش فروشگاهی است؛ Mission نماینده کار اجرایی پیک است.
- یک Mission می‌تواند چند Shipment را در یک Batch حمل کند؛ هر Shipment می‌تواند در طول lifecycle خود بیش از یک Mission متوالی داشته باشد (برای مثال واگذاری مجدد یا تلاش مجدد)، اما هم‌زمان فقط یک مسئولیت فعال معتبر برای هر مرحله فیزیکی دارد.
- Shipment وضعیت تجاری Order را مالک نمی‌شود و Order نیز جزئیات اجرای پیک را مالک نمی‌شود.
- وضعیت سفارش در Orders از وضعیت بخش‌های فروشگاهی/مرسوله‌ها با قرارداد مشخص تجمیع می‌شود؛ Logistics وضعیت Order را مستقیماً بازنویسی نمی‌کند.

### 4.1 جریان سطح بالای داده

```mermaid
flowchart LR
    O[Orders: Order / VendorOrder] -->|ready-to-ship contract| S[Logistics: Shipment]
    ST[Stores: hours / preparation / handoff] -->|store contract| S
    S --> D[Dispatch: Mission / Offers]
    C[Couriers: Courier / Vehicle] <--> D
    D --> T[Tracking / Handoff / Delivery Proof]
    T --> S
    S -->|lifecycle events| O
    T -->|physical return evidence| ST
    T --> N[Notification service - owner TBD]
    E[Courier Finance - internal Logistics] -->|optional transfer request| P[Payment rail / adapter - TBD]
    T --> X[Support context - owner TBD]
```

این نمودار مرزهای مفهومی را نشان می‌دهد، نه ترتیب قطعی APIها یا پیاده‌سازی event transport.

## 5. چرخه‌های اصلی

### 5.1 چرخه Mission

وضعیت‌های مفهومی Mission:

1. `QUEUED`: آماده پیشنهاد به پیک.
2. `OFFERED`: پیشنهاد فعال به یک یا چند پیک واجد شرایط.
3. `ACCEPTED`: پذیرش موفق و اتمیک توسط یک پیک.
4. `TO_PICKUP`: پیک حرکت به سمت فروشگاه را آغاز کرده است.
5. `AT_PICKUP`: رسیدن پیک به محل فروشگاه ثبت شده است.
6. `PICKUP_IN_PROGRESS`: تأییدهای تحویل فیزیکی در حال جمع‌آوری است.
7. `IN_TRANSIT`: مرسوله/مرسوله‌ها با custody تأییدشده در مسیر تحویل‌اند.
8. `COMPLETED`: وظیفه این Mission پایان یافته است.
9. `CANCELLED` یا `REASSIGNMENT_REQUIRED`: پایان/توقف کنترل‌شده با تعیین تکلیف مسئولیت.

این فهرست state machine نهایی دیتابیس نیست؛ جزئیات انتقال، وضعیت‌های میانی و قواعد retry در طراحی lifecycle مشخص می‌شود. رد پیشنهاد یا عدم پاسخ به معنی تخلف یا لغو Mission نیست. پس از پذیرش، پیک نمی‌تواند یک‌طرفه مسئولیت را رها کند.

### 5.2 پذیرش اتمیک

پیشنهاد می‌تواند هم‌زمان برای چند پیک واجد شرایط ارسال شود. اولین پذیرش معتبر باید در تراکنش دیتابیس برنده شود. قید یکتا/conditional constraint یا الگوی معادل دیتابیسی تضمین می‌کند برای یک ظرفیت تخصیص Mission بیش از یک پذیرش فعال ثبت نشود. پاسخ‌های هم‌زمان بازنده باید نتیجه «قبلاً تخصیص یافت» بگیرند. معیار صلاحیت شامل موقعیت، آمادگی، ظرفیت، وسیله، نوع کالا، مسیر و تعهد تحویل است؛ آنلاین بودن به‌تنهایی کافی نیست.

### 5.3 چرخه Shipment

وضعیت Shipment مستقل از Mission نگهداری می‌شود و حداقل مفاهیم زیر را پوشش می‌دهد: انتظار آماده‌سازی، آماده دریافت، در انتظار تحویل فیزیکی به پیک، در custody پیک، در مسیر، تحویل‌شده، تحویل ناموفق/نیازمند تعیین تکلیف، در چرخه بازگشت و بسته‌شده. وضعیت‌های دقیق و قواعد مشتق‌سازی در سند lifecycle جدا تثبیت می‌شوند.

یک Mission ممکن است چند Shipment را حمل کند، اما هر Shipment کد تحویل، وضعیت، تلاش‌ها و تاریخچه مستقل دارد. تحویل بخشی از سفارش باعث delivered شدن بقیه Shipmentها نمی‌شود.

## 6. کنترل انتقال فیزیکی و تحویل

### 6.1 تحویل از فروشگاه به پیک

سه تأیید مستقل لازم است:
1. پیک رسیدن به فروشگاه را با زمان سرور و موقعیت ثبت می‌کند.
2. کاربر مجاز فروشگاه تحویل بسته را برای Shipment مشخص تأیید می‌کند.
3. پیک دریافت همان بسته را تأیید می‌کند.

تنها پس از تطبیق هر سه، انتقال custody قطعی می‌شود. یک تأیید به‌تنهایی کافی نیست. مسیر استثنا برای اختلال GPS/اینترنت باید دلیل و audit داشته باشد. جزئیات geofence و شواهد اضافی فقط به‌اندازه کنترل ریسک و در طراحی فیزیکی تعیین می‌شود.

### 6.2 تحویل به دریافت‌کننده

- برای هر Shipment کد یک‌بارمصرف مستقل وجود دارد.
- اعتبارسنجی کد، انقضا، rate limit، مصرف یک‌باره و audit تلاش‌ها الزامی است.
- بدون کد معتبر، تحویل نهایی فقط از مسیر استثنای مجاز و ثبت دلیل/شواهد ممکن است.
- تحویل به نماینده مجاز دریافت‌کننده در V1 پشتیبانی می‌شود و به همان Shipment و کد مستقل متصل است.
- سفارش‌دهنده و دریافت‌کننده می‌توانند اشخاص متفاوت باشند؛ مقصد و دریافت‌کننده در هر سفارش مشخص و یکتا هستند.

## 7. رهگیری و حریم خصوصی

- موقعیت زنده فقط برای مأموریت مرتبط و از شروع حرکت واقعی پیک به سمت فروشگاه قابل نمایش است؛ صرف پذیرش Mission آغاز نمایش نیست.
- رهگیری شامل مسیر فروشگاه، جمع‌آوری و مسیر مقصد است؛ با پایان مأموریت مرتبط متوقف می‌شود.
- مشتری فقط Shipmentها و پیک‌های مرتبط با سفارش خودش را می‌بیند؛ سایر مأموریت‌های پیک و اطلاعات تماس خصوصی پنهان‌اند.
- هر موقعیت دارای زمان ثبت است؛ داده stale نباید live نمایش داده شود و آخرین زمان دریافت باید قابل مشاهده باشد.
- دسترسی دریافت‌کننده با OTP شماره تأییدشده و دسترسی محدود به سفارش/Shipment مرتبط انجام می‌شود؛ لینک عمومی قابل حدس ممنوع است.
- پنل مشتری خلاصه وضعیت مرسوله‌ها، مأموریت‌ها، مراحل، ETA و تأخیر/مشکل را نشان می‌دهد.

## 8. خطاها، retry، مرجوعی و تعویض

- تحویل ناموفق یک نتیجه مستقل است؛ نه delivered و نه cancelled.
- تلاش مجدد با تعداد قابل تنظیم مدیر PinMarket، کنترل هزینه و ثبت علت انجام می‌شود؛ هزینه ناشی از خطای PinMarket به مشتری منتقل نمی‌شود. هزینه ناشی از درخواست/عدم حضور مشتری فقط پس از اعلام و موافقت قبلی قابل اعمال است.
- پس از پایان تلاش‌ها، تعیین تکلیف فیزیکی یا بازگشت لازم است؛ وضعیت خودکار و بدون اثبات به delivered/cancelled تغییر نمی‌کند.
- مرجوعی فقط پس از درخواست تأییدشده PinMarket به Logistics می‌رسد. Logistics مأموریت جمع‌آوری و بازگشت می‌سازد؛ پیک دریافت را تأیید و فروشگاه دریافت فیزیکی را تأیید می‌کند.
- بازگشت فیزیکی به معنی سالم بودن یا قابل فروش شدن کالا نیست؛ تصمیم بازرسی و موجودی متعلق به Stores/Inventory است.
- تعویض از دو چرخه مجزا تشکیل می‌شود: بازگشت کالای قبلی و ارسال کالای جایگزین.
- لغو عادی تا پیش از پایان آماده‌سازی بخش فروشگاهی مجاز است؛ بعد از آماده‌سازی یا انتقال custody، فقط استثنای مجاز PinMarket می‌تواند روند را تغییر دهد. هیچ لغوی به‌تنهایی موجودی را برنمی‌گرداند.

## 9. درآمد و تسویه عملیاتی

ماژول `earnings` فقط استحقاق و حساب عملیاتی پیک را مدیریت می‌کند:
- محاسبه درآمد ناخالص مأموریت، هزینه‌های مجاز، کسورات و خالص استحقاق با snapshot نرخ معتبر هنگام مأموریت.
- کمیسیون PinMarket می‌تواند صفر، درصدی، ثابت یا ترکیبی باشد و نوع پیک/مأموریت و بازه اعتبار را لحاظ کند.
- سهم مشتری، سهم فروشگاه، یارانه PinMarket و هزینه واقعی عملیات جدا هستند؛ یارانه نباید دستمزد توافق‌شده پیک را کاهش دهد.
- دستمزد مأموریت ناموفق/لغوشده نیز در صورت کار انجام‌شده و هزینه مجاز قابل محاسبه است.
- دفتر عملیاتی کیف پول append-only است؛ اصلاح با رکورد اصلاحی انجام می‌شود، نه تغییر سابقه.
- برداشت فقط از مبلغ تأییدشده و قابل پرداخت انجام می‌شود؛ کنترل هم‌زمانی مانع برداشت بیش از موجودی است.
- Accounting مالک دفاتر و پرداخت واقعی است؛ Logistics نتیجه مالی قابل ثبت و درخواست برداشت را با شناسه idempotency ارسال می‌کند و نتیجه ثبت/پرداخت را دریافت می‌کند.
- Logistics حسابداری عمومی فروشگاه یا PinMarket و موتور pricing نمی‌سازد.

## 10. قواعد وابستگی کد

1. ماژول‌ها فقط از public interface یکدیگر استفاده می‌کنند؛ import از internal model/repository ماژول دیگر ممنوع است.
2. `shipments` مالک lifecycle Shipment است و نباید implementation مربوط به Dispatch را بشناسد.
3. `dispatch` از interfaceهای Shipment و Courier برای ساخت و تخصیص Mission استفاده می‌کند.
4. `tracking` رخدادهای واقعی عملیات را ثبت می‌کند و از طریق service interface وضعیت Shipment/Mission را به‌روزرسانی می‌کند؛ نباید state داخلی آن‌ها را مستقیم تغییر دهد.
5. `exceptions` گردش retry/return را هماهنگ می‌کند؛ مالکیت Inventory/Stores را تصاحب نمی‌کند.
6. `earnings` فقط از رویدادها/نتایج معتبر و تأییدشده عملیات مالی می‌سازد؛ نباید Dispatch را برای تغییر مأموریت فراخوانی کند.
7. هیچ چرخه import یا وابستگی دوطرفه بین ماژول‌ها مجاز نیست.
8. ارتباط خارجی از adapter/contract در مرز integration انجام می‌شود؛ مدل‌های خارجی در دامنه داخلی نشت نمی‌کنند.
9. عملیات پیام‌محور باید idempotent، نسخه‌دار، قابل retry و قابل مشاهده باشد. اگر تحویل پیام برای صحت عملیات حیاتی است، الگوی outbox/inbox سبک بررسی شود؛ نه یک event platform عمومی.
10. تمام تغییرات حساس شامل actor، زمان سرور، مرجع مرتبط، نتیجه و علت استثنا audit می‌شوند.

### 10.1 نمودار وابستگی داخلی

```mermaid
flowchart TB
    SH[Shipments] -->|public interface| DI[Dispatch]
    CO[Couriers] -->|eligibility / capacity| DI
    DI --> TR[Tracking]
    TR -->|confirmed facts| SH
    TR --> EX[Exceptions]
    EX -->|new / retry missions| DI
    TR --> EA[Earnings]
    DI --> EA
    AD[External Adapters] --- SH
    AD --- CO
    AD --- TR
    AD --- EX
    AD --- EA
```

نمودار جهت‌های مفهومی را نشان می‌دهد؛ فراخوانی‌های متقابل فقط از طریق interface و بدون وابستگی به implementation مجاز است. هنگام طراحی کد، اگر جهت چرخه‌ای ایجاد شد، orchestration باید به service layer/application coordinator منتقل شود.

## 11. الزامات غیرکارکردی V1

- صحت تخصیص و custody بر سرعت پاسخ مقدم است.
- همه زمان‌های تصمیم‌ساز با timestamp سرور ثبت شوند؛ زمان دستگاه صرفاً metadata کمکی است.
- پذیرش مأموریت، ثبت تحویل فیزیکی، مصرف کد تحویل، ثبت درآمد و برداشت باید در برابر درخواست تکراری/هم‌زمان مقاوم باشند.
- عملیات خارجی timeout و retry کنترل‌شده داشته باشند؛ timeout نتیجه قطعی موفق/ناموفق تلقی نشود.
- دسترسی‌ها بر اساس نقش و ارتباط واقعی با Shipment/Mission محدود شوند.
- داده‌های GPS و اطلاعات شخصی با حداقل‌گرایی و retention تعریف‌شده نگهداری شوند.
- گزارش‌پذیری برای وضعیت مأموریت، تأخیر، تحویل ناموفق، custody مورد اختلاف و استحقاق مالی لازم است.
- V1 باید با تعداد محدود سرویس‌ها و بدون زیرساخت توزیع‌شده اختصاصی قابل اجرا باشد.

## 12. خارج از محدوده V1

- تحویل سفارش عمده‌فروش به فروشگاه‌دار.
- سامانه Facility/Warehouse عمومی، FacilityOwnership، FacilityHold و مدیریت شبکه انبارها.
- بازارگاه چندحامل/CarrierBooking و اتصال عمومی به چند شرکت حمل.
- موتور عمومی policy/workflow، Event Sourcing و پلتفرم event bus اختصاصی.
- پایش پیچیده شرایط محیطی/انبارداری بسته‌ها؛ فقط دستورالعمل سبک برای اقلام خاص.
- موتور جامع قیمت‌گذاری/تعرفه و حسابداری عمومی.
- اپلیکیشن پشتیبانی موازی یا سامانه اعلان موازی.
- بهینه‌سازی سراسری و پیچیده مسیر فراتر از نیاز تخصیص و Batch Delivery V1.

## 13. مواردی که هنوز باید در طراحی تفصیلی بسته شوند

این baseline عمداً جزئیات فیزیکی را تحمیل نمی‌کند. موارد زیر پیش از Migration و پیاده‌سازی باید مشخص و آزمون‌پذیر شوند:
- cardinality و قیود دیتابیسی Shipment، Mission، Assignment و Batch.
- state machine دقیق Shipment و Mission و قواعد انتقال/بازگشت.
- مدل حداقلی پذیرش اتمیک و جلوگیری از تخصیص دوگانه در PostgreSQL.
- قرارداد snapshot و readiness از Orders/Stores.
- قرارداد Stores/Product برای reservation، لغو، custody و return؛ در source baseline ممیزی‌شده اپ مستقل Inventory وجود نداشت.
- قرارداد identity/OTP و نقش‌های دسترسی.
- قرارداد GPS، notification و Support؛ Courier Finance زیرسیستم داخلی Logistics است و Accounting فروشگاه‌ها dependency نیست.
- نگاشت رخدادهای تحویل و مرجوعی به گزارش وضعیت Orders.
- حدود نگهداری داده GPS، audit و مدارک هویتی.
- سیاست retry و هزینه‌ها و قواعد کمیسیون با مقادیر قابل تنظیم.

تمام موارد بین‌اپی در سند [فهرست بازنگری بین‌اپی Logistics V1](LOGISTICS_V1_CROSS_APP_REVIEW_REGISTER.md) ثبت شده‌اند. این baseline هیچ‌یک از قراردادهای placeholder را به‌عنوان قرارداد نهایی معرفی نمی‌کند.

## 14. ترتیب اجرای معماری

1. تثبیت مدل مفهومی Shipment/Mission/Courier/Vehicle و invariants.
2. ممیزی Orders و Stores/Product و تکمیل قراردادهای readiness، لغو، custody و return؛ stock authority فعلی Stores/Product است.
3. تعیین owner/provider واقعی Accounts/Identity/OTP و Notifications؛ سپس Geo/Routing؛ Support تا شناسایی owner معلق می‌ماند.
4. تکمیل سیاست و proof داخلی Courier Finance؛ بدون dependency به Accounting فروشگاه‌ها/عمده‌فروشان.
5. نوشتن lifecycle و integration contracts قابل آزمون.
6. طراحی فیزیکی PostgreSQL و تست concurrency/security.
7. پیاده‌سازی تدریجی داخل app واحد `logistics`؛ بدون ایجاد migration تا بسته‌شدن قراردادهای پیش‌نیاز.

## 15. ثبت وضعیت

- این سند baseline معماری V1 است، نه مجوز شروع فوری ساخت مدل‌ها و Migrationها.
- هیچ اپ دیگری با این سند تغییر نکرده است.
- معماری قدیمی برای حفظ سابقه دست‌نخورده می‌ماند؛ هر تصمیم قدیمی که با نیاز V1 ناسازگار باشد تا زمان بازنگری، مبنای توسعه جدید نیست.
- این گام تاریخی است و با Sessions 02.60–02.66 supersede شده است؛ وضعیت جاری و مرحله بعد در بخش 20 همین سند و Cross-App Review Register ثبت می‌شود.
## 16. Assignment–Custody–Earning Conformance Gate — Session 02.57

The review in [LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_EARNING_CONFORMANCE.md) found that the accepted Courier Finance policy is not yet fully operationally provable from the current Mission/Assignment/Custody semantics.

Binding policy remains unchanged: policy revision is Shipment-scoped and pinned at the first valid accepted Assignment for that Shipment; primary earning is attributed to the final delivering Courier only when final Delivery Proof and continuous valid custody lineage agree; no automatic split is granted to earlier Couriers. Ambiguous cases remain PENDING/review.

Open semantic gaps:
1. Mission acceptance is atomic at Mission level, while Finance requires a uniquely identifiable first accepted Assignment per Shipment in a multi-Shipment Mission.
2. Store-to-Courier three-party handoff is described, but Courier-to-Courier custody transfer is not.
3. Final Delivery Proof identifies a Shipment and typed Courier semantically, but the evidence chain proving that Courier held custody at delivery time is not fully specified.

These are semantic contract blockers, not permission to invent physical fields or tables. Resolve them before Physical Design. No model, API, event schema, Migration, or implementation is authorized by this addendum.
## 17. Mission–Assignment–Shipment–Custody Contract — Session 02.58

Normative semantic detail: [LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md](LOGISTICS_V1_ASSIGNMENT_CUSTODY_HANDOFF_CONTRACT.md).

- One Assignment is one Courier's acceptance of one Mission. At acceptance, the Mission's exact Shipment manifest freezes; acceptance applies to the whole manifest.
- Every Shipment in that frozen manifest has an independently retrievable Shipment-scoped attribution to the same Assignment, Courier and accepted-at fact. This is how a Mission-level atomic acceptance satisfies per-Shipment policy pinning without creating Mission-level earning.
- Reassignment is sequential. Before pickup, explicit authorized Assignment closure is required. After pickup, reassignment does not transfer physical Custody.
- Partial Batch reassignment selects only the affected Shipments into a new Mission; the original manifest and unaffected Shipment assignments remain intact.
- Courier-to-Courier handoff is a Shipment-scoped, two-party release/receipt confirmation. Until both valid confirmations reconcile, the prior Custody holder remains authoritative.
- Final Delivery Proof must identify the Shipment and physical delivering Courier and agree with the recognized Custody holder at proof time.
- Missing/conflicting Assignment, Custody or proof lineage remains PENDING/review; no automatic earning release or multi-Courier split.

This is a semantic contract only. It does not select ORM relations, schema, event payloads, API, indexes, constraints, transaction/locking mechanisms or Migration. Contract Freeze, Physical Design Freeze and Implementation Authorization remain NOT APPROVED.

## 18. Cross-App Operational Contract Baselines — Sessions 02.60–02.63

The following documents refine module ownership without creating additional Django apps or cross-app ORM dependencies:
- [Orders / VendorOrder / Shipment](LOGISTICS_V1_ORDERS_SHIPMENT_CONTRACT.md)
- [Pickup / Custody / Cancellation](LOGISTICS_V1_PICKUP_CANCELLATION_CUSTODY_CONTRACT.md)
- [Return / Stock Disposition](LOGISTICS_V1_RETURN_STOCK_DISPOSITION_CONTRACT.md)
- [Recipient / OTP / Notifications](LOGISTICS_V1_RECIPIENT_IDENTITY_NOTIFICATION_CONTRACT.md)

These contracts preserve the modular-monolith boundary: Orders remains authoritative for commercial order facts; Stores/Product remains current stock authority; Logistics owns Shipment execution, Custody, return transport evidence and Courier Finance; identity and notification delivery remain external/shared owner responsibilities until confirmed. No new app, FK, API, event payload, ORM, Migration or provider is approved. All proof scenarios remain NOT EXECUTED.


## 19. Owner/Source Conformance Clarifications — Sessions 02.64–02.65

The new clarifications do not change the modular-monolith topology or introduce a new Django app. Logistics consumes immutable VendorOrder preparation commitments and fulfillment-generation identities from Orders; it validates Store handover authority sourced from Stores; it records return transport evidence while Stores/Product retains stock disposition authority. Identity/OTP and Notification remain external/shared owner boundaries until confirmed. Courier Finance remains internal. No cross-app ORM/FK dependency, API, schema, provider, Migration or implementation is approved.


## 20. Session 02.66 — Canonical Documentation Consistency and Readiness

This section supersedes conflicting forward-looking statements in §§13–15 and earlier roadmap steps. Those sections remain as historical design-stage notes where useful; they are not the current execution sequence.

### Current architecture baseline

- Scope: customer last-mile delivery for PinMarket store orders; wholesale-to-store logistics and generalized facility/warehouse platform are out of V1.
- Topology: one modular Django app named logistics; no new app per capability absent a proven requirement.
- Ownership: Orders owns commercial order facts and VendorOrder-level preparation snapshot; Stores owns store operating configuration, store actor authority and current stock authority in the audited baseline; Logistics owns Shipment execution, Mission/Assignment, Custody, delivery/return transport proof, tracking/dispatch and internal Courier Finance.
- Shared boundaries: Accounts/Identity and Notifications owners/providers are unverified; Support is deferred pending owner discovery; Geo primitives may be reused; road routing and courier GPS freshness/privacy remain open.
- Coupling: no cross-app ORM/FK/Migration dependency is approved by these logical contracts.

### Readiness decision

The project is **not ready for Physical Design**. This is a gate decision based on unresolved P0 source/owner contracts and unexecuted operational proofs.

### Next stage — Session 02.67

Prepare a bounded source-evidence closure plan for every open P0/P1 item. Each row must identify:
1. exact authoritative owner and repository/baseline;
2. source files, behaviors and current gap;
3. owner acknowledgement required (or explicitly NOT AVAILABLE);
4. proof scenario(s), including race/replay/timeout cases;
5. evidence artifact and objective closure criterion;
6. whether closure requires a source change outside the Logistics repository.

Do not implement source changes in another app from this Logistics repository. Do not begin ORM/schema/API/Migrations until source owners, semantic contracts and proof prerequisites justify a separate Physical Design proposal.

**Current gates:** Contract Freeze NOT APPROVED; Physical Design Freeze NOT APPROVED; Implementation Authorization NOT APPROVED; OP-01..OP-34 NOT EXECUTED.


## 21. Project Structure Architecture Proposal — PS-01 (2026-11-30)

The current target remains **one modular Django app named `logistics`**. Capability names below are internal Python packages, not separate Django apps.

The first detailed package-structure proposal is recorded in [LOGISTICS_V1_PROJECT_STRUCTURE_ARCHITECTURE_DRAFT.md](LOGISTICS_V1_PROJECT_STRUCTURE_ARCHITECTURE_DRAFT.md). It refines the earlier logical module list in this document using the later accepted boundaries for Shipment, Mission, Assignment, Custody, FacilityHold/Cause, Returns, Recovery, Tracking, Courier Finance and Freight.

The proposed internal packages are:

`shipments`, `dispatch`, `couriers`, `custody`, `facilities`, `returns`, `recovery`, `tracking`, `courier_finance`, `freight`, `application`, `integrations`, and a deliberately small `common`, with app-level `models.py`, `migrations/`, `apps.py`, `admin.py`, `urls.py` and `tests/` boundaries.

Key refinements:
- Pickup, Courier handoff and final Delivery Proof are owned by `custody`, not `tracking`.
- Return coordination is in `returns`; physical holder lineage remains in `custody`.
- FacilityHold/Cause remains in `facilities`; recovery actions remain in `recovery`.
- The earlier `earnings` module is proposed to become `courier_finance` because its responsibility includes the full internal ledger/withdrawal/payout boundary.
- Geo, Notifications, Support, Orders, Stores, Inventory and shop Accounting are not duplicated as Logistics domain packages.

**Status:** proposal only / FOR OWNER REVIEW. This section does not freeze package names, create directories, approve models or migrations, or authorize implementation. Physical Design Freeze remains NO-GO; unresolved platform/runtime/persistence/provider decisions remain OPEN or CONDITIONAL.
