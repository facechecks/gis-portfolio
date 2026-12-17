# CHANGELOG — Madre Landscape Explorer

## 2026-12-17 — project started (scaffold)
- Folder created per new conventions (README.txt/CHANGELOG.md/QA.md at root;
  outputs/, nondeliverables/, scripts/, site/). Structure emulates project 02.
- Plan recorded in fundamental toolbox §5b: PMTiles + MapLibre GL JS, free
  static hosting (GitHub Pages / Cloudflare), popups carry QA findings.
- Inputs identified: project 01 outputs — susceptibility_classes.tif
  (EPSG:32611, 1223x890 @ 30 m, nodata none, ~36.7 x 26.7 km SLO County),
  high_susceptibility_scar.geojson, fs_postfire.tif. P01 did NOT cache its
  overlay vectors (streams/trails) — those must be fetched fresh and cached
  here under outputs/ before any tile build (recipe §4.2 reproducibility rule).

## 2026-12-17 — tile pipeline + app (v0.1 local)
- build_tiles.py: hillshade base + RGBA class tiles z10-13 (126/layer) from P01
  dem_window.tif + susceptibility_classes.tif; class_lookup.png palette for
  in-browser click sampling; lookup_meta.json (raster transform).
- Bugs caught by QA: sin vs sinh in Mercator inverse (tiles 4 deg south);
  degree resolution passed to EPSG:3857 meter transform; polygonize val filter
  (mask yields val 0.0, wiped scar layer).
- Streams layer DROPPED: nationalmap WMS GetMap timeouts, MapServer 0/400,
  Overpass mirrors blocked (QA.md #3). streams_nhd.geojson kept as provenance.
- P01 scar geojson pixel-coords bug found here; user FIXED it in P01
  (coords now valid UTM 11N). Scar layer switched to the fixed P01 scar
  (reprojected WGS84) instead of the cls==0 rebuild (redundant with tiles).
- site/index.html: MapLibre 4.7.1 + proj4 (CDN); layer toggles; click popup
  samples class_lookup.png. Bugs fixed: py divided by northing origin (not the
  -30 m scale); Math.round on cell centers -> one-pixel shift (Math.floor).
- Black void outside extent in headless QA: style background layer ignored by
  swiftshader (canvas opaque). Fix: 768 solid-color filler-ring tiles +
  maxBounds/minZoom clamp (QA.md #7).
- Headless Edge screenshots (nondeliverables/qa_app_view1-5.png): terrain +
  classes align, panels/legend/footer render, view fills viewport. PASS.

## 2026-12-17 (post-sweep fix)
- Filler ring 3 -> 6 tiles after user-reported black margins on ultrawide
  viewports (plus stale cached HTML); ultrawide headless QA corners clean.

## 2026-12-17 — regional basemap context
- index.html: Esri World Hillshade source under base at raster-opacity 0.35 —
  real terrain context beyond the P01 extent (previously void-filler only).
- Headless Edge screenshot QA passed: regional terrain fills viewport outside
  extent; classes/scar remain dominant in color.
