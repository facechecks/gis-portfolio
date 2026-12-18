"""Download selected 3DEP LPC tiles for zones A/B/C (keyless, rockyweb).

Reads outputs/raw/zones.json; builds URLs from cached *_download_links.txt maps
(2018 + Gaps_2) and the Gaps_3 path pattern for zone A's modern tiles
(HEAD-verified 200, ~169 MB/tile). Writes outputs/raw/laz/<zone>/<tile>.laz
with resume support (skips complete files) and logs to outputs/raw/laz/download_log.txt.
Run: python scripts/download_laz.py   (from project root)
"""
import json, os, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "outputs", "raw")
OUT = os.path.join(RAW, "laz")
BASE2018 = "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/CA_SoCAL_Wildfires_2018_D18/CA_SoCal_Wildfires_B3_2018/LAZ/"
BASEG2 = "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/CA_CaliforniaGaps_B23/CA_CaliforniaGaps_2_B23/LAZ/"
BASEG3 = "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/CA_CaliforniaGaps_B23/CA_CaliforniaGaps_3_B23/LAZ/"

zones = json.load(open(os.path.join(RAW, "zones.json")))
tasks = []  # (zone, epoch, tile, url)
seen = set()
for zname, zv in zones.items():
    for ep, tiles in zv["tiles"].items():
        for t in tiles:
            if t in seen:
                continue
            seen.add(t)
            if "SoCAL_Wildfires" in t:
                url = BASE2018 + t + ".laz"
            elif t.startswith("USGS_LPC_CA_CaliforniaGaps_B23_10SGD"):
                url = BASEG3 + t + ".laz"
            else:
                url = BASEG2 + t + ".laz"
            tasks.append((zname, ep, t, url))

from concurrent.futures import ThreadPoolExecutor, as_completed
import glob, threading

os.makedirs(OUT, exist_ok=True)
for p in glob.glob(os.path.join(OUT, "**", "*.part"), recursive=True):
    os.remove(p)  # stale partials from the single-thread run
log_lock = threading.Lock()
log = open(os.path.join(OUT, "download_log.txt"), "a", buffering=1)
stats = {"ok": 0, "fail": 0, "skip": 0}

def fetch(zname, ep, t, url):
    dst = os.path.join(OUT, zname, t + ".laz")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        with log_lock:
            stats["skip"] += 1
        return ("skip", zname, ep, t, 0)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "portfolio-p06/1.0"})
            with urllib.request.urlopen(req, timeout=180) as r, open(dst + ".part", "wb") as f:
                total = int(r.headers.get("Content-Length", 0))
                done = 0
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
            if total and done != total:
                raise IOError(f"short read {done}/{total}")
            os.replace(dst + ".part", dst)
            with log_lock:
                stats["ok"] += 1
            return ("ok", zname, ep, t, done)
        except Exception as e:
            with log_lock:
                log.write(f"RETRY {attempt+1} {t}: {e}\n")
            time.sleep(3 * (attempt + 1))
    with log_lock:
        stats["fail"] += 1
        log.write(f"FAIL {zname}/{ep} {t}\n")
    return ("fail", zname, ep, t, 0)

with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(fetch, *task) for task in tasks]
    for f in as_completed(futs):
        st, z, ep, t, n = f.result()
        print(f"{st.upper()} {z}/{ep} {t} {n/1e6:.1f} MB", flush=True)
log.write(f"DONE ok={stats['ok']} skip={stats['skip']} fail={stats['fail']}\n")
print(f"DONE ok={stats['ok']} skip={stats['skip']} fail={stats['fail']}", flush=True)
