---
title: Spatial query Analysis API issues and requested investigation
description: Development-team handoff for sublayer handling, Forest Service failures, field validation, geometry transfer, and error reporting
status: draft
tier: 2
last_updated: "2026-11-30"
---

# Spatial query Analysis API issues

**Audience:** Spatial Data Catalog Analysis API development team

**API base:** `https://fort.usgs.gov/spatcat-analysis`

**Status:** Investigation requested; root causes are not yet verified.

**Provenance:** AI-assisted summary of operator-provided black-box testing and
the supplied API documentation. The query failures described
below were not independently reproduced during preparation of this report.

## Executive summary

Testing suggests inconsistent Esri sublayer selection across attribute,
distance, and intersection queries; a Forest Service layer that fails on
attributes/intersection but succeeds on distance; and inconsistent field/error
handling that can make a failed query look like a successful empty result.
Large intersection geometry also creates unnecessarily large responses and can
exceed consumer payload limits when only feature attributes are needed.

Please inspect the API handlers and shared service adapters before treating
the proposed causes as established facts. Prioritize query correctness and
failure visibility: an incomplete query must not look like a successful empty
result.

## API endpoints involved

| Endpoint | Documented parameters | Investigation focus |
| --- | --- | --- |
| `POST /spatial/attribute-query` | layerIds, where, outFields, maxResults | Sublayer selection, field validation, and isolated errors |
| `POST /spatial/distance` | layerIds, geometry, bufferMeters | Sublayer selection, overall nearest result, and radius semantics |
| `POST /spatial/intersect` | layerIds, geometry, optional sublayers/resolution | URL construction, geometry transfer, and batch size bounds |
| `GET /spatial/layers/:id/sublayers` | Optional fields=true | Field discovery for base and indexed Esri URLs |

The supplied dispatcher documentation exposes `sublayers` only for intersection.
It exposes no geometry-return option for `/spatial/intersect`. The separate
`/vector/intersect` endpoint has `geom_return`; that option cannot be assumed to
work on the spatial dispatcher. Undocumented parameters must not be silently
ignored or relied upon.

Validate the API's actual request schema against its documentation. Reject
unsupported options clearly. Define bounded per-service requests and an aggregate
response budget so one large result cannot invalidate an otherwise useful batch.

## A. Inconsistent umbrella-layer sublayer selection

### Reported observations

| Layer | ID | Reported defaults |
| --- | --- | --- |
| Watershed Boundary Dataset (WBD) | `766a041f-0311-4878-95d8-a7561fbb9e52` | 0–8; 0 is WBDLine, 1–8 are polygon HU levels |
| National Hydrography | `15269528-3e7c-43ce-ba7a-2ca8f3e031b0` | 20, 30, 40, 50, 60, 80, 90, 92, 94 |
| NHD Flowlines (Streams) | `1b4ab857-9f90-44de-997e-27172d767878` | 0–12; 0 is Point |

- WBD attribute queries on `hudigit = 2` and `tnmid IS NOT NULL` succeed;
  fields associated with polygon sublayers (`name`, `HUC10`, `areasqkm`) fail
  with `Failed to execute query.`
- National Hydrography returns sublayer-20 rows for
  `featuretypelabel IS NOT NULL`; `streamorder >= 8` fails despite that field
  being present on sublayer 50.
- NHD Streams queries `FTYPE = 460` and `FTYPE = 336` return zero rows without
  an error, suggesting a potentially misleading empty result.
- WBD distance returns a WBDLine boundary with TNMID/HUDigit/LineSource
  attributes, about 1,145 m away.
- WBD intersection without explicit sublayers produces a geometry-heavy response
  that can exceed consumer limits and make the whole batch unusable.

**Hypotheses to verify:** attributes and distance select only the first default
sublayer, while intersection selects all defaults. Compare the handlers' default
selection logic and shared helpers to confirm or refute this explanation.

### Requested behavior

1. Support explicit `sublayers` consistently across all three dispatcher endpoints;
   explicit selection takes precedence. Validate IDs and list valid IDs on errors.
2. Without explicit selection, resolve all applicable `defaultSublayers`, never
   silently choose only the first. Document fallback when defaults are absent.
3. For attribute queries, validate referenced filter/output fields per sublayer;
   query compatible sublayers and report incompatible ones under `skipped` with
   field/sublayer-specific reasons. If none are compatible, return a clear error
   with field availability rather than an empty success.
