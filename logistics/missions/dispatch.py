"""Mission offer issuance and atomic whole-manifest acceptance."""
import hashlib
import json

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from logistics.eligibility.validation import validate_eligibility_snapshot
from logistics.eligibility.ports import EligibilityRequest
from logistics.shipments.models import Shipment
from logistics.integrations.revocation import assert_shipment_not_revoked
from .models import Mission, MissionManifestItem, MissionManifestRevision
from .dispatch_models import MissionOffer, MissionAssignment


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


@transaction.atomic
def issue_mission_offer(*, mission_reference, courier_principal_ref, idempotency_key, expires_at, eligibility_provider):
    key = (idempotency_key or "").strip()
    courier = (courier_principal_ref or "").strip()
    if not key or len(key) > 128 or not courier or len(courier) > 128:
        raise ValidationError("Valid offer idempotency key and Courier principal are required.")

    mission_hint = Mission.objects.filter(reference=mission_reference).values("pk").first()
    if mission_hint is None:
        raise ValidationError("Unknown Mission.")
    manifest_hint = MissionManifestRevision.objects.filter(
        mission_id=mission_hint["pk"]
    ).order_by("-revision").values("pk", "is_sealed").first()
    if manifest_hint is None or not manifest_hint["is_sealed"]:
        raise ValidationError("Mission has no sealed manifest.")
    hinted_shipment_ids = sorted(set(MissionManifestItem.objects.filter(
        manifest_revision_id=manifest_hint["pk"]
    ).values_list("shipment_id", flat=True)))
    if not hinted_shipment_ids:
        raise ValidationError("Mission manifest is empty.")

    locked_shipments = list(
        Shipment.objects.select_for_update()
        .filter(pk__in=hinted_shipment_ids)
        .order_by("pk")
    )
    if [shipment.pk for shipment in locked_shipments] != hinted_shipment_ids:
        raise ValidationError("Mission manifest contains an unavailable Shipment.")

    # Global domain lock order: Shipment(s) first, then Mission, then Offer.
    mission = Mission.objects.select_for_update().filter(pk=mission_hint["pk"]).first()
    if mission is None:
        raise ValidationError("Mission no longer exists.")
    manifest = mission.manifest_revisions.order_by("-revision").first()
    if manifest is None or manifest.pk != manifest_hint["pk"] or not manifest.is_sealed:
        raise ValidationError("Mission manifest changed while acquiring locks; retry offer issuance.")
    manifest_items = list(manifest.items.select_related("shipment").order_by("position"))
    if sorted(item.shipment_id for item in manifest_items) != hinted_shipment_ids:
        raise ValidationError("Mission manifest membership changed while acquiring locks.")

    existing = MissionOffer.objects.filter(idempotency_key=key).first()
    if existing:
        if (
            existing.mission_id != mission.pk
            or existing.manifest_revision_id != manifest.pk
            or existing.courier_principal_ref != courier
            or existing.expires_at != expires_at
        ):
            raise ValidationError("Offer idempotency key was reused with conflicting inputs.")
        return existing, False

    for shipment in locked_shipments:
        assert_shipment_not_revoked(shipment)
    if mission.state not in {Mission.State.PREPARED, Mission.State.OFFERED}:
        raise ValidationError("Mission is not open for offers.")
    if MissionAssignment.objects.filter(mission=mission).exists():
        raise ValidationError("Mission already has an accepted Assignment.")
    if timezone.is_naive(expires_at) or expires_at <= timezone.now():
        raise ValidationError("Offer expiry must be a future timezone-aware instant.")

    request = EligibilityRequest(
        str(mission.reference), str(manifest.reference), courier,
        tuple(str(item.shipment.reference) for item in manifest_items),
    )
    snapshot = eligibility_provider.assess(request)
    valid_until = validate_eligibility_snapshot(snapshot, request=request)
    if expires_at > valid_until:
        raise ValidationError("Offer expiry exceeds the source-backed eligibility validity window.")
    offer = MissionOffer.objects.create(
        mission=mission, manifest_revision=manifest, courier_principal_ref=courier,
        idempotency_key=key, eligibility_snapshot=snapshot,
        eligibility_sha256=_digest(snapshot), expires_at=expires_at,
    )
    if mission.state == Mission.State.PREPARED:
        mission.state = Mission.State.OFFERED
        mission.save(update_fields=["state"])
    return offer, True


