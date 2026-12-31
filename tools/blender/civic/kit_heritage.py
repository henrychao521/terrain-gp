"""The heritage kit: old and well known places that need their own shape but not a model file of their own. The record's "form" names one of the functions below; numbers and
colours come from the record, the way of building from here. All of them draw the near and the far mesh."""
import math
from .core import Frame, arch, arch_pane, arch_ring, arch_wall, balustrade, band, block, canopy, ccw, column, cornice, courses, disc, flagpole, grow, parapet, pediment, pierced, ring_band, steps, wall
from .parts_heritage import Loc, chimney, house, mix, panes, spots, thin
from .parts_span import curtain, fins, frames, shell, strut
from .parts_temple import bar, brackets, tent_roof, tiled_wall, upturned_roof
from .roofs import dome, gable_roof, hip_roof, mansard, pyramid, shed_roof

def build(k, rec, o): FORMS[rec['form']](k, rec, o)

# ---- 東門, 南門, 小南門 ------------------------------------------------------------------------------------------------------------------------------------------------

def city_gate(k, rec, o):
    """the three city gates rebuilt in 1966: stone base with one arch, white battlements standing out, an open pavilion of red columns, one green hip-and-gable roof. Edge 0 of the ring is the front."""
    m, far = k.near, k.far; C = lambda c: k.v('colours.' + c); S, W, R, G = C('stone'), C('white'), C('column'), C('ridge'); zs, zp, ze, zr, zo = (k.v(q) for q in ('stone_top', 'battlement_top', 'eave', 'ridge', 'ridge_end')); aw, ah = k.v('gate_arch.width'), k.v('gate_arch.height'); z0 = k.foot
    F = k.edges(); D = F[1].L; name = rec['text'][0]['v']
    for i, f in enumerate(F):
        L = f.L; c = L / 2; main = i % 2 == 0
        if main:
            arch_wall(m, f, 0, L, z0, zs, c - aw / 2, c + aw / 2, ah - aw / 2, aw / 2, S, 0, D / 2, '#57524a', 12); arch_ring(m, f, c - aw / 2, c + aw / 2, ah - aw / 2, aw / 2, C('joint'), 0.5, 0.06, 12)
            far.face('#2d2a26', [f.at(c - aw / 2, 0.12, 0), f.at(c + aw / 2, 0.12, 0)] + [f.at(u, 0.12, z) for u, z in arch(c - aw / 2, c + aw / 2, ah - aw / 2, aw / 2, 6)[::-1]])
        else: wall(m, f, 0, L, z0, zs, S)
        wall(far, f, 0, L, z0, zs, S); keep = [(c - aw / 2 - 0.55, c + aw / 2 + 0.55, z0, ah + 0.6)] if main else []
        with m.fine(): courses(m, f, 0, L, [(0.5 * j, 0.5 * j + 0.05) for j in range(1, int(zs / 0.5))], keep, C('joint'), 0.05)
    # battlements: the white band overhangs the stone; teeth in two steps, a square hole in each
    out = 0.55; Q = grow(list(o), out); zb = zs + 0.95
    for q in (m, far): q.prism(W, Q, zs, zb, under=W)
    ring_band(m, Q, zs, zs + 0.28, W, 0.12)
    for i in range(4):
        f = k.edge(i, Q); L = f.L; n = round(L / 1.45); p = L / n; main = i % 2 == 0
        for j in range(n):
            u = p * (j + 0.5)
            if main and abs(u - L / 2) < 1.9: continue
            block(m, f, u - p * 0.38, u + p * 0.38, zb, zb + 0.42, W, 0, -0.42, faces='fblr+'); block(m, f, u - p * 0.2, u + p * 0.2, zb + 0.42, zp, W, 0, -0.42, faces='fblr+')
            with m.fine(): wall(m, f, u - 0.13, u + 0.13, zb - 0.02, zb + 0.24, '#5b5a55', 0.05)
        [wall(far, f, p * (j + 0.3), p * (j + 1.7), zb, zp - 0.2, W) for j in range(0, n - 1, 3)]
        if main:
            c = L / 2; block(m, f, c - 1.75, c + 1.75, zs + 0.55, zp + 0.1, C('plaque_frame'), 0.14, -0.42); wall(m, f, c - 1.2, c + 1.2, zs + 0.85, zp - 0.2, C('plaque'), 0.2); k.text(name, f, c, zs + 0.98, 0.62, C('letters'), 0.26, 0.15); wall(far, f, c - 1.75, c + 1.75, zs + 0.5, zp, C('plaque_frame'), 0.12)
    # pavilion: columns round an inner room
    s = (F[0].L * (1 - k.v('pavilion_share'))) / 2; P = grow(list(o), -s); I = grow(P, -k.v('gallery')); zf = zs + 0.4; zc = k.v('column_top'); r = 0.24
    for i in range(4):
        f = k.edge(i, P); n = k.v('columns') if i % 2 == 0 else k.v('columns_side')
        for j in range(n - 1): u = f.L * j / (n - 1); x, y, _ = f.at(u); m.cyl(R, x, y, zf, r, zc - zf, 8, cap=False); j % 2 == 0 and far.box(R, x, y, zf, 0.5, 0.5, zc - zf, f.yaw, faces='nesw')
        g = k.edge(i, I); wall(m, g, 0, g.L, zf, zc + 0.6, C('wall')); wall(far, g, 0, g.L, zf, zc + 0.6, C('wall'))
        if i % 2 == 0:
            wall(m, g, g.L / 2 - 1.3, g.L / 2 + 1.3, zf, zc - 0.5, C('door'), 0.06); wall(far, g, g.L / 2 - 1.3, g.L / 2 + 1.3, zf, zc - 0.5, C('door'), 0.12)
            with m.fine(): wall(m, g, g.L / 2 - 0.03, g.L / 2 + 0.03, zf, zc - 0.5, '#4a1416', 0.1)
        block(m, f, 0, f.L, zc - 0.55, zc, C('beam'), 0.16, -0.16, faces='fb+-'); wall(far, f, 0, f.L, zc - 0.55, zc, C('beam'), 0.1)
        with m.fine(): [wall(m, f, f.L * (j + 0.3) / (n - 1), f.L * (j + 0.7) / (n - 1), zc - 0.43, zc - 0.12, W, 0.22) for j in range(n - 1)]
    B = grow(P, 0.1); brackets(m, B, zc, ze + 0.15, C('bracket'), W, out=1.5, step=0.95, base=C('beam')); ring_band(far, B, zc, ze + 0.1, C('bracket'), 0.7, top=False)
    ov = k.v('eave_width') / 2 - (F[0].L / 2 - s); f = k.edge(0, P); d = f.L; w = k.edge(1, P).L; ins = ov + d * 0.2; h = zr - ze - 0.35
    for q, mat, c, a in ((m, 'tile_green', C('tile_tint'), dict(nu=12, nt=5)), (far, None, C('tile'), dict(nu=2, nt=2, ns=2))):
        upturned_roof(q, f, 0, d, -w, 0, ze, h, c, over=ov, gable=0.5, inset=ins, lift=0.85, flare=0.25, sag=1.35, mat=mat, ridge=G, rw=0.34, rh=0.4, corner=0.34, edge=C('eave_edge'), eh=0.2, soffit=C('soffit'), gable_c='#e6e0d2', rim=C('plaque_frame'), **a)
        for u in (ins - ov, d - ins + ov):  # the curled ends of the ridge
            e = 1 if u > d / 2 else -1; g = f.sub(0, None, -w / 2 + 0.2); q is m and block(q, g, min(u - 0.55 * e, u + 0.25 * e), max(u - 0.55 * e, u + 0.25 * e), zr - 0.35, zr + 0.45, G, 0, -0.4)
            if q is m: disc(m, g, u - 0.2 * e, zo - 0.42, 0.42, G, 0.02, 8, thick=0.44); disc(m, Frame(g.at(g.L, -0.4)[:2], g.at(0, -0.4)[:2]), g.L - u + 0.2 * e, zo - 0.42, 0.42, G, 0.02, 8)
            else: block(q, g, u - 0.3, u + 0.3, zr + 0.4, zo, G, 0, -0.4)
    for q in rec.get('planters', []):  # low round-ended stone planters with a hedge
        g = F[q['side']]; a, b = q['u']; x0, x1 = q['out']; e = (x1 - x0) / 2; n = 5; R1 = [g.at(b - e + e * math.sin(math.pi * i / n), x0 + e - e * math.cos(math.pi * i / n))[:2] for i in range(n + 1)] + [g.at(a + e - e * math.sin(math.pi * i / n), x0 + e + e * math.cos(math.pi * i / n))[:2] for i in range(n + 1)]; R1 = ccw(R1)
        m.prism(S, R1, z0, 1.3, top='#6f675a'); m.prism(C('hedge'), grow(R1, -0.35), 1.3, 1.95); far.prism(S, R1[::3], z0, 1.6, top=C('hedge'))
        k.solid(R1, 1.5)

# ---- 臺北機廠 -------------------------------------------------------------------------------------------------------------------------------------------------------------

def workshop_office(k, rec, o):
    """臺北機廠: the long two-storey office of grey washed stone behind its half-round forecourt, red letters on the roof, the tall chimney further back"""
    m, far = k.near, k.far; L = Loc(k); W, D, G, T = (k.v('colours.' + c) for c in ('wall', 'dark', 'glass', 'trim')); e = k.v('eave'); lo = k.v('low'); z0 = k.foot
    up = dict(every=k.v('bay'), group=2, gap=1.35, w=1.05, nu=2, nz=3); R = [dict(up, z=(1.0, 3.3)), dict(up, z=(5.1, 7.5))]; kw = dict(glass=G, bar='#e2dfd4', bands=[(4.05, 4.4, T, 0.12), (4.75, 4.95, T, 0.08), (7.65, 7.85, T, 0.08)])
    house(k, L, -35.5, -7.5, 40.3, 5.7, e, W, {'N': R, 'S': R, 'E': [dict(q, every=3.6) for q in R], 'W': [dict(q, every=3.6) for q in R]}, h=0.05, rc='#a09d94', **kw)
    Q = L.rect(-35.5, -7.5, 40.3, 5.7)
    for q in (m, far): ring_band(q, Q, e - 0.45, e + 0.12, T, 0.75)
    f = L.f(40.3, 5.7, -35.5, 5.7)
    n = max(1, int(f.L / k.v('bay')))
    for i in range(n + 1): block(m, f, f.L * i / n - 0.2 if i else 0, f.L * i / n + 0.2 if i < n else f.L, z0, e - 0.45, T, 0.18, faces='flr')
    house(k, L, -34.0, 5.7, -19.9, 22.7, lo + 0.6, W, [dict(every=3.4, w=1.6, z=(1.0, 2.9), nu=3)], h=0.05, skip='S', rc='#a09d94', glass=G, bar='#e2dfd4'); house(k, L, -33.9, -8.4, 37.1, -7.5, lo, W, [], h=0.0, skip='N', rc='#a09d94')
    house(k, L, 36.0, -7.8, 40.35, 1.4, e + 3.2, W, {'E': [dict(n=1, w=1.2, z=(8.6, 10.6))]}, h=0.05, rc='#a09d94', glass=G)
    # the porch with its flat roof
    P = L.rect(-0.6, 5.7, 5.2, 12.7)
    for q in (m, far): q.prism(T, P, lo - 0.7, lo, under='#8b887f'); [q.box(W, *L.p(x, y), z0, 0.75, 0.75, lo - 0.7 - z0, math.radians(k.v('axis')['deg']), faces='nesw') for x in (-0.1, 4.7) for y in (12.2, 7.2)]
    wall(m, f, 40.3 - 5.0, 40.3 + 0.4, 0, 3.2, D, 0.22); wall(far, f, 35.3, 40.7, 0, 3.0, D, 0.25)
    # letters on their frame over the roof
    c = f.L - (k.v('letters.middle') + 35.5); h = k.v('letters.height'); t = rec['text'][0]['v']; g = f.sub(0, None, -0.4); k.text(t, g, c, e + 0.75, h, k.v('colours.letters'), 0.05, 1.7)
    with m.fine(): [block(m, g, c - 6.5, c + 6.5, z, z + 0.08, '#6b6862', 0.0, -0.08) for z in (e + 0.68, e + 0.8 + h)]; [block(m, g, c + x, c + x + 0.08, e, e + 0.9 + h, '#6b6862', -0.02, -0.1, faces='fblr') for x in (-6, -3, 0, 3, 6)]
    # forecourt: posts, the low wall with its pattern of tiles
    d = k.v('forecourt.out'); w = L.f(40, d, -40, d); u0 = 40 - k.v('forecourt.middle'); half = k.v('forecourt.island') / 2; gap = k.v('forecourt.gap'); ph, wh = k.v('forecourt.post'), k.v('forecourt.wall'); PC = k.v('colours.post')
    gz = lambda u: k.ground(*w.at(u)[:2])
    def fence(a, b):
        z = gz((a + b) / 2); block(m, w, a, b, z - 0.4, z + wh * 0.55, PC, 0.12, -0.12, faces='fb+'); block(m, w, a, b, z + wh - 0.14, z + wh, PC, 0.14, -0.14, faces='fb+-'); block(far, w, a, b, z - 0.4, z + wh, PC, 0.1, -0.1, faces='fb+')
        n = max(2, round((b - a) / 1.9)); [block(m, w, a + (b - a) * i / n - 0.1, a + (b - a) * i / n + 0.1, z, z + wh, PC, 0.16, -0.16, faces='fblr') for i in range(1, n)]
        for s in (0.05, -0.05): g = w.sub(0, None, s) if s > 0 else Frame(w.at(w.L, s)[:2], w.at(0, s)[:2]); wall(m, g, *((a, b) if s > 0 else (w.L - b, w.L - a)), z + wh * 0.55, z + wh - 0.14, k.v('colours.grille'))
        k.solid([w.at(a, -0.15)[:2], w.at(b, -0.15)[:2], w.at(b, 0.15)[:2], w.at(a, 0.15)[:2]], wh)
    for u, s in ((u0 - half - gap - 0.45, 1.2), (u0 + half + gap + 0.45, 1.2), (u0 - half + 0.4, 0.95), (u0 + half - 0.4, 0.95)):
        z = gz(u); hh = ph if s > 1 else ph * 0.82; [block(q, w, u - s / 2, u + s / 2, z - 0.4, z + hh, PC, s / 2, -s / 2, faces='fblr+') for q in (m, far)]; k.solid([w.at(u - s / 2, -s / 2)[:2], w.at(u + s / 2, -s / 2)[:2], w.at(u + s / 2, s / 2)[:2], w.at(u - s / 2, s / 2)[:2]], hh)
    fence(u0 - half + 0.9, u0 + half - 0.9); L2 = k.v('forecourt.side'); fence(u0 - half - gap - 1.05 - L2, u0 - half - gap - 1.05); fence(u0 + half + gap + 1.05, u0 + half + gap + 1.05 + L2)
    chimney(k, o.parts['w1342705709'], k.v('chimney.height'), k.v('colours.chimney'))

# ---- C-LAB ------------------------------------------------------------------------------------------------------------------------------------------------------------------

def clab(k, rec, o):
    """空總: the long two-storey front, its white-framed middle with tall white window boards, red tiled wings; two stone posts at 仁愛路"""
    m, far = k.near, k.far; L = Loc(k); R, W, G, T = (k.v('colours.' + c) for c in ('wall', 'white', 'glass', 'tile')); e, h = k.v('eave'), k.v('middle.height'); w = k.v('middle.width') / 2; out = k.v('middle.out'); z0 = k.foot; y0 = -24.15; s1, s2 = e / 7.9, h / 9.6  # sizes below were read from the photo for eaves of 7.9 and a middle of 9.6 m
    r = [dict(every=4.2, w=2.3, z=(a * s1, b * s1), nu=3, frame=W, fw=0.1) for a, b in ((1.2, 3.1), (4.9, 6.8))]; kw = dict(glass=G, bar='#d9d9d4', bands=[(e - 0.85, e, W, 0.3)])
    house(k, L, -70, y0, 70, -3.5, e, R, {'S': r, 'E': r, 'W': r, 'N': r}, 'hip', k.v('ridge') - e, T, 0.9, **kw)
    for a, b in ((-70, -48.9), (48.9, 70)): house(k, L, a, -3.5, b, 24.6, e, R, {'E': r, 'W': r, 'N': r[1:]}, 'hip', k.v('ridge') - e, T, 0.9, 'y', skip='S', **kw)
    # the middle
    f = L.f(-w, y0 - out, w, y0 - out); B = f.L; n = 4; F = L.four(-w, y0 - out, w, y0 + 7)
    for q in (m, far):
        for s in 'EW': wall(q, F[s], 0, F[s].L, z0, h, W)
        q.polygon('#b9b7b0', ccw(L.rect(-w, y0 - out, w, y0 + 7)), h); block(q, f, 0, B, h - 1.75 * s2, h, W, 0.8, faces='flr-'); wall(q, F['N'], 0, B, e - 0.5, h, W); block(q, f, 0, B, z0, 0.75, W, 0.5, faces='flr+')
    pw, ph, st = 1.55 * s2, 3.0 * s2, k.v('middle.pitch'); top = h - 1.7 * s2; U = [1.9 * s2 + st * i for i in range(n)]; U += [B - u for u in U]
    [wall(q, f, 1.0, B - 1.0, 0.7, top, R) for q in (m, far)]
    for a, b in ((0, 1.0), (B - 1.0, B)): [block(q, f, a, b, z0, top, W, 0.35, faces='flr') for q in (m, far)]
    for u in U:
        for z in (1.35 * s2, 4.65 * s2):
            sh = ph * 0.517; wall(m, f, u - pw / 2, u + pw / 2, z + sh, z + ph, W, 0.12); [block(m, f, u + s * pw / 2 - 0.08, u + s * pw / 2 + 0.08, z - 0.1, z + ph, W, 0.16, faces='flr') for s in (-1, 1)]; wall(m, f, u - pw / 2, u + pw / 2, z, z + sh, G, 0.06)
            with m.fine(): wall(m, f, u - 0.03, u + 0.03, z, z + sh, '#d9d9d4', 0.1); wall(m, f, u - pw / 2, u + pw / 2, z + sh * 0.68, z + sh * 0.68 + 0.06, '#d9d9d4', 0.1)
            wall(far, f, u - pw / 2, u + pw / 2, z + sh, z + ph, W, 0.15); wall(far, f, u - pw / 2, u + pw / 2, z, z + sh, G, 0.15)
    c = B / 2; g = k.v('middle.glass') / 2; gz, gt, dt = 4.6 * s2, h - 2.1 * s2, 3.7 * s2; [(wall(q, f, c - g, c + g, gz, gt, G, v), wall(q, f, c - g, c + g, 0.7, dt, '#2b3034', v)) for q, v in ((m, 0.08), (far, 0.15))]
    for i in range(1, 8): wall(m, f, c - g + 2 * g * i / 8 - 0.05, c - g + 2 * g * i / 8 + 0.05, gz, gt, '#c9ccca', 0.13)
    for i in range(1, 4): z = gz + (gt - gz) * i / 4; wall(m, f, c - g, c + g, z - 0.05, z + 0.05, '#c9ccca', 0.13)
    cw = k.v('middle.canopy') / 2; [block(q, f, c - cw, c + cw, 3.75 * s2, 4.35 * s2, W, 3.2, faces='flr+-') for q in (m, far)]; [m.box(W, *f.at(c + s * (cw - 0.4), 2.9)[:2], 0, 0.35, 0.35, 3.75 * s2, f.yaw, faces='nesw') for s in (-1, 1)]; steps(m, f, c - cw + 0.6, c + cw - 0.6, 4, 0.18, 0.4, '#c9c7c0', 0.5)
    for i in range(k.v('poles')): x, y, _ = L.p(-6 + 4 * i, y0 - out + 4) + (0,); flagpole(m, x, y, h, 5.0)
    # posts at the road: thick stone, a lower piece of wall behind each
    a = k.v('posts'); g = L.f(-30, a['y'], 30, a['y']); S = k.v('colours.stone')
    for s in (-1, 1):
        u = 30 + a['x'] + s * (a['gap'] / 2 + a['w'] / 2); z = k.ground(*g.at(u)[:2])
        for q in (m, far): block(q, g, u - a['w'] / 2, u + a['w'] / 2, z - 0.5, z + a['h'], S, 0, -2.4, faces='fblr+')
        block(m, g, u - a['w'] / 2 - 0.12, u + a['w'] / 2 + 0.12, z + a['h'] - 0.35, z + a['h'] - 0.05, mix(S, '#ffffff', 0.12), 0.12, -2.52); k.solid([g.at(u - a['w'] / 2, -2.4)[:2], g.at(u + a['w'] / 2, -2.4)[:2], g.at(u + a['w'] / 2)[:2], g.at(u - a['w'] / 2)[:2]], a['h'])
        with m.fine(): courses(m, g, u - a['w'] / 2, u + a['w'] / 2, [(z + 0.7 * j, z + 0.7 * j + 0.05) for j in range(1, int(a['h'] / 0.7))], [], mix(S, '#000000', 0.18), 0.05)

