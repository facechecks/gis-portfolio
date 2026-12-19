#!/usr/bin/env python3
"""watch.py — P04 watch runner. Fetches latest daily discharge for the 4 gages
(live USGS OGC API, keyless), renders verdicts vs cached Gumbel quantiles,
writes outputs/watch_status.json + appends outputs/watch_log.md.
Exit codes: 0 = all below T2 | 1 = any >= T2 (alert) | 2 = fetch/parse failure."""
import json, os, sys, datetime as dt, urllib.request

HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,"outputs"); UA={"User-Agent":"portfolio-gis/0.1"}
GAUGES={"11136800":(-120.2285,35.0219),"11136710":(-119.9595,35.0561),
        "11138500":(-120.1672,34.8400),"11136600":(-119.5573,34.8208)}
stats=json.load(open(os.path.join(OUT,"exceedance_stats.json")))
soil={}
try: soil=json.load(open(os.path.join(OUT,"raw","soil_context.json")))
except Exception: pass
today=dt.date.today()
KNOWN_GAP={"11138500"}  # record ended 2026-02-26; NO DATA expected, not an error
start=(today-dt.timedelta(days=30)).isoformat()

def fetch(site,lon,lat):
    d=0.04
    url=(f"https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items?f=json"
         f"&bbox={lon-d:.4f},{lat-d:.4f},{lon+d:.4f},{lat+d:.4f}"
         f"&datetime={start}/{today.isoformat()}&limit=500")
    for i in range(4):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=90))
            recs=[r["properties"] for r in d["features"]
                  if r["properties"]["monitoring_location_id"]==f"USGS-{site}"
                  and r["properties"]["parameter_code"]=="00060"
                  and r["properties"]["statistic_id"]=="00003"]
            if recs: return recs
        except Exception:
            pass
        import time; time.sleep(2*(i+1))
    return []

rows=[]; alert=False; error=False
for site,(lon,lat) in GAUGES.items():
    recs=fetch(site,lon,lat)
    q=stats[site]["quantiles_cfs"]
    if not recs:
        rows.append({"site":site,"verdict":"NO DATA","value":None,
                     "date":None,"note":"no 00060/00003 records in last 30 days"})
        if site not in KNOWN_GAP: error=True
        continue
    recs.sort(key=lambda p:p["time"])
    latest=recs[-1]
    val=float(latest["value"]) if latest["value"] is not None else None
    qual=latest["qualifier"] or []
    stale=(today-dt.date.fromisoformat(latest["time"])).days
    if val is None:
        verdict="DRY/NO VALUE"; note=f"qualifier={qual}"; stale_flag=stale>7
    else:
        if val>=q["T5"]: verdict="ALERT >=T5"; alert=True; note=""
        elif val>=q["T2"]: verdict="ALERT >=T2"; alert=True; note=""
        else: verdict="BELOW T2"; note=""
        stale_flag=stale>7
    rows.append({"site":site,"name":stats[site]["name"],"verdict":verdict,
                 "value":val,"date":latest["time"],"approval":latest["approval_status"],
                 "qualifiers":qual,"T2":q["T2"],"T5":q["T5"],"stale_days":stale,
                 "note":note})

