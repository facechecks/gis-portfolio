# QA methodology — Madre post-fire debris-flow susceptibility

Every claim below was verified by a named check. Order of layers: data -> mechanism
-> outputs -> figure. Nothing ships that a check could have caught.

| Check | Method | Result |
|---|---|---|
| Perimeter authenticity | Acreage filter vs known certified size | PASS — decoys ("La Madre", NV) rejected; 80,779 ac kept |
| Burn-scar geometry validity | Null/empty geometry scan | PASS — invalid polygons skipped |
| DEM coverage | Visual QA screenshot of scar on terrain (QGIS bridge) | **FAIL caught** — first run used tile at 34-35 N; rebuilt window from n36w121+n36w120; invalid run preserved in nondeliverables/ |
| Mechanism correctness | Synthetic known-answer test (ascending AUC) | **FAIL caught** — scores were inverted; fixed; now AUC 1.000 |
| Ranking behavior | Internal consistency: slope of high vs low class cells | PASS — 17.0 deg vs 4.5 deg; high classes on steep ground |
| Wetness coupling | Hollows vs ridges inspection in TWI-modulated FS | PASS after fix — convergent cells rank wettest (coupling bug caught and fixed) |
| Event cross-check | Nov 2026 AR sites geocoded vs model output | PASS (negative) — documented failures are urban/culvert, outside scar; model correctly does not flag them; recorded as limitation |
| Outputs integrity | outputs/ file inventory + GeoJSON feature count | PASS — 2 high-class polygons; rasters readable |
| Scar GeoJSON CRS (external report) | Report verified true: file declared EPSG:32611 but held pixel coords (x 19–1086, y 74–802 → lat ≈ 0 read as UTM). Rebuilt from class raster + burn scar with geotransform; script patched | **FAIL caught & fixed** — rasterized rebuild vs truth mask: 0/59,028 cells missed, 0 leaked; bounds 35.03–35.22 N; invalid original quarantined in nondeliverables/ |
| Figure legibility | Visual QA of presentable_map.png | **Iterated** — compass clipping, inset/colorbar collision, label halos, trail weight all caught by eye and fixed |

Residual risks (disclosed, not hidden): 30 m resampled grid; binary severity proxy;
static ru parameters (no event rainfall); validation is mechanism-level, not event
replication. See writeup.md Limitations.
