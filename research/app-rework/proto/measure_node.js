// Measures JSON tile parsing vs binary decoding and query cost in Node (V8), a proxy for Kotlin/JS.
// Times are milliseconds unless labelled us.
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

const TILES = '/private/var/folders/04/xrcjfvmn6mv9tkqkbg08lx2r0000gn/T/opencode/curbcheck-tiles';
const BIN = '/private/var/folders/04/xrcjfvmn6mv9tkqkbg08lx2r0000gn/T/opencode/curbcheck.bin';

function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out); else out.push(p);
  }
  return out;
}
const mb = n => (n / 1e6).toFixed(1);
const mem = () => {
  const m = process.memoryUsage();
  return `heap ${mb(m.heapUsed)} MB rss ${mb(m.rss)} MB arrayBuffers ${mb(m.arrayBuffers)} MB`;
};
const ms = (t0) => Number(process.hrtime.bigint() - t0) / 1e6;

// --- JSON tiles ---
const z15 = walk(path.join(TILES, '15'));
let t = process.hrtime.bigint();
let totalFeat = 0;
for (const f of z15) totalFeat += JSON.parse(fs.readFileSync(f, 'utf8')).features.length;
console.log(`z15 tiles ${z15.length} features ${totalFeat} parse-all ${ms(t).toFixed(1)} ms ${mem()}`);

const one = z15[Math.floor(z15.length / 2)];
const rawOne = fs.readFileSync(one);
t = process.hrtime.bigint();
for (let i = 0; i < 200; i++) JSON.parse(rawOne.toString('utf8'));
console.log(`one tile ${rawOne.length} B parse mean ${(ms(t) / 200 * 1000).toFixed(1)} us`);

const gzOne = zlib.gzipSync(rawOne);
t = process.hrtime.bigint();
for (let i = 0; i < 200; i++) JSON.parse(zlib.gunzipSync(gzOne).toString('utf8'));
console.log(`one tile gunzip+parse mean ${(ms(t) / 200 * 1000).toFixed(1)} us (gz ${gzOne.length} B)`);

const mono = fs.readFileSync(path.join(TILES, 'all.json'), 'utf8');
t = process.hrtime.bigint();
const monoJ = JSON.parse(mono);
const monoMs = ms(t);
console.log(`monolithic ${(mono.length / 1e6).toFixed(1)} MB parse ${monoMs.toFixed(1)} ms ${mem()} features ${monoJ.features.length}`);
const gzMono = zlib.gzipSync(mono);
t = process.hrtime.bigint();
JSON.parse(zlib.gunzipSync(gzMono).toString('utf8'));
console.log(`monolithic gunzip+parse ${ms(t).toFixed(1)} ms gz ${(gzMono.length / 1e6).toFixed(2)} MB`);
monoJ.features = null;

// --- Binary: object decode (naive) ---
const buf = new Uint8Array(fs.readFileSync(BIN));
let pos = 0;
function uvar() {
  let n = 0, shift = 0;
  while (true) {
    const b = buf[pos++];
    n |= (b & 0x7f) << shift;
    if (b < 0x80) return n;
    shift += 7;
  }
}
function varint() { const n = uvar(); return (n >>> 1) ^ -(n & 1); }
function str() { const n = uvar(); const s = Buffer.from(buf.subarray(pos, pos + n)).toString('utf8'); pos += n; return s; }

function readAll() {
  pos = 4; pos += 1;
  const datasetVersion = str(), builtAt = str(); pos += 1;
  const nb = uvar(); const boroughs = [];
  for (let i = 0; i < nb; i++) { const name = str(); const cov = buf[pos++]; boroughs.push([name, cov]); }
  const ns = uvar(); const streets = [];
  for (let i = 0; i < ns; i++) streets.push([str(), str()]);
  const nr = uvar(); const rules = [];
  for (let i = 0; i < nr; i++) {
    const text = str(); pos += 2; uvar(); const nw = buf[pos++];
    for (let w = 0; w < nw; w++) { pos++; for (let k = 0; k < 4; k++) uvar(); }
    rules.push(text);
  }
  const npan = uvar(); const panels = []; let pole = 0;
  for (let i = 0; i < npan; i++) { pole += uvar(); const rule = uvar(); const arrow = buf[pos++]; panels.push([pole, rule, arrow]); }
  const nseg = uvar(); const segs = [];
  for (let i = 0; i < nseg; i++) {
    const pole = uvar(), street = uvar(), flags = buf[pos++], sc = uvar(), ec = uvar();
    const n = uvar(); const geom = []; let px = 0, py = 0;
    for (let k = 0; k < n; k++) { px += varint(); py += varint(); geom.push([px, py]); }
    segs.push([pole, street, flags & 1, flags >> 1, sc, ec, geom]);
  }
  return { nseg, segs, panels, rules, streets, boroughs };
}

