from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("stores", "0018_storecouriernomination"),
    ]

    operations = [
        migrations.CreateModel(
            name="StorePackageHandover",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("shipment_ref", models.CharField(max_length=128, verbose_name="شناسه مرجع مرسوله")),
                ("pickup_attempt_ref", models.CharField(max_length=128, verbose_name="شناسه تلاش دریافت")),
                ("courier_principal_ref", models.CharField(max_length=128, verbose_name="شناسه مرجع پیک")),
                ("idempotency_key", models.CharField(max_length=128, verbose_name="کلید تکرارناپذیری")),
                ("handed_over_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان تحویل بسته")),
                ("handed_over_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_package_handovers", to=settings.AUTH_USER_MODEL, verbose_name="تحویل‌دهنده مجاز فروشگاه")),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="package_handovers", to="stores.store", verbose_name="فروشگاه")),
            ],
            options={
                "verbose_name": "تأیید تحویل بسته فروشگاه",
                "verbose_name_plural": "تأییدهای تحویل بسته فروشگاه",
                "ordering": ["-handed_over_at", "-pk"],
            },
        ),
        migrations.AddConstraint(
            model_name="storepackagehandover",
            constraint=models.UniqueConstraint(fields=("store", "shipment_ref", "pickup_attempt_ref"), name="uniq_store_shipment_attempt"),
        ),
        migrations.AddConstraint(
            model_name="storepackagehandover",
            constraint=models.UniqueConstraint(fields=("store", "idempotency_key"), name="uniq_store_handover_key"),
        ),
        migrations.AddIndex(
            model_name="storepackagehandover",
            index=models.Index(fields=["store", "-handed_over_at"], name="store_handover_recent_idx"),
        ),
    ]
