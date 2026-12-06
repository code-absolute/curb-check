#!/usr/bin/env python3
"""Builds tiled GeoJSON and a monolithic GeoJSON from the prototype dataset and measures sizes."""
import gzip, json, math, os, random, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import dataset

ROOT = '/private/var/folders/04/xrcjfvmn6mv9tkqkbg08lx2r0000gn/T/opencode/curbcheck-tiles'
d = dataset.load()
SCALE = dataset.SCALE


def lonlat(p):
    return round(p[0] / SCALE, 7), round(p[1] / SCALE, 7)


def tile_of(lon, lat, z):
    n = 1 << z
    x = int((lon + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n)
    return x, y


def feature(s, panels_by_pole):
    name, typ = d['streets'][s['street']]
    bname = d['boroughs'][s['borough']]
    covered = bname.strip() in dataset.COVERED
    sc = d['streets'][s['start_cross']][0] if s['start_cross'] >= 0 else None
    ec = d['streets'][s['end_cross']][0] if s['end_cross'] >= 0 else None
    panels = []
    for pole, rule, arrow in panels_by_pole.get(s['pole'], ()):
        text = d['texts'][rule]
        proh, exc, limit, windows = d['rules'][rule]
        panels.append({
            'pole': pole, 'arrow': arrow, 'text': text,
            'rule': {'prohibition': proh, 'maxStay': limit, 'exceptions': exc,
                     'windows': [list(w) for w in windows]},
        })
    return {
        'type': 'Feature',
        'geometry': {'type': 'LineString',
                     'coordinates': [list(lonlat(p)) for p in s['geom']]},
        'properties': {
            'street': name, 'streetType': typ,
            'side': 'Gauche' if s['side'] == 0 else 'Droite',
            'borough': bname, 'covered': covered,
            'from': sc, 'to': ec,
            'panels': panels,
        },
    }


def build(z, features):
    tiles = {}
    for i, s in enumerate(d['segments']):
        lons = [p[0] / SCALE for p in s['geom']]
        lats = [p[1] / SCALE for p in s['geom']]
        x0, y0 = tile_of(min(lons), max(lats), z)
        x1, y1 = tile_of(max(lons), min(lats), z)
        for tx in range(x0, x1 + 1):
            for ty in range(y0, y1 + 1):
                tiles.setdefault((z, tx, ty), []).append(i)
    total = 0
    counts = []
    for (zz, tx, ty), idxs in tiles.items():
        path = os.path.join(ROOT, str(zz), str(tx))
        os.makedirs(path, exist_ok=True)
        body = json.dumps({'type': 'FeatureCollection',
                           'features': [features[i] for i in idxs]},
                          separators=(',', ':'), ensure_ascii=False).encode()
        open(os.path.join(path, f'{ty}.json'), 'wb').write(body)
        total += len(body)
        counts.append(len(idxs))
    print(f'z{z}: tiles {len(tiles)} features-written {sum(counts)} '
          f'mean per tile {sum(counts)/len(counts):.1f} max {max(counts)} '
          f'bytes {total} ({total/1e6:.2f} MB)')
    # gzip each tile and sum
    gz = 0
    for dp, _, fs in os.walk(os.path.join(ROOT, str(z))):
        for f in fs:
            gz += len(gzip.compress(open(os.path.join(dp, f), 'rb').read(), 9))
    print(f'z{z}: sum of per-tile gzip -9 {gz} ({gz/1e6:.2f} MB)')


panels_by_pole = {}
for p in d['panels']:
    panels_by_pole.setdefault(p[0], []).append(p)
features = [feature(s, panels_by_pole) for s in d['segments']]
for z in (14, 15, 16):
    build(z, features)

# Monolithic geojson
t = time.time()
body = json.dumps({'type': 'FeatureCollection', 'features': features},
                  separators=(',', ':'), ensure_ascii=False).encode()
open(os.path.join(ROOT, 'all.json'), 'wb').write(body)
print('monolithic', len(body), f'({len(body)/1e6:.2f} MB)',
      'gzip', len(gzip.compress(body, 9)), f'({len(gzip.compress(body, 9))/1e6:.2f} MB)',
      'build', round(time.time() - t, 1), 's')

# Determinism: serialise the same tile twice and compare
p = os.path.join(ROOT, '15')
dp, _, fs = next(os.walk(p))
path = os.path.join(dp, fs[0])
data = json.loads(open(path).read())
again = json.dumps(data, separators=(',', ':'), ensure_ascii=False).encode()
print('json deterministic', open(path, 'rb').read() == again)
