from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
User = get_user_model()
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
import hashlib
import json
import uuid

from logistics.missions.dispatch import accept_mission_offer, issue_mission_offer
from logistics.missions.services import create_mission_with_manifest
from logistics.pickup.models import CourierReceipt, PickupAttempt, ShipmentCustody
from logistics.shipments.services import resolve_or_create_shipment

from stores.models import Product, Store, Vendor, StoreMembership, StoreCategory, StoreCourierNomination, StorePackageHandover, StoreWeeklyHours

from .models import Order, OrderItem, VendorOrder, VendorOrderFulfillmentAuthorization, VendorOrderFulfillmentOutboxEvent, VendorOrderStatusLog
from .services import (
    PaymentError, cancel_unpaid_order, finalize_payment,
    authorize_vendor_order_fulfillment, revoke_vendor_order_fulfillment_authorization,
)
from stores.services import nominate_store_courier


class BaseCase(TestCase):
    def setUp(self):
        self.buyer = User.objects.create_user('09120000001', password='pass12345!')
        self.other = User.objects.create_user('09120000002', password='pass12345!')
        self.owner = User.objects.create_user('09120000003', password='pass12345!')
        self.vendor = Vendor.objects.create(user=self.owner, name=self.owner.mobile)
        self.store = Store.objects.create(
            vendor=self.vendor, name='تست', slug='test-store', neighborhood='م',
            address='آدرس', phone_number='021', is_active=True,
        )
        StoreMembership.objects.create(
            store=self.store, user=self.owner, role=StoreMembership.Role.OWNER,
        )
        self.product = Product.objects.create(
            store=self.store, name='شیر', price=1000, stock=5, is_active=True
        )

    def make_order(self, user=None, qty=1, paid=False):
        order = Order.objects.create(
            user=user or self.buyer, first_name='a', last_name='b',
            phone_number='09121234567', address='x', paid=paid,
        )
        vo = VendorOrder.objects.create(order=order, store=self.store, status='pending')
        OrderItem.objects.create(vendor_order=vo, product=self.product, price=1000, quantity=qty)
        return order, vo

    def authorize_vendor_order_shipment(self, vendor_order, key=None):
        store = vendor_order.store
        store.courier_responsibility = Store.COURIER_RESPONSIBILITY_PINMARKET
        store.preparation_minutes = 20
        store.save(update_fields=["courier_responsibility", "preparation_minutes"])
        for day in range(7):
            StoreWeeklyHours.objects.update_or_create(
                store=store,
                day_of_week=day,
                defaults={"status": StoreWeeklyHours.Status.OPEN_24H},
            )
        return authorize_vendor_order_fulfillment(
            actor=self.owner,
            vendor_order=vendor_order,
            idempotency_key=key or f"test-shipment-{vendor_order.pk}",
        )

    def record_store_handover(self, vendor_order, authorization=None, key=None):
        authorization = authorization or VendorOrderFulfillmentAuthorization.objects.get(
            vendor_order=vendor_order,
            status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
        )
        suffix = key or str(vendor_order.pk)
        snapshot_bytes = json.dumps(
            authorization.snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        shipment, _ = resolve_or_create_shipment(
            source_authorization_uuid_ref=authorization.reference,
            source_authorization_ref=str(authorization.pk),
            source_vendor_order_ref=str(vendor_order.pk),
            source_order_ref=str(vendor_order.order_id),
            source_store_ref=str(vendor_order.store_id),
            source_generation=authorization.generation,
            source_idempotency_key=authorization.idempotency_key,
            source_authorization_status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
            source_snapshot=authorization.snapshot,
            source_snapshot_sha256=hashlib.sha256(snapshot_bytes).hexdigest(),
        )
        mission, manifest, _ = create_mission_with_manifest(
            idempotency_key=f"test-custody-mission-{suffix}",
            shipment_references=[str(shipment.reference)],
        )
        courier_ref = str(self.owner.pk)

        def fact(status="PASS"):
            return {"status": status, "source_ref": "orders-test-fixture", "source_revision": "v1"}

        class Provider:
            def assess(inner, request):
                return {
                    "schema": "pinmarket.logistics.courier-eligibility/v1",
                    "decision": "ELIGIBLE",
                    "issuer_ref": "orders-test-fixture",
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
                        "shipment_reference": str(shipment.reference),
                        "decision": "ELIGIBLE",
                        "predicates": {
                            "dispatch_eligibility": fact(),
                            "mission_compatibility": fact(),
                            "store_courier_nomination": fact("NOT_REQUIRED"),
                        },
                    }],
                }

        offer, _ = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=courier_ref,
            idempotency_key=f"test-custody-offer-{suffix}",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=Provider(),
        )
        assignment, _ = accept_mission_offer(
            offer_reference=offer.reference,
            authenticated_courier_principal_ref=courier_ref,
            idempotency_key=f"test-custody-accept-{suffix}",
        )
        attempt = PickupAttempt.objects.create(
            shipment=shipment,
            assignment=assignment,
            courier_principal_ref=courier_ref,
            idempotency_key=f"test-custody-arrival-{suffix}",
            arrived_by=self.owner,
        )
        handover = StorePackageHandover.objects.create(
            store=vendor_order.store,
            fulfillment_authorization=authorization,
            shipment_ref=str(shipment.reference),
            pickup_attempt_ref=str(attempt.reference),
            courier_principal_ref=courier_ref,
            idempotency_key=f"handover-{suffix}",
            handed_over_by=self.owner,
        )
        receipt = CourierReceipt.objects.create(
            pickup_attempt=attempt,
            store_handover_ref=str(handover.pk),
            received_by=self.owner,
            idempotency_key=f"test-custody-receipt-{suffix}",
        )
        ShipmentCustody.objects.create(
            shipment=shipment,
            pickup_attempt=attempt,
            courier_receipt=receipt,
            assignment=assignment,
            courier_principal_ref=courier_ref,
            store_handover_ref=str(handover.pk),
        )
        return handover


