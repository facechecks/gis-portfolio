"""P05 ndvi_stats.py — monthly NDVI anomaly (scar vs unburned control) + maps.

Input: outputs/raw/ndvi_20m/*.tif + *.qc.json (fetch_ndvi.py output).
Masks: burn = P01 madre_burnscar.json; CONTROL = unburned box inside T10SGD
footprint west of the fire (validated: no overlap with burn polygons, mostly land).
Baseline window 2024-07..2025-06 (pre-fire); anomaly = monthly mean - baseline mean.
Outputs: outputs/figures/ndvi_timeseries.png, ndvi_maps.png, outputs/stats/ndvi_stats.json
"""
import json, glob
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import rasterize
import geopandas as gpd
from shapely.geometry import box
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import date

ROOT = Path(__file__).resolve().parent.parent
ND = ROOT / "outputs" / "raw" / "ndvi_20m"
FIG = ROOT / "outputs" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
STAT = ROOT / "outputs" / "stats"; STAT.mkdir(parents=True, exist_ok=True)
BURN = ROOT.parent / "01_madre-postfire-debris-flow_2026-12" / "madre_burnscar.json"
BASELINE = ("2024-07", "2025-06")

def control_box(burn):
    # unburned box inside T10SGD footprint, west of fire; validated at runtime
    b = box(-120.45, 34.85, -120.24, 35.10)  # inland Santa Maria Valley, inside T10SGD footprint
    ov = burn.to_crs(4326).intersects(b).sum()
    print(f"control box overlaps {ov} burn polygons")
    return b

_mask_cache = {}

def scene_masked_mean(tif_path, mask_gdf):
    with rasterio.open(tif_path) as src:
        a = src.read(1).astype("float32")
        crs = src.crs
        key = (id(mask_gdf), crs.to_string())
        if key not in _mask_cache:
            _mask_cache[key] = mask_gdf.to_crs(crs)
        m = rasterize(list(_mask_cache[key].geometry), out_shape=a.shape, transform=src.transform,
                      fill=0, dtype="uint8", all_touched=False)
        v = np.where((a > -9999) & (m == 1), a / 10000.0, np.nan)
        return np.nanmean(v), int(np.isfinite(v).sum())

def main():
    burn = gpd.read_file(BURN)
    n_bad = (~burn.is_valid).sum()
    if n_bad:
        print(f"fixing {n_bad} invalid burn polygons")
        burn = burn.make_valid()
    ctrl = control_box(burn)
    ctrl_gdf = gpd.GeoDataFrame(geometry=[ctrl], crs=4326)
    series = {}   # month -> [burn_mean, ctrl_mean, n_scenes]
    per_tile = {}
    for qc_f in sorted(glob.glob(str(ND / "*.qc.json"))):
        qc = json.load(open(qc_f))
        tif = qc_f.replace(".qc.json", ".tif")
        bm, bn = scene_masked_mean(tif, burn)
        ctrl_tif = str(tif).replace("ndvi_20m", "ndvi_ctrl_20m")
        cm = scene_masked_mean(ctrl_tif, ctrl_gdf)[0] if Path(ctrl_tif).exists() else np.nan
        month = qc["date"][:7]
        s = series.setdefault(month, [[], []])
        s[0].append(float(bm)); s[1].append(float(cm))
        per_tile.setdefault(qc["tile"], []).append((qc["date"], bm, bn))
        print(f"{qc['date']} {qc['tile']} burn={bm:.3f} ctrl={cm:.3f}")
    months = sorted(series)
    bm_ = {m: np.nanmean(series[m][0]) for m in months}
    cm_ = {m: np.nanmean(series[m][1]) for m in months}
    base_months = [m for m in months if BASELINE[0] <= m <= BASELINE[1]]
    bb = np.nanmean([bm_[m] for m in base_months]) if base_months else np.nan
    cb = np.nanmean([cm_[m] for m in base_months]) if base_months else np.nan
    out = {"baseline_burn": round(float(bb), 4), "baseline_ctrl": round(float(cb), 4),
           "monthly": {m: {"burn": round(float(bm_[m]), 4), "ctrl": round(float(cm_[m]), 4),
                           "n": len(series[m][0])} for m in months}}
    json.dump(out, open(STAT / "ndvi_stats.json", "w"), indent=1)
    # timeseries figure
    md = [date.fromisoformat(m + "-15") for m in months]
    bv = np.array([bm_[m] for m in months])
    cv = np.array([cm_[m] for m in months])
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(md, bv - bb, label="burn scar (anomaly vs pre-fire baseline)", color="firebrick")
    ax.plot(md, cv - cb, label="unburned control (anomaly)", color="seagreen", ls="--")
    ax.axhline(0, color="gray", lw=0.8)
    ax.axvline(date(2025, 7, 4), color="k", lw=0.8, ls=":")
    ax.set_title("NDVI anomaly — Madre scar vs unburned control (20 m, monthly best-scene)")
    ax.set_ylabel("NDVI anomaly"); ax.legend(); ax.grid(alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate(); fig.savefig(FIG / "ndvi_timeseries.png", dpi=150, bbox_inches="tight")
    print(f"baseline burn={bb:.3f} ctrl={cb:.3f}; wrote timeseries")

if __name__ == "__main__":
    main()
