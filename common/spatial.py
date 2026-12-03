"""Compatibility exports; canonical spatial utilities live in geo.spatial."""
from geo.spatial import (
    LATITUDE_RANGE,
    LONGITUDE_RANGE,
    coordinates_in_range_q,
    generated_geography_point,
    geography_point_from,
    validate_coordinate_pair,
)

__all__ = [
    "LATITUDE_RANGE", "LONGITUDE_RANGE", "coordinates_in_range_q",
    "generated_geography_point", "geography_point_from",
    "validate_coordinate_pair",
]