class SecurityTests(BaseCase):
    def test_track_hides_other_users_orders(self):
        order, _ = self.make_order(user=self.buyer)
        self.client.force_login(self.other)
        resp = self.client.get(reverse('orders:order_track'), {'order_id': order.id})
        self.assertIsNone(resp.context['order'])

    def test_track_requires_login(self):
        resp = self.client.get(reverse('orders:order_track'), {'order_id': 1})
        self.assertEqual(resp.status_code, 302)

    def test_vendor_does_not_see_unpaid_orders(self):
        _, vo = self.make_order(paid=False)
        self.client.force_login(self.owner)
        resp = self.client.get(reverse('orders:vendor_order_list', args=[self.store.slug]))
        shown = [o for sec in resp.context['sections'] for o in sec['orders']]
        self.assertNotIn(vo, shown)

    def test_login_next_is_not_open_redirect(self):
        resp = self.client.post(reverse('accounts:login'), {
            'username': '09120000001', 'password': 'pass12345!', 'next': 'https://evil.example/',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertNotIn('evil.example', resp.url)

    def test_logout_requires_post(self):
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get(reverse('accounts:logout')).status_code, 405)


class CheckoutTests(BaseCase):
    def test_order_uses_current_db_price(self):
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        Product.objects.filter(pk=self.product.pk).update(price=2000)  # فروشنده قیمت را عوض کرد
        resp = self.client.post(reverse('orders:order_create'), {
            'first_name': 'علی', 'last_name': 'رضایی',
            'phone_number': '09121234567', 'address': 'تهران، خیابان ولیعصر، پلاک ۱۲',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(OrderItem.objects.get().price, 2000)

    def test_cannot_add_inactive_product_to_cart(self):
        Product.objects.filter(pk=self.product.pk).update(is_active=False)
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        resp = self.client.get(reverse('cart:cart_detail'))
        self.assertEqual(len(resp.context['cart']), 0)


class PaymentTests(BaseCase):
    def test_finalize_is_idempotent(self):
        order, _ = self.make_order(qty=2)
        finalize_payment(order)
        finalize_payment(order)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertTrue(Order.objects.get(pk=order.pk).paid)

    def test_cannot_oversell_last_item(self):
        Product.objects.filter(pk=self.product.pk).update(stock=1)
        first, _ = self.make_order()
        second, _ = self.make_order(user=self.other)
        finalize_payment(first)
        with self.assertRaises(PaymentError):
            finalize_payment(second)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertFalse(Order.objects.get(pk=second.pk).paid)  # rollback شده است

    def test_payment_rolls_back_earlier_stock_decrements_on_later_failure(self):
        order, vo = self.make_order(qty=2)

        second_product = Product.objects.create(
            store=self.store,
            name='محصول بدون موجودی',
            price=2000,
            stock=0,
            is_active=True,
        )
        OrderItem.objects.create(
            vendor_order=vo,
            product=second_product,
            price=2000,
            quantity=1,
        )

        with self.assertRaises(PaymentError):
            finalize_payment(order)

        self.product.refresh_from_db()
        second_product.refresh_from_db()
        order.refresh_from_db()

        # کاهش موجودی محصول اول نیز باید همراه تراکنش Rollback شده باشد.
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(second_product.stock, 0)
        self.assertFalse(order.paid)

    def test_payment_rejected_if_any_vendor_order_is_cancelled(self):
        order, cancelled_vo = self.make_order(qty=2)
        VendorOrder.objects.create(order=order, store=self.store, status='pending')

        ok, _ = cancelled_vo.change_status('cancelled')
        self.assertTrue(ok)

        with self.assertRaises(PaymentError):
            finalize_payment(order)

        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertFalse(order.paid)
        self.assertEqual(self.product.stock, 5)


class StatusTests(BaseCase):
    def test_cancel_after_payment_restores_stock(self):
        order, vo = self.make_order(qty=2)
        finalize_payment(order)
        vo.refresh_from_db()
        ok, _ = vo.change_status('cancelled')
        self.assertTrue(ok)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

    def test_cancellation_revokes_active_fulfillment_authorization(self):
        order, vo = self.make_order(qty=2)
        finalize_payment(order)
        self.assertTrue(vo.change_status('processing')[0])
        authorization = self.authorize_vendor_order_shipment(vo)

        ok, _ = vo.change_status(
            'cancelled',
            by=self.owner,
            reason='commercial cancellation before handover',
        )

        self.assertTrue(ok)
        vo.refresh_from_db()
        authorization.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(vo.status, 'cancelled')
        self.assertEqual(
            authorization.status,
            VendorOrderFulfillmentAuthorization.Status.REVOKED,
        )
        self.assertEqual(authorization.snapshot['vendor_order']['status_at_authorization'], 'processing')
        self.assertEqual(authorization.revoked_by_id, self.owner.pk)
        self.assertTrue(authorization.revoked_at)
        self.assertEqual(
            authorization.revocation_reason,
            'commercial cancellation before handover',
        )
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(
            list(vo.status_logs.values_list("from_status", "to_status")),
            [("pending", "processing"), ("processing", "cancelled")],
        )

    def test_shipped_vendor_order_cannot_be_cancelled_or_restore_stock(self):
        order, vo = self.make_order(qty=2)
        finalize_payment(order)
        vo.refresh_from_db()

        self.assertTrue(vo.change_status("processing")[0])
        authorization = self.authorize_vendor_order_shipment(vo)
        self.record_store_handover(vo, authorization)
        self.assertTrue(vo.change_status("shipped")[0])

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

        ok, message = vo.change_status("cancelled")

        self.assertFalse(ok)
        self.assertTrue(message)
        vo.refresh_from_db()
        authorization.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(vo.status, "shipped")
        self.assertEqual(
            authorization.status,
            VendorOrderFulfillmentAuthorization.Status.ACTIVE,
        )
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(
            list(vo.status_logs.values_list("from_status", "to_status")),
            [("pending", "processing"), ("processing", "shipped")],
        )

    def test_invalid_transition_rejected(self):
        order, vo = self.make_order()
        finalize_payment(order)
        vo.refresh_from_db()
        vo.change_status('cancelled')
        ok, _ = vo.change_status('completed')
        self.assertFalse(ok)

    def test_stale_instance_uses_fresh_database_status(self):
        order, stale_vo = self.make_order()
        finalize_payment(order)
        fresh_vo = VendorOrder.objects.get(pk=stale_vo.pk)

        self.assertTrue(fresh_vo.change_status('processing')[0])
        authorization = self.authorize_vendor_order_shipment(fresh_vo)
        self.record_store_handover(fresh_vo, authorization)
        self.assertTrue(fresh_vo.change_status('shipped')[0])

        ok, message = stale_vo.change_status('processing')
        self.assertFalse(ok)
        self.assertTrue(message)

        stale_vo.refresh_from_db()
        self.assertEqual(stale_vo.status, 'shipped')
        self.assertEqual(stale_vo.status_logs.count(), 2)

    def test_duplicate_cancellation_does_not_restore_stock_twice_or_log_twice(self):
        order, stale_vo = self.make_order(qty=2)
        finalize_payment(order)

        fresh_vo = VendorOrder.objects.get(pk=stale_vo.pk)
        self.assertTrue(fresh_vo.change_status('cancelled')[0])
        self.assertTrue(stale_vo.change_status('cancelled')[0])

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(
            VendorOrder.objects.get(pk=stale_vo.pk).status_logs.count(), 1
        )


    def test_paid_cancellation_is_isolated_to_one_vendor_order_in_multi_store_order(self):
        order, first_vo = self.make_order(qty=2)

        second_owner = User.objects.create_user("09120000004", password="pass12345!")
        second_vendor = Vendor.objects.create(user=second_owner, name="Second Store Vendor")
        second_store = Store.objects.create(
            vendor=second_vendor,
            name="Second Store",
            slug="second-store-isolation",
            neighborhood="م",
            address="آدرس دوم",
            phone_number="022",
            is_active=True,
        )
        second_product = Product.objects.create(
            store=second_store,
            name="Second Store Product",
            price=2000,
            stock=7,
            is_active=True,
        )
        second_vo = VendorOrder.objects.create(
            order=order,
            store=second_store,
            status="pending",
        )
        OrderItem.objects.create(
            vendor_order=second_vo,
            product=second_product,
            price=2000,
            quantity=3,
        )

        finalize_payment(order)
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(second_product.stock, 4)

        first_vo.refresh_from_db()
        second_vo.refresh_from_db()
        ok, message = first_vo.change_status("cancelled")
        self.assertTrue(ok, message)

        first_vo.refresh_from_db()
        second_vo.refresh_from_db()
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        order.refresh_from_db()

        self.assertEqual(first_vo.status, "cancelled")
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(second_vo.status, "pending")
        self.assertEqual(second_product.stock, 4)
        self.assertTrue(order.paid)

        self.assertTrue(second_vo.change_status("processing")[0])
        second_vo.refresh_from_db()
        first_vo.refresh_from_db()
        self.assertEqual(second_vo.status, "processing")
        self.assertEqual(first_vo.status, "cancelled")

    def test_multi_store_completion_is_isolated_to_completed_vendor_order(self):
        order, first_vo = self.make_order(qty=2)

        second_owner = User.objects.create_user("09120000006", password="pass12345!")
        second_vendor = Vendor.objects.create(user=second_owner, name="Completion Isolation Vendor")
        second_store = Store.objects.create(
            vendor=second_vendor,
            name="Completion Isolation Store",
            slug="completion-isolation-store",
            neighborhood="م",
            address="آدرس دوم",
            phone_number="023",
            is_active=True,
        )
        StoreMembership.objects.create(
            store=second_store,
            user=self.owner,
            role=StoreMembership.Role.MANAGER,
        )
        second_product = Product.objects.create(
            store=second_store,
            name="Completion Isolation Product",
            price=2000,
            stock=7,
            is_active=True,
        )
        second_vo = VendorOrder.objects.create(
            order=order,
            store=second_store,
            status="pending",
        )
        OrderItem.objects.create(
            vendor_order=second_vo,
            product=second_product,
            price=2000,
            quantity=3,
        )

        finalize_payment(order)
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(second_product.stock, 4)

        self.assertTrue(first_vo.change_status("processing")[0])
        authorization = self.authorize_vendor_order_shipment(first_vo)
        self.record_store_handover(first_vo, authorization)
        self.assertTrue(first_vo.change_status("shipped")[0])
        self.assertTrue(first_vo.change_status("completed")[0])

        first_vo.refresh_from_db()
        second_vo.refresh_from_db()
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(first_vo.status, "completed")
        self.assertEqual(second_vo.status, "pending")
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(second_product.stock, 4)

        # The sibling VendorOrder remains independently actionable after completion.
        self.assertTrue(second_vo.change_status("processing")[0])
        second_vo.refresh_from_db()
        first_vo.refresh_from_db()
        self.assertEqual(first_vo.status, "completed")
        self.assertEqual(second_vo.status, "processing")


class StoreHoursTests(BaseCase):
    def test_hours_and_overnight(self):
        import datetime
        from django.utils import timezone
        tz = timezone.get_current_timezone()
        at = lambda h, m=0: datetime.datetime(2026, 10, 30, h, m, tzinfo=tz)
        self.store.opening_time = datetime.time(8, 0)
        self.store.closing_time = datetime.time(22, 0)
        self.assertTrue(self.store.is_within_hours(at(12)))
        self.assertFalse(self.store.is_within_hours(at(23)))
        self.store.opening_time = datetime.time(18, 0)   # بازه‌ی عبوری از نیمه‌شب
        self.store.closing_time = datetime.time(2, 0)
        self.assertTrue(self.store.is_within_hours(at(23)))
        self.assertTrue(self.store.is_within_hours(at(1)))
        self.assertFalse(self.store.is_within_hours(at(12)))

    def test_no_hours_means_always_open(self):
        self.assertTrue(self.store.is_within_hours())

    def _closed_now(self):
        import datetime
        from django.utils import timezone
        now = timezone.localtime()
        # بازه‌ای که شامل همین لحظه نیست
        start = (now + datetime.timedelta(hours=2)).time().replace(second=0, microsecond=0)
        end = (now + datetime.timedelta(hours=3)).time().replace(second=0, microsecond=0)
        Store.objects.filter(pk=self.store.pk).update(opening_time=start, closing_time=end)

    def _order_post(self, extra=None):
        data = {'saved_address': '', 'first_name': 'علی', 'last_name': 'رضایی',
                'phone_number': '09121234567', 'address': 'تهران، خیابان ولیعصر، پلاک ۱۲'}
        data.update(extra or {})
        return self.client.post(reverse('orders:order_create'), data)

    def test_closed_store_requires_choice(self):
        self._closed_now()
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        self._order_post()
        self.assertEqual(Order.objects.count(), 0)        # بدون انتخاب، سفارش ثبت نمی‌شود

    def test_closed_store_wait_marks_vendor_order(self):
        self._closed_now()
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        self._order_post({f'closed_{self.store.id}': 'wait'})
        self.assertTrue(VendorOrder.objects.get().deliver_at_opening)

    def test_closed_store_remove_creates_no_order(self):
        self._closed_now()
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        self._order_post({f'closed_{self.store.id}': 'remove'})
        self.assertEqual(Order.objects.count(), 0)

    def test_saved_address_is_used(self):
        from accounts.models import UserAddress
        addr = UserAddress.objects.create(
            user=self.buyer, title='منزل', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵', postal_code='1234567890',
            is_default=True,
        )
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        self.client.post(reverse('orders:order_create'), {'saved_address': addr.pk})
        order = Order.objects.get()
        self.assertEqual(order.first_name, 'سارا')
        self.assertIn('خیابان آزادی', order.address)


class PaymentFlowTests(BaseCase):
    def test_user_cancel_keeps_order_and_allows_retry(self):
        order, vo = self.make_order()
        self.client.force_login(self.buyer)
        url = reverse('orders:simulate_payment', args=[order.id])
        with self.settings(PAYMENT_SIMULATION=True):
            resp = self.client.post(url, {'action': 'cancel'})
            self.assertEqual(resp.context['reason'], 'user_cancel')
            vo.refresh_from_db()
            self.assertEqual(vo.status, 'pending')           # لغو نشده
            resp = self.client.post(url, {'action': 'success'})
            self.assertTrue(Order.objects.get(pk=order.pk).paid)

    def test_cancel_unpaid_order_cancels_all_vendor_orders(self):
        order, first_vo = self.make_order()
        second_vo = VendorOrder.objects.create(
            order=order, store=self.store, status='pending'
        )

        self.assertTrue(cancel_unpaid_order(order))

        first_vo.refresh_from_db()
        second_vo.refresh_from_db()
        self.assertEqual(first_vo.status, 'cancelled')
        self.assertEqual(second_vo.status, 'cancelled')
        self.assertEqual(first_vo.status_logs.count(), 1)
        self.assertEqual(second_vo.status_logs.count(), 1)

    def test_cancel_unpaid_order_does_not_cancel_paid_order(self):
        order, vo = self.make_order()
        finalize_payment(order)

        self.assertFalse(cancel_unpaid_order(order))

        vo.refresh_from_db()
        order.refresh_from_db()
        self.assertTrue(order.paid)
        self.assertEqual(vo.status, 'pending')


class FieldRuleTests(BaseCase):
    def test_english_name_rejected_and_persian_ok(self):
        from accounts.forms import UserRegisterForm
        base = {'phone_number': '09125550000', 'password1': 'Str0ng!Pass99', 'password2': 'Str0ng!Pass99'}
        bad = UserRegisterForm({**base, 'first_name': 'Ali', 'last_name': 'Reza'})
        self.assertFalse(bad.is_valid())
        self.assertIn('first_name', bad.errors)
        good = UserRegisterForm({**base, 'first_name': 'علی', 'last_name': 'رضایی'})
        self.assertTrue(good.is_valid(), good.errors)

    def test_persian_password_rejected(self):
        from accounts.forms import UserRegisterForm
        form = UserRegisterForm({'first_name': 'علی', 'last_name': 'رضایی', 'phone_number': '09125550001',
                                 'password1': 'رمزعبور12345', 'password2': 'رمزعبور12345'})
        self.assertFalse(form.is_valid())
        self.assertIn('password1', form.errors)

    def test_store_requires_hours_or_24h(self):
        """DM-039: every one of the 7 days must declare CLOSED, OPEN_24H or REGULAR hours.

        The legacy single opening/closing/works_24h fields were replaced by the weekly schedule.
        """
        from stores.forms import StoreRegisterForm
        category = StoreCategory.objects.create(name='صنف قانون ساعت', slug='hours-rule-category')
        data = {'name': 'بهار مارکت', 'slug': 'hours-rule-market', 'neighborhood': 'گلشهر',
                'address': 'تهران، گلشهر، خیابان اول، پلاک ۳', 'phone_number': '02112345678',
                'min_order_amount': '0', 'delivery_mode': 'free',
                'courier_responsibility': Store.COURIER_RESPONSIBILITY_PINMARKET,
                'categories': [str(category.pk)], 'primary_category': str(category.pk),
                'latitude': '35.700000', 'longitude': '51.340000'}

        def with_days(**fields):
            return {**data, **{f'weekly_{day}_{name}': value
                               for day in range(7) for name, value in fields.items()}}

        # بدون وضعیت هیچ روزی → نامعتبر
        missing = StoreRegisterForm(data)
        self.assertFalse(missing.is_valid())
        self.assertIn('weekly_0_status', missing.errors)
        # هر هفت روز ۲۴ ساعته → معتبر
        form = StoreRegisterForm(with_days(status='OPEN_24H'))
        self.assertTrue(form.is_valid(), form.errors)
        # هر هفت روز با ساعت کاری ۰۸:۰۰ تا ۲۲:۰۰ → معتبر
        form = StoreRegisterForm(with_days(status='REGULAR', opening_time='08:00', closing_time='22:00'))
        self.assertTrue(form.is_valid(), form.errors)
        # روز عادی بدون ساعت → نامعتبر
        form = StoreRegisterForm(with_days(status='REGULAR'))
        self.assertFalse(form.is_valid())


class JalaliTagTests(BaseCase):
    def test_known_dates(self):
        import datetime
        from common.jalali import format_jalali
        self.assertEqual(format_jalali(datetime.date(2025, 3, 21)), '۱۴۰۴/۰۱/۰۱')
        self.assertEqual(format_jalali(datetime.date(2026, 10, 30)), '۱۴۰۵/۰۸/۰۸')


class AdminUserTests(BaseCase):
    def test_superuser_cannot_demote_self_in_admin(self):
        su = User.objects.create_superuser('09120000004', password='pass12345!')
        self.client.force_login(su)
        resp = self.client.get(reverse('admin:accounts_user_change', args=[su.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertIn('is_superuser', resp.context['adminform'].readonly_fields)


class ProfileAddressTests(BaseCase):
    PAYLOAD = {
        'add_address_submit': '1', 'title': 'منزل', 'full_name': 'سارا احمدی',
        'phone_number': '09120001111', 'province': 'تهران', 'city': 'تهران',
        'address': 'خیابان آزادی، پلاک ۵', 'postal_code': '', 'is_default': 'on',
    }

    def test_postal_code_is_optional(self):
        from accounts.models import UserAddress
        self.client.force_login(self.buyer)
        resp = self.client.post(reverse('accounts:profile'), self.PAYLOAD)
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(UserAddress.objects.get().postal_code, '')

    def test_short_postal_code_shows_error_and_reopens_modal(self):
        from accounts.models import UserAddress
        self.client.force_login(self.buyer)
        resp = self.client.post(reverse('accounts:profile'), {**self.PAYLOAD, 'postal_code': '12345'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(UserAddress.objects.count(), 0)
        self.assertEqual(resp.context['open_modal'], 'addAddressModal')
        self.assertIn('postal_code', resp.context['address_form'].errors)
        self.assertContains(resp, 'کد پستی باید دقیقاً ۱۰ رقم باشد')

    def test_valid_postal_code_saved_with_persian_digits(self):
        from accounts.models import UserAddress
        self.client.force_login(self.buyer)
        self.client.post(reverse('accounts:profile'), {**self.PAYLOAD, 'postal_code': '۱۲۳۴۵۶۷۸۹۰'})
        self.assertEqual(UserAddress.objects.get().postal_code, '1234567890')

    def test_edit_address_error_reopens_its_modal(self):
        from accounts.models import UserAddress
        addr = UserAddress.objects.create(
            user=self.buyer, title='منزل', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵', postal_code='',
        )
        self.client.force_login(self.buyer)
        data = {**self.PAYLOAD, 'postal_code': '123'}
        data.pop('add_address_submit')
        data.update({'edit_address_submit': '1', 'address_id': addr.id})
        resp = self.client.post(reverse('accounts:profile'), data)
        self.assertEqual(resp.context['open_modal'], f'editAddressModal{addr.id}')
        self.assertContains(resp, 'کد پستی باید دقیقاً ۱۰ رقم باشد')

    def test_profile_has_back_button_and_button_order(self):
        self.client.force_login(self.buyer)
        html = self.client.get(reverse('accounts:profile')).content.decode()
        self.assertIn('بازگشت به لیست فروشگاه‌ها', html)
        self.assertLess(html.index('ویرایش اطلاعات شخصی'), html.index('ثبت نام فروشگاه من'))


class StorePageButtonTests(BaseCase):
    def test_store_detail_has_yellow_back_button(self):
        html = self.client.get(reverse('stores:store_detail', args=[self.store.slug])).content.decode()
        self.assertIn('class="fm-back"', html)
        self.assertNotIn('btn-warning', html)
        self.assertIn('بازگشت به لیست فروشگاه‌ها', html)

    def test_dashboard_buttons_under_title(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:vendor_dashboard')).content.decode()
        title = html.index('پنل مدیریت فروشگاه')
        orders = html.index('مدیریت سفارش‌ها', title)   # از بعد از عنوان (کامنت CSS بالای صفحه نادیده گرفته شود)
        edit = html.index('ویرایش اطلاعات و ساعت کاری فروشگاه', title)
        products = html.index('محصولات فروشگاه', title)
        self.assertTrue(title < orders < edit < products)

    def _register_payload(self, **overrides):
        category = StoreCategory.objects.create(
            name='صنف ثبت فروشگاه',
            slug=f'register-store-category-{StoreCategory.objects.count()}',
        )
        data = {
            'name': 'بهار مارکت',
            'slug': 'bahar-market',
            'neighborhood': 'گلشهر',
            'address': 'تهران، گلشهر، خیابان اول، پلاک ۳',
            'phone_number': '02112345678',
            'min_order_amount': '0',
            'delivery_mode': 'free',
            'courier_responsibility': Store.COURIER_RESPONSIBILITY_PINMARKET,
            'categories': [str(category.pk)],
            'primary_category': str(category.pk),
        }
        for day in range(7):
            data[f'weekly_{day}_status'] = 'CLOSED'
        data.update(overrides)
        return data

    def test_store_registration_requires_location(self):
        from stores.forms import StoreRegisterForm

        form = StoreRegisterForm(self._register_payload(latitude='', longitude=''))
        self.assertFalse(form.is_valid())
        self.assertIn('latitude', form.errors)

    def test_register_page_requires_location_before_creating_store(self):
        newbie = User.objects.create_user('09129990000', password='pass12345!')
        self.client.force_login(newbie)
        resp = self.client.get(reverse('stores:store_register'))
        self.assertContains(resp, 'ثبت موقعیت مکانی فروشگاه')
        self.assertContains(resp, 'تشخیص خودکار موقعیت من')

        payload = self._register_payload(latitude='', longitude='')
        resp = self.client.post(reverse('stores:store_register'), payload)
        self.assertEqual(resp.status_code, 200)
        self.assertIn('latitude', resp.context['form'].errors)
        self.assertFalse(Store.objects.filter(slug='bahar-market').exists())

        payload.update({'latitude': '35.700000', 'longitude': '51.340000'})
        resp = self.client.post(reverse('stores:store_register'), payload)
        self.assertEqual(resp.status_code, 302)
        store = Store.objects.get(slug='bahar-market')
        self.assertEqual(store.latitude, Decimal('35.700000'))
        self.assertEqual(store.longitude, Decimal('51.340000'))

    def test_edit_page_renders(self):
        self.client.force_login(self.owner)
        resp = self.client.get(reverse('stores:store_edit'))
        self.assertContains(resp, 'ثبت موقعیت مکانی فروشگاه')


class ProfileEditMobileTests(BaseCase):
    """شماره موبایل شناسه ثابت حساب است و از فرم پروفایل تغییر نمی‌کند."""

    def _browser_post(self, **extra):
        data = {'edit_profile_submit': '1', 'first_name': 'علی', 'last_name': 'رضایی', 'email': ''}
        data.update(extra)
        return self.client.post(reverse('accounts:profile'), data)

    def test_mobile_survives_profile_edit(self):
        self.client.force_login(self.buyer)
        resp = self._browser_post()
        self.assertEqual(resp.status_code, 302)
        self.buyer.refresh_from_db()
        self.assertEqual(self.buyer.mobile, '+989120000001')
        self.assertEqual(self.buyer.username, '09120000001')
        self.assertEqual(self.buyer.first_name, 'علی')

    def test_two_users_can_edit_profile_without_changing_mobile(self):
        original_mobiles = {
            self.buyer.pk: self.buyer.mobile,
            self.other.pk: self.other.mobile,
        }
        for user in (self.buyer, self.other):
            self.client.force_login(user)
            self.assertEqual(self._browser_post().status_code, 302)

        for user_id, mobile in original_mobiles.items():
            self.assertEqual(User.objects.get(pk=user_id).mobile, mobile)

    def test_forged_username_is_ignored(self):
        self.client.force_login(self.buyer)
        self._browser_post(username='hacker')
        self.buyer.refresh_from_db()
        self.assertEqual(self.buyer.mobile, '+989120000001')
        self.assertEqual(self.buyer.username, '09120000001')

    def test_superuser_keeps_mobile_and_flags(self):
        su = User.objects.create_superuser('09120000005', password='pass12345!')
        self.client.force_login(su)
        self.assertEqual(self._browser_post().status_code, 302)
        su.refresh_from_db()
        self.assertEqual(su.mobile, '+989120000005')
        self.assertTrue(su.is_staff)
        self.assertTrue(su.is_superuser)


class PageLayoutTests(BaseCase):
    BACK = 'btn btn-warning text-dark fw-semibold px-3 rounded-pill shadow-sm'

    def test_profile_header_matches_dashboard(self):
        self.client.force_login(self.owner)
        profile = self.client.get(reverse('accounts:profile')).content.decode()
        dash = self.client.get(reverse('stores:vendor_dashboard')).content.decode()
        self.assertNotIn('margin-top: 70px', profile)
        self.assertIn('container my-4', profile)
        # هر دو صفحه لینک بازگشتِ فلشی یکسان دارند
        self.assertIn('class="fm-back"', profile)
        self.assertIn('class="fm-back"', dash)
        self.assertIn('بازگشت به لیست فروشگاه‌ها', profile)

    def test_store_register_has_cancel_and_hours_selects(self):
        self.client.force_login(User.objects.create_user('09128880000', password='pass12345!'))
        html = self.client.get(reverse('stores:store_register')).content.decode()
        self.assertIn('انصراف', html)
        # DM-039: the single opening/closing picker was replaced by a per-day weekly schedule
        self.assertIn('id="weekly-hours-section"', html)
        self.assertIn('id="weekly-copy-button"', html)
        for day in range(7):
            self.assertIn(f'id="id_weekly_{day}_status"', html)
            self.assertIn(f'name="weekly_{day}_opening_time"', html)
            self.assertIn(f'name="weekly_{day}_closing_time"', html)

    def test_store_edit_buttons_same_size(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:store_edit')).content.decode()
        self.assertIn('grid-template-columns: 1fr 1fr', html)   # دو ستون هم‌اندازه
        self.assertIn('btn btn-warning fw-bold rounded-pill px-4 shadow-sm', html)


class DashboardTests(BaseCase):
    def test_product_status_badges(self):
        Product.objects.create(store=self.store, name='مخفی', price=5, stock=1, is_active=False)
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:vendor_dashboard')).content.decode()
        self.assertIn('فعال — نمایش در سایت', html)
        self.assertIn('غیرفعال — برای مشتری نمایش داده نمی‌شود', html)

    def test_orders_counter_drops_after_shipping(self):
        order, vo = self.make_order()
        finalize_payment(order)
        self.client.force_login(self.owner)
        url = reverse('stores:vendor_dashboard')
        self.assertEqual(self.client.get(url).context['orders_count'], 1)
        vo.refresh_from_db()
        self.assertEqual(self.client.get(url).context['orders_count'], 1)     # در حال بررسی: هنوز در انتظار اقدام
        vo.change_status('processing')
        self.assertEqual(self.client.get(url).context['orders_count'], 1)     # در حال آماده‌سازی: همچنان
        vo.refresh_from_db()
        authorization = self.authorize_vendor_order_shipment(vo)
        self.record_store_handover(vo, authorization)
        vo.change_status('shipped')
        self.assertEqual(self.client.get(url).context['orders_count'], 0)     # ارسال شد ← کم می‌شود


class ClosedStoreNoticeTests(BaseCase):
    def _close_by_hours(self):
        import datetime
        from django.utils import timezone
        now = timezone.localtime()
        start = (now + datetime.timedelta(hours=2)).time().replace(second=0, microsecond=0)
        end = (now + datetime.timedelta(hours=3)).time().replace(second=0, microsecond=0)
        Store.objects.filter(pk=self.store.pk).update(opening_time=start, closing_time=end)

    def test_outside_hours_shows_notice_but_keeps_add_to_cart(self):
        self._close_by_hours()
        html = self.client.get(reverse('stores:product_detail', args=[self.product.id])).content.decode()
        self.assertIn('الان بسته است', html)
        self.assertIn('add-to-cart-form', html)

    def test_manual_close_hides_add_to_cart_everywhere(self):
        Store.objects.filter(pk=self.store.pk).update(is_open=False)
        html = self.client.get(reverse('stores:product_detail', args=[self.product.id])).content.decode()
        self.assertIn('فعلاً سفارش نمی‌پذیرد', html)
        self.assertNotIn('class="add-to-cart-form', html)
        html = self.client.get(reverse('stores:store_detail', args=[self.store.slug])).content.decode()
        self.assertIn('فروشگاه سفارش نمی‌پذیرد', html)
        self.assertNotIn('class="add-to-cart-form', html)

    def test_search_results_badge(self):
        Store.objects.filter(pk=self.store.pk).update(is_open=False)
        html = self.client.get(reverse('stores:store_list'), {'q': 'شیر'}).content.decode()
        self.assertIn('فروشگاه فعلاً سفارش نمی‌پذیرد', html)


class CartBadgeTests(BaseCase):
    def test_badge_counts_items_not_units(self):
        p2 = Product.objects.create(store=self.store, name='نان', price=500, stock=9, is_active=True)
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        r = self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 3}, **ajax)
        self.assertEqual(r.json()['cart_count'], 1)
        r = self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1}, **ajax)
        self.assertEqual(r.json()['cart_count'], 1)           # همان قلم
        r = self.client.post(reverse('cart:cart_add', args=[p2.id]), {'quantity': 1}, **ajax)
        self.assertEqual(r.json()['cart_count'], 2)
        self.assertEqual(self.client.get(reverse('cart:cart_count')).json()['count'], 2)

    def test_only_one_add_to_cart_handler_per_page(self):
        # دو هندلر روی یک فرم = دو درخواست همزمان و شمارنده‌ی ناپایدار
        for name, args in (('stores:store_detail', [self.store.slug]), ('stores:product_detail', [self.product.id])):
            html = self.client.get(reverse(name, args=args)).content.decode()
            self.assertEqual(html.count("querySelectorAll('.add-to-cart-form')"), 1, name)


class OrderListCleanupTests(BaseCase):
    def _checkout(self):
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        return self.client.post(reverse('orders:order_create'), {
            'saved_address': '', 'first_name': 'علی', 'last_name': 'رضایی',
            'phone_number': '09121234567', 'address': 'تهران، خیابان ولیعصر، پلاک ۱۲',
        })

    def test_new_checkout_supersedes_old_unpaid_order(self):
        self.client.force_login(self.buyer)
        self._checkout()
        first = Order.objects.get()
        self._checkout()
        self.assertEqual(Order.objects.count(), 2)
        previous_vendor_order = first.vendor_orders.get()
        self.assertEqual(previous_vendor_order.status, 'cancelled')
        self.assertEqual(
            list(previous_vendor_order.status_logs.values_list(
                'from_status', 'to_status'
            )),
            [('pending', 'cancelled')],
        )
        self.assertEqual(
            previous_vendor_order.status_logs.get().changed_by,
            self.buyer,
        )
        orders = list(self.client.get(reverse('orders:my_orders')).context['orders'])
        self.assertNotIn(first, orders)            # لغوشده‌ی پرداخت‌نشده نمایش داده نمی‌شود
        self.assertEqual(len(orders), 1)

    def test_paid_cancelled_order_still_listed_without_pay_button(self):
        order, vo = self.make_order()
        finalize_payment(order)
        vo.refresh_from_db()
        vo.change_status('cancelled')
        self.client.force_login(self.buyer)
        resp = self.client.get(reverse('orders:my_orders'))
        self.assertIn(order, list(resp.context['orders']))
        self.assertNotContains(resp, 'ادامه پرداخت')


class LocationBase(BaseCase):
    """سه فروشگاه: نزدیک، دور، و بدون موقعیت. نقطه‌ی مشتری: میدان آزادی تهران."""
    HOME = {'lat': '35.699700', 'lng': '51.338000'}

    def make_store(self, name, lat=None, lng=None, **extra):
        owner = User.objects.create_user(f'0913{Store.objects.count():07d}', password='pass12345!')
        vendor = Vendor.objects.create(user=owner, name=owner.mobile)
        store = Store.objects.create(
            vendor=vendor, name=name, slug=f'slug-{Store.objects.count()}', neighborhood='م',
            address='آدرس', phone_number='021', is_active=True, latitude=lat, longitude=lng, **extra,
        )
        StoreMembership.objects.create(
            store=store, user=owner, role=StoreMembership.Role.OWNER,
        )
        return store

    def setUp(self):
        super().setUp()
        self.near = self.make_store('نزدیک', '35.701000', '51.341000')    # حدود ۳۰۰ متر
        self.far = self.make_store('دور', '35.800000', '51.500000')       # حدود ۱۷ کیلومتر
        self.nocoord = self.make_store('بدون‌موقعیت')

    def choose_home(self):
        return self.client.post(reverse('stores:set_location'), {**self.HOME, 'source': 'map', 'next': '/'})

    def names(self, resp):
        return [s.name for s in resp.context['stores']]


class NearestSortTests(LocationBase):
    def test_no_location_keeps_original_behaviour(self):
        resp = self.client.get(reverse('stores:store_list'))
        self.assertIsNone(resp.context['active_location'])
        self.assertTrue(all(s.distance_text == '' for s in resp.context['stores']))

    def test_nearest_first_and_no_coords_last(self):
        self.choose_home()
        resp = self.client.get(reverse('stores:store_list'))
        names = self.names(resp)
        self.assertLess(names.index('نزدیک'), names.index('دور'))
        self.assertLess(names.index('دور'), names.index('بدون‌موقعیت'))
        near = [s for s in resp.context['stores'] if s.name == 'نزدیک'][0]
        self.assertTrue(near.distance_text.endswith('متر'), near.distance_text)
        self.assertContains(resp, 'نقطه‌ی انتخابی روی نقشه')

    def test_open_stores_come_before_closer_closed_ones(self):
        Store.objects.filter(pk=self.near.pk).update(is_open=False)
        self.choose_home()
        names = self.names(self.client.get(reverse('stores:store_list')))
        self.assertLess(names.index('دور'), names.index('نزدیک'))

    def test_radius_filter(self):
        self.choose_home()
        resp = self.client.get(reverse('stores:store_list'), {'r': '2'})
        self.assertEqual(self.names(resp), ['نزدیک'])
        resp = self.client.get(reverse('stores:store_list'), {'r': 'abc'})   # نامعتبر = بدون فیلتر
        self.assertEqual(len(resp.context['stores']), 4)                     # فروشگاه پایه + سه فروشگاه همین تست


class SetLocationTests(LocationBase):
    def test_rejects_outside_iran_and_garbage(self):
        for data in ({'lat': '48.85', 'lng': '2.35'}, {'lat': 'x', 'lng': 'y'}, {'lat': 'nan', 'lng': '51'}, {}):
            self.client.post(reverse('stores:set_location'), data)
            self.assertNotIn('active_location', self.client.session)

    def test_address_with_coordinates(self):
        from accounts.models import UserAddress
        addr = UserAddress.objects.create(
            user=self.buyer, title='منزل', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵', latitude='35.699700', longitude='51.338000',
        )
        self.client.force_login(self.buyer)
        self.client.post(reverse('stores:set_location'), {'address_id': addr.pk})
        self.assertEqual(self.client.session['active_location']['label'], 'منزل')

    def test_address_without_coordinates_rejected(self):
        from accounts.models import UserAddress
        addr = UserAddress.objects.create(
            user=self.buyer, title='کار', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵',
        )
        self.client.force_login(self.buyer)
        self.client.post(reverse('stores:set_location'), {'address_id': addr.pk})
        self.assertNotIn('active_location', self.client.session)

    def test_cannot_use_someone_elses_address(self):
        from accounts.models import UserAddress
        addr = UserAddress.objects.create(
            user=self.other, title='خصوصی', full_name='ا ب', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵', latitude='35.7', longitude='51.3',
        )
        self.client.force_login(self.buyer)
        resp = self.client.post(reverse('stores:set_location'), {'address_id': addr.pk})
        self.assertEqual(resp.status_code, 404)
        self.assertNotIn('active_location', self.client.session)

    def test_guest_cannot_use_address_id(self):
        self.client.post(reverse('stores:set_location'), {'address_id': '1'})
        self.assertNotIn('active_location', self.client.session)

    def test_default_address_is_fallback(self):
        from accounts.models import UserAddress
        UserAddress.objects.create(
            user=self.buyer, title='منزل', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵',
            latitude='35.699700', longitude='51.338000', is_default=True,
        )
        self.client.force_login(self.buyer)
        resp = self.client.get(reverse('stores:store_list'))
        self.assertEqual(resp.context['active_location']['label'], 'منزل')
        self.assertEqual(self.names(resp)[0], 'نزدیک')

    def test_clear_location(self):
        self.choose_home()
        self.client.post(reverse('stores:clear_location'), {'next': '/'})
        self.assertNotIn('active_location', self.client.session)

    def test_next_is_not_open_redirect(self):
        resp = self.client.post(reverse('stores:set_location'), {**self.HOME, 'next': 'https://evil.example/'})
        self.assertNotIn('evil.example', resp.url)

    def test_set_location_requires_post(self):
        self.assertEqual(self.client.get(reverse('stores:set_location')).status_code, 405)


class NearbyApiTests(LocationBase):
    def test_rows_sorted_with_distance_and_skip_no_coords(self):
        self.choose_home()
        data = self.client.get(reverse('stores:nearby_json')).json()
        names = [s['name'] for s in data['stores']]
        self.assertEqual(names[:2], ['نزدیک', 'دور'])
        self.assertNotIn('بدون‌موقعیت', names)
        row = data['stores'][0]
        for key in ('id', 'lat', 'lng', 'open', 'hours', 'distance_km', 'distance_text', 'url'):
            self.assertIn(key, row)
        self.assertLess(row['distance_km'], 1)
        self.assertEqual(data['center']['label'], 'نقطه‌ی انتخابی روی نقشه')

    def test_without_location_has_null_distance(self):
        data = self.client.get(reverse('stores:nearby_json')).json()
        self.assertIsNone(data['center'])
        self.assertTrue(all(s['distance_km'] is None for s in data['stores']))

    def test_explicit_lat_lng_and_radius(self):
        data = self.client.get(reverse('stores:nearby_json'), {'lat': '35.6997', 'lng': '51.338', 'r': '2'}).json()
        self.assertEqual([s['name'] for s in data['stores']], ['نزدیک'])

    def test_bounding_box(self):
        box = {'south': '35.69', 'north': '35.71', 'west': '51.33', 'east': '51.35'}
        data = self.client.get(reverse('stores:nearby_json'), box).json()
        self.assertEqual([s['name'] for s in data['stores']], ['نزدیک'])

    def test_bad_params_are_400(self):
        self.assertEqual(self.client.get(reverse('stores:nearby_json'), {'south': '1'}).status_code, 400)
        self.assertEqual(self.client.get(reverse('stores:nearby_json'), {'lat': 'x', 'lng': '1'}).status_code, 400)

    def test_inactive_stores_not_listed(self):
        Store.objects.filter(pk=self.near.pk).update(is_active=False)
        names = [s['name'] for s in self.client.get(reverse('stores:nearby_json')).json()['stores']]
        self.assertNotIn('نزدیک', names)


class MapPageTests(LocationBase):
    def test_map_page_and_tabs(self):
        self.choose_home()
        resp = self.client.get(reverse('stores:store_map'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'id="store-map"')
        self.assertContains(resp, 'id="map-config"')
        self.assertEqual(resp.context['map_config']['center']['lat'], 35.6997)
        self.assertContains(resp, 'نقشه‌ی فروشگاه‌ها')

    def test_list_page_has_location_bar_and_modal(self):
        html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertIn('انتخاب موقعیت', html)
        self.assertIn('id="locationModal"', html)
        self.assertIn('مثلاً برای سفارش به نشانی شخص دیگر', html)

    def test_picker_lists_addresses_with_and_without_coordinates(self):
        from accounts.models import UserAddress
        base = dict(user=self.buyer, full_name='سارا احمدی', phone_number='09120001111',
                    province='تهران', city='تهران', address='خیابان آزادی پلاک ۵')
        UserAddress.objects.create(title='منزل', latitude='35.7', longitude='51.3', **base)
        UserAddress.objects.create(title='محل‌کار', **base)
        self.client.force_login(self.buyer)
        html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertIn('name="address_id"', html)
        self.assertIn('این آدرس موقعیت روی نقشه ندارد', html)


class AddressCoordinatesTests(BaseCase):
    PAYLOAD = {
        'add_address_submit': '1', 'title': 'منزل', 'full_name': 'سارا احمدی',
        'phone_number': '09120001111', 'province': 'تهران', 'city': 'تهران',
        'address': 'خیابان آزادی، پلاک ۵', 'postal_code': '', 'is_default': 'on',
    }

    def _post(self, **extra):
        self.client.force_login(self.buyer)
        return self.client.post(reverse('accounts:profile'), {**self.PAYLOAD, **extra})

    def test_coordinates_are_optional(self):
        from accounts.models import UserAddress
        self.assertEqual(self._post().status_code, 302)
        self.assertIsNone(UserAddress.objects.get().latitude)

    def test_coordinates_saved(self):
        from accounts.models import UserAddress
        self.assertEqual(self._post(latitude='35.699700', longitude='51.338000').status_code, 302)
        addr = UserAddress.objects.get()
        self.assertEqual((float(addr.latitude), float(addr.longitude)), (35.6997, 51.338))

    def test_half_coordinates_rejected_and_modal_reopened(self):
        from accounts.models import UserAddress
        resp = self._post(latitude='35.699700', longitude='')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(UserAddress.objects.count(), 0)
        self.assertEqual(resp.context['open_modal'], 'addAddressModal')
        self.assertContains(resp, 'موقعیت ناقص است')

    def test_outside_iran_rejected(self):
        from accounts.models import UserAddress
        resp = self._post(latitude='48.85', longitude='2.35')
        self.assertEqual(UserAddress.objects.count(), 0)
        self.assertContains(resp, 'خارج از محدوده‌ی ایران')

    def test_profile_has_map_component_and_badge(self):
        from accounts.models import UserAddress
        UserAddress.objects.create(
            user=self.buyer, title='منزل', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵', latitude='35.7', longitude='51.3',
        )
        self.client.force_login(self.buyer)
        html = self.client.get(reverse('accounts:profile')).content.decode()
        self.assertIn('fm-geo-field', html)
        self.assertIn('موقعیت روی نقشه ثبت شده', html)


# ======================= مرحله‌ی ۳: شعاع ارسال و هزینه‌ی پیک =======================
import re
from decimal import Decimal

from common.geo import haversine_km
from common.jalali import to_persian_digits
from stores.delivery import compute_delivery, round_up


def _store(**kw):
    """فروشگاه ذخیره‌نشده برای تست محاسبه (مبدأ: ۳٫۲ کیلومتر شمال میدان آزادی)."""
    defaults = dict(latitude=Decimal('35.700000'), longitude=Decimal('51.340000'),
                    delivery_mode='paid', delivery_base_fee=Decimal(0), delivery_fee_per_km=Decimal(0))
    defaults.update(kw)
    return Store(**defaults)


DEST = (35.728800, 51.340000)   # ≈ ۳٫۲ کیلومتر از فروشگاه
DIST = haversine_km(35.7, 51.34, *DEST)


class DeliveryCalcTests(TestCase):
    def test_free_store(self):
        calc = compute_delivery(_store(delivery_mode='free'), 1000, DEST)
        self.assertEqual(calc['fee'], 0)
        self.assertFalse(calc['out_of_range'])

    def test_free_mode_ignores_leftover_fees(self):
        store = _store(delivery_mode='free', delivery_base_fee=Decimal(9000), delivery_fee_per_km=Decimal(3000))
        self.assertEqual(compute_delivery(store, 1000, DEST)['fee'], 0)
        self.assertFalse(compute_delivery(store, 1000, None)['needs_location'])

    def test_paid_mode_without_threshold_is_never_free(self):
        store = _store(delivery_base_fee=Decimal(8000))
        self.assertEqual(compute_delivery(store, 10 ** 9, DEST)['fee'], 8000)
        self.assertFalse(compute_delivery(store, 10 ** 9, DEST)['free'])

    def test_base_fee_only_ignores_distance(self):
        calc = compute_delivery(_store(delivery_base_fee=Decimal(8000)), 1000, DEST)
        self.assertEqual(calc['fee'], 8000)

    def test_per_km_fee_rounded_up_to_500(self):
        store = _store(delivery_base_fee=Decimal(10000), delivery_fee_per_km=Decimal(2000))
        calc = compute_delivery(store, 1000, DEST)
        expected = round_up(Decimal(10000) + Decimal(2000) * Decimal(str(round(DIST, 2))))
        self.assertEqual(calc['fee'], expected)
        self.assertEqual(calc['fee'] % 500, 0)
        self.assertTrue(16000 <= calc['fee'] <= 17000)

    def test_free_delivery_threshold(self):
        store = _store(delivery_base_fee=Decimal(10000), free_delivery_threshold=Decimal(50000))
        self.assertEqual(compute_delivery(store, 49999, DEST)['fee'], 10000)
        calc = compute_delivery(store, 50000, DEST)
        self.assertEqual(calc['fee'], 0)
        self.assertTrue(calc['free'])

    def test_radius(self):
        self.assertTrue(compute_delivery(_store(delivery_radius_km=Decimal('3.0')), 1, DEST)['out_of_range'])
        self.assertFalse(compute_delivery(_store(delivery_radius_km=Decimal('5.0')), 1, DEST)['out_of_range'])

    def test_needs_location_only_when_distance_matters(self):
        self.assertTrue(compute_delivery(_store(delivery_fee_per_km=Decimal(1000)), 1, None)['needs_location'])
        self.assertTrue(compute_delivery(_store(delivery_radius_km=Decimal('3.0')), 1, None)['needs_location'])
        self.assertFalse(compute_delivery(_store(delivery_base_fee=Decimal(5000)), 1, None)['needs_location'])
        no_coords = _store(latitude=None, longitude=None, delivery_radius_km=Decimal('3.0'))
        self.assertFalse(compute_delivery(no_coords, 1, None)['needs_location'])

    def test_far_warning(self):
        far_dest = (35.80, 51.34)     # ≈ ۱۱ کیلومتر
        self.assertTrue(compute_delivery(_store(), 1, far_dest)['far'])
        self.assertFalse(compute_delivery(_store(), 1, DEST)['far'])
        self.assertFalse(compute_delivery(_store(delivery_radius_km=Decimal('3.0')), 1, far_dest)['far'])

    def test_unknown_point_uses_base_only(self):
        store = _store(delivery_base_fee=Decimal(10000), delivery_fee_per_km=Decimal(2000))
        calc = compute_delivery(store, 1, None)
        self.assertEqual(calc['fee'], 10000)
        self.assertIsNone(calc['distance_km'])


class CheckoutDeliveryBase(BaseCase):
    def setUp(self):
        super().setUp()
        Store.objects.filter(pk=self.store.pk).update(
            latitude=Decimal('35.700000'), longitude=Decimal('51.340000'),
            delivery_mode='paid', delivery_base_fee=Decimal(10000), delivery_fee_per_km=Decimal(2000),
            delivery_radius_km=Decimal('5.0'),
        )
        from accounts.models import UserAddress
        self.home = UserAddress.objects.create(
            user=self.buyer, title='منزل', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵',
            latitude='35.728800', longitude='51.340000', is_default=True,
        )
        self.expected_fee = round_up(Decimal(10000) + Decimal(2000) * Decimal(str(round(DIST, 2))))
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})

    def checkout(self, **data):
        return self.client.post(reverse('orders:order_create'), data)

    def add_second_store(self, lat='35.710000', lng='51.340000', **fields):
        owner = User.objects.create_user('09135550000', password='pass12345!')
        vendor = Vendor.objects.create(user=owner, name=owner.mobile)
        store2 = Store.objects.create(
            vendor=vendor, name='دوم', slug='second', neighborhood='م', address='آدرس',
            phone_number='021', is_active=True, latitude=lat, longitude=lng, **fields,
        )
        StoreMembership.objects.create(
            store=store2, user=owner, role=StoreMembership.Role.OWNER,
        )
        p2 = Product.objects.create(store=store2, name='نان', price=500, stock=9, is_active=True)
        self.client.post(reverse('cart:cart_add', args=[p2.id]), {'quantity': 1})
        return store2


class CheckoutFeeTests(CheckoutDeliveryBase):
    def test_fee_distance_and_totals_saved(self):
        resp = self.checkout(saved_address=self.home.pk)
        self.assertEqual(resp.status_code, 302)
        order = Order.objects.get()
        vo = order.vendor_orders.get()
        self.assertEqual(vo.delivery_fee, self.expected_fee)
        self.assertAlmostEqual(float(vo.delivery_distance_km), DIST, places=1)
        self.assertEqual(float(order.latitude), 35.7288)
        self.assertEqual(order.get_items_cost(), 1000)
        self.assertEqual(order.get_total_cost(), 1000 + self.expected_fee)
        self.assertEqual(order.get_delivery_cost(), self.expected_fee)

    def test_payment_page_shows_total_with_delivery(self):
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        with self.settings(PAYMENT_SIMULATION=True):
            html = self.client.get(reverse('orders:simulate_payment', args=[order.id])).content.decode()
        self.assertIn(fm(1000 + self.expected_fee), html)
        self.assertIn('هزینه‌ی ارسال', html)

    def test_free_delivery_threshold_applies(self):
        Store.objects.filter(pk=self.store.pk).update(free_delivery_threshold=Decimal(500))
        self.checkout(saved_address=self.home.pk)
        self.assertEqual(Order.objects.get().vendor_orders.get().delivery_fee, 0)

    def test_get_shows_estimate_for_default_address(self):
        resp = self.client.get(reverse('orders:order_create'))
        group = resp.context['groups'][0]
        self.assertEqual(group['calc']['fee'], self.expected_fee)
        self.assertEqual(resp.context['point_label'], 'منزل')
        self.assertEqual(resp.context['payable_total'], 1000 + self.expected_fee)

    def test_fee_is_frozen_after_store_changes_prices(self):
        self.checkout(saved_address=self.home.pk)
        Store.objects.filter(pk=self.store.pk).update(delivery_base_fee=Decimal(99000))
        self.assertEqual(Order.objects.get().get_total_cost(), 1000 + self.expected_fee)


class CheckoutRangeTests(CheckoutDeliveryBase):
    def test_out_of_range_blocks_without_ack(self):
        Store.objects.filter(pk=self.store.pk).update(delivery_radius_km=Decimal('2.0'))
        resp = self.checkout(saved_address=self.home.pk)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(resp, 'به این آدرس ارسال نمی‌کند')

    def test_out_of_range_only_store_removed_leaves_nothing(self):
        Store.objects.filter(pk=self.store.pk).update(delivery_radius_km=Decimal('2.0'))
        resp = self.checkout(saved_address=self.home.pk, **{f'range_{self.store.id}': 'remove'})
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(resp, 'همه‌ی کالاها از سفارش حذف شدند')

    def test_out_of_range_store_removed_other_store_ordered(self):
        Store.objects.filter(pk=self.store.pk).update(delivery_radius_km=Decimal('2.0'))
        store2 = self.add_second_store()
        resp = self.checkout(saved_address=self.home.pk, **{f'range_{self.store.id}': 'remove'})
        self.assertEqual(resp.status_code, 302)
        order = Order.objects.get()
        self.assertEqual([v.store for v in order.vendor_orders.all()], [store2])
        self.assertEqual(self.client.session['cart'].get(str(self.product.id), {}).get('quantity'), 1)  # در سبد می‌ماند

    def test_far_warning_is_shown_not_blocking(self):
        Store.objects.filter(pk=self.store.pk).update(delivery_radius_km=None)
        Store.objects.filter(pk=self.store.pk).update(latitude=Decimal('35.800000'))   # ≈ ۸ کیلومتر
        resp = self.client.get(reverse('orders:order_create'))
        self.assertContains(resp, 'فاصله‌ی این فروشگاه تا مقصد زیاد است')
        self.assertEqual(self.checkout(saved_address=self.home.pk).status_code, 302)


class CheckoutLocationRequiredTests(CheckoutDeliveryBase):
    MANUAL = {'saved_address': '', 'first_name': 'علی', 'last_name': 'رضایی',
              'phone_number': '09121234567', 'address': 'تهران، خیابان ولیعصر، پلاک ۱۲'}

    def test_manual_address_without_point_is_blocked(self):
        resp = self.checkout(**self.MANUAL)
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(resp, 'موقعیت تحویل را روی نقشه مشخص کنید')

    def test_manual_address_with_point_works(self):
        resp = self.checkout(**self.MANUAL, latitude='35.728800', longitude='51.340000')
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Order.objects.get().vendor_orders.get().delivery_fee, self.expected_fee)

    def test_saved_address_without_coordinates_is_blocked(self):
        from accounts.models import UserAddress
        bare = UserAddress.objects.create(
            user=self.buyer, title='کار', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵',
        )
        resp = self.checkout(saved_address=bare.pk)
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(resp, 'موقعیت تحویل را روی نقشه مشخص کنید')

    def test_store_without_distance_rules_needs_no_location(self):
        Store.objects.filter(pk=self.store.pk).update(delivery_fee_per_km=Decimal(0), delivery_radius_km=None)
        resp = self.checkout(**self.MANUAL)
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Order.objects.get().vendor_orders.get().delivery_fee, 10000)

    def test_point_outside_iran_rejected(self):
        resp = self.checkout(**self.MANUAL, latitude='48.85', longitude='2.35')
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(resp, 'خارج از محدوده‌ی ایران')

    def test_half_point_rejected(self):
        resp = self.checkout(**self.MANUAL, latitude='35.7', longitude='')
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(resp, 'موقعیت ناقص است')


class CheckoutRecalcTests(CheckoutDeliveryBase):
    def test_recalc_creates_no_order_and_shows_no_errors(self):
        resp = self.checkout(recalc='1', saved_address=self.home.pk)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(resp.context['payable_total'], 1000 + self.expected_fee)
        self.assertFalse(resp.context['form'].errors)

    def test_recalc_keeps_typed_manual_values(self):
        resp = self.checkout(recalc='1', saved_address='', first_name='علی', address='تهران، ولیعصر',
                             latitude='35.728800', longitude='51.340000')
        self.assertContains(resp, 'value="علی"')
        self.assertEqual(resp.context['point_label'], 'نقطه‌ی انتخابی روی نقشه')
        self.assertEqual(resp.context['groups'][0]['calc']['fee'], self.expected_fee)

    def test_recalc_with_other_address_changes_fee(self):
        from accounts.models import UserAddress
        far = UserAddress.objects.create(
            user=self.buyer, title='دور', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵',
            latitude='35.740000', longitude='51.340000',     # ≈ ۴٫۴ کیلومتر
        )
        near = self.checkout(recalc='1', saved_address=self.home.pk).context['groups'][0]['calc']['fee']
        farther = self.checkout(recalc='1', saved_address=far.pk).context['groups'][0]['calc']['fee']
        self.assertGreater(farther, near)

    def test_active_location_button_shown_for_map_choice(self):
        self.client.post(reverse('stores:set_location'), {'lat': '35.7288', 'lng': '51.34', 'source': 'map'})
        resp = self.client.get(reverse('orders:order_create'))
        self.assertContains(resp, 'id="use-active-location"')


class StoreDeliveryFormTests(BaseCase):
    BASE = {'name': 'بهار مارکت', 'slug': 'bahar-market', 'neighborhood': 'گلشهر',
            'address': 'تهران، گلشهر، خیابان اول، پلاک ۳', 'phone_number': '02112345678',
            'min_order_amount': '0',
            'courier_responsibility': Store.COURIER_RESPONSIBILITY_PINMARKET}
    LOC = dict(latitude='35.7', longitude='51.3')

    def setUp(self):
        super().setUp()
        self.category = StoreCategory.objects.create(
            name='صنف فرم ارسال',
            slug='delivery-form-category',
        )
        self.required_data = {
            'categories': [str(self.category.pk)],
            'primary_category': str(self.category.pk),
        }
        for day in range(7):
            self.required_data[f'weekly_{day}_status'] = 'CLOSED'

    def form(self, **extra):
        from stores.forms import StoreRegisterForm
        return StoreRegisterForm({
            **self.BASE,
            **self.LOC,
            **self.required_data,
            **extra,
        })

    def test_delivery_mode_is_required_and_defaults_to_paid_for_new_stores(self):
        f = self.form()
        self.assertFalse(f.is_valid())
        self.assertIn('delivery_mode', f.errors)
        from stores.forms import StoreRegisterForm
        self.assertEqual(StoreRegisterForm().fields['delivery_mode'].initial, 'paid')   # رایگان خودکار انتخاب نمی‌شود

    def test_registration_requires_a_category_and_primary_category(self):
        f = self.form(categories=[], primary_category='')
        self.assertFalse(f.is_valid())
        self.assertIn('categories', f.errors)

        f = self.form(primary_category='')
        self.assertFalse(f.is_valid())
        self.assertIn('primary_category', f.errors)

    def test_registration_requires_all_seven_day_statuses(self):
        data = {
            **self.BASE,
            **self.LOC,
            **self.required_data,
            'delivery_mode': 'free',
        }
        data.pop('weekly_6_status')
        from stores.forms import StoreRegisterForm
        f = StoreRegisterForm(data)
        self.assertFalse(f.is_valid())
        self.assertIn('weekly_6_status', f.errors)

    def test_free_mode_clears_fees(self):
        f = self.form(delivery_mode='free', delivery_base_fee='9000', delivery_fee_per_km='1000',
                      free_delivery_threshold='500000')
        self.assertTrue(f.is_valid(), f.errors)
        cd = f.cleaned_data
        self.assertEqual((cd['delivery_base_fee'], cd['delivery_fee_per_km'], cd['free_delivery_threshold']), (0, 0, None))

    def test_paid_mode_requires_a_fee(self):
        f = self.form(delivery_mode='paid')
        self.assertFalse(f.is_valid())
        self.assertIn('delivery_base_fee', f.errors)
        f = self.form(delivery_mode='paid', free_delivery_threshold='500000')       # فقط سقف رایگان کافی نیست
        self.assertIn('delivery_base_fee', f.errors)
        self.assertTrue(self.form(delivery_mode='paid', delivery_base_fee='8000').is_valid())
        self.assertTrue(self.form(delivery_mode='paid', delivery_fee_per_km='2000', **self.LOC).is_valid())

    def test_threshold_empty_means_no_free_delivery(self):
        f = self.form(delivery_mode='paid', delivery_base_fee='8000')
        self.assertTrue(f.is_valid(), f.errors)
        self.assertIsNone(f.cleaned_data['free_delivery_threshold'])

    def test_store_location_is_required_even_when_radius_is_set(self):
        f = self.form(delivery_mode='free', delivery_radius_km='3', latitude='', longitude='')
        self.assertFalse(f.is_valid())
        self.assertIn('latitude', f.errors)
        self.assertTrue(self.form(delivery_mode='free', delivery_radius_km='3').is_valid())

    def test_store_location_is_required_even_when_per_km_fee_is_set(self):
        f = self.form(delivery_mode='paid', delivery_fee_per_km='2000', latitude='', longitude='')
        self.assertFalse(f.is_valid())
        self.assertIn('latitude', f.errors)
        self.assertTrue(self.form(delivery_mode='paid', delivery_fee_per_km='2000').is_valid())

    def test_ranges(self):
        self.assertIn('delivery_radius_km', self.form(delivery_mode='free', delivery_radius_km='0.2', **self.LOC).errors)
        self.assertIn('delivery_radius_km', self.form(delivery_mode='free', delivery_radius_km='500', **self.LOC).errors)
        self.assertIn('delivery_base_fee', self.form(delivery_mode='paid', delivery_base_fee='-1').errors)
        self.assertIn('delivery_base_fee', self.form(delivery_mode='paid', delivery_base_fee='99999999').errors)

    def test_zero_threshold_means_none(self):
        f = self.form(delivery_mode='paid', delivery_base_fee='8000', free_delivery_threshold='0')
        self.assertTrue(f.is_valid(), f.errors)
        self.assertIsNone(f.cleaned_data['free_delivery_threshold'])

    def test_register_page_shows_radios_without_preselected_free(self):
        self.client.force_login(User.objects.create_user('09127770001', password='pass12345!'))
        html = self.client.get(reverse('stores:store_register')).content.decode()
        self.assertIn('ارسال رایگان برای همه‌ی سفارش‌ها', html)
        self.assertIn('ارسال با هزینه (پیک)', html)
        self.assertRegex(html, r'value="paid"[^>]*checked|checked[^>]*value="paid"')
        self.assertNotRegex(html, r'value="free"[^>]*checked|checked[^>]*value="free"')

    def test_edit_page_has_delivery_section_and_saves(self):
        self.client.force_login(self.owner)
        resp = self.client.get(reverse('stores:store_edit'))
        self.assertContains(resp, 'تنظیمات ارسال (پیک)')
        payload = {
            'name': 'تست', 'neighborhood': 'محله', 'address': 'تهران، خیابان اول، پلاک ۳',
            'phone_number': '02112345678', 'is_open': 'on',
            'min_order_amount': '0', 'latitude': '35.700000', 'longitude': '51.340000',
            'delivery_mode': 'paid', 'delivery_radius_km': '4', 'delivery_base_fee': '8000',
            'delivery_fee_per_km': '1500', 'free_delivery_threshold': '300000',
        }
        payload.update({
            f'weekly_{day}_status': 'CLOSED'
            for day in range(7)
        })
        resp = self.client.post(reverse('stores:store_edit'), payload)
        self.assertEqual(resp.status_code, 302, getattr(resp, 'context', None) and resp.context['form'].errors)

        from stores.models import StoreEditRequest
        edit_request = StoreEditRequest.objects.get(
            store=self.store,
            status=StoreEditRequest.Status.PENDING,
        )
        self.assertEqual(edit_request.changes['delivery_mode'], 'paid')
        self.assertEqual(Decimal(edit_request.changes['delivery_radius_km']), Decimal('4'))
        self.assertEqual(Decimal(edit_request.changes['delivery_base_fee']), Decimal('8000'))
        self.assertEqual(Decimal(edit_request.changes['delivery_fee_per_km']), Decimal('1500'))
        self.assertEqual(Decimal(edit_request.changes['free_delivery_threshold']), Decimal('300000'))

    def test_delivery_text(self):
        self.assertEqual(Store(delivery_mode='free').delivery_text, 'ارسال رایگان')
        self.assertEqual(Store(delivery_mode='free', delivery_base_fee=Decimal(9000)).delivery_text, 'ارسال رایگان')
        text = Store(delivery_mode='paid', delivery_base_fee=Decimal(8000), delivery_fee_per_km=Decimal(1500),
                     free_delivery_threshold=Decimal(300000), delivery_radius_km=Decimal('3.5')).delivery_text
        for part in ('۸٬۰۰۰', '۱٬۵۰۰', '۳۰۰٬۰۰۰', '۳٫۵'):
            self.assertIn(part, text, part)
        self.assertNotIn('ارسال رایگان', text.split('(')[0])           # با هزینه است، نه رایگان
        self.assertIn('رایگان برای خرید بالای', text)
        no_threshold = Store(delivery_mode='paid', delivery_base_fee=Decimal(8000)).delivery_text
        self.assertNotIn('رایگان', no_threshold)

    def test_paid_store_never_shows_free_on_store_pages(self):
        Store.objects.filter(pk=self.store.pk).update(delivery_mode='paid', delivery_base_fee=Decimal(8000))
        for url in (reverse('stores:store_detail', args=[self.store.slug]), reverse('stores:store_list')):
            html = self.client.get(url).content.decode()
            self.assertNotIn('ارسال رایگان', html, url)
            self.assertIn('ارسال ۸٬۰۰۰ تومان', html, url)             # نشان کوتاه به‌جای متن بلند


class BrowseRangeTests(LocationBase):
    def test_out_of_range_store_badged_and_ranked_after_deliverable(self):
        Store.objects.filter(pk=self.near.pk).update(delivery_radius_km=Decimal('0.1'))   # ۳۰۰ متر فاصله > ۱۰۰ متر شعاع
        self.choose_home()
        resp = self.client.get(reverse('stores:store_list'))
        names = self.names(resp)
        self.assertLess(names.index('دور'), names.index('نزدیک'))
        self.assertContains(resp, 'به موقعیت شما ارسال نمی‌کند')

    def test_api_exposes_range_and_delivery_text(self):
        Store.objects.filter(pk=self.near.pk).update(delivery_radius_km=Decimal('0.1'))
        self.choose_home()
        rows = {s['name']: s for s in self.client.get(reverse('stores:nearby_json')).json()['stores']}
        self.assertTrue(rows['نزدیک']['out_of_range'])
        self.assertFalse(rows['دور']['out_of_range'])
        self.assertIn('delivery_text', rows['نزدیک'])


class InvoiceDisplayTests(CheckoutDeliveryBase):
    def _paid_order(self):
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        finalize_payment(order)
        return order

    def test_customer_detail_and_track_show_delivery(self):
        order = self._paid_order()
        html = self.client.get(reverse('orders:order_detail', args=[order.id])).content.decode()
        self.assertIn('هزینه‌ی ارسال', html)
        self.assertIn(fm(order.get_total_cost()), html)
        track = self.client.get(reverse('orders:order_track'), {'order_id': order.id}).content.decode()
        self.assertIn(self.product.name, track)          # ایراد قدیمی: اقلام در صفحه‌ی پیگیری نمایش داده نمی‌شدند
        self.assertIn('هزینه‌ی ارسال', track)

    def test_vendor_sees_fee_distance_and_map_link(self):
        order = self._paid_order()
        vo = order.vendor_orders.get()
        self.client.force_login(self.owner)
        html = self.client.get(reverse('orders:vendor_order_detail', args=[vo.id])).content.decode()
        self.assertIn('openstreetmap.org', html)
        self.assertIn('فاصله‌ی تا مقصد', html)
        self.assertIn(fm(vo.get_total_cost()), html)


# ======================= مدیریت سفارش‌ها، تغییر وضعیت، آدرس دستی =======================
class VendorOrderTablesTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def _paid(self, user=None):
        order, vo = self.make_order(user=user)
        finalize_payment(order)
        vo.refresh_from_db()
        return order, vo

    def sections(self, **params):
        resp = self.client.get(reverse('orders:vendor_order_list', args=[self.store.slug]), params)
        return {sec['key']: sec['orders'] for sec in resp.context['sections']}, resp

    def test_orders_are_grouped_by_status_and_move_between_tables(self):
        _, vo = self._paid()
        sec, _ = self.sections()
        self.assertEqual(sec['pending'], [vo])                      # بعد از پرداخت: در حال بررسی
        vo.change_status('processing')
        sec, _ = self.sections()
        self.assertEqual((sec['pending'], sec['processing']), ([], [vo]))
        vo.refresh_from_db()
        authorization = self.authorize_vendor_order_shipment(vo)
        self.record_store_handover(vo, authorization)
        vo.change_status('shipped')
        sec, _ = self.sections()
        self.assertEqual((sec['processing'], sec['shipped']), ([], [vo]))
        vo.refresh_from_db(); vo.change_status('completed')
        sec, _ = self.sections()
        self.assertEqual(sec['completed'], [vo])
        self.assertEqual(sec['shipped'], [])

    def test_four_tables_rendered(self):
        _, resp = self.sections()
        html = resp.content.decode()
        for title in ('در حال بررسی', 'در حال آماده‌سازی', 'ارسال شده', 'تحویل داده شده', 'لغو شده'):
            self.assertIn(title, html)
        self.assertIn('name="q"', html)

    def test_search_by_order_number_and_tracking_code(self):
        o1, v1 = self._paid()
        o2, v2 = self._paid(user=self.other)
        sec, _ = self.sections(q=str(o2.id))
        self.assertEqual(sec['pending'], [v2])
        sec, _ = self.sections(q=v1.tracking_code)             # مثل «5/001»
        self.assertEqual(sec['pending'], [v1])
        sec, _ = self.sections(q='۱۲۳۴۵')                       # ارقام فارسی، سفارشی نیست
        self.assertEqual(sec['pending'], [])

    def test_search_rejects_non_numeric(self):
        self._paid()
        sec, resp = self.sections(q='abc')
        self.assertTrue(resp.context['invalid_query'])
        self.assertEqual(sec['pending'], [])

    def test_staff_can_view_vendor_order_list(self):
        staff = User.objects.create_user('09120000991', password='pass12345!')
        StoreMembership.objects.create(
            store=self.store, user=staff, role=StoreMembership.Role.STAFF,
        )
        self.client.force_login(staff)
        response = self.client.get(reverse('orders:vendor_order_list', args=[self.store.slug]))
        self.assertEqual(response.status_code, 200)

    def test_list_no_longer_changes_status(self):
        _, vo = self._paid()
        self.client.post(reverse('orders:vendor_order_list', args=[self.store.slug]),
                         {'order_id': vo.id, 'status': 'shipped'})
        vo.refresh_from_db()
        self.assertEqual(vo.status, 'pending')


class StatusActionTests(BaseCase):
    def setUp(self):
        super().setUp()
        order, self.vo = self.make_order(qty=2)
        finalize_payment(order)
        self.vo.refresh_from_db()
        self.client.force_login(self.owner)

    def act(self, status, **extra):
        return self.client.post(reverse('orders:vendor_order_status', args=[self.vo.id]), {'status': status, **extra})

    def cancel(self, **extra):
        return self.act('cancelled', **extra)

    def test_status_right_after_payment_is_pending(self):
        self.assertEqual(self.vo.status, 'pending')
        self.assertEqual(self.vo.get_status_display(), 'در حال بررسی')

    def test_staff_can_view_and_advance_but_cannot_cancel(self):
        staff = User.objects.create_user('09120000992', password='pass12345!')
        StoreMembership.objects.create(
            store=self.store, user=staff, role=StoreMembership.Role.STAFF,
        )
        self.client.force_login(staff)

        detail_url = reverse('orders:vendor_order_detail', args=[self.vo.id])
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'لغو مرسوله')

        response = self.act('processing')
        self.assertEqual(response.status_code, 302)
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'processing')

        response = self.cancel(reason_choice='out_of_stock')
        self.assertEqual(response.status_code, 403)
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'processing')

    def test_manager_can_cancel_order(self):
        manager = User.objects.create_user('09120000993', password='pass12345!')
        StoreMembership.objects.create(
            store=self.store, user=manager, role=StoreMembership.Role.MANAGER,
        )
        self.client.force_login(manager)

        list_response = self.client.get(
            reverse('orders:vendor_order_list', args=[self.store.slug])
        )
        detail_response = self.client.get(
            reverse('orders:vendor_order_detail', args=[self.vo.id])
        )
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(detail_response.status_code, 200)

        response = self.cancel(reason_choice='out_of_stock')
        self.assertEqual(response.status_code, 302)
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'cancelled')

    def test_full_forward_flow(self):
        self.act('processing')
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'processing')
        authorization = self.authorize_vendor_order_shipment(self.vo)
        self.record_store_handover(self.vo, authorization)
        self.act('shipped')
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'shipped')
        self.act('completed')
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'completed')
        self.assertEqual([(l.from_status, l.to_status) for l in self.vo.status_logs.all()],
                         [('pending', 'processing'), ('processing', 'shipped'), ('shipped', 'completed')])

    def test_shipped_requires_active_authorization_for_exact_vendor_order(self):
        self.act('processing')
        self.vo.refresh_from_db()
        self.assertNotIn(
            'shipped',
            [action['status'] for action in self.vo.available_actions()],
        )

        other_order, other_vo = self.make_order(user=self.other)
        finalize_payment(other_order)
        other_vo.refresh_from_db()
        self.assertTrue(other_vo.change_status('processing')[0])
        self.authorize_vendor_order_shipment(other_vo, key=f"other-shipment-{other_vo.pk}")

        ok, message = self.vo.change_status('shipped', by=self.owner)
        self.assertFalse(ok)
        self.assertIn('مجوز', message)
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'processing')

    def test_shipped_order_cannot_be_cancelled_or_restore_stock(self):
        self.act('processing')
        self.vo.refresh_from_db()
        authorization = self.authorize_vendor_order_shipment(self.vo)
        self.record_store_handover(self.vo, authorization)
        self.act('shipped')
        self.vo.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.vo.status, 'shipped')
        self.assertEqual(self.product.stock, 3)

        response = self.cancel(reason_choice='customer_request')
        self.assertEqual(response.status_code, 302)

        self.vo.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.vo.status, 'shipped')
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(
            list(self.vo.status_logs.values_list('from_status', 'to_status')),
            [('pending', 'processing'), ('processing', 'shipped')],
        )

    def test_no_going_back_anywhere(self):
        from itertools import product as cross
        order = ['pending', 'processing', 'shipped', 'completed']
        for i, current in enumerate(order):
            for target in order[:i]:
                self.assertNotIn(target, VendorOrder.ALLOWED_TRANSITIONS[current], (current, target))
        for target in order + ['cancelled']:
            self.assertNotIn(target, VendorOrder.ALLOWED_TRANSITIONS['cancelled'])
            self.assertNotIn(target, VendorOrder.ALLOWED_TRANSITIONS['completed'])
        # عملاً هم: بعد از ارسال، برگشت به آماده‌سازی ممکن نیست
        self.act('processing')
        self.vo.refresh_from_db()
        authorization = self.authorize_vendor_order_shipment(self.vo)
        self.record_store_handover(self.vo, authorization)
        self.act('shipped')
        self.act('processing')
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'shipped')
        self.act('completed'); self.act('shipped'); self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'completed')

    def test_cannot_skip_steps(self):
        self.act('shipped'); self.act('completed'); self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'pending')

    def test_detail_page_offers_only_forward_and_cancel(self):
        url = reverse('orders:vendor_order_detail', args=[self.vo.id])
        html = self.client.get(url).content.decode()
        self.assertIn('شروع آماده‌سازی', html)
        self.assertIn('لغو مرسوله', html)
        self.assertNotIn('بازگشت به «', html)
        self.act('processing')
        html = self.client.get(url).content.decode()
        self.assertNotIn('ارسال شد', html)
        self.vo.refresh_from_db()
        authorization = self.authorize_vendor_order_shipment(self.vo)
        self.record_store_handover(self.vo, authorization)
        html = self.client.get(url).content.decode()
        self.assertIn('ارسال شد', html)
        self.act('shipped')
        html = self.client.get(url).content.decode()
        self.assertIn('تحویل داده شد', html)
        self.assertNotIn('لغو مرسوله', html)
        self.assertNotIn('بازگشت به «', html)
        self.assertNotIn('↩', html)

    def test_cancel_requires_reason_and_restores_stock_once(self):
        resp = self.cancel(); self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'pending')                       # بدون علت لغو نمی‌شود
        self.cancel(reason_choice='other'); self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'pending')                       # «سایر» توضیح می‌خواهد
        self.cancel(reason_choice='bogus'); self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'pending')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.cancel(reason_choice='out_of_stock'); self.vo.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual((self.vo.status, self.product.stock), ('cancelled', 5))
        self.assertEqual(self.vo.cancel_reason, 'اتمام موجودی کالا')
        self.cancel(reason_choice='out_of_stock'); self.act('processing'); self.vo.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual((self.vo.status, self.product.stock), ('cancelled', 5))   # دوباره کم/زیاد نشد

    def test_cancel_reason_with_extra_text_and_other(self):
        self.cancel(reason_choice='customer_request', reason_text='مشتری تماس گرفت')
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.cancel_reason, 'درخواست مشتری — مشتری تماس گرفت')
        order, vo2 = self.make_order(user=self.other)
        finalize_payment(order)
        self.client.post(reverse('orders:vendor_order_status', args=[vo2.id]),
                         {'status': 'cancelled', 'reason_choice': 'other', 'reason_text': 'کالا آسیب دیده'})
        vo2.refresh_from_db()
        self.assertEqual(vo2.cancel_reason, 'کالا آسیب دیده')

    def test_cancel_reason_is_validated(self):
        self.cancel(reason_choice='other', reason_text='<script>alert(1)</script>'); self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'pending')
        self.cancel(reason_choice='other', reason_text='خ' * 500); self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'pending')

    def test_customer_sees_cancellation_and_reason(self):
        self.cancel(reason_choice='store_closed', reason_text='تعطیلی ناگهانی')
        order = self.vo.order
        self.client.force_login(order.user)
        for url in (reverse('orders:my_orders'), reverse('orders:order_detail', args=[order.id])):
            html = self.client.get(url).content.decode()
            self.assertIn('این مرسوله توسط فروشگاه لغو شد', html, url)
            self.assertIn('عدم امکان ارسال در این زمان', html, url)
            self.assertIn('تعطیلی ناگهانی', html, url)

    def test_other_orders_do_not_show_cancellation_message(self):
        order = self.vo.order
        self.client.force_login(order.user)
        self.assertNotIn('لغو شد', self.client.get(reverse('orders:my_orders')).content.decode())

    def test_status_history_is_recorded(self):
        self.act('processing')
        self.vo.refresh_from_db()
        authorization = self.authorize_vendor_order_shipment(self.vo)
        self.record_store_handover(self.vo, authorization)
        self.act('shipped')
        logs = list(self.vo.status_logs.all())
        self.assertEqual([(l.from_status, l.to_status) for l in logs],
                         [('pending', 'processing'), ('processing', 'shipped')])
        self.assertEqual(logs[0].changed_by, self.owner)

    def test_status_history_rejects_instance_and_bulk_orm_mutation(self):
        self.act('processing')
        log = self.vo.status_logs.get()
        original_to_status = log.to_status

        log.to_status = 'cancelled'
        with self.assertRaises(ValidationError):
            log.save()
        log.refresh_from_db()
        self.assertEqual(log.to_status, original_to_status)

        with self.assertRaises(ValidationError):
            log.delete()
        with self.assertRaises(ValidationError):
            VendorOrderStatusLog.objects.filter(pk=log.pk).update(to_status='cancelled')
        with self.assertRaises(ValidationError):
            VendorOrderStatusLog.objects.filter(pk=log.pk).delete()

        log.to_status = 'cancelled'
        with self.assertRaises(ValidationError):
            VendorOrderStatusLog.objects.bulk_update([log], ['to_status'])

        additional_log = VendorOrderStatusLog(
            vendor_order=self.vo,
            from_status='processing',
            to_status='shipped',
        )
        with self.assertRaises(ValidationError):
            VendorOrderStatusLog.objects.bulk_create([additional_log])

        self.assertEqual(VendorOrderStatusLog.objects.filter(vendor_order=self.vo).count(), 1)
        log.refresh_from_db()
        self.assertEqual(log.to_status, 'processing')

    def test_only_owner_can_change_status(self):
        self.client.force_login(self.other)
        resp = self.act('processing'); self.vo.refresh_from_db()
        self.assertEqual((resp.status_code, self.vo.status), (404, 'pending'))

    def test_invalid_owner_membership_cannot_access_vendor_orders(self):
        # عضویت OWNER باقی می‌ماند، اما فروشگاه به Vendor کاربر دیگری منتقل می‌شود.
        new_vendor = Vendor.objects.create(user=self.other, name='فروشنده دیگر')
        self.store.vendor = new_vendor
        self.store.save(update_fields=['vendor'])
        self.client.force_login(self.owner)

        urls = (
            reverse('orders:vendor_order_list', args=[self.store.slug]),
            reverse('orders:vendor_order_detail', args=[self.vo.id]),
            reverse('orders:order_detail', args=[self.vo.order_id]),
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

        response = self.client.post(
            reverse('orders:vendor_order_status', args=[self.vo.id]),
            {'status': 'processing'},
        )
        self.vo.refresh_from_db()
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.vo.status, 'pending')

    def test_inactive_membership_cannot_access_vendor_orders(self):
        StoreMembership.objects.filter(
            store=self.store,
            user=self.owner,
        ).update(is_active=False)

        urls = (
            reverse('orders:vendor_order_list', args=[self.store.slug]),
            reverse('orders:vendor_order_detail', args=[self.vo.id]),
            reverse('orders:order_detail', args=[self.vo.order_id]),
        )

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

        response = self.cancel(reason_choice='out_of_stock')
        self.vo.refresh_from_db()
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.vo.status, 'pending')

    def test_member_of_one_store_cannot_access_another_stores_orders(self):
        other_vendor = Vendor.objects.create(
            user=self.other,
            name='فروشنده فروشگاه دوم',
        )
        other_store = Store.objects.create(
            vendor=other_vendor,
            name='فروشگاه دوم',
            slug='second-test-store',
            neighborhood='م',
            address='آدرس دوم',
            phone_number='021',
            is_active=True,
        )
        StoreMembership.objects.create(
            store=other_store,
            user=self.other,
            role=StoreMembership.Role.OWNER,
        )
        other_product = Product.objects.create(
            store=other_store,
            name='محصول فروشگاه دوم',
            price=2000,
            stock=5,
            is_active=True,
        )
        other_order = Order.objects.create(
            user=self.buyer,
            first_name='a',
            last_name='b',
            phone_number='09121234567',
            address='x',
        )
        other_vo = VendorOrder.objects.create(
            order=other_order,
            store=other_store,
            status='pending',
        )
        OrderItem.objects.create(
            vendor_order=other_vo,
            product=other_product,
            price=2000,
            quantity=1,
        )
        finalize_payment(other_order)

        urls = (
            reverse('orders:vendor_order_list', args=[other_store.slug]),
            reverse('orders:vendor_order_detail', args=[other_vo.id]),
            reverse('orders:order_detail', args=[other_order.id]),
        )

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

        response = self.client.post(
            reverse('orders:vendor_order_status', args=[other_vo.id]),
            {'status': 'processing'},
        )
        other_vo.refresh_from_db()
        self.assertEqual(response.status_code, 404)
        self.assertEqual(other_vo.status, 'pending')

    def test_get_not_allowed_and_bad_status(self):
        self.assertEqual(self.client.get(reverse('orders:vendor_order_status', args=[self.vo.id])).status_code, 405)
        self.act('hacked'); self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, 'pending')

    def test_unpaid_order_shows_awaiting_payment_not_review(self):
        order, vo = self.make_order(user=self.other)            # پرداخت‌نشده
        self.client.force_login(self.other)
        html = self.client.get(reverse('orders:my_orders')).content.decode()
        self.assertIn('در انتظار پرداخت', html)
        self.assertNotIn('در حال بررسی', html)


