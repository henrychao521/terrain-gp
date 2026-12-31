"""臺北科技大學: the design building at the crossing with the steel "tree" in front of its west gable, the stone slabs of the main gate on 忠孝東路, the three posts of the
side gate on 新生南路 and the fence between them. Logos, the guard house, the sliding gates and the video wall are left out."""
import math
from ..core import Frame, block, parapet, wall
from ..parts_edge import fence, name_wall, post
from ..parts_office import mix, relief, relief_far

def build(k, rec, o):
    c = lambda n: k.v('colours.' + n); C, PA, T, G, FR, RF, ST, LF = (c(n) for n in ('concrete', 'panel', 'tile', 'glass', 'frame', 'roof', 'steel', 'leaf')); m, far = k.near, k.far; z0 = k.foot
    H, HT, HF, HE, HB = (k.v(n) for n in ('eave', 'top', 'front_height', 'east_height', 'back_height')); n6 = k.v('storeys'); top = H - 1.7; fh = top / n6; X0, X1, Y0, Y1 = 4799, 4834, 4199, 4215.5
    def both(fr, u0, u1, lo, hi, col):  # the parapet draws the last 0.9 m of the near wall itself
        for q in (m, far): wall(q, fr, u0, u1, lo, hi - (0.9 if q is m and hi in (H, HF) else 0), col)
    def ribbon(fr, u0, u1, z, h, floors, bays, sill=1.5, head=0.9, pier=0.5, sp=T):
        """windows from wall to wall over spandrels of tile"""
        relief(m, fr, u0, u1, z, h, floors, bays, C, G, sill, head, pier, 0.35, mull=2, mc=FR, lead=0.3, pv=0.05, spandrel=sp); wall(far, fr, u0, u1, z, h, mix(sp, C, 0.4)); f = (h - z) / floors
        for i in range(floors): wall(far, fr, u0 + 0.3, u1 - 0.3, z + f * i + sill, z + f * (i + 1) - head, mix(G, C, 0.2), 0.05)

    # ---------- the main block: a frame of concrete round a strip of tile on the west gable, louvres and panels round the corner
    f = Frame((X0, Y1), (X0, Y0)); L = f.L; a, b = L * 0.24, L * 0.72; both(f, 0, L, z0, H, C); [wall(q, f, a, b, 0.6, H - 2.6, T, 0.05) for q in (m, far)]
    for i in range(n6): z = fh * i; [wall(m, f, u0, u1, z + 1.0, z + fh - 0.5, PA, 0.05) for u0, u1 in ((0.7, a - 0.8), (b + 0.8, L - 0.9))]
    k.text(rec['text'][0]['v'], f, L * 0.62, H - 4.2, 1.45, c('letter'), v=0.1, gap=0.12, down=True)
    f = Frame((X0, Y0), (4804, Y0)); both(f, 0, 3.5, z0, H, C); both(f, 3.5, 5, top, H, C); ribbon(f, 3.5, 5, z0, top, n6, 1, pier=0)
    for i in range(n6):
        z = fh * i; wall(m, f, 2.05, 3.2, z + 1.0, z + fh - 0.5, PA, 0.05); wall(m, f, 0.75, 1.65, z + 1.2, z + fh - 0.7, G, 0.05); wall(far, f, 0.75, 1.65, z + 1.2, z + fh - 0.7, G, 0.05)
        with m.fine(): [block(m, f, 0.75, 1.65, z + 1.45 + 0.42 * j, z + 1.6 + 0.42 * j, C, 0.16, 0.0, faces='f+-') for j in range(5)]
    f = Frame((4804, Y0), (X1, Y0)); lo = fh * 4; both(f, 0, f.L, z0, lo, C); ribbon(f, 0, f.L, lo, top, 2, 9); both(f, 0, f.L, top, H, C)
    for p, q in (((X1, Y0), (X1, Y1)), ((X1, Y1), (X0, Y1))): f = Frame(p, q); ribbon(f, 0, f.L, 0, top, n6, max(2, round(f.L / 3.6))); both(f, 0, f.L, top, H, C); both(f, 0, f.L, z0, 0, C)
    r = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]; parapet(m, r, H - 0.9, H, C, 0.3); [q.polygon(RF, r, H - (0.9 if q is m else 0.0)) for q in (m, far)]

    # ---------- the block in front: blank side, lattices at both ends of four windows, a jungle on its roof
    f = Frame((4804, 4191), (4825, 4191)); L = f.L; hf = HF - 1.9; g = hf / 4; both(f, 0, L, hf, HF, C); wall(far, f, 0, L, z0, hf, C); u0, u1 = 3.9, L - 3.9; relief(m, f, u0, u1, 0, hf, 4, 4, C, G, 1.6, 0.8, 0.6, 0.5, mull=2, mc=FR, lead=0.0); wall(m, f, 0, L, z0, 0, C)
    for i in range(4):
        wall(far, f, u0, u1, g * i + 1.6, g * (i + 1) - 0.8, mix(G, C, 0.25), 0.05)
        for p, q in ((0.8, 3.3), (L - 3.3, L - 0.8)): z = g * i; wall(m, f, p, q, z + 0.7, z + g - 0.4, c('lattice'), 0.05)
        with m.fine():
            for p, q in ((0.8, 3.3), (L - 3.3, L - 0.8)): [wall(m, f, p, q, g * i + 0.7 + 0.55 * j, g * i + 0.86 + 0.55 * j, C, 0.1) for j in range(1, 6)]; [wall(m, f, p + 0.42 * j - 0.06, p + 0.42 * j + 0.06, g * i + 0.7, g * (i + 1) - 0.4, C, 0.09) for j in range(1, 6)]
    for p, q in ((0, u0), (u1, L)): wall(m, f, p, q, 0, hf, C)
    for p, q in (((4804, Y0), (4804, 4191)), ((4825, 4191), (4825, Y0))): s = Frame(p, q); both(s, 0, s.L, z0, HF, C); [wall(m, s, 0.5, s.L - 0.9, g * i + 0.7, g * (i + 1) - 0.5, PA, 0.05) for i in range(4)]
    r = [(4804, 4191), (4825, 4191), (4825, Y0), (4804, Y0)]; [q.polygon(RF, r, HF - (0.9 if q is m else 0.0)) for q in (m, far)]; parapet(m, r, HF - 0.9, HF, C, 0.3)
    for i in range(11): s = k.pick(100, f'j{i}') / 100; x = 4805 + 1.75 * i + s * 0.6; m.lathe(('#4f6a34', '#67823f'), x, 4192.3 + s * 1.6, [(1.0, HF - 0.5), (1.5, HF + 0.7 + s), (0.0, HF + 2.0 + 1.6 * s)], 6, turn=s * 6)
    block(far, Frame((4804.8, 4191.4), (4823, 4191.4)), 0, 18.2, HF, HF + 1.8, '#567038', 0, -2.2)

    # ---------- the stair tower with its bands, and the east block behind it
    nb = k.v('tower_bands'); b0 = HT - 4.6; bh = b0 / nb
    for p, q, face in (((4834, 4208), (4834, 4189), 'w'), ((4834, 4189), (4842, 4189), 's'), ((4842, 4189), (4842, 4208), 'e'), ((4842, 4208), (4834, 4208), 'n')):
        f = Frame(p, q); L = f.L; both(f, 0, L, z0, HT, C)
        for i in range(nb):
            z = bh * i
            if face == 's': wall(m, f, 0.9, L - 0.9, z + 1.0, z + bh - 0.9, PA, 0.05); [wall(t, f, 0.9, L - 0.9, z + bh - 1.9, z + bh - 0.7, G, 0.08) for t in (m, far)]
            else: wall(m, f, 0.8, L - 0.8, z + 0.6, z + bh - 0.5, PA, 0.05); wall(far, f, 0.8, L - 0.8, z + 0.6, z + bh - 0.5, PA, 0.05) if face == 'w' else 0; wall(m, f, 0.8, L - 0.8, z + 0.6, z + 1.5, mix(PA, C, 0.4), 0.09)
        if face == 'w': [wall(m, f, 1.2 + 0.8 * j, 1.6 + 0.8 * j, HT - 3.6, HT - 1.4, G, 0.05) for j in range(6)]
    r = [(4834, 4189), (4842, 4189), (4842, 4208), (4834, 4208)]; [q.polygon(RF, r, HT) for q in (m, far)]
    E = [(4842, 4187.5), (4874, 4187.5), (4874, 4204), (4842, 4204)]; ne = k.v('east_storeys'); te = HE - 1.6
    for i, (p, q) in enumerate(zip(E, E[1:] + E[:1])): f = Frame(p, q); both(f, 0, f.L, te, HE, C); both(f, 0, f.L, z0, 0, C); ribbon(f, 0, f.L, 0, te, ne, max(2, round(f.L / 4.0)), pier=0.7) if i < 3 else both(f, 0, f.L, 0, te, C)
    [q.polygon(RF, E, HE - 0.02) for q in (m, far)]; m.box(C, 4862, 4197, HE, 9, 7, 3.0, faces='nesw+', top=RF)
    Bk = [(4842, 4204), (4852, 4204), (4852, 4210), (4842, 4210)]
    for i, (p, q) in enumerate(zip(Bk, Bk[1:] + Bk[:1])):
        if i: f = Frame(p, q); ribbon(f, 0, f.L, 0, HB - 1, 4, 2); both(f, 0, f.L, HB - 1, HB, C); both(f, 0, f.L, z0, 0, C)
    [q.polygon(RF, Bk, HB) for q in (m, far)]

    # ---------- the tree: a grid of square tubes, then the branches fanning out from a trunk near the corner
    out, over, tw = k.v('tree.out'), k.v('tree.over'), k.v('tree.tube'); f = Frame((X0, Y1 + 1.8), (X0, Y0 - 1.6)); L = f.L; nv, nb = k.v('tree.verticals'), k.v('tree.beams'); h = tw / 2 + 0.02; e = k.ground(X0 - out, 4206) - 0.3
    def tube(P, w, mesh=m, sides=True):
        """a bent tube through [(u, v, z)]: its front and the two edges one sees from below and from the sides"""
        for (u0, v0, a0), (u1, v1, a1) in zip(P, P[1:]):
            d = math.hypot(u1 - u0, a1 - a0) or 1; nu, nz = (a1 - a0) / d * w / 2, -(u1 - u0) / d * w / 2; q = lambda s, v, back: (f.at(u0 + s * nu, v0 - back, a0 + s * nz), f.at(u1 + s * nu, v1 - back, a1 + s * nz)); (l0, l1), (r0, r1), (bl0, bl1), (br0, br1) = q(-1, 0, 0), q(1, 0, 0), q(-1, 0, w), q(1, 0, w)
            mesh.quad(ST, l0, r0, r1, l1)
            if sides: mesh.quad(ST, bl0, l0, l1, bl1); mesh.quad(ST, r0, br0, br1, r1)
    for i in range(nv): u = L * i / (nv - 1); u = min(max(u, h), L - h); block(m, f, u - h, u + h, e, H + (0.9 if i % 2 else 0.2), ST, out - 0.2, out - 0.42, faces='flrb')
    for j in range(nb): z = 5.0 + (H - 5.6) * j / (nb - 1); block(m, f, -0.8, L + 0.8, z, z + 0.24, ST, out - 0.42, out - 0.62, faces='fb+-')
    s = Frame((X0 - out + 0.4, Y0 - 1.6), (X0 + 4.4, Y0 - 1.6))  # the grid turns the corner
    for j in range(nb): z = 5.0 + (H - 5.6) * j / (nb - 1); block(m, s, 0, s.L, z, z + 0.24, ST, 0.1, -0.1, faces='fb+-')
    for u in (2.6, 5.2): block(m, s, u - h, u + h, e, H, ST, 0.2, 0.0, faces='flrb')
    N = k.v('tree.branches')
    for i in range(N):
        t = i / (N - 1); r = lambda n: k.pick(1000, f'{n}{i}') / 1000; ub = L * (0.60 + 0.26 * ((i * 7) % N) / N); v = out + 0.25 * r('v')
        if i < N * 0.34: q = i / (N * 0.34); tu, tz = -1.4 + 1.4 * r('u'), 8.0 + (H - 9.0) * q; zs = tz * (0.42 + 0.16 * r('s'))  # out to the north, low ones first
        elif i < N * 0.78: q = (i - N * 0.34) / (N * 0.44); tu, tz = -0.8 + (L + 1.2) * q, H + over * (0.35 + 0.65 * r('z')); zs = H * (0.38 + 0.22 * r('s'))
        else: q = (i - N * 0.78) / (N * 0.22); tu, tz = L + 0.8 + 1.4 * r('u'), 11.0 + (H - 11.0) * q; zs = tz * (0.45 + 0.2 * r('s'))
        lift = 0.0 if N * 0.34 <= i < N * 0.78 else -1.0; du = tu - ub; P = [(ub, v, e), (ub + 0.35 * (r('a') - 0.5), v, zs * 0.55), (ub + du * 0.10, v, zs), (ub + du * 0.42, v + 0.05, zs + (tz + lift - zs) * 0.52), (ub + du * 0.86, v + 0.15, tz + lift - (0.9 if lift == 0 else 0.1)), (tu, v + 0.55, tz)]; tube(P, tw)
        with m.fine(): tube([(P[3][0], v, P[3][2]), (P[3][0] + (0.9 if du < 0 else -0.9), v + 0.2, P[3][2] + 2.0 + r('f'))], tw * 0.8)  # a twig
        if i % 4 == 0: tube([P[0], P[2], P[4], P[5]], 0.34, far, False)
        for a, b in ((P[0], P[1]), (P[1], P[2])) if i % 2 else ((P[0], P[1]),):  # creepers on the lower half
            w = 0.32 + 0.3 * r('w'); m.quad(mix(LF, '#8a9a4a', 0.5 * r('c')), f.at(a[0] - w, v - 0.2, a[2]), f.at(a[0] + w, v - 0.2, a[2]), f.at(b[0] + w * 0.6, v - 0.2, b[2]), f.at(b[0] - w * 0.6, v - 0.2, b[2]))
    wall(far, f, L * 0.58, L * 0.88, e, 13, LF, out - 0.3); [wall(far, f, L * i / 4 - 0.15 * (i > 0), L * i / 4 + 0.15, e, H, ST, out - 0.4) for i in range(1, 4)]
    k.solid([f.at(u, v)[:2] for u, v in ((-0.2, out + 0.3), (L + 0.2, out + 0.3), (L + 0.2, 0), (-0.2, 0))], 8.0)

    # ---------- fence and gates
    P3 = k.v('side_gate.posts'); gx = k.v('side_gate.axis')[0]; pw, ph = k.v('side_gate.width'), k.v('side_gate.height'); lo, hi = k.v('fence_low'), k.v('fence_top'); gaps = [(gx, (P3[0] + P3[2]) / 2, P3[0] - P3[2] + pw)]
    fence(k, k.v('fence_line'), lo, hi, C, c('rail'), 2.6, 0.3, 0.25, gaps=gaps, step=0.45); fence(k, k.v('fence_south')[:1] + k.v('fence_south')[1:], lo, hi, C, c('rail'), 2.6, 0.3, 0.25, step=0.45)
    for i, y in enumerate(P3):
        z = k.ground(gx, y); h = ph * (0.92, 1.04, 1.0)[i]; post(m, gx, y, z, 0.9, h, c('post'), 0.0, d=pw); far.box(c('post'), gx, y, z - 0.4, 0.8, pw - 0.1, h + 0.4, faces='nesw+'); k.solid([(gx + a * 0.45, y + b * pw / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], h)
        if i < 2: g = Frame((gx - 0.45, y + pw / 2), (gx - 0.45, y - pw / 2), z); block(m, g, pw / 2 - 0.22, pw / 2 + 0.22, h * 0.24, h * 0.9, c('board'), 0.06, 0, faces='flr+-'); k.text(rec['text'][0]['v'], g, pw / 2, h * 0.87, 0.2, c('gold'), v=0.1, gap=0.03, down=True)
    x, y = k.v('main_gate.at'); z = k.ground(x, y); w, h = k.v('main_gate.width'), k.v('main_gate.height'); yaw = math.radians(-9); GT, GJ = c('gate'), c('gate_joint')
    co, si = math.cos(yaw), math.sin(yaw); at = lambda p, q: (x + p * co - q * si, y + p * si + q * co)
    for px, py, sx, sy, hh in ((-0.45, 0.0, w, 1.5, h), (w / 2 + 0.1, 0.5, 0.95, 2.0, h + 0.25)):
        q = at(px, py); m.box(GT, *q, z - 0.4, sx, sy, hh + 0.4, yaw, faces='nesw+'); far.box(GT, *q, z - 0.4, sx - 0.1, sy - 0.1, hh + 0.4, yaw, faces='nesw+')
        with m.fine(): [m.box(GJ, *q, z + hh * j / 10, sx + 0.1, sy + 0.1, 0.05, yaw, faces='nesw') for j in range(1, 10)]
    g = Frame(at(-0.45 - w / 2, -0.75), at(-0.45 + w / 2, -0.75), z); k.text(rec['text'][0]['v'], g, w / 2, h - 1.9, 0.68, c('gate_letter'), v=0.12, gap=0.2, down=True); k.solid([at(p, q) for p, q in ((-0.45 - w / 2, -0.8), (w / 2 + 0.6, -0.8), (w / 2 + 0.6, 1.5), (-0.45 - w / 2, 1.5))], h)
    name_wall(k, *k.v('name_wall'), k.v('name_wall_h'), GT)
