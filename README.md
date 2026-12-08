---
title: Spatial Data Catalog MCP Server
description: Read-only USGS geospatial discovery and analysis tools with served documentation skills
status: canonical
tier: 1
last_updated: "2026-11-30"
---

# Spatial Data Catalog MCP Server

Explore USGS Spatial Data Catalog layers and supported spatial analyses from an
AI assistant. The server exposes ten read-only tools and two documentation skills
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

## Verification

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
