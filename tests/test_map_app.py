"""Deterministic map workflow, geometry and MCP Apps protocol checks."""

import json
import shutil
import subprocess
from pathlib import Path

import anyio
import httpx
import pytest
from fastmcp import Client
from pydantic import ValidationError

from spatcat_mcp import api, mapping
from spatcat_mcp.app import mcp
from spatcat_mcp.map_diagnostics import inspect_geometry
from spatcat_mcp.map_geometry import polygon_geometry
from spatcat_mcp.map_models import MapQueryGeometry, MapROI

ROI = {"west": -107.0, "east": -106.0, "south": 35.0, "north": 36.0}
RING = [[-107, 35], [-106, 35], [-106, 36], [-107, 36], [-107, 35]]
POLYGON = {"type": "Polygon", "coordinates": [RING]}


@pytest.mark.parametrize(
    "change",
    [
        {"west": -106},
        {"north": 35},
        {"west": True},
        {"east": float("nan")},
        {"east": 181},
        {"north": 91},
        {"extra": 1},
        {"west": "-107"},
    ],
)
def test_invalid_roi(change):
    with pytest.raises(ValidationError):
        MapROI(**(ROI | change))


def test_roi_polygon():
    assert MapROI(**ROI).polygon() == POLYGON


@pytest.mark.parametrize(
    "query",
    [
        {"type": "Point", "coordinates": [-71.06, 42.36]},
        POLYGON,
        {"type": "MultiPolygon", "coordinates": [POLYGON["coordinates"]]},
    ],
)
async def test_exact_selection_single_query_and_named_matches(monkeypatch, query):
    calls = []

    def handler(request):
        calls.append(request)
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "id": "good",
                    "name": "Boundary",
                    "serviceType": "GEOJSON",
                    "displayField": "DISTRICT",
                    "objectIdField": "OID",
                },
            )
        geometry = json.loads(request.content)["geometry"]
        # The neighboring feature would match only the viewport query.
        features = [
            {
                "geometry": POLYGON,
                "attributes": {
                    "DISTRICT": "Test district",
                    "OID": 17,
                    "phone": "WITHHELD",
                },
            }
        ]
        if geometry != query:
            features.append({"geometry": POLYGON, "properties": {"name": "Neighbor"}})
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "layerId": "good",
                        "features": features,
                        "sublayerId": 4,
                    }
                ]
            },
        )

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    monkeypatch.setattr(api.settings, "spatcat_catalog_url", "https://catalog.example")
    monkeypatch.setattr(
        api.settings, "spatcat_analysis_url", "https://analysis.example"
    )
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI,
                "layer_ids": ["good"],
                "query_geometry": query,
            },
        )
    summary = result.structured_content
    assert summary["layers"][0]["matches"] == [
        {
            "id": "17",
            "label": "Test district",
            "layer_id": "good",
            "sublayer_id": 4,
        }
    ]
    assert "coordinates" not in json.dumps(summary)
    assert "WITHHELD" not in json.dumps(result.meta)
    assert "Neighbor" not in json.dumps(result.meta)
    assert result.meta["spatcat/map"]["query_geometry"] == query
    assert result.meta["spatcat/map"]["roi"] == ROI
    assert len([r for r in calls if r.method == "POST"]) == 1
    assert "Test district" in result.content[0].text


@pytest.mark.parametrize(
    "query",
    [
        {"type": "Point", "coordinates": [True, 42]},
        {"type": "Point", "coordinates": [-71, float("nan")]},
        {"type": "LineString", "coordinates": [[0, 0], [1, 1]]},
        {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1]]]},
    ],
)
async def test_invalid_query_before_network(monkeypatch, query):
    calls = install_api(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI,
                "layer_ids": ["good"],
                "query_geometry": query,
            },
            raise_on_error=False,
        )
    assert result.is_error and not calls


