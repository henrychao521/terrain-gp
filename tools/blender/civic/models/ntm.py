"""臺灣博物館本館: a temple front of six columns at the end of 館前路, a square attic with a round ribbed copper dome, two long wings with engaged columns, end pavilions
with stepped copper roofs. Plan from OpenStreetMap, heights from two photos (data/civic/own/ntm.json; no official height was found). The relief in the gable is only
a raised field, the flag and the lift tower at the side are left out."""
import math
from ..core import arch_pane, arch_ring, band, block, column, cornice, disc, pediment, pierced, ring_band, steps, wall, window
from ..roofs import dome, hip_roof
from ..parts_own import Plan, frames, loft, panes

def build(k, rec, o):
    P = Plan(k.v('axis')); m, far = k.near, k.far; z0 = k.foot
    ST, SD, CU, CR, LD, G, FR, SP, RF, GO, RL = (k.v('colours.' + c) for c in ('stone', 'stone_dark', 'copper', 'copper_rib', 'lead', 'glass', 'frame', 'steps', 'wing_roof', 'letters', 'pavilion_roof'))
    zf, zc, ze, zp, za, zs, zd, zt, zl = (k.v(q) for q in ('levels.floor', 'levels.column_top', 'eave', 'levels.gable_top', 'levels.attic', 'levels.square', 'levels.drum', 'levels.dome', 'top')); zar = zc + 0.85  # top of the architrave
    F1, F2 = (3.75, 6.35), (8.9, 11.25); r0 = k.v('columns.radius'); dk = '#2b2d2c'

    def cap(q, fr, u0, u1, turn, z, S):
        """close the ends of a cornice that does not run on round a corner"""
        p = [(0, z)]
        for v, h in S: p += [(v, p[-1][1]), (v, p[-1][1] + h)]
        p.append((0, p[-1][1])); turn[0] or q.face(ST, [fr.at(u0, *a) for a in p]); turn[1] or q.face(ST, [fr.at(u1, *a) for a in p[::-1]])
    def entab(q, fr, u0, u1, turn=(0, 0), detail=True):
        """architrave, frieze and cornice at one height all round the building"""
        wall(q, fr, u0, u1, zc, ze - 0.55, ST); band(q, fr, u0, u1, zar, zar + 0.14, ST, 0.12, False, turn); cornice(q, fr, u0, u1, ze - 0.55, ST, ((0.3, 0.2), (0.62, 0.35)), False, turn); cap(q, fr, u0, u1, turn, ze - 0.55, ((0.3, 0.2), (0.62, 0.35)))
        if detail:
            with m.fine():  # the triglyphs
                n = round((u1 - u0) / 1.78)
                for i in range(n + 1): u = u0 + 0.35 + (u1 - u0 - 0.7) * i / n; wall(q, fr, u - 0.28, u + 0.28, zar + 0.2, ze - 0.6, '#b0aaa0', 0.05)
    def foot(fr, u0=0.0, u1=None): u1 = fr.L if u1 is None else u1; wall(m, fr, u0 - 0.14, u1 + 0.14, z0, zf - 0.35, SD, 0.14); band(m, fr, u0 - 0.2, u1 + 0.2, zf - 0.35, zf, ST, 0.2, False)
    def attic(fr, z, c=ST): wall(m, fr, 0, fr.L, ze, z - 0.3, c); band(m, fr, 0, fr.L, z - 0.3, z, c, 0.12, False, (1, 1))
    def openings(fr, us, cut, w=1.4, bars=3):
        H = [(u - w / 2, u + w / 2, *z) for z in (F1, F2) for u in us]; pierced(m, fr, 0, fr.L, zf, zc, H if cut else [], ST, 0, 0.3)
        for h in H: window(m, fr, *h, G, FR, 3 if cut else 2, bars, -0.26 if cut else 0.06); block(m, fr, h[0] - 0.12, h[1] + 0.12, h[2] - 0.22, h[2], ST, 0.14, faces='f+')

    q = [P.lo(a) for a in o]; hw, wv, wb = k.v('centre.half_width'), k.v('wing.front'), k.v('wing.back'); cv, pv = k.v('centre.front'), k.v('portico.front'); cb, bb, bw = k.v('centre.back'), k.v('rear.back'), k.v('rear.half_width'); pu0, pu1, pf, pb = k.v('pavilion.inner'), k.v('pavilion.outer'), k.v('pavilion.front'), k.v('pavilion.back')
    # ---------- the wings: five windows to a floor and four engaged columns between them, front and back
    for s in (-1, 1):
        S = lambda a, b: tuple(sorted((s * a, s * b))); a, b = S(hw, pu0); n = k.v('wing.bays'); d = (b - a) / n
        for fr, front in ((P.front(a, b, wv), True), (P.back(a, b, wb), False)):
            foot(fr); us = [d * (i + 0.5) for i in range(n)]; openings(fr, us, front); entab(m, fr, 0, fr.L); m.quad(RF, fr.at(0, 0.62, ze), fr.at(fr.L, 0.62, ze), fr.at(fr.L, -0.3, ze + 0.05), fr.at(0, -0.3, ze + 0.05))
            for i in range(1, n):
                x, y, _ = fr.at(d * i, 0.12); m.lathe(ST, x, y, [(0.74, zf), (0.64, zc - 0.55)], 8, fr.yaw + math.pi, fr.yaw + 2 * math.pi) if front else block(m, fr, d * i - 0.55, d * i + 0.55, zf, zc - 0.55, ST, 0.2, faces='flr'); block(m, fr, d * i - 0.85, d * i + 0.85, zc - 0.55, zc, ST, 0.75 if front else 0.35); front and block(m, fr, d * i - 0.8, d * i + 0.8, zf, zf + 0.25, ST, 0.85, faces='flr+')
            wall(far, fr, 0, fr.L, z0, ze - 0.4, ST); wall(far, fr, 0, fr.L, ze - 0.4, ze, ST, 0.6); [wall(far, fr, 0.8, fr.L - 0.8, *z, '#6f6e6a', 0.05) for z in (F1, F2)]
            for i in range(1, n): front and wall(far, fr, d * i - 0.7, d * i + 0.7, zf, zc, ST, 0.12)
        for q_ in (m, far): hip_roof(q_, P.front(a, b, wv), 0, b - a, wv - wb, 0, ze + 0.05, k.v('wing.roof_rise'), RF, over=0.3, hips=(False, False), seams=16 if q_ is m else 0, seam_c='#b3b7ab')

        # ---------- the end pavilions: a little gabled front between flat bays, an attic, a stepped roof of copper
        a, b = S(pu0, pu1); R = P.rect(a, b, pf, pb); zq = k.v('pavilion.attic')
        for i, fr in enumerate(frames(R)):
            L = fr.L; c = L / 2; turn = (1, 1); foot(fr); wide = i in (0, 2)
            if wide:
                us = [c] if i == 0 else [c - 3.4, c, c + 3.4]; openings(fr, us, i == 0); entab(m, fr, 0, L, turn, i == 0)
                if i == 0:
                    for u in (c - 2.9, c + 2.9): block(m, fr, u - 0.65, u + 0.65, zf, zc, ST, 0.55, faces='flr'); block(m, fr, u - 0.8, u + 0.8, zc - 0.5, zc, ST, 0.7)
                    block(m, fr, c - 3.9, c + 3.9, zc, ze - 0.55, ST, 0.55); cornice(m, fr, c - 4.2, c + 4.2, ze - 0.55, ST, ((0.85, 0.2), (1.15, 0.35))); cap(m, fr, c - 4.2, c + 4.2, (0, 0), ze - 0.55, ((0.85, 0.2), (1.15, 0.35))); pediment(m, fr, c - 4.2, c + 4.2, ze, 1.5, ST, 1.1, 0.0, rim=0.3)
                    for u in (0.55, L - 0.55): block(m, fr, u - 0.5, u + 0.5, zf, zc, ST, 0.16, faces='flr')
            elif (i == 1) == (s > 0):  # the outer side: a shallow bay between plain corners
                wall(m, fr, 0, L, zf, zc, ST); entab(m, fr, 0, L, turn, False); b0, b1, b2 = k.v('pavilion.bay_front'), k.v('pavilion.bay_back'), k.v('pavilion.bay'); g = (P.right if s > 0 else P.left)(s * b2, b0, b1); foot(g); openings(g, [g.L * (j + 0.5) / 3 for j in range(3)], False); entab(m, g, 0, g.L, turn, False); [block(m, g, g.L * j / 3 - 0.5, g.L * j / 3 + 0.5, zf, zc, ST, 0.2, faces='flr') for j in (1, 2)]; wall(far, g, 0, g.L, z0, ze, ST)
                for e, t in ((P.front(*S(pu1 - 0.1, b2), b0), (0, 1)), (P.back(*S(pu1 - 0.1, b2), b1), (1, 0))): foot(e); wall(m, e, 0, e.L, zf, zc, ST); entab(m, e, 0, e.L, t if s > 0 else t[::-1], False); wall(far, e, 0, e.L, z0, ze, ST)
                [q_.polygon(ST, P.rect(*S(pu1 - 0.1, b2), b0, b1), ze + 0.02) for q_ in (m, far)]; [wall(far, g, 0.8, g.L - 0.8, *z, '#6f6e6a', 0.05) for z in (F1, F2)]
            else: wall(m, fr, 0, L, zf, zc, ST); entab(m, fr, 0, L, turn, False)  # the side towards the wing: only its ends show
            wall(far, fr, 0, L, z0, zq, ST); wall(far, fr, 0, L, ze - 0.4, ze, ST, 0.4); [wall(far, fr, c - (2.2 if i == 0 else 4.5), c + (2.2 if i == 0 else 4.5), *z, '#6f6e6a', 0.05) for z in (F1, F2) if i != (3 if s > 0 else 1)]; i == 0 and far.face(ST, [fr.at(c - 4.2, 0.9, ze), fr.at(c + 4.2, 0.9, ze), fr.at(c, 0.9, ze + 1.7)])
        A = P.rect(a + 0.35, b - 0.35, pf + 0.35, pb - 0.35); [attic(fr, zq) for fr in frames(A)]; m.polygon(ST, R, ze + 0.02); [q_.polygon(ST, A, zq) for q_ in (m, far)]
        uc, vc, ha, hb = (a + b) / 2, (pf + pb) / 2, (b - a) / 2 - 1.5, (pb - pf) / 2 - 2.2; n = 5
        for i in range(n): t = 1 - i * 0.185; m.prism(RL if i % 2 == 0 else RF, P.rect(uc - ha * t, uc + ha * t, vc - hb * t, vc + hb * t), zq + 0.42 * i, zq + 0.42 * (i + 1), top=RL)
        far.prism(RL, P.rect(uc - ha, uc + ha, vc - hb, vc + hb), zq, zq + 0.5); r_, t_ = P.rect(uc - ha, uc + ha, vc - hb, vc + hb), P.rect(uc - ha * 0.25, uc + ha * 0.25, vc - hb * 0.25, vc + hb * 0.25); loft(far, RL, r_, zq + 0.5, t_, zq + 2.1); far.polygon(RL, t_, zq + 2.1)

    # ---------- the middle block: smooth stone beside the portico, an attic round it
    R = P.rect(-hw, hw, cv, cb)
    for i, fr in enumerate(frames(R)):
        L = fr.L; foot(fr); entab(m, fr, 0, L, (1, 1), False); wall(far, fr, 0, L, z0, za, ST); wall(far, fr, 0, L, ze - 0.4, ze, ST, 0.5)
        if i == 0:
            c = L / 2; dc = k.v('columns.pitch'); H = [(c + j * dc - 0.85, c + j * dc + 0.85, 8.3, 11.0) for j in (-2, 0, 2)] + [(c + j * dc - 1.0, c + j * dc + 1.0, zf, 6.6) for j in (-1, 0, 1)] + [(c + j * dc - 0.75, c + j * dc + 0.75, 3.9, 6.5) for j in (-2, 2)] + [(c + j * dc - 0.85, c + j * dc + 0.85, 8.3, 11.0) for j in (-1, 1)]
            pierced(m, fr, 0, L, zf, zc, H, ST, 0, 0.35); [window(m, fr, *h, G if h[2] > 3 else dk, FR, 3, 4, -0.3) for h in H]; [band(m, fr, h[0] - 0.2, h[1] + 0.2, h[3], h[3] + 0.3, ST, 0.18) for h in H]
            with m.fine(): [wall(m, fr, *u, zf + 0.72 * j, zf + 0.76 * j + 0.03, SD, 0.05) for j in range(1, 13) for u in ((0, 1.7), (L - 1.7, L))]
            wall(far, fr, 2.2, L - 2.2, zf, zc, '#57564f', 0.05)
        else: panes(m, fr, [(L * (j + 0.5) / 5 - 0.7, L * (j + 0.5) / 5 + 0.7, *z) for z in (F1, F2) for j in range(5) if i != 2] if i != 2 else [], G, FR); wall(m, fr, 0, L, zf, zc, ST)
    A = P.rect(-hw + 0.3, hw - 0.3, cv + 0.3, cb - 0.3); [attic(fr, za) for fr in frames(A)]; m.polygon(ST, R, ze + 0.02); [q_.polygon(RF, A, za - 0.35) for q_ in (m, far)]
    for fr in (frames(A)[0],):  # panels in the attic at both sides of the gable
        for u in (2.3, fr.L - 2.3): wall(m, fr, u - 1.45, u + 1.45, ze + 0.9, za - 0.7, '#b1aca2', 0.05); [block(m, fr, u + t - 0.28, u + t + 0.28, ze, za - 0.3, ST, 0.16, faces='flr') for t in (-1.85, 1.85)]
    # rear: the projection towards the park, a round-headed window and two round ones (they show in a photo of the hall)
    fr = P.back(-bw, bw, bb); L = fr.L; foot(fr); wall(m, fr, 0, L, zf, zc, ST); entab(m, fr, 0, L, (1, 1), False); c = L / 2; arch_pane(m, fr, c - 1.0, c + 1.0, 6.2, 9.6, 1.0, G, 0.06, 8); arch_ring(m, fr, c - 1.0, c + 1.0, 9.6, 1.0, ST, 0.3, 0.16, 8)
    for u in (-4.6, 4.6): disc(m, fr, c + u, 10.0, 0.8, G, 0.07, 12); disc(m, fr, c + u, 10.0, 1.1, ST, 0.14, 12, 0.8, 0.1)
    for u in (0.7, 6.6, L - 6.6, L - 0.7): block(m, fr, u - 0.6, u + 0.6, zf, zc, ST, 0.3, faces='flr')
    pediment(m, fr, -0.3, L + 0.3, ze, 2.6, ST, 0.62, -3.0, rim=0.35); wall(far, fr, 0, L, z0, ze, ST)
    for g in (P.right(bw, cb, bb), P.left(-bw, cb, bb)): foot(g); wall(m, g, 0, g.L, zf, zc, ST); entab(m, g, 0, g.L, (0, 0), False); wall(far, g, 0, g.L, z0, ze, ST)
    [q_.polygon(RF, P.rect(-bw, bw, cb - 0.5, bb), ze + 0.03) for q_ in (m, far)]

    # ---------- the portico: six columns, the name in gold, the gable
    fr = P.front(-bw, bw, pv + 0.75); L = fr.L; c = L / 2; dc = k.v('columns.pitch'); dep = cv - pv - 0.75
    for i in range(6):
        x, y, _ = fr.at(c + dc * (i - 2.5), -0.1 - r0)
        m.box(ST, x, y, zf, 1.75, 1.75, 0.22, fr.yaw, faces='nesw+'); m.lathe(ST, x, y, [(r0, zf + 0.22), (r0 * 0.985, zf + 3.4), (r0 * 0.86, zc - 0.62), (r0 * 1.12, zc - 0.36)], 14); m.box(ST, x, y, zc - 0.36, 1.78, 1.78, 0.36, fr.yaw, faces='nesw-'); far.cyl(ST, x, y, zf, r0, zc - zf, 5, r0 * 0.9, cap=False)
    beam = P.rect(-bw, bw, pv + 0.75, pv + 2.35); m.prism(ST, beam, zc, zar, under=ST); entab(m, fr, 0, L, (1, 1)); far.prism(ST, P.rect(-bw, bw, pv + 0.75, cv), zc, ze, under='#77756e'); wall(far, fr, -0.6, L + 0.6, ze - 0.4, ze, ST, 0.6)
    for g in (P.right(bw, pv + 0.75, cv), P.left(-bw, pv + 0.75, cv)): entab(m, g, 0, g.L, (1, 0) if g.d[1] * 0 + 0 == 0 and g is not None and g.uv(*P.at(0, cv))[0] > 0.1 else (0, 1), False)
    m.polygon('#a39e94', P.rect(-bw, bw, pv + 0.75, cv), zar - 0.1, up=False)
    k.text('館物博灣臺立國', fr, c, zc + 0.16, 0.5, GO, 0.06, 2.75)
    # the gable: a sunk field with a raised ornament in place of the relief, and the roof behind it up to the attic
    h = zp - ze - 0.3; uv0, uv1 = -0.65, L + 0.65; pediment(m, fr, uv0, uv1, ze, h, ST, 0.62, -0.4, field='#aaa59b', rim=0.42)
    with m.fine():  # scrolls that get smaller towards the corners, a few leaves between, round a plain shield
        for e in (-1, 1):
            for d_, r_ in ((1.75, 0.72), (3.35, 0.6), (4.75, 0.47), (5.95, 0.36), (6.95, 0.26)):
                disc(m, fr, c + e * d_, ze + 0.42 + r_, r_, '#bcb6ab', 0.6, 9, r_ * 0.55, 0.08); disc(m, fr, c + e * d_, ze + 0.42 + r_, r_ * 0.3, '#c5bfb4', 0.62, 6)
                u, z, t = c + e * (d_ + r_ + 0.1), ze + 0.45 + r_ * 1.5, r_ * 0.4; m.quad('#c5bfb4', fr.at(u - t, 0.6, z), fr.at(u, 0.6, z - t), fr.at(u + t, 0.6, z), fr.at(u, 0.6, z + t))
    m.face('#c5bfb4', [fr.at(c - 0.62, 0.66, ze + 2.4), fr.at(c - 0.62, 0.66, ze + 1.1), fr.at(c, 0.66, ze + 0.45), fr.at(c + 0.62, 0.66, ze + 1.1), fr.at(c + 0.62, 0.66, ze + 2.4)])
    back = -dep - 0.29  # the face of the attic
    for q_ in (m, far):
        q_.quad(RF, fr.at(c, 0.62, zp + 0.1), fr.at(uv0, 0.62, ze + 0.35), fr.at(uv0, back, ze + 0.35), fr.at(c, back, zp + 0.1)); q_.quad(RF, fr.at(uv1, 0.62, ze + 0.35), fr.at(c, 0.62, zp + 0.1), fr.at(c, back, zp + 0.1), fr.at(uv1, back, ze + 0.35))
    far.face(ST, [fr.at(uv0, 0.6, ze), fr.at(uv1, 0.6, ze), fr.at(uv1, 0.6, ze + 0.35), fr.at(c, 0.6, zp + 0.1), fr.at(uv0, 0.6, ze + 0.35)])
    # steps between plain cheeks, a lamp on each
    g = P.front(-bw, bw, pv); gz = min(k.ground(*P.at(u, pv - 4)) for u in (-8, 0, 8)); ns = k.v('portico.steps'); steps(m, g, 1.6, L - 1.6, ns, (zf - gz) / ns, 0.36, SP, 0, gz)
    for u in (1, L - 1): p = [g.at(u, 0, zf), g.at(u, 0, z0), g.at(u, 0.36 * ns, z0)]; far.face(SD, p if u == 1 else p[::-1])
    far.quad(SP, g.at(1, 0, zf), g.at(1, 0.36 * ns, gz), g.at(L - 1, 0.36 * ns, gz), g.at(L - 1, 0, zf)); [q_.prism(ST, P.rect(-bw, bw, pv, cv), z0, zf, top=SP) for q_ in (m, far)]
    for u0, u1 in ((0.0, 1.6), (L - 1.6, L)):
        block(m, g, u0, u1, z0, zf - 0.55, SD, 2.6); block(m, g, u0, u1, z0, 0.75, SD, 0.36 * ns - 0.2)
        x, y, _ = g.at((u0 + u1) / 2 + (2.6 if u0 == 0 else -2.6), 0.36 * ns - 0.9); g_ = k.ground(x, y); m.box(ST, x, y, g_, 1.1, 1.1, 0.75, g.yaw, faces='nesw+'); m.lathe('#33383a', x, y, [(0.42, g_ + 0.75), (0.2, g_ + 1.1), (0.12, g_ + 1.6), (0.1, g_ + 2.7)], 6)
        for t in range(4): a_ = t * math.pi / 2 + g.yaw; m.lathe('#e3e1d6', x + 0.42 * math.cos(a_), y + 0.42 * math.sin(a_), [(0.0, g_ + 2.5), (0.17, g_ + 2.7), (0.0, g_ + 2.9)], 6)

    # ---------- the square attic, the dark ring with louvres, the dome with ribs and hoops
    s_ = o.parts['w1050624690']; uc, vc = 0.0, k.v('dome.centre_v'); sw = k.v('dome.square') / 2; Q = P.rect(uc - sw, uc + sw, vc - sw, vc + sw); x, y = P.at(uc, vc); zb = za - 0.5
    for i, fr in enumerate(frames(Q)):
        L = fr.L; c = L / 2; H = [(c + t - 0.68, c + t + 0.68, k.v('dome.window_foot'), k.v('dome.window_foot') + 1.45) for t in (-3.7, 0, 3.7)]; pierced(m, fr, 0, L, zb, zs - 1.0, H, ST, 0, 0.2); [window(m, fr, *h, G, FR, 3, 3, -0.17) for h in H]; band(m, fr, 0, L, za + 0.05, za + 0.3, ST, 0.18, False, (1, 1)); wall(far, fr, 0, L, zb, zs, ST); [wall(far, fr, *h, '#4a4c4a', 0.06) for h in H] if i == 0 else None
    ring_band(m, Q, zs - 1.0, zs - 0.7, ST, 0.25); m.prism(ST, P.rect(uc - sw + 0.3, uc + sw - 0.3, vc - sw + 0.3, vc + sw - 0.3), zs - 0.7, zs, top=ST); far.polygon(ST, Q, zs)
    rr, rd, rt = k.v('dome.drum_radius'), k.v('dome.radius'), k.v('dome.top_radius'); m.lathe((SD, LD, LD, '#59686a', LD, CR), x, y, [(rr + 0.15, zs), (rr + 0.15, zs + 0.3), (rr + 0.1, zs + 0.3), (rr + 0.1, zs + 0.6), (rr - 0.05, zs + 0.6), (rr - 0.05, zd - 0.35), (rr + 0.2, zd - 0.35)][:7], 32); m.lathe(CR, x, y, [(rr + 0.2, zd - 0.35), (rr + 0.2, zd - 0.05), (rd, zd)], 32); far.lathe((LD, CR), x, y, [(rr, zs), (rr, zd - 0.2), (rd, zd)], 14)
    with m.fine():
        for i in range(32):  # louvres between little posts
            a_ = 2 * math.pi * i / 32; x1, y1 = x + (rr + 0.0) * math.cos(a_), y + (rr + 0.0) * math.sin(a_); m.box(LD if i % 4 else CR, x1, y1, zs + 0.6, 0.18 if i % 4 else 0.45, 0.2 if i % 4 else 0.45, zd - zs - 0.95, a_, faces='nes')
    e = math.acos(rt / rd); rows = 9; prof = [(rd * math.cos(e * i / rows), zd + (zt - zd) * math.sin(e * i / rows) / math.sin(e)) for i in range(rows + 1)]; nr = k.v('dome.ribs')
    m.lathe(CU, x, y, prof, nr); far.lathe(CU, x, y, prof[::3], 14)
    for j in range(1, rows):  # hoops
        (ra, z_), (rb, z2) = prof[j], prof[j + 1]; t = 0.16 / max(0.2, math.dist(prof[j], prof[j + 1])); m.lathe(CR, x, y, [(ra + 0.07, z_), (ra + (rb - ra) * t + 0.07, z_ + (z2 - z_) * t + 0.03)], nr)
    for i in range(nr):  # ribs
        a_ = 2 * math.pi * i / nr
        for (ra, z_), (rb, z2) in zip(prof, prof[1:]): w = 0.09 / ra; w2 = 0.09 / rb; pt = lambda r, z, t: (x + (r + 0.09) * math.cos(a_ + t), y + (r + 0.09) * math.sin(a_ + t), z + 0.04); m.quad(CR, pt(ra, z_, -w), pt(ra, z_, w), pt(rb, z2, w2), pt(rb, z2, -w2))
    m.lathe((CR, CU, CR), x, y, [(rt + 0.25, zt), (rt + 0.25, zt + 0.25), (rt - 0.1, zt + 0.3), (rt - 0.1, zl)], 16); m.polygon(CU, [(x + (rt - 0.1) * math.cos(math.pi * t / 8), y + (rt - 0.1) * math.sin(math.pi * t / 8)) for t in range(16)], zl); far.lathe(CR, x, y, [(rt, zt), (rt, zl - 0.15), (0, zl)], 8); m.cyl('#5d6a66', x, y, zl - 0.1, 0.1, k.v('spike') - zl, 6, 0.03); m.box('#5d6a66', x, y, zl + 1.4, 0.9, 0.07, 0.07, fr.yaw)
