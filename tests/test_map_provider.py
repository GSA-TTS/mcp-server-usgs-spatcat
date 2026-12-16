"""Credential isolation, fixed destinations and explicit provider CRS contracts."""

import copy
import json
import socket
import ssl

import httpcore
import httpx
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from pydantic import SecretStr

from spatcat_mcp import api, mapping
from spatcat_mcp import map_provider as provider
from spatcat_mcp.app import mcp
from spatcat_mcp.config import Settings
from spatcat_mcp.map_models import MapQueryGeometry, MapROI

ROI = MapROI(west=-79.932, south=32.775, east=-79.930, north=32.777)


@pytest.mark.parametrize(
    "query",
    [
        {"type": "Point", "coordinates": [-71.06, 42.36]},
        {"type": "Polygon", "coordinates": [[[0, 0], [2, 0], [2, 2], [0, 0]]]},
        {
            "type": "MultiPolygon",
            "coordinates": [
                [[[0, 0], [2, 0], [2, 2], [0, 0]]],
                [[[3, 0], [4, 0], [4, 1], [3, 0]]],
            ],
        },
    ],
)
async def test_exact_provider_geometry_and_validated_label(monkeypatch, query):
    calls = []

    def handler(request):
        calls.append(request)
        if not request.url.path.endswith("/query"):
            return httpx.Response(
                200,
                json=LAYER
                | {
                    "displayField": "DISTRICT",
                    "fields": [
                        {"name": "DISTRICT", "type": "esriFieldTypeString"},
                    ],
                },
            )
        if request.url.params.get("returnCountOnly"):
            return httpx.Response(200, json={"count": 1})
        assert request.url.params["outFields"] == "OBJECTID_12,DISTRICT"
        return httpx.Response(
            200,
            json=COLLECTION
            | {
                "features": [
                    {
                        "type": "Feature",
                        "geometry": GEOMETRY,
                        "properties": {
                            "OBJECTID_12": 9,
                            "DISTRICT": "Test district",
                            "phone": "WITHHELD",
                        },
                    }
                ]
            },
        )

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    data, _ = await provider.query_provider(
        CATALOG,
        provider.CATALOG_ID,
        ROI,
        None,
        query_geometry=MapQueryGeometry(**query),
    )
    feature = mapping.normalize_result(data, provider.CATALOG_ID)["features"][0]
    assert feature["id"] == "9"
    assert feature["properties"]["label"] == "Test district"
    assert "WITHHELD" not in json.dumps(data)
    count_params, page_params = calls[1].url.params, calls[2].url.params
    assert count_params["geometry"] == page_params["geometry"]
    value = json.loads(page_params["geometry"])
    if query["type"] == "Point":
        assert page_params["geometryType"] == "esriGeometryPoint"
        assert value == {"x": -71.06, "y": 42.36}
    else:
        assert page_params["geometryType"] == "esriGeometryPolygon"
        assert value["rings"][0] == list(
            reversed(
                query["coordinates"][0]
                if query["type"] == "Polygon"
                else query["coordinates"][0][0]
            )
        )


def test_provider_label_metadata_contract_and_office_privacy():
    polygon = provider.PROVIDERS[provider.CATALOG_ID]
    office = provider.PROVIDERS["754f569e-f9ec-424c-8423-a4b4a97cec2c"]
    fields = {
        "displayField": "NAME",
        "fields": [{"name": "NAME", "type": "esriFieldTypeString"}],
    }
    assert provider.polygon_label_field(fields, polygon) == "NAME"
    assert provider.polygon_label_field(fields, office) is None
    assert (
        provider.polygon_label_field(fields | {"displayField": "PHONE"}, polygon)
        is None
    )
    assert (
        provider.polygon_label_field(fields | {"displayField": "NAME,PHONE"}, polygon)
        is None
    )
    assert provider.polygon_label_field({}, polygon) is None


