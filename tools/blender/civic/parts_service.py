"""Parts of hospitals, police and fire stations, metro entrances and churches: driveway canopies, vehicle doors, plain light boxes, window bands, metro roofs.
Same conventions as core.py: part(m, frame, u0, u1, z0, z1, **looks); nothing here reads globals or draws random numbers. Emblems, logos and lit signs are left out:
where a real building has one there is a plain box or nothing."""
import math
from .core import (FACADE, GLASS, Frame, area, arch, balustrade, band, block, ccw, grow, pierced, wall, window)

# ---------- outlines
def walls_of(ring, tol=0.15, least=0.0):
    """[(frame, (turn left, turn right)), ...]: the walls of an outline, runs of edges in one line taken together (OpenStreetMap often has a corner every few metres).
    turn as in core.band(). tol: how far a corner may stand off the line"""
    r = thin(ring, tol, least); n = len(r); cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
    out = [int(cr(r[i - 1], r[i], r[(i + 1) % n]) > 0) for i in range(n)]
    return [(Frame(r[i], r[(i + 1) % n]), (out[i], out[(i + 1) % n])) for i in range(n)]
def thin(ring, tol=0.15, least=0.0):
    """the outline without corners that lie in a straight line, and without steps shorter than least"""
    r = [tuple(p[:2]) for p in ring]; go = True
    while go and len(r) > 4:
        go = False
        for i in range(len(r)):
            a, b, c = r[i - 1], r[i], r[(i + 1) % len(r)]; L = math.dist(a, c) or 1e-9
            if abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / L < tol or least and math.dist(a, b) < least and math.dist(b, c) < 40: r.pop(i); go = True; break
    return r
def box_ring(fr, u0, u1, v0, v1): return [fr.at(u, v)[:2] for u, v in ((u0, v1), (u1, v1), (u1, v0), (u0, v0))]  # a rectangle given in a frame, counter-clockwise

# ---------- window walls
def surround(m, fr, h, w, c, v=0.07, sill=True):
    """four flat strips round an opening h = (u0, u1, z0, z1)"""
    a, b, p, q = h; wall(m, fr, a - w, a, p, q, c, v); wall(m, fr, b, b + w, p, q, c, v); wall(m, fr, a - w, b + w, q, q + w, c, v)
    if sill: wall(m, fr, a - w, b + w, p - w * 0.7, p, c, v)
def window_bands(m, fr, u0, u1, z0, z1, floors, c, glass, bar=None, sill=0.95, wh=1.75, step=1.6, deep=0.12, margin=0.0, flat=False, v=0.0, head=None):
    """Ribbon windows: a strip of glass on every floor between u0 + margin and u1 - margin. step: metres between the mullions; head: colour of a thin edge under each strip"""
    fh = (z1 - z0) / floors; a, b = u0 + margin, u1 - margin; z = z0
    if flat:
        wall(m, fr, u0, u1, z0, z1, c, v)
        for i in range(floors): wall(m, fr, a, b, z0 + fh * i + sill, z0 + fh * i + sill + wh, glass, v + 0.05)
        return
    for i in range(floors):
        p = z0 + fh * i + sill; q = min(p + wh, z0 + fh * (i + 1) - 0.1); wall(m, fr, u0, u1, z, p, c, v); z = q
        if margin: wall(m, fr, u0, a, p, q, c, v); wall(m, fr, b, u1, p, q, c, v)
        window(m, fr, a, b, p, q, glass, None, v=v - deep); P = fr.at; m.quad(c, P(a, v, p), P(b, v, p), P(b, v - deep, p), P(a, v - deep, p)); m.quad(c, P(a, v - deep, q), P(b, v - deep, q), P(b, v, q), P(a, v, q))
        if margin: m.quad(c, P(a, v, p), P(a, v - deep, p), P(a, v - deep, q), P(a, v, q)); m.quad(c, P(b, v - deep, p), P(b, v, p), P(b, v, q), P(b, v - deep, q))
        if head: wall(m, fr, a, b, p - 0.12, p, head, v + 0.05)
        if bar and step:
            with m.fine():
                n = max(1, round((b - a) / step))
                for j in range(1, n): u = a + (b - a) * j / n; wall(m, fr, u - 0.05, u + 0.05, p, q, bar, v - deep + 0.05)
    wall(m, fr, u0, u1, z, z1, c, v)
