import csv
import collections
import math
import sys
import time

sys.path.insert(0, ".")
from geometry import load_sides, Grid, to_xy

RES = "/Users/winnicki/Developer/curb-check/server/src/main/resources/"
BOROUGH = sys.argv[1] if len(sys.argv) > 1 else "Le Plateau-Mont-Royal"

poles = {}
with open(RES + "signalisation_stationnement.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["DESCRIPTION_REP"] != "Réel" or r["NOM_ARROND"] != BOROUGH:
            continue
        pid = r["POTEAU_ID_POT"]
        p = poles.setdefault(pid, {"lon": float(r["Longitude"]), "lat": float(r["Latitude"]), "panels": []})
        p["panels"].append(r)

lons = [p["lon"] for p in poles.values()]
lats = [p["lat"] for p in poles.values()]
pad = 0.004
bbox = (min(lons) - pad, min(lats) - pad, max(lons) + pad, max(lats) + pad)
all_sides = load_sides(RES + "mtl_geojson.json", villes={"MTL"})
sides = []
x0, y0 = to_xy(bbox[0], bbox[1])
x1, y1 = to_xy(bbox[2], bbox[3])
for s in all_sides:
    pts = [pt for part, _, _ in s.parts for pt in part]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1:
        continue
    sides.append(s)
grid = Grid(sides)

cross_amb = collections.Counter()
examples = []
for pid, p in poles.items():
    x, y = to_xy(p["lon"], p["lat"])
    ds = []
    for s in grid.nearby(x, y, rings=1):
        d, chain, part = s.nearest(x, y)
        if d < 80:
            ds.append((d, s, chain, part))
    ds.sort(key=lambda t: t[0])
    if len(ds) >= 2:
        gap = ds[1][0] - ds[0][0]
        diff_street = ds[0][1].props["NOM_VOIE"] != ds[1][1].props["NOM_VOIE"]
        if diff_street:
            for th in (1, 2, 3, 5, 10):
                if gap < th:
                    cross_amb[th] += 1
            if gap < 2 and len(examples) < 15:
                examples.append((pid, round(ds[0][0], 1), ds[0][1].props["NOM_VOIE"], ds[0][1].props["COTE"],
                                 round(ds[1][0], 1), ds[1][1].props["NOM_VOIE"], ds[1][1].props["COTE"]))
print("poles whose 2nd side is a DIFFERENT street within gap 1/2/3/5/10 m:", dict(cross_amb))
for e in examples:
    print("  ", e)

# how close is the nearest side end (intersection) for each pole?
near_end = collections.Counter()
for pid, p in poles.items():
    x, y = to_xy(p["lon"], p["lat"])
    ds = []
    for s in grid.nearby(x, y, rings=1):
        d, chain, part = s.nearest(x, y)
        if d < 80:
            ds.append((d, s, chain))
    ds.sort(key=lambda t: t[0])
    if not ds:
        continue
    d, s, chain = ds[0]
    end_dist = min(chain, s.length - chain)
    for th in (2, 5, 10, 15, 20):
        if end_dist < th:
            near_end[th] += 1
print("nearest side and within 2/5/10/15/20 m of one of its ends:", dict(near_end))

# --- pair geometry: distance between the two sides of a TRC ---------------
trc = collections.defaultdict(list)
for s in all_sides:
    trc[s.props["ID_TRC"]].append(s)
widths = []
for k, v in trc.items():
    if len(v) != 2:
        continue
    a, b = v
    # sample 5 points along a, distance to b
    ds = []
    for q in (0.1, 0.3, 0.5, 0.7, 0.9):
        x, y, _ = a.point_at(q * a.length)
        d, _, _ = b.nearest(x, y)
        ds.append(d)
    widths.append(sum(ds) / len(ds))
widths.sort()
print("TRC side-to-side distance (m): p10 %.1f p50 %.1f p90 %.1f p99 %.1f max %.1f" % (
    widths[len(widths) // 10], widths[len(widths) // 2], widths[9 * len(widths) // 10],
    widths[99 * len(widths) // 100], widths[-1]))

# --- side bearing / COTE sanity ------------------------------------------
# For a TRC pair, is the "Droite" side on the right of the direction of travel of the
# increasing-address end? We cannot know direction; just check consistency of COTE vs
# geometry orientation of the other side.
same_dir = 0
opp_dir = 0
for k, v in trc.items():
    if len(v) != 2:
        continue
    a, b = v
    _, _, ba = a.point_at(a.length / 2)
    _, _, bb = b.point_at(b.length / 2)
    diff = abs((ba - bb + 180) % 360 - 180)
    if diff < 30:
        same_dir += 1
    elif diff > 150:
        opp_dir += 1
print("TRC pairs with same-direction geometry:", same_dir, "opposite:", opp_dir, "other:", len(trc) - same_dir - opp_dir)
