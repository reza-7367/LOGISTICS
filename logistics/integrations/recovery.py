"""Restricted, evidence-based Operations recovery for Orders revocation."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from logistics.integrations.models import OrdersFulfillmentInboxEvent
from logistics.missions.assignment_services import (
    _close_assignment_with_locked_scope,
    _lock_assignment_scope_for_assignment,
)
from logistics.missions.dispatch_models import MissionAssignment, authorized_assignment_reconciliation
from logistics.missions.models import Mission
from logistics.operations.models import LogisticsOperationsMembership, LogisticsOperationsRecoveryAudit
from logistics.operations.services import can_close_assignment
from logistics.pickup.models import (
    CourierPickupReconciliationAttestation, CourierReceipt, PickupAttempt, ShipmentCustody,
)
from logistics.shipments.models import Shipment
from stores.models import StorePackageHandover, StorePackageNonHandoverAttestation


def _lock_recovery_inbox_set(*, event_ids):
    """Acquire a complete recovery Inbox set in one deterministic PK order."""
    if not event_ids:
        return []
    return list(
        OrdersFulfillmentInboxEvent.objects.select_for_update()
        .filter(pk__in=set(event_ids))
        .order_by("pk")
    )


def _build_assignment_evidence_manifest(*, assignment, manifest_ids):
    """Capture every manifest Shipment and every PickupAttempt's immutable evidence refs."""
    attempts = list(
        PickupAttempt.objects.select_for_update(of=("self",))
        .filter(assignment=assignment, shipment_id__in=manifest_ids)
        .select_related("shipment")
        .order_by("shipment_id", "pk")
    )
    by_shipment = {}
    for attempt in attempts:
        shipment = attempt.shipment
        try:
            store_pk = int(shipment.source_store_ref)
            authorization_pk = int(shipment.source_authorization_ref)
        except (TypeError, ValueError):
            store_pk = authorization_pk = None

        store_nonhandover = None
        store_handover = None
        if store_pk is not None and authorization_pk is not None:
            store_nonhandover = StorePackageNonHandoverAttestation.objects.select_for_update().filter(
                store_id=store_pk,
                fulfillment_authorization_id=authorization_pk,
                shipment_ref=str(shipment.reference),
                pickup_attempt_ref=str(attempt.reference),
                courier_principal_ref=attempt.courier_principal_ref,
            ).first()
            store_handover = StorePackageHandover.objects.select_for_update().filter(
                store_id=store_pk,
                fulfillment_authorization_id=authorization_pk,
                shipment_ref=str(shipment.reference),
                pickup_attempt_ref=str(attempt.reference),
                courier_principal_ref=attempt.courier_principal_ref,
            ).first()
        courier_evidence = CourierPickupReconciliationAttestation.objects.select_for_update().filter(
            pickup_attempt=attempt,
            courier_principal_ref=attempt.courier_principal_ref,
            attested_by_id=attempt.courier_principal_ref,
        ).first()
        by_shipment.setdefault(shipment.pk, []).append({
            "pickup_attempt_reference": str(attempt.reference),
            "courier_principal_ref": attempt.courier_principal_ref,
            "store_nonhandover_attestation_id": str(store_nonhandover.pk) if store_nonhandover else None,
            "store_handover_id": str(store_handover.pk) if store_handover else None,
            "courier_attestation_id": str(courier_evidence.pk) if courier_evidence else None,
            "courier_outcome": courier_evidence.outcome if courier_evidence else None,
        })

    manifest_items = list(
        assignment.manifest_revision.items.select_related("shipment")
        .filter(shipment_id__in=manifest_ids)
        .order_by("position")
    )
    return {
        "schema": "pinmarket.logistics.assignment-recovery-evidence/v1",
        "assignment_reference": str(assignment.reference),
        "manifest_revision_id": assignment.manifest_revision_id,
        "items": [
            {
                "position": item.position,
                "shipment_reference": str(item.shipment.reference),
                "pickup_attempts": by_shipment.get(item.shipment_id, []),
            }
            for item in manifest_items
        ],
    }


