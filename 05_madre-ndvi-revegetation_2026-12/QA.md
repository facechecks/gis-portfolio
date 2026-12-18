# QA — P05

- 2026-12-17 scaffold QA: STAC probe POST 200 OK (keyless), 250 items, first scene S2C_MSIL2A_20261216 (cloud 86% — motivates monthly medoid composites + cloud filter, not single scenes).
- Scene inventory QA 2026-12-17: 857 scenes / 30 months / 4 tiles; monthly counts 20-33 (plausible for small box); first attempt via 'next' pagination returned 3000 global scenes (filters dropped) — rejected, month-loop method adopted.

## 2026-12-17 — P05 data path pivot + first NDVI scene
- Planetary Computer blobs now REJECT anonymous access (HTTP 409 "Public access is not
  permitted on this storage account") — S2 STAC search still works but asset downloads fail.
- Pivot (verified): Earth Search STAC (earth-search.aws.element84.com/v1, keyless) ->
  sentinel-cogs S3 COGs (public, range reads). IDs simplified: S2A_11SKU_20240729_0_L2A
  (T-prefix dropped). Assets: red/nir08/scl (scl clouds = 3,8,9,10,11).
- Selection: cloud<=40, best (min cloud, tie earliest) per tile-month -> 119 of 857 scenes.
- Test scene S2B_11SKU_20240704_0_L2A: 20m window read 25.9s, 4.5MB, 0% masked (cloud 0),
  NDVI mean 0.449 / p5 0.134 / p95 0.724, 82% valid — plausible July chaparral/grass.
- Bugs fixed: es_id tile index + T-prefix; Window & unsupported in rasterio 1.5 (manual
  clamp); parenthesization of | vs == on float arrays.

## 2026-12-17 — P05 NDVI series complete (v0.1)
- Fetch: 119 selected scenes (cloud<=40, best per tile-month); 111 scar + 58 ctrl rasters
  cached (20m, int16 x10000). Threaded (12 workers) for slow link; SCL band dropped
  (scene-level cloud filter suffices).
- Bugs fixed this pass: (1) tr_out sign flip (-e*2 inverted north-up rasters — cache
  cleared and refetched); (2) rasterio 1.5 rasterize() silently empty on GeoDataFrame
  input — must pass list(gdf.geometry); (3) control box initially outside fetch window
  and off-tile — moved inland (Santa Maria Valley, inside T10SGD footprint, 0 burn overlap).
- Result: baseline (2024-07..2025-06) burn NDVI 0.336 vs control 0.443. Post-fire drop to
  anomaly -0.5 (2025-07/08), recovery to +0.2 by 2025-10, peak +0.5 (2026-03, spring
  green-up + revegetation), ~0 by late 2026. Control anomaly stays within +/-0.2, no
  trend — synthetic validation PASSES. Gaps: 2025-09 (both scenes invalid), 2026-02 ctrl.
- Figure: outputs/figures/ndvi_timeseries.png (QA viewed). Stats: outputs/stats/ndvi_stats.json.

## 2026-12-17 — maps + recovery classification (v0.2)
- ndvi_maps.py: season-matched composites (Jul-Sep 2024 baseline vs Jul-Sep 2026 post-fire)
  per tile + per-pixel recovery classes (d<-0.15 / -0.15..-0.05 / >=-0.05), masked to scar.
- QA bug found+fixed: burn overlay plotted in map meters on pixel-index axes rescaled the
  panels to invisible specks — fixed with georeferenced imshow extent (crs/transform/shape
  captured BEFORE dataset close; closed rasterio src attrs are not safe to read after).
- QA bug found+fixed: class figure rendered outside-scar pixels as index 0 (red = not
  recovered) — now NaN-masked to background.
- Result (scar-masked): baseline 0.279 -> recovery 0.295; 73.3% of scar pixels recovered.
  Per tile: T10SGD 75.0%, T10SGE 91.2%, T11SKV 82.2%, T11SKU lagging at 44.7%.
- Figures QA viewed: ndvi_maps.png, recovery_classes.png. Scar renders fragmented (189
  polygons in P01 madre_burnscar.json) — honest representation, noted in writeup.

## 2026-12-17 — writeup pass (v1.0)
- Writeup numbers recomputed from outputs/stats/ndvi_stats.json, not transcribed from
  memory: burn anomaly min -0.486 (2025-07) / max +0.484 (2026-02); control range
  -0.126..+0.187 with no trend — matches the QA'd timeseries figure.
- All three figures re-viewed by eye before writeup: timeseries dip/peak/gap consistent
  with stats; recovery classes red concentrated in T11SKU (44.7%); maps panels
  scar-masked (fragmentation = honest 189-polygon representation).
- Fire dates verified against live sources (CAL FIRE incident page + news): ignited
  2025-07-02, 80,779 ac, contained 2025-07-26 — consistent with the Jul-Aug 2025
  anomaly drop. Residual risk: 2025-09 gap and 2026-02 control gap left open (documented
  in writeup limitations).

## 2026-12-17 — v1.1: dNBR severity cross-check + slope/aspect stratification
- Benchmarking vs published studies (Bright 2019 LandTrendr; Gülci 2025 dNBR+classes) showed
  two gap-closers worth doing; harmonic fit SKIPPED by user decision (needs no downloads —
  revisit if wanted). Toolboxes (p05 + portfolio) updated BEFORE starting, per user.
- dnbr_stratify.py: NBR = (B8A-B12)/(B8A+B12) on sentinel-cogs 20m COGs, 36 scenes
  (3 per tile x windows base 2024 / immediate 2025 / extended 2026), offset +0.068 from
  unburned ground in scar bbox; Key & Benson classes verified against TechnicalGIS tutorial.
  DEM = Copernicus GLO-30 (cop-dem-glo-30) 4 tiles -> slope/aspect at 30m. One 32611 grid.
- QA bugs found+fixed (4): ES ids drop the T prefix (tile match failed -> 0 scenes); DEM needs
  AWS_NO_SIGN_REQUEST=YES + window in 4326 (not UTM); burn mask must be to_crs(32611) before
  rasterize (empty mask -> empty stats); ndvi_med got full dates vs month prefixes (all-NaN delta).
- Result: fire was low-to-mod severity (p50 0.15, p90 0.41, >0.66 = 0.03%; 0% high class).
  Recovery by severity non-monotonic (low 77% < mod-high 87%) — unburned islands at 78% show
  the -0.05 threshold sits inside seasonal noise; high-severity bar (12%) rests on ~0.03% of
  pixels, not meaningful. Slope gradient weak (81/75/75); aspect clean: north 78% vs south 70%.
  Figures QA'd by eye: dnbr_severity.png, stratification.png.
- Stats: outputs/stats/dnbr_stratify_stats.json. README/CHANGELOG/toolboxes flipped.

## 2026-12-17 — v1.2: figure audit (user-directed)
- All six figures viewed and audited. Findings: (1) map panels had NO axes/scale/
  north arrow — no spatial reference at all; (2) tile layout was reading order, not
  geographic — tiles span UTM zones 32610 (T10SG*) and 32611 (T11SK*) with northing
  defining the north band, so a shared axis is impossible and layout misled spatial
  relationships; (3) docstring promised a scar outline that was never drawn; (4)
  dnbr_severity panels had no axis labels (raw metres with 1e6 offset); (5)
  presentable_map.png was a BYTE-IDENTICAL copy of ndvi_maps.png (md5 match) — noted,
  kept in sync; (6) timeseries + stratification figures complete as-is.
- Upgrades: geographic 2x2 layout per season (north band on top), lat/lon ticks per
  panel, 10 km scale bars + north arrows, dissolved scar perimeter outline, per-tile %
  recovered in class titles, UTM-km axis labels on dNBR panels. Stats unchanged
  (re-run reproduced identical numbers: 73.3% ALL, per-tile 75.0/91.2/44.7/82.2).
- QA bugs caught by eye during the pass: (a) tick positions computed with the FORWARD
  (UTM->latlon) transformer landed outside the axes — matplotlib silently dropped all
  ticks; fixed with the reverse transformer. (b) per-fragment outlines (189 polys) at
  lw 0.4 drowned the 20 m class colors — fixed: dissolved perimeter only, lw 0.3.
- Toolboxes (p05 + portfolio) updated with the multi-panel map audit checklist.
- Post-commit consistency sweep (2026-12-17): git tree clean; writeup numbers match stats
  JSONs (73.3 / 0.279->0.295 / per-tile / dNBR 0.15 / 0.03% / aspect 78-70 / offset 0.068);
  all figures fresh vs scripts; presentable_map in sync with ndvi_maps (md5); README file
  list complete; scar count 189, rasters 111+58, inventory 857 all verified. No defects.