def test_provider_polygon_holes_keep_correct_orientation():
    outer = [[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]]
    hole = [[1, 1], [1, 2], [2, 2], [2, 1], [1, 1]]
    query = MapQueryGeometry(type="Polygon", coordinates=[outer, hole])
    spatial = provider.spatial_filter(ROI, query)
    rings = json.loads(spatial["geometry"])["rings"]
    assert rings == [list(reversed(outer)), list(reversed(hole))]
    assert query.coordinates == [outer, hole]  # conversion never mutates input
    assert spatial["spatialRel"] == "esriSpatialRelIntersects"


@pytest.fixture(autouse=True)
def isolate_provider_transport(monkeypatch):
    """No ambient operator trust setting may escape mocked provider I/O."""
    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", "default")


@pytest.mark.parametrize(
    "layer_id",
    ["594688a2-5ab4-4141-94b6-57d1656db22d", "8662d2f3-8c8e-4a92-9fac-c96d1c220641"],
)
async def test_new_points_strip_attributes_and_use_exact_source(monkeypatch, layer_id):
    entry = provider.PROVIDERS[layer_id]

    def handler(request):
        assert request.url.path.endswith("/0") or request.url.path.endswith("/0/query")
        if not request.url.path.endswith("/query"):
            return httpx.Response(
                200,
                json=LAYER
                | {
                    "id": 0,
                    "geometryType": "esriGeometryPoint",
                    "objectIdField": entry.object_id_field,
                    "displayField": "FirstName",
                    "fields": [{"name": "FirstName", "type": "esriFieldTypeString"}],
                },
            )
        if request.url.params.get("returnCountOnly"):
            return httpx.Response(200, json={"count": 1})
        assert request.url.params["outFields"] == entry.object_id_field
        return httpx.Response(
            200,
            json=COLLECTION
            | {
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [-106.6, 35.1]},
                        "properties": {
                            entry.object_id_field: 7,
                            "FirstName": "WITHHELD",
                            "Phone": "WITHHELD",
                            "Email": "WITHHELD",
                            "SiteName": "WITHHELD",
                            "PM25_AQI": 42,
                        },
                    }
                ]
            },
        )

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    metadata = CATALOG | {
        "id": layer_id,
        "serviceUrl": entry.catalog_source or entry.source,
    }
    data, provenance = await provider.query_provider(metadata, layer_id, ROI, None)
    assert data["results"][0]["features"] == [
        {"id": "7", "geometry": {"type": "Point", "coordinates": [-106.6, 35.1]}}
    ]
    assert provenance["label_field"] is None
    assert provenance["attribution"] != provider.ATTRIBUTION
    assert "WITHHELD" not in json.dumps(data)
    if entry.catalog_source:
        with pytest.raises(ToolError, match="provider_denied"):
            provider.validate_catalog(
                metadata | {"serviceUrl": entry.source}, layer_id, None
            )


@pytest.mark.parametrize("layer_id", list(provider.PROVIDERS))
async def test_registered_provider_identity_and_query(monkeypatch, layer_id):
    entry = provider.PROVIDERS[layer_id]
    calls = []

    def handler(request):
        calls.append(request)
        assert str(request.url).startswith(entry.source)
        assert "authorization" not in request.headers
        if request.url.path.endswith("/query"):
            if request.url.params.get("returnCountOnly"):
                return httpx.Response(200, json={"count": 1})
            assert request.url.params["outFields"] == entry.object_id_field
            assert request.url.params["orderByFields"] == entry.object_id_field + " ASC"
            collection = copy.deepcopy(COLLECTION)
            if entry.geometry_type == "esriGeometryPoint":
                collection["features"][0]["geometry"] = {
                    "type": "Point",
                    "coordinates": [-71, 42],
                }
            return httpx.Response(200, json=collection)
        return httpx.Response(
            200,
            json=LAYER
            | {
                "id": entry.sublayer,
                "objectIdField": entry.object_id_field,
                "geometryType": entry.geometry_type,
            },
        )

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    metadata = CATALOG | {
        "id": layer_id,
        "serviceUrl": entry.catalog_source or entry.source,
    }
    data, provenance = await provider.query_provider(metadata, layer_id, ROI, None)
    assert data["results"][0]["layerId"] == layer_id
    assert provenance["source_endpoint"] == entry.source
    assert provenance["attribution"] == entry.attribution
    assert len(calls) == 3
    with pytest.raises(ToolError):
        provider.validate_catalog(
            metadata | {"serviceUrl": provider.SOURCE + "/query"}, layer_id, None
        )


