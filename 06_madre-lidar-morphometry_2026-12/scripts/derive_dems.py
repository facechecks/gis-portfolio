"""Derive per-zone 1 m DEMs + morphometrics from downloaded 3DEP LPC tiles.

Defaults (user-approved 2026-12-17): grid EPSG:32611 (UTM 11N, matches P01 DEM),
1 m cells, ground class = 2 only, geoid reconciliation z_2023 += (N18 - N12B) at zone
centroid (NGS geoid API, keyless). Outputs: outputs/dems/<zone>_<epoch>_dem.tif,
outputs/morph/<zone>_<epoch>_slope.tif + _rough.tif + morph_stats.json,
outputs/dems/AB_difference.tif + figures/dem_qa_<zone>.png. Run:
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
ALB = "+proj=aead +lat_1=29.5 +lat_2=45.5 +lat_0=23 +lon_0=-96 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"  # placeholder; use ESRI:102009
TRANS = Transformer.from_crs("ESRI:102009", CRS, always_xy=True)

zones = json.load(open(os.path.join(ROOT, "outputs", "raw", "zones.json")))
log = open(os.path.join(ROOT, "outputs", "dems", "derive_log.txt"), "w", buffering=1)

def geoid(lat, lon, model):
    u = f"https://geodesy.noaa.gov/api/geoid/ght?lat={lat}&lon={lon}&model={model}"
    return json.load(urllib.request.urlopen(u, timeout=30))["geoidHeight"]

def grid_points(zone, epoch):
    """Accumulate ground-class points into 1 m sums/counts over zone bbox."""
    tiles = zones[zone]["tiles"][epoch]
    paths = [os.path.join(LAZ, zone, t + ".laz") for t in tiles]
    # bbox via header min/max (Albers for 2018, UTM for 2023) -> transform corners
    xs_all, ys_all = [], []
    for p in paths:
        with laspy.open(p) as fh:
            h = fh.header
            if epoch.startswith("2018"):
                x0, y0 = TRANS.transform(h.mins[0], h.mins[1])
                x1, y1 = TRANS.transform(h.maxs[0], h.maxs[1])
            else:
                x0, y0, x1, y1 = h.mins[0], h.mins[1], h.maxs[0], h.maxs[1]
            xs_all += [x0, x1]; ys_all += [y0, y1]
    pad = 10.0
    minx, maxx = min(xs_all) - pad, max(xs_all) + pad
    miny, maxy = min(ys_all) - pad, max(ys_all) + pad
    nx, ny = int(round((maxx - minx) / RES)), int(round((maxy - miny) / RES))
    ssum = np.zeros((ny, nx), np.float64)
    scnt = np.zeros((ny, nx), np.float64)
    npts = 0
    for p in paths:
        with laspy.open(p) as fh:
            for ch in fh.chunk_iterator(400_000):
                c = np.asarray(ch.classification)
                m = c == 2
                if not m.any():
                    continue
                x = np.asarray(ch.x)[m]; y = np.asarray(ch.y)[m]; z = np.asarray(ch.z)[m]
                npts += int(m.sum())
                if epoch.startswith("2018"):
                    x, y = TRANS.transform(x, y)
                ix = ((x - minx) / RES).astype(int)
                iy = ((y - miny) / RES).astype(int)
                ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
                np.add.at(ssum, (iy[ok], ix[ok]), z[ok])
                np.add.at(scnt, (iy[ok], ix[ok]), 1)
        log.write(f"{zone}/{epoch} tile done: {os.path.basename(p)}\n")
    return ssum, scnt, minx, miny, nx, ny, npts

def write_dem(ssum, scnt, minx, miny, nx, ny, name):
    dem = np.where(scnt > 0, ssum / np.maximum(scnt, 1), np.nan).astype(np.float32)
    tr = from_origin(minx, miny + ny * RES, RES, RES)
    with rasterio.open(os.path.join(DEM, name), "w", driver="GTiff", width=nx, height=ny,
                       count=1, dtype="float32", crs=CRS, transform=tr, nodata=np.nan) as dst:
        dst.write(dem, 1)
    return dem

def morphometrics(dem, name):
    valid = ~np.isnan(dem)
    gy, gx = np.gradient(dem)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    # roughness: std of 3x3 residual from mean
    k = 3
    pad = np.pad(dem, k, constant_values=np.nan)
    stack = np.stack([pad[i:i + dem.shape[0], j:j + dem.shape[1]]
                      for i in range(2 * k + 1) for j in range(2 * k + 1)])
    with np.errstate(invalid="ignore"):
        mu = np.nanmean(stack, axis=0)
        rough = np.sqrt(np.nanmean((stack - mu) ** 2, axis=0))
    for arr, tag in ((slope, "slope"), (rough, "rough")):
        with rasterio.open(os.path.join(MORPH, f"{name}_{tag}.tif"), "w", driver="GTiff",
                           width=dem.shape[1], height=dem.shape[0], count=1, dtype="float32",
                           crs=CRS, transform=from_origin(0, 0, RES, RES), nodata=np.nan) as dst:
            dst.write(arr.astype(np.float32), 1)
    cov = float(valid.mean())
    return {"coverage": cov, "slope_mean": float(np.nanmean(slope)),
            "slope_p95": float(np.nanpercentile(slope, 95)),
            "rough_mean": float(np.nanmean(rough)), "elev_mean": float(np.nanmean(dem)),
            "elev_min": float(np.nanmin(dem)), "elev_max": float(np.nanmax(dem))}

def qa_fig(zone, dems, diffs):
    fig, axes = plt.subplots(1, 1 + len(diffs) + len(dems), figsize=(4 * (2 + len(diffs)), 4))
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
    dems = {}
    for epoch in zones[zone]["epochs"]:
        ssum, scnt, minx, miny, nx, ny, npts = grid_points(zone, epoch)
        if epoch.startswith("2023"):
            pass  # delta applied below via z shift at accumulate time? apply post-hoc on dem
        dem = write_dem(ssum, scnt, minx, miny, nx, ny, f"{zone}_{epoch}_dem.tif")
        if epoch.startswith("2023"):
            dem = dem + delta  # express on 2018 (Geoid12B) convention
        dems[epoch] = dem
        stats[f"{zone}_{epoch}"] = morphometrics(dem, f"{zone}_{epoch}")
        stats[f"{zone}_{epoch}"]["npts"] = npts
        stats[f"{zone}_{epoch}"]["geoid_delta"] = delta
        log.write(f"zone {zone} {epoch}: {stats[f'{zone}_{epoch}']}\n")
    diffs = {}
    if "2018" in dems and any(e.startswith("2023") for e in dems):
        e23 = [e for e in dems if e.startswith("2023")][0]
        d2018 = dems["2018"]
        d2023 = dems[e23]
        if d2018.shape == d2023.shape:
            diff = d2023 - d2018
            with rasterio.open(os.path.join(DEM, f"{zone}_difference.tif"), "w", driver="GTiff",
                               width=diff.shape[1], height=diff.shape[0], count=1, dtype="float32",
                               crs=CRS, transform=from_origin(0, 0, RES, RES), nodata=np.nan) as dst:
                dst.write(diff.astype(np.float32), 1)
            diffs["23-18"] = diff
            v = diff[~np.isnan(diff)]
            stats[f"{zone}_diff"] = {"mean": float(v.mean()), "std": float(v.std()),
                                     "p1": float(np.percentile(v, 1)), "p99": float(np.percentile(v, 99)),
                                     "n": int(v.size)}
            log.write(f"zone {zone} diff: {stats[f'{zone}_diff']}\n")
    qa_fig(zone, dems, diffs)

json.dump(stats, open(os.path.join(ROOT, "outputs", "morph", "morph_stats.json"), "w"), indent=1)
log.write("ALL DONE\n")
print("ALL DONE", flush=True)
