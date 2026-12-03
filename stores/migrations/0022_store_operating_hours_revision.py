# Generated manually for SI-01 operating-hours source revision.
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("stores", "0021_storeorderreadiness"),
    ]

    operations = [
        migrations.AddField(
            model_name="store",
            name="operating_hours_revision",
            field=models.PositiveIntegerField(default=1, verbose_name="نسخه ساعات کاری"),
        ),
    ]
