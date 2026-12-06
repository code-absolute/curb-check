"""End-to-end curb-segment prototype for one borough (stdlib only).

Pipeline:
  poles -> snap to nearest Geobase side -> build curb chains by joining
  address-range fragments at pure continuation nodes -> split chains at poles,
  geometry gaps and intersections -> attach panels (arrow stub) -> stats + QA.
"""
import collections
import csv
import json
import math
import sys
import time

sys.path.insert(0, ".")
from geometry import load_sides, Grid, to_xy, KX, KY

RES = "/Users/winnicki/Developer/curb-check/server/src/main/resources/"
OUT = "out/"
BOROUGH = sys.argv[1] if len(sys.argv) > 1 else "Le Plateau-Mont-Royal"
EXPORT = "export" in sys.argv
MAX_SNAP = 30.0       # normal snap radius (m)
HARD_SNAP = 100.0     # forced snap radius (m), flagged low confidence
AMBIG_GAP = 2.0       # second side closer than this gap -> ambiguous
MIN_SEG = 2.0         # segments shorter than this at a chain end are absorbed
JOIN_GAP_FLAG = 10.0  # continuation join gap above this is flagged

t0 = time.time()


def pct(v, q):
    return v[min(len(v) - 1, int(q * len(v)))]


def point_in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def borough_at(lon, lat):
    for b in boroughs:
        bx0, by0, bx1, by1 = b["bbox"]
        if not (bx0 <= lon <= bx1 and by0 <= lat <= by1):
            continue
        for poly in b["polys"]:
            if point_in_ring(lon, lat, poly[0]) and not any(point_in_ring(lon, lat, h) for h in poly[1:]):
                return b["name"]
    return None

