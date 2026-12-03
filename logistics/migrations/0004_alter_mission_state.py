from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("logistics", "0003_mission_offers_assignments")]
    operations = [
        migrations.AlterField(
            model_name="mission",
            name="state",
            field=models.CharField(
                choices=[
                    ("PREPARED", "Prepared"),
                    ("OFFERED", "Offered"),
                    ("ASSIGNED", "Assigned"),
                    ("CLOSED", "Closed"),
                    ("CANCELLED", "Cancelled"),
                ],
                default="PREPARED",
                max_length=16,
            ),
        ),
    ]
