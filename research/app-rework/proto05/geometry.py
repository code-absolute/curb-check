"""Shared geometry helpers for the curb-segment prototype (stdlib only)."""
import json
import math

R = 6371000.0
LAT0 = 45.55
KX = math.pi / 180.0 * R * math.cos(math.radians(LAT0))  # m per degree lon
KY = math.pi / 180.0 * R                                # m per degree lat


def to_xy(lon, lat):
    return lon * KX, lat * KY


def seg_dist2(px, py, ax, ay, bx, by):
    """Squared distance point->segment and parameter t clamped to [0,1]."""
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return (px - ax) ** 2 + (py - ay) ** 2, 0.0
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    if t < 0:
        t = 0.0
    elif t > 1:
        t = 1.0
    qx, qy = ax + t * dx, ay + t * dy
    return (px - qx) ** 2 + (py - qy) ** 2, t


def line_parts(feature):
    g = feature["geometry"]
    if g["type"] == "LineString":
        return [g["coordinates"]]
    return g["coordinates"]


class Side:
    __slots__ = ("idx", "props", "parts", "cum", "length")

    def __init__(self, idx, feature):
        self.idx = idx
        self.props = feature["properties"]
        self.parts = []  # list of (points_xy, cumulative_lengths, part_length)
        self.cum = []    # part start chainages
        total = 0.0
        for part in line_parts(feature):
            pts = [to_xy(c[0], c[1]) for c in part]
            cl = [0.0]
            for a, b in zip(pts, pts[1:]):
                cl.append(cl[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
            self.cum.append(total)
            self.parts.append((pts, cl, cl[-1]))
            total += cl[-1]
        self.length = total

    def point_at(self, chainage):
        """Return (x, y, bearing_deg) at a chainage along the side."""
        for (pts, cl, plen), start in zip(self.parts, self.cum):
            if chainage <= start + plen + 1e-9:
                c = max(0.0, chainage - start)
                # find segment
                lo, hi = 0, len(cl) - 1
                while lo < hi - 1:
                    mid = (lo + hi) // 2
                    if cl[mid] <= c:
                        lo = mid
                    else:
                        hi = mid
                t = 0.0 if cl[hi] == cl[lo] else (c - cl[lo]) / (cl[hi] - cl[lo])
                ax, ay = pts[lo]
                bx, by = pts[hi]
                x = ax + t * (bx - ax)
                y = ay + t * (by - ay)
                brg = math.degrees(math.atan2(bx - ax, by - ay)) % 360.0
                return x, y, brg
        pts, cl, plen = self.parts[-1]
        ax, ay = pts[-2]
        bx, by = pts[-1]
        return bx, by, math.degrees(math.atan2(bx - ax, by - ay)) % 360.0

    def nearest(self, px, py):
        """Return (dist, chainage, part_idx) of nearest point on side."""
        best = (float("inf"), 0.0, 0)
        for pi, ((pts, cl, plen), start) in enumerate(zip(self.parts, self.cum)):
            for i in range(len(pts) - 1):
                ax, ay = pts[i]
                bx, by = pts[i + 1]
                d2, t = seg_dist2(px, py, ax, ay, bx, by)
                if d2 < best[0]:
                    c = start + cl[i] + t * (cl[i + 1] - cl[i])
                    best = (d2, c, pi)
        return math.sqrt(best[0]), best[1], best[2]


def load_sides(path, villes=None):
    data = json.load(open(path))
    sides = []
    for i, f in enumerate(data["features"]):
        if villes and f["properties"]["NOM_VILLE"] not in villes:
            continue
        sides.append(Side(i, f))
    return sides


class Grid:
    """Bucket index over side polyline segments keyed by a metre grid."""

    def __init__(self, sides, cell_m=200.0):
        self.cell = cell_m
        self.buckets = {}
        for s in sides:
            for pi, (pts, cl, plen) in enumerate(s.parts):
                for i in range(len(pts) - 1):
                    ax, ay = pts[i]
                    bx, by = pts[i + 1]
                    for key in self._cells_for_bbox(ax, ay, bx, by):
                        self.buckets.setdefault(key, []).append((s, i))

    def _cells_for_bbox(self, ax, ay, bx, by):
        c = self.cell
        x0, x1 = sorted((ax, bx))
        y0, y1 = sorted((ay, by))
        i0, i1 = int(math.floor(x0 / c)), int(math.floor(x1 / c))
        j0, j1 = int(math.floor(y0 / c)), int(math.floor(y1 / c))
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                yield (i, j)

    def nearby(self, x, y, rings=1):
        c = self.cell
        i0, j0 = int(math.floor(x / c)), int(math.floor(y / c))
        seen = set()
        for i in range(i0 - rings, i0 + rings + 1):
            for j in range(j0 - rings, j0 + rings + 1):
                for item in self.buckets.get((i, j), ()):
                    sid = item[0].idx
                    if sid not in seen:
                        seen.add(sid)
                        yield item[0]
