from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, transaction, DatabaseError
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from stores.lifecycle import change_store_lifecycle, delete_stores, lock_stores_for_vendor_order_creation
from stores.models import Product, Store, StoreLifecycleEvent, Vendor
from orders.models import Order, VendorOrder


User = get_user_model()


class StoreLifecycleTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("09121110001", password="pass12345!")
        self.vendor = Vendor.objects.create(user=self.owner, name="Lifecycle vendor")
        self.store = Store.objects.create(
            vendor=self.vendor, name="Lifecycle store", slug="lifecycle-store",
            neighborhood="test", address="test", phone_number="021", is_active=True,
        )
        self.operator = User.objects.create_user("09121110002", password="pass12345!")
        self.operator.user_permissions.add(
            Permission.objects.get(content_type__app_label="stores", codename="manage_store_lifecycle"),
            Permission.objects.get(content_type__app_label="stores", codename="reactivate_retired_store"),
        )

    def test_database_rejects_unknown_lifecycle_status(self):
        with self.assertRaises(Exception):
            with transaction.atomic():
                Store.objects.filter(pk=self.store.pk).update(lifecycle_status="INVALID")
        self.store.refresh_from_db()
        self.assertEqual(self.store.lifecycle_status, Store.LifecycleStatus.ACTIVE)

    def test_legacy_approval_flag_is_independent_from_lifecycle(self):
        legacy = Store.objects.create(
            vendor=self.vendor, name="Legacy pending", slug="legacy-pending",
            neighborhood="test", address="test", phone_number="021", is_active=False,
        )
        self.assertEqual(legacy.lifecycle_status, Store.LifecycleStatus.ACTIVE)
        self.assertFalse(legacy.is_active)

    def test_suspended_store_is_hidden_from_public_pages_cart_and_checkout(self):
        product = Product.objects.create(
            store=self.store, name="Lifecycle product", price=1000, stock=5, is_active=True,
        )
        change_store_lifecycle(
            actor=self.operator, store_id=self.store.pk,
            new_status=Store.LifecycleStatus.SUSPENDED, reason="تعلیق آزمایشی",
        )

        listing = self.client.get(reverse("stores:store_list"))
        self.assertNotIn(self.store.pk, [store.pk for store in listing.context["stores"]])
        self.assertEqual(
            self.client.get(reverse("stores:store_detail", args=[self.store.slug])).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse("stores:product_detail", args=[product.pk])).status_code,
            404,
        )
        product.refresh_from_db()
        from cart.cart import get_product_problem
        self.assertIsNotNone(get_product_problem(product, 1))
        with self.assertRaises(ValidationError):
            lock_stores_for_vendor_order_creation(store_ids=[self.store.pk])

    def test_transition_writes_attributed_event_without_mobile_snapshot(self):
        store, event = change_store_lifecycle(
            actor=self.operator, store_id=self.store.pk,
            new_status=Store.LifecycleStatus.SUSPENDED, reason="بررسی مدارک",
        )
        self.assertEqual(store.lifecycle_status, Store.LifecycleStatus.SUSPENDED)
        self.assertTrue(store.is_active)
        self.assertEqual(event.previous_status, Store.LifecycleStatus.ACTIVE)
        self.assertEqual(event.new_status, Store.LifecycleStatus.SUSPENDED)
        self.assertEqual(event.actor_label_snapshot, "کاربر")
        self.assertEqual(event.actor_pk_snapshot, str(self.operator.pk))
        self.assertNotIn(self.operator.mobile, event.actor_label_snapshot)

    def test_retired_reactivation_requires_special_permission_and_reason(self):
        change_store_lifecycle(
            actor=self.operator, store_id=self.store.pk,
            new_status=Store.LifecycleStatus.RETIRED, reason="پایان فعالیت",
        )
        restricted = User.objects.create_user("09121110003", password="pass12345!")
        restricted.user_permissions.add(
            Permission.objects.get(content_type__app_label="stores", codename="manage_store_lifecycle")
        )
        with self.assertRaises(PermissionDenied):
            change_store_lifecycle(
                actor=restricted, store_id=self.store.pk,
                new_status=Store.LifecycleStatus.ACTIVE, reason="بازگشت",
            )
        with self.assertRaises(ValidationError):
            change_store_lifecycle(
                actor=self.operator, store_id=self.store.pk,
                new_status=Store.LifecycleStatus.ACTIVE, reason=" ",
            )
        store, event = change_store_lifecycle(
            actor=self.operator, store_id=self.store.pk,
            new_status=Store.LifecycleStatus.ACTIVE, reason="بازگشت استثنایی",
        )
        self.assertEqual(store.lifecycle_status, Store.LifecycleStatus.ACTIVE)
        self.assertEqual(event.previous_status, Store.LifecycleStatus.RETIRED)

    def test_event_ordinary_orm_mutations_are_blocked(self):
        _, event = change_store_lifecycle(
            actor=self.operator, store_id=self.store.pk,
            new_status=Store.LifecycleStatus.SUSPENDED, reason="توقف",
        )
        with self.assertRaises(ValidationError):
            StoreLifecycleEvent.objects.filter(pk=event.pk).update(reason="tampered")
        with self.assertRaises(ValidationError):
            StoreLifecycleEvent.objects.bulk_create([])
        with self.assertRaises(ValidationError):
            event.save()
        with self.assertRaises(ValidationError):
            event.delete()

    def test_postgres_trigger_rejects_fact_mutation_and_allows_fk_nulling(self):
        if connection.vendor != "postgresql":
            self.skipTest("PostgreSQL trigger contract")
        _, event = change_store_lifecycle(
            actor=self.operator, store_id=self.store.pk,
            new_status=Store.LifecycleStatus.SUSPENDED, reason="trigger check",
        )
        with self.assertRaises(Exception):
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE public.stores_storelifecycleevent SET reason = %s WHERE id = %s",
                        ["tampered", event.pk],
                    )
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE public.stores_storelifecycleevent SET store_id = NULL WHERE id = %s",
                [event.pk],
            )
        event.refresh_from_db()
        self.assertIsNone(event.store_id)

    def test_store_and_actor_deletion_preserve_event_snapshots(self):
        _, event = change_store_lifecycle(
            actor=self.operator, store_id=self.store.pk,
            new_status=Store.LifecycleStatus.SUSPENDED, reason="retain",
        )
        delete_stores(store_ids=[self.store.pk])
        event.refresh_from_db()
        self.assertIsNone(event.store_id)
        self.assertEqual(event.store_pk_snapshot, str(self.store.pk))
        operator_id = self.operator.pk
        self.operator.delete()
        event.refresh_from_db()
        self.assertIsNone(event.actor_id)
        self.assertEqual(event.actor_pk_snapshot, str(operator_id))

    def test_delete_is_blocked_for_any_vendor_order_and_is_all_or_nothing(self):
        second = Store.objects.create(
            vendor=self.vendor, name="Second", slug="second-store",
            neighborhood="test", address="test", phone_number="021",
        )
        order = Order.objects.create(
            user=self.owner, first_name="a", last_name="b",
            phone_number="09120000000", address="test", paid=False,
        )
        VendorOrder.objects.create(order=order, store=second, status="pending")
        with self.assertRaises(ValidationError):
            delete_stores(store_ids=[self.store.pk, second.pk])
        self.assertTrue(Store.objects.filter(pk=self.store.pk).exists())
        self.assertTrue(Store.objects.filter(pk=second.pk).exists())


class StoreOrderDeleteRaceTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.owner = User.objects.create_user("09122220001", password="pass12345!")
        self.vendor = Vendor.objects.create(user=self.owner, name="Race vendor")
        self.store = Store.objects.create(
            vendor=self.vendor, name="Race store", slug="race-store",
            neighborhood="test", address="test", phone_number="021", is_active=True,
        )
        self.order = Order.objects.create(
            user=self.owner, first_name="a", last_name="b",
            phone_number="09120000000", address="test", paid=False,
        )

    def test_repeatable_read_stale_delete_fails_closed_after_store_row_version_bump(self):
        import threading
        from django.db import close_old_connections
        from stores.lifecycle import lock_stores_for_vendor_order_creation

        snapshot_ready = threading.Event()
        writer_committed = threading.Event()
        delete_result = []
        thread_errors = []

        def stale_deleter():
            close_old_connections()
            try:
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
                    Store.objects.get(pk=self.store.pk)  # establish the old transaction snapshot
                    snapshot_ready.set()
                    if not writer_committed.wait(10):
                        raise RuntimeError("writer did not commit")
                    try:
                        delete_stores(store_ids=[self.store.pk])
                        delete_result.append("deleted")
                    except DatabaseError as exc:
                        cause = getattr(exc, "__cause__", None)
                        delete_result.append(
                            getattr(cause, "sqlstate", None)
                            or getattr(cause, "pgcode", None)
                            or exc.__class__.__name__
                        )
            except Exception as exc:
                thread_errors.append(exc)
            finally:
                close_old_connections()

        def writer():
            close_old_connections()
            try:
                if not snapshot_ready.wait(10):
                    raise RuntimeError("stale transaction did not establish its snapshot")
                with transaction.atomic():
                    stores = lock_stores_for_vendor_order_creation(store_ids=[self.store.pk])
                    order = Order.objects.get(pk=self.order.pk)
                    VendorOrder.objects.create(
                        order=order, store=stores[self.store.pk], status="pending",
                    )
                writer_committed.set()
            except Exception as exc:
                thread_errors.append(exc)
                writer_committed.set()
            finally:
                close_old_connections()

        stale_thread = threading.Thread(target=stale_deleter, daemon=True)
        writer_thread = threading.Thread(target=writer, daemon=True)
        stale_thread.start()
        writer_thread.start()
        stale_thread.join(20)
        writer_thread.join(20)
        self.assertFalse(stale_thread.is_alive())
        self.assertFalse(writer_thread.is_alive())
        self.assertFalse(thread_errors, thread_errors)
        self.assertEqual(delete_result, ["40001"])
        self.assertTrue(Store.objects.filter(pk=self.store.pk).exists())
        self.assertTrue(VendorOrder.objects.filter(store_id=self.store.pk).exists())

    def test_order_writer_serializes_before_delete_history_check(self):
        import threading
        from django.db import close_old_connections
        from stores.lifecycle import lock_stores_for_vendor_order_creation

        locked = threading.Event()
        release = threading.Event()
        deleted_result = []
        writer_error = []

        def writer():
            close_old_connections()
            try:
                with transaction.atomic():
                    stores = lock_stores_for_vendor_order_creation(store_ids=[self.store.pk])
                    locked.set()
                    if not release.wait(10):
                        raise RuntimeError("test release timeout")
                    order = Order.objects.get(pk=self.order.pk)
                    VendorOrder.objects.create(order=order, store=stores[self.store.pk], status="pending")
            except Exception as exc:
                writer_error.append(exc)
            finally:
                close_old_connections()

        def deleter():
            close_old_connections()
            try:
                try:
                    delete_stores(store_ids=[self.store.pk])
                    deleted_result.append("deleted")
                except ValidationError:
                    deleted_result.append("blocked")
            finally:
                close_old_connections()

        writer_thread = threading.Thread(target=writer, daemon=True)
        writer_thread.start()
        self.assertTrue(locked.wait(10), "writer did not acquire Store lock")
        delete_thread = threading.Thread(target=deleter, daemon=True)
        delete_thread.start()
        release.set()
        writer_thread.join(15)
        delete_thread.join(15)
        self.assertFalse(writer_thread.is_alive())
        self.assertFalse(delete_thread.is_alive())
        self.assertFalse(writer_error, writer_error)
        self.assertEqual(deleted_result, ["blocked"])
        self.assertTrue(Store.objects.filter(pk=self.store.pk).exists())
        self.assertTrue(VendorOrder.objects.filter(store_id=self.store.pk).exists())



