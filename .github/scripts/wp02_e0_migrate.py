"""LOG-859 / WP-02-A E0: apply only the migration closure of two targets.

The plan is compared with a pinned list before anything is applied, and the
recorded history is compared with the same list afterwards. Any difference
fails the job. There is no fallback to migrating every app.

MigrationExecutor is used instead of ``manage.py migrate`` so that one pinned,
forward-only plan is applied and no post_migrate handler writes content types
or permissions.
"""
import json
import os
import sys
from pathlib import Path

EXPECTED_DATABASE = "test_pinmarket_wp02_disposable"

# cart.0001 creates cart_cartitem; orders.0001 creates orders_vendororder and
# orders_orderitem. Their dependencies supply the referenced stores tables.
TARGETS = [("cart", "0001_initial"), ("orders", "0001_initial")]

EXPECTED_PLAN = {
    ("contenttypes", "0001_initial"),
    ("contenttypes", "0002_remove_content_type_name"),
    ("auth", "0001_initial"),
    ("auth", "0002_alter_permission_name_max_length"),
    ("auth", "0003_alter_user_email_max_length"),
    ("auth", "0004_alter_user_username_opts"),
    ("auth", "0005_alter_user_last_login_null"),
    ("auth", "0006_require_contenttypes_0002"),
    ("auth", "0007_alter_validators_add_error_messages"),
    ("auth", "0008_alter_user_username_max_length"),
    ("auth", "0009_alter_user_last_name_max_length"),
    ("auth", "0010_alter_group_name_max_length"),
    ("auth", "0011_update_proxy_permissions"),
    ("auth", "0012_alter_user_first_name_max_length"),
    ("accounts", "0001_initial"),
    ("stores", "0001_initial"),
    ("cart", "0001_initial"),
    ("orders", "0001_initial"),
}


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


def main():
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

    plan = executor.migration_plan(TARGETS)
    planned = [(migration.app_label, migration.name) for migration, _ in plan]
    print("Migration plan:")
    for app_label, name in planned:
        print(f"  {app_label}.{name}")
    if any(backwards for _, backwards in plan):
        fail("Plan contains a backwards migration")
    if len(planned) != len(EXPECTED_PLAN) or set(planned) != EXPECTED_PLAN:
        missing = sorted(EXPECTED_PLAN - set(planned))
        extra = sorted(set(planned) - EXPECTED_PLAN)
        fail(f"Plan differs from the pinned closure: missing={missing} extra={extra}")

    executor.migrate(TARGETS, plan=plan)

    applied = set(MigrationExecutor(connection).loader.applied_migrations)
    if applied != EXPECTED_PLAN:
        fail(f"Applied history differs from the pinned closure: {sorted(applied)}")

    output = Path(os.environ["E0_OUTPUT_DIR"])
    output.mkdir(parents=True, exist_ok=True)
    (output / "applied-migrations.json").write_text(
        json.dumps([f"{app}.{name}" for app, name in planned], indent=2) + "\n"
    )
    print(f"Applied exactly {len(applied)} migrations.")


if __name__ == "__main__":
    main()
