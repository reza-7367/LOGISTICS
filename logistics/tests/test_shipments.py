import hashlib
import json
import uuid

from django.apps import apps
from django.core.exceptions import ValidationError
from django.test import TestCase

from logistics.models import Shipment
from logistics.shipments.services import resolve_or_create_shipment


class ShipmentResolutionTests(TestCase):
    def setUp(self):
        self.snapshot = {
            "schema": "pinmarket.vendor-order-fulfillment/v1",
            "order": {"id": 101, "recipient_first_name": "A"},
            "vendor_order": {"id": 202, "store_id": 303},
            "store": {"id": 303, "preparation_minutes": 15},
            "items": [{"product_id": 404, "quantity": 2}],
        }

    def source_kwargs(self, **overrides):
        snapshot = overrides.pop("source_snapshot", self.snapshot)
        raw = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        values = {
            "source_authorization_uuid_ref": uuid.UUID("11111111-2222-4333-8444-555555555555"),
            "source_authorization_ref": "9001",
            "source_vendor_order_ref": "202",
            "source_order_ref": "101",
            "source_store_ref": "303",
            "source_generation": 1,
            "source_idempotency_key": "orders-auth-operation-9001",
            "source_authorization_status": "ACTIVE",
            "source_snapshot": snapshot,
            "source_snapshot_sha256": hashlib.sha256(raw).hexdigest(),
        }
        values.update(overrides)
        return values

    def test_nested_model_is_registered(self):
        self.assertIs(apps.get_model("logistics", "Shipment"), Shipment)

    def test_creates_shipment_with_pinned_source_facts(self):
        shipment, created = resolve_or_create_shipment(**self.source_kwargs())
        self.assertTrue(created)
        self.assertEqual(shipment.source_authorization_uuid_ref, uuid.UUID("11111111-2222-4333-8444-555555555555"))
        self.assertEqual(shipment.source_authorization_ref, "9001")
        self.assertEqual(shipment.source_vendor_order_ref, "202")
        self.assertEqual(shipment.source_order_ref, "101")
        self.assertEqual(shipment.source_store_ref, "303")
        self.assertEqual(shipment.source_generation, 1)
        self.assertEqual(shipment.source_snapshot, self.snapshot)
        self.assertEqual(len(shipment.source_snapshot_sha256), 64)
        self.assertEqual(Shipment.objects.count(), 1)

    def test_identical_replay_returns_existing_shipment(self):
        first, created = resolve_or_create_shipment(**self.source_kwargs())
        replay, replay_created = resolve_or_create_shipment(**self.source_kwargs())
        self.assertTrue(created)
        self.assertFalse(replay_created)
        self.assertEqual(replay.pk, first.pk)
        self.assertEqual(Shipment.objects.count(), 1)

    def test_uuid_and_legacy_reference_must_resolve_to_the_same_shipment(self):
        first, created = resolve_or_create_shipment(**self.source_kwargs())
        self.assertTrue(created)
        replay, replay_created = resolve_or_create_shipment(**self.source_kwargs())
        self.assertFalse(replay_created)
        self.assertEqual(replay.pk, first.pk)
        with self.assertRaises(ValidationError):
            resolve_or_create_shipment(**self.source_kwargs(
                source_authorization_uuid_ref=uuid.UUID("aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee")
            ))
        with self.assertRaises(ValidationError):
            resolve_or_create_shipment(**self.source_kwargs(source_authorization_ref="9002"))
        self.assertEqual(Shipment.objects.count(), 1)

    def test_changed_snapshot_for_same_generation_is_rejected(self):
        resolve_or_create_shipment(**self.source_kwargs())
        changed = {**self.snapshot, "store": {"id": 303, "preparation_minutes": 99}}
        with self.assertRaises(ValidationError):
            resolve_or_create_shipment(**self.source_kwargs(source_snapshot=changed))
        self.assertEqual(Shipment.objects.count(), 1)

    def test_revoked_authorization_is_rejected(self):
        with self.assertRaises(ValidationError):
            resolve_or_create_shipment(**self.source_kwargs(source_authorization_status="REVOKED"))
        self.assertEqual(Shipment.objects.count(), 0)

    def test_snapshot_rejects_non_finite_numbers_and_non_string_keys(self):
        invalid_snapshots = (
            {**self.snapshot, "unexpected": float("nan")},
            {**self.snapshot, "unexpected": float("inf")},
            {**self.snapshot, "unexpected": {1: "non-string-key"}},
        )
        for snapshot in invalid_snapshots:
            with self.subTest(snapshot=snapshot):
                with self.assertRaises(ValidationError):
                    resolve_or_create_shipment(**self.source_kwargs(source_snapshot=snapshot))
                self.assertEqual(Shipment.objects.count(), 0)

    def test_source_generation_must_be_a_real_positive_integer(self):
        for generation in (True, False, 1.5, "1", None, 0, -1):
            with self.subTest(generation=generation):
                with self.assertRaises(ValidationError):
                    resolve_or_create_shipment(**self.source_kwargs(source_generation=generation))
                self.assertEqual(Shipment.objects.count(), 0)

    def test_source_references_must_be_string_or_integer_scalars(self):
        fields = (
            "source_authorization_ref",
            "source_vendor_order_ref",
            "source_order_ref",
            "source_store_ref",
        )
        for field in fields:
            for malformed in (None, True, False, 1.5, {}, [], ""):
                with self.subTest(field=field, malformed=malformed):
                    with self.assertRaises(ValidationError):
                        resolve_or_create_shipment(**self.source_kwargs(**{field: malformed}))
                    self.assertEqual(Shipment.objects.count(), 0)

    def test_source_idempotency_key_must_be_a_non_empty_string(self):
        for malformed in (None, True, 7, [], {}, "", "   "):
            with self.subTest(malformed=malformed):
                with self.assertRaises(ValidationError):
                    resolve_or_create_shipment(**self.source_kwargs(source_idempotency_key=malformed))
                self.assertEqual(Shipment.objects.count(), 0)

    def test_snapshot_hash_mismatch_is_rejected(self):
        with self.assertRaises(ValidationError):
            resolve_or_create_shipment(**self.source_kwargs(source_snapshot_sha256="0" * 64))
        self.assertEqual(Shipment.objects.count(), 0)

    def test_snapshot_reference_mismatch_is_rejected(self):
        with self.assertRaises(ValidationError):
            resolve_or_create_shipment(**self.source_kwargs(source_store_ref="999"))
        self.assertEqual(Shipment.objects.count(), 0)

    def test_required_snapshot_identity_sections_must_be_json_objects(self):
        for field in ("order", "vendor_order", "store"):
            for malformed in (None, [], "not-an-object", 7):
                with self.subTest(field=field, malformed=malformed):
                    snapshot = {**self.snapshot, field: malformed}
                    with self.assertRaises(ValidationError):
                        resolve_or_create_shipment(**self.source_kwargs(source_snapshot=snapshot))
                    self.assertEqual(Shipment.objects.count(), 0)

    def test_snapshot_items_must_be_a_non_empty_array_of_objects(self):
        malformed_values = (None, {}, "not-an-array", [None], ["not-an-object"])
        for malformed in malformed_values:
            with self.subTest(malformed=malformed):
                snapshot = {**self.snapshot, "items": malformed}
                with self.assertRaises(ValidationError):
                    resolve_or_create_shipment(**self.source_kwargs(source_snapshot=snapshot))
                self.assertEqual(Shipment.objects.count(), 0)

    def test_snapshot_identity_values_must_be_present_and_scalar(self):
        cases = (
            ("order", "id", None),
            ("order", "id", {}),
            ("vendor_order", "id", True),
            ("vendor_order", "store_id", []),
            ("store", "id", ""),
        )
        for section, field, malformed in cases:
            with self.subTest(section=section, field=field, malformed=malformed):
                snapshot = {
                    **self.snapshot,
                    section: {**self.snapshot[section], field: malformed},
                }
                with self.assertRaises(ValidationError):
                    resolve_or_create_shipment(**self.source_kwargs(source_snapshot=snapshot))
                self.assertEqual(Shipment.objects.count(), 0)

    def test_source_identity_and_snapshot_are_immutable(self):
        shipment, _ = resolve_or_create_shipment(**self.source_kwargs())
        shipment.source_authorization_uuid_ref = uuid.UUID("aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee")
        with self.assertRaises(ValidationError):
            shipment.save()
        shipment.refresh_from_db()
        shipment.source_snapshot = {"tampered": True}
        with self.assertRaises(ValidationError):
            shipment.save()
        with self.assertRaises(ValidationError):
            Shipment.objects.filter(pk=shipment.pk).update(source_snapshot={"tampered": True})
        with self.assertRaises(ValidationError):
            shipment.delete()
        self.assertEqual(Shipment.objects.get(pk=shipment.pk).source_snapshot, self.snapshot)

    def test_no_orders_or_stores_foreign_key_is_introduced(self):
        for field in Shipment._meta.fields:
            if getattr(field, "remote_field", None):
                self.assertNotIn(field.remote_field.model._meta.app_label, {"orders", "stores"})