t = process.hrtime.bigint();
const obj = readAll();
console.log(`binary object decode ${ms(t).toFixed(1)} ms segments ${obj.nseg} ${mem()}`);
let objRef = obj;

// --- Binary: typed-array decode (production shape) ---
function readTyped() {
  pos = 0;
  // skip header via a first pass using the same reader
  pos = 4; pos += 1; str(); str(); pos += 1;
  let nb = uvar(); for (let i = 0; i < nb; i++) { str(); pos++; }
  let ns = uvar(); for (let i = 0; i < ns; i++) { str(); str(); }
  let nr = uvar(); for (let i = 0; i < nr; i++) {
    str(); pos += 2; uvar(); const nw = buf[pos++];
    for (let w = 0; w < nw; w++) { pos++; for (let k = 0; k < 4; k++) uvar(); }
  }
  const npan = uvar(); for (let i = 0; i < npan; i++) { uvar(); uvar(); pos++; }
  const nseg = uvar();
  const meta = new Int32Array(nseg * 6);
  const off = new Int32Array(nseg + 1);
  const coords = new Int32Array(400000 * 2);
  let ci = 0;
  for (let i = 0; i < nseg; i++) {
    meta[i * 6] = uvar(); meta[i * 6 + 1] = uvar();
    const flags = buf[pos++]; meta[i * 6 + 2] = flags & 1; meta[i * 6 + 3] = flags >> 1;
    meta[i * 6 + 4] = uvar(); meta[i * 6 + 5] = uvar();
    const n = uvar(); off[i] = ci;
    let px = 0, py = 0;
    for (let k = 0; k < n; k++) {
      px += varint(); py += varint();
      coords[ci * 2] = px; coords[ci * 2 + 1] = py; ci++;
    }
  }
  off[nseg] = ci;
  return { nseg, meta, off, coords, coordCount: ci };
}
objRef = null;
t = process.hrtime.bigint();
const typed = readTyped();
console.log(`binary typed decode ${ms(t).toFixed(1)} ms segments ${typed.nseg} coords ${typed.coordCount} ${mem()}`);

// STR index over typed arrays
function buildIndex(meta, off, coords, nseg) {
  const items = new Int32Array(nseg * 5);
  for (let i = 0; i < nseg; i++) {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let k = off[i]; k < off[i + 1]; k++) {
      const x = coords[k * 2], y = coords[k * 2 + 1];
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
    }
    items[i * 5] = x0; items[i * 5 + 1] = y0; items[i * 5 + 2] = x1; items[i * 5 + 3] = y1; items[i * 5 + 4] = i;
  }
  const idx = Array.from({ length: nseg }, (_, i) => i);
  idx.sort((a, b) => items[a * 5] - items[b * 5]);
  const fan = 16;
  const leaves = [];
  for (let k = 0; k < nseg; k += fan) {
    const ids = idx.slice(k, k + fan);
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const id of ids) {
      x0 = Math.min(x0, items[id * 5]); x1 = Math.max(x1, items[id * 5 + 2]);
      y0 = Math.min(y0, items[id * 5 + 1]); y1 = Math.max(y1, items[id * 5 + 3]);
    }
    leaves.push([x0, y0, x1, y1, ids]);
  }
  leaves.sort((a, b) => a[1] - b[1]);
  const roots = [];
  for (let k = 0; k < leaves.length; k += fan) {
    const c = leaves.slice(k, k + fan);
    roots.push([Math.min(...c.map(z => z[0])), Math.min(...c.map(z => z[1])),
                Math.max(...c.map(z => z[2])), Math.max(...c.map(z => z[3])), c]);
  }
  return { items, roots };
}
t = process.hrtime.bigint();
const index = buildIndex(typed.meta, typed.off, typed.coords, typed.nseg);
console.log(`typed index build ${ms(t).toFixed(1)} ms roots ${index.roots.length}`);

