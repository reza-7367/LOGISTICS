import hashlib,json
from django.core.exceptions import ValidationError
from django.db import IntegrityError,transaction
from logistics.shipments.models import Shipment
from logistics.integrations.revocation import assert_shipment_not_revoked
from .models import Mission,MissionManifestItem,MissionManifestRevision

def _bytes(value): return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
def _replay(mission,snapshot,digest):
    rev=mission.manifest_revisions.order_by("-revision").first()
    if rev is None or rev.revision!=1 or rev.manifest_sha256!=digest or rev.manifest_snapshot!=snapshot:
        raise ValidationError("Idempotency key reused with a different Mission manifest.")
    return mission,rev,False

@transaction.atomic
def create_mission_with_manifest(*,idempotency_key,shipment_references):
    """Create PREPARED Mission with sealed ordered membership; no offer/Assignment/Custody."""
    key=(idempotency_key or "").strip()
    if not key or len(key)>128: raise ValidationError({"idempotency_key":"Valid key required."})
    refs=[str(x) for x in shipment_references]
    if not refs or len(refs)!=len(set(refs)): raise ValidationError({"shipment_references":"Provide unique non-empty Shipment references."})
    old=Mission.objects.filter(idempotency_key=key).first()
    if old:
        snapshot={"schema":"pinmarket.logistics.mission-manifest/v1","items":[]}
        # Replay validation is performed after loading the exact Shipment snapshot below.
    found={str(s.reference):s for s in Shipment.objects.select_for_update().filter(reference__in=refs)}
    if len(found)!=len(refs): raise ValidationError({"shipment_references":"Unknown Shipment reference."})
    shipments=[found[x] for x in refs]
    snapshot={"schema":"pinmarket.logistics.mission-manifest/v1","items":[
        {"position":i,"shipment_reference":str(s.reference),"source_authorization_ref":s.source_authorization_ref,
         "source_vendor_order_ref":s.source_vendor_order_ref,"source_store_ref":s.source_store_ref,
         "source_generation":s.source_generation,"source_snapshot_sha256":s.source_snapshot_sha256}
        for i,s in enumerate(shipments,1)]}
    digest=hashlib.sha256(_bytes(snapshot)).hexdigest()
    if old: return _replay(old,snapshot,digest)
    # A same-key replay is a no-op even if this Shipment was revoked later.
    # New Mission creation remains blocked by the durable revocation Inbox.
    for shipment in shipments:
        assert_shipment_not_revoked(shipment)

    active_states={Mission.State.PREPARED,Mission.State.OFFERED,Mission.State.ASSIGNED}
    from logistics.pickup.lineage import custody_assignment_lineage_ids
    from logistics.missions.dispatch_models import MissionAssignment
    blocked_refs=set()
    for shipment in shipments:
        lineage_ids = custody_assignment_lineage_ids(shipment)
        active_items = MissionManifestItem.objects.filter(
            shipment=shipment,
            manifest_revision__mission__state__in=active_states,
        ).select_related("manifest_revision__mission")
        for item in active_items:
            existing_assignment = MissionAssignment.objects.filter(
                mission_id=item.manifest_revision.mission_id
            ).first()
            if existing_assignment is None or existing_assignment.pk not in lineage_ids:
                blocked_refs.add(str(shipment.reference))
                break
    if blocked_refs:
        raise ValidationError({
            "shipment_references": "One or more Shipments already belong to an active Mission."
        })
    try:
        with transaction.atomic():
            mission=Mission.objects.create(idempotency_key=key)
            rev=MissionManifestRevision.objects.create(mission=mission,revision=1,manifest_snapshot=snapshot,manifest_sha256=digest)
            for i,s in enumerate(shipments,1):
                MissionManifestItem.objects.create(manifest_revision=rev,shipment=s,position=i,
                    shipment_reference=s.reference,shipment_source_snapshot_sha256=s.source_snapshot_sha256)
            rev.is_sealed=True
            rev.save(update_fields=["is_sealed"])
        return mission,rev,True
    except IntegrityError:
        winner=Mission.objects.filter(idempotency_key=key).first()
        if winner: return _replay(winner,snapshot,digest)
        raise ValidationError("Mission creation conflicts with an existing identity.")
