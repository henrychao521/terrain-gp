"""臺北府城北門: a closed fort of stone below and thick red walls above, straight up to the eave; one curved tile roof with swallow-tail ridges. The front looks north."""
import math
from ..core import Frame, arch, arch_pane, arch_ring, arch_wall, band, block, courses, disc, pierced, wall
from ..parts_temple import saddle_roof, upturned_roof

def build(k, rec, o):
    m, far = k.near, k.far; S, SD, R, T, RI, FR, PL, DK, UN = (k.v('colours.' + c) for c in ('stone', 'joint', 'wall', 'tile', 'ridge', 'frame', 'plaque', 'dark', 'soffit')); zs, zw, zc, zr = k.v('stone_top'), k.v('eave'), k.v('wall_corner'), k.v('ridge'); z0 = k.foot
    front = max(range(4), key=lambda i: k.edge(i).n[1]); aw, ah = k.v('gate_arch.width'), k.v('gate_arch.height'); D = k.edge(front + 1).L
    hw = lambda q: zw + (zc - zw) * abs(q) ** 2.2  # the wall's head follows the hollow line of the eave
    for i in range(4):
        f = k.edge(i); L = f.L; c = L / 2; main = i % 2 == front % 2; J = [(0.45 * j, 0.45 * j + 0.05) for j in range(1, 12)]
        # stone: courses, the arch through the whole depth on the two long sides
        if main: arch_wall(m, f, 0, L, z0, zs, c - aw / 2, c + aw / 2, ah - aw / 2, aw / 2, S, 0, D / 2, '#5a5248', 12); arch_ring(m, f, c - aw / 2, c + aw / 2, ah - aw / 2, aw / 2, '#7f7768', 0.42, 0.07, 12); arch_ring(m, f, c - aw / 2 - 0.42, c + aw / 2 + 0.42, ah - aw / 2, aw / 2 + 0.42, '#8f8776', 0.14, 0.12, 12)
        else: wall(m, f, 0, L, z0, zs, S)
        courses(m, f, 0, L, J, [(c - aw / 2 - 0.55, c + aw / 2 + 0.55, z0, ah + 0.6)] if main else [], SD, 0.05)
        for j in range(11):  # upright joints
            with m.fine():
                n = int(L / 1.1); [wall(m, f, u, u + 0.04, 0.45 * j + 0.05, 0.45 * j + 0.45, SD, 0.05) for u in (L * (q + (0.25 if j % 2 else 0.75)) / n for q in range(n)) if not main or abs(u - c) > aw / 2 + 0.6 or 0.45 * j > ah + 0.6]
        # red wall
        H = [(c + s * k.v('window.offset') - k.v('window.width') / 2, c + s * k.v('window.offset') + k.v('window.width') / 2, *k.v('window.z')) for s in (-1, 1)] if main else []
        pierced(m, f, 0, L, zs, zw - 0.02, H, R, -0.05, 0.7, '#4a1a1c'); N = 8 if main else 1
        for q in range(N): a, b = 2 * q / N - 1, 2 * (q + 1) / N - 1; m.quad(R, f.at(L * q / N, -0.05, zw - 0.02), f.at(L * (q + 1) / N, -0.05, zw - 0.02), f.at(L * (q + 1) / N, -0.05, hw(b)), f.at(L * q / N, -0.05, hw(a)))
        for h in H:
            wall(m, f, *h, DK, -0.7)
            for a, b, p, q in ((h[0] - 0.2, h[0], h[2], h[3]), (h[1], h[1] + 0.2, h[2], h[3]), (h[0] - 0.2, h[1] + 0.2, h[3], h[3] + 0.12), (h[0] - 0.2, h[1] + 0.2, h[2] - 0.14, h[2])): wall(m, f, a, b, p, q, FR if b - a < 0.3 else '#7d7668', 0.02)
        if main:
            r, zz = k.v('round_window.radius'), k.v('round_window.z'); disc(m, f, c, zz, r, DK, 0.0, 16); disc(m, f, c, zz, r + 0.14, '#6a2426', 0.03, 16, r)
            if i == front: block(m, f, c - 1.35, c + 1.35, zs + 0.05, zs + 1.1, '#8b8474', 0.1); wall(m, f, c - 1.05, c + 1.05, zs + 0.22, zs + 0.93, PL, 0.16); k.text('門恩承', f, c, zs + 0.32, 0.52, '#c9b37c', 0.21, 0.12)
        else: arch_pane(m, f, c - 0.55, c + 0.55, zs + 0.5, zs + 1.7, 0.55, DK, 0.02, 8); arch_ring(m, f, c - 0.55, c + 0.55, zs + 1.7, 0.55, '#6a2426', 0.14, 0.06, 8)
        wall(far, f, 0, L, z0, zs, S); far.face(R, [f.at(0, -0.05, zs), f.at(L, -0.05, zs), f.at(L, -0.05, zc)] + ([f.at(c + c * q, -0.05, hw(q)) for q in (0.5, 0, -0.5)] if main else []) + [f.at(0, -0.05, zc)])
        if main:
            far.face('#2b2622', [f.at(c - aw / 2, 0.05, 0.0), f.at(c + aw / 2, 0.05, 0.0)] + [f.at(u, 0.05, z) for u, z in arch(c - aw / 2, c + aw / 2, ah - aw / 2, aw / 2, 6)[::-1]]); [wall(far, f, *h, DK, 0.02) for h in H]; disc(far, f, c, k.v('round_window.z'), 0.7, DK, 0.02, 8)
    f = k.edge(front); ov = k.v('overhang'); B = D / 2 + ov
    z = zw + 0.25; w = k.v('middle'); kw = dict(over=ov, gable=0.42, inset=k.v('ridge_inset'), lift=0.12, bow=zc - zw, rbow=0.5, flare=0.12, sag=1.12, gable_c='#93897b', follow=1.0, ridge=RI, rw=0.3, tail=1.5, edge='#a8583a', eh=0.22, soffit=UN)
    upturned_roof(m, f, 0, f.L, -D, 0, z, zr - z - 0.45, k.v('colours.tile_tint'), nu=12, nt=5, mat='tile_orange', rh=0.6, corner=0.4, horn=0.7, **kw)
    upturned_roof(far, f, 0, f.L, -D, 0, z, zr - z - 0.45, T, nu=4, nt=2, ns=2, rh=0.6, corner=0.4, **kw)
    for q, mat, c in ((m, 'tile_orange', k.v('colours.tile_tint')), (far, None, T)):  # the raised middle of the roof
        saddle_roof(q, f, f.L / 2 - w, f.L / 2 + w, -D, 0, z + 0.1, zr - z, c, over=ov, side=0.1, sag=1.12, bow=0.35, nu=4 if mat else 2, nt=4 if mat else 2, low=0.22, mat=mat, ridge=RI, rw=0.32, rh=0.7, tail=2.1, edge='#a8583a', eh=0.3, wall_c=RI, skirt=z + 0.6, verge=0.45)
