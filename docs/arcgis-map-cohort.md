---
title: Verified ArcGIS polygon cohort
description: Reproducible bounded source samples and acceptance status for registered map providers
status: draft
tier: 2
last_updated: "2026-12-14"
related_files: ["src/spatcat_mcp/map_provider.py", "docs/map-app-client-smoke-test.md", "docs/map-app-work.md", "docs/decisions/0013-use-explicit-arcgis-cohort-registry.md"]
---

# Verified ArcGIS polygon cohort

This AI-maintained cohort proves bounded samples, not universal layer suitability.
All three entries use the same USACE service, so independent-provider/MapServer
coverage is still absent. Human review required; no production approval implied.

Source base:
`https://services7.arcgis.com/n1YM8pTrFmm7L4hs/ArcGIS/rest/services/USACE_International_Boundary_WebmapNew/FeatureServer`

| Layer / catalog ID | Source suffix / object ID field | ROI | Observed geometry | Response bytes | Acceptance |
| --- | --- | --- | --- | --- | --- |
| Civil Works / e4e0f051-bc9a-4755-806a-0c07946668e9 | /4 / OBJECTID_12 | Charleston | 1 Polygon, 7698 positions | 284211 | Backend and user Goose controls/basemap/credit passed |
| Regulatory / 7782e817-9b82-4241-a608-305ac78a88e7 | /5 / OBJECTID_1 | Charleston | 1 Polygon, 9884 positions | 315035 | Backend and user Goose combined-overlay rendering passed |
| Military / d887b65d-7dff-4a8c-a40d-48257892e495 | /6 / OBJECTID | Albuquerque | 1 Polygon, 440 positions | 16389 | Backend and user Goose rendering passed |

ROIs W,S,E,N: Charleston `-79.932,32.775,-79.930,32.777`;
Albuquerque `-106.651,35.079,-106.649,35.081`.

## Reproduce source verification

Registered point additions (same source base): District Offices
`754f569e-f9ec-424c-8423-a4b4a97cec2c` suffix /0, Division Offices
`a19ca264-023f-42d9-a73d-eda2997156c1` suffix /1, both OBJECTID and
esriGeometryPoint. ROI -125,24,-66,50 observed District37 points/4673 bytes and
Division8 points/1097 bytes. Explicit EPSG4326, count/page agreement, no truncation,
2D finite WGS84; provider attributes discarded. Backend verified, Goose acceptance
pending. Circle markers require no external assets. These samples are not a
worldwide inventory; office names/contact attributes are not approved map fields.

GET source suffix `/query`: where=1=1, geometry=ROI above,
geometryType=esriGeometryEnvelope, inSR=4326, spatialRel=esriSpatialRelIntersects,
returnGeometry=true, outSR=4326, outFields=listed OID field, returnZ/M=false,
resultOffset=0, resultRecordCount=3, orderByFields=OID ASC, f=geojson.
Count query uses same spatial filter with returnCountOnly=true and f=json.

Observed 2026-12-14: all count queries 1, pages 1, explicit collection EPSG:4326,
no error/truncation indicators and existing geometry validation passed. Layer
metadata advertises polygons, GeoJSON, pagination/ordering, maxRecordCount 1000
and native 3857. Service-level publisher credit is USACE Pittsburgh District;
not selected polygon district identity or a licensing determination. Attributes
limited to object ID for query ordering and discarded before map output.

## Scope and limits

Runtime registry accepts exact catalog/source pairs only, checks source metadata
and uses each registered object-ID field. Current runtime page cap remains 200;
over-cap count fails, no unbounded pagination. Each sample must remain under
100,000 positions/feature, layer and whole map, 500 rings/feature and aggregate
5,000,000-byte map payload. Provider responses also cap at 5,000,000 bytes.
Military Charleston/Savannah (16596) and Norfolk (11243) previously failed the old
10,000-position cap; no longer position-blocked, but full live/App acceptance under
new budgets is not claimed. Esri topology segment cap stays 1000. No simplification.

Civil Works plus Regulatory at Charleston is the recommended multi-layer test.
Military at that ROI requires new acceptance under raised limits. A shared ROI applies to every requested
layer; do not combine the two different sample ROIs in one call.

Provider mode requires explicit selection; Analysis remains default. On issued
MacBook use approved provider system trust and per-call structured_compat; real
coordinates then enter model context/history/logs. Metadata default remains
unchanged; Goose metadata forwarding limitation persists. Full polygons are not
clipped; zoom out to inspect boundaries. No district attributes retained/verified.

HUC12, alternate WBD and BLM are independent-provider candidates only: their hosts
resolve non-publicly in this sandbox and were not contacted. New registry entries
require verified source/CRS/budget evidence and scoped approval, not arbitrary
catalog URL fetching. See client procedure for real Goose acceptance.
