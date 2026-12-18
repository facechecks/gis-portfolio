# QA — P06 (stub; methodology filled at build)
- Tile selection: scar polygon union (188 polygons, ~128 km2) vs STAC bboxes via shapely;
  strict vs buffered counts recorded in tiles_*.json.
- Download QA 2026-12-17: 44/44 tiles (missing=0, extra=0 vs zones.json), 1.3 GB, 0 fail;
  per-zone files A:15 B:16 C:13 (shared tile stored once); no .part leftovers.
- 2026-12-17 pre-run checks: class-2=ground verified on data (bin-min envelope test);
  geoid API live (zone A delta −0.003 m); 2018=Albers / 2023=UTM 11N coord ranges read;
  derive_dems.py written, NOT executed; 3 TODOs logged (common diff grid, morph
  transform, dead placeholder) — fix before first run.
- CRS verification (2026-12-18, caught two traps BEFORE trusting output): 2018 tiles =
  NAD83(2011) Conus Albers — ESRI:102009 resolved to NAD83 LCC (lat_1=20/lat_2=60) and
  placed tiles ~17° north; replaced with explicit +proj=aea WKT, verified by round-trip
  (Zone C tile → lon -119.75/lat 35.01, matches centroid). Zone A modern tiles are UTM
  10N (CM -123) per VPC proj:wkt2 — NOT 32611; per-tile CRS now read from VPC. Post-fix
  per-zone bboxes: epochs overlap in 32611 (A 2018 x 224.3-228.0 km vs 2023b 224.4-225.8 km).
- File integrity re-check 2026-12-18: zones.json vs disk found 1 missing tile (zone C
  w2127n1596) despite 2026-12-17 "44/44" note — tile existed under B/ (shared), copied
  to C/; now 44/44 on disk (A:15 B:16 C:14).
- Derivative sanity (2026-12-18 run): coverage per zone/epoch 7-67% of common grid
  (tile mosaics don't fill padded bbox — expected); slope means 24-33°, p95 ~43-46°
  (steep clusters, plausible); diff std 0.21-0.23 m ≈ QL2-vs-QL1 noise, means ≈ 0 →
  no detectable 2018→2023 topographic change at 1 m in overlap zones (honest limitation:
  epoch overlap only 0.145 km² (A) / 0.327 km² (B) because tile grids are offset).
- Geoid reconciliation: deltas -0.003 (A) / +0.023 (B) / +0.024 (C) m applied to 2023
  z pre-write; all ≤ 2.4 cm « noise std 0.2 m — kept in uncertainty budget, no effect
  on conclusions.
- Visual QA: dem_qa_{A,B,C}.png inspected (hillshade + terrain + diff panels); tile
  mosaics coherent, no offset/garbage cells; diff panels near-flat as stats predict.
- Synthetic known-answer test rebuilt on analytic ground truth (plane+tanh scarp) per
  NOTES_denoising_research.md: PASS (slope exact, plan curvature 0, profile-curvature
  zero-crossing at crest row ±1, known-σ case measures curvature noise floor).
- Noise corroboration: per-DEM residual-vs-smoothed noise 0.21–0.29 m matches diff-DEM
  std 0.21–0.23 m → difference noise is measurement precision, not geolocation error.
- Honest scale-space result (CORRECTED 2026-12-18 after np.roll wrap bug fix): A_2018 raw
  mean|profile curvature| 53.7 vs ~30.6 scaled floor mean (~1.8× — real signal); after
  3 m smoothing it sits AT the floor (3.04 vs 2.93) — curvature signal is real but weak;
  areal means are too coarse for headscarp-scale features, which need local analysis.
  The earlier "~4× floor smoothed" claim was inflated by border wrap contamination.
  Headscarp curvature claims must cite the floor (curv_stats.json), not raw 1 m values.
- Presentation figure QA'd (p06_presentation.png: DEM, slope, smoothed curvature,
  difference DEM, curvature-vs-floor chart, diff histogram — all panels read correctly).
- Writeup pair done (technical + layman). No pending items; STATUS COMPLETE (v0.3).
