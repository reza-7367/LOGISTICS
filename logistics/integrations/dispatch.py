"""Domain adapter that durably delivers Orders Outbox events to Logistics Inbox."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from orders.models import VendorOrderFulfillmentOutboxEvent
from orders.outbox import mark_outbox_published

from .consumer import process_orders_fulfillment_inbox_event
from .inbox import receive_orders_fulfillment_event
from .models import OrdersFulfillmentInboxEvent


@transaction.atomic
def dispatch_orders_outbox_event_to_logistics(*, event_id, lease_token):
    """Receive and synchronously consume one event under its exact Outbox lease.

    The Outbox is acknowledged only after a durable, identity-matching Inbox
    receipt exists and the bounded synchronous domain Consumer has returned.
    RECONCILIATION_REQUIRED and QUARANTINED remain durable domain outcomes;
    neither is converted into a transport retry.
    """
    outbox = VendorOrderFulfillmentOutboxEvent.objects.filter(
        event_id=event_id
    ).first()
    if outbox is None:
        raise ValidationError("Unknown Orders Outbox event.")

    if outbox.status == VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED:
        inbox = OrdersFulfillmentInboxEvent.objects.filter(event_id=event_id).first()
        if (
            inbox is None
            or inbox.payload_sha256 != outbox.payload_sha256
            or (
                not inbox.payload_redacted
                and inbox.payload != outbox.payload
            )
        ):
            raise ValidationError("Published Outbox event has no matching durable Logistics Inbox receipt.")
        return inbox, False, False

    if (
        outbox.status != VendorOrderFulfillmentOutboxEvent.Status.LEASED
        or outbox.lease_token != lease_token
    ):
        raise ValidationError("Orders Outbox event is not owned by the supplied active lease.")

    inbox, received = receive_orders_fulfillment_event(
        payload=outbox.payload,
        payload_sha256=outbox.payload_sha256,
    )
    did_process = False
    if inbox.status in {
        OrdersFulfillmentInboxEvent.Status.RECEIVED,
        OrdersFulfillmentInboxEvent.Status.RETRY,
    }:
        inbox, did_process = process_orders_fulfillment_inbox_event(
            event_id=inbox.event_id
        )

    # Same database transaction: durable Inbox receipt/consumer outcome and
    # Outbox acknowledgement commit together. No network transport is implied.
    mark_outbox_published(
        event_id=outbox.event_id,
        lease_token=lease_token,
        published_at=timezone.now(),
    )
    return inbox, received, did_process
