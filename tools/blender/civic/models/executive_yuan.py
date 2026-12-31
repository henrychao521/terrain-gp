"""行政院: long horizontal galleries, a four-storey middle with two blind towers, a granite porch. Plan from OpenStreetMap, heights and bays from photos
(data/civic/own/executive_yuan.json). The sides and the rear are not on any photo I have: their windows follow the front's rhythm. Flags and guards are left out."""
import math
from ..core import arch_pane, arch_wall, band, block, column, pierced, steps, wall, window
from ..parts_own import Plan, blob, panes, shrub

def build(k, rec, o):
    P = Plan(k.v('axis')); m, far = k.near, k.far; z0 = k.foot
    B, TR, CO, GW, WA, G, FR, PO, PL, PT, FL = (k.v('colours.' + c) for c in ('brick', 'coping', 'column', 'gallery_wall', 'wainscot', 'glass', 'frame', 'porch', 'plinth', 'plate', 'flat_roof'))
    f2, f3, sf, ze, zs, zc, zp, zr = (k.v(p) for p in ('levels.floor2', 'levels.floor3', 'levels.gallery_soffit', 'eave', 'levels.shoulder', 'levels.middle', 'top', 'levels.rear')); zb = 5.5  # top of the granite on the middle block
    U, V, Vw = 9.55, -27.2, -23.5  # half width and front of the middle block, wall behind the galleries

    # ---------- the two wings of galleries
    pitch, first = k.v('columns.pitch'), k.v('columns.first')
    for s in (-1, 1):
        F = lambda a, b, v: P.front(*sorted((s * a, s * b)), v)
        def rim(d): a, b = 3.3 - d, 2.2 - d; r = [(s * U, -26.2 + d), (s * 36.6, -26.2 + d)] + [(s * (36.6 + a * math.sin(math.radians(22.5 * t))), -24.0 - b * math.cos(math.radians(22.5 * t))) for t in (1, 2, 3, 4)]; return r if s > 0 else r[::-1]
        def strip(q, d, za, zb_, c, top=None, under=None):
            r = P.ring(rim(d)); [q.quad(c, (*a, za), (*b, za), (*b, zb_), (*a, zb_)) for a, b in zip(r, r[1:])]
            lid = P.ring(rim(d) + ([(s * (39.9 - d), Vw), (s * U, Vw)] if s > 0 else [(s * U, Vw), (s * (39.9 - d), Vw)])); top and q.polygon(top, lid, zb_); under and q.polygon(under, lid, za, up=False)
        for f, d in ((f2, 0.0), (f3, 0.12)):  # a slab, a brick parapet, a slit, a rail
            strip(m, d, f, f + 0.3, TR, '#8d857a', '#9b9488'); strip(m, d + 0.07, f + 0.3, f + 0.92, B); strip(m, d + 0.3, f + 0.9, f + 1.05, '#4a423a'); strip(m, d, f + 1.02, f + 1.28, TR, TR, TR)
            strip(far, d, f, f + 1.25, B)
        strip(m, 0.22, sf, sf + 0.25, TR, None, '#9b9488'); strip(m, 0.26, sf + 0.25, ze - 0.3, B); strip(m, 0.18, ze - 0.3, ze, TR, FL); strip(far, 0.26, sf, ze, B, FL)
        us = [first + pitch * i for i in range(6)]
        for f, top in ((f2, f3), (f3, sf)):
            for u in us: x, y = P.at(s * u, -25.5); m.lathe(CO, x, y, [(0.37, f + 0.3), (0.34, top)], 9); far.box(CO, x, y, f + 1.2, 0.6, 0.2, top - f - 1.2, P.yaw, faces='s')
            g = F(U, 39.9, Vw); L = g.L; wall(m, g, 0, L, f + 0.3, top, GW); wall(m, g, 0, L, f + 0.3, f + 1.35, WA, 0.05); wall(far, g, 0, L, f + 1.2, top, '#5b534b')
            for i in range(7):
                for q in (-0.98, 0.98):
                    u = first + pitch * (i - 0.5) + q
                    if u - 0.5 > U + 0.1: a = (s * u - s * U) if s > 0 else (s * u + 39.9); w = (a - 0.5, a + 0.5, f + 1.35, min(top - 0.55, f + 3.75)); window(m, g, *w, G, FR, 2, 2, 0.06)
        # ground floor: windows in pairs under the balcony, a pinkish stone foot
        g = F(U, 38.2, -25.4); L = g.L; H = []
        for i in range(7):
            for q in (-0.72, 0.72):
                u = first + pitch * (i - 0.5) + q
                if u - 0.5 > U + 0.1: a = (s * u - s * U) if s > 0 else (s * u + 38.2); H.append((a - 0.5, a + 0.5, 1.45, 4.25))
        pierced(m, g, 0, L, 1.25, f2, H, B, 0, 0.2); [window(m, g, *h, G, FR, 2, 3, -0.18) for h in H]; wall(m, g, 0, L, z0, 1.25, PL, 0.06); band(m, g, 0, L, 1.25, 1.42, PL, 0.12, ends=False)
        c = [(s * 38.2, -25.4), (s * 39.9, -23.9)]; c = c if s > 0 else c[::-1]; q4 = P.ring(c); m.quad(B, (*q4[0], z0), (*q4[1], z0), (*q4[1], f2), (*q4[0], f2))
        wall(far, F(U, 39.5, -25.4), 0, 39.5 - U, z0, f2, B); e = (P.right if s > 0 else P.left)(s * 39.5, -25.4, -23.8); wall(far, e, 0, e.L, z0, f2, B); [wall(far, F(U, 39.5, -25.4), a, a + 2.4, 1.45, 4.25, '#5b534b', 0.08) for a in (((s * (first + pitch * (i - 0.5)) - s * U) if s > 0 else (s * (first + pitch * (i - 0.5)) + 39.5)) - 1.2 for i in range(1, 7))]
        # the plain end of the wing with one window to a floor
        wall(far, F(39.3, 40.1, -23.88), 0, 0.8, z0, ze, B)
        g = F(39.9, 43.3, -23.9); H = [(1.2, 2.2, a, b) for a, b in ((1.45, 4.25), (6.35, 8.75), (10.4, 12.8))]; pierced(m, g, 0, g.L, 1.25, ze, H, B, 0, 0.2); wall(m, g, 0, g.L, z0, 1.25, PL, 0.06); [window(m, g, *h, G, FR, 2, 2, -0.18) for h in H]; band(m, g, 0, g.L, ze - 0.3, ze, TR, 0.08); wall(far, g, 0, g.L, z0, ze, B)
        g = (P.left if s > 0 else P.right)(s * 39.9, -24.0, Vw); wall(m, g, 0, g.L, f2, sf, B)
        # clipped cypresses in front of the wing, the clipped pine beside the porch
        for u in (17.0, 20.0, 23.0, 31.5): x, y = P.at(s * u, -28.6); shrub(m, x, y, k.ground(x, y) - 0.1, 1.15, 4.1, k.v('colours.hedge')); shrub(far, x, y, k.ground(x, y) - 0.1, 1.15, 4.1, k.v('colours.hedge'), 3)
        x, y = P.at(s * 10.2, -36.5); g_ = k.ground(x, y); m.cyl('#5d5146', x, y, g_ - 0.1, 0.16, 4.6, 5, 0.09, cap=False); m.cyl(k.v('colours.hedge'), x, y, g_ - 0.1, 2.2, 0.75, 10)
        for du, dv, z, r in ((0, 0, 4.2, 1.35), (1.1, 0.3, 3.4, 0.95), (-1.1, -0.3, 3.1, 1.0), (0.5, -0.9, 2.7, 0.85), (-0.6, 0.8, 2.4, 0.9), (1.5, 0.1, 2.0, 0.85)): x1, y1 = P.at(s * 10.2 + du, -36.5 + dv); blob(m, x1, y1, g_ + z, r, 0.95, '#5c7a38')

    # ---------- the other sides: three storeys (four at the back), windows in pairs
    n = len(o)
    for i in range(n):
        a, b = P.lo(o[i]), P.lo(o[(i + 1) % n]); u, v = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; fr = k.edge(i); L = fr.L
        if v < -23.9 + 0.3 and abs(v) > 23.6 or (abs(u) < 45 and v < -23.6): continue  # the front, done above
        rear = abs(u) < 27.6 and v > 15; low = v > 28.3 and abs(u) < 6 or (v > 28.0 and abs(u) < 5.9 and L < 7); h = 4.6 if low else zr if rear else ze
        wall(m, fr, 0, L, z0, 1.25, PL, 0.05); wall(m, fr, 0, L, 1.25, h - 0.3, B); band(m, fr, 0, L, h - 0.3, h, TR, 0.08, ends=False); wall(far, fr, 0, L, z0, h, B) if L > 1.5 else None
        if low: L > 5 and wall(m, fr, 1.5, L - 1.5, 0.2, 3.6, G, 0.07); continue
        if L < 2: continue
        rows = [(1.45, 4.1), (6.2, 8.6), (10.3, 12.6)] + [(14.6, 16.9)] * rear; nb = max(1, round(L / 4.3)); w = L / nb; cols = [w * (j + 0.5) + q for j in range(nb) for q in ((-0.85, 0.85) if w > 3.2 else (0,))]
        panes(m, fr, [(c - 0.5, c + 0.5, *r) for r in rows for c in cols], G, FR, 2, 2, 0.06)
        if L > 6: [wall(far, fr, 0.8, L - 0.8, r[0], r[1], '#756a5c', 0.06) for r in rows]
    for hole in o.holes: [m.quad(B, (*b, z0), (*a, z0), (*a, ze), (*b, ze)) for a, b in zip(hole, hole[1:] + hole[:1])]  # courtyards: not seen from any road
    m.polygon(FL, P.ring([(-43.3, -23.8), (43.1, -23.7), (43.1, -19.7), (44.8, -19.7), (44.8, 24.3), (43.0, 24.3), (43.0, 27.3), (33.8, 27.3), (33.8, 26.6), (-34.2, 26.6), (-34.2, 27.2), (-43.3, 27.2), (-43.3, 24.1), (-44.9, 24.1), (-44.9, -19.4), (-43.3, -19.4)]), ze - 0.25, o.holes); w = P.back(-5.8, 5.5, 28.15); far.polygon(FL, P.rect(-44.8, 44.8, -24.0, 26.7), ze - 0.25); far.polygon(FL, P.rect(-5.8, 5.5, 28.1, 34.2), 4.5); m.polygon(FL, P.rect(-5.8, 5.5, 28.2, 34.2), 4.55); [wall(q, w, 0, w.L, 4.5, zr - 0.3, B) for q in (m, far)]; band(m, w, 0, w.L, zr - 0.3, zr, TR, 0.08, ends=False); panes(m, w, [(c - 0.5, c + 0.5, *r) for r in ((6.2, 8.6), (10.3, 12.6), (14.6, 16.9)) for c in (1.6, 3.6, 5.65, 7.7, 9.7)], G, FR, 2, 2, 0.06)
    for q in (m, far): q.prism(B, P.rect(-27.3, 26.9, 15.5, 26.75), ze - 0.3, zr - 0.02, top=FL); [q.prism(B, P.rect(u - 7.4, u + 7.4, -3.1, 2.6), ze - 0.3, 18.3, top=FL) for u in (-35.6, 35.5)]; q.prism(B, P.rect(-10.4, 10.0, -4.3, 15.6), ze - 0.3, 16.9, top=FL); q.prism(B, P.rect(-13.9, 13.9, Vw + 0.02, -4.2), ze - 1.8, zs, top=FL)
    for f in (P.front(-13.9, 13.9, Vw + 0.02), P.left(-13.9, Vw + 0.02, -4.2), P.right(13.9, Vw + 0.02, -4.2)): band(m, f, 0, f.L, zs - 0.25, zs, TR, 0.08)

    # ---------- the middle: towers without windows but one to a floor, a deep recess between them
    ui = k.v('recess_half'); vr = V + 1.6
    for s in (-1, 1):
        a, b = sorted((s * ui, s * U)); f = P.front(a, b, V); L = f.L; c = L / 2; H = [(c - 0.5, c + 0.5, 6.95, 9.2), (c - 0.5, c + 0.5, 10.8, 13.2)]
        pierced(m, f, 0, L, zb, 15.7, H, B, 0, 0.22); arch_wall(m, f, 0, L, 15.7, zp - 0.25, c - 0.5, c + 0.5, 17.8, 0.5, B, 0, 0.22, seg=6); arch_pane(m, f, c - 0.5, c + 0.5, 15.7, 17.8, 0.5, G, -0.2, 6)
        for h in H + [(c - 0.5, c + 0.5, 15.7, 18.0)]: window(m, f, *h, G, '#d8d5cb', 2, 3, -0.18) if h[2] < 15 else [wall(m, f, c - 0.5, c + 0.5, z, z + 0.07, FR, -0.15) for z in (16.6, 17.4)]; band(m, f, h[0] - 0.08, h[1] + 0.08, h[2] - 0.16, h[2], TR, 0.1)
        w1 = (c - 0.5, c + 0.5, 1.6, 4.4); pierced(m, f, 0, L, z0, zb, [w1], PO, 0.06, 0.25); window(m, f, *w1, G, FR, 2, 3, -0.15); band(m, f, 0, L, zp - 0.25, zp, TR, 0.08)
        g = (P.left if s < 0 else P.right)(s * U, V, -15.7); wall(m, g, 0, g.L, z0, zb, PO, 0.06); wall(m, g, 0, g.L, zb, zp - 0.25, B); band(m, g, 0, g.L, zp - 0.25, zp, TR, 0.08); u = g.uv(*P.at(s * U, -24.7))[0]; arch_pane(m, g, u - 0.5, u + 0.5, 15.7, 17.8, 0.5, G, 0.06, 6)
        g = (P.right if s < 0 else P.left)(s * ui, V, vr); wall(m, g, 0, g.L, 6.0, zp, B); m.polygon(FL, P.rect(a, b, V, -15.7), zp - 0.02)
        g = (P.right if s < 0 else P.left)(s * ui, vr, -15.7); wall(m, g, 0, g.L, zc - 0.3, zp, B)
        far.prism(B, P.rect(a, b, V, -15.7), z0, zp, top=FL); [wall(far, f, c - 0.5, c + 0.5, *z, '#4b453f', 0.06) for z in ((6.95, 9.2), (10.8, 13.2), (15.7, 18.2))]
    m.polygon(FL, P.rect(-ui, ui, V + 0.4, -15.7), zc - 0.3); bk = P.back(-U, U, -15.7); wall(m, bk, 0, bk.L, zs - 0.5, zc, B); [wall(m, bk, a, a + U - ui, zc, zp, B) for a in (0, U + ui)]
    f = P.front(-ui, ui, vr); M = ui; dk = '#3a3029'
    wall(m, f, 0, f.L, 6.0, 14.3, GW)
    for u in (-3.15, 0, 3.15): window(m, f, M + u - 0.95, M + u + 0.95, 10.55, 13.3, G, dk, 2, 3, 0.08, 0.14); wall(m, f, M + u - 1.0, M + u + 1.0, 8.95, 10.45, k.v('colours.relief'), 0.09); block(m, f, M + u - 1.05, M + u + 1.05, 10.4, 10.55, TR, 0.2)
    for u in (-1.75, 1.75):  # the two brick posts with white heads
        p = P.front(u - 0.48, u + 0.48, V - 0.1); block(m, p, 0, 0.96, 6.0, 13.1, B, 0, -1.0, faces='flr'); block(m, p, -0.05, 1.01, 13.1, 14.2, k.v('colours.capital'), 0.06, -1.1, faces='flr')
        with m.fine(): [wall(m, p, 0, 0.96, 6.7 + 0.42 * i, 6.76 + 0.42 * i, '#6e604f', 0.05) for i in range(15)]
    p = P.front(-5.4, 5.4, V); block(m, p, 0, p.L, 14.2, 16.0, PT, 0.55, -1.6)  # the ribbed plate between the third and the fourth floor
    with m.fine(): [wall(m, p, 0, p.L, 14.4 + 0.27 * i, 14.47 + 0.27 * i, '#7d7263', 0.6) for i in range(6)]
    g = P.front(-ui, ui, V + 0.7); H = [(M + u - 1.12, M + u + 1.12, 16.2, 18.75) for u in (-3.05, 0, 3.05)]; pierced(m, g, 0, g.L, 16.0, 19.35, H, B, 0, 0.25); [window(m, g, *h, '#6f7577', dk, 4, 3, -0.2, 0.12) for h in H]
    for u in (-1.52, 1.52): block(m, g, M + u - 0.38, M + u + 0.38, 16.0, 19.2, B, 0.3, faces='flr')
    block(m, g, -0.3, g.L + 0.3, 19.3, 19.55, '#6b6156', 1.05); wall(m, g, 0, g.L, 19.55, zc - 0.2, B, 0.3); block(m, g, 0, g.L, zc - 0.2, zc, TR, 0.38, -0.2, faces='f+-')
    far.prism(B, P.rect(-ui, ui, V + 0.5, -15.7), z0, zc, top=FL); q = P.front(-ui, ui, V + 0.4); wall(far, q, 0, q.L, 8.9, 14.2, '#5b534b'); wall(far, q, 0, q.L, 16.2, 18.7, '#6a6761'); wall(far, P.front(-5.4, 5.4, V - 0.5), 0, 10.8, 14.2, 16.0, PT); [wall(far, P.front(u - 0.48, u + 0.48, V - 0.1), 0, 0.96, 6.6, 14.2, B) for u in (-1.75, 1.75)]
    x, y = P.at(0, -20.5); m.cyl('#b9b8b2', x, y, zc - 0.4, 0.07, k.v('flagpole') - zc + 0.4, 6, 0.04)

    # ---------- the porch of granite: three openings, piers at the corners standing a little higher
    zt, zo, zf = k.v('porch.top'), k.v('porch.opening_top'), k.v('porch.floor'); vf, hw = -37.3, 6.45; dk = '#2b2624'
    for s in (-1, 1):
        for v0, v1, u0, u1, h in ((vf, -35.9, 4.75, hw, zt + 0.3), (-30.9, -29.5, 4.75, hw, zt + 0.15)): a, b = sorted((s * u0, s * u1)); m.prism(PO, P.rect(a, b, v0, v1), z0, h, top=PO)
        m.prism(PO, P.rect(s * 1.78 - 0.49, s * 1.78 + 0.49, vf + 0.12, vf + 1.2), zf, zo + 0.1)
        g = (P.left if s < 0 else P.right)(s * 5.6, vf + 1.4, V); L = g.L; wall(m, g, 0, L, zo, zt, PO); h = (P.right if s < 0 else P.left)(s * 4.75, vf + 1.4, V); wall(m, h, 0, L, zo, zt - 0.4, PO)
        a, b = sorted((s * 4.75, s * 5.6)); m.polygon(PO, P.rect(a, b, vf + 1.4, V), zo, up=False); m.prism(PO, P.rect(a, b, -28.1, V), zf, zo)
        x, y = P.at(s * 5.2, -31); blob(m, x, y, zt - 0.1, 0.8, 0.9)
    f = P.front(-4.75, 4.75, vf + 0.12); block(m, f, 0, f.L, zo, zt, PO, 0, -1.0, faces='f+-b'); band(m, f, 0, f.L, zt - 0.22, zt, PO, 0.08, ends=False)
    with m.fine(): [wall(m, f, 0, f.L, z, z + 0.05, '#6d514a', 0.05) for z in (zo + 0.55, zo + 1.2)]; [wall(m, P.front(*sorted((s * 4.75, s * hw)), vf), 0, 1.7, 0.95 + 0.62 * i, 1.0 + 0.62 * i, '#6d514a', 0.05) for s in (-1, 1) for i in range(9)]
    m.polygon('#857d76', P.rect(-5.6, 5.6, vf + 1.0, V), zt - 0.35); m.polygon('#6b625c', P.rect(-4.75, 4.75, vf + 1.1, V), zo + 0.35, up=False); m.prism('#8a675d', P.rect(-hw, hw, vf, V), z0, zf, top='#8a675d')
    g = P.front(-4.75, 4.75, V); wall(m, g, 0, g.L, zf, zo + 0.4, PO, 0.08); [wall(m, g, 4.75 + u - 1.15, 4.75 + u + 1.15, zf, zf + 3.7, dk, 0.14) for u in (-3.15, 0, 3.15)]
    t = f.sub(0, None, 0.0); k.text('行政院', t, 4.75, zo + 0.86, 0.78, k.v('colours.letters'), 0.07, 1.5); k.text('EXECUTIVE YUAN', t, 4.75, zo + 0.42, 0.4, k.v('colours.letters'), 0.07, -0.12)
    f = P.front(-5.6, 5.6, vf); gz = min(k.ground(*P.at(u, vf - 1.6)) for u in (-5, 0, 5)); ns = max(2, round((zf - gz) / 0.14)); steps(m, f, 0, f.L, ns, (zf - gz) / ns, 0.36, '#8a675d', 0, gz)
    for s in (-1, 1): a, b = sorted((s * 5.7, s * 7.9)); m.prism(PO, P.rect(a, b, vf - 1.5, vf), z0, zf + 0.1, top=PO)
    far.prism(PO, P.rect(-hw, hw, vf + 0.1, V), zo, zt, top=FL, under='#5b4b45'); far.prism('#3a322e', P.rect(-4.7, 4.7, vf + 2.5, V), z0, zo); [far.prism(PO, P.rect(u - w, u + w, vf + 0.1, vf + 1.4), z0, zo) for u, w in ((-5.6, 0.85), (-1.78, 0.49), (1.78, 0.49), (5.6, 0.85))]
