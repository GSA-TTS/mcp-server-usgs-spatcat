---
title: Polygon MCP App work tracking
description: Repository-local tracked increments and blockers while GitHub Issues are disabled
status: draft
tier: 2
last_updated: "2026-12-16"
---

# Polygon MCP App work tracking

## MAP-46 — AirNow and BIA point providers (user live-client acceptance passed)

AI agent scoped-edit mode under operator-approved plan, 2026-12-16. Preserve
existing uncommitted MAP-45 and UI work. Register exact AirNow catalog root/fixed
query sublayer0 and BIA /0, retain geometry/object IDs only; per-provider credit.
Analysis/metadata defaults, public-IP/TLS controls, five-overlay and geometry/byte
limits unchanged. No dependency/CI/client settings changes. New proposed ADR-0019,
cohort/client/README updates and regression tests included. No INDEX.yaml exists.

Operator confirmed both USACE District and Division Offices worked in live client
testing; record rendering acceptance for both, not inferred full controls/credit
or mixed-map acceptance. This supersedes stale pending statements for those points.

| ID | Work | Status | Completion trigger |
| --- | --- | --- | --- |
| MAP-46 | Exact AirNow/BIA provider registration and attribution | Implemented; local checks and user live-client acceptance passed; human review pending | Unit/integration, live pipeline, lint/build/assets checks recorded; operator confirms live MCP client worked |
| MAP-46-CLIENT | AirNow/BIA live MCP client acceptance | User-observed success 2026-12-16 | Operator confirmed update worked; full controls/credit not separately certified |
| MAP-46-MCP | Investigate live stdio versus direct pipeline discrepancy | Open; live stdio verification blocked | Same public sample succeeds through build_map and in-process MCP but stdio fails catalog access; diagnose execution context/config/network without weakening controls, then repeat stdio verification |

Verification environment: shared .venv/.venv-linux interpreter targets absent.
Operator explicitly approved frozen dev dependency installation in temporary
/tmp/opencode/spatcat-layer-verify using installed Python3.14.4. uv sync passed;
hardlink-to-copy warning, no repository dependency changes. Initial tests369 PASS,
Node UI/HTML freshness PASS; Ruff reported two new-test line lengths, corrected
without changing assertions. Existing pytest-asyncio fixture-scope deprecation
warning remains; no checks suppressed. Final verification follows below.

### MAP-46 verification transcript — 2026-12-16

| Command / check | Observed result |
| --- | --- |
| `/tmp/opencode/spatcat-layer-verify/bin/pytest tests -q` | 369 PASS; existing fixture-loop deprecation warning |
| `/tmp/opencode/spatcat-layer-verify/bin/ruff check src tests` | PASS after two new-test formatting fixes |
| `/tmp/opencode/spatcat-layer-verify/bin/ruff format --check src tests` | PASS, 56 files |
| `node tests/map_app_ui.cjs` | PASS, UI bridge/render/controls/teardown |
| `node src/spatcat_mcp/ui/build.cjs --check` | PASS, bundled HTML/license current |
| `uv build --offline --python /tmp/opencode/spatcat-layer-verify/bin/python --out-dir /tmp/opencode/spatcat-layer-dist` | PASS, sdist and wheel |
| `git diff --check` | PASS |
| Actual `mapping.build_map` with public catalog, system provider trust, Albuquerque sample | PASS: AirNow14/14/0, BIA2/2/0 returned/displayed/omitted; both loaded and correct distinct credits |
| Real regular-server stdio, then explicit public API URLs/empty probe credentials | BLOCKED: both fail at catalog access with upstream_unavailable; no geometry stage claimed |
| Verified direct HTTP diagnostics | Catalog and AirNow metadata HTTP200 with default and system trust; no control bypass |
| Live in-process MCP invocation | Final inspection PASS: both loaded14/2 with omitted0, metadata/compatibility equality true; only existing renderer `layer_id` properties retained |

The first in-process check failed an overly restrictive probe assertion allowing
only label properties; subsequent inspection identified existing safe renderer
`layer_id`, not source attribute disclosure. Application/tests were not changed
to hide this finding. In-process success does not resolve subprocess stdio failure.

Probe overrides were process-only; .env unchanged. No raw geometry/contact values
logged. Direct pipeline success is not stdio/App success. Dedicated SAST/SCA/secrets
scanner and remote CI results are not available; local changed-code review verifies
fixed public endpoints, no credential use in provider requests, no new dependency,
and point field exclusion. Human review and actual client validation remain required.

Rollback removes only two registry entries/catalog-identity+credit extension and
their tests/docs, preserving all prior USACE/MAP-45/UI work. No commit/push/deploy;
AI-authored code requires human production review. Functions already exceeding
the playbook size guidance remain a disclosed review concern; no broad refactor.

Operator subsequently confirmed this update worked in the live MCP client and
authorized a commit series for all outstanding demo changes and push. The local
stdio discrepancy remains tracked as harness-specific investigation, not a claim
that the operator's working client failed. AI agent prepares two commits: MAP-45
exact handoff, then MAP-46 independent points/live acceptance. Prior commits and
working artifacts preserved; no force push, merge, or production approval.

## MAP-45 — Exact catalog query-to-map handoff (approved; verification in progress)

2026-12-14: AI agent implementing operator-approved scoped plan. Optional validated
query_geometry selects catalog features independently of viewport; both analysis
and fixed provider paths wired. Source-derived bounded labels/IDs enter compact
matches and safe-text UI lists/popups. Query overlay shares budgets. No dependency,
geocoder, storage, auth/CSP/trust, CI, commit, push or deployment changes. ADR0018
requires human review. Initial pytest:348 passed,1 stale-HTML failure; regeneration
and re-verification required. Node existing UI PASS. Existing asyncio configuration
warning surfaced. Live API/Goose acceptance BLOCKED pending separate approval;
no live district names/completeness claimed.

Verification transcript (2026-12-14, AI agent, scoped-edit mode):

| Command / check | Observed outcome |
| --- | --- |
| `.venv-linux/bin/python -m pytest -q` | 363 tests PASS on final run; existing pytest-asyncio scope deprecation warning |
| `node tests/map_app_ui.cjs` | PASS, including query overlay lifecycle, named list/popups, invalid payload rejection |
| `.venv-linux/bin/ruff check src tests` | All checks passed |
| `.venv-linux/bin/ruff format --check src tests` | 56 files already formatted |
| `node src/spatcat_mcp/ui/build.cjs --check` | Bundled HTML/license current |
| `git diff --check` | PASS, no whitespace errors |
| Python build module / direct hatchling attempts | BLOCKED: modules absent from active environment; no install attempted |
| `uv build --offline --out-dir /tmp/opencode/spatcat-map-handoff-build` | PASS: sdist and wheel built using cached isolated backend |
| Security regression tests | PASS: fixed destinations, credential isolation, CRS/budgets, bounded identity, safe text and origin validation |
| Dedicated secrets/SAST/SCA scanners, remote CI, live source/client checks | NOT RUN; no independent security certification or live pass claimed |

MAP-45 implementation and offline verification complete; live acceptance remains
tracked below. No commit/push/deploy. Review focus: provider display-field semantics,
intersection versus containment, identity exposure, map/summary agreement. Rollback
only this increment and regenerate HTML; preserve previous map/NLDI/basemap work.

MAP-45-LIVE (blocked on network/operator approval): execute exact Boston query
against selected current USACE sources and verify names, point/polygon filter,
counts, query marker, popup/list agreement in Goose. Unblock when operator authorizes
read-only source requests and supplies client acceptance. Automated mocks are not
live evidence. No geocoder or reusable references planned in this increment.

## MAP-44 — Fixed USGS Shaded Relief basemap (approved; verification in progress)

User confirmed "shaded relief works great!" and explicitly requested commit.
Records user-observed relief acceptance, not independent agent browser validation.
AI agent commits only relief increment and documentation, preserving other work.
No push/deployment/Goose settings changes; human production review still required.

User redirected basemap choice from Imagery Topo to Shaded Relief, supplied exact
USGSShadedReliefOnly metadata and approved scoped addition. AI agent added selector/
fixed registry entry, exact plain-text USGS3DEP/EROS GMTED2010 credit, native1–16;
Topo default/Imagery/None, safe removal lifecycle, zoom updates, diagnostics,
timeouts/CSP/geometry/trust unchanged. No new dependencies/hosts or settings edit.
Metadata operator-supplied; agent shared DNS source blocked, live tile loading pending.
Tests cover exact URL/credit/options, success/error/timeout, diagnostics and return
to Topo; docs/ADR0016 and generated HTML included. Not raw elevation or uniform
freshness/resolution claim; oceans intentionally unfilled. Human review required.

MAP-44 verification:308 pytest,Node lifecycle/UI tests,Ruff lint/format57 files,
asset freshness,offline sdist/wheel and git diff --check PASS. Existing pytest-asyncio
warning; dedicated scanners/remote CI not run. Actual Goose relief tile loading/
switching/zoom/credit pending, no live browser pass claimed. No commit/push/deploy
or Goose settings change. Rollback only new relief entry/tests/docs,regenerate HTML,
preserve earlier imagery/switching fixes and all user work.

## Basemap increment user acceptance and commit authorization — 2026-12-14

User confirmed "ok, that fixed it!" after removeLayer-before-off correction and
authorized committing the Imagery work. This is user-observed acceptance of the
switching/zoom fix, not independent agent browser validation. Imagery loading was
previously user-confirmed. Supersedes MAP-43 live-pending status and earlier failed
experiments; animation-disable experiment remains removed. Default Topo, Imagery,
None, exact credit, diagnostics and original geometry/trust/CSP safeguards retained.
AI agent committing only the outstanding basemap increment on feat/catalog-map-app,
with attribution and verification; no push/merge/deployment/Goose settings changes.

Verification for commit: lifecycle-sensitive Node UI tests,308 pytest tests,Ruff
lint/format,generated HTML freshness,offline sdist/wheel and whitespace checks PASS.
Existing pytest-asyncio warning; dedicated security scanners and remote CI not run.
Human production review required; diagnostics read Leaflet1.9.4 internal state only.

## MAP-43 — Preserve Leaflet basemap removal lifecycle (approved)

User approved removeLayer-before-off fix after live mapZoom6/tileZoom5 mismatch.
AI agent reordered only basemap teardown and added lifecycle-sensitive fake tests
that fail if off clears internal cleanup before removal. Switches,timeouts and
resource teardown exercise same path. Preserve Imagery/default Topo,default map
animation,updateWhenZooming=true,native caps,CSP,geometry and all earlier work.
No redraw loops or settings/dependency changes. Client switch-and-wheel acceptance
required; static cleanup defect evidenced, live complete resolution not claimed.

MAP-43 verification: lifecycle-sensitive Node UI,308 pytest,Ruff lint/format57files,
HTML freshness,offline wheel/sdist and git diff --check PASS. Regression checks
switch,timeout and final teardown removal before listener clearing. Existing
pytest-asyncio warning; dedicated scanners/remote CI not run. Actual Goose switch/
wheel alignment pending, no live browser pass fabricated. No commit/push/deploy or
Goose settings edit; human review required. Earlier failed animation experiment
remains removed; uncommitted Imagery work preserved.

## MAP-42 — Targeted animation rollback and zoom diagnostics (approved)

User supplied exact live switch evidence:Imagery loads at mapZoom5/tileZoom5,
then wheel zoomend/moveend shows mapZoom6/tileZoom5,animatingfalse with no new
loading event. This verifies stale tile-grid zoom, not normal native16 overzoom.
Agent inspected bundled Leaflet1.9.4 Layer._layerAdd: registers once('remove')
callback that map.off(events,this). Current stopBasemap calls layer.off() BEFORE
map.removeLayer, removing that internal cleanup listener. Likely orphaned old-layer
map subscriptions after switching; static causal defect evidenced, live fix pending.
Proposed targeted reorder map.removeLayer(layer) before layer.off(), preserving
Leaflet removal lifecycle; lifecycle-sensitive regression needed (old fake did
not model internal remove listener). No speculative redraw/zoom-limit change.
Requires approval, tracking-only update verified diff check; no code change yet.

User approved removing only zoomAnimation=false and its assertion, preserving
Imagery/default Topo/updateWhenZooming=true and earlier work. AI agent added bounded
last8 event history for provider selection/load/error/timeout/stop and map zoomstart/
zoomend/moveend: fixed provider identifier, phase, numeric map/tile zoom and animation
boolean. No coords/URLs/values/raw tile logs; reads Leaflet1.9.4 internal tileZoom/
animation state solely for diagnosis, no mutation/redraw/event retry. Source-map
default animation restored. Node tests cover redaction/event cap/provider phases.
Client asks one switched-basemap wheel step with before/after diagnostics. No network,
trust/CSP/limits/geometry/Goose settings change; live original issue remains open.

Verification:308 pytest,Node UI,Ruff lint/format57files,asset freshness,offline
wheel/sdist and diff checks PASS. Existing pytest-asyncio warning; dedicated scanners/
remote CI not run. Fake tests cannot prove map/tile alignment; user before/after
diagnostic capture needed. No commit/deploy/settings edit. This rollback restores
prior behavior only, not complete fix. All earlier uncommitted imagery work preserved.

