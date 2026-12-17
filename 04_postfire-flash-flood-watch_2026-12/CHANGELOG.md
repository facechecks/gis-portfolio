# CHANGELOG — Post-fire Flash-flood Watch

## 2026-12-17 — project started (scaffold)
- Folder per conventions (README/CHANGELOG/QA + outputs/scripts/nondeliverables).
- Endpoints verified LIVE keyless (2026-12-17):
  * USGS OGC API: https://api.waterdata.usgs.gov/ogcapi/v1/collections
    (daily / continuous / latest-daily / monitoring-locations / peaks /
    time-series-metadata); items accept f=json + bbox + datetime + limit.
    Live provisional daily data returned for USGS-11136710 in bbox.
  * Legacy NWIS uv/dv paths 403/HTML — DO NOT use (trap recorded).
  * api.waterdata.usgs.gov non-OGC paths 404 (trap).
  * Open-Meteo archive API 200 keyless (hourly precipitation, 1940+).

## 2026-12-17 (consolidation)
- Duplicate scaffold folder removed; canonical folder is 04_postfire-flash-flood-watch_2026-12
  (user-created name wins; toolboxes updated to match).
