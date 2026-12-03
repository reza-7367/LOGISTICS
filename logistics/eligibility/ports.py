"""Fail-closed port for source-owned Courier dispatch eligibility."""
from dataclasses import dataclass
from typing import Protocol
from django.core.exceptions import ValidationError

class EligibilityUnavailable(Exception):
    """No authoritative eligibility source is configured or reachable."""

class EligibilityRejected(ValidationError):
    """The authoritative assessment does not satisfy the dispatch contract."""

@dataclass(frozen=True)
class EligibilityRequest:
    mission_reference: str
    manifest_reference: str
    courier_principal_ref: str
    shipment_references: tuple[str, ...]

class CourierEligibilityProvider(Protocol):
    def assess(self, request: EligibilityRequest) -> dict:
        """Return the source-backed pinmarket.logistics.courier-eligibility/v1 snapshot."""

class UnconfiguredCourierEligibilityProvider:
    def assess(self, request: EligibilityRequest) -> dict:
        raise EligibilityUnavailable("Courier identity/admission/activation/vehicle and mission eligibility sources are not configured.")
