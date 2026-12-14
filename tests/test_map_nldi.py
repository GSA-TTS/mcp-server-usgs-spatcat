"""NLDI input, fixed-origin HTTP, mixed-map and geometry regressions."""

import json

import anyio
import httpx
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from pydantic import ValidationError

from spatcat_mcp import api, map_nldi, map_provider, mapping
from spatcat_mcp.app import mcp
from spatcat_mcp.map_diagnostics import inspect_geometry
from spatcat_mcp.map_models import MapROI, NLDISelection

ROI = {"west": -90, "south": 42, "east": -89, "north": 44}
LINE = {"type": "LineString", "coordinates": [[-89.4, 43], [-89.3, 43.1]]}
POINT = {"type": "Point", "coordinates": [-89.3, 43.1]}
POLYGON = {
    "type": "Polygon",
    "coordinates": [[[-90, 42], [-89, 42], [-89, 44], [-90, 42]]],
}
SELECTION = {"site_id": "USGS-05428500", "distance_km": 50}


def collection(geometry, count=1):
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {"private": "WITHHELD"},
            }
            for _ in range(count)
        ],
    }


@pytest.mark.parametrize(
    "change",
    [
        {"site_id": "../escape"},
        {"site_id": "https://example.com"},
        {"distance_km": 0},
        {"distance_km": 101},
        {"distance_km": True},
        {"distance_km": float("nan")},
        {"distance_km": "50"},
        {"overlays": []},
        {"overlays": ["basin", "basin"]},
        {"overlays": ["downstream"]},
        {"url": "https://example.com"},
    ],
)
def test_selection_validation(change):
    with pytest.raises(ValidationError):
        NLDISelection(**(SELECTION | change))


@pytest.mark.parametrize(
    "geometry",
    [LINE, {"type": "MultiLineString", "coordinates": [LINE["coordinates"]]}],
)
def test_map_lines(geometry):
    normalized, reason, count, limits = inspect_geometry(geometry, allow_lines=True)
    assert normalized == geometry and reason is None and count == 2 and not limits


@pytest.mark.parametrize(
    "coordinates",
    [
        [],
        [[0, 0]],
        [[0, 0], [0, 0]],
        [[True, 0], [1, 1]],
        [[181, 0], [1, 1]],
        [[0, 91], [1, 1]],
        [[0, 0, 0], [1, 1]],
        [[float("inf"), 0], [1, 1]],
    ],
)
def test_invalid_lines(coordinates):
    assert (
        inspect_geometry(LINE | {"coordinates": coordinates}, allow_lines=True)[1]
        == "invalid_geometry"
    )


def install_nldi(monkeypatch, handler=None):
    calls = []

    def default(request):
        calls.append(request)
        path = request.url.path
        geometry = (
            POLYGON
            if path.endswith("basin")
            else LINE
            if path.endswith("flowlines")
            else POINT
        )
        return httpx.Response(200, json=collection(geometry))

    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", "default")
    monkeypatch.setattr(
        api, "transport", lambda: httpx.MockTransport(handler or default)
    )
    return calls


async def test_existing_tool_nldi_only(monkeypatch):
    calls = install_nldi(monkeypatch)
    async with Client(mcp) as client:
        tools = await client.list_tools()
        assert not any(t.name == "usgs_nldi_create_map" for t in tools)
        result = await client.call_tool(
            "usgs_spatcat_create_map", {"roi": ROI, "nldi": SELECTION}
        )
    data = result.meta["spatcat/map"]
    assert [layer["status"] for layer in data["layers"]] == ["loaded"] * 3
    assert [layer["features_displayed"] for layer in data["layers"]] == [1, 1, 1]
    assert "WITHHELD" not in json.dumps(data)
    assert "coordinates" not in json.dumps(result.structured_content)
    assert len(calls) == 4
    assert all(r.url.host == "api.water.usgs.gov" and r.method == "GET" for r in calls)
    assert all("authorization" not in r.headers for r in calls)
    assert all(
        r.url.params["distance"] == "50.0"
        for r in calls
        if "/navigation/" in r.url.path
    )
    basin = next(r for r in calls if r.url.path.endswith("basin"))
    assert basin.url.params["simplified"] == "true"
    assert "distance" not in basin.url.params


async def test_mixed_map_and_compat(monkeypatch):
    install_nldi(monkeypatch)

    async def catalog(*args, **kwargs):
        return mapping.normalize_result(
            {
                "results": [
                    {"layerId": "catalog", "features": collection(POLYGON)["features"]}
                ]
            },
            "catalog",
        )

    monkeypatch.setattr(mapping, "retrieve_layer", catalog)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI,
                "layer_ids": ["catalog"],
                "nldi": SELECTION,
                "geometry_delivery": "structured_compat",
            },
        )
    data = result.meta["spatcat/map"]
    assert len(data["layers"]) == 4
    assert data == result.structured_content["map_compat"]["map"]


@pytest.mark.parametrize(
    "arguments", [{"layer_ids": []}, {"layer_ids": ["a", "b", "c"], "nldi": SELECTION}]
)
async def test_total_layers_rejected(monkeypatch, arguments):
    def forbidden():
        raise AssertionError("Invalid inputs must not request data")

    monkeypatch.setattr(api, "transport", forbidden)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map", {"roi": ROI} | arguments, raise_on_error=False
        )
    assert result.is_error


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(404),
        httpx.Response(429),
        httpx.Response(302, headers={"location": "https://example.com"}),
        httpx.Response(200, text="not JSON"),
        httpx.Response(200, json={}),
        httpx.Response(200, json=collection(POINT) | {"crs": "EPSG:3857"}),
        httpx.Response(200, content=b"{", headers={"content-type": "application/json"}),
    ],
)
async def test_http_failures(monkeypatch, response):
    install_nldi(monkeypatch, lambda request: response)
    layer = await map_nldi.retrieve_nldi(NLDISelection(**SELECTION), "basin")
    assert layer["status"] == "failed" and layer["features_returned"] is None
    assert layer["upstream_query_status"] == "failed"