def _resolve_sibling_revocation_events(
    *, current_event, assignment, actor, actor_role, reason, evidence_manifest,
    locked_event_ids,
):
    """Resolve only eligible sibling revocation events covered by the same closed manifest."""
    shipment_refs = [item["shipment_reference"] for item in evidence_manifest["items"]]
    shipment_by_ref = {
        str(shipment.reference): shipment
        for shipment in Shipment.objects.filter(reference__in=shipment_refs)
    }
    siblings = OrdersFulfillmentInboxEvent.objects.filter(
        pk__in=locked_event_ids,
        shipment_reference__in=shipment_refs,
        status=OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED,
        event_type="authorization.revoked",
        last_error_code__in=(
            "REVOCATION_AFTER_ASSIGNMENT", "REVOCATION_AFTER_PICKUP_ARRIVAL",
        ),
    ).exclude(pk=current_event.pk).order_by("received_at", "pk")

    for sibling in siblings:
        shipment = shipment_by_ref.get(str(sibling.shipment_reference))
        if shipment is None or (
            shipment.source_authorization_uuid_ref != sibling.authorization_ref
            or shipment.source_generation != sibling.generation
            or shipment.source_vendor_order_ref != sibling.vendor_order_ref
            or shipment.source_snapshot_sha256 != sibling.source_snapshot_sha256
            or shipment.source_snapshot.get("schema", "") != sibling.source_snapshot_schema
        ):
            continue
        if LogisticsOperationsRecoveryAudit.objects.filter(inbox_event=sibling).exists():
            continue

        item = next(
            (entry for entry in evidence_manifest["items"]
             if entry["shipment_reference"] == str(shipment.reference)),
            None,
        )
        if item is None:
            continue
        attempt_rows = item["pickup_attempts"]
        if sibling.last_error_code == "REVOCATION_AFTER_ASSIGNMENT":
            if attempt_rows:
                continue
        elif sibling.last_error_code == "REVOCATION_AFTER_PICKUP_ARRIVAL":
            if len(attempt_rows) != 1:
                continue
            arrival_evidence = attempt_rows[0]
            if (
                not arrival_evidence.get("store_nonhandover_attestation_id")
                or not arrival_evidence.get("courier_attestation_id")
                or arrival_evidence.get("courier_outcome") != CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED
                or arrival_evidence.get("store_handover_id")
            ):
                continue
        first_attempt = attempt_rows[0] if len(attempt_rows) == 1 else {}
        LogisticsOperationsRecoveryAudit.objects.create(
            inbox_event=sibling,
            actor=actor,
            actor_role=actor_role,
            action_code="REVOCATION_SIBLING_RESOLVED_BY_MANIFEST_CLOSE",
            outcome="SIBLING_EVENT_RESOLVED_AFTER_FULL_MANIFEST_NON_HANDOVER",
            assignment_reference=assignment.reference,
            mission_reference=assignment.mission.reference,
            shipment_reference=shipment.reference,
            pickup_attempt_reference=first_attempt.get("pickup_attempt_reference"),
            store_evidence_reference=first_attempt.get("store_nonhandover_attestation_id") or "",
            courier_evidence_reference=first_attempt.get("courier_attestation_id") or "",
            evidence_manifest=evidence_manifest,
            reason=reason,
        )
        sibling.status = OrdersFulfillmentInboxEvent.Status.PROCESSED
        sibling.processed_at = timezone.now()
        sibling.last_error_code = ""
        sibling.result_code = "RECOVERED_SIBLING_EVENT_AFTER_FULL_MANIFEST_CLOSE"
        sibling.lease_token = None
        sibling.lease_expires_at = None
        sibling.save(update_fields=[
            "status", "processed_at", "last_error_code", "result_code",
            "lease_token", "lease_expires_at",
        ])


