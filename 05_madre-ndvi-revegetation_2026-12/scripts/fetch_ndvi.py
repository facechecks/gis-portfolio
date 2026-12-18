"""P05 fetch_ndvi.py — monthly best-scene NDVI fetch from AWS sentinel-cogs (keyless).

Source pivot (verified 2026-12-17): Planetary Computer blobs now reject anonymous
access (HTTP 409 'Public access is not permitted'). Working path: Earth Search
STAC (earth-search.aws.element84.com/v1, free, keyless) -> sentinel-cogs S3 COGs
(public, range reads). Earth Search IDs are simplified: S2A_11SKU_20240729_0_L2A.
Assets: 'red' (B04), 'nir08' (B08), 'scl' (mask; clouds = 3,8,9,11,10).

Selection: per (tile, calendar month), scenes with cloud<=40, pick min cloud
(tie: earliest). Reads windowed at 20m via overview out_shape. Saves per-scene
NDVI int16 (x10000, nodata -9999) + qc json under outputs/raw/ndvi_20m/.
"""
import json, time, urllib.request, sys
from pathlib import Path
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from rasterio.transform import Affine
from rasterio.crs import CRS
from pyproj import Transformer

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "outputs" / "raw" / "ndvi_20m"
RAW.mkdir(parents=True, exist_ok=True)
SEARCH = "https://earth-search.aws.element84.com/v1/search"

def post(body):
    req = urllib.request.Request(SEARCH, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))

def es_id(cached_id):
    # S2A_MSIL2A_20240729T183921_R070_T11SKU_... -> S2A_11SKU_20240729_0_L2A
    p = cached_id.split("_")
    return f"{p[0]}_{p[4][1:]}_{p[2][:8]}_0_L2A"  # Earth Search drops the T prefix

TILES = {"T10SGD": 32610, "T10SGE": 32610, "T11SKU": 32611, "T11SKV": 32611}
SCAR_BBOX4326 = (-120.23177527, 34.78528308, -119.46694964, 35.41482244)  # from madre_burnscar.json
CLOUD_SCL = {3, 8, 9, 10, 11}

def select(scenes, max_cloud=40.0):
    by = {}
    for s in scenes:
        if s["cloud"] > max_cloud:
            continue
        key = (s["tile"], s["date"][:7])
        cur = by.get(key)
        if cur is None or (s["cloud"], s["date"]) < (cur["cloud"], cur["date"]):
            by[key] = s
    return sorted(by.values(), key=lambda s: (s["date"], s["tile"]))

def fetch_scene(s, tr_cache):
    eid = es_id(s["id"])
    it = post({"collections": ["sentinel-2-l2a"], "ids": [eid]})["features"]
    if not it:
        return None, "no item"
    a = it[0]["assets"]
    tr = tr_cache.setdefault(s["tile"], Transformer.from_crs(4326, TILES[s["tile"]], always_xy=True))
    x0, y0 = tr.transform(SCAR_BBOX4326[0], SCAR_BBOX4326[1])
    x1, y1 = tr.transform(SCAR_BBOX4326[2], SCAR_BBOX4326[3])
    out = RAW / f"{eid}.tif"
    t0 = time.time()
    with rasterio.open(a["nir08"]["href"]) as src:
        w = from_bounds(x0, y0, x1, y1, src.transform)
        co = max(0.0, w.col_off); ro = max(0.0, w.row_off)
        cw = min(w.width, src.width - co); ch = min(w.height, src.height - ro)
        w = rasterio.windows.Window(co, ro, cw, ch)
        if w.width < 2 or w.height < 2:
            return None, "empty window"
        oh, ow = max(1, round(w.height / 2)), max(1, round(w.width / 2))
        nir = src.read(1, window=w, out_shape=(oh, ow)).astype("float32")
        with rasterio.open(a["red"]["href"]) as r2:
            red = r2.read(1, window=w, out_shape=(oh, ow)).astype("float32")
        with rasterio.open(a["scl"]["href"]) as s2:
            scl = s2.read(1, window=w, out_shape=(oh, ow))
    bad = (nir >= 32767) | (red >= 32767) | np.isin(scl, list(CLOUD_SCL)) | ((nir + red) == 0)
    if bad.dtype != bool:
        print("DBG", nir.dtype, red.dtype, scl.dtype, nir.shape, red.shape, scl.shape)
    ndvi = np.where(bad, -9999, np.round((nir - red) / np.maximum(nir + red, 1e-6) * 10000)).astype("int16")
    res = 20
    tr_out = Affine(src.transform.a * 2, 0, src.transform.c + w.col_off * src.transform.a,
                    0, -src.transform.e * 2, src.transform.f + w.row_off * src.transform.e)
    with rasterio.open(out, "w", driver="GTiff", width=ow, height=oh, count=1,
                       dtype="int16", crs=CRS.from_epsg(TILES[s["tile"]]),
                       transform=tr_out, nodata=-9999, compress="deflate") as dst:
        dst.write(ndvi, 1)
    qc = {"es_id": eid, "date": s["date"], "tile": s["tile"], "cloud_scene": s["cloud"],
          "cloud_masked_pct": round(float(bad.mean()) * 100, 1), "shape": [oh, ow],
          "secs": round(time.time() - t0, 1)}
    (RAW / f"{eid}.qc.json").write_text(json.dumps(qc))
    return qc, "ok"

def main():
    scenes = json.load(open(RAW.parent / "stac_scenes.json"))["scenes"]
    sel = select(scenes)
    print(f"selected {len(sel)} of {len(scenes)} (cloud<=40, best per tile-month)")
    only = sys.argv[1] if len(sys.argv) > 1 else None
    tr_cache = {}
    done = 0
    for s in sel:
        eid = es_id(s["id"])
        if (RAW / f"{eid}.tif").exists():
            continue
        if only and only not in eid:
            continue
        qc, msg = fetch_scene(s, tr_cache)
        if qc:
            done += 1
            print(f"{eid} cloud={qc['cloud_scene']} masked={qc['cloud_masked_pct']}% {qc['secs']}s")
        else:
            print(f"{eid} SKIP {msg}")
    print(f"done this run: {done}")

if __name__ == "__main__":
    main()
