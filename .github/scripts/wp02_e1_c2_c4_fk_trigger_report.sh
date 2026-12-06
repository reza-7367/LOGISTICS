#!/usr/bin/env bash
# LOG-873 / E1: bounded current-schema FK and RI-trigger catalog, plus acceptance.
# Usage: wp02_e1_c2_c4_fk_trigger_report.sh preflight|context|report|accept
# The catalog statement runs in a read-only session. SQL is passed through a quoted
# heredoc so the shell never rewrites JSON string literals.
set -euo pipefail

readonly EXPECTED_DATABASE="test_pinmarket_wp02_e1_disposable"
readonly OUT="${E1_OUTPUT_DIR:?}"
export PGOPTIONS="-c default_transaction_read_only=on -c search_path=public"

query() {
  psql -X -v ON_ERROR_STOP=1 -At -c "$1"
}

assert_identity() {
  [[ "${PGHOST:-}" == "127.0.0.1" ]] || { echo "::error::PGHOST is not the job-local service"; exit 1; }
  local database major
  database="$(query "SELECT current_database()")"
  major="$(query "SELECT current_setting('server_version_num')::int / 10000")"
  echo "database=$database"
  query "SELECT version()"
  [[ "$database" == "$EXPECTED_DATABASE" ]] || { echo "::error::Unexpected database: $database"; exit 1; }
  [[ "$major" == "18" ]] || { echo "::error::Unexpected PostgreSQL major: $major"; exit 1; }
}

preflight() {
  assert_identity
  local relations
  relations="$(query "
    SELECT count(*)
      FROM pg_class c
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = 'public'
       AND c.relkind IN ('r', 'p', 'v', 'm')
       AND NOT EXISTS (
             SELECT 1 FROM pg_depend d
              WHERE d.classid = 'pg_class'::regclass
                AND d.objid = c.oid
                AND d.deptype = 'e')")"
  echo "project_relations_before_migrate=$relations"
  [[ "$relations" == "0" ]] || { echo "::error::Database is not fresh"; exit 1; }
}

context() {
  assert_identity > /dev/null
  mkdir -p "$OUT"
  {
    echo "postgres_version=$(query "SELECT version()")"
    echo "server_version_num=$(query "SELECT current_setting('server_version_num')")"
    echo "postgis_extension_version=$(query "SELECT extversion FROM pg_extension WHERE extname = 'postgis'")"
    echo "postgis_full_version=$(query "SELECT postgis_full_version()")"
    echo "database=$(query "SELECT current_database()")"
    echo "pghost=$PGHOST"
  } >> "$OUT/run-context.txt"
}

