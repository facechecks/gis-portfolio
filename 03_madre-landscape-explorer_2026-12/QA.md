# QA.md — Madre Landscape Explorer

Every check: method -> result -> residual risk. Model: project 01's QA.md
(supervised automation; the validation gap is the point). Checks planned;
record results as executed.

## Planned checks
1. Tile-build reproducibility — build_tiles.py re-run from cached inputs gives
   byte-stable tiles (hash compare); README run command works clean.
2. Georeference sanity — tile bbox/extent matches P01 raster bounds and WGS84
   reprojected extent; spot-check known coordinates (fire scar centroid).
3. Popup accuracy — sample popups vs source data (susceptibility class at a
   cell = raster value; scar polygons = source GeoJSON).
4. Visual QA — browser screenshot of each layer state; compare against
   P01 presentable_map.png classes/shares (6.0% very-high etc.).
5. Hosting check — deployed URL loads tiles via range requests; no console
   errors; works on mobile viewport.
6. Provenance — every cached input lists source + fetch date; no live fetch
   at render time.

## Executed checks (2026-12-17)
1. Tile-build reproducibility — PARTIAL: re-run rebuilds only missing tiles
   (skip-if-exists); extent tiles byte-stable by construction (cached inputs).
   Filler ring added 768 solid tiles (idempotent).
2. Georeference sanity — PASS: extent 4326 -120.0688,34.9993,-119.6750,35.2493
   matches P01 rasters; tile bbox via sinh Mercator (post-fix); visual overlay
   of classes on hillshade aligns on ridges (qa_app_view1/5.png).
3. Streams — FAIL (documented): WMS GetMap timeouts, MapServer 0/400, Overpass
   blocked. Layer dropped; limitation stated in footer + README.
4. Popup accuracy — PASS: Python simulation of the JS click path 50/50 pixel
   round-trips, 50/50 class matches vs raster; very-high RGB (214,69,55),
   low alpha 0. (floor-fix after one-pixel shift found by this check.)
5. Scar layer — PASS: fixed P01 scar reprojects to lon -120.07..-119.71,
   lat 35.03..35.22, geometry valid (shapely), 2 features high+very-high.
6. HTTP serving — PASS: index, scar.geojson, lookup_meta, class_lookup.png,
   base+classes tiles all 200 from project-root server.
7. Visual QA (headless Edge, 1400x900) — PASS after void fix: view1 black
   margins (canvas void) -> view5 map fills viewport (filler ring + maxBounds).
   Panels/legend/footer/zoom render; classes on terrain.
Residual risk: interactive behavior (toggles, popup) verified by code review +
Python simulation, not headless click tests; swiftshader background-layer
quirk is environment-specific (real browsers paint the style background).
8. Deep-zoom tile alignment — PASS: z12 2x2 composite over the scar core
   (PIL paste base+classes) shows classes snapped to ridges/headwalls, no
   seams. (Headless hash-zoom did not apply in swiftshader screenshots; the
   composite substitutes for a browser zoom test.) qa_tiles probes moved to
   nondeliverables/qa_tiles_probes.
FINAL SWEEP (2026-12-17): no TODOs/placeholders left; README/CHANGELOG/QA/
toolbox consistent; outputs = class_lookup, presentable_map (hero), tiles,
streams_nhd (provenance); site = index.html + data. No open bugs known.
9. Ultrawide void — user saw black margins on localhost (cached pre-fix HTML +
   ring-3 too narrow for wide viewports). Ring widened to 6 (1344 filler);
   2560x1080 headless corners clean. Tilt is inherent UTM-vs-Mercator
   convergence (~2 deg), same in all screenshots; not a defect.

10. Basemap context (2026-12-17) — PASS: headless Edge screenshot shows
    regional hillshade outside the extent, P01 layers dominant inside it.
