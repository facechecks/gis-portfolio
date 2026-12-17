#!/usr/bin/env python3
"""cache_precip.py — Open-Meteo archive daily precipitation at gauge centroids.
Full window 1950-01-01..2026-12-16 (baseline exceedance history), cached JSON."""
import json, os, time, urllib.request
UA={"User-Agent":"portfolio-gis/0.1"}
OUT=os.path.join("outputs","raw")
PTS={"11136800":(-120.2285,35.0219),"11136710":(-119.9595,35.0561),
     "11138500":(-120.1672,34.8400),"11136600":(-119.5573,34.8208)}
for site,(lon,lat) in PTS.items():
    dst=os.path.join(OUT,f"precip_{site}.json")
    if os.path.exists(dst): print(site,"cached, skip"); continue
    url=(f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}"
         f"&start_date=1950-01-01&end_date=2026-12-16&daily=precipitation_sum"
         f"&timezone=America/Los_Angeles")
    for i in range(4):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=120))
            break
        except Exception:
            if i==3: raise
            time.sleep(3*(i+1))
    assert "daily" in d, d
    json.dump({"site":site,"lon":lon,"lat":lat,"data":d["daily"]},open(dst,"w"))
    t=d["daily"]["time"]; p=d["daily"]["precipitation_sum"]
    nn=sum(1 for x in p if x is not None)
    print(site,"days:",len(t),"non-null:",nn,"range:",t[0],"-",t[-1])
    time.sleep(1)
