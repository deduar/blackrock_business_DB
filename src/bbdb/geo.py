"""Small geometry helpers for boundary checks.

Coordinates follow GeoJSON order: ``(longitude, latitude)``.
Distances are metres on the WGS84 mean sphere.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

Point = tuple[float, float]
Ring = Sequence[Point]

EARTH_RADIUS_M = 6_371_008.8


def point_in_ring(point: Point, ring: Ring) -> bool:
    """Return True if ``point`` is inside ``ring`` using ray casting.

    Points exactly on an edge are not guaranteed to be classified consistently.
    """
    x, y = point
    inside = False
    count = len(ring)
    for index in range(count):
        x1, y1 = ring[index]
        x2, y2 = ring[(index + 1) % count]
        if (y1 > y) != (y2 > y):
            x_intersection = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < x_intersection:
                inside = not inside
    return inside


def point_in_polygon(point: Point, rings: Sequence[Ring]) -> bool:
    """Return True if ``point`` is in the exterior ring and not in a hole."""
    if not rings or not point_in_ring(point, rings[0]):
        return False
    return not any(point_in_ring(point, hole) for hole in rings[1:])


def point_in_geometry(point: Point, geometry: dict[str, Any]) -> bool:
    """Return True if ``point`` is inside a GeoJSON Polygon or MultiPolygon."""
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates", [])
    if geometry_type == "Polygon":
        return point_in_polygon(point, coordinates)
    if geometry_type == "MultiPolygon":
        return any(point_in_polygon(point, polygon) for polygon in coordinates)
    return False


def point_in_feature_collection(point: Point, collection: dict[str, Any]) -> bool:
    """Return True if ``point`` is inside any feature of a FeatureCollection."""
    return any(
        point_in_geometry(point, feature.get("geometry", {}))
        for feature in collection.get("features", [])
    )


def haversine_m(a: Point, b: Point) -> float:
    """Great-circle distance in metres between two ``(lon, lat)`` points."""
    lon1, lat1 = map(math.radians, a)
    lon2, lat2 = map(math.radians, b)
    delta_lon = lon2 - lon1
    delta_lat = lat2 - lat1
    h = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))
