"""Select 3DEP LPC tiles over the Madre scar from cached VPCs.

Inputs (cached, no network): outputs/raw/<wu>.vpc (STAC FeatureCollection per
workunit) and madre_burnscar.json (P01). Writes outputs/raw/tiles_<epoch>.json
with per-tile bbox so downstream download/analysis reads only local files.
Run: python scripts/select_tiles.py   (from project root)
"""
import json, os
from shapely.geometry import shape, box
from shapely import union_all

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAR = r"C:/Users/user/OneDrive/Desktop/AI Projects/01_madre-postfire-debris-flow_2026-12/madre_burnscar.json"
UNITS = {"2018": "CA_SoCal_Wildfires_B3_2018", "2023": "CA_CaliforniaGaps_2_B23"}
BUF_DEG = 0.004  # ~400 m margin

scar = json.load(open(SCAR))
polys = [shape(f["geometry"]) for f in scar["features"] if f.get("geometry")]
scaru = union_all(polys)
buf = scaru.buffer(BUF_DEG)

for epoch, wu in UNITS.items():
    v = json.load(open(f"{ROOT}/outputs/raw/{wu}.vpc"))
    out = []
    for f in v["features"]:
        bb = f["bbox"]  # [minx, miny, minz, maxx, maxy, maxz]
        t = box(bb[0], bb[1], bb[3], bb[4])
        if t.intersects(buf):
            out.append({"tile": f["id"], "bbox": bb[:5],
                        "strict_scar": t.intersects(scaru)})
    p = f"{ROOT}/outputs/raw/tiles_{epoch}.json"
    json.dump({"workunit": wu, "n_tiles": len(out), "tiles": out}, open(p, "w"), indent=1)
    n_strict = sum(1 for t in out if t["strict_scar"])
    print(f"{epoch}: {wu} -> {len(out)} tiles ({n_strict} strict) -> {os.path.relpath(p, ROOT)}")
