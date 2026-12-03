"""Orders-owned trusted read port for the Logistics fulfillment adapter.

This is an internal server-side boundary, not a public API. The caller must
hold one database transaction across this read and the Logistics Shipment
resolution so the authorization row remains locked through the decision.
"""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import hmac
import json
import uuid

from django.core.exceptions import ValidationError
from django.db import connection

from .models import VendorOrderFulfillmentAuthorization

FULFILLMENT_SNAPSHOT_SCHEMA = "pinmarket.vendor-order-fulfillment/v1"


@dataclass(frozen=True)
class FulfillmentAuthorizationForLogistics:
    """Minimal persisted source facts required by the trusted Logistics adapter."""

    source_authorization_uuid_ref: uuid.UUID
    source_authorization_ref: str
    source_vendor_order_ref: str
    source_order_ref: str
    source_store_ref: str
    source_generation: int
    source_idempotency_key: str
    source_authorization_status: str
    source_snapshot: dict
    source_snapshot_sha256: str


def _reference(value, section, field):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValidationError(
            f"Authorization snapshot identity {section}.{field} is not a valid scalar."
        )
    result = str(value).strip()
    if not result:
        raise ValidationError(
            f"Authorization snapshot identity {section}.{field} is empty."
        )
    return result


def _read_fulfillment_authorization_lifecycle(authorization_reference):
    """Lock and read one exact ACTIVE or REVOKED Orders authorization by stable UUID.

    The port locks only the Authorization row (not joined VendorOrder/Order/
    Store rows) to preserve Orders' established Order -> VendorOrder -> Store
    -> Authorization lock order during concurrent revocation.
    """
    if not connection.in_atomic_block:
        raise ValidationError(
            "The trusted Orders fulfillment read port requires an active transaction."
        )
    try:
        reference = (
            authorization_reference
            if isinstance(authorization_reference, uuid.UUID)
            else uuid.UUID(str(authorization_reference))
        )
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValidationError("A valid stable authorization UUID is required.") from exc

    authorization = (
        VendorOrderFulfillmentAuthorization.objects.select_for_update()
        .filter(reference=reference)
        .first()
    )
    if authorization is None:
        raise ValidationError("The exact Orders fulfillment authorization was not found.")
    if authorization.status not in {
        VendorOrderFulfillmentAuthorization.Status.ACTIVE,
        VendorOrderFulfillmentAuthorization.Status.REVOKED,
    }:
        raise ValidationError("The persisted Authorization lifecycle status is unsupported.")
    if (
        isinstance(authorization.generation, bool)
        or not isinstance(authorization.generation, int)
        or authorization.generation < 1
    ):
        raise ValidationError("The persisted authorization generation is invalid.")
    if not isinstance(authorization.idempotency_key, str) or not authorization.idempotency_key.strip():
        raise ValidationError("The persisted authorization idempotency identity is invalid.")

    snapshot = deepcopy(authorization.snapshot)
    if not isinstance(snapshot, dict) or snapshot.get("schema") != FULFILLMENT_SNAPSHOT_SCHEMA:
        raise ValidationError("The persisted authorization snapshot schema is unsupported.")
    try:
        canonical = json.dumps(
            snapshot,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValidationError("The persisted authorization snapshot is not canonical JSON.") from exc
    actual_hash = hashlib.sha256(canonical).hexdigest()
    if not isinstance(authorization.snapshot_sha256, str) or not hmac.compare_digest(
        actual_hash, authorization.snapshot_sha256
    ):
        raise ValidationError("The persisted authorization snapshot hash does not match its content.")

    order = snapshot.get("order")
    vendor_order = snapshot.get("vendor_order")
    store = snapshot.get("store")
    if not all(isinstance(value, dict) for value in (order, vendor_order, store)):
        raise ValidationError("The persisted authorization snapshot identity sections are incomplete.")

    vendor_order_ref = _reference(vendor_order.get("id"), "vendor_order", "id")
    order_ref = _reference(order.get("id"), "order", "id")
    store_ref = _reference(store.get("id"), "store", "id")
    snapshot_store_ref = _reference(vendor_order.get("store_id"), "vendor_order", "store_id")
    if vendor_order_ref != str(authorization.vendor_order_id):
        raise ValidationError("The snapshot VendorOrder does not match the exact Authorization relation.")
    if snapshot_store_ref != store_ref:
        raise ValidationError("The snapshot Store identity is inconsistent.")

    return FulfillmentAuthorizationForLogistics(
        source_authorization_uuid_ref=authorization.reference,
        source_authorization_ref=str(authorization.pk),
        source_vendor_order_ref=vendor_order_ref,
        source_order_ref=order_ref,
        source_store_ref=store_ref,
        source_generation=authorization.generation,
        source_idempotency_key=authorization.idempotency_key,
        source_authorization_status=authorization.status,
        source_snapshot=snapshot,
        source_snapshot_sha256=authorization.snapshot_sha256,
    )



def read_fulfillment_authorization_lifecycle_for_logistics(authorization_reference):
    """Read exact persisted Authorization lifecycle facts, whether ACTIVE or REVOKED.

    This port is for processing a validated lifecycle event only. It does not
    authorize Shipment creation; the ACTIVE-only port below remains the
    Shipment resolver's gate.
    """
    return _read_fulfillment_authorization_lifecycle(authorization_reference)


def read_fulfillment_authorization_for_logistics(authorization_reference):
    """Lock and read one exact ACTIVE authorization for Shipment resolution."""
    source = _read_fulfillment_authorization_lifecycle(authorization_reference)
    if source.source_authorization_status != VendorOrderFulfillmentAuthorization.Status.ACTIVE:
        raise ValidationError(
            "Only an ACTIVE Orders fulfillment authorization can be read for Shipment resolution."
        )
    return source
