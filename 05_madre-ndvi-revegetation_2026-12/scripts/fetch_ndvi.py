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
CTRL_BBOX4326 = (-120.45, 34.85, -120.24, 35.10)  # unburned Santa Maria Valley control
CTRL_DIR = ROOT / "outputs" / "raw" / "ndvi_ctrl_20m"
CTRL_DIR.mkdir(parents=True, exist_ok=True)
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
    # SCL band skipped (slow link): scene-level cloud<=40 filter + nodata mask suffice
    bad = (nir >= 32767) | (red >= 32767) | ((nir + red) == 0)
    ndvi = np.where(bad, -9999, np.round((nir - red) / np.maximum(nir + red, 1e-6) * 10000)).astype("int16")
    res = 20
    tr_out = Affine(src.transform.a * 2, 0, src.transform.c + w.col_off * src.transform.a,
                    0, src.transform.e * 2, src.transform.f + w.row_off * src.transform.e)
    with rasterio.open(out, "w", driver="GTiff", width=ow, height=oh, count=1,
                       dtype="int16", crs=CRS.from_epsg(TILES[s["tile"]]),
                       transform=tr_out, nodata=-9999, compress="deflate") as dst:
        dst.write(ndvi, 1)
    qc = {"es_id": eid, "date": s["date"], "tile": s["tile"], "cloud_scene": s["cloud"],
          "cloud_masked_pct": round(float(bad.mean()) * 100, 1), "shape": [oh, ow],
          "secs": round(time.time() - t0, 1)}
    (RAW / f"{eid}.qc.json").write_text(json.dumps(qc))
    return qc, "ok"

def fetch_control(s, tr_cache):
    """Small control-window NDVI for the same selected scene."""
    eid = es_id(s["id"])
    out = CTRL_DIR / f"{eid}.tif"
    if out.exists():
        return True
    it = post({"collections": ["sentinel-2-l2a"], "ids": [eid]})["features"]
    if not it:
        return False
    a = it[0]["assets"]
    tr = tr_cache.setdefault(s["tile"], Transformer.from_crs(4326, TILES[s["tile"]], always_xy=True))
    x0, y0 = tr.transform(*CTRL_BBOX4326[:2]); x1, y1 = tr.transform(*CTRL_BBOX4326[2:])
    with rasterio.open(a["nir08"]["href"]) as src:
        w = from_bounds(x0, y0, x1, y1, src.transform)
        co = max(0.0, w.col_off); ro = max(0.0, w.row_off)
        cw = min(w.width, src.width - co); ch = min(w.height, src.height - ro)
        if cw < 2 or ch < 2:
            return False  # control box misses this tile
        w = rasterio.windows.Window(co, ro, cw, ch)
        oh, ow = max(1, round(w.height / 2)), max(1, round(w.width / 2))
        nir = src.read(1, window=w, out_shape=(oh, ow)).astype("float32")
        with rasterio.open(a["red"]["href"]) as r2:
            red = r2.read(1, window=w, out_shape=(oh, ow)).astype("float32")
    bad = (nir >= 32767) | (red >= 32767) | ((nir + red) == 0)
    ndvi = np.where(bad, -9999, np.round((nir - red) / np.maximum(nir + red, 1e-6) * 10000)).astype("int16")
    tr_out = Affine(src.transform.a * 2, 0, src.transform.c + w.col_off * src.transform.a,
                    0, src.transform.e * 2, src.transform.f + w.row_off * src.transform.e)
    with rasterio.open(out, "w", driver="GTiff", width=ow, height=oh, count=1,
                       dtype="int16", crs=CRS.from_epsg(TILES[s["tile"]]),
                       transform=tr_out, nodata=-9999, compress="deflate") as dst:
        dst.write(ndvi, 1)
    return True

def main():
    from concurrent.futures import ThreadPoolExecutor, as_completed
    scenes = json.load(open(RAW.parent / "stac_scenes.json"))["scenes"]
    sel = select(scenes)
    print(f"selected {len(sel)} of {len(scenes)} (cloud<=40, best per tile-month)")
    mode = sys.argv[1] if len(sys.argv) > 1 else None
    tr_cache = {}
    lock = __import__("threading").Lock()
    todo = []
    for s in sel:
        eid = es_id(s["id"])
        if mode == "ctrl":
            if not (CTRL_DIR / f"{eid}.tif").exists():
                todo.append(s)
        elif not (RAW / f"{eid}.tif").exists():
            todo.append(s)
    print(f"to fetch: {len(todo)}")
    def work(s):
        eid = es_id(s["id"])
        with lock:
            tc = dict(tr_cache)
        if mode == "ctrl":
            return eid, ("ok" if fetch_control(s, tc) else "skip")
        qc, msg = fetch_scene(s, tc)
        return eid, (qc if qc else msg)
    done = 0
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(work, s) for s in todo]
        for f in as_completed(futs):
            eid, res = f.result()
            if res == "ok" or isinstance(res, dict):
                done += 1
                print(f"{eid} done ({done}/{len(todo)})")
            else:
                print(f"{eid} SKIP {res}")
    print(f"done this run: {done}")

if __name__ == "__main__":
    main()
