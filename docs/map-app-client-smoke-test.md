---
title: Direct-client MCP App smoke test
description: Network-free regular-server Leaflet test separating App delivery from upstream geometry
status: draft
tier: 2
last_updated: "2026-12-16"
---

# Direct-client MCP App smoke test

## Current basemap behavior: default Topo and optional Imagery

USGS Shaded Relief is also available (Topo remains default). Reconnect the server
to load the resource, open a working map, then switch Topo -> Shaded Relief ->
Imagery -> Topo. Verify relief tiles, exact USGS3DEP/EROS credit, loading/success
status, consecutive wheel zooms, vector alignment and toggles. None removes tiles
without removing features. Oceans may be unfilled intentionally; native zoom1–16,
viewer20 overzooms cached detail. September2025 refresh is not elevation capture
date. Same CSP/referrer/timeout/lifecycle safeguards; no raw elevation analysis.
Operator metadata verified configuration, not independent live tile loading.

Tile teardown now removes the layer from Leaflet before clearing its listeners,
preserving internal remove-event cleanup. Reconnect and test Topo -> Imagery ->
Topo with repeated wheel steps; mapZoom and tileZoom should agree below16 after
settling, with renewed loading as needed. No orphaned-layer redraw workaround.
Live acceptance of this teardown-order correction remains pending.

The zoomAnimation=false experiment regressed switching and has been removed.
Reconnect and test Topo -> Imagery once, then one wheel step and wait. Share exact
basemap status plus Basemap diagnostics v1 line before/after that step. Diagnostics
retain only last8 provider/phase/mapZoom/tileZoom/animating events, no coordinates,
URLs or raw tiles. tileZoom reads Leaflet1.9.4 internal state for diagnosis only;
above16 it is expected to remain16 while mapZoom increases. No manual redraw or
new retry logic. This restores pre-experiment animation, not a claimed original fix.

Both basemaps now use Leaflet's default updateWhenZooming=true so tile levels
can update during zoom transitions. This can request tiles during wheel zooming;
native max16, timeout and existing network policy stay unchanged. After reconnect,
test consecutive wheel zooms with Topo and Imagery, waiting after each step; verify
tiles rescale and settle at every step. Above16, enlargement of level16 tiles is
intentional. Report actual observed behavior, not just successful asset loading.

USGS Topo is now selected by default and automatically requests tiles after valid
map rendering. Earlier default-None procedures below are historical; explicitly
choose None for network-free client checks. Server synthetic tool remains network-free,
but its App is no longer network-free by default. No geometry sent to tile provider,
only viewed-area tile coordinates and normal browser network metadata.

Reconnect server to reload HTML. Run synthetic or working real map; confirm Topo
appears without selector action. Switch to USGS Imagery, confirm aerial imagery,
loading/success status and exact USDA/USGS credit. Switch back to Topo and confirm
original contributor credit, then None (vectors remain, tiles removed). Pan/zoom
and toggles must work with both; tile errors/timeout preserve features. Native zoom
caps16; imagery starts at1, viewer to20 overzooms. Attribution/refresh must not be
interpreted as uniform imagery capture date/resolution or unrestricted download.
User-supplied metadata; live agent imagery tiles unverified, user Goose check pending.

This test separates client rendering from catalog query failures. The fixtures are
synthetic, never real catalog results. The regular server now provides
`usgs_spatcat_test_map_rendering`; it makes no upstream requests and uses the same
bundled Leaflet resource as `usgs_spatcat_create_map`.

## Test the regular server in Goose

Use your existing local SpatCat connection pointing at this checkout, not a remote
deployment or an older installed wheel. The normal launch command is:

```sh
uv run --frozen --directory /absolute/path/to/mcp-server-usgs-spatcat python -m spatcat_mcp.app
```

For a command/arguments configuration, command is `uv` (or its absolute path);
arguments are `["run", "--frozen", "--directory", "<absolute-repo>", "python",
"-m", "spatcat_mcp.app"]`. Use `MCP_TRANSPORT=stdio` and leave `PORT` and
`DATABRICKS_APP_PORT` unset. Python dependencies must be available locally;
Node/npm, basemaps, catalog URLs and API credentials are not needed for this tool.

Restart/reconnect the extension and refresh tool discovery. Confirm
`usgs_spatcat_test_map_rendering` is listed, then call it with `{}`. Suggested prompt:

