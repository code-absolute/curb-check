#!/usr/bin/env python3
"""Prototype curb-segment builder for the bundle-format research ticket.

Reads the committed SIGNALEC CSV and Geobase GeoJSON, snaps sign poles to the
nearest street side, splits each side at pole positions and records the panels
that govern every interval. The output is a logical dataset (pickle) used by
the format measurers; it is deliberately simpler than the real pipeline but
uses the real extract and the real distributions.
"""
import csv, json, math, pickle, sys, collections, time

CSV = 'server/src/main/resources/signalisation_stationnement.csv'
GEO = 'server/src/main/resources/mtl_geojson.json'
OUT = '.scratch/app-rework/research/proto/segments.pkl'

LAT0, LON0 = 45.55, -73.6
MX = math.cos(math.radians(LAT0)) * 111320.0
MY = 110540.0
CELL = 60.0

def proj(lon, lat):
    return ((lon - LON0) * MX, (lat - LAT0) * MY)

def cells_for_bbox(minx, miny, maxx, maxy):
    x0, y0 = int(math.floor(minx / CELL)), int(math.floor(miny / CELL))
    x1, y1 = int(math.floor(maxx / CELL)), int(math.floor(maxy / CELL))
    for cx in range(x0, x1 + 1):
        for cy in range(y0, y1 + 1):
            yield (cx, cy)

