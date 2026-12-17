"""make_map.py - presentable_map.png for project 02.
DEM: USGS 1/3-arc-sec tiles via /vsicurl window reads (recipe 4.1); hillshade base +
cumulative-subsidence classes at alpha 0.65 + NLD levee centerlines (recipe 4.2).
Zero pixels = no measurement -> hillshade shows through.
Usage: python scripts/make_map.py   (run from project root)
"""
import os, json, numpy as np, rasterio
from rasterio.transform import Affine
from rasterio.windows import Window
from rasterio.io import MemoryFile
from rasterio.warp import reproject, Resampling
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib import patheffects
import psycopg2

WEST, EAST, SOUTH, NORTH = -122.70, -120.80, 37.90, 40.00
RES = 1.0/1200  # 3 arc-sec
COLS, ROWS = round((EAST-WEST)/RES), round((NORTH-SOUTH)/RES)
TILE_URL = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/n{xy}w{zz}/USGS_13_n{xy}w{zz}.tif"
DST_T = Affine(RES, 0, WEST, 0, -RES, NORTH)

# ---- DEM mosaic (9 tiles, window reads; cached) ----
DEM_CACHE = "outputs/dem_sacv_3arcsec.tif"
if os.path.exists(DEM_CACHE):
    with rasterio.open(DEM_CACHE) as s:
        dem = s.read(1)
    print("DEM loaded from cache", flush=True)
else:
    dem = np.full((ROWS, COLS), np.nan, dtype=np.float32)
    for lat_xy in (38, 39, 40):        # nXYwZZ: XY = lat number, ZZ = lon number
        for lon_zz in (121, 122, 123):
            url = TILE_URL.format(xy=lat_xy, zz=lon_zz)
            try:
                with rasterio.open("/vsicurl/" + url) as s:
                    tw, te = max(WEST, -lon_zz), min(EAST, -(lon_zz-1))
                    ts, tn = max(SOUTH, lat_xy-1), min(NORTH, lat_xy)
                    if te <= tw or tn <= ts:
                        continue
                    c0 = int((tw - s.bounds.left)/s.transform.a); c1 = int(np.ceil((te - s.bounds.left)/s.transform.a))
                    r0 = int((s.bounds.top - tn)/abs(s.transform.e)); r1 = int(np.ceil((s.bounds.top - ts)/abs(s.transform.e)))
                    data = s.read(1, window=Window.from_slices((r0, r1), (c0, c1)), boundless=True)
                    nod = s.nodata
                    sub = np.where((nod is not None) & (data == nod), np.nan, data).astype(np.float32)
                    gx0 = int(round((tw - WEST)/RES)); gy0 = int(round((NORTH - tn)/RES))
                    gw = int(round((te - tw)/RES)); gh = int(round((tn - ts)/RES))
                    # NOTE: reproject CLEARS its destination array -> reproject into a
                    # tile-sized buffer, then paste at the grid offset (accumulating).
                    with MemoryFile() as mf:
                        with mf.open(driver="GTiff", height=sub.shape[0], width=sub.shape[1],
                                     count=1, dtype="float32", nodata=np.nan,
                                     transform=Affine(s.transform.a, 0, tw, 0, s.transform.e, tn),
                                     crs="EPSG:4326") as dst:
                            dst.write(sub, 1)
                        with mf.open() as src:
                            tile_out = np.full((gh, gw), np.nan, dtype=np.float32)
                            reproject(source=np.ma.masked_invalid(src.read(1)), destination=tile_out,
                                      src_transform=src.transform, src_crs="EPSG:4326",
                                      dst_transform=Affine(RES, 0, tw, 0, -RES, tn),
                                      dst_crs="EPSG:4326", resampling=Resampling.bilinear,
                                      dst_nodata=np.nan)
                    dem[gy0:gy0+gh, gx0:gx0+gw] = tile_out[:min(gh, ROWS-gy0), :min(gw, COLS-gx0)]
                    print("tile ok:", url, flush=True)
            except Exception as e:
                print("tile FAILED:", url, repr(e)[:120], flush=True)
    with rasterio.open(DEM_CACHE, "w", driver="GTiff", height=ROWS, width=COLS,
                       count=1, dtype="float32", nodata=np.nan,
                       transform=DST_T, crs="EPSG:4326") as dst:
        dst.write(dem, 1)
    print("DEM cached to", DEM_CACHE, flush=True)

