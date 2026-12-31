"""臺北小巨蛋: a shell of silver metal lying aslant over a round hall. Towards 南京東路 its edge stands far over a leaning wall of glass between teal fins and ends in a sharp point at the street corner; on the west the edge runs back inwards over a lower ring;
the ice rink is a second, lower shell on the north-east. Plan from OpenStreetMap; heights from the height model and photos. Local axes: x along the axis of the outline, y towards 南京東路."""
import math
from ..core import GLASS, Frame, block, wall
from ..parts_span import strut

def build(k, rec, o):
    m, far = k.near, k.far; RF, R2, RU, ST, G, BL, GR, LW = (k.v('colours.' + c) for c in ('roof', 'roof_dark', 'under', 'steel', 'glass', 'block', 'stone', 'low_roof')); ax, ay, deg = k.v('axis'); co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg)); z0 = k.foot; H = lambda n: k.v('heights.' + n)
    at = lambda x, y, z=None: (ax + co * x - si * y, ay + si * x + co * y) + (() if z is None else (z,))
    def resample(L, n):  # n points at even distances along a line of points of any dimension
        d = [0]; [d.append(d[-1] + math.dist(a[:2], b[:2])) for a, b in zip(L, L[1:])]; out = []
        for i in range(n):
            t = d[-1] * i / (n - 1); j = next((j for j in range(1, len(d)) if d[j] >= t - 1e-9), len(d) - 1); f = (t - d[j - 1]) / (d[j] - d[j - 1]); out.append(tuple(a + (b - a) * f for a, b in zip(L[j - 1], L[j])))
        return out
    NE, WE = k.v('shell.north'), k.v('shell.rest'); peak = k.v('shell.peak'); top = k.v('top')  # (x, y, z of the edge)
    for q, n1, n2, rows in ((m, 41, 41, (0, .06, .16, .3, .46, .64, .82, 1)), (far, 13, 13, (0, .3, .65, 1))):
        L = resample(NE, n1) + resample(WE, n2)[1:-1]; N = len(L)
        def P(p, t): e = 1 - (1 - t) ** 2.1; return at(p[0] + (peak[0] - p[0]) * t, p[1] + (peak[1] - p[1]) * t, p[2] + (top - p[2]) * e)
        for i in range(N):
            a, b = L[i], L[(i + 1) % N]
            for j, (s, t) in enumerate(zip(rows, rows[1:])): f = [P(a, s), P(b, s), P(b, t), P(a, t)]; q.face(RF if (j + i // 6) % 3 else R2, f[:3] if t == 1 else f)
            north = i < n1 - 1; dz = 0.9
            q.quad('#c9c9c4', at(*a[:2], a[2] - dz), at(*b[:2], b[2] - dz), at(*b), at(*a))
        # the glass wall under the northern edge: head and foot drawn back from the edge
        for a, b in zip(L[:n1 - 1], L[1:n1]):
            hd = lambda p, d, z: at(*[p[i] - (p[i] - k.v('shell.peak')[i]) * d / math.dist(p[:2], peak) for i in (0, 1)], z); di, do = k.v('glass.foot'), k.v('glass.head'); ha, hb = a[2] - 1.0, b[2] - 1.0
            with q.using(GLASS): q.quad(G, hd(a, di, z0), hd(b, di, z0), hd(b, do, hb), hd(a, do, ha))
            q.quad(RU, hd(a, do, ha + 0.05), hd(b, do, hb + 0.05), at(*b[:2], b[2] - dz), at(*a[:2], a[2] - dz))
            if q is far: continue
            for z in (4.4, 6.6, 10.6, 14.6, 18.6, 22.6):  # rails
                t = z / ha; d = di + (do - di) * t - 0.12
                if z < ha - 1: w = 0.16 if z != 6.6 else 0.35; m.quad(ST, hd(a, d, z), hd(b, d, z), hd(b, d, z + w), hd(a, d, z + w))
        if q is m:
            for i, p in enumerate(L[:n1]):  # the leaning fins, and at every second one a bracket with a V of struts
                p_ = L[min(i + 1, n1 - 1)] if i < n1 - 1 else L[i - 1]; s = 1 if i < n1 - 1 else -1; l = math.dist(p[:2], p_[:2]); tx, ty = (p_[0] - p[0]) / l * s * 0.14, (p_[1] - p[1]) / l * s * 0.14; r = math.dist(p[:2], peak); nx, ny = (p[0] - peak[0]) / r, (p[1] - peak[1]) / r; h = p[2] - 1.0
                Q = lambda d, z, w: at(p[0] - nx * d + tx * w, p[1] - ny * d + ty * w, z); a0, a1 = di, do; out = 0.95
                m.quad(ST, Q(a0 - out, 0, -1), Q(a0 - out, 0, 1), Q(a1 - out, h, 1), Q(a1 - out, h, -1)); m.quad(ST, Q(a0, 0, -1), Q(a0 - out, 0, -1), Q(a1 - out, h, -1), Q(a1, h, -1)); m.quad(ST, Q(a0 - out, 0, 1), Q(a0, 0, 1), Q(a1, h, 1), Q(a1 - out, h, 1))
                if i % 2 == 1 and i < n1 - 1:
                    pr = [(3.3, 0.0), (3.9, 1.3), (3.7, 2.6), (2.9, 3.7), (2.3, 3.7), (2.9, 2.5), (2.9, 1.2), (2.2, 0.0)]; face = [Q(a0 - d, z, 1.4) for d, z in pr]; back = [Q(a0 - d, z, -1.4) for d, z in pr]; m.face(ST, face[::-1]); m.face(ST, back)
                    for u in range(4): m.quad(ST, back[u], face[u], face[u + 1], back[u + 1])
                    for v, e in ((L[i - 1], 1), (L[i + 1], 1)): rr = math.dist(v[:2], peak); d = a0 - 0.6; strut(m, Q(a0 - 2.6, 3.6, 0), at(v[0] - (v[0] - peak[0]) * d / rr, v[1] - (v[1] - peak[1]) * d / rr, 6.7), 0.13, ST, 4)
    # ---------- west and south: the wall of glass blocks under the edge, the lower ring round it
    low = k.v('lower.line'); zr = H('ring')
    for q, n in ((m, 29), (far, 11)):
        A = resample([p[:2] for p in low], n); B = resample(WE, n)
        for i in range(n - 1):
            a, b, c, d = A[i], A[i + 1], B[i], B[i + 1]; ins = lambda p, z, f=0.975: at(peak[0] + (p[0] - peak[0]) * f, peak[1] + (p[1] - peak[1]) * f, z)
            q.quad(BL, ins(c, zr - 1.5), ins(d, zr - 1.5), ins(d, d[2] - 0.8), ins(c, c[2] - 0.8)); q.quad(RU, ins(c, c[2] - 0.8), ins(d, d[2] - 0.8), at(*d[:2], d[2] - 0.9), at(*c[:2], c[2] - 0.9))
            q.quad(LW, at(*a, zr), at(*b, zr), ins(d, zr), ins(c, zr)); u = lambda p, f, z: at(p[0] * f, p[1] * f, z)
            q.quad('#b9bab6', at(*a, zr - 1.3), at(*b, zr - 1.3), at(*b, zr), at(*a, zr)); stone = i < (n - 1) * k.v('lower.stone_share'); zs = 8.4 if stone else 0.6
            q.quad(GR, at(*a, z0), at(*b, z0), at(*b, zs), at(*a, zs)); q.quad(GR, at(*a, zs), at(*b, zs), u(b, 0.985, zs), u(a, 0.985, zs))
            with q.using(GLASS): q.quad(G, u(a, 0.985, zs), u(b, 0.985, zs), u(b, 0.995, zr - 1.3), u(a, 0.995, zr - 1.3))
            if q is m:
                for t in (0, 0.5): p = tuple(x + (y - x) * t for x, y in zip(a, b)); strut(m, u(p, 0.99, zs), u(p, 1.0, zr - 1.3), 0.16, ST, 4)
                m.quad(ST, u(a, 0.992, 11.2), u(b, 0.992, 11.2), u(b, 0.992, 11.4), u(a, 0.992, 11.4))
                if stone: [m.quad('#8d8d8a', at(a[0] * 1.001, a[1] * 1.001, z), at(b[0] * 1.001, b[1] * 1.001, z), at(b[0] * 1.001, b[1] * 1.001, z + 0.06), at(a[0] * 1.001, a[1] * 1.001, z + 0.06)) for z in (1.2, 2.4, 3.6, 4.8, 6.0, 7.2)]
        # the walls that close the ends of the ring
        for p, r, s in ((A[0], B[0], 1), (A[-1], B[-1], -1)): f = [at(*r[:2], z0), at(*p, z0), at(*p, zr), at(*r[:2], zr)]; q.face(GR, f if s > 0 else f[::-1])
    x, y = k.v('cup.at'); zc = H('cup')
    for q, n in ((m, 16), (far, 6)):
        with q.using(GLASS): q.lathe(G, *at(x, y), [(k.v('cup.radius') * 0.78, zr - 0.2), (k.v('cup.radius'), zc - 0.8)], n)
        q.lathe('#b9bab6', *at(x, y), [(k.v('cup.radius') + 0.1, zc - 0.8), (k.v('cup.radius') + 0.15, zc), (k.v('cup.radius') - 1.0, zc), (0.0, zc - 0.5)], n)
    with m.fine():
        for i in range(16): t = 2 * math.pi * i / 16; r = k.v('cup.radius'); strut(m, (*[a + b * r * 0.79 for a, b in zip(at(x, y), (math.cos(t), math.sin(t)))], zr - 0.2), (*[a + b * (r + 0.04) for a, b in zip(at(x, y), (math.cos(t), math.sin(t)))], zc - 0.8), 0.09, ST, 3)
    # ---------- the ice rink: two shells one behind the other, the front one ending in an eye of glass
    E, I = k.v('rink.east'), k.v('rink.west'); step = k.v('rink.step'); zi, zj, zl = H('rink_front'), H('rink_back'), H('rink_edge')
    line = lambda L, t: (lambda R_: R_)(resample(L, 41)[round(t * 40)])
    for q, n, ts in ((m, 14, (0, .1, step, step, .4, .6, .8, 1)), (far, 5, (0, step, step, 1))):
        sec = []
        for j, t in enumerate(ts):
            zt = zi if j < (3 if q is m else 2) else zj; a, b = line(E, t), line(I, t); w = 1 - 0.35 * max(0, (t - 0.5) / 0.5) ** 2; sec.append([at(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, zl + ((zt - zl) * w) * math.sin(math.pi * (0.02 + 0.8 * i / n)) ** 0.8) for i in range(n + 1)])
        for s, r in zip(sec, sec[1:]):
            for i in range(n): f = [s[i], r[i], r[i + 1], s[i + 1]]; q.face(RF if math.dist(s[0][:2], r[0][:2]) > 0.1 else '#a59c8c', f)
        s, r = sec[0], sec[-1]; q.face('#8b8c8a', [(p[0], p[1], zl - 2) for p in (r[n], r[0])] + r)
        lip = [(p[0], p[1], zl - 0.4 - k.v('rink.belly') * math.sin(math.pi * i / n) ** 0.9) for i, p in enumerate(s)]; mid = lambda p, z, d=2.2: at(0, 0) and (p[0] - d * (E[0][0] - E[1][0]) / math.dist(E[0], E[1]) * co + d * (E[0][1] - E[1][1]) / math.dist(E[0], E[1]) * si, p[1] - d * (E[0][0] - E[1][0]) / math.dist(E[0], E[1]) * si - d * (E[0][1] - E[1][1]) / math.dist(E[0], E[1]) * co, z)
        for i in range(n):
            a, b, c, d = s[i], s[i + 1], lip[i], lip[i + 1]
            with q.using(GLASS): q.quad(G, mid(d, d[2] + 0.5), mid(c, c[2] + 0.5), mid(a, max(c[2] + 0.5, a[2] - 0.8)), mid(b, max(d[2] + 0.5, b[2] - 0.8)))
            q.quad('#b59f83', d, c, (c[0], c[1], c[2] + 0.55), (d[0], d[1], d[2] + 0.55)); q.quad('#b59f83', (d[0], d[1], d[2] + 0.55), (c[0], c[1], c[2] + 0.55), mid(c, c[2] + 0.55), mid(d, d[2] + 0.55)); q.quad('#b59f83', (b[0], b[1], b[2] - 0.7), (a[0], a[1], a[2] - 0.7), a, b); q.quad(RU, mid(b, b[2] - 0.7), mid(a, a[2] - 0.7), (a[0], a[1], a[2] - 0.7), (b[0], b[1], b[2] - 0.7))
            q.quad('#a59173', mid(d, d[2]), mid(c, c[2]), c, d); q.quad('#55574f', mid(d, z0, 3.5), mid(c, z0, 3.5), mid(c, c[2], 3.5), mid(d, d[2], 3.5))
            if q is m and 0 < i:
                with m.fine(): strut(m, mid(c, c[2] + 0.5, 2.0), mid(a, max(c[2] + 0.5, a[2] - 0.8), 2.0), 0.09, ST, 3)
        for (a, b) in zip(E, E[1:]): fr = Frame(at(*b), at(*a)); wall(q, fr, 0, fr.L, z0, zl + 0.6, '#9a9b98'); q is m and wall(m, fr, 1, fr.L - 1, zl - 3.2, zl - 1.0, G, 0.06)