def test_identity_is_bounded_and_missing_labels_not_invented():
    features = [
        {
            "geometry": POLYGON,
            "id": True,
            "properties": {
                "name": {"secret": "WITHHELD"},
                "label": "bad\nlabel",
            },
        },
        {
            "geometry": POLYGON,
            "id": "x" * 129,
            "properties": {
                "name": "x" * 200,
                "phone": "WITHHELD",
            },
        },
    ]
    result = mapping.normalize_result(
        {"results": [{"layerId": "a", "features": features}]}, "a"
    )
    assert result["features"][0]["properties"] == {"layer_id": "a"}
    assert "id" not in result["features"][0]
    assert len(result["features"][1]["properties"]["label"]) == 160
    assert "WITHHELD" not in json.dumps(result)


async def test_query_overlay_counts_against_map_budget(monkeypatch):
    install_api(monkeypatch)
    monkeypatch.setattr(mapping, "MAX_POSITIONS", 5)
    data = await mapping.build_map(
        MapROI(**ROI),
        ["good"],
        {},
        "Map",
        query_geometry=MapQueryGeometry(type="Point", coordinates=[-71, 42]),
    )
    assert data["layers"][0]["features_displayed"] == 0
    assert data["layers"][0]["omissions"]["coordinate_budget"] == 1


def test_standard_geojson_and_esri_holes_islands():
    assert polygon_geometry(POLYGON) == POLYGON
    outer = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    hole = [[2, 2], [8, 2], [8, 8], [2, 8], [2, 2]]
    island = [[3, 3], [4, 3], [4, 4], [3, 4], [3, 3]]
    separate = [[20, 0], [21, 0], [21, 1], [20, 1], [20, 0]]
    value = {
        "rings": [hole, separate, island, outer],
        "spatialReference": {"wkid": 4326},
    }
    result = polygon_geometry(value)
    assert result["type"] == "MultiPolygon"
    assert result["coordinates"] == [[separate], [island], [outer, hole]]


@pytest.mark.parametrize(
    "value",
    [
        None,
        {"rings": [RING]},
        {"rings": [RING], "spatialReference": {"wkid": 3857}},
        {"type": "Point", "coordinates": [-106, 35]},
        POLYGON | {"crs": "EPSG:3857"},
        {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [0, 1]]]},
    ],
)
def test_geometry_rejects_ambiguous_or_unsupported(value):
    with pytest.raises((ValueError, TypeError)):
        polygon_geometry(value)


def install_api(monkeypatch, *, invalid_geometry=False):
    calls = []

    def handler(request):
        calls.append(request)
        if "/layers/" in request.url.path and not request.url.path.endswith(
            "sublayers"
        ):
            layer_id = request.url.path.split("/")[-1]
            return httpx.Response(
                200,
                json={
                    "id": layer_id,
                    "name": "<script>data</script>",
                    "serviceType": "GEOJSON",
                },
            )
        body = json.loads(request.content)
        layer_id = body["layerIds"][0]
        group = {
            "layerId": layer_id,
            "features": [
                {
                    "geometry": {"rings": [RING]} if invalid_geometry else POLYGON,
                    "properties": {"secret": "should-not-be-returned"},
                }
            ],
        }
        if layer_id == "broken":
            group = {"layerId": layer_id, "error": "raw sensitive diagnostic"}
        if layer_id == "empty":
            group["features"] = []
        return httpx.Response(200, json={"results": [group]})

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    monkeypatch.setattr(
        api.settings, "spatcat_catalog_url", "https://catalog.example/api"
    )
    monkeypatch.setattr(
        api.settings, "spatcat_analysis_url", "https://analysis.example/api"
    )
    return calls


