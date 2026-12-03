# Add immutable assigned-Courier physical reconciliation attestations.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0011_reconciliation_evidence_refs"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CourierPickupReconciliationAttestation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("courier_principal_ref", models.CharField(max_length=128)),
                ("outcome", models.CharField(choices=[("RECEIVED", "Courier confirms package received"), ("NOT_RECEIVED", "Courier confirms package not received")], max_length=16)),
                ("idempotency_key", models.CharField(max_length=128, unique=True)),
                ("reason", models.CharField(max_length=1000)),
                ("attested_at", models.DateTimeField(auto_now_add=True)),
                ("attested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="courier_pickup_reconciliation_attestations", to=settings.AUTH_USER_MODEL)),
                ("pickup_attempt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_attestation", to="logistics.pickupattempt")),
            ],
            options={"ordering": ["attested_at", "pk"]},
        ),
    ]
