"""Bounded per-layer discovery/intersection, with explicit incomplete outcomes."""

import json
import re

import anyio
from fastmcp.exceptions import ToolError

from spatcat_mcp.api import ResponseTooLarge, request
from spatcat_mcp.map_diagnostics import (
    LayerQueryFailure,
    diagnostic_issues,
    display_status,
    inspect_geometry,
    layer_record,
    position_count,
)
from spatcat_mcp.map_limits import MAX_MAP_BYTES, MAX_POSITIONS
from spatcat_mcp.map_models import MapROI
from spatcat_mcp.map_nldi import retrieve_nldi
from spatcat_mcp.map_provider import provider_entry, query_provider
from spatcat_mcp.map_suitability import inspect_metadata, select_polygon_sublayers

MAX_FEATURES = 200
LAYER_DEADLINE = 60
MAP_DEADLINE = 90


def identity_value(value, *, identifier=False):
    """Bound untrusted identity values; never retain objects or control characters."""
    if identifier and type(value) is int:
        value = str(value)
    if not isinstance(value, str) or not value.strip():
        return None
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        return None
    if identifier:
        return value if len(value) <= 128 else None
    return value.strip()[:160]


def identity_fields(metadata):
    """Explicit metadata field names, not guessed district/contact attributes."""
    nested = metadata.get("layerMetadata")
    nested = nested if isinstance(nested, dict) else {}
    fields = {}
    for key in ("displayField", "objectIdField"):
        value = metadata.get(key) or nested.get(key)
        if isinstance(value, str) and re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]{0,127}", value
        ):
            fields[key] = value
    return fields


def feature_identity(feature, layer_id, fields, group):
    """Retain only source identity and a label, never unrestricted attributes."""
    properties = feature.get("properties") or feature.get("attributes")
    properties = properties if isinstance(properties, dict) else {}
    identifier = identity_value(feature.get("id"), identifier=True)
    if identifier is None:
        identifier = identity_value(
            properties.get(fields.get("objectIdField")), identifier=True
        )
    label = identity_value(properties.get(fields.get("displayField")))
    if label is None:
        label = identity_value(properties.get("label")) or identity_value(
            properties.get("name")
        )
    output = {"properties": {"layer_id": layer_id}}
    if identifier is not None:
        output["id"] = identifier
    if label is not None:
        output["properties"]["label"] = label
    if type(group.get("sublayerId")) is int and group["sublayerId"] >= 0:
        output["properties"]["sublayer_id"] = group["sublayerId"]
    return output


async def select_sublayers(layer_id, metadata, explicit):
    return await select_polygon_sublayers(layer_id, metadata, explicit)


def normalize_result(data, layer_id, *, allow_lines=False, fields=None):
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise ToolError("invalid_response: Missing per-layer intersection results.")
    groups = [
        g
        for g in data["results"]
        if isinstance(g, dict) and g.get("layerId") == layer_id
    ]
    if not groups:
        raise ToolError("invalid_response: Requested layer result is missing.")
    output = layer_record(layer_id)
    output.update(
        features_returned=0,
        features_omitted=0,
        positions_returned=0,
        upstream_query_status="succeeded",
    )
    reported = [g.get("featureCount") for g in groups]
    if all(type(n) is int and n >= 0 for n in reported):
        output["features_reported_upstream"] = sum(reported)
    count = 0
    for group in groups:
        if group.get("error"):
            raise LayerQueryFailure(group["error"])
        if not isinstance(group.get("features"), list):
            raise ToolError("unsupported_layer: No vector feature collection returned.")
        for feature in group["features"]:
            output["features_returned"] += 1
            geometry, reason, size, limits = inspect_geometry(
                feature.get("geometry") if isinstance(feature, dict) else None,
                allow_lines=allow_lines,
            )
            output["positions_returned"] += size
            measurements = output["geometry_measurements"]
            measurements["max_positions_per_feature"] = max(
                measurements["max_positions_per_feature"], size
            )
            raw = feature.get("geometry") if isinstance(feature, dict) else None
            rings = raw.get("rings") if isinstance(raw, dict) else None
            if isinstance(rings, list):
                measurements["max_esri_rings_per_feature"] = max(
                    measurements["max_esri_rings_per_feature"], len(rings)
                )
                segments = sum(max(0, len(r) - 1) for r in rings if isinstance(r, list))
                measurements["max_esri_segments_per_feature"] = max(
                    measurements["max_esri_segments_per_feature"], segments
                )
            for limit in limits:
                output["secondary_limits"][limit] = (
                    output["secondary_limits"].get(limit, 0) + 1
                )
            if not reason and len(output["features"]) >= MAX_FEATURES:
                reason = "feature_limit"
            if not reason and count + size > MAX_POSITIONS:
                reason = "coordinate_budget"
            if reason:
                output["omissions"][reason] += 1
                output["features_omitted"] += 1
                continue
            count += size
            output["features"].append(
                {
                    "type": "Feature",
                    "geometry": geometry,
                    **feature_identity(feature, layer_id, fields or {}, group),
                }
            )
    capped = any(
        g.get("exceededTransferLimit")
        or g.get("truncated")
        or g.get("warnings")
        or g.get("partial")
        for g in groups
    )
    output["features_displayed"] = len(output["features"])
    diagnostic_issues(output)
    if capped or data.get("partial") or data.get("warnings"):
        output["issues"].append({"code": "UPSTREAM_INCOMPLETE"})
        output["warnings"].append(
            "UPSTREAM_INCOMPLETE: API reported warnings or truncation."
        )
    output["status"] = display_status(output)
    return output


