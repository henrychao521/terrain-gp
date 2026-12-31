"""Walls of offices and large public buildings: relief grids, ribbon windows, vertical ribs, curtain walls, entrances, roof plant.

A window wall is not cut opening by opening: one dark pane fills the wall and spandrels and piers stand in front of it. That gives real depth for six triangles a
storey and six a pier, so a wall of 12 storeys and 20 bays costs about 200 triangles instead of 2,000.
"""
from .core import FACADE, GLASS, Frame, band, block, ccw, grow, parapet, pierced, wall

def relief(m, fr, u0, u1, z0, z1, floors, bays, c, glass, sill=0.9, head=0.5, pier=0.6, deep=0.3, mull=0, mc=None, lead=None, pv=0.06, spandrel=None, mat=FACADE, ends=True, pc=None, turn=0.0):
    """Storeys x bays of square windows between spandrels (their fronts on the wall line) and piers (pv in front of it). sill, head: wall below and above each window;
    pier: width between two windows (0: ribbon windows); lead: width of blank wall at both ends, default half a pier; mull: glazing bars in each window, left out on phones; turn: how far the outer piers run on, to close the corner with the next wall"""
    fh = (z1 - z0) / floors; lead = pier / 2 if lead is None else lead; a0, a1 = u0 + lead, u1 - lead; cw = (a1 - a0 + pier) / bays; b0 = a0 - pier / 2; sp = spandrel or c  # all windows as wide as each other
    with m.using(mat): wall(m, fr, a0, a1, z0 + sill * 0.6, z1 - head * 0.5, glass, -deep)
    for i in range(floors + 1):
        lo, hi = (z0 if i == 0 else z0 + fh * i - head), (z1 if i == floors else z0 + fh * i + sill)
        block(m, fr, a0, a1, lo, hi, sp, 0.0, -deep, faces='f' + ('+' if i < floors else '') + ('-' if i else ''))
    if lead > 0.01:
        for a, b, s in ((u0 - turn, a0, 'r'), (a1, u1 + turn, 'l')): block(m, fr, a, b, z0, z1, c, pv if pier else 0.0, -deep, faces='f' + s if ends else 'f')
    if pier:
        w = pier
        for i in range(1, bays): u = b0 + cw * i; block(m, fr, u - w / 2, u + w / 2, z0, z1, pc or c, pv, -deep, faces='flr')
    if mull:
        with m.fine():
            for i in range(bays):
                for j in range(1, mull + 1): u = b0 + cw * i + pier / 2 + (cw - pier) * j / (mull + 1); wall(m, fr, u - 0.04, u + 0.04, z0 + sill, z1 - head, mc or c, -deep + 0.05)
def relief_far(m, fr, u0, u1, z0, z1, floors, bays, c, glass, sill=0.9, head=0.5, pier=0.6, lead=None, v=0.05, max_rows=8, **_):
    """the same wall for the far mesh: a plain wall with a strip per storey (or per two storeys)"""
    wall(m, fr, u0, u1, z0, z1, c); lead = pier / 2 if lead is None else lead; fh = (z1 - z0) / floors; g = mix(glass, c, min(0.75, pier / max(0.1, (u1 - u0 - 2 * lead) / bays))) if pier else glass; s = 1 if floors <= max_rows else 2
    for i in range(0, floors, s): j = min(i + s - 1, floors - 1); wall(m, fr, u0 + lead, u1 - lead, z0 + fh * i + sill, z0 + fh * (i + 1) - head if s == 1 else z0 + fh * (j + 1) - head, g if s == 1 else mix(g, c, 0.3), v)