class MyOrdersDisplayTests(CheckoutDeliveryBase):
    def test_total_and_saved_address_title_shown(self):
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        self.assertEqual(order.address_title, 'منزل')
        html = self.client.get(reverse('orders:my_orders')).content.decode()
        self.assertIn(f'مبلغ کل: {fm(order.get_total_cost())} تومان', html)
        self.assertIn('تحویل به: <strong>منزل</strong>', html)

    def test_manual_address_text_shown_when_not_saved(self):
        self.checkout(saved_address='', first_name='علی', last_name='رضایی', phone_number='09121234567',
                      address='تهران، خیابان ولیعصر، پلاک ۱۲', latitude='35.728800', longitude='51.340000')
        self.assertEqual(Order.objects.get().address_title, '')
        html = self.client.get(reverse('orders:my_orders')).content.decode()
        self.assertIn('خیابان ولیعصر', html)


class SaveManualAddressTests(CheckoutDeliveryBase):
    MANUAL = {'saved_address': '', 'first_name': 'علی', 'last_name': 'رضایی', 'phone_number': '09121234567',
              'address': 'تهران، خیابان ولیعصر، پلاک ۱۲', 'latitude': '35.728800', 'longitude': '51.340000'}

    def test_checkbox_saves_address_and_titles_order(self):
        from accounts.models import UserAddress
        resp = self.checkout(**self.MANUAL, save_address='on', address_title='محل کار',
                             address_province='تهران', address_city='تهران')
        self.assertEqual(resp.status_code, 302)
        saved = UserAddress.objects.get(title='محل کار')
        self.assertEqual((saved.full_name, saved.province, float(saved.latitude)), ('علی رضایی', 'تهران', 35.7288))
        self.assertEqual(Order.objects.get().address_title, 'محل کار')
        self.assertFalse(saved.is_default)       # خانه از قبل پیش‌فرض بود

    def test_first_saved_address_becomes_default(self):
        from accounts.models import UserAddress
        UserAddress.objects.all().delete()
        self.checkout(**self.MANUAL, save_address='on', address_title='منزل',
                      address_province='تهران', address_city='تهران')
        self.assertTrue(UserAddress.objects.get().is_default)

    def test_without_checkbox_nothing_saved(self):
        from accounts.models import UserAddress
        before = UserAddress.objects.count()
        self.checkout(**self.MANUAL)
        self.assertEqual(UserAddress.objects.count(), before)

    def test_save_requires_title_province_city(self):
        from accounts.models import UserAddress
        before = UserAddress.objects.count()
        resp = self.checkout(**self.MANUAL, save_address='on')
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(UserAddress.objects.count(), before)
        self.assertContains(resp, 'برای ذخیره‌ی آدرس')

    def test_save_fields_follow_persian_rules(self):
        resp = self.checkout(**self.MANUAL, save_address='on', address_title='Home',
                             address_province='Tehran', address_city='تهران')
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(resp, 'فقط حروف فارسی')

    def test_checkout_page_has_save_checkbox(self):
        html = self.client.get(reverse('orders:order_create')).content.decode()
        self.assertIn('افزودن این آدرس به آدرس‌های من', html)
        self.assertIn('save-address-fields', html)


# ======================= ادمین، شیفت دوم، دسته‌بندی/واحد، پنل =======================
import datetime as _dt

from stores.models import Category


