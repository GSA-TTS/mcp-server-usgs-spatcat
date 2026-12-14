"""Catalog polygon map workflow for direct MCP Apps clients."""

from typing import Annotated, Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.tools import ToolResult
from pydantic import Field

from spatcat_mcp.map_models import MapROI, MapSublayers, NLDISelection
from spatcat_mcp.map_provider import PROVIDERS
from spatcat_mcp.mapping import build_map
from spatcat_mcp.models import LayerId
from spatcat_mcp.tools.common import READ_ONLY, unique_ids

MAP_URI = "ui://spatcat/map"


def register(mcp: FastMCP):
    @mcp.tool(
        name="usgs_spatcat_create_map",
        annotations=READ_ONLY,
        app={"resourceUri": MAP_URI},
    )
    async def create_map(
        roi: MapROI,
        layer_ids: Annotated[list[LayerId], Field(max_length=5)] = [],
        title: Annotated[
            str, Field(min_length=1, max_length=160)
        ] = "Catalog polygon map",
        sublayer_selections: Annotated[list[MapSublayers], Field(max_length=5)] = [],
        geometry_source: Literal["analysis", "provider"] = "analysis",
        geometry_delivery: Literal["metadata", "structured_compat"] = "metadata",
        nldi: NLDISelection | None = None,
    ) -> ToolResult:
        """Display polygons and registered office points in an MCP App.

        Discover catalog IDs first. For Esri umbrella layers select polygon
        sublayers; otherwise discovered defaults are used. At most five layers.
        No raster, exact clipping, or CRS inference for catalog layers.
        Optional nldi adds a simplified upstream basin, UT river flowlines,
        and starting/upstream streamgages from a USGS site ID (USGS-05428500).
        NLDI distance is in kilometers, defaults to 50, maximum 100; it does not
        limit the full basin. Results are network-selected, not ROI-clipped.
        ROI is the initial viewport. Empty layer_ids requires nldi. At most five
        total catalog layers plus NLDI overlays. No automatic network tracing.
        Unmarked Esri geometry is omitted; returned/displayed/omitted counts and
        specific reasons distinguish empty, failed, partial and not_renderable.
        Upstream completeness is not guaranteed. Non-App clients get
        a text summary; polygon data defaults to app-facing metadata only.
        Explicit structured_compat duplicates bounded real geometry into structured
        content for host compatibility: coordinates may enter model context/history
        and host logs. Use only with informed operator approval. No raw attributes.

        geometry_source defaults to analysis. Explicit provider mode supports
        only registered USACE Civil Works (e4e0f051-bc9a-4755-806a-0c07946668e9),
        Regulatory (7782e817-9b82-4241-a608-305ac78a88e7), and Military
        (d887b65d-7dff-4a8c-a40d-48257892e495) boundaries, without sublayer overrides.
        Also supports District Office points (754f569e-f9ec-424c-8423-a4b4a97cec2c)
        and Division Office points (a19ca264-023f-42d9-a73d-eda2997156c1).
        No automatic fallback, clipping, simplification or limit changes.
        """
        unique_ids(layer_ids)
        total = len(layer_ids) + (len(nldi.overlays) if nldi else 0)
        if not 1 <= total <= 5:
            raise ToolError(
                "invalid_selection: Select one to five total layers/overlays."
            )
        ids = [s.layer_id for s in sublayer_selections]
        unique_ids(ids)
        if not set(ids).issubset(layer_ids):
            raise ToolError("invalid_selection: Sublayers must use requested IDs.")
        if geometry_source == "provider" and (
            not set(layer_ids).issubset(PROVIDERS) or sublayer_selections
        ):
            raise ToolError("provider_denied: Select only registered USACE entries.")
        data = await build_map(
            roi,
            layer_ids,
            {s.layer_id: s.sublayers for s in sublayer_selections},
            title,
            geometry_source,
            **({"nldi": nldi} if nldi is not None else {}),
        )
        summary = {
            "title": title,
            "roi": data["roi"],
            "layers": [
                {k: v for k, v in layer.items() if k != "features"}
                | {"displayed_features": len(layer["features"])}
                for layer in data["layers"]
            ],
            "geometry_semantics": data["geometry_semantics"],
            "projection": data["projection"],
        }
        lines = [
            title,
            f"ROI (W,S,E,N): {roi.west}, {roi.south}, {roi.east}, {roi.north}",
        ]
        if geometry_delivery == "structured_compat":
            summary["geometry_delivery"] = "structured_compat"
            summary["map_compat"] = {
                "version": 1,
                "delivery": "structured_compat",
                "map": data,
            }
            lines.append(
                "STRUCTURED_COMPAT: Real geometry is included in structured content; "
                "coordinates may be available to model context, history and host logs."
            )
        for layer in summary["layers"]:
            returned = layer["features_returned"]
            lines.append(
                f"{layer['name']}: {layer['status']}; returned "
                f"{returned if returned is not None else 'unknown'}, displayed "
                f"{layer['features_displayed']}, omitted "
                f"{layer['features_omitted'] if returned is not None else 'unknown'}."
            )
            lines.extend(layer["warnings"])
        return ToolResult(
            content="\n".join(lines),
            structured_content=summary,
            meta={"spatcat/map": data},
        )
