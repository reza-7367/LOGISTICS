# Persist a complete immutable Assignment-manifest snapshot in each Operations recovery audit.
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0012_courier_pickup_reconciliation_attestation"),
    ]

    operations = [
        migrations.AddField(
            model_name="logisticsoperationsrecoveryaudit",
            name="evidence_manifest",
            field=models.JSONField(default=dict),
        ),
    ]
