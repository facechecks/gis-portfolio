"""Headscarp morphometry on the derived 1 m DEMs: profile/plan curvature + stats.

Reads cached outputs/dems/*_dem.tif (reproducible via derive_dems.py). Writes
outputs/morph/<name>_profilecurv.tif + _plancurv.tif (1/100 m) and
outputs/morph/curv_stats.json. Includes SYNTHETIC KNOWN-ANSWER TEST (mandated
validation, rebuilt per NOTES_denoising_research.md): analytic noiseless surface
= 25-deg plane + tanh scarp (H=6 m, crest y0=150, width w=10 m). Checks: slope
recovery below scarp, plan curvature exactly 0 (surface constant in x), signed
profile-curvature zero-crossing at the crest row (exact inflection of tanh;
central difference error O(h^4)), interior-only rows (border second derivatives
blow up - the old hard-step test failed for this structural reason). A separate
known-sigma noise case quantifies the curvature noise floor instead of guessing
thresholds. Real DEMs additionally get a noise estimate (residual std vs 2 m
Gaussian) so smoothing scales can be chosen from measured noise, not eyeballed.
Run: python scripts/headscarp_morph.py   (from project root)
"""
import json, os, glob
import numpy as np
import rasterio
from rasterio.transform import from_origin
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEM = os.path.join(ROOT, "outputs", "dems")
MORPH = os.path.join(ROOT, "outputs", "morph")

def derivatives(z):
    """Central-difference 1st/2nd derivatives on a 1 m grid (h=1).
    Edge-padded (mode='edge'), NOT np.roll: roll wraps the array and
    contaminates border rows with opposite-side pixels (bug fixed 2026-12-18)."""
    h = 1.0
    zp = np.pad(z, 2, mode="edge")
    zc = zp[2:-2, 2:-2]
    zx = (zp[2:-2, 3:-1] - zp[2:-2, 1:-3]) / (2 * h)
    zy = (zp[3:-1, 2:-2] - zp[1:-3, 2:-2]) / (2 * h)
    zxx = (zp[2:-2, 4:] - 2 * zc + zp[2:-2, :-4]) / (4 * h * h)
    zyy = (zp[4:, 2:-2] - 2 * zc + zp[:-4, 2:-2]) / (4 * h * h)
    zxy = (zp[3:-1, 3:-1] - zp[3:-1, 1:-3] - zp[1:-3, 3:-1] + zp[1:-3, 1:-3]) / (4 * h * h)
    return zx, zy, zxx, zyy, zxy

def curvatures(z):
    """Profile (flow-aligned) and plan (contour-aligned) curvature, 1/m."""
    zx, zy, zxx, zyy, zxy = derivatives(z)
    den = (zx ** 2 + zy ** 2) ** 1.5
    with np.errstate(invalid="ignore", divide="ignore"):
        prof = (zxx * zx ** 2 + 2 * zxy * zx * zy + zyy * zy ** 2) / den
        plan = (zxx * zy ** 2 - 2 * zxy * zx * zy + zyy * zx ** 2) / den
    prof = np.where(np.isfinite(prof), prof, np.nan)
    plan = np.where(np.isfinite(plan), plan, np.nan)
    return prof * 100.0, plan * 100.0  # 1/100 m units

def slope_of(z):
    zx, zy, *_ = derivatives(z)
    return np.degrees(np.arctan(np.hypot(zx, zy)))

def fill_nan(z):
    """Nearest-valid fill for derivative computation (curvature undefined at edges)."""
    mask = np.isnan(z)
    if not mask.any():
        return z
    dist, idx = ndimage.distance_transform_edt(mask, return_distances=True, return_indices=True)
    return z[tuple(np.asarray(ix, dtype=int) for ix in idx)]

def write_raster(path, arr, tr):
    with rasterio.open(path, "w", driver="GTiff", width=arr.shape[1], height=arr.shape[0],
                       count=1, dtype="float32", crs="EPSG:32611", transform=tr, nodata=np.nan) as dst:
        dst.write(arr.astype(np.float32), 1)

