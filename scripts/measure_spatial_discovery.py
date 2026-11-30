"""Measure public discovery payloads; run only with approved network access.

Run: .venv-linux/bin/python scripts/measure_spatial_discovery.py
No spatial queries, credentials, or catalog contents are printed or saved.
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from spatcat_mcp.api import request  # noqa: E402
from spatcat_mcp.discovery import (  # noqa: E402
    correct_capabilities,
    layer_rows,
    shape_inventory,
)
from spatcat_mcp.tools.list_spatial_layers import catalog_inventory  # noqa: E402


def measure(result):
    text = result.model_dump_json()
    return {
        "bytes": len(text.encode("utf-8")),
        "rough_tokens_chars_div_4": round(len(text) / 4),
    }


async def main():
    result = await request("analysis", "GET", "spatial/layers")
    catalog, warnings = await catalog_inventory()
    original = layer_rows(result.data)
    rows, capability_warnings = correct_capabilities(original, catalog)
    before = result.model_copy(
        update={
            "warnings": [
                "Raster distance is not implemented. Confirm per-layer capabilities."
            ]
        }
    )
    cases = {
        "full_limit_100": {"detail": "full", "limit": 100},
        "category_summary": {"group_by": "category"},
        "water_limit_25": {"category": "WATER_RESOURCES"},
        "water_limit_15": {"category": "WATER_RESOURCES", "limit": 15},
        "compact_default": {},
    }
    print("Token estimates are characters/4, not tokenizer counts.")
    print("Before: all cases used the same unfiltered, unpaginated inventory.")
    for name, options in cases.items():
        params = {
            "group_by": None,
            "category": None,
            "supports": None,
            "limit": 25,
            "offset": 0,
            "detail": "compact",
        } | options
        data = shape_inventory(rows, catalog, **params)
        after = result.model_copy(
            update={"data": data, "warnings": warnings + capability_warnings}
        )
        print(
            json.dumps(
                {"case": name, "before": measure(before), "after": measure(after)}
            )
        )
    soil = await request(
        "catalog",
        "GET",
        "layers",
        params={"query": "soil", "limit": 20, "offset": 0},
    )
    print(
        json.dumps(
            {
                "case": "query_soil",
                "unchanged_search_layers": measure(soil),
                "note": "Search deferred; spatial discovery has no query parameter.",
            }
        )
    )
    compact = shape_inventory(
        rows,
        catalog,
        group_by=None,
        category=None,
        supports=None,
        limit=25,
        offset=0,
        detail="compact",
    )
    before_per_row = measure(before)["bytes"] / len(original)
    after_per_row = measure(result.model_copy(update={"data": compact}))["bytes"] / len(
        compact["layers"]
    )
    print(
        json.dumps(
            {
                "before_bytes_per_row_including_envelope": before_per_row,
                "compact_bytes_per_row_including_envelope": after_per_row,
                "per_row_reduction_percent": round(
                    100 * (1 - after_per_row / before_per_row), 1
                ),
                "distance_flag_true": sum(r["supportsDistanceTo"] for r in rows),
            }
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