# ---- 華山 -------------------------------------------------------------------------------------------------------------------------------------------------------------------

def winery(k, rec, o):
    """華山, 高塔區: the four-storey concrete tower with its gable to the west, the gabled hall beside it, the low brick house; the round concrete chimney"""
    m, far = k.near, k.far; L = Loc(k); C, B, T, G = (k.v('colours.' + c) for c in ('concrete', 'brick', 'tile', 'glass')); t = mix(C, '#ffffff', 0.25); dk = mix(C, '#000000', 0.2); e, h2, h1 = k.v('eave'), k.v('hall_eave'), k.v('low_eave'); kw = dict(glass=G, bar='#dcd9cd')
    q = dict(w=1.15, nu=2, nz=3, frame=dk, fw=0.12)
    S = [dict(at=[1.7, 8.4], w=1.9, z=(0.9, 2.2), arch=0.95, frame=dk, nu=4, seg=8), dict(at=[4.25, 5.85], w=0.95, z=(0.9, 2.3), arch=0.47, frame=dk, nu=2), dict(q, at=[1.9, 5.05, 8.2], z=(6.3, 8.5)), dict(q, at=[1.9, 5.05, 8.2], z=(9.7, 11.4))]
    house(k, L, -21.4, -8.1, -11.3, -0.8, e, C, {'S': S, 'W': [dict(w=0.75, at=[2.95, 4.25], z=(5.9, 7.8), nu=2, nz=3), dict(w=0.75, at=[2.95, 4.25], z=(9.3, 11.6), nu=2, nz=3)], 'N': S[2:], 'E': []}, 'gable', k.v('ridge') - e, T, 0.35, **kw)
    w = L.f(-21.4, -0.8, -21.4, -8.1); arch_ring(m, w, 1.9, 5.3, 10.6, 1.7, t, 0.35, 0.12, 10); [block(m, w, u, u + 0.35, 5.3, 10.6, t, 0.12, faces='flr') for u in (1.55, 5.3)]; wall(m, w, 1.9, 5.3, 8.1, 9.0, t, 0.05); block(m, w, 2.4, 4.8, 3.0, 3.15, '#4a4b4c', 1.3); wall(m, w, 2.7, 4.5, 0, 2.7, '#3a3532', 0.06)
    for i, z in ((0, 4.6),): disc(m, L.f(-21.4, -8.1, -11.3, -8.1), 5.05, z, 0.5, dk, 0.08, 10, 0.32); disc(m, L.f(-21.4, -8.1, -11.3, -8.1), 5.05, z, 0.14, dk, 0.08, 6)
    # the hall: gable to the south, ridge north
    H = [dict(at=[1.6, 4.8, 6.4, 8.0], w=1.0, z=(0.9, 2.2), arch=0.5, frame=dk), dict(q, at=[2.3, 5.2, 8.1], z=(4.0, 6.4)), dict(at=[3.9, 4.75, 5.6, 6.45], w=0.55, z=(7.6, 8.5), nu=1)]
    house(k, L, -11.3, -8.1, -0.8, 13.5, h2, C, {'S': H[:2], 'E': [dict(q, every=4, z=(4.2, 6.2))], 'N': H[:2]}, 'gable', k.v('hall_ridge') - h2, T, 0.35, 'y', skip='W', **kw)
    g = L.f(-11.3, -8.1, -0.8, -8.1); [wall(m, g, u - 0.3, u + 0.3, *H[2]['z'], G, 0.06) for u in H[2]['at']]; ww = L.f(-11.3, 13.5, -11.3, -0.8); [wall(x, ww, 0, ww.L, k.foot, h2, C) for x in (m, far)]
    # low houses: brick to the east, a shed to the north west
    R = [dict(every=2.5, w=1.0, z=(0.9, 1.9), arch=0.45, frame=mix(B, '#000000', 0.25), nu=2)]
    house(k, L, -0.8, -11.0, 20.5, 3.3, h1, B, {'S': R, 'E': [dict(every=3, w=1.0, z=(1.0, 2.1))], 'N': R}, 'gable', k.v('low_ridge') - h1, T, 0.5, **kw); house(k, L, -4.8, -11.0, -0.8, -8.1, h1 + 0.6, C, {'S': [dict(n=1, w=1.1, z=(0.2, 2.3), c='#5c5650')]}, h=0.0, skip='N', rc=T); house(k, L, -21.5, -0.8, -16.3, 13.5, h1, C, {'W': [dict(every=3, w=1.2, z=(0.9, 2.3))]}, 'gable', 1.4, T, 0.3, 'y', skip='S', **kw)
    chimney(k, o.parts['w198342352'], k.v('chimney.height'), k.v('colours.chimney'))

def sheds(k, rec, o):
    """rows of old sheds, each with its stepped gable: the parts of the record, ridge along the longer side unless the part says otherwise"""
    from .parts_heritage import Loc
    m, far = k.near, k.far; W, T, G = (k.v('colours.' + c) for c in ('wall', 'tile', 'glass')); a = k.v('axis'); L = Loc(k); inv = lambda p: ((p[0] - L.x) * L.c + (p[1] - L.y) * L.s, -(p[0] - L.x) * L.s + (p[1] - L.y) * L.c); e, h = k.v('eave'), k.v('ridge') - k.v('eave'); dk = mix(W, '#000000', 0.25); tw = k.v('gable_wall')
    for i, r in o.parts.items():
        q = [inv(p) for p in r]; x0, x1, y0, y1 = min(p[0] for p in q), max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q); t = k.v('trim', {}).get(i, [0, 0, 0, 0]); x0 += t[0]; y0 += t[1]; x1 -= t[2]; y1 -= t[3]; along = 'x' if x1 - x0 > y1 - y0 else 'y'
        ends = 'EW' if along == 'x' else 'NS'; R = {s: [dict(every=4.4, w=1.8, z=(1.1, 2.9), nu=3, nz=2)] for s in 'NESW' if s not in ends}
        F = house(k, L, x0, y0, x1, y1, e, W, R, 'gable', h, T, 0.35, along, glass=G, bar='#8a8378', bands=[(e - 0.3, e, dk, 0.1)])
        for s in ends:  # the gable wall stands above the roof, stepped at the shoulders
            f = F[s]; c = f.L / 2; sl = h / c; P = [(0, e + 0.9), (f.L * 0.16, e + 0.9), (f.L * 0.16, e + sl * f.L * 0.16 + 0.75), (c, e + h + 0.75), (f.L * 0.84, e + sl * f.L * 0.16 + 0.75), (f.L * 0.84, e + 0.9), (f.L, e + 0.9)]
            for x in (m, far): x.face(W, [f.at(0, 0.06, e), f.at(f.L, 0.06, e)] + [f.at(u, 0.06, z) for u, z in ((f.L, e + 0.9), (f.L * 0.84, e + 0.9), (f.L * 0.84, P[2][1]), (c, P[3][1]), (f.L * 0.16, P[2][1]), (f.L * 0.16, e + 0.9), (0, e + 0.9))]) if 0 else [x.quad(W, f.at(p, 0.06, e), f.at(q2, 0.06, e), f.at(q2, 0.06, zb), f.at(p, 0.06, za)) for p, za, q2, zb in ((0, e + 0.9, f.L * 0.16, e + 0.9), (f.L * 0.16, P[2][1], c, P[3][1]), (c, P[3][1], f.L * 0.84, P[2][1]), (f.L * 0.84, e + 0.9, f.L, e + 0.9))]
            bar(m, [f.at(u, -tw / 2 + 0.06, z) for u, z in ((f.L * 0.16, P[2][1]), (c, P[3][1]), (f.L * 0.84, P[2][1]))], tw + 0.2, 0.2, dk); [block(m, f, a1, a2, e + 0.85, e + 1.05, dk, 0.16, -tw) for a1, a2 in ((0, f.L * 0.17), (f.L * 0.83, f.L))]
            b = Frame(f.at(f.L, -tw)[:2], f.at(0, -tw)[:2]); [m.quad(W, b.at(p, 0, e), b.at(q2, 0, e), b.at(q2, 0, zb), b.at(p, 0, za)) for p, za, q2, zb in ((f.L * 0.16, P[2][1], c, P[3][1]), (c, P[3][1], f.L * 0.84, P[2][1]))]
            w = min(4.0, f.L * 0.3); [wall(x, f, c - w / 2, c + w / 2, 0, 3.0, '#33302c', 0.16) for x in (m, far)]; block(m, f, c - w / 2 - 0.5, c + w / 2 + 0.5, 3.2, 3.45, dk, 1.0)
            for z in (e - 0.1, e + 1.7):
                if e + h > z + 1.6 and z > 3.6: [wall(m, f, c + d * 1.15 - 0.42, c + d * 1.15 + 0.42, z, z + 0.7, '#4b463f', 0.14) for d in (-1, 0, 1)]

# ---- 鐵道部 -----------------------------------------------------------------------------------------------------------------------------------------------------------------

def railway_office(k, rec, o):
    """鐵道部廳舍: two brick wings with arcades below and timber verandas above, meeting at a corner of two half-timbered towers, a bowed porch and a gable between them; slate roofs"""
    m, far = k.near, k.far; L = Loc(k); B, S, T, W, G, D = (k.v('colours.' + c) for c in ('brick', 'stone', 'tile', 'plaster', 'green', 'timber')); e, rg = k.v('eave'), k.v('ridge'); z0 = k.foot; fl = k.v('floor'); dp = k.v('wing_depth')
    for a, hip in (((-23.4, -39.1, 11.8, -24.3), (True, False)), ((20.4, -13.9, 31.9, 32.8), (False, True))):
        f = L.f(*a); n = round(f.L / k.v('bay')); p = f.L / n
        for q in (m, far): wall(q, f, 0, f.L, z0, e, B); wall(q, f, 0, f.L, fl + 0.95, e - 0.35, '#4d332c', 0.06 if q is m else 0.12); block(q, f, 0, f.L, fl - 0.05, fl + 0.95, S, 0.2, faces='f+-'); wall(q, f, 0, f.L, z0, 0.55, S, 0.08)
        for i in range(n):
            u = p * (i + 0.5); arch_ring(m, f, u - 1.15, u + 1.15, 2.1, 1.1, mix(B, '#000000', 0.2), 0.35, 0.08, 8); arch_pane(m, f, u - 1.15, u + 1.15, 0.75, 2.1, 1.1, '#3a2f2b', 0.05, 8); far.face('#4a322c', [f.at(u - 1.1, 0.12, 0.7), f.at(u + 1.1, 0.12, 0.7), f.at(u + 1.0, 0.12, 2.7), f.at(u, 0.12, 3.2), f.at(u - 1.0, 0.12, 2.7)])
            wall(m, f, u - 0.6, u + 0.6, fl + 0.95, e - 0.8, G, 0.1); [wall(m, f, u + s * 0.3 - 0.2, u + s * 0.3 + 0.2, fl + 1.7, e - 1.0, '#9fb0a6', 0.14) for s in (-1, 1)]
            for d in (-0.3, 0.3):
                if 0.2 < p * i + d: x, y, _ = f.at(p * i + d, 0.05); m.cyl(S, x, y, fl + 0.95, 0.15, e - fl - 1.3, 6, cap=False)
            with m.fine(): [wall(m, f, u - p * 0.36 + 0.42 * j, u - p * 0.36 + 0.42 * j + 0.16, fl + 0.15, fl + 0.75, mix(S, '#000000', 0.35), 0.24) for j in range(int(p * 0.72 / 0.42))]
        g = [f, f.side(f.L, -dp, 0) if hip[1] else None, f.side(0, -dp, 0) if hip[0] else None]
        for j, s in ((1, f.L), (2, 0)):  # the end wall of the wing, plain with two rows of windows
            if g[j]: E = Frame(f.at(s, 0 if j == 1 else -dp)[:2], f.at(s, -dp if j == 1 else 0)[:2]); panes(k, E, 0, E.L, z0, e, B, [dict(every=4, w=1.2, z=(1.0, 3.0), frame=S), dict(every=4, w=1.2, z=(fl + 0.9, e - 0.7), frame=S)], glass=G)
        b = Frame(f.at(f.L, -dp)[:2], f.at(0, -dp)[:2]); panes(k, b, 0, b.L, z0, e, B, [dict(every=4, w=1.3, z=(1.0, 3.0)), dict(every=4, w=1.3, z=(fl + 0.9, e - 0.7))], glass=G)
        for q in (m, far): hip_roof(q, f, 0 if hip[0] else -1.2, f.L if hip[1] else f.L + 1.2, -dp, 0, e, rg - e, T, 0.9, hip, soffit='#6a5a4c' if q is m else None)
        for i in range(k.v('dormers')):  # dormers on the slope
            u = f.L * (i + 0.5) / k.v('dormers'); sl = (rg - e) / (dp / 2 + 0.9); z = e + sl * 3.4
            for q in (m, far): g = f.sub(0, None, -2.4); block(q, g, u - 1.3, u + 1.3, z - 1.1, z + 0.75, B if q is far else D, 0, -3.5, faces='flr'); shed_roof(q, g, u - 1.6, u + 1.6, -5.0, 0.35, z + 1.35, z + 0.75, T)
            [wall(m, f.sub(0, None, -2.4), u - 1.0 + 0.7 * j, u - 0.4 + 0.7 * j, z - 0.35, z + 0.55, '#c9cfc8', 0.05) for j in range(3)]
    # the corner
    g = L.f(11.8, -24.3, 20.4, -13.9); c = g.L / 2; tw, to = k.v('tower.width'), k.v('tower.offset'); tb, te, tr = k.v('tower.brick'), k.v('tower.eave'), k.v('tower.top')
    for s in (-1, 1):
        u = c + s * to; r = [g.at(u + x, y)[:2] for x, y in ((-tw / 2, -4.5), (-tw / 2, 0.4), (-tw / 2 + 1, 1.3), (tw / 2 - 1, 1.3), (tw / 2, 0.4), (tw / 2, -4.5))]; r = ccw(r)
        for q in (m, far):
            q.prism(B, r, z0, tb); q.prism(W, r, tb, te); pyramid(q, r, te, tr - te, T, 0.8, soffit='#6a5a4c' if q is m else None); q is m and (ring_band(q, r, tb - 0.1, tb + 0.12, D, 0.08), ring_band(q, r, te - 0.25, te, D, 0.1), ring_band(q, r, z0, 0.7, S, 0.08))
        t = g.sub(u - tw / 2 + 1, u + tw / 2 - 1, 1.3); w = t.L; h = w / 2 - 0.35
        for x in (0, w): block(m, t, x - 0.1, x + 0.1, tb, te, D, 0.06, faces='flr')
        for za, zb in ((4.6, 7.0), (tb + 0.4, te - 0.5)): wall(m, t, w / 2 - h, w / 2 + h, za, zb, G, 0.08); [wall(m, t, w / 2 - h + 0.12 + (h - 0.04) * j, w / 2 - h + (h - 0.04) * (j + 1), za + 0.15, zb - 0.15, '#6f8a80', 0.12) for j in (0, 1)]; wall(far, t, w / 2 - h, w / 2 + h, za, zb, G, 0.12)
        arch_ring(m, t, w / 2 - 0.5, w / 2 + 0.5, 2.2, 0.5, S, 0.2, 0.08); arch_pane(m, t, w / 2 - 0.5, w / 2 + 0.5, 1.2, 2.2, 0.5, '#4d7a72', 0.05)
        for e2 in ((-tw / 2, -4.5, -tw / 2, 0.4), (tw / 2, 0.4, tw / 2, -4.5)): x = Frame(g.at(u + e2[0], e2[1])[:2], g.at(u + e2[2], e2[3])[:2]); [wall(m, x, 4.9 * j / 3 - 0.09 if j else 0, 4.9 * j / 3 + 0.09, tb, te, D, 0.06) for j in range(3)]; wall(m, x, 1.8, 3.1, tb + 0.4, te - 0.5, G, 0.08)
    # bowed porch: OSM shows the bow
    a = c - to + tw / 2; b = c + to - tw / 2; bow = k.v('porch.bow'); hp = k.v('porch.height'); n = 6; pt = lambda i: (a + (b - a) * i / n, bow * (1 - (2 * i / n - 1) ** 4) ** 0.5 if 0 < i < n else 0.0); P = [pt(i) for i in range(n + 1)]
    for (u, v), (x, y) in zip(P, P[1:]):
        f = Frame(g.at(u, v)[:2], g.at(x, y)[:2])
        for q in (m, far): wall(q, f, 0, f.L, z0, hp, B); wall(q, f, 0, f.L, z0, 0.7, S, 0.06); block(q, f, 0, f.L, hp - 0.95, hp, S, 0.12, -0.3, faces='fb+-')
    for q in (m, far): q.face(mix(S, '#000000', 0.2), [g.at(u, v, hp - 0.9) for u, v in P][::1])
    f = g.sub(0, None, bow); arch_ring(m, f, c - 1.35, c + 1.35, 2.35, 1.35, B, 0.5, 0.16, 10, 0.2); arch_pane(m, f, c - 1.35, c + 1.35, 0.45, 2.35, 1.35, G, 0.1, 10); wall(far, f, c - 1.2, c + 1.2, 0.4, 3.4, G, 0.15); steps(m, f, c - 3.2, c + 3.2, 3, 0.16, 0.45, S, 0.1)
    for s in (-1, 1):  # the windows with little columns
        w = g.sub(0, None, bow * 0.93); u = c + s * (b - a) * 0.36; wall(m, w, u - 0.95, u + 0.95, 1.5, 3.2, '#5b4a44', 0.14); block(m, w, u - 1.1, u + 1.1, 3.2, 3.5, S, 0.4); block(m, w, u - 1.1, u + 1.1, 1.3, 1.5, S, 0.4)
        for d in (-0.85, 0, 0.85): x, y, _ = w.at(u + d, 0.28); m.cyl(S, x, y, 1.5, 0.12, 1.7, 6, cap=False)
    # upper bay and gable, drawn back
    w = g.sub(0, None, -0.6); zg = k.v('gable.top'); ze = k.v('gable.eave')
    for q in (m, far): q.face(B, [w.at(a, 0, hp - 1), w.at(b, 0, hp - 1), w.at(b, 0, ze), w.at(c, 0, zg - 0.3), w.at(a, 0, ze)])
    zq = (hp + ze) / 2 + 0.6; v = 0.06; m.face(W, [w.at(a + 0.8, v, zq + 0.4), w.at(b - 0.8, v, zq + 0.4), w.at(b - 0.3, v, ze - 0.1), w.at(c, v, zg - 0.6), w.at(a + 0.3, v, ze - 0.1)]); far.face(W, [w.at(a + 0.8, 0.12, zq), w.at(b - 0.8, 0.12, zq), w.at(b - 0.3, 0.12, ze), w.at(c, 0.12, zg - 0.6), w.at(a + 0.3, 0.12, ze)])
    for i in range(9): u = a + 0.6 + (b - a - 1.2) * i / 8; top = zg - 0.55 - (zg - ze) * abs(u - c) / (b - c); wall(m, w, u - 0.08, u + 0.08, zq + 0.3, top, D, 0.12)
    r = ccw([g.at(c + x, y)[:2] for x, y in ((-2.1, -0.6), (2.1, -0.6), (2.1, 0.3), (1.3, 1.2), (-1.3, 1.2), (-2.1, 0.3))]); zb = zq + 0.5
    for q in (m, far): q.prism(W, r, hp - 0.9, zb); pyramid(q, r, zb, 1.1, k.v('colours.copper'), 0.4, cut=0.45, lid=k.v('colours.copper'))
    for za, zc in ((hp, zb - 0.35),):
        t = g.sub(c - 1.3, c + 1.3, 1.2); wall(m, t, 0.15, 2.45, za, zc, G, 0.06); [wall(m, t, 0.25 + 1.12 * j, 1.23 + 1.12 * j, za + 0.15, zc - 0.15, '#7f9a90', 0.1) for j in (0, 1)]; wall(far, t, 0.15, 2.45, za, zc, G, 0.12)
        for p1, p2 in (((-2.1, 0.3), (-1.3, 1.2)), ((1.3, 1.2), (2.1, 0.3))): x = Frame(g.at(c + p1[0], p1[1])[:2], g.at(c + p2[0], p2[1])[:2]); wall(m, x, 0.15, x.L - 0.15, za, zc, G, 0.06)
    ring_band(m, r, zb - 0.2, zb, D, 0.1)
    for q in (m, far):  # the gable's roof runs back into the main roofs
        y = Frame(g.at(c, 0.4)[:2], g.at(c, -16)[:2]); gable_roof(q, Frame(g.at(b, 0.4)[:2], g.at(b, -16)[:2]), 0, 16.4, -(b - a), 0, ze, zg - ze, T, 0.5)
    q = o.parts['w550662349']; [t.prism(B, list(q), k.ground(*q.c) - 0.4, 3.4) or pyramid(t, list(q), 3.4, 2.4, T, 0.5) for t in (m, far)]

