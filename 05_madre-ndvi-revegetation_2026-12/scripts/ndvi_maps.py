"""P05 ndvi_maps.py — baseline vs recovery composites + recovery classification.

Per tile (same grid across scenes of a tile), nanmean-stack scene rasters:
  baseline  = 2024-07..2025-06 (pre-fire)
  recovery  = 2025-10..2026-06 (post-revegetation)
Figures: ndvi_maps.png (geographic 2x2 layout per season, lat/lon ticks, scale bars,
          north arrows, scar outline, shared NDVI scale)
          recovery_classes.png (delta = recovery - baseline; 3 classes; same geography)
Audit v1.2: tiles span two UTM zones (32610 T10SG*/32611 T11SK*), so a shared axis is
impossible — panels keep UTM data coords with lat/lon tick labels; layout is
geographic (north band on top, zone-10 tiles west).
"""
import json, glob
from pathlib import Path
import numpy as np
import rasterio
import rasterio.features
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer
from matplotlib.colors import ListedColormap, BoundaryNorm

ROOT = Path(__file__).resolve().parent.parent
ND = ROOT / "outputs" / "raw" / "ndvi_20m"
FIG = ROOT / "outputs" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
BURN = ROOT.parent / "01_madre-postfire-debris-flow_2026-12" / "madre_burnscar.json"
# season-matched dry-season pairs (Jul-Sep) — avoids seasonal inflation
BASELINE = ["2024-07", "2024-08", "2024-09"]
RECOVERY = ["2026-07", "2026-08", "2026-09"]
TILE_ORDER = ["T10SGD", "T10SGE", "T11SKU", "T11SKV"]
# geographic layout: north band (SGE/SKV, northing ~3890-3925 km) on top; T10SG* west
GEO_BANDS = [("T10SGE", "T11SKV"), ("T10SGD", "T11SKU")]  # (north row, south row)

def latlon_ticks(ax, crs, x0, x1, y0, y1, n=4):
    """Label a UTM-extent panel with lat/lon ticks (v1.2 audit: no spatial reference)."""
    tf = Transformer.from_crs(crs, 4326, always_xy=True)      # UTM -> latlon (labels)
    tf_rev = Transformer.from_crs(4326, crs, always_xy=True)  # latlon -> UTM (tick positions)
    lon0, lat0 = tf.transform(x0, y0); lon1, lat1 = tf.transform(x1, y1)
    lons = np.linspace(min(lon0, lon1), max(lon0, lon1), n)
    lats = np.linspace(min(lat0, lat1), max(lat0, lat1), n)
    lmid, lamid = (min(lon0, lon1) + max(lon0, lon1)) / 2, (min(lat0, lat1) + max(lat0, lat1)) / 2
    # QA bug: positions must come from the REVERSE transformer — forward-transformed
    # (lon,lat) pairs land far outside the UTM axes and matplotlib drops the ticks.
    ax.set_xticks([tf_rev.transform(lo, lamid)[0] for lo in lons],
                  [f"{abs(lo):.2f}°W" for lo in lons], fontsize=7)
    ax.set_yticks([tf_rev.transform(lmid, la)[1] for la in lats],
                  [f"{abs(la):.2f}°N" for la in lats], fontsize=7)

def scale_north(ax, x0, x1, y0, y1):
    """10 km scale bar (UTM data coords = metres) + north arrow (v1.2 audit)."""
    bx, by = x0 + 0.04 * (x1 - x0), y0 + 0.05 * (y1 - y0)
    ax.plot([bx, bx + 10000], [by, by], color="#222222", lw=2, solid_capstyle="butt")
    ax.text(bx + 5000, by + 0.02 * (y1 - y0), "10 km", ha="center", fontsize=7)
    ax.annotate("N", xy=(x1 - 0.05 * (x1 - x0), y1 - 0.04 * (y1 - y0)),
                xytext=(x1 - 0.05 * (x1 - x0), y0 + 0.82 * (y1 - y0)),
                arrowprops=dict(arrowstyle="->", lw=1.2), ha="center", va="center", fontsize=9)

def stack(tile, months):
    tifs = []
    for qc_f in sorted(glob.glob(str(ND / "*.qc.json"))):
        qc = json.load(open(qc_f))
        if qc["tile"] != tile or qc["date"][:7] not in months:
            continue
        tifs.append(qc_f.replace(".qc.json", ".tif"))
    if not tifs:
        return None, None
    arrs, meta = [], None
    for t in tifs:
        with rasterio.open(t) as src:
            arrs.append(src.read(1).astype("float32"))
            if meta is None:
                meta = (src.crs, src.transform, (src.height, src.width))  # capture before close
    stack_arr = np.stack(arrs)
    with np.errstate(invalid="ignore"):
        mean = np.nanmean(np.where(stack_arr > -9999, stack_arr / 10000.0, np.nan), axis=0)
    return mean, meta

def burn_mask(burn, meta):
    """Rasterize burn polygons onto the tile grid. Pass explicit geometry list
    (rasterio>=1.5 silently returns empty for GeoDataFrame — P05 QA bug)."""
    crs, tr, shape = meta
    b2 = burn.to_crs(crs)
    return rasterio.features.rasterize(
        [g for g in b2.geometry], out_shape=shape, transform=tr,
        fill=0, all_touched=True, dtype="uint8").astype(bool)

