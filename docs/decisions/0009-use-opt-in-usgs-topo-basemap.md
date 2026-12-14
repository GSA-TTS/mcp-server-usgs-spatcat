---
title: Use an opt-in USGS Topo basemap
description: Add one fixed HTTPS tile provider before integrating SpatCat overlays
status: proposed
tier: 2
date: "2026-12-14"
nist_controls: ["CM-3", "SC-7", "SC-8", "SI-10", "SA-11"]
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/resources/map_app.py", "src/spatcat_mcp/ui/map.template.html", "docs/map-app-client-smoke-test.md", "docs/map-app-work.md"]
---

# Use an opt-in USGS Topo basemap

## Context and decision drivers

After user-observed synthetic polygon rendering in Goose, the user approved a
USGS basemap increment before SpatCat overlays. Preserve the working result
bridge, avoid new dependencies/credentials/proxy, and constrain browser egress.

## Considered options

- No basemap: network-free, but lacks geographic context.
- Fixed USGS Topo tiles: existing Leaflet support, federal reference mapping.
- Arbitrary providers or server proxy: unnecessary expanded trust boundary.

## Proposed outcome

Use None by default and explicit USGS Topo selection. One fixed HTTPS template:
`https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}`.
Resource CSP allows only that origin; connect/frame domain lists remain empty.
No caller-provided URLs, redirects in server code, keys, catalog requests, CI or
infrastructure changes. Browser/provider redirect behavior is not independently
verified; CSP should block other origins. Human host/network acceptance required.

User-provided service metadata confirms a fused cache, 256px EPSG:3857 tiles and
full contributor credit. LODs list 0–23, but maxScale corresponds to 16: cap native
zoom at 16 and viewer zoom at 20. Include full copyrightText as visible plain text
while enabled, plus static Leaflet attribution. No third-party HTML is injected.
Use no-referrer, no wrapping, zero extra tile buffer, idle-only loading and a
15-second loading timeout that removes tiles; errors preserve polygon rendering.

## Consequences and verification

External requests disclose viewport tile coordinates and browser network metadata
to USGS. This changes the prior network-free App boundary only when enabled;
server tool execution remains network-free. No offline tile guarantee or service
SLA is implied. Metadata retrieval from the agent failed; user retrieved it locally.
USGS overview and credit guidance were fetched successfully, but third-party
rights and actual coverage remain operator review considerations.

Regression tests cover default off, fixed URL/options, unsupported selections,
load/error/timeout, attribution visibility, CSP, synthetic fallback and teardown.
Build/resource checks do not establish actual tile loading in Goose. Review the
provider and network permission before production; this AI-authored ADR is proposed.
