"""Append-only Courier-to-Courier physical Custody handoff evidence."""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class HandoffEvidenceQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Courier Custody handoff evidence is append-only.")
    def delete(self):
        raise ValidationError("Courier Custody handoff evidence cannot be deleted.")
    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Use the authenticated Custody handoff services.")
    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Courier Custody handoff evidence cannot be bulk-updated.")


class HandoffEvidenceManager(models.Manager.from_queryset(HandoffEvidenceQuerySet)):
    pass


class CourierCustodyHandoff(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        REVIEW_REQUIRED = "REVIEW_REQUIRED", "Review required"
        COMPLETED = "COMPLETED", "Completed"

    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    shipment = models.ForeignKey("logistics.Shipment", on_delete=models.PROTECT, related_name="courier_custody_handoffs")
    source_custody = models.ForeignKey("logistics.ShipmentCustody", on_delete=models.PROTECT, related_name="handoffs")
    predecessor_transfer = models.ForeignKey("logistics.CourierCustodyTransfer", null=True, blank=True, on_delete=models.PROTECT, related_name="successor_handoffs")
    source_assignment = models.ForeignKey("logistics.MissionAssignment", on_delete=models.PROTECT, related_name="released_custody_handoffs")
    receiving_assignment = models.ForeignKey("logistics.MissionAssignment", on_delete=models.PROTECT, related_name="received_custody_handoffs")
    releasing_courier_principal_ref = models.CharField(max_length=128)
    receiving_courier_principal_ref = models.CharField(max_length=128)
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="initiated_custody_handoffs")
    idempotency_key = models.CharField(max_length=128, unique=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    objects = HandoffEvidenceManager()

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["shipment"], condition=Q(status__in=["PENDING", "REVIEW_REQUIRED"]), name="log_handoff_one_open_ship"),
        ]
        indexes = [models.Index(fields=["shipment", "status"], name="log_handoff_ship_status_idx")]

    IMMUTABLE = (
        "reference", "shipment_id", "source_custody_id", "predecessor_transfer_id",
        "source_assignment_id", "receiving_assignment_id", "releasing_courier_principal_ref",
        "receiving_courier_principal_ref", "initiated_by_id", "idempotency_key", "created_at",
    )

    def clean(self):
        super().clean()
        if self.releasing_courier_principal_ref == self.receiving_courier_principal_ref:
            raise ValidationError("A Courier cannot hand Custody to themselves.")
        if self.source_custody_id and self.source_custody.shipment_id != self.shipment_id:
            raise ValidationError("Handoff root Custody belongs to another Shipment.")
        if self.predecessor_transfer_id and self.predecessor_transfer.shipment_id != self.shipment_id:
            raise ValidationError("Handoff predecessor belongs to another Shipment.")
        if self.source_assignment_id and self.source_assignment.courier_principal_ref != self.releasing_courier_principal_ref:
            raise ValidationError("Releasing Assignment does not match the current Courier.")
        if self.receiving_assignment_id and self.receiving_assignment.courier_principal_ref != self.receiving_courier_principal_ref:
            raise ValidationError("Receiving Assignment does not match the named Courier.")

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.status == self.Status.COMPLETED:
            if not self.pk or not CourierCustodyTransfer.objects.filter(handoff_id=self.pk).exists():
                raise ValidationError("A handoff cannot be completed without its reconciled Custody transfer.")
            if self.completed_at is None:
                raise ValidationError("A completed handoff requires its completion timestamp.")
        elif self.completed_at is not None:
            raise ValidationError("Only a completed handoff may have a completion timestamp.")
        if self.pk:
            old = type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE, "status", "completed_at").first()
            if old:
                if any(getattr(self, f) != old[f] for f in self.IMMUTABLE):
                    raise ValidationError("Courier Custody handoff identity is immutable.")
                if self.status != old["status"] and not (
                    old["status"] == self.Status.PENDING and self.status in {self.Status.REVIEW_REQUIRED, self.Status.COMPLETED}
                ):
                    raise ValidationError("Invalid Courier Custody handoff transition.")
                if old["completed_at"] and self.completed_at != old["completed_at"]:
                    raise ValidationError("Handoff completion time is immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Courier Custody handoff history cannot be deleted.")


