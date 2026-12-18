"""Headscarp candidate clusters from P01 slope + scar perimeter (cached inputs).

Reads: P01 outputs/slope.tif (30 m, EPSG:32611), dem_window.tif (hillshade),
madre_burnscar.json (scar clip), tiles_2018/2023.json (tile intersection).
Writes: outputs/raw/clusters.json + outputs/figures/candidates_qa.png.
Run: python scripts/headscarp_candidates.py  (from project root)
"""
import json, os
import numpy as np, rasterio
from rasterio.windows import Window
from scipy import ndimage
from shapely.geometry import shape, box, mapping
from shapely import union_all

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P01 = r"C:/Users/user/OneDrive/Desktop/AI Projects/01_madre-postfire-debris-flow_2026-12"
SCAR = ROOT + "/outputs/raw/madre_burnscar.json"  # cached copy (reproducibility rule)
SLOPE_T = 30.0          # deg threshold for candidate steep ground
MIN_AREA_KM2 = 0.15     # contiguous-zone minimum (~170 px at 30 m)
SEP_KM = 4.0            # min centroid separation for picked clusters

with rasterio.open(P01 + "/outputs/slope.tif") as s:
    slope = s.read(1).astype("float32")
    tr, crs = s.transform, s.crs
nod = ~np.isfinite(slope)
print("slope stats: min %.1f med %.1f p95 %.1f max %.1f" % (
    np.nanmin(slope), np.nanmedian(slope), np.nanpercentile(slope, 95), np.nanmax(slope)))

# clip to scar
scar = json.load(open(SCAR))
polys = [shape(f["geometry"]) for f in scar["features"] if f.get("geometry")]
scaru = union_all(polys)
from rasterio.features import geometry_mask
mask = geometry_mask([mapping(scaru)], out_shape=slope.shape, transform=tr, invert=True)
cand = (~nod) & (~mask) & (slope >= SLOPE_T)
print("candidate px:", cand.sum(), "≈ %.1f km2" % (cand.sum() * 900 / 1e6))

lab, n = ndimage.label(cand, structure=np.ones((3, 3)))
areas = ndimage.sum(cand, lab, range(1, n + 1))
cents = ndimage.center_of_mass(cand, lab, range(1, n + 1))
# aspect of each cluster centroid from DEM
with rasterio.open(P01 + "/dem_window.tif") as d:
    dem = d.read(1).astype("float32")
gy, gx = np.gradient(dem, 30.0)
aspect = np.degrees(np.arctan2(-gx, gy)) % 360  # 0=N, 90=E
clusters = []
for i, (a, c) in enumerate(zip(areas, cents), start=1):
    km2 = a * 900 / 1e6
    if km2 < MIN_AREA_KM2: continue
    cy, cx = int(c[0]), int(c[1])
    clusters.append({"id": i, "area_km2": round(km2, 2),
                     "centroid_px": [cx, cy],
                     "lonlat": None,  # filled below
                     "aspect_deg": round(float(aspect[cy, cx]), 0) if not np.isnan(aspect[cy, cx]) else None})
# lonlat centroids
from pyproj import Transformer
tf = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
for c in clusters:
    cx, cy = c["centroid_px"]
    lon, lat = tf.transform(tr.c + cx * tr.a, tr.f + cy * tr.e)
    c["lonlat"] = [round(lon, 4), round(lat, 4)]
clusters.sort(key=lambda c: -c["area_km2"])
print("clusters >= %.2f km2: %d" % (MIN_AREA_KM2, len(clusters)))
for c in clusters[:12]:
    print("  id %3d  %6.2f km2  %s  aspect %s" % (c["id"], c["area_km2"], c["lonlat"], c["aspect_deg"]))

# pick spatially separated set (greedy, largest first)
picked = []
for c in clusters:
    lon, lat = c["lonlat"]
    ok = all((lon - p["lonlat"][0]) ** 2 + (lat - p["lonlat"][1]) ** 2 >
             (SEP_KM / 111.0) ** 2 for p in picked)
    if ok: picked.append(c)
print("picked (sep %.0f km):" % SEP_KM, [(p["id"], p["area_km2"], p["lonlat"]) for p in picked])

# tile intersection for picked clusters (300 m buffer around each centroid zone)
import shapely
tiles_out = {}
for epoch in ["2018", "2023"]:
    tj = json.load(open(f"{ROOT}/outputs/raw/tiles_{epoch}.json"))
    keep = []
    for t in tj["tiles"]:
        bb = t["bbox"]; tb = box(bb[0], bb[1], bb[3], bb[4])
        for p in picked:
            lon, lat = p["lonlat"]
            if tb.intersects(box(lon - 0.006, lat - 0.006, lon + 0.006, lat + 0.006)):
                keep.append(t["tile"]); break
    tiles_out[epoch] = keep
    print(f"{epoch}: {len(tj['tiles'])} -> {len(keep)} tiles over picked zones")
json.dump({"threshold_deg": SLOPE_T, "min_area_km2": MIN_AREA_KM2,
           "clusters": clusters, "picked": picked, "tiles_kept": tiles_out},
          open(f"{ROOT}/outputs/raw/clusters.json", "w"), indent=1)
print("wrote outputs/raw/clusters.json")