## MAP-41 — Disable zoom animation for switched-basemap stale scale (approved)

User reports regression after this experiment: switching to Imagery breaks layer
loading and alignment with feature layer. MAP-41 live acceptance FAILED; earlier
unit/build passes do not establish correct browser lifecycle behavior. Stop further
speculative option changes. Proposed recovery requires approval: remove only
zoomAnimation=false experiment and its assertion, regenerate HTML, then instrument
fixed numeric map zoom/tile zoom and event phase around provider switches with
no URLs/coordinates/raw tile payloads. Preserve earlier imagery/default/update option
work. Actual cause unknown; do not infer provider failure or apply redraw loops.
AI tracking-only update; no application/settings edit or retry at this point.

User approved targeted zoomAnimation=false map option after initial Topo zoom
worked but switching Imagery/Topo left both stale. AI scoped template/generated
HTML, Node assertion and client/tracking edits only. updateWhenZooming=true,
native16/viewer20,provider teardown,timeouts,CSP,geometry and controls unchanged.
Expected tradeoff: immediate zoom steps. No forced redraw/retry or host settings.
Actual switched-basemap wheel fix awaits user acceptance; root cause not asserted.

Verification:308 pytest tests,Node UI,Ruff lint/format(57 files),generated HTML
freshness,offline sdist/wheel build and git diff --check PASS. Existing pytest-asyncio
warning; dedicated scanners/remote CI not run. No independent live browser execution
available; user switch-and-wheel test required. No commit/push/deployment/settings
edits. Rollback single animation option/test/docs,regenerate HTML,preserve prior work.

## MAP-40 — Restore default Leaflet zoom tile updates (approved)

User live result: Topo initially worked, switching to Imagery restored alternating/
stale-scale wheel behavior, switching back left Topo affected too. MAP-40 is a
partial improvement, not a complete live fix. Both-provider switching/zoom acceptance
remains blocked. This implicates shared map/tile transition lifecycle, not proof
of specific Leaflet/host cause. No limits or trust changes warranted.
Proposed next scoped experiment requires approval: disable map zoomAnimation only,
preserve updateWhenZooming=true/native caps and provider teardown; add regressions
and switch/zoom acceptance procedure. Do not claim fake-based tests prove fix.
AI tracking-only update verified git diff --check; no code/settings change.

User reported mouse-wheel tiles remained at previous scale every other zoom,
did not settle with waiting and affected both basemaps. User approved restoring
updateWhenZooming=true. AI agent scoped one shared tile option plus regressions,
generated HTML and docs. Leaflet source uses this flag for tile-level updates
during zoom; plausible contributor, not root-cause proof. Native16/viewer20,
timeouts/CSP/defaults/geometry unchanged. Initial patch failed atomically on docs
anchor, reported/corrected. Live Goose mouse-wheel validation pending; no forced
redraw,manual event handler,dependency or settings change.

MAP-40 verification:308 pytest,Node UI,Ruff lint/format(57 files),asset freshness,
offline wheel/sdist and git diff --check PASS. Tests assert true for both tile
providers; mocked UI checks do not prove actual wheel interaction fixed. Existing
pytest-asyncio warning; dedicated scanners/remote CI not run. User reconnect and
live repeated wheel test required. No commit/push/deploy/Goose settings edit; rollback
single option/tests/docs and regenerate HTML, preserve MAP-39 and earlier work.

## MAP-39 — Imagery and default-on Topo (verified; Goose acceptance pending)

User confirmed Imagery loads, then reported tiles update only on every other zoom.
This establishes local imagery tile loading, not full interaction acceptance.
Current options: maxNativeZoom16/viewer20, updateWhenZooming=false,
updateWhenIdle=true,keepBuffer0. Above16 unchanged native tiles are expected;
below16 alternating updates are not established normal behavior. Need observed
zoom range/button-vs-wheel/loading status before changing settings or raising native
cap. AI tracking-only update, diff check; no speculative UI fix/security change.

User approved fixed USGSImageryOnly basemap and automatic Topo tile requests after
valid map render. Supplied provider metadata confirms fused256px3857 cache,
advertised min/max scales levels1–16 despite listed0–23, exact USDA/USGS credit
June2024.v1.2; varied older capture vintages and Alaska download licensing caveat.
Agent host DNS shared, no live tiles attempted. AI agent scoped edits UI/generated
HTML, tool description, tests/docs/ADR0015. None remains, existing CSP origin only,
no credentials/proxy/caller URL/new dependency or geometry changes. Provider-specific
status/credit, stale event guards, native16/imagerymin1 and existing timeout/controls.
Initial Node/Python verification PASS308 tests; actual Goose imagery/default acceptance
pending. Default client network behavior changed with explicit user consent.

Verification:308 pytest PASS, Ruff lint/format PASS(57 files), HTML freshness,
offline wheel/sdist and git diff --check PASS. Stale-event test initially failed
because handlers captured after teardown; reported/corrected and full suite PASS.
Packaged regular stdio: default Topo/Imagery/exact credit/unchanged one-origin CSP
and synthetic server network_requests=0 PASS. No live agent tiles due shared DNS;
metadata operator-supplied, Goose tiles/default behavior acceptance pending. Existing
pytest-asyncio warning; dedicated scanners/remote CI not run. Tracking patch anchor
mismatch reported and corrected without partial edit. No dependency/CI/Goose settings
changes,commit/push/deploy. Human production review required. Rollback only this
basemap increment and regenerate HTML, preserving earlier work.

## Approved local commit series — 2026-12-14

User approved staging all outstanding map work as three local commits on
feat/catalog-map-app: standalone Leaflet prototype; connected map implementation/
tests/ADRs; diagnostic probes and acceptance documentation. AI assistance disclosed
in each body and Co-authored-by trailer. No push, merge, CI or deployment change.
Prototype committed 9de6ccd; implementation committed 7f67a58. Earlier transcript
"no commit" statements describe their historical increments, not current state.

Pre-commit verification:308 pytest PASS, Ruff lint/format PASS, asset freshness PASS,
offline wheel/sdist PASS, fallback high-confidence credential pattern scan clear.
Dedicated secrets/SAST/SCA tools unavailable; remote CI not run. Review exceptions:
multiple functions >50 lines, tests/test_map_app.py 694 lines, test_map_provider.py
588 lines; human production review still required. First format check caught one
misindented mapping dictionary entry, corrected by Ruff. Staged whitespace checks
then revealed inherited CRLF in embedded Leaflet CSS/license, blocking commit.
Generator now normalizes those line endings; license words preserved. Rebuilt
assets and staged checks/full tests passed. No ignored .env, venv, node_modules or
temporary downloaded packages staged. Existing user work preserved, no history
rewritten. Final post-commit verification recorded in session output.

AI-maintained change record for the user-approved map tool; GitHub Issues are
disabled. Status changes require observed verification, not optimistic claims.

| ID | Work | Status | Completion or unblock trigger |
| --- | --- | --- | --- |
| MAP-1 | Direct-client contract and ADR | Implemented; review pending | SDK metadata and resource tests pass; human reviews proposed ADR-0006 |
| MAP-2 | Bounded retrieval and polygon normalization | Implemented; review pending | Input, geometry, mixed outcome, deadline and payload tests pass; MAP-6 limits Esri coverage |
| MAP-3 | Packaged SVG MCP App and tool wiring | Implemented; review pending | App bridge/UI and eleven-tool registration tests pass; wheel/real stdio resource checks pass |
| MAP-4 | Live direct-client acceptance | Blocked | Operator supplies an Apps-capable client and a known WGS84 polygon response; verify render, controls, CSP, fallback |
| MAP-5 | Gateway integration | Deferred by user | Direct-client acceptance complete and user explicitly authorizes gateway integration; verify resource/meta forwarding and update allowlist |
| MAP-6 | Confirm Analysis API Esri output CRS | Blocked | API team documents output CRS or adds per-response/per-geometry CRS; add verified adapter and regression fixtures |
| MAP-7 | Precise size/omission diagnostics and status/count semantics | Implemented; review pending | Regression tests, full suite and live DC diagnostic checks pass; rendering blockers unchanged |
| MAP-8 | Realistic Esri geometry adapter and size/detail controls | Blocked | MAP-6 output CRS confirmed; user approves bounded adapter/dependencies and verified upstream generalization/pagination contract |
| MAP-9 | Feature-service alias/indexed-layer preflight | Implemented conservative handling; review pending | Alias recognized; indexed layers avoid unsupported sublayer endpoint; unknown type remains unknown |
| MAP-10 | Map suitability discovery and safe fallback samples/extents | Pending approval | Verified per-selection suitability evidence, approved attribute allowlist, and established output CRS for extents |
| MAP-11 | Development-only App fixture and Goose protocol capture | Paused by user | Resume only on user request; existing fixture files preserved |
| MAP-12 | Numeric geometry diagnostics and sanitized layer failures | Implemented; review pending | Measurement/threshold and structured error allowlist regression tests pass |
| MAP-13 | Isolated local Leaflet renderer test | User browser acceptance passed | User confirmed visible polygons, unfilled hole, both multipart pieces, checkbox and all UI controls on 2026-12-14 |
| MAP-14 | Bundle Leaflet in production map resource | Package and stdio verification passed; review pending | Updated wheel delivers bundled HTML outside checkout; MCP host rendering remains separate |
| MAP-15 | Network-free test tool in regular server | User-observed Goose polygon rendering passed | User confirmed polygons appeared after fallback fix; comprehensive controls acceptance not newly reported |
| MAP-16 | Diagnose Goose result payload forwarding | User-observed rendering passed; review pending | User confirmed polygons appeared; exact host forwarding path remains unconfirmed |
| MAP-17 | Basemap before SpatCat overlays | User-observed Goose basemap loaded; review pending | User confirmed "the basemap loaded"; comprehensive controls/attribution acceptance not newly reported |
| MAP-18 | Increase viewer and App frame height | Revised to 110%; Goose sizing check pending | Viewer remains 540px, request 110% content height; user verifies reduced host sizing |
| MAP-19 | Explicit validated USACE provider geometry path | Backend and packaged live stdio verified; review pending | Exact catalog/source checks, output CRS validation, bounded queries and regression/packaging verification passed; human reviews ADR-0010 |
| MAP-20 | First real provider overlay in Goose | User-observed polygon/basemap acceptance passed via explicit compatibility | User confirmed real outline visible and basemap works with system trust/structured_compat; full controls/attribution and independent placement not newly verified |
| MAP-21 | Diagnose local Goose provider connection failure | Diagnostic revision verified; user confirmed TLS certificate verification failure | layer_metadata/request_start/TLS_CERTIFICATE_VERIFICATION_FAILED observed; certificate verification reason and trusted-chain source still require operator evidence |
| MAP-22 | Resolve local provider TLS trust/chain failure | Blocked; operator diagnosis and scoped approval required | Determine verification reason and whether provider chain, local approved CA trust, clock or interception is responsible; apply only approved trust/chain correction, retain verification and repeat MAP-20 |
| MAP-23 | Isolated curl-cffi ordinary/Chrome TLS comparison | Local comparison completed; both modes failed certificate validation | User observed both ordinary/Chrome curl error 60, verify_code 20, status 0 and zero bytes; impersonation did not resolve failure; no production replacement warranted |
| MAP-24 | HTTPX certifi versus OS-backed trust comparison | Local comparison completed; OS trust succeeds | User observed certifi code 20/status 0 versus verified system HTTP 200/valid metadata; supports separately approved provider-only option |
| MAP-25 | Explicit provider-only system trust option | Backend/packaged live stdio verified; human review pending | User enables system setting locally and repeats real Goose acceptance; no automatic settings edits |
| MAP-26 | Real-result metadata delivery to Goose App | Local server map metadata present; App map metadata absent | Rule out checkout/runtime mismatch; host forwarding investigation or explicitly approved alternative required, preserve metadata-only contract |
| MAP-29 | Verified ArcGIS cohort discovery | Three same-provider backend samples verified; two await App support/acceptance | Civil Works Charleston, Regulatory Charleston, Military Albuquerque pass direct queries; independent WBD/BLM hosts non-public in sandbox |
| MAP-30 | Cohort registry/shared ArcGIS adapter | Backend and user-observed Goose rendering passed; human review pending | User corrected earlier report: both combined Charleston and Military Albuquerque worked; comprehensive new-layer controls/credit not separately reported |

### MAP-30 corrected user acceptance — 2026-12-14

User corrected earlier failure report: "update, those actually both worked!"
This confirms user-observed rendering acceptance for combined Civil Works/Regulatory
Charleston and Military Albuquerque prescribed tests. Supersedes earlier local
cohort rendering failure entry without deleting history. No root cause of earlier
report asserted; no code/settings change made to obtain acceptance. Full controls,
attribution and independent placement for these new tests not separately reported.
Three-entry cohort backend and real Goose rendering now verified for specified
samples, not every ROI or independent providers. Explicit structured_compat/system
trust conditions and privacy tradeoff remain. AI agent tracking-only update;
git diff --check verification; human production review required, no commit/deploy.

