---
title: Use a packaged direct-client MCP App for catalog polygon maps
description: Proposed bounded map workflow with explicit CRS and no external UI dependencies
status: proposed
tier: 2
date: "2026-12-08"
nist_controls: ["AC-6", "CM-3", "SA-11", "SI-10", "SC-7"]
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/tools/create_map.py", "src/spatcat_mcp/mapping.py", "src/spatcat_mcp/ui/map.html", "docs/map-app-work.md"]
---

# Use a packaged direct-client MCP App for catalog polygon maps

## Context and decision drivers

The user approved a tool taking a rectangle and catalog IDs, displaying full
intersecting polygons in a direct client. Gateway integration is deferred.
Existing FastMCP 4.2.5 supports Apps without an upgrade. Avoid new network
destinations, geometry guessing, silent failed queries, and large model context.

## Options and proposed decision

Options: external map service; bundled map library plus Apps SDK; or a static
dependency-free SVG longitude/latitude viewer and narrow standard Apps bridge.
Choose the third for v1. It is a schematic, not a projected basemap or scientific
measurement tool. This avoids dependencies and tile-provider location disclosure.
The resource is `ui://spatcat/map`, MIME `text/html;profile=mcp-app`; tool metadata
associates it using FastMCP's native Apps support. Geometry is in result metadata,
with a useful geometry-free text/structured summary for unsupported clients.

Backend calls only configured Catalog/Analysis API origins. Five layers, five
sublayers per layer, two concurrent requests, per-layer/overall deadlines, feature,
coordinate, and aggregate payload budgets apply. No UI fetches or automatic queries.
Arbitrary upstream attributes are withheld; display names use text-only DOM APIs.

Only standard WGS84 GeoJSON or explicitly WKID-4326 Esri polygons are supported.
Source catalog SRID and coordinate magnitude do not establish output CRS. A live
watershed query returned unmarked Esri rings; v1 omits these rather than guessing.
Simple Esri ring nesting preserves holes/multipart islands; ambiguous touching
rings are rejected. No reprojection, local clipping, or simplification.
Upstream query completeness remains unknown even on successful responses.

## Consequences and validation

No new dependency, basemap, auth flow, public route, or gateway changes. A direct
client must support Apps metadata forwarding. Tests cover protocol resources,
validation, normalization, mixed outcomes, payload limits, and UI messaging.
Real direct-client acceptance remains required, not established by mocked tests.
Track increments and output-CRS confirmation in `docs/map-app-work.md`, since
GitHub Issues are disabled. Human review is required before production use.
