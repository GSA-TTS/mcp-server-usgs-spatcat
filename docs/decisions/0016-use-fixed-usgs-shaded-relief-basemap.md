---
title: Use a fixed USGS Shaded Relief basemap
description: Add terrain reference tiles on the existing approved basemap origin
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; scoped implementation approved"]
category: Data Handling
nist_controls: ["SC-7", "SC-8", "SI-10", "CM-3", "SA-11"]
ato_relevance: yes-boundary
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/ui/map.template.html", "tests/map_app_ui.cjs", "docs/map-app-client-smoke-test.md", "docs/map-app-work.md"]
---

# Use a fixed USGS Shaded Relief basemap

## Context and Decision Drivers

User chose Shaded Relief instead of Imagery Topo and supplied exact service
metadata: fused 256px Web Mercator cache, advertised scales zoom1–16, listed
LODs0–23, USGS 3DEP/EROS GMTED2010 credit and September2025 refresh. Agent access
remains blocked by shared DNS; this is operator metadata evidence, not live tiles.
Keep existing origin, verified switching lifecycle and Topo default.

## Options and Decision

Options: existing Topo/Imagery only; arbitrary terrain provider; fixed USGS
Shaded Relief. Choose fixed USGSShadedReliefOnly tile template with minZoom1,
maxNativeZoom16/viewer20 and exact plain-text credit. Use existing removal-before-
listener-clear lifecycle, no-referrer/idle updates, timeout, diagnostics and
explicit selector. None remains available. No new CSP domains, dependencies,
proxy, credentials, geometry contract, server query or default behavior changes.

## Consequences and Compliance

Shaded relief is a visual terrain representation, not raw elevation values or
measurements. Metadata describes multi-directional 3DEP hillshade at larger
scales and GMTED2010 at smaller scales; oceans intentionally unfilled. Refresh
date is not source acquisition date; no uniform resolution or download claim.
Tile requests disclose viewport/network metadata, as existing basemaps do.
Human provider/security review and real Goose acceptance remain required; no
ATO/FIPS certification implied. Geometry/point layers remain independent of tiles.

## Links

- [Topo/Imagery decision](0015-use-usgs-imagery-and-default-topo.md)
- [Acceptance](../map-app-client-smoke-test.md)
