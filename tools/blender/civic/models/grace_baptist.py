"""懷恩堂: one huge brown roof that sweeps up steeply from a low brick front to a level edge with turned-up ends, a red slab tower with a cross, and a brick
building of four storeys behind it on 溫州街."""
from ..core import Frame, arch_pane, arch_ring, arch_wall, block, wall
from ..parts_service import thin, walls_of

def build(k, rec, o):
    BR, RT, RD, TW, GL, SH, WH, RO = (k.v('colours.' + c) for c in ('brick', 'tile', 'shade', 'tower', 'glass', 'sill', 'edge', 'flat')); m, far = k.near, k.far; H = lambda n: k.v('heights.' + n); z0 = k.foot
    hall = o.parts['hall']; F = Frame(hall[0], hall[1]); L = F.L; D = max(-F.uv(*p)[1] for p in hall); P = F.at; e, r = H('eave'), H('ridge')
    # ---------- the roof: every level is a rectangle, (height, setback in front, setback at the sides); the slope gets steeper towards the top
    prof = [(e, -1.3, -0.5), (e + (r - e) * 0.34, 3.6, 1.7), (e + (r - e) * 0.66, 6.9, 3.4), (e + (r - e) * 0.88, 8.6, 4.3), (r, 9.0, 4.2)]
    def sheet(g, Q, c=RT):
        for i, ((z, f, s), (z2, f2, s2)) in enumerate(zip(Q, Q[1:])):
            col = RD if i == len(Q) - 2 else c; up = 0.7 if z2 == r else 0.0; dn = 0.0
            g.face(col, [P(s, -f, z), P(L - s, -f, z), P(L - s2, -f2, z2 + up), P(L / 2, -f2, z2), P(s2, -f2, z2 + up)])
            g.quad(c, P(s, -D, z), P(s, -f, z), P(s2, -f2, z2 + up), P(s2, -D, z2)); g.quad(c, P(L - s, -f, z), P(L - s, -D, z), P(L - s2, -D, z2), P(L - s2, -f2, z2 + up))
        z, f, s = Q[-1]; g.quad(RO, P(s, -f - 0.4, z - 0.3), P(L - s, -f - 0.4, z - 0.3), P(L - s, -D, z - 0.3), P(s, -D, z - 0.3)); g.face(c, [P(L - Q[i][2], -D, Q[i][0]) for i in range(len(Q))] + [P(Q[i][2], -D, Q[i][0]) for i in range(len(Q) - 1, -1, -1)])
        g.quad(c, P(L - s, -f - 0.4, z - 0.3), P(s, -f - 0.4, z - 0.3), P(s, -f, z + 0.3), P(L - s, -f, z + 0.3))
    sheet(m, prof); sheet(far, [prof[0], prof[2], prof[4]])
    for g in (m, far): block(g, F, -0.5, L + 0.5, e - 0.35, e + 0.02, WH, 1.3, 0.0, faces='flr-')
    with m.fine():  # the courses of the tiles
        for i in range(1, 14):
            t = i / 14; z = e + (r - e) * 0.66 * t; j = 0 if t < 0.34 / 0.66 else 1; a, b = prof[j], prof[j + 1]; q = (z - a[0]) / (b[0] - a[0]); f, s = a[1] + (b[1] - a[1]) * q, a[2] + (b[2] - a[2]) * q; m.quad('#96694a', P(s, -f + 0.05, z), P(L - s, -f + 0.05, z), P(L - s, -f + 0.03, z + 0.06), P(s, -f + 0.03, z + 0.06))
    # ---------- the low brick front: arched openings, the entrance in the middle
    n = k.v('arches'); w = (L - 1.6) / n
    for g in (m, far):
        for q in (Frame(P(0, -D), P(0, 0)), Frame(P(L, 0), P(L, -D))): wall(g, q, 0, q.L, z0, e, BR)
        wall(g, Frame(P(L, -D), P(0, -D)), 0, L, z0, e, BR)
    wall(far, F, 0, L, z0, e, BR); wall(m, F, 0, 0.8, z0, e, BR); wall(m, F, L - 0.8, L, z0, e, BR)
    for i in range(n):
        a = 0.8 + w * i; big = i == n // 2; j = 0.45 if big else 0.8; rad = (w - 2 * j) / 2; sp = 4.6 - rad
        arch_wall(m, F, a, a + w, z0, e, a + j, a + w - j, sp, rad, BR, deep=0.7, seg=10); arch_ring(m, F, a + j, a + w - j, sp, rad, '#64382f', w=0.35, v=0.08, seg=10); arch_pane(m, F, a + j, a + w - j, z0 if big else 0.9, sp, rad, '#33302d' if big else GL, v=-0.6, seg=10); wall(far, F, a + j + 0.2, a + w - j - 0.2, 0.3, 4.2, '#33302d' if big else GL, 0.08)
        if not big: wall(m, F, a + j, a + w - j, z0, 0.9, BR, -0.05); [wall(m, F, a + j + 2 * rad * t - 0.04, a + j + 2 * rad * t + 0.04, 0.9, sp + rad * 0.7, SH, -0.52) for t in (0.33, 0.67)]
        else: [wall(m, F, a + j + 2 * rad * t - 0.05, a + j + 2 * rad * t + 0.05, z0, sp + rad * 0.6, '#8a8078', -0.5) for t in (0.25, 0.5, 0.75)]
    block(m, F, 0.8 + w * (n // 2) - 0.6, 0.8 + w * (n // 2 + 1) + 0.6, z0, 0.15, '#a8a39a', 1.6)
    # ---------- the building behind: rounded brick piers, windows set deep between them, sloping sills
    Z = H('rear'); R = o.parts['rear']; st = Z / 4.15
    for g in (m, far): g.polygon(RO, thin(R, 0.2), Z - 0.4)
    for f, _ in walls_of(R, 0.2):
        if f.n[0] > 0.8 and P(0, -D)[0] - 3 < f.at(f.L / 2)[0]: wall(m, f, 0, f.L, e - 0.5, Z, BR); wall(far, f, 0, f.L, e - 0.5, Z, BR); continue  # stands against the hall
        for g in (m, far): wall(g, f, 0, f.L, z0, Z, BR)
        if f.L < 5: continue
        n = max(1, round(f.L / k.v('bay'))); w = f.L / n; west = f.n[0] < -0.8; door = n // 2 if west and f.L > 12 else -1
        for s in range(4): wall(far, f, 0.6, f.L - 0.6, st * s + 1.0, st * s + 2.6, '#4a312b', 0.06) if west or f.L > 8 else None
        for i in range(n + 1): u = min(max(w * i, 0.25), f.L - 0.25); block(m, f, u - 0.25, u + 0.25, z0, Z - 0.5, BR, 0.4, faces='flr+') if west or f.L > 8 else None
        for i in range(n):
            for s in range(4):
                if i in (door, door + 1) and s == 0 and door >= 0: continue
                a, b, z = w * i + 0.5, w * (i + 1) - 0.5, st * s; wall(m, f, a, b, z + 1.0, z + 2.6, GL, 0.05); west and m.quad(SH, f.at(w * i + 0.25, 0.38, z + 0.75), f.at(w * (i + 1) - 0.25, 0.38, z + 0.75), f.at(w * (i + 1) - 0.25, 0.05, z + 1.0), f.at(w * i + 0.25, 0.05, z + 1.0)); west and wall(m, f, w * i + 0.25, w * (i + 1) - 0.25, z + 0.55, z + 0.75, BR, 0.38)
        if door >= 0:
            a, b = w * door + 0.25, w * (door + 2) - 0.25; wall(m, f, a, b, z0, 2.7, '#b99a68', 0.06); [wall(m, f, a + (b - a) * i / 4 - 0.04, a + (b - a) * i / 4 + 0.04, z0, 2.7, '#4b4038', 0.1) for i in range(5)]; block(m, f, a - 0.1, b + 0.1, 2.75, 4.0, BR, 0.62); k.text(rec['text'][0]['v'], f, (a + b) / 2, 3.1, 0.6, c='#d6d2c8', v=0.68, gap=0.7)
    for g in (m, far): g.prism(BR, o.parts['low'], z0, H('low'), top=RO)
    # ---------- the tower: a slab with a cross cut into it, a lower one behind
    x, y = k.v('tower.at'); s, d = k.v('tower.width'), k.v('tower.depth'); t = H('tower'); f = Frame((x - F.d[0] * s / 2, y - F.d[1] * s / 2), (x + F.d[0] * s / 2, y + F.d[1] * s / 2))
    for g in (m, far): block(g, f, 0, s, z0, t, TW, 0, -d * 0.55, faces='flrb+'); block(g, f, 0.35, s + 0.45, z0, t - 1.5, '#67372e', -d * 0.55, -d, faces='lrb+')
    for g in (m, far): wall(g, f, s / 2 - 0.1, s / 2 + 0.1, t - 6.3, t - 1.6, '#432420', 0.05); wall(g, f, s / 2 - 0.75, s / 2 + 0.75, t - 3.3, t - 3.1, '#432420', 0.05)
    k.solid([f.at(0, 0)[:2], f.at(s, 0)[:2], f.at(s, -d)[:2], f.at(0, -d)[:2]][::-1] if False else [f.at(0, -d)[:2], f.at(s, -d)[:2], f.at(s, 0)[:2], f.at(0, 0)[:2]], t)