async def test_timeout_and_oversized(monkeypatch):
    def timeout(request):
        raise httpx.ReadTimeout("PRIVATE")

    install_nldi(monkeypatch, timeout)
    layer = await map_nldi.retrieve_nldi(NLDISelection(**SELECTION), "basin")
    assert "nldi_timeout" in layer["warnings"][0]
    assert "PRIVATE" not in json.dumps(layer)
    install_nldi(monkeypatch)
    monkeypatch.setattr(map_nldi, "MAX_PROVIDER_BYTES", 10)
    layer = await map_nldi.retrieve_nldi(NLDISelection(**SELECTION), "basin")
    assert layer["issues"][0]["code"] == "UPSTREAM_RESPONSE_TOO_LARGE"
    assert layer["features_returned"] is None


async def test_empty_invalid_and_feature_budget(monkeypatch):
    selection = NLDISelection(**SELECTION)
    for geometry, count, expected in [
        (LINE, 0, "empty"),
        (None, 1, "not_renderable"),
        (LINE, 201, "partial"),
    ]:
        install_nldi(
            monkeypatch,
            lambda request: httpx.Response(200, json=collection(geometry, count)),
        )
        layer = await map_nldi.retrieve_nldi(selection, "upstream_flowlines")
        assert layer["status"] == expected
        assert layer["features_returned"] == count
        assert layer["features_displayed"] + layer["features_omitted"] == count


async def test_map_budget_and_one_failed_overlay(monkeypatch):
    def handler(request):
        if request.url.path.endswith("basin"):
            return httpx.Response(404)
        return httpx.Response(200, json=collection(LINE))

    install_nldi(monkeypatch, handler)
    selection = NLDISelection(
        **(SELECTION | {"overlays": ["basin", "upstream_flowlines"]})
    )
    data = await mapping.build_map(MapROI(**ROI), [], {}, "Map", nldi=selection)
    assert [layer["status"] for layer in data["layers"]] == ["failed", "loaded"]
    monkeypatch.setattr(mapping, "MAX_MAP_BYTES", 1)
    data = await mapping.build_map(MapROI(**ROI), [], {}, "Map", nldi=selection)
    assert data["layers"][1]["features"] == []
    assert data["layers"][1]["features_omitted"] == 1


async def test_operation_allowlist():
    with pytest.raises(ToolError, match="nldi_denied"):
        await map_nldi.nldi_request(NLDISelection(**SELECTION), "../escape")


@pytest.mark.parametrize("mode", ["default", "system"])
async def test_shared_provider_trust_option(monkeypatch, mode):
    """NLDI dispatches through the existing verified trust option."""
    import ssl

    import truststore

    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", mode)
    calls = []

    def transport(*args, **kwargs):
        calls.append(kwargs)
        if mode == "system":
            context = kwargs["verify"]
            assert context.check_hostname
            assert context.verify_mode == ssl.CERT_REQUIRED
            assert context.minimum_version >= ssl.TLSVersion.TLSv1_2
            assert kwargs["retries"] == 0
        result = httpx.MockTransport(
            lambda request: httpx.Response(200, json=collection(POINT))
        )
        result._pool = type("Pool", (), {})()
        return result

    monkeypatch.setattr(api, "transport", transport)
    monkeypatch.setattr(map_provider.httpx, "AsyncHTTPTransport", transport)
    monkeypatch.setattr(truststore, "SSLContext", ssl.SSLContext)
    data = await map_nldi.nldi_request(NLDISelection(**SELECTION), "start")
    assert len(data["features"]) == 1 and len(calls) == 1
    assert ("verify" in calls[0]) == (mode == "system")


async def test_system_trust_unavailable_no_fallback(monkeypatch):
    import truststore

    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", "system")

    def unavailable(*args):
        raise NotImplementedError("PRIVATE")

    def forbidden():
        raise AssertionError("No default-trust fallback allowed")

    monkeypatch.setattr(truststore, "SSLContext", unavailable)
    monkeypatch.setattr(api, "transport", forbidden)
    layer = await map_nldi.retrieve_nldi(NLDISelection(**SELECTION), "basin")
    assert layer["status"] == "failed"
    assert "provider_trust_unavailable" in layer["warnings"][0]
    assert "PRIVATE" not in json.dumps(layer)


async def test_nldi_concurrency_and_deadline(monkeypatch):
    active, maximum = 0, 0

    async def slow(*args):
        nonlocal active, maximum
        active += 1
        maximum = max(maximum, active)
        try:
            await anyio.sleep(1)
        finally:
            active -= 1

    monkeypatch.setattr(mapping, "retrieve_nldi", slow)
    monkeypatch.setattr(mapping, "MAP_DEADLINE", 0.01)
    data = await mapping.build_map(
        MapROI(**ROI), [], {}, "Map", nldi=NLDISelection(**SELECTION)
    )
    assert maximum == 2 and active == 0
    assert len(data["layers"]) == 3
    assert all(layer["status"] == "failed" for layer in data["layers"])


async def test_streamgage_dedup_different_properties(monkeypatch):
    def handler(request):
        data = collection(POINT)
        data["features"][0]["properties"] = {"endpoint": request.url.path}
        return httpx.Response(200, json=data)

    install_nldi(monkeypatch, handler)
    layer = await map_nldi.retrieve_nldi(NLDISelection(**SELECTION), "streamgages")
    assert layer["features_displayed"] == 1
    assert "endpoint" not in json.dumps(layer)
