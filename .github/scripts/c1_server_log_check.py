"""LOG-867: classify the C1 run from the test evidence and the PostgreSQL server log.

A deadlock is classified as proven only when ALL hold:
  * the test saw SQLSTATE 40P01 in exactly one of R/T, both wait edges sampled;
  * the server log has a "deadlock detected" DETAIL whose processes are exactly the
    two recorded backends, each blocked by the other, with a statement for each.
Anything else keeps the test's own classification, or INCONCLUSIVE.
Usage: c1_server_log_check.py EVIDENCE_JSON SERVER_LOG OUTPUT_JSON
"""
import json
import re
import sys

PROVEN = "RUNTIME_DEADLOCK_PROVEN"
LINE = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+ \S+ \[(\d+)\] (\w+):\s*(.*)$")


def parse_blocks(lines):
    """Yield (pid, severity, text) for each log record, with continuation lines joined."""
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
    evidence = json.load(open(evidence_path))
    log_lines = open(log_path, errors="replace").read().splitlines()
    records = parse_blocks(log_lines)
    r_pid, t_pid = evidence.get("r_pid"), evidence.get("t_pid")
    test_class = evidence.get("test_classification", {})
    result = {
        "test_outcome": test_class.get("outcome"),
        "test_reason": test_class.get("reason"),
        "sqlstates": test_class.get("sqlstates"),
        "r_pid": r_pid, "t_pid": t_pid,
        "deadlock_records": [], "lock_wait_records": [],
    }

    for pid, severity, text in records:
        if severity == "ERROR" and text.startswith("deadlock detected"):
            result["deadlock_records"].append({"reporting_pid": pid, "text": text})
        if severity == "LOG" and ("still waiting for" in text or "acquired" in text) \
                and pid in (r_pid, t_pid):
            result["lock_wait_records"].append({"pid": pid, "text": text})
    # The DETAIL line is a separate log record following the ERROR record.
    details = []
    for index, (pid, severity, text) in enumerate(records):
        if severity == "DETAIL" and text.startswith("Process ") and "blocked by" in text:
            details.append({"pid": pid, "text": text})
    result["deadlock_details"] = details

    cycle_ok = False
    for detail in details:
        waits = {}
        for match in re.finditer(
                r"Process (\d+) waits for [^;\n]*?; blocked by process(?:es)? ([\d, ]+?)\.", detail["text"]):
            waits[int(match.group(1))] = {int(p) for p in re.findall(r"\d+", match.group(2))}
        statements = {int(m.group(1)): m.group(2).strip()
                      for m in re.finditer(r"^Process (\d+): (.+)$", detail["text"], re.M)}
        detail["parsed_waits"] = {str(k): sorted(v) for k, v in waits.items()}
        detail["parsed_statements"] = {str(k): v[:300] for k, v in statements.items()}
        if (r_pid and t_pid and set(waits) == {r_pid, t_pid}
                and waits.get(r_pid) == {t_pid} and waits.get(t_pid) == {r_pid}
                and set(statements) >= {r_pid, t_pid}):
            cycle_ok = True
            detail["matches_recorded_backends"] = True
    result["server_log_two_process_cycle"] = cycle_ok

    outcome = test_class.get("outcome") or "INCONCLUSIVE"
    if outcome == "DEADLOCK_SQLSTATE_OBSERVED_PENDING_SERVER_LOG":
        outcome = PROVEN if cycle_ok else "INCONCLUSIVE"
        result["final_reason"] = (
            "40P01 plus server-log DETAIL naming both recorded backends" if cycle_ok
            else "40P01 seen but the server log has no matching two-backend DETAIL")
    elif cycle_ok:
        outcome = "INCONCLUSIVE"
        result["final_reason"] = "server log shows a two-backend cycle that the test did not classify"
    else:
        result["final_reason"] = test_class.get("reason")
    result["final_classification"] = outcome
    result["scope"] = "this exact schedule only; says nothing about other schedules"
    json.dump(result, open(out_path, "w"), indent=2, ensure_ascii=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
