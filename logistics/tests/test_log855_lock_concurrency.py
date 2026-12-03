"""Populated PostgreSQL proof for the shared LOG-855 manifest lock protocol."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
import hashlib
import json
import uuid

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection
from django.test import TransactionTestCase
from django.utils import timezone

from logistics.integrations.models import OrdersFulfillmentInboxEvent
from logistics.integrations.recovery import recover_pre_pickup_revocation
from logistics.missions.dispatch import accept_mission_offer, issue_mission_offer
from logistics.missions.models import Mission
from logistics.missions.services import create_mission_with_manifest
from logistics.operations.models import LogisticsOperationsMembership
from logistics.pickup.models import PickupAttempt
from logistics.pickup.services import record_courier_arrival
from logistics.shipments.services import resolve_or_create_shipment
from logistics.tests.test_dispatch import FakeEligibilityProvider


User = get_user_model()


class RecoveryCourierManifestLockConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        if connection.vendor != "postgresql":
            self.skipTest("LOG-855 lock-order proof requires populated PostgreSQL.")
        self.courier = User.objects.create_user(
            mobile="+989121238801", password="test-password"
        )
        self.operations_user = User.objects.create_user(
            mobile="+989121238802", password="test-password"
        )
        LogisticsOperationsMembership.objects.create(
            user=self.operations_user,
            role=LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
        )

        shipments = []
        for number in (9881, 9882):
            snapshot = {
                "schema": "pinmarket.vendor-order-fulfillment/v1",
                "order": {"id": number * 10},
                "vendor_order": {"id": number * 10 + 1, "store_id": number * 10 + 2},
                "store": {"id": number * 10 + 2},
                "items": [{"product_id": number * 10 + 3, "quantity": 1}],
            }
            raw = json.dumps(
                snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode()
            shipment, _ = resolve_or_create_shipment(
                source_authorization_uuid_ref=uuid.uuid5(
                    uuid.NAMESPACE_URL, f"pinmarket:test:log855-concurrency:{number}"
                ),
                source_authorization_ref=str(number * 100 + 1),
                source_vendor_order_ref=str(number * 10 + 1),
                source_order_ref=str(number * 10),
                source_store_ref=str(number * 10 + 2),
                source_generation=1,
                source_idempotency_key=f"log855-concurrency-auth-{number}",
                source_authorization_status="ACTIVE",
                source_snapshot=snapshot,
                source_snapshot_sha256=hashlib.sha256(raw).hexdigest(),
            )
            shipments.append(shipment)
        self.shipment_a, self.shipment_b = shipments

        mission, _manifest, _ = create_mission_with_manifest(
            idempotency_key="log855-concurrency-mission",
            shipment_references=[
                str(self.shipment_a.reference), str(self.shipment_b.reference)
            ],
        )
        offer, _ = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="log855-concurrency-offer",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=FakeEligibilityProvider(),
        )
        self.assignment, _ = accept_mission_offer(
            offer_reference=offer.reference,
            authenticated_courier_principal_ref=str(self.courier.pk),
            idempotency_key="log855-concurrency-accept",
        )
        self.event = OrdersFulfillmentInboxEvent.objects.create(
            event_id=uuid.uuid4(),
            authorization_ref=self.shipment_a.source_authorization_uuid_ref,
            vendor_order_ref=self.shipment_a.source_vendor_order_ref,
            generation=self.shipment_a.source_generation,
            lifecycle_version=2,
            event_type="authorization.revoked",
            event_schema_version="1.0",
            occurred_at=timezone.now(),
            source_snapshot_schema=self.shipment_a.source_snapshot.get("schema", ""),
            source_snapshot_sha256=self.shipment_a.source_snapshot_sha256,
            payload={},
            payload_sha256="d" * 64,
        )
        self.event.status = OrdersFulfillmentInboxEvent.Status.PROCESSING
        self.event.lease_token = uuid.uuid4()
        self.event.lease_expires_at = timezone.now()
        self.event.save(update_fields=["status", "lease_token", "lease_expires_at"])
        self.event.status = OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED
        self.event.last_error_code = "REVOCATION_AFTER_ASSIGNMENT"
        self.event.result_code = "RECONCILIATION_REQUIRED"
        self.event.shipment_reference = self.shipment_a.reference
        self.event.lease_token = None
        self.event.lease_expires_at = None
        self.event.save(update_fields=[
            "status", "last_error_code", "result_code", "shipment_reference",
            "lease_token", "lease_expires_at",
        ])

    def test_recovery_and_courier_on_sibling_shipments_finish_without_deadlock(self):
        barrier = Barrier(2)

        def run_recovery():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                _audit, changed = recover_pre_pickup_revocation(
                    event_id=self.event.event_id,
                    actor=self.operations_user,
                    reason="Concurrent manifest-lock protocol proof.",
                )
                return ("recovered" if changed else "replayed", None)
            except ValidationError:
                return ("blocked", None)
            except Exception as exc:
                return ("unexpected_error", repr(exc))
            finally:
                close_old_connections()

        def run_courier():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                _attempt, created = record_courier_arrival(
                    actor=self.courier,
                    assignment_reference=self.assignment.reference,
                    shipment_reference=self.shipment_b.reference,
                    idempotency_key="log855-concurrency-courier-arrival",
                )
                return ("arrived" if created else "replayed", None)
            except ValidationError:
                return ("blocked", None)
            except Exception as exc:
                return ("unexpected_error", repr(exc))
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            recovery_future = pool.submit(run_recovery)
            courier_future = pool.submit(run_courier)
            recovery_result = recovery_future.result(timeout=20)
            courier_result = courier_future.result(timeout=20)

        self.assertNotEqual(recovery_result[0], "unexpected_error", recovery_result[1])
        self.assertNotEqual(courier_result[0], "unexpected_error", courier_result[1])
        self.assertIn(recovery_result[0], {"recovered", "blocked"})
        self.assertIn(courier_result[0], {"arrived", "blocked"})
        self.assertFalse(
            recovery_result[0] == "recovered" and courier_result[0] == "arrived",
            "Recovery and Courier must not both win the same manifest race.",
        )

        self.assignment.refresh_from_db()
        self.event.refresh_from_db()
        courier_attempt_exists = PickupAttempt.objects.filter(
            assignment=self.assignment, shipment=self.shipment_b
        ).exists()
        if recovery_result[0] == "recovered":
            self.assertEqual(self.assignment.status, "CLOSED")
            self.assertEqual(self.event.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
            self.assertFalse(courier_attempt_exists)
        else:
            self.assertEqual(courier_result[0], "arrived")
            self.assertTrue(courier_attempt_exists)
            self.assertEqual(
                self.event.status,
                OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED,
            )
