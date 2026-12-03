"""Explicit model-registration facade for the Logistics Django app."""
from logistics.missions.models import Mission,MissionManifestItem,MissionManifestRevision  # noqa: F401
from logistics.missions.dispatch_models import MissionAssignment,MissionOffer  # noqa: F401
from logistics.shipments.models import Shipment  # noqa: F401
from logistics.integrations.models import OrdersFulfillmentInboxEvent  # noqa: F401
from logistics.pickup.models import PickupAttempt, CourierReceipt, ShipmentCustody, CourierPickupReconciliationAttestation  # noqa: F401
from logistics.pickup.handoff_models import CourierCustodyHandoff, CourierCustodyHandoffAssertion, CourierCustodyTransfer  # noqa: F401
from logistics.operations.models import LogisticsOperationsMembership  # noqa: F401
