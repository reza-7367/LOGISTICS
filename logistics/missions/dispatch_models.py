"""Mission offers and accepted Assignment records."""
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from django.core.exceptions import ValidationError
from django.db import models

_assignment_closure_authorized = ContextVar("assignment_closure_authorized", default=False)
_assignment_reconciliation_authorized = ContextVar("assignment_reconciliation_authorized", default=False)


@contextmanager
def authorized_assignment_closure():
    """Permit the closure service, and only its scoped call, to close an Assignment."""
    token = _assignment_closure_authorized.set(True)
    try:
        yield
    finally:
        _assignment_closure_authorized.reset(token)


@contextmanager
def authorized_assignment_reconciliation():
    """Permit only audited Operations reconciliation to restore a live Courier assignment."""
    token = _assignment_reconciliation_authorized.set(True)
    try:
        yield
    finally:
        _assignment_reconciliation_authorized.reset(token)


class ImmutableOfferQuerySet(models.QuerySet):
    def update(self,**kwargs): raise ValidationError("Mission offer history must use lifecycle services.")
    def delete(self): raise ValidationError("Mission offers cannot be deleted.")
    def bulk_create(self,objs,**kwargs): raise ValidationError("Use the Mission offer service.")
    def bulk_update(self,objs,fields,batch_size=None): raise ValidationError("Mission offers cannot be bulk-updated.")
class MissionOfferManager(models.Manager.from_queryset(ImmutableOfferQuerySet)): pass

class MissionOffer(models.Model):
    class Status(models.TextChoices):
        ISSUED="ISSUED","Issued"
        ACCEPTED="ACCEPTED","Accepted"
        DECLINED="DECLINED","Declined"
        EXPIRED="EXPIRED","Expired"
        WITHDRAWN="WITHDRAWN","Withdrawn"
        DELIVERY_UNKNOWN="DELIVERY_UNKNOWN","Delivery unknown"
    reference=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    mission=models.ForeignKey("logistics.Mission",on_delete=models.PROTECT,related_name="offers")
    manifest_revision=models.ForeignKey("logistics.MissionManifestRevision",on_delete=models.PROTECT,related_name="offers")
    courier_principal_ref=models.CharField(max_length=128)
    idempotency_key=models.CharField(max_length=128,unique=True)
    eligibility_snapshot=models.JSONField()
    eligibility_sha256=models.CharField(max_length=64)
    expires_at=models.DateTimeField()
    status=models.CharField(max_length=20,choices=Status.choices,default=Status.ISSUED)
    created_at=models.DateTimeField(auto_now_add=True)
    objects=MissionOfferManager()
    class Meta:
        ordering=["created_at","pk"]
        indexes=[models.Index(fields=["mission","status"],name="log_offer_mission_status_idx")]
    IMMUTABLE=("reference","mission_id","manifest_revision_id","courier_principal_ref","idempotency_key","eligibility_snapshot","eligibility_sha256","expires_at","created_at")
    def save(self,*args,**kwargs):
        if self.pk:
            old=type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE,"status").first()
            if old:
                if any(getattr(self,f)!=old[f] for f in self.IMMUTABLE): raise ValidationError("Mission offer identity and evidence are immutable.")
                if self.status!=old["status"]:
                    allowed={self.Status.ISSUED:{self.Status.ACCEPTED,self.Status.DECLINED,self.Status.EXPIRED,self.Status.WITHDRAWN,self.Status.DELIVERY_UNKNOWN}}
                    if self.status not in allowed.get(old["status"],set()): raise ValidationError("Invalid Mission offer transition.")
        super().save(*args,**kwargs)
    def delete(self,*args,**kwargs): raise ValidationError("Mission offers cannot be deleted.")

class ImmutableAssignmentQuerySet(models.QuerySet):
    def update(self,**kwargs): raise ValidationError("Assignment history must use lifecycle services.")
    def delete(self): raise ValidationError("Assignments cannot be deleted.")
    def bulk_create(self,objs,**kwargs): raise ValidationError("Use the acceptance service.")
    def bulk_update(self,objs,fields,batch_size=None): raise ValidationError("Assignments cannot be bulk-updated.")
class MissionAssignmentManager(models.Manager.from_queryset(ImmutableAssignmentQuerySet)): pass

class MissionAssignment(models.Model):
    class Status(models.TextChoices):
        ACCEPTED="ACCEPTED","Accepted"
        ACTIVE="ACTIVE","Active"
        CLOSING="CLOSING","Closing"
        CLOSED="CLOSED","Closed"
        RECONCILIATION_REQUIRED="RECONCILIATION_REQUIRED","Reconciliation required"
    reference=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    mission=models.OneToOneField("logistics.Mission",on_delete=models.PROTECT,related_name="assignment")
    manifest_revision=models.ForeignKey("logistics.MissionManifestRevision",on_delete=models.PROTECT,related_name="assignments")
    offer=models.OneToOneField(MissionOffer,on_delete=models.PROTECT,related_name="assignment")
    courier_principal_ref=models.CharField(max_length=128)
    idempotency_key=models.CharField(max_length=128,unique=True)
    acceptance_sha256=models.CharField(max_length=64)
    status=models.CharField(max_length=24,choices=Status.choices,default=Status.ACCEPTED)
    accepted_at=models.DateTimeField(auto_now_add=True)
    objects=MissionAssignmentManager()
    class Meta:
        ordering=["accepted_at","pk"]
        indexes=[models.Index(fields=["courier_principal_ref","status"],name="log_assign_courier_status_idx")]
    IMMUTABLE=("reference","mission_id","manifest_revision_id","offer_id","courier_principal_ref","idempotency_key","acceptance_sha256","accepted_at")
    def save(self,*args,**kwargs):
        if self.pk:
            old=type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE,"status").first()
            if old:
                if any(getattr(self,f)!=old[f] for f in self.IMMUTABLE): raise ValidationError("Assignment identity is immutable.")
                if self.status!=old["status"]:
                    if self.status == self.Status.CLOSED and not _assignment_closure_authorized.get():
                        raise ValidationError("Assignment closure must use the approved closure service.")
                    if old["status"] == self.Status.RECONCILIATION_REQUIRED and self.status == self.Status.CLOSING and not _assignment_reconciliation_authorized.get():
                        raise ValidationError("Reconciliation recovery must use its audited Operations service.")
                    allowed={self.Status.ACCEPTED:{self.Status.ACTIVE,self.Status.CLOSING,self.Status.CLOSED,self.Status.RECONCILIATION_REQUIRED},self.Status.ACTIVE:{self.Status.CLOSING,self.Status.CLOSED,self.Status.RECONCILIATION_REQUIRED},self.Status.CLOSING:{self.Status.CLOSED,self.Status.RECONCILIATION_REQUIRED},self.Status.RECONCILIATION_REQUIRED:{self.Status.CLOSING,self.Status.CLOSED}}
                    if self.status not in allowed.get(old["status"],set()): raise ValidationError("Invalid Assignment transition.")
        super().save(*args,**kwargs)
    def delete(self,*args,**kwargs): raise ValidationError("Assignment history cannot be deleted.")
