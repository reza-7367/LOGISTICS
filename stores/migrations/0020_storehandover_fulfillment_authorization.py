from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0006_vendororderfulfillmentauthorization"),
        ("stores", "0019_storepackagehandover"),
    ]

    operations = [
        migrations.AddField(
            model_name="storepackagehandover",
            name="fulfillment_authorization",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="store_package_handovers",
                to="orders.vendororderfulfillmentauthorization",
                verbose_name="نسل مجوز انجام مرسوله",
            ),
        ),
    ]
