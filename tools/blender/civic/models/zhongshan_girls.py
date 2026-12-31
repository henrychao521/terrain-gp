"""中山女高: 逸仙樓 of 1937 (yellow brick, three storeys, corner tower with arched windows, paired brown windows), the white gate wall with its two round openings, the hall with concrete ribs round tall brick fields, the science building with its crown of fins.
The other school buildings, the sports ground and the walls come from the school kit. Left out: the badge on the gate, banners, the statue."""
import math
from ..core import Frame, block, grow, pierced, ring_band, steps, tess, wall, window
from ..kit_school import campus, colours

def build(k, rec, o):
    c = {n: k.v('colours.' + n) for n in rec['colours']}; m, far = k.near, k.far; z0 = k.foot; P = {p['id']: [tuple(q) for q in p['ring']] for p in rec['parts']}
    # ---------- 逸仙樓
    r = P['w282885461']; S, W = Frame(r[5], r[0]), Frame(r[4], r[5]); hw, he, ht = (k.v('yixian.' + n) for n in ('wing', 'entrance', 'tower')); pl, tw, td, ew = 0.95, k.v('yixian.tower_width'), k.v('yixian.tower_depth'), k.v('yixian.entrance_width'); F = (pl, pl + 4.15, pl + 8.3)
    def openings(us, w=1.05, low=True):  # the three storeys: below with a small light over each window
        H = []
        for u in us: H += [(u - w / 2, u + w / 2, F[0] + 0.35, F[0] + 2.35), (u - w / 2, u + w / 2, F[0] + 2.6, F[0] + 3.1)] if low else []; H += [(u - w / 2, u + w / 2, f + 0.35, f + 2.75) for f in F[1:]]
        return H
    def pairs(a, b, pitch):  # middles of the paired windows
        n = max(1, round((b - a) / pitch)); w = (b - a) / n; return [a + w * (i + 0.5) + d for i in range(n) for d in (-0.72, 0.72)]
    def wing(f, a, b, pitch, low=True, d=0.18):
        H = openings(pairs(a, b, pitch)); wall(m, f, a, b, z0, pl, c['plinth'], 0.05); pierced(m, f, a, b, pl, hw - 0.35, H, c['brick'], deep=d); block(m, f, a, b, hw - 0.35, hw, c['coping'], 0.18, faces='f+-lr')
        for h in H: window(m, f, *h, c['glass'], c['frame'], 2, 1 if h[3] - h[2] < 1 else 3, -d + 0.02, 0.09)
        with m.fine():
            for i in range(1, round((b - a) / (pitch * 3))): u = a + (b - a) * i / round((b - a) / (pitch * 3)); block(m, f, u - 0.07, u + 0.07, pl, hw - 0.35, c['pipe'], 0.16, faces='flr')
        wall(far, f, a, b, z0, hw, c['brick']); [wall(far, f, a + 0.5, b - 0.5, q + 0.5, q + 2.7, c['far'], 0.06) for q in F]
    wing(S, tw + ew, S.L, k.v('yixian.pitch')); wing(W, 0, W.L - td, k.v('yixian.pitch'))
    for z in (F[0] + 3.45, F[1] + 3.1): block(m, W, 0.3, W.L - td - 0.8, z, z + 0.16, c['canopy'], 1.3, faces='flr+-')  # sun boards along the west side
    for i in range(3): f = Frame(r[i], r[i + 1]); n = max(1, round(f.L / 4.0)); H = [h for h in openings(pairs(0, f.L, 4.0 if f.L > 12 else 99), low=False)]; wall(m, f, 0, f.L, z0, hw, c['brick']); wall(far, f, 0, f.L, z0, hw, c['brick']); [wall(m, f, *h, c['glass'], 0.04) for h in H]; f.L > 20 and [wall(m, f, 0.6, f.L - 0.6, q + 0.4, q + 2.4, c['glass'], 0.04) for q in F[:1]]
    f = Frame(r[3], r[4]); wall(m, f, 0, f.L, z0, hw, c['brick']); wall(far, f, 0, f.L, z0, hw, c['brick']); [m2.polygon(c['roof'], r, hw - 0.3) for m2 in (m, far)]; ring_band(m, r, hw - 0.3, hw, c['coping'], 0.0, r_in=0.3)
    # the entrance: a slightly higher front with four pairs of slender windows between piers, a flat board over the doors
    a, b = tw, tw + ew; e = S.sub(a, b, 0.25); L = e.L; us = [L / 2 + (i - 1.5) * 1.55 for i in range(4)]; H = [(u - 0.42, u + 0.42, F[1] + 0.5, F[1] + 2.6) for u in us] + [(u - 0.42, u + 0.42, F[2] - 0.1, F[2] + 2.9) for u in us]; D = (L / 2 - 2.6, L / 2 + 2.6, pl, pl + 3.0)
    wall(m, e, 0, L, z0, pl, c['plinth'], 0.05); pierced(m, e, 0, L, pl, he, H + [D], c['brick'], deep=0.3); [window(m, e, *h, c['glass'], c['frame'], 2, 3, -0.28, 0.09) for h in H]; wall(m, e, D[0], D[1], pl, pl + 3.0, '#3a322c', -0.29)
    for u in (D[0] + 0.1, D[0] + 1.75, D[1] - 1.75, D[1] - 0.1): block(m, e, u - 0.15, u + 0.15, pl, pl + 3.0, c['plinth'], -0.02, -0.28, faces='flr')
    wall(m, e, D[0], D[1], pl + 2.2, pl + 2.32, c['frame'], -0.2); [block(m, e, u - 0.12, u + 0.12, F[1] + 0.3, he - 0.9, c['brick'], 0.22, faces='flr+') for u in [L / 2 + (i - 2) * 1.55 for i in range(5)]]
    block(m, e, 0.4, L + 0.6, pl + 3.15, pl + 3.65, c['canopy'], 2.6, faces='flr+-'); block(m, e, 0, L, he - 0.3, he, c['coping'], 0.12, faces='flr+-'); steps(m, e, 1.0, L - 0.6, 5, 0.18, 0.36, c['plinth'], 0.0, 0.05, c['plinth']); body = [S.at(a, 0.25), S.at(b, 0.25), S.at(b, -5), S.at(a, -5)]
    far.prism(c['brick'], [q[:2] for q in body], z0, he, top=c['roof']); m.polygon(c['roof'], [q[:2] for q in body], he - 0.02); g = Frame(S.at(b, 0.25)[:2], S.at(b, -5)[:2]); wall(m, g, 0, g.L, hw - 0.3, he, c['brick']); wall(m, g, 0, 0.25, z0, hw, c['brick']); g = Frame(S.at(b, -5)[:2], S.at(a, -5)[:2]); wall(m, g, 0, g.L, hw - 0.3, he, c['brick'])
    # the tower at the corner: three windows to the south, two to the west, those of the top storey arched
    A = [S.at(0.1, 0.5), S.at(tw, 0.5), S.at(tw, -td), S.at(-0.5, -td), S.at(-0.5, -0.1)]; A = [q[:2] for q in A]
    for i in range(5):
        f = Frame(A[i], A[(i + 1) % 5]); L = f.L
        if i in (0, 3):
            n = 3 if i == 0 else 2; us = [L / 2 + (j - (n - 1) / 2) * (2.05 if n == 3 else 2.5) for j in range(n)]; H = openings(us); H = [h for h in H if h[2] < F[2]] + [(u - 0.52, u + 0.52, F[2] + 0.7, F[2] + 3.55) for u in us]
            wall(m, f, 0, L, z0, pl, c['plinth'], 0.04); pierced(m, f, 0, L, pl, ht - 0.12, H, c['brick'], deep=0.2)
            for h in H:
                window(m, f, *h, c['glass'], c['frame'], 2, 1 if h[3] - h[2] < 1 else 3, -0.18, 0.09)
                if h[2] > F[2]:  # the corners left and right of the round head
                    M, R = (h[0] + h[1]) / 2, 0.52
                    for s in (-1, 1): p = [(M + s * R * math.sin(t * math.pi / 8), h[3] - R + R * math.cos(t * math.pi / 8)) for t in range(5)]; q = [(M + s * R, h[3])] + p; pts = [f.at(u, 0.0, z) for u, z in q]; m.face(c['brick'], pts[::-1] if s < 0 else pts)
            if i == 3: [block(m, f, L / 2 - 2.1, L / 2 + 2.1, z, z + 0.18, c['canopy'], 1.3, faces='flr+-') for z in (F[0] + 3.4, F[1] + 3.3)]
        else: wall(m, f, 0, L, z0, ht - 0.12, c['brick']); i == 4 and wall(m, f, 0, L, z0, pl, c['plinth'], 0.04)
    m.polygon(c['roof'], A, ht - 0.12); ring_band(m, A, ht - 0.14, ht, c['coping'], 0.08, r_in=0.3); far.prism(c['brick'], A, z0, ht, top=c['roof']); f = Frame(A[0], A[1]); [wall(far, f, f.L / 2 - 2.6, f.L / 2 + 2.6, q + 0.5, q + 2.9, c['far'], 0.06) for q in F]
    # ---------- the hall: concrete all round, in every bay a tall brick field with rounded ends and a light strip of windows
    r = P['w264250556']; hh = k.v('hall.top'); cz = 1.4
    def bays(f, a, b, n, i0=0):
        w = (b - a) / n
        for i in range(n):
            u = a + w * (i + 0.5); R = w / 2 - 0.45; zt = hh - 1.5; q = 0.8; pts = [(u - R + q, cz), (u + R - q, cz), (u + R - q * 0.3, cz + q * 0.3), (u + R, cz + q)] + [(u + R * math.cos(math.pi * j / 8), zt - R + R * math.sin(math.pi * j / 8)) for j in range(9)] + [(u - R, cz + q), (u - R + q * 0.3, cz + q * 0.3)]
            m.face(c['hall_brick'], [f.at(x, 0.03, z) for x, z in pts]); s = 0.62; H = R * 0.86; top = [(u - s, zt - 7.2), (u + s, zt - 7.2), (u + H, zt - 5.6), (u + H, zt - R)] + [(u + H * math.cos(math.pi * j / 6), zt - R + H * math.sin(math.pi * j / 6)) for j in range(1, 6)] + [(u - H, zt - R), (u - H, zt - 5.6)]
            m.face(c['hall_light'], [f.at(x, 0.07, z) for x, z in top]); wall(m, f, u - s, u + s, cz + 1.0, zt - 7.1, c['hall_light'], 0.07)
            for z1, z2 in ((3.4, 8.8), (10.4, 13.0), (15.0, 18.0), (zt - 5.6, zt - 2.8), (zt - 2.3, zt - 0.7)): window(m, f, u - s + 0.08, u + s - 0.08, z1, z2, c['glass2'], c['hall_light'], 2, max(2, round((z2 - z1) / 0.9)), 0.11, 0.07)
        for i in range(n + 1): u = a + w * i; block(m, f, u - 0.32, u + 0.32, z0, hh - 0.4, c['hall'], 0.45, faces='flr+')
    for i in range(4):
        f = Frame(r[i], r[(i + 1) % 4]); L = f.L; wall(m, f, 0, L, z0, hh, c['hall']); wall(far, f, 0, L, z0, hh, c['hall']); a, b, n = {3: (5.2, L - 1.2, 4), 0: (12.0, L - 1.2, 7), 1: (1.2, L - 1.2, 5), 2: (1.2, L - 1.2, 9)}[i]
        if i == 0: wall(m, f, 1.0, 11.4, 0.6, hh - 1.2, c['hall_brick'], 0.03)
        if i != 1: bays(f, a, b, n)
        w = (b - a) / n; [wall(far, f, a + w * j + 0.5, a + w * (j + 1) - 0.5, 1.4, hh - 2.0, c['hall_brick'], 0.1) for j in range(n)]
    f = Frame(r[3], r[0])  # the open stair on the road side, left of the ribs
    for j in range(6): z = 0.3 + 4.0 * j; block(m, f, 0.2, 4.6, z, z + 1.35, c['stair'], 2.3, 2.1, faces='flr+-b'); block(m, f, 0.2, 4.6, z, z + 0.25, c['stair'], 2.1, 0, faces='+-'); j < 5 and m.quad(c['stair'], f.at(0.5, 1.9, z + 0.3), f.at(4.3, 1.9, z + 4.0), f.at(4.3, 1.9, z + 4.5), f.at(0.5, 1.9, z + 0.8))
    [block(m, f, u, u + 0.4, z0, 21.6, c['hall'], 2.3, 1.9, faces='flrb+') for u in (0.0, 4.4)]
    for mm in (m, far): mm.polygon(c['roof'], r, hh - 0.6 if mm is m else hh)
    ring_band(m, r, hh - 0.6, hh, c['hall'], 0.0, r_in=0.35); x, y, _ = Frame(r[3], r[0]).at(L := Frame(r[3], r[0]).L - 0.5, -0.5); m.cyl(c['corner'], x, y, z0, 1.05, hh - z0, 10)
    # ---------- the science building: brick, a round concrete pillar at the corner, on top a crown of cream fins
    r = P['w282885469']; hs, zc = k.v('science.top'), k.v('science.crown'); fl = zc / 4
    for i in range(6):
        f = Frame(r[i], r[(i + 1) % 6]); L = f.L; wall(m, f, 0, L, z0, hs, c['sci_brick']); wall(far, f, 0, L, z0, hs, c['sci_brick'])
        if i not in (0, 5): [wall(m, f, 1.2, L - 1.2, fl * j + 1.0, fl * j + 2.6, c['glass'], 0.04) for j in range(5) if L > 6]; continue
        a, b = (6.2, L - 0.6) if i == 0 else (0.6, L - 6.6); n = max(2, round((b - a) / 5.4)); w = (b - a) / n  # crown and pillars from a to b; the rest is plain brick with narrow windows
        block(m, f, a, b, zc, zc + 0.5, c['crown'], 1.5, faces='flr+-'); block(m, f, a, b, hs - 0.35, hs + 0.05, c['crown'], 1.3, faces='flr+-'); wall(m, f, a, b, zc + 0.5, hs - 0.35, c['crown'], 0.03); q = max(3, round((b - a) / 1.9)); [block(m, f, a + (b - a) * j / q - 0.13, a + (b - a) * j / q + 0.13, zc + 0.5, hs - 0.35, c['crown'], 1.4, faces='flr') for j in range(q + 1)]
        for j in range(q): u = a + (b - a) * (j + 0.5) / q; wall(m, f, u - 0.5, u + 0.5, zc + 2.6, hs - 1.2, c['glass'], 0.06)
        block(far, f, a, b, zc, hs, c['crown'], 1.3, faces='flr+-')
        for j in range(4):
            wall(far, f, a, b, fl * j + 1.1, fl * j + 2.7, '#77706a', 0.05)
            for t in range(n): u = a + w * (t + 0.5); window(m, f, u - w / 2 + 0.75, u + w / 2 - 0.75, fl * j + 1.1, fl * j + 2.8, c['glass'], c['hall_light'], 4, 2, 0.05, 0.1); block(m, f, u - w / 2 + 0.6, u + w / 2 - 0.6, fl * j + 0.95, fl * j + 1.1, c['pillar'], 0.22, faces='f+-')
        for t in range(n + 1): x, y, _ = f.at(a + w * t, 0.1); m.cyl(c['pillar'], x, y, z0, 0.42, zc - z0, 6, cap=False)
        if i == 5:  # a cream louvre from the roof down to the second storey
            block(m, f, L - 6.0, L - 3.9, fl * 2, hs + 0.2, c['crown'], 0.6, faces='flr+-')
            with m.fine(): [wall(m, f, L - 6.0, L - 3.9, fl * 2 + 0.45 * j, fl * 2 + 0.45 * j + 0.14, '#9c937f', 0.62) for j in range(1, int((hs - fl * 2) / 0.45))]
        else: [window(m, f, 3.4, 4.1, fl * j + 1.0, fl * j + 2.8, c['glass'], c['hall_light'], 1, 2, 0.05, 0.1) for j in range(5)]
    x, y, _ = Frame(r[5], r[0]).at(Frame(r[5], r[0]).L - 0.7, -0.7); [mm.cyl(c['corner'], x, y, z0, 1.25, hs + 0.3 - z0, n) for mm, n in ((m, 12), (far, 6))]; m.polygon(c['roof'], r, hs - 0.8); far.polygon(c['roof'], r, hs); ring_band(m, r, hs - 0.8, hs, c['pillar'], 0.02, r_in=0.3)
    # ---------- the white wall of 1963 beside the gate: a wavy top, a narrow and a round opening
    q = Frame(*rec['line']['gate_wall']); L = q.L; g = k.ground(*q.at(L / 2)[:2]); n = 28; hump = lambda u, m_, w, h: h * max(0.0, math.cos(min(1.0, abs(u - m_) / w) * math.pi / 2)) ** 1.3
    top = [(L * i / n, 2.05 + hump(L * i / n, 1.65, 1.35, 0.85) + hump(L * i / n, 4.55, 1.95, 1.05)) for i in range(n + 1)]; ell = lambda u, z, a, b, s, p=1.0: [(u + a * math.copysign(abs(math.cos(2 * math.pi * i / s)) ** p, math.cos(2 * math.pi * i / s)), z + b * math.sin(2 * math.pi * i / s)) for i in range(s)]
    holes = [ell(1.65, 1.45, 0.55, 1.05, 12, 1.25), ell(4.55, 1.45, 1.22, 1.28, 16)]; ring = [(0, -0.4), (L, -0.4)] + top[::-1]; t = 0.32; at = lambda p, v: q.at(p[0], v, g + p[1])
    for T in tess(ring, holes): T = list(T); s = (T[1][0] - T[0][0]) * (T[2][1] - T[0][1]) - (T[1][1] - T[0][1]) * (T[2][0] - T[0][0]); T = T if s > 0 else T[::-1]; m.face(c['gate'], [at(p, t / 2) for p in T]); m.face(c['gate'], [at(p, -t / 2) for p in T[::-1]])
    for E in [ring] + [h[::-1] for h in holes]:
        for a, b in zip(E, E[1:] + E[:1]):
            if a[1] < -0.3 and b[1] < -0.3: continue
            m.quad(c['gate'], at(a, t / 2), at(a, -t / 2), at(b, -t / 2), at(b, t / 2))
    block(far, q, 0, L, g - 0.4, g + 2.6, c['gate'], t / 2, -t / 2, faces='flr+b'); k.solid([q.at(0, -t / 2)[:2], q.at(L, -t / 2)[:2], q.at(L, t / 2)[:2], q.at(0, t / 2)[:2]], 2.4)
    G = rec['gates'][0]; x, y = G['at']; h = math.radians(G['az']); d = (-math.cos(h), math.sin(h)); w = G['opening']['v']; f = Frame((x - d[0] * 8, y - d[1] * 8), (x + d[0] * 8, y + d[1] * 8)); g = k.ground(x, y)
    for a, b, col, hp in ((8 - w / 2 - 1.45, 8 - w / 2, c['gate'], 3.0), (8 + w / 2, 8 + w / 2 + 1.1, c['gate_red'], 2.9)): block(m, f, a, b, g - 0.4, g + hp, col, 0.3, -0.3, faces='flrb+'); k.solid([f.at(a, -0.3)[:2], f.at(b, -0.3)[:2], f.at(b, 0.3)[:2], f.at(a, 0.3)[:2]], hp)
    for a, b in ((8 - w / 2 + 0.1, 8 - w / 2 + 1.0), (8 + w / 2 - 1.0, 8 + w / 2 - 0.1)):  # the folding gate pushed to both sides
        for zz in (0.12, 1.0, 1.9): block(m, f, a, b, g + zz, g + zz + 0.07, c['gate_red'], -0.35, -0.42, faces='fb+')
        with m.fine(): [block(m, f, a + 0.15 * j, a + 0.15 * j + 0.05, g + 0.1, g + 2.15, c['gate_red'], -0.33, -0.4, faces='fb') for j in range(7)]
    C = colours(k); campus(k, rec, skip=('w282885461', 'w264250556', 'w282885469'), near_max=k.v('near_max'), far_max=595, gates=False, C=C)
