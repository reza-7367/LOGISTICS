# Extend Inbox receipt to persist sanitized quarantine records.
from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0008_orders_fulfillment_inbox"),
    ]

    operations = [
        migrations.AlterField(
            model_name="ordersfulfillmentinboxevent",
            name="vendor_order_ref",
            field=models.CharField(blank=True, default="", max_length=64),
        ),
        migrations.AlterField(
            model_name="ordersfulfillmentinboxevent",
            name="event_type",
            field=models.CharField(blank=True, default="", max_length=40),
        ),
        migrations.AlterField(
            model_name="ordersfulfillmentinboxevent",
            name="event_schema_version",
            field=models.CharField(blank=True, default="", max_length=16),
        ),
        migrations.AlterField(
            model_name="ordersfulfillmentinboxevent",
            name="occurred_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="ordersfulfillmentinboxevent",
            name="source_snapshot_schema",
            field=models.CharField(blank=True, default="", max_length=100),
        ),
        migrations.AlterField(
            model_name="ordersfulfillmentinboxevent",
            name="source_snapshot_sha256",
            field=models.CharField(blank=True, default="", max_length=64),
        ),
        migrations.AddField(
            model_name="ordersfulfillmentinboxevent",
            name="payload_redacted",
            field=models.BooleanField(default=False),
        ),
        migrations.RemoveConstraint(
            model_name="ordersfulfillmentinboxevent",
            name="log_inbox_auth_gen_life_uniq",
        ),
        migrations.AddConstraint(
            model_name="ordersfulfillmentinboxevent",
            constraint=models.UniqueConstraint(
                condition=~Q(status="QUARANTINED"),
                fields=("authorization_ref", "generation", "lifecycle_version"),
                name="log_inbox_auth_gen_life_uniq",
            ),
        ),
    ]
