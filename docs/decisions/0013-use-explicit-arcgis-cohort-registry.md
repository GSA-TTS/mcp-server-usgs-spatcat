---
title: Use an explicit ArcGIS cohort registry
description: Generalize source queries across three verified exact USACE layer identities
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; scoped implementation approved"]
category: Data Handling
nist_controls: ["AC-6", "SC-7", "SI-10", "CM-3", "SA-11"]
ato_relevance: yes-boundary
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/map_provider.py", "src/spatcat_mcp/tools/create_map.py", "tests/test_map_provider.py", "docs/arcgis-map-cohort.md", "docs/map-app-work.md"]
---

# Use an explicit ArcGIS cohort registry

## Context and Problem Statement

The one-entry provider path passed real Goose acceptance. Read-only discovery
verified Regulatory at Charleston and Military at Albuquerque within existing
budgets, with explicit WGS84 output. All share one approved provider host/service.

## Decision Drivers

- Reuse bounded ArcGIS queries without arbitrary catalog URL fetches.
- Preserve default Analysis/metadata delivery and explicit compatibility consent.
- Match exact catalog, endpoint, sublayer and object-ID identity; fail closed.
- Keep current network/TLS/CRS/feature/coordinate/payload limits unchanged.

## Considered Options

1. Duplicate one adapter per layer: unnecessary maintenance.
2. Fetch any catalog ArcGIS URL: unverified trust/capability scope; rejected.
3. Immutable explicit registry with shared adapter: verified small cohort.

## Decision Outcome

Choose option 3. Register exactly Civil Works (/4, OBJECTID_12), Regulatory (/5,
OBJECTID_1) and Military (/6, OBJECTID) catalog IDs documented in cohort inventory.
Source constants are reviewed local data, not populated from catalog responses.
Provider queries still validate active public unauthenticated catalog identity,
exact endpoint and metadata. Use registered sublayer and object ID for checks/
query ordering. Tool permits registered IDs through existing up-to-five-layer,
two-concurrent retrieval pipeline without sublayer overrides or fallback.

### Positive Consequences

- Supports two additional verified samples and a two-layer Charleston overlay.
- No dependencies, routes, CSP, trust defaults or geometry contract changes.

### Negative Consequences

- Three layers on one service do not validate independent providers or MapServer.
- Geometry suitability remains ROI/data dependent; Regulatory nearly reaches cap.
- Single-page provider cap and unknown transactional completeness remain.

### Compliance Consequences

Exact source restriction and public-IP pinning remain; system trust/structured
compatibility retain previously approved explicit choices. Structured real geometry
can enter model context/history/logs; no additional attributes included. New
providers require separate source verification/approval. Human production review
required; no ATO/FIPS certification asserted.

## Links

- [Cohort evidence](../arcgis-map-cohort.md)
- [Original provider decision](0010-use-validated-provider-query-for-first-polygon-overlay.md)
- [Compatibility decision](0012-use-explicit-structured-map-compatibility.md)
