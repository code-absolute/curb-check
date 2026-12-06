import java.io.*;
import java.nio.file.*;
import java.util.*;

/** JVM (Android proxy) decode + spatial index benchmark for the prototype binary bundle. */
public class BinaryBench {
    static byte[] buf;
    static int pos;

    static int uvar() {
        int n = 0, shift = 0;
        while (true) {
            int b = buf[pos++] & 0xff;
            n |= (b & 0x7f) << shift;
            if (b < 0x80) return n;
            shift += 7;
        }
    }
    static int varint() { int n = uvar(); return (n >>> 1) ^ -(n & 1); }
    static String str() {
        int n = uvar();
        String s = new String(buf, pos, n, java.nio.charset.StandardCharsets.UTF_8);
        pos += n;
        return s;
    }

    public static void main(String[] args) throws Exception {
        buf = Files.readAllBytes(Paths.get(args[0]));
        long t0 = System.nanoTime();
        pos = 4; pos += 1; str(); str(); pos += 1;
        int nb = uvar(); for (int i = 0; i < nb; i++) { str(); pos++; }
        int ns = uvar(); for (int i = 0; i < ns; i++) { str(); str(); }
        int nr = uvar(); for (int i = 0; i < nr; i++) {
            str(); pos += 2; uvar(); int nw = buf[pos++] & 0xff;
            for (int w = 0; w < nw; w++) { pos++; for (int k = 0; k < 4; k++) uvar(); }
        }
        int npan = uvar(); for (int i = 0; i < npan; i++) { uvar(); uvar(); pos++; }
        int nseg = uvar();
        int[] meta = new int[nseg * 6];
        int[] off = new int[nseg + 1];
        int[] coords = new int[800000];
        int ci = 0;
        for (int i = 0; i < nseg; i++) {
            meta[i * 6] = uvar(); meta[i * 6 + 1] = uvar();
            int flags = buf[pos++] & 0xff;
            meta[i * 6 + 2] = flags & 1; meta[i * 6 + 3] = flags >> 1;
            meta[i * 6 + 4] = uvar(); meta[i * 6 + 5] = uvar();
            int n = uvar(); off[i] = ci;
            int px = 0, py = 0;
            for (int k = 0; k < n; k++) { px += varint(); py += varint(); coords[ci * 2] = px; coords[ci * 2 + 1] = py; ci++; }
        }
        off[nseg] = ci;
        long decodeNs = System.nanoTime() - t0;

        // Uniform grid index, 250 m cells (2500 units of 1e-7 deg is ~250 m in y; use 2000 x 2500).
        t0 = System.nanoTime();
        int cell = 2000;
        HashMap<Long, IntArrayBuilder> grid = new HashMap<>();
        int[] bbox = new int[nseg * 4];
        for (int i = 0; i < nseg; i++) {
            int x0 = Integer.MAX_VALUE, y0 = Integer.MAX_VALUE, x1 = Integer.MIN_VALUE, y1 = Integer.MIN_VALUE;
            for (int k = off[i]; k < off[i + 1]; k++) {
                int x = coords[k * 2], y = coords[k * 2 + 1];
                if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
            }
            bbox[i * 4] = x0; bbox[i * 4 + 1] = y0; bbox[i * 4 + 2] = x1; bbox[i * 4 + 3] = y1;
            for (int cx = Math.floorDiv(x0, cell); cx <= Math.floorDiv(x1, cell); cx++)
                for (int cy = Math.floorDiv(y0, cell); cy <= Math.floorDiv(y1, cell); cy++) {
                    long key = (((long) cx) << 32) ^ (cy & 0xffffffffL);
                    grid.computeIfAbsent(key, k -> new IntArrayBuilder()).add(i);
                }
        }
        long indexNs = System.nanoTime() - t0;

        int[] mids = new int[nseg * 2];
        for (int i = 0; i < nseg; i++) {
            int k = (off[i] + off[i + 1]) / 2;
            mids[i * 2] = coords[k * 2]; mids[i * 2 + 1] = coords[k * 2 + 1];
        }
        Random rnd = new Random(7);
        // warm
        for (int w = 0; w < 5000; w++) pointQuery(grid, mids[(w * 7919) % nseg * 2], mids[(w * 7919) % nseg * 2 + 1], bbox, off, coords);
        t0 = System.nanoTime();
        int n = 20000;
        for (int w = 0; w < n; w++) pointQuery(grid, mids[(w * 7919) % nseg * 2], mids[(w * 7919) % nseg * 2 + 1], bbox, off, coords);
        long pointNs = (System.nanoTime() - t0) / n;

        t0 = System.nanoTime();
        n = 5000;
        for (int w = 0; w < n; w++) {
            int i = (w * 7919) % nseg;
            viewportQuery(grid, mids[i * 2] - 5000, mids[i * 2 + 1] - 4500, mids[i * 2] + 5000, mids[i * 2 + 1] + 4500, bbox, off);
        }
        long viewNs = (System.nanoTime() - t0) / n;

        Runtime rt = Runtime.getRuntime();
        System.gc();
        long used = rt.totalMemory() - rt.freeMemory();
        System.out.printf("jvm decode %.1f ms, grid build %.1f ms, point %.2f us, viewport %.2f us, grid cells %d, heap used %d MB%n",
                decodeNs / 1e6, indexNs / 1e6, pointNs / 1e3, viewNs / 1e3, grid.size(), used / 1_000_000);
    }

