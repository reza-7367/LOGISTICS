#!/usr/bin/env bash
# LOG-874 / O1-A5 orchestration. Manual workflow only.
# Usage: wp02_o1_a5_run.sh preflight|provision|schedule a|schedule b|finalize
# Database lifecycle uses psql against the maintenance database, strictly sequentially
# (never while H and R are observing), so the observation has exactly two sessions.
set -euo pipefail

readonly OUT="${A5_OUTPUT_DIR:?}"
readonly TEMPLATE="test_pinmarket_wp02_o1_a5_template"
readonly PINNED_MANIFEST_SHA256="37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943"

admin() {
  psql -X -v ON_ERROR_STOP=1 -At -d postgres -c "$1"
}

assert_server() {
  [[ "${PGHOST:-}" == "127.0.0.1" ]] || { echo "::error::PGHOST is not the job-local service"; exit 1; }
  local major version
  major="$(admin "SELECT current_setting('server_version_num')::int / 10000")"
  version="$(admin "SHOW server_version")"
  echo "server_version=$version"
  [[ "$major" == "18" && "$version" == 18.6* ]] || { echo "::error::Unexpected PostgreSQL version: $version"; exit 1; }
}

preflight() {
  assert_server
  local existing available
  existing="$(admin "SELECT count(*) FROM pg_database WHERE datname ~ '^test_pinmarket_wp02_o1_a5'")"
  [[ "$existing" == "0" ]] || { echo "::error::A5 databases already exist"; exit 1; }
  available="$(admin "SELECT default_version FROM pg_available_extensions WHERE name = 'postgis'")"
  echo "postgis_available=$available"
  [[ "$available" == "3.6.4" ]] || { echo "::error::PostGIS is not 3.6.4: $available"; exit 1; }
  mkdir -p "$OUT"
  {
    echo "postgres_version=$(admin "SELECT version()")"
    echo "server_version_num=$(admin "SHOW server_version_num")"
    echo "postgis_available_version=$available"
    echo "deadlock_timeout_default=$(admin "SHOW deadlock_timeout")"
  } >> "$OUT/run-context.txt"
}

provision() {
  assert_server
  # Server-log corroboration only; deadlock_timeout stays at its default.
  admin "ALTER SYSTEM SET log_lock_waits = on" > /dev/null
  admin "SELECT pg_reload_conf()" > /dev/null
  sleep 2
  [[ "$(admin "SHOW log_lock_waits")" == "on" ]] || { echo "::error::log_lock_waits is not on"; exit 1; }
  admin "CREATE DATABASE $TEMPLATE" > /dev/null
  DB_NAME="$TEMPLATE" python .github/scripts/wp02_o1_a5_migrate.py 2>&1 | tee "$OUT/migrate.log"
  local sha residual
  sha="$(sha256sum "$OUT/pinned-manifest.json" | cut -d' ' -f1)"
  [[ "$sha" == "$PINNED_MANIFEST_SHA256" ]] || { echo "::error::Manifest copy hash mismatch"; exit 1; }
  residual="$(admin "SELECT count(*) FROM pg_stat_activity WHERE datname = '$TEMPLATE'")"
  [[ "$residual" == "0" ]] || { echo "::error::Template still has connections"; exit 1; }
  echo "manifest_sha256=$sha" >> "$OUT/run-context.txt"
  echo "log_lock_waits=on" >> "$OUT/run-context.txt"
}