report() {
  assert_identity
  [[ "$(query "SHOW transaction_read_only")" == "on" ]] \
    || { echo "::error::Catalog session is not read-only"; exit 1; }
  local snapshot="$OUT/e1-fk-trigger-snapshot.json"
  mkdir -p "$OUT"
  # One statement, so every section comes from one snapshot. Column pairs walk
  # unnest(conkey, confkey) WITH ORDINALITY together. Constraints are found by
  # relation OID and ordered column pair, never by generated constraint name.
  psql -X -v ON_ERROR_STOP=1 -At -f - > "$snapshot" <<'SQL'
WITH required(seq, candidate, referencing_table, referencing_column,
              referenced_table, referenced_column) AS (
  VALUES (1, 'C2', 'orders_order',           'user_id',  'accounts_user', 'id'),
         (2, 'C2', 'accounts_useraddress',   'user_id',  'accounts_user', 'id'),
         (3, 'C2', 'orders_vendororder',     'store_id', 'stores_store',  'id'),
         (4, 'C4', 'stores_store',           'vendor_id','stores_vendor', 'id'),
         (5, 'C3', 'stores_storemembership', 'store_id', 'stores_store',  'id')
),
resolved AS (
  SELECT q.*,
         to_regclass('public.' || q.referencing_table)::oid AS referencing_oid,
         to_regclass('public.' || q.referenced_table)::oid  AS referenced_oid
    FROM required q
),
fks AS (
  SELECT r.seq, r.candidate, c.oid AS constraint_oid, c.conname AS constraint_name,
         sn.nspname AS referencing_schema, s.relname AS referencing_table,
         rn.nspname AS referenced_schema, t.relname AS referenced_table,
         k.referencing_columns, k.referenced_columns,
         cardinality(c.conkey) AS column_count,
         pg_get_constraintdef(c.oid) AS definition,
         c.condeferrable, c.condeferred, c.convalidated, c.conenforced,
         c.confmatchtype::text AS confmatchtype,
         c.confupdtype::text AS confupdtype,
         c.confdeltype::text AS confdeltype
    FROM resolved r
    JOIN pg_constraint c ON c.contype = 'f'
                        AND c.conrelid = r.referencing_oid
                        AND c.confrelid = r.referenced_oid
    JOIN pg_class s      ON s.oid = c.conrelid
    JOIN pg_namespace sn ON sn.oid = s.relnamespace
    JOIN pg_class t      ON t.oid = c.confrelid
    JOIN pg_namespace rn ON rn.oid = t.relnamespace
   CROSS JOIN LATERAL (
     SELECT jsonb_agg(sa.attname ORDER BY pair.position) AS referencing_columns,
            jsonb_agg(ra.attname ORDER BY pair.position) AS referenced_columns
       FROM unnest(c.conkey, c.confkey) WITH ORDINALITY
              AS pair(referencing_attnum, referenced_attnum, position)
       JOIN pg_attribute sa ON sa.attrelid = c.conrelid
                           AND sa.attnum = pair.referencing_attnum
       JOIN pg_attribute ra ON ra.attrelid = c.confrelid
                           AND ra.attnum = pair.referenced_attnum
   ) k
   WHERE cardinality(c.conkey) = 1
     AND cardinality(c.confkey) = 1
     AND k.referencing_columns = jsonb_build_array(r.referencing_column)
     AND k.referenced_columns  = jsonb_build_array(r.referenced_column)
),
ri AS (
  SELECT f.seq, f.constraint_oid, tg.oid AS trigger_oid, tg.tgname,
         tn.nspname AS trigger_schema, tr.relname AS trigger_table,
         pn.nspname AS function_schema, p.proname AS function_name,
         tg.tgtype, tg.tgenabled::text AS tgenabled,
         tg.tgdeferrable, tg.tginitdeferred, tg.tgisinternal,
         pg_get_triggerdef(tg.oid) AS definition
    FROM fks f
    JOIN pg_trigger tg   ON tg.tgconstraint = f.constraint_oid
    JOIN pg_class tr     ON tr.oid = tg.tgrelid
    JOIN pg_namespace tn ON tn.oid = tr.relnamespace
    JOIN pg_proc p       ON p.oid = tg.tgfoid
    JOIN pg_namespace pn ON pn.oid = p.pronamespace
)
SELECT jsonb_pretty(jsonb_build_object(
  'database', current_database(),
  'server_version', version(),
  'server_version_num', current_setting('server_version_num')::int,
  'postgis_extension_version',
    (SELECT extversion FROM pg_extension WHERE extname = 'postgis'),
  'postgis_full_version', postgis_full_version(),
  'schema_scope',
    'LOG-873 E1: exactly five FK relationships (C2: orders_order.user_id, accounts_useraddress.user_id, orders_vendororder.store_id; C4: stores_store.vendor_id; C3: stores_storemembership.store_id) and their RI triggers',
  'scope_exclusions',
    'stores_vendor.user_id to accounts_user.id and the Vendor.user_id unique index are LOG-870 E0 evidence and are not re-captured. No Product FK, no other FK and no index capture.',
  'applied_migrations_in_apply_order', (
    SELECT COALESCE(jsonb_agg(app || '.' || name ORDER BY id), '[]'::jsonb)
      FROM django_migrations),
  'required_relationships', (
    SELECT jsonb_agg(jsonb_build_object(
             'seq', r.seq,
             'candidate', r.candidate,
             'relationship', format('%s.%s -> %s.%s', r.referencing_table,
               r.referencing_column, r.referenced_table, r.referenced_column),
             'referencing_exists', r.referencing_oid IS NOT NULL,
             'referenced_exists', r.referenced_oid IS NOT NULL,
             'match_count', (SELECT count(*) FROM fks f WHERE f.seq = r.seq),
             'matching_constraints', (
               SELECT COALESCE(jsonb_agg(f.constraint_name ORDER BY f.constraint_name), '[]'::jsonb)
                 FROM fks f WHERE f.seq = r.seq),
             'ri_trigger_count', (SELECT count(*) FROM ri WHERE ri.seq = r.seq)
           ) ORDER BY r.seq)
      FROM resolved r),
  'foreign_keys', (
    SELECT COALESCE(jsonb_agg(jsonb_build_object(
             'seq', f.seq,
             'candidate', f.candidate,
             'constraint_name', f.constraint_name,
             'referencing', jsonb_build_object(
               'schema', f.referencing_schema, 'table', f.referencing_table,
               'columns', f.referencing_columns),
             'referenced', jsonb_build_object(
               'schema', f.referenced_schema, 'table', f.referenced_table,
               'columns', f.referenced_columns),
             'column_count', f.column_count,
             'definition', f.definition,
             'condeferrable', f.condeferrable,
             'condeferred', f.condeferred,
             'convalidated', f.convalidated,
             'conenforced', f.conenforced,
             'confmatchtype', f.confmatchtype,
             'confupdtype', f.confupdtype,
             'confdeltype', f.confdeltype,
             'ri_trigger_count', (SELECT count(*) FROM ri WHERE ri.constraint_oid = f.constraint_oid),
             'ri_triggers', (
               SELECT COALESCE(jsonb_agg(jsonb_build_object(
                        'trigger_name', ri.tgname,
                        'trigger_relation', jsonb_build_object(
                          'schema', ri.trigger_schema, 'table', ri.trigger_table),
                        'function', jsonb_build_object(
                          'schema', ri.function_schema, 'name', ri.function_name),
                        'tgtype', ri.tgtype,
                        'tgenabled', ri.tgenabled,
                        'tgdeferrable', ri.tgdeferrable,
                        'tginitdeferred', ri.tginitdeferred,
                        'tgisinternal', ri.tgisinternal,
                        'definition', ri.definition
                      ) ORDER BY ri.trigger_table, ri.tgname), '[]'::jsonb)
                 FROM ri WHERE ri.constraint_oid = f.constraint_oid)
           ) ORDER BY f.seq, f.constraint_name), '[]'::jsonb)
      FROM fks f)
));
SQL

  # Split one snapshot into the two requested structured reports.
  jq 'del(.foreign_keys[].ri_triggers)' "$snapshot" > "$OUT/e1-fk-catalog.json"
  jq '[.foreign_keys[] | {seq, candidate, constraint_name,
        referencing_table: .referencing.table, referenced_table: .referenced.table,
        ri_trigger_count, ri_triggers}]' "$snapshot" > "$OUT/e1-ri-triggers.json"
  cat "$snapshot"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    { echo "## LOG-873 E1 FK and RI-trigger catalog"; echo '```json'; cat "$snapshot"; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
  fi

  # Fail closed on the report's own integrity (no global FK/trigger count assumed).
  local problems
  problems="$(jq -r --slurpfile manifest "$OUT/pinned-manifest.json" '
    (if (.required_relationships | length) != 5 then "expected exactly 5 required relationships" else empty end),
    (.required_relationships[]
      | select(.referencing_exists != true or .referenced_exists != true)
      | "relation missing for: \(.relationship)"),
    (.required_relationships[]
      | select(.match_count != 1)
      | "expected exactly one FK for \(.relationship), found \(.match_count)"),
    (.required_relationships[]
      | select(.ri_trigger_count < 1)
      | "no RI triggers for \(.relationship)"),
    (if (.foreign_keys | length) != 5 then "expected exactly 5 foreign keys in the report" else empty end),
    (if .postgis_extension_version == null then "postgis extension version was not recorded" else empty end),
    (if (.applied_migrations_in_apply_order | length) != 47
        or (.applied_migrations_in_apply_order | sort) != ($manifest[0].migrations | sort)
       then "django_migrations differs from the pinned 47-migration manifest" else empty end)
  ' "$snapshot")"
  if [[ -n "$problems" ]]; then
    while IFS= read -r line; do echo "::error::$line"; done <<< "$problems"
    exit 1
  fi
}

