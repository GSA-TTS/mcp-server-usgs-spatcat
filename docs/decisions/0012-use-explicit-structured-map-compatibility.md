---
title: Use explicit structured map compatibility
description: Per-call real-geometry delivery opt-in for hosts that omit map metadata
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; privacy tradeoff approved in session"]
category: Data Handling
nist_controls: ["AC-6", "CM-3", "SI-10", "SA-11", "SC-7"]
ato_relevance: yes-boundary
risk_treatment: accept
related_files: ["src/spatcat_mcp/tools/create_map.py", "src/spatcat_mcp/ui/map.template.html", "tests/test_map_app.py", "tests/map_app_ui.cjs", "docs/map-app-work.md", "docs/map-app-client-smoke-test.md"]
---

# Use explicit structured map compatibility

## Context and Problem Statement

The user's local provider query and direct stdio response contain valid map metadata,
but the Goose App receives an _meta object without spatcat/map. Synthetic rendering
works via its separately gated structured fallback. Exact host cause remains unknown.

## Decision Drivers

- Preserve metadata-only default and require informed per-call opt-in.
- Retain bounded normalized geometry with arbitrary provider attributes withheld.
- Avoid changing host settings, network scope, renderer limits or TLS safeguards.
- Explicitly disclose model-context/history/log exposure of structured geometry.

## Considered Options

1. Fix host forwarding or use another Apps client: retains metadata-only boundary.
2. Automatic real fallback: hides a privacy/data-contract change; rejected.
3. Explicit per-call structured compatibility: user-approved controlled alternative.

## Decision Outcome

Choose option 3 with geometry_delivery=structured_compat; metadata remains default.
Compatibility duplicates the existing bounded normalized map into structuredContent
under map_compat with version=1 and delivery=structured_compat; summary additionally
marks geometry_delivery=structured_compat. Metadata remains present in both modes.
Tool text explicitly warns that real coordinates may enter model context/history
and host logs. No raw provider attributes are added.

App validates outer/inner opt-in markers and map version before its existing payload
validation. Metadata wins; invalid metadata never falls back. Synthetic fallback
remains separately gated and unchanged. Real compatibility refuses explicitly
synthetic payloads. No alternate-envelope auto-unwrapping, new fetches/routes,
dependencies, CSP changes, geometry-limit changes or host settings edits.

### Positive Consequences

- May work around missing metadata while retaining an explicit privacy choice.
- Default server summaries remain geometry-free; existing normalization/budgets apply.

### Negative Consequences

- Opt-in real coordinates are model-visible and may persist in host history/logs.
- Whole tool response duplicates geometry; existing map budget bounds each copy,
  not the combined protocol envelope. Token/host size limits may still reject it.
- Server/UI tests do not prove real Goose rendering; user acceptance remains required.

### Compliance Consequences

Operator must approve data classification and host/model retention suitability per
use; do not use this mode for data prohibited from model context. User explicitly
approved the tradeoff for this public catalog geometry test; not blanket approval
for other sensitive datasets. Human production review required, no ATO/FIPS claim.

## Links

- [Original metadata contract](0006-use-direct-client-polygon-map-app.md)
- [Provider path](0010-use-validated-provider-query-for-first-polygon-overlay.md)
- [Tracking](../map-app-work.md)
