import hashlib,json,uuid
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import connection,close_old_connections
from django.test import TestCase,TransactionTestCase
from django.utils import timezone
from logistics.eligibility.ports import EligibilityUnavailable,UnconfiguredCourierEligibilityProvider
from logistics.missions.models import Mission
from logistics.missions.dispatch_models import MissionOffer,MissionAssignment
from logistics.missions.services import create_mission_with_manifest
from logistics.missions.dispatch import issue_mission_offer,accept_mission_offer
from logistics.shipments.services import resolve_or_create_shipment

class FakeEligibilityProvider:
    def assess(self,request):
        def fact(status="PASS"):
            return {"status":status,"source_ref":"synthetic-evidence","source_revision":"test-v1"}
        return {"schema":"pinmarket.logistics.courier-eligibility/v1","decision":"ELIGIBLE","issuer_ref":"synthetic-test-issuer",
            "courier_principal_ref":request.courier_principal_ref,"mission_reference":request.mission_reference,
            "manifest_reference":request.manifest_reference,"evaluated_at":timezone.now().isoformat(),
            "valid_until":(timezone.now()+timedelta(hours=1)).isoformat(),
            "predicates":{name:fact() for name in ("identity_verification","pinmarket_admission","operational_activation","vehicle_qualification","blocking_restrictions")},
            "shipments":[{"shipment_reference":ref,"decision":"ELIGIBLE","predicates":{
                "dispatch_eligibility":fact(),"mission_compatibility":fact(),"store_courier_nomination":fact("NOT_REQUIRED")}}
                for ref in request.shipment_references]}

