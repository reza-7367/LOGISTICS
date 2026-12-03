# چارچوب محاسبه درآمد پیک — Logistics V1

**وضعیت:** چارچوب محاسباتی پیشنهادی؛ نرخ‌ها و ضرایب تجاری تصویب نشده‌اند  
**تاریخ:** 2026-11-28  
**مالک:** Logistics / Courier Finance  
**Accounting فروشگاه‌ها:** خارج از دامنه

## 1. هدف

این سند اجزای محاسبه earning پیک، داده‌های مجاز، provenance، نسخه‌بندی و fallback را تعریف می‌کند. هدف، محاسبه‌ای قابل توضیح و قابل بازسازی است؛ نه تعیین نرخ‌های بازار یا قیمت دریافتی از مشتری.

سیاست واجد شرایط بودن earning در سند [LOGISTICS_V1_COURIER_EARNING_POLICY.md](LOGISTICS_V1_COURIER_EARNING_POLICY.md) تعریف شده است. این چارچوب فقط پس از qualifying proof برای هر Shipment اجرا می‌شود.

## 2. مدل محاسبه پیشنهادی V1

ساختار مفهومی:

`Courier Earning = Base Component + Route Distance Component + Approved Operational Adjustments + Incentives`

هر جزء جداگانه محاسبه و در earning snapshot ثبت می‌شود. کسورات مجاز، reversal و recovery در محاسبه gross earning ادغام نمی‌شوند؛ آن‌ها ledger entries جدا هستند.

### 2.1 Base Component

- مبلغ پایه برای هر Shipment واجد شرایط؛
- مستقل از delivery fee دریافتی از مشتری؛
- حتی در batch، مبنای پایه در سطح Shipment محاسبه می‌شود، نه یک مبلغ مبهم برای کل Mission؛
- نرخ بر اساس policy revision معتبر در زمان pin شدن policy برای عملیات محاسبه می‌شود.

### 2.2 Route Distance Component

- مبنا، مسافت مسیر جاده‌ای/قابل پیمایش بین pickup و recipient destination است؛
- فاصله باید از provider معتبر routing همراه با provider identity، route revision/response reference، timestamp و واحد اندازه‌گیری دریافت شود؛
- مسافت مستقیم Haversine/Geo برای محاسبه مسافت جاده‌ای یا تبدیل خودکار به ضریب جاده‌ای مجاز نیست؛
- اگر route distance معتبر موجود نباشد، سیستم نباید مقدار حدسی بسازد. فقط fallback از پیش تعریف‌شده در policy revision مجاز است؛ در غیر این صورت earning برای بررسی نگه داشته می‌شود؛
- تغییر مسیر پس از شروع مأموریت نباید به‌صورت خام و بدون کنترل، earning را بازنویسی کند. انحراف قابل جبران نیازمند reason code و مدرک است.

### 2.3 Zone / Operational Modifier

Zone به‌صورت پیش‌فرض یک مؤلفه جدا و خودکار نیست. اگر بعداً تفاوت هزینه عملیاتی مناطق با داده و توجیه معتبر اثبات شد:
- محدوده‌ها باید versioned و قابل ممیزی باشند؛
- modifier باید علت روشن داشته باشد؛
- برای یک واقعیت واحد، distance band و zone surcharge نباید دوبار هزینه ایجاد کنند؛
- ورودی مکانی و zone assignment باید snapshot شود؛
- zone modifier نباید جایگزین route distance شود.

### 2.4 Time / Waiting

پیشنهاد V1: زمان سفر مستقیماً ضریب earning نباشد. زمان سفر تحت تأثیر ترافیک، آب‌وهوا، توقف‌های بیرونی و خطای provider است و پرداخت بر اساس دقیقه می‌تواند رفتار نامطلوب ایجاد کند.

- انتظار غیرعادی در فروشگاه یا مقصد می‌تواند بعداً با threshold، شروع/پایان معتبر و actor/context قابل اثبات، به‌عنوان waiting compensation مستقل تعریف شود؛
- زمان‌های عملیاتی باید از eventهای timestamped معتبر استخراج شوند، نه از مدت ادعایی پیک؛
- تأخیر منتسب به پیک به‌تنهایی deduction خودکار ایجاد نمی‌کند؛
- waiting compensation تا تصویب threshold و policy مستقل در V1 فعال نمی‌شود.

