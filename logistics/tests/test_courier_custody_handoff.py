from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import DatabaseError, close_old_connections, connection, transaction
from django.core.exceptions import ValidationError
from django.test import TestCase, TransactionTestCase
from unittest import skipUnless
from unittest.mock import patch
from django.utils import timezone

from logistics.missions.dispatch import accept_mission_offer
from logistics.missions.dispatch_models import MissionAssignment
from logistics.missions.assignment_services import close_assignment_before_pickup
from logistics.missions.services import create_mission_with_manifest
from logistics.pickup.handoff_models import (
    CourierCustodyHandoff, CourierCustodyHandoffAssertion, CourierCustodyTransfer,
)
from logistics.pickup.handoff_services import (
    initiate_courier_custody_handoff, record_courier_custody_handoff_assertion,
)
from logistics.pickup.models import CourierReceipt, PickupAttempt, ShipmentCustody
from logistics.operations.models import LogisticsOperationsMembership

from .test_dispatch import MissionDispatchFixture


User = get_user_model()


class CourierCustodyHandoffTests(TestCase):
    def setUp(self):
        self.fixture = MissionDispatchFixture()
        self.releasing_courier = User.objects.create_user(
            mobile="+989121238701", password="test-password"
        )
        self.receiving_courier = User.objects.create_user(
            mobile="+989121238702", password="test-password"
        )
        source_mission, _, self.shipment = self.fixture.make_mission(870)
        source_offer, _ = self.fixture.issue(
            source_mission, str(self.releasing_courier.pk), "handoff-source-offer"
        )
        self.source_assignment, _ = accept_mission_offer(
            offer_reference=source_offer.reference,
            authenticated_courier_principal_ref=str(self.releasing_courier.pk),
            idempotency_key="handoff-source-accept",
        )

        attempt = PickupAttempt.objects.create(
            shipment=self.shipment,
            assignment=self.source_assignment,
            courier_principal_ref=str(self.releasing_courier.pk),
            idempotency_key="handoff-initial-arrival",
            arrived_by=self.releasing_courier,
        )
        receipt = CourierReceipt.objects.create(
            pickup_attempt=attempt,
            store_handover_ref="handoff-initial-store-proof",
            received_by=self.releasing_courier,
            idempotency_key="handoff-initial-receipt",
        )
        self.root_custody = ShipmentCustody.objects.create(
            shipment=self.shipment,
            pickup_attempt=attempt,
            courier_receipt=receipt,
            assignment=self.source_assignment,
            courier_principal_ref=str(self.releasing_courier.pk),
            store_handover_ref="handoff-initial-store-proof",
        )

        receiving_mission, receiving_manifest, _ = create_mission_with_manifest(
            idempotency_key="handoff-receiver-mission",
            shipment_references=[str(self.shipment.reference)],
        )
        self.assertTrue(receiving_manifest.is_sealed)
        receiver_offer, _ = self.fixture.issue(
            receiving_mission, str(self.receiving_courier.pk), "handoff-receiver-offer"
        )
        self.receiving_assignment, _ = accept_mission_offer(
            offer_reference=receiver_offer.reference,
            authenticated_courier_principal_ref=str(self.receiving_courier.pk),
            idempotency_key="handoff-receiver-accept",
        )


    def start(self):
        return initiate_courier_custody_handoff(
            actor=self.releasing_courier,
            shipment_reference=self.shipment.reference,
            receiving_assignment_reference=self.receiving_assignment.reference,
            idempotency_key="handoff-start-1",
        )

    def assert_holders(self, expected):
        latest = CourierCustodyTransfer.objects.filter(shipment=self.shipment).order_by("-sequence").first()
        actual = latest.to_courier_principal_ref if latest else self.root_custody.courier_principal_ref
        self.assertEqual(actual, expected)

    def test_two_independent_assertions_complete_one_append_only_transfer(self):
        handoff, created = self.start()
        self.assertTrue(created)
        release, transfer, changed = record_courier_custody_handoff_assertion(
            actor=self.releasing_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-release-1",
        )
        self.assertTrue(changed)
        self.assertIsNone(transfer)
        self.assert_holders(str(self.releasing_courier.pk))

        receipt, transfer, changed = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-receipt-1",
        )
        self.assertTrue(changed)
        self.assertEqual(transfer.sequence, 1)
        self.assertEqual(transfer.prior_custody_id, self.root_custody.pk)
        self.assertIsNone(transfer.prior_transfer_id)
        self.assertEqual(transfer.from_courier_principal_ref, str(self.releasing_courier.pk))
        self.assertEqual(transfer.to_courier_principal_ref, str(self.receiving_courier.pk))
        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.COMPLETED)
        self.assertEqual(handoff.assertions.count(), 2)
        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 1)
        self.assert_holders(str(self.receiving_courier.pk))

    def test_completed_handoff_allows_exact_replay_of_committed_receipt_assertion(self):
        handoff, _ = self.start()
        record_courier_custody_handoff_assertion(
            actor=self.releasing_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-replay-completed-release",
        )
        first, transfer, created = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-replay-completed-receipt",
        )
        self.assertTrue(created)
        self.assertIsNotNone(transfer)
        replay, replay_transfer, replay_created = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-replay-completed-receipt",
        )
        self.assertFalse(replay_created)
        self.assertEqual(replay.pk, first.pk)
        self.assertEqual(replay_transfer.pk, transfer.pk)
        self.assertEqual(handoff.assertions.count(), 2)
        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 1)
        self.assert_holders(str(self.receiving_courier.pk))

    def test_transfer_completion_failure_rolls_back_receipt_and_allows_exact_retry(self):
        handoff, _ = self.start()
        record_courier_custody_handoff_assertion(
            actor=self.releasing_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-rollback-release",
        )

        # Simulate a database failure after the Transfer INSERT but before
        # the handoff can be marked COMPLETED. The outer atomic transaction
        # must roll back both the new RECEIPT assertion and the Transfer.
        with patch(
            "logistics.pickup.handoff_services.CourierCustodyHandoff.save",
            side_effect=DatabaseError("simulated completion persistence failure"),
        ):
            with self.assertRaises(DatabaseError):
                record_courier_custody_handoff_assertion(
                    actor=self.receiving_courier,
                    handoff_reference=handoff.reference,
                    kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
                    idempotency_key="handoff-rollback-receipt",
                )

        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.PENDING)
        self.assertEqual(handoff.assertions.count(), 1)
        self.assertFalse(
            handoff.assertions.filter(
                kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
                idempotency_key="handoff-rollback-receipt",
            ).exists()
        )
        self.assertEqual(CourierCustodyTransfer.objects.filter(handoff=handoff).count(), 0)
        self.assert_holders(str(self.releasing_courier.pk))

        # The exact same key remains usable because the failed transaction
        # did not commit an assertion or a partial Custody transfer.
        receipt, transfer, created = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-rollback-receipt",
        )
        self.assertTrue(created)
        self.assertEqual(receipt.kind, CourierCustodyHandoffAssertion.Kind.RECEIPT)
        self.assertIsNotNone(transfer)
        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.COMPLETED)
        self.assertEqual(handoff.assertions.count(), 2)
        self.assertEqual(CourierCustodyTransfer.objects.filter(handoff=handoff).count(), 1)
        self.assert_holders(str(self.receiving_courier.pk))

    def test_one_sided_assertion_does_not_transfer_custody_and_replay_is_idempotent(self):
        handoff, _ = self.start()
        first, transfer, created = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-receipt-first",
        )
        self.assertTrue(created)
        self.assertIsNone(transfer)
        replay, transfer, created = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-receipt-first",
        )
        self.assertFalse(created)
        self.assertEqual(first.pk, replay.pk)
        self.assertIsNone(transfer)
        self.assert_holders(str(self.releasing_courier.pk))
        self.assertEqual(handoff.assertions.count(), 1)

    def test_assertion_idempotency_key_reuse_with_different_assertion_is_rejected_without_mutation(self):
        handoff, _ = self.start()
        first, transfer, created = record_courier_custody_handoff_assertion(
            actor=self.releasing_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-assertion-key-reuse",
        )
        self.assertTrue(created)
        self.assertIsNone(transfer)

        with self.assertRaises(ValidationError):
            record_courier_custody_handoff_assertion(
                actor=self.receiving_courier,
                handoff_reference=handoff.reference,
                kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
                idempotency_key="handoff-assertion-key-reuse",
            )

        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.PENDING)
        self.assertEqual(handoff.assertions.count(), 1)
        self.assertEqual(
            handoff.assertions.get().pk,
            first.pk,
        )
        self.assert_holders(str(self.releasing_courier.pk))

        _, transfer, completed = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-assertion-key-reuse-corrected",
        )
        self.assertTrue(completed)
        self.assertIsNotNone(transfer)
        self.assertEqual(handoff.assertions.count(), 2)

    def test_direct_transfer_creation_requires_both_authenticated_assertions(self):
        handoff, _ = self.start()

        def attempt_direct_transfer():
            return CourierCustodyTransfer.objects.create(
                shipment=self.shipment,
                handoff=handoff,
                sequence=1,
                prior_custody=self.root_custody,
                prior_transfer=None,
                from_courier_principal_ref=str(self.releasing_courier.pk),
                to_courier_principal_ref=str(self.receiving_courier.pk),
                releasing_assignment=self.source_assignment,
                receiving_assignment=self.receiving_assignment,
            )

        with self.assertRaises(ValidationError):
            attempt_direct_transfer()
        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 0)

        record_courier_custody_handoff_assertion(
            actor=self.releasing_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-direct-transfer-release",
        )
        with self.assertRaises(ValidationError):
            attempt_direct_transfer()

        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 0)
        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.PENDING)
        self.assert_holders(str(self.releasing_courier.pk))

    def test_handoff_assertions_and_transfers_reject_mutation_and_deletion(self):
        handoff, _ = self.start()
        assertion, transfer, created = record_courier_custody_handoff_assertion(
            actor=self.releasing_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-append-only-release",
        )
        self.assertTrue(created)
        self.assertIsNone(transfer)

        with self.assertRaises(ValidationError):
            CourierCustodyHandoff.objects.filter(pk=handoff.pk).update(
                receiving_courier_principal_ref=str(self.releasing_courier.pk)
            )
        with self.assertRaises(ValidationError):
            CourierCustodyHandoff.objects.filter(pk=handoff.pk).delete()

        handoff.initiated_by = self.receiving_courier
        with self.assertRaises(ValidationError):
            handoff.save()
        handoff.refresh_from_db()
        self.assertEqual(handoff.initiated_by_id, self.releasing_courier.pk)

        handoff.status = CourierCustodyHandoff.Status.COMPLETED
        handoff.completed_at = timezone.now()
        with self.assertRaises(ValidationError):
            handoff.save()
        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.PENDING)
        self.assertIsNone(handoff.completed_at)
        with self.assertRaises(ValidationError):
            CourierCustodyHandoffAssertion.objects.filter(pk=assertion.pk).update(
                courier_principal_ref=str(self.receiving_courier.pk)
            )
        with self.assertRaises(ValidationError):
            CourierCustodyHandoffAssertion.objects.filter(pk=assertion.pk).delete()

        assertion.courier_principal_ref = str(self.receiving_courier.pk)
        with self.assertRaises(ValidationError):
            assertion.save()
        assertion.refresh_from_db()
        self.assertEqual(
            assertion.courier_principal_ref,
            str(self.releasing_courier.pk),
        )

        _, transfer, completed = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-append-only-receipt",
        )
        self.assertTrue(completed)
        self.assertIsNotNone(transfer)

        with self.assertRaises(ValidationError):
            CourierCustodyTransfer.objects.filter(pk=transfer.pk).update(
                to_courier_principal_ref=str(self.releasing_courier.pk)
            )
        with self.assertRaises(ValidationError):
            CourierCustodyTransfer.objects.filter(pk=transfer.pk).delete()

        transfer.to_courier_principal_ref = "forged-courier-principal"
        with self.assertRaises(ValidationError):
            transfer.save()
        transfer.refresh_from_db()
        self.assertEqual(
            transfer.to_courier_principal_ref,
            str(self.receiving_courier.pk),
        )
        self.assert_holders(str(self.receiving_courier.pk))

    def test_receiver_must_have_accepted_assignment_containing_exact_shipment(self):
        other_courier = User.objects.create_user(
            mobile="+989121238703", password="test-password"
        )
        other_mission, _, _ = self.fixture.make_mission(871)
        other_offer, _ = self.fixture.issue(
            other_mission, str(other_courier.pk), "handoff-wrong-manifest-offer"
        )
        other_assignment, _ = accept_mission_offer(
            offer_reference=other_offer.reference,
            authenticated_courier_principal_ref=str(other_courier.pk),
            idempotency_key="handoff-wrong-manifest-accept",
        )
        with self.assertRaises(ValidationError):
            initiate_courier_custody_handoff(
                actor=self.releasing_courier,
                shipment_reference=self.shipment.reference,
                receiving_assignment_reference=other_assignment.reference,
                idempotency_key="handoff-wrong-manifest-start",
            )
        self.assertEqual(CourierCustodyHandoff.objects.count(), 0)

    def test_only_named_receiving_courier_can_assert_receipt(self):
        handoff, _ = self.start()
        with self.assertRaises(ValidationError):
            record_courier_custody_handoff_assertion(
                actor=self.releasing_courier, handoff_reference=handoff.reference,
                kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
                idempotency_key="handoff-forged-receipt",
            )
        self.assertEqual(handoff.assertions.count(), 0)
        self.assert_holders(str(self.releasing_courier.pk))

    def test_sequential_handoffs_preserve_transfer_predecessor_chain(self):
        first_handoff, _ = self.start()
        _, _, first_transfer_created = record_courier_custody_handoff_assertion(
            actor=self.releasing_courier, handoff_reference=first_handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-chain-release-1",
        )
        self.assertTrue(first_transfer_created)
        _, first_transfer, first_changed = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier, handoff_reference=first_handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-chain-receipt-1",
        )
        self.assertTrue(first_changed)

        next_courier = User.objects.create_user(
            mobile="+989121238704", password="test-password"
        )
        next_mission, next_manifest, _ = create_mission_with_manifest(
            idempotency_key="handoff-third-leg-mission",
            shipment_references=[str(self.shipment.reference)],
        )
        self.assertTrue(next_manifest.is_sealed)
        next_offer, _ = self.fixture.issue(
            next_mission, str(next_courier.pk), "handoff-third-leg-offer"
        )
        next_assignment, _ = accept_mission_offer(
            offer_reference=next_offer.reference,
            authenticated_courier_principal_ref=str(next_courier.pk),
            idempotency_key="handoff-third-leg-accept",
        )
        second_handoff, created = initiate_courier_custody_handoff(
            actor=self.receiving_courier,
            shipment_reference=self.shipment.reference,
            receiving_assignment_reference=next_assignment.reference,
            idempotency_key="handoff-start-2",
        )
        self.assertTrue(created)
        record_courier_custody_handoff_assertion(
            actor=self.receiving_courier, handoff_reference=second_handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-chain-release-2",
        )
        _, second_transfer, changed = record_courier_custody_handoff_assertion(
            actor=next_courier, handoff_reference=second_handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-chain-receipt-2",
        )
        self.assertTrue(changed)
        self.assertEqual(second_transfer.sequence, 2)
        self.assertEqual(second_transfer.prior_transfer_id, first_transfer.pk)
        self.assertIsNone(second_transfer.prior_custody_id)
        self.assert_holders(str(next_courier.pk))

    def test_only_one_next_leg_assignment_can_be_accepted_before_handoff(self):
        with self.assertRaises(ValidationError):
            create_mission_with_manifest(
                idempotency_key="handoff-extra-next-leg-mission",
                shipment_references=[str(self.shipment.reference)],
            )

    def test_handoff_initiation_is_idempotent_but_conflicting_reuse_fails(self):
        first, created = self.start()
        self.assertTrue(created)
        replay, created = self.start()
        self.assertFalse(created)
        self.assertEqual(first.pk, replay.pk)
        with self.assertRaises(ValidationError):
            initiate_courier_custody_handoff(
                actor=self.receiving_courier,
                shipment_reference=self.shipment.reference,
                receiving_assignment_reference=self.receiving_assignment.reference,
                idempotency_key="handoff-start-1",
            )
        self.assertEqual(CourierCustodyHandoff.objects.count(), 1)


    def test_multi_shipment_handoffs_are_independent_and_partial_completion_preserves_other_holder(self):
        second_releasing = User.objects.create_user(
            mobile="+989121238705", password="test-password"
        )
        second_receiving = User.objects.create_user(
            mobile="+989121238706", password="test-password"
        )
        second_source_mission, _, second_shipment = self.fixture.make_mission(872)
        second_source_offer, _ = self.fixture.issue(
            second_source_mission, str(second_releasing.pk), "handoff-batch-source-offer"
        )
        second_source_assignment, _ = accept_mission_offer(
            offer_reference=second_source_offer.reference,
            authenticated_courier_principal_ref=str(second_releasing.pk),
            idempotency_key="handoff-batch-source-accept",
        )
        second_attempt = PickupAttempt.objects.create(
            shipment=second_shipment,
            assignment=second_source_assignment,
            courier_principal_ref=str(second_releasing.pk),
            idempotency_key="handoff-batch-arrival",
            arrived_by=second_releasing,
        )
        second_receipt = CourierReceipt.objects.create(
            pickup_attempt=second_attempt,
            store_handover_ref="handoff-batch-store-proof",
            received_by=second_releasing,
            idempotency_key="handoff-batch-receipt",
        )
        second_root = ShipmentCustody.objects.create(
            shipment=second_shipment,
            pickup_attempt=second_attempt,
            courier_receipt=second_receipt,
            assignment=second_source_assignment,
            courier_principal_ref=str(second_releasing.pk),
            store_handover_ref="handoff-batch-store-proof",
        )

        second_receiver_mission, second_receiver_manifest, _ = create_mission_with_manifest(
            idempotency_key="handoff-batch-receiver-mission",
            shipment_references=[str(second_shipment.reference)],
        )
        self.assertTrue(second_receiver_manifest.is_sealed)
        second_receiver_offer, _ = self.fixture.issue(
            second_receiver_mission, str(second_receiving.pk), "handoff-batch-receiver-offer"
        )
        second_receiver_assignment, _ = accept_mission_offer(
            offer_reference=second_receiver_offer.reference,
            authenticated_courier_principal_ref=str(second_receiving.pk),
            idempotency_key="handoff-batch-receiver-accept",
        )

        first_handoff, first_created = self.start()
        second_handoff, second_created = initiate_courier_custody_handoff(
            actor=second_releasing,
            shipment_reference=second_shipment.reference,
            receiving_assignment_reference=second_receiver_assignment.reference,
            idempotency_key="handoff-batch-start-second",
        )
        self.assertTrue(first_created)
        self.assertTrue(second_created)

        record_courier_custody_handoff_assertion(
            actor=self.releasing_courier,
            handoff_reference=first_handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-batch-first-release",
        )
        _, first_transfer, first_changed = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier,
            handoff_reference=first_handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-batch-first-receipt",
        )
        self.assertTrue(first_changed)
        self.assertIsNotNone(first_transfer)

        _, second_transfer, second_changed = record_courier_custody_handoff_assertion(
            actor=second_releasing,
            handoff_reference=second_handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-batch-second-release",
        )
        self.assertTrue(second_changed)
        self.assertIsNone(second_transfer)

        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 1)
        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=second_shipment).count(), 0)
        self.assertEqual(first_transfer.to_courier_principal_ref, str(self.receiving_courier.pk))
        self.assertEqual(second_handoff.status, CourierCustodyHandoff.Status.PENDING)
        self.assertEqual(
            CourierCustodyHandoff.objects.get(pk=second_handoff.pk).assertions.count(), 1
        )
        self.assertEqual(
            second_root.courier_principal_ref, str(second_releasing.pk)
        )
        self.assertEqual(
            CourierCustodyTransfer.objects.filter(shipment=second_shipment).count(), 0
        )

        # Completing the first Shipment must not consume or invalidate the
        # independent pending handoff for the second Shipment.
        _, second_transfer, second_receipt_changed = record_courier_custody_handoff_assertion(
            actor=second_receiving,
            handoff_reference=second_handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-batch-second-receipt",
        )
        self.assertTrue(second_receipt_changed)
        self.assertIsNotNone(second_transfer)
        self.assertEqual(second_transfer.sequence, 1)
        self.assertEqual(second_transfer.prior_custody_id, second_root.pk)
        self.assertEqual(second_transfer.to_courier_principal_ref, str(second_receiving.pk))
        self.assertEqual(
            CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 1
        )
        self.assertEqual(
            CourierCustodyTransfer.objects.filter(shipment=second_shipment).count(), 1
        )
        self.assertEqual(
            CourierCustodyHandoff.objects.get(pk=second_handoff.pk).status,
            CourierCustodyHandoff.Status.COMPLETED,
        )


    @skipUnless(connection.vendor == "postgresql", "Raw-SQL custody guard proof requires PostgreSQL.")
    def test_database_triggers_reject_raw_sql_mutation_deletion_and_unproven_transfer(self):
        handoff, _ = self.start()
        assertion, _, _ = record_courier_custody_handoff_assertion(
            actor=self.releasing_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-raw-sql-release",
        )

        def rejected(sql, params):
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(sql, params)

        rejected(
            "UPDATE logistics_couriercustodyhandoffassertion SET courier_principal_ref = %s WHERE id = %s",
            [str(self.receiving_courier.pk), assertion.pk],
        )
        rejected(
            "DELETE FROM logistics_couriercustodyhandoffassertion WHERE id = %s",
            [assertion.pk],
        )
        rejected(
            """
            INSERT INTO logistics_couriercustodyhandoffassertion (
                handoff_id, shipment_id, kind, courier_principal_ref,
                asserted_by_id, idempotency_key, request_sha256, asserted_at
            ) VALUES (%s, %s, 'RELEASE', %s, %s, %s, %s, NOW())
            """,
            [
                handoff.pk, self.shipment.pk, str(self.receiving_courier.pk),
                self.releasing_courier.pk, "handoff-raw-sql-forged-actor",
                "a" * 64,
            ],
        )
        rejected(
            "UPDATE logistics_couriercustodyhandoff SET status = %s, completed_at = NOW() WHERE id = %s",
            [CourierCustodyHandoff.Status.COMPLETED, handoff.pk],
        )
        rejected(
            """
            INSERT INTO logistics_couriercustodytransfer (
                shipment_id, handoff_id, sequence, prior_custody_id, prior_transfer_id,
                from_courier_principal_ref, to_courier_principal_ref,
                releasing_assignment_id, receiving_assignment_id, completed_at
            ) VALUES (%s, %s, 1, %s, NULL, %s, %s, %s, %s, NOW())
            """,
            [
                self.shipment.pk, handoff.pk, self.root_custody.pk,
                str(self.releasing_courier.pk), str(self.receiving_courier.pk),
                self.source_assignment.pk, self.receiving_assignment.pk,
            ],
        )
        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.PENDING)
        self.assertEqual(CourierCustodyTransfer.objects.filter(handoff=handoff).count(), 0)
        self.assert_holders(str(self.releasing_courier.pk))

    @skipUnless(connection.vendor == "postgresql", "Raw-SQL custody guard proof requires PostgreSQL.")
    def test_database_triggers_reject_raw_sql_transfer_and_handoff_history_changes(self):
        handoff, _ = self.start()
        record_courier_custody_handoff_assertion(
            actor=self.releasing_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-raw-sql-complete-release",
        )
        _, transfer, completed = record_courier_custody_handoff_assertion(
            actor=self.receiving_courier, handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
            idempotency_key="handoff-raw-sql-complete-receipt",
        )
        self.assertTrue(completed)

        def rejected(sql, params):
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(sql, params)

        rejected(
            "UPDATE logistics_couriercustodytransfer SET to_courier_principal_ref = %s WHERE id = %s",
            [str(self.releasing_courier.pk), transfer.pk],
        )
        rejected(
            "DELETE FROM logistics_couriercustodytransfer WHERE id = %s",
            [transfer.pk],
        )
        rejected(
            "UPDATE logistics_couriercustodyhandoff SET receiving_courier_principal_ref = %s WHERE id = %s",
            [str(self.releasing_courier.pk), handoff.pk],
        )
        rejected(
            "DELETE FROM logistics_couriercustodyhandoff WHERE id = %s",
            [handoff.pk],
        )
        transfer.refresh_from_db()
        handoff.refresh_from_db()
        self.assertEqual(transfer.to_courier_principal_ref, str(self.receiving_courier.pk))
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.COMPLETED)
        self.assert_holders(str(self.receiving_courier.pk))


    @skipUnless(connection.vendor == "postgresql", "Raw-SQL review-state proof requires PostgreSQL.")
    def test_database_triggers_keep_review_required_handoff_fail_closed(self):
        handoff, _ = self.start()
        handoff.status = CourierCustodyHandoff.Status.REVIEW_REQUIRED
        handoff.save(update_fields=["status"])

        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO logistics_couriercustodyhandoffassertion (
                            handoff_id, shipment_id, kind, courier_principal_ref,
                            asserted_by_id, idempotency_key, request_sha256, asserted_at
                        ) VALUES (%s, %s, 'RELEASE', %s, %s, %s, %s, NOW())
                        """,
                        [
                            handoff.pk, self.shipment.pk, str(self.releasing_courier.pk),
                            self.releasing_courier.pk, "handoff-review-raw-release",
                            "b" * 64,
                        ],
                    )
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO logistics_couriercustodytransfer (
                            shipment_id, handoff_id, sequence, prior_custody_id, prior_transfer_id,
                            from_courier_principal_ref, to_courier_principal_ref,
                            releasing_assignment_id, receiving_assignment_id, completed_at
                        ) VALUES (%s, %s, 1, %s, NULL, %s, %s, %s, %s, NOW())
                        """,
                        [
                            self.shipment.pk, handoff.pk, self.root_custody.pk,
                            str(self.releasing_courier.pk), str(self.receiving_courier.pk),
                            self.source_assignment.pk, self.receiving_assignment.pk,
                        ],
                    )
        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.REVIEW_REQUIRED)
        self.assertEqual(handoff.assertions.count(), 0)
        self.assertEqual(CourierCustodyTransfer.objects.filter(handoff=handoff).count(), 0)
        self.assert_holders(str(self.releasing_courier.pk))


    def test_review_required_handoff_rejects_both_assertions_and_preserves_current_holder(self):
        handoff, created = self.start()
        self.assertTrue(created)
        handoff.status = CourierCustodyHandoff.Status.REVIEW_REQUIRED
        handoff.save(update_fields=["status"])

        for actor, kind, key in (
            (self.releasing_courier, CourierCustodyHandoffAssertion.Kind.RELEASE, "review-release"),
            (self.receiving_courier, CourierCustodyHandoffAssertion.Kind.RECEIPT, "review-receipt"),
        ):
            with self.assertRaises(ValidationError):
                record_courier_custody_handoff_assertion(
                    actor=actor,
                    handoff_reference=handoff.reference,
                    kind=kind,
                    idempotency_key=key,
                )

        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.REVIEW_REQUIRED)
        self.assertEqual(handoff.assertions.count(), 0)
        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 0)
        self.assert_holders(str(self.releasing_courier.pk))


    def test_receiver_closed_after_initiation_cannot_complete_custody_transfer(self):
        handoff, _ = self.start()
        record_courier_custody_handoff_assertion(
            actor=self.releasing_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-receiver-closed-release",
        )

        operations_user = User.objects.create_user(
            mobile="+989121238799", password="test-password"
        )
        LogisticsOperationsMembership.objects.create(
            user=operations_user,
            role=LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
        )
        closed_assignment, changed = close_assignment_before_pickup(
            assignment_reference=self.receiving_assignment.reference,
            actor=operations_user,
        )
        self.assertTrue(changed)
        self.assertEqual(closed_assignment.status, MissionAssignment.Status.CLOSED)

        with self.assertRaises(ValidationError):
            record_courier_custody_handoff_assertion(
                actor=self.receiving_courier,
                handoff_reference=handoff.reference,
                kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
                idempotency_key="handoff-receiver-closed-receipt",
            )

        handoff.refresh_from_db()
        self.assertEqual(handoff.status, CourierCustodyHandoff.Status.PENDING)
        self.assertEqual(handoff.assertions.count(), 1)
        self.assertEqual(CourierCustodyTransfer.objects.filter(handoff=handoff).count(), 0)
        self.assert_holders(str(self.releasing_courier.pk))

    def test_source_closing_after_initiation_can_still_complete_exact_release(self):
        handoff, _ = self.start()
        self.source_assignment.status = MissionAssignment.Status.CLOSING
        self.source_assignment.save(update_fields=["status"])

        release, transfer, created = record_courier_custody_handoff_assertion(
            actor=self.releasing_courier,
            handoff_reference=handoff.reference,
            kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
            idempotency_key="handoff-source-closing-release",
        )
        self.assertTrue(created)
        self.assertIsNone(transfer)
        self.assertEqual(release.courier_principal_ref, str(self.releasing_courier.pk))



class CourierCustodyHandoffConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        if connection.vendor != "postgresql":
            self.skipTest("Courier Custody handoff row-lock proof requires PostgreSQL.")
        self.fixture = MissionDispatchFixture()
        self.releasing_courier = User.objects.create_user(
            mobile="+989121238711", password="test-password"
        )
        self.receiving_courier = User.objects.create_user(
            mobile="+989121238712", password="test-password"
        )
        source_mission, _, self.shipment = self.fixture.make_mission(8711)
        source_offer, _ = self.fixture.issue(
            source_mission, str(self.releasing_courier.pk), "handoff-race-source-offer"
        )
        self.source_assignment, _ = accept_mission_offer(
            offer_reference=source_offer.reference,
            authenticated_courier_principal_ref=str(self.releasing_courier.pk),
            idempotency_key="handoff-race-source-accept",
        )
        attempt = PickupAttempt.objects.create(
            shipment=self.shipment, assignment=self.source_assignment,
            courier_principal_ref=str(self.releasing_courier.pk),
            idempotency_key="handoff-race-arrival", arrived_by=self.releasing_courier,
        )
        receipt = CourierReceipt.objects.create(
            pickup_attempt=attempt, store_handover_ref="handoff-race-store-proof",
            received_by=self.releasing_courier, idempotency_key="handoff-race-receipt",
        )
        self.root_custody = ShipmentCustody.objects.create(
            shipment=self.shipment, pickup_attempt=attempt, courier_receipt=receipt,
            assignment=self.source_assignment,
            courier_principal_ref=str(self.releasing_courier.pk),
            store_handover_ref="handoff-race-store-proof",
        )
        receiver_mission, _, _ = create_mission_with_manifest(
            idempotency_key="handoff-race-receiver-mission",
            shipment_references=[str(self.shipment.reference)],
        )
        receiver_offer, _ = self.fixture.issue(
            receiver_mission, str(self.receiving_courier.pk), "handoff-race-receiver-offer"
        )
        self.receiving_assignment, _ = accept_mission_offer(
            offer_reference=receiver_offer.reference,
            authenticated_courier_principal_ref=str(self.receiving_courier.pk),
            idempotency_key="handoff-race-receiver-accept",
        )

    def assert_holders(self, expected):
        latest = CourierCustodyTransfer.objects.filter(
            shipment=self.shipment
        ).order_by("-sequence").first()
        actual = (
            latest.to_courier_principal_ref
            if latest
            else self.root_custody.courier_principal_ref
        )
        self.assertEqual(actual, expected)

    def _concurrently(self, calls):
        barrier = Barrier(len(calls))

        def invoke(call):
            close_old_connections()
            try:
                barrier.wait(timeout=15)
                return call()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=len(calls)) as pool:
            return list(pool.map(invoke, calls))

    def test_competing_handoff_initiations_create_at_most_one_open_attempt(self):
        def initiate(key):
            try:
                row, created = initiate_courier_custody_handoff(
                    actor=self.releasing_courier,
                    shipment_reference=self.shipment.reference,
                    receiving_assignment_reference=self.receiving_assignment.reference,
                    idempotency_key=key,
                )
                return ("created" if created else "replayed", str(row.reference))
            except ValidationError:
                return ("rejected", None)

        outcomes = self._concurrently([
            lambda: initiate("handoff-race-init-a"),
            lambda: initiate("handoff-race-init-b"),
        ])
        self.assertEqual(sorted(result[0] for result in outcomes), ["created", "rejected"])
        self.assertEqual(
            CourierCustodyHandoff.objects.filter(
                shipment=self.shipment,
                status__in=[CourierCustodyHandoff.Status.PENDING, CourierCustodyHandoff.Status.REVIEW_REQUIRED],
            ).count(),
            1,
        )

    def test_concurrent_release_and_receipt_complete_exactly_one_transfer(self):
        handoff, created = initiate_courier_custody_handoff(
            actor=self.releasing_courier,
            shipment_reference=self.shipment.reference,
            receiving_assignment_reference=self.receiving_assignment.reference,
            idempotency_key="handoff-race-start",
        )
        self.assertTrue(created)

        def assert_release():
            return record_courier_custody_handoff_assertion(
                actor=self.releasing_courier, handoff_reference=handoff.reference,
                kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
                idempotency_key="handoff-race-release",
            )

        def assert_receipt():
            return record_courier_custody_handoff_assertion(
                actor=self.receiving_courier, handoff_reference=handoff.reference,
                kind=CourierCustodyHandoffAssertion.Kind.RECEIPT,
                idempotency_key="handoff-race-receipt",
            )

        results = self._concurrently([assert_release, assert_receipt])
        self.assertTrue(all(result[2] for result in results))
        self.assertEqual(CourierCustodyHandoffAssertion.objects.filter(handoff=handoff).count(), 2)
        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 1)
        transfer = CourierCustodyTransfer.objects.get(shipment=self.shipment)
        self.assertEqual(transfer.sequence, 1)
        self.assertEqual(transfer.prior_custody_id, self.root_custody.pk)
        self.assertEqual(transfer.to_courier_principal_ref, str(self.receiving_courier.pk))

    def test_concurrent_same_assertion_idempotency_replay_creates_one_evidence_row(self):
        handoff, created = initiate_courier_custody_handoff(
            actor=self.releasing_courier,
            shipment_reference=self.shipment.reference,
            receiving_assignment_reference=self.receiving_assignment.reference,
            idempotency_key="handoff-race-replay-start",
        )
        self.assertTrue(created)

        def submit_same_release():
            return record_courier_custody_handoff_assertion(
                actor=self.releasing_courier,
                handoff_reference=handoff.reference,
                kind=CourierCustodyHandoffAssertion.Kind.RELEASE,
                idempotency_key="handoff-race-same-release",
            )

        results = self._concurrently([submit_same_release, submit_same_release])
        assertions = [result[0] for result in results]
        self.assertEqual(sorted(result[2] for result in results), [False, True])
        self.assertEqual(assertions[0].pk, assertions[1].pk)
        self.assertEqual(
            CourierCustodyHandoffAssertion.objects.filter(handoff=handoff).count(),
            1,
        )
        self.assertEqual(
            CourierCustodyHandoffAssertion.objects.filter(
                handoff=handoff,
                idempotency_key="handoff-race-same-release",
            ).count(),
            1,
        )
        self.assertEqual(CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(), 0)
        self.assertEqual(
            CourierCustodyHandoff.objects.get(pk=handoff.pk).status,
            CourierCustodyHandoff.Status.PENDING,
        )

    def test_new_receiving_assignment_does_not_take_custody_or_authorize_its_courier(self):
        # Assignment B exists and contains the Shipment, but physical Custody
        # remains with Courier A until the bilateral handoff is completed.
        self.assert_holders(str(self.releasing_courier.pk))
        self.assertEqual(
            CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(),
            0,
        )

        with self.assertRaises(ValidationError):
            initiate_courier_custody_handoff(
                actor=self.receiving_courier,
                shipment_reference=self.shipment.reference,
                receiving_assignment_reference=self.receiving_assignment.reference,
                idempotency_key="handoff-receiver-cannot-self-authorize",
            )

        self.assertEqual(CourierCustodyHandoff.objects.count(), 0)
        self.assert_holders(str(self.releasing_courier.pk))
        self.assertEqual(
            CourierCustodyTransfer.objects.filter(shipment=self.shipment).count(),
            0,
        )

