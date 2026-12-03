from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from .models import StoreEditRequest, StoreWeeklyHours

from .models import Store, StoreCategory, StoreCourierNomination, StoreEditRequest, StoreMembership, StorePackageHandover, StorePackageNonHandoverAttestation, StoreOrderReadiness, StoreReturnReceipt, StoreReturnInspection, StoreWeeklyHours, Vendor, Product
from .services import create_store, nominate_store_courier, record_store_order_readiness, record_store_package_handover, record_store_package_nonhandover_attestation, record_store_return_receipt, record_store_return_inspection, revoke_store_courier
from orders.models import Order, OrderItem, VendorOrder, VendorOrderFulfillmentAuthorization
from orders.services import authorize_vendor_order_fulfillment, revoke_vendor_order_fulfillment_authorization
from .permissions import (
    get_store_membership_or_404,
    get_user_store_or_404,
)


User = get_user_model()


def closed_weekly_hours():
    return [
        {
            "day_of_week": day,
            "status": StoreWeeklyHours.Status.CLOSED,
        }
        for day in range(7)
    ]


class CreateStoreServiceTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            mobile="+989121234567",
            password="test-password",
        )

        self.vendor = Vendor.objects.create(
            user=self.user,
            name="فروشنده تستی",
        )
        self.category = StoreCategory.objects.create(
            name="صنف تست",
            slug="test-category",
        )

    def test_create_store_creates_owner_membership(self):
        store = create_store(
            actor=self.user,
            vendor=self.vendor,
            name="فروشگاه تستی",
            slug="test-store-service",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )

        self.assertIsNotNone(store.pk)

        membership = StoreMembership.objects.get(
            store=store,
            user=self.user,
        )

        self.assertEqual(
            membership.role,
            StoreMembership.Role.OWNER,
        )

        self.assertEqual(
            store.vendor,
            self.vendor,
        )

    def test_create_store_creates_exactly_one_membership(self):
        store = create_store(
            actor=self.user,
            vendor=self.vendor,
            name="فروشگاه تستی دوم",
            slug="test-store-service-2",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )

        self.assertEqual(
            store.memberships.count(),
            1,
        )

        self.assertEqual(
            store.memberships.filter(
                role=StoreMembership.Role.OWNER
            ).count(),
            1,
        )

    def test_create_store_persists_preparation_and_courier_responsibility_independently(self):
        store = create_store(
            actor=self.user,
            vendor=self.vendor,
            name="فروشگاه با مسئولیت مستقل",
            slug="store-independent-delivery-responsibility",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            delivery_mode=Store.DELIVERY_FREE,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_STORE,
            preparation_minutes=25,
            weekly_hours_data=closed_weekly_hours(),
        )

        self.assertEqual(store.delivery_mode, Store.DELIVERY_FREE)
        self.assertEqual(
            store.courier_responsibility,
            Store.COURIER_RESPONSIBILITY_STORE,
        )
        self.assertEqual(store.preparation_minutes, 25)

    def test_create_store_requires_explicit_courier_responsibility(self):
        with self.assertRaises(ValidationError):
            create_store(
                actor=self.user,
                vendor=self.vendor,
                name="فروشگاه بدون مسئول تحویل",
                slug="store-without-delivery-responsibility",
                latitude="35.6892",
                longitude="51.3890",
                categories=[self.category],
                primary_category=self.category,
                weekly_hours_data=closed_weekly_hours(),
            )

        self.assertFalse(
            Store.objects.filter(slug="store-without-delivery-responsibility").exists()
        )

    def test_create_store_requires_complete_weekly_schedule(self):
        with self.assertRaises(ValidationError):
            create_store(
                actor=self.user,
                vendor=self.vendor,
                name="فروشگاه بدون برنامه هفتگی",
                slug="store-without-weekly-schedule",
                latitude="35.6892",
                longitude="51.3890",
                categories=[self.category],
                primary_category=self.category,
                courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            )

        self.assertFalse(
            Store.objects.filter(slug="store-without-weekly-schedule").exists()
        )

    def test_create_store_rejects_more_than_four_categories(self):
        categories = [self.category]
        for number in range(2, 6):
            categories.append(
                StoreCategory.objects.create(
                    name=f'صنف تست {number}',
                    slug=f'test-category-{number}',
                )
            )

        with self.assertRaises(ValidationError):
            create_store(
                actor=self.user,
                vendor=self.vendor,
                name='فروشگاه با پنج صنف',
                slug='store-five-categories',
                latitude="35.6892",
                longitude="51.3890",
                categories=categories,
                primary_category=self.category,
                courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
            )

        self.assertFalse(
            Store.objects.filter(slug='store-five-categories').exists()
        )

    def test_user_cannot_create_store_for_another_vendor(self):
        another_user = User.objects.create_user(
            mobile="+989121234568",
            password="test-password",
        )

        another_vendor = Vendor.objects.create(
            user=another_user,
            name="فروشنده دوم",
        )

        with self.assertRaises(PermissionDenied):
            create_store(
                actor=another_user,
                vendor=self.vendor,
                name="فروشگاه غیرمجاز",
                slug="unauthorized-store",
            )

        self.assertFalse(
            Store.objects.filter(
                slug="unauthorized-store"
            ).exists()
        )



class StoreMembershipManagementViewTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            mobile="+989121234567",
            password="test-password",
        )
        self.vendor = Vendor.objects.create(
            user=self.owner,
            name="فروشنده تست",
        )
        self.category = StoreCategory.objects.create(
            name="صنف تست",
            slug="test-category",
        )
        self.store = create_store(
            actor=self.owner,
            vendor=self.vendor,
            name="فروشگاه مدیریت اعضا",
            slug="membership-management-test",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        self.client.force_login(self.owner)

    def member_url(self):
        return reverse("stores:store_members") + f"?store={self.store.slug}"

    def test_owner_can_nominate_replace_and_revoke_store_courier(self):
        response = self.client.post(reverse("stores:store_courier_nominate"), {
            "store": self.store.slug,
            "courier_principal_ref": "pm-courier-2001",
            "expected_current_version": "0",
        })
        self.assertEqual(response.status_code, 302)
        first = StoreCourierNomination.objects.get(store=self.store)
        self.assertEqual(first.status, StoreCourierNomination.Status.ACTIVE)

        response = self.client.post(reverse("stores:store_courier_nominate"), {
            "store": self.store.slug,
            "courier_principal_ref": "pm-courier-2002",
            "expected_current_version": "1",
        })
        self.assertEqual(response.status_code, 302)
        first.refresh_from_db()
        second = StoreCourierNomination.objects.get(store=self.store, version=2)
        self.assertEqual(first.status, StoreCourierNomination.Status.REPLACED)
        self.assertEqual(first.superseded_by_id, second.pk)

        response = self.client.post(reverse("stores:store_courier_revoke"), {
            "store": self.store.slug, "expected_version": "2",
        })
        self.assertEqual(response.status_code, 302)
        second.refresh_from_db()
        self.assertEqual(second.status, StoreCourierNomination.Status.REVOKED)

    def test_manager_cannot_nominate_store_courier(self):
        manager = User.objects.create_user(mobile="+989121234568", password="test-password")
        StoreMembership.objects.create(store=self.store, user=manager, role=StoreMembership.Role.MANAGER)
        self.client.force_login(manager)
        response = self.client.post(reverse("stores:store_courier_nominate"), {
            "store": self.store.slug,
            "courier_principal_ref": "pm-courier-2001",
            "expected_current_version": "0",
        })
        self.assertEqual(response.status_code, 404)
        self.assertFalse(StoreCourierNomination.objects.filter(store=self.store).exists())

    def test_owner_can_open_member_management(self):
        response = self.client.get(self.member_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "انتقال مالکیت فروشگاه")

    def test_manager_cannot_open_member_management(self):
        manager = User.objects.create_user(
            mobile="+989121234568",
            password="test-password",
        )
        StoreMembership.objects.create(
            store=self.store,
            user=manager,
            role=StoreMembership.Role.MANAGER,
        )

        self.client.force_login(manager)
        response = self.client.get(self.member_url())
        self.assertEqual(response.status_code, 404)

    def test_owner_can_add_registered_member(self):
        member = User.objects.create_user(
            mobile="+989121234569",
            password="test-password",
        )

        response = self.client.post(
            reverse("stores:store_member_add"),
            {
                "store": self.store.slug,
                "mobile": member.mobile,
                "role": "STAFF",
            },
        )

        self.assertEqual(response.status_code, 302)
        membership = StoreMembership.objects.get(
            store=self.store,
            user=member,
        )
        self.assertEqual(membership.role, StoreMembership.Role.STAFF)
        self.assertTrue(membership.is_active)

    def test_owner_can_change_member_role(self):
        member = User.objects.create_user(
            mobile="+989121234570",
            password="test-password",
        )
        StoreMembership.objects.create(
            store=self.store,
            user=member,
            role=StoreMembership.Role.MANAGER,
        )

        response = self.client.post(
            reverse("stores:store_member_role", args=[member.pk]),
            {
                "store": self.store.slug,
                "role": "STAFF",
            },
        )

        self.assertEqual(response.status_code, 302)
        membership = StoreMembership.objects.get(
            store=self.store,
            user=member,
        )
        self.assertEqual(membership.role, StoreMembership.Role.STAFF)

    def test_owner_can_deactivate_member_without_deleting_history(self):
        member = User.objects.create_user(
            mobile="+989121234571",
            password="test-password",
        )
        membership = StoreMembership.objects.create(
            store=self.store,
            user=member,
            role=StoreMembership.Role.STAFF,
        )

        response = self.client.post(
            reverse("stores:store_member_deactivate", args=[member.pk]),
            {"store": self.store.slug},
        )

        self.assertEqual(response.status_code, 302)
        membership.refresh_from_db()
        self.assertFalse(membership.is_active)
        self.assertTrue(
            StoreMembership.objects.filter(pk=membership.pk).exists()
        )

    def test_transfer_changes_only_selected_store_ownership(self):
        another_store = create_store(
            actor=self.owner,
            vendor=self.vendor,
            name="فروشگاه دوم",
            slug="membership-management-test-2",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        new_owner = User.objects.create_user(
            mobile="+989121234572",
            password="test-password",
        )

        response = self.client.post(
            reverse("stores:store_transfer_ownership"),
            {
                "store": self.store.slug,
                "mobile": new_owner.mobile,
            },
        )

        self.assertEqual(response.status_code, 302)

        self.store.refresh_from_db()
        another_store.refresh_from_db()

        self.assertEqual(self.store.vendor.user_id, new_owner.pk)
        self.assertEqual(another_store.vendor.user_id, self.owner.pk)

        old_membership = StoreMembership.objects.get(
            store=self.store,
            user=self.owner,
        )
        new_membership = StoreMembership.objects.get(
            store=self.store,
            user=new_owner,
        )

        self.assertFalse(old_membership.is_active)
        self.assertEqual(new_membership.role, StoreMembership.Role.OWNER)
        self.assertTrue(new_membership.is_active)


    # MEMBERSHIP_BOUNDARY_TESTS_V1

    def test_owner_can_reactivate_existing_inactive_member(self):
        member = User.objects.create_user(
            mobile="+989121234573",
            password="test-password",
        )
        membership = StoreMembership.objects.create(
            store=self.store,
            user=member,
            role=StoreMembership.Role.STAFF,
            is_active=False,
        )

        # فرم افزودن عضو نباید عضویت قبلی را فعال کند.
        add_response = self.client.post(
            reverse("stores:store_member_add"),
            {
                "store": self.store.slug,
                "mobile": member.mobile,
                "role": "MANAGER",
            },
        )
        self.assertEqual(add_response.status_code, 302)
        membership.refresh_from_db()
        self.assertFalse(membership.is_active)
        self.assertEqual(membership.role, StoreMembership.Role.STAFF)

        # فعال‌سازی مجدد باید نقش قبلی را حفظ کند.
        response = self.client.post(
            reverse(
                "stores:store_member_reactivate",
                args=[member.pk],
            ),
            {"store": self.store.slug},
        )

        self.assertEqual(response.status_code, 302)
        membership.refresh_from_db()
        self.assertTrue(membership.is_active)
        self.assertEqual(membership.role, StoreMembership.Role.STAFF)
        self.assertEqual(
            StoreMembership.objects.filter(
                store=self.store, user=member
            ).count(),
            1,
        )

    def test_cannot_reactivate_membership_of_inactive_account(self):
        member = User.objects.create_user(
            mobile="+989121234578",
            password="test-password",
        )
        membership = StoreMembership.objects.create(
            store=self.store,
            user=member,
            role=StoreMembership.Role.STAFF,
            is_active=False,
        )
        member.is_active = False
        member.save(update_fields=["is_active"])

        response = self.client.post(
            reverse(
                "stores:store_member_reactivate",
                args=[member.pk],
            ),
            {"store": self.store.slug},
        )

        self.assertEqual(response.status_code, 302)
        membership.refresh_from_db()
        self.assertFalse(membership.is_active)

    def test_manager_cannot_reactivate_member(self):
        manager = User.objects.create_user(
            mobile="+989121234579",
            password="test-password",
        )
        member = User.objects.create_user(
            mobile="+989121234580",
            password="test-password",
        )
        StoreMembership.objects.create(
            store=self.store,
            user=manager,
            role=StoreMembership.Role.MANAGER,
        )
        membership = StoreMembership.objects.create(
            store=self.store,
            user=member,
            role=StoreMembership.Role.STAFF,
            is_active=False,
        )

        self.client.force_login(manager)
        response = self.client.post(
            reverse(
                "stores:store_member_reactivate",
                args=[member.pk],
            ),
            {"store": self.store.slug},
        )

        self.assertEqual(response.status_code, 404)
        membership.refresh_from_db()
        self.assertFalse(membership.is_active)

    def test_owner_cannot_add_unregistered_user(self):
        response = self.client.post(
            reverse("stores:store_member_add"),
            {
                "store": self.store.slug,
                "mobile": "+989121234574",
                "role": "STAFF",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            StoreMembership.objects.filter(
                store=self.store,
                user__mobile="+989121234574",
            ).exists()
        )

    def test_manager_cannot_change_another_member_role(self):
        manager = User.objects.create_user(
            mobile="+989121234575",
            password="test-password",
        )
        member = User.objects.create_user(
            mobile="+989121234576",
            password="test-password",
        )
        StoreMembership.objects.create(
            store=self.store,
            user=manager,
            role=StoreMembership.Role.MANAGER,
        )
        membership = StoreMembership.objects.create(
            store=self.store,
            user=member,
            role=StoreMembership.Role.STAFF,
        )

        self.client.force_login(manager)
        response = self.client.post(
            reverse("stores:store_member_role", args=[member.pk]),
            {
                "store": self.store.slug,
                "role": "MANAGER",
            },
        )

        self.assertEqual(response.status_code, 404)
        membership.refresh_from_db()
        self.assertEqual(membership.role, StoreMembership.Role.STAFF)

    def test_owner_can_transfer_to_existing_member(self):
        new_owner = User.objects.create_user(
            mobile="+989121234577",
            password="test-password",
        )
        membership = StoreMembership.objects.create(
            store=self.store,
            user=new_owner,
            role=StoreMembership.Role.MANAGER,
            is_active=True,
        )

        response = self.client.post(
            reverse("stores:store_transfer_ownership"),
            {
                "store": self.store.slug,
                "mobile": new_owner.mobile,
            },
        )

        self.assertEqual(response.status_code, 302)
        self.store.refresh_from_db()
        membership.refresh_from_db()

        self.assertEqual(self.store.vendor.user_id, new_owner.pk)
        self.assertEqual(membership.role, StoreMembership.Role.OWNER)
        self.assertTrue(membership.is_active)
        self.assertEqual(
            StoreMembership.objects.filter(
                store=self.store,
                user=new_owner,
            ).count(),
            1,
        )

    def test_owner_cannot_deactivate_own_membership(self):
        response = self.client.post(
            reverse("stores:store_member_deactivate", args=[self.owner.pk]),
            {"store": self.store.slug},
        )

        self.assertEqual(response.status_code, 302)
        owner_membership = StoreMembership.objects.get(
            store=self.store,
            user=self.owner,
        )
        self.assertTrue(owner_membership.is_active)
        self.assertEqual(owner_membership.role, StoreMembership.Role.OWNER)


class StorePermissionHelperTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            mobile="+989121234567",
            password="test-password",
        )
        self.vendor = Vendor.objects.create(
            user=self.owner,
            name="فروشنده تست مجوز",
        )
        self.category = StoreCategory.objects.create(
            name="صنف تست",
            slug="test-category",
        )
        self.store = create_store(
            actor=self.owner,
            vendor=self.vendor,
            name="فروشگاه تست مجوز",
            slug="permission-helper-test",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )

    def create_member(self, mobile, role, is_active=True):
        user = User.objects.create_user(
            mobile=mobile,
            password="test-password",
        )
        membership = StoreMembership.objects.create(
            store=self.store,
            user=user,
            role=role,
            is_active=is_active,
        )
        return user, membership

    def test_valid_owner_can_resolve_store_and_membership(self):
        store = get_user_store_or_404(
            self.owner, self.store.slug
        )
        membership = get_store_membership_or_404(
            self.owner, self.store
        )

        self.assertEqual(store.pk, self.store.pk)
        self.assertEqual(membership.role, StoreMembership.Role.OWNER)

    def test_owner_membership_is_denied_when_vendor_owner_differs(self):
        another_user = User.objects.create_user(
            mobile="+989121234568",
            password="test-password",
        )
        another_vendor = Vendor.objects.create(
            user=another_user,
            name="فروشنده دیگر",
        )

        self.store.vendor = another_vendor
        self.store.save(update_fields=["vendor"])

        with self.assertRaises(Http404):
            get_user_store_or_404(
                self.owner, self.store.slug
            )

        with self.assertRaises(Http404):
            get_store_membership_or_404(
                self.owner, self.store
            )

    def test_manager_can_resolve_store_and_membership(self):
        manager, _ = self.create_member(
            "+989121234569",
            StoreMembership.Role.MANAGER,
        )

        store = get_user_store_or_404(
            manager, self.store.slug
        )
        membership = get_store_membership_or_404(
            manager, self.store
        )

        self.assertEqual(store.pk, self.store.pk)
        self.assertEqual(membership.role, StoreMembership.Role.MANAGER)

    def test_staff_can_resolve_store_and_membership(self):
        staff, _ = self.create_member(
            "+989121234570",
            StoreMembership.Role.STAFF,
        )

        store = get_user_store_or_404(
            staff, self.store.slug
        )
        membership = get_store_membership_or_404(
            staff, self.store
        )

        self.assertEqual(store.pk, self.store.pk)
        self.assertEqual(membership.role, StoreMembership.Role.STAFF)

    def test_inactive_membership_is_denied(self):
        inactive_user, _ = self.create_member(
            "+989121234571",
            StoreMembership.Role.STAFF,
            is_active=False,
        )

        with self.assertRaises(Http404):
            get_user_store_or_404(
                inactive_user, self.store.slug
            )

        with self.assertRaises(Http404):
            get_store_membership_or_404(
                inactive_user, self.store
            )

    def test_role_restrictions_are_enforced(self):
        staff, _ = self.create_member(
            "+989121234572",
            StoreMembership.Role.STAFF,
        )

        with self.assertRaises(Http404):
            get_user_store_or_404(
                staff,
                self.store.slug,
                roles=(StoreMembership.Role.OWNER, StoreMembership.Role.MANAGER),
            )

        with self.assertRaises(Http404):
            get_store_membership_or_404(
                staff,
                self.store,
                roles=(StoreMembership.Role.OWNER, StoreMembership.Role.MANAGER),
            )

    def test_unknown_roles_deny_access(self):
        with self.assertRaises(Http404):
            get_user_store_or_404(
                self.owner,
                self.store.slug,
                roles=("UNKNOWN",),
            )

        with self.assertRaises(Http404):
            get_store_membership_or_404(
                self.owner,
                self.store,
                roles=("UNKNOWN",),
            )

    def test_unknown_membership_role_is_denied(self):
        unknown_user, _ = self.create_member(
            "+989121234573",
            "UNKNOWN",
        )

        invalid_role_combination = (
            StoreMembership.Role.MANAGER,
            "UNKNOWN",
        )

        with self.assertRaises(Http404):
            get_user_store_or_404(
                unknown_user,
                self.store.slug,
                roles=invalid_role_combination,
            )

        with self.assertRaises(Http404):
            get_store_membership_or_404(
                unknown_user,
                self.store,
                roles=invalid_role_combination,
            )

    def test_empty_roles_deny_access(self):
        with self.assertRaises(Http404):
            get_user_store_or_404(
                self.owner, self.store.slug, roles=()
            )

        with self.assertRaises(Http404):
            get_store_membership_or_404(
                self.owner, self.store, roles=()
            )

class StoreViewMembershipResolutionTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            mobile="+989121234580",
            password="test-password",
        )
        self.vendor = Vendor.objects.create(
            user=self.owner,
            name="فروشنده تست داشبورد",
        )
        self.category = StoreCategory.objects.create(
            name="صنف تست",
            slug="test-category",
        )
        self.store = create_store(
            actor=self.owner,
            vendor=self.vendor,
            name="فروشگاه تست داشبورد",
            slug="dashboard-membership-test",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )

    def test_invalid_owner_membership_cannot_auto_select_store(self):
        another_user = User.objects.create_user(
            mobile="+989121234581",
            password="test-password",
        )
        another_vendor = Vendor.objects.create(
            user=another_user,
            name="مالک واقعی دیگر",
        )

        self.store.vendor = another_vendor
        self.store.save(update_fields=["vendor"])

        self.client.force_login(self.owner)

        dashboard_response = self.client.get(
            reverse("stores:vendor_dashboard")
        )
        self.assertRedirects(
            dashboard_response,
            reverse("accounts:profile"),
            fetch_redirect_response=False,
        )

        edit_response = self.client.get(
            reverse("stores:store_edit")
        )
        self.assertRedirects(
            edit_response,
            reverse("accounts:profile"),
            fetch_redirect_response=False,
        )

    def test_staff_can_view_dashboard_without_management_access(self):
        staff = User.objects.create_user(
            mobile="+989121234582",
            password="test-password",
        )
        StoreMembership.objects.create(
            store=self.store,
            user=staff,
            role=StoreMembership.Role.STAFF,
            is_active=True,
        )

        self.client.force_login(staff)
        response = self.client.get(
            reverse("stores:vendor_dashboard"),
            {"store": self.store.slug},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["can_manage_store"])
        self.assertEqual(
            response.context["current_membership"].role,
            StoreMembership.Role.STAFF,
        )

    def test_staff_cannot_use_managed_store_resolver(self):
        staff = User.objects.create_user(
            mobile="+989121234583",
            password="test-password",
        )
        StoreMembership.objects.create(
            store=self.store,
            user=staff,
            role=StoreMembership.Role.STAFF,
            is_active=True,
        )

        self.client.force_login(staff)
        response = self.client.get(
            reverse("stores:store_edit"),
            {"store": self.store.slug},
        )

        self.assertRedirects(
            response,
            reverse("accounts:profile"),
            fetch_redirect_response=False,
        )


class StoreEditPendingRequestTransactionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            mobile="+989121234590",
            password="test-password",
        )
        self.vendor = Vendor.objects.create(
            user=self.owner,
            name="فروشنده تست ویرایش",
        )
        self.category = StoreCategory.objects.create(
            name="صنف تست ویرایش",
            slug="store-edit-transaction-category",
        )
        self.store = create_store(
            actor=self.owner,
            vendor=self.vendor,
            name="فروشگاه تراکنش",
            slug="store-edit-transaction-test",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        self.store.is_open = True
        self.store.neighborhood = "گلشهر"
        self.store.address = "خیابان ولیعصر، کوچه آزمایش، پلاک ۱۲"
        self.store.phone_number = "02112345678"
        self.store.delivery_base_fee = 10000
        self.store.delivery_fee_per_km = 0
        self.store.free_delivery_threshold = None
        self.store.save()
        self.client.force_login(self.owner)

    def _post_data(self, change_name=True):
        data = {
            "name": "نام پیشنهادی جدید" if change_name else self.store.name,
            "neighborhood": self.store.neighborhood or "گلشهر",
            "address": "خیابان ولیعصر، کوچه آزمایش، پلاک ۱۲",
            "latitude": str(self.store.latitude),
            "longitude": str(self.store.longitude),
            "categories": [str(self.category.pk)],
            "primary_category": str(self.category.pk),
            "phone_number": self.store.phone_number or "02112345678",
            "is_open": "",
            "min_order_amount": str(self.store.min_order_amount or 0),
            "delivery_mode": self.store.delivery_mode,
            "courier_responsibility": self.store.courier_responsibility or "",
            "preparation_minutes": (
                str(self.store.preparation_minutes)
                if self.store.preparation_minutes is not None else ""
            ),
            "delivery_radius_km": (
                str(self.store.delivery_radius_km)
                if self.store.delivery_radius_km is not None else ""
            ),
            "delivery_base_fee": "10000",
            "delivery_fee_per_km": "0",
            "free_delivery_threshold": "",
        }

        for day in range(7):
            prefix = f"weekly_{day}_"
            data[prefix + "status"] = "CLOSED"
            data[prefix + "shift_count"] = "1"

        return data

    def _create_pending_request(self):
        return StoreEditRequest.objects.create(
            store=self.store,
            submitted_by=self.owner,
            status=StoreEditRequest.Status.PENDING,
            changes={"name": "درخواست قبلی"},
        )

    def test_operational_changes_commit_when_pending_request_blocks_edit(self):
        pending = self._create_pending_request()

        response = self.client.post(
            reverse("stores:store_edit"),
            self._post_data(change_name=True),
        )

        self.assertEqual(response.status_code, 200)

        self.store.refresh_from_db()
        self.assertFalse(self.store.is_open)
        self.assertEqual(self.store.name, "فروشگاه تراکنش")

        weekly_rows = list(self.store.weekly_hours.order_by("day_of_week"))
        self.assertEqual(len(weekly_rows), 7)
        self.assertTrue(
            all(row.status == StoreWeeklyHours.Status.CLOSED
                for row in weekly_rows)
        )

        self.assertEqual(
            StoreEditRequest.objects.filter(
                store=self.store,
                status=StoreEditRequest.Status.PENDING,
            ).count(),
            1,
        )
        self.assertEqual(
            StoreEditRequest.objects.get(pk=pending.pk).status,
            StoreEditRequest.Status.PENDING,
        )
        self.assertTrue(response.context["form"].non_field_errors())

    def test_preparation_and_courier_responsibility_save_as_operational_facts(self):
        self._create_pending_request()
        data = self._post_data(change_name=True)
        data["preparation_minutes"] = "25"
        data["courier_responsibility"] = Store.COURIER_RESPONSIBILITY_STORE

        response = self.client.post(
            reverse("stores:store_edit"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.store.refresh_from_db()
        self.assertEqual(self.store.preparation_minutes, 25)
        self.assertEqual(
            self.store.courier_responsibility,
            Store.COURIER_RESPONSIBILITY_STORE,
        )
        self.assertEqual(
            StoreEditRequest.objects.filter(
                store=self.store,
                status=StoreEditRequest.Status.PENDING,
            ).count(),
            1,
        )
        self.assertTrue(response.context["form"].non_field_errors())

    def test_operational_only_changes_work_with_existing_pending_request(self):
        self._create_pending_request()

        response = self.client.post(
            reverse("stores:store_edit"),
            self._post_data(change_name=False),
        )

        self.assertEqual(response.status_code, 302)

        self.store.refresh_from_db()
        self.assertFalse(self.store.is_open)
        self.assertEqual(
            self.store.weekly_hours.count(),
            7,
        )
        self.assertEqual(
            StoreEditRequest.objects.filter(
                store=self.store,
                status=StoreEditRequest.Status.PENDING,
            ).count(),
            1,
        )
 
    def test_preparation_change_does_not_change_operating_hours_revision(self):
        before = self.store.operating_hours_revision
        data = self._post_data(change_name=False)
        data["is_open"] = "on"
        data["preparation_minutes"] = "30"
        for day in range(7):
            prefix = f"weekly_{day}_"
            data[prefix + "status"] = "CLOSED"
            data[prefix + "shift_count"] = "1"
        response = self.client.post(reverse("stores:store_edit"), data)
        self.assertEqual(response.status_code, 302)
        self.store.refresh_from_db()
        self.assertEqual(self.store.preparation_minutes, 30)
        self.assertEqual(self.store.operating_hours_revision, before)

    def test_manual_close_preserves_recurring_weekly_hours_and_next_opening(self):
        import datetime
        from django.utils import timezone

        for row in self.store.weekly_hours.all():
            row.status = StoreWeeklyHours.Status.REGULAR
            row.opening_time = datetime.time(9, 0)
            row.closing_time = datetime.time(17, 0)
            row.opening_time2 = None
            row.closing_time2 = None
            row.save()

        before = list(
            self.store.weekly_hours.order_by("day_of_week").values_list(
                "pk", "day_of_week", "status", "opening_time", "closing_time",
                "opening_time2", "closing_time2",
            )
        )

        data = self._post_data(change_name=False)
        for day in range(7):
            prefix = f"weekly_{day}_"
            data[prefix + "status"] = StoreWeeklyHours.Status.REGULAR
            data[prefix + "shift_count"] = "1"
            data[prefix + "opening_time"] = "09:00"
            data[prefix + "closing_time"] = "17:00"
            data[prefix + "opening_time2"] = ""
            data[prefix + "closing_time2"] = ""
        data["is_open"] = ""

        response = self.client.post(reverse("stores:store_edit"), data)
        self.assertEqual(response.status_code, 302)

        self.store.refresh_from_db()
        self.assertFalse(self.store.is_open)
        self.assertEqual(self.store.operating_hours_revision, 2)
        facts = self.store.operating_hours_facts(
            timezone.make_aware(datetime.datetime(2026, 12, 1, 10, 0), timezone.get_current_timezone())
        )
        self.assertEqual(facts["revision"], 2)
        self.assertFalse(facts["is_open"])
        after = list(
            self.store.weekly_hours.order_by("day_of_week").values_list(
                "pk", "day_of_week", "status", "opening_time", "closing_time",
                "opening_time2", "closing_time2",
            )
        )
        self.assertEqual(after, before)

        tz = timezone.get_current_timezone()
        now = timezone.make_aware(datetime.datetime(2026, 12, 1, 10, 0), tz)
        expected = timezone.make_aware(datetime.datetime(2026, 12, 2, 9, 0), tz)
        self.assertEqual(self.store.next_opening_datetime(now), expected)
        self.assertFalse(self.store.is_open_now)



class StoreCourierNominationServiceTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            mobile="+989121234577",
            password="test-password",
        )
        self.vendor = Vendor.objects.create(user=self.owner, name="Courier Store Vendor")
        self.category = StoreCategory.objects.create(
            name="Courier Test Category",
            slug="courier-test-category",
        )
        self.store = create_store(
            actor=self.owner,
            vendor=self.vendor,
            name="Courier Nomination Store",
            slug="courier-nomination-store",
            latitude="35.6892",
            longitude="51.3890",
            categories=[self.category],
            primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_STORE,
            weekly_hours_data=closed_weekly_hours(),
        )

    def test_owner_can_nominate_and_repeat_same_reference_idempotently(self):
        first = nominate_store_courier(
            actor=self.owner,
            store=self.store,
            courier_principal_ref="pm-courier-1001",
            expected_current_version=0,
        )
        replay = nominate_store_courier(
            actor=self.owner,
            store=self.store,
            courier_principal_ref="pm-courier-1001",
            expected_current_version=1,
        )
        self.assertEqual(first.pk, replay.pk)
        self.assertEqual(first.version, 1)
        self.assertEqual(first.status, StoreCourierNomination.Status.ACTIVE)
        self.assertEqual(StoreCourierNomination.objects.filter(store=self.store).count(), 1)

    def test_replacement_versions_and_preserves_previous_nomination(self):
        first = nominate_store_courier(
            actor=self.owner, store=self.store,
            courier_principal_ref="pm-courier-1001",
            expected_current_version=0,
        )
        second = nominate_store_courier(
            actor=self.owner, store=self.store,
            courier_principal_ref="pm-courier-1002",
            expected_current_version=1,
        )
        first.refresh_from_db()
        self.assertEqual(second.version, 2)
        self.assertEqual(first.status, StoreCourierNomination.Status.REPLACED)
        self.assertEqual(first.superseded_by_id, second.pk)
        self.assertEqual(
            StoreCourierNomination.objects.filter(
                store=self.store, status=StoreCourierNomination.Status.ACTIVE
            ).count(),
            1,
        )

    def test_revocation_is_attributable_and_idempotent(self):
        nomination = nominate_store_courier(
            actor=self.owner, store=self.store,
            courier_principal_ref="pm-courier-1001",
            expected_current_version=0,
        )
        revoked = revoke_store_courier(
            actor=self.owner, store=self.store, expected_version=nomination.version
        )
        replay = revoke_store_courier(
            actor=self.owner, store=self.store, expected_version=nomination.version
        )
        self.assertEqual(revoked.pk, replay.pk)
        self.assertEqual(revoked.status, StoreCourierNomination.Status.REVOKED)
        self.assertEqual(revoked.revoked_by_id, self.owner.pk)
        self.assertIsNotNone(revoked.revoked_at)

    def test_stale_replacement_and_revocation_are_rejected(self):
        first = nominate_store_courier(
            actor=self.owner, store=self.store,
            courier_principal_ref="pm-courier-1001",
            expected_current_version=0,
        )
        with self.assertRaises(ValidationError):
            nominate_store_courier(
                actor=self.owner, store=self.store,
                courier_principal_ref="pm-courier-1002",
                expected_current_version=0,
            )
        with self.assertRaises(ValidationError):
            revoke_store_courier(
                actor=self.owner, store=self.store, expected_version=first.version + 1
            )

    def test_blank_reference_is_rejected(self):
        with self.assertRaises(ValidationError):
            nominate_store_courier(
                actor=self.owner, store=self.store,
                courier_principal_ref="  ", expected_current_version=0,
            )
        self.assertFalse(StoreCourierNomination.objects.filter(store=self.store).exists())

    def test_non_owner_cannot_nominate_courier(self):
        staff = User.objects.create_user(
            mobile="+989121234578",
            password="test-password",
        )
        StoreMembership.objects.create(
            store=self.store, user=staff, role=StoreMembership.Role.MANAGER
        )
        with self.assertRaises(PermissionDenied):
            nominate_store_courier(
                actor=staff, store=self.store,
                courier_principal_ref="pm-courier-1001",
                expected_current_version=0,
            )



class StorePackageHandoverServiceTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(mobile="+989121234588", password="test-password")
        self.vendor = Vendor.objects.create(user=self.owner, name="Handover Vendor")
        self.category = StoreCategory.objects.create(name="Handover Category", slug="handover-category")
        self.store = create_store(
            actor=self.owner, vendor=self.vendor, name="Handover Store",
            slug="handover-store", latitude="35.6892", longitude="51.3890",
            categories=[self.category], primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_STORE,
            weekly_hours_data=closed_weekly_hours(),
        )
        self.store.is_active = True
        self.store.preparation_minutes = 15
        self.store.save(update_fields=["is_active", "preparation_minutes"])
        self.nomination = nominate_store_courier(
            actor=self.owner, store=self.store,
            courier_principal_ref="pm-courier-handover-1",
            expected_current_version=0,
        )
        self.product = Product.objects.create(
            store=self.store, name="Handover Product", price=1000, stock=5, is_active=True
        )
        self.order = Order.objects.create(
            user=self.owner, first_name="Recipient", last_name="Test",
            phone_number="09120000000", address="Test destination", paid=True,
        )
        self.vendor_order = VendorOrder.objects.create(
            order=self.order, store=self.store, status="processing", delivery_fee=0
        )
        OrderItem.objects.create(
            vendor_order=self.vendor_order, product=self.product,
            price=1000, quantity=1,
        )
        self.authorization = authorize_vendor_order_fulfillment(
            actor=self.owner,
            vendor_order=self.vendor_order,
            idempotency_key="handover-auth-key-1",
        )
        self.readiness = record_store_order_readiness(
            actor=self.owner, store=self.store,
            fulfillment_authorization=self.authorization,
            status=StoreOrderReadiness.Status.READY,
            idempotency_key="readiness-key-1",
        )

    def _record(self, **overrides):
        values = {
            "actor": self.owner,
            "store": self.store,
            "fulfillment_authorization": self.authorization,
            "shipment_ref": "shipment-100",
            "pickup_attempt_ref": "pickup-attempt-1",
            "courier_principal_ref": "pm-courier-handover-1",
            "idempotency_key": "handover-key-1",
        }
        values.update(overrides)
        return record_store_package_handover(**values)

    def test_revoked_authorization_can_receive_store_nonhandover_attestation(self):
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner, vendor_order=self.vendor_order,
            generation=self.authorization.generation, reason="revoked before physical reconciliation",
        )
        evidence, created = record_store_package_nonhandover_attestation(
            actor=self.owner, store=self.store,
            fulfillment_authorization=self.authorization,
            shipment_ref="shipment-nonhandover",
            pickup_attempt_ref="attempt-nonhandover",
            courier_principal_ref=self.nomination.courier_principal_ref,
            idempotency_key="store-nonhandover-key",
            reason="Store confirms the parcel remained on the Store premises.",
        )
        self.assertTrue(created)
        self.assertEqual(evidence.fulfillment_authorization_id, self.authorization.pk)
        replay, created_again = record_store_package_nonhandover_attestation(
            actor=self.owner, store=self.store,
            fulfillment_authorization=self.authorization,
            shipment_ref="shipment-nonhandover",
            pickup_attempt_ref="attempt-nonhandover",
            courier_principal_ref=self.nomination.courier_principal_ref,
            idempotency_key="store-nonhandover-key",
            reason="Store confirms the parcel remained on the Store premises.",
        )
        self.assertFalse(created_again)
        self.assertEqual(replay.pk, evidence.pk)
        with self.assertRaises(ValidationError):
            evidence.delete()

    def test_latest_not_ready_revision_blocks_handover_until_ready_is_reasserted(self):
        not_ready = record_store_order_readiness(
            actor=self.owner, store=self.store,
            fulfillment_authorization=self.authorization,
            status=StoreOrderReadiness.Status.NOT_READY,
            idempotency_key="readiness-key-2",
        )
        self.assertEqual(not_ready.revision, self.readiness.revision + 1)
        with self.assertRaises(ValidationError):
            self._record(
                shipment_ref="shipment-not-ready",
                pickup_attempt_ref="attempt-not-ready",
                idempotency_key="handover-not-ready",
            )
        ready_again = record_store_order_readiness(
            actor=self.owner, store=self.store,
            fulfillment_authorization=self.authorization,
            status=StoreOrderReadiness.Status.READY,
            idempotency_key="readiness-key-3",
        )
        self.assertEqual(ready_again.revision, not_ready.revision + 1)
        event = self._record(
            shipment_ref="shipment-ready-again",
            pickup_attempt_ref="attempt-ready-again",
            idempotency_key="handover-ready-again",
        )
        self.assertEqual(event.fulfillment_authorization_id, self.authorization.pk)

    def test_model_guards_reject_stale_authorization_instance_after_revocation(self):
        stale_authorization = VendorOrderFulfillmentAuthorization.objects.get(
            pk=self.authorization.pk
        )
        self.assertEqual(
            stale_authorization.status,
            VendorOrderFulfillmentAuthorization.Status.ACTIVE,
        )

        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vendor_order,
            generation=self.authorization.generation,
            reason="revoke before direct model event",
        )

        with self.assertRaises(ValidationError):
            StoreOrderReadiness.objects.create(
                store=self.store,
                fulfillment_authorization=stale_authorization,
                revision=self.readiness.revision + 1,
                status=StoreOrderReadiness.Status.READY,
                idempotency_key="stale-model-readiness-after-revocation",
                recorded_by=self.owner,
            )
        with self.assertRaises(ValidationError):
            StorePackageHandover.objects.create(
                store=self.store,
                fulfillment_authorization=stale_authorization,
                shipment_ref="stale-model-shipment",
                pickup_attempt_ref="stale-model-pickup",
                courier_principal_ref="pm-courier-handover-1",
                idempotency_key="stale-model-handover-after-revocation",
                handed_over_by=self.owner,
            )

        self.assertFalse(
            StoreOrderReadiness.objects.filter(
                idempotency_key="stale-model-readiness-after-revocation"
            ).exists()
        )
        self.assertFalse(
            StorePackageHandover.objects.filter(
                idempotency_key="stale-model-handover-after-revocation"
            ).exists()
        )

    def test_revoked_fulfillment_authorization_cannot_accept_new_readiness(self):
        revoked = revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vendor_order,
            generation=self.authorization.generation,
            reason="cancelled before readiness",
        )
        self.assertEqual(
            revoked.status,
            VendorOrderFulfillmentAuthorization.Status.REVOKED,
        )

        with self.assertRaises(ValidationError):
            record_store_order_readiness(
                actor=self.owner,
                store=self.store,
                fulfillment_authorization=revoked,
                status=StoreOrderReadiness.Status.READY,
                idempotency_key="readiness-after-revocation",
            )

        self.assertFalse(
            StoreOrderReadiness.objects.filter(
                fulfillment_authorization=revoked,
                idempotency_key="readiness-after-revocation",
            ).exists()
        )

    def test_multi_store_readiness_isolated_to_exact_vendor_order_authorization_generation(self):
        second_owner = User.objects.create_user(
            mobile="+989121234592", password="test-password"
        )
        second_vendor = Vendor.objects.create(
            user=second_owner, name="Second Readiness Vendor"
        )
        second_store = create_store(
            actor=second_owner, vendor=second_vendor,
            name="Second Readiness Store", slug="second-readiness-store",
            latitude="35.7000", longitude="51.4000",
            categories=[self.category], primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        second_store.is_active = True
        second_store.preparation_minutes = 25
        second_store.save(update_fields=["is_active", "preparation_minutes"])
        StoreMembership.objects.create(
            store=second_store, user=self.owner,
            role=StoreMembership.Role.MANAGER,
        )
        second_product = Product.objects.create(
            store=second_store, name="Second Readiness Product",
            price=2000, stock=8, is_active=True,
        )
        second_vendor_order = VendorOrder.objects.create(
            order=self.order, store=second_store, status="processing",
        )
        OrderItem.objects.create(
            vendor_order=second_vendor_order, product=second_product,
            price=2000, quantity=1,
        )
        second_authorization = authorize_vendor_order_fulfillment(
            actor=self.owner, vendor_order=second_vendor_order,
            idempotency_key="multi-store-readiness-auth-2",
        )

        second_readiness = record_store_order_readiness(
            actor=self.owner, store=second_store,
            fulfillment_authorization=second_authorization,
            status=StoreOrderReadiness.Status.NOT_READY,
            idempotency_key="multi-store-readiness-not-ready-2",
        )

        self.assertEqual(self.readiness.store_id, self.store.pk)
        self.assertEqual(self.readiness.fulfillment_authorization.vendor_order_id, self.vendor_order.pk)
        self.assertEqual(self.readiness.status, StoreOrderReadiness.Status.READY)
        self.assertEqual(second_readiness.store_id, second_store.pk)
        self.assertEqual(
            second_readiness.fulfillment_authorization.vendor_order_id,
            second_vendor_order.pk,
        )
        self.assertEqual(second_readiness.status, StoreOrderReadiness.Status.NOT_READY)
        self.assertEqual(
            StoreOrderReadiness.objects.filter(
                fulfillment_authorization=self.authorization
            ).count(),
            1,
        )
        self.assertEqual(
            StoreOrderReadiness.objects.filter(
                fulfillment_authorization=second_authorization
            ).count(),
            1,
        )
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(second_product.stock, 8)
        self.assertTrue(self.order.paid)

    def test_readiness_idempotency_is_scoped_to_same_actor_generation_and_status(self):
        replay = record_store_order_readiness(
            actor=self.owner, store=self.store,
            fulfillment_authorization=self.authorization,
            status=StoreOrderReadiness.Status.READY,
            idempotency_key="readiness-key-1",
        )
        self.assertEqual(replay.pk, self.readiness.pk)
        with self.assertRaises(ValidationError):
            record_store_order_readiness(
                actor=self.owner, store=self.store,
                fulfillment_authorization=self.authorization,
                status=StoreOrderReadiness.Status.NOT_READY,
                idempotency_key="readiness-key-1",
            )

    def test_readiness_event_is_immutable(self):
        self.readiness.status = StoreOrderReadiness.Status.NOT_READY
        with self.assertRaises(ValidationError):
            self.readiness.save()
        with self.assertRaises(ValidationError):
            self.readiness.delete()
        with self.assertRaises(ValidationError):
            StoreOrderReadiness.objects.filter(pk=self.readiness.pk).update(
                status=StoreOrderReadiness.Status.NOT_READY
            )
        with self.assertRaises(ValidationError):
            StoreOrderReadiness.objects.filter(pk=self.readiness.pk).delete()
        self.readiness.refresh_from_db()
        self.assertEqual(self.readiness.status, StoreOrderReadiness.Status.READY)
        self.assertTrue(StoreOrderReadiness.objects.filter(pk=self.readiness.pk).exists())

    def test_order_detail_readiness_action_records_store_owned_revision(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("orders:vendor_order_readiness", args=[self.vendor_order.pk]),
            {
                "status": "NOT_READY",
                "idempotency_key": "readiness-view-key-1",
            },
        )
        self.assertEqual(response.status_code, 302)
        latest = StoreOrderReadiness.objects.filter(
            fulfillment_authorization=self.authorization
        ).order_by("-revision").first()
        self.assertEqual(latest.status, StoreOrderReadiness.Status.NOT_READY)
        self.assertEqual(latest.recorded_by_id, self.owner.pk)

    def test_store_handover_is_attributable_idempotent_and_generation_bound(self):
        first = self._record()
        replay = self._record()
        self.assertEqual(first.pk, replay.pk)
        self.assertEqual(first.handed_over_by_id, self.owner.pk)
        self.assertEqual(first.store_id, self.store.pk)
        self.assertEqual(first.fulfillment_authorization_id, self.authorization.pk)
        self.assertEqual(first.fulfillment_generation, self.authorization.generation)
        self.assertTrue(first.is_contract_bound)
        self.assertEqual(first.courier_principal_ref, self.nomination.courier_principal_ref)
        self.assertEqual(StorePackageHandover.objects.filter(store=self.store).count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

    def test_store_cannot_confirm_handover_to_unintroduced_courier(self):
        with self.assertRaises(ValidationError):
            self._record(courier_principal_ref="pm-courier-other")
        self.assertFalse(StorePackageHandover.objects.filter(store=self.store).exists())

    def test_pinmarket_courier_does_not_require_store_nomination(self):
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner, vendor_order=self.vendor_order,
            generation=self.authorization.generation, reason="change responsibility",
        )
        self.store.courier_responsibility = Store.COURIER_RESPONSIBILITY_PINMARKET
        self.store.save(update_fields=["courier_responsibility"])
        self.authorization = authorize_vendor_order_fulfillment(
            actor=self.owner,
            vendor_order=self.vendor_order,
            idempotency_key="handover-auth-key-2",
        )
        with self.assertRaises(ValidationError):
            self._record(
                shipment_ref="shipment-platform-not-ready",
                pickup_attempt_ref="pickup-platform-not-ready",
                idempotency_key="handover-platform-not-ready",
            )
        record_store_order_readiness(
            actor=self.owner, store=self.store,
            fulfillment_authorization=self.authorization,
            status=StoreOrderReadiness.Status.READY,
            idempotency_key="readiness-platform-key-1",
        )
        event = self._record(
            courier_principal_ref="pm-courier-platform-1",
            shipment_ref="shipment-platform-1",
            pickup_attempt_ref="pickup-platform-1",
            idempotency_key="handover-platform-key-1",
        )
        self.assertEqual(event.courier_principal_ref, "pm-courier-platform-1")
        self.assertEqual(event.fulfillment_authorization_id, self.authorization.pk)

    def test_duplicate_pickup_attempt_with_new_key_is_rejected(self):
        self._record()
        with self.assertRaises(ValidationError):
            self._record(idempotency_key="handover-key-2")
        self.assertEqual(StorePackageHandover.objects.filter(store=self.store).count(), 1)

    def test_idempotency_key_cannot_be_reused_for_another_request(self):
        self._record()
        with self.assertRaises(ValidationError):
            self._record(shipment_ref="shipment-101")
        self.assertEqual(StorePackageHandover.objects.filter(store=self.store).count(), 1)

    def test_handover_requires_active_store_membership(self):
        outsider = User.objects.create_user(mobile="+989121234589", password="test-password")
        with self.assertRaises(Http404):
            self._record(actor=outsider)
        self.assertFalse(StorePackageHandover.objects.filter(store=self.store).exists())

    def test_handover_rejects_missing_or_oversized_references(self):
        for field, value in (
            ("shipment_ref", ""),
            ("pickup_attempt_ref", "x" * 129),
            ("courier_principal_ref", " "),
            ("idempotency_key", "k" * 129),
        ):
            with self.subTest(field=field):
                with self.assertRaises(ValidationError):
                    self._record(**{field: value})
        self.assertFalse(StorePackageHandover.objects.filter(store=self.store).exists())

    def test_handover_rejects_missing_revoked_or_foreign_generation(self):
        with self.assertRaises(ValidationError):
            record_store_package_handover(
                actor=self.owner, store=self.store,
                fulfillment_authorization=None,
                shipment_ref="shipment-x", pickup_attempt_ref="attempt-x",
                courier_principal_ref=self.nomination.courier_principal_ref,
                idempotency_key="no-auth-key",
            )
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner, vendor_order=self.vendor_order,
            generation=self.authorization.generation, reason="cancel before pickup",
        )
        with self.assertRaises(ValidationError):
            self._record(
                shipment_ref="shipment-y",
                pickup_attempt_ref="attempt-y",
                idempotency_key="revoked-auth-key",
            )

    def test_replaced_store_courier_makes_old_generation_ineligible_for_handover(self):
        nominate_store_courier(
            actor=self.owner, store=self.store,
            courier_principal_ref="pm-courier-handover-2",
            expected_current_version=self.nomination.version,
        )
        with self.assertRaises(ValidationError):
            self._record(
                shipment_ref="shipment-stale",
                pickup_attempt_ref="attempt-stale",
                idempotency_key="stale-nomination-key",
            )

    def test_handover_event_cannot_be_edited_or_deleted(self):
        event = self._record()
        event.courier_principal_ref = "pm-courier-tampered"
        with self.assertRaises(ValidationError):
            event.save()
        with self.assertRaises(ValidationError):
            event.delete()
        with self.assertRaises(ValidationError):
            StorePackageHandover.objects.filter(pk=event.pk).update(
                courier_principal_ref="pm-courier-bulk-tampered"
            )
        with self.assertRaises(ValidationError):
            StorePackageHandover.objects.filter(pk=event.pk).delete()
        event.refresh_from_db()
        self.assertEqual(event.courier_principal_ref, self.nomination.courier_principal_ref)
        self.assertTrue(StorePackageHandover.objects.filter(pk=event.pk).exists())


class StoreReturnReceiptInspectionServiceTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(mobile="+989121234590", password="test-password")
        self.vendor = Vendor.objects.create(user=self.owner, name="Return Vendor")
        self.category = StoreCategory.objects.create(name="Return Category", slug="return-category")
        self.store = create_store(
            actor=self.owner, vendor=self.vendor, name="Return Store", slug="return-store",
            latitude="35.6892", longitude="51.3890", categories=[self.category],
            primary_category=self.category, courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        # Fulfillment authorization requires an admin-approved active store.
        self.store.is_active = True
        self.store.save(update_fields=["is_active"])
        self.product = Product.objects.create(store=self.store, name="Return Product", price=1000, stock=5, is_active=True)
        self.order = Order.objects.create(
            user=self.owner, first_name="Recipient", last_name="Test",
            phone_number="09120000000", address="Test destination", paid=True,
        )
        self.vendor_order = VendorOrder.objects.create(order=self.order, store=self.store, status="processing")
        OrderItem.objects.create(vendor_order=self.vendor_order, product=self.product, price=1000, quantity=1)
        for day in range(7):
            StoreWeeklyHours.objects.update_or_create(
                store=self.store, day_of_week=day,
                defaults={"status": StoreWeeklyHours.Status.OPEN_24H},
            )
        # Authorization is issued at the processing/preparation boundary.
        # The return receipt fixture then models a later shipped state.
        self.authorization = authorize_vendor_order_fulfillment(
            actor=self.owner, vendor_order=self.vendor_order, idempotency_key="return-auth-1"
        )
        self.vendor_order.status = "shipped"
        self.vendor_order.save(update_fields=["status"])

    def _receipt(self, **overrides):
        values = {
            "actor": self.owner, "store": self.store, "vendor_order": self.vendor_order,
            "fulfillment_authorization": self.authorization,
            "shipment_ref": "shipment-return-1", "return_attempt_ref": "return-attempt-1",
            "idempotency_key": "return-receipt-1",
        }
        values.update(overrides)
        return record_store_return_receipt(**values)

    def test_receipt_is_idempotent_and_does_not_change_stock(self):
        first = self._receipt()
        replay = self._receipt()
        self.assertEqual(first.pk, replay.pk)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

    def test_return_receipt_is_immutable_and_cannot_be_deleted(self):
        receipt = self._receipt()
        original_shipment_ref = receipt.shipment_ref

        receipt.shipment_ref = "mutated-shipment-reference"
        with self.assertRaises(ValidationError):
            receipt.save()

        receipt.refresh_from_db()
        self.assertEqual(receipt.shipment_ref, original_shipment_ref)

        with self.assertRaises(ValidationError):
            receipt.delete()
        with self.assertRaises(ValidationError):
            StoreReturnReceipt.objects.filter(pk=receipt.pk).update(
                shipment_ref="bulk-mutated-shipment-reference"
            )
        with self.assertRaises(ValidationError):
            StoreReturnReceipt.objects.filter(pk=receipt.pk).delete()

        self.assertTrue(StoreReturnReceipt.objects.filter(pk=receipt.pk).exists())
        self.product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertTrue(self.order.paid)

    def test_receipt_and_inspection_are_separate_and_inspection_is_immutable(self):
        receipt = self._receipt()
        inspection = record_store_return_inspection(
            actor=self.owner, receipt=receipt, result="FAILED", idempotency_key="return-inspection-1"
        )
        self.assertEqual(inspection.result, StoreReturnInspection.Result.FAILED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        inspection.result = StoreReturnInspection.Result.PASSED
        with self.assertRaises(ValidationError):
            inspection.save()
        with self.assertRaises(ValidationError):
            inspection.delete()
        with self.assertRaises(ValidationError):
            StoreReturnInspection.objects.filter(pk=inspection.pk).update(
                result=StoreReturnInspection.Result.PASSED
            )
        with self.assertRaises(ValidationError):
            StoreReturnInspection.objects.filter(pk=inspection.pk).delete()

    def test_received_return_is_not_yet_an_inspection(self):
        receipt = self._receipt()
        self.assertFalse(StoreReturnInspection.objects.filter(receipt=receipt).exists())


    def test_inspection_idempotency_rejects_changed_payload_and_second_result(self):
        receipt = self._receipt()
        first = record_store_return_inspection(
            actor=self.owner, receipt=receipt, result="PASSED",
            idempotency_key="inspection-idempotency-guard-1",
        )
        replay = record_store_return_inspection(
            actor=self.owner, receipt=receipt, result="PASSED",
            idempotency_key="inspection-idempotency-guard-1",
        )
        self.assertEqual(first.pk, replay.pk)

        with self.assertRaises(ValidationError):
            record_store_return_inspection(
                actor=self.owner, receipt=receipt, result="FAILED",
                idempotency_key="inspection-idempotency-guard-1",
            )
        with self.assertRaises(ValidationError):
            record_store_return_inspection(
                actor=self.owner, receipt=receipt, result="FAILED",
                idempotency_key="inspection-idempotency-guard-2",
            )

        self.assertEqual(StoreReturnInspection.objects.filter(receipt=receipt).count(), 1)
        self.assertEqual(StoreReturnInspection.objects.get(receipt=receipt).result, "PASSED")

    def test_return_receipt_and_inspection_are_isolated_to_one_store_in_multi_store_order(self):
        second_owner = User.objects.create_user(
            mobile="+989121234591", password="test-password"
        )
        second_vendor = Vendor.objects.create(
            user=second_owner, name="Second Return Vendor"
        )
        second_store = create_store(
            actor=second_owner, vendor=second_vendor,
            name="Second Return Store", slug="second-return-store",
            latitude="35.7000", longitude="51.4000",
            categories=[self.category], primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        second_store.is_active = True
        second_store.save(update_fields=["is_active"])
        StoreMembership.objects.create(
            store=second_store, user=self.owner,
            role=StoreMembership.Role.MANAGER,
        )
        second_product = Product.objects.create(
            store=second_store, name="Second Return Product",
            price=2000, stock=7, is_active=True,
        )
        second_vendor_order = VendorOrder.objects.create(
            order=self.order, store=second_store, status="processing"
        )
        OrderItem.objects.create(
            vendor_order=second_vendor_order, product=second_product,
            price=2000, quantity=2,
        )

        receipt = self._receipt()
        inspection = record_store_return_inspection(
            actor=self.owner, receipt=receipt, result="PASSED",
            idempotency_key="return-inspection-isolation-1",
        )

        self.assertEqual(inspection.receipt_id, receipt.pk)
        self.assertEqual(receipt.vendor_order_id, self.vendor_order.pk)
        self.assertFalse(
            StoreReturnReceipt.objects.filter(
                vendor_order=second_vendor_order
            ).exists()
        )
        self.assertFalse(
            StoreReturnInspection.objects.filter(
                receipt__vendor_order=second_vendor_order
            ).exists()
        )
        self.vendor_order.refresh_from_db()
        second_vendor_order.refresh_from_db()
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(self.vendor_order.status, "shipped")
        self.assertEqual(second_vendor_order.status, "processing")
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(second_product.stock, 7)
        self.assertTrue(self.order.paid)

    def test_duplicate_return_attempt_and_changed_idempotency_are_rejected(self):
        self._receipt()
        with self.assertRaises(ValidationError):
            self._receipt(idempotency_key="return-receipt-2")
        with self.assertRaises(ValidationError):
            self._receipt(shipment_ref="shipment-other")


class StoreReturnReceiptConcurrencyTests(TransactionTestCase):
    """Two independent PostgreSQL connections replay the same Store return receipt."""

    def setUp(self):
        self.owner = User.objects.create_user(
            mobile="+989121234593", password="test-password"
        )
        self.vendor = Vendor.objects.create(
            user=self.owner, name="Concurrent Return Vendor"
        )
        self.category = StoreCategory.objects.create(
            name="Concurrent Return Category", slug="concurrent-return-category"
        )
        self.store = create_store(
            actor=self.owner, vendor=self.vendor,
            name="Concurrent Return Store", slug="concurrent-return-store",
            latitude="35.6892", longitude="51.3890",
            categories=[self.category], primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        self.store.is_active = True
        self.store.save(update_fields=["is_active"])
        self.product = Product.objects.create(
            store=self.store, name="Concurrent Return Product",
            price=1000, stock=5, is_active=True,
        )
        self.order = Order.objects.create(
            user=self.owner, first_name="Recipient", last_name="Concurrent",
            phone_number="09120000000", address="Concurrent return destination",
            paid=True,
        )
        self.vendor_order = VendorOrder.objects.create(
            order=self.order, store=self.store, status="processing"
        )
        OrderItem.objects.create(
            vendor_order=self.vendor_order, product=self.product,
            price=1000, quantity=1,
        )
        for day in range(7):
            StoreWeeklyHours.objects.update_or_create(
                store=self.store, day_of_week=day,
                defaults={"status": StoreWeeklyHours.Status.OPEN_24H},
            )
        self.authorization = authorize_vendor_order_fulfillment(
            actor=self.owner, vendor_order=self.vendor_order,
            idempotency_key="concurrent-return-auth-1",
        )
        self.vendor_order.status = "shipped"
        self.vendor_order.save(update_fields=["status"])

    def test_concurrent_replay_of_same_return_receipt_is_serialized(self):
        import queue
        import threading
        from django.db import close_old_connections, connection

        barrier = threading.Barrier(2)
        results = queue.Queue()

        def record_receipt():
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pid = cursor.fetchone()[0]

                actor = User.objects.get(pk=self.owner.pk)
                store = Store.objects.get(pk=self.store.pk)
                vendor_order = VendorOrder.objects.get(pk=self.vendor_order.pk)
                authorization = VendorOrderFulfillmentAuthorization.objects.get(
                    pk=self.authorization.pk
                )
                barrier.wait(timeout=15)
                receipt = record_store_return_receipt(
                    actor=actor,
                    store=store,
                    vendor_order=vendor_order,
                    fulfillment_authorization=authorization,
                    shipment_ref="concurrent-shipment-return-1",
                    return_attempt_ref="concurrent-return-attempt-1",
                    idempotency_key="concurrent-return-receipt-1",
                )
                results.put((receipt.pk, backend_pid, None))
            except BaseException as exc:
                results.put((None, None, f"{type(exc).__name__}: {exc}"))
            finally:
                close_old_connections()

        threads = [
            threading.Thread(target=record_receipt),
            threading.Thread(target=record_receipt),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=45)

        self.assertFalse(
            any(thread.is_alive() for thread in threads),
            "هم‌زمانی ثبت رسید مرجوعی در مهلت ۴۵ ثانیه پایان نیافت.",
        )

        receipt_ids = []
        backend_pids = set()
        for _ in range(2):
            receipt_id, backend_pid, error = results.get(timeout=5)
            self.assertIsNone(error, error)
            receipt_ids.append(receipt_id)
            backend_pids.add(backend_pid)

        self.assertEqual(len(backend_pids), 2)
        self.assertEqual(len(set(receipt_ids)), 1)
        self.assertEqual(
            StoreReturnReceipt.objects.filter(
                store=self.store,
                idempotency_key="concurrent-return-receipt-1",
            ).count(),
            1,
        )
        self.product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertTrue(self.order.paid)


    def test_concurrent_replay_of_same_return_inspection_is_serialized(self):
        import queue
        import threading
        from django.db import close_old_connections, connection

        receipt = record_store_return_receipt(
            actor=self.owner,
            store=self.store,
            vendor_order=self.vendor_order,
            fulfillment_authorization=self.authorization,
            shipment_ref="concurrent-inspection-shipment-1",
            return_attempt_ref="concurrent-inspection-attempt-1",
            idempotency_key="concurrent-inspection-receipt-1",
        )
        barrier = threading.Barrier(2)
        results = queue.Queue()

        def record_inspection():
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pid = cursor.fetchone()[0]

                actor = User.objects.get(pk=self.owner.pk)
                receipt_copy = StoreReturnReceipt.objects.get(pk=receipt.pk)
                barrier.wait(timeout=15)
                inspection = record_store_return_inspection(
                    actor=actor,
                    receipt=receipt_copy,
                    result="PASSED",
                    idempotency_key="concurrent-return-inspection-1",
                )
                results.put((inspection.pk, backend_pid, None))
            except BaseException as exc:
                results.put((None, None, f"{type(exc).__name__}: {exc}"))
            finally:
                close_old_connections()

        threads = [
            threading.Thread(target=record_inspection),
            threading.Thread(target=record_inspection),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=45)

        self.assertFalse(
            any(thread.is_alive() for thread in threads),
            "هم‌زمانی ثبت بازرسی مرجوعی در مهلت ۴۵ ثانیه پایان نیافت.",
        )

        inspection_ids = []
        backend_pids = set()
        for _ in range(2):
            inspection_id, backend_pid, error = results.get(timeout=5)
            self.assertIsNone(error, error)
            inspection_ids.append(inspection_id)
            backend_pids.add(backend_pid)

        self.assertEqual(len(backend_pids), 2)
        self.assertEqual(len(set(inspection_ids)), 1)
        self.assertEqual(
            StoreReturnInspection.objects.filter(
                receipt=receipt,
                idempotency_key="concurrent-return-inspection-1",
            ).count(),
            1,
        )
        self.product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertTrue(self.order.paid)

class StoreHandoverCancellationConcurrencyTests(TransactionTestCase):
    """Race real PostgreSQL connections at the Store-handover / Orders-cancellation boundary."""

    def setUp(self):
        self.owner = User.objects.create_user(
            mobile="+989121234597", password="test-password"
        )
        self.vendor = Vendor.objects.create(user=self.owner, name="Handover Race Vendor")
        self.category = StoreCategory.objects.create(
            name="Handover Race Category", slug="handover-race-category"
        )
        self.store = create_store(
            actor=self.owner, vendor=self.vendor,
            name="Handover Race Store", slug="handover-race-store",
            latitude="35.6892", longitude="51.3890",
            categories=[self.category], primary_category=self.category,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            weekly_hours_data=closed_weekly_hours(),
        )
        self.store.is_active = True
        self.store.save(update_fields=["is_active"])
        self.product = Product.objects.create(
            store=self.store, name="Handover Race Product",
            price=1000, stock=5, is_active=True,
        )
        self.order = Order.objects.create(
            user=self.owner, first_name="Recipient", last_name="Race",
            phone_number="09120000000", address="Race destination", paid=True,
        )
        self.vendor_order = VendorOrder.objects.create(
            order=self.order, store=self.store, status="processing",
        )
        OrderItem.objects.create(
            vendor_order=self.vendor_order, product=self.product,
            price=1000, quantity=1,
        )
        self.authorization = authorize_vendor_order_fulfillment(
            actor=self.owner, vendor_order=self.vendor_order,
            idempotency_key="handover-cancel-race-auth-1",
        )
        record_store_order_readiness(
            actor=self.owner, store=self.store,
            fulfillment_authorization=self.authorization,
            status=StoreOrderReadiness.Status.READY,
            idempotency_key="handover-cancel-race-ready-1",
        )

    def test_handover_and_vendor_order_cancellation_are_serialized(self):
        import queue
        import threading
        from django.db import close_old_connections, connection

        barrier = threading.Barrier(2)
        results = queue.Queue()

        def run_operation(operation):
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pid = cursor.fetchone()[0]

                actor = User.objects.get(pk=self.owner.pk)
                vendor_order = VendorOrder.objects.get(pk=self.vendor_order.pk)
                store = Store.objects.get(pk=self.store.pk)
                authorization = VendorOrderFulfillmentAuthorization.objects.get(
                    pk=self.authorization.pk
                )
                barrier.wait(timeout=15)

                if operation == "cancel":
                    accepted, _ = vendor_order.change_status(
                        "cancelled", by=actor, reason="concurrent cancellation",
                    )
                    outcome = "cancelled" if accepted else "cancel_rejected"
                else:
                    try:
                        record_store_package_handover(
                            actor=actor, store=store,
                            fulfillment_authorization=authorization,
                            shipment_ref="handover-cancel-race-shipment",
                            pickup_attempt_ref="handover-cancel-race-attempt",
                            courier_principal_ref="pm-courier-race-1",
                            idempotency_key="handover-cancel-race-key-1",
                        )
                        outcome = "handover"
                    except ValidationError:
                        outcome = "handover_rejected"

                results.put((operation, outcome, backend_pid, None))
            except BaseException as exc:
                results.put((
                    operation, None, None, f"{type(exc).__name__}: {exc}",
                ))
            finally:
                close_old_connections()

        threads = [
            threading.Thread(target=run_operation, args=("cancel",)),
            threading.Thread(target=run_operation, args=("handover",)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=45)

        self.assertFalse(
            any(thread.is_alive() for thread in threads),
            "رقابت لغو و تحویل بسته در مهلت ۴۵ ثانیه پایان نیافت.",
        )

        outcomes = {}
        backend_pids = set()
        for _ in range(2):
            operation, outcome, backend_pid, error = results.get(timeout=5)
            self.assertIsNone(error, error)
            outcomes[operation] = outcome
            backend_pids.add(backend_pid)

        self.assertEqual(len(backend_pids), 2)
        self.assertIn(
            (outcomes["cancel"], outcomes["handover"]),
            {
                ("cancelled", "handover_rejected"),
                ("cancel_rejected", "handover"),
            },
        )

        self.vendor_order.refresh_from_db()
        self.authorization.refresh_from_db()
        self.product.refresh_from_db()
        handovers = StorePackageHandover.objects.filter(
            fulfillment_authorization=self.authorization,
        )
        if outcomes["cancel"] == "cancelled":
            self.assertEqual(self.vendor_order.status, "cancelled")
            self.assertEqual(
                self.authorization.status,
                VendorOrderFulfillmentAuthorization.Status.REVOKED,
            )
            self.assertFalse(handovers.exists())
            self.assertEqual(self.product.stock, 6)
        else:
            self.assertEqual(self.vendor_order.status, "processing")
            self.assertEqual(
                self.authorization.status,
                VendorOrderFulfillmentAuthorization.Status.ACTIVE,
            )
            self.assertEqual(handovers.count(), 1)
            self.assertEqual(self.product.stock, 5)

