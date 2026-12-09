"""LOG-897: real Checkout versus real Store membership-service lock experiment.

Manual-only disposable PostgreSQL harness. The real deferred Order.user FK check
is staged IMMEDIATE then DEFERRED before VendorOrder INSERT, earlier than its
natural COMMIT timing, to create a controlled interleaving. Results are limited
to that schedule and are not production-frequency claims. Return inspection is
SQL compilation plus EXPLAIN without ANALYZE only.
"""
import hashlib
import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import psycopg
import wp02_a4_checkout_fk_order_observation as a4

OUT = Path(os.environ["LOG897_OUTPUT_DIR"])
WAIT = 60
JOIN = 90
POLL = 0.025


def exc_state(exc):
    seen = set()
    cur = exc
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        value = getattr(cur, "sqlstate", None) or getattr(cur, "pgcode", None)
        if value:
            return value
        cur = getattr(cur, "__cause__", None) or getattr(cur, "__context__", None)
    return None


def activity(conn, pid):
    return conn.execute(
        """SELECT pid, application_name, state, wait_event_type, wait_event,
                  backend_xid::text AS xid, pg_blocking_pids(pid) AS blockers
             FROM pg_stat_activity WHERE pid=%s""", [pid]
    ).fetchone()


def lock_rows(conn, pids):
    return conn.execute(
        """SELECT pid, locktype,
                  CASE WHEN relation IS NULL THEN NULL ELSE relation::regclass::text END AS relation,
                  page, tuple, transactionid::text AS xid, mode, granted
             FROM pg_locks WHERE pid=ANY(%s) ORDER BY pid, locktype, relation, mode""",
        [pids],
    ).fetchall()


def create_fixture(case):
    from django.db import transaction
    from django.contrib.auth import get_user_model
    from stores.models import Product, Store, StoreMembership, Vendor

    User = get_user_model()
    suffix = "201" if case == "add_store_member" else "202"
    with transaction.atomic():
        owner = User.objects.create_user(mobile="+989121112" + suffix, password="log897-owner")
        buyer = User.objects.create_user(mobile="+989121113" + suffix, password="log897-buyer")
        vendor = Vendor.objects.create(user=owner, name="LOG-897 " + case)
        store = Store.objects.create(
            vendor=vendor, name="LOG-897 " + case, slug="log897-" + case,
            neighborhood="disposable", address="disposable", phone_number="02100000000",
            is_active=True, is_open=True, delivery_mode=Store.DELIVERY_FREE,
            min_order_amount=0,
        )
        product = Product.objects.create(
            store=store, name="LOG-897 product " + case, price=1000, stock=10, is_active=True
        )
        StoreMembership.objects.create(
            store=store, user=owner, role=StoreMembership.Role.OWNER, is_active=True
        )
        if case == "reactivate_store_member":
            StoreMembership.objects.create(
                store=store, user=buyer, role=StoreMembership.Role.MANAGER, is_active=False
            )
    return {"case": case, "owner": owner.pk, "buyer": buyer.pk, "store": store.pk,
            "product": product.pk, "mobile": buyer.mobile}