4. Tag groups, rows, nearest features, and candidates with `sublayerId` and
   `sublayerName`. Distance should select the overall nearest across resolved
   sublayers, while retaining candidate provenance.
5. Keep `maxResults` a total per-layer cap across sublayers, with deterministic
   allocation/order and an explicit warning if the cap cuts results off.
6. Isolate sublayer failures and bound fan-out; exceeding the bound should ask
   callers to select explicit sublayers rather than silently omit them.

## B. Forest Service indexed-MapServer failure

**Layer:** Forest Service Office Locations POINTS

**ID:** `6df422e4-1009-4f94-b8d8-b7a4134ae044`

Reported catalog traits: ESRI_MAP_SERVER; service URL ends in
`…/EDW_FSOfficeLocations_01/MapServer/0`; no layerIdentifier; SRID 4269.
`GET /spatial/layers/:id/sublayers` returns an empty sublayer list.

- Attributes fail with `Invalid or missing input parameters.` for
  `STATE = 'NM'`, `CITY LIKE 'Albuq%'`, `NAME IS NOT NULL`, and `OBJECTID > 0`.
- Point and polygon intersections fail with the same message.
- Distance succeeds at longitude -106.65, latitude 35.08, returning:
  - Region 3 Regional Office and RMRS Forestry Sciences Lab: approximately 415 m.
  - Albuquerque Data Center: approximately 492 m.

**Competing hypotheses:** query/intersection append another layer index,
producing `/MapServer/0/0/query`, while distance normalizes the URL differently;
or query/intersection mishandle input/output SRIDs, including 4269. Neither is
confirmed. The successful distance path is a useful comparison, not proof of
either explanation.

### Requested investigation

- Capture one failing request's actual internal ArcGIS endpoint and allowlisted
  parameters (`inSR`, `outSR`, geometry type, sublayer selection, etc.), HTTP
  status, and a short sanitized error code/message. Compare with distance.
- Do not log credentials, authorization headers, unrestricted response bodies,
  stack traces, or sensitive attributes. Preserve diagnostics in approved logs.
- Normalize base MapServer/FeatureServer URLs and already-indexed layer URLs
  through a shared, tested helper, if URL construction is confirmed as the cause.
- Verify CRS transformation/parameter handling rather than assuming 4326 or
  changing stored SRID metadata to mask a defect.
- Audit other ESRI_MAP_SERVER entries with indexed URLs, absent layerIdentifier,
  or SRIDs other than 3857/4326. These are investigation candidates, not proof
  that a layer is broken.

## C. Field discovery, silent empties, and inconsistent errors

### Reported observations

- Failures appear only in `results[].error`, while `totalFeatures: 0` and
  `warnings: []` resemble a successful no-match result.
- Success results use `serviceType: "ESRI"`; failure results use
  `serviceType: "ESRI_MAP_SERVER"`.
- Nonexistent filter field `NOT_A_FIELD` produces an upstream error on BLM,
  but an empty success on AirNow. Bad output fields also behave inconsistently.
- AirNow `OBJECTID > 0` and `OBJECTID IS NOT NULL` return zero rows, although
  intersection/distance return actual features. **OBJECTID existence is not
  verified; do not assume it is the correct identifier field.**
- Field discovery fails generically for FeatureServer and WMS layers, and
  returns no sublayers for the indexed Forest Service layer.
- Unknown layer IDs receive a generic invalid-request message.

Relevant IDs:

| Layer | ID |
| --- | --- |
| AirNow | `594688a2-5ab4-4141-94b6-57d1656db22d` |
| BLM Admin Unit Field Boundary | `47b55520-0dbf-4654-bc5c-06d49eed7a39` |
| Elevation | `350fde6f-c332-4c79-85ff-b4d352278a84` |

### Requested behavior

- Use structured errors with stable codes, for example:

  ```json
  {
    "code": "FIELD_NOT_FOUND",
    "message": "Field HUC10 is not available on sublayer 0 (WBDLine)",
    "layerId": "766a041f-0311-4878-95d8-a7561fbb9e52",
    "sublayerId": 0,
    "field": "HUC10"
  }
  ```

- Other useful codes: UPSTREAM_ERROR, UNSUPPORTED_SERVICE_TYPE,
  SUBLAYER_NOT_FOUND, RESPONSE_TOO_LARGE, LAYER_NOT_FOUND. Optional upstream
  status/message must be short and sanitized.
