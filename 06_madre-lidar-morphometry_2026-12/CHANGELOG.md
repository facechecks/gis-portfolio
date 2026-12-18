# CHANGELOG — P06 LiDAR morphometry
- 2026-12-17: Scoped; coverage verified (10 workunits over scar bbox); user approved PLAN B
  (both epochs). Scaffolded folder; cached VPCs + download links (rockyweb, keyless);
  scripts/select_tiles.py: 337 tiles (2018) / 144 tiles (2023) over scar+400 m buffer.
- 2026-12-17: Zones finalized (A=3315 both-epoch, B=2925+2857 both-epoch, C=3111 2018-only
  optional) → outputs/raw/zones.json + figures/zones_qa.png (QA'd vs excerpt).
- 2026-12-17: Bulk LAZ download COMPLETE — scripts/download_laz.py (8 workers, resume,
  log): 44/44 tiles, 0 fail, 1.3 GB → outputs/raw/laz/{A,B,C}/. Verified against zones.json
  (missing=0, extra=0). Zone A modern tiles ~169 MB each (Gaps_3 workunit path, HEAD-verified).
  Portfolio audit fix committed b0ee1c4 (P05 root PNGs → nondeliverables; .gitignore).
- 2026-12-17 (PAUSE): pipeline defaults approved (Albers→EPSG:32611 grid, 1 m, ground
  class 2, per-zone geoid delta); facts verified (class semantics, geoid API, coord
  ranges); scripts/derive_dems.py written but NOT run — three TODOs logged in toolbox
  before first execution (common diff grid, morph transform, dead placeholder).
- 2026-12-18: derive_dems.py TODOs fixed + FIRST RUN COMPLETE (2 min): per-zone COMMON
  grid across epochs (diff well-defined), real transforms on morph/diff rasters, dead
  ALB placeholder replaced by verified Conus Albers WKT, geoid delta applied pre-write.
  TWO CRS TRAPS caught by QA before trusting output: (1) ESRI:102009 is NAD83 LCC, NOT
  Conus Albers — 2018 tiles land ~17° north; fixed with explicit +proj=aea WKT (verified
  vs zone centroids). (2) Zone A modern tiles are UTM 10N (10SGD names, VPC proj:wkt2,
  CM -123), not 32611 — per-tile CRS now read from VPC proj:wkt2. Missing tile
  w2127n1596 (zone C) found by file check — existed under B/, copied to C/ (44/44 on disk).
  lazrs LAZ backend installed into system Python. Outputs: 7 DEMs + 2 difference DEMs
  (A: 0.145 km² overlap, mean -0.014 m, std 0.228; B: 0.327 km² overlap, mean +0.004 m,
  std 0.213 — both noise-level, no detectable topographic change at 1 m), slope/rough
  per epoch/zone + morph_stats.json + dem_qa_{A,B,C}.png (visual QA'd).
- 2026-12-18: synthetic known-answer test REBUILT per research (NOTES_denoising_research.md;
  user directed research instead of trial-and-error after hard-step test failed structurally:
  discontinuity -> border curvature blow-up). New test: analytic plane+tanh scarp (crest
  y0=150, w=10 m), exact checks — slope 25.000°, plan curvature exactly 0, signed profile-
  curvature zero-crossing at row 149 (crest 150, ±2 tol), interior rows only; separate
  known-σ noise case MEASURES curvature noise floor (σ=0.05 → 6.67 /100 m raw, 0.64 after
  3 m smoothing) instead of guessing thresholds. PASS. Also fixed fill_nan (scipy edt
  returns (dist, indices) tuple; int-cast). headscarp_morph.py full run: curvature rasters
  + curv_stats.json for 5 DEMs; per-DEM noise estimate (residual vs 2 m Gaussian)
  0.21–0.29 m — corroborates diff-DEM noise 0.21–0.23 m (measurement precision). Scale-
  space: raw curvature is noise-dominated except A_2018 (mean|prof| 63 vs ~36 floor); after
  3 m smoothing A_2018 retains ~4× floor (13.9) — real headscarp-scale curvature signal;
  B/C near floor. Next: presentation figure + writeup pair.
- 2026-12-18: PRESENTATION FIGURE + WRITEUP PAIR done -> STATUS COMPLETE (v0.3).
  scripts/presentation_figure.py (cached inputs only) -> outputs/figures/
  p06_presentation.png: A_2018 DEM, C_2018 slope (mean 29.8 deg), A_2018 3 m-smoothed
  profile curvature, B difference DEM, curvature-vs-floor bar chart, diff histogram
  (mean 0.004, std 0.213). Visually QA'd. outputs/writeup.md (technical: question/
  data/method/results/limitations/files) + writeup_layman.md (plain English; fixed a
  stray non-English token). README v0.3 COMPLETE.
- 2026-12-18: BUG CHECK PASS (user-directed). Fixed np.roll WRAP contamination in
  derivatives (headscarp_morph.py + presentation_figure.py): roll pulls opposite-side
  pixels into border rows. First fix attempt used wrong offsets (2 instead of 1) — the
  synthetic gate CAUGHT it (slope 43 deg vs 25 deg, pass=False); corrected, re-run:
  synth PASS identical (25.000 deg, zero-cross 149, floors 6.67/0.64). Real stats moved:
  A_2018 raw prof_mean_abs 63.4 -> 53.7, smoothed 13.9 -> 3.04 — the earlier "~4x floor
  smoothed" claim was border-contamination-inflated; corrected everywhere (QA/README/
  writeups): honest claim = raw ~1.8x floor (real but weak), smoothed at floor level,
  areal means too coarse for headscarp-scale features. Also: headscarp_candidates.py
  now reads the cached local burnscar copy (reproducibility rule) and is listed in the
  README. Figure re-rendered + QA'd. Toolboxes (p06 + gis_portfolio) updated.
