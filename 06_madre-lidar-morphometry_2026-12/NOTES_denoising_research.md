# Research note: producing a "noiseless" surface (2026-12-18)

Trigger: synthetic known-answer test failing on ad-hoc plane+hard-step surface
(prof_absmax_row=298 instead of 151; pass=False). Instead of trial-and-error,
documented what the literature actually prescribes.

## 1. The failure is structural, not numerical
A hard step (z += 6.0 at one row) is a discontinuity: its profile curvature is a
delta function (spike, sign-flipping) concentrated at one row, and the discrete
second derivative at the array edge blows up (hence argmax at row 298, the border).
Any hard-edge synthetic feature will fail curvature tests. This is a known
artifact class, not a bug to patch with thresholds.

## 2. Standard remedy: analytic ground-truth surfaces
Known-answer tests in DEM/morphometry literature use surfaces whose first and
second derivatives are closed-form:
  - planes, quadratic/cubic polynomials (constant/linear curvature),
  - sinusoidal surfaces z = A*sin(kx) (curvature = -A*k^2*sin(kx), exact),
  - smooth scarps via tanh/logistic transition instead of a step:
    z = plane + H * 0.5*(1 + tanh((y - y0)/w)).
    Profile curvature is an exact odd function with zero-crossing AT the scarp
    crest y0 — so the test becomes "curvature zero-crossing row == y0" with
    analytic slope/curvature everywhere, no threshold guessing.
Noise is then ADDED as a separate, controlled term (known sigma, known
statistics) so noise amplification in curvature can be quantified rather than
guessed.

## 3. For the real DEMs, "noiseless" = denoised estimate; two families
(a) Point-cloud level (before gridding): cloth simulation filter (CSF, Zhang 2016,
    RS 8:501 + complementary CSF 2019), progressive morphological filter,
    empirical Bayesian, PDAL pipelines (range/mad filters + relaxation/smoothing).
    Best when noise is non-ground returns/MTA; overkill here — our noise is
    measurement precision at ~0.2 m std.
(b) Raster level (post-gridding): low-pass in scale space (Gaussian/mean window),
    wavelet denoising, or simply gridding at coarser resolution (2-3 m) — the
    aggregated DEM is the low-noise reference; noise std falls ~1/sqrt(area ratio).
Noise ESTIMATE: pixel residual vs smoothed surface, or fixed-window ruggedness
(TRI) as an upper bound; at 1 m LiDAR a 3x3 window only sees sub-3 m texture,
so scale choice matters (bathyl.com TRI guide; pythonlidar.com roughness pages).

## 4. Proposed concrete plan (replaces stabbing)
1. Rebuild synthetic test on analytic surfaces: plane+tanh scarp, exact curvature
   check at zero-crossing + edge masking (no border rows in tests).
2. Add controlled-noise case (sigma=0.05) and quantify curvature noise floor.
3. For change detection on real data: report diff stats at native 1 m AND at a
   Gaussian-smoothed scale where diff std drops below signal; choose scale from
   the noise floor measured in (2), not by eye.

Sources: Zhang & Lin CSF (MDPI RS 2016, 8:501; complementary CSF 2019, 11:1037);
point-cloud denoising surveys (arXiv 2508.17011, ScienceDirect GIFO 2022);
PDAL filter docs (pdal.org); TRI/roughness guides (bathyl.com, pythonlidar.com,
aimsgeo 2024 roughness comparison).