function pointQuery(px, py) {
  const out = [];
  for (const n of index.roots) if (n[0] <= px && px <= n[2] && n[1] <= py && py <= n[3])
    for (const l of n[4]) if (l[0] <= px && px <= l[2] && l[1] <= py && py <= l[3])
      for (const id of l[4]) {
        const it = index.items;
        if (it[id * 5] <= px && px <= it[id * 5 + 2] && it[id * 5 + 1] <= py && py <= it[id * 5 + 3]) out.push(id);
      }
  return out;
}
function viewportQuery(x0, y0, x1, y1) {
  const out = [];
  for (const n of index.roots) if (n[0] <= x1 && n[2] >= x0 && n[1] <= y1 && n[3] >= y0)
    for (const l of n[4]) if (l[0] <= x1 && l[2] >= x0 && l[1] <= y1 && l[3] >= y0)
      for (const id of l[4]) {
        const it = index.items;
        if (it[id * 5] <= x1 && it[id * 5 + 2] >= x0 && it[id * 5 + 1] <= y1 && it[id * 5 + 3] >= y0) out.push(id);
      }
  return out;
}
const mids = [];
for (let i = 0; i < typed.nseg; i++) {
  const k = Math.floor((typed.off[i] + typed.off[i + 1]) / 2);
  mids.push([typed.coords[k * 2], typed.coords[k * 2 + 1]]);
}
function bench(name, fn, n) {
  t = process.hrtime.bigint();
  for (let i = 0; i < n; i++) fn(mids[(i * 7919) % mids.length]);
  console.log(`${name} mean ${(ms(t) / n * 1000).toFixed(1)} us`);
}
bench('typed point', ([x, y]) => pointQuery(x, y), 5000);
bench('typed viewport 1km', ([x, y]) => viewportQuery(x - 5000, y - 4500, x + 5000, y + 4500), 2000);

// --- tiled JSON point query ---
const tileCache = new Map();
function tileKey(lon, lat, z) {
  const n = 1 << z;
  const x = Math.floor((lon + 180) / 360 * n);
  const y = Math.floor((1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * n);
  return path.join(TILES, String(z), String(x), `${y}.json`);
}
function dist2(px, py, coords) {
  let best = 1e30;
  for (let i = 1; i < coords.length; i++) {
    const [ax, ay] = coords[i - 1], [bx, by] = coords[i];
    const dx = bx - ax, dy = by - ay;
    let tt = dx || dy ? ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy) : 0;
    tt = Math.max(0, Math.min(1, tt));
    const qx = ax + tt * dx, qy = ay + tt * dy;
    const d = (px - qx) ** 2 + (py - qy) ** 2;
    if (d < best) best = d;
  }
  return best;
}
function jsonPoint(lon, lat) {
  const key = tileKey(lon, lat, 15);
  let j = tileCache.get(key);
  if (!j) { j = JSON.parse(fs.readFileSync(key, 'utf8')); tileCache.set(key, j); }
  let best = null;
  for (const f of j.features) {
    const d = dist2(lon, lat, f.geometry.coordinates);
    if (!best || d < best[0]) best = [d, f];
  }
  return best;
}
const samples = [];
for (let i = 0; i < 500; i++) {
  const [x, y] = mids[(i * 104729) % mids.length];
  samples.push([x / 1e7, y / 1e7]);
}
t = process.hrtime.bigint();
let hit = 0;
for (const [lon, lat] of samples) if (jsonPoint(lon, lat)) hit++;
console.log(`json point (warm tiles) mean ${(ms(t) / samples.length * 1000).toFixed(1)} us (${tileCache.size} tiles) hits ${hit}`);

const cold = new Set();
for (const [lon, lat] of samples.slice(0, 200)) cold.add(tileKey(lon, lat, 15));
t = process.hrtime.bigint();
for (const k of cold) JSON.parse(fs.readFileSync(k, 'utf8'));
console.log(`json cold tile parse mean ${(ms(t) / cold.size * 1000).toFixed(1)} us over ${cold.size} tiles`);
