from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("stores", "0017_store_preparation_and_courier_responsibility"),
    ]

    operations = [
        migrations.CreateModel(
            name="StoreCourierNomination",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("courier_principal_ref", models.CharField(max_length=128, verbose_name="شناسه مرجع پیک در PinMarket")),
                ("version", models.PositiveIntegerField(verbose_name="نسخه معرفی")),
                ("status", models.CharField(choices=[("ACTIVE", "فعال"), ("REPLACED", "جایگزین‌شده"), ("REVOKED", "لغوشده")], default="ACTIVE", max_length=12, verbose_name="وضعیت")),
                ("nominated_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان معرفی")),
                ("revoked_at", models.DateTimeField(blank=True, null=True, verbose_name="زمان لغو")),
                ("nominated_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_courier_nominations", to=settings.AUTH_USER_MODEL, verbose_name="معرفی‌کننده")),
                ("revoked_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="revoked_store_courier_nominations", to=settings.AUTH_USER_MODEL, verbose_name="لغوکننده")),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="courier_nominations", to="stores.store", verbose_name="فروشگاه")),
                ("superseded_by", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="supersedes", to="stores.storecouriernomination", verbose_name="نسخه جایگزین")),
            ],
            options={
                "verbose_name": "معرفی پیک فروشگاه",
                "verbose_name_plural": "معرفی‌های پیک فروشگاه",
                "ordering": ["store_id", "-version"],
            },
        ),
        migrations.AddConstraint(
            model_name="storecouriernomination",
            constraint=models.UniqueConstraint(fields=("store", "version"), name="unique_store_courier_nomination_version"),
        ),
        migrations.AddConstraint(
            model_name="storecouriernomination",
            constraint=models.UniqueConstraint(condition=models.Q(("status", "ACTIVE")), fields=("store",), name="unique_active_store_courier_nomination"),
        ),

    ]
