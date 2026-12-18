# Post-fire Flash-flood Watch — plain-language summary

**The story in one paragraph.** After a big fire, the next hard rain can send
sudden floods down creeks that never ran that hard before — the burned ground
sheds water instead of soaking it up. This project builds a watch that answers
"is that happening right now?" automatically: it pulls live streamflow from US
gs gauges in the fire-affected watersheds, compares each reading against the
biggest flows ever recorded there (statistically fitted thresholds), and
writes out a verdict — normal or alert — with a color-coded map, every day,
with nobody watching. The interesting findings were about the data itself:
one gauge had been offline for the entire post-fire period (the answer for
that basin is largely unobserved, and the report says so), and dry days were
kept out of the flood statistics so a dry year never masquerades as a safe
zero. The watch runs on a schedule — locally every morning, and in the cloud
once the project is published.

- Problem: post-fire flash floods arrive without warning; no live-data signal in the portfolio.
- What it does: fetches live USGS gauge data (4 gages, keyless APIs), fits
  historical flood thresholds (Gumbel quantiles), compares today's flow,
  outputs verdict + map + log automatically.
- Context: ties to the Madre Fire (80,779 ac, July 2025) and Project 01's
  susceptibility map — P01 says where the ground is weak; this says whether
  the streams are responding.
- Automation: daily schedule (Windows task locally; GitHub Actions staged for
  the cloud), exit codes so any scheduler can react to an alert.
- New in v1.1: a "rain trigger" — a simple check of whether recent or
  forecast rain in each watershed crossed published intensity bars (a hard
  hour vs a gentle day). If it does, the watch flags an alert even before
  the gauges move. Today everything is quiet. This check is deliberately a
  hybrid: the 1-hour bar (32.4 mm) comes from a USGS fire-specific assessment
  for this burn scar — about 3x stricter than the old regional number — while
  the 6-hour and 24-hour bars use published regional values from a Cannon
  (2011) study, because no fire-specific long-duration bars exist. Both are
  indicative, not official flood warnings.
- Current state: quiet — all four gages well below thresholds.
- Honest limits: short records at some gauges, thresholds indicative not
  official, one basin effectively unobserved since the fire.
