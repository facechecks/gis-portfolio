# Sacramento Valley subsidence vs. levee systems — writeup

## Question

The Sacramento Valley is one of the most subsidence-affected regions in the
United States: irrigation and groundwater pumping compact the fine-grained
floodplain soils, and InSAR shows years of cumulative sinking. Meanwhile the
valley's farmland and communities sit behind levees. **Where is ongoing
subsidence overlapping levee systems, and which levees carry the highest
flood-exposure risk from ground sinking?**

## Data

| Source | What | Notes |
|---|---|---|
| TRE ALTAMIRA mosaic via DWR SGMA ImageServer (`gis.water.ca.gov/arcgisimg`) | Cumulative vertical displacement since 2015-06-13 + annual rate; Sentinel-1A, 100 m cells | Units = **U.S. Survey feet** (five-way evidence, QA.md §1). Exported bbox −122.70,37.90,−120.80,40.00 at ~137 m/px (`format=TIFF` + `interpolation=RSP`; the `format=GEOTIFF` trap returns a quantized PNG) |
| National Levee Database (NLD2_PUBLIC_v1 FeatureServer, layers 7/14/17) | 1349 levee centerline segments, 459 systems, 462 leveed areas; FEMA accreditation per area | Paginated `f=json` (geojson export truncates at 8 MiB); Esri compact-geometry expansion needed before load |
| WDL extensometer CSVs (11 stations, ft) | Ground truth for sign + magnitude sanity | QA.md §3 |
| Towill InSAR validation report (28 MB, obtained via UA+Referer workaround) | InSAR accuracy: RMSE 10.41 mm statewide, 21 mm @ 95% | QA.md §3 |
| Published context | PNAS 27 Jul 2026 (doi 10.1073/pnas.2526041123): ~3 ft farmland sinking 2020–22, irreversible, largest near Woodland | Independent corroboration of the hotspot located below |

All free; all fetches reproducible from the exact URLs in CHANGELOG.md.

## Method

1. **Raster QA first.** Units were assumed meters at project start; five
   independent evidence lines (TRE processing report, CalGW Live data
dictionary `VertDispFT` bins, bin-consistency arithmetic, PNAS magnitude,
   extensometer signs) all agree on feet — see QA.md §1. Zero pixels are
   *no measurement* (coherence loss), never averaged as zero subsidence.
2. **PostGIS overlay.** NLD layers loaded into `sacramento_subsidence`
   (PG19 + PostGIS 3.7.0); lengths in `ST_Length(geom::geography)` because
   NLD lengths are degrees. Five loader bugs fixed en route (compact
   geometry, Z-strip, LineString nesting, `execute_values` template,
   `_coords` ordering) — CHANGELOG.
3. **Per-segment subsidence.** Each segment's vertices sampled from both
   rasters; `cumulative_ft` = most negative (extreme) vertex value,
   `rate_ft_per_yr` = mean of valid vertex rates; zero-measurement vertices
   counted separately (`pixels_masked`).
4. **Risk ranking.** `in_leveed_area` = segment intersects any leveed area;
   segments ranked by cumulative displacement; leveed areas ranked by mean
   member-segment subsidence (a segment may fall in several areas).
5. **Scope.** The export bbox also catches Delta/Bay Area segments (San
   Joaquin 363, Contra Costa 94, Marin 54, Sonoma 58, Napa 50…). Rankings
   are scope-filtered to the ten Sacramento Valley counties (Glenn, Tehama,
   Butte, Colusa, Sutter, Yuba, Yolo, Sacramento, Solano, Placer) via a
   token-based `counties` match — composite values like "Colusa, Yolo" are
   handled (an earlier IN-list filter silently dropped RD 0108, caught in QA).
6. **Figure.** Remote DEM window reads (9 USGS 1/3-arc-sec tiles via
   `/vsicurl/`) → hillshade base + displacement classes at alpha 0.65 +
   NLD centerlines (handbook recipes §4.1–4.2).

## Results (Sacramento Valley scope)

- 714 segments in scope; 568 inside leveed areas; 661 with valid subsidence
  pixels. Worst cumulative: **−0.89 ft**; worst rate: **−0.059 ft/yr**.
- **Worst cumulative segments:** RD 0108 River Farms (Colusa/Yolo) −0.89 ft
  (rate −0.046); Cache Creek right/left bank (Yolo) −0.81; Knights Landing
  Ridge Cut U2 (Yolo) −0.71/−0.70; RD 0787 Fair (Yolo) −0.70; Maintenance
  Area 12 (Colusa) −0.41 with the scope's worst *rate-qualified* signal
  (−0.052 ft/yr over 429 valid vertices).
- **Worst-rate segments** cluster on the valley's western edge in Sacramento
  County: Brannan-Andrus LMD at Georgiana Slough −0.059 ft/yr, RD 1601
  San Joaquin River −0.054, Sacramento County Levee 20 −0.053.
- **Leveed areas:** the top subsidence-ranked areas are all **Non-Accredited
  Levee Systems** except one (Laguna West): Cache Creek–RD 2035–Willow
  Bypass (43 sq mi, mean −0.35 ft), Knights Landing U2–Yolo Bypass (−0.29),
  Cache Creek U1/Yolo Bypass U2 (−0.26), Sacramento River west bank (438 sq
  mi, mean −0.25). The Yolo Bypass / Cache Creek / Knights Landing corridor
  is the concentration of risk.
- **Ground-truth agreement:** RD 2035 Conaway (Yolo Bypass) ranks among the
  worst where WDL extensometers independently show subsidence.
- **Published corroboration:** PNAS (2026) puts the largest 2020–22 sinking
  near Woodland — i.e., Yolo County, exactly where this overlay's hotspot is.
- Valley-wide context: 392 of 462 leveed areas are Non-Accredited, 51
  Accredited, 12 Provisionally Accredited (NLD attribute).

## Validation

Full chains in QA.md: five-way unit evidence; Towill RMSE 10.41 mm statewide
(cm-scale noise floor vs. decimal-ft signals); extensometer order-of-magnitude
and sign agreement; DB load counts exact (1349/459/462); geometry validity
(segments and systems 100% valid; 21/462 leveed-area polygons invalid at
source); length spot checks (longest 53.4 km, Sutter Basin — plausible);
county distribution sanity; scope filter corrected after the RD 0108 catch;
figure eyeballed via view_image (QA.md §7).

## Limitations (stated, not hidden)

- 137 m/px raster with interpolated 100 m cells smooths local extremes;
  vertex sampling understates within-segment variability. Rankings are
  **comparative, not absolute**.
- Zero pixels = no measurement (urban/coherence loss), masked throughout;
  absence of signal is not evidence of stability.
- 21 source leveed-area polygons fail `ST_IsValid` (self-intersections);
  intersection-based flags can be slightly affected; ranking unaffected in
  practice (hotspots are well outside them).
- No conformance rating on levee *segments*; FEMA accreditation exists only
  per leveed area (used as context, not a filter).
- InSAR measures surface vertical motion; extensometers measure compaction at
  screen depth — discrepancies expected, used as sanity only.
- `cumulative_ft` is an extreme (min) vertex value; `rate` is a mean — both
  reported so neither statistic is over-read.

## NOTE (deferred — revisit later)
- Portfolio cross-reference idea, not yet applied: a two-line tie between this
  study and the Madre chain (P01/P04/P05) — same question ("where is the ground
  weak?"), different mechanism and timescale (slow compaction behind levees vs
  rapid post-fire failure on steep slopes). Would make the portfolio's
  depth+breath structure read as planned. Deferred by user 2026-12-17; apply
  when the monorepo/repo-assembly pass happens.
