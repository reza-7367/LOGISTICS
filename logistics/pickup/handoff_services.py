"""Authenticated, Shipment-locked Courier-to-Courier Custody handoff."""
import hashlib
import json

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from logistics.missions.dispatch_models import MissionAssignment
from logistics.pickup.models import ShipmentCustody
from logistics.shipments.models import Shipment

from .handoff_models import CourierCustodyHandoff, CourierCustodyHandoffAssertion, CourierCustodyTransfer


def _actor_ref(actor):
    if actor is None or not getattr(actor, "is_authenticated", False) or not getattr(actor, "is_active", False) or getattr(actor, "pk", None) is None:
        raise ValidationError("Authenticated active Courier account is required.")
    return str(actor.pk)


def _manifest_contains(assignment, shipment):
    manifest = assignment.manifest_revision
    return (
        manifest.is_sealed
        and manifest.mission_id == assignment.mission_id
        and manifest.items.filter(shipment_id=shipment.pk, shipment_reference=shipment.reference,
                                  shipment_source_snapshot_sha256=shipment.source_snapshot_sha256).exists()
    )


def _current_lineage(shipment):
    root = ShipmentCustody.objects.select_for_update().select_related("assignment").filter(shipment=shipment).first()
    if root is None:
        raise ValidationError("Shipment has no confirmed initial Courier Custody.")
    # Lock only the transfer row. select_related() also joins the nullable
    # prior_transfer self-FK; PostgreSQL rejects FOR UPDATE on that nullable
    # side of the LEFT OUTER JOIN unless the lock target is explicitly scoped.
    latest = (
        CourierCustodyTransfer.objects.select_for_update(of=("self",))
        .filter(shipment=shipment)
        .select_related("receiving_assignment")
        .order_by("-sequence", "-pk")
        .first()
    )
    if latest:
        return root, latest, latest.to_courier_principal_ref, latest.receiving_assignment
    return root, None, root.courier_principal_ref, root.assignment


def _eligible_assignment(assignment, shipment, courier_ref):
    if assignment.courier_principal_ref != courier_ref:
        raise ValidationError("Assignment does not belong to the authenticated/named receiving Courier.")
    if assignment.status not in {MissionAssignment.Status.ACCEPTED, MissionAssignment.Status.ACTIVE}:
        raise ValidationError("Receiving Courier needs a non-terminal accepted Assignment.")
    if not _manifest_contains(assignment, shipment):
        raise ValidationError("Receiving Assignment must contain this Shipment in its sealed manifest.")
    return assignment


@transaction.atomic
def initiate_courier_custody_handoff(*, actor, shipment_reference, receiving_assignment_reference, idempotency_key):
    actor_ref = _actor_ref(actor)
    key = (idempotency_key or "").strip()
    if not key or len(key) > 128:
        raise ValidationError("A valid handoff idempotency key is required.")
    shipment = Shipment.objects.select_for_update().filter(reference=shipment_reference).first()
    if shipment is None:
        raise ValidationError("Unknown Shipment.")

    replay = CourierCustodyHandoff.objects.select_for_update().filter(idempotency_key=key).first()
    if replay:
        if replay.shipment_id == shipment.pk and replay.initiated_by_id == actor.pk:
            return replay, False
        raise ValidationError("Handoff idempotency key was reused with conflicting inputs.")

    root, predecessor, current_ref, current_assignment = _current_lineage(shipment)
    if actor_ref != current_ref:
        raise ValidationError("Only the currently recognized Custody holder may initiate a handoff.")
    if current_assignment.status not in {MissionAssignment.Status.ACCEPTED, MissionAssignment.Status.ACTIVE}:
        raise ValidationError("Current holder's Assignment is not operational.")
    if not _manifest_contains(current_assignment, shipment):
        raise ValidationError("Current holder's Assignment manifest no longer proves this Shipment.")

    receiver_hint = MissionAssignment.objects.filter(reference=receiving_assignment_reference).values("pk").first()
    if receiver_hint is None:
        raise ValidationError("Unknown receiving Mission Assignment.")
    receiver = MissionAssignment.objects.select_for_update().select_related("manifest_revision").get(pk=receiver_hint["pk"])
    _eligible_assignment(receiver, shipment, receiver.courier_principal_ref)
    if receiver.courier_principal_ref == current_ref:
        raise ValidationError("A Courier cannot hand Custody to themselves.")

    try:
        handoff = CourierCustodyHandoff.objects.create(
            shipment=shipment, source_custody=root, predecessor_transfer=predecessor,
            source_assignment=current_assignment, receiving_assignment=receiver,
            releasing_courier_principal_ref=current_ref,
            receiving_courier_principal_ref=receiver.courier_principal_ref,
            initiated_by=actor, idempotency_key=key,
        )
    except IntegrityError as exc:
        raise ValidationError("Another unresolved handoff already exists for this Shipment.") from exc
    return handoff, True


