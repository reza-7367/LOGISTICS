# systemd Worker Operations Runbook (Draft)

> This is an operational procedure draft for the Linux deployment target. It does not authorize production activation.

## 1. Before installation

1. Verify the target distribution uses systemd: `ps -p 1 -o comm=` and `systemctl --version`.
2. Confirm the project root and its virtual environment; the service must use absolute paths.
3. Create a dedicated non-root service user/group and grant only required access.
4. Create the protected environment file outside the repository. Set ownership to root and permissions to `0600`; grant the service only the minimum read access needed.
5. Populate and approve all four required worker policy values. Confirm the database connection and Django settings are available to that account.
6. Review the example service template and hardening directives against the actual filesystem write requirements.
7. Review the timer example; define timer cadence, boot delay, timezone/clock assumptions, missed-run policy (Persistent=), timer accuracy, alert destination and operational ownership. Do not enable a timer until these are approved.

## 2. Unit validation before activation

After replacing all template placeholders and placing units in the deployment-managed systemd unit directory:

- Replace every marker in both service and timer example copies; confirm the timer's Unit= points to the exact service unit name.
- `systemd-analyze verify <service-unit-file> <timer-unit-file>`
- `systemctl daemon-reload`
- inspect the resolved unit with `systemctl cat <service-unit>`
- verify service account, working directory, Python executable, environment-file permissions and database access.

Do not run the service against production data as a validation shortcut. Use a non-production environment first.

## 3. Controlled non-production test

1. Start the service once in a non-production environment.
2. Inspect exit status and output.
   Confirm the output includes `dispatch_attempts`, `dispatch_total_ms` and `dispatch_max_ms`; retain samples with workload context, and do not treat a single CI or test fixture measurement as a production bound.
3. Confirm one bounded batch is processed and the process exits.
4. Force a controlled failure and confirm non-zero exit is visible in the journal.
5. Verify expired lease reclamation and retry/quarantine behavior at the application/database level.
6. Test timer overlap, missed-run behavior and host reboot recovery before production approval.

## 4. Operations commands

- Service state: `systemctl status <service-unit>`
- Timer state: `systemctl status <timer-unit>`
- Last/next timer triggers: `systemctl list-timers --all`
- Worker logs: `journalctl -u <service-unit> --since "1 hour ago"`
- Follow logs: `journalctl -u <service-unit> -f`
- Inspect effective unit: `systemctl cat <service-unit>`

## 5. Stop / disable

For a controlled stop:

1. Stop the timer first so no new invocation is scheduled.
2. Confirm the oneshot service is not currently active.
3. Stop the service only if it is active and the operational owner approves interruption.
4. Disable the timer if recurring execution must remain off.
5. Preserve logs and inspect Outbox leases before resuming.

Example commands (replace unit names):

- `sudo systemctl stop <timer-unit>`
- `sudo systemctl stop <service-unit>`
- `sudo systemctl disable <timer-unit>`

Never delete or manually edit Outbox rows to clear a stuck run. Use the approved application recovery path.

## 6. Alert conditions

At minimum, alert on:

- non-zero worker exit;
- repeated database retry scheduling;
- oldest pending Outbox event exceeding the agreed service threshold;
- repeated expired leases;
- any newly quarantined event;
- dispatch timing summaries showing sustained or unusually high per-event duration relative to the approved lease budget;
- timer not triggering within the agreed operational window.

Thresholds, destination, escalation and on-call owner remain to be decided.

## 7. Production activation gate

Production activation requires all of the following: approved host layout and service account; secret handling; explicit worker parameters and timer policy; successful non-production deployment test; overlap/missed-run/reboot validation; application-level metrics/alerts; backup/restore and reconciliation procedure; and explicit production enablement approval.


## 8. Process interruption and recovery semantics

The bounded worker now handles SIGTERM cooperatively when running on its normal CLI/systemd main thread. The temporary handler only sets a stop-request flag; it does not interrupt or roll back active database work, and the previous signal handler is restored on command exit.

- SIGTERM before a new claim: no further event is claimed.
- SIGTERM after claim but before dispatch: the worker leaves the committed finite lease untouched and exits; expiry/reclaim recovers the event.
- SIGTERM during the synchronous adapter call: the current call is allowed to finish its Inbox receipt, Consumer processing and Outbox acknowledgement transaction; the worker then exits without claiming another event.
- Forced termination after TimeoutStopSec (typically SIGKILL): an in-progress PostgreSQL transaction rolls back when its connection closes; the already-committed Outbox claim remains leased until expiry/reclaim.
- Termination after dispatch commit: the event is PUBLISHED and is not replayed as due work.

