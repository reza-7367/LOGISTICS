"""Compatibility exports; canonical spatial selectors live in geo.selectors."""
from geo.selectors import (
    RADIUS_PREFILTER_FACTOR,
    RADIUS_PREFILTER_PAD_KM,
    nearest_stores,
)

__all__ = [
    "RADIUS_PREFILTER_FACTOR",
    "RADIUS_PREFILTER_PAD_KM",
    "nearest_stores",
]
