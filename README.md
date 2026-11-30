# GSA MCP Hackathon — Server Template

## USGS Spatial Data Catalog tools

This repository now exposes ten read-only tools, prefixed `usgs_spatcat_`:
`search_layers`, `get_layer`, `list_spatial_layers`, `get_sublayers`,
`get_native_resolution`, `intersect_layers`, `distance_to_layers`,
`query_attributes`, `list_analysis_modules`, and `analyze_point`.

Public API defaults are defined in `src/spatcat_mcp/config.py`:
`https://fort.usgs.gov/spatcat-api` for the catalog and
`https://fort.usgs.gov/spatcat-analysis` for analysis. No `.env` URL settings
are required. Override `SPATCAT_CATALOG_URL` and `SPATCAT_ANALYSIS_URL` only
when using other approved HTTPS API bases with the corresponding API prefixes.
Remove blank URL entries from an existing `.env` to use the defaults; explicit
blank values still disable the corresponding API and fail closed.
Optional `SPATCAT_CATALOG_TOKEN` and `SPATCAT_ANALYSIS_TOKEN` are independently
scoped bearer credentials and remain secret configuration, not public defaults.

On Linux, keep the environment separate from a macOS environment:

```bash
UV_PROJECT_ENVIRONMENT=.venv-linux uv sync --frozen --group dev
.venv-linux/bin/python -m spatcat_mcp.app
.venv-linux/bin/pytest tests/ -q
.venv-linux/bin/ruff check .
```

`app.py` and its transport precedence are unchanged: a platform-injected port
selects HTTP, explicit `MCP_TRANSPORT=streamable-http` selects HTTP, otherwise
the server uses stdio. The template server display name is also unchanged.
The original example tool is no longer registered; example resources/prompts
remain template placeholders, not USGS data.

### Data preparation skill over MCP

The Python package is `spatcat_mcp`; the distribution and command remain
`example-server`. FastMCP is pinned to 4.2.5 for its documented skills API.
The server serves AI-authored documentation skills from the dedicated `skills/`
publication directory. The preparation skill lives at
[`skills/spatcat-data-preparation/SKILL.md`](skills/spatcat-data-preparation/SKILL.md):
format selection, GeoParquet/PMTiles/COG preparation and validation, permission-gated
S3 delivery planning, and registration preparation. All commands in it are
suggestions, not completed actions. No conversion, upload, or write tools were added.

Read it using MCP resources at `skill://spatcat-data-preparation/SKILL.md`, or
use FastMCP's Skills extension for discovery and verified whole-skill retrieval:

```python
from fastmcp import Client
from fastmcp.skills import SkillsClientExtension

# An in-process example; use your approved server connection in a real client.
from spatcat_mcp.app import mcp

async def read_preparation_skill():
    async with Client(mcp, extensions=[SkillsClientExtension()]) as client:
        entries = await client.list_skills()
        skill = await client.read_skill("skill://spatcat-data-preparation/SKILL.md")
        return entries, skill
```

Clients without the extension can list/read resources, or use FastMCP
`list_skill_resources()` and `read_skill()` through the manifest fallback.
Tool-only clients will not discover these skills: no resource-to-tools transform
is enabled, so the ten domain tools remain unchanged. `SkillsDirectoryProvider`
publishes every valid skill and its reference documents beneath this fixed root;
`.agents/skills/` is never scanned. Source skills are included as package data
under `spatcat_mcp/_skills` in wheels and in source distributions. Restart the
server after editing skills; request-time reload is disabled. Symlinks, hidden
directories/files, and non-Markdown files fail the publication preflight. Treat
all Markdown in this directory as public, reviewed content; extensions do not
prevent accidental publication of sensitive text.

The collection-guided skill at
[`skills/mined-lands-assessment/SKILL.md`](skills/mined-lands-assessment/SKILL.md)
helps select layers for BIL mined-land assessment/restoration. Its
`references/collection.md` contains 37 names/IDs in operator-supplied website
order. It is a manually maintained snapshot, not live collection membership or
a validated scientific assessment method. Collection URL was not supplied;
current layer metadata and capabilities must be checked with existing tools.
Discover `skill://mined-lands-assessment/SKILL.md` and retrieve the reference at
`skill://mined-lands-assessment/references/collection.md` only when needed.
AI-generated code and documentation require human review before production use.

Verification: `.venv-linux/bin/pytest tests/ -q`,
`.venv-linux/bin/ruff check src tests`,
`.venv-linux/bin/ruff format --check src tests`, and
`uv build --python .venv-linux/bin/python` (build dependency downloads require approval).

### Query workflow and limitations

