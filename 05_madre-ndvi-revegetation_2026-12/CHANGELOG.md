# CHANGELOG — P05 Madre NDVI revegetation

## 2026-12-17 — scaffold
- Folder created; plan documented in README.txt (option (a) of toolbox 5b: NDVI revegetation inside Madre scar, tying P01).
- Data path verified live: Planetary Computer STAC keyless, sentinel-2-l2a, scar bbox, 250 items in 2025-07-04..2026-12-17 window; M2M Landsat noted as fallback.
- Scene inventory built: per-month STAC queries (PC 'next' link drops body filters — pagination bug avoided by month loop). 857 scenes, 30 months 2024-07..2026-12, 4 tiles (T10SGD/T10SGE/T11SKU/T11SKV) covering scar box; cached outputs/raw/stac_scenes.json.
