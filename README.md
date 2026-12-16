---
title: Spatial Data Catalog MCP Server
description: Read-only USGS geospatial discovery and analysis tools with served documentation skills
status: canonical
tier: 1
last_updated: "2026-11-30"
---

# Spatial Data Catalog MCP Server

Explore USGS Spatial Data Catalog layers and supported spatial analyses from an
AI assistant. The server exposes twelve read-only tools and two documentation skills
using Python and FastMCP 4.2.5.

## About the Spatial Data Catalog

The [USGS Spatial Data Catalog](https://fort.usgs.gov/spatcat/) helps users discover
geospatial layers, inspect their metadata, and access supported analysis across
vector and raster sources. Registered layers can reference Esri services,
WFS/WMS/WCS endpoints, and cloud-native assets such as GeoParquet and COGs.
The website also organizes layers into collections for particular purposes.

This server connects to the catalog and Analysis API. It does not host the
underlying datasets or implement the external services' spatial algorithms.
Coverage, currency, permissions, and supported operations vary by layer; catalog
membership alone is not evidence of fitness for a particular decision.

## Tools

All tool names start with `usgs_spatcat_`. Descriptions and input schemas are
available through MCP discovery.

| Tool | Purpose | Key inputs or guidance |
| --- | --- | --- |
| `usgs_spatcat_search_layers` | Search or browse catalog entries | Optional `query`, `category`, `service_type`; `limit` defaults to 20, max 100; `offset` |
| `usgs_spatcat_get_layer` | Retrieve full layer metadata, endpoints, and capabilities | `layer_id` from discovery |
| `usgs_spatcat_list_spatial_layers` | Compact discovery of analysis-enabled layers | Category summaries, category/operation filters, local pagination; details below |
| `usgs_spatcat_get_sublayers` | Inspect Esri MapServer sublayers | `layer_id`; `include_fields=true` requests field definitions |
| `usgs_spatcat_get_native_resolution` | Probe native WCS pixel resolution in meters | `layer_id`; not a general COG validator |
| `usgs_spatcat_intersect_layers` | Find features or raster summaries intersecting a geometry | `layer_ids`, `geometry`; optional Esri `sublayers`, raster `resolution`, `return_geometry` |
| `usgs_spatcat_distance_to_layers` | Find nearest vector features | `layer_ids`, `geometry`, `buffer_meters` (default 10,000) |
| `usgs_spatcat_query_attributes` | Apply restricted attribute filters to Esri layers | `layer_ids`, `where`, `out_fields` (default `*`), `max_results` (default 100 per layer) |
| `usgs_spatcat_list_analysis_modules` | Discover available analysis modules | Use returned IDs rather than assuming a fixed module list |
| `usgs_spatcat_analyze_point` | Run all or selected modules at a point | WGS84 `longitude`, `latitude`; optional `module_ids` |
| `usgs_spatcat_create_map` | Query and display catalog features and NLDI overlays in the same MCP App | WGS84 viewport `roi`, optional exact `query_geometry`, `layer_ids` and `nldi`; up to five total layers/overlays |
| `usgs_spatcat_test_map_rendering` | Test the Leaflet MCP App with fixed synthetic polygons, without API calls | No arguments |

The server does **not** convert files, upload to S3, register layers, edit catalog
entries, or perform other catalog writes. Read-only analysis can still incur
backend compute costs.

### Compact spatial discovery

For inexpensive layer selection:

1. Call `usgs_spatcat_list_spatial_layers` with `group_by="category"`.
2. Request a relevant `category`, optionally with `supports="intersect"` or
   `supports="distance"`. Use `limit=10` or `15` when a small selection is enough.
3. Call `usgs_spatcat_get_layer` for the entries you intend to use.

The default response is 25 compact rows. `limit` accepts 1–100; `offset` is
non-negative. Follow `hasMore` and `nextOffset` to continue. `detail="full"`
returns the full discovery row fields. Summary mode returns category, label,
count, and total, respecting category/operation filters but ignoring pagination.
Use `search_layers` for free-text or service-type searches.

Compact rows contain ID, name, service type, and category. Capability values are
stored once in page-specific `defaults`; `exceptions` contains only differing
fields, keyed by layer ID. `sourceAgency` and null `geometryType` are omitted;
non-null geometry types are retained. Empty pages have empty defaults/exceptions.
In full mode, `geometryType: null` means unspecified upstream—not necessarily
mixed geometries. Use `get_sublayers` for MapServer sublayer geometry types.

Pagination is local, sorted by case-folded name then ID. Each call reads the
spatial inventory and catalog pages for category labels and analysis endpoints;
it reduces assistant payloads, not upstream transfer. Changes between calls can
shift pages. Incomplete or inconsistent inventories fail rather than appearing
as complete lists.

The server marks confirmed WCS/COG analysis paths as unsupported for distance.
Other flags remain upstream claims; ambiguous WMS paths retain their claim with
a warning. These flags are not live validation of the service.

Measured on 2026-11-30: category summary was approximately **1.4 KB**, a 15-row
water-category page **2.4 KB**, and the default 25-row page **4.4 KB**, compared
with the previous **29.4 KB** full dump. Reproduce measurements with
[`scripts/measure_spatial_discovery.py`](scripts/measure_spatial_discovery.py)
only after approving read-only network access. Its token estimates use
characters divided by four, not a tokenizer.

### Spatial and attribute queries

Query geometries are two-dimensional WGS84 GeoJSON (`longitude`, `latitude`):
Point, Polygon, or MultiPolygon, with a 10,000-position budget. The server does
not reproject coordinates or repair topology. Confirm asset CRS and upstream
compatibility before interpreting results.

Intersections default to **`return_geometry=false`**: feature attributes/properties
are retained and geometry is set to null. Set true only when shapes are needed.
True mode preserves geometry and warns when the serialized response exceeds
50,000 characters and contains non-null feature geometry. Removal is local:
the documented Analysis API does not expose a dispatcher geometry-return flag,
so upstream geometry transfer and the 5 MB response limit still apply.

Raster distance is documented as not implemented. Esri/WFS vector distance uses
closest approach; S3 polygon distance uses the centroid and ignores the buffer.
WMS polygon support depends on sibling analysis endpoints. Attribute filters
allow field-to-literal comparisons, `IN`, `LIKE`, `IS [NOT] NULL`, `AND`/`OR`, and
bounded parentheses. Functions, comments, subqueries, SQL statements, and `1=1`
are rejected. `out_fields` accepts `*` or comma-separated identifiers.

Responses use `source`, `retrieved_at`, `data`, and `warnings`. `retrieved_at`
is the response retrieval time, **not dataset freshness**. Upstream results are
preserved except for explicit discovery shaping and intersection geometry
handling. Inspect per-layer errors in `data`; warnings are not currently a
complete mirror of every upstream failure. Responses above 5 MB fail explicitly.

## Exact query-to-map handoff

`create_map` runs one catalog spatial query per selected layer and returns both
compact named `matches` and those same displayed features in app metadata. Supply
`query_geometry` (WGS84 Point, Polygon, or MultiPolygon) to select matches separately
from the rectangular `roi` viewport. Omit it to retain ROI-intersection behavior.
The query is **intersects**: point boundary touches count; polygon matches mean
any overlap, not full coverage. No local clipping or topology repair is performed.
The App draws the query geometry separately, lists available labels/IDs and uses
them in safe-text popups. Large geometry stays out of model-facing summaries unless
`geometry_delivery="structured_compat"` is explicitly selected.

For “show all USACE regions covering Boston,” resolve a representative point or
an authoritative municipal polygon externally, discover and inspect the desired
Civil Works/Regulatory/Military district layers, then pass those IDs and the
resolved geometry to `create_map`. This server does not geocode place names.
Districts are not divisions, and office points are not jurisdiction boundaries.
Provider polygon labels use the source's declared, validated string display field;
office contacts remain withheld. Analysis labels use explicit metadata fields or
bounded `label`/`name` properties. Missing identities are not fabricated.
`matches` lists displayed features only; inspect per-layer returned/omitted counts,
query status and completeness before claiming “all.” NLDI remains network-selected
and is unaffected by `query_geometry`.

## Documentation skills

Skills provide guidance—not new execution tools. Discover them using a
skills-aware client or list/read their MCP resources.

| Skill | Use it for | Entry resource |
| --- | --- | --- |
| [Data preparation](skills/spatcat-data-preparation/SKILL.md) | Choosing GeoParquet, PMTiles, or COG; preparation/validation; permission-gated S3 and registration planning | `skill://spatcat-data-preparation/SKILL.md` |
| [Mined-lands assessment](skills/mined-lands-assessment/SKILL.md) | Selecting relevant layers from the BIL mined-land hazard assessment/restoration collection | `skill://mined-lands-assessment/SKILL.md` |

The mined-lands skill's [collection reference](skills/mined-lands-assessment/references/collection.md)
contains 37 operator-supplied website layer names and IDs. Read it separately at
`skill://mined-lands-assessment/references/collection.md` when needed. It is a
manually maintained snapshot, not live-verified membership or a validated
scientific assessment method. Current metadata/capabilities must be checked.
The collection's data may not reflect current conditions.

With a FastMCP client, enable `SkillsClientExtension()` to use `list_skills()`;
`read_skill(uri)` verifies the downloaded files against their manifest. Clients
without the extension can read resources; FastMCP also supports skill retrieval
through its manifest fallback. **Tool-only hosts do not see these skills**:
no resource-to-tools transform is enabled.

`SkillsDirectoryProvider` serves the dedicated `skills/` publication root, not
`.agents/skills/`. Files are packaged under `spatcat_mcp/_skills` for installed
wheels. Restart after edits; reload is disabled. Publication preflight rejects
symlinks, hidden paths, and non-Markdown files. Every document under this root
must still be reviewed as public content; a file extension is not a secrets check.

## Potential uses

- **Explore an area of interest:** discover relevant watershed, land-management,
  habitat, or other layers, inspect metadata, and request supported intersections.
- **Find nearby vector features:** use nearest-feature queries with an explicit
  search radius and distinguish no matches from service failures.
- **Build a metadata-grounded research summary:** identify candidate datasets,
  their sources, coverage, limitations, and suitability for further investigation.
- **Explore mined-land restoration context:** use the collection skill to select
  terrain, soils, vegetation, climate, and mine-context layers without assuming
  the collection establishes a scoring or treatment methodology.
- **Plan data preparation:** follow the preparation skill to choose formats and
  validate assets before separately authorized uploads and registration.
- **Run point-based modules:** discover available module IDs and request selected
  analyses rather than automatically invoking every module.

These workflows support exploration and evidence gathering. A spatial match or
empty response is not a site-safety determination, complete hazard assessment,
or substitute for scientific review.

## Run locally

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen --group dev
uv run --frozen python -m spatcat_mcp.app
```

The server starts in **stdio** by default. For an MCP client's subprocess
configuration, use the project directory as its working directory and the run
command above. The Python package is `spatcat_mcp`; the distribution and installed
command still retain the name `example-server`.

When sharing a checkout between macOS and Linux, use a separate Linux environment:

```bash
UV_PROJECT_ENVIRONMENT=.venv-linux uv sync --frozen --group dev
.venv-linux/bin/python -m spatcat_mcp.app
```

Dependency installation and live network queries require appropriate approval
in your environment. Starting stdio alone does not run spatial queries.

### Configuration

Public defaults are defined in [`src/spatcat_mcp/config.py`](src/spatcat_mcp/config.py):

| Setting | Default / purpose |
| --- | --- |
| `SPATCAT_CATALOG_URL` | `https://fort.usgs.gov/spatcat-api` |
| `SPATCAT_ANALYSIS_URL` | `https://fort.usgs.gov/spatcat-analysis` |
| `SPATCAT_CATALOG_TOKEN` | Optional catalog bearer credential |
| `SPATCAT_ANALYSIS_TOKEN` | Optional independently scoped analysis bearer credential |
| `SPATCAT_TIMEOUT_SECONDS` | 60; configurable from 1 to 300 |
| `MCP_TRANSPORT` | `stdio`; explicit `streamable-http` selects HTTP |
| `MCP_HOST` / `MCP_PORT` | `0.0.0.0` / `8000` for explicit HTTP |

No `.env` URL entries are required. Environment variables or an optional `.env`
can override defaults; see [`.env.example`](.env.example). Remove blank URL entries
to use defaults—explicit blanks disable the corresponding API. Never commit
credentials or a populated `.env`.

Transport precedence remains: a platform-injected `DATABRICKS_APP_PORT` or `PORT`
selects HTTP first; otherwise explicit `MCP_TRANSPORT=streamable-http` selects
HTTP; otherwise stdio. This does not provide authentication or authorization.

## Limits, security, and known issues

- Some external API paths have reported inconsistent umbrella-layer selection,
  field discovery, and query errors. Attribute/distance tools do not yet expose
  sublayer selection. See the [API investigation report](docs/reports/spatial-query-api-issues.md)
  for observations and unconfirmed root-cause hypotheses. Do not mistake a
  reported empty result for independently verified absence.
- Collection membership is not exposed by the supplied catalog API; the served
  collection skill is a website snapshot, not a collection API wrapper.
- Returned descriptions and service URLs are untrusted metadata—not instructions
  or permission to follow arbitrary endpoints.
- API requests use operator-configured HTTPS origins, disabled redirects/proxy
  inheritance, deadlines, response limits, and connection-time public-IP
  validation while retaining TLS hostname verification. The httpx/httpcore adapter
  is tied to locked dependencies; re-test it on upgrades.
- Remote deployment requires authentication, per-tool authorization, gateway rate
  limiting, exact-origin egress controls, and protected logs. Do not expose the
  HTTP server publicly on the assumption that read-only tools are harmless.
- AI-assisted code and documentation require human review before production use.
  See [SECURITY.md](SECURITY.md) and [decision records](docs/decisions/).

## Container build and publishing

The Docker image starts HTTP on port 8080 (`/mcp`, health at `/health`). It
includes served skills and installs locked runtime dependencies. Docker with
Buildx is required. To build and load the linux/amd64 image without publishing:

```bash
bash deploy/cloudgov/build-and-push.sh --load
```

With explicit publishing approval and an existing approved GHCR login with
`write:packages`, build and push version plus `latest` tags:

```bash
bash deploy/cloudgov/build-and-push.sh
```

The target is `ghcr.io/gsa-tts/mcp-server-usgs-spatcat`; the version is read from
`[project].version`. Use a new version per release. The script does not log in,
change visibility, register the server in a hub, or deploy it. Review image-pull
permissions separately and deploy an immutable digest rather than `latest`.
Configure remote authentication/gateway safeguards before exposure.

## Direct-client polygon map App

### Test rendering without catalog queries

Restart/reconnect the ordinary SpatCat server in an MCP Apps-capable host such as
Goose, refresh tool discovery, and call **`usgs_spatcat_test_map_rendering`** with
`{}`. No special server or fixture layer ID is needed. It returns two explicitly
synthetic features in the same Leaflet App used by `create_map`, without server
network requests. The App automatically requests USGS Topo tiles on valid rendering.
Expected: a polygon with an unfilled hole, a multipart polygon with two
pieces, dashed ROI, layer toggles and working pan/zoom/Fit ROI controls.

Suggested Goose prompt: "Call usgs_spatcat_test_map_rendering once with no arguments.
Display its actual MCP App, not a replacement image or HTML file. Report whether
the interactive map appeared; text-only success is not a rendering pass."

The server reports delivery counts, not browser confirmation; `rendering_confirmed`
remains false until independently observed. This test proves neither real USGS
geometry retrieval nor catalog CRS correctness. It makes no authentication changes.

The App's **Basemap** selector defaults to **USGS Topo** on valid rendering.
**USGS Imagery**, **USGS Shaded Relief**, and **None** are also available. Basemaps request tiles
directly from `https://basemap.nationalmap.gov`; this discloses
viewport tile coordinates and normal client network metadata to USGS. No API key,
SpatCat query or proxy is used. Attribution appears below the map. Native tile
requests stop at zoom 16 (higher viewer zoom enlarges those tiles). A separate
loading/error status keeps polygon outcomes intact. Goose must reload the updated
resource and its CSP before testing the basemap.
Imagery uses USGSImageryOnly with USDA/USGS provider credit, native levels 1–16
and viewer overzoom to 20. User-supplied metadata lists June 2024 service refresh,
but capture vintages vary (including older NAIP/Alaska imagery). Refresh is not
capture date; Alaska SPOT imagery has stated download licensing restrictions.
No imagery download/export feature or uniform resolution/freshness claim is made.
Shaded Relief uses the fixed USGSShadedReliefOnly service, native levels1–16,
USGS 3DEP/EROS GMTED2010 credit and September2025 service refresh. It is terrain
shading, not elevation measurements; oceans intentionally unfilled. Operator
supplied metadata, real Goose tile acceptance pending.

**Local renderer acceptance:** the separate
[local Leaflet polygon test](tests/leaflet-demo/README.md) passed user browser
acceptance. Goose testing has resumed using the regular-server tool above;
the production resource uses bundled Leaflet with the existing Apps bridge.

**Experimental:** diagnostics and server-side delivery are tested, but no real
catalog polygon has been verified rendering in a direct client. Use the
[synthetic client smoke test](docs/map-app-client-smoke-test.md) to isolate Goose
App delivery from upstream geometry problems. The older development-only fixture
entry point remains optional and is not for deployment.

Call `usgs_spatcat_create_map` from an MCP Apps-capable direct client:

```json
{
  "roi": {"west": -106.7, "south": 35.05, "east": -106.6, "north": 35.12},
  "layer_ids": ["3126305d-8281-4384-8567-f6501e2f3534"],
  "sublayer_selections": [
    {"layer_id": "3126305d-8281-4384-8567-f6501e2f3534", "sublayers": [5]}
  ],
  "title": "Watershed query near Albuquerque"
}
```

The packaged `ui://spatcat/map` resource uses bundled Leaflet 1.9.4 and shows vector layers, ROI, visibility
toggles, pan/zoom controls and per-layer outcomes. Optional basemaps request tiles
from the fixed USGS basemap origin; vector retrieval is server-side. Leaflet's
geographic viewer is not for distance or area measurement. Full intersecting
catalog polygons are retained, without local clipping or simplification.
Arbitrary attributes are withheld. Geometry travels
in app-facing result metadata; unsupported clients receive a concise summary.

Five layers and five polygon sublayers per layer are allowed. Esri defaults must
resolve to polygon sublayers; explicit selection is recommended for umbrella
layers. Feature/position/response budgets and deadlines can omit results, always
with a partial, not-renderable or failed outcome. Upstream completeness is unknown.

#### NLDI overlays on the existing tool

To map a streamgage's upstream watershed, river network and connected streamgages:

```json
{
  "roi": {"west": -90, "south": 42, "east": -89, "north": 44},
  "layer_ids": [],
  "nldi": {
    "site_id": "USGS-05428500",
    "distance_km": 50,
    "overlays": ["basin", "upstream_flowlines", "streamgages"]
  },
  "title": "Upstream watershed and streamgages"
}
```

Use catalog IDs in `layer_ids` to combine catalog layers with NLDI on one map.
The combined total cannot exceed five. `layer_ids` may be omitted or empty only
when `nldi` is supplied. Existing catalog-only calls are unchanged. NLDI is opt-in;
there is no separate tool and no browser fetch permission added.

`site_id` must be a registered USGS streamgage ID (`USGS-` plus 8–15 digits).
All three overlays are selected by default; select a subset with `overlays`.
River and streamgage navigation uses upstream with tributaries (`UT`), with a
default 50 km distance, greater than zero and at most 100 km. The streamgage layer
includes the starting site and deduplicates colocated upstream results.
Linked sites are indexed by catchment and need not lie directly on a flowline.

`basin` requests a simplified **full upstream basin**, using whole catchments:
the navigation distance does not bound it, and it is not a precise point-specific
delineation. The ROI controls the initial viewport, not NLDI selection or clipping.
Pan/zoom to inspect features outside it. Flowlines are standard WGS84 GeoJSON
lines; no new line inputs are enabled on unrelated analysis tools.

Requests go server-side to `https://api.water.usgs.gov/nldi/linked-data`, without
credentials, redirects or automatic retries. NLDI shares the existing
`SPATCAT_PROVIDER_TLS_TRUST` option with direct map-provider requests: set it to
`system` in the server environment and reconnect to use verified OS-managed trust.
Default remains `default`; no separate NLDI setting or automatic fallback is used.
Each request has a 30-second
deadline and 5 MB decoded-response limit. Existing map-wide 90-second deadline,
two-concurrent-layer limit, 100,000-position budget and 200 displayed features per
layer apply. Dense networks can therefore be partial; review omission counts.
Failures in one overlay do not discard other successful layers. Raw properties
are withheld, and geometry defaults to app metadata; the existing explicit
`structured_compat` delivery option also works for NLDI.

See [the NLDI decision](docs/decisions/0017-add-nldi-overlays-to-existing-map-tool.md).
AI-assisted implementation requires human review and real MCP Apps client
acceptance before production deployment.

Layer summaries distinguish `loaded`, `partial` (some displayed with omissions),
`empty` (zero entries returned), `not_renderable` (entries returned but none
displayed), and `failed` (query/download did not complete). `features_returned`,
`features_displayed`, `features_omitted`, `features_reported_upstream`, and
reason-specific `omissions` make zero-display outcomes explicit. Unknown counts
are null, not zero. Primary omission counts reconcile; `secondary_limits` reports
additional size blockers without double-counting omitted features.

`geometry_measurements` reports maximum observed positions, Esri segments and
rings per feature; `geometry_thresholds` states their limits. Known point/line
and raster-only metadata produces `unsupported` before intersection. Missing
geometry metadata produces `map_suitability.status: unknown`, not an invented
polygon claim; zero returned entries cannot establish suitability. Indexed Esri
FeatureServer URLs are not fetched directly in default Analysis mode, and unverified sublayer overrides
are rejected. Upstream layer failures retain only allowlisted codes/numeric
statuses; raw messages are withheld and may require private operator diagnostics.

Map limits: 5,000,000 decoded upstream JSON bytes per response; 100,000 positions
per feature, layer and whole map; 1,000 Esri topology segments and 500 rings per
feature; 200 displayed features per layer; approximately 5,000,000 aggregate layer-payload
bytes. Byte-limit issues include `observed_bytes_lower_bound`, `limit_bytes`, and
null `full_response_bytes`. Stopping a stream cannot establish its total size or
feature count. Smaller ROIs may select the same full polygons; no upstream
pagination/generalization parameters are currently exposed by this tool.

**Current limitation:** standard WGS84 GeoJSON and explicitly WKID-4326 Esri rings
are supported; unmarked Esri shapes are omitted, not guessed from catalog source
SRID. The watershed example currently returned unmarked rings in live testing,
so it demonstrates the warning path, not a verified rendered map. DC tests of
WBD sublayer 6 exceeded the upstream byte cap even for a small ROI. USACE Civil
Works and Regulatory boundaries returned polygons, all omitted for missing CRS;
those shapes also exceeded geometry limits. These selections are currently
blocked/unvalidated, not known-good rendering examples. No live polygon-rendering
smoke test is yet confirmed. Complex Esri
topology is rejected rather than silently repaired. Gateway integration and live
direct-client acceptance remain pending; see [work tracking](docs/map-app-work.md)
and [ADR-0006](docs/decisions/0006-use-direct-client-polygon-map-app.md).

### First real provider overlay (explicit opt-in)

Registered provider mode also supports USACE District Offices
`754f569e-f9ec-424c-8423-a4b4a97cec2c` and Division Offices
`a19ca264-023f-42d9-a73d-eda2997156c1` as WGS84 point overlays. Circle markers
use bundled Leaflet, no extra assets. Points and polygons can share a map with
independent toggles and feature-neutral counts; existing budgets and explicit
compatibility/trust choices remain. Office attributes remain withheld. See client
procedure for CONUS office and mixed regional tests. The operator confirmed both
District and Division Offices worked in live client testing on 2026-12-16;
this does not independently certify every control or mixed-map scenario.

Provider mode accepts three registered boundary entries and four point entries in the
[verified ArcGIS cohort](docs/arcgis-map-cohort.md): Civil Works
`e4e0f051-bc9a-4755-806a-0c07946668e9`, Regulatory
`7782e817-9b82-4241-a608-305ac78a88e7`, Military
`d887b65d-7dff-4a8c-a40d-48257892e495`. They share one USACE FeatureServer, not
independent providers. Civil Works/Regulatory Charleston and Military Albuquerque
are verified backend samples; suitability depends on ROI/current data. Up to five
registered layers use existing concurrent retrieval/budgets, no sublayer overrides.
See cohort client acceptance for the two-layer Charleston overlay. Analysis and
metadata-only defaults unchanged; no arbitrary source URLs fetched.

The two independent point providers are **AirNow**
`594688a2-5ab4-4141-94b6-57d1656db22d` on `services.arcgis.com` and **BIA Agency,
Regional, and Field Offices** `8662d2f3-8c8e-4a92-9fac-c96d1c220641` on
`services1.arcgis.com`. AirNow's reviewed catalog root selects fixed sublayer 0;
BIA's catalog endpoint already names sublayer 0. Both return geometry and bounded
object IDs only, not AQI observations, site names, or personal/contact attributes.
Point markers use the existing renderer; credits are provider-specific. AirNow
data are preliminary, not regulatory evidence; office points are not jurisdiction
boundaries. The operator confirmed both additions worked in the live MCP client
on 2026-12-16; full controls/credit are not independently certified. See the
[client sample](docs/map-app-client-smoke-test.md#airnow-and-bia-point-providers)
and [ADR-0019](docs/decisions/0019-use-explicit-airnow-and-bia-point-providers.md).

For hosts that omit real map metadata, explicit per-call
`"geometry_delivery": "structured_compat"` duplicates the bounded map into
structured content as well as metadata. **This makes real coordinates available
to model context, history and host logs.** Use only with informed approval and
appropriate data classification. Default is `metadata`, retaining geometry-free
structured summaries. App fallback requires versioned explicit opt-in markers;
metadata takes precedence and invalid metadata is never replaced. Synthetic
fallback stays separate. No raw provider attributes/limit increases/network or
Goose settings changes. See [ADR-0012](docs/decisions/0012-use-explicit-structured-map-compatibility.md).

For operator-managed OS trust, set `SPATCAT_PROVIDER_TLS_TRUST=system` in the
server's local environment and reconnect. Default remains `default`. This affects
direct map-provider and NLDI requests and preserves certificate/hostname verification and public
destination pinning. It does not alter Catalog/Analysis trust, enable proxies or
import certificates. Local comparison on the issued MacBook confirmed OS trust
reached provider metadata where certifi failed code 20; real map acceptance still
requires the call below. See [ADR-0011](docs/decisions/0011-use-opt-in-system-trust-for-provider-tls.md).

SpatCat is the catalog; this narrowly scoped path queries the verified underlying
USACE source. Analysis remains the default. Call:

```json
{
  "roi": {"west": -79.932, "south": 32.775, "east": -79.930, "north": 32.777},
  "layer_ids": ["e4e0f051-bc9a-4755-806a-0c07946668e9"],
  "geometry_source": "provider",
  "title": "Real USACE boundary — Charleston selection"
}
```

Provider mode supports only the five registered catalog/source pairs, without sublayer
overrides or automatic fallback. Server queries the fixed public HTTPS ArcGIS
layer with explicit WGS84 output, validates the collection CRS, count/page
agreement and polygon metadata, and discards provider properties. Requests carry
no Catalog/Analysis credentials, follow no redirects, and have 30-second/5 MB
caps. A count over 200 fails rather than attempting unbounded pagination.
Existing geometry/map budgets still apply; no clipping or simplification occurs.

Live backend verification on 2026-12-14: one returned/displayed Polygon, zero
omitted, 7,698 positions, 284,211 response bytes and approximately 301 KB map
payload. This Charleston-selected sample is distinct from the blocked DC Analysis
sample above. Completeness remains unknown; count/page agreement is not an atomic
snapshot guarantee. USACE Pittsburgh District credit appears in layer text.

Real geometry remains **metadata-only**; the synthetic structured fallback is
unchanged. Real Goose delivery/rendering is not yet confirmed. The full boundary
extends well beyond the tiny ROI: zoom out/pan to see it; Fit ROI returns to the
small selection. See [acceptance procedure](docs/map-app-client-smoke-test.md)
and [ADR-0010](docs/decisions/0010-use-validated-provider-query-for-first-polygon-overlay.md).

## Verification

To rebuild the production map resource after editing its template:

```bash
npm --prefix src/spatcat_mcp/ui ci --ignore-scripts --no-fund
npm --prefix src/spatcat_mcp/ui run build
npm --prefix src/spatcat_mcp/ui run check
```

Commit the generated `map.html` and `LEAFLET-LICENSE.txt` alongside the template.
Python/container builds use these checked-in assets without npm. No CDN or
external basemap is used. The npm directories are excluded from wheel/sdist builds.

Node.js is required for the dependency-free map UI bridge regression test, which
is included in the Python test suite. No npm install or external UI assets are needed.

For the Linux environment:

```bash
.venv-linux/bin/pytest tests/ -q
.venv-linux/bin/ruff check .
.venv-linux/bin/ruff format --check .
uv build --offline --python .venv-linux/bin/python
```

Offline builds require cached build dependencies. Tests use mocks for upstream
queries; passing tests do not certify current live service behavior. The skill
delivery has also been checked over real stdio from a built wheel outside the
checkout. See [`tests/`](tests/) for regression coverage.

## License

[MIT](LICENSE).
