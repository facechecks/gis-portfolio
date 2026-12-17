# Cached regional basemap for the status map (reproducibility rule: cached inputs only).
# Fetches Esri World Hillshade tiles once, stitches to outputs/basemap.png + meta.
import os, math, io, json, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs")
Z = 10
LON0, LON1 = -120.8, -119.0   # regional context window
LAT0, LAT1 = 34.4, 35.6
URL = "https://services.arcgisonline.com/ArcGIS/rest/services/Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}"
UA = {"User-Agent": "Mozilla/5.0 (compatible; P04-watch/1.0)"}

def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    lat_r = math.radians(lat)
    y = (1 - math.log(math.tan(lat_r) + 1 / math.cos(lat_r)) / math.pi) / 2 * n
    return x, y

def tile_to_lonlat(x, y, z):
    n = 2 ** z
    lon = x / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lon, lat

x0, y_top = lonlat_to_tile(LON0, LAT1, Z)
x1, y_bot = lonlat_to_tile(LON1, LAT0, Z)
tx0, ty0 = int(math.floor(x0)), int(math.floor(y_top))
tx1, ty1 = int(math.floor(x1)), int(math.floor(y_bot))
TW = 256
canvas = Image.new("RGB", ((tx1 - tx0 + 1) * TW, (ty1 - ty0 + 1) * TW), (255, 255, 255))
fetched = 0
for tx in range(tx0, tx1 + 1):
    for ty in range(ty0, ty1 + 1):
        try:
            req = urllib.request.Request(URL.format(z=Z, y=ty, x=tx), headers=UA)
            tile = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=20).read()))
            canvas.paste(tile.convert("RGB"), ((tx - tx0) * TW, (ty - ty0) * TW))
            fetched += 1
        except Exception as e:
            print(f"tile {Z}/{tx}/{ty} failed: {e}")
lon_w = tx0 / 2**Z * 360 - 180
lon_e = (tx1 + 1) / 2**Z * 360 - 180
lat_n = tile_to_lonlat(tx0, ty0, Z)[1]
lat_s = tile_to_lonlat(tx0, ty1 + 1, Z)[1]
canvas.save(os.path.join(OUT, "basemap.png"))
json.dump({"z": Z, "extent": [lon_w, lon_e, lat_s, lat_n], "tiles": fetched},
          open(os.path.join(OUT, "basemap_meta.json"), "w"))
print(f"basemap: {fetched} tiles -> outputs/basemap.png  extent {lon_w:.2f},{lat_s:.2f},{lon_e:.2f},{lat_n:.2f}")
