"""LOG-867: C1 two-connection test, first-Store registration vs ownership transfer.

Specification: LOGISTICS_ARCHITECTURE.md, LOG-865 S.1. Test-only; it changes no
application behaviour. It is meant for a disposable PostgreSQL 18 database whose
server runs with ``log_lock_waits=on`` and a long ``deadlock_timeout`` (the
workflow ``c1-registration-vs-transfer.yml`` arranges this).

R   the real ``stores.views.store_register`` view, called with a valid POST, as
    user N (who has no Vendor). It is paused after its final
    ``stores_storeweeklyhours`` INSERT and before the view's atomic block ends.
T   the real ``transfer_store_ownership(actor=A, store=S, new_owner=N)``.
obs a third, independent psycopg connection (autocommit).

The test records what it observes and classifies it. Only harness failures make
the test fail; "deadlock observed" and "no cycle" are both valid recorded results.
A harness timeout, 55P03 or 57014 is never classified as a deadlock. The final
proof of a deadlock additionally needs the PostgreSQL server log (checked by the
workflow, not by this module).

Run only this label:  python manage.py test stores.test_ownership_transfer_concurrency
"""
import json
import os
import threading
import time
import traceback
from pathlib import Path

import psycopg
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import RequestFactory, TransactionTestCase
from django.urls import reverse

from stores import views
from stores.forms import StoreRegisterForm
from stores.models import (
    Store, StoreCategory, StoreMembership, StoreWeeklyHours, Vendor,
)
from stores.services import create_store, transfer_store_ownership

User = get_user_model()

STEP_TIMEOUT = 45          # harness safeguards only
THREAD_JOIN_TIMEOUT = 150
SESSION_LOCK_TIMEOUT = "120s"
MIN_DEADLOCK_TIMEOUT_MS = 8000
POLL = 0.05

WEEKLY_INSERT = 'INSERT INTO "stores_storeweeklyhours"'
VENDOR_INSERT = 'INSERT INTO "stores_vendor"'


def _sqlstate(exc):
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        for attr in ("sqlstate", "pgcode"):
            value = getattr(exc, attr, None)
            if value:
                return value
        exc = exc.__cause__ or exc.__context__
    return None


def _chain(exc):
    out, seen = [], set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        out.append(f"{type(exc).__module__}.{type(exc).__name__}: {exc}")
        exc = exc.__cause__ or exc.__context__
    return out


class Party:
    """One transaction under test, running in its own thread and connection."""

    def __init__(self, name):
        self.name = name
        self.pid = None
        self.statements = []
        self.error = None
        self.sqlstate = None
        self.finished = threading.Event()
        self.pid_ready = threading.Event()
        self.started_at = None
        self.finished_at = None
        self.result = None
        self._lock = threading.Lock()

    def log(self, phase, sql, extra=None):
        with self._lock:
            self.statements.append({
                "seq": len(self.statements) + 1,
                "t": round(time.monotonic(), 3),
                "phase": phase,
                "sql": " ".join(str(sql).split())[:600],
                **({"note": extra} if extra else {}),
            })

    def wrapper(self, after=None):
        def _wrap(execute, sql, params, many, context):
            self.log("start", sql)
            try:
                result = execute(sql, params, many, context)
            except Exception as exc:
                self.log("error", sql, f"{_sqlstate(exc)} {type(exc).__name__}")
                raise
            self.log("done", sql)
            if after is not None:
                after(sql)
            return result
        return _wrap

    def record_failure(self, exc):
        self.error = _chain(exc)
        self.sqlstate = _sqlstate(exc)
        self.traceback = traceback.format_exc()[-3000:]


