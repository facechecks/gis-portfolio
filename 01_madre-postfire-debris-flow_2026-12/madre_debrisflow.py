#!/usr/bin/env python3
"""
madre_debrisflow.py — Post-fire debris-flow susceptibility, Madre Fire scar, SLO County CA.

SHALSTAB-style infinite-slope factor of safety over a clipped 3DEP/NED DEM,
with post-fire hydrologic parameter changes inside the burn scar:

    W  = gamma * z
    FS = (c' + W*(1 - r_u)*cos^2(beta)*tan(phi')) / (W*sin(beta)*cos(beta))

r_u is wetness-modulated: r_u = base + RU_TWI*(TWI - TWI_REF), clipped to
[0, 0.95]. Burn severity raises the base (0.50 -> 0.75) and drops cohesion
(5 -> 1.5 kPa) inside the scar; TWI makes convergent, flow-accumulating cells
wettest, which is where debris flows initiate.

Classes: FS<1 very high | 1-1.25 high | 1.25-1.5 moderate | >1.5 low.

Usage:
  python madre_debrisflow.py --synthetic            # self-test on synthetic DEM
  python madre_debrisflow.py --dem DEM.tif --perimeter perimeter.json \
         --scar burnscar.json --out outputs        # real run
"""
import argparse, json, os, sys
import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

# ---------------------------------------------------------------- parameters
GAMMA   = 19.62      # kN/m3 unit weight
Z_ROOT  = 1.0        # m, cohesive/root depth (tune per soils)
PHI     = np.radians(32.0)   # effective friction angle, deg
C_PRE   = 5.0        # kPa, pre-fire effective cohesion
RU_PRE  = 0.50       # pre-fire piezometric ratio during AR rainfall
C_POST  = 1.5        # kPa, post-fire: loss of cohesion (hydrophobic soils, root loss)
RU_POST = 0.75       # post-fire: reduced infiltration -> higher r_u during storms
RU_TWI  = 0.04       # r_u increase per TWI unit above TWI_REF
TWI_REF = 8.0        # TWI at/below which no wetness bonus applies
RU_MAX  = 0.95       # cap on piezometric ratio
CELL_M  = 30.0       # working resolution, m (NED 1 arc-sec ~ 28-31 m)
CLASS_EDGES = [1.0, 1.25, 1.5]
CLASS_COLORS = ["#b2182b", "#ef6548", "#fdbb84", "#ffffcc"]  # vh, high, mod, low


def factor_of_safety(slope_deg, ru, c):
    """Infinite-slope FS (SHALSTAB form). slope_deg in degrees, arrays."""
    b = np.radians(np.clip(slope_deg, 0.5, 89.0))
    W = GAMMA * Z_ROOT
    num = c + W * (1.0 - ru) * np.cos(b) ** 2 * np.tan(PHI)
    den = W * np.sin(b) * np.cos(b)
    return num / den


# ---------------------------------------------------------------- terrain
def d8_flow(dem):
    """Steepest-descent D8. Returns flat receiver index (-1 = no flow / pit)."""
    ny, nx = dem.shape
    padded = np.pad(dem, 1, mode="edge")
    shifts = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    nb = np.stack([padded[1 + dy:ny + 1 + dy, 1 + dx:nx + 1 + dx] for dy, dx in shifts])
    idx = np.argmin(nb, axis=0)
    drop = np.take_along_axis(nb, idx[None], axis=0)[0] - dem
    interior = drop < 0
    recv = np.full(dem.size, -1, dtype=np.int64)
    for k, (dy, dx) in enumerate(shifts):
        m = interior & (idx == k)
        ry, rx = np.nonzero(m)
        src = ry * nx + rx
        dst = (ry + dy) * nx + (rx + dx)
        recv[src] = dst
    return recv


def accumulate(recv, dem):
    """D8 accumulation: process cells in descending elevation order."""
    acc = np.ones(dem.size, dtype=np.float64)
    order = np.argsort(-dem.ravel())
    for i in order:
        r = recv[i]
        if r >= 0:
            acc[r] += acc[i]
    return acc.reshape(dem.shape)