class CourierCustodyHandoffAssertion(models.Model):
    class Kind(models.TextChoices):
        RELEASE = "RELEASE", "Release by current holder"
        RECEIPT = "RECEIPT", "Receipt by named receiver"

    handoff = models.ForeignKey(CourierCustodyHandoff, on_delete=models.PROTECT, related_name="assertions")
    shipment = models.ForeignKey("logistics.Shipment", on_delete=models.PROTECT, related_name="custody_handoff_assertions")
    kind = models.CharField(max_length=8, choices=Kind.choices)
    courier_principal_ref = models.CharField(max_length=128)
    asserted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="courier_custody_handoff_assertions")
    idempotency_key = models.CharField(max_length=128, unique=True)
    request_sha256 = models.CharField(max_length=64)
    asserted_at = models.DateTimeField(auto_now_add=True)
    objects = HandoffEvidenceManager()

    class Meta:
        ordering = ["asserted_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["handoff", "kind"], name="log_handoff_assertion_kind_uniq"),
        ]

    IMMUTABLE = ("handoff_id", "shipment_id", "kind", "courier_principal_ref", "asserted_by_id", "idempotency_key", "request_sha256", "asserted_at")

    def clean(self):
        super().clean()
        if self.handoff_id and self.handoff.shipment_id != self.shipment_id:
            raise ValidationError("Handoff assertion Shipment does not match its attempt.")
        if self.kind == self.Kind.RELEASE and self.handoff_id and self.courier_principal_ref != self.handoff.releasing_courier_principal_ref:
            raise ValidationError("Release assertion is not from the current holder.")
        if self.kind == self.Kind.RECEIPT and self.handoff_id and self.courier_principal_ref != self.handoff.receiving_courier_principal_ref:
            raise ValidationError("Receipt assertion is not from the named receiver.")
        if self.asserted_by_id and str(self.asserted_by_id) != self.courier_principal_ref:
            raise ValidationError("Assertion actor does not match its authenticated Courier principal.")

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.pk:
            old = type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE).first()
            if old and any(getattr(self, f) != old[f] for f in self.IMMUTABLE):
                raise ValidationError("Courier Custody handoff assertions are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Courier Custody handoff assertions cannot be deleted.")


