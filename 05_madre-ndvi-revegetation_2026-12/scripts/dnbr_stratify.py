"""P05 v1.1 dnbr_stratify.py — dNBR severity cross-check + slope/aspect stratification.

dNBR = NBR(pre) - NBR(post), NBR = (B8A - B12)/(B8A + B12) on sentinel-cogs 20m COGs
(Earth Search STAC, keyless). Two assessments:
  immediate = NBR(Jul-Sep 2024) - NBR(Jul-Aug 2025)   [standard severity]
  extended  = NBR(Jul-Sep 2024) - NBR(Jul-Sep 2026)   [net change incl. recovery]
Offset = median dNBR_imm on unburned ground inside the scar bbox (Key & Benson
thresholds: -0.10/0.10/0.27/0.44/0.66; enhanced regrowth below -0.25/-0.50).
Recovery classes reuse the v1.0 thresholds (delta >= -0.05 recovered, etc.).
DEM: Copernicus GLO-30 (cop-dem-glo-30, 1deg COGs) -> slope/aspect at 30m, nearest
resample to the 20m working grid. Everything pooled onto ONE EPSG:32611 grid over
the scar bbox (per-tile arrays reprojected + pasted; first-valid wins on overlap).
Figures: dnbr_severity.png, stratification.png. Stats: dnbr_stratify_stats.json.
"""
import json, os, time, glob
from pathlib import Path
os.environ["AWS_NO_SIGN_REQUEST"] = "YES"  # public sentinel-cogs + cop-dem buckets, keyless
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import rasterio
from rasterio.windows import from_bounds, Window
from rasterio.transform import Affine
from rasterio.crs import CRS
from rasterio.warp import reproject, Resampling
import rasterio.features
from matplotlib.ticker import FuncFormatter
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "outputs" / "raw"
NBR_DIR = RAW / "nbr_20m"; NBR_DIR.mkdir(parents=True, exist_ok=True)
FIG = ROOT / "figures" if (ROOT / "figures").exists() else ROOT / "outputs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
STATS = ROOT / "outputs" / "stats"
BURN = ROOT.parent / "01_madre-postfire-debris-flow_2026-12" / "madre_burnscar.json"
SEARCH = "https://earth-search.aws.element84.com/v1/search"
BBOX4326 = (-120.23177527, 34.78528308, -119.46694964, 35.41482244)
TILES = {"T10SGD": 32610, "T10SGE": 32610, "T11SKU": 32611, "T11SKV": 32611}
TILE_TOKENS = {t.lstrip("T"): t for t in TILES}  # ES ids drop the T prefix: S2A_10SGD_...
WINDOWS = {"base": ("2024-07-01", "2024-09-30"), "imm": ("2025-07-01", "2025-08-31"),
           "ext": ("2026-07-01", "2026-09-30")}
# working grid: EPSG:32611 over scar bbox at 20 m
GX0, GY1 = 32611, None
import pyproj
from pyproj import Transformer
tf = Transformer.from_crs(4326, 32611, always_xy=True)
X0, Y1 = tf.transform(BBOX4326[0], BBOX4326[3])
X1, Y0 = tf.transform(BBOX4326[2], BBOX4326[1])
W = int(np.ceil((X1 - X0) / 20)); H = int(np.ceil((Y1 - Y0) / 20))
GRID_TR = Affine(20, 0, X0, 0, -20, Y1)
print(f"grid {W}x{H} @20m EPSG:32611")

def post(body):
    import urllib.request
    req = urllib.request.Request(SEARCH, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))

def select(win):
    """Best 3 scenes (cloud<=40) per tile for a window; ES ids straight from STAC."""
    t0, t1 = WINDOWS[win]
    body = {"collections": ["sentinel-2-l2a"], "datetime": f"{t0}T00:00:00Z/{t1}T23:59:59Z",
            "bbox": list(BBOX4326), "limit": 100}
    r = post(body)
    feats = r["features"]
    assert len(feats) == r["context"]["matched"] or r["context"]["matched"] <= 100, \
        f"window {win}: matched {r['context']['matched']} > page size"
    out = {}
    for f in feats:
        if f["properties"].get("eo:cloud_cover", 100) > 40:
            continue
        tile = next((TILE_TOKENS[k] for k in TILE_TOKENS if k in f["id"]), None)
        if tile is None:
            continue
        out.setdefault(tile, []).append((f["properties"]["eo:cloud_cover"], f["id"], f["assets"]))
    return {t: sorted(v)[:3] for t, v in out.items()}

