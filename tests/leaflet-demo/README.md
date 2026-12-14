---
title: Isolated Leaflet renderer test
description: Run a local synthetic polygon viewer without MCP, basemaps, or upstream data
status: draft
tier: 3
---

# Isolated Leaflet renderer test

This is a renderer experiment, not an MCP App or a working catalog integration.
It independently follows the bundled-Leaflet approach of mcp-maps-explorer; no
source from that example is copied. Goose testing is paused.

From this directory:

```bash
npm ci --ignore-scripts --no-fund
npm run check
```

Open `index.html` in your browser. If local-file security prevents scripts from
loading, serve **only this directory**, bound to loopback:

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765`. Stop the server with Ctrl+C after testing.
Do not serve the repository root or expose this test publicly.

Expected display:

- Blue polygon with a clearly unfilled rectangular hole.
- Purple MultiPolygon with two separate pieces.
- Dashed ROI boundary surrounding both synthetic features.
- Working Leaflet zoom/drag controls, Fit ROI, layer checkbox and text-only popup.
- Status says **2 synthetic features loaded**. This reports library construction,
  not independent visual confirmation.

No basemap is intentional; the background is blank. Browser developer tools
should show only local document/script/style requests, no external requests.
Leaflet uses standard geographic projection; this is not a measurement test.

`npm run check` uses a local Leaflet fake for deterministic wiring tests. It is
not a browser acceptance test. Dependencies are pinned/locked; npm installs only
Leaflet, and `--ignore-scripts` disables package lifecycle execution. The installed
Leaflet BSD-2-Clause license is retained under `node_modules/leaflet/LICENSE`.

AI-assisted prototype requires human review. Output CRS, upstream payload limits,
Esri conversion and MCP Apps delivery remain separate unresolved concerns.
