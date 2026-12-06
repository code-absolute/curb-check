#!/usr/bin/env python3
"""Encodes the prototype bundle as a compact length-delimited binary and measures it."""
import gzip, hashlib, os, random, statistics, struct, sys, time, resource
sys.path.insert(0, os.path.dirname(__file__))
import dataset

OUT = '/private/var/folders/04/xrcjfvmn6mv9tkqkbg08lx2r0000gn/T/opencode/curbcheck.bin'
d = dataset.load()


def put_str(out, s):
    b = s.encode('utf-8')
    dataset.put_uvar(out, len(b))
    out += b


def encode():
    out = bytearray()
    out += b'CCB1'
    out.append(1)                       # schemaVersion
    put_str(out, '2026-12-04')           # datasetVersion
    put_str(out, '2026-12-04T00:00:00Z')  # builtAt (fixed from extract)
    out.append(1)                       # parserVersion
    # borough table
    dataset.put_uvar(out, len(d['boroughs']))
    for b in d['boroughs']:
        put_str(out, b)
        out.append(1 if b.strip() in dataset.COVERED else 0)
    # street table
    dataset.put_uvar(out, len(d['streets']))
    for n, t in d['streets']:
        put_str(out, n); put_str(out, t)
    # rule table
    dataset.put_uvar(out, len(d['rules']))
    for text, (proh, exc, limit, windows) in zip(d['texts'], d['rules']):
        put_str(out, text)
        out.append(proh); out.append(exc)
        dataset.put_uvar(out, limit)
        out.append(len(windows))
        for w in windows:
            out.append(w[0])
            dataset.put_uvar(out, w[1]); dataset.put_uvar(out, w[2])
            dataset.put_uvar(out, w[3]); dataset.put_uvar(out, w[4])
    # panels, sorted by pole
    panels = sorted(d['panels'])
    dataset.put_uvar(out, len(panels))
    pp = 0
    for pole, rule, arrow in panels:
        dataset.put_uvar(out, pole - pp); pp = pole
        dataset.put_uvar(out, rule)
        out.append(arrow)
    # segments
    dataset.put_uvar(out, len(d['segments']))
    for s in d['segments']:
        dataset.put_uvar(out, s['pole'])
        dataset.put_uvar(out, s['street'])
        flags = (s['side'] & 1) | ((s['borough'] & 0x3F) << 1)
        out.append(flags)
        dataset.put_uvar(out, s['start_cross'] + 1)
        dataset.put_uvar(out, s['end_cross'] + 1)
        out += dataset.geom_blob(s['geom'])
    return bytes(out)


def decode(buf):
    pos = 0
    assert buf[:4] == b'CCB1'; pos = 4
    pos += 1
    def get_str():
        nonlocal pos
        n, pos = dataset.get_uvar(buf, pos)
        s = buf[pos:pos + n].decode(); pos += n
        return s
    dv = get_str(); ba = get_str(); pos += 1
    nb, pos = dataset.get_uvar(buf, pos)
    boroughs = []
    for _ in range(nb):
        name = get_str(); cov = buf[pos]; pos += 1
        boroughs.append((name, cov))
    ns, pos = dataset.get_uvar(buf, pos)
    streets = []
    for _ in range(ns):
        streets.append((get_str(), get_str()))
    nr, pos = dataset.get_uvar(buf, pos)
    rules = []
    for _ in range(nr):
        text = get_str(); proh = buf[pos]; exc = buf[pos + 1]; pos += 2
        limit, pos = dataset.get_uvar(buf, pos)
        nw = buf[pos]; pos += 1
        for _ in range(nw):
            pos += 1
            for _ in range(4):
                _, pos = dataset.get_uvar(buf, pos)
        rules.append((text, proh, exc, limit))
    np_, pos = dataset.get_uvar(buf, pos)
    panels = []
    pole = 0
    for _ in range(np_):
        dp, pos = dataset.get_uvar(buf, pos); pole += dp
        rule, pos = dataset.get_uvar(buf, pos)
        arrow = buf[pos]; pos += 1
        panels.append((pole, rule, arrow))
    nseg, pos = dataset.get_uvar(buf, pos)
    segs = []
    for _ in range(nseg):
        pole, pos = dataset.get_uvar(buf, pos)
        street, pos = dataset.get_uvar(buf, pos)
        flags = buf[pos]; pos += 1
        sc, pos = dataset.get_uvar(buf, pos)
        ec, pos = dataset.get_uvar(buf, pos)
        geom, pos = decode_geom(buf, pos)
        segs.append((pole, street, flags & 1, flags >> 1, sc, ec, geom))
    assert pos == len(buf), (pos, len(buf))
    return segs


