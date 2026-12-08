"""LOG-883 / A4: observe deferred Checkout User/Store FK lock order.

This is a manual-only, disposable-PostgreSQL observation. It invokes the real
orders.views.order_create view through Django's test Client. A separate holder
connection keeps Store S locked until the Checkout request is observed waiting
at COMMIT. A third connection probes the same buyer User N with FOR UPDATE
NOWAIT. The protocol is repeated with and without the optional saved-address
insert.

A successful protocol run does not mean the reverse edge was found: the
NOWAIT probe may acquire the User lock or fail with SQLSTATE 55P03. Both are
valid observations. No deadlock is intentionally created or inferred.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

EXPECTED_DATABASE = "test_pinmarket_wp02_e1_disposable"
OUTPUT = Path(os.environ["A4_OUTPUT_DIR"])
WAIT_TIMEOUT_SECONDS = 45
REQUEST_JOIN_SECONDS = 45

REQUIRED_FKS = (
    ("orders_order", "accounts_user", ["user_id"], ["id"]),
    ("accounts_useraddress", "accounts_user", ["user_id"], ["id"]),
    ("orders_vendororder", "stores_store", ["store_id"], ["id"]),
)


def fail(message: str) -> None:
    print(f"::error::{message}")
    raise SystemExit(1)


def pg_connect(application_name: str, *, autocommit: bool = False):
    return psycopg.connect(
        host=os.environ["PGHOST"],
        port=os.environ.get("PGPORT", "5432"),
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"],
        application_name=application_name,
        autocommit=autocommit,
        row_factory=dict_row,
    )


def assert_disposable_database() -> dict:
    if os.environ.get("PGHOST") != "127.0.0.1":
        fail("PGHOST must be exactly 127.0.0.1 (job-local PostgreSQL service)")
    if os.environ.get("PGDATABASE") != EXPECTED_DATABASE:
        fail("PGDATABASE does not match the pinned disposable database")
    with pg_connect("log883-a4-preflight", autocommit=True) as conn:
        row = conn.execute(
            """
            SELECT current_database() AS database,
                   current_setting('server_version_num')::int AS server_version_num,
                   version() AS server_version,
                   (SELECT extversion FROM pg_extension WHERE extname='postgis')
                     AS postgis_version,
                   current_setting('application_name') AS application_name
            """
        ).fetchone()
    if row["database"] != EXPECTED_DATABASE:
        fail(f"Unexpected database identity: {row['database']}")
    if row["server_version_num"] // 10000 != 18:
        fail(f"Expected PostgreSQL 18, got {row['server_version_num']}")
    if not row["postgis_version"]:
        fail("PostGIS extension is missing")
    return row


def verify_deferred_fks() -> list[dict]:
    found = []
    with pg_connect("log883-a4-fk-preflight", autocommit=True) as conn:
        for referencing, referenced, expected_local, expected_remote in REQUIRED_FKS:
            rows = conn.execute(
                """
                SELECT c.conname,
                       pg_get_constraintdef(c.oid) AS definition,
                       c.condeferrable, c.condeferred,
                       c.convalidated, c.conenforced,
                       ARRAY(
                         SELECT a.attname
                           FROM unnest(c.conkey) WITH ORDINALITY k(attnum, ord)
                           JOIN pg_attribute a
                             ON a.attrelid=c.conrelid AND a.attnum=k.attnum
                          ORDER BY k.ord
                       ) AS referencing_columns,
                       ARRAY(
                         SELECT a.attname
                           FROM unnest(c.confkey) WITH ORDINALITY k(attnum, ord)
                           JOIN pg_attribute a
                             ON a.attrelid=c.confrelid AND a.attnum=k.attnum
                          ORDER BY k.ord
                       ) AS referenced_columns
                  FROM pg_constraint c
                 WHERE c.contype='f'
                   AND c.conrelid=to_regclass(%s)
                   AND c.confrelid=to_regclass(%s)
                 ORDER BY c.conname
                """,
                [f"public.{referencing}", f"public.{referenced}"],
            ).fetchall()
            exact = [
                row for row in rows
                if row["referencing_columns"] == expected_local
                and row["referenced_columns"] == expected_remote
            ]
            if len(exact) != 1:
                fail(
                    f"Expected exactly one FK {referencing}{expected_local} -> "
                    f"{referenced}{expected_remote}; found {len(exact)}"
                )
            row = exact[0]
            if not (
                row["condeferrable"] and row["condeferred"]
                and row["convalidated"] and row["conenforced"]
            ):
                fail(f"Required FK is not validated/enforced/INITIALLY DEFERRED: {row}")
            found.append({
                "referencing_table": referencing,
                "referencing_columns": row["referencing_columns"],
                "referenced_table": referenced,
                "referenced_columns": row["referenced_columns"],
                "constraint_name": row["conname"],
                "definition": row["definition"],
                "condeferrable": row["condeferrable"],
                "condeferred": row["condeferred"],
                "convalidated": row["convalidated"],
                "conenforced": row["conenforced"],
            })
    return found


def setup_django():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FreshMarket.settings")
    os.environ.setdefault("DJANGO_DEBUG", "1")
    os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver,localhost")
    sys.path.insert(0, os.getcwd())

    import django
    django.setup()

    from django.conf import settings
    # The A4-specific 51-migration schema preserves the pinned 47-migration base
    # and adds Accounts migrations 0002..0005 so UserAddress matches its current model.
    # Use Django's cache session backend (default LocMemCache in this settings
    # module) so force_login and the synthetic cart share a persisted session
    # without requiring an unpinned django_session table.
    settings.SESSION_ENGINE = "django.contrib.sessions.backends.cache"
    # Keep the request thread's connection alive across Django test-client
    # request_started/request_finished close_old_connections signals.
    settings.DATABASES["default"]["CONN_MAX_AGE"] = 60
    return django


def create_fixture(case_name: str, save_address: bool) -> dict:
    from django.contrib.auth import get_user_model
    from django.db import transaction
    from stores.models import Product, Store, Vendor

    User = get_user_model()
    suffix = "201" if save_address else "202"
    with transaction.atomic():
        owner = User.objects.create_user(
            mobile=f"+989121112{suffix}", password="log883-a4-owner-test-only"
        )
        buyer = User.objects.create_user(
            mobile=f"+989121113{suffix}", password="log883-a4-buyer-test-only"
        )
        vendor = Vendor.objects.create(user=owner, name=f"LOG-883 A4 {case_name} vendor")
        store = Store.objects.create(
            vendor=vendor,
            name=f"LOG-883 A4 {case_name} store",
            slug=f"log883-a4-{case_name}",
            neighborhood="log883-a4",
            address="Disposable A4 fixture address",
            phone_number="02100000000",
            is_active=True,
            is_open=True,
            delivery_mode=Store.DELIVERY_FREE,
            min_order_amount=0,
        )
        product = Product.objects.create(
            store=store,
            name=f"LOG-883 A4 {case_name} product",
            price=1000,
            stock=10,
            is_active=True,
        )
    return {
        "case": case_name,
        "save_address": save_address,
        "buyer_user_id": buyer.pk,
        "owner_user_id": owner.pk,
        "store_id": store.pk,
        "product_id": product.pk,
    }


def request_worker(fixture: dict, application_name: str, result: dict, finished: threading.Event):
    from django.db import close_old_connections, connections
    from django.test import Client
    from django.contrib.auth import get_user_model

    close_old_connections()
    conn = connections["default"]
    conn.settings_dict["CONN_MAX_AGE"] = 60
    trace = []
    try:
        conn.ensure_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT pg_backend_pid(), current_setting('application_name')"
            )
            result["checkout_pid"], actual_app = cursor.fetchone()
        if actual_app != application_name:
            raise RuntimeError(
                f"Checkout backend application_name mismatch: {actual_app!r}"
            )

        User = get_user_model()
        buyer = User.objects.get(pk=fixture["buyer_user_id"])
        client = Client()
        client.force_login(buyer)
        session = client.session
        expected_cart = {str(fixture["product_id"]): {"quantity": 1}}
        session["cart"] = expected_cart
        session.save()
        # Verify the exact cookie/session round-trip before exercising Checkout.
        # This catches harness session-backend mismatches as setup failures,
        # rather than misclassifying an empty cart as a Checkout observation.
        persisted_cart = client.session.get("cart")
        if persisted_cart != expected_cart:
            raise RuntimeError(
                "A4 synthetic cart session did not persist across test-client requests"
            )

        payload = {
            "first_name": "آزمایش",
            "last_name": "کاربر",
            "phone_number": "09121111301" if fixture["save_address"] else "09121111302",
            "address": "تهران، خیابان نمونه، پلاک ۱",
        }
        if fixture["save_address"]:
            payload.update({
                "save_address": "on",
                "address_title": "آدرس آزمایش",
                "address_province": "تهران",
                "address_city": "تهران",
            })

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
        result["worker_error"] = f"{type(exc).__name__}: {exc}"
        result["worker_traceback"] = traceback.format_exc()
    finally:
        try:
            conn.close()
        except Exception:
            pass
        finished.set()


def wait_for_checkout_commit(observer, checkout_app: str, holder_pid: int,
                              finished: threading.Event) -> tuple[dict | None, dict | None]:
    deadline = time.monotonic() + WAIT_TIMEOUT_SECONDS
    last_activity = None
    while time.monotonic() < deadline:
        last_activity = observer.execute(
            """
            SELECT pid, application_name, state, wait_event_type, wait_event,
                   query, backend_xid::text AS backend_xid,
                   pg_blocking_pids(pid) AS blocking_pids
              FROM pg_stat_activity
             WHERE application_name = %s
            """,
            [checkout_app],
        ).fetchone()
        if last_activity:
            blockers = last_activity["blocking_pids"] or []
            if (
                last_activity["state"] == "active"
                and last_activity["wait_event_type"] == "Lock"
                and holder_pid in blockers
            ):
                return last_activity, last_activity
        if finished.is_set():
            break
        time.sleep(0.1)
    return None, last_activity


def capture_locks(observer, pids: list[int]) -> list[dict]:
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


def probe_user_nowait(user_id: int, application_name: str) -> dict:
    conn = pg_connect(application_name)
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM accounts_user WHERE id=%s FOR UPDATE NOWAIT",
                [user_id],
            )
            row = cursor.fetchone()
        conn.rollback()
        return {
            "outcome": "USER_LOCK_NOT_HELD_BY_CHECKOUT_AT_PROBE",
            "sqlstate": None,
            "probe_acquired_lock": row is not None,
        }
    except psycopg.errors.LockNotAvailable as exc:
        sqlstate = exc.sqlstate
        conn.rollback()
        if sqlstate != "55P03":
            raise
        return {
            "outcome": "USER_LOCK_HELD_OR_CONFLICTING_AT_PROBE",
            "sqlstate": sqlstate,
            "probe_acquired_lock": False,
        }
    finally:
        conn.close()


def run_case(fixture: dict) -> dict:
    from django.db import connection
    from orders.models import Order, VendorOrder
    from accounts.models import UserAddress

    case = fixture["case"]
    checkout_app = f"log883-a4-checkout-{case}"
    holder_app = f"log883-a4-holder-{case}"
    observer_app = f"log883-a4-observer-{case}"
    probe_app = f"log883-a4-probe-{case}"
    result = {
        **fixture,
        "classification": "INCONCLUSIVE",
        "wait_observed": False,
        "user_probe": None,
    }
    finished = threading.Event()
    worker_result = {}

    os.environ["PGAPPNAME"] = checkout_app
    connection.close()

    holder = pg_connect(holder_app)
    observer = pg_connect(observer_app, autocommit=True)
    thread = None
    try:
        with holder.cursor() as cursor:
            cursor.execute("SELECT pg_backend_pid()")
            holder_pid = cursor.fetchone()["pg_backend_pid"]
            cursor.execute(
                "SELECT id FROM stores_store WHERE id=%s FOR UPDATE",
                [fixture["store_id"]],
            )
        result["holder_pid"] = holder_pid

        thread = threading.Thread(
            target=request_worker,
            args=(fixture, checkout_app, worker_result, finished),
            name=checkout_app,
            daemon=True,
        )
        thread.start()

        activity, last_activity = wait_for_checkout_commit(
            observer, checkout_app, holder_pid, finished
        )
        result["last_activity_before_release"] = last_activity
        if activity:
            query_text = (activity.get("query") or "").strip().upper()
            result["wait_observed"] = query_text.startswith("COMMIT")
            result["commit_wait_activity"] = activity
            result["blockers_exactly_holder"] = (
                activity.get("blocking_pids") == [holder_pid]
            )
            result["checkout_pid_matches_activity"] = (
                worker_result.get("checkout_pid") == activity["pid"]
            )
            result["locks_at_wait"] = capture_locks(
                observer, [holder_pid, activity["pid"]]
            )
            result["client_backends_at_wait"] = observer.execute(
                """
                SELECT pid, application_name, state, wait_event_type, wait_event,
                       query, pg_blocking_pids(pid) AS blocking_pids
                  FROM pg_stat_activity
                 WHERE datname=current_database()
                   AND backend_type='client backend'
                   AND pid <> pg_backend_pid()
                 ORDER BY pid
                """
            ).fetchall()
            expected_pids = sorted([holder_pid, activity["pid"]])
            actual_pids = sorted(
                row["pid"] for row in result["client_backends_at_wait"]
            )
            result["only_expected_client_backends"] = actual_pids == expected_pids
            if (
                result["wait_observed"]
                and result["blockers_exactly_holder"]
                and result["checkout_pid_matches_activity"]
                and result["only_expected_client_backends"]
            ):
                result["user_probe"] = probe_user_nowait(
                    fixture["buyer_user_id"], probe_app
                )
            else:
                result["classification"] = "INCONCLUSIVE_WRONG_WAIT_OR_BLOCKER"
        else:
            result["classification"] = "INCONCLUSIVE_NO_COMMIT_WAIT_OBSERVED"

    finally:
        # Always release Store S so the real Checkout request can finish.
        try:
            holder.rollback()
        finally:
            holder.close()
        if thread is not None:
            thread.join(REQUEST_JOIN_SECONDS)
            result["worker_finished"] = not thread.is_alive()
        observer.close()
        os.environ.pop("PGAPPNAME", None)

    result["worker"] = worker_result
    if not result.get("worker_finished"):
        result["classification"] = "INCONCLUSIVE_CHECKOUT_THREAD_DID_NOT_FINISH"
        return result

    if worker_result.get("http_status") != 302 or not (
        (worker_result.get("location") or "").startswith("/orders/payment/")
    ):
        result["classification"] = "INCONCLUSIVE_CHECKOUT_REQUEST_NOT_SUCCESSFUL"
        return result

    buyer_id = fixture["buyer_user_id"]
    store_id = fixture["store_id"]
    result["post_request_counts"] = {
        "orders_for_buyer": Order.objects.filter(user_id=buyer_id).count(),
        "vendor_orders_for_store": VendorOrder.objects.filter(
            store_id=store_id, order__user_id=buyer_id
        ).count(),
        "saved_addresses_for_buyer": UserAddress.objects.filter(user_id=buyer_id).count(),
    }
    expected_addresses = 1 if fixture["save_address"] else 0
    counts_ok = (
        result["post_request_counts"]["orders_for_buyer"] == 1
        and result["post_request_counts"]["vendor_orders_for_store"] == 1
        and result["post_request_counts"]["saved_addresses_for_buyer"] == expected_addresses
    )
    probe_ok = (result.get("user_probe") or {}).get("outcome") in {
        "USER_LOCK_NOT_HELD_BY_CHECKOUT_AT_PROBE",
        "USER_LOCK_HELD_OR_CONFLICTING_AT_PROBE",
    }
    protocol_ok = (
        result["wait_observed"]
        and result.get("blockers_exactly_holder") is True
        and result.get("checkout_pid_matches_activity") is True
        and result.get("only_expected_client_backends") is True
        and probe_ok
        and counts_ok
    )
    if protocol_ok:
        result["classification"] = result["user_probe"]["outcome"]
        result["protocol_passed"] = True
    else:
        result["classification"] = "INCONCLUSIVE_PROTOCOL_ACCEPTANCE_FAILED"
        result["protocol_passed"] = False
    return result


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    context = assert_disposable_database()
    django = setup_django()

    from django.db import connection

    # Verify the exact three current-schema deferred FK relationships before
    # attempting the runtime observation; catalog flags are not treated as
    # evidence of trigger execution order.
    fk_evidence = verify_deferred_fks()
    fixtures = [
        create_fixture("with-saved-address", True),
        create_fixture("without-saved-address", False),
    ]
    connection.close()

    run_context = {
        "work_package": "LOG-883 / A4",
        "workflow": os.environ.get("GITHUB_WORKFLOW"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "ref": os.environ.get("GITHUB_REF"),
        "commit": os.environ.get("GITHUB_SHA"),
        "database": context["database"],
        "server_version": context["server_version"],
        "server_version_num": context["server_version_num"],
        "postgis_version": context["postgis_version"],
        "django_version": django.get_version(),
        "base_migration_manifest_sha256": os.environ.get("E1_MANIFEST_SHA256"),
        "a4_migration_manifest_sha256": os.environ.get("A4_MANIFEST_SHA256"),
        "migration_count": 51,
        "scope": (
            "Real orders.views.order_create through Django test Client; one Store holder; "
            "COMMIT wait observation; independent User FOR UPDATE NOWAIT probe; "
            "two cases with/without optional saved-address insert."
        ),
        "not_a_deadlock_test": True,
    }
    (OUTPUT / "run-context.json").write_text(
        json.dumps(run_context, indent=2, default=str) + "\n"
    )
    (OUTPUT / "a4-current-schema-fk-preflight.json").write_text(
        json.dumps(fk_evidence, indent=2, default=str) + "\n"
    )

    results = []
    for fixture in fixtures:
        print(f"Starting bounded A4 case: {fixture['case']}")
        result = run_case(fixture)
        results.append(result)
        print(json.dumps(result, indent=2, default=str))
        if result.get("worker_finished") is False:
            print("Stopping after a Checkout worker failed to terminate; no overlapping case will start.")
            break

    overall_passed = len(results) == 2 and all(
        item.get("protocol_passed") is True for item in results
    )
    report = {
        "work_package": "LOG-883 / A4",
        "overall_passed": overall_passed,
        "acceptance_meaning": (
            "Both real Checkout variants reached a verified COMMIT wait behind the "
            "Store holder, the independent NOWAIT probe completed, and each Checkout "
            "committed after Store release. Either User probe outcome is valid evidence."
        ),
        "reverse_user_edge_observed": any(
            (item.get("user_probe") or {}).get("outcome")
            == "USER_LOCK_HELD_OR_CONFLICTING_AT_PROBE"
            for item in results
        ),
        "cases": results,
        "limitations": [
            "This is an observation for the exact source commit, fixture and PostgreSQL plan.",
            "A 55P03 result indicates a conflicting User lock at probe time; it does not by itself prove a deadlock.",
            "A successful NOWAIT probe means no conflicting User lock was present at that observation point.",
            "No reciprocal deadlock schedule, application code change or production database was used.",
            "The workflow's job-local PostgreSQL service is disposable and is destroyed with the job.",
        ],
    }
    (OUTPUT / "a4-observation-report.json").write_text(
        json.dumps(report, indent=2, default=str) + "\n"
    )

    # Hash every evidence file after all outputs have been written.
    import hashlib
    entries = []
    for path in sorted(OUTPUT.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS":
            entries.append(
                f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}"
            )
    (OUTPUT / "SHA256SUMS").write_text("\n".join(entries) + "\n")
    print(json.dumps({
        "overall_passed": overall_passed,
        "reverse_user_edge_observed": report["reverse_user_edge_observed"],
        "artifact_directory": str(OUTPUT),
    }, indent=2))
    if not overall_passed:
        fail("A4 protocol acceptance failed; inspect the uploaded partial evidence")


if __name__ == "__main__":
    main()