def brick_hall(k, rec, o):
    """原臺北工場: a square brick workshop: a high middle with a round-topped gable, low sides with small round gables at the corners, white copings; both ends alike (the north one is not seen in any photo)"""
    m, far = k.near, k.far; L = Loc(k); B, W, G, T = (k.v('colours.' + c) for c in ('brick', 'white', 'glass', 'roof')); a = k.v('half'); e = k.v('eave'); zt = k.v('crest'); dk = mix(B, '#000000', 0.3); n = a * k.v('nave_share'); zg = k.v('gable'); z0 = k.foot
    R = [dict(every=4.4, w=1.5, z=(0.9, 3.4), arch=0.35, frame=dk, nu=4)]; F = house(k, L, -a, -a, a, a, e, B, {'E': R, 'W': R}, h=0.0, rc=T, glass=G, bar='#5d5a56', bands=[(e - 0.3, e, W, 0.12)])
    for q in (m, far): gable_roof(q, F['E'], 0.4, 2 * a - 0.4, -a - n, -a + n, e, zg - e, T, 0.0)
    for f in (F['S'], F['N']):
        c = a; w = L and 2.6; P = [(c - n, e), (c - w, zg - 0.3)]
        for q in (m, far): q.face(B, [f.at(c - n, 0.05, e), f.at(c + n, 0.05, e), f.at(c + w, 0.05, zg - 0.3), f.at(c - w, 0.05, zg - 0.3)]); A = arch(c - w, c + w, zg - 0.3, zt - zg - 0.4, 10 if q is m else 4); [q.quad(B, f.at(p, 0.05, zg - 0.31), f.at(r, 0.05, zg - 0.31), f.at(r, 0.05, s), f.at(p, 0.05, h)) for (p, h), (r, s) in zip(A, A[1:])]
        for s in (-1, 1): bar(m, [f.at(c + s * n, -0.1, e + 0.1), f.at(c + s * (w + 0.3), -0.1, zg - 0.3)], 0.5, 0.35, W); bar(far, [f.at(c + s * n, -0.1, e + 0.1), f.at(c + s * (w + 0.3), -0.1, zg - 0.3)], 0.5, 0.35, W)
        arch_ring(m, f, c - w, c + w, zg - 0.3, zt - zg - 0.4, W, 0.5, 0.25, 12, 0.5); arch_ring(far, f, c - w, c + w, zg - 0.3, zt - zg - 0.4, W, 0.5, 0.2, 5); [block(m, f, c + s * w - 0.45, c + s * w + 0.45, zg - 0.9, zg + 0.2, W, 0.3, -0.3) for s in (-1, 1)]; m.lathe(W, *f.at(c, -0.05)[:2], [(0.42, zt), (0.5, zt + 0.35), (0.25, zt + 0.8), (0.0, zt + 1.3)], 8)
        for s in (-1, 1):  # corner gables
            u = c + s * (a - 2.6); arch_ring(m, f, u - 1.5, u + 1.5, e, 1.1, W, 0.35, 0.2, 8, 0.4); arch_pane(m, f, u - 1.5, u + 1.5, e - 0.02, e, 1.1, B, 0.04, 8); far.face(W, [f.at(u - 1.8, 0.1, e), f.at(u + 1.8, 0.1, e), f.at(u + 1.0, 0.1, e + 1.2), f.at(u - 1.0, 0.1, e + 1.2)]); arch_ring(m, f, u - 1.7, u + 1.7, 3.5, 0.6, dk, 0.35, 0.06, 6); arch_pane(m, f, u - 1.0, u + 1.0, 0.8, 3.2, 0.35, G, 0.06, 6)
            for d in (3.6, 5.4): u = c + s * (d + 0.6); arch_pane(m, f, u - 0.65, u + 0.65, 0.9, 3.4, 0.3, G, 0.06, 6); arch_ring(m, f, u - 0.65, u + 0.65, 3.4, 0.3, dk, 0.25, 0.05, 6); wall(far, f, u - 0.65, u + 0.65, 0.9, 3.6, G, 0.12)
            block(m, f, c + s * 3.6 - 0.35, c + s * 3.6 + 0.35, z0, e + 0.6, B, 0.45, faces='flr+'); u = c + s * 0.8; arch_pane(m, f, u - 0.5, u + 0.5, zg - 1.9, zg - 0.3, 0.45, G, 0.09, 6); arch_ring(m, f, u - 0.5, u + 0.5, zg - 0.3, 0.45, W, 0.16, 0.12, 6)
        for q in (m, far): band(q, f, 0, 2 * a, e - 0.3, e, W, 0.12); block(q, f, c - 3.3, c + 3.3, z0, e - 0.2, B, 0.4, faces='flr+')
        pediment(m, f, c - 3.6, c + 3.6, e - 0.2, 1.6, W, 0.55, field=B, rim=0.3); far.face(W, [f.at(c - 3.6, 0.5, e - 0.2), f.at(c + 3.6, 0.5, e - 0.2), f.at(c, 0.5, e + 1.4)])
        arch_ring(m, f, c - 2.0, c + 2.0, 2.2, 1.0, W, 0.45, 0.5, 10); arch_pane(m, f, c - 2.0, c + 2.0, 0, 2.2, 1.0, '#4b4540', 0.45, 10); wall(far, f, c - 2, c + 2, 0, 3, '#4b4540', 0.5)
        for d in (-1.25, 0, 1.25): arch_pane(m, f, c + d - 0.36, c + d + 0.36, 4.0, 5.1, 0.36, G, 0.45, 6)
        band(m, f, c - 1.9, c + 1.9, 3.75, 3.95, W, 0.5)

# ---- 國家圖書館 -----------------------------------------------------------------------------------------------------------------------------------------------------------

def reading_box(k, rec, o):
    """國家圖書館: a long box of brown-pink tiles with pairs of slits, on a deep white coffered band over dark glass; the front looks along local +x to the road"""
    m, far = k.near, k.far; L = Loc(k); T, W, G, S = (k.v('colours.' + c) for c in ('tile', 'white', 'glass', 'stairs')); top, zb = k.v('eave'), k.v('box_foot'); z0 = k.foot; re = k.v('recess'); fl = k.v('platform'); cz = zb - 0.9; dk = mix(T, '#000000', 0.12)
    F = [k.edge(i) for i in range(len(o))]
    for f in F:
        front = f.n[0] * L.c + f.n[1] * L.s > 0.95
        n = max(1, round(f.L / k.v('slit_pitch'))); H = [f.L * (i + 0.5) / n + d for i in range(n) for d in (-0.38, 0.38)] if f.L > 5 else []
        for q in (m, far): wall(q, f, 0, f.L, zb, top, T); block(q, f, 0, f.L, cz, zb, W, 0.25, -0.2, faces='f+-')
        [wall(m, f, u - 0.17, u + 0.17, zb + 1.6, zb + 3.7, '#39332f', 0.05) for u in H]; H and wall(far, f, H[0], H[-1], zb + 1.6, zb + 3.7, mix(T, '#39332f', 0.13), 0.12); block(m, f, 0, f.L, top - 0.25, top, dk, 0.08, faces='f+-')
        with m.fine(): courses(m, f, 0, f.L, [(zb + 0.75 * i, zb + 0.75 * i + 0.04) for i in range(1, int((top - zb) / 0.75))], [(u - 0.2, u + 0.2, zb + 1.5, zb + 3.8) for u in H], dk, 0.04)
        if not front or f.L < 12:
            for q in (m, far): wall(q, f, 0, f.L, z0, cz, T)
            if f.L > 12: panes(k, f, 0, f.L, cz - 0.02, cz - 0.01, T); [wall(q, f, 1, f.L - 1, a, a + 2.2, G, 0.06 if q is m else 0.12) for q in (m, far) for a in (3.6, 7.8, 12.0) if a + 2.2 < cz and (q is m or f.L > 25) and (q is m or a < 12)]
            continue
        g = f.sub(0, None, -re)
        for q in (m, far): wall(q, g, 0, f.L, fl, cz, G); wall(q, f, 0, f.L, z0, fl, W); q.quad(W, f.at(0, 0, fl), f.at(f.L, 0, fl), f.at(f.L, -re, fl), f.at(0, -re, fl)); q.quad(mix(W, '#000000', 0.18), f.at(0, -re, cz), f.at(f.L, -re, cz), f.at(f.L, 0, cz), f.at(0, 0, cz)); [q.quad(W, *(p if s else p[::-1])) for s, p in ((1, [f.at(0, 0, fl), f.at(0, -re, fl), f.at(0, -re, cz), f.at(0, 0, cz)]), (0, [f.at(f.L, 0, fl), f.at(f.L, -re, fl), f.at(f.L, -re, cz), f.at(f.L, 0, cz)]))]
        zm = (fl + cz) / 2
        for q in (m, far): block(q, g, 0, f.L, zm - 0.6, zm + 0.6, W, 0.9, faces='f+-')
        n = max(2, round(f.L / k.v('column_pitch')))
        for i in range(n + 1): x, y, _ = f.at(min(f.L - 0.6, max(0.6, f.L * i / n)), -0.7); m.cyl(W, x, y, fl, 0.5, cz - fl, 10, cap=False); i % 2 == 0 and far.box(W, x, y, fl, 0.9, 0.9, cz - fl, f.yaw, faces='nesw')
        N = int(f.L / 1.6); [wall(m, g, f.L * i / N - 0.05, f.L * i / N + 0.05, a, b, '#5d6266', 0.05) for i in range(1, N) for a, b in ((fl, zm - 0.6), (zm + 0.6, cz))]
        with m.fine(): [block(m, f, f.L * i / N * 1.0 - 0.1, f.L * i / N + 0.1, cz - 0.45, cz, W, 0, -re, faces='lr-') for i in range(1, N, 2)]
    # entrance: the hanging tile panel, stairs of red brick
    f = max((q for q in F if q.n[0] * L.c + q.n[1] * L.s > 0.95), key=lambda q: q.L); c = f.uv(*L.p(0, k.v('entrance.y')))[0]; w = k.v('entrance.width') / 2; za, zb2 = k.v('entrance.z'); out = k.v('entrance.out')
    for q in (m, far): block(q, f, c - w, c + w, za, zb2, T, out, -re, faces='flr+-'); block(q, f, c - w - 0.2, c + w + 0.2, za - 1.1, za, W, out + 0.25, -re, faces='flr+-')
    for s in (-0.62, 0.62): x, y, _ = f.at(c + s * w, out - 0.6); m.cyl(W, x, y, fl, 0.5, za - 1.1 - fl, 10, cap=False)
    with m.fine(): courses(m, f, c - w, c + w, [(za + 0.75 * i, za + 0.75 * i + 0.04) for i in range(1, int((zb2 - za) / 0.75))], [], dk, out + 0.04)
    n = round((fl - 0.1) / 0.17); sw = k.v('entrance.stairs') / 2
    for q in (m, far): block(q, f, c - w - 3, c + w + 3, z0, fl, W, out, faces='flr+')
    steps(m, f, c - sw, c + sw, n, fl / n, 0.32, S, out, cheeks='#cbc6bb', cw=0.6); far.quad(S, f.at(c - sw, out + n * 0.32, 0), f.at(c + sw, out + n * 0.32, 0), f.at(c + sw, out, fl), f.at(c - sw, out, fl))
    # the stone with the name, right to left, to the right of the stairs
    t = rec['text'][0]['v']; u = c + sw + 5.6; g = f.sub(0, None, out + n * 0.32 - 0.8); z = k.ground(*g.at(u)[:2]); block(m, g, u - 3.4, u + 3.4, z - 0.3, z + 1.65, '#b5b0a3', 0.25, -0.25); block(far, g, u - 3.4, u + 3.4, z - 0.3, z + 1.65, '#b5b0a3', 0.25, -0.25); k.text(t, g, u, z + 0.45, 0.8, '#4a4a48', 0.31, 0.3)
    for q in (m, far): q.polygon('#8e8a82', o, top - 0.3, o.holes); [wall(q, k.edge(i, h), 0, k.edge(i, h).L, top - 8, top, T) for h in o.holes for i in range(0)]
    for h in o.holes:
        for q in (m, far): q.prism('#6d7479', h[::1], top - 0.3, top + 1.2, top='#7b868d')

# ---- 臺北賓館 -------------------------------------------------------------------------------------------------------------------------------------------------------------

