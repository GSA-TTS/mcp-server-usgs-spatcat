"""Fixed, network-free Leaflet MCP App acceptance tool."""

from fastmcp import FastMCP
from fastmcp.tools import ToolResult

from spatcat_mcp.map_diagnostics import layer_record
from spatcat_mcp.tools.create_map import MAP_URI


def synthetic_map() -> dict:
    """Two features, three polygon pieces, and a hole; never catalog data."""
    geometries = [
        {
            "type": "Polygon",
            "coordinates": [
                [
                    [-77.055, 38.885],
                    [-77.04, 38.885],
                    [-77.04, 38.91],
                    [-77.055, 38.91],
                    [-77.055, 38.885],
                ],
                [
                    [-77.05, 38.89],
                    [-77.05, 38.90],
                    [-77.045, 38.90],
                    [-77.045, 38.89],
                    [-77.05, 38.89],
                ],
            ],
        },
        {
            "type": "MultiPolygon",
            "coordinates": [
                [
                    [
                        [-77.035, 38.885],
                        [-77.025, 38.885],
                        [-77.025, 38.895],
                        [-77.035, 38.895],
                        [-77.035, 38.885],
                    ]
                ],
                [
                    [
                        [-77.035, 38.905],
                        [-77.025, 38.905],
                        [-77.025, 38.915],
                        [-77.035, 38.915],
                        [-77.035, 38.905],
                    ]
                ],
            ],
        },
    ]
    layers = []
    for index, geometry in enumerate(geometries):
        layer = layer_record(f"synthetic-render-test-{index + 1}")
        layer.update(
            name=["SYNTHETIC polygon with hole", "SYNTHETIC multipart polygon"][index],
            status="loaded",
            upstream_query_status="not_attempted",
            completeness="complete_synthetic_fixture",
            features_returned=1,
            features_reported_upstream=1,
            features_displayed=1,
            features_omitted=0,
            positions_returned=10,
            features=[{"type": "Feature", "geometry": geometry, "properties": {}}],
            warnings=["Fixed synthetic fixture; no catalog or Analysis API queried."],
        )
        layers.append(layer)
    return {
        "version": 1,
        "title": "SYNTHETIC Leaflet MCP App rendering test",
        "roi": {"west": -77.06, "south": 38.88, "east": -77.02, "north": 38.92},
        "layers": layers,
        "synthetic": True,
        "geometry_semantics": "Fixed synthetic polygons, not USGS catalog data.",
        "projection": "Leaflet geographic viewer; no basemap.",
    }


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name="usgs_spatcat_test_map_rendering",
        app={"resourceUri": MAP_URI},
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    )
    def test_map_rendering() -> ToolResult:
        """Test Leaflet rendering inside an MCP Apps host with fixed polygons.

        No arguments, credentials, catalog queries, or server network requests.
        Server execution is network-free. The App defaults to USGS Topo and
        requests external viewport tiles on valid render; None disables basemaps,
        and USGS Imagery/Shaded Relief are available. No attributes or credentials
        sent to tiles.
        Expect
        two synthetic features: a polygon with an unfilled hole and a multipart
        polygon with two pieces. Test toggles, zoom, pan and Fit ROI. Text-only
        success does not prove visible App rendering. Never use as USGS evidence.
        """
        data = synthetic_map()
        summary = {
            "title": data["title"],
            "synthetic": True,
            "features_returned": 2,
            "features_displayed": 2,
            "features_omitted": 0,
            "roi": data["roi"],
            "network_requests": 0,
            "rendering_confirmed": False,
            # Some Apps hosts forward structuredContent but omit result _meta.
            # Only this explicitly synthetic tool exposes geometry this way.
            "synthetic_map": data,
        }
        return ToolResult(
            content=(
                "SYNTHETIC Leaflet test: 2 features delivered, 0 omitted; "
                "no catalog queries. Confirm an actual interactive App appears, "
                "the hole is unfilled, both multipart pieces appear, and "
                "toggles/zoom/pan/Fit ROI work. Text alone is not a rendering pass."
            ),
            structured_content=summary,
            meta={"spatcat/map": data},
        )