def checkout_worker(f, app, fk_name, result, staged, resume, done):
    from django.contrib.auth import get_user_model
    from django.db import close_old_connections, connections
    from django.test import Client

    close_old_connections()
    db = connections["default"]
    db.settings_dict["CONN_MAX_AGE"] = 60
    forced = False
    try:
        db.ensure_connection()
        with db.cursor() as cur:
            cur.execute("SELECT set_config('application_name', %s, false)", [app])
            cur.execute("SET deadlock_timeout='5s'")
            cur.execute("SELECT pg_backend_pid()")
            result["pid"] = cur.fetchone()[0]
        buyer = get_user_model().objects.get(pk=f["buyer"])
        client = Client()
        client.force_login(buyer)
        session = client.session
        cart = {str(f["product"]): {"quantity": 1}}
        session["cart"] = cart
        session.save()
        if client.session.get("cart") != cart:
            raise RuntimeError("Synthetic cart session did not persist")

        def wrapper(execute, sql, params, many, context):
            nonlocal forced
            if not forced and sql.strip().lower().startswith('insert into "orders_vendororder"'):
                quoted = db.ops.quote_name(fk_name)
                execute("SET CONSTRAINTS " + quoted + " IMMEDIATE", None, False, context)
                execute("SET CONSTRAINTS " + quoted + " DEFERRED", None, False, context)
                forced = True
                result["deferred_user_fk_staged"] = True
                staged.set()
                if not resume.wait(100):
                    raise TimeoutError("Checkout pause release timed out")
            return execute(sql, params, many, context)

        with db.execute_wrapper(wrapper):
            response = client.post("/orders/create/", data={
                "first_name": "آزمایش",
                "last_name": "کاربر",
                "phone_number": "09121111302",
                "address": "تهران، خیابان نمونه، پلاک ۱",
            }, follow=False)
        result["http_status"] = response.status_code
        result["location"] = response.get("Location")
        result["deferred_user_fk_staged"] = forced
        result["checkout_success_redirect"] = (
            response.status_code == 302
            and (response.get("Location") or "").startswith("/orders/payment/")
        )
        if not result["checkout_success_redirect"]:
            context = response.context
            if context:
                context = context[-1]
                form = context.get("form")
                if form is not None:
                    result["form_errors"] = {
                        name: [str(error) for error in errors]
                        for name, errors in form.errors.items()
                    }
                result["cart_errors"] = [
                    str(error) for error in context.get("cart_errors", [])
                ]
    except BaseException as exc:
        result.update(error=type(exc).__name__ + ": " + str(exc),
                      sqlstate=exc_state(exc), traceback=traceback.format_exc())
    finally:
        try:
            db.close()
        except Exception:
            pass
        done.set()


def member_worker(f, app, result, started, done):
    from django.contrib.auth import get_user_model
    from django.db import close_old_connections, connections
    from stores.models import Store
    from stores.services import add_store_member, reactivate_store_member

    close_old_connections()
    db = connections["default"]
    db.settings_dict["CONN_MAX_AGE"] = 60
    try:
        db.ensure_connection()
        with db.cursor() as cur:
            cur.execute("SELECT set_config('application_name', %s, false)", [app])
            cur.execute("SET deadlock_timeout='5s'")
            cur.execute("SELECT pg_backend_pid()")
            result["pid"] = cur.fetchone()[0]
        User = get_user_model()
        actor = User.objects.get(pk=f["owner"])
        buyer = User.objects.get(pk=f["buyer"])
        store = Store.objects.get(pk=f["store"])
        started.set()
        if f["case"] == "add_store_member":
            member = add_store_member(actor=actor, store=store, mobile=f["mobile"], role="MANAGER")
        else:
            member = reactivate_store_member(actor=actor, store=store, member_user=buyer)
        result.update(completed=True, membership_id=member.pk)
    except BaseException as exc:
        result.update(error=type(exc).__name__ + ": " + str(exc),
                      sqlstate=exc_state(exc), traceback=traceback.format_exc())
    finally:
        try:
            db.close()
        except Exception:
            pass
        done.set()


