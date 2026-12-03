# Initial Shipment aggregate persistence.
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Shipment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reference", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("source_authorization_ref", models.CharField(max_length=64, unique=True)),
                ("source_vendor_order_ref", models.CharField(max_length=64)),
                ("source_order_ref", models.CharField(max_length=64)),
                ("source_store_ref", models.CharField(max_length=64)),
                ("source_generation", models.PositiveIntegerField()),
                ("source_idempotency_key", models.CharField(max_length=128, unique=True)),
                ("source_snapshot_schema", models.CharField(max_length=100)),
                ("source_snapshot", models.JSONField()),
                ("source_snapshot_sha256", models.CharField(max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["created_at", "pk"],
                "indexes": [
                    models.Index(fields=["source_store_ref", "created_at"], name="log_ship_store_created_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(fields=("source_vendor_order_ref", "source_generation"), name="log_ship_vendor_gen_uniq"),
                    models.CheckConstraint(condition=models.Q(("source_generation__gte", 1)), name="log_ship_generation_positive"),
                ],
            },
        ),
    ]
