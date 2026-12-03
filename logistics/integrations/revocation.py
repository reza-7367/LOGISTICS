"""Fail-closed dispatch guard derived from durable Orders lifecycle events."""
from django.core.exceptions import ValidationError

from .models import OrdersFulfillmentInboxEvent


def shipment_has_orders_revocation(shipment):
    """Any later lifecycle version blocks dispatch, including quarantined envelopes."""
    return OrdersFulfillmentInboxEvent.objects.filter(
        authorization_ref=shipment.source_authorization_uuid_ref,
        generation=shipment.source_generation,
        lifecycle_version__gte=2,
    ).exists()


def assert_shipment_not_revoked(shipment):
    """Prevent new operational responsibility after a revocation-like lifecycle event."""
    if shipment_has_orders_revocation(shipment):
        raise ValidationError(
            "Orders fulfillment authorization has been revoked or quarantined; new Logistics progression is blocked."
        )
