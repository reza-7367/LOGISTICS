"""Compatibility layer for the legacy Iran-scoped routing contract."""
from geo.routing import (
    LatLng,
    RouteResult,
    RoutingError,
    RoutingProvider,
    RoutingUnavailable,
    StraightLineProvider as _GenericStraightLineProvider,
)
from common.geo import in_iran


class StraightLineProvider(_GenericStraightLineProvider):
    """Generic Geo provider restricted to Iran for legacy callers."""

    def route(self, origin: LatLng, destination: LatLng) -> RouteResult:
        for label, point in (("origin", origin), ("destination", destination)):
            lat, lng = point
            if not in_iran(lat, lng):
                raise ValueError(
                    f"{label} باید یک نقطه‌ی معتبر داخل محدوده‌ی ایران باشد: {point!r}"
                )
        return super().route(origin, destination)


__all__ = [
    "LatLng",
    "RouteResult",
    "RoutingError",
    "RoutingProvider",
    "RoutingUnavailable",
    "StraightLineProvider",
]
