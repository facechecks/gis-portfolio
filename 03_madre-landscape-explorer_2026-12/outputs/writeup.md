# Madre Landscape Explorer — interactive web GIS writeup

## Why this project
Projects 01–02 delivered static products (rasters, maps, a database). The blind
spot they share: no web, no JavaScript, nothing a non-GIS person can click.
The Landscape Explorer answers that: the post-fire debris-flow susceptibility
analysis from P01, rebuilt as an interactive web map — layer toggles, click
popups, terrain underclasses — running entirely in the browser on free static
hosting. No tile server, no backend, no account; the JS/web/deployment signal
is the point, and the analysis is reused, not repeated.

## Question
Can P01's raster and vector outputs be delivered as a pannable/zoomable web map
(z10–13, popups that read susceptibility classes in-browser), built only from
free tools and cached inputs, deployable to static hosting without a tile server?

## Inputs (cached from P01 — reproducibility rule §4.2)
- `dem_window.tif` — 30 m UTM 11N hillshade source.
- `susceptibility_classes.tif` — EPSG:32611, 1223x890 @ 30 m, ~36.7 x 26.7 km.
- `high_susceptibility_scar.geojson` — P01 high+very-high classes (the pixel-coords
  bug found here was fixed upstream in P01 by the user).
- Fetch attempt for streams (`streams_nhd.geojson`) kept as provenance only.

## Method
- `scripts/build_tiles.py` renders two tile layers from cached inputs only:
  hillshade base + RGBA susceptibility classes, z10–13 (126 extent tiles/layer,
  plus filler-ring tiles), via sinh Mercator with EPSG:3857 meter transforms.
- Click lookup: full-res palette PNG (`class_lookup.png`, values -> colors, low
  class transparent) + `lookup_meta.json` (raster transform) — the browser reads
  the class under the cursor with no server round-trip.
- `site/index.html`: MapLibre GL JS 4.7.1 + proj4 from CDN, no build step;
  layer toggles, legend, provenance footer; scar layer reprojected UTM 11N -> WGS84.
- Serve: any static file server (`python -m http.server` locally; GitHub Pages /
  Cloudflare for deploy — deploy + repo strategy currently HOLD).

## How it was built (the part that mattered)
Every defect was caught by a check, not luck:
- **sin vs sinh** in the Mercator inverse put tiles ~4 deg south (QA georeference).
- **Degrees passed to a meter-space transform** — unit mismatch in the tile math.
- **Polyvalue filter bug** — mask polygonization yielded value 0.0 and wiped the
  scar layer; caught by the scar-extent check.
- **Popup path off by one pixel** — `Math.round` on cell centers vs `Math.floor`,
  plus python dividing by northing origin instead of the -30 m scale; caught by
  50/50 pixel round-trip simulation (QA #4).
- **Black void outside the extent** — headless swiftshader ignores style
  background; fixed with solid filler-ring tiles + maxBounds/minZoom clamp, then
  ring widened 3 -> 6 (1344 tiles) after a user-reported ultrawide black margin.
- **Streams layer dropped, honestly** — nationalmap WMS timeouts, MapServer 0/400,
  Overpass blocked. Limitation stated in footer + README rather than faked.

## QA (9 checks, QA.md)
Reproducibility (partial — skip-if-exists rebuild), georeference PASS, streams
FAIL-documented, popup accuracy PASS (50/50), scar layer PASS, HTTP 200 sweep
PASS, headless visual QA PASS, z12 deep-zoom composite alignment PASS, ultrawide
void fix PASS. Residual risk: interactive behavior verified by code review +
Python simulation, not headless click tests.

## Status
v0.1 LOCAL COMPLETE (2026-12-17): app live locally, visual QA passed. Deploy to
static hosting and GitHub repo remain (strategy HOLD).
