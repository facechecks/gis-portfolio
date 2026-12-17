POST-FIRE FLASH-FLOOD WATCH — live hydrology automation (project 04)
====================================================================
Live-data automation axis: USGS Water Data OGC APIs (keyless) + Open-Meteo
precipitation -> exceedance stats vs historical record -> auto-generated
report + map, cached archive in PostGIS, scheduled run (GitHub Actions cron
at deploy; local run now). Ties P01 (scar/susceptibility) + P03 (web layer).

VERSION/STATUS: v0.0 — scaffold (2026-12-17). Endpoints verified live keyless.
Next: pick fire-adjacent gages (monitoring-locations bbox query), cache
daily/continuous series + Open-Meteo history, exceedance stats, report/map.

FILES (planned; fill as built)
  scripts/watch.py        fetch -> cache -> stats -> report/map (saved script)
  scripts/fetch_cache.py  cached live inputs under outputs/ (reproducibility)
  outputs/exceedance_report.md / .png   auto-generated watch product
  outputs/*.json|geojson  cached series + gage metadata
  nondeliverables/        probes, superseded artifacts

RUN
  (fill once pipeline built — exact commands, reproducible from cached inputs)

STATUS (2026-12-17): v0.1 LOCAL COMPLETE — gauge selection, caches,
exceedance stats, report.md + status_map.png. Deploy axis (GitHub Actions cron)
HOLD with repo strategy.
