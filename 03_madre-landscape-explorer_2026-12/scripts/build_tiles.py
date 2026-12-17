"""build_tiles.py — project 03 tile pipeline (saved script, reproducibility rule §4.2).

Builds three raster tile sets (z10-z13, 256 px, EPSG:3857) from LOCAL cached
inputs only:
  base    hillshade from P01 dem_window.tif
  classes susceptibility classes from P01 susceptibility_classes.tif (RGBA,
          low class fully transparent)
STREAMS DROPPED (2026-12-17): nationalmap WMS GetMap for layer 6 times out
(all versions/variants tested), MapServer queries return 0/400, and every
Overpass mirror is blocked from this machine (406/DNS/400/SSL). Documented
as a limitation in QA.md; hillshade + classes + scar carry the context.
Also writes outputs/class_lookup.png (full-res palette PNG for in-browser
click lookup), site/data/lookup_meta.json (raster transform for click
sampling), and site/data/scar.geojson (P01 high-class scar, reprojected
to WGS84; P01's pixel-coords bug was FIXED 2026-12-17, verified UTM 11N).

Class mapping (verified 2026-12-17): 0=very-high 6.0% / 1=high 7.4% /
2=moderate 8.5% / 3=low 78.0%.
Run:  python scripts/build_tiles.py   (from the project folder)
"""
import os, io, json, urllib.request, urllib.parse
import numpy as np
import rasterio
import rasterio.features
from rasterio.io import MemoryFile
from rasterio.warp import reproject, calculate_default_transform, Resampling
from rasterio.transform import from_origin
from PIL import Image

PROJ = r"C:/Users/user/OneDrive/Desktop/AI Projects/03_madre-landscape-explorer_2026-12"
P01  = r"C:/Users/user/OneDrive/Desktop/AI Projects/01_madre-postfire-debris-flow_2026-12"
DEM  = os.path.join(P01, "dem_window.tif")            # EPSG:32611, nodata -9999
CLAS = os.path.join(P01, "outputs/susceptibility_classes.tif")  # EPSG:32611, vals 0-3
SCAR = os.path.join(P01, "outputs/high_susceptibility_scar.geojson")
TILES = os.path.join(PROJ, "outputs/tiles")
ZOOMS = range(10, 14)
CLASS_COLORS = {0: (214, 69, 55), 1: (240, 149, 44), 2: (245, 214, 66), 3: None}  # None = transparent
CLASS_NAMES = {0: "Very high", 1: "High", 2: "Moderate", 3: "Low"}
CLASS_SHARES = {0: "6.0%", 1: "7.4%", 2: "8.5%", 3: "78.0%"}

def tile_bounds(z, x, y):
    n = 2.0 ** z
    lon_w, lon_e = x / n * 360.0 - 180.0, (x + 1) / n * 360.0 - 180.0
    def lat(yy):
        l = np.pi * (1 - 2 * yy / n)
        return np.degrees(np.arctan(np.sinh(l)))
    return lon_w, lat(y + 1), lon_e, lat(y)

def reproject_window(src_path, bounds_4326, resampling, dtype, dst_nodata):
    """Reproject one tile window to a fresh 256x256 EPSG:3857 buffer (reproject
    CLEARS its destination — never accumulate into a shared array)."""
    west, south, east, north = bounds_4326
    # EPSG:3857 is in METERS — convert bounds before building the transform
    from pyproj import Transformer
    t3857 = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    x0, y0 = t3857.transform(west, south)
    x1, y1 = t3857.transform(east, north)
    res = (x1 - x0) / 256
    tr = from_origin(x0, y1, res, res)
    with rasterio.open(src_path) as s:
        with MemoryFile() as mem:
            with mem.open(driver="GTiff", width=256, height=256, count=1, crs="EPSG:3857",
                          transform=tr, dtype=dtype, nodata=dst_nodata) as d:
                reproject(source=rasterio.band(s, 1), destination=rasterio.band(d, 1),
                          src_transform=s.transform, src_crs=s.crs, src_nodata=s.nodata,
                          dest_transform=tr, dest_crs="EPSG:3857", dst_nodata=dst_nodata,
                          resampling=resampling)
            with mem.open() as d:
                return d.read(1)

def hillshade(dem, px_m):
    d = dem.astype("float64")
    bad = np.isnan(d) | (d <= -9000)
    d[bad] = np.nan
    dy, dx = np.gradient(np.nan_to_num(d, nan=0.0), px_m, px_m)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dy, dx)
    az, alt = np.radians(315), np.radians(45)
    hs = 255 * (np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect))
    hs[bad] = 0
    return np.clip(hs, 0, 255).astype("uint8")