def main():
    burn = gpd.read_file(BURN)
    if (~burn.is_valid).any():
        burn = burn.make_valid()
    burn = burn[burn.geom_type.isin(["Polygon", "MultiPolygon"])].explode()  # single-part rows
    tiles = {}
    for tile in TILE_ORDER:
        base, meta = stack(tile, BASELINE)
        rec, _ = stack(tile, RECOVERY)
        if base is None or rec is None:
            print(tile, "SKIP (missing window)"); continue
        tiles[tile] = (base, rec, meta)
    print("tiles:", list(tiles))
    # Fig 1: baseline vs recovery — geographic 2x2 per season (4 rows x 2 cols)
    def outline(ax, crs):
        # QA: per-fragment outlines (189 polys) drown the colors — draw only the
        # dissolved perimeter (the meaningful scar boundary), thin, on top.
        u = burn.to_crs(crs).union_all()
        parts = [u] if u.geom_type in ("Polygon",) else list(u.geoms)
        for p in parts:
            xs, ys = p.exterior.xy
            ax.plot(xs, ys, lw=0.3, color="#666666", zorder=3)
    fig, axes = plt.subplots(4, 2, figsize=(9.5, 15))
    im = None
    for r, (season, stitle) in enumerate([(0, "baseline Jul-Sep 2024"), (1, "post-fire Jul-Sep 2026")]):
        for band_i, band in enumerate(GEO_BANDS):
            for c, tile in enumerate(band):
                base, rec, meta = tiles[tile]
                crs, tr, (h, w) = meta
                arr = base if season == 0 else rec
                m = burn_mask(burn, meta)
                extent = [tr.c, tr.c + tr.a * w, tr.f + tr.e * h, tr.f]
                ax = axes[2 * r + band_i][c]
                im = ax.imshow(np.where(m, arr, np.nan), cmap="YlGn", vmin=0, vmax=0.9,
                               extent=extent, origin="upper", interpolation="nearest")
                ax.set_facecolor("#eeeeee")
                ax.set_title(f"{tile} — {stitle}", fontsize=9)
                latlon_ticks(ax, crs, *extent)
                scale_north(ax, *extent)
                outline(ax, crs)
    fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.5, label="NDVI")
    fig.suptitle("Madre scar NDVI — season-matched: Jul-Sep 2024 (pre-fire) vs Jul-Sep 2026 (post-fire), 20 m; "
                 "geographic layout, scar outlined", fontsize=11)
    fig.savefig(FIG / "ndvi_maps.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    # Fig 2: recovery classes — same geographic 2x2 layout
    classes = [-0.15, -0.05, 10]  # not recovered / partial / recovered
    cmap = ListedColormap(["#c0392b", "#f39c12", "#27ae60"])  # indexed 0/1/2
    fig, axes = plt.subplots(2, 2, figsize=(9.5, 8.5))
    for band_i, band in enumerate(GEO_BANDS):
        for c, tile in enumerate(band):
            base, rec, meta = tiles[tile]
            crs, tr, (h, w) = meta
            m = burn_mask(burn, meta)
            delta = rec - base
            cls = np.where(np.isfinite(delta) & m, np.clip(np.digitize(delta, classes), 0, 2), -1)
            pct = float((delta[m & np.isfinite(delta)] >= -0.05).mean() * 100)
            ax = axes[band_i][c]
            ax.imshow(np.where(cls >= 0, cls, np.nan), cmap=cmap, vmin=0, vmax=2,
                      extent=[tr.c, tr.c + tr.a * w, tr.f + tr.e * h, tr.f],
                      origin="upper", interpolation="nearest")
            ax.set_facecolor("#eeeeee")
            ax.set_title(f"{tile} — {pct:.1f}% recovered", fontsize=10)
            latlon_ticks(ax, crs, tr.c, tr.c + tr.a * w, tr.f + tr.e * h, tr.f)
            scale_north(ax, tr.c, tr.c + tr.a * w, tr.f + tr.e * h, tr.f)
            outline(ax, crs)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=cmap(i)) for i in range(3)]
    fig.legend(handles, ["not recovered (d<-0.15)", "partial (-0.15..-0.05)", "recovered (>=-0.05)"],
               loc="lower center", ncol=3, fontsize=9)
    fig.suptitle("Per-pixel recovery: recovery-period mean minus baseline mean (geographic layout)", fontsize=11)
    fig.savefig(FIG / "recovery_classes.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    # summary stats
    tot = {"base": [], "rec": [], "recov": []}
    for tile, (base, rec, meta) in tiles.items():
        m = burn_mask(burn, meta)
        d = (rec - base)[m & np.isfinite(rec - base)]
        tot["base"].append(np.nanmean(base[m])); tot["rec"].append(np.nanmean(rec[m]))
        tot["recov"].append((d >= -0.05).mean() * 100)
        print(f"{tile}: baseline {np.nanmean(base[m]):.3f} recovery {np.nanmean(rec[m]):.3f} "
              f"recovered% {(d >= -0.05).mean() * 100:.1f}")
    print(f"ALL: baseline {np.mean(tot['base']):.3f} recovery {np.mean(tot['rec']):.3f} "
          f"recovered% {np.average(tot['recov']):.1f}")

if __name__ == "__main__":
    main()
