"""總統府: the pattern for the other models. Plan from OpenStreetMap, heights and bays read from photos (data/civic/own/zongtongfu.json).
Local plan coordinates: u north along the front, v east towards 重慶南路, origin and angle in "axis". Emblems, posts and lamps are left out."""
import math
from ..core import (Frame, arch, arch_pane, arch_ring, arch_wall, balustrade, band, block, ccw, convex, centre, column, cornice, courses, disc, grow, parapet, pediment, pierced, ring_band, steps, wall, window)
from ..roofs import dome, hip_roof, mansard, pyramid, ventilator

# the walls round the building, corner to corner, in local coordinates (snapped to the nearest corner of the OSM outline), and what each one is
W = [(-47.1, 37.9, 'wing'), (-10.7, 38.2, 'ret'), (-10.8, 41.9, 'centre'), (14.8, 42.1, 'ret'), (14.8, 38.4, 'wing'), (51.3, 38.7, 'ret'), (51.3, 42.0, 'pavilion'), (62.5, 42.3, 'ret'), (62.6, 36.9, 'outer1'), (66.6, 37.0, 'outer2'), (66.9, 26.6, 'ret'),
     (62.8, 26.5, 'long'), (64.3, -24.5, 'ret'), (68.3, -24.4, 'outer2'), (68.7, -35.3, 'outer1'), (63.2, -35.5, 'ret'), (63.3, -39.7, 'pavilion'), (52.3, -40.2, 'ret'), (52.2, -35.9, 'long'), (16.1, -36.7, 'ret'), (16.2, -39.3, 'westend'), (10.3, -39.5, 'ret'),
     (10.3, -37.8, 'west'), (-4.0, -38.2, 'ret'), (-4.0, -39.9, 'westend'), (-9.8, -40.0, 'ret'), (-9.9, -37.4, 'long'), (-46.7, -38.2, 'ret'), (-46.7, -42.7, 'pavilion'), (-57.6, -43.0, 'ret'), (-57.7, -38.4, 'outer1'), (-63.1, -38.5, 'outer2'), (-63.2, -28.4, 'ret'),
     (-61.3, -28.4, 'long'), (-61.8, 24.6, 'ret'), (-63.7, 24.7, 'outer2'), (-63.7, 36.4, 'outer1'), (-58.4, 36.5, 'ret'), (-58.4, 41.5, 'pavilion'), (-47.2, 41.6, 'ret')]

