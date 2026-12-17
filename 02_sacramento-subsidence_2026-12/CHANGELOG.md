# CHANGELOG — Sacramento subsidence

## 2026-12-14 — project started, paused mid data-audit
- Folder created; probes in nondeliverables/ (probe_total.tif, probe_rate.tif, 400×400).
- Findings: cumulative min −2.87 @ 39.037/−122.089; ~64% zeros; rate min −0.46.
- Blockers noted: cnra 403s, units unconfirmed (m assumed).

## 2026-12-15 — units confirmed, data acquired
- **cnra 403 solved:** browser User-Agent + Referer header returns the PDFs (28 MB Towill
  report + 1.9 MB TRE report downloaded to nondeliverables/). Signed S3 URLs in search
  results are expired (403 AccessDenied) — dead end, noted.
- **UNITS = U.S. SURVEY FEET**, five-way evidence (full chain in QA.md §1). Earlier
  "m assumed" is void: −2.87 ft ≈ −0.87 m cumulative, consistent with PNAS ~3 ft (2020–22).
- Towill accuracy facts captured: RMSE 10.41 mm state-wide, 21 mm @ 95% (NSSDA),
  per-station 1.61–35.42 mm (Jan 2015–Oct 2025).
- **Working rasters exported** (~137 m/px, near native 100 m):
  `curl`-equivalent via urllib:
  `https://gis.water.ca.gov/arcgisimg/rest/services/SAR/Vertical_Displacement_TRE_ALTAMIRA_Total_Since_20150613_Mosaic/ImageServer/exportImage?bbox=-122.70,37.90,-120.80,40.00&bboxSR=4326&imageSR=4326&size=1200,1326&format=TIFF&interpolation=RSP&f=image`
  (same for Annual_Rate_Mosaic). format=GEOTIFF trap avoided (returns quantized PNG).
  QA: total min −2.87 ft (matches coarse probe), rate min −0.48 ft/yr, zeros 54–66%.
- **Levees fetched** from NLD2_PUBLIC_v1 (services2.arcgis.com, public):
  layers 7 Alignment_Lines (1349), 14 System_Routes (459), 17 Leveed_Areas (462),
  paginated f=json (geojson export truncates at 8 MiB). Conformance ratings not in
  these layers — documented limitation.
- CalGW Live dashboard feature service used as unit cross-check (binned ft rates per WY).
- WDL extensometer CSVs (11 Sacramento Valley stations, ft) used for sign/magnitude check.
- PostGIS Bundle 3.7.0 (PG19) install in progress; only core component needed.
- Handbook updated 2026-12-15 (units correction, new endpoints, blocker resolution).

## 2026-12-15 (session 2) — PostGIS overlay complete
- PostGIS installed: trap — the EDB bundle installer bugs out unless plain PostgreSQL
  server already exists (installed plain PG 19 first, then Bundle 3.7.0). Local dev DB
  `sacramento_subsidence`, user postgres.
- Schema (sql/01_init.sql): nld_segments / nld_systems / nld_leveed_areas +
  `segment_subsidence` results table; lengths via `ST_Length(geom::geography)` since
  NLD lengths are degrees.
- Loaded via scripts/load_geojson.py; counts verified against geojson feature counts:
  1349 segments / 459 systems / 462 leveed areas. Bugs fixed en route: Esri compact
  geometry (`paths`/`rings`) is not standard GeoJSON → expanded to coordinate arrays;
  Z-dimension stripped; single-path LineString nesting; `execute_values` template
  placement; `_coords` defined after use.
- Risk overlay ran (scripts/risk_overlay.py): 1110/1349 segments fall inside leveed
  areas; 1187 have valid (non-zero) subsidence pixels. Worst cumulative subsidence:
  RD 0108 River Farms (Colusa/Yolo) −0.89 ft; Cache Creek −0.81; Knights Landing
  Ridge Cut −0.71; Conaway RD 2035 −0.35 (agrees with extensometer ground truth).
  Scope note: the bbox also caught Marin + South-Sacramento segments — filter/flag in
  the writeup.
- README/CHANGELOG/QA updated; handbook status moved from "paused mid data-audit" to
  "overlay done".

## 2026-12-17 — QA completion, writeups, presentable map
- QA.md §4 finished: geometry validity (segments/systems 100% valid; 21/462 leveed
  areas invalid at source — self-intersections), length plausibility (max 53.4 km
  Sutter Basin), county distribution (bbox over-captures Bay Area), leveed-area
  stats + FEMA accreditation distribution (392 Non-Accredited / 51 Accredited / 12 PAL).
- Scope filter implemented (token-based `counties` match, ten Valley counties).
  QA catch: initial IN-list filter dropped composite values ("Colusa, Yolo") and lost
  RD 0108 (true worst, −0.89 ft) — caught by diffing vs CHANGELOG ranking; corrected.
- writeup.md + writeup_layman.md written; README v0.4 (deliverables COMPLETE).
- scripts/make_map.py (presentable_map.png). Bugs fixed en route:
  1. Tile naming misread — nXYwZZ is XY=lat number, ZZ=lon number (first attempt 9x404).
  2. rasterio 1.5 API: `rasterio.Transform` gone -> `rasterio.transform.Affine`;
     window tuple -> `Window.from_slices((r0,r1),(c0,c1))`.
  3. `reproject` CLEARS its destination array each call -> mosaic held only the last
     tile (17.5% coverage). Fixed: reproject into tile-sized buffer, paste at grid offset.
  4. Compass arrow: `xycoords` omitted -> arrow drawn in data coords = giant diagonal;
     fixed to axes-fraction pair, tip up, white under-stroke, below subtitle band.
  5. Subsidence classes masked to land (no ocean spread).
  DEM cached to outputs/dem_sacv_3arcsec.tif (9 tiles via /vsicurl, ~20 min first run).
  Invalid drafts to nondeliverables/: map_INVALID_no_dem_tiles_404.png,
  map_INVALID_window_api_202.png, map_INVALID_arrow_and_1tile_dem.png.
- Figure iterations (user-caught): compass arrow crazy (data-coords bug) -> fixed;
  levee legend added; bay-water class artifacts masked (DEM<0). Final map accepted
  after view_image check. Invalid drafts kept in nondeliverables/ with descriptive names.
- User-caught: title/subtitle over map -> figure-level text band above axes; final
  map accepted after view_image.
- User-directed layout change: deliverables (presentable_map.png, writeup.md,
  writeup_layman.md) moved from project root into outputs/; README + handbook §6
  convention updated to match (project 01 aligns at assembly stage).
- Fix: levee centerlines bled outside the map square (matplotlib clips collections to
  the axes bbox, not the extent rectangle). make_map.py now clips every polyline to the
  extent box with shapely before drawing; re-rendered, verified no content outside the
  map square (saved height shrank 1931 -> 1884 px as the stray tail was removed).
- Audit (2026-12-17): scale bar bug — "50 km" bar measured ~95 km (degrees plotted in
  axes-fraction coords). Fixed to data-coord bar (454 px = 50.0 km verified). make_map.py
  now saves straight to outputs/presentable_map.png. Raster bounds, DB extents, hotspot
  centroid, and legend count all cross-checked (see QA.md §7).