- Mirror failures/skips into top-level warnings and set `partial: true` when
  any requested layer/sublayer fails or is skipped. Empty results without
  warnings and with `partial: false` must reflect completed successful queries.
- Use one serviceType convention on success/error paths, derived consistently
  from catalog metadata or an explicitly documented normalization.
- Prevalidate filter/output fields for both MapServer and FeatureServer. If
  metadata is unavailable, report that limitation instead of silently accepting
  an empty result as verified. Do not swallow ArcGIS error objects in HTTP 200.
- Support field discovery for FeatureServer and indexed MapServer URLs through
  the sublayer endpoint or another documented API path. Include actual field names,
  types, and object-ID designation where available.
- Non-Esri attribute/field-discovery requests should clearly explain the
  unsupported service. Preserve this existing good message:
  `No queryable endpoint available for attribute queries (requires Esri MapServer/FeatureServer)`.
- Unknown layer/module errors should name the offending IDs. Module errors
  should expose valid module IDs from authoritative module discovery.
- Determine whether AirNow fields containing spaces, such as `State Name`,
  are actual field names or aliases. Inspect ArcGIS field `name`, `alias`, and
  object-ID metadata; validate against real names rather than display labels.
  Document supported identifier syntax without accepting arbitrary SQL.

## D. Intersection geometry transfer and batch size failures

The Analysis API's ArcGIS returnGeometry setting has not been inspected.
Geometry-heavy umbrella results can exceed consumer payload limits. Removing
geometry after fetching it does not save transfer from ArcGIS to the API.
In one reported Esri polygon result, geometry accounted for about 231,000 of
232,014 response characters while attributes occupied about 430 characters.
Suppress unnecessary geometry at the service request, not just at serialization.

### Requested behavior

- Expose/document an intersection geometry-return option and map false to
  ArcGIS `returnGeometry=false`, with equivalent omission for supported vector
  backends. Define true semantics clearly and preserve counts/attributes.
- Bound each layer/sublayer response before assembling the batch. Represent
  oversized results as isolated RESPONSE_TOO_LARGE errors naming the layer and
  sublayer, preserving other successes and setting partial/warnings.
- Recommend explicit sublayers in intersection size errors. Do not suggest
  fields/result-limit parameters unless the API actually exposes them.
- If geometry is requested, document an appropriate size cap. Generalization
  such as maxAllowableOffset is a separate design decision requiring explicit
  units/CRS, supported-service behavior, and accuracy limitations; do not silently
  simplify authoritative geometry.

## E. Confirm only: returned bufferMeters

The operator observed returned bufferMeters values of 500, 2,000, and 10,000
that differed from the requested maximum. This may represent the expanding-search
step where a match was found.
Please confirm the API response field's meaning before changing it. If it is
the searched radius rather than the requested maximum, document both concepts
or propose a versioned `searchedMeters` field without silently changing semantics.

## Regression and diagnostic matrix

Test point: `[-106.65, 35.08]`. Polygon box: longitude -106.7 to -106.6,
latitude 35.05 to 35.12, closed GeoJSON ring in WGS84.

The following expectations are supplied by the operator and should be validated
against current data. Use mocks/recorded sanitized fixtures in CI; live checks
should be opt-in, rate-limited, timeout-bounded, and separately authorized.

| Check | Required outcome |
| --- | --- |
| WBD attributes: `name LIKE 'City of Albuquerque%'` | Polygon-sublayer rows tagged with sublayer provenance; expected HUC10 1302020303 at sublayer 5 and HUC12 130202030304 at sublayer 6; sublayer 0 skipped for missing field |
| WBD: `hudigit = 2` | Sublayer 0 rows; incompatible polygon sublayers explicitly skipped |
| WBD: `HUC10 = '1302020303'` | Compatible sublayer 5 result, not first-sublayer failure |
| National Hydrography: `streamorder >= 8` | Sublayer 50 results consistent with Flowline Map control; incompatible sublayers skipped |
| NHD Streams: `FTYPE = 460` | Compatible sublayer results consistent with Flowline - Large Scale, not a silent first-sublayer empty |
| Forest Service: `STATE = 'NM'` | Albuquerque offices returned |
| Forest Service polygon intersection | At least the reported Region 3/RMRS and Albuquerque Data Center offices |
| WBD point intersection, no explicit sublayers, geometry false | Applicable HU levels returned without geometry transfer or oversized batch failure |
| WBD distance | Overall nearest across resolved sublayers with sublayer provenance |
| AirNow/BLM: nonexistent filter field | Consistent FIELD_NOT_FOUND, not an empty success |
| AirNow: valid discovered-field filter | Positive control using a verified field; verify Albuquerque monitor coverage independently |
| BLM: outFields ADMU_NAME,NOT_A_FIELD | FIELD_NOT_FOUND naming NOT_A_FIELD |
| Attributes: Elevation plus BLM, `ADMIN_ST = 'NM'` | BLM successes preserved; Elevation unsupported error; partial true and warning |
| Attributes: failed WBD plus successful BLM | Successful BLM rows survive layer/sublayer failure |
| WBD: explicit sublayer 99 | SUBLAYER_NOT_FOUND with valid IDs |
| Unknown layer/module IDs | Named IDs; valid module IDs for module errors |
| Invalid field names and SQL injection attempts | Field validation is consistent; malformed or prohibited filter syntax is rejected before service queries |
| Oversized one-layer/sublayer response in a batch | Isolated named size error, other results retained |

