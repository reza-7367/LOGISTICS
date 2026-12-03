"""Trusted internal adapter from the Orders read port to Shipment resolution."""
from django.db import transaction

from logistics.shipments.services import resolve_or_create_shipment
from orders.fulfillment_read_port import read_fulfillment_authorization_for_logistics


@transaction.atomic
def resolve_authorized_shipment(*, authorization_reference):
    """Resolve a Shipment only from the exact persisted ACTIVE Orders authorization.

    Callers provide only the stable Authorization UUID. All other source facts,
    including the legacy PK alias and immutable snapshot, are loaded by Orders'
    trusted read port while its Authorization row remains locked in this
    transaction. This function is internal service-layer code, not an API view.
    """
    source = read_fulfillment_authorization_for_logistics(authorization_reference)
    return resolve_or_create_shipment(
        source_authorization_uuid_ref=source.source_authorization_uuid_ref,
        source_authorization_ref=source.source_authorization_ref,
        source_vendor_order_ref=source.source_vendor_order_ref,
        source_order_ref=source.source_order_ref,
        source_store_ref=source.source_store_ref,
        source_generation=source.source_generation,
        source_idempotency_key=source.source_idempotency_key,
        source_authorization_status=source.source_authorization_status,
        source_snapshot=source.source_snapshot,
        source_snapshot_sha256=source.source_snapshot_sha256,
    )