### MAP-30 failed local cohort rendering acceptance — 2026-12-14

User reported neither combined Civil Works/Regulatory Charleston nor Military
Albuquerque rendered in Goose. No exact App status, delivery diagnostic or backend
outcome supplied yet. This blocks cohort rendering acceptance; historical packaged
stdio passes and original Civil Works visual acceptance do not override failure.
Cause unknown: do not assume geometry, metadata loss, stale resource/schema, host
size limits or upstream failure. Explicit structured_compat was prescribed but
actual call arguments/markers received remain unconfirmed. Request only exact
App status, fixed-field diagnostic line and geometry-free backend outcome for each
call, not raw geometry/protocol. No retry or code/limit/settings change performed.
AI agent tracking-only update; git diff --check verification. MAP-30 remains open.
| MAP-31 | Independent-provider WBD/BLM cohort verification | Blocked by sandbox DNS policy | Operator runs approved local bounded probe or authorized public DNS becomes available; no non-public destination bypass |
| MAP-32 | Raise map budgets consistently | Tests/build/live Southwest backend verified; Goose acceptance pending | 5 MB provider/map,100000 positions per feature/layer/map,500 rings per feature; Southwest partial 5 retained/1 omitted, no every-district claim |
| MAP-33 | Compact layer labels with separate diagnostics | Tests/build verified; Goose visual check pending | Checkbox names only, requested Civil Work label; counts/completeness/credit stay visible in Layer details; human UI check |
| MAP-34 | HUC12 direct-source local verification | Local shared-space DNS confirmed; source blocked under public-only policy | IT confirms mapping/access mechanism and approved route; no destination-policy bypass; geometry unverified |

### MAP-34 local DNS classification — 2026-12-14T17:29:33Z

User reported unique_addresses=1, shared=1, public=0, all other categories zero,
destination_allowed=false. This confirms local system DNS maps the source into
IPv4 shared space 100.64.0.0/10; exact address not exposed. Browser succeeds, but
network mechanism/route and who controls this mapping remain unconfirmed. Existing
public-only backend correctly rejects it. Further code diagnostics are not needed
to explain rejection. IT must confirm approved access mechanism; no disabling VPN/
security controls, alternate resolver, hardcoded outside IP or unreviewed shared
range allowance. A narrowly authorized organizational route would require separate
network/security plan approval, not inference from browser access. HUC12 geometry
still unverified, MAP-35 blocked. AI agent tracking-only update, git diff --check
verification, no application/settings/dependency/network changes.

### MAP-34 approved local probe — 2026-12-14

User approved DNS-only classification after browser succeeds/local destination
denied. AI agent scoped probe/tests/client/tracking edits: --dns-only reports
counts/public-private-shared-reserved-loopback-link-local-multicast categories,
no address values or HTTP. Local system resolver only, 10-second signal deadline,
no proxy/alternate DNS or settings change. Six self-tests PASS; sandbox classification
at 2026-12-14T17:28:23Z: one shared address, no public answers, destination_allowed
false. Local result pending; network mechanism still unconfirmed. Ruff formatted/
fixed import order; no check bypass. Geometry/provider registry remains unchanged.
DNS revision verification: 6 standalone self-tests,305 pytest,Ruff lint/format,
offline sdist/wheel build and git diff --check PASS. Existing pytest-asyncio warning;
dedicated scanners/remote CI not run. Local classification pending, no app/settings/
dependency/CI change or commit/deploy. Human review required.

User approved development-only huc12_provider_probe.py and local instructions;
AI agent scoped edits only new probe/client/tracking. Fixed hydro MapServer/6,
OS verified TLS/hostname, existing PublicNetworkBackend pinning, no credentials/
proxy/redirects/retries. Metadata first with 100 KB cap, bounded count<=3 then
GeoJSON geometry with explicit inSR/outSR4326, 5 MB response and existing 100000
positions/500 rings. 100-second overall/30-second per request deadlines. No Esri
fallback/generalization/CRS inference. Arbitrary attributes discarded; report only
validated metadata fields, credit presence, numeric diagnostics and geometry types.
Actual service attribution wording requires later verification, not claimed done.

Initial lint found long lines before tests ran; reported/formatted; first three
self-tests passed. Added valid/truncated/count-mismatch redaction and redirect
tests. run() exceeds 50-line guideline; flagged for human review, no production
registration. Source remains non-public in sandbox: no live probe attempted here.
Local user execution needed before MAP-35 plan/registry change.

MAP-34 probe verification: 5 standalone self-tests PASS, 305 existing pytest tests
PASS (default trust process), Ruff lint/format PASS (57 files), HTML freshness,
offline sdist/wheel build and git diff --check PASS. Existing pytest-asyncio warning;
dedicated security scanners/remote CI not run. No live source geometry observed
here; local pending, not a fabricated pass. No dependencies/app/settings edits,
commit/push/deploy. Rollback only new probe and its docs additions, preserve earlier
user work. Human review required before production use.
| MAP-35 | HUC12 registered MapServer support | Blocked on MAP-34 and implementation approval | Verified source format/output CRS/budgets then explicit registry/service-type handling and tests, live Goose acceptance |
| MAP-36 | 3DHP National Hydrography source discovery | Sandbox shared-space DNS blocked; catalog confirmed | Approved operator route/public DNS permits service metadata discovery, then polygon sublayer/CRS/budget verification before registry approval |
| MAP-37 | USACE office-point source verification | Backend verified; implementation approval pending | District/Division exact sources,WGS84 count/page/budget evidence obtained; renderer does not yet support points |
| MAP-38 | Registered office points and mixed map rendering | User-observed Goose success; human review pending | User confirmed latest office-point test worked; mixed-map and full controls/credit not separately confirmed |

### MAP-38 user Goose acceptance — 2026-12-14

User reported "ok this worked in goose!" after office-point/mixed-map implementation
and point-only example. Records user-observed Goose success for latest test, not
independent agent browser observation. User did not specify whether optional mixed
demo was also run or separately confirm all toggles/controls/credit; do not infer
those passes. Source/backend and packaged point/mixed tests remain verified above.
No new office attributes, trust/network/geometry changes or broad acceptance claim.
AI agent trivial tracking-only update verified git diff --check; no code/settings
edit,commit,push,deployment. Human production review remains required.

### MAP-38 approved point implementation — 2026-12-14

User approved exact office entries, point/mixed rendering and no new attributes.
AI agent added registered geometry types, WGS84 Point map validation, provider
metadata type checks, circle markers, office labels and feature-neutral status.
Polygon-only normalization function remains for existing callers; map dispatcher
accepts Point. Existing budgets/CRS/trust/delivery/CSP/feature limits unchanged.
Tests update formerly unsupported Point cases to LineString (still unsupported),
add invalid point dimensions/range/types/CRS and mixed circle-marker UI checks.
First patch failed atomically on UI anchor, reported/reapplied. First suite failed
two polygon fixtures for new point entries; updated fixture geometry/metadata to
match verified source contracts, not weaken checks. Docs/cohort/ADR0014 added.

MAP-38 final verification:308 pytest PASS under default and system trust, Ruff
lint/format PASS(57 files), HTML freshness,offline sdist/wheel and diff checks PASS.
Packaged live stdio point map:District37/Division8,zero omissions; mixed regional
map initially polygon4 loaded/office failed, reporting assertion stopped before
warning capture. Reported failure; bounded checkout repeat polygon4/office3 loaded,
zero omissions. Rebuilt final wheel stdio mixed polygon4/office3 loaded,zero omissions,
metadata/compat equality, circle-marker resource and exact CSP PASS. Earlier failure
cause unknown, not suppressed or claimed diagnosed. Temporary extractions cleaned.
Existing TLS env retained for catalog in verification subprocess, no settings edits.

No attributes/contact data exposed,dependencies/CI/network scope changed. Existing
pytest-asyncio warning; dedicated scanners/remote CI not run. Oversized existing
map functions remain human-review concerns; no broad refactor. Local Goose visual
point/mixed acceptance pending. Rollback new point entries/dispatch/UI/tests/docs
and regenerate HTML, preserve earlier work. No commit/push/deploy, human review
required. Analysis preflight remains conservative; provider point path verified.

### MAP-37 read-only office-point verification — 2026-12-14

User requested USACE point sources. AI agent preserved git state and fetched exact
catalog IDs 754f569e-f9ec-424c-8423-a4b4a97cec2c (District Office POINTS,/0) and
a19ca264-023f-42d9-a73d-eda2997156c1 (Division Office POINTS,/1), same approved
services7.arcgis.com USACE FeatureServer. Source identity confirmed, auth false,
metadata geometry esriGeometryPoint, OID OBJECTID, GeoJSON/JSON/PBF, pagination/
ordering true, maxRecordCount1000, hasZ/Mfalse. Layer credit empty; existing
service publisher attribution retained. Verified OS TLS/public-IP backend, no
credentials/proxy/redirects/retries, bounded30-second/100KB discovery requests.

CONUS-like ROI -125,24,-66,50 count and GeoJSON page: District37 features/37 positions/
4673 bytes, Division8/8/1097. Explicit collection EPSG4326, finite2D points within
WGS84 bounds, count/page agree, no error/truncation. Requested OBJECTID only, provider
attributes discarded; no contact/name allowlist authorization inferred. This is
backend source verification, not current App support or complete worldwide inventory.

MAP-38 proposed: register two exact point sources, per-entry geometry-type contract,
map-specific Point validation/diagnostics, bundled Leaflet circle markers with
same layer colors/toggles/safe identity popup, mixed polygon/point support and
feature-neutral status counts. Existing budgets/CRS/defaults/explicit compatibility/
OS trust/CSP unchanged; no marker asset network/dependencies/new attributes. Tests,
cohort/client docs/ADR and live stdio then user Goose acceptance require approval.
Tracking-only update, git diff --check verification; no app/settings/dependency edit.

### MAP-36 operator-supplied service metadata — 2026-12-14

User opened exact 3dhp service in browser and supplied metadata: sublayers
20/30/40 Point,50 Polyline,60 Waterbody Polygon,80 Catchment Polygon,
90 EDH Workunit Area Polygon,92 Elevation Workunit Area Polygon,94 DEM
LimitationArea Polygon. Service advertises Query, JSON/GeoJSON/PBF, maxRecordCount
2500, native102100/latest3857, no fused cache; service-specific publisher credit
USGS TNM/NGTOC with September4,2026 refresh. This is operator evidence, not agent
retrieval or source output CRS confirmation. Description cautions about temporal
changes, critical/site-specific regulatory use and says catchment/derived coverage
is being populated; empty sample must not imply universally absent data.

Recommended first polygon candidate Waterbody60, then Catchment80; coverage layers
90/92/94 describe workunits/limitations, not waterbody/watershed boundaries. Need
per-layer metadata, count/bounded geometry with outSR4326 and explicit output CRS,
geometry budgets and local Python destination evidence before registry addition.
Sandbox shared-space blocker remains; browser metadata does not authorize policy
bypass or establish local Python access. AI agent tracking-only update, diff check;
no source fetch, app/settings/dependency change or automatic alternate endpoint.

### MAP-36 read-only 3DHP check — 2026-12-14T17:43:55Z

User explicitly requested trying 3dhp.nationalmap.gov, authorizing read-only source
discovery on this host under existing verified HTTPS/public-destination constraints.
DNS resolved one shared-space address; not contacted. Catalog re-fetch succeeded:
15269528-3e7c-43ce-ba7a-2ca8f3e031b0, National Hydrography, ESRI_MAP_SERVER,
exact https://3dhp.nationalmap.gov/arcgis/rest/services/usgs_3dhp_all/MapServer,
auth false, VECTOR, default sublayers [20,30,40,50,60,80,90,92,94]. These IDs are
catalog claims only; polygon types/query formats/output CRS unverified. Same
network category blocker as hydro source in sandbox; local classification not
observed. No source API request, policy bypass or registry/app/settings change.
AI agent tracking-only update, git diff --check verification. Operator can inspect
service directory in working browser without proving Python access; sublayer
metadata required before proposing a polygon test.

### MAP-34 local destination-policy rejection — 2026-12-14T17:26:37Z

User reported five probe self-tests PASS; live local HUC12 probe returned
sample_verified=false, stage=layer_metadata, cause=DESTINATION_DENIED,
verify_code=null. Existing backend rejects when any DNS answer is non-public,
reserved or multicast; this establishes local destination-policy rejection before
connection/TLS, not a certificate failure or source geometry defect. Exact DNS
classification/network mechanism unconfirmed. Sandbox earlier resolved non-public
100.64.1.141; do not assume local address is identical. No bypass, alternate IP,
proxy or registry addition authorized. MAP-34/35 remain blocked pending operator
DNS/network evidence and approved public access. AI agent tracking-only update;
git diff --check verification; no code/settings/network changes.

### MAP-34 HUC12 read-only recheck — 2026-12-14T17:20Z