The handler is installed only on the Python main thread. The normal systemd command runs there; embedded invocation from another thread does not install a process signal handler. There is no lease heartbeat.

The focused test suite includes real SIGTERM delivery at both shutdown boundaries and a PostgreSQL child-process SIGKILL regression that verifies transaction rollback and lease reclamation. The latest expanded CI run must pass before treating these code paths as verified.

For a controlled stop, stop the timer first, then stop the active oneshot if needed. Allow the current dispatch to finish. Set TimeoutStopSec only after collecting representative dispatch-duration evidence and approving a safety margin; if the timeout forces termination, use finite-lease recovery. Never edit Outbox rows manually. If a lease expires while a dispatch is still running, the newer token wins and the older dispatch must fail acknowledgement and roll back.


## 9. Timer template policy boundary

The repository includes the non-installable timer example at معماری/platform/examples/pinmarket-orders-outbox-worker.timer.example. It deliberately leaves the calendar expression, boot delay, Persistent= value and AccuracySec= as replacement markers. These are operational policy inputs, not defaults.

Before activation, the deployment owner must decide whether missed calendar events should be caught up after downtime, how soon after boot the first invocation may occur, the intended schedule/timezone, and acceptable timer accuracy. Validate the fully rendered service and timer together with systemd-analyze verify on the target distribution. A timer tick is only a trigger; PostgreSQL Outbox remains the durable queue and lease authority.


## 10. Dispatch-duration evidence collection

Each invocation writes `dispatch_attempts`, `dispatch_total_ms` and `dispatch_max_ms` to stdout/journal. The maximum is the longest single synchronous adapter call in that invocation; the total is cumulative time across attempted calls. The timer is monotonic, and failed attempts are included because duration is recorded in a `finally` boundary. The metric does not include time waiting for the next event claim or the external timer's idle interval.

For lease/timeout calibration, collect samples from a representative non-production environment under both normal and peak-like database/application load. Preserve the sample context: date/time, invocation, attempts, total, maximum, outcome counts, concurrent worker count and relevant workload profile. Review distribution and tail values (including P95/P99 and maximum) across multiple runs; investigate outliers rather than blindly accepting them. Then run controlled overlap and forced-stop/reclaim tests. A small CI fixture, a mocked-clock regression or one observed maximum is not a production bound. Record the approved safety margin and selected lease/start/stop timeout separately as owner-approved deployment policy.


## 9. Timer template policy boundary

The repository includes the non-installable timer example at معماری/platform/examples/pinmarket-orders-outbox-worker.timer.example. It deliberately leaves the calendar expression, boot delay, Persistent= value and AccuracySec= as replacement markers. These are operational policy inputs, not defaults.

Before activation, the deployment owner must decide whether missed calendar events should be caught up after downtime, how soon after boot the first invocation may occur, the intended schedule/timezone, and acceptable timer accuracy. Validate the fully rendered service and timer together with systemd-analyze verify on the target distribution. A timer tick is only a trigger; PostgreSQL Outbox remains the durable queue and lease authority.


## 11. Calibrate lease and systemd execution budgets

Keep three different clocks separate:

1. **Lease duration** protects one claimed event. It must exceed the approved maximum operating duration of one synchronous dispatch plus a documented safety margin.
2. **TimeoutStopSec** protects cooperative shutdown of the current in-flight event after SIGTERM. It must allow the event transaction to finish plus connection/transaction cleanup margin.
3. **TimeoutStartSec** bounds the complete Type=oneshot invocation. Because the command may process a sequential batch, its budget must cover up to the configured batch size multiplied by the approved per-event bound, plus claim/loop and process overhead. A single-event bound is not sufficient for the whole invocation.

Before selecting values:

- collect multiple representative runs under normal and peak-like non-production load;
- retain batch size, concurrent worker count, attempts, total duration, maximum single-event duration and outcomes for each invocation;
- review the per-event distribution and tail, investigate outliers, and explicitly approve the operating bound and margins;
- calculate and record the lease, stop and whole-invocation start budgets separately;
- render the service example's TimeoutStartSec= and TimeoutStopSec= markers and the worker's explicit lease/batch arguments;
- run systemd-analyze verify on both rendered units on the target distribution, then test normal completion, SIGTERM during dispatch, forced termination, lease reclaim, timer overlap and reboot/missed-run behavior in non-production.

Do not infer a production bound from the deterministic CI clock test or from one maximum sample. If a batch cannot reliably fit within the approved start budget, reduce the configured batch size or redesign the execution boundary; do not silently extend timeouts without reviewing lease and shutdown behavior. No numeric values or production activation are approved by this runbook update.
