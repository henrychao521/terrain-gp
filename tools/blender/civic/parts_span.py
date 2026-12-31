"""Big smooth roofs and the long repeated walls of halls, stations and stadiums: surfaces from a function or from a pile of outlines, grilles, curtain walls, trusses."""
import math
from .core import GLASS, FACADE, block, wall

def loft(m, rings, c, closed=True):
    """walls between outlines lying above each other, corner k under corner k: [[(x, y, z), ...], ...] from the foot up, counter-clockwise. c: one colour or one per storey"""
    n = len(rings[0])
    for k, (A, B) in enumerate(zip(rings, rings[1:])):
        for i in range(n if closed else n - 1): j = (i + 1) % n; f = [A[i], A[j], B[j], B[i]]; m.face(c if isinstance(c, str) else c[k], [p for q, p in enumerate(f) if math.dist(p, f[q - 1]) > 1e-4])
def shell(m, P, U, V, c, skip=None):
    """a curved surface: P(u, v) gives the point for every pair of the lists U and V. Seen from outside u runs to the right and v up. c: a colour, or a function (u, v) of the middle of each piece"""
    G = [[P(u, v) for u in U] for v in V]
    for j in range(len(V) - 1):
        for i in range(len(U) - 1):
            u, v = (U[i] + U[i + 1]) / 2, (V[j] + V[j + 1]) / 2
            if skip and skip(u, v): continue
            f = [G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]]; f = [p for q, p in enumerate(f) if math.dist(p, f[q - 1]) > 1e-3]
            if len(f) > 2: m.face(c if isinstance(c, str) else c(u, v), f)
def frames(o, v=0.0): return [f.sub(0, None, v) for f in o]
def grille(m, fr, u0, u1, z0, z1, cols, rows, dark, bar, w=0.2, h=None, v=0.0, deep=0.35, every=0, wide=0.0, fine=False):
    """a dark strip behind a lattice of cols x rows openings; every: a pier of width "wide" after so many. Lying bars run through in one piece"""
    h = h or w; wall(m, fr, u0, u1, z0, z1, dark, v - deep)
    for i in range(1, rows): z = z0 + (z1 - z0) * i / rows; wall(m, fr, u0, u1, z - h / 2, z + h / 2, bar, v)
    for i in range(cols + 1):
        q = every and i % every == 0; u = u0 + (u1 - u0) * i / cols; k = (wide if q else w) / 2
        if fine and not q:
            with m.fine(): wall(m, fr, max(u0, u - k), min(u1, u + k), z0, z1, bar, v + 0.03)
        else: wall(m, fr, max(u0, u - k), min(u1, u + k), z0, z1, bar, v + 0.03)
def curtain(m, fr, u0, u1, z0, z1, nu, nz, glass, bar, w=0.12, v=0.0, mat=GLASS, out=0.06):
    """a glass wall with bars in front of it"""
    with m.using(mat): wall(m, fr, u0, u1, z0, z1, glass, v)
    for i in range(nu + 1 if nu else 0): u = u0 + (u1 - u0) * i / nu; wall(m, fr, max(u0, u - w / 2), min(u1, u + w / 2), z0, z1, bar, v + out)
    for i in range(1, nz): z = z0 + (z1 - z0) * i / nz; wall(m, fr, u0, u1, z - w / 2, z + w / 2, bar, v + out - 0.01)
def strut(m, a, b, r, c, n=4, r2=None):
    """a round or square bar between two points in space, ends open"""
    d = [q - p for p, q in zip(a, b)]; L = math.sqrt(sum(q * q for q in d)) or 1e-9; d = [q / L for q in d]; e = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
    x = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]]; l = math.sqrt(sum(q * q for q in x)); x = [q / l for q in x]; y = [d[1] * x[2] - d[2] * x[1], d[2] * x[0] - d[0] * x[2], d[0] * x[1] - d[1] * x[0]]; r2 = r if r2 is None else r2
    O = lambda p, k, i: tuple(p[q] + k * (x[q] * math.cos(2 * math.pi * i / n) + y[q] * math.sin(2 * math.pi * i / n)) for q in range(3))
    for i in range(n): m.quad(c, O(a, r, i), O(a, r, i + 1), O(b, r2, i + 1), O(b, r2, i))
def truss(m, a, b, h, n, r, c, seg=3):
    """a flat girder from a to b (points of the lower chord), h high, n fields: chords and one diagonal per field"""
    P = lambda t, k: tuple(p + (q - p) * t for p, q in zip(a, b))[:2] + (a[2] + (b[2] - a[2]) * t + k,); strut(m, P(0, 0), P(1, 0), r, c, seg); strut(m, P(0, h), P(1, h), r, c, seg)
    for i in range(n): strut(m, P(i / n, h if i % 2 else 0), P((i + 1) / n, 0 if i % 2 else h), r * 0.6, c, seg)
def fins(m, fr, u0, u1, z0, z1, n, w, out, c, v=0.0, fine=False):
    """n upright ribs standing out of a wall"""
    def go():
        for i in range(n): u = u0 + (u1 - u0) * (i + 0.5) / n; block(m, fr, u - w / 2, u + w / 2, z0, z1, c, v + out, v, faces='flr')
    if fine:
        with m.fine(): go()
    else: go()
