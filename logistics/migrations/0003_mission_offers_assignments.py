import uuid
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
 dependencies=[("logistics","0002_mission_manifest")]
 operations=[
  migrations.CreateModel(name="MissionOffer",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("reference",models.UUIDField(default=uuid.uuid4,editable=False,unique=True)),
   ("courier_principal_ref",models.CharField(max_length=128)),("idempotency_key",models.CharField(max_length=128,unique=True)),
   ("eligibility_snapshot",models.JSONField()),("eligibility_sha256",models.CharField(max_length=64)),("expires_at",models.DateTimeField()),
   ("status",models.CharField(choices=[("ISSUED","Issued"),("ACCEPTED","Accepted"),("DECLINED","Declined"),("EXPIRED","Expired"),("WITHDRAWN","Withdrawn"),("DELIVERY_UNKNOWN","Delivery unknown")],default="ISSUED",max_length=20)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
   ("manifest_revision",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="offers",to="logistics.missionmanifestrevision")),
   ("mission",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="offers",to="logistics.mission"))],
   options={"ordering":["created_at","pk"],"indexes":[models.Index(fields=["mission","status"],name="log_offer_mission_status_idx")]}),
  migrations.CreateModel(name="MissionAssignment",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("reference",models.UUIDField(default=uuid.uuid4,editable=False,unique=True)),
   ("courier_principal_ref",models.CharField(max_length=128)),("idempotency_key",models.CharField(max_length=128,unique=True)),
   ("acceptance_sha256",models.CharField(max_length=64)),
   ("status",models.CharField(choices=[("ACCEPTED","Accepted"),("ACTIVE","Active"),("CLOSING","Closing"),("CLOSED","Closed"),("RECONCILIATION_REQUIRED","Reconciliation required")],default="ACCEPTED",max_length=24)),
   ("accepted_at",models.DateTimeField(auto_now_add=True)),
   ("manifest_revision",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="assignments",to="logistics.missionmanifestrevision")),
   ("mission",models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,related_name="assignment",to="logistics.mission")),
   ("offer",models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,related_name="assignment",to="logistics.missionoffer"))],
   options={"ordering":["accepted_at","pk"],"indexes":[models.Index(fields=["courier_principal_ref","status"],name="log_assign_courier_status_idx")]})
 ]
