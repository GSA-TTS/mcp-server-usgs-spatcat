"""Discovery shaping and MCP integration without live service probes."""

import copy

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from spatcat_mcp.app import mcp
from spatcat_mcp.discovery import correct_capabilities, shape_inventory
from spatcat_mcp.models import ToolResult
from spatcat_mcp.tools import list_spatial_layers as tool


def inventories(count=95):
    rows, catalog = [], []
    for i in range(count):
        rows.append(
            {
                "id": f"id-{i:03}",
                "name": f"Layer {i // 2:03}",
                "category": "SOILS" if i % 2 else "WATER_RESOURCES",
                "serviceType": "WMS",
                "sourceAgency": "USGS",
                "geometryType": None,
                "supportsIntersect": True,
                "supportsDistanceTo": True,
                "supportedGeometryInputs": ["point", "polygon"],
            }
        )
        catalog.append(
            {
                "id": f"id-{i:03}",
                "name": f"Layer {i // 2:03}",
                "category": rows[-1]["category"],
                "categoryLabel": "Soils" if i % 2 else "Water Resources",
                "endpoints": [
                    {"serviceType": "WCS" if i % 3 else "WFS", "role": "analysis"}
                ],
            }
        )
    return rows, catalog


def shape(rows, catalog, **kwargs):
    return shape_inventory(
        rows,
        catalog,
        **(
            {
                "group_by": None,
                "category": None,
                "supports": None,
                "limit": 25,
                "offset": 0,
                "detail": "compact",
            }
            | kwargs
        ),
    )


def test_capability_table_and_no_mutation():
    rows, catalog = inventories()
    original = copy.deepcopy(rows)
    corrected, warnings = correct_capabilities(rows, catalog)
    assert not warnings
    for row, metadata in zip(corrected, catalog):
        path = metadata["endpoints"][0]["serviceType"]
        assert row["supportsDistanceTo"] == (path == "WFS")
        # Table models documented dispatch support, not a live upstream assertion.
        if row["supportsDistanceTo"]:
            assert path not in {"WCS", "COG"}
        assert row["supportsIntersect"] is True
    assert rows == original


def test_complete_page_walk_and_full_reconstruction():
    rows, catalog = inventories()
    rows, _ = correct_capabilities(rows, catalog)
    ids, offset = [], 0
    while True:
        compact = shape(rows, catalog, offset=offset)
        full = shape(rows, catalog, offset=offset, detail="full")
        for row, complete in zip(compact["layers"], full["layers"]):
            reconstructed = compact["defaults"] | compact["exceptions"].get(
                row["id"], {}
            )
            assert all(complete[k] == v for k, v in reconstructed.items())
            assert "sourceAgency" not in row and "geometryType" not in row
        ids.extend(r["id"] for r in compact["layers"])
        if not compact["hasMore"]:
            assert compact["nextOffset"] is None
            break
        offset = compact["nextOffset"]
    assert len(ids) == len(set(ids)) == compact["total"] == 95
    assert set(ids) == {r["id"] for r in rows}
    empty = shape(rows, catalog, offset=1000)
    assert empty["layers"] == [] and empty["total"] == 95
    assert empty["defaults"] == empty["exceptions"] == {}


def test_summary_filtered_counts_and_empty():
    rows, catalog = inventories()
    rows, _ = correct_capabilities(rows, catalog)
    summary = shape(rows, catalog, group_by="category", supports="distance")
    assert "layers" not in summary
    assert [r["category"] for r in summary["categories"]] == [
        "SOILS",
        "WATER_RESOURCES",
    ]
    for category in summary["categories"]:
        page = shape(rows, catalog, category=category["category"], supports="distance")
        assert page["total"] == category["count"]
    for row in rows:
        row["supportsIntersect"] = False
    assert shape(rows, catalog, supports="intersect")["total"] == 0


@pytest.mark.parametrize(
    "kwargs,param",
    [
        ({"limit": 101}, "limit"),
        ({"offset": -1}, "offset"),
        ({"category": "INVALID"}, "category"),
        ({"supports": "invalid"}, "supports"),
        ({"group_by": "service"}, "group_by"),
        ({"detail": "invalid"}, "detail"),
    ],
)
def test_parameter_errors(kwargs, param):
    rows, catalog = inventories()
    with pytest.raises(ToolError, match=f"invalid_{param}"):
        shape(rows, catalog, **kwargs)


