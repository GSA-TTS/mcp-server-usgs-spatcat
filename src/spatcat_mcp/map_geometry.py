"""Normalize polygons only when their coordinate reference is established."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from spatcat_mcp.map_limits import MAX_POSITIONS, MAX_RINGS
from spatcat_mcp.models import Geometry

MAX_ESRI_SEGMENTS = 1000


class MapGeometry(Geometry):
    """Map budgets without broadening unrelated tool input limits."""

    max_positions = MAX_POSITIONS
    max_rings = MAX_RINGS


class MapLine(BaseModel):
    """Map-only line support; unrelated analysis input contracts stay unchanged."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["LineString", "MultiLineString"]
    coordinates: list

    @model_validator(mode="after")
    def validate_lines(self):
        lines = [self.coordinates] if self.type == "LineString" else self.coordinates
        if not lines:
            raise ValueError("Line geometry must not be empty.")
        count = 0
        for line in lines:
            if not isinstance(line, list) or len(line) < 2:
                raise ValueError("Lines require at least two positions.")
            count += len(line)
            if count > MAX_POSITIONS:
                raise ValueError("Line exceeds position budget.")
            for point in line:
                MapGeometry(type="Point", coordinates=point)
            if len({tuple(point) for point in line}) < 2:
                raise ValueError("Lines require two distinct positions.")
        return self


def intersects(a, b, c, d):
    """Detect crossing/touching segments; reject ambiguous topology."""

    def turn(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    if (
        max(a[0], b[0]) < min(c[0], d[0])
        or max(c[0], d[0]) < min(a[0], b[0])
        or max(a[1], b[1]) < min(c[1], d[1])
        or max(c[1], d[1]) < min(a[1], b[1])
    ):
        return False
    return turn(a, b, c) * turn(a, b, d) <= 0 and turn(c, d, a) * turn(c, d, b) <= 0


def validate_esri_topology(rings):
    segments = [
        (i, j, a, b)
        for i, r in enumerate(rings)
        for j, (a, b) in enumerate(zip(r, r[1:]))
    ]
    if len(segments) > MAX_ESRI_SEGMENTS:
        raise ValueError("Complex Esri polygons require an authoritative adapter.")
    for index, (i, j, a, b) in enumerate(segments):
        if a == b:
            raise ValueError("Zero-length segment.")
        for k, segment_index, c, d in segments[index + 1 :]:
            if i == k and (
                abs(j - segment_index) == 1
                or {j, segment_index} == {0, len(rings[i]) - 2}
            ):
                continue
            if intersects(a, b, c, d):
                raise ValueError("Crossing or touching rings are unsupported.")


def contains(ring: list, point: list) -> bool:
    """Ray casting for non-touching, simple rings; boundary is ambiguous."""
    x, y = point
    inside = False
    for a, b in zip(ring, ring[1:]):
        cross = (x - a[0]) * (b[1] - a[1]) - (y - a[1]) * (b[0] - a[0])
        if (
            cross == 0
            and min(a[0], b[0]) <= x <= max(a[0], b[0])
            and (min(a[1], b[1]) <= y <= max(a[1], b[1]))
        ):
            raise ValueError("Touching Esri rings require an authoritative adapter.")
        if (a[1] > y) != (b[1] > y):
            if x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
                inside = not inside
    return inside


def esri_polygons(rings: list) -> list:
    """Group simple Esri rings by nesting, preserving holes and island parts."""
    if len(rings) > MAX_RINGS:
        raise ValueError("Too many rings.")
    MapGeometry(type="Polygon", coordinates=rings)
    validate_esri_topology(rings)
    areas = [
        abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:]))) for r in rings
    ]
    if any(area == 0 for area in areas):
        raise ValueError("Degenerate ring.")
    parents = []
    for i, ring in enumerate(rings):
        candidates = [
            j
            for j, outer in enumerate(rings)
            if areas[j] > areas[i] and contains(outer, ring[0])
        ]
        parents.append(min(candidates, key=lambda j: areas[j]) if candidates else None)
    depths = []
    for parent in parents:
        depth = 0
        while parent is not None:
            depth += 1
            parent = parents[parent]
        depths.append(depth)
    return [
        [ring]
        + [
            rings[j]
            for j, parent in enumerate(parents)
            if parent == i and depths[j] % 2 == 1
        ]
        for i, ring in enumerate(rings)
        if depths[i] % 2 == 0
    ]


def polygon_geometry(value: dict) -> dict:
    """Never infer Esri CRS from catalog source SRID or coordinate magnitude."""
    if not isinstance(value, dict):
        raise ValueError("Missing polygon geometry.")
    if "rings" in value:
        sr = value.get("spatialReference", {})
        if not isinstance(sr, dict) or sr.get("latestWkid", sr.get("wkid")) != 4326:
            raise ValueError("Esri geometry requires explicit WGS84 (WKID 4326).")
        parts = esri_polygons(value["rings"])
        return MapGeometry(type="MultiPolygon", coordinates=parts).model_dump()
    if value.get("type") not in {"Polygon", "MultiPolygon"}:
        raise ValueError("Only Polygon and MultiPolygon are supported.")
    if "crs" in value or "spatialReference" in value:
        raise ValueError("Use standard WGS84 GeoJSON without a custom CRS.")
    return MapGeometry(
        type=value["type"], coordinates=value.get("coordinates")
    ).model_dump()


def map_geometry(value: dict) -> dict:
    """Standard WGS84 points or existing strictly normalized polygons."""
    if isinstance(value, dict) and value.get("type") in {
        "LineString",
        "MultiLineString",
    }:
        if "crs" in value or "spatialReference" in value:
            raise ValueError("Line geometry requires standard WGS84 GeoJSON.")
        return MapLine(
            type=value["type"], coordinates=value.get("coordinates")
        ).model_dump()
    if isinstance(value, dict) and value.get("type") == "Point":
        if "crs" in value or "spatialReference" in value:
            raise ValueError("Point geometry requires standard WGS84 GeoJSON.")
        return MapGeometry(
            type="Point", coordinates=value.get("coordinates")
        ).model_dump()
    return polygon_geometry(value)
