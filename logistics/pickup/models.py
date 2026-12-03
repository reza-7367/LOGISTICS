"""Courier pickup and per-Shipment physical custody evidence."""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ImmutablePickupQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Pickup evidence is append-only.")

    def delete(self):
        raise ValidationError("Pickup evidence cannot be deleted.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Use the authenticated Pickup services.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Pickup evidence cannot be bulk-updated.")


class ImmutablePickupManager(models.Manager.from_queryset(ImmutablePickupQuerySet)):
    pass


class PickupAttempt(models.Model):
    """Immutable Courier arrival assertion for one assigned Shipment."""

    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    shipment = models.ForeignKey(
        "logistics.Shipment", on_delete=models.PROTECT, related_name="pickup_attempts"
    )
    assignment = models.ForeignKey(
        "logistics.MissionAssignment", on_delete=models.PROTECT, related_name="pickup_attempts"
    )
    courier_principal_ref = models.CharField(max_length=128)
    idempotency_key = models.CharField(max_length=128, unique=True)
    arrived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="logistics_pickup_arrivals"
    )
    arrived_at = models.DateTimeField(auto_now_add=True)

    objects = ImmutablePickupManager()

    class Meta:
        ordering = ["arrived_at", "pk"]
        indexes = [
            models.Index(fields=["shipment", "arrived_at"], name="log_pickup_ship_arrived_idx"),
        ]

    IMMUTABLE = (
        "reference", "shipment_id", "assignment_id", "courier_principal_ref",
        "idempotency_key", "arrived_by_id", "arrived_at",
    )

    def save(self, *args, **kwargs):
        if self.pk:
            old = type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE).first()
            if old and any(getattr(self, field) != old[field] for field in self.IMMUTABLE):
                raise ValidationError("Courier arrival evidence is immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Courier arrival evidence cannot be deleted.")


class CourierReceipt(models.Model):
    """Immutable Courier receipt assertion linked to the exact Store handover."""

    pickup_attempt = models.OneToOneField(
        PickupAttempt, on_delete=models.PROTECT, related_name="courier_receipt"
    )
    store_handover_ref = models.CharField(max_length=128)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="logistics_pickup_receipts"
    )
    idempotency_key = models.CharField(max_length=128, unique=True)
    received_at = models.DateTimeField(auto_now_add=True)

    objects = ImmutablePickupManager()

    class Meta:
        ordering = ["received_at", "pk"]

    IMMUTABLE = (
        "pickup_attempt_id", "store_handover_ref", "received_by_id",
        "idempotency_key", "received_at",
    )

    def save(self, *args, **kwargs):
        if self.pk:
            old = type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE).first()
            if old and any(getattr(self, field) != old[field] for field in self.IMMUTABLE):
                raise ValidationError("Courier receipt evidence is immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Courier receipt evidence cannot be deleted.")


class ShipmentCustody(models.Model):
    """The single confirmed Logistics custody transfer for one Shipment."""

    shipment = models.OneToOneField(
        "logistics.Shipment", on_delete=models.PROTECT, related_name="custody"
    )
    pickup_attempt = models.OneToOneField(
        PickupAttempt, on_delete=models.PROTECT, related_name="confirmed_custody"
    )
    courier_receipt = models.OneToOneField(
        CourierReceipt, on_delete=models.PROTECT, related_name="confirmed_custody"
    )
    assignment = models.ForeignKey(
        "logistics.MissionAssignment", on_delete=models.PROTECT, related_name="shipment_custodies"
    )
    courier_principal_ref = models.CharField(max_length=128)
    store_handover_ref = models.CharField(max_length=128)
    confirmed_at = models.DateTimeField(auto_now_add=True)

    objects = ImmutablePickupManager()

    class Meta:
        ordering = ["confirmed_at", "pk"]

    IMMUTABLE = (
        "shipment_id", "pickup_attempt_id", "courier_receipt_id", "assignment_id",
        "courier_principal_ref", "store_handover_ref", "confirmed_at",
    )

    def clean(self):
        super().clean()
        if self.pickup_attempt_id and self.shipment_id:
            attempt = self.pickup_attempt
            if attempt.shipment_id != self.shipment_id:
                raise ValidationError("Custody Shipment does not match its Pickup attempt.")
            if attempt.assignment_id != self.assignment_id:
                raise ValidationError("Custody Assignment does not match its Pickup attempt.")
            if attempt.courier_principal_ref != self.courier_principal_ref:
                raise ValidationError("Custody Courier does not match its Pickup attempt.")
            if str(attempt.arrived_by_id) != self.courier_principal_ref:
                raise ValidationError("Pickup arrival actor does not match the Custody Courier.")
            if self.assignment.courier_principal_ref != self.courier_principal_ref:
                raise ValidationError("Custody Courier does not match its Mission assignment.")
        if self.courier_receipt_id and self.pickup_attempt_id:
            if self.courier_receipt.pickup_attempt_id != self.pickup_attempt_id:
                raise ValidationError("Courier receipt does not match its Pickup attempt.")
            if self.courier_receipt.store_handover_ref != self.store_handover_ref:
                raise ValidationError("Custody Store handover reference mismatch.")
            if str(self.courier_receipt.received_by_id) != self.courier_principal_ref:
                raise ValidationError("Courier receipt actor does not match the Custody Courier.")

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.pk:
            old = type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE).first()
            if old and any(getattr(self, field) != old[field] for field in self.IMMUTABLE):
                raise ValidationError("Shipment Custody evidence is immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Shipment Custody evidence cannot be deleted.")


class CourierPickupReconciliationAttestation(models.Model):
    """Immutable assigned-Courier statement resolving the physical Pickup ambiguity."""
    class Outcome(models.TextChoices):
        RECEIVED = "RECEIVED", "Courier confirms package received"
        NOT_RECEIVED = "NOT_RECEIVED", "Courier confirms package not received"

    pickup_attempt = models.OneToOneField(
        PickupAttempt, on_delete=models.PROTECT, related_name="reconciliation_attestation"
    )
    courier_principal_ref = models.CharField(max_length=128)
    outcome = models.CharField(max_length=16, choices=Outcome.choices)
    attested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="courier_pickup_reconciliation_attestations",
    )
    idempotency_key = models.CharField(max_length=128, unique=True)
    reason = models.CharField(max_length=1000)
    attested_at = models.DateTimeField(auto_now_add=True)
    objects = ImmutablePickupManager()

    class Meta:
        ordering = ["attested_at", "pk"]

    IMMUTABLE = (
        "pickup_attempt_id", "courier_principal_ref", "outcome",
        "attested_by_id", "idempotency_key", "reason", "attested_at",
    )

    def clean(self):
        super().clean()
        if self.pickup_attempt_id:
            attempt = self.pickup_attempt
            if self.courier_principal_ref != attempt.courier_principal_ref:
                raise ValidationError("Courier attestation does not match the Pickup attempt.")
            if str(self.attested_by_id) != self.courier_principal_ref:
                raise ValidationError("Only the assigned Courier may attest the physical outcome.")
        if not self.reason.strip():
            raise ValidationError("A Courier reconciliation reason is required.")

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.pk:
            old = type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE).first()
            if old and any(getattr(self, field) != old[field] for field in self.IMMUTABLE):
                raise ValidationError("Courier reconciliation evidence is immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Courier reconciliation evidence cannot be deleted.")
