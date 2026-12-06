import csv
import collections
import math
import sys
import time

sys.path.insert(0, ".")
from geometry import load_sides, Grid, to_xy

RES = "/Users/winnicki/Developer/curb-check/server/src/main/resources/"
BOROUGH = sys.argv[1] if len(sys.argv) > 1 else "Le Plateau-Mont-Royal"

t0 = time.time()
# --- poles of the borough -------------------------------------------------
poles = {}
with open(RES + "signalisation_stationnement.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["DESCRIPTION_REP"] != "Réel" or r["NOM_ARROND"] != BOROUGH:
            continue
        pid = r["POTEAU_ID_POT"]
        p = poles.setdefault(pid, {"lon": float(r["Longitude"]), "lat": float(r["Latitude"]), "panels": []})
        p["panels"].append(r)
print("borough:", BOROUGH, "poles:", len(poles), "panels:", sum(len(p["panels"]) for p in poles.values()))

lons = [p["lon"] for p in poles.values()]
lats = [p["lat"] for p in poles.values()]
pad = 0.004  # ~300 m
bbox = (min(lons) - pad, min(lats) - pad, max(lons) + pad, max(lats) + pad)
print("bbox:", [round(x, 4) for x in bbox])

# --- sides in the bbox ----------------------------------------------------
all_sides = load_sides(RES + "mtl_geojson.json", villes={"MTL"})
sides = []
for s in all_sides:
    pts = [pt for part, _, _ in s.parts for pt in part]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0 = to_xy(bbox[0], bbox[1])
    x1, y1 = to_xy(bbox[2], bbox[3])
    if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1:
        continue
    sides.append(s)
print("sides kept:", len(sides), "of MTL", len(all_sides), "load+filter %.2fs" % (time.time() - t0))
grid = Grid(sides)

# --- snap ----------------------------------------------------------------
t1 = time.time()
results = []
for pid, p in poles.items():
    x, y = to_xy(p["lon"], p["lat"])
    cand = list(grid.nearby(x, y, rings=1))
    dists = []
    for s in cand:
        d, chain, part = s.nearest(x, y)
        if d < 80:
            dists.append((d, s, chain, part))
    dists.sort(key=lambda t: t[0])
    results.append((pid, p, dists))
print("snapped %d poles in %.2fs" % (len(results), time.time() - t1))

# --- stats ---------------------------------------------------------------
d1 = sorted(r[2][0][0] if r[2] else 999 for r in results)
def pct(v, q):
    return v[min(len(v) - 1, int(q * len(v)))]
print("distance to nearest side (m): p10 %.1f p50 %.1f p90 %.1f p95 %.1f p99 %.1f max %.1f" % (
    pct(d1, .1), pct(d1, .5), pct(d1, .9), pct(d1, .95), pct(d1, .99), d1[-1]))
for th in (5, 10, 15, 20, 30, 50):
    print("  >%2dm: %d" % (th, sum(1 for d in d1 if d > th)))

amb = collections.Counter()
pair_amb = collections.Counter()
for pid, p, ds in results:
    if len(ds) >= 2:
        gap = ds[1][0] - ds[0][0]
        for th in (1, 2, 3, 5, 10):
            if gap < th:
                amb[th] += 1
        if ds[0][1].props["ID_TRC"] == ds[1][1].props["ID_TRC"]:
            for th in (1, 2, 3, 5):
                if gap < th:
                    pair_amb[th] += 1
print("poles whose 2nd side is within 1/2/3/5/10 m of the 1st:", dict(amb))
print("  ... and 2nd is the opposite side of the same TRC (1/2/3/5 m):", dict(pair_amb))
print("total time %.2fs" % (time.time() - t0))

# distribution of nearest side street names (top)
c = collections.Counter(ds[0][1].props["NOM_VOIE"] for _, _, ds in results if ds)
print("top snapped streets:", c.most_common(8))
