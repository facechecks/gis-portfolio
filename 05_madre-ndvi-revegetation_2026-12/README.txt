MADRE NDVI REVEGETATION — change detection on the fire scar (project 05)
====================================================================
Axis: EO time series + cloud processing (attacks the "no time dimension" blind
spot; P01 = where ground is weak, P04 = is it happening now, P05 = how is the
land recovering over time). Ties directly to P01's scar GeoJSON.

STATUS: v0.0 SCAFFOLDED (2026-12-17). Data path VERIFIED: Microsoft Planetary
Computer STAC (planetarycomputer.microsoft.com/api/stac/v1/search) is KEYLESS
and returns Sentinel-2 L2A scenes over the scar bbox (250 items in window
2025-07-04..2026-12-17 on first probe). Fallback: USGS M2M (Landsat, also
keyless) if S2 coverage is too sparse.

PLAN:
  1. fetch_scenes.py — paginated STAC search, sentinel-2-l2a, scar bbox,
     2024-01 (pre-fire baseline) .. present; cache scene list to outputs/raw/.
  2. composite.py — monthly medoid composites (B4/B8 surface reflectance),
     cloud filter (<70%), snow/shadow flag handling; cache composites.
  3. ndvi.py — NDVI = (B8-B4)/(B8+B4) per pixel inside scar mask (from P01
     madre_burnscar.json) + an unburned CONTROL area for synthetic
     validation (control must show no recovery trend).
  4. stats/map — pre-fire baseline vs post-fire series: mean NDVI anomaly
     through time, per-pixel recovery classification, dNBR-style severity
     cross-check if pre-fire pairs allow.
  5. writeup pair (md + layman) + verdict-colored figure series.
RULES: cached-inputs (scenes/composites under outputs/raw/), scripts saved,
QA.md per check, nondeliverables/ local.
