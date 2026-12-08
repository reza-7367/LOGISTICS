"""LOG-889: reciprocal reproduction of the A4/A5 Checkout/review lock cycle.

Manual-only disposable PostgreSQL experiment. It invokes the real Checkout view and
the real stores.review_services.review_store_edit_request service in independent
Django threads, on one Store and one User. A temporary third transaction holds
KEY SHARE on the User only long enough to let the review query acquire Store and
wait for User. Checkout then reaches its real deferred-FK COMMIT wait on Store.
Releasing the temporary blocker leaves the two application transactions to form
(or fail to form) the reciprocal wait graph.

No production schema, application code, migrations or shared database are changed.
The job-local database is discarded with the GitHub Actions service container.
"""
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

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import psycopg
from psycopg.rows import dict_row

import wp02_a4_checkout_fk_order_observation as a4

EXPECTED_REVIEW_SQL_SHA256 = (
    "9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b"
)
OUTPUT = Path(os.environ["LOG889_OUTPUT_DIR"])
OBSERVE_TIMEOUT_S = 35
WORKER_JOIN_TIMEOUT_S = 35
POLL_INTERVAL_S = 0.025


def sqlstate_from_exception(exc):
    seen = set()
    current = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        code = getattr(current, "sqlstate", None) or getattr(current, "pgcode", None)
        if code:
            return code
        current = (
            getattr(current, "__cause__", None)
            or getattr(current, "__context__", None)
            or getattr(current, "orig", None)
        )
    return None


def normalize_sql(sql):
    return sql.strip() + "\n"


