"""Backfill stable Orders authorization UUIDs onto existing Shipments."""
from django.db import migrations, models


def backfill_shipment_authorization_uuids(apps, schema_editor):
    Shipment = apps.get_model("logistics", "Shipment")
    Authorization = apps.get_model("orders", "VendorOrderFulfillmentAuthorization")
    alias = schema_editor.connection.alias
    seen = set()
    batch = []

    for shipment in Shipment.objects.using(alias).all().iterator(chunk_size=500):
        legacy_ref = shipment.source_authorization_ref
        try:
            authorization_pk = int(legacy_ref)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                f"Shipment {shipment.pk} has a non-numeric legacy authorization reference."
            ) from exc
        if str(authorization_pk) != str(legacy_ref):
            raise RuntimeError(
                f"Shipment {shipment.pk} has a non-canonical legacy authorization reference."
            )
        authorization_uuid = (
            Authorization.objects.using(alias)
            .filter(pk=authorization_pk)
            .values_list("reference", flat=True)
            .first()
        )
        if authorization_uuid is None:
            raise RuntimeError(
                f"Shipment {shipment.pk} legacy authorization reference {legacy_ref!r} "
                "does not map to an Orders authorization; migration stopped."
            )
        if authorization_uuid in seen:
            raise RuntimeError(
                "Multiple Shipments map to the same Orders authorization UUID; migration stopped."
            )
        seen.add(authorization_uuid)
        shipment.source_authorization_uuid_ref = authorization_uuid
        batch.append(shipment)
        if len(batch) >= 500:
            Shipment.objects.using(alias).bulk_update(
                batch, ["source_authorization_uuid_ref"], batch_size=500
            )
            batch = []

    if batch:
        Shipment.objects.using(alias).bulk_update(
            batch, ["source_authorization_uuid_ref"], batch_size=500
        )
    if Shipment.objects.using(alias).filter(source_authorization_uuid_ref__isnull=True).exists():
        raise RuntimeError("Shipment stable authorization UUID backfill left null rows; migration stopped.")


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0006_logistics_operations_membership"),
        ("orders", "0007_authorization_reference_and_outbox"),
    ]

    operations = [
        migrations.AddField(
            model_name="shipment",
            name="source_authorization_uuid_ref",
            field=models.UUIDField(null=True, editable=False),
        ),
        migrations.RunPython(
            backfill_shipment_authorization_uuids,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="shipment",
            name="source_authorization_uuid_ref",
            field=models.UUIDField(editable=False, unique=True),
        ),
    ]