User requested moving forward with HUC12. AI agent inspected git status and preserved
all earlier modified/untracked work. Catalog re-fetch succeeded: ID
7d8f23da-c2a0-4218-982d-2426343dc3ba, name 12-digit HU (Subwatershed),
ESRI_MAP_SERVER, exact hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer,
layerIdentifier 6/defaultSublayers [6], source SRID3857, active public, auth false,
QUERY_FEATURES/SPATIAL_FILTER claimed. Source DNS still 100.64.1.141, non-public;
no provider request attempted or policy bypass. Geometry source remains unverified.

Proposed next step: development-only fixed MapServer/6 local probe, metadata first,
then small Albuquerque envelope -106.651,35.079,-106.649,35.081 count/geometry.
Verified OS TLS/public-IP pinning, no credentials/proxy/redirects/retries, existing
5 MB/100000-position/500-ring budgets; explicit inSR/outSR4326, prefer GeoJSON if
advertised. No CRS guessing or automatic Esri complexity workaround. Sanitized
metadata/query metrics and publisher credit only; attributes discarded. No new
dependencies/app registry entries until observed local evidence and approval.
Tracking-only edit verified git diff --check; MAP-35 sequenced work tracked now.

### MAP-33 approved selector layout — 2026-12-14

User requested same treatment for Regulatory and Military. AI agent applied trivial
reversible follow-up mode within selector scope: fixed compact labels by exact
registered IDs, preserved original names/details and provider attribution. Added
Node label/details regressions; updated expected teardown/fit counts for added
renders. No query/delivery/network/settings change; generated HTML rebuilt.
Follow-up verification: 305 pytest tests, Node UI, Ruff lint/format and generated
freshness PASS; wheel/sdist build rerun after regeneration PASS; git diff --check
PASS. Existing pytest-asyncio warning; dedicated scanners/remote CI not run.
Goose visual refresh pending, no commit/deploy, human review required.

User approved exact Civil Work display label, checkbox names only and separate
visible Layer details for all status/count/completeness/attribution text. AI agent
changed UI template/generated HTML and Node regression checks/client instructions.
Catalog/backend names, popup identity, query/delivery/trust/limits unchanged.
Details use textContent and reset on render; resource height still requests 110%
including new details. Initial Node assertion failed on old teardown count after
two added renders; reported and updated expected count, no behavior bypass.

Verification: Node UI PASS, 305 pytest tests PASS (default trust process), Ruff
lint/format PASS (56 files), generated HTML freshness, offline sdist/wheel build
and git diff --check PASS. Existing pytest-asyncio warning; dedicated scanners/
remote CI not run. No dependencies/network/Goose settings/CI changes. Reconnect
Goose for actual visual acceptance; tests do not establish host layout. Rollback
only selector/details edits and tests/docs, regenerate HTML; preserve earlier work.
No commit/push/deployment; human review required.

### MAP-32 approved budget change — 2026-12-14

User approved decimal 5,000,000 bytes provider response and aggregate map, 100,000
positions per feature/layer/map and 500 rings per feature including multipart.
AI agent added shared map_limits, map-specific Geometry subclass with class-variable
validation limits; unrelated tool input Geometry remains 10,000. GeoJSON ring
diagnostics/enforcement and map-wide position omission added; payload eviction
releases reserved positions. UI mirrors byte/position/ring budgets. Esri topology
segment cap remains 1000; no CRS/security/deadline/feature-count changes.

Initial patch anchor mismatch failed atomically, reported/corrected. Initial suite
failed two old-threshold expectations; updated downstream expectations and added
position boundary/unrelated-input, multipart-ring and aggregate-position tests;
305 pytest PASS. UI tests verify 100000/100001 positions,500/501 rings and >5 MB
rejection. Docs updated, earlier transcripts remain historical; no new dependency.
Structured compatibility can double geometry envelope size, host acceptance pending.

MAP-32 verification: 305 pytest tests PASS under ambient default and system trust;
Ruff lint/format PASS (56 files), HTML freshness, offline sdist/wheel build and
git diff --check PASS. Existing pytest-asyncio warning; dedicated security scanners
and remote CI not run. No dependencies/CI/Goose settings changes. Geometry class
input default remains 10000; map subclass 100000/500 verified. UI checks same
positions/rings/5 MB bounds and invalid-payload handling. Existing size/complexity
concerns in mapping functions grow; human review required, no broad refactor.

Live Southwest Military rectangle W,S,E,N -114.82,31.33,-103.0,37.0 at
2026-12-14T16:54:07Z: provider response 4,607,596 bytes, count/page agree 6,
explicit EPSG:4326, returned 6/retained 5/omitted 1, status partial. Returned
positions 125222; max feature 54840; no feature/ring/CRS omission; one coordinate
budget omission. Retained serialized map 2,733,432 bytes. This is backend rehearsal,
not actual Goose rendering or complete every-district query. No simplification,
clipping, inferred CRS or hidden omission. Local compatibility mode may hit host/
context performance limits. User must reconnect and verify actual App/status.
Rollback map limits/validator/UI mirrors and regressions as one coordinated change,
regenerate HTML; preserve unrelated earlier work. No commit/push/deployment.

### MAP-29 read-only cohort discovery — 2026-12-14T15:23Z

AI agent rechecked git status, preserved all earlier user work and performed only
approved read-only public HTTPS discovery. fort.usgs.gov and services7.arcgis.com
resolved publicly; hydro.nationalmap.gov, hydrowfs.nationalmap.gov and gis.blm.gov
resolved non-public 100.64.x.x and were not contacted. Catalog searches/re-fetches
confirmed five USACE entries; office point layers excluded. Exact catalog source
URLs validated before provider fetch; verified OS TLS, public-IP-pinned backend,
no credentials/proxy/redirects/retries. Geometry requests max 2 MB/30 seconds;
metadata 100 KB. Attributes limited to object ID, never values logged/retained.

Three verified samples on fixed USACE FeatureServer:

| Catalog ID | Sublayer/object ID field | ROI W,S,E,N | Geometry/positions | Response bytes | Status |
| --- | --- | --- | --- | --- | --- |
| e4e0f051-bc9a-4755-806a-0c07946668e9 | 4 / OBJECTID_12 | -79.932,32.775,-79.930,32.777 | Polygon / 7698 | 284211 | Backend reverified; earlier user Goose acceptance passed |
| 7782e817-9b82-4241-a608-305ac78a88e7 | 5 / OBJECTID_1 | -79.932,32.775,-79.930,32.777 | Polygon / 9884 | 315035 | Backend pass; only 116 positions below feature limit; App support pending |
| d887b65d-7dff-4a8c-a40d-48257892e495 | 6 / OBJECTID | -106.651,35.079,-106.649,35.081 | Polygon / 440 | 16389 | Backend pass; App support pending |

All source metadata: esriGeometryPolygon, JSON/geoJSON/PBF, maxRecordCount=1000,
pagination and ordering true, native WKID102100/latest3857, Query capability;
layer copyright empty, previously verified service publisher USACE Pittsburgh
District (not selected district identity). Each count-only query returned 1,
geometry page returned 1, explicit collection EPSG:4326, no service error/truncation
indicators; existing inspect_geometry accepted each, no simplification/clipping.
Reproducible query: where=1=1, envelope geometry above, inSR=4326, intersects,
returnGeometry=true, outSR=4326, outFields=listed OID field, returnZ/M=false,
resultOffset=0, resultRecordCount=3, orderByFields=OID ASC, f=geojson. Count query
same spatial parameters, returnCountOnly=true, f=json. SHA256 Regulatory
c274672ec4c42de9d8192d8dd2df1f57baee565c414a288ec0f1dfe8afe900f4;
Military 773f16f4f9b3c961518ae4f74695999a7a8297cded6ca0cb4f863fe086126de7.

Military Charleston/Savannah returned 16,596-position MultiPolygon; Norfolk 11,243,
all exceed 10,000/feature; no limits raised. Good sample is ROI-dependent. This
cohort exercises three layer records, not independent providers or MapServer.
HUC12 7d8f23da-c2a0-4218-982d-2426343dc3ba, alternate WBD
766a041f-0311-4878-95d8-a7561fbb9e52 and BLM
47b55520-0dbf-4654-bc5c-06d49eed7a39 remain source-unverified here (MAP-31).

Tracking-only edit; git diff --check verification. No application/dependency/CI/
Goose settings changes or claims that current adapter supports new IDs. Proposed
MAP-30 requires plan approval: durable cohort document, exact allowlisted three-entry
registry/shared adapter, object-ID/layer identity parameterization, up to existing
five-layer concurrent map path, regressions, ADR and live/client acceptance. Keep
Analysis default, per-call real compatibility opt-in, OS trust setting and all
existing budgets/controls. No arbitrary catalog URL fetch or premature MapServer
generalization. Human review required; no commit/push/deployment.

### MAP-26 approved presence-only stdio comparison — 2026-12-14T14:53:25Z

User authorized proceeding with local response comparison. AI agent added only
tests/provider_delivery_probe.py plus client/tracking docs. Probe launches regular
server using same Python/runtime cwd; fixed Charleston/provider call once, SDK
serialized result inspected before convenience conversion. Prints known field
types/presence and backend_loaded/UI-association booleans, never values, raw
protocol, attributes/geometry/credentials. Existing .env and explicit TLS trust
choice retained, no Goose settings edits or HTTP listener; bounded existing
provider requests plus 110-second whole-run deadline. No production changes.

Two standalone safety self-tests PASS. Live sandbox using system trust: response_meta
object, response_map object, response_structuredContent object, response_content
array, tool_is_error false, tool_ui_association true, backend_loaded true. Local
user run remains needed. Separate direct invocation does not observe the exact
earlier Goose call; rule out launch/version/config differences before definite host
bug claim. Real-data contract unchanged; no structured geometry fallback authorized.

Presence probe verification: 296 pytest tests PASS with process-only default trust
for deterministic existing fixtures (MAP-27 remains tracked); 2 probe self-tests
PASS; Ruff lint/format PASS (55 files), HTML freshness, offline sdist/wheel build
and git diff --check PASS. Existing pytest-asyncio warning; dedicated scanners/
remote CI not run. Local user presence comparison still pending, no rendering
success claimed. Rollback only this development probe and its doc additions;
preserve all earlier user/application work. No commit/push/deploy/settings edits.
| MAP-27 | Isolate provider tests from operator TLS configuration | Fixed; both ambient modes verified | Autouse provider fixture selects default mocks; system-mode tests explicitly opt in; both full suites pass without escaped provider requests |

### MAP-30 approved cohort implementation — 2026-12-14

User approved exact three-entry registry/shared adapter, cohort document, ADR,
regressions/live/client acceptance; AI agent scoped edits preserve earlier work.
Immutable ProviderEntry/MappingProxyType registry specifies reviewed exact source,
sublayer and object-ID field. Shared requests never derive URL from catalog content;
validate catalog and source metadata against registry, use registered OID ordering.
Tool accepts registered IDs through existing concurrency/budgets, rejects unknown
or sublayer overrides. Analysis/metadata defaults, explicit structured_compat/system
trust and all existing network/geometry controls unchanged. No dependencies added.

Provider test adaptation includes ambient-trust isolation (MAP-27) to prevent mocks
escaping into live I/O; no assertions weakened. Tests parameterize all three IDs,
source identities and OID fields, plus multi-layer compatibility. Initial 302 tests
PASS with ambient system trust. New cohort doc and proposed ADR-0013, README/client
procedures document ROI dependence, near-cap Regulatory and blocked independent
providers. Local new-layer Goose acceptance remains pending.

MAP-30 verification transcript: 302 pytest tests PASS with ambient default and
302 PASS with ambient system; Ruff lint/format PASS (55 Python files), HTML
freshness, offline sdist/wheel build and git diff --check PASS. New docs frontmatter/
related paths validated. No dependency/lock change for this increment. MAP-27 fixed
as part of adapting provider fixtures; assertions unchanged, system-specific tests
still explicit. Existing pytest-asyncio warning; dedicated scanners/remote CI not run.

Rebuilt wheel extracted outside checkout, real regular-server stdio with system
trust and structured_compat: Regulatory Charleston loaded/1 displayed/0 omitted/
9884 positions/315035 provider bytes; Military Albuquerque loaded/1/0/440/16389;
combined Charleston Civil Works and Regulatory both loaded/1/0 each. Structured
payloads respectively 338436,20898,641035 bytes; metadata/wrapper equality verified.
Temporary extraction cleaned; existing TLS trust env retained for unchanged catalog.
No raw geometry logged or limits raised. First two new layers and combined overlay
not yet user-visible Goose accepted. Exact current data/ROI determine limits.

Engineering review: already oversized provider_request/query_provider/create_map
functions grow under scoped parameterization; disclosed for human review, no broad
refactor performed. Source registry is immutable/reviewed, not a dynamic URL fetch
allowlist. Rollback removes new entries and per-entry dispatch/docs/tests while
retaining original Civil Works/trust/compatibility work. No commits/push/deployment/
CI or Goose settings edits; human production review required.
| MAP-28 | Explicit real structured-content compatibility | User-observed real polygon and basemap rendering passed; human review pending | User confirmed outline and basemap; metadata-only limitation remains, comprehensive controls/credit acceptance not newly reported |

