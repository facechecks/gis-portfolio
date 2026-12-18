# GIS Portfolio — five projects built, one planned, one pipeline-to-product arc

Each project moves from raw data → reproducible analysis → a browsable product.
Scripts are saved with every build (reproducibility rule); QA logs record every
check, method, and residual risk; non-deliverables stay local.

| # | Project | Product | Status |
|---|---------|---------|--------|
| 1 | [Madre post-fire debris-flow susceptibility](01_madre-postfire-debris-flow_2026-12/) | SHALSTAB pipeline + susceptibility map + scar GeoJSON | complete |
| 2 | [Sacramento subsidence](02_sacramento-subsidence_2026-12/) | interferometric subsidence analysis | complete |
| 3 | [Madre Landscape Explorer](03_madre-landscape-explorer_2026-12/site/index.html) | interactive web GIS (MapLibre, local tiles) | local-live |
| 4 | [Post-fire flash-flood watch](04_postfire-flash-flood-watch_2026-12/) | live USGS/Open-Meteo watch: Gumbel verdicts + hybrid rain triggers + status map, daily automation | local-automation-live (deploy pending repo strategy) |
| 5 | [Madre scar NDVI revegetation](05_madre-ndvi-revegetation_2026-12/) | Sentinel-2 anomaly series + season-matched recovery maps (73.3% scar recovered; control-validated) | complete (local; repo assembly on HOLD) |
| 6 | *(next)* | — | planned |

Project 3 opens as a live map: hillshade + susceptibility classes + mapped
scar, click-for-class popups. Streams layer dropped (endpoint failures,
documented in its QA.md).

Each project folder carries README.txt (status/run), CHANGELOG.md (build
history), QA.md (executed checks), outputs/ (deliverables), scripts/ (saved
builds).