def run_case(case):
    from django.db import connection

    f = create_fixture(case)
    fk = next(row for row in a4.verify_deferred_fks()
              if row["referencing_table"] == "orders_order"
              and row["referencing_columns"] == ["user_id"]
              and row["referenced_table"] == "accounts_user")
    checkout_app = "log897-" + case + "-checkout"
    member_app = "log897-" + case + "-member"
    observer_app = "log897-" + case + "-observer"
    staged, resume, cdone, mstarted, mdone = (threading.Event() for _ in range(5))
    cr, mr = {}, {}
    ct = mt = None
    observer = a4.pg_connect(observer_app, autocommit=True)
    report = {"case": case, "fixture": f, "outcome": "INCONCLUSIVE", "deadlock_proven": False}
    try:
        ct = threading.Thread(target=checkout_worker,
            args=(f, checkout_app, fk["constraint_name"], cr, staged, resume, cdone), daemon=True)
        ct.start()
        if not staged.wait(WAIT):
            if cdone.is_set():
                raise RuntimeError(
                    "Checkout worker finished before deferred User FK staging: "
                    + json.dumps(cr, ensure_ascii=False, default=str)
                )
            raise RuntimeError("Checkout did not stage the real deferred User FK before timeout")
        cpid = cr.get("pid")
        if not cpid:
            raise RuntimeError("Checkout backend PID was not captured")

        probe = a4.pg_connect(checkout_app + "-user-probe")
        try:
            try:
                probe.execute("SELECT id FROM accounts_user WHERE id=%s FOR UPDATE NOWAIT",
                              [f["buyer"]]).fetchone()
                probe.rollback()
                report["user_nowait"] = "ACQUIRED_UNEXPECTEDLY"
            except psycopg.errors.LockNotAvailable as exc:
                probe.rollback()
                report["user_nowait"] = exc.sqlstate
        finally:
            probe.close()
        if report["user_nowait"] != "55P03":
            raise RuntimeError("Checkout buyer User KEY SHARE was not confirmed")

        mt = threading.Thread(target=member_worker,
            args=(f, member_app, mr, mstarted, mdone), daemon=True)
        mt.start()
        if not mstarted.wait(WAIT):
            raise RuntimeError("Member worker did not start")
        deadline = time.monotonic() + WAIT
        member_wait = None
        while time.monotonic() < deadline:
            if mr.get("pid"):
                member_wait = activity(observer, mr["pid"])
                if member_wait and member_wait["wait_event_type"] == "Lock" and cpid in (member_wait["blockers"] or []):
                    break
            if mdone.is_set():
                break
            time.sleep(POLL)
        report["member_wait_snapshot"] = member_wait
        if not (member_wait and member_wait["wait_event_type"] == "Lock"
                and cpid in (member_wait["blockers"] or [])):
            raise RuntimeError("Real member service did not wait on Checkout buyer User")

        probe = a4.pg_connect(checkout_app + "-store-probe")
        try:
            try:
                probe.execute("SELECT id FROM stores_store WHERE id=%s FOR UPDATE NOWAIT",
                              [f["store"]]).fetchone()
                probe.rollback()
                report["store_nowait"] = "ACQUIRED_UNEXPECTEDLY"
            except psycopg.errors.LockNotAvailable as exc:
                probe.rollback()
                report["store_nowait"] = exc.sqlstate
        finally:
            probe.close()
        if report["store_nowait"] != "55P03":
            raise RuntimeError("Member service Store FOR UPDATE lock was not confirmed")

        resume.set()
        deadline = time.monotonic() + WAIT
        reciprocal = None
        while time.monotonic() < deadline:
            ca = activity(observer, cpid)
            ma = activity(observer, mr["pid"])
            if (ca and ma and ca["wait_event_type"] == "Lock" and ma["wait_event_type"] == "Lock"
                    and mr["pid"] in (ca["blockers"] or []) and cpid in (ma["blockers"] or [])):
                reciprocal = {"checkout": ca, "member": ma}
                break
            if cdone.is_set() and mdone.is_set():
                break
            time.sleep(POLL)
        report["reciprocal_wait_graph"] = reciprocal
        report["locks_at_reciprocal_wait"] = lock_rows(observer, [cpid, mr["pid"]]) if reciprocal else []
        ct.join(JOIN)
        mt.join(JOIN)
        report["workers_finished"] = not ct.is_alive() and not mt.is_alive()
        report["checkout_worker"], report["member_worker"] = cr, mr
        report["worker_sqlstates"] = [cr.get("sqlstate"), mr.get("sqlstate")]
        report["deadlock_proven"] = (
            "40P01" in report["worker_sqlstates"]
            and report["user_nowait"] == "55P03"
            and report["store_nowait"] == "55P03"
            and cr.get("deferred_user_fk_staged") is True
            and reciprocal is not None
        )
        report["outcome"] = ("DEADLOCK_REPRODUCED_CONTROLLED_INTERLEAVING"
            if report["deadlock_proven"] else
            "RECIPROCAL_WAIT_WITHOUT_40P01" if reciprocal else "NO_RECIPROCAL_WAIT_GRAPH")
    except BaseException as exc:
        report["harness_error"] = type(exc).__name__ + ": " + str(exc)
        report["harness_traceback"] = traceback.format_exc()
    finally:
        resume.set()
        for thread in (ct, mt):
            if thread:
                thread.join(JOIN)
        report["checkout_thread_finished"] = ct is None or not ct.is_alive()
        report["member_thread_finished"] = mt is None or not mt.is_alive()
        report["workers_finished"] = (
            report["checkout_thread_finished"] and report["member_thread_finished"]
        )
        report["member_worker_started"] = mt is not None
        report["checkout_worker"], report["member_worker"] = cr, mr
        try:
            observer.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE application_name=ANY(%s) AND pid<>pg_backend_pid()",
                [[checkout_app, member_app]],
            )
        except Exception as exc:
            report["cleanup_error"] = str(exc)
        observer.close()
        try:
            connection.close()
        except Exception:
            pass

    cleanup = a4.pg_connect("log897-" + case + "-cleanup", autocommit=True)
    try:
        residual = cleanup.execute(
            "SELECT pid, application_name FROM pg_stat_activity "
            "WHERE application_name=ANY(%s) AND pid<>pg_backend_pid()",
            [[checkout_app, member_app, observer_app]],
        ).fetchall()
        report["residual_experiment_backends"] = residual
        report["cleanup_passed"] = not residual and report.get("workers_finished", False)
    finally:
        cleanup.close()
    if not report["cleanup_passed"]:
        report["outcome"] = "INCONCLUSIVE_CLEANUP_FAILURE"
    elif report.get("harness_error"):
        report["outcome"] = (
            "INCONCLUSIVE_CHECKOUT_PRECONDITION"
            if "Checkout worker finished before deferred User FK staging" in report["harness_error"]
            else "INCONCLUSIVE_HARNESS_ERROR"
        )
    return report


