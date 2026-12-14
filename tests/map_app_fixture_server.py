"""DEVELOPMENT ONLY: real create_map wiring with fixed synthetic API responses.

Run from the repository root with the existing Python environment. No network
requests are made. Never deploy this entry point or use it as catalog evidence.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from spatcat_mcp import mapping  # noqa: E402
from spatcat_mcp.app import mcp  # noqa: E402
from spatcat_mcp.models import ToolResult  # noqa: E402

FIXTURE_ID = "development-polygon-fixture"
FIXTURE_GEOMETRY = {
    "type": "Polygon",
    "coordinates": [
        [
            [-77.05, 38.89],
            [-77.03, 38.89],
            [-77.03, 38.91],
            [-77.05, 38.91],
            [-77.05, 38.89],
        ]
    ],
}


async def fixture_request(source, method, path, **kwargs):
    if source == "catalog" and path == f"layers/{FIXTURE_ID}":
        data = {
            "id": FIXTURE_ID,
            "name": "SYNTHETIC DEVELOPMENT POLYGON",
            "serviceType": "GEOJSON",
            "geometryType": "Polygon",
        }
    elif source == "analysis" and path == "spatial/intersect":
        data = {
            "results": [
                {
                    "layerId": FIXTURE_ID,
                    "featureCount": 1,
                    "features": [{"geometry": FIXTURE_GEOMETRY}],
                }
            ]
        }
    else:
        from fastmcp.exceptions import ToolError

        raise ToolError(
            "fixture_only: Use development-polygon-fixture, not catalog IDs."
        )
    return ToolResult(source=source, retrieved_at="2026-12-08T00:00:00Z", data=data)


if __name__ == "__main__":
    mapping.request = fixture_request
    mcp.run(transport="stdio")
