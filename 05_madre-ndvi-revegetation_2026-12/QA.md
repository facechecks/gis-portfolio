# QA — P05

- 2026-12-17 scaffold QA: STAC probe POST 200 OK (keyless), 250 items, first scene S2C_MSIL2A_20261216 (cloud 86% — motivates monthly medoid composites + cloud filter, not single scenes).
- Scene inventory QA 2026-12-17: 857 scenes / 30 months / 4 tiles; monthly counts 20-33 (plausible for small box); first attempt via 'next' pagination returned 3000 global scenes (filters dropped) — rejected, month-loop method adopted.

## 2026-12-17 — P05 data path pivot + first NDVI scene
- Planetary Computer blobs now REJECT anonymous access (HTTP 409 "Public access is not
  permitted on this storage account") — S2 STAC search still works but asset downloads fail.
- Pivot (verified): Earth Search STAC (earth-search.aws.element84.com/v1, keyless) ->
  sentinel-cogs S3 COGs (public, range reads). IDs simplified: S2A_11SKU_20240729_0_L2A
  (T-prefix dropped). Assets: red/nir08/scl (scl clouds = 3,8,9,10,11).
- Selection: cloud<=40, best (min cloud, tie earliest) per tile-month -> 119 of 857 scenes.
- Test scene S2B_11SKU_20240704_0_L2A: 20m window read 25.9s, 4.5MB, 0% masked (cloud 0),
  NDVI mean 0.449 / p5 0.134 / p95 0.724, 82% valid — plausible July chaparral/grass.
- Bugs fixed: es_id tile index + T-prefix; Window & unsupported in rasterio 1.5 (manual
  clamp); parenthesization of | vs == on float arrays.
