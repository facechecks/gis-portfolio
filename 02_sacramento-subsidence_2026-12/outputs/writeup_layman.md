# Sacramento land sinking vs. levees — the short, plain version

**The problem.** Much of California's Sacramento Valley is slowly sinking.
When groundwater and irrigation are pumped, the fine soils underground
compact and the ground above them drops. Satellite radar (InSAR) measures
this sinking — centimeters per year, feet over a decade. Farmland and towns
sit behind levees. Sinking ground beside a levee means the levee's job gets
harder: more relative height for floodwater, more stress on the structure.

**What I did.** I pulled two free data sets: (1) a satellite-measured map of
total ground sinking since mid-2015 across the region, and (2) the federal
National Levee Database — every mapped levee in California. I loaded the
levees into a spatial database (PostgreSQL/PostGIS), measured the sinking
along each levee, and ranked which levees sit over the worst-ground-sinking
areas.

**The tricky part that mattered.** The satellite map's numbers are in feet,
not meters — a wrong assumption would have inflated every number by 3x.
I confirmed the units five independent ways before trusting anything. I also
caught that blank areas in the map mean "no measurement," not "no sinking,"
and excluded them from every average.

**What I found.** The worst sinking sits along the Yolo Bypass — Cache Creek,
Knights Landing, and the River Farms district (Colusa/Yolo), where the ground
has dropped up to ~0.9 feet since 2015, with rates near 0.05 ft/yr in places.
A published 2026 study independently found the largest sinking near Woodland
— the same area. Nearly all of the worst-ranked leveed areas are *not* FEMA
accredited, meaning they protect mostly farmland, not cities. A second
cluster of faster sinking shows up on Sacramento County's western levees
(Georgiana Slough area).

**Why it should be trusted.** Every number came from free, named sources with
reproducible downloads. The satellite measurements were checked against
ground instruments (they agree in sign and rough size) and against a federal
accuracy report (errors are centimeters — smaller than the signals found).
The database loaded exactly the right number of levees, and the rankings were
re-checked after a filtering bug was caught. The writeup lists what the maps
cannot tell us.

**Tools, all free:** Python, PostgreSQL/PostGIS, QGIS, satellite data from
the California DWR and the National Levee Database. No subscriptions.
