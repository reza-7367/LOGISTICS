# LOG-901 Run #4 — Harness correction package

**Date:** 2026-12-12  
**Base:** `main` at `83edbd5f4b945a62895524bddb75a68236a273f8`  
**Working branch:** `cloud/log-901-admin-log-harness-fix`  
**Merged:** [PR #38](https://github.com/reza-7367/LOGISTICS/pull/38), commit `68d4ca753d87c9cb081e7ee96a8259da942e78ca`  
**Scope:** disposable CI harness and manual-only workflow only.

## 1. Why the support migration is needed

Run #4 proved that the signed-cookie session correction works: the authenticated request reached Django's real `ModelAdmin._delete_view`. Django 6.1 calls `log_deletions()` before `delete_model()`; the former writes `django_admin_log`, so the request failed before the Collector performed any DELETE. The 51-migration A4 application schema intentionally omits the optional `django.contrib.admin` migration.

The official Django 6.1.3 `admin.0001_initial` migration has exactly one operation: `CreateModel(LogEntry)`, with `db_table="django_admin_log"`. Its swappable-user and ContentTypes dependencies are already present in the pinned A4 closure (`accounts.0001_initial` and `contenttypes.0001_initial`). The subsequent Django 6.1.3 migrations `admin.0002_logentry_remove_auto_add` and `admin.0003_logentry_add_action_flag_choices` are explicitly marked as having no database changes; they alter only migration/model field state, so they are intentionally not applied for this table-only harness support.

References:
- [Django 6.1 admin.0001_initial](https://github.com/django/django/blob/6.1.3/django/contrib/admin/migrations/0001_initial.py)
- [Django 6.1 ModelAdmin delete view](https://github.com/django/django/blob/6.1.3/django/contrib/admin/options.py)
- [Django 6.1 Collector deletion implementation](https://github.com/django/django/blob/6.1.3/django/db/models/deletion.py)

## 2. Isolated support migration

A new `provision-admin-log` Harness command runs after the exact A4 51-migration step and before fixture creation. It is fail-closed and:

1. Requires the exact job-local database name and `PGHOST=127.0.0.1`.
2. Revalidates the A4 manifest digest and requires applied migration history to equal exactly the pinned 51 entries.
3. Requires every dependency of `admin.0001_initial` to already be applied.
4. Requires the forward migration plan to contain exactly one migration: `admin.0001_initial`.
5. Requires that migration to contain exactly one `CreateModel(LogEntry)` operation targeting `django_admin_log`.
6. Applies it with `MigrationExecutor`, without invoking the management command's post-migrate signal path.
7. Compares database table names before and after and accepts only one new table: `django_admin_log`; no table may be removed.
8. Requires final migration history to equal the pinned 51 A4 migrations plus `admin.0001_initial`.

The A4 manifest, its SHA-256, its 51 application migration entries, application code, models, production settings, and production migrations remain unchanged. The support table exists only in the job-local disposable database. A JSON evidence file records the migration plan, dependency check, history and table delta. The finalizer independently requires that artifact to report the exact single support migration, the 51-entry application baseline, the one-table delta, and no removed tables before it can accept the overall experiment.

## 3. Collector DELETE observer correction

Run #4 did **not** reach the Collector: the exception occurred in `log_deletions()`, which precedes `delete_model()`. Therefore Run #4 provides no empirical evidence about the previous observer predicate.

The observer has nevertheless been made robust to both Collector execution paths. Django's Collector may issue a fast-delete queryset whose DELETE parameters contain the Store FK rather than the Membership primary key. The observer now:

- identifies a DELETE whose target table is `stores_storemembership`, without requiring the Membership ID to appear in bound parameters;
- requires the executed statement's rowcount to be exactly one;
- verifies, on the same connection and transaction, that the exact expected OWNER Membership ID is no longer visible;
- asserts that the real StoreAdmin delete request still holds its outer atomic transaction at the pause point;
- only then emits the barrier event and waits for the independent membership-service worker.

The fixture precondition now also explicitly requires the StoreMembership table to be empty before creating its one OWNER row. The observer remains fail-closed: unexpected rowcounts, a still-visible OWNER row, or a missing atomic transaction stop the experiment rather than creating a misleading schedule.

## 4. Workflow order

The manual-only, main-only workflow now runs:

1. baseline guard, Python/dependency setup, compile and bootstrap smoke check;
2. disposable PostgreSQL preflight and lock logging setup;
3. exact pinned A4 51-migration schema;
4. isolated `admin.0001_initial` support migration with strict schema-delta proof;
5. the unchanged real StoreAdmin + real `add_store_member` concurrency schedule;
6. server-log finalization and artifact checksums.

No application code, model, migration, production setting, workflow trigger, database target, or real service behavior was changed.

## 5. Verification boundary and authorization

This is a source/documentation correction only. During preparation:
- no test or `py_compile` was run;
- no Django command was run;
- no SQL or database operation was run;
- no workflow was dispatched or rerun;
- no production or staging system was accessed.

The fourth-run authorization remains consumed. This branch/PR does **not** authorize a fifth runtime attempt. A fresh explicit owner approval is required before any future workflow dispatch.

Current research disposition remains:
- C3: **OPEN / NOT CLASSIFIED**;
- C4/S.3: **DEFERRED** pending C3 classification;
- Physical Design Freeze: **NO**;
- Global Implementation Authorization: **NO-GO** outside separately approved narrow slices.