@pytest.mark.parametrize(
    "layer_ids",
    [
        list(provider.PROVIDERS)[:5],
        [provider.CATALOG_ID] + list(provider.PROVIDERS)[-2:],
    ],
)
async def test_cohort_tool_multilayer_compat(monkeypatch, layer_ids):
    async def retrieve(layer_id, roi, explicit, source="analysis"):
        assert source == "provider"
        geometry = (
            {"type": "Point", "coordinates": [-71, 42]}
            if provider.PROVIDERS[layer_id].geometry_type == "esriGeometryPoint"
            else GEOMETRY
        )
        return mapping.normalize_result(
            {"results": [{"layerId": layer_id, "features": [{"geometry": geometry}]}]},
            layer_id,
        ) | {"name": layer_id}

    monkeypatch.setattr(mapping, "retrieve_layer", retrieve)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI.model_dump(),
                "layer_ids": layer_ids,
                "geometry_source": "provider",
                "geometry_delivery": "structured_compat",
            },
        )
    layers = result.meta["spatcat/map"]["layers"]
    assert len(layers) == len(layer_ids)
    assert all(layer["status"] == "loaded" for layer in layers)
    assert result.structured_content["map_compat"]["map"] == result.meta["spatcat/map"]


async def test_registry_growth_preserves_five_layer_limit():
    async with Client(mcp) as client:
        with pytest.raises(ToolError):
            await client.call_tool(
                "usgs_spatcat_create_map",
                {
                    "roi": ROI.model_dump(),
                    "layer_ids": list(provider.PROVIDERS),
                    "geometry_source": "provider",
                },
            )


def test_default_trust_uses_existing_transport(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", "default")
    monkeypatch.setattr(api, "transport", lambda: sentinel)
    assert provider.provider_transport() is sentinel


def test_system_transport_verified_and_pinned(monkeypatch):
    captured = {}
    factory = httpx.AsyncHTTPTransport

    def transport(**kwargs):
        captured.update(kwargs)
        return factory(**kwargs)

    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", "system")
    monkeypatch.setattr(provider.httpx, "AsyncHTTPTransport", transport)
    result = provider.provider_transport()
    assert isinstance(result._pool._network_backend, api.PublicNetworkBackend)
    assert captured["retries"] == 0
    assert captured["verify"].check_hostname
    assert captured["verify"].verify_mode == ssl.CERT_REQUIRED
    assert captured["verify"].minimum_version == ssl.TLSVersion.TLSv1_2


def test_invalid_trust_configuration(monkeypatch):
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(_env_file=None, spatcat_provider_tls_trust="insecure")
    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", "insecure")
    with pytest.raises(ToolError, match="invalid_configuration"):
        provider.provider_transport()


def test_system_trust_unavailable_no_fallback(monkeypatch):
    import truststore

    def fail(*args):
        raise NotImplementedError("PRIVATE")

    def forbidden():
        raise AssertionError("No fallback")

    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", "system")
    monkeypatch.setattr(truststore, "SSLContext", fail)
    monkeypatch.setattr(api, "transport", forbidden)
    with pytest.raises(ToolError, match="provider_trust_unavailable") as error:
        provider.provider_transport()
    assert "PRIVATE" not in str(error.value)


async def test_system_setting_does_not_change_catalog_transport(monkeypatch):
    calls = []
    monkeypatch.setattr(api.settings, "spatcat_provider_tls_trust", "system")
    monkeypatch.setattr(api.settings, "spatcat_catalog_url", "https://catalog.example")

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"id": "good"})

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    await api.request("catalog", "GET", "layers/good")
    assert len(calls) == 1


