"""P06 presentation figure: DEMs, slope, curvature scale-space, difference DEM.

Reads cached outputs/dems/*_dem.tif (reproducible via derive_dems.py) and
outputs/morph/curv_stats.json (headscarp_morph.py). Writes
outputs/figures/p06_presentation.png. No network, no re-derivation.
Run: python scripts/presentation_figure.py   (from project root)
"""
import json, os
import numpy as np
import rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEM = os.path.join(ROOT, "outputs", "dems")
MORPH = os.path.join(ROOT, "outputs", "morph")
FIG = os.path.join(ROOT, "outputs", "figures")

def read(name):
    with rasterio.open(os.path.join(DEM, name + "_dem.tif")) as s:
        return s.read(1).astype("float32")

def fill_nan(z):
    mask = np.isnan(z)
    if not mask.any():
        return z
    dist, idx = ndimage.distance_transform_edt(mask, return_distances=True, return_indices=True)
    return z[tuple(np.asarray(ix, dtype=int) for ix in idx)]

def derivatives(z, h=1.0):
    zx = (np.roll(z, -1, axis=1) - np.roll(z, 1, axis=1)) / (2 * h)
    zy = (np.roll(z, -1, axis=0) - np.roll(z, 1, axis=0)) / (2 * h)
    zxx = (np.roll(z, -2, axis=1) - 2 * z + np.roll(z, 2, axis=1)) / (4 * h * h)
    zyy = (np.roll(z, -2, axis=0) - 2 * z + np.roll(z, 2, axis=0)) / (4 * h * h)
    zxy = (np.roll(np.roll(z, -1, axis=0), -1, axis=1) - np.roll(np.roll(z, -1, axis=0), 1, axis=1)
           - np.roll(np.roll(z, 1, axis=0), -1, axis=1) + np.roll(np.roll(z, 1, axis=0), 1, axis=1)) / (4 * h * h)
    return zx, zy, zxx, zyy, zxy

def prof_curv(z):
    zx, zy, zxx, zyy, zxy = derivatives(z)
    den = (zx ** 2 + zy ** 2) ** 1.5
    with np.errstate(invalid="ignore", divide="ignore"):
        p = (zxx * zx ** 2 + 2 * zxy * zx * zy + zyy * zy ** 2) / den
    return np.where(np.isfinite(p), p, np.nan) * 100.0

def slope(z):
    zx, zy, *_ = derivatives(z)
    return np.degrees(np.arctan(np.hypot(zx, zy)))

stats = json.load(open(os.path.join(MORPH, "curv_stats.json")))
syn = stats["synthetic_test"]

fig, axes = plt.subplots(2, 3, figsize=(16, 9))
fig.suptitle("P06 — Madre scar LiDAR morphometry (USGS 3DEP, 1 m)", fontsize=14)

# 1: A_2018 DEM terrain
zA = read("A_2018"); vA = ~np.isnan(zA)
ax = axes[0, 0]
im = ax.imshow(zA, cmap="terrain", vmin=np.nanpercentile(zA[vA], 2), vmax=np.nanpercentile(zA[vA], 98))
ax.set_title("Zone A 2018 DEM (QL2 post-fire)")
fig.colorbar(im, ax=ax, shrink=0.8, label="m")

# 2: C_2018 slope
zC = read("C_2018"); vC = ~np.isnan(zC)
ax = axes[0, 1]
sl = slope(fill_nan(zC))
im = ax.imshow(np.where(vC, sl, np.nan), cmap="inferno", vmin=0, vmax=60)
ax.set_title("Zone C 2018 slope (deg); mean %.1f" % np.nanmean(sl[vC]))
fig.colorbar(im, ax=ax, shrink=0.8, label="deg")

# 3: A_2018 smoothed profile curvature (only zone above noise floor)
ax = axes[0, 2]
zf = fill_nan(zA)
ps = prof_curv(ndimage.gaussian_filter(zf, 3.0))
lim = np.nanpercentile(np.abs(ps[vA]), 99)
im = ax.imshow(np.where(vA, ps, np.nan), cmap="coolwarm_r", vmin=-lim, vmax=lim)
ax.set_title("Zone A profile curvature, 3 m smoothed (1/100 m)")
fig.colorbar(im, ax=ax, shrink=0.8)

# 4: B difference DEM
zB = read("B_2023"); zB18 = read("B_2018")
diff = zB - zB18
vd = ~np.isnan(diff)
ax = axes[1, 0]
im = ax.imshow(np.where(vd, diff, np.nan), cmap="RdBu_r", vmin=-0.6, vmax=0.6)
ax.set_title("Zone B difference 2023-2018 (noise-level)")
fig.colorbar(im, ax=ax, shrink=0.8, label="m")

# 5: curvature vs measured noise floor, per zone
ax = axes[1, 1]
zones = [k for k in stats if k.endswith("_dem")]
raw = [stats[k]["prof_mean_abs"] for k in zones]
smo = [stats[k]["smooth3m"]["prof_mean_abs"] for k in zones]
floors = [syn["prof_noise_floor_p100m"] * stats[k]["noise_est_vs_gauss2m"] / 0.05 for k in zones]
floors_s = [syn["prof_noise_floor_p100m_smooth3m"] * stats[k]["noise_est_vs_gauss2m"] / 0.05 for k in zones]
x = np.arange(len(zones)); w = 0.35
ax.bar(x - w/2, raw, w, label="raw 1 m", color="#888")
ax.bar(x + w/2, smo, w, label="3 m smoothed", color="#4878b0")
ax.step(np.append(x - 0.5, x[-1] + 0.5), np.append(floors, floors[-1]), where="pre", color="r", ls="--", label="noise floor (raw)")
ax.step(np.append(x - 0.5, x[-1] + 0.5), np.append(floors_s, floors_s[-1]), where="post", color="b", ls=":", label="noise floor (smooth)")
ax.set_xticks(x, [k.replace("_dem", "") for k in zones], rotation=20)
ax.set_ylabel("mean |profile curvature| (1/100 m)")
ax.set_title("Curvature signal vs measured noise floor")
ax.legend(fontsize=8)

# 6: difference histogram, zone B
ax = axes[1, 2]
d = diff[vd]
ax.hist(d, bins=120, color="#4878b0")
ax.set_title("Zone B diff histogram: mean %.3f m, std %.3f m" % (d.mean(), d.std()))
ax.set_xlabel("m"); ax.set_ylabel("pixels")

fig.tight_layout()
out = os.path.join(FIG, "p06_presentation.png")
fig.savefig(out, dpi=110)
print("WROTE", out)
