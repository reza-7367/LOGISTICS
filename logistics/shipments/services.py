"""Idempotent source-to-Shipment resolution boundary."""
import hashlib
import json
import math
import uuid

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q

from .models import Shipment

SOURCE_SNAPSHOT_SCHEMA = "pinmarket.vendor-order-fulfillment/v1"


def _ref(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValidationError({field: "A stable source reference must be a string or integer."})
    result = str(value).strip()
    if not result:
        raise ValidationError({field: "A stable source reference is required."})
    if len(result) > 64:
        raise ValidationError({field: "Source reference exceeds 64 characters."})
    return result


def _assert_json_value(value):
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValidationError({"source_snapshot": "Snapshot numbers must be finite JSON numbers."})
        return
    if isinstance(value, list):
        for item in value:
            _assert_json_value(item)
        return
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValidationError({"source_snapshot": "Snapshot object keys must be strings."})
        for item in value.values():
            _assert_json_value(item)
        return
    raise ValidationError({"source_snapshot": "Snapshot contains a value that is not valid JSON."})


def _canonical_snapshot(snapshot):
    if not isinstance(snapshot, dict):
        raise ValidationError({"source_snapshot": "Snapshot must be a JSON object."})
    _assert_json_value(snapshot)
    try:
        return json.dumps(
            snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValidationError({"source_snapshot": "Snapshot is not canonical JSON."}) from exc


def _authorization_uuid(value):
    try:
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValidationError({"source_authorization_uuid_ref": "A valid stable authorization UUID is required."}) from exc


def _identity_query(values):
    return (
        Q(source_authorization_uuid_ref=values["source_authorization_uuid_ref"])
        | Q(source_authorization_ref=values["source_authorization_ref"])
        | Q(
            source_vendor_order_ref=values["source_vendor_order_ref"],
            source_generation=values["source_generation"],
        )
        | Q(source_idempotency_key=values["source_idempotency_key"])
    )


def _assert_same_source(shipment, values):
    fields = (
        "source_authorization_uuid_ref", "source_authorization_ref", "source_vendor_order_ref",
        "source_order_ref", "source_store_ref", "source_generation",
        "source_idempotency_key", "source_snapshot_schema",
        "source_snapshot", "source_snapshot_sha256",
    )
    if any(getattr(shipment, field) != values[field] for field in fields):
        raise ValidationError(
            "Conflicting immutable source facts for an existing Shipment identity."
        )
    return shipment


@transaction.atomic
def resolve_or_create_shipment(
    *,
    source_authorization_uuid_ref,
    source_authorization_ref,
    source_vendor_order_ref,
    source_order_ref,
    source_store_ref,
    source_generation,
    source_idempotency_key,
    source_authorization_status,
    source_snapshot,
    source_snapshot_sha256,
):
    """Resolve one Shipment from an exact active Orders authorization.

    Caller is a trusted Orders integration adapter. This service does not
    query or mutate Orders/Stores and never infers authorization from payment
    or VendorOrder status.
    """
    if source_authorization_status != "ACTIVE":
        raise ValidationError("Only an ACTIVE Orders authorization can create a Shipment.")

    if isinstance(source_generation, bool) or not isinstance(source_generation, int):
        raise ValidationError({"source_generation": "Generation must be a positive integer."})
    generation = source_generation
    if generation < 1:
        raise ValidationError({"source_generation": "Generation must be a positive integer."})

    if not isinstance(source_idempotency_key, str):
        raise ValidationError({"source_idempotency_key": "A valid source idempotency key is required."})
    key = source_idempotency_key.strip()
    if not key or len(key) > 128:
        raise ValidationError({"source_idempotency_key": "A valid source idempotency key is required."})

    snapshot_bytes = _canonical_snapshot(source_snapshot)
    actual_hash = hashlib.sha256(snapshot_bytes).hexdigest()
    if actual_hash != source_snapshot_sha256:
        raise ValidationError({"source_snapshot_sha256": "Source snapshot hash does not match its content."})
    if source_snapshot.get("schema") != SOURCE_SNAPSHOT_SCHEMA:
        raise ValidationError({"source_snapshot": "Unsupported fulfillment snapshot schema."})

    def snapshot_object(name):
        value = source_snapshot.get(name)
        if not isinstance(value, dict):
            raise ValidationError({
                "source_snapshot": f"Snapshot field '{name}' must be a JSON object."
            })
        return value

    order = snapshot_object("order")
    vendor_order = snapshot_object("vendor_order")
    store = snapshot_object("store")
    items = source_snapshot.get("items")
    if not isinstance(items, list) or not items:
        raise ValidationError({
            "source_snapshot": "Snapshot field 'items' must be a non-empty JSON array."
        })
    if any(not isinstance(item, dict) for item in items):
        raise ValidationError({
            "source_snapshot": "Every snapshot item must be a JSON object."
        })

    def snapshot_ref(section, field):
        value = section.get(field)
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise ValidationError({
                "source_snapshot": f"Snapshot identity '{field}' must be a string or integer."
            })
        result = str(value).strip()
        if not result:
            raise ValidationError({
                "source_snapshot": f"Snapshot identity '{field}' cannot be empty."
            })
        return result

    values = {
        "source_authorization_uuid_ref": _authorization_uuid(source_authorization_uuid_ref),
        "source_authorization_ref": _ref(source_authorization_ref, "source_authorization_ref"),
        "source_vendor_order_ref": _ref(source_vendor_order_ref, "source_vendor_order_ref"),
        "source_order_ref": _ref(source_order_ref, "source_order_ref"),
        "source_store_ref": _ref(source_store_ref, "source_store_ref"),
        "source_generation": generation,
        "source_idempotency_key": key,
        "source_snapshot_schema": SOURCE_SNAPSHOT_SCHEMA,
        "source_snapshot": source_snapshot,
        "source_snapshot_sha256": actual_hash,
    }
    if (
        snapshot_ref(order, "id") != values["source_order_ref"]
        or snapshot_ref(vendor_order, "id") != values["source_vendor_order_ref"]
        or snapshot_ref(vendor_order, "store_id") != values["source_store_ref"]
        or snapshot_ref(store, "id") != values["source_store_ref"]
    ):
        raise ValidationError("Source references do not match the immutable fulfillment snapshot.")

    matches = list(Shipment.objects.filter(_identity_query(values)).distinct()[:2])
    if len(matches) > 1:
        raise ValidationError("Stable UUID, legacy authorization reference and VendorOrder identity resolve to different Shipments.")
    if matches:
        return _assert_same_source(matches[0], values), False

    try:
        # The savepoint permits a concurrent unique-constraint winner to be
        # read after this INSERT is rolled back under PostgreSQL READ COMMITTED.
        with transaction.atomic():
            shipment = Shipment.objects.create(**values)
        return shipment, True
    except IntegrityError:
        winners = list(Shipment.objects.filter(_identity_query(values)).distinct()[:2])
        if len(winners) > 1:
            raise ValidationError("Stable UUID, legacy authorization reference and VendorOrder identity resolve to different Shipments.")
        if winners:
            return _assert_same_source(winners[0], values), False
        raise ValidationError("Source identity or idempotency key conflicts with another Shipment.")
