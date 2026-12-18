"""Finalize analysis zones: coverage-aware pick + tile lists + QA figure.

Reads (cached): outputs/raw/clusters.json, *.vpc (all workunits), P01 slope+demand.
Writes: outputs/raw/zones.json (zones + per-epoch tile lists) and
outputs/figures/zones_qa.png. Run from project root: python scripts/finalize_zones.py
Coverage facts (verified 2026-12-17): modern Gaps_2 = NE strip, Gaps_3 = S/SW strip,
Estrella_2019 = N; 2018 wildfires = widest. Both-epoch clusters: 3315 (Gaps_3),
2925+2857 (Gaps_2). Zone C (3111) = 2018-only extension (optional).
"""
import json, os
import numpy as np, rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patheffects
from shapely.geometry import box
from pyproj import Transformer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P01 = r"C:/Users/user/OneDrive/Desktop/AI Projects/01_madre-postfire-debris-flow_2026-12"
RAW = f"{ROOT}/outputs/raw"
W = 0.012  # ±1.3 km tile window around zone centroid
UNITS = {"2018": "CA_SoCal_Wildfires_B3_2018", "2023": "CA_CaliforniaGaps_2_B23",
         "2023b": "CA_CaliforniaGaps_3_B23", "2019": "CA_FEMAR9Estrella_2019",
         "2021": "CA_SanJoaquin_7_2021"}
ZONES = [("A", 3315, ["2018", "2023b"]),
         ("B", None, ["2018", "2023"]),          # B = union of 2925+2857 window
         ("C", 3111, ["2018"])]                   # optional single-epoch extension

cl = json.load(open(f"{RAW}/clusters.json"))
byid = {c["id"]: c for c in cl["clusters"]}
# tile index per workunit
tidx = {}
for k, wu in UNITS.items():
    v = json.load(open(f"{RAW}/{wu}.vpc"))
    tidx[k] = [(f["id"], box(f["bbox"][0], f["bbox"][1], f["bbox"][3], f["bbox"][4]))
               for f in v["features"]]

def tiles_for(lonlat, epochs):
    zb = box(lonlat[0] - W, lonlat[1] - W, lonlat[0] + W, lonlat[1] + W)
    out = {}
    for e in epochs:
        out[e] = sorted({t for t, g in tidx[e] if g.intersects(zb)})
    return out

zone_defs = []
zA = byid[3315]; zone_defs.append(("A", zA["lonlat"], ["2018", "2023b"], zA["area_km2"]))
b1, b2 = byid[2925], byid[2857]
bll = [(b1["lonlat"][0] + b2["lonlat"][0]) / 2, (b1["lonlat"][1] + b2["lonlat"][1]) / 2]
zone_defs.append(("B", bll, ["2018", "2023"], b1["area_km2"] + b2["area_km2"]))
zC = byid[3111]; zone_defs.append(("C", zC["lonlat"], ["2018"], zC["area_km2"]))

zones = {}
for name, ll, epochs, area in zone_defs:
    tl = tiles_for(ll, epochs)
    zones[name] = {"centroid": ll, "steep_km2": round(area, 2), "epochs": epochs, "tiles": tl}
    print(f"Zone {name} {ll} steep {area:.2f} km2 -> " +
          ", ".join(f"{e}:{len(t)}" for e, t in tl.items()))
n2018 = len(set(sum((zones[z]["tiles"].get("2018", []) for z in zones), [])))
nmod = len(set(sum((zones[z]["tiles"].get(e, []) for z in zones for e in ("2023", "2023b")), [])))
print(f"totals: 2018 {n2018} tiles (~{n2018*26/1000:.1f} GB), modern {nmod} (~{nmod*4/1000:.2f} GB)")
json.dump(zones, open(f"{RAW}/zones.json", "w"), indent=1)

# ---- QA figure ----
with rasterio.open(P01 + "/dem_window.tif") as d:
    dem = d.read(1).astype("float32"); tr = d.transform; crs = d.crs
with rasterio.open(P01 + "/outputs/slope.tif") as s:
    slope = s.read(1).astype("float32")
H, Wd = dem.shape
extent = [tr.c, tr.c + tr.a * Wd, tr.f + tr.e * H, tr.f]  # left, right, bottom, top
gy, gx = np.gradient(dem, 30)
slop = np.arctan(np.hypot(gx, gy))            # radians
asp = np.arctan2(-gx, gy)                     # radians, 0=N cw
az, alt = np.radians(315), np.radians(45)
hs = np.clip(np.sin(alt) * np.cos(slop) + np.cos(alt) * np.sin(slop) *
             np.cos(az - asp), 0, 1)
img = np.dstack([hs * 0.9, hs * 0.9, hs * 0.95])
fig, ax = plt.subplots(figsize=(11, 8), dpi=130)
ax.imshow(img, extent=extent)
cand = np.isfinite(slope) & (slope >= 30)
ax.imshow(np.ma.masked_where(~cand, cand), cmap=matplotlib.colors.ListedColormap(["#e04040"]),
          alpha=0.45, extent=extent)
tf_fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
for name, ll, epochs, area in zone_defs:
    lon, lat = ll
    x0, y0 = tf_fwd.transform(lon - W, lat - W)
    x1, y1 = tf_fwd.transform(lon + W, lat + W)
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0,
                 fill=False, ec="white", lw=1.6, ls="--"))
    cx, cy = tf_fwd.transform(lon, lat)
    ax.annotate(name, (cx, cy), color="white", fontsize=15, weight="bold",
                ha="center", va="center",
                path_effects=[patheffects.withStroke(linewidth=3, foreground="black")])
ax.set_title("P06 candidate zones — steep (≥30°) ground in red; dashed = ±1.3 km tile window\n"
             "A: 3315 both-epoch (Gaps_3)  B: 2925+2857 both-epoch (Gaps_2)  C: 3111 2018-only (optional)")
ax.set_axis_off()
fig.savefig(f"{ROOT}/outputs/figures/zones_qa.png", bbox_inches="tight")
print("figure -> outputs/figures/zones_qa.png")
