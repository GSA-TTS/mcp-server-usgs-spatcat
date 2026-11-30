---
title: Use compact local pagination for spatial discovery
description: AI-assisted proposed decision for token-efficient layer discovery
status: proposed
tier: 2
date: "2026-11-30"
nist_controls: ["SA-11", "SI-10", "CM-3"]
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/discovery.py", "src/spatcat_mcp/tools/list_spatial_layers.py", "tests/test_spatial_discovery.py", "scripts/measure_spatial_discovery.py"]
---

# Use compact local pagination for spatial discovery

## Context and options

The live spatial inventory returns 95 rows, about 29 KB, with uniform capability
flags including distance support for WCS-backed rasters. Options considered:
retain the full dump; create a parallel catalog search; or introduce compact
discovery with local category/operation filtering and pagination.
The operator approved the third, reduced scope. Human review is required; this
AI-authored record is not deployment approval.

## Decision

Default to compact pages of 25, category summaries, category/operation filtering,
and page-specific capability defaults/exceptions. Full mode preserves old row
fields except corrected raster-distance flags. Keep search_layers unchanged;
do not add free-text or service-type filtering in this reduced scope. This avoids
duplicating the upstream search implementation. Sort by case-folded name then ID;
the live database order uses a different collation. No other domain tool changes.

Join the spatial inventory to bounded catalog pages to obtain labels and analysis
endpoint types. False distance flags are derived only for confirmed WCS/COG
paths; no geometry capabilities are invented. Ambiguous WMS paths preserve claims
with a per-result warning. Preserve upstream warnings; remove static operations
and boilerplate warning from spatial discovery output. Fail on incomplete lists,
duplicate IDs, changing totals, or inventory mismatches rather than silently
truncating. No process-global cache or cross-session persistence is introduced.

## Consequences and tracked verification boundary

Pagination is local: catalog enrichment adds network requests, not backend savings.
Fresh inventories can shift pages between calls. Exhaustive-page tests guarantee
no gaps for a fixed inventory, not for a catalog changing during traversal.
The current 17-category summary with full labels may exceed the 1.5 KB target;
measurement, not shortening labels or dropping categories, determines acceptance.

Tracked upstream blocker: actual capability-dispatch consistency remains
**BLOCKED** until the Analysis API owner supplies dispatcher source/tests or
authoritative runtime capabilities. The live 60 WMS entries are all labeled
VECTOR, and all analysis endpoint capability arrays are empty; 53 point to WCS,
7 to WFS. A local support-table test cannot prove the external distance dispatcher
matches it. Unblock trigger: authoritative dispatch/capability evidence, then
replace provisional claims and add end-to-end regression coverage with approved
service calls. Intersection and supportedGeometryInputs remain upstream claims.
