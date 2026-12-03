import uuid

from django.db import migrations, models
from django.utils import timezone
import django.db.models.deletion


NAMESPACE = uuid.UUID("8e1c2a70-3c9b-4b2d-9f31-1f30f9b9d1a4")


def backfill_authorization_references(apps, schema_editor):
    Authorization = apps.get_model("orders", "VendorOrderFulfillmentAuthorization")
    alias = schema_editor.connection.alias
    batch = []
    for authorization in Authorization.objects.using(alias).filter(reference__isnull=True).iterator():
        authorization.reference = uuid.uuid5(
            NAMESPACE,
            f"pinmarket:orders:vendor-order-fulfillment-authorization:{authorization.pk}",
        )
        batch.append(authorization)
        if len(batch) >= 1000:
            Authorization.objects.using(alias).bulk_update(batch, ["reference"], batch_size=1000)
            batch = []
    if batch:
        Authorization.objects.using(alias).bulk_update(batch, ["reference"], batch_size=1000)
    if Authorization.objects.using(alias).filter(reference__isnull=True).exists():
        raise RuntimeError("Authorization UUID backfill left null references; migration stopped.")


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0006_vendororderfulfillmentauthorization"),
    ]

    operations = [
        migrations.AddField(
            model_name="vendororderfulfillmentauthorization",
            name="reference",
            field=models.UUIDField(null=True, editable=False),
        ),
        migrations.RunPython(backfill_authorization_references, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="vendororderfulfillmentauthorization",
            name="reference",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.CreateModel(
            name="VendorOrderFulfillmentOutboxEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("authorization_ref", models.UUIDField()),
                ("vendor_order_ref", models.CharField(max_length=64)),
                ("generation", models.PositiveIntegerField()),
                ("lifecycle_version", models.PositiveSmallIntegerField()),
                ("event_type", models.CharField(max_length=40)),
                ("event_schema_version", models.CharField(default="1.0", max_length=16)),
                ("occurred_at", models.DateTimeField()),
                ("source_snapshot_schema", models.CharField(max_length=100)),
                ("source_snapshot_sha256", models.CharField(max_length=64)),
                ("payload", models.JSONField()),
                ("payload_sha256", models.CharField(max_length=64)),
                ("status", models.CharField(choices=[("PENDING", "در انتظار انتشار"), ("LEASED", "در اختیار ناشر"), ("PUBLISHED", "منتشرشده"), ("RETRY", "تلاش مجدد"), ("QUARANTINED", "قرنطینه")], default="PENDING", max_length=16)),
                ("attempt_count", models.PositiveIntegerField(default=0)),
                ("available_at", models.DateTimeField(default=timezone.now)),
                ("lease_token", models.UUIDField(blank=True, null=True)),
                ("lease_expires_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("published_at", models.DateTimeField(blank=True, null=True)),
                ("last_error_code", models.CharField(blank=True, default="", max_length=80)),
                ("authorization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="outbox_events", to="orders.vendororderfulfillmentauthorization")),
            ],
            options={
                "ordering": ["created_at", "pk"],
            },
        ),
        migrations.AddConstraint(
            model_name="vendororderfulfillmentoutboxevent",
            constraint=models.UniqueConstraint(fields=("authorization", "lifecycle_version"), name="ord_outbox_auth_version_uniq"),
        ),
        migrations.AddIndex(
            model_name="vendororderfulfillmentoutboxevent",
            index=models.Index(fields=["status", "available_at", "created_at"], name="ord_outbox_status_due_idx"),
        ),
        migrations.AddIndex(
            model_name="vendororderfulfillmentoutboxevent",
            index=models.Index(fields=["authorization_ref", "generation", "lifecycle_version"], name="ord_outbox_auth_gen_idx"),
        ),
    ]
