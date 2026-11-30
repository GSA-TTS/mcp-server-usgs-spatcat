---
title: Default intersection results to attributes without geometry
description: AI-assisted proposed decision and tracked upstream-omission blocker
status: proposed
tier: 2
date: "2026-11-30"
nist_controls: ["SA-11", "SI-10", "CM-3"]
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/tools/intersect_layers.py", "tests/test_intersect_geometry.py", "README.md"]
---

# Default intersection results to attributes without geometry

## Context and decision drivers

An observed Esri polygon response was almost entirely geometry (about 231,000
characters), overflowing LLM context while useful attributes were small.
The operator approved local-only response reduction after reviewing the supplied
Analysis API documentation. Decision makers and ATO applicability require human
review; this AI-authored record is not production approval.

## Considered options and outcome

1. Retain geometry by default: preserves historical behavior but risks context overflow.
2. Local suppression with explicit opt-in: chosen as the documented API permits it.
3. Forward an undocumented geometry flag: rejected because it may silently do nothing.
4. Replace the dispatcher with direct service calls: rejected as a broader architecture change.

**Behavior change:** default `return_geometry=false` sets feature geometry to null,
adding the key when absent, without changing attributes/properties, counts,
summaries, or errors. True preserves geometry and adds a warning when non-null
feature geometry is included in a serialized response over 50,000 characters.
The threshold measures the ToolResult JSON before adding the new warning.
Existing warnings are preserved. The tool is read-only and transport is unchanged.

## Tracked blocked work: upstream geometry omission

Status: **BLOCKED — external Analysis API contract**, not implemented here.
The supplied `/spatial/intersect` contract only lists layerIds, geometry,
sublayers, and resolution. It does not expose `returnGeometry` or `geom_return`.
The latter belongs to direct S3 vector endpoints only. Local reduction happens
after the bounded upstream read, so it does not reduce transfer or compute and
does not prevent a response exceeding the existing 5 MB limit from failing.

Required change: the Analysis API owner must expose/document a geometry-return
option, preserve its counts/attributes, and propagate omission to ArcGIS
`returnGeometry=false` and other supported protocols. Where upstream omission
cannot be supported, the MCP normalization remains a fallback.
Unblock trigger: a documented supported dispatcher option plus evidence/tests
that the Analysis API's actual service requests omit geometry. Then add the
MCP mapping and HTTP request regression assertions without guessing field names.
This record is the repository-local tracking item; no external issue was filed.

## Consequences and other tools

Existing consumers that need shapes must explicitly pass true. No simplification
or direct vector routing is introduced. Distance documentation shows attributes
under nearestFeature without geometry; attribute-query geometry is unspecified.
Both tools continue passing upstream results unchanged. Null WMS feature geometry
is unchanged; raster features lacking the key gain null only in false mode.
