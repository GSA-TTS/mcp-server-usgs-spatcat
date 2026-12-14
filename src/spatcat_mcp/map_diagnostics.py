"""Stable, data-free map diagnostics and reconciled omission counts."""

from fastmcp.exceptions import ToolError
from pydantic import ValidationError

from spatcat_mcp.map_geometry import (
    MAX_ESRI_SEGMENTS,
    MAX_RINGS,
    map_geometry,
)
from spatcat_mcp.map_limits import MAX_POSITIONS

REASONS = (
    "missing_geometry",
    "missing_output_crs",
    "unsupported_crs",
    "unsupported_geometry",
    "invalid_geometry",
    "geometry_limit",
    "unsupported_topology",
    "feature_limit",
    "coordinate_budget",
    "payload_budget",
)

SAFE_UPSTREAM_CODES = {
    "UPSTREAM_ERROR",
    "UNSUPPORTED_SERVICE_TYPE",
    "SUBLAYER_NOT_FOUND",
    "RESPONSE_TOO_LARGE",
    "LAYER_NOT_FOUND",
    "FIELD_NOT_FOUND",
    "TIMEOUT",
}


class LayerQueryFailure(ToolError):
    """Retain only allowlisted codes and numeric statuses, never raw messages."""

    def __init__(self, error):
        self.issue = {"code": "UPSTREAM_LAYER_FAILED"}
        if isinstance(error, dict):
            code = error.get("code")
            if isinstance(code, str) and code in SAFE_UPSTREAM_CODES:
                self.issue["upstream_code"] = code
            status = error.get("status")
            if type(status) is int and 100 <= status <= 599:
                self.issue["upstream_status"] = status
        detail = ", ".join(f"{k}={v}" for k, v in self.issue.items() if k != "code")
        super().__init__(
            "layer_failed: Analysis reported a layer error. "
            + (detail if detail else "No allowlisted structured code/status supplied.")
            + " Raw messages withheld; request private operator diagnostics."
        )


def position_count(value):
    """Bound traversal depth for untrusted coordinate nesting."""

    def count(item, depth):
        if not isinstance(item, list) or depth > 5:
            return 0
        if len(item) >= 2 and all(type(v) in {int, float} for v in item):
            return 1
        return sum(count(child, depth + 1) for child in item)

    return count(value, 0)


def inspect_geometry(value, *, allow_lines=False):
    """Primary failure is unique; secondary limits remain independently visible."""
    if not isinstance(value, dict):
        return None, "missing_geometry", 0, []
    if not allow_lines and value.get("type") in {"LineString", "MultiLineString"}:
        return (
            None,
            "unsupported_geometry",
            position_count(value.get("coordinates")),
            [],
        )
    esri = "rings" in value
    coordinates = value.get("rings" if esri else "coordinates")
    count = position_count(coordinates)
    limits = []
    if count > MAX_POSITIONS:
        limits.append("geometry_positions")
    if esri and isinstance(coordinates, list):
        if len(coordinates) > MAX_RINGS:
            limits.append("esri_rings")
        segments = sum(max(0, len(r) - 1) for r in coordinates if isinstance(r, list))
        if segments > MAX_ESRI_SEGMENTS:
            limits.append("esri_segments")
    elif isinstance(coordinates, list) and value.get("type") in {
        "Polygon",
        "MultiPolygon",
    }:
        rings = (
            coordinates
            if value.get("type") == "Polygon"
            else [
                ring for part in coordinates if isinstance(part, list) for ring in part
            ]
        )
        if len(rings) > MAX_RINGS:
            limits.append("geojson_rings")
    if esri:
        sr = value.get("spatialReference")
        if not isinstance(sr, dict) or not any(k in sr for k in ("wkid", "latestWkid")):
            return None, "missing_output_crs", count, limits
        if sr.get("latestWkid", sr.get("wkid")) != 4326:
            return None, "unsupported_crs", count, limits
    elif value.get("type") not in {
        "Point",
        "Polygon",
        "MultiPolygon",
        "LineString",
        "MultiLineString",
    }:
        return None, "unsupported_geometry", count, limits
    elif "crs" in value or "spatialReference" in value:
        return None, "unsupported_crs", count, limits
    if limits:
        return None, "geometry_limit", count, limits
    try:
        return map_geometry(value), None, count, limits
    except ValidationError:
        return None, "invalid_geometry", count, limits
    except (TypeError, KeyError, IndexError, AttributeError):
        return None, "invalid_geometry", count, limits
    except ValueError:
        return (
            None,
            "unsupported_topology" if esri else "invalid_geometry",
            count,
            limits,
        )


def layer_record(layer_id):
    return {
        "layer_id": layer_id,
        "name": layer_id,
        "status": "failed",
        "upstream_query_status": "not_completed",
        "features": [],
        "warnings": [],
        "issues": [],
        "completeness": "unknown",
        "features_returned": None,
        "features_reported_upstream": None,
        "features_displayed": 0,
        "features_omitted": None,
        "positions_returned": None,
        "omissions": {reason: 0 for reason in REASONS},
        "secondary_limits": {},
        "geometry_measurements": {
            "max_positions_per_feature": 0,
            "max_esri_segments_per_feature": 0,
            "max_esri_rings_per_feature": 0,
        },
        "geometry_thresholds": {
            "positions_per_feature": MAX_POSITIONS,
            "rings_per_feature": MAX_RINGS,
            "esri_segments_per_feature": MAX_ESRI_SEGMENTS,
            "esri_rings_per_feature": MAX_RINGS,
        },
    }


def display_status(layer):
    if layer["features_displayed"]:
        return "partial" if layer["features_omitted"] or layer["issues"] else "loaded"
    if layer["features_returned"]:
        return "not_renderable"
    return "partial" if layer["issues"] else "empty"


def diagnostic_issues(layer):
    layer["issues"] = [
        {"code": reason.upper(), "affected_features": count}
        for reason, count in layer["omissions"].items()
        if count
    ]
    layer["warnings"] = [
        f"{issue['code']}: {issue['affected_features']} feature(s) omitted."
        for issue in layer["issues"]
    ]
    if layer["omissions"]["missing_output_crs"]:
        layer["warnings"].append(
            "Esri rings have no output CRS marker; catalog source SRID is not "
            "a safe output-CRS fallback."
        )
    if layer["secondary_limits"]:
        measured = layer["geometry_measurements"]
        layer["warnings"].append(
            "Additional geometry limits detected: "
            + ", ".join(sorted(layer["secondary_limits"]))
            + f". Maximum positions {measured['max_positions_per_feature']:,} "
            f"(limit {MAX_POSITIONS:,}); Esri segments "
            f"{measured['max_esri_segments_per_feature']:,} "
            f"(limit {MAX_ESRI_SEGMENTS:,}); rings "
            f"{measured['max_esri_rings_per_feature']} "
            f"(limit {MAX_RINGS}). Resolving CRS alone will not remove these blockers."
        )
