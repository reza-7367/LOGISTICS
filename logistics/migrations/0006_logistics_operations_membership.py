from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("logistics", "0005_pickup_custody"),
    ]

    operations = [
        migrations.CreateModel(
            name="LogisticsOperationsMembership",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("role", models.CharField(choices=[
                    ("LOGISTICS_ADMIN", "Logistics Admin"),
                    ("DISPATCH_OPERATOR", "Dispatch Operator"),
                    ("DISPATCH_SUPERVISOR", "Dispatch Supervisor"),
                    ("LOGISTICS_AUDITOR", "Logistics Auditor"),
                ], max_length=32)),
                ("is_active", models.BooleanField(default=True)),
                ("granted_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="logistics_operations_membership",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "ordering": ["granted_at", "pk"],
                "indexes": [
                    models.Index(fields=["role", "is_active"], name="log_ops_role_active_idx"),
                ],
            },
        ),
    ]
