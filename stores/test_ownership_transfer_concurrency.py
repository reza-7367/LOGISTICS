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
            "spec": "LOGISTICS_ARCHITECTURE.md LOG-865 S.1",
            "snapshots": [], "probes": [], "notes": [],
        }
        outcome = "INCONCLUSIVE"
        reason = "harness did not reach a classification"

        R, T = Party("R"), Party("T")
        paused = threading.Event()
        release = threading.Event()
        factory = RequestFactory()

        def r_after(sql):
            if WEEKLY_INSERT in sql and not paused.is_set():
                R.log("pause", sql, "R paused after final weekly-hours INSERT, before the view's atomic block ends")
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
                R.started_at = time.monotonic()
                with connection.execute_wrapper(R.wrapper(after=r_after)):
                    R.result = views.store_register(request).status_code
            except BaseException as exc:
                R.record_failure(exc)
            finally:
                R.finished_at = time.monotonic()
                R.pid_ready.set()
                R.finished.set()
                connection.close()

        def run_t():
            try:
                with connection.cursor() as cur:
                    cur.execute("SELECT pg_backend_pid()")
                    T.pid = cur.fetchone()[0]
                    cur.execute(f"SET lock_timeout = '{SESSION_LOCK_TIMEOUT}'")
                T.pid_ready.set()
                T.started_at = time.monotonic()
                with connection.execute_wrapper(T.wrapper()):
                    T.result = transfer_store_ownership(
                        actor=self.user_a, store=self.store_s, new_owner=self.user_n).pk
            except BaseException as exc:
                T.record_failure(exc)
            finally:
                T.finished_at = time.monotonic()
                T.pid_ready.set()
                T.finished.set()
                connection.close()

        threads = [threading.Thread(target=run_r, name="R", daemon=True),
                   threading.Thread(target=run_t, name="T", daemon=True)]
        obs = self.observer_connect()
        try:
            with obs.cursor() as cur:
                settings = {}
                for name in ("deadlock_timeout", "log_lock_waits", "default_transaction_isolation",
                             "server_version", "lock_timeout"):
                    cur.execute(f"SHOW {name}")
                    settings[name] = cur.fetchone()[0]
                cur.execute("SELECT current_database(), postgis_lib_version()")
                settings["database"], settings["postgis_lib_version"] = cur.fetchone()
                cur.execute("SELECT current_setting('deadlock_timeout', true), "
                            "(SELECT setting::int FROM pg_settings WHERE name = 'deadlock_timeout')")
                settings["deadlock_timeout_ms"] = cur.fetchone()[1]
            evidence["server_settings"] = settings
            if settings["log_lock_waits"] != "on" or settings["deadlock_timeout_ms"] < MIN_DEADLOCK_TIMEOUT_MS:
                reason = f"server not configured for observation: {settings}"
                raise AssertionError(reason)

            # --- R: start, wait for the pause -------------------------------
            threads[0].start()
            if not R.pid_ready.wait(STEP_TIMEOUT):
                raise AssertionError("R did not start")
            if not self.wait_for(lambda: paused.is_set() or R.finished.is_set(), STEP_TIMEOUT) \
                    or not paused.is_set():
                reason = f"R never reached the pause point (R error: {R.error})"
                raise AssertionError(reason)
            evidence["r_pid"] = R.pid

            # --- T: start, wait until it blocks -----------------------------
            threads[1].start()
            if not T.pid_ready.wait(STEP_TIMEOUT):
                raise AssertionError("T did not start")
            evidence["t_pid"] = T.pid

            def t_waiting():
                if T.finished.is_set():
                    return {"finished": True}
                with obs.cursor() as cur:
                    cur.execute(
                        "SELECT wait_event_type, wait_event, left(query, 400), pg_blocking_pids(pid) "
                        "FROM pg_stat_activity WHERE pid = %s", (T.pid,))
                    row = cur.fetchone()
                if row and row[0] == "Lock":
                    return {"type": row[0], "event": row[1],
                            "query": " ".join(row[2].split()), "blocking": list(row[3])}
                return None

            first = self.wait_for(t_waiting, STEP_TIMEOUT)
            snap1 = self.snapshot(obs, "edge-1: T waiting", [R.pid, T.pid])
            evidence["snapshots"].append(snap1)
            if first is None:
                reason = "T never entered a lock wait within the harness timeout"
                raise AssertionError(reason)
            if first.get("finished"):
                outcome = "NOT_PROVEN"
                reason = "T finished without waiting on R"
                raise StopIteration
            evidence["edge1"] = first
            evidence["t_statements_before_block"] = [
                s["sql"] for s in T.statements if s["phase"] == "done"]
            evidence["probes"].append(self.probe_row_lock(obs, "stores_store", self.store_s.pk))
            evidence["probes"].append(self.probe_row_lock(obs, "accounts_user", self.user_n.pk))
            if VENDOR_INSERT not in first["query"]:
                outcome = "PREMISE_REJECTED"
                reason = f"T blocked before the Vendor INSERT, on: {first['query']}"
                release.set()
                raise StopIteration
            edge1_ok = R.pid in first["blocking"]
            evidence["edge1_T_blocked_by_R"] = edge1_ok
            if not edge1_ok:
                reason = f"T waits on the Vendor INSERT but not on R: blocking={first['blocking']}"
                release.set()
                raise AssertionError(reason)

            # --- release R, look for the second edge ------------------------
            release.set()
            evidence["released_at"] = round(time.monotonic(), 3)

            def r_waiting():
                if R.finished.is_set():
                    return {"finished": True}
                with obs.cursor() as cur:
                    cur.execute(
                        "SELECT wait_event_type, wait_event, left(query, 400), pg_blocking_pids(pid) "
                        "FROM pg_stat_activity WHERE pid = %s", (R.pid,))
                    row = cur.fetchone()
                if row and row[0] == "Lock":
                    return {"type": row[0], "event": row[1],
                            "query": " ".join(row[2].split()), "blocking": list(row[3])}
                return None

            second = self.wait_for(r_waiting, STEP_TIMEOUT)
            snap2 = self.snapshot(obs, "edge-2: R waiting", [R.pid, T.pid])
            evidence["snapshots"].append(snap2)
            evidence["edge2"] = second
            mutual = bool(
                second and not second.get("finished")
                and T.pid in second["blocking"]
                and any(a["pid"] == T.pid and R.pid in a["blocking_pids"]
                        for a in snap2["pg_stat_activity"]))
            evidence["mutual_wait_sampled"] = mutual
        except StopIteration:
            pass
        except AssertionError as exc:
            reason = str(exc)
            release.set()
            evidence["harness_error"] = reason
        except Exception as exc:
            reason = f"harness exception: {_chain(exc)}"
            release.set()
            evidence["harness_error"] = reason
            evidence["harness_traceback"] = traceback.format_exc()[-3000:]
        finally:
            release.set()
            for th in threads:
                if th.is_alive():
                    th.join(THREAD_JOIN_TIMEOUT)

        stuck = [th.name for th in threads if th.is_alive()]
        for party in (R, T):
            evidence[party.name.lower()] = {
                "pid": party.pid, "result": party.result,
                "sqlstate": party.sqlstate, "error": party.error,
                "statements": party.statements,
            }
        evidence["threads_still_running"] = stuck

        # --- final database state -------------------------------------------
        final = {}
        try:
            with obs.cursor() as cur:
                def rows(sql, params=()):
                    cur.execute(sql, params)
                    return [list(r) for r in cur.fetchall()]
                final["vendors"] = rows("SELECT id, user_id, name FROM stores_vendor ORDER BY id")
                final["stores"] = rows("SELECT id, slug, vendor_id FROM stores_store ORDER BY id")
                final["memberships"] = rows(
                    "SELECT store_id, user_id, role, is_active FROM stores_storemembership "
                    "ORDER BY store_id, user_id")
                final["users"] = rows("SELECT id, mobile FROM accounts_user ORDER BY id")
                final["weekly_hours_per_store"] = rows(
                    "SELECT store_id, count(*) FROM stores_storeweeklyhours GROUP BY 1 ORDER BY 1")
        except Exception as exc:
            final["error"] = repr(exc)
        evidence["final_state"] = final
        evidence["ids"] = {"A": self.user_a.pk, "N": self.user_n.pk, "S": self.store_s.pk}
        obs.close()

        # --- classification (server-log confirmation is a separate step) ----
        sqlstates = {"R": R.sqlstate, "T": T.sqlstate}
        timeouts = {k: v for k, v in sqlstates.items() if v in ("55P03", "57014")}
        deadlocked = [k for k, v in sqlstates.items() if v == "40P01"]
        if outcome not in ("PREMISE_REJECTED", "NOT_PROVEN") and "harness_error" not in evidence and not stuck:
            if (len(deadlocked) == 1 and evidence.get("edge1_T_blocked_by_R")
                    and evidence.get("mutual_wait_sampled") and not timeouts):
                outcome = "DEADLOCK_SQLSTATE_OBSERVED_PENDING_SERVER_LOG"
                reason = (f"40P01 in {deadlocked[0]} with both wait edges sampled; "
                          "a deadlock is proven only if the server log DETAIL names both backends")
            elif timeouts:
                outcome = "INCONCLUSIVE"
                reason = f"timeout SQLSTATE seen: {timeouts}"
            elif len(deadlocked) == 0 and evidence.get("edge1_T_blocked_by_R") \
                    and not evidence.get("mutual_wait_sampled"):
                outcome = "NOT_PROVEN"
                reason = ("first edge observed; the second edge was not sampled and no 40P01 "
                          f"occurred (R sqlstate={R.sqlstate}, T sqlstate={T.sqlstate})")
            elif len(deadlocked) == 0 and evidence.get("mutual_wait_sampled"):
                outcome = "INCONCLUSIVE"
                reason = "mutual wait sampled but no 40P01 was raised; check the server log"
            else:
                outcome = "INCONCLUSIVE"
                reason = f"unexpected combination: sqlstates={sqlstates}, deadlocked={deadlocked}"
        elif stuck:
            outcome, reason = "INCONCLUSIVE", f"threads still running: {stuck}"
        evidence["test_classification"] = {"outcome": outcome, "reason": reason, "sqlstates": sqlstates}

        directory = Path(os.environ.get("C1_EVIDENCE_DIR", "c1-evidence"))
        directory.mkdir(parents=True, exist_ok=True)
        text = json.dumps(evidence, indent=2, default=str, ensure_ascii=False)
        (directory / "c1-test-evidence.json").write_text(text)
        print("C1_EVIDENCE_BEGIN")
        print(text)
        print("C1_EVIDENCE_END")

        # Harness failures fail the test; both valid scientific outcomes pass.
        self.assertIn(
            outcome,
            ("DEADLOCK_SQLSTATE_OBSERVED_PENDING_SERVER_LOG", "NOT_PROVEN", "PREMISE_REJECTED"),
            f"{outcome}: {reason}",
        )
