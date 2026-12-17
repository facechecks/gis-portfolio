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

## Status
v1.0 LOCAL COMPLETE (2026-12-17): live runner tested, scheduled locally, cloud
workflow staged. Current state (2026-12-17): quiescent — all four gages below
T2; Cuyama bl Buckhorn Cyn receding at ~1.5 cfs after the Dec 1 AR peak.