class CourierCustodyTransfer(models.Model):
    shipment = models.ForeignKey("logistics.Shipment", on_delete=models.PROTECT, related_name="custody_transfers")
    handoff = models.OneToOneField(CourierCustodyHandoff, on_delete=models.PROTECT, related_name="transfer")
    sequence = models.PositiveIntegerField()
    prior_custody = models.OneToOneField("logistics.ShipmentCustody", null=True, blank=True, on_delete=models.PROTECT, related_name="first_courier_transfer")
    prior_transfer = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT, related_name="next_transfer")
    from_courier_principal_ref = models.CharField(max_length=128)
    to_courier_principal_ref = models.CharField(max_length=128)
    releasing_assignment = models.ForeignKey("logistics.MissionAssignment", on_delete=models.PROTECT, related_name="custody_transfers_released")
    receiving_assignment = models.ForeignKey("logistics.MissionAssignment", on_delete=models.PROTECT, related_name="custody_transfers_received")
    completed_at = models.DateTimeField(auto_now_add=True)
    objects = HandoffEvidenceManager()

    class Meta:
        ordering = ["shipment_id", "sequence"]
        constraints = [
            models.UniqueConstraint(fields=["shipment", "sequence"], name="log_handoff_ship_sequence_uniq"),
            models.CheckConstraint(condition=(Q(prior_custody__isnull=False, prior_transfer__isnull=True) | Q(prior_custody__isnull=True, prior_transfer__isnull=False)), name="log_handoff_exact_predecessor"),
            models.CheckConstraint(condition=Q(sequence__gte=1), name="log_handoff_sequence_positive"),
        ]

    IMMUTABLE = ("shipment_id", "handoff_id", "sequence", "prior_custody_id", "prior_transfer_id", "from_courier_principal_ref", "to_courier_principal_ref", "releasing_assignment_id", "receiving_assignment_id", "completed_at")

    def clean(self):
        super().clean()
        if self.handoff_id:
            handoff = self.handoff
            if handoff.shipment_id != self.shipment_id:
                raise ValidationError("Completed handoff belongs to another Shipment.")
            if handoff.status not in {CourierCustodyHandoff.Status.PENDING, CourierCustodyHandoff.Status.COMPLETED}:
                raise ValidationError("A handoff under Operations review cannot create a Custody transfer.")
            if (
                handoff.releasing_courier_principal_ref != self.from_courier_principal_ref
                or handoff.receiving_courier_principal_ref != self.to_courier_principal_ref
                or handoff.source_assignment_id != self.releasing_assignment_id
                or handoff.receiving_assignment_id != self.receiving_assignment_id
                or handoff.predecessor_transfer_id != self.prior_transfer_id
                or (self.sequence == 1 and handoff.source_custody_id != self.prior_custody_id)
            ):
                raise ValidationError("Transfer lineage and Courier identities must match the immutable handoff.")
            assertions = {
                row.kind: row
                for row in handoff.assertions.filter(shipment_id=self.shipment_id).only(
                    "kind", "courier_principal_ref", "asserted_by_id"
                )
            }
            if set(assertions) != {
                CourierCustodyHandoffAssertion.Kind.RELEASE,
                CourierCustodyHandoffAssertion.Kind.RECEIPT,
            }:
                raise ValidationError("A Custody transfer requires both independent RELEASE and RECEIPT assertions.")
            release = assertions[CourierCustodyHandoffAssertion.Kind.RELEASE]
            receipt = assertions[CourierCustodyHandoffAssertion.Kind.RECEIPT]
            if (
                release.courier_principal_ref != handoff.releasing_courier_principal_ref
                or release.asserted_by_id is None
                or str(release.asserted_by_id) != release.courier_principal_ref
                or receipt.courier_principal_ref != handoff.receiving_courier_principal_ref
                or receipt.asserted_by_id is None
                or str(receipt.asserted_by_id) != receipt.courier_principal_ref
            ):
                raise ValidationError("Transfer assertions must be independently authenticated by the exact named Couriers.")
            if self.pk is None and handoff.status != CourierCustodyHandoff.Status.PENDING:
                raise ValidationError("A new transfer can only reconcile a pending handoff.")
        if self.prior_custody_id and self.prior_custody.shipment_id != self.shipment_id:
            raise ValidationError("Root Custody predecessor belongs to another Shipment.")
        if self.prior_transfer_id and self.prior_transfer.shipment_id != self.shipment_id:
            raise ValidationError("Transfer predecessor belongs to another Shipment.")
        if self.sequence == 1 and (not self.prior_custody_id or self.prior_transfer_id):
            raise ValidationError("First transfer must follow the initial Shipment Custody.")
        if self.sequence > 1 and (not self.prior_transfer_id or self.prior_custody_id):
            raise ValidationError("Subsequent transfer must follow the preceding transfer.")
        if self.from_courier_principal_ref == self.to_courier_principal_ref:
            raise ValidationError("Custody transfer must change the Courier holder.")

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.pk:
            old = type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE).first()
            if old and any(getattr(self, f) != old[f] for f in self.IMMUTABLE):
                raise ValidationError("Courier Custody transfer history is immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Courier Custody transfer history cannot be deleted.")