def curtain(m, fr, u0, u1, z0, z1, floors, cols, glass, bar, v=0.0, spandrel=None, mat=FACADE, w=0.09):
    """a glass wall: one pane, a rail at each floor, posts between the columns; spandrel: a darker strip at each floor"""
    with m.using(mat): wall(m, fr, u0, u1, z0, z1, glass, v)
    fh = (z1 - z0) / floors
    for i in range(floors):
        if spandrel: wall(m, fr, u0, u1, z0 + fh * i, z0 + fh * i + min(0.8, fh * 0.25), spandrel, v + 0.05)
    with m.fine():
        for i in range(floors + 1): z = min(max(z0 + fh * i, z0 + w / 2), z1 - w / 2); wall(m, fr, u0, u1, z - w / 2, z + w / 2, bar, v + 0.08)
        for j in range(cols + 1): u = min(max(u0 + (u1 - u0) * j / cols, u0 + w / 2), u1 - w / 2); wall(m, fr, u - w / 2, u + w / 2, z0, z1, bar, v + 0.10)

# ---------- things at street level
def drop_off(m, fr, u0, u1, z0, z, depth, c, thick=0.7, posts=2, r=0.32, pc=None, under=None, v=0.0, front=None):
    """a canopy cars drive under: flat slab from the wall out to depth, its underside at z, round posts near the outer edge"""
    block(m, fr, u0, u1, z, z + thick, c, v + depth, v, faces='flr+'); P = fr.at; m.quad(under or c, P(u0, v, z), P(u1, v, z), P(u1, v + depth, z), P(u0, v + depth, z))
    if front: wall(m, fr, u0 + 0.05, u1 - 0.05, z + thick * 0.25, z + thick * 0.75, front, v + depth + 0.05)
    for i in range(posts): u = u0 + 1.2 + (u1 - u0 - 2.4) * (i / (posts - 1) if posts > 1 else 0.5); x, y, zz = fr.at(u, v + depth - 0.9, 0); m.cyl(pc or c, x, y, zz + z0, r, z - z0, 8, cap=False)
def vehicle_door(m, fr, u0, u1, z0, z1, c, frame='#d8d8d4', v=-0.35, ribs=4, light=True):
    """a closed roller door set back in its opening (call it for the opening of a pierced wall): slats as fine lines, a strip of small panes"""
    wall(m, fr, u0, u1, z0, z1, c, v)
    if light: a = z0 + (z1 - z0) * 0.62; wall(m, fr, u0 + 0.25, u1 - 0.25, a, a + 0.42, '#38424a', v + 0.05)
    with m.fine():
        for i in range(1, ribs): z = z0 + (z1 - z0) * i / ribs; wall(m, fr, u0, u1, z - 0.03, z + 0.03, frame, v + 0.05)
def light_box(m, fr, u, z, w, h, c='#2f3a46', v0=0.05, d=0.18, edge='#c8ccd0'):
    """the box of a lit sign without anything on it"""
    block(m, fr, u - w / 2, u + w / 2, z, z + h, c, v0 + d, v0 - 0.05, faces='flr+-'); wall(m, fr, u - w / 2 + 0.05, u + w / 2 - 0.05, z + 0.05, z + 0.12, edge, v0 + d + 0.03)
