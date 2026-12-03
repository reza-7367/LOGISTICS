# Logistics V1 — Platform Baseline Evidence Audit

- Session: 04.14
- Date: 2026-11-30
- Repository / branch inspected: `reza-bagheri66/LOGISTICS` / `main`
- Scope: read-only repository configuration and CI evidence audit
- Status: **REPOSITORY BASELINE PARTIALLY ESTABLISHED — DEPLOYED/APPROVED RUNTIME BASELINE NOT VERIFIED**
- Safety: no code, dependency, environment, database, migration, CI workflow or deployment setting was changed or executed.

## 1. Executive result

The repository provides a credible **Django + PostgreSQL/PostGIS CI target**, but it does not yet establish the exact production or approved Logistics runtime. The distinction matters:

- Python 3.12 is explicitly selected by the inspected GitHub Actions workflows; no repository-level local Python pin was found.
- Django 6.1.3 and psycopg 3.3.8 are pinned in `requirements.txt`.
- Django settings configure the PostGIS backend.
- CI provisions PostgreSQL 18 with PostGIS 3.6.x and explicitly checks the PostGIS series in the Geo and Catalog test workflows.
- The Logistics architecture targets one `logistics` Django app inside the existing modular monolith. The current `INSTALLED_APPS` snapshot does not contain `logistics`; no Logistics app implementation is evidenced by this audit.
- No authoritative deployed runtime, database instance/version, hosting topology, process manager, worker/queue, transaction-isolation override or connection-pool configuration was established.

Therefore, PostgreSQL 18/PostGIS 3.6.x is a strong **CI reference target**, not yet a verified production baseline or authorization to implement physical Logistics design.

## 2. Evidence inventory

| Layer | Repository evidence | What it establishes | What it does not establish |
|---|---|---|---|
| Python | `.github/workflows/geo-tests.yml` and `.github/workflows/catalog-postgres-tests.yml` use `actions/setup-python@v5`, `python-version: "3.12"` | Python 3.12 is the CI interpreter for those workflows | Local developer interpreter, production interpreter, patch release or a repository-wide runtime pin |
| Django | `requirements.txt`: `Django==6.1.3` | Exact declared project dependency | Successful installation/runtime on every environment; the comment in `FreshMarket/settings.py` still says project generation used Django 6.1.2 and is historical/stale |
| PostgreSQL driver | `psycopg==3.3.8`, `psycopg-binary==3.3.8` | Declared psycopg v3 driver and binary distribution versions | Actual loaded driver in a deployed process or connection behavior under production load |
| Database engine | `FreshMarket/settings.py`: `django.contrib.gis.db.backends.postgis` | Current Django configuration selects the PostGIS backend | A live database connection or installed extension in a non-CI environment |
| Database defaults | `DB_NAME=pinmarket_local_dev`, `DB_USER=postgres`, `DB_HOST=localhost`, `DB_PORT=5432`; password from environment; `search_path=public` | Local-development defaults and environment-variable names | Production credentials, host, TLS, role model, schema layout or connection pool |
| CI database | Geo and Catalog PostgreSQL workflows use `postgis/postgis:18-3.6`; database is `pinmarket_ci` | PostgreSQL 18 + PostGIS 3.6 image is the current Django CI target | Production server version or deployment parity |
| Extension check | Geo and Catalog workflows run `CREATE EXTENSION IF NOT EXISTS postgis`, query `postgis_lib_version()` and reject versions outside 3.6.x | CI checks the PostGIS 3.6.x series rather than merely assuming it | Exact patch version in a persistent environment; CI run success is not asserted by source inspection |
| Native GIS libraries | CI installs GDAL, GEOS and PROJ development/runtime packages | GIS native prerequisites are installed in those CI jobs | Exact package versions or production OS/library parity |
| Django app topology | `FreshMarket/settings.py` lists `accounts`, `stores`, `orders`, `common`, `geo`, `catalog` and other current apps; no `logistics` entry | Existing host project is a Django modular monolith with GIS/Postgres integration | Logistics app is already implemented/installed |
| Logistics target topology | `LOGISTICS_V1_MODULAR_ARCHITECTURE.md` specifies one Django app named `logistics`, internally modular | Intended V1 code boundary | Permission to create the app, models, API or migrations |
| Web entry points | `manage.py`, `FreshMarket/wsgi.py`, `FreshMarket/asgi.py`; settings set `WSGI_APPLICATION` | WSGI and ASGI entry-point modules exist; WSGI setting is configured | Actual serving command, ASGI deployment, server/process manager, reverse proxy or production topology |
| Transactions | PostgreSQL backend and existing architecture/proof documents describe local transactions and database constraints | PostgreSQL is the expected integrity/concurrency engine | Chosen isolation override, row-lock strategy, transaction boundaries, timeout policy, pooler or proof of behavior |
| Background work | No Redis/Celery dependency in `requirements.txt`; Technical Baseline says these are not prerequisites for current approved domain model | No such dependency is declared in this dependency set | Whether an external queue/worker exists outside this repository; no worker topology is evidenced |
| Time | `TIME_ZONE='Asia/Tehran'`, `USE_TZ=True` | Current Django timezone configuration | Courier/device timezone policy, UTC storage/serialization conformance or cross-region operational rules |
| Deployment | No Dockerfile, Compose file, Procfile, runtime.txt, .python-version or deployment manifest found in the inspected repository tree | No repository-owned deployment descriptor was found in the inspected paths | Whether deployment is managed externally or what its actual shape is |

