# Linux systemd Scheduler Deployment Contract

> **Status: TARGET SELECTED / DEPLOYMENT TEMPLATE NOT YET ACTIVATED**
>
> This document records the selected deployment direction for the current bounded Orders→Logistics Outbox worker. It is an implementation/deployment contract, not evidence of a deployed server, installed unit, active timer, or production dispatch.

## 1. Decision

The target deployment environment is a Linux server. The initial scheduler/supervisor direction is **systemd**, subject to confirming that the selected Linux distribution uses systemd as its service manager.

Use a systemd **oneshot service** to invoke the existing one-batch Django management command, and a separate **systemd timer** to request periodic execution. Do not turn the Django command into a daemon or add an in-process polling loop.

## 2. Execution boundary

The service will invoke:

`python manage.py dispatch_orders_outbox --batch-size=<configured> --lease-seconds=<configured> --max-attempts=<configured> --retry-delay-seconds=<configured>`

The executable must be the project's Python virtual-environment interpreter using an absolute path. The service must set an explicit working directory and run under a dedicated, non-root operating-system account with only the filesystem and database access required by the application.

The command processes one bounded batch and exits. systemd owns invocation and process supervision; PostgreSQL Outbox owns durable work state and claim/lease coordination.

## 3. Unit responsibilities

### 3.1 Service unit

The service unit is expected to use `Type=oneshot` and:

- set an explicit `User`, `Group`, `WorkingDirectory` and absolute `ExecStart`;
- load deployment secrets/configuration from a protected, deployment-managed environment file or equivalent secret mechanism (never commit secrets to Git);
- pass all four mandatory worker policy arguments explicitly;
- use a restrictive filesystem/process security profile where compatible with the app;
- avoid root execution, shell interpolation, unbounded restart loops and overlapping parallel invocations;
- retain stdout/stderr in the system journal for operational diagnosis.

The exact service account, project path, venv path, environment-file path and numeric worker parameters are deployment-specific and remain unset until the target host is provisioned.

### 3.2 Timer unit

The timer unit will trigger the oneshot service. It must eventually define:

- polling cadence;
- initial delay after boot;
- canonical timezone / clock assumptions;
- missed-run behavior (`Persistent=` policy);
- optional randomized delay if fleet-level synchronization becomes relevant.

These values are intentionally not guessed in this contract. A timer is not a durable queue: PostgreSQL remains the source of truth, and a later timer tick can reclaim work after a finite lease expires.

## 4. Overlap, retries and recovery

- A single systemd service unit must be used for this worker so systemd does not start a second instance while the same oneshot unit is still active.
- Database-level atomic Outbox claims and lease tokens remain the correctness boundary; systemd serialization is not a substitute for database concurrency safety.
- A failed command must remain visible through its non-zero exit status and journal output.
- Unexpected worker failure leaves a finite lease for safe expiry/reclaim; database failures use the worker's configured retry scheduling; contract validation failures are quarantined.
- Do not configure automatic immediate restart loops. Retry timing is owned by the Outbox lifecycle and timer cadence, not by a tight systemd restart policy.
- Timer duplicate/missed invocation and host reboot behavior must be tested before production activation.

## 5. Observability and operations

The deployment runbook must document:

- `systemctl status` for service/timer state;
- `systemctl list-timers` for next/last trigger visibility;
- `journalctl -u <service-unit>` for worker output;
- safe start/stop/disable procedures;
- alerting for non-zero service exits, repeated retries, old pending events, expired leases and quarantined events;
- database backup/restore and post-restore reconciliation procedures.

The timer's last/next trigger data is not a substitute for application-level pending-age, delivery and quarantine metrics.

The one-shot worker now emits a bounded per-invocation dispatch timing summary: attempted dispatch count, cumulative dispatch milliseconds and maximum single-event dispatch milliseconds. Timing uses a monotonic clock and covers the synchronous adapter transaction, including Inbox receipt, domain Consumer processing and Outbox acknowledgement. It emits no event payload, customer data or event identifier. The maximum is an observed sample, not a guaranteed upper bound or a lease recommendation. Collect representative non-production and production-like samples before selecting lease and systemd timeout values.

## 6. Explicit non-activation boundary

This repository change does **not**:

- create or install a host unit under `/etc/systemd/system`;
- enable/start a service or timer;
- provision a Linux host, user, Python environment, secrets or database;
- select final cadence, timezone, retry values, batch size or lease duration;
- authorize production dispatch.

Non-installable service and timer examples may be maintained with explicit replacement markers, but must not be installed unchanged. Production activation requires the platform's worker, scheduler, security, observability and recovery acceptance gates.

## 7. Remaining deployment inputs

| Input | Status |
|---|---|
| Linux server target | Confirmed by product owner |
| systemd as host service manager | Selected direction; verify on target distribution |
| Project checkout path | Open |
| Python virtual-environment path | Open |
| Dedicated service account/group | Open |
| Environment/secret injection path | Open |
| Worker batch size | Open |
| Lease duration | Open |
| Maximum attempts | Open |
| Retry delay | Open |
| Timer cadence / boot delay | Open |
| Timezone and missed-run policy | Open |
| Alert destination / on-call ownership | Open |

## 8. Safe deployment artifacts (draft)

A non-installable service example is maintained at `معماری/platform/examples/pinmarket-orders-outbox-worker.service.example`. It deliberately contains replacement markers for host-specific paths and account names. It is not a deployable unit until all markers are replaced and the file passes `systemd-analyze verify`.

A companion non-installable timer example is maintained at `معماری/platform/examples/pinmarket-orders-outbox-worker.timer.example`. It leaves the calendar expression, boot delay, `Persistent=` missed-run behavior and timer accuracy as explicit policy markers. These values must be selected for the target host and workload; the template is not valid for installation until every marker is replaced and both units pass `systemd-analyze verify`.

