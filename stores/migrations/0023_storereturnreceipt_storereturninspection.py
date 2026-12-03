# Generated manually for the Store return receipt/inspection source slice.
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("stores", "0022_store_operating_hours_revision"),
        ("orders", "0006_vendororderfulfillmentauthorization"),
    ]

    operations = [
        migrations.CreateModel(
            name="StoreReturnReceipt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("shipment_ref", models.CharField(max_length=128, verbose_name="شناسه مرجع مرسوله")),
                ("return_attempt_ref", models.CharField(max_length=128, verbose_name="شناسه تلاش بازگشت")),
                ("idempotency_key", models.CharField(max_length=128, verbose_name="کلید تکرارناپذیری")),
                ("received_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان دریافت بازگشت")),
                ("fulfillment_authorization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_return_receipts", to="orders.vendororderfulfillmentauthorization", verbose_name="نسل مجوز انجام")),
                ("received_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_return_receipts", to="accounts.user", verbose_name="دریافت‌کننده بازگشت")),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="return_receipts", to="stores.store", verbose_name="فروشگاه")),
                ("vendor_order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_return_receipts", to="orders.vendororder", verbose_name="مرسوله فروشگاهی")),
            ],
            options={"verbose_name": "رسید دریافت مرجوعی فروشگاه", "verbose_name_plural": "رسیدهای دریافت مرجوعی فروشگاه", "ordering": ["-received_at", "-pk"]},
        ),
        migrations.CreateModel(
            name="StoreReturnInspection",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("result", models.CharField(choices=[("PASSED", "بازگشت قابل قبول"), ("FAILED", "بازگشت غیرقابل قبول")], max_length=8, verbose_name="نتیجه بازرسی")),
                ("inspected_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان بازرسی")),
                ("idempotency_key", models.CharField(max_length=128, unique=True, verbose_name="کلید تکرارناپذیری")),
                ("inspected_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_return_inspections", to="accounts.user", verbose_name="بازرس مرجوعی")),
                ("receipt", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="inspection", to="stores.storereturnreceipt", verbose_name="رسید دریافت مرجوعی")),
            ],
            options={"verbose_name": "بازرسی مرجوعی فروشگاه", "verbose_name_plural": "بازرسی‌های مرجوعی فروشگاه", "ordering": ["-inspected_at", "-pk"]},
        ),
        migrations.AddConstraint(
            model_name="storereturnreceipt",
            constraint=models.UniqueConstraint(fields=("store", "shipment_ref", "return_attempt_ref"), name="uniq_store_return_attempt"),
        ),
        migrations.AddConstraint(
            model_name="storereturnreceipt",
            constraint=models.UniqueConstraint(fields=("store", "idempotency_key"), name="uniq_store_return_key"),
        ),
    ]
