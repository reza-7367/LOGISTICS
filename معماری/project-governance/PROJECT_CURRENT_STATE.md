# PinMarket — Current Project State

> **Purpose:** This is the rolling entry point for continuing work across new ChatGPT conversations. It is a concise status snapshot, not a replacement for domain architecture documents, decision logs, or the Git history.
>
> **Freshness rule:** At the beginning of every new conversation, fetch the current default branch and latest commit from GitHub, then compare this file with the actual repository. The live repository and latest evidence take precedence over this snapshot. Update this file after every material milestone.

## 1. Repository baseline

- Repository: `reza-bagheri66/pinmarket-product`
- Local checkout: `~/Desktop/pinmarket-product`
- Main branch: `main`
- Baseline reviewed before this file was created:
  - Commit: `81ab4d51b31df0be75e536ee719894eefc1d92a8`
  - Date: 2026-11-24
  - Message: `docs(logistics): consolidate design closure and stage five gate`
- At the last local check reported on 2026-11-25, the working tree was clean and local `main` matched `origin/main` at that baseline commit. Creating this document advances the remote branch; the local checkout must be fast-forwarded before further local work.
- This document was prepared from the GitHub repository state at the baseline commit. Always verify the current HEAD rather than treating the baseline SHA above as permanently current.

## 2. How to resume work

At the start of every new conversation:

1. Read this file first.
2. Fetch the current default branch, latest commit metadata and recent commit changes from GitHub.
3. Check whether this file is stale relative to the latest commits; inspect changed files and update the working understanding.
4. Read the relevant domain documents listed below, including their current roadmaps, decision logs, data models and integration contracts.
5. Identify the last completed task, unresolved gates, and the next safe action. Do not repeat completed work without a technical reason.
6. Before local execution, ask the user to verify the local checkout only when local HEAD, working tree, database state or installed dependencies materially affect the next step.

Do not infer that a documented design has been implemented. Distinguish **designed**, **approved**, **implemented**, **locally tested**, and **production-ready** states.

## 3. Architecture document map

Read the documents relevant to the current task; do not rely on this list as exhaustive.

### Cross-project architecture
- `README.md`
- `WORKING_AGREEMENT.md`
- `Technical-Baseline-English.md`
- `DECISION_LOG_EN_final.md`
- `ARCHITECTURE_RECONCILIATION_v3.2.md`
- `ARCHITECTURE_DECISION_QUEUE_v1.md`

### Logistics — mandatory reading when work touches logistics or cross-domain contracts
- `LOGISTICS_ARCHITECTURE.md`
- `LOGISTICS_DATA_MODEL.md`
- `LOGISTICS_INTEGRATION_CONTRACTS.md`
- `LOGISTICS_DECISION_LOG.md`
- `LOGISTICS_ARCHITECTURE_ROADMAP.md`
- `LOGISTICS_RESUME_CHECKPOINT_2026-11-26.md`

### Other domain architecture
- Inventory: `INVENTORY_ARCHITECTURE.md`, `INVENTORY_DATA_MODEL.md`, `INVENTORY_INTEGRATION_CONTRACTS.md`, `INVENTORY_DECISION_LOG.md`, `INVENTORY_ROADMAP.md`, `INVENTORY_MIGRATION_AND_IMPLEMENTATION_PLAN.md`
- Procurement: `PROCUREMENT_ARCHITECTURE.md`, `PROCUREMENT_DATA_MODEL.md`, `PROCUREMENT_INTEGRATION_CONTRACTS.md`, `PROCUREMENT_DECISION_LOG.md`, `PROCUREMENT_ROADMAP.md`
- B2B Commerce: `B2B_COMMERCE_ARCHITECTURE.md`, `B2B_COMMERCE_DATA_MODEL.md`, `B2B_COMMERCE_INTEGRATION_CONTRACTS.md`, `B2B_COMMERCE_DECISION_LOG.md`, `B2B_COMMERCE_ROADMAP.md`
- Geo: `README_GEO.md`, `GEO_ARCHITECTURE_PHASE0_v1.md`, `GEO_DECISION_RECORD_v1.md`, `GEO_INTEGRATION_NOTES_v1.md`
- Catalog and security: inspect the current Catalog implementation/status, governance, signed-operation, PostgreSQL privilege-boundary, key-lifecycle and replay-proof documents as relevant.

