"""LOG-874 / O1-A5: joined-row-lock footprint observation for ONE schedule.

Observes only the first statement of review_store_edit_request:

    StoreEditRequest.objects.select_for_update().select_related("store", "submitted_by").get(pk=...)

Two PostgreSQL sessions only while observing: H (psycopg, holds one row lock and probes
the other row with NOWAIT inside a savepoint) and R (a Django connection in its own
thread, running the exact queryset). H never waits for R, so no wait-for cycle and no
deadlock can arise. R never commits. Classification is mechanical from observed facts:
OBSERVED / NOT_OBSERVED / INCONCLUSIVE. Plan evidence is recorded but never used to infer
lock order. Expected outcomes are predictions, not assumptions.

Usage: wp02_o1_a5_harness.py --schedule A|B
Exit code: 0 conclusive (OBSERVED/NOT_OBSERVED), 3 INCONCLUSIVE.
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

EXPECTED_SQL_SHA256 = "9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b"
MANIFEST_SHA256 = "37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943"
DATABASES = {
    "A": "test_pinmarket_wp02_o1_a5_sched_a",
    "B": "test_pinmarket_wp02_o1_a5_sched_b",
}
OBSERVE_DEADLINE_S = 10.0
POLL_INTERVAL_S = 0.1
R_RELEASE_WAIT_S = 10.0
# Teardown time budget. The outer `timeout --kill-after` in wp02_o1_a5_run.sh is derived
# from these constants (read with sed), so they must stay plain `NAME = number` lines.
# Every potentially slow teardown step is capped by one of them:
#   - thread joins (R release wait; R wait after pg_terminate_backend): TEARDOWN_JOINS x R_RELEASE_WAIT_S
#   - server round trips on H, each capped server-side by H's statement_timeout
#     (H_STATEMENT_TIMEOUT_S): H rollback; pg_terminate_backend; rollback after it;
#     pg_xact_status; rollback after it; connection close  -> TEARDOWN_H_ROUNDTRIPS
#   - local timeline/result/cleanup file writes are not network bound; they are covered by
#     the safety margin added in the run script.
H_STATEMENT_TIMEOUT_S = 5
TEARDOWN_JOINS = 2
TEARDOWN_H_ROUNDTRIPS = 6
EXPECTED_ISOLATION = "read committed"
LABEL_PLAN = "plan evidence only; EXPLAIN does not establish row-lock acquisition order"


class Inconclusive(Exception):
    """The observation is not valid; carries the reason."""


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_sql(sql):
    """Deterministic normalization: strip outer whitespace, add one trailing newline."""
    return sql.strip() + "\n"


class Recorder:
    def __init__(self, out, schedule):
        self.out = Path(out)
        self.prefix = f"sched-{schedule.lower()}-"
        self.timeline = []
        self.checks = []
        self.lock = threading.Lock()

    def event(self, event_type, **detail):
        with self.lock:
            self.timeline.append({"ts": now(), "event": event_type, **detail})

    def check(self, name, passed, detail=None):
        self.checks.append({"name": name, "passed": bool(passed), "detail": detail})
        self.event("check", name=name, passed=bool(passed))
        return bool(passed)

    def require(self, name, passed, detail=None):
        if not self.check(name, passed, detail):
            raise Inconclusive(f"check failed: {name} ({detail})")

    def write_json(self, name, obj):
        (self.out / f"{self.prefix}{name}.json").write_text(
            json.dumps(obj, indent=2, default=str) + "\n"
        )

    def write_text(self, name, text):
        (self.out / f"{self.prefix}{name}").write_text(text)

    def flush_timeline(self):
        with self.lock:
            lines = "".join(json.dumps(item, default=str) + "\n" for item in self.timeline)
        (self.out / f"{self.prefix}timeline.jsonl").write_text(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--schedule", required=True, choices=["A", "B"])
    args = parser.parse_args()
    schedule = args.schedule
    out = Path(os.environ["A5_OUTPUT_DIR"])
    out.mkdir(parents=True, exist_ok=True)
    rec = Recorder(out, schedule)

    state = {
        "classification": "INCONCLUSIVE",
        "reasons": [],
        "pre_cleanup_classification": None,
        "probe": {"outcome": None, "sqlstate": None, "savepoint_recovered": None},
    }
    cleanup = {
        "h_rolled_back": False,
        "r_rolled_back": False,
        "r_commit_attempted": False,
        "r_terminated_by_h": False,
        "h_rollback_evidence": {},
        "r_rollback_evidence": {},
        "notes": [],
    }
    ctx = {}
    h = {"conn": None}
    r_state = {
        "pid": None,
        "pid_event": threading.Event(),
        "query_started": threading.Event(),
        "returned": threading.Event(),
        "release": threading.Event(),
        "done": threading.Event(),
        "returned_pk": None,
        "error": None,
        "statements": [],
        "settings": {},
        "xid": None,
        "commit_attempted": False,
        "atomic_exited_normally": False,
        "rollback_state": None,
    }
    try:
        run(schedule, rec, state, ctx, h, r_state, cleanup)
    except Inconclusive as exc:
        state["reasons"].append(str(exc))
        rec.event("inconclusive", reason=str(exc))
    except BaseException as exc:  # never lose evidence: any failure is INCONCLUSIVE
        state["reasons"].append(f"unexpected {type(exc).__name__}: {exc}")
        rec.event("unexpected_error", error=f"{type(exc).__name__}: {exc}")
    finally:
        teardown(rec, h, r_state, cleanup)
        rec.check("H rollback confirmed (rollback returned and the transaction is idle)",
                  cleanup["h_rolled_back"], cleanup["h_rollback_evidence"])
        rec.check("R rollback confirmed (atomic block exited, connection idle, server reports "
                  "the transaction aborted, no commit attempted)",
                  cleanup["r_rolled_back"], cleanup["r_rollback_evidence"])
        if state["classification"] in ("OBSERVED", "NOT_OBSERVED") and not (
                cleanup["h_rolled_back"] and cleanup["r_rolled_back"]):
            state["pre_cleanup_classification"] = state["classification"]
            state["classification"] = "INCONCLUSIVE"
            state["reasons"].append("rollback of H and/or R could not be proven; "
                                    "the observation-time result is withheld")
        result = {
            "schedule": schedule,
            "classification": state["classification"],
            "pre_cleanup_classification": state["pre_cleanup_classification"],
            "reasons": state["reasons"],
            "lock_target": ctx.get("lock_target"),
            "probe_target": ctx.get("probe_target"),
            "ids": ctx.get("ids"),
            "h_pid": ctx.get("h_pid"),
            "r_pid": r_state["pid"],
            "h_xid": ctx.get("h_xid"),
            "h_session": ctx.get("h_session"),
            "r_session": {
                "pid": r_state["pid"],
                "expected_isolation": EXPECTED_ISOLATION,
                "isolation": r_state["settings"].get("isolation"),
                "settings": r_state["settings"],
                "xid": r_state["xid"],
            },
            "probe": state["probe"],
            "checks": rec.checks,
            "r_outcome_after_release": {
                "query_returned": r_state["returned"].is_set(),
                "returned_pk": r_state["returned_pk"],
                "error": r_state["error"],
            },
            "interpretation": ctx.get("interpretation"),
            "scope": (
                "Exact source query, fixture, database and observed plan only. A one-way wait "
                "with a NOWAIT probe; not a deadlock reproduction. Expected outcomes in the "
                "proposal are predictions, not acceptance assumptions."
            ),
        }
        rec.write_json("result", result)
        rec.write_json("cleanup", cleanup)
        rec.flush_timeline()
        # Written last: absence means the harness was cut off before finishing its evidence.
        rec.write_json("complete", {"complete": True, "schedule": schedule,
                                    "classification": state["classification"]})
        print(json.dumps({"schedule": schedule, "classification": state["classification"],
                          "reasons": state["reasons"]}, indent=2))
    sys.exit(0 if state["classification"] in ("OBSERVED", "NOT_OBSERVED") else 3)


def run(schedule, rec, state, ctx, h, r_state, cleanup):
    expected_db = DATABASES[schedule]
    sys.path.insert(0, os.getcwd())
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FreshMarket.settings")

    import django

    django.setup()

    import psycopg
    from django.contrib.auth import get_user_model
    from django.db import connection, connections, transaction

    from stores.models import Store, StoreEditRequest, StoreMembership, Vendor

    User = get_user_model()
    settings = connection.settings_dict
    rec.require("connection settings target the job-local schedule database",
                settings["HOST"] == "127.0.0.1" and settings["NAME"] == expected_db,
                {"host": settings["HOST"], "name": settings["NAME"]})

    # ---- Identity assertions (fail closed). ----
    with connection.cursor() as cur:
        cur.execute("SELECT current_database(), current_setting('server_version'), "
                    "current_setting('transaction_isolation')")
        database, server_version, isolation = cur.fetchone()
        cur.execute("SELECT extversion FROM pg_extension WHERE extname = 'postgis'")
        row = cur.fetchone()
        postgis = row[0] if row else None
        cur.execute("SELECT app || '.' || name FROM django_migrations ORDER BY app, name")
        applied = sorted(item[0] for item in cur.fetchall())
        cur.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
                    "AND pid <> pg_backend_pid() AND backend_type = 'client backend'")
        other_backends = cur.fetchone()[0]
        cur.execute("SELECT current_setting('deadlock_timeout'), current_setting('log_lock_waits')")
        deadlock_timeout, log_lock_waits = cur.fetchone()
    manifest_path = Path(os.environ["A5_MANIFEST_PATH"])
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    rec.require("database name", database == expected_db, database)
    rec.require("PostgreSQL 18.6", server_version.startswith("18.6"), server_version)
    rec.require("PostGIS 3.6.4", postgis == "3.6.4", postgis)
    rec.require("Django 6.1.3", django.get_version() == "6.1.3", django.get_version())
    rec.require("manifest SHA-256 equals the pinned value", manifest_sha == MANIFEST_SHA256, manifest_sha)
    rec.require("exactly 47 migrations equal to the manifest",
                len(applied) == 47 and applied == sorted(manifest["migrations"]),
                {"applied": len(applied)})
    rec.require("no other client backend before the fixture", other_backends == 0, other_backends)
    identity = {
        "database": database, "server_version": server_version, "postgis": postgis,
        "django": django.get_version(), "isolation": isolation,
        "migration_count": len(applied), "manifest_sha256": manifest_sha,
        "deadlock_timeout": deadlock_timeout, "log_lock_waits": log_lock_waits,
        "commit": os.environ.get("GITHUB_SHA"),
    }
    rec.event("identity_ok", **identity)

    # ---- Fixture (synthetic; committed before H/R exist). ----
    with transaction.atomic():
        owner = User.objects.create_user(mobile="+989121110201", password="a5-fixture-pass-0001")
        submitter = User.objects.create_user(mobile="+989121110202", password="a5-fixture-pass-0002")
        vendor = Vendor.objects.create(user=owner, name="A5 fixture vendor")
        store = Store.objects.create(
            vendor=vendor, name="A5 fixture store", slug="a5-fixture-store",
            neighborhood="a5-fixture", address="a5 fixture address", phone_number="02100000000",
        )
        StoreMembership.objects.create(
            store=store, user=submitter, role=StoreMembership.Role.MANAGER, is_active=True,
        )
        edit_request = StoreEditRequest.objects.create(
            store=store, submitted_by=submitter, changes={},
        )
    ids = {"store_s": store.pk, "user_n": submitter.pk, "request_r": edit_request.pk,
           "vendor_owner_user_a": owner.pk, "vendor": vendor.pk}
    ctx["ids"] = ids

    # Fixture assertions: pending request, FK identities, membership, row counts.
    fetched = StoreEditRequest.objects.get(pk=ids["request_r"])
    rec.require("request is PENDING", fetched.status == StoreEditRequest.Status.PENDING, fetched.status)
    rec.require("request references Store S and submitter N",
                fetched.store_id == ids["store_s"] and fetched.submitted_by_id == ids["user_n"], ids)
    rec.require("N has an active MANAGER membership on S",
                StoreMembership.objects.filter(
                    store_id=ids["store_s"], user_id=ids["user_n"],
                    role=StoreMembership.Role.MANAGER, is_active=True).count() == 1)
    counts = {
        "stores_storeeditrequest": StoreEditRequest.objects.count(),
        "stores_store": Store.objects.count(),
        "accounts_user": User.objects.count(),
        "stores_vendor": Vendor.objects.count(),
    }
    rec.require("fixture row counts are exactly 1/1/2/1",
                counts == {"stores_storeeditrequest": 1, "stores_store": 1,
                           "accounts_user": 2, "stores_vendor": 1}, counts)
    rec.write_json("fixture", {
        "identity": identity,
        "ids": ids,
        "row_counts": counts,
        "request_status": fetched.status,
        "scope": "Disposable database cloned from the migrated template; synthetic values only; "
                 "no other client backend existed when the fixture was created.",
        "other_client_backends_before_fixture": other_backends,
    })
    tables = {
        "edit_request": StoreEditRequest._meta.db_table,
        "store": Store._meta.db_table,
        "user": User._meta.db_table,
        "vendor": Vendor._meta.db_table,
    }
    with connection.cursor() as cur:
        for table in tables.values():  # plain statistics collection, not EXPLAIN ANALYZE
            cur.execute(f'ANALYZE "{table}"')
        cur.execute("SELECT oid, relname FROM pg_class WHERE relnamespace = 'public'::regnamespace "
                    "AND relname = ANY(%s)", [list(tables.values())])
        relation_oids = {name: oid for oid, name in cur.fetchall()}

    # ---- Pre-capture the Django SQL without executing it (hash guard + EXPLAIN). ----
    class _Captured(Exception):
        pass

    captured = []

    def abort_wrapper(execute, sql, params, many, context):
        captured.append((sql, params, many))
        raise _Captured()

    with transaction.atomic():
        with connection.execute_wrapper(abort_wrapper):
            try:
                (StoreEditRequest.objects.select_for_update()
                 .select_related("store", "submitted_by").get(pk=ids["request_r"]))
            except _Captured:
                pass
        transaction.set_rollback(True)
    rec.require("exactly one statement pre-captured", len(captured) == 1, len(captured))
    pre_sql, pre_params, _ = captured[0]
    pre_norm = normalize_sql(pre_sql)
    pre_sha = sha256_text(pre_norm)
    orm_sql = {
        "pre_captured_sql": pre_norm,
        "pre_captured_sha256": pre_sha,
        "expected_e1_sha256": EXPECTED_SQL_SHA256,
        "precapture_sha256_matches": pre_sha == EXPECTED_SQL_SHA256,
        "parameters": [{"position": i, "python_type": type(v).__name__, "value": "<redacted>"}
                       for i, v in enumerate(pre_params or [])],
        "normalization": "sql.strip() + newline, UTF-8; same bytes as E1 o1-generated-sql.sql",
        "executed_by_r_sha256": None,
        "executed_sha256_matches": False,
    }
    rec.write_json("orm-sql", orm_sql)
    rec.require("pre-captured SQL SHA-256 equals the E1 SQL hash",
                pre_sha == EXPECTED_SQL_SHA256, pre_sha)
    rec.require("SQL has plain FOR UPDATE and no OF clause",
                "FOR UPDATE" in pre_sql and " OF " not in pre_sql.split("FOR UPDATE", 1)[1] + " ")

    def inline(statement, values):
        with connection.cursor() as cur:
            mogrify = getattr(cur.cursor, "mogrify", None)
            if mogrify is not None:
                text = mogrify(statement, values)
                return text.decode() if isinstance(text, bytes) else text
        if all(isinstance(v, int) and not isinstance(v, bool) for v in values):
            return statement % tuple(int(v) for v in values)
        raise Inconclusive("cannot inline parameters for EXPLAIN")

    explain_sql = "EXPLAIN (VERBOSE, COSTS, SETTINGS) " + inline(pre_sql, list(pre_params or []))
    rec.require("EXPLAIN has the authorized form (no ANALYZE)",
                explain_sql.startswith("EXPLAIN (VERBOSE, COSTS, SETTINGS) SELECT "))
    with connection.cursor() as cur:
        cur.execute(explain_sql)
        plan_lines = [row[0] for row in cur.fetchall()]
    rec.require("EXPLAIN produced output", bool(plan_lines))
    rec.write_text("explain.txt", f"-- {LABEL_PLAN}\n" + "\n".join(plan_lines) + "\n")

    connections.close_all()  # the setup connection must be gone before H and R exist
    rec.event("setup_connection_closed")

    # ---- Schedule parameters. ----
    if schedule == "A":
        lock_rel, lock_id = tables["store"], ids["store_s"]
        probe_rel, probe_id = tables["user"], ids["user_n"]
        ctx["interpretation"] = {
            "OBSERVED": "NOWAIT failed with 55P03 while R was confirmed blocked by H on Store S: "
                        "R already holds a conflicting lock on User N before finishing its wait for Store S.",
            "NOT_OBSERVED": "NOWAIT succeeded while R was confirmed blocked by H on Store S: "
                            "R holds no conflicting lock on User N at that observation point.",
        }
    else:
        lock_rel, lock_id = tables["user"], ids["user_n"]
        probe_rel, probe_id = tables["store"], ids["store_s"]
        ctx["interpretation"] = {
            "OBSERVED": "NOWAIT failed with 55P03 while R was confirmed blocked by H on User N: "
                        "R already holds a conflicting lock on Store S before finishing its wait for User N.",
            "NOT_OBSERVED": "NOWAIT succeeded while R was confirmed blocked by H on User N: "
                            "R holds no conflicting lock on Store S at that observation point.",
        }
    ctx["lock_target"] = {"relation": lock_rel, "id": lock_id}
    ctx["probe_target"] = {"relation": probe_rel, "id": probe_id}
    lock_sql = f'SELECT id FROM "{lock_rel}" WHERE id = %s FOR UPDATE'
    probe_sql = f'SELECT id FROM "{probe_rel}" WHERE id = %s FOR UPDATE NOWAIT'

    # ---- Session H. ----
    conn = psycopg.connect(
        host=settings["HOST"], port=settings["PORT"], dbname=expected_db,
        user=settings["USER"], password=settings["PASSWORD"], autocommit=False,
        application_name="a5-H",
        options=f"-c search_path=public -c statement_timeout={H_STATEMENT_TIMEOUT_S * 1000} "
                "-c idle_in_transaction_session_timeout=60000",
    )
    h["conn"] = conn
    h_pid = conn.info.backend_pid
    ctx["h_pid"] = h_pid
    rec.event("h_connected", h_pid=h_pid)

    def q(sql, params=None):
        with conn.cursor() as cur:
            cur.execute(sql, params)
            if cur.description is None:
                return []
            columns = [column.name for column in cur.description]
            return [dict(zip(columns, row)) for row in cur.fetchall()]

    h_settings = q("SELECT current_setting('transaction_isolation') AS isolation, "
                   "current_setting('application_name') AS application_name, "
                   "current_setting('statement_timeout') AS statement_timeout, "
                   "current_setting('idle_in_transaction_session_timeout') AS idle_timeout")[0]
    ctx["h_session"] = h_settings
    rec.require("H isolation is read committed", h_settings["isolation"] == EXPECTED_ISOLATION, h_settings)
    other = q("SELECT pid FROM pg_stat_activity WHERE datname = current_database() "
              "AND pid <> %s AND backend_type = 'client backend'", [h_pid])
    rec.require("no other client backend before H locks", not other, other)

    locked = q(lock_sql, [lock_id])
    rec.require("H locked exactly the intended row", len(locked) == 1 and locked[0]["id"] == lock_id, locked)
    h_xid = q("SELECT (pg_current_xact_id()::text::bigint % 4294967296) AS xid")[0]["xid"]
    ctx["h_xid"] = h_xid
    rec.event("h_holds_lock", statement=lock_sql, target=lock_rel, id=lock_id, h_xid=h_xid)

    # ---- Session R (Django connection in its own thread; never commits). ----
    def recorder(execute, sql, params, many, context):
        r_state["statements"].append({"sql": sql, "params_count": len(params or []), "many": bool(many)})
        return execute(sql, params, many, context)

    def describe_connection(rconn):
        raw = rconn.connection
        if raw is None or raw.closed:
            return {"connection_open": False, "in_atomic_block": rconn.in_atomic_block,
                    "pq_transaction_status": None, "autocommit": None}
        return {"connection_open": True, "in_atomic_block": rconn.in_atomic_block,
                "pq_transaction_status": raw.info.transaction_status.name,
                "autocommit": raw.autocommit}

    def r_worker():
        from django.db import connection as rconn
        from django.db import transaction as rtx

        def forbid_commit():
            r_state["commit_attempted"] = True
            raise RuntimeError("A5 harness: R must never commit")

        rconn.commit = forbid_commit  # mechanical no-commit guarantee for this connection
        try:
            with rtx.atomic():
                with rconn.cursor() as cur:
                    cur.execute("SET LOCAL application_name = 'a5-R'")
                    cur.execute("SET LOCAL statement_timeout = '40s'")
                    cur.execute("SET LOCAL lock_timeout = '40s'")
                    cur.execute("SET LOCAL idle_in_transaction_session_timeout = '60s'")
                    cur.execute("SELECT pg_backend_pid()")
                    r_state["pid"] = cur.fetchone()[0]
                    for name in ("transaction_isolation", "application_name",
                                 "statement_timeout", "lock_timeout"):
                        cur.execute(f"SELECT current_setting('{name}')")
                        r_state["settings"][name.replace("transaction_", "")] = cur.fetchone()[0]
                r_state["pid_event"].set()
                with rconn.execute_wrapper(recorder):
                    r_state["query_started"].set()
                    obj = (StoreEditRequest.objects.select_for_update()
                           .select_related("store", "submitted_by").get(pk=ids["request_r"]))
                r_state["returned_pk"] = obj.pk
                with rconn.cursor() as cur:
                    cur.execute("SELECT pg_current_xact_id_if_assigned()::text")
                    row = cur.fetchone()
                    r_state["xid"] = row[0] if row else None
                r_state["returned"].set()
                r_state["release"].wait(timeout=60)
                rtx.set_rollback(True)  # R never commits; atomic() exit performs the rollback
            r_state["atomic_exited_normally"] = True
        except BaseException as exc:
            r_state["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            try:
                # Taken after atomic() has exited on every path, before the connection is closed.
                r_state["rollback_state"] = describe_connection(rconn)
            except Exception as exc:
                r_state["rollback_state"] = {"error": f"{type(exc).__name__}: {exc}"}
            try:
                rconn.close()
            finally:
                r_state["pid_event"].set()
                r_state["done"].set()

    thread = threading.Thread(target=r_worker, name="a5-R", daemon=True)
    r_state["thread"] = thread
    thread.start()
    rec.require("R reported its backend pid", r_state["pid_event"].wait(timeout=OBSERVE_DEADLINE_S)
                and r_state["pid"] is not None, r_state["error"])
    r_pid = r_state["pid"]
    rec.event("r_connected", r_pid=r_pid)
    started = r_state["query_started"].wait(timeout=OBSERVE_DEADLINE_S)
    rec.require("R signalled that its locking query started within the deadline",
                started, {"error": r_state["error"], "deadline_s": OBSERVE_DEADLINE_S})
    rec.event("r_query_started")
    rec.require("R isolation is read committed (read from R's own session)",
                r_state["settings"].get("isolation") == EXPECTED_ISOLATION, r_state["settings"])

    # ---- H confirms the blocker relationship: pg_blocking_pids(R) == [H]. ----
    deadline = time.monotonic() + OBSERVE_DEADLINE_S
    blocking = None
    while time.monotonic() < deadline:
        if r_state["done"].is_set() or r_state["returned"].is_set():
            raise Inconclusive("R finished its query without waiting for H")
        blocking = q("SELECT pg_blocking_pids(%s) AS blockers", [r_pid])[0]["blockers"]
        if blocking == [h_pid]:
            break
        if blocking:
            raise Inconclusive(f"R is blocked by an unexpected backend: {blocking}")
        time.sleep(POLL_INTERVAL_S)
    rec.require("pg_blocking_pids(R) is exactly [H]", blocking == [h_pid], blocking)
    rec.event("blocker_confirmed", blockers=blocking)

    def snapshot(label):
        # PostgreSQL may retain pg_stat_activity's current-activity snapshot for the
        # lifetime of H's transaction. H queried pg_stat_activity before R existed,
        # so clear that transaction-local snapshot before observing R's live state.
        q("SELECT pg_stat_clear_snapshot()")
        activity = q(
            "SELECT pid, datname, usename, application_name, backend_type, state, wait_event_type, "
            "wait_event, backend_xid::text AS backend_xid, backend_xmin::text AS backend_xmin, "
            "xact_start, query_start, left(query, 400) AS query "
            "FROM pg_stat_activity WHERE datname = current_database() OR pid IN (%s, %s) ORDER BY pid",
            [h_pid, r_pid])
        locks = q(
            "SELECT l.pid, l.locktype, l.database, l.relation, c.relname, l.page, l.tuple, "
            "l.transactionid::text AS transactionid, l.virtualxid, l.mode, l.granted, l.waitstart "
            "FROM pg_locks l LEFT JOIN pg_class c ON c.oid = l.relation "
            "WHERE l.pid IN (%s, %s) ORDER BY l.pid, l.locktype, l.granted DESC",
            [h_pid, r_pid])
        blockers = q("SELECT pg_blocking_pids(%s) AS blockers", [r_pid])[0]["blockers"]
        return {"label": label, "taken_at": now(), "activity": activity, "locks": locks,
                "blocking_pids_of_r": blockers,
                "note": "Row-level locks are not listed in pg_locks; tuple rows are corroboration only."}

    snap_wait = snapshot("while_r_waiting_before_probe")
    contamination = [a for a in snap_wait["activity"]
                     if a["backend_type"] == "client backend" and a["pid"] not in (h_pid, r_pid)]
    rec.require("no third client backend", not contamination, contamination)
    r_activity = next((a for a in snap_wait["activity"] if a["pid"] == r_pid), None)
    rec.require("R is active and waiting on a Lock event",
                bool(r_activity) and r_activity["state"] == "active"
                and r_activity["wait_event_type"] == "Lock", r_activity)
    ungranted = [row for row in snap_wait["locks"] if row["pid"] == r_pid and not row["granted"]]
    attributable = False
    for row in ungranted:
        if row["locktype"] == "transactionid" and row["transactionid"] is not None \
                and int(row["transactionid"]) == h_xid:
            attributable = True
        if row["locktype"] == "tuple" and row["relation"] == relation_oids.get(lock_rel):
            attributable = True
    rec.require("R's ungranted wait is attributable to H's transaction or the target relation",
                attributable, ungranted)
    tuple_rows = [row for row in snap_wait["locks"] if row["locktype"] == "tuple"]
    rec.check("tuple-lock rows present (informational; absence is not a failure)", True,
              {"count": len(tuple_rows)})
    executed = [s for s in r_state["statements"]
                if "stores_storeeditrequest" in s["sql"] and "FOR UPDATE" in s["sql"]]
    rec.require("R executed exactly one locking statement", len(executed) == 1, len(executed))
    exec_sha = sha256_text(normalize_sql(executed[0]["sql"]))
    orm_sql["executed_by_r_sha256"] = exec_sha
    orm_sql["executed_sha256_matches"] = exec_sha == EXPECTED_SQL_SHA256
    orm_sql["r_statements"] = r_state["statements"]
    rec.write_json("orm-sql", orm_sql)
    rec.require("SQL executed by R equals the E1 SQL hash", exec_sha == EXPECTED_SQL_SHA256, exec_sha)

    # ---- NOWAIT probe inside a savepoint. ----
    from psycopg import pq

    probe = state["probe"]
    conn.execute("SAVEPOINT a5_probe")
    rec.event("probe_start", statement=probe_sql, target=probe_rel, id=probe_id)
    try:
        rows = q(probe_sql, [probe_id])
        probe["outcome"] = "acquired"
        probe["rows"] = rows
        conn.execute("RELEASE SAVEPOINT a5_probe")
        probe["savepoint_recovered"] = True
    except psycopg.errors.LockNotAvailable as exc:
        probe["outcome"] = "lock_not_available"
        probe["sqlstate"] = exc.sqlstate
        conn.execute("ROLLBACK TO SAVEPOINT a5_probe")
        usable = q("SELECT 1 AS ok")[0]["ok"] == 1
        probe["savepoint_recovered"] = bool(usable and conn.info.transaction_status == pq.TransactionStatus.INTRANS)
        conn.execute("RELEASE SAVEPOINT a5_probe")
    except psycopg.Error as exc:
        probe["outcome"] = "error"
        probe["sqlstate"] = exc.sqlstate
        raise Inconclusive(f"probe failed with SQLSTATE {exc.sqlstate}")
    rec.event("probe_done", **{k: probe.get(k) for k in ("outcome", "sqlstate")})
    rec.write_json("probe", {"statement": probe_sql, "parameter_types": ["int"],
                             "target": ctx["probe_target"], **probe})
    rec.require("probe outcome is acquired or 55P03",
                probe["outcome"] == "acquired"
                or (probe["outcome"] == "lock_not_available" and probe["sqlstate"] == "55P03"),
                probe)
    rec.require("H's transaction stayed usable after the probe", probe["savepoint_recovered"] is True, probe)

    snap_after = snapshot("after_probe_r_still_waiting")
    rec.write_json("pg-stat-activity", {"before_probe": snap_wait["activity"], "after_probe": snap_after["activity"]})
    rec.write_json("pg-locks", {"before_probe": snap_wait["locks"], "after_probe": snap_after["locks"],
                                "note": snap_wait["note"]})
    rec.write_json("blocking", {"before_probe": snap_wait["blocking_pids_of_r"],
                                "after_probe": snap_after["blocking_pids_of_r"],
                                "h_pid": h_pid, "r_pid": r_pid, "h_xid": h_xid})
    rec.require("R was still blocked only by H after the probe",
                snap_after["blocking_pids_of_r"] == [h_pid] and not r_state["returned"].is_set(),
                snap_after["blocking_pids_of_r"])
    contamination_after = [a for a in snap_after["activity"]
                           if a["backend_type"] == "client backend" and a["pid"] not in (h_pid, r_pid)]
    rec.require("no third client backend after the probe", not contamination_after, contamination_after)

    # Classification: only after every validity check above passed.
    state["classification"] = "OBSERVED" if probe["outcome"] == "lock_not_available" else "NOT_OBSERVED"
    rec.event("classified", classification=state["classification"])


def teardown(rec, h, r_state, cleanup):
    """Guaranteed rollback and bounded cleanup; every outcome is recorded conservatively.

    A rollback flag is true only when it is evidenced: H's transaction is idle after
    rollback; R's atomic() block exited, R's connection was idle (not in an atomic block)
    afterwards, no commit was attempted and the server reports R's transaction as aborted.
    Termination, timeout and exception paths leave the flag false unless the same
    evidence exists.
    """
    conn = h.get("conn")
    # 1. Roll back H (releases the deliberately held row lock).
    try:
        if conn is None:
            cleanup["h_rolled_back"] = True  # H never opened: nothing was held
            cleanup["h_rollback_evidence"] = {"h_never_opened": True}
        elif conn.closed:
            cleanup["h_rolled_back"] = False
            cleanup["h_rollback_evidence"] = {"rollback_called": False,
                                              "note": "H connection was already closed"}
        else:
            conn.rollback()
            status = conn.info.transaction_status.name
            cleanup["h_rollback_evidence"] = {"rollback_called": True, "pq_transaction_status": status}
            cleanup["h_rolled_back"] = status == "IDLE"
            rec.event("h_rolled_back", pq_transaction_status=status)
    except Exception as exc:
        cleanup["h_rolled_back"] = False
        cleanup["notes"].append(f"H rollback failed: {exc}")
    finally:
        r_state["release"].set()

    # 2. Let R finish; terminate it from H only if it does not exit in time.
    thread = r_state.get("thread")
    if thread is not None:
        thread.join(timeout=R_RELEASE_WAIT_S)
        if thread.is_alive() and conn is not None and not conn.closed and r_state["pid"]:
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT pg_terminate_backend(%s)", [r_state["pid"]])
                conn.rollback()
                cleanup["r_terminated_by_h"] = True
                cleanup["notes"].append("R did not exit in time and was terminated from H")
                thread.join(timeout=R_RELEASE_WAIT_S)
            except Exception as exc:
                cleanup["notes"].append(f"terminate fallback failed: {exc}")

    # 3. Evidence of R's rollback.
    cleanup["r_commit_attempted"] = bool(r_state["commit_attempted"])
    if thread is None:
        cleanup["r_rolled_back"] = True  # R never started
        cleanup["r_rollback_evidence"] = {"r_never_started": True}
    else:
        server_status = None
        if r_state["xid"] and conn is not None and not conn.closed:
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT pg_xact_status(CAST(%s AS text)::xid8)", [r_state["xid"]])
                    server_status = cur.fetchone()[0]
                conn.rollback()
            except Exception as exc:
                cleanup["notes"].append(f"pg_xact_status check failed: {exc}")
        state = r_state["rollback_state"] or {}
        finished = not thread.is_alive()
        cleanup["r_rollback_evidence"] = {
            "thread_finished": finished,
            "commit_attempted": cleanup["r_commit_attempted"],
            "atomic_exited_normally": r_state["atomic_exited_normally"],
            "connection_state_after_atomic": state,
            "r_xid": r_state["xid"],
            "server_xact_status": server_status,
            "r_error": r_state["error"],
            "terminated_by_h": cleanup["r_terminated_by_h"],
        }
        cleanup["r_rolled_back"] = bool(
            finished
            and not cleanup["r_commit_attempted"]
            and state.get("connection_open") is True
            and state.get("in_atomic_block") is False
            and state.get("pq_transaction_status") == "IDLE"
            and server_status == "aborted"
        )

    if conn is not None and not conn.closed:
        try:
            conn.close()
        except Exception as exc:
            cleanup["notes"].append(f"H close failed: {exc}")
    rec.event("teardown_done", h_rolled_back=cleanup["h_rolled_back"],
              r_rolled_back=cleanup["r_rolled_back"])


if __name__ == "__main__":
    main()
