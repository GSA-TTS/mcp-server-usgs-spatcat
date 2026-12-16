"""Explicitly registered, credential-free ArcGIS polygon and point sources."""

import json
import re
import socket
import ssl
from datetime import datetime, timezone
from types import MappingProxyType
from typing import NamedTuple

import anyio
import httpcore
import httpx
from fastmcp.exceptions import ToolError

from spatcat_mcp import api
from spatcat_mcp.map_limits import MAX_PROVIDER_BYTES

CATALOG_ID = "e4e0f051-bc9a-4755-806a-0c07946668e9"
SOURCE = (
    "https://services7.arcgis.com/n1YM8pTrFmm7L4hs/ArcGIS/rest/services/"
    "USACE_International_Boundary_WebmapNew/FeatureServer/4"
)
ATTRIBUTION = "USACE Pittsburgh District"
PAGE_SIZE = 200
CRS = {"type": "name", "properties": {"name": "EPSG:4326"}}


class ProviderEntry(NamedTuple):
    """Immutable, reviewed source identity; never populated by catalog data."""

    source: str
    sublayer: int
    object_id_field: str
    geometry_type: str = "esriGeometryPolygon"
    catalog_source: str | None = None
    attribution: str = ATTRIBUTION


PROVIDERS = MappingProxyType(
    {
        CATALOG_ID: ProviderEntry(SOURCE, 4, "OBJECTID_12"),
        "7782e817-9b82-4241-a608-305ac78a88e7": ProviderEntry(
            SOURCE.rsplit("/", 1)[0] + "/5", 5, "OBJECTID_1"
        ),
        "d887b65d-7dff-4a8c-a40d-48257892e495": ProviderEntry(
            SOURCE.rsplit("/", 1)[0] + "/6", 6, "OBJECTID"
        ),
        "754f569e-f9ec-424c-8423-a4b4a97cec2c": ProviderEntry(
            SOURCE.rsplit("/", 1)[0] + "/0", 0, "OBJECTID", "esriGeometryPoint"
        ),
        "a19ca264-023f-42d9-a73d-eda2997156c1": ProviderEntry(
            SOURCE.rsplit("/", 1)[0] + "/1", 1, "OBJECTID", "esriGeometryPoint"
        ),
        "594688a2-5ab4-4141-94b6-57d1656db22d": ProviderEntry(
            source="https://services.arcgis.com/cJ9YHowT8TU7DUyn/arcgis/rest/"
            "services/Air%20Now%20Current%20Monitor%20Data%20Public/FeatureServer/0",
            sublayer=0,
            object_id_field="ObjectId",
            geometry_type="esriGeometryPoint",
            catalog_source="https://services.arcgis.com/cJ9YHowT8TU7DUyn/arcgis/rest/"
            "services/Air%20Now%20Current%20Monitor%20Data%20Public/FeatureServer",
            attribution="U.S. Environmental Protection Agency — AirNow",
        ),
        "8662d2f3-8c8e-4a92-9fac-c96d1c220641": ProviderEntry(
            source="https://services1.arcgis.com/UxqqIfhng71wUT9x/arcgis/rest/"
            "services/BIA_Agency_and_Regional_Offices/FeatureServer/0",
            sublayer=0,
            object_id_field="OBJECTID",
            geometry_type="esriGeometryPoint",
            attribution="Bureau of Indian Affairs — Branch of Geospatial Support",
        ),
    }
)


def provider_entry(layer_id):
    if layer_id not in PROVIDERS:
        raise ToolError("provider_denied: Catalog entry is not registered.")
    return PROVIDERS[layer_id]


