#!/usr/bin/env bash
# LOG-865 / WP-02-A E0, current schema. Read-only: every statement here runs in a
# read-only session. Usage: wp02_e0_current_schema_report.sh preflight|report
set -euo pipefail

readonly EXPECTED_DATABASE="test_pinmarket_wp02_current_disposable"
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
  local output="${E0_OUTPUT_DIR:?}/e0-current-schema-catalog.json"
  local manifest="$E0_OUTPUT_DIR/pinned-manifest.json"
  mkdir -p "$E0_OUTPUT_DIR"
  # One statement, so every section of the report comes from one snapshot.
  # FK column lists walk unnest(conkey, confkey) WITH ORDINALITY together.
  # Index keys are read from pg_index, not derived from Django declarations.
  query "
    WITH fk_targets(relation) AS (
      VALUES ('public.stores_store'),
             ('public.stores_product'),
             ('public.accounts_user'),
             ('public.stores_vendor')
    ),
    index_targets(relation) AS (
      SELECT relation FROM fk_targets
      UNION ALL VALUES ('public.stores_storemembership')
    ),
    fk_resolved AS (
      SELECT relation, to_regclass(relation)::oid AS relation_oid FROM fk_targets
    ),
    index_resolved AS (
      SELECT relation, to_regclass(relation)::oid AS relation_oid FROM index_targets
    ),
    fks AS (
      SELECT c.conname AS constraint_name,
             sn.nspname AS referencing_schema, s.relname AS referencing_table,
             rn.nspname AS referenced_schema, r.relname AS referenced_table,
             k.referencing_columns, k.referenced_columns,
             cardinality(c.conkey) AS column_count,
             pg_get_constraintdef(c.oid) AS definition,
             c.condeferrable, c.condeferred, c.convalidated, c.conenforced,
             c.confmatchtype, c.confupdtype, c.confdeltype
        FROM pg_constraint c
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
       ) k
       WHERE c.contype = 'f'
         AND EXISTS (
               SELECT 1 FROM fk_resolved t
                WHERE t.relation_oid IN (c.conrelid, c.confrelid))
    ),
    uniques AS (
      SELECT tn.nspname AS table_schema, t.relname AS table_name,
             x.relname AS index_name,
             k.key_columns, k.included_columns,
             i.indnkeyatts, i.indnatts,
             i.indisunique, i.indisprimary, i.indisexclusion, i.indimmediate,
             i.indisvalid, i.indisready, i.indislive, i.indnullsnotdistinct,
             pg_get_expr(i.indpred, i.indrelid) AS predicate,
             pg_get_indexdef(i.indexrelid) AS definition,
             (SELECT jsonb_build_object(
                       'constraint_name', c.conname,
                       'contype', c.contype,
                       'condeferrable', c.condeferrable,
                       'condeferred', c.condeferred,
                       'convalidated', c.convalidated,
                       'conenforced', c.conenforced,
                       'definition', pg_get_constraintdef(c.oid))
                FROM pg_constraint c
               WHERE c.conindid = i.indexrelid
                 AND c.conrelid = i.indrelid
                 AND c.contype IN ('p', 'u', 'x')) AS backing_constraint
        FROM pg_index i
        JOIN pg_class x      ON x.oid = i.indexrelid
        JOIN pg_class t      ON t.oid = i.indrelid
        JOIN pg_namespace tn ON tn.oid = t.relnamespace
       CROSS JOIN LATERAL (
         SELECT jsonb_agg(pg_get_indexdef(i.indexrelid, p.position, true) ORDER BY p.position)
                  FILTER (WHERE p.position <= i.indnkeyatts) AS key_columns,
                COALESCE(
                  jsonb_agg(pg_get_indexdef(i.indexrelid, p.position, true) ORDER BY p.position)
                    FILTER (WHERE p.position > i.indnkeyatts),
                  '[]'::jsonb) AS included_columns
           FROM generate_series(1, i.indnatts::int) AS p(position)
       ) k
       WHERE (i.indisunique OR i.indisexclusion)
         AND EXISTS (SELECT 1 FROM index_resolved q WHERE q.relation_oid = i.indrelid)
    ),
    required(referencing_table, referencing_column, referenced_table, referenced_column) AS (
      VALUES ('stores_vendor', 'user_id', 'accounts_user', 'id'),
             ('orders_order', 'user_id', 'accounts_user', 'id')
    )
    SELECT jsonb_pretty(jsonb_build_object(
             'database', current_database(),
             'server_version', version(),
             'server_version_num', current_setting('server_version_num')::int,
             'postgis_extension_version',
               (SELECT extversion FROM pg_extension WHERE extname = 'postgis'),
             'postgis_full_version', postgis_full_version(),
             'extensions', (
               SELECT jsonb_object_agg(extname, extversion) FROM pg_extension),
             'schema_scope',
               'LOG-865 current-schema E0: heads of stores, orders and cart plus their dependencies only',
             'scope_exclusions',
               'Tables and foreign keys of catalog, logistics, measurement, media_assets and django.contrib.admin are not created; their references to the target relations are absent. accounts is applied at 0001_initial only.',
             'fk_target_relations', (
               SELECT jsonb_agg(jsonb_build_object(
                        'relation', relation, 'exists', relation_oid IS NOT NULL)
                      ORDER BY relation)
                 FROM fk_resolved),
             'index_target_relations', (
               SELECT jsonb_agg(jsonb_build_object(
                        'relation', relation, 'exists', relation_oid IS NOT NULL)
                      ORDER BY relation)
                 FROM index_resolved),
             'applied_migrations_in_apply_order', (
               SELECT COALESCE(jsonb_agg(app || '.' || name ORDER BY id), '[]'::jsonb)
                 FROM django_migrations),
             'foreign_key_count', (SELECT count(*) FROM fks),
             'foreign_keys', (
               SELECT COALESCE(jsonb_agg(jsonb_build_object(
                        'constraint_name', constraint_name,
                        'referencing', jsonb_build_object(
                          'schema', referencing_schema,
                          'table', referencing_table,
                          'columns', referencing_columns),
                        'referenced', jsonb_build_object(
                          'schema', referenced_schema,
                          'table', referenced_table,
                          'columns', referenced_columns),
                        'column_count', column_count,
                        'definition', definition,
                        'condeferrable', condeferrable,
                        'condeferred', condeferred,
                        'convalidated', convalidated,
                        'conenforced', conenforced,
                        'confmatchtype', confmatchtype,
                        'confupdtype', confupdtype,
                        'confdeltype', confdeltype
                      ) ORDER BY referencing_schema, referencing_table, constraint_name),
                      '[]'::jsonb)
                 FROM fks),
             'required_relationships', (
               SELECT jsonb_agg(jsonb_build_object(
                        'relationship', format('%s.%s -> %s.%s',
                          q.referencing_table, q.referencing_column,
                          q.referenced_table, q.referenced_column),
                        'matching_constraints', (
                          SELECT COALESCE(jsonb_agg(f.constraint_name), '[]'::jsonb)
                            FROM fks f
                           WHERE f.referencing_schema = 'public'
                             AND f.referenced_schema = 'public'
                             AND f.referencing_table = q.referencing_table
                             AND f.referenced_table = q.referenced_table
                             AND f.referencing_columns = jsonb_build_array(q.referencing_column)
                             AND f.referenced_columns = jsonb_build_array(q.referenced_column))
                      ) ORDER BY q.referencing_table)
                 FROM required q),
             'unique_indexes', (
               SELECT COALESCE(jsonb_agg(to_jsonb(u) ORDER BY u.table_name, u.index_name), '[]'::jsonb)
                 FROM uniques u)
           ))
  " > "$output"

  cat "$output"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    { echo "## WP-02-A E0 current-schema catalog"; echo '```json'; cat "$output"; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
  fi

  # Integrity of the report itself and presence of the relationships that must be
  # verifiable. The number of foreign keys or indexes is not asserted.
  local problems
  problems="$(jq -r --slurpfile manifest "$manifest" '
    def unique_index($table; $keys):
      .unique_indexes[]
      | select(.table_name == $table and .key_columns == $keys
               and .indisunique and .indisvalid);
    (if (.fk_target_relations | length) != 4
       then "expected 4 foreign key target relations" else empty end),
    (if (.index_target_relations | length) != 5
       then "expected 5 index target relations" else empty end),
    ((.fk_target_relations + .index_target_relations)[]
      | select(.exists != true) | "target relation is missing: \(.relation)"),
    (if .postgis_extension_version == null
       then "postgis extension version was not recorded" else empty end),
    (if (.applied_migrations_in_apply_order | sort) != ($manifest[0].migrations | sort)
       then "django_migrations differs from the pinned manifest" else empty end),
    (if .foreign_key_count != (.foreign_keys | length)
       then "catalog has \(.foreign_key_count) foreign keys but the report lists \(.foreign_keys | length)"
       else empty end),
    (.foreign_keys[]
      | select((.referencing.columns | length) != .column_count
               or (.referenced.columns | length) != .column_count)
      | "\(.constraint_name): column lists do not match the key length"),
    (.required_relationships[]
      | select((.matching_constraints | length) == 0)
      | "required relationship not found: \(.relationship)"),
    (if [unique_index("stores_vendor"; ["user_id"]) | select(.predicate == null)] | length == 0
       then "no valid non-partial unique index on stores_vendor(user_id)" else empty end),
    (if [unique_index("stores_storemembership"; ["store_id", "user_id"])
          | select(.index_name == "unique_store_membership")] | length == 0
       then "unique_store_membership on (store_id, user_id) not found" else empty end),
    (if [unique_index("stores_storemembership"; ["store_id"])
          | select(.index_name == "unique_store_owner" and .predicate != null)] | length == 0
       then "partial unique index unique_store_owner on (store_id) not found" else empty end)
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
