# Generated for the durable Orders fulfillment Inbox.
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models
import uuid


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0007_shipment_authorization_uuid"),
    ]

    operations = [
        migrations.CreateModel(
            name="OrdersFulfillmentInboxEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_id", models.UUIDField(editable=False, unique=True)),
                ("authorization_ref", models.UUIDField()),
                ("vendor_order_ref", models.CharField(max_length=64)),
                ("generation", models.PositiveIntegerField()),
                ("lifecycle_version", models.PositiveSmallIntegerField()),
                ("event_type", models.CharField(max_length=40)),
                ("event_schema_version", models.CharField(max_length=16)),
                ("occurred_at", models.DateTimeField()),
                ("source_snapshot_schema", models.CharField(max_length=100)),
                ("source_snapshot_sha256", models.CharField(max_length=64)),
                ("payload", models.JSONField()),
                ("payload_sha256", models.CharField(max_length=64)),
                ("status", models.CharField(
                    choices=[
                        ("RECEIVED", "دریافت‌شده"),
                        ("PROCESSING", "در حال پردازش"),
                        ("PROCESSED", "پردازش‌شده"),
                        ("RETRY", "تلاش مجدد"),
                        ("QUARANTINED", "قرنطینه"),
                        ("RECONCILIATION_REQUIRED", "نیازمند تطبیق"),
                    ],
                    default="RECEIVED",
                    max_length=32,
                )),
                ("attempt_count", models.PositiveIntegerField(default=0)),
                ("available_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("lease_token", models.UUIDField(blank=True, null=True)),
                ("lease_expires_at", models.DateTimeField(blank=True, null=True)),
                ("received_at", models.DateTimeField(auto_now_add=True)),
                ("processed_at", models.DateTimeField(blank=True, null=True)),
                ("last_error_code", models.CharField(blank=True, default="", max_length=80)),
                ("result_code", models.CharField(blank=True, default="", max_length=80)),
                ("shipment_reference", models.UUIDField(blank=True, null=True)),
            ],
            options={
                "ordering": ["received_at", "pk"],
            },
        ),
        migrations.AddConstraint(
            model_name="ordersfulfillmentinboxevent",
            constraint=models.UniqueConstraint(
                fields=("authorization_ref", "generation", "lifecycle_version"),
                name="log_inbox_auth_gen_life_uniq",
            ),
        ),
        migrations.AddIndex(
            model_name="ordersfulfillmentinboxevent",
            index=models.Index(
                fields=["status", "available_at", "received_at"],
                name="log_inbox_status_due_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="ordersfulfillmentinboxevent",
            index=models.Index(
                fields=["authorization_ref", "generation"],
                name="log_inbox_auth_gen_idx",
            ),
        ),
    ]
