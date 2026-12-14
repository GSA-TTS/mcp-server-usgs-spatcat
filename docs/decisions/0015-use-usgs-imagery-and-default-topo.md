---
title: Use USGS Imagery and default USGS Topo
description: Two fixed basemaps on the existing origin with default-on tile disclosure
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; default network behavior approved"]
category: Data Handling
nist_controls: ["SC-7", "SC-8", "SI-10", "CM-3", "SA-11"]
ato_relevance: yes-boundary
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/ui/map.template.html", "tests/map_app_ui.cjs", "docs/map-app-work.md", "docs/map-app-client-smoke-test.md"]
---

# Use USGS Imagery and default USGS Topo

## Context and Decision Drivers

User requested Imagery and approved default-on Topo, including automatic viewport
tile disclosure. Operator supplied exact USGSImageryOnly metadata: fused 256px
WKID102100/latest3857 cache, advertised scale range levels1–16 despite listed LODs
0–23, copyright USDA/USGS June2024.v1.2. Agent source access still blocked by shared
DNS; metadata is user evidence, not independently retrieved or live tile tested.

## Options and Decision

Options: keep None default/Topo only; arbitrary providers; or two fixed USGS
basemaps with Topo default. Choose fixed two-provider option on the existing
basemap.nationalmap.gov origin. Supersedes ADR0009's default-off choice only.
Start tiles only after valid payload initializes a map. None remains selectable.
Use exact templates, no-referrer, idle-only updates, no wrap/extra buffer,15-second
timeout and no automatic retries. Native zoom max16, imagery min1; viewer20
overzooms cached tiles. Attribution changes with provider; stale layer events
cannot overwrite active provider status. Features survive tile failures.

## Consequences and Compliance

Opening a valid App now discloses viewed-area tile coordinates and network metadata
automatically; user approved this behavior, not a blanket production authorization.
No server tile proxy/auth, caller URLs, new CSP origin, dependencies or geometry
contract changes. Imagery capture dates vary; June2024 service refresh is not
capture date. Metadata notes Alaska SPOT download restrictions; no download/export
feature or broad licensing/freshness claim. Human provider/security review and
real Goose tile acceptance required. No ATO/FIPS certification implied.

## Links

- [Earlier basemap decision](0009-use-opt-in-usgs-topo-basemap.md)
- [Acceptance](../map-app-client-smoke-test.md)
