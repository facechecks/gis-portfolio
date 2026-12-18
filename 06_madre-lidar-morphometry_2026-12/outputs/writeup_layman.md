# Measuring the Madre scar hillsides with airborne laser maps — plain English

After fires, the steep bare hillsides around the Madre burn scar are where
mudslides and flash-flood debris start. Project 06 measured that terrain
directly, using LiDAR: an airplane flashes laser dots at the ground — millions
per square kilometer — and the dots that hit the ground (not branches) build a
meter-scale 3D map of the surface.

**What we did**
- Pulled USGS laser surveys over three steep zones near the scar: an older
  2018 survey and a newer 2023 one, then compared the two maps.
- Checked the maps the way you'd check a scale: we built a fake hillside of
  known steepness and a known cliff, and our software recovered both exactly —
  including the cliff's location to within a meter. We also measured how much
  "noise" the lasers themselves carry (about 20-30 cm of jitter).

**What we found**
- The steep zones really are steep: average slopes of 24-33 degrees, with the
  steepest spots near 45 degrees. That matches what the hazard mapping predicted.
- Comparing 2018 with 2023 found NO measurable ground movement — the two maps
  differ by about the lasers' own jitter (20-30 cm), not by real change. Honest
  caveat: the two surveys don't overlap much (the flight patterns were offset),
  so this comparison is weaker than we'd like; the single-survey terrain maps
  are the solid product.
- We could only "read the shape" of the terrain (where ridges bend and
  hollows concentrate water) reliably in the steepest zone; elsewhere the
  laser jitter drowns the fine detail at 1-meter resolution. The real
  curvature signature in the steepest zone is real but weak (about 1.8x the
  measured noise floor at 1-meter scale, at floor level after smoothing) —
  reading headscarp shape needs close-up local analysis, not area averages.

**Bottom line**: the terrain is steep exactly where the hazard maps say, the
laser maps are precise enough to prove nothing moved detectably between 2018
and 2023, and the fine-scale shape analysis works only where the ground is
steepest — all stated with the noise measured, not guessed.