Search for layers, inspect metadata/capabilities and Esri sublayers, then run
spatial or attribute queries. Discover module IDs before point analysis.
GeoJSON is validated as two-dimensional WGS84 (longitude, latitude), with a
10,000-position budget; reprojection and topology repair are not performed.
Confirm this CRS assumption with the upstream operator before live use.

Results have `source`, `retrieved_at`, `data`, and `warnings`. `data` preserves
the upstream object/array, including per-layer errors and pagination metadata,
except for intersection geometry and spatial discovery shaping described below.
No undocumented response schemas, total counts, or dataset freshness dates are
invented. Catalog `limit` defaults to 20 and is capped at 100. Only the catalog
endpoint has upstream pagination; spatial discovery adds local pagination.
Responses exceeding 5 MB fail explicitly rather than silently truncate.

### Compact spatial discovery

`usgs_spatcat_list_spatial_layers` now defaults to a compact first page of 25.
Start with `group_by="category"`, select a category code, then request that
category (optionally `supports="intersect"` or `supports="distance"`) and use
`get_layer` for the chosen layer's details. Use the unchanged `search_layers`
for free-text name/description searches; no parallel search implementation or
service-type filter is added to spatial discovery in this reduced scope.

`limit` accepts 1–100, `offset` is non-negative, and `detail="full"` restores
the previous per-row fields with corrected raster-distance flags. Follow
`hasMore`/`nextOffset` to walk pages. Totals reflect category/operation filters;
out-of-range offsets return an empty page. Ordering is case-folded name then ID,
not the upstream database's locale-dependent collation. Inventories are refreshed
on every call; changes between calls may shift pages (no snapshot guarantee).

Compact rows contain ID, name, service type, and category. Capability values are
hoisted into page-specific `defaults`, with only changed fields in `exceptions`
keyed by layer ID. Null geometryType and sourceAgency are omitted; non-null
geometryType is preserved. Summary mode returns total and category/label/count
only, respecting category/operation filters but not pagination/detail. Full-mode
`geometryType: null` means unspecified by the upstream spatial inventory; it
does not establish that a layer has mixed geometries. It was null across all
95 layers inspected, including feature services and WMS. Use `get_sublayers`
for Esri MapServer geometry types per sublayer rather than assuming one type.
Invalid
category codes report the current catalog's valid codes. Empty pages have empty
defaults/exceptions. The static operations block and raster-distance warning
are no longer repeated in the response; actual upstream warnings are retained.

Catalog enrichment identifies WMS layers with WCS analysis endpoints and marks
their distance flag false, as well as direct WCS/COG paths. WMS/WFS paths retain
the upstream flag. Ambiguous WMS paths retain their upstream claim with a warning.
Intersection/input capabilities remain upstream claims: the catalog's analysis
capability arrays are empty, and metadata alone cannot certify live behavior.
Neither distance nor intersection execution behavior changes.

This reduces **LLM payload**, not upstream transfer: each call reads the spatial
inventory and bounded catalog pages for labels/analysis endpoints. Missing,
duplicate, incomplete, or changing inventories fail explicitly; no partial list
is silently presented as complete. The 5 MB per-response limit remains in effect.
Run `scripts/measure_spatial_discovery.py` with approved read-only API access to
measure UTF-8 bytes and rough token counts (`characters/4`). No tokenizer is added.

Measured against the public catalog on 2026-11-30 (serialized ToolResult JSON):
the old dump was 29,391 bytes (~7,348 tokens); category summary is 1,387 bytes
(~347); 15 water rows are 2,428 bytes (~607); 25 water rows are 3,729 bytes (~932);
the default 25-row page is 4,423 bytes (~1,106). Including envelopes, bytes per
row fall from 309.4 to 176.9 (42.8%, below the original 50% target because mixed
capability exceptions cost space). Full/100 is 29,118 bytes (~7,280). Soil search
remains unchanged at 24,998 bytes (~6,247) through search_layers. Counts and sizes
can change with the live catalog. Summary plus 15 water rows costs ~954 tokens
before get_layer; the complete three-call flow is not guaranteed below 1,500.

**Behavior change — intersection geometry:** `usgs_spatcat_intersect_layers`
now defaults to `return_geometry=false`. Each feature in `data.results[].features`
keeps its attributes/properties but has `geometry: null` (adding the key if absent).
Counts, raster summaries, and per-layer errors are unchanged. Set
`return_geometry=true` only when you need shapes for drawing or measurement;
polygon geometry can dominate an LLM's context. Geometry is preserved unchanged
in true mode, with a warning when the serialized response exceeds 50,000
characters and includes non-null feature geometry.

This is **local response reduction**, not upstream omission: the documented
`/spatial/intersect` endpoint has no geometry-return flag. No undocumented
`returnGeometry` or `geom_return` parameter is sent. Upstream transfer/compute
and the 5 MB input-response limit still apply before geometry is removed.
The direct S3 `/vector/intersect` endpoint's `geom_return` option is a separate
contract and is not substituted here. Upstream omission requires Analysis API
support before it can be wired into this tool.