The actual repository tree may contain newer or additional documents. Discover them from GitHub.

## 4. Current architecture status at the reviewed baseline

### Logistics
- The modular-monolith domain boundaries, logical data model/lifecycle, semantic integration contracts and conceptual dispatch/routing design for Stages 1–4 are consolidated to the level required to approach the Stage 5 implementation gate.
- Stage 5 (Logistics core implementation) has **not started**.
- Stage 2 physical ERD, final FK/index/constraint design and migrations remain outstanding.
- Stage 3 executable OpenAPI artifacts, endpoint-level permission mapping, adapters and contract tests remain outstanding.
- Stage 4 Iran-specific routing benchmark, pilot rates and operational parameters remain outstanding.
- Stages 6–8 (cross-domain implementation, courier/backoffice implementation, hardening/operations) remain unimplemented.
- Security/API freeze is not complete in every detail; DTO baselines and threat-model work do not mean a production API is implemented.
- Initial read-only local checkout/environment and migration audit was completed and reported on 2026-11-26. Reported baseline: Python 3.14.4, Django 6.1.3, PostgreSQL 18.6, PostGIS 3.6.2; Accounts migrations through 0005, Orders through 0005 and Stores through 0016 were applied; common has no migrations. No Logistics app or Logistics migration existed.
- Before resuming Logistics after Geo extraction, re-confirm local root, branch, HEAD, working tree and migration state, then reconcile the physical design against the current schema. Do not begin Logistics implementation before the Physical ERD and migration dependency graph are approved.

### Inventory / Warehouse
- A planning baseline and companion architecture documents exist; the roadmap describes logical design work across stages 1–9.
- The roadmap still marks domain/contract freeze as in progress and legacy migration/cutover as not started.
- Physical ERD, exact precision/uniqueness/FK/authorization decisions, repository reconciliation, implementation and cutover gates must be verified in the current roadmap before implementation.
- Inventory is a separate data-owning domain. Logistics must not directly mutate Inventory balances or movements.

### Procurement
- Architecture design is in progress.
- Domain, data model, integration, policy/compliance and repository-readiness stages are documented; do not assume they are all frozen or implemented.
- Check the Procurement roadmap and decision log before making cross-domain decisions.

### B2B Commerce / Wholesale
- Architecture and roadmap documents exist for Direct Trade and Procurement-supported Trade, including later wholesale/procurement/supply-chain stages.
- Repository reconciliation and legacy Catalog/Commerce and order-lifecycle acceptance gates remain explicit prerequisites in the roadmap.
- Do not infer that B2B workflows are implemented merely because their architecture is documented.

### Geo / Location
- Geo architecture and integration documents exist. The decision record documents PostGIS-based nearby selection and related prior implementation evidence, while also listing open work such as store-list ranking, rate limiting, larger-scale performance and road-routing.
- Treat statuses in Geo documents according to their stated evidence and branch context; do not convert historical CI evidence into a claim that a test was run in the current local session.
- Preserve existing Geo data and the existing `pinmarket-geo-pg` Docker container. Do not stop, remove, reset or repurpose it.

### Catalog / Product and security
- The repository contains substantial Catalog governance, identity/revision, signed-operation and PostgreSQL privilege-boundary design and implementation artifacts.
- Consult `CATALOG_IMPLEMENTATION_STATUS.md` and the current relevant security/proof documents for exact progress. Do not infer proof completion or production readiness from design documents or historical CI results.

## 5. Last locally reported verification (2026-11-25)

