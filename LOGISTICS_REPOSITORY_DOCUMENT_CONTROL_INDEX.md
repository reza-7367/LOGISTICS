# Logistics — Historical Document-Control Snapshot

> **Historical provenance record.** This document preserves a point-in-time governance snapshot and is not the current documentation index or execution queue. Use the repository-root `LOGISTICS_DOCUMENT_INDEX.md`, `LOGISTICS_DECISION_LOG.md`, `LOGISTICS_IMPLEMENTATION_STATUS.md` and `LOGISTICS_ROADMAP.md` for current authority.

این فایل یک snapshot تاریخی از کنترل اسناد و تصمیمات است. فهرست کامل جاری و مسیرهای معتبر در `LOGISTICS_DOCUMENT_INDEX.md` نگهداری می‌شود.

## 1. اسناد فعال و مرجع

| اولویت | سند | کاربرد |
|---|---|---|
| 1 | [LOGISTICS_DECISION_LOG.md](LOGISTICS_DECISION_LOG.md) | مرجع تصمیمات binding، شامل LOG-748 تا LOG-773 |
| 2 | [LOGISTICS_ROADMAP.md](LOGISTICS_ROADMAP.md) | وضعیت اجرایی جاری، شواهد پیاده‌سازی، گام بعد و موارد باز |
| 3 | [LOGISTICS_DECISION_LOG.md](LOGISTICS_DECISION_LOG.md) — بخش LOG-770 تا LOG-773 | آخرین برش‌های اجراشده، اصلاح ردیابی OP و طراحی handoff پیک‌به‌پیک |
| 4 | [Session 04.26](LOGISTICS_V1_SESSION_04_26_ONE_TIME_CLOSURE_EXECUTION_PLAN.md) | baseline و برنامه تاریخی پیش از شروع پیاده‌سازی؛ نه صف کار جاری |
| 5 | [PHYSICAL_DESIGN_READINESS_MATRIX.md](PHYSICAL_DESIGN_READINESS_MATRIX.md) | Gateها و آمادگی طراحی فیزیکی |
| 6 | [LOGISTICS_ARCHITECTURE.md](LOGISTICS_ARCHITECTURE.md) | معماری دامنه |
| 7 | [LOGISTICS_DATA_MODEL.md](LOGISTICS_DATA_MODEL.md) | مدل منطقی داده و invariantها |
| 8 | [LOGISTICS_INTEGRATION_CONTRACTS.md](LOGISTICS_INTEGRATION_CONTRACTS.md) | قراردادهای یکپارچه‌سازی |
| 9 | [Logical Cross-Domain Contract Draft](LOGISTICS_V1_CANONICAL_LOGICAL_CROSS_DOMAIN_CONTRACT_DRAFT.md) | قرارداد منطقی و مرزهای بین‌دامنه‌ای؛ وضعیت binding مطابق Decision Log |
| 10 | [PS-01 Structure](LOGISTICS_V1_PROJECT_STRUCTURE_ARCHITECTURE_DRAFT.md) | ساختار منطقی تأییدشده |

## 2. تاریخچه و اسناد منسوخ

