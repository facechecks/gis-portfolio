PROJECT 06 — LiDAR morphometry, Madre scar (USGS 3DEP)
VERSION: v0.3 | STATUS: COMPLETE (2026-12-18) — DEMs, morphometry, synthetic test,
figure, writeup pair all done; difference-DEM limitation documented honestly
Plan B approved (user 2026-12-17): both epochs (post-fire 2018 QL2 + modern 2023 QL1 0.5 m),
difference DEM goal, single-epoch fallback documented. See p06_lidar_toolbox.md (AI Tools).
Files: scripts/select_tiles.py, scripts/headscarp_candidates.py, scripts/finalize_zones.py,
scripts/download_laz.py, scripts/derive_dems.py, scripts/headscarp_morph.py,
scripts/presentation_figure.py;
outputs/raw/zones.json + clusters.json + madre_burnscar.json; outputs/dems/<zone>_<epoch>_dem.tif
+ <zone>_difference.tif (gitignored, reproducible); outputs/morph/<zone>_<epoch>_{slope,rough,
profilecurv,plancurv}.tif (gitignored) + morph_stats.json + curv_stats.json; outputs/figures/
dem_qa_{A,B,C}.png + p06_presentation.png; outputs/writeup.md + writeup_layman.md.
Run: python scripts/select_tiles.py; python scripts/finalize_zones.py;
python scripts/download_laz.py; python scripts/derive_dems.py;
python scripts/headscarp_morph.py; python scripts/presentation_figure.py
RESULTS (2026-12-18): per-zone 1 m DEMs (ground class 2, EPSG:32611, geoid-reconciled to
2018/Geoid12B). Slope means 24–33° (p95 ~43–46°) on the steep headscarp clusters.
Difference DEMs (2023−2018) are noise-level (std 0.21–0.23 m, means ≈0) over the small
epoch overlap (0.145 km² A / 0.327 km² B) → no detectable topographic change at 1 m;
reported honestly as a limitation (tile grids offset), single-epoch morphometry is the
robust product. Curvature morphometry (synthetic known-answer test PASSES on analytic
plane+tanh scarp): noise floor measured (0.21-0.29 m per DEM, matching diff noise); A_2018
raw curvature exceeds its floor ~1.8x (real but weak signal); smoothed values sit at floor
level — areal means too coarse for headscarp-scale features (local analysis needed). See
QA.md for the full validation chain,
CHANGELOG.md for history, NOTES_denoising_research.md for the method research.