async def test_map_metadata_payload_summary_partial_and_requests(monkeypatch):
    calls = install_api(monkeypatch)
    async with Client(mcp) as client:
        tools = await client.list_tools()
        tool = next(t for t in tools if t.name == "usgs_spatcat_create_map")
        assert tool.meta["ui"]["resourceUri"] == "ui://spatcat/map"
        resource = await client.read_resource("ui://spatcat/map")
        assert resource[0].mime_type == "text/html;profile=mcp-app"
        assert "ui/initialize" in resource[0].text
        assert resource[0].meta["ui"]["csp"]["connectDomains"] == []
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI,
                "layer_ids": ["good", "broken", "empty"],
            },
        )
    wire = result.structured_content
    assert [layer["status"] for layer in wire["layers"]] == [
        "loaded",
        "failed",
        "empty",
    ]
    assert "coordinates" not in json.dumps(wire)
    raw = result.meta["spatcat/map"]
    assert raw["layers"][0]["features"][0]["geometry"] == POLYGON
    assert "should-not-be-returned" not in json.dumps(raw)
    assert "raw sensitive diagnostic" not in json.dumps(raw)
    posts = [r for r in calls if r.method == "POST"]
    assert len(posts) == 3
    assert all(json.loads(r.content)["geometry"] == POLYGON for r in posts)
    assert all(set(json.loads(r.content)) == {"layerIds", "geometry"} for r in posts)


async def test_unmarked_esri_is_incomplete_not_empty_success(monkeypatch):
    install_api(monkeypatch, invalid_geometry=True)
    data = await mapping.build_map(MapROI(**ROI), ["good"], {}, "Map")
    assert data["layers"][0]["status"] == "not_renderable"
    assert data["layers"][0]["features_returned"] == 1
    assert data["layers"][0]["omissions"]["missing_output_crs"] == 1
    assert data["layers"][0]["features"] == []


async def test_explicit_real_structured_compat(monkeypatch):
    install_api(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI,
                "layer_ids": ["good"],
                "geometry_delivery": "structured_compat",
            },
        )
    summary = result.structured_content
    assert summary["geometry_delivery"] == "structured_compat"
    assert summary["map_compat"]["map"] == result.meta["spatcat/map"]
    assert summary["map_compat"]["version"] == 1
    assert summary["map_compat"]["delivery"] == "structured_compat"
    assert "should-not-be-returned" not in json.dumps(summary)
    assert "STRUCTURED_COMPAT" in result.content[0].text


async def test_compat_preserves_map_budget(monkeypatch):
    install_api(monkeypatch)
    monkeypatch.setattr(mapping, "MAX_MAP_BYTES", 1)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI,
                "layer_ids": ["good"],
                "geometry_delivery": "structured_compat",
            },
        )
    layer = result.structured_content["map_compat"]["map"]["layers"][0]
    assert not layer["features"] and layer["features_omitted"] == 1


async def test_aggregate_budget(monkeypatch):
    install_api(monkeypatch)
    monkeypatch.setattr(mapping, "MAX_MAP_BYTES", 1)
    data = await mapping.build_map(MapROI(**ROI), ["good"], {}, "Map")
    assert data["layers"][0]["features"] == []
    assert data["layers"][0]["status"] == "not_renderable"
    assert data["layers"][0]["omissions"]["payload_budget"] == 1


async def test_invalid_selections_before_network(monkeypatch):
    calls = install_api(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI,
                "layer_ids": ["good"],
                "sublayer_selections": [{"layer_id": "other", "sublayers": [1]}],
            },
            raise_on_error=False,
        )
    assert result.is_error
    assert calls == []


def test_feature_budget_and_upstream_cap(monkeypatch):
    monkeypatch.setattr(mapping, "MAX_FEATURES", 1)
    data = {
        "results": [
            {
                "layerId": "good",
                "exceededTransferLimit": True,
                "features": [{"geometry": POLYGON}] * 2,
            }
        ]
    }
    result = mapping.normalize_result(data, "good")
    assert result["features_displayed"] == 1
    assert result["features_omitted"] == 1
    assert result["status"] == "partial"


