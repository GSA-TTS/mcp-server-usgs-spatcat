---
title: Bundle Leaflet in the existing MCP map resource
description: Proposed production renderer replacement after user browser acceptance of synthetic Leaflet test
status: proposed
tier: 2
date: "2026-12-14"
nist_controls: ["CM-3", "SA-11", "SI-10", "SC-7", "SR-3"]
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/ui/map.template.html", "src/spatcat_mcp/ui/build.cjs", "src/spatcat_mcp/resources/map_app.py", "docs/map-app-work.md"]
---

# Bundle Leaflet in the existing MCP map resource

The user confirmed synthetic Leaflet browser rendering (holes, multipart pieces,
toggle and controls) and approved replacing the production custom SVG renderer.
Options: retain SVG; migrate server/framework; or bundle Leaflet in the existing
FastMCP resource. Choose the third, superseding ADR-0006's renderer choice only.

Exact Leaflet 1.9.4 is locked with npm integrity and BSD-2-Clause notice retained.
Build-time JS/CSS/images are embedded into a single HTML resource; no CDN, tiles,
new asset routes or runtime network destinations. Lifecycle scripts are disabled
on install. The checked-in generated resource lets Python/container builds run
without Node/npm or network access. CI pipeline is unchanged.

Existing ui://spatcat/map, Apps bridge, result metadata and summary/diagnostics stay
compatible. GeoJSON Polygon/MultiPolygon uses Leaflet; ROI is fitted before vector
addition. Popup text is a DOM node, not caller HTML. Layer toggles, map size changes
and teardown are handled. Data normalization, CRS and budgets remain unchanged.

Tests validate asset freshness, packaging and bridge wiring. Fake-based tests and
standalone browser acceptance do not prove MCP host rendering. Real catalog CRS,
geometry limits and direct-client delivery remain independent acceptance gates.
This AI-authored decision is proposed; human review required before production.