These are user-reported results from the local environment at the time; they are not a promise that the environment has not changed since.

- Django: `python manage.py check` passed.
- Migration drift: `python manage.py makemigrations --check --dry-run` reported no changes.
- Django suite: 793 tests passed using the project test suite excluding the `perf` tag; test database retained.
- Standalone Python tests:
  `python -m unittest -v devtools.ed25519_envelope_proof.test_codec devtools.ed25519_envelope_proof.test_payloads`
  — 28 tests passed.
- Dedicated development database: `pinmarket_product_local_dev`.
- Dedicated role: `pinmarket_product_dev`.
- Last verification reported 93 applied migration records, 79 public tables and PostGIS 3.6.2.
- PostgreSQL local cluster: PostgreSQL 18.6.
- `pgsodium` was absent from `pg_available_extensions` on the local cluster at the last check.

Do not rerun long suites without a reason. Do not claim a test passed unless it was actually run and its result was observed.

## 6. Current active task — standalone Geo extraction

The active task is to make shared geospatial infrastructure a coherent Django app named geo before returning to Logistics Physical Design.

Confirmed baseline:
- No geo app currently exists in the project root or INSTALLED_APPS.
- Existing geospatial code is distributed across common and stores; common must remain independent and must not be moved wholesale.
- This is an extraction/refactoring task, not a rewrite of geospatial behavior. Preserve existing migrations and data; do not rewrite historical migration files.
- Domain ownership remains unchanged: Accounts/UserAddress, Stores/Store and commercial delivery policy, Orders historical snapshots, Logistics/Facility. These domains consume Geo contracts.
- Keep the extraction bounded. Do not expand into road-routing integration, broad map redesign, performance projects or Logistics implementation.

Next safe actions:
1. Reconfirm local git status and preserve all unrelated Catalog changes/backups.
2. Inspect the exact current import graph and tests before moving or wrapping any module.
3. Define the minimal Geo public API and package boundaries.
4. Implement incrementally with compatibility imports/adapters where required; validate every scripted edit and abort on structural mismatch.
5. Run manage.py check, migration drift check and targeted PostgreSQL/PostGIS tests; report exact observed results.
6. Once Geo extraction is accepted, resume Logistics at the Physical Design checkpoint in LOGISTICS_RESUME_CHECKPOINT_2026-11-26.md.

Docker is not an active priority and must not become a prerequisite for this work.

## 7. Non-negotiable collaboration and safety rules

- No GitHub Actions or CI runs.
- No commit or push without the user's explicit authorization. A request to edit a GitHub file is not blanket permission for unrelated commits.
- Do not delete, reset, overwrite or migrate existing databases, roles, data or unrelated containers.
- Never reverse applied migrations without explicit authorization and a reviewed recovery plan.
- Never run disposable/destructive proof SQL against development or production databases.
- Do not request passwords, private keys or other secrets in chat; keep secret entry local and hidden.
- Before editing files, inspect their current contents and validate expected structure; abort without changes if preconditions fail.
- Keep backups; do not delete them.
- Run relevant checks and tests locally after material code changes. Report what was actually run, what passed, what failed and what remains untested.
- Prefer minimal explanation, grouped copy/paste commands and steady progress without sacrificing correctness or security.
- Make ordinary reversible technical decisions independently; ask the user only when a genuine high-risk choice or local-only action requires them.
- Preserve domain ownership and explicit integration contracts across Catalog, Commerce, Inventory, Procurement, Logistics, Geo, Orders and Finance.

## 8. Updating this file

After every material milestone, update this file with:
- the current branch and commit reference (as observed at that time);
- what changed and the evidence supporting the change;
- domain/stage status changes;
- tests actually run and their exact outcomes;
- unresolved risks/gates;
- the next recommended action.

Keep this document concise. Put detailed decisions, schemas, contracts and stage-specific plans in their dedicated domain documents and link/reference them here.