def write_json(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / name).write_text(
        json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def activity_for(observer, application_name):
    return observer.execute(
        """
        SELECT pid, application_name, state, wait_event_type, wait_event,
               query, backend_xid::text AS backend_xid,
               pg_blocking_pids(pid) AS blocking_pids
          FROM pg_stat_activity
         WHERE application_name = %s
        """,
        [application_name],
    ).fetchone()


def capture_locks(observer, pids):
    return observer.execute(
        """
        SELECT pid, locktype,
               CASE WHEN relation IS NULL THEN NULL ELSE relation::regclass::text END
                 AS relation,
               page, tuple, transactionid::text AS transactionid,
               virtualxid, mode, granted, fastpath
          FROM pg_locks
         WHERE pid = ANY(%s)
         ORDER BY pid, locktype, relation, mode
        """,
        [pids],
    ).fetchall()


def wait_until(observer, app_name, predicate, timeout=OBSERVE_TIMEOUT_S):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = activity_for(observer, app_name)
        if last and predicate(last):
            return last, last
        time.sleep(POLL_INTERVAL_S)
    return None, last


def probe_nowait(application_name, table, row_id):
    conn = a4.pg_connect(application_name)
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT id FROM {table} WHERE id=%s FOR UPDATE NOWAIT", [row_id])
            row = cur.fetchone()
        conn.rollback()
        return {"outcome": "acquired", "sqlstate": None, "row_found": row is not None}
    except psycopg.errors.LockNotAvailable as exc:
        conn.rollback()
        return {"outcome": "lock_not_available", "sqlstate": exc.sqlstate}
    finally:
        conn.close()


def capture_review_sql(request_id):
    from django.db import connection, transaction
    from stores.models import StoreEditRequest

    class Captured(Exception):
        pass

    captured = []

    def abort_before_execution(execute, sql, params, many, context):
        captured.append(sql)
        raise Captured()

    with transaction.atomic():
        with connection.execute_wrapper(abort_before_execution):
            try:
                (
                    StoreEditRequest.objects.select_for_update()
                    .select_related("store", "submitted_by")
                    .get(pk=request_id)
                )
            except Captured:
                pass
        transaction.set_rollback(True)

    if len(captured) != 1:
        raise RuntimeError(f"Expected one pre-captured review SELECT, got {len(captured)}")
    digest = hashlib.sha256(normalize_sql(captured[0]).encode("utf-8")).hexdigest()
    return {"sql": normalize_sql(captured[0]), "sha256": digest,
            "matches_a5_exact_sql": digest == EXPECTED_REVIEW_SQL_SHA256}


def create_cross_workflow_fixture():
    from django.contrib.auth import get_user_model
    from django.db import transaction
    from stores.models import StoreEditRequest, StoreMembership

    User = get_user_model()
    fixture = a4.create_fixture("log889-cross-workflow", save_address=False)
    buyer = User.objects.get(pk=fixture["buyer_user_id"])

    with transaction.atomic():
        StoreMembership.objects.create(
            store_id=fixture["store_id"],
            user_id=fixture["buyer_user_id"],
            role=StoreMembership.Role.MANAGER,
            is_active=True,
        )
        edit_request = StoreEditRequest.objects.create(
            store_id=fixture["store_id"],
            submitted_by_id=fixture["buyer_user_id"],
            changes={},
        )
        reviewer = User.objects.create_user(
            mobile="+989121114889",
            password="log889-reviewer-test-only",
        )
        reviewer.is_staff = True
        reviewer.is_superuser = True
        reviewer.save(update_fields=["is_staff", "is_superuser"])

    if not buyer.is_active:
        raise RuntimeError("Checkout buyer fixture is not active")
    return {
        **fixture,
        "edit_request_id": edit_request.pk,
        "reviewer_user_id": reviewer.pk,
        "same_user_is_active_manager_and_checkout_buyer": True,
    }


def checkout_worker(fixture, application_name, result, finished):
    from django.contrib.auth import get_user_model
    from django.db import close_old_connections, connections
    from django.test import Client

    close_old_connections()
    conn = connections["default"]
    conn.settings_dict["CONN_MAX_AGE"] = 60
    trace = []
    try:
        conn.ensure_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT pg_backend_pid(), current_setting('application_name')")
            result["pid"], actual_app = cur.fetchone()
        if actual_app != application_name:
            raise RuntimeError(f"Checkout application_name mismatch: {actual_app!r}")

        buyer = get_user_model().objects.get(pk=fixture["buyer_user_id"])
        client = Client()
        client.force_login(buyer)
        session = client.session
        expected_cart = {str(fixture["product_id"]): {"quantity": 1}}
        session["cart"] = expected_cart
        session.save()
        if client.session.get("cart") != expected_cart:
            raise RuntimeError("Synthetic cart session failed exact round-trip")

        payload = {
            "first_name": "آزمایش",
            "last_name": "کاربر",
            "phone_number": "09121111302",
            "address": "تهران، خیابان نمونه، پلاک ۱",
        }

        def capture(execute, sql, params, many, context):
            values = list(params.values()) if isinstance(params, dict) else list(params or [])
            trace.append({
                "sql": sql,
                "many": bool(many),
                "parameter_count": len(values),
                "parameter_types": [type(value).__name__ for value in values],
                "parameter_values": "<redacted>",
            })
            return execute(sql, params, many, context)

        with conn.execute_wrapper(capture):
            response = client.post("/orders/create/", data=payload, follow=False)
        result.update({
            "http_status": response.status_code,
            "location": response.get("Location"),
            "request_sql_trace": trace,
        })
    except BaseException as exc:
        result.update({
            "worker_error": f"{type(exc).__name__}: {exc}",
            "sqlstate": sqlstate_from_exception(exc),
            "worker_traceback": traceback.format_exc(),
        })
    finally:
        try:
            conn.close()
        except Exception:
            pass
        finished.set()


def review_worker(fixture, application_name, result, finished):
    from django.contrib.auth import get_user_model
    from django.db import close_old_connections, connections
    from stores.review_services import review_store_edit_request

    close_old_connections()
    conn = connections["default"]
    conn.settings_dict["CONN_MAX_AGE"] = 60
    statements = []
    try:
        conn.ensure_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT set_config('application_name', %s, false)", [application_name])
            cur.execute("SELECT pg_backend_pid(), current_setting('application_name')")
            result["pid"], actual_app = cur.fetchone()
        if actual_app != application_name:
            raise RuntimeError(f"Review application_name mismatch: {actual_app!r}")

        def capture(execute, sql, params, many, context):
            if "stores_storeeditrequest" in sql.lower() and "for update" in sql.lower():
                statements.append(sql)
            return execute(sql, params, many, context)

        reviewer = get_user_model().objects.get(pk=fixture["reviewer_user_id"])
        with conn.execute_wrapper(capture):
            reviewed = review_store_edit_request(
                actor=reviewer,
                request_id=fixture["edit_request_id"],
                decision="reject",
                rejection_reason="LOG-889 disposable concurrency fixture",
            )
        result["returned_request_id"] = reviewed.pk
        result["completed"] = True
    except BaseException as exc:
        result.update({
            "worker_error": f"{type(exc).__name__}: {exc}",
            "sqlstate": sqlstate_from_exception(exc),
            "worker_traceback": traceback.format_exc(),
        })
    finally:
        if statements:
            result["locking_sql"] = normalize_sql(statements[0])
            result["locking_sql_sha256"] = hashlib.sha256(
                result["locking_sql"].encode("utf-8")
            ).hexdigest()
            result["locking_statement_count"] = len(statements)
        try:
            conn.close()
        except Exception:
            pass
        finished.set()


def main():
    if os.environ.get("PGHOST") != "127.0.0.1":
        raise RuntimeError("PGHOST must be exactly 127.0.0.1 (job-local PostgreSQL)")
    if os.environ.get("PGDATABASE") != a4.EXPECTED_DATABASE:
        raise RuntimeError("PGDATABASE differs from the pinned A4 disposable database")

    a4.setup_django()
    from django import get_version as django_version
    from django.db import connection
    from orders.models import Order, VendorOrder

    OUTPUT.mkdir(parents=True, exist_ok=True)
    identity = a4.assert_disposable_database()
    fk_evidence = a4.verify_deferred_fks()
    with connection.cursor() as cur:
        cur.execute("SELECT count(*) FROM django_migrations")
        migration_count = cur.fetchone()[0]
        cur.execute("SELECT current_setting('transaction_isolation')")
        isolation = cur.fetchone()[0]
    if migration_count != 51:
        raise RuntimeError(f"Expected exactly 51 A4 migrations, got {migration_count}")

    fixture = create_cross_workflow_fixture()
    review_sql = capture_review_sql(fixture["edit_request_id"])
    if not review_sql["matches_a5_exact_sql"]:
        raise RuntimeError(
            "Review locking SQL differs from the exact A5 SQL hash; refusing to run reciprocal schedule"
        )

    # Close Django's setup/fixture connection before the three experiment sessions.
    connection.close()

    checkout_app = "log889-checkout"
    review_app = "log889-review"
    blocker_app = "log889-user-key-share-blocker"
    observer_app = "log889-observer"
    result = {
        "work_package": "LOG-889",
        "scope": "One real Checkout request and one real Store edit-request review transaction, same Store/User, reciprocal wait graph on disposable PostgreSQL.",
        "identity": {
            "database": identity["database"],
            "server_version": identity["server_version"],
            "postgis_version": identity["postgis_version"],
            "django_version": django_version(),
            "migration_count": migration_count,
            "isolation": isolation,
            "review_sql_sha256": review_sql["sha256"],
            "expected_a5_review_sql_sha256": EXPECTED_REVIEW_SQL_SHA256,
            "review_sql_matches_a5": review_sql["matches_a5_exact_sql"],
            "required_deferred_fks": fk_evidence,
        },
        "fixture": fixture,
        "protocol_completed": False,
        "deadlock_proven": False,
        "outcome": "INCONCLUSIVE",
    }
    write_json("run-context.json", {
        "work_package": "LOG-889",
        "database": identity["database"],
        "server_version": identity["server_version"],
        "postgis_version": identity["postgis_version"],
        "django_version": django_version(),
        "migration_count": migration_count,
        "review_sql_sha256": review_sql["sha256"],
        "review_sql_matches_a5": review_sql["matches_a5_exact_sql"],
        "fixture": fixture,
        "job_local_disposable_database": True,
    })

    blocker = a4.pg_connect(blocker_app)
    observer = a4.pg_connect(observer_app, autocommit=True)
    checkout_finished = threading.Event()
    review_finished = threading.Event()
    checkout_result = {}
    review_result = {}
    checkout_thread = None
    review_thread = None
    blocker_released = False
    try:
        with blocker.cursor() as cur:
            cur.execute("SELECT pg_backend_pid()")
            blocker_pid = cur.fetchone()["pg_backend_pid"]
            cur.execute(
                "SELECT id FROM accounts_user WHERE id=%s FOR KEY SHARE",
                [fixture["buyer_user_id"]],
            )
        result["blocker_pid"] = blocker_pid
        result["blocker_lock"] = "accounts_user FOR KEY SHARE"

        review_thread = threading.Thread(
            target=review_worker,
            args=(fixture, review_app, review_result, review_finished),
            name=review_app,
            daemon=True,
        )
        review_thread.start()

        review_wait, review_last = wait_until(
            observer,
            review_app,
            lambda row: (
                row["state"] == "active"
                and row["wait_event_type"] == "Lock"
                and blocker_pid in (row["blocking_pids"] or [])
                and "stores_storeeditrequest" in (row["query"] or "").lower()
                and "for update" in (row["query"] or "").lower()
            ),
        )
        result["review_wait_on_user_blocker"] = review_wait
        result["review_last_activity"] = review_last
        if not review_wait:
            result["outcome"] = "INCONCLUSIVE_REVIEW_DID_NOT_WAIT_ON_USER_BLOCKER"
            raise RuntimeError("Review did not reach the expected A5 joined-query User wait")

        review_pid = review_wait["pid"]
        store_probe = probe_nowait(
            "log889-store-nowait-probe", "stores_store", fixture["store_id"]
        )
        result["store_probe_while_review_waited_for_user"] = store_probe
        if store_probe.get("sqlstate") != "55P03":
            result["outcome"] = "INCONCLUSIVE_REVIEW_DID_NOT_HOLD_STORE"
            raise RuntimeError("Review query did not demonstrably hold Store while waiting for User")

        # A4 worker reads PGAPPNAME at its new connection's startup.
        os.environ["PGAPPNAME"] = checkout_app
        checkout_thread = threading.Thread(
            target=checkout_worker,
            args=(fixture, checkout_app, checkout_result, checkout_finished),
            name=checkout_app,
            daemon=True,
        )
        checkout_thread.start()

        checkout_wait, checkout_last = wait_until(
            observer,
            checkout_app,
            lambda row: (
                row["state"] == "active"
                and row["wait_event_type"] == "Lock"
                and (row["query"] or "").strip().upper().startswith("COMMIT")
                and review_pid in (row["blocking_pids"] or [])
            ),
        )
        result["checkout_wait_on_review_store"] = checkout_wait
        result["checkout_last_activity"] = checkout_last
        if not checkout_wait:
            result["outcome"] = "INCONCLUSIVE_CHECKOUT_DID_NOT_WAIT_ON_REVIEW_STORE"
            raise RuntimeError("Checkout did not reach COMMIT waiting behind review's Store lock")

        checkout_pid = checkout_wait["pid"]
        if checkout_result.get("pid") != checkout_pid:
            result["outcome"] = "INCONCLUSIVE_CHECKOUT_PID_MISMATCH"
            raise RuntimeError("Checkout worker PID differs from pg_stat_activity")

        result["locks_before_releasing_user_blocker"] = capture_locks(
            observer, [blocker_pid, review_pid, checkout_pid]
        )
        result["activity_before_releasing_user_blocker"] = [
            activity_for(observer, app) for app in (blocker_app, review_app, checkout_app)
        ]

        # Releasing only the synthetic blocker exposes the application-to-application cycle.
        blocker.rollback()
        blocker_released = True
        blocker.close()
        result["user_blocker_released"] = True

        cycle_deadline = time.monotonic() + 3.5
        cycle_snapshot = None
        while time.monotonic() < cycle_deadline:
            review_activity = activity_for(observer, review_app)
            checkout_activity = activity_for(observer, checkout_app)
            if (
                review_activity
                and checkout_activity
                and review_activity["wait_event_type"] == "Lock"
                and checkout_activity["wait_event_type"] == "Lock"
                and checkout_pid in (review_activity["blocking_pids"] or [])
                and review_pid in (checkout_activity["blocking_pids"] or [])
            ):
                cycle_snapshot = {
                    "review": review_activity,
                    "checkout": checkout_activity,
                }
                break
            if review_finished.is_set() or checkout_finished.is_set():
                break
            time.sleep(POLL_INTERVAL_S)

        result["reciprocal_wait_graph"] = cycle_snapshot
        if cycle_snapshot:
            result["locks_at_reciprocal_cycle"] = capture_locks(
                observer, [review_pid, checkout_pid]
            )
            result["user_probe_after_blocker_release"] = probe_nowait(
                "log889-user-nowait-probe", "accounts_user", fixture["buyer_user_id"]
            )
        else:
            result["locks_after_blocker_release"] = capture_locks(
                observer, [review_pid, checkout_pid]
            )

        checkout_thread.join(WORKER_JOIN_TIMEOUT_S)
        review_thread.join(WORKER_JOIN_TIMEOUT_S)
        result["checkout_worker_finished"] = not checkout_thread.is_alive()
        result["review_worker_finished"] = not review_thread.is_alive()
        result["checkout_worker"] = checkout_result
        result["review_worker"] = review_result

        codes = [
            checkout_result.get("sqlstate"),
            review_result.get("sqlstate"),
        ]
        result["worker_sqlstates"] = codes
        result["deadlock_proven"] = "40P01" in codes
        result["protocol_completed"] = (
            bool(cycle_snapshot)
            and result["checkout_worker_finished"]
            and result["review_worker_finished"]
            and result["deadlock_proven"]
        )
        if result["deadlock_proven"]:
            result["outcome"] = "DEADLOCK_REPRODUCED"
        elif cycle_snapshot:
            result["outcome"] = "RECIPROCAL_WAIT_GRAPH_OBSERVED_NO_40P01"
        else:
            result["outcome"] = "NO_RECIPROCAL_WAIT_GRAPH_OBSERVED"

        buyer_orders = Order.objects.filter(user_id=fixture["buyer_user_id"]).count()
        store_vendor_orders = VendorOrder.objects.filter(
            store_id=fixture["store_id"], order__user_id=fixture["buyer_user_id"]
        ).count()
        result["post_run_counts"] = {
            "orders_for_buyer": buyer_orders,
            "vendor_orders_for_store": store_vendor_orders,
        }
        result["review_worker_completed_without_error"] = (
            review_result.get("completed") is True
        )
    except BaseException as exc:
        result["harness_error"] = f"{type(exc).__name__}: {exc}"
        result["harness_traceback"] = traceback.format_exc()
    finally:
        if not blocker_released:
            try:
                blocker.rollback()
            except Exception:
                pass
            try:
                blocker.close()
            except Exception:
                pass
        for thread in (checkout_thread, review_thread):
            if thread is not None:
                thread.join(5)
        if observer:
            try:
                live = observer.execute(
                    """
                    SELECT pid FROM pg_stat_activity
                     WHERE application_name = ANY(%s)
                       AND pid <> pg_backend_pid()
                    """,
                    [[checkout_app, review_app]],
                ).fetchall()
                if live:
                    result["cleanup_terminated_pids"] = [row["pid"] for row in live]
                    observer.execute(
                        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                        "WHERE application_name = ANY(%s) AND pid <> pg_backend_pid()",
                        [[checkout_app, review_app]],
                    )
            except Exception as exc:
                result["cleanup_error"] = f"{type(exc).__name__}: {exc}"
            observer.close()
        os.environ.pop("PGAPPNAME", None)
        try:
            connection.close()
        except Exception:
            pass

    # Final cleanup proof from a fresh backend after all worker connections close.
    cleanup_conn = a4.pg_connect("log889-cleanup", autocommit=True)
    try:
        result["residual_experiment_backends"] = cleanup_conn.execute(
            """
            SELECT pid, application_name, state
              FROM pg_stat_activity
             WHERE datname=current_database()
               AND application_name = ANY(%s)
               AND pid <> pg_backend_pid()
             ORDER BY pid
            """,
            [[checkout_app, review_app, blocker_app, observer_app]],
        ).fetchall()
        result["cleanup_passed"] = (
            result["residual_experiment_backends"] == []
            and result.get("checkout_worker_finished", False)
            and result.get("review_worker_finished", False)
            and result.get("user_blocker_released", False)
        )
    finally:
        cleanup_conn.close()

    write_json("reciprocal-deadlock-report.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    print(f"LOG889_OUTCOME={result['outcome']}")
    print(f"LOG889_DEADLOCK_PROVEN={str(result['deadlock_proven']).lower()}")
    print(f"LOG889_CLEANUP_PASSED={str(result.get('cleanup_passed', False)).lower()}")

    # Green means the experiment ran and cleaned up correctly, not necessarily
    # that a deadlock was reproduced. The artifact is authoritative for outcome.
    if not result.get("cleanup_passed", False):
        raise SystemExit(2)
    if result.get("harness_error"):
        raise SystemExit(3)


if __name__ == "__main__":
    main()
