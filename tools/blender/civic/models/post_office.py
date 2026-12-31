"""臺北郵局: a long building of four storeys folded round the corner at 北門: a flat front with giant columns in pairs behind a porch of five arches, a rounded
corner on either side of it, and two equal wings with great round-headed windows."""
import math
from ..core import Frame, arch_pane, arch_ring, arch_wall, block, column, disc, pierced, ring_band, wall
from ..parts_service import thin, walls_of

def build(k, rec, o):
    WA, ST, FR, GL, RO, SH, CL, GD = (k.v('colours.' + c) for c in ('wall', 'stone', 'frame', 'glass', 'roof', 'shadow', 'clock', 'moulding')); m, far = k.near, k.far; H = lambda n: k.v('heights.' + n); z0 = k.foot
    zp, zc, zt = H('porch'), H('cornice'), H('parapet'); pt = lambda i: k.v('lines.marks')[i]
    front = Frame(pt(0), pt(1)); wing = [(Frame(pt(2), pt(3)), Frame(pt(4), pt(5)), Frame(pt(6), pt(7))), (Frame(pt(8), pt(9)), Frame(pt(10), pt(11)), Frame(pt(12), pt(13)))]; ext = Frame(pt(14), pt(15))

    def panes(f, hs, v=-0.26, nz=2):
        """dark frames with glass in the openings"""
        for a, b, c, d in hs:
            wall(m, f, a, b, c, d, FR, v)
            for j in range(nz): h = (d - c) / nz; wall(m, f, a + 0.08, b - 0.08, c + h * j + 0.07, c + h * (j + 1) - 0.05, GL, v + 0.03)
            with m.fine(): wall(m, f, (a + b) / 2 - 0.025, (a + b) / 2 + 0.025, c + 0.07, d - 0.05, FR, v + 0.05)
    def three(c, a, b, w=0.92, g=1.14, n=3): return [(c + (i - (n - 1) / 2) * g - w / 2, c + (i - (n - 1) / 2) * g + w / 2, a, b) for i in range(n)]
    def storey(f, a, b, hs, c=WA, nz=2): pierced(m, f, 0, f.L, a, b, hs, c, 0, 0.26); panes(f, hs, nz=nz); [block(m, f, h[0] - 0.08, h[1] + 0.08, h[2] - 0.16, h[2], ST, 0.1, faces='f+') for h in hs]
    def strip(f, rows, u0=1.0, u1=1.0): [wall(far, f, u0, f.L - u1, a, b, '#4d453d', 0.07) for a, b in rows]
    R1, R2, R3, R4 = (1.0, 3.6), (5.8, 8.4), (10.0, 12.6), (15.5, 17.4)

    # ---------- the front
    wall(far, front, 0, front.L, z0, zt, WA); L = front.L; U = [L * t for t in (0.064, 0.345, 0.655, 0.936)]; B = [L * t for t in (0.205, 0.5, 0.795)]
    wall(m, front, 0, L, z0, 6.9, WA); X = [0.0] + [x for c in B for x in (c - 2.1, c + 2.1)] + [L]  # in pieces: the shade behind the columns must not run along the whole wall
    for i, (a, b) in enumerate(zip(X, X[1:])):
        for z, z2, rows in ((6.9, zc - 0.4, ((7.2, 8.6), (9.9, 12.7))), (zc - 0.4, zt, (R4,))): f = front.sub(a, b); storey(f, z, z2, [q for r_ in rows for q in three(f.L / 2, *r_)] if i % 2 else [])
    for c in B: [block(m, front, c - 1.95, c + 1.95, z, z + 0.14, ST, 0.12, faces='f+-') for z in (9.55, 12.85)]; block(m, front, c - 1.8, c + 1.8, 8.85, 9.45, GD, 0.06, faces='f')
    for u in U:
        for s in (-0.62, 0.62):
            x, y, _ = front.at(u + s, 0.45); column(m, x, y, zp, zc - 0.55, 0.42, ST, seg=10); column(m, x, y, 16.0, 19.2, 0.29, ST, seg=8)
        block(m, front, u - 1.2, u + 1.2, zc + 0.25, 15.9, ST, 0.85, faces='flr+'); block(far, front, u - 0.95, u + 0.95, zp, zc - 0.5, ST, 0.7, faces='flr'); block(far, front, u - 0.8, u + 0.8, zc, 19.2, ST, 0.6, faces='flr')
    block(m, front, 0, L, zc - 0.6, zc - 0.05, ST, 0.95, faces='flr+-'); block(m, front, 0, L, 19.15, 19.6, ST, 0.85, faces='flr+-')
    for c in B: wall(far, front, c - 1.6, c + 1.6, 7.2, 12.7, '#4d453d', 0.07); wall(far, front, c - 1.6, c + 1.6, *R4, '#4d453d', 0.07)
    # the low gable with the clock
    c = L / 2; w, z, h = 3.0, zt - 0.1, H('gable') - zt + 0.1
    for g in (m, far): P = front.at; g.face(ST, [P(c - w, 0.3, z), P(c + w, 0.3, z), P(c + w, 0.3, z + h * 0.45), P(c + w * 0.55, 0.3, z + h), P(c - w * 0.55, 0.3, z + h), P(c - w, 0.3, z + h * 0.45)]); g.quad(ST, P(c - w * 0.55, 0.3, z + h), P(c + w * 0.55, 0.3, z + h), P(c + w * 0.55, -0.5, z + h), P(c - w * 0.55, -0.5, z + h)); g.face(ST, [P(c + w, -0.5, z), P(c - w, -0.5, z), P(c - w, -0.5, z + h * 0.45), P(c - w * 0.55, -0.5, z + h), P(c + w * 0.55, -0.5, z + h), P(c + w, -0.5, z + h * 0.45)])
    q = front.sub(0, None, 0.3); disc(m, q, c, z + h * 0.42, 0.78, GD, v=0.05, seg=16); disc(m, q, c, z + h * 0.42, 0.58, CL, v=0.09, seg=16); disc(far, q, c, z + h * 0.42, 0.6, CL, v=0.08, seg=8); wall(m, q, c - 0.03, c + 0.03, z + h * 0.42, z + h * 0.42 + 0.42, '#2b2b2b', 0.12); wall(m, q, c, c + 0.3, z + h * 0.42 - 0.03, z + h * 0.42 + 0.03, '#2b2b2b', 0.12); [wall(m, q, c + s * 1.9 - 0.7, c + s * 1.9 + 0.7, z + 0.15, z + h * 0.4, GD, 0.05) for s in (-1, 1)]
    for u in (0.0, L - 2.0): [block(g, front, u, u + 2.0, zt - 0.3, zt + 0.45, ST, 0.12, -0.6, faces='flrb+') for g in (m, far)]
    # ---------- the porch with five arches
    D = k.v('porch_depth'); pf = front.sub(-0.35, L + 0.35, D); w = pf.L / 5; r = 1.72; sp = 2.45
    sides = [Frame(pf.at(0, -D), pf.at(0, 0)), Frame(pf.at(pf.L, 0), pf.at(pf.L, -D))]; q = [pf.at(0, 0)[:2], pf.at(pf.L, 0)[:2], pf.at(pf.L, -D)[:2], pf.at(0, -D)[:2]]
    for i in range(5):
        a = w * i; arch_wall(m, pf, a, a + w, z0, zp - 0.4, a + w / 2 - r, a + w / 2 + r, sp, r, ST, deep=0.7, seg=12); arch_ring(m, pf, a + w / 2 - r, a + w / 2 + r, sp, r, '#ad9a7c', w=0.55, v=0.08, seg=12); wall(far, pf, a + w / 2 - r, a + w / 2 + r, 0.1, 3.9, SH, 0.08)
        block(m, pf, a + w / 2 - 0.24, a + w / 2 + 0.24, sp + r - 0.1, sp + r + 0.75, '#ad9a7c', 0.18, faces='flr-'); wall(m, pf, a + 0.7, a + w - 0.7, 5.5, 6.15, GD, 0.06)
        dr = front.sub(0); u = a + w / 2 - 0.35; wall(m, dr, u - 1.1, u + 1.1, 0.1, 3.4, FR, 0.06) if i in (0, 2, 4) else None; i in (0, 2, 4) and [wall(m, dr, u + s, u + s + 0.42, 1.0, 3.2, GL, 0.1) for s in (-1.0, -0.5, 0.05, 0.55)]
    for i in range(6): u = min(max(w * i, 0.42), pf.L - 0.42); block(m, pf, u - 0.42, u + 0.42, sp - 0.28, sp, '#ad9a7c', 0.12, faces='flr+-'); block(m, pf, u - 0.44, u + 0.44, z0, 0.55, '#ad9a7c', 0.1, faces='flr+')
    for f in sides: rr = min(1.35, D / 2 - 0.5); arch_wall(m, f, 0, D, z0, zp - 0.4, D / 2 - rr, D / 2 + rr, sp + 0.3, rr, ST, deep=0.6, seg=10); wall(far, f, 0, D, z0, zp, ST); wall(far, f, 0.6, D - 0.6, 0.1, 3.9, SH, 0.08)
    wall(far, pf, 0, pf.L, z0, zp, ST); [g.polygon(ST, q, zp - 0.45) for g in (m, far)]; m.polygon('#8c7c66', q, 4.75, up=False); m.polygon('#a59d90', q, 0.1)
    for f in (pf, *sides): block(m, f, -0.2 if f is pf else 0, f.L + (0.2 if f is pf else 0), 4.98, 5.2, '#ad9a7c', 0.2, faces='flr+-'); block(m, f, -0.25 if f is pf else 0, f.L + (0.25 if f is pf else 0), 6.45, zp, ST, 0.25, -0.35, faces='flrb+-')
    # ---------- the rounded corners: three windows in the curve on every storey
    for name in ('arc_w', 'arc_n'):
        A = [tuple(p) for p in k.v('lines.' + name)]; S = [0.0]
        for p, q in zip(A, A[1:]): S.append(S[-1] + math.dist(p, q))
        def on(s):
            for p, q, a, b in zip(A, A[1:], S, S[1:]):
                if s <= b + 1e-6: t = (s - a) / (b - a or 1); return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            return A[-1]
        T = [0, 0.05, 0.27, 0.39, 0.61, 0.73, 0.95, 1]; Q = [on(S[-1] * t) for t in T]
        for i, (p, q) in enumerate(zip(Q, Q[1:])):
            f = Frame(p, q)
            if i % 2: storey(f, z0, 5.0, [(f.L / 2 - 0.5, f.L / 2 + 0.5, *R1)]); storey(f, 5.0, zc, [(f.L / 2 - 0.5, f.L / 2 + 0.5, *x) for x in (R2, R3)]); storey(f, zc, zt, [(f.L / 2 - 0.5, f.L / 2 + 0.5, *R4)])
            else: wall(m, f, 0, f.L, z0, zt, WA)
        Q = [Q[0], Q[2], Q[5], Q[7]]
        for p, q in zip(Q, Q[1:]): f = Frame(p, q); wall(far, f, 0, f.L, z0, zt, WA); [wall(far, f, f.L / 2 - 0.5, f.L / 2 + 0.5, *x, '#4d453d', 0.07) for x in (R2, R3, R4)]
    # ---------- the two wings
    for i, (p1, mid, p2) in enumerate(wing):
        for f in (p1, p2):
            c = f.L / 2; storey(f, z0, 5.0, three(c, *R1, 1.0, 1.25)); storey(f, 5.0, zc, three(c, *R2, 1.0, 1.25) + three(c, *R3, 1.0, 1.25)); storey(f, zc, zt, three(c, *R4, 1.0, 1.25)); [block(m, f, u, u + 0.9, z0, zc - 0.3, WA, 0.14, faces='flr') for u in (0.05, f.L - 0.95)]
            for g in (m, far): g.face(ST, [f.at(c - 2.4, 0.2, zt - 0.1), f.at(c + 2.4, 0.2, zt - 0.1), f.at(c + 1.1, 0.2, zt + 0.75), f.at(c - 1.1, 0.2, zt + 0.75)]); g.face(ST, [f.at(c + 2.4, -0.3, zt - 0.1), f.at(c - 2.4, -0.3, zt - 0.1), f.at(c - 1.1, -0.3, zt + 0.75), f.at(c + 1.1, -0.3, zt + 0.75)]); wall(g, f, 0, f.L, z0, zt, WA) if g is far else None
            m.quad(ST, f.at(c - 1.1, 0.2, zt + 0.75), f.at(c + 1.1, 0.2, zt + 0.75), f.at(c + 1.1, -0.3, zt + 0.75), f.at(c - 1.1, -0.3, zt + 0.75)); strip(f, (R1, R2, R3, R4), 1.8, 1.8)
        n = 6; w = mid.L / n; f = mid; C = [w * (j + 0.5) for j in range(n)]
        wall(m, f, 0, f.L, z0, 1.1, WA); storey(f, 5.0, 9.3, [q for c in C for q in three(c, *R2, 0.98, 1.1)]); storey(f, zc - 0.4, zt, [q for c in C for q in three(c, *R4, 0.92, 1.08)])
        for c in C:
            for a, b, s, r in ((1.1, 5.0, 2.75, 1.25), (9.3, zc - 0.4, 11.2, 1.6)):
                arch_wall(m, f, c - w / 2, c + w / 2, a, b, c - r, c + r, s, r, WA, deep=0.3, seg=10); arch_pane(m, f, c - r, c + r, a, s, r, FR, v=-0.27, seg=10); arch_ring(m, f, c - r, c + r, s, r, ST, w=0.3, v=0.08, seg=10); x = r * 0.62
                for u0, u1 in ((-r + 0.12, -x / 1.6), (-x / 1.6 + 0.14, x / 1.6 - 0.14), (x / 1.6, r - 0.12)):
                    wall(m, f, c + u0, c + u1, a + 0.15, s - 0.1, GL, -0.23); e = lambda u: s + math.sqrt(max(0.0, (r - 0.14) ** 2 - u * u)); m.face(GL, [f.at(c + u0, -0.23, s + 0.06), f.at(c + u1, -0.23, s + 0.06), f.at(c + u1, -0.23, max(s + 0.1, e(u1))), f.at(c + (u0 + u1) / 2, -0.23, e((u0 + u1) / 2)), f.at(c + u0, -0.23, max(s + 0.1, e(u0)))])
        for j in range(n + 1): u = min(max(w * j, 0.42), f.L - 0.42); block(m, f, u - 0.42, u + 0.42, z0, zc - 0.4, WA, 0.2, faces='flr'); block(m, f, u - 0.35, u + 0.35, zc + 0.3, 19.2, WA, 0.12, faces='flr'); block(m, f, u - 0.5, u + 0.5, 12.9, 13.4, ST, 0.28, faces='flr-')
        wall(far, f, 0, f.L, z0, zt, WA)
        for c in C: wall(far, f, c - 1.5, c + 1.5, 5.8, 12.4, '#574d43', 0.07); wall(far, f, c - 1.5, c + 1.5, *R4, '#4d453d', 0.07); wall(far, f, c - 1.1, c + 1.1, 1.1, 3.8, '#4d453d', 0.07)
    f = ext; n = 5; w = f.L / n; C = [w * (j + 0.5) for j in range(n)]
    for a, b, z in ((z0, 5.0, R1), (5.0, 9.3, R2), (9.3, zc, R3), (zc, zt, R4)): storey(f, a, b, [q for c in C for q in three(c, *z, 0.95, 1.3, 2)])
    for j in range(n + 1): u = min(max(w * j, 0.3), f.L - 0.3); block(m, f, u - 0.3, u + 0.3, z0, zt - 1.2, WA, 0.12, faces='flr')
    wall(far, f, 0, f.L, z0, zt, WA); strip(f, (R1, R2, R3, R4))
    # ---------- the other walls: the court and the ends, with plain windows
    done = [front, ext] + [f for w_ in wing for f in w_]; near = lambda f, g: abs(g.uv(*f.at(f.L / 2)[:2])[1]) < 0.4 and -0.5 < g.uv(*f.at(f.L / 2)[:2])[0] < g.L + 0.5 and f.n[0] * g.n[0] + f.n[1] * g.n[1] > 0.8
    arcs = [p for n_ in ('arc_w', 'arc_n') for p in k.v('lines.' + n_)]
    for f, _ in walls_of(o, 0.05):
        if any(near(f, g) for g in done) or all(any(math.dist(e[:2], p) < 0.06 for p in arcs) for e in (f.at(0), f.at(f.L))): continue
        wall(m, f, 0, f.L, z0, zt, WA); f.L > 0.5 and wall(far, f, 0, f.L, z0, zt, WA)
        if f.L > 6:
            n = int(f.L / 3.4); w = f.L / n
            for z in (R1, R2, R3, R4): [(wall(m, f, w * (j + 0.5) - 0.55, w * (j + 0.5) + 0.55, *z, FR, 0.05), wall(m, f, w * (j + 0.5) - 0.45, w * (j + 0.5) + 0.45, z[0] + 0.1, z[1] - 0.1, GL, 0.09)) for j in range(n)]
            strip(f, (R2, R3, R4))
    # ---------- the lines that run round the whole building, and the flat roof
    ring = thin(o, 0.12)
    for a, b, v in ((zc - 0.35, zc + 0.1, 0.5), (19.2, 19.6, 0.45), (zt - 0.18, zt + 0.02, 0.12), (4.75, 5.0, 0.1), (z0, 0.7, 0.1)): ring_band(m, ring, a, b, ST, out=v)
    big = thin(o, 0.9); ring_band(far, big, zc - 0.4, zc + 0.1, ST, out=0.45)
    for g in (m, far): g.polygon(RO, ring if g is m else big, zt - 0.9 if g is m else zt - 0.1)
    for p, q in zip(ring, ring[1:] + ring[:1]): m.quad(WA, (*q, zt - 0.9), (*p, zt - 0.9), (*p, zt), (*q, zt))
