# Madre Landscape Explorer — plain-language summary

**The story in one paragraph.** Project 01 produced a scientific map of where
burned ground might fail in the next big rain. This project turned that map
into something anyone can use: an interactive website where you pan and zoom
over the Madre fire area, flip layers on and off, and click any spot to read
its susceptibility class — all running in the browser with no paid servers,
no accounts, and no tile infrastructure. The build reused Project 01's
outputs as cached inputs, and the interesting work again was the bugs: tiles
initially landed degrees off, the click popup was one pixel wrong, and the map
showed black margins on wide screens. Each was found by a check and fixed; the
rivers layer was dropped because the free data sources kept failing, and that
limitation is stated openly in the app's footer rather than hidden.

- Problem: a static map can't be explored by non-GIS users; no web/JS signal.
- Product: MapLibre web app — hillshade terrain, susceptibility classes as a
  toggleable layer, scar polygons, click popups reading the class from a palette
  image in-browser (no server).
- Build: one Python script renders tiles z10–13 from cached P01 inputs; app is
  a single HTML file using free CDN libraries — no build step.
- QA: 9 checks — georeference, popup accuracy (50 simulated clicks all correct),
  deep-zoom alignment, browser screenshots; streams layer dropped with honest
  documentation of why.
- Status: working locally; free hosting (GitHub Pages/Cloudflare) and repo
  upload are the remaining deploy steps.