schedule() {
  local s="${1:?schedule a|b}" upper
  [[ "$s" == "a" || "$s" == "b" ]] || { echo "::error::schedule must be a or b"; exit 2; }
  upper="$(echo "$s" | tr a-z A-Z)"
  local db="test_pinmarket_wp02_o1_a5_sched_$s"
  local prefix="$OUT/sched-$s"
  assert_server
  admin "CREATE DATABASE $db TEMPLATE $TEMPLATE" > /dev/null
  local rc=0
  # One bounded process per schedule. INT lets the harness run its cleanup first.
  # The in-harness teardown can take up to two sequential thread joins of
  # R_RELEASE_WAIT_S each (release wait, then wait after terminating R from H), plus
  # a few short statements. --kill-after must exceed that budget or SIGKILL could
  # cut cleanup short. Budget is read from the harness so the two cannot drift.
  local release_wait teardown_budget kill_after
  release_wait="$(sed -n 's/^R_RELEASE_WAIT_S = \([0-9][0-9]*\)\(\.[0-9]*\)\{0,1\}$/\1/p' .github/scripts/wp02_o1_a5_harness.py)"
  [[ "$release_wait" =~ ^[0-9]+$ ]] || { echo "::error::cannot read R_RELEASE_WAIT_S from harness"; exit 1; }
  teardown_budget=$((2 * release_wait))
  kill_after=$((teardown_budget + 10))
  (( kill_after >= 30 )) || kill_after=30
  echo "harness_timeouts: run=90s teardown_budget=${teardown_budget}s kill_after=${kill_after}s"
  DB_NAME="$db" timeout --signal=INT --kill-after="$kill_after" 90 \
    python .github/scripts/wp02_o1_a5_harness.py --schedule "$upper" > "$prefix-harness.log" 2>&1 || rc=$?
  cat "$prefix-harness.log"
  echo "harness_exit_code=$rc"
  # 137 = SIGKILL after --kill-after: cleanup may be incomplete, so the schedule is
  # INCONCLUSIVE no matter what the harness wrote earlier. Force-dropping the
  # database below never substitutes for the proof of R's rollback.
  local sigkilled=false
  [[ "$rc" == "137" ]] && sigkilled=true
  local residual dropped exists
  residual="$(admin "SELECT count(*) FROM pg_stat_activity WHERE datname = '$db'")"
  dropped=false
  if admin "DROP DATABASE IF EXISTS $db WITH (FORCE)" > /dev/null; then dropped=true; fi
  exists="$(admin "SELECT count(*) FROM pg_database WHERE datname = '$db'")"
  [[ "$exists" == "0" ]] || dropped=false
  for name in result cleanup orm-sql; do
    [[ -f "$prefix-$name.json" ]] || echo '{}' > "$prefix-$name.json"
  done
  [[ -s "$prefix-result.json" && "$(jq 'has("classification")' "$prefix-result.json")" == "true" ]] \
    || echo '{"classification":"MISSING","checks":[{"name":"harness produced a result","passed":false}],"probe":{}}' > "$prefix-result.json"
  if [[ "$sigkilled" == "true" ]]; then
    jq '. + {pre_kill_classification: (.classification // "MISSING"), classification: "INCONCLUSIVE",
             inconclusive_reason: "harness killed by SIGKILL after the cleanup budget; rollback unproven"}' \
      "$prefix-result.json" > "$prefix-result.tmp" && mv "$prefix-result.tmp" "$prefix-result.json"
  fi
  jq --argjson rc "$rc" --arg residual "$residual" --argjson dropped "$dropped" --arg db "$db" \
    '. + {harness_exit_code: $rc, residual_backends_before_drop: ($residual | tonumber),
          database_dropped: $dropped, database: $db, harness_sigkilled: ($rc == 137)}' "$prefix-cleanup.json" > "$prefix-cleanup.tmp"
  mv "$prefix-cleanup.tmp" "$prefix-cleanup.json"
  echo "schedule $upper finished: exit=$rc residual_backends=$residual dropped=$dropped"
}

