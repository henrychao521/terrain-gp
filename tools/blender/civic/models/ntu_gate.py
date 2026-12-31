"""臺大校門: a low brick gate house with a bowed front, a wall with a small iron door and a stone post with a bronze lamp on either side, the cars passing outside
the posts. Behind it the west end of the royal palm avenue, tree by tree from the map. The flag is left out."""
import math
from ..core import Frame, band, block, pierced, wall, window
from ..parts_edge import fence, lantern, palm, rail

def build(k, rec, o):
    c = lambda n: k.v('colours.' + n); B, D, S, C, IR, H = c('brick'), c('brick_dark'), c('stone'), c('cope'), c('iron'), c('hedge'); m, far = k.near, k.far
    a, b = k.v('front'); x0, y0 = [(p + q) / 2 for p, q in zip(a, b)]; z = k.ground(x0, y0); fr = Frame(a, b, z); mid = fr.L / 2; w = k.v('block.width'); u0, u1 = mid - w / 2, mid + w / 2; ze, zb = k.v('eave'), k.v('bow_top'); dep = k.v('block.depth'); e = -0.4

    # the bow: straight in the middle, round at the sides
    bw, bo = k.v('block.bow_width') / 2, k.v('block.bow_out'); P = [(-bw, 0.12), (-bw * 0.93, bo * 0.52), (-bw * 0.66, bo * 0.84), (-bw * 0.3, bo), (bw * 0.3, bo), (bw * 0.66, bo * 0.84), (bw * 0.93, bo * 0.52), (bw, 0.12)]
    pts = [fr.at(mid + p, v)[:2] for p, v in P]; s, t = k.v('windows.sill'), k.v('windows.head'); ww = k.v('windows.width'); F = [Frame(p, q, z) for p, q in zip(pts, pts[1:])]
    for i, f in enumerate(F):
        H_ = [(f.L / 2 - ww / 2, f.L / 2 + ww / 2, s, t)] if i in (1, 3, 5) else []
        if i in (1, 5): H_ = [(f.L / 2 - 0.27, f.L / 2 + 0.27, s, t)]
        wall(m, f, 0, f.L, e, 0.75, S); pierced(m, f, 0, f.L, 0.75, zb - 0.3, H_, B, 0, 0.16, D); wall(m, f, 0, f.L, zb - 0.3, zb, C, 0.05); wall(far, f, 0, f.L, e, zb, B)
        for h in H_: window(m, f, *h, c('glass'), '#7d6a55', 1, 5, -0.14, 0.03); block(m, f, h[0] - 0.08, h[1] + 0.08, s - 0.12, s, C, 0.06); wall(far, f, h[0], h[1], s, t, c('glass'), 0.03)
        with m.fine():  # courses of the tiles
            for q in (0.95, 1.15, 2.9): wall(m, f, 0, f.L, q, q + 0.035, D, 0.012 if q < 2 else 0.05)
    lid = [(*p, z + zb) for p in pts]; m.face(C, lid); far.face(C, lid)
    f = F[3]; tw = 2.05; q = Frame(fr.at(mid - tw / 2, bo + 0.05)[:2], fr.at(mid + tw / 2, bo + 0.05)[:2], z); block(m, q, 0, tw, 2.98, 3.36, c('tablet'), 0.03, -0.45, faces='flr+-'); k.text('學大灣臺立國', q, tw / 2, 3.05, 0.25, '#b8923f', v=0.09, gap=0.28)

    # the block behind it and its steps up to the pole
    bx = [fr.at(u, v)[:2] for u, v in ((u0, 0.12), (u1, 0.12), (u1, -dep), (u0, -dep))]
    for i, (p, r) in enumerate(zip(bx, bx[1:] + bx[:1])):
        g = Frame(p, r, z); W = [] if i in (0, 2) else [(g.L * u - 0.5, g.L * u + 0.5, 1.2, 2.6) for u in ((0.28, 0.72))]; pierced(m, g, 0, g.L, e, ze - 0.35, W, B, 0, 0.15); [window(m, g, *h, c('glass'), None, v=-0.14) for h in W]; band(m, g, 0, g.L, ze - 0.35, ze, C, 0.06, turn=(1, 1)); wall(m, g, 0, g.L, ze - 0.62, ze - 0.55, D, 0.02); wall(far, g, 0, g.L, e, ze, B); wall(far, g, 0, g.L, ze - 0.35, ze, C, 0.04)
    for q in (m, far): q.polygon(C, bx, z + ze)
    yaw = fr.yaw; px, py, _ = fr.at(mid, -0.9)
    for q in (m, far): q.box(C, *fr.at(mid, -1.0)[:2], z + ze - 0.02, 3.1, 2.0, k.v('step1') - ze + 0.02, yaw, faces='nesw+'); q.box(S, *fr.at(mid, -1.0)[:2], z + k.v('step1'), 2.0, 1.4, k.v('step2') - k.v('step1'), yaw, faces='nesw+')
    zt = k.v('step2'); m.cyl(c('pole'), px, py, z + zt, 0.16, 0.35, 8, 0.1); m.cyl(c('pole'), px, py, z + zt + 0.35, 0.075, k.v('pole_top') - zt - 0.35, 6, 0.045); far.cyl(c('pole'), px, py, z + zt, 0.08, k.v('pole_top') - zt, 3)

    # the walls at its sides with the little iron doors, and the four stone posts
    hw, dw, dh = k.v('side_wall'), k.v('door.width'), k.v('door.height'); pw, ph = k.v('pillar.width'), k.v('pillar.height')
    for s0, s1, dm in ((0.0, u0, u0 * 0.47), (u1, fr.L, fr.L - u0 * 0.47)):
        op = (dm - dw / 2, dm + dw / 2, e, dh); g = fr
        for q, col in ((g, B), (Frame(fr.at(fr.L, -0.45)[:2], fr.at(0, -0.45)[:2], z), B)):  # front and back
            A = (s0, s1, op) if q is g else (fr.L - s1, fr.L - s0, (fr.L - op[1], fr.L - op[0], e, dh)); pierced(m, q, A[0], A[1], e, hw - 0.12, [A[2]], col, 0, 0.225, S); wall(m, q, A[0], A[1], hw - 0.12, hw, C, 0.0)
            for a_, b_ in ((A[0], A[2][0]), (A[2][1], A[1])): wall(m, q, a_, b_, e, 0.62, S, 0.05)
            wall(m, q, A[2][0] - 0.25, A[2][1] + 0.25, dh, dh + 0.3, S, 0.05)
        m.quad(C, g.at(s0, 0, hw), g.at(s1, 0, hw), g.at(s1, -0.45, hw), g.at(s0, -0.45, hw)); rail(m, g, op[0], op[1], 0.05, dh - 0.02, IR, -0.2, 0.13, 0.03); rail(m, g, s0 + 0.2, s1 - 0.2, hw, hw + 0.42, IR, -0.2, 0.18, 0.03)
        for a_, b_, lo, hi in ((s0, op[0], e, hw), (op[1], s1, e, hw), (op[0], op[1], dh, hw)): block(far, g, a_, b_, lo, hi, B, 0, -0.45, faces='fb+')
        with m.fine():
            for h in (0.95, 1.28, 1.61, 1.94): [wall(m, g, a_, b_, h, h + 0.03, D, 0.012) for a_, b_ in ((s0, op[0]), (op[1], s1))]
    n = [fr.at(-pw / 2, -0.25), fr.at(fr.L + pw / 2, -0.25)] + [tuple(p) for p in k.v('pillars_out')]
    for p in n:
        x, y = p[:2]; zz = k.ground(x, y); m.box(S, x, y, zz + e, pw, pw, ph - e, yaw, faces='nesw'); m.box(C, x, y, zz + ph, pw + 0.12, pw + 0.12, 0.14, yaw); lantern(m, x, y, zz + ph + 0.14, 0.82, c('lamp')); m.box(C, x, y, zz + e, pw + 0.1, pw + 0.1, 0.7, yaw, faces='nesw+')
        far.box(S, x, y, zz + e, pw - 0.05, pw - 0.05, ph - e, yaw, faces='nesw'); far.lathe(c('lamp'), x, y, [(0.6, zz + ph), (0.0, zz + ph + 0.8)], 4)
        with m.fine():
            for h in (0.68, 1.06, 1.44, 1.82, 2.2): m.box(C, x, y, zz + h, pw + 0.02, pw + 0.02, 0.03, yaw, faces='nesw')
        q = pw / 2; k.solid([(x + i, y + j) for i, j in ((-q, -q), (q, -q), (q, q), (-q, q))], ph)
    k.solid(bx, ze); k.solid(pts, zb)

    # planting in front of the bow: a clipped hedge, then a bed of flowers with a low edge
    x, y, _ = fr.at(mid, -0.3); a0 = math.atan2(fr.n[1], fr.n[0]); 
    for q in (m, far): q.lathe((H, '#53703d'), x, y, [(2.9, z - 0.2), (2.9, z + 1.2), (2.0, z + 1.25)], 9 if q is m else 5, a0 - 1.15, a0 + 1.15)
    m.lathe((H, c('flower'), c('flower')), x, y, [(3.9, z - 0.2), (3.85, z + 0.3), (3.45, z + 0.62), (2.8, z + 0.6)], 9, a0 - 1.2, a0 + 1.2); far.lathe(c('flower'), x, y, [(3.8, z), (2.8, z + 0.6)], 4, a0 - 1.2, a0 + 1.2)

    # the walls that go on from the outer posts: one covered with climbing fig, one of brick
    g = k.v('green_wall_gate'); h = k.v('green_wall_h'); fence(k, k.v('green_wall')[::-1], h, h, H, post=0, t=0.9, cope=None, gaps=[g]); fence(k, k.v('brick_wall')[::-1], k.v('brick_wall_h'), 0, B, post=4.0, pw=0.5, t=0.3, pc=S, cope=C)
    for i, (x, y) in enumerate(k.v('palms')): palm(k, x, y, k.v('palm_height') * (0.9 + 0.2 * k.pick(100, f'p{i}') / 100), s=k.pick(100, f'q{i}') / 100)
