"""Intersect registered vector or raster layers."""

from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from spatcat_mcp.api import request
from spatcat_mcp.models import Geometry, LayerIds, Resolution, ToolResult
from spatcat_mcp.tools.common import READ_ONLY, unique_ids

LARGE_GEOMETRY_RESPONSE_CHARACTERS = 50_000


def prepare_result(result: ToolResult, return_geometry: bool) -> ToolResult:
    """Normalize feature geometry locally, preserving the rest of the response.

    The Analysis API has no documented geometry-return flag for this endpoint.
    This cannot reduce upstream transfer or bypass the API client's size limit.
    """
    result = result.model_copy(deep=True)
    layers = result.data.get("results", []) if isinstance(result.data, dict) else []
    has_geometry = False
    if isinstance(layers, list):
        for layer in layers:
            features = layer.get("features", []) if isinstance(layer, dict) else []
            if not isinstance(features, list):
                continue
            for feature in features:
                if not isinstance(feature, dict):
                    continue
                has_geometry |= feature.get("geometry") is not None
                if not return_geometry:
                    feature["geometry"] = None
    if (
        return_geometry
        and has_geometry
        and len(result.model_dump_json()) > LARGE_GEOMETRY_RESPONSE_CHARACTERS
    ):
        result.warnings.append(
            "Geometry is included in a large intersection response "
            f"(over {LARGE_GEOMETRY_RESPONSE_CHARACTERS:,} characters). "
            "Use return_geometry=false unless you need the feature shapes."
        )
    return result


def register(mcp: FastMCP) -> None:
    @mcp.tool(name="usgs_spatcat_intersect_layers", annotations=READ_ONLY)
    async def intersect_layers(
        layer_ids: LayerIds,
        geometry: Geometry,
        sublayers: Annotated[
            list[Annotated[int, Field(ge=0)]] | None, Field(min_length=1, max_length=50)
        ] = None,
        resolution: Resolution | None = None,
        return_geometry: Annotated[
            bool,
            Field(
                strict=True,
                description=(
                    "If false (default), preserves feature attributes but sets "
                    "geometry to null. Strongly recommended unless you need to "
                    "draw or measure the shape: polygon geometry can be hundreds "
                    "of thousands of characters. Geometry is removed locally; "
                    "upstream transfer is not reduced."
                ),
            ),
        ] = False,
    ) -> ToolResult:
        """Intersect layers with a WGS84 Point, Polygon, or MultiPolygon.

        Vector results contain features; raster results contain summaries.
        Optional sublayers are Esri MapServer IDs; resolution is raster-only
        ('auto', 'native', or meters). WMS polygon queries require a sibling
        WFS/WCS endpoint. Preserve per-layer failures; absence is not a safe-site
        determination. Inspect layer capabilities first.
        Feature geometry defaults to null; set return_geometry=true to retain
        upstream geometry unchanged. Large geometry responses generate a warning.
        """
        body = {"layerIds": unique_ids(layer_ids), "geometry": geometry.model_dump()}
        if sublayers is not None:
            body["sublayers"] = sublayers
        if resolution is not None:
            body["resolution"] = resolution
        result = await request("analysis", "POST", "spatial/intersect", body=body)
        return prepare_result(result, return_geometry)