### First real Goose overlay acceptance — 2026-12-14

Subsequent user acceptance: layer toggle, pan/zoom, Fit ROI and attribution all
reported working. This completes those user-visible controls/credit checks for
the tested real USACE compatibility path only; does not certify other layers,
metadata-only delivery, district identity or independent geographic accuracy.
AI agent tracking-only update verified with git diff --check; no code/settings edit.

User confirmed "that worked! I can see the outline of the geometry and adding the
baselayer works great" after the documented USACE Charleston/provider call with
explicit structured_compat and local system trust. This is user-observed real
polygon outline plus basemap rendering, not an independent agent browser observation
or scientific geographic-placement validation. Supersedes MAP-20/MAP-28 rendering
blockers only. Full layer-toggle/pan/zoom/Fit ROI, attribution visibility and
district-identity confirmation were not newly reported and are not claimed passed.

Successful path: catalog e4e0f051-bc9a-4755-806a-0c07946668e9, source FeatureServer/4,
ROI W,S,E,N -79.932,32.775,-79.930,32.777, geometry_source=provider,
geometry_delivery=structured_compat, SPATCAT_PROVIDER_TLS_TRUST=system. Backend
previously verified 1 displayed/0 omitted/7,698 positions. Metadata-only remains
default and is still incompatible with observed Goose forwarding (MAP-26); this
acceptance does not establish a metadata-only fix. Explicit real structured geometry
retains approved model-context/history/log exposure; no raw attributes added.

AI agent records acceptance via trivial tracking-only edit; git diff --check PASS.
No application, settings, dependency, trust or network changes. Existing full
verification transcript remains above; no new code verification needed for this
status-only update. Human review/production approval still required; no commit,
push, deployment or CI change. Gateway work remains explicitly deferred by user.

### MAP-28 approved compatibility implementation — 2026-12-14

User explicitly approved per-call structured_compat including real coordinate
availability to model context/history/logs. AI agent added typed geometry_delivery
argument, metadata default unchanged; opt-in versioned map_compat wrapper plus
summary marker and text privacy warning. Same bounded normalized payload copied
into metadata and structured content; arbitrary attributes withheld. App requires
both explicit markers/version and existing validation, prefers metadata, refuses
invalid metadata replacement and keeps synthetic fallback separate. No dependencies,
network/CSP/TLS/limits/Goose settings changes. Proposed ADR-0012 documents tradeoff.

UI tests cover valid/missing/wrong marker/version, synthetic separation, malformed
compatibility and invalid-metadata precedence. Python tests cover opt-in equality,
attribute withholding/privacy warning and retained map budget. Existing default
metadata-only regression remains. Initial 298 pytest tests PASS with process-only
default trust for fixture isolation; Node UI PASS, HTML regenerated. Real Goose
visual acceptance pending; protocol duplication may encounter host/token limits.

MAP-28 verification transcript: 298 pytest tests PASS (process-only default trust,
MAP-27 unchanged); Ruff lint/format PASS (55 files), generated HTML freshness and
git diff --check PASS; offline sdist/wheel build PASS. Rebuilt wheel extracted
outside checkout, regular-server live provider call with system trust and explicit
structured_compat: loaded, displayed 1, omitted 0, 7,698 positions; wrapper map
equals metadata map; structured content 303,259 bytes, metadata 301,466 bytes.
Packaged HTML compatibility code and exact CSP PASS; temporary extraction cleaned.
Existing TLS trust env forwarded only to verification subprocess for catalog.
No raw geometry logged. Dedicated security scanners/remote CI not run; existing
pytest-asyncio warning remains. New tool branch grows already oversized create_map
function; flagged for human review, no broad refactor authorization. Metadata
default privacy tests remain PASS; model exposure only with explicit opt-in.

User next gate: retain local system trust, reconnect and call documented real
structured_compat selection; observe actual polygon (zoom out), controls and credit.
Backend success alone not rendering proof. Rollback removes new argument/wrapper
and real UI fallback/tests/docs, rebuild HTML; preserve synthetic and earlier work.
No commit/push/deployment/CI/Goose settings edits, human production review required.

### MAP-26 local stdio comparison result — 2026-12-14T14:54:20Z

User ran two self-tests PASS and local regular-server stdio probe: response_meta
object, response_map object, response_structuredContent object, response_content
array, tool_is_error false, tool_ui_association true, backend_loaded true. Together
with earlier App params._meta object/params.map absent, this points to missing map
metadata along the Goose forwarding path, assuming same checkout/runtime. Separate
invocations do not capture the exact Goose call; launch/version differences remain
the only unverified comparison prerequisite. Do not claim a specific Goose filter
implementation or exact root cause without host evidence.

Local provider/query normalization and direct stdio metadata delivery succeeded;
real Goose App rendering remains blocked. No additional provider/TLS/CRS/renderer
fix warranted for missing payload. Options require explicit approval: host-side
metadata forwarding investigation/fix, another metadata-capable Apps client, or
a reviewed real-data transport alternative. Never silently extend synthetic
structured fallback to real geometry. AI agent tracking-only update, git diff --check
PASS; no code/data-contract/dependency/Goose setting change or network retry.

### MAP-26 user-observed delivery evidence — 2026-12-14

User reported Delivery diagnostics v1: params=object, params._meta=object,
params.map=absent, params.structuredContent=object, params.content=array;
result/toolResult and their checked fields all absent. Expected top-level envelope
exists, including metadata container, but its spatcat/map field is absent. Fixed
alternate-envelope mismatch is not supported. This establishes missing expected
map metadata at App receipt, not whether server serialization, host filtering,
payload-size handling or another forwarding stage removed it. Earlier packaged
stdio tests established server-side map metadata for this query in sandbox only.
Real App rendering still blocked; no renderer/CRS/attribute investigation needed
to explain this exact message. Synthetic structured fallback remains distinct.

AI agent recorded user evidence via trivial tracking-only edit; git diff --check
PASS. No application/data-contract/Goose settings changes, network retry or raw
protocol capture. Next options require approval: private host-side presence-only
comparison of tools/call response versus App notification to locate loss; or an
explicitly reviewed real-data delivery contract change. Do not silently add real
geometry to structuredContent; preserve original boundary until user authorizes
an alternative with understood model-context/privacy implications.

### MAP-26 approved delivery investigation — 2026-12-14

User approved geometry-free presence diagnostics, UI/tests/resource rebuild and
client/tracking updates. AI agent added fixed-field type/presence line after
accepted host tool-result notification. Inspects params plus result/toolResult
envelopes, expected _meta/map/structuredContent and params.content only; no key
enumeration, values, geometry or raw logging. Alternate locations are diagnostics
only, never rendered. Existing origin/source checks, synthetic-only fallback,
invalid-metadata precedence, real metadata-only contract, CSP, viewer/trust/limits
unchanged. Regenerated bundled HTML; Node tests cover missing/null/array, alternate
envelopes, redaction and unchanged real rejection. Local Goose evidence awaits user.

Verification initially found ambient system trust caused 32 provider-test failures:
default-transport mocks were bypassed and live provider requests occurred. Reported
immediately; no user environment/settings edited or tests weakened. Re-run with
process-only SPATCAT_PROVIDER_TLS_TRUST=default: **296 tests PASS** (including
tests that explicitly select system mode). MAP-27 tracks deterministic isolation
defect separately; not silently claimed fixed. Ruff lint/format PASS (54 files),
Node UI checks PASS, generated HTML freshness and git diff --check PASS. Existing
pytest-asyncio warning remains. No additional live provider/attribute query for
delivery investigation was intentional; first test run's escaped requests recorded.

Offline sdist/wheel build PASS after regeneration. Dedicated security scanners
and remote CI not run; deterministic redaction/host-source tests PASS. No app
data-contract, CI, deployment, dependency or Goose settings change; human review
required. Rollback diagnostic paragraph/function and tests, regenerate HTML, retain
all earlier provider/trust/renderer work. MAP-20 still blocked pending local delivery
evidence, not a claimed rendering success.

### Local provider success, real App delivery failure — 2026-12-14

User reported Goose provider query succeeded for exact USACE Charleston selection:
returned 1, backend displayed 1, omitted 0, count/page agreement true. This confirms
local provider retrieval after trust correction; not actual App rendering. The
App showed exactly "Map payload missing from host tool result. Reconnect the
server and retry the synthetic rendering test." No geometry appeared. MAP-20
remains blocked, now on real metadata delivery (MAP-26), not provider TLS.
MAP-22 local provider connection blocker is resolved for this observed query.

Backend displayed count measures normalized features in server output, not pixels.
Synthetic fallback compatibility success does not prove real metadata forwarding.
Do not silently put real geometry in structuredContent or alter renderer/limits.
Attribution USACE Pittsburgh District is service-level publisher credit, not a
verified district name of selected polygon; no attribute query performed/needed
for missing-payload diagnosis. Publisher credit should not be misread as selection
identity. AI agent tracking-only update; git diff --check verification, no app,
Goose settings, attribute query or trust changes.

### MAP-25 approved implementation — 2026-12-14

User approved explicit provider-only system trust option and scoped dependency/
config/test/docs/ADR changes. AI agent added default|system typed setting, unchanged
default; verified OS SSL context with TLS >=1.2/hostname/peer checks, PublicNetworkBackend
and retries=0 for system provider mode only. No global injection, trust imports,
proxy, redirect, credentials or fallback. Unavailable context fails sanitized.
Catalog/Analysis and metadata-only geometry unchanged; no Goose/.env edits.

Declared already-locked truststore==0.10.5 directly. Offline uv lock initially
failed on broken saved Python; explicit temporary Python retry failed on missing
resolver metadata for Python >=3.15 branch. Reported both failures; no support-range
change/download/upgrade. Added only direct truststore references in lock project's
dependencies/requires-dist; frozen offline sync with temporary Python succeeded.
No package version/hash changes. Proposed ADR-0011 records trust decision and
operator/security review requirements; client/README/.env.example instructions.

MAP-25 verification transcript: frozen offline sync PASS; 296 pytest tests PASS;
Ruff lint/format PASS (54 files); generated HTML freshness and git diff --check
PASS; offline sdist/wheel build PASS. Live checkout with system setting: loaded,
displayed 1, omitted 0, 7,698 positions. Rebuilt wheel extracted outside checkout,
real stdio with system setting: same live counts, metadata-only real geometry,
synthetic fallback equality and exact basemap CSP PASS. Existing TLS trust env
variables passed to verification subprocess for unchanged catalog connection;
no verification disabled/settings edited. Temporary extraction cleaned.

Five new tests cover default transport identity, verified/pinned system transport,
invalid configuration, unsupported trust with no fallback and unchanged Catalog
transport. No package versions/hashes changed; only direct truststore lock refs.
Existing pytest-asyncio scope warning remains. Dedicated security scanners/remote
CI not run. OS-managed trust roots/FIPS status require operator review, not agent
certification. Provider_request/retrieve_layer pre-existing size review concerns
remain; transport helper is scoped and no broad refactor performed.

MAP-20/22 remain blocked on local user acceptance: operator adds only
SPATCAT_PROVIDER_TLS_TRUST=system to existing .env/launch environment, preserving
other settings, reconnects and repeats Charleston/provider call once. Do not
overwrite .env or modify Goose settings automatically. Rollback setting to default
and reconnect; original local trust failure may recur. No commit/push/deploy/CI
edit or production self-approval; all code AI-authored, human review required.

### MAP-24 local result — 2026-12-14T14:42:22Z

User reported certifi TLS_CERTIFICATE_VERIFICATION_FAILED, verify_code=20,
status=0, zero bytes; system-backed verified TLS returned HTTP 200, 14,208 bytes
and valid layer metadata. Same fixed source/public-IP-pinned transport, only trust
context differed. This establishes the local tested runtime succeeds with OS-backed
trust, not the identity of the issuer/intermediates or a polygon/map rendering pass.
MAP-25 proposed as explicit provider-only opt-in; MAP-20 still unaccepted.
AI agent recorded evidence via trivial tracking-only edit, git diff --check PASS.
No application/dependency/Goose setting or trust-store change, retry or deployment.

### MAP-24 approved trust comparison — 2026-12-14T14:41:20Z

User approved development-only trust comparison. AI agent scoped edits to new
tests/provider_trust_probe.py, client instructions and this record. Existing locked
httpx 0.28.1, truststore 0.10.5 and certifi 2026.11.20 used; no dependency install,
application/provider defaults, global injection, trust store or Goose setting edit.
Explicit certifi context versus OS-backed SSLContext with verified peer/hostname,
TLS >=1.2 and existing public-IP-pinned backend; fixed HTTPS/443 layer metadata only.
No proxies/credentials/redirects/retries, 25-second request/8-second connect timeout,
100 KB decoded byte cap. Diagnostics sanitized to numeric codes and categories.