def glass_door(m, fr, u0, u1, z0, z1, glass='#3b464c', bar='#c9ccca', stripe=None, leaves=4, v=-0.3):
    """glass doors; stripe: a coloured band at hand height"""
    wall(m, fr, u0, u1, z0, z1, glass, v)
    if stripe: wall(m, fr, u0, u1, z0 + 0.95, z0 + 1.2, stripe, v + 0.05)
    with m.fine():
        for i in range(leaves + 1): u = min(max(u0 + (u1 - u0) * i / leaves, u0 + 0.05), u1 - 0.05); wall(m, fr, u - 0.05, u + 0.05, z0, z1, bar, v + 0.08)
        if z1 - z0 > 2.7: wall(m, fr, u0, u1, z0 + 2.3, z0 + 2.4, bar, v + 0.08)

# ---------- buildings made of several masses
def masses(M, step=1.0, off=0.5):
    """Walls of a building given as parts M = [(ring, height, foot), ...] that touch or stand in each other: for every part the pieces of its walls that can be seen,
    [(part number, frame of the piece, z from, z to, (turn, turn)), ...]. Where another part stands against a wall, the wall starts at that part's roof."""
    def inside(x, y, r):
        c = False
        for (x1, y1), (x2, y2) in zip(r[-1:] + r[:-1], r):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
        return c
    R = [[tuple(p[:2]) for p in ccw(r)] for r, *_ in M]; B = [(min(p[0] for p in r), max(p[0] for p in r), min(p[1] for p in r), max(p[1] for p in r)) for r in R]; out = []
    for i, (_, h, foot) in enumerate(M):
        for f, turn in walls_of(R[i], 0.12):
            n = max(1, round(f.L / step)); lo = []
            for j in range(n):
                x, y, _ = f.at(f.L * (j + 0.5) / n, off); lo.append(max([foot] + [M[q][1] for q in range(len(M)) if q != i and M[q][2] <= foot + 0.5 and B[q][0] < x < B[q][1] and B[q][2] < y < B[q][3] and inside(x, y, R[q])]))
            j = 0
            while j < n:
                e = j
                while e + 1 < n and abs(lo[e + 1] - lo[j]) < 0.05: e += 1
                if lo[j] < h - 0.05: out.append((i, f.sub(f.L * j / n, f.L * (e + 1) / n), lo[j], h, (turn[0] if j == 0 else 0, turn[1] if e == n - 1 else 0)))
                j = e + 1
    return out

