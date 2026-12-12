#!/usr/bin/env python3
"""LOG-901 C3/S.2: real StoreAdmin deletion vs add_store_member on disposable PostgreSQL."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import threading
import time
import traceback
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FreshMarket.settings")

import django
django.setup()

from django.contrib import admin
from django.contrib.admin.utils import NestedObjects, get_deleted_objects
from django.contrib.auth import get_user_model
from django.db import DEFAULT_DB_ALIAS, close_old_connections, connection
from django.test import Client, RequestFactory, override_settings
from django.urls import reverse

from stores.models import Store, StoreMembership, Vendor
from stores.services import add_store_member

EXPECTED_DB = "test_pinmarket_wp02_e1_disposable"

OUT = Path(os.environ.get("LOG901_OUTPUT_DIR", "log901-output"))
OUT.mkdir(parents=True, exist_ok=True)
LOCK = threading.Lock()
EVENTS: list[dict] = []
SQL: list[dict] = []
SNAPSHOTS: list[dict] = []
membership_deleted = threading.Event()
release_admin = threading.Event()
store_locked = threading.Event()
membership_attempted = threading.Event()
admin_done = threading.Event()
member_done = threading.Event()
admin_state: dict = {}
member_state: dict = {}
pids: dict[str, int] = {}
fixture: dict = {}


def event(name: str, **fields):
    item = {"monotonic": round(time.monotonic(), 6), "event": name, **fields}
    with LOCK:
        EVENTS.append(item)


def record_sql(worker: str, sql: str, params, rowcount=None):
    with LOCK:
        SQL.append({
            "worker": worker,
            "sql": sql,
            "parameter_types": [type(x).__name__ for x in (params or [])],
            "parameters": "<redacted>",
            "rowcount": rowcount,
            "monotonic": round(time.monotonic(), 6),
        })


def db_identity():
    with connection.cursor() as cur:
        cur.execute(
            "SELECT current_database(), current_setting('server_version_num')::int, "
            "current_setting('transaction_isolation'), pg_backend_pid()"
        )
        return cur.fetchone()


def provision_admin_log():
    """Apply only Django's official admin LogEntry migration to the disposable DB."""
    from django.db.migrations.executor import MigrationExecutor

    if (
        db_identity()[0] != EXPECTED_DB
        or os.environ.get("PGHOST") != "127.0.0.1"
        or connection.settings_dict.get("HOST") != "127.0.0.1"
    ):
        fail("Refusing admin support migration: unexpected DB name or non-job-local PostgreSQL host")

    manifest_path = Path(os.environ["A4_MANIFEST_PATH"])
    manifest_raw = manifest_path.read_bytes()
    manifest_digest = hashlib.sha256(manifest_raw).hexdigest()
    if manifest_digest != os.environ["A4_MANIFEST_SHA256"]:
        fail("A4 manifest digest changed before admin support migration")
    manifest = json.loads(manifest_raw)
    pinned = manifest.get("migrations", [])
    if manifest.get("migration_count") != 51 or len(pinned) != 51 or len(set(pinned)) != 51:
        fail("Admin support migration requires the exact pinned 51-migration A4 manifest")

    executor = MigrationExecutor(connection)
    executor.loader.check_consistent_history(connection)
    applied_before = {
        f"{app}.{name}" for app, name in executor.loader.applied_migrations
    }
    if applied_before != set(pinned):
        fail(
            "Refusing admin support migration because applied history is not exactly "
            f"the 51 pinned A4 migrations: missing={sorted(set(pinned) - applied_before)} "
            f"extra={sorted(applied_before - set(pinned))}"
        )

    target = ("admin", "0001_initial")
    migration = executor.loader.disk_migrations.get(target)
    if migration is None:
        fail("Django admin.0001_initial is not present in the installed migration graph")
    if target in executor.loader.applied_migrations:
        fail("Admin support migration is already recorded; expected a fresh disposable database")

    dependency_plan = executor.loader.graph.forwards_plan(target)
    missing_dependencies = [
        f"{app}.{name}"
        for app, name in dependency_plan
        if (app, name) != target and f"{app}.{name}" not in applied_before
    ]
    if missing_dependencies:
        fail(f"Admin support migration dependencies are not in the pinned A4 history: {missing_dependencies}")

    plan = executor.migration_plan([target])
    planned = [f"{item.app_label}.{item.name}" for item, backwards in plan]
    if any(backwards for _, backwards in plan) or planned != ["admin.0001_initial"]:
        fail(f"Admin support migration plan must be exactly admin.0001_initial; got {planned}")

    if len(migration.operations) != 1:
        fail("Django admin.0001_initial operation count changed; refusing unreviewed schema effects")
    operation = migration.operations[0]
    if (
        operation.__class__.__name__ != "CreateModel"
        or getattr(operation, "name", None) != "LogEntry"
        or getattr(operation, "options", {}).get("db_table") != "django_admin_log"
    ):
        fail("Django admin.0001_initial no longer creates only the expected django_admin_log model")

    before_tables = set(connection.introspection.table_names())
    if "django_admin_log" in before_tables:
        fail("django_admin_log already exists before the harness support migration")

    executor.migrate([target], plan=plan)

    after_tables = set(connection.introspection.table_names())
    added_tables = sorted(after_tables - before_tables)
    removed_tables = sorted(before_tables - after_tables)
    if added_tables != ["django_admin_log"] or removed_tables:
        fail(
            "Admin support migration changed an unexpected table set: "
            f"added={added_tables} removed={removed_tables}"
        )

    applied_after = {
        f"{app}.{name}"
        for app, name in MigrationExecutor(connection).loader.applied_migrations
    }
    expected_after = set(pinned) | {"admin.0001_initial"}
    if applied_after != expected_after:
        fail(
            "Migration history after admin support differs from 51 A4 + admin.0001_initial: "
            f"missing={sorted(expected_after - applied_after)} "
            f"extra={sorted(applied_after - expected_after)}"
        )

    result = {
        "status": "passed",
        "database": EXPECTED_DB,
        "a4_application_migration_count": len(pinned),
        "a4_manifest_sha256": manifest_digest,
        "support_migration": "admin.0001_initial",
        "support_migration_operation": "CreateModel LogEntry",
        "support_table": "django_admin_log",
        "dependency_plan_missing": missing_dependencies,
        "migration_plan": planned,
        "added_tables": added_tables,
        "removed_tables": removed_tables,
        "application_schema_migration_count_unchanged": len(pinned),
        "migration_history_after": sorted(applied_after),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "admin-support-migration.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(json.dumps(result, indent=2))


def fail(message: str):
    raise RuntimeError(message)


def exception_sqlstate(exc):
    cause = getattr(exc, "__cause__", None) or exc
    return getattr(cause, "sqlstate", None) or getattr(cause, "pgcode", None)


def make_fixture():
    User = get_user_model()
    if (
        db_identity()[0] != EXPECTED_DB
        or os.environ.get("PGHOST") != "127.0.0.1"
        or connection.settings_dict.get("HOST") != "127.0.0.1"
    ):
        fail("Refusing to write: unexpected DB name or non-job-local PostgreSQL host")
    if (
        User.objects.exists()
        or Store.objects.exists()
        or StoreMembership.objects.exists()
        or Vendor.objects.exists()
    ):
        fail("Refusing to write: expected empty User, Store, StoreMembership and Vendor tables before setup")

    admin_user = User.objects.create_superuser(
        mobile="+989120000099", password="ci-only-password"
    )
    owner = User.objects.create_user(
        mobile="+989120000001", password="ci-only-password", is_active=True
    )
    target = User.objects.create_user(
        mobile="+989120000002", password="ci-only-password", is_active=True
    )
    vendor = Vendor.objects.create(user=owner, name="LOG901 disposable vendor", is_active=True)
    store = Store.objects.create(
        vendor=vendor,
        name="LOG901 disposable store",
        slug="log901-disposable-store",
        neighborhood="LOG901",
        address="Disposable CI fixture only",
        phone_number="09120000001",
    )
    membership = StoreMembership.objects.create(
        store=store, user=owner, role=StoreMembership.Role.OWNER, is_active=True
    )
    fixture.update({
        "admin_user_id": admin_user.pk,
        "owner_user_id": owner.pk,
        "target_user_id": target.pk,
        "vendor_id": vendor.pk,
        "store_id": store.pk,
        "owner_membership_id": membership.pk,
        "target_mobile": target.mobile,
    })
    return admin_user, owner, target, store, membership


def collector_preflight(request, store):
    deleted, model_count, perms_needed, protected = get_deleted_objects(
        [store], request, admin.site
    )
    collector = NestedObjects(using=DEFAULT_DB_ALIAS)
    collector.collect([store])
    data_counts = {
        model._meta.label: len(objects)
        for model, objects in collector.data.items()
    }
    fast_delete_counts = []
    for queryset in collector.fast_deletes:
        fast_delete_counts.append({
            "model": queryset.model._meta.label,
            "count": queryset.count(),
        })
    combined_counts = dict(data_counts)
    for item in fast_delete_counts:
        if item["count"]:
            combined_counts[item["model"]] = combined_counts.get(item["model"], 0) + item["count"]
    normalized_counts = dict(sorted(
        (model, count) for model, count in combined_counts.items() if count
    ))
    if protected:
        fail(f"Collector protected dependants are present: {protected!r}")
    if perms_needed:
        fail(f"Admin reports missing delete permissions: {sorted(perms_needed)!r}")
    if normalized_counts != {
        "stores.Store": 1,
        "stores.StoreMembership": 1,
    }:
        fail(f"Unexpected Collector object set: {normalized_counts!r}")
    result = {
        "deleted_objects_display": deleted,
        "model_count_display": model_count,
        "perms_needed": sorted(perms_needed),
        "protected": [str(x) for x in protected],
        "collector_data_counts": dict(sorted(data_counts.items())),
        "fast_delete_counts": fast_delete_counts,
        "combined_collector_object_counts": normalized_counts,
        "exact_fixture_passed": True,
    }
    (OUT / "collector-preflight.json").write_text(
        json.dumps(result, indent=2, default=str) + "\n"
    )
    return result


class AdminDeletePause:
    def __init__(self, membership_id: int):
        self.membership_id = membership_id
        self.seen = False

    def __call__(self, execute, sql, params, many, context):
        result = execute(sql, params, many, context)
        normalized = sql.replace('"', "").replace("`", "").strip().lower()
        targets_membership = bool(
            re.match(
                r"^delete\s+from\s+(?:[a-z_][a-z0-9_]*\.)?stores_storemembership(?:\s|$)",
                normalized,
            )
        )
        if targets_membership and not self.seen:
            rowcount = getattr(result, "rowcount", None)
            record_sql("admin", sql, params, rowcount=rowcount)
            event(
                "admin_membership_delete_statement_returned",
                membership_id=self.membership_id,
                rowcount=rowcount,
            )
            # The real ModelAdmin delete_view must still hold its outer atomic
            # transaction while the worker is paused; otherwise no uncommitted
            # delete lock would be available to form the intended schedule.
            if not connection.in_atomic_block:
                fail("StoreAdmin Membership DELETE returned outside its expected atomic transaction")
            # Collector may use a fast-delete queryset filtered by store_id rather
            # than bind the membership PK. Require one affected row, then verify
            # that the exact OWNER membership row is absent in this transaction.
            if rowcount != 1:
                fail(
                    "Collector Membership DELETE must affect exactly one row; "
                    f"observed rowcount={rowcount!r}"
                )
            with connection.cursor() as verify_cursor:
                verify_cursor.execute(
                    "SELECT 1 FROM stores_storemembership WHERE id = %s",
                    [self.membership_id],
                )
                if verify_cursor.fetchone() is not None:
                    fail("Collector DELETE affected a membership row but the expected OWNER row still exists")
            self.seen = True
            event(
                "admin_membership_delete_returned",
                membership_id=self.membership_id,
                rowcount=rowcount,
            )
            membership_deleted.set()
            if not release_admin.wait(12):
                event("admin_pause_timeout")
                fail("Admin pause was not released within 12 seconds")
        elif normalized.startswith("delete"):
            record_sql("admin", sql, params, rowcount=getattr(result, "rowcount", None))
        return result


class MembershipObserver:
    def __call__(self, execute, sql, params, many, context):
        lower = sql.lower()
        is_store_lock = (
            "from \"stores_store\"" in lower
            and "for update" in lower
        )
        is_membership_lock = (
            "from \"stores_storemembership\"" in lower
            and "for update" in lower
        )
        if is_store_lock or is_membership_lock:
            record_sql("membership", sql, params)
        if is_membership_lock:
            membership_attempted.set()
            event("membership_owner_row_lock_attempted")
        result = execute(sql, params, many, context)
        if is_store_lock:
            event("membership_store_for_update_acquired")
            store_locked.set()
        if is_membership_lock:
            event("membership_owner_row_lock_query_returned")
        return result


def admin_worker(admin_user, store):
    close_old_connections()
    pause = None
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT pg_backend_pid()")
            pids["admin"] = cur.fetchone()[0]
        pause = AdminDeletePause(fixture["owner_membership_id"])
        # The pinned 51-migration experiment schema does not create django_session.
        # Keep the real admin view/authentication path, but use a signed-cookie
        # session only for this disposable test client so force_login is DB-free.
        with override_settings(
            SESSION_ENGINE="django.contrib.sessions.backends.signed_cookies"
        ):
            client = Client()
            client.force_login(admin_user)
            with connection.execute_wrapper(pause):
                response = client.post(
                    reverse("admin:stores_store_delete", args=[store.pk]),
                    {"post": "yes"},
                    follow=False,
                )
        admin_state.update({
            "http_status": response.status_code,
            "membership_delete_seen": pause.seen,
            "response_location": response.get("Location", ""),
        })
        event("admin_request_completed", http_status=response.status_code)
    except BaseException as exc:
        admin_state.update({
            "error": repr(exc),
            "sqlstate": exception_sqlstate(exc),
            "membership_delete_seen": bool(pause and pause.seen),
            "traceback": traceback.format_exc(),
        })
        event("admin_request_exception", error=repr(exc))
    finally:
        admin_done.set()
        close_old_connections()


def membership_worker(owner, store, target_mobile):
    close_old_connections()
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT pg_backend_pid()")
            pids["membership"] = cur.fetchone()[0]
        with connection.execute_wrapper(MembershipObserver()):
            created = add_store_member(
                actor=owner,
                store=store,
                mobile=target_mobile,
                role=StoreMembership.Role.MANAGER,
            )
        member_state.update({"created_membership_id": created.pk})
        event("membership_service_completed", membership_id=created.pk)
    except BaseException as exc:
        member_state.update({"error": repr(exc), "sqlstate": exception_sqlstate(exc), "traceback": traceback.format_exc()})
        event("membership_service_exception", error=repr(exc))
    finally:
        member_done.set()
        close_old_connections()


def observe_blocker(waiter: int, blocker: int, timeout: float, label: str):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with connection.cursor() as cur:
            cur.execute(
                "SELECT wait_event_type, wait_event, pg_blocking_pids(pid), query "
                "FROM pg_stat_activity WHERE pid = %s",
                [waiter],
            )
            row = cur.fetchone()
        if row:
            wait_type, wait_event, blockers, query = row
            if blockers:
                snapshot = {
                    "label": label,
                    "waiter_pid": waiter,
                    "blockers": list(blockers),
                    "wait_event_type": wait_type,
                    "wait_event": wait_event,
                    "query": query,
                    "monotonic": round(time.monotonic(), 6),
                }
                SNAPSHOTS.append(snapshot)
                if blocker in blockers:
                    event("wait_edge_observed", label=label, waiter=waiter, blocker=blocker)
                    return True
        time.sleep(0.05)
    event("wait_edge_not_observed", label=label, waiter=waiter, blocker=blocker)
    return False


def run():
    admin_user, owner, target, store, membership = make_fixture()
    request = RequestFactory().get("/admin/")
    request.user = admin_user
    preflight = collector_preflight(request, store)
    (OUT / "fixture.json").write_text(
        json.dumps(fixture, indent=2, default=str) + "\n"
    )

    admin_thread = threading.Thread(
        target=admin_worker, args=(admin_user, store), name="log901-admin"
    )
    admin_thread.start()
    if not membership_deleted.wait(8):
        release_admin.set()
        admin_thread.join(8)
        fail("Real StoreAdmin Collector did not execute the expected Membership DELETE")
    if not pids.get("admin"):
        release_admin.set()
        fail("Admin backend PID was not captured")

    member_thread = threading.Thread(
        target=membership_worker, args=(owner, store, target.mobile), name="log901-membership"
    )
    member_thread.start()
    if not store_locked.wait(8):
        release_admin.set()
        member_thread.join(8)
        admin_thread.join(8)
        fail("Membership service did not acquire Store FOR UPDATE")
    if not membership_attempted.wait(8):
        release_admin.set()
        member_thread.join(8)
        admin_thread.join(8)
        fail("Membership service did not attempt the OWNER membership FOR UPDATE")
    if not pids.get("membership"):
        release_admin.set()
        fail("Membership backend PID was not captured")

    edge_membership_to_admin = observe_blocker(
        pids["membership"], pids["admin"], 8, "membership_waits_for_admin_delete"
    )
    event("release_admin_collector")
    release_admin.set()

    edge_admin_to_membership = observe_blocker(
        pids["admin"], pids["membership"], 7, "admin_delete_waits_for_store"
    )

    admin_thread.join(12)
    member_thread.join(12)
    if admin_thread.is_alive() or member_thread.is_alive():
        event("worker_join_timeout")
    time.sleep(0.25)

    with connection.cursor() as cur:
        cur.execute(
            "SELECT pid, state, wait_event_type, wait_event FROM pg_stat_activity "
            "WHERE pid = ANY(%s)",
            [[pids.get("admin", -1), pids.get("membership", -1)]],
        )
        remaining = cur.fetchall()
        cur.execute("SELECT count(*) FROM stores_store WHERE id = %s", [fixture["store_id"]])
        store_count = cur.fetchone()[0]
        cur.execute(
            "SELECT count(*) FROM stores_storemembership WHERE store_id = %s",
            [fixture["store_id"]],
        )
        membership_count = cur.fetchone()[0]

    report = {
        "work_package": "LOG-901",
        "classification": "PENDING_SERVER_LOG",
        "outcome": "RECIPROCAL_WAIT_OBSERVED" if edge_membership_to_admin and edge_admin_to_membership
                   else "ONE_WAY_WAIT_OBSERVED" if edge_membership_to_admin or edge_admin_to_membership
                   else "NO_CANDIDATE_WAIT_OBSERVED",
        "database": db_identity()[0],
        "postgres_major": db_identity()[1] // 10000,
        "transaction_isolation": db_identity()[2],
        "backend_pids": pids,
        "fixture_preflight": preflight,
        "admin_worker": admin_state,
        "membership_worker": member_state,
        "wait_edges": {
            "membership_waits_for_admin_delete": edge_membership_to_admin,
            "admin_delete_waits_for_store": edge_admin_to_membership,
        },
        "wait_graph_snapshots": SNAPSHOTS,
        "sql_observations": SQL,
        "events": EVENTS,
        "remaining_experiment_backends": remaining,
        "final_rows": {
            "store_count": store_count,
            "store_membership_count": membership_count,
        },
        "worker_threads_joined": not admin_thread.is_alive() and not member_thread.is_alive(),
        "cleanup_passed": not remaining and not admin_thread.is_alive() and not member_thread.is_alive(),
        "deadlock_proven": False,
        "overall_audit_passed": False,
    }
    (OUT / "log901-report.json").write_text(
        json.dumps(report, indent=2, default=str) + "\n"
    )
    print(json.dumps(report, indent=2, default=str))
    if not report["cleanup_passed"]:
        fail("Worker/backend cleanup failed; see report")


def finalize():
    report_path = OUT / "log901-report.json"
    if not report_path.exists():
        report = {
            "work_package": "LOG-901",
            "outcome": "INCONCLUSIVE",
            "classification": "INCONCLUSIVE",
            "failure": "Harness report was not produced",
            "deadlock_proven": False,
            "cleanup_passed": False,
            "overall_audit_passed": False,
        }
    else:
        report = json.loads(report_path.read_text())

    support_path = OUT / "admin-support-migration.json"
    if support_path.exists():
        support_migration = json.loads(support_path.read_text())
    else:
        support_migration = {}
    support_migration_passed = bool(
        support_migration.get("status") == "passed"
        and support_migration.get("support_migration") == "admin.0001_initial"
        and support_migration.get("a4_application_migration_count") == 51
        and support_migration.get("application_schema_migration_count_unchanged") == 51
        and support_migration.get("migration_plan") == ["admin.0001_initial"]
        and support_migration.get("support_migration_operation") == "CreateModel LogEntry"
        and support_migration.get("added_tables") == ["django_admin_log"]
        and support_migration.get("removed_tables") == []
    )
    report["admin_support_migration"] = support_migration
    report["admin_support_migration_passed"] = support_migration_passed

    log_path = OUT / "postgres-service.log"
    log_text = log_path.read_text(errors="replace") if log_path.exists() else ""
    pids_seen = {int(x) for x in report.get("backend_pids", {}).values() if isinstance(x, int)}
    deadlock_pids = set()
    if "deadlock detected" in log_text.lower():
        for match in re.finditer(r"Process\s+(\d+)\s+waits for", log_text, re.IGNORECASE):
            deadlock_pids.add(int(match.group(1)))
    reciprocal = all(report.get("wait_edges", {}).values()) if report.get("wait_edges") else False
    sqlstates = {report.get("admin_worker", {}).get("sqlstate"), report.get("membership_worker", {}).get("sqlstate")}
    deadlock_proven = (
        reciprocal
        and bool(pids_seen)
        and pids_seen.issubset(deadlock_pids)
        and "40P01" in sqlstates
    )
    if deadlock_proven:
        report["outcome"] = "DEADLOCK_REPRODUCED"
    elif reciprocal:
        report["outcome"] = "INCONCLUSIVE"
        report["classification_note"] = "Reciprocal wait snapshots exist, but PostgreSQL server log did not independently name both backend PIDs in a deadlock report."
    elif report.get("outcome") == "ONE_WAY_WAIT_OBSERVED":
        report["outcome"] = "ONE_WAY_SERIALIZATION"
    elif report.get("outcome") == "NO_CANDIDATE_WAIT_OBSERVED" and report.get("cleanup_passed"):
        report["outcome"] = "NOT_OBSERVED"
    else:
        report["outcome"] = "INCONCLUSIVE"

    report["server_deadlock_log_pids"] = sorted(deadlock_pids)
    report["server_log_contains_deadlock_detected"] = "deadlock detected" in log_text.lower()
    report["worker_sqlstates"] = sorted(x for x in sqlstates if x)
    report["deadlock_proven"] = deadlock_proven
    report["overall_audit_passed"] = bool(
        report.get("fixture_preflight", {}).get("exact_fixture_passed")
        and report.get("admin_support_migration_passed")
        and report.get("admin_worker", {}).get("membership_delete_seen")
        and report.get("membership_worker") is not None
        and report.get("worker_threads_joined")
        and report.get("cleanup_passed")
        and report["outcome"] in {
            "DEADLOCK_REPRODUCED", "ONE_WAY_SERIALIZATION", "NOT_OBSERVED"
        }
    )
    report["scope_limit"] = (
        "Only this exact StoreAdmin Collector + add_store_member schedule on the pinned "
        "job-local PostgreSQL 18 disposable schema is qualified."
    )
    report_path.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(json.dumps(report, indent=2, default=str))
    if not report["overall_audit_passed"]:
        raise SystemExit("LOG-901 evidence acceptance failed; see log901-report.json")


if __name__ == "__main__":
    command = os.environ.get("LOG901_COMMAND", "run")
    if command == "run":
        run()
    elif command == "finalize":
        finalize()
    elif command == "bootstrap-check":
        print("LOG-901 Django bootstrap and application imports passed; no database operation executed.")
    elif command == "provision-admin-log":
        provision_admin_log()
    else:
        raise SystemExit(
            "LOG901_COMMAND must be run, finalize, bootstrap-check or provision-admin-log"
        )
