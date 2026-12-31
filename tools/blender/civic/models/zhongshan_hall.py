"""中山堂: a front block with a low stepped gable towards 延平南路, before it a bay on the first floor and an arcade of three arches; behind it the long brown-grey body with lower blocks at its sides and the stage house at the end.
Local plan coordinates (x along the axis, towards the front; y to the left of somebody coming out) come from the outline in OpenStreetMap."""
import math
from ..core import Frame, arch_pane, arch_ring, arch_wall, band, ccw, courses, disc, flagpole, pierced, ring_band, steps, wall, window

def build(k, rec, o):
    m, far = k.near, k.far; W, ST, T, G, GR, CR, RF = (k.v('colours.' + c) for c in ('tile', 'stone', 'coping', 'glass', 'groove', 'relief', 'roof')); ax, ay, deg = k.v('axis'); co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg)); z0 = k.foot
    at = lambda x, y: (round(ax + co * x - si * y, 2), round(ay + si * x + co * y, 2)); R = lambda a, b: Frame(at(*a), at(*b)); H = lambda n: k.v('heights.' + n)
    def rows(fr, u0, u1, zs, n, w=1.1, bar='#55584f', far_too=True):
        """n windows a row, laid on the wall, a stone sill under each"""
        for a, b in zs:
            for i in range(n): u = u0 + (u1 - u0) * (i + 0.5) / n; v = 0.18 if a < 3.6 else 0.06; window(m, fr, u - w / 2, u + w / 2, a, b, G, bar, 2, 3, v); wall(m, fr, u - w / 2 - 0.12, u + w / 2 + 0.12, a - 0.22, a, CR, v + 0.03)
            if far_too and n > 1: wall(far, fr, u0 + 0.8, u1 - 0.8, a, b, '#6f685d', 0.05)
    def body(ring, h, cope=True, z=None, skip=(), base=True, far_=True):
        """walls with the dark grooves, a lighter ground floor, a red coping"""
        ring = [at(*p) for p in ring]; z = z0 if z is None else z; r = ccw(ring)
        for i, (a, b) in enumerate(zip(r, r[1:] + r[:1])):
            f = Frame(a, b); wall(m, f, 0, f.L, z, h, W); far_ and wall(far, f, 0, f.L, z, h, W)
            if f.L > 2.5: courses(m, f, 0, f.L, [(q, q + 0.1) for q in [max(z, 0) + 4.6 + 0.9 * j for j in range(40)] if q < h - 0.6], [], GR, 0.05)
            if base and z < 1: wall(m, f, -0.1, f.L + 0.1, z, 3.6, ST, 0.12); m.quad(ST, f.at(-0.1, 0.12, 3.6), f.at(f.L + 0.1, 0.12, 3.6), f.at(f.L + 0.1, 0, 3.6), f.at(-0.1, 0, 3.6))
        for q in (m, far)[:2 if far_ else 1]: q.polygon(RF, r, h - 0.35)
        if cope: ring_band(m, r, h - 0.3, h, T, 0.12)
        return r
    # ---------- the long body, from the back to the front
    stage, aud, foyer, side, low = H('stage'), H('hall'), H('wing'), H('side'), H('low')
    body([(-53.4, -48.1), (-36.8, -48.1), (-36.8, 24.0), (-41.6, 24.0), (-41.7, 19.1), (-53.9, 19.1), (-53.9, 9.7), (-53.3, 2.5)], low)
    body([(-53.9, 18.9), (-45.8, 18.9), (-45.8, 29.0), (-53.9, 29.0)], low)
    body([(-52.0, -28.1), (-37.0, -28.1), (-37.0, 2.5), (-52.0, 2.5)], stage, z=low - 0.4)
    body([(-36.8, -38.5), (-30.7, -38.5), (-30.7, -34.0), (15.4, -34.0), (15.4, 13.9), (-5.0, 13.9), (-5.0, 19.2), (-30.7, 19.2), (-30.7, 24.0), (-36.8, 24.0)], side)
    body([(-37.0, -27.0), (0.3, -27.0), (0.3, 6.9), (-37.0, 6.9)], aud, z=side - 0.4, base=False)
    body([(-10.3, -43.2), (0.3, -43.2), (0.3, -33.9), (-10.3, -33.9)], side)
    for y0, y1 in ((-31.9, -26.6), (6.6, 11.9)): body([(32.3, y0), (40.1, y0), (40.1, y1), (32.3, y1)], side + 1.0)
    # sides seen from 秀山街 and 酉陽街: rows of plain windows; tall arched ones on the front block
    for a, b, n in (((-30.7, -34.0), (-10.3, -34.0), 7), ((0.3, -34.0), (15.4, -34.0), 5), ((-10.3, -43.2), (0.3, -43.2), 4), ((-53.3, -48.1), (-36.8, -48.1), 6), ((15.4, 13.9), (-5.0, 13.9), 7), ((-5.0, 19.2), (-30.7, 19.2), 8), ((-53.9, -28.1), (-53.3, -48.1), 7), ((-53.9, 19.1), (-53.6, -28.1), 16)):
        f = R(a, b); rows(f, 0.4, f.L - 0.4, [(1.0, 2.7), (4.9, 6.8), (8.2, 10.1)], n)
    for (a, b) in (((40.1, -31.9), (40.1, -27.6)), ((40.1, 7.9), (40.1, 11.9))): f = R(a, b); rows(f, 0.3, f.L - 0.3, [(1.0, 2.8), (5.2, 7.2), (8.8, 10.8)], 1, far_too=False)
    # ---------- the front block and its gable
    fr = R((47.3, -27.6), (47.3, 7.9)); L = fr.L; c = L / 2; cw = k.v('gable.width') / 2; zs, zt = k.v('gable.shoulder'), k.v('gable.ridge'); r = [at(*p) for p in ((15.4, -26.7), (39.7, -26.7), (39.7, -27.6), (47.3, -27.6), (47.3, 7.9), (39.7, 7.9), (39.7, 6.7), (15.4, 6.7))]; r = ccw(r)
    for i, (a, b) in enumerate(zip(r, r[1:] + r[:1])):
        f = Frame(a, b); front = f.n[0] * co + f.n[1] * si > 0.9 and f.L > 20; wall(far, f, 0, f.L, z0, foyer, W)
        if front: continue
        wall(m, f, 0, f.L, z0, foyer, W); wall(m, f, 0, f.L, z0, 3.6, ST, 0.12); courses(m, f, 0, f.L, [(4.6 + 0.9 * j, 4.7 + 0.9 * j) for j in range(15)], [], GR)
        if f.L > 20: n = 8; rows(f, 1.0, f.L - 1.0, [(1.0, 2.8), (5.0, 7.0), (8.4, 10.4)], n)
        if f.L > 6 and abs(f.n[0] * co + f.n[1] * si) < 0.3:
            n = max(2, round(f.L / 3)); f.L < 20 and rows(f, 0.8, f.L - 0.8, [(1.0, 2.8), (5.0, 7.0), (8.4, 10.4)], n, far_too=False)
            for j in range(n): u = f.L * (j + 0.5) / n; arch_pane(m, f, u - 0.55, u + 0.55, 12.2, 14.2, 0.55, CR, 0.06, 6); wall(m, f, u - 0.42, u + 0.42, 12.2, 14.2, G, 0.1)
    for q in (m, far): q.polygon(RF, r, foyer - 0.35)
    ring_band(m, r, foyer - 0.3, foyer, T, 0.12)
    six = [c + k.v('gable.window_step') * (j - 2.5) for j in range(6)]; Z = (14.2, 17.0); wing = [(u - 0.45, u + 0.45, 11.9, 13.4) for u in (c - 15.7, c + 15.7)]; tall = [(u - 0.52, u + 0.52, 14.2, 16.9) for u in six]
    pierced(m, fr, 0, L, z0, foyer, tall + wing, W, 0, 0.3); wall(m, fr, -0.1, L + 0.1, z0, 3.6, ST, 0.12)
    for h in tall + wing: window(m, fr, *h, G, '#55584f', 2, 5 if h in tall else 3, -0.26); mid = (h[0] + h[1]) / 2; arch_ring(m, fr, mid - 0.52, mid + 0.52, h[3], 0.52, CR, 0.22, 0.07, 6); arch_pane(m, fr, mid - 0.52, mid + 0.52, h[3] + 0.02, h[3] + 0.05, 0.5, CR, 0.05, 6); wall(m, fr, h[0] - 0.15, h[1] + 0.15, h[2] - 0.35, h[2] - 0.05, CR, 0.06)
    for u in six: disc(m, fr, u, 19.2, 0.75, CR, 0.07, 12, 0.72); disc(m, fr, u, 19.2, 0.56, G, 0.06, 12); wall(far, fr, u - 0.6, u + 0.6, 14.0, 17.8, '#4f5049', 0.08); disc(far, fr, u, 19.2, 0.6, '#4f5049', 0.08, 6)
    for u in (c - 10, c + 10):
        for i in range(3):
            for j in range(3): x, z = u + (i - j) * 0.3, 15.6 + (i + j - 2) * 0.42; m.face(T, [fr.at(x, 0.06, z - 0.36), fr.at(x + 0.24, 0.06, z), fr.at(x, 0.06, z + 0.36), fr.at(x - 0.24, 0.06, z)])
        far.face('#7a5a4c', [fr.at(u, 0.06, 14.5), fr.at(u + 0.8, 0.06, 15.6), fr.at(u, 0.06, 16.7), fr.at(u - 0.8, 0.06, 15.6)])
    g = [(c - cw, foyer - 0.02), (c + cw, foyer - 0.02), (c + cw, zs), (c + 9.0, zs + 0.95), (c, zt), (c - 9.0, zs + 0.95), (c - cw, zs)]; dp = k.v('gable.roof_length'); P = fr.at
    for q in (m, far):
        q.face(W, [P(u, 0, z) for u, z in g]); q.face(W, [P(u, -dp, z) for u, z in g][::-1])
        for (a, za), (b, zb) in zip(g[2:], g[3:]): q.quad(RF, P(a, 0, za), P(b, 0, zb), P(b, -dp, zb), P(a, -dp, za)); q.quad(W, P(c + cw, 0, foyer - .3), P(c + cw, -dp, foyer - .3), P(c + cw, -dp, zs), P(c + cw, 0, zs)) if a == c + cw else None
        q.quad(W, P(c - cw, -dp, foyer - .3), P(c - cw, 0, foyer - .3), P(c - cw, 0, zs), P(c - cw, -dp, zs))
    for (a, za), (b, zb) in zip(g[2:], g[3:]): m.quad(T, P(b, 0.15, zb - 0.02), P(a, 0.15, za - 0.02), P(a, 0.15, za + 0.28), P(b, 0.15, zb + 0.28)); m.quad(T, P(b, 0.15, zb + 0.28), P(a, 0.15, za + 0.28), P(a, -0.4, za + 0.28), P(b, -0.4, zb + 0.28))
    x = lambda z: cw if z < zs else 9.0 + (zs + 0.95 - z) / 0.95 * (cw - 9.0) if z < zs + 0.95 else 9.0 * (zt - z) / (zt - zs - 0.95)
    for j in range(20): z = 4.6 + 0.9 * j; hs = tall + wing if z < 17.9 else []; w = c if z < foyer - 0.4 else x(z + 0.1) if z < zt - 0.8 else 0; w and courses(m, fr, c - w, c + w, [(z, z + 0.1)], [(h[0] - 0.3, h[1] + 0.3, h[2] - 0.4, h[3] + 0.9) for h in hs] + ([(u - 0.8, u + 0.8, 18.4, 20.0) for u in six]), GR)
    [band(m, fr, u - 0.7, u + 0.7, zs - 0.8, zs - 0.25, CR, 0.2) for u in (c - cw + 0.6, c + cw - 0.6)]
    k.text('堂山中', fr, c, 20.45, 1.3, '#d8d2bd', 0.2, 1.55); x_, y_, _ = P(c, -0.6); flagpole(m, x_, y_, zt, 4.5)
    # ---------- the bay on the first floor
    b1 = [(47.3, -23.9), (52.2, -23.9), (52.2, 3.9), (47.3, 3.9)]; bh = k.v('bay.flank_top'); ch = k.v('bay.top'); f = R(b1[1], b1[2]); body(b1, bh); rows(f, 0.5, 3.6, [(4.8, 6.4), (7.4, 9.0)], 1, far_too=False); rows(f, f.L - 3.6, f.L - 0.5, [(4.8, 6.4), (7.4, 9.0)], 1, far_too=False)
    for a, b in ((b1[0], b1[1]), (b1[2], b1[3])): rows(R(a, b), 0.8, 4.3, [(6.7, 9.0)], 1, 1.6, far_too=False)
    b2 = ccw([at(*p) for p in ((52.2, -18.6), (56.9, -18.6), (58.9, -16.8), (58.9, -2.8), (56.9, -1.0), (52.2, -1.0))]); za = k.v('arcade.top')
    for a, b in zip(b2, b2[1:] + b2[:1]):
        f2 = Frame(a, b); wall(m, f2, 0, f2.L, z0, za, ST); wall(m, f2, 0, f2.L, za, ch, W); wall(far, f2, 0, f2.L, za - 1, ch, W); courses(m, f2, 0, f2.L, [(ch - 1.4 + 0.45 * j, ch - 1.33 + 0.45 * j) for j in range(3)], [], GR)
        if f2.L > 10: n = 5
        elif 2 < f2.L < 3: n = 1
        else: n = 1
        rows(f2, 0.3, f2.L - 0.3, [(za + 0.3, za + 2.2)], n, 1.6 if n == 5 else 1.1, far_too=n > 1)
    ring_band(m, b2, za + 2.45, za + 2.75, ST, 0.9); ring_band(m, b2, ch - 0.25, ch, T, 0.12); m.polygon(RF, b2, ch - 0.3); far.polygon(RF, b2, ch - 0.3)
    # ---------- the arcade: three arches in front, one at each side
    f = R((66.3, -18.7), (66.3, -1.1)); aw, sp, ri = k.v('arcade.arch_width'), k.v('arcade.spring'), k.v('arcade.rise'); L = f.L; step = k.v('arcade.step'); dk = '#4a453d'
    def arches(fr, cs, th=1.2):
        L = fr.L; cuts = [0] + [(a + b) / 2 for a, b in zip(cs, cs[1:])] + [L]
        for u, a, b in zip(cs, cuts, cuts[1:]): arch_wall(m, fr, a, b, z0, za - 0.35, u - aw / 2, u + aw / 2, sp, ri, ST, 0, th, seg=8); arch_ring(m, fr, u - aw / 2, u + aw / 2, sp, ri, '#b3ab9a', 0.22, 0.07, 8)
        band(m, fr, 0, L, za - 0.35, za, ST, 0.18, turn=(1, 1)); wall(far, fr, 0, L, z0, za, ST); [wall(far, fr, u - aw / 2, u + aw / 2, 0, sp + ri * 0.8, dk, 0.05) for u in cs]
        for z in (1.2, 2.1, 3.0, 3.9, 4.8): courses(m, fr, 0, L, [(z, z + 0.04)], [(u - aw / 2 - 0.25, u + aw / 2 + 0.25, 0, sp + ri + 0.2) for u in cs], '#a9a290', 0.05)
    arches(f, [L / 2 - step, L / 2, L / 2 + step]); arches(R((57.2, -18.7), (66.3, -18.7)), [4.9]); arches(R((66.3, -1.1), (57.2, -1.1)), [9.1 - 4.9])
    for u in (L / 2 - 1.5 * step, L / 2 - step / 2, L / 2 + step / 2, L / 2 + 1.5 * step): wall(m, f, u - 0.16, u + 0.16, 2.2, 3.0, dk, 0.05)
    rr = ccw([at(*p) for p in ((57.2, -18.7), (66.3, -18.7), (66.3, -1.1), (57.2, -1.1))]); [q.polygon(ST, rr, za - 0.02) for q in (m, far)]; m.polygon('#b9b2a2', rr, za - 0.7, up=False); m.polygon('#8d877b', rr, 0.32)
    f3 = R((58.9, -16.8), (58.9, -2.8)); [arch_pane(m, f3, u - 1.1, u + 1.1, 0.3, 3.0, 1.1, '#5c4a36', 0.05, 6) for u in (f3.L / 2 - 4.6, f3.L / 2, f3.L / 2 + 4.6)]
    steps(m, f, 0.6, L - 0.6, 3, 0.15, 0.4, '#a29b8d', 0.0, k.ground(*f.at(L / 2, 1.5)[:2]))
