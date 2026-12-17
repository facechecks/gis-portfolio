#!/usr/bin/env python3
"""cache_daily.py — fetch USGS daily discharge (00060, stat 00000) for selected
gauges, 2005-01-01..2026-12-17, cache to outputs/raw/daily_<site>.json.
Keyless OGC API; provisional/estimated records kept with qualifiers."""
import json, os, time, urllib.request
UA={"User-Agent":"portfolio-gis/0.1"}
OUT=os.path.join("outputs","raw")
GAUGES=["11136800","11136710","11138500","11136600","11136650"]  # 11139000 & 11139350 dropped: no 00060 records 2005-2026 (verified per-site scans)
COORDS={"11136800":(-120.2285,35.0219),"11136710":(-119.9595,35.0561),"11138500":(-120.1672,34.8400),
        "11139000":(-120.1996,34.8528),"11136600":(-119.5573,34.8208),"11139350":(-120.2249,34.8161),
        "11136650":(-119.7760,34.9833)}
def get(url, tries=4):
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))
        except Exception as e:
            if i==tries-1: raise
            time.sleep(2*(i+1))
for site in GAUGES:
    dst=os.path.join(OUT, f"daily_{site}.json")
    if os.path.exists(dst):
        print(site,"cached, skip"); continue
    lon,lat=COORDS[site]; d=0.06
    bbox=f"{lon-d:.4f},{lat-d:.4f},{lon+d:.4f},{lat+d:.4f}"
    url=(f"https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items?f=json"
         f"&bbox={bbox}&datetime=2005-01-01/2026-12-17&limit=1000")
    recs=[]; page=0; empty_tries=0
    while url and page<12:
        d=get(url); page+=1
        if not d["features"]:
            empty_tries+=1
            if empty_tries>=3: break
            time.sleep(3)
            continue
        empty_tries=0
        recs+=d["features"]
        nxt=[l["href"] for l in d["links"] if l["rel"]=="next"]
        url=nxt[0] if nxt else None
    if not recs: raise RuntimeError(f"{site}: empty response after {page} pages")
    dis=[f for f in recs if f["properties"]["monitoring_location_id"]==f"USGS-{site}"
         and f["properties"]["parameter_code"]=="00060" and f["properties"]["statistic_id"]=="00003"]
    json.dump(dis, open(dst,"w"))
    years=sorted({r["properties"]["time"][:4] for r in dis})
    print(site,"features:",len(recs),"discharge:",len(dis),"years:",years[0],"-",years[-1])
