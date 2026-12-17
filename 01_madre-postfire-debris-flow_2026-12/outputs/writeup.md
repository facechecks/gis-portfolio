# Madre Fire — post-fire debris-flow susceptibility map

## Why this map
The Madre Fire (80,779 ac, San Luis Obispo County, CA) stripped vegetation from
steep ground. The next atmospheric-river storm concentrates runoff on those bare
hillslopes, and debris flows initiate in convergent, wet hollows — then travel
down channels. The purpose of this map is to answer two questions a land manager
cares about: **where inside the scar does slope failure initiate**, and **what does
it threaten** — the river network (Cuyama River and its tributary streams) and the
trails/4wd tracks that cross or run alongside channels. The final figure overlays
the susceptibility classes on hillshade with rivers (Cuyama River, ESRI/NHD streams)
and OSM trails drawn on top, and the high-class polygons ship as GeoJSON so field
crews can walk them.

## Question
Where within the Madre Fire scar is hillslope failure most likely during
atmospheric-river rainfall, how much does wildfire increase that susceptibility,
and which channels and trails sit downstream of the worst ground?

## Data
- Perimeter: WFIGS certified, 80,779 ac (tiny decoy features filtered by acreage).
- Burn severity: SLO County high-severity scar polygons, 113.5 km2.
- DEM: USGS NED 1/3 arc-sec (~10 m) fetched remotely via GDAL /vsicurl range reads
  (tiles ~457 MB each; only the fire window pulled) -> 30 m UTM 11N window.
- Rivers/trails for the figure: Cuyama River, ESRI/NHD stream network, OSM
  trails/4wd tracks.
- Event context: AR 18-19 Nov 2026 (news: streets/creeks flooded, Avila Beach and
  Grover Beach inundation, SLO street sinkhole from culvert failure).

## Method
30 m grid. D8 steepest-descent routing -> TWI (where water converges). SHALSTAB
infinite-slope factor of safety: pre-fire c=5 kPa, ru=0.50; post-fire c=1.5 kPa
(cohesion loss), ru=0.75; both wetness-modulated by TWI (ru += 0.04 per unit above
TWI 8, capped 0.95). Classes: FS<1.0 very high, <1.25 high, <1.5 moderate, else low.
High classes clipped to scar -> GeoJSON.

## How the map was built (the part that mattered)
The map is only as good as the bugs it survived. Each was caught by a check, not
by luck:
- **Wrong-DEM-tile bug:** the first real run used a tile covering 34-35 N — hundreds
  of miles off. A visual QA screenshot caught it; the window was rebuilt from the
  correct remote COGs (`n36w121`+`n36w120`) via range reads. The invalid run is kept
  in `nondeliverables/` as evidence the QA loop works.
- **Inverted synthetic test:** the unit test scored AUC 0.000 (worse than random) —
  the ranking was backwards. Fixed; the test now passes at AUC 1.000.
- **Slope-only ranking:** without the TWI-pore-pressure coupling, FS ranked cells by
  steepness alone and could not identify hollows — the actual initiation zones. The
  r_u(r_u = base + 0.04*(TWI-8)) coupling fixed that.
- **Data traps:** same-name "La Madre" decoy perimeters in Nevada (filtered by
  acreage), null-geometry scar polygons (skipped), a GeoDataFrame.simplify bug that
  silently dropped columns (fixed).
- **Figure iterations:** compass arrows clipped to bare "N" (moved inside the axes),
  a locator inset colliding with the colorbar (location moved to the subtitle),
  labels unreadable on dark terrain (white halos), trails too faint (white, thicker,
  dashed). Final figure: `outputs/presentable_map.png`.

## Results
- FS min/median/max: 0.22 / 3.15 / 54.86. Window classes: 6.0% very-high, 7.4%
  high, 8.5% moderate, 78.0% low.
- Within the scar: 65.6% of cells high/very-high post-fire.
- High-class cells sit on steep ground: mean slope 17.0 deg vs 4.5 deg (low class).
- 2 high-susceptibility polygons clipped to scar (GeoJSON) — the ground to walk
  before the next storm, with rivers and trails shown for context.

## Validation
- Synthetic test: AUC 1.000 (mechanism behaves correctly on constructed data).
- Nov 2026 events geocoded: SLO sinkhole (Mission St, 67 m, ~3.2 deg), Avila Beach
  flood (coastal), Grover Beach (~18 m, ~1.4 deg). All lowland/urban, outside the
  scar - documented failures are culvert/urban flooding, a different process from
  post-fire slope debris flow. The model correctly does not flag them.

## Limitations
- 30 m working grid resampled from a 10 m source.
- Binary severity proxy (high-severity scar only).
- Static ru parameters; no event-specific rainfall intensity.
- Documented AR events are not spatially coincident with the scar; validation is
  internal-consistency + mechanism-level, not event replication.

Run: python madre_debrisflow.py --dem dem_window.tif --perimeter madre_perimeter_raw.json --scar madre_burnscar.json --out outputs
