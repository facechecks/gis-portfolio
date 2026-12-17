"""load_geojson.py - land NLD levee data into PostGIS (sacramento_subsidence).
Usage: set PGPASSWORD, then: python scripts/load_geojson.py
Tables: levee_segments (NLD layer 7), levee_systems (14), leveed_areas (17).
Geometry inserted via ST_GeomFromGeoJSON. Lengths in metres computed on demand
with ST_Length(geom::geography) - NLD Shape__Length is in degrees on 4326.
"""
import json, os
import psycopg2
from psycopg2.extras import execute_values

def _xy(seq):
    """Recursively strip Z: keep [lon, lat] only."""
    if seq and isinstance(seq[0], (int, float)):
        return [seq[0], seq[1]]
    return [_xy(s) for s in seq]

def to_geojson(g):
    """NLD2 service returns Esri compact geometry: {'paths': [[...]]} lines, {'rings': [[...]]} polygons."""
    if "paths" in g:
        paths = _xy(g["paths"])
        if len(paths) == 1:
            return {"type": "LineString", "coordinates": paths[0]}
        return {"type": "MultiLineString", "coordinates": paths}
    if "rings" in g:
        return {"type": "Polygon", "coordinates": _xy(g["rings"])}  # first ring outer, rest holes
    return g

DSN = "host=localhost dbname=sacramento_subsidence user=postgres"
conn = psycopg2.connect(DSN, password=os.environ.get("PGPASSWORD", ""))
cur = conn.cursor()

def load(path, table, cols, picks):
    feats = json.load(open(path, encoding="utf-8"))["features"]
    rows = [tuple(picks(f["attributes"], f)) for f in feats]
    col_sql = ",".join(cols)
    template = "(" + ",".join(["%s"] * (len(cols) - 1)) + ",ST_GeomFromGeoJSON(%s))"
    sql = f"INSERT INTO {table} ({col_sql}) VALUES %s"
    execute_values(cur, sql, rows, template=template)
    print(table, len(rows), "rows")

load("outputs/levees_nld_alignment_sacv.geojson", "levee_segments",
     ["segment_id","segment_name","system_id","system_name","sponsor_type",
      "counties","community_names","flood_sources","geom"],
     lambda a, f: (a.get("SEGMENT_ID"), a.get("SEGMENT_NAME"), a.get("SYSTEM_ID"),
                   a.get("SYSTEM_NAME"), a.get("SPONSOR_TYPE"), a.get("COUNTIES"),
                   a.get("COMMUNITY_NAMES"), a.get("FLOOD_SOURCES"),
                   json.dumps(to_geojson(f["geometry"]))))

load("outputs/levees_nld_systems_sacv.geojson", "levee_systems",
     ["system_id","system_name","sponsor_type","states","counties",
      "community_names","flood_sources","geom"],
     lambda a, f: (a.get("SYSTEM_ID"), a.get("SYSTEM_NAME"), a.get("SPONSOR_TYPE"),
                   a.get("STATES"), a.get("COUNTIES"), a.get("COMMUNITY_NAMES"),
                   a.get("FLOOD_SOURCES"), json.dumps(to_geojson(f["geometry"]))))

load("outputs/levees_nld_leveed_areas_sacv.geojson", "leveed_areas",
     ["system_id","system_name","leveed_id","counties","community_names",
      "overtopping_ace","rehab_program_status","fema_accreditation_rating",
      "leveed_area_sq_mi","geom"],
     lambda a, f: (a.get("SYSTEM_ID"), a.get("SYSTEM_NAME"), a.get("LEVEED_ID"),
                   a.get("COUNTIES"), a.get("COMMUNITY_NAMES"), a.get("OVERTOPPING_ACE"),
                   a.get("REHAB_PROGRAM_STATUS"), a.get("FEMA_ACCREDITATION_RATING"),
                   a.get("LEVEED_AREA_SQ_MI"), json.dumps(to_geojson(f["geometry"]))))

conn.commit()
cur.close(); conn.close()
print("done")