### Known-good controls to preserve

| Control | Layer ID / selection |
| --- | --- |
| 10-digit HU (Watershed) | `3126305d-8281-4384-8567-f6501e2f3534`, default [5] |
| 8-digit HU (Subbasin) | `8b8982b5-c7de-44d2-802c-424f54ccef43`, default [4] |
| Flowline Map | `b0b79ce6-906c-4702-a6b7-708f7c97fd5c`, default [50] |
| Flowline - Large Scale | `e51fdc21-6440-42a0-ba8e-e6e5533262fa`, default [6] |
| BLM Admin Unit Field Boundary | `47b55520-0dbf-4654-bc5c-06d49eed7a39`; ADMIN_ST = 'NM' returns Oklahoma and Rio Puerco offices in reported tests |
| USACE/BIA offices | FeatureServer controls; resolve current IDs from catalog rather than inventing them |

## Implementation tips and suggested delivery order

- Centralize Esri URL resolution. Distinguish a service root from an indexed
  layer URL and ensure resolution is idempotent: `/MapServer/0` must not become
  `/MapServer/0/0`. Cover FeatureServer and trailing-slash variants in unit tests.
- Centralize sublayer resolution across handlers. Return the selected IDs and
  selection source (explicit, defaults, or discovery) internally for diagnostics.
- Read field metadata from each resolved layer resource; use the actual OID
  designation instead of assuming every service has a field named OBJECTID.
- Inspect ArcGIS error objects even when HTTP status is 200. Keep service errors
  distinct from a valid features array with zero matches.
- Reuse the existing secure filter parser to collect field references. Do not
  extract identifiers from string literals or use aliases as query field names.
- Cache metadata with bounded lifetime and size, and retry metadata discovery
  appropriately when service schemas change. Do not cache transient failures as
  authoritative empty schemas.
- Use bounded concurrency and per-sublayer timeouts. Assemble successes, skips,
  and failures through one response builder so counts, serviceType, partial,
  and warnings cannot diverge between handlers.
- For nearest-feature results, compare candidates in consistent distance units
  and handle geometry types/CRSs explicitly. Avoid treating service coordinates
  as WGS84 without checking their spatial reference.

1. Reproduce failures and inspect dispatcher/Esri helpers;
   compare Forest Service success/failure request construction and AirNow fields.
2. Standardize isolated structured errors, partial/warnings, and serviceType.
3. Unify explicit/default sublayer resolution with bounded fan-out.
4. Add field discovery/prevalidation and compatible-sublayer skipping.
5. Fix the verified Forest Service cause and audit similar catalog entries.
6. Add geometry omission at service requests and per-layer/sublayer size limits.
7. Validate controls, module consumers, and an opt-in catalog smoke matrix.
8. Publish updated API schemas, examples, and compatibility notes for new
   sublayer parameters, geometry controls, and structured response fields.

Before/after catalog-wide results are **not available in this report**. Request
an opt-in matrix of field discovery, point/polygon intersection, distance, and
valid discovered-field attribute queries for each layer. Distinguish success,
successful empty, unsupported operation, and actual failure; highlight layers
that pass distance but fail attributes/intersection. Avoid labeling an unsupported
operation or a legitimate empty response as a broken layer.

Keep spatial discovery pagination/token efficiency, capability flags, elevation
units/resolution, and filter-grammar expansion outside this issue set. Any shared
helper changes affecting analysis modules require explicit regression coverage.