def guest_house(k, rec, o):
    """臺北賓館: two storeys of grey stone with arcades below and columns above, steep slate roofs with dormers, a corner tower with a copper tent roof. Mostly hidden by trees from the road"""
    m, far = k.near, k.far; L = Loc(k); S, D, T, T2, C = (k.v('colours.' + c) for c in ('stone', 'dark', 'slate', 'metal', 'copper')); e = k.v('eave'); z0 = k.foot; fl = k.v('floor'); ds = mix(S, '#000000', 0.15)
    lx = lambda f, t=0.5: (lambda p: ((p[0] - L.x) * L.c + (p[1] - L.y) * L.s, (p[1] - L.y) * L.c - (p[0] - L.x) * L.s))(f.at(f.L * t))
    E = [k.edge(i) for i in range(len(o))]; low = lambda f: 'porch' if lx(f)[1] < -15.6 else 'bay' if lx(f)[1] > 14.35 and lx(f)[0] < -13.6 else ''
    main = [f for f in E if not low(f)] + [L.f(-3.1, -15.5, 4.6, -15.45), L.f(-13.5, 14.4, -22.4, 14.3)]
    for f in E:  # the round bay: one storey with a balcony on top
        if low(f) == 'bay':
            for q in (m, far): wall(q, f, 0, f.L, z0, fl + 0.1, S); block(q, f, 0, f.L, fl + 0.1, fl + 1.0, S, 0.1, -0.2, faces='fb+')
            band(m, f, 0, f.L, fl - 0.25, fl + 0.1, ds, 0.2)
            if f.L > 1.2: arch_pane(m, f, f.L / 2 - 0.5, f.L / 2 + 0.5, 1.2, 3.0, 0.5, D, 0.05, 6); arch_ring(m, f, f.L / 2 - 0.5, f.L / 2 + 0.5, 3.0, 0.5, ds, 0.2, 0.08, 6)
    for q in (m, far): q.polygon(ds, ccw([f.at(0)[:2] for f in E if low(f) == 'bay'] + [L.p(-22.4, 14.3)]), fl + 0.1)
    P = L.f(-3.1, -22.5, 4.6, -22.5); n = P.L  # the porch before the entrance: columns, a balcony on top
    for q in (m, far): r = ccw(L.rect(-3.1, -22.5, 4.6, -15.4)); q.prism(S, r, fl - 0.9, fl + 0.1, top=ds, under=ds); q.prism(ds, r, z0, 0.35, top=ds)
    for q in ((P, n), (L.f(4.6, -22.5, 4.6, -15.4), 7.1), (L.f(-3.1, -15.4, -3.1, -22.5), 7.1)): balustrade(m, q[0], 0, q[1], fl + 0.1, 0.95, S, -0.15, 0.2, 0.5, None, 0.5)
    for x, y in ((-2.5, -21.9), (-1.4, -21.9), (2.9, -21.9), (4.0, -21.9), (-2.5, -18.4), (4.0, -18.4)): m.cyl(S, *L.p(x, y), 0.35, 0.32, fl - 1.25, 8, cap=False); y < -20 and far.box(S, *L.p(x, y), 0.35, 0.6, 0.6, fl - 1.25, L.f(0, 0, 1, 0).yaw, faces='nesw')
    for f in main:
        L1 = f.L; n = int(L1 / k.v('bay')); p = L1 / max(n, 1)
        for q in (m, far): wall(q, f, 0, L1, z0, e, S)
        n > 3 and [wall(far, f, p * 0.2, L1 - p * 0.2, a, b, mix(S, D, 0.6), 0.12) for a, b in ((0.8, 3.4), (fl + 1.0, e - 1.2))]
        if L1 > 3: [band(m, f, 0, L1, a, b, ds, w) for a, b, w in ((fl - 0.25, fl + 0.1, 0.18), (e - 0.5, e, 0.4))]; block(m, f, 0, L1, z0, 0.7, ds, 0.12, faces='f+')
        for j in range(n):
            u = p * (j + 0.5); w = min(1.1, p * 0.3); arch_pane(m, f, u - w, u + w, 0.8, 2.7, w * 0.95, D, 0.05, 6); arch_ring(m, f, u - w, u + w, 2.7, w * 0.95, ds, 0.25, 0.08, 6); wall(m, f, u - w, u + w, fl + 1.0, e - 1.2, D, 0.05); block(m, f, u - w, u + w, fl + 0.1, fl + 1.0, S, 0.12, faces='f+')
            1 < n < 4 and [wall(far, f, u - w, u + w, a, b, D, 0.12) for a, b in ((0.8, 3.4), (fl + 1.0, e - 1.2))]
            for d in (-0.5, 0.5):
                if n > 1 and (j or d > 0): x, y, _ = f.at(p * j + d * 0.55 + (0.2 if not j else 0), 0.28); m.cyl(S, x, y, fl + 0.1, 0.17, e - fl - 0.6, 6, cap=False)
    zr = k.v('ridge'); h1 = k.v('steep')
    for x0, y0, x1, y1, h, d in k.v('roofs'):
        r = ccw(L.rect(x0, y0, x1, y1)); [mansard(q, r, e, h1 * h, 1.5 * h, T, (zr - e - h1) * h, T2, 0.35) for q in (m, far)]
        for g in L.four(x0, y0, x1, y1).values():
            for j in range(int(g.L / d) if d else 0): u = g.L * (j + 0.5) / int(g.L / d); block(m, g, u - 0.75, u + 0.75, e + 0.4, e + 2.0, S, 0.1, -1.6, faces='flr+'); wall(m, g, u - 0.45, u + 0.45, e + 0.6, e + 1.8, D, 0.14)
    x0, y0, x1, y1 = k.v('pavilion'); f = L.f(x0, y0, x1, y0)  # the middle with its gable
    for q in (m, far): block(q, f, 0, f.L, e - 0.2, e + 1.9, S, 0.05, -4); q.face(S, [f.at(-0.3, 0.1, e + 1.9), f.at(f.L + 0.3, 0.1, e + 1.9), f.at(f.L / 2, 0.1, e + 4.0)]); q.face(S, [f.at(f.L + 0.3, -0.5, e + 1.9), f.at(-0.3, -0.5, e + 1.9), f.at(f.L / 2, -0.5, e + 4.0)]); [q.quad(ds, f.at(a, 0.1, za), f.at(b, 0.1, zb), f.at(b, -0.5, zb), f.at(a, -0.5, za)) for a, za, b, zb in ((f.L + 0.3, e + 1.9, f.L / 2, e + 4.0), (f.L / 2, e + 4.0, -0.3, e + 1.9))]; mansard(q, ccw(L.rect(x0 + 0.4, y0 + 0.8, x1 - 0.4, y0 + 8)), e + 1.0, h1 + 1.2, 1.4, T, 0.8, T2, 0.2)
    f = L.f(-3.1, -15.55, 4.6, -15.55); c = f.L / 2; arch_pane(m, f, c - 0.8, c + 0.8, e + 2.3 - 4.9, e - 1.5, 0.8, D, 0.1, 8); arch_ring(m, f, c - 0.8, c + 0.8, e - 1.5, 0.8, ds, 0.25, 0.14, 8); wall(m, f, c - 1.0, c + 1.0, 0.35, 3.2, D, 0.1); d = f.sub(0, None, -1.0); [block(q, d, c - 1.0, c + 1.0, e + 3.2, e + 6.4, S, 0.4, -1.4, faces='flr+') for q in (m, far)]; wall(m, d, c - 0.6, c + 0.6, e + 3.7, e + 5.9, '#a8703c', 0.45)
    x, y, s = k.v('tower.at'); r = ccw(L.rect(x - s / 2, y - s / 2, x + s / 2, y + s / 2)); zt = k.v('tower.eave')
    for q in (m, far): q.prism(S, r, z0, zt); pyramid(q, r, zt, k.v('top') - zt, C, 0.5); ring_band(q, r, zt - 0.35, zt, ds, 0.3)
    for i in range(4):  # three round windows under its eave, two rows below
        f = k.edge(i, r); band(m, f, 0, s, e - 0.1, e + 0.4, ds, 0.2); band(m, f, 0, s, fl - 0.25, fl + 0.1, ds, 0.15); wall(far, f, s * 0.2, s * 0.8, zt - 2.9, zt - 0.9, mix(S, D, 0.6), 0.12)
        for d in (-0.27, 0, 0.27): u = s * (0.5 + d); arch_pane(m, f, u - 0.6, u + 0.6, zt - 2.9, zt - 1.6, 0.6, '#8a6238', 0.05, 6); arch_ring(m, f, u - 0.6, u + 0.6, zt - 1.6, 0.6, ds, 0.2, 0.08, 6); d and [wall(m, f, u - 0.5, u + 0.5, a, a + 1.8, '#8a6238', 0.05) for a in (1.4, fl + 1.4)]

def stone_wall(k, rec, o):
    """the wall round the 臺北賓館: grey stone, a pier every few metres, one large panel below and three small ones above a ledge; the main gate of two posts with lamps and iron leaves"""
    m, far = k.near, k.far; S, P, G = (k.v('colours.' + c) for c in ('stone', 'post', 'gold')); h, t, step = k.v('height'), k.v('thick'), k.v('bay'); dk, lt = mix(S, '#000000', 0.14), mix(S, '#ffffff', 0.14); zl = h * 0.62; Q = k.v('line')
    for a, b in zip(Q, Q[1:]):
        f = Frame(b, a) if rec['line_side'] == 'left' else Frame(a, b)
        if f.L < 1: continue
        n = max(1, round(f.L / step)); p = f.L / n; Z = [k.ground(*f.at(p * i)[:2]) for i in range(n + 1)]; za = min(Z) - 0.6
        for i in range(n):
            u, w = p * i, p * (i + 1); z = (Z[i] + Z[i + 1]) / 2; bk = Frame(f.at(w, -t)[:2], f.at(u, -t)[:2]); wall(m, f, u, w, z - 0.8, z + h, S); wall(m, bk, 0, p, z - 0.8, z + h, S); block(m, f, u, w, z + zl, z + zl + 0.22, lt, 0.12, faces='f+'); block(m, f, u, w, z + h - 0.18, z + h, lt, 0.14, -t - 0.14, faces='fb+'); wall(m, f, u, w, z - 0.8, z + 0.45, dk, 0.08)
            wall(m, f, u + 0.75, w - 0.75, z + 0.7, z + zl - 0.3, dk, 0.05); wall(m, f, u + 0.9, w - 0.9, z + 0.85, z + zl - 0.45, lt, 0.08)
            with m.fine(): [wall(m, f, u + 0.6 + (p - 1.2) * (j + 0.06) / 3, u + 0.6 + (p - 1.2) * (j + 0.94) / 3, z + zl + 0.38, z + h - 0.36, dk, 0.05) for j in range(3)]
            block(m, f, u - 0.3 if i else 0, u + 0.3, z - 0.8, z + h + 0.08, S, 0.2, faces='flr')
        zz = sum(Z) / len(Z); wall(far, f, 0, f.L, zz - 0.8, zz + h, S); bk = Frame(f.at(f.L, -t)[:2], f.at(0, -t)[:2]); wall(far, bk, 0, f.L, zz - 0.8, zz + h, S); k.solid([f.at(0, -t)[:2], f.at(f.L, -t)[:2], f.at(f.L)[:2], f.at(0)[:2]], h)
    g = k.v('gate_line'); f = Frame(*g); w = k.v('gate_width') / 2; c = f.L / 2; hp = k.v('post_height'); z = k.ground(*f.at(c)[:2]); pw = 1.35
    for s in (-1, 1):
        u = c + s * (w + pw / 2)
        for q in (m, far): block(q, f, u - pw / 2, u + pw / 2, z - 0.5, z + hp, P, 0.5, -0.85); block(q, f, u - pw / 2 - 0.15, u + pw / 2 + 0.15, z + hp, z + hp + 0.3, lt, 0.65, -1.0)
        with m.fine(): courses(m, f, u - pw / 2, u + pw / 2, [(z + 0.5 * j, z + 0.5 * j + 0.06) for j in range(1, int(hp / 0.5))], [], dk, 0.55)
        x, y, _ = f.at(u, -0.17); m.lathe('#2f3236', x, y, [(0.16, z + hp + 0.3), (0.08, z + hp + 0.7), (0.1, z + hp + 0.9)], 6); m.lathe('#e3e1d6', x, y, [(0.12, z + hp + 0.9), (0.36, z + hp + 1.45), (0.0, z + hp + 1.6)], 8)
        v = c + s * (w + pw + k.v('side_gate') + 0.45); a, b = sorted((c + s * (w + pw), v + s * 0.45))
        for q in (m, far): block(q, f, v - 0.45, v + 0.45, z - 0.5, z + h, P, 0.2, -0.55); block(q, f, a, b, z + h - 0.75, z + h + 0.1, P, 0.25, -0.6)
        e0, e1 = sorted((v + s * 0.45, 0.0 if s < 0 else f.L))  # where the round lodges stand (not drawn: a guard post) the wall goes on
        for q in (m, far): block(q, f, e0, e1, z - 0.6, z + h, S, 0, -t, faces='fb+'); block(q, f, e0, e1, z + zl, z + zl + 0.22, lt, 0.12, faces='f+-')
        k.solid([f.at(u - pw / 2, -0.85)[:2], f.at(u + pw / 2, -0.85)[:2], f.at(u + pw / 2, 0.5)[:2], f.at(u - pw / 2, 0.5)[:2]], hp)
        # the leaves stand open, swung in
        e = f.side(c + s * w, -w, 0); a = Frame(f.at(c + s * w, 0)[:2], f.at(c + s * w * 0.9, -w)[:2]); b = Frame(a.at(a.L)[:2], a.at(0)[:2])
        for q in (a, b): [wall(m, q, a.L * j / 9 - 0.03, a.L * j / 9 + 0.03, z + 0.1, z + 3.4, G) for j in range(10)]; [wall(m, q, 0, a.L, z + y, z + y + 0.08, G) for y in (0.15, 1.3, 3.2)]

# ---- 中正紀念堂的圍牆 -----------------------------------------------------------------------------------------------------------------------------------------------------

