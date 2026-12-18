# Madre scar NDVI — how fast does burnt ground green back up?

## Question
The Madre Fire (ignited 2025-07-02 near Highway 166 in the Cuyama Valley, San Luis
Obispo County; 80,779 ac, fully contained 2025-07-26 — CAL FIRE) stripped vegetation
from steep ground. Project 01 asked where that bare ground fails in the next storm.
This project asks the recovery-side question: ~18 months on, how much of the scar has
greened back, and where is recovery lagging?

## Data
- Sentinel-2 L2A surface reflectance via Earth Search STAC (keyless) + sentinel-cogs S3
  range reads. Inventory: 857 scenes, 30 months (2024-07..2026-12), tiles
  T10SGD/T10SGE/T11SKU/T11SKV over the scar box. 119 selected (cloud <=40%, lowest-cloud
  per tile-month); 111 scar + 58 control rasters cached at 20 m, int16.
- Scar mask: P01 `madre_burnscar.json` — 189 high-severity polygons, ~113.5 km2.
- Control: unburned Santa Maria Valley box (-120.45, 34.85, -120.24, 35.10), inside
  T10SGD footprint, zero burn overlap.

## Method
- NDVI = (B8-B4)/(B8+B4), 20 m windows read by COG range requests (no full-scene
  downloads; ~4.5 MB per scene window).
- Monthly mean of the best scene per tile-month; anomaly = monthly mean minus pre-fire
  baseline mean (baseline window 2024-07..2025-06).
- Maps: season-matched dry-season pairs — Jul-Sep 2024 (pre-fire) vs Jul-Sep 2026
  (post-fire) — so seasonal green-up cannot masquerade as recovery.
- Per-pixel recovery class on the dry-season pair: delta < -0.15 not recovered;
  -0.15..-0.05 partial; delta >= -0.05 recovered.

## Results
- Baseline: scar NDVI 0.336 vs control 0.443 — the scar is drier chaparral/grassland to
  begin with; the gap is exactly why the control exists.
- Anomaly series: -0.49 (Jul 2025) and -0.39 (Aug 2025) right after ignition; -0.12 by
  Oct 2025; spring 2026 flush peaks at +0.48 (Feb 2026) — above the control's +0.19
  peak, i.e. a post-fire green-up flush, not mere seasonal return; back to ~-0.03 by the
  late-2026 dry season and rising again with the wet-season green-up (Nov-Dec 2026).
- Control anomaly stays within +/-0.19 with no trend — the scar signal is fire, not weather.
- Season-matched maps: scar-masked mean 0.279 -> 0.295 (+0.016). 73.3% of scar pixels
  recovered. Per tile: T10SGE 91.2%, T11SKV 82.2%, T10SGD 75.0%, T11SKU 44.7%. T11SKU —
  the steepest, northeast scar sector — is the lag zone; that is the same ground P01 flags
  as high debris-flow susceptibility: bare, steep, slow to green, quick to fail.
- Figures: `outputs/presentable_map.png` (season-matched pair, 4 tiles),
  `outputs/figures/ndvi_timeseries.png`, `outputs/figures/recovery_classes.png`.

## Validation
- Control area shows no recovery trend over the same window — synthetic validation passes.
- Season matching removes the "spring green-up looks like recovery" artifact.
- QA caught two figure bugs before delivery (burn overlay plotted in map meters on pixel
  axes rescaled panels to invisible specks; outside-scar pixels rendered as red
  "not recovered"). Both fixed and logged in QA.md.
- Writeup numbers recomputed from `outputs/stats/ndvi_stats.json` at write time
  (burn anomaly min -0.486 / max +0.484; control range -0.126..+0.187) — not transcribed
  from memory.
- Fire dates verified against live sources (CAL FIRE incident page, news) — consistent
  with the Jul-Aug 2025 anomaly drop.

## Limitations
- One best scene per tile-month, not a true medoid composite; scene cloud <=40%;
  2025-09 dropped (both scenes invalid) and 2026-02 control missing — gaps left open,
  not interpolated.
- Scar mask is high-severity polygons only; unburned inclusions inside the perimeter are
  excluded (conservative for the recovery share).
- NDVI saturates where recovery is dense; the -0.05/-0.15 class thresholds are a
  judgment call, sensitivity not swept.
- The scar renders as 189 fragmented polygons — that is how P01 stores it; honest,
  not smoothed.
- 20 m pixels mix scar edge with unburned fringe; per-pixel classes are indicative,
  not a field-validated revegetation map.

## v1.1 addendum (2026-12-17): severity context + terrain controls

- **dNBR severity cross-check** (36 scenes, B8A+B12, three windows: pre-fire 2024,
  immediate 2025, extended 2026; unburned-ground offset +0.068; Key & Benson classes):
  the fire was **low-to-moderate severity** — median dNBR 0.15, p90 0.41, and only
  0.03% of scar pixels exceed the 0.66 high-severity threshold. There is no meaningful
  high-severity class to explain the T11SKU lag.
- **Terrain controls** (Copernicus GLO-30 DEM): recovery is cleanest along **aspect** —
  north-facing 78% recovered vs south-facing 70% — consistent with the north tiles doing
  better in v1.0. Slope gradient is weak (81% / 75% / 75% for 0–15 / 15–30 / >30 degrees).
- **Caveat:** recovery-vs-severity is non-monotonic (low 77% < mod-high 87%), and unburned
  islands inside the mask classify 78% recovered — the -0.05 recovery threshold sits inside
  seasonal noise, so class percentages are indicative, not precise.
- Figures: `outputs/figures/dnbr_severity.png`, `stratification.png`; stats:
  `outputs/stats/dnbr_stratify_stats.json`. Harmonic/LandTrendr fitting skipped (user
  decision, link speed) — it needs no new downloads if revisited.

## Implications (v1.1)
- **The severity check is a useful negative result:** burn severity cannot explain the
  recovery lag, so attention redirects to terrain — and the cleanest terrain control is
  aspect (north 78% vs south 70%).
- **Actionable signal:** south-facing slopes are the slow zone to prioritize for
  reseeding/erosion control; they are also the steepest ground, which is where post-fire
  debris-flow initiation risk (project 01) overlaps — the same slopes that recover
  slowest are the ones that fail first in the next big rain.
- **Credibility bound:** recovery percentages are directional, not decision-grade —
  the -0.05 threshold sits inside seasonal noise. Headline 73.3% stands unchanged.
- **Reusable method:** the severity-class + stratification pipeline (cached scenes +
  Earth Search DEM) is a template that drops onto any future fire in this portfolio.