> Call usgs_spatcat_test_map_rendering once with no arguments. Display its actual
> MCP App, not a replacement image or HTML file. Do not search the catalog or call
> any other tools. Report whether the interactive map appeared.

Expected: two synthetic features, zero omitted, a blue polygon with an unfilled
hole, an orange multipart polygon with both pieces, a dashed ROI, and two layer
checkboxes. Test each checkbox, zoom, pan and Fit ROI. Counts/text alone do not
prove rendering; `rendering_confirmed` intentionally remains false in the response.
If the tool is missing, check the connection's checkout/version and restart it.

The synthetic tool includes fixed geometry in both result metadata and
`structuredContent.synthetic_map` for hosts that omit metadata forwarding.
The App accepts that fallback only when both summary and payload explicitly mark
it synthetic; real catalog geometry remains metadata-only. After updating, fully
reconnect Goose so it reloads both tool code and the HTML resource. If rendering
still fails, report the exact status: "Map payload missing from host tool result"
means neither supported payload path arrived; "Invalid map payload received from
host" means a payload arrived but failed validation. Do not share raw protocol
content or credentials.

## Optional older development-only connection

Keep the ordinary SpatCat connection unchanged. In a separate development
connection use absolute paths appropriate to your machine:

```text
command: <repo>/.venv-linux/bin/python
arguments: ["<repo>/tests/map_app_fixture_server.py"]
```

On other platforms use the project's working Python environment instead of
`.venv-linux`. The fixture starts stdio only. Node is needed for automated tests,
not for the fixture server. Use a clear connection name such as
`SpatCat SYNTHETIC App test` and confirm the tool call uses that connection.

Call `usgs_spatcat_create_map` with:

```json
{
  "roi": {"west": -77.06, "south": 38.88, "east": -77.02, "north": 38.92},
  "layer_ids": ["development-polygon-fixture"],
  "title": "SYNTHETIC polygon — client delivery test"
}
```

Expected server result: one returned/displayed feature, zero omitted, `loaded`.
Expected UI: one rectangle inside the ROI, synthetic-layer legend, working toggle,
fit and zoom buttons. Text-only output is not a rendering pass.

## Inspect protocol evidence privately

Record client version and connection type. Using approved client diagnostics,
inspect only these allowlisted protocol facts (never credentials/full environment):

1. `tools/list`: the tool being tested has
   `_meta.ui.resourceUri = "ui://spatcat/map"`.
2. `resources/read`: HTML MIME is `text/html;profile=mcp-app`; resource CSP allows
   only `https://basemap.nationalmap.gov`; connect/frame domains remain empty.
3. App/host handshake: `ui/initialize` and `ui/notifications/initialized` occur.
4. `ui/notifications/tool-result` contains `_meta["spatcat/map"]` with two features
   for the regular test (one for the older development fixture).
5. Polygons are visible; toggling each layer hides it; fit/zoom/pan work.
6. With Basemap None, no external asset/data requests occur. After selecting USGS
   Topo, only the allowlisted USGS tile origin is used.

## USGS Topo basemap acceptance

The viewer is 540px tall (50% larger than the original). The App requests a frame
height of 110% of its content height at initialization, after rendering and after
basemap selection; width, text and controls are unchanged. Goose may cap the
requested frame size. Confirm the taller map and sufficient space for controls,
legend and attribution after reconnecting.

Reconnect the regular server so Goose reloads the new HTML and resource CSP. Call
`usgs_spatcat_test_map_rendering` with `{}` as before, then select **USGS Topo**.
Confirm topographic tiles appear behind the synthetic polygons, the separate
status reports tiles loaded, and full USGS/contributor attribution is visible.
Pan/zoom, toggle polygon layers, and select **None** to remove the basemap while
retaining vectors. Native tile requests are capped at zoom 16; viewer zoom to 20
enlarges cached-scale tiles rather than assuming higher-resolution coverage.

The service metadata was supplied by the user from their local network on
2026-12-14: fused cache, 256px tiles, EPSG:3857, listed LODs 0–23 but advertised
maxScale matching LOD 16. Agent access to National Map hosts was blocked; live
tile/host CSP acceptance remains user-verified, not proven by Node logic tests.
Selecting the basemap sends viewed-area tile coordinates and normal browser
network metadata to USGS. Referrer policy is no-referrer; no credentials or
SpatCat attributes are sent. A 15-second load timeout stops the tile layer;
select None then USGS Topo to explicitly retry. Tile errors may indicate host CSP,
network restrictions, service availability or coverage, not failed polygon data.

