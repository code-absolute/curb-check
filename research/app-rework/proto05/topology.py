import csv
import collections
import math
import sys

sys.path.insert(0, ".")
from geometry import load_sides, to_xy

RES = "/Users/winnicki/Developer/curb-check/server/src/main/resources/"
sides = load_sides(RES + "mtl_geojson.json", villes={"MTL"})

# --- TRC ends: midpoint of the endpoints of the two sides -----------------
trc = collections.defaultdict(list)
for s in sides:
    trc[s.props["ID_TRC"]].append(s)


def end_point(s, which):
    """which=0 start, 1 end, in xy."""
    if which == 0:
        pts, cl, plen = s.parts[0]
        return pts[0]
    pts, cl, plen = s.parts[-1]
    return pts[-1]


ends = []  # (x, y, trc, which)
for k, ss in trc.items():
    for which in (0, 1):
        pts = [end_point(s, which) for s in ss]
        x = sum(p[0] for p in pts) / len(pts)
        y = sum(p[1] for p in pts) / len(pts)
        ends.append((x, y, k, which))

# cluster ends with a grid at 12 m
CELL = 12.0
buckets = collections.defaultdict(list)
for i, (x, y, k, w) in enumerate(ends):
    buckets[(int(x // CELL), int(y // CELL))].append(i)
parent = list(range(len(ends)))


def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra


for (i, j), members in buckets.items():
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            for m in buckets.get((i + di, j + dj), ()):
                for a in members:
                    if a < m:
                        ax, ay = ends[a][0], ends[a][1]
                        bx, by = ends[m][0], ends[m][1]
                        if (ax - bx) ** 2 + (ay - by) ** 2 <= CELL * CELL:
                            union(a, m)

clusters = collections.defaultdict(list)
for i in range(len(ends)):
    clusters[find(i)].append(i)

sizes = collections.Counter(len(v) for v in clusters.values())
print("end clusters:", len(clusters), "cluster size histogram:", sizes.most_common())
# names per cluster
multi_name = collections.Counter()
for v in clusters.values():
    names = {trc[ends[i][2]][0].props["NOM_VOIE"] for i in v}
    multi_name[len(names)] += 1
print("distinct street names per end cluster:", multi_name.most_common())

# --- do TRC ends lie inside another side? --------------------------------
# sample side interiors and check clusters within 10 m (excluding own ends)
from geometry import Grid

grid = Grid(sides, cell_m=30)
inside = collections.Counter()
examples = []
for s in sides:
    if s.length < 30:
        continue
    for q in (0.25, 0.5, 0.75):
        x, y, _ = s.point_at(q * s.length)
        # nearest other TRC end cluster
        best = (1e9, None)
        for o in grid.nearby(x, y, rings=2):
            if o.props["ID_VOIE"] == s.props["ID_VOIE"]:
                continue
            d, chain, part = o.nearest(x, y)
            if d < best[0]:
                best = (d, o)
        for th in (5, 10, 15):
            if best[0] < th:
                inside[th] += 1
        if best[0] < 5 and len(examples) < 10:
            examples.append((s.props["NOM_VOIE"], round(best[0], 1), best[1].props["NOM_VOIE"], round(s.length, 1)))
print("side interior samples within 5/10/15 m of another TRC:", dict(inside))
for e in examples:
    print("  ", e)

# --- MultiLineString part gaps ------------------------------------------
ml = [s for s in sides if len(s.parts) > 1]
gaps = []
for s in ml:
    for a, b in zip(s.parts, s.parts[1:]):
        ax, ay = a[0][-1]
        bx, by = b[0][0]
        gaps.append(math.hypot(ax - bx, ay - by))
gaps.sort()
print("MLS part gaps (m): n=%d p50 %.1f p90 %.1f max %.1f; <5m %d" % (
    len(gaps), gaps[len(gaps) // 2], gaps[9 * len(gaps) // 10], gaps[-1], sum(1 for g in gaps if g < 5)))