def fetch_nbr(asset, tag):
    """Range-read nir08+swir22 over scar-bbox window at 20m -> NBR int16 x10000 cache."""
    out = NBR_DIR / f"{tag}.tif"
    if out.exists():
        return True
    with rasterio.open(asset["nir08"]["href"]) as src:
        epsg = src.crs.to_epsg()
        tr2 = Transformer.from_crs(4326, epsg, always_xy=True)
        x0, y0 = tr2.transform(BBOX4326[0], BBOX4326[1])
        x1, y1 = tr2.transform(BBOX4326[2], BBOX4326[3])
        w = from_bounds(x0, y0, x1, y1, src.transform)
        co, ro = max(0.0, w.col_off), max(0.0, w.row_off)
        cw, ch = min(w.width, src.width - co), min(w.height, src.height - ro)
        w = Window(co, ro, cw, ch)
        if w.width < 2 or w.height < 2:
            return False
        oh, ow = max(1, round(w.height / 2)), max(1, round(w.width / 2))
        nir = src.read(1, window=w, out_shape=(oh, ow)).astype("float32")
        with rasterio.open(asset["swir22"]["href"]) as s2:
            sw = s2.read(1, window=w, out_shape=(oh, ow)).astype("float32")
    bad = (nir >= 32767) | (sw >= 32767)
    nbr = np.where(bad, -9999, np.round((nir - sw) / np.maximum(nir + sw, 1e-6) * 10000)).astype("int16")
    tr_out = Affine(src.transform.a * 2, 0, src.transform.c + w.col_off * src.transform.a,
                    0, src.transform.e * 2, src.transform.f + w.row_off * src.transform.e)
    with rasterio.open(out, "w", driver="GTiff", width=ow, height=oh, count=1,
                       dtype="int16", crs=CRS.from_epsg(epsg), transform=tr_out,
                       nodata=-9999, compress="deflate") as dst:
        dst.write(nbr, 1)
    return True

def to_grid(tif_path):
    """Reproject a tile raster into the working grid buffer (first-valid wins)."""
    with rasterio.open(tif_path) as src:
        arr = src.read(1).astype("float32")
        arr = np.where(arr <= -9999, np.nan, arr / 10000.0)
    buf = np.full((H, W), np.nan, dtype="float32")
    tmp = np.full((H, W), np.nan, dtype="float32")
    reproject(arr, tmp, src_transform=src.transform, src_crs=src.crs,
              dst_transform=GRID_TR, dst_crs=CRS.from_epsg(32611),
              resampling=Resampling.bilinear)
    ok = np.isnan(buf)
    buf[ok] = tmp[ok]
    return buf

