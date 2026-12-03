"""One-shot worker for the V1 Orders→Logistics internal Outbox dispatch."""
from datetime import timedelta
import signal
import time
from threading import current_thread, main_thread

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError
from django.utils import timezone

from logistics.integrations.dispatch import dispatch_orders_outbox_event_to_logistics
from orders.outbox import (
    claim_due_outbox_events,
    quarantine_outbox_event,
    schedule_outbox_retry,
)


class Command(BaseCommand):
    help = (
        "Process one bounded batch of due Orders Outbox events into the Logistics Inbox. "
        "This command exits after one batch; scheduling is external."
    )

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, required=True)
        parser.add_argument("--lease-seconds", type=int, required=True)
        parser.add_argument("--max-attempts", type=int, required=True)
        parser.add_argument("--retry-delay-seconds", type=int, required=True)

    def handle(
        self,
        *args,
        batch_size,
        lease_seconds,
        max_attempts,
        retry_delay_seconds,
        **options,
    ):
        for field, value in (
            ("batch-size", batch_size),
            ("lease-seconds", lease_seconds),
            ("max-attempts", max_attempts),
            ("retry-delay-seconds", retry_delay_seconds),
        ):
            if isinstance(value, bool) or value < 1:
                raise CommandError(f"--{field} must be a positive integer.")

        lease_duration = timedelta(seconds=lease_seconds)
        delivered = 0
        retry_scheduled = 0
        quarantined = 0
        deferred = 0
        unexpected_failures = 0
        claimed_count = 0
        dispatch_attempts = 0
        dispatch_total_duration_ms = 0
        dispatch_max_duration_ms = 0

        # SIGTERM requests a bounded stop: finish an in-flight dispatch, but do
        # not start another one. If a claim has committed but dispatch has not
        # started, leave its finite lease for normal expiry/reclaim.
        stop_requested = False
        handles_sigterm = current_thread() is main_thread()
        previous_sigterm_handler = None
        if handles_sigterm:
            def request_stop(_signum, _frame):
                nonlocal stop_requested
                stop_requested = True

            previous_sigterm_handler = signal.signal(signal.SIGTERM, request_stop)

        try:
            # Claim one event immediately before dispatch. Claiming the whole
            # batch up front lets later leases age while earlier events run.
            for _ in range(batch_size):
                if stop_requested:
                    break

                claimed = claim_due_outbox_events(
                    batch_size=1,
                    lease_duration=lease_duration,
                    max_attempts=max_attempts,
                )
                if not claimed:
                    break

                event = claimed[0]
                claimed_count += 1
                token = event.lease_token
                if stop_requested:
                    # The claim is durable, but dispatch has not begun. Do not
                    # mutate the lease; expiry/reclaim is the recovery path.
                    deferred += 1
                    break

                try:
                    dispatch_started_ns = time.monotonic_ns()
                    dispatch_attempts += 1
                    try:
                        dispatch_orders_outbox_event_to_logistics(
                            event_id=event.event_id,
                            lease_token=token,
                        )
                    finally:
                        elapsed_ms = max(
                            0, (time.monotonic_ns() - dispatch_started_ns) // 1_000_000
                        )
                        dispatch_total_duration_ms += elapsed_ms
                        dispatch_max_duration_ms = max(dispatch_max_duration_ms, elapsed_ms)
                    delivered += 1
                except ValidationError:
                    try:
                        quarantine_outbox_event(
                            event_id=event.event_id,
                            lease_token=token,
                            error_code="DISPATCH_CONTRACT_REJECTED",
                        )
                        quarantined += 1
                    except ValidationError:
                        # A different worker may have reclaimed the lease. Never
                        # mutate a lease that this process no longer owns.
                        deferred += 1
                except DatabaseError:
                    schedule_outbox_retry(
                        event_id=event.event_id,
                        lease_token=token,
                        available_at=timezone.now() + timedelta(seconds=retry_delay_seconds),
                        error_code="DATABASE_DISPATCH_FAILURE",
                        max_attempts=max_attempts,
                    )
                    retry_scheduled += 1
                    # A database failure is a useful circuit-breaker signal. Stop
                    # this invocation rather than immediately stressing the same DB.
                    break
                except Exception as exc:
                    # Leave the current finite lease intact for safe expiry/reclaim.
                    self.stderr.write(
                        f"event={event.event_id} deferred after {type(exc).__name__}; lease expiry will recover it"
                    )
                    deferred += 1
                    unexpected_failures += 1
                    break
        finally:
            if handles_sigterm:
                signal.signal(signal.SIGTERM, previous_sigterm_handler)

        self.stdout.write(
            " ".join((
                f"claimed={claimed_count}",
                f"delivered={delivered}",
                f"retry_scheduled={retry_scheduled}",
                f"quarantined={quarantined}",
                f"deferred={deferred}",
                f"dispatch_attempts={dispatch_attempts}",
                f"dispatch_total_ms={dispatch_total_duration_ms}",
                f"dispatch_max_ms={dispatch_max_duration_ms}",
                f"stop_requested={int(stop_requested)}",
            ))
        )

        if unexpected_failures:
            raise CommandError(
                f"{unexpected_failures} event(s) failed unexpectedly; finite leases will recover them."
            )