Distance responses are documented as attributes under `nearestFeature` without
geometry. The attribute-query documentation does not establish whether geometry
is returned. Neither tool is changed or guaranteed to suppress geometry locally.

Raster distance is not implemented by the API. S3 polygon distance uses the
centroid and ignores the buffer; Esri/WFS distance uses closest approach.
WMS and OGC support must be checked per layer. Capability metadata is returned
without guessing undocumented boolean field names or inferring support solely
from service type. Upstream unsupported-operation/partial-failure responses
remain visible; no-result queries are not determinations of site safety.

Attribute filters support field-to-literal comparisons, `IN`, `LIKE`,
`IS [NOT] NULL`, `AND`/`OR`, and bounded parentheses. Functions, comments,
subqueries, and SQL statements are rejected. `out_fields` accepts `*` or a
comma-separated identifier list. This is validation of an upstream Esri filter,
not permission to execute SQL against a database.

### Security and deployment boundary

Tool callers cannot choose HTTP origins. Origins are operator configuration;
HTTPS/443, disabled redirects/proxy inheritance, response limits, request
deadlines, and connection-time public-IP validation apply to every USGS API
request. DNS answers are validated and the TCP connection uses the validated
IP while TLS verifies the original hostname. The network adapter touches
httpx/httpcore internals and is tested against `uv.lock`; re-test on upgrades.
No request/response bodies, coordinates, or credentials are logged by these
tools. The API may perform costly backend analysis despite read-only intent.

Before remote deployment, configure MCP authentication, per-tool authorization,
rate limiting at the gateway, exact-origin egress allowlisting, and log access
controls. Existing template HTTP transport is not an authorization boundary.
These deployment changes are intentionally not part of this tool-only change.
Do not expose the template HTTP server publicly without those controls.
Live validation requires approved API URLs, credentials if needed, and explicit
network permission. AI-generated changes require human review before production.

---

