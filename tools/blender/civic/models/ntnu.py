"""臺灣師範大學: the brick gate house on 和平東路 with four slanting stone piers, the long Gothic administration building behind it and the assembly hall.
The flag, the emblem and the grilles in the openings are left out."""
import math
from ..core import Frame, arch_pane, arch_ring, arch_wall, block, ccw, disc, grow, pierced, wall
from ..parts_edge import fence
from ..parts_office import mix

def build(k, rec, o):
    c = lambda n: k.v('colours.' + n); B, BD, S, P, W, G, D, RF, LN = (c(n) for n in ('brick', 'brick_dark', 'stone', 'pier', 'white', 'glass', 'dark', 'roof', 'line')); m, far = k.near, k.far
    both = lambda fr, u0, u1, lo, hi, col, v=0.0: [wall(q, fr, u0, u1, lo, hi, col, v) for q in (m, far)]

    # ================ the administration building
    x, y = [sum(p[i] for p in o) / len(o) for i in (0, 1)]; z = k.ground(x, y); e = -0.9; H, HT = k.v('eave'), k.v('top'); s1, t1, st, s2, t2, s3, t3, bd = k.v('levels'); rows = ((s1, t1), (s2, t2), (s3, t3)); pp = k.v('pair_pitch')
    def pair(fr, u, w=2.0, rs=rows, back=False):
        """two sash windows in a stone surround, a small light over each"""
        for lo, hi in rs:
            wall(m, fr, u - w / 2 - 0.22, u + w / 2 + 0.22, lo - 0.2, hi + 0.22, S, 0.05); wall(m, fr, u - w / 2, u + w / 2, lo, hi, W, 0.09)
            for a, b in ((-w / 2 + 0.08, -0.13), (0.13, w / 2 - 0.08)):
                for p, q in ((lo + 0.08, lo + (hi - lo) * 0.62), (lo + (hi - lo) * 0.70, hi - 0.08)): wall(m, fr, u + a, u + b, p, q, G, 0.13)
            with m.fine():
                for a, b in ((-w / 2 + 0.08, -0.13), (0.13, w / 2 - 0.08)): q = u + (a + b) / 2; wall(m, fr, q - 0.025, q + 0.025, lo + 0.1, hi - 0.1, W, 0.16); wall(m, fr, u + a, u + b, lo + (hi - lo) * 0.31, lo + (hi - lo) * 0.31 + 0.06, W, 0.16)
    def quoin(fr, u, w=0.45, hi=None, v=0.07):
        """an upright strip of stone, its edge toothed into the brick"""
        block(m, fr, u - w / 2, u + w / 2, st, hi or bd, S, v, faces='flr')
        with m.fine():
            for i in range(int(((hi or bd) - st) / 1.15)): a = st + 0.3 + 1.15 * i; wall(m, fr, u - w / 2 - 0.16, u + w / 2 + 0.16, a, a + 0.55, S, v - 0.01)
    def body(fr, u0, u1, top=H, stone=True):
        """brick from the string course up, stone below it with patches of brick, a stone course under the parapet"""
        both(fr, u0, u1, e, st, S); both(fr, u0, u1, st, top, B); block(m, fr, u0, u1, st - 0.12, st + 0.18, S, 0.16, faces='f+-'); block(m, fr, u0, u1, bd, bd + 0.35, S, 0.14, faces='f+-'); wall(m, fr, u0, u1, top - 0.22, top, S, 0.05)
    def patches(fr, u, w):
        with m.fine(): [wall(m, fr, u - w / 2, u + w / 2, a, a + 0.32, B, 0.05) for a in (0.95, 1.6, 2.25, 2.9)]
    cx = 4238.7; hw = k.v('pavilion') / 2; E = [Frame(p, q, z) for p, q in zip(o, o[1:] + o[:1])]; north = [f for f in E if f.n[1] > 0.7 and f.L > 9]
    strips = lambda fr, a, b: [wall(far, fr, a + 0.6, b - 0.6, lo, hi, mix(mix(G, W, 0.45), B if lo > st else S, 0.35), 0.05) for lo, hi in rows]  # seen from afar a row of windows is one pale strip
    for f in E:
        if math.dist(f.at(f.L / 2)[:2], (cx, 2366.5)) < 2.4: continue  # the bay on the ground plan stands over an open gate
        if f.n[1] > 0.7 and f.L > 2.5:  # towards the road: pairs of windows, a pier between every two; what lies in the pavilion comes below
            a, b = 0.0, f.L; mid = f.uv(cx, f.at(0)[1])[0]
            if 0 < mid - hw + 8 and mid < f.L + 8:  # the wall that runs into the pavilion
                if mid > f.L / 2: b = min(b, mid - hw)
                else: a = max(a, mid + hw)
            body(f, 0, f.L); n = max(1, int((b - a - 0.5) / pp)); lead = (b - a - n * pp) / 2
            for i in range(n): u = a + lead + pp * (i + 0.5); pair(f, u); (i % 2 == 0 or n < 4) and i and quoin(f, u - pp / 2); patches(f, u - pp / 2, 0.5)
            quoin(f, a + 0.3); quoin(f, b - 0.3); strips(f, a, b)
        elif f.L > 2.5:
            body(f, 0, f.L); n = max(1, int((f.L - 1) / (pp * 1.35))); [pair(f, f.L * (i + 0.5) / n) for i in range(n)]; strips(f, 0, f.L)
        else: body(f, 0, f.L)
    ring = [(p[0], p[1]) for p in o]; [q.polygon(RF, ring, z + H - 0.02) for q in (far,)]; m.polygon('#8b8880', ring, z + H - 0.9)
    I = grow(ring, -0.35)
    for i in range(len(ring)): a, b, p, q = ring[i], ring[(i + 1) % len(ring)], I[i], I[(i + 1) % len(I)]; m.quad(S, (*a, z + H), (*b, z + H), (*q, z + H), (*p, z + H)); m.quad(BD, (*q, z + H - 0.9), (*p, z + H - 0.9), (*p, z + H), (*q, z + H))
    # ---------- the pavilion in the middle: four stone piers, a pair of windows on either side, the bay window over the pointed gate
    d = ((4259.5 - 4214.0), (2363.3 - 2367.3)); q = math.hypot(*d); d = (d[0] / q, d[1] / q); py = 2365.28; F = Frame((cx + d[0] * hw, py + d[1] * hw + 0.35), (cx - d[0] * hw, py - d[1] * hw + 0.35), z); L = F.L; M = L / 2; ow, oo = k.v('oriel.width') / 2, k.v('oriel.out'); aw, sp, at = k.v('arch.width') / 2, k.v('arch.spring'), k.v('arch.top'); hp = H + 0.6
    for a, b in ((0, M - ow), (M + ow, L)):
        both(F, a, b, e, st, S); both(F, a, b, st, hp, B); block(m, F, a, b, st - 0.12, st + 0.18, S, 0.16, faces='f+-'); block(m, F, a, b, bd, bd + 0.35, S, 0.14, faces='f+-'); pair(F, (a + b) / 2, 2.2); strips(F, a + 0.6, b - 0.6)
        for u in (a + 0.5, b - 0.45):
            block(m, F, u - 0.42, u + 0.42, e, hp + 0.35, S, 0.3, faces='flr+'); block(far, F, u - 0.42, u + 0.42, e, hp + 0.35, S, 0.3, faces='f')
            with m.fine(): [wall(m, F, u - 0.2, u + 0.2, z0, z0 + 0.7, B, 0.35) for z0 in (1.0, 2.2, 4.9, 6.6, 8.3, 10.0, 11.6, H - 0.6)]
        block(m, F, a, b, hp - 0.02, hp + 0.12, S, 0.12, -0.45, faces='fb+-')
    for u in (0, L): both(Frame(F.at(0, -1.2), F.at(0, 0), z) if u == 0 else Frame(F.at(L, 0), F.at(L, -1.2), z), 0, 1.2, e, hp, B)
    seg = 6; arch_wall(m, F, M - ow, M + ow, e, st + 0.7, M - aw, M + aw, sp, at - sp, S, 0.0, 1.6, soffit='#6f6a60', seg=seg, ring=S, rw=0.4, rv=0.12); arch_pane(m, F, M - aw, M + aw, e, sp, at - sp, D, -1.6, seg); arch_pane(far, F, M - aw, M + aw, e, sp, at - sp, D, 0.05, 4); both(F, M - ow, M + ow, st + 0.7, hp, B); wall(far, F, M - ow, M + ow, e, st + 0.7, S)
    P_ = [F.at(M - ow, 0), F.at(M - ow * 0.62, oo), F.at(M + ow * 0.62, oo), F.at(M + ow, 0)]; lo, hi = st + 0.85, H - 0.5
    for i, (a, b) in enumerate(zip(P_, P_[1:])):
        g = Frame(a, b, z); [wall(t, g, 0, g.L, lo, hi, S) for t in (m, far)]; wall(m, g, 0, g.L, hi, H + 0.25, B); wall(m, g, 0, g.L, H + 0.25, H + 0.5, S); wall(far, g, 0, g.L, hi, H + 0.5, B); block(m, g, -0.05, g.L + 0.05, hi - 0.25, hi, S, 0.12, faces='f+-'); n = 3 if i == 1 else 1; w = g.L / n
        for a_, b_ in ((s2, t2), (s3, t3)):
            for j in range(n):
                for p, q in ((a_ + 0.05, a_ + 1.62), (a_ + 1.85, b_ - 0.02)): wall(m, g, w * j + 0.16, w * (j + 1) - 0.16, p, q, W, 0.05); wall(m, g, w * j + 0.24, w * (j + 1) - 0.24, p + 0.08, q - 0.08, G, 0.09)
            wall(far, g, 0.2, g.L - 0.2, a_, b_, mix(G, W, 0.45), 0.05)
        with m.fine(): [disc(m, g, w * (j + 0.5), t2 + 0.95, 0.3, mix(S, D, 0.3), 0.05, 4) for j in range(n)]; [wall(m, g, w * j + 0.2, w * (j + 1) - 0.2, t3 + 0.35, hi - 0.4, mix(S, D, 0.18), 0.05) for j in range(n)]
    for t in (m, far): t.face(S, [(p[0], p[1], z + H + 0.5) for p in P_])
    m.face(S, [(p[0], p[1], z + lo) for p in P_][::-1]); c0 = [F.at(M - ow * 0.7, 0.02, lo - 0.75), F.at(M + ow * 0.7, 0.02, lo - 0.75)]; q = [(p[0], p[1], z + lo) for p in P_]; m.quad(S, c0[0], c0[1], q[2], q[1]); m.face(S, [q[0], c0[0], q[1]]); m.face(S, [c0[1], q[3], q[2]])
    gz = HT - 1.7; gw = ow + 0.55
    for t in (m, far):
        t.face(B, [F.at(M - gw, 0.02, hp), F.at(M + gw, 0.02, hp), F.at(M + gw, 0.02, gz - 0.4), F.at(M + ow * 0.8, 0.02, gz), F.at(M, 0.02, HT), F.at(M - ow * 0.8, 0.02, gz), F.at(M - gw, 0.02, gz - 0.4)]); t.face(BD, [F.at(M + gw, -0.4, hp - 1), F.at(M - gw, -0.4, hp - 1), F.at(M - gw, -0.4, gz - 0.4), F.at(M - ow * 0.8, -0.4, gz), F.at(M, -0.4, HT), F.at(M + ow * 0.8, -0.4, gz), F.at(M + gw, -0.4, gz - 0.4)])
    R = [(M - gw, gz - 0.4), (M - ow * 0.8, gz), (M, HT), (M + ow * 0.8, gz), (M + gw, gz - 0.4)]
    for (a, za), (b, zb) in zip(R, R[1:]): m.quad(S, F.at(a, 0.12, za), F.at(b, 0.12, zb), F.at(b, -0.45, zb), F.at(a, -0.45, za)); m.quad(S, F.at(a, 0.1, za - 0.22), F.at(b, 0.1, zb - 0.22), F.at(b, 0.1, zb), F.at(a, 0.1, za))
    for a in (M - gw, M + gw): m.quad(B, F.at(a, -0.4, hp), F.at(a, 0.02, hp), F.at(a, 0.02, gz - 0.4), F.at(a, -0.4, gz - 0.4)) if a < M else m.quad(B, F.at(a, 0.02, hp), F.at(a, -0.4, hp), F.at(a, -0.4, gz - 0.4), F.at(a, 0.02, gz - 0.4))
    disc(m, F, M, gz + 0.05, 0.62, S, 0.09, 4); [disc(m, f, f.L * u, H - 0.55, 0.28, S, 0.05, 4) for f in north if f.L > 15 for u in (0.2, 0.75)]

    # ================ the assembly hall: its front looks east. Two square corner blocks, a wide brick gable, a porch of three openings
    r = ccw(next(p['ring'] for p in rec['parts'] if p['id'] == 'hall')); z = min(k.ground(*p) for p in r); hc, hg, pt, he, hs = (k.v('hall.' + n) for n in ('corner_height', 'gable', 'porch_height', 'eave', 'side_height'))
    A, Bp = (4176.1, 2381.0), (4178.05, 2404.8); f = Frame(A, Bp, z); L = f.L; cw = 4.7; back = -30.2; f0 = f.sub(0, L, 0)
    def box(u0, u1, v0, v1, lo, hi, col, top, faces='flrb'):
        for q in (m, far): block(q, f, u0, u1, lo, hi, col, v1, v0, top, faces=faces + '+')
    for u0, u1 in ((0, cw), (L - cw, L)):
        box(u0, u1, -5.0, 0.0, e, hc, B, '#8b8880'); block(m, f, u0 - 0.1, u1 + 0.1, hc - 0.3, hc + 0.05, S, 0.12, -5.1, faces='flrb+-'); block(m, f, u0 - 0.15, u1 + 0.15, e, 1.1, S, 0.18, -5.15, faces='flrb+'); a, b = (u0 + 0.9, u1 - 0.9)
        wall(m, f, a, b, 1.1, hc - 0.9, S, 0.05); [wall(m, f, a + 0.25 + 1.3 * i, a + 1.35 + 1.3 * i, 6.3, 8.8, D, 0.09) for i in (0, 1)]; [disc(m, f, a + 0.8 + 1.3 * i, hc - 1.7, 0.42, mix(S, D, 0.25), 0.09, 4) for i in (0, 1)]; wall(m, f, a + 0.3, b - 0.3, 1.6, 5.6, mix(S, '#ffffff', 0.12), 0.09); wall(far, f, a, b, 1.1, hc - 0.9, S, 0.05); wall(far, f, a + 0.3, b - 0.3, 6.3, 8.8, D, 0.08)
        with m.fine(): [wall(m, f, u0, u0 + 0.8, h, h + 0.35, S, 0.05) or wall(m, f, u1 - 0.8, u1, h, h + 0.35, S, 0.05) for h in (1.6, 2.4, 3.2, 4.0)]
    g0, g1 = 2.6, L - 2.6; M = L / 2; gv = -4.2; gf = f.sub(g0, g1, gv); w = gf.L
    for q in (m, far):
        q.face(B, [gf.at(0, 0, pt - 1), gf.at(w, 0, pt - 1), gf.at(w, 0, he), gf.at(w - 2.2, 0, he + 0.5), gf.at(w / 2, 0, hg), gf.at(2.2, 0, he + 0.5), gf.at(0, 0, he)])
        for u, s in ((0, 1), (w, -1)):  # long sides and roof
            p, r_ = gf.at(u, 0, 0), gf.at(u, back - gv, 0); a, b = (r_, p) if s == 1 else (p, r_); g = Frame(a[:2], b[:2], z); wall(q, g, 0, g.L, e, he, B); n = 5
            [wall(q, g, g.L * (i + 0.5) / n - 1.0, g.L * (i + 0.5) / n + 1.0, 6.2, 9.4, D, 0.05) for i in range(n)]; [wall(m, g, g.L * i / n - 0.35, g.L * i / n + 0.35, hs, he - 0.3, S, 0.05) for i in range(1, n)] if q is m else 0
        q.quad(RF, gf.at(w, -0.3, he), gf.at(w, back - gv, he), gf.at(w / 2, back - gv, hg - 0.4), gf.at(w / 2, -0.3, hg - 0.4)); q.quad(RF, gf.at(0, back - gv, he), gf.at(0, -0.3, he), gf.at(w / 2, -0.3, hg - 0.4), gf.at(w / 2, back - gv, hg - 0.4)); q.face(B, [gf.at(w, back - gv, e), gf.at(0, back - gv, e), gf.at(0, back - gv, he), gf.at(w / 2, back - gv, hg - 0.4), gf.at(w, back - gv, he)])
    R = [(0, he), (2.2, he + 0.5), (w / 2, hg), (w - 2.2, he + 0.5), (w, he)]
    for (a, za), (b, zb) in zip(R, R[1:]): m.quad(S, gf.at(a, 0.12, za), gf.at(b, 0.12, zb), gf.at(b, -0.45, zb), gf.at(a, -0.45, za)); m.quad(S, gf.at(a, 0.1, za - 0.28), gf.at(b, 0.1, zb - 0.28), gf.at(b, 0.1, zb), gf.at(a, 0.1, za))
    for u in (w / 2 - 4.7, w / 2, w / 2 + 4.7):  # double round windows under one stone arch
        arch_pane(m, gf, u - 1.65, u + 1.65, pt - 0.2, 8.5, 1.25, S, 0.06, 7); arch_pane(far, gf, u - 1.65, u + 1.65, pt, 8.5, 1.25, S, 0.05, 3); [arch_pane(m, gf, u + s * 0.68 - 0.5, u + s * 0.68 + 0.5, 7.7, 8.5, 0.5, D, 0.1, 5) for s in (-1, 1)]
    [disc(m, gf, w / 2 + s * 2.35, 10.0, 0.42, S, 0.06, 8) for s in (-1, 1)]; [wall(m, gf, w / 2 - a, w / 2 + a, h, h + 0.25, S, 0.05) for a, h in ((6.6, 10.75), (5.0, 11.5), (3.4, 12.25))]; wall(m, gf, w / 2 - 0.75, w / 2 + 0.75, 11.0, 13.1, S, 0.09); [wall(m, gf, w / 2 + s * 0.35 - 0.25, w / 2 + s * 0.35 + 0.25, 11.2, 12.8, D, 0.13) for s in (-1, 1)]
    a, b = cw - 0.3, L - cw + 0.3; pf = f.sub(a, b, 0.75); w = pf.L; ow_ = 3.5; cs = [w / 2 + s * 4.35 for s in (-1, 0, 1)]; pd = 4.6  # the porch
    pierced(m, pf, 0, w, e, pt - 0.7, [(u - ow_ / 2, u + ow_ / 2, e, 4.3) for u in cs], B, 0, 0.9, S); wall(m, pf, 0, w, pt - 0.7, pt, S, 0.06); block(m, pf, -0.1, w + 0.1, pt - 0.05, pt + 0.12, S, 0.2, -0.4, faces='flrb+-'); wall(far, pf, 0, w, e, pt, B); [wall(far, pf, u - ow_ / 2, u + ow_ / 2, e, 4.3, D, 0.05) for u in cs]; wall(far, pf, 0, w, pt - 0.7, pt, S, 0.05)
    for i in range(2): u = (cs[i] + cs[i + 1]) / 2; block(m, pf, u - 0.42, u + 0.42, e, pt + 0.25, S, 0.28, faces='flr+'); m.quad(S, pf.at(u - 0.42, 0.28, pt + 0.25), pf.at(u + 0.42, 0.28, pt + 0.25), pf.at(u, 0.0, pt + 0.8), pf.at(u, 0.0, pt + 0.8))
    for u in (cs[0] - ow_ / 2 - 0.35, cs[2] + ow_ / 2 + 0.35): wall(m, pf, u - 0.35, u + 0.35, e, 4.3, S, 0.06)
    wall(m, pf, cs[0] - ow_ / 2 - 0.7, cs[2] + ow_ / 2 + 0.7, 4.3, 4.75, S, 0.06); k.text('堂禮', pf, w / 2, 5.0, 0.75, c('gold'), v=0.12, gap=0.9)
    for q in (m, far): q.quad('#8b8880', pf.at(0, 0, pt), pf.at(w, 0, pt), pf.at(w, -pd - 0.6, pt), pf.at(0, -pd - 0.6, pt)); g = Frame(pf.at(0, -pd)[:2], pf.at(0, 0)[:2], z); wall(q, g, 0, pd, e, pt, B); g = Frame(pf.at(w, 0)[:2], pf.at(w, -pd)[:2], z); wall(q, g, 0, pd, e, pt, B)
    wall(m, pf, 0.1, w - 0.1, e, pt - 0.7, '#a89f90', -pd + 0.8); [wall(m, pf, u - 1.3 + 1.6 * i, u - 0.2 + 1.6 * i, 0.5, 3.2, '#5b2f24', -pd + 0.86) for u in cs for i in (0, 1)]; m.quad('#8d877b', pf.at(0, 0, 0.45), pf.at(w, 0, 0.45), pf.at(w, -pd, 0.45), pf.at(0, -pd, 0.45)); block(m, pf, 0.4, w - 0.4, e, 0.22, S, 0.5, faces='flr+')
    for s in (0, 1):  # the low aisles along both sides and the back
        g = Frame(f.at(0, -30.2)[:2], f.at(0, -5.0)[:2], z) if s == 0 else Frame(f.at(L, -5.0)[:2], f.at(L, -30.2)[:2], z)
        for q in (m, far): block(q, g, 0, g.L, e, hs, B, 0, -2.8, top='#8b8880', faces='flr+')
        block(m, g, 0, g.L, hs - 0.3, hs + 0.05, S, 0.1, faces='f+-'); block(m, g, 0, g.L, e, 0.9, S, 0.1, faces='f+'); [wall(m, g, g.L * (i + 0.5) / 8 - 0.7, g.L * (i + 0.5) / 8 + 0.7, 1.5, 3.4, D, 0.05) for i in range(8)]

    # ================ the gate house on the road
    a, b = k.v('gatehouse.front'); z = min(k.ground(*a), k.ground(*b)); f = Frame(a, b, z); L = f.L; hr = k.v('gatehouse.room'); hf, hb = k.v('gatehouse.pier'), k.v('gatehouse.pier_back'); b0, b1 = k.v('gatehouse.beam'); q0, q1 = k.v('gatehouse.side_beam'); PR = k.v('gatehouse.piers'); dp = 3.7
    def pier(q, u0, u1, v0=-5.4, v1=1.25):
        """brick below, stone above; pointed in front and at the back, its top falling to the back in one long slope"""
        um, w = (u0 + u1) / 2, u1 - u0; t = 1.0 if w > 2 else 0.8; H6 = [(u0, v1 - t), (um, v1), (u1, v1 - t), (u1, v0 + t), (um, v0), (u0, v0 + t)]; hh = lambda v: hf if v > v1 - t - 0.6 else hb + (hf - hb) * (v - v0) / (v1 - v0); ls = 6.7
        for (p, v), (r_, s) in zip(H6, H6[1:] + H6[:1]):
            A_, B_ = f.at(p, v, 0), f.at(r_, s, 0); zz = lambda pt_, h: (pt_[0], pt_[1], z + h); q.quad(B, zz(A_, e), zz(B_, e), zz(B_, ls), zz(A_, ls)); q.quad(P, zz(A_, ls), zz(B_, ls), zz(B_, hh(s)), zz(A_, hh(v)))
        q.face(P, [f.at(p, v, hh(v)) for p, v in H6])
        if q is m:
            for lo, hi, c_, out in ((ls - 0.18, ls, LN, 0.1), (ls + 1.05, ls + 1.2, P, 0.09)):
                H7 = [(um + (p - um) * (1 + out / (w / 2)), v + (out if v > -2 else -out)) for p, v in H6]
                for (p, v), (r_, s) in zip(H7, H7[1:] + H7[:1]): q.quad(c_, f.at(p, v, lo), f.at(r_, s, lo), f.at(r_, s, hi), f.at(p, v, hi))
                q.face(c_, [f.at(p, v, hi) for p, v in H7])
        k.solid([f.at(p, v)[:2] for p, v in H6], hf) if q is m else 0
    for q in (m, far): [pier(q, *p) for p in PR]
    for u0, u1, v0 in ((0.0, PR[0][0] + 0.2, -dp), (PR[3][1] - 0.2, L, -dp)):  # the rooms at both ends
        for q in (m, far): block(q, f, u0, u1, e, hr - 1.0, B, 0, v0, faces='flrb' if q is m else 'flr'); block(q, f, u0, u1, hr - 1.0, hr, P, 0.02, v0, faces='flrb+' if q is m else 'flr+')
        block(m, f, u0 - 0.1, u1, hr - 1.15, hr - 1.0, LN, 0.12, v0 - 0.1, faces='flrb+-'); u = 1.4 if u0 == 0 else L - 1.4; w = 0.55; wall(m, f, u - w, u + w, 0.8, hr - 1.4, P, 0.05); [wall(m, f, u - w + 0.15, u + w - 0.15, lo, hi, W, 0.09) or wall(m, f, u - w + 0.22, u + w - 0.22, lo + 0.08, hi - 0.08, G, 0.13) for lo, hi in ((1.0, 2.5), (4.0, 5.5))]; [wall(far, f, u - w, u + w, lo, hi, G, 0.05) for lo, hi in ((1.0, 2.5), (4.0, 5.5))]; k.solid([f.at(*p)[:2] for p in ((u0, 0), (u1, 0), (u1, v0), (u0, v0))], hr)
    for (u0, u1), lo, hi in (((PR[0][1], PR[1][0]), q0, q1), ((PR[1][1], PR[2][0]), b0, b1), ((PR[2][1], PR[3][0]), q0, q1)):  # beams over the three openings, the deck behind them
        for q in (m, far): block(q, f, u0 - 0.3, u1 + 0.3, lo, hi, P, 0.1, -0.5, faces='fb+-' if q is m else 'f+'); block(q, f, u0 - 0.3, u1 + 0.3, lo + 0.1, lo + 0.5, P, -0.5, -3.6, faces='b+-') if q is m else 0
        block(m, f, u0 - 0.3, u1 + 0.3, lo - 0.12, lo + 0.1, LN, 0.25, 0.0, faces='f+-'); wall(m, f, u0 - 0.3, u1 + 0.3, hi - 0.16, hi, mix(P, '#ffffff', 0.2), 0.16)
    k.text('學大範師灣臺立國', f, L / 2, b0 + 0.45, 0.72, c('letter'), v=0.17, gap=0.1)
    h = k.v('wall_height')
    for ln in ('wall_line', 'wall_line_w'): fence(k, k.v(ln)[::-1], h, 0, B, post=5.0, pw=0.5, t=0.3, pc=B, cope=P)