class AdminOrdersTests(CheckoutDeliveryBase):
    def setUp(self):
        super().setUp()
        self.checkout(saved_address=self.home.pk)
        self.order = Order.objects.get()
        finalize_payment(self.order)
        self.vo = self.order.vendor_orders.get()
        self.admin_user = User.objects.create_superuser('09120000006', password='pass12345!')
        self.client.force_login(self.admin_user)

    def changelist(self, **params):
        return self.client.get(reverse('admin:orders_order_changelist'), params)

    def test_changelist_shows_core_columns(self):
        resp = self.changelist()
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        for expected in (self.store.name, 'منزل', self.vo.get_status_display(), '09120000001', 'سارا'):
            self.assertIn(expected, html)
        self.assertIn(str(self.order.get_total_cost()), html)

    def test_search_variants(self):
        for term, expected in (
            (str(self.order.id), 1), (self.vo.tracking_code, 1), ('09120000001', 1), ('سارا', 1),
            (self.store.name, 1), (self.product.name, 1), ('xyz-no-match', 0), ('99999', 0),
        ):
            resp = self.changelist(q=term)
            self.assertEqual(resp.status_code, 200, term)
            self.assertEqual(resp.context['cl'].result_count, expected, term)

    def test_filters(self):
        self.assertEqual(self.changelist(paid__exact='1').context['cl'].result_count, 1)
        self.assertEqual(self.changelist(paid__exact='0').context['cl'].result_count, 0)
        self.assertEqual(self.changelist(vendor_orders__status__exact='pending').context['cl'].result_count, 1)
        self.assertEqual(self.changelist(vendor_orders__status__exact='cancelled').context['cl'].result_count, 0)

    def test_detail_has_everything(self):
        resp = self.client.get(reverse('admin:orders_order_change', args=[self.order.id]))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        for expected in (
            self.vo.tracking_code, self.product.name, self.store.name, '09120000001',   # سفارش‌دهنده
            'سارا', 'احمدی', '09120001111',                                             # گیرنده (نام و نام خانوادگی جدا)
            'خیابان آزادی', 'منزل', 'هزینه‌ی ارسال', str(self.order.get_total_cost()),
            self.vo.get_status_display(), 'openstreetmap.org',
        ):
            self.assertIn(expected, html, expected)

    def test_orders_are_read_only(self):
        url = reverse('admin:orders_order_change', args=[self.order.id])
        resp = self.client.post(url, {'first_name': 'هکر'})
        self.assertEqual(resp.status_code, 403)
        self.order.refresh_from_db()
        self.assertNotEqual(self.order.first_name, 'هکر')
        self.assertEqual(self.client.get(reverse('admin:orders_order_add')).status_code, 403)

    def test_only_superuser_can_delete(self):
        staff = User.objects.create_user('09120000008', password='pass12345!', is_staff=True)
        from django.contrib.auth.models import Permission
        staff.user_permissions.add(*Permission.objects.filter(codename__in=['view_order', 'delete_order']))
        self.client.force_login(staff)
        resp = self.client.post(reverse('admin:orders_order_delete', args=[self.order.id]), {'post': 'yes'})
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(Order.objects.filter(pk=self.order.pk).exists())

    def test_vendor_order_admin_pages(self):
        self.assertEqual(self.client.get(reverse('admin:orders_vendororder_changelist'), {'q': '1'}).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin:orders_vendororder_changelist'), {'status__exact': 'processing'}).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin:orders_vendororder_change', args=[self.vo.id])).status_code, 200)

    def test_staff_without_name_and_manual_address(self):
        self.order.address_title = ''
        self.order.save()
        resp = self.changelist()
        self.assertContains(resp, 'خیابان')                 # آدرس دستی/متن آدرس جای عنوان نمایش داده می‌شود


class CategoryUnitTests(BaseCase):
    def test_default_and_choices(self):
        cat = Category.objects.create(name='میوه', slug='fruit')
        self.assertEqual(cat.unit, 'عدد')
        cat.unit = 'کیلوگرم'; cat.save()
        p = Product.objects.create(store=self.store, name='سیب', price=5000, stock=3, category=cat)
        self.assertEqual(p.unit, 'کیلوگرم')
        self.assertEqual(Product.objects.create(store=self.store, name='بدون', price=1, stock=1).unit, 'عدد')

    def test_admin_add_category_with_unit(self):
        su = User.objects.create_superuser('09120000007', password='pass12345!')
        self.client.force_login(su)
        resp = self.client.get(reverse('admin:stores_category_add'))
        self.assertContains(resp, 'name="unit"')
        self.assertContains(resp, 'کیلوگرم')
        resp = self.client.post(reverse('admin:stores_category_add'), {'name': 'نوشیدنی', 'slug': 'drinks', 'unit': 'لیتر'})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Category.objects.get(slug='drinks').unit, 'لیتر')

    def test_unit_shown_on_product_and_store_pages(self):
        cat = Category.objects.create(name='میوه', slug='fruit', unit='کیلوگرم')
        p = Product.objects.create(store=self.store, name='سیب', price=5000, stock=3, category=cat, is_active=True)
        self.assertContains(self.client.get(reverse('stores:product_detail', args=[p.id])), '/ کیلوگرم')
        self.assertContains(self.client.get(reverse('stores:store_detail', args=[self.store.slug])), '/ کیلوگرم')


class TwoShiftTests(BaseCase):
    def at(self, h, m=0):
        from django.utils import timezone
        return _dt.datetime(2026, 10, 31, h, m, tzinfo=timezone.get_current_timezone())

    def two_shift_store(self):
        Store.objects.filter(pk=self.store.pk).update(
            opening_time=_dt.time(8), closing_time=_dt.time(13),
            opening_time2=_dt.time(16), closing_time2=_dt.time(22),
        )
        self.store.refresh_from_db()
        return self.store

    def test_open_in_both_shifts_closed_in_gap(self):
        s = self.two_shift_store()
        for hour, expected in ((7, False), (9, True), (12, True), (13, False), (14, False), (15, False),
                               (16, True), (21, True), (22, False), (23, False)):
            self.assertEqual(s.is_within_hours(self.at(hour)), expected, hour)

    def test_hours_text_and_next_opening(self):
        s = self.two_shift_store()
        self.assertEqual(s.hours_text, '۰۸:۰۰ تا ۱۳:۰۰ و ۱۶:۰۰ تا ۲۲:۰۰')
        self.assertEqual(s.next_opening_time(self.at(14)), _dt.time(16))     # وسط وقفه ← شیفت دوم
        self.assertEqual(s.next_opening_time(self.at(6)), _dt.time(8))
        self.assertEqual(s.next_opening_time(self.at(23)), _dt.time(8))      # فردا صبح

    def test_overnight_second_shift(self):
        Store.objects.filter(pk=self.store.pk).update(
            opening_time=_dt.time(8), closing_time=_dt.time(12),
            opening_time2=_dt.time(20), closing_time2=_dt.time(2),
        )
        self.store.refresh_from_db()
        self.assertTrue(self.store.is_within_hours(self.at(23)))
        self.assertTrue(self.store.is_within_hours(self.at(1)))
        self.assertFalse(self.store.is_within_hours(self.at(15)))

    def test_single_shift_still_works(self):
        Store.objects.filter(pk=self.store.pk).update(opening_time=_dt.time(8), closing_time=_dt.time(22))
        self.store.refresh_from_db()
        self.assertTrue(self.store.is_within_hours(self.at(12)))
        self.assertEqual(self.store.hours_text, '۰۸:۰۰ تا ۲۲:۰۰')

    def weekly_form(self, overrides=None):
        from stores.forms import StoreRegisterForm
        from stores.models import StoreWeeklyHours

        category = StoreCategory.objects.create(
            name='صنف آزمایشی',
            slug=f'test-weekly-category-{StoreCategory.objects.count()}',
        )

        data = {
            'name': 'بهار مارکت',
            'slug': 'bahar-market',
            'neighborhood': 'گلشهر',
            'address': 'تهران، گلشهر، خیابان اول، پلاک ۳',
            'phone_number': '02112345678',
            'min_order_amount': '0',
            'latitude': '35.700000',
            'longitude': '51.340000',
            'delivery_mode': Store.DELIVERY_FREE,
            'courier_responsibility': Store.COURIER_RESPONSIBILITY_PINMARKET,
            'categories': [str(category.pk)],
            'primary_category': str(category.pk),
        }

        for day in range(7):
            prefix = f'weekly_{day}_'
            data.update({
                prefix + 'status': StoreWeeklyHours.Status.REGULAR,
                prefix + 'shift_count': '1',
                prefix + 'opening_time': '08:00',
                prefix + 'closing_time': '22:00',
                prefix + 'opening_time2': '',
                prefix + 'closing_time2': '',
            })

        if overrides:
            data.update(overrides)

        return StoreRegisterForm(data)

    def test_form_accepts_two_shifts(self):
        f = self.weekly_form({
            'weekly_0_shift_count': '2',
            'weekly_0_opening_time': '08:00',
            'weekly_0_closing_time': '13:00',
            'weekly_0_opening_time2': '16:00',
            'weekly_0_closing_time2': '22:00',
        })
        self.assertTrue(f.is_valid(), f.errors)

        monday = f.cleaned_data['weekly_hours_data'][0]
        self.assertEqual(monday['opening_time'], _dt.time(8))
        self.assertEqual(monday['closing_time'], _dt.time(13))
        self.assertEqual(monday['opening_time2'], _dt.time(16))
        self.assertEqual(monday['closing_time2'], _dt.time(22))

    def test_form_second_shift_requires_times(self):
        f = self.weekly_form({
            'weekly_0_shift_count': '2',
            'weekly_0_opening_time2': '16:00',
            'weekly_0_closing_time2': '',
        })
        self.assertFalse(f.is_valid())
        self.assertTrue(
            'weekly_0_opening_time2' in f.errors
            or 'weekly_0_closing_time2' in f.errors
            or '__all__' in f.errors,
            f.errors,
        )

    def test_form_rejects_overlap_touching_and_equal(self):
        cases = (
            ('12:00', '18:00'),  # هم‌پوشانی
            ('13:00', '18:00'),  # تماس دو شیفت
            ('07:00', '09:00'),  # هم‌پوشانی از ابتدای روز
            ('16:00', '16:00'),  # شروع و پایان یکسان
        )

        for opening, closing in cases:
            with self.subTest(opening=opening, closing=closing):
                f = self.weekly_form({
                    'weekly_0_shift_count': '2',
                    'weekly_0_opening_time': '08:00',
                    'weekly_0_closing_time': '13:00',
                    'weekly_0_opening_time2': opening,
                    'weekly_0_closing_time2': closing,
                })
                self.assertFalse(f.is_valid(), f.errors)

    def test_form_overnight_overlap_detected(self):
        f = self.weekly_form({
            'weekly_0_shift_count': '2',
            'weekly_0_opening_time': '18:00',
            'weekly_0_closing_time': '02:00',
            'weekly_0_opening_time2': '01:00',
            'weekly_0_closing_time2': '05:00',
        })
        self.assertFalse(f.is_valid(), f.errors)

    def test_closed_and_24_hour_days_need_no_hours(self):
        from stores.models import StoreWeeklyHours

        f = self.weekly_form({
            'weekly_0_status': StoreWeeklyHours.Status.CLOSED,
            'weekly_0_opening_time': '',
            'weekly_0_closing_time': '',
            'weekly_0_opening_time2': '',
            'weekly_0_closing_time2': '',
            'weekly_1_status': StoreWeeklyHours.Status.OPEN_24H,
            'weekly_1_opening_time': '',
            'weekly_1_closing_time': '',
            'weekly_1_opening_time2': '',
            'weekly_1_closing_time2': '',
        })
        self.assertTrue(f.is_valid(), f.errors)

        monday, tuesday = f.cleaned_data['weekly_hours_data'][:2]
        for row in (monday, tuesday):
            self.assertIsNone(row['opening_time'])
            self.assertIsNone(row['closing_time'])
            self.assertIsNone(row['opening_time2'])
            self.assertIsNone(row['closing_time2'])


    def test_closed_and_24_hour_days_ignore_submitted_time_values(self):
        from stores.models import StoreWeeklyHours

        f = self.weekly_form({
            'weekly_0_status': StoreWeeklyHours.Status.CLOSED,
            'weekly_0_opening_time': '08:00',
            'weekly_0_closing_time': '22:00',
            'weekly_1_status': StoreWeeklyHours.Status.OPEN_24H,
            'weekly_1_opening_time': '09:00',
            'weekly_1_closing_time': '17:00',
        })
        self.assertTrue(f.is_valid(), f.errors)
        monday, tuesday = f.cleaned_data['weekly_hours_data'][:2]
        for row in (monday, tuesday):
            self.assertIsNone(row['opening_time'])
            self.assertIsNone(row['closing_time'])
            self.assertIsNone(row['opening_time2'])
            self.assertIsNone(row['closing_time2'])

    def test_one_shift_discards_second_shift_values(self):
        f = self.weekly_form({
            'weekly_0_shift_count': '1',
            'weekly_0_opening_time2': '16:00',
            'weekly_0_closing_time2': '22:00',
        })
        self.assertTrue(f.is_valid(), f.errors)

        monday = f.cleaned_data['weekly_hours_data'][0]
        self.assertIsNone(monday['opening_time2'])
        self.assertIsNone(monday['closing_time2'])

    def test_register_page_renders_all_weekly_fields(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('stores:store_register'))
        self.assertEqual(response.status_code, 200)

        html = response.content.decode()
        for day in range(7):
            self.assertIn(f'name="weekly_{day}_status"', html)
            self.assertIn(f'name="weekly_{day}_opening_time"', html)
            self.assertIn(f'name="weekly_{day}_closing_time"', html)

    def test_edit_page_prefills_weekly_hours(self):
        from stores.models import StoreWeeklyHours
        from stores.forms import StoreEditForm

        for day in range(7):
            if day == 0:
                StoreWeeklyHours.objects.create(
                    store=self.store,
                    day_of_week=day,
                    status=StoreWeeklyHours.Status.REGULAR,
                    opening_time=_dt.time(9),
                    closing_time=_dt.time(14),
                )
            elif day == 1:
                StoreWeeklyHours.objects.create(
                    store=self.store,
                    day_of_week=day,
                    status=StoreWeeklyHours.Status.OPEN_24H,
                )
            else:
                StoreWeeklyHours.objects.create(
                    store=self.store,
                    day_of_week=day,
                    status=StoreWeeklyHours.Status.CLOSED,
                )

        form = StoreEditForm(instance=self.store)

        self.assertEqual(
            form.initial['weekly_0_status'],
            StoreWeeklyHours.Status.REGULAR,
        )
        self.assertEqual(form.initial['weekly_0_opening_time'], _dt.time(9))
        self.assertEqual(form.initial['weekly_0_closing_time'], _dt.time(14))
        self.assertEqual(
            form.initial['weekly_1_status'],
            StoreWeeklyHours.Status.OPEN_24H,
        )
        for day in range(7):
            self.assertIn(f'weekly_{day}_status', form.fields)

    def test_closed_in_gap_offers_next_shift(self):
        s = self.two_shift_store()
        from unittest import mock
        with mock.patch('django.utils.timezone.localtime', return_value=self.at(14)):
            self.assertEqual(s.opening_text, '۱۶:۰۰')
            self.assertFalse(s.is_within_hours())


class DashboardProductsTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.fruit = Category.objects.create(name='میوه', slug='fruit', unit='کیلوگرم')
        self.dairy = Category.objects.create(name='لبنیات', slug='dairy')
        Product.objects.create(store=self.store, name='سیب', price=5, stock=0, category=self.fruit)
        Product.objects.create(store=self.store, name='شیر کم‌چرب', price=5, stock=4, category=self.dairy)
        Product.objects.create(store=self.store, name='موز', price=5, stock=4, category=self.fruit)
        self.client.force_login(self.owner)

    def groups(self, **params):
        resp = self.client.get(reverse('stores:vendor_dashboard'), params)
        return [(g['category'].name if g['category'] else None, [p.name for p in g['products']])
                for g in resp.context['product_groups']], resp

    def test_grouped_by_category_with_uncategorized_last(self):
        groups, _ = self.groups()
        self.assertEqual([g[0] for g in groups], ['لبنیات', 'میوه', None])        # الفبایی؛ بدون‌دسته آخر
        self.assertEqual(dict(groups)['میوه'], ['سیب', 'موز'])
        self.assertEqual(dict(groups)[None], ['شیر'])

    def test_out_of_stock_badge_only_for_zero_stock(self):
        _, resp = self.groups()
        html = resp.content.decode()
        self.assertEqual(html.count('bi-exclamation-triangle-fill"></i> اتمام موجودی'), 1)
        self.assertIn('واحد: کیلوگرم', html)

    def test_search_filters_products(self):
        groups, resp = self.groups(pq='موز')
        self.assertEqual(groups, [('میوه', ['موز'])])
        self.assertContains(resp, 'name="pq"')
        groups, resp = self.groups(pq='ناموجود')
        self.assertEqual(groups, [])
        self.assertContains(resp, 'پیدا نشد')

    def test_search_does_not_leak_other_stores(self):
        other_vendor = Vendor.objects.create(user=self.other, name=self.other.mobile)
        other = Store.objects.create(
            vendor=other_vendor, name='دیگر', slug='other', neighborhood='م',
            address='آدرس', phone_number='021', is_active=True,
        )
        StoreMembership.objects.create(
            store=other, user=self.other, role=StoreMembership.Role.OWNER,
        )
        Product.objects.create(store=other, name='موز دیگران', price=5, stock=1)
        groups, _ = self.groups(pq='موز')
        self.assertEqual(groups, [('میوه', ['موز'])])

    def test_orders_counter_is_red_circle_outside_button(self):
        html = self.client.get(reverse('stores:vendor_dashboard')).content.decode()
        self.assertNotIn('rounded-circle bg-danger', html)                        # بدون سفارش: دایره نیست
        order, vo = self.make_order()
        finalize_payment(order)
        html = self.client.get(reverse('stores:vendor_dashboard')).content.decode()
        self.assertIn('rounded-circle bg-danger', html)
        button_end = html.index('مدیریت سفارش‌ها', html.index('btn-custom-purple')) 
        self.assertLess(button_end, html.index('rounded-circle bg-danger'))       # بعد از دکمه، نه داخل آن
        self.assertNotIn('badge bg-light text-dark ms-1 font-monospace', html)


class StorePagesTests(BaseCase):
    def test_empty_store_message(self):
        Product.objects.all().delete()
        resp = self.client.get(reverse('stores:store_detail', args=[self.store.slug]))
        self.assertContains(resp, 'هنوز محصولی ثبت نشده است.')

    def test_stock_number_hidden_from_customers(self):
        Product.objects.filter(pk=self.product.pk).update(stock=37)
        html = self.client.get(reverse('stores:product_detail', args=[self.product.id])).content.decode()
        # Product id may contain the same digits (e.g. /cart/add/374/); assert
        # the stock value is not rendered as a standalone HTML text node.
        self.assertNotRegex(html, r'>\s*37\s*<')
        self.assertNotIn('موجود در انبار', html)
        self.assertIn('موجود', html)

    def test_cart_back_button_style_matches_store_page(self):
        cart = self.client.get(reverse('cart:cart_detail')).content.decode()
        store = self.client.get(reverse('stores:store_detail', args=[self.store.slug])).content.decode()
        self.assertIn('class="fm-back"', cart)
        self.assertIn('class="fm-back"', store)
        self.assertLess(cart.index('سبد خرید شما'), cart.index('بازگشت به لیست فروشگاه‌ها'))


# ======================= چیدمان نوار بالا و عرض صفحه =======================
from common.jalali import format_money as fm


def read_css():
    from pathlib import Path
    from django.conf import settings
    return (Path(settings.BASE_DIR) / 'static' / 'css' / 'freshmarket.css').read_text(encoding='utf-8')


class NavbarTests(BaseCase):
    def nav_html(self, url=None):
        html = self.client.get(url or reverse('stores:store_list')).content.decode()
        start = html.index('id="fm-navbar"')
        nav = html[start:html.index('</nav>', start)]
        return re.sub(r'<!--.*?-->', '', nav, flags=re.S)      # کامنت‌های HTML جزو متن دیده‌شده نیستند

    def test_guest_nav(self):
        nav = self.nav_html()
        self.assertIn('ورود / ثبت‌نام', nav)
        self.assertNotIn('حساب کاربری', nav)
        self.assertNotIn('سلام', nav)
        self.assertNotIn('ورود به پنل فروشگاه من', nav)
        self.assertNotIn('خروج', nav)
        self.assertNotIn('FreshMarket', nav)

    def test_logged_in_nav_replaces_login_with_account_and_hello(self):
        self.client.force_login(self.buyer)
        nav = self.nav_html()
        self.assertNotIn('ورود / ثبت‌نام', nav)
        self.assertIn('حساب کاربری', nav)
        self.assertNotIn('حساب کاربری من', nav)           # برچسب کوتاه شد
        self.assertIn('سلام 09120000001', nav)
        self.assertNotIn('خروج', nav)                 # خروج فقط از «حساب کاربری من»
        self.assertNotIn('ورود به پنل فروشگاه من', nav)   # فروشگاه ندارد

    def test_hello_uses_first_name(self):
        User.objects.filter(pk=self.buyer.pk).update(first_name='رضا')
        self.client.force_login(self.buyer)
        self.assertIn('سلام رضا', self.nav_html())

    def test_store_button_only_for_approved_store_owner(self):
        self.client.force_login(self.owner)                                  # فروشگاه تأییدشده
        self.assertIn('ورود به پنل فروشگاه من', self.nav_html())
        Store.objects.filter(pk=self.store.pk).update(is_active=False)       # هنوز تأیید نشده
        self.assertNotIn('ورود به پنل فروشگاه من', self.nav_html())
        self.client.force_login(self.other)                                  # صاحب فروشگاه نیست
        self.assertNotIn('ورود به پنل فروشگاه من', self.nav_html())

    def test_order_of_elements_in_dom(self):
        self.client.force_login(self.owner)
        nav = self.nav_html()
        order = [nav.index(x) for x in ('fm-logo', 'ورود به پنل فروشگاه من', 'name="q"', 'سلام', 'حساب کاربری', 'سبد خرید')]
        self.assertEqual(order, sorted(order))        # راست→چپ: لوگو، پنل، جستجو، سلام، حساب، سبد

    def test_logo_links_home_with_wink(self):
        nav = self.nav_html()
        self.assertIn(f'href="{reverse("stores:store_list")}"', nav)
        self.assertIn('😊', nav)
        self.assertIn('😉', nav)

    def test_search_box_in_nav_keeps_query_and_works(self):
        nav = self.nav_html(reverse('stores:store_list') + '?q=شیر')
        self.assertIn('value="شیر"', nav)
        resp = self.client.get(reverse('stores:store_list'), {'q': 'شیر'})
        self.assertContains(resp, 'نتایج جستجو برای')
        self.assertEqual([p.name for p in resp.context['products']], ['شیر'])

    def test_search_box_present_on_other_pages_and_escaped(self):
        resp = self.client.get(reverse('cart:cart_detail'), {'q': '"><script>alert(1)</script>'})
        self.assertContains(resp, 'name="q"')
        self.assertNotContains(resp, '<script>alert(1)</script>')

    def test_old_home_heading_and_inline_search_removed(self):
        html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertNotIn('خرید از فروشگاه‌های محلی FreshMarket', html)
        self.assertNotIn('محصول دلخواه خود را میان تمام فروشگاه‌ها جستجو و مقایسه کنید', html)
        self.assertEqual(html.count('name="q"'), 1)       # فقط کادر جستجوی نوار بالا

    def test_logout_still_available_from_profile(self):
        self.client.force_login(self.buyer)
        html = self.client.get(reverse('accounts:profile')).content.decode()
        self.assertIn('globalLogoutModal', html)
        self.assertIn('خروج از حساب', html)

    def test_cart_badge_element_kept_for_js(self):
        self.assertIn('id="cart-count"', self.nav_html())

    def test_layout_is_fluid(self):
        html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertNotIn('max-width: 1140px', html)
        self.assertIn('.container { max-width: 100% !important;', read_css())
        self.client.force_login(self.owner)
        for name in ('accounts:profile', 'stores:vendor_dashboard', 'stores:store_map'):
            self.assertNotIn('max-width: 1140px', self.client.get(reverse(name)).content.decode(), name)

    def test_search_page_has_back_button(self):
        resp = self.client.get(reverse('stores:store_list'), {'q': 'شیر'})
        self.assertContains(resp, 'بازگشت به لیست فروشگاه‌ها')


# ======================= دور سوم اصلاحات: نوار واکنش‌گرا، سبد، جدول مدیریت سفارش =======================
class ResponsiveNavbarTests(BaseCase):
    def html(self):
        return self.client.get(reverse('stores:store_list')).content.decode()

    def test_search_placeholder_centered_and_bolder(self):
        css = read_css()
        self.assertIn('.fm-search input:placeholder-shown { text-align: center; }', css)
        self.assertRegex(css, r'\.fm-search input::placeholder \{[^}]*font-weight: 600')
        self.assertIn('placeholder="جستجوی محصول در میان تمام فروشگاه‌ها..."', self.html())

    def test_navbar_has_responsive_rules_and_wraps(self):
        html, css = self.html(), read_css()
        self.assertIn('flex-wrap: wrap', css)
        self.assertIn('@media (max-width: 767.98px)', css)
        self.assertIn('.fm-search { order: 5; flex-basis: 100%; }', css)      # موبایل: جستجو ردیف دوم
        self.assertIn('fm-nav-group first', html)
        self.assertNotIn('style="max-width: 1140px', html)

    def test_buttons_have_text_hidden_on_small_screens_but_accessible(self):
        self.client.force_login(self.owner)
        html = self.html()
        nav = html[html.index('id="fm-navbar"'):html.index('</nav>')]
        for label in ('ورود به پنل فروشگاه من', 'حساب کاربری', 'سبد خرید'):
            self.assertIn(f'aria-label="{label}"', nav)          # در حالت فقط‌آیکون هم برای صفحه‌خوان‌ها خوانا
        self.assertGreaterEqual(nav.count('fm-nav-label'), 3)
        self.assertEqual(nav.count('icon-only-sm'), 3)

    def test_guest_login_button_short_label_on_mobile(self):
        nav = self.html()
        nav = nav[nav.index('id="fm-navbar"'):nav.index('</nav>')]
        self.assertIn('d-none d-md-inline">ورود / ثبت‌نام', nav)
        self.assertIn('d-md-none">ورود<', nav)


class CartPageTests(BaseCase):
    def test_only_one_arrow_back_link_remains(self):
        html = self.client.get(reverse('cart:cart_detail')).content.decode()
        self.assertEqual(html.count('بازگشت به لیست فروشگاه‌ها'), 1)
        self.assertNotIn('class="back-link"', html)
        self.assertIn('class="fm-back"', html)
        self.assertNotIn('btn-warning', html)               # دکمه‌ی زرد حذف شد
        # حالت سبد پر هم همین‌طور
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        html = self.client.get(reverse('cart:cart_detail')).content.decode()
        self.assertEqual(html.count('بازگشت به لیست فروشگاه‌ها'), 1)


class VendorOrdersPageUITests(BaseCase):
    def setUp(self):
        super().setUp()
        order, self.vo = self.make_order()
        finalize_payment(order)
        self.vo.refresh_from_db()
        self.client.force_login(self.owner)
        self.html = self.client.get(reverse('orders:vendor_order_list', args=[self.store.slug])).content.decode()

    def test_column_header_renamed(self):
        self.assertIn('>وضعیت مرسوله</th>', self.html)
        self.assertNotIn('جزئیات / تغییر وضعیت', self.html)
        self.assertNotIn('مشاهده و تغییر وضعیت', self.html)

    def test_status_is_plain_badge_not_a_link(self):
        row = self.html[self.html.index('<tbody>'):self.html.index('</tbody>')]
        self.assertIn('در حال بررسی', row)
        badge = row[row.index('<span class="badge px-3 py-2 fs-6'):]
        badge = badge[:badge.index('</span>')]
        self.assertNotIn('<a ', badge)
        self.assertNotIn('btn-primary', row)                       # کادر آبیِ قدیمی حذف شد

    def test_tracking_code_is_the_only_link_to_details(self):
        detail_url = reverse('orders:vendor_order_detail', args=[self.vo.id])
        row = self.html[self.html.index('<tbody>'):self.html.index('</tbody>')]
        self.assertEqual(row.count(f'href="{detail_url}"'), 1)
        self.assertIn(self.vo.tracking_code, row)
        link = row[row.index(f'href="{detail_url}"'):]
        self.assertIn(self.vo.tracking_code, link[:link.index('</a>')])

    def test_badge_shows_current_status_in_each_table(self):
        self.vo.change_status('processing')
        self.vo.refresh_from_db()
        authorization = self.authorize_vendor_order_shipment(self.vo)
        self.record_store_handover(self.vo, authorization)
        self.vo.change_status('shipped')
        html = self.client.get(reverse('orders:vendor_order_list', args=[self.store.slug])).content.decode()
        shipped = html[html.index('id="section-shipped"'):html.index('id="section-completed"')]
        self.assertIn('>ارسال شده</span>', shipped)


# ======================= نقشه: Referer برای کاشی‌ها =======================
class MapTileTests(BaseCase):
    def test_referrer_policy_header_lets_origin_through(self):
        resp = self.client.get(reverse('stores:store_list'))
        self.assertEqual(resp['Referrer-Policy'], 'strict-origin-when-cross-origin')   # نه same-origin

    def test_every_tile_layer_sets_referrer_policy(self):
        self.client.force_login(self.owner)
        for name in ('stores:store_map', 'stores:store_list', 'accounts:profile', 'stores:store_edit'):
            html = self.client.get(reverse(name)).content.decode()
            self.assertIn("referrerPolicy: 'origin'", html, name)

    def test_tile_url_is_configurable_and_escaped(self):
        with self.settings(MAP_TILE_URL="https://tiles.example.ir/{z}/{x}/{y}.png?k='x'</script>",
                           MAP_TILE_ATTRIBUTION="© <b>نقشه</b>"):
            html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertIn('https://tiles.example.ir/{z}/{x}/{y}.png', html)
        self.assertNotIn("</script>'", html)               # تزریق به اسکریپت ممکن نیست
        self.assertNotIn('<b>نقشه</b>', html)

    def test_default_tile_server_unchanged(self):
        html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertIn('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', html)
        self.assertIn('OpenStreetMap', html)


