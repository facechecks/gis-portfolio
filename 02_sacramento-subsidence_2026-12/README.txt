SACRAMENTO VALLEY SUBSIDENCE + LEVEE RISK
==========================================
InSAR time-series analysis (TRE ALTAMIRA / Sentinel-1A, via DWR SGMA) of ground
subsidence across the Sacramento Valley, overlaid with National Levee Database
levee systems and leveed areas to rank flood-exposure risk. Built entirely with
free tools and Python (rasterio) on a local machine; spatial SQL in PostgreSQL/PostGIS.
Key validated fact: displacement raster units are U.S. Survey FEET (five independent
evidence lines — see QA.md), not meters.

VERSION/STATUS: v0.4 — COMPLETE (deliverables). InSAR rasters + NLD levees in
PostGIS; risk overlay ranked, scope-filtered to the Sacramento Valley (worst:
RD 0108 River Farms −0.89 ft; hotspot = Yolo Bypass/Cache Creek/Knights Landing,
all Non-Accredited areas). Writeups + presentable map done. Remaining: GitHub repo
+ landing page (portfolio assembly stage).

FILES
  outputs/total_since_20150613_sacv.tif     cumulative vertical displacement (ft), ~137 m/px
  outputs/annual_rate_mosaic_sacv.tif       annual displacement rate (ft/yr), ~137 m/px
  outputs/dem_sacv_3arcsec.tif              DEM mosaic for the map hillshade (cache)
  outputs/levees_nld_alignment_sacv.geojson NLD levee centerline segments (1349)
  outputs/levees_nld_systems_sacv.geojson   NLD levee systems (459)
  outputs/levees_nld_leveed_areas_sacv.geojson  NLD leveed areas (462)
  sql/01_init.sql           PostGIS schema (segments, systems, leveed areas, results table)
  scripts/load_geojson.py   loads the three NLD layers into the DB (ST_GeomFromGeoJSON)
  scripts/risk_overlay.py   subsidence x levee risk ranking in SQL + raster sampling
  scripts/make_map.py       presentable map: DEM hillshade + subsidence classes + levees
  outputs/writeup.md        question → data → method → results → validation → limitations
  outputs/writeup_layman.md plain-language version
  outputs/presentable_map.png  final portfolio figure
  nondeliverables/  probe rasters, Towill + TRE reports (PDF/text), WDL extensometer CSVs,
                    CalGW Live data dictionary, resource URL list — QA provenance, not deliverables
Overlay results live in the PostGIS DB (sacramento_subsidence), table segment_subsidence.

RUN
  1. Rasters (image-server export, verified recipe):
     python -c "... exportImage?bbox=-122.70,37.90,-120.80,40.00&format=TIFF&interpolation=RSP ..."
     (full commands in CHANGELOG.md)
  2. Levees: NLD2_PUBLIC_v1 FeatureServer layers 7/14/17, paginated f=json (script in CHANGELOG.md)
  3. PostGIS (PG19 + Bundle 3.7.0 installed):
     createdb sacramento_subsidence
     psql -d sacramento_subsidence -f sql/01_init.sql
     set PGPASSWORD, then: python scripts/load_geojson.py
                          python scripts/risk_overlay.py
  4. Map: set PGPASSWORD, then python scripts/make_map.py (fetches 9 DEM tiles via
     /vsicurl — a few minutes; outputs presentable_map.png)