def test_ui_source_security_and_package_configuration():
    html = Path("src/spatcat_mcp/ui/map.template.html").read_text()
    assert "event.source !== window.parent" in html
    assert "event.origin !== hostOrigin" in html
    assert "textContent" in html
    html = html.replace(
        "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
        "approved-usgs-tiles",
    )
    html = html.replace(
        "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
        "approved-usgs-imagery",
    )
    html = html.replace(
        "https://basemap.nationalmap.gov/arcgis/rest/services/USGSShadedReliefOnly/MapServer/tile/{z}/{y}/{x}",
        "approved-usgs-shaded-relief",
    )
    for prohibited in ("innerHTML", "fetch(", "http://", "https://", "eval("):
        # SVG namespace is an identifier, not a network request.
        assert prohibited not in html.replace('"http://www.w3.org/2000/svg"', '"svg"')


@pytest.mark.parametrize(
    "rings",
    [
        [[[0, 0], [4, 4], [0, 4], [4, 0], [0, 0]]],
        [
            [[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]],
            [[3, 3], [5, 3], [5, 5], [3, 5], [3, 3]],
        ],
    ],
)
def test_esri_crossing_rings_rejected(rings):
    with pytest.raises(ValueError):
        polygon_geometry({"rings": rings, "spatialReference": {"wkid": 4326}})


async def test_esri_selection_and_exact_body(monkeypatch):
    calls = []

    def handler(request):
        calls.append(request)
        if request.url.path.endswith("sublayers"):
            return httpx.Response(
                200,
                json={
                    "defaultSublayers": [5],
                    "sublayers": [
                        {"id": 5, "geometryType": "esriGeometryPolygon"},
                        {"id": 0, "geometryType": "esriGeometryPolyline"},
                    ],
                },
            )
        if request.method == "GET":
            return httpx.Response(
                200, json={"id": "good", "serviceType": "ESRI_MAP_SERVER"}
            )
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "layerId": "good",
                        "features": [
                            {
                                "geometry": {
                                    "rings": [RING],
                                    "spatialReference": {"wkid": 4326},
                                }
                            },
                        ],
                    }
                ]
            },
        )

    install_api(monkeypatch)
    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    data = await mapping.build_map(MapROI(**ROI), ["good"], {}, "Map")
    assert data["layers"][0]["status"] == "loaded"
    assert json.loads(calls[-1].content) == {
        "layerIds": ["good"],
        "geometry": POLYGON,
        "sublayers": [5],
    }
    calls.clear()
    data = await mapping.build_map(MapROI(**ROI), ["good"], {"good": [0]}, "Map")
    assert data["layers"][0]["status"] == "failed"
    assert all(r.method == "GET" for r in calls)


async def test_deadline_and_concurrency(monkeypatch):
    active, maximum = 0, 0

    async def slow(*args):
        nonlocal active, maximum
        active += 1
        maximum = max(maximum, active)
        try:
            await anyio.sleep(1)
        finally:
            active -= 1

    monkeypatch.setattr(mapping, "retrieve_layer", slow)
    monkeypatch.setattr(mapping, "MAP_DEADLINE", 0.01)
    data = await mapping.build_map(MapROI(**ROI), ["a", "b", "c"], {}, "Map")
    assert maximum == 2 and active == 0
    assert all(layer["status"] == "failed" for layer in data["layers"])


async def test_layer_deadline(monkeypatch):
    async def slow(*args, **kwargs):
        await anyio.sleep(1)

    monkeypatch.setattr(mapping, "request", slow)
    monkeypatch.setattr(mapping, "LAYER_DEADLINE", 0.01)
    data = await mapping.retrieve_layer("good", MapROI(**ROI), None)
    assert data["status"] == "failed"
    assert "deadline" in data["warnings"][0]


def test_ui_bridge_node():
    node = shutil.which("node")
    assert node, "Node.js is required for the dependency-free MCP App UI checks."
    result = subprocess.run(
        [node, "tests/map_app_ui.cjs"], capture_output=True, text=True, timeout=20
    )
    assert result.returncode == 0, result.stderr
    assert "PASS" in result.stdout