finalize() {
  mkdir -p "$OUT"
  admin "DROP DATABASE IF EXISTS $TEMPLATE WITH (FORCE)" > /dev/null || true
  echo "template_dropped=$([[ "$(admin "SELECT count(*) FROM pg_database WHERE datname = '$TEMPLATE'")" == "0" ]] && echo true || echo false)" >> "$OUT/run-context.txt"
  for s in a b; do
    for name in result cleanup orm-sql; do
      [[ -f "$OUT/sched-$s-$name.json" ]] || echo '{}' > "$OUT/sched-$s-$name.json"
    done
  done
  local log_ok=false deadlock_marker=true
  if [[ -s "$OUT/postgres-service.log" ]]; then
    log_ok=true
    grep -q "deadlock detected" "$OUT/postgres-service.log" || deadlock_marker=false
  fi
  local explain_ok=true
  for s in a b; do
    grep -q "plan evidence only" "$OUT/sched-$s-explain.txt" 2>/dev/null || explain_ok=false
  done
  local template_dropped=false
  grep -qx 'template_dropped=true' "$OUT/run-context.txt" && template_dropped=true
  local manifest_sha=missing
  if [[ -f "$OUT/pinned-manifest.json" ]]; then
    manifest_sha="$(sha256sum "$OUT/pinned-manifest.json" | cut -d' ' -f1)"
  else
    echo '{}' > "$OUT/pinned-manifest.json"  # provisioning did not complete; the check below fails
  fi
  jq -n \
    --slurpfile ra "$OUT/sched-a-result.json" --slurpfile rb "$OUT/sched-b-result.json" \
    --slurpfile ca "$OUT/sched-a-cleanup.json" --slurpfile cb "$OUT/sched-b-cleanup.json" \
    --slurpfile oa "$OUT/sched-a-orm-sql.json" --slurpfile ob "$OUT/sched-b-orm-sql.json" \
    --slurpfile manifest "$OUT/pinned-manifest.json" \
    --arg context "$(cat "$OUT/run-context.txt")" \
    --arg manifest_sha "$manifest_sha" --arg pinned "$PINNED_MANIFEST_SHA256" \
    --argjson log_ok "$log_ok" --argjson deadlock_marker "$deadlock_marker" \
    --argjson explain_ok "$explain_ok" --argjson template_dropped "$template_dropped" '
    def per($n; $r; $c; $o): [
      {name: "\($n): conclusive classification (OBSERVED or NOT_OBSERVED)",
       passed: ($r.classification | IN("OBSERVED", "NOT_OBSERVED"))},
      {name: "\($n): every validity check passed (blocker exactly [H], wait attributable, no third backend, fixture, identity)",
       passed: (($r.checks | length) > 0 and all($r.checks[]; .passed))},
      {name: "\($n): SQL hash equals the E1 hash (pre-capture and as executed by R)",
       passed: ($o.precapture_sha256_matches == true and $o.executed_sha256_matches == true)},
      {name: "\($n): NOWAIT probe clean (acquired or 55P03) with savepoint recovery",
       passed: ((($r.probe.outcome == "acquired") or ($r.probe.outcome == "lock_not_available" and $r.probe.sqlstate == "55P03"))
                and $r.probe.savepoint_recovered == true)},
      {name: "\($n): harness exit 0, no residual backend, database dropped",
       passed: ($c.harness_exit_code == 0 and $c.residual_backends_before_drop == 0
                and $c.database_dropped == true)},
      {name: "\($n): H rollback evidenced (idle after rollback); R rollback evidenced (atomic exited, connection idle, server reports aborted) and R never attempted a commit",
       passed: ($c.h_rolled_back == true and $c.h_rollback_evidence.pq_transaction_status == "IDLE"
                and $c.r_rolled_back == true and $c.r_commit_attempted == false
                and $c.r_rollback_evidence.server_xact_status == "aborted"
                and $c.r_rollback_evidence.connection_state_after_atomic.pq_transaction_status == "IDLE"
                and $c.r_rollback_evidence.connection_state_after_atomic.in_atomic_block == false)},
      {name: "\($n): H and R sessions both ran at read committed (R read from its own session)",
       passed: ($r.r_session.isolation == "read committed" and $r.h_session.isolation == "read committed")},
      {name: "\($n): no SQLSTATE 40P01 recorded",
       passed: (([$r.probe.sqlstate, $r.r_outcome_after_release.error] | tostring | test("40P01")) | not)}
    ];
    [
      {name: "run context has commit, run id, attempt, image and PostgreSQL/PostGIS versions",
       passed: ($context | (test("commit=[0-9a-f]{40}") and test("run_id=[0-9]+") and test("run_attempt=[0-9]+")
                and test("image=postgis/postgis:18-3.6") and test("postgres_version=PostgreSQL 18.6")
                and test("postgis_available_version=3.6.4")))},
      {name: "pinned 47-migration manifest recorded with the pinned SHA-256",
       passed: ($manifest[0].migration_count == 47 and $manifest_sha == $pinned)},
      {name: "PostgreSQL service log captured with no deadlock marker",
       passed: ($log_ok and ($deadlock_marker | not))},
      {name: "EXPLAIN evidence present and labelled plan evidence only for both schedules",
       passed: $explain_ok},
      {name: "template database dropped (run context records template_dropped=true explicitly)",
       passed: ($template_dropped == true)}
    ] + per("Schedule A"; $ra[0]; $ca[0]; $oa[0]) + per("Schedule B"; $rb[0]; $cb[0]; $ob[0])
    | {
      work_package: "LOG-874 / O1-A5",
      scope: "Joined-row-lock footprint of the first review_store_edit_request SELECT; two reciprocal one-way-wait observations with NOWAIT probes.",
      classifications: {schedule_a: $ra[0].classification, schedule_b: $rb[0].classification},
      note: "Expected outcomes in the proposal are predictions, not acceptance assumptions. Results apply only to this commit, query, fixture, database and plan. This is not a deadlock reproduction and does not prove a universal lock order.",
      checks: .,
      overall_passed: all(.[]; .passed)
    }' > "$OUT/a5-summary.json"
  cat "$OUT/a5-summary.json"
  (cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  cat "$OUT/SHA256SUMS"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    { echo "## LOG-874 O1/A5 summary"; echo '```json'; cat "$OUT/a5-summary.json"; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
  fi
  jq -e '.overall_passed == true' "$OUT/a5-summary.json" > /dev/null \
    || { echo "::error::A5 acceptance failed or a schedule was INCONCLUSIVE; see a5-summary.json"; exit 1; }
}

case "${1:-}" in
  preflight) preflight ;;
  provision) provision ;;
  schedule) schedule "${2:-}" ;;
  finalize) finalize ;;
  *) echo "usage: $0 preflight|provision|schedule a|b|finalize" >&2; exit 2 ;;
esac
