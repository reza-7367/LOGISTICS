import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("logistics", "0004_alter_mission_state"),
    ]

    operations = [
        migrations.CreateModel(
            name="PickupAttempt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reference", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("courier_principal_ref", models.CharField(max_length=128)),
                ("idempotency_key", models.CharField(max_length=128, unique=True)),
                ("arrived_at", models.DateTimeField(auto_now_add=True)),
                ("arrived_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="logistics_pickup_arrivals", to=settings.AUTH_USER_MODEL)),
                ("assignment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pickup_attempts", to="logistics.missionassignment")),
                ("shipment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pickup_attempts", to="logistics.shipment")),
            ],
            options={"ordering": ["arrived_at", "pk"], "indexes": [models.Index(fields=["shipment", "arrived_at"], name="log_pickup_ship_arrived_idx")]},
        ),
        migrations.CreateModel(
            name="CourierReceipt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("store_handover_ref", models.CharField(max_length=128)),
                ("idempotency_key", models.CharField(max_length=128, unique=True)),
                ("received_at", models.DateTimeField(auto_now_add=True)),
                ("pickup_attempt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="courier_receipt", to="logistics.pickupattempt")),
                ("received_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="logistics_pickup_receipts", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["received_at", "pk"]},
        ),
        migrations.CreateModel(
            name="ShipmentCustody",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("courier_principal_ref", models.CharField(max_length=128)),
                ("store_handover_ref", models.CharField(max_length=128)),
                ("confirmed_at", models.DateTimeField(auto_now_add=True)),
                ("assignment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="shipment_custodies", to="logistics.missionassignment")),
                ("courier_receipt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="confirmed_custody", to="logistics.courierreceipt")),
                ("pickup_attempt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="confirmed_custody", to="logistics.pickupattempt")),
                ("shipment", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="custody", to="logistics.shipment")),
            ],
            options={"ordering": ["confirmed_at", "pk"]},
        ),
    ]