# ======================= سیستم طراحی: فایل‌های محلی، رنگ، هدر، کارت محصول =======================
class DesignSystemTests(BaseCase):
    def test_local_assets_exist_and_licenses_kept(self):
        from pathlib import Path
        from django.conf import settings
        root = Path(settings.BASE_DIR) / 'static'
        for rel in ('css/freshmarket.css', 'vendor/bootstrap-icons/bootstrap-icons.min.css',
                    'vendor/bootstrap-icons/fonts/bootstrap-icons.woff2', 'vendor/bootstrap-icons/LICENSE.txt',
                    'vendor/vazirmatn/Vazirmatn-Variable.woff2', 'vendor/vazirmatn/OFL.txt',
                    *(f'vendor/vazirmatn/FD/Vazirmatn-FD-{w}.woff2' for w in ('Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold'))):
            self.assertTrue((root / rel).is_file(), rel)

    def test_every_font_url_in_css_points_to_a_real_file(self):
        from pathlib import Path
        from django.conf import settings
        css_dir = Path(settings.BASE_DIR) / 'static' / 'css'
        urls = re.findall(r"url\('([^']+)'\)", read_css())
        self.assertGreaterEqual(len(urls), 6)
        for u in urls:
            self.assertTrue((css_dir / u).resolve().is_file(), u)
        icons_css = (Path(settings.BASE_DIR) / 'static' / 'vendor' / 'bootstrap-icons' / 'bootstrap-icons.min.css').read_text()
        for u in re.findall(r'url\("?\./(fonts/[^"?)]+)', icons_css):
            self.assertTrue((Path(settings.BASE_DIR) / 'static' / 'vendor' / 'bootstrap-icons' / u).is_file(), u)

    def test_base_links_local_css_and_no_cdn_for_icons_or_fonts(self):
        html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertIn('/static/css/freshmarket.css', html)
        self.assertIn('/static/vendor/bootstrap-icons/bootstrap-icons.min.css', html)
        self.assertLess(html.index('bootstrap.rtl.min.css'), html.index('freshmarket.css'))   # بعد از بوت‌استرپ (برای override)
        self.assertNotIn('<style>', html[:html.index('</head>')])                          # CSS داخل‌صفحه‌ای نیست

    def test_palette_tokens_and_bootstrap_remap(self):
        css = read_css()
        for token in ('--fm-primary: #15803D', '--fm-accent: #FFC83D', '--fm-text: #1F2937', '--fm-bg: #F6F7F8',
                      '--fm-border: #E5E7EB', '--fm-danger: #DC2626', '--bs-primary: #15803D', '--bs-success: #15803D'):
            self.assertIn(token, css, token)
        self.assertIn("'Vazirmatn FD'", css)
        for old_blue in ('#0d6efd', '#007bff'):
            self.assertNotIn(old_blue, css.lower())

    def test_nav_uses_bootstrap_icons_not_emoji_or_fontawesome(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:store_list')).content.decode()
        nav = re.sub(r'<!--.*?-->', '', html[html.index('id="fm-navbar"'):html.index('</nav>')], flags=re.S)
        for icon in ('bi-shop', 'bi-person-circle', 'bi-cart3', 'bi-search'):
            self.assertIn(icon, nav, icon)
        self.assertNotIn('fas fa-', nav)
        self.assertNotIn('🛒', nav)

    def test_money_filter(self):
        from django.template import Context, Template
        out = Template('{% load jalali %}{{ v|money }}').render(Context({'v': 1234567}))
        self.assertEqual(out, '۱٬۲۳۴٬۵۶۷')
        self.assertEqual(Template('{% load jalali %}{{ v|money }}').render(Context({'v': Decimal('25000')})), '۲۵٬۰۰۰')
        self.assertEqual(Template('{% load jalali %}{{ v|money }}').render(Context({'v': None})), 'None')


class ProductCardTests(BaseCase):
    def store_html(self):
        return self.client.get(reverse('stores:store_detail', args=[self.store.slug])).content.decode()

    def test_store_page_uses_new_card_and_grid(self):
        html = self.store_html()
        self.assertIn('class="fm-grid"', html)
        self.assertIn('fm-product', html)
        self.assertNotIn('<style>', html[html.index('{% block'):] if '{% block' in html else html)
        self.assertNotIn('class="product-grid"', html)

    def test_card_content(self):
        cat = Category.objects.create(name='میوه', slug='fruit', unit='کیلوگرم')
        Product.objects.filter(pk=self.product.pk).update(price=25000, category=cat)
        html = self.store_html()
        self.assertIn('۲۵٬۰۰۰', html)                      # قیمت با جداکننده و ارقام فارسی
        self.assertIn('/ کیلوگرم', html)
        self.assertIn('افزودن</button>', html)
        self.assertIn('bi-cart-plus', html)
        self.assertIn('class="qty-input"', html)
        self.assertIn('ajax-overlay-msg', html)           # پیام موفقیت روی کارت (برای هندلر سراسری)

    def test_card_has_placeholder_without_image(self):
        self.assertIn('fm-product__placeholder', self.store_html())

    def test_soldout_card(self):
        Product.objects.filter(pk=self.product.pk).update(stock=0)
        html = self.store_html()
        self.assertIn('fm-product--soldout', html)
        self.assertIn('اتمام موجودی', html)
        self.assertNotIn('class="add-to-cart-form', html)

    def test_closed_store_card_has_no_form(self):
        Store.objects.filter(pk=self.store.pk).update(is_open=False)
        html = self.store_html()
        self.assertIn('فروشگاه سفارش نمی‌پذیرد', html)
        self.assertNotIn('class="add-to-cart-form', html)

    def test_global_qty_functions_in_base_only_once(self):
        html = self.store_html()
        self.assertEqual(html.count('function incrementQty'), 1)
        self.assertEqual(html.count('function decrementQty'), 1)

    def test_search_results_use_same_card_with_store_and_cart(self):
        Store.objects.filter(pk=self.store.pk).update(delivery_mode='free')
        resp = self.client.get(reverse('stores:store_list'), {'q': 'شیر'})
        html = resp.content.decode()
        self.assertIn('fm-product', html)
        self.assertIn(self.store.name, html)                          # نام فروشگاه روی کارت
        self.assertIn('fm-chip--accent', html)                        # «ارسال رایگان» با رنگ تأکید
        self.assertIn('class="add-to-cart-form', html)                # مستقیم از نتایج جستجو قابل‌خرید است
        self.assertEqual(html.count("querySelectorAll('.add-to-cart-form')"), 1)

    def test_search_results_closed_states(self):
        Store.objects.filter(pk=self.store.pk).update(is_open=False)
        html = self.client.get(reverse('stores:store_list'), {'q': 'شیر'}).content.decode()
        self.assertIn('فروشگاه فعلاً سفارش نمی‌پذیرد', html)
        self.assertNotIn('class="add-to-cart-form', html)

    def test_add_to_cart_from_search_result_card_works(self):
        resp = self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 2},
                                HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp.json()['cart_count'], 1)


# ======================= دور دوم بازطراحی: هدر، تب‌ها، کارت فروشگاه، اعداد، آیکون‌ها =======================
EMOJI_RE = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u23E9-\u23FA]')


def strip_noise(html):
    """کامنت‌های HTML و بلوک‌های اسکریپت/استایل جزو متن دیده‌شده نیستند."""
    html = re.sub(r'<!--.*?-->', '', html, flags=re.S)
    return re.sub(r'<(script|style)\b.*?</\1>', '', html, flags=re.S)


class HeaderStyleTests(BaseCase):
    def test_nav_links_are_ghost_with_hover_border_and_fill(self):
        css = read_css()
        self.assertNotIn('fm-nav-link--solid', css)
        self.assertNotIn('fm-nav-link--outline', css)
        hover = re.search(r'\.fm-nav-link:hover[^{]*\{([^}]*)\}', css).group(1)
        self.assertIn('background: var(--fm-primary-soft)', hover)       # رنگ سبز داخل کادر
        self.assertIn('border-color: rgba(var(--fm-primary-rgb)', hover)  # کادر فقط موقع hover
        base = re.search(r'\.fm-nav-link \{([^}]*)\}', css).group(1)
        self.assertIn('border: 1.5px solid transparent', base)           # بدون کادر در حالت عادی
        self.assertIn('background: transparent', base)

    def test_login_button_same_class_as_cart_button(self):
        html = self.client.get(reverse('stores:store_list')).content.decode()
        nav = html[html.index('id="fm-navbar"'):html.index('</nav>')]
        self.assertNotIn('--solid', nav)
        self.assertNotIn('--outline', nav)
        login = re.search(r'<a href="[^"]*login[^"]*" class="([^"]*)"', nav).group(1)
        cart = re.search(r'<a href="[^"]*cart[^"]*" class="([^"]*)"', nav).group(1)
        self.assertTrue(login.startswith('fm-nav-link'))
        self.assertTrue(cart.startswith('fm-nav-link'))
        self.assertNotIn('btn', login.split())            # کلاس دکمه‌ی پرشده ندارد (fm-nav-btn فقط اندازه است)

    def test_store_button_has_no_outline_class(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:store_list')).content.decode()
        nav = html[html.index('id="fm-navbar"'):html.index('</nav>')]
        panel = re.search(r'<a href="[^"]*dashboard[^"]*" class="([^"]*)"', nav).group(1)
        self.assertNotIn('outline', panel)

    def test_placeholder_lighter_than_before(self):
        css = read_css()
        self.assertIn('.fm-search input::placeholder { color: #7C8794; font-weight: 600; opacity: 1; }', css)


class ProfileStoreButtonTests(BaseCase):
    def profile(self, user):
        self.client.force_login(user)
        return self.client.get(reverse('accounts:profile')).content.decode()

    def test_approved_store_owner_has_no_panel_button_in_profile(self):
        html = self.profile(self.owner)
        body = html[html.index('</nav>'):]                  # خودِ صفحه؛ دکمه‌ی هدر جداست
        self.assertNotIn('ورود به پنل فروشگاه من', body)

    def test_pending_store_keeps_a_way_in(self):
        Store.objects.filter(pk=self.store.pk).update(is_active=False)
        html = self.profile(self.owner)
        self.assertIn('ورود به پنل مدیریت ' + self.store.name + ' (در انتظار تأیید)', html)
        self.assertIn('در انتظار تأیید', html)

    def test_user_without_store_sees_create_button(self):
        html = self.profile(self.buyer)
        self.assertIn('ثبت نام فروشگاه من', html)
        self.assertNotIn('ورود به پنل فروشگاه من', html[html.index('</nav>'):])

    def test_header_still_has_panel_button_for_approved_owner(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse('accounts:profile')).content.decode()
        nav = html[html.index('id="fm-navbar"'):html.index('</nav>')]
        self.assertIn('ورود به پنل فروشگاه من', nav)


class LocationTabsTests(LocationBase):
    def bar(self, **params):
        html = self.client.get(reverse('stores:store_list'), params).content.decode()
        return html[html.index('class="bg-white shadow-sm rounded-4 p-3 mb-4"'):html.index('id="locationModal"')]

    def test_all_three_buttons_use_same_tab_style(self):
        bar = self.bar()
        self.assertEqual(bar.count('class="fm-tab'), 3)
        self.assertNotIn('btn-success', bar)
        self.assertNotIn('btn-primary', bar)

    def test_inactive_buttons_are_white_active_ones_green(self):
        bar = self.bar()
        self.assertIn('class="fm-tab is-active"><i class="bi bi-list-ul"></i> لیست', bar)   # صفحه‌ی فعلی
        self.assertIn('class="fm-tab"><i class="bi bi-map"></i> نقشه', bar)                  # انتخاب‌نشده: سفید
        self.assertRegex(bar, r'class="fm-tab"[^>]*data-bs-toggle="modal"')                   # بدون موقعیت: سفید
        self.choose_home()
        bar = self.bar()
        self.assertRegex(bar, r'class="fm-tab is-active"[^>]*data-bs-toggle="modal"')         # موقعیت انتخاب شد: سبز

    def test_css_makes_hover_and_press_green(self):
        css = read_css()
        rule = re.search(r'\.fm-tab:hover[^{]*\{([^}]*)\}', css).group(1)
        self.assertIn('background: var(--fm-primary)', rule)
        self.assertIn(':active', re.search(r'(\.fm-tab:hover[^{]*)\{', css).group(1))
        self.assertIn('.fm-tab.is-active', css)
        base = re.search(r'\.fm-tab \{([^}]*)\}', css).group(1)
        self.assertIn('background: #fff', base)


class NoEmojiTests(CheckoutDeliveryBase):
    """همه‌ی ایموجی‌های قدیمی با آیکون جایگزین شده‌اند (به‌جز لوگوی 😊/😉 که خواسته‌ی خود صاحب سایت است)."""

    def visible(self, html):
        return strip_noise(html).replace('😊', '').replace('😉', '')

    def test_no_emoji_on_customer_pages(self):
        Product.objects.filter(pk=self.product.pk).update(image='')
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        urls = [
            reverse('stores:store_list'), reverse('stores:store_list') + '?q=شیر', reverse('stores:store_map'),
            reverse('stores:store_detail', args=[self.store.slug]), reverse('stores:product_detail', args=[self.product.id]),
            reverse('cart:cart_detail'), reverse('orders:order_create'), reverse('orders:my_orders'),
            reverse('orders:order_detail', args=[order.id]), reverse('accounts:profile'),
        ]
        with self.settings(PAYMENT_SIMULATION=True):
            urls += [reverse('orders:simulate_payment', args=[order.id])]
            for url in urls:
                html = self.client.get(url).content.decode()
                found = EMOJI_RE.findall(self.visible(html))
                self.assertEqual(found, [], url)

    def test_no_emoji_on_vendor_pages_and_failed_payment(self):
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        finalize_payment(order)
        vo = order.vendor_orders.get()
        self.client.force_login(self.owner)
        urls = [reverse('stores:vendor_dashboard'), reverse('stores:store_edit'),
                reverse('orders:vendor_order_list', args=[self.store.slug]),
                reverse('orders:vendor_order_detail', args=[vo.id])]
        for url in urls:
            html = self.client.get(url).content.decode()
            self.assertEqual(EMOJI_RE.findall(self.visible(html)), [], url)
        self.client.force_login(self.buyer)
        with self.settings(PAYMENT_SIMULATION=True):
            self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})
            self.checkout(saved_address=self.home.pk)
            pending = Order.objects.exclude(pk=order.pk).get()
            html = self.client.post(reverse('orders:simulate_payment', args=[pending.id]), {'action': 'cancel'}).content.decode()
            self.assertEqual(EMOJI_RE.findall(self.visible(html)), [])

    def test_no_emoji_in_python_labels(self):
        for key, (label, *_rest) in VendorOrder.ACTION_UI.items():
            self.assertEqual(EMOJI_RE.findall(label), [], key)

    def test_icons_are_bootstrap_icons(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertIn('bi bi-', html)

    def test_logo_emoji_kept(self):
        html = self.client.get(reverse('stores:store_list')).content.decode()
        self.assertIn('😊', html)
        self.assertIn('😉', html)

    def test_vendor_status_buttons_have_icons(self):
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        finalize_payment(order)
        vo = order.vendor_orders.get()
        self.client.force_login(self.owner)
        html = self.client.get(reverse('orders:vendor_order_detail', args=[vo.id])).content.decode()
        self.assertIn('<i class="bi bi-search"></i> بررسی شد', html)
        self.assertIn('bi-x-circle-fill', html)


class UnifiedNumbersTests(CheckoutDeliveryBase):
    def setUp(self):
        super().setUp()
        Product.objects.filter(pk=self.product.pk).update(price=1250000, stock=9)
        Store.objects.filter(pk=self.store.pk).update(
            min_order_amount=Decimal(500000), delivery_base_fee=Decimal(35000),
            delivery_fee_per_km=Decimal(10000), free_delivery_threshold=Decimal(3500000),
        )
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})

    def assert_clean(self, html, *shown):
        text = strip_noise(html)
        for value in shown:
            self.assertIn(value, text)
        # هیچ عدد چهاررقمی یا بیشتر بدون جداکننده، و هیچ جداکننده‌ی لاتین (,)، در متن دیده‌شده نیست
        visible = re.sub(r'<[^>]+>', ' ', text)
        self.assertNotRegex(visible, r'(?<![0-9])(?!09[0-9]{9})[0-9]{4,}')      # ارقام لاتینِ بلند ممنوع (موبایل مستثناست)
        self.assertNotRegex(visible, r'[0-9],[0-9]{3}')                       # جداکننده‌ی لاتین ممنوع

    def test_store_list_and_store_page(self):
        self.assert_clean(self.client.get(reverse('stores:store_list')).content.decode(), '۵۰۰٬۰۰۰')
        html = self.client.get(reverse('stores:store_detail', args=[self.store.slug])).content.decode()
        self.assert_clean(html, '۱٬۲۵۰٬۰۰۰', '۳۵٬۰۰۰', '۳٬۵۰۰٬۰۰۰')

    def test_product_page_price_has_separator(self):
        html = self.client.get(reverse('stores:product_detail', args=[self.product.id])).content.decode()
        self.assertIn('۱٬۲۵۰٬۰۰۰', html)
        self.assertNotIn('1250000', strip_noise(html))

    def test_cart_checkout_and_payment(self):
        total_items = 2 * 1250000                      # fixture یک واحد و setUp این کلاس یک واحد دیگر اضافه کرده است
        html = self.client.get(reverse('cart:cart_detail')).content.decode()
        self.assert_clean(html, fm(1250000), fm(total_items))
        html = self.client.get(reverse('orders:order_create')).content.decode()
        self.assert_clean(html, fm(total_items))
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        with self.settings(PAYMENT_SIMULATION=True):
            html = self.client.get(reverse('orders:simulate_payment', args=[order.id])).content.decode()
        self.assert_clean(html, fm(order.get_total_cost()), fm(order.get_items_cost()))
        finalize_payment(order)
        for url in (reverse('orders:order_detail', args=[order.id]), reverse('orders:my_orders')):
            self.assert_clean(self.client.get(url).content.decode(), fm(order.get_total_cost()))

    def test_checkout_error_messages_use_same_format(self):
        Store.objects.filter(pk=self.store.pk).update(min_order_amount=Decimal(9000000))
        resp = self.checkout(saved_address=self.home.pk)
        self.assertContains(resp, '۹٬۰۰۰٬۰۰۰ تومان')
        self.assertNotContains(resp, '9,000,000')

    def test_vendor_pages(self):
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        finalize_payment(order)
        vo = order.vendor_orders.get()
        self.client.force_login(self.owner)
        self.assert_clean(self.client.get(reverse('stores:vendor_dashboard')).content.decode(), '۱٬۲۵۰٬۰۰۰')
        self.assert_clean(self.client.get(reverse('orders:vendor_order_list', args=[self.store.slug])).content.decode(), fm(vo.get_total_cost()))
        self.assert_clean(self.client.get(reverse('orders:vendor_order_detail', args=[vo.id])).content.decode(), fm(vo.get_total_cost()))

    def test_single_formatter(self):
        self.assertEqual(fm(0), '۰')
        self.assertEqual(fm(999), '۹۹۹')
        self.assertEqual(fm(1000), '۱٬۰۰۰')
        self.assertEqual(fm(Decimal('2500000')), '۲٬۵۰۰٬۰۰۰')
        self.assertEqual(fm(1234.6), '۱٬۲۳۵')


class DeliveryChipsTests(BaseCase):
    def test_free(self):
        chips = Store(delivery_mode='free').delivery_chips
        self.assertEqual([(c['text'], c['kind']) for c in chips], [('ارسال رایگان', 'accent')])

    def test_paid_variants_are_short(self):
        s = Store(delivery_mode='paid', delivery_base_fee=Decimal(35000), delivery_fee_per_km=Decimal(10000),
                  free_delivery_threshold=Decimal(1000000), delivery_radius_km=Decimal('2.0'))
        chips = s.delivery_chips
        self.assertEqual([c['text'] for c in chips], ['ارسال از ۳۵٬۰۰۰ تومان', 'رایگان بالای ۱٬۰۰۰٬۰۰۰', 'شعاع ۲ کیلومتر'])
        self.assertEqual([c['kind'] for c in chips], ['', 'accent', ''])
        self.assertTrue(all(len(c['text']) <= 28 for c in chips))
        self.assertIn('۱۰٬۰۰۰', chips[0]['title'])                      # توضیح هزینه‌ی کیلومتری در راهنما (tooltip)

    def test_base_only_and_per_km_only(self):
        self.assertEqual(Store(delivery_mode='paid', delivery_base_fee=Decimal(8000)).delivery_chips[0]['text'], 'ارسال ۸٬۰۰۰ تومان')
        only_km = Store(delivery_mode='paid', delivery_fee_per_km=Decimal(2000)).delivery_chips[0]['text']
        self.assertEqual(only_km, 'ارسال: هر کیلومتر ۲٬۰۰۰ تومان')

    def test_no_threshold_no_free_chip(self):
        chips = Store(delivery_mode='paid', delivery_base_fee=Decimal(8000)).delivery_chips
        self.assertFalse([c for c in chips if c['kind'] == 'accent'])

    def test_radius_text_formats(self):
        self.assertEqual(Store(delivery_radius_km=Decimal('2.5')).radius_text, '۲٫۵')
        self.assertEqual(Store().radius_text, '')


class StoreCardTests(LocationBase):
    def card_html(self):
        return self.client.get(reverse('stores:store_list')).content.decode()

    def test_whole_card_clickable_with_rounded_outline_button(self):
        html = self.card_html()
        self.assertIn('class="fm-store"', html)
        self.assertIn('class="fm-btn-outline stretched-link"', html)
        self.assertIn('ورود به فروشگاه', html)
        css = read_css()
        base = re.search(r'\.fm-btn-outline \{([^}]*)\}', css).group(1)
        self.assertIn('border-radius: 999px', base)
        self.assertIn('background: #fff', base)
        self.assertIn('.fm-btn-outline:hover { background: var(--fm-primary)', css)
        self.assertIn('.fm-store:hover .fm-btn-outline', css)                   # با رفتن موس روی کل کارت هم سبز می‌شود
        self.assertIn('.fm-store {\n    position: relative;', css)               # لازمه‌ی stretched-link

    def test_card_shows_short_chips_not_long_sentence(self):
        Store.objects.filter(pk=self.near.pk).update(
            delivery_mode='paid', delivery_base_fee=Decimal(35000), delivery_fee_per_km=Decimal(10000),
            free_delivery_threshold=Decimal(1000000), delivery_radius_km=Decimal('2.0'))
        html = self.card_html()
        self.assertIn('ارسال از ۳۵٬۰۰۰ تومان', html)
        self.assertIn('رایگان بالای ۱٬۰۰۰٬۰۰۰', html)
        self.assertIn('شعاع ۲ کیلومتر', html)
        self.assertNotIn('هزینه‌ی ارسال از', html)
        self.assertNotIn('(رایگان برای خرید بالای', html)

    def test_card_status_hours_distance_and_range(self):
        Store.objects.filter(pk=self.near.pk).update(delivery_radius_km=Decimal('0.1'))
        self.choose_home()
        html = self.card_html()
        self.assertIn('باز است', html)
        self.assertIn('۲۴ ساعته', html)
        self.assertIn('به موقعیت شما ارسال نمی‌کند', html)
        self.assertIn('حداقل سفارش', html)

    def test_closed_card(self):
        Store.objects.filter(pk=self.near.pk).update(is_open=False)
        self.assertIn('بسته است', self.card_html())

    def test_stores_without_logo_get_icon(self):
        self.assertIn('bi bi-shop', self.card_html())

    def test_grid_class(self):
        self.assertIn('fm-grid fm-grid--stores', self.card_html())


class StorePageLayoutTests(BaseCase):
    def html(self):
        return self.client.get(reverse('stores:store_detail', args=[self.store.slug])).content.decode()

    def test_store_name_is_bigger_than_products_heading(self):
        css = read_css()
        name_size = float(re.search(r'\.fm-store-head__name \{[^}]*font-size: ([\d.]+)rem', css).group(1))
        html = self.html()
        self.assertIn('<h1 class="fm-store-head__name">', html)
        self.assertIn('<h2 class="h5 fw-bold">محصولات فروشگاه</h2>', html)
        self.assertGreater(name_size, 1.25)                           # h5 = ۱٫۲۵rem

    def test_search_sits_between_heading_and_back_link(self):
        html = self.html()
        head = html.index('محصولات فروشگاه</h2>')
        search = html.index('fm-search fm-search--inline')
        back = html.index('class="fm-back"', search)
        self.assertTrue(head < search < back)
        self.assertIn('placeholder="جستجوی محصول در این فروشگاه..."', html)

    def test_search_form_is_same_component_as_main_search(self):
        html = self.html()
        nav = html[html.index('id="fm-navbar"'):html.index('</nav>')]
        self.assertIn('class="fm-search"', nav)
        row = html[html.index('fm-section-head'):]
        self.assertIn('class="fm-search fm-search--inline"', row)
        self.assertIn('<i class="bi bi-search"></i>', row)

    def test_search_filters_products_in_this_store(self):
        Product.objects.create(store=self.store, name='نان تازه', price=500, stock=9, is_active=True)
        resp = self.client.get(reverse('stores:store_detail', args=[self.store.slug]), {'q': 'نان'})
        self.assertEqual([p.name for p in resp.context['products']], ['نان تازه'])
        self.assertContains(resp, 'لغو جستجو')

    def test_css_centers_inline_search(self):
        css = read_css()
        rule = re.search(r'\.fm-search--inline \{([^}]*)\}', css).group(1)
        self.assertIn('margin-inline: auto', rule)
        self.assertIn('max-width: 560px', rule)


