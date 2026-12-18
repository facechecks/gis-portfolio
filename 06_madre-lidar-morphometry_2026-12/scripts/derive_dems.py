"""Derive per-zone 1 m DEMs + morphometrics from downloaded 3DEP LPC tiles.

Defaults (user-approved 2026-12-17): grid EPSG:32611 (UTM 11N, matches P01 DEM),
1 m cells, ground class = 2 only, geoid reconciliation z_2023 += (N18 - N12B) at
zone centroid (NGS geoid API, keyless) applied BEFORE writing, so all DEM files
share the 2018/Geoid12B convention. Per-zone COMMON grid across epochs (union of
tile headers) so the difference DEM is well-defined. Outputs:
outputs/dems/<zone>_<epoch>_dem.tif, outputs/dems/<zone>_difference.tif,
outputs/morph/<zone>_<epoch>_slope.tif + _rough.tif + morph_stats.json,
figures/dem_qa_<zone>.png. Run:
python scripts/derive_dems.py   (from project root; heavy, run in background)
"""
import json, os, glob, urllib.request
import numpy as np
import laspy, rasterio
from rasterio.transform import from_origin
from pyproj import Transformer
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAZ = os.path.join(ROOT, "outputs", "raw", "laz")
DEM = os.path.join(ROOT, "outputs", "dems")
MORPH = os.path.join(ROOT, "outputs", "morph")
FIG = os.path.join(ROOT, "outputs", "figures")
for d in (DEM, MORPH, FIG):
    os.makedirs(d, exist_ok=True)
RES = 1.0
CRS = "EPSG:32611"
# 2018 LPC tiles: NAD83(2011) / Conus Albers (verified vs zone centroids; ESRI:102009
# is NAD83 LCC -- WRONG, caught 2026-12-18). 2023 Gaps tiles carry NO embedded CRS;
# use proj:wkt2 from the VPC (zone A = UTM 10N CM -123, zone B = UTM 11N).
ALB = "+proj=aea +lat_1=29.5 +lat_2=45.5 +lat_0=23 +lon_0=-96 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
TRANS_ALB = Transformer.from_crs(ALB, CRS, always_xy=True)

def gaps_transformers():
    """tile name -> Transformer built from VPC proj:wkt2 (cached)."""
    lookup, cache = {}, {}
    for vpc_file in glob.glob(os.path.join(ROOT, "outputs", "raw", "*.vpc")):
        v = json.load(open(vpc_file))
        feats = v.get("features", v if isinstance(v, list) else [])
        for f in feats:
            wkt = f.get("properties", {}).get("proj:wkt2")
            if wkt:
                lookup[f["id"]] = wkt
    def get(name):
        if name not in cache:
            cache[name] = Transformer.from_crs(lookup[name], CRS, always_xy=True)
        return cache[name]
    return get
GAPS_TRANS = gaps_transformers()

zones = json.load(open(os.path.join(ROOT, "outputs", "raw", "zones.json")))
log = open(os.path.join(ROOT, "outputs", "dems", "derive_log.txt"), "w", buffering=1)

def geoid(lat, lon, model):
    u = f"https://geodesy.noaa.gov/api/geoid/ght?lat={lat}&lon={lon}&model={model}"
    return json.load(urllib.request.urlopen(u, timeout=30))["geoidHeight"]

def tile_paths(zone, epoch):
    tiles = zones[zone]["tiles"][epoch]
    return [os.path.join(LAZ, zone, t + ".laz") for t in tiles]

def tile_transform(path, epoch):
    """Per-tile transformer into EPSG:32611 (2018: Conus Albers; 2023: VPC proj:wkt2)."""
    if epoch.startswith("2018"):
        return TRANS_ALB
    name = os.path.basename(path)[:-4]
    return GAPS_TRANS(name)

def tile_bbox(paths, epoch):
    """Union bbox in EPSG:32611 from LAS headers, per-tile CRS."""
    xs, ys = [], []
    for p in paths:
        tr = tile_transform(p, epoch)
        with laspy.open(p) as fh:
            h = fh.header
            x0, y0 = tr.transform(h.mins[0], h.mins[1])
            x1, y1 = tr.transform(h.maxs[0], h.maxs[1])
            xs += [x0, x1]; ys += [y0, y1]
    return min(xs), min(ys), max(xs), max(ys)

def accumulate(paths, epoch, minx, miny, nx, ny):
    """Ground-class (2) points -> 1 m sum/count grids over the COMMON zone bbox."""
    ssum = np.zeros((ny, nx), np.float64)
    scnt = np.zeros((ny, nx), np.float64)
    npts = 0
    for p in paths:
        tr = tile_transform(p, epoch)
        with laspy.open(p) as fh:
            for ch in fh.chunk_iterator(400_000):
                c = np.asarray(ch.classification)
                m = c == 2
                if not m.any():
                    continue
                x = np.asarray(ch.x)[m]; y = np.asarray(ch.y)[m]; z = np.asarray(ch.z)[m]
                npts += int(m.sum())
                x, y = tr.transform(x, y)
                ix = ((x - minx) / RES).astype(int)
                iy = ((y - miny) / RES).astype(int)
                ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
                np.add.at(ssum, (iy[ok], ix[ok]), z[ok])
                np.add.at(scnt, (iy[ok], ix[ok]), 1)
        log.write(f"tile done: {os.path.basename(p)}\n")
    return ssum, scnt, npts