The companion environment example is `معماری/platform/examples/logistics-outbox-worker.env.example`. It contains no secrets and no selected operational values. The real environment file must live outside Git, be protected by filesystem permissions, and contain all four mandatory worker arguments plus only the Django settings required by the deployment.

The draft operator procedure is `معماری/platform/SYSTEMD_WORKER_OPERATIONS_RUNBOOK.md`. It covers preflight, validation, non-production testing, monitoring, stop/disable and production activation gates.

**Template boundary:** adding the timer example does not select cadence, boot delay, missed-run behavior, timezone, timer accuracy, lease duration, maximum dispatch duration or systemd stop timeout. No systemd parser was run in this repository environment because no target host/unit configuration is available.

**Validation status:** documentation/template-only changes. No systemd parser was run against a real host; no timer cadence or worker policy values were selected; no host unit was installed or activated.


## 9. Process interruption and lease recovery boundary

The worker remains a bounded synchronous command, not a daemon, and does not use a lease heartbeat. When run from its normal CLI/systemd main thread, it temporarily installs a cooperative SIGTERM handler. The handler only sets a stop-request flag; it does not raise an exception or interrupt database work. The previous handler is restored when the command exits.

- SIGTERM before the next claim: the worker stops without claiming another event.
- SIGTERM after a claim commits but before dispatch starts: the worker does not dispatch or mutate the claimed event; its finite lease remains for expiry/reclaim.
- SIGTERM during synchronous dispatch: the current adapter call is allowed to finish, including its Inbox/Consumer/Outbox acknowledgement transaction. The worker then stops before claiming another event.
- Forced process termination (for example SIGKILL after systemd's stop timeout): if dispatch is in progress, PostgreSQL rolls back the uncommitted Inbox receipt, domain writes and Outbox acknowledgement when the connection closes; the committed Outbox claim remains leased until expiry/reclaim.
- Termination after dispatch commits: the Outbox is already PUBLISHED and will not be claimed as pending work again.
- Each event is claimed immediately before dispatch, so later events in the same batch do not consume lease time while waiting.

The cooperative handler is installed only when the command runs on Python's main thread, as it does under the intended CLI/systemd execution. Embedded invocation from a non-main thread does not install a process signal handler. No heartbeat or production timeout value is selected.

The configured lease must exceed the approved maximum expected duration of one event's synchronous dispatch, with an evidence-based safety margin. Because there is no heartbeat, a lease shorter than a legitimate dispatch can permit a second worker to reclaim the event; stale lease-token acknowledgement must then fail and the losing dispatch transaction must roll back. Do not select a numeric lease without workload evidence.

Stop the timer first to prevent new invocations. A SIGTERM to the active oneshot allows its current dispatch to finish and then exits; if systemd's stop timeout expires first, forced termination relies on the finite-lease recovery path. Review TimeoutStopSec against measured dispatch duration and the approved safety margin. Database claim/token checks remain mandatory even when systemd serializes a single unit.

## 10. Dispatch-duration observability and evidence boundary

The one-shot worker emits a bounded per-invocation timing summary with the fields `dispatch_attempts`, `dispatch_total_ms` and `dispatch_max_ms`. Timing uses a monotonic clock and covers the synchronous adapter transaction, including Inbox receipt, domain Consumer processing and Outbox acknowledgement. It emits no event payload, customer data or event identifier.

The maximum is an observed sample, not a guaranteed upper bound or a lease recommendation. Collect representative non-production and production-like samples under normal and peak-like workload, retain workload/concurrency context, and review distribution and tail values before choosing a lease and systemd start/stop timeout. A deterministic CI clock test validates aggregation only; it is not a workload measurement. No production measurements or host validation are available yet.


## 11. Separate event, invocation and shutdown time budgets

Do not treat the Outbox lease, systemd start timeout and systemd stop timeout as interchangeable:

- **Per-event dispatch bound (D):** the approved upper operating budget for one synchronous adapter transaction, including Inbox receipt, domain Consumer work and Outbox acknowledgement. It must be established from representative non-production/production-like workload evidence and an explicit safety margin. The current monotonic metric records observations; it does not enforce a hard deadline.
- **Outbox lease (L):** must be longer than D plus the approved lease safety margin. The lease begins at claim time immediately before dispatch. With no heartbeat, L must prevent a legitimate in-flight dispatch from being reclaimed as though it were abandoned. Token expiry remains a hard ownership boundary regardless of systemd serialization.
- **systemd TimeoutStopSec (S):** must allow at least D plus transaction/connection cleanup margin after cooperative SIGTERM. If it expires, systemd may force termination; PostgreSQL rollback and finite-lease recovery are the safety path, not a successful graceful drain.
- **systemd TimeoutStartSec (T):** is a separate whole-invocation budget because this is a Type=oneshot service and one invocation may process up to batch_size events sequentially. T must cover the approved batch envelope (up to batch_size × D, plus per-event claim/loop and process startup/exit overhead). Do not set T equal to a single-event duration.

The intended relationship is therefore: L > D + lease_margin; S >= D + cleanup_margin; and T >= batch_size × D + invocation_overhead. These are design inequalities, not numeric defaults. The margins and measured bounds must be recorded with workload context and approved by the deployment owner. If no defensible D exists, keep all three systemd/lease values as unresolved deployment inputs and do not activate the timer.

The service example now carries explicit replacement markers for both TimeoutStartSec= and TimeoutStopSec=. They must be rendered from the approved budgets and validated together with the timer on the target distribution using systemd-analyze verify. The current repository has no target host evidence; no values have been selected or validated.
