"""LOG-886 / A4: apply the exact A4 schema on a fresh disposable database.

The original 47-migration LOG-865 manifest remains unchanged. A4 needs four
additional Accounts migrations because real Checkout reads UserAddress.location,
which is a GeneratedField added by accounts.0004. This separate 51-migration
manifest preserves the base closure and adds accounts.0002..0005 explicitly.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

EXPECTED_DATABASE = "test_pinmarket_wp02_e1_disposable"
MANIFEST = Path(os.environ["A4_MANIFEST_PATH"])
BASE_MANIFEST = Path(os.environ["E1_MANIFEST_PATH"])


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


def main():
    raw = MANIFEST.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != os.environ["A4_MANIFEST_SHA256"]:
        fail(f"A4 manifest SHA-256 {digest} differs from the pinned value")
    base_raw = BASE_MANIFEST.read_bytes()
    base_digest = hashlib.sha256(base_raw).hexdigest()
    if base_digest != os.environ["E1_MANIFEST_SHA256"]:
        fail(f"Base 47-migration manifest SHA-256 {base_digest} differs from its pin")

    manifest = json.loads(raw)
    base = json.loads(base_raw)
    targets = [tuple(target) for target in manifest["targets"]]
    pinned = manifest["migrations"]
    base_pinned = base["migrations"]
    if manifest["migration_count"] != 51 or len(pinned) != 51 or len(set(pinned)) != 51:
        fail("A4 manifest must list exactly 51 unique migrations")
    if manifest["base_migration_count"] != 47 or pinned[:47] != base_pinned:
        fail("A4 manifest must preserve the exact unchanged 47-migration base prefix")
    expected_accounts_tail = [
        "accounts.0002_alter_useraddress_postal_code",
        "accounts.0003_useraddress_latitude_longitude",
        "accounts.0004_useraddress_location_generated",
        "accounts.0005_useraddress_coordinates_check_not_valid",
    ]
    if pinned[47:] != expected_accounts_tail:
        fail(f"A4 Accounts migration extension differs from the approved list: {pinned[47:]}")

    sys.path.insert(0, os.getcwd())
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FreshMarket.settings")
    import django
    django.setup()

    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    settings = connection.settings_dict
    if settings["HOST"] != "127.0.0.1" or settings["NAME"] != EXPECTED_DATABASE:
        fail("Connection settings do not point at the job-local A4 disposable database")
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT current_database(), current_setting('server_version_num')::int / 10000"
        )
        database, major = cursor.fetchone()
    if database != EXPECTED_DATABASE or major != 18:
        fail(f"Unexpected server identity: database={database} major={major}")

    connection.prepare_database()
    executor = MigrationExecutor(connection)
    executor.loader.check_consistent_history(connection)
    if executor.loader.applied_migrations:
        fail("Database already has migration history")

    graph = executor.loader.graph
    for app_label, name in targets:
        leaves = graph.leaf_nodes(app_label)
        if leaves != [(app_label, name)]:
            fail(f"Target is no longer the head of {app_label}: heads={leaves}")

    position = {key: index for index, key in enumerate(pinned)}
    for key in pinned:
        app_label, name = key.split(".", 1)
        node = graph.node_map.get((app_label, name))
        if node is None:
            fail(f"Pinned migration is not in the migration graph: {key}")
        for parent in node.parents:
            parent_key = f"{parent.key[0]}.{parent.key[1]}"
            if parent_key not in position:
                fail(f"Parent of {key} is outside the A4 manifest: {parent_key}")
            if position[parent_key] >= position[key]:
                fail(f"A4 manifest order violates the DAG: {parent_key} before {key}")

    plan = executor.migration_plan(targets)
    planned = [f"{migration.app_label}.{migration.name}" for migration, _ in plan]
    print(f"A4 migration plan ({len(planned)}):")
    for key in planned:
        print(f"  {key}")
    if any(backwards for _, backwards in plan):
        fail("A4 plan contains a backwards migration")
    if planned != pinned:
        missing = sorted(set(pinned) - set(planned))
        extra = sorted(set(planned) - set(pinned))
        fail(
            "A4 plan differs from its pinned manifest: "
            f"missing={missing} extra={extra} order_only={not missing and not extra}"
        )

    executor.migrate(targets, plan=plan)
    applied = sorted(
        f"{app}.{name}"
        for app, name in MigrationExecutor(connection).loader.applied_migrations
    )
    if applied != sorted(pinned):
        fail(f"Applied A4 history differs from the pinned manifest: {applied}")

    output = Path(os.environ["A4_OUTPUT_DIR"])
    output.mkdir(parents=True, exist_ok=True)
    (output / "a4-schema-manifest.json").write_bytes(raw)
    print(f"base_manifest_sha256={base_digest}")
    print(f"a4_manifest_sha256={digest}")
    print(f"Applied exactly {len(applied)} A4 migrations (Django {django.get_version()}).")


if __name__ == "__main__":
    main()
