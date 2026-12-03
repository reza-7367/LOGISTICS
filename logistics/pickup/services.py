"""Authenticated Courier arrival, Store handover reconciliation and receipt."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from logistics.missions.dispatch_models import MissionAssignment
from logistics.missions.models import Mission
from logistics.missions.assignment_services import _lock_assignment_scope_for_assignment
from logistics.shipments.models import Shipment
from logistics.integrations.revocation import assert_shipment_not_revoked
from stores.models import StorePackageHandover

from .models import CourierPickupReconciliationAttestation, CourierReceipt, PickupAttempt, ShipmentCustody


def _authenticated_courier_ref(actor):
    if (
        actor is None
        or not getattr(actor, "is_authenticated", False)
        or not getattr(actor, "is_active", False)
        or getattr(actor, "pk", None) is None
    ):
        raise ValidationError("Authenticated active Accounts user is required.")
    return str(actor.pk)


def _lock_assignment(
    assignment_reference, courier_ref, *, shipment_ids,
    allow_closing=False, allow_reconciliation=False,
):
    """Lock the complete sealed manifest before Mission, Assignment and Pickup evidence."""
    requested_ids = sorted(set(shipment_ids))
    if not requested_ids:
        raise ValidationError("At least one exact Shipment is required.")

    mission, assignment, locked_shipments, manifest_ids = _lock_assignment_scope_for_assignment(
        assignment_reference=assignment_reference
    )
    if not set(requested_ids).issubset(set(manifest_ids)):
        raise ValidationError("Requested Shipment is not part of this sealed Assignment manifest.")

    allowed_statuses = {MissionAssignment.Status.ACCEPTED, MissionAssignment.Status.ACTIVE}
    if allow_closing:
        allowed_statuses.add(MissionAssignment.Status.CLOSING)
    if allow_reconciliation:
        allowed_statuses.add(MissionAssignment.Status.RECONCILIATION_REQUIRED)
    if assignment.status not in allowed_statuses or mission.state != Mission.State.ASSIGNED:
        raise ValidationError("Pickup evidence requires the currently assigned Mission.")
    if assignment.courier_principal_ref != courier_ref:
        raise ValidationError("Authenticated Accounts user is not the assigned Courier.")
    return mission, assignment, {shipment.pk: shipment for shipment in locked_shipments}

@transaction.atomic
def record_courier_arrival(*, actor, assignment_reference, shipment_reference, idempotency_key):
    """Record arrival using the authenticated Accounts user; never trust a caller Courier ref."""
    courier_ref = _authenticated_courier_ref(actor)
    key = (idempotency_key or "").strip()
    if not key or len(key) > 128:
        raise ValidationError({"idempotency_key": "A valid idempotency key is required."})
    shipment_hint = Shipment.objects.filter(reference=shipment_reference).values("pk").first()
    if shipment_hint is None:
        raise ValidationError("Unknown Shipment.")
    _mission, assignment, shipments = _lock_assignment(
        assignment_reference, courier_ref, shipment_ids=[shipment_hint["pk"]]
    )
    shipment = shipments[shipment_hint["pk"]]

    replay = PickupAttempt.objects.select_for_update().filter(idempotency_key=key).first()
    if replay:
        if (
            replay.assignment_id == assignment.pk
            and replay.shipment_id == shipment.pk
            and replay.courier_principal_ref == courier_ref
            and replay.arrived_by_id == actor.pk
        ):
            return replay, False
        raise ValidationError("Pickup idempotency key was reused with conflicting inputs.")
    assert_shipment_not_revoked(shipment)
    if ShipmentCustody.objects.filter(shipment=shipment).exists():
        raise ValidationError("Shipment already has confirmed Courier custody.")
    try:
        attempt = PickupAttempt.objects.create(
            shipment=shipment, assignment=assignment, courier_principal_ref=courier_ref,
            idempotency_key=key, arrived_by=actor,
        )
    except IntegrityError as exc:
        raise ValidationError("Pickup arrival conflicts with existing evidence.") from exc
    return attempt, True


@transaction.atomic
def record_courier_receipt(*, actor, pickup_attempt_reference, idempotency_key):
    """Confirm receipt only after exact Store handover for the same Shipment and Courier."""
    courier_ref = _authenticated_courier_ref(actor)
    key = (idempotency_key or "").strip()
    if not key or len(key) > 128:
        raise ValidationError({"idempotency_key": "A valid idempotency key is required."})
    hint = PickupAttempt.objects.filter(reference=pickup_attempt_reference).values(
        "pk", "assignment_id", "shipment_id"
    ).first()
    if hint is None:
        raise ValidationError("Unknown Pickup attempt.")
    assignment_hint = MissionAssignment.objects.filter(pk=hint["assignment_id"]).values("reference").first()
    if assignment_hint is None:
        raise ValidationError("Pickup Assignment no longer exists.")
    _mission, assignment, shipments = _lock_assignment(
        assignment_hint["reference"], courier_ref,
        shipment_ids=[hint["shipment_id"]], allow_closing=True,
    )
    shipment = shipments[hint["shipment_id"]]
    attempt = PickupAttempt.objects.select_for_update().get(pk=hint["pk"])
    if attempt.assignment_id != assignment.pk or attempt.shipment_id != shipment.pk or attempt.courier_principal_ref != courier_ref:
        raise ValidationError("Pickup attempt does not belong to the authenticated Courier.")

    replay = CourierReceipt.objects.select_for_update().filter(idempotency_key=key).first()
    if replay:
        if replay.pickup_attempt_id == attempt.pk and replay.received_by_id == actor.pk:
            custody = ShipmentCustody.objects.filter(courier_receipt=replay).first()
            if custody is None:
                raise ValidationError("Receipt exists without its required Custody confirmation.")
            return replay, custody, False
        raise ValidationError("Receipt idempotency key was reused with conflicting inputs.")
    if CourierReceipt.objects.filter(pickup_attempt=attempt).exists():
        raise ValidationError("This Pickup attempt already has a Courier receipt.")
    if ShipmentCustody.objects.filter(shipment=shipment).exists():
        raise ValidationError("Shipment already has confirmed Courier custody.")
    assert_shipment_not_revoked(shipment)

    try:
        store_id = int(shipment.source_store_ref)
        authorization_id = int(shipment.source_authorization_ref)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Shipment source references cannot identify the Store authorization.") from exc
    handover = StorePackageHandover.objects.select_for_update().filter(
        store_id=store_id, fulfillment_authorization_id=authorization_id,
        shipment_ref=str(shipment.reference), pickup_attempt_ref=str(attempt.reference),
        courier_principal_ref=courier_ref,
    ).first()
    if handover is None:
        raise ValidationError("Exact Store handover evidence is missing for this Shipment, Pickup attempt and Courier.")
    if (
        str(handover.fulfillment_authorization.vendor_order_id) != shipment.source_vendor_order_ref
        or handover.fulfillment_authorization.generation != shipment.source_generation
    ):
        raise ValidationError("Store handover does not match the Shipment authorization generation.")

    receipt = CourierReceipt.objects.create(
        pickup_attempt=attempt, store_handover_ref=str(handover.pk),
        received_by=actor, idempotency_key=key,
    )
    custody = ShipmentCustody.objects.create(
        shipment=shipment, pickup_attempt=attempt, courier_receipt=receipt,
        assignment=assignment, courier_principal_ref=courier_ref,
        store_handover_ref=str(handover.pk),
    )
    return receipt, custody, True


@transaction.atomic
def record_courier_reconciliation_attestation(
    *, actor, pickup_attempt_reference, outcome, idempotency_key, reason,
):
    """Capture the assigned Courier's immutable statement after revocation reconciliation."""
    courier_ref = _authenticated_courier_ref(actor)
    key = (idempotency_key or "").strip()
    reason = (reason or "").strip()
    if not key or len(key) > 128 or not reason or len(reason) > 1000:
        raise ValidationError("A valid idempotency key and a 1-1000 character reason are required.")
    if outcome not in CourierPickupReconciliationAttestation.Outcome.values:
        raise ValidationError("Unknown Courier reconciliation outcome.")
    hint = PickupAttempt.objects.filter(reference=pickup_attempt_reference).values(
        "pk", "assignment_id", "shipment_id"
    ).first()
    if hint is None:
        raise ValidationError("Unknown Pickup attempt.")
    assignment_hint = MissionAssignment.objects.filter(pk=hint["assignment_id"]).values("reference").first()
    if assignment_hint is None:
        raise ValidationError("Pickup Assignment no longer exists.")
    _mission, assignment, shipments = _lock_assignment(
        assignment_hint["reference"], courier_ref,
        shipment_ids=[hint["shipment_id"]], allow_closing=True,
        allow_reconciliation=True,
    )
    shipment = shipments[hint["shipment_id"]]
    attempt = PickupAttempt.objects.select_for_update().filter(pk=hint["pk"]).first()
    if attempt is None or attempt.assignment_id != assignment.pk or attempt.shipment_id != shipment.pk:
        raise ValidationError("The exact assigned Mission and Pickup attempt must remain available.")
    if attempt.courier_principal_ref != courier_ref:
        raise ValidationError("Only the exact assigned Courier may attest this Pickup attempt.")

    from logistics.integrations.models import OrdersFulfillmentInboxEvent
    event_exists = OrdersFulfillmentInboxEvent.objects.filter(
        authorization_ref=shipment.source_authorization_uuid_ref,
        vendor_order_ref=shipment.source_vendor_order_ref,
        generation=shipment.source_generation,
        event_type="authorization.revoked",
        status=OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED,
        last_error_code="REVOCATION_AFTER_PICKUP_ARRIVAL",
        shipment_reference=shipment.reference,
    ).exists()
    if not event_exists:
        raise ValidationError("No matching revoked Pickup reconciliation event exists.")
    if CourierReceipt.objects.filter(pickup_attempt=attempt).exists() or ShipmentCustody.objects.filter(shipment=shipment).exists():
        raise ValidationError("Receipt or confirmed Custody already exists.")

    replay = CourierPickupReconciliationAttestation.objects.select_for_update().filter(idempotency_key=key).first()
    if replay:
        if (
            replay.pickup_attempt_id == attempt.pk and replay.attested_by_id == actor.pk
            and replay.outcome == outcome and replay.reason == reason
        ):
            return replay, False
        raise ValidationError("Courier reconciliation idempotency key conflicts with prior evidence.")
    existing = CourierPickupReconciliationAttestation.objects.select_for_update().filter(
        pickup_attempt=attempt
    ).first()
    if existing:
        if existing.attested_by_id == actor.pk and existing.outcome == outcome and existing.reason == reason:
            return existing, False
        raise ValidationError("This Pickup attempt already has a different Courier attestation.")

    attestation = CourierPickupReconciliationAttestation.objects.create(
        pickup_attempt=attempt, courier_principal_ref=courier_ref,
        outcome=outcome, attested_by=actor, idempotency_key=key, reason=reason,
    )
    return attestation, True
