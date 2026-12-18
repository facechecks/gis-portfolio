# CHANGELOG — P06 LiDAR morphometry
- 2026-12-17: Scoped; coverage verified (10 workunits over scar bbox); user approved PLAN B
  (both epochs). Scaffolded folder; cached VPCs + download links (rockyweb, keyless);
  scripts/select_tiles.py: 337 tiles (2018) / 144 tiles (2023) over scar+400 m buffer.
- 2026-12-17: Zones finalized (A=3315 both-epoch, B=2925+2857 both-epoch, C=3111 2018-only
  optional) → outputs/raw/zones.json + figures/zones_qa.png (QA'd vs excerpt).
- 2026-12-17: Bulk LAZ download COMPLETE — scripts/download_laz.py (8 workers, resume,
  log): 44/44 tiles, 0 fail, 1.3 GB → outputs/raw/laz/{A,B,C}/. Verified against zones.json
  (missing=0, extra=0). Zone A modern tiles ~169 MB each (Gaps_3 workunit path, HEAD-verified).
  Portfolio audit fix committed b0ee1c4 (P05 root PNGs → nondeliverables; .gitignore).
- 2026-12-17 (PAUSE): pipeline defaults approved (Albers→EPSG:32611 grid, 1 m, ground
  class 2, per-zone geoid delta); facts verified (class semantics, geoid API, coord
  ranges); scripts/derive_dems.py written but NOT run — three TODOs logged in toolbox
  before first execution (common diff grid, morph transform, dead placeholder).