class StoreLifecycleRuntimeRoleTests(TransactionTestCase):
    """Exercise the actual column-grant + trigger boundary using a separate login."""

    role_name = "pinmarket_runtime_ci"
    role_password = "ci-runtime-only"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if connection.vendor != "postgresql":
            raise RuntimeError("This privilege test requires PostgreSQL")
        with connection.cursor() as cursor:
            cursor.execute(f"DROP ROLE IF EXISTS {cls.role_name}")
            cursor.execute(
                f"CREATE ROLE {cls.role_name} LOGIN PASSWORD '{cls.role_password}'"
            )
            cursor.execute(
                f"REVOKE ALL ON TABLE public.stores_storelifecycleevent FROM {cls.role_name}"
            )
            cursor.execute(
                f"GRANT SELECT, INSERT ON TABLE public.stores_storelifecycleevent TO {cls.role_name}"
            )
            cursor.execute(
                f"GRANT UPDATE (store_id, actor_id) ON TABLE public.stores_storelifecycleevent TO {cls.role_name}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON SEQUENCE public.stores_storelifecycleevent_id_seq TO {cls.role_name}"
            )

    @classmethod
    def tearDownClass(cls):
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"REVOKE ALL ON TABLE public.stores_storelifecycleevent FROM {cls.role_name}"
                )
                cursor.execute(
                    f"REVOKE ALL ON SEQUENCE public.stores_storelifecycleevent_id_seq FROM {cls.role_name}"
                )
                cursor.execute(f"DROP ROLE IF EXISTS {cls.role_name}")
        finally:
            super().tearDownClass()

    def setUp(self):
        owner = User.objects.create_user("09123330001", password="pass12345!")
        vendor = Vendor.objects.create(user=owner, name="Runtime role vendor")
        self.store = Store.objects.create(
            vendor=vendor, name="Runtime role store", slug="runtime-role-store",
            neighborhood="test", address="test", phone_number="021",
        )
        self.other_store = Store.objects.create(
            vendor=vendor, name="Other runtime store", slug="other-runtime-store",
            neighborhood="test", address="test", phone_number="021",
        )
        self.actor = User.objects.create_user("09123330002", password="pass12345!")

    def test_runtime_role_can_insert_and_null_live_fks_but_cannot_mutate_facts(self):
        db = connection.Database.connect(
            dbname=connection.settings_dict["NAME"],
            user=self.role_name,
            password=self.role_password,
            host=connection.settings_dict["HOST"],
            port=connection.settings_dict["PORT"],
            options="-c search_path=public",
        )
        try:
            with db.transaction():
                with db.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO public.stores_storelifecycleevent
                            (store_id, store_pk_snapshot, store_name_snapshot, store_slug_snapshot,
                             previous_status, new_status, actor_id, actor_pk_snapshot,
                             actor_label_snapshot, reason, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                        RETURNING id
                        """,
                        [
                            self.store.pk, str(self.store.pk), self.store.name, self.store.slug,
                            "ACTIVE", "SUSPENDED", self.actor.pk, str(self.actor.pk),
                            "کاربر", "runtime privilege proof",
                        ],
                    )
                    event_id = cursor.fetchone()[0]

            denied_statements = [
                ("UPDATE public.stores_storelifecycleevent SET reason = 'tampered' WHERE id = %s", [event_id]),
                ("UPDATE public.stores_storelifecycleevent SET store_id = %s WHERE id = %s", [self.other_store.pk, event_id]),
                ("DELETE FROM public.stores_storelifecycleevent WHERE id = %s", [event_id]),
                ("TRUNCATE public.stores_storelifecycleevent", []),
                ("ALTER TABLE public.stores_storelifecycleevent ADD COLUMN forbidden integer", []),
                ("SET ROLE postgres", []),
            ]
            for statement, params in denied_statements:
                with self.subTest(statement=statement):
                    with self.assertRaises(Exception):
                        with db.transaction():
                            with db.cursor() as cursor:
                                cursor.execute(statement, params)

            with db.transaction():
                with db.cursor() as cursor:
                    cursor.execute(
                        "UPDATE public.stores_storelifecycleevent SET store_id = NULL, actor_id = NULL WHERE id = %s",
                        [event_id],
                    )
                    cursor.execute(
                        "SELECT store_id, actor_id, store_pk_snapshot, actor_pk_snapshot "
                        "FROM public.stores_storelifecycleevent WHERE id = %s",
                        [event_id],
                    )
                    store_id, actor_id, store_snapshot, actor_snapshot = cursor.fetchone()
            self.assertIsNone(store_id)
            self.assertIsNone(actor_id)
            self.assertEqual(store_snapshot, str(self.store.pk))
            self.assertEqual(actor_snapshot, str(self.actor.pk))
        finally:
            db.close()