class MissionDispatchFixture:
    def make_mission(self,n):
        snap={"schema":"pinmarket.vendor-order-fulfillment/v1","order":{"id":n*10},
            "vendor_order":{"id":n*10+1,"store_id":n*10+2},"store":{"id":n*10+2},"items":[{"product_id":n*10+3,"quantity":1}]}
        raw=json.dumps(snap,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
        shipment,_=resolve_or_create_shipment(source_authorization_uuid_ref=uuid.uuid5(uuid.NAMESPACE_URL,f"pinmarket:test:dispatch-auth:{n}"),source_authorization_ref=str(n*100+1),
            source_vendor_order_ref=str(n*10+1),
            source_order_ref=str(n*10),source_store_ref=str(n*10+2),source_generation=1,
            source_idempotency_key=f"dispatch-auth-{n}",source_authorization_status="ACTIVE",
            source_snapshot=snap,source_snapshot_sha256=hashlib.sha256(raw).hexdigest())
        mission,manifest,_=create_mission_with_manifest(idempotency_key=f"dispatch-mission-{n}",shipment_references=[str(shipment.reference)])
        return mission,manifest,shipment
    def issue(self,mission,courier,key,provider=None,expiry=None):
        return issue_mission_offer(mission_reference=mission.reference,courier_principal_ref=courier,
            idempotency_key=key,expires_at=expiry or timezone.now()+timedelta(minutes=10),
            eligibility_provider=provider or FakeEligibilityProvider())

class MissionDispatchTests(TestCase):
    def setUp(self): self.fixture=MissionDispatchFixture()
    def test_models_registered(self):
        self.assertIs(apps.get_model("logistics","MissionOffer"),MissionOffer)
        self.assertIs(apps.get_model("logistics","MissionAssignment"),MissionAssignment)
    def test_unconfigured_eligibility_source_fails_closed(self):
        mission,_,_=self.fixture.make_mission(1)
        with self.assertRaises(EligibilityUnavailable):
            self.fixture.issue(mission,"courier-1","offer-unconfigured",UnconfiguredCourierEligibilityProvider())
        self.assertEqual(MissionOffer.objects.count(),0)
        self.assertEqual(Mission.objects.get(pk=mission.pk).state,Mission.State.PREPARED)
    def test_issues_offer_only_with_complete_source_backed_eligibility(self):
        mission,manifest,_=self.fixture.make_mission(2)
        offer,created=self.fixture.issue(mission,"courier-2","offer-2")
        self.assertTrue(created); self.assertEqual(offer.status,MissionOffer.Status.ISSUED)
        self.assertEqual(offer.manifest_revision_id,manifest.pk)
        self.assertEqual(Mission.objects.get(pk=mission.pk).state,Mission.State.OFFERED)
        self.assertEqual(len(offer.eligibility_sha256),64)
    def test_incomplete_or_ineligible_snapshot_is_rejected(self):
        mission,_,_=self.fixture.make_mission(3)
        class BadProvider:
            def assess(self,request):
                value=FakeEligibilityProvider().assess(request); value["predicates"].pop("vehicle_qualification"); return value
        with self.assertRaises(ValidationError): self.fixture.issue(mission,"courier-3","offer-bad",BadProvider())
        self.assertEqual(MissionOffer.objects.count(),0)
    def test_expiry_cannot_exceed_eligibility_validity(self):
        mission,_,_=self.fixture.make_mission(4)
        with self.assertRaises(ValidationError):
            self.fixture.issue(mission,"courier-4","offer-too-long",expiry=timezone.now()+timedelta(days=2))
        self.assertEqual(MissionOffer.objects.count(),0)
    def test_offer_creation_idempotency_and_conflict(self):
        mission,_,_=self.fixture.make_mission(5)
        first,_=self.fixture.issue(mission,"courier-5","offer-replay")
        replay,created=self.fixture.issue(mission,"courier-5","offer-replay",expiry=first.expires_at)
        self.assertFalse(created); self.assertEqual(first.pk,replay.pk)
        with self.assertRaises(ValidationError): self.fixture.issue(mission,"other-courier","offer-replay",expiry=first.expires_at)
        accept_mission_offer(offer_reference=first.reference,authenticated_courier_principal_ref="courier-5",idempotency_key="accept-after-replay")
        replay_after_assignment,created=self.fixture.issue(mission,"courier-5","offer-replay",expiry=first.expires_at)
        self.assertFalse(created); self.assertEqual(replay_after_assignment.pk,first.pk)
    def test_only_offered_courier_can_accept(self):
        mission,_,_=self.fixture.make_mission(6); offer,_=self.fixture.issue(mission,"courier-6","offer-6")
        with self.assertRaises(ValidationError):
            accept_mission_offer(offer_reference=offer.reference,authenticated_courier_principal_ref="intruder",idempotency_key="accept-6")
        self.assertEqual(MissionAssignment.objects.count(),0)
        self.assertEqual(MissionOffer.objects.get(pk=offer.pk).status,MissionOffer.Status.ISSUED)
    def test_acceptance_creates_one_whole_manifest_assignment_and_withdraws_competing_offers(self):
        mission,manifest,shipment=self.fixture.make_mission(7)
        offer,_=self.fixture.issue(mission,"courier-7","offer-7")
        competing,_=self.fixture.issue(mission,"courier-7b","offer-7b")
        assignment,created=accept_mission_offer(offer_reference=offer.reference,authenticated_courier_principal_ref="courier-7",idempotency_key="accept-7")
        self.assertTrue(created); self.assertEqual(assignment.mission_id,mission.pk)
        self.assertEqual(assignment.manifest_revision_id,manifest.pk); self.assertEqual(assignment.offer_id,offer.pk)
        self.assertEqual(assignment.status,MissionAssignment.Status.ACCEPTED)
        self.assertEqual(MissionOffer.objects.get(pk=offer.pk).status,MissionOffer.Status.ACCEPTED)
        self.assertEqual(MissionOffer.objects.get(pk=competing.pk).status,MissionOffer.Status.WITHDRAWN)
        self.assertEqual(Mission.objects.get(pk=mission.pk).state,Mission.State.ASSIGNED)
        self.assertEqual(assignment.manifest_revision.items.count(),1)
        self.assertEqual(assignment.manifest_revision.items.get().shipment_id,shipment.pk)
    def test_acceptance_replay_and_conflicting_key_reuse(self):
        mission,_,_=self.fixture.make_mission(8); offer,_=self.fixture.issue(mission,"courier-8","offer-8")
        first,_=accept_mission_offer(offer_reference=offer.reference,authenticated_courier_principal_ref="courier-8",idempotency_key="accept-replay")
        replay,created=accept_mission_offer(offer_reference=offer.reference,authenticated_courier_principal_ref="courier-8",idempotency_key="accept-replay")
        self.assertFalse(created); self.assertEqual(first.pk,replay.pk)
        with self.assertRaises(ValidationError):
            accept_mission_offer(offer_reference=offer.reference,authenticated_courier_principal_ref="courier-8",idempotency_key="different-key")
        self.assertEqual(MissionAssignment.objects.count(),1)
    def test_expired_offer_cannot_be_accepted(self):
        mission,_,_=self.fixture.make_mission(9); offer,_=self.fixture.issue(mission,"courier-9","offer-expired",expiry=timezone.now()+timedelta(minutes=1))
        from django.db import connection
        offer.expires_at=timezone.now()-timedelta(seconds=1)
        with connection.cursor() as cursor:
            cursor.execute("UPDATE logistics_missionoffer SET expires_at = %s WHERE id = %s",[offer.expires_at,offer.pk])
        with self.assertRaises(ValidationError):
            accept_mission_offer(offer_reference=offer.reference,authenticated_courier_principal_ref="courier-9",idempotency_key="accept-expired")
        self.assertEqual(MissionAssignment.objects.count(),0)
    def test_a_different_offer_cannot_win_after_assignment(self):
        mission,_,_=self.fixture.make_mission(10)
        first,_=self.fixture.issue(mission,"courier-10a","offer-10a")
        second,_=self.fixture.issue(mission,"courier-10b","offer-10b")
        accept_mission_offer(offer_reference=first.reference,authenticated_courier_principal_ref="courier-10a",idempotency_key="accept-10a")
        with self.assertRaises(ValidationError):
            accept_mission_offer(offer_reference=second.reference,authenticated_courier_principal_ref="courier-10b",idempotency_key="accept-10b")
        self.assertEqual(MissionAssignment.objects.count(),1)

class MissionAcceptanceConcurrencyTests(TransactionTestCase):
    reset_sequences=True
    def test_concurrent_couriers_have_exactly_one_winner(self):
        if connection.vendor!="postgresql": self.skipTest("Row-lock concurrency proof requires PostgreSQL.")
        fixture=MissionDispatchFixture()
        mission,_,_=fixture.make_mission(20)
        first,_=fixture.issue(mission,"race-courier-a","race-offer-a")
        second,_=fixture.issue(mission,"race-courier-b","race-offer-b")
        barrier=Barrier(2)
        def run(ref,courier,key):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                assignment,_=accept_mission_offer(offer_reference=ref,authenticated_courier_principal_ref=courier,idempotency_key=key)
                return ("accepted",str(assignment.reference))
            except ValidationError: return ("rejected",None)
            finally: close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(lambda args:run(*args),[
                (first.reference,"race-courier-a","race-accept-a"),(second.reference,"race-courier-b","race-accept-b")]))
        self.assertEqual(sorted(x[0] for x in outcomes),["accepted","rejected"])
        self.assertEqual(MissionAssignment.objects.filter(mission=mission).count(),1)