valid = ~np.isnan(dem)
print("DEM coverage: %.1f%%" % (100*valid.mean()), flush=True)

# ---- hillshade: surface normal vs light vector (az 315 CW-from-N, alt 45) ----
lat_c = np.deg2rad((NORTH+SOUTH)/2)
dx = RES*111320*np.cos(lat_c)   # m per px east
dy = RES*110540                 # m per px north
fill = np.where(valid, dem, 0.0)
gx = np.gradient(fill, dx, axis=1)           # dz/d east
gy_north = -np.gradient(fill, dy, axis=0)    # rows go south, flip sign
cos_alt, sin_alt = np.cos(np.deg2rad(45)), np.sin(np.deg2rad(45))
Lx, Ly, Lz = np.sin(np.deg2rad(315))*cos_alt, np.cos(np.deg2rad(315))*cos_alt, sin_alt
n = np.stack([-gx, -gy_north, np.ones_like(fill)])
hs = np.clip((Lx*n[0] + Ly*n[1] + Lz*n[2]) / np.linalg.norm(n, axis=0), 0, 1)
hs[~valid] = np.nan

# ---- subsidence raster onto same grid; zeros = no measurement ----
with rasterio.open("outputs/total_since_20150613_sacv.tif") as s:
    sub = np.empty((ROWS, COLS), dtype=np.float32)
    reproject(source=s.read(1), destination=sub,
              src_transform=s.transform, src_crs=s.crs,
              dst_transform=DST_T, dst_crs="EPSG:4326",
              resampling=Resampling.bilinear, dst_nodata=np.nan)
sub[sub >= -0.005] = np.nan  # zeros AND ~0 = no signal
sub = np.where(dem >= 0, sub, np.nan)  # drop bay/ocean artifacts (DEM<0 = water)

# ---- classes (ascending edges; colors[0] = worst) ----
edges = [-10, -0.75, -0.5, -0.25, -0.005]
colors = ["#67001f", "#d7301f", "#fc8d59", "#fee24a"]
labels = ["\u2264 \u22120.75 ft", "\u22120.75 to \u22120.5 ft", "\u22120.5 to \u22120.25 ft", "\u22120.25 to \u22120.005 ft"]
n_measured = int(np.isfinite(sub).sum())
shares = [100*float((np.isfinite(sub) & (sub <= edges[i+1]) & (sub > edges[i])).sum())/max(n_measured,1)
          for i in range(len(colors))]
print("class shares (% of measured):", [round(x, 2) for x in shares], flush=True)
cm = ListedColormap(colors); norm = BoundaryNorm(edges, len(colors))

# ---- levee centerlines from DB ----
conn = psycopg2.connect("host=localhost dbname=sacramento_subsidence user=postgres",
                        password=os.environ.get("PGPASSWORD", ""))
cur = conn.cursor(); cur.execute("SELECT ST_AsGeoJSON(geom) FROM levee_segments")
segs = []
for (gj,) in cur.fetchall():
    g = json.loads(gj)
    if g["type"] == "LineString":
        segs.append(g["coordinates"])
    elif g["type"] == "MultiLineString":
        segs.extend(g["coordinates"])
conn.close()
print("levee polylines (raw):", len(segs), flush=True)

# clip polylines to the map extent so nothing bleeds outside the map square
from shapely.geometry import box, LineString, MultiLineString, GeometryCollection
extent_box = box(WEST, SOUTH, EAST, NORTH)
segs_clipped = []
for coords in segs:
    clipped = LineString(coords).intersection(extent_box)
    if clipped.is_empty:
        continue
    parts = getattr(clipped, "geoms", [clipped])
    for p in parts:
        if p.geom_type == "LineString" and p.length > 0:
            segs_clipped.append(list(p.coords))
        elif p.geom_type == "MultiLineString":
            segs_clipped.extend([list(q.coords) for q in p.geoms if q.length > 0])
