#!/usr/bin/env python3
"""Build a small, diverse OSM sample for Phase 1 with field-level provenance.

The OSM XML is fetched separately from the official OSM API (see the Phase 1
source-access note). This script only parses the file, maps categories, checks
the boundary and writes a flat CSV + a raw JSONL snapshot.
"""

from __future__ import annotations

import argparse
import csv
import json
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from bbdb.geo import haversine_m, point_in_feature_collection

GROUP_ORDER = [
    "FOOD",
    "RETAIL",
    "PERSONAL",
    "PROFESSIONAL",
    "HEALTH",
    "TRADES",
    "EDUCATION",
    "OTHER",
]

PUBLIC_AMENITIES = {
    "library",
    "college",
    "school",
    "university",
    "place_of_worship",
    "community_centre",
    "parking",
    "post_box",
    "post_office",
    "atm",
    "bench",
    "waste_basket",
    "toilets",
    "bus_station",
    "fire_station",
    "police",
    "car_sharing",
    "charging_station",
}
NON_BUSINESS_OFFICES = {"charity", "ngo", "government", "association", "political_party"}


def map_category(tags: dict[str, str]) -> str:
    """Map OSM tags to a BBDB taxonomy code (Phase 1 seed mapping)."""
    shop = tags.get("shop", "")
    amenity = tags.get("amenity", "")
    office = tags.get("office", "")
    craft = tags.get("craft", "")

    if amenity in {"restaurant", "cafe", "fast_food", "pub", "bar", "ice_cream"}:
        return f"FOOD.{amenity.upper()}"
    if amenity in {"pharmacy", "dentist", "doctors", "clinic", "veterinary"}:
        return f"HEALTH.{amenity.upper()}"
    if amenity == "bank":
        return "PROFESSIONAL.BANK"
    if amenity == "coworking_space":
        return "PROFESSIONAL.COWORKING"
    if amenity == "marketplace":
        return "RETAIL.MARKET"
    if amenity in {"music_school", "cooking_school", "language_school", "driving_school"}:
        return f"EDUCATION.{amenity.upper()}"
    if shop == "hairdresser":
        return "PERSONAL.HAIRDRESSER"
    if shop == "beauty":
        return "PERSONAL.BEAUTY"
    if shop == "tailor":
        return "PERSONAL.TAILOR"
    if shop == "car_repair":
        return "AUTOMOTIVE.GARAGE"
    if shop:
        return f"RETAIL.{shop.upper()}"
    if office:
        return f"PROFESSIONAL.{office.upper()}"
    if craft:
        return f"TRADES.{craft.upper()}"
    return "OTHER.UNMAPPED"


def contact_value(tags: dict[str, str], *keys: str) -> str:
    for key in keys:
        if tags.get(key):
            return tags[key]
    return ""


def parse_osm(xml_path: Path) -> list[dict[str, Any]]:
    root = ET.parse(xml_path).getroot()
    node_positions = {
        node.get("id"): (float(node.get("lat")), float(node.get("lon")))
        for node in root.findall("node")
    }
    records: list[dict[str, Any]] = []
    for element in root:
        if element.tag not in {"node", "way"}:
            continue
        tags = {tag.get("k", ""): tag.get("v", "") for tag in element.findall("tag")}
        if not tags.get("name"):
            continue
        if not any(key in tags for key in ("shop", "amenity", "office", "craft")):
            continue
        if element.tag == "node":
            lat, lon = float(element.get("lat")), float(element.get("lon"))
        else:
            refs = [nd.get("ref") for nd in element.findall("nd")]
            points = [node_positions[ref] for ref in refs if ref in node_positions]
            if not points:
                continue
            lat = sum(point[0] for point in points) / len(points)
            lon = sum(point[1] for point in points) / len(points)
        records.append(
            {
                "osm_type": element.tag,
                "osm_id": element.get("id"),
                "lat": lat,
                "lon": lon,
                "tags": tags,
                "category": map_category(tags),
            }
        )
    return records


def contact_score(record: dict[str, Any]) -> int:
    tags = record["tags"]
    score = 0
    for field in ("phone", "website", "opening_hours", "email", "addr:street"):
        if contact_value(tags, field, f"contact:{field}"):
            score += 1
    return score


def select_sample(
    records: list[dict[str, Any]], boundary: dict[str, Any], limit: int
) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        if not point_in_feature_collection((record["lon"], record["lat"]), boundary):
            continue
        tags = record["tags"]
        if tags.get("amenity") in PUBLIC_AMENITIES:
            continue
        if tags.get("office") in NON_BUSINESS_OFFICES:
            continue
        if tags.get("shop") in {"vacant", "disused"}:
            continue
        if not (tags.get("phone") or tags.get("website") or tags.get("contact:phone")):
            continue
        groups[record["category"].split(".")[0]].append(record)

    for items in groups.values():
        items.sort(key=lambda item: (-contact_score(item), item["tags"]["name"].lower()))

    selected: list[dict[str, Any]] = []
    while len(selected) < limit:
        added = False
        for group in GROUP_ORDER:
            items = groups.get(group, [])
            if items and len(selected) < limit:
                selected.append(items.pop(0))
                added = True
        if not added:
            break
    return selected


def to_row(
    record: dict[str, Any], index: int, centre: tuple[float, float], retrieved_at: str
) -> dict[str, Any]:
    tags = record["tags"]
    point = (record["lon"], record["lat"])
    address = ", ".join(
        part
        for part in (
            tags.get("addr:housenumber", ""),
            tags.get("addr:street", ""),
            tags.get("addr:city", ""),
            tags.get("addr:postcode", ""),
        )
        if part
    )
    return {
        "sample_id": f"OSM-{index:03d}",
        "name": tags.get("name", ""),
        "bbdb_category": record["category"],
        "osm_category": next(
            (f"{key}={tags[key]}" for key in ("shop", "amenity", "office", "craft") if key in tags),
            "",
        ),
        "address": address,
        "phone": contact_value(tags, "phone", "contact:phone"),
        "email": contact_value(tags, "email", "contact:email"),
        "website": contact_value(tags, "website", "contact:website"),
        "opening_hours": tags.get("opening_hours", ""),
        "latitude": f"{record['lat']:.7f}",
        "longitude": f"{record['lon']:.7f}",
        "in_boundary": "yes",
        "distance_to_centre_m": str(round(haversine_m(point, centre))),
        "source": "openstreetmap",
        "source_url": f"https://www.openstreetmap.org/{record['osm_type']}/{record['osm_id']}",
        "source_licence": "ODbL-1.0",
        "retrieved_at": retrieved_at,
        "confidence": "medium (single source)",
        "osm_tags_json": json.dumps(tags, ensure_ascii=False, sort_keys=True),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--osm-xml", type=Path, required=True)
    parser.add_argument("--boundary", type=Path, required=True)
    parser.add_argument("--centre", required=True, help="lon,lat")
    parser.add_argument("--out-dir", type=Path, default=Path("docs/examples"))
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--retrieved-at", default=date.today().isoformat())
    args = parser.parse_args()

    centre = tuple(float(value) for value in args.centre.split(","))
    boundary = json.loads(args.boundary.read_text(encoding="utf-8"))
    records = parse_osm(args.osm_xml)
    sample = select_sample(records, boundary, args.limit)
    rows = [
        to_row(record, index, centre, args.retrieved_at) for index, record in enumerate(sample, 1)
    ]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.out_dir / "phase1_osm_sample.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    jsonl_path = args.out_dir / "phase1_osm_sample_raw.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"selected {len(rows)} records")
    print(f"wrote {csv_path}")
    print(f"wrote {jsonl_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