class C1RegistrationVersusTransferTests(TransactionTestCase):
    # ---- fixture -----------------------------------------------------------
    def build_fixture(self):
        self.user_a = User.objects.create_user(mobile="+989121110001", password="x" * 12)
        self.user_n = User.objects.create_user(mobile="+989121110002", password="x" * 12)
        self.category = StoreCategory.objects.create(
            name="صنف آزمون", slug="c1-test-category", is_active=True,
        )
        self.vendor_a = Vendor.objects.create(user=self.user_a, name="فروشنده الف")
        self.store_s = create_store(
            actor=self.user_a, vendor=self.vendor_a,
            name="فروشگاه الف", slug="c1-store-s",
            neighborhood="گلشهر", address="تهران، خیابان آزادی، پلاک ۱۲",
            phone_number="02112345678",
            latitude="35.6892", longitude="51.3890",
            categories=[self.category], primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=[
                {"day_of_week": d, "status": StoreWeeklyHours.Status.CLOSED}
                for d in range(7)
            ],
        )

    def post_data(self):
        data = {
            "name": "فروشگاه جدید", "slug": "c1-store-r",
            "neighborhood": "گلشهر", "address": "تهران، خیابان انقلاب، پلاک ۲۴",
            "latitude": "35.700000", "longitude": "51.400000",
            "categories": [str(self.category.pk)],
            "primary_category": str(self.category.pk),
            "phone_number": "02187654321", "is_open": "on",
            "min_order_amount": "0",
            "delivery_mode": Store.DELIVERY_FREE,
            "courier_responsibility": Store.COURIER_RESPONSIBILITY_PINMARKET,
        }
        for day in range(7):
            data[f"weekly_{day}_status"] = StoreWeeklyHours.Status.CLOSED
            data[f"weekly_{day}_shift_count"] = "1"
        return data

    def assert_preconditions(self):
        self.assertTrue(self.user_a.is_active and self.user_n.is_active)
        self.assertNotEqual(self.user_a.pk, self.user_n.pk)
        self.assertTrue(Vendor.objects.filter(user=self.user_a).exists())
        self.assertFalse(Vendor.objects.filter(user=self.user_n).exists())
        self.assertEqual(self.store_s.vendor_id, self.vendor_a.pk)
        owners = StoreMembership.objects.filter(
            store=self.store_s, role=StoreMembership.Role.OWNER, is_active=True)
        self.assertEqual(list(owners.values_list("user_id", flat=True)), [self.user_a.pk])
        self.assertEqual(StoreMembership.objects.filter(store=self.store_s).count(), 1)
        self.assertFalse(StoreMembership.objects.filter(store=self.store_s, user=self.user_n).exists())
        self.assertEqual(self.store_s.weekly_hours.count(), 7)
        self.assertTrue(StoreCategory.objects.filter(pk=self.category.pk, is_active=True).exists())
        form = StoreRegisterForm(self.post_data())
        self.assertTrue(form.is_valid(), form.errors.as_json())
        self.assertEqual(len(form.cleaned_data["weekly_hours_data"]), 7)
        self.assertEqual(Store.objects.count(), 1)

    # ---- observer ----------------------------------------------------------
    def observer_connect(self):
        s = connection.settings_dict
        return psycopg.connect(
            dbname=s["NAME"], user=s["USER"], password=s["PASSWORD"],
            host=s["HOST"], port=s["PORT"], autocommit=True,
        )

    def snapshot(self, obs, label, pids):
        pids = [p for p in pids if p]
        with obs.cursor() as cur:
            cur.execute(
                "SELECT pid, state, wait_event_type, wait_event, backend_xid::text, "
                "left(query, 400), pg_blocking_pids(pid) FROM pg_stat_activity "
                "WHERE pid = ANY(%s) ORDER BY pid", (pids,))
            activity = [
                {"pid": r[0], "state": r[1], "wait_event_type": r[2], "wait_event": r[3],
                 "backend_xid": r[4], "query": " ".join((r[5] or "").split()),
                 "blocking_pids": list(r[6])}
                for r in cur.fetchall()
            ]
            cur.execute(
                "SELECT pid, locktype, mode, granted, relation::regclass::text, "
                "transactionid::text, virtualxid, page, tuple FROM pg_locks "
                "WHERE pid = ANY(%s) AND NOT (locktype = 'virtualxid' AND granted) "
                "ORDER BY pid, locktype, mode", (pids,))
            locks = [
                dict(zip(("pid", "locktype", "mode", "granted", "relation",
                          "transactionid", "virtualxid", "page", "tuple"), r))
                for r in cur.fetchall()
            ]
        return {"label": label, "at": round(time.monotonic(), 3),
                "pg_stat_activity": activity, "pg_locks": locks}

    def probe_row_lock(self, obs, table, pk):
        """FOR UPDATE NOWAIT from the observer, always rolled back."""
        sqlstate = None
        try:
            with psycopg.connect(
                dbname=connection.settings_dict["NAME"],
                user=connection.settings_dict["USER"],
                password=connection.settings_dict["PASSWORD"],
                host=connection.settings_dict["HOST"],
                port=connection.settings_dict["PORT"],
            ) as probe:
                try:
                    probe.execute(f"SELECT id FROM {table} WHERE id = %s FOR UPDATE NOWAIT", (pk,))
                    sqlstate = "acquired"
                except psycopg.Error as exc:
                    sqlstate = exc.sqlstate
                finally:
                    probe.rollback()
        except psycopg.Error as exc:
            sqlstate = f"connect-error {exc.sqlstate}"
        return {"table": table, "id": pk, "result": sqlstate,
                "meaning": "55P03 = row is locked by another transaction"}

    def wait_for(self, predicate, timeout):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            value = predicate()
            if value:
                return value
            time.sleep(POLL)
        return None

    # ---- the test ----------------------------------------------------------
    def test_c1_registration_versus_transfer(self):
        self.build_fixture()
        self.assert_preconditions()

        evidence = {
            "test": "stores.test_ownership_transfer_concurrency.C1RegistrationVersusTransferTests",
            "spec": "LOGISTICS_ARCHITECTURE.md LOG-865 S.1; LOG-869 owner-approved remediation",
            "schedule": "R pauses after final weekly-hours INSERT; T transfers S to N and waits at Vendor unique insert; R commits; T resumes",
            "snapshots": [],
        }
        failures = []
        R, T = Party("R"), Party("T")
        paused = threading.Event()
        release = threading.Event()
        factory = RequestFactory()

        def r_after(sql):
            if WEEKLY_INSERT in sql and not paused.is_set():
                R.log("pause", sql, "R paused after final weekly-hours INSERT, before its atomic block commits")
                paused.set()
                if not release.wait(timeout=THREAD_JOIN_TIMEOUT):
                    R.log("pause-timeout", sql)

        def run_r():
            try:
                with connection.cursor() as cur:
                    cur.execute("SELECT pg_backend_pid()")
                    R.pid = cur.fetchone()[0]
                    cur.execute(f"SET lock_timeout = '{SESSION_LOCK_TIMEOUT}'")
                R.pid_ready.set()
                request = factory.post(reverse("stores:store_register"), self.post_data())
                request.user = User.objects.get(pk=self.user_n.pk)
                with connection.execute_wrapper(R.wrapper(after=r_after)):
                    R.result = views.store_register(request).status_code
            except BaseException as exc:
                R.record_failure(exc)
            finally:
                R.finished.set()
                connection.close()

        def run_t():
            try:
                with connection.cursor() as cur:
                    cur.execute("SELECT pg_backend_pid()")
                    T.pid = cur.fetchone()[0]
                    cur.execute(f"SET lock_timeout = '{SESSION_LOCK_TIMEOUT}'")
                T.pid_ready.set()
                with connection.execute_wrapper(T.wrapper()):
                    T.result = transfer_store_ownership(
                        actor=self.user_a, store=self.store_s, new_owner=self.user_n
                    ).pk
            except BaseException as exc:
                T.record_failure(exc)
            finally:
                T.finished.set()
                connection.close()

        threads = [
            threading.Thread(target=run_r, name="R", daemon=True),
            threading.Thread(target=run_t, name="T", daemon=True),
        ]
        obs = self.observer_connect()
        try:
            with obs.cursor() as cur:
                settings = {}
                for name in ("deadlock_timeout", "log_lock_waits", "default_transaction_isolation", "server_version"):
                    cur.execute(f"SHOW {name}")
                    settings[name] = cur.fetchone()[0]
                cur.execute("SELECT current_database(), postgis_lib_version()")
                settings["database"], settings["postgis_lib_version"] = cur.fetchone()
                cur.execute("SELECT setting::int FROM pg_settings WHERE name = 'deadlock_timeout'")
                settings["deadlock_timeout_ms"] = cur.fetchone()[0]
            evidence["server_settings"] = settings
            if settings["log_lock_waits"] != "on" or settings["deadlock_timeout_ms"] < MIN_DEADLOCK_TIMEOUT_MS:
                failures.append(f"server is not configured for lock observation: {settings}")

            if not failures:
                threads[0].start()
                if not R.pid_ready.wait(STEP_TIMEOUT):
                    failures.append("R did not establish its backend")
                elif not self.wait_for(lambda: paused.is_set() or R.finished.is_set(), STEP_TIMEOUT) or not paused.is_set():
                    failures.append(f"R did not reach the intended pause point; error={R.error}")

            if not failures:
                evidence["r_pid"] = R.pid
                threads[1].start()
                if not T.pid_ready.wait(STEP_TIMEOUT):
                    failures.append("T did not establish its backend")

            if not failures:
                def t_waiting():
                    if T.finished.is_set():
                        return {"finished": True}
                    with obs.cursor() as cur:
                        cur.execute(
                            "SELECT wait_event_type, wait_event, left(query, 400), pg_blocking_pids(pid) "
                            "FROM pg_stat_activity WHERE pid = %s", (T.pid,)
                        )
                        row = cur.fetchone()
                    if row and row[0] == "Lock":
                        return {
                            "type": row[0], "event": row[1],
                            "query": " ".join((row[2] or "").split()),
                            "blocking": list(row[3]),
                        }
                    return None

                first = self.wait_for(t_waiting, STEP_TIMEOUT)
                evidence["t_wait_observation"] = first
                evidence["snapshots"].append(self.snapshot(obs, "T waiting at Vendor unique insert", [R.pid, T.pid]))
                if first is None:
                    failures.append("T did not reach a lock wait within the harness timeout")
                elif first.get("finished"):
                    failures.append(f"T finished before the expected Vendor unique-key wait; error={T.error}")
                elif VENDOR_INSERT not in first.get("query", ""):
                    failures.append(f"T waited before the expected Vendor INSERT: {first.get('query')}")
                elif R.pid not in first.get("blocking", []):
                    failures.append(f"T's Vendor INSERT was not blocked by R: blockers={first.get('blocking')}")

            evidence["t_statements_before_release"] = [
                item["sql"] for item in T.statements if item["phase"] == "done"
            ]
        except Exception as exc:
            failures.append(f"harness exception: {_chain(exc)}")
            evidence["harness_traceback"] = traceback.format_exc()[-3000:]
        finally:
            release.set()
            for thread in threads:
                if thread.is_alive():
                    thread.join(THREAD_JOIN_TIMEOUT)

        stuck = [thread.name for thread in threads if thread.is_alive()]
        evidence["threads_still_running"] = stuck
        for party in (R, T):
            evidence[party.name.lower()] = {
                "pid": party.pid, "result": party.result,
                "sqlstate": party.sqlstate, "error": party.error,
                "statements": party.statements,
            }

        final = {}
        try:
            with obs.cursor() as cur:
                def rows(sql, params=()):
                    cur.execute(sql, params)
                    return [list(row) for row in cur.fetchall()]

                final["vendors_for_n"] = rows(
                    "SELECT id, user_id, name FROM stores_vendor WHERE user_id = %s ORDER BY id",
                    (self.user_n.pk,),
                )
                final["stores_under_test"] = rows(
                    "SELECT id, slug, vendor_id FROM stores_store "
                    "WHERE id = %s OR slug = %s ORDER BY id",
                    (self.store_s.pk, "c1-store-r"),
                )
                final["memberships_under_test"] = rows(
                    "SELECT store_id, user_id, role, is_active FROM stores_storemembership "
                    "WHERE store_id = %s OR store_id IN "
                    "(SELECT id FROM stores_store WHERE slug = %s) ORDER BY store_id, user_id",
                    (self.store_s.pk, "c1-store-r"),
                )
                final["weekly_hours_for_registered_store"] = rows(
                    "SELECT store_id, count(*) FROM stores_storeweeklyhours "
                    "WHERE store_id IN (SELECT id FROM stores_store WHERE slug = %s) GROUP BY 1",
                    ("c1-store-r",),
                )
        except Exception as exc:
            final["read_error"] = repr(exc)
        evidence["final_state"] = final
        evidence["ids"] = {"A": self.user_a.pk, "N": self.user_n.pk, "S": self.store_s.pk}
        obs.close()

        sqlstates = {"R": R.sqlstate, "T": T.sqlstate}
        forbidden = {"40P01", "55P03", "57014"}
        bad_states = {name: state for name, state in sqlstates.items() if state in forbidden}
        t_lock_sql = [
            sql for sql in evidence.get("t_statements_before_release", [])
            if "accounts_user" in sql and "FOR NO KEY UPDATE" in sql.upper()
        ]
        if not t_lock_sql:
            failures.append("T did not emit the target accounts_user FOR NO KEY UPDATE query")
        if R.error or T.error or R.sqlstate or T.sqlstate:
            failures.append(f"transaction error observed: R={R.error or R.sqlstate}; T={T.error or T.sqlstate}")
        if bad_states:
            failures.append(f"forbidden SQLSTATE observed: {bad_states}")
        if stuck:
            failures.append(f"transaction threads did not finish: {stuck}")
        if R.result != 302:
            failures.append(f"registration did not return the expected redirect (302): {R.result}")
        if T.result != self.store_s.pk:
            failures.append(f"ownership transfer did not return Store S: {T.result}")

        vendor_rows = final.get("vendors_for_n", [])
        if len(vendor_rows) != 1:
            failures.append(f"expected exactly one Vendor for N; got {vendor_rows}")
        vendor_n_id = vendor_rows[0][0] if len(vendor_rows) == 1 else None
        store_rows = {row[1]: row for row in final.get("stores_under_test", [])}
        if set(store_rows) != {self.store_s.slug, "c1-store-r"}:
            failures.append(f"expected Store S and newly registered Store R; got {store_rows}")
        elif vendor_n_id is not None and any(row[2] != vendor_n_id for row in store_rows.values()):
            failures.append(f"both stores must reference N's single Vendor: {store_rows}")

        membership_rows = final.get("memberships_under_test", [])
        for slug, store_row in store_rows.items():
            active_owners = [
                row for row in membership_rows
                if row[0] == store_row[0] and row[2] == StoreMembership.Role.OWNER and row[3]
            ]
            if len(active_owners) != 1 or active_owners[0][1] != self.user_n.pk:
                failures.append(f"{slug} must have exactly one active OWNER membership for N")

        old_owner_rows = [
            row for row in membership_rows
            if row[0] == self.store_s.pk and row[1] == self.user_a.pk
        ]
        if len(old_owner_rows) != 1 or old_owner_rows[0][3]:
            failures.append(f"old OWNER membership for A must remain but be inactive: {old_owner_rows}")

        registered_store = store_rows.get("c1-store-r")
        expected_hours = [[registered_store[0], 7]] if registered_store else []
        if final.get("weekly_hours_for_registered_store") != expected_hours:
            failures.append(
                "registered Store R must have seven weekly-hours rows: "
                f"{final.get('weekly_hours_for_registered_store')}"
            )

        outcome = "C1_REMEDIATION_PASSED" if not failures else "C1_REMEDIATION_FAILED"
        evidence["test_classification"] = {
            "outcome": outcome,
            "reason": "all positive C1 remediation assertions passed" if not failures else "; ".join(failures),
            "sqlstates": sqlstates,
            "acceptance": {
                "target_user_for_no_key_update_sql": t_lock_sql,
                "both_transactions_committed": not R.error and not T.error and not stuck
                    and R.result == 302 and T.result == self.store_s.pk,
                "forbidden_sqlstates_absent": not bad_states,
                "vendor_and_store_membership_invariants": not any(
                    "Vendor" in failure or "Store " in failure or "OWNER membership" in failure
                    for failure in failures
                ),
            },
        }

        directory = Path(os.environ.get("C1_EVIDENCE_DIR", "c1-evidence"))
        directory.mkdir(parents=True, exist_ok=True)
        text = json.dumps(evidence, indent=2, default=str, ensure_ascii=False)
        (directory / "c1-test-evidence.json").write_text(text)
        print("C1_EVIDENCE_BEGIN")
        print(text)
        print("C1_EVIDENCE_END")

        self.assertFalse(failures, "; ".join(failures))