Five self-tests PASS. Live sandbox certifi: TLS_CERTIFICATE_VERIFICATION_FAILED,
verify_code=19, status=0, zero bytes. System: HTTP 200, 14,208 bytes, valid layer
metadata. Probe exit 1 is intentional when either comparison mode fails; reported
as observed differential, not all-modes pass. Local MacBook still needs same probe
using Goose's project Python (not the curl-cffi-only environment). MAP-20/22 stay
blocked. No geometry request or claimed local fix. If OS trust succeeds locally,
provider-only explicit opt-in needs separate plan approval and architecture/security
review; if it fails, operator/IT must diagnose chain/trust, never bypass verification.

MAP-24 verification: 291 pytest tests PASS plus 5 standalone trust probe self-tests
PASS; Ruff lint/format PASS (54 files); generated HTML freshness, offline sdist/wheel
build and git diff --check PASS. Existing pytest-asyncio scope warning and a stdlib
async test slow-task diagnostic observed; no check failures. The live certifi-mode
failure is preserved above, not fabricated as a pass. No dedicated security scanner
or remote CI run; human review required. Probe not registered in production tool
dispatch; rollback removes only this development probe and its docs/tracking.

### MAP-23 local result — 2026-12-14T14:36:43Z

User ran three probe safety self-tests successfully, then reported curl-cffi 0.17.1
ordinary and Chrome124 both failed: curl_error_code=60, status=0, verify_code=20,
response_bytes=0, valid_layer_metadata=false, TLS verification enabled. This
completes the local comparison: Chrome impersonation did not resolve the issuer
chain validation failure. Sandbox passes do not override this local evidence.
No production curl-cffi adoption warranted by results. Browser success remains
consistent with differing trust/intermediate-chain handling, not proof of a
particular missing CA. MAP-20/22 stay blocked.

AI agent recorded user evidence via trivial tracking-only edit, git diff --check
PASS. No app/dependency/trust/Goose settings edits, retry or security bypass.
Recommended next scope, requiring approval: compare provider-only verified HTTPX
using OS-backed trust with current default trust in the local runtime, using
existing locked truststore where platform supported. Do not globally inject trust
or change defaults; explicit opt-in, pinned public destinations and all existing
limits remain. If OS trust cannot build the chain, operator/IT must diagnose the
served/intercepted chain or supply an approved CA bundle; no endpoint cert import.

### MAP-23 approved isolated experiment — 2026-12-14T14:35:19Z

User explicitly approved package/documentation HTTPS downloads, separate temporary
environment, development-only probe and client/tracking docs. AI agent used scoped
edit mode; production app/pyproject/lockfile/environments untouched. PyPI metadata
lists curl-cffi 0.17.1, Python >=3.10, compatible Linux ARM64/macOS wheels and MIT
license. PyPI vulnerabilities list empty; not a comprehensive bundled native
library audit or FIPS validation. Official documentation fetch failed with transport
error; wheel source and PyPI published README used to verify low-level options.
No promotional services, fingerprint-update endpoints or arbitrary URLs accessed.

Sandbox wheel downloaded from PyPI files host with TLS verification, 30-second/
20 MB bounds; SHA256 matched
`e968f45cdd11735b44fff161f2e9ed4b91d1a4b0e195d6de558bc9d6287e788d`.
Wheel license MIT verified. Installed wheel-only into
`/tmp/opencode/spatcat-curl-probe` with cffi 2.1.1, certifi 2026.11.20 and pycparser
3.12 pinned. No source build/lifecycle scripts or global installation.

New tests/provider_tls_probe.py has fixed approved source/443 only, all-public DNS
validation and one pinned address for both modes. Verified TLS peer/hostname,
TLS >=1.2, HTTP/2-over-TLS (no UDP), no proxies/netrc/cookies/redirects/retries.
DNS 10-second and whole-run 60-second deadlines; per request 8-second connect,
25-second total and 100 KB callback/size bounds. Sanitized numeric results only.
Fixed Chrome124 with default browser headers disabled isolates TLS/HTTP2 stack
differences; packaged certifi trust identical in both modes. No geometry fetched.

Three stdlib safety self-tests passed. First live invocation stopped before requests
because Curl lacked context-manager support; reported, corrected with explicit
closing(), then re-run. Observed ordinary and Chrome124: HTTP 200, verify_code=0,
14,208 bytes, valid layer metadata true in both. No evidence impersonation helps
here; cannot establish local Goose resolution. Client instructions give isolated
local wheel-only install/run; user supplies final JSON, not raw metadata/certs.

Decision: experiment only, not selection of a production library/architecture.
Any production adoption needs separate approved ADR and native-library security/
FIPS review, plus preserved destination pinning and all current controls. MAP-20/22
remain blocked; MAP-23 local comparison pending. No commit/push/deploy/CI/settings
change or real geometry fallback.

MAP-23 final verification: 291 existing pytest tests PASS plus 3 standalone probe
safety self-tests PASS; Ruff lint/format PASS (53 files), bundled HTML freshness
PASS, offline sdist/wheel build PASS, git diff --check PASS. Existing pytest-asyncio
scope warning remains; remote CI and dedicated security scanners not run. Probe
is not imported/registered by the server or part of pytest's default collection;
standalone self-tests are its explicit verification command. No new runtime
dependency added. Rollback only the development probe and its documentation/tracking
entry, preserving all earlier application/user work. AI-authored human review
required before production; local comparison and real Goose acceptance unverified.

### MAP-22 user-observed verify_code 20 — 2026-12-14

User repeated the same real USACE provider call and reported layer_metadata,
upstream_unavailable, TLS_CERTIFICATE_VERIFICATION_FAILED, verify_code=20; no
polygons fetched. OpenSSL code 20 is unable to get local issuer certificate.
This narrows the failure to issuer-chain validation, not a renderer, geometry or
CRS defect. Missing runtime CA trust versus incomplete endpoint/interception chain
is still unconfirmed; do not assert an organizational CA is necessarily missing.

AI agent recorded the evidence as a trivial tracking-only edit; git diff --check
PASS. No network retry, certificate import, application/settings edit or bypass.
Proposed next step: operator checks whether verified OS/browser clients reach the
exact source and obtains an approved CA chain from their trusted IT channel if
needed. If approved, add a provider-only explicit CA-bundle configuration that
constructs a verified SSL context and preserves pinned public-IP transport,
hostname verification, no credentials/proxy/redirects and current limits. Tests
and env documentation required; installing/importing trust or changing Goose
settings are separate authorization, never inferred from diagnostic approval.
MAP-20/22 remain blocked pending approved correction and real local acceptance.

### MAP-22 approved numeric diagnosis — 2026-12-14

User approved adding certificate verify_code only, tests and client instructions.
AI agent added bounded eight-link/cycle-safe exception traversal; only exact
integers 0..65535 from SSLCertVerificationError are included in existing warnings.
Missing, boolean, non-integer and out-of-range codes omitted. No raw exception
text, certificate paths or trust-policy changes. Local verify_code still awaits
user observation; remediation remains blocked, no automatic retry/settings edit.

Numeric revision verification: temporary environment `pytest tests/ -q`: **291
passed**, including integer bounds/type rejection, exception cycles, redaction and
verify_code propagation to geometry-free tool warnings. Existing pytest-asyncio
scope warning remains. Ruff lint/format PASS (52 files), generated HTML freshness
PASS, offline uv sdist/wheel build PASS, git diff --check PASS. No dependencies
changed; dedicated security scanners and remote CI not run. This increment changes
diagnostics only; no new live query or local Goose success is claimed. All changes
AI-authored, human review required; no commit/push/deployment/settings edits.

### MAP-21 user-confirmed TLS failure — 2026-12-14

User reported upstream_unavailable at layer_metadata, phase request_start with
TLS_CERTIFICATE_VERIFICATION_FAILED. This establishes certificate verification
failure during initial provider metadata retrieval, before count/geometry queries.
request_start means response body not opened; it does not prove no connection or
request activity, since TLS occurs after connecting. No renderer/geometry diagnosis.

Exact verification reason is unknown. Missing approved CA trust, incomplete remote
chain, expiration/clock problems, hostname mismatch and network interception cannot
be distinguished from this code alone. Do not assume an organizational CA or import
certificates supplied by the failing endpoint. Existing SSL_CERT_FILE/SSL_CERT_DIR
affected sandbox stdio verification but are not proof of local cause; transport
currently uses httpx default verified SSL context with trust_env=False.

AI agent recorded user evidence as a trivial tracking-only edit. Verification:
git diff --check PASS. No application, trust store, environment or Goose settings
change; no automatic retry. MAP-20 stays blocked, MAP-22 tracks remediation.
Next operator evidence should be a numeric certificate verify_code (not raw
exceptions, certificate paths, credentials or environment dumps) from the same
local runtime/network; then propose a narrowly approved correction. Never disable
TLS, hostname checking or destination validation to make the map load.

### MAP-21 approved diagnostic revision — 2026-12-14

User approved scoped edits to map_provider.py, provider tests, client procedure
and this tracking record. AI agent added stage (layer_metadata/feature_count/
geometry), phase (request_start/response_body) and bounded exception-type-chain
cause classification. Raw exception text is never exposed; the sole exact-message
comparison recognizes the existing backend's own destination-policy rejection.
Ambiguous ConnectError stays CONNECT_FAILED_CAUSE_UNKNOWN, not a guessed TLS/TCP
diagnosis. Certificate, TLS, DNS, refusal, connect/read timeout and read-error types
have distinct codes. Codes remain in existing warnings/text summaries; no schema,
credentials, TLS, redirects, retries, network policy, limits or Goose setting change.

Initial verification: 278 tests passed, including stage/phase, cause chains/cycles,
redaction, no retries and geometry-free tool summaries. Ruff lint passed. Existing
pytest-asyncio scope warning remains. A documentation patch anchor mismatch failed
without changing a file and was corrected; no silent retry. Remaining verification
results are recorded below. Local root cause still unconfirmed; MAP-20 blocked.

Final verification transcript for MAP-21:

- Temporary environment `pytest tests/ -q`: **278 passed**; Ruff lint and format
  checks PASS (52 Python files); generated HTML/license freshness PASS;
  `git diff --check` PASS. Documentation frontmatter/related paths validated.
- Offline uv sdist/wheel build PASS, using existing approved temporary environment
  and cache; no dependency changes/downloads needed for this increment.
- Live checkout provider map: loaded, returned/displayed 1, omitted 0, 7,698
  positions at 2026-12-14T14:26:08Z. Rebuilt wheel extracted outside checkout,
  regular-server live stdio: same loaded counts, metadata-only summary PASS.
  Only existing TLS trust variables passed to verification subprocess; certificate
  verification remained enabled. Temporary extraction cleaned automatically.
- Dedicated security scanners and remote CI not run. Regression tests cover
  sanitization/security boundaries; no production self-approval or deployment.
- Engineering note: provider_request now slightly exceeds the 50-line guideline
  after scoped stage/phase diagnostics; existing retrieve_layer concern unchanged.
  A broader refactor was not approved or performed.

MAP-21 diagnostic implementation verified, but local diagnosis/acceptance remains
open: user reconnects regular Goose server and repeats the same call once, reporting
only sanitized stage/phase/cause. No automatic retry or settings change requested.
Rollback this increment by removing only diagnostic helpers/stage annotations and
their tests/docs; preserve the approved provider path and earlier user work.

### MAP-20 user-observed failure — 2026-12-14

User reported the exact USACE catalog ID, Charleston ROI and provider source failed
with `upstream_unavailable: Provider connection unavailable`; no features returned
or displayed. This blocks real Goose acceptance. Earlier sandbox backend/packaged
stdio successes are historical environment-specific evidence, not local acceptance.
AI agent recorded this via a trivial tracking-only edit; no application/settings
change or automatic retry. Verification: `git diff --check`.

Current adapter combines RequestError, NetworkError and OSError into one sanitized
error, so this result does not establish DNS, public-destination rejection, TCP,
TLS or response-read cause, nor which of three provider GETs failed. Catalog
discovery apparently completed given the provider-specific message. Proposed
MAP-21: bounded stage/cause codes without raw exception strings, IPs, attributes,
credentials or certificate paths; regression tests and a local read-only probe
using the same Python runtime/transport. Approval required before application edits.
No TLS disabling, proxy enabling, address-policy relaxation or Goose settings edits.

### MAP-19 implementation verification — 2026-12-14T14:21:53Z

AI agent implemented the user-approved scoped plan: `geometry_source=provider`
supports only the exact USACE catalog entry, without sublayer overrides. Analysis
remains default. New fixed-source adapter validates catalog/source identity, public
IP-pinned TLS transport, layer query metadata, explicit collection EPSG:4326,
count/page agreement and truncation. No tokens, redirects, retries, arbitrary URL
fetch, clipping, simplification or limit increase. Single page capped at 200;
count over cap fails. Each request capped at 30 seconds/2 MB within existing
deadlines. Provider attributes discarded; existing normalization, metadata-only
real result and synthetic fallback unchanged. Provider credit is in existing
plain-text layer warnings. Proposed ADR-0010 and README/client instructions added.

