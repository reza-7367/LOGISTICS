"""Shipment-scoped accepted Assignment lineage for sequential Courier handoffs."""
from logistics.missions.dispatch_models import MissionAssignment
from logistics.pickup.models import ShipmentCustody
from logistics.pickup.handoff_models import CourierCustodyTransfer


def custody_assignment_lineage_ids(shipment):
    """Return accepted Assignment ids already in the physical Custody chain.

    An active current-holder Assignment may coexist with exactly one next-leg
    Assignment for the same Shipment. Prior assignments remain historical and
    are recognized only because they occur in the immutable Custody lineage.
    """
    root = ShipmentCustody.objects.filter(shipment=shipment).first()
    if root is None:
        return set()
    latest = CourierCustodyTransfer.objects.filter(shipment=shipment).order_by("-sequence", "-pk").first()
    current_assignment_id = latest.receiving_assignment_id if latest else root.assignment_id
    current = MissionAssignment.objects.filter(pk=current_assignment_id).first()
    if current is None or current.status not in {MissionAssignment.Status.ACCEPTED, MissionAssignment.Status.ACTIVE}:
        return set()
    ids = {root.assignment_id}
    for transfer in CourierCustodyTransfer.objects.filter(shipment=shipment).values(
        "releasing_assignment_id", "receiving_assignment_id"
    ):
        ids.add(transfer["releasing_assignment_id"])
        ids.add(transfer["receiving_assignment_id"])
    return ids