def test_leaflet_demo_logic():
    node = shutil.which("node")
    assert node, "Node.js is required for renderer checks."
    result = subprocess.run(
        [node, "test.cjs"],
        cwd="tests/leaflet-demo",
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert "PASS" in result.stdout


def test_production_leaflet_assets():
    root = Path("src/spatcat_mcp/ui")
    html = (root / "map.html").read_text()
    assert "Leaflet" in html and "L.geoJSON" in html
    assert "/* LEAFLET_JS */" not in html and "/* LEAFLET_CSS */" not in html
    assert "data:image/png;base64," in html
    assert "BSD 2-Clause" in (root / "LEAFLET-LICENSE.txt").read_text()
    lock = json.loads((root / "package-lock.json").read_text())
    assert lock["packages"]["node_modules/leaflet"]["version"] == "1.9.4"
    # Freshness check when developer dependencies are installed; clean Python
    # checkouts still validate the checked-in self-contained HTML above.
    if (root / "node_modules/leaflet").exists():
        result = subprocess.run(
            [shutil.which("node"), str(root / "build.cjs"), "--check"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert result.returncode == 0, result.stderr


async def test_synthetic_render_tool_no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Synthetic test must not call an API")

    monkeypatch.setattr(mapping, "request", forbidden)
    monkeypatch.setattr(api, "request", forbidden)
    monkeypatch.setattr(api, "transport", forbidden)
    async with Client(mcp) as client:
        tools = await client.list_tools()
        tool = next(t for t in tools if t.name == "usgs_spatcat_test_map_rendering")
        assert tool.meta["ui"]["resourceUri"] == "ui://spatcat/map"
        assert tool.annotations.open_world_hint is False
        assert not tool.input_schema.get("required")
        result = await client.call_tool(tool.name, {})
        resource = await client.read_resource("ui://spatcat/map")
    assert result.structured_content["synthetic"] is True
    assert result.structured_content["features_displayed"] == 2
    assert result.structured_content["rendering_confirmed"] is False
    assert result.structured_content["synthetic_map"] == result.meta["spatcat/map"]
    data = result.meta["spatcat/map"]
    assert len(data["layers"]) == 2
    shapes = [layer["features"][0]["geometry"] for layer in data["layers"]]
    assert len(shapes[0]["coordinates"]) == 2
    assert shapes[1]["type"] == "MultiPolygon"
    assert len(shapes[1]["coordinates"]) == 2
    for shape in shapes:
        assert polygon_geometry(shape) == shape
    assert "L.geoJSON" in resource[0].text


async def test_synthetic_render_tool_regular_server_stdio():
    """Exercise the same entry point a local MCP host launches, without APIs."""
    import sys

    from fastmcp.client.transports import StdioTransport

    async with Client(
        StdioTransport(
            command=sys.executable,
            args=["-m", "spatcat_mcp.app"],
            env={"MCP_TRANSPORT": "stdio", "PORT": "", "DATABRICKS_APP_PORT": ""},
        )
    ) as client:
        tools = await client.list_tools()
        assert len(tools) == 12
        tool = next(t for t in tools if t.name == "usgs_spatcat_test_map_rendering")
        assert tool.meta["ui"]["resourceUri"] == "ui://spatcat/map"
        result = await client.call_tool(tool.name, {})
        assert result.structured_content["features_displayed"] == 2
        assert result.structured_content["network_requests"] == 0
        assert result.structured_content["rendering_confirmed"] is False
        assert len(result.meta["spatcat/map"]["layers"]) == 2
        assert result.structured_content["synthetic_map"] == result.meta["spatcat/map"]
        resource = await client.read_resource("ui://spatcat/map")
        assert resource[0].mime_type == "text/html;profile=mcp-app"
        assert "L.geoJSON" in resource[0].text
        assert resource[0].meta["ui"]["csp"]["connectDomains"] == []
        assert resource[0].meta["ui"]["csp"]["resourceDomains"] == [
            "https://basemap.nationalmap.gov"
        ]
        assert resource[0].meta["ui"]["csp"]["frameDomains"] == []


def test_diagnostic_counts_reconcile():
    features = [
        {"geometry": POLYGON},
        {"geometry": {"rings": [RING]}},
        {"geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}},
        {"geometry": None},
        {"geometry": {"type": "Polygon", "coordinates": [[[0, 0]]]}},
    ]
    result = mapping.normalize_result(
        {
            "results": [
                {
                    "layerId": "good",
                    "featureCount": 5,
                    "features": features,
                }
            ]
        },
        "good",
    )
    assert result["features_returned"] == result["features_reported_upstream"] == 5
    assert result["features_displayed"] == 1
    assert result["features_omitted"] == 4
    assert sum(result["omissions"].values()) == 4
    assert result["status"] == "partial"
    assert result["omissions"]["missing_output_crs"] == 1
    assert result["omissions"]["unsupported_geometry"] == 1
    assert result["omissions"]["missing_geometry"] == 1
    assert result["omissions"]["invalid_geometry"] == 1


def test_missing_crs_primary_secondary_size_limits():
    ring = [[0, 0]] * 23576
    geometry, reason, count, limits = inspect_geometry({"rings": [ring]})
    assert geometry is None and reason == "missing_output_crs"
    assert count == 23576
    assert set(limits) == {"esri_segments"}


async def test_size_failure_counts_unknown_and_lower_bound(monkeypatch):
    calls = install_api(monkeypatch)
    monkeypatch.setattr(api, "MAX_RESPONSE_BYTES", 100)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI,
                "layer_ids": ["good"],
            },
        )
    layer = result.structured_content["layers"][0]
    assert layer["status"] == "failed"
    assert layer["features_returned"] is None
    assert layer["features_omitted"] is None
    assert layer["features_displayed"] == 0
    issue = layer["issues"][0]
    assert issue["limit_bytes"] == 100
    assert issue["observed_bytes_lower_bound"] > 100
    assert issue["full_response_bytes"] is None
    assert "returned unknown" in result.content[0].text
    assert "Smaller ROIs" in result.content[0].text
    assert calls


def test_geometry_limit_explicit_not_topology():
    result = inspect_geometry(
        {"rings": [RING * 300], "spatialReference": {"wkid": 4326}}
    )
    assert result[1] == "geometry_limit"
    assert "esri_segments" in result[3]


@pytest.mark.parametrize("kind", ["Point", "LineString"])
async def test_known_non_polygon_rejected_before_intersect(monkeypatch, kind):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"id": "good", "geometryType": kind})

    install_api(monkeypatch)
    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    layer = await mapping.retrieve_layer("good", MapROI(**ROI), None)
    assert layer["status"] == "unsupported"
    assert layer["features_returned"] is None
    assert layer["upstream_query_status"] == "not_attempted"
    assert len(calls) == 1 and calls[0].method == "GET"


