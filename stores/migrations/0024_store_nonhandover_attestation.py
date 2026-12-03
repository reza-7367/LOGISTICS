# Add append-only Store-side evidence for an exact non-handover assertion.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("stores", "0023_storereturnreceipt_storereturninspection"),
        ("orders", "0006_vendororderfulfillmentauthorization"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="StorePackageNonHandoverAttestation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("shipment_ref", models.CharField(max_length=128)),
                ("pickup_attempt_ref", models.CharField(max_length=128)),
                ("courier_principal_ref", models.CharField(max_length=128)),
                ("idempotency_key", models.CharField(max_length=128)),
                ("reason", models.CharField(max_length=1000)),
                ("attested_at", models.DateTimeField(auto_now_add=True)),
                ("attested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_package_nonhandover_attestations", to=settings.AUTH_USER_MODEL)),
                ("fulfillment_authorization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_nonhandover_attestations", to="orders.vendororderfulfillmentauthorization")),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="package_nonhandover_attestations", to="stores.store")),
            ],
            options={"ordering": ["attested_at", "pk"]},
        ),
        migrations.AddConstraint(
            model_name="storepackagenonhandoverattestation",
            constraint=models.UniqueConstraint(fields=("store", "shipment_ref", "pickup_attempt_ref"), name="uniq_store_nonhandover_attempt"),
        ),
        migrations.AddConstraint(
            model_name="storepackagenonhandoverattestation",
            constraint=models.UniqueConstraint(fields=("store", "idempotency_key"), name="uniq_store_nonhandover_key"),
        ),
    ]
