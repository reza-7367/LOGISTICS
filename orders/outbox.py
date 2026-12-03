"""Guarded lifecycle services for Orders transactional Outbox delivery.

Operational policy is supplied by the caller; this module does not hardcode
lease duration, retry delay, batch size or maximum attempts.
"""
import uuid
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from .models import VendorOrderFulfillmentOutboxEvent


def _positive_integer(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValidationError({field: "A positive integer is required."})


def _aware_datetime(value, field):
    if not timezone.is_aware(value):
        raise ValidationError({field: "An aware datetime is required."})


def _save_delivery_transition(event, **changes):
    for field, value in changes.items():
        setattr(event, field, value)
    event._allow_delivery_transition = True
    try:
        event.save(update_fields=list(changes))
    finally:
        event._allow_delivery_transition = False
    return event


def _locked_leased_event(*, event_id, lease_token):
    event = VendorOrderFulfillmentOutboxEvent.objects.select_for_update().filter(
        event_id=event_id
    ).first()
    if (
        event is None
        or event.status != VendorOrderFulfillmentOutboxEvent.Status.LEASED
        or event.lease_token != lease_token
        or event.lease_expires_at is None
        or event.lease_expires_at <= timezone.now()
    ):
        raise ValidationError("Outbox lease is missing, expired, or no longer owned.")
    return event


@transaction.atomic
def claim_due_outbox_events(*, batch_size, lease_duration, max_attempts, now=None):
    """Atomically claim due events while preserving per-authorization order.

    Expired leases are reclaimable. A predecessor blocks later lifecycle
    versions until it is PUBLISHED; quarantined predecessors require operator
    resolution and therefore continue to block the stream.
    """
    _positive_integer(batch_size, "batch_size")
    _positive_integer(max_attempts, "max_attempts")
    if not isinstance(lease_duration, timedelta) or lease_duration <= timedelta(0):
        raise ValidationError({"lease_duration": "A positive timedelta is required."})
    now = now or timezone.now()
    _aware_datetime(now, "now")

    event_model = VendorOrderFulfillmentOutboxEvent
    predecessor = event_model.objects.filter(
        authorization_id=OuterRef("authorization_id"),
        lifecycle_version__lt=OuterRef("lifecycle_version"),
    ).exclude(status=event_model.Status.PUBLISHED)

    due = (
        Q(
            status__in=(event_model.Status.PENDING, event_model.Status.RETRY),
            available_at__lte=now,
        )
        | Q(
            status=event_model.Status.LEASED,
            lease_expires_at__lte=now,
        )
    )
    candidates = list(
        event_model.objects.annotate(
            has_unpublished_predecessor=Exists(predecessor)
        ).filter(
            due,
            has_unpublished_predecessor=False,
        ).select_for_update(skip_locked=True).order_by("created_at", "pk")[:batch_size]
    )

    claimed = []
    for event in candidates:
        if event.attempt_count >= max_attempts:
            _save_delivery_transition(
                event,
                status=event_model.Status.QUARANTINED,
                lease_token=None,
                lease_expires_at=None,
                last_error_code="MAX_ATTEMPTS_EXHAUSTED",
            )
            continue
        claimed.append(_save_delivery_transition(
            event,
            status=event_model.Status.LEASED,
            attempt_count=event.attempt_count + 1,
            lease_token=uuid.uuid4(),
            lease_expires_at=now + lease_duration,
        ))
    return claimed


@transaction.atomic
def mark_outbox_published(*, event_id, lease_token, published_at=None):
    """Acknowledge successful durable dispatch for the exact current lease."""
    published_at = published_at or timezone.now()
    _aware_datetime(published_at, "published_at")
    event = _locked_leased_event(event_id=event_id, lease_token=lease_token)
    return _save_delivery_transition(
        event,
        status=VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED,
        published_at=published_at,
        lease_token=None,
        lease_expires_at=None,
        last_error_code="",
    )


@transaction.atomic
def schedule_outbox_retry(
    *, event_id, lease_token, available_at, error_code, max_attempts,
):
    """Schedule a caller-classified transient failure or quarantine on exhaustion."""
    _positive_integer(max_attempts, "max_attempts")
    _aware_datetime(available_at, "available_at")
    code = (error_code or "").strip()
    if not code or len(code) > 80 or not code.replace("_", "").isalnum() or code.upper() != code:
        raise ValidationError({"error_code": "A stable uppercase error code is required."})

    event = _locked_leased_event(event_id=event_id, lease_token=lease_token)
    if event.attempt_count >= max_attempts:
        return _save_delivery_transition(
            event,
            status=VendorOrderFulfillmentOutboxEvent.Status.QUARANTINED,
            lease_token=None,
            lease_expires_at=None,
            last_error_code=code,
        )
    return _save_delivery_transition(
        event,
        status=VendorOrderFulfillmentOutboxEvent.Status.RETRY,
        available_at=available_at,
        lease_token=None,
        lease_expires_at=None,
        last_error_code=code,
    )


@transaction.atomic
def quarantine_outbox_event(*, event_id, lease_token, error_code):
    """Quarantine a non-retryable failure owned by the current lease."""
    code = (error_code or "").strip()
    if not code or len(code) > 80 or not code.replace("_", "").isalnum() or code.upper() != code:
        raise ValidationError({"error_code": "A stable uppercase error code is required."})
    event = _locked_leased_event(event_id=event_id, lease_token=lease_token)
    return _save_delivery_transition(
        event,
        status=VendorOrderFulfillmentOutboxEvent.Status.QUARANTINED,
        lease_token=None,
        lease_expires_at=None,
        last_error_code=code,
    )
