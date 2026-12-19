# CHANGELOG — Post-fire Flash-flood Watch

## 2026-12-17 — project started (scaffold)
- Folder per conventions (README/CHANGELOG/QA + outputs/scripts/nondeliverables).
- Endpoints verified LIVE keyless (2026-12-17):
  * USGS OGC API: https://api.waterdata.usgs.gov/ogcapi/v1/collections
    (daily / continuous / latest-daily / monitoring-locations / peaks /
    time-series-metadata); items accept f=json + bbox + datetime + limit.
    Live provisional daily data returned for USGS-11136710 in bbox.
  * Legacy NWIS uv/dv paths 403/HTML — DO NOT use (trap recorded).
  * api.waterdata.usgs.gov non-OGC paths 404 (trap).
  * Open-Meteo archive API 200 keyless (hourly precipitation, 1940+).

## 2026-12-17 (consolidation)
- Duplicate scaffold folder removed; canonical folder is 04_postfire-flash-flood-watch_2026-12
  (user-created name wins; toolboxes updated to match).

## 2026-12-17 (v0.1 local)
- Gauge selection: 4 of 7 candidates kept (11136800, 11136600 anchors; 11136710
  secondary; 11138500 historical-only). 11139000/11139350/11136650 dropped:
  no 00060 records (verified per-site scans).
- Caches: outputs/raw daily discharge 2005-2026 (4 gages) + Open-Meteo
  precip 1950-2026 (4 centroids). Scripts: cache_daily.py, cache_precip.py.
- Analysis: exceedance.py -> outputs/exceedance_stats.json (Gumbel annual-max
  quantiles T2/T5/T10/T25/T50, latest-state flags, precip 24h/72h extremes).
- Deliverables: outputs/report.md + outputs/status_map.png (make_report.py).
- QA: map visual check passed; gap/qualifier scan documented (11138500 607-day
  gap; 11136710 DRY nulls excluded from stats).

## 2026-12-17 (audit + runner test)
- Audit: README rewritten to match reality (v0.1, actual scripts/gages);
  watch.py tested live — verdicts sensible (anchors BELOW T2 provisional,
  11136710 DRY, 11138500 expected NO DATA); KNOWN_GAP set prevents false
  exit-2; dead line removed. Toolbox: 429 trap + findings recorded.

## 2026-12-17 (v1.0 local — automation complete)
- run_watch.bat tested (rc 0); Windows Task Scheduler task "P04_flashflood_watch"
  registered daily 07:00 (interactive logon mode).
- .github/workflows/watch.yml staged (daily cron + artifact upload) — deploy HOLD.
- STATUS -> v1.0 LOCAL COMPLETE.

## 2026-12-17 (verdict map)
- watch.py now re-renders outputs/status_map.png each run with verdict colors
  (green <T2, orange >=T2, red >=T5, gray no value/data); graceful skip if
  matplotlib missing. Workflow pip line -> matplotlib. Map QA passed (today:
  anchors green, 11136710 gray DRY, 11138500 gray NO DATA).

## 2026-12-17 — regional basemap context
- scripts/cache_basemap.py: caches Esri World Hillshade z10 mosaic (30 tiles)
  -> outputs/basemap.png + basemap_meta.json (cached-input rule).
- watch.py: basemap under everything at alpha 0.22 ("background noise");
  scar fill alpha 0.20 -> 0.35; dots s=100 -> 160 with black edge — scar and
  gauges stay dominant. Bug caught by visual QA: extent stored [w,s,e,n],
  matplotlib needs [left,right,bottom,top] -> stretched axes; fixed, re-QA passed.
- Basemap alpha 0.22 -> 0.35 (user: terrain context a touch stronger; scar/dots still dominant).
- Basemap alpha 0.35 -> 0.45; scar gets thin dark outline for boundary legibility.
  Alignment check: scar patches hug ridge crests/headwalls (main mass, upper-right
  and right-side patches all on visible relief) — no offset vs hillshade.
