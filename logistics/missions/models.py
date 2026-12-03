import uuid
from django.core.exceptions import ValidationError
from django.db import models

class ImmutableMissionQuerySet(models.QuerySet):
    def update(self, **kwargs): raise ValidationError("Use Mission lifecycle services.")
    def delete(self): raise ValidationError("Mission history cannot be deleted.")
    def bulk_create(self, objs, **kwargs): raise ValidationError("Use Mission planning service.")
    def bulk_update(self, objs, fields, batch_size=None): raise ValidationError("Bulk updates are prohibited.")
class MissionManager(models.Manager.from_queryset(ImmutableMissionQuerySet)): pass

class Mission(models.Model):
    class State(models.TextChoices):
        PREPARED="PREPARED","Prepared"
        OFFERED="OFFERED","Offered"
        ASSIGNED="ASSIGNED","Assigned"
        CLOSED="CLOSED","Closed"
        CANCELLED="CANCELLED","Cancelled"
    reference=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    idempotency_key=models.CharField(max_length=128,unique=True)
    state=models.CharField(max_length=16,choices=State.choices,default=State.PREPARED)
    created_at=models.DateTimeField(auto_now_add=True)
    objects=MissionManager()
    class Meta: ordering=["created_at","pk"]
    IMMUTABLE=("reference","idempotency_key","created_at")
    def save(self,*args,**kwargs):
        if self.pk:
            old=type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE,"state").first()
            if old:
                if any(getattr(self,f)!=old[f] for f in self.IMMUTABLE): raise ValidationError("Mission identity is immutable.")
                if self.state!=old["state"]:
                    allowed={self.State.PREPARED:{self.State.OFFERED,self.State.CLOSED,self.State.CANCELLED},
                        self.State.OFFERED:{self.State.ASSIGNED,self.State.CLOSED,self.State.CANCELLED},
                        self.State.ASSIGNED:{self.State.CLOSED},self.State.CLOSED:set(),self.State.CANCELLED:set()}
                    if self.state not in allowed[old["state"]]: raise ValidationError("Invalid Mission lifecycle transition.")
                    if old["state"] == self.State.ASSIGNED and self.state == self.State.CLOSED:
                        from .dispatch_models import MissionAssignment
                        assignment = MissionAssignment.objects.filter(mission_id=self.pk).values("status").first()
                        if assignment is None or assignment["status"] != MissionAssignment.Status.CLOSED:
                            raise ValidationError("Assigned Mission cannot close before its Assignment is closed.")
        super().save(*args,**kwargs)
    def delete(self,*args,**kwargs): raise ValidationError("Mission history cannot be deleted.")

class ImmutableManifestRevisionQuerySet(models.QuerySet):
    def update(self, **kwargs): raise ValidationError("Mission manifest revisions are immutable.")
    def delete(self): raise ValidationError("Mission manifest history cannot be deleted.")
    def bulk_create(self, objs, **kwargs): raise ValidationError("Use the Mission planning service.")
    def bulk_update(self, objs, fields, batch_size=None): raise ValidationError("Mission manifest revisions cannot be bulk-updated.")
class ManifestRevisionManager(models.Manager.from_queryset(ImmutableManifestRevisionQuerySet)): pass

class MissionManifestRevision(models.Model):
    reference=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    mission=models.ForeignKey(Mission,on_delete=models.PROTECT,related_name="manifest_revisions")
    revision=models.PositiveIntegerField()
    manifest_snapshot=models.JSONField()
    manifest_sha256=models.CharField(max_length=64)
    is_sealed=models.BooleanField(default=False)
    created_at=models.DateTimeField(auto_now_add=True)
    objects=ManifestRevisionManager()
    class Meta:
        ordering=["mission_id","revision"]
        constraints=[models.UniqueConstraint(fields=["mission","revision"],name="log_manifest_mission_rev_uniq"),
            models.CheckConstraint(condition=models.Q(revision__gte=1),name="log_manifest_revision_positive")]
    IMMUTABLE=("reference","mission_id","revision","manifest_snapshot","manifest_sha256","created_at")
    def save(self,*args,**kwargs):
        if self.pk:
            old=type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE,"is_sealed").first()
            if old:
                if any(getattr(self,f)!=old[f] for f in self.IMMUTABLE): raise ValidationError("Manifest revision is immutable.")
                if old["is_sealed"] and not self.is_sealed: raise ValidationError("Sealed manifest cannot be unsealed.")
        super().save(*args,**kwargs)
    def delete(self,*args,**kwargs): raise ValidationError("Manifest history cannot be deleted.")

class ManifestItemQuerySet(models.QuerySet):
    def update(self,**kwargs): raise ValidationError("Manifest items are immutable.")
    def delete(self): raise ValidationError("Manifest items cannot be deleted.")
    def bulk_create(self,objs,**kwargs): raise ValidationError("Save items before sealing.")
    def bulk_update(self,objs,fields,batch_size=None): raise ValidationError("Manifest items are immutable.")
class ManifestItemManager(models.Manager.from_queryset(ManifestItemQuerySet)): pass

class MissionManifestItem(models.Model):
    manifest_revision=models.ForeignKey(MissionManifestRevision,on_delete=models.PROTECT,related_name="items")
    shipment=models.ForeignKey("logistics.Shipment",on_delete=models.PROTECT,related_name="mission_manifest_items")
    position=models.PositiveIntegerField()
    shipment_reference=models.UUIDField()
    shipment_source_snapshot_sha256=models.CharField(max_length=64)
    objects=ManifestItemManager()
    class Meta:
        ordering=["position","pk"]
        constraints=[models.UniqueConstraint(fields=["manifest_revision","shipment"],name="log_manifest_shipment_uniq"),
            models.UniqueConstraint(fields=["manifest_revision","position"],name="log_manifest_position_uniq"),
            models.CheckConstraint(condition=models.Q(position__gte=1),name="log_manifest_position_positive")]
    IMMUTABLE=("manifest_revision_id","shipment_id","position","shipment_reference","shipment_source_snapshot_sha256")
    def save(self,*args,**kwargs):
        if self.pk:
            old=type(self).objects.filter(pk=self.pk).values(*self.IMMUTABLE).first()
            if old and any(getattr(self,f)!=old[f] for f in self.IMMUTABLE): raise ValidationError("Manifest item is immutable.")
        else:
            if self.manifest_revision.is_sealed: raise ValidationError("Cannot add to sealed manifest.")
            if self.shipment_reference!=self.shipment.reference: raise ValidationError("Shipment reference mismatch.")
            if self.shipment_source_snapshot_sha256!=self.shipment.source_snapshot_sha256: raise ValidationError("Shipment source hash mismatch.")
        super().save(*args,**kwargs)
    def delete(self,*args,**kwargs): raise ValidationError("Manifest items cannot be deleted.")