A ready-to-run starter for building a [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server in Python, plus deployment kits for **IBM Cloud (watsonx Orchestrate)** and **Databricks**.

Built with [FastMCP](https://github.com/jlowin/fastmcp) and [uv](https://docs.astral.sh/uv/). If you have never built an MCP server before, start with **[QUICKSTART.md](QUICKSTART.md)**.

---

## What is an MCP server?

An MCP server exposes **tools** (functions the model can call), **prompts** (reusable conversation starters), and **resources** (data the model can read) to an AI client such as Claude Desktop, Claude Code, or an agent platform like watsonx Orchestrate. You write the tools; the client's model decides when to call them.

This template gives you a working server with one example of each, so you can replace the examples with your own service and deploy.

---

## Repo structure

```
mcp-hackathon-template/
├── README.md                  # This file
├── QUICKSTART.md              # 5-minute clone → run → connect walkthrough
├── main.py                    # Local entry point (uv run python main.py)
├── pyproject.toml             # Package + dependencies (uv)
├── requirements.txt           # Mirror of runtime deps (for buildpack hosts)
├── Dockerfile                 # Container image (streamable-HTTP, port 8080)
├── manifest.yaml              # cloud.gov (Cloud Foundry) deploy
├── server.json                # MCP registry metadata
├── .env.example               # Copy to .env for local dev
├── .github/workflows/ci.yml   # Lint + test on push/PR
├── docs/                      # Vendor-contributed reference materials
├── src/
│   └── example_server/        # ← rename to your service
│       ├── app.py             # Thin entry point: builds FastMCP, picks transport
│       ├── config.py          # Settings from env vars / .env
│       ├── models.py          # Pydantic models & enums for tool params
│       ├── utils.py           # Shared helpers (HTTP client, pagination)
│       ├── routes.py          # HTTP-only routes (/health, /version)
│       ├── tools/             # ONE FILE PER TOOL
│       │   ├── __init__.py    #   register_tools(mcp) aggregator
│       │   └── example_tool.py
│       ├── prompts/
│       │   ├── __init__.py    #   register_prompts(mcp) aggregator
│       │   └── example.py
│       └── resources/
│           ├── __init__.py    #   register_resources(mcp) aggregator
│           └── example.py
├── tests/                     # Import + registration smoke tests
├── eval/                      # Stub → build a Phoenix eval harness (see mcp-eval skill)
└── deploy/
    ├── README.md              # Which deployment kit to use
    ├── ibm/                   # watsonx Orchestrate: 3 kits (see below)
    └── databricks/            # Databricks Apps kit
```

---

## Getting started

### Prerequisites
- [uv](https://docs.astral.sh/uv/) — `pip install uv` or `brew install uv`

### Install and run

```bash
cp .env.example .env
uv sync
uv run python main.py
```

The server starts in **stdio** mode — it talks JSON-RPC over stdin/stdout, which is how local clients (Claude Desktop, Claude Code) launch it. See [QUICKSTART.md](QUICKSTART.md) to connect a client.

### Verify

```bash
uv sync --group dev
uv run pytest tests/ -v      # tests
uv run ruff check .          # lint
```

---

## The one-tool-per-file pattern

Each tool lives in its own file under `src/example_server/tools/` and exposes a `register(mcp)` function. `tools/__init__.py` calls each one from a single `register_tools(mcp)`. This keeps the tool list scannable and lets you add or remove an integration by touching two files.

**Step 1 — create `src/example_server/tools/my_tool.py`:**

```python
from typing import Annotated
from urllib.parse import quote
from fastmcp import FastMCP

from example_server.utils import fetch_json


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name="example_get_thing",
        annotations={
            "title": "Get a thing",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )
    async def get_thing(thing_id: Annotated[str, "The ID to fetch."]) -> dict:
        """One-line summary. Document the data source, its update cadence,
        and the return shape here — the model reads this docstring."""
        safe_id = quote(thing_id, safe="")
        return await fetch_json(f"things/{safe_id}")
```

**Step 2 — wire it up in `tools/__init__.py`:**

```python
from example_server.tools import example_tool, my_tool

def register_tools(mcp) -> None:
    example_tool.register(mcp)
    my_tool.register(mcp)  # ← add this line
```

**Step 3 — add any API key** as a typed field in `config.py` and document the env var in `.env.example`.

Prompts (`prompts/`) and resources (`resources/`) follow the exact same `register(mcp)` + aggregator pattern.

---

## Rename the package

Before publishing your server, rename `example_server` to your service (e.g. `census_mcp`):

1. Rename the folder `src/example_server/` → `src/<your_name>/`.
2. Update `pyproject.toml`: the `[project].name`, `[project.scripts]`, and `[tool.hatch.build.targets.wheel].packages`.
3. Find-and-replace `example_server` across `src/`, `tests/`, `main.py`, `Dockerfile`, and `manifest.yaml`.

---

## Tool design tips (federal data)

- **Return structured data, not prose.** Return dicts/lists with consistent keys and let the model narrate.
- **Document freshness.** Federal datasets lag; state the update frequency and "as-of" date in the docstring.
- **Expose pagination.** Use `PaginationParams` / `paginate()` from `utils.py`, and return `has_more` / `next_offset`.
- **Use explicit timeouts.** `utils.fetch_json` defaults to 30s.
- **Actionable errors.** Return an error dict with a `hint`, not a raw stack trace.
- **Constrain outbound requests.** Keep API origins in operator-controlled code or configuration, pass only validated relative paths to `fetch_json`, and encode path segments. Never pass a tool-supplied URL directly to an HTTP client.
- **Treat redirects and DNS as security boundaries.** Redirects are disabled by default. A server that must fetch caller-supplied URLs needs connection-time IP validation on every hop plus network egress controls; a one-time DNS check is not sufficient.
- **Keep sensitive data out of errors and logs.** Do not expose or log upstream bodies, headers, full URLs, query strings, credentials, stack traces, SSNs, dates of birth, or addresses.

---

## Deploying

Local development uses stdio. To share your server with an agent platform, deploy it and register it. See **[deploy/README.md](deploy/README.md)** for a chooser, then:

- **IBM watsonx Orchestrate** — [deploy/ibm/](deploy/ibm/) (three kits: local stdio toolkit, Code Engine build-from-Git, and prebuilt image).
- **Databricks Apps** — [deploy/databricks/](deploy/databricks/).

Both read the same server code; `app.py` automatically serves HTTP when the platform injects a port.

---

## Partner reference materials

The [`docs/`](docs/) directory contains educational reference materials that
IBM and Databricks may contribute for hackathon participants. Vendor-contributed
materials do not represent the views, positions, or policies of GSA or the
United States Government.

GSA does not endorse any commercial product, service, or enterprise referenced
in these materials. Reference to a commercial product, service, or enterprise
does not constitute or imply endorsement, recommendation, or favoring by GSA or
the United States Government. These materials are provided for educational
purposes only. See [`docs/README.md`](docs/README.md) for the complete notice and
contribution guidance.

---

## Evaluations

Measuring how well an LLM can use your tools is the real test of server quality. This template intentionally does **not** ship an eval harness — see [eval/README.md](eval/README.md) for how to build one with the `mcp-eval` skill.

---

## License

[MIT](LICENSE). See [SECURITY.md](SECURITY.md) for the vulnerability disclosure policy and hackathon security notes.
