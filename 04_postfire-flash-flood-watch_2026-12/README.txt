POST-FIRE FLASH-FLOOD WATCH — live hydrology automation (project 04)
====================================================================
Live-data axis: USGS Water Data OGC APIs (keyless) + Open-Meteo precipitation
-> Gumbel exceedance stats vs historical record -> verdicts, alert flag,
auto-generated report + map. Ties P01 (scar/susceptibility context).

VERSION/STATUS: v1.4 LOCAL COMPLETE (2026-12-17). Hybrids documented: rain
thresholds hybrid (fire-specific 1h + Cannon regional 6/24h, section below);
status map layout finalized (full-height map + wrapped soil panel). Version
history: v1.0 local automation -> v1.1 rain trigger layer -> v1.2 hybrid
thresholds -> v1.3 map/soil panel -> v1.4 layout + provenance audit. Automation
done locally:
watch runner tested live, run_watch.bat works. Local Windows Task Scheduler
entry 'P04_flashflood_watch' (daily 07:00) ran 2026-12-17..19, then was
RETIRED 2026-12-19 (task unregistered) — scheduling moved fully to GitHub
Actions (.github/workflows/watch.yml, 14:15 UTC daily, commits refreshed
outputs back to master so the Pages status map self-updates). run_watch.bat
is kept as a manual-convenience wrapper only (no scheduler entry exists).
Fire anchor: Madre Fire, discovered 2025-07-02, 80,779 ac (CAL FIRE).

RAIN TRIGGER THRESHOLDS — HYBRID PROVENANCE (adopted 2026-12-17):
  1h  = 32.4 mm  FIRE-SPECIFIC: Madre PWFDF v1.0 median R60_50 (USGS ScienceBase
        item 6877ae1ad4be025a49208c2e, CC0; cached outputs/raw/
        madre_median_thresholds.csv). 50% level chosen over 75% (43.5 mm).
        PWFDF 15/30-min bars not evaluable — Open-Meteo precip is hourly.
  6h  = 24.8 mm  REGIONAL: Cannon et al. (2011) San Gabriel Magnitude-I lower
  24h = 49.7 mm           bound (A = 0.4*D^0.5 in). No fire-specific long-duration
        bars exist, so 6/24h stay regional; layer flagged INDICATIVE.
  Context: fire-specific 1h bar is ~3x the regional 1h lower bound (10.2 mm).
  Full table + caveats: outputs/writeup.md ("Rainfall trigger layer" section).

GAGES (4 of 7 candidates; others dropped — verified no 00060 records):
  11136800 Cuyama R bl Buckhorn Cyn   886 km2  anchor    2005-2026 unbroken
  11136600 Santa Barbara Cyn          41 km2   anchor    2009-2026 unbroken
  11136710 Cuyama R nr New Cuyama     739 km2  secondary record from 2021-10
  11138500 Sisquoc R                  282 km2  historical-only (607-day gap,
                                                record ends 2026-02-26)

FILES
  scripts/cache_daily.py     daily discharge 2005-2026 -> outputs/raw/
  scripts/cache_precip.py    Open-Meteo precip 1950-2026 -> outputs/raw/
  scripts/exceedance.py      annual-max Gumbel stats -> outputs/exceedance_stats.json
  scripts/make_report.py     -> outputs/report.md + outputs/status_map.png
  scripts/watch.py           LIVE runner: latest values vs quantiles ->
                             outputs/watch_status.json + watch_log.md +
                             verdict-colored status_map.png (re-rendered each run);
                             exit 0 normal | 1 alert >=T2 | 2 fetch failure
  scripts/run_watch.bat      manual wrapper (logs to outputs/watch_run.log);
                             local Task Scheduler entry retired 2026-12-19
  .github/workflows/watch.yml repo-root Actions cron — LIVE (14:15 UTC daily,
                             auto-commits refreshed outputs; deploy done)
  outputs/raw/               cached inputs (reproducibility; ~12 MB, committed)
  nondeliverables/           probes (gitignored)

RUN
  python scripts/cache_daily.py && python scripts/cache_precip.py
  python scripts/exceedance.py && python scripts/make_report.py
  python scripts/watch.py            # live verdicts (no cache needed)