def seg_dist2(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return (px - ax) ** 2 + (py - ay) ** 2, 0.0
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    qx, qy = ax + t * dx, ay + t * dy
    return (px - qx) ** 2 + (py - qy) ** 2, t

print('loading geojson...', time.time())
geo = json.load(open(GEO))
features = geo['features']
print('features', len(features))

# Per feature: list of parts, each part a list of (x, y); cumulative lengths.
feat_parts = []
grid = collections.defaultdict(list)
for fi, f in enumerate(features):
    g = f['geometry']
    if g['type'] == 'LineString':
        raw_parts = [g['coordinates']]
    else:
        raw_parts = g['coordinates']
    parts = []
    for part in raw_parts:
        pts = [proj(c[0], c[1]) for c in part]
        if len(pts) < 2:
            continue
        cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        parts.append((pts, cum))
    feat_parts.append(parts)
    for pi, (pts, cum) in enumerate(parts):
        for ei, (a, b) in enumerate(zip(pts, pts[1:])):
            for c in cells_for_bbox(min(a[0], b[0]), min(a[1], b[1]),
                                    max(a[0], b[0]), max(a[1], b[1])):
                grid[c].append((fi, pi, ei))

print('grid cells', len(grid), time.time())

# Load real panels.
rows = list(csv.DictReader(open(CSV, encoding='utf-8-sig')))
reel = [r for r in rows if r['DESCRIPTION_REP'] == 'Réel']
by_pole = collections.OrderedDict()
for r in reel:
    by_pole.setdefault(r['POTEAU_ID_POT'], []).append(r)

poles = {}
for pid, panels in by_pole.items():
    lon = float(panels[0]['Longitude']); lat = float(panels[0]['Latitude'])
    poles[pid] = (proj(lon, lat), lon, lat, panels)
print('poles', len(poles), time.time())

# Snap each pole to nearest street side.
pole_side = {}
ambiguous = 0
for n, (pid, (p, lon, lat, panels)) in enumerate(poles.items()):
    px, py = p
    cand = set()
    for cx in range(int(math.floor(px / CELL)) - 1, int(math.floor(px / CELL)) + 2):
        for cy in range(int(math.floor(py / CELL)) - 1, int(math.floor(py / CELL)) + 2):
            cand.update(grid.get((cx, cy), ()))
    best = None
    near = []
    for fi, pi, ei in cand:
        pts, cum = feat_parts[fi][pi]
        ax, ay = pts[ei]; bx, by = pts[ei + 1]
        d2, t = seg_dist2(px, py, ax, ay, bx, by)
        if best is None or d2 < best[0]:
            best = (d2, fi, pi, ei, t)
        if d2 < 30.0 ** 2:
            near.append((d2, fi))
    if best is not None and best[0] < 30.0 ** 2:
        sides = {fi for _, fi in near}
        if len(sides) > 1:
            ambiguous += 1
        pole_side[pid] = (best[1], best[2], best[3], best[4], math.sqrt(best[0]))
print('assigned', len(pole_side), 'ambiguous', ambiguous, time.time())

# Group poles by feature part and position along the part.
by_feat = collections.defaultdict(list)
for pid, (fi, pi, ei, t, dist) in pole_side.items():
    pts, cum = feat_parts[fi][pi]
    s = cum[ei] + t * (cum[ei + 1] - cum[ei])
    by_feat[(fi, pi)].append((s, pid))

# Endpoint -> street name index for cross streets.
endpoint_grid = collections.defaultdict(list)
for fi, f in enumerate(features):
    if not feat_parts[fi]:
        continue
    for pi, (pts, cum) in enumerate(feat_parts[fi]):
        for which, pt in ((0, pts[0]), (1, pts[-1])):
            for c in cells_for_bbox(pt[0], pt[1], pt[0], pt[1]):
                endpoint_grid[c].append((fi, pt))

def cross_street(x, y, own_fi):
    best = None
    for cx in range(int(math.floor(x / CELL)) - 1, int(math.floor(x / CELL)) + 2):
        for cy in range(int(math.floor(y / CELL)) - 1, int(math.floor(y / CELL)) + 2):
            for fi, pt in endpoint_grid.get((cx, cy), ()):
                if fi == own_fi:
                    continue
                d = math.hypot(pt[0] - x, pt[1] - y)
                if d < 25.0 and (best is None or d < best[0]):
                    best = (d, fi)
    return best[1] if best else None

# Build segments.
streets = []          # (name, type)
street_idx = {}
boroughs = []         # names
borough_idx = {}
rule_groups = []      # tuple of panel ids
rule_group_idx = {}
panel_rows = []       # (pole_id, panel_text, arrow, lon, lat)
panel_idx = {}
segments = []

def street_ref(fi):
    p = features[fi]['properties']
    key = (p['NOM_VOIE'], p['TYPE_F'])
    if key not in street_idx:
        street_idx[key] = len(streets); streets.append(key)
    return street_idx[key]

def borough_ref(name):
    name = name.strip()
    if name not in borough_idx:
        borough_idx[name] = len(boroughs); boroughs.append(name)
    return borough_idx[name]

def panel_ref(pid, r):
    key = (pid, r['PANNEAU_ID_PAN'])
    if key not in panel_idx:
        panel_idx[key] = len(panel_rows)
        panel_rows.append((pid, r['DESCRIPTION_RPA'], r['FLECHE_PAN'],
                           float(r['Longitude']), float(r['Latitude'])))
    return panel_idx[key]

def group_ref(panel_ids):
    key = tuple(panel_ids)
    if key not in rule_group_idx:
        rule_group_idx[key] = len(rule_groups); rule_groups.append(key)
    return rule_group_idx[key]

t0 = time.time()
for (fi, pi), plist in by_feat.items():
    pts, cum = feat_parts[fi][pi]
    plist.sort()
    # dedupe same s (same physical pole listed twice)
    merged = []
    for s, pid in plist:
        if merged and abs(merged[-1][0] - s) < 0.5:
            if pid not in merged[-1][1]:
                merged[-1][1].append(pid)
        else:
            merged.append((s, [pid]))
    bounds = [0.0] + [s for s, _ in merged] + [cum[-1]]
    # panels governing each interval: pole at the start bound; before first
    # pole and after last pole inherit the nearest pole.
    def panels_at(k):
        # interval k is [bounds[k], bounds[k+1]]
        if k < len(merged):
            pids = merged[k][1]
        else:
            pids = merged[-1][1]
        out = []
        for pid in pids:
            for r in by_pole[pid]:
                out.append(panel_ref(pid, r))
        return sorted(out)
    last_group = None
    last_start = 0.0
    for k in range(len(bounds) - 1):
        g = group_ref(panels_at(k))
        # merge with previous interval when the rule set is unchanged
        if segments and last_group == g and segments[-1]['street'] == street_ref(fi) \
                and segments[-1]['side'] == features[fi]['properties']['COTE'] \
                and abs(segments[-1]['end_s'] - bounds[k]) < 1e-6:
            segments[-1]['end_s'] = bounds[k + 1]
            continue
        # geometry substring
        a, b = bounds[k], bounds[k + 1]
        geom = []
        # find point at distance a
        def point_at(dist):
            for i in range(len(pts) - 1):
                if cum[i] <= dist <= cum[i + 1]:
                    seg = cum[i + 1] - cum[i]
                    t = 0.0 if seg == 0 else (dist - cum[i]) / seg
                    return [pts[i][0] + t * (pts[i + 1][0] - pts[i][0]),
                            pts[i][1] + t * (pts[i + 1][1] - pts[i][1])], i
            return list(pts[-1]), len(pts) - 2
        pa, ia = point_at(a)
        pb, ib = point_at(b)
        geom = [pa] + [list(pts[i]) for i in range(ia + 1, ib + 1)] + [pb]
        # dedupe consecutive
        ded = []
        for q in geom:
            if not ded or math.hypot(q[0] - ded[-1][0], q[1] - ded[-1][1]) > 1e-6:
                ded.append(q)
        # governing pole borough
        pids = merged[k][1] if k < len(merged) else merged[-1][1]
        bname = ''
        for pid in pids:
            for r in by_pole[pid]:
                if r['NOM_ARROND'].strip():
                    bname = r['NOM_ARROND']; break
            if bname: break
        cs = cross_street(pa[0], pa[1], fi)
        ce = cross_street(pb[0], pb[1], fi)
        segments.append(dict(
            street=street_ref(fi), side=features[fi]['properties']['COTE'],
            borough=borough_ref(bname), start_cross=street_ref(cs) if cs is not None else -1,
            end_cross=street_ref(ce) if ce is not None else -1,
            group=g, geom=ded, start_s=a, end_s=b))
        last_group = g
print('segments', len(segments), 'panel rows', len(panel_rows),
      'groups', len(rule_groups), 'streets', len(streets),
      'boroughs', len(boroughs), 'build', time.time() - t0)

# Stats
coords = sum(len(s['geom']) for s in segments)
print('total coords across segments', coords)
print('panels per group', collections.Counter(len(g) for g in rule_groups).most_common(5))
print('segments per group', len(segments) / max(1, len(rule_groups)))
print('borough distribution', collections.Counter(boroughs[s['borough']] for s in segments).most_common(8))

pickle.dump(dict(segments=segments, streets=streets, boroughs=boroughs,
                 rule_groups=rule_groups, panel_rows=panel_rows,
                 features_count=len(features)), open(OUT, 'wb'))
print('wrote', OUT, time.time())
