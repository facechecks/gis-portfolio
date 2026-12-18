PROJECT 06 — LiDAR morphometry, Madre scar (USGS 3DEP)
VERSION: v0.2 | STATUS: IN PROGRESS (2026-12-18) — per-zone 1 m DEMs + slope/roughness derived
Plan B approved (user 2026-12-17): both epochs (post-fire 2018 QL2 + modern 2023 QL1 0.5 m),
difference DEM goal, single-epoch fallback documented. See p06_lidar_toolbox.md (AI Tools).
Files: scripts/select_tiles.py, scripts/finalize_zones.py, scripts/download_laz.py,
scripts/derive_dems.py; outputs/raw/zones.json + clusters.json; outputs/dems/<zone>_<epoch>_dem.tif
+ <zone>_difference.tif (gitignored, reproducible); outputs/morph/<zone>_<epoch>_{slope,rough}.tif
(gitignored) + morph_stats.json; outputs/figures/dem_qa_{A,B,C}.png.
Run: python scripts/select_tiles.py; python scripts/finalize_zones.py;
python scripts/download_laz.py; python scripts/derive_dems.py