    static int pointQuery(HashMap<Long, IntArrayBuilder> grid, int px, int py, int[] bbox, int[] off, int[] coords) {
        long key = (((long) Math.floorDiv(px, 2000)) << 32) ^ (Math.floorDiv(py, 2000) & 0xffffffffL);
        IntArrayBuilder b = grid.get(key);
        if (b == null) return -1;
        int best = -1; long bestD = Long.MAX_VALUE;
        for (int j = 0; j < b.size; j++) {
            int i = b.data[j];
            if (px < bbox[i * 4] || px > bbox[i * 4 + 2] || py < bbox[i * 4 + 1] || py > bbox[i * 4 + 3]) continue;
            long d = dist2(px, py, i, off, coords);
            if (d < bestD) { bestD = d; best = i; }
        }
        return best;
    }

    static int viewportQuery(HashMap<Long, IntArrayBuilder> grid, int x0, int y0, int x1, int y1, int[] bbox, int[] off) {
        int count = 0;
        for (int cx = Math.floorDiv(x0, 2000); cx <= Math.floorDiv(x1, 2000); cx++)
            for (int cy = Math.floorDiv(y0, 2000); cy <= Math.floorDiv(y1, 2000); cy++) {
                long key = (((long) cx) << 32) ^ (cy & 0xffffffffL);
                IntArrayBuilder b = grid.get(key);
                if (b == null) continue;
                for (int j = 0; j < b.size; j++) {
                    int i = b.data[j];
                    if (bbox[i * 4] <= x1 && bbox[i * 4 + 2] >= x0 && bbox[i * 4 + 1] <= y1 && bbox[i * 4 + 3] >= y0) count++;
                }
            }
        return count;
    }

    static long dist2(int px, int py, int i, int[] off, int[] coords) {
        long best = Long.MAX_VALUE;
        for (int k = off[i]; k < off[i + 1] - 1; k++) {
            long ax = coords[k * 2], ay = coords[k * 2 + 1];
            long bx = coords[k * 2 + 2], by = coords[k * 2 + 3];
            long dx = bx - ax, dy = by - ay;
            long t = dx == 0 && dy == 0 ? 0 : Math.max(0, Math.min(1_000_000, ((px - ax) * dx + (py - ay) * dy) * 1_000_000 / (dx * dx + dy * dy)));
            long qx = ax + t * dx / 1_000_000, qy = ay + t * dy / 1_000_000;
            long d = (px - qx) * (px - qx) + (py - qy) * (py - qy);
            if (d < best) best = d;
        }
        return best;
    }

    static class IntArrayBuilder {
        int[] data = new int[8];
        int size;
        void add(int v) {
            if (size == data.length) data = Arrays.copyOf(data, size * 2);
            data[size++] = v;
        }
    }
}