async def test_feature_service_indexed_suitability_unknown(monkeypatch):
    from spatcat_mcp.map_suitability import inspect_metadata, select_polygon_sublayers

    metadata = {
        "serviceType": "ESRI_FEATURE_SERVICE",
        "serviceUrl": "https://example.test/FeatureServer/4",
        "layerMetadata": {"layerType": "VECTOR"},
    }
    assert await select_polygon_sublayers("good", metadata, None) is None
    assert inspect_metadata(metadata)["status"] == "unknown"


def test_layer_error_allowlist():
    from spatcat_mcp.map_diagnostics import LayerQueryFailure

    error = LayerQueryFailure(
        {"code": "UPSTREAM_ERROR", "status": 503, "message": "secret-token-and-url"}
    )
    assert error.issue == {
        "code": "UPSTREAM_LAYER_FAILED",
        "upstream_code": "UPSTREAM_ERROR",
        "upstream_status": 503,
    }
    assert "secret-token" not in str(error)
    assert "No allowlisted" in str(LayerQueryFailure("raw secret-token"))


def test_measured_limits_in_warnings():
    result = mapping.normalize_result(
        {
            "results": [
                {
                    "layerId": "good",
                    "features": [
                        {"geometry": {"rings": [[[0, 0]] * 23576]}},
                    ],
                }
            ]
        },
        "good",
    )
    assert result["geometry_measurements"]["max_positions_per_feature"] == 23576
    assert result["geometry_thresholds"]["esri_segments_per_feature"] == 1000
    text = " ".join(result["warnings"])
    assert "23,576" in text and "100,000" in text and "1,000" in text