def main():
    # 1. select + fetch NBR scenes
    jobs = []
    for win in WINDOWS:
        sel = select(win)
        for tile, lst in sel.items():
            for cloud, eid, assets in lst:
                jobs.append((win, tile, eid, assets))
    print(f"selected {len(jobs)} scenes; fetching NBR (cached)")
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda j: fetch_nbr(j[3], j[2]), jobs))
    print(f"fetch done in {time.time()-t0:.0f}s")

    # 2. per-window medians on grid
    med = {}
    for win in WINDOWS:
        acc, cnt = np.full((H, W), 0.0), np.zeros((H, W))
        for (w_, tile, eid, _a) in jobs:
            if w_ != win:
                continue
            p = NBR_DIR / f"{eid}.tif"
            if not p.exists():
                continue
            g = to_grid(p)
            acc += np.where(np.isnan(g), 0, g); cnt += (~np.isnan(g))
        med[win] = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)

    burn = gpd.read_file(BURN)
    burn = burn.make_valid() if (~burn.is_valid).any() else burn
    burn = burn[burn.geom_type.isin(["Polygon", "MultiPolygon"])].explode()
    burn = burn.to_crs(32611)  # rasterize needs geometries in the grid CRS (QA-class bug)
    mask = rasterio.features.rasterize([g for g in burn.geometry], out_shape=(H, W),
                                       transform=GRID_TR, fill=0, all_touched=True).astype(bool)

    dnbr_imm = med["base"] - med["imm"]
    dnbr_ext = med["base"] - med["ext"]
    off = float(np.nanmedian(dnbr_imm[~mask & ~np.isnan(dnbr_imm)]))
    print(f"offset (unburned median dNBR_imm) = {off:+.3f}")
    dnbr_imm -= off; dnbr_ext -= off

    # 3. recovery classes from cached NDVI (same windows as ndvi_maps)
    ND = RAW / "ndvi_20m"
    def ndvi_med(months):
        acc, cnt = np.full((H, W), 0.0), np.zeros((H, W))
        for f in sorted(glob.glob(str(ND / "*.qc.json"))):
            qc = json.load(open(f))
            if qc["date"][:7] not in months:
                continue
            g = to_grid(f.replace(".qc.json", ".tif"))
            acc += np.where(np.isnan(g), 0, g); cnt += (~np.isnan(g))
        return np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
    BASE_M = ["2024-07", "2024-08", "2024-09"]   # month prefixes, as ndvi_maps uses
    EXT_M = ["2026-07", "2026-08", "2026-09"]
    delta = ndvi_med(EXT_M) - ndvi_med(BASE_M)
    rec_class = np.where(delta >= -0.05, 2, np.where(delta >= -0.15, 1, 0))

    # 4. DEM slope/aspect
    dem = np.full((H, W), np.nan)
    d30 = post({"collections": ["cop-dem-glo-30"], "bbox": list(BBOX4326), "limit": 6})
    for f in d30["features"]:
        p = RAW / f"dem_{f['id']}.tif"
        if not p.exists():
            # window-read only the scar-box portion of each 1deg DEM tile (slow link)
            with rasterio.open(f["assets"]["data"]["href"]) as src:
                b = f["bbox"]  # DEM tile bbox is 4326; window = scar-box intersection
                w = from_bounds(max(b[0], BBOX4326[0]), max(b[1], BBOX4326[1]),
                                min(b[2], BBOX4326[2]), min(b[3], BBOX4326[3]), src.transform)
                co, ro = max(0.0, w.col_off), max(0.0, w.row_off)
                cw = int(min(w.width, src.width - co)); ch = int(min(w.height, src.height - ro))
                w = Window(co, ro, cw, ch)
                dem_arr = src.read(1, window=w).astype("float32")
                tr_w = Affine(src.transform.a, 0, src.transform.c + w.col_off * src.transform.a,
                              0, src.transform.e, src.transform.f + w.row_off * src.transform.e)
                with rasterio.open(p, "w", driver="GTiff", width=cw, height=ch, count=1,
                                   dtype="float32", crs=src.crs, transform=tr_w,
                                   nodata=-32768, compress="deflate") as dst:
                    dst.write(dem_arr, 1)
        tmp = np.full((H, W), np.nan)
        with rasterio.open(p) as src:
            reproject(src.read(1).astype("float32"), tmp, src_transform=src.transform,
                      src_crs=src.crs, dst_transform=GRID_TR, dst_crs=CRS.from_epsg(32611),
                      resampling=Resampling.bilinear)
        ok = np.isnan(dem)
        dem[ok] = tmp[ok]
    dem = np.where(dem < -1000, np.nan, dem)
    dy, dx = np.gradient(dem, 20)
    slope = np.degrees(np.arctan(np.hypot(dx, dy)))
    aspect = (np.degrees(np.arctan2(dy, dx)) + 90) % 360  # compass from north
    aspect = np.where(slope < 1, np.nan, aspect)

    # 5. stats
    sev_bins = [-0.5, -0.25, -0.1, 0.1, 0.27, 0.44, 0.66, 1.31]
    sev_labels = ["enh-hi", "enh-lo", "unburned", "low", "mod-low", "mod-high", "high"]
    sev = np.digitize(dnbr_imm, sev_bins) - 1
    sev = np.clip(sev, 0, len(sev_labels) - 1)
    stats = {"offset": off, "grid": [W, H], "severity_class_pct": {}, "recovery_by_severity": {},
             "recovery_by_slope": {}, "recovery_by_aspect": {}}
    valid = mask & ~np.isnan(dnbr_imm) & ~np.isnan(delta) & ~np.isnan(slope)
    for i, lab in enumerate(sev_labels):
        s = valid & (sev == i)
        if s.sum():
            stats["severity_class_pct"][lab] = round(float(s.sum() / mask.sum()) * 100, 1)
            stats["recovery_by_severity"][lab] = round(float(np.nanmean(rec_class[s] == 2)) * 100, 1)
    for lo, hi in [(0, 15), (15, 30), (30, 90)]:
        s = valid & (slope >= lo) & (slope < hi)
        if s.sum():
            stats["recovery_by_slope"][f"{lo}-{hi}deg"] = round(float(np.nanmean(rec_class[s] == 2)) * 100, 1)
    north = valid & ((aspect >= 270) | (aspect < 90))
    south = valid & (aspect >= 90) & (aspect < 270)
    for nm, s in [("north", north), ("south", south)]:
        if s.sum():
            stats["recovery_by_aspect"][nm] = round(float(np.nanmean(rec_class[s] == 2)) * 100, 1)
    print(json.dumps(stats, indent=1))
    (STATS / "dnbr_stratify_stats.json").write_text(json.dumps(stats, indent=1))

    # 6. figures
    fig, axes = plt.subplots(1, 2, figsize=(13, 6))
    sev_cmap = ListedColormap(["#2c7bb6", "#91cf60", "#ffffbf", "#fdae61", "#d7191c", "#8b0000", "#3b0000"])
    im0 = axes[0].imshow(np.where(valid, dnbr_imm, np.nan), cmap=sev_cmap,
                         norm=BoundaryNorm(sev_bins, len(sev_labels), clip=False),
                         extent=[X0, X1, Y0, Y1], interpolation="nearest")
    axes[0].set_title(f"dNBR severity (immediate, offset {off:+.2f})")
    axes[0].set_xlabel("UTM easting (km)"); axes[0].set_ylabel("UTM northing (km)")
    axes[0].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1000:.0f}"))
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1000:.0f}"))
    cb0 = fig.colorbar(im0, ax=axes[0], ticks=sev_bins[:-1])
    cb0.set_ticklabels(sev_labels)
    rec_cmap = ListedColormap(["#d7191c", "#fdae61", "#1a9641"])
    im1 = axes[1].imshow(np.where(valid, rec_class, np.nan), cmap=rec_cmap,
                         norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5], 3),
                         extent=[X0, X1, Y0, Y1], interpolation="nearest")
    axes[1].set_title("NDVI recovery class (Jul-Sep 24 -> Jul-Sep 26)")
    axes[1].set_xlabel("UTM easting (km)"); axes[1].set_ylabel("UTM northing (km)")
    axes[1].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1000:.0f}"))
    axes[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1000:.0f}"))
    cb1 = fig.colorbar(im1, ax=axes[1], ticks=[0, 1, 2])
    cb1.set_ticklabels(["not recovered", "partial", "recovered"])
    fig.tight_layout(); fig.savefig(FIG / "dnbr_severity.png", dpi=130); plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    for ax, key, title in [(axes[0], "recovery_by_severity", "% recovered by dNBR severity"),
                           (axes[1], "recovery_by_slope", "% recovered by slope"),
                           (axes[2], "recovery_by_aspect", "% recovered by aspect")]:
        d = stats[key]
        ax.bar(range(len(d)), list(d.values()), color="#1a9641")
        ax.set_xticks(range(len(d)), list(d.keys()), rotation=30, ha="right")
        ax.set_ylim(0, 112); ax.set_title(title); ax.set_ylabel("% pixels recovered")
        for i, v in enumerate(d.values()):
            ax.text(i, v + 1.5, f"{v:.0f}", ha="center")
    fig.tight_layout(); fig.savefig(FIG / "stratification.png", dpi=130); plt.close(fig)
    print("figures written")

if __name__ == "__main__":
    main()