async def retrieve_layer(
    layer_id, roi, explicit, source="analysis", query_geometry=None
):
    output = layer_record(layer_id)
    try:
        with anyio.fail_after(LAYER_DEADLINE):
            meta = await request("catalog", "GET", f"layers/{layer_id}")
            if not isinstance(meta.data, dict) or meta.data.get("id") != layer_id:
                raise ToolError("invalid_response: Catalog layer identity mismatch.")
            name = meta.data.get("name")
            output["name"] = name[:160] if isinstance(name, str) else layer_id
            if source == "provider":
                data, provenance = await query_provider(
                    meta.data,
                    layer_id,
                    roi,
                    explicit,
                    **({"query_geometry": query_geometry} if query_geometry else {}),
                )
                name = output["name"]
                output.update(normalize_result(data, layer_id))
                output.update(provenance, name=name, sublayers=None)
                output["map_suitability"] = {
                    "status": "candidate",
                    "geometry_type": provider_entry(layer_id).geometry_type,
                    "reason": "Validated provider layer metadata.",
                }
                output["warnings"].extend(
                    [
                        "Provider count/page agree; not a transactional "
                        "completeness guarantee.",
                        "Attribution: " + provenance["attribution"],
                    ]
                )
                return output
            suitability = inspect_metadata(meta.data)
            output["map_suitability"] = suitability
            if suitability["status"] == "unsupported":
                output.update(
                    status="unsupported", upstream_query_status="not_attempted"
                )
                output["issues"].append({"code": "UNSUPPORTED_LAYER_GEOMETRY"})
                output["warnings"].append(suitability["reason"])
                return output
            selected = await select_sublayers(layer_id, meta.data, explicit)
            body = {
                "layerIds": [layer_id],
                "geometry": query_geometry.model_dump()
                if query_geometry
                else roi.polygon(),
            }
            if selected is not None:
                body["sublayers"] = selected
            result = await request("analysis", "POST", "spatial/intersect", body=body)
            name = output["name"]
            output.update(
                normalize_result(
                    result.data, layer_id, fields=identity_fields(meta.data)
                )
            )
            output.update(
                name=name,
                retrieved_at=result.retrieved_at,
                sublayers=selected,
                map_suitability=suitability,
            )
            if suitability["status"] == "unknown":
                output["warnings"].append(
                    "MAP_SUITABILITY_UNKNOWN: No authoritative polygon metadata. "
                    "An empty query does not establish polygon suitability."
                )
            output["warnings"].append(
                "Query completed; returned entries are not a verified total of all "
                "matches. Upstream completeness information is unavailable."
            )
    except ResponseTooLarge as error:
        output["upstream_query_status"] = "failed"
        output["issues"].append(
            {
                "code": "UPSTREAM_RESPONSE_TOO_LARGE",
                "observed_bytes_lower_bound": error.observed_bytes,
                "limit_bytes": error.limit_bytes,
                "full_response_bytes": None,
            }
        )
        output["warnings"].append(
            f"{error} Smaller ROIs may select the same full polygons. "
            "No verified upstream pagination/generalization control is exposed."
        )
    except LayerQueryFailure as error:
        output["upstream_query_status"] = "failed"
        output["issues"].append(error.issue)
        output["warnings"].append(str(error))
    except ToolError as error:
        output["upstream_query_status"] = "failed"
        output["warnings"].append(str(error))
    except TimeoutError:
        output["warnings"].append("upstream_timeout: Layer deadline exceeded.")
    return output


