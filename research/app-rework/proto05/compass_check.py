import collections
import math
import sys

sys.path.insert(0, ".")
from geometry import load_sides, to_xy

RES = "/Users/winnicki/Developer/curb-check/server/src/main/resources/"
sides = load_sides(RES + "mtl_geojson.json", villes={"MTL"})
trc = collections.defaultdict(list)
for s in sides:
    trc[s.props["ID_TRC"]].append(s)
pair = {}
for k, ss in trc.items():
    if len(ss) == 2:
        pair[ss[0].idx] = ss[1]
        pair[ss[1].idx] = ss[0]
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

tab = collections.Counter()
for s in sides:
    o = pair.get(s.idx)
    if not o:
        continue
    a = s.props["DEBUT_ADRESSE"]
    if not a:
        continue
    x, y, brg = s.point_at(s.length / 2)
    d, oc, _ = o.nearest(x, y)
    ox, oy, _ = o.point_at(oc)
    nb = math.degrees(math.atan2(-(ox - x), -(oy - y))) % 360
    c = COMPASS[int((nb + 22.5) % 360 // 45)]
    tab[(a % 2, c)] += 1
print("address parity x compass side (MTL sides with an address):")
for parity in (0, 1):
    row = {c: tab[(parity, c)] for c in COMPASS}
    print(" parity", "even" if parity == 0 else "odd ", row)