# --------------------------------------------------------------------------
# 1. poles
# --------------------------------------------------------------------------
poles = {}
with open(RES + "signalisation_stationnement.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["DESCRIPTION_REP"] != "Réel":
            continue
        if BOROUGH != "ALL" and r["NOM_ARROND"] != BOROUGH:
            continue
        pid = r["POTEAU_ID_POT"]
        p = poles.setdefault(pid, {"id": pid, "lon": float(r["Longitude"]), "lat": float(r["Latitude"]),
                                   "panels": [], "borough": r["NOM_ARROND"]})
        p["panels"].append(r)
# merge poles that share the exact same coordinate (same physical post)
by_coord = collections.defaultdict(list)
for p in poles.values():
    by_coord[(p["lon"], p["lat"])].append(p)
merged = {}
for coord, ps in by_coord.items():
    if len(ps) == 1:
        merged[ps[0]["id"]] = ps[0]
    else:
        base = dict(ps[0])
        base["id"] = "+".join(sorted(p["id"] for p in ps))
        base["panels"] = [r for p in ps for r in p["panels"]]
        merged[base["id"]] = base
n_dup_groups = sum(1 for ps in by_coord.values() if len(ps) > 1)
poles = merged
print("[1] borough=%s poles=%d panels=%d duplicate-coordinate groups=%d  (%.2fs)" % (
    BOROUGH, len(poles), sum(len(p["panels"]) for p in poles.values()), n_dup_groups, time.time() - t0))

# --------------------------------------------------------------------------
# 2. sides around the borough
# --------------------------------------------------------------------------
all_sides = load_sides(RES + "mtl_geojson.json", villes={"MTL"})
lons = [p["lon"] for p in poles.values()]
lats = [p["lat"] for p in poles.values()]
pad = 0.004
x0, y0 = to_xy(min(lons) - pad, min(lats) - pad)
x1, y1 = to_xy(max(lons) + pad, max(lats) + pad)

# borough polygons (downloaded, not a pipeline input yet)
BOROUGH_FILE = "data/limites.geojson"
boroughs = []
if BOROUGH != "ALL":
    try:
        bd = json.load(open(BOROUGH_FILE))
        for f in bd["features"]:
            p = f["properties"]
            if p.get("TYPE") != "Arrondissement":
                continue
            geom = f["geometry"]
            polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
            xs = [c[0] for poly in polys for ring in poly for c in ring]
            ys = [c[1] for poly in polys for ring in poly for c in ring]
            boroughs.append({"name": p["NOM"], "polys": polys,
                             "bbox": (min(xs), min(ys), max(xs), max(ys))})
        target = [b for b in boroughs if "".join(b["name"].split()) == "".join(BOROUGH.split())]
        if target:
            bx0, by0, bx1, by1 = target[0]["bbox"]
            x0, y0 = to_xy(bx0 - 0.002, by0 - 0.002)
            x1, y1 = to_xy(bx1 + 0.002, by1 + 0.002)
    except FileNotFoundError:
        pass

sides = []
for s in all_sides:
    if BOROUGH != "ALL":
        xs, ys = [], []
        for pts, cl, plen in s.parts:
            for x, y in pts:
                xs.append(x)
                ys.append(y)
        if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1:
            continue
    sides.append(s)
by_idx = {s.idx: s for s in sides}
trc = collections.defaultdict(list)
for s in sides:
    trc[s.props["ID_TRC"]].append(s)
grid = Grid(sides)
print("[2] sides=%d trc=%d  (%.2fs)" % (len(sides), len(trc), time.time() - t0))

# --------------------------------------------------------------------------
# 3. snap poles
# --------------------------------------------------------------------------
t = time.time()
for p in poles.values():
    px, py = to_xy(p["lon"], p["lat"])
    cand = []
    for s in grid.nearby(px, py, rings=2):
        d, chain, part = s.nearest(px, py)
        if d < HARD_SNAP:
            cand.append((d, s, chain, part))
    cand.sort(key=lambda c: c[0])
    p["cand"] = cand
    if cand:
        d, s, chain, part = cand[0]
        p.update(side=s, chain=chain, dist=d)
        p["ambiguous"] = len(cand) > 1 and cand[1][0] - d < AMBIG_GAP and cand[1][1].idx != s.idx
        p["low_confidence"] = d > MAX_SNAP
    else:
        p.update(side=None, chain=None, dist=None, ambiguous=False, low_confidence=True)
print("[3] snapped=%d unmatched=%d ambiguous=%d low_conf=%d  (%.2fs)" % (
    sum(1 for p in poles.values() if p["side"]),
    sum(1 for p in poles.values() if not p["side"]),
    sum(1 for p in poles.values() if p.get("ambiguous")),
    sum(1 for p in poles.values() if p.get("low_confidence")), time.time() - t))
dists = sorted(p["dist"] for p in poles.values() if p["side"])
print("    snap distance m: p50=%.1f p90=%.1f p95=%.1f p99=%.1f max=%.1f  >10m=%d >20m=%d >30m=%d" % (
    pct(dists, .5), pct(dists, .9), pct(dists, .95), pct(dists, .99), dists[-1],
    sum(1 for d in dists if d > 10), sum(1 for d in dists if d > 20), sum(1 for d in dists if d > 30)))

# --------------------------------------------------------------------------
# 4. continuation nodes and chains
# --------------------------------------------------------------------------
def end_point(s, which):
    if which == 0:
        pts, cl, plen = s.parts[0]
        return pts[0]
    pts, cl, plen = s.parts[-1]
    return pts[-1]


ends = []  # (x, y, trc, which)
for k, ss in trc.items():
    for which in (0, 1):
        pts = []
        for i, s in enumerate(ss):
            w = which if len(ss) == 1 else (which if i == 0 else 1 - which)
            pts.append(end_point(s, w))
        ends.append((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts), k, which))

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

node_names = {}
end_cluster = {}
for root, v in clusters.items():
    node_names[root] = collections.Counter(trc[ends[i][2]][0].props["NOM_VOIE"] for i in v)
    for i in v:
        k, w = ends[i][2], ends[i][3]
        ss = trc[k]
        end_cluster[(ss[0].idx, w)] = root
        if len(ss) == 2:
            end_cluster[(ss[1].idx, 1 - w)] = root


def cross_name(side, w):
    root = end_cluster.get((side.idx, w))
    if root is None:
        return None
    own = side.props["NOM_VOIE"]
    others = [(n, c) for n, c in node_names[root].items() if n != own]
    if not others:
        return None
    others.sort(key=lambda x: -x[1])
    return "+".join(n for n, _ in others)


