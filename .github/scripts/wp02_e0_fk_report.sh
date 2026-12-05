#!/usr/bin/env bash
# LOG-859 / WP-02-A E0. Read-only: every statement here runs in a read-only
# session. Usage: wp02_e0_fk_report.sh preflight|report
set -euo pipefail

readonly EXPECTED_DATABASE="test_pinmarket_wp02_disposable"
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
  # Relations owned by an extension (PostGIS) are expected in a fresh database.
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

report() {
  assert_identity
  local output="${E0_OUTPUT_DIR:?}/e0-fk-catalog.json"
  mkdir -p "$E0_OUTPUT_DIR"
  query "
    WITH targets(position, source_table, source_column) AS (
      VALUES (1, 'orders_vendororder', 'store_id'),
             (2, 'orders_orderitem',   'product_id'),
             (3, 'cart_cartitem',      'product_id')
    )
    SELECT jsonb_pretty(jsonb_build_object(
             'database', current_database(),
             'server_version', version(),
             'foreign_keys', jsonb_agg(jsonb_build_object(
               'target', t.source_table || '.' || t.source_column,
               'constraints', COALESCE(m.found, '[]'::jsonb)
             ) ORDER BY t.position)))
      FROM targets t
      LEFT JOIN LATERAL (
        SELECT jsonb_agg(jsonb_build_object(
                 'constraint_name', c.conname,
                 'source', sn.nspname || '.' || s.relname || '.' || sa.attname,
                 'referenced', rn.nspname || '.' || r.relname || '.' || ra.attname,
                 'column_count', cardinality(c.conkey),
                 'definition', pg_get_constraintdef(c.oid),
                 'condeferrable', c.condeferrable,
                 'condeferred', c.condeferred,
                 'convalidated', c.convalidated,
                 'conenforced', c.conenforced,
                 'confmatchtype', c.confmatchtype,
                 'confupdtype', c.confupdtype,
                 'confdeltype', c.confdeltype
               ) ORDER BY c.conname) AS found
          FROM pg_constraint c
          JOIN pg_class s      ON s.oid = c.conrelid
          JOIN pg_namespace sn ON sn.oid = s.relnamespace
          JOIN pg_class r      ON r.oid = c.confrelid
          JOIN pg_namespace rn ON rn.oid = r.relnamespace
          JOIN pg_attribute sa ON sa.attrelid = c.conrelid  AND sa.attnum = ANY (c.conkey)
          JOIN pg_attribute ra ON ra.attrelid = c.confrelid
                              AND ra.attnum = c.confkey[array_position(c.conkey, sa.attnum)]
         WHERE c.contype = 'f'
           AND sn.nspname = 'public'
           AND s.relname = t.source_table
           AND sa.attname = t.source_column
      ) m ON true
  " > "$output"

  cat "$output"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    { echo "## WP-02-A E0 foreign key catalog"; echo '```json'; cat "$output"; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
  fi
  local problems
  problems="$(jq -r '
    (if (.foreign_keys | length) != 3 then "expected 3 targets, got \(.foreign_keys | length)" else empty end),
    (.foreign_keys[]
      | if (.constraints | length) != 1
        then "\(.target): expected exactly one foreign key, found \(.constraints | length)"
        elif .constraints[0].column_count != 1
        then "\(.target): the foreign key is composite"
        else empty end)
  ' "$output")"
  if [[ -n "$problems" ]]; then
    while IFS= read -r line; do echo "::error::$line"; done <<< "$problems"
    exit 1
  fi
}

case "${1:-}" in
  preflight) preflight ;;
  report) report ;;
  *) echo "usage: $0 preflight|report" >&2; exit 2 ;;
esac
