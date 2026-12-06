"""LOG-873 / E1, O1 section: generated SQL and EXPLAIN for one query.

Query under review (exactly):
    StoreEditRequest.objects.select_for_update().select_related("store", "submitted_by").get(pk=...)

Runs only against the E1 disposable database, after the read-only catalog report.
It inserts a minimal fixture, captures the SQL Django would send WITHOUT executing
it (an execute wrapper records the statement and aborts), and runs
EXPLAIN (VERBOSE, COSTS, SETTINGS) on that SQL. It never runs EXPLAIN ANALYZE, never
executes the locking query, never opens a second transaction and never probes locks.
"""
import json
import os
import re
import sys
from pathlib import Path

EXPECTED_DATABASE = "test_pinmarket_wp02_e1_disposable"


class _Captured(Exception):
    """Raised by the execute wrapper so the captured statement is never executed."""


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


def main():
    out = Path(os.environ["E1_OUTPUT_DIR"])
    out.mkdir(parents=True, exist_ok=True)

    sys.path.insert(0, os.getcwd())
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FreshMarket.settings")

    import django

    django.setup()

    from django.contrib.auth import get_user_model
    from django.db import connection, transaction
    from django.db.models import query as query_module

    from stores.models import Store, StoreEditRequest, Vendor

    User = get_user_model()

    settings = connection.settings_dict
    if settings["HOST"] != "127.0.0.1" or settings["NAME"] != EXPECTED_DATABASE:
        fail("Connection settings do not point at the job-local E1 disposable database")
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT current_database(), current_setting('server_version_num')::int / 10000, version()"
        )
        database, major, version = cursor.fetchone()
    if database != EXPECTED_DATABASE or major != 18:
        fail(f"Unexpected server identity: database={database} major={major}")

    # --- Minimal controlled fixture (synthetic values only). ---
    with transaction.atomic():
        owner = User.objects.create_user(mobile="+989121110101", password="o1-fixture-pass-0001")
        submitter = User.objects.create_user(mobile="+989121110102", password="o1-fixture-pass-0002")
        vendor = Vendor.objects.create(user=owner, name="O1 fixture vendor")
        store = Store.objects.create(
            vendor=vendor,
            name="O1 fixture store",
            slug="o1-fixture-store",
            neighborhood="o1-fixture",
            address="o1 fixture address",
            phone_number="02100000000",
        )
        edit_request = StoreEditRequest.objects.create(
            store=store, submitted_by=submitter, changes={},
        )
        pk = edit_request.pk

    tables = {
        "edit_request": StoreEditRequest._meta.db_table,
        "store": Store._meta.db_table,
        "user": User._meta.db_table,
        "vendor": Vendor._meta.db_table,
    }
    with connection.cursor() as cursor:
        # Plain statistics collection (not EXPLAIN ANALYZE) so estimates reflect the fixture.
        for table in tables.values():
            cursor.execute(f'ANALYZE "{table}"')

    # --- Capture the exact SQL of the real ORM call without executing it. ---
    captured = []

    def wrapper(execute, sql, params, many, context):
        captured.append((sql, params, many))
        raise _Captured()

    with transaction.atomic():
        with connection.execute_wrapper(wrapper):
            try:
                (
                    StoreEditRequest.objects.select_for_update()
                    .select_related("store", "submitted_by")
                    .get(pk=pk)
                )
            except _Captured:
                pass
        # sql_with_params() view of an equivalent queryset (cross-check only).
        replica = (
            StoreEditRequest.objects.select_for_update()
            .select_related("store", "submitted_by")
            .filter(pk=pk)
            .order_by()
        )
        limit = getattr(query_module, "MAX_GET_RESULTS", None)
        if limit is not None:
            replica.query.set_limits(high=limit)
        replica_sql, replica_params = replica.query.sql_with_params()
        transaction.set_rollback(True)  # nothing was executed; keep the session clean

    if len(captured) != 1:
        fail(f"Expected exactly one captured statement, got {len(captured)}")
    sql, params, many = captured[0]
    params = list(params or [])
    if many or not sql.strip() or not params:
        fail("Captured statement is empty, executemany or has no parameters")
    if "FOR UPDATE" not in sql:
        fail("Captured SQL has no FOR UPDATE locking clause")

    locking_match = re.search(r"\bFOR\s+(?:NO\s+KEY\s+)?(?:UPDATE|SHARE|KEY\s+SHARE)\b.*$", sql, re.S)
    locking_clause = locking_match.group(0).strip() if locking_match else None

    parameters = [
        {"position": index, "python_type": type(value).__name__, "value": "<redacted>"}
        for index, value in enumerate(params)
    ]

    # --- EXPLAIN of the same statement (never ANALYZE). ---
    def inline(statement, values):
        with connection.cursor() as cursor:
            mogrify = getattr(cursor.cursor, "mogrify", None)
            if mogrify is not None:
                text = mogrify(statement, values)
                return text.decode() if isinstance(text, bytes) else text
        if all(isinstance(value, int) and not isinstance(value, bool) for value in values):
            return statement % tuple(int(value) for value in values)
        fail("Cannot inline non-integer parameters for EXPLAIN")

    explain_sql = "EXPLAIN (VERBOSE, COSTS, SETTINGS) " + inline(sql, params)
    if not explain_sql.startswith("EXPLAIN (VERBOSE, COSTS, SETTINGS) SELECT "):
        fail("EXPLAIN statement does not have the authorized form")
    with connection.cursor() as cursor:
        cursor.execute(explain_sql)
        explain_lines = [row[0] for row in cursor.fetchall()]
        cursor.execute(
            "SELECT name, setting, COALESCE(unit, ''), source FROM pg_settings "
            "WHERE name ~ '^enable_' OR name IN ("
            "'seq_page_cost','random_page_cost','cpu_tuple_cost','cpu_index_tuple_cost',"
            "'cpu_operator_cost','effective_cache_size','work_mem','join_collapse_limit',"
            "'from_collapse_limit','geqo','geqo_threshold','default_statistics_target',"
            "'plan_cache_mode','jit','max_parallel_workers_per_gather') ORDER BY name"
        )
        planner_settings = [
            {"name": n, "setting": s, "unit": u, "source": src}
            for n, s, u, src in cursor.fetchall()
        ]
        counts = {}
        for label, table in tables.items():
            cursor.execute(f'SELECT count(*) FROM "{table}"')
            counts[table] = cursor.fetchone()[0]
        cursor.execute(
            "SELECT tablename, indexname, indexdef FROM pg_indexes "
            "WHERE schemaname = 'public' AND tablename = ANY(%s) ORDER BY tablename, indexname",
            [list(tables.values())],
        )
        indexes = [
            {"table": t, "index": i, "definition": d} for t, i, d in cursor.fetchall()
        ]

    if not explain_lines:
        fail("EXPLAIN produced no output")
    plan_text = "\n".join(explain_lines)
    lockrows_present = any("LockRows" in line for line in explain_lines)
    node_lines = [
        {"indent": len(line) - len(line.lstrip(" ")), "text": line.strip()}
        for position, line in enumerate(explain_lines)
        if "->" in line or position == 0
    ]
    indexes_used = sorted(
        set(re.findall(r"Index(?: Only)? Scan(?: Backward)? using (\S+)", plan_text))
        | set(re.findall(r"Bitmap Index Scan on (\S+)", plan_text))
    )

    report = {
        "scope": "LOG-873 E1 O1: generated SQL and EXPLAIN only; no lock probe, no A5, no EXPLAIN ANALYZE",
        "query": 'StoreEditRequest.objects.select_for_update().select_related("store", "submitted_by").get(pk=...)',
        "database": database,
        "server_version": version,
        "django_version": django.get_version(),
        "sql": sql,
        "sql_capture_method": (
            "connection.execute_wrapper recorded the statement of the real .get() call and "
            "aborted it before execution; the locking query was never executed"
        ),
        "sql_with_params_crosscheck": {
            "sql": replica_sql,
            "sql_identical_to_captured": replica_sql == sql,
            "params_count_identical": len(replica_params) == len(params),
        },
        "parameters": parameters,
        "parameters_note": "Values are redacted; the fixture values are synthetic and non-sensitive.",
        "locking_clause": locking_clause,
        "locking_clause_has_of": bool(locking_clause and re.search(r"\bOF\b", locking_clause)),
        "explain_statement_options": "EXPLAIN (VERBOSE, COSTS, SETTINGS)",
        "explain_lines": explain_lines,
        "plan_analysis": {
            "lockrows_present": lockrows_present,
            "plan_node_lines": node_lines,
            "ctid_output_lines": [line.strip() for line in explain_lines if "ctid" in line],
            "indexes_used": indexes_used,
            "row_marks_note": (
                "PostgreSQL text-format EXPLAIN does not print row marks. Because the SQL has FOR UPDATE "
                "without OF, PostgreSQL applies the lock to every relation in the FROM list "
                "(source inference from the SQL; the ctid outputs above are supporting context only)."
            ),
        },
        "planner_settings": planner_settings,
        "fixture_row_counts": counts,
        "fixture_statistics": "Plain ANALYZE (statistics collection, not EXPLAIN ANALYZE) was run on the four fixture relations",
        "indexes_on_relations": indexes,
        "explain_analyze_executed": False,
        "lock_probe_executed": False,
        "evidence_limit": (
            "EXPLAIN shows plan shape only. It does not prove the order in which row locks are "
            "acquired, nor any wait-for edge or deadlock."
        ),
    }

    (out / "o1-generated-sql.sql").write_text(sql + "\n")
    (out / "o1-parameters-redacted.json").write_text(json.dumps(parameters, indent=2) + "\n")
    (out / "o1-explain.txt").write_text(plan_text + "\n")
    (out / "o1-report.json").write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(sql)
    print(plan_text)


if __name__ == "__main__":
    main()
