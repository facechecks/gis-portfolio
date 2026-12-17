#!/usr/bin/env python3
"""exceedance.py — annual-max discharge frequency analysis + precip extremes.
Fire anchor: Madre Fire discovered 2025-07-02 (CAL FIRE). Post-fire window:
2025-07-02 .. cache end. Outputs: outputs/exceedance_stats.json, report.md, map."""
import json, os, datetime as dt
import numpy as np

RAW=os.path.join("outputs","raw"); OUT=os.path.join("outputs")
SITES={"11136800":"Cuyama R bl Buckhorn Cyn","11136710":"Cuyama R nr New Cuyama",
       "11138500":"Sisquoc R nr Sisquoc","11136600":"Santa Barbara Cyn nr Ventucopa"}
DA={"11136800":886.0,"11136710":739.0,"11138500":282.0,"11136600":41.2}
COORDS={"11136800":(-120.2285,35.0219),"11136710":(-119.9595,35.0561),
        "11138500":(-120.1672,34.8400),"11136600":(-119.5573,34.8208)}
FIRE=dt.date(2025,7,2)

def water_year(d): return d.year if d.month>=10 else d.year-1

stats={}
for site,name in SITES.items():
    recs=json.load(open(os.path.join(RAW,f"daily_{site}.json")))
    series={}
    for r in recs:
        p=r["properties"]
        if p["value"] is None: continue
        d=dt.date.fromisoformat(p["time"])
        v=float(p["value"])
        series[d]=v  # later records overwrite (same day)
    years=sorted({water_year(d) for d in series})
    amax={wy:max((v for d,v in series.items() if water_year(d)==wy), default=None) for wy in years}
    amax={wy:v for wy,v in amax.items() if v is not None}
    vals=np.array(sorted(amax.values()))
    n=len(vals)
    # Gumbel fit on annual maxima
    mu=vals.mean(); sigma=vals.std(ddof=1)
    def q(T):  # Gumbel quantile
        from scipy.stats import gumbel_r
        return gumbel_r.ppf(1-1.0/T, loc=mu, scale=sigma)
    postfire={wy:v for wy,v in amax.items() if dt.date(wy+10,1,1)>=FIRE}  # WY containing/after fire
    latest=max(series)
    stats[site]={"name":name,"drainage_area_km2":DA[site],
        "record_years":[years[0],years[-1]],"n_years":n,
        "annual_max_cfs":{str(wy):round(v,1) for wy,v in sorted(amax.items())},
        "quantiles_cfs":{"T2":round(q(2),0),"T5":round(q(5),0),"T10":round(q(10),0),"T25":round(q(25),0),"T50":round(q(50),0)},
        "latest":{"date":str(latest),"cfs":round(series[latest],1),
                  "exceeds_T2":bool(series[latest]>q(2)),"exceeds_T5":bool(series[latest]>q(5))},
        "postfire_watersheds":sorted(postfire)}
    # precip extremes at centroid
    pr=json.load(open(os.path.join(RAW,f"precip_{site}.json")))["data"]
    t=pr["time"]; p=pr["precipitation_sum"]
    days=[(dt.date.fromisoformat(a),b) for a,b in zip(t,p) if b is not None]
    def win_max(k):
        best=(None,-1)
        for i in range(len(days)-k+1):
            s=sum(b for _,b in days[i:i+k])
            if s>best[1]: best=(days[i][0],s)
        return {"start":str(best[0]),"sum_in":best[1]}
    d24=win_max(1); d72=win_max(3)
    post=[(a,b) for a,b in days if a>=FIRE]
    stats[site]["precip_mm"]={"max_24h":d24,"max_72h":d72,
        "postfire_max_24h":max((b for _,b in post), default=None),
        "postfire_max_72h":max(sum(b for _,b in post[i:i+3]) for i in range(len(post)-2)) if len(post)>=3 else None}

json.dump(stats, open(os.path.join(OUT,"exceedance_stats.json"),"w"), indent=1)
for s,st in stats.items():
    print(s, st["name"], "years", st["record_years"], "T2/T5/T10:",
          st["quantiles_cfs"]["T2"], st["quantiles_cfs"]["T5"], st["quantiles_cfs"]["T10"],
          "| latest", st["latest"], "| precip24", round(st["precip_mm"]["max_24h"]["sum_in"],1))