accept() {
  local snapshot="$OUT/e1-fk-trigger-snapshot.json"
  local o1="$OUT/o1-report.json"
  local acceptance="$OUT/e1-acceptance.json"
  jq -n \
    --slurpfile snap "$snapshot" \
    --slurpfile fk "$OUT/e1-fk-catalog.json" \
    --slurpfile tr "$OUT/e1-ri-triggers.json" \
    --slurpfile o1 "$o1" \
    --slurpfile manifest "$OUT/pinned-manifest.json" \
    --arg context "$(cat "$OUT/run-context.txt")" '
    $snap[0] as $s | $o1[0] as $o | $manifest[0] as $m |
    ["orders_order","accounts_useraddress","orders_vendororder","stores_store","stores_storemembership"] as $allowed |
    [
      {name: "database identity and PostgreSQL major 18",
       passed: ($s.database == "test_pinmarket_wp02_e1_disposable"
                and (($s.server_version_num / 10000) | floor) == 18
                and $o.database == $s.database)},
      {name: "PostGIS version recorded",
       passed: ($s.postgis_extension_version != null and ($context | test("postgis_extension_version=[0-9]")))},
      {name: "run context has commit, run id, attempt, image and database",
       passed: ($context | (test("commit=[0-9a-f]{40}") and test("run_id=[0-9]+") and test("run_attempt=[0-9]+")
                and test("image=postgis/postgis:18-3.6") and test("database=test_pinmarket_wp02_e1_disposable")))},
      {name: "exactly 47 migrations applied and equal to the pinned manifest",
       passed: ($m.migration_count == 47 and ($m.migrations | length) == 47
                and ($s.applied_migrations_in_apply_order | length) == 47
                and ($s.applied_migrations_in_apply_order | sort) == ($m.migrations | sort))},
      {name: "exactly five required relationships, one FK each",
       passed: (($s.required_relationships | length) == 5
                and all($s.required_relationships[]; .match_count == 1 and .referencing_exists and .referenced_exists))},
      {name: "exactly five foreign keys reported",
       passed: (($s.foreign_keys | length) == 5)},
      {name: "every FK has at least one RI trigger and counts agree",
       passed: all($s.foreign_keys[]; .ri_trigger_count >= 1 and (.ri_triggers | length) == .ri_trigger_count)},
      {name: "no out-of-scope relation (no E0 Vendor FK, no Product FK)",
       passed: all($s.foreign_keys[];
                   (.referencing.table | IN($allowed[]))
                   and (.referencing.table != "stores_vendor")
                   and ((.referencing.table + .referenced.table) | test("product") | not))},
      {name: "split FK and trigger reports agree with the snapshot",
       passed: (($fk[0].foreign_keys | length) == 5 and ($tr[0] | length) == 5
                and ([$tr[0][].ri_trigger_count] | add) == ([$s.foreign_keys[].ri_trigger_count] | add))},
      {name: "O1 SQL is non-empty and has a FOR UPDATE clause",
       passed: (($o.sql | length) > 0 and ($o.sql | test("FOR UPDATE")))},
      {name: "O1 parameters recorded with types and redacted values",
       passed: (($o.parameters | length) >= 1 and all($o.parameters[]; .python_type != null and .value == "<redacted>"))},
      {name: "O1 EXPLAIN is non-empty and shows LockRows",
       passed: (($o.explain_lines | length) > 0 and $o.plan_analysis.lockrows_present == true)},
      {name: "O1 fixture has exactly one StoreEditRequest row",
       passed: ($o.fixture_row_counts.stores_storeeditrequest == 1)},
      {name: "O1 ran no EXPLAIN ANALYZE and no lock probe",
       passed: ($o.explain_analyze_executed == false and $o.lock_probe_executed == false)}
    ] as $checks |
    {
      work_package: "LOG-873 / E1",
      scope: "Bounded FK/RI-trigger catalog (five relations) and O1 SQL/EXPLAIN only.",
      evidence_classification: {
        catalog: "PostgreSQL catalog evidence on a disposable database",
        o1_sql: "Django-generated SQL captured without execution",
        o1_plan: "EXPLAIN plan shape only"
      },
      not_proven: [
        "C2 A4 User-lock observation", "C3 S.2", "C4 S.3", "O1 A5 lock order",
        "trigger firing order", "any deadlock or wait-for edge",
        "Physical Design Freeze", "Global Implementation Authorization"
      ],
      checks: $checks,
      overall_passed: all($checks[]; .passed)
    }' > "$acceptance"
  cat "$acceptance"
  # SHA-256 of every output file (acceptance included; SHA256SUMS excluded).
  (cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  cat "$OUT/SHA256SUMS"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    { echo "## LOG-873 E1 acceptance"; echo '```json'; cat "$acceptance"; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
  fi
  jq -e '.overall_passed == true' "$acceptance" > /dev/null \
    || { echo "::error::E1 acceptance failed; see e1-acceptance.json"; exit 1; }
}

case "${1:-}" in
  preflight) preflight ;;
  context) context ;;
  report) report ;;
  accept) accept ;;
  *) echo "usage: $0 preflight|context|report|accept" >&2; exit 2 ;;
esac
