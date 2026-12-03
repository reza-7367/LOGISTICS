from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("orders", "0005_vendororder_cancel_reason"),
    ]

    operations = [
        migrations.CreateModel(
            name="VendorOrderFulfillmentAuthorization",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("generation", models.PositiveIntegerField(verbose_name="نسل مجوز انجام")),
                ("idempotency_key", models.CharField(max_length=128, unique=True, verbose_name="کلید یکتای عملیات")),
                ("status", models.CharField(choices=[("ACTIVE", "فعال"), ("REVOKED", "لغوشده")], default="ACTIVE", max_length=12, verbose_name="وضعیت مجوز")),
                ("snapshot", models.JSONField(verbose_name="تصویر ثابت اطلاعات انجام سفارش")),
                ("snapshot_sha256", models.CharField(max_length=64, verbose_name="هش تصویر ثابت")),
                ("authorized_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان صدور")),
                ("revoked_at", models.DateTimeField(blank=True, null=True, verbose_name="زمان لغو")),
                ("revocation_reason", models.CharField(blank=True, default="", max_length=300, verbose_name="علت لغو")),
                ("authorized_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="issued_vendor_order_fulfillment_authorizations", to=settings.AUTH_USER_MODEL, verbose_name="صادرکننده مجوز")),
                ("revoked_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="revoked_vendor_order_fulfillment_authorizations", to=settings.AUTH_USER_MODEL, verbose_name="لغوکننده مجوز")),
                ("vendor_order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="fulfillment_authorizations", to="orders.vendororder", verbose_name="مرسوله فروشگاهی")),
            ],
            options={
                "verbose_name": "مجوز انجام مرسوله",
                "verbose_name_plural": "مجوزهای انجام مرسوله",
                "ordering": ["vendor_order_id", "-generation"],
            },
        ),
        migrations.AddConstraint(
            model_name="vendororderfulfillmentauthorization",
            constraint=models.UniqueConstraint(fields=("vendor_order", "generation"), name="unique_vendor_order_fulfillment_generation"),
        ),
        migrations.AddConstraint(
            model_name="vendororderfulfillmentauthorization",
            constraint=models.UniqueConstraint(condition=models.Q(("status", "ACTIVE")), fields=("vendor_order",), name="unique_active_vendor_order_fulfillment_authorization"),
        ),
    ]