def decode_geom(buf, pos):
    n, pos = dataset.get_uvar(buf, pos)
    pts = []; px = py = 0
    for _ in range(n):
        dx, pos = dataset.get_var(buf, pos); dy, pos = dataset.get_var(buf, pos)
        px += dx; py += dy
        pts.append((px, py))
    return pts, pos


t = time.time(); buf = encode(); enc = time.time() - t
open(OUT, 'wb').write(buf)
print('binary bytes', len(buf), f'({len(buf)/1e6:.2f} MB)', 'encode', round(enc, 2), 's')
print('binary gzip -9 bytes', len(gzip.compress(buf, 9)), f'({len(gzip.compress(buf,9))/1e6:.2f} MB)')
t = time.time(); segs = decode(buf); dec = time.time() - t
print('decode', round(dec, 3), 's', 'segments', len(segs))
print('deterministic', hashlib.sha256(buf).hexdigest() == hashlib.sha256(encode()).hexdigest(),
      hashlib.sha256(buf).hexdigest()[:16])
print('rss MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)

# In-memory packed R-tree (STR) over segment bboxes, built at decode.
def build_index(segs):
    items = []
    for i, s in enumerate(segs):
        xs = [p[0] for p in s[6]]; ys = [p[1] for p in s[6]]
        items.append((min(xs), min(ys), max(xs), max(ys), i))
    # STR packing, fanout 16 -> leaves then one root level
    items.sort(key=lambda it: it[0])
    fan = 16
    leaves = []
    for k in range(0, len(items), fan):
        chunk = items[k:k + fan]
        leaves.append((min(c[0] for c in chunk), min(c[1] for c in chunk),
                       max(c[2] for c in chunk), max(c[3] for c in chunk),
                       chunk))
    leaves.sort(key=lambda it: it[1])
    nodes = []
    for k in range(0, len(leaves), fan):
        chunk = leaves[k:k + fan]
        nodes.append((min(c[0] for c in chunk), min(c[1] for c in chunk),
                      max(c[2] for c in chunk), max(c[3] for c in chunk), chunk))
    return nodes

t = time.time(); index = build_index(segs); bi = time.time() - t
print('index build', round(bi, 3), 's', 'root nodes', len(index))

def query_point(px, py):
    out = []
    for node in index:
        if node[0] <= px <= node[2] and node[1] <= py <= node[3]:
            for leaf in node[4]:
                if leaf[0] <= px <= leaf[2] and leaf[1] <= py <= leaf[3]:
                    for it in leaf[4]:
                        if it[0] <= px <= it[2] and it[1] <= py <= it[3]:
                            out.append(it[4])
    return out

def query_viewport(minx, miny, maxx, maxy):
    out = []
    for node in index:
        if node[0] <= maxx and node[2] >= minx and node[1] <= maxy and node[3] >= miny:
            for leaf in node[4]:
                if leaf[0] <= maxx and leaf[2] >= minx and leaf[1] <= maxy and leaf[3] >= miny:
                    for it in leaf[4]:
                        if it[0] <= maxx and it[2] >= minx and it[1] <= maxy and it[3] >= miny:
                            out.append(it[4])
    return out

random.seed(7)
mids = [s[6][len(s[6]) // 2] for s in segs]
t = time.time()
for _ in range(2000):
    cx, cy = random.choice(mids)
    r = query_point(cx, cy)
dt = time.time() - t
print('point query mean us', round(dt / 2000 * 1e6, 1), 'mean candidates', round(sum(len(query_point(*random.choice(mids))) for _ in range(100)) / 100, 1))
t = time.time()
for _ in range(1000):
    cx, cy = random.choice(mids)
    r = query_viewport(cx - 5000, cy - 4500, cx + 5000, cy + 4500)
vt = time.time() - t
print('viewport 1km mean us', round(vt / 1000 * 1e6, 1), 'mean rows', round(sum(len(query_viewport(cx - 5000, cy - 4500, cx + 5000, cy + 4500)) for cx, cy in [random.choice(mids) for _ in range(50)]) / 50, 1))