# ---------- fronts given as a list in the data file (kit_station.py, kit_hospital.py)
def dress(k, f, z0, z1, wall_c, items, near=True):
    """One front from a list of what is seen on it. Every item: [kind, u0, u1, z0, z1, ...], u in metres from the left as seen from outside (below 0: from the right end).
    win cols rows w h glass frame [out] | hole depth back | box colour out | flat colour | rows n height colour out | cols n width colour out | curtain floors cols glass bar
    door | garage colour | arch colour (z1: top of the arch) | text string height colour down. The far mesh takes one strip for a row of windows and leaves out what is small."""
    m = k.near if near else k.far; C = lambda c: c if c[0] == '#' else k.v('colours.' + c); U = lambda u: u + f.L if u < 0 else u; I = [(q[0], U(q[1]), f.L if q[2] == 0 else U(q[2]), *q[3:]) for q in items]; holes = [q[1:5] for q in I if q[0] == 'hole']
    if near and holes: pierced(m, f, 0, f.L, z0, z1, [(a, b, max(c, z0), d) for a, b, c, d in holes], C(wall_c), deep=0.0)
    else: wall(m, f, 0, f.L, z0, z1, C(wall_c))
    for kind, a, b, lo, hi, *q in I:
        if not near and (b - a) * (hi - lo) < 4 and kind != 'text': continue
        if kind == 'win':
            nu, nz, w, h, glass, frame, *v = q; v = v[0] if v else 0.0; du, dz = (b - a) / nu, (hi - lo) / nz
            for j in range(nz):
                z = lo + dz * (j + 0.5) - h / 2
                if not near:
                    if nz <= 3 or j % 2 == 0: wall(m, f, a + du / 2 - w / 2, b - du / 2 + w / 2, z, z + h * (1 if nz <= 3 else 1.3), C(glass), v + 0.08)
                    continue
                for i in range(nu):
                    u = a + du * (i + 0.5) - w / 2; wall(m, f, u, u + w, z, z + h, C(frame), v + 0.05); n = 2 if w > 1.3 else 1
                    for s in range(n): wall(m, f, u + w * s / n + 0.07, u + w * (s + 1) / n - 0.05, z + 0.07, z + h - 0.07, C(glass), v + 0.09)
        elif kind == 'hole':
            d, back = q
            if not near: wall(m, f, a, b, lo, hi, C(back), 0.06); continue
            P, w_ = f.at, C(wall_c); lo = max(lo, z0); wall(m, f, a, b, lo, hi, C(back), -d); m.quad(w_, P(a, 0, lo), P(a, -d, lo), P(a, -d, hi), P(a, 0, hi)); m.quad(w_, P(b, -d, lo), P(b, 0, lo), P(b, 0, hi), P(b, -d, hi)); m.quad('#8a8884', P(a, -d, hi), P(b, -d, hi), P(b, 0, hi), P(a, 0, hi))
            if d > 1: m.quad('#77756f', P(a, 0, 0.06), P(b, 0, 0.06), P(b, -d, 0.06), P(a, -d, 0.06))
        elif kind == 'box': block(m, f, a, b, lo, hi, C(q[0]), q[1], faces='flr+-' if near else 'f+')
        elif kind == 'flat': wall(m, f, a, b, lo, hi, C(q[0]), q[1] if len(q) > 1 else 0.05)
        elif kind == 'rows':
            n, h, c, out = q
            for j in range(n):
                z = lo + (hi - lo) * (j + 0.5) / n
                if near and h < 0.2:
                    with m.fine(): block(m, f, a, b, z - h / 2, z + h / 2, C(c), out, faces='f+-')  # joints: not on phones
                elif near: block(m, f, a, b, z - h / 2, z + h / 2, C(c), out, faces='flr+-' if out > 0.25 else 'f+-')
                elif h > 0.4 and (n <= 3 or j % 2 == 0): wall(m, f, a, b, z - h / 2, z + h / 2, C(c), 0.1)
        elif kind == 'cols':
            n, w, c, out = q
            for i in range(n) if near else (): u = a + (b - a) * (i + 0.5) / n; block(m, f, u - w / 2, u + w / 2, lo, hi, C(c), out, faces='flr')
        elif kind == 'curtain':
            if near: curtain(m, f, a, b, lo, hi, q[0], q[1], C(q[2]), C(q[3]), 0.06)
            else: wall(m, f, a, b, lo, hi, C(q[2]), 0.06); q[0] > 2 and [wall(m, f, a, b, z, z + 0.5, C(q[3]), 0.12) for z in (lo + (hi - lo) / 3, lo + (hi - lo) * 2 / 3)]
        elif not near: kind in ('garage', 'door', 'arch') and wall(m, f, a, b, max(lo, 0.0), hi, C(q[0]) if q and kind != 'door' else '#3b464c', 0.1)
        elif kind == 'door': glass_door(m, f, a, b, lo, hi, v=q[0] if q else 0.06)
        elif kind == 'garage': vehicle_door(m, f, a, b, lo, hi, C(q[0]), v=q[1] if len(q) > 1 else 0.06)
        elif kind == 'arch': r = (b - a) / 2; rise = min(r, hi - lo - 0.3); m.face(C(q[0]), [f.at(a, 0.06, lo), f.at(b, 0.06, lo)] + [f.at((a + b) / 2 + r * math.cos(t), 0.06, hi - rise + rise * math.sin(t)) for t in (math.pi * i / 10 for i in range(11))])
        elif kind == 'text': k.text(q[0], f, (a + b) / 2, hi if len(q) > 3 and q[3] else lo, q[1], c=C(q[2]), v=0.08, down=bool(len(q) > 3 and q[3]))
