# Post-fire Flash-flood Watch — writeup

## Why this project
Wildfire strips vegetation and changes rainfall-runoff response: bare, water-
repellent soils concentrate runoff, and post-fire basins produce flash floods
at flows far below their pre-fire records. P01 mapped WHERE the ground fails;
this project watches WHETHER the streams are actually responding — live, on a
schedule, with no human in the loop. It is the portfolio's live-data/automation
axis: APIs, time series, statistics, and a pipeline that runs itself.

## Question
Are the fire-impacted watersheds of SLO County currently approaching record-
level streamflow? How do live USGS discharges compare with Gumbel-fitted
historical quantiles, and what has rainfall done since the fire?

## Data
- USGS Water Data OGC APIs (keyless): daily/continuous discharge (00060/00003),
  approved + provisional values, qualifiers.
- Four gages of 7 candidates (others dropped after verifying no 00060 records):
  - 11136800 Cuyama R bl Buckhorn Cyn — 886 km2, anchor, 2004-2026 unbroken.
  - 11136600 Santa Barbara Cyn nr Ventucopa — 41.2 km2, anchor, 2009-2026.
  - 11136710 Cuyama R nr New Cuyama — 739 km2, secondary, record from 2021-10.
  - 11138500 Sisquoc R — 282 km2, historical-only: offline Apr 2024-Dec 2025
    (607-day gap spanning the whole post-fire period), record ends 2026-02-26.
- Open-Meteo archive precipitation 1950-2026 at gage centroids.
- Fire anchor: Madre Fire, discovered 2025-07-02, 80,779 ac (CAL FIRE).
- Cached inputs in `outputs/raw/` (~12 MB, committed) for reproducibility.

## Method
- Annual-maximum series per water year (Oct-Sep); Gumbel fit on approved+
  provisional values; DRY/ZEROFLOW nulls excluded — never counted as zero.
- Quantiles T2/T5/T10/T25/T50 per gage (`exceedance_stats.json`):
  anchors 11136800 = 1269/2649/3562 cfs, 11136600 = 191/383/510 cfs.
- `scripts/watch.py` (LIVE): fetches latest values, compares to T2/T5 ->
  verdict BELOW T2 / ALERT; renders verdict-colored status map; exit codes
  0 normal / 1 alert / 2 fetch failure. Log + JSON + map appended each run.
- Precip context: rolling 24-h/72-h maxima since 1950 + post-fire maxima.

## Rainfall trigger layer (v1.1, 2026-12-17)
Leading indicator paired with the gage-response layer. Per basin centroid:
Open-Meteo hourly precipitation (past 2-day reanalysis + 3-day forecast);
rolling 1/6/24-h sums, max per window. HYBRID provenance (adopted 2026-12-17:
fire-specific 1h bar + regional Cannon 6/24h bars — Cannon remains in use for
the long durations because no fire-specific long-duration bars exist):

| window | EXCEEDED | APPROACHING (80%) | source |
|---|---|---|---|
| 1h | 32.4 mm | 25.9 mm | FIRE-SPECIFIC: Madre PWFDF v1.0 median R60_50 |
| 6h | 24.8 mm | 19.8 mm | Cannon et al. (2011) San Gabriel lower bound |
| 24h | 49.7 mm | 39.8 mm | Cannon et al. (2011) San Gabriel lower bound |

The fire-specific bar comes from the USGS postfire debris-flow assessment for
the Madre scar (ScienceBase item 6877ae1ad4be025a49208c2e, v1.0 assessed
2025-07-16, CC0; `median-thresholds.csv` cached in `outputs/raw/`). Its 15/30-
min bars (11.3/17.2 mm) are NOT evaluable — Open-Meteo precip is hourly — so
only the 60-min bar is used; the 50% level was adopted 2026-12-17 (user
decision), with the 75% level (43.5 mm) noted as the conservative alternative.
Fire-specific median (32.4 mm/1h) is ~3× the regional 1h lower bound (10.2 mm):
the regional number is a conservative floor, the assessment bar is the design
value for this burn scar. No fire-specific long-duration bars exist, so 6/24h
stay regional (Cannon A = 0.4·D^0.5 in, inches per USGS charts).

Status map (v1.3): widened figure, map shifted left, soil context panel in the
right whitespace — SSURGO dominant component per site via USDA SDA (hydrologic
group, drainage, runoff class, slope -> responsive/buffered at centroid).
Qualitative only; pre-fire; centroid bias stated in the panel header.

Any window crossing its bar sets `rain_alert` -> overall alert + exit 1.
Surfaces in log lines (max vs threshold per window), watch_status.json
(`rain_alert`/`rainfall`), map title line, per-dot sublabels, bottom panel.
Rationale: gages respond AFTER rain; hydrophobic burn scars respond fast,
so the driver layer can flag conditions before the streams move. Thresholds
are indicative — regional empirical, not fire-specific; precipitation is
model output, not gauge observations.

## How it was built (the part that mattered)
- Gage selection was evidence-driven: 7 candidates -> 4, each drop verified
  against the API (no records = dropped, not assumed).
- The coverage gap is the finding: the Sisquoc gage was offline for the entire
  post-fire window — post-fire streamflow in that basin is largely unobserved.
  Stated as Key Finding #1, not buried.
- Qualifier discipline: DRY days excluded from maxima (a dry year is not a
  zero-flow year), provisional values flagged in every verdict.
- Automation layers stack: cache scripts -> stats -> report; live runner with
  exit codes; `run_watch.bat` + Windows Task Scheduler daily 07:00 (local);
  GitHub Actions cron 14:15 UTC staged in YAML (deploy HOLD with repo
  strategy; workflow pip-installs matplotlib so the cloud run renders the map).

## Limitations
- Gumbel on <=23-yr maxima; quantiles indicative, not Bulletin 17B compliant.
- 11136710 quantiles from a ~5-yr record — low confidence, labeled secondary.
- Precip at centroids, not basin-mean; orographic gradients in these ranges.
- Rainfall trigger: model precipitation (Open-Meteo reanalysis/forecast), not
  gauge observations; mixed provenance (fire-specific 1h + regional Cannon 6/24h),
  inches-interpreted regional bars — indicative, not an official warning product.
  Hourly resolution cannot evaluate the fire assessment's 15/30-min bars.

## Status
v1.2 LOCAL COMPLETE (2026-12-17): live runner tested, scheduled locally, cloud
workflow staged; rainfall trigger layer added and upgraded to fire-specific
1h bar (thresholds in the section above). Current state (2026-12-17): quiescent — all four gages below
T2 and all rain triggers BELOW; Cuyama bl Buckhorn Cyn receding at ~1.5 cfs
after the Dec 1 AR peak.
