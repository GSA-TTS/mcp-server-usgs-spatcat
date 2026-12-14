---
title: Render registered USACE office points
description: Add bounded WGS84 point overlays alongside existing jurisdiction polygons
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; scoped implementation approved"]
category: Data Handling
nist_controls: ["AC-6", "SI-10", "SC-7", "SA-11", "CM-3"]
ato_relevance: yes-boundary
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/map_provider.py", "src/spatcat_mcp/map_geometry.py", "src/spatcat_mcp/ui/map.template.html", "docs/arcgis-map-cohort.md", "docs/map-app-work.md"]
---

# Render registered USACE office points

## Context and Decision Drivers

Verified District and Division Office sources on the existing USACE service return
small explicit WGS84 GeoJSON point samples. User approved point/mixed map support,
not contact-attribute exposure. Preserve existing network, CRS, budget, delivery
and default trust controls; avoid external marker assets or additional dependencies.

## Considered Options and Decision

Options: retain polygon-only App; external point viewer; or extend bundled Leaflet
with circle markers. Choose circle markers: existing library supports them without
asset requests. Register exact District /0 and Division /1 sources with Point
metadata contracts; retain existing polygon contracts. Validate standard 2D WGS84
Point geometry through map-specific model and existing budgets; no unmarked Esri
point conversion. Display colored circles, safe layer-identity popup, independent
toggles and feature-neutral counts. Mixed maps share one ROI and existing limits.

## Consequences and Compliance

No office names/addresses/phones/emails are included; only layer identity. No new
dependency, network host, asset route, CSP, clipping, simplification, global trust
or Goose setting change. Explicit structured_compat still exposes coordinates to
model/history/logs, metadata remains default. Source samples are not worldwide
inventory guarantees. Real Goose acceptance and human production review remain
required. No ATO/FIPS certification asserted.

## Links

- [Registry decision](0013-use-explicit-arcgis-cohort-registry.md)
- [Cohort](../arcgis-map-cohort.md)
- [Client procedure](../map-app-client-smoke-test.md)