class DashboardSearchRowTests(BaseCase):
    def test_search_between_heading_and_add_button(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:vendor_dashboard')).content.decode()
        head = html.index('<h4 class="fw-bold">محصولات فروشگاه</h4>')
        search = html.index('fm-search fm-search--inline', head)
        add = html.index('افزودن محصول جدید', search)
        self.assertTrue(head < search < add)
        self.assertIn('placeholder="جستجو در محصولات فروشگاه..."', html)
        self.assertIn('name="pq"', html)
        self.assertNotIn('btn-custom-green', html[head:head + 3000])

    def test_search_still_filters(self):
        Product.objects.create(store=self.store, name='نان', price=5, stock=2, is_active=True)
        self.client.force_login(self.owner)
        resp = self.client.get(reverse('stores:vendor_dashboard'), {'pq': 'نان'})
        self.assertEqual([p.name for p in resp.context['products']], ['نان'])


class ProductPageImageTests(BaseCase):
    def test_css_keeps_aspect_ratio_without_distortion(self):
        css = read_css()
        box = re.search(r'\.fm-pdp-media \{([^}]*)\}', css).group(1)
        self.assertIn('aspect-ratio: 1 / 1', box)
        img = re.search(r'\.fm-pdp-media img \{([^}]*)\}', css).group(1)
        self.assertIn('object-fit: contain', img)
        self.assertNotIn('max-height: 350px', css)

    def test_page_uses_the_media_box_not_fixed_height(self):
        html = self.client.get(reverse('stores:product_detail', args=[self.product.id])).content.decode()
        self.assertIn('class="fm-pdp-media"', html)
        self.assertNotIn('max-height: 350px', html)
        self.assertNotIn('height: 300px', strip_noise(html))

    def test_unit_is_larger_and_readable(self):
        css = read_css()
        pdp = re.search(r'\.fm-pdp-price \.unit \{([^}]*)\}', css).group(1)
        card = re.search(r'\.fm-product__price \.unit \{([^}]*)\}', css).group(1)
        self.assertIn('font-size: 1.1rem', pdp)
        self.assertIn('font-size: .9rem', card)
        self.assertIn('color: #4B5563', card)                          # تیره‌تر از قبل (خواناتر)
        self.assertNotIn('text-muted">/ ', self.client.get(reverse('stores:product_detail', args=[self.product.id])).content.decode())


class NoDefaultZeroTests(BaseCase):
    def test_new_product_form_has_empty_stock(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:add_product')).content.decode()
        tag = re.search(r'<input[^>]*name="stock"[^>]*>', html).group(0)
        self.assertNotIn('value="0"', tag)
        self.assertNotIn('value=', tag)

    def test_stock_is_required_for_new_product(self):
        from stores.forms import ProductForm
        form = ProductForm({'name': 'سیب', 'price': '1000'})
        self.assertFalse(form.is_valid())
        self.assertIn('stock', form.errors)

    def test_zero_stock_still_allowed_when_typed(self):
        from stores.forms import ProductForm
        cat = Category.objects.create(name='میوه', slug='fruit')
        form = ProductForm({'name': 'سیب', 'price': '1000', 'stock': '0', 'category': cat.pk})
        self.assertTrue(form.is_valid(), form.errors)

    def test_edit_product_keeps_real_value(self):
        Product.objects.filter(pk=self.product.pk).update(stock=0)
        self.client.force_login(self.owner)
        html = self.client.get(reverse('stores:product_edit', args=[self.product.id]) + f'?store={self.store.slug}').content.decode()
        self.assertRegex(re.search(r'<input[^>]*name="stock"[^>]*>', html).group(0), r'value="0"')

    def test_new_store_form_has_no_zero_defaults(self):
        self.client.force_login(User.objects.create_user('09127770002', password='pass12345!'))
        html = self.client.get(reverse('stores:store_register')).content.decode()
        for name in ('min_order_amount', 'delivery_base_fee', 'delivery_fee_per_km'):
            tag = re.search(rf'<input[^>]*name="{name}"[^>]*>', html).group(0)
            self.assertNotIn('value="0"', tag, name)


class BackLinksTests(BaseCase):
    def test_no_yellow_back_buttons_anywhere(self):
        order, vo = self.make_order()
        finalize_payment(order)
        self.client.force_login(self.owner)
        urls = [reverse('stores:store_list') + '?q=شیر', reverse('stores:store_map'),
                reverse('stores:store_detail', args=[self.store.slug]), reverse('cart:cart_detail'),
                reverse('stores:vendor_dashboard'), reverse('orders:vendor_order_list', args=[self.store.slug]),
                reverse('orders:vendor_order_detail', args=[vo.id]), reverse('accounts:profile')]
        self.client.force_login(self.buyer)
        urls += [reverse('orders:my_orders'), reverse('orders:order_detail', args=[order.id])]
        for url in urls:
            if url in (reverse('stores:vendor_dashboard'), reverse('orders:vendor_order_list', args=[self.store.slug]),
                       reverse('orders:vendor_order_detail', args=[vo.id])):
                self.client.force_login(self.owner)
            else:
                self.client.force_login(self.buyer if 'my-orders' in url or 'detail/' in url else self.owner)
            html = self.client.get(url).content.decode()
            self.assertNotRegex(html, r'btn[^"]*btn-warning[^"]*"[^>]*>\s*(?:<i[^>]*></i>)?\s*بازگشت', url)
            if 'بازگشت' in html:
                self.assertIn('class="fm-back"', html, url)

    def test_back_link_css(self):
        css = read_css()
        self.assertIn('.fm-back:hover { color: var(--fm-primary); }', css)
        self.assertIn('translateX(3px)', css)


class PaymentSuccessPageTests(CheckoutDeliveryBase):
    def test_success_page_has_no_emoji_and_uses_money_format(self):
        self.checkout(saved_address=self.home.pk)
        order = Order.objects.get()
        with self.settings(PAYMENT_SIMULATION=True):
            html = self.client.post(reverse('orders:simulate_payment', args=[order.id]), {'action': 'success'}).content.decode()
        text = strip_noise(html).replace('😊', '').replace('😉', '')
        self.assertEqual(EMOJI_RE.findall(text), [])
        self.assertNotRegex(re.sub(r'<[^>]+>', ' ', text), r'[0-9],[0-9]{3}')
        self.assertTrue(Order.objects.get(pk=order.pk).paid)


class StaffDashboardAccessTests(BaseCase):
    def test_staff_can_open_dashboard_but_cannot_manage_store(self):
        staff = User.objects.create_user("09120000112", password="pass12345!")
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
        self.assertEqual(
            response.context["current_membership"].role,
            StoreMembership.Role.STAFF,
        )
        self.assertFalse(response.context["can_manage_store"])
        self.assertContains(response, "مدیریت سفارش‌ها")
        self.assertNotContains(response, "ویرایش اطلاعات و ساعت کاری فروشگاه")
        self.assertNotContains(response, "محصولات فروشگاه")

    def test_staff_cannot_open_store_edit_view(self):
        staff = User.objects.create_user("09120000113", password="pass12345!")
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

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:profile"), response.url)


class PaymentCancellationConcurrencyTests(TransactionTestCase):
    """
    رقابت واقعی پرداخت و لغو با دو اتصال مستقل PostgreSQL.
    در هر اجرا فقط یکی از دو عملیات باید برنده شود.
    """

    def test_payment_and_cancellation_are_serialized(self):
        import queue
        import threading

        buyer = User.objects.create_user(
            '09120000881', password='pass12345!'
        )
        owner = User.objects.create_user(
            '09120000882', password='pass12345!'
        )
        vendor = Vendor.objects.create(user=owner, name=owner.mobile)
        store = Store.objects.create(
            vendor=vendor,
            name='فروشگاه هم‌زمانی',
            slug='concurrency-test-store',
            neighborhood='م',
            address='آدرس',
            phone_number='021',
            is_active=True,
        )
        StoreMembership.objects.create(
            store=store,
            user=owner,
            role=StoreMembership.Role.OWNER,
        )
        product = Product.objects.create(
            store=store,
            name='محصول آزمایشی',
            price=1000,
            stock=5,
            is_active=True,
        )
        order = Order.objects.create(
            user=buyer,
            first_name='a',
            last_name='b',
            phone_number='09121234567',
            address='x',
            paid=False,
        )
        vendor_order = VendorOrder.objects.create(
            order=order,
            store=store,
            status='pending',
        )
        OrderItem.objects.create(
            vendor_order=vendor_order,
            product=product,
            price=1000,
            quantity=2,
        )

        barrier = threading.Barrier(2)
        results = queue.Queue()

        def run_operation(operation):
            from django.db import close_old_connections, connection

            close_old_connections()
            try:
                # اتصال را در همین Thread باز و شناسه backend را ثبت می‌کنیم.
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pid = cursor.fetchone()[0]

                fresh_order = Order.objects.get(pk=order.pk)
                barrier.wait(timeout=15)

                if operation == 'payment':
                    try:
                        finalize_payment(fresh_order)
                        outcome = 'paid'
                    except PaymentError:
                        outcome = 'payment_error'
                else:
                    outcome = cancel_unpaid_order(fresh_order)

                results.put((operation, outcome, backend_pid, None))
            except BaseException as exc:
                results.put((
                    operation, None, None,
                    f'{type(exc).__name__}: {exc}',
                ))
            finally:
                close_old_connections()

        threads = [
            threading.Thread(target=run_operation, args=('payment',)),
            threading.Thread(target=run_operation, args=('cancel',)),
        ]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join(timeout=45)

        self.assertFalse(
            any(thread.is_alive() for thread in threads),
            'رقابت هم‌زمان در مهلت ۴۵ ثانیه پایان نیافت.',
        )

        outcomes = {}
        backend_pids = set()

        for _ in range(2):
            operation, outcome, backend_pid, error = results.get(timeout=5)
            self.assertIsNone(error, f'{operation}: {error}')
            outcomes[operation] = outcome
            backend_pids.add(backend_pid)

        self.assertEqual(
            len(backend_pids), 2,
            'دو عملیات باید از دو اتصال مستقل PostgreSQL استفاده کنند.',
        )

        order.refresh_from_db()
        vendor_order.refresh_from_db()
        product.refresh_from_db()

        if outcomes['payment'] == 'paid':
            # پرداخت برنده شده؛ لغو باید سفارش پرداخت‌شده را دست‌نخورده بگذارد.
            self.assertFalse(outcomes['cancel'])
            self.assertTrue(order.paid)
            self.assertEqual(vendor_order.status, 'pending')
            self.assertEqual(product.stock, 3)
            self.assertEqual(vendor_order.status_logs.count(), 0)

        else:
            # لغو برنده شده؛ پرداخت باید به‌علت مرسوله لغوشده رد شود.
            self.assertEqual(outcomes['payment'], 'payment_error')
            self.assertTrue(outcomes['cancel'])
            self.assertFalse(order.paid)
            self.assertEqual(vendor_order.status, 'cancelled')
            self.assertEqual(product.stock, 5)
            self.assertEqual(vendor_order.status_logs.count(), 1)



class FulfillmentAuthorizationTests(BaseCase):
    def test_cancelled_handover_probe_locks_only_handover_rows(self):
        self.authorize()
        with CaptureQueriesContext(connection) as captured:
            ok, message = self.vo.change_status("cancelled", by=self.owner)
        self.assertTrue(ok, message)
        sql = next(
            query["sql"] for query in captured.captured_queries
            if 'FROM "stores_storepackagehandover"' in query["sql"]
            and 'orders_vendororderfulfillmentauthorization' in query["sql"]
            and "FOR UPDATE" in query["sql"]
        )
        self.assertIn('FOR UPDATE OF "stores_storepackagehandover"', sql)
        self.assertNotIn('FOR UPDATE OF "orders_vendororderfulfillmentauthorization"', sql)

    def test_shipped_custody_probe_locks_only_custody_rows(self):
        authorization = self.authorize()
        self.record_store_handover(
            self.vo, authorization, key="lock-footprint-shipped"
        )
        with CaptureQueriesContext(connection) as captured:
            ok, message = self.vo.change_status("shipped", by=self.owner)
        self.assertTrue(ok, message)
        sql = next(
            query["sql"] for query in captured.captured_queries
            if 'FROM "logistics_shipmentcustody"' in query["sql"]
            and "FOR UPDATE" in query["sql"]
        )
        self.assertIn('FOR UPDATE OF "logistics_shipmentcustody"', sql)
        self.assertNotIn('FOR UPDATE OF "logistics_pickupattempt"', sql)
        self.assertNotIn('FOR UPDATE OF "logistics_courierreceipt"', sql)
        self.assertNotIn('FOR UPDATE OF "logistics_missionassignment"', sql)

    def setUp(self):
        super().setUp()
        self.store.courier_responsibility = Store.COURIER_RESPONSIBILITY_PINMARKET
        self.store.preparation_minutes = 20
        self.store.save(update_fields=["courier_responsibility", "preparation_minutes"])
        StoreWeeklyHours.objects.bulk_create([
            StoreWeeklyHours(
                store=self.store,
                day_of_week=day,
                status=StoreWeeklyHours.Status.OPEN_24H,
            )
            for day in range(7)
        ])
        self.order, self.vo = self.make_order(user=self.buyer, qty=2, paid=True)
        self.vo.status = "processing"
        self.vo.delivery_fee = 12000
        self.vo.delivery_distance_km = "3.25"
        self.vo.save(update_fields=["status", "delivery_fee", "delivery_distance_km"])

    def authorize(self, key="fulfillment-test-key-1"):
        return authorize_vendor_order_fulfillment(
            actor=self.owner,
            vendor_order=self.vo,
            idempotency_key=key,
        )

    def _issue_offer_for_shipment(self, shipment, suffix):
        mission_key = f"orders-revocation-mission-{suffix}"
        offer_key = f"orders-revocation-offer-{suffix}"
        mission, _manifest, _created = create_mission_with_manifest(
            idempotency_key=mission_key,
            shipment_references=[str(shipment.reference)],
        )

        def fact(status="PASS"):
            return {"status": status, "source_ref": "orders-test-fixture", "source_revision": "v1"}

        class Provider:
            def assess(inner, request):
                return {
                    "schema": "pinmarket.logistics.courier-eligibility/v1",
                    "decision": "ELIGIBLE",
                    "issuer_ref": "orders-test-fixture",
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
                        "shipment_reference": str(shipment.reference),
                        "decision": "ELIGIBLE",
                        "predicates": {
                            "dispatch_eligibility": fact(),
                            "mission_compatibility": fact(),
                            "store_courier_nomination": fact("NOT_REQUIRED"),
                        },
                    }],
                }

        offer, _created = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.owner.pk),
            idempotency_key=offer_key,
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=Provider(),
        )
        return mission, offer, mission_key, offer_key

    def test_explicit_authorization_pins_recipient_store_items_and_delivery_facts(self):
        authorization = self.authorize()
        self.assertEqual(authorization.generation, 1)
        self.assertEqual(authorization.status, VendorOrderFulfillmentAuthorization.Status.ACTIVE)
        self.assertEqual(authorization.authorized_by_id, self.owner.pk)
        self.assertEqual(authorization.snapshot["order"]["recipient_phone"], self.order.phone_number)
        self.assertEqual(authorization.snapshot["store"]["courier_responsibility"], Store.COURIER_RESPONSIBILITY_PINMARKET)
        self.assertEqual(authorization.snapshot["store"]["preparation_minutes"], 20)
        self.assertEqual(authorization.snapshot["vendor_order"]["delivery_fee"], "12000")
        self.assertEqual(authorization.snapshot["items"][0]["quantity"], 2)
        self.assertEqual(len(authorization.snapshot_sha256), 64)

    def test_authorization_requires_payment_and_processing_state(self):
        self.order.paid = False
        self.order.save(update_fields=["paid"])
        with self.assertRaises(ValidationError):
            self.authorize()
        self.order.paid = True
        self.order.save(update_fields=["paid"])
        self.vo.status = "pending"
        self.vo.save(update_fields=["status"])
        with self.assertRaises(ValidationError):
            self.authorize()

    def test_authorization_is_idempotent_for_same_operation_identity(self):
        first = self.authorize()
        replay = self.authorize()
        self.assertEqual(first.pk, replay.pk)
        self.assertEqual(
            VendorOrderFulfillmentAuthorization.objects.filter(vendor_order=self.vo).count(),
            1,
        )

    def test_authorization_reference_is_uuid_stable_and_immutable(self):
        authorization = self.authorize()
        original = authorization.reference
        self.assertIsInstance(original, uuid.UUID)
        authorization.reference = uuid.uuid4()
        with self.assertRaises(ValidationError):
            authorization.save()
        authorization.refresh_from_db()
        self.assertEqual(authorization.reference, original)

    def test_activation_outbox_is_atomic_and_contains_no_recipient_pii(self):
        self.order.address = "private-address-marker-6f7a"
        self.order.phone_number = "PII-PH-6F7A"
        self.order.save(update_fields=["address", "phone_number"])
        authorization = self.authorize()
        event = VendorOrderFulfillmentOutboxEvent.objects.get(
            authorization=authorization, lifecycle_version=1
        )
        self.assertEqual(event.event_type, "authorization.activated")
        self.assertEqual(event.authorization_ref, authorization.reference)
        self.assertEqual(event.payload["authorization_ref"], str(authorization.reference))
        self.assertEqual(event.payload["source_snapshot_sha256"], authorization.snapshot_sha256)
        serialized = json.dumps(event.payload, ensure_ascii=False)
        self.assertNotIn("PII-PH-6F7A", serialized)
        self.assertNotIn("private-address-marker-6f7a", serialized)
        canonical = json.dumps(
            event.payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        self.assertEqual(event.payload_sha256, hashlib.sha256(canonical).hexdigest())
        repeated = authorization.record_lifecycle_event(
            event_type="authorization.activated",
            lifecycle_version=1,
        )
        self.assertEqual(repeated.event_id, event.event_id)
        self.authorize()
        self.assertEqual(
            VendorOrderFulfillmentOutboxEvent.objects.filter(authorization=authorization).count(),
            1,
        )

    def test_outbox_claim_preserves_lifecycle_order_until_predecessor_is_published(self):
        from orders.outbox import claim_due_outbox_events, mark_outbox_published

        authorization = self.authorize()
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="ordered Outbox lifecycle test",
        )
        activation = authorization.outbox_events.get(lifecycle_version=1)
        revocation = authorization.outbox_events.get(lifecycle_version=2)
        now = timezone.now()

        claimed = claim_due_outbox_events(
            batch_size=10,
            lease_duration=timedelta(seconds=30),
            max_attempts=3,
            now=now,
        )
        self.assertEqual([event.pk for event in claimed], [activation.pk])
        self.assertEqual(revocation.status, VendorOrderFulfillmentOutboxEvent.Status.PENDING)

        mark_outbox_published(
            event_id=activation.event_id,
            lease_token=claimed[0].lease_token,
            published_at=now,
        )
        next_claim = claim_due_outbox_events(
            batch_size=10,
            lease_duration=timedelta(seconds=30),
            max_attempts=3,
            now=now + timedelta(seconds=1),
        )
        self.assertEqual([event.pk for event in next_claim], [revocation.pk])

    def test_outbox_expired_lease_is_reclaimed_and_old_token_cannot_ack(self):
        from orders.outbox import claim_due_outbox_events, mark_outbox_published

        authorization = self.authorize()
        now = timezone.now()
        first_claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=10),
            max_attempts=3,
            now=now,
        )[0]
        old_token = first_claim.lease_token

        second_claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=10),
            max_attempts=3,
            now=now + timedelta(seconds=11),
        )[0]
        self.assertEqual(second_claim.pk, first_claim.pk)
        self.assertNotEqual(second_claim.lease_token, old_token)
        self.assertEqual(second_claim.attempt_count, 2)

        with self.assertRaises(ValidationError):
            mark_outbox_published(
                event_id=second_claim.event_id,
                lease_token=old_token,
                published_at=now + timedelta(seconds=12),
            )
        mark_outbox_published(
            event_id=second_claim.event_id,
            lease_token=second_claim.lease_token,
            published_at=now + timedelta(seconds=12),
        )
        second_claim.refresh_from_db()
        self.assertEqual(second_claim.status, VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED)

    def test_expired_lease_token_cannot_ack_even_before_reclaim(self):
        from unittest.mock import patch
        from orders.outbox import claim_due_outbox_events, mark_outbox_published

        self.authorize()
        now = timezone.now()
        claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=10),
            max_attempts=3,
            now=now,
        )[0]
        original_token = claim.lease_token

        # Expiry alone invalidates the token; a competing worker need not
        # have reclaimed the row first.
        with patch("orders.outbox.timezone.now", return_value=now + timedelta(seconds=11)):
            with self.assertRaises(ValidationError):
                mark_outbox_published(
                    event_id=claim.event_id,
                    lease_token=claim.lease_token,
                    published_at=now + timedelta(seconds=11),
                )

        claim.refresh_from_db()
        self.assertEqual(claim.status, VendorOrderFulfillmentOutboxEvent.Status.LEASED)
        self.assertEqual(claim.lease_token, original_token)

    def test_dispatch_after_lease_expiry_rolls_back_inbox_and_domain_work(self):
        from unittest.mock import patch
        from logistics.integrations.dispatch import dispatch_orders_outbox_event_to_logistics
        from logistics.integrations.models import OrdersFulfillmentInboxEvent
        from orders.outbox import claim_due_outbox_events

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        now = timezone.now()
        claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=10),
            max_attempts=3,
            now=now,
        )[0]

        with patch("orders.outbox.timezone.now", return_value=now + timedelta(seconds=11)):
            with self.assertRaises(ValidationError):
                dispatch_orders_outbox_event_to_logistics(
                    event_id=outbox.event_id,
                    lease_token=claim.lease_token,
                )

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.LEASED)
        self.assertFalse(
            OrdersFulfillmentInboxEvent.objects.filter(event_id=outbox.event_id).exists()
        )
    def test_outbox_retry_is_due_time_gated_and_quarantines_at_attempt_limit(self):
        from orders.outbox import claim_due_outbox_events, schedule_outbox_retry

        self.authorize()
        now = timezone.now()
        first_claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=10),
            max_attempts=2,
            now=now,
        )[0]
        retry_at = now + timedelta(seconds=30)
        retry = schedule_outbox_retry(
            event_id=first_claim.event_id,
            lease_token=first_claim.lease_token,
            available_at=retry_at,
            error_code="TEMPORARY_DISPATCH_FAILURE",
            max_attempts=2,
        )
        self.assertEqual(retry.status, VendorOrderFulfillmentOutboxEvent.Status.RETRY)
        self.assertEqual(
            claim_due_outbox_events(
                batch_size=1,
                lease_duration=timedelta(seconds=10),
                max_attempts=2,
                now=retry_at - timedelta(seconds=1),
            ),
            [],
        )

        second_claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=10),
            max_attempts=2,
            now=retry_at,
        )[0]
        quarantined = schedule_outbox_retry(
            event_id=second_claim.event_id,
            lease_token=second_claim.lease_token,
            available_at=retry_at + timedelta(seconds=30),
            error_code="TEMPORARY_DISPATCH_FAILURE",
            max_attempts=2,
        )
        self.assertEqual(quarantined.status, VendorOrderFulfillmentOutboxEvent.Status.QUARANTINED)
        self.assertEqual(quarantined.last_error_code, "TEMPORARY_DISPATCH_FAILURE")
        self.assertEqual(
            claim_due_outbox_events(
                batch_size=1,
                lease_duration=timedelta(seconds=10),
                max_attempts=2,
                now=retry_at + timedelta(hours=1),
            ),
            [],
        )

    def test_orders_outbox_dispatch_adapter_atomically_receives_and_consumes(self):
        from orders.outbox import claim_due_outbox_events
        from logistics.integrations.dispatch import dispatch_orders_outbox_event_to_logistics
        from logistics.integrations.models import OrdersFulfillmentInboxEvent
        from logistics.shipments.models import Shipment

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        now = timezone.now()
        claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=30),
            max_attempts=3,
            now=now,
        )[0]

        inbox, received, did_process = dispatch_orders_outbox_event_to_logistics(
            event_id=outbox.event_id,
            lease_token=claim.lease_token,
        )
        self.assertTrue(received)
        self.assertTrue(did_process)
        self.assertEqual(inbox.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(inbox.result_code, "SHIPMENT_RESOLVED")
        self.assertTrue(Shipment.objects.filter(
            source_authorization_uuid_ref=authorization.reference
        ).exists())

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED)
        self.assertIsNotNone(outbox.published_at)

        replay, replay_received, replay_processed = dispatch_orders_outbox_event_to_logistics(
            event_id=outbox.event_id,
            lease_token=claim.lease_token,
        )
        self.assertEqual(replay.pk, inbox.pk)
        self.assertFalse(replay_received)
        self.assertFalse(replay_processed)

    def test_orders_outbox_dispatch_rejects_wrong_lease_without_inbox_write(self):
        from orders.outbox import claim_due_outbox_events
        from logistics.integrations.dispatch import dispatch_orders_outbox_event_to_logistics
        from logistics.integrations.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=30),
            max_attempts=3,
        )[0]
        with self.assertRaises(ValidationError):
            dispatch_orders_outbox_event_to_logistics(
                event_id=outbox.event_id,
                lease_token=uuid.uuid4(),
            )
        self.assertFalse(OrdersFulfillmentInboxEvent.objects.filter(
            event_id=outbox.event_id
        ).exists())
        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.LEASED)
        self.assertEqual(outbox.lease_token, claim.lease_token)

    def test_one_shot_outbox_worker_dispatches_one_batch(self):
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command
        from logistics.integrations.models import OrdersFulfillmentInboxEvent
        from logistics.shipments.models import Shipment
        from orders.outbox import claim_due_outbox_events as real_claim_due_outbox_events

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        output = StringIO()
        with patch(
            "common.management.commands.dispatch_orders_outbox.claim_due_outbox_events",
            wraps=real_claim_due_outbox_events,
        ) as claim_spy, patch(
            "common.management.commands.dispatch_orders_outbox.time.monotonic_ns",
            side_effect=[1_000_000, 126_000_000],
        ):
            call_command(
                "dispatch_orders_outbox",
                batch_size=10,
                lease_seconds=30,
                max_attempts=3,
                retry_delay_seconds=15,
                stdout=output,
            )
        self.assertEqual(claim_spy.call_count, 2)
        self.assertTrue(all(call.kwargs["batch_size"] == 1 for call in claim_spy.call_args_list))

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED)
        self.assertTrue(OrdersFulfillmentInboxEvent.objects.filter(
            event_id=outbox.event_id,
            status=OrdersFulfillmentInboxEvent.Status.PROCESSED,
        ).exists())
        self.assertTrue(Shipment.objects.filter(
            source_authorization_uuid_ref=authorization.reference
        ).exists())
        self.assertIn("delivered=1", output.getvalue())
        self.assertIn("dispatch_attempts=1", output.getvalue())
        self.assertIn("dispatch_total_ms=125", output.getvalue())
        self.assertIn("dispatch_max_ms=125", output.getvalue())

    def test_worker_finishes_current_dispatch_then_stops_claiming_on_sigterm(self):
        import signal
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command
        from logistics.integrations.consumer import (
            process_orders_fulfillment_inbox_event as real_consumer,
        )
        from orders.outbox import claim_due_outbox_events as real_claim
        from logistics.integrations.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        event = authorization.outbox_events.get(lifecycle_version=1)
        previous_handler = signal.getsignal(signal.SIGTERM)

        def consumer_then_request_stop(**kwargs):
            result = real_consumer(**kwargs)
            # Deliver a real process signal inside the adapter transaction,
            # before Outbox acknowledgement and commit.
            signal.raise_signal(signal.SIGTERM)
            return result

        output = StringIO()
        with patch(
            "common.management.commands.dispatch_orders_outbox.claim_due_outbox_events",
            wraps=real_claim,
        ) as claim_spy, patch(
            "logistics.integrations.dispatch.process_orders_fulfillment_inbox_event",
            side_effect=consumer_then_request_stop,
        ):
            call_command(
                "dispatch_orders_outbox",
                batch_size=10,
                lease_seconds=30,
                max_attempts=3,
                retry_delay_seconds=15,
                stdout=output,
            )

        event.refresh_from_db()
        self.assertEqual(event.status, VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED)
        self.assertTrue(OrdersFulfillmentInboxEvent.objects.filter(
            event_id=event.event_id,
            status=OrdersFulfillmentInboxEvent.Status.PROCESSED,
        ).exists())
        self.assertEqual(claim_spy.call_count, 1)
        self.assertIn("stop_requested=1", output.getvalue())
        self.assertIs(signal.getsignal(signal.SIGTERM), previous_handler)

    def test_worker_leaves_claimed_event_leased_if_sigterm_precedes_dispatch(self):
        import signal
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command
        from orders.outbox import claim_due_outbox_events as real_claim
        from logistics.integrations.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        event = authorization.outbox_events.get(lifecycle_version=1)
        previous_handler = signal.getsignal(signal.SIGTERM)

        def claim_then_request_stop(**kwargs):
            claimed = real_claim(**kwargs)
            if claimed:
                signal.raise_signal(signal.SIGTERM)
            return claimed

        output = StringIO()
        with patch(
            "common.management.commands.dispatch_orders_outbox.claim_due_outbox_events",
            side_effect=claim_then_request_stop,
        ), patch(
            "common.management.commands.dispatch_orders_outbox.dispatch_orders_outbox_event_to_logistics",
        ) as dispatch_spy:
            call_command(
                "dispatch_orders_outbox",
                batch_size=10,
                lease_seconds=30,
                max_attempts=3,
                retry_delay_seconds=15,
                stdout=output,
            )

        event.refresh_from_db()
        self.assertEqual(event.status, VendorOrderFulfillmentOutboxEvent.Status.LEASED)
        self.assertEqual(event.attempt_count, 1)
        self.assertIsNotNone(event.lease_token)
        self.assertFalse(OrdersFulfillmentInboxEvent.objects.filter(
            event_id=event.event_id
        ).exists())
        dispatch_spy.assert_not_called()
        self.assertIn("deferred=1", output.getvalue())
        self.assertIn("stop_requested=1", output.getvalue())
        self.assertIs(signal.getsignal(signal.SIGTERM), previous_handler)

    def test_one_shot_outbox_worker_schedules_database_retry(self):
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command
        from django.db import OperationalError

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        before = timezone.now()
        with patch(
            "common.management.commands.dispatch_orders_outbox.dispatch_orders_outbox_event_to_logistics",
            side_effect=OperationalError("temporary database failure"),
        ):
            call_command(
                "dispatch_orders_outbox",
                batch_size=10,
                lease_seconds=30,
                max_attempts=3,
                retry_delay_seconds=15,
                stdout=StringIO(),
            )

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.RETRY)
        self.assertEqual(outbox.attempt_count, 1)
        self.assertEqual(outbox.last_error_code, "DATABASE_DISPATCH_FAILURE")
        self.assertGreaterEqual(outbox.available_at, before + timedelta(seconds=15))

    def test_worker_does_not_quarantine_after_lease_expires_during_rejection_handling(self):
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command

        self.authorize()
        event = VendorOrderFulfillmentOutboxEvent.objects.get(lifecycle_version=1)
        now = timezone.now()
        output = StringIO()
        with patch(
            "common.management.commands.dispatch_orders_outbox.dispatch_orders_outbox_event_to_logistics",
            side_effect=ValidationError("simulated non-retryable dispatch rejection"),
        ), patch(
            "orders.outbox.timezone.now",
            side_effect=[now, now + timedelta(seconds=31)],
        ):
            call_command(
                "dispatch_orders_outbox",
                batch_size=1,
                lease_seconds=30,
                max_attempts=3,
                retry_delay_seconds=15,
                stdout=output,
            )

        event.refresh_from_db()
        self.assertEqual(event.status, VendorOrderFulfillmentOutboxEvent.Status.LEASED)
        self.assertEqual(event.attempt_count, 1)
        self.assertIsNotNone(event.lease_token)
        self.assertIn("deferred=1", output.getvalue())
    def test_one_shot_outbox_worker_returns_failure_on_unexpected_error_and_leaves_lease(self):
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command
        from django.core.management.base import CommandError

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        with patch(
            "common.management.commands.dispatch_orders_outbox.dispatch_orders_outbox_event_to_logistics",
            side_effect=RuntimeError("unexpected worker defect"),
        ):
            with self.assertRaises(CommandError):
                call_command(
                    "dispatch_orders_outbox",
                    batch_size=10,
                    lease_seconds=30,
                    max_attempts=3,
                    retry_delay_seconds=15,
                    stdout=StringIO(),
                    stderr=StringIO(),
                )

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.LEASED)
        self.assertIsNotNone(outbox.lease_token)
        self.assertEqual(outbox.attempt_count, 1)

    def test_one_shot_outbox_worker_quarantines_contract_rejection(self):
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        with patch(
            "common.management.commands.dispatch_orders_outbox.dispatch_orders_outbox_event_to_logistics",
            side_effect=ValidationError("invalid dispatch contract"),
        ):
            call_command(
                "dispatch_orders_outbox",
                batch_size=10,
                lease_seconds=30,
                max_attempts=3,
                retry_delay_seconds=15,
                stdout=StringIO(),
            )

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.QUARANTINED)
        self.assertEqual(outbox.last_error_code, "DISPATCH_CONTRACT_REJECTED")

    def test_consumer_database_failure_rolls_back_inbox_and_retries_same_outbox_event(self):
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command
        from django.db import OperationalError
        from logistics.integrations.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        with patch(
            "logistics.integrations.dispatch.process_orders_fulfillment_inbox_event",
            side_effect=OperationalError("temporary consumer database failure"),
        ):
            call_command(
                "dispatch_orders_outbox",
                batch_size=10,
                lease_seconds=30,
                max_attempts=3,
                retry_delay_seconds=15,
                stdout=StringIO(),
            )

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.RETRY)
        self.assertEqual(outbox.attempt_count, 1)
        self.assertEqual(outbox.last_error_code, "DATABASE_DISPATCH_FAILURE")
        self.assertFalse(OrdersFulfillmentInboxEvent.objects.filter(event_id=outbox.event_id).exists())

        # The same immutable event is eligible again after the caller-configured delay.
        from orders.outbox import claim_due_outbox_events
        retry_claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=30),
            max_attempts=3,
            now=outbox.available_at,
        )
        self.assertEqual(len(retry_claim), 1)
        self.assertEqual(retry_claim[0].event_id, outbox.event_id)
        self.assertEqual(retry_claim[0].payload_sha256, outbox.payload_sha256)
    def test_outbox_delivery_state_rejects_direct_and_bulk_mutation(self):
        authorization = self.authorize()
        event = authorization.outbox_events.get(lifecycle_version=1)
        event.status = VendorOrderFulfillmentOutboxEvent.Status.LEASED
        event.lease_token = uuid.uuid4()
        event.lease_expires_at = timezone.now() + timedelta(seconds=30)
        with self.assertRaises(ValidationError):
            event.save(update_fields=["status", "lease_token", "lease_expires_at"])
        with self.assertRaises(ValidationError):
            VendorOrderFulfillmentOutboxEvent.objects.filter(pk=event.pk).update(
                status=VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED
            )
        with self.assertRaises(ValidationError):
            event.delete()

    def test_authorization_and_activation_event_roll_back_together(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.authorize("fulfillment-rollback-key")
                raise RuntimeError("force rollback")
        self.assertFalse(
            VendorOrderFulfillmentAuthorization.objects.filter(
                idempotency_key="fulfillment-rollback-key"
            ).exists()
        )
        self.assertFalse(
            VendorOrderFulfillmentOutboxEvent.objects.filter(
                authorization__idempotency_key="fulfillment-rollback-key"
            ).exists()
        )

    def test_direct_authorization_status_mutation_is_rejected(self):
        authorization = self.authorize()
        authorization.status = VendorOrderFulfillmentAuthorization.Status.REVOKED
        with self.assertRaises(ValidationError):
            authorization.save(update_fields=["status"])
        authorization.refresh_from_db()
        self.assertEqual(authorization.status, VendorOrderFulfillmentAuthorization.Status.ACTIVE)
        self.assertEqual(
            VendorOrderFulfillmentOutboxEvent.objects.filter(authorization=authorization).count(),
            1,
        )

    def test_vendor_order_cancellation_emits_revocation_event_for_cascade_path(self):
        authorization = self.authorize()
        ok, message = self.vo.change_status("cancelled", by=self.owner, reason="owner cancellation")
        self.assertTrue(ok, message)
        authorization.refresh_from_db()
        self.assertEqual(authorization.status, VendorOrderFulfillmentAuthorization.Status.REVOKED)
        events = list(
            VendorOrderFulfillmentOutboxEvent.objects.filter(
                authorization=authorization
            ).order_by("lifecycle_version")
        )
        self.assertEqual([event.lifecycle_version for event in events], [1, 2])
        self.assertEqual(events[1].event_type, "authorization.revoked")

    def test_active_authorization_cannot_be_duplicated_with_new_key(self):
        self.authorize()
        with self.assertRaises(ValidationError):
            self.authorize("fulfillment-test-key-2")
        self.assertEqual(
            VendorOrderFulfillmentAuthorization.objects.filter(vendor_order=self.vo).count(),
            1,
        )

    def test_same_idempotency_key_cannot_be_reused_for_another_order(self):
        self.authorize()
        other_order, other_vo = self.make_order(user=self.buyer, qty=1, paid=True)
        other_vo.status = "processing"
        other_vo.save(update_fields=["status"])
        with self.assertRaises(ValidationError):
            authorize_vendor_order_fulfillment(
                actor=self.owner,
                vendor_order=other_vo,
                idempotency_key="fulfillment-test-key-1",
            )

    def test_snapshot_is_immutable(self):
        authorization = self.authorize()
        authorization.snapshot = {"tampered": True}
        with self.assertRaises(ValidationError):
            authorization.save()

    def test_authorization_rejects_direct_creation_and_bulk_orm_mutation(self):
        candidate = VendorOrderFulfillmentAuthorization(
            vendor_order=self.vo,
            generation=1,
            idempotency_key="direct-create-must-be-blocked",
            status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
            snapshot={"schema": "test"},
            snapshot_sha256="0" * 64,
            authorized_by=self.owner,
        )
        with self.assertRaises(ValidationError):
            candidate.save()
        self.assertFalse(
            VendorOrderFulfillmentAuthorization.objects.filter(
                idempotency_key="direct-create-must-be-blocked"
            ).exists()
        )

    def test_authorization_rejects_bulk_orm_mutation_and_preserves_service_revocation(self):
        authorization = self.authorize()
        original_snapshot = authorization.snapshot
        with self.assertRaises(ValidationError):
            VendorOrderFulfillmentAuthorization.objects.filter(
                pk=authorization.pk
            ).update(snapshot={"tampered": True})
        with self.assertRaises(ValidationError):
            VendorOrderFulfillmentAuthorization.objects.filter(
                pk=authorization.pk
            ).delete()
        authorization.snapshot = {"bulk": "tampered"}
        with self.assertRaises(ValidationError):
            VendorOrderFulfillmentAuthorization.objects.bulk_update(
                [authorization], ["snapshot"]
            )
        candidate = VendorOrderFulfillmentAuthorization(
            vendor_order=self.vo,
            generation=2,
            idempotency_key="bulk-create-must-be-blocked",
            status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
            snapshot={"unvalidated": True},
            snapshot_sha256="0" * 64,
            authorized_by=self.owner,
        )
        with self.assertRaises(ValidationError):
            VendorOrderFulfillmentAuthorization.objects.bulk_create([candidate])

        authorization.refresh_from_db()
        self.assertEqual(authorization.snapshot, original_snapshot)
        self.assertEqual(
            VendorOrderFulfillmentAuthorization.objects.filter(
                vendor_order=self.vo
            ).count(),
            1,
        )
        revoked = revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="verified service path",
        )
        self.assertEqual(
            revoked.status,
            VendorOrderFulfillmentAuthorization.Status.REVOKED,
        )
        self.assertEqual(revoked.snapshot, original_snapshot)

    def test_store_courier_requires_active_nomination_and_pins_its_version(self):
        self.store.courier_responsibility = Store.COURIER_RESPONSIBILITY_STORE
        self.store.save(update_fields=["courier_responsibility"])
        with self.assertRaises(ValidationError):
            self.authorize("store-courier-no-nomination")

        nomination = nominate_store_courier(
            actor=self.owner,
            store=self.store,
            courier_principal_ref="pm-courier-orders-01",
            expected_current_version=0,
        )
        authorization = self.authorize("store-courier-with-nomination")
        self.assertEqual(
            authorization.snapshot["store"]["courier_nomination"],
            {
                "version": nomination.version,
                "courier_principal_ref": "pm-courier-orders-01",
            },
        )

    def test_revocation_is_pre_dispatch_and_next_authorization_increments_generation(self):
        first = self.authorize()
        revoked = revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=first.generation,
            reason="store amendment",
        )
        self.assertEqual(revoked.status, VendorOrderFulfillmentAuthorization.Status.REVOKED)
        second = self.authorize("fulfillment-test-key-2")
        self.assertEqual(second.generation, 2)
        self.assertEqual(first.snapshot, revoked.snapshot)

    def test_active_authorization_without_store_handover_cannot_ship(self):
        self.authorize()
        ok, message = self.vo.change_status("shipped", by=self.owner)
        self.assertFalse(ok)
        self.assertIn("تحویل بسته", message)
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, "processing")
        self.assertFalse(self.vo.status_logs.filter(to_status="shipped").exists())

    def test_store_handover_without_logistics_custody_cannot_ship(self):
        authorization = self.authorize()
        StorePackageHandover.objects.create(
            store=self.store,
            fulfillment_authorization=authorization,
            shipment_ref="shipment-without-custody",
            pickup_attempt_ref="pickup-without-custody",
            courier_principal_ref=str(self.owner.pk),
            idempotency_key="handover-without-custody",
            handed_over_by=self.owner,
        )
        self.assertNotIn(
            "shipped",
            [action["status"] for action in self.vo.available_actions()],
        )
        ok, message = self.vo.change_status("shipped", by=self.owner)
        self.assertFalse(ok)
        self.assertIn("Custody", message)
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, "processing")
        self.assertFalse(self.vo.status_logs.filter(to_status="shipped").exists())

    def test_revoked_authorization_cannot_be_used_to_ship(self):
        authorization = self.authorize()
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="revoke before dispatch",
        )
        ok, message = self.vo.change_status("shipped", by=self.owner)
        self.assertFalse(ok)
        self.assertIn("مجوز", message)
        self.vo.refresh_from_db()
        self.assertEqual(self.vo.status, "processing")

    def test_revocation_after_dispatch_is_rejected(self):
        authorization = self.authorize()
        self.record_store_handover(self.vo, authorization, "revocation-after-dispatch")
        self.vo.change_status("shipped", by=self.owner)
        with self.assertRaises(ValidationError):
            revoke_vendor_order_fulfillment_authorization(
                actor=self.owner,
                vendor_order=self.vo,
                generation=authorization.generation,
                reason="late",
            )

    def test_cancellation_after_store_handover_is_rejected_without_restoring_stock(self):
        authorization = self.authorize()
        StorePackageHandover.objects.create(
            store=self.store,
            fulfillment_authorization=authorization,
            shipment_ref="shipment-cancel-guard-1",
            pickup_attempt_ref="pickup-cancel-guard-1",
            courier_principal_ref="pm-courier-cancel-guard-1",
            idempotency_key="handover-cancel-guard-1",
            handed_over_by=self.owner,
        )
        self.product.refresh_from_db()
        stock_before = self.product.stock

        ok, message = self.vo.change_status(
            "cancelled",
            by=self.owner,
            reason="late cancellation after Store handover",
        )

        self.assertFalse(ok)
        self.assertIn("تحویل بسته", message)
        self.vo.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.vo.status, "processing")
        self.assertEqual(self.product.stock, stock_before)
        self.assertFalse(
            self.vo.status_logs.filter(to_status="cancelled").exists()
        )

    def test_revocation_after_exact_generation_store_handover_is_rejected(self):
        authorization = self.authorize()
        StorePackageHandover.objects.create(
            store=self.store,
            fulfillment_authorization=authorization,
            shipment_ref="shipment-revoke-guard-1",
            pickup_attempt_ref="pickup-revoke-guard-1",
            courier_principal_ref="pm-courier-revoke-guard-1",
            idempotency_key="handover-revoke-guard-1",
            handed_over_by=self.owner,
        )
        with self.assertRaises(ValidationError):
            revoke_vendor_order_fulfillment_authorization(
                actor=self.owner,
                vendor_order=self.vo,
                generation=authorization.generation,
                reason="late after Store handover",
            )
        authorization.refresh_from_db()
        self.assertEqual(
            authorization.status,
            VendorOrderFulfillmentAuthorization.Status.ACTIVE,
        )


    def test_authorization_replay_still_requires_current_store_permission(self):
        self.authorize()
        StoreMembership.objects.filter(
            store=self.store, user=self.owner
        ).update(is_active=False)
        with self.assertRaises(PermissionDenied):
            self.authorize()

    def test_owner_can_issue_and_revoke_authorization_through_detail_actions(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("orders:vendor_order_fulfillment_authorize", args=[self.vo.pk]),
            {"idempotency_key": "view-fulfillment-key-1"},
        )
        self.assertEqual(response.status_code, 302)
        authorization = VendorOrderFulfillmentAuthorization.objects.get(vendor_order=self.vo)
        self.assertEqual(authorization.generation, 1)

        response = self.client.post(
            reverse("orders:vendor_order_fulfillment_revoke", args=[self.vo.pk]),
            {"generation": "1", "reason": "آماده‌سازی نیازمند اصلاح است"},
        )
        self.assertEqual(response.status_code, 302)
        authorization.refresh_from_db()
        self.assertEqual(authorization.status, VendorOrderFulfillmentAuthorization.Status.REVOKED)

    def test_staff_cannot_issue_authorization_through_detail_action(self):
        staff = User.objects.create_user("09120000005", password="pass12345!")
        StoreMembership.objects.create(
            store=self.store, user=staff, role=StoreMembership.Role.STAFF
        )
        self.client.force_login(staff)
        response = self.client.post(
            reverse("orders:vendor_order_fulfillment_authorize", args=[self.vo.pk]),
            {"idempotency_key": "view-staff-forbidden"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(
            VendorOrderFulfillmentAuthorization.objects.filter(vendor_order=self.vo).exists()
        )

    def test_staff_cannot_issue_fulfillment_authorization(self):
        staff = User.objects.create_user("09120000004", password="pass12345!")
        StoreMembership.objects.create(
            store=self.store, user=staff, role=StoreMembership.Role.STAFF
        )
        with self.assertRaises(PermissionDenied):
            authorize_vendor_order_fulfillment(
                actor=staff,
                vendor_order=self.vo,
                idempotency_key="staff-forbidden-key",
            )


    def test_logistics_internal_adapter_reads_exact_authorization_and_is_idempotent(self):
        from logistics.integrations.orders_fulfillment import resolve_authorized_shipment
        from logistics.models import Shipment

        authorization = self.authorize()
        shipment, created = resolve_authorized_shipment(
            authorization_reference=authorization.reference,
        )
        self.assertTrue(created)
        self.assertEqual(shipment.source_authorization_uuid_ref, authorization.reference)
        self.assertEqual(shipment.source_authorization_ref, str(authorization.pk))
        self.assertEqual(shipment.source_vendor_order_ref, str(self.vo.pk))
        self.assertEqual(shipment.source_order_ref, str(self.vo.order_id))
        self.assertEqual(shipment.source_store_ref, str(self.vo.store_id))

        replay, replay_created = resolve_authorized_shipment(
            authorization_reference=str(authorization.reference),
        )
        self.assertFalse(replay_created)
        self.assertEqual(replay.pk, shipment.pk)
        self.assertEqual(Shipment.objects.count(), 1)

    def test_logistics_internal_adapter_rejects_unknown_and_revoked_authorizations(self):
        from logistics.integrations.orders_fulfillment import resolve_authorized_shipment

        with self.assertRaises(ValidationError):
            resolve_authorized_shipment(authorization_reference=uuid.uuid4())

        authorization = self.authorize()
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="adapter revoked-state regression",
        )
        with self.assertRaises(ValidationError):
            resolve_authorized_shipment(
                authorization_reference=authorization.reference,
            )
        from logistics.models import Shipment
        self.assertEqual(Shipment.objects.count(), 0)

    def test_logistics_internal_adapter_rejects_persisted_snapshot_hash_mismatch(self):
        from django.db import connection
        from logistics.integrations.orders_fulfillment import resolve_authorized_shipment
        from logistics.models import Shipment

        authorization = self.authorize()
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE orders_vendororderfulfillmentauthorization "
                "SET snapshot_sha256 = %s WHERE id = %s",
                ["0" * 64, authorization.pk],
            )
        with self.assertRaises(ValidationError):
            resolve_authorized_shipment(
                authorization_reference=authorization.reference,
            )
        self.assertEqual(Shipment.objects.count(), 0)


    def test_logistics_inbox_persists_exact_outbox_event_and_deduplicates(self):
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        inbox, created = receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        self.assertTrue(created)
        self.assertEqual(inbox.event_id, outbox.event_id)
        self.assertEqual(inbox.authorization_ref, authorization.reference)
        self.assertEqual(inbox.generation, authorization.generation)
        self.assertEqual(inbox.lifecycle_version, 1)
        self.assertEqual(inbox.status, OrdersFulfillmentInboxEvent.Status.RECEIVED)

        replay, replay_created = receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        self.assertFalse(replay_created)
        self.assertEqual(replay.pk, inbox.pk)
        self.assertEqual(OrdersFulfillmentInboxEvent.objects.count(), 1)

    def test_logistics_inbox_accepts_the_exact_revocation_lifecycle_event(self):
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="inbox revocation event regression",
        )
        outbox = authorization.outbox_events.get(lifecycle_version=2)
        inbox, created = receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        self.assertTrue(created)
        self.assertEqual(inbox.event_type, "authorization.revoked")
        self.assertEqual(inbox.lifecycle_version, 2)
        self.assertEqual(inbox.status, OrdersFulfillmentInboxEvent.Status.RECEIVED)

    def test_logistics_inbox_rejects_reused_event_id_with_changed_payload(self):
        from logistics.integrations.inbox import receive_orders_fulfillment_event

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        changed = dict(outbox.payload)
        changed["vendor_order_ref"] = str(self.vo.pk + 100)
        changed_hash = hashlib.sha256(
            json.dumps(
                changed, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
        ).hexdigest()
        with self.assertRaises(ValidationError):
            receive_orders_fulfillment_event(
                payload=changed,
                payload_sha256=changed_hash,
            )

    def test_logistics_inbox_quarantines_duplicate_logical_transition_with_another_event_id(self):
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        changed = dict(outbox.payload)
        changed["event_id"] = str(uuid.uuid4())
        changed_hash = hashlib.sha256(
            json.dumps(
                changed, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
        ).hexdigest()
        quarantined, created = receive_orders_fulfillment_event(
            payload=changed,
            payload_sha256=changed_hash,
        )
        self.assertTrue(created)
        self.assertEqual(quarantined.status, OrdersFulfillmentInboxEvent.Status.QUARANTINED)
        self.assertEqual(quarantined.last_error_code, "DUPLICATE_LOGICAL_TRANSITION")

    def test_logistics_inbox_rejects_bad_hash_and_quarantines_unsupported_schema_and_extra_fields(self):
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        with self.assertRaises(ValidationError):
            receive_orders_fulfillment_event(
                payload=outbox.payload,
                payload_sha256="0" * 64,
            )

        unknown_schema = dict(outbox.payload)
        unknown_schema["event_schema_version"] = "9.0"
        unknown_hash = hashlib.sha256(
            json.dumps(
                unknown_schema, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
        ).hexdigest()
        quarantined_schema, created = receive_orders_fulfillment_event(
            payload=unknown_schema,
            payload_sha256=unknown_hash,
        )
        self.assertTrue(created)
        self.assertEqual(quarantined_schema.status, OrdersFulfillmentInboxEvent.Status.QUARANTINED)
        self.assertEqual(quarantined_schema.last_error_code, "UNSUPPORTED_EVENT_SCHEMA_VERSION")

        with_pii = dict(outbox.payload)
        with_pii["event_id"] = str(uuid.uuid4())
        with_pii["recipient_phone"] = "09120000000"
        pii_hash = hashlib.sha256(
            json.dumps(
                with_pii, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
        ).hexdigest()
        quarantined_pii, created = receive_orders_fulfillment_event(
            payload=with_pii,
            payload_sha256=pii_hash,
        )
        self.assertTrue(created)
        self.assertEqual(quarantined_pii.status, OrdersFulfillmentInboxEvent.Status.QUARANTINED)
        self.assertTrue(quarantined_pii.payload_redacted)
        self.assertNotIn("recipient_phone", quarantined_pii.payload)

        bad_lifecycle = dict(outbox.payload)
        bad_lifecycle["event_id"] = str(uuid.uuid4())
        bad_lifecycle["lifecycle_version"] = 2
        lifecycle_hash = hashlib.sha256(
            json.dumps(
                bad_lifecycle, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
        ).hexdigest()
        quarantined_lifecycle, created = receive_orders_fulfillment_event(
            payload=bad_lifecycle,
            payload_sha256=lifecycle_hash,
        )
        self.assertTrue(created)
        self.assertEqual(quarantined_lifecycle.status, OrdersFulfillmentInboxEvent.Status.QUARANTINED)
        self.assertEqual(quarantined_lifecycle.last_error_code, "LIFECYCLE_VERSION_MISMATCH")

    def test_logistics_inbox_identity_and_payload_are_immutable(self):
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        inbox, _ = receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        inbox.payload = {"tampered": True}
        with self.assertRaises(ValidationError):
            inbox.save()
        inbox.refresh_from_db()
        with self.assertRaises(ValidationError):
            inbox.delete()
        with self.assertRaises(ValidationError):
            OrdersFulfillmentInboxEvent.objects.filter(pk=inbox.pk).update(
                payload={"tampered": True}
            )


    def test_orders_inbox_consumer_activation_resolves_shipment_once(self):
        from logistics.integrations.consumer import process_orders_fulfillment_inbox_event
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent, Shipment

        authorization = self.authorize()
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        inbox, created = receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        self.assertTrue(created)

        processed, did_process = process_orders_fulfillment_inbox_event(
            event_id=inbox.event_id
        )
        self.assertTrue(did_process)
        self.assertEqual(processed.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(processed.result_code, "SHIPMENT_RESOLVED")
        self.assertIsNotNone(processed.shipment_reference)
        self.assertEqual(Shipment.objects.count(), 1)

        replay, replayed = process_orders_fulfillment_inbox_event(
            event_id=inbox.event_id
        )
        self.assertFalse(replayed)
        self.assertEqual(replay.pk, inbox.pk)
        self.assertEqual(Shipment.objects.count(), 1)

    def test_orders_inbox_consumer_rejects_stale_activation_after_revocation(self):
        from logistics.integrations.consumer import process_orders_fulfillment_inbox_event
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent, Shipment

        authorization = self.authorize()
        activation_outbox = authorization.outbox_events.get(lifecycle_version=1)
        activation, _ = receive_orders_fulfillment_event(
            payload=activation_outbox.payload,
            payload_sha256=activation_outbox.payload_sha256,
        )
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="consumer stale activation regression",
        )
        revocation_outbox = authorization.outbox_events.get(lifecycle_version=2)
        revocation, _ = receive_orders_fulfillment_event(
            payload=revocation_outbox.payload,
            payload_sha256=revocation_outbox.payload_sha256,
        )

        processed_revocation, _ = process_orders_fulfillment_inbox_event(
            event_id=revocation.event_id
        )
        self.assertEqual(
            processed_revocation.result_code,
            "REVOCATION_BEFORE_SHIPMENT",
        )
        processed_activation, _ = process_orders_fulfillment_inbox_event(
            event_id=activation.event_id
        )
        self.assertEqual(
            processed_activation.result_code,
            "STALE_ACTIVATION_AUTHORIZATION_REVOKED",
        )
        self.assertEqual(processed_activation.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(Shipment.objects.count(), 0)

    def test_orders_inbox_consumer_blocks_new_mission_after_pre_dispatch_revocation(self):
        from logistics.integrations.consumer import process_orders_fulfillment_inbox_event
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent, Shipment

        authorization = self.authorize()
        activation_outbox = authorization.outbox_events.get(lifecycle_version=1)
        activation, _ = receive_orders_fulfillment_event(
            payload=activation_outbox.payload,
            payload_sha256=activation_outbox.payload_sha256,
        )
        processed_activation, _ = process_orders_fulfillment_inbox_event(
            event_id=activation.event_id
        )
        shipment = Shipment.objects.get(reference=processed_activation.shipment_reference)

        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="consumer revocation block regression",
        )
        revocation_outbox = authorization.outbox_events.get(lifecycle_version=2)
        revocation, _ = receive_orders_fulfillment_event(
            payload=revocation_outbox.payload,
            payload_sha256=revocation_outbox.payload_sha256,
        )
        processed_revocation, _ = process_orders_fulfillment_inbox_event(
            event_id=revocation.event_id
        )
        self.assertEqual(processed_revocation.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(
            processed_revocation.result_code,
            "REVOCATION_BLOCKED_NO_ACTIVE_MISSION",
        )
        self.assertTrue(Shipment.objects.filter(pk=shipment.pk).exists())
        with self.assertRaises(ValidationError):
            create_mission_with_manifest(
                idempotency_key="mission-after-revocation",
                shipment_references=[str(shipment.reference)],
            )

    def test_orders_inbox_consumer_requires_operations_reconciliation_for_accepted_assignment(self):
        from logistics.integrations.dispatch import dispatch_orders_outbox_event_to_logistics
        from orders.outbox import claim_due_outbox_events
        from logistics.models import OrdersFulfillmentInboxEvent, Shipment
        from logistics.missions.dispatch_models import MissionAssignment
        from logistics.pickup.services import record_courier_arrival

        authorization = self.authorize()
        activation_outbox = authorization.outbox_events.get(lifecycle_version=1)
        activation_claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=30),
            max_attempts=3,
        )[0]
        processed_activation, received, did_process = dispatch_orders_outbox_event_to_logistics(
            event_id=activation_outbox.event_id,
            lease_token=activation_claim.lease_token,
        )
        self.assertTrue(received)
        self.assertTrue(did_process)
        shipment = Shipment.objects.get(reference=processed_activation.shipment_reference)
        mission, _manifest, _ = create_mission_with_manifest(
            idempotency_key="mission-before-revocation",
            shipment_references=[str(shipment.reference)],
        )

        def fact(status="PASS"):
            return {"status": status, "source_ref": "orders-consumer-test", "source_revision": "v1"}

        class Provider:
            def assess(inner, request):
                return {
                    "schema": "pinmarket.logistics.courier-eligibility/v1",
                    "decision": "ELIGIBLE",
                    "issuer_ref": "orders-consumer-test",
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
                        "shipment_reference": str(shipment.reference),
                        "decision": "ELIGIBLE",
                        "predicates": {
                            "dispatch_eligibility": fact(),
                            "mission_compatibility": fact(),
                            "store_courier_nomination": fact("NOT_REQUIRED"),
                        },
                    }],
                }

        offer, _ = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.owner.pk),
            idempotency_key="offer-before-revocation",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=Provider(),
        )
        assignment, _ = accept_mission_offer(
            offer_reference=offer.reference,
            authenticated_courier_principal_ref=str(self.owner.pk),
            idempotency_key="accept-before-revocation",
        )
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="consumer accepted-assignment reconciliation regression",
        )
        revocation_outbox = authorization.outbox_events.get(lifecycle_version=2)
        revocation_claim = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=30),
            max_attempts=3,
        )[0]
        processed_revocation, received, did_process = dispatch_orders_outbox_event_to_logistics(
            event_id=revocation_outbox.event_id,
            lease_token=revocation_claim.lease_token,
        )
        self.assertTrue(received)
        self.assertTrue(did_process)
        revocation_outbox.refresh_from_db()
        self.assertEqual(revocation_outbox.status, VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED)

        assignment.refresh_from_db()
        self.assertEqual(
            processed_revocation.status,
            OrdersFulfillmentInboxEvent.Status.RECONCILIATION_REQUIRED,
        )
        self.assertEqual(
            processed_revocation.last_error_code,
            "REVOCATION_AFTER_ASSIGNMENT",
        )
        self.assertEqual(assignment.status, MissionAssignment.Status.ACCEPTED)
        with self.assertRaises(ValidationError):
            record_courier_arrival(
                actor=self.owner,
                assignment_reference=assignment.reference,
                shipment_reference=shipment.reference,
                idempotency_key="arrival-after-revocation",
            )

    def test_orders_revocation_withdraws_pre_dispatch_offers_and_cancels_sealed_mission(self):
        from logistics.integrations.orders_fulfillment import resolve_authorized_shipment
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.integrations.consumer import process_orders_fulfillment_inbox_event
        from logistics.missions.dispatch_models import MissionOffer
        from logistics.missions.models import Mission

        authorization = self.authorize()
        shipment, _ = resolve_authorized_shipment(authorization_reference=authorization.reference)
        mission, offer, mission_key, offer_key = self._issue_offer_for_shipment(shipment, "offer-withdrawal")

        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="revoke before courier acceptance",
        )
        outbox = authorization.outbox_events.get(lifecycle_version=2)
        inbox, _ = receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        processed, did_process = process_orders_fulfillment_inbox_event(event_id=inbox.event_id)
        self.assertTrue(did_process)
        self.assertEqual(processed.status, "PROCESSED")
        self.assertEqual(processed.result_code, "MISSION_CANCELLED_OFFERS_WITHDRAWN")

        mission.refresh_from_db()
        offer.refresh_from_db()
        self.assertEqual(mission.state, Mission.State.CANCELLED)
        self.assertEqual(offer.status, MissionOffer.Status.WITHDRAWN)

        replayed_mission, _manifest, mission_created = create_mission_with_manifest(
            idempotency_key=mission_key,
            shipment_references=[str(shipment.reference)],
        )
        replayed_offer, offer_created = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.owner.pk),
            idempotency_key=offer_key,
            expires_at=offer.expires_at,
            eligibility_provider=object(),
        )
        self.assertFalse(mission_created)
        self.assertFalse(offer_created)
        self.assertEqual(replayed_mission.pk, mission.pk)
        self.assertEqual(replayed_offer.pk, offer.pk)
        self.assertEqual(replayed_offer.status, MissionOffer.Status.WITHDRAWN)

    def test_revoked_pickup_attempt_cannot_be_confirmed_as_courier_custody(self):
        from logistics.integrations.orders_fulfillment import resolve_authorized_shipment
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.integrations.consumer import process_orders_fulfillment_inbox_event
        from logistics.pickup.services import record_courier_receipt

        authorization = self.authorize()
        shipment, _ = resolve_authorized_shipment(authorization_reference=authorization.reference)
        _mission, offer, _mission_key, _offer_key = self._issue_offer_for_shipment(
            shipment, "receipt-blocked"
        )
        assignment, _ = accept_mission_offer(
            offer_reference=offer.reference,
            authenticated_courier_principal_ref=str(self.owner.pk),
            idempotency_key="orders-revocation-receipt-assignment",
        )
        attempt = PickupAttempt.objects.create(
            shipment=shipment,
            assignment=assignment,
            courier_principal_ref=str(self.owner.pk),
            idempotency_key="orders-revocation-receipt-arrival",
            arrived_by=self.owner,
        )
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="revoke after arrival before confirmed custody",
        )
        outbox = authorization.outbox_events.get(lifecycle_version=2)
        inbox, _ = receive_orders_fulfillment_event(
            payload=outbox.payload,
            payload_sha256=outbox.payload_sha256,
        )
        processed, _ = process_orders_fulfillment_inbox_event(event_id=inbox.event_id)
        self.assertEqual(processed.status, "RECONCILIATION_REQUIRED")
        self.assertFalse(ShipmentCustody.objects.filter(shipment=shipment).exists())

        with self.assertRaises(ValidationError):
            record_courier_receipt(
                actor=self.owner,
                pickup_attempt_reference=attempt.reference,
                idempotency_key="orders-revocation-receipt-after-revoke",
            )
        self.assertFalse(ShipmentCustody.objects.filter(shipment=shipment).exists())

    def test_quarantined_lifecycle_version_two_still_blocks_shipment_dispatch(self):
        from logistics.integrations.orders_fulfillment import resolve_authorized_shipment
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.integrations.revocation import assert_shipment_not_revoked

        authorization = self.authorize()
        shipment, _ = resolve_authorized_shipment(authorization_reference=authorization.reference)
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vo,
            generation=authorization.generation,
            reason="create quarantined revocation-like event",
        )
        outbox = authorization.outbox_events.get(lifecycle_version=2)
        malformed = dict(outbox.payload)
        malformed["event_id"] = str(uuid.uuid4())
        malformed["event_type"] = "authorization.activated"
        malformed_hash = hashlib.sha256(
            json.dumps(
                malformed, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
        ).hexdigest()
        quarantined, _ = receive_orders_fulfillment_event(
            payload=malformed,
            payload_sha256=malformed_hash,
        )
        self.assertEqual(quarantined.status, "QUARANTINED")
        with self.assertRaises(ValidationError):
            assert_shipment_not_revoked(shipment)

    def test_orders_inbox_consumer_preserves_confirmed_custody_on_late_revocation(self):
        from logistics.integrations.consumer import process_orders_fulfillment_inbox_event
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.models import OrdersFulfillmentInboxEvent, Shipment
        from logistics.pickup.models import ShipmentCustody

        authorization = self.authorize()
        handover = self.record_store_handover(
            self.vo, authorization, "late-revocation-custody",
        )
        shipment = Shipment.objects.get(
            source_authorization_uuid_ref=authorization.reference
        )
        with transaction.atomic():
            authorization.revoke(
                actor=self.owner,
                reason="defensive late-revocation custody regression",
            )
        revocation_outbox = authorization.outbox_events.get(lifecycle_version=2)
        revocation, _ = receive_orders_fulfillment_event(
            payload=revocation_outbox.payload,
            payload_sha256=revocation_outbox.payload_sha256,
        )
        processed, _ = process_orders_fulfillment_inbox_event(
            event_id=revocation.event_id
        )

        self.assertEqual(processed.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(processed.result_code, "CUSTODY_PRESERVED")
        self.assertTrue(ShipmentCustody.objects.filter(shipment=shipment).exists())
        self.assertTrue(Shipment.objects.filter(pk=shipment.pk).exists())
        self.assertTrue(
            StorePackageHandover.objects.filter(pk=handover.pk).exists()
        )


class FulfillmentOperatingHoursSnapshotTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.store.courier_responsibility = Store.COURIER_RESPONSIBILITY_PINMARKET
        self.store.preparation_minutes = 20
        self.store.save(update_fields=["courier_responsibility", "preparation_minutes"])
        for day in range(7):
            StoreWeeklyHours.objects.update_or_create(
                store=self.store,
                day_of_week=day,
                defaults={"status": StoreWeeklyHours.Status.OPEN_24H},
            )
        self.order, self.vendor_order = self.make_order(paid=True)
        self.vendor_order.status = "processing"
        self.vendor_order.save(update_fields=["status"])

    def test_authorization_snapshot_pins_operating_hours_revision(self):
        revision = self.store.operating_hours_revision
        authorization = authorize_vendor_order_fulfillment(
            actor=self.owner,
            vendor_order=self.vendor_order,
            idempotency_key="hours-revision-snapshot-1",
        )
        self.assertEqual(authorization.snapshot["store"]["operating_hours_revision"], revision)

    def test_new_authorization_generation_pins_new_hours_revision(self):
        first = authorize_vendor_order_fulfillment(
            actor=self.owner,
            vendor_order=self.vendor_order,
            idempotency_key="hours-revision-snapshot-2",
        )
        self.store.operating_hours_revision += 1
        self.store.save(update_fields=["operating_hours_revision"])
        revoke_vendor_order_fulfillment_authorization(
            actor=self.owner,
            vendor_order=self.vendor_order,
            generation=first.generation,
            reason="hours revision test",
        )
        second = authorize_vendor_order_fulfillment(
            actor=self.owner,
            vendor_order=self.vendor_order,
            idempotency_key="hours-revision-snapshot-3",
        )
        self.assertEqual(second.snapshot["store"]["operating_hours_revision"], first.snapshot["store"]["operating_hours_revision"] + 1)


class OutboxClaimConcurrencyTests(TransactionTestCase):
    """Competing Outbox workers use independent PostgreSQL connections."""

    def test_two_workers_cannot_claim_the_same_unexpired_event(self):
        import queue
        import threading
        from django.db import close_old_connections, connection
        from orders.outbox import claim_due_outbox_events

        buyer = User.objects.create_user("09120000981", password="pass12345!")
        owner = User.objects.create_user("09120000982", password="pass12345!")
        vendor = Vendor.objects.create(user=owner, name=owner.mobile)
        store = Store.objects.create(
            vendor=vendor,
            name="Outbox concurrency store",
            slug="outbox-concurrency-store",
            neighborhood="test",
            address="test address",
            phone_number="021",
            is_active=True,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            preparation_minutes=20,
        )
        StoreMembership.objects.create(
            store=store, user=owner, role=StoreMembership.Role.OWNER
        )
        product = Product.objects.create(
            store=store, name="Concurrency item", price=1000, stock=5, is_active=True
        )
        order = Order.objects.create(
            user=buyer, first_name="a", last_name="b",
            phone_number="09121234567", address="test", paid=True,
        )
        vendor_order = VendorOrder.objects.create(
            order=order, store=store, status="processing"
        )
        OrderItem.objects.create(
            vendor_order=vendor_order, product=product, price=1000, quantity=1
        )
        for day in range(7):
            StoreWeeklyHours.objects.update_or_create(
                store=store, day_of_week=day,
                defaults={"status": StoreWeeklyHours.Status.OPEN_24H},
            )
        authorization = authorize_vendor_order_fulfillment(
            actor=owner,
            vendor_order=vendor_order,
            idempotency_key="outbox-two-worker-claim-race",
        )
        event = authorization.outbox_events.get(lifecycle_version=1)

        barrier = threading.Barrier(2)
        results = queue.Queue()

        def claim_from_independent_connection(worker_name):
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pid = cursor.fetchone()[0]
                barrier.wait(timeout=15)
                claimed = claim_due_outbox_events(
                    batch_size=1,
                    lease_duration=timedelta(seconds=30),
                    max_attempts=3,
                )
                results.put((worker_name, backend_pid, [str(item.event_id) for item in claimed], None))
            except BaseException as exc:
                results.put((worker_name, None, [], exc))
            finally:
                close_old_connections()

        workers = [
            threading.Thread(target=claim_from_independent_connection, args=("worker-a",)),
            threading.Thread(target=claim_from_independent_connection, args=("worker-b",)),
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=30)

        self.assertTrue(all(not worker.is_alive() for worker in workers))
        outcomes = [results.get(timeout=5) for _ in workers]
        errors = [item[3] for item in outcomes if item[3] is not None]
        self.assertEqual(errors, [])
        self.assertEqual(len({item[1] for item in outcomes}), 2)
        claimed_ids = [event_id for item in outcomes for event_id in item[2]]
        self.assertEqual(claimed_ids, [str(event.event_id)])
        event.refresh_from_db()
        self.assertEqual(event.status, VendorOrderFulfillmentOutboxEvent.Status.LEASED)
        self.assertEqual(event.attempt_count, 1)

    def test_sigkill_during_dispatch_rolls_back_and_lease_can_be_reclaimed(self):
        import multiprocessing
        import os
        import signal
        import time
        from django.db import close_old_connections, connections
        from logistics.integrations.dispatch import dispatch_orders_outbox_event_to_logistics
        from logistics.integrations.consumer import process_orders_fulfillment_inbox_event
        from logistics.integrations.models import OrdersFulfillmentInboxEvent
        from logistics.shipments.models import Shipment
        from orders.outbox import claim_due_outbox_events
        from unittest.mock import patch

        buyer = User.objects.create_user("09120000985", password="pass12345!")
        owner = User.objects.create_user("09120000986", password="pass12345!")
        vendor = Vendor.objects.create(user=owner, name=owner.mobile)
        store = Store.objects.create(
            vendor=vendor, name="SIGKILL recovery store",
            slug="sigkill-recovery-store", neighborhood="test",
            address="test address", phone_number="021", is_active=True,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            preparation_minutes=20,
        )
        StoreMembership.objects.create(
            store=store, user=owner, role=StoreMembership.Role.OWNER
        )
        product = Product.objects.create(
            store=store, name="SIGKILL recovery item", price=1000, stock=5, is_active=True
        )
        order = Order.objects.create(
            user=buyer, first_name="a", last_name="b",
            phone_number="09121234567", address="test", paid=True,
        )
        vendor_order = VendorOrder.objects.create(
            order=order, store=store, status="processing"
        )
        OrderItem.objects.create(
            vendor_order=vendor_order, product=product, price=1000, quantity=1
        )
        for day in range(7):
            StoreWeeklyHours.objects.update_or_create(
                store=store, day_of_week=day,
                defaults={"status": StoreWeeklyHours.Status.OPEN_24H},
            )
        authorization = authorize_vendor_order_fulfillment(
            actor=owner, vendor_order=vendor_order,
            idempotency_key="outbox-sigkill-dispatch-recovery",
        )
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        claim = claim_due_outbox_events(
            batch_size=1, lease_duration=timedelta(seconds=60), max_attempts=3,
        )[0]
        entered_consumer = multiprocessing.get_context("fork").Event()

        # Do not fork with a live Django/PostgreSQL socket in the parent.
        # The child must establish its own database connection; otherwise
        # SIGKILL can close the inherited socket and poison the parent test
        # process connection, causing unrelated later tests to fail.
        connections.close_all()

        def dispatch_in_child(event_id, lease_token, entered):
            connections.close_all()
            close_old_connections()

            def consume_then_wait(**kwargs):
                result = process_orders_fulfillment_inbox_event(**kwargs)
                # Domain writes have occurred inside the adapter transaction,
                # but the adapter has not acknowledged the Outbox yet.
                entered.set()
                time.sleep(120)
                return result

            with patch(
                "logistics.integrations.dispatch.process_orders_fulfillment_inbox_event",
                side_effect=consume_then_wait,
            ):
                dispatch_orders_outbox_event_to_logistics(
                    event_id=event_id, lease_token=lease_token,
                )

        context = multiprocessing.get_context("fork")
        child = context.Process(
            target=dispatch_in_child,
            args=(outbox.event_id, claim.lease_token, entered_consumer),
        )
        child.start()
        try:
            self.assertTrue(
                entered_consumer.wait(timeout=30),
                "child did not reach the in-transaction pause before timeout",
            )
            os.kill(child.pid, signal.SIGKILL)
            child.join(timeout=15)
            self.assertFalse(child.is_alive(), "SIGKILL did not terminate dispatch child")
        finally:
            if child.is_alive():
                os.kill(child.pid, signal.SIGKILL)
                child.join(timeout=15)

        # A killed process cannot commit a partial Inbox/Consumer/Outbox result.
        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.LEASED)
        self.assertEqual(outbox.lease_token, claim.lease_token)
        self.assertFalse(OrdersFulfillmentInboxEvent.objects.filter(
            event_id=outbox.event_id
        ).exists())
        self.assertFalse(Shipment.objects.filter(
            source_authorization_uuid_ref=authorization.reference
        ).exists())

        reclaimed = claim_due_outbox_events(
            batch_size=1,
            lease_duration=timedelta(seconds=60),
            max_attempts=3,
            now=outbox.lease_expires_at,
        )
        self.assertEqual(len(reclaimed), 1)
        self.assertEqual(reclaimed[0].event_id, outbox.event_id)
        self.assertEqual(reclaimed[0].attempt_count, 2)
        self.assertNotEqual(reclaimed[0].lease_token, claim.lease_token)

    def test_concurrent_dispatch_with_same_lease_processes_domain_event_once(self):
        import queue
        import threading
        from unittest.mock import patch
        from django.db import close_old_connections, connection
        from logistics.integrations.dispatch import dispatch_orders_outbox_event_to_logistics
        from logistics.integrations.inbox import receive_orders_fulfillment_event
        from logistics.integrations.models import OrdersFulfillmentInboxEvent
        from logistics.shipments.models import Shipment
        from orders.outbox import claim_due_outbox_events

        buyer = User.objects.create_user("09120000983", password="pass12345!")
        owner = User.objects.create_user("09120000984", password="pass12345!")
        vendor = Vendor.objects.create(user=owner, name=owner.mobile)
        store = Store.objects.create(
            vendor=vendor, name="Same lease dispatch store",
            slug="same-lease-dispatch-store", neighborhood="test",
            address="test address", phone_number="021", is_active=True,
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            preparation_minutes=20,
        )
        StoreMembership.objects.create(
            store=store, user=owner, role=StoreMembership.Role.OWNER
        )
        product = Product.objects.create(
            store=store, name="Same lease item", price=1000, stock=5, is_active=True
        )
        order = Order.objects.create(
            user=buyer, first_name="a", last_name="b",
            phone_number="09121234567", address="test", paid=True,
        )
        vendor_order = VendorOrder.objects.create(
            order=order, store=store, status="processing"
        )
        OrderItem.objects.create(
            vendor_order=vendor_order, product=product, price=1000, quantity=1
        )
        for day in range(7):
            StoreWeeklyHours.objects.update_or_create(
                store=store, day_of_week=day,
                defaults={"status": StoreWeeklyHours.Status.OPEN_24H},
            )
        authorization = authorize_vendor_order_fulfillment(
            actor=owner, vendor_order=vendor_order,
            idempotency_key="outbox-same-lease-dispatch-race",
        )
        outbox = authorization.outbox_events.get(lifecycle_version=1)
        claim = claim_due_outbox_events(
            batch_size=1, lease_duration=timedelta(seconds=60), max_attempts=3,
        )[0]

        barrier = threading.Barrier(2)
        results = queue.Queue()
        original_receive = receive_orders_fulfillment_event

        def synchronized_receive(**kwargs):
            barrier.wait(timeout=15)
            return original_receive(**kwargs)

        def dispatch_from_independent_connection(worker_name):
            close_old_connections()
            backend_pid = None
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pid = cursor.fetchone()[0]
                result = dispatch_orders_outbox_event_to_logistics(
                    event_id=outbox.event_id, lease_token=claim.lease_token,
                )
                results.put((worker_name, backend_pid, "ok", result[2], None))
            except ValidationError as exc:
                results.put((worker_name, backend_pid, "lease_lost_or_already_published", False, exc))
            except BaseException as exc:
                results.put((worker_name, backend_pid, "unexpected_error", False, exc))
            finally:
                close_old_connections()

        with patch(
            "logistics.integrations.dispatch.receive_orders_fulfillment_event",
            side_effect=synchronized_receive,
        ):
            workers = [
                threading.Thread(target=dispatch_from_independent_connection, args=("worker-a",)),
                threading.Thread(target=dispatch_from_independent_connection, args=("worker-b",)),
            ]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(timeout=45)

        self.assertTrue(all(not worker.is_alive() for worker in workers))
        outcomes = [results.get(timeout=5) for _ in workers]
        self.assertEqual(len({item[1] for item in outcomes if item[1] is not None}), 2)
        self.assertEqual(
            sorted(item[2] for item in outcomes),
            ["lease_lost_or_already_published", "ok"],
        )
        self.assertEqual(sum(bool(item[3]) for item in outcomes), 1)

        inbox = OrdersFulfillmentInboxEvent.objects.get(event_id=outbox.event_id)
        self.assertEqual(inbox.status, OrdersFulfillmentInboxEvent.Status.PROCESSED)
        self.assertEqual(inbox.attempt_count, 1)
        self.assertEqual(
            Shipment.objects.filter(
                source_authorization_uuid_ref=authorization.reference
            ).count(),
            1,
        )
        outbox.refresh_from_db()
        self.assertEqual(outbox.status, VendorOrderFulfillmentOutboxEvent.Status.PUBLISHED)
        self.assertEqual(outbox.attempt_count, 1)


class CheckoutStoreLockGraphConcurrencyTests(TransactionTestCase):
    """Real Checkout/Admin/fulfillment paths with observed PostgreSQL blockers.

    TransactionTestCase is required: worker threads use independent database
    connections, so fixtures must be committed and visible outside the test
    thread. TestCase's wrapping transaction makes these races invalid.
    """

    def setUp(self):
        # Reuse CheckoutDeliveryBase's fixture shape without its TestCase
        # transaction wrapper; every row below is committed for worker threads.
        self.buyer = User.objects.create_user('09120000001', password='pass12345!')
        self.other = User.objects.create_user('09120000002', password='pass12345!')
        self.owner = User.objects.create_user('09120000003', password='pass12345!')
        self.vendor = Vendor.objects.create(user=self.owner, name=self.owner.mobile)
        self.store = Store.objects.create(
            vendor=self.vendor, name='تست', slug='test-store', neighborhood='م',
            address='آدرس', phone_number='021', is_active=True,
        )
        StoreMembership.objects.create(
            store=self.store, user=self.owner, role=StoreMembership.Role.OWNER,
        )
        self.product = Product.objects.create(
            store=self.store, name='شیر', price=1000, stock=5, is_active=True
        )
        Store.objects.filter(pk=self.store.pk).update(
            latitude=Decimal('35.700000'), longitude=Decimal('51.340000'),
            delivery_mode='paid', delivery_base_fee=Decimal(10000), delivery_fee_per_km=Decimal(2000),
            delivery_radius_km=Decimal('5.0'),
        )
        from accounts.models import UserAddress
        self.home = UserAddress.objects.create(
            user=self.buyer, title='منزل', full_name='سارا احمدی', phone_number='09120001111',
            province='تهران', city='تهران', address='خیابان آزادی پلاک ۵',
            latitude='35.728800', longitude='51.340000', is_default=True,
        )
        self.expected_fee = round_up(Decimal(10000) + Decimal(2000) * Decimal(str(round(DIST, 2))))
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 1})

        import os
        self._lock_graph_records_dir = os.environ.get("LOG_918_RECORDS_DIR")
        self._lock_graph_record = {
            "test_label": self.id(),
            "status": "INCONCLUSIVE",
            "transaction_roles": [],
            "backend_pids": {},
            "isolation": {},
            "expected_blocker_pid": None,
            "observed_blocking_pids": [],
            "wait_event_type": None,
            "wait_event": None,
            "waiting_query": None,
            "sqlstate": None,
            "timestamps": {},
            "outcomes": {},
            "invariants": {},
        }

    def tearDown(self):
        import json
        import os
        if self._lock_graph_records_dir:
            os.makedirs(self._lock_graph_records_dir, exist_ok=True)
            filename = self._lock_graph_record["test_label"].rsplit(".", 1)[-1] + ".json"
            path = os.path.join(self._lock_graph_records_dir, filename)
            with open(path, "w", encoding="utf-8") as stream:
                json.dump(self._lock_graph_record, stream, ensure_ascii=False, sort_keys=True, indent=2)
        super().tearDown()

    def _wait_for_worker_event(self, event, worker, errors, message):
        if event.wait(10):
            return
        worker.join(1)
        details = [
            {"type": exc.__class__.__name__, "message": str(exc)}
            for exc in errors
        ]
        self.fail(
            f"{message}; worker_alive={worker.is_alive()}; "
            f"worker_errors={details!r}"
        )

    def _wait_for_blocker(self, waiting_pid, holder_pid):
        import time
        deadline = time.monotonic() + 12
        last = None
        while time.monotonic() < deadline:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT pg_blocking_pids(%s),
                           wait_event_type, wait_event, query, application_name
                    FROM pg_stat_activity WHERE pid = %s
                    """,
                    [waiting_pid, waiting_pid],
                )
                last = cursor.fetchone()
            if last and holder_pid in (last[0] or []):
                self._lock_graph_record["observed_blocking_pids"] = list(last[0] or [])
                self._lock_graph_record["wait_event_type"] = last[1]
                self._lock_graph_record["wait_event"] = last[2]
                self._lock_graph_record["waiting_query"] = last[3]
                self._lock_graph_record["waiting_application_name"] = last[4]
                self._lock_graph_record["timestamps"]["waiter_observed"] = timezone.now().isoformat()
                self.assertNotEqual(waiting_pid, holder_pid)
                self.assertEqual(list(last[0] or []), [holder_pid])
                self.assertEqual(last[1], "Lock")
                return
            time.sleep(0.05)
        self.fail(f"PostgreSQL blocker was not observed; waiting_pid={waiting_pid}, holder_pid={holder_pid}, last={last!r}")

    def _assert_threads_finished(self, threads, errors):
        for thread in threads:
            thread.join(18)
            self.assertFalse(thread.is_alive(), f"worker did not finish: {thread.name}")
        if errors:
            captured = []
            for exc in errors:
                cause = getattr(exc, "__cause__", None)
                sqlstate = (
                    getattr(cause, "sqlstate", None)
                    or getattr(cause, "pgcode", None)
                    or getattr(exc, "sqlstate", None)
                )
                if sqlstate:
                    self._lock_graph_record["sqlstate"] = sqlstate
                captured.append({"type": exc.__class__.__name__, "sqlstate": sqlstate, "message": str(exc)})
            self._lock_graph_record["unexpected_errors"] = captured
        self.assertFalse(errors, errors)

    def _admin_delete(self, store):
        from django.contrib import admin
        from stores.admin import StoreAdmin
        model_admin = admin.site._registry[Store]
        self.assertIsInstance(model_admin, StoreAdmin)
        model_admin.delete_model(None, store)

    def make_order(self, user=None, qty=1, paid=False):
        """Mirror BaseCase.make_order without inheriting TestCase's transaction wrapper."""
        order = Order.objects.create(
            user=user or self.buyer, first_name='a', last_name='b',
            phone_number='09121234567', address='x', paid=paid,
        )
        vendor_order = VendorOrder.objects.create(
            order=order, store=self.store, status='pending',
        )
        OrderItem.objects.create(
            vendor_order=vendor_order, product=self.product, price=1000, quantity=qty,
        )
        return order, vendor_order

    def _prepare_authorization(self):
        order, vendor_order = self.make_order(paid=True)
        Store.objects.filter(pk=self.store.pk).update(
            courier_responsibility=Store.COURIER_RESPONSIBILITY_PINMARKET,
            preparation_minutes=20,
        )
        for day in range(7):
            StoreWeeklyHours.objects.update_or_create(
                store=self.store,
                day_of_week=day,
                defaults={"status": StoreWeeklyHours.Status.OPEN_24H},
            )
        changed, message = vendor_order.change_status("processing", by=self.owner)
        self.assertTrue(changed, message)
        vendor_order.refresh_from_db()
        return order, vendor_order

    def test_real_checkout_store_lock_then_store_admin_delete_waits_and_is_rejected(self):
        import threading
        from unittest.mock import patch
        from django.db import close_old_connections
        from stores.lifecycle import lock_stores_for_vendor_order_creation

        acquired, release, waiter_started = threading.Event(), threading.Event(), threading.Event()
        holder_pid, waiter_pid, results, errors = {}, {}, [], []
        real_lock = lock_stores_for_vendor_order_creation

        def checkout_lock_hook(**kwargs):
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                holder_pid["pid"], isolation = cursor.fetchone()
            self._lock_graph_record["backend_pids"]["checkout"] = holder_pid["pid"]
            self._lock_graph_record["isolation"]["checkout"] = isolation
            self.assertEqual(isolation, "read committed")
            locked = real_lock(**kwargs)
            self._lock_graph_record["timestamps"]["checkout_store_lock_acquired"] = timezone.now().isoformat()
            acquired.set()
            if not release.wait(12):
                raise RuntimeError("checkout holder release timeout")
            return locked

        def checkout_holder():
            close_old_connections()
            try:
                from django.test import Client
                client = Client()
                client.cookies = self.client.cookies.copy()
                with patch("orders.views.lock_stores_for_vendor_order_creation", side_effect=checkout_lock_hook):
                    response = client.post(reverse("orders:order_create"), {"saved_address": self.home.pk})
                results.append(("checkout", response.status_code))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        def admin_waiter():
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                    waiter_pid["pid"], isolation = cursor.fetchone()
                self._lock_graph_record["backend_pids"]["store_admin"] = waiter_pid["pid"]
                self._lock_graph_record["isolation"]["store_admin"] = isolation
                self.assertEqual(isolation, "read committed")
                waiter_started.set()
                store = Store.objects.get(pk=self.store.pk)
                try:
                    self._admin_delete(store)
                    results.append(("admin", "deleted"))
                except ValidationError:
                    results.append(("admin", "history_rejected"))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        holder = threading.Thread(target=checkout_holder, name="log918-checkout-holder", daemon=True)
        waiter = threading.Thread(target=admin_waiter, name="log918-admin-waiter", daemon=True)
        try:
            holder.start()
            self._wait_for_worker_event(acquired, holder, errors, "real Checkout did not acquire Store lock")
            waiter.start()
            self._wait_for_worker_event(waiter_started, waiter, errors, "StoreAdmin waiter did not start")
            self._lock_graph_record["expected_blocker_pid"] = holder_pid["pid"]
            self._wait_for_blocker(waiter_pid["pid"], holder_pid["pid"])
        finally:
            self._lock_graph_record["timestamps"]["barrier_release"] = timezone.now().isoformat()
            release.set()
        self._assert_threads_finished([holder, waiter], errors)
        self._lock_graph_record["timestamps"]["transactions_completed"] = timezone.now().isoformat()
        self.assertIn(("checkout", 302), results)
        self.assertIn(("admin", "history_rejected"), results)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(VendorOrder.objects.filter(store=self.store).count(), 1)
        self.assertTrue(Store.objects.filter(pk=self.store.pk).exists())
        self._lock_graph_record["status"] = "PASS"
        self._lock_graph_record["transaction_roles"] = ["real_checkout", "store_admin_delete"]
        self._lock_graph_record["outcomes"] = dict(results)
        self._lock_graph_record["invariants"] = {"one_order": True, "one_vendor_order": True, "store_retained": True}

    def test_store_admin_delete_lock_then_real_checkout_waits_and_fails_closed(self):
        import threading
        from unittest.mock import patch
        from django.db import close_old_connections
        from stores.lifecycle import lock_stores_for_vendor_order_creation

        acquired, release, waiter_started = threading.Event(), threading.Event(), threading.Event()
        holder_pid, waiter_pid, results, errors = {}, {}, [], []
        real_lock = lock_stores_for_vendor_order_creation

        def admin_holder():
            close_old_connections()
            try:
                with transaction.atomic():
                    store = Store.objects.select_for_update().get(pk=self.store.pk)
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                        holder_pid["pid"], isolation = cursor.fetchone()
                    self._lock_graph_record["backend_pids"]["store_admin"] = holder_pid["pid"]
                    self._lock_graph_record["isolation"]["store_admin"] = isolation
                    self.assertEqual(isolation, "read committed")
                    self._lock_graph_record["timestamps"]["admin_store_lock_acquired"] = timezone.now().isoformat()
                    acquired.set()
                    if not release.wait(12):
                        raise RuntimeError("admin holder release timeout")
                    self._admin_delete(store)
                results.append(("admin", "deleted"))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        def checkout_lock_hook(**kwargs):
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                waiter_pid["pid"], isolation = cursor.fetchone()
            self._lock_graph_record["backend_pids"]["checkout"] = waiter_pid["pid"]
            self._lock_graph_record["isolation"]["checkout"] = isolation
            self.assertEqual(isolation, "read committed")
            waiter_started.set()
            return real_lock(**kwargs)

        def checkout_waiter():
            close_old_connections()
            try:
                from django.test import Client
                client = Client()
                client.cookies = self.client.cookies.copy()
                with patch("orders.views.lock_stores_for_vendor_order_creation", side_effect=checkout_lock_hook):
                    response = client.post(reverse("orders:order_create"), {"saved_address": self.home.pk})
                results.append(("checkout", response.status_code))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        holder = threading.Thread(target=admin_holder, name="log918-admin-holder", daemon=True)
        waiter = threading.Thread(target=checkout_waiter, name="log918-checkout-waiter", daemon=True)
        try:
            holder.start()
            self._wait_for_worker_event(acquired, holder, errors, "StoreAdmin scheduler did not acquire Store lock")
            waiter.start()
            self._wait_for_worker_event(waiter_started, waiter, errors, "real Checkout did not enter Store lock helper")
            self._lock_graph_record["expected_blocker_pid"] = holder_pid["pid"]
            self._wait_for_blocker(waiter_pid["pid"], holder_pid["pid"])
        finally:
            self._lock_graph_record["timestamps"]["barrier_release"] = timezone.now().isoformat()
            release.set()
        self._assert_threads_finished([holder, waiter], errors)
        self._lock_graph_record["timestamps"]["transactions_completed"] = timezone.now().isoformat()
        self.assertIn(("admin", "deleted"), results)
        self.assertIn(("checkout", 200), results)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(VendorOrder.objects.count(), 0)
        self.assertFalse(Store.objects.filter(pk=self.store.pk).exists())
        self._lock_graph_record["status"] = "PASS"
        self._lock_graph_record["transaction_roles"] = ["store_admin_delete", "real_checkout"]
        self._lock_graph_record["outcomes"] = dict(results)
        self._lock_graph_record["invariants"] = {"store_deleted": True, "no_order": True, "no_vendor_order": True}

    def test_real_checkout_store_lock_then_order_first_authorization_waits(self):
        import threading
        from unittest.mock import patch
        from django.db import close_old_connections
        from stores.lifecycle import lock_stores_for_vendor_order_creation

        _, existing_vo = self._prepare_authorization()
        acquired, release, waiter_started = threading.Event(), threading.Event(), threading.Event()
        holder_pid, waiter_pid, results, errors = {}, {}, [], []
        real_lock = lock_stores_for_vendor_order_creation

        def checkout_lock_hook(**kwargs):
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                holder_pid["pid"], isolation = cursor.fetchone()
            self._lock_graph_record["backend_pids"]["checkout"] = holder_pid["pid"]
            self._lock_graph_record["isolation"]["checkout"] = isolation
            self.assertEqual(isolation, "read committed")
            locked = real_lock(**kwargs)
            self._lock_graph_record["timestamps"]["checkout_store_lock_acquired"] = timezone.now().isoformat()
            acquired.set()
            if not release.wait(12):
                raise RuntimeError("checkout holder release timeout")
            return locked

        def checkout_holder():
            close_old_connections()
            try:
                from django.test import Client
                client = Client()
                client.cookies = self.client.cookies.copy()
                with patch("orders.views.lock_stores_for_vendor_order_creation", side_effect=checkout_lock_hook):
                    response = client.post(reverse("orders:order_create"), {"saved_address": self.home.pk})
                results.append(("checkout", response.status_code))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        def authorization_waiter():
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                    waiter_pid["pid"], isolation = cursor.fetchone()
                self._lock_graph_record["backend_pids"]["authorization"] = waiter_pid["pid"]
                self._lock_graph_record["isolation"]["authorization"] = isolation
                self.assertEqual(isolation, "read committed")
                waiter_started.set()
                authorization = authorize_vendor_order_fulfillment(
                    actor=self.owner, vendor_order=existing_vo,
                    idempotency_key=f"log918-waiter-{uuid.uuid4()}",
                )
                results.append(("authorization", str(authorization.status)))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        holder = threading.Thread(target=checkout_holder, name="log918-checkout-holder", daemon=True)
        waiter = threading.Thread(target=authorization_waiter, name="log918-authorization-waiter", daemon=True)
        try:
            holder.start()
            self._wait_for_worker_event(acquired, holder, errors, "real Checkout did not acquire Store lock")
            waiter.start()
            self._wait_for_worker_event(waiter_started, waiter, errors, "authorization service did not start")
            self._lock_graph_record["expected_blocker_pid"] = holder_pid["pid"]
            self._wait_for_blocker(waiter_pid["pid"], holder_pid["pid"])
        finally:
            self._lock_graph_record["timestamps"]["barrier_release"] = timezone.now().isoformat()
            release.set()
        self._assert_threads_finished([holder, waiter], errors)
        self._lock_graph_record["timestamps"]["transactions_completed"] = timezone.now().isoformat()
        self.assertIn(("checkout", 302), results)
        self.assertIn(("authorization", VendorOrderFulfillmentAuthorization.Status.ACTIVE), results)
        self.assertEqual(Order.objects.count(), 2)
        self.assertEqual(VendorOrder.objects.filter(store=self.store).count(), 2)
        self.assertEqual(VendorOrderFulfillmentAuthorization.objects.filter(vendor_order=existing_vo, status="ACTIVE").count(), 1)
        self._lock_graph_record["status"] = "PASS"
        self._lock_graph_record["transaction_roles"] = ["real_checkout", "real_order_first_authorization"]
        self._lock_graph_record["outcomes"] = dict(results)
        self._lock_graph_record["invariants"] = {"new_checkout_order": True, "one_active_existing_authorization": True}

    def test_order_first_authorization_lock_then_real_checkout_waits(self):
        import threading
        from unittest.mock import patch
        from django.db import close_old_connections
        from django.db.models.query import QuerySet

        _, existing_vo = self._prepare_authorization()
        acquired, release, waiter_started = threading.Event(), threading.Event(), threading.Event()
        holder_pid, waiter_pid, results, errors = {}, {}, [], []
        original_get = QuerySet.get

        def observed_get(queryset, *args, **kwargs):
            value = original_get(queryset, *args, **kwargs)
            if (
                threading.current_thread().name == "log918-authorization-holder"
                and queryset.model is Store
                and queryset.query.select_for_update
            ):
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                    holder_pid["pid"], isolation = cursor.fetchone()
                self._lock_graph_record["backend_pids"]["authorization"] = holder_pid["pid"]
                self._lock_graph_record["isolation"]["authorization"] = isolation
                self.assertEqual(isolation, "read committed")
                self._lock_graph_record["timestamps"]["authorization_store_lock_acquired"] = timezone.now().isoformat()
                acquired.set()
                if not release.wait(12):
                    raise RuntimeError("authorization holder release timeout")
            return value

        def authorization_holder():
            close_old_connections()
            try:
                with patch.object(QuerySet, "get", new=observed_get):
                    authorization = authorize_vendor_order_fulfillment(
                        actor=self.owner, vendor_order=existing_vo,
                        idempotency_key=f"log918-holder-{uuid.uuid4()}",
                    )
                results.append(("authorization", str(authorization.status)))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        def checkout_lock_hook(**kwargs):
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                waiter_pid["pid"], isolation = cursor.fetchone()
            self._lock_graph_record["backend_pids"]["checkout"] = waiter_pid["pid"]
            self._lock_graph_record["isolation"]["checkout"] = isolation
            self.assertEqual(isolation, "read committed")
            waiter_started.set()
            from stores.lifecycle import lock_stores_for_vendor_order_creation
            return lock_stores_for_vendor_order_creation(**kwargs)

        def checkout_waiter():
            close_old_connections()
            try:
                from django.test import Client
                client = Client()
                client.cookies = self.client.cookies.copy()
                with patch("orders.views.lock_stores_for_vendor_order_creation", side_effect=checkout_lock_hook):
                    response = client.post(reverse("orders:order_create"), {"saved_address": self.home.pk})
                results.append(("checkout", response.status_code))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        holder = threading.Thread(target=authorization_holder, name="log918-authorization-holder", daemon=True)
        waiter = threading.Thread(target=checkout_waiter, name="log918-checkout-waiter", daemon=True)
        try:
            holder.start()
            self._wait_for_worker_event(acquired, holder, errors, "real authorization service did not lock Store")
            waiter.start()
            self._wait_for_worker_event(waiter_started, waiter, errors, "real Checkout did not enter Store lock helper")
            self._lock_graph_record["expected_blocker_pid"] = holder_pid["pid"]
            self._wait_for_blocker(waiter_pid["pid"], holder_pid["pid"])
        finally:
            self._lock_graph_record["timestamps"]["barrier_release"] = timezone.now().isoformat()
            release.set()
        self._assert_threads_finished([holder, waiter], errors)
        self._lock_graph_record["timestamps"]["transactions_completed"] = timezone.now().isoformat()
        self.assertIn(("authorization", VendorOrderFulfillmentAuthorization.Status.ACTIVE), results)
        self.assertIn(("checkout", 302), results)
        self.assertEqual(Order.objects.count(), 2)
        self.assertEqual(VendorOrder.objects.filter(store=self.store).count(), 2)
        self.assertEqual(VendorOrderFulfillmentAuthorization.objects.filter(vendor_order=existing_vo, status="ACTIVE").count(), 1)
        self._lock_graph_record["status"] = "PASS"
        self._lock_graph_record["transaction_roles"] = ["real_order_first_authorization", "real_checkout"]
        self._lock_graph_record["outcomes"] = dict(results)
        self._lock_graph_record["invariants"] = {"new_checkout_order": True, "one_active_existing_authorization": True}
