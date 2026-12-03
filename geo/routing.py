"""Generic routing contracts and straight-line reference provider."""
import math
from dataclasses import dataclass
from typing import Optional, Protocol, Tuple

from .distance import haversine_km

LatLng = Tuple[float, float]


class RoutingError(Exception):
    pass


class RoutingUnavailable(RoutingError):
    pass


@dataclass(frozen=True)
class RouteResult:
    distance_km: float
    duration_min: Optional[float]
    source: str


class RoutingProvider(Protocol):
    name: str

    def route(self, origin: LatLng, destination: LatLng) -> RouteResult:
        ...


def _validate(point: LatLng, label: str) -> None:
    lat, lng = point
    if not (math.isfinite(lat) and math.isfinite(lng)
            and -90 <= lat <= 90 and -180 <= lng <= 180):
        raise ValueError(f'{label} must be a valid WGS84 point: {point!r}')


class StraightLineProvider:
    name = 'straight_line'

    def route(self, origin: LatLng, destination: LatLng) -> RouteResult:
        _validate(origin, 'origin')
        _validate(destination, 'destination')
        return RouteResult(
            distance_km=haversine_km(*origin, *destination),
            duration_min=None,
            source=self.name,
        )
