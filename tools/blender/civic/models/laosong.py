"""老松國小: the three-storey houses of the 1920s round the sports ground: to the yard round arches in groups of three (one classroom), to 桂林路, 康定路 and 昆明街 plain windows in pairs between flat pilasters; the gate on 桂林路 with its two dark red granite pillars cut off at a slant.
The newer house in the south-east, the courts and the running track come from the school kit. From the roads one sees the arches only through the gaps, so one of the yard sides has real arches and the others flat ones."""
import math
from .. import parts_school as S
from ..core import Frame, band, block, pierced, ring_band, wall, window
from ..kit_school import campus, colours

def build(k, rec, o):
    c = {n: k.v('colours.' + n) for n in rec['colours']}; m, far = k.near, k.far; z0 = k.foot; P = {p['id']: p for p in rec['parts']}; yard = rec['line']['yard']; pitch = k.v('old.pitch'); own = ('r13360121', 'r13360121#2', 'r13360121#3', 'r13360121#4')
    def street(f, h, full):  # full: with cut openings (the front on 桂林路), else panes on the wall
        L = f.L; q = max(1, round(L / pitch)); w = L / q; fh = (h - 0.9) / 3; H = [(w * (i + 0.5) + d - 0.85, w * (i + 0.5) + d + 0.85, fh * j + 1.05, fh * j + 3.05) for j in range(3) for i in range(q) for d in (-1.02, 1.02)]
        pierced(m, f, 0, L, 0.25, h - 0.45, H, c['wall'], deep=0.16) if full else wall(m, f, 0, L, 0.25, h - 0.45, c['wall']); wall(m, f, 0, L, z0, 0.25, c['trim'], 0.04)
        for a in H: window(m, f, *a, c['glass'], c['frame'], 2, 3 if full else 2, -0.15 if full else 0.03, 0.08)
        for j in range(3): full and block(m, f, 0, L, fh * j + 0.9, fh * j + 1.05, c['trim'], 0.1, faces='f+')
        for i in range(q + 1): u = min(max(w * i, 0.2), L - 0.2); block(m, f, u - 0.17, u + 0.17, 0.25, h - 0.45, c['trim'], 0.12, faces='flr' if full else 'f')
        band(m, f, 0, L, h - 0.45, h, c['trim'], 0.28, False); [wall(far, f, 0.6, L - 0.6, fh * j + 1.05, fh * j + 3.05, c['far'], 0.08) for j in range(3)]
        with m.fine(): [block(m, f, a[0] + 0.3, a[0] + 1.0, a[3] - 0.62, a[3] - 0.1, '#c9cbc8', 0.3, -0.1, faces='fl-') for a in (H[1::5] if full else ())]  # air conditioners
    def court(f, h, d):
        fh = h - 0.45; S.arcade_side(m, f, 0, f.L, z0, fh, 3, c['wall'], c['trim'], c['inner'], c['glass'], detail=d, seg=5, rail_c=c['rail'], dark=c['dark']); band(m, f, 0, f.L, fh, h, c['trim'], 0.28, False); L = f.L; n = round(L / 3)
        if d < 2:
            for j in (1, 2): y = fh / 3 * j; band(m, f, 0, L, y - 0.12, y + 0.08, c['trim'], 0.1, False); wall(m, f, 0, L, y + 0.95, y + 1.02, c['rail'], 0.08); wall(m, f, 0, L, y + 0.55, y + 0.68, c['trim'], 0.07)
        wall(far, f, 0, L, z0, h, c['wall']); [wall(far, f, 0.6, L - 0.6, fh / 3 * j + 1.0, fh / 3 * j + 3.2, c['dark'], 0.08) for j in range(3)]
    for i in own:
        r = [tuple(q) for q in P[i]['ring']]; n = len(r); h = P[i]['h']['v']; mid = rec['line']['middle']
        for e in range(n):
            f = Frame(r[e], r[(e + 1) % n]); x, y, _ = f.at(f.L / 2); s = (yard[0] - x) * f.n[0] + (yard[1] - y) * f.n[1]
            if f.L < 12: [wall(mm, f, 0, f.L, z0, h, c['wall']) for mm in (m, far)]; band(m, f, 0, f.L, h - 0.45, h, c['trim'], 0.28, False); f.L > 5 and [window(m, f, f.L / 2 - 0.8, f.L / 2 + 0.8, a, a + 1.9, c['glass'], c['frame'], 2, 2, 0.04) for a in (1.1, 5.5, 9.8)]
            elif s > 0: court(f, h, 2 if math.dist((x, y), rec['line']['real_arches']) < 12 else 1)
            else:
                wall(far, f, 0, f.L, z0, h, c['wall']); street(f, h, math.dist((x, y), mid) < 6)
                if math.dist((x, y), mid) < 6:  # the middle of the long front is a little higher and carries the name
                    t = k.v('old.middle'); block(m, f, 0, f.L, h, t - 0.25, c['wall'], 0.12, -1.0, faces='flrb'); block(m, f, -0.1, f.L + 0.1, t - 0.25, t, c['trim'], 0.3, -1.1, faces='flrb+-'); block(far, f, 0, f.L, h, t, c['wall'], 0.1, -1.0, faces='flrb+'); u = rec['line']['name_u']; k.text('臺北市老松國民小學', f, u, h - 0.02, 0.62, c['gold'], v=0.32, gap=0.25)
        m.polygon(c['roof'], r, h - 0.05); far.polygon(c['roof'], r, h)
    # ---- the gate on 桂林路: seen from the road, left a high pillar, the car gate, a low pillar, the way for walkers under a small roof, a high pillar with the name
    G = rec['gates'][0]; x, y = G['at']; a = math.radians(G['az']); d = (-math.cos(a), math.sin(a)); q = Frame((x - d[0] * 8, y - d[1] * 8), (x + d[0] * 8, y + d[1] * 8)); g = k.ground(x, y); w = G['opening']['v']; hi, lo = k.v('gate.high'), k.v('gate.low'); D = 0.55
    def pillar(p, t, z1, z2):  # top at a slant from z1 (left) to z2 (right)
        for v, s in ((D, 1), (-D, -1)): Q = [q.at(p, v, g - 0.4), q.at(t, v, g - 0.4), q.at(t, v, g + z2), q.at(p, v, g + z1)]; [mm.quad(c['granite'], *(Q if s > 0 else Q[::-1])) for mm in (m, far)]
        m.quad(c['granite'], q.at(p, -D, g - 0.4), q.at(p, D, g - 0.4), q.at(p, D, g + z1), q.at(p, -D, g + z1)); m.quad(c['granite'], q.at(t, D, g - 0.4), q.at(t, -D, g - 0.4), q.at(t, -D, g + z2), q.at(t, D, g + z2)); m.quad(c['granite'], q.at(p, D, g + z1), q.at(t, D, g + z2), q.at(t, -D, g + z2), q.at(p, -D, g + z1)); k.solid([q.at(p, -D)[:2], q.at(t, -D)[:2], q.at(t, D)[:2], q.at(p, D)[:2]], 2.5)
    A, B = 8 - w / 2, 8 + w / 2; pillar(A - 1.0, A, hi, hi - 0.6); pillar(B, B + 1.0, lo, lo); pillar(B + 2.5, B + 3.9, hi - 0.6, hi); f = q.sub(B + 2.5, B + 3.9, D); k.text('老松國民小學', f, 0.7, g + hi - 1.05, 0.46, c['gold'], v=0.05, down=True)
    block(m, q, B + 0.9, B + 2.6, g + 2.55, g + 2.7, '#6d706f', 0.5, -2.2, faces='flr+-')
    for u, e in ((A, 1), (B, -1)):  # steel leaves with a broad diagonal, standing open
        at = lambda v, z: q.at(u + e * 0.06, v, g + z); v1 = -D - w / 2 + 0.1
        for z1, z2, z3, z4 in ((0.12, 0.3, 0.12, 0.3), (1.85, 2.05, 1.85, 2.05), (0.3, 0.75, 1.4, 1.85)): X = [at(-D, z1), at(v1, z3), at(v1, z4), at(-D, z2)]; m.quad(c['steel'], *X); m.quad(c['steel'], *X[::-1])
        with m.fine():
            for i in range(10): v = -D + (v1 + D) * (i + 0.5) / 10; X = [at(v + 0.04, 0.2), at(v - 0.04, 0.2), at(v - 0.04, 1.95), at(v + 0.04, 1.95)]; m.quad(c['steel'], *X); m.quad(c['steel'], *X[::-1])
    a, b = rec['line']['brick_wall']; t = Frame(a, b); gz = lambda u: k.ground(*t.at(u)[:2]); S.fence(m, t, 0, t.L, gz, c['brick'], c['steel'], 'wall', high=2.2, post_c=c['trim']); S.fence(far, t, 0, t.L, gz, c['brick'], c['steel'], 'wall', high=2.2, detail=0); k.solid([t.at(0, -0.3)[:2], t.at(t.L, -0.3)[:2], t.at(t.L, 0)[:2], t.at(0, 0)[:2]], 2.2)
    campus(k, rec, skip=own, near_max=k.v('near_max'), far_max=595, gates=False, C=colours(k))
