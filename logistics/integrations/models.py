"""Durable, PII-minimized receipt of Orders fulfillment lifecycle events."""
import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


INBOX_IMMUTABLE_FIELDS = (
    "event_id", "authorization_ref", "vendor_order_ref", "generation",
    "lifecycle_version", "event_type", "event_schema_version", "occurred_at",
    "source_snapshot_schema", "source_snapshot_sha256", "payload",
    "payload_sha256", "payload_redacted", "received_at",
)


class OrdersFulfillmentInboxQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Inbox event state must be changed through its guarded model service.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Inbox event state must be changed through its guarded model service.")

    def delete(self):
        raise ValidationError("Durable Orders fulfillment Inbox history cannot be deleted.")


class OrdersFulfillmentInboxManager(models.Manager.from_queryset(OrdersFulfillmentInboxQuerySet)):
    pass


class OrdersFulfillmentInboxEvent(models.Model):
    """Immutable event receipt plus guarded processing state owned by Logistics."""

    class Status(models.TextChoices):
        RECEIVED = "RECEIVED", "دریافت‌شده"
        PROCESSING = "PROCESSING", "در حال پردازش"
        PROCESSED = "PROCESSED", "پردازش‌شده"
        RETRY = "RETRY", "تلاش مجدد"
        QUARANTINED = "QUARANTINED", "قرنطینه"
        RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED", "نیازمند تطبیق"

    event_id = models.UUIDField(unique=True, editable=False)
    authorization_ref = models.UUIDField()
    vendor_order_ref = models.CharField(max_length=64, blank=True, default="")
    generation = models.PositiveIntegerField()
    lifecycle_version = models.PositiveSmallIntegerField()
    event_type = models.CharField(max_length=40, blank=True, default="")
    event_schema_version = models.CharField(max_length=16, blank=True, default="")
    occurred_at = models.DateTimeField(null=True, blank=True)
    source_snapshot_schema = models.CharField(max_length=100, blank=True, default="")
    source_snapshot_sha256 = models.CharField(max_length=64, blank=True, default="")
    payload = models.JSONField()
    payload_sha256 = models.CharField(max_length=64)
    payload_redacted = models.BooleanField(default=False)

    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.RECEIVED,
    )
    attempt_count = models.PositiveIntegerField(default=0)
    available_at = models.DateTimeField(default=timezone.now)
    lease_token = models.UUIDField(null=True, blank=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    last_error_code = models.CharField(max_length=80, blank=True, default="")
    result_code = models.CharField(max_length=80, blank=True, default="")
    shipment_reference = models.UUIDField(null=True, blank=True)

    objects = OrdersFulfillmentInboxManager()

    class Meta:
        ordering = ["received_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["authorization_ref", "generation", "lifecycle_version"],
                condition=~models.Q(status="QUARANTINED"),
                name="log_inbox_auth_gen_life_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["status", "available_at", "received_at"],
                name="log_inbox_status_due_idx",
            ),
            models.Index(
                fields=["authorization_ref", "generation"],
                name="log_inbox_auth_gen_idx",
            ),
        ]

    IMMUTABLE_FIELDS = INBOX_IMMUTABLE_FIELDS

    ALLOWED_STATUS_TRANSITIONS = {
        Status.RECEIVED: {Status.PROCESSING, Status.QUARANTINED},
        Status.PROCESSING: {
            Status.PROCESSED, Status.RETRY, Status.QUARANTINED,
            Status.RECONCILIATION_REQUIRED,
        },
        Status.RETRY: {Status.PROCESSING, Status.QUARANTINED},
        Status.QUARANTINED: {Status.RETRY},
        Status.RECONCILIATION_REQUIRED: {Status.PROCESSED},
        Status.PROCESSED: set(),
    }

    def save(self, *args, **kwargs):
        if not self.pk:
            if self.status not in {self.Status.RECEIVED, self.Status.QUARANTINED}:
                raise ValidationError("Inbox events must first be persisted as RECEIVED or QUARANTINED.")
            if self.status == self.Status.QUARANTINED and not self.last_error_code:
                raise ValidationError("QUARANTINED Inbox events require a stable error code.")
        else:
            original = type(self).objects.filter(pk=self.pk).values(
                *self.IMMUTABLE_FIELDS, "status"
            ).first()
            if original:
                changed = [
                    field for field in self.IMMUTABLE_FIELDS
                    if getattr(self, field) != original[field]
                ]
                if changed:
                    raise ValidationError("Inbox event identity and payload are immutable.")
                if self.status != original["status"] and self.status not in self.ALLOWED_STATUS_TRANSITIONS.get(
                    original["status"], set()
                ):
                    raise ValidationError("Invalid Orders fulfillment Inbox status transition.")

        if self.status == self.Status.PROCESSING:
            if self.lease_token is None or self.lease_expires_at is None:
                raise ValidationError("PROCESSING Inbox events require a lease token and expiry.")
        elif self.lease_token is not None or self.lease_expires_at is not None:
            raise ValidationError("Inbox leases must be cleared outside PROCESSING state.")

        if self.status == self.Status.PROCESSED and self.processed_at is None:
            raise ValidationError("PROCESSED Inbox events require processed_at.")
        if self.status in {self.Status.QUARANTINED, self.Status.RECONCILIATION_REQUIRED} and not self.last_error_code:
            raise ValidationError("Quarantined/reconciliation Inbox events require a stable error code.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Durable Orders fulfillment Inbox history cannot be deleted.")