@transaction.atomic
def accept_mission_offer(*, offer_reference, authenticated_courier_principal_ref, idempotency_key):
    key = (idempotency_key or "").strip()
    courier = (authenticated_courier_principal_ref or "").strip()
    if not key or len(key) > 128 or not courier:
        raise ValidationError("Authenticated Courier principal and acceptance key are required.")

    hint = MissionOffer.objects.filter(reference=offer_reference).values(
        "mission_id", "manifest_revision_id"
    ).first()
    if hint is None:
        raise ValidationError("Unknown Mission offer.")
    manifest_hint = MissionManifestRevision.objects.filter(
        pk=hint["manifest_revision_id"], mission_id=hint["mission_id"]
    ).values("pk", "is_sealed").first()
    if manifest_hint is None or not manifest_hint["is_sealed"]:
        raise ValidationError("Mission offer does not reference an available sealed manifest.")
    hinted_shipment_ids = sorted(set(MissionManifestItem.objects.filter(
        manifest_revision_id=manifest_hint["pk"]
    ).values_list("shipment_id", flat=True)))
    if not hinted_shipment_ids:
        raise ValidationError("Mission manifest is empty.")

    locked_shipments = list(
        Shipment.objects.select_for_update()
        .filter(pk__in=hinted_shipment_ids)
        .order_by("pk")
    )
    if [shipment.pk for shipment in locked_shipments] != hinted_shipment_ids:
        raise ValidationError("Mission manifest contains an unavailable Shipment.")

    # All Dispatch writers acquire Shipment(s) before Mission/Offer/Assignment.
    mission = Mission.objects.select_for_update().filter(pk=hint["mission_id"]).first()
    offer = MissionOffer.objects.select_for_update().filter(reference=offer_reference).first()
    if mission is None or offer is None or offer.mission_id != mission.pk:
        raise ValidationError("Mission offer changed or is no longer available.")
    if offer.manifest_revision_id != manifest_hint["pk"]:
        raise ValidationError("Mission offer manifest changed while acquiring locks.")

    semantic = {
        "offer_reference": str(offer.reference),
        "mission_reference": str(mission.reference),
        "manifest_reference": str(offer.manifest_revision.reference),
        "courier_principal_ref": courier,
    }
    semantic_hash = _digest(semantic)
    replay = MissionAssignment.objects.filter(idempotency_key=key).first()
    if replay:
        if replay.acceptance_sha256 != semantic_hash:
            raise ValidationError("Acceptance idempotency key was reused with conflicting inputs.")
        return replay, False

    if courier != offer.courier_principal_ref:
        raise ValidationError("Only the specifically offered Courier may accept this offer.")
    if offer.status != MissionOffer.Status.ISSUED:
        raise ValidationError("Mission offer is no longer open for acceptance.")
    if offer.expires_at <= timezone.now():
        raise ValidationError("Mission offer has expired.")
    if mission.state != Mission.State.OFFERED:
        raise ValidationError("Mission is not in the offered state.")
    latest = mission.manifest_revisions.order_by("-revision").first()
    if latest is None or latest.pk != offer.manifest_revision_id or not latest.is_sealed:
        raise ValidationError("Offer does not reference the current sealed manifest.")
    if sorted(set(latest.items.values_list("shipment_id", flat=True))) != hinted_shipment_ids:
        raise ValidationError("Mission manifest membership changed while acquiring locks.")
    for shipment in locked_shipments:
        assert_shipment_not_revoked(shipment)
    if MissionAssignment.objects.filter(mission=mission).exists():
        raise ValidationError("Another Courier has already accepted this Mission.")

    # A Shipment already in physical Custody may receive one next-leg Assignment.
    # Previously accepted Assignments in the immutable Custody lineage are historical.
    from logistics.pickup.lineage import custody_assignment_lineage_ids
    active_assignment_statuses = {
        MissionAssignment.Status.ACCEPTED, MissionAssignment.Status.ACTIVE,
        MissionAssignment.Status.CLOSING, MissionAssignment.Status.RECONCILIATION_REQUIRED,
    }
    for shipment in locked_shipments:
        lineage_ids = custody_assignment_lineage_ids(shipment)
        if lineage_ids and MissionAssignment.objects.filter(
            manifest_revision__items__shipment=shipment,
            status__in=active_assignment_statuses,
        ).exclude(pk__in=lineage_ids).exists():
            raise ValidationError("A next-leg Assignment is already accepted for this Shipment.")

    if offer.eligibility_sha256 != _digest(offer.eligibility_snapshot):
        raise ValidationError("Stored eligibility evidence integrity check failed.")
    assignment = MissionAssignment.objects.create(
        mission=mission, manifest_revision=offer.manifest_revision, offer=offer,
        courier_principal_ref=courier, idempotency_key=key,
        acceptance_sha256=semantic_hash,
    )
    offer.status = MissionOffer.Status.ACCEPTED
    offer.save(update_fields=["status"])
    competing_offers = MissionOffer.objects.select_for_update().filter(
        mission=mission, status=MissionOffer.Status.ISSUED
    ).exclude(pk=offer.pk).order_by("pk")
    for competing_offer in competing_offers:
        competing_offer.status = MissionOffer.Status.WITHDRAWN
        competing_offer.save(update_fields=["status"])
    mission.state = Mission.State.ASSIGNED
    mission.save(update_fields=["state"])
    return assignment, True