# --- rainfall trigger layer (indicative) ---------------------------------
# Open-Meteo forecast API (keyless): hourly precip, past 2 days + 3 days forecast.
# Thresholds (mixed provenance, documented in writeup.md):
# - 1h bar: FIRE-SPECIFIC — Madre PWFDF v1.0 median threshold R60_50 = 32.4 mm
#   (USGS ScienceBase item 6877ae1ad4be025a49208c2e; cached outputs/raw/
#   madre_median_thresholds.csv). 15/30-min bars NOT evaluable: Open-Meteo is
#   hourly. 50% level adopted 2026-12-17 (user decision); 75% alt = 43.5 mm.
# - 6h/24h bars: Cannon et al. (2011, Natural Hazards 59:1531-1551) San Gabriel
#   A = 0.4*D^0.5 in (Magnitude I lower bound), inches per USGS charts. No
#   fire-specific long-duration bars exist. INDICATIVE overall.
RAIN_MM={1:32.4, 6:24.8, 24:49.7}
rain_rows=[]; rain_alert=False
for site,(lon,lat) in GAUGES.items():
    try:
        url=(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
             "&hourly=precipitation&past_days=2&forecast_days=3")
        d=json.load(urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60))
        vals=[v if v is not None else 0.0 for v in d["hourly"]["precipitation"]]
        mx={}
        for w in (1,6,24):
            mx[w]=max(sum(vals[i:i+w]) for i in range(len(vals)-w+1))
        verdict=("EXCEEDED" if any(mx[w]>=RAIN_MM[w] for w in RAIN_MM)
                 else "APPROACHING" if any(mx[w]>=0.8*RAIN_MM[w] for w in RAIN_MM) else "BELOW")
        if verdict=="EXCEEDED": rain_alert=True
        rain_rows.append({"site":site,"verdict":verdict,
                          "max_mm":{str(w):round(mx[w],1) for w in RAIN_MM},
                          "threshold_mm":{str(w):RAIN_MM[w] for w in RAIN_MM}})
    except Exception as e:
        rain_rows.append({"site":site,"verdict":"FETCH ERROR","error":str(e)})
    import time; time.sleep(2)
if rain_alert: alert=True

status={"generated":today.isoformat(),"alert":alert,"fetch_error":error,"rain_alert":rain_alert,
        "rainfall":rain_rows,"gages":rows}
json.dump(status,open(os.path.join(OUT,"watch_status.json"),"w"),indent=1)
with open(os.path.join(OUT,"watch_log.md"),"a",encoding="utf-8") as f:
    f.write(f"\n## {today.isoformat()} — {'ALERT' if alert else 'normal'}\n")
    for r in rows:
        v=r["value"]
        f.write(f"- {r['site']} {r.get('name','')}: {r['verdict']}"
                + (f" @ {v} cfs ({r['date']}, {r['approval']})" if v is not None else f" ({r.get('note','')})")
                + (f" [stale {r['stale_days']}d]" if r.get("stale_days",0)>7 else "")+"\n")
    for r in rain_rows:
        if "max_mm" in r:
            mx=r["max_mm"]; th=r["threshold_mm"]
            f.write(f"- {r['site']} rain: {r['verdict']} (1h {mx['1']}/{th['1']}, "
                    f"6h {mx['6']}/{th['6']}, 24h {mx['24']}/{th['24']} mm)\n")
        else:
            f.write(f"- {r['site']} rain: {r['verdict']} ({r.get('error','')})\n")
