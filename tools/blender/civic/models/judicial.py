"""司法大廈: olive tiles, windows in groups with round heads on the third floor, a square tower with an eight-sided metal cap, a pale porch of three arches.
Plan from OpenStreetMap, axes and heights from photos (data/civic/own/judicial.json). Only the front is photographed; the other sides repeat its rhythm.
z: 1F stone, 2F and 3F in one frame of pinkish stone, a band of diamonds, the storey added in 1977. Flags and the badge under the clock are left out."""
import math
from ..core import Frame, arch, arch_pane, arch_ring, arch_wall, band, block, disc, pierced, ring_band, steps, wall, window
from ..parts_own import Plan, blob, frames, loft, panes, shrub

# the window axes of one half of the front, from the middle outwards: (distance, kind) s square, a round head; what stands in one pinkish frame
HALF = ((9.1, 's'), (12.75, 'a'), (16.45, 'a'), (18.6, 'a'), (22.4, 'a'), (24.5, 'a'), (28.4, 'a'), (30.5, 'a'), (34.35, 'a'), (38.25, 's'), (42.0, 'e'), (44.65, 'e'), (47.3, 'e'))
GROUPS = ((12.75, 12.75), (16.45, 18.6), (22.4, 24.5), (28.4, 30.5), (34.35, 34.35)); PIPES = (14.6, 20.5, 26.45, 32.4, 36.4)

