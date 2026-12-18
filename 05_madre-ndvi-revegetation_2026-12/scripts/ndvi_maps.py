"""P05 ndvi_maps.py — baseline vs recovery composites + recovery classification.

Per tile (same grid across scenes of a tile), nanmean-stack scene rasters:
  baseline  = 2024-07..2025-06 (pre-fire)
  recovery  = 2025-10..2026-06 (post-revegetation)
Figures: ndvi_maps.png (2 rows x 4 tiles, shared NDVI scale, scar outline)
          recovery_classes.png (delta = recovery - baseline; 3 classes)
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
from matplotlib.colors import ListedColormap, BoundaryNorm

ROOT = Path(__file__).resolve().parent.parent
ND = ROOT / "outputs" / "raw" / "ndvi_20m"
FIG = ROOT / "outputs" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
BURN = ROOT.parent / "01_madre-postfire-debris-flow_2026-12" / "madre_burnscar.json"
# season-matched dry-season pairs (Jul-Sep) — avoids seasonal inflation
BASELINE = ["2024-07", "2024-08", "2024-09"]
RECOVERY = ["2026-07", "2026-08", "2026-09"]
TILE_ORDER = ["T10SGD", "T10SGE", "T11SKU", "T11SKV"]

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
    # Fig 1: baseline vs recovery
    fig, axes = plt.subplots(2, len(tiles), figsize=(4 * len(tiles), 8))
    for j, tile in enumerate(tiles):
        base, rec, (crs, tr, (h, w)) = tiles[tile]
        m = burn_mask(burn, tiles[tile][2])
        extent = [tr.c, tr.c + tr.a * w, tr.f + tr.e * h, tr.f]
        for i, (arr, title) in enumerate([(base, f"baseline Jul-Sep 2024"),
                                          (rec, f"post-fire Jul-Sep 2026")]):
            ax = axes[i][j]
            im = ax.imshow(np.where(m, arr, np.nan), cmap="YlGn", vmin=0, vmax=0.9,
                           extent=extent, origin="upper", interpolation="nearest")
            ax.set_facecolor("#eeeeee")
            ax.set_title(f"{tile} — {title}", fontsize=9)
            ax.set_xlim(extent[0], extent[1]); ax.set_ylim(extent[2], extent[3])
            ax.axis("off")
    fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.6, label="NDVI")
    fig.suptitle("Madre scar NDVI — season-matched: Jul-Sep 2024 (pre-fire) vs Jul-Sep 2026 (post-fire), 20 m")
    fig.savefig(FIG / "ndvi_maps.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    # Fig 2: recovery classes
    classes = [-0.15, -0.05, 10]  # not recovered / partial / recovered
    cmap = ListedColormap(["#c0392b", "#f39c12", "#27ae60"])  # indexed 0/1/2
    fig, axes = plt.subplots(1, len(tiles), figsize=(4 * len(tiles), 4))
    for j, tile in enumerate(tiles):
        base, rec, meta = tiles[tile]
        crs, tr, (h, w) = meta
        m = burn_mask(burn, meta)
        delta = rec - base
        cls = np.where(np.isfinite(delta) & m, np.clip(np.digitize(delta, classes), 0, 2), -1)
        ax = axes[j]
        ax.imshow(np.where(cls >= 0, cls, np.nan), cmap=cmap, vmin=0, vmax=2,
                  extent=[tr.c, tr.c + tr.a * w, tr.f + tr.e * h, tr.f],
                  origin="upper", interpolation="nearest")
        ax.set_facecolor("#eeeeee")
        ax.set_title(tile, fontsize=10); ax.axis("off")
    handles = [plt.Rectangle((0, 0), 1, 1, fc=cmap(i)) for i in range(3)]
    fig.legend(handles, ["not recovered (d<-0.15)", "partial (-0.15..-0.05)", "recovered (>=-0.05)"],
               loc="lower center", ncol=3, fontsize=9)
    fig.suptitle("Per-pixel recovery: recovery-period mean minus baseline mean")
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
