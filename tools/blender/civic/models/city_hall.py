"""臺北市政府: two crossed bars seen as a comb of beige precast walls, blank at every end, and a low block of brown granite with the big doorway between them.
Plan in local coordinates e, n (east, north of the centre, turned by the axis) read off the building parts of OpenStreetMap. Banners, the clock and the lions are left out."""
import math
from ..core import Frame, block, ccw, grow, pierced, wall
from ..parts_office import mix, relief, relief_far

def build(k, rec, o):
    X, Y, deg = k.v('axis'); co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg)); at = lambda e, n: (X + e * co - n * si, Y + e * si + n * co); R = lambda a, b: Frame(at(*a), at(*b)); ring = lambda q: [at(*p) for p in q]
    C, J, BR, BD, G, BA, RF, GR, HG, BL = (k.v('colours.' + c) for c in ('panel', 'joint', 'brown', 'brown_dark', 'glass', 'bar', 'roof', 'green_roof', 'hedge', 'blind')); m, far = k.near, k.far
    H, HE, HC = k.v('wing_height'), k.v('end_height'), k.v('core_height'); rp, tb, P = k.v('row_pitch'), k.v('top_band'), k.v('pitch'); ww, wh = k.v('window'); sw, sh = k.v('slit'); z0 = k.foot; TH = k.v('terraces')

    def joints(fr, u0, u1, lo, hi, across=True, step=2.65):
        """the joints of the panels: thin dark lines, left out on phones"""
        with m.fine():
            n = max(1, round((u1 - u0) / step)); [wall(m, fr, u0 + (u1 - u0) * i / n - 0.05, u0 + (u1 - u0) * i / n + 0.05, lo, hi, J, 0.05) for i in range(1, n)]
            if across:
                z = H - tb + rp * 1.55
                while z > lo + 1: z < hi - 0.5 and wall(m, fr, u0, u1, z - 0.05, z + 0.05, J, 0.06); z -= rp
    def slits(fr, us, rows, v=0.06):
        for u in us:
            for r in range(rows): z = H - tb - rp * r; wall(m, fr, u - sw / 2, u + sw / 2, z - sh / 2, z + sh / 2, G, v)
            wall(far, fr, u - sw / 2, u + sw / 2, H - tb - rp * (rows - 1) - 1, H - tb + 1, mix(G, C, 0.5), 0.05)
    def blank(fr, top, us=(), rows=9, base=None):
        lo = base or z0; wall(m, fr, 0, fr.L, lo, top, C); wall(far, fr, 0, fr.L, lo, top, C); joints(fr, 0, fr.L, max(lo, 0), top); slits(fr, us, rows)
        if base: [wall(q, fr, 0, fr.L, z0, base, BR) for q in (m, far)]
    def grid(fr, bays, corner, rows, us, base=False):
        """a wall with windows, counted from the inner corner (corner: 'l' or 'r'): half a window, bays windows, half a window, then the blank end with its slits"""
        L = fr.L; w = P * (bays + 1); a, b = (0, w) if corner == 'l' else (L - w, L); lo = H - tb - rp * (rows - 0.5); hi = H - tb + rp / 2
        wall(m, fr, 0, L, hi, H, C); lo_ = lo if base else z0
        if base: wall(m, fr, 0, L, z0, lo - 0.6, BR); block(m, fr, 0, L, lo - 0.6, lo, BR, 0.35, faces='f+-'); wall(far, fr, 0, L, z0, lo, BR)
        else: wall(m, fr, a, b, z0, lo, C)
        c, d = (b, L) if corner == 'l' else (0, a); wall(m, fr, c, d, lo_, hi, C); joints(fr, c, d, lo_ + 0.1, H)
        relief(m, fr, a, b, lo, hi, rows, bays + 1, C, G, (rp - wh) / 2, (rp - wh) / 2, 0, 0.42, lead=0.0, spandrel=C)
        for i in range(bays + 1):  # piers between the windows; the half windows lie at both ends
            u = a + P * (i + 0.5); q = P - ww; block(m, fr, u - q / 2, u + q / 2, lo, hi, C, 0.06, -0.42, faces='flr')
        with m.fine():
            for i in range(bays + 1): u = a + P * (i + 0.5); wall(m, fr, u - 0.06, u + 0.06, lo, H, J, 0.09)
            for r in range(rows): z = H - tb - rp * r - wh / 2; wall(m, fr, a, b, z + 0.85, z + 0.95, BA, -0.36)
            for i in range(bays): u = a + P * (i + 1); wall(m, fr, u - 0.05, u + 0.05, lo + 0.8, hi - 0.8, BA, -0.35)
            for i in range(bays):  # blinds, some drawn further than others
                for r in range(rows): u = a + P * (i + 1); z = H - tb - rp * r + wh / 2; wall(m, fr, u - ww / 2, u + ww / 2, z - (0.5, 0.9, 1.4, 0.5, 1.9)[k.pick(5, f'{fr.a[0]:.0f}{fr.a[1]:.0f}{i}/{r}')], z, BL, -0.38)
        slits(fr, us, rows)
        wall(far, fr, 0, L, lo_, H, C)
        for r in range(rows): z = H - tb - rp * r; wall(far, fr, a, b, z - wh / 2, z + wh / 2, mix(G, C, 0.32), 0.05)
    def centre(fr, rows, base):
        """the wall set back between the arms: a row of fine slits under the roof, windows, a ledge, more windows"""
        L = fr.L; bays = 12; a = (L - P * 13) / 2; lo = H - tb - rp * (rows - 0.5); hi = H - tb + rp / 2
        wall(m, fr, 0, L, hi, H, C); wall(m, fr, 0, L, z0, lo, BR if base else C); relief(m, fr, 0, L, lo, hi, rows, 1, C, G, (rp - wh) / 2, (rp - wh) / 2, 0, 0.42, lead=a)
        for i in range(bays + 1): u = a + P * (i + 0.5); q = P - ww; block(m, fr, u - q / 2, u + q / 2, lo, hi, C, 0.06, -0.42, faces='flr')
        block(m, fr, 0, L, hi - rp - 0.25, hi - rp + 0.2, C, 0.6, faces='f+-')
        with m.fine():
            for i in range(bays + 1): u = a + P * (i + 0.5); wall(m, fr, u - 0.06, u + 0.06, hi, H, J, 0.05)
            for i in range(bays * 5): u = a + P * 0.75 + (P * 12.0) * i / (bays * 5); wall(m, fr, u - 0.14, u + 0.14, hi + 1.5, hi + 3.6, G, 0.05)
        wall(far, fr, 0, L, z0, H, C); wall(far, fr, a, L - a, hi + 1.5, hi + 3.6, mix(G, C, 0.6), 0.05)
        for r in range(rows): z = H - tb - rp * r; wall(far, fr, a, L - a, z - wh / 2, z + wh / 2, mix(G, C, 0.32), 0.05)

    # ---------- the outer walls, once round, south-west arm first. rw, re: rows of windows to the west and the east
    rw, re, bw, ba = k.v('rows_west'), k.v('rows_east'), k.v('bays_wing'), k.v('bays_arm'); low = H - tb - rp * (rw - 0.5)
    for s in (1, -1):  # s 1: the southern half; -1: the northern one, mirrored
        def F(a, b): a, b = (a[0], a[1] * s), (b[0], b[1] * s); return R(a, b) if s == 1 else R(b, a)
        cn = (lambda c: c) if s == 1 else (lambda c: 'l' if c == 'r' else 'r'); U = (lambda fr, us: us) if s == 1 else (lambda fr, us: [fr.L - u for u in us]); two = lambda fr: [fr.L / 2 - 0.9, fr.L / 2 + 0.9]
        blank(F((-50.4, -24.6), (-50.4, -40.4)), HE, rows=rw); f = F((-50.4, -40.4), (-43.0, -40.4)); blank(f, HE, two(f), rw); blank(F((-43.0, -40.4), (-43.0, -47.4)), H, rows=rw)
        f = F((-43.0, -47.4), (0.0, -47.4)); grid(f, ba, cn('r'), rw, U(f, [5.6]), True)
        f = F((0.0, -47.4), (0.0, -106.6)); grid(f, bw, cn('l'), rw, U(f, [52.6]), True); f = F((0.0, -106.6), (7.2, -106.6)); blank(f, H, rows=rw); f = F((7.2, -106.6), (7.2, -113.7)); blank(f, H, two(f), rw)
        blank(F((7.2, -113.7), (23.8, -113.7)), H); f = F((23.8, -113.7), (23.8, -47.4)); grid(f, bw, cn('r'), re, U(f, [1.7, 7.7, 15.7]))
        f = F((23.8, -47.4), (67.0, -47.4)); grid(f, ba, cn('l'), re, U(f, [37.2])); blank(F((67.0, -47.4), (67.0, -40.3)), H); f = F((67.0, -40.3), (74.2, -40.3)); blank(f, HE, two(f)); blank(F((74.2, -40.3), (74.2, -24.6)), HE)
        f = F((74.2, -24.6), (25.9, -24.6)); grid(f, ba, cn('r'), re, U(f, [2.0, 5.8, 11.6])); f = F((-2.1, -24.6), (-50.4, -24.6)); grid(f, ba, cn('l'), rw, U(f, [36.6, 42.4, 46.2]))
        # roofs, the raised blank ends, the cores
        q = lambda r: ccw(ring([(e, n * s) for e, n in r]))
        for e0, e1, n1 in ((-50.4, -34.6, -40.4), (58.2, 74.2, -40.3)):
            b = [(e0, n1), (e1, n1), (e1, -24.6), (e0, -24.6)]; x = -43.0 if e0 < 0 else 67.0
            for t in (m, far):  # the street side goes up in one piece; only the sides over the roofs are added here
                t.polygon(RF, q(b), HE)
                for p0, p1 in ((((x, n1), (e1, n1)) if e0 < 0 else ((e0, n1), (x, n1))), ((e1, -24.6), (e0, -24.6)), (((e1, n1), (e1, -24.6)) if e0 < 0 else ((e0, -24.6), (e0, n1)))): g = F(p0, p1); wall(t, g, 0, g.L, H, HE, C)
        roof = [(-43.0, -47.4), (0, -47.4), (0, -106.6), (7.2, -106.6), (7.2, -113.7), (23.8, -113.7), (23.8, -47.4), (67.0, -47.4), (67.0, -40.3), (74.2, -40.3), (74.2, -24.6), (25.9, -24.6), (25.9, 0), (-2.1, 0), (-2.1, -24.6), (-50.4, -24.6), (-50.4, -40.4), (-43.0, -40.4)]; roof = ccw([(e, n * s) for e, n in roof])
        for t in (m, far): t.polygon(RF, ring(roof), H - 0.25)
        for t, inset in ((m, 0.0), (far, 0.3)):
            t.prism(C, q([(0.6 + inset, -47.0), (23.3 - inset, -47.0), (23.3 - inset, -25.0), (0.6 + inset, -25.0)]), H - 0.3, HC - 3.0, top=RF); t.prism(C, q([(5.0, -42.0), (18.5, -42.0), (18.5, -30.0), (5.0, -30.0)]), HC - 3.0, HC, top=RF); t.prism(C, q([(5.6, -91.9), (18.2, -91.9), (18.2, -62.4), (5.6, -62.4)]), H - 0.3, H + 2.6, top=RF)
        # low terraces of brown granite on the west side, green roofs; the portals in the corners of the arms; the canopies at both ends
        T = [([(-28.7, -47.4), (-28.6, -99.2), (-28.2, -106.6), (0.2, -106.6), (0.0, -47.4)], TH[0], BR, GR), ([(-35.9, -47.4), (-35.8, -99.2), (-28.6, -99.2), (-28.7, -47.4)], TH[1], BR, GR), ([(-43.0, -47.4), (-42.9, -99.2), (-35.8, -99.2), (-35.9, -47.4)], TH[2], BR, GR), ([(-50.3, -106.7), (-28.2, -106.6), (-28.2, -99.2), (-42.9, -99.2), (-42.9, -91.1), (-50.3, -91.2)], TH[3], BR, RF),
             ([(-53.3, -47.4), (-43.0, -47.4), (-43.0, -40.4), (-50.4, -40.4), (-50.4, -39.1), (-53.3, -39.1)], k.v('portal_height'), C, RF), ([(66.9, -47.3), (77.3, -47.3), (77.3, -39.0), (74.2, -39.0), (74.2, -40.3), (66.9, -40.3)], k.v('portal_height'), C, RF), ([(0.2, -113.8), (7.4, -113.8), (7.4, -106.6), (0.2, -106.6)], 9.4, BR, RF), ([(-13.7, -106.6), (-13.7, -110.0), (-11.1, -110.0), (-11.1, -133.6), (-1.0, -133.6), (-1.0, -110.0), (0.2, -110.0), (0.2, -106.6)], TH[2], BR, RF)]
        for pts, h, c, r in T:
            b = q(pts); m.prism(c, b, z0, h, top=r); far.prism(c, b, z0, h - 0.1, top=r)
            if c == BR:  # rows of plain openings on the walls towards the street
                for i, (p, r_) in enumerate(zip(b, b[1:] + b[:1])):
                    fr = Frame(p, r_)
                    if fr.L < 14 or fr.n[0] > 0.5: continue
                    n = int(fr.L / 4.4)
                    for j in range(max(1, int(h / 4.3))):
                        for i_ in range(n): u = fr.L * (i_ + 0.5) / n; wall(m, fr, u - 1.4, u + 1.4, 4.2 * j + 1.4, 4.2 * j + 3.4, '#413a3c', 0.05)
            else: f = F(*((pts[0], pts[1]) if pts[0][0] < 0 else (pts[0], pts[1]))); wall(m, f, 2.0, f.L - 2.0, 0.2, 5.2, BD, 0.06); f = F(pts[-1], pts[0]) if pts[0][0] < 0 else F(pts[1], pts[2]); wall(m, f, 1.6, f.L - 1.6, 0.2, 5.2, BD, 0.06); wall(far, f, 1.6, f.L - 1.6, 0.2, 5.2, BD, 0.05)
    centre(R((-2.1, 24.6), (-2.1, -24.6)), 5, True); centre(R((25.9, -24.6), (25.9, 24.6)), 6, False)

    # ---------- the brown block in front: a doorway 26 m wide with two round columns, the name over it, junipers along the roof edge
    E = k.v('entrance_height'); dw, dh = k.v('door.width'), k.v('door.height'); f = R((-67.7, 18.4), (-67.7, -18.6)); L = f.L; M = L / 2; a, b = M - dw / 2, M + dw / 2; dep = 9.0
    pierced(m, f, 0, L, z0, E, [(a, b, z0, dh)], BR, 0, dep, BD); f2 = f.sub(a, b, -dep); wall(m, f2, 0, dw, z0, dh, '#3a3133'); relief(m, f2, 2.0, dw - 2.0, 0.2, 7.4, 1, 9, '#6b4a34', '#8a7a5e', 0.1, 0.4, 0.18, 0.12, pv=0.1); wall(m, f2, 1.0, dw - 1.0, 8.4, 11.4, '#8f8a78', 0.1); m.quad('#a29a8c', f.at(a, 0, 0.05), f.at(b, 0, 0.05), f.at(b, -dep, 0.05), f.at(a, -dep, 0.05)); block(m, f, a - 1.4, b + 1.4, dh, dh + 0.7, BR, 0.3)
    for u in (M - k.v('door.column_at'), M + k.v('door.column_at')): x, y, _ = f.at(u, -1.6); m.cyl(BR, x, y, z0, k.v('door.column') / 2, dh - z0, 12, cap=False); far.cyl(BR, *f.at(u, -0.6)[:2], z0, 0.8, dh - z0, 4, cap=False)
    k.text('臺北市政府', f, M, 16.6, 2.1, k.v('colours.gold'), v=0.12, gap=0.75); k.text('TAIPEI CITY HALL', f, M, 14.5, 1.3, k.v('colours.steel'), v=0.12, gap=-0.12)
    wall(far, f, 0, L, z0, E, BR); wall(far, f, a, b, z0, dh, BD, 0.05); wall(far, f, M - 9, M + 9, 16.8, 18.4, mix(BR, k.v('colours.gold'), 0.45), 0.05)
    bl = [(-67.7, -18.6), (-52.7, -18.6), (-52.7, -11.2), (-38.7, -11.2), (-38.7, -18.6), (-22.4, -18.6), (-22.4, -24.6), (-2.1, -24.6), (-2.1, 24.3), (-22.4, 24.3), (-22.4, 18.4), (-38.8, 18.4), (-38.8, 11.3), (-52.8, 11.3), (-52.8, 18.4), (-67.7, 18.4)]
    for i, (p, q) in enumerate(zip(bl, bl[1:] + bl[:1])):
        if i in (7, 15): continue
        fr = R(p, q); [wall(t, fr, 0, fr.L, z0, E, BR) for t in (m, far)]; w = fr.L
        if i in (0, 14): [wall(m, fr, u - 0.45, u + 0.45, 4.4 * j + 1.6, 4.4 * j + 3.6, '#3d3638', 0.06) for j in range(1, 4) for u in (w * 0.3, w * 0.3 + 1.5, w * 0.62)]
        elif i in (4, 10, 6, 8, 2, 12): [wall(m, fr, 0.8, w - 0.8, 4.4 * j + 1.6, 4.4 * j + 3.4, '#3d3638', 0.06) for j in range(4)]
    for t in (m, far): t.polygon(GR, ring(bl), E - 0.6)
    for lo, hi in ((-18.0, -8.0), (6.6, 18.0)): fr = R((-66.6, hi), (-66.6, lo)); [block(t, fr, 0, fr.L, E - 0.6, E + 0.9, HG, 0, -1.2, faces='fblr+') for t in (m, far)]
    for i in range(18): n = (-17.5 + 1.15 * i) if i < 9 else (7.0 + 1.2 * (i - 9)); x, y = at(-67.0, n); m.lathe(HG, x, y, [(0.42, E), (0.5, E + 1.0), (0.0, E + 3.1)], 5)

    # ---------- the brown block behind, in three steps
    h1, h2, h3 = k.v('east_block')
    for (e0, e1), h, c, r in (((25.9, 54.8), h1, BR, GR), ((54.8, 66.4), h2, BR, RF), ((66.4, 73.8), h3, BR, GR)):
        b = ccw(ring([(e0, -18.5), (e1, -18.5), (e1, 18.5), (e0, 18.5)])); [t.prism(c, b, z0, h, top=r) for t in (m, far)]
    f = R((73.8, -18.5), (73.8, 18.5)); k.text('臺北市政府', f, 33.6, 14.4, 1.7, k.v('colours.gold'), v=0.12, gap=0.45, down=True); wall(m, f, 6.0, 12.0, 0.2, 4.2, BD, 0.06); block(m, f, 5.0, 13.0, 4.4, 4.8, BR, 3.0)
    with m.fine():
        for z in (4.4, 8.6, 12.4): wall(m, f, 0, f.L, z, z + 0.08, BD, 0.05)