If only step 1/2 occurs, check client Apps support and whether resource rendering
is enabled. If handshake occurs but no result metadata arrives, investigate host
forwarding. If metadata arrives but render fails, preserve the sanitized UI error
and investigate the renderer. Do not infer which case occurred from text alone.

If using the optional fixture, remove or disable only that development connection
after testing. A synthetic
pass does not validate catalog geometry, CRS, completeness or geographic placement.
Default Analysis polygon acceptance remains blocked by output CRS/geometry issues.
The explicit verified provider sample below is ready for user host acceptance.
See [work tracking](map-app-work.md).

AI-authored procedure requires human review; no claim that Goose rendering passed.

## First real USACE provider overlay

### USACE office point and mixed map acceptance

Reconnect server/resource, retain system trust, call create_map with:

```json
{
  "roi": {"west": -125, "south": 24, "east": -66, "north": 50},
  "layer_ids": ["754f569e-f9ec-424c-8423-a4b4a97cec2c", "a19ca264-023f-42d9-a73d-eda2997156c1"],
  "geometry_source": "provider",
  "geometry_delivery": "structured_compat",
  "title": "USACE District and Division offices"
}
```

Expected backend District37 and Division8 points, zero omissions; App says features
and shows colored circle markers with independent toggles, safe layer-identity
popups (attributes withheld), details/credit, controls and optional USGS Topo.
This is not guaranteed all-world offices. Structured compatibility coordinate
exposure unchanged. For a mixed regional map use ROI -82,31,-77,36 and layer IDs
Civil Works e4e0f051-bc9a-4755-806a-0c07946668e9 plus District Offices
754f569e-f9ec-424c-8423-a4b4a97cec2c; inspect backend omissions before accepting
rendering. No name/contact fields included or inferred. Report actual App behavior.

### HUC12 source verification (not registered yet)

If the geometry probe reports DESTINATION_DENIED while browser access works, run
only the DNS classification diagnostic:

```sh
uv run --frozen --no-sync python tests/huc12_provider_probe.py --dns-only
```

It resolves only hydro.nationalmap.gov through the local system resolver with
10-second deadline (macOS/Linux SIGALRM), prints unique-address/category counts
and whether existing public-only policy would permit all answers. No HTTP request,
IP output, alternate resolver or policy change. Share final JSON only. Shared
means IPv4 100.64.0.0/10; does not prove VPN/security-agent mechanism. If non-public,
ask IT for approved access path; browser success does not authorize bypass.

Run from the repository with the existing project environment:

```sh
uv run --frozen --no-sync python tests/huc12_provider_probe.py --self-test
uv run --frozen --no-sync python tests/huc12_provider_probe.py
```

This development-only probe has one fixed National Map HUC12 MapServer/6 endpoint,
verified OS TLS/hostname and public-IP-pinned transport. No proxy/credentials/
redirects/retries, 100-second overall deadline, 30-second requests, 100 KB metadata
and 5 MB geometry cap. It first checks polygon/GeoJSON metadata, then count and
explicit inSR/outSR4326 geometry for Albuquerque envelope
-106.651,35.079,-106.649,35.081. At most three matches; larger count stops before
geometry. No generalization/clipping/CRS inference. Existing 100000-position/
500-ring validation applies. Source/service credit presence is recorded, not
raw copyright content; publisher wording still needs verification before registry.

Share only final JSON: metadata capabilities, numeric count/geometry measurements,
explicit CRS and sample_verified. No raw features/attributes/certs. Nonzero exit
means blocked/failed sample, not permission to relax limits. If GeoJSON is not
advertised, stop rather than silently convert complex Esri geometry. No dependency
install, app registry or Goose settings change. Sandbox DNS non-public, local
operator result pending; success does not establish real App rendering.

### Compact layer selector

Checkboxes show layer names only. Civil Works uses the UI label
"USACE Civil Work District Boundary"; catalog/backend name is unchanged.
Regulatory and Military use "USACE Regulatory District Boundary" and
"USACE Military District Boundary" respectively, independent of provider label.
Counts, status, completeness warnings and provider attribution remain visible
in the separate Layer details section below the selector. Reconnect to reload
the resource, confirm compact labels, toggles and preserved details/attribution.

