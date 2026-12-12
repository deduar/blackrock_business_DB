"""Load and validate town configuration and boundary files."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from bbdb.geo import Point, haversine_m, point_in_feature_collection

EIRCODE_PREFIX_RE = re.compile(r"^[A-Z]\d{2}$")


class TownConfigError(ValueError):
    """Raised when a town configuration or boundary file is invalid."""


@dataclass(frozen=True)
class TownConfig:
    """Validated town settings."""

    town_id: str
    name: str
    county: str
    centre: Point
    boundary_path: Path
    eircode_prefixes: tuple[str, ...]
    core_radius_m: int


@dataclass(frozen=True)
class TownValidation:
    """Result of validating one town configuration."""

    config: TownConfig
    feature_count: int
    centre_inside: bool
    errors: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.errors


def load_boundary(path: Path) -> dict[str, Any]:
    """Load a GeoJSON FeatureCollection boundary file."""
    try:
        boundary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise TownConfigError(f"boundary file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise TownConfigError(f"boundary file is not valid JSON: {path}") from exc
    if boundary.get("type") != "FeatureCollection":
        raise TownConfigError(f"boundary must be a GeoJSON FeatureCollection: {path}")
    if not boundary.get("features"):
        raise TownConfigError(f"boundary has no features: {path}")
    return boundary


def load_town_config(path: Path, root: Path | None = None) -> TownConfig:
    """Load and type-check a town YAML file."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError as exc:
        raise TownConfigError(f"town config not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise TownConfigError(f"invalid YAML in {path}: {exc}") from exc

    town = raw.get("town") or {}
    for key in ("id", "name", "county", "centre", "boundary"):
        if key not in town:
            raise TownConfigError(f"missing town.{key} in {path}")

    centre = town["centre"] or {}
    try:
        lon = float(centre["lon"])
        lat = float(centre["lat"])
    except (KeyError, TypeError, ValueError) as exc:
        raise TownConfigError("town.centre must contain numeric lat and lon") from exc
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise TownConfigError("town.centre is outside valid longitude/latitude ranges")

    boundary = town["boundary"] or {}
    if boundary.get("method") != "polygon":
        raise TownConfigError("only boundary.method = polygon is supported in Phase 1")
    if not boundary.get("path"):
        raise TownConfigError("missing town.boundary.path")

    boundary_path = Path(boundary["path"])
    if not boundary_path.is_absolute():
        boundary_path = (root or Path.cwd()) / boundary_path

    prefixes = tuple(str(prefix).upper() for prefix in town.get("eircode_prefixes", []))
    for prefix in prefixes:
        if not EIRCODE_PREFIX_RE.match(prefix):
            raise TownConfigError(f"invalid Eircode prefix: {prefix!r}")

    radius = town.get("core_radius_m", 0)
    if not isinstance(radius, int) or radius < 0:
        raise TownConfigError("town.core_radius_m must be a non-negative integer")

    return TownConfig(
        town_id=str(town["id"]),
        name=str(town["name"]),
        county=str(town["county"]),
        centre=(lon, lat),
        boundary_path=boundary_path,
        eircode_prefixes=prefixes,
        core_radius_m=radius,
    )


def validate_town(path: Path, root: Path | None = None) -> TownValidation:
    """Validate a town config and its boundary, returning a report."""
    config = load_town_config(path, root)
    boundary = load_boundary(config.boundary_path)
    centre_inside = point_in_feature_collection(config.centre, boundary)

    errors: list[str] = []
    if not centre_inside:
        errors.append("town centre is outside the configured boundary")
    for feature in boundary["features"]:
        geometry = feature.get("geometry") or {}
        if geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            errors.append(f"unsupported boundary geometry: {geometry.get('type')!r}")

    return TownValidation(
        config=config,
        feature_count=len(boundary["features"]),
        centre_inside=centre_inside,
        errors=tuple(errors),
    )


def describe_town(validation: TownValidation) -> str:
    """Human-readable one-block summary of a validated town."""
    config = validation.config
    lon, lat = config.centre
    lines = [
        f"town: {config.town_id} ({config.name}, {config.county})",
        f"centre: {lat:.6f}, {lon:.6f}",
        f"boundary: {config.boundary_path} ({validation.feature_count} features)",
        f"centre inside boundary: {validation.centre_inside}",
        f"core radius: {config.core_radius_m} m",
        f"Eircode prefixes: {', '.join(config.eircode_prefixes) or '-'}",
    ]
    if validation.errors:
        lines.extend(f"ERROR: {error}" for error in validation.errors)
    else:
        lines.append("status: OK")
    return "\n".join(lines)


def distance_to_centre_m(config: TownConfig, point: Point) -> float:
    """Distance from a point to the town centre, in metres."""
    return haversine_m(point, config.centre)
