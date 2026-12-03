"""Logistics-owned operational roles, separate from Accounts authentication."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class LogisticsOperationsMembership(models.Model):
    """One active operational role for an authenticated Accounts principal."""

    class Role(models.TextChoices):
        LOGISTICS_ADMIN = "LOGISTICS_ADMIN", "Logistics Admin"
        DISPATCH_OPERATOR = "DISPATCH_OPERATOR", "Dispatch Operator"
        DISPATCH_SUPERVISOR = "DISPATCH_SUPERVISOR", "Dispatch Supervisor"
        LOGISTICS_AUDITOR = "LOGISTICS_AUDITOR", "Logistics Auditor"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="logistics_operations_membership",
    )
    role = models.CharField(max_length=32, choices=Role.choices)
    is_active = models.BooleanField(default=True)
    granted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["granted_at", "pk"]
        indexes = [
            models.Index(fields=["role", "is_active"], name="log_ops_role_active_idx"),
        ]

    def __str__(self):
        return f"{self.user_id}:{self.role}"


class ImmutableRecoveryAuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Operations recovery audit records are immutable.")
    def delete(self):
        raise ValidationError("Operations recovery audit records cannot be deleted.")
    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Use the audited recovery service.")
    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Operations recovery audit records are immutable.")


class LogisticsOperationsRecoveryAudit(models.Model):
    inbox_event = models.OneToOneField(
        "logistics.OrdersFulfillmentInboxEvent", on_delete=models.PROTECT,
        related_name="recovery_audit",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="logistics_recovery_actions",
    )
    actor_role = models.CharField(max_length=32)
    action_code = models.CharField(max_length=64)
    outcome = models.CharField(max_length=80)
    assignment_reference = models.UUIDField()
    mission_reference = models.UUIDField()
    shipment_reference = models.UUIDField()
    pickup_attempt_reference = models.UUIDField(null=True, blank=True)
    store_evidence_reference = models.CharField(max_length=128, blank=True, default='')
    courier_evidence_reference = models.CharField(max_length=128, blank=True, default='')
    evidence_manifest = models.JSONField(default=dict)
    reason = models.CharField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager.from_queryset(ImmutableRecoveryAuditQuerySet)()

    class Meta:
        ordering = ["created_at", "pk"]

    IMMUTABLE_FIELDS = (
        "inbox_event_id", "actor_id", "actor_role", "action_code", "outcome",
        "assignment_reference", "mission_reference", "shipment_reference",
        "pickup_attempt_reference", "store_evidence_reference", "courier_evidence_reference",
        "evidence_manifest", "reason", "created_at",
    )

    def save(self, *args, **kwargs):
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE_FIELDS).first()
            if original and any(getattr(self, field) != original[field] for field in self.IMMUTABLE_FIELDS):
                raise ValidationError("Operations recovery audit evidence is immutable.")
        elif not self.reason.strip():
            raise ValidationError("A non-empty Operations recovery reason is required.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Operations recovery audit records cannot be deleted.")
