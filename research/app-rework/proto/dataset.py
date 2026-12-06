#!/usr/bin/env python3
"""Normalises the prototype segment dataset and provides shared encoding helpers."""
import pickle, re, math

LAT0, LON0 = 45.55, -73.6
MX = math.cos(math.radians(LAT0)) * 111320.0
MY = 110540.0
SCALE = 10_000_000  # 1e-7 degrees

COVERED = {
    'Ahuntsic - Cartierville', 'Ville-Marie', 'Mercier - Hochelaga-Maisonneuve',
    'Le Plateau-Mont-Royal', 'Rosemont - La Petite-Patrie',
    'Côte-des-Neiges - Notre-Dame-de-Grâce', 'Le Sud-Ouest',
    'Rivière-des-Prairies - Pointe-aux-Trembles',
    'Villeray - Saint-Michel - Parc-Extension', 'Anjou', 'Outremont',
    'Montréal-Nord', 'Lachine',
}

MONTHS = {'JANV': 1, 'FEVR': 2, 'MARS': 3, 'AVRIL': 4, 'MAI': 5, 'JUIN': 6,
          'JUIL': 7, 'AOUT': 8, 'SEPT': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12,
          'JANVIER': 1, 'FÉVRIER': 2, 'AVRIL': 4, 'JUIN': 6, 'JUILLET': 7,
          'AOÛT': 8, 'SEPTEMBRE': 9, 'OCTOBRE': 10, 'NOVEMBRE': 11, 'DÉCEMBRE': 12}
DAYS = {'LUN': 1, 'MAR': 2, 'MER': 3, 'JEU': 4, 'VEN': 5, 'SAM': 6, 'DIM': 7}
HOUR_RE = re.compile(r'(\d{1,2})\s*h\s*(\d{2})?\s*-\s*(\d{1,2})\s*h\s*(\d{2})?', re.I)
DATE_RE = re.compile(r'(\d{1,2})\s*(?:ER)?\s*([A-ZÉÈÀÛ]+)\s+AU\s+(\d{1,2})\s*(?:ER)?\s*([A-ZÉÈÀÛ]+)')


def parse_rule(text):
    up = text.upper()
    if 'EN TOUT TEMPS' in up and 'EXCEPTE' not in up:
        prohibition = 1  # no parking
    elif up.lstrip('\\').startswith('A'):
        prohibition = 0  # no stopping
    else:
        prohibition = 1
    # time limit e.g. "P 2h 8h - 22h"
    limit = 0
    m = re.search(r'(?<![\d])(\d{1,2})\s*h(?:\s+|\s*$)', up)
    if m and 'EXCEPTE' not in up[:m.start()]:
        limit = int(m.group(1)) * 60
    exc = 0
    if 'S3R' in up or 'PERMIS' in up or 'PERMIT' in up:
        exc |= 1
    if 'HANDICAP' in up:
        exc |= 2
    if 'ELECTRIQUE' in up or 'RECHARGE' in up:
        exc |= 4
    if 'LIVRAISON' in up or 'CANTINE' in up or 'SERVICES' in up:
        exc |= 8
    windows = []
    dm = DATE_RE.search(up)
    date_start = date_end = 0
    if dm:
        m1 = MONTHS.get(dm.group(2), 0); m2 = MONTHS.get(dm.group(4), 0)
        if m1 and m2:
            date_start = m1 * 100 + int(dm.group(1))
            date_end = m2 * 100 + int(dm.group(3))
    days = 0
    for k, v in DAYS.items():
        if k in up:
            days |= 1 << (v - 1)
    if 'LUN A VEN' in up or 'LUNDI AU VENDREDI' in up:
        days = 0b0011111
    for m in HOUR_RE.finditer(up):
        h1 = int(m.group(1)); m1 = int(m.group(2) or 0)
        h2 = int(m.group(3)); m2 = int(m.group(4) or 0)
        windows.append((days, h1 * 60 + m1, h2 * 60 + m2, date_start, date_end))
    return (prohibition, exc, limit, tuple(windows))


def load():
    d = pickle.load(open('.scratch/app-rework/research/proto/segments.pkl', 'rb'))
    segments = d['segments']
    streets = [(n or '', t or '') for n, t in d['streets']]
    boroughs = [b or '' for b in d['boroughs']]
    panel_rows = d['panel_rows']

    # rule dictionary keyed by panel text
    texts = sorted({p[1] for p in panel_rows})
    text_id = {t: i for i, t in enumerate(texts)}
    rules = [parse_rule(t) for t in texts]

    poles = {}
    panels = []
    for pid, text, arrow, lon, lat in panel_rows:
        if pid not in poles:
            poles[pid] = (round(lon * SCALE), round(lat * SCALE))
        panels.append((pid, text_id[text], int(arrow or 0)))

    # segments with int coordinates
    segs = []
    for s in segments:
        geom = [(round((x / MX + LON0) * SCALE), round((y / MY + LAT0) * SCALE))
                for x, y in s['geom']]
        # governing pole = first pole of the group's panels
        pid = panel_rows[d['rule_groups'][s['group']][0]][0]
        segs.append(dict(street=s['street'], side=0 if s['side'] == 'Gauche' else 1,
                         borough=s['borough'], start_cross=s['start_cross'],
                         end_cross=s['end_cross'], pole=pid, geom=geom))
    pen = sorted(poles)
    pole_id = {p: i for i, p in enumerate(pen)}
    poles_list = [(pole_id[p], poles[p][0], poles[p][1]) for p in pen]
    panels = [(pole_id[p], t, a) for p, t, a in panels]
    for s in segs:
        s['pole'] = pole_id[s['pole']]
    return dict(segments=segs, streets=streets, boroughs=boroughs, texts=texts,
                rules=rules, panels=panels, poles=poles_list,
                covered=sorted(COVERED))


def zz(n):
    return (n << 1) ^ (n >> 63) if n >= 0 else ((-n) << 1) - 1


def put_uvar(out, n):
    while n >= 0x80:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    out.append(n)


def put_var(out, n):
    put_uvar(out, zz(n))


def get_uvar(buf, pos):
    n = 0; shift = 0
    while True:
        b = buf[pos]; pos += 1
        n |= (b & 0x7F) << shift
        if b < 0x80:
            return n, pos
        shift += 7


def get_var(buf, pos):
    n, pos = get_uvar(buf, pos)
    return (n >> 1) ^ -(n & 1), pos


def geom_blob(geom):
    out = bytearray()
    put_uvar(out, len(geom))
    px = py = 0
    for x, y in geom:
        put_var(out, x - px); put_var(out, y - py)
        px, py = x, y
    return bytes(out)


def geom_bbox(geom):
    xs = [p[0] for p in geom]; ys = [p[1] for p in geom]
    return min(xs), min(ys), max(xs), max(ys)


if __name__ == '__main__':
    d = load()
    print('segments', len(d['segments']), 'panels', len(d['panels']),
          'poles', len(d['poles']), 'rules', len(d['rules']),
          'streets', len(d['streets']), 'boroughs', len(d['boroughs']))
    print('covered boroughs in data', sum(1 for b in d['boroughs'] if b.strip() in COVERED),
          'of', len(d['boroughs']))
    import statistics
    print('windows per rule', statistics.mean(len(r[3]) for r in d['rules']))
    print('geometry blob total', sum(len(geom_blob(s['geom'])) for s in d['segments']))