Verification transcript:

- Approved isolated `uv sync --frozen --group dev --python /usr/bin/python3`
  with temporary environment/cache: PASS, locked dependencies only.
- `/tmp/opencode/spatcat-render-verify/bin/pytest tests/ -q`: **262 passed**,
  including provider contract/error paths, token isolation, public-DNS rejection,
  metadata-only MCP delivery and existing stdio/UI regressions. Existing unset
  pytest-asyncio fixture-loop warning remains. Tests do not certify real rendering.
- Same environment `ruff check .`: PASS; `ruff format --check .`: **52 files
  formatted**. Initial long-string/import lint failures and later test indentation
  formatting failure were reported and fixed; full checks rerun successfully.
- `node src/spatcat_mcp/ui/build.cjs --check`: bundled HTML/license current.
  `git diff --check`: PASS. UI assets were not modified.
- Offline `uv build --python /tmp/opencode/spatcat-render-verify/bin/python
  --out-dir /tmp/opencode/spatcat-render-dist` with temporary cache: sdist/wheel PASS.
- Live checkout `build_map` with exact Charleston ROI/provider: loaded, returned 1,
  displayed 1, omitted 0, 7,698 positions, 284,211 provider response bytes,
  301,359 serialized map bytes. Explicit EPSG:4326; count/page agreement true;
  completeness deliberately unknown; no issues.
- Wheel extracted outside checkout, real regular-server stdio tool call: **PASS**,
  same live provider counts/positions/bytes, geometry only in result metadata,
  default Analysis schema, 12 tools, packaged resource and unchanged one-origin
  CSP, synthetic fallback equality. Temporary extraction automatically cleaned.
- First packaged live attempt failed at catalog connection; verification reporting
  script then raised KeyError on absent output_crs. Safe reporting confirmed
  `upstream_unavailable` before provider query. Diagnostic isolated missing TLS
  trust environment in stdio subprocess; passing only existing SSL_CERT_FILE/
  SSL_CERT_DIR to verification subprocess resolved it. TLS verification never
  disabled; no code/Goose settings changed for this diagnostic.
- Security: deterministic provider/geometry/network-boundary regressions PASS.
  Dedicated SAST/SCA/secrets scanners and remote CI not run. No dependencies added.

Engineering review note (§15.2/§13.3): existing `retrieve_layer` exceeds the
50-line guideline and this scoped branch increases it; new adapter functions
stay under the guideline. This is a disclosed review concern, not a broad
refactor authorization. Completeness remains unknown even when count/page agree.
No production self-approval, commit, push, PR, deployment or CI/Goose settings edit.
Rollback of this increment requires removing the new opt-in path and its tests/docs
while preserving all earlier user work; do not reset the working tree.

MAP-20 is now unblocked: user reconnects regular Goose server, calls documented
Charleston/provider selection, zooms out to full boundary, verifies controls and
credit, optionally checks USGS Topo alignment. Metadata forwarding or geographic
placement failures must be reported, not bypassed with real structured fallback.
Human review remains required before production.

### MAP-19 read-only discovery and approval — 2026-12-14

AI agent re-fetched HUC12 `7d8f23da-c2a0-4218-982d-2426343dc3ba` and USACE
`e4e0f051-bc9a-4755-806a-0c07946668e9` catalog metadata successfully. National
Map and BLM source hosts resolved to non-public 100.64.x.x addresses in this
sandbox and were not contacted. USACE's exact services7.arcgis.com source resolved
publicly and was reachable over verified HTTPS/443 with pinned DNS, no credentials,
proxy, redirects or retries. Requests were bounded to 30 seconds and 2 MB for
geometry. A Tulsa query timed out without bytes; not retried.

USACE layer 4 advertises polygon geometry, GeoJSON, pagination, maxRecordCount
1000 and native WKID 102100/latestWKID 3857. Charleston ROI W,S,E,N
`-79.932,32.775,-79.930,32.777`, envelope inSR=4326, intersects, outSR=4326,
outFields=OBJECTID_12, resultOffset=0, resultRecordCount=3, orderByFields=OBJECTID_12
ASC, returnZ/M=false, f=geojson returned one Polygon, one closed ring, 7,698
positions and 284,211 response bytes. Collection explicitly declares EPSG:4326;
count-only query returned 1; no error/truncation indicators. Repeated response
SHA256: `25dbed095c3e4b8cf5022bfabd9c00002b940ee3839c1431fab9ca637d356a22`.
Provider properties were discarded. Empty outFields returned a display field,
so the approved adapter requests only object ID. Service attribution identifies
USACE Pittsburgh District; layer copyrightText is empty. No licensing conclusion.

User approved the scoped plan: one explicit opt-in provider path, Analysis remains
default, existing metadata-only geometry/limits/viewer unchanged, proposed ADR,
regressions and real Goose acceptance procedure. User separately approved locked
development dependency downloads into `/tmp/opencode/spatcat-render-verify` using
a separate temporary cache. No existing virtual environment or lockfile changed.
This is scoped-edit mode; no commit, push, deployment, CI or Goose settings edits.

### MAP-18 size refinement — 2026-12-14

User found the whole App too large and requested 110% instead of 125%. Scoped
low-risk reversible refinement: AI agent changed height multiplier to 1.10,
updated all three Node sizing assertions to 660px for 600px content, regenerated
HTML and updated client procedure. Viewer stays 540px; width/text/controls remain
unchanged. Earlier 125% transcript below is historical, not current behavior.

Verification: temporary environment `pytest tests/ -q`: **217 passed** (existing
pytest-asyncio scope warning); `ruff check .`: PASS; `ruff format --check .`: 50
files formatted; generated asset `build.cjs --check`: current; offline `uv build`:
sdist/wheel PASS; `git diff --check`: PASS. No new dependencies or security/network
changes; dedicated security scanners and remote CI not run. No commit/deployment.

### MAP-17 acceptance and MAP-18 approved sizing — 2026-12-14

User confirmed the basemap loaded in Goose. This is user-observed live tile
acceptance, not independent agent browser observation or proof of every control.
User approved increasing viewer height 50% and requesting 25% more App height
without scaling text/controls. AI agent changed template/generated HTML, Node
regressions and client procedure. Size request uses ceil(content height × 1.25),
unchanged width; sent at initialization, after render and selector changes so
legend/credit are included. Host may cap requests; Goose sizing needs user check.

Verification: `/tmp/opencode/spatcat-render-verify/bin/pytest tests/ -q`: **217
passed**, including exact 540px viewer and 750px request for a 600px test content
height at initialization/render/selector changes. Existing pytest-asyncio warning
remains. Same environment's `ruff check .`: PASS; `ruff format --check .`: 50 files
formatted. `node src/spatcat_mcp/ui/build.cjs` rebuilt HTML; `--check` current.
Offline `uv build` using approved temporary cache/environment: sdist/wheel PASS.
`git diff --check`: PASS. No new dependencies, network destinations, security or
CI changes; dedicated security scanners and remote CI not run. No commit/push or
deployment. AI-authored sizing requires user-visible Goose confirmation.

### MAP-17 implementation and verification — 2026-12-14

User supplied locally retrieved USGSTopo service metadata: single fused cache,
256px tiles, EPSG:3857, copyrightText with contributors and September 4, 2026-v1.2
refresh. LODs 0–23 are listed, but advertised maxScale matches LOD 16. Conservative
native zoom cap 16, viewer max 20; higher zoom enlarges level-16 tiles.

AI agent implemented the approved scope in resource CSP, UI template/generated
HTML, synthetic tool description, UI/Python tests, README/client procedure and
proposed ADR-0009. None remains default; selecting USGS Topo uses only the fixed
HTTPS tile template. Full contributor credit shown, no-referrer, noWrap, zero
extra tile buffer and idle-only updates. Separate loading/error status preserves
vectors; 15-second timeout removes tiles and requires explicit selector retry.
One resource origin allowed; connect/frame lists empty. No proxy, credentials,
catalog queries, dependencies, CI or Goose setting changes.

Verification transcript:

- `/tmp/opencode/spatcat-render-verify/bin/pytest tests/ -q`: **217 passed**;
  expanded Node regressions cover default-off, unsupported selection, exact URL,
  zoom/referrer options, credit visibility, loading/error/success/timeout and
  teardown. Python checks exact CSP and existing result security boundary.
  Existing pytest-asyncio fixture-loop-scope deprecation warning remains.
- Same environment's `ruff check .`: PASS; `ruff format --check .`: 50 files
  already formatted; `git diff --check`: PASS.
- `node src/spatcat_mcp/ui/build.cjs`: rebuilt; `--check`: HTML/license current.
- Offline `uv build` with approved temporary environment/cache: sdist/wheel PASS.
- Built wheel extracted outside checkout, real regular-server stdio: 12 tools,
  two synthetic features, zero server network requests, bundled selector/native
  zoom cap and exact one-origin resource CSP PASS. Temporary extraction cleaned.
- Dedicated SAST/SCA/secrets scanners and remote CI not run. No new dependencies.
- **BLOCKED:** agent live tile requests/browser validation due to National Map
  connectivity. User-provided metadata is operator evidence, not agent retrieval;
  does not prove sample tile loading, redirects or Goose CSP compatibility.

Next acceptance: reconnect Goose, run synthetic tool, choose USGS Topo, observe
actual tiles/status/attribution, pan/zoom and switch to None. Real SpatCat geometry
and CRS blockers unchanged. AI-authored changes require human production review;
no commit, push, PR or deployment performed.

### MAP-17 provider verification blocker — 2026-12-14

User explicitly approved the USGS-basemap plan and documentation/tile endpoint
requests. AI agent fetched the USGS National Map overview and Copyrights and
Credits page successfully. Overview links the National Map services directory;
credit page states USGS-produced information is generally public domain, requests
USGS credit, and cautions that third-party content may have separate rights.
This is not service-specific verification of tile attribution or zoom levels.

`webfetch` of `https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer?f=pjson`
and `https://apps.nationalmap.gov/services/` failed with transport errors.
Reported failure before a bounded alternate-client retry: `curl --fail --silent
--show-error --max-time 30` for the same service metadata URL failed with exit 7,
unable to connect on port 443. TLS verification was not disabled; no alternate
provider, expanded origins, proxy, or tile implementation introduced.

Unblock: operator checks service metadata and a sample tile from their local
network, supplying only service fields (tileInfo including LODs and spatialReference,
copyrightText, singleFusedMapCache). Then implement approved selector, attribution,
loading/failure handling, narrow resource CSP, regression tests and ADR. Actual
Goose tile acceptance remains a separate final gate. Existing synthetic rendering
is unchanged. Tracking-only documentation update; `git diff --check` verification.

### Goose polygon acceptance and next increment — 2026-12-14

User confirmed "the polygons appeared" after MAP-16. This is user-observed actual
Goose rendering, not independent agent browser observation or confirmation of
every control. Supersedes the earlier polygon-rendering failure/retry blockers;
does not confirm which payload path Goose used. Recorded via a trivial scoped
documentation update; verification: `git diff --check`.

User requested actual basemaps next, before SpatCat overlays. MAP-17 is tracked
separately: propose one fixed HTTPS USGS tiled basemap plus a None option, explicit
attribution, narrow host resource CSP allowlist, bounded zoom/loading and visible
tile failure status. Provider endpoint/terms must be verified after network
approval. No caller-supplied tile URLs, keys, proxy, dependencies or catalog queries
proposed. Basemap requests disclose viewport tile coordinates and client network
metadata to the provider. No implementation/network requests yet authorized.

### MAP-16 approved fix verification — 2026-12-14

User approved applying the proposed scoped fix. AI agent added fixed fixture data
to the synthetic tool's `structuredContent.synthetic_map`, retaining `_meta`.
The App prefers metadata and uses fallback only when both structuredContent and
its fixture explicitly mark `synthetic=true`. Invalid metadata is not silently
replaced. Missing and invalid payload statuses are now distinct. Real create_map
contract remains unchanged; no catalog geometry added to structuredContent.
Updated source, generated HTML, UI/Python regression tests and client procedure.

- `/tmp/opencode/spatcat-render-verify/bin/pytest tests/ -q`: **217 passed**,
  including missing/malformed fallback, explicit synthetic gating, metadata
  precedence, real catalog summary separation, and regular-server stdio checks.
  Existing pytest-asyncio fixture-loop-scope deprecation warning remains.
- Same environment's `ruff check .`: PASS; `ruff format --check .`: 50 files
  already formatted. `git diff --check`: PASS.
- `node src/spatcat_mcp/ui/build.cjs`: rebuilt; `--check`: HTML/license current.
- Offline `uv build` using temporary cache/environment: sdist and wheel PASS.
- Updated wheel extracted outside checkout, regular entry point over real stdio:
  synthetic_map equals metadata payload, synthetic flag true, and resource has
  rebuilt fallback/missing-payload diagnostics PASS. Temporary extraction cleaned.
- Security regression checks passed; dedicated SAST/SCA/secrets scanners and remote
  CI not run. No new dependency, host setting, CI, commit, push or deployment.

