"""南門大樓 (南門市場 and 中正區行政中心): a white grid with glass and staggered brown panels, a glass fold cut out of the corner towards 愛國西路, and the white
frame running on over the cut. The height is not settled (data/civic/own/nanmen.json, "eave" and "top")."""
import math
from ..core import (GLASS, Frame, area, band, block, ccw, wall)
from ..parts_service import thin, walls_of

def build(k, rec, o):
    WH, BR, GL, DK, GY, ST, RO, GR, SG, PL = (k.v('colours.' + c) for c in ('frame', 'panel', 'glass', 'dark', 'grey', 'stone', 'roof', 'garden', 'sign', 'plinth')); m, far = k.near, k.far
    base, z11, ZT = k.v('levels.base'), k.v('levels.floor12'), k.v('levels.frame_top'); z0 = k.foot; fh = (z11 - base) / 9; Z = [base + fh * i for i in range(10)] + [ZT - 0.45]
    t = o.parts[rec['parts'][0]['id']]; S_, E_, V_, N_, NW = o[4], o[6], t[15], o[9], o[10]; A = o[8]  # south corner, east corner of the cut, its inner corner, north corner; A: where the lower glass boxes meet the right hand wall
    q = lambda i, j: (int(k.pick(1 << 16, f'p{i}:{j}')) / 65536)  # the panels are staggered irregularly

    def grid(fr, seed, step, gap=None, grey=False):
        """the white grid: ten rows, brown panels and white posts that change place from row to row"""
        L = fr.L
        with m.using(GLASS): wall(m, fr, 0, L, base, ZT, GL)
        wall(far, fr, 0, L, base, ZT, GL)
        for i, z in enumerate(Z):
            block(m, fr, 0, L, z - 0.16, z + 0.16, WH, 0.32, faces='f+-'); wall(far, fr, 0, L, z - 0.2, z + 0.2, WH, 0.12)
        block(m, fr, 0, L, ZT - 0.6, ZT, WH, 0.4, -0.5, faces='f+-b')
        for u in (0.2, L - 0.2): block(m, fr, u - 0.2, u + 0.2, base, ZT, WH, 0.4, faces='flr'); wall(far, fr, u - 0.2, u + 0.2, base, ZT, WH, 0.16)
        n = round(L / step); w = L / n
        for i in range(10):
            a, b = Z[i] + 0.16, Z[i + 1] - 0.16
            for j in range(n):
                u = min(max(w * (j + 0.2 + 0.5 * (i % 2) + 0.42 * q(seed + i, j)), 1.2), L - 1.3); p = 0.62 + 0.25 * q(seed + i, j + 40); wall(m, fr, u - p, u + p, a, b, BR, 0.14); wall(m, fr, u + p + 0.25, u + p + 0.43, a, b, WH, 0.24)
                if (i + j) % 2 == 0: wall(far, fr, u - 1.2, u + 1.2, a, b, BR, 0.08)
                if grey and i < 7 and j % 2 == 0 and u + p + 0.45 < L - 1.6: wall(m, fr, u + p + 0.45, min(u + w - p, L - 0.4), a, b, GY, 0.07)
        with m.fine():
            c = round(L / 1.25)
            for j in range(1, c): u = L * j / c; wall(m, fr, u - 0.03, u + 0.03, base, ZT - 0.6, '#8f98a0', 0.05)
    R, N = Frame(S_, E_), Frame(N_, NW)
    grid(R, 100, 5.0); grid(N, 300, 4.1, grey=True)

    # ---------- the cut in the corner: two walls, a glass box between them at two heights
    def glazed(fr, u0, u1, a, b, n, v=0.0, c=GL, rails=1.35, pale=0):
        with m.using(GLASS): wall(m, fr, u0, u1, a, b, c, v)
        with m.fine():
            for i in range(n + 1): u = u0 + (u1 - u0) * i / n; u = min(max(u, u0 + 0.04), u1 - 0.04); wall(m, fr, u - 0.04, u + 0.04, a, b, '#a9b2b8', v + 0.06)
            r = max(1, round((b - a) / rails)); [wall(m, fr, u0, u1, a + (b - a) * i / r - 0.03, a + (b - a) * i / r + 0.03, '#8f98a0', v + 0.05) for i in range(1, r)]
        for i in range(pale):  # the lighter printed panes
            u = u0 + (u1 - u0) * (0.08 + 0.75 * q(700 + pale, i)); z = a + (b - a) * (0.1 + 0.7 * q(800 + pale, i)); wall(m, fr, u, min(u + 1.9, u1), z, min(z + 1.4, b), '#a4adb4', v + 0.045)
        wall(far, fr, u0, u1, a, b, c, v)
    LW, RW, BX = Frame(E_, V_), Frame(V_, N_), Frame(E_, A); ua = RW.uv(*A)[0]; Lr = RW.L; z_can = 5.2; b0, b1, b2 = k.v('levels.box_low'), k.v('levels.box_foot'), k.v('levels.box_top')
    glazed(LW, 0, LW.L, b2, ZT - 0.6, 8, c=DK); glazed(RW, 0, ua, b2, ZT - 0.6, 8, c=DK); glazed(RW, ua, Lr, Z[7], ZT - 0.6, 8, pale=8)
    glazed(LW, 0, LW.L, b0, b1, 8, c='#23282e'); glazed(RW, 0, ua, b0, b1, 8, c='#23282e')
    glazed(BX, 0, BX.L, b1, b2, 14, pale=14); glazed(BX, 0, BX.L, z0, b0, 14, pale=6)
    tri = [E_, A, V_]; tri = tri if area([tuple(p) for p in tri]) > 0 else tri[::-1]
    for g in (m, far): g.polygon('#8d9196', tri, b2); g.polygon('#8d9196', tri, b0); g.polygon('#2b2522', tri, b1, up=False)
    for z in (b1, b2, b0): block(m, BX, 0, BX.L, z - 0.12, z + 0.06, WH, 0.12, faces='f+-')
    glazed(RW, ua, Lr, Z[3], Z[5] + 1.2, 8, pale=9); glazed(RW, ua, Lr, z_can, Z[1] + 1.1, 8, pale=9); 
    for a, b, fl in ((Z[5] + 1.2, Z[7], Z[5]), (Z[1] + 1.1, Z[3], Z[1])):  # the open terraces with brown fins
        dp = 3.0; P = RW.at; wall(m, RW, ua, Lr, fl, b, '#2a2725', -dp); wall(far, RW, ua, Lr, a, b, '#3a2f29', -0.5); m.quad(BR, P(ua, -dp, b), P(Lr, -dp, b), P(Lr, 0, b), P(ua, 0, b)); m.quad('#77716a', P(ua, 0, fl), P(Lr, 0, fl), P(Lr, -dp, fl), P(ua, -dp, fl)); wall(m, RW, ua, Lr, fl, a, GL, -0.1) if False else None
        wall(m, Frame(P(ua, 0), P(ua, -dp)), 0, dp, fl, b, BR); wall(m, Frame(P(Lr, -dp), P(Lr, 0)), 0, dp, fl, b, BR)
        for i, (u, hi) in enumerate(((0.04, 1), (0.14, 0), (0.3, 1), (0.42, 0), (0.52, 1), (0.66, 0), (0.76, 2), (0.94, 2))):
            c = ua + (Lr - ua) * u; z = (a, a + (b - a) * 0.55) if hi == 0 else ((a + b) / 2 - 0.4, b) if hi == 1 else (a, b); block(m, RW, c, min(c + 0.95, Lr), *z, BR, 0.05, -0.35, faces='flr'); wall(far, RW, c, min(c + 0.95, Lr), *z, BR, 0.05)
    for z in (Z[1] + 1.1, Z[3], Z[5] + 1.2, Z[7]): block(m, RW, ua, Lr, z - 0.1, z + 0.1, WH, 0.14, faces='f+-')
    # the entrance under a grey canopy, and the corner post
    block(m, RW, ua - 0.5, Lr + 1.5, z_can - 0.9, z_can, '#6d7278', 2.6); wall(m, RW, ua, Lr, z0, z_can - 0.9, '#33383c', -2.0); m.quad('#3c3a38', RW.at(ua, -2, z_can - 0.95), RW.at(Lr, -2, z_can - 0.95), RW.at(Lr, 0, z_can - 0.95), RW.at(ua, 0, z_can - 0.95)); wall(far, RW, ua, Lr, z0, z_can, '#3b3f43'); wall(m, RW, ua, Lr, z0, 0.25, PL, 0.0)
    wall(m, Frame(RW.at(ua, 0), RW.at(ua, -2)), 0, 2, z0, z_can, GY); wall(m, Frame(RW.at(Lr, -2), RW.at(Lr, 0)), 0, 2, z0, z_can, GY)
    for f, u in ((RW, Lr - 0.2), (N, 0.2)): block(m, f, u - 0.2, u + 0.2, z0, ZT, WH, 0.4, faces='flr'); wall(far, f, u - 0.2, u + 0.2, z0, ZT, WH, 0.18)
    block(m, LW, -0.02, 0.4, z0, ZT, WH, 0.2, faces='flr'); wall(far, LW, 0, 0.4, z0, ZT, WH, 0.1)
    # the frame over the cut: a beam from corner to corner, beams along the fold, brown slats across part of it
    B = Frame(E_, N_)
    for g in (m, far): block(g, B, 0, B.L, ZT - 0.85, ZT, WH, 0.25, -0.35, faces='fb+-')
    for f in (LW, RW): block(m, f, 0, f.L, ZT - 0.75, ZT - 0.1, WH, 0.75, 0.3, faces='fb+-')
    e = B.at(B.L * 0.72); lv = [E_, e[:2], V_]; lv = lv if area([tuple(p) for p in lv]) > 0 else lv[::-1]
    for g in (m, far): g.polygon('#5a3b2b', lv, ZT - 0.3); g.polygon('#5a3b2b', lv, ZT - 0.45, up=False)
    with m.fine():
        for i in range(1, 26): s = i / 26; a = Frame(E_, e); p, r = a.at(a.L * s), (V_[0] + (e[0] - V_[0]) * s, V_[1] + (e[1] - V_[1]) * s); p = (E_[0] + (e[0] - E_[0]) * s, E_[1] + (e[1] - E_[1]) * s) ; r = (V_[0] + (e[0] - V_[0]) * s, V_[1] + (e[1] - V_[1]) * s); f = Frame(p, r); wall(m, f, 0.2, f.L - 0.2, ZT - 0.75, ZT - 0.45, BR); f = Frame(r, p); wall(m, f, 0.2, f.L - 0.2, ZT - 0.75, ZT - 0.45, BR)

    # ---------- the market below: glass set back under the grid, a long light board with the name
    P = R.at; L = R.L; wall(m, R, 0, L, 5.0, base - 0.16, '#3d464c'); wall(m, R, 0, L, z0, 5.0, '#39424a', -1.6); wall(m, R, 0, L, z0, 0.3, PL, 0.0); m.quad('#3c3a38', P(0, -1.6, 5.0), P(L, -1.6, 5.0), P(L, 0, 5.0), P(0, 0, 5.0)); m.quad(PL, P(0, 0, 0.3), P(L, 0, 0.3), P(L, -1.6, 0.3), P(0, -1.6, 0.3)); wall(far, R, 0, L, z0, base, '#3d464c'); wall(far, R, 9, 40, 3.6, 5.1, SG, 0.3)
    with m.fine(): [wall(m, R, L * i / 36 - 0.04, L * i / 36 + 0.04, 5.0, base - 0.2, '#7f8a90', 0.06) for i in range(1, 36)]
    for i in range(10): u = 1.2 + (L - 2.4) * i / 9; x, y, _ = P(u, -0.5); m.box(GY, x, y, z0, 0.7, 0.7, 5.0 - z0, R.yaw, faces='nesw')
    block(m, R, 0, L, 4.7, 5.0, '#6d7278', 2.2); block(m, R, 15.0, L - 2.0, 3.55, 5.05, SG, 2.4, 2.1, faces='flr+-b'); k.text('南門市場', R.sub(15.0, L - 2.0, 2.4), (L - 17.0) / 2, 3.85, 0.95, c='#2a3a55', gap=0.5)
    # north face below the grid
    wall(m, N, 0, N.L, z0, base - 0.16, GY); wall(far, N, 0, N.L, z0, base, GY)
    for i in range(3): u = 2.0 + i * 4.6; wall(m, N, u, u + 3.2, 4.3, 7.8, '#3d464c', 0.06); wall(m, N, u, u + 3.2, 0.5, 3.4, '#50585c', 0.06)

    # ---------- the sides away from the big roads: plain grey tile with rows of windows; the two storey rear part
    r = [NW, *t[1:12]]; back = [Frame(a, b) for a, b in zip([tuple(p) for p in thin([t[0], *t[1:13]], 0.2)], [tuple(p) for p in thin([t[0], *t[1:13]], 0.2)][1:])]; back += [Frame(o[3], S_)] if math.dist(back[-1].at(back[-1].L)[:2], S_) > 0.5 else []
    for f in back:
        lo = z0 if math.dist(f.at(f.L / 2)[:2], ((o[3][0] + o[4][0]) / 2, (o[3][1] + o[4][1]) / 2)) < 8 else base - 0.5
        for g in (m, far): wall(g, f, 0, f.L, lo, ZT, ST)
        if f.L > 8:
            for i in range(9): wall(m, f, 1.5, f.L - 1.5, Z[i] + 0.95, Z[i] + 2.35, '#4a5258', 0.06); block(m, f, 1.3, f.L - 1.3, Z[i] + 2.35, Z[i] + 2.5, ST, 0.25, faces='f+-')
            wall(far, f, 1.5, f.L - 1.5, Z[0], Z[8] + 2.0, '#8d9498', 0.06)
    low = [Frame(o[10], o[0]), Frame(o[0], o[2]), Frame(o[2], o[3])]
    for f in low:
        for g in (m, far): wall(g, f, 0, f.L, z0, base, ST)
        for i in range(max(1, int(f.L / 6))): u = f.L * (i + 0.5) / max(1, int(f.L / 6)); wall(m, f, u - 1.8, u + 1.8, 5.2, 7.2, '#4a5258', 0.06); wall(m, f, u - 1.8, u + 1.8, 0.4, 3.2, '#6c7275', 0.06)
    for g in (m, far): g.polygon(RO, o, base, [])
    # roof: a little below the frame, with green beds and the machine house
    top = [tuple(p) for p in thin(t, 0.2)]; dk = ZT - 1.1
    for g in (m, far): g.polygon(RO, top, dk)
    h = Frame(S_, E_); mz = k.v('machine_house')
    for g in (m, far): block(g, h, 3, 20, dk, mz, ST, -13, -24, faces='flrb+'); 
    block(m, h, 24, 40, dk, dk + 2.0, '#9fa5a8', -17, -23, faces='flrb+'); m.polygon(GR, [h.at(u, v)[:2] for u, v in ((3, -9), (24, -9), (24, -2), (3, -2))], dk + 0.12); m.polygon(GR, [h.at(u, v)[:2] for u, v in ((28, -9), (38, -9), (38, -2), (28, -2))], dk + 0.12)