# verdict-colored status map (re-rendered each run; skipped gracefully if no matplotlib)
try:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    COLORS={"BELOW T2":"#2ca02c","ALERT >=T2":"#ff7f0e","ALERT >=T5":"#d62728",
            "DRY/NO VALUE":"#7f7f7f","NO DATA":"#7f7f7f"}
    fig=plt.figure(figsize=(11,8))          # narrower figure: kill right-side white space
    ax=fig.add_axes([0.05,0.035,0.70,0.875])  # top just under title block, bottom just above lon/footer
    # regional basemap (background noise): muted hillshade under everything
    bm_path=os.path.join(OUT,"basemap.png")
    if os.path.exists(bm_path):
        try:
            bm_meta=json.load(open(os.path.join(OUT,"basemap_meta.json")))
            ax.imshow(plt.imread(bm_path),extent=bm_meta["extent"],alpha=0.45,zorder=0)
        except Exception:
            pass
    ax.set_aspect("auto")  # imshow's equal-aspect box shrink created the phantom gap bands
    scar_path=os.path.join(ROOT,"..","01_madre-postfire-debris-flow_2026-12","madre_burnscar.json")
    if os.path.exists(scar_path):
        scar=json.load(open(scar_path))
        for ft in scar["features"]:
            g=ft.get("geometry")
            if not g: continue
            polys=g["coordinates"] if g["type"]=="MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                xs,ys=zip(*poly[0]); ax.fill(xs,ys,color="#d73027",alpha=0.45,lw=0,zorder=2)
    for r in rows:
        lon,lat=GAUGES[r["site"]]
        ax.scatter(lon,lat,s=160,c=COLORS.get(r["verdict"],"#7f7f7f"),edgecolors="black",linewidths=1.2,zorder=6)
        lab=f"{r['site']}\n{r['verdict']}" + (f"\n{r['value']} cfs" if r["value"] is not None else "")
        ax.annotate(lab,(lon,lat),textcoords="offset points",xytext=(9,-6),fontsize=8)
        rr=next((x for x in rain_rows if x["site"]==r["site"]),None)
        if rr and "max_mm" in rr:
            ax.annotate(f"rain {rr['verdict']}",(lon,lat),textcoords="offset points",xytext=(9,-22),fontsize=7,color="#444")
    panel="  |  ".join(f"{r['site']} {r['verdict']}" for r in rain_rows)
    ax.text(0.0,-0.10,"rain triggers (1/6/24h): "+panel,fontsize=7,va="top",ha="left",transform=ax.transAxes)
    fig.suptitle(f"Flash-flood watch — {today.isoformat()}: {'ALERT' if alert else 'normal'}\n"
                 "green below T2 | orange >=T2 | red >=T5 | gray no value / no data\n"
                 "T2/T5 = flow exceeded on average every 2/5 years (per-gage Gumbel fit; values in report.md)\n"
                 "rain: 1h vs 32.4 mm fire-specific (Madre PWFDF v1.0 median) | 6/24h vs Cannon 2011 (indicative)",
                 fontsize=10, y=0.998, va="top")
    ax.set_xlabel("lon"); ax.set_ylabel("lat")
    # soil context panel in the right whitespace (SSURGO via SDA; qualitative)
    sx=fig.add_axes([0.775,0.035,0.225,0.87]); sx.axis("off")  # top just under title band, bottom = map bottom
    def tier(rc): return "RESPONSIVE" if rc in ("Very high","High") else "BUFFERED"
    def wrap(s,w=40,ind="  "):
        # narrow column: wrap to more, shorter lines so text fills the pink-box height
        import textwrap
        out=textwrap.wrap(s,w,drop_whitespace=True)
        return [out[0]]+[ind+x for x in out[1:]]
    lines=wrap("SOIL CONTEXT — SSURGO via USDA SDA",30)+wrap("(pre-fire; centroid bias: point unit, not basin mean; qualitative only)",30)
    lines.append("")
    for r in rows:
        sc=soil.get(r["site"])
        if not sc:
            lines+=wrap(f"{r['site']}: no soil record",30); continue
        d=sc["dominant"]
        for s in (f"{r['site']} {r.get('name','')}",
                  f"{d['compname']} ({d['comppct_r']}%)  hyd {d['hydgrp'] or '-'}  {d['drainagecl']}",
                  f"runoff {d['runoff']}  slope {d['slope_r']}%  -> {tier(d['runoff'])} (centroid)"):
            lines+=wrap(s,30)
        lines.append("")  # single separator between pieces
    sx.text(0,1,"\n".join(lines),va="top",ha="left",fontsize=8,transform=sx.transAxes,linespacing=1.45)
    fig.savefig(os.path.join(OUT,"status_map.png"),dpi=140,bbox_inches="tight")
    plt.close(fig)
    print(f"map -> outputs/status_map.png")
except Exception as e:
    print(f"map render skipped: {e}")

print(json.dumps(status,indent=1))
sys.exit(2 if error else (1 if alert else 0))
