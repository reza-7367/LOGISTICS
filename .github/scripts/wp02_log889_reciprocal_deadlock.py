"""LOG-889: reciprocal reproduction of the A4/A5 Checkout/review lock cycle.

Manual-only disposable PostgreSQL experiment. It invokes the real Checkout view and
the real stores.review_services.review_store_edit_request service in independent
Django threads, on one Store and one User.

A harness-only execute wrapper forces the real deferred Order->User FK check to run
IMMEDIATE immediately before the real VendorOrder INSERT, then marks that same
constraint DEFERRED again and pauses Checkout. This acquires the same FK RI KEY SHARE
lock earlier than the natural COMMIT check, solely to create a deterministic
interleaving. The real review query then locks Store and waits for that User. Checkout
resumes, inserts the real VendorOrder, and its deferred Store FK check waits for Store.
No application transaction is replaced by hand-written SQL.

This is a controlled interleaving, not a claim that the unmodified request naturally
pauses at this point. A4 independently established the natural User-before-Store
COMMIT prefix. No production schema, application code, migrations or shared database
are changed. The job-local database is discarded with the Actions service container.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import psycopg

import wp02_a4_checkout_fk_order_observation as a4

EXPECTED_REVIEW_SQL_SHA256 = (
    "9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b"
)
OUTPUT = Path(os.environ["LOG889_OUTPUT_DIR"])
OBSERVE_TIMEOUT_S = 75
WORKER_JOIN_TIMEOUT_S = 90
CHECKOUT_PAUSE_TIMEOUT_S = 105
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


def activity_for_pid(observer, pid):
    return observer.execute(
        """
        SELECT pid, application_name, state, wait_event_type, wait_event,
               query, backend_xid::text AS backend_xid,
               pg_blocking_pids(pid) AS blocking_pids
          FROM pg_stat_activity
         WHERE pid = %s
        """,
        [pid],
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


def wait_until_pid(observer, pid, predicate, timeout=OBSERVE_TIMEOUT_S):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = activity_for_pid(observer, pid)
        if last and predicate(last):
            return last, last
        if last is None:
            break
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
        captured.append((sql, params))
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
    sql, params = captured[0]
    normalized = normalize_sql(sql)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    with connection.cursor() as cur:
        raw = getattr(cur, "cursor", None)
        mogrify = getattr(raw, "mogrify", None)
        if mogrify is None:
            raise RuntimeError("Cannot safely render review query for non-ANALYZE EXPLAIN")
        rendered = mogrify(sql, params or [])
        if isinstance(rendered, bytes):
            rendered = rendered.decode("utf-8")
        cur.execute("EXPLAIN (VERBOSE, COSTS, SETTINGS) " + rendered)
        plan = [row[0] for row in cur.fetchall()]

    return {
        "sql": normalized,
        "sha256": digest,
        "matches_a5_exact_sql": digest == EXPECTED_REVIEW_SQL_SHA256,
        "explain_plan": plan,
        "explain_is_analyze": False,
    }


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


def checkout_worker(
    fixture, application_name, user_fk_constraint, result,
    user_fk_ready, release_vendor_insert, finished,
):
    from django.contrib.auth import get_user_model
    from django.db import close_old_connections, connections
    from django.test import Client

    close_old_connections()
    conn = connections["default"]
    conn.settings_dict["CONN_MAX_AGE"] = 60
    trace = []
    forced = {"done": False}
    try:
        conn.ensure_connection()
        with conn.cursor() as cur:
            cur.execute("SET deadlock_timeout = '5s'")
            cur.execute("SELECT pg_backend_pid(), current_setting('application_name'), current_setting('deadlock_timeout')")
            result["pid"], actual_app, result["deadlock_timeout"] = cur.fetchone()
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
            normalized_sql = sql.strip()
            if (
                not forced["done"]
                and normalized_sql.lower().startswith('insert into "orders_vendororder"')
            ):
                quoted_constraint = conn.ops.quote_name(user_fk_constraint)
                execute(
                    f"SET CONSTRAINTS {quoted_constraint} IMMEDIATE",
                    None, False, context,
                )
                execute(
                    f"SET CONSTRAINTS {quoted_constraint} DEFERRED",
                    None, False, context,
                )
                forced["done"] = True
                result["user_fk_constraint_forced_immediate_then_deferred"] = user_fk_constraint
                result["user_fk_lock_staged"] = True
                user_fk_ready.set()
                if not release_vendor_insert.wait(timeout=CHECKOUT_PAUSE_TIMEOUT_S):
                    raise TimeoutError("Timed out waiting to resume the real VendorOrder INSERT")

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
            "user_fk_lock_staged": forced["done"],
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


def review_worker(fixture, application_name, result, pid_ready, finished):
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
            cur.execute("SET deadlock_timeout = '5s'")
            cur.execute("SELECT pg_backend_pid(), current_setting('application_name'), current_setting('deadlock_timeout')")
            result["pid"], actual_app, result["deadlock_timeout"] = cur.fetchone()
        if actual_app != application_name:
            raise RuntimeError(f"Review application_name mismatch: {actual_app!r}")
        # Publish this exact backend before the application query can block.
        # Observation is PID-scoped rather than dependent on application_name filtering.
        pid_ready.set()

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
    user_fk = next(
        item for item in fk_evidence
        if item["referencing_table"] == "orders_order"
        and item["referencing_columns"] == ["user_id"]
        and item["referenced_table"] == "accounts_user"
    )
    store_fk = next(
        item for item in fk_evidence
        if item["referencing_table"] == "orders_vendororder"
        and item["referencing_columns"] == ["store_id"]
        and item["referenced_table"] == "stores_store"
    )

    fixture = create_cross_workflow_fixture()
    # Refresh planner statistics on the tiny disposable fixture so the join/row-lock
    # footprint is recorded rather than inferred from a stale or empty-statistics plan.
    with connection.cursor() as cur:
        for table in (
            "accounts_user", "stores_store", "stores_storeeditrequest",
            "stores_storemembership", "orders_order", "orders_vendororder",
        ):
            cur.execute(f'ANALYZE "{table}"')
        cur.execute("SELECT count(*) FROM django_migrations")
        migration_count = cur.fetchone()[0]
        cur.execute("SELECT current_setting('transaction_isolation')")
        isolation = cur.fetchone()[0]
    if migration_count != 51:
        raise RuntimeError(f"Expected exactly 51 A4 migrations, got {migration_count}")

    review_sql = capture_review_sql(fixture["edit_request_id"])
    if not review_sql["matches_a5_exact_sql"]:
        raise RuntimeError(
            "Review locking SQL differs from the exact A5 SQL hash; refusing reciprocal schedule"
        )

    connection.close()

    checkout_app = "log889-checkout"
    review_app = "log889-review"
    observer_app = "log889-observer"
    user_fk_ready = threading.Event()
    release_vendor_insert = threading.Event()
    checkout_finished = threading.Event()
    review_finished = threading.Event()
    review_pid_ready = threading.Event()
    checkout_result = {}
    review_result = {}
    checkout_thread = None
    review_thread = None

    result = {
        "work_package": "LOG-889",
        "scope": "Real Checkout view and real Store edit-request review service; same Store/User; controlled FK-lock interleaving on disposable PostgreSQL.",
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
            "review_explain_plan": review_sql["explain_plan"],
            "review_explain_is_analyze": False,
            "user_fk": user_fk,
            "store_fk": store_fk,
            "required_deferred_fks": fk_evidence,
        },
        "fixture": fixture,
        "coordination_method": (
            "Harness executes the actual deferred Order.user_id FK check IMMEDIATE "
            "then DEFERRED immediately before the actual VendorOrder INSERT, and pauses "
            "Checkout there. This stages the real FK KEY SHARE lock earlier than natural "
            "COMMIT timing; A4 separately observed the natural User-before-Store COMMIT prefix."
        ),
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
        "coordination_method": result["coordination_method"],
    })

    observer = a4.pg_connect(observer_app, autocommit=True)
    checkout_thread = None
    review_thread = None
    try:
        os.environ["PGAPPNAME"] = checkout_app
        checkout_thread = threading.Thread(
            target=checkout_worker,
            args=(
                fixture, checkout_app, user_fk["constraint_name"], checkout_result,
                user_fk_ready, release_vendor_insert, checkout_finished,
            ),
            name=checkout_app,
            daemon=True,
        )
        checkout_thread.start()

        if not user_fk_ready.wait(timeout=OBSERVE_TIMEOUT_S):
            raise RuntimeError("Checkout did not stage the actual deferred Order.user FK lock")
        result["checkout_pid_before_pause"] = checkout_result.get("pid")
        result["checkout_user_fk_lock_staged"] = checkout_result.get(
            "user_fk_constraint_forced_immediate_then_deferred"
        )
        if not checkout_result.get("pid"):
            raise RuntimeError("Checkout worker did not publish its backend PID")

        result["user_probe_before_review"] = probe_nowait(
            "log889-user-nowait-before-review",
            "accounts_user",
            fixture["buyer_user_id"],
        )
        if result["user_probe_before_review"].get("sqlstate") != "55P03":
            raise RuntimeError("Checkout did not demonstrably hold a conflicting buyer-User lock")

        review_thread = threading.Thread(
            target=review_worker,
            args=(fixture, review_app, review_result, review_pid_ready, review_finished),
            name=review_app,
            daemon=True,
        )
        review_thread.start()
        if not review_pid_ready.wait(timeout=OBSERVE_TIMEOUT_S):
            raise RuntimeError("Review worker did not publish its PostgreSQL backend PID")
        review_pid = review_result.get("pid")
        if not review_pid:
            raise RuntimeError("Review worker published no PostgreSQL backend PID")

        checkout_pid = checkout_result["pid"]
        # pg_stat_activity.query is truncated at track_activity_query_size (1024 bytes
        # on the disposable server). The joined SELECT's trailing FOR UPDATE clause is
        # beyond that boundary, so do not require the truncated query text to contain it.
        # The exact review worker PID/application_name, its wait on Checkout's PID, and
        # the StoreEditRequest table marker identify this wait; the worker separately
        # records and SHA-256 verifies the complete executed locking SQL against A5.
        review_wait, review_last = wait_until_pid(
            observer,
            review_pid,
            lambda row: (
                row["state"] == "active"
                and row["wait_event_type"] == "Lock"
                and checkout_pid in (row["blocking_pids"] or [])
                and row["application_name"] == review_app
                and "stores_storeeditrequest" in (row["query"] or "").lower()
            ),
        )
        result["review_wait_on_checkout_user"] = review_wait
        result["review_last_activity"] = review_last
        if not review_wait:
            raise RuntimeError("Review did not reach the expected joined-query wait on Checkout's User")

        review_pid = review_wait["pid"]
        result["store_probe_while_review_waited_for_user"] = probe_nowait(
            "log889-store-nowait-probe",
            "stores_store",
            fixture["store_id"],
        )
        if result["store_probe_while_review_waited_for_user"].get("sqlstate") != "55P03":
            raise RuntimeError("Review did not demonstrably hold Store while waiting for User")

        # Resume the real VendorOrder INSERT. Its deferred Store FK now waits on review.
        release_vendor_insert.set()
        result["checkout_vendor_insert_released"] = True

        checkout_wait, checkout_last = wait_until_pid(
            observer,
            checkout_pid,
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
            raise RuntimeError("Checkout did not reach COMMIT waiting behind review's Store lock")

        result["locks_before_deadlock_detection"] = capture_locks(
            observer, [review_pid, checkout_pid]
        )

        cycle_deadline = time.monotonic() + 3.5
        cycle_snapshot = None
        while time.monotonic() < cycle_deadline:
            review_activity = activity_for_pid(observer, review_pid)
            checkout_activity = activity_for_pid(observer, checkout_pid)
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
            result["user_probe_at_cycle"] = probe_nowait(
                "log889-user-nowait-at-cycle",
                "accounts_user",
                fixture["buyer_user_id"],
            )
        else:
            result["locks_after_checkout_commit_wait"] = capture_locks(
                observer, [review_pid, checkout_pid]
            )

        checkout_thread.join(WORKER_JOIN_TIMEOUT_S)
        review_thread.join(WORKER_JOIN_TIMEOUT_S)
        result["checkout_worker_finished"] = not checkout_thread.is_alive()
        result["review_worker_finished"] = not review_thread.is_alive()
        result["checkout_worker"] = checkout_result
        result["review_worker"] = review_result
        result["worker_sqlstates"] = [
            checkout_result.get("sqlstate"),
            review_result.get("sqlstate"),
        ]
        review_sql_exact = (
            review_result.get("locking_statement_count") == 1
            and review_result.get("locking_sql_sha256") == EXPECTED_REVIEW_SQL_SHA256
        )
        result["executed_review_sql_matches_a5"] = review_sql_exact
        result["deadlock_proven"] = (
            "40P01" in result["worker_sqlstates"]
            and bool(review_wait)
            and bool(checkout_wait)
            and review_sql_exact
            and checkout_result.get("user_fk_lock_staged") is True
        )

        if result["deadlock_proven"]:
            result["outcome"] = "DEADLOCK_REPRODUCED"
        elif cycle_snapshot:
            result["outcome"] = "RECIPROCAL_WAIT_GRAPH_OBSERVED_NO_40P01"
        else:
            result["outcome"] = "NO_RECIPROCAL_WAIT_GRAPH_OBSERVED"

        result["post_run_counts"] = {
            "orders_for_buyer": Order.objects.filter(user_id=fixture["buyer_user_id"]).count(),
            "vendor_orders_for_store": VendorOrder.objects.filter(
                store_id=fixture["store_id"], order__user_id=fixture["buyer_user_id"]
            ).count(),
        }
        result["review_worker_completed_without_error"] = (
            review_result.get("completed") is True
        )
    except BaseException as exc:
        result["harness_error"] = f"{type(exc).__name__}: {exc}"
        result["harness_traceback"] = traceback.format_exc()
    finally:
        # Never leave Checkout paused in its transaction if any precondition fails.
        release_vendor_insert.set()
        result["checkout_release_signal_sent"] = True
        for thread in (checkout_thread, review_thread):
            if thread is not None:
                thread.join(WORKER_JOIN_TIMEOUT_S)
        result["checkout_worker_finished"] = (
            checkout_thread is None or not checkout_thread.is_alive()
        )
        result["review_worker_finished"] = (
            review_thread is None or not review_thread.is_alive()
        )
        result["checkout_worker"] = checkout_result
        result["review_worker"] = review_result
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
            [[checkout_app, review_app, observer_app]],
        ).fetchall()
        result["cleanup_passed"] = (
            result["residual_experiment_backends"] == []
            and result.get("checkout_worker_finished", False)
            and result.get("review_worker_finished", False)
            and result.get("checkout_release_signal_sent", False)
        )
    finally:
        cleanup_conn.close()

    result["protocol_completed"] = (
        result.get("cleanup_passed", False)
        and result.get("deadlock_proven", False)
    )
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
