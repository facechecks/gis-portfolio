# Madre Fire post-fire map — plain-language summary

**The story in one paragraph.** Wildfire baked San Luis Obispo's hillslopes; the
next big rain will send debris flows down from the burn scar into the valleys
below. This project mapped WHERE inside the Madre Fire scar the ground is most
likely to fail — and showed the rivers (Cuyama River and its streams) and trails
that risky ground drains toward, so land managers know what to watch and field
crews get a GeoJSON of the worst spots to inspect before storm season. The map
was built step by step with an AI assistant running locally on the user's machine
(driving QGIS through a bridge plugin), and the interesting work was catching the
mistakes: the first run accidentally used elevation data from hundreds of miles
north (a screenshot check caught it), the test scores were initially backwards,
and an early version ranked terrain by steepness alone — missing the wet,
convergent hollows where debris flows actually start. Each bug was found by a
check and fixed; the final map shows susceptibility classes over shaded terrain,
with rivers and trails drawn on top.

- Problem: post-fire debris flows are among California's deadliest secondary
  hazards (Montecito 2018: 21+ deaths). Question: which ground inside the Madre
  scar fails in the next storm, and what rivers/trails does it threaten?
- Method: 30 m grid; per-cell factor of safety (SHALSTAB infinite slope);
  >1 stable, <1 fails. Fire effect inside scar: cohesion 5→1.5 kPa, pore pressure
  0.50→0.75, both modulated by wetness (TWI) from D8 flow routing.
- Data: certified perimeter (80,779 ac), county scar polygons, USGS elevation via
  remote range reads (no 457 MB tile downloads); rivers from ESRI/NHD, trails from
  OSM, drawn on the final figure.
- Results: 6.0% of the window very-high susceptibility, 7.4% high, 8.5% moderate,
  78.0% low; 65.6% of scar cells high/very-high post-fire; high-class ground sits
  on ~17-degree slopes.
- Checks: synthetic test AUC 1.000; visual QA caught the wrong-DEM-tile bug;
  limitation: geolocated Nov 2026 damage was urban/culvert flooding outside the
  scar, not slope failure.
- Outputs: susceptibility map with rivers + trails (`presentable_map.png`);
  high-susceptibility GeoJSON for field crews; technical writeup, plain-language
  summary, changelog, README.