@transaction.atomic
def recover_pre_pickup_revocation(*, event_id, actor, reason):
    """Resolve only exact revocation events with sufficient bilateral physical evidence."""
    if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 1000:
        raise ValidationError("A non-empty Operations reason of at most 1000 characters is required.")

    event_hint = OrdersFulfillmentInboxEvent.objects.filter(event_id=event_id).first()
    if event_hint is None:
        raise ValidationError("Unknown Orders fulfillment Inbox event.")
    existing_audit = LogisticsOperationsRecoveryAudit.objects.filter(inbox_event_id=event_hint.pk).first()
    if existing_audit is not None:
        return existing_audit, False

    eligible_errors = {"REVOCATION_AFTER_ASSIGNMENT", "REVOCATION_AFTER_PICKUP_ARRIVAL"}
    if (
        event_hint.status != OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED
        or event_hint.event_type != "authorization.revoked"
        or event_hint.last_error_code not in eligible_errors
        or event_hint.shipment_reference is None
    ):
        raise ValidationError("Inbox event is not eligible for this physical reconciliation path.")

    # Inbox stores the public Shipment reference, while the manifest relation
    # filters by the internal Shipment primary key. Resolve the immutable
    # reference during preflight; acquire the actual Shipment row lock only
    # after the complete Inbox lock set, preserving the global lock order.
    shipment_hint = Shipment.objects.filter(
        reference=event_hint.shipment_reference
    ).values("pk").first()
    if shipment_hint is None:
        raise ValidationError("The revoked Shipment reference is unknown.")

    assignment_hints = list(MissionAssignment.objects.filter(
        manifest_revision__items__shipment_id=shipment_hint["pk"],
        status__in=(
            MissionAssignment.Status.ACCEPTED, MissionAssignment.Status.ACTIVE,
            MissionAssignment.Status.CLOSING, MissionAssignment.Status.RECONCILIATION_REQUIRED,
        ),
    ).values_list("pk", "mission_id").distinct())
    if len(assignment_hints) != 1:
        raise ValidationError("Exactly one active Assignment for the revoked Shipment is required.")

    assignment_hint_id, mission_hint_id = assignment_hints[0]
    manifest_reference_hints = list(
        MissionAssignment.objects.filter(pk=assignment_hint_id)
        .values_list("manifest_revision__items__shipment_reference", flat=True)
        .distinct()
    )
    manifest_revision_hint = MissionAssignment.objects.filter(
        pk=assignment_hint_id
    ).values_list("manifest_revision_id", flat=True).first()
    candidate_qs = OrdersFulfillmentInboxEvent.objects.filter(
        Q(pk=event_hint.pk)
        | Q(
            shipment_reference__in=manifest_reference_hints,
            status=OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED,
            event_type="authorization.revoked",
            last_error_code__in=(
                "REVOCATION_AFTER_ASSIGNMENT", "REVOCATION_AFTER_PICKUP_ARRIVAL",
            ),
        )
    )
    candidate_event_ids = list(candidate_qs.values_list("pk", flat=True))
    locked_events = _lock_recovery_inbox_set(event_ids=candidate_event_ids)
    locked_event_ids = tuple(row.pk for row in locked_events)
    event = next((row for row in locked_events if row.pk == event_hint.pk), None)
    if event is None:
        raise ValidationError("The triggering Inbox event could not be locked.")
    if (
        event.status != OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED
        or event.event_type != "authorization.revoked"
        or event.last_error_code not in eligible_errors
        or event.shipment_reference is None
    ):
        raise ValidationError("Inbox event changed before the recovery lock set was acquired.")

    mission, assignment, locked_shipments, manifest_ids = _lock_assignment_scope_for_assignment(
        assignment_pk=assignment_hint_id,
        expected_mission_id=mission_hint_id,
        expected_manifest_revision_id=manifest_revision_hint,
        expected_shipment_id=shipment_hint["pk"],
    )
    shipment_by_id = {row.pk: row for row in locked_shipments}
    shipment = shipment_by_id[shipment_hint["pk"]]

    if (
        shipment.reference != event.shipment_reference
        or shipment.source_authorization_uuid_ref != event.authorization_ref
        or shipment.source_generation != event.generation
        or shipment.source_vendor_order_ref != event.vendor_order_ref
    ):
        raise ValidationError("Inbox event and locked Shipment source identity do not match.")

    active_statuses = (
        MissionAssignment.Status.ACCEPTED, MissionAssignment.Status.ACTIVE,
        MissionAssignment.Status.CLOSING, MissionAssignment.Status.RECONCILIATION_REQUIRED,
    )
    if (
        assignment.status not in active_statuses
        or mission.state != Mission.State.ASSIGNED
        or assignment.mission_id != mission.pk
    ):
        raise ValidationError("The exact Assignment Mission must remain operational.")

    membership = LogisticsOperationsMembership.objects.select_for_update().filter(
        user_id=getattr(actor, "pk", None), is_active=True,
    ).first()
    if membership is None or not can_close_assignment(actor=actor, assignment=assignment):
        raise ValidationError("Active Logistics Admin or Dispatch Supervisor approval is required.")

    manifest_ids_in_position_order = list(
        assignment.manifest_revision.items.order_by("position").values_list("shipment_id", flat=True)
    )
    if (
        not manifest_ids_in_position_order
        or shipment.pk not in manifest_ids_in_position_order
        or sorted(set(manifest_ids_in_position_order)) != manifest_ids
    ):
        raise ValidationError("Revoked Shipment is not part of the exact locked Assignment manifest.")

    manifest_attempts = list(PickupAttempt.objects.select_for_update(of=("self",)).filter(
        assignment=assignment, shipment_id__in=manifest_ids,
    ).select_related("shipment").order_by("shipment_id", "pk"))
    attempts = [row for row in manifest_attempts if row.shipment_id == shipment.pk]
    store_evidence_ref = ""
    courier_evidence_ref = ""
    attempt_reference = None

    if event.last_error_code == "REVOCATION_AFTER_ASSIGNMENT":
        if attempts:
            raise ValidationError("Pickup evidence exists; the event stage does not match the physical record.")
        action_code = "REVOCATION_PRE_PICKUP_CLOSE"
        result_code = "RECOVERED_PRE_PICKUP_ASSIGNMENT_CLOSED"
        outcome = "ASSIGNMENT_AND_MISSION_CLOSED"

    else:
        if len(attempts) != 1:
            raise ValidationError("Exactly one Pickup attempt for this Shipment is required.")
        attempt = attempts[0]
        attempt_reference = attempt.reference
        courier_evidence = CourierPickupReconciliationAttestation.objects.select_for_update().filter(
            pickup_attempt=attempt,
            courier_principal_ref=attempt.courier_principal_ref,
            attested_by_id=attempt.courier_principal_ref,
        ).first()
        if courier_evidence is None:
            raise ValidationError("Assigned Courier's immutable physical-outcome attestation is missing.")
        courier_evidence_ref = str(courier_evidence.pk)

        try:
            store_pk = int(shipment.source_store_ref)
            authorization_pk = int(shipment.source_authorization_ref)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Shipment does not carry valid Store and authorization references.") from exc

        store_nonhandover = StorePackageNonHandoverAttestation.objects.select_for_update().filter(
            store_id=store_pk, fulfillment_authorization_id=authorization_pk,
            shipment_ref=str(shipment.reference), pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=attempt.courier_principal_ref,
        ).first()
        store_handover = StorePackageHandover.objects.filter(
            store_id=store_pk, fulfillment_authorization_id=authorization_pk,
            shipment_ref=str(shipment.reference), pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=attempt.courier_principal_ref,
        ).select_related("fulfillment_authorization").select_for_update(of=("self",)).first()

        if (
            store_nonhandover is not None
            and courier_evidence.outcome == CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED
            and store_handover is None
        ):
            store_evidence_ref = str(store_nonhandover.pk)
            action_code = "REVOCATION_BILATERAL_NON_HANDOVER_CLOSE"
            result_code = "RECOVERED_NO_HANDOVER_CONFIRMED"
            outcome = "ASSIGNMENT_AND_MISSION_CLOSED_AFTER_BILATERAL_NON_HANDOVER"
        elif (
            store_handover is not None
            and store_nonhandover is None
            and courier_evidence.outcome == CourierPickupReconciliationAttestation.Outcome.RECEIVED
        ):
            if (
                store_handover.fulfillment_authorization.generation != shipment.source_generation
                or str(store_handover.fulfillment_authorization.vendor_order_id) != shipment.source_vendor_order_ref
            ):
                raise ValidationError("Store handover does not match the exact Shipment authorization generation.")
            if CourierReceipt.objects.filter(pickup_attempt=attempt).exists() or ShipmentCustody.objects.filter(
                shipment=shipment
            ).exists():
                raise ValidationError("Receipt or Custody already exists; conflicting recovery is prohibited.")
            receipt = CourierReceipt.objects.create(
                pickup_attempt=attempt,
                store_handover_ref=str(store_handover.pk),
                received_by=courier_evidence.attested_by,
                idempotency_key=f"reconciled-receipt:{attempt.reference}",
            )
            ShipmentCustody.objects.create(
                shipment=shipment, pickup_attempt=attempt, courier_receipt=receipt,
                assignment=assignment, courier_principal_ref=attempt.courier_principal_ref,
                store_handover_ref=str(store_handover.pk),
            )
            with authorized_assignment_reconciliation():
                if assignment.status != MissionAssignment.Status.CLOSING:
                    assignment.status = MissionAssignment.Status.CLOSING
                    assignment.save(update_fields=["status"])
            store_evidence_ref = str(store_handover.pk)
            action_code = "REVOCATION_BILATERAL_HANDOVER_CUSTODY"
            result_code = "RECOVERED_COURIER_CUSTODY_CONFIRMED"
            outcome = "COURIER_CUSTODY_CONFIRMED_AND_OPERATIONAL_RESPONSIBILITY_PRESERVED"
        else:
            raise ValidationError(
                "Store and Courier evidence is missing or contradictory; keep RECONCILIATION_REQUIRED."
            )

    if result_code in {"RECOVERED_PRE_PICKUP_ASSIGNMENT_CLOSED", "RECOVERED_NO_HANDOVER_CONFIRMED"}:
        closed_assignment, changed = _close_assignment_with_locked_scope(
            mission=mission, assignment=assignment, shipment_ids=manifest_ids, actor=actor,
        )
        if not changed or closed_assignment.status != MissionAssignment.Status.CLOSED:
            raise ValidationError("The full Assignment manifest is not proven to be pre-pickup.")
        mission.refresh_from_db()
        if mission.state != Mission.State.ASSIGNED:
            raise ValidationError("Mission changed during pre-pickup recovery.")
        mission.state = Mission.State.CLOSED
        mission.save(update_fields=["state"])

    evidence_manifest = _build_assignment_evidence_manifest(
        assignment=assignment, manifest_ids=manifest_ids,
    )

    audit = LogisticsOperationsRecoveryAudit.objects.create(
        inbox_event=event, actor=actor, actor_role=membership.role,
        action_code=action_code, outcome=outcome,
        assignment_reference=assignment.reference,
        mission_reference=mission.reference,
        shipment_reference=shipment.reference,
        pickup_attempt_reference=attempt_reference,
        store_evidence_reference=store_evidence_ref,
        courier_evidence_reference=courier_evidence_ref,
        evidence_manifest=evidence_manifest,
        reason=reason.strip(),
    )
    event.status = OrdersFulfillmentInboxEvent.Status.PROCESSED
    event.processed_at = timezone.now()
    event.last_error_code = ""
    event.result_code = result_code
    event.lease_token = None
    event.lease_expires_at = None
    event.save(update_fields=[
        "status", "processed_at", "last_error_code", "result_code",
        "lease_token", "lease_expires_at",
    ])
    if result_code in {"RECOVERED_PRE_PICKUP_ASSIGNMENT_CLOSED", "RECOVERED_NO_HANDOVER_CONFIRMED"}:
        _resolve_sibling_revocation_events(
            current_event=event, assignment=assignment, actor=actor,
            actor_role=membership.role, reason=reason.strip(),
            evidence_manifest=evidence_manifest,
            locked_event_ids=locked_event_ids,
        )
    return audit, True