async def test_mcp_inventory_paging_and_warnings(monkeypatch):
    rows, catalog = inventories(141)
    calls = []

    async def request(source, method, path, **kwargs):
        calls.append((source, method, path, kwargs))
        if source == "analysis":
            data = {"layers": rows, "total": 141, "operations": {"static": True}}
        else:
            offset = kwargs["params"]["offset"]
            data = {"layers": catalog[offset : offset + 100], "total": 141}
        return ToolResult(
            source=source,
            retrieved_at="2026-11-30T00:00:00Z",
            data=data,
            warnings=["upstream warning"],
        )

    monkeypatch.setattr(tool, "request", request)
    async with Client(mcp) as client:
        output = await client.call_tool("usgs_spatcat_list_spatial_layers", {})
    assert output.structured_content["data"]["returned"] == 25
    assert output.structured_content["warnings"] == ["upstream warning"]
    assert "operations" not in output.structured_content["data"]
    assert calls[0][:3] == ("analysis", "GET", "spatial/layers")
    assert [c[3]["params"]["offset"] for c in calls[1:]] == [0, 100]


async def test_incomplete_catalog_fails_closed(monkeypatch):
    async def request(*args, **kwargs):
        return ToolResult(
            source="catalog", retrieved_at="now", data={"layers": [], "total": 1}
        )

    monkeypatch.setattr(tool, "request", request)
    with pytest.raises(ToolError, match="incomplete"):
        await tool.catalog_inventory()


def test_ambiguous_wms_preserves_claim_with_warning():
    rows, catalog = inventories(1)
    catalog[0]["endpoints"] = []
    output, warnings = correct_capabilities(rows, catalog)
    assert output[0]["supportsDistanceTo"] is True
    assert "ambiguous" in warnings[0]


def test_geometry_exceptions_are_page_scoped_and_minimal():
    rows, catalog = inventories(3)
    rows[0]["geometryType"] = "Polygon"
    rows[0]["supportedGeometryInputs"] = ["point"]
    rows[0]["supportsIntersect"] = False
    page = shape(rows, catalog)
    assert page["exceptions"] == {
        rows[0]["id"]: {
            "supportsIntersect": False,
            "supportedGeometryInputs": ["point"],
        }
    }
    assert page["layers"][0]["geometryType"] == "Polygon"
    assert shape(rows, catalog, offset=1)["exceptions"] == {}


@pytest.mark.parametrize("count", [0, 1])
def test_empty_and_singleton_inventories(count):
    rows, catalog = inventories(count)
    data = shape(rows, catalog)
    assert data["total"] == data["returned"] == count
    assert data["nextOffset"] is None
    assert not data["hasMore"]


async def test_schema_bounds_and_parameter_specific_errors(monkeypatch):
    rows, catalog = inventories(1)

    async def request(source, method, path, **kwargs):
        return ToolResult(
            source=source,
            retrieved_at="now",
            data={"layers": rows if source == "analysis" else catalog, "total": 1},
        )

    monkeypatch.setattr(tool, "request", request)
    async with Client(mcp) as client:
        tools = await client.list_tools()
        schema = next(
            t for t in tools if t.name == "usgs_spatcat_list_spatial_layers"
        ).input_schema["properties"]
        assert schema["limit"]["minimum"] == 1
        assert schema["limit"]["maximum"] == 100
        assert schema["limit"]["default"] == 25
        assert schema["offset"]["minimum"] == 0
        for args, message in (
            ({"limit": 0}, "invalid_limit"),
            ({"limit": 101}, "invalid_limit"),
            ({"offset": -1}, "invalid_offset"),
        ):
            with pytest.raises(ToolError, match=message):
                await client.call_tool("usgs_spatcat_list_spatial_layers", args)


def test_full_mode_preserves_unspecified_and_known_geometry_types():
    rows, catalog = inventories(3)
    rows[0]["serviceType"] = "ESRI_MAP_SERVER"
    rows[1]["serviceType"] = "ESRI_FEATURE_SERVICE"
    rows[2]["geometryType"] = "Polygon"
    output = shape(rows, catalog, detail="full")
    assert output["layers"] == rows
    assert [r["geometryType"] for r in output["layers"]] == [None, None, "Polygon"]


async def test_catalog_total_change_is_reported(monkeypatch):
    _, catalog = inventories(101)

    async def request(*args, **kwargs):
        offset = kwargs["params"]["offset"]
        return ToolResult(
            source="catalog",
            retrieved_at="now",
            data={
                "layers": catalog[offset : offset + 100],
                "total": 101 if offset == 0 else 100,
            },
        )

    monkeypatch.setattr(tool, "request", request)
    with pytest.raises(ToolError, match="inventory_changed"):
        await tool.catalog_inventory()