def provider_transport():
    """Shared map-provider/NLDI OS trust; never globally inject or fall back."""
    mode = api.settings.spatcat_provider_tls_trust
    if mode == "default":
        return api.transport()
    if mode != "system":
        raise ToolError("invalid_configuration: Unsupported provider TLS trust mode.")
    try:
        import truststore

        context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        if not context.check_hostname or context.verify_mode != ssl.CERT_REQUIRED:
            raise ValueError("Verified TLS required")
        result = httpx.AsyncHTTPTransport(verify=context, retries=0)
        result._pool._network_backend = api.PublicNetworkBackend()
        return result
    except (ImportError, NotImplementedError, ValueError, OSError):
        raise ToolError(
            "provider_trust_unavailable: Verified OS-backed TLS context unavailable. "
            "No fallback or verification bypass was attempted."
        ) from None


def connection_cause(error):
    """Classify bounded exception chains; never return exception text."""
    causes = []
    seen = set()
    for _ in range(8):
        if error is None or id(error) in seen:
            break
        seen.add(id(error))
        causes.append(error)
        error = error.__cause__ or error.__context__
    if any(isinstance(e, ssl.SSLCertVerificationError) for e in causes):
        return "TLS_CERTIFICATE_VERIFICATION_FAILED"
    if any(isinstance(e, ssl.SSLError) for e in causes):
        return "TLS_FAILED"
    if any(isinstance(e, socket.gaierror) for e in causes):
        return "DNS_FAILED"
    # This exact message originates in our backend, not upstream response data.
    if any(
        isinstance(e, httpcore.ConnectError)
        and e.args == ("Destination denied by network policy.",)
        for e in causes
    ):
        return "DESTINATION_DENIED"
    if any(isinstance(e, ConnectionRefusedError) for e in causes):
        return "CONNECTION_REFUSED"
    if any(
        isinstance(e, (httpx.ConnectTimeout, httpcore.ConnectTimeout)) for e in causes
    ):
        return "CONNECT_TIMEOUT"
    if any(isinstance(e, (httpx.ReadTimeout, httpcore.ReadTimeout)) for e in causes):
        return "READ_TIMEOUT"
    if any(isinstance(e, (httpx.ReadError, httpcore.ReadError)) for e in causes):
        return "RESPONSE_READ_FAILED"
    if any(isinstance(e, (httpx.ConnectError, httpcore.ConnectError)) for e in causes):
        return "CONNECT_FAILED_CAUSE_UNKNOWN"
    return "NETWORK_FAILED_CAUSE_UNKNOWN"


def connection_failure(error, stage, phase):
    cause = connection_cause(error)
    prefix = (
        "upstream_timeout"
        if isinstance(error, (TimeoutError, httpx.TimeoutException))
        else "upstream_unavailable"
    )
    if isinstance(error, TimeoutError) and cause == "NETWORK_FAILED_CAUSE_UNKNOWN":
        cause = "REQUEST_DEADLINE_EXCEEDED"
    verification = certificate_verify_code(error)
    detail = f"; verify_code={verification}" if verification is not None else ""
    return ToolError(
        f"{prefix}: Provider connection unavailable. "
        f"stage={stage}; phase={phase}; cause={cause}{detail}. "
        "TLS verification and destination policy remain enabled."
    )


def certificate_verify_code(error):
    """Expose only a bounded integer from a certificate verification exception."""
    seen = set()
    for _ in range(8):
        if error is None or id(error) in seen:
            break
        seen.add(id(error))
        if isinstance(error, ssl.SSLCertVerificationError):
            code = getattr(error, "verify_code", None)
            if type(code) is int and 0 <= code <= 65535:
                return code
        error = error.__cause__ or error.__context__
    return None


