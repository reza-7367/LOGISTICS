from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import uuid

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection, transaction
from django.test import TestCase, TransactionTestCase

from logistics.integrations.models import OrdersFulfillmentInboxEvent
from logistics.integrations.recovery import _lock_recovery_inbox_set

from logistics.operations.models import LogisticsOperationsMembership
from logistics.operations.services import (
    ASSIGNMENT_CLOSE,
    AUDIT_READ,
    DISPATCH_MANAGE,
    has_permission,
)

User = get_user_model()


class RecoveryInboxLockConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def test_two_postgresql_recovery_lockers_use_one_deterministic_inbox_order(self):
        if connection.vendor != "postgresql":
            self.skipTest("Recovery lock-order proof requires PostgreSQL.")

        first = OrdersFulfillmentInboxEvent.objects.create(
            event_id=uuid.uuid4(),
            authorization_ref=uuid.uuid4(),
            generation=1,
            lifecycle_version=2,
            event_type="authorization.revoked",
            event_schema_version="1.0",
            payload={"event": "lock-order-1"},
            payload_sha256="1" * 64,
        )
        second = OrdersFulfillmentInboxEvent.objects.create(
            event_id=uuid.uuid4(),
            authorization_ref=uuid.uuid4(),
            generation=1,
            lifecycle_version=2,
            event_type="authorization.revoked",
            event_schema_version="1.0",
            payload={"event": "lock-order-2"},
            payload_sha256="2" * 64,
        )
        event_ids = [first.pk, second.pk]
        barrier = Barrier(2)

        def lock_pair(requested_ids):
            close_old_connections()
            try:
                with transaction.atomic():
                    barrier.wait(timeout=5)
                    locked = _lock_recovery_inbox_set(event_ids=requested_ids)
                    self.assertEqual([row.pk for row in locked], sorted(event_ids))
                    return [row.pk for row in locked]
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            future_a = executor.submit(lock_pair, [second.pk, first.pk])
            future_b = executor.submit(lock_pair, [first.pk, second.pk])
            result_a = future_a.result(timeout=10)
            result_b = future_b.result(timeout=10)

        self.assertEqual(result_a, sorted(event_ids))
        self.assertEqual(result_b, sorted(event_ids))


class LogisticsOperationsPermissionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            mobile="+989121239850", password="test-password"
        )

    def grant(self, role, active=True):
        return LogisticsOperationsMembership.objects.create(
            user=self.user, role=role, is_active=active
        )

    def test_logistics_admin_has_all_v1_permissions(self):
        self.grant(LogisticsOperationsMembership.Role.LOGISTICS_ADMIN)
        for permission in (DISPATCH_MANAGE, ASSIGNMENT_CLOSE, AUDIT_READ):
            with self.subTest(permission=permission):
                self.assertTrue(has_permission(actor=self.user, permission=permission))

    def test_dispatch_operator_can_manage_dispatch_but_cannot_close_assignment(self):
        self.grant(LogisticsOperationsMembership.Role.DISPATCH_OPERATOR)
        self.assertTrue(has_permission(actor=self.user, permission=DISPATCH_MANAGE))
        self.assertFalse(has_permission(actor=self.user, permission=ASSIGNMENT_CLOSE))
        self.assertFalse(has_permission(actor=self.user, permission=AUDIT_READ))

    def test_dispatch_supervisor_can_approve_closure(self):
        self.grant(LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR)
        self.assertTrue(has_permission(actor=self.user, permission=ASSIGNMENT_CLOSE))

    def test_auditor_is_read_only(self):
        self.grant(LogisticsOperationsMembership.Role.LOGISTICS_AUDITOR)
        self.assertTrue(has_permission(actor=self.user, permission=AUDIT_READ))
        self.assertFalse(has_permission(actor=self.user, permission=DISPATCH_MANAGE))
        self.assertFalse(has_permission(actor=self.user, permission=ASSIGNMENT_CLOSE))

    def test_missing_or_inactive_membership_fails_closed(self):
        self.assertFalse(has_permission(actor=self.user, permission=ASSIGNMENT_CLOSE))
        self.grant(LogisticsOperationsMembership.Role.LOGISTICS_ADMIN, active=False)
        self.assertFalse(has_permission(actor=self.user, permission=ASSIGNMENT_CLOSE))

    def test_inactive_accounts_user_fails_closed(self):
        self.grant(LogisticsOperationsMembership.Role.LOGISTICS_ADMIN)
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self.assertFalse(has_permission(actor=self.user, permission=ASSIGNMENT_CLOSE))