def mix(a, b, f):
    """colour a with the share f of colour b"""
    p, q = ([int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in (a, b)); return '#' + ''.join(f'{round(i + (j - i) * f):02x}' for i, j in zip(p, q))
def ribs(m, fr, u0, u1, z0, z1, n, c, glass, slot=0.7, lead=2.0, deep=0.45, panel=None, floors=0, ph=1.2, slope=0.0, sh=0.0, mitre=0.0):
    """n dark upright slots between fins. panel: colour of a plate across the slot at every storey (ph high). slope, sh: the heads of the fins lean back by slope over the top sh metres; mitre: how far the top is shorter at both ends, where another wall leans back too"""
    a0, a1 = u0 + lead, u1 - lead; cw = (a1 - a0) / n; P = fr.at; zk = z1 - sh; zg = zk + sh * min(1, deep / slope) if sh else z1; wall(m, fr, a0, a1, z0, zg, glass, -deep)
    if zg < z1: m.quad(c, P(a0, -deep, zg), P(a1, -deep, zg), P(a1, -slope, z1), P(a0, -slope, z1))  # above the slots the leaning wall is whole
    if panel and floors:
        fh = (z1 - z0) / floors
        for i in range(floors): wall(m, fr, a0, a1, z0 + fh * i, z0 + fh * i + ph, panel, -deep + 0.06)
    for a, b in [(u0, a0 + (cw - slot) / 2)] + [(a0 + cw * i - (cw - slot) / 2, a0 + cw * i + (cw - slot) / 2) for i in range(1, n)] + [(a1 - (cw - slot) / 2, u1)]:
        wall(m, fr, a, b, z0, zk, c); q = []
        if a > u0 + 0.01: m.quad(c, P(a, -deep, z0), P(a, 0, z0), P(a, 0, zk), P(a, -deep, zk)); q += [(a, 1)]
        if b < u1 - 0.01: m.quad(c, P(b, 0, z0), P(b, -deep, z0), P(b, -deep, zk), P(b, 0, zk)); q += [(b, 0)]
        if sh:
            m.quad(c, P(a, 0, zk), P(b, 0, zk), P(b - (mitre if b > u1 - 0.01 else 0), -slope, z1), P(a + (mitre if a < u0 + 0.01 else 0), -slope, z1))
            for u, left in q: t = [P(u, -deep, zk), P(u, 0, zk), P(u, -min(slope, deep), zk + sh * min(1, deep / slope))]; m.face(c, t if left else t[::-1])
def curtain(m, fr, u0, u1, z0, z1, floors, bays, glass, bar, v=0.0, spandrel=None, sph=0.9, bw=0.08, mat=GLASS):
    """a glass skin with bars standing in front of it"""
    with m.using(mat): wall(m, fr, u0, u1, z0, z1, glass, v)
    fh = (z1 - z0) / floors
    if spandrel: [wall(m, fr, u0, u1, z0 + fh * i, z0 + fh * i + sph, spandrel, v + 0.05) for i in range(floors)]
    for i in range(bays + 1): a = min(max(u0 + (u1 - u0) * i / bays, u0 + bw / 2), u1 - bw / 2); wall(m, fr, a - bw / 2, a + bw / 2, z0, z1, bar, v + 0.1)
    with m.fine():
        for i in range(1, floors): wall(m, fr, u0, u1, z0 + fh * i - bw / 2, z0 + fh * i + bw / 2, bar, v + 0.11)
def ground_floor(m, fr, u0, u1, z0, z1, bays, c, glass, plinth=None, pier=0.9, deep=0.5, sill=0.5, head=0.7, z=0.0):
    """a tall ground storey of piers and large panes, without shops"""
    relief(m, fr, u0, u1, z, z1, 1, bays, c, glass, sill, head, pier, deep, mull=1, mc='#8c9094'); wall(m, fr, u0, u1, z0, z, plinth or c)
def entrance(m, fr, u, w, z, h, glass, frame, depth=3.0, slab=None, thick=0.35, posts=2, steps_n=0, sc='#a9a49a', v=0.0):
    """Glass doors w wide around u under a flat canopy, with steps if the floor lies high"""
    wall(m, fr, u - w / 2, u + w / 2, z, z + h, glass, v + 0.06); n = max(2, round(w / 1.6))
    for i in range(n + 1): a = u - w / 2 + w * i / n; wall(m, fr, a - 0.05, a + 0.05, z, z + h, frame, v + 0.11)
    wall(m, fr, u - w / 2, u + w / 2, z + 2.4, z + 2.55, frame, v + 0.12)
    if slab:
        block(m, fr, u - w / 2 - 0.8, u + w / 2 + 0.8, z + h + 0.15, z + h + 0.15 + thick, slab, v + depth, v)
        for i in range(posts): a = u - w / 2 - 0.3 + (w + 0.6) * i / max(1, posts - 1); x, y, zz = fr.at(a, v + depth - 0.5, 0); m.cyl(slab, x, y, zz - 0.3, 0.2, z + h + 0.45, 8, cap=False)
    if steps_n:
        r = z / steps_n
        for i in range(steps_n): block(m, fr, u - w / 2 - 0.6, u + w / 2 + 0.6, r * i - (0.4 if not i else 0), r * (i + 1), sc, v + 0.9 + 0.32 * (steps_n - i), v, faces='f+lr')
def lid(m, ring, z, c, roof, h=1.1, t=0.3, holes=(), cope=None):
    """flat roof behind a parapet whose outside is the wall itself, z: top of the parapet"""
    parapet(m, ring, z - h, z, c, t, cope); m.polygon(roof, grow(ring, -t), z - h, holes)
def plant(m, ring, z, c, h=3.0, share=0.35, at=(0.5, 0.5), roof='#8b8a86', yaw=0.0):
    """a stair and lift head on the roof: a box over part of the outline's bounding box along yaw"""
    import math
    co, si = math.cos(yaw), math.sin(yaw); L = [(p[0] * co + p[1] * si, -p[0] * si + p[1] * co) for p in ring]; x0, x1, y0, y1 = min(p[0] for p in L), max(p[0] for p in L), min(p[1] for p in L), max(p[1] for p in L); s = share ** 0.5
    u, v = x0 + (x1 - x0) * at[0], y0 + (y1 - y0) * at[1]; m.box(c, u * co - v * si, u * si + v * co, z, (x1 - x0) * s, (y1 - y0) * s, h, yaw, faces='nesw+', top=roof)
