"""LOG-874 / O1-A5: apply only the pinned 47-migration closure to the A5 template database.

Independent copy of the E1 provisioning logic (E1 files stay untouched). The manifest
is the same pinned file used by E0/E1; its SHA-256 is pinned by the workflow
(A5_MANIFEST_SHA256). Fails closed on a hash mismatch, non-head targets, a manifest that
is not a topological order of the migration graph, a plan that differs from the
manifest, or recorded history that differs afterwards. Migrations are applied once, to
the template only; schedule databases are physical copies of it.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

EXPECTED_DATABASE = "test_pinmarket_wp02_o1_a5_template"
MANIFEST = Path(os.environ["A5_MANIFEST_PATH"])


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


def main():
    raw = MANIFEST.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != os.environ["A5_MANIFEST_SHA256"]:
        fail(f"Manifest SHA-256 {digest} differs from the pinned value")
    manifest = json.loads(raw)
    targets = [tuple(target) for target in manifest["targets"]]
    pinned = manifest["migrations"]
    if manifest["migration_count"] != 47 or len(pinned) != 47 or len(set(pinned)) != 47:
        fail("Manifest must list exactly 47 unique migrations")

    sys.path.insert(0, os.getcwd())
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FreshMarket.settings")

    import django

    django.setup()

    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    settings = connection.settings_dict
    if settings["HOST"] != "127.0.0.1" or settings["NAME"] != EXPECTED_DATABASE:
        fail("Connection settings do not point at the job-local A5 template database")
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
        fail("Template database already has migration history")

    for app_label, name in targets:
        leaves = executor.loader.graph.leaf_nodes(app_label)
        if leaves != [(app_label, name)]:
            fail(f"Target is no longer the head of {app_label}: heads={leaves}")

    graph = executor.loader.graph
    position = {key: index for index, key in enumerate(pinned)}
    for key in pinned:
        app_label, name = key.split(".", 1)
        node = graph.node_map.get((app_label, name))
        if node is None:
            fail(f"Pinned migration is not in the migration graph: {key}")
        for parent in node.parents:
            parent_key = f"{parent.key[0]}.{parent.key[1]}"
            if parent_key not in position:
                fail(f"Parent of {key} is outside the manifest: {parent_key}")
            if position[parent_key] >= position[key]:
                fail(f"Manifest order violates the DAG: {parent_key} must precede {key}")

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

    output = Path(os.environ["A5_OUTPUT_DIR"])
    output.mkdir(parents=True, exist_ok=True)
    (output / "pinned-manifest.json").write_bytes(raw)
    print(f"manifest_sha256={digest}")
    print(f"Applied exactly {len(applied)} migrations (Django {django.get_version()}).")


if __name__ == "__main__":
    main()
