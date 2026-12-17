#!/usr/bin/env python3
"""make_report.py — render outputs/report.md + outputs/status_map.png from
exceedance_stats.json (+ P01 burn scar polygons for context)."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.dirname(HERE)
stats=json.load(open(os.path.join(ROOT,"outputs","exceedance_stats.json")))
scar=json.load(open(os.path.join(ROOT,"..","01_madre-postfire-debris-flow_2026-12","madre_burnscar.json")))
STATUS={"11136800":("anchor","#2ca02c"),"11136600":("anchor","#2ca02c"),
        "11136710":("secondary","#ff7f0e"),"11138500":("historical-only","#7f7f7f")}
GENESIS="Madre Fire (San Luis Obispo Co., CA) discovered 2025-07-02, 80,779 ac (CAL FIRE). "

# ---------- map ----------
fig,ax=plt.subplots(figsize=(11,9))
for ft in scar["features"]:
    g=ft.get("geometry")
    if not g: continue
    polys = g["coordinates"] if g["type"]=="MultiPolygon" else [g["coordinates"]]
    for poly in polys:
        ext = poly[0]
        xs,ys = zip(*ext)
        ax.fill(xs,ys,color="#d73027",alpha=0.25,lw=0)
for site,st in stats.items():
    lon,lat={"11136800":(-120.2285,35.0219),"11136710":(-119.9595,35.0561),
             "11138500":(-120.1672,34.8400),"11136600":(-119.5573,34.8208)}[site]
    kind,color=STATUS[site]
    ax.scatter(lon,lat,s=90,c=color,edgecolors="k",zorder=5)
    ax.annotate(f"{site}\n{kind}",(lon,lat),textcoords="offset points",xytext=(8,-4),fontsize=8)
ax.set_title("Post-fire flash-flood watch — gauge status vs Madre Fire scar\n"
             "green=anchor (complete record) | orange=secondary (short record) | gray=historical-only (20-mo gap)")
ax.set_xlabel("lon"); ax.set_ylabel("lat")
fig.savefig(os.path.join(ROOT,"outputs","status_map.png"),dpi=150,bbox_inches="tight")
plt.close(fig)

# ---------- report ----------
L=[]
L.append("# Post-fire Flash-flood Watch — Status Report (auto-generated)\n")
L.append(f"Generated 2026-12-17 from USGS OGC API daily discharge (00060/00003) and "
         f"Open-Meteo archive precipitation. {GENESIS}\n")
L.append("## Gauge network status\n")
L.append("| Gage | Basin | DA km2 | Record | Status | T2/T5/T10 (cfs) | Latest |")
L.append("|---|---|---|---|---|---|---|")
for site,st in stats.items():
    kind,_=STATUS[site]
    q=st["quantiles_cfs"]; lat=st["latest"]
    L.append(f"| {site} {st['name']} | — | {st['drainage_area_km2']} | "
             f"{st['record_years'][0]}–{st['record_years'][1]} ({st['n_years']} yr) | {kind} | "
             f"{q['T2']:,.0f} / {q['T5']:,.0f} / {q['T10']:,.0f} | "
             f"{lat['date']}: {lat['cfs']} cfs ({'EXCEEDS T2' if lat['exceeds_T2'] else 'below T2'}) |")
L.append("\n## Key findings\n")
L.append("1. **Coverage gap is the story:** gage 11138500 (Sisquoc R) was offline "
         "Apr 2024–Dec 2025 (607 days) spanning the entire post-fire period, and its "
         "record ends 2026-02-26 — post-fire streamflow in that basin is largely "
         "unobserved. Gage 11136710 started Oct 2021 (short record).")
L.append("2. **Current state: quiescent.** All four gages below their 2-yr quantile on "
         "the latest approved day; Cuyama bl Buckhorn Cyn receding at ~1.5 cfs after the "
         "Dec 1, 2026 AR peak (28 mm/24h at its centroid).")
L.append("3. **Rainfall context:** 24-h precipitation maxima since 1950 at the centroids "
         "range 82–104 mm — well within the historical envelope that has periodically "
         "produced T2+ flows in these basins.\n")
L.append("## Method\n")
L.append("- Annual-maximum series per water year (Oct–Sep); Gumbel fit on approved+provisional "
         "values; DRY/ZEROFLOW nulls excluded (never counted as zero).\n"
         "- Precip extremes: rolling 24-h/72-h sums over 1950–2026 archive.\n"
         "- Fire anchor 2025-07-02 (CAL FIRE discovery date).\n")
L.append("## Limitations\n")
L.append("- Gumbel on ≤22-yr maxima; quantiles are indicative, not Bulletin-17B compliant.\n"
         "- 11136710 quantiles from a 5-yr record — low confidence.\n"
         "- Precip at centroids, not basin-mean; orographic gradients in these ranges are real.\n")
open(os.path.join(ROOT,"outputs","report.md"),"w").write("\n".join(L))
print("wrote outputs/report.md + outputs/status_map.png")
