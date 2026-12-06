import collections
import sys

sys.path.insert(0, ".")
from geometry import load_sides, Grid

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


ends = []
for k, ss in trc.items():
    for which in (0, 1):
        # the two sides of a TRC are digitised in opposite directions, so the
        # start of one corresponds to the end of the other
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
print("total end clusters:", len(clusters), "of", len(ends), "TRC ends")

# classify clusters by number of TRC ends and names
cat = collections.Counter()
for v in clusters.values():
    names = {trc[ends[i][2]][0].props["NOM_VOIE"] for i in v}
    cat[(len(v), len(names))] += 1
print("cluster (n_ends, n_names) histogram:")
for k, c in sorted(cat.items()):
    print("  ", k, c)

# examples of size-2 same-name clusters: are the two TRCs consecutive fragments?
shown = 0
for v in clusters.values():
    if len(v) != 2:
        continue
    names = {trc[ends[i][2]][0].props["NOM_VOIE"] for i in v}
    if len(names) != 1:
        continue
    k1, w1 = ends[v[0]][2], ends[v[0]][3]
    k2, w2 = ends[v[1]][2], ends[v[1]][3]
    if k1 == k2:
        continue
    s1 = trc[k1][0]
    s2 = trc[k2][0]
    print("example", s1.props["NOM_VOIE"], "TRC", k1, "end", w1, "addr", s1.props["DEBUT_ADRESSE"], s1.props["FIN_ADRESSE"],
          "| TRC", k2, "end", w2, "addr", s2.props["DEBUT_ADRESSE"], s2.props["FIN_ADRESSE"])
    shown += 1
    if shown >= 6:
        break
