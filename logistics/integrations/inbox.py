"""Validation and idempotent durable receipt for Orders fulfillment events."""
from copy import deepcopy
import hashlib
import hmac
import json
import uuid

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .models import OrdersFulfillmentInboxEvent


EVENT_LIFECYCLE_VERSIONS = {
    "authorization.activated": 1,
    "authorization.revoked": 2,
}
EXPECTED_EVENT_SCHEMA_VERSION = "1.0"
EXPECTED_SNAPSHOT_SCHEMA = "pinmarket.vendor-order-fulfillment/v1"
EXPECTED_PAYLOAD_KEYS = frozenset({
    "event_id", "event_type", "event_schema_version", "authorization_ref",
    "vendor_order_ref", "generation", "lifecycle_version", "occurred_at",
    "source_snapshot_schema", "source_snapshot_sha256",
})
CORE_PAYLOAD_KEYS = frozenset({
    "event_id", "authorization_ref", "generation", "lifecycle_version",
})


def _canonical_payload(payload):
    if not isinstance(payload, dict):
        raise ValidationError("Orders fulfillment event payload must be a JSON object.")
    try:
        return json.dumps(
            payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValidationError("Orders fulfillment event payload is not canonical JSON.") from exc


def _canonical_uuid(value, field):
    if not isinstance(value, str):
        raise ValidationError({field: "A canonical UUID string is required."})
    try:
        parsed = uuid.UUID(value)
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValidationError({field: "A valid UUID is required."}) from exc
    if str(parsed) != value:
        raise ValidationError({field: "UUID must use canonical lowercase hyphenated form."})
    return parsed


def _validate_event(payload, payload_sha256):
    canonical = _canonical_payload(payload)
    actual_hash = hashlib.sha256(canonical).hexdigest()
    if (
        not isinstance(payload_sha256, str)
        or len(payload_sha256) != 64
        or not hmac.compare_digest(actual_hash, payload_sha256)
    ):
        raise ValidationError("Orders fulfillment event payload hash mismatch.")

    if CORE_PAYLOAD_KEYS - set(payload):
        raise ValidationError("Orders fulfillment event is missing core deduplication identity fields.")
    event_id = _canonical_uuid(payload["event_id"], "event_id")
    authorization_ref = _canonical_uuid(payload["authorization_ref"], "authorization_ref")
    generation = payload["generation"]
    lifecycle_version = payload["lifecycle_version"]
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 1:
        raise ValidationError("Orders fulfillment generation must be a positive integer.")
    if isinstance(lifecycle_version, bool) or not isinstance(lifecycle_version, int) or lifecycle_version < 1:
        raise ValidationError("Orders fulfillment lifecycle version must be a positive integer.")

    errors = []
    if set(payload) != EXPECTED_PAYLOAD_KEYS:
        errors.append("UNAPPROVED_PAYLOAD_FIELDS")

    event_type = payload.get("event_type")
    if not isinstance(event_type, str) or event_type not in EVENT_LIFECYCLE_VERSIONS:
        event_type = ""
        errors.append("UNSUPPORTED_EVENT_TYPE")

    event_schema_version = payload.get("event_schema_version")
    if event_schema_version != EXPECTED_EVENT_SCHEMA_VERSION:
        event_schema_version = ""
        errors.append("UNSUPPORTED_EVENT_SCHEMA_VERSION")

    expected_lifecycle_version = EVENT_LIFECYCLE_VERSIONS.get(event_type)
    if expected_lifecycle_version is not None and lifecycle_version != expected_lifecycle_version:
        errors.append("LIFECYCLE_VERSION_MISMATCH")

    vendor_order_ref = payload.get("vendor_order_ref")
    if not isinstance(vendor_order_ref, str) or not vendor_order_ref.isdecimal() or len(vendor_order_ref) > 64:
        vendor_order_ref = ""
        errors.append("INVALID_VENDOR_ORDER_REFERENCE")

    occurred_at_raw = payload.get("occurred_at")
    try:
        occurred_at = parse_datetime(occurred_at_raw) if isinstance(occurred_at_raw, str) else None
    except (TypeError, ValueError):
        occurred_at = None
    if occurred_at is None or not timezone.is_aware(occurred_at):
        occurred_at = None
        errors.append("INVALID_OCCURRED_AT")

    source_snapshot_schema = payload.get("source_snapshot_schema")
    if source_snapshot_schema != EXPECTED_SNAPSHOT_SCHEMA:
        source_snapshot_schema = ""
        errors.append("UNSUPPORTED_SOURCE_SNAPSHOT_SCHEMA")

    source_snapshot_sha256 = payload.get("source_snapshot_sha256")
    if (
        not isinstance(source_snapshot_sha256, str)
        or len(source_snapshot_sha256) != 64
        or any(char not in "0123456789abcdef" for char in source_snapshot_sha256)
    ):
        source_snapshot_sha256 = ""
        errors.append("INVALID_SOURCE_SNAPSHOT_HASH")

    sanitized_payload = {
        "event_id": str(event_id),
        "event_type": event_type,
        "event_schema_version": event_schema_version,
        "authorization_ref": str(authorization_ref),
        "vendor_order_ref": vendor_order_ref,
        "generation": generation,
        "lifecycle_version": lifecycle_version,
        "occurred_at": occurred_at.isoformat() if occurred_at else None,
        "source_snapshot_schema": source_snapshot_schema,
        "source_snapshot_sha256": source_snapshot_sha256,
    }
    payload_redacted = bool(errors)
    return {
        "event_id": event_id,
        "authorization_ref": authorization_ref,
        "vendor_order_ref": vendor_order_ref,
        "generation": generation,
        "lifecycle_version": lifecycle_version,
        "event_type": event_type,
        "event_schema_version": event_schema_version,
        "occurred_at": occurred_at,
        "source_snapshot_schema": source_snapshot_schema,
        "source_snapshot_sha256": source_snapshot_sha256,
        "payload": sanitized_payload if payload_redacted else deepcopy(payload),
        "payload_sha256": actual_hash,
        "payload_redacted": payload_redacted,
        "status": (
            OrdersFulfillmentInboxEvent.Status.QUARANTINED
            if payload_redacted else OrdersFulfillmentInboxEvent.Status.RECEIVED
        ),
        "last_error_code": errors[0] if errors else "",
        "available_at": timezone.now(),
    }


def _same_event(existing, values):
    return (
        existing.payload_sha256 == values["payload_sha256"]
        and existing.payload == values["payload"]
        and existing.payload_redacted == values["payload_redacted"]
    )


def _create_quarantined_duplicate(values):
    quarantined = dict(values)
    quarantined["status"] = OrdersFulfillmentInboxEvent.Status.QUARANTINED
    quarantined["last_error_code"] = "DUPLICATE_LOGICAL_TRANSITION"
    with transaction.atomic():
        return OrdersFulfillmentInboxEvent.objects.create(**quarantined)


@transaction.atomic
def receive_orders_fulfillment_event(*, payload, payload_sha256):
    """Persist one valid event or a sanitized quarantine receipt idempotently."""
    values = _validate_event(payload, payload_sha256)
    event_id = values["event_id"]
    authorization_ref = values["authorization_ref"]
    generation = values["generation"]
    lifecycle_version = values["lifecycle_version"]

    existing = OrdersFulfillmentInboxEvent.objects.select_for_update().filter(
        event_id=event_id
    ).first()
    if existing:
        if not _same_event(existing, values):
            raise ValidationError("Inbox event_id was reused with different immutable content.")
        return existing, False

    if values["status"] == OrdersFulfillmentInboxEvent.Status.RECEIVED:
        logical_transition = OrdersFulfillmentInboxEvent.objects.select_for_update().filter(
            authorization_ref=authorization_ref,
            generation=generation,
            lifecycle_version=lifecycle_version,
        ).exclude(status=OrdersFulfillmentInboxEvent.Status.QUARANTINED).first()
        if logical_transition:
            values["status"] = OrdersFulfillmentInboxEvent.Status.QUARANTINED
            values["last_error_code"] = "DUPLICATE_LOGICAL_TRANSITION"

    try:
        with transaction.atomic():
            event = OrdersFulfillmentInboxEvent.objects.create(**values)
    except IntegrityError as exc:
        existing = OrdersFulfillmentInboxEvent.objects.filter(event_id=event_id).first()
        if existing:
            if _same_event(existing, values):
                return existing, False
            raise ValidationError("Inbox event_id was reused with different immutable content.") from exc
        logical_transition = OrdersFulfillmentInboxEvent.objects.filter(
            authorization_ref=authorization_ref,
            generation=generation,
            lifecycle_version=lifecycle_version,
        ).exclude(status=OrdersFulfillmentInboxEvent.Status.QUARANTINED).first()
        if logical_transition and values["status"] == OrdersFulfillmentInboxEvent.Status.RECEIVED:
            event = _create_quarantined_duplicate(values)
        else:
            raise
    return event, True