### 2.5 Incentives / Bonus

- bonus خارج از base earning و به‌صورت line item مستقل است؛
- هر bonus باید campaign/policy reference، eligibility evidence، sponsor/funding source، سقف و بازه اعتبار داشته باشد؛
- bonus نباید با تغییر retroactive rule به earningهای گذشته اضافه/کم شود؛
- mission-level یا batch-level incentive باید با allocation rule صریح میان Shipmentها/پیک‌ها تخصیص یابد؛
- هیچ bonus بدون policy revision و idempotency key ثبت نمی‌شود.

## 3. انتخاب‌های طراحی V1

| مؤلفه | تصمیم چارچوبی |
|---|---|
| Base per Shipment | جزء اصلی پیشنهادی |
| Road-route distance | جزء متغیر پیشنهادی، فقط با داده معتبر |
| Straight-line distance | برای earning ممنوع |
| Zone modifier | غیرفعال تا اثبات نیاز و جلوگیری از double count |
| Travel-time multiplier | در V1 استفاده نشود |
| Waiting compensation | فقط پس از policy و evidence مستقل |
| Incentive/bonus | line item مستقل و versioned |
| Manual adjustment | فقط reason/evidence/authorized approval |
| Customer delivery fee | ورودی محاسبه earning فرض نشود |

این انتخاب‌ها ساختار طراحی را تثبیت می‌کنند، نه نرخ، threshold یا تعهد تجاری نهایی را.

## 4. Route distance و snapshot

برای هر محاسبه distance-based حداقل باید provenance زیر قابل ثبت باشد:
- origin/pickup location snapshot؛
- destination snapshot؛
- routing provider identifier/version؛
- route distance و unit؛
- route calculation timestamp؛
- route reference/hash یا پاسخ نرمال‌شده قابل audit؛
- policy revision و نرخ/باند انتخاب‌شده؛
- fallback mode در صورت استفاده.

Route distance باید برای همان shipment leg تعریف شود. برای مسیر چندمرحله‌ای، فقط legهای واقعاً متعلق به پیک و دارای custody/assignment معتبر قابل احتساب‌اند. یک route کلی Mission نباید بدون allocation به همه Shipmentها نسبت داده شود.

## 5. Batch و چندپیک

- Base earning در سطح Shipment باقی می‌ماند؛ batch شدن سفارش به‌تنهایی مجوز کاهش earning پایه نیست.
- هزینه/صرفه‌جویی batch و پاداش batch در صورت تصویب، یک مؤلفه مستقل است؛ نه دستکاری مخفی base.
- distance هر Shipment از legهای route واقعی و معتبر همان عملیات تعیین می‌شود؛ route مشترک میان چند Shipment نباید چندبار کامل شمرده شود.
- در handoff چندپیکی، attribution و allocation باید با custody timeline و policy revision مستقل باشد.
- allocation پیش‌فرض مساوی یا درصدی وجود ندارد.

## 6. Policy revision و محاسبه قطعی

هر earning باید immutable calculation snapshot داشته باشد:
- policy revision ID؛
- earning component code؛
- input values و units؛
- source/provenance reference؛
- نرخ/باند/قاعده اعمال‌شده؛
- مبلغ جزء و currency؛
- زمان محاسبه و qualifying event reference؛
- actor/system source و idempotency identity.

محاسبه برای یک ورودی و یک revision باید deterministic باشد. تغییر policy فقط روی عملیات جدید اثر می‌گذارد؛ مگر adjustment صریح و audit‌شده برای مورد گذشته تصویب شود.

## 7. Currency، precision و rounding

- currency باید صریح و یکسان در تمام اجزای یک earning باشد؛ تبدیل ارز خودکار در محاسبه V1 انجام نشود.
- مبالغ با decimal/fixed precision و قواعد rounding صریح ذخیره/محاسبه شوند؛ float binary برای مبالغ پولی ممنوع.
- rounding در سطح جزء یا مجموع باید یک بار و به‌صورت مستند تعریف شود؛ اختلاف rounding نباید با اصلاح دستی balance پنهان شود.
- currency، minor unit و rounding mode تا بررسی الزامات بازار/پرداخت و تصمیم مالی نهایی باز می‌مانند.

