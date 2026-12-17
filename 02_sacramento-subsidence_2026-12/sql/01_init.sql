-- 01_init.sql — database setup for sacramento_subsidence
-- Run: createdb sacramento_subsidence && psql -d sacramento_subsidence -f sql/01_init.sql
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS levee_segments (
  gid serial PRIMARY KEY,
  segment_id bigint, segment_name text, system_id bigint, system_name text,
  sponsor_type text, counties text, community_names text, flood_sources text,
  geom geometry(Geometry, 4326)
);
-- length in metres computed on demand: ST_Length(geom::geography)
CREATE TABLE IF NOT EXISTS levee_systems (
  gid serial PRIMARY KEY,
  system_id bigint, system_name text, sponsor_type text,
  states text, counties text, community_names text, flood_sources text,
  geom geometry(Geometry, 4326)
);
CREATE TABLE IF NOT EXISTS leveed_areas (
  gid serial PRIMARY KEY,
  system_id bigint, system_name text, leveed_id text,
  counties text, community_names text,
  overtopping_ace text,
  rehab_program_status text,
  fema_accreditation_rating text,
  leveed_area_sq_mi double precision,
  geom geometry(Geometry, 4326)
);
-- subsidence summary per feature (filled by scripts/risk_overlay.py):
-- raster sampled at segment centroids/intersections; units = FEET (validated).
CREATE TABLE IF NOT EXISTS segment_subsidence (
  gid serial PRIMARY KEY,
  segment_gid int REFERENCES levee_segments(gid),
  cumulative_ft double precision,   -- total since 2015-06-13
  rate_ft_per_yr double precision,  -- annual rate mosaic
  pixels_masked int,                -- zero/no-measurement pixel count
  risk_rank int
);
CREATE INDEX IF NOT EXISTS idx_seg_geom ON levee_segments USING gist (geom);
CREATE INDEX IF NOT EXISTS idx_area_geom ON leveed_areas USING gist (geom);
