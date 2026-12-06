"""LOG-870: classify the focused positive C1 remediation regression.

The test must prove the approved target-User FOR NO KEY UPDATE SQL, both
transaction commits, absence of forbidden SQLSTATEs, and final business
invariants. Any PostgreSQL deadlock record or incomplete evidence fails closed.
Usage: c1_server_log_check.py EVIDENCE_JSON SERVER_LOG OUTPUT_JSON
"""
import json
import re
import sys

LINE = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+ \S+ \[(\d+)\] (\w+):\s*(.*)$")
FORBIDDEN_SQLSTATES = {"40P01", "55P03", "57014"}


def parse_blocks(lines):
    records, current = [], None
    for raw in lines:
        match = LINE.match(raw)
        if match:
            current = [int(match.group(1)), match.group(2), match.group(3)]
            records.append(current)
        elif current is not None:
            current[2] += "\n" + raw.strip()
    return records


def main(evidence_path, log_path, out_path):
    with open(evidence_path, encoding="utf-8") as source:
        evidence = json.load(source)
    with open(log_path, errors="replace", encoding="utf-8") as source:
        raw_log = source.read()
    records = parse_blocks(raw_log.splitlines())

    test_class = evidence.get("test_classification", {})
    acceptance = test_class.get("acceptance", {})
    sqlstates = test_class.get("sqlstates") or {}
    deadlocks = [
        {"pid": pid, "text": text}
        for pid, severity, text in records
        if severity == "ERROR" and text.startswith("deadlock detected")
    ]
    server_cycle_details = [
        {"pid": pid, "text": text}
        for pid, severity, text in records
        if severity == "DETAIL" and text.startswith("Process ") and "blocked by" in text
    ]
    no_key_sql = acceptance.get("target_user_for_no_key_update_sql") or []
    required_checks = {
        "test_passed": test_class.get("outcome") == "C1_REMEDIATION_PASSED",
        "for_no_key_update_sql_observed": bool(no_key_sql)
            and all("FOR NO KEY UPDATE" in statement.upper() for statement in no_key_sql),
        "both_transactions_committed": acceptance.get("both_transactions_committed") is True,
        "forbidden_sqlstates_absent": acceptance.get("forbidden_sqlstates_absent") is True
            and not any(state in FORBIDDEN_SQLSTATES for state in sqlstates.values()),
        "business_invariants_passed": acceptance.get("vendor_and_store_membership_invariants") is True,
        "no_threads_left_running": not evidence.get("threads_still_running"),
        "no_postgres_deadlock_record": not deadlocks and not server_cycle_details
            and "deadlock detected" not in raw_log.lower(),
    }
    passed = all(required_checks.values())
    if passed:
        classification = "C1_REMEDIATION_PASSED"
        reason = "positive test assertions passed; target lock SQL is FOR NO KEY UPDATE; no forbidden SQLSTATE or server deadlock record"
    elif test_class.get("outcome") == "C1_REMEDIATION_FAILED" or deadlocks or server_cycle_details:
        classification = "C1_REMEDIATION_FAILED"
        reason = "one or more positive acceptance checks failed"
    else:
        classification = "INCONCLUSIVE"
        reason = "required positive evidence is missing or incomplete"

    result = {
        "test_outcome": test_class.get("outcome"),
        "test_reason": test_class.get("reason"),
        "sqlstates": sqlstates,
        "acceptance_checks": required_checks,
        "deadlock_records": deadlocks,
        "server_deadlock_details": server_cycle_details,
        "raw_log_deadlock_marker_found": "deadlock detected" in raw_log.lower(),
        "final_classification": classification,
        "final_reason": reason,
        "scope": "the exact LOG-867 two-connection registration-versus-transfer schedule only",
    }
    with open(out_path, "w", encoding="utf-8") as target:
        json.dump(result, target, indent=2, ensure_ascii=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main(*sys.argv[1:4])