- Scar restored to original alpha 0.2 (outline removed); hillshade stays 0.45.
- Scar alpha settled at 0.45 (no outline); hillshade 0.45. Both layers equal weight, dots lead.
- Title gains a definition line: T2/T5 = flow exceeded on avg every 2/5 years (per-gage Gumbel fit).
- Rainfall trigger layer (watch.py): Open-Meteo hourly precip (past 2d + 3d forecast), rolling 1/6/24h totals vs Cannon et al. (2011) San Gabriel A=0.4*D^0.5 in (Magnitude I lower bound; inches per USGS charts). INDICATIVE. Verdicts EXCEEDED/APPROACHING/BELOW; rain_alert feeds alert + exit code; log lines, JSON block (rain_alert/rainfall), map title line + per-dot sublabel + bottom panel.
- Soil-type evaluation: SSURGO considered as qualitative stratification (responsive vs buffered basins), not numeric threshold correction (no validated transfer function). fpac NRCS SSURGO MapServer point query returned 0 features at basin centroids -> context column deferred. USGS PWFDF per-fire collection exists; Madre-specific assessment not confirmed this session -> regional relationships remain primary, re-check pending.
- Writeups document the rainfall trigger: writeup.md gains a "Rainfall trigger layer (v1.1)" section with the EXCEEDED/APPROACHING threshold table (1/6/24h = 10.2/24.8/49.7 mm, 80% bar) + indicative caveats; writeup_layman.md gains a plain-language bullet. Status bumped to v1.1.
- Item 1 RESOLVED: fire-specific thresholds found (ScienceBase 6877ae1a..., Madre PWFDF v1.0, CC0); median-thresholds.csv cached to outputs/raw/. 1h bar adopted = R60_50 32.4 mm (50% level, user decision 2026-12-17); 6/24h remain Cannon 2011 regional; 15/30-min bars not evaluable at hourly resolution (documented). Writeup table + layman bullet updated; status v1.2.
- Soil context integrated (SSURGO via USDA SDA post.rest; T-SQL over HTTP, XML result): outputs/raw/soil_context.json cached; status map widened (14x8), map left, soil panel right (dominant component, hydgrp, runoff class, slope -> responsive/buffered at centroid, qualitative). First layout attempt overlapped suptitle; panel lowered to clear (QA screenshot re-checked).
- Map polish: soil panel widened (0.30 fig-width), fontsize 9 / linespacing 2.2 / double blank lines between sites so panel text spans ~map height; QA screenshot: no overlap, no dead whitespace, exit 0.
- Map squeeze: figure 14x8 -> 14x7; soil panel single blank between pieces (4 line-slots each); linespacing 2.2 -> 1.8. QA: compact, no overlap, exit 0.
- Map expansion (user-directed): axes up into top band (bottom 0.06, top 0.895) and right to 0.70; soil panel pushed to 0.72, fontsize 8.5 / ls 2.3; title fontsize 10 clear of map. QA screenshot verified.
- Header/footer audit (user question: "no longer using Cannon 2011?"): NO — hybrid confirmed current. 1h = fire-specific Madre PWFDF R60_50 32.4 mm; 6/24h = Cannon 2011 San Gabriel regional (24.8/49.7 mm) because PWFDF covers only 15/30/60-min durations. All map header/footer text verified against code (RAIN_MM, COLORS, report.md exists); no outdated info. Hybrid provenance now documented at project level in README.txt (RAIN TRIGGER THRESHOLDS section) in addition to writeup.md table.
- Hybrid provenance propagated to both writeups: writeup.md section renamed "HYBRID provenance" with explicit note that Cannon remains in use for 6/24h (no fire-specific long-duration bars exist); writeup_layman.md bullet expanded to name the hybrid split, the 32.4 mm 1h bar (~3x regional) and Cannon (2011) regional 6/24h in plain language. README.txt section (00245ee) + writeup table complete the documentation chain.
- Audit pass (root + P04): root README.md and index.html now list project 4 (was "4-6 planned"); P04 README.txt status bumped v1.0 -> v1.4 with version history line. Stale "pending" lines in earlier CHANGELOG/QA entries superseded in history (soil context integrated via SDA; PWFDF thresholds adopted) - history left as written, current-state docs corrected.

## 2026-12-19 — scheduling moved fully to GitHub Actions (deploy done)
- Local Task Scheduler entry 'P04_flashflood_watch' (daily 07:00) ran 2026-12-17..19 and was RETIRED today: task unregistered, machine out of the loop. run_watch.bat kept in scripts/ as a manual-convenience wrapper only (no scheduler entry exists for it).
- Repo-root .github/workflows/watch.yml is now the live cron (14:15 UTC daily + workflow_dispatch): runs watch.py keyless (USGS OGC + Open-Meteo, matplotlib), uploads artifacts, and auto-commits refreshed outputs/ back to master so the Pages status map self-updates. Concurrency guard added (group watch-refresh).
- Root README/index.html updated to match (cloud cron, not Task Scheduler).
