"""臺北真理堂: grey stone slabs side by side on 新生南路. In front stands a slim pier that carries a tower of glass with red cross lines, beside it hangs a tall strip of
glass with metal fins, then a stone face with a glass box low down; a thin roof in the shape of a wave lies over the front."""
import math
from ..core import GLASS, Frame, block, ring_band, wall
from ..parts_service import masses, thin

def build(k, rec, o):
    ST, JO, GL, TG, ME, RF, RD, WN = (k.v('colours.' + c) for c in ('stone', 'joint', 'glass', 'tower_glass', 'metal', 'roof', 'red', 'window')); m, far = k.near, k.far; H = lambda n: k.v('heights.' + n); z0 = k.foot
    A, B = k.v('lines.south'); S = Frame(A, B); at = lambda u, v: S.at(u, -v)[:2]; R = lambda u0, u1, v0, v1: [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]  # u: from the west end to the front in the east; v: from the south wall to the north
    hs, hn, hf, hp, ht, hc, hb = (H(n) for n in ('south', 'rear', 'front', 'pier', 'tower', 'canopy', 'box')); P = {n: k.v('plan.' + n) for n in ('south', 'south_front', 'rear', 'north', 'front', 'pier', 'step')}
    M = [(R(*P['south']), hs, 0), (R(*P['south_front']), hs, 0), (R(*P['rear']), H('west'), 0), (R(*P['north']), hn, 0), (R(*P['front']), hf, 0), (R(*P['pier']), hp - 2.8, 0), (R(*P['step']), 3.6, 0)]; names = ['south', 'south_front', 'rear', 'north', 'front', 'pier', 'step']
    u1, v0, v1 = P['front'][1], P['pier'][3], P['front'][3]; F = Frame(at(u1, v0), at(u1, v1)); L = F.L; g0, g1 = k.v('strip.from'), k.v('strip.to')  # F: the main front, left at the pier

    def stone(g, f, a, b, lo, hi, c=ST, grid=(1.2, 1.35)):
        """a stone wall with the joints of its slabs"""
        wall(g, f, a, b, lo, hi, c)
        if g is m and b - a > 2:
            with m.fine():
                for i in range(1, int((hi - lo) / (grid[1] * 2)) + 1): z = lo + grid[1] * 2 * i; z < hi - 0.2 and wall(m, f, a, b, z - 0.025, z + 0.025, JO, 0.05)
                for i in range(1, int((b - a) / (grid[0] * 2)) + 1): u = a + grid[0] * 2 * i; u < b - 0.2 and wall(m, f, u - 0.02, u + 0.02, lo, hi, JO, 0.05)
    for g in (m, far):
        for i, f, a, b, t in masses(M):
            nm = names[i]; a = z0 if a <= 0 else a; east, north, west = f.n[0] > 0.8, f.n[1] > 0.8, f.n[0] < -0.8
            if nm in ('front', 'pier') and east: continue  # below
            if nm == 'front' and west: wall(g, f, 0, f.L, a, b, ST); continue
            stone(g, f, 0, f.L, a, b)
            if nm in ('north', 'front') and north and f.L > 3:  # narrow windows between upright fins, over a plain wall
                x0, x1 = (1.0, 2.0) if nm == 'front' else (0.5, f.L - 0.5); lo = max(a, 18.0); n = int((x1 - x0) / 1.7)
                if g is m:
                    for z in range(int((b - lo - 1) / 3.5)): [wall(m, f, x0 + 1.7 * j + 0.5, x0 + 1.7 * j + 1.25, lo + 3.5 * z + 1.0, lo + 3.5 * z + 2.9, WN, 0.05) for j in range(max(1, n))]
                    if nm == 'north': [block(m, f, x0 + 1.7 * j, x0 + 1.7 * j + 0.22, lo, b, ME, 0.3, faces='flr') for j in range(n + 1)]; block(m, f, 0, f.L, 17.3, 17.9, JO, 0.35, faces='flr+-')
                elif nm == 'north': [wall(far, f, x0, x1, lo + 7 * z + 1.0, lo + 7 * z + 3.6, WN, 0.08) for z in range(2)]
            elif nm in ('rear', 'south') and f.L > 6:  # the back and the south side: no photo, plain windows
                n = int((f.L - 2) / 3.6); w = (f.L - 2) / n
                for z in range(int((b - max(a, 4)) / 3.6)):
                    if g is far and z % 2: continue
                    q = max(a, 4) + 3.6 * z + 1.0
                    if g is far: wall(far, f, 1.5, f.L - 1.5, q, q + 1.7, WN, 0.08)
                    else: [wall(m, f, 1 + w * (j + 0.5) - 0.7, 1 + w * (j + 0.5) + 0.7, q, q + 1.6, WN, 0.05) for j in range(n)]
        for (r, h, _), nm in zip(M, names): g.polygon('#8f8e8a', thin(r, 0.2 if g is m else 1.0), h)
    # ---------- the main front: strip of glass with fins, stone with the glass box, the entrance under a canopy
    for g in (m, far): stone(g, F, g1, L, z0, hf); stone(g, F, 0, g0, z0, hf)
    wall(m, F, g0, g1, z0, hc, '#5d5a57', -1.6); m.quad('#55524f', F.at(g0, 0, hc), F.at(g1, 0, hc), F.at(g1, -1.6, hc), F.at(g0, -1.6, hc)); m.quad(ST, F.at(g1, -1.6, z0), F.at(g1, 0, z0), F.at(g1, 0, hc), F.at(g1, -1.6, hc)); m.quad(ST, F.at(g0, 0, z0), F.at(g0, -1.6, z0), F.at(g0, -1.6, hc), F.at(g0, 0, hc)); wall(far, F, g0, g1, z0, hc, '#4d4b49')
    for c in ((g0 + g1) / 2 - 1.5, (g0 + g1) / 2 + 1.5): wall(m, F, c - 1.25, c + 1.25, 0.5, 3.2, ME, -1.54); [wall(m, F, c + s - 0.5, c + s + 0.5, 0.6, 3.05, WN, -1.5) for s in (-0.58, 0.58)]
    for i in range(3): block(m, F, g0 - 0.4, g1 + 1.2, z0, 0.45 - 0.15 * i, '#8b8985', 0.4 + 0.4 * i, -1.6 if i == 0 else 0, faces='flr+')
    with m.using(GLASS), far.using(GLASS): wall(m, F, g0, g1, hc, hf, GL, -0.1); wall(far, F, g0, g1, hc, hf, GL)
    fl = [hc + (hf - hc) * i / 9 for i in range(1, 9)]
    for i, z in enumerate(fl): wall(m, F, g0, g1, z - 0.45, z + 0.1, '#a9b6b6' if i % 3 else '#8d9797', -0.05); i % 2 or wall(far, F, g0, g1, z - 0.5, z + 0.5, '#7d8f92', 0.08)
    n = 6
    for i in range(n + 1): u = g0 + 0.15 + (g1 - g0 - 0.3) * i / n; block(m, F, u - 0.06, u + 0.06, hc + (0.3 if i % 2 else 0), hf + (2.6 if i in (1, 2, 3) else 1.6 if i == 0 else 0.1), ME, 0.45, -0.1, faces='flr')
    b0, b1, d = k.v('box.from'), k.v('box.to'), k.v('box.deep'); E = F.sub(b0, b1, d)
    for g in (m, far):
        with g.using(GLASS): wall(g, E, 0, E.L, hc + 0.4, hb, GL); [g.quad(GL, *q) for q in ((F.at(b0, 0, hc + 0.4), F.at(b0, d, hc + 0.4), F.at(b0, d, hb), F.at(b0, 0, hb)), (F.at(b1, d, hc + 0.4), F.at(b1, 0, hc + 0.4), F.at(b1, 0, hb), F.at(b1, d, hb)))]
        g.quad(ME, F.at(b0, d, hb), F.at(b1, d, hb), F.at(b1, 0, hb), F.at(b0, 0, hb))
    for i in range(10): z = hc + 0.4 + (hb - hc - 0.4) * i / 9; wall(m, E, 0, E.L, z - 0.09, z + 0.09, '#55666a', 0.05)
    for g in (m, far): block(g, F, g0 - 1.0, L + 0.15, hc - 0.25, hc + 0.4, '#a3a5a5', 2.4, faces='flr+-')
    k.text('全人關懷大樓', F, (b0 + b1) / 2, 4.05, 0.62, c='#d8d6d0', v=0.07)
    # ---------- the pier with the glass tower
    q = P['pier']; T = Frame(at(q[1], q[2]), at(q[1], q[3])); N = Frame(at(q[1], q[3]), at(q[0], q[3])); D = Frame(at(q[0], q[2]), at(q[1], q[2])); zb = hp - 2.8
    for g in (m, far):
        stone(g, T, 2.6, T.L, z0, zb); wall(g, T, 0, 0.7, z0, zb, '#9a9b99')
        with g.using(GLASS): wall(g, T, 0.7, 2.6, z0, zb, GL)
        for f in (T, N, D): wall(g, f, 0, f.L, zb, hp, GL if f is T else JO)
        g.polygon('#9a9b99', R(q[0], q[1], q[2], q[3]), hp)
        w = 0.25; r = R(q[0] + 0.1, q[1] - w, q[2] + w, q[3] - w); fr = [Frame(r[i], r[(i + 1) % 4]) for i in range(4)]
        with g.using(GLASS): [wall(g, f, 0, f.L, hp, ht, TG) for f in fr[:3]]
        wall(g, fr[3], 0, fr[3].L, hp, ht, ST); g.polygon('#a9bcba', r, ht)
        for j, f in enumerate(fr[1:3]):  # the cross lines on the front and on the north side
            c = f.L * (0.5 if j == 0 else 0.48); wall(g, f, c - 0.13, c + 0.13, hp, ht, RD, 0.08 if g is m else 0.12); wall(g, f, 0, f.L, H('cross') - 0.13, H('cross') + 0.13, RD, 0.09 if g is m else 0.13)
    for f in fr[:3]:
        nz = 14
        for i in range(1, nz): z = hp + (ht - hp) * i / nz; wall(m, f, 0, f.L, z - 0.03, z + 0.03, '#a6bab8', 0.05)
        with m.fine(): [wall(m, f, f.L * i / 4 - 0.025, f.L * i / 4 + 0.025, hp, ht, '#a6bab8', 0.05) for i in (1, 3)]
        wall(m, f, 0, 0.12, hp, ht, '#c0ccca', 0.06); wall(m, f, f.L - 0.12, f.L, hp, ht, '#c0ccca', 0.06); wall(m, f, 0, f.L, ht - 0.25, ht, '#c0ccca', 0.07)
    for i in range(1, 22): z = zb * i / 22; wall(m, T, 0.7, 2.6, z - 0.05, z + 0.05, '#66787c', 0.05)
    wall(m, T, 1.6, 1.68, 0, zb, '#66787c', 0.06); [wall(m, T, T.L * i / 7, T.L * i / 7 + 0.1, zb, hp, '#66787c', 0.05) for i in range(1, 8) if T.L * i / 7 < T.L - 0.1]; wall(m, T, 0, T.L, zb - 0.1, zb + 0.1, ME, 0.07); [wall(m, N, u, u + 0.45, zb + 0.9, hp - 0.3, '#33383a', 0.06) for u in [0.9 + 0.95 * i for i in range(6)]]
    # ---------- the wave: a thin roof over the front, glass under it
    u0, u2 = k.v('wave.from'), k.v('wave.to'); W = k.v('wave.line'); G = Frame(at(u1 - 1.0, v0), at(u1 - 1.0, v1)); pts = [(v - v0, z) for v, z in W]
    for g in (m, far):
        for (a, za), (b, zb_) in zip(W, W[1:]):
            p = lambda u, v, z: (*at(u, v), z)
            g.quad(RF, p(u2, a, za), p(u2, b, zb_), p(u0, b, zb_ - 0.6), p(u0, a, za - 0.6)); g.quad(RF, p(u2, b, zb_ - 0.45), p(u2, a, za - 0.45), p(u0, a, za - 1.05), p(u0, b, zb_ - 1.05)); g.quad('#6a6866', p(u2, a, za - 0.45), p(u2, b, zb_ - 0.45), p(u2, b, zb_), p(u2, a, za)); g.quad(RF, p(u0, b, zb_ - 1.05), p(u0, a, za - 1.05), p(u0, a, za - 0.6), p(u0, b, zb_ - 0.6))
        a, za = W[-1]; g.quad(RF, p(u2, a, za - 0.45), p(u0, a, za - 1.05), p(u0, a, za - 0.6), p(u2, a, za))
        c, r, hh = (g0 + L * 0.72) / 2 + 0.6, 5.2, 3.0; arc = [(c + r * math.cos(t), hf + hh * math.sin(t)) for t in (math.pi * i / 8 for i in range(9))]
        wall(g, G, 0, G.L, hf, 45.0, JO); 
        with g.using(GLASS): g.face(GL, [G.at(u, 0.08, z) for u, z in arc])
        back = Frame(at(u0 + 1.5, v1), at(u0 + 1.5, v0)); wall(g, back, 0, back.L, hn, 44.6, JO); side = Frame(at(u1 - 1.0, v1 - 0.6), at(u0 + 1.5, v1 - 0.6)); wall(g, side, 0, side.L, min(hn, hf), 45.0, JO)
    [wall(m, G, c + r * s - 0.04, c + r * s + 0.04, hf, hf + hh * math.sqrt(1 - s * s), ME, 0.13) for s in (-0.6, -0.2, 0.2, 0.6)]
