# How fast does a burnt hillside green back up? — Madre Fire scar, plain English

In July 2025 the Madre Fire burned about 80,800 acres of steep chaparral and grassland
in San Luis Obispo County. Satellites take a "greenness" photo of the land every few
days (NDVI: healthy plants reflect infrared light, bare ground doesn't). This project
stacked 30 months of those photos over the burn scar and asked: has the land greened
back, and where is it still bare?

**What we found**
- Right after the fire, the scar's greenness fell about halfway to its normal level
  (down ~0.5 on the NDVI scale in July-August 2025) — that's the fire, unmistakable.
- By October 2025 most of the gap was closing; in spring 2026 the scar was actually
  *greener* than normal (+0.48 vs the control's +0.19) — a post-fire flush of grasses
  and wildflowers. By the dry late-summer 2026 it settled back to normal.
- An untouched area nearby (the Santa Maria Valley) stayed flat the whole time — proof
  the scar's curve is fire-driven, not weather-driven.
- Comparing like-for-like dry seasons (Jul-Sep 2024 vs Jul-Sep 2026), 73% of the scar
  has greened back to near its pre-fire level. One corner — the steepest northeast
  sector (tile T11SKU) — is only ~45% recovered. That's the patch to watch: bare steep
  ground is exactly what turns into debris flow in the next big rain (see project 01).

**How we know it's right**
- Every number was cross-checked against the raw satellite reads, and two drawing bugs
  were caught by eye before delivery. The untouched control area behaved like an
  unburned area should: no trend.

**Honest limits**: one good satellite image per month per tile (not a perfect composite),
a couple of cloudy months left as gaps, and "recovered" is a greenness judgment call,
not a field survey. The scar outline is deliberately left jagged — that's how the
original fire-perimeter data stores it.

**v1.1 follow-up (severity + terrain)**: a second satellite index (dNBR, which also
measures the shortwave-infrared drop burned ground shows) says the fire was mostly
**low-to-moderate severity** — almost no pixel hit the "high" class, so burn severity
can't explain the slow corners; it's the terrain. From elevation data, **north-facing
ground recovered better** (78% vs 70% for south-facing), which fits the north tiles doing
best; steepness mattered less. Practical takeaway: **south-facing slopes get first call
on reseeding and erosion control** — and those are the same steep slopes that turn into
debris flow in the next big rain (project 01). One caution: the "recovered" line sits
inside normal seasonal wobble, so treat the percentages as ballpark, not exact.
