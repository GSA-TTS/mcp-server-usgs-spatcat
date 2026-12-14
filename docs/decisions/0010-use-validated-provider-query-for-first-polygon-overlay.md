---
title: Use a validated provider query for the first polygon overlay
description: Explicit credential-free USACE source path preserves the existing map contract
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; implementation approved in session"]
category: "Data Handling"
nist_controls: ["AC-6", "CM-3", "SC-7", "SC-8", "SI-10", "SA-11"]
ato_relevance: yes-boundary
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/map_provider.py", "src/spatcat_mcp/mapping.py", "src/spatcat_mcp/tools/create_map.py", "tests/test_map_provider.py", "docs/map-app-work.md", "docs/map-app-client-smoke-test.md"]
---

# Use a validated provider query for the first polygon overlay

## Context and Problem Statement

SpatCat catalogs layers but need not host their geometry. Analysis responses had
unmarked CRS and oversized geometry. Live USACE layer 4 queries with explicit
outSR=4326 returned an EPSG:4326 collection and a Charleston-selected polygon
within existing budgets. National Map/BLM hosts resolved non-publicly in this
sandbox and were not contacted. This does not certify a real MCP host render.

## Decision Drivers

- Preserve Analysis defaults and the metadata-only real geometry boundary.
- Validate source identity, public destination and output CRS; never guess CRS.
- Keep existing renderer, budgets, dependencies and basemap CSP unchanged.
- Minimize attributes, credentials and network scope (AC-6, SC-7, SI-10).

## Considered Options

1. Retain Analysis only: cannot solve the observed missing-CRS response.
2. Fetch arbitrary catalog endpoints or automatically fall back: expands trust
   and conceals source changes.
3. Explicit fixed provider path for one catalog entry: bounded and verifiable.

## Decision Outcome

Choose option 3, user-approved for implementation; production acceptance remains
subject to human review. `geometry_source=provider` accepts only catalog
`e4e0f051-bc9a-4755-806a-0c07946668e9` without sublayer overrides. The catalog must
identify the exact approved services7.arcgis.com FeatureServer/4 URL, public active
unauthenticated service and correct service type. The URL is a constant, never a
fetch target derived from external data. Layer metadata must advertise polygon,
GeoJSON, pagination, ordering and sufficient record capacity.

Provider requests reuse the public-IP-pinned backend with verified TLS, no proxy,
credentials, redirects or retries; each has a 30-second/2 MB cap within existing
layer/map deadlines. Count over 200 fails before geometry download; one ordered
page is requested and must agree with count without truncation/warnings. This
adapter does not promise full multi-page retrieval. Collection CRS must explicitly
declare EPSG:4326 before geometries enter existing validation; custom geometry CRS
is still rejected. All provider properties are discarded. Existing feature,
coordinate and aggregate budgets remain. Analysis stays default, with no fallback.

### Positive Consequences

- Verified Charleston sample: one Polygon, 7,698 positions, 284,211 response bytes.
- No new dependencies, UI routes, client egress or geometry fallback contract.
- Provider attribution appears in the existing plain-text layer warnings.

### Negative Consequences

- Single catalog/service support; provider changes fail closed.
- Count/page agreement is not an atomic snapshot guarantee; completeness unknown.
- Full boundary extends far beyond the small ROI; user must zoom out/pan to inspect.
- Real metadata forwarding/rendering in Goose remains a separate acceptance gate.

### Compliance Consequences

This adds a server-side external provider/data flow. Operator/ISSO must review
authorization-boundary, attribution/licensing and agency impact classification
before production; impact level is not newly asserted here. Read-only live
queries disclose the ROI and server network metadata to ArcGIS. Regression tests
and live observations support SA-11, not a production self-approval. No CI,
deployment, authentication configuration or Goose settings are changed.

## Links

- [Existing map contract](0006-use-direct-client-polygon-map-app.md)
- [Leaflet renderer](0008-bundle-leaflet-mcp-map-resource.md)
- [Work and verification tracking](../map-app-work.md)
- [Direct-client acceptance](../map-app-client-smoke-test.md)
