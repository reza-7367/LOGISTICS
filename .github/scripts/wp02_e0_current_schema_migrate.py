"""LOG-865 / WP-02-A E0, current schema: apply only the pinned closure.

Independent of the historical E0 (wp02_e0_migrate.py). The manifest beside this
file pins the targets and the exact ordered forward plan. The job fails if the
targets are no longer the heads of their apps, if Django's plan differs from the
manifest in content or order, or if the recorded history differs afterwards.
There is no fallback to migrating every app.

MigrationExecutor is used instead of ``manage.py migrate`` so that one pinned,
forward-only plan is applied and no post_migrate handler writes content types
or permissions.
"""
import json
import os
import sys
from pathlib import Path

EXPECTED_DATABASE = "test_pinmarket_wp02_current_disposable"
MANIFEST = Path(__file__).resolve().with_name("wp02_e0_current_schema_manifest.json")


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


def main():
    manifest = json.loads(MANIFEST.read_text())
    targets = [tuple(target) for target in manifest["targets"]]
    pinned = manifest["migrations"]
    if len(pinned) != manifest["migration_count"] or len(set(pinned)) != len(pinned):
        fail("Manifest count does not match its list of unique migrations")

    sys.path.insert(0, os.getcwd())
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FreshMarket.settings")

    import django

    django.setup()

    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    settings = connection.settings_dict
    if settings["HOST"] != "127.0.0.1" or settings["NAME"] != EXPECTED_DATABASE:
        fail("Connection settings do not point at the job-local disposable database")
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT current_database(), current_setting('server_version_num')::int / 10000"
        )
        database, major = cursor.fetchone()
    if database != EXPECTED_DATABASE or major != 18:
        fail(f"Unexpected server identity: database={database} major={major}")

    # Same preparation step as the migrate command (ensures PostGIS exists).
    connection.prepare_database()
    executor = MigrationExecutor(connection)
    executor.loader.check_consistent_history(connection)
    if executor.loader.applied_migrations:
        fail("Database already has migration history")

    # "Current schema" holds only while every target is the head of its app.
    for app_label, name in targets:
        leaves = executor.loader.graph.leaf_nodes(app_label)
        if leaves != [(app_label, name)]:
            fail(f"Target is no longer the head of {app_label}: heads={leaves}")

    plan = executor.migration_plan(targets)
    planned = [f"{migration.app_label}.{migration.name}" for migration, _ in plan]
    print(f"Migration plan ({len(planned)}):")
    for key in planned:
        print(f"  {key}")
    if any(backwards for _, backwards in plan):
        fail("Plan contains a backwards migration")
    if planned != pinned:
        missing = sorted(set(pinned) - set(planned))
        extra = sorted(set(planned) - set(pinned))
        fail(
            "Plan differs from the pinned manifest: "
            f"missing={missing} extra={extra} order_only={not missing and not extra}"
        )

    executor.migrate(targets, plan=plan)

    applied = sorted(
        f"{app}.{name}"
        for app, name in MigrationExecutor(connection).loader.applied_migrations
    )
    if applied != sorted(pinned):
        fail(f"Applied history differs from the pinned manifest: {applied}")

    output = Path(os.environ["E0_OUTPUT_DIR"])
    output.mkdir(parents=True, exist_ok=True)
    (output / "pinned-manifest.json").write_text(MANIFEST.read_text())
    print(f"Applied exactly {len(applied)} migrations (Django {django.get_version()}).")


if __name__ == "__main__":
    main()
