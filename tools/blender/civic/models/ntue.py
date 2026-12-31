"""臺北教育大學: the brick gate on 和平東路, one wide flat arch on pairs of short round columns between two small doors, and the two brick blocks that stand over it."""
from ..core import Frame, arch_ring, arch_wall, block, disc, wall
from ..parts_edge import fence
from ..parts_office import relief, relief_far

def build(k, rec, o):
    c = lambda n: k.v('colours.' + n); B, B2, CO, S, D, PL, G, SI, RF = (c(n) for n in ('brick', 'brick2', 'course', 'stone', 'dark', 'plinth', 'glass', 'sill', 'roof')); m, far = k.near, k.far
    a, b = (5987.77, 2211.19), (5963.06, 2212.55); z = min(k.ground(*a), k.ground(*b), k.ground(5987, 2205)); f = Frame(a, b, z); L, M = f.L, f.L / 2; e = -0.5; dp = 6.62
    HM, HS, pl = (k.v('gatehouse.' + n) for n in ('middle', 'shoulder', 'plinth')); m0, m1 = k.v('gatehouse.middle_at'); ah, sp, ri, rw = (k.v('arch.' + n) for n in ('half', 'spring', 'rise', 'ring')); dw, dh, da = k.v('side_door.width') / 2, k.v('side_door.height'), k.v('side_door.at')
    back = Frame(f.at(L, -dp)[:2], f.at(0, -dp)[:2], z); W = M - ah - 0.02, M + ah + 0.02  # the bay of the arch
    for g, front in ((f, True), (back, False)):  # both faces are alike; the back has no letters
        for q, seg in ((m, 10), (far, 5)):
            arch_wall(q, g, *W, e, 7.0, M - ah, M + ah, sp, ri, B, 0, dp / 2, soffit=S, seg=seg); wall(q, g, *W, 7.0, HM - 0.95, B)
            for s in (-1, 1):  # the wall with the small door, the plain end
                d0, d1 = sorted((M + s * (da - dw), M + s * (da + dw))); w0, w1 = sorted((M + s * (ah + 0.02), M + s * M)); shoulder = (0, m0) if s < 0 else (m1, L)
                wall(q, g, w0, d0, e, dh, B); wall(q, g, d1, w1, e, dh, B); wall(q, g, w0, w1, dh, HS - 0.65, B); wall(q, g, *(sorted((shoulder[1] if s < 0 else shoulder[0], W[0] if s < 0 else W[1]))), HS - 0.65, HM - 0.95, B)
                if front:  # sides and ceiling of the passage
                    for u in (d0, d1): h = Frame(f.at(u, 0)[:2], f.at(u, -dp)[:2], z) if u == d0 else Frame(f.at(u, -dp)[:2], f.at(u, 0)[:2], z); wall(q, h, 0, dp, e, dh, S)
                    q.quad(S, f.at(d0, -dp, dh), f.at(d1, -dp, dh), f.at(d1, 0, dh), f.at(d0, 0, dh))
        arch_ring(m, g, M - ah, M + ah, sp, ri, S, rw, 0.12, 10, thick=0.3); arch_ring(m, g, M - ah + 0.02, M + ah - 0.02, sp, ri, D, 0.22, 0.2, 10)
        wall(m, g, M - 0.3, M + 0.3, sp + ri + 0.1, sp + ri + rw + 0.42, S, 0.32); block(m, g, M - 0.3, M + 0.3, sp + ri + 0.1, sp + ri + rw + 0.42, S, 0.32, 0.1, faces='lr+-')
        for s in (-1, 1):
            with m.fine(): u = M + s * 1.95; m.quad(CO, g.at(u - 0.07, 0.05, 6.55), g.at(u + 0.07, 0.05, 6.55), g.at(u + 0.07 + s * 0.35, 0.05, 7.3), g.at(u - 0.07 + s * 0.35, 0.05, 7.3))
            # plinth, pair of columns, block over them
            p0, p1 = sorted((M + s * (ah - 0.15), M + s * (ah + 2.0))); [block(q, g, p0, p1, e, pl, PL, 0.35, -0.3, faces='flr+') for q in (m, far)]; block(m, g, p0 - 0.06, p1 + 0.06, pl - 0.2, pl, D, 0.42, -0.3, faces='flr+-')
            wall(m, g, p0, p1, pl, 4.55, S, 0.05); block(m, g, p0 + 0.05, p1 - 0.05, 3.75, 4.6, S, 0.42, 0.0, faces='flr+-'); disc(m, g, (p0 + p1) / 2, 4.15, 0.26, D, 0.47, 8)
            for i in (-1, 1): x, y, _ = g.at((p0 + p1) / 2 + i * 0.42, 0.14); m.cyl(S, x, y, z + pl, k.v('column') / 2, 3.75 - pl, 10, cap=False)
            # striped stone at the ends, grey base
            q0, q1 = sorted((M + s * (da + dw), M + s * M)); block(m, g, q0, q1, e, pl, PL, 0.12, 0.0, faces='flr+'); w1 = 0.75
            for q_ in ((q0, q0 + w1), (q1 - w1, q1)):
                for i in range(3): wall(m, g, *q_, pl + 0.12 + 0.72 * i, pl + 0.5 + 0.72 * i, S, 0.05)
            with m.fine(): [wall(m, g, 0 if s < 0 else M + ah + 0.9, M - ah - 0.9 if s < 0 else L, h, h + 0.05, CO, 0.05) for h in (4.3, 4.75, 5.2, 5.65, 6.1, 6.55)]
        for (u0, u1), top, n in (((0, m0), HS, 2), ((m1, L), HS, 2), ((m0, m1), HM, 3)):  # the dark cornices in steps
            h0 = top - (0.95 if n == 3 else 0.65); lip = [(h0, h0 + 0.3, 0.12), (h0 + 0.3, h0 + 0.62, 0.3), (h0 + 0.62, top, 0.2)][:n] if n == 3 else [(h0, h0 + 0.3, 0.12), (h0 + 0.3, top, 0.3)]
            for lo, hi, v in lip: block(m, g, u0 - (v if n == 3 or u0 < 1 else 0), u1 + (v if n == 3 or u1 > L - 1 else 0), lo, hi, D if v > 0.15 else S, v, 0.0, faces='flr+-')
            wall(far, g, u0, u1, h0, top, D)
    for u0, u1, h in ((0, m0, HS), (m0, m1, HM), (m1, L, HS)):  # ends, steps and tops
        for q in (m, far):
            q.quad(RF, f.at(u0, 0, h), f.at(u1, 0, h), f.at(u1, -dp, h), f.at(u0, -dp, h)); lo0 = e if u0 == 0 else HS; lo1 = e if u1 == L else HS
            if u0 == 0 or h == HM: g = Frame(f.at(u0, -dp)[:2], f.at(u0, 0)[:2], z); wall(q, g, 0, dp, lo0, h - 0.65, B); wall(q, g, 0, dp, h - 0.65, h, D)
            if u1 == L or h == HM: g = Frame(f.at(u1, 0)[:2], f.at(u1, -dp)[:2], z); wall(q, g, 0, dp, lo1, h - 0.65, B); wall(q, g, 0, dp, h - 0.65, h, D)
    k.text('國立臺北教育大學', f, M, 7.5, 0.72, c('gold'), v=0.1, gap=0.62); k.text('National Taipei University of Education', f, M, 7.0, 0.42, c('gold'), v=0.1, gap=-0.155)
    for s in (-1, 1): k.solid([f.at(M + s * u, v)[:2] for u, v in ((ah, 0.3), (da - dw, 0.3), (da - dw, -dp - 0.3), (ah, -dp - 0.3))], HS); k.solid([f.at(M + s * u, v)[:2] for u, v in ((da + dw, 0), (M, 0), (M, -dp), (da + dw, -dp))], HS)

    # ---------- the two brick blocks: windows in bays, small upright openings in a row under the roof line
    H1, H2 = k.v('admin_height'), k.v('top'); n1, n2 = k.v('storeys'), k.v('duxing_storeys')
    for pid, H, n in (('admin', H1, n1), ('duxing', H2, n2), ('library', H1, n1)):
        r = [tuple(p) for p in next(p['ring'] for p in rec['parts'] if p['id'] == pid)]; z = min(k.ground(*p) for p in r); fh = (H - 1.6) / n
        for p, q in zip(r, r[1:] + r[:1]):
            g = Frame(p, q, z)
            if g.L < 0.3: continue
            bays = max(1, round(g.L / k.v('bay'))); lead = 0.6; t = fh * (n - 1)
            wall(m, g, 0, g.L, -0.6, 0, B2)
            if g.L < 3.5: [wall(x, g, 0, g.L, 0 if x is m else -0.6, H, B2) for x in (m, far)]; continue
            if g.n[1] < -0.5 or pid == 'library': relief_far(m, g, 0, g.L, 0, t, n - 1, bays, B2, G, 1.5, 0.75, 1.15, lead=lead); wall(m, g, 0, g.L, t, H, B2); wall(far, g, 0, g.L, -0.6, H, B2); continue  # the side away from the road
            relief(m, g, 0, g.L, 0, t, n - 1, bays, B2, G, 1.5, 0.75, 1.15, 0.3, mull=1, mc=SI, lead=lead, pv=0.08); wall(m, g, 0, g.L, t, H, B2)
            with m.fine(): [wall(m, g, lead, g.L - lead, fh * i + 1.38, fh * i + 1.5, SI, 0.02) for i in range(n - 1)]
            sl = bays * 3; [wall(m, g, u - 0.22, u + 0.22, t + 1.0, t + 2.3, G, 0.05) for u in (lead + 0.6 + (g.L - 2 * lead - 1.2) * (i + 0.5) / sl for i in range(sl))]
            block(m, g, 0, g.L, H - 0.35, H, SI, 0.15, faces='f+-'); relief_far(far, g, 0, g.L, 0, t, n - 1, bays, B2, G, 1.5, 0.75, 1.15, lead=lead); wall(far, g, 0, g.L, t, H, B2); wall(far, g, 0, g.L, -0.6, 0, B2)
        for x in (m, far): x.polygon(RF, r, z + H - 0.02)
    lo, hi = k.v('fence_h')
    for n in ('fence_e', 'fence_w'): fence(k, k.v(n)[::-1], lo, hi, '#8c8a86', c('rail'), 3.2, 0.55, 0.3, pc=B, cope=S, step=0.22)