مسیر [آرشیو اسناد تاریخی و منسوخ](LOGISTICS_DOCUMENT_INDEX.md#5-root-only-documentation-policy) برای نسخه‌های superseded و snapshotهای قدیمی که از مسیر فعال خارج شده‌اند استفاده می‌شود.

اسناد پشتیبان موردارجاع به ریشه مخزن منتقل شده‌اند و فهرست کامل آن‌ها در `LOGISTICS_DOCUMENT_INDEX.md` آمده است. نسخه‌های قبلی و اسناد منسوخ‌تر از طریق Git history قابل بازیابی‌اند؛ این snapshot تاریخی به‌تنهایی مرجع وضعیت جاری یا صف کار نیست.

## 3. مرز مخزن

- مرجع Logistics و مخزن مرجع ویرایش: `reza-7367/LOGISTICS`، شاخه `main` (طبق LOG-858؛ `reza-bagheri66/LOGISTICS` سابقه تاریخی است). محدوده مجاز پیاده‌سازی مرحله‌ای طبق LOG-715 و LOG-751 شامل Logistics و برش‌های صریحاً مجاز در `orders/` و `stores/` همین مخزن است.
- `catalog/` / Product و مخزن `pinmarket-product` خارج از محدوده این کار هستند و نباید تغییر کنند. `README.md` ریشه سند اصلی PinMarket است؛ فقط بخش «اسناد معماری لجستیک» آن برای جلوگیری از نمایش وضعیت منسوخ به‌روزرسانی می‌شود.
- اسناد پشتیبان موردنیاز به ریشه منتقل شده‌اند؛ نسخه‌های قبلی و سوابق حذف‌شده در Git history باقی می‌مانند.

## 4. قواعد تغییر

1. پیش از هر برش، Decision Log و Roadmap جاری را بخوان؛ Session 04.26 سند تاریخی است و فقط برای provenance/قیود اولیه استفاده می‌شود.
2. تصمیم پذیرفته‌شده در LOG-748/750 را دوباره باز نکن؛ دستور شروع پیاده‌سازی LOG-751 نیز برقرار است.
3. برای blocker موجود سند یا شناسه تکراری نساز؛ مرجع فعلی را به‌روزرسانی کن.
4. فقط در محدوده مجاز Logistics و تغییرات صریحاً مجاز Orders/Stores کار کن؛ `catalog/` / Product و مخزن دیگر را تغییر نده.
5. هر برش را با تست هدفمند و شواهد CI معتبر ثبت کن؛ تست نوشته‌شده را تست اجراشده یا موفق معرفی نکن.
6. Publisher را تا تکمیل و اعتبارسنجی Inbox، Consumer، trusted read port و Recovery فعال نکن.
7. اسناد جاری و موردارجاع باید در ریشه بمانند؛ از ایجاد پوشه موازی معماری لجستیک خودداری شود.


## 5. Historical implementation authority snapshot — LOG-715 تا LOG-755 (superseded by current overlays)

- مرحله‌ای پیاده‌سازی‌کردن مجاز است؛ این مجوز محدود، به معنی Contract Freeze، Physical Design Freeze یا Production approval نیست.
- LOG-748 و LOG-750 تصمیمات مالک درباره معماری فیزیکی اتصال Orders→Logistics را بسته‌اند؛ آن تصمیمات را دوباره باز نکن.
- LOG-751 اولین برش را ثبت کرده: UUID پایدار Authorization، Outbox ماندگار و ثبت اتمیک activation/revocation. LOG-752 فیلد UUID مستقل و immutable را روی Shipment اضافه کرده و شناسه legacy integer-PK را بدون تغییر حفظ می‌کند؛ MigrationExecutor نگاشت داده‌های موجود، rollback و reapply را اثبات کرده است. LOG-753 پورت خواندن trusted در Orders و adapter داخلی Logistics را اضافه کرده؛ فقط UUID به adapter داده می‌شود و هر دو شناسه از یک Authorization فعال و قفل‌شده خوانده می‌شوند. LOG-754 Inbox پایدار Logistics را با dedupe بر اساس event_id و کلید منطقی Authorization/generation/lifecycle_version اضافه کرده است. LOG-755 Consumer تراکنشی، پردازش activation/revocation، لغو Mission پیش‌از‌اعزام و پس‌گرفتن Offerها، guard در مسیرهای dispatch/pickup و مسیرهای RECONCILIATION_REQUIRED را اضافه کرده است. تست هدفمند ۹۷تایی در run 46835066732 و تست‌های Logistics (۸۰ تست) در run 46830340132 موفق شده‌اند؛ قرنطینه payloadهای معنایی نامعتبر و حذف PII اضافی نیز پوشش داده شده است.
- Publisher/worker هنوز پیاده‌سازی یا فعال نشده است. Inbox، trusted Orders read port/adapter و Consumer synchronous پیاده‌سازی و در CI هدفمند تأیید شده‌اند؛ Recovery/replay همچنان باز است. پیش از هر background worker باید Platform-wide worker convention بررسی شود و Publisher تا تأیید Recovery غیرفعال بماند.
- LOG-733 map/destination preview مستقل و BLOCKED باقی می‌ماند.

## 6. Historical implementation evidence snapshot — LOG-755 (superseded)

- `LOGISTICS_DECISION_LOG.md` — تصمیمات LOG-748 تا LOG-751 و زنجیره کامل Commitها.
- `LOGISTICS_ROADMAP.md` — snapshot جاری وضعیت، شواهد پیاده‌سازی و گام بعدی.
- `orders/models.py` و Migrationهای Orders — UUID پایدار Authorization و Outbox event lifecycle.
- `orders/fulfillment_read_port.py` — Orders-owned read port keyed by stable UUID, transaction lock, ACTIVE-state and snapshot-hash validation.
- `logistics/integrations/orders_fulfillment.py` — internal adapter; caller supplies only UUID, while UUID and legacy PK are read from the same Authorization.
- `logistics/integrations/models.py`, `inbox.py`, `consumer.py`, `revocation.py` — durable PII-minimized Inbox, quarantine/redaction, synchronous consumer and fail-closed revocation guard; migrations 0008–0009. `logistics/pickup/services.py` and `logistics/missions/` enforce the guard at dispatch/arrival/receipt.
- `logistics/shipments/` و Migration 0007 — Shipment UUID mapping, preserved legacy PK and conflict-safe resolver.
- `.github/workflows/orders-stores-validation.yml` — focused cross-domain CI: 97 tests passed in run 46835066732; separate Logistics app CI: 80 tests passed in run 46830340132. Full repository Suite was not run.

**گام بعدی ثبت‌شده:** Recovery/replay محدود و ممیزی‌شده برای وضعیت‌های RECONCILIATION_REQUIRED و خطاهای گذرا؛ سپس بررسی استاندارد سراسری Worker در Platform. Consumer فعلی synchronous و transaction-scoped است؛ هیچ scheduler/worker یا Publisher فعال نیست. LOG-733 مستقل و BLOCKED است.

- **LOG-755 — CI VERIFIED:** `logistics/integrations/consumer.py` processes durable Inbox events synchronously and transactionally; `orders/fulfillment_read_port.py` exposes exact ACTIVE/REVOKED lifecycle facts. `logistics/integrations/revocation.py` provides a fail-closed guard used by Mission, offer, Courier arrival and receipt paths. Pre-dispatch offers are withdrawn and Missions cancelled; accepted assignments/pickup attempts require reconciliation; confirmed custody is preserved. Run 46835066732 passed 97 focused tests.
- Publisher/Worker remains disabled. The consumer service is not a scheduler, worker, public endpoint or recovery interface. Next bounded step after CI: add restricted audited recovery/reconciliation for accepted Assignment without Pickup and PickupAttempt without confirmed Custody, then review the Platform worker convention before any Publisher implementation.


## 7. LOG-756 — Recovery implementation status

The first restricted recovery path covers only pre-pickup revocation after Assignment acceptance. It requires Operations closure permission, verifies the complete sealed manifest, closes Assignment/Mission atomically, and writes immutable actor/reason/outcome audit evidence. PickupAttempt-without-Custody remains unresolved and blocked pending a separately defined physical-evidence procedure. Focused CI is pending; Publisher remains disabled.


**LOG-756 gate update:** restricted pre-pickup recovery is CI VERIFIED (100 focused Orders/Logistics tests; Django and migration checks passed). A broad Logistics app run was incidentally triggered by the previous path filter and passed 83 tests; follow-up commit 09de6fd narrows that filter. This is not a repository-wide Full Suite. Physical ambiguity after PickupAttempt remains unresolved and blocked; Publisher stays disabled.


## 8. LOG-757 — Bilateral physical evidence and full-manifest Recovery — ACCEPTED / FOCUSED CI VERIFIED

Store owns non-handover attestation; Logistics owns assigned-Courier physical outcome attestation. Exact bilateral NOT_HANDED_OVER/NOT_RECEIVED proof can support Operations-authorized closure only after all attempts in the sealed Assignment manifest are reconciled. Exact Store handover plus Courier RECEIVED proof permits audited Custody creation and preserves Courier responsibility. Missing or contradictory evidence remains blocked in RECONCILIATION_REQUIRED.

**Final evidence:** GitHub Actions run [46858691030](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46858691030) passed 125 selected Orders/Stores/Logistics tests on PostgreSQL 18/PostGIS 3.6; Django system check and migration consistency passed; migration `0013_recovery_evidence_manifest` applied. Positive multi-Shipment bilateral Recovery, complete evidence-manifest audit, sibling Inbox-event replay, exact evidence binding and audit immutability passed. This is focused CI, not repository-wide Full Suite.

**Supersession rule:** earlier staged/pending/open notes in the historical LOG-757 sequence are superseded by this acceptance closure. Keep Publisher/Worker disabled until the separate platform/runtime activation gates pass.


## 9. Current implementation and next gate — LOG-758 through LOG-782

LOG-758 Outbox lifecycle, transactional internal dispatch and the one-shot management-command worker are implemented and have focused CI evidence:
- Run [46862843738](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46862843738): 131 selected tests, Django and migration checks passed.
- Run [46863637933](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46863637933): 134 selected tests, one-shot worker success/retry/quarantine paths passed.
- Run [46864320734](https://github.com/reza-bagheri66/LOGISTICS/actions/runs/46864320734): 135 selected tests, unexpected worker failure exits non-zero while preserving finite lease.

These are focused validations, not Full Suite. Linux/systemd is the selected deployment direction, but no systemd unit, scheduler, daemon or production worker is activated. Deployment parameters and target-host verification remain open.

**Current next gate:** LOG-782 PostgreSQL database guards for Courier Custody handoffs are implemented, but exact-commit CI is still pending. See the Roadmap and Decision Log for the exact code/test commit, workflow-trigger commits and required PostgreSQL raw-SQL checks. Do not promote LOG-782 or OP-15..OP-19 to PASS without exact-head evidence.


## 10. Current implementation and evidence authority — LOG-782 / branch reconciliation (2026-12-02)

برای وضعیت جاری، ترتیب مرجع چنین است:

1. ممیزی یکپارچه وضعیت V1 و کارهای باقی‌مانده در ریشه مخزن — خلاصه جاری وضعیت، مرز شواهد، Gateها و نگاشت OPها به کد/تست/CI.
2. LOGISTICS_ROADMAP.md — صف Gateهای اجرایی و آخرین شواهد.
3. LOGISTICS_DECISION_LOG.md — تصمیمات binding و تاریخچه اجرایی تا LOG-782؛ برای وضعیت نهایی هر برش، آخرین ورودی همان LOG را ملاک بگیر.
4. CANONICAL_PROOF_TRACEABILITY_INDEX.md و LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md — شناسه‌ها و سناریوهای اصلی proof؛ overlay جدید وضعیت محدود شواهد را توضیح می‌دهد، اما شناسه‌ها و سناریوهای تاریخی را حذف یا PASS نمی‌کند.

**Verified repository ref at branch audit:** default branch `main`, HEAD `5b30693d72ad05cb7a04ff569f0f09d047af7ae3`. Older HEAD/baseline/SIGKILL references are historical evidence, not current branch pointers.

**Status rule:** focused CI is scoped to the exact workflow, commit and selected test set. It is not Full Suite, proof-matrix-wide acceptance, production deployment or pilot approval. Publisher/Worker/Scheduler production activation remains disabled; systemd numeric policy and target-host verification remain open.

**Gate A outcome:** initial evidence reconciliation recorded in LOG-771 and the root audit. Remaining OP-by-OP mapping is still an active audit task; do not infer PASS from source existence or a related focused test.


## 11. LOG-772 — Current proof-mapping correction

The LOG-771 source/test crosswalk contained OP-number semantic mismatches and is superseded. Use the corrected table in the root file LOGISTICS_IMPLEMENTATION_STATUS.md and the CURRENT EVIDENCE OVERLAY — LOG-772 in CANONICAL_PROOF_TRACEABILITY_INDEX.md. In LOGISTICS_V1_OPERATIONAL_PROOF_MATRIX.md, §2 is the unnumbered shared-invariant layer; OP identifiers refer only to operation-level scenarios in §3. This correction changes no proof ID and promotes no execution status.


## 12. LOG-773 through LOG-782 — Current Logistics-owned implementation and evidence

LOG-773 established the Courier-to-Courier Custody handoff implementation boundary and physical design. LOG-774 through LOG-780 added bounded implementation, lineage, idempotency, append-only and cross-domain verification slices. LOG-781 identified the raw-SQL/database integrity gap; LOG-782 implemented PostgreSQL trigger guards and raw-SQL regressions, but exact-commit CI remains pending. OP-15..OP-19 therefore remains PARTIAL/OPEN until current exact-head validation and remaining operational proof gates pass. OP-18 emergency one-sided resolution remains unimplemented/unqualified despite its policy decision.

For current implementation status, use the root [LOGISTICS_IMPLEMENTATION_STATUS.md](LOGISTICS_IMPLEMENTATION_STATUS.md), this directory's [LOGISTICS_ROADMAP.md](LOGISTICS_ROADMAP.md), and the latest LOG-773 through LOG-782 entries in the Decision Log. Session 04.26 remains the one-time evidence/gate reference; do not restart completed reviews or interpret later feature-gated dependencies as a blanket stop to independently authorized implementation.


## LOG-773 — Courier Custody handoff

- Physical design and owner-approved implementation boundary: `LOGISTICS_COURIER_TO_COURIER_CUSTODY_HANDOFF_PHYSICAL_DESIGN.md`.
- Source models/services: `logistics/pickup/handoff_models.py`, `logistics/pickup/handoff_services.py`.
- Migration: `logistics/migrations/0014_courier_custody_handoff.py`.
- Focused tests: `logistics/tests/test_courier_custody_handoff.py`.
- Decision and verification status: LOG-773 in `LOGISTICS_DECISION_LOG.md` and `LOGISTICS_IMPLEMENTATION_STATUS.md`.


- Sequential next-leg eligibility and accepted-Assignment lineage guard: `logistics/pickup/lineage.py`, `logistics/missions/services.py`, `logistics/missions/dispatch.py`.
- LOG-773 PostgreSQL CI evidence: Logistics Validation run #74 (`46927264572`), 99 Logistics tests passed including handoff concurrency; Orders Logistics Focused Validation run #148 (`46927264482`) passed.



## 13. Repository branch reconciliation — 2026-12-02

**Canonical continuation branch: `main` (repository default branch).** The branch `fix/log-757-recovery-evidence-manifest` is a historical LOG-757 work branch and must not receive new commits or be merged again.

The GitHub comparison at this audit snapshot identified common ancestor `290d51bd4c7ac3663348563cda016310c51fc8b9`, current `main` HEAD `5b30693d72ad05cb7a04ff569f0f09d047af7ae3`, and historical fix-branch HEAD `cfaadb80d5b46ea56007bb6d7639c76b1dcc0c85`. The refs diverged (main 288 commits ahead; fix branch 11 commits ahead), but the fix branch's complete branch-only file comparison contained exactly eight paths; every path was inspected on both refs.

Reconciliation result:
- `logistics/migrations/0013_recovery_evidence_manifest.py`, `logistics/operations/admin.py`, and `logistics/operations/models.py` are byte-identical between the refs.
- `logistics/integrations/recovery.py` on main contains the later source-snapshot schema/hash checks, sibling error-stage/evidence consistency checks and neutral result code; the old branch lacks these hardening checks.
- `logistics/tests/test_assignment_closure.py` on main contains stronger exact Store/authorization/Shipment/Courier query-binding fixtures and immutable-manifest assertions; the old branch contains the earlier test form.
- The three changed documentation files on main contain the later LOG-757 acceptance evidence and subsequent project history. All LOG identifiers found in the old branch Roadmap (LOG-712/715 and LOG-720 through LOG-757) remain represented in the main Decision Log; no branch-only changed path or unique LOG identifier was found missing.

PR #1, [Fix LOG-757 full-manifest recovery audit and sibling Inbox replay](https://github.com/reza-bagheri66/LOGISTICS/pull/1), records merge commit `7c133280eb93d36e955db8f6b2a6f97c599f99f8` on main. Main subsequently received further source/test hardening and focused acceptance evidence. Do not cherry-pick the 11 old branch commits.

**Preservation:** the historical fix branch is intentionally left untouched as a recovery reference. The available GitHub connection does not expose a branch-delete operation; no force-update, deletion or destructive rewrite was performed. Continue all work only on `main`.