def build(k, rec, o):
    B, T, P, G, FR, RF = (k.v('colours.' + c) for c in ('brick', 'trim', 'plaster', 'glass', 'frame', 'roof')); PO, TR, ST, CO, FL = (k.v('colours.' + c) for c in ('portico', 'tower_roof', 'steps', 'court', 'flat_roof'))
    z1, z3, z4, z5, ze, zr = (k.v(p) for p in ('levels.base', 'levels.floor3', 'levels.floor4', 'levels.balcony5', 'eave', 'ridge')); zt, zc = k.v('turret'), k.v('corner_parapet'); z0 = k.foot
    ax, ay, deg = k.v('axis'); co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg)); at = lambda u, v: (ax + co * u + si * v, ay + si * u - co * v); lo = lambda p: ((p[0] - ax) * co + (p[1] - ay) * si, (p[0] - ax) * si - (p[1] - ay) * co)
    snap = lambda u, v: min(o, key=lambda p: math.dist(lo(p), (u, v))); C = [snap(u, v) for u, v, _ in W]; m, far = k.near, k.far; R = lambda a, b: Frame(at(*a), at(*b))
    head = 20.4; body = z5 - 1.5  # top of the brick, under the white entablature

    # ---------- walls of brick with openings, white courses and a white head
    low = [(z1 + 0.35 + 0.85 * i, z1 + 0.75 + 0.85 * i) for i in range(5)]; high = [(13.6 + 0.8 * i, 13.95 + 0.8 * i) for i in range(4)]  # the white courses between the storeys, as counted in the photo
    def face(fr, cols, w=1.35, top=ze, flat=False, turn=(0, 0)):
        """a whole wall of the blocks and side wings; cols: middles of the window columns. flat: windows laid on the wall instead of cut into it (the long walls away from the main front)"""
        L = fr.L; H = [(u - w / 2, u + w / 2, a, b) for u in cols for a, b in ((z1 + 1.0, z1 + 3.2), (z3 + 1.1, z3 + 3.6), (z4 + 1.1, z4 + 3.4))]; A = [(u - w / 2, u + w / 2, 20.7, 22.3) for u in cols]; D = [(u - w / 2, u + w / 2, 1.3, 2.7) for u in cols]; cut = (lambda q: []) if flat else (lambda q: q); pv = 0.07 if flat else -0.22
        pierced(m, fr, -0.12 * turn[0], L + 0.12 * turn[1], z0, z1, cut(D), T, 0.12, 0.3); band(m, fr, 0, L, z1 - 0.35, z1, T, 0.3, False, turn); pierced(m, fr, 0, L, z1, body, cut(H), B, 0, 0.22, T); courses(m, fr, 0, L, low + high, cut(H), T, turn=turn)
        wall(m, fr, -0.05 * turn[0], L + 0.05 * turn[1], body, z5 + 0.6, T, 0.05); cornice(m, fr, 0, L, z5 + 0.6, T, ((0.25, 0.25), (0.5, 0.3)), False, turn); pierced(m, fr, 0, L, z5 + 1.15, top, cut(A), B, 0, 0.2, T); band(m, fr, 0, L, top - 0.5, top, T, 0.12, False, turn)
        for h in H + A: window(m, fr, *h, G, FR, nu=2, nz=2 if flat else 3, v=pv)
        for h in D: wall(m, fr, *h, G, pv + 0.1 if flat else -0.15)
        for h in H: wall(m, fr, h[0] - 0.15, h[1] + 0.15, h[2] - 0.5, h[2], T, 0.06); wall(m, fr, h[0] - 0.2, h[1] + 0.2, h[3], h[3] + 0.4, T, 0.06)
    def ret(fr, top, turn=(0, 0)): wall(m, fr, -0.12 * turn[0], fr.L + 0.12 * turn[1], z0, z1, T, 0.12); wall(m, fr, 0, fr.L, z1, body, B); courses(m, fr, 0, fr.L, low + high, [], T, turn=turn); wall(m, fr, -0.05 * turn[0], fr.L + 0.05 * turn[1], body, z5 + 1.15, T, 0.05); wall(m, fr, 0, fr.L, z5 + 1.15, top, B); band(m, fr, 0, fr.L, top - 0.5, top, T, 0.12, False, turn); cornice(m, fr, 0, fr.L, z5 + 0.6, T, ((0.25, 0.25), (0.5, 0.3)), False, turn)

    # ---------- a wing towards the road: seven bays of verandas, three storeys deep in shade, the fifth storey set back
    def wing(fr):
        n = k.v('bays'); w = fr.L / n; dv = k.v('veranda_depth'); sb = k.v('attic_setback'); ow = 3.2; P_ = fr.at
        for i in range(n):  # the basement: small arched windows
            u = w * i; c = u + w / 2; arch_wall(m, fr, u, u + w, 1.1, z1 - 0.35, c - 1.1, c + 1.1, 2.0, 0.5, T, 0.12, 0.35, seg=3); arch_pane(m, fr, c - 1.1, c + 1.1, 1.1, 2.0, 0.5, G, -0.2, 3)
        wall(m, fr, 0, fr.L, z0, 1.1, T, 0.12); band(m, fr, 0, fr.L, z1 - 0.35, z1, T, 0.35, ends=False)
        for a, b in ((z1, z3 - 0.3), (z3 + 0.2, z4 - 0.4), (z4 + 0.2, z5 - 1.2)):  # the wall behind the verandas, two windows to a bay
            wall(m, fr, 0, fr.L, a, b, P, -dv)
            for i in range(n):
                for q in (-0.95, 0.95): c = w * (i + 0.5) + q; window(m, fr, c - 0.5, c + 0.5, a + 0.1 if a == z1 else a + 0.5, a + 2.75, G, FR, 2, 2, -dv + 0.04)
        for z in (z1, z3 + 0.2, z4 + 0.2): m.quad(P, P_(0, 0, z), P_(fr.L, 0, z), P_(fr.L, -dv, z), P_(0, -dv, z))
        for z in (z3 - 0.3, z4 - 0.4, z5 - 1.2): m.quad(P, P_(0, -dv, z), P_(fr.L, -dv, z), P_(fr.L, 0, z), P_(0, 0, z))
        for i in range(n + 1):  # brick piers with a groove down the middle, white heads
            c = w * i; a, b = max(0, c - (w - ow) / 2), min(fr.L, c + (w - ow) / 2)
            wall(m, fr, a, b, z1, z4 - 1.3, B)
            for p, q in ((a, c - 0.12), (c + 0.12, b)):
                if q - p > 0.2: block(m, fr, p, q, z1, z4 - 1.3, B, 0.25, faces='flr')
            block(m, fr, a, b, z1, z1 + 0.35, T, 0.32, faces='f+lr')
            for u, s in ((a, 1), (b, 0)):  # the sides of the openings
                if 0.01 < u < fr.L - 0.01: q = [P_(u, 0, z1), P_(u, -0.9, z1), P_(u, -0.9, z4 - 0.4), P_(u, 0, z4 - 0.4)]; m.quad(B, *(q if not s else q[::-1]))
            for q in (c - 0.42, c + 0.42):  # the pairs of white half columns between the arches of the fourth floor
                if 0.2 < q < fr.L - 0.2: x, y, _ = P_(q, 0.12); m.lathe(T, x, y, [(0.27, z4 + 0.5), (0.24, z5 - 1.5)], 6); band(m, fr, q - 0.36, q + 0.36, z4 + 2.7, z4 + 3.1, T, 0.42, False)
            if 0 < i < n: block(m, fr, c - 0.95, c + 0.95, z4 - 0.2, z4 + 0.5, T, 0.45); block(m, fr, c - 0.45, c + 0.45, z4 - 2.2, z4 - 1.3, T, 0.3, faces='flr-')
        for i in range(n):
            u = w * i; a, b = u + (w - ow) / 2, u + (w + ow) / 2
            arch_wall(m, fr, a, b, z4 - 1.3, z4 - 0.2, a, b, z4 - 1.3, 0.5, T, 0, 0.5, seg=5)  # flat arch of the third floor
            arch_wall(m, fr, u, u + w, z4 + 0.2, z5 - 1.5, a, b, z4 + 2.65, (b - a) / 2, B, 0, 0.5, T, 7); arch_ring(m, fr, a, b, z4 + 2.65, (b - a) / 2, T, 0.42, 0.12, 7)
            block(m, fr, a, b, z3 - 0.3, z3 + 0.15, T, 0.1, -0.3, faces='f+-'); balustrade(m, fr, a, b, z3 + 0.15, 0.95, T, 0.0, 0.18, 0.6, T); balustrade(m, fr, a, b, z4 + 0.2, 0.95, T, 0.05, 0.18, 0.6)
        wall(m, fr, 0, fr.L, z4 - 1.3, z4 + 0.2, T, 0.02); band(m, fr, 0, fr.L, z4 - 0.2, z4 + 0.2, T, 0.25, ends=False)
        wall(m, fr, 0, fr.L, z5 - 1.5, z5 - 0.5, T, 0.02); cornice(m, fr, 0, fr.L, z5 - 0.5, T, ((0.3, 0.2), (0.65, 0.3)), ends=False); m.quad(FL, P_(0, 0.1, z5), P_(fr.L, 0.1, z5), P_(fr.L, -sb, z5), P_(0, -sb, z5))
        for i in range(n): balustrade(m, fr, w * i + 0.35, w * (i + 1) - 0.35, z5, 1.0, T, 0.25, 0.2, 0.6)
        for i in range(n + 1): c = min(max(w * i, 0.35), fr.L - 0.35); block(m, fr, c - 0.35, c + 0.35, z5, z5 + 1.1, T, 0.4, 0.08)
        H = [(w * (i + 0.5) + q - 0.45, w * (i + 0.5) + q + 0.45, 20.1, 21.5) for i in range(n) for q in (-0.95, 0.95)]; pierced(m, fr, 0, fr.L, z5, ze, H, B, -sb, 0.18); courses(m, fr, 0, fr.L, [(21.6, 21.9)], [], T, -sb + 0.06); band(m, fr.sub(0, None, -sb), 0, fr.L, ze - 0.55, ze - 0.1, T, 0.35, ends=False)
        for h in H: window(m, fr, *h, G, T, 2, 2, -sb - 0.16)
        # far: a brick wall with the dark verandas on it
        wall(far, fr, 0, fr.L, z0, z1, T, 0.1); wall(far, fr, 0, fr.L, z1, z4 - 1.3, B); wall(far, fr, 0, fr.L, z4 - 1.3, z5, T, 0.05); far.quad(FL, P_(0, 0.1, z5), P_(fr.L, 0.1, z5), P_(fr.L, -sb, z5), P_(0, -sb, z5)); wall(far, fr, 0, fr.L, z5, ze, B, -sb); wall(far, fr, 0, fr.L, 20.1, 21.4, '#5f3f38', -sb + 0.06); wall(far, fr, 0, fr.L, z5, z5 + 1.0, '#b9afa3', 0.2)
        for i in range(n): c = w * (i + 0.5); wall(far, fr, c - 1.6, c + 1.6, z1, z4 - 0.9, '#6f6b67', 0.1); wall(far, fr, c - 1.6, c + 1.6, z3 - 0.3, z3 + 1.1, T, 0.16); far.face('#5d5854', [fr.at(c - 1.6, 0.12, z4 + 1.1), fr.at(c + 1.6, 0.12, z4 + 1.1)] + [fr.at(a, 0.12, z) for a, z in arch(c - 1.6, c + 1.6, z4 + 2.65, 1.6, 3)[::-1]])

    def far_face(fr, cols, top):
        wall(far, fr, 0, fr.L, z0, z1, T); wall(far, fr, 0, fr.L, z1, body, B); wall(far, fr, 0, fr.L, body, z5 + 1.15, T); wall(far, fr, 0, fr.L, z5 + 1.15, top, B)
        if len(cols) > 2:  # a long wall: from so far away a row of windows is a darker strip
            for a, b in ((z1 + 1.0, z1 + 3.2), (z3 + 1.1, z3 + 3.6), (z4 + 1.1, z4 + 3.4)): wall(far, fr, 1.2, fr.L - 1.2, a, b, '#84574c', 0.05)
            return
        if fr.n[0] > -0.5: wall(far, fr, 0, fr.L, 14.3, 15.9, '#b38f80', 0.05)  # not on the west side
        for u in cols if len(cols) == 1 and fr.n[0] > -0.5 else (): wall(far, fr, u - 0.75, u + 0.75, z1 + 1.0, z4 + 3.4, '#6e5d58', 0.09)

    # ---------- the pavilions at the corners: a gable, a round porch
    def pavilion(fr, turn):
        L = fr.L; c = L / 2; zb = z5 + 0.9; big = [(c - 1.45, c + 1.45, z3 + 1.0, z3 + 3.7), (c - 1.45, c + 1.45, z4 + 1.4, z4 + 4.2)]; small = [(c + s * 3.55 - 0.32, c + s * 3.55 + 0.32, a, a + 1.25) for s in (-1, 1) for a in (z1 + 1.2, z3 + 1.6, z4 + 2.0)]; tri = (c - 1.8, c + 1.8, z1 + 0.5, z1 + 3.3); H = big + small + [tri]
        door = (c - 1.2, c + 1.2, 0.3, 3.0); pierced(m, fr, -0.12 * turn[0], L + 0.12 * turn[1], z0, z1, [door], T, 0.12, 0.4); wall(m, fr, *door, G, -0.25); band(m, fr, 0, L, z1 - 0.35, z1, T, 0.3, False, turn)
        pierced(m, fr, 0, L, z1, body, H, B, 0, 0.25, T); courses(m, fr, 0, L, low + high, H + [(c - 2.4, c + 2.4, z1, z1 + 4.4)], T, turn=turn)
        for h in big + [tri]: window(m, fr, *h, G, FR, 4, 3, -0.22)
        for h in small: window(m, fr, *h, G, FR, 2, 2, -0.22); wall(m, fr, h[0] - 0.2, h[1] + 0.2, h[3], h[3] + 0.3, T, 0.06); wall(m, fr, h[0] - 0.15, h[1] + 0.15, h[2] - 0.35, h[2], T, 0.06)
        for h in big: wall(m, fr, h[0] - 0.2, h[1] + 0.2, h[3], h[3] + 0.8, T, 0.07); wall(m, fr, h[0] - 0.1, h[1] + 0.1, h[2] - 0.75, h[2], T, 0.07)
        for q in (-1.95, -0.62, 0.62, 1.95): block(m, fr, c + q - 0.2, c + q + 0.2, z1 + 0.5, z1 + 3.3, T, 0.18, faces='flr')  # the white window front over the porch
        block(m, fr, c - 2.5, c + 2.5, z1 + 3.3, z1 + 3.8, T, 0.4); pediment(m, fr, c - 1.4, c + 1.4, z1 + 3.8, 0.9, T, 0.4, rim=0.2); wall(m, fr, c - 2.4, c + 2.4, z1, z1 + 0.5, T, 0.06)
        wall(m, fr, -0.05 * turn[0], L + 0.05 * turn[1], body, zb, T, 0.05); band(m, fr, 0, L, zb, zb + 0.35, T, 0.45, True, turn); pediment(m, fr, -0.3, L + 0.3, zb + 0.35, 3.0, T, 0.45, field=T, rim=0.45)
        arch_pane(m, fr, c - 1.35, c + 1.35, zb + 0.4, zb + 0.55, 1.35, G, 0.39, 8); arch_ring(m, fr, c - 1.35, c + 1.35, zb + 0.55, 1.35, T, 0.35, 0.42, 8); pierced(m, fr, 0, L, zb + 0.35, 24.3, [], B, -0.35); wall(m, fr, 0, L, 23.5, 24.3, T, -0.3)
        # porch: a half round of columns in pairs, a flat top
        rp, tp = k.v('corner_porch.radius') - 0.35, k.v('corner_porch.top'); x, y, _ = fr.at(c, 0.0); a0 = math.atan2(-fr.d[1], -fr.d[0]); p = lambda a, r: (x + r * math.cos(a), y + r * math.sin(a)); a0 = math.atan2(fr.n[1], fr.n[0]) - math.pi / 2
        for t in (6, 48, 62, 118, 132, 174): m.box(T, *p(a0 + math.radians(t), rp), 0, 0.85, 0.85, 0.9, a0 + math.radians(t), faces='nesw+'); m.lathe(T, *p(a0 + math.radians(t), rp), [(0.3, 0.9), (0.26, tp - 1.6)], 6)
        m.lathe(T, x, y, [(rp - 0.3, tp - 1.6), (rp + 0.35, tp - 1.6), (rp + 0.35, tp - 0.95), (rp + 0.7, tp - 0.85), (rp + 0.7, tp - 0.65), (rp + 0.2, tp - 0.6), (rp + 0.2, tp), (0.0, tp)], 10, a0, a0 + math.pi); m.face(P, [(*p(a0 + math.pi * i / 10, rp + 0.3), tp - 1.55) for i in range(11)][::-1]); m.cyl(ST, x, y, z0, rp + 0.8, 0.25 - z0, 10, a0=a0, a1=a0 + math.pi)
        far_face(fr, [c], 24.0); far.face(T, [fr.at(0, 0.2, zb), fr.at(L, 0.2, zb), fr.at(c, 0.2, zb + 3.3)]); far.lathe(('#8d877c', T, T), x, y, [(rp, z0), (rp, 3.2), (rp, tp), (0, tp)], 3 if W[i][1] > 0 else 2, a0, a0 + math.pi)

    # ---------- the middle of the front: two turrets, three tall bays, a gable with a round window
    def centre_front(fr):
        L = fr.L; c = L / 2; tw = k.v('turret_width'); back = -1.5
        for a, b in ((0, tw), (L - tw, L)):
            f = fr.sub(a, b); q = f.L / 2; H = [(q - 0.75, q + 0.75, *z) for z in ((z1 + 0.9, z1 + 3.5), (z3 + 0.9, z3 + 3.7), (z4 + 1.1, z4 + 4.0))]; A = (q - 0.75, q + 0.75, z5 + 0.6, z5 + 2.3)
            wall(m, f, 0, f.L, z0, z1, T, 0.12); band(m, f, 0, f.L, z1 - 0.35, z1, T, 0.3); pierced(m, f, 0, f.L, z1, body, H, B, 0, 0.25, T); courses(m, f, 0, f.L, low + high, H, T); wall(m, f, 0, f.L, body, z5 - 0.2, T, 0.05); wall(m, f, 0, 0.35, z1, body, T, 0.07); wall(m, f, f.L - 0.35, f.L, z1, body, T, 0.07)
            for h in H: window(m, f, *h, G, FR, 3, 4, -0.22); wall(m, f, h[0] - 0.25, h[1] + 0.25, h[3], h[3] + 0.55, T, 0.07); block(m, f, h[0] - 0.05, h[1] + 0.05, h[2] - 0.8, h[2], T, 0.12, faces='f+-lr')
            box = [f.at(0, 0), f.at(f.L, 0), f.at(f.L, -5.6), f.at(0, -5.6)]; box = [p[:2] for p in box]; F4 = [Frame(p, n) for p, n in zip(box, box[1:] + box[:1])]
            for j, g in enumerate(F4):  # the turret above the main cornice, on all four sides
                lo_ = z5 - 0.2; h = (g.L / 2 - 0.75, g.L / 2 + 0.75, A[2], A[3]); wall(m, g, 0, g.L, lo_, z5 + 0.5, T, 0.02); pierced(m, g, 0, g.L, z5 + 0.5, 22.6, [h], B, 0, 0.2, T); window(m, g, *h, G, FR, 2, 2, -0.18); courses(m, g, 0, g.L, [(z5 + 1.9, z5 + 2.3)], [h], T); wall(m, g, h[0] - 0.3, h[1] + 0.3, h[3], h[3] + 0.5, T, 0.07)
                wall(m, g, 0, g.L, 22.6, zt - 0.4, T, 0.05); wall(m, g, g.L / 2 - 1.2, g.L / 2 + 1.2, 24.3, 25.6, '#8d877c', 0.08)
                with m.fine(): [wall(m, g, g.L / 2 - 1.05 + 0.6 * i, g.L / 2 - 0.75 + 0.6 * i, 24.3, 25.6, T, 0.14) for i in range(4)]
                wall(far, g, 0, g.L, z5 - 0.2, 22.6, B); wall(far, g, 0, g.L, 22.6, zt, T)
            for z, d, h in ((z5 - 0.2, 0.5, 0.45), (23.3, 0.45, 0.4), (25.8, 0.35, 0.35)): ring_band(m, box, z, z + h, T, d)
            m.prism(T, grow(box, 0.1), zt - 0.95, zt, top=FL); far.polygon(FL, box, zt)
            for g in (F4[1], F4[3]): wall(m, g, 0, g.L, z1, z5 - 0.2, B)
            wall(far, f, 0, f.L, z0, z1, T); wall(far, f, 0, f.L, z1, body, B); wall(far, f, 0, f.L, body, z5 - 0.2, T); [wall(far, f, 0, f.L, *z, '#b38f80', 0.06) for z in ((z1 + 0.5, z1 + 2.7), (14.3, 16.2))]; wall(far, f, q - 0.8, q + 0.8, z1 + 0.9, z4 + 4.0, '#6e6663', 0.1)
        g = fr.sub(tw, L - tw, back); M = g.L / 2; bays = ((M - 4.1, 1.7), (M, 2.6), (M + 4.1, 1.7)); H = [(q - w / 2, q + w / 2, a, b) for q, w in bays for a, b in ((z3 + 0.6, z3 + 3.6), (z4 + 0.9, z5 - 2.4))]; wall(m, g, 0, g.L, z0, z3, T); pierced(m, g, 0, g.L, z3, z5, H, T, 0, 0.45, T)
        for h in H: window(m, g, *h, G, FR, 3, 3, -0.4); balustrade(m, g, h[0], h[1], h[2] - 0.9, 0.9, T, 0.15, 0.15, 0.4, T)
        for q in (M - 2.35, M + 2.35):  # tall brick strips between the bays, white heads
            for d in (-0.45, 0.45): block(m, g, q + d - 0.4, q + d + 0.4, z1, 16.0, B, 0.3, faces='flr')
            block(m, g, q - 0.95, q + 0.95, 16.0, z5 - 0.2, T, 0.45, faces='flr-'); block(m, g, q - 0.35, q + 0.35, 14.7, 16.0, T, 0.38, faces='flr-')
        cornice(m, g, 0, g.L, z5 - 0.2, T, ((0.6, 0.25), (1.1, 0.35)), ends=False); zz = z5 + 0.4; at_ = g.sub(0, None, 0.2)
        arch_wall(m, at_, M - 2.9, M + 2.9, zz, 23.9, M - 1.75, M + 1.75, zz + 0.45, 1.75, B, 0, 0.4, T, 10); arch_ring(m, at_, M - 1.75, M + 1.75, zz + 0.45, 1.75, T, 0.5, 0.15, 10); arch_pane(m, at_, M - 1.75, M + 1.75, zz, zz + 0.45, 1.75, G, -0.35, 10); pediment(m, at_, M - 2.9, M + 2.9, 23.9, 1.5, T, 0.5, -1.0, field=B, rim=0.35)
        for s in (-1, 1):
            q = M + s * 4.6; wall(m, at_, q - 1.75, q + 1.75, zz, 23.4, T, -0.05); disc(m, at_, q, zz + 1.75, 1.35, T, 0.12, 14, 0.8, 0.2); disc(m, at_, q, zz + 1.75, 0.8, G, 0.0, 14); disc(m, at_, q, zz + 1.75, 1.6, B, -0.02, 14, 1.35); band(m, at_, q - 1.75, q + 1.75, 23.0, 23.5, T, 0.4)
        wall(far, g, 0, g.L, z0, zz, T); [wall(far, g, q - 0.9, q + 0.9, z1, 16.0, B, 0.2) for q in (M - 2.35, M + 2.35)]; [wall(far, g, q - w / 2, q + w / 2, z3 + 0.6, z5 - 2.4, '#5d5854', 0.1) for q, w in bays]; far.face(B, [at_.at(M - 2.9, 0, zz), at_.at(M + 2.9, 0, zz), at_.at(M + 2.9, 0, 23.9), at_.at(M, 0, 25.6), at_.at(M - 2.9, 0, 23.9)]); wall(far, at_, 0, at_.L, zz, 23.4, T, -0.1); disc(far, at_, M, zz + 0.9, 1.7, '#4b4643', 0.1, 8)

    # ---------- round the building
    n = len(W); front = {'top': ze}
    for i, (_, _, kind) in enumerate(W):
        fr = Frame(C[i], C[(i + 1) % n]); L = fr.L; turn = convex(C, i); near_kinds = (W[i - 1][2], W[(i + 1) % n][2])
        if kind == 'wing': wing(fr)
        elif kind == 'centre': centre_front(fr)
        elif kind == 'pavilion': pavilion(fr, turn)
        elif kind == 'ret': t = 24.3 if any(q in ('pavilion', 'outer1', 'outer2') for q in near_kinds) else ze; ret(fr, t, turn); L > 3 and wall(far, fr, 0, L, z0, z1, T); wall(far, fr, 0, L, z1 if L > 3 else z0, t, B)
        elif kind == 'long': b = round(L / k.v('bay_width')); cols = [L * (j + 0.5) / b for j in range(b)]; face(fr, cols, 1.6, flat=True, turn=turn); far_face(fr, cols[::2], ze)
        elif kind == 'west': cols = [L / 2 + q for q in (-4.6, 0, 4.6)]; face(fr, cols, 1.8, flat=True, turn=turn); far_face(fr, cols, ze)
        elif kind == 'westend': face(fr, [L / 2], 1.4, zt, flat=True, turn=turn); far_face(fr, [L / 2], zt)
        else: cols = [L / 2] if kind == 'outer1' else [L * 0.28, L * 0.72]; face(fr, cols, 1.4, 24.3, flat=W[i][1] < 0, turn=turn); far_face(fr, cols, 24.3)

    # ---------- corner blocks: lid, parapet, the square turret with its green tent
    P4 = lambda q: [at(*p) for p in q]
    for su, sv, tid in ((1, 1, 'w1416563947'), (1, -1, 'w1416563946'), (-1, 1, 'w1416563949'), (-1, -1, 'w1416563948')):
        rows = [W[j][:2] for j in range(n) if W[j][0] * su > 47.05 - 0.2 and W[j][1] * sv > 24 and W[j][2] != 'wing' or (W[j][0], W[j][1]) in ((51.3, 38.7), (52.2, -35.9))]
        rows = [p for p in rows if p[0] * su > 46 and p[1] * sv > 24]; pts = [snap(*p) for p in rows]; mu = min(abs(p[0]) for p in rows); inner = at(su * mu, sv * 24.8); mid = (su * 57, sv * 32); pts = sorted(pts + [inner], key=lambda p: math.atan2(lo(p)[1] - mid[1], lo(p)[0] - mid[0])); pts = ccw(pts)
        for q in (m, far): q.polygon(FL, pts, 24.0)
        for a, b in zip(pts, pts[1:] + pts[:1]):  # the sides that rise over the wings' roofs
            if inner in (a, b): [wall(q, Frame(a, b), 0, math.dist(a, b), z5, 24.3, B) for q in (m, far)]
        t = o.parts[tid]; t = grow(t, 0.25)
        for fr in [Frame(a, b) for a, b in zip(t, t[1:] + t[:1])]:
            h = (fr.L / 2 - 1.5, fr.L / 2 + 1.5, 25.0, 26.4); pierced(m, fr, 0, fr.L, 24.0, 27.0, [h], B, 0, 0.2, T); window(m, fr, *h, G, FR, 5, 2, -0.18); wall(m, fr, 0, 0.5, 24, 27, T, 0.05); wall(m, fr, fr.L - 0.5, fr.L, 24, 27, T, 0.05); wall(far, fr, 0, fr.L, 24.0, 27.0, B)
            for u in (2.1, fr.L - 2.1):
                m.quad(T, *(fr.at(u + a, 0.06, 25.6 + b) for a, b in ((0, -0.95), (0.95, 0), (0, 0.95), (-0.95, 0)))); disc(m, fr, u, 25.6, 0.45, G, 0.1, 8)
        ring_band(m, t, 27.0, 27.4, T, 0.5); parapet(m, t, 27.4, zc, T, 0.4, out=0); far.prism(T, t, 27.0, zc, top=FL)
        for q in (m, far): pyramid(q, grow(t, -0.75), 27.9, k.v('corner_top') - 27.9, RF, over=0)
        m.box(T, *centre(t), k.v('corner_top') - 0.25, 0.5, 0.5, 0.6, math.radians(deg))

    # ---------- green roofs over the four wings, straight, no turned-up corners
    for a, b, d, hips, vents in ((C[0], C[1], 17.5, (False, False), 2), (C[4], C[5], 17.5, (False, False), 2), (C[11], C[12], 19.0, (True, True), 0), (C[18], C[19], 16.0, (False, False), 2), (C[26], C[27], 17.0, (False, False), 2), (C[33], C[34], 18.0, (True, True), 0)):
        fr = Frame(a, b); front_ = W[C.index(a)][2] == 'wing'; v1 = -k.v('attic_setback') if front_ else 0.0
        for q, s in ((m, round(fr.L / 1.1)), (far, 0)): hip_roof(q, fr, 0, fr.L, -d, v1, ze - 0.05, zr - ze, RF, 0.45 if not hips[0] else 0.3, hips, seams=s if front_ else 0, seam_c='#93ab8b')
        for j in range(vents): x, y, _ = fr.at(fr.L * (0.27 + 0.46 * j), (v1 - d) / 2); ventilator(m, x, y, zr - 0.35, 1.25, 1.25, T, RF, fr.yaw); front_ and far.box(T, x, y, zr - 0.3, 1.2, 1.2, 1.6, fr.yaw, faces='nesw')
        for q in (m, far): wall(q, Frame(b, a), 0, fr.L, z5, ze, B, d) if front_ else None
    # the courtyards and the lower house between them: nobody sees them from a road, so walls and lids only
    for h in o.holes: [m.quad(CO, (*b, z0), (*a, z0), (*a, ze), (*b, ze)) for a, b in zip(h, h[1:] + h[:1])]
    sp = [at(*p) for p in ((-10.4, -20.6), (15.0, -20.6), (15.0, 21.8), (-10.4, 21.8))]
    for q in (m, far): q.polygon(FL, sp, k.v('spine.height'))
    mansard(m, o.parts['w1416563952'], k.v('spine.height'), k.v('spine.hall_top') - k.v('spine.height'), 3.5, '#9aa3ab')
    # the middle block behind the front, and the one over the west entrance
    mid = [at(*p) for p in ((-10.75, 36.6), (14.8, 36.6), (14.8, 20.4), (-10.75, 20.4))]; inn = [at(*p) for p in ((-4.4, 40.5), (8.4, 40.5), (8.4, 36.4), (-4.4, 36.4))]
    for q in (m, far): q.prism(B, mid, z5, ze + 0.6, top=FL); q.polygon(FL, inn, 23.4)
    wb = [at(*p) for p in ((-4.0, -38.0), (10.2, -37.7), (9.7, -23.4), (-4.2, -23.8))]; wt = k.v('west_block.wall_top')
    for q in (m, far): q.prism(B, wb, z5, wt - 1.2); q.prism(T, grow(ccw(wb), 0.3), wt - 1.2, wt); pyramid(q, grow(ccw(wb), 0.3), wt, k.v('west_block.roof_top') - wt, RF, over=0.3)
    for a, b in (((-9.8, -40.0), (-4.0, -39.9)), ((10.3, -39.5), (16.2, -39.3))): q4 = [snap(*a), snap(*b), at(b[0], -34.4), at(a[0], -34.4)]; [q.prism(B, q4, ze - 0.2, zt, top=FL) for q in (m, far)]

    # ---------- the tower: brick, stepped at the corners, a white crown, a stone tent
    t = o.parts['w368582924']; cx, cy = o.parts['w368582924'].c; s = k.v('tower.width') / 8.25; plan = [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in t]; tb, tr_, tc_, ts, tf, th = (k.v('tower.' + q) for q in ('brick_top', 'round_window_stage', 'column_stage', 'top_stage', 'roof_foot', 'height'))
    m.prism(B, plan, ze, tb); F4 = [f for f in (Frame(a, b) for a, b in zip(plan, plan[1:] + plan[:1])) if f.L > 3]
    for z in (24.6, 25.8, 27.0, 28.2): ring_band(m, plan, z, z + 0.45, T, 0.05, top=False, under=False)
    for f in F4:
        c = f.L / 2
        for z, h in ((32.7, 3.3), (37.7, 3.3)): wall(m, f, c - 0.95, c + 0.95, z - 0.35, z + h + 0.35, T, 0.05); window(m, f, c - 0.7, c + 0.7, z, z + h, G, FR, 2, 5, 0.08)
        wall(m, f, c - 1.25, c + 1.25, 41.9, tb, T, 0.05); [window(m, f, c + q - 0.33, c + q + 0.33, 42.5, 43.6, G, FR, 1, 1, 0.08) for q in (-0.6, 0.6)]
        wall(m, f, 0.1, f.L - 0.1, 25.4, 29.0, T, 0.25); band(m, f, 0.0, f.L, 28.8, 29.2, T, 0.45); [arch_pane(m, f, c + q - 0.42, c + q + 0.42, 25.9, 27.8, 0.42, G, 0.3, 5) for q in (-1.2, 0, 1.2)]
    a = k.v('tower.crown_width') / 2; ang = math.radians(deg); octo = lambda r, ch: [(cx + math.cos(ang) * p - math.sin(ang) * q, cy + math.sin(ang) * p + math.cos(ang) * q) for p, q in ((-r + ch, -r), (r - ch, -r), (r, -r + ch), (r, r - ch), (r - ch, r), (-r + ch, r), (-r, r - ch), (-r, -r + ch))]
    def flare(q, r0, ch0, za, r1, ch1, zb, c): A_, B_ = octo(r0, ch0), octo(r1, ch1); [q.quad(c, (*A_[i], za), (*A_[(i + 1) % 8], za), (*B_[(i + 1) % 8], zb), (*B_[i], zb)) for i in range(8)]
    ch = 2.5
    for q in (m, far): flare(q, 5.05, 1.6, tb, a, ch, tr_, T)
    m.prism(T, octo(a - 0.15, ch), tr_, tc_ - 0.4, top=T); m.prism(T, octo(a + 0.25, ch), tc_ - 0.4, tc_, top=T, under=T); far.prism(T, octo(a, ch), tr_, tc_, top=T)
    core = octo(a - 0.75, ch); m.prism(T, core, tc_, ts - 0.9); far.prism(T, core, tc_, ts - 0.9)
    for i, f in enumerate(Frame(p, n_) for p, n_ in zip(core, core[1:] + core[:1])):
        c = f.L / 2
        if i % 2:  # the cut corners: brick with white courses
            for zz in (tc_ + 0.5, tc_ + 1.5, tc_ + 2.5, tc_ + 3.5, tc_ + 4.5): wall(m, f, 0.35, f.L - 0.35, zz, zz + 0.62, B, 0.05)
            wall(far, f, 0.35, f.L - 0.35, tc_ + 0.5, tc_ + 5.1, '#ad8478', 0.05); wall(m, f, 0.3, f.L - 0.3, tr_ + 0.4, tr_ + 0.9, B, 0.68); wall(m, f, 0.3, f.L - 0.3, tr_ + 1.3, tr_ + 1.8, B, 0.68)
        else:
            arch_ring(m, f, c - 1.0, c + 1.0, tc_ + 3.4, 1.0, T, 0.55, 0.45, 8); arch_pane(m, f, c - 1.0, c + 1.0, tc_ + 0.7, tc_ + 3.4, 1.0, G, 0.06, 8); wall(far, f, c - 1.0, c + 1.0, tc_ + 0.7, tc_ + 4.2, '#4b4643', 0.08)
            for u in (0.45, 1.25, f.L - 1.25, f.L - 0.45):
                x, y, _ = f.at(u, 0.4); m.lathe(T, x, y, [(0.3, tc_), (0.26, ts - 0.9)], 6); [m.box(T, x, y, zz, 0.75, 0.75, 0.42, f.yaw, faces='nesw') for zz in (tc_ + 1.6, tc_ + 3.4)]
            g = f.sub(0, None, 0.6); disc(m, g, c, (tr_ + tc_) / 2 - 0.1, 0.95, T, 0.12, 12, 0.6, 0.12); disc(m, g, c, (tr_ + tc_) / 2 - 0.1, 0.6, G, 0.06, 12)
    far.prism(T, octo(a - 0.1, ch), ts - 0.9, ts, top=T); far.prism('#8d8780', octo(a - 1.3, 2.3), ts, tf); m.prism(T, octo(a - 0.1, ch), ts - 0.9, ts, top=T, under=T); m.prism('#6f6862', octo(a - 1.5, 2.3), ts, tf - 0.35); m.prism(T, octo(a - 1.15, 2.3), tf - 0.35, tf, top=T, under=T)
    for q in (m, far): A_ = octo(a - 1.35, 2.3); [q.face(TR, [(*A_[i], tf), (*A_[(i + 1) % 8], tf), (cx, cy, th)]) for i in range(8)]
    for f in [Frame(p, n_) for p, n_ in zip(octo(a - 1.5, 2.3), octo(a - 1.5, 2.3)[1:] + octo(a - 1.5, 2.3)[:1])][::2]: block(m, f, f.L / 2 - 1.9, f.L / 2 + 1.9, ts, tf - 0.35, T, 0.25, faces='flr'); [wall(m, f, f.L / 2 + q - 0.4, f.L / 2 + q + 0.4, ts + 0.5, ts + 1.6, G, 0.3) for q in (-0.8, 0.8)]
    m.cyl('#8f8d88', cx, cy, th - 0.3, 0.12, 6.0, 6, 0.05); far.prism(B, octo(5.0, 1.6), ze, tb)
    for f in [Frame(p, n_) for p, n_ in zip(octo(5.0, 1.6), octo(5.0, 1.6)[1:] + octo(5.0, 1.6)[:1])][::2]: [wall(far, f, f.L / 2 - 0.75, f.L / 2 + 0.75, z, z + 3.3, '#4b4643', 0.06) for z in (32.7, 37.7)]; wall(far, f, f.L / 2 - 1.25, f.L / 2 + 1.25, 41.9, tb, T, 0.05); wall(far, f, 0.4, f.L - 0.4, 24.6, 29.0, T, 0.1)

    # ---------- the great porch and its stairs
    pw, pt, pf, pv, aw, ah = (k.v('portico.' + q) for q in ('width', 'top', 'floor', 'front', 'arch_width', 'arch_top')); u0 = 2.0 - pw / 2; fr = R((u0, pv), (u0 + pw, pv)); L = pw; c = L / 2; deep = pv - 40.5; dk = '#3a3633'; beam = pt - 1.75
    arch_wall(m, fr, c - 2.35, c + 2.35, pf, beam, c - aw / 2, c + aw / 2, pf + ah - aw / 2 - 1.1, aw / 2, PO, -0.45, 1.2, seg=10, ring=PO, rw=0.4); wall(m, fr, c - aw / 2, c + aw / 2, pf, pf + 4.6, '#26221f', -2.6); wall(m, fr, c - aw / 2, c + aw / 2, pf + 4.1, pf + ah, '#6f8078', -2.0)
    for a_, b_ in ((0.0, c - 2.35), (c + 2.35, L)): q = (a_ + b_) / 2; arch_wall(m, fr, a_, b_, pf, beam, q - 0.45, q + 0.45, pf + 4.6, 0.45, PO, -0.45, 0.25, seg=4); arch_pane(m, fr, q - 0.45, q + 0.45, pf, pf + 4.6, 0.45, G, -0.65, 4); wall(m, fr, q - 0.45, q + 0.45, pf, pf + 1.8, PO, -0.5)
    for q in (0.55, 1.75, c - 3.95, c - 2.75, c + 2.75, c + 3.95, L - 1.75, L - 0.55): x, y, _ = fr.at(q, 0.15); column(m, x, y, pf, beam, 0.45, PO, 8)
    side = [Frame(fr.at(L, -0.45), fr.at(L, -deep)), Frame(fr.at(0, -deep), fr.at(0, -0.45))]
    for f in side:
        w2 = f.L / 2; arch_wall(m, f, 0, f.L, pf, beam, w2 - 1.9, w2 + 1.9, pf + 3.7, 1.9, PO, 0, 0.6, seg=8); arch_pane(m, f, w2 - 1.9, w2 + 1.9, pf, pf + 3.7, 1.9, dk, -0.6, 8)
        for q in (0.9, f.L - 0.9): x, y, _ = f.at(q, 0.25); column(m, x, y, pf, beam, 0.42, PO, 8)
        wall(far, f, 0, f.L, z0, pt, PO); wall(far, f, w2 - 1.9, w2 + 1.9, pf, pf + 5.2, dk, 0.06)
    top = [fr.at(-0.2, 0.75)[:2], fr.at(L + 0.2, 0.75)[:2], fr.at(L + 0.2, -deep)[:2], fr.at(-0.2, -deep)[:2]]; m.prism(PO, top, beam, pt - 0.35, top=PO, under=PO); ring_band(m, top, pt - 0.75, pt - 0.35, PO, 0.35); m.prism(PO, grow(top, -0.4), pt - 0.35, pt, top=PO); far.prism(PO, top, beam, pt, top=PO, under=PO)
    for q in (c - 3.35, c + 3.35): block(m, fr, q - 1.2, q + 1.2, beam, pt - 0.35, PO, 1.1, 0.7); block(m, fr, q - 1.1, q + 1.1, pt - 0.35, pt, PO, 1.0, 0.2)
    foot = [fr.at(-0.5, 1.0)[:2], fr.at(L + 0.5, 1.0)[:2], fr.at(L + 0.5, -deep)[:2], fr.at(-0.5, -deep)[:2]]; m.prism(ST, foot, z0, pf, top=ST); wall(far, fr, 0, L, z0, beam, PO, -0.45); wall(far, fr, c - aw / 2, c + aw / 2, pf, pf + ah - 0.3, dk, -0.4); [wall(far, fr, q - 0.45, q + 0.45, pf, beam, '#b5ab93', 0.1) for q in (1.15, c - 3.35, c + 3.35, L - 1.15)]
    zs = min(k.ground(*fr.at(q, 4.2)[:2]) for q in (0, c, L)); ns = max(3, round((pf - zs) / 0.16)); f2 = fr.sub(0, None, 1.0, 0); steps(m, f2, 0.3, L - 0.3, ns, (pf - zs) / ns, 0.36, ST, 0.0, zs, cheeks=PO, cw=1.2); far.quad(ST, f2.at(0, 0, pf), f2.at(0, 0.36 * ns, zs), f2.at(L, 0.36 * ns, zs), f2.at(L, 0, pf))
    # the west porch: a half round on six columns
    fr = Frame(C[22], C[23]); x, y, _ = fr.at(fr.L / 2, 0.0); a0 = math.atan2(fr.n[1], fr.n[0]) - math.pi / 2; rw, tw = k.v('west_porch.radius') - 0.6, k.v('west_porch.top'); p = lambda t, r: (x + r * math.cos(a0 + math.radians(t)), y + r * math.sin(a0 + math.radians(t)))
    for t in (8, 34, 62, 118, 146, 172): m.box(PO, *p(t, rw), 0, 1.3, 1.3, 1.1, a0 + math.radians(t), faces='nesw+'); m.lathe(PO, *p(t, rw), [(0.48, 1.1), (0.42, tw - 2.3)], 8)
    m.lathe(PO, x, y, [(rw - 0.5, tw - 2.3), (rw + 0.5, tw - 2.3), (rw + 0.5, tw - 1.4), (rw + 0.9, tw - 1.25), (rw + 0.9, tw - 1.0), (rw + 0.3, tw - 0.9), (rw + 0.3, tw), (rw, tw), (rw, tw - 0.9), (0, tw - 0.9)], 12, a0, a0 + math.pi); m.face(P, [(*p(180 * i / 12, rw + 0.4), tw - 2.25) for i in range(13)][::-1]); m.cyl(ST, x, y, z0, rw + 0.9, 0.35 - z0, 12, a0=a0, a1=a0 + math.pi)
    far.lathe(('#7d7563', PO, PO), x, y, [(rw, z0), (rw, tw - 2.3), (rw, tw), (0, tw)], 4, a0, a0 + math.pi)
