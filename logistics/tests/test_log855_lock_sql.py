"""SQL-shape guards for the joined LOG-855 evidence lock queries."""
from django.db import connection
from django.test import TestCase

from logistics.pickup.models import PickupAttempt
from stores.models import StorePackageHandover


class Log855JoinedEvidenceLockTargetTests(TestCase):
    def test_pickup_attempt_join_locks_only_pickup_attempt_rows(self):
        if connection.vendor != "postgresql":
            self.skipTest("PostgreSQL FOR UPDATE OF SQL-shape assertion.")
        query = (
            PickupAttempt.objects.select_for_update(of=("self",))
            .filter(assignment_id=1)
            .select_related("shipment")
            .order_by("shipment_id", "pk")
        )
        sql, _params = query.query.get_compiler(connection=connection).as_sql()
        lock_clause = sql.rsplit("FOR UPDATE", 1)[1]
        self.assertIn("logistics_pickupattempt", lock_clause)
        self.assertNotIn("logistics_shipment", lock_clause)

    def test_store_handover_join_does_not_lock_orders_authorization(self):
        if connection.vendor != "postgresql":
            self.skipTest("PostgreSQL FOR UPDATE OF SQL-shape assertion.")
        query = (
            StorePackageHandover.objects.filter(store_id=1)
            .select_related("fulfillment_authorization")
            .select_for_update(of=("self",))
        )
        sql, _params = query.query.get_compiler(connection=connection).as_sql()
        lock_clause = sql.rsplit("FOR UPDATE", 1)[1]
        self.assertIn("stores_storepackagehandover", lock_clause)
        self.assertNotIn("orders_vendororderfulfillmentauthorization", lock_clause)