GEOMETRY = {
    "type": "Polygon",
    "coordinates": [[[-80, 32], [-79, 32], [-79, 33], [-80, 33], [-80, 32]]],
}
CATALOG = {
    "id": provider.CATALOG_ID,
    "name": "USACE Civil Works District Boundary",
    "serviceType": "ESRI_FEATURE_SERVICE",
    "serviceUrl": provider.SOURCE,
    "status": "ACTIVE",
    "visibility": "public",
    "auth": {"required": False},
}
LAYER = {
    "id": 4,
    "geometryType": "esriGeometryPolygon",
    "objectIdField": "OBJECTID_12",
    "advancedQueryCapabilities": {"supportsPagination": True, "supportsOrderBy": True},
    "supportedQueryFormats": "JSON, geoJSON, PBF",
    "maxRecordCount": 1000,
    "capabilities": "Query",
}
COLLECTION = {
    "type": "FeatureCollection",
    "crs": provider.CRS,
    "features": [
        {"type": "Feature", "geometry": GEOMETRY, "properties": {"private": "WITHHELD"}}
    ],
}


def install(monkeypatch, *, collection=None, count=1, status=200):
    calls = []

    def handler(request):
        calls.append(request)
        if request.url.host == "catalog.example":
            return httpx.Response(200, json=CATALOG)
        assert str(request.url).startswith(provider.SOURCE)
        assert request.method == "GET"
        assert "authorization" not in request.headers
        assert "cookie" not in request.headers
        if status != 200:
            return httpx.Response(
                status, headers={"location": "https://unapproved.test"}
            )
        if request.url.path.endswith("/query"):
            if request.url.params.get("returnCountOnly"):
                return httpx.Response(200, json={"count": count})
            return httpx.Response(200, json=collection or COLLECTION)
        return httpx.Response(200, json=LAYER)

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(handler))
    monkeypatch.setattr(api.settings, "spatcat_catalog_url", "https://catalog.example")
    monkeypatch.setattr(
        api.settings, "spatcat_catalog_token", SecretStr("catalog-secret")
    )
    monkeypatch.setattr(
        api.settings, "spatcat_analysis_token", SecretStr("analysis-secret")
    )
    return calls


async def test_provider_metadata_only_app_contract(monkeypatch):
    calls = install(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI.model_dump(),
                "layer_ids": [provider.CATALOG_ID],
                "geometry_source": "provider",
            },
        )
    layer = result.meta["spatcat/map"]["layers"][0]
    assert layer["status"] == "loaded"
    assert layer["features"][0]["geometry"] == GEOMETRY
    assert layer["count_page_agreement"] is True
    assert layer["completeness"] == "unknown"
    assert layer["output_crs"] == "EPSG:4326"
    assert provider.ATTRIBUTION in " ".join(layer["warnings"])
    assert "coordinates" not in json.dumps(result.structured_content)
    assert "WITHHELD" not in json.dumps(result.meta)
    assert len(calls) == 4
    params = calls[-1].url.params
    assert params["outSR"] == params["inSR"] == "4326"
    assert params["geometry"] == "-79.932,32.775,-79.93,32.777"
    assert params["outFields"] == "OBJECTID_12"
    assert params["resultRecordCount"] == "200"
    assert "maxAllowableOffset" not in params


