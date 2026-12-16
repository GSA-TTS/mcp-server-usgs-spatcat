---
title: Use explicit AirNow and BIA point providers
description: Add two reviewed independent ArcGIS point sources without expanding attribute exposure
status: proposed
tier: 2
date: "2026-12-16"
last_updated: "2026-12-16"
decision_makers: ["Repository operator; scoped implementation approved"]
category: Data Handling
nist_controls: ["AC-6", "SC-7", "SI-10", "CM-3", "SA-11"]
ato_relevance: yes-boundary
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/map_provider.py", "src/spatcat_mcp/tools/create_map.py", "tests/test_map_provider.py", "docs/arcgis-map-cohort.md", "docs/map-app-work.md"]
---

# Use explicit AirNow and BIA point providers

## Context and Problem Statement

The operator added three ArcGIS hosts to sandbox egress and approved two new
catalog layers. Live discovery identified AirNow and BIA offices as public point
services with GeoJSON, pagination/ordering and explicit WGS84 sample output.
AirNow's catalog identity names a service root, but queries require sublayer 0.

## Decision Drivers

- Preserve exact reviewed identities, verified TLS and public-IP pinning.
- Reuse existing point rendering and five-layer/bounded response contracts.
- Prevent personal/contact disclosure and misleading cross-provider credit.
- Do not equate backend verification with user-visible App acceptance.

## Considered Options

1. Fetch any URL on an allowed host: overly broad, rejected.
2. Duplicate per-service adapters: unnecessary maintenance, rejected.
3. Extend the immutable exact registry with separate catalog/query identity and
   per-provider attribution: selected.

## Decision Outcome

Register AirNow `594688a2-5ab4-4141-94b6-57d1656db22d` with its exact catalog
root, fixed query sublayer 0 and `ObjectId`; register BIA
`8662d2f3-8c8e-4a92-9fac-c96d1c220641` with its exact `/0` and `OBJECTID`.
Missing separate catalog identity retains existing source matching for USACE/BIA.
Never derive a destination from catalog metadata. Retain geometry/IDs only;
point display fields are not approved labels, especially BIA's `FirstName`.
Credit EPA/AirNow and BIA Branch of Geospatial Support per registry entry.

### Positive Consequences

- Two independent providers reuse existing query, geometry and map paths.
- No new dependency, UI asset, CSP origin or transport default.

### Negative Consequences

- No AQI observations or office/site names in the geometry-only demo.
- Counts can change between count/page queries; bounded queries fail closed.
- New-provider client acceptance is separately tracked in MAP-46.

### Compliance Consequences

Exact network/source boundaries and data minimization remain mandatory; BIA
personal/contact fields are neither requested nor retained. Real structured
compatibility requires existing informed opt-in. Public source credits are not
licensing or scientific suitability determinations. AI-authored changes require
human production review; no formal ATO/impact-level certification is inferred.

## Links

- [Explicit registry](0013-use-explicit-arcgis-cohort-registry.md)
- [Cohort evidence](../arcgis-map-cohort.md)
- [Client procedure](../map-app-client-smoke-test.md#airnow-and-bia-point-providers)
