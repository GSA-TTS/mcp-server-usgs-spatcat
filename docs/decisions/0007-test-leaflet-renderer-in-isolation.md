---
title: Test locally bundled Leaflet independently of MCP client delivery
description: Proposed development-only Leaflet prototype without basemap or upstream calls
status: proposed
tier: 2
date: "2026-12-08"
nist_controls: ["CM-3", "SA-11", "SI-10", "SC-7", "SR-3"]
risk_treatment: mitigate
related_files: ["tests/leaflet-demo/package.json", "tests/leaflet-demo/index.html", "docs/map-app-work.md"]
---

# Test locally bundled Leaflet independently of MCP client delivery

The user requested pausing Goose acceptance and using the Leaflet example as a
renderer reference. Options: migrate the production server to mcp-use; replace
the production UI immediately; or first build a separate fixed-data Leaflet test.
Choose the third. Existing Python/FastMCP tools and SVG App remain unchanged.

Use exact Leaflet 1.9.4 from npm with a lockfile and lifecycle scripts disabled.
Leaflet's BSD-2-Clause notice remains in its installed package. No source from
mcp-maps-explorer is copied; only the use of a bundled Leaflet renderer inspires
this independently written test. No React, mcp-use, tiles, CDN, or backend calls.
The page displays synthetic Polygon/MultiPolygon data with a hole, an ROI,
visibility toggle and fit/zoom controls. Popup content is a DOM text node.

The prototype is development-only and excluded from the existing application
wheel/container via its tests-directory location. Its CSP disallows network data
connections and remote resources. Local page loading is not MCP Apps acceptance.
Node fake-based checks prove wiring, not browser rendering. User visual acceptance
is required before choosing to replace the production renderer. Upstream output
CRS, response size, geometry adapter and gateway blockers remain independent.

This AI-authored decision is proposed and requires human review.
