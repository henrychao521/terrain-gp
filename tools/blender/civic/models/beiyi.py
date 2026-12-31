"""北一女: 光復樓 of 1933 (three storeys of ribbed yellow tiles, tall green windows in pairs, at the corner a higher stair tower with slender arched windows and a low porch), the gate of dark green marble at the corner of 重慶南路 and 貴陽街, the walls of white tiles in pink frames, the green timber house.
The other school buildings and the sports ground come from the school kit. Left out: banners, the light board, the barrier, signs, palms (the trees are the business of the street view)."""
import math
from .. import parts_school as S
from ..core import Frame, arch_pane, arch_ring, arch_wall, band, block, pierced, ring_band, seg_dist, wall, window
from ..kit_school import campus, colours
from ..roofs import gable_roof, hip_roof

def build(k, rec, o):
    c = {n: k.v('colours.' + n) for n in rec['colours']}; m, far = k.near, k.far; z0 = k.foot; P = {p['id']: [tuple(q) for q in p['ring']] for p in rec['parts']}
    r = P['w252994067']; n = len(r); hw, ht = k.v('guangfu.wing'), k.v('guangfu.tower'); pl = 1.0; fh = (hw - pl - 0.7) / 3; F = [pl + fh * i for i in range(3)]; edge = lambda i: Frame(r[i % n], r[(i + 1) % n]); pitch = k.v('guangfu.pitch')
    near = lambda p: min(range(n), key=lambda i: math.dist(r[i], p)); iN, iW = near(rec['line']['north_front'][0]), near(rec['line']['west_front'][0])
    T_ = [tuple(p) for p in rec['line']['tower']]; attached = lambda f: any(seg_dist(*f.at(f.L / 2)[:2], a, b) < 1.2 for a, b in zip(T_, T_[1:] + T_[:1]))  # walls that lie in the tower
    for i in range(n):
        f = edge(i); L = f.L; street = i in (iN, iW)
        [wall(mm, f, 0, L, z0, hw, c['tile']) for mm in ((far,) if street else (m, far))]
        if street:
            q = max(1, round(L / pitch)); w = L / q; H = [(w * (j + 0.5) + d - 0.62, w * (j + 0.5) + d + 0.62, y + 0.75, y + 3.05) for y in F for j in range(q) for d in (-0.88, 0.88)]
            wall(m, f, 0, L, z0, pl, c['stone'], 0.08); pierced(m, f, 0, L, pl, hw, H, c['tile'], deep=0.2)
            for h in H: window(m, f, *h, c['glass'], c['green'], 2, 4, -0.18, 0.09); wall(m, f, h[0], h[1], h[3] - 0.72, h[3] - 0.6, c['green'], -0.13)
            for y in F: band(m, f, 0, L, y + 0.6, y + 0.75, c['stone'], 0.12, False); band(m, f, 0, L, y + 3.05, y + 3.17, c['stone'], 0.1, False)  # courses along sills and heads
            with m.fine(): [block(m, f, u - 0.06, u + 0.06, pl, hw - 0.5, '#8f8b80', 0.14, faces='flr') for u in (L * (j + 0.5) / 4 for j in range(4))]
            [wall(far, f, 0.8, L - 0.8, y + 0.8, y + 3.0, c['far'], 0.08) for y in F]
        elif L > 5 and not attached(f):
            q = max(1, round(L / 4.4)); w = L / q; wall(m, f, 0, L, z0, pl, c['stone'], 0.05)
            for y in F: [wall(m, f, w * (j + 0.5) - 1.35, w * (j + 0.5) + 1.35, y + 0.8, y + 2.9, c['glass'], 0.04) for j in range(q)]; band(m, f, 0, L, y + 3.05, y + 3.2, c['stone'], 0.08, False)
        attached(f) or band(m, f, 0, L, hw - 0.4, hw + 0.02, c['coping'], 0.35 if street else 0.15, False)
    for mm in (m, far): mm.polygon(c['roof'], r, hw - 0.05 if mm is m else hw)
    # ---- the tower at the corner: smooth walls, few slender windows with round heads at different heights, a stepped edge with a patterned band
    A = [tuple(p) for p in rec['line']['tower']]; t = len(A); arched = {0: [(0.28, F[0] + 1.3), (0.72, F[0] + 1.3), (0.28, F[1] + 0.7), (0.5, F[1] + 0.7), (0.5, F[2] + 1.8)], 1: [(0.3, F[0] + 1.4), (0.62, F[1] + 0.2), (0.3, F[2] - 0.2), (0.62, F[2] + 1.9)]}
    for i in range(t):
        f = Frame(A[i], A[(i + 1) % t]); L = f.L; lo = z0 if i < 2 else hw - 0.5; top = ht; [wall(mm, f, 0, L, lo, top - 0.05, c['tile']) for mm in (m, far)]
        if i < 2: wall(m, f, 0, L, z0, pl, c['stone'], 0.06)
        for u, y in arched.get(i, ()):
            u *= L; arch_pane(m, f, u - 0.42, u + 0.42, y, y + 1.5, 0.42, c['glass'], v=0.03, seg=6); arch_ring(m, f, u - 0.42, u + 0.42, y + 1.5, 0.42, c['stone'], 0.1, 0.06, 6, thick=0.06); block(m, f, u - 0.52, u + 0.52, y - 0.12, y, c['stone'], 0.14, faces='f+-'); wall(m, f, u - 0.04, u + 0.04, y, y + 1.9, c['green'], 0.06); wall(m, f, u - 0.42, u + 0.42, y + 1.2, y + 1.28, c['green'], 0.06); wall(far, f, u - 0.42, u + 0.42, y, y + 1.9, c['far'], 0.06)
        band(m, f, 0, L, ht - 0.85, ht - 0.35, c['frieze'], 0.06, False); band(m, f, -0.2, L + 0.2, ht - 0.35, ht, c['coping'], 0.22, False); band(far, f, 0, L, ht - 0.8, ht, c['coping'], 0.1, False)
    for mm in (m, far): mm.polygon(c['roof'], A, ht - 0.05 if mm is m else ht)
    # ---- the porch: two round arches with white rims, a carved band, the name in gold on both sides
    A = [tuple(p) for p in rec['line']['porch']]; hp = k.v('guangfu.porch'); m.polygon(c['roof'], A, hp - 0.02); far.prism(c['tile'], A, z0, hp, top=c['roof'])
    for i in range(4):
        f = Frame(A[i], A[(i + 1) % 4]); L = f.L; g = 0.12
        if i in (0, 1):
            x = L / 2; arch_wall(m, f, 0, L, g, hp - 0.75, x - 1.45, x + 1.45, 2.05, 1.45, c['tile'], deep=0.45, soffit=c['rim'], seg=10, ring=c['rim'], rw=0.34, rv=0.1); [block(m, f, x + e * 1.62 - 0.17, x + e * 1.62 + 0.17, g, 2.05, c['rim'], 0.1, faces='flr') for e in (-1, 1)]; wall(m, f, x - 1.45, x + 1.45, g, 3.5, c['dark'], -2.2); wall(m, f, 0, L, z0, g, c['stone'], 0.0); wall(far, f, x - 1.3, x + 1.3, g, 3.2, c['dark'], 0.05)
            k.text('光復樓', f, x, hp - 1.5, 0.52, c['gold'], v=0.08, gap=1.2); wall(m, f, x - 1.45, x + 1.45, z0, g, c['stone'], 0.02)
        else: wall(m, f, 0, L, z0, hp - 0.05, c['tile'])
        band(m, f, 0, L, hp - 0.75, hp - 0.25, c['frieze'], 0.05, False); band(m, f, -0.15, L + 0.15, hp - 0.25, hp, c['coping'], 0.2, False)
    x, y = rec['line']['island']; g = k.ground(x, y); R = k.v('guangfu.island'); m.lathe((c['marble'], c['coping'], c['coping'], c['hedge'], c['hedge'], c['hedge']), x, y, [(R, g - 0.3), (R, g + 0.75), (R + 0.12, g + 0.75), (R + 0.12, g + 0.95), (R - 0.1, g + 0.95), (R - 0.05, g + 1.75), (0.0, g + 1.95)], 16)
    # ---- the green timber house
    r = P['w255981307']; r = sorted(range(4), key=lambda i: r[i][0] + 0.09 * r[i][1])[:2] and r; i = min(range(4), key=lambda i: (r[i][0] + r[(i + 1) % 4][0]) / 2); W = Frame(r[i], r[(i + 1) % 4]); D = math.dist(r[(i + 1) % 4], r[(i + 2) % 4]); g = k.ground(*W.at(W.L / 2, -D / 2)[:2]); e = 3.0 + g
    for j in range(4):
        f = Frame(r[j], r[(j + 1) % 4]); L = f.L; [wall(mm, f, 0, L, z0, e, c['timber']) for mm in (m, far)]; q = max(2, round(L / 1.9))
        for a in range(q): u = L * (a + 0.5) / q; window(m, f, u - 0.66, u + 0.66, g + 0.9, g + 2.45, c['glass'], c['timber2'], 2, 3, 0.05, 0.08)
        for a in range(q + 1): u = min(max(L * a / q, 0.1), L - 0.1); block(m, f, u - 0.1, u + 0.1, g, e, c['timber2'], 0.1, faces='flr')
        block(m, f, 0, L, g - 0.3, g + 0.35, c['timber2'], 0.06, faces='f+')
    for mm in (m, far):  # in front a roof along the gate side, behind it a lower one at right angles
        gable_roof(mm, W, 0, W.L, -6.4, 0, e, 2.7, c['slate'], 0.7, c['timber']); s = Frame(r[(i + 1) % 4], r[(i + 2) % 4]); gable_roof(mm, s, 6.0, s.L, -W.L, 0, e, 2.2, c['slate'], 0.5, c['timber'])
    # ---- the gate: two marble pillars under a pale board, the sign between them, small gates with lower boards beside
    G = rec['gates'][0]; x, y = G['at']; h = math.radians(G['az']); d = (-math.cos(h), math.sin(h)); q = Frame((x - d[0] * 8, y - d[1] * 8), (x + d[0] * 8, y + d[1] * 8)); g = k.ground(x, y); cw = G['opening']['v']; pw, hg = 0.95, k.v('gate.under') + g; X = 8.0
    for mm in (m, far): block(mm, q, X - cw / 2 - pw - 0.8, X + cw / 2 + pw + 0.8, hg, hg + 0.42, c['board'], 1.1, -0.9, faces='flr+-b')
    for e in (-1, 1):
        a, b = sorted((X + e * cw / 2, X + e * (cw / 2 + pw))); [block(mm, q, a, b, g - 0.4, hg, c['marble'], 0.45, -0.45, faces='flrb') for mm in (m, far)]; k.solid([q.at(a, -0.45)[:2], q.at(b, -0.45)[:2], q.at(b, 0.45)[:2], q.at(a, 0.45)[:2]], 3.8)
        p, w = X + e * (cw / 2 + pw), k.v('gate.side'); a, b = sorted((p + e * w, p + e * (w + 0.6))); block(m, q, a, b, g - 0.4, g + 2.45, c['marble'], 0.3, -0.3, faces='flrb'); k.solid([q.at(a, -0.3)[:2], q.at(b, -0.3)[:2], q.at(b, 0.3)[:2], q.at(a, 0.3)[:2]], 2.4); a, b = sorted((p, p + e * (w + 0.95))); block(m, q, a, b, g + 2.45, g + 2.7, c['board'], 0.55, -0.55, faces='flr+-b')
        a, b = sorted((p, p + e * w))
        for yy in (0.15, 1.1, 1.85): block(m, q, a, b, g + yy, g + yy + 0.08, c['iron'], 0.03, -0.03, faces='fb+')
        with m.fine(): [block(m, q, a + 0.14 * j, a + 0.14 * j + 0.05, g + 0.1, g + 1.95, c['iron'], 0.02, -0.02, faces='fb') for j in range(1, int(w / 0.14))]
        u = X + e * (cw / 2 - 0.1); at = lambda v, yy: q.at(u, v, yy)  # the leaves of the big gate, open to the inside
        for A, B in ((0.15, 0.3), (1.0, 1.1), (1.95, 2.1)): m.quad(c['iron'], at(-0.5, g + A), at(-2.5, g + A), at(-2.5, g + B), at(-0.5, g + B)); m.quad(c['iron'], at(-2.5, g + A), at(-0.5, g + A), at(-0.5, g + B), at(-2.5, g + B))
        with m.fine(): [m.quad(c['iron'], at(v, g + 0.15), at(v - 0.07, g + 0.15), at(v - 0.07, g + 2.05), at(v, g + 2.05)) for v in (-0.5 - 2.0 * j / 9 for j in range(9))]
    block(m, q, X - cw / 2, X + cw / 2, hg - 0.76, hg, c['sign'], 0.25, -0.25, faces='fb-'); block(far, q, X - cw / 2, X + cw / 2, hg - 0.76, hg, c['sign'], 0.25, -0.25, faces='fb-'); k.text('臺北市立第一女子高級中學', q, X, hg - 0.53, 0.3, c['gold'], v=0.3)
    # ---- the walls: grey foot, white tiles in pink frames
    for w in rec['tile_walls']:
        L_ = [tuple(p) for p in w['line']]
        for a, b in zip(L_, L_[1:]):
            f = Frame(a, b); L = f.L; q = max(1, round(L / 14)); s = L / q; hh = k.v('gate.wall')
            if L < 0.3: continue
            for i in range(q):
                a_, b_ = s * i, s * (i + 1); g0, g1 = k.ground(*f.at(a_)[:2]), k.ground(*f.at(b_)[:2]); g = (g0 + g1) / 2; t = min(g0, g1); wall(m, f, a_, b_, t - 0.4, g + 0.6, c['foot'], 0.05); wall(m, f, a_, b_, g + 0.6, g + hh, c['pink']); m.quad(c['foot'], f.at(a_, 0.05, g + 0.6), f.at(b_, 0.05, g + 0.6), f.at(b_, 0, g + 0.6), f.at(a_, 0, g + 0.6)); block(m, f, a_, b_, g + hh, g + hh + 0.12, c['pink'], 0.08, -0.32, faces='fb+'); wall(m, Frame(f.at(b_, -0.24)[:2], f.at(a_, -0.24)[:2]), 0, s, t - 0.4, g + hh, c['white'])
                e = max(1, round(s / 3.2)); [wall(m, f, a_ + s * j / e + 0.18, a_ + s * (j + 1) / e - 0.18, g + 0.75, g + hh - 0.22, c['white'], 0.02) for j in range(e)]
                with m.fine(): [wall(m, f, a_ + 0.2, b_ - 0.2, g + 0.75 + y, g + 0.78 + y, c['joint'], 0.03) for y in (0.37, 0.75)]
            wall(far, f, 0, L, k.ground(*f.at(L / 2)[:2]) - 0.4, k.ground(*f.at(L / 2)[:2]) + hh, c['white']); k.solid([f.at(0, -0.24)[:2], f.at(L, -0.24)[:2], f.at(L, 0)[:2], f.at(0, 0)[:2]], hh)
    for t in rec['gates'][1:]: x, y = t['at']; e = math.radians(t['az']); d = (-math.cos(e), math.sin(e)); S.gate_posts(m, k, Frame((x - d[0] * 8, y - d[1] * 8), (x + d[0] * 8, y + d[1] * 8)), t['opening']['v'], c['pink'], c['board'], h=2.4, s=0.6, leaf=c['iron'], g=k.ground(x, y))
    campus(k, rec, skip=('w252994067', 'w255981307'), near_max=k.v('near_max'), far_max=595, gates=False, C=colours(k))