### Raised-budget Southwest rehearsal

Approved map budgets now allow 5,000,000 decoded provider/map bytes, 100,000
positions per feature/layer/whole map and 500 rings per feature (across multipart
geometry). Esri topology segment cap remains 1000; unrelated tool input geometry
stays 10,000 positions. Earlier cohort complexity warnings describe old budgets.
Structured compatibility duplicates payload: roughly 10 MB geometry possible in
combined result, plus envelope overhead; host/context/UI performance still matters.

Rehearse approximate Arizona–New Mexico rectangle with Military catalog
d887b65d-7dff-4a8c-a40d-48257892e495: west=-114.82,south=31.33,east=-103.0,north=37.0,
provider source and explicit structured_compat. Keep system trust. This is not an
exact state union or a guaranteed "every district" query. Verify actual layer
outcomes, omissions and responsiveness; no CRS guessing, clipping or simplification.

### Registered cohort acceptance

Provider mode now supports exact Civil Works, Regulatory and Military IDs in the
[cohort inventory](arcgis-map-cohort.md). Retain system trust, reconnect to refresh
schema, use geometry_source=provider and explicit geometry_delivery=structured_compat
(real-coordinate model/history/log exposure). Test Regulatory alone, then Civil
Works + Regulatory at Charleston using the call below:

```json
{
  "roi": {"west": -79.932, "south": 32.775, "east": -79.930, "north": 32.777},
  "layer_ids": ["e4e0f051-bc9a-4755-806a-0c07946668e9", "7782e817-9b82-4241-a608-305ac78a88e7"],
  "geometry_source": "provider",
  "geometry_delivery": "structured_compat",
  "title": "USACE Civil Works and Regulatory — Charleston selection"
}
```

Expected backend each returned/displayed 1, omitted 0; Regulatory 9884 positions,
Civil Works 7698. Zoom out, verify two colored boundaries, independent toggles,
pan/zoom/Fit ROI, optional Topo and publisher credit. Counts alone not visual pass.

Military single-layer test: substitute layer_ids=["d887b65d-7dff-4a8c-a40d-48257892e495"]
and ROI west=-106.651,south=35.079,east=-106.649,north=35.081. Expected 1 Polygon,
440 positions, zero omitted; zoom out to full boundary. Do not use Military at
Charleston as an already-accepted Military sample: it exceeded the old cap and needs new acceptance. Do not raise limits
or infer CRS when failures occur. Report per-layer statuses and actual App behavior.

### Explicit real-geometry compatibility acceptance

User approved per-call real structured-content delivery after local direct stdio
map metadata was present but Goose App map metadata was absent. Reconnect regular
server to refresh tool schema and HTML. Retain provider system-trust setting. Call:

```json
{
  "roi": {"west": -79.932, "south": 32.775, "east": -79.930, "north": 32.777},
  "layer_ids": ["e4e0f051-bc9a-4755-806a-0c07946668e9"],
  "geometry_source": "provider",
  "geometry_delivery": "structured_compat",
  "title": "Real USACE boundary — explicit compatibility test"
}
```

**Privacy change for this call:** real coordinates are included in structured
content and can enter model context, history and host logs. Arbitrary attributes
remain withheld. Default metadata mode unchanged; do not use compatibility for
data not approved for model exposure. Protocol response duplicates geometry, so
host/token limits may still apply despite unchanged map budgets.

Expected backend: one displayed, zero omitted; text includes STRUCTURED_COMPAT
warning. Expected App: displaying one polygon. Zoom out to full district boundary,
verify layer toggle/pan/zoom/Fit ROI and publisher credit; optional USGS Topo alignment.
Backend counts alone are not a visual pass. If missing/invalid, share exact status
and delivery diagnostic line, not raw structured map. Metadata remains preferred;
invalid metadata must not be silently replaced. Revert by omitting geometry_delivery
or selecting metadata; no global setting changed. Real Goose acceptance unverified.

### Real-result delivery diagnostics

#### Compare local regular-server stdio response

Run from the repository using the same project environment as Goose, retaining
your existing provider system-trust setting. No dependency installs or settings
changes are performed by this probe:

```sh
uv run --frozen --no-sync python tests/provider_delivery_probe.py --self-test
uv run --frozen --no-sync python tests/provider_delivery_probe.py
```