@pytest.mark.parametrize(
    "changes",
    [
        {"serviceUrl": "https://services7.arcgis.com/other/FeatureServer/4"},
        {"serviceUrl": provider.SOURCE + "?token=secret"},
        {"id": "other"},
        {"auth": {"required": True}},
        {"auth": {"required": 0}},
        {"serviceType": "ESRI_MAP_SERVER"},
        {"visibility": "private"},
    ],
)
async def test_catalog_denied_without_provider_request(monkeypatch, changes):
    calls = install(monkeypatch)
    with pytest.raises(ToolError, match="provider_denied"):
        await provider.query_provider(CATALOG | changes, provider.CATALOG_ID, ROI, None)
    assert not calls


@pytest.mark.parametrize("status", [301, 302, 403, 429, 500])
async def test_http_failure_no_redirect_or_fallback(monkeypatch, status):
    calls = install(monkeypatch, status=status)
    result = await mapping.retrieve_layer(provider.CATALOG_ID, ROI, None, "provider")
    assert result["status"] == "failed"
    assert result["features_returned"] is None
    assert len(calls) == 2
    assert all(r.method == "GET" for r in calls)


@pytest.mark.parametrize(
    "crs", [None, {}, {"type": "name", "properties": {"name": "EPSG:3857"}}]
)
async def test_missing_or_wrong_crs_rejected(monkeypatch, crs):
    install(monkeypatch, collection=COLLECTION | {"crs": crs})
    result = await mapping.retrieve_layer(provider.CATALOG_ID, ROI, None, "provider")
    assert result["status"] == "failed"
    assert "unsupported_crs" in result["warnings"][0]


@pytest.mark.parametrize(
    "flag", ["exceededTransferLimit", "truncated", "partial", "warnings"]
)
async def test_truncation_rejected(monkeypatch, flag):
    install(monkeypatch, collection=COLLECTION | {flag: True})
    result = await mapping.retrieve_layer(provider.CATALOG_ID, ROI, None, "provider")
    assert result["status"] == "failed"
    assert "provider_incomplete" in result["warnings"][0]


@pytest.mark.parametrize("count", [2, 201, True, -1, "1"])
async def test_counts_fail_closed(monkeypatch, count):
    calls = install(monkeypatch, count=count)
    result = await mapping.retrieve_layer(provider.CATALOG_ID, ROI, None, "provider")
    assert result["status"] == "failed"
    assert len(calls) == (4 if count == 2 else 3)


@pytest.mark.parametrize(
    "geometry",
    [
        None,
        {"type": "LineString", "coordinates": [[0, 0], [1, 1]]},
        {"type": "Polygon", "coordinates": [[[0, 0]]]},
        GEOMETRY | {"crs": provider.CRS},
        {"type": "Polygon", "coordinates": [[[0, 0]] * 10001]},
    ],
)
async def test_geometry_omissions_keep_limits(monkeypatch, geometry):
    collection = copy.deepcopy(COLLECTION)
    collection["features"][0]["geometry"] = geometry
    install(monkeypatch, collection=collection)
    result = await mapping.retrieve_layer(provider.CATALOG_ID, ROI, None, "provider")
    assert result["status"] == "not_renderable"
    assert result["features_omitted"] == 1


async def test_empty_verified_page(monkeypatch):
    install(monkeypatch, count=0, collection=COLLECTION | {"features": []})
    result = await mapping.retrieve_layer(provider.CATALOG_ID, ROI, None, "provider")
    assert result["status"] == "empty"
    assert result["features_returned"] == 0


async def test_size_bound(monkeypatch):
    install(monkeypatch)
    monkeypatch.setattr(provider, "MAX_PROVIDER_BYTES", 10)
    result = await mapping.retrieve_layer(provider.CATALOG_ID, ROI, None, "provider")
    assert result["status"] == "failed"
    assert result["issues"][0]["code"] == "UPSTREAM_RESPONSE_TOO_LARGE"
    assert result["issues"][0]["limit_bytes"] == 10


@pytest.mark.parametrize("body", [b"{", b"[]", b'{"error":{"message":"WITHHELD"}}'])
async def test_invalid_service_json(monkeypatch, body):
    monkeypatch.setattr(
        api,
        "transport",
        lambda: httpx.MockTransport(
            lambda r: httpx.Response(
                200, content=body, headers={"content-type": "application/json"}
            )
        ),
    )
    with pytest.raises(ToolError) as error:
        await provider.provider_request("", {"f": "json"})
    assert "WITHHELD" not in str(error.value)