## 8. Fallback و کنترل خطا

1. route معتبر موجود است: محاسبه طبق revision pinned انجام می‌شود.
2. route provider موقتاً unavailable است: retry محدود و idempotent؛ تا رسیدن داده معتبر earning distance-based قطعی نشود.
3. route معتبر قابل بازیابی نیست: فقط base-only fallback در صورت وجود policy revision صریح؛ در غیر این صورت pending/manual review.
4. provider داده نامعتبر/غیرممکن می‌دهد: reject/quarantine و ثبت reason؛ استفاده از مقدار حدسی ممنوع.
5. route پس از محاسبه اصلاح می‌شود: earning قبلی overwrite نمی‌شود؛ correction/reversal و recomputation با reference جدید انجام می‌شود.

## 9. تصمیم‌های باز تجاری/عملیاتی

1. مبلغ base و واحد بازار؛
2. distance bands یا نرخ per-distance و حداقل/حداکثر قابل اعمال؛
3. انتخاب routing provider و معیار reliability؛
4. fallback مجاز base-only یا manual review؛
5. نیاز واقعی به zone modifier و منبع تعریف zone؛
6. waiting compensation، threshold و حداکثر زمان قابل پرداخت؛
7. bonus campaign، sponsor، سقف و allocation؛
8. multi-courier / multi-leg allocation؛
9. currency، precision و rounding؛
10. approverهای policy revision و زمان اثرگذاری revision.

هیچ عدد، نرخ یا درصدی بدون داده عملیاتی و تصمیم صریح وارد سند نمی‌شود.

## 10. معیارهای پذیرش

- earning فقط پس از qualifying delivery proof محاسبه شود.
- base و هر modifier در line item مستقل و قابل توضیح باشند.
- هیچ distance-based component از Haversine به‌عنوان road distance ساخته نشود.
- نبود route data به مقدار تخمینی/ساختگی منجر نشود.
- Mission route مشترک برای چند Shipment بدون allocation دوباره شمرده نشود.
- customer delivery fee با courier earning اشتباه نشود.
- policy revision و تمام input provenance در snapshot ثبت شوند.
- محاسبه برای input/revision یکسان deterministic باشد.
- تکرار event یا retry موجب duplicate earning نشود.
- rounding با decimal/fixed precision و قواعد صریح باشد.
- تغییر نرخ گذشته با overwrite ممنوع؛ اصلاح با entry جدید و audit.

## 11. وضعیت اجرا

این سند چارچوب محاسباتی است؛ نرخ‌ها، provider، zoneها، waiting threshold، bonus campaign، currency و rounding هنوز freeze نشده‌اند. هیچ ORM، API، Migration، provider adapter یا تستی با این سند ایجاد/اجرا نشده است. Accounting فروشگاه‌ها خارج از این دامنه است.

## 12. Deterministic Calculation Sequence & V1 Activation Boundary — 2026-11-28

برای جلوگیری از اختلاف محاسباتی و فعال‌سازی ناخواسته نرخ‌های ناقص، ترتیب زیر مبنای طراحی قرار می‌گیرد:

1. **Qualifying proof validation:** اعتبار proof تحویل، Shipment، courier attribution و custody lineage تأیید شود.
2. **Policy pin resolution:** revision مؤثر برای Shipment از snapshot عملیاتی آن خوانده شود؛ محاسبه نباید آخرین policy جاری را به‌صورت پویا و retroactive انتخاب کند.
3. **Input normalization:** تمام ورودی‌ها با unit و source مشخص به representation canonical تبدیل شوند؛ داده ناقص/نامعتبر fail-closed شود.
4. **Base calculation:** base component مستقل در سطح Shipment محاسبه شود.
5. **Distance eligibility:** فقط اگر route معتبر و policy فعال و allocation بی‌تداخل وجود داشت، distance component محاسبه شود.
6. **Approved adjustments:** adjustmentهای دارای reason، evidence، approver و reference مستقل اعمال شوند.
7. **Incentives:** campaign eligibility، sponsor، سقف، بازه زمانی و allocation معتبر بررسی شود.
8. **Rounding:** rounding فقط طبق revision صریح و در نقطه تعریف‌شده انجام شود.
9. **Snapshot and ledger:** خروجی line-itemها، ورودی‌ها، revisionها، provenance، محاسبه نهایی و idempotency identity به‌صورت immutable ثبت شود.

