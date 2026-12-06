#!/usr/bin/env python3
"""Builds the prototype bundle as a SQLite asset and measures size, queries and determinism."""
import hashlib, os, random, sqlite3, statistics, sys, time, resource
sys.path.insert(0, os.path.dirname(__file__))
import dataset

OUT = '/private/var/folders/04/xrcjfvmn6mv9tkqkbg08lx2r0000gn/T/opencode/curbcheck.sqlite'
OUT2 = OUT + '.2'

d = dataset.load()
print('python sqlite', sqlite3.sqlite_version)


def build(path):
    if os.path.exists(path):
        os.remove(path)
    db = sqlite3.connect(path)
    db.executescript('''
        PRAGMA page_size=4096;
        PRAGMA journal_mode=OFF;
        PRAGMA synchronous=OFF;
        CREATE TABLE manifest(key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
        CREATE TABLE borough(id INTEGER PRIMARY KEY, name TEXT NOT NULL, covered INTEGER NOT NULL);
        CREATE TABLE street(id INTEGER PRIMARY KEY, name TEXT NOT NULL, type TEXT NOT NULL);
        CREATE TABLE rule(id INTEGER PRIMARY KEY, text TEXT NOT NULL, prohibition INTEGER NOT NULL,
                          exceptions INTEGER NOT NULL, max_stay INTEGER NOT NULL, windows BLOB NOT NULL);
        CREATE TABLE pole(id INTEGER PRIMARY KEY, lon INTEGER NOT NULL, lat INTEGER NOT NULL);
        CREATE TABLE panel(id INTEGER PRIMARY KEY, pole_id INTEGER NOT NULL, rule_id INTEGER NOT NULL,
                           arrow INTEGER NOT NULL);
        CREATE TABLE segment(id INTEGER PRIMARY KEY, pole_id INTEGER NOT NULL, street_id INTEGER NOT NULL,
                             side INTEGER NOT NULL, borough_id INTEGER NOT NULL,
                             start_cross INTEGER NOT NULL, end_cross INTEGER NOT NULL,
                             min_x INTEGER NOT NULL, min_y INTEGER NOT NULL,
                             max_x INTEGER NOT NULL, max_y INTEGER NOT NULL, geom BLOB NOT NULL);
        CREATE INDEX panel_pole ON panel(pole_id);
        CREATE INDEX segment_pole ON segment(pole_id);
    ''')
    db.execute('INSERT INTO manifest VALUES (?,?)', ('schemaVersion', '1'))
    db.execute('INSERT INTO manifest VALUES (?,?)', ('datasetVersion', '2026-12-04'))
    db.execute('INSERT INTO manifest VALUES (?,?)', ('builtAt', '2026-12-04T00:00:00Z'))
    db.execute('INSERT INTO manifest VALUES (?,?)', ('parserVersion', '1'))
    db.executemany('INSERT INTO borough VALUES (?,?,?)',
                   [(i, b, 1 if b.strip() in dataset.COVERED else 0)
                    for i, b in enumerate(d['boroughs'])])
    db.executemany('INSERT INTO street VALUES (?,?,?)',
                   [(i, n, t) for i, (n, t) in enumerate(d['streets'])])
    import struct
    rule_rows = []
    for i, (text, (proh, exc, limit, windows)) in enumerate(zip(d['texts'], d['rules'])):
        blob = bytearray()
        for w in windows:
            blob += struct.pack('<BHHHH', w[0], w[1], w[2], w[3], w[4])
        rule_rows.append((i, text, proh, exc, limit, bytes(blob)))
    db.executemany('INSERT INTO rule VALUES (?,?,?,?,?,?)', rule_rows)
    db.executemany('INSERT INTO pole VALUES (?,?,?)', d['poles'])
    db.executemany('INSERT INTO panel VALUES (?,?,?,?)',
                   [(i, p, r, a) for i, (p, r, a) in enumerate(d['panels'])])
    rows = []
    for i, s in enumerate(d['segments']):
        x0, y0, x1, y1 = dataset.geom_bbox(s['geom'])
        rows.append((i, s['pole'], s['street'], s['side'], s['borough'],
                     s['start_cross'], s['end_cross'], x0, y0, x1, y1,
                     dataset.geom_blob(s['geom'])))
    db.executemany('INSERT INTO segment VALUES (?,?,?,?,?,?,?,?,?,?,?,?)', rows)
    db.execute('CREATE VIRTUAL TABLE segment_rtree USING rtree(id, min_x, max_x, min_y, max_y)')
    db.execute('INSERT INTO segment_rtree SELECT id,min_x,max_x,min_y,max_y FROM segment')
    db.commit()
    db.execute('VACUUM')
    db.commit()
    db.close()

