from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse

from logistics.operations.models import LogisticsOperationsMembership
from logistics.operations.services import grant_or_update_membership

User = get_user_model()


class LogisticsMembershipManagementTests(TestCase):
    def setUp(self):
        self.platform_admin = User.objects.create_superuser(
            mobile="+989121239860", password="test-password"
        )
        self.staff_user = User.objects.create_user(
            mobile="+989121239861",
            password="test-password",
            is_staff=True,
        )
        self.target = User.objects.create_user(
            mobile="+989121239862", password="test-password"
        )

    def grant(self, *, user, role, is_active=True):
        return grant_or_update_membership(
            user=user,
            role=role,
            is_active=is_active,
            actor=self.platform_admin,
        )

    def test_only_active_platform_superuser_can_manage_memberships(self):
        with self.assertRaises(PermissionDenied):
            grant_or_update_membership(
                user=self.target,
                role=LogisticsOperationsMembership.Role.DISPATCH_OPERATOR,
                is_active=True,
                actor=self.staff_user,
            )

        inactive_admin = User.objects.create_superuser(
            mobile="+989121239863",
            password="test-password",
            is_active=False,
        )
        with self.assertRaises(PermissionDenied):
            grant_or_update_membership(
                user=self.target,
                role=LogisticsOperationsMembership.Role.DISPATCH_OPERATOR,
                is_active=True,
                actor=inactive_admin,
            )

    def test_superuser_can_create_and_update_membership(self):
        membership = self.grant(
            user=self.target,
            role=LogisticsOperationsMembership.Role.DISPATCH_OPERATOR,
        )
        self.assertEqual(membership.user, self.target)
        self.assertTrue(membership.is_active)

        updated = self.grant(
            user=self.target,
            role=LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
        )
        self.assertEqual(updated.pk, membership.pk)
        self.assertEqual(
            updated.role,
            LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
        )

    def test_last_active_logistics_admin_cannot_be_demoted_or_deactivated(self):
        self.grant(
            user=self.target,
            role=LogisticsOperationsMembership.Role.LOGISTICS_ADMIN,
        )
        with self.assertRaises(ValidationError):
            self.grant(
                user=self.target,
                role=LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR,
            )
        with self.assertRaises(ValidationError):
            self.grant(
                user=self.target,
                role=LogisticsOperationsMembership.Role.LOGISTICS_ADMIN,
                is_active=False,
            )

    def test_another_admin_must_exist_before_current_admin_can_be_removed(self):
        self.grant(
            user=self.target,
            role=LogisticsOperationsMembership.Role.LOGISTICS_ADMIN,
        )
        self.grant(
            user=self.platform_admin,
            role=LogisticsOperationsMembership.Role.LOGISTICS_ADMIN,
        )
        membership = self.grant(
            user=self.target,
            role=LogisticsOperationsMembership.Role.DISPATCH_OPERATOR,
        )
        self.assertEqual(
            membership.role,
            LogisticsOperationsMembership.Role.DISPATCH_OPERATOR,
        )

    def test_inactive_accounts_user_cannot_receive_active_membership(self):
        inactive_user = User.objects.create_user(
            mobile="+989121239864",
            password="test-password",
            is_active=False,
        )
        with self.assertRaises(ValidationError):
            self.grant(
                user=inactive_user,
                role=LogisticsOperationsMembership.Role.LOGISTICS_AUDITOR,
            )

    def test_unknown_role_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.grant(user=self.target, role="ROOT")

    def test_admin_membership_screen_is_superuser_only(self):
        self.client.force_login(self.staff_user)
        url = reverse("admin:logistics_logisticsoperationsmembership_changelist")
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.platform_admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_memberships_cannot_be_deleted_from_admin(self):
        self.grant(
            user=self.target,
            role=LogisticsOperationsMembership.Role.LOGISTICS_AUDITOR,
        )
        model_admin = admin.site._registry[LogisticsOperationsMembership]
        request = type("Request", (), {"user": self.platform_admin})()
        self.assertFalse(model_admin.has_delete_permission(request))