### 12.1 Policy revision pinning

پیشنهاد V1 این است که earning policy revision برای هر Shipment هنگام پذیرش اولین assignment معتبر آن Shipment pin شود؛ نه هنگام تحویل و نه هنگام اجرای محاسبه. بنابراین:
- تغییر نرخ در میانه مأموریت earning همان Shipment را عوض نمی‌کند؛
- reassignment به پیک دیگر، revision اقتصادی Shipment را خودکار عوض نمی‌کند؛
- تغییر revision فقط برای Shipmentهایی اثر دارد که هنوز assignment معتبرشان پذیرفته نشده است؛
- correction استثنایی باید adjustment/reversal مستقل، دلیل و approval داشته باشد.

این pinning باید از snapshot عملیاتی قابل audit باشد؛ جزئیات ذخیره فیزیکی بعداً طراحی می‌شود.

### 12.2 Batch route allocation — safe V1 boundary

مسافت route مشترک نباید برای هر Shipment به‌طور کامل تکرار شود. برای V1:
- base per Shipment می‌تواند مستقل از route محاسبه شود؛
- distance component فقط وقتی فعال می‌شود که هر leg قابل انتساب به Shipment و Courier باشد و یک route segment در محاسبه چند Shipment دوباره شمرده نشود؛
- تا زمان تصویب روش allocation برای مسیر مشترک، distance component برای آن Batch غیرفعال/در انتظار review می‌ماند؛
- تقسیم مساوی، تقسیم بر اساس تعداد توقف یا تخصیص کل مسیر به هر Shipment به‌عنوان fallback مجاز نیست.

### 12.3 Minimum viable earning mode

برای جلوگیری از وابستگی شروع V1 به road-routing provider:
- اگر policy revision صریحاً base-only mode را فعال کرده باشد، پس از proof معتبر می‌توان base earning را بدون distance component محاسبه کرد؛
- اگر policy revision distance component را الزامی کرده و route معتبر در دسترس نباشد، earning کامل pending/review می‌ماند؛
- سیستم نباید بی‌صدا از distance-based به base-only downgrade کند؛
- mode و دلیل fallback باید در calculation snapshot ثبت شوند.

### 12.4 Open decisions retained

موارد زیر همچنان بازند و در این مرحله عددگذاری یا تصویب تجاری نمی‌شوند:
- زمان و مرجع pinning policy در سطح dispatch/assignment؛ این سند زمان پیشنهادی را مشخص می‌کند اما نیازمند تثبیت با lifecycle نهایی Assignment است؛
- روش route segment allocation در Batch و handoff چندپیکی؛
- آیا base-only مجاز است در نخستین Pilot و تحت چه approvalی؛
- base/distance rates، currency، precision، rounding، waiting, zone و bonus policies.

این بندها چارچوب معماری و مرز fail-closed هستند؛ هیچ schema، migration، endpoint یا کدی را تصویب نمی‌کنند.


## 13. Assignment / Batch / Attribution Crosswalk — Session 02.56

مرجع: [Courier Finance Semantic Crosswalk](LOGISTICS_V1_COURIER_FINANCE_SEMANTIC_CROSSWALK.md).

- policy revision در سطح Shipment و در اولین Assignment پذیرفته‌شده pin می‌شود؛ reassignment آن را عوض نمی‌کند.
- earning اصلی به courier تحویل‌دهنده نهایی با custody lineage و proof معتبر منتسب است؛ split میان courierها بدون allocation policy مستقل ممنوع است.
- base per Shipment مستقل باقی می‌ماند؛ route distance فقط برای leg واقعی و قابل انتساب به همان Shipment و courier محاسبه می‌شود.
- route segment مشترک Batch بدون allocation معتبر دوباره‌شماری نمی‌شود؛ distance component آن بخش غیرفعال/review می‌ماند.
- base-only fallback فقط با فعال‌سازی صریح policy revision مجاز است.
