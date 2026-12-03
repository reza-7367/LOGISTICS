"""MissionAssignment lifecycle services with Shipment-first locking."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import OuterRef, Subquery

from logistics.missions.dispatch_models import MissionAssignment, authorized_assignment_closure
from logistics.missions.models import Mission, MissionManifestItem
from logistics.operations.services import can_close_assignment
from logistics.pickup.handoff_models import CourierCustodyTransfer
from logistics.pickup.models import (
    CourierPickupReconciliationAttestation, PickupAttempt, ShipmentCustody,
)
from logistics.shipments.models import Shipment
from stores.models import StorePackageHandover, StorePackageNonHandoverAttestation


def _lock_assignment_scope_for_assignment(
    *,
    assignment_pk=None,
    assignment_reference=None,
    expected_mission_id=None,
    expected_manifest_revision_id=None,
    expected_shipment_id=None,
):
    """Acquire and validate the canonical full-manifest Shipment-first lock scope."""
    if assignment_pk is None and assignment_reference is None:
        raise ValidationError("An Assignment identity is required.")
    hint_qs = MissionAssignment.objects.all()
    hint_qs = hint_qs.filter(pk=assignment_pk) if assignment_pk is not None else hint_qs.filter(
        reference=assignment_reference
    )
    hint = hint_qs.values("pk", "mission_id", "manifest_revision_id").first()
    if hint is None:
        raise ValidationError("Unknown Mission Assignment.")
    if (
        expected_mission_id is not None and hint["mission_id"] != expected_mission_id
    ) or (
        expected_manifest_revision_id is not None
        and hint["manifest_revision_id"] != expected_manifest_revision_id
    ):
        raise ValidationError("Assignment identity changed during recovery preflight.")

    shipment_ids = sorted(set(MissionManifestItem.objects.filter(
        manifest_revision_id=hint["manifest_revision_id"]
    ).values_list("shipment_id", flat=True)))
    if not shipment_ids:
        raise ValidationError("Assignment manifest is empty.")
    locked_shipments = list(
        Shipment.objects.select_for_update().filter(pk__in=shipment_ids).order_by("pk")
    )
    locked_ids = [row.pk for row in locked_shipments]
    if locked_ids != shipment_ids:
        raise ValidationError("Assignment manifest contains an unavailable Shipment.")
    if expected_shipment_id is not None and expected_shipment_id not in locked_ids:
        raise ValidationError("Triggering Shipment is absent from the locked Assignment manifest.")

    mission = Mission.objects.select_for_update().filter(pk=hint["mission_id"]).first()
    if mission is None:
        raise ValidationError("Assignment Mission no longer exists.")
    assignment = MissionAssignment.objects.select_for_update().filter(
        pk=hint["pk"], mission_id=hint["mission_id"]
    ).first()
    if assignment is None:
        raise ValidationError("Assignment Mission no longer exists.")
    if assignment.manifest_revision_id != hint["manifest_revision_id"]:
        raise ValidationError("Assignment manifest changed while acquiring its locks.")

    manifest = assignment.manifest_revision
    current_ids = sorted(set(MissionManifestItem.objects.filter(
        manifest_revision_id=manifest.pk
    ).values_list("shipment_id", flat=True)))
    if (
        manifest.mission_id != mission.pk
        or not manifest.is_sealed
        or current_ids != locked_ids
    ):
        raise ValidationError("Assignment does not reference the exact sealed manifest that was locked.")
    return mission, assignment, locked_shipments, locked_ids


def _lock_assignment_scope(*, assignment_reference):
    """Compatibility adapter preserving the historical three-value return shape."""
    mission, assignment, _shipments, shipment_ids = _lock_assignment_scope_for_assignment(
        assignment_reference=assignment_reference
    )
    return mission, assignment, shipment_ids

@transaction.atomic
def close_assignment_before_pickup(*, assignment_reference, actor):
    """Public closure entry point; acquire the canonical aggregate scope exactly once."""
    mission, assignment, _shipments, shipment_ids = _lock_assignment_scope_for_assignment(
        assignment_reference=assignment_reference
    )
    return _close_assignment_with_locked_scope(
        mission=mission, assignment=assignment, shipment_ids=shipment_ids, actor=actor,
    )


def _close_assignment_with_locked_scope(*, mission, assignment, shipment_ids, actor):
    """Close using an already-held canonical scope; never reacquire aggregate locks."""
    if assignment.status == MissionAssignment.Status.CLOSED:
        return assignment, False
    if assignment.status not in {
        MissionAssignment.Status.ACCEPTED,
        MissionAssignment.Status.ACTIVE,
        MissionAssignment.Status.CLOSING,
        MissionAssignment.Status.RECONCILIATION_REQUIRED,
    }:
        raise ValidationError("Assignment is not eligible for closure.")

    if not can_close_assignment(actor=actor, assignment=assignment):
        raise ValidationError("Logistics Admin or Dispatch Supervisor approval is required.")

    latest_receiver = CourierCustodyTransfer.objects.filter(
        shipment_id=OuterRef("shipment_id")
    ).order_by("-sequence", "-pk").values("receiving_assignment_id")[:1]
    root_rows = list(
        ShipmentCustody.objects.filter(shipment_id__in=shipment_ids)
        .annotate(latest_receiver_assignment_id=Subquery(latest_receiver))
        .values("shipment_id", "assignment_id", "latest_receiver_assignment_id")
    )
    root_assignment_by_shipment = {
        row["shipment_id"]: row["assignment_id"] for row in root_rows
    }
    current_assignment_by_shipment = {
        row["shipment_id"]: (
            row["latest_receiver_assignment_id"]
            if row["latest_receiver_assignment_id"] is not None
            else row["assignment_id"]
        )
        for row in root_rows
    }
    current_custody_shipment_ids = {
        shipment_id
        for shipment_id, current_assignment_id in current_assignment_by_shipment.items()
        if current_assignment_id == assignment.pk
    }

    # A root holder or intermediate receiver has safely relinquished this Shipment
    # only when an immutable Transfer names this Assignment as releasing party and
    # a later/current lineage position proves another Assignment now holds Custody.
    released_by_assignment = set(
        CourierCustodyTransfer.objects.filter(
            shipment_id__in=shipment_ids,
            releasing_assignment_id=assignment.pk,
        ).values_list("shipment_id", flat=True)
    )
    released_custody_shipment_ids = {
        shipment_id
        for shipment_id, root_assignment_id in root_assignment_by_shipment.items()
        if (
            current_assignment_by_shipment.get(shipment_id) != assignment.pk
            and (
                root_assignment_id == assignment.pk
                or shipment_id in released_by_assignment
            )
        )
    }

    if current_custody_shipment_ids:
        if assignment.status != MissionAssignment.Status.CLOSING:
            assignment.status = MissionAssignment.Status.CLOSING
            assignment.save(update_fields=["status"])
        return assignment, False

    attempts = list(
        PickupAttempt.objects.filter(
            assignment=assignment,
            shipment_id__in=shipment_ids,
        ).exclude(
            shipment_id__in=released_custody_shipment_ids
        ).select_related("shipment").order_by("shipment_id", "pk")
    )

    # Arrival is cleared only by matching immutable statements from both sides:
    # Store says NOT handed over, assigned Courier says NOT received, and no
    # positive Store handover exists for that exact attempt.
    unresolved_attempts = []
    for attempt in attempts:
        try:
            authorization_pk = int(attempt.shipment.source_authorization_ref)
            store_pk = int(attempt.shipment.source_store_ref)
        except (TypeError, ValueError):
            unresolved_attempts.append(attempt.pk)
            continue
        store_evidence = StorePackageNonHandoverAttestation.objects.filter(
            store_id=store_pk, fulfillment_authorization_id=authorization_pk,
            shipment_ref=str(attempt.shipment.reference),
            pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=attempt.courier_principal_ref,
        ).first()
        courier_evidence = CourierPickupReconciliationAttestation.objects.filter(
            pickup_attempt=attempt,
            courier_principal_ref=attempt.courier_principal_ref,
            attested_by_id=attempt.courier_principal_ref,
            outcome=CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
        ).first()
        positive_handover = StorePackageHandover.objects.filter(
            store_id=store_pk, fulfillment_authorization_id=authorization_pk,
            shipment_ref=str(attempt.shipment.reference),
            pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=attempt.courier_principal_ref,
        ).exists()
        if store_evidence is None or courier_evidence is None or positive_handover:
            unresolved_attempts.append(attempt.pk)

    if unresolved_attempts:
        if assignment.status != MissionAssignment.Status.RECONCILIATION_REQUIRED:
            assignment.status = MissionAssignment.Status.RECONCILIATION_REQUIRED
            assignment.save(update_fields=["status"])
        return assignment, False

    with authorized_assignment_closure():
        assignment.status = MissionAssignment.Status.CLOSED
        assignment.save(update_fields=["status"])
    return assignment, True


@transaction.atomic
def request_assignment_closure(*, assignment_reference, actor):
    """Let only the assigned authenticated Courier request mission stop."""
    if (
        actor is None
        or not getattr(actor, "is_authenticated", False)
        or not getattr(actor, "is_active", False)
        or getattr(actor, "pk", None) is None
    ):
        raise ValidationError("Authenticated active Courier is required.")

    _mission, assignment, _shipment_ids = _lock_assignment_scope(
        assignment_reference=assignment_reference
    )
    if assignment.courier_principal_ref != str(actor.pk):
        raise ValidationError("Only the assigned Courier may request Assignment closure.")
    if assignment.status == MissionAssignment.Status.CLOSING:
        return assignment, False
    if assignment.status not in {
        MissionAssignment.Status.ACCEPTED,
        MissionAssignment.Status.ACTIVE,
    }:
        raise ValidationError("Assignment cannot accept a closure request in its current state.")

    assignment.status = MissionAssignment.Status.CLOSING
    assignment.save(update_fields=["status"])
    return assignment, True
