"""Fixed-origin, bounded NLDI overlays for the existing map tool."""

import json
from datetime import datetime, timezone

import anyio
import httpx
from fastmcp.exceptions import ToolError

from spatcat_mcp import api
from spatcat_mcp.map_diagnostics import layer_record
from spatcat_mcp.map_limits import MAX_PROVIDER_BYTES
from spatcat_mcp.map_models import NLDISelection
from spatcat_mcp.map_provider import provider_transport

BASE_URL = "https://api.water.usgs.gov/nldi/linked-data"
NAMES = {
    "basin": "NLDI upstream watershed",
    "upstream_flowlines": "NLDI upstream river network (UT)",
    "streamgages": "NLDI starting and upstream streamgages (UT)",
}


async def read_collection(response):
    """Bound decoded bytes before parsing and require standard GeoJSON."""
    if response.status_code != 200:
        raise ToolError(f"nldi_http_error: USGS returned HTTP {response.status_code}.")
    media = response.headers.get("content-type", "").split(";")[0]
    if media != "application/json" and not media.endswith("+json"):
        raise ToolError("invalid_response: NLDI did not return JSON.")
    content = bytearray()
    async for chunk in response.aiter_bytes():
        if len(content) + len(chunk) > MAX_PROVIDER_BYTES:
            raise api.ResponseTooLarge(len(content) + len(chunk), MAX_PROVIDER_BYTES)
        content.extend(chunk)
    data = json.loads(content)
    if (
        not isinstance(data, dict)
        or data.get("type") != "FeatureCollection"
        or not isinstance(data.get("features"), list)
        or "crs" in data
        or "spatialReference" in data
    ):
        raise ToolError("invalid_response: Expected WGS84 GeoJSON.")
    return data


async def nldi_request(selection: NLDISelection, operation: str):
    """No caller URLs, credentials, redirects, proxies, or automatic retries."""
    paths = {
        "start": "",
        "basin": "/basin",
        "upstream_flowlines": "/navigation/UT/flowlines",
        "streamgages": "/navigation/UT/nwissite",
    }
    if operation not in paths:
        raise ToolError("nldi_denied: Unsupported operation.")
    params = {"f": "json"}
    if operation == "basin":
        params.update(simplified="true", splitCatchment="false")
    elif operation in {"upstream_flowlines", "streamgages"}:
        params["distance"] = str(selection.distance_km)
    url = f"{BASE_URL}/nwissite/{selection.site_id}{paths[operation]}"
    try:
        with anyio.fail_after(30):
            async with httpx.AsyncClient(
                transport=provider_transport(),
                timeout=30,
                trust_env=False,
                follow_redirects=False,
                headers={"Accept": "application/json"},
            ) as client:
                async with client.stream("GET", url, params=params) as response:
                    return await read_collection(response)
    except (TimeoutError, httpx.TimeoutException):
        raise ToolError("nldi_timeout: USGS request deadline exceeded.") from None
    except (ValueError, UnicodeError, httpx.DecodingError):
        raise ToolError("invalid_response: Malformed NLDI JSON.") from None
    except (httpx.RequestError, OSError):
        raise ToolError("nldi_connection_failed: USGS connection failed.") from None


async def overlay_collection(selection, overlay):
    """Include the starting gage, removing duplicate geometries from navigation."""
    data = await nldi_request(selection, overlay)
    features = data["features"]
    if overlay == "streamgages":
        start = await nldi_request(selection, "start")
        unique = {}
        for feature in start["features"] + features:
            geometry = feature.get("geometry") if isinstance(feature, dict) else None
            key = json.dumps(geometry if geometry else feature, sort_keys=True)
            unique[key] = feature
        features = list(unique.values())
    return features


def normalize_overlay(selection, overlay, features):
    """Use shared limits with line support limited to the river overlay."""
    from spatcat_mcp.mapping import normalize_result

    layer_id = f"nldi:{selection.site_id}:{overlay}"
    output = normalize_result(
        {"results": [{"layerId": layer_id, "features": features}]},
        layer_id,
        allow_lines=overlay == "upstream_flowlines",
    )
    output.update(
        name=NAMES[overlay],
        source="nldi",
        site_id=selection.site_id,
        retrieved_at=datetime.now(timezone.utc).isoformat(),
        navigation_mode=None if overlay == "basin" else "UT",
        distance_km=None if overlay == "basin" else selection.distance_km,
        attribution="USGS NLDI; NHDPlusV2",
    )
    output["warnings"].append(
        "USGS NLDI / NHDPlusV2. Network-selected features, not ROI-clipped; "
        "completeness unknown. Linked sites are catchment-associated."
    )
    if overlay == "basin":
        output["warnings"].append(
            "Simplified full upstream basin using whole catchments; "
            "navigation distance does not limit the basin."
        )
    return output


async def retrieve_nldi(selection: NLDISelection, overlay: str):
    """Normalize through shared map budgets and strip all raw attributes."""
    layer_id = f"nldi:{selection.site_id}:{overlay}"
    output = layer_record(layer_id)
    output.update(name=NAMES[overlay], source="nldi", site_id=selection.site_id)
    try:
        with anyio.fail_after(60):
            features = await overlay_collection(selection, overlay)
            return normalize_overlay(selection, overlay, features)
    except api.ResponseTooLarge as error:
        output["issues"].append(
            {
                "code": "UPSTREAM_RESPONSE_TOO_LARGE",
                "observed_bytes_lower_bound": error.observed_bytes,
                "limit_bytes": error.limit_bytes,
                "full_response_bytes": None,
            }
        )
        output["warnings"].append(str(error))
        output["upstream_query_status"] = "failed"
    except (ToolError, TimeoutError) as error:
        output["warnings"].append(
            str(error)
            if isinstance(error, ToolError)
            else "nldi_timeout: Layer deadline exceeded."
        )
        output["upstream_query_status"] = "failed"
    return output
