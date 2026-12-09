"""LOG-898: runtime row-lock footprint and one-way serialization for return inspection.

This is a manual-only experiment on a fresh job-local disposable PostgreSQL DB.
It invokes the real Store inspection and Order-first return-receipt services.
It is deliberately NOT a deadlock reproduction: the expected graph is one-way
(Order-first writer waits on inspection; inspection does not wait on Order).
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import psycopg
import wp02_a4_checkout_fk_order_observation as a4

OUT = Path(os.environ["LOG898_OUTPUT_DIR"])
WAIT = 45
JOIN = 60
POLL = 0.025


def sqlstate(exc):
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
                  query, backend_xid::text AS xid, pg_blocking_pids(pid) AS blockers
             FROM pg_stat_activity WHERE pid=%s""",
        [pid],
    ).fetchone()


def lock_rows(conn, pids):
    return conn.execute(
        """SELECT pid, locktype,
                  CASE WHEN relation IS NULL THEN NULL ELSE relation::regclass::text END AS relation,
                  page, tuple, transactionid::text AS xid, mode, granted
             FROM pg_locks WHERE pid=ANY(%s)
             ORDER BY pid, locktype, relation, mode""",
        [pids],
    ).fetchall()


def create_fixture():
    from django.db import transaction
    from django.contrib.auth import get_user_model
    from orders.models import (
        Order, VendorOrder, VendorOrderFulfillmentAuthorization,
    )
    from stores.models import Store, StoreMembership, Vendor
    from stores.services import record_store_return_receipt

    User = get_user_model()
    with transaction.atomic():
        actor = User.objects.create_user(
            mobile="+989121122901", password="log898-disposable-only"
        )
        vendor = Vendor.objects.create(
            user=actor, name="LOG-898 disposable vendor", is_active=True
        )
        store = Store.objects.create(
            vendor=vendor,
            name="LOG-898 disposable store",
            slug="log898-disposable-store",
            neighborhood="disposable",
            address="Disposable LOG-898 address",
            phone_number="02100000000",
            is_active=True,
            is_open=True,
            delivery_mode=Store.DELIVERY_FREE,
            min_order_amount=0,
        )
        StoreMembership.objects.create(
            store=store, user=actor, role=StoreMembership.Role.OWNER, is_active=True
        )
        order = Order.objects.create(
            user=actor,
            first_name="آزمایش",
            last_name="کاربر",
            phone_number="09121111201",
            address="نشانی آزمایشی",
            paid=True,
        )
        # This is a pre-seeded historical shipped state in a disposable DB.
        # The experiment does not test the shipment/custody transition.
        vendor_order = VendorOrder.objects.create(
            order=order, store=store, status="shipped"
        )
        snapshot = {"schema": "log898.disposable-authorization/v1"}
        snapshot_hash = hashlib.sha256(
            json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        authorization = VendorOrderFulfillmentAuthorization(
            vendor_order=vendor_order,
            generation=1,
            idempotency_key="log898-disposable-authorization",
            status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
            snapshot=snapshot,
            snapshot_sha256=snapshot_hash,
            authorized_by=actor,
        )
        # The model intentionally restricts creation to its service. For this
        # isolated lock fixture, use the model's explicit harness-only creation
        # escape hatch and still record its normal activation outbox event.
        authorization._allow_creation = True
        authorization.save(force_insert=True)
        authorization.record_lifecycle_event(
            event_type="authorization.activated", lifecycle_version=1
        )
        # Seed the initial receipt through the real Order-first service too.
        receipt = record_store_return_receipt(
            actor=actor,
            store=store,
            vendor_order=vendor_order,
            fulfillment_authorization=authorization,
            shipment_ref="log898-initial-shipment",
            return_attempt_ref="log898-initial-attempt",
            idempotency_key="log898-initial-receipt",
        )
    return {
        "actor_id": actor.pk,
        "store_id": store.pk,
        "order_id": order.pk,
        "vendor_order_id": vendor_order.pk,
        "authorization_id": authorization.pk,
        "receipt_id": receipt.pk,
    }


def sql_and_plan_audit(receipt_id):
    from django.db import connection, transaction
    from stores.models import StoreReturnReceipt

    qs = (
        StoreReturnReceipt.objects.select_for_update()
        .select_related("store", "vendor_order", "fulfillment_authorization")
        .filter(pk=receipt_id)
    )
    result = {
        "scope": "exact ORM SQL plus plain EXPLAIN; no ANALYZE and no service execution",
        "explain_analyze": False,
        "parent_order_explicitly_joined": False,
    }
    try:
        with transaction.atomic():
            sql, params = qs.query.sql_with_params()
            result["sql"] = sql
            result["sql_sha256"] = hashlib.sha256(sql.encode()).hexdigest()
            with connection.cursor() as cur:
                rendered = cur.cursor.mogrify(sql, params)
                if isinstance(rendered, bytes):
                    rendered = rendered.decode("utf-8")
                cur.execute(
                    "EXPLAIN (FORMAT JSON, VERBOSE, COSTS, SETTINGS) " + rendered
                )
                result["plan"] = cur.fetchone()[0]
        low = sql.lower()
        result["has_for_update"] = "for update" in low
        result["joined_relation_flags"] = {
            "receipt": "stores_storereturnreceipt" in low,
            "store": "stores_store" in low,
            "vendor_order": "orders_vendororder" in low,
            "authorization": "orders_vendororderfulfillmentauthorization" in low,
            "parent_order": "orders_order" in low,
        }
        result["explain_succeeded"] = True
    except Exception as exc:
        result.update(
            explain_succeeded=False,
            explain_error=f"{type(exc).__name__}: {exc}",
            sqlstate=sqlstate(exc),
        )
    result["sql_shape_passed"] = (
        result.get("has_for_update") is True
        and all(result.get("joined_relation_flags", {}).get(key) is True
                for key in ("receipt", "store", "vendor_order", "authorization"))
        and result.get("joined_relation_flags", {}).get("parent_order") is False
    )
    return result


def nowait_probe(table, row_id, app):
    conn = a4.pg_connect(app)
    try:
        try:
            conn.execute(
                f"SELECT id FROM {table} WHERE id=%s FOR UPDATE NOWAIT", [row_id]
            ).fetchone()
            conn.rollback()
            return "ACQUIRED"
        except psycopg.errors.LockNotAvailable as exc:
            conn.rollback()
            return exc.sqlstate
    finally:
        conn.close()


def inspection_worker(fixture, result, query_paused, release, done):
    from django.db import close_old_connections, connections
    from django.contrib.auth import get_user_model
    from stores.models import StoreReturnReceipt
    from stores.services import record_store_return_inspection

    close_old_connections()
    db = connections["default"]
    db.settings_dict["CONN_MAX_AGE"] = 60
    app = "log898-inspection"
    try:
        db.ensure_connection()
        with db.cursor() as cur:
            cur.execute("SELECT set_config('application_name', %s, false)", [app])
            cur.execute("SELECT pg_backend_pid()")
            result["pid"] = cur.fetchone()[0]
        actor = get_user_model().objects.get(pk=fixture["actor_id"])
        receipt = StoreReturnReceipt.objects.get(pk=fixture["receipt_id"])

        def pause_after_locking_select(execute, sql, params, many, context):
            value = execute(sql, params, many, context)
            low = sql.lower()
            if (
                not result.get("locking_select_seen")
                and "stores_storereturnreceipt" in low
                and "for update" in low
            ):
                result["locking_select_seen"] = True
                result["locking_select_sql"] = sql
                query_paused.set()
                if not release.wait(JOIN):
                    raise TimeoutError("Inspection pause was not released")
            return value

        with db.execute_wrapper(pause_after_locking_select):
            inspection = record_store_return_inspection(
                actor=actor,
                receipt=receipt,
                result="PASSED",
                idempotency_key="log898-inspection-result",
            )
        result.update(completed=True, inspection_id=inspection.pk)
    except BaseException as exc:
        result.update(
            error=f"{type(exc).__name__}: {exc}",
            sqlstate=sqlstate(exc),
            traceback=traceback.format_exc(),
        )
    finally:
        try:
            db.close()
        except Exception:
            pass
        done.set()


def order_first_writer(fixture, result, started, done):
    from django.db import close_old_connections, connections
    from django.contrib.auth import get_user_model
    from orders.models import VendorOrder, VendorOrderFulfillmentAuthorization
    from stores.models import Store
    from stores.services import record_store_return_receipt

    close_old_connections()
    db = connections["default"]
    db.settings_dict["CONN_MAX_AGE"] = 60
    app = "log898-order-writer"
    try:
        db.ensure_connection()
        with db.cursor() as cur:
            cur.execute("SELECT set_config('application_name', %s, false)", [app])
            cur.execute("SELECT pg_backend_pid()")
            result["pid"] = cur.fetchone()[0]
        actor = get_user_model().objects.get(pk=fixture["actor_id"])
        store = Store.objects.get(pk=fixture["store_id"])
        vendor_order = VendorOrder.objects.get(pk=fixture["vendor_order_id"])
        authorization = VendorOrderFulfillmentAuthorization.objects.get(
            pk=fixture["authorization_id"]
        )
        started.set()
        receipt = record_store_return_receipt(
            actor=actor,
            store=store,
            vendor_order=vendor_order,
            fulfillment_authorization=authorization,
            shipment_ref="log898-second-shipment",
            return_attempt_ref="log898-second-attempt",
            idempotency_key="log898-second-receipt",
        )
        result.update(completed=True, receipt_id=receipt.pk)
    except BaseException as exc:
        result.update(
            error=f"{type(exc).__name__}: {exc}",
            sqlstate=sqlstate(exc),
            traceback=traceback.format_exc(),
        )
    finally:
        try:
            db.close()
        except Exception:
            pass
        done.set()


def main():
    if (
        os.environ.get("PGHOST") != "127.0.0.1"
        or os.environ.get("PGDATABASE") != a4.EXPECTED_DATABASE
    ):
        raise RuntimeError(
            "Refusing anything except the pinned job-local disposable database"
        )
    a4.setup_django()
    identity = a4.assert_disposable_database()
    fixture = create_fixture()
    report = {
        "work_package": "LOG-898",
        "database": identity["database"],
        "server_version": identity["server_version"],
        "postgis_version": identity["postgis_version"],
        "fixture": fixture,
        "experiment_kind": "runtime lock-footprint and one-way serialization; not a deadlock reproduction",
        "expected_direction": "Order-first receipt writer waits on inspection-held VendorOrder/Store; inspection has no Order wait edge",
        "deadlock_claim": False,
    }
    report["sql_plan_audit"] = sql_and_plan_audit(fixture["receipt_id"])
    query_paused, release, inspection_done, writer_started, writer_done = (
        threading.Event() for _ in range(5)
    )
    inspection_result, writer_result = {}, {}
    inspection_thread = writer_thread = None
    observer = a4.pg_connect("log898-observer", autocommit=True)
    probes = {}
    try:
        inspection_thread = threading.Thread(
            target=inspection_worker,
            args=(fixture, inspection_result, query_paused, release, inspection_done),
            daemon=True,
        )
        inspection_thread.start()
        if not query_paused.wait(WAIT):
            if inspection_done.is_set():
                raise RuntimeError(
                    "Inspection service finished before the joined locking SELECT pause: "
                    + json.dumps(inspection_result, ensure_ascii=False, default=str)
                )
            raise RuntimeError("Inspection joined locking SELECT was not observed")

        inspection_pid = inspection_result.get("pid")
        if not inspection_pid:
            raise RuntimeError("Inspection backend PID was not captured")

        targets = {
            "receipt": ("stores_storereturnreceipt", fixture["receipt_id"]),
            "store": ("stores_store", fixture["store_id"]),
            "vendor_order": ("orders_vendororder", fixture["vendor_order_id"]),
            "authorization": (
                "orders_vendororderfulfillmentauthorization",
                fixture["authorization_id"],
            ),
            "parent_order": ("orders_order", fixture["order_id"]),
        }
        probes = {}
        for label, (table, row_id) in targets.items():
            probes[label] = nowait_probe(table, row_id, "log898-probe-" + label)
        report["nowait_lock_probes_before_writer"] = probes
        report["inspection_activity_while_paused"] = activity(observer, inspection_pid)
        report["inspection_lock_rows_while_paused"] = lock_rows(
            observer, [inspection_pid]
        )

        writer_thread = threading.Thread(
            target=order_first_writer,
            args=(fixture, writer_result, writer_started, writer_done),
            daemon=True,
        )
        writer_thread.start()
        if not writer_started.wait(WAIT):
            raise RuntimeError("Order-first writer did not reach service invocation")

        deadline = time.monotonic() + WAIT
        writer_wait = None
        while time.monotonic() < deadline:
            writer_pid = writer_result.get("pid")
            if writer_pid:
                writer_wait = activity(observer, writer_pid)
                if (
                    writer_wait
                    and writer_wait["wait_event_type"] == "Lock"
                    and inspection_pid in (writer_wait["blockers"] or [])
                ):
                    break
            if writer_done.is_set():
                break
            time.sleep(POLL)
        report["order_first_writer_wait_snapshot"] = writer_wait
        report["inspection_activity_during_writer_wait"] = activity(
            observer, inspection_pid
        )
        report["writer_wait_query_targets_vendor_order"] = (
            "orders_vendororder" in (writer_wait.get("query") or "").lower()
            if writer_wait else False
        )
        if (
            writer_result.get("pid")
            and writer_wait
            and writer_wait.get("wait_event_type") == "Lock"
            and inspection_pid in (writer_wait.get("blockers") or [])
        ):
            report["order_nowait_while_writer_waits"] = nowait_probe(
                "orders_order", fixture["order_id"], "log898-probe-writer-order"
            )
        report["lock_rows_at_writer_wait"] = (
            lock_rows(observer, [inspection_pid, writer_result["pid"]])
            if writer_result.get("pid") else []
        )
        report["one_way_wait_observed"] = bool(
            writer_wait
            and writer_wait.get("wait_event_type") == "Lock"
            and inspection_pid in (writer_wait.get("blockers") or [])
            and report.get("writer_wait_query_targets_vendor_order") is True
            and not (activity(observer, inspection_pid) or {}).get("blockers")
        )
    except BaseException as exc:
        report["harness_error"] = f"{type(exc).__name__}: {exc}"
        report["harness_traceback"] = traceback.format_exc()
    finally:
        release.set()
        for thread in (inspection_thread, writer_thread):
            if thread:
                thread.join(JOIN)
        report["inspection_thread_finished"] = (
            inspection_thread is None or not inspection_thread.is_alive()
        )
        report["writer_thread_finished"] = (
            writer_thread is None or not writer_thread.is_alive()
        )
        report["inspection_worker"] = inspection_result
        report["order_first_writer"] = writer_result
        try:
            observer.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE application_name LIKE 'log898-%' AND pid<>pg_backend_pid()"
            )
        except Exception as exc:
            report["termination_error"] = str(exc)
        observer.close()

    cleanup = a4.pg_connect("log898-cleanup", autocommit=True)
    try:
        residual = cleanup.execute(
            "SELECT pid, application_name FROM pg_stat_activity "
            "WHERE application_name LIKE 'log898-%' AND pid<>pg_backend_pid()"
        ).fetchall()
        report["residual_experiment_backends"] = residual
        report["overall_cleanup_passed"] = (
            report["inspection_thread_finished"]
            and report["writer_thread_finished"]
            and not residual
        )
    finally:
        cleanup.close()

    from stores.models import StoreReturnInspection, StoreReturnReceipt
    report["final_evidence_counts"] = {
        "receipts_for_store": StoreReturnReceipt.objects.filter(
            store_id=fixture["store_id"]
        ).count(),
        "inspections_for_store_receipt": StoreReturnInspection.objects.filter(
            receipt_id=fixture["receipt_id"]
        ).count(),
    }
    report["row_lock_footprint_confirmed"] = (
        probes.get("receipt") == "55P03"
        and probes.get("store") == "55P03"
        and probes.get("vendor_order") == "55P03"
        and probes.get("authorization") == "55P03"
        and probes.get("parent_order") == "ACQUIRED"
    )
    report["writer_order_lock_confirmed"] = (
        report.get("order_nowait_while_writer_waits") == "55P03"
    )
    report["workers_succeeded"] = (
        inspection_result.get("completed") is True
        and writer_result.get("completed") is True
        and not inspection_result.get("sqlstate") == "40P01"
        and not writer_result.get("sqlstate") == "40P01"
    )
    report["overall_audit_passed"] = (
        report["sql_plan_audit"].get("explain_succeeded") is True
        and report["sql_plan_audit"].get("sql_shape_passed") is True
        and report["row_lock_footprint_confirmed"]
        and report.get("one_way_wait_observed") is True
        and report["writer_order_lock_confirmed"]
        and report["workers_succeeded"]
        and report["final_evidence_counts"]["receipts_for_store"] == 2
        and report["final_evidence_counts"]["inspections_for_store_receipt"] == 1
        and report["overall_cleanup_passed"]
    )
    report["outcome"] = (
        "ONE_WAY_SERIALIZATION_OBSERVED"
        if report["overall_audit_passed"]
        else "INCONCLUSIVE_OR_AUDIT_FAILED"
    )
    report["interpretation"] = (
        "The real Order-first receipt writer waited on the inspection transaction; "
        "the inspection transaction had no observed wait edge on the parent Order. "
        "This is one-way serialization for this exact disposable schedule, not a deadlock proof "
        "and not a claim about all production interleavings."
    )

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "log898-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    if not report["overall_cleanup_passed"]:
        raise SystemExit(2)
    if not report["overall_audit_passed"]:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