async def test_non_json_media_rejected(monkeypatch):
    monkeypatch.setattr(
        api,
        "transport",
        lambda: httpx.MockTransport(lambda r: httpx.Response(200, text="WITHHELD")),
    )
    with pytest.raises(ToolError, match="did not return JSON"):
        await provider.provider_request("", {})


async def test_timeout_sanitized(monkeypatch):
    def fail(request):
        raise httpx.ReadTimeout("WITHHELD")

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(fail))
    with pytest.raises(ToolError, match="upstream_timeout"):
        await provider.provider_request("", {})


@pytest.mark.parametrize(
    "inner,code",
    [
        (
            ssl.SSLCertVerificationError("PRIVATE cert path"),
            "TLS_CERTIFICATE_VERIFICATION_FAILED",
        ),
        (ssl.SSLError("PRIVATE"), "TLS_FAILED"),
        (socket.gaierror("PRIVATE DNS"), "DNS_FAILED"),
        (ConnectionRefusedError("PRIVATE address"), "CONNECTION_REFUSED"),
        (
            httpcore.ConnectError("Destination denied by network policy."),
            "DESTINATION_DENIED",
        ),
        (httpcore.ConnectError("PRIVATE TLS maybe"), "CONNECT_FAILED_CAUSE_UNKNOWN"),
        (httpcore.ReadError("PRIVATE"), "RESPONSE_READ_FAILED"),
        (httpx.ConnectTimeout("PRIVATE"), "CONNECT_TIMEOUT"),
        (httpx.ReadTimeout("PRIVATE"), "READ_TIMEOUT"),
        (OSError("PRIVATE"), "NETWORK_FAILED_CAUSE_UNKNOWN"),
    ],
)
def test_sanitized_exception_chain(inner, code):
    outer = httpx.RequestError("PRIVATE outer")
    outer.__cause__ = inner
    assert provider.connection_cause(outer) == code
    text = str(provider.connection_failure(outer, "geometry", "request_start"))
    assert f"cause={code}" in text
    assert "PRIVATE" not in text


def test_exception_chain_cycle_bounded():
    error = OSError("PRIVATE")
    error.__cause__ = error
    assert provider.connection_cause(error) == "NETWORK_FAILED_CAUSE_UNKNOWN"


@pytest.mark.parametrize(
    "code,expected",
    [
        (20, 20),
        (21, 21),
        (10, 10),
        (62, 62),
        (0, 0),
        (65535, 65535),
        (True, None),
        (-1, None),
        (65536, None),
        ("20", None),
        (None, None),
    ],
)
def test_certificate_verify_code_only_integer(code, expected):
    inner = ssl.SSLCertVerificationError("PRIVATE certificate path")
    inner.verify_code = code
    outer = httpx.ConnectError("PRIVATE")
    outer.__cause__ = inner
    assert provider.certificate_verify_code(outer) == expected
    text = str(provider.connection_failure(outer, "layer_metadata", "request_start"))
    assert "PRIVATE" not in text
    if expected is None:
        assert "verify_code=" not in text
    else:
        assert f"verify_code={expected}." in text


def test_verify_code_non_certificate_and_cycle_ignored():
    error = OSError("PRIVATE")
    error.verify_code = 20
    error.__cause__ = error
    assert provider.certificate_verify_code(error) is None


