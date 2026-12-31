"""西門紅樓: the brick octagon with light stone bands and a gable on every side, and behind it the low market halls in the shape of a cross. The octagon is regular, 8 m to a side, set on the east end of the outline from OpenStreetMap."""
import math
from ..core import Frame, arch_pane, arch_ring, arch_wall, band, block, ccw, cornice, courses, pierced, ring_band, wall, window
from ..roofs import gable_roof, pyramid

def build(k, rec, o):
    m, far = k.near, k.far; B, T, RF, G, SL, DR, WD = (k.v('colours.' + c) for c in ('brick', 'stone', 'octagon_roof', 'glass', 'slate', 'door', 'monitor')); H = lambda n: k.v('heights.' + n); z0 = k.foot
    x, y, deg = k.v('octagon'); s = k.v('side'); R = s / 2 / math.sin(math.pi / 8); oc = [(x + R * math.cos(math.radians(deg + 22.5 + 45 * i)), y + R * math.sin(math.radians(deg + 22.5 + 45 * i))) for i in range(8)]; z1, z2, zp, zg = H('floor'), H('cornice'), H('parapet'), H('gable')
    for i in range(8):
        f = Frame(oc[i], oc[(i + 1) % 8]); L = f.L; c = L / 2; door = i in k.v('doors'); front = i == 7
        inside = abs((math.degrees(math.atan2(f.n[1], f.n[0])) - deg + 180) % 360 - 180) > 170  # the side the market hall joins on
        H1 = [(c + q - 0.75, c + q + 0.75, 0.9, 3.3) for q in (-2.55, 2.55)]; mid = (c - 1.25, c + 1.25)
        wall(m, f, 0, L, z0, 0.35, '#a09a8e', 0.1)
        # ground floor: bricked-up niches beside the door
        arch_wall(m, f, c - 1.5, c + 1.5, z0, z1, *mid, 3.05, 0.45, B, 0, 0.35, seg=6); pierced(m, f, 0, c - 1.5, z0, z1, H1[:1], B, 0, 0.14); pierced(m, f, c + 1.5, L, z0, z1, H1[1:], B, 0, 0.14)
        for h in H1: wall(m, f, *h, '#a8543d', -0.14); block(m, f, h[0] - 0.1, h[1] + 0.1, h[2] - 0.22, h[2], T, 0.12); wall(m, f, (h[0] + h[1]) / 2 - 0.12, (h[0] + h[1]) / 2 + 0.12, h[3] + 0.05, z1 - 0.4, T, 0.05)
        arch_pane(m, f, *mid, z0, 3.05, 0.45, DR if door else G, -0.3, 6); door and wall(m, f, c - 0.03, c + 0.03, 0.1, 3.3, '#2a2220', -0.25)
        if door: P = f.at; m.quad('#4d4a44', P(c - 1.75, 1.35, 3.55), P(c + 1.75, 1.35, 3.55), P(c + 1.75, 0, 4.1), P(c - 1.75, 0, 4.1)); m.quad('#3b3833', P(c - 1.75, 0, 4.0), P(c + 1.75, 0, 4.0), P(c + 1.75, 1.35, 3.45), P(c - 1.75, 1.35, 3.45)); wall(m, f, c - 1.75, c + 1.75, 3.4, 3.58, '#3b3833', 1.35)
        # first floor: an arched window between two square ones, brick and stone in turn
        W = [(c + q - 0.62, c + q + 0.62, 5.15, 7.2) for q in (-2.55, 2.55)]; a = (c - 0.68, c + 0.68)
        arch_wall(m, f, c - 1.3, c + 1.3, 5.05, z2, *a, 6.65, 0.68, B, 0, 0.25, seg=6); arch_ring(m, f, *a, 6.65, 0.68, T, 0.22, 0.07, 6); arch_pane(m, f, *a, 5.05, 6.65, 0.68, G, -0.2, 6); wall(m, f, c - 1.3, c + 1.3, z1, 5.05, B); pierced(m, f, 0, c - 1.3, z1, z2, W[:1], B, 0, 0.2); pierced(m, f, c + 1.3, L, z1, z2, W[1:], B, 0, 0.2)
        cut = W + [(a[0] - 0.24, a[1] + 0.24, 5.05, 7.55)]
        for h in W: window(m, f, *h, G, '#3f4a48', 4, 5, -0.18); [m.quad(T, f.at(u - 0.12 + q, 0.06, 7.25), f.at(u + 0.12 + q, 0.06, 7.25), f.at(u + 0.16 + q * 1.35, 0.06, 7.85), f.at(u - 0.16 + q * 1.35, 0.06, 7.85)) for u in [(h[0] + h[1]) / 2] for q in (-0.55, 0, 0.55)]
        with m.fine(): [wall(m, f, c - 0.68 + 0.34 * j - 0.02, c - 0.68 + 0.34 * j + 0.02, 5.05, 7.0, '#3f4a48', -0.16) for j in (1, 2, 3)]
        courses(m, f, 0, L, [(5.35 + 0.42 * j, 5.52 + 0.42 * j) for j in range(5)] + [(8.0, 8.2)], cut, T, 0.05, (1, 1)); wall(m, f, 0, L, 4.95, 5.12, T, 0.07)
        for u in (0, L, c - 1.75, c + 1.75):  # pilasters, banded
            a_, b_ = max(0, u - 0.4), min(L, u + 0.4); block(m, f, a_, b_, z0, z2, B, 0.16, faces='flr'); [wall(m, f, a_, b_, z, z + 0.17, T, 0.21) for z in [5.35 + 0.42 * j for j in range(5)] + [z1 - 0.3, 8.0]]
        band(m, f, 0, L, z1 - 0.28, z1, T, 0.1, False, (1, 1)); band(m, f, 0, L, z2, z2 + 0.2, T, 0.22, False, (1, 1)); band(m, f, 0, L, z2 + 0.2, z2 + 0.5, T, 0.42, False, (1, 1))
        with m.fine(): [block(m, f, L * (j + 0.5) / 20 - 0.09, L * (j + 0.5) / 20 + 0.09, z2 - 0.02, z2 + 0.2, T, 0.38, 0.2, faces='flr') for j in range(20)]
        # parapet and gable
        zc = z2 + 0.5; wall(m, f, 0, L, zc, zp - 0.2, B, -0.05); band(m, f, 0, L, zp - 0.2, zp, T, 0.12, False, (1, 1)); w = 1.65; gz = zg - 0.95; P = f.at
        m.quad(B, P(L, -0.35, zc), P(0, -0.35, zc), P(0, -0.35, zp), P(L, -0.35, zp)); m.quad(T, P(0, 0, zp), P(L, 0, zp), P(L, -0.35, zp), P(0, -0.35, zp))
        arch_wall(m, f, c - w, c + w, zc, gz, c - 1.1, c + 1.1, zc + 0.75, 0.5, B, 0.12, 0.3, seg=6); arch_pane(m, f, c - 1.1, c + 1.1, zc, zc + 0.75, 0.5, G, -0.1, 6); m.face(B, [P(c - w, 0.12, gz), P(c + w, 0.12, gz), P(c, 0.12, zg - 0.15)]); wall(m, f, c - w, c + w, zc, zc + 0.12, T, 0.2)
        [wall(m, f, c + q - 0.03, c + q + 0.03, zc + 0.12, zc + 1.2, '#7a5b3e', -0.06) for q in (-0.55, 0, 0.55)]; wall(m, f, c - 0.18, c + 0.18, zc + 1.2, gz + 0.35, T, 0.18)
        for p, q, za, zb in ((c - w - 0.25, c, gz - 0.1, zg - 0.2), (c, c + w + 0.25, zg - 0.2, gz - 0.1)): m.quad(T, P(p, 0.4, za), P(q, 0.4, zb), P(q, 0.4, zb + 0.28), P(p, 0.4, za + 0.28)); m.quad(T, P(p, 0.4, za + 0.28), P(q, 0.4, zb + 0.28), P(q, -2.6, zb + 0.28), P(p, -2.6, za + 0.28)); m.quad(T, P(p, 0.12, za), P(q, 0.12, zb), P(q, 0.4, zb), P(p, 0.4, za))
        [block(m, f, u - 0.22, u + 0.22, gz - 0.55, gz - 0.1, T, 0.4, faces='flr-') for u in (c - w - 0.05, c + w + 0.05)]
        for u, sg in ((c - w, 1), (c + w, -1)): q = [P(u, -2.6, zc), P(u, 0.12, zc), P(u, 0.12, gz), P(u, -2.6, gz)]; m.face(B, q if sg > 0 else q[::-1])
        # far
        wall(far, f, 0, L, z0, z1, B); wall(far, f, 0, L, z1, z2, '#b3745f'); wall(far, f, 0, L, z2, z2 + 0.5, T, 0.2); wall(far, f, 0, L, z2 + 0.5, zp, B); [wall(far, f, h[0], h[1], h[2], h[3], G, 0.06) for h in W]; wall(far, f, a[0], a[1], 5.05, 7.2, G, 0.06); far.face(B, [P(c - w, 0.1, zc), P(c + w, 0.1, zc), P(c + w, 0.1, gz), P(c, 0.1, zg), P(c - w, 0.1, gz)]); far.quad(T, P(c - w, 0.1, gz), P(c, 0.1, zg), P(c, -2.6, zg), P(c - w, -2.6, gz)); far.quad(T, P(c, 0.1, zg), P(c + w, 0.1, gz), P(c + w, -2.6, gz), P(c, -2.6, zg)); door and wall(far, f, *mid, 0.1, 3.4, DR, 0.05)
        if i == k.v('sign'): block(m, f, c - 1.25, c + 1.25, 4.05, 5.0, '#26282a', 0.32); wall(m, f, c - 1.15, c + 1.15, 4.14, 4.91, '#e3e1da', 0.37); k.text('西門紅樓', f, c, 4.24, 0.5, '#26282a', 0.43, 0.08)
    r8 = [(x + (p[0] - x) * 0.965, y + (p[1] - y) * 0.965) for p in oc]
    for q in (m, far): pyramid(q, r8, z2 + 0.45, k.v('top') - z2 - 0.45, RF, over=0)
    with m.fine():  # standing seams
        for i in range(8):
            a, b = r8[i], r8[(i + 1) % 8]
            for j in range(1, 8): t = j / 8; w = 0.008; p, q = ((a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v) for v in (t - w, t + w)); e = 0.92 - abs(t - 0.5) * 1.7; zt = k.v('top'); zb = z2 + 0.45; m.face('#5c7067', [(*p, zb + 0.05), (*q, zb + 0.05), (p[0] + (x - p[0]) * e, p[1] + (y - p[1]) * e, zb + (zt - zb) * e + 0.05)])
    m.cyl('#55585a', x, y, k.v('top') - 0.1, 0.07, 2.3, 5, 0.02, cap=False)
    # ---------- the cross of market halls: brick, arched windows, grey tiles, a glass monitor along the ridge
    ze, zr = H('hall_eave'), H('hall_ridge')
    for (a, b), w, off in zip(k.v('halls.axes'), k.v('halls.width'), (1.0, 0.0)):
        d = Frame(a, b); L = d.L; F = [(d.sub(0, L, w / 2), True), (Frame(d.at(L, -w / 2)[:2], d.at(0, -w / 2)[:2]), True), (Frame(d.at(L, w / 2)[:2], d.at(L, -w / 2)[:2]), False), (Frame(d.at(0, -w / 2)[:2], d.at(0, w / 2)[:2]), False)]
        for f, side in F:
            for q in (m, far): wall(q, f, 0, f.L, z0, ze, B)
            wall(m, f, 0, f.L, z0, 0.4, '#a09a8e', 0.08); n = max(1, round(f.L / 3.3)) if side else 3
            for j in range(n): u = f.L * (j + 0.5) / n; arch_pane(m, f, u - 0.75, u + 0.75, 1.0, 2.3, 0.4, G, 0.05, 5); arch_ring(m, f, u - 0.75, u + 0.75, 2.3, 0.4, '#8f4633', 0.2, 0.07, 5); wall(m, f, u - 0.85, u + 0.85, 0.85, 1.0, T, 0.08); wall(m, f, u - 0.03, u + 0.03, 1.0, 2.7, '#6d7472', 0.1); wall(m, f, u - 0.75, u + 0.75, 1.85, 1.92, '#6d7472', 0.1)
            wall(far, f, 0.8, f.L - 0.8, 1.0, 2.5, '#6b4238', 0.05)
            if not side: [q.face(B, [f.at(0, 0, ze), f.at(f.L, 0, ze), f.at(f.L / 2, 0, zr)]) for q in (m, far)]; disc_ = f.L / 2; arch_pane(m, f, disc_ - 0.5, disc_ + 0.5, ze + 0.2, ze + 1.0, 0.5, G, 0.05, 6)
        for q in (m, far): gable_roof(q, d, 0, L, -w / 2, w / 2, ze, zr - ze, SL, over=0.5)
        gm = 0.9; block(m, d, 1.5, L - 1.5, zr - 0.75, zr + 0.75, WD, gm, -gm, faces='fblr'); [m.quad('#8fb0ac', *q) for q in ((d.at(1.2, gm + 0.15, zr + 0.75), d.at(L - 1.2, gm + 0.15, zr + 0.75), d.at(L - 1.2, 0, zr + 1.3), d.at(1.2, 0, zr + 1.3)), (d.at(L - 1.2, -gm - 0.15, zr + 0.75), d.at(1.2, -gm - 0.15, zr + 0.75), d.at(1.2, 0, zr + 1.3), d.at(L - 1.2, 0, zr + 1.3)))]; block(far, d, 1.5, L - 1.5, zr - 0.75, zr + 1.0, '#86a5a1', gm, -gm, faces='fblr+')
        with m.fine(): [block(m, d, u - 0.05, u + 0.05, zr - 0.6, zr + 0.75, '#4c6a68', gm + 0.06, -gm - 0.06, faces='fb') for u in [1.5 + (L - 3) * j / round(L / 2) for j in range(round(L / 2) + 1)]]
