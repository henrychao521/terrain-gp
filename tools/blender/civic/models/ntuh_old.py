"""臺大醫院舊館: the red brick front on 常德街 with its porch, two towers and arcades, and the three long wings behind it. Heights are read from photos and
checked with the laser height points (data/civic/own/ntuh_old.json). The three wings behind are estimates except for their outlines. The flag and the coat-of-arms
like cartouches are left out."""
import math
from ..core import (Frame, arch, arch_pane, arch_ring, arch_wall, balustrade, band, block, column, cornice, courses, disc, flagpole, parapet, pierced, steps, wall, window)
from ..parts_service import box_ring, surround, thin, walls_of
from ..roofs import gable_roof, hip_roof, pyramid

def build(k, rec, o):
    B, S, SL, W, SP, G, FR, RF, CU, FL, HE = (k.v('colours.' + c) for c in ('brick', 'stone', 'stone_light', 'plaster', 'pedestal', 'glass', 'frame', 'roof', 'cupola', 'flat_roof', 'hedge')); m, far = k.near, k.far
    T = k.v('levels.terrace'); LV = lambda n: T + k.v('levels.' + n); zb, zk, zw = LV('belt'), LV('cornice'), LV('wing_parapet'); zc = zk + 1.2; z0 = k.foot
    F = Frame(o[7], o[13]); L = F.L; sw, se = Frame(o[5], o[7]), Frame(o[13], o[14]); c1 = 3.04  # middle of the bay beside the corner
    bands = [(T + a, T + a + 0.34) for a in (9.75, 10.6, 11.45)]

    # ---------- the great front: one classical bay (window, bracketed ledge, tall window between Ionic columns, round window)
    def bay(fr, u0, u1, c, turn):
        H = [(c - 0.65, c + 0.65, T + 1.85, T + 4.2), (c - 0.65, c + 0.65, T + 7.0, T + 9.55)]; q = 0.12
        wall(m, fr, u0 - q * turn[0], u1 + q * turn[1], z0, T + 0.9, S, q); pierced(m, fr, u0, u1, T + 0.9, zk, H, B, 0, 0.28, S); courses(m, fr, u0, u1, bands, [(c - 1.75, c + 1.75, 0, 99)], S, 0.05, turn)
        for h in H: window(m, fr, *h, G, FR, 2, 4, -0.26); surround(m, fr, h, 0.32, S, 0.1)
        block(m, fr, c - 1.05, c + 1.05, T + 4.5, T + 4.75, S, 0.3); wall(m, fr, c - 0.8, c + 0.8, T + 4.95, zb - 0.05, S, 0.1)
        for a in (-1.75, -1.35, 1.35, 1.75): block(m, fr, c + a - 0.15, c + a + 0.15, zb - 0.95, zb, S, 0.6, faces='flr')
        block(m, fr, c - 2.15, c + 2.15, zb, zb + 0.35, S, 0.85)
        block(m, fr, c - 1.05, c + 1.05, T + 9.87, T + 10.15, S, 0.28)
        for a in (-1.42, 1.42): x, y, _ = fr.at(c + a, 0.42); block(m, fr, c + a - 0.4, c + a + 0.4, zb + 0.35, T + 7.05, S, 0.8, faces='flr+'); column(m, x, y, T + 7.05, zk, 0.3, S, 8)
        balustrade(m, fr, c - 1.0, c + 1.0, zb + 0.35, 0.7, S, 0.55, 0.2, 0.34)
        with m.fine(): balustrade(m, fr, c - 0.75, c + 0.75, T + 0.95, 0.75, S, 0.14, 0.16, 0.3)
        disc(m, fr, c, T + 11.05, 0.4, G, 0.06, 10); disc(m, fr, c, T + 11.05, 0.68, S, 0.09, 10, 0.4)
        for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)): block(m, fr, c + a * 0.72 - 0.16, c + a * 0.72 + 0.16, T + 11.05 + b * 0.66 - 0.16, T + 11.05 + b * 0.66 + 0.16, S, 0.16)
        far_bay(fr, u0, u1, c)
    def far_bay(fr, u0, u1, c):
        wall(far, fr, u0, u1, z0, zk, B); wall(far, fr, c - 1.75, c + 1.75, zb - 0.6, zb + 0.9, S, 0.1); wall(far, fr, c - 1.0, c + 1.0, T + 1.6, T + 4.4, S, 0.05); wall(far, fr, c - 0.65, c + 0.65, T + 1.9, T + 4.2, G, 0.1)
        wall(far, fr, c - 1.7, c + 1.7, T + 7.0, zk, S, 0.05); wall(far, fr, c - 0.65, c + 0.65, T + 7.1, T + 9.5, G, 0.1); wall(far, fr, u0, u1, T + 10.2, T + 10.9, S, 0.03)
    def entab(fr, u0, u1, turn, v=0.0):
        f = fr.sub(0, None, v); wall(m, f, u0 - 0.12 * turn[0], u1 + 0.12 * turn[1], zk, zk + 0.7, S, 0.12); cornice(m, f, u0, u1, zk + 0.7, S, ((0.35, 0.16), (0.85, 0.34)), True, turn); wall(far, f, u0 - 0.5 * turn[0], u1 + 0.5 * turn[1], zk, zc, S, 0.5)
        with m.fine():
            n = round((u1 - u0) / 0.62)
            for i in range(n): a = u0 + (u1 - u0) * (i + 0.5) / n; block(m, f, a - 0.12, a + 0.12, zk + 0.68, zk + 0.86, S, 0.7, 0.3, faces='flr-')
    ca, cb = 5.2, L - 5.2  # the middle part stands 0.5 m out
    for u0, u1, c, t in ((0, ca, c1, (1, 0)), (cb, L, L - c1, (0, 1))): bay(F, u0, u1, c, t); entab(F, u0, u1, t)
    for fr, c, t in ((sw, sw.L - 3.1, (0, 1)), (se, 3.1, (1, 0))): bay(fr, 0, fr.L, c, t); entab(fr, 0, fr.L, t)

    # the middle: doors below, above them a loggia of four pairs of columns with three arched windows behind
    M = F.sub(ca, cb, 0.5); w = M.L; X = [w / 2 + a for a in (-4.1, 0, 4.1)]; D = [(a - 1.05, a + 1.05, T, T + 3.7) for a in X]; dv = 1.35
    pierced(m, M, 0, w, T, zb + 0.35, D, B, 0, 0.4, S); wall(m, M, 0, w, z0, T, S)
    for h in D: window(m, M, *h, G, FR, 2, 3, -0.4); surround(m, M, h, 0.35, S, 0.08, False); block(m, M, (h[0] + h[1]) / 2 - 0.3, (h[0] + h[1]) / 2 + 0.3, h[3], h[3] + 0.8, S, 0.2)
    P = M.at; wall(m, M, 0, w, zb + 0.35, zk, B, -dv); m.quad(S, P(0, 0, zb + 0.35), P(w, 0, zb + 0.35), P(w, -dv, zb + 0.35), P(0, -dv, zb + 0.35)); m.quad(S, P(0, -dv, zk), P(w, -dv, zk), P(w, 0, zk), P(0, 0, zk))
    for a, q in ((0, 0), (w, 1)): f = Frame(P(a, 0), P(a, -dv)) if not q else Frame(P(a, -dv), P(a, 0)); wall(m, f, 0, dv, zb, zk, B)
    for a in (0.0, w): f = Frame(P(0, -0.5), P(0, 0)) if a == 0 else Frame(P(w, 0), P(w, -0.5)); wall(m, f, 0, 0.5, z0, zk, B)
    for a, b in bands: wall(m, M, 0, w, a, b, S, -dv + 0.05)
    for a in X:
        wall(m, M, a - 1.0, a + 1.0, T + 6.9, T + 9.4, FR, -dv + 0.08); arch_pane(m, M, a - 0.95, a + 0.95, T + 10.4, T + 10.45, 0.95, G, -dv + 0.09, 8); arch_ring(m, M, a - 0.95, a + 0.95, T + 10.45, 0.95, S, 0.42, -dv + 0.14, 8, 0.1); wall(m, M, a - 1.45, a + 1.45, T + 9.5, T + 10.4, S, -dv + 0.1)
        with m.fine():
            for q in (-0.5, 0, 0.5): wall(m, M, a + q - 0.03, a + q + 0.03, T + 10.4, T + 11.2, FR, -dv + 0.12)
            window(m, M, a - 0.9, a + 0.9, T + 7.2, T + 9.2, G, FR, 4, 2, -dv + 0.11)
    for a in (-6.6, -5.7, -2.5, -1.65, 1.65, 2.5, 5.7, 6.6): x, y, _ = M.at(w / 2 + a, -0.42); m.box(S, x, y, zb + 0.35, 0.95, 0.95, T + 7.0 - zb - 0.35, M.yaw, faces='nesw+'); column(m, x, y, T + 7.0, zk, 0.36, S, 8)
    entab(M, 0, w, (1, 1))
    wall(far, M, 0, w, z0, zb + 0.35, B); wall(far, M, 0, w, zb, zk, '#5d4a3f', -0.9); [wall(far, M, w / 2 + a - 0.85, w / 2 + a + 0.85, zb, zk, S, 0) for a in (-6.1, -2.1, 2.1, 6.1)]; [wall(far, M, a - 1.0, a + 1.0, T, T + 3.7, G, 0.05) for a in X]

    # the porch: pairs of round columns, square piers at the corners, a terrace with a balustrade
    pd = k.v('porch.depth'); pw = k.v('porch.width'); a0 = L / 2 - pw / 2; Q = F.sub(a0, a0 + pw, 0.5); zp = LV('porch_top'); U = [0.55, 1.35, 4.45, 5.35, pw - 5.35, pw - 4.45, pw - 1.35, pw - 0.55]
    for u in U:
        x, y, _ = Q.at(u, pd - 0.6); m.box(SP, x, y, z0 if u in (0.55, pw - 0.55) else T - 0.1, 0.95, 0.95, T + 1.1 - (z0 if u in (0.55, pw - 0.55) else T - 0.1), Q.yaw, faces='nesw+')
        if u in (0.55, pw - 0.55): m.box(S, x, y, T + 1.1, 0.72, 0.72, zp - T - 2.45, Q.yaw, faces='nesw')
        else: column(m, x, y, T + 1.1, zp - 1.35, 0.33, S, 8)
    for u in (0.55, pw - 0.55):
        for v in (pd - 1.5, 1.3): x, y, _ = Q.at(u, v); m.box(SP, x, y, T - 0.1, 0.95, 0.95, 1.2, Q.yaw, faces='nesw+'); column(m, x, y, T + 1.1, zp - 1.35, 0.33, S, 8)
        x, y, _ = Q.at(u, 0.35); m.box(S, x, y, T, 0.72, 0.7, zp - T - 1.35, Q.yaw, faces='nesw')
    for g in (m, far):
        block(g, Q, 0, pw, zp - 1.35, zp - 0.3, S, pd, faces='flr-'); block(g, Q, -0.55, pw + 0.55, zp - 0.3, zp, S, pd + 0.55); wall(g, Q, 0.4, pw - 0.4, T + 0.02, T + 3.6, '#5b3d31', 0.55) if g is far else None
    for u in (0.9, 4.9, pw - 4.9, pw - 0.9): wall(far, Q, u - 0.7, u + 0.7, T, zp - 1.35, S, pd - 0.3)
    e = Frame(Q.at(0, 0), Q.at(0, pd)); e2 = Frame(Q.at(pw, pd), Q.at(pw, 0)); post = lambda f, u: block(m, f, u - 0.32, u + 0.32, zp, zp + 1.05, S, 0.12, -0.5, faces='flrb+')
    q3 = Q.sub(0, pw, pd); balustrade(m, q3, 0.4, pw - 0.4, zp, 0.92, S, -0.15, 0.24, 0.36); [post(q3, u) for u in (0.35, 4.9, pw - 4.9, pw - 0.35)]; wall(far, q3, 0, pw, zp, zp + 0.9, S)
    e, e2 = Frame(Q.at(0, 0), Q.at(0, pd)), Frame(Q.at(pw, pd), Q.at(pw, 0)); e, e2 = Frame(e.at(pd), e.at(0)), Frame(e2.at(pd), e2.at(0))
    for f in (Frame(Q.at(0, 0), Q.at(0, pd)), Frame(Q.at(pw, pd), Q.at(pw, 0))): f = f if f.n[0] * (Q.at(pw / 2, 1)[0] - f.a[0]) + f.n[1] * (Q.at(pw / 2, 1)[1] - f.a[1]) < 0 else Frame(f.at(f.L), f.at(0)); balustrade(m, f, 0.2, pd - 0.2, zp, 0.92, S, -0.15, 0.24, 0.36); post(f, pd / 2)
    # terrace, steps down to the street, the two curved drives as straight ramps
    ps = SP; block(m, Q, -1.2, pw + 1.2, z0, T, ps, pd + 1.2, -0.4, faces='flr+'); zg = k.ground(*Q.at(pw / 2, pd + 5)[:2]); n = max(3, round((T - zg) / 0.155)); steps(m, Q, 1.0, pw - 1.0, n, (T - zg) / n, 0.34, k.v('colours.steps'), pd + 1.2, zg, S, 0.9); block(far, Q, -1.2, pw + 1.2, z0, T, ps, pd + 3, faces='flr+')
    for s in (0, 1):
        u0 = -1.2 if not s else pw + 1.2; u1 = -15.0 if not s else pw + 15.0; g = k.ground(*Q.at(u1, 5.5)[:2]) + 0.04; A = [Q.at(u1, 7.2, g), Q.at(u0, 7.2, T), Q.at(u0, 2.6, T), Q.at(u1, 2.6, g)]; A = A if not s else [A[1], A[0], A[3], A[2]]; m.quad('#8d8a84', *A); lo = [Q.at(u1, 7.2, g - 0.6), Q.at(u0, 7.2, z0)]; m.quad(S, *( [lo[0], lo[1], Q.at(u0, 7.2, T + 0.25), Q.at(u1, 7.2, g + 0.25)] if not s else [lo[1], lo[0], Q.at(u1, 7.2, g + 0.25), Q.at(u0, 7.2, T + 0.25)]))
    x, y, _ = Q.at(pw / 2, pd - 1.2); flagpole(m, x, y, zp, 9.0)

    # ---------- the two towers over the corner bays
    zt = LV('tower'); tw = 6.2
    def tower(u0):
        r = box_ring(F, u0, u0 + tw, -0.3 - tw, -0.3); FF = [Frame(p, q) for p, q in zip(r, r[1:] + r[:1])]
        for j, f in enumerate(FF):
            c = tw / 2; a, b = zc + 0.9, zt - 1.45  # pedestal, underside of the cornice
            hidden = j == 2; wall(m, f, 0, tw, zc, a, S, 0.06); wall(far, f, 0, tw, zc, zt - 0.9, B); wall(far, f, 0, tw, zc, a, S, 0.05); wall(far, f, 0, tw, b, b + 0.5, S, 0.4)
            if hidden: wall(m, f, 0, tw, a, b, B)
            else:
                arch_wall(m, f, c - 1.3, c + 1.3, a, b, c - 0.62, c + 0.62, a + 1.75, 0.62, B, 0, 0.25, S, 6); wall(m, f, 0, c - 1.3, a, b, B); wall(m, f, c + 1.3, tw, a, b, B); arch_pane(m, f, c - 0.62, c + 0.62, a, a + 1.75, 0.62, G, -0.22, 6); arch_ring(m, f, c - 0.62, c + 0.62, a + 1.75, 0.62, S, 0.3, 0.08, 6); far.face(G, [f.at(c + q, 0.05, z) for q, z in ((-0.6, a + 0.1), (0.6, a + 0.1), (0.6, a + 2.0), (0, a + 2.4), (-0.6, a + 2.0))])
                for q in (-0.62, 0.62): wall(m, f, c + q - (0.3 if q < 0 else 0), c + q + (0.3 if q > 0 else 0), a, a + 1.75, S, 0.08)
                block(m, f, c - 0.17, c + 0.17, a + 2.2, a + 2.95, S, 0.2)
                with m.fine(): wall(m, f, c - 0.04, c + 0.04, a, a + 2.3, FR, -0.18); wall(m, f, c - 0.62, c + 0.62, a + 1.0, a + 1.07, FR, -0.17); wall(m, f, c - 0.62, c + 0.62, a + 1.7, a + 1.77, FR, -0.17)
                for q in (-1.5, 1.5): block(m, f, c + q - 0.24, c + q + 0.24, a - 0.15, b, S, 0.28, faces='flr'); block(m, f, c + q - 0.42, c + q + 0.42, b - 0.42, b - 0.1, S, 0.4, faces='flr-')
                for h in ((a + 1.35, a + 1.7), (b - 0.75, b - 0.4)):
                    for q in ((0, c - 1.74), (c + 1.74, tw)): wall(m, f, *q, *h, S, 0.05)
            for a_, b_ in ((0, 2.1), (tw - 2.1, tw)): cornice(m, f, a_, b_, b, S, ((0.25, 0.2), (0.55, 0.3)), True, (int(a_ == 0), int(b_ == tw))); block(m, f, a_ if a_ == 0 else b_ - 1.25, a_ + 1.25 if a_ == 0 else b_, b + 0.5, zt - 0.35, B, 0.0, -1.25, faces='flrb'); block(m, f, a_ - 0.08 if a_ == 0 else b_ - 1.33, a_ + 1.33 if a_ == 0 else b_ + 0.08, zt - 0.35, zt - 0.12, S, 0.1, -1.33, faces='flrb+')
            if hidden: wall(m, f, 2.1, tw - 2.1, b, b + 0.5, B); continue
            r0 = 1.72; arch_ring(m, f, c - r0, c + r0, b + 0.35, zt - b - 0.72, S, 0.38, 0.5, 8, 0.55); m.face(B, [f.at(c - r0, 0, b), f.at(c + r0, 0, b)] + [f.at(u, 0, z) for u, z in arch(c - r0, c + r0, b + 0.35, zt - b - 0.72, 8)[::-1]])
            for g in (m, far):  # the round hood runs back over the tower
                A = arch(c - r0 - 0.35, c + r0 + 0.35, b + 0.35, zt - b - 0.36, 8 if g is m else 3)
                for (p, h), (q, i) in zip(A, A[1:]): g.quad(RF, f.at(p, 0.02, h), f.at(q, 0.02, i), f.at(q, -tw + 0.3, i), f.at(p, -tw + 0.3, h))
                if g is far: g.face(S, [f.at(u, 0.05, z) for u, z in A[::-1]][::-1] if False else [f.at(u, 0.05, z) for u, z in A[::-1]])
        for g in (m, far): g.polygon(RF, r, zt - 1.0)
    tower(0.3); tower(L - 0.3 - tw)
    m.polygon(FL, box_ring(F, 0, L, -9, 0.5), zc - 0.02); far.polygon(FL, box_ring(F, 0, L, -9, 0.3), zc - 0.02)

    # ---------- between the towers: balustrade, the clock in its frame, the gable of the hall behind
    ga, gb = 0.3 + tw, L - 0.3 - tw; wall(m, F, ga, gb, zc, zc + 0.75, S, 0.35); balustrade(m, F, ga, gb, zc + 0.75, 0.75, S, 0.25, 0.2, 0.5, S); mid = L / 2; ze, zr = LV('gable_eave'), LV('gable'); gv = -3.0
    for u in (ga + 0.45, gb - 0.45): block(m, F, u - 0.4, u + 0.4, zc + 0.7, zc + 1.8, S, 0.5, -0.1, faces='flrb+')
    wall(far, F, ga, gb, zc, zc + 1.4, S, 0.3); r0 = 1.55; zs = T + 16.0; zq = T + 15.65
    m.face(S, [F.at(mid - r0, 0.55, zc), F.at(mid + r0, 0.55, zc)] + [F.at(u, 0.55, z) for u, z in arch(mid - r0, mid + r0, zs, r0, 8)[::-1]]); arch_ring(m, F, mid - r0, mid + r0, zs, r0, S, 0.38, 0.85, 8, 1.4); block(m, F, mid - r0, mid + r0, zc, zs, S, 0.55, -0.55, faces='lrb')
    m.face(S, [F.at(mid + r0, -0.55, zs), F.at(mid - r0, -0.55, zs)] + [F.at(u, -0.55, z) for u, z in arch(mid - r0, mid + r0, zs, r0, 8)])
    disc(m, F, mid, zq, 1.25, S, 0.62, 12, 0.66, 0.06); disc(m, F, mid, zq, 0.66, k.v('colours.clock'), 0.6, 12)
    with m.fine():
        for i in range(12): a = math.pi * i / 6; ca_, sa = math.cos(a), math.sin(a); m.quad(FR, F.at(mid + ca_ * 0.5 + sa * 0.03, 0.66, zq + sa * 0.5 - ca_ * 0.03), F.at(mid + ca_ * 0.62 + sa * 0.03, 0.66, zq + sa * 0.62 - ca_ * 0.03), F.at(mid + ca_ * 0.62 - sa * 0.03, 0.66, zq + sa * 0.62 + ca_ * 0.03), F.at(mid + ca_ * 0.5 - sa * 0.03, 0.66, zq + sa * 0.5 + ca_ * 0.03))
        wall(m, F, mid - 0.03, mid + 0.03, zq, zq + 0.45, FR, 0.67); wall(m, F, mid, mid + 0.32, zq - 0.03, zq + 0.03, FR, 0.67)
    for s in (-1, 1): block(m, F, mid + s * 2.0 - 0.38, mid + s * 2.0 + 0.38, zc, T + 16.35, S, 0.75, -0.3, faces='flrb+'); block(m, F, mid + s * 2.0 - 0.5, mid + s * 2.0 + 0.5, T + 16.35, T + 16.6, S, 0.85, -0.4, faces='flrb+-')
    far.face(S, [F.at(mid - 2.3, 0.6, zc), F.at(mid + 2.3, 0.6, zc), F.at(mid + 2.2, 0.6, zs), F.at(mid + 1.2, 0.6, zs + 1.6), F.at(mid - 1.2, 0.6, zs + 1.6), F.at(mid - 2.2, 0.6, zs)]); far.face(k.v('colours.clock'), [F.at(mid + 0.8 * math.cos(a * math.pi / 3), 0.65, zq + 0.8 * math.sin(a * math.pi / 3)) for a in range(6)])
    at = lambda z: (mid - ga) * (z - ze) / (zr - ze)
    for g in (m, far): g.face(B, [F.at(ga, gv, zc), F.at(gb, gv, zc), F.at(gb, gv, ze), F.at(mid, gv, zr), F.at(ga, gv, ze)])
    for a in (zc + 1.0, zc + 1.9, ze + 0.35, ze + 1.15, ze + 1.95):  # white courses, cut off by the slopes
        b = a + 0.36; m.quad(S, F.at(ga + max(0, at(a)), gv + 0.05, a), F.at(gb - max(0, at(a)), gv + 0.05, a), F.at(gb - max(0, at(b)), gv + 0.05, b), F.at(ga + max(0, at(b)), gv + 0.05, b))
    for p, q, h, i in ((ga, mid, ze, zr), (mid, gb, zr, ze)):
        for g in (m, far): g.quad(S, F.at(p, gv + 0.35, h - 0.1), F.at(q, gv + 0.35, i - 0.1), F.at(q, gv + 0.35, i + 0.4), F.at(p, gv + 0.35, h + 0.4))
        m.quad(S, F.at(p, gv + 0.35, h + 0.4), F.at(q, gv + 0.35, i + 0.4), F.at(q, gv - 0.3, i + 0.4), F.at(p, gv - 0.3, h + 0.4)); m.quad(S, F.at(q, gv + 0.35, i - 0.1), F.at(p, gv + 0.35, h - 0.1), F.at(p, gv, h - 0.1), F.at(q, gv, i - 0.1))
    for u in (ga + 2.3, gb - 2.3): disc(m, F, u, zc + 2.35, 0.42, G, gv + 0.12, 10); disc(m, F, u, zc + 2.35, 0.85, S, gv + 0.16, 10, 0.42)
    hall = Frame(F.at(ga, gv - 0.3), F.at(ga, -27.4)); hv = gb - ga
    for g in (m, far): gable_roof(g, hall, 0, hall.L, 0, hv, ze, zr - ze + 0.1, RF, 0.0); block(g, hall, 0, hall.L, zw - 1.5, ze, B, hv, faces='flb')
    x, y, _ = F.at(mid, -14.5); zq = LV('cupola')  # the green roof turret
    for g in (m, far): g.box(CU, x, y, zr - 0.6, 2.3, 2.3, 1.1, F.yaw, faces='nesw'); g.box('#5f7f70', x, y, zr + 0.5, 1.7, 1.7, 1.1, F.yaw, faces='nesw'); pyramid(g, [F.at(mid + a, -14.5 + b)[:2] for a, b in ((-1.2, -1.2), (1.2, -1.2), (1.2, 1.2), (-1.2, 1.2))], zr + 1.6, zq - zr - 1.6, CU, 0.0)

    # ---------- the arcades left and right: two storeys in one tall flat arch
    def wing(fr, turn):
        n = k.v('wing_bays'); w = fr.L / n; dv = k.v('veranda_depth'); P = fr.at; hw = 1.45; z1 = T + 4.4; sp = T + 8.55; zf = T + 10.2; L_ = fr.L
        wall(m, fr, 0, L_, z0, T, S, 0.1); wall(m, fr, 0, L_, T, zf, W, -dv)
        for z in (T, z1): m.quad(W, P(0, 0, z), P(L_, 0, z), P(L_, -dv, z), P(0, -dv, z))
        for z in (z1 - 0.35, zf - 0.3): m.quad(W, P(0, -dv, z), P(L_, -dv, z), P(L_, 0, z), P(0, 0, z))
        for a in (0, L_): f = Frame(P(0, 0), P(0, -dv)) if a == 0 else Frame(P(L_, -dv), P(L_, 0)); wall(m, f, 0, dv, T, zf, B)
        for i in range(n):
            u, c = w * i, w * (i + 0.5); arch_wall(m, fr, u, u + w, T, zf, c - hw, c + hw, sp, 0.62, B, 0, 0.55, SL, 6); arch_ring(m, fr, c - hw, c + hw, sp, 0.62, SL, 0.34, 0.07, 6)
            for q in (c - hw - 0.34, c + hw): wall(m, fr, q, q + 0.34, T, sp, SL, 0.07)
            block(m, fr, c - 0.2, c + 0.2, sp + 0.6, zf, SL, 0.2, faces='flr-'); block(m, fr, c - hw, c + hw, z1 - 0.85, z1, SL, -0.1, -0.45, faces='fb-'); balustrade(m, fr, c - hw, c + hw, z1, 1.0, SL, -0.2, 0.22, 0.32)
            for z, d in ((T, 0), (z1, 1)): h = (c - 1.05, c + 1.05, z + 0.9 * d + 0.05, z + 2.75); window(m, fr, *h, G, FR, 4, 3, -dv + 0.06)
            wall(far, fr, c - hw, c + hw, T, z1 - 0.85, '#6b655c', 0.05); wall(far, fr, c - hw, c + hw, z1 + 0.9, sp + 0.45, '#5c564f', 0.05); wall(far, fr, c - hw, c + hw, z1 - 0.85, z1 + 0.9, SL, 0.05)
        for i in range(1, n): block(m, fr, w * i - 0.3, w * i + 0.3, zf - 0.25, zf + 0.75, SL, 0.32)  # where the cartouches are
        head(fr, turn); wall(far, fr, 0, L_, z0, zf, B)
        for g in (m, far): block(g, fr, 1.2, L_ - 2.6, z0, T + 0.75, HE, 3.4, 2.1, faces='flrb+' if g is m else 'f+')  # the hedge in front
    def head(fr, turn, z=None):
        """frieze, cornice with little blocks, pierced parapet: round the whole front building"""
        zf = z or T + 10.2; Lw = fr.L; wall(m, fr, -0.05 * turn[0], Lw + 0.05 * turn[1], zf, zf + 0.7, S, 0.05); cornice(m, fr, 0, Lw, zf + 0.7, S, ((0.3, 0.2), (0.65, 0.3)), False, turn); wall(m, fr, 0, Lw, zf + 1.2, zw - 0.18, S); band(m, fr, 0, Lw, zw - 0.18, zw, S, 0.12, False, turn); f = fr; m.quad(S, f.at(Lw, -0.3, zf + 1.2), f.at(0, -0.3, zf + 1.2), f.at(0, -0.3, zw), f.at(Lw, -0.3, zw)); m.quad(S, f.at(0, 0, zw), f.at(Lw, 0, zw), f.at(Lw, -0.3, zw), f.at(0, -0.3, zw)); wall(far, fr, -0.2 * turn[0], Lw + 0.2 * turn[1], zf, zw, S, 0.2)
        with m.fine():
            n = round(Lw / 0.75)
            for i in range(n): u = Lw * (i + 0.5) / n; wall(m, fr, u - 0.16, u + 0.16, zf + 1.4, zw - 0.32, '#6f6b5e', 0.05)
    wing(Frame(o[4], o[5]), (0, 0)); wing(Frame(o[14], o[15]), (0, 0))

    # ---------- the pavilions at the far ends of the front, one bay wide under a round gable
    def end_front(fr):
        c = fr.L / 2; H = [(c - 0.7, c + 0.7, T + 5.6, T + 8.3)]; wall(m, fr, 0, fr.L, z0, T + 0.9, S, 0.1); pierced(m, fr, 0, fr.L, T + 0.9, T + 10.2, H, B, 0, 0.25, S); courses(m, fr, 0, fr.L, [(T - 0.9, T - 0.5), (T + 8.4, T + 8.75), (T + 9.3, T + 9.65)], H, S, 0.12); window(m, fr, *H[0], G, FR, 2, 4, -0.22); surround(m, fr, H[0], 0.3, S)
        wall(m, fr, c - 1.1, c + 1.1, T + 0.9, T + 3.9, S, 0.08); block(m, fr, c - 1.9, c + 1.9, T + 4.5, T + 4.8, S, 0.7); balustrade(m, fr, c - 0.9, c + 0.9, T + 4.8, 0.7, S, 0.4, 0.2, 0.34)
        for q in (-1.4, 1.4): x, y, _ = fr.at(c + q, 0.36); block(m, fr, c + q - 0.35, c + q + 0.35, T + 4.8, T + 5.5, S, 0.65, faces='flr+'); column(m, x, y, T + 5.5, T + 10.2, 0.27, S, 6); block(m, fr, c + q - 0.35, c + q + 0.35, T + 3.7, T + 4.5, S, 0.5, faces='flr')
        head(fr, (1, 1)); wall(far, fr, 0, fr.L, z0, T + 10.2, B); wall(far, fr, c - 0.75, c + 0.75, T + 5.6, T + 8.3, G, 0.05)
        r0 = 1.9; zs = T + 10.5; m.face(B, [fr.at(u, 0.5, z) for u, z in arch(c - r0, c + r0, zs, 1.9, 8)[::-1]]); arch_ring(m, fr, c - r0, c + r0, zs, 1.9, S, 0.4, 0.95, 8, 1.3); disc(m, fr, c, zs + 0.75, 0.4, G, 0.56, 10); disc(m, fr, c, zs + 0.75, 0.72, S, 0.6, 10, 0.4); far.face(S, [fr.at(u, 0.4, z) for u, z in arch(c - r0 - 0.3, c + r0 + 0.3, zs, 2.2, 4)[::-1]])
    end_front(Frame(o[0], o[3])); end_front(Frame(o[16], o[18]))

    # ---------- the other walls of the front building: brick, two rows of windows, seen only over hedges and between trees
    def plain(m_, fr, turn, zt_, rows, zf=None, c=B, n=None, light=S, courses_=True):
        """brick wall with rows [(foot, height), ...] of windows; zf: top of the brick, above it a stone cornice"""
        L_ = fr.L; zf = zf or zt_ - 0.9; n = n if n is not None else int(L_ / 4.1); wall(m_, fr, 0, L_, z0, zf, c); 
        if m_ is far:
            wall(m_, fr, 0, L_, zf, zt_, light, 0.1)
            if n > 1 and L_ > 9: [wall(m_, fr, 1.2, L_ - 1.2, a, a + h, '#6e4a3d', 0.05) for a, h in rows]
            return
        band(m_, fr, 0, L_, zf, zt_, light, 0.3, False, turn)
        for a, h in rows:
            if courses_: wall(m_, fr, 0, L_, a + h * 0.8, a + h * 0.8 + 0.3, light, 0.05)
            for i in range(n): u = L_ * (i + 0.5) / n; wall(m_, fr, u - 0.85, u + 0.85, a - 0.15, a + h + 0.3, light, 0.08); wall(m_, fr, u - 0.6, u + 0.6, a, a + h, G, 0.13)
    P2 = [(T + 1.0, 2.4), (T + 5.4, 2.6)]; skip = {(o[4], o[5]), (o[14], o[15])}; i0 = {tuple(o[i]): i for i in range(len(o))}
    for a, b in ((3, 4), (15, 16), (18, 19), (19, 20), (20, 22), (22, 23), (23, 25), (25, 28), (28, 29), (29, 30), (30, 31), (32, 33), (33, 34), (34, 35), (36, 37), (37, 38), (38, 39), (39, 42), (42, 43), (43, 44), (44, 45), (45, 46), (46, 47), (47, 48), (48, 0)):
        for g in (m, far): (g is m or math.dist(o[a], o[b]) > 2) and plain(g, Frame(o[a], o[b]), (0, 0), zw, P2)
    for g in (m, far): g.polygon(FL, thin(o, 0.3), zw - 0.5)
    f = Frame(o[4], o[5]); g2 = Frame(o[14], o[15]); hr = LV('wing_ridge') - zw + 0.3
    back = [(f, -3, f.L + 6.2, -17.6, -0.6), (g2, -6.2, g2.L + 3, -17.6, -0.6)]
    for g in (m, far):
        for fr, a, b, v0, v1 in back: hip_roof(g, fr, a, b, v0, v1, zw - 0.3, hr, RF, 0.0)
        a = Frame(o[48], o[0]); hip_roof(g, Frame(o[42], o[0]), 1.0, 26, -9.6, -0.8, zw - 0.3, hr - 0.4, RF, 0.0); hip_roof(g, Frame(o[18], o[25]), 1.0, 25, -9.6, -0.8, zw - 0.3, hr - 0.4, RF, 0.0)
        hip_roof(g, Frame(o[36], o[37]), -8, 25.4, -17.6, -0.5, zw - 0.3, hr, RF, 0.0); hip_roof(g, Frame(o[30], o[31]), 0.3, 33, -17.0, -0.5, zw - 0.3, hr, RF, 0.0)

    # ---------- the three long wings behind (二、三、四東西大樓)
    for pid, zz, ridge, rows in ((rec['parts'][0]['id'], k.v('rear.eave2'), k.v('rear.ridge2'), [(0.6, 1.9), (4.4, 2.0), (8.2, 1.9)]), (rec['parts'][1]['id'], k.v('rear.eave34'), k.v('rear.ridge34'), [(1.3, 2.6), (5.9, 2.8)]), (rec['parts'][2]['id'], k.v('rear.eave34'), k.v('rear.ridge34'), [(1.3, 2.6), (5.9, 2.8)])):
        r = thin(o.parts[pid], 0.2, 1.2); W_ = walls_of(r, 0.0); long_ = max(W_, key=lambda q: q[0].L)[0]; us = [long_.uv(*p) for p in r]; u0, u1, v0 = min(u for u, _ in us), max(u for u, _ in us), min(v for _, v in us)
        for fr, turn in W_:
            for g in (m, far): (g is m or fr.L > 3) and plain(g, fr, turn, zz, rows, courses_=False)
        dep = {rec['parts'][0]['id']: 14.5}.get(pid, 13.6); ends = 7.6
        for g in (m, far):
            g.polygon(FL, r, zz - 0.4)
            if dep == 14.5: hip_roof(g, long_, u0, u1, -dep, 0, zz, ridge - zz, RF, 0.2)
            else:
                hip_roof(g, long_, u0 + 2, u1 - 2, -dep, 0, zz, ridge - zz, RF, 0.2)
                for a in (u0, u1 - ends): c = a + ends / 2; q = Frame(long_.at(a, v0 + 0.3), long_.at(a, 3.4)); q = q if q.n[0] * long_.d[0] + q.n[1] * long_.d[1] > 0 else Frame(q.at(q.L), q.at(0)); gable_roof(g, q, 0, q.L, 0 if q.n[0] * long_.d[0] + q.n[1] * long_.d[1] > 0 else -ends, ends, zz, ridge - zz - 0.6, RF, 0.2, B)
