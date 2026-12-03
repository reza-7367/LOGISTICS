"""Idempotent processing of durable Orders fulfillment lifecycle events."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
import uuid

from orders.fulfillment_read_port import (
    read_fulfillment_authorization_lifecycle_for_logistics,
)
from logistics.missions.models import Mission
from logistics.missions.dispatch_models import MissionAssignment, MissionOffer
from logistics.pickup.models import PickupAttempt, ShipmentCustody
from logistics.shipments.models import Shipment

from .models import OrdersFulfillmentInboxEvent
from .orders_fulfillment import resolve_authorized_shipment


def _validate_event_source(event, source):
    if (
        source.source_authorization_uuid_ref != event.authorization_ref
        or source.source_vendor_order_ref != event.vendor_order_ref
        or source.source_generation != event.generation
        or source.source_snapshot.get("schema") != event.source_snapshot_schema
        or source.source_snapshot_sha256 != event.source_snapshot_sha256
    ):
        raise ValidationError(
            "Inbox lifecycle identity does not match the exact persisted Orders authorization."
        )


def _finish(event, *, result_code, shipment=None):
    event.status = OrdersFulfillmentInboxEvent.Status.PROCESSED
    event.processed_at = timezone.now()
    event.last_error_code = ""
    event.result_code = result_code
    event.shipment_reference = shipment.reference if shipment else None
    event.lease_token = None
    event.lease_expires_at = None
    event.save(update_fields=[
        "status", "processed_at", "last_error_code", "result_code",
        "shipment_reference", "lease_token", "lease_expires_at",
    ])
    return event


def _require_reconciliation(event, error_code, *, shipment=None):
    event.status = OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED
    event.processed_at = None
    event.last_error_code = error_code
    event.result_code = "RECONCILIATION_REQUIRED"
    event.shipment_reference = shipment.reference if shipment else None
    event.lease_token = None
    event.lease_expires_at = None
    event.save(update_fields=[
        "status", "processed_at", "last_error_code", "result_code",
        "shipment_reference", "lease_token", "lease_expires_at",
    ])
    return event


def _quarantine(event, error_code):
    event.status = OrdersFulfillmentInboxEvent.Status.QUARANTINED
    event.processed_at = None
    event.last_error_code = error_code
    event.result_code = "QUARANTINED"
    event.lease_token = None
    event.lease_expires_at = None
    event.save(update_fields=[
        "status", "processed_at", "last_error_code", "result_code",
        "lease_token", "lease_expires_at",
    ])
    return event


def _reconcile_revocation(event, source):
    """Apply the approved stage matrix without deleting or releasing physical evidence.

    Lock order follows the shared Shipment-first aggregate protocol: Shipment
    -> Mission(s) -> Offer(s) -> Assignment(s) -> PickupAttempt(s). The Inbox
    event is already locked by the caller before this aggregate lock.
    """
    shipment_hint = Shipment.objects.filter(
        source_authorization_uuid_ref=source.source_authorization_uuid_ref
    ).values("pk").first()

    if shipment_hint is None:
        conflicting = Shipment.objects.filter(
            Q(source_authorization_ref=source.source_authorization_ref)
            | Q(
                source_vendor_order_ref=source.source_vendor_order_ref,
                source_generation=source.source_generation,
            )
        ).first()
        if conflicting:
            return _quarantine(event, "SHIPMENT_SOURCE_IDENTITY_CONFLICT")
        return _finish(event, result_code="REVOCATION_BEFORE_SHIPMENT")

    shipment_id = shipment_hint["pk"]
    # Serialize the exact Shipment first. Mission creation, Dispatch, Pickup,
    # Assignment closure and Custody handoff all use this common aggregate lock.
    shipment = Shipment.objects.select_for_update().get(pk=shipment_id)
    mission_ids = list(
        Mission.objects.filter(
            manifest_revisions__items__shipment_id=shipment_id
        ).values_list("pk", flat=True).distinct()
    )
    missions = list(
        Mission.objects.select_for_update().filter(pk__in=mission_ids).order_by("pk")
    )
    locked_mission_ids = {mission.pk for mission in missions}
    offers = list(
        MissionOffer.objects.select_for_update().filter(
            mission_id__in=locked_mission_ids
        ).order_by("pk")
    )
    assignments = list(
        MissionAssignment.objects.select_for_update().filter(
            manifest_revision__mission_id__in=locked_mission_ids
        ).order_by("pk")
    )
    pickup_attempts = list(
        PickupAttempt.objects.select_for_update().filter(
            shipment_id=shipment_id
        ).order_by("pk")
    )

    current_mission_ids = set(
        Mission.objects.filter(
            manifest_revisions__items__shipment_id=shipment_id
        ).values_list("pk", flat=True).distinct()
    )
    if not current_mission_ids.issubset(locked_mission_ids):
        return _require_reconciliation(
            event,
            "REVOCATION_MISSION_CREATION_RACE",
            shipment=shipment,
        )

    if (
        shipment.source_authorization_ref != source.source_authorization_ref
        or shipment.source_vendor_order_ref != source.source_vendor_order_ref
        or shipment.source_generation != source.source_generation
        or shipment.source_snapshot_sha256 != source.source_snapshot_sha256
    ):
        return _quarantine(event, "SHIPMENT_SOURCE_FACTS_MISMATCH")

    if ShipmentCustody.objects.filter(shipment=shipment).exists():
        return _finish(event, result_code="CUSTODY_PRESERVED", shipment=shipment)

    if pickup_attempts:
        return _require_reconciliation(
            event,
            "REVOCATION_AFTER_PICKUP_ARRIVAL",
            shipment=shipment,
        )

    active_assignment_statuses = {
        MissionAssignment.Status.ACCEPTED,
        MissionAssignment.Status.ACTIVE,
        MissionAssignment.Status.CLOSING,
        MissionAssignment.Status.RECONCILIATION_REQUIRED,
    }
    if any(assignment.status in active_assignment_statuses for assignment in assignments):
        return _require_reconciliation(
            event,
            "REVOCATION_AFTER_ASSIGNMENT",
            shipment=shipment,
        )

    terminal_mission_states = {Mission.State.CLOSED, Mission.State.CANCELLED}
    pre_dispatch_states = {Mission.State.PREPARED, Mission.State.OFFERED}

    if assignments and any(mission.state not in terminal_mission_states for mission in missions):
        return _require_reconciliation(
            event,
            "REVOCATION_ASSIGNMENT_MISSION_STATE_CONFLICT",
            shipment=shipment,
        )

    uncertain_offer_statuses = {
        MissionOffer.Status.ACCEPTED,
        MissionOffer.Status.DELIVERY_UNKNOWN,
    }
    if any(offer.status in uncertain_offer_statuses for offer in offers):
        return _require_reconciliation(
            event,
            "REVOCATION_OFFER_ACCEPTANCE_UNCERTAIN",
            shipment=shipment,
        )

    if any(mission.state == Mission.State.ASSIGNED for mission in missions):
        return _require_reconciliation(
            event,
            "REVOCATION_ASSIGNED_WITHOUT_ACTIVE_ASSIGNMENT",
            shipment=shipment,
        )

    unexpected_missions = [
        mission for mission in missions
        if mission.state not in terminal_mission_states | pre_dispatch_states
    ]
    if unexpected_missions:
        return _require_reconciliation(
            event,
            "REVOCATION_UNEXPECTED_MISSION_STATE",
            shipment=shipment,
        )

    pre_dispatch_missions = [
        mission for mission in missions if mission.state in pre_dispatch_states
    ]
    if pre_dispatch_missions:
        # A sealed Mission is immutable. If one Shipment is revoked, withdraw
        # every open offer and cancel that Mission; unaffected Shipments remain
        # eligible for a new Mission/replan, with their own authorization intact.
        for offer in offers:
            if offer.status == MissionOffer.Status.ISSUED:
                offer.status = MissionOffer.Status.WITHDRAWN
                offer.save(update_fields=["status"])
        for mission in pre_dispatch_missions:
            mission.state = Mission.State.CANCELLED
            mission.save(update_fields=["state"])
        return _finish(
            event,
            result_code="MISSION_CANCELLED_OFFERS_WITHDRAWN",
            shipment=shipment,
        )

    if missions:
        return _finish(event, result_code="REVOCATION_AFTER_TERMINAL", shipment=shipment)

    return _finish(
        event,
        result_code="REVOCATION_BLOCKED_NO_ACTIVE_MISSION",
        shipment=shipment,
    )

@transaction.atomic
def process_orders_fulfillment_inbox_event(*, event_id):
    """Process one received event in a single local transaction.

    This is a synchronous domain service, not a worker entry point. No
    scheduling, retry timing, or Publisher activation is implied.
    """
    event = OrdersFulfillmentInboxEvent.objects.select_for_update().filter(
        event_id=event_id
    ).first()
    if event is None:
        raise ValidationError("Unknown Orders fulfillment Inbox event.")

    terminal = {
        OrdersFulfillmentInboxEvent.Status.PROCESSED,
        OrdersFulfillmentInboxEvent.Status.QUARANTINED,
        OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED,
    }
    if event.status in terminal:
        return event, False
    if event.status not in {
        OrdersFulfillmentInboxEvent.Status.RECEIVED,
        OrdersFulfillmentInboxEvent.Status.RETRY,
    }:
        return event, False
    if event.available_at > timezone.now():
        return event, False

    now = timezone.now()
    event.status = OrdersFulfillmentInboxEvent.Status.PROCESSING
    event.attempt_count += 1
    event.lease_token = uuid.uuid4()
    # Processing is transaction-scoped; the row lock protects this synchronous
    # operation. A persistent worker lease policy is intentionally not chosen.
    event.lease_expires_at = now
    event.save(update_fields=[
        "status", "attempt_count", "lease_token", "lease_expires_at",
    ])

    try:
        # A savepoint keeps the outer Inbox transaction usable if a database
        # uniqueness race occurs while resolving the Shipment.
        with transaction.atomic():
            source = read_fulfillment_authorization_lifecycle_for_logistics(
                event.authorization_ref
            )
            _validate_event_source(event, source)

            if event.event_type == "authorization.activated":
                if source.source_authorization_status != "ACTIVE":
                    result = _finish(
                        event,
                        result_code="STALE_ACTIVATION_AUTHORIZATION_REVOKED",
                    )
                else:
                    shipment, _created = resolve_authorized_shipment(
                        authorization_reference=event.authorization_ref
                    )
                    result = _finish(
                        event,
                        result_code="SHIPMENT_RESOLVED",
                        shipment=shipment,
                    )
            elif event.event_type == "authorization.revoked":
                if source.source_authorization_status != "REVOKED":
                    result = _quarantine(event, "REVOCATION_SOURCE_NOT_REVOKED")
                else:
                    result = _reconcile_revocation(event, source)
            else:
                result = _quarantine(event, "UNSUPPORTED_LIFECYCLE_EVENT")
        return result, True
    except ValidationError:
        return _quarantine(event, "SOURCE_VALIDATION_FAILED"), True
    except IntegrityError:
        return _quarantine(event, "LOGISTICS_IDENTITY_CONFLICT"), True
