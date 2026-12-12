"""Tests for town configuration loading and boundary validation."""

import json
from pathlib import Path

import pytest

from bbdb.towns import TownConfigError, load_town_config, validate_town

BOUNDARY = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {"name": "test"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        (-6.2, 53.2),
                        (-6.1, 53.2),
                        (-6.1, 53.3),
                        (-6.2, 53.3),
                        (-6.2, 53.2),
                    ]
                ],
            },
        }
    ],
}


def write_town(
    tmp_path: Path,
    *,
    centre_lon: float = -6.15,
    centre_lat: float = 53.25,
    eircode_prefixes: str = '["A94"]',
    boundary_path: str = "boundary.geojson",
    method: str = "polygon",
) -> Path:
    (tmp_path / "boundary.geojson").write_text(json.dumps(BOUNDARY), encoding="utf-8")
    config = tmp_path / "blackrock.yaml"
    config.write_text(
        f"""
town:
  id: blackrock
  name: Blackrock
  county: Dublin
  centre: {{lat: {centre_lat}, lon: {centre_lon}}}
  boundary:
    method: {method}
    path: {boundary_path}
  eircode_prefixes: {eircode_prefixes}
  core_radius_m: 1500
""",
        encoding="utf-8",
    )
    return config


def test_valid_town(tmp_path: Path) -> None:
    config_path = write_town(tmp_path)
    config = load_town_config(config_path, root=tmp_path)
    assert config.town_id == "blackrock"
    assert config.centre == (-6.15, 53.25)

    validation = validate_town(config_path, root=tmp_path)
    assert validation.ok
    assert validation.feature_count == 1
    assert validation.centre_inside


def test_centre_outside_boundary(tmp_path: Path) -> None:
    config_path = write_town(tmp_path, centre_lon=-6.5)
    validation = validate_town(config_path, root=tmp_path)
    assert not validation.ok
    assert not validation.centre_inside
    assert "outside" in validation.errors[0]


def test_missing_boundary_file(tmp_path: Path) -> None:
    config_path = write_town(tmp_path, boundary_path="missing.geojson")
    with pytest.raises(TownConfigError, match="boundary file not found"):
        validate_town(config_path, root=tmp_path)


def test_invalid_eircode_prefix(tmp_path: Path) -> None:
    config_path = write_town(tmp_path, eircode_prefixes='["94"]')
    with pytest.raises(TownConfigError, match="Eircode prefix"):
        load_town_config(config_path, root=tmp_path)


def test_unsupported_boundary_method(tmp_path: Path) -> None:
    config_path = write_town(tmp_path, method="radius")
    with pytest.raises(TownConfigError, match="polygon"):
        load_town_config(config_path, root=tmp_path)
