# Madre scar LiDAR morphometry — what does the 1 m terrain actually say?

## Question
Project 01 mapped where the Madre scar fails; Project 05 measured how fast it
greens back. This project asks the terrain-side question with airborne LiDAR:
how steep and how dissected is the steep headscarp ground around the scar
(zones A/B/C from the P01 cluster analysis), and can a 2018-vs-2023 difference
DEM detect topographic change?

## Data
- USGS 3DEP LAZ tiles, two epochs: 2018 acquisition (SoCal Wildfires 2018
  collection, QL2) and modern 2023 acquisition (QL1, 0.5 m native). VPC
  inventories cached under outputs/raw/; 44 tiles on disk across zones.
- Zones (outputs/raw/zones.json): A = 1.06 km2 steep ground (2018 + 2023b
  tiles), B = 0.48 km2 (2018 + 2023), C = 1.38 km2 (2018 only). Selected for
  steep headscarp terrain per P01 clusters.
- Scar perimeter cached from P01 (madre_burnscar.json) for context.

## Method
- Ground points only (ASPRS class 2), gridded at 1 m onto a COMMON grid per
  zone across epochs so differences are well-defined.
- Reprojection to Conus Albers via explicit +proj=aea WKT. Two CRS traps were
  caught by QA before trusting output: ESRI:102009 is NAD83 LCC, not Conus
  Albers (2018 tiles landed ~17 deg north); zone A modern tiles are UTM 10N
  (CM -123), not UTM 11N — per-tile CRS now read from VPC proj:wkt2.
- Vertical datum reconciled to 2018/Geoid12B pre-write (deltas -0.003/+0.023/
  +0.024 m, all <= 2.4 cm, far below noise).
- Products: per-zone 1 m DEMs + difference DEMs, slope + roughness, profile/
  plan curvature (central differences, 1/100 m units).
- Validation: synthetic known-answer test on an ANALYTIC surface (25-deg plane
  + tanh scarp): slope recovered exactly, plan curvature exactly 0, profile-
  curvature zero-crossing at the crest row (149 vs 150), border rows masked.
  A separate known-sigma case MEASURES the curvature noise floor (sigma 0.05 m
  -> 6.67 /100 m raw; 0.64 after 3 m smoothing) instead of guessing thresholds.
  Per-DEM noise estimated as residual vs 2 m Gaussian: 0.21-0.29 m.

## Results
- Slope means 24-33 deg (p95 ~43-46 deg) on the steep clusters — the terrain
  is genuinely steep, consistent with P01's susceptibility mapping.
- Difference DEMs (2023-2018) are noise-level: A mean -0.014 m / std 0.228 m;
  B mean +0.004 m / std 0.213 m -> no detectable topographic change at 1 m.
  The per-DEM noise estimates (0.21-0.29 m) match, so the difference noise is
  measurement precision, not geolocation error.
- Curvature scale-space (post wrap-bug fix): A_2018 raw mean |profile
  curvature| 53.7 vs ~30.6 scaled floor mean (~1.8× — real signal); after
  3 m smoothing it sits at the floor (3.04 vs 2.93). Curvature signal is real
  but weak; areal means are too coarse for headscarp-scale features, which
  need local analysis. B/C sit near their floors. Claims cite the measured
  floor (curv_stats.json), never raw 1 m values.

## Limitations (honest)
- Epoch overlap is small (0.145 km2 A / 0.327 km2 B) because the 2018 and
  modern tile grids are offset — the difference-DEM product is weak by
  construction; single-epoch morphometry is the robust deliverable.
- Zone A's modern epoch covers only 7% of its zone grid; C has no modern epoch.
- 1 m curvature on noisy ground is mostly noise; use the smoothed scale +
  floor from curv_stats.json for any interpretation.

## Files
scripts/: select_tiles.py, finalize_zones.py, download_laz.py, derive_dems.py,
headscarp_morph.py, presentation_figure.py.
outputs/: raw/ (VPCs, zones.json, clusters.json, burnscar), dems/ + morph/
(gitignored, reproducible), morph_stats.json + curv_stats.json, figures/
(dem_qa_{A,B,C}.png, p06_presentation.png). QA.md = validation chain;
CHANGELOG.md = history; NOTES_denoising_research.md = method research.
