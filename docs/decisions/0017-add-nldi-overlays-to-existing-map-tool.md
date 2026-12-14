---
title: Add NLDI overlays to the existing map tool
description: Fetch bounded USGS watershed, river and streamgage GeoJSON server-side
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; scoped implementation approved"]
category: Architecture
nist_controls: ["SC-7", "SC-8", "SI-10", "CM-3", "SA-11"]
ato_relevance: yes-boundary
impact_level: "Not assessed; operator review required"
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/map_nldi.py", "src/spatcat_mcp/tools/create_map.py", "src/spatcat_mcp/ui/map.template.html", "tests/test_map_nldi.py", "README.md"]
---

# Add NLDI overlays to the existing map tool

## Context and Problem Statement

The operator wants streamgage-centered watershed and upstream network overlays
alongside catalog layers in `usgs_spatcat_create_map`, not a separate MCP tool.
NLDI selects by network connectivity rather than catalog IDs and ROI intersection.

## Decision Drivers

- Preserve existing catalog calls and the existing MCP App resource.
- Keep geometry out of model context by default; withhold raw attributes.
- Bound public network requests, response bytes, rendering and navigation distance.
- Avoid new dependencies and browser network permissions.

## Considered Options

1. A separate NLDI map tool: simple isolation, but does not meet the user request.
2. Synthetic catalog UUIDs: hides distinct network selection semantics.
3. Optional typed NLDI selection on the existing tool: explicit mixed-source maps.

## Decision Outcome

Choose option 3. `nldi` accepts a registered USGS streamgage ID, up to 100 km
navigation distance and a subset of basin, upstream flowlines and streamgages.
NLDI-only calls can omit catalog IDs; one to five combined overlays are required.
UT is the initial navigation mode. Basins are simplified whole-catchment upstream
polygons, independent of navigation distance; no precise delineation is claimed.
ROI remains the viewport, not a clip or NLDI selection constraint.

Use the fixed public USGS NLDI HTTPS origin, public-IP-pinned transport, validated
TLS, no proxies, no credentials, no redirects and no automatic retries. Requests
are limited to 30 seconds and 5 MB decoded JSON. Reuse map concurrency/deadlines,
200-feature limits and map-wide byte/coordinate budgets with explicit omissions.
Map-only line validation leaves unrelated analysis input contracts unchanged.
At the operator's request, NLDI uses the same explicit
`SPATCAT_PROVIDER_TLS_TRUST=default|system` option and verified transport as direct
map-provider requests. The setting name is retained for compatibility; no separate
NLDI setting is introduced. Catalog/Analysis trust is unchanged, with no automatic
fallback, global trust injection or verification bypass.
Raw properties are stripped; app metadata and explicit structured compatibility
delivery use the same existing resource. No new tools, dependencies or CSP domains.

## Consequences and Compliance

Dense networks may exceed limits; maps must not imply complete network coverage.
Linked sites are catchment-associated, not necessarily on the displayed flowpath.
NLDI queries disclose the requested public site and distance to USGS. External
service availability can produce independent failed layers. Human review of this
AI-assisted change, boundary approval and real-client acceptance are required;
no ATO or FIPS certification is implied. No deployment or CI changes are included.

## Links

- [USGS NLDI documentation](https://api.water.usgs.gov/docs/nldi/)
- [Existing map app decision](0006-use-direct-client-polygon-map-app.md)
- [Usage and limits](../../README.md)

## Acceptance Tracking

- [x] Backend unit/integration tests and dependency-free UI bridge regressions.
- [x] Live existing-tool call for USGS-05428500 at 50 km: one basin polygon,
  168 river segments, 52 deduplicated streamgage points; all loaded, no omissions;
  no geometry in default model-facing structured content.
- [ ] Operator acceptance in an MCP Apps-capable client: reconnect the locally
  updated server, call the README example, confirm all three overlays render,
  layer toggles work, and existing catalog layers can share the map. Agent-side
  host acceptance is BLOCKED: no live MCP Apps host available in this session.
  This record tracks that acceptance gate; trigger is operator client availability.
- [ ] Human code/security review before deployment; no commit or deployment
  authorized in this session.

## Verification and Rollback

AI agent used approved scoped-edit mode. Project-local Python test environment
was restored from the unchanged lockfile with separate operator approval.
Verification commands: `.venv-linux/bin/pytest tests/ -q`,
`.venv-linux/bin/ruff check .`, `.venv-linux/bin/ruff format --check .`,
`node src/spatcat_mcp/ui/build.cjs --check`, `git diff --check`, and
`uv build --offline`. HTTP security/TLS and NLDI error-path regressions are
included; standalone secrets/SAST/SCA scanning was not run, so these tests are
not a substitute for security review. No new dependencies were added.
Pytest emits an existing unset asyncio fixture loop-scope deprecation warning.
Rollback through a reviewed reversal of this scoped change; catalog callers
can also simply omit `nldi` to retain their existing behavior.
