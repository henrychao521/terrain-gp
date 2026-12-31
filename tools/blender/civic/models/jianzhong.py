"""建國中學: the red house of 1909 (two square towers with curved tops, between them three round arches, a balcony and a gable with curved sides; long wings with arched windows under a dark tile roof) and the gate on 南海路 with its broad white board.
The other school buildings, the sports ground and the walls come from the school kit. Left out: the badge on the gable, the statue, the guard house and barriers."""
import math
from .. import parts_school as S
from ..core import Frame, arch, arch_pane, arch_ring, arch_wall, balustrade, band, block, ring_band, wall, window
from ..kit_school import campus, colours
from ..roofs import hip_roof

def build(k, rec, o):
    c = {n: k.v('colours.' + n) for n in rec['colours']}; m, far = k.near, k.far; z0 = k.foot; P = {p['id']: [tuple(q) for q in p['ring']] for p in rec['parts']}; h = lambda n: k.v('red.' + n)
    r = P['w202768775']; f = Frame(r[6], r[7]); L = f.L; ze, zr, zt, zs = h('eave'), h('ridge'), h('tower'), h('cornice'); W, T = h('middle_width'), h('tower_width'); D = h('depth'); x = L / 2; a, b = x - W / 2, x + W / 2; vt = 1.8; F2 = 4.9
    def row(q, u0, u1, n, w, sill, spring, rise, z_lo, z_hi, wide=0.0, seg=4, ring=False, nz=4):  # n arched windows in a piece of wall
        s = (u1 - u0) / n; wall(m, q, u0, u1, z_lo, sill, c['brick'])
        for i in range(n):
            p = u0 + s * i; g = p + s / 2; arch_wall(m, q, p, p + s, sill, z_hi, g - w / 2, g + w / 2, spring, rise, c['brick'], deep=0.22, seg=seg); arch_pane(m, q, g - w / 2, g + w / 2, sill, spring, rise, c['glass'], v=-0.2, seg=seg)
            wall(m, q, g - 0.05, g + 0.05, sill, spring + rise * 0.98, c['white'], -0.15); wall(m, q, g - w / 2, g + w / 2, spring - 0.06, spring + 0.05, c['white'], -0.14); block(m, q, g - w / 2 - 0.1, g + w / 2 + 0.1, sill - 0.14, sill, c['stone'], 0.1, faces='f+')
            for e in (-1, 1): wall(m, q, g + e * (w / 2 - 0.05) - 0.05, g + e * (w / 2 - 0.05) + 0.05, sill, spring, c['white'], -0.16)
            with m.fine(): [wall(m, q, g - w / 2, g + w / 2, y, y + 0.06, c['white'], -0.15) for y in (sill + (spring - sill) * j / nz for j in range(1, nz))]
            if ring: arch_ring(m, q, g - w / 2, g + w / 2, spring, rise, c['stone'], 0.24, 0.05, seg, thick=0.05)
    # ---- the wings, front: two storeys of arched windows
    for u0, u1 in ((0, a), (b, L)):
        n = round((u1 - u0) / h('pitch')); wall(m, f, u0, u1, z0, 0.7, c['plinth'], 0.06); row(f, u0, u1, n, 1.1, 1.5, 3.35, 0.4, 0.7, F2 - 0.1); row(f, u0, u1, n, 1.1, F2 + 0.75, 7.55, 0.55, F2 - 0.1, ze); band(m, f, u0, u1, F2 - 0.25, F2, c['stone'], 0.08, False); band(m, f, u0, u1, ze - 0.55, ze - 0.2, c['stone'], 0.12, False)
        wall(far, f, u0, u1, z0, ze, c['brick']); [wall(far, f, u0 + 0.6, u1 - 0.6, y, y + 2.1, c['far'], 0.08) for y in (1.6, F2 + 0.9)]; wall(far, f, u0, u1, ze - 0.55, ze - 0.2, c['stone'], 0.1)
    for i in range(6):  # ends and yard side
        q = Frame(r[i], r[i + 1]); wall(m, q, 0, q.L, z0, ze, c['brick']); wall(far, q, 0, q.L, z0, ze, c['brick']); band(m, q, 0, q.L, F2 - 0.25, F2, c['stone'], 0.06, False); n = round(q.L / 2.6) if q.L > 6 else 0
        for j in range(n):
            u = q.L * (j + 0.5) / n
            for s, y in ((1.5, 3.4), (F2 + 0.75, 7.6)): arch_pane(m, q, u - 0.55, u + 0.55, s, y, 0.45, c['glass'], v=0.04, seg=4); wall(m, q, u - 0.05, u + 0.05, s, y + 0.4, c['white'], 0.07); wall(m, q, u - 0.55, u + 0.55, y - 0.06, y + 0.04, c['white'], 0.07)
    q = Frame(r[7], r[0]); wall(m, q, 0, q.L, z0, ze, c['brick']); wall(far, q, 0, q.L, z0, ze, c['brick']); [arch_pane(m, q, u - 0.55, u + 0.55, s, y, 0.45, c['glass'], v=0.04, seg=4) for u in (q.L * j / 4 for j in (1, 2, 3)) for s, y in ((1.5, 3.4), (F2 + 0.75, 7.6))]
    for mm in (m, far):
        hip_roof(mm, f, 0, L, -D, 0, ze, zr - ze, c['tile'], 0.7, (True, True), soffit='#8c8a84' if mm is m else None); q = Frame(r[2], r[3]); hip_roof(mm, q, 0, q.L, -8.0, 0, ze, zr - ze - 0.9, c['tile'], 0.5, (True, True), soffit=None)
    block(m, f, D / 2 + 0.6, L - D / 2 - 0.6, zr - 0.08, zr + 0.22, c['ridge'], -D / 2 + 0.18, -D / 2 - 0.18, faces='f+lrb'); sl = (zr - ze) / (D / 2 + 0.7)
    for u0, u1 in ((3.5, a - 2.5), (b + 2.5, L - 3.5)):  # the small vents in the roof
        n = round((u1 - u0) / 7)
        for i in range(n + 1): u = u0 + (u1 - u0) * i / n; v = -1.2; z = ze + sl * (0.7 - v) + 0.02; e = 0.7 / sl; m.face(c['white'], [f.at(u - 0.95, v, z), f.at(u + 0.95, v, z), f.at(u, v, z + 0.7)]); m.face(c['dark'], [f.at(u - 0.6, v + 0.02, z + 0.08), f.at(u + 0.6, v + 0.02, z + 0.08), f.at(u, v + 0.02, z + 0.52)]); [m.face(c['tile'], t) for t in ([f.at(u - 1.1, v + 0.1, z - 0.05), f.at(u, v + 0.1, z + 0.76), f.at(u, v - e, z + 0.76)], [f.at(u, v + 0.1, z + 0.76), f.at(u + 1.1, v + 0.1, z - 0.05), f.at(u, v - e, z + 0.76)])]
    # ---- the towers
    for t0 in (a, b - T):
        t1 = t0 + T; g = f.sub(t0, t1, vt); mid = T / 2; wall(m, g, 0, T, z0, 0.7, c['plinth'], 0.08); wall(far, g, 0, T, z0, zt - 0.9, c['brick'])
        row(g, 0, mid, 1, 1.0, 1.4, 3.3, 0.5, 0.7, F2 - 0.2, seg=6, ring=True); row(g, mid, T, 1, 1.0, 1.4, 3.3, 0.5, 0.7, F2 - 0.2, seg=6, ring=True)  # a pair below
        row(g, 0, T, 1, 1.7, F2 + 0.55, 8.6, 0.35, F2 - 0.2, zs - 0.6, seg=6, ring=True, nz=6); zw = zs + 0.95; arch_wall(m, g, 0, T, zw, zt - 1.7, mid - 1.25, mid + 1.25, zw, 1.25, c['brick'], deep=0.22, seg=8, ring=c['stone'], rw=0.3, rv=0.05); arch_pane(m, g, mid - 1.25, mid + 1.25, zw, zw, 1.25, c['glass'], v=-0.2, seg=8); wall(m, g, 0, T, zs - 0.6, zw, c['brick'])
        for u in (-0.42, 0.42): wall(m, g, mid + u - 0.05, mid + u + 0.05, zw, zw + 1.15, c['white'], -0.15)
        wall(m, g, mid - 1.25, mid + 1.25, zw + 0.5, zw + 0.58, c['white'], -0.15); wall(m, g, 0.0, T, zw - 0.25, zw, c['stone'], 0.06)
        [wall(far, g, *q, c['far'], 0.08) for q in ((mid - 1.6, mid - 0.4, 1.4, 3.8), (mid + 0.4, mid + 1.6, 1.4, 3.8), (mid - 0.85, mid + 0.85, F2 + 0.5, 9.0), (mid - 1.1, mid + 1.1, zw, zw + 1.0))]
        for y0, y1, w in ((F2 - 0.3, F2, 0.1), (zs - 0.6, zs - 0.35, 0.12), (zs - 0.35, zs, 0.4)): block(m, g, -w, T + w, y0, y1, c['stone'] if w < 0.3 else c['dark_stone'], w, -vt - 5.5, faces='flr+-')
        block(far, g, 0, T, zs - 0.5, zs, c['dark_stone'], 0.3, 0, faces='f+')
        for u, s in ((0, -1), (T, 1)):  # side walls down to the wing and the roof
            q = Frame(g.at(0, -vt - 5.5)[:2], g.at(0, 0)[:2]) if s < 0 else Frame(g.at(T, 0)[:2], g.at(T, -vt - 5.5)[:2]); [wall(mm, q, 0, q.L, z0, zt - 0.9, c['brick']) for mm in (m, far)]; e = q.L - 2.6 if s < 0 else 2.6
            arch_pane(m, q, e - 0.9, e + 0.9, zw, zw, 0.9, c['glass'], v=0.03, seg=6); arch_ring(m, q, e - 0.9, e + 0.9, zw, 0.9, c['stone'], 0.25, 0.05, 6, thick=0.05)
        q = Frame(g.at(T, -vt - 5.5)[:2], g.at(0, -vt - 5.5)[:2]); [wall(mm, q, 0, T, ze - 0.5, zt - 0.9, c['brick']) for mm in (m, far)]
        A = [g.at(0, 0)[:2], g.at(T, 0)[:2], g.at(T, -vt - 5.5)[:2], g.at(0, -vt - 5.5)[:2]]; A = [A[0], A[3], A[2], A[1]][::-1]; ring_band(m, A, zt - 1.75, zt - 1.45, c['stone'], 0.18, r_in=0.1); ring_band(m, A, zt - 1.45, zt - 1.2, c['dark_stone'], 0.5, r_in=0.1); ring_band(far, A, zt - 1.6, zt - 1.2, c['dark_stone'], 0.4, r_in=0.1)
        for mm in (m, far): mm.polygon(c['dark'], A, zt - 0.95)
        # the parapet: brick, raised in a flat curve in the middle, with a stone edge
        top = [(0, zt - 0.75), (T * 0.2, zt - 0.75)] + arch(T * 0.2, T * 0.8, zt - 0.62, 0.62, 6) + [(T * 0.8, zt - 0.75), (T, zt - 0.75)]
        for mm, G in ((m, top), (far, [(0, zt - 0.75), (T * 0.25, zt - 0.5), (T / 2, zt), (T * 0.75, zt - 0.5), (T, zt - 0.75)])):
            for v, s in ((0, 1), (-0.35, -1)) if mm is m else ((0, 1),):
                for (p, y), (p2, y2) in zip(G, G[1:]):
                    if p2 - p < 1e-6: continue
                    Q = [g.at(p, v, zt - 1.2), g.at(p2, v, zt - 1.2), g.at(p2, v, y2), g.at(p, v, y)]; mm.quad(c['brick'], *(Q if s > 0 else Q[::-1]))
        for (p, y), (p2, y2) in zip(top, top[1:]):
            if p2 - p < 1e-6: continue
            m.quad(c['dark_stone'], g.at(p, 0.14, y - 0.14), g.at(p2, 0.14, y2 - 0.14), g.at(p2, 0.14, y2 + 0.06), g.at(p, 0.14, y + 0.06)); m.quad(c['dark_stone'], g.at(p, 0.14, y + 0.06), g.at(p2, 0.14, y2 + 0.06), g.at(p2, -0.4, y2 + 0.06), g.at(p, -0.4, y + 0.06))
        for u in (0, T): block(m, g, u, u + 0.35, zt - 1.2, zt - 0.75, c['brick'], 0, -vt - 5.5, faces='lr+') if u == 0 else block(m, g, u - 0.35, u, zt - 1.2, zt - 0.75, c['brick'], 0, -vt - 5.5, faces='lr+')
    # ---- between them: three arches, the balcony, three windows, the frieze with the name, the gable
    g = f.sub(a + T, b - T, 1.15); w = g.L; s = w / 3; ya = 2.55; R = s / 2 - 0.42
    for i in range(3):
        p = s * i; arch_wall(m, g, p, p + s, 0.35, F2 - 0.45, p + s / 2 - R, p + s / 2 + R, ya, R, c['brick'], deep=0.5, seg=8, ring=c['stone'], rw=0.34, rv=0.08); wall(m, g, p + s / 2 - R, p + s / 2 + R, 0.35, ya + R, c['dark'], -2.4); arch_pane(m, g, p + s / 2 - 0.95, p + s / 2 + 0.95, 0.35, ya - 0.1, 0.95, c['glass'], v=-2.35, seg=6); [wall(m, g, p + s / 2 + u - 0.05, p + s / 2 + u + 0.05, 0.35, ya + 0.75, c['white'], -2.3) for u in (-0.5, 0, 0.5)]
        wall(far, g, p + s / 2 - R * 0.9, p + s / 2 + R * 0.9, 0.35, ya + R * 0.8, c['dark'], 0.05)
    for u in (0, s, 2 * s, w): e0, e1 = max(0, u - 0.42), min(w, u + 0.42); block(m, g, e0, e1, 0.3, ya, c['stone'], 0.1, faces='flr'); block(m, g, e0 - (0.06 if e0 > 0 else 0), e1 + (0.06 if e1 < w else 0), ya - 0.25, ya, c['stone'], 0.18, faces='flr+-')
    m.polygon('#8b8d88', [g.at(*p)[:2] for p in ((0, 0), (0, -2.4), (w, -2.4), (w, 0))][::-1], 0.36); block(m, g, 0, w, z0, 0.36, c['plinth'], 0.5, 0, faces='f+'); m.quad(c['stone'], g.at(0, -2.4, F2 - 0.5), g.at(w, -2.4, F2 - 0.5), g.at(w, 0, F2 - 0.5), g.at(0, 0, F2 - 0.5))
    block(m, g, 0, w, F2 - 0.45, F2 - 0.1, c['stone'], 0.25, -1.2, faces='f+-'); balustrade(m, g, 0.05, w - 0.05, F2 - 0.1, 0.95, c['dark_stone'], v=0.1, t=0.22, step=0.42, post=s); wall(far, g, 0, w, z0, F2, c['brick']); wall(far, g, 0, w, F2 - 0.3, F2 + 0.6, c['dark_stone'], 0.1); q = g.sub(0, w, -1.0)
    row(q, 0, w, 3, 1.5, F2 + 0.35, 7.7, 0.35, F2 - 0.1, 9.35, seg=6, ring=True); wall(far, q, 0, w, F2, zs, c['brick']); [wall(far, q, s * (i + 0.5) - 0.75, s * (i + 0.5) + 0.75, F2 + 0.4, 8.0, c['far'], 0.06) for i in range(3)]
    band(m, q, 0, w, 9.35, 9.5, c['stone'], 0.14, False); wall(m, q, 0, w, 9.5, zs - 0.35, c['stone'], 0.05); wall(far, q, 0, w, 9.5, zs, c['stone'], 0.05); block(m, q, 0, w, zs - 0.35, zs, c['dark_stone'], 0.4, faces='f+-'); k.text('建國中學', q, w / 2, 9.72, 0.62, c['gold'], v=0.1, gap=1.3)
    zg = h('gable'); y1 = zg - 1.75; sh = 2.3; curve = [(w / 2 - (sh - (sh - w / 2) * (1 - t) ** 2.0 if 0 else sh + (w / 2 - sh) * (1 - t) ** 1.9), zs + (y1 - zs) * t) for t in (i / 7 for i in range(8))]; pts = curve + [(w - u, y) for u, y in curve[::-1]]
    for mm in (m, far): mm.face(c['brick'], [q.at(u, 0.02, y) for u, y in pts[::-1]]); mm.face(c['brick'], [q.at(u, -0.5, y) for u, y in pts])
    for E in (curve, [(w - u, y) for u, y in curve]):  # the stone edge along the curved sides
        for (u, y), (u2, y2) in zip(E, E[1:]):
            l = math.hypot(u2 - u, y2 - y); nx, ny = -(y2 - y) / l, (u2 - u) / l; e = 1 if ny > 0 else -1; nx, ny = nx * e, ny * e; i0, i1, o0, o1 = (u - nx * 0.18, y - ny * 0.18), (u2 - nx * 0.18, y2 - ny * 0.18), (u + nx * 0.16, y + ny * 0.16), (u2 + nx * 0.16, y2 + ny * 0.16); Q = [q.at(i0[0], 0.16, i0[1]), q.at(i1[0], 0.16, i1[1]), q.at(o1[0], 0.16, o1[1]), q.at(o0[0], 0.16, o0[1])]; right = E is not curve
            m.quad(c['stone'], *(Q[::-1] if right else Q)); Q = [q.at(o0[0], 0.16, o0[1]), q.at(o1[0], 0.16, o1[1]), q.at(o1[0], -0.55, o1[1]), q.at(o0[0], -0.55, o0[1])]; m.quad(c['stone'], *(Q[::-1] if right else Q))
    block(m, q, w / 2 - sh - 0.3, w / 2 + sh + 0.3, y1, y1 + 0.25, c['dark_stone'], 0.35, -0.6, faces='flrb+-'); block(m, q, w / 2 - sh + 0.25, w / 2 + sh - 0.25, y1 + 0.25, y1 + 0.75, c['brick'], 0.05, -0.5, faces='flrb'); block(m, q, w / 2 - sh, w / 2 + sh, y1 + 0.75, y1 + 0.95, c['dark_stone'], 0.35, -0.6, faces='flrb+-')
    tri = [(w / 2 - sh, y1 + 0.95), (w / 2 + sh, y1 + 0.95), (w / 2, zg)]; m.face(c['brick'], [q.at(u, 0.05, y) for u, y in tri]); m.face(c['brick'], [q.at(u, -0.5, y) for u, y in tri[::-1]]); block(far, q, w / 2 - sh, w / 2 + sh, y1, y1 + 0.9, c['dark_stone'], 0.2, -0.5, faces='flrb+'); far.face(c['brick'], [q.at(u, 0.05, y) for u, y in tri]); far.face(c['brick'], [q.at(u, -0.5, y) for u, y in tri[::-1]])
    for (u, y), (u2, y2) in ((tri[0], tri[2]), (tri[2], tri[1])): m.quad(c['dark_stone'], q.at(u, 0.35, y), q.at(u2, 0.35, y2), q.at(u2, 0.35, y2 + 0.2), q.at(u, 0.35, y + 0.2)); m.quad(c['dark_stone'], q.at(u, 0.35, y + 0.2), q.at(u2, 0.35, y2 + 0.2), q.at(u2, -0.6, y2 + 0.2), q.at(u, -0.6, y + 0.2))
    for mm in (m, far):  # the roof behind the gable
        A = lambda u, v, y: q.at(u, v, y); y = zs + 1.7; mm.quad(c['tile'], A(0, -0.5, zs), A(w / 2, -0.5, y), A(w / 2, -6.2, y), A(0, -6.2, zs)); mm.quad(c['tile'], A(w / 2, -0.5, y), A(w, -0.5, zs), A(w, -6.2, zs), A(w / 2, -6.2, y)); B = Frame(q.at(w, -6.2)[:2], q.at(0, -6.2)[:2]); wall(mm, B, 0, w, ze, zs, c['brick']); mm.face(c['brick'], [B.at(0, 0, zs), B.at(w, 0, zs), B.at(w / 2, 0, y)])
    x, y, _ = f.at(L / 2, 16.0); S.planter(m, x, y, k.ground(x, y), 4.6, 0.6, '#9a5a45', '#4f6f3c', 14)
    # ---------- the gate on 南海路: two brick pillars, the white board, the beam with the name, smaller gates left and right
    r = P['w1087821817']; q = Frame(r[2], r[3]); G = q.L; dp = math.dist(r[1], r[2]); g = k.ground(*q.at(G / 2)[:2]); u0, u1, zt = k.v('gate.under') + g, k.v('gate.top') + g, G / 2; cw = rec['gates'][0]['opening']['v']; pw = k.v('gate.pillar')
    for mm in (m, far): block(mm, q, 0, G, u0, u1, c['board'], 0, -dp, faces='flr+-b')
    v0 = -dp / 2
    for e in (-1, 1):
        p0, p1 = sorted((zt + e * cw / 2, zt + e * (cw / 2 + pw)))
        for mm in (m, far): block(mm, q, p0, p1, g + 0.45, u0, c['gate_brick'], v0 + pw / 2, v0 - pw / 2, faces='flrb'); block(mm, q, p0 - 0.05, p1 + 0.05, g - 0.4, g + 0.45, c['dark'], v0 + pw / 2 + 0.05, v0 - pw / 2 - 0.05, faces='flrb+')
        k.solid([q.at(p0, v0 - pw / 2)[:2], q.at(p1, v0 - pw / 2)[:2], q.at(p1, v0 + pw / 2)[:2], q.at(p0, v0 + pw / 2)[:2]], 5)
        i = p0 if e > 0 else p1; at = lambda v, y: q.at(i - e * 0.12, v, y)  # the big leaves, open to the inside
        for A, B in ((0.15, 0.3), (1.0, 1.1), (2.2, 2.35)): m.quad(c['iron'], at(v0 - 0.7, g + A), at(v0 - 3.9, g + A), at(v0 - 3.9, g + B), at(v0 - 0.7, g + B)); m.quad(c['iron'], at(v0 - 3.9, g + A), at(v0 - 0.7, g + A), at(v0 - 0.7, g + B), at(v0 - 3.9, g + B))
        with m.fine(): [m.quad(c['iron'], at(v, g + 0.15), at(v - 0.07, g + 0.15), at(v - 0.07, g + 2.3), at(v, g + 2.3)) for v in (v0 - 0.7 - 3.2 * j / 11 for j in range(11))]
        o0 = zt + e * (cw / 2 + pw); o1 = zt + e * (cw / 2 + pw + 2.0); A, B = sorted((o0, o1))  # the small gate and its pillar
        for y in (0.15, 1.0, 1.9): block(m, q, A, B, g + y, g + y + 0.08, c['iron'], v0 + 0.03, v0 - 0.03, faces='fb+')
        with m.fine(): [block(m, q, A + 0.16 * j, A + 0.16 * j + 0.05, g + 0.1, g + 2.0, c['iron'], v0 + 0.02, v0 - 0.02, faces='fb') for j in range(1, 12)]
        A, B = sorted((o1, o1 + e * 1.0)); block(m, q, A, B, g - 0.4, g + 2.5, c['gate_brick'], v0 + 0.5, v0 - 0.5, faces='flrb'); block(m, q, A - 0.1, B + 0.1, g + 2.5, g + 3.0, c['board'], v0 + 0.6, v0 - 0.6, faces='flrb+-'); k.solid([q.at(A, v0 - 0.5)[:2], q.at(B, v0 - 0.5)[:2], q.at(B, v0 + 0.5)[:2], q.at(A, v0 + 0.5)[:2]], 2.6)
    block(m, q, zt - cw / 2, zt + cw / 2, u0 - 0.95, u0, c['board'], v0 + 0.25, v0 - 0.25, faces='fb-'); k.text('臺北市立建國高級中學', q, zt, u0 - 0.78, 0.55, c['gold'], v=v0 + 0.3)
    for a_, b_ in rec['line']['pattern']:  # solid brick walls beside the gate, with a pattern of darker triangles
        t = Frame(a_, b_); gz = lambda u, t=t: k.ground(*t.at(u)[:2]); S.fence(m, t, 0, t.L, gz, c['gate_brick'], c['iron'], 'wall', high=1.95, post_c=c['pattern']); S.fence(far, t, 0, t.L, gz, c['gate_brick'], c['iron'], 'wall', high=1.95, detail=0); k.solid([t.at(0, -0.3)[:2], t.at(t.L, -0.3)[:2], t.at(t.L, 0)[:2], t.at(0, 0)[:2]], 2.0)
    with m.fine():
        for a_, b_ in rec['line']['pattern']:
            t = Frame(a_, b_); n = max(1, round(t.L / 3.4)); y = k.ground(*t.at(t.L / 2)[:2]); [m.face(c['pattern'], [t.at(t.L * (i + 0.5) / n - 1.2, 0.03, y + 0.25), t.at(t.L * (i + 0.5) / n + 1.2, 0.03, y + 0.25), t.at(t.L * (i + 0.5) / n, 0.03, y + 1.6)]) for i in range(n)]
    for t in rec['gates'][1:]: x, y = t['at']; e = math.radians(t['az']); d = (-math.cos(e), math.sin(e)); S.gate_posts(m, k, Frame((x - d[0] * 8, y - d[1] * 8), (x + d[0] * 8, y + d[1] * 8)), t['opening']['v'], c['gate_brick'], c['board'], h=2.3, s=0.6, leaf=c['iron'], g=k.ground(x, y))
    campus(k, rec, skip=('w202768775', 'w1087821817', 'w1097326377'), near_max=k.v('near_max'), far_max=595, gates=False, C=colours(k))
