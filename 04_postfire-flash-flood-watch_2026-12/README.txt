POST-FIRE FLASH-FLOOD WATCH — live hydrology automation (project 04)
====================================================================
Live-data axis: USGS Water Data OGC APIs (keyless) + Open-Meteo precipitation
-> Gumbel exceedance stats vs historical record -> verdicts, alert flag,
auto-generated report + map. Ties P01 (scar/susceptibility context).

VERSION/STATUS: v1.0 LOCAL COMPLETE (2026-12-17). Automation done locally:
watch runner tested live, run_watch.bat works, Windows Task Scheduler entry
'P04_flashflood_watch' daily 07:00 (interactive logon mode). GitHub Actions
workflow staged (.github/workflows/watch.yml) — deploy HOLD with repo strategy.
Fire anchor: Madre Fire, discovered 2025-07-02, 80,779 ac (CAL FIRE).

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
  scripts/run_watch.bat      wrapper (logs to outputs/watch_run.log)
  .github/workflows/watch.yml staged Actions cron (deploy HOLD)
  outputs/raw/               cached inputs (reproducibility; ~12 MB, committed)
  nondeliverables/           probes (gitignored)

RUN
  python scripts/cache_daily.py && python scripts/cache_precip.py
  python scripts/exceedance.py && python scripts/make_report.py
  python scripts/watch.py            # live verdicts (no cache needed)