def park_wall(k, rec, o):
    """中正紀念堂: the covered walk round the park: outside a white wall with a lattice window in every bay, inside open between white columns, blue tiles all along; corner pavilions with a double roof"""
    m, far = k.near, k.far; W, T, D, S = (k.v('colours.' + c) for c in ('white', 'tile', 'lattice', 'plinth')); h = k.v('height'); bay = k.v('bay'); ze = h - k.v('roof_rise'); lt = mix(W, '#000000', 0.12)
    for run in k.v('walks'):
        A, B = run['outside'], run['inside']  # two lines of the map, point by point, the first the one toward the street
        for (a, b), (c, d) in zip(zip(A, A[1:]), zip(B, B[1:])):
            f = Frame(a, b); n = max(1, round(f.L / bay)); g = Frame(d, c); G = [k.ground(*f.at(f.L * i / n)[:2]) for i in range(n + 1)]; zz = sum(G) / len(G)
            for q in (m, far):
                wall(q, f, 0, f.L, min(G) - 0.6, zz + ze, W); e1 = grow4(a, b, c, d, 0.55); r1, r2 = ((e1[0][0] + e1[3][0]) / 2, (e1[0][1] + e1[3][1]) / 2, zz + h), ((e1[1][0] + e1[2][0]) / 2, (e1[1][1] + e1[2][1]) / 2, zz + h)
                P = [(*p, zz + ze) for p in e1]; mat = 'tile_blue' if q is m else None
                for face, s in (([P[0], P[1], r2, r1], f.L), ([P[2], P[3], r1, r2], f.L)):
                    if mat:
                        with q.using(mat): q.face(k.v('colours.tint'), face, uv=[(0, 0), (s / 4, 0), (s / 4, 0.7), (0, 0.7)])
                    else: q.face(T, face)
                q.quad(lt, P[3], P[2], P[1], P[0]); [q.quad(W, x, y, (*y[:2], y[2] + 0.22), (*x[:2], x[2] + 0.22)) for x, y in ()]
                q is m and bar(q, [r1, r2], 0.3, 0.3, T)
            f.L > 25 and wall(far, g, 0, g.L, zz - 0.5, zz + 0.9, lt); wall(m, f, 0, f.L, min(G) - 0.6, zz + 0.8, S, 0.08); block(m, f, 0, f.L, zz + ze - 0.45, zz + ze, lt, 0.12, faces='f-')
            for i in range(n):
                u = f.L * (i + 0.5) / n; z = (G[i] + G[i + 1]) / 2; w = k.v('window') / 2; wall(m, f, u - w - 0.16, u + w + 0.16, z + 1.55, z + 1.55 + 2 * w + 0.32, lt, 0.06); wall(m, f, u - w, u + w, z + 1.71, z + 1.71 + 2 * w, D, 0.1)
                with m.fine(): [wall(m, f, u - w + 2 * w * j / 4 - 0.04, u - w + 2 * w * j / 4 + 0.04, z + 1.71, z + 1.71 + 2 * w, W, 0.14) for j in (1, 2, 3)]; [wall(m, f, u - w, u + w, z + 1.71 + 2 * w * j / 4 - 0.04, z + 1.71 + 2 * w * j / 4 + 0.04, W, 0.14) for j in (1, 2, 3)]
                x, y, _ = g.at(g.L * i / n + 0.2, -0.2); m.box(W, x, y, z - 0.4, 0.42, 0.42, ze + 0.4, g.yaw, faces='nesw')
            s = (max(f.at(0, 0)[2], 0)); wall(far, f, f.L * 0.25 / n, f.L * (1 - 0.25 / n), zz + 1.7, zz + 1.7 + 2 * k.v('window') / 2, mix(W, D, 0.42), 0.15)
        for i, (p, q) in ((0, (B[0], A[0])), (1, (A[-1], B[-1]))): e = Frame(p, q); z = k.ground(*p); [wall(x, e, 0, e.L, z - 0.6, z + ze, W) for x in (m, far)]
    for i in rec['pavilions']:
        r = o.parts[i]; x, y = r.c; z = k.ground(x, y); H = k.v('pavilion_height'); half = 4.3; a = math.radians(k.v('pavilion_turn')); sq = lambda s: [(x + (p * math.cos(a) - q * math.sin(a)) * s, y + (p * math.sin(a) + q * math.cos(a)) * s) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for q in (m, far):
            q.prism(S, sq(half + 0.9), z - 0.8, z + 0.6, top=S); [q.box(W, *p, z + 0.6, 0.7, 0.7, H * 0.52 - 0.6, a, faces='nesw') for p in sq(half - 0.3)]; ring_band(q, sq(half), z + H * 0.44, z + H * 0.52, W, 0.1, r_in=0.6); q.prism(W, sq(half * 0.62), z + H * 0.52, z + H * 0.72)
            mt = 'tile_blue' if q is m else None; tent_roof(q, x, y, half * 1.42, z + H * 0.52, H * 0.2, k.v('colours.tint') if mt else T, 4, turn=a + math.pi / 4, mat=mt, cut=0.5) if 0 else pyramid(q, sq(half), z + H * 0.52, H * 0.3, T, 0.9, cut=0.45, lid=T, soffit=W); pyramid(q, sq(half * 0.62), z + H * 0.72, H * 0.24, T, 0.8, soffit=W); q.lathe(T, x, y, [(0.35, z + H * 0.93), (0.3, z + H * 0.97), (0.0, z + H)], 3)
        with m.fine():
            for u, v in zip(sq(half - 0.3), sq(half - 0.3)[1:] + sq(half - 0.3)[:1]): e = Frame(u, v); [block(m, e, e.L * j / 4 - 0.25, e.L * j / 4 + 0.25, z + 0.6, z + H * 0.44, W, 0.2, -0.2, faces='flr') for j in (1, 3)]

def grow4(a, b, c, d, e):
    """the four corners of a strip a-b (outer side) and c-d (inner side), each side moved out by e, in the order outer left, outer right, inner right, inner left"""
    f = Frame(a, b); g = Frame(d, c); return [f.at(0, e)[:2], f.at(f.L, e)[:2], g.at(0, e)[:2], g.at(g.L, e)[:2]]

# ---- 國家音樂廳 -----------------------------------------------------------------------------------------------------------------------------------------------------------

def concert_hall(k, rec, o):
    """國家音樂廳: on a white terrace a hall with red columns all round; a lower roof that ends in a large gable at both ends of the long axis, and the high roof above it, also with gables (the 國家戲劇院 opposite is hipped)"""
    m, far = k.near, k.far; L = Loc(k); R, W, B, B2, T, G = (k.v('colours.' + c) for c in ('column', 'terrace', 'wall', 'bracket', 'tile', 'gable')); zt, zc, e1, h1, e2, zr = (k.v(q) for q in ('terrace', 'column_top', 'eave', 'low_ridge', 'high_eave', 'ridge')); z0 = k.foot; ov = k.v('overhang'); D = k.v('colours.edge')
    ax, ay = k.v('arms.long'); bx, by = k.v('arms.wide'); cross = lambda d: [L.p(x, y) for x, y in ((-ax - d, -ay - d), (-bx - d, -ay - d), (-bx - d, -by - d), (bx + d, -by - d), (bx + d, -ay - d), (ax + d, -ay - d), (ax + d, ay + d), (bx + d, ay + d), (bx + d, by + d), (-bx - d, by + d), (-bx - d, ay + d), (-ax - d, ay + d))]  # long arms along x, wide body
    P, C, I = cross(k.v('terrace_out')), cross(0), cross(-k.v('gallery'))
    for q in (m, far): q.prism(W, P, z0, zt, top=mix(W, '#000000', 0.12))
    ring_band(m, P, zt - 0.5, zt - 0.1, W, 0.25)
    for i in range(12):
        f = k.edge(i, P); p = f.L
        balustrade(m, f, 0, p, zt, 1.05, W, -0.2, 0.18, 1.4, None, 0.35); wall(far, f, 0, p, zt, zt + 0.8, W)
        g = k.edge(i, I); wall(m, g, 0, g.L, zt, zc, B); wall(far, g, 0, g.L, zt, zc, B)
        n = max(1, round(g.L / 6.2)); [wall(m, g, g.L * (j + 0.5) / n - 1.5, g.L * (j + 0.5) / n + 1.5, zt, zc - 2.4, '#33393c', 0.06) for j in range(n)]; wall(far, g, g.L * 0.1, g.L * 0.9, zt, zc - 2.4, mix(B, '#33393c', 0.5), 0.12)
        c = k.edge(i, C); n = max(1, round(c.L / k.v('column_pitch')))
        for j in range(n): x, y, _ = c.at(c.L * j / n); m.cyl(R, x, y, zt, 0.5, zc - zt, 7, cap=False); far.box(R, x, y, zt, 0.9, 0.9, zc - zt, c.yaw, faces='nesw') if j % 3 == 0 else None
        block(m, c, 0, c.L, zc - 1.0, zc, B2, 0.25, -0.25, faces='fb-'); wall(far, c, 0, c.L, zc - 1.0, zc + 0.2, B2, 0.1)
        with m.fine(): n = round(c.L / 2.2); [wall(m, c, c.L * j / n + 0.3, c.L * (j + 1) / n - 0.3, zc - 0.8, zc - 0.25, '#9fb8a8' if j % 2 else '#a8443c', 0.3) for j in range(n)]
    brackets(m, C, zc, e1 + 0.3, B2, '#8a9d8e', out=1.8, step=1.9, base='#3d5a58'); ring_band(far, C, zc, e1 + 0.2, B2, 1.0, top=False)
    f = L.f(-bx, -by, bx, -by)
    for q, mat, c, nu, nt in ((m, k.v('tile_kind'), k.v('colours.tile_tint'), 8, 3), (far, None, T, 2, 1)):
        kw = dict(mat=mat, ridge=T if mat else None, edge=D if mat else None, soffit=k.v('colours.soffit') if mat else None, gable_c=G, rim=D if mat else None, flare=0.4); a = dict(nu=nu, nt=nt) if mat else dict(nu=nu, nt=2, ns=2)
        upturned_roof(q, f, 0, 2 * bx, -2 * by, 0, e1, 9.0, c, over=ov, lift=1.3, cut=0.42, sag=1.25, lid=T, corner=0.5, spine=False, **kw, **a)  # the skirt round the wide body
        g = L.f(-ax, -ay, ax, -ay); upturned_roof(q, g, 0, 2 * ax, -2 * ay, 0, e1 + 0.05, h1 - e1, c, over=ov, gable=0.42, inset=k.v('low_inset'), lift=1.3, sag=1.3, rw=0.8, rh=0.9, corner=0.6, **kw, **a)
        ux, uy = k.v('upper'); r = L.rect(-ux, -uy, ux, uy); q.prism(B2, r, e1 + 3, e2 + 0.3, top=B2); ring_band(q, r, e2 - 1.6, e2 + 0.2, '#3d5a58', 1.2, top=False); h = L.f(-ux, -uy, ux, -uy)
        upturned_roof(q, h, 0, 2 * ux, -2 * uy, 0, e2, zr - e2 - 1.0, c, over=ov, gable=0.45, inset=k.v('high_inset'), lift=1.5, sag=1.35, rw=0.9, rh=1.0, corner=0.7, **kw, **a)
        for y, half, z in ((0, ax + ov - k.v('low_inset'), h1), (0, ux + ov - k.v('high_inset'), zr)):  # the horns at the ends of the ridges
            for s in (-1, 1): x = s * half; q is m and block(q, L.f(x - 0.9, -0.45, x + 0.9, -0.45), 0, 1.8, z - 0.6, z + 1.3, T, 0, -0.9)
    for i, s in ((0, -1), (1, 1)):  # wide stairs at both ends
        g = L.f(-ax - k.v('terrace_out'), ay * 0.5, -ax - k.v('terrace_out'), -ay * 0.5) if s < 0 else L.f(ax + k.v('terrace_out'), -ay * 0.5, ax + k.v('terrace_out'), ay * 0.5); n = 9; w = g.L; a = w * 0.22
        steps(m, g, a, w - a, n, zt / n, 0.6, W, 0.0, cheeks=W, cw=0.7); far.quad(mix(W, '#000000', 0.1), g.at(a, n * 0.6, 0), g.at(w - a, n * 0.6, 0), g.at(w - a, 0, zt), g.at(a, 0, zt))

# ---- 國立歷史博物館 --------------------------------------------------------------------------------------------------------------------------------------------------------

def palace_museum(k, rec, o):
    """國立歷史博物館: dark red storeys with white galleries under green eaves, a hip-and-gable roof on top; to the road a long red wall with tiles and the gatehouse of six red columns between white tapering piers"""
    m, far = k.near, k.far; L = Loc(k); R, W, T, D, RC = (k.v('colours.' + c) for c in ('wall', 'white', 'tile', 'dark', 'column')); z0 = k.foot; hw = k.v('front_wall'); lt = mix(R, '#ffffff', 0.12); Tt = k.v('colours.tile_tint')
    for i in range(len(o)):
        f = k.edge(i)
        for q in (m, far): wall(q, f, 0, f.L, z0, hw, R)
        if f.L > 4:
            for q in (m, far): (q is m or f.L > 9) and q.quad(T, f.at(0, 0.7, hw - 0.1), f.at(f.L, 0.7, hw - 0.1), f.at(f.L, -0.5, hw + 0.8), f.at(0, -0.5, hw + 0.8))
            m.quad(mix(W, D, 0.3), f.at(f.L, 0.7, hw - 0.1), f.at(0, 0.7, hw - 0.1), f.at(0, 0, hw - 0.1), f.at(f.L, 0, hw - 0.1)); band(m, f, 0, f.L, hw - 1.0, hw - 0.75, W, 0.06)
    for q in (m, far): q.polygon('#8d877e', o, hw)
    def roof(x0, y0, x1, y1, z, h, over, g, ins, along='x', **a):
        f = L.f(x0, y0, x1, y0) if along == 'x' else L.f(x1, y0, x1, y1); w, d = (x1 - x0, y1 - y0) if along == 'x' else (y1 - y0, x1 - x0)
        for q, mat, c, n in ((m, 'tile_green', Tt, dict(nu=8, nt=3)), (far, None, T, dict(nu=2, nt=2, ns=2))): upturned_roof(q, f, 0, w, -d, 0, z, h, c, over=over, gable=g, inset=ins, mat=mat, gable_c=R, **(dict(ridge=mix(T, '#000000', 0.15), edge=mix(T, '#000000', 0.25), soffit='#7a4a42', rim=mix(R, '#000000', 0.2)) if mat else dict(ridge=None)), **{**dict(lift=0.5, flare=0.15, sag=1.3, corner=0.35), **n, **a})
    # the main house, storey by storey
    x0, y0, x1, y1 = k.v('main.rect'); Z = k.v('main.floors'); top, zr = k.v('main.eave'), k.v('top')
    for j, (za, zb, inn, kind) in enumerate(Z):
        r = (x0 + inn, y0 + inn, x1 - inn, y1 - inn); F = L.four(*r)
        for s, f in F.items():
            for q in (m, far): wall(q, f, 0, f.L, za, zb, R)
            n = max(2, round(f.L / 4.2))
            if kind == 'gallery':
                g = f.sub(0, None, 1.5)
                for q in (m, far): q.quad(W, f.at(-1.5, 1.5, za), f.at(f.L + 1.5, 1.5, za), f.at(f.L, 0, za), f.at(0, 0, za)); block(q, f, -1.5, f.L + 1.5, za - 0.3, za, W, 1.5, faces='f-'); wall(q, f, -1.5, f.L + 1.5, za, za + 1.0, W, 1.5) if q is far else balustrade(m, f, -1.5, f.L + 1.5, za, 1.0, W, 1.4, 0.12, 1.1, mix(W, '#000000', 0.25), 0.25)
                for i in range(n + 1): x, y, _ = f.at(-1.3 + (f.L + 2.6) * i / n, 1.25); m.cyl(RC, x, y, za, 0.2, zb - za, 6, cap=False)
            [wall(m, f, f.L * (i + 0.5) / n - 1.1, f.L * (i + 0.5) / n + 1.1, za + 0.9, zb - 0.9, D, 0.06) for i in range(n)]; wall(far, f, f.L * 0.06, f.L * 0.94, za + 1.0, zb - 1.0, mix(R, D, 0.5), 0.12)
        if j + 1 < len(Z): roof(*r, zb - 0.1, 2.6, 2.4, 0.0, None, cut=0.3, lid=T, spine=False)
        ring_band(m, L.rect(*r), zb - 0.9, zb - 0.1, '#5d7d74', 0.35, top=False)
    ii = Z[-1][2]; roof(x0 + ii, y0 + ii, x1 - ii, y1 - ii, top, zr - top - 0.45, 2.6, 0.5, k.v('main.inset'), rh=0.45, lift=0.8)
    for w in k.v('wings'):  # the smaller hall beside it, and the gatehouse behind its columns
        a = w[:4]; ze, zz, along = w[4:7]; F = house(k, L, *a, ze, R, [dict(every=3.4, w=2.0, z=(hw + 0.6, ze - 0.6), nu=4, nz=2)], h=0.0, z0=hw - 0.5, glass=D, bar='#8a5a50'); roof(*a, ze, zz - ze, 1.6, 0.5, 3.4, along)
    x0, y0, x1, y1 = k.v('gatehouse.rect'); ze, zz = k.v('gatehouse.eave'), k.v('gatehouse.ridge'); f = L.f(x0, y0, x1, y0); B = f.L; pw = k.v('gatehouse.pier'); dp = y1 - y0
    for q in (m, far):
        for a, b, s in ((0, pw, -1), (B - pw, B, 1)):  # tapering white piers
            t = 0.9; A = [f.at(a - (t if s < 0 else 0), 0.7, z0), f.at(b + (t if s > 0 else 0), 0.7, z0), f.at(b, 0, ze), f.at(a, 0, ze)]; q.quad(W, *A); C = [(p[0] - f.n[0] * dp, p[1] - f.n[1] * dp, p[2]) for p in A]; q.quad(W, C[0], A[0], A[3], C[3]); q.quad(W, A[1], C[1], C[2], A[2])
        wall(q, f, pw, B - pw, 0, ze, R, -2.6); wall(q, f, pw + 0.5, B - pw - 0.5, ze * 0.52, ze - 1.3, D, -2.5); wall(q, f, pw + 0.5, B - pw - 0.5, 0.2, ze * 0.40, D, -2.5); block(q, f, pw, B - pw, ze * 0.44, ze * 0.52, W, -1.0, -2.6, faces='f+-'); block(q, f, pw, B - pw, ze - 1.1, ze, '#4f7a70', 0.1, -2.6, faces='f-')
    for a in (pw * 0.5, B - pw * 0.5): [wall(m, f, a - 0.35, a + 0.35, za, za + 2.0, mix(R, W, 0.15), 0.72 - 0.7 * (za / ze) + 0.02) for za in (1.8, 5.4)]
    n = k.v('gatehouse.columns')
    for i in range(n): x, y, _ = f.at(pw + 0.5 + (B - 2 * pw - 1.0) * i / (n - 1), -0.4); m.cyl(RC, x, y, 0, 0.36, ze - 1.0, 8, cap=False); far.box(RC, x, y, 0, 0.7, 0.7, ze - 1.0, f.yaw, faces='nesw')
    wall(m, f, B / 2 - 2.2, B / 2 + 2.2, 0.2, 3.2, '#7d2226', -2.45); roof(x0, y0, x1, y1, ze, zz - ze, 1.5, 0.5, 3.2, lift=0.6); steps(m, f, pw, B - pw, 3, 0.16, 0.4, '#b9b5ab', 0.2)

# ---- 二二八國家紀念館 -----------------------------------------------------------------------------------------------------------------------------------------------------

def corner_hall(k, rec, o):
    """二二八國家紀念館: three storeys of grooved brown brick, a bowed middle on the street corner between two square towers, windows in groups, a toothed band along the top"""
    m, far = k.near, k.far; L = Loc(k); B, S, D, T, G = (k.v('colours.' + c) for c in ('wall', 'stone', 'dark', 'roof', 'glass')); e = k.v('eave'); zt = k.v('tower.height'); z0 = k.foot; fl = k.v('floors'); dk = mix(B, '#000000', 0.22); lt = mix(B, '#ffffff', 0.12)
    a, b = k.v('corner'); A, C = L.p(*a), L.p(*b); d = math.dist(A, C)
    def teeth(f, z): band(m, f, 0, f.L, z - 0.55, z - 0.35, dk, 0.1); band(m, f, 0, f.L, z - 0.12, z, lt, 0.14); n = int(f.L / 0.9); m.lite = 0; [wall(m, f, f.L * i / n, f.L * (i + 0.5) / n, z - 0.35, z - 0.12, dk, 0.05) for i in range(n)]; m.lite = 1
    R = [dict(every=k.v('bay'), group=3, gap=1.05, w=0.62, z=(fl[i] + s, fl[i] + h), nu=1) for i, s, h in ((0, 0.9, 3.0), (1, 0.9, 3.1), (2, 0.8, 2.0))]
    for i in range(len(o)):
        f = k.edge(i)
        if math.dist(f.at(0)[:2], C) < 1.0 and math.dist(f.at(f.L)[:2], A) < 1.0: continue
        panes(k, f, 0, f.L, z0, e, B, R if f.L > 5 else [], glass=G, bands=[(fl[1] - 0.2, fl[1] + 0.05, lt, 0.1)]); f.L > 3 and teeth(f, e)
        block(m, f, 0, f.L, z0, 0.8, dk, 0.1, faces='f+')
    for q in (m, far): q.polygon(T, o, e - 0.7)
    # the bow between the towers, seen from the corner
    f = Frame(C, A) if Frame(C, A).uv(*o.c)[1] < 0 else Frame(A, C); c = f.L / 2; hw = k.v('bow.half'); out = k.v('bow.out'); n = 8; pt = lambda i, r=1.0: f.at(c + hw * r * math.sin(math.radians(-80 + 160 * i / n)) / math.sin(math.radians(80)), out * r * (math.cos(math.radians(-80 + 160 * i / n)) - math.cos(math.radians(80))) / (1 - math.cos(math.radians(80))) + 0.4)[:2]
    low = [pt(i) for i in range(n + 1)]; zb = k.v('bow.low'); back = [f.at(c + hw, -7)[:2], f.at(c - hw, -7)[:2]]; up = [f.at(*(lambda u, v: (u, v - k.v('bow.step')))(*f.uv(*p)))[:2] for p in low]
    for ring, za, z1, r in ((low, z0, zb, 0), (up, zb - 0.4, zt - 0.5, 1)):
        for i, (p, q2) in enumerate(zip(ring, ring[1:])):
            g = Frame(p, q2); [wall(q, g, 0, g.L, za, z1, B) for q in (m, far)]; band(m, g, 0, g.L, z1 - 0.18, z1, lt, 0.12); band(m, g, 0, g.L, z1 - 0.7, z1 - 0.45, dk, 0.1); w = g.L * 0.33
            if r: wall(m, g, g.L / 2 - w, g.L / 2 + w, fl[2] + 0.9, fl[2] + 2.1, G, 0.06); wall(far, g, g.L * 0.1, g.L * 0.9, fl[2] + 0.9, fl[2] + 2.1, mix(B, G, 0.6), 0.12)
            else:
                for a1, b1 in ((0.3, 3.4), (fl[1] + 0.6, fl[1] + 3.3)): wall(m, g, g.L / 2 - w, g.L / 2 + w, a1, b1, D if a1 < 1 else G, 0.06); wall(far, g, g.L * 0.1, g.L * 0.9, a1, b1, mix(B, D, 0.6), 0.12); block(m, g, 0, 0.22, a1, b1, S, 0.14, faces='flr')
                band(m, g, 0, g.L, fl[1] + 0.3, fl[1] + 0.5, S, 0.12)
        for q in (m, far): q.polygon(T, ccw(list(ring) + back), z1 - 0.4)
    tw = k.v('tower.width')
    for s in (-1, 1):
        u = c + s * (hw + tw / 2 - 0.3); r = ccw([f.at(u + x, y)[:2] for x, y in ((-tw / 2, -6), (tw / 2, -6), (tw / 2, 1.0), (-tw / 2, 1.0))])
        for q in (m, far): q.prism(B, r, z0, zt, top=T)
        for i in range(4):
            g = k.edge(i, r); teeth(g, zt)
            if g.L < 5.5: wall(m, g, g.L / 2 - 0.6, g.L / 2 + 0.6, fl[2] + 0.7, fl[2] + 2.6, G, 0.06); wall(m, g, g.L / 2 - 0.6, g.L / 2 + 0.6, fl[1] + 0.6, fl[1] + 2.8, G, 0.06); wall(m, g, g.L / 2 - 1.1, g.L / 2 + 1.1, 0.9, 3.4, '#6d3a34', 0.06); wall(far, g, g.L / 2 - 0.6, g.L / 2 + 0.6, fl[1] + 0.6, fl[2] + 2.6, mix(B, G, 0.7), 0.12); [block(m, g, x, y, z0, 4.0, S, 0.12, faces='flr+') for x, y in ((0, 0.5), (g.L - 0.5, g.L))]
    # the porch, open on three sides
    g = f.sub(0, None, out + 0.4); pw = 2.7
    for q in (m, far): block(q, g, c - pw, c + pw, 3.9, 5.1, B, 4.2, -0.6); [q.box(B, *g.at(c + s * (pw - 0.5), v)[:2], z0, 0.95, 0.95, 3.9 - z0, f.yaw, faces='nesw') for s in (-1, 1) for v in (3.7,)]
    block(m, g, c - pw - 0.1, c + pw + 0.1, 4.9, 5.2, lt, 4.3, -0.4)

# ---- 臺北市立圖書館總館 ------------------------------------------------------------------------------------------------------------------------------------------------------

def checked_tower(k, rec, o):
    """市立圖書館總館: eleven storeys; toothed corner to the crossing; upright strips of cream and brown panels between strips of deep windows with grey sills; a glass stair on the west side; the top two storeys stand out over a dark joint"""
    m, far = k.near, k.far; A, B, C, D, S, G = (k.v('colours.' + c) for c in ('cream', 'tan', 'brown', 'dark', 'sill', 'stair')); n = k.v('storeys'); h = k.v('eave'); fh = h / n; z0 = k.foot; joint = n - 2; tone = lambda i, j, q: (A, B, A, C, A, B, C, A)[(i * 3 + j * 5 + q * 7) % 8]; L = Loc(k)
    for i in range(len(o)):
        f = k.edge(i); N = max(1, round(f.L / k.v('strip'))); blank = f.n[0] * L.c + f.n[1] * L.s < -0.8  # the side with the glass stair has panels only
        toothed = f.n[0] * L.c + f.n[1] * L.s < 0.3 and f.n[1] * L.c - f.n[0] * L.s < 0.3
        N += (N % 2 == 0); w = f.L / N
        for q in (m, far): wall(q, f, 0, f.L, z0, h, mix(A, B, 0.4))
        for s in range(N):
            u0, u1 = w * s, w * (s + 1); win = s % 2 == (1 if N > 1 else 0) if N > 1 else f.L < 4.5
            if win and not blank:
                wall(m, f, u0, u1, 3.4, h - 0.6, D, 0.05); wall(far, f, u0, u1, 3.4, h - 0.6, mix(D, S, 0.4), 0.12)
                for j in range(1, n): block(m, f, u0, u1, fh * j, fh * j + 1.15, S, 0.3, faces='f+-'); m.lite = 0; wall(m, f, (u0 + u1) / 2 - 0.06, (u0 + u1) / 2 + 0.06, fh * j + 1.15, fh * (j + 1), '#8b8d8a', 0.1); m.lite = 1
            else:
                c2 = 2 if u1 - u0 > 2.6 else 1
                for c1 in range(c2):
                    a, b = u0 + (u1 - u0) * c1 / c2, u0 + (u1 - u0) * (c1 + 1) / c2; j = 0
                    while j < n: t = tone(i, j + c1 * 3, s); e = 2 if t == A and j + 1 < n else 1; wall(m, f, a, b, max(z0, fh * j), fh * (j + e), t, 0.06); j += e
        if toothed:
            [block(q, f, -0.05, f.L + 0.05, fh * joint, h, mix(A, B, 0.3), 0.9, faces='flr-') for q in (m, far)]; g = f.sub(0, None, 0.9); block(m, f, 0, f.L, fh * joint - 0.7, fh * joint, D, 0.12, faces='f')
            for s in range(N):
                if (s % 2 and N > 1 or N == 1 and f.L < 4.5) and not blank: [wall(q, g, w * s, w * (s + 1), fh * j + 1.2, fh * (j + 1) - 0.3, D, 0.06 if q is m else 0.12) for q in (m, far) for j in (joint, joint + 1)]
                else: [wall(m, g, w * s, w * (s + 1), fh * j, fh * (j + 1), tone(i, j, s + 1), 0.05) for j in (joint, joint + 1)]
    for q in (m, far): q.polygon('#9a968e', o, h); q.prism(A, ccw(L.rect(-6, 0, 6, 12)), h - 0.1, h + 3.4, top='#9a968e')
    f = max((k.edge(i) for i in range(len(o))), key=lambda f: -(f.n[0] * L.c + f.n[1] * L.s) * f.L); c = f.L * k.v('stair.at'); w = k.v('stair.width')
    for q in (m, far): block(q, f, c - w / 2, c + w / 2, z0, h - fh * 1.2, G, 1.4); block(q, f, c - w / 2 - 0.2, c + w / 2 + 0.2, h - fh * 1.2, h + 1.6, A, 1.5, -2)
    g = f.sub(0, None, 1.4); [wall(m, g, c - w / 2, c + w / 2, fh * j / 2, fh * j / 2 + 0.1, '#b9c9c6', 0.06) for j in range(1, 2 * n - 2)]
    t = rec['text'][0]['v']; f = k.edge(k.v('sign.edge')); u, z = f.L * k.v('sign.at'), k.v('sign.top'); s = fh / 3.6; [wall(q, f, u - 1.1 * s, u + 1.1 * s, z - 13.5 * s, z + 1.2 * s, k.v('colours.plaque'), 0.14) for q in (m, far)]; k.text(t, f, u, z, 1.5 * s, '#e8e6de', 0.2, 0.15, down=True)

# ---- 世貿一館, 國際會議中心, 臺北文創大樓 -----------------------------------------------------------------------------------------------------------------------------------

def stepped(k, rec, o):
    """big buildings that step back floor by floor: the blocks of the city's building data (record "masses": height, outline) on a common foot; faces that stand against a higher neighbour are left out.
    "stripes": tiles in two tones with ribbon windows and upright slots; "slabs": glass behind concrete slabs and fins on every floor"""
    from .core import GLASS, area, pip
    m, far = k.near, k.far; W, W2, G, R = (k.v('colours.' + c) for c in ('wall', 'wall2', 'glass', 'roof')); base = k.v('base'); z0 = k.foot; M = [(h, ccw(r)) for h, r in k.v('masses') if h > base + 0.5]; slabs = rec['skin'] == 'slabs'; L = Loc(k); st = k.v('storey'); RB = k.v('ribbons', []); minfar = k.v('far_least', 60)
    end = k.v('colours.end', W)
    def face(q, f, za, zb):
        white = slabs and abs(f.n[0] * L.c + f.n[1] * L.s) > 0.9 and f.L > 9; near = q is m
        c = end if white else G if slabs else W; wall(q, f, 0, f.L, za, zb, c if near or white or not slabs else mix(G, W, 0.45))
        if white: return
        if slabs:
            if not near: return f.L > 12 and [wall(q, f, 0, f.L, max(za, z - 0.7), min(zb, z + 0.7), W, 0.2) for z in [st * j for j in range(0, 40, 2)] if za <= z <= zb]
            for j in range(math.ceil(max(za, 0) / st - 1e-6), int(zb / st + 1e-6) + 1):
                z = j * st; wall(m, f, -0.1, f.L + 0.1, max(za, z - 0.55), min(zb, z + 0.55), W, 0.45); m.lite = 0; m.quad(W2, f.at(f.L, 0, max(za, z - 0.55)), f.at(0, 0, max(za, z - 0.55)), f.at(0, 0.45, max(za, z - 0.55)), f.at(f.L, 0.45, max(za, z - 0.55))); m.lite = 1
            n = max(1, round(f.L / k.v('fin'))); [block(m, f, f.L * i / n - 0.12, f.L * i / n + 0.12, max(za, 0.1), zb, W2, 0.4, faces='flr') for i in range(n)]
            return
        t = k.v('stripe'); j = 0
        if near and f.L > 1.2:
            while j * t[0] < zb:
                a, b = max(za, j * t[0] + t[0] - t[1]), min(zb - 0.3, j * t[0] + t[0]); j += 1
                if b - a > 0.4: m.lite = 0 if f.L < 5 else 1; wall(m, f, 0, f.L, a, b, W2, 0.05); m.lite = 1
        for lo, hi, least in RB:
            if f.L > least and lo > za + 0.8 and hi < zb - 0.8: e = min(1.6, f.L * 0.12); near and block(m, f, e, f.L - e, lo - 0.25, lo, W2, 0.25); wall(q, f, e, f.L - e, lo, hi, G, 0.09 if near else 0.14)
    for q, tol in ((m, 0.0), (far, k.v('far_tolerance'))):  # the far mesh: curves with fewer points, small blocks left out
        O = ccw(thin(o, tol)) if tol else o; N = [(h, ccw(thin(r, tol)) if tol else r) for h, r in M if q is m or abs(area(r)) > minfar]
        for a, b in zip(list(O), list(O[1:]) + list(O[:1])): face(q, Frame(a, b), z0, base)
        q.polygon(R, O, base)
        for i, (h, r) in enumerate(N):
            for a, b in zip(r, r[1:] + r[:1]):
                f = Frame(a, b)
                if f.L < 0.05: continue
                za = max(base, min(max([0] + [h2 for n2, (h2, r2) in enumerate(N) if n2 != i and pip(*f.at(f.L * t, 0.06 + tol)[:2], r2)]) for t in (0.08, 0.5, 0.92)))
                if za < h - 0.3: face(q, f, za, h)
            q.polygon(R, r, h - (0 if slabs else 0.02))
    for r, za, zb, cut in k.v('skylights', []):  # a tent of dark glass
        r = ccw(r); F = max((Frame(r[i], r[(i + 1) % len(r)]) for i in range(len(r))), key=lambda f: f.L); w = min(Frame(r[i], r[(i + 1) % len(r)]).L for i in range(len(r)))
        with m.using(GLASS): pyramid(m, r, za, (zb - za) / (1 - cut), G, 0, cut=cut, lid=G)
        pyramid(far, r, za, (zb - za) / (1 - cut), G, 0, cut=cut, lid=G); c = (sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))
        for i in range(len(r)):
            p, q = r[i], r[(i + 1) % len(r)]
            for t in (0.0, 0.2, 0.4, 0.6, 0.8): a = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t); b = (a[0] + (c[0] - a[0]) * cut * 0 + (c[0] - a[0]) * (1 - cut), a[1] + (c[1] - a[1]) * (1 - cut)); strut(m, (*a, za + 0.08), (*b, zb + 0.08), 0.1, '#7e8790', 3)
    for r, z in k.v('porches', []):  # a slab before the doors on round columns
        r = ccw(r); [q.prism(end, r, z - 1.0, z, top=R, under=mix(end, '#000000', 0.3)) for q in (m, far)]; f = max((Frame(r[i], r[(i + 1) % len(r)]) for i in range(len(r))), key=lambda f: (f.n[1] < -0.8) * f.L)
        for t in (0.15, 0.85): x, y, _ = f.at(f.L * t, -0.8); m.cyl(end, x, y, z0, 0.45, z - 1.0 - z0, 10, cap=False); far.box(end, x, y, z0, 0.8, 0.8, z - 1.0 - z0, f.yaw, faces='nesw')
    for e in k.v('red', []): f = L.f(*e[:4]); [wall(q, f, 0, f.L, 0.5, e[4], k.v('colours.red'), 0.6) for q in (m, far)]

