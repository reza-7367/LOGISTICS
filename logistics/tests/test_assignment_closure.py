from datetime import timedelta
import uuid

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.test import TestCase
from django.utils import timezone

from logistics.missions.dispatch import accept_mission_offer
from logistics.missions.services import create_mission_with_manifest
from logistics.missions.dispatch_models import MissionAssignment
from logistics.missions.assignment_services import (
    close_assignment_before_pickup,
    request_assignment_closure,
)
from logistics.pickup.models import CourierPickupReconciliationAttestation, PickupAttempt
from logistics.integrations.models import OrdersFulfillmentInboxEvent
from logistics.integrations.recovery import recover_pre_pickup_revocation
from logistics.pickup.services import (
    _lock_assignment as _lock_courier_assignment,
    record_courier_reconciliation_attestation,
)
from logistics.operations.models import (
    LogisticsOperationsMembership,
    LogisticsOperationsRecoveryAudit,
)

from .test_dispatch import MissionDispatchFixture


User = get_user_model()


class AssignmentClosureTests(TestCase):
    def setUp(self):
        self.fixture = MissionDispatchFixture()
        self.courier = User.objects.create_user(
            mobile="+989121239802", password="test-password"
        )
        mission, _, self.shipment = self.fixture.make_mission(801)
        offer, _ = self.fixture.issue(mission, str(self.courier.pk), "closure-offer")
        self.assignment, _ = accept_mission_offer(
            offer_reference=offer.reference,
            authenticated_courier_principal_ref=str(self.courier.pk),
            idempotency_key="closure-accept",
        )
        self.operations_user = User.objects.create_user(
            mobile="+989121239801", password="test-password"
        )
        LogisticsOperationsMembership.objects.create(
            user=self.operations_user,
            role=LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
        )

    def test_operations_approved_pre_pickup_assignment_closes(self):
        assignment, closed = close_assignment_before_pickup(
            assignment_reference=self.assignment.reference,
            actor=self.operations_user,
        )
        self.assertTrue(closed)
        self.assertEqual(assignment.status, MissionAssignment.Status.CLOSED)

        replay, changed = close_assignment_before_pickup(
            assignment_reference=self.assignment.reference,
            actor=self.operations_user,
        )
        self.assertFalse(changed)
        self.assertEqual(replay.pk, assignment.pk)

    def test_model_rejects_direct_assignment_closure_bypass(self):
        self.assignment.status = MissionAssignment.Status.CLOSED
        with self.assertRaises(ValidationError):
            self.assignment.save(update_fields=["status"])
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.status, MissionAssignment.Status.ACCEPTED)

    def test_closure_fails_closed_without_operations_approval(self):
        membership = self.operations_user.logistics_operations_membership
        membership.role = LogisticsOperationsMembership.Role.DISPATCH_OPERATOR
        membership.save(update_fields=["role", "updated_at"])
        with self.assertRaises(ValidationError):
            close_assignment_before_pickup(
                assignment_reference=self.assignment.reference,
                actor=self.operations_user,
            )
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.status, MissionAssignment.Status.ACCEPTED)

    def test_arrival_without_receipt_requires_reconciliation(self):
        PickupAttempt.objects.create(
            shipment=self.shipment,
            assignment=self.assignment,
            courier_principal_ref=self.assignment.courier_principal_ref,
            idempotency_key="closure-arrival-unresolved",
            arrived_by=self.operations_user,
        )
        assignment, closed = close_assignment_before_pickup(
            assignment_reference=self.assignment.reference,
            actor=self.operations_user,
        )
        self.assertFalse(closed)
        self.assertEqual(
            assignment.status, MissionAssignment.Status.RECONCILIATION_REQUIRED
        )


    def test_only_assigned_courier_can_request_closure(self):
        assignment, requested = request_assignment_closure(
            assignment_reference=self.assignment.reference,
            actor=self.courier,
        )
        self.assertTrue(requested)
        self.assertEqual(assignment.status, MissionAssignment.Status.CLOSING)

        replay, changed = request_assignment_closure(
            assignment_reference=self.assignment.reference,
            actor=self.courier,
        )
        self.assertFalse(changed)
        self.assertEqual(replay.pk, assignment.pk)

    def test_another_user_cannot_request_closure(self):
        with self.assertRaises(ValidationError):
            request_assignment_closure(
                assignment_reference=self.assignment.reference,
                actor=self.operations_user,
            )
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.status, MissionAssignment.Status.ACCEPTED)

    def test_confirmed_courier_custody_keeps_assignment_open_in_closing(self):
        from logistics.pickup.models import CourierReceipt, ShipmentCustody

        attempt = PickupAttempt.objects.create(
            shipment=self.shipment,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="closure-confirmed-arrival",
            arrived_by=self.courier,
        )
        receipt = CourierReceipt.objects.create(
            pickup_attempt=attempt,
            store_handover_ref="test-store-handover-closure",
            received_by=self.courier,
            idempotency_key="closure-confirmed-receipt",
        )
        custody = ShipmentCustody.objects.create(
            shipment=self.shipment,
            pickup_attempt=attempt,
            courier_receipt=receipt,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            store_handover_ref="test-store-handover-closure",
        )
        self.assertEqual(custody.shipment_id, self.shipment.pk)

        assignment, closed = close_assignment_before_pickup(
            assignment_reference=self.assignment.reference,
            actor=self.operations_user,
        )
        self.assertFalse(closed)
        self.assertEqual(assignment.status, MissionAssignment.Status.CLOSING)
        self.assertTrue(ShipmentCustody.objects.filter(
            shipment=self.shipment, assignment=self.assignment
        ).exists())


    def test_assignment_closes_after_custody_transfers_out_of_its_root_lineage(self):
        from logistics.missions.services import create_mission_with_manifest
        from logistics.pickup.handoff_models import CourierCustodyHandoffAssertion
        from logistics.pickup.handoff_services import (
            initiate_courier_custody_handoff,
            record_courier_custody_handoff_assertion,
        )
        from logistics.pickup.models import CourierReceipt, ShipmentCustody

        attempt = PickupAttempt.objects.create(
            shipment=self.shipment,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="closure-transfer-root-arrival",
            arrived_by=self.courier,
        )
        receipt = CourierReceipt.objects.create(
            pickup_attempt=attempt,
            store_handover_ref="closure-transfer-root-handover",
            received_by=self.courier,
            idempotency_key="closure-transfer-root-receipt",
        )
        ShipmentCustody.objects.create(
            shipment=self.shipment,
            pickup_attempt=attempt,
            courier_receipt=receipt,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            store_handover_ref="closure-transfer-root-handover",
        )

        receiving_courier = User.objects.create_user(
            mobile="+989121239899", password="test-password"
        )
        receiving_mission, _manifest, _ = create_mission_with_manifest(
            idempotency_key="closure-transfer-receiver-mission",
            shipment_references=[str(self.shipment.reference)],
        )
        receiver_offer, _ = self.fixture.issue(
            receiving_mission, str(receiving_courier.pk), "closure-transfer-receiver-offer"
        )
        receiving_assignment, _ = accept_mission_offer(
            offer_reference=receiver_offer.reference,
            authenticated_courier_principal_ref=str(receiving_courier.pk),
            idempotency_key="closure-transfer-receiver-accept",
        )

        handoff, created = initiate_courier_custody_handoff(
            actor=self.courier,
            shipment_reference=self.shipment.reference,
            receiving_assignment_reference=receiving_assignment.reference,
            idempotency_key="closure-transfer-handoff",
        )
        self.assertTrue(created)
        record_courier_custody_handoff_assertion(
            actor=self.courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="closure-transfer-release",
        )
        _assertion, transfer, changed = record_courier_custody_handoff_assertion(
            actor=receiving_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="closure-transfer-receipt",
        )
        self.assertTrue(changed)
        self.assertIsNotNone(transfer)
        self.assertEqual(transfer.receiving_assignment_id, receiving_assignment.pk)

        requested, changed = request_assignment_closure(
            assignment_reference=self.assignment.reference,
            actor=self.courier,
        )
        self.assertTrue(changed)
        self.assertEqual(requested.status, MissionAssignment.Status.CLOSING)

        closed, changed = close_assignment_before_pickup(
            assignment_reference=self.assignment.reference,
            actor=self.operations_user,
        )
        self.assertTrue(changed)
        self.assertEqual(closed.status, MissionAssignment.Status.CLOSED)


    def make_revocation_reconciliation_event(self, error_code='REVOCATION_AFTER_ASSIGNMENT'):
        event = OrdersFulfillmentInboxEvent.objects.create(
            event_id=uuid.uuid4(),
            authorization_ref=self.shipment.source_authorization_uuid_ref,
            vendor_order_ref=self.shipment.source_vendor_order_ref,
            generation=self.shipment.source_generation,
            lifecycle_version=2,
            event_type="authorization.revoked",
            event_schema_version="1.0",
            occurred_at=timezone.now(),
            source_snapshot_schema=self.shipment.source_snapshot.get("schema", ""),
            source_snapshot_sha256=self.shipment.source_snapshot_sha256,
            payload={},
            payload_sha256="a" * 64,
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

    def test_courier_reconciliation_attestation_is_exact_immutable_and_idempotent(self):
        self.make_revocation_reconciliation_event("REVOCATION_AFTER_PICKUP_ARRIVAL")
        attempt = PickupAttempt.objects.create(
            shipment=self.shipment, assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="courier-reconcile-arrival",
            arrived_by=self.courier,
        )
        evidence, created = record_courier_reconciliation_attestation(
            actor=self.courier, pickup_attempt_reference=attempt.reference,
            outcome=CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
            idempotency_key="courier-reconcile-key",
            reason="Courier confirms the parcel was never received.",
        )
        self.assertTrue(created)
        replay, created_again = record_courier_reconciliation_attestation(
            actor=self.courier, pickup_attempt_reference=attempt.reference,
            outcome=CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
            idempotency_key="courier-reconcile-key",
            reason="Courier confirms the parcel was never received.",
        )
        self.assertFalse(created_again)
        self.assertEqual(replay.pk, evidence.pk)
        with self.assertRaises(ValidationError):
            record_courier_reconciliation_attestation(
                actor=self.operations_user, pickup_attempt_reference=attempt.reference,
                outcome=CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
                idempotency_key="wrong-courier-reconcile-key",
                reason="Not the assigned Courier.",
            )

    def test_courier_statement_alone_cannot_close_arrival_reconciliation(self):
        event = self.make_revocation_reconciliation_event("REVOCATION_AFTER_PICKUP_ARRIVAL")
        attempt = PickupAttempt.objects.create(
            shipment=self.shipment, assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="courier-only-arrival",
            arrived_by=self.courier,
        )
        record_courier_reconciliation_attestation(
            actor=self.courier, pickup_attempt_reference=attempt.reference,
            outcome=CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
            idempotency_key="courier-only-attestation",
            reason="Courier says no parcel was received.",
        )
        with self.assertRaises(ValidationError):
            recover_pre_pickup_revocation(
                event_id=event.event_id, actor=self.operations_user,
                reason="Store evidence is absent; recovery must fail closed.",
            )
        event.refresh_from_db()
        self.assignment.refresh_from_db()
        self.assertEqual(event.status, OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED)
        self.assertEqual(self.assignment.status, MissionAssignment.Status.ACCEPTED)
        self.assertEqual(LogisticsOperationsRecoveryAudit.objects.count(), 0)

    def test_pre_pickup_revocation_recovery_closes_assignment_and_audits(self):
        event = self.make_revocation_reconciliation_event()
        audit, recovered = recover_pre_pickup_revocation(
            event_id=event.event_id, actor=self.operations_user,
            reason="Operations verified that no Courier arrival or package handover occurred.",
        )
        self.assertTrue(recovered)
        self.assertEqual(audit.inbox_event_id, event.pk)
        self.assertEqual(audit.actor_id, self.operations_user.pk)
        self.assertEqual(audit.actor_role, LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR)
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.status, MissionAssignment.Status.CLOSED)
        self.assignment.mission.refresh_from_db()
        self.assertEqual(self.assignment.mission.state, "CLOSED")
        event.refresh_from_db()
        self.assertEqual(event.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(event.result_code, "RECOVERED_PRE_PICKUP_ASSIGNMENT_CLOSED")
        self.assertEqual(LogisticsOperationsRecoveryAudit.objects.count(), 1)
        replay, changed = recover_pre_pickup_revocation(
            event_id=event.event_id, actor=self.operations_user, reason="Idempotent replay.",
        )
        self.assertFalse(changed)
        self.assertEqual(replay.pk, audit.pk)
        self.assertEqual(LogisticsOperationsRecoveryAudit.objects.count(), 1)

    def test_pre_pickup_recovery_requires_operations_closure_permission(self):
        event = self.make_revocation_reconciliation_event()
        membership = self.operations_user.logistics_operations_membership
        membership.role = LogisticsOperationsMembership.Role.DISPATCH_OPERATOR
        membership.save(update_fields=["role", "updated_at"])
        with self.assertRaises(ValidationError):
            recover_pre_pickup_revocation(
                event_id=event.event_id, actor=self.operations_user,
                reason="Attempt without closure authority.",
            )
        event.refresh_from_db()
        self.assignment.refresh_from_db()
        self.assertEqual(event.status, OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED)
        self.assertEqual(self.assignment.status, MissionAssignment.Status.ACCEPTED)
        self.assertEqual(LogisticsOperationsRecoveryAudit.objects.count(), 0)

    def test_pre_pickup_recovery_refuses_any_recorded_pickup_arrival(self):
        event = self.make_revocation_reconciliation_event()
        PickupAttempt.objects.create(
            shipment=self.shipment, assignment=self.assignment,
            courier_principal_ref=self.assignment.courier_principal_ref,
            idempotency_key="recovery-arrival-must-block", arrived_by=self.courier,
        )
        with self.assertRaises(ValidationError):
            recover_pre_pickup_revocation(
                event_id=event.event_id, actor=self.operations_user,
                reason="Must not resolve physical ambiguity.",
            )
        event.refresh_from_db()
        self.assignment.refresh_from_db()
        self.assertEqual(event.status, OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED)
        self.assertEqual(self.assignment.status, MissionAssignment.Status.ACCEPTED)
        self.assertEqual(LogisticsOperationsRecoveryAudit.objects.count(), 0)

class MultiShipmentAssignmentClosureTests(TestCase):
    def setUp(self):
        import hashlib
        import json
        from datetime import timedelta
        from django.utils import timezone
        from logistics.missions.models import Mission
        from logistics.missions.services import create_mission_with_manifest
        from logistics.missions.dispatch import accept_mission_offer
        from logistics.tests.test_dispatch import FakeEligibilityProvider
        from logistics.missions.dispatch import issue_mission_offer
        from logistics.shipments.services import resolve_or_create_shipment

        self.courier = User.objects.create_user(
            mobile="+989121239812", password="test-password"
        )
        self.operations_user = User.objects.create_user(
            mobile="+989121239811", password="test-password"
        )
        LogisticsOperationsMembership.objects.create(
            user=self.operations_user,
            role=LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
        )
        shipment_refs = []
        self.shipments = []
        for n in (811, 812):
            snapshot = {
                "schema": "pinmarket.vendor-order-fulfillment/v1",
                "order": {"id": n * 10},
                "vendor_order": {"id": n * 10 + 1, "store_id": n * 10 + 2},
                "store": {"id": n * 10 + 2},
                "items": [{"product_id": n * 10 + 3, "quantity": 1}],
            }
            raw = json.dumps(
                snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode()
            shipment, _ = resolve_or_create_shipment(
                source_authorization_uuid_ref=uuid.uuid5(uuid.NAMESPACE_URL, f"pinmarket:test:multi-closure-auth:{n}"),
                source_authorization_ref=str(n * 100 + 1),
                source_vendor_order_ref=str(n * 10 + 1),
                source_order_ref=str(n * 10),
                source_store_ref=str(n * 10 + 2),
                source_generation=1,
                source_idempotency_key=f"multi-closure-auth-{n}",
                source_authorization_status="ACTIVE",
                source_snapshot=snapshot,
                source_snapshot_sha256=hashlib.sha256(raw).hexdigest(),
            )
            self.shipments.append(shipment)
            shipment_refs.append(str(shipment.reference))

        mission, manifest, _ = create_mission_with_manifest(
            idempotency_key="multi-closure-mission",
            shipment_references=shipment_refs,
        )
        offer, _ = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="multi-closure-offer",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=FakeEligibilityProvider(),
        )
        self.assignment, _ = accept_mission_offer(
            offer_reference=offer.reference,
            authenticated_courier_principal_ref=str(self.courier.pk),
            idempotency_key="multi-closure-accept",
        )
        self.assertEqual(self.assignment.manifest_revision_id, manifest.pk)

    def test_courier_lock_scope_includes_sibling_manifest_shipments(self):
        from django.db import transaction
        with transaction.atomic():
            _mission, assignment, locked_shipments = _lock_courier_assignment(
                self.assignment.reference,
                str(self.courier.pk),
                shipment_ids=[self.shipments[0].pk],
            )
            self.assertEqual(assignment.pk, self.assignment.pk)
            self.assertEqual(
                sorted(locked_shipments), sorted(shipment.pk for shipment in self.shipments)
            )

    def test_one_unresolved_shipment_blocks_closure_of_multi_shipment_assignment(self):
        unresolved = self.shipments[1]
        PickupAttempt.objects.create(
            shipment=unresolved,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="multi-closure-unresolved-arrival",
            arrived_by=self.courier,
        )
        assignment, closed = close_assignment_before_pickup(
            assignment_reference=self.assignment.reference,
            actor=self.operations_user,
        )
        self.assertFalse(closed)
        self.assertEqual(
            assignment.status, MissionAssignment.Status.RECONCILIATION_REQUIRED
        )
        self.assertFalse(
            PickupAttempt.objects.filter(
                assignment=self.assignment, shipment=self.shipments[0]
            ).exists()
        )
        self.assertTrue(
            PickupAttempt.objects.filter(
                assignment=self.assignment, shipment=unresolved
            ).exists()
        )



    def test_confirmed_custody_on_one_shipment_blocks_mixed_manifest_closure(self):
        from logistics.pickup.models import CourierReceipt, ShipmentCustody

        shipment = self.shipments[0]
        attempt = PickupAttempt.objects.create(
            shipment=shipment,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="multi-closure-confirmed-arrival",
            arrived_by=self.courier,
        )
        receipt = CourierReceipt.objects.create(
            pickup_attempt=attempt,
            store_handover_ref="multi-closure-store-handover",
            received_by=self.courier,
            idempotency_key="multi-closure-confirmed-receipt",
        )
        ShipmentCustody.objects.create(
            shipment=shipment,
            pickup_attempt=attempt,
            courier_receipt=receipt,
            assignment=self.assignment,
            courier_principal_ref=str(self.courier.pk),
            store_handover_ref="multi-closure-store-handover",
        )

        assignment, closed = close_assignment_before_pickup(
            assignment_reference=self.assignment.reference,
            actor=self.operations_user,
        )
        self.assertFalse(closed)
        self.assertEqual(assignment.status, MissionAssignment.Status.CLOSING)
        self.assertFalse(
            PickupAttempt.objects.filter(
                assignment=self.assignment, shipment=self.shipments[1]
            ).exists()
        )

    def test_successful_multi_shipment_recovery_audits_manifest_and_resolves_sibling_event(self):
        def make_event(shipment, event_lifecycle_version):
            event = OrdersFulfillmentInboxEvent.objects.create(
                event_id=uuid.uuid4(),
                authorization_ref=shipment.source_authorization_uuid_ref,
                vendor_order_ref=shipment.source_vendor_order_ref,
                generation=shipment.source_generation,
                lifecycle_version=event_lifecycle_version,
                event_type="authorization.revoked",
                event_schema_version="1.0",
                occurred_at=timezone.now(),
                source_snapshot_schema=shipment.source_snapshot.get("schema", ""),
                source_snapshot_sha256=shipment.source_snapshot_sha256,
                payload={},
                payload_sha256=(str(event_lifecycle_version) * 64)[:64],
            )
            event.status = OrdersFulfillmentInboxEvent.Status.PROCESSING
            event.lease_token = uuid.uuid4()
            event.lease_expires_at = timezone.now()
            event.save(update_fields=["status", "lease_token", "lease_expires_at"])
            event.status = OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED
            event.last_error_code = "REVOCATION_AFTER_ASSIGNMENT"
            event.result_code = "RECONCILIATION_REQUIRED"
            event.shipment_reference = shipment.reference
            event.lease_token = None
            event.lease_expires_at = None
            event.save(update_fields=[
                "status", "last_error_code", "result_code", "shipment_reference",
                "lease_token", "lease_expires_at",
            ])
            return event

        primary_event = make_event(self.shipments[0], 2)
        sibling_event = make_event(self.shipments[1], 2)

        audit, recovered = recover_pre_pickup_revocation(
            event_id=primary_event.event_id,
            actor=self.operations_user,
            reason="Operations verified that the entire sealed Assignment manifest remained pre-pickup.",
        )

        self.assertTrue(recovered)
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.status, MissionAssignment.Status.CLOSED)
        self.assertEqual(len(audit.evidence_manifest["items"]), 2)
        self.assertEqual(
            [item["shipment_reference"] for item in audit.evidence_manifest["items"]],
            [str(self.shipments[0].reference), str(self.shipments[1].reference)],
        )
        self.assertEqual(
            [item["pickup_attempts"] for item in audit.evidence_manifest["items"]],
            [[], []],
        )

        sibling_event.refresh_from_db()
        self.assertEqual(sibling_event.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(
            sibling_event.result_code,
            "RECOVERED_SIBLING_EVENT_AFTER_FULL_MANIFEST_CLOSE",
        )
        sibling_audit = LogisticsOperationsRecoveryAudit.objects.get(inbox_event=sibling_event)
        self.assertEqual(sibling_audit.action_code, "REVOCATION_SIBLING_RESOLVED_BY_MANIFEST_CLOSE")
        self.assertEqual(sibling_audit.evidence_manifest, audit.evidence_manifest)
        self.assertEqual(LogisticsOperationsRecoveryAudit.objects.count(), 2)

        audit.evidence_manifest["items"].clear()
        with self.assertRaises(ValidationError):
            audit.save()

    def test_bilateral_multi_shipment_recovery_records_each_attempt_and_resolves_sibling(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from stores.models import StorePackageHandover, StorePackageNonHandoverAttestation

        def make_event(shipment):
            event = OrdersFulfillmentInboxEvent.objects.create(
                event_id=uuid.uuid4(),
                authorization_ref=shipment.source_authorization_uuid_ref,
                vendor_order_ref=shipment.source_vendor_order_ref,
                generation=shipment.source_generation,
                lifecycle_version=2,
                event_type="authorization.revoked",
                event_schema_version="1.0",
                occurred_at=timezone.now(),
                source_snapshot_schema=shipment.source_snapshot.get("schema", ""),
                source_snapshot_sha256=shipment.source_snapshot_sha256,
                payload={},
                payload_sha256="b" * 64,
            )
            event.status = OrdersFulfillmentInboxEvent.Status.PROCESSING
            event.lease_token = uuid.uuid4()
            event.lease_expires_at = timezone.now()
            event.save(update_fields=["status", "lease_token", "lease_expires_at"])
            event.status = OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED
            event.last_error_code = "REVOCATION_AFTER_PICKUP_ARRIVAL"
            event.result_code = "RECONCILIATION_REQUIRED"
            event.shipment_reference = shipment.reference
            event.lease_token = None
            event.lease_expires_at = None
            event.save(update_fields=[
                "status", "last_error_code", "result_code", "shipment_reference",
                "lease_token", "lease_expires_at",
            ])
            return event

        primary_event = make_event(self.shipments[0])
        sibling_event = make_event(self.shipments[1])

        attempts = []
        for index, shipment in enumerate(self.shipments, start=1):
            attempt = PickupAttempt.objects.create(
                shipment=shipment,
                assignment=self.assignment,
                courier_principal_ref=str(self.courier.pk),
                idempotency_key=f"multi-bilateral-arrival-{index}",
                arrived_by=self.courier,
            )
            attempts.append(attempt)
            record_courier_reconciliation_attestation(
                actor=self.courier,
                pickup_attempt_reference=attempt.reference,
                outcome=CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
                idempotency_key=f"multi-bilateral-courier-evidence-{index}",
                reason="Assigned Courier confirms this exact parcel was not received.",
            )

        store_rows = {
            str(attempt.reference): SimpleNamespace(pk=9000 + index)
            for index, attempt in enumerate(attempts, start=1)
        }
        attempts_by_ref = {str(attempt.reference): attempt for attempt in attempts}

        class EvidenceQuery:
            def __init__(self, row=None, resolve_store_evidence=True):
                self.row = row
                self.resolve_store_evidence = resolve_store_evidence

            def filter(self, **kwargs):
                if not self.resolve_store_evidence:
                    return EvidenceQuery(resolve_store_evidence=False)
                attempt_ref = kwargs.get("pickup_attempt_ref")
                attempt = attempts_by_ref.get(attempt_ref)
                if attempt is None:
                    return EvidenceQuery()
                shipment = attempt.shipment
                expected = {
                    "store_id": int(shipment.source_store_ref),
                    "fulfillment_authorization_id": int(shipment.source_authorization_ref),
                    "shipment_ref": str(shipment.reference),
                    "pickup_attempt_ref": str(attempt.reference),
                    "courier_principal_ref": attempt.courier_principal_ref,
                }
                if any(kwargs.get(key) != value for key, value in expected.items()):
                    return EvidenceQuery()
                return EvidenceQuery(store_rows.get(attempt_ref))

            def select_for_update(self, *args, **kwargs):
                return self

            def select_related(self, *args, **kwargs):
                return self

            def first(self):
                return self.row

            def exists(self):
                return self.row is not None

        nonhandover_manager = StorePackageNonHandoverAttestation.objects
        handover_manager = StorePackageHandover.objects

        with (
            patch.object(nonhandover_manager, "get_queryset", return_value=EvidenceQuery()),
            patch.object(
                handover_manager, "get_queryset",
                return_value=EvidenceQuery(resolve_store_evidence=False),
            ),
        ):
            audit, recovered = recover_pre_pickup_revocation(
                event_id=primary_event.event_id,
                actor=self.operations_user,
                reason="Both Store and assigned Courier supplied matching non-handover evidence for every manifest attempt.",
            )

        self.assertTrue(recovered)
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.status, MissionAssignment.Status.CLOSED)
        entries = audit.evidence_manifest["items"]
        self.assertEqual(len(entries), 2)
        self.assertEqual(
            [len(entry["pickup_attempts"]) for entry in entries],
            [1, 1],
        )
        for entry, attempt in zip(entries, attempts):
            evidence = entry["pickup_attempts"][0]
            self.assertEqual(evidence["pickup_attempt_reference"], str(attempt.reference))
            self.assertIsNotNone(evidence["store_nonhandover_attestation_id"])
            self.assertIsNotNone(evidence["courier_attestation_id"])
            self.assertEqual(
                evidence["courier_outcome"],
                CourierPickupReconciliationAttestation.Outcome.NOT_RECEIVED,
            )

        sibling_event.refresh_from_db()
        self.assertEqual(sibling_event.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        sibling_audit = LogisticsOperationsRecoveryAudit.objects.get(inbox_event=sibling_event)
        self.assertEqual(sibling_audit.evidence_manifest, audit.evidence_manifest)