continuation = {}
join_gaps = []
for root, v in clusters.items():
    if len(v) != 2 or len(node_names[root]) != 1:
        continue
    (k1, w1), (k2, w2) = [(ends[i][2], ends[i][3]) for i in v]
    if k1 == k2:
        continue
    ss1, ss2 = trc[k1], trc[k2]
    if len(ss1) != 2 or len(ss2) != 2:
        continue
    a = [(ss1[0], w1), (ss1[1], 1 - w1)]
    b = [(ss2[0], w2), (ss2[1], 1 - w2)]
    direct = sum(math.dist(end_point(s, w), end_point(t2, u)) for (s, w), (t2, u) in zip(a, b))
    cross = sum(math.dist(end_point(s, w), end_point(t2, u)) for (s, w), (t2, u) in zip(a, reversed(b)))
    if direct <= cross:
        pairs = list(zip(a, b)); gap = direct
    else:
        pairs = list(zip(a, reversed(b))); gap = cross
    join_gaps.append(gap)
    for (sa, wa), (sb, wb) in pairs:
        continuation[(sa.idx, wa)] = (sb.idx, wb)
        continuation[(sb.idx, wb)] = (sa.idx, wa)
join_gaps.sort()
print("[4] end clusters=%d continuation joins=%d gap p50=%.1fm p90=%.1fm max=%.1fm  (%.2fs)" % (
    len(clusters), len(continuation) // 2, join_gaps[len(join_gaps) // 2],
    join_gaps[9 * len(join_gaps) // 10], join_gaps[-1], time.time() - t))


class Chain:
    def __init__(self, pieces):
        self.pieces = pieces  # (side, reversed)
        self.piece_start = []
        total = 0.0
        for s, rev in pieces:
            self.piece_start.append(total)
            total += s.length
        self.length = total

    def locate(self, c):
        c = max(0.0, min(c, self.length))
        for i in range(len(self.pieces) - 1, -1, -1):
            if c >= self.piece_start[i] - 1e-9:
                return i, c - self.piece_start[i]
        return 0, 0.0

    def side_chainage(self, piece_i, side_chainage):
        s, rev = self.pieces[piece_i]
        if rev:
            return self.piece_start[piece_i] + (s.length - side_chainage)
        return self.piece_start[piece_i] + side_chainage

    def point_at(self, c):
        i, local = self.locate(c)
        s, rev = self.pieces[i]
        if rev:
            local = s.length - local
        x, y, brg = s.point_at(local)
        if rev:
            brg = (brg + 180) % 360
        return x, y, brg

    def points_between(self, c1, c2):
        out = []
        x, y, _ = self.point_at(c1)
        out.append((x, y))
        for pi, (s, rev) in enumerate(self.pieces):
            start = self.piece_start[pi]
            end = start + s.length
            lo, hi = max(c1, start), min(c2, end)
            if hi <= lo:
                continue
            if rev:
                slo, shi = s.length - (hi - start), s.length - (lo - start)
            else:
                slo, shi = lo - start, hi - start
            for (pts, cl, plen), pstart in zip(s.parts, s.cum):
                for k in range(len(pts)):
                    sc = pstart + cl[k]
                    if slo < sc < shi:
                        out.append(pts[k])
        x, y, _ = self.point_at(c2)
        out.append((x, y))
        return out


pred = {}
for (sid, w), (tsid, tw) in continuation.items():
    pred[(tsid, tw)] = (sid, w)
chains = []
visited = set()
for s in sides:
    if s.idx in visited:
        continue
    start_w = None
    for w in (0, 1):
        if (s.idx, w) not in pred:
            start_w = w
            break
    if start_w is None:
        continue  # closed loop, handled below
    chain = []
    cur, w = s, start_w
    while True:
        visited.add(cur.idx)
        chain.append((cur, w == 1))
        nxt = continuation.get((cur.idx, 1 - w))
        if not nxt:
            break
        cur = by_idx[nxt[0]]
        w = nxt[1]
        if cur.idx in visited:
            break
    chains.append(chain)
for s in sides:  # closed loops and leftovers
    if s.idx in visited:
        continue
    chain = []
    cur, w = s, 0
    while cur.idx not in visited:
        visited.add(cur.idx)
        chain.append((cur, w == 1))
        nxt = continuation.get((cur.idx, 1 - w))
        if not nxt:
            break
        cur = by_idx[nxt[0]]
        w = nxt[1]
    chains.append(chain)
chain_objs = [Chain(c) for c in chains]
print("[4b] chains=%d sizes=%s  (%.2fs)" % (
    len(chains), collections.Counter(len(c) for c in chains).most_common(5), time.time() - t))

# --------------------------------------------------------------------------
# 5. split chains at poles, geometry gaps and intersections
# --------------------------------------------------------------------------
t = time.time()
segments = []
pole_boundary = {}
split_stats = collections.Counter()
poles_by_side = collections.defaultdict(list)
for p in poles.values():
    if p["side"]:
        poles_by_side[p["side"].idx].append(p)

for ci, ch in enumerate(chain_objs):
    ps = []
    for pi, (s, rev) in enumerate(ch.pieces):
        for p in poles_by_side.get(s.idx, ()):
            ps.append((ch.side_chainage(pi, p["chain"]), p))
    ps.sort(key=lambda x: x[0])
    # hard boundaries at MultiLineString part ends (geometry gaps)
    hard = []
    for pi, (s, rev) in enumerate(ch.pieces):
        for k in range(len(s.parts) - 1):
            local = s.cum[k] + s.parts[k][2]
            hard.append(ch.side_chainage(pi, local))
    bounds = []  # dicts {c, poles, kind}
    for c, p in ps:
        if bounds and c - bounds[-1]["c"] < 1.0:
            bounds[-1]["poles"].append(p)
        else:
            bounds.append({"c": c, "poles": [p], "kind": "pole"})
    for c in hard:
        near = [b for b in bounds if abs(b["c"] - c) < 1.0]
        if near:
            continue
        if c < MIN_SEG or ch.length - c < MIN_SEG:
            continue
        bounds.append({"c": c, "poles": [], "kind": "gap"})
    bounds.sort(key=lambda b: b["c"])
    # clip to ends / absorb tiny first-last segments
    clean = []
    for b in bounds:
        c = b["c"]
        if c < MIN_SEG:
            c = 0.0
            split_stats["clipped"] += 1
        elif ch.length - c < MIN_SEG:
            c = ch.length
            split_stats["clipped"] += 1
        if clean and c - clean[-1]["c"] < 1.0:
            clean[-1]["poles"].extend(b["poles"])
            split_stats["merged"] += 1
        else:
            b["c"] = c
            clean.append(b)
    first_side, first_rev = ch.pieces[0]
    last_side, last_rev = ch.pieces[-1]
    start = {"c": 0.0, "poles": [], "kind": "end",
             "cross": cross_name(first_side, 1 if first_rev else 0)}
    end = {"c": ch.length, "poles": [], "kind": "end",
           "cross": cross_name(last_side, 0 if last_rev else 1)}
    for b in clean:
        if b["c"] <= 1e-9:
            start["poles"].extend(b["poles"])
        elif b["c"] >= ch.length - 1e-9:
            end["poles"].extend(b["poles"])
    boundaries = [start] + [b for b in clean if 0 < b["c"] < ch.length] + [end]
    for b in boundaries:
        for p in b["poles"]:
            pole_boundary[p["id"]] = (ci, b["c"])
    for b1, b2 in zip(boundaries, boundaries[1:]):
        if b2["c"] - b1["c"] < 1e-6:
            continue
        segments.append({
            "chain": ci, "start": b1["c"], "end": b2["c"], "length": b2["c"] - b1["c"],
            "start_poles": b1["poles"], "end_poles": b2["poles"],
            "start_kind": b1["kind"], "end_kind": b2["kind"],
            "cross_start": b1.get("cross"), "cross_end": b2.get("cross"),
        })
print("[5] segments=%d  (%.2fs)" % (len(segments), time.time() - t))
tiled = collections.defaultdict(float)
for seg in segments:
    tiled[seg["chain"]] += seg["length"]
dev = max(abs(tiled[ci] - ch.length) for ci, ch in enumerate(chain_objs))
missing = sum(1 for p in poles.values() if p["side"] and p["id"] not in pole_boundary)
print("    invariant: max |sum(segments) - chain| = %.6f m; poles without a boundary = %d" % (dev, missing))

# --------------------------------------------------------------------------
# 6. compass side per segment (pair-based)
# --------------------------------------------------------------------------
t = time.time()
trc_pair = {}
for k, ss in trc.items():
    if len(ss) == 2:
        trc_pair[ss[0].idx] = ss[1]
        trc_pair[ss[1].idx] = ss[0]
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def compass(bearing):
    return COMPASS[int((bearing + 22.5) % 360 // 45)]


def side_at(ch, c):
    for pi, (s, rev) in enumerate(ch.pieces):
        start = ch.piece_start[pi]
        if c <= start + s.length + 1e-9:
            local = c - start
            return s, pi, (s.length - local if rev else local)
    s, rev = ch.pieces[-1]
    return s, len(ch.pieces) - 1, (0 if rev else s.length)


chain_has_pole = {}
for ci, ch in enumerate(chain_objs):
    chain_has_pole[ci] = any(poles_by_side.get(s.idx) for s, _ in ch.pieces)

for seg in segments:
    ch = chain_objs[seg["chain"]]
    mid = (seg["start"] + seg["end"]) / 2
    x, y, brg = ch.point_at(mid)
    s, pi, sc = side_at(ch, mid)
    other = trc_pair.get(s.idx)
    if other:
        d, oc, opart = other.nearest(x, y)
        ox, oy, _ = other.point_at(oc)
        vx, vy = ox - x, oy - y
        nb = math.degrees(math.atan2(-vx, -vy)) % 360  # outward normal
        seg["side_compass"] = compass(nb)
        seg["side_bearing"] = nb
        seg["side_confidence"] = "pair"
        seg["opposite_width"] = d
    else:
        nb = (brg + 90) % 360 if s.props["COTE"] == "Droite" else (brg - 90) % 360
        seg["side_compass"] = compass(nb)
        seg["side_bearing"] = nb
        seg["side_confidence"] = "cote-fallback"
        seg["opposite_width"] = None
    seg["street"] = s.props["NOM_VOIE"]
    seg["type"] = s.props["TYPE_F"]
    seg["borough"] = BOROUGH if chain_has_pole[seg["chain"]] else None
    seg["borough_polygon"] = borough_at(x / KX, y / KY)
widths = sorted(s["opposite_width"] for s in segments if s["opposite_width"])
print("[6] compass: pair=%d fallback=%d; opposite width p50=%.1fm p99=%.1fm max=%.1fm  (%.2fs)" % (
    sum(1 for s in segments if s["side_confidence"] == "pair"),
    sum(1 for s in segments if s["side_confidence"] != "pair"),
    pct(widths, .5), pct(widths, .99), widths[-1], time.time() - t))

# --------------------------------------------------------------------------
# 7. panel attachment stub
# --------------------------------------------------------------------------
t = time.time()
for seg in segments:
    seg["panels"] = []
    seg["unresolved"] = False
for seg in segments:
    for end in ("start_poles", "end_poles"):
        for p in seg[end]:
            for r in p["panels"]:
                if r["FLECHE_PAN"] == "0":
                    seg["panels"].append((p["id"], r))
                else:
                    seg["unresolved"] = True
n_panels = sum(len(p["panels"]) for p in poles.values())
attached = sum(len(s["panels"]) for s in segments)
# expected occurrences: an arrow-0 panel on an interior boundary attaches to 2 segments, at a chain end to 1
expected = 0
for p in poles.values():
    if not p["side"]:
        continue
    ci, c = pole_boundary.get(p["id"], (None, None))
    at_end = ci is not None and (c < 1e-9 or abs(c - chain_objs[ci].length) < 1e-9)
    for r in p["panels"]:
        if r["FLECHE_PAN"] == "0":
            expected += 1 if at_end else 2
print("[7] panels=%d  arrow-0 attachments=%d expected=%d  unresolved-arrow segments=%d  (%.2fs)" % (
    n_panels, attached, expected, sum(1 for s in segments if s["unresolved"]), time.time() - t))

# --------------------------------------------------------------------------
# 8. stats
# --------------------------------------------------------------------------
seg_lens = sorted(s["length"] for s in segments)
signed = [s for s in segments if s["borough"]]


print("[8] all bbox segments: n=%d total=%.1f km  length p10 %.1f p50 %.1f p90 %.1f p99 %.1f max %.1f" % (
    len(segments), sum(seg_lens) / 1000, pct(seg_lens, .1), pct(seg_lens, .5), pct(seg_lens, .9),
    pct(seg_lens, .99), seg_lens[-1]))
signed_lens = sorted(s["length"] for s in signed)
print("    borough-attributed (chain has a pole): n=%d total=%.1f km p50 %.1f p90 %.1f max %.1f" % (
    len(signed), sum(signed_lens) / 1000, pct(signed_lens, .5), pct(signed_lens, .9), signed_lens[-1]))
print("    attributed segments: no pole at all=%d (%.1f km), >=1 pole=%d (%.1f km), unresolved arrow=%d (%.1f km)" % (
    sum(1 for s in signed if not s["start_poles"] and not s["end_poles"]),
    sum(s["length"] for s in signed if not s["start_poles"] and not s["end_poles"]) / 1000,
    sum(1 for s in signed if s["start_poles"] or s["end_poles"]),
    sum(s["length"] for s in signed if s["start_poles"] or s["end_poles"]) / 1000,
    sum(1 for s in signed if s["unresolved"]), sum(s["length"] for s in signed if s["unresolved"]) / 1000))
multi = [p for p in poles.values() if len(p["panels"]) > 1]
print("    multi-panel poles=%d (max %d panels); clipped-to-end=%d; merged-into-neighbour=%d" % (
    len(multi), max((len(p["panels"]) for p in poles.values()), default=0),
    split_stats["clipped"], split_stats["merged"]))
print("    boundary kinds: %s" % collections.Counter(
    k for s in segments for k in (s["start_kind"], s["end_kind"])).most_common())
if boroughs:
    import unicodedata

    def norm(n):
        return "".join(ch for ch in unicodedata.normalize("NFKD", n or "") if ch.isalnum()).lower()

    in_boro = [s for s in segments if norm(s["borough_polygon"]) == norm(BOROUGH)]
    ext = [s for s in in_boro if not s["borough"]]
    out = [s for s in segments if s["borough"] and norm(s["borough_polygon"]) != norm(BOROUGH)]
    print("    polygon '%s': n=%d total=%.1f km; no pole at all=%d (%.1f km); unresolved=%d (%.1f km)" % (
        BOROUGH, len(in_boro), sum(s["length"] for s in in_boro) / 1000,
        sum(1 for s in in_boro if not s["start_poles"] and not s["end_poles"]),
        sum(s["length"] for s in in_boro if not s["start_poles"] and not s["end_poles"]) / 1000,
        sum(1 for s in in_boro if s["unresolved"]),
        sum(s["length"] for s in in_boro if s["unresolved"]) / 1000))
    print("    pole-attribution vs polygon: in-borough segments missed by pole rule=%d (%.1f km); pole-attributed outside polygon=%d (%.1f km)" % (
        len(ext), sum(s["length"] for s in ext) / 1000,
        len(out), sum(s["length"] for s in out) / 1000))
print("    segments with a named cross street at an end: %d / %d" % (
    sum(1 for s in signed if s["cross_start"] or s["cross_end"]), len(signed)))
print("    unmatched poles: %s" % [(p["id"], round(p["dist"], 1) if p["dist"] else None)
                                   for p in poles.values() if not p["side"]][:10])
print("    low-confidence (>30m, <=100m): %s" % [(p["id"], round(p["dist"], 1))
                                                for p in poles.values() if p["side"] and p["low_confidence"]][:10])

# --------------------------------------------------------------------------
# 9. QA GeoJSON
# --------------------------------------------------------------------------
if EXPORT:
    t = time.time()
    feats = []
    for i, seg in enumerate(segments):
        ch = chain_objs[seg["chain"]]
        pts = [[round(x / KX, 7), round(y / KY, 7)] for x, y in ch.points_between(seg["start"], seg["end"])]
        feats.append({"type": "Feature", "properties": {
            "kind": "segment", "id": i, "street": seg["street"], "type": seg["type"],
            "side": seg["side_compass"], "length": round(seg["length"], 1),
            "panels": len(seg["panels"]), "unresolved": seg["unresolved"],
            "borough": seg["borough"], "borough_polygon": seg["borough_polygon"], "chain": seg["chain"],
            "start_kind": seg["start_kind"], "end_kind": seg["end_kind"],
            "cross_start": seg["cross_start"], "cross_end": seg["cross_end"],
            "confidence": seg["side_confidence"],
        }, "geometry": {"type": "LineString", "coordinates": pts}})
    for p in poles.values():
        props = {"kind": "pole", "id": p["id"], "borough": p["borough"],
                 "dist": round(p["dist"], 1) if p["dist"] is not None else None,
                 "ambiguous": p.get("ambiguous"), "low_confidence": p.get("low_confidence"),
                 "panels": len(p["panels"])}
        feats.append({"type": "Feature", "properties": props,
                      "geometry": {"type": "Point", "coordinates": [p["lon"], p["lat"]]}})
    import os
    os.makedirs(OUT, exist_ok=True)
    name = BOROUGH.replace(" ", "_").replace("–", "-")
    with open(OUT + name + ".geojson", "w") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f)
    print("[9] wrote %s%s.geojson (%d features)  (%.2fs)" % (OUT, name, len(feats), time.time() - t))
print("[10] total %.2fs" % (time.time() - t0))
