# CHANGELOG — P05 Madre NDVI revegetation

## 2026-12-17 — scaffold
- Folder created; plan documented in README.txt (option (a) of toolbox 5b: NDVI revegetation inside Madre scar, tying P01).
- Data path verified live: Planetary Computer STAC keyless, sentinel-2-l2a, scar bbox, 250 items in 2025-07-04..2026-12-17 window; M2M Landsat noted as fallback.
- Scene inventory built: per-month STAC queries (PC 'next' link drops body filters — pagination bug avoided by month loop). 857 scenes, 30 months 2024-07..2026-12, 4 tiles (T10SGD/T10SGE/T11SKU/T11SKV) covering scar box; cached outputs/raw/stac_scenes.json.

## 2026-12-17 — v0.2: maps + recovery classes
- Baseline-vs-post-fire composites + per-pixel recovery classification rendered (scar-masked,
  season-matched Jul-Sep pairs). 73.3% of scar pixels recovered by 2026 dry season; T11SKU
  lags (44.7%). Two figure bugs caught in QA (extent rescale, outside-scar class color).
- Remaining: writeup pair (writeup.md + writeup_layman.md).

## 2026-12-17 — v1.0: writeups + close-out
- writeup.md + writeup_layman.md in outputs/; all writeup numbers recomputed from
  outputs/stats/ndvi_stats.json at write time (burn anomaly min -0.486 Jul 2025 /
  max +0.484 Feb 2026; control range -0.126..+0.187, no trend).
- Fire context verified against live sources (CAL FIRE / news): ignited 2025-07-02 near
  Hwy 166 / Cuyama Valley, 80,779 ac, contained 2025-07-26 — matches the Jul-Aug 2025
  anomaly drop.
- outputs/presentable_map.png copied from figures/ndvi_maps.png (portfolio naming
  convention); README.txt status flipped to v1.0 COMPLETE; toolbox STATUS + portfolio
  table + root README row 5 flipped.
- Remaining: repo assembly (HOLD until P06).

## 2026-12-17 — v1.1: dNBR severity cross-check + slope/aspect stratification
- dnbr_stratify.py (new): 36 scenes (B8A+B12 range reads, 3 per tile x base/immediate/extended
  windows) -> dNBR with unburned offset +0.068, Key & Benson severity classes; Copernicus
  GLO-30 DEM -> slope/aspect; recovery stratified by severity, slope bins, aspect (north vs south).
- Findings: fire was low-to-mod severity (>0.66 = 0.03% of scar pixels); aspect is the cleanest
  terrain control (north 78% vs south 70% recovered); slope gradient weak; recovery-vs-severity
  non-monotonic — the -0.05 recovery threshold sits inside seasonal noise (unburned islands 78%).
- Figures: outputs/figures/dnbr_severity.png, stratification.png. Stats: dnbr_stratify_stats.json.
- Harmonic/LandTrendr fit SKIPPED by user decision (link speed); needs no downloads if revisited.
- Toolboxes (p05 + portfolio) updated before starting, per user. Four QA bugs fixed (see QA.md).
- Figure QA fix: stratification y-axis roof raised 100 -> 112 so the 99% label clears the title.
- Implications added to both writeups: severity-negative result redirects to terrain; south-facing
  slopes prioritized for reseeding/erosion control (overlaps P01 debris-flow initiation);
  percentages directional not decision-grade; severity+stratification pipeline is reusable.

## 2026-12-17 — v1.2: figure audit
- All figures audited by eye; map figures upgraded: geographic 2x2 tile layout (was reading
  order — tiles span UTM zones 32610/32611), lat/lon ticks, 10 km scale bars, north arrows,
  dissolved scar perimeter outline (was promised but never drawn), per-tile % in class titles,
  UTM-km axis labels on dNBR panels. presentable_map.png = byte copy of ndvi_maps.png (noted).
- QA bugs fixed: lat/lon tick positions needed the REVERSE transformer (forward positions fell
  outside axes, ticks silently dropped); per-fragment outlines drowned class colors (dissolved,
  lw 0.3). Stats unchanged on re-run (73.3% ALL; per-tile 75.0/91.2/44.7/82.2).
- Toolboxes updated with multi-panel map audit checklist.
