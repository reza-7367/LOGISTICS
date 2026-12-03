"""Focused migration proof for the Orders → Logistics stable authorization identity."""

import importlib
import uuid

from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from orders.models import Order, VendorOrder
from stores.models import Store, Vendor


class AuthorizationReferenceMigrationTests(TransactionTestCase):
    """Prove populated-data backfill and the explicitly destructive pre-publication rollback."""

    migrate_from = [
        ("orders", "0006_vendororderfulfillmentauthorization"),
        ("logistics", "0006_logistics_operations_membership"),
    ]
    migrate_to = [
        ("orders", "0007_authorization_reference_and_outbox"),
        ("logistics", "0007_shipment_authorization_uuid"),
    ]

    def setUp(self):
        super().setUp()
        self.addCleanup(self.restore_latest_migrations)

        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_from)
        old_apps = executor.loader.project_state(self.migrate_from).apps
        LegacyAuthorization = old_apps.get_model(
            "orders", "VendorOrderFulfillmentAuthorization"
        )
        LegacyShipment = old_apps.get_model("logistics", "Shipment")

        User = get_user_model()
        owner = User.objects.create_user(
            "09129999001", password="migration-test-password"
        )
        buyer = User.objects.create_user(
            "09129999002", password="migration-test-password"
        )
        vendor = Vendor.objects.create(user=owner, name=owner.mobile)
        store = Store.objects.create(
            vendor=vendor,
            name="Migration proof store",
            slug="migration-proof-store",
            neighborhood="test",
            address="test address",
            phone_number="021",
            is_active=True,
        )

        self.authorization_ids = []
        self.shipment_ids = []
        self.legacy_authorization_refs = {}
        for index in (1, 2):
            order = Order.objects.create(
                user=buyer,
                first_name="Migration",
                last_name=f"Buyer {index}",
                phone_number="09120000000",
                address="migration test",
                paid=True,
            )
            vendor_order = VendorOrder.objects.create(
                order=order,
                store=store,
                status="processing",
            )
            authorization = LegacyAuthorization.objects.create(
                vendor_order_id=vendor_order.pk,
                generation=1,
                idempotency_key=f"migration-backfill-{index}",
                status="ACTIVE",
                snapshot={"schema": "migration-test/v1"},
                snapshot_sha256="a" * 64,
                authorized_by_id=owner.pk,
            )
            self.authorization_ids.append(authorization.pk)
            self.legacy_authorization_refs[authorization.pk] = str(authorization.pk)
            legacy_shipment = LegacyShipment.objects.create(
                source_authorization_ref=str(authorization.pk),
                source_vendor_order_ref=str(vendor_order.pk),
                source_order_ref=str(order.pk),
                source_store_ref=str(store.pk),
                source_generation=1,
                source_idempotency_key=f"migration-shipment-{index}",
                source_snapshot_schema="migration-proof/v1",
                source_snapshot={"schema": "migration-proof/v1", "order_id": order.pk},
                source_snapshot_sha256="b" * 64,
            )
            self.shipment_ids.append(legacy_shipment.pk)

        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_to)

    def restore_latest_migrations(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_backfill_is_deterministic_and_prepublication_rollback_is_explicit(self):
        migration = importlib.import_module(
            "orders.migrations.0007_authorization_reference_and_outbox"
        )
        namespace = migration.NAMESPACE
        current_apps = MigrationExecutor(connection).loader.project_state(
            self.migrate_to
        ).apps
        Authorization = current_apps.get_model(
            "orders", "VendorOrderFulfillmentAuthorization"
        )

        expected = {}
        for authorization_id in self.authorization_ids:
            expected[authorization_id] = uuid.uuid5(
                namespace,
                "pinmarket:orders:vendor-order-fulfillment-authorization:"
                f"{authorization_id}",
            )

        migrated = {
            row.pk: row.reference
            for row in Authorization.objects.filter(
                pk__in=self.authorization_ids
            )
        }
        self.assertEqual(migrated, expected)
        self.assertEqual(len(set(migrated.values())), len(self.authorization_ids))
        self.assertTrue(all(isinstance(value, uuid.UUID) for value in migrated.values()))

        Shipment = current_apps.get_model("logistics", "Shipment")
        mapped_shipments = list(Shipment.objects.filter(pk__in=self.shipment_ids).order_by("pk"))
        self.assertEqual(len(mapped_shipments), len(self.shipment_ids))
        for shipment in mapped_shipments:
            authorization_pk = int(shipment.source_authorization_ref)
            self.assertEqual(shipment.source_authorization_uuid_ref, expected[authorization_pk])
            self.assertEqual(shipment.source_authorization_ref, self.legacy_authorization_refs[authorization_pk])

        with connection.cursor() as cursor:
            tables_before = set(connection.introspection.table_names(cursor))
        self.assertIn("orders_vendororderfulfillmentoutboxevent", tables_before)

        # Reverse 0007 is intentionally not lossless: Authorization rows survive,
        # while the UUID column and unpublished Outbox table are removed.
        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_from)
        legacy_apps = executor.loader.project_state(self.migrate_from).apps
        LegacyAuthorization = legacy_apps.get_model(
            "orders", "VendorOrderFulfillmentAuthorization"
        )
        self.assertEqual(
            LegacyAuthorization.objects.filter(
                pk__in=self.authorization_ids
            ).count(),
            len(self.authorization_ids),
        )

        legacy_apps = MigrationExecutor(connection).loader.project_state(self.migrate_from).apps
        LegacyShipment = legacy_apps.get_model("logistics", "Shipment")
        legacy_shipments = list(
            LegacyShipment.objects.filter(pk__in=self.shipment_ids).order_by("pk")
        )
        self.assertEqual(len(legacy_shipments), len(self.shipment_ids))
        for shipment in legacy_shipments:
            authorization_pk = next(
                key for key, value in self.legacy_authorization_refs.items()
                if value == shipment.source_authorization_ref
            )
            self.assertEqual(
                shipment.source_authorization_ref,
                self.legacy_authorization_refs[authorization_pk],
            )

        with connection.cursor() as cursor:
            tables_after = set(connection.introspection.table_names(cursor))
            auth_columns = {
                column.name
                for column in connection.introspection.get_table_description(
                    cursor, "orders_vendororderfulfillmentauthorization"
                )
            }
            shipment_columns = {
                column.name
                for column in connection.introspection.get_table_description(
                    cursor, "logistics_shipment"
                )
            }
        self.assertNotIn("orders_vendororderfulfillmentoutboxevent", tables_after)
        self.assertNotIn("reference", auth_columns)
        self.assertNotIn("source_authorization_uuid_ref", shipment_columns)

        # Reapplying 0007 must deterministically reconstruct the same UUIDs.
        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_to)
        current_apps = MigrationExecutor(connection).loader.project_state(
            self.migrate_to
        ).apps
        Authorization = current_apps.get_model(
            "orders", "VendorOrderFulfillmentAuthorization"
        )
        remigrated = {
            row.pk: row.reference
            for row in Authorization.objects.filter(
                pk__in=self.authorization_ids
            )
        }
        self.assertEqual(remigrated, expected)
        remigrated_apps = MigrationExecutor(connection).loader.project_state(self.migrate_to).apps
        RemigratedShipment = remigrated_apps.get_model("logistics", "Shipment")
        for shipment in RemigratedShipment.objects.filter(pk__in=self.shipment_ids):
            authorization_pk = int(shipment.source_authorization_ref)
            self.assertEqual(shipment.source_authorization_uuid_ref, expected[authorization_pk])
            self.assertEqual(shipment.source_authorization_ref, self.legacy_authorization_refs[authorization_pk])
