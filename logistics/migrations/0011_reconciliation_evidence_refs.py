# Persist exact physical-evidence references in Operations recovery audit.
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0010_operations_recovery_audit"),
    ]

    operations = [
        migrations.AddField(
            model_name="logisticsoperationsrecoveryaudit",
            name="pickup_attempt_reference",
            field=models.UUIDField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="logisticsoperationsrecoveryaudit",
            name="store_evidence_reference",
            field=models.CharField(blank=True, default="", max_length=128),
        ),
        migrations.AddField(
            model_name="logisticsoperationsrecoveryaudit",
            name="courier_evidence_reference",
            field=models.CharField(blank=True, default="", max_length=128),
        ),
    ]