Goose's exact forwarding behavior remains unconfirmed; this is a compatibility
fix, not a claimed root-cause proof. MAP-15/16 require user-visible retry. Human
review remains required before production.

### Goose acceptance finding — 2026-12-14

User observed the actual App UI with "Invalid or unavailable map payload."
This establishes UI delivery, not polygon rendering. The renderer reads only
`params._meta["spatcat/map"]`; the synthetic tool's structuredContent currently
contains summary counts, not geometry. Missing result metadata forwarding is a
hypothesis, not confirmed host behavior. Existing Node tests explicitly exercise
missing params and produce this same message, while server tests validate the
synthetic payload independently. Proposed MAP-16 scope: distinguish missing from
invalid payloads without logging content; put only fixed synthetic test geometry
in structuredContent as a compatibility path; retain real catalog geometry's
metadata-only contract; add regression tests, rebuild HTML, and repeat Goose test.
No production catalog payload contract change or host modification is authorized.

## Resumed regular-server verification — 2026-12-14T13:48:44Z

AI agent resumed the previously approved MAP-15 scope at the user's request.
Preserved existing work; added regular-entry-point stdio regression coverage in
`tests/test_map_app.py`, updated `README.md` and the Goose smoke-test procedure.
No catalog queries, new dependencies, CI changes, commits, deployment, or edits
to existing virtual environments/Goose settings. Human review remains required.

The saved Linux/macOS environments had missing interpreter targets. Initial
`.venv-linux/bin/pytest tests/ -q` failed with a bad interpreter; system Python
lacked FastMCP. An initial offline build failed because hatchling was not cached.
The user explicitly approved dependency downloads into an isolated temporary
environment. `UV_PROJECT_ENVIRONMENT=/tmp/opencode/spatcat-render-verify
UV_CACHE_DIR=/tmp/opencode/spatcat-uv-cache uv sync --frozen --group dev
--python /usr/bin/python3` succeeded using locked packages and Python 3.14.4.

Verification transcript:

- `/tmp/opencode/spatcat-render-verify/bin/pytest tests/ -q`: **217 passed**;
  existing unset pytest-asyncio fixture-loop-scope deprecation warning remains.
- Same environment's `ruff check .`: all checks passed; `ruff format --check .`:
  50 files already formatted.
- `node src/spatcat_mcp/ui/build.cjs --check`: bundled HTML/license current.
- `node tests/map_app_ui.cjs`: bridge, origin/source checks, safe text, rendering,
  controls and teardown PASS (logic tests, not browser acceptance).
- `node test.cjs` from `tests/leaflet-demo`: PASS. An earlier invocation from
  repository root failed to find `demo.js`; corrected working directory, no edits.
- `UV_CACHE_DIR=/tmp/opencode/spatcat-uv-cache uv build --python
  /tmp/opencode/spatcat-render-verify/bin/python --out-dir
  /tmp/opencode/spatcat-render-dist`: sdist and wheel built successfully.
- Built wheel extracted outside checkout; real stdio regular entry point with
  empty catalog/Analysis URLs: **12 tools**, correct UI association, **2 synthetic
  features**, zero reported network requests, `rendering_confirmed=false`,
  `text/html;profile=mcp-app`, **174,408-byte** HTML and empty network CSP PASS.
  Wheel contains no node_modules. Temporary extraction cleaned automatically.
- `git diff --check`: PASS before and after test/procedure edits.
- Security: deterministic no-API and UI trust-boundary tests passed. No new
  dependency selected; dedicated SAST/SCA/secrets scanners and remote CI not run.

This supersedes MAP-14's earlier disk/cache/package blocker only. MAP-15 awaits
actual interactive rendering in Goose, not another server-count check. Regular
server procedure: [client smoke test](map-app-client-smoke-test.md). MAP-4 and
real catalog CRS/geometry blockers remain unchanged.

## Regular-server synthetic rendering tool — 2026-12-14

User approved adding `usgs_spatcat_test_map_rendering` to the regular server.
No arguments; fixed Polygon-with-hole and MultiPolygon fixtures, explicit synthetic
labels, same ui://spatcat/map resource and result metadata as create_map. No API
calls, credentials, new routes or security changes. Twelve tools now registered;
the prior development-only fixture remains available but is no longer needed for
this test. Human-visible MCP host rendering remains unverified by server counts.

## Production Leaflet resource replacement — 2026-12-14

User approved replacing SVG after the isolated browser test. `map.template.html`
now renders GeoJSON with Leaflet; existing Apps bridge, resource URI and result
metadata remain. Exact Leaflet 1.9.4 JS/CSS/images are embedded by `ui/build.cjs`
into checked-in `map.html`; BSD-2-Clause notice retained. No tiles, CDN, npm runtime,
new HTTP routes or upstream data changes. Popup text is a DOM node. Initial view
is set before vectors, and teardown removes the Leaflet map. npm directories are
excluded from wheel/sdist; no CI pipeline changes. Proposed ADR-0008 records this.

Verification: **215 Python tests passed**; Ruff lint/format (49 files), generated
asset freshness, npm audit (zero known vulnerabilities), and diff whitespace pass.
Offline build failed with `No space left on device` under `/home/agent/.cache/uv`;
its overlay filesystem is 100% full. No cleanup or cache deletion performed.
Updated-wheel packaging and real-stdio wheel retrieval are BLOCKED pending space.
Previous standalone browser acceptance does not certify this MCP resource in a
host. Real catalog CRS/geometry limits remain blocked. No commit/push/deployment.

## Leaflet renderer experiment

User paused Goose smoke testing and authorized the isolated local Leaflet test.
Files live under `tests/leaflet-demo/`; existing Goose fixture and production SVG
App are preserved. Leaflet 1.9.4 is exact-pinned with npm lockfile integrity;
installed with `--ignore-scripts`, no lifecycle code executed. npm audit reported
zero known vulnerabilities in two audited packages (project and Leaflet).
BSD-2-Clause notice verified in installed package. No other dependency added.
No mcp-maps-explorer source copied. See proposed ADR-0007.

Node logic checks pass for Polygon holes, MultiPolygon pieces, fit/toggle, safe
popup nodes and missing-assets errors. No browser executable is available in this
environment, so visible rendering remains unverified. No local server started.
Procedure: [Leaflet test](../tests/leaflet-demo/README.md). This is not a catalog,
MCP App or geographic placement acceptance test; all upstream blockers remain.

Verification: full Python suite **214 passed**; Ruff lint/format (49 files),
offline sdist/wheel build, diff whitespace, npm renderer checks and npm audit
(zero known vulnerabilities) passed. Existing pytest-asyncio warning remains.
Browser acceptance BLOCKED pending user visual test. No commit/push/deployment.

### Browser acceptance update — 2026-12-14

The user confirmed that the blue polygon hole is unfilled, both purple polygon
pieces appear, the visibility checkbox works, and all UI buttons work. Polygons
became visible after reloading with browser caching disabled following the
initial-view ordering fix. This is user-observed browser acceptance of the
synthetic Leaflet prototype, not independent agent observation or proof of MCP
App delivery, real catalog geometry, CRS correctness, or upstream completeness.
This update supersedes the earlier MAP-13 browser-acceptance blocker only.

## Approved direct-client isolation increment

The user approved fixture delivery, one real polygon path investigation,
conservative suitability preflight, and remaining diagnostics. Server fixture
uses the unchanged eleven-tool registration and real create_map/resource wiring
with a local synthetic API adapter. No network calls or production fixture flag.
Procedure: [client smoke test](map-app-client-smoke-test.md).

Live Analysis API sublayer discovery for indexed Civil Works and District Office
FeatureServer layers returned HTTP 400. Do not blindly route the newly recognized
ESRI_FEATURE_SERVICE alias through that unsupported endpoint. Indexed layers
without explicit geometryType remain suitability unknown; known point/line and
raster metadata is rejected before intersection. No classification by layer name.
The actual District Office metadata lacks geometryType, so its empty response may
still occur, now explicitly labeled suitability unknown.

The conventional `/spatcat-analysis/openapi.json` returned HTTP 404. This does not
prove no documentation exists, but supplies no authoritative output CRS contract.
MAP-6/8 remain blocked; no source-SRID fallback, limit increase, remote service
fetch, new adapter dependency, or undocumented generalization parameter added.

Verification: **213 Python tests passed**, including Node UI checks and real stdio
fixture delivery with one displayed synthetic polygon and correct resource MIME.
Ruff lint and formatting passed (49 files). Visible Goose rendering, real catalog
polygon placement, browser CSP/network observation, SCA/secrets scanners and remote
CI remain unverified. No commit, push, PR, publication or deployment performed.

## DC feedback investigation and approved diagnostics increment

Reproduced on 2026-12-08: WBD `766a041f-0311-4878-95d8-a7561fbb9e52`, sublayer
6, ROI (-77.06,38.88,-77.02,38.92) crossed 5,000,000 decoded bytes; observed
5,017,269 before stopping, full size unknown. Civil Works
`e4e0f051-bc9a-4755-806a-0c07946668e9` returned one unmarked Esri polygon with
23,576 positions; Regulatory `7782e817-9b82-4241-a608-305ac78a88e7` returned two
with 28,470 and 26,393 positions for ROI (-77.5,38.6,-76.7,39.2). Missing CRS is
the primary omission; position/Esri segment limits are independent blockers.
No raw attributes retained. These are not confirmed rendering controls.

The user approved diagnostics first: byte lower bounds, exact omission counts,
distinct statuses, and readable fallback counts. No CRS inference, limit increase,
new dependency, generalization, discovery enrichment, or gateway changes approved.
The catalog service-type alias defect (MAP-9) is evidenced in local code and live
metadata, but fixing indexed-service preflight requires its own approved scope.

### MAP-7 verification

- Full Python suite including Node UI checks: **207 passed**. Ruff lint and format
  checks passed (47 files); offline sdist/wheel build and diff whitespace passed.
- Live new-tool DC WBD sublayer 6: failed, returned/omitted counts null, displayed
  zero, `UPSTREAM_RESPONSE_TOO_LARGE`, 5,046,484 decoded bytes observed at stop
  against 5,000,000 limit; full response size unknown. Chunk boundaries change
  the observed lower bound between runs; this is not a change in the limit.
- Live Civil Works: `not_renderable`, returned 1, displayed 0, omitted 1 for
  `MISSING_OUTPUT_CRS`, 23,576 positions; secondary position and Esri segment limits.
- Live Regulatory: `not_renderable`, returned 2, displayed 0, omitted 2 for
  `MISSING_OUTPUT_CRS`, 54,863 total positions; both exceed secondary limits.
- Regression coverage: omission reconciliation, primary-versus-secondary limits,
  unknown counts after byte failure, feature/payload limits and readable fallback.
- No limits raised, dependencies added, CRS guessed or raw attributes exposed.
  Live App rendering, automated SCA/secrets scans and remote CI remain unverified.

## MAP-6 observed evidence

On 2026-12-08 a live `POST /spatial/intersect` for catalog watershed layer
`3126305d-8281-4384-8567-f6501e2f3534`, sublayer 5, with rectangle longitude
-106.651 to -106.649, latitude 35.079 to 35.081 returned one feature. Geometry
contained `rings` without `spatialReference`. Catalog source `srid` was 3857;
returned coordinates appeared geographic. The latter is not CRS confirmation.
V1 omits this geometry with an incomplete status. No raw attributes retained.

## Verification transcript (2026-12-08)

- `.venv-linux/bin/pytest tests/ -q`: **203 passed** (3.15 seconds); includes
  Node UI bridge checks. Existing pytest-asyncio fixture-loop warning remains.
- `.venv-linux/bin/ruff check .`: passed.
- `.venv-linux/bin/ruff format --check .`: 46 files already formatted.
- `git diff --check`: passed.
- `uv build --offline --python .venv-linux/bin/python`: sdist and wheel built.
- Built wheel extracted into an approved temporary directory, started with real
  stdio outside checkout: eleven tools, tool UI association and packaged HTML
  resource retrieval passed. Temporary directory cleaned automatically.
- Live new-tool call for MAP-6 ROI/layer: `incomplete`, zero displayed polygons,
  visible CRS/omission warning and unknown-completeness warning. HTML resource
  retrieved with correct MIME type (9,538 bytes).
- Node UI checks: initialization, source/origin validation (including opaque
  sandbox origin), safe text insertion, polygon paths, zoom, fit, layer toggles,
  invalid payload handling and teardown passed using a local DOM fake.
- Security: deterministic tests verify raw attributes/diagnostics withheld,
  bounded inputs/geometry/output, and no UI network calls or unsafe HTML insertion.
  Automated SCA/secrets scans and remote CI not run; no dependencies added.
- **BLOCKED:** real Apps-capable desktop/browser rendering, browser CSP/network
  observation, and independent geographic placement check (MAP-4). Node DOM tests
  and MCP stdio checks do not prove real host rendering. No gateway changes made.

No commit, push, PR, publication or deployment performed for this increment.
Human review remains required; ADR-0006 is proposed, not approved for production.
