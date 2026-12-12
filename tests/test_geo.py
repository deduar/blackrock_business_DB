"""Tests for the boundary geometry helpers."""

from bbdb.geo import haversine_m, point_in_geometry, point_in_ring

SQUARE = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]


def test_point_in_ring() -> None:
    assert point_in_ring((5.0, 5.0), SQUARE)
    assert not point_in_ring((15.0, 5.0), SQUARE)
    assert not point_in_ring((5.0, 15.0), SQUARE)


def test_polygon_with_hole() -> None:
    geometry = {
        "type": "Polygon",
        "coordinates": [SQUARE, [(4.0, 4.0), (6.0, 4.0), (6.0, 6.0), (4.0, 6.0)]],
    }
    assert point_in_geometry((2.0, 2.0), geometry)
    assert not point_in_geometry((5.0, 5.0), geometry)


def test_multipolygon() -> None:
    geometry = {
        "type": "MultiPolygon",
        "coordinates": [
            [SQUARE],
            [[(20.0, 20.0), (30.0, 20.0), (30.0, 30.0), (20.0, 30.0)]],
        ],
    }
    assert point_in_geometry((25.0, 25.0), geometry)
    assert not point_in_geometry((12.0, 12.0), geometry)


def test_unsupported_geometry_is_false() -> None:
    assert not point_in_geometry((0.0, 0.0), {"type": "Point", "coordinates": [0.0, 0.0]})


def test_haversine_one_degree_latitude() -> None:
    distance = haversine_m((0.0, 0.0), (0.0, 1.0))
    assert 111_000 < distance < 111_400