It launches the regular stdio server with the same Python runtime and repository
cwd, calls the fixed Charleston/provider selection once, and inspects the serialized
SDK tool response before FastMCP convenience conversion. It outputs only known
field types/presence and booleans for loaded/UI association; no raw protocol,
geometry, attributes or credentials. Existing .env is loaded normally; inherited
provider trust and certificate-trust env variables are forwarded without printing.
No HTTP listener, proxies, new endpoints or Goose settings edits. Live provider
query has existing bounds and whole probe 110-second deadline. Self-tests offline.

Share only the final JSON (ignore ordinary server startup banners). If
response_map=object, backend_loaded=true and tool_ui_association=true locally,
compare with your App line params.map=absent: the map is present in this direct
server response but lost/not forwarded along the tested Goose App path. This
separate invocation does not capture the exact earlier Goose call; connection/
version differences must be ruled out before claiming a definitive host bug.
If response_map is absent, investigate local server serialization/version first.
Do not put real geometry in structuredContent based on this probe alone.

Provider retrieval succeeded locally, but the App reported missing payload.
After reconnecting the updated resource, repeat the real Charleston/provider
call once. Copy only the App's **Delivery diagnostics v1** line and exact status.
This line contains fixed field locations/types, never keys, values, geometry,
attributes or credentials. No protocol dump or attribute query is requested.

`params.map=object` means the expected metadata slot arrived (not that its contents
are valid). `params._meta=absent` and `params.map=absent` with
`params.structuredContent=object` indicate summary delivery without expected
metadata. `result.map=object` or `toolResult.map=object` identifies a fixed alternate
envelope for investigation only; the App does not reroute real geometry from it.
If all expected fields are absent, report that rather than speculate. Synthetic
fallback is still synthetic-only. No real structured-content fallback authorized.

USACE Pittsburgh District is publisher credit from service metadata, not the
selected polygon's district identity. Backend displayed counts are prepared
features, not proof of pixels. Missing payload must be resolved before renderer
or geographic placement acceptance. Basemap/trust/limits remain unchanged.

### Enable the approved provider-only system trust option

The local trust comparison succeeded in system mode and failed certifi code 20.
Application support now accepts `SPATCAT_PROVIDER_TLS_TRUST=system`; default trust
is unchanged. This is a server configuration setting, not a tool-call argument.

If your server uses this repository's existing local `.env` configuration, add or
update **only** this line yourself, preserving all other content:

```dotenv
SPATCAT_PROVIDER_TLS_TRUST=system
```

Do not copy .env.example over an existing .env or commit the populated file. An
explicit process environment value takes precedence over .env. Alternatively set
the variable in your existing server launch environment; a shell export does not
necessarily propagate into an already-running GUI host. The AI agent has not edited
Goose settings or your .env. Fully reconnect/restart the server to reload settings.

Then repeat the exact Charleston/provider create_map call below once. Expected:
loaded, one displayed polygon, zero omissions. Zoom out to inspect the full district.
Real geometry stays metadata-only. Report sanitized errors if metadata/geometry
fails; system metadata success does not guarantee later stages or App forwarding.

System mode uses verified OS-backed TLS only for provider requests, with unchanged
hostname/public-IP checks, no credentials/proxies/redirects/retries and existing
limits. No certificate imports/global injection or automatic fallback. Unsupported
system trust fails closed. To roll back configuration, remove the override or set
`default` and reconnect; the earlier local certificate failure may then recur.

### HTTPX certifi versus OS trust comparison

After both local curl-cffi modes failed verify_code 20, the user approved this
development-only comparison. Run with the same project Python environment Goose
uses, from the repository directory (dependencies must already be installed):

```sh
uv run --frozen --no-sync python tests/provider_trust_probe.py --self-test
uv run --frozen --no-sync python tests/provider_trust_probe.py
```

Alternatively substitute the absolute path to that environment's Python. Do not
use the curl-cffi-only environment, which lacks the project dependencies. The
locked environment contains httpx and truststore; the probe performs no installs.
If the environment cannot run, stop and report rather than modify Goose settings.

