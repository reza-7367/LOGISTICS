from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("orders", "0006_vendororderfulfillmentauthorization"),
        ("stores", "0020_storehandover_fulfillment_authorization"),
    ]

    operations = [
        migrations.CreateModel(
            name="StoreOrderReadiness",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("revision", models.PositiveIntegerField(verbose_name="نسخه آمادگی")),
                ("status", models.CharField(choices=[("READY", "آماده تحویل"), ("NOT_READY", "هنوز آماده نیست")], max_length=12, verbose_name="وضعیت آمادگی")),
                ("idempotency_key", models.CharField(max_length=128, verbose_name="کلید تکرارناپذیری")),
                ("recorded_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان ثبت")),
                ("fulfillment_authorization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_readiness_events", to="orders.vendororderfulfillmentauthorization", verbose_name="نسل مجوز انجام مرسوله")),
                ("recorded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_order_readiness_events", to=settings.AUTH_USER_MODEL, verbose_name="ثبت‌کننده")),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="order_readiness_events", to="stores.store", verbose_name="فروشگاه")),
            ],
            options={
                "verbose_name": "رویداد آمادگی مرسوله فروشگاه",
                "verbose_name_plural": "رویدادهای آمادگی مرسوله فروشگاه",
                "ordering": ["fulfillment_authorization_id", "-revision"],
            },
        ),
        migrations.AddConstraint(
            model_name="storeorderreadiness",
            constraint=models.UniqueConstraint(fields=("fulfillment_authorization", "revision"), name="uniq_store_readiness_auth_revision"),
        ),
        migrations.AddConstraint(
            model_name="storeorderreadiness",
            constraint=models.UniqueConstraint(fields=("store", "idempotency_key"), name="uniq_store_readiness_key"),
        ),
        migrations.AddIndex(
            model_name="storeorderreadiness",
            index=models.Index(fields=["fulfillment_authorization", "-revision"], name="store_ready_latest_idx"),
        ),
    ]
