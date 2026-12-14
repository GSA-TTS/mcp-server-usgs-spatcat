"""Conservative polygon suitability from API-provided metadata, never names."""

from urllib.parse import urlsplit

from fastmcp.exceptions import ToolError

from spatcat_mcp.api import request

ESRI_SERVICES = {"ESRI_MAP_SERVER", "ESRI_FEATURE_SERVER", "ESRI_FEATURE_SERVICE"}
POLYGON_TYPES = {"Polygon", "MultiPolygon", "esriGeometryPolygon"}
NON_POLYGON_TYPES = {
    "Point",
    "MultiPoint",
    "LineString",
    "MultiLineString",
    "esriGeometryPoint",
    "esriGeometryMultipoint",
    "esriGeometryPolyline",
}


def geometry_type(metadata):
    """Only explicit geometry-type fields establish polygon suitability."""
    nested = metadata.get("layerMetadata")
    nested = nested if isinstance(nested, dict) else {}
    return metadata.get("geometryType") or nested.get("geometryType")


def inspect_metadata(metadata):
    geometry = geometry_type(metadata)
    nested = metadata.get("layerMetadata")
    nested = nested if isinstance(nested, dict) else {}
    if geometry in NON_POLYGON_TYPES or nested.get("layerType") == "RASTER":
        return {
            "status": "unsupported",
            "geometry_type": geometry,
            "reason": "Authoritative metadata identifies non-polygon data.",
        }
    if geometry in POLYGON_TYPES:
        return {
            "status": "candidate",
            "geometry_type": geometry,
            "reason": "Polygon metadata; query/CRS/size still require validation.",
        }
    return {
        "status": "unknown",
        "geometry_type": None,
        "reason": "No authoritative polygon geometry type; VECTOR is insufficient.",
    }


def indexed_service(metadata):
    """Inspect path only; this URL is never fetched or used as an API origin."""
    url = metadata.get("serviceUrl")
    if not isinstance(url, str):
        return False
    parts = urlsplit(url).path.rstrip("/").split("/")
    return (
        len(parts) >= 2
        and parts[-2] in {"FeatureServer", "MapServer"}
        and parts[-1].isdigit()
    )


async def select_polygon_sublayers(layer_id, metadata, explicit):
    service = metadata.get("serviceType")
    if service not in ESRI_SERVICES:
        if explicit is not None:
            raise ToolError("unsupported_sublayers: Explicit selection requires Esri.")
        return None
    if indexed_service(metadata):
        if explicit is not None:
            raise ToolError(
                "unsupported_sublayers: Indexed Esri layer selects its endpoint; "
                "explicit sublayer override is not verified."
            )
        return None
    result = await request("analysis", "GET", f"spatial/layers/{layer_id}/sublayers")
    data = result.data
    if not isinstance(data, dict) or not isinstance(data.get("sublayers"), list):
        raise ToolError("invalid_response: Missing sublayer inventory.")
    polygon_ids = {
        s.get("id")
        for s in data["sublayers"]
        if isinstance(s, dict) and s.get("geometryType") in POLYGON_TYPES
    }
    selected = explicit if explicit is not None else data.get("defaultSublayers")
    if not isinstance(selected, list) or not selected or len(selected) > 5:
        raise ToolError("selection_required: Select up to five polygon sublayers.")
    if any(type(i) is not int or i not in polygon_ids for i in selected):
        raise ToolError("unsupported_sublayer: Select discovered polygon sublayers.")
    return selected