async def build_map(
    roi: MapROI,
    layer_ids,
    selections,
    title,
    source="analysis",
    nldi=None,
    query_geometry=None,
):
    """Two concurrent layers, 90-second overall deadline, bounded output."""
    jobs = [(layer_id, None) for layer_id in layer_ids]
    if nldi is not None:
        jobs.extend(
            (f"nldi:{nldi.site_id}:{overlay}", overlay) for overlay in nldi.overlays
        )
    outputs = [None] * len(jobs)
    limiter = anyio.CapacityLimiter(2)

    async def run(index, layer_id, overlay):
        async with limiter:
            if overlay is not None:
                outputs[index] = await retrieve_nldi(nldi, overlay)
                return
            args = (layer_id, roi, selections.get(layer_id))
            outputs[index] = await retrieve_layer(
                *args,
                **({"source": source} if source != "analysis" else {}),
                **({"query_geometry": query_geometry} if query_geometry else {}),
            )

    with anyio.move_on_after(MAP_DEADLINE):
        async with anyio.create_task_group() as group:
            for index, (layer_id, overlay) in enumerate(jobs):
                group.start_soon(run, index, layer_id, overlay)
    layers, used, positions_used = [], 0, 0
    if query_geometry is not None:
        query = query_geometry.model_dump()
        used = len(json.dumps(query).encode()) + 32
        positions_used = position_count(query["coordinates"])
    for (layer_id, _), output in zip(jobs, outputs, strict=True):
        if output is None:
            output = layer_record(layer_id)
            output["warnings"].append("Map deadline exceeded.")
        kept = []
        for feature in output["features"]:
            count = position_count(feature["geometry"]["coordinates"])
            if positions_used + count > MAX_POSITIONS:
                output["omissions"]["coordinate_budget"] += 1
                output["features_omitted"] += 1
            else:
                kept.append(feature)
                positions_used += count
        if len(kept) != len(output["features"]):
            output["features"] = kept
            output["features_displayed"] = len(kept)
            output["issues"].append({"code": "COORDINATE_BUDGET"})
            output["warnings"].append("Map-wide 100,000-position budget exceeded.")
            output["status"] = display_status(output)
        size = len(json.dumps(output, allow_nan=False).encode())
        if used + size > MAX_MAP_BYTES and output["features"]:
            positions_used -= sum(
                position_count(f["geometry"]["coordinates"]) for f in output["features"]
            )
            omitted = len(output["features"])
            output["omissions"]["payload_budget"] += omitted
            output["features_omitted"] += omitted
            output.update(features=[], features_displayed=0)
            output["issues"].append(
                {"code": "PAYLOAD_BUDGET", "affected_features": omitted}
            )
            output["status"] = display_status(output)
            output["warnings"].append("Aggregate map payload budget exceeded.")
            size = len(json.dumps(output).encode())
        used += size
        layers.append(output)
    return {
        "version": 1,
        "title": title,
        "roi": roi.model_dump(),
        "layers": layers,
        **({"query_geometry": query_geometry.model_dump()} if query_geometry else {}),
        "geometry_semantics": (
            "Catalog: full intersecting features. NLDI: network-selected features "
            "and simplified upstream basins. Not locally clipped."
            if nldi is not None
            else "Full intersecting features; not locally clipped."
        ),
        "projection": "Leaflet geographic viewer; no basemap or measurement guarantee.",
    }