def build(k, rec, o):
    P = Plan(k.v('axis')); m, far = k.near, k.far; z0 = k.foot
    GR, ST, PK, DI, DL, G, FR, CP, FL, CAP, RED, LE = (k.v('colours.' + c) for c in ('tile', 'stone', 'trim', 'diamond', 'diamond_line', 'glass', 'frame', 'coping', 'flat_roof', 'cap', 'drum', 'letters'))
    z1, z2, zs2, zt2, z3, sp, z4b, z4, ze = (k.v('levels.' + q) for q in ('stone_top', 'floor2_sill', 'floor2_head', 'floor3_sill', 'floor3_head', 'arch_spring', 'diamonds', 'floor4_sill', 'coping')); zr = k.v('eave'); w = 1.4; dk = '#2d2a27'

    def lattice(fr, u0, u1, a, b, v=0.08, step=1.0, lim=None):
        """light diagonals on a band of dark red tiles"""
        n = max(1, round((u1 - u0) / step)); d = (u1 - u0) / n; t = 0.055
        with m.fine():
            for i in range(n):
                p, q = u0 + d * i, u0 + d * (i + 1); m.quad(DL, fr.at(p, v, a), fr.at(p + t * 2, v, a), fr.at(q, v, b), fr.at(q - t * 2, v, b)); m.quad(DL, fr.at(q - t * 2, v, a), fr.at(q, v, a), fr.at(p + t * 2, v, b), fr.at(p, v, b))
    def diamonds(fr, u0, u1): wall(m, fr, u0, u1, z4b, z4b + 0.85, DI, 0.06); lattice(fr, u0, u1, z4b + 0.08, z4b + 0.77); [wall(m, fr, u0, u1, z, z + 0.12, PK, 0.09) for z in (z4b - 0.1, z4b + 0.82)]

    # ---------- one wall of the front or of the other sides
    def side(fr, ax, groups, pipes, cut, u0=0.0, u1=None, diam=()):
        """ax: [(u, kind)]; groups: [(first, last) axis with round heads in one frame]; cut: windows cut into the wall (the front), else laid on it"""
        u1 = fr.L if u1 is None else u1; low, hi, top = [], [], []
        for u, t in ax: low.append((u - w / 2, u + w / 2, z2, zs2)); hi.append((u - w / 2, u + w / 2, zt2, sp + (0 if t == 'a' else z3 - sp - 0.1), t)); top.append((u - 0.68, u + 0.68, z4, z4 + 1.95))
        f1 = [(u - 0.62, u + 0.62, 0.7, 2.35) for u, _ in ax]; C = (lambda q: q) if cut else (lambda q: []); pv = -0.2 if cut else 0.07
        pierced(m, fr, u0, u1, z0, z1, C(f1), ST, 0.05, 0.25); pierced(m, fr, u0, u1, z1, zt2, C(low), GR, 0, 0.22, PK)
        if cut:
            us = sorted(ax); ed = [u0] + [(a[0] + b[0]) / 2 for a, b in zip(us, us[1:])] + [u1]
            for (u, t), a, b in zip(us, ed, ed[1:]):
                if t == 'a': arch_wall(m, fr, a, b, zt2, z4b, u - w / 2, u + w / 2, sp, w / 2, GR, 0, 0.22, PK, 6)
                else: pierced(m, fr, a, b, zt2, z4b, [(u - w / 2, u + w / 2, zt2, z3 - 0.1)], GR, 0, 0.22, PK)
        else: wall(m, fr, u0, u1, zt2, z4b, GR)
        pierced(m, fr, u0, u1, z4b, ze, C(top), GR, 0, 0.2); block(m, fr, u0, u1, ze, zr, CP, 0.18, faces='f+-'); band(m, fr, u0, u1, z1 - 0.12, z1 + 0.1, PK, 0.16, ends=False)
        for h in f1: window(m, fr, *h, G, FR if cut else None, 2, 2, pv); arch_ring(m, fr, h[0], h[1], 2.35, 0.28, PK, 0.24, 0.09, 3) if cut else wall(m, fr, h[0] - 0.15, h[1] + 0.15, 2.35, 2.7, PK, 0.08)
        for h in low: window(m, fr, *h, G, FR, 2, 3, pv)
        for a, b, p, q, t in hi:
            window(m, fr, a, b, p, q, G, FR, 2, 3, pv)
            if t == 'a': arch_pane(m, fr, a, b, q, q, w / 2, G, pv, 6); arch_ring(m, fr, a, b, q, w / 2, PK, 0.3, 0.08, 6); cut or wall(m, fr, a, b, q - 0.05, q + 0.05, FR, pv + 0.03)
            else: wall(m, fr, a - 0.3, b + 0.3, q, q + 0.55, PK, 0.08); [wall(m, fr, x, y, q - 0.5, q, PK, 0.08) for x, y in ((a - 0.22, a), (b, b + 0.22))]
            wall(m, fr, a, b, zs2, zt2, PK, 0.06)
            with m.fine():  # the flower panels between the storeys: a frame and a diamond
                c = (a + b) / 2; m.quad('#a8958a', fr.at(c, 0.09, zs2 + 0.35), fr.at(c + 0.38, 0.09, (zs2 + zt2) / 2), fr.at(c, 0.09, zt2 - 0.35), fr.at(c - 0.38, 0.09, (zs2 + zt2) / 2)); wall(m, fr, a, b, zt2 - 0.16, zt2 - 0.08, '#a8958a', 0.09); wall(m, fr, a, b, zs2 + 0.1, zs2 + 0.18, '#a8958a', 0.09)
        for h in top: window(m, fr, *h, G, FR, 2, 2 if cut else 1, pv); wall(m, fr, h[0] - 0.3, h[1] + 0.3, h[3], h[3] + 0.5, PK, 0.07)
        for a, b in groups:
            if b - a > 1:  # the post between two windows, a half column above
                block(m, fr, a + w / 2 + 0.04, b - w / 2 - 0.04, z2, sp - 0.3, PK, 0.14, faces='flr'); block(m, fr, a + w / 2 - 0.05, b - w / 2 + 0.05, sp - 0.3, sp, PK, 0.24, faces='flr+-')
            for x in (a - w / 2, b + w / 2): wall(m, fr, x - 0.16 if x < a else x, x if x < a else x + 0.16, z2, zt2 + 0.4, PK, 0.06)
        for a, b in diam: diamonds(fr, a, b)
        for u in pipes: block(m, fr, u - 0.07, u + 0.07, z1, z4 + 1.6, '#4b4a45', 0.2, 0.05, faces='flr')
    def far_side(fr, ax, u0=0.0, u1=None):
        u1 = fr.L if u1 is None else u1; wall(far, fr, u0, u1, z0, z1, ST, 0.05); wall(far, fr, u0, u1, z1, ze, GR); wall(far, fr, u0, u1, ze, zr, CP, 0.1); wall(far, fr, u0, u1, z4b, z4b + 0.85, DI, 0.05)
    # ---------- the front: two halves that mirror each other, the ends a little back
    a, b = o[1], o[6]; F = Frame(a, b); c = F.L / 2; e = 40.4  # one straight line between the outer corners (the outline bends by 0.3 m)
    for s in (-1, 1):
        f = lambda u: c + s * u; X = [(f(u), t) for u, t in HALF]; end = [q for q in X if q[1] == 'e']; mid = [q for q in X if q[1] != 'e']; lo_, hi_ = sorted((f(7.7), f(e))); g = [tuple(sorted((f(p), f(q)))) for p, q in GROUPS]
        side(F, mid, g, [f(u) for u in PIPES], True, lo_, hi_, [(lo_, hi_)]); E = F.sub(*sorted((f(e), f(F.L / 2))), -0.3); side(E, [(u - (0 if s < 0 else f(e)), 's') for u, _ in end], [], [], True)
        wall(m, E, 0, E.L, z4b - 0.1, z4b + 0.05, PK, 0.09); [band(m, E, 0, E.L, z, z + 0.14, ST, 0.4) for z in (z1 + 0.75, z1 + 0.05)]
        with m.fine(): [block(m, E, u, u + 0.16, z1 + 0.15, z1 + 0.78, ST, 0.32, 0.2, faces='flr') for u in [0.3 + 0.42 * i for i in range(int(E.L / 0.42))]]
        x = f(e); q = Frame(F.at(x, -0.3), F.at(x, 0)) if s < 0 else Frame(F.at(x, 0), F.at(x, -0.3)); wall(m, q, 0, 0.3, z0, zr, GR)
        far_side(F, None, lo_, f(F.L / 2) if s > 0 else hi_) if s > 0 else far_side(F, None, 0, hi_)
        for p, q in GROUPS + ((9.1, 9.1), (38.25, 38.25), (42.0, 47.3)): u0, u1 = sorted((f(p - 0.7), f(q + 0.7))); wall(far, F, u0, u1, z2, zs2, '#4a4844', 0.06); wall(far, F, u0, u1, zs2, zt2, PK, 0.06); far.face('#4a4844', [F.at(u0, 0.07, zt2), F.at(u1, 0.07, zt2), F.at(u1, 0.07, sp + 0.2), F.at(u1 - 0.4, 0.07, sp + 0.7), F.at(u0 + 0.4, 0.07, sp + 0.7), F.at(u0, 0.07, sp + 0.2)]); wall(far, F, u0, u1, z4, z4 + 1.9, '#4a4844', 0.06)
    # ---------- the three other sides and the wings' roofs
    n = len(o)
    for i, (p, q) in enumerate(zip(o, o[1:] + o[:1])):
        if i in (1, 2, 3, 4, 5): continue
        fr = Frame(p, q); L = fr.L
        if i in (7, 8, 9): continue  # the back is one wall
        nb = round((L - 20) / 6.0); d = (L - 20) / nb; ax = [(x, 's') for x in (2.3, 5.0, 7.7, L - 7.7, L - 5.0, L - 2.3)] + [(10 + d * (j + 0.5) + t, 'a') for j in range(nb) for t in (-1.06, 1.06)]
        side(fr, ax, [(10 + d * (j + 0.5) - 1.06, 10 + d * (j + 0.5) + 1.06) for j in range(nb)], [], False, diam=[(0, L)]); far_side(fr, None); wall(far, fr, 1.2, L - 1.2, z2, zs2, '#5e5d52', 0.06); wall(far, fr, 1.2, L - 1.2, zt2, sp + 0.5, '#5e5d52', 0.06); wall(far, fr, 1.2, L - 1.2, z4, z4 + 1.9, '#5e5d52', 0.06)
    fr = Frame(o[7], o[0]); L = fr.L; nb = 13; d = (L - 20) / nb; ax = [(x, 's') for x in (2.3, 5.0, 7.7, L - 7.7, L - 5.0, L - 2.3)] + [(10 + d * (j + 0.5) + t, 'a') for j in range(nb) for t in (-1.06, 1.06)]
    A0, A1, av, ah = (k.v('rear_annex.' + t) for t in ('from', 'to', 'depth', 'top')); gr = [(10 + d * (j + 0.5) - 1.06, 10 + d * (j + 0.5) + 1.06) for j in range(nb)]; out = lambda u: not A0 - 0.8 < u < A1 + 0.8
    side(fr, [a for a in ax if out(a[0])], [g for g in gr if out(sum(g) / 2)], [], False, diam=[(0, A0), (A1, L)]); far_side(fr, None); inn = [a for a, _ in ax if A0 + 0.9 < a < A1 - 0.9]
    # a shallow part along the back, 17 m high in the city's 3D data; no photo of it was found: plain window rows
    g = Frame(fr.at(A0, av), fr.at(A1, av)); wall(m, g, 0, g.L, z0, z1, ST); wall(m, g, 0, g.L, z1, ah, GR); band(m, g, 0, g.L, ah - 0.25, ah, CP, 0.1); panes(m, g, [(a - A0 - w / 2, a - A0 + w / 2, *z) for a in inn for z in ((0.7, 2.35), (z2, zs2), (zt2, z3))], G, FR, 2, 2)
    for q in (m, far): block(q, fr, A0, A1, z0, ah, GR, av - 0.01, faces='lr+')
    tw = [(a - 0.68, a + 0.68, z4, z4 + 1.95) for a in inn]; panes(m, fr, [(a, b, ah + 0.3, e) for a, b, _, e in tw], G, FR, 2, 1); wall(far, g, 0, g.L, z0, z1, ST); wall(far, g, 0, g.L, z1, ah, GR); [wall(far, g, 1, g.L - 1, *z, '#5e5d52', 0.06) for z in ((z2, zs2), (zt2, z3))]
    [wall(far, fr, 1.2, L - 1.2, p, q, '#5e5d52', 0.06) for p, q in ((z2, zs2), (zt2, sp + 0.5), (z4, z4 + 1.9))]
    cut = [F.at(c + p, q)[:2] for p, q in ((-7.7, 0), (-7.7, -5.8), (7.7, -5.8), (7.7, 0))]; body = [o[0], o[1], *cut, o[6], o[7]]  # behind the middle gable the roof is lower
    m.polygon(FL, body, ze - 0.1, o.holes); far.polygon(FL, body, ze); [q.quad(GR, (*a_, 17.0), (*b_, 17.0), (*b_, zr), (*a_, zr)) for q in (m, far) for a_, b_ in zip(cut, cut[1:])]
    for h in o.holes: [m.quad(GR, (*q, z0), (*p, z0), (*p, ze), (*q, ze)) for p, q in zip(h, h[1:] + h[:1])]

    # ---------- the middle: a raised wall with one great round-headed window, a curved gable of diamonds with the clock
    C = F.sub(c - 7.7, c + 7.7, 0.8); M = 7.7; zc = k.v('levels.middle'); gh = k.v('levels.gable'); r = 2.25
    for u0, u1 in ((0, M - 4.75), (M + 4.75, 2 * M)):
        u = (u0 + u1) / 2; H = [(u - 0.62, u + 0.62, 13.5, 14.95), (u - 0.62, u + 0.62, 10.9, 12.9), (u - 0.62, u + 0.62, z2, 8.4)]; pierced(m, C, u0, u1, z0, zc, H, GR, 0, 0.22); wall(m, C, u0, u1, z0, z1, ST, 0.05)
        for h in H: window(m, C, *h, G, FR, 2, 2, -0.2)
        for x, y in ((u - 0.95, u - 0.62), (u + 0.62, u + 0.95)): wall(m, C, x, y, 10.7, 15.3, PK, 0.07)
        wall(m, C, u - 0.95, u + 0.95, 14.95, 15.4, PK, 0.08); wall(m, C, u - 0.62, u + 0.62, 12.9, 13.5, PK, 0.06); wall(m, C, u0 + 0.2, u1 - 0.2, zc - 1.05, zc - 0.25, DI, 0.06); lattice(C, u0 + 0.2, u1 - 0.2, zc - 1.0, zc - 0.3); block(m, C, u0 - 0.1, u1 + 0.1, zc - 0.25, zc + 0.05, PK, 0.25, -0.4); band(m, C, u0, u1, zc - 1.3, zc - 1.05, PK, 0.12)
    arch_wall(m, C, M - 4.75, M + 4.75, 11.0, zc - 0.3, M - r, M + r, 13.05, r, GR, 0.25, 0.5, PK, 12, ring=PK, rw=0.5); wall(m, C, M - 4.75, M + 4.75, z0, 11.0, GR, 0.25); arch_pane(m, C, M - r, M + r, 11.0, 13.05, r, '#5b6a70', -0.2, 12); [block(m, C, *q, z0, zc, GR, 0.25, faces='lr') for q in ((M - 4.75, M + 4.75),)]
    for i in range(1, 6): u = M - r + 2 * r * i / 6; wall(m, C, u - 0.05, u + 0.05, 11.0, 13.05 + math.sqrt(max(0, r * r - (u - M) ** 2)), '#d5d8d8', -0.14)
    for z in (11.75, 12.4, 13.05, 13.9): x = math.sqrt(max(0, r * r - max(0, z - 13.05) ** 2)); wall(m, C, M - x, M + x, z - 0.05, z + 0.05, '#d5d8d8', -0.12)
    A = arch(M - 4.75, M + 4.75, zc - 0.3, gh - zc + 0.3, 12); m.face(DI, [C.at(M - 4.75, 0.25, zc - 0.3), C.at(M + 4.75, 0.25, zc - 0.3)] + [C.at(u, 0.25, z) for u, z in A[-2:0:-1]]); arch_ring(m, C, M - 4.75, M + 4.75, zc - 0.3, gh - zc + 0.3, PK, 0.35, 0.45, 12, 1.2); wall(m, C, M - 4.75, M + 4.75, zc - 0.45, zc - 0.25, PK, 0.33)
    m.face(GR, [C.at(M + 4.75, -0.5, zc - 0.3), C.at(M - 4.75, -0.5, zc - 0.3)] + [C.at(u, -0.5, z) for u, z in A[1:-1]])
    R = lambda u: next((h + (g - h) * (u - p) / (q - p) for (p, h), (q, g) in zip(A, A[1:]) if p <= u <= q), zc)
    with m.fine():
        for i in range(-9, 10):  # diagonals of the gable, each cut where it meets the curve
            for d in (-1, 1):
                u, z = M + i * 0.55, zc - 0.25; t = 0
                while t < 3 and z + t + 0.1 < R(u + d * (t + 0.1)) - 0.05 and abs(u + d * (t + 0.1) - M) < 4.6: t += 0.1
                if t > 0.3: m.quad(DL, C.at(u - 0.05, 0.3, z), C.at(u + 0.05, 0.3, z), C.at(u + d * t + 0.05, 0.3, z + t), C.at(u + d * t - 0.05, 0.3, z + t))
    zk = zc + 0.95; disc(m, C, M, zk, 0.85, PK, 0.34, 14, 0.62, 0.1); disc(m, C, M, zk, 0.62, '#e4e3dc', 0.36, 14); [wall(m, C, M - x, M + x, zk - y, zk + z, '#2c2c2c', 0.4) for x, y, z in ((0.04, 0, 0.42), (0.04, 0.28, 0))]
    mid = [C.at(0, 0)[:2], C.at(2 * M, 0)[:2], C.at(2 * M, -6.4)[:2], C.at(0, -6.4)[:2]]; q = [C.at(M - 4.75, 0.2)[:2], C.at(M + 4.75, 0.2)[:2], C.at(M + 4.75, -6.4)[:2], C.at(M - 4.75, -6.4)[:2]]
    m.polygon(FL, mid, zc - 0.1); [wall(m, fr, 0, fr.L, z0, zc, GR) for fr in (frames(mid)[1], frames(mid)[3])]; far.prism(GR, mid, z0, zc, top=FL)
    wall(far, C, M - 4.75, M + 4.75, z0, zc, GR, 0.2); far.face(DI, [C.at(u, 0.2, z) for u, z in [(M - 4.75, zc), (M + 4.75, zc)] + arch(M - 4.75, M + 4.75, zc - 0.2, gh - zc + 0.4, 6)[-2:0:-1]]); arch_pane(far, C, M - r, M + r, 11.0, 13.05, r, '#5b6a70', 0.27, 6); disc(far, C, M, zk, 0.8, '#e4e3dc', 0.3, 8)

    # ---------- the tower
    tw, tb = k.v('tower.width') / 2, k.v('tower.setback'); yf = 0  # its front stands tb behind the wall
    T = [F.at(c - tw, -tb)[:2], F.at(c + tw, -tb)[:2], F.at(c + tw, -tb - 2 * tw)[:2], F.at(c - tw, -tb - 2 * tw)[:2]]; tc, td, te, tt = (k.v('tower.' + q) for q in ('shaft_top', 'drum_top', 'eave', 'cap_top')); x, y = F.at(c, -tb - tw)[:2]
    base = [F.at(c + p * (tw + 0.35), -tb + q)[:2] for p, q in ((-1, 0.35), (1, 0.35), (1, -2 * tw - 0.35), (-1, -2 * tw - 0.35))]; m.prism(GR, base, ze - 0.2, 21.7); ring_band(m, base, 20.7, 21.1, PK, 0.12); ring_band(m, base, 21.7, 22.15, PK, 0.15, r_in=0.7)
    for fr in frames(T):
        L = fr.L; q = L / 2; aw = 1.22; zb = 22.9; zs = k.v('tower.window_spring'); H = [(q + s * 4.05 - 0.46, q + s * 4.05 + 0.46, 23.2, 26.35) for s in (-1, 1)]
        for u0, u1, h in ((0, q - 2.65, H[0]), (q + 2.65, L, H[1])): pierced(m, fr, u0, u1, 21.7, tc - 0.55, [h], GR, 0, 0.18); window(m, fr, *h, '#5b6a70', '#d5d8d8', 1, 5, -0.15); wall(m, fr, h[0] - 0.2, h[1] + 0.2, h[3], h[3] + 0.45, PK, 0.07); wall(m, fr, h[0] - 0.15, h[1] + 0.15, h[2] - 0.2, h[2], PK, 0.09)
        wall(m, fr, q - 2.65, q + 2.65, 21.7, zb, GR)
        for i in (-1, 0, 1): u = q + i * 1.7; arch_wall(m, fr, u - 0.85 if i else u - 0.85, u + 0.85, zb, tc - 0.55, u - aw / 2, u + aw / 2, zs, aw / 2, GR, 0, 0.3, PK, 6); arch_pane(m, fr, u - aw / 2, u + aw / 2, zb, zs, aw / 2, '#5b6a70', -0.25, 6); arch_ring(m, fr, u - aw / 2, u + aw / 2, zs, aw / 2, PK, 0.3, 0.12, 6); [wall(m, fr, u - aw / 2, u + aw / 2, z, z + 0.08, '#d5d8d8', -0.2) for z in (23.7, 24.5, 25.3, zs)]; wall(m, fr, u - 0.04, u + 0.04, zb, zs + 0.55, '#d5d8d8', -0.2)
        [wall(m, fr, *z, zb, tc - 0.55, GR) for z in ((q - 2.65, q - 2.55), (q + 2.55, q + 2.65))]
        for u in (-0.85, 0.85): block(m, fr, q + u - 0.2, q + u + 0.2, zb, zs, PK, 0.2, faces='flr'); block(m, fr, q + u - 0.3, q + u + 0.3, zs - 0.25, zs, PK, 0.3)
        for u0, u1 in ((0, 0.95), (L - 0.95, L)): block(m, fr, u0, u1, 22.15, tc - 0.55, GR, 0.14, faces='flr')
        wall(far, fr, 0, L, ze, tc, GR); [far.face('#4e585b', [fr.at(q + i * 1.7 - 0.6, 0.06, zb), fr.at(q + i * 1.7 + 0.6, 0.06, zb), fr.at(q + i * 1.7 + 0.6, 0.06, zs), fr.at(q + i * 1.7, 0.06, zs + 0.6), fr.at(q + i * 1.7 - 0.6, 0.06, zs)]) for i in (-1, 0, 1)]; wall(far, fr, 0, L, tc - 0.55, tc, PK, 0.1); wall(far, fr, 0, L, 21.7, 22.15, PK, 0.1)
    ring_band(m, T, tc - 0.55, tc - 0.1, PK, 0.28); m.prism(PK, T, tc - 0.1, tc, top=FL); far.polygon(FL, T, tc)
    O8 = lambda r_, ch: [(x + F.d[0] * p + F.n[0] * -q, y + F.d[1] * p + F.n[1] * -q) for p, q in ((-r_ + ch, -r_), (r_ - ch, -r_), (r_, -r_ + ch), (r_, r_ - ch), (r_ - ch, r_), (-r_ + ch, r_), (-r_, r_ - ch), (-r_, -r_ + ch))]
    rd = k.v('tower.drum_width') / 2; D = O8(rd, 2.0); m.prism(RED, D, tc, td); far.prism(RED, D, tc, td); ring_band(m, D, tc, tc + 0.3, PK, 0.12)
    for i, fr in enumerate(frames(D)): nw = 5 if i % 2 == 0 else 2; panes(m, fr, [(fr.L * (j + 0.5) / nw - 0.36, fr.L * (j + 0.5) / nw + 0.36, tc + 0.5, td - 0.25) for j in range(nw)], G, '#cfcabf', 2, 1, 0.07)
    E8 = O8(rd + 0.65, 2.3)
    for q in (m, far): q.prism(CP, E8, td, te, under='#8b8a80'); [loft(q, CAP, O8(*r0), a_, O8(*r1), b_) for r0, a_, r1, b_ in (((rd + 0.65, 2.3), te, (4.0, 1.85), te + 0.75), ((4.0, 1.85), te + 0.75, (2.3, 1.05), te + 1.55), ((2.3, 1.05), te + 1.55, (0.45, 0.2), tt))]
    with m.fine():  # raised seams of the metal cap
        for fr0, fr1, fr2 in zip(frames(O8(rd + 0.65, 2.3)), frames(O8(4.0, 1.85)), frames(O8(2.3, 1.05))):
            for t in (0.2, 0.5, 0.8):
                a_, b_, c_ = fr0.at(fr0.L * t, 0, te + 0.05), fr1.at(fr1.L * t, 0, te + 0.8), fr2.at(fr2.L * t, 0, te + 1.6); h = (fr0.d[0] * 0.05, fr0.d[1] * 0.05); mv = lambda p, s: (p[0] + s * h[0], p[1] + s * h[1], p[2]); m.quad('#dfe5e1', mv(a_, -1), mv(a_, 1), mv(b_, 1), mv(b_, -1)); m.quad('#dfe5e1', mv(b_, -1), mv(b_, 1), mv(c_, 1), mv(c_, -1))
    m.cyl(CAP, x, y, tt - 0.1, 0.35, 0.7, 6, 0.1); m.cyl('#b9b8b2', x, y, tt, 0.07, k.v('flagpole') - tt, 6, 0.04)

    # ---------- the porch: three round arches on short columns, the name in gold from right to left
    hw, pd, pt, pf, asp, aw = (k.v('porch.' + q) for q in ('half_width', 'depth', 'top', 'floor', 'spring', 'arch_width')); f = F.sub(c - hw, c + hw, k.v('porch.front')); L = f.L; cc = L / 2; dc = 5.15
    ed = [0, cc - dc / 2, cc + dc / 2, L]; us = [cc - dc, cc, cc + dc]; r = aw / 2; top = pt - 1.45
    for u, a_, b_ in zip(us, ed, ed[1:]): arch_wall(m, f, a_, b_, asp, top, u - r, u + r, asp, r, ST, 0, 0.9, PK, 10); arch_ring(m, f, u - r, u + r, asp, r, PK, 0.55, 0.14, 10); arch_ring(far, f, u - r, u + r, asp, r, PK, 0.5, 0.05, 5); far.face(dk, [f.at(u - r, 0.05, pf), f.at(u + r, 0.05, pf)] + [f.at(p, 0.05, q) for p, q in arch(u - r, u + r, asp, r, 5)[::-1]])
    def pier(fr, u0, u1): block(m, fr, u0, u1, z0, pf + 1.0, ST, 0.1, -1.0, faces='flrb+'); block(m, fr, u0 + 0.05, u1 - 0.05, pf + 1.0, asp - 0.55, ST, -0.45, -1.0, faces='flrb'); block(m, fr, u0 - 0.05, u1 + 0.05, asp - 0.55, asp, PK, 0.12, -1.0, faces='flrb-')
    for a_, b_ in ((us[0] + r, us[1] - r), (us[1] + r, us[2] - r)):
        pier(f, a_, b_)
        for q in (-0.34, 0.34): x1, y1, _ = f.at((a_ + b_) / 2 + q, -0.2); m.lathe(PK, x1, y1, [(0.3, pf + 1.0), (0.27, asp - 0.55)], 8)
    for a_, b_, q in ((0, us[0] - r, us[0] - r - 0.4), (us[2] + r, L, us[2] + r + 0.4)): block(m, f, a_, b_, z0, asp, ST, 0, -1.0, faces='flrb'); block(m, f, a_, b_, asp - 0.4, asp, PK, 0.12, -0.5); block(m, f, a_ - 0.05, b_ + 0.05, z0, pf + 0.6, ST, 0.12, faces='flr+'); x1, y1, _ = f.at(q, 0.1); m.lathe(PK, x1, y1, [(0.28, pf + 0.6), (0.25, asp - 0.4)], 8)
    wall(m, f, 0, L, top, top + 0.2, PK, 0.1); wall(m, f, 0, L, top + 0.2, pt - 0.25, ST); wall(m, f, 0.7, L - 0.7, top + 0.35, pt - 0.4, '#b7a79a', 0.05)
    n = 34; d = (L - 1.4) / n
    with m.fine():
        for i in range(n):
            u = 0.7 + d * i
            for a_, b_ in ((u, u + d), (u + d, u)): s = 0.07 if a_ < b_ else -0.07; q = [f.at(a_, 0.09, top + 0.38), f.at(a_ + s, 0.09, top + 0.38), f.at(b_, 0.09, pt - 0.43), f.at(b_ - s, 0.09, pt - 0.43)]; m.quad(ST, *(q if s > 0 else [q[1], q[0], q[3], q[2]]))
    k.text('廈大法司', f, cc, asp + r + 0.75, 0.78, LE, 0.1, 5.65)
    sides = (Frame(f.at(L, 0), f.at(L, -pd)), Frame(f.at(0, -pd), f.at(0, 0)))
    for g in sides:
        q = g.L / 2; arch_wall(m, g, 0, g.L, pf, top + 0.2, q - r, q + r, asp, r, ST, 0, 0.9, PK, 8, ring=PK, rw=0.45); wall(m, g, 0, g.L, z0, pf, ST); band(m, g, 0, g.L, top, top + 0.2, PK, 0.1); wall(m, g, 0, g.L, top + 0.2, pt - 0.25, ST); wall(far, g, 0, g.L, z0, pt, ST); arch_pane(far, g, q - r, q + r, pf, asp, r, dk, 0.05, 5)
    R4 = [f.at(0, 0)[:2], f.at(L, 0)[:2], f.at(L, -pd)[:2], f.at(0, -pd)[:2]]; ring_band(m, R4, pt - 0.25, pt, PK, 0.25, r_in=0.5); m.polygon(FL, R4, pt - 0.1); m.polygon('#b9ab99', R4, top - 0.1, up=False); m.prism('#a59b90', R4, z0, pf, top='#a59b90'); far.polygon(FL, R4, pt); wall(far, f, 0, L, z0, pt, ST)
    A = arch(cc - 2.6, cc + 2.6, pt, 0.55, 6); m.face(ST, [f.at(u, 0.15, z) for u, z in [(cc - 2.6, pt - 0.05), (cc + 2.6, pt - 0.05)] + A[-2:0:-1]])  # the low curve over the middle
    bk = Frame(f.at(0, -pd + 0.1), f.at(L, -pd + 0.1)); wall(m, bk, 0, L, pf, top, ST)
    for u in us: arch_pane(m, bk, u - 1.45, u + 1.45, pf, asp - 0.5, 1.45, dk, 0.08, 8); arch_ring(m, bk, u - 1.45, u + 1.45, asp - 0.5, 1.45, PK, 0.35, 0.12, 8)
    link = [F.at(c - 5.2, 0)[:2], F.at(c + 5.2, 0)[:2]]; w0 = k.v('porch.front') - pd; J = [F.at(c - 5.2, w0)[:2], F.at(c + 5.2, w0)[:2], F.at(c + 5.2, 0)[:2], F.at(c - 5.2, 0)[:2]]
    for q in (m, far): q.prism(ST, J, z0, 7.4, top=FL)
    for g in (frames(J)[1], frames(J)[3]): panes(m, g, [(g.L / 2 - 1.6, g.L / 2 - 0.2, 4.4, 6.4), (g.L / 2 + 0.2, g.L / 2 + 1.6, 4.4, 6.4)], G, FR, 2, 2)
    gz = min(k.ground(*f.at(u, 2.0)[:2]) for u in (0, cc, L)); ns = max(3, round((pf - gz) / 0.15)); steps(m, f, 0.1, L - 0.1, ns, (pf - gz) / ns, 0.42, '#a9a096', 0, gz, cheeks=ST, cw=1.1)
    for i in range(16):  # round white tubs with bushes along the kerb
        x1, y1 = P.at(-0.4 + 2.95 * (i - 7.5), k.v('tubs_v')); g_ = k.ground(x1, y1); m.cyl('#c9c9c4', x1, y1, g_, 0.42, 0.95, 8, 0.62); blob(m, x1, y1, g_ + 0.85, 0.72, 1.15, '#4a6a34', 6)
    for s in (-1, 1):  # the row of clipped junipers
        for u in (13.0, 15.5, 18.0, 20.5, 23.5, 26.0): x1, y1, _ = F.at(c + s * u, 7.0); g_ = k.ground(x1, y1); shrub(m, x1, y1, g_ - 0.1, 1.2, 4.6, k.v('colours.hedge')); shrub(far, x1, y1, g_ - 0.1, 1.2, 4.6, k.v('colours.hedge'), 3)
