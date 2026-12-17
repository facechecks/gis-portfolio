# Changelog — Madre post-fire debris-flow susceptibility

Entries 2026-12-14 (build day) + 2026-12-17 (display audit, CRS bugfix). Format loosely follows Keep a Changelog.

## [v1.0.2] — 2026-12-17 — CRS bugfix: high_susceptibility_scar.geojson was pixel-space
- **Fixed (external report verified true):** `outputs/high_susceptibility_scar.geojson`
  declared EPSG:32611 but contained raster pixel coordinates (x 19–1086, y 74–802;
  read as UTM these land at lat ≈ 0.001–0.007, off Baja). Root cause: `rasterio.features.shapes()`
  in `madre_debrisflow.py` called without `transform=`, then labeled EPSG:32611; `simplify(5.0)`
  also ran in pixel units (~150 m tolerance).
- Artifact rebuilt from `susceptibility_classes.tif` + burn scar with the geotransform applied
  (simplify now in metres); script patched (`transform=transform` passed to `shapes()`).
- QA: rasterized rebuilt polygons vs truth mask (class<2 ∩ scar, 59,028 cells) — 0 missed,
  0 leaked; bounds lat 35.03–35.22 / lon −120.07 to −119.71 (Madre scar); visual overlay
  (`nondeliverables/qa_scar_fix_2026-12-17.png`). Invalid original preserved as
  `nondeliverables/high_susceptibility_scar_pixel-space_invalid.geojson`. Rasters/figures unaffected.

## [v1.0.1] — 2026-12-17 — figure display audit (no data changes)
- Audited `outputs/presentable_map.png` against published-map finishing conventions.
- Two suspected defects disproved by pixel measurement + visual crops: colorbar tick
  labels sit in the white right margin (earlier "overlap" count was compass-arrow/terrain
  shadow pixels), and the compass "N" already carries the white halo. Scale bar accurate
  (10.14 km vs 10 km expected, <1.5%), legend symbols all legible.
- Added the one missing element: source/date annotation line under the legend
  (USGS NED 1/3″ DEM · WFIGS perimeter 80,779 ac · SLO County scar 113.5 km² ·
  ESRI/NHD streams · OSM trails · map data 2026-12-14 — all facts from writeup.md/README.txt).
  Margin text only; map content untouched. QA'd by eye.

## [v1.0] — 2026-12-14 — COMPLETE
- Audit (2026-12-14): full-project check — all documented numbers re-derived from
  rasters (exact match), GeoJSON/validation counts confirmed, run commands match the
  script CLI, synthetic test re-run PASS (AUC 1.000). QA.md methodology added.
- Final portfolio figure `outputs/presentable_map.png`: hillshade base + discrete
  susceptibility classes (alpha 0.65), per-class colorbar labels with FS ranges and
  area shares, white dashed trails, daintier corner compass (fully inside axes —
  earlier arrows clipped to a bare "N"), white-haloed labels, white-under-stroke
  scale bar, location context in subtitle (locator inset removed — collided with
  colorbar after tight-bbox rescale).
- Folder renamed to portfolio convention: `01_madre-postfire-debris-flow_2026-12`.
- QA/history quarantined in `nondeliverables/`.

## Pre-release — 2026-12-14
- **Fixed:** wrong DEM tile (`n35w121`, 34-35 N) caught by visual QA; replaced with
  `dem_window.tif` built from remote `current/` COGs (`n36w121`+`n36w120`) via
  /vsicurl range reads — no 457 MB downloads.
- **Fixed:** inverted synthetic AUC (now ascending); test passes at AUC 1.000.
- **Fixed:** r_u/TWI decoupling — slope-only FS couldn't rank hollows; pore pressure
  now wetness-modulated (`r_u = base + 0.04*(TWI - 8)`, clipped [0, 0.95]).
- **Fixed:** WFIGS perimeter decoys (tiny "La Madre" features, Clark County NV) —
  filtered via `poly_GISAcres > 1000`.
- **Fixed:** rasterizer shape bug; null-geometry burn-scar skip; GeoJSON
  dissolve/simplify bug (`GeoDataFrame.simplify` drops columns — simplify geometry
  column instead).
- **Added:** validation — high-class cells on steep ground (mean 17.0 deg vs 4.5 deg);
  Nov 2026 AR events geocoded, documented as urban/culvert failures outside scar
  (honest limitation, not contradiction). `validation_points.geojson`, `writeup.md`,
  `writeup_layman.md`.
- **Results:** FS 0.22/3.15/54.86 (min/median/max); classes 6.0% very-high / 7.4%
  high / 8.5% moderate / 78.0% low; 2 high-class polygons clipped to scar.