async def provider_request(path, params, layer_id=CATALOG_ID):
    """Fixed destination, public-IP-pinned transport, no tokens or redirects."""
    if path not in {"", "/query"}:
        raise ToolError("provider_denied: Unsupported provider operation.")
    entry = provider_entry(layer_id)
    stage = (
        "layer_metadata"
        if path == ""
        else (
            "feature_count" if params.get("returnCountOnly") == "true" else "geometry"
        )
    )
    phase = "request_start"
    try:
        with anyio.fail_after(30):
            async with httpx.AsyncClient(
                transport=provider_transport(),
                follow_redirects=False,
                trust_env=False,
                timeout=30,
                headers={"Accept": "application/json"},
            ) as client:
                async with client.stream(
                    "GET", entry.source + path, params=params
                ) as res:
                    if res.status_code != 200:
                        raise api.status_error(res.status_code)
                    media = res.headers.get("content-type", "").split(";")[0]
                    if media != "application/json" and not media.endswith("+json"):
                        raise ToolError(
                            "invalid_response: Provider did not return JSON."
                        )
                    content = bytearray()
                    phase = "response_body"
                    async for chunk in res.aiter_bytes():
                        if len(content) + len(chunk) > MAX_PROVIDER_BYTES:
                            raise api.ResponseTooLarge(
                                len(content) + len(chunk), MAX_PROVIDER_BYTES
                            )
                        content.extend(chunk)
                    data = json.loads(content)
                    if not isinstance(data, dict):
                        raise ToolError("invalid_response: Expected provider object.")
                    if "error" in data:
                        raise ToolError("provider_error: Provider reported an error.")
                    return data, len(content)
    except ToolError:
        raise
    except (TimeoutError, httpx.TimeoutException) as error:
        raise connection_failure(error, stage, phase) from None
    except (ValueError, UnicodeError, httpx.DecodingError):
        raise ToolError("invalid_response: Malformed provider JSON.") from None
    except (httpx.RequestError, httpcore.NetworkError, OSError) as error:
        raise connection_failure(error, stage, phase) from None


def validate_catalog(metadata, layer_id, explicit):
    """Never fetch URLs supplied by catalog data or callers."""
    entry = provider_entry(layer_id)
    auth = metadata.get("auth")
    if (
        metadata.get("id") != layer_id
        or metadata.get("serviceType") != "ESRI_FEATURE_SERVICE"
        or metadata.get("serviceUrl") != (entry.catalog_source or entry.source)
        or metadata.get("status") != "ACTIVE"
        or metadata.get("visibility") != "public"
        or not isinstance(auth, dict)
        or auth.get("required") is not False
        or explicit is not None
    ):
        raise ToolError("provider_denied: Catalog/source selection is not approved.")


def validate_layer(data, layer_id=CATALOG_ID):
    entry = provider_entry(layer_id)
    advanced = data.get("advancedQueryCapabilities")
    formats = data.get("supportedQueryFormats")
    capabilities = data.get("capabilities")
    if (
        type(data.get("id")) is not int
        or data["id"] != entry.sublayer
        or data.get("geometryType") != entry.geometry_type
        or data.get("objectIdField") != entry.object_id_field
        or not isinstance(advanced, dict)
        or advanced.get("supportsPagination") is not True
        or advanced.get("supportsOrderBy") is not True
        or not isinstance(formats, str)
        or "geojson" not in {v.strip().lower() for v in formats.split(",")}
        or not isinstance(capabilities, str)
        or "Query" not in capabilities.split(",")
        or type(data.get("maxRecordCount")) is not int
        or data["maxRecordCount"] < PAGE_SIZE
    ):
        raise ToolError(
            "provider_metadata_changed: Required query contract unavailable."
        )


def validate_collection(data, count, *, entry=None, label_field=None):
    """Establish CRS and retain only validated source ID and polygon label."""
    if data.get("type") != "FeatureCollection" or data.get("crs") != CRS:
        raise ToolError("unsupported_crs: Provider must explicitly declare EPSG:4326.")
    if any(
        data.get(k)
        for k in ("exceededTransferLimit", "truncated", "partial", "warnings")
    ):
        raise ToolError(
            "provider_incomplete: Provider reported truncation or warnings."
        )
    features = data.get("features")
    if not isinstance(features, list) or len(features) != count:
        raise ToolError("provider_incomplete: Count and geometry page disagree.")
    if any(not isinstance(f, dict) or f.get("type") != "Feature" for f in features):
        raise ToolError("invalid_response: Invalid provider feature.")
    from spatcat_mcp.mapping import identity_value

    output = []
    for feature in features:
        item = {"geometry": feature.get("geometry")}
        properties = feature.get("properties")
        properties = properties if isinstance(properties, dict) else {}
        identifier = identity_value(
            properties.get(entry.object_id_field) if entry else None, identifier=True
        )
        if identifier is not None:
            item["id"] = identifier
        label = identity_value(properties.get(label_field))
        if label is not None:
            item["properties"] = {"label": label}
        output.append(item)
    return output