# ---- 松山文創園區 ----------------------------------------------------------------------------------------------------------------------------------------------------------

def factory(k, rec, o):
    """松山菸廠製菸工廠: two long storeys of grey washed concrete round its yards, two rows of large square windows in even step, low roofs of dark tiles"""
    m, far = k.near, k.far; W, D, T, F2 = (k.v('colours.' + c) for c in ('wall', 'dark', 'tile', 'trim')); e = k.v('eave'); h = k.v('ridge') - e; z0 = k.foot; L = Loc(k); dk = mix(W, '#000000', 0.16); lt = mix(W, '#ffffff', 0.1); w = k.v('window')
    rows = lambda f: [dict(every=k.v('bay'), w=w, z=(1.0, 3.9), nu=4, nz=3), dict(every=k.v('bay'), w=w, z=(5.6, 8.3), nu=4, nz=3)]
    for i in range(len(o)): f = k.edge(i); panes(k, f, 0, f.L, z0, e, W, rows(f) if f.L > 5 else [], glass=D, bar=F2, bands=[(4.35, 5.15, lt, 0.12), (e - 0.55, e, lt, 0.45), (0.0, 0.6, dk, 0.1)])
    for r in o.holes:
        for a, b in zip(r, r[1:] + r[:1]): f = Frame(b, a); f.L > 3 and panes(k, f, 0, f.L, z0, e, W, [dict(q, skip=1) for q in rows(f)] if f.L > 9 else [], glass=D, bar=None, far=False)
    for q in (m, far):
        q.polygon(mix(T, '#ffffff', 0.12), o, e - 0.05, o.holes)
        for x0, y0, x1, y1, along in k.v('roofs'): f = L.f(x0, y0, x1, y0) if along == 'x' else L.f(x1, y0, x1, y1); d = y1 - y0 if along == 'x' else x1 - x0; hip_roof(q, f, 0, f.L, -d, 0, e, h * (d / 17.0 if d < 17 else 1), T, 0.5)
    r = o.parts.get('w228920408')
    if r:  # the offices in front of it
        for i in range(len(r)): f = k.edge(i, r); panes(k, f, 0, f.L, z0, k.v('office'), W, [dict(every=3.3, w=1.7, z=(1.0, 2.9), nu=2, nz=3), dict(every=3.3, w=1.7, z=(4.8, 6.7), nu=2, nz=3)] if f.L > 4 else [], glass=D, bar=F2, bands=[(k.v('office') - 0.4, k.v('office'), lt, 0.4)])
        for q in (m, far): q.polygon(T, r, k.v('office') - 0.02)

def depots(k, rec, o):
    """the row of long warehouses of the 松山菸廠: concrete gables with round-ended ribs, two rows of three windows, small round windows under the gable"""
    m, far = k.near, k.far; W, T, G = (k.v('colours.' + c) for c in ('wall', 'tile', 'glass')); e, h = k.v('eave'), k.v('ridge') - k.v('eave'); dk = mix(W, '#000000', 0.18)
    for i, r in o.parts.items():
        E = sorted((k.edge(j, r) for j in range(len(r))), key=lambda f: -f.L); s = E[0]; d = E[-1].L
        for q in (m, far): gable_roof(q, s, 0, s.L, -d, 0, e, h, T, 0.35, gable=W)
        for f in E[:2]: panes(k, f, 0, f.L, k.foot, e, W, [dict(every=6.0, w=1.5, z=(4.6, 6.0), nu=2)], glass=G, bar='#c4c0b4', bands=[(e - 0.35, e, dk, 0.12)])
        for f in E[2:]:
            c = f.L / 2; u3 = [c - d * 0.3, c, c + d * 0.3]; panes(k, f, 0, f.L, k.foot, e, W, [dict(at=[u3[0], u3[2]], w=1.7, z=(1.2, 3.1), nu=3, nz=2), dict(at=u3, w=1.7, z=(4.7, 6.4), nu=3, nz=2)], glass=G, bar='#c4c0b4'); [disc(m, f, u, e - 0.25, 0.35, '#3a3c3c', 0.08, 8) for u in u3]; [wall(x, f, c - 1.4, c + 1.4, 0, 2.9, '#4a3a33', 0.12) for x in (m, far)]; block(m, f, c - 1.9, c + 1.9, 3.1, 3.35, dk, 1.2)
            for u in (c - d * 0.42, c - d * 0.16, c + d * 0.16, c + d * 0.42): x, y, _ = f.at(u, 0.05); m.cyl(W, x, y, k.foot, 0.32, e - k.foot - 0.6, 7); m.cyl(W, x, y, e - 0.6, 0.32, 0.3, 7, 0.05)

# ---- 臺北體育館, 臺北田徑場 -----------------------------------------------------------------------------------------------------------------------------------------------------