The five self-tests cover verified contexts, fixed URL/no credentials, byte bounds,
redirect rejection and certificate error redaction. The live comparison uses
explicit certifi versus truststore OS-backed contexts (not global injection),
the existing public-IP-pinned backend and exact layer-metadata endpoint only.
TLS >=1.2, hostname verification, no proxies/redirects/retries/tokens, 25-second
per-mode deadline/8-second connect timeout, 100 KB response cap. No polygons.
Share only final JSON. Nonzero exit means at least one mode failed; keep both
mode results. Missing truststore/platform support is reported, never bypassed.

Sandbox 2026-12-14 comparison: certifi failed TLS verification code 19, OS-backed
trust succeeded HTTP 200 with 14,208 bytes of valid metadata. This is evidence
that explicit certifi and system trust differ here; local MacBook must be tested
separately. If system succeeds locally while certifi fails, propose provider-only
opt-in system trust next; no application default or Goose trust changes yet.

### Isolated curl-cffi comparison (not the server adapter)

User approved a development-only TLS experiment after local provider verify_code
20. `tests/provider_tls_probe.py` compares ordinary curl-cffi and fixed Chrome 124
TLS/HTTP2 impersonation, using the same fixed layer-metadata endpoint and packaged
certifi trust for both. It never queries polygons or changes Goose settings.
Certificate/hostname verification stays enabled. All DNS answers must be public;
one address is pinned for both requests while original hostname/SNI remain.
No proxies, redirects, credentials, retries or HTTP/3 UDP. Each response is capped
at 100 KB and 25 seconds; DNS and whole probe have process deadlines. macOS/Linux
only (SIGALRM). Reports numeric status/verification codes, not raw responses/IPs.

Create a separate temporary environment on your machine, not the server's venv:

```sh
uv venv /tmp/spatcat-curl-probe --python python3
uv pip install --python /tmp/spatcat-curl-probe/bin/python --only-binary :all: \
  'curl-cffi==0.17.1' 'cffi==2.1.1' 'certifi==2026.11.20' 'pycparser==3.12'
/tmp/spatcat-curl-probe/bin/python tests/provider_tls_probe.py --self-test
/tmp/spatcat-curl-probe/bin/python tests/provider_tls_probe.py
```

Run from this repository. These install commands download pinned PyPI wheels;
if no compatible wheel/Python is available, stop rather than building source or
changing the server environment. Share only the final JSON report. Nonzero exit
indicates a failed/blocked comparison, not permission to disable TLS. No fingerprint
updates, browser automation, proxies or certificate imports are required.

Sandbox Linux ARM64 observation on 2026-12-14: both modes returned HTTP 200,
verify_code 0 and 14,208 bytes of valid polygon layer metadata. This demonstrates
no impersonation benefit here, not a fix for the local Goose process. If ordinary
and Chrome both succeed locally, the client stack/trust difference is more useful
evidence than impersonation. If only Chrome succeeds, investigate before adopting
a replacement transport; this is still not a geometry/map acceptance test.

PyPI package MIT license and wheel SHA256 were verified for the sandbox; PyPI
reported no vulnerabilities. This is not a comprehensive audit of bundled native
curl/TLS libraries or proof of FIPS validation. Application dependencies, lockfile,
provider adapter and deployment remain unchanged. Human security review and a new
architecture decision/approval are required before any production adoption.

### Connection failure diagnostics

The initial user Goose attempt failed at the provider connection (MAP-20). After
loading the diagnostic revision, repeat the same call below once and report only
the warning's `stage`, `phase` and `cause` codes. No settings change is requested.

User subsequently confirmed TLS_CERTIFICATE_VERIFICATION_FAILED at layer_metadata.
The numeric-diagnostic revision additionally reports `verify_code` when available
as a bounded integer from the underlying certificate-verification exception.
Reconnect to load the revision, repeat the same call once, and share only those
codes. If verify_code is absent, do not infer its value or share raw exception text.
The code is diagnostic evidence, not permission to import certificates or bypass
verification; provider chain and local approved trust must be assessed separately.

- `stage`: layer_metadata, feature_count or geometry (the failed provider GET).
- `phase=request_start`: no response body was opened; this can include DNS, TCP,
  TLS or waiting for response headers, not necessarily TCP alone.
- `phase=response_body`: response streaming had started.
- Specific causes include DNS_FAILED, DESTINATION_DENIED, CONNECTION_REFUSED,
  TLS_CERTIFICATE_VERIFICATION_FAILED, TLS_FAILED, CONNECT_TIMEOUT, READ_TIMEOUT
  and RESPONSE_READ_FAILED. Unknown codes deliberately do not guess the cause.

