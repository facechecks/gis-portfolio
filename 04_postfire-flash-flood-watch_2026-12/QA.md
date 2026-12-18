# QA.md — Post-fire Flash-flood Watch

## Planned checks
1. Cache reproducibility — saved fetch script; re-run byte-stable outputs.
2. Gage selection — chosen gages inside/adjacent to fire-impacted watersheds
   (verify watershed membership, not just bbox proximity).
3. Exceedance stats — synthetic validation: inject known extreme into a
   synthetic series, confirm exceedance flags + return-period math.
4. Report/map QA — visual eyeball; numbers in report == stats computed here.
5. Provenance — every cached file lists source + fetch timestamp; no live
   fetch at render time.

## v0.1 checks (2026-12-17)
1. Endpoints live keyless: USGS OGC daily items (bbox+datetime) 200; statistic_id
   trap found+fixed (00003 = measured, not 00000). PASS
2. Cache integrity: per-gage gap scan; 11136800/11136600 unbroken to 2026-12-16;
   11138500 607-day gap + record ends 2026-02-26 (documented, gage demoted). PASS
3. Qualifier handling: DRY/ZEROFLOW nulls excluded (never zero-filled). PASS
4. Stats sanity: quantile magnitudes plausible vs known AR peaks (Cuyama T10
   ~3,562 cfs); latest state below T2 consistent with Dec 2026 recession. PASS
5. Map visual: scar + 4 gages, status colors/labels legible. PASS
6. Report generated from stats JSON only (no hand-edited numbers). PASS
7. watch.py live test (2026-12-17): exit 0; anchors BELOW T2 (1.54 / 0.05 cfs
   provisional, 1-day fresh); 11138500 NO DATA treated as expected (KNOWN_GAP). PASS
8. Scheduling: bat run rc 0; schtasks query confirms task Ready, next run
   2026-12-18 07:00. PASS (caveat: interactive-only logon mode)
9. Verdict map: watch.py run re-rendered status_map.png; colors match verdicts;
   title = date + normal/alert state. PASS (exit 0 preserved)

10. Basemap context (2026-12-17) — PASS after extent-order fix: muted terrain
    background, scar (alpha 0.35) and verdict dots (s=160) dominant; axes and
    verdict colors correct.
- Rainfall layer dry run 2026-12-17: all 4 sites BELOW (0.0 mm across 1/6/24h), alert=False, exit 0. Log lines + JSON block present. Map QA screenshot: 4-line title, per-dot rain sublabels, bottom panel legible, no overlap. SSURGO fpac endpoint returned 0 features -> soil context column pending (documented, not fabricated).
- Threshold upgrade QA 2026-12-17: dry run after 1h bar 10.2->32.4 mm; log shows 1h 0.0/32.4 per site; exit 0; map title line reflects mixed provenance. CSV provenance: ScienceBase item 6877ae1ad4be025a49208c2e (CC0).
- Soil panel QA 2026-12-17: SDA point queries returned mukeys + dominant components for all 4 centroids (Corducci A/very-low-runoff x2, Sedimentary rock land very-high-runoff, Orthents A/low). Map QA: first render overlapped suptitle line 4; panel top lowered to 0.84 fig-coords; re-render clean, exit 0.
- Layout polish QA 2026-12-17: panel text height ≈ map height (visually verified); panel clear of suptitle; no wrapping of the longest lines at fontsize 9 within 0.30 fig-width.
- Squeeze QA 2026-12-17: panel pieces = 3 text lines + 1 blank; tighter leading; panel clear of suptitle; verified in screenshot.
- Expansion QA 2026-12-17: map top clear of suptitle (gap ~0.02 fig); panel top aligned to map top; no wrapping at fontsize 8.5 within 0.28 fig-width; exit 0.
- Red/green annotation QA 2026-12-17: map sized up (0.70 fig-width, full height); inter-block gaps removed (single separator, leading 1.5); figure narrowed to 11x8 for less right-side white space; render verified against user's annotated screenshot; committed 9d74ce0.
- Red/blue/green annotation QA 2026-12-17: text wrapped to 30-char lines (more lines, filled column height); root cause of persistent top/bottom white bands found: imshow sets aspect=equal + adjustable=box, shrinking the axes box inside the declared rect. Fixed with ax.set_aspect("auto"); map frame rows 111-1092 of 1218, title-to-map gap 11px, lon-to-footer gap one line; footer re-anchored to axes coords; pixel-measured, committed e668fab.