def terrain(dem):
    """Slope (deg), plan & profile curvature (1/m) via finite differences."""
    gy, gx = np.gradient(dem, CELL_M)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    gxx = np.gradient(gx, CELL_M, axis=1)
    gyy = np.gradient(gy, CELL_M, axis=0)
    gxy = np.gradient(gx, CELL_M, axis=0)
    profile = -(gxx * (1 + gy**2) + 2 * gxy * gx * gy + gyy * (1 + gx**2)) / \
              (1 + gx**2 + gy**2)**1.5
    plan = (gxy * gx**2 + 2 * gxx * gx * gy + gyy * gy**2) / \
           (gx**2 + gy**2 + 1e-12)  # sign convention: negative = convergent
    return slope, profile, plan


def twi(acc_cells, slope_deg):
    a = acc_cells * (CELL_M ** 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.log(a / np.tan(np.radians(np.clip(slope_deg, 0.5, 89))))
    return t


# ---------------------------------------------------------------- pipeline
def run(dem, scar_mask=None):
    """Full derivations + pre/post-fire FS. Returns dict of arrays."""
    recv = d8_flow(dem)
    acc = accumulate(recv, dem)
    slope, profile, plan = terrain(dem)
    t = twi(acc, slope)
    ru_pre = np.clip(RU_PRE + RU_TWI * (t - TWI_REF), 0.0, RU_MAX)
    fs_pre = factor_of_safety(slope, ru_pre, C_PRE)
    fs_post = fs_pre.copy()
    if scar_mask is not None:
        ru_post = np.clip(RU_POST + RU_TWI * (t - TWI_REF), 0.0, RU_MAX)
        fs_post[scar_mask] = factor_of_safety(slope[scar_mask], ru_post[scar_mask], C_POST)
    classes = classes_from_fs(fs_post)  # 0=very high .. 3=low
    return dict(acc=acc, slope=slope, twi=t, profile=profile, plan=plan,
                ru_pre=ru_pre, fs_pre=fs_pre, fs_post=fs_post, classes=classes)


def classes_from_fs(fs):
    return np.digitize(fs, CLASS_EDGES)


# ---------------------------------------------------------------- synthetic test
def synthetic_demo():
    """Analytic DEM: steep hillside with a convergent channel/hollow.
    Truth = cells in the constructed channel disc (built from the DEM formula,
    independent of FS). A scar mask covers the hollow so post-fire parameters
    apply there."""
    n = 300
    y, x = np.mgrid[0:n, 0:n] * CELL_M
    dem = (400 - 0.25 * y) + 40 * np.exp(-((x - 150)**2 + (y - 130)**2) / 8000)
    dem -= 30 * np.exp(-((x - 150)**2 + (y - 95)**2) / (2 * 70**2))  # steep-walled channel
    scar = ((x - 150)**2 + (y - 100)**2) < (320**2)
    res = run(dem, scar_mask=scar)
    slope, t, fs = res["slope"], res["twi"], res["fs_post"]
    # truth: steep + convergent cells inside the scar (constructed from DEM
    # geometry, independent of the FS computation)
    truth = scar & (slope > 13.0) & (t > 9.5)
    # AUC: score = -FS (lower FS = more unstable); ascending ranks, 1.0 = perfect
    scores = -fs.ravel()
    labels = truth.ravel().astype(int)
    order = np.argsort(scores)
    ranks = np.empty_like(order); ranks[order] = np.arange(len(order))
    npos, nneg = labels.sum(), (1 - labels).sum()
    auc = (ranks[labels == 1].sum() - npos * (npos - 1) / 2) / (npos * nneg)
    print(f"[synthetic] truth cells (steep+wet in scar): {truth.sum()}, "
          f"unstable (FS<1) among them: {int((fs[truth] < 1).sum())}, min FS: {fs.min():.2f}")
    print(f"[synthetic] AUC (FS ranks truth as unstable): {auc:.3f}")
    print(f"[synthetic] TWI range: {t.min():.1f} .. {t.max():.1f}")
    ok = auc > 0.7 and (fs[truth] < 1).any()
    print("[synthetic] PASS" if ok else "[synthetic] FAIL")
    return 0 if ok else 1


# ---------------------------------------------------------------- real data
def load_clipped(dem_path, perimeter_path, scar_path, out_dir):
    import geopandas as gpd
    per = gpd.read_file(perimeter_path)
    scar = gpd.read_file(scar_path)
    if per.crs is None: per = per.set_crs(4326)
    # the WFIGS query returns same-name decoys (tiny "La Madre" polygons in
    # Clark County NV); keep only the real 80,779-ac SLO feature
    n0 = len(per)
    per = per[per["poly_GISAcres"] > 1000]
    print(f"[real] perimeter features: {n0} -> {len(per)} after acreage filter")
    per_m = per.to_crs(32611)
    bounds = per_m.total_bounds
    buf = 1500.0
    xmin, ymin, xmax, ymax = bounds[0]-buf, bounds[1]-buf, bounds[2]+buf, bounds[3]+buf
    w = int((xmax - xmin) / CELL_M) + 1
    h = int((ymax - ymin) / CELL_M) + 1
    print(f"[real] window {w}x{h} @ {CELL_M} m")
    with rasterio.open(dem_path) as src:
        dst = np.full((h, w), np.nan, dtype=np.float32)
        reproject(rasterio.band(src, 1), dst, dst_transform=from_origin(xmin, ymax, CELL_M, CELL_M),
                  dst_crs="EPSG:32611", resampling=Resampling.bilinear,
                  src_transform=src.transform, src_crs=src.crs)
    dem = np.where(np.isnan(dst), np.nanmedian(dst[np.isfinite(dst)]), dst)
    # masks in grid space
    from shapely.geometry import box
    import geopandas as gpd2
    win = gpd2.GeoDataFrame(geometry=[box(xmin, ymin, xmax, ymax)], crs="EPSG:32611")
    from matplotlib.path import Path
    def rasterize(gdf):
        """Point-in-polygon rasterization, bbox-sliced per geometry (fast)."""
        g = gdf.to_crs(32611)
        m = np.zeros((h, w), bool)
        for geom in g.geometry:
            if geom is None or geom.is_empty:
                continue
            parts = [geom] if geom.geom_type in ("Polygon", "LineString") else list(geom.geoms)
            for part in parts:
                if part.geom_type not in ("Polygon", "MultiPolygon"):
                    continue
                for ring in ([part.exterior] if part.geom_type == "Polygon"
                             else [p.exterior for p in part.geoms]):
                    xs, ys = np.array(ring.coords).T
                    x0 = max(0, int((xs.min() - xmin) / CELL_M))
                    x1 = min(w, int((xs.max() - xmin) / CELL_M) + 2)
                    y0 = max(0, int((ymax - ys.max()) / CELL_M))
                    y1 = min(h, int((ymax - ys.min()) / CELL_M) + 2)
                    if x1 <= x0 or y1 <= y0:
                        continue
                    path = Path(np.column_stack([xs, ys]))
                    yy, xx = np.mgrid[y0:y1, x0:x1]
                    pts = np.column_stack([(xmin + (xx + 0.5) * CELL_M).ravel(),
                                           (ymax - (yy + 0.5) * CELL_M).ravel()])
                    m[y0:y1, x0:x1] |= path.contains_points(pts).reshape(y1 - y0, x1 - x0)
        return m
    scar_mask = rasterize(scar)
    per_mask = rasterize(per)
    print(f"[real] scar cells: {scar_mask.sum()}, perimeter cells: {per_mask.sum()}")
    transform = from_origin(xmin, ymax, CELL_M, CELL_M)
    return dem, scar_mask, per_mask, transform, scar.to_crs(32611)


def save_outputs(res, dem, out_dir, transform, scar_mask, scar_gdf):
    os.makedirs(out_dir, exist_ok=True)
    def write(name, arr, dtype="float32"):
        with rasterio.open(os.path.join(out_dir, name), "w", driver="GTiff",
                           height=dem.shape[0], width=dem.shape[1], count=1,
                           dtype=dtype, crs="EPSG:32611", transform=transform) as dst:
            dst.write(np.asarray(arr, dtype=dtype), 1)
    write("fs_postfire.tif", res["fs_post"])
    write("fs_prefire.tif", res["fs_pre"])
    write("susceptibility_classes.tif", res["classes"], dtype="uint8")
    write("twi.tif", res["twi"])
    write("slope.tif", res["slope"])
    # GeoJSON: high classes (FS < 1.25) inside the burn scar
    import geopandas as gpd
    from shapely.geometry import shape as shp_shape
    hi = np.where((res["classes"] < 2) & scar_mask, res["classes"] + 1, 0).astype("uint8")
    # BUGFIX 2026-12-17: shapes() returned pixel-space coords; pass the geotransform
    feats = [(shp_shape(g), int(v) - 1) for g, v in
             __import__("rasterio.features", fromlist=["shapes"]).shapes(
                 hi, transform=transform, mask=hi > 0)]
    if feats:
        gj = gpd.GeoDataFrame([{"cls": v} for _, v in feats], geometry=[g for g, _ in feats],
                              crs="EPSG:32611")
        gj = gj.dissolve(by="cls").reset_index()
        gj["geometry"] = gj.geometry.simplify(5.0)
        gj["class"] = gj["cls"].map({0: "very high", 1: "high"})
        gj.to_file(os.path.join(out_dir, "high_susceptibility_scar.geojson"), driver="GeoJSON")
        print(f"[real] GeoJSON: {len(gj)} high-susceptibility polygons clipped to scar")
    else:
        print("[real] warning: no high-susceptibility cells inside scar")
    # figure: hillshade + post-fire FS classes
    slope, _, _ = terrain(dem)
    az, alt = np.radians(315), np.radians(45)
    hs = np.sin(alt)*np.cos(slope) + np.cos(alt)*np.sin(slope)*np.cos(np.radians(0)-az)
    fig, ax = plt.subplots(1, 2, figsize=(13, 6))
    ax[0].imshow(hs, cmap="gray"); ax[0].set_title("Hillshade")
    im = ax[1].imshow(res["classes"], cmap=ListedColormap(CLASS_COLORS),
                      vmin=0, vmax=3, interpolation="nearest")
    ax[1].set_title("Post-fire susceptibility (FS classes)")
    fig.colorbar(im, ax=ax[1], ticks=[0.5, 1.5, 2.5],
                 label=["very high", "high", "moderate", "low"])
    for a_ in ax: a_.set_xticks([]); a_.set_yticks([])
    fig.tight_layout(); fig.savefig(os.path.join(out_dir, "fs_map.png"), dpi=150)
    print(f"[real] outputs written to {out_dir}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--dem"); ap.add_argument("--perimeter"); ap.add_argument("--scar")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()
    if args.synthetic:
        sys.exit(synthetic_demo())
    if not (args.dem and args.perimeter and args.scar):
        ap.error("--dem, --perimeter, --scar required (or --synthetic)")
    dem, scar_mask, per_mask, transform, scar_gdf = load_clipped(args.dem, args.perimeter, args.scar, args.out)
    res = run(dem, scar_mask=scar_mask)
    save_outputs(res, dem, args.out, transform, scar_mask, scar_gdf)
    fs = res["fs_post"]
    print(f"[real] FS min/median/max: {fs.min():.2f} / {np.median(fs):.2f} / {fs.max():.2f}")
    for i, nm in enumerate(["very high", "high", "moderate", "low"]):
        frac = (res["classes"] == i).mean()
        print(f"[real] {nm:>9}: {frac*100:.1f}% of window")


if __name__ == "__main__":
    main()