segs = segs_clipped
print("levee polylines (clipped):", len(segs), flush=True)

# ---- figure ----
fig, ax = plt.subplots(figsize=(12, 13), dpi=150)
fig.subplots_adjust(top=0.895, bottom=0.0, left=0.0, right=1.0)  # clean band for title/subtitle
ax.imshow(hs, cmap="gray", extent=[WEST, EAST, SOUTH, NORTH], vmin=0, vmax=1, origin="upper")
m = np.isfinite(sub)
ax.imshow(np.where(m, sub, np.nan), cmap=cm, norm=norm, alpha=0.65,
          extent=[WEST, EAST, SOUTH, NORTH], origin="upper", interpolation="nearest")
ax.add_collection(LineCollection(segs, colors="#1a1a1a", linewidths=0.5, alpha=0.85))

cb = fig.colorbar(plt.cm.ScalarMappable(cmap=cm, norm=norm), ax=ax, shrink=0.55, pad=0.02)
cb.set_ticks([(edges[i]+edges[i+1])/2 for i in range(len(colors))])
cb.set_ticklabels([f"{labels[i]}  ({shares[i]:.1f}%)" for i in range(len(colors))])
cb.set_label("Cumulative vertical displacement, Jun 2015\u2013Jul 2026 (ft)", fontsize=10)
cb.outline.set_visible(False)

# levee symbol legend (lower left, above the scale bar)
leg_handles = [Line2D([0], [0], color="#1a1a1a", lw=1.4,
                      label="NLD levee centerline (Alignment Lines, 1349 segments)")]
ax.legend(handles=leg_handles, loc="lower left", bbox_to_anchor=(0.02, 0.13),
          fontsize=9, frameon=True, framealpha=0.9, edgecolor="none",
          borderpad=0.5, handlelength=2.2)

fig.text(0.5, 0.975, "Sacramento Valley \u2014 InSAR Subsidence vs. Levee Systems",
         ha="center", va="top", fontsize=15)
fig.text(0.5, 0.940, "TRE ALTAMIRA (Sentinel-1A) cumulative vertical displacement, Jun 2015\u2013Jul 2026, 100 m cells \u2014 "
         "Sacramento + Bay Area extent; NLD levee centerlines. Worst sinking: Yolo Bypass / Cache Creek corridor (RD 0108 River Farms \u22120.89 ft).",
         ha="center", va="top", fontsize=9)
# compass: tip UP, both coords in axes fraction, white under-stroke, below subtitle band
for lw, col in ((6, "white"), (2.5, "#1a1a1a")):
    ax.annotate("", xy=(0.962, 0.945), xytext=(0.962, 0.905),
                textcoords="axes fraction", xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", mutation_scale=20, lw=lw, color=col),
                annotation_clip=False, zorder=7)
ax.text(0.962, 0.958, "N", transform=ax.transAxes, ha="center", fontsize=11, zorder=7,
        path_effects=[patheffects.withStroke(linewidth=3, foreground="white")])
# scale bar: 50 km, drawn in DATA coords (degrees are isotropic in axes-equal,
# so km_deg = 50 / (111.32*cos(lat)) degrees of longitude is exactly 50 km on the map)
km_deg = 50/(111.32*np.cos(lat_c))
x0, y0 = WEST + 0.10, SOUTH + 0.09
ax.plot([x0, x0+km_deg], [y0, y0], color="white", lw=6, solid_capstyle="butt", zorder=5)
ax.plot([x0, x0+km_deg], [y0, y0], color="black", lw=3, solid_capstyle="butt", zorder=6)
ax.text(x0+km_deg/2, y0+0.05, "50 km", ha="center", va="bottom", fontsize=10,
        path_effects=[patheffects.withStroke(linewidth=3, foreground="white")], zorder=6)
ax.set_axis_off()
fig.savefig("outputs/presentable_map.png", bbox_inches="tight", facecolor="white")
print("saved outputs/presentable_map.png")
