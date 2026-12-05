#!/usr/bin/env bash
# LOG-859 / LOG-863 / WP-02-A E0. Read-only: every statement here runs in a
# read-only session. Usage: wp02_e0_fk_report.sh preflight|report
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
  # One statement, so every section of the report comes from one snapshot.
  # Column lists are built from unnest(conkey, confkey) WITH ORDINALITY: the two
  # arrays are walked together and aggregated by their position in the key.
  query "
    WITH targets(relation) AS (
      VALUES ('public.stores_store'),
             ('public.stores_product')
    ),
    resolved AS (
      SELECT relation, to_regclass(relation)::oid AS relation_oid
        FROM targets
    ),
    matching AS (
      SELECT c.*
        FROM pg_constraint c
       WHERE c.contype = 'f'
         AND EXISTS (
               SELECT 1 FROM resolved t
                WHERE t.relation_oid IN (c.conrelid, c.confrelid))
    )
    SELECT jsonb_pretty(jsonb_build_object(
             'database', current_database(),
             'server_version', version(),
             'server_version_num', current_setting('server_version_num')::int,
             'schema_scope', 'pinned WP-02-A E0 migration closure only; not the repository head schema',
             'target_relations', (
               SELECT jsonb_agg(jsonb_build_object(
                        'relation', relation,
                        'exists', relation_oid IS NOT NULL
                      ) ORDER BY relation)
                 FROM resolved),
             'applied_migrations', (
               SELECT COALESCE(jsonb_agg(app || '.' || name ORDER BY id), '[]'::jsonb)
                 FROM django_migrations),
             'foreign_key_count', (SELECT count(*) FROM matching),
             'foreign_keys', (
               SELECT COALESCE(jsonb_agg(jsonb_build_object(
                        'constraint_name', c.conname,
                        'referencing', jsonb_build_object(
                          'schema', sn.nspname,
                          'table', s.relname,
                          'columns', k.referencing_columns),
                        'referenced', jsonb_build_object(
                          'schema', rn.nspname,
                          'table', r.relname,
                          'columns', k.referenced_columns),
                        'column_count', cardinality(c.conkey),
                        'definition', pg_get_constraintdef(c.oid),
                        'condeferrable', c.condeferrable,
                        'condeferred', c.condeferred,
                        'convalidated', c.convalidated,
                        'conenforced', c.conenforced,
                        'confmatchtype', c.confmatchtype,
                        'confupdtype', c.confupdtype,
                        'confdeltype', c.confdeltype
                      ) ORDER BY sn.nspname, s.relname, c.conname), '[]'::jsonb)
                 FROM matching c
                 JOIN pg_class s      ON s.oid = c.conrelid
                 JOIN pg_namespace sn ON sn.oid = s.relnamespace
                 JOIN pg_class r      ON r.oid = c.confrelid
                 JOIN pg_namespace rn ON rn.oid = r.relnamespace
                CROSS JOIN LATERAL (
                  SELECT jsonb_agg(sa.attname ORDER BY pair.position) AS referencing_columns,
                         jsonb_agg(ra.attname ORDER BY pair.position) AS referenced_columns
                    FROM unnest(c.conkey, c.confkey) WITH ORDINALITY
                           AS pair(referencing_attnum, referenced_attnum, position)
                    JOIN pg_attribute sa ON sa.attrelid = c.conrelid
                                        AND sa.attnum = pair.referencing_attnum
                    JOIN pg_attribute ra ON ra.attrelid = c.confrelid
                                        AND ra.attnum = pair.referenced_attnum
                ) k)
           ))
  " > "$output"

  cat "$output"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    { echo "## WP-02-A E0 foreign key catalog: stores_store and stores_product"; echo '```json'; cat "$output"; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
  fi

  # Integrity of the report itself. The number of foreign keys is not asserted.
  local problems
  problems="$(jq -r --slurpfile pinned "$E0_OUTPUT_DIR/applied-migrations.json" '
    (if (.target_relations | length) != 2
       then "expected 2 target relations, got \(.target_relations | length)" else empty end),
    (.target_relations[] | select(.exists != true) | "target relation is missing: \(.relation)"),
    (if (.applied_migrations | sort) != ($pinned[0] | sort)
       then "django_migrations differs from the applied pinned closure" else empty end),
    (if .foreign_key_count != (.foreign_keys | length)
       then "catalog has \(.foreign_key_count) foreign keys but the report lists \(.foreign_keys | length)"
       else empty end),
    (.foreign_keys[]
      | select((.referencing.columns | length) != .column_count
               or (.referenced.columns | length) != .column_count)
      | "\(.constraint_name): column lists do not match the key length")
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
