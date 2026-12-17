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

status={"generated":today.isoformat(),"alert":alert,"fetch_error":error,"gages":rows}
json.dump(status,open(os.path.join(OUT,"watch_status.json"),"w"),indent=1)
with open(os.path.join(OUT,"watch_log.md"),"a") as f:
    f.write(f"\n## {today.isoformat()} — {'ALERT' if alert else 'normal'}\n")
    for r in rows:
        v=r["value"]
        f.write(f"- {r['site']} {r.get('name','')}: {r['verdict']}"
                + (f" @ {v} cfs ({r['date']}, {r['approval']})" if v is not None else f" ({r.get('note','')})")
                + (f" [stale {r['stale_days']}d]" if r.get("stale_days",0)>7 else "")+"\n")
print(json.dumps(status,indent=1))
sys.exit(2 if error else (1 if alert else 0))