## 3. Important reconciliation: PostGIS documentation drift

The older `معماری/platform/Technical-Baseline-English.md` says PostGIS is a target and “not yet implemented”, while the current Django settings select the PostGIS backend and current Geo/Catalog CI workflows provision PostgreSQL 18 + PostGIS 3.6.x and execute PostGIS extension/version checks.

These statements describe different evidence levels and the older baseline is stale/incomplete for the current CI configuration. Session 04.14 records the stronger current repository facts but does **not** claim a verified persistent production database or infer that every spatial model/index has been migrated.

## 4. Current technical baseline — confidence labels

### Confirmed from repository declarations
- Django: **6.1.3** pinned.
- Python CI: **3.12** in inspected Django workflows.
- PostgreSQL/PostGIS Django backend: **configured**.
- CI database target: **PostgreSQL 18 + PostGIS 3.6.x**.
- psycopg v3: **3.3.8** pinned.
- GIS native prerequisites in CI: GDAL, GEOS, PROJ packages installed.
- Django project timezone: **Asia/Tehran**, `USE_TZ=True`.
- Intended Logistics topology: **one modular Django app named `logistics`**.

### Not verified / must not be assumed
- Production/local runtime Python and Django versions.
- Actual persistent database version, PostGIS extension version and enabled extensions.
- Production OS, hosting provider, network topology, TLS, proxy and process manager.
- ASGI server or whether requests are served only through WSGI.
- PostgreSQL isolation overrides, lock/timeout policy, connection pooler and connection limits.
- Worker, scheduler, queue, retry and dead-letter infrastructure.
- Backup/PITR, restore, monitoring, log/trace and incident procedures.
- Actual GIS native library versions outside CI.
- Logistics app installation, schema, migrations or deployed release.

## 5. Physical-design implications for Logistics

1. Keep PostgreSQL as the working target for physical design; do not design against SQLite.
2. Use PostgreSQL 18 / PostGIS 3.6.x as the **provisional CI compatibility target**, subject to platform-owner confirmation before a Physical Design Freeze.
3. Do not select isolation levels, row-lock patterns, advisory locks, constraints, outbox/inbox, worker queues, retry schedules or numeric timeouts from repository inference alone.
4. Existing operation-local worksheets (Sessions 04.11–04.12) remain the logical inputs. Translate them into physical mechanisms only after platform and transaction requirements are confirmed.
5. The intended implementation boundary remains one `logistics` Django app; no separate Django app per capability is justified by this audit.
6. Confirm the deployment and operational environment before deciding whether any external worker, queue, cache or provider integration is needed.
7. No implementation authorization follows from this baseline audit.

## 6. Exact evidence needed to promote the baseline

| Evidence request | Proposed source owner (to confirm) | Required artifact |
|---|---|---|
| Runtime release | Platform/deployment owner | Deployed image/build manifest or server inventory showing Python, Django dependency lock/build and OS |
| Database instance | Database/platform owner | Redacted `SELECT version()`, `SHOW server_version_num`, `SELECT extname, extversion FROM pg_extension`, relevant server settings and connection topology |
| Transaction behavior | Database/platform owner + application owner | Approved isolation level, lock/statement/idle-transaction timeouts, connection pooling and transaction management policy |
| Serving topology | Platform/deployment owner | WSGI/ASGI server command, worker count/type, proxy/TLS path, health checks and rollout model |
| Async execution | Platform owner + Logistics owner | Confirmation whether V1 requires background jobs; if yes, selected queue/worker/scheduler, delivery guarantees, retry and reconciliation behavior |
| Operations | SRE/platform owner | Backup/PITR and restore proof, monitoring/alerting, log/trace policy, capacity and incident ownership |
| Logistics host integration | Product/Platform + Logistics owner | Confirmation that the existing Django host is the approved deployment target for the `logistics` app |

Secrets, private keys, passwords and customer data must not be placed in the repository or pasted into architecture records. Redacted configuration and version outputs are sufficient.

## 7. Session 04.14 disposition

- Repository configuration audit: **COMPLETE**.
- Python/Django/psycopg declared versions: **CONFIRMED FROM REPOSITORY**.
- PostgreSQL 18 + PostGIS 3.6.x: **CONFIRMED AS CI TARGET ONLY**.
- Deployed/approved runtime and database: **NOT VERIFIED**.
- Transaction and connection policy: **NOT VERIFIED**.
- Serving/worker/deployment topology: **NOT VERIFIED**.
- Logistics Django app installed/implemented: **NOT EVIDENCED**.
- Physical Design Freeze: **NOT APPROVED**.
- Implementation Authorization: **NOT APPROVED**.
- No code, dependency, environment, database, migration, test, CI workflow or deployment setting was changed or executed.

**Next step:** obtain the redacted platform/database owner evidence listed in §6, then update the baseline from observed facts and only then bind physical operation designs to actual transaction, locking and worker mechanisms.