def large_polygon(count):
    return {
        "type": "Polygon",
        "coordinates": [[[0, 0], [1, 0], [0, 1]] + [[0, 1]] * (count - 4) + [[0, 0]]],
    }


def test_map_position_boundary_without_broadening_inputs():
    from spatcat_mcp.models import Geometry

    assert polygon_geometry(large_polygon(100000))["type"] == "Polygon"
    assert inspect_geometry(large_polygon(100001))[1] == "geometry_limit"
    with pytest.raises(ValidationError):
        Geometry(**large_polygon(10001))


def test_geojson_ring_limit_across_multipart():
    geometry = {"type": "MultiPolygon", "coordinates": [[RING]] * 500}
    assert polygon_geometry(geometry)["type"] == "MultiPolygon"
    geometry["coordinates"].append([RING])
    assert inspect_geometry(geometry)[1] == "geometry_limit"
    assert "geojson_rings" in inspect_geometry(geometry)[3]


def test_map_point_validation_and_budget():
    assert inspect_geometry({"type": "Point", "coordinates": [-71, 42]})[1:3] == (
        None,
        1,
    )
    for coordinates in [
        [181, 42],
        [-71, 91],
        [-71, 42, 0],
        [True, 42],
        [float("nan"), 42],
    ]:
        assert (
            inspect_geometry({"type": "Point", "coordinates": coordinates})[1]
            == "invalid_geometry"
        )
    assert (
        inspect_geometry({"type": "Point", "coordinates": [-71, 42], "crs": {}})[1]
        == "unsupported_crs"
    )


async def test_map_wide_position_budget(monkeypatch):
    async def retrieve(layer_id, *args):
        return mapping.normalize_result(
            {
                "results": [
                    {
                        "layerId": layer_id,
                        "features": [{"geometry": large_polygon(60000)}],
                    }
                ]
            },
            layer_id,
        )

    monkeypatch.setattr(mapping, "retrieve_layer", retrieve)
    data = await mapping.build_map(MapROI(**ROI), ["a", "b"], {}, "Map")
    assert data["layers"][0]["features_displayed"] == 1
    second = data["layers"][1]
    assert second["features_displayed"] == 0
    assert second["features_omitted"] == second["omissions"]["coordinate_budget"] == 1


async def test_development_fixture_real_stdio():
    import sys

    from fastmcp.client.transports import StdioTransport

    async with Client(
        StdioTransport(
            command=sys.executable,
            args=[str(Path("tests/map_app_fixture_server.py").absolute())],
        )
    ) as client:
        tools = await client.list_tools()
        assert len(tools) == 12
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": {"west": -77.06, "south": 38.88, "east": -77.02, "north": 38.92},
                "layer_ids": ["development-polygon-fixture"],
            },
        )
        assert result.structured_content["layers"][0]["features_displayed"] == 1
        assert (
            result.meta["spatcat/map"]["layers"][0]["features"][0]["geometry"]["type"]
            == "Polygon"
        )
        resource = await client.read_resource("ui://spatcat/map")
        assert resource[0].mime_type == "text/html;profile=mcp-app"