def write_raster(path, arr, tr):
    with rasterio.open(path, "w", driver="GTiff", width=arr.shape[1], height=arr.shape[0],
                       count=1, dtype="float32", crs=CRS, transform=tr, nodata=np.nan) as dst:
        dst.write(arr.astype(np.float32), 1)

def morphometrics(dem, name, tr):
    valid = ~np.isnan(dem)
    gy, gx = np.gradient(dem)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    k = 3
    pad = np.pad(dem, k, constant_values=np.nan)
    stack = np.stack([pad[i:i + dem.shape[0], j:j + dem.shape[1]]
                      for i in range(2 * k + 1) for j in range(2 * k + 1)])
    with np.errstate(invalid="ignore"):
        mu = np.nanmean(stack, axis=0)
        rough = np.sqrt(np.nanmean((stack - mu) ** 2, axis=0))
    write_raster(os.path.join(MORPH, f"{name}_slope.tif"), slope, tr)
    write_raster(os.path.join(MORPH, f"{name}_rough.tif"), rough, tr)
    return {"coverage": float(valid.mean()), "slope_mean": float(np.nanmean(slope)),
            "slope_p95": float(np.nanpercentile(slope, 95)),
            "rough_mean": float(np.nanmean(rough)), "elev_mean": float(np.nanmean(dem)),
            "elev_min": float(np.nanmin(dem)), "elev_max": float(np.nanmax(dem))}

def qa_fig(zone, dems, diffs):
    n = 1 + len(diffs) + len(dems)
    fig, axes = plt.subplots(1, n, figsize=(4.2 * n, 4.2))
    axes = np.atleast_1d(axes)
    hs = np.hypot(np.gradient(dems["2018"])[1], np.gradient(dems["2018"])[0])
    axes[0].imshow(hs, cmap="gray")
    axes[0].set_title(f"{zone} 2018 hillshade")
    for i, (k, d) in enumerate(diffs.items()):
        axes[1 + i].imshow(d, cmap="RdBu_r", vmin=-3, vmax=3)
        axes[1 + i].set_title(f"{k} diff (m)")
    for i, (k, d) in enumerate(dems.items()):
        axes[1 + len(diffs) + i].imshow(d, cmap="terrain")
        axes[1 + len(diffs) + i].set_title(f"{k} DEM")
    for a in axes:
        a.axis("off")
    fig.suptitle(f"P06 zone {zone} QA")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"dem_qa_{zone}.png"), dpi=110)
    plt.close(fig)

stats = {}
for zone in ("A", "B", "C"):
    zc = zones[zone]["centroid"]
    n12, n18 = geoid(zc[1], zc[0], 13), geoid(zc[1], zc[0], 14)
    delta = n18 - n12
    log.write(f"zone {zone}: N12B={n12} N18={n18} delta={delta:.4f} m\n")
    paths_by_epoch = {}
    minx = miny = np.inf; maxx = maxy = -np.inf
    for epoch in zones[zone]["epochs"]:
        paths = tile_paths(zone, epoch)
        paths_by_epoch[epoch] = paths
        x0, y0, x1, y1 = tile_bbox(paths, epoch)
        minx, miny, maxx, maxy = min(minx, x0), min(miny, y0), max(maxx, x1), max(maxy, y1)
    pad = 10.0
    minx -= pad; miny -= pad; maxx += pad; maxy += pad
    nx = int(round((maxx - minx) / RES)); ny = int(round((maxy - miny) / RES))
    tr = from_origin(minx, miny + ny * RES, RES, RES)
    log.write(f"zone {zone} common grid: {nx}x{ny} origin=({minx:.1f},{miny + ny * RES:.1f})\n")
    dems = {}
    for epoch, paths in paths_by_epoch.items():
        ssum, scnt, npts = accumulate(paths, epoch, minx, miny, nx, ny)
        dem = np.where(scnt > 0, ssum / np.maximum(scnt, 1), np.nan)
        if epoch.startswith("2023"):
            dem = dem + delta
        dem = dem.astype(np.float32)
        write_raster(os.path.join(DEM, f"{zone}_{epoch}_dem.tif"), dem, tr)
        dems[epoch] = dem
        stats[f"{zone}_{epoch}"] = morphometrics(dem, f"{zone}_{epoch}", tr)
        stats[f"{zone}_{epoch}"]["npts"] = npts
        stats[f"{zone}_{epoch}"]["geoid_delta"] = delta
        log.write(f"zone {zone} {epoch}: {stats[f'{zone}_{epoch}']}\n")
    diffs = {}
    e23 = [e for e in dems if e.startswith("2023")]
    if "2018" in dems and e23:
        diff = dems[e23[0]] - dems["2018"]
        write_raster(os.path.join(DEM, f"{zone}_difference.tif"), diff, tr)
        diffs["23-18"] = diff
        v = diff[~np.isnan(diff)]
        both = (~np.isnan(dems["2018"])) & (~np.isnan(dems[e23[0]]))
        stats[f"{zone}_diff"] = {"mean": float(v.mean()), "std": float(v.std()),
                                 "p1": float(np.percentile(v, 1)), "p99": float(np.percentile(v, 99)),
                                 "n": int(v.size), "n_both": int(both.sum())}
        log.write(f"zone {zone} diff: {stats[f'{zone}_diff']}\n")
    qa_fig(zone, dems, diffs)

json.dump(stats, open(os.path.join(ROOT, "outputs", "morph", "morph_stats.json"), "w"), indent=1)
log.write("ALL DONE\n")
print("ALL DONE", flush=True)