def main():
    with rasterio.open(DEM) as s:
        west, south, east, north = rasterio.transform.array_bounds(s.height, s.width, s.transform)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32611", "EPSG:4326", always_xy=True)
    w4326, s4326 = tr.transform(west, south)
    e4326, n4326 = tr.transform(east, north)
    print(f"extent 4326: {w4326:.4f},{s4326:.4f},{e4326:.4f},{n4326:.4f}")

    # tile index covering the extent
    idx = []
    for z in ZOOMS:
        n = 2.0 ** z
        x0 = int((w4326 + 180) / 360 * n); x1 = int((e4326 + 180) / 360 * n)
        def ytile(lat):
            l = np.radians(lat)
            return int((1 - np.log(np.tan(l) + 1 / np.cos(l)) / np.pi) / 2 * n)
        y0, y1 = ytile(n4326), ytile(s4326)
        idx += [(z, x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    print(f"tiles per layer: {len(idx)}")

    made = {"base": 0, "classes": 0}
    for z, x, y in idx:
        b = tile_bounds(z, x, y)
        for layer in ("base", "classes"):
            out = os.path.join(TILES, layer, str(z), str(x))
            os.makedirs(out, exist_ok=True)
            p = os.path.join(out, f"{y}.png")
            if os.path.exists(p):
                continue
            if layer == "base":
                dem = reproject_window(DEM, b, Resampling.bilinear, "float32", -9999.0)
                hs = hillshade(dem, (b[2] - b[0]) / 256 * 111320 * np.cos(np.radians((b[1] + b[3]) / 2)))
                Image.fromarray(hs, "L").convert("RGB").save(p)
                made["base"] += 1
            elif layer == "classes":
                cls = reproject_window(CLAS, b, Resampling.nearest, "uint8", 255)
                rgba = np.zeros((256, 256, 4), dtype="uint8")
                for v, col in CLASS_COLORS.items():
                    if col is None:
                        continue
                    m = cls == v
                    rgba[m, 0], rgba[m, 1], rgba[m, 2], rgba[m, 3] = *col, 166
                Image.fromarray(rgba, "RGBA").save(p)
                made["classes"] += 1
    print("built:", made)

    # filler ring: solid-color tiles 6 beyond the extent, so maxBounds-clamped
    # views never show void canvas even on ultrawide viewports (headless
    # swiftshader ignores the style background layer — canvas stays opaque
    # black; filler tiles are the fix). Ring 3 left ultrawide edges in void.
    fill = {"base": (233, 237, 240), "classes": (0, 0, 0, 0)}
    nfill = 0
    for z in ZOOMS:
        n = 2.0 ** z
        fx0 = max(0, int((w4326 + 180) / 360 * n) - 6)
        fx1 = min(n - 1, int((e4326 + 180) / 360 * n) + 6)
        fy0 = max(0, ytile(n4326) - 6)
        fy1 = min(n - 1, ytile(s4326) + 6)
        for y in range(fy0, fy1 + 1):
            for x in range(fx0, fx1 + 1):
                for layer, col in fill.items():
                    out = os.path.join(TILES, layer, str(z), str(x))
                    os.makedirs(out, exist_ok=True)
                    p = os.path.join(out, f"{y}.png")
                    if not os.path.exists(p):
                        Image.new("RGB" if layer == "base" else "RGBA", (256, 256), col).save(p)
                        nfill += 1
    print("filler tiles:", nfill)

    # class lookup palette PNG (full res, values -> colors) for click sampling
    with rasterio.open(CLAS) as s:
        a = s.read(1)
    pal = np.zeros((a.shape[0], a.shape[1], 4), dtype="uint8")
    for v, col in CLASS_COLORS.items():
        m = a == v
        if col is None:
            pal[m, 3] = 0
        else:
            pal[m, 0], pal[m, 1], pal[m, 2], pal[m, 3] = *col, 255
    Image.fromarray(pal, "RGBA").save(os.path.join(PROJ, "outputs/class_lookup.png"))

    # scar vector layer -> site/data (client-side): P01 high-class scar, UTM 11N -> WGS84.
    # P01's scar geojson pixel-coords bug was FIXED 2026-12-17 (coords now valid
    # UTM 11N, x 220491-252501 / y 3879911-3901751); verified on disk.
    from shapely.geometry import shape, mapping
    from shapely.ops import transform as sh_transform
    from pyproj import Transformer
    t4326 = Transformer.from_crs("EPSG:32611", "EPSG:4326", always_xy=True)
    with open(SCAR, encoding="utf-8") as f:
        src_gj = json.load(f)
    feats = []
    for ft in src_gj["features"]:
        feats.append({"type": "Feature",
                      "properties": dict(ft.get("properties", {}), source="P01 high_susceptibility_scar.geojson (fixed)"),
                      "geometry": mapping(sh_transform(t4326.transform, shape(ft["geometry"])))})
    gj = {"type": "FeatureCollection", "features": feats,
          "meta": {"source": "P01 high_susceptibility_scar.geojson (fixed 2026-12-17), UTM 11N -> WGS84"}}
    os.makedirs(os.path.join(PROJ, "site/data"), exist_ok=True)
    with open(os.path.join(PROJ, "site/data/scar.geojson"), "w", encoding="utf-8") as f:
        json.dump(gj, f)
    xs = [c[0] for ft in feats for poly in ft["geometry"]["coordinates"] if ft["geometry"]["type"] == "Polygon" for c in poly[0]]
    ys = [c[1] for ft in feats for poly in ft["geometry"]["coordinates"] if ft["geometry"]["type"] == "Polygon" for c in poly[0]]
    if xs:
        print(f"scar WGS84: feats={len(feats)} lon {min(xs):.4f}..{max(xs):.4f} lat {min(ys):.4f}..{max(ys):.4f}")

    # lookup meta: raster transform so the client can map lon/lat -> class_lookup.png pixel
    with rasterio.open(CLAS) as s:
        t = s.transform
        meta = {"crs": "EPSG:32611", "width": s.width, "height": s.height,
                "transform": [t.a, t.b, t.c, t.d, t.e, t.f], "classes": CLASS_NAMES,
                "shares": CLASS_SHARES, "lookup_png": "class_lookup.png"}
    with open(os.path.join(PROJ, "site/data/lookup_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f)

if __name__ == "__main__":
    main()
