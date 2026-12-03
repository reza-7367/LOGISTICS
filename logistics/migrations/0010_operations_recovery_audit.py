# Persist immutable Operations evidence for Inbox recovery decisions.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0009_inbox_quarantine_support"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LogisticsOperationsRecoveryAudit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("actor_role", models.CharField(max_length=32)),
                ("action_code", models.CharField(max_length=64)),
                ("outcome", models.CharField(max_length=80)),
                ("assignment_reference", models.UUIDField()),
                ("mission_reference", models.UUIDField()),
                ("shipment_reference", models.UUIDField()),
                ("reason", models.CharField(max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="logistics_recovery_actions", to=settings.AUTH_USER_MODEL)),
                ("inbox_event", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="recovery_audit", to="logistics.ordersfulfillmentinboxevent")),
            ],
            options={"ordering": ["created_at", "pk"]},
        ),
    ]
