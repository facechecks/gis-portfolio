MADRE NDVI REVEGETATION — change detection on the fire scar (project 05)
====================================================================
Axis: EO time series + cloud processing (attacks the "no time dimension" blind
spot; P01 = where ground is weak, P04 = is it happening now, P05 = how is the
land recovering over time). Ties directly to P01's scar GeoJSON.

STATUS: v1.2 COMPLETE (2026-12-17). v1.2 = figure audit: map figures rebuilt with geographic
2x2 tile layout, lat/lon ticks, 10 km scale bars, north arrows, scar perimeter outline, per-tile
% titles, UTM-km axis labels (stats unchanged). v1.1 adds dNBR severity cross-check (36 B8A+B12 scenes,
Key & Benson classes, unburned offset +0.068; fire was low-to-mod severity, >0.66 = 0.03%) and
slope/aspect stratification from Copernicus GLO-30 DEM (north 78% vs south 70% recovered;
slope gradient weak). Harmonic/LandTrendr fit skipped by user (link speed). Figures:
dnbr_severity.png + stratification.png; stats dnbr_stratify_stats.json.
v1.0 (2026-12-17): Data path: Earth Search STAC (keyless) ->
sentinel-cogs S3 range reads (Planetary Computer blobs block anonymous access;
M2M Landsat noted as fallback, not needed). 119 scenes fetched (111 scar + 58 ctrl
rasters, 20 m int16 cache), monthly anomaly series + control validation done,
season-matched baseline-vs-post maps + per-pixel recovery classification done
(73.3% of scar pixels recovered; T11SKU lags at 44.7%), writeup pair done.
Remaining: repo assembly (HOLD — one monorepo after P06).

FILES:
  outputs/presentable_map.png      season-matched NDVI pair, Jul-Sep 2024 vs Jul-Sep 2026, 4 tiles
                                   (geographic layout; byte copy of figures/ndvi_maps.png, kept in sync)
  outputs/figures/ndvi_timeseries.png   monthly NDVI anomaly, scar vs unburned control
  outputs/figures/recovery_classes.png  per-pixel recovery classes (3 classes, scar-masked)
  outputs/stats/ndvi_stats.json    monthly burn/ctrl means + baselines
  outputs/writeup.md / outputs/writeup_layman.md
  outputs/figures/dnbr_severity.png   dNBR severity + recovery class panels (v1.1)
  outputs/figures/stratification.png  % recovered by severity / slope / aspect (v1.1)
  outputs/stats/dnbr_stratify_stats.json  offset, severity %, stratified recovery (v1.1)
  scripts/fetch_ndvi.py            STAC scene selection + COG range-read cache (12 workers)
  scripts/ndvi_stats.py            monthly means, anomaly, timeseries figure, stats json
  scripts/ndvi_maps.py             season-matched composites + recovery classes
  scripts/dnbr_stratify.py         dNBR severity + DEM slope/aspect stratification (v1.1)
  outputs/raw/                     cached inputs: stac_scenes.json, ndvi_20m/, ndvi_ctrl_20m/, logs

RUN (system Python, from this folder):
  python scripts/fetch_ndvi.py    # ~16 min on slow link; skips already-cached rasters
  python scripts/ndvi_stats.py
  python scripts/ndvi_maps.py
python scripts/dnbr_stratify.py   # v1.1: needs ~6 min first run (36 scenes); cached after

QA.md / CHANGELOG.md at root; nondeliverables/ local-only.