def return_inspection_sql_audit():
    from django.db import connection, transaction
    from stores.models import StoreReturnReceipt

    qs = (StoreReturnReceipt.objects.select_for_update()
          .select_related("store", "vendor_order", "fulfillment_authorization")
          .filter(pk=-987654321))
    result = {"scope": "ORM SQL compilation and EXPLAIN only; no service call or runtime lock claim",
              "explain_analyze": False}
    try:
        # Django requires select_for_update SQL compilation to occur inside
        # transaction.atomic(), even though EXPLAIN does not execute the query.
        with transaction.atomic():
            sql, params = qs.query.sql_with_params()
            result["sql"] = sql
            result["sql_sha256"] = hashlib.sha256(sql.encode()).hexdigest()
            with connection.cursor() as cur:
                rendered = cur.cursor.mogrify(sql, params)
                if isinstance(rendered, bytes):
                    rendered = rendered.decode("utf-8")
                cur.execute("EXPLAIN (FORMAT JSON, VERBOSE, COSTS, SETTINGS) " + rendered)
                result["plan"] = cur.fetchone()[0]
        result["explain_succeeded"] = True
    except Exception as exc:
        result["explain_succeeded"] = False
        result["explain_error"] = type(exc).__name__ + ": " + str(exc)
        result["sqlstate"] = exc_state(exc)
    result["joined_models"] = ["StoreReturnReceipt", "Store", "VendorOrder",
                               "VendorOrderFulfillmentAuthorization"]
    result["parent_order_explicitly_joined"] = False
    return result


def main():
    if os.environ.get("PGHOST") != "127.0.0.1" or os.environ.get("PGDATABASE") != a4.EXPECTED_DATABASE:
        raise RuntimeError("Refusing anything except the pinned job-local disposable database")
    a4.setup_django()
    from django.test.utils import setup_test_environment
    setup_test_environment()
    identity = a4.assert_disposable_database()
    report = {"work_package": "LOG-897", "database": identity["database"],
              "server_version": identity["server_version"],
              "postgis_version": identity["postgis_version"], "migration_count": 51,
              "controlled_schedule_limit": "The real deferred Order.user FK check is staged IMMEDIATE then DEFERRED before VendorOrder INSERT, earlier than natural COMMIT timing.",
              "membership_cases": []}
    for case in ("add_store_member", "reactivate_store_member"):
        item = run_case(case)
        report["membership_cases"].append(item)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / (case + "-report.json")).write_text(
            json.dumps(item, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    report["return_inspection_sql_audit"] = return_inspection_sql_audit()
    report["overall_audit_passed"] = (
        report["return_inspection_sql_audit"].get("explain_succeeded") is True
    )
    report["overall_cleanup_passed"] = all(
        item.get("cleanup_passed", False) for item in report["membership_cases"])
    report["deadlock_proofs"] = {item["case"]: item.get("deadlock_proven", False)
                                 for item in report["membership_cases"]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "log897-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    if not report["overall_cleanup_passed"]:
        raise SystemExit(2)
    if not report["overall_audit_passed"]:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