for path in (OUT, OUT2):
    t = time.time(); build(path); print('build', path, round(time.time() - t, 2), 's')

h1 = hashlib.sha256(open(OUT, 'rb').read()).hexdigest()
h2 = hashlib.sha256(open(OUT2, 'rb').read()).hexdigest()
print('deterministic', h1 == h2, h1[:16])

size = os.path.getsize(OUT)
print('sqlite bytes', size, f'({size/1e6:.2f} MB)')
db = sqlite3.connect(OUT)
print('page_count', db.execute('PRAGMA page_count').fetchone()[0],
      'page_size', db.execute('PRAGMA page_size').fetchone()[0],
      'freelist', db.execute('PRAGMA freelist_count').fetchone()[0])
for row in db.execute("SELECT name, SUM(pgsize) FROM dbstat GROUP BY name ORDER BY 2 DESC LIMIT 12"):
    print('  ', row[0], row[1])

# gzip size
import gzip
gz = gzip.compress(open(OUT, 'rb').read(), 9)
print('sqlite gzip -9 bytes', len(gz), f'({len(gz)/1e6:.2f} MB)')

# Query benchmarks
random.seed(42)
segs = d['segments']
midpoints = []
for s in segs:
    g = s['geom']
    midpoints.append(g[len(g) // 2])

def bench_viewport(n=1000):
    cur = db.cursor()
    times = []
    counts = []
    for _ in range(n):
        cx, cy = random.choice(midpoints)
        minx, maxx = cx - 5000, cx + 5000  # ~500 m in 1e-7 deg
        miny, maxy = cy - 4500, cy + 4500
        t = time.perf_counter()
        rows = cur.execute('''SELECT s.id FROM segment_rtree r JOIN segment s ON s.id = r.id
                              WHERE r.max_x >= ? AND r.min_x <= ? AND r.max_y >= ? AND r.min_y <= ?''',
                           (minx, maxx, miny, maxy)).fetchall()
        times.append(time.perf_counter() - t); counts.append(len(rows))
    return times, counts

def poly_dist2(px, py, geom):
    best = 1e30
    ax, ay = geom[0]
    for bx, by in geom[1:]:
        dx, dy = bx - ax, by - ay
        if dx or dy:
            t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
            t = max(0.0, min(1.0, t))
            qx, qy = ax + t * dx, ay + t * dy
            d2 = (px - qx) ** 2 + (py - qy) ** 2
            if d2 < best: best = d2
        ax, ay = bx, by
    return best

def bench_point(n=1000):
    cur = db.cursor()
    times = []
    hits = 0
    cands = []
    for _ in range(n):
        s = random.choice(segs)
        px, py = random.choice(s['geom'])
        t = time.perf_counter()
        rows = cur.execute('''SELECT s.id, s.geom FROM segment_rtree r JOIN segment s ON s.id = r.id
                              WHERE r.max_x >= ? AND r.min_x <= ? AND r.max_y >= ? AND r.min_y <= ?''',
                           (px, px, py, py)).fetchall()
        best = None
        for sid, blob in rows:
            gg, _ = decode_geom(blob)
            d2 = poly_dist2(px, py, gg)
            if best is None or d2 < best[0]: best = (d2, sid)
        times.append(time.perf_counter() - t)
        cands.append(len(rows))
        if best and best[0] < 100 ** 2: hits += 1
    return times, cands, hits

def decode_geom(blob):
    pos = 0
    n, pos = dataset.get_uvar(blob, pos)
    pts = []; px = py = 0
    for _ in range(n):
        dx, pos = dataset.get_var(blob, pos); dy, pos = dataset.get_var(blob, pos)
        px += dx; py += dy
        pts.append((px, py))
    return pts, pos

# warm
bench_viewport(50); bench_point(50)
for name, fn in (('viewport 1km', bench_viewport), ('point', bench_point)):
    t = time.perf_counter(); res = fn(); total = time.perf_counter() - t
    times = res[0]
    print(name, 'total', round(total, 3), 's for', len(times),
          'mean', round(statistics.mean(times) * 1e6, 1), 'us',
          'p95', round(sorted(times)[int(len(times) * .95)] * 1e6, 1), 'us',
          'rows', round(statistics.mean(res[1]), 1),
          ('hits %d' % res[2]) if len(res) > 2 else '')

print('rss MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)

# open + first query latency in a fresh process
import subprocess
code = '''
import sqlite3, time
t=time.perf_counter(); db=sqlite3.connect(%r); db.execute("SELECT count(*) FROM segment").fetchone(); print(round((time.perf_counter()-t)*1000,2))
''' % OUT
for _ in range(3):
    print('open+first query ms', subprocess.check_output([sys.executable, '-c', code]).decode().strip())
