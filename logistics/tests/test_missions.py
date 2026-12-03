import hashlib,json,uuid
from django.apps import apps
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from logistics.missions.models import Mission,MissionManifestItem,MissionManifestRevision
from logistics.missions.dispatch_models import MissionOffer,MissionAssignment
from logistics.missions.assignment_services import close_assignment_before_pickup
from logistics.operations.models import LogisticsOperationsMembership
from logistics.missions.services import create_mission_with_manifest
from logistics.shipments.services import resolve_or_create_shipment

class MissionManifestTests(TestCase):
    def make_shipment(self,n):
        snap={"schema":"pinmarket.vendor-order-fulfillment/v1","order":{"id":n*10},
          "vendor_order":{"id":n*10+1,"store_id":n*10+2},"store":{"id":n*10+2},
          "items":[{"product_id":n*10+3,"quantity":1}]}
        raw=json.dumps(snap,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
        obj,_=resolve_or_create_shipment(source_authorization_uuid_ref=uuid.uuid5(uuid.NAMESPACE_URL,f"pinmarket:test:mission-auth:{n}"),source_authorization_ref=str(n*100+1),
            source_vendor_order_ref=str(n*10+1),
          source_order_ref=str(n*10),source_store_ref=str(n*10+2),source_generation=1,
          source_idempotency_key=f"orders-auth-{n}",source_authorization_status="ACTIVE",
          source_snapshot=snap,source_snapshot_sha256=hashlib.sha256(raw).hexdigest())
        return obj
    def test_models_registered(self):
        self.assertIs(apps.get_model("logistics","Mission"),Mission)
        self.assertIs(apps.get_model("logistics","MissionManifestRevision"),MissionManifestRevision)
        self.assertIs(apps.get_model("logistics","MissionManifestItem"),MissionManifestItem)
    def test_prepared_mission_seals_ordered_multi_shipment_manifest(self):
        a,b=self.make_shipment(1),self.make_shipment(2)
        m,r,created=create_mission_with_manifest(idempotency_key="mission-1",shipment_references=[str(a.reference),str(b.reference)])
        self.assertTrue(created); self.assertEqual(m.state,Mission.State.PREPARED); self.assertTrue(r.is_sealed)
        self.assertEqual(list(r.items.values_list("position",flat=True)),[1,2]); self.assertEqual(r.items.count(),2)
        self.assertEqual(r.manifest_snapshot["items"][0]["shipment_reference"],str(a.reference))
    def test_identical_replay_returns_same_mission(self):
        s=self.make_shipment(3)
        a=create_mission_with_manifest(idempotency_key="mission-replay",shipment_references=[str(s.reference)])
        b=create_mission_with_manifest(idempotency_key="mission-replay",shipment_references=[str(s.reference)])
        self.assertTrue(a[2]); self.assertFalse(b[2]); self.assertEqual(a[0].pk,b[0].pk)
    def test_conflicting_replay_rejected(self):
        a,b=self.make_shipment(4),self.make_shipment(5)
        create_mission_with_manifest(idempotency_key="mission-conflict",shipment_references=[str(a.reference)])
        with self.assertRaises(ValidationError): create_mission_with_manifest(idempotency_key="mission-conflict",shipment_references=[str(b.reference)])
    def test_shipment_cannot_be_reserved_by_two_active_missions(self):
        s=self.make_shipment(9)
        create_mission_with_manifest(idempotency_key="mission-active-1",shipment_references=[str(s.reference)])
        with self.assertRaises(ValidationError):
            create_mission_with_manifest(idempotency_key="mission-active-2",shipment_references=[str(s.reference)])
        first=Mission.objects.get(idempotency_key="mission-active-1")
        first.state=Mission.State.CANCELLED
        first.save()
        second,_,created=create_mission_with_manifest(
            idempotency_key="mission-active-2",shipment_references=[str(s.reference)]
        )
        self.assertTrue(created)
        self.assertEqual(second.state,Mission.State.PREPARED)

    def test_duplicate_or_unknown_shipment_rejected(self):
        s=self.make_shipment(6)
        with self.assertRaises(ValidationError): create_mission_with_manifest(idempotency_key="mission-dup",shipment_references=[str(s.reference),str(s.reference)])
        with self.assertRaises(ValidationError): create_mission_with_manifest(idempotency_key="mission-unknown",shipment_references=[str(uuid.uuid4())])
    def test_manifest_revision_and_items_immutable(self):
        s=self.make_shipment(7); m,r,_=create_mission_with_manifest(idempotency_key="mission-immutable",shipment_references=[str(s.reference)])
        r.manifest_sha256="0"*64
        with self.assertRaises(ValidationError): r.save()
        item=r.items.get(); item.position=2
        with self.assertRaises(ValidationError): item.save()
        with self.assertRaises(ValidationError): r.items.create(shipment=s,position=2,shipment_reference=s.reference,shipment_source_snapshot_sha256=s.source_snapshot_sha256)
        with self.assertRaises(ValidationError): r.delete()
        with self.assertRaises(ValidationError): MissionManifestRevision.objects.filter(pk=r.pk).update(manifest_sha256="1"*64)
        with self.assertRaises(ValidationError): MissionManifestRevision.objects.filter(pk=r.pk).delete()
    def test_assigned_mission_cannot_close_before_assignment(self):
        s=self.make_shipment(10)
        m,r,_=create_mission_with_manifest(idempotency_key="mission-close-guard",shipment_references=[str(s.reference)])
        offer=MissionOffer.objects.create(
            mission=m,manifest_revision=r,courier_principal_ref="courier-10",
            idempotency_key="offer-close-guard",eligibility_snapshot={"valid":True},
            eligibility_sha256=hashlib.sha256(b'{"valid":true}').hexdigest(),
            expires_at=timezone.now()+timezone.timedelta(hours=1),
        )
        assignment=MissionAssignment.objects.create(
            mission=m,manifest_revision=r,offer=offer,courier_principal_ref="courier-10",
            idempotency_key="assignment-close-guard",acceptance_sha256="a"*64,
        )
        m.state=Mission.State.OFFERED
        m.save()
        m.state=Mission.State.ASSIGNED
        m.save()
        with self.assertRaises(ValidationError):
            m.state=Mission.State.CLOSED
            m.save()
        operations_user = get_user_model().objects.create_user(
            mobile="+989121239899", password="test-password"
        )
        LogisticsOperationsMembership.objects.create(
            user=operations_user,
            role=LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
        )
        closed_assignment, closed = close_assignment_before_pickup(
            assignment_reference=assignment.reference,
            actor=operations_user,
        )
        self.assertTrue(closed)
        self.assertEqual(closed_assignment.status, MissionAssignment.Status.CLOSED)
        m.state=Mission.State.CLOSED
        m.save()
        self.assertEqual(m.state,Mission.State.CLOSED)

    def test_terminal_mission_cannot_reopen(self):
        s=self.make_shipment(8); m,_,_=create_mission_with_manifest(idempotency_key="mission-terminal",shipment_references=[str(s.reference)])
        m.state=Mission.State.CANCELLED; m.save(); m.state=Mission.State.PREPARED
        with self.assertRaises(ValidationError): m.save()