def _complete_if_reconciled(handoff):
    assertions = {row.kind: row for row in handoff.assertions.select_for_update().all()}
    if set(assertions) != {CourierCustodyHandoffAssertion.Kind.RELEASE, CourierCustodyHandoffAssertion.Kind.RECEIPT}:
        return None
    release, receipt = assertions[CourierCustodyHandoffAssertion.Kind.RELEASE], assertions[CourierCustodyHandoffAssertion.Kind.RECEIPT]
    if (
        release.courier_principal_ref != handoff.releasing_courier_principal_ref
        or receipt.courier_principal_ref != handoff.receiving_courier_principal_ref
        or release.shipment_id != handoff.shipment_id
        or receipt.shipment_id != handoff.shipment_id
    ):
        handoff.status = CourierCustodyHandoff.Status.REVIEW_REQUIRED
        handoff.save(update_fields=["status"])
        return None

    assignment_ids = sorted({
        handoff.source_assignment_id,
        handoff.receiving_assignment_id,
    })
    locked_assignments = {
        assignment.pk: assignment
        for assignment in MissionAssignment.objects.select_for_update()
        .filter(pk__in=assignment_ids)
        .select_related("manifest_revision")
        .order_by("pk")
    }
    source_assignment = locked_assignments.get(handoff.source_assignment_id)
    receiving_assignment = locked_assignments.get(handoff.receiving_assignment_id)
    if source_assignment is None or receiving_assignment is None:
        raise ValidationError("Handoff Assignments no longer exist.")
    if source_assignment.status not in {
        MissionAssignment.Status.ACCEPTED,
        MissionAssignment.Status.ACTIVE,
        MissionAssignment.Status.CLOSING,
    }:
        raise ValidationError("Releasing Assignment is no longer eligible to complete this handoff.")
    if receiving_assignment.status not in {
        MissionAssignment.Status.ACCEPTED,
        MissionAssignment.Status.ACTIVE,
    }:
        raise ValidationError("Receiving Assignment is no longer eligible to receive Custody.")
    if not _manifest_contains(receiving_assignment, handoff.shipment):
        raise ValidationError("Receiving Assignment no longer contains this Shipment in its sealed manifest.")

    latest = (
        CourierCustodyTransfer.objects.select_for_update(of=("self",))
        .filter(shipment=handoff.shipment)
        .order_by("-sequence", "-pk")
        .first()
    )
    expected_predecessor_id = latest.pk if latest else None
    if expected_predecessor_id != (handoff.predecessor_transfer_id if handoff.predecessor_transfer_id else None):
        # REVIEW_REQUIRED is reserved for the explicit Operations Case-opening
        # command. This low-level assertion path must not create an unpaired
        # durable review state.
        raise ValidationError("Custody predecessor changed; Operations reconciliation is required.")

    sequence = (latest.sequence + 1) if latest else 1
    transfer = CourierCustodyTransfer.objects.create(
        shipment=handoff.shipment, handoff=handoff, sequence=sequence,
        prior_custody=handoff.source_custody if latest is None else None,
        prior_transfer=latest,
        from_courier_principal_ref=handoff.releasing_courier_principal_ref,
        to_courier_principal_ref=handoff.receiving_courier_principal_ref,
        releasing_assignment=source_assignment,
        receiving_assignment=receiving_assignment,
    )
    handoff.status = CourierCustodyHandoff.Status.COMPLETED
    handoff.completed_at = timezone.now()
    handoff.save(update_fields=["status", "completed_at"])
    return transfer


@transaction.atomic
def record_courier_custody_handoff_assertion(*, actor, handoff_reference, kind, idempotency_key):
    actor_ref = _actor_ref(actor)
    if kind not in CourierCustodyHandoffAssertion.Kind.values:
        raise ValidationError("Unknown Custody handoff assertion kind.")
    key = (idempotency_key or "").strip()
    if not key or len(key) > 128:
        raise ValidationError("A valid assertion idempotency key is required.")

    hint = CourierCustodyHandoff.objects.filter(reference=handoff_reference).values("pk", "shipment_id").first()
    if hint is None:
        raise ValidationError("Unknown Courier Custody handoff.")
    shipment = Shipment.objects.select_for_update().get(pk=hint["shipment_id"])
    handoff = CourierCustodyHandoff.objects.select_for_update().select_related(
        "source_assignment", "receiving_assignment", "source_custody"
    ).get(pk=hint["pk"])
    expected_ref = handoff.releasing_courier_principal_ref if kind == CourierCustodyHandoffAssertion.Kind.RELEASE else handoff.receiving_courier_principal_ref
    if actor_ref != expected_ref:
        raise ValidationError("Only the exact named Courier may submit this handoff assertion.")
    digest = hashlib.sha256(json.dumps({
        "handoff": str(handoff.reference), "shipment": str(shipment.reference),
        "kind": kind, "courier": actor_ref,
    }, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    replay = CourierCustodyHandoffAssertion.objects.select_for_update().filter(idempotency_key=key).first()
    if replay:
        if replay.handoff_id == handoff.pk and replay.kind == kind and replay.courier_principal_ref == actor_ref and replay.request_sha256 == digest:
            transfer = CourierCustodyTransfer.objects.filter(handoff=handoff).first()
            return replay, transfer, False
        raise ValidationError("Assertion idempotency key was reused with conflicting inputs.")

    # A committed assertion must remain replayable even after its second
    # counterpart completes the handoff. Check the immutable idempotency
    # record before enforcing the PENDING-only rule for new assertions.
    if handoff.status != CourierCustodyHandoff.Status.PENDING:
        raise ValidationError("Only a pending handoff accepts new assertions.")

    existing = CourierCustodyHandoffAssertion.objects.select_for_update().filter(handoff=handoff, kind=kind).first()
    if existing:
        if existing.courier_principal_ref == actor_ref and existing.request_sha256 == digest:
            transfer = CourierCustodyTransfer.objects.filter(handoff=handoff).first()
            return existing, transfer, False
        handoff.status = CourierCustodyHandoff.Status.REVIEW_REQUIRED
        handoff.save(update_fields=["status"])
        raise ValidationError("Conflicting assertion exists; handoff requires Operations review.")

    try:
        assertion = CourierCustodyHandoffAssertion.objects.create(
            handoff=handoff, shipment=shipment, kind=kind,
            courier_principal_ref=actor_ref, asserted_by=actor,
            idempotency_key=key, request_sha256=digest,
        )
    except IntegrityError as exc:
        raise ValidationError("Conflicting concurrent handoff assertion.") from exc
    transfer = _complete_if_reconciled(handoff)
    return assertion, transfer, True
