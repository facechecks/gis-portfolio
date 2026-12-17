Madre Fire post-fire debris-flow susceptibility project

VERSION: v1.0.1 — 2026-12-14 (COMPLETE; display audit 2026-12-17)
Changelog:
- v1.0.1 2026-12-17: figure display audit — added source/date annotation line
  under the legend (margin text only, map data untouched); two suspected
  finishing defects disproved by measurement (labels already in margin,
  compass N already halo'd). See CHANGELOG.md.
- v1.0 2026-12-14: complete — real-data run, validation, final portfolio
  figure (outputs/presentable_map.png).
- Pre-release 2026-12-14: wrong-DEM-tile bug caught by the QA loop and fixed;
  pipeline debugged (inverted AUC, r_u/TWI coupling, perimeter decoy filter,
  GeoJSON export bugs).

PORTFOLIO BLURB:
Post-fire debris flows are among California's deadliest secondary hazards, but
predicting where they initiate means combining fire severity, hillslope
hydrology, and storm physics. For the Madre Fire (San Luis Obispo County), I
built a reproducible 30 m SHALSTAB factor-of-safety pipeline - D8 routing,
TWI-modulated pore pressure, fire-reduced cohesion - that flags 65.6% of scar
cells as high/very-high susceptibility, with high classes concentrating on
~17-degree slopes. The pipeline ships with a synthetic unit test (AUC 1.000),
a visual QA loop that caught and corrected a wrong-DEM-tile bug, and certified
WFIGS/county data ingested via remote range reads. Deliverables: susceptibility
map, high-class GeoJSON for field crews, and a writeup with validation and
limitations.

STATUS (2026-12-14): COMPLETE. Pipeline runs on real data:
FS 0.22 / 3.15 / 54.86 (min/median/max); classes 6.0% very-high / 7.4% high /
8.5% moderate / 78.0% low; GeoJSON has 2 high-class polygons clipped to the
scar; synthetic test PASSES (AUC 1.000). outputs/ is valid.
All QA/history artifacts live in nondeliverables/ (old wrong-tile bug
screenshots, superseded tile, invalid outputs, QGIS layout export).

Files:
- madre_debrisflow.py : pipeline. D8 routing, slope/curvature/TWI, SHALSTAB
  FS pre/post-fire (r_u wetness-modulated by TWI), classes, GeoTIFFs,
  hillshade+FS figure, high-class GeoJSON clipped to scar, synthetic test.
- dem_window.tif : 30 m UTM-11N DEM window over the fire, built from remote
  prd-tnm current/ COGs (n36w121 + n36w120, 1/3-arc-sec ~10 m, NAD83,
  nodata -999999) via GDAL /vsicurl range reads - no full download (tiles are
  ~457 MB each). Keys: StagedProducts/Elevation/13/TIFF/current/nXYwZZ/
  USGS_13_nXYwZZ.tif (flat paths and .tif.gz both 404). Tiles named by NW
  corner: nXYwZZ covers lat (XY-1)->XY, lon -ZZ->-(ZZ-1).
- nondeliverables/n35w121.tif : superseded wrong tile (34-35 N); kept for reference.
- madre_perimeter_raw.json : certified WFIGS perimeter. Decoys (tiny "La
  Madre", Clark County NV) auto-filtered via poly_GISAcres > 1000. Real:
  80,779 ac, SLO County.
- madre_burnscar.json : SLO County high-severity scar polygons (113.5 km2);
  null/empty geometries skipped by script.
- nondeliverables/qa_real_dem.png : QGIS QA of valid run - scar on real terrain.
- validation_points.geojson : Nov 2026 AR event sites (SLO sinkhole, Avila Beach,
  Grover Beach) - geocoded; all lowland/urban, outside scar.
- writeup.md : question -> data -> method -> results -> validation -> limitations.
- CHANGELOG.md : dated history of the build (bugs fixed, QA catches, figure iterations).
- QA.md : QA methodology — every check, method, result, residual risks.
- nondeliverables/qa_wrong_dem_coverage.png : old screenshot proving the tile bug (history).
- outputs/ : fs_postfire.tif, fs_prefire.tif, susceptibility_classes.tif,
  twi.tif, slope.tif, high_susceptibility_scar.geojson, fs_map.png,
  presentable_map.png (final portfolio figure: hillshade + classes, compass,
  scale bar, location in subtitle, white-haloed labels, source/date annotation).

Run synthetic test: python madre_debrisflow.py --synthetic
Real run:
  python madre_debrisflow.py --dem dem_window.tif --perimeter madre_perimeter_raw.json --scar madre_burnscar.json --out outputs

To rebuild dem_window.tif from remote sources: open each tile via
/vsicurl, range-read the fire window (out_shape ~1/3 res), wrap in a
MemoryFile with the window transform, reproject to UTM 11N 30 m, combine,
write GTiff. See toolbox for the snippet.

See gis_portfolio_toolbox.md in AI Tools folder for method spec,
environment facts, and the live QGIS MCP bridge (localhost:9876).
