# QA — P06 (stub; methodology filled at build)
- Tile selection: scar polygon union (188 polygons, ~128 km2) vs STAC bboxes via shapely;
  strict vs buffered counts recorded in tiles_*.json.
- Download QA 2026-12-17: 44/44 tiles (missing=0, extra=0 vs zones.json), 1.3 GB, 0 fail;
  per-zone files A:15 B:16 C:13 (shared tile stored once); no .part leftovers.
- 2026-12-17 pre-run checks: class-2=ground verified on data (bin-min envelope test);
  geoid API live (zone A delta −0.003 m); 2018=Albers / 2023=UTM 11N coord ranges read;
  derive_dems.py written, NOT executed; 3 TODOs logged (common diff grid, morph
  transform, dead placeholder) — fix before first run.
- Pending: LAS header checks (CRS/geoid per epoch), vertical datum reconciliation plan,
  derivative sanity checks, synthetic known-answer test, figure QA per toolbox recipe 4.2.
