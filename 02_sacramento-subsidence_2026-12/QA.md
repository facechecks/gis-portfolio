# QA.md — Sacramento subsidence

Every check: method → result → residual risk. Model: project 01's QA.md (supervised
automation; the validation gap is the point).

## 1. Raster units (the load-bearing assumption)
- **Claim tested:** displacement raster units = U.S. Survey feet (initially assumed m).
- **Method:** five independent lines of evidence, no single source trusted alone.
- **Results:**
  1. TRE July 2026 processing report §5.2.1: raster deliverables "Measurement unit:
     U.S. Survey feet", 100 m cells, WGS84 (PDF obtained via UA+Referer workaround).
  2. CalGW Live data dictionary: `VertDispFT` fields, ft bins (A:>0.1 … H:<−1 ft).
  3. Bin-consistency: dashboard 2022 worst Sacramento Valley bin = G (−1 to −0.8 ft);
     probe rate min −0.46 fits as ft/yr (full-period average); meters would imply
     −1.5 ft/yr, exceeding every observed bin → meters ruled out.
  4. PNAS plausibility: −2.87 ft ≈ −0.87 m cumulative vs published ~3 ft (2020–22).
  5. WDL extensometers (11 stations, ft): same order of magnitude; negative = subsidence
     matches InSAR convention.
- **Residual risk:** low. All five agree; feet is the only self-consistent reading.

## 2. Raster QA (working exports)
- Method: rasterio stats + comparison vs 400×400 probes.
- Result: 1200×1326, ~137 m/px; total min −2.87 ft matches probe; rate min −0.48 ft/yr;
  zeros 54–66% (no nodata declared — zeros = no measurement; must mask in analysis).
- Residual risk: interpolation between 100 m points smooths local extremes; coarse
  pixels can overstate areal extent of worst cells. Mitigation: report rates and
  cumulative separately; never treat zero pixels as zero subsidence.

## 3. Ground-truth cross-checks
- Towill report (obtained): InSAR vs CGPS, RMSE 10.41 mm state-wide, 21 mm @ 95% conf,
  per-station 1.61–35.42 mm → measurement noise is cm-scale; subsidence signals here
  (decimals of a ft/yr) are above noise floor except at the quietest stations.
- Extensometer comparison: rates −0.002 to −0.036 ft/yr vs raster −0.01 to −0.03 at
  nearest pixels — order-of-magnitude agreement; sign convention agrees. NOT a tight
  validation (137 m/px raster vs point extensometers, deep vs surface) — used as
  sanity, not accuracy claim.
- Residual risk: extensometers measure compaction at screen depth, InSAR measures
  surface; local discrepancies expected and not interpreted as error.

## 4. Levee data QA
- DONE: DB load counts match geojson feature counts exactly (1349 / 459 / 462) —
  load integrity verified.
- DONE (2026-12-17): geometry validity — segments 1349/1349 valid, systems 459/459,
  leveed_areas 438/462; 21 invalid at source (ring self-intersections, holes outside
  shell). Risk flags are intersection-based, so invalid polygons can only cause minor
  flag noise, not shift hotspots (hotspots sit well outside them).
- DONE: length sanity — longest segments 53.4 km (Sutter Basin Unit 1), 44.8, 37.0,
  34.2, 34.0 km: plausible for major Sacramento/San Joaquin river levees. (Source
  Shape__Length not stored in DB; absolute-plausibility check instead.)
- DONE: county distribution — San Joaquin 363 (out of scope, Delta), Sacramento 250,
  Butte 114, Contra Costa 94, Yolo 78, Sutter 76, Sonoma 58, Marin 54: bbox clearly
  over-captures the Bay Area; scope filter applied (§5).
- DONE: leveed areas — 462, zero null areas, 2757 sq mi total; FEMA accreditation per
  area: 392 Non-Accredited, 51 Accredited, 12 PAL, 4 "see FIRM panel", 2 "A99", 1 blank.
- Leveed-area-vs-rivers overlap NOT done: no rivers layer fetched; substituted by
  segment-in-area counts (1110/1349 overall; 568/714 in scope). Documented limitation.
- Known limitation (refined): no conformance rating on levee SEGMENTS; accreditation
  exists per leveed area only — used as context in the writeup, not as a filter.

## 5. Overlay QA (2026-12-15)
- Zero pixels masked, never averaged as zero subsidence (no nodata declared).
- Ground-truth check: Conaway RD 2035 ranks among the worst (−0.35 ft cumulative)
  where WDL extensometers also show subsidence — independent agreement.
- Scope caveat RESOLVED 2026-12-17: bbox also catches Delta/Bay Area segments (San
  Joaquin 363, Contra Costa 94, Marin 54, Sonoma 58, Napa 50). Rankings scope-filtered
  to ten Sacramento Valley counties via token-based counties match. QA catch: an
  initial IN-list filter silently dropped composite values ("Colusa, Yolo") and lost
  RD 0108 (the true worst) — caught by diffing against the CHANGELOG ranking; filter
  corrected, RD 0108 −0.89 ft confirmed rank 1. Scoped totals: 714 segments / 568 in
  leveed areas / 661 valid pixels; worst −0.89 ft, worst rate −0.059 ft/yr.
- Residual risk: point-sample of 137 m/px raster per segment understates within-segment
  variability; ranking is comparative, not absolute.

## 6. Pipeline integrity
- All fetches reproducible: exact URLs + parameters in CHANGELOG.md; no interactive
  downloads; outputs re-derivable from documented commands.

## 7. Figure QA (presentable_map.png, 2026-12-17)
- Method: scripts/make_map.py (DEM cache outputs/dem_sacv_3arcsec.tif + classes +
  NLD centerlines + legend + compass + scale bar); every iteration eyeballed via
  view_image before declaring done.
- Catches fixed en route (all in CHANGELOG): compass arrow drawn in data coords
  (missing xycoords) = giant diagonal; reproject-clears-destination bug left only
  the last DEM tile (17.5% coverage); InSAR classes spread over bay water (masked
  via DEM<0 = water); tile naming misread (9x404); rasterio 1.5 API (Affine,
  Window.from_slices).
- Final visual check: hillshade full extent; classes on land only; legend box
  (levee centerlines) clear of scale bar; compass tip-up with halo'd N below
  subtitle band; colorbar shares recomputed after water mask (91.3 / 5.5 / 1.7 / 1.4%).
- Residual risk: 137 m/px classes nearest-neighbour over a 3-arc-sec hillshade —
  blocky class edges are expected.
- User-caught iteration: title/subtitle overlapped map top -> moved to figure-level
  text band above the axes (subplots_adjust top=0.895); re-checked via view_image.
- User-caught iteration: levee centerlines bled outside the map square (matplotlib
  clips collections to the axes bbox, wider than the letterboxed extent rect) ->
  every polyline now clipped to the extent box with shapely before drawing; verified
  no non-white content below/outside the map square in the saved PNG.
- Audit-caught bug (2026-12-17 full audit): "50 km" scale bar actually spanned ~95 km —
  km was computed in degrees but plotted in axes-fraction coords (degrees != axes
  fraction). Fix: bar drawn in data coords (km_deg = 50/(111.32*cos lat)); re-measured
  454 px = 50.0 km against map width 1493 px = 164.5 km. Legend nudged up to clear it.
  Audit also verified: raster bounds = map extent exactly; DB extent within map extent;
  worst-class centroid (-122.04, 39.10) consistent with writeup hotspot (Colusa/Yolo);
  legend count 1349 = DB segment count.
