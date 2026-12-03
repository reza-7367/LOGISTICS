"""Shipment persistence model: one row per authorized VendorOrder generation."""
import uuid
from django.core.exceptions import ValidationError
from django.db import models


class ImmutableShipmentQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Shipment source identity and snapshot are immutable.")
    def delete(self):
        raise ValidationError("Shipment history cannot be deleted.")
    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Shipments must be resolved through the idempotent service.")
    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Shipment source facts cannot be bulk-updated.")


class ShipmentManager(models.Manager.from_queryset(ImmutableShipmentQuerySet)):
    pass


class Shipment(models.Model):
    """Canonical Logistics fulfillment obligation for one source generation."""
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    # Typed scalar references intentionally avoid cross-app ORM/FK coupling.
    source_authorization_uuid_ref = models.UUIDField(unique=True, editable=False)
    # Legacy Orders integer-PK string retained for existing custody/source compatibility.
    source_authorization_ref = models.CharField(max_length=64, unique=True)
    source_vendor_order_ref = models.CharField(max_length=64)
    source_order_ref = models.CharField(max_length=64)
    source_store_ref = models.CharField(max_length=64)
    source_generation = models.PositiveIntegerField()
    source_idempotency_key = models.CharField(max_length=128, unique=True)

    source_snapshot_schema = models.CharField(max_length=100)
    source_snapshot = models.JSONField()
    source_snapshot_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ShipmentManager()

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["source_vendor_order_ref", "source_generation"],
                name="log_ship_vendor_gen_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(source_generation__gte=1),
                name="log_ship_generation_positive",
            ),
        ]
        indexes = [
            models.Index(
                fields=["source_store_ref", "created_at"],
                name="log_ship_store_created_idx",
            ),
        ]

    IMMUTABLE_FIELDS = (
        "reference", "source_authorization_uuid_ref", "source_authorization_ref", "source_vendor_order_ref",
        "source_order_ref", "source_store_ref", "source_generation",
        "source_idempotency_key", "source_snapshot_schema", "source_snapshot",
        "source_snapshot_sha256", "created_at",
    )

    def save(self, *args, **kwargs):
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).values(
                *self.IMMUTABLE_FIELDS
            ).first()
            if original:
                changed = [
                    field for field in self.IMMUTABLE_FIELDS
                    if getattr(self, field) != original[field]
                ]
                if changed:
                    raise ValidationError("Shipment identity and source snapshot are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Shipment history cannot be deleted.")

    def __str__(self):
        return f"Shipment {self.reference} / VendorOrder {self.source_vendor_order_ref} / generation {self.source_generation}"
