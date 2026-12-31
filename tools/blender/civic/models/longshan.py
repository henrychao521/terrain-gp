"""艋舺龍山寺: gate and wall on 廣州街, a forecourt, the front hall in five parts with roofs of different height, the double roof of the main hall behind it, side wings with the hexagonal bell and drum towers, the rear hall.
Local axes from OpenStreetMap: x along the front (to the right as seen from the street), y towards the back. The plan is measured; heights are read off photos. The carvings on the ridges are only bands and tails."""
import math
from ..core import Frame, balustrade, block, ccw, column, courses, disc, steps, wall
from ..parts_temple import brackets, saddle_roof, tent_roof, tiled_wall, upturned_roof

def build(k, rec, o):
    m, far = k.near, k.far; T, TT, GE, S, RI, DK, RD, GO, WH, CO = (k.v('colours.' + c) for c in ('tile', 'tile_tint', 'eave', 'stone', 'ridge', 'dark', 'red', 'gold', 'white', 'column')); ax, ay, deg = k.v('axis'); co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg)); z0 = k.foot; H = lambda n: k.v('heights.' + n)
    at = lambda x, y: (ax + co * x - si * y, ay + si * x + co * y); F = Frame(at(0, 0), at(1, 0)); W = Frame(at(0, 0), at(0, 1)); R = lambda a, b: Frame(at(*a), at(*b)); SF = '#6f5a48'
    both = ((m, 'tile_orange', TT, 1), (far, None, T, 0))
    def hall(x0, x1, y0, y1, h, c=S, z=None, both=True):  # four walls
        for q in (m, far)[:2 if both else 1]: q.prism(c, [at(*p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], z0 if z is None else z, h)
    def saddle(x0, x1, y0, y1, z, h, along='x', ends=S, **kw):
        fr, r = (F, (x0, x1, -y1, -y0)) if along == 'x' else (W, (y0, y1, x0, x1)); a = {'over': 0.9, 'side': 0.35, 'bow': 0.45, 'tail': 1.3, **kw}
        for q, mat, c, n in both: b = dict(a) if n else dict(a, tail=0, verge=0); saddle_roof(q, fr, *r, z, h, c, mat=mat, nu=6 if n else 2, nt=4 if n else 1, ridge=RI, edge=GE if n else None, wall_c=ends, soffit=SF if n else None, **b)
    def hipped(x0, x1, y0, y1, z, h, **kw):
        for q, mat, c, n in both: b = {'over': 1.3, 'gable': 0.45, 'bow': 0.35, 'rbow': 0.55, 'lift': 0.75, 'flare': 0.5, 'tail': 1.7, 'horn': 1.0, 'sag': 1.3, **kw}; n or b.update(tail=0, horn=0, bow=b['bow'] * 0.6, lift=b['lift'] * 0.5, rbow=0.2); upturned_roof(q, F, x0, x1, -y1, -y0, z, h, c, mat=mat, nu=10 if n else 2, nt=4 if n else 2, ns=6 if n else 2, ridge=RI if n else None, rw=0.4, rh=0.8, corner=0.45, edge=GE if n else None, eh=0.25, soffit=SF if n else None, gable_c='#8f7a62', **b)
    # ---------- the front hall: middle, two passages, two corner halls (three roofs high, middle, low)
    y0, y1 = -6.1, 6.1; mw, pw, ew = k.v('front.middle'), k.v('front.passage'), 19.9; e, ep, er = H('front_eave'), H('passage_eave'), H('corner_eave')
    hall(-mw, mw, y0 + 2.2, y1, e); [hall(*x, y0 + 0.9, y1, ep) for x in ((-pw, -mw), (mw, pw))]; [hall(*x, y0, y1, er) for x in ((-ew, -pw), (pw, ew))]
    f = R((-mw, y0 + 2.2), (mw, y0 + 2.2)); c = f.L / 2
    for q in (m, far): block(q, R((-mw, y0), (mw, y0)), 0, 2 * mw, z0, 0.45, S, 0.3, -2.2, faces='flr+'); block(q, R((-mw, y0), (mw, y0)), 0, 2 * mw, e - 1.15, e - 0.1, '#6a4a34', 0.1, -2.2, faces='flr-')
    brackets(m, [at(*p) for p in ((-mw, y0), (mw, y0), (mw, y0 + 0.3), (-mw, y0 + 0.3))], e - 0.75, e - 0.1, '#7d5a3a', GO, out=0.5, step=1.2)
    wall(m, R((-mw, y0), (mw, y0)), 0.2, 2 * mw - 0.2, e - 1.1, e - 0.8, GO, 0.16)
    for x, w, h in ((0, 1.15, 3.6), (-4.6, 0.85, 3.2), (4.6, 0.85, 3.2)): wall(m, f, c + x - w, c + x + w, 0.45, h, RD, 0.05); wall(m, f, c + x - 0.04, c + x + 0.04, 0.45, h, DK, 0.09); [block(m, f, c + x + s * (w + 0.15) - 0.15, c + x + s * (w + 0.15) + 0.15, 0.45, h + 0.3, S, 0.18, faces='flr') for s in (-1, 1)]; block(m, f, c + x - w - 0.3, c + x + w + 0.3, h, h + 0.35, S, 0.2, faces='flr-+'); wall(far, f, c + x - w, c + x + w, 0.45, h, RD, 0.06)
    for x in (-2.45, 2.45): wall(m, f, c + x - 0.75, c + x + 0.75, 1.1, 3.3, '#8d836f', 0.08); wall(m, f, c + x - 0.5, c + x + 0.5, 1.5, 2.9, '#5b5246', 0.13); wall(m, f, c + x - 0.95, c + x + 0.95, 0.45, 0.95, '#a79d88', 0.08)
    for x in (-mw + 0.4, -2.45, 2.45, mw - 0.4): column(m, *at(x, y0 + 0.35), 0.45, e - 1.1, 0.27, CO, 8); far.box(CO, *at(x, y0 + 0.35), 0.3, 0.5, 0.5, e - 1.3, math.radians(deg), faces='sew')
    for s in (-1, 1):
        a, b = sorted((s * mw, s * pw)); f = R((a, y0 + 0.9), (b, y0 + 0.9)); c = f.L / 2; wall(m, f, c - 0.85, c + 0.85, z0, 2.9, DK, 0.05); [block(m, f, c + t * 1.0 - 0.15, c + t * 1.0 + 0.15, z0, 3.1, '#a79d88', 0.15, faces='flr') for t in (-1, 1)]; wall(m, f, 0.2, f.L - 0.2, 3.3, 3.8, GO, 0.08); wall(far, f, c - 0.9, c + 0.9, 0, 3, DK, 0.05)
        a, b = sorted((s * pw, s * ew)); f = R((a, y0), (b, y0)); c = f.L / 2; wall(m, f, 0, f.L, z0, 0.8, '#a39a86', 0.08); wall(m, f, 0, f.L, 0.8, 0.95, '#8f8672', 0.12)
        for u in (0.25, c - 1.7, c + 1.7, f.L - 0.25): block(m, f, u - 0.25, u + 0.25, 0.95, er - 0.6, '#c9c1ad', 0.14, faces='flr')
        wall(m, f, 0, f.L, er - 0.75, er - 0.25, '#7d5a3a', 0.18); disc(m, f, c, 2.45, 0.85, '#a39a86', 0.1, 12, 0.62); disc(m, f, c, 2.45, 0.62, DK, 0.08, 12); disc(far, f, c, 2.45, 0.8, DK, 0.08, 6)
        for u in (c - 2.9, c + 2.9): wall(m, f, u - 0.6, u + 0.6, 1.5, 3.1, '#8d836f', 0.07); wall(m, f, u - 0.42, u + 0.42, 1.7, 2.9, '#4f6f66', 0.12)
        side = R((s * ew, y0), (s * ew, y1)) if s > 0 else R((-ew, y1), (-ew, y0)); wall(m, side, 0, side.L, z0, 0.8, '#a39a86', 0.08); [wall(m, side, u - 0.6, u + 0.6, 1.6, 3.0, '#4f6f66', 0.07) for u in (3, 6.1, 9.2)]
        saddle(*sorted((s * (mw - 0.2), s * (pw + 0.3))), y0 + 0.9, y1 - 0.5, ep, H('passage_ridge') - ep, side=0.0, bow=0.15, tail=0.0, verge=0)
        hipped(*sorted((s * pw, s * ew)), y0, y1, er, H('corner_ridge') - er - 1.4, over=1.0, tail=0.9, horn=0.8, lift=0.5, inset=2.6, sag=1.2)
        x = s * (pw + ew) / 2; hall(x - 2.6, x + 2.6, -2.4, 2.4, H('corner_ridge') - 1.2, '#8f7a62', z=er + 0.6, both=False); saddle(x - 2.6, x + 2.6, -2.4, 2.4, H('corner_ridge') - 1.6, 1.6, ends='#8f7a62', over=0.8, bow=0.5, tail=1.1)  # the small raised roof on each corner hall
    hipped(-mw, mw, y0, y1, e, H('front_ridge') - e, inset=2.6)
    # ---------- the main hall: platform, gallery of dark columns, two roofs
    X0, X1, Y0, Y1 = k.v('main.rect'); zp = 1.3; e1, e2, zr = H('main_eave'), H('main_upper'), H('main_ridge'); P = 1.6; g = 2.6
    for q in (m, far): q.prism('#b3ab98', [at(*p) for p in ((X0 - P, Y0 - P - 2), (X1 + P, Y0 - P - 2), (X1 + P, Y1 + P), (X0 - P, Y1 + P))], z0, zp)
    f = R((X0 - P, Y0 - P - 2), (X1 + P, Y0 - P - 2)); balustrade(m, f, 0.2, f.L / 2 - 2.2, zp, 0.85, '#c9c1ad', -0.1, step=0.9, post=2.4); balustrade(m, f, f.L / 2 + 2.2, f.L - 0.2, zp, 0.85, '#c9c1ad', -0.1, step=0.9, post=2.4); steps(m, f, f.L / 2 - 2, f.L / 2 + 2, 7, zp / 7, 0.33, '#a79d88', 0.0, k.ground(*f.at(f.L / 2, 2)[:2]))
    hall(X0 + g, X1 - g, Y0 + g, Y1 - 0.6, e2 + 0.2, '#6e3a30', z=zp); f = R((X0 + g, Y0 + g), (X1 - g, Y0 + g)); [wall(m, f, f.L * j / 5 + 0.35, f.L * (j + 1) / 5 - 0.35, zp, 4.6, RD if j % 2 == 0 else '#4a3a30', 0.06) for j in range(5)]; wall(m, f, 0, f.L, 4.75, 5.4, GO, 0.08)
    r = [at(*p) for p in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1))]; n = 6
    for j in range(n):
        x = X0 + 0.4 + (X1 - X0 - 0.8) * j / (n - 1); y = Y0 + 0.4 + (Y1 - Y0 - 0.8) * j / (n - 1); pts = [at(x, Y0 + 0.4), at(x, Y1 - 0.4)] + ([at(X0 + 0.4, y), at(X1 - 0.4, y)] if 0 < j < n - 1 else [])
        for p in pts: m.cyl(CO, *p, zp, 0.3, e1 - zp - 0.5, 8, cap=False)
    brackets(m, r, e1 - 0.9, e1 - 0.1, '#7d5a3a', GO, out=0.6, step=1.5); i = 1.9; r2 = [at(*p) for p in ((X0 + i, Y0 + i), (X1 - i, Y0 + i), (X1 - i, Y1 - i), (X0 + i, Y1 - i))]
    for q, mat, c, n in both: upturned_roof(q, F, X0, X1, -Y1, -Y0, e1, 4.4, c, over=1.7, lift=0.8, bow=0.25, flare=0.5, sag=1.25, cut=0.34, mat=mat, nu=10 if n else 4, nt=3 if n else 1, ns=8 if n else 2, ridge=RI if n else None, rw=0.4, corner=0.45, horn=1.1 if n else 0, edge=GE, soffit=SF if n else None, spine=False, inset=(Y1 - Y0) / 2 + 1.7)
    for q in (m, far): q.prism('#7a4a38', r2, e1 + 0.9, e2)
    brackets(m, r2, e2 - 0.9, e2 - 0.05, '#7d5a3a', GO, out=0.5, step=1.5); hipped(X0 + i, X1 - i, Y0 + i, Y1 - i, e2, zr - e2, over=1.6, tail=2.0, horn=1.2, lift=0.9, inset=4.2); xc = (X0 + X1) / 2; yc = (Y0 + Y1) / 2; m.cyl(GO, *at(xc, yc), zr, 0.22, 1.4, 6, 0.05)
    # ---------- wings, rear hall, bell and drum tower
    we, wr = H('wing_eave'), H('wing_ridge')
    for x0, x1, a, b in ((-20.5, -13.0, 9.2, 48.0), (12.0, 20.0, 8.2, 48.0)):
        hall(x0, x1, a, b, we); saddle(x0, x1, a, b, we, wr - we, 'y', bow=0.3); inner = R((x1, a), (x1, b)) if x0 < 0 else R((x0, b), (x0, a)); outer = R((x0, b), (x0, a)) if x0 < 0 else R((x1, a), (x1, b)); n = 9
        for j in range(n): u = inner.L * (j + 0.5) / n; wall(m, inner, u - 1.3, u + 1.3, 0.3, 3.1, RD, 0.06); wall(m, outer, u - 0.6, u + 0.6, 1.6, 2.9, '#4f6f66', 0.06)
    hall(-20.7, 19.8, 47.3, 60.0, H('rear_eave')); saddle(-20.7, -7.0, 47.3, 60.0, H('rear_eave'), wr - H('rear_eave') + 0.6); saddle(6.4, 19.8, 47.3, 60.0, H('rear_eave'), wr - H('rear_eave') + 0.6); hall(-7.0, 6.4, 47.0, 60.0, H('rear_eave') + 1.2); hipped(-7.0, 6.4, 47.0, 60.0, H('rear_eave') + 1.2, H('rear_ridge') - H('rear_eave') - 1.2, over=1.2, inset=2.6)
    f = R((-20.7, 60.0), (19.8, 60.0)); f = R((19.8, 60.0), (-20.7, 60.0)); [wall(m, f, f.L * (j + 0.5) / 10 - 0.7, f.L * (j + 0.5) / 10 + 0.7, 1.5, 3.0, '#4f6f66', 0.06) for j in range(10)]
    t1, t2 = H('tower_eave'), H('tower_top')
    for x in (-16.7, 16.0):
        p = at(x, k.v('towers_y')); hexa = lambda r: [(p[0] + r * math.cos(math.radians(deg + 60 * i)), p[1] + r * math.sin(math.radians(deg + 60 * i))) for i in range(6)]; hx = hexa(2.5); hy = hexa(1.9)
        for q in (m, far): q.prism('#8f7a62', hx, we, t1 + 0.3); q.prism('#7d5a3a', hy, t1 + 0.6, t1 + 2.9)
        for a, b in zip(hx, hx[1:] + hx[:1]): g_ = Frame(a, b); wall(m, g_, 0.5, g_.L - 0.5, t1 - 1.9, t1 - 0.5, DK, 0.06)
        for a, b in zip(hy, hy[1:] + hy[:1]): g_ = Frame(a, b); wall(m, g_, 0.4, g_.L - 0.4, t1 + 1.1, t1 + 2.4, DK, 0.06)
        for q, mat, c, n in both: d = {'ridge': RI, 'edge': GE, 'nt': 3} if n else {'ridge': None, 'nt': 2}; tent_roof(q, *p, 2.5, 6, t1, 1.6, c, turn=math.radians(deg), over=1.1, lift=0.5, mat=mat, r_in=1.8, tip=0, **d); tent_roof(q, *p, 1.9, 6, t1 + 2.7, t2 - t1 - 2.7, c, turn=math.radians(deg), over=1.0, lift=0.5, mat=mat, tip=1.0 if n else 0, tip_c=RI, bulge=0.35, **d)
    # ---------- the gate on the street and the wall on both sides of it
    gx0, gx1, gy = k.v('gate_plan.x0'), k.v('gate_plan.x1'), k.v('gate_plan.y'); cx = (gx0 + gx1) / 2; zc = H('gate_column'); a, b = k.v('gate_plan.columns')
    for x in (cx - b, cx - a, cx + a, cx + b):
        p = at(x, gy); m.box(S, *p, z0, 0.62, 0.62, zc - z0, math.radians(deg), faces='nesw'); m.box('#a79d88', *p, z0, 0.95, 1.5, 0.75 - z0, math.radians(deg), faces='nesw+'); far.box(S, *p, z0, 0.62, 0.62, zc - z0, math.radians(deg), faces='nesw'); k.solid([at(x + u, gy + v) for u, v in ((-0.5, -0.8), (0.5, -0.8), (0.5, 0.8), (-0.5, 0.8))], zc)
    f = R((cx - b - 0.4, gy), (cx + b + 0.4, gy)); c = f.L / 2
    for q in (m, far): block(q, f, 0, f.L, zc, zc + 0.75, S, 0.4, -0.4); block(q, f, c - a, c + a, zc + 0.75, zc + 1.9, '#7d5a3a', 0.5, -0.5)
    for v in (0.46, -0.46): g_ = f if v > 0 else R((cx + b + 0.4, gy), (cx - b - 0.4, gy)); wall(m, g_, 0.3, c - a - 0.2, zc + 0.12, zc + 0.62, GO, 0.46); wall(m, g_, c - a + 0.2, c + a - 0.2, zc + 0.12, zc + 0.62, GO, 0.46); wall(m, g_, c + a + 0.2, f.L - 0.3, zc + 0.12, zc + 0.62, GO, 0.46); wall(m, g_, c - a + 0.3, c + a - 0.3, zc + 0.95, zc + 1.7, RD, 0.56)
    zg = zc + 0.75; hipped(gx0 + 1.1, gx1 - 1.1, gy - 0.9, gy + 0.9, zg + 0.15, 1.7, over=1.1, tail=0.9, horn=0.7, lift=0.35, inset=1.2, bow=0.25); hall(cx - a, cx + a, gy - 0.7, gy + 0.7, zg + 2.0, '#7d5a3a', z=zg + 0.9); hipped(cx - a, cx + a, gy - 0.7, gy + 0.7, zg + 2.0, H('gate_ridge') - zg - 2.0, over=1.0, tail=0.9, horn=0.7, lift=0.35, inset=1.5, bow=0.25)
    for a_, b_ in ((k.v('wall.x0'), gx0 + 0.6), (gx1 - 0.6, k.v('wall.x1'))): f = R((a_, gy), (b_, gy)); tiled_wall(m, f, 0, f.L, z0, k.v('wall.height'), WH, GE, base='#a39a86', lattice=2.6, far=far); k.solid([f.at(0, 0.25)[:2], f.at(f.L, 0.25)[:2], f.at(f.L, -0.25)[:2], f.at(0, -0.25)[:2]], k.v('wall.height'))
