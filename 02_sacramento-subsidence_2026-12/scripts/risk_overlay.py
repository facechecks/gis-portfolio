"""risk_overlay.py - subsidence x levee risk ranking in PostGIS.
Requires: levee tables loaded (load_geojson.py) and both rasters in outputs/.
Units: FEET (validated, see QA.md). Zero pixels = no measurement -> masked, never averaged as zero.
Usage: set PGPASSWORD, then: python scripts/risk_overlay.py
"""
import json, os
import numpy as np
import rasterio
import psycopg2

DSN = "host=localhost dbname=sacramento_subsidence user=postgres"
conn = psycopg2.connect(DSN, password=os.environ.get("PGPASSWORD", ""))
cur = conn.cursor()

with rasterio.open("outputs/total_since_20150613_sacv.tif") as s:
    TOT, TR = s.read(1), s.transform
with rasterio.open("outputs/annual_rate_mosaic_sacv.tif") as s:
    RATE = s.read(1)

def sample(lon, lat):
    c, r = int((lon - TR.c) / TR.a), int((TR.f - lat) / abs(TR.e))
    if not (0 <= r < TOT.shape[0] and 0 <= c < TOT.shape[1]):
        return None, None, True
    t, rt = float(TOT[r, c]), float(RATE[r, c])
    return t, rt, t == 0  # zero = no measurement

def _coords(g):
    t = g["type"]
    if t == "Point": return [g["coordinates"]]
    if t == "LineString": return g["coordinates"]
    if t == "MultiLineString": return [c for line in g["coordinates"] for c in line]
    if t == "MultiPoint": return g["coordinates"]
    return []

# --- per-segment subsidence: sample along each segment (dense points via shapely-free lonlat walk) ---
cur.execute("SELECT gid, ST_AsGeoJSON(geom) FROM levee_segments")
segs = cur.fetchall()
rows = []
for gid, gjson in segs:
    g = json.loads(gjson)
    coords = _coords(g)
    vals = [sample(lon, lat) for lon, lat in coords]
    valid = [(t, rt) for t, rt, masked in vals if not masked]
    if not valid:
        rows.append((gid, None, None, len(vals)))
        continue
    ts = [t for t, _ in valid]; rs = [rt for _, rt in valid]
    rows.append((gid, max(ts), float(np.mean(rs)), sum(1 for _, _, m in vals if m)))

from psycopg2.extras import execute_values
execute_values(cur, """INSERT INTO segment_subsidence
    (segment_gid, cumulative_ft, rate_ft_per_yr, pixels_masked) VALUES %s""", rows)

# leveed-area intersection flag + risk rank (worst cumulative = rank 1)
cur.execute("""
ALTER TABLE segment_subsidence ADD COLUMN IF NOT EXISTS in_leveed_area boolean;
UPDATE segment_subsidence ss SET in_leveed_area = EXISTS (
    SELECT 1 FROM levee_segments ls JOIN leveed_areas la ON ST_Intersects(ls.geom, la.geom)
    WHERE ls.gid = ss.segment_gid);
WITH ranked AS (
    SELECT gid, ROW_NUMBER() OVER (ORDER BY cumulative_ft ASC NULLS LAST) AS rn
    FROM segment_subsidence)
UPDATE segment_subsidence ss SET risk_rank = ranked.rn FROM ranked WHERE ss.gid = ranked.gid;
""")

# --- summary: leveed segments with subsidence, worst 20 ---
cur.execute("""
SELECT ls.segment_name, ls.counties, ss.cumulative_ft, ss.rate_ft_per_yr, ss.risk_rank
FROM segment_subsidence ss JOIN levee_segments ls ON ls.gid = ss.segment_gid
WHERE ss.in_leveed_area AND ss.cumulative_ft IS NOT NULL
ORDER BY ss.cumulative_ft ASC LIMIT 20;
""")
print("WORST 20 LEVEED SEGMENTS (cumulative ft, most negative first):")
for r in cur.fetchall(): print(" ", r)

cur.execute("SELECT count(*), count(*) FILTER (WHERE in_leveed_area), count(*) FILTER (WHERE cumulative_ft IS NOT NULL) FROM segment_subsidence")
print("segments total / in-leveed / with-valid-subsidence:", cur.fetchone())

conn.commit(); cur.close(); conn.close()
print("done")
