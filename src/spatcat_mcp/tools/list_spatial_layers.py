"""Discover queryable layers and upstream capability metadata."""

from typing import Annotated

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from spatcat_mcp.api import request
from spatcat_mcp.discovery import (
    MAX_CATALOG_LAYERS,
    correct_capabilities,
    layer_rows,
    shape_inventory,
)
from spatcat_mcp.models import ToolResult
from spatcat_mcp.tools.common import READ_ONLY


async def catalog_inventory():
    """Read bounded catalog pages; fail closed on gaps or catalog churn."""
    rows, warnings = [], []
    total = None
    while total is None or len(rows) < total:
        result = await request(
            "catalog", "GET", "layers", params={"limit": 100, "offset": len(rows)}
        )
        page = layer_rows(result.data)
        count = result.data.get("total")
        if type(count) is not int or not 0 <= count <= MAX_CATALOG_LAYERS:
            raise ToolError(
                "invalid_response: Catalog total is invalid or exceeds safety limit."
            )
        if total is not None and count != total:
            raise ToolError(
                "inventory_changed: Catalog changed while paging; retry discovery."
            )
        total = count
        if (not page and len(rows) < total) or len(rows) + len(page) > total:
            raise ToolError("invalid_response: Catalog pagination is incomplete.")
        rows.extend(page)
        warnings.extend(result.warnings)
    layer_rows({"layers": rows})
    return rows, warnings


def register(mcp: FastMCP) -> None:
    @mcp.tool(name="usgs_spatcat_list_spatial_layers", annotations=READ_ONLY)
    async def list_spatial_layers(
        group_by: Annotated[
            str | None,
            Field(json_schema_extra={"enum": ["category", None]}),
        ] = None,
        category: str | None = None,
        supports: Annotated[
            str | None,
            Field(json_schema_extra={"enum": ["intersect", "distance", None]}),
        ] = None,
        limit: Annotated[
            int, Field(json_schema_extra={"minimum": 1, "maximum": 100})
        ] = 25,
        offset: Annotated[int, Field(json_schema_extra={"minimum": 0})] = 0,
        detail: Annotated[
            str, Field(json_schema_extra={"enum": ["compact", "full"]})
        ] = "compact",
    ) -> ToolResult:
        """Start with group_by='category', then filter by category/supports, then
        use get_layer for details. Use search_layers for name/description searches.

        group_by accepts 'category'; supports accepts 'intersect' or 'distance'.
        limit is 1–100 (default 25), offset is non-negative. detail is 'compact'
        (default, page-specific capability defaults/exceptions) or 'full'.
        Summary respects category/supports but ignores pagination/detail.
        Pagination is local and sorted by case-folded name, then ID. Each call
        refreshes inventories, so catalog changes between calls can shift pages.
        Confirmed WCS/COG analysis paths do not support raster distance.
        Other capability flags are upstream claims, not live service validation.
        geometryType may be null (unspecified upstream), not necessarily a
        multi-sublayer indicator; use get_sublayers for Esri MapServer geometry
        types per sublayer. Full mode preserves upstream geometryType values.
        Catalog enrichment and upstream full-inventory transfer still occur.
        """
        result = await request("analysis", "GET", "spatial/layers")
        rows = layer_rows(result.data)
        if result.data.get("total") != len(rows):
            raise ToolError("invalid_response: Spatial inventory is incomplete.")
        catalog, warnings = await catalog_inventory()
        if not {r["id"] for r in rows} <= {r["id"] for r in catalog}:
            raise ToolError(
                "inventory_changed: Spatial/catalog IDs disagree; retry discovery."
            )
        rows, capability_warnings = correct_capabilities(rows, catalog)
        data = shape_inventory(
            rows,
            catalog,
            group_by=group_by,
            category=category,
            supports=supports,
            limit=limit,
            offset=offset,
            detail=detail,
        )
        return result.model_copy(
            update={
                "data": data,
                "warnings": list(
                    dict.fromkeys(result.warnings + warnings + capability_warnings)
                ),
            }
        )
