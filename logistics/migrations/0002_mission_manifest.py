import uuid
from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
 dependencies=[("logistics","0001_initial")]
 operations=[
  migrations.CreateModel(name="Mission",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("reference",models.UUIDField(default=uuid.uuid4,editable=False,unique=True)),
   ("idempotency_key",models.CharField(max_length=128,unique=True)),
   ("state",models.CharField(choices=[("PREPARED","Prepared"),("CLOSED","Closed"),("CANCELLED","Cancelled")],default="PREPARED",max_length=16)),
   ("created_at",models.DateTimeField(auto_now_add=True))],options={"ordering":["created_at","pk"]}),
  migrations.CreateModel(name="MissionManifestRevision",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("reference",models.UUIDField(default=uuid.uuid4,editable=False,unique=True)),
   ("revision",models.PositiveIntegerField()),("manifest_snapshot",models.JSONField()),
   ("manifest_sha256",models.CharField(max_length=64)),("is_sealed",models.BooleanField(default=False)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
   ("mission",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="manifest_revisions",to="logistics.mission"))],
   options={"ordering":["mission_id","revision"],"constraints":[models.UniqueConstraint(fields=("mission","revision"),name="log_manifest_mission_rev_uniq"),models.CheckConstraint(condition=models.Q(("revision__gte",1)),name="log_manifest_revision_positive")]}),
  migrations.CreateModel(name="MissionManifestItem",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("position",models.PositiveIntegerField()),("shipment_reference",models.UUIDField()),
   ("shipment_source_snapshot_sha256",models.CharField(max_length=64)),
   ("manifest_revision",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="items",to="logistics.missionmanifestrevision")),
   ("shipment",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="mission_manifest_items",to="logistics.shipment"))],
   options={"ordering":["position","pk"],"constraints":[models.UniqueConstraint(fields=("manifest_revision","shipment"),name="log_manifest_shipment_uniq"),models.UniqueConstraint(fields=("manifest_revision","position"),name="log_manifest_position_uniq"),models.CheckConstraint(condition=models.Q(("position__gte",1)),name="log_manifest_position_positive")]})
 ]
