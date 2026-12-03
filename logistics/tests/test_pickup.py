import hashlib
import json
import uuid
from datetime import timedelta

from django.apps import apps
from django.db import transaction
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from logistics.missions.dispatch import accept_mission_offer, issue_mission_offer
from logistics.missions.dispatch_models import MissionAssignment
from logistics.missions.services import create_mission_with_manifest
from logistics.pickup.models import CourierPickupReconciliationAttestation, CourierReceipt, PickupAttempt, ShipmentCustody
from logistics.pickup.services import record_courier_arrival, record_courier_receipt, record_courier_reconciliation_attestation
from logistics.shipments.services import resolve_or_create_shipment
from orders.models import Order, OrderItem, VendorOrder, VendorOrderFulfillmentAuthorization
from orders.services import revoke_vendor_order_fulfillment_authorization
from logistics.integrations.models import OrdersFulfillmentInboxEvent
from logistics.integrations.recovery import recover_pre_pickup_revocation
from logistics.operations.models import LogisticsOperationsMembership
from orders.services import authorize_vendor_order_fulfillment
from stores.models import (
    Product, Store, StoreCategory, StoreOrderReadiness, StorePackageNonHandoverAttestation, StoreWeeklyHours,
    Vendor,
)
from stores.services import (
    create_store, record_store_order_readiness, record_store_package_handover, record_store_package_nonhandover_attestation,
)

User = get_user_model()


def closed_weekly_hours():
    return [
        {"day_of_week": day, "status": StoreWeeklyHours.Status.CLOSED}
        for day in range(7)
    ]


class PickupCustodyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(mobile="+989121234501", password="test-password")
        self.courier = User.objects.create_user(mobile="+989121234502", password="test-password")
        vendor = Vendor.objects.create(user=self.owner, name="Pickup Vendor")
        category = StoreCategory.objects.create(name="Pickup Category", slug="pickup-category")
        self.store = create_store(
            actor=self.owner, vendor=vendor, name="Pickup Store", slug="pickup-store",
            latitude="35.6892", longitude="51.3890", categories=[category],
            primary_category=category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        self.store.is_active = True
        self.store.save(update_fields=["is_active"])
        product = Product.objects.create(
            store=self.store, name="Pickup Product", price=1000, stock=5, is_active=True
        )
        order = Order.objects.create(
            user=self.owner, first_name="Recipient", last_name="Test",
            phone_number="09120000000", address="Test destination", paid=True,
        )
        self.vendor_order = VendorOrder.objects.create(
            order=order, store=self.store, status="processing"
        )
        OrderItem.objects.create(vendor_order=self.vendor_order, product=product, price=1000, quantity=1)
        self.authorization = authorize_vendor_order_fulfillment(
            actor=self.owner, vendor_order=self.vendor_order, idempotency_key="pickup-auth-1"
        )
        record_store_order_readiness(
            actor=self.owner, store=self.store, fulfillment_authorization=self.authorization,
            status=StoreOrderReadiness.Status.READY, idempotency_key="pickup-ready-1",
        )

        raw = json.dumps(
            self.authorization.snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        self.shipment, _ = resolve_or_create_shipment(
            source_authorization_uuid_ref=self.authorization.reference,
            source_authorization_ref=str(self.authorization.pk),
            source_vendor_order_ref=str(self.vendor_order.pk),
            source_order_ref=str(order.pk),
            source_store_ref=str(self.store.pk),
            source_generation=self.authorization.generation,
            source_idempotency_key=self.authorization.idempotency_key,
            source_authorization_status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
            source_snapshot=self.authorization.snapshot,
            source_snapshot_sha256=hashlib.sha256(raw).hexdigest(),
        )
        self.mission, self.manifest, _ = create_mission_with_manifest(
            idempotency_key="pickup-mission-1",
            shipment_references=[str(self.shipment.reference)],
        )
        def fact(status="PASS"):
            return {"status": status, "source_ref": "synthetic-test", "source_revision": "v1"}
        class Provider:
            def assess(inner, request):
                return {
                    "schema": "pinmarket.logistics.courier-eligibility/v1",
                    "decision": "ELIGIBLE",
                    "issuer_ref": "synthetic-test-issuer",
                    "courier_principal_ref": request.courier_principal_ref,
                    "mission_reference": request.mission_reference,
                    "manifest_reference": request.manifest_reference,
                    "evaluated_at": timezone.now().isoformat(),
                    "valid_until": (timezone.now() + timedelta(hours=1)).isoformat(),
                    "predicates": {
                        name: fact() for name in (
                            "identity_verification", "pinmarket_admission",
                            "operational_activation", "vehicle_qualification",
                            "blocking_restrictions",
                        )
                    },
                    "shipments": [{
                        "shipment_reference": request.shipment_references[0],
                        "decision": "ELIGIBLE",
                        "predicates": {
                            "dispatch_eligibility": fact(),
                            "mission_compatibility": fact(),
                            "store_courier_nomination": fact("NOT_REQUIRED"),
                        },
                    }],
                }
        offer, _ = issue_mission_offer(
            mission_reference=self.mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="pickup-offer-1",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=Provider(),
        )
        self.assignment, _ = accept_mission_offer(
            offer_reference=offer.reference,
            authenticated_courier_principal_ref=str(self.courier.pk),
            idempotency_key="pickup-accept-1",
        )

    def test_models_registered(self):
        self.assertIs(apps.get_model("logistics", "PickupAttempt"), PickupAttempt)
        self.assertIs(apps.get_model("logistics", "CourierReceipt"), CourierReceipt)
        self.assertIs(apps.get_model("logistics", "ShipmentCustody"), ShipmentCustody)
        self.assertIs(apps.get_model("logistics", "CourierPickupReconciliationAttestation"), CourierPickupReconciliationAttestation)

    def test_arrival_derives_courier_from_authenticated_accounts_user(self):
        with self.assertRaises(ValidationError):
            record_courier_arrival(
                actor=self.owner, assignment_reference=self.assignment.reference,
                shipment_reference=self.shipment.reference, idempotency_key="pickup-arrival-wrong-user",
            )
        self.assertEqual(PickupAttempt.objects.count(), 0)

    def test_arrival_is_idempotent_and_binds_exact_assignment_shipment(self):
        first, created = record_courier_arrival(
            actor=self.courier, assignment_reference=self.assignment.reference,
            shipment_reference=self.shipment.reference, idempotency_key="pickup-arrival-1",
        )
        replay, replay_created = record_courier_arrival(
            actor=self.courier, assignment_reference=self.assignment.reference,
            shipment_reference=self.shipment.reference, idempotency_key="pickup-arrival-1",
        )
        self.assertTrue(created)
        self.assertFalse(replay_created)
        self.assertEqual(first.pk, replay.pk)
        self.assertEqual(first.courier_principal_ref, str(self.courier.pk))
        self.assertEqual(first.shipment_id, self.shipment.pk)

    def test_receipt_requires_exact_store_handover_and_creates_one_custody(self):
        attempt, _ = record_courier_arrival(
            actor=self.courier, assignment_reference=self.assignment.reference,
            shipment_reference=self.shipment.reference, idempotency_key="pickup-arrival-2",
        )
        with self.assertRaises(ValidationError):
            record_courier_receipt(
                actor=self.courier, pickup_attempt_reference=attempt.reference,
                idempotency_key="pickup-receipt-before-handover",
            )
        self.assertEqual(ShipmentCustody.objects.count(), 0)

        handover = record_store_package_handover(
            actor=self.owner, store=self.store, fulfillment_authorization=self.authorization,
            shipment_ref=str(self.shipment.reference), pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=str(self.courier.pk), idempotency_key="pickup-store-handover-1",
        )
        receipt, custody, created = record_courier_receipt(
            actor=self.courier, pickup_attempt_reference=attempt.reference,
            idempotency_key="pickup-receipt-1",
        )
        self.assertTrue(created)
        self.assertEqual(receipt.store_handover_ref, str(handover.pk))
        self.assertEqual(custody.shipment_id, self.shipment.pk)
        self.assertEqual(custody.assignment_id, self.assignment.pk)
        self.assertEqual(custody.courier_principal_ref, str(self.courier.pk))

        replay, replay_custody, replay_created = record_courier_receipt(
            actor=self.courier, pickup_attempt_reference=attempt.reference,
            idempotency_key="pickup-receipt-1",
        )
        self.assertFalse(replay_created)
        self.assertEqual(replay.pk, receipt.pk)
        self.assertEqual(replay_custody.pk, custody.pk)


    def _make_revocation_reconciliation_event(self, error_code):
        event = OrdersFulfillmentInboxEvent.objects.create(
            event_id=uuid.uuid4(),
            authorization_ref=self.shipment.source_authorization_uuid_ref,
            vendor_order_ref=self.shipment.source_vendor_order_ref,
            generation=self.shipment.source_generation,
            lifecycle_version=2,
            event_type="authorization.revoked",
            event_schema_version="1.0",
            occurred_at=timezone.now(),
            source_snapshot_schema=self.shipment.source_snapshot_schema,
            source_snapshot_sha256=self.shipment.source_snapshot_sha256,
            payload={},
            payload_sha256="b" * 64,
        )
        event.status = OrdersFulfillmentInboxEvent.Status.PROCESSING
        event.lease_token = uuid.uuid4()
        event.lease_expires_at = timezone.now()
        event.save(update_fields=["status", "lease_token", "lease_expires_at"])
        event.status = OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED
        event.last_error_code = error_code
        event.result_code = "RECONCILIATION_REQUIRED"
        event.shipment_reference = self.shipment.reference
        event.lease_token = None
        event.lease_expires_at = None
        event.save(update_fields=[
            "status", "last_error_code", "result_code", "shipment_reference",
            "lease_token", "lease_expires_at",
        ])
        return event

    def _operations_actor(self):
        actor = User.objects.create_user(mobile="+989121234599", password="test-password")
        LogisticsOperationsMembership.objects.create(
            user=actor, role=LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
        )
        return actor

    def test_courier_statement_alone_cannot_close_revoked_pickup(self):
        attempt, _ = record_courier_arrival(
            actor=self.courier, assignment_reference=self.assignment.reference,
            shipment_reference=self.shipment.reference, idempotency_key="reconcile-courier-only-arrival",
        )
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner, vendor_order=self.vendor_order,
            generation=self.authorization.generation, reason="revoked after uncertain pickup",
        )
        event = self._make_revocation_reconciliation_event("REVOCATION_AFTER_PICKUP_ARRIVAL")
        record_courier_reconciliation_attestation(
            actor=self.courier, pickup_attempt_reference=attempt.reference,
            outcome=CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
            idempotency_key="courier-only-no-receipt",
            reason="Courier states that the parcel was not received.",
        )
        operations_actor = self._operations_actor()
        with self.assertRaises(ValidationError):
            recover_pre_pickup_revocation(
                event_id=event.event_id, actor=operations_actor,
                reason="Attempted recovery with Courier evidence only.",
            )
        event.refresh_from_db()
        self.assignment.refresh_from_db()
        self.assertEqual(event.status, OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED)
        self.assertEqual(self.assignment.status, MissionAssignment.Status.ACCEPTED)
        self.assertFalse(ShipmentCustody.objects.filter(shipment=self.shipment).exists())

    def test_bilateral_no_handover_evidence_closes_revoked_assignment(self):
        attempt, _ = record_courier_arrival(
            actor=self.courier, assignment_reference=self.assignment.reference,
            shipment_reference=self.shipment.reference, idempotency_key="reconcile-no-handover-arrival",
        )
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner, vendor_order=self.vendor_order,
            generation=self.authorization.generation, reason="revoked after uncertain pickup",
        )
        event = self._make_revocation_reconciliation_event("REVOCATION_AFTER_PICKUP_ARRIVAL")
        store_evidence, _ = record_store_package_nonhandover_attestation(
            actor=self.owner, store=self.store, fulfillment_authorization=self.authorization,
            shipment_ref=str(self.shipment.reference), pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=str(self.courier.pk), idempotency_key="store-no-handover-recovery",
            reason="Store confirms the parcel remained on the Store premises.",
        )
        courier_evidence, _ = record_courier_reconciliation_attestation(
            actor=self.courier, pickup_attempt_reference=attempt.reference,
            outcome=CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
            idempotency_key="courier-no-receipt-recovery",
            reason="Courier confirms the parcel was never received.",
        )
        operations_actor = self._operations_actor()
        audit, changed = recover_pre_pickup_revocation(
            event_id=event.event_id, actor=operations_actor,
            reason="Both physical attestations confirm no handover occurred.",
        )
        self.assertTrue(changed)
        self.assertEqual(audit.store_evidence_reference, str(store_evidence.pk))
        self.assertEqual(audit.courier_evidence_reference, str(courier_evidence.pk))
        self.assertEqual(audit.pickup_attempt_reference, attempt.reference)
        self.assignment.refresh_from_db()
        self.mission.refresh_from_db()
        event.refresh_from_db()
        self.assertEqual(self.assignment.status, MissionAssignment.Status.CLOSED)
        self.assertEqual(self.mission.state, "CLOSED")
        self.assertEqual(event.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(event.result_code, "RECOVERED_NO_HANDOVER_CONFIRMED")
        self.assertFalse(ShipmentCustody.objects.filter(shipment=self.shipment).exists())

    def test_bilateral_handover_and_courier_receipt_recovery_creates_custody(self):
        attempt, _ = record_courier_arrival(
            actor=self.courier, assignment_reference=self.assignment.reference,
            shipment_reference=self.shipment.reference, idempotency_key="reconcile-handover-arrival",
        )
        handover = record_store_package_handover(
            actor=self.owner, store=self.store, fulfillment_authorization=self.authorization,
            shipment_ref=str(self.shipment.reference), pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=str(self.courier.pk), idempotency_key="store-handover-recovery",
        )
        # The normal Orders service deliberately refuses revocation after a Store handover.
        # Simulate a legacy/out-of-band revoked source event to verify Logistics fails safe
        # by restoring the already-proven Courier Custody instead of releasing the parcel.
        with transaction.atomic():
            locked_authorization = VendorOrderFulfillmentAuthorization.objects.select_for_update().get(
                pk=self.authorization.pk
            )
            locked_authorization.revoke(
                actor=self.owner, reason="legacy/out-of-band revocation after Store handover",
            )
        event = self._make_revocation_reconciliation_event("REVOCATION_AFTER_PICKUP_ARRIVAL")
        courier_evidence, _ = record_courier_reconciliation_attestation(
            actor=self.courier, pickup_attempt_reference=attempt.reference,
            outcome=CourierPickupReconciliationAttestation.Outcome.RECEIVED,
            idempotency_key="courier-received-recovery",
            reason="Courier confirms receipt of the exact parcel from the Store.",
        )
        operations_actor = self._operations_actor()
        audit, changed = recover_pre_pickup_revocation(
            event_id=event.event_id, actor=operations_actor,
            reason="Store handover and assigned Courier receipt evidence agree.",
        )
        self.assertTrue(changed)
        self.assertEqual(audit.store_evidence_reference, str(handover.pk))
        self.assertEqual(audit.courier_evidence_reference, str(courier_evidence.pk))
        custody = ShipmentCustody.objects.get(shipment=self.shipment)
        self.assertEqual(custody.store_handover_ref, str(handover.pk))
        self.assertEqual(custody.courier_principal_ref, str(self.courier.pk))
        self.assignment.refresh_from_db()
        self.mission.refresh_from_db()
        event.refresh_from_db()
        self.assertEqual(self.assignment.status, MissionAssignment.Status.CLOSING)
        self.assertEqual(self.mission.state, "ASSIGNED")
        self.assertEqual(event.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(event.result_code, "RECOVERED_COURIER_CUSTODY_CONFIRMED")

    def test_receipt_rejects_wrong_courier_and_wrong_pickup_attempt(self):
        attempt, _ = record_courier_arrival(
            actor=self.courier, assignment_reference=self.assignment.reference,
            shipment_reference=self.shipment.reference, idempotency_key="pickup-arrival-3",
        )
        with self.assertRaises(ValidationError):
            record_courier_receipt(
                actor=self.owner, pickup_attempt_reference=attempt.reference,
                idempotency_key="pickup-receipt-wrong-courier",
            )
        self.assertEqual(CourierReceipt.objects.count(), 0)
        self.assertEqual(ShipmentCustody.objects.count(), 0)

    def test_custody_model_rejects_arrival_actor_not_matching_courier(self):
        attempt = PickupAttempt.objects.create(
            shipment=self.shipment,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="pickup-arrival-forged-actor",
            arrived_by=self.owner,
        )
        handover = record_store_package_handover(
            actor=self.owner, store=self.store, fulfillment_authorization=self.authorization,
            shipment_ref=str(self.shipment.reference), pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=str(self.courier.pk), idempotency_key="pickup-handover-forged-actor",
        )
        receipt = CourierReceipt.objects.create(
            pickup_attempt=attempt,
            store_handover_ref=str(handover.pk),
            received_by=self.courier,
            idempotency_key="pickup-receipt-forged-arrival",
        )
        custody = ShipmentCustody(
            shipment=self.shipment,
            pickup_attempt=attempt,
            courier_receipt=receipt,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            store_handover_ref=str(handover.pk),
        )
        with self.assertRaisesRegex(ValidationError, "arrival actor"):
            custody.full_clean()

    def test_custody_model_rejects_receipt_actor_not_matching_courier(self):
        attempt, _ = record_courier_arrival(
            actor=self.courier, assignment_reference=self.assignment.reference,
            shipment_reference=self.shipment.reference, idempotency_key="pickup-arrival-receipt-actor",
        )
        handover = record_store_package_handover(
            actor=self.owner, store=self.store, fulfillment_authorization=self.authorization,
            shipment_ref=str(self.shipment.reference), pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=str(self.courier.pk), idempotency_key="pickup-handover-receipt-actor",
        )
        receipt = CourierReceipt.objects.create(
            pickup_attempt=attempt,
            store_handover_ref=str(handover.pk),
            received_by=self.owner,
            idempotency_key="pickup-receipt-wrong-actor-direct",
        )
        custody = ShipmentCustody(
            shipment=self.shipment,
            pickup_attempt=attempt,
            courier_receipt=receipt,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            store_handover_ref=str(handover.pk),
        )
        with self.assertRaisesRegex(ValidationError, "receipt actor"):
            custody.full_clean()