def gymnasium(k, rec, o):
    """臺北體育館: a grey block; the road side has a frame of red beams, fins under the roof edge, a dark lattice window between two pillars and a yellow beam"""
    m, far = k.near, k.far; L = Loc(k); G, D, R, Y, W, S = (k.v('colours.' + c) for c in ('wall', 'dark', 'red', 'yellow', 'glass', 'sign')); x0, y0, x1, y1 = k.v('block'); h, hm = k.v('top'), k.v('eave'); z0 = k.foot; lt = mix(G, '#ffffff', 0.2); f = L.f(x1, y1, x0, y1); B = f.L; F = L.four(x0, y0, x1, y1); U = lambda t: t * B
    for q in (m, far):
        near = q is m; w = lambda a, b, c, d, col, v: wall(q, f, U(a), U(b), c, d, col, v)
        for s in 'SEW': wall(q, F[s], 0, F[s].L, z0, hm, G)
        q.polygon('#8f8d88', ccw(L.rect(x0, y0, x1, y1)), hm)
        w(0, 1, z0, hm, D, -3.0)  # the back of the recesses
        for a, b in ((0, 0.10), (0.24, 0.32), (0.55, 0.70), (0.86, 0.95)): block(q, f, U(a), U(b), z0, hm - 6.5, lt if a else G, 0, -3.0, faces='flr')
        block(q, f, 0, B, hm - 6.5, hm - 5.5, G, 0, -3.0, faces='f-'); block(q, f, 0, B, hm - 1.5, hm, lt, 0, -3, faces='f-+'); block(q, f, 0, U(0.1), z0, hm + 1.5, G, 0.15, -3)
        block(q, f, U(0.95), B, z0, h, lt, 0.25, -7); block(q, f, U(0.10), U(0.95), hm - 1.6, hm - 0.2, R, 0.7, 0); block(q, f, U(0.885), U(0.95), 4.0, hm - 0.2, R, 0.7, 0, faces='flr-'); block(q, f, U(0.24), U(0.95), 4.0, 6.0, R, 0.7, 0)
        w(0.32, 0.55, 13, hm - 6.5, W, -1.2); block(q, f, U(0.32), U(0.55), 6.0, 13.0, lt, -0.6, -3.0, faces='f+'); block(q, f, -2.0, U(0.56), 10.2, 11.3, Y, 1.6, 0.5); block(q, f, U(0.57), U(0.87), hm - 12.0, hm - 7.0, S, 0.9, 0.0)
        for a, b in ((0.11, 0.23), (0.71, 0.85)):
            for j in range(6): w(a, b, 8 + 3.6 * j, 9.9 + 3.6 * j, W, -2.9 if near else -2.8)
        # the sides: strips of windows, red fins; the side to the stadium in coloured fields
        for s in 'EW':
            g = F[s]; [wall(q, g, g.L * (0.12 + 0.1 * j), g.L * (0.12 + 0.1 * j) + 2.2, 12, hm - 6, W, 0.05 if near else 0.12) for j in range(8)]; [wall(q, g, g.L * (0.12 + 0.1 * j), g.L * (0.12 + 0.1 * j) + 2.2, hm - 4.5, hm - 2.3, W, 0.05 if near else 0.12) for j in range(8)]; [block(q, g, g.L * (0.12 + 0.1 * j) + 2.6, g.L * (0.12 + 0.1 * j) + 3.4, 12, hm - 6, R, 0.5, faces='flr') for j in (3, 4)]
        g = F['S']; [wall(q, g, g.L * a, g.L * b, c, d, col, 0.05 if near else 0.12) for a, b, c, d, col in ((0.0, 0.12, 8, hm, Y), (0.28, 0.62, hm - 6, hm - 1, R), (0.62, 0.9, 12, hm - 8, Y), (0.12, 0.62, 12, hm - 9, D), (0.3, 0.6, 5, 10, R), (0.0, 0.2, z0, 6, R))]
    with m.fine():  # lattice of the big window, fins above
        a, b = U(0.32), U(0.55); n = 7; z1 = hm - 6.5; [strut(m, f.at(a + (b - a) * i / n, -1.1, 13), f.at(a + (b - a) * (i + 1) / n, -1.1, z1), 0.14, D, 3) for i in range(n)]; [strut(m, f.at(a + (b - a) * (i + 1) / n, -1.1, 13), f.at(a + (b - a) * i / n, -1.1, z1), 0.14, D, 3) for i in range(n)]; [wall(m, f, a, b, 13 + (z1 - 13) * j / 8 - 0.08, 13 + (z1 - 13) * j / 8 + 0.08, D, -1.05) for j in range(1, 8)]
    for i in range(18): u = U(0.12 + 0.76 * i / 18); block(m, f, u, u + 0.8, hm - 5.5, hm - 1.5, lt, 0, -1.4, faces='flr')
    for i in range(12): m.lite = 0; wall(m, f, U(0.57), U(0.87), hm - 12 + 5 * i / 12, hm - 12 + 5 * i / 12 + 0.12, lt, 0.95); m.lite = 1
    t = rec['text'][0]['v']; k.text(t, f, U(0.975), hm - 1.0, 1.6, R, 0.35, 0.2, down=True)