These codes derive from bounded exception-type chains, never raw exception text.
If the cause is unknown, further operator-side read-only evidence is needed; do
not disable TLS verification, bypass address policy, enable proxies or raise
geometry limits. Certificate trust is a possibility, not a confirmed local cause.
Do not share certificate paths, environment dumps, IPs or credentials.

Reconnect the regular server to refresh the create_map tool schema. Do not change
Goose settings or use the synthetic tool as proof of real delivery. Call:

```json
{
  "roi": {"west": -79.932, "south": 32.775, "east": -79.930, "north": 32.777},
  "layer_ids": ["e4e0f051-bc9a-4755-806a-0c07946668e9"],
  "geometry_source": "provider",
  "title": "Real USACE boundary — Charleston selection"
}
```

Expected backend: loaded, returned/displayed 1, omitted 0, 7,698 positions,
output_crs EPSG:4326, count_page_agreement true. Live geometry response was
284,211 bytes on 2026-12-14; service data may change. Real geometry appears only
in `_meta["spatcat/map"]`, never structuredContent. If host metadata is missing,
record the exact App status; do not add a real-geometry structured fallback.

1. Confirm the actual interactive App, not a substitute image or count summary.
2. Start with Basemap None. Zoom out and pan to inspect the full district boundary
   (approximately W,S,E,N -82.8061,31.9839,-78.5104,35.2156). It extends far beyond
   the tiny ROI, so no boundary may be visible at the initial selection zoom.
3. Toggle the layer off/on; verify pan, zoom and Fit ROI. Fit ROI intentionally
   restores the small selection; it does not fit the full district.
4. Confirm USACE Pittsburgh District credit in plain-text layer status. Count/page
   agreement does not establish transactional completeness or licensing rights.
5. Optionally select USGS Topo and inspect geographic alignment. Only the existing
   basemap resource origin is allowed; no provider data requests originate in UI.
6. Record client version, observed status/controls, visible boundary and any errors
   without raw protocol/attributes/credentials. If geographic placement or metadata
   forwarding fails, stop and report rather than guess CRS or raise limits.

The server sends this public ROI to the fixed services7.arcgis.com source using
verified TLS, public-IP-pinned transport, no credentials/redirects/retries and
bounded responses. No new dependencies or client CSP origins. MAP-20 remains
unaccepted until user-visible real host validation. AI-authored code requires
human review before production.
## AirNow and BIA point providers

Operator confirmed on 2026-12-16 that the AirNow/BIA update worked in the live
MCP client. This is user-observed acceptance, not an agent browser observation
or independent certification of every control, credit, or geographic result.

Operator confirmation on 2026-12-16: both existing USACE District and Division
Office overlays worked in live client testing. This records user-observed
rendering, not independently observed full controls/credit or mixed-map acceptance.

Reconnect the regular server after updating. Call `usgs_spatcat_create_map`:

```json
{
  "roi": {"west": -106.8, "south": 34.9, "east": -106.4, "north": 35.3},
  "layer_ids": [
    "594688a2-5ab4-4141-94b6-57d1656db22d",
    "8662d2f3-8c8e-4a92-9fac-c96d1c220641"
  ],
  "geometry_source": "provider",
  "title": "AirNow monitors and BIA offices — Albuquerque"
}
```

Use the existing approved TLS choice. Metadata-only delivery remains default;
add `"geometry_delivery": "structured_compat"` only with informed consent when
the host does not forward map metadata (real coordinates enter model/history/logs).
Discovery observed 14 AirNow and 2 BIA points on 2026-12-16; current counts may
change. Confirm both layers loaded, returned/displayed counts agree, omitted 0,
and point markers appear. Toggle each independently, pan/zoom, Fit ROI, inspect
object-ID-only popups, and verify EPA/AirNow and BIA credits in Layer details.
No AQI, site names or personal/contact attributes should appear. Do not interpret
office locations as jurisdictions or AirNow data as regulatory/safety findings.

Optionally add Military boundary `d887b65d-7dff-4a8c-a40d-48257892e495` to test
all three hosts in one map; the full boundary extends beyond the ROI. Keep the
five-total-overlay and existing response/geometry limits. Record actual client
results or BLOCKED/failed status; backend success is not App acceptance.
