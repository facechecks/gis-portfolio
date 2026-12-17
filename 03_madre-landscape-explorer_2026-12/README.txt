MADRE LANDSCAPE EXPLORER — interactive web GIS
=============================================
Browser-deliverable version of project 01: the post-fire debris-flow
susceptibility analysis as an interactive web map (MapLibre GL JS + PMTiles
vector/raster tiles on free static hosting — no tile server, no account).
Layer toggles for susceptibility classes, burn scar, streams, trails; popups
carry QA/provenance notes (the validation-gap story, made browsable).
Built entirely with free tools and Python; JS is the new skill axis (§5b).

VERSION/STATUS: v0.1 — APP LIVE locally (headless visual QA passed 2026-12-17).
Layers: hillshade base + susceptibility classes (RGBA tiles) + P01 scar vector.
Streams layer DROPPED (endpoint failures, see QA.md #3). Click popup reads the
class from a full-res palette PNG via the raster transform (lookup_meta.json).

FILES (as built)
  site/index.html              MapLibre app (CDN libs, no build step; MapLibre 4.7.1 + proj4)
  site/data/scar.geojson       P01 high-class scar, UTM 11N -> WGS84 (fixed P01 input)
  site/data/lookup_meta.json   class-raster transform + class names/shares for click lookup
  outputs/tiles/{base,classes}/{z}/{x}/{y}.png   z10-13, 126 extent tiles + 768 filler-ring tiles
  outputs/class_lookup.png     full-res palette PNG (values -> colors, low = transparent)
  outputs/streams_nhd.geojson  cached fetch attempt (layer dropped; kept for provenance)
  scripts/build_tiles.py       tiles + scar + lookup meta (saved script, cached inputs only)
  nondeliverables/             QA screenshots, probes, superseded tiles — QA provenance

RUN
  python scripts/build_tiles.py     # from this folder; builds tiles/scar/lookup meta
  python -m http.server 8000        # serve project root (site/ + outputs/ both reachable)
  open http://localhost:8000/site/