def service_block(k, rec):
    """A whole building from its record: masses, the fronts of the list 'fronts' as dress() draws them, plain window rows on the other walls (as the far mesh has them, SPEC 8), flat roofs with a rim."""
    m, far = k.near, k.far; z0 = k.foot; M = [([tuple(p) for p in q['ring']], q['h']['v'], q.get('foot', 0)) for q in rec['masses']]; F = []
    for q in rec['fronts']: (a, b), z = q['line'], q['z']['v']; F.append((Frame(a, b), z0 if z[0] <= 0 else z[0], z[1], q.get('c', 'wall'), q['items']['v']))
    small = rec.get('group') == 'small'  # 60 far triangles: the street front only
    P = k.v('plain')  # the other walls: storey, width and height of the windows, metres from window to window, colour of the wall
    def on(f, lo, hi):
        x, y, _ = f.at(f.L / 2)
        for g, a, b, *_ in F:
            u, v = g.uv(x, y)[:2]
            if abs(v) < 0.45 and -0.3 < u < g.L + 0.3 and f.n[0] * g.n[0] + f.n[1] * g.n[1] > 0.95 and lo > a - 0.6 and hi < b + 0.6: return True
    for g in (m, far):
        for f, a, b, c, items in F: dress(k, f, a, b, c, items, g is m)
        near = g is m; T = 0.12 if near else 1.4 if len(M) > 7 else 1.0  # the far mesh gets simpler rings, not walls left out: a missing one is a black slit
        for i, f, a, b, t in masses([(thin(ccw(r), T), h, z) for r, h, z in M]):
            a = z0 if a <= 0 else a
            if on(f, a, b): continue
            wall(g, f, 0, f.L, a, b, k.v('colours.' + P['c'])); n = int((b - max(a, 0) + 0.3) / P['storey']); nu = int((f.L - 0.8) / P['step'])
            if f.L < 3.4 or n < 1 or nu < 1: continue
            if P.get('line') and g is m: [wall(m, f, 0, f.L, max(a, 0) + P['storey'] * j + 0.62, max(a, 0) + P['storey'] * j + 0.8, k.v('colours.' + P['line']), 0.05) for j in range(n)]
            for j in range(n):
                if g is far and (small or f.L < (9 if len(M) < 8 else 16) or j % (1 if n < 4 else 2 if len(M) < 8 else 5)): continue
                z = max(a, 0) + P['storey'] * j + 1.0
                if g is far or P.get('strip'): wall(g, f, 1.0, f.L - 1.0, z, z + P['h'], k.v('colours.glass'), 0.06 if g is m else 0.1)
                else: [wall(m, f, f.L * (i + 0.5) / nu - P['w'] / 2, f.L * (i + 0.5) / nu + P['w'] / 2, z, z + P['h'], k.v('colours.glass'), 0.06) for i in range(nu)]
        for r, h, foot in M:
            r = thin(ccw(r), T); rim = 0.6 if g is m and h > 5 else 0.0; g.polygon(k.v('colours.roof'), r, h - rim)
            if rim:  # inside and top of the parapet; not on the wall itself, both sides are drawn and the two would flicker
                I = grow(r, -0.25); c = k.v('colours.' + P['c'])
                for p, q, s, t in zip(r, r[1:] + r[:1], I, I[1:] + I[:1]): m.quad(c, (*t, h - rim), (*s, h - rim), (*s, h), (*t, h)); m.quad(c, (*p, h), (*q, h), (*t, h), (*s, h))
    for x, y, z, h, w in k.v('masts', []):  # lattice masts and aerials: four thin legs, a few rungs
        if w < 0.3: m.cyl('#a9adaf', x, y, z, 0.05, h, 4, cap=False); continue
        for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)): m.box('#a9adaf', x + s * w / 2, y + t * w / 2, z, 0.09, 0.09, h, faces='nesw')
        for j in range(1, int(h / 2.2) + 1): m.box('#a9adaf', x, y, z + 2.2 * j - 0.1, w, 0.07, 0.07, faces='ns+'); m.box('#a9adaf', x, y, z + 2.2 * j - 0.1, 0.07, w, 0.07, faces='ew+')
