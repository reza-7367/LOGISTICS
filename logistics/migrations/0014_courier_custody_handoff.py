# Courier-to-Courier Custody handoff evidence and immutable transfer lineage.
import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0013_recovery_evidence_manifest"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CourierCustodyHandoff",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reference", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("releasing_courier_principal_ref", models.CharField(max_length=128)),
                ("receiving_courier_principal_ref", models.CharField(max_length=128)),
                ("idempotency_key", models.CharField(max_length=128, unique=True)),
                ("status", models.CharField(choices=[("PENDING", "Pending"), ("REVIEW_REQUIRED", "Review required"), ("COMPLETED", "Completed")], default="PENDING", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("initiated_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="initiated_custody_handoffs", to=settings.AUTH_USER_MODEL)),
                ("receiving_assignment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="received_custody_handoffs", to="logistics.missionassignment")),
                ("shipment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="courier_custody_handoffs", to="logistics.shipment")),
                ("source_assignment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="released_custody_handoffs", to="logistics.missionassignment")),
                ("source_custody", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="handoffs", to="logistics.shipmentcustody")),
            ],
            options={"ordering": ["created_at", "pk"]},
        ),
        migrations.CreateModel(
            name="CourierCustodyHandoffAssertion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("RELEASE", "Release by current holder"), ("RECEIPT", "Receipt by named receiver")], max_length=8)),
                ("courier_principal_ref", models.CharField(max_length=128)),
                ("idempotency_key", models.CharField(max_length=128, unique=True)),
                ("request_sha256", models.CharField(max_length=64)),
                ("asserted_at", models.DateTimeField(auto_now_add=True)),
                ("asserted_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="courier_custody_handoff_assertions", to=settings.AUTH_USER_MODEL)),
                ("handoff", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="assertions", to="logistics.couriercustodyhandoff")),
                ("shipment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="custody_handoff_assertions", to="logistics.shipment")),
            ],
            options={"ordering": ["asserted_at", "pk"]},
        ),
        migrations.CreateModel(
            name="CourierCustodyTransfer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sequence", models.PositiveIntegerField()),
                ("from_courier_principal_ref", models.CharField(max_length=128)),
                ("to_courier_principal_ref", models.CharField(max_length=128)),
                ("completed_at", models.DateTimeField(auto_now_add=True)),
                ("handoff", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="transfer", to="logistics.couriercustodyhandoff")),
                ("prior_custody", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="first_courier_transfer", to="logistics.shipmentcustody")),
                ("prior_transfer", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="next_transfer", to="logistics.couriercustodytransfer")),
                ("receiving_assignment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="custody_transfers_received", to="logistics.missionassignment")),
                ("releasing_assignment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="custody_transfers_released", to="logistics.missionassignment")),
                ("shipment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="custody_transfers", to="logistics.shipment")),
            ],
            options={"ordering": ["shipment_id", "sequence"]},
        ),
        migrations.AddField(
            model_name="couriercustodyhandoff", name="predecessor_transfer",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="successor_handoffs", to="logistics.couriercustodytransfer"),
        ),
        migrations.AddConstraint(model_name="couriercustodyhandoff", constraint=models.UniqueConstraint(condition=models.Q(("status__in", ["PENDING", "REVIEW_REQUIRED"])), fields=("shipment",), name="log_handoff_one_open_ship")),
        migrations.AddIndex(model_name="couriercustodyhandoff", index=models.Index(fields=["shipment", "status"], name="log_handoff_ship_status_idx")),
        migrations.AddConstraint(model_name="couriercustodyhandoffassertion", constraint=models.UniqueConstraint(fields=("handoff", "kind"), name="log_handoff_assertion_kind_uniq")),
        migrations.AddConstraint(model_name="couriercustodytransfer", constraint=models.UniqueConstraint(fields=("shipment", "sequence"), name="log_handoff_ship_sequence_uniq")),
        migrations.AddConstraint(model_name="couriercustodytransfer", constraint=models.CheckConstraint(condition=models.Q(models.Q(("prior_custody__isnull", False), ("prior_transfer__isnull", True)), models.Q(("prior_custody__isnull", True), ("prior_transfer__isnull", False)), _connector="OR"), name="log_handoff_exact_predecessor")),
        migrations.AddConstraint(model_name="couriercustodytransfer", constraint=models.CheckConstraint(condition=models.Q(("sequence__gte", 1)), name="log_handoff_sequence_positive")),
    ]
