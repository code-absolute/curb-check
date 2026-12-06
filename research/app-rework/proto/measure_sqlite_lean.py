#!/usr/bin/env python3
"""Lean SQLite layout: no duplicated bbox, no pole table, WITHOUT ROWID panels, R-tree kept."""
import hashlib, os, random, sqlite3, statistics, struct, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import dataset

OUT = '/private/var/folders/04/xrcjfvmn6mv9tkqkbg08lx2r0000gn/T/opencode/curbcheck-lean.sqlite'
d = dataset.load()


def build(path, rtree=True):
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
        CREATE TABLE panel(pole_id INTEGER NOT NULL, seq INTEGER NOT NULL, rule_id INTEGER NOT NULL,
                           arrow INTEGER NOT NULL, PRIMARY KEY(pole_id, seq)) WITHOUT ROWID;
        CREATE TABLE segment(id INTEGER PRIMARY KEY, pole_id INTEGER NOT NULL, street_id INTEGER NOT NULL,
                             side INTEGER NOT NULL, borough_id INTEGER NOT NULL,
                             start_cross INTEGER NOT NULL, end_cross INTEGER NOT NULL,
                             geom BLOB NOT NULL);
    ''')
    db.execute('INSERT INTO manifest VALUES (?,?)', ('schemaVersion', '1'))
    db.execute('INSERT INTO manifest VALUES (?,?)', ('datasetVersion', '2026-12-04'))
    db.execute('INSERT INTO manifest VALUES (?,?)', ('builtAt', '2026-12-04T00:00:00Z'))
    db.executemany('INSERT INTO borough VALUES (?,?,?)',
                   [(i, b, 1 if b.strip() in dataset.COVERED else 0) for i, b in enumerate(d['boroughs'])])
    db.executemany('INSERT INTO street VALUES (?,?,?)', [(i, n, t) for i, (n, t) in enumerate(d['streets'])])
    rule_rows = []
    for i, (text, (proh, exc, limit, windows)) in enumerate(zip(d['texts'], d['rules'])):
        blob = bytearray()
        for w in windows:
            blob += struct.pack('<BHHHH', *w)
        rule_rows.append((i, text, proh, exc, limit, bytes(blob)))
    db.executemany('INSERT INTO rule VALUES (?,?,?,?,?,?)', rule_rows)
    seq = {}
    panel_rows = []
    for pole, rule, arrow in sorted(d['panels']):
        s = seq.get(pole, 0); seq[pole] = s + 1
        panel_rows.append((pole, s, rule, arrow))
    db.executemany('INSERT INTO panel VALUES (?,?,?,?)', panel_rows)
    rows = []
    bboxes = []
    for i, s in enumerate(d['segments']):
        x0, y0, x1, y1 = dataset.geom_bbox(s['geom'])
        bboxes.append((i, x0, x1, y0, y1))
        rows.append((i, s['pole'], s['street'], s['side'], s['borough'],
                     s['start_cross'], s['end_cross'], dataset.geom_blob(s['geom'])))
    db.executemany('INSERT INTO segment VALUES (?,?,?,?,?,?,?,?)', rows)
    if rtree:
        db.execute('CREATE VIRTUAL TABLE segment_rtree USING rtree(id, min_x, max_x, min_y, max_y)')
        db.executemany('INSERT INTO segment_rtree VALUES (?,?,?,?,?)', bboxes)
    else:
        db.execute('CREATE INDEX segment_min_x ON segment(id, street_id, borough_id)')
    db.commit(); db.execute('VACUUM'); db.commit(); db.close()


for rtree in (True, False):
    p = OUT if rtree else OUT + '.nortree'
    t = time.time(); build(p, rtree)
    print('rtree' if rtree else 'no-rtree', os.path.getsize(p), f'({os.path.getsize(p)/1e6:.2f} MB)',
          'gzip', len(__import__('gzip').compress(open(p, 'rb').read(), 9)) if rtree else '', round(time.time() - t, 2), 's')

# Determinism with same order
build(OUT + '.2', True)
print('deterministic', hashlib.sha256(open(OUT, 'rb').read()).hexdigest() ==
      hashlib.sha256(open(OUT + '.2', 'rb').read()).hexdigest())

# Query benchmark on lean rtree db
db = sqlite3.connect(OUT)
random.seed(42)
mids = [s['geom'][len(s['geom']) // 2] for s in d['segments']]
cur = db.cursor()
times = []
for _ in range(1000):
    cx, cy = random.choice(mids)
    t = time.perf_counter()
    rows = cur.execute('''SELECT s.id FROM segment_rtree r JOIN segment s ON s.id = r.id
                          WHERE r.max_x >= ? AND r.min_x <= ? AND r.max_y >= ? AND r.min_y <= ?''',
                       (cx - 5000, cx + 5000, cy - 4500, cy + 4500)).fetchall()
    times.append(time.perf_counter() - t)
print('viewport mean us', round(statistics.mean(times) * 1e6, 1),
      'p95', round(sorted(times)[950] * 1e6, 1), 'rows', len(rows))
