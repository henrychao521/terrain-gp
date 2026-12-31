"""聖家堂: a white hall whose front leans in towards the top and is filled with a lattice, two lower arms, and a thin brown bell tower standing by itself at the street."""
import math
from ..core import Frame, arch_pane, arch_ring, block, wall
from ..roofs import gable_roof

def build(k, rec, o):
    WH, BR, DK, LA, SL, TW, CR, RO, DO, BL = (k.v('colours.' + c) for c in ('white', 'frame', 'dark', 'lattice', 'pilaster', 'tower', 'cross', 'roof', 'door', 'blue')); m, far = k.near, k.far; H = lambda n: k.v('heights.' + n); z0 = k.foot
    F = Frame(o.parts['nave'][0], o.parts['nave'][1]); L = F.L; D = max(-F.uv(*p)[1] for p in o.parts['nave']); e, r = H('eave'), H('ridge'); lean = k.v('lean'); P = F.at; mid = L / 2
    top = lambda u: e + (r - e) * (1 - abs(u - mid) / (mid - lean)) if lean <= u <= L - lean else e
    # ---------- the hall: side walls leaning in, a flat gable roof with a thin dark edge
    for g in (m, far):
        g.face(WH, [P(0, 0, z0), P(L, 0, z0), P(L - lean, 0, e), P(mid, 0, r), P(lean, 0, e)]); g.face(WH, [P(L, -D, z0), P(0, -D, z0), P(lean, -D, e), P(mid, -D, r), P(L - lean, -D, e)])
        g.quad(WH, P(0, -D, z0), P(0, 0, z0), P(lean, 0, e), P(lean, -D, e)); g.quad(WH, P(L, 0, z0), P(L, -D, z0), P(L - lean, -D, e), P(L - lean, 0, e))
        ov = 0.7; a, b = lean - 0.8, L - lean + 0.8; ez = e - 0.8 * (r - e) / (mid - lean)
        g.quad(RO, P(a, ov, ez + 0.3), P(mid, ov, r + 0.3), P(mid, -D, r + 0.3), P(a, -D, ez + 0.3)); g.quad(RO, P(mid, ov, r + 0.3), P(b, ov, ez + 0.3), P(b, -D, ez + 0.3), P(mid, -D, r + 0.3))
        g.quad(BR, P(a, ov, ez), P(mid, ov, r), P(mid, ov, r + 0.32), P(a, ov, ez + 0.32)); g.quad(BR, P(mid, ov, r), P(b, ov, ez), P(b, ov, ez + 0.32), P(mid, ov, r + 0.32))
    for u, s in ((a, 1), (b, -1)):
        q = [P(u, -D, ez), P(u, ov, ez), P(u, ov, ez + 0.3), P(u, -D, ez + 0.3)]; m.face(RO, q if s > 0 else [q[1], q[0], q[3], q[2]])
        t = [P(u, -D, ez), P(u + s * 0.9, -D, e), P(u + s * 0.9, 0, e), P(u, ov, ez)]; m.face('#5a514a', t if s < 0 else t[::-1])
    m.face('#5a514a', [P(a, 0, ez), P(mid, 0, r), P(mid, ov, r), P(a, ov, ez)]); m.face('#5a514a', [P(mid, 0, r), P(b, 0, ez), P(b, ov, ez), P(mid, ov, r)])
    # the brown edges of the front: slabs that follow the leaning walls
    for s in (0, 1):
        x = (lambda u: u) if not s else (lambda u: L - u); q = [P(x(-0.35), 0.55, z0), P(x(0.35), 0.55, z0), P(x(lean + 0.35), 0.55, e), P(x(lean - 0.35), 0.55, e)]; o_ = [P(x(-0.35), -0.6, z0), P(x(-0.35), 0.55, z0), P(x(lean - 0.35), 0.55, e), P(x(lean - 0.35), -0.6, e)]; i_ = [P(x(0.35), 0.55, z0), P(x(0.35), 0, z0), P(x(lean + 0.35), 0, e), P(x(lean + 0.35), 0.55, e)]
        for g in (m, far): [g.face(BR, w if not s else w[::-1]) for w in (q, o_, i_)[:3 if g is m else 1]]
    # ---------- the lattice: upright ribs that swing to and fro, so that lozenges stand open between them
    z1, z2 = H('lattice_low'), H('lattice_top'); u1, u2 = k.v('lattice.from'), L - k.v('lattice.from'); n = k.v('lattice.ribs'); w = (u2 - u1) / n; N = 9; dz = (z2 - z1) / N; edge = lambda u: min(z2, top(u) - 1.1)
    for g in (m, far): g.quad(LA, P(u1, 0.05, z1), P(u2, 0.05, z1), P(u2, 0.05, z2), P(u1, 0.05, z2))
    for i in range(n + 1):
        s = 1 if i % 2 else -1; c = u1 + w * i
        for j in range(N):
            a_, b_ = (s if j % 2 else -s) * w * 0.27, (s if (j + 1) % 2 else -s) * w * 0.27; m.quad(WH, P(c + a_ - 0.09, 0.16, z1 + dz * j), P(c + a_ + 0.09, 0.16, z1 + dz * j), P(c + b_ + 0.09, 0.16, z1 + dz * (j + 1)), P(c + b_ - 0.09, 0.16, z1 + dz * (j + 1)))
        if i % 3 == 0: wall(far, F, c - 0.2, c + 0.2, z1, z2, WH, 0.12)
    for f_, v in ((m, 0.24), (far, 0.2)): wall(f_, F, mid - 0.16, mid + 0.16, z2 - 6.3, z2 - 0.5, '#e6e4de', v); wall(f_, F, mid - 1.5, mid + 1.5, z2 - 2.6, z2 - 2.28, '#e6e4de', v)
    # ---------- three arched doors under a canopy that waves over them
    dw = k.v('doors.width'); step = k.v('doors.spacing'); zc = H('canopy')
    for i, c in ((-1, DO), (0, BL), (1, DO)):
        u = mid + i * step; arch_ring(m, F, u - dw / 2, u + dw / 2, 2.1, dw / 2, '#c8c2b5', w=0.2, v=0.12, seg=8); arch_pane(m, F, u - dw / 2, u + dw / 2, 0.15, 2.1, dw / 2, c, v=0.08, seg=8); wall(m, F, u - 0.03, u + 0.03, 0.15, 2.3, '#c8c2b5', 0.12); wall(far, F, u - dw / 2, u + dw / 2, 0.15, 2.8, c, 0.08)
        A = [(u - step / 2 + step * j / 6, zc + 0.42 * math.sin(math.pi * j / 6)) for j in range(7)]
        for (p, y), (q, z) in zip(A, A[1:]): m.quad('#cfcac0', P(p, 2.0, y), P(q, 2.0, z), P(q, 2.0, z + 0.2), P(p, 2.0, y + 0.2)); m.quad('#d8d4cb', P(p, 2.0, y + 0.2), P(q, 2.0, z + 0.2), P(q, 0, z + 0.2), P(p, 0, y + 0.2)); m.quad('#8d877c', P(p, 0, y), P(q, 0, z), P(q, 2.0, z), P(p, 2.0, y))
    block(far, F, mid - 1.5 * step, mid + 1.5 * step, zc, zc + 0.5, '#cfcac0', 2.0)
    block(m, F, mid - 1.5 * step - 0.4, mid + 1.5 * step + 0.4, z0, 0.15, '#a9a49a', 2.4)
    # ---------- the dark upright strips on the sides of the hall
    n = k.v('strips')
    for g, W in ((m, 0.42), (far, 0.5)):
        for i in range(n):
            if g is far and i % 2: continue
            v = -(1.6 + (D - 3.0) * i / (n - 1)); h = z0 + 0.8
            for s in (0, 1):
                x = (lambda z, d=0.06: lean * (z - z0) / (e - z0) - d) if not s else (lambda z, d=0.06: L - lean * (z - z0) / (e - z0) + d); q = [P(x(h), v - W / 2, h), P(x(h), v + W / 2, h), P(x(e - 0.4), v + W / 2, e - 0.4), P(x(e - 0.4), v - W / 2, e - 0.4)]; g.face(DK, q if not s else q[::-1])
    # ---------- the two arms
    A = o.parts['arms']; e2, r2 = H('arm_eave'), H('arm_ridge'); fr = [Frame(a, b) for a, b in zip(A, A[1:] + A[:1])]; long_ = max(fr, key=lambda f: f.L); Dp = max(-long_.uv(*p)[1] for p in A)
    for g in (m, far):
        for f in fr: wall(g, f, 0, f.L, z0, e2, WH)
    for g in (m, far): gable_roof(g, long_, 0, long_.L, -Dp, 0, e2, r2 - e2, RO, over=0.6, gable=WH)
    for f in fr:
        for u in (0.5, f.L - 0.5): block(m, f, u - 0.5, u + 0.5, z0, e2 - 0.1, SL, 0.12, faces='flr'); wall(far, f, u - 0.5, u + 0.5, z0, e2 - 0.1, SL, 0.1)
        n = max(1, round(f.L / 3.6))
        for i in range(1, n):
            u = f.L * i / n
            if 0.8 < u < f.L - 0.8 and not (f.n[0] > 0.8 and abs(F.uv(*f.at(u)[:2])[0] - mid) < mid + 0.3): wall(m, f, u - 0.16, u + 0.16, z0 + 0.6, e2 - 0.3, '#a6a29a', 0.06)
    # ---------- the bell tower: two slabs with a gap, a cross on top; a flat roofed shelter at its foot
    x, y = k.v('tower.at'); s = k.v('tower.width'); t, tip = H('tower'), H('cross'); f = Frame((x - F.d[0] * s / 2 + F.n[0] * s / 2, y - F.d[1] * s / 2 + F.n[1] * s / 2), (x + F.d[0] * s / 2 + F.n[0] * s / 2, y + F.d[1] * s / 2 + F.n[1] * s / 2)); yaw = f.yaw
    for g in (m, far): g.box(TW, x, y, z0, s, s, t - z0, yaw, faces='nesw+')
    for q in (f, Frame(f.at(s, 0), f.at(s, -s)), Frame(f.at(s, -s), f.at(0, -s)), Frame(f.at(0, -s), f.at(0, 0))):
        wall(m, q, s / 2 - 0.22, s / 2 + 0.22, 4.2, t - 0.9, '#3d3029', 0.05); [wall(m, q, s / 2 - 0.24, s / 2 + 0.24, z, z + 0.35, TW, 0.08) for z in (7.6, 11.4, 15.2)]
        with m.fine(): [wall(m, q, u - 0.05, u + 0.05, 4.2, t, '#8a7566', 0.05) for u in (0.12, s - 0.12)]
    for g in (m, far): g.box(CR, x, y, t, 0.2, 0.2, tip - t, yaw, faces='nesw+'); g.box(CR, x, y, tip - 1.75, 1.9, 0.18, 0.2, yaw)
    sh = f.sub(-2.6, s + 3.2, 1.5)
    for g in (m, far): block(g, sh, 0, sh.L, 3.35, 3.7, '#cfcabf', 0.0, -5.0, faces='flrb+-')
    for u, v in ((0.5, -0.5), (sh.L - 0.5, -0.5), (0.5, -4.5), (sh.L - 0.5, -4.5)): px, py, _ = sh.at(u, v); m.box('#8d877c', px, py, z0, 0.3, 0.3, 3.35 - z0, yaw, faces='nesw'); k.solid([(px - 0.2, py - 0.2), (px + 0.2, py - 0.2), (px + 0.2, py + 0.2), (px - 0.2, py + 0.2)], 3.3)
    k.solid([f.at(0, 0)[:2], f.at(s, 0)[:2], f.at(s, -s)[:2], f.at(0, -s)[:2]], t)