def stadium(k, rec, o):
    """臺北田徑場: a bowl of low stands, on both long sides a curved roof of white skin in swelling fields, high at the field and low outside, on steel struts"""
    m, far = k.near, k.far; W, C, S, B, T = (k.v('colours.' + c) for c in ('skin', 'concrete', 'steel', 'seats', 'seats2')); z0 = k.foot; hs, hl = k.v('stand_high'), k.v('stand_low'); from .core import pip
    P = sorted(set(tuple(p) for p in list(o) + [tuple(q) for r in k.v('roofs') for q in r['outer']])); H = []
    for Q in (P, P[::-1]):  # hull of the outline and of the roofs
        h = []
        for p in Q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        H += h[:-1]
    cx, cy = k.v('centre'); a, b = k.v('field')
    def out(t):  # where the ray at angle t leaves the hull, half a metre inside
        d = (math.cos(t), math.sin(t)); best = None
        for (x0, y0), (x1, y1) in zip(H, H[1:] + H[:1]):
            ex, ey = x1 - x0, y1 - y0; q = d[0] * ey - d[1] * ex
            if abs(q) < 1e-9: continue
            r = ((x0 - cx) * ey - (y0 - cy) * ex) / q; w = ((x0 - cx) * d[1] - (y0 - cy) * d[0]) / q
            if r > 0 and -1e-6 <= w <= 1 + 1e-6: best = r if best is None else max(best, r)
        return (cx + d[0] * (best - 1.5), cy + d[1] * (best - 1.5))
    inn = lambda t: (cx + a * math.copysign(abs(math.cos(t)) ** 0.7, math.cos(t)), cy + b * math.copysign(abs(math.sin(t)) ** 0.7, math.sin(t))); hi = lambda t: hl + (hs - hl) * min(1.0, max(0.0, (abs(math.cos(t)) - 0.45) / 0.2))
    for q, n in ((m, 48), (far, 24)):
        for i in range(n):
            t, u = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; A, D, I, J = out(t), out(u), inn(t), inn(u); f = Frame(A, D); ha, hb = hi(t), hi(u)
            q.quad(C, f.at(0, 0, z0), f.at(f.L, 0, z0), (*D, hb), (*A, ha)); g = Frame(J, I); q.quad(C, g.at(0, 0, z0), g.at(g.L, 0, z0), (*I, 1.6), (*J, 1.6)); steps_ = 5 if q is m else 1
            for j in range(steps_):  # the rows, in blocks of two colours
                p = lambda X, Y, s, h: (X[0] + (Y[0] - X[0]) * s, X[1] + (Y[1] - X[1]) * s, 1.6 + (h - 1.6) * s); s, e = j / steps_, (j + 1) / steps_; q.quad((B if (i // 2 + j) % 3 else T) if q is m else mix(B, T, 0.4), p(I, A, s, ha), p(I, A, e, ha), p(J, D, e, hb), p(J, D, s, hb))
            if q is m: wall(m, f, 0.4, f.L - 0.4, 1.0, min(ha, hb) * 0.45, '#5b6062', 0.06); block(m, f, 0, f.L, min(ha, hb) * 0.55, min(ha, hb) * 0.62, mix(C, '#ffffff', 0.3), 0.3, faces='f+-')
    for r in k.v('roofs'):  # skin over the stands
        X, Y = r['outer'], r['inner']; zi, zo = r['z']
        def along(R, s):
            D = [0]; [D.append(D[-1] + math.dist(p, q)) for p, q in zip(R, R[1:])]; d = s * D[-1]; i = max(j for j in range(len(D)) if D[j] <= d + 1e-9); i = min(i, len(R) - 2); w = (d - D[i]) / (D[i + 1] - D[i]); return (R[i][0] + (R[i + 1][0] - R[i][0]) * w, R[i][1] + (R[i + 1][1] - R[i][1]) * w)
        end = lambda s: 1 - 0.25 * abs(2 * s - 1) ** 2  # lower to the ends
        for q, nb, ns, nt in ((m, r['fields'], 3, 5), (far, 6, 1, 2)):
            def pt(s, t, sw): p, w = along(Y, s), along(X, s); return (p[0] + (w[0] - p[0]) * t, p[1] + (w[1] - p[1]) * t, (zi + (zo - zi) * t ** 1.4 + 2.2 * math.sin(math.pi * t)) * end(s) + sw)
            for i in range(nb):
                for j in range(ns):
                    s, e = (i + j / ns) / nb, (i + (j + 1) / ns) / nb; bu = lambda j: 1.3 * math.sin(math.pi * j / ns)
                    for l in range(nt): A = [pt(s, l / nt, bu(j)), pt(e, l / nt, bu(j + 1)), pt(e, (l + 1) / nt, bu(j + 1)), pt(s, (l + 1) / nt, bu(j))]; q.quad(W, *A); q.quad(mix(W, '#5a6470', 0.35), *A[::-1])
            if q is m:
                with m.fine():
                    for i in range(nb + 1): s = i / nb; strut(m, pt(s, 0.0, -0.2), pt(s, 0.5, -0.3), 0.3, S, 4); strut(m, pt(s, 0.5, -0.3), pt(s, 1.0, -0.2), 0.3, S, 4)
                for i in range(nb + 1): s = i / nb; w = along(X, s); d = math.dist(w, (cx, cy)); g = (w[0] + (cx - w[0]) * 3.0 / d, w[1] + (cy - w[1]) * 3.0 / d, hs * 0.75); strut(m, g, pt(s, 0.98, -0.2), 0.4, S, 5); strut(m, g, pt(s, 0.55, -0.3), 0.35, S, 5)

# ---- 城市舞台, 藝文推廣處 -------------------------------------------------------------------------------------------------------------------------------------------------------

def city_stage(k, rec, o):
    """城市舞台: to the road a brick wall and above it a leaning field of light and dark plates, the stage tower behind; beside it the offices of brown brick with deep window strips"""
    m, far = k.near, k.far; L = Loc(k); B, P1, P2, O, G = (k.v('colours.' + c) for c in ('brick', 'plate', 'plate_dark', 'office', 'glass')); z0 = k.foot; lo, h, lean = k.v('foot_height'), k.v('eave'), k.v('lean'); x0, y0, x1, y1 = k.v('hall')
    for s, f in L.four(x0, y0, x1, y1).items():
        for q in (m, far): wall(q, f, 0, f.L, z0, h if s != 'S' else lo, B)
        if s == 'S':
            n, r = k.v('plates'); rnd = lambda i, j: (i * 7 + j * 11 + i * j * 3) % 5
            for q in (m, far): q.quad(mix(B, '#000000', 0.4), f.at(0, 0, lo), f.at(f.L, 0, lo), f.at(f.L, 0.5, lo), f.at(0, 0.5, lo)); q.quad(mix(P1, P2, 0.4), f.at(0, 0.5, lo), f.at(f.L, 0.5, lo), f.at(f.L, lean, h), f.at(0, lean, h)); q.quad(P1, f.at(0, lean, h), f.at(f.L, lean, h), f.at(f.L, 0, h), f.at(0, 0, h)); q.face(P2, [f.at(0, 0, lo), f.at(0, 0.5, lo), f.at(0, lean, h), f.at(0, 0, h)]); q.face(P2, [f.at(f.L, 0, h), f.at(f.L, lean, h), f.at(f.L, 0.5, lo), f.at(f.L, 0, lo)])
            for i in range(n):
                for j in range(r):
                    c = (P1, P2, P1, mix(P1, P2, 0.5), P2)[rnd(i, j)]; a, b, za, zb = f.L * i / n + 0.05, f.L * (i + 1) / n - 0.05, lo + (h - lo) * j / r + 0.05, lo + (h - lo) * (j + 1) / r - 0.05; v = lambda z: 0.5 + (lean - 0.5) * (z - lo) / (h - lo) + 0.05
                    m.quad(c, f.at(a, v(za), za), f.at(b, v(za), za), f.at(b, v(zb), zb), f.at(a, v(zb), zb))
    tx0, ty0, tx1, ty1, tz = k.v('fly_tower')
    for q in (m, far): q.polygon('#8b8883', ccw(L.rect(x0, y0, x1, y1)), h); q.prism(B, ccw(L.rect(tx0, ty0, tx1, ty1)), h - 0.1, tz, top='#8b8883')
    fl, st = k.v('office_storey'), k.v('office_height')
    for x0, y0, x1, y1, z in k.v('offices'):
        za = z0 if z <= st + 3 else st - 1
        for s, f in L.four(x0, y0, x1, y1).items(): panes(k, f, 0, f.L, za, z, O, [dict(at=[f.L / 2], w=f.L - 1.6, z=(fl * j + 1.2, fl * (j + 1) - 0.6), nu=max(1, round(f.L / 3.0)), nz=1) for j in range(1, int((z - 1) / fl))] if za == z0 else [], glass=G, bar='#8d8a84', deep=0.8 if f.L > 9 else 0.0)
        for q in (m, far): q.polygon('#8b8883', ccw(L.rect(x0, y0, x1, y1)), z)

# ---- 臺北當代藝術館 ---------------------------------------------------------------------------------------------------------------------------------------------------------

def brick_school(k, rec, o):
    """臺北當代藝術館: a very long two-storey school of red brick, white windows in even step, cream arched porch in the middle with a little clock tower over it, grey-green roofs"""
    m, far = k.near, k.far; L = Loc(k); B, S, T, G, W = (k.v('colours.' + c) for c in ('brick', 'stone', 'tile', 'glass', 'frame')); e, rg = k.v('eave'), k.v('ridge'); dk = mix(B, '#000000', 0.18)
    R = lambda f, skip=(): [dict(at=[u for u in spots(dict(every=k.v('bay')), 0, f.L) if not any(a < u < b for a, b in skip)], w=1.5, z=z, frame=W, fw=0.22, nu=3, nz=3) for z in ((1.0, 3.5), (5.1, 7.3))]
    for x0, y0, x1, y1, sides in k.v('wings'):
        for s, f in L.four(x0, y0, x1, y1).items():
            if s in sides: c = f.uv(*L.p(0, y0))[0]; panes(k, f, 0, f.L, k.foot, e, B, R(f, [(c - 4.6, c + 4.6)] if s == 'S' and x0 < 0 < x1 and x1 - x0 < 60 else ()) if f.L > 6 else [], glass=G, bar=W, bands=[(4.2, 4.5, dk, 0.06), (0, 0.6, S, 0.08), (e - 0.3, e, W, 0.15)]); U = spots(dict(every=k.v('bay')), 0, f.L); f.L > 12 and [block(m, f, u - 0.2, u + 0.2, k.foot, e - 0.3, B, 0.12, faces='flr') for u in [(v + w) / 2 for v, w in zip(U, U[1:])][1::3] if abs(u - c) > 5]
        f = L.f(x0, y0, x1, y0) if x1 - x0 > y1 - y0 else L.f(x1, y0, x1, y1); d = min(x1 - x0, y1 - y0)
        for q in (m, far): hip_roof(q, f, 0, f.L, -d, 0, e, (rg - e) * min(1, d / 14), T, 1.1, soffit='#5d5a52' if q is m else None)
    f = L.f(-11, k.v('front'), 11, k.v('front')); c = 11; hw, out, hp = k.v('porch.half'), k.v('porch.out'), k.v('porch.height'); g = f.sub(0, None, out)
    for q in (m, far): q.polygon(S, ccw([f.at(c - hw, out)[:2], f.at(c + hw, out)[:2], f.at(c + hw, 0)[:2], f.at(c - hw, 0)[:2]]), hp); block(q, f, c - hw, c + hw, k.foot, hp, S, out, 0, faces='lr') ; block(q, g, c - hw - 0.2, c + hw + 0.2, hp - 0.5, hp, S, 0.25, -out, faces='flr+-')
    arch_wall(m, g, c - hw, c + hw, k.foot, hp, c - 2.6, c + 2.6, 2.0, 2.4, S, 0.0, 1.0); wall(far, g, c - hw, c + hw, k.foot, hp, S); wall(far, g, c - 2.4, c + 2.4, 0, 4.4, '#4a443e', 0.12); wall(m, f, c - 2.4, c + 2.4, 0.2, 3.6, '#4a3a30', 0.1)
    n = 4; steps(m, g, c - hw, c + hw, n, 0.15, 0.4, '#bab5a9', 0.0)
    for q in (m, far): block(q, f, c - 4.2, c + 4.2, hp - 0.2, e + 1.2, S, 0.25, -5, faces='flr+'); wall(q, f, c - 3.4, c + 3.4, hp + 0.4, e - 1.0, W, 0.35); [wall(q, f, c + d - 0.75, c + d + 0.75, hp + 0.6, e - 1.2, G, 0.4 if q is m else 0.45) for d in (-2.2, 0, 2.2)]
    x, y = L.p(0, k.v('front') + 4); t = k.v('axis')['deg']; zt = k.v('top')
    for q in (m, far): q.box(S, x, y, e + 1.0, 4.2, 4.2, zt - e - 4.2, math.radians(t)); q.box(mix(S, T, 0.4), x, y, zt - 3.2, 3.0, 3.0, 2.2, math.radians(t)); q.box(T, x, y, zt - 1.0, 3.8, 3.8, 0.35, math.radians(t)); q.box(S, x, y, zt - 0.65, 1.8, 1.8, 0.65, math.radians(t))
    disc(m, L.f(-1.5, k.v('front') + 2.48, 1.5, k.v('front') + 2.48), 1.5, zt - 2.1, 0.75, '#e9e6da', 0.05, 12)
    for u in (-13.5, 13.5):  # the eyebrow dormers
        for q in (m, far): d = L.f(u - 1.6, k.v('front') + 2.0, u + 1.6, k.v('front') + 2.0); A = arch(0, 3.2, e + 0.8, 1.0, 8 if q is m else 4); q.face(G, [d.at(0, 0, e + 0.2), d.at(3.2, 0, e + 0.2)] + [d.at(p, 0, z) for p, z in A[::-1]]); [q.quad(T, d.at(p, 0.2, z), d.at(r, 0.2, w), d.at(r, -3, w), d.at(p, -3, z)) for (p, z), (r, w) in zip(A, A[1:])]

# ---- 南海學園 --------------------------------------------------------------------------------------------------------------------------------------------------------------

def arts_court(k, rec, o):
    """國立臺灣藝術教育館: two storeys of grey stone round courts, in front a gate hall with a roof of orange tiles over red columns, behind a small round temple roof"""
    m, far = k.near, k.far; L = Loc(k); W, R, T, G, D = (k.v('colours.' + c) for c in ('wall', 'column', 'tile', 'glass', 'trim')); e = k.v('eave'); z0 = k.foot; lt = mix(W, '#ffffff', 0.25)
    for i in range(len(o)): f = k.edge(i); panes(k, f, 0, f.L, z0, e, W, [dict(every=3.4, w=1.3, z=z, nu=2, nz=2) for z in ((1.1, 2.9), (4.5, 6.3))] if f.L > 5 else [], glass=G, bar=lt, far=f.L > 7, bands=[(e - 0.35, e, lt, 0.2)])
    [wall(far, k.edge(i), 0, k.edge(i).L, z0, e, W) for i in range(len(o)) if k.edge(i).L <= 7]
    for q in (m, far): q.polygon('#a39f96', o, e - 0.3)
    x0, y0, x1, y1 = k.v('gatehouse.rect'); ze, zr = k.v('gatehouse.eave'), k.v('gatehouse.ridge'); f = L.f(x0, y0, x1, y0); B = f.L; pw = B * 0.17
    for q in (m, far):
        [wall(q, L.four(x0, y0, x1, y1)[s], 0, y1 - y0 if s in 'EW' else B, z0, ze, W) for s in 'NEW']; [block(q, f, a, b, z0, ze, W, 0, -3, faces='flr') for a, b in ((0, pw), (B - pw, B))]; wall(q, f, pw, B - pw, 0, ze, '#7f3a34', -3.0); wall(q, f, pw, B - pw, ze * 0.55, ze - 1.4, G, -2.9); block(q, f, pw, B - pw, ze * 0.44, ze * 0.52, lt, -0.9, -3, faces='f+-'); block(q, f, pw, B - pw, ze - 0.9, ze, D, 0.1, -3, faces='f-')
        upturned_roof(q, f, 0, B, -(y1 - y0), 0, ze, zr - ze, k.v('colours.tile_tint') if q is m else T, over=1.6, gable=0.45, inset=3.2, lift=0.7, mat='tile_gold' if q is m else None, ridge=T if q is m else None, edge=mix(T, '#000000', 0.2) if q is m else None, soffit=D if q is m else None, gable_c=T, nu=8 if q is m else 2, nt=3 if q is m else 2, ns=None if q is m else 2)
    for i in range(4): x, y, _ = f.at(pw + 0.3 + (B - 2 * pw - 0.6) * i / 3, -0.35); m.cyl(R, x, y, 0, 0.38, ze - 0.8, 8, cap=False); i % 3 == 0 and far.box(R, x, y, 0, 0.7, 0.7, ze - 0.8, f.yaw, faces='nesw')
    steps(m, f, pw, B - pw, 4, 0.15, 0.4, lt, 0.2); x, y, r, za, zb = k.v('temple'); x, y = L.p(x, y); a = math.radians(k.v('axis')['deg'])
    for q in (m, far): q.box(W, x, y, e - 0.4, r * 2.3, r * 2.3, 2.4, a); q.cyl(R, x, y, e + 1.9, r * 0.8, za - e - 1.9, 10 if q is m else 6, cap=False); tent_roof(q, x, y, r, 12 if q is m else 6, za, zb - za - 0.6, k.v('colours.tile_tint') if q is m else T, nt=3 if q is m else 1, mat='tile_gold' if q is m else None, ridge=None, lift=0.0, tip=0.7, tip_c=T)

def white_theatre(k, rec, o):
    """南海劇場: white many-sided house with a low white tent roof; stairs, red columns and a small green roof before the door"""
    m, far = k.near, k.far; L = Loc(k); W, R, T, G = (k.v('colours.' + c) for c in ('wall', 'red', 'tile', 'green')); e = k.v('eave'); z0 = k.foot; lt = mix(W, '#000000', 0.12); d = k.v('door_edge')
    for i in range(len(o)):
        f = k.edge(i); n = max(1, int(f.L / 4.2)); c = f.L / 2
        if i == d: rows = [dict(at=[c - 6.5, c - 2.2, c + 2.2, c + 6.5], w=0.9, z=(6.4, 7.7), c=G, nu=1)]
        else: rows = [dict(n=n, w=2.6, z=z, c=R, nu=3, nz=2) for z in ((1.4, 2.9), (5.4, 7.2))]
        panes(k, f, 0, f.L, z0, e, W, rows, glass='#5b3a38', bar=W, bands=[(e - 0.35, e, lt, 0.25), (0, 0.5, lt, 0.1)])
    c = o.c; r = [(c[0] + (p[0] - c[0]) * 0.72, c[1] + (p[1] - c[1]) * 0.72) for p in o]; top = k.v('top')
    for q in (m, far): q.polygon(mix(W, '#000000', 0.08), o, e - 0.3); ring_band(q, r, e - 0.3, e + 0.5, W, 0.0); pyramid(q, r, e + 0.5, top - e - 1.3, W, 0.0); q.lathe(W, *c, [(0.6, top - 1.1), (0.7, top - 0.6), (0.0, top)], 8 if q is m else 4)
    f = k.edge(d); c = f.L / 2; pl = k.v('platform'); w = k.v('stairs_half'); n = round(pl / 0.16)
    for q in (m, far): block(q, f, c - w, c + w, z0, pl, '#b9b6ae', 4.5); gable = f.sub(c - w * 0.8, c + w * 0.8, 4.0); hip_roof(q, gable, 0, gable.L, -4.0, 0, pl + 3.4, 1.7, T, 0.9, (True, True)); [q.box(R, *f.at(c + w * 0.75 * s, 3.8)[:2], pl, 0.4, 0.4, 3.4, f.yaw, faces='nesw') for s in (-1, -0.33, 0.33, 1)]; wall(q, f, c - 1.6, c + 1.6, pl, pl + 2.8, '#8f2f33', 0.12)
    steps(m, f, c - w, c + w, n, pl / n, 0.38, '#c2bfb7', 4.5, cheeks='#b9b6ae', cw=0.5); far.quad('#b5b2aa', f.at(c - w, 4.5 + n * 0.38, 0), f.at(c + w, 4.5 + n * 0.38, 0), f.at(c + w, 4.5, pl), f.at(c - w, 4.5, pl))

def round_tower(k, rec, o):
    """臺北當代工藝設計分館 (the old 科學館 after the 天壇): body of pale stone blocks, over it a flaring ring of red and white lattice, a gallery, a wide round eave of green tiles, a smaller drum and the pointed roof; painted porch to the road"""
    m, far = k.near, k.far; L = Loc(k); S, R, T, W, D = (k.v('colours.' + c) for c in ('stone', 'red', 'tile', 'white', 'dark')); z0 = k.foot; b = k.v('body'); Z = k.v('tiers'); x, y = L.p(*k.v('middle')); g2 = mix(T, '#000000', 0.25); pk = mix(R, W, 0.42)
    for i in range(len(o)):
        f = k.edge(i); panes(k, f, 0, f.L, z0, b, S, [dict(n=max(1, int(f.L / 3.4)), w=1.2, z=z, c=R, nu=2, nz=3) for z in ((1.6, 3.8), (6.4, 8.6), (10.8, 12.8))] if f.L > 4 else [], glass=R, bar=W, bands=[(b - 0.5, b, mix(S, '#ffffff', 0.3), 0.2)])
    for q, n in ((m, 36), (far, 11)):
        q.polygon(mix(S, '#000000', 0.1), o, b); (r0, za), (r1, zb), (r2, zc), (r3, zd), (r4, ze), (r5, zf) = Z  # foot of the ring, its top, eave, drum, upper eave, tip
        q.lathe(S, x, y, [(r0 - 0.4, b), (r0, za)], n); q.lathe(pk, x, y, [(r0, za), (r1, zb)], n); q.lathe(mix(W, '#000000', 0.1), x, y, [(r1, zb), (r1 + 0.3, zb + 0.3), (r1 - 0.2, zb + 0.3)], n)
        q.lathe(mix(R, D, 0.45), x, y, [(r1 - 1.6, zb + 0.2), (r1 - 1.6, zc)], n); q.lathe(mix(g2, W, 0.4), x, y, [(r1 - 1.6, zc - 0.1), (r2, zc)], n); q.lathe(T, x, y, [(r2, zc), (r2, zc + 0.3), ((r2 + r3) / 2, zc + 1.0), (r3, zd)], n)
        q.lathe(mix(R, D, 0.55), x, y, [(r3, zd), (r3, ze)], n); q.lathe(mix(g2, W, 0.4), x, y, [(r3, ze - 0.1), (r4, ze)], n); q.lathe(T, x, y, [(r4, ze), (r4, ze + 0.25), (r4 * 0.6, ze + (zf - ze) * 0.3), (r4 * 0.25, ze + (zf - ze) * 0.6), (0.5, zf - 1.2), (r5, zf - 0.6), (0.0, zf)], n)
    for i in range(36):  # posts of the gallery and white lines of the lattice
        a = 2 * math.pi * i / 36; c, s = math.cos(a), math.sin(a); p = lambda r, z: (x + r * c, y + r * s, z); strut(m, p(Z[0][0] + 0.08, Z[0][1]), p(Z[1][0] + 0.08, Z[1][1]), 0.09, W, 3); strut(m, p(Z[1][0], Z[1][1] + 0.3), p(Z[1][0] - 0.1, Z[2][1]), 0.12, W, 4)
    m.lathe(W, x, y, [(Z[1][0] + 0.02, Z[1][1] + 1.25), (Z[1][0] + 0.02, Z[1][1] + 1.4)], 36); hm = (Z[0][1] + Z[1][1]) / 2; rm = (Z[0][0] + Z[1][0]) / 2 + 0.06; [m.lathe(W, x, y, [(rm + d * (Z[1][0] - Z[0][0]) / (Z[1][1] - Z[0][1]) - 0.0, hm + d), (rm + (d + 0.14) * (Z[1][0] - Z[0][0]) / (Z[1][1] - Z[0][1]), hm + d + 0.14)], 36) for d in (-1.2, 0, 1.2)]
    x0, y0, x1, y1 = k.v('porch'); f = L.f(x0, y0, x1, y0); B = f.L; hp = k.v('porch_height'); zm = hp * 0.44
    for q in (m, far):
        [wall(q, L.four(x0, y0, x1, y1)[s], 0, y1 - y0, z0, hp, S) for s in 'EW']; block(q, f, 0, B, zm, zm + 1.5, W, 0.9, -0.5); block(q, f, 0, B, hp - 2.2, hp, '#5e8a86', 0.1, -0.5); wall(q, f, 0, B, z0, zm, mix(S, '#000000', 0.12), -0.4); wall(q, f, 0, B, zm + 1.5, hp - 2.2, mix(R, W, 0.35), -0.4); wall(q, f, B * 0.2, B * 0.8, 0, zm - 1.4, R, -0.28); hip_roof(q, f, 0, B, y0 - y1, 0, hp, 1.6, T, 1.0, (True, True))
    for i in range(5): u = B * i / 4; block(m, f, max(0, u - 0.3), min(B, u + 0.3), zm + 1.5, hp - 2.2, W, 0.1, -0.4, faces='flr')
    for i in range(8): u = B * (i + 0.5) / 8; wall(m, f, u - 0.35, u + 0.35, hp - 1.7, hp - 0.6, '#d5cdb8' if i % 2 else '#a8443c', 0.14); wall(m, f, u - 0.5, u + 0.5, zm + 0.35, zm + 1.1, '#6d6a64', 0.94)
    steps(m, f, B * 0.1, B * 0.9, 6, 0.16, 0.4, '#b5b1a7', 0.1)

# ---- 臺博館土銀展示館 --------------------------------------------------------------------------------------------------------------------------------------------------------

def bank_hall(k, rec, o):
    """勸業銀行舊廈: grey washed stone at a street corner; eight giant fluted columns to one road and five to the other before a dark hall, heavy banded piers at the ends, two round ones at the cut corner, a high frieze over all"""
    m, far = k.near, k.far; L = Loc(k); S, D, T = (k.v('colours.' + c) for c in ('stone', 'dark', 'roof')); z0 = k.foot; zc, h = k.v('column_top'), k.v('eave'); re = k.v('recess'); lt, dk = mix(S, '#ffffff', 0.12), mix(S, '#000000', 0.22); r = k.v('column')
    def crown(f):  # frieze
        for q in (m, far): wall(q, f, 0, f.L, zc, h, S); block(q, f, 0, f.L, h - 0.5, h, lt, 0.45, -0.3, faces='fb+-')
        band(m, f, 0, f.L, zc + 0.2, zc + 0.5, dk, 0.1); block(m, f, 0, f.L, h - 1.5, h - 1.2, lt, 0.25, faces='f+-'); n = max(1, int(f.L / 1.3)); m.lite = 0; [wall(m, f, f.L * i / n + 0.2, f.L * (i + 0.6) / n + 0.2, h - 1.15, h - 0.6, dk, 0.06) for i in range(n)]; m.lite = 1
    def pier(f, a, b, back=0.0):
        for q in (m, far): block(q, f, a, b, z0, zc, S, 0.0, -re, faces='flr')
        for z in (0.9, 1.3, 3.6, 3.95, 4.3, 7.4, 7.75, 8.1, zc - 1.0): z < zc and block(m, f, a - 0.05, b + 0.05, z, z + 0.2, lt, 0.16, faces='f+-')
    corner = None
    for i in range(len(o)):
        f = k.edge(i); crown(f)
        if 3 < f.L < 6 and f.n[0] * L.c + f.n[1] * L.s < -0.3 and f.n[1] * L.c - f.n[0] * L.s < -0.3: corner = f; continue
        if not (f.n[1] * L.c - f.n[0] * L.s < -0.9 or f.n[0] * L.c + f.n[1] * L.s < -0.9): panes(k, f, 0, f.L, z0, zc, S, [dict(every=4.2, w=1.6, z=z, nu=2, nz=3) for z in ((1.2, 3.6), (5.4, 8.6))] if f.L > 6 else [], glass=D, bar='#77736a')
    for (x0, y0, x1, y1), n, pa, pb in k.v('colonnades'):
        f = L.f(x0, y0, x1, y1); B = f.L; pier(f, 0, pa); pier(f, B - pb, B)
        for q in (m, far): wall(q, f, pa, B - pb, z0, zc, mix(S, D, 0.45), -re); q.quad(dk, f.at(pa, -re, zc), f.at(B - pb, -re, zc), f.at(B - pb, 0, zc), f.at(pa, 0, zc)); block(q, f, pa, B - pb, z0, 0.35, lt, 0.05, -re, faces='f+')
        p = (B - pa - pb) / n
        for j in range(n + 1): u = pa + p * j; a, b = u - p / 2 + r + 0.2, u + p / 2 - r - 0.2; a, b = max(a, pa + 0.2), min(b, B - pb - 0.2); [wall(q, f, a, b, za, zb, D, -re + (0.06 if q is m else 0.12)) for q in (m, far) for za, zb in ((0.6, 3.4), (4.4, zc - 1.2))]
        for j in range(n):
            x, y, _ = f.at(pa + p * (j + 0.5), -r - 0.1); m.cyl(S, x, y, 0.35, r, zc - 0.95, 12, cap=False); block(m, f, pa + p * (j + 0.5) - r - 0.15, pa + p * (j + 0.5) + r + 0.15, zc - 0.6, zc, lt, 0.05, -2 * r - 0.3, faces='flrb-'); far.box(S, x, y, 0.35, r * 1.7, r * 1.7, zc - 0.35, f.yaw, faces='nesw')
            with m.fine(): [strut(m, (x + (r + 0.01) * math.cos(a), y + (r + 0.01) * math.sin(a), 0.5), (x + (r + 0.01) * math.cos(a), y + (r + 0.01) * math.sin(a), zc - 0.7), 0.05, dk, 3) for a in [f.yaw - math.pi / 2 + d for d in (-1.2, -0.6, 0, 0.6, 1.2)]]
    if corner:  # the cut corner
        f = corner; B = f.L; g = Frame(f.at(-0.9, 0)[:2], f.at(B + 0.9, 0)[:2])
        for q in (m, far): wall(q, f, 0, B, z0, zc, mix(S, D, 0.6), -re - 0.8)
        for u in (0.0, B):
            x, y, _ = f.at(u, -0.75)
            for q in (m, far): q.cyl(S, x, y, z0, 1.05, zc - z0, 14 if q is m else 6, cap=False)
            [m.lathe(lt, x, y, [(1.05, z), (1.2, z + 0.05), (1.2, z + 0.2), (1.05, z + 0.25)], 14) for z in (0.9, 1.3, 3.6, 3.95, 7.4, 7.75, zc - 1.2, zc - 0.6)]
        disc(m, f, B / 2, (zc + h) / 2 - 0.2, 0.95, lt, 0.12, 8); disc(m, f, B / 2, (zc + h) / 2 - 0.2, 0.7, dk, 0.16, 8)
    for q in (m, far): q.polygon(T, o, h - 0.35); x0, y0, x1, y1, z = k.v('penthouse'); q.prism('#c4c3bd', ccw(L.rect(x0, y0, x1, y1)), h - 0.35, z, top=T)

FORMS = {q.__name__: q for q in (city_gate, workshop_office, clab, winery, sheds, railway_office, brick_hall, reading_box, guest_house, stone_wall, park_wall, concert_hall, palace_museum, corner_hall, checked_tower, stepped, factory, depots, gymnasium, stadium, city_stage, brick_school, arts_court, white_theatre, round_tower, bank_hall)}
