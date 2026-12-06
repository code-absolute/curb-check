import collections
import math
import sys

sys.path.insert(0, ".")
from geometry import load_sides

RES = "/Users/winnicki/Developer/curb-check/server/src/main/resources/"
sides = load_sides(RES + "mtl_geojson.json", villes={"MTL"})
trc = collections.defaultdict(list)
for s in sides:
    trc[s.props["ID_TRC"]].append(s)


def end_point(s, which):
    if which == 0:
        pts, cl, plen = s.parts[0]
        return pts[0]
    pts, cl, plen = s.parts[-1]
    return pts[-1]


def end_bearing(s, which):
    if which == 0:
        pts, cl, plen = s.parts[0]
        ax, ay = pts[1]
        bx, by = pts[0]
    else:
        pts, cl, plen = s.parts[-1]
        ax, ay = pts[-2]
        bx, by = pts[-1]
    return math.atan2(by - ay, bx - ax)


ends = []
for k, ss in trc.items():
    for which in (0, 1):
        pts = []
        for s in ss:
            w = which if len(ss) == 1 else (which if s is ss[0] else 1 - which)
            pts.append(end_point(s, w))
        x = sum(p[0] for p in pts) / len(pts)
        y = sum(p[1] for p in pts) / len(pts)
        ends.append((x, y, k, which))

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
                        ax, ay = ends[a][:2]
                        bx, by = ends[m][:2]
                        if (ax - bx) ** 2 + (ay - by) ** 2 <= CELL * CELL:
                            union(a, m)

clusters = collections.defaultdict(list)
for i in range(len(ends)):
    clusters[find(i)].append(i)

# for (2,1) clusters, compare COTE matching with distance matching
agree = disagree = 0
examples = []
for v in clusters.values():
    if len(v) != 2:
        continue
    k1, w1 = ends[v[0]][2], ends[v[0]][3]
    k2, w2 = ends[v[1]][2], ends[v[1]][3]
    if k1 == k2:
        continue
    names = {trc[k1][0].props["NOM_VOIE"], trc[k2][0].props["NOM_VOIE"]}
    if len(names) != 1:
        continue
    ss1, ss2 = trc[k1], trc[k2]
    if len(ss1) != 2 or len(ss2) != 2:
        continue
    # side endpoints: (side, which) with which adjusted for opposite digitisation
    def ep(s, which):
        return end_point(s, which)
    # TRC end w1 of ss1: side0 at w1, side1 at 1-w1
    a = [(ss1[0], w1), (ss1[1], 1 - w1)]
    b = [(ss2[0], w2), (ss2[1], 1 - w2)]
    # distance matching
    d_direct = sum(math.dist(ep(s, w), ep(t, u)) for (s, w), (t, u) in zip(a, b))
    d_cross = sum(math.dist(ep(s, w), ep(t, u)) for (s, w), (t, u) in zip(a, reversed(b)))
    dist_match = "direct" if d_direct <= d_cross else "cross"
    cote_match = "direct" if a[0][0].props["COTE"] == b[0][0].props["COTE"] else "cross"
    if dist_match == cote_match:
        agree += 1
    else:
        disagree += 1
        if len(examples) < 5:
            examples.append((a[0][0].props["COTE"], a[1][0].props["COTE"], b[0][0].props["COTE"], b[1][0].props["COTE"],
                             round(d_direct, 1), round(d_cross, 1)))
print("continuation clusters: COTE match == distance match:", agree, "disagree:", disagree)
for e in examples:
    print("  ", e)
