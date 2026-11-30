"""Validate and shape spatial discovery without guessing upstream query support."""

import copy
import json
from collections import Counter

from fastmcp.exceptions import ToolError

CAPABILITY_FIELDS = (
    "supportsIntersect",
    "supportsDistanceTo",
    "supportedGeometryInputs",
)
MAX_CATALOG_LAYERS = 10_000
RASTER_PATHS = {"WCS", "COG"}


def layer_rows(data):
    """Reject malformed or incomplete inventories instead of silently paging them."""
    if not isinstance(data, dict) or not isinstance(data.get("layers"), list):
        raise ToolError("invalid_response: Expected a layers inventory.")
    rows = data["layers"]
    if any(
        not isinstance(row, dict)
        or not isinstance(row.get("id"), str)
        or not isinstance(row.get("name"), str)
        or not isinstance(row.get("category"), str)
        for row in rows
    ) or len({row["id"] for row in rows}) != len(rows):
        raise ToolError(
            "invalid_response: Layer IDs/names/categories must be valid; IDs unique."
        )
    return rows


def correct_capabilities(rows, catalog):
    """Only deny distance for confirmed raster analysis paths; never infer support."""
    metadata = {row["id"]: row for row in catalog}
    corrected = copy.deepcopy(rows)
    unresolved = 0
    for row in corrected:
        entry = metadata.get(row["id"], {})
        endpoints = entry.get("endpoints", [])
        analysis = (
            {
                endpoint.get("serviceType")
                for endpoint in endpoints
                if isinstance(endpoint, dict)
                and endpoint.get("role") in {"analysis", "both"}
            }
            if isinstance(endpoints, list)
            else set()
        )
        if row.get("serviceType") in RASTER_PATHS or (
            analysis and analysis <= RASTER_PATHS
        ):
            row["supportsDistanceTo"] = False
        elif row.get("serviceType") == "WMS" and analysis != {"WFS"}:
            # Preserve unknown upstream claims, but do not certify them.
            unresolved += 1
        if any(field not in row for field in CAPABILITY_FIELDS):
            raise ToolError("invalid_response: Missing spatial capability fields.")
        if (
            not isinstance(row["supportsIntersect"], bool)
            or not isinstance(row["supportsDistanceTo"], bool)
            or not isinstance(row["supportedGeometryInputs"], list)
        ):
            raise ToolError("invalid_response: Invalid spatial capability fields.")
    warnings = []
    if unresolved:
        warnings.append(
            f"Analysis paths are ambiguous for {unresolved} WMS layers; "
            "their upstream distance claims have not been independently verified."
        )
    return corrected, warnings


def validate_choice(name, value, choices):
    if value is not None and value not in choices:
        raise ToolError(
            f"invalid_{name}: {name} must be one of: {', '.join(sorted(choices))}."
        )


def shape_inventory(
    rows, catalog, *, group_by, category, supports, limit, offset, detail
):
    """Local filtering/pagination; catalog search remains upstream and unchanged."""
    categories = {
        r.get("category") for r in catalog if isinstance(r.get("category"), str)
    }
    categories.update(r["category"] for r in rows if isinstance(r.get("category"), str))
    validate_choice("category", category, categories)
    validate_choice("group_by", group_by, {"category"})
    validate_choice("supports", supports, {"intersect", "distance"})
    validate_choice("detail", detail, {"compact", "full"})
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ToolError("invalid_limit: limit must be an integer from 1 to 100.")
    if type(offset) is not int or offset < 0:
        raise ToolError("invalid_offset: offset must be a non-negative integer.")
    flag = {"intersect": "supportsIntersect", "distance": "supportsDistanceTo"}.get(
        supports
    )
    filtered = [
        r
        for r in rows
        if (category is None or r.get("category") == category)
        and (flag is None or r[flag] is True)
    ]
    filtered.sort(key=lambda r: (r["name"].casefold(), r["id"]))
    total = len(filtered)
    if group_by:
        labels = {r.get("category"): r.get("categoryLabel") for r in catalog}
        return {
            "total": total,
            "categories": [
                {"category": code, "label": labels.get(code) or code, "count": count}
                for code, count in sorted(
                    Counter(r.get("category") for r in filtered).items()
                )
            ],
        }
    page = filtered[offset : offset + limit]
    has_more = offset + len(page) < total
    data = {
        "total": total,
        "returned": len(page),
        "offset": offset,
        "hasMore": has_more,
        "nextOffset": offset + len(page) if has_more else None,
    }
    if detail == "full":
        return data | {"layers": page}
    return data | compact_page(page)


def compact_page(page):
    """Hoist page modes, preserving only per-row differences and non-null geometry."""
    defaults = {}
    for field in CAPABILITY_FIELDS:
        counts = Counter(json.dumps(r[field], sort_keys=True) for r in page)
        if counts:
            # Lexical tie-breaking is deterministic, even when page order changes.
            defaults[field] = json.loads(min(counts, key=lambda v: (-counts[v], v)))
    exceptions = {
        r["id"]: {f: r[f] for f in defaults if r[f] != defaults[f]} for r in page
    }
    keys = ("id", "name", "serviceType", "category")
    compact = [{k: r[k] for k in keys if k in r} for r in page]
    for output, row in zip(compact, page):
        if row.get("geometryType") is not None:
            output["geometryType"] = row["geometryType"]
    return {
        "defaults": defaults,
        "layers": compact,
        "exceptions": {k: v for k, v in exceptions.items() if v},
    }