# ---------------- synthetic known-answer test (analytic ground truth) ----------------
def synthetic_test():
    ny, nx = 300, 300
    y = np.arange(ny)[:, None] * np.ones((1, nx))
    H, y0, w, slope = 6.0, 150.0, 10.0, 25.0
    # noiseless analytic surface: plane + smooth (tanh) scarp; closed-form derivatives
    z = np.tan(np.radians(slope)) * y + H * 0.5 * (1.0 + np.tanh((y - y0) / w))
    rows = np.arange(ny)
    interior = (rows >= 5) & (rows < ny - 5)          # mask border rows
    plane = interior[:, None] & (np.abs(y - y0) > 3 * w)  # away from scarp, on plane
    prof, plan = curvatures(z)
    sl = slope_of(z)
    pr = prof.mean(axis=1)
    chg = [int(rows[i]) for i in range(len(rows) - 1)
           if interior[i] and interior[i + 1] and pr[rows[i]] * pr[rows[i + 1]] < 0]
    zc = chg[0] if chg else None
    res = {"slope_median_below_scarp": float(np.median(sl[plane & (y < y0 - 3 * w)])),
           "plan_median_plane_abs": float(np.median(np.abs(plan[plane]))),
           "prof_zerocross_row": zc, "scarp_crest_row": int(y0)}
    # known-sigma noise case: slope robustness + curvature noise floor, measured
    rng = np.random.default_rng(42)
    sigma = 0.05
    zn = z + rng.normal(0, sigma, (ny, nx))
    sln = slope_of(zn)
    profn, _ = curvatures(zn)
    profn_s, _ = curvatures(ndimage.gaussian_filter(zn, 3.0))
    res.update({"slope_median_plane_noisy": float(np.median(sln[plane])),
                "resid_std_plane": float(np.std(zn[plane] - z[plane])),
                "prof_noise_floor_p100m": float(np.std(profn[plane])),
                "prof_noise_floor_p100m_smooth3m": float(np.std(profn_s[plane]))})
    res["pass"] = bool(abs(res["slope_median_below_scarp"] - slope) < 0.05
                       and res["plan_median_plane_abs"] < 1e-6
                       and zc is not None and abs(zc - y0) <= 2
                       and abs(res["slope_median_plane_noisy"] - slope) < 0.3
                       and abs(res["resid_std_plane"] - sigma) < 0.005)
    return res

synth = synthetic_test()
print("SYNTH TEST:", synth)

# ---------------- real DEMs ----------------
stats = {"synthetic_test": synth}
paths = sorted(glob.glob(os.path.join(DEM, "*_dem.tif")))
for p in paths:
    name = os.path.basename(p)[:-4]
    with rasterio.open(p) as src:
        z = src.read(1).astype("float32")
        tr = src.transform
    zf = fill_nan(z)
    prof, plan = curvatures(zf)
    write_raster(os.path.join(MORPH, f"{name}_profilecurv.tif"), prof, tr)
    write_raster(os.path.join(MORPH, f"{name}_plancurv.tif"), plan, tr)
    v = ~np.isnan(z)
    zf = fill_nan(z)
    noise = float(np.nanstd((zf - ndimage.gaussian_filter(zf, 2.0))[v]))
    stats[name] = {
        "prof_p1": float(np.nanpercentile(prof, 1)), "prof_p99": float(np.nanpercentile(prof, 99)),
        "prof_mean_abs": float(np.nanmean(np.abs(prof))),
        "plan_p1": float(np.nanpercentile(plan, 1)), "plan_p99": float(np.nanpercentile(plan, 99)),
        "plan_mean_abs": float(np.nanmean(np.abs(plan))),
        "coverage": float(v.mean()),
        "noise_est_vs_gauss2m": noise,
    }
    # scale-space comparison: curvature on a 3 m-Gaussian-smoothed surface.
    # Smoothing suppresses the curvature noise floor (~proportional to sigma),
    # so this separates real headscarp curvature from measurement noise.
    zs = ndimage.gaussian_filter(zf, 3.0)
    prof_s, plan_s = curvatures(zs)
    stats[name]["smooth3m"] = {
        "prof_mean_abs": float(np.nanmean(np.abs(prof_s[v]))),
        "plan_mean_abs": float(np.nanmean(np.abs(plan_s[v]))),
        "noise_est": float(np.nanstd((zs - ndimage.gaussian_filter(zs, 2.0))[v])),
    }
    print(name, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in stats[name].items()})

json.dump(stats, open(os.path.join(MORPH, "curv_stats.json"), "w"), indent=1)
print("WROTE curv_stats.json; synthetic pass =", synth["pass"])
