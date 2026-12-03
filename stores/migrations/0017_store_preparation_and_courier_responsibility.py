from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stores", "0016_store_coordinates_check_not_valid"),
    ]

    operations = [
        migrations.AddField(
            model_name="store",
            name="preparation_minutes",
            field=models.PositiveSmallIntegerField(
                blank=True,
                null=True,
                verbose_name="زمان آماده‌سازی سفارش (دقیقه)",
            ),
        ),
        migrations.AddField(
            model_name="store",
            name="courier_responsibility",
            field=models.CharField(
                blank=True,
                choices=[
                    ("STORE", "پیک فروشگاه"),
                    ("PINMARKET", "پیک پین‌مارکت"),
                ],
                max_length=16,
                null=True,
                verbose_name="مسئول تحویل",
            ),
        ),
    ]
