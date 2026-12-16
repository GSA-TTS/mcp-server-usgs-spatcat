---
title: Separate map selection geometry from viewport
description: Use a single exact spatial query for compact answers and mapped features
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; scoped implementation approved"]
category: Data Handling
nist_controls: ["SI-10", "AC-6", "SC-7", "SA-11", "CM-3"]
ato_relevance: yes-internal
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/tools/create_map.py", "src/spatcat_mcp/mapping.py", "src/spatcat_mcp/map_provider.py", "docs/map-app-work.md"]
---

# Separate map selection geometry from viewport

## Context and Decision Drivers

AI-assisted implementation approved by the operator. A place-coverage answer and
map must use the same selected features. Re-querying a viewport after a point query
can select neighboring jurisdictions. Names must be source-derived, and geometry
must remain bounded and app-facing by default. Human production review required.

## Considered Options and Decision

Options: keep viewport-only selection; store reusable query references; or allow
an exact query geometry in create_map and return compact identities from its result.
Choose the third: additive optional input, no storage/dependency/service changes.
Use existing WGS84 input validation with a 500-ring map overlay cap; selection is
intersects, not full containment. Preserve old ROI selection when omitted. NLDI
selection remains independent. Count the query overlay against map budgets.

## Consequences and Compliance

One analysis intersection per catalog layer; provider count/page requests share
the same spatial filter. Provider polygon labels require a declared string display
field verified against field metadata. Only bounded IDs/labels and sublayer IDs
survive normalization; office contacts remain withheld. These are untrusted data,
rendered with textContent, not instructions or HTML. Matches correspond to displayed
features; omission counts and unknown completeness remain explicit. Missing labels
are shown as unnamed, not invented. No new egress, trust, CSP or auth changes.

No geocoder or reusable-result cache is introduced. Automated mocked tests do not
establish live Boston district names or certify all-jurisdiction completeness.
Rollback: remove the additive input/identity/UI changes and regenerate bundled HTML.

## Links

- [Earlier provider registry decision](0013-use-explicit-arcgis-cohort-registry.md)
- [Work tracking and verification](../map-app-work.md)
