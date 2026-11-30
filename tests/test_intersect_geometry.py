"""Local geometry reduction through MCP and mocked Analysis API HTTP requests."""

import copy
import json

import httpx
import pytest
from fastmcp import Client
from pydantic import SecretStr

from spatcat_mcp import api
from spatcat_mcp.app import mcp
from spatcat_mcp.models import ToolResult
from spatcat_mcp.tools.intersect_layers import (
    LARGE_GEOMETRY_RESPONSE_CHARACTERS,
    prepare_result,
)

POINT = {"type": "Point", "coordinates": [-105, 40]}
SHAPE = {"rings": [[[-105, 40], [-104, 40], [-104, 41], [-105, 40]]]}


def response_data():
    return {
        "totalFeatures": 3,
        "results": [
            {
                "layerId": "esri",
                "serviceType": "ESRI",
                "featureCount": 1,
                "features": [{"attributes": {"NAME": "BLM"}, "geometry": SHAPE}],
            },
            {
                "layerId": "wms",
                "serviceType": "WMS",
                "featureCount": 1,
                "features": [{"properties": {"PALETTE_INDEX": 6}, "geometry": None}],
            },
            {
                "layerId": "wfs",
                "featureCount": 1,
                "features": [{"properties": {"id": 1}, "geometry": POINT}],
            },
            {"layerId": "broken", "error": "unavailable"},
        ],
    }


@pytest.mark.parametrize("mode", [None, False, True])
async def test_geometry_modes_preserve_attributes_counts_errors_and_requests(
    monkeypatch, mode
):
    original = response_data()
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=original)

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    monkeypatch.setattr(api.settings, "spatcat_analysis_token", SecretStr(""))
    monkeypatch.setattr(
        api.settings,
        "spatcat_analysis_url",
        "https://analysis.example/spatcat-analysis",
    )
    args = {"layer_ids": ["esri", "wms", "wfs", "broken"], "geometry": POINT}
    if mode is not None:
        args["return_geometry"] = mode
    async with Client(mcp) as client:
        result = await client.call_tool("usgs_spatcat_intersect_layers", args)
    expected = copy.deepcopy(original)
    if mode is not True:
        for layer in expected["results"]:
            for feature in layer.get("features", []):
                feature["geometry"] = None
    assert result.structured_content["data"] == expected
    assert result.structured_content["warnings"] == []
    assert original == response_data()
    # Assert the real HTTP request: no invented Analysis API control is sent.
    assert calls[0].method == "POST"
    assert calls[0].url.path == "/spatcat-analysis/spatial/intersect"
    assert json.loads(calls[0].content) == {
        "layerIds": args["layer_ids"],
        "geometry": POINT,
    }


def envelope(data):
    return ToolResult(
        source="analysis",
        retrieved_at="2026-11-30T00:00:00Z",
        data=data,
        warnings=["existing upstream warning"],
    )


@pytest.mark.parametrize(
    "service", ["WFS", "PARQUET", "GEOJSON", "FLATGEOBUF", "GEOPACKAGE"]
)
def test_other_vectors_are_reduced_without_changing_fields(service):
    data = {
        "results": [
            {
                "serviceType": service,
                "featureCount": 1,
                "features": [
                    {"fields": [{"name": "id", "value": 1}], "geometry": POINT}
                ],
            }
        ],
        "totalFeatures": 1,
    }
    original = envelope(data)
    expected = copy.deepcopy(data)
    expected["results"][0]["features"][0]["geometry"] = None
    assert prepare_result(original, False).data == expected
    assert prepare_result(original, True).data == data
    assert original.data == data


def test_raster_missing_geometry_gets_null_without_changing_summary():
    original = envelope(
        {
            "results": [
                {
                    "summary": {"totalPixels": 12},
                    "features": [{"properties": {"pixelValue": 42}}],
                }
            ]
        }
    )
    output = prepare_result(original, False)
    assert output.data["results"][0]["features"][0]["geometry"] is None
    assert output.data["results"][0]["summary"] == {"totalPixels": 12}
    assert prepare_result(original, True) == original


@pytest.mark.parametrize(
    "extra,mode,present",
    [(0, True, True), (1, True, True), (1, False, True), (1, True, False)],
)
def test_warning_threshold_and_geometry_presence(extra, mode, present):
    original = envelope(
        {
            "results": [
                {
                    "features": [
                        {
                            "attributes": {"padding": ""},
                            "geometry": SHAPE if present else None,
                        }
                    ]
                }
            ]
        }
    )
    feature = original.data["results"][0]["features"][0]
    feature["attributes"]["padding"] = "a" * (
        LARGE_GEOMETRY_RESPONSE_CHARACTERS - len(original.model_dump_json()) + extra
    )
    assert len(original.model_dump_json()) == LARGE_GEOMETRY_RESPONSE_CHARACTERS + extra
    output = prepare_result(original, mode)
    expected_warning = extra > 0 and mode and present
    assert len(output.warnings) == 1 + int(expected_warning)
    if expected_warning:
        assert "return_geometry=false" in output.warnings[-1]
        assert "Geometry" in output.warnings[-1]
    assert original.warnings == ["existing upstream warning"]


async def test_schema_default_description_and_strict_boolean():
    async with Client(mcp) as client:
        tools = await client.list_tools()
        schema = next(
            t for t in tools if t.name == "usgs_spatcat_intersect_layers"
        ).input_schema
        parameter = schema["properties"]["return_geometry"]
        assert parameter["type"] == "boolean"
        assert parameter["default"] is False
        assert "Strongly recommended" in parameter["description"]
        result = await client.call_tool(
            "usgs_spatcat_intersect_layers",
            {"layer_ids": ["esri"], "geometry": POINT, "return_geometry": "false"},
            raise_on_error=False,
        )
        assert result.is_error