async def test_verify_code_reaches_tool_warning(monkeypatch):
    install(monkeypatch)

    async def fail(*args):
        inner = ssl.SSLCertVerificationError("PRIVATE")
        inner.verify_code = 20
        outer = httpx.ConnectError("PRIVATE")
        outer.__cause__ = inner
        raise provider.connection_failure(outer, "layer_metadata", "request_start")

    monkeypatch.setattr(provider, "provider_request", fail)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI.model_dump(),
                "layer_ids": [provider.CATALOG_ID],
                "geometry_source": "provider",
            },
        )
    assert "verify_code=20" in result.structured_content["layers"][0]["warnings"][0]
    assert "PRIVATE" not in json.dumps(result.structured_content)


@pytest.mark.parametrize(
    "path,params,stage",
    [
        ("", {}, "layer_metadata"),
        ("/query", {"returnCountOnly": "true"}, "feature_count"),
        ("/query", {"f": "geojson"}, "geometry"),
    ],
)
async def test_request_stage_and_no_retry(monkeypatch, path, params, stage):
    calls = []

    def fail(request):
        calls.append(request)
        inner = ssl.SSLCertVerificationError("PRIVATE")
        raise httpx.ConnectError("PRIVATE") from inner

    monkeypatch.setattr(api, "transport", lambda: httpx.MockTransport(fail))
    with pytest.raises(ToolError) as error:
        await provider.provider_request(path, params)
    text = str(error.value)
    assert f"stage={stage}; phase=request_start" in text
    assert "cause=TLS_CERTIFICATE_VERIFICATION_FAILED" in text
    assert "PRIVATE" not in text and len(calls) == 1


async def test_read_failure_phase(monkeypatch):
    class BrokenStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b'{"type":'
            raise httpx.ReadError("PRIVATE body")

    monkeypatch.setattr(
        api,
        "transport",
        lambda: httpx.MockTransport(
            lambda r: httpx.Response(
                200, headers={"content-type": "application/json"}, stream=BrokenStream()
            )
        ),
    )
    with pytest.raises(ToolError) as error:
        await provider.provider_request("/query", {"f": "geojson"})
    text = str(error.value)
    assert "stage=geometry; phase=response_body; cause=RESPONSE_READ_FAILED" in text
    assert "PRIVATE" not in text


async def test_diagnostics_reach_geometry_free_tool_summary(monkeypatch):
    install(monkeypatch)

    async def fail(*args):
        raise provider.connection_failure(
            httpx.ConnectError("PRIVATE"), "layer_metadata", "request_start"
        )

    monkeypatch.setattr(provider, "provider_request", fail)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI.model_dump(),
                "layer_ids": [provider.CATALOG_ID],
                "geometry_source": "provider",
            },
        )
    summary = result.structured_content["layers"][0]
    assert summary["status"] == "failed"
    assert summary["features_returned"] is None
    assert "stage=layer_metadata" in summary["warnings"][0]
    assert "PRIVATE" not in json.dumps(result.structured_content)
    assert "coordinates" not in json.dumps(result.structured_content)


async def test_non_public_dns_never_connects(monkeypatch):
    async def answers(*args, **kwargs):
        return [(2, 1, 6, "", ("100.64.1.1", 443))]

    monkeypatch.setattr(api.anyio, "getaddrinfo", answers)
    with pytest.raises(httpcore.ConnectError, match="network policy"):
        await api.PublicNetworkBackend().connect_tcp("services7.arcgis.com", 443, 1)


@pytest.mark.parametrize(
    "change",
    [
        {"geometryType": "esriGeometryPoint"},
        {"id": True},
        {"supportedQueryFormats": "JSON"},
        {"maxRecordCount": 100},
        {"advancedQueryCapabilities": {}},
        {"objectIdField": "other"},
    ],
)
def test_layer_contract_changes(change):
    with pytest.raises(ToolError, match="metadata_changed"):
        provider.validate_layer(LAYER | change)


async def test_invalid_tool_provider_selection_before_network(monkeypatch):
    calls = install(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "usgs_spatcat_create_map",
            {
                "roi": ROI.model_dump(),
                "layer_ids": ["other"],
                "geometry_source": "provider",
            },
            raise_on_error=False,
        )
    assert result.is_error and not calls