def polygon_label_field(metadata, entry):
    """Use only a declared string display field; offices remain identity-only."""
    name = metadata.get("displayField")
    fields = metadata.get("fields")
    if (
        entry.geometry_type != "esriGeometryPolygon"
        or not isinstance(name, str)
        or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", name)
        or not isinstance(fields, list)
    ):
        return None
    if any(
        isinstance(f, dict)
        and f.get("name") == name
        and f.get("type") == "esriFieldTypeString"
        for f in fields
    ):
        return name
    return None


def spatial_filter(roi, query_geometry):
    """Translate validated WGS84 selection, preserving polygon holes and islands."""
    spatial = {
        "where": "1=1",
        "geometry": f"{roi.west},{roi.south},{roi.east},{roi.north}",
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
    }
    if query_geometry is not None:
        geometry = query_geometry.model_dump()
        coordinates = geometry["coordinates"]
        if geometry["type"] == "Point":
            value = {"x": coordinates[0], "y": coordinates[1]}
            kind = "esriGeometryPoint"
        else:
            # ArcGIS requires clockwise exterior rings and counterclockwise holes.
            polygons = [coordinates] if geometry["type"] == "Polygon" else coordinates
            rings = []
            for polygon in polygons:
                for index, ring in enumerate(polygon):
                    area = sum(
                        a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:])
                    )
                    rings.append(
                        list(reversed(ring)) if (area > 0) == (index == 0) else ring
                    )
            value = {"rings": rings}
            kind = "esriGeometryPolygon"
        spatial.update(geometry=json.dumps(value, allow_nan=False), geometryType=kind)
    return spatial


async def query_provider(metadata, layer_id, roi, explicit, query_geometry=None):
    validate_catalog(metadata, layer_id, explicit)
    entry = provider_entry(layer_id)
    layer, _ = await provider_request("", {"f": "json"}, layer_id)
    validate_layer(layer, layer_id)
    label_field = polygon_label_field(layer, entry)
    spatial = spatial_filter(roi, query_geometry)
    result, _ = await provider_request(
        "/query", spatial | {"returnCountOnly": "true", "f": "json"}, layer_id
    )
    count = result.get("count")
    if type(count) is not int or count < 0:
        raise ToolError("invalid_response: Invalid provider count.")
    if count > PAGE_SIZE:
        raise ToolError(
            "provider_incomplete: Matches exceed bounded single-page budget."
        )
    data, size = await provider_request(
        "/query",
        spatial
        | {
            "returnGeometry": "true",
            "outSR": "4326",
            "outFields": ",".join(
                [entry.object_id_field] + ([label_field] if label_field else [])
            ),
            "returnZ": "false",
            "returnM": "false",
            "resultOffset": "0",
            "resultRecordCount": str(PAGE_SIZE),
            "orderByFields": entry.object_id_field + " ASC",
            "f": "geojson",
        },
        layer_id,
    )
    features = validate_collection(data, count, entry=entry, label_field=label_field)
    return {
        "results": [{"layerId": layer_id, "featureCount": count, "features": features}]
    }, {
        "source_kind": "provider",
        "source_endpoint": entry.source,
        "output_crs": "EPSG:4326",
        "provider_response_bytes": size,
        "count_page_agreement": True,
        "label_field": label_field,
        "attribution": entry.attribution,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
    }
