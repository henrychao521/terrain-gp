"""What every institution model is made of: records, frames, meshes, and the plain parts several packages need. Pure Python (no Blender),
so tools/test/civic_check.py measures the same geometry that tools/blender/build_civic.py exports.

Coordinates of a Mesh: x east, y north (metres, the frame of data/taipei.json), z metres ABOVE THE INSTITUTION'S OWN GROUND (Kit.z0).
A Frame is one wall seen from outside: u runs left to right along it, v points out of the wall, z up. Every part is written in a frame:
part(m, frame, u0, u1, z0, z1, **what it looks like). No part reads globals or draws random numbers; what must vary takes Kit.pick(), a hash
of the institution's id. Corners of a face go counter-clockwise as seen from outside (the ambient occlusion looks out from that side).
"""
import base64, contextlib, hashlib, json, math, os

REPO = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
TILE = 700.0
HOW = ('measured', 'stated', 'photo', 'estimate', 'default')
FACADE, GLASS, TEXT = 'facade_civic', 'civic_glass', 'civic_text'  # game.js gives each its material by name; besides these only tile_* (models/taipei/tex)
MATS = (FACADE, GLASS, TEXT, 'tile_blue', 'tile_gold', 'tile_green', 'tile_orange', 'tile_slate')

# ---------- plane geometry
def area(r): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1])) / 2
def ccw(r): r = [tuple(p[:2]) for p in r]; r = r[:-1] if len(r) > 3 and math.dist(r[0], r[-1]) < 1e-6 else r; return r if area(r) > 0 else r[::-1]
def centre(r):
    a = area(r) or 1e-9; q = list(zip(r, r[1:] + r[:1])); x0, y0 = r[0]  # from the first corner: the coordinates are thousands of metres
    f = lambda i: sum((p[i] + n[i] - 2 * (x0, y0)[i]) * ((p[0] - x0) * (n[1] - y0) - (n[0] - x0) * (p[1] - y0)) for p, n in q) / (6 * a); return (x0 + f(0), y0 + f(1))
def pip(x, y, r):
    c = False
    for (x1, y1), (x2, y2) in zip(r[-1:] + r[:-1], r):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c
def seg_dist(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; f = min(1, max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1))); return math.hypot(x - a[0] - dx * f, y - a[1] - dy * f)
def grow(ring, d):
    """the ring with every edge moved outwards by d (inwards when negative), mitred corners"""
    n = len(ring); out = []
    for i in range(n):
        p, q, r = ring[i - 1], ring[i], ring[(i + 1) % n]; l0 = math.dist(p, q) or 1e-9; l1 = math.dist(q, r) or 1e-9
        n0 = ((q[1] - p[1]) / l0, -(q[0] - p[0]) / l0); n1 = ((r[1] - q[1]) / l1, -(r[0] - q[0]) / l1); k = 1 + n0[0] * n1[0] + n0[1] * n1[1]
        k = max(k, 0.35); out.append((q[0] + (n0[0] + n1[0]) / k * d, q[1] + (n0[1] + n1[1]) / k * d))  # a very sharp corner is cut short
    return out
def tess(ring, holes=()):
    """triangles (corner triples) of a flat polygon with holes: ear clipping, holes joined by a bridge. 2D points, any order"""
    P = ccw(ring)
    for h in sorted((ccw(h)[::-1] for h in holes), key=lambda h: -max(p[0] for p in h)):
        k = max(range(len(h)), key=lambda i: h[i][0]); q = h[k]; edges = list(zip(P, P[1:] + P[:1])) + [e for g in holes for e in zip(g, list(g[1:]) + list(g[:1]))]
        def free(p):  # the bridge crosses no edge
            d = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            return not any(d(p, q, a[:2]) * d(p, q, b[:2]) < -1e-12 and d(a, b, p) * d(a, b, q) < -1e-12 for a, b in edges)
        j = min((i for i in range(len(P)) if free(P[i])), key=lambda i: math.dist(P[i], q)); P = P[:j + 1] + h[k:] + h[:k + 1] + P[j:]
    out = []; P = list(P); guard = 0
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(P) > 3 and guard < 20000:
        best = None
        for i in range(len(P)):
            guard += 1; a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]; k = cr(a, b, c)
            if abs(k) < 1e-9: best = (9e9, i, False); break
            if k < 0 or any(p not in (a, b, c) and cr(a, b, p) >= -1e-9 and cr(b, c, p) >= -1e-9 and cr(c, a, p) >= -1e-9 for p in P): continue
            s = min(math.dist(a, b), math.dist(b, c), math.dist(c, a)) / max(math.dist(a, b), math.dist(b, c), math.dist(c, a))
            if best is None or s > best[0]: best = (s, i, True)
        if best is None: best = (0, 1, True)  # a folded outline: go on rather than hang
        if best[2]: out.append((P[best[1] - 1], P[best[1]], P[(best[1] + 1) % len(P)]))
        P.pop(best[1])
    if len(P) == 3: out.append(tuple(P))
    return out

# ---------- the ground: the same terrain model the game and build_tile.py use
class Ground:
    def __init__(s, path=None):
        T = json.load(open(path or os.path.join(REPO, 'data/taipei.json'))); s.z, s.nx, s.ny, s.d, s.zo = base64.b64decode(T['z']), T['nx'], T['ny'], T['d'], T.get('zo', 0); s.y0 = T.get('y0', 0); s.sx, s.sy = s.nx * s.d, s.y0 + s.ny * s.d  # east and north edge; the rows of the grid begin at y0, the south edge (-1400 since the south of 永和 was added). The middle of the world stays half way between 0 and the north edge
    def _c(s, i, j): o = 2 * (j * s.nx + i); v = s.z[o] | s.z[o + 1] << 8; return v / 100 + s.zo if s.zo else (v - 65536 if v > 32767 else v) / 100
    def __call__(s, x, y):
        fi = min(max(x / s.d - 0.5, 0), s.nx - 1.001); fj = min(max((y - s.y0) / s.d - 0.5, 0), s.ny - 1.001); i, j = int(fi), int(fj); a, b = fi - i, fj - j
        return s._c(i, j) * (1 - a) * (1 - b) + s._c(i + 1, j) * a * (1 - b) + s._c(i, j + 1) * (1 - a) * b + s._c(i + 1, j + 1) * a * b

# ---------- one wall
class Frame:
    """The wall from a to b, a on the left as seen from outside (the order of a counter-clockwise outline). at(u, v, z) -> point."""
    def __init__(s, a, b, z=0.0):
        s.a, s.L = (a[0], a[1]), math.dist(a[:2], b[:2]) or 1e-9; s.d = ((b[0] - a[0]) / s.L, (b[1] - a[1]) / s.L); s.n = (s.d[1], -s.d[0]); s.z = z
    def at(s, u, v=0.0, z=0.0): return (s.a[0] + s.d[0] * u + s.n[0] * v, s.a[1] + s.d[1] * u + s.n[1] * v, s.z + z)
    def uv(s, x, y): dx, dy = x - s.a[0], y - s.a[1]; return dx * s.d[0] + dy * s.d[1], dx * s.n[0] + dy * s.n[1]
    def sub(s, u0, u1=None, v=0.0, z=0.0): u1 = s.L if u1 is None else u1; f = Frame(s.at(u0, v), s.at(u1, v), s.z + z); return f  # a piece of the wall, moved out by v and up by z
    def side(s, u, v0, v1):
        """a wall square to this one at u, between v0 and v1 (v0 < v1): u > middle looks to the right, else to the left"""
        return Frame(s.at(u, v1), s.at(u, v0), s.z) if u > s.L / 2 else Frame(s.at(u, v0), s.at(u, v1), s.z)
    @property
    def yaw(s): return math.atan2(s.d[1], s.d[0])

# ---------- a mesh
class Mesh:
    def __init__(s): s.f = []; s.lite = 1; s.mat = FACADE
    @contextlib.contextmanager
    def fine(s):  # everything inside the "with" is left out on phones (window bars, thin rails, white lines)
        k, s.lite = s.lite, 0
        try: yield s
        finally: s.lite = k
    @contextlib.contextmanager
    def using(s, mat):  # another material: core.GLASS, 'tile_blue', ...
        assert mat in MATS, f'unknown material {mat}'; k, s.mat = s.mat, mat
        try: yield s
        finally: s.mat = k
    def face(s, c, pts, uv=None):
        """A flat polygon, corners counter-clockwise from outside; c '#rrggbb'. Not convex: use polygon()."""
        assert len(c) == 7 and c[0] == '#', f'colour {c!r}'; s.f.append((c, [tuple(map(float, p)) for p in pts], uv, s.mat, s.lite))
    def quad(s, c, a, b, c_, d, uv=None): s.face(c, [a, b, c_, d], uv)
    def polygon(s, c, ring, z, holes=(), up=True):
        """a level face over any outline, holes included"""
        if not holes and len(ring) <= 4: q = [(*p, z) for p in ccw(ring)]; s.face(c, q if up else q[::-1]); return
        for t in tess(list(ring), [list(h) for h in holes]): q = [(p[0], p[1], z) for p in (t if area(list(t)) > 0 else t[::-1])]; s.face(c, q if up else q[::-1])
    def box(s, c, x, y, z, sx, sy, sz, yaw=0.0, faces='nesw+-', top=None):
        """centre x, y, foot z. faces: s e n w (before the turn), + top, - underside"""
        co, si = math.cos(yaw), math.sin(yaw); P = lambda a, b, h: (x + a * co - b * si, y + a * si + b * co, z + h); hx, hy = sx / 2, sy / 2
        v = [P(-hx, -hy, 0), P(hx, -hy, 0), P(hx, hy, 0), P(-hx, hy, 0), P(-hx, -hy, sz), P(hx, -hy, sz), P(hx, hy, sz), P(-hx, hy, sz)]
        for k, q in zip('senw+-', ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0))):
            if k in faces: s.face(top or c if k == '+' else c, [v[i] for i in q])
    def cyl(s, c, x, y, z, r, h, seg=10, r2=None, cap=True, a0=0.0, a1=2 * math.pi):
        r2 = r if r2 is None else r2; s.lathe(c, x, y, [(r, z), (r2, z + h)], seg, a0, a1)
        if cap and r2 > 0.01: s.face(c, [(x + r2 * math.cos(a0 + (a1 - a0) * i / seg), y + r2 * math.sin(a0 + (a1 - a0) * i / seg), z + h) for i in range(seg + (a1 - a0 < 6.28))])
    def lathe(s, c, x, y, profile, seg=16, a0=0.0, a1=2 * math.pi, turn=0.0):
        """a surface of revolution (domes, round porches, columns): profile [(radius, z), ...] from the foot up; c one colour or one per step"""
        A = [turn + a0 + (a1 - a0) * i / seg for i in range(seg + 1)]
        for k, ((r0, z0), (r1, z1)) in enumerate(zip(profile, profile[1:])):
            col = c if isinstance(c, str) else c[k]
            for p, q in zip(A, A[1:]):
                f = [(x + r0 * math.cos(p), y + r0 * math.sin(p), z0), (x + r0 * math.cos(q), y + r0 * math.sin(q), z0), (x + r1 * math.cos(q), y + r1 * math.sin(q), z1), (x + r1 * math.cos(p), y + r1 * math.sin(p), z1)]
                s.face(col, f[:3] if r1 < 1e-6 else f[1:] if r0 < 1e-6 else f)
    def prism(s, c, ring, z0, z1, holes=(), top=None, walls=True, under=None):
        """any outline pulled up from z0 to z1; top None: no lid"""
        if walls:
            for r in [ccw(ring)] + [ccw(h)[::-1] for h in holes]:
                for a, b in zip(r, r[1:] + r[:1]): s.quad(c, (*a, z0), (*b, z0), (*b, z1), (*a, z1))
        if top: s.polygon(top, ring, z1, holes)
        if under: s.polygon(under, ring, z0, holes, up=False)
    # what the tests and the exporter read
    def tris(s, lite=False): return sum(len(f[1]) - 2 for f in s.f if f[4] or not lite)
    def bounds(s):
        p = [q for f in s.f for q in f[1]]; return [min(q[i] for q in p) for i in range(3)] + [max(q[i] for q in p) for i in range(3)] if p else None

# ---------- one institution
def shared(A, B):
    """what two flat convex shapes have in common"""
    B = B if area(B) > 0 else B[::-1]
    for (x1, y1), (x2, y2) in zip(B, B[1:] + B[:1]):
        src, A = A, []; f = lambda p: (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1)
        for p, q in zip(src, src[1:] + src[:1]):
            a, b = f(p), f(q)
            if a >= 0: A.append(p)
            if (a >= 0) != (b >= 0): t = a / (a - b); A.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        if len(A) < 3: return []
    return A
def planes(m, least=0.12, tol=0.012):
    """pairs of faces that lie in one plane, whichever way it leans, and share more than `least` m2 of it: [(area, i, j, back to back?, is the smaller wholly on the other?)], the largest first.
    Measured where they overlap, so walls that differ by half a degree count as well"""
    import numpy as np
    F = m.f; I, N, P3, A = [], [], [], []
    for i, f in enumerate(F):
        P = np.array(f[1], float) - np.array(F[0][1][0]); n = np.cross(P[1:-1] - P[0], P[2:] - P[0]).sum(0); L = float(np.sqrt((n * n).sum()))
        if L >= 2 * least and f[3] != TEXT: I.append(i); N.append(n / L); P3.append(P); A.append(L / 2)
    if not I: return []
    N = np.array(N); lo, hi, mid = np.array([p.min(0) for p in P3]) - 0.03, np.array([p.max(0) for p in P3]) + 0.03, np.array([p.mean(0) for p in P3]); out = []
    for x in range(len(I) - 1):
        n = N[x]; r = slice(x + 1, None); near = np.all((lo[x] < hi[r]) & (hi[x] > lo[r]), axis=1); near &= np.abs((N[r] * n).sum(1)) > 0.99993; near &= np.abs(((mid[r] - mid[x]) * n).sum(1)) < 0.35  # 0.7 degrees
        if not near.any(): continue
        u = np.cross(n, (1.0, 0, 0) if abs(n[0]) < 0.6 else (0, 1.0, 0)); u /= np.sqrt((u * u).sum()); v = np.cross(n, u); flat = lambda P: [(float((p * u).sum()), float((p * v).sum())) for p in P]; a = flat(P3[x]); base = n * float((P3[x][0] * n).sum())
        for y in np.nonzero(near)[0] + x + 1:
            b = flat(P3[y]); q = shared(a, b)
            if len(q) < 3: continue
            s = abs(area(q)); w = min(max(p[k] for p in q) - min(p[k] for p in q) for k in (0, 1))
            if s < least or w < 0.05 or sum(abs(float(((u * p[0] + v * p[1] + base - P3[y][0]) * N[y]).sum())) for p in q) / len(q) > tol: continue
            out.append((s, I[x], I[y], float((n * N[y]).sum()) < 0, s > 0.998 * min(A[x], A[y])))
    return sorted(out, key=lambda q: (-q[0], q[1], q[2]))
def settle(m, gap=0.04, rounds=6):
    """Two faces in one plane flicker, also back to back: both sides are drawn. The kits put blocks beside and into each other, so it happens anywhere. A face that lies wholly on a larger one
    of the same colour goes; otherwise the two are set `gap` apart, where what carries windows or lines (faces up to 15 cm in front of it) stays if it can. What is moved may meet
    something else there: so several rounds, each face once in a round. -> faces moved or left out"""
    import numpy as np
    total = 0
    for turn in range(rounds):
        L = planes(m)
        if not L: break
        F = m.f; size, norm = {}, {}
        for i in {k for q in L for k in q[1:3]}: P = np.array(F[i][1], float); n = np.cross(P[1:-1] - P[0], P[2:] - P[0]).sum(0); l = float(np.sqrt((n * n).sum())); size[i], norm[i] = l / 2, n / l
        box = [([min(p[k] for p in f[1]) for k in range(3)], [max(p[k] for p in f[1]) for k in range(3)]) for f in F]; lo, hi = np.array([b[0] for b in box]), np.array([b[1] for b in box]); mid = (lo + hi) / 2; seen = {}
        def carries(i):
            if i not in seen:
                n = norm[i]; d = ((mid - np.array(F[i][1][0])) * n).sum(1); c = np.nonzero((d > 0.015) & (d < 0.15) & np.all((lo < hi[i] + 0.16) & (hi > lo[i] - 0.16), axis=1))[0]; seen[i] = False
                for j in c:  # the same way round and in front of it, not a jamb that stands out of it
                    if j != i and max(abs(float(((np.array(p) - np.array(F[i][1][0])) * n).sum()) - float(d[j])) for p in F[j][1]) < 0.02: seen[i] = True; break
            return seen[i]
        move, gone = {}, set(); g = gap * (1 + 0.35 * turn)  # a little further each round, or two would chase each other
        for s, i, j, back, on in L:
            if i in gone or j in gone or i in move or j in move: continue  # it has changed its place: seen again in the next round
            a, b = sorted((i, j), key=lambda k: (size[k], k))
            if not back and on and F[i][0] == F[j][0] and F[i][3] == F[j][3] and F[b][4] >= F[a][4]: gone.add(a); continue
            if back: load, _, k = min((carries(k), size[k], k) for k in (i, j)); move[k] = g * (0.4 if load else 1)
            elif not carries(a): move[a] = g
            else: move[b] = -g
        for i, d in move.items(): f = F[i]; n = norm[i]; F[i] = (f[0], [tuple(float(v + n[k] * d) for k, v in enumerate(p)) for p in f[1]], *f[2:])
        m.f = [f for i, f in enumerate(F) if i not in gone]; total += len(move) + len(gone)
    return total

class Outline(list):
    """The main outline, counter-clockwise [(x, y), ...]; .holes its courtyards, .parts {osm id: Outline} of everything else in the record."""
    def __init__(s, ring, holes=(), info=None): super().__init__(ccw(ring) if ring else []); s.holes = [ccw(h) for h in holes]; s.parts = {}; s.info = info or {}
    @property
    def c(s): return centre(s)
    @classmethod
    def of(cls, rec):
        o = cls(rec.get('ring') or [], rec.get('holes') or [])
        for p in rec.get('parts') or []: o.parts[p['id']] = cls(p['ring'], p.get('holes') or [], p)
        return o
def val(rec, path, *default):
    """The value at 'eave' or 'colours.brick' of a record: {"v": ..., "how": ..., "src": ...} -> v. Without a default a missing value is an error."""
    q = rec
    for k in path.split('.'):
        if not isinstance(q, dict) or k not in q or q[k] is None:
            if default: return default[0]
            raise KeyError(f"{rec.get('slug')}: no {path}")
        q = q[k]
    return q['v'] if isinstance(q, dict) and 'v' in q else q
class Kit:
    """k in build(k, rec, o): k.near and k.far are the two meshes, k.edge(i) the frame of edge i of the main outline."""
    def __init__(s, rec, o, ground, glyphs=None):
        s.rec, s.o, s._g, s.glyphs = rec, o, ground, glyphs; s.near, s.far, s.solids = Mesh(), Mesh(), []
        r = list(o) or [p for q in o.parts.values() for p in q] or [tuple(rec['at'])]; g = sorted(ground(*p) for p in r); s.z0 = g[len(g) // 2]; s.foot = g[0] - s.z0 - 0.3  # the ground's middle height along the outline; walls start at foot
    def v(s, path, *default): return val(s.rec, path, *default)
    def ground(s, x, y): return s._g(x, y) - s.z0  # height of the terrain there, seen from the institution's own zero
    def edge(s, i, ring=None): r = s.o if ring is None else ring; return Frame(r[i % len(r)], r[(i + 1) % len(r)])
    def edges(s, ring=None): r = s.o if ring is None else ring; return [s.edge(i, r) for i in range(len(r))]
    def pick(s, choices, salt=''): h = int(hashlib.md5(f"{s.rec['id']}|{salt}".encode()).hexdigest()[:8], 16); return choices[h % len(choices)] if isinstance(choices, (list, tuple)) else h % choices
    def solid(s, ring, h): s.solids.append((h, [tuple(p[:2]) for p in ring]))  # something a car runs into that the outline does not say (gate posts, a wall)
    def text(s, t, fr, u, z, h, c='#c9a84e', v=0.06, gap=0.12, down=False):
        """A name in raised letters, its middle at u, its foot (down: its top) at z, letters h metres high. Only names listed in the record's "text"."""
        if t not in [q['v'] for q in s.rec.get('text') or []]: raise ValueError(f"{s.rec['slug']}: {t} is not in the record's text list")
        if not s.glyphs: return
        n = len(t); w = h * (1 + gap); q = s.near
        for i, ch in enumerate(t):
            if ch == ' ': continue
            a, b, e, f = s.glyphs[ch]; uu, zz = (u - h / 2, z - h - i * w) if down else (u - (n * w - h * gap) / 2 + i * w, z)
            with q.using(TEXT): q.quad(c, fr.at(uu, v, zz), fr.at(uu + h, v, zz), fr.at(uu + h, v, zz + h), fr.at(uu, v, zz + h), [(a, b), (e, b), (e, f), (a, f)])

# ---------- parts: walls and openings
def wall(m, fr, u0, u1, z0, z1, c, v=0.0): m.quad(c, fr.at(u0, v, z0), fr.at(u1, v, z0), fr.at(u1, v, z1), fr.at(u0, v, z1))
def block(m, fr, u0, u1, z0, z1, c, v1, v0=0.0, top=None, faces='flr+-'):
    """a body standing out of the wall from v0 to v1. faces: f front, l r ends, + top, - underside, b back"""
    P = fr.at
    if 'f' in faces: m.quad(c, P(u0, v1, z0), P(u1, v1, z0), P(u1, v1, z1), P(u0, v1, z1))
    if 'l' in faces: m.quad(c, P(u0, v0, z0), P(u0, v1, z0), P(u0, v1, z1), P(u0, v0, z1))
    if 'r' in faces: m.quad(c, P(u1, v1, z0), P(u1, v0, z0), P(u1, v0, z1), P(u1, v1, z1))
    if '+' in faces: m.quad(top or c, P(u0, v1, z1), P(u1, v1, z1), P(u1, v0, z1), P(u0, v0, z1))
    if '-' in faces: m.quad(c, P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0))
    if 'b' in faces: m.quad(c, P(u1, v0, z0), P(u0, v0, z0), P(u0, v0, z1), P(u1, v0, z1))
def pierced(m, fr, u0, u1, z0, z1, holes, c, v=0.0, deep=0.25, jamb=None):
    """a wall with square openings [(u0, u1, z0, z1), ...] (none overlapping) and their reveals, deep metres into the wall"""
    def cut(lo, hi, side, H):  # pieces of the wall in strips along one axis, cut where the openings are; side 0: the strips stand upright
        cs = sorted({lo, hi, *(q for h in H for q in h[2 * side:2 * side + 2] if lo < q < hi)}); out = []; o0, o1 = ((z0, z1), (u0, u1))[side]
        for a, b in zip(cs, cs[1:]):
            p = o0
            for h in sorted((h[2 - 2 * side], h[3 - 2 * side]) for h in H if h[2 * side] < b - 1e-6 and h[2 * side + 1] > a + 1e-6):
                if h[0] - p > 1e-3: out.append((a, b, p, h[0]))
                p = max(p, h[1])
            if o1 - p > 1e-3: out.append((a, b, p, o1))
        return out
    up, flat = cut(u0, u1, 0, holes), cut(z0, z1, 1, holes)  # upright strips keep the shade of an inner corner beside that corner; lying ones carry it along the whole wall, so they are taken only where they save much
    for a, b, p, q in up if len(up) <= 1.5 * len(flat) else [(p, q, a, b) for a, b, p, q in flat]: wall(m, fr, a, b, p, q, c, v)
    j = jamb or c; P = fr.at
    if deep:
        for a, b, p, q in holes:
            m.quad(j, P(a, v, p), P(a, v - deep, p), P(a, v - deep, q), P(a, v, q)); m.quad(j, P(b, v - deep, p), P(b, v, p), P(b, v, q), P(b, v - deep, q))
            m.quad(j, P(a, v - deep, q), P(b, v - deep, q), P(b, v, q), P(a, v, q))
            if p > z0 + 1e-3: m.quad(j, P(a, v, p), P(b, v, p), P(b, v - deep, p), P(a, v - deep, p))
def window(m, fr, u0, u1, z0, z1, glass, bar=None, nu=2, nz=2, v=-0.2, w=0.07, mat=FACADE):
    """a pane with nu x nz lights: the bars between them are left out on phones, the outer frame is the reveal of the opening"""
    with m.using(mat): wall(m, fr, u0, u1, z0, z1, glass, v)
    if bar:
        with m.fine():
            for i in range(1, nu): a = u0 + (u1 - u0) * i / nu - w / 2; wall(m, fr, a, a + w, z0, z1, bar, v + 0.03)
            for i in range(1, nz): a = z0 + (z1 - z0) * i / nz - w / 2; wall(m, fr, u0, u1, a, a + w, bar, v + 0.04)
def window_grid(m, fr, u0, u1, z0, z1, cols, floors, c, glass, bar=None, ww=1.5, wh=1.7, sill=0.9, deep=0.2, sills=None, flat=False, nu=2, nz=1):
    """The simple window wall: cols x floors openings of ww x wh. flat: panes on the wall, nothing cut (far meshes). sills: colour of a sill board"""
    fh = (z1 - z0) / floors; cw = (u1 - u0) / cols; H = [(u0 + cw * (i + 0.5) - ww / 2, u0 + cw * (i + 0.5) + ww / 2, z0 + fh * j + sill, min(z0 + fh * j + sill + wh, z0 + fh * (j + 1) - 0.15)) for j in range(floors) for i in range(cols)]
    if flat: wall(m, fr, u0, u1, z0, z1, c); [wall(m, fr, *h, glass, 0.04) for h in H]; return
    pierced(m, fr, u0, u1, z0, z1, H, c, deep=deep)
    for h in H:
        window(m, fr, *h, glass, bar, nu=nu, nz=nz, v=-deep)
        if sills: block(m, fr, h[0] - 0.1, h[1] + 0.1, h[2] - 0.12, h[2], sills, 0.12)
def arch(u0, u1, spring, rise, seg=8):
    """points of an arch from its left to its right foot: rise (u1 - u0) / 2 is a half circle, less a flat (segmental) one"""
    r = (u1 - u0) / 2; mid = (u0 + u1) / 2
    if rise >= r - 1e-6: return [(mid - r * math.cos(math.pi * i / seg), spring + rise * math.sin(math.pi * i / seg)) for i in range(seg + 1)]
    R = (r * r + rise * rise) / (2 * rise); a = math.asin(r / R); return [(mid + R * math.sin(-a + 2 * a * i / seg), spring + rise - R + R * math.cos(-a + 2 * a * i / seg)) for i in range(seg + 1)]
def arch_wall(m, fr, u0, u1, z0, z1, a0, a1, spring, rise, c, v=0.0, deep=0.4, soffit=None, seg=8, ring=None, rw=0.35, rv=0.08):
    """One bay of wall with an arched opening a0..a1 from z0 up: piers, spandrels, the inside of the arch; ring: colour of a voussoir band rw wide"""
    P = fr.at; A = arch(a0, a1, spring, rise, seg); j = soffit or c
    if a0 - u0 > 1e-3: wall(m, fr, u0, a0, z0, z1, c, v)
    if u1 - a1 > 1e-3: wall(m, fr, a1, u1, z0, z1, c, v)
    for (p, h), (q, g) in zip(A, A[1:]): m.quad(c, P(p, v, h), P(q, v, g), P(q, v, z1), P(p, v, z1))
    if deep:
        for (p, h), (q, g) in zip(A, A[1:]): m.quad(j, P(p, v - deep, h), P(q, v - deep, g), P(q, v, g), P(p, v, h))
        if spring > z0: m.quad(j, P(a0, v, z0), P(a0, v - deep, z0), P(a0, v - deep, spring), P(a0, v, spring)); m.quad(j, P(a1, v - deep, z0), P(a1, v, z0), P(a1, v, spring), P(a1, v - deep, spring))
    if ring: arch_ring(m, fr, a0, a1, spring, rise, ring, rw, v + rv, seg)
def arch_ring(m, fr, a0, a1, spring, rise, c, w=0.35, v=0.08, seg=8, thick=None):
    P = fr.at; A = arch(a0, a1, spring, rise, seg); O = arch(a0 - w, a1 + w, spring, rise + w, seg); t = v if thick is None else thick
    for i in range(seg):
        (p, h), (q, g), (r, k), (s, l) = A[i], A[i + 1], O[i + 1], O[i]; m.quad(c, P(p, v, h), P(q, v, g), P(r, v, k), P(s, v, l)); m.quad(c, P(s, v, l), P(r, v, k), P(r, v - t, k), P(s, v - t, l))
def arch_pane(m, fr, a0, a1, z0, spring, rise, glass, v=-0.3, seg=8, mat=FACADE):
    """the glass (or the dark) in an arched opening, down to z0"""
    with m.using(mat): m.face(glass, [fr.at(a0, v, z0), fr.at(a1, v, z0)] + [fr.at(u, v, z) for u, z in arch(a0, a1, spring, rise, seg)[::-1]])
def disc(m, fr, u, z, r, c, v=0.05, seg=12, hole=0.0, thick=0.0):
    """a round pane, or with hole a round frame"""
    A = [(u + math.cos(2 * math.pi * i / seg), z + math.sin(2 * math.pi * i / seg)) for i in range(seg)]; at = lambda q, k, w: fr.at(u + (q[0] - u) * k, w, z + (q[1] - z) * k)
    if not hole: m.face(c, [at(q, r, v) for q in A]); return
    for p, q in zip(A, A[1:] + A[:1]):
        m.quad(c, at(p, hole, v), at(p, r, v), at(q, r, v), at(q, hole, v))
        if thick: m.quad(c, at(p, r, v), at(p, r, v - thick), at(q, r, v - thick), at(q, r, v))

# ---------- parts: bands, cornices, trim
def band(m, fr, u0, u1, z0, z1, c, v=0.1, ends=True, turn=(0, 0)):
    """a course standing out by v. turn: 1 at an end where the building has an outer corner (convex()), so that the bands of both walls meet there"""
    block(m, fr, u0 - v * turn[0], u1 + v * turn[1], z0, z1, c, v, faces='f+-lr' if ends else 'f+-')
def convex(ring, i):
    """(1 or 0, 1 or 0): is there an outer corner at the left and the right end of wall i"""
    n = len(ring); f = lambda a, b, c: int((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0); return f(ring[i - 1], ring[i], ring[(i + 1) % n]), f(ring[i], ring[(i + 1) % n], ring[(i + 2) % n])
def courses(m, fr, u0, u1, zs, holes, c, v=0.05, turn=(0, 0)):
    """light courses (z0, z1) painted on a brick wall, cut where the openings [(u0, u1, z0, z1), ...] are; turn as in band()"""
    u0 -= v * turn[0]; u1 += v * turn[1]
    for z0, z1 in zs:
        u = u0
        for h in sorted(q for q in holes if q[2] < z1 - 0.02 and q[3] > z0 + 0.02):
            if h[0] - u > 0.05: wall(m, fr, u, h[0], z0, z1, c, v)
            u = max(u, h[1])
        if u1 - u > 0.05: wall(m, fr, u, u1, z0, z1, c, v)
def cornice(m, fr, u0, u1, z, c, steps=((0.2, 0.3), (0.45, 0.3)), ends=True, turn=(0, 0)):
    """a cornice of steps (stand-out, height) from z up; returns its top"""
    for out, h in steps: band(m, fr, u0, u1, z, z + h, c, out, ends, turn); z += h
    return z
def ring_band(m, ring, z0, z1, c, out=0.15, top=True, under=True, r_in=0.0):
    """a band all round a closed outline, mitred at the corners"""
    A, B = grow(ring, -r_in) if r_in else ring, grow(ring, out); n = len(ring)
    for i in range(n):
        a, b, p, q = A[i], A[(i + 1) % n], B[i], B[(i + 1) % n]; m.quad(c, (*p, z0), (*q, z0), (*q, z1), (*p, z1))
        if top: m.quad(c, (*p, z1), (*q, z1), (*b, z1), (*a, z1))
        if under: m.quad(c, (*a, z0), (*b, z0), (*q, z0), (*p, z0))
def parapet(m, ring, z0, z1, c, t=0.25, cope=None, out=0.0):
    """a roof parapet: outside, top and inside"""
    I = grow(ring, -t); n = len(ring)
    for i in range(n):
        a, b, p, q = ring[i], ring[(i + 1) % n], I[i], I[(i + 1) % n]; m.quad(c, (*a, z0), (*b, z0), (*b, z1), (*a, z1)); m.quad(cope or c, (*a, z1), (*b, z1), (*q, z1), (*p, z1)); m.quad(c, (*q, z0), (*p, z0), (*p, z1), (*q, z1))
def balustrade(m, fr, u0, u1, z, h, c, v=0.0, t=0.2, step=0.45, dark=None, post=0.0):
    """foot rail, hand rail and little posts every step metres; on phones a solid panel would be missing the gaps, so rails stay and posts go"""
    block(m, fr, u0, u1, z, z + h * 0.18, c, v + t / 2, v - t / 2, faces='f+b'); block(m, fr, u0, u1, z + h * 0.8, z + h, c, v + t / 2, v - t / 2, faces='f+b-')
    if dark: wall(m, fr, u0, u1, z + h * 0.18, z + h * 0.8, dark, v - t / 2)
    n = max(1, round((u1 - u0) / step))
    with m.fine():
        for i in range(n): a = u0 + (u1 - u0) * (i + 0.5) / n; wall(m, fr, a - t * 0.45, a + t * 0.45, z + h * 0.18, z + h * 0.8, c, v + t * 0.25)
    if post:
        for a in (u0, u1): block(m, fr, a - post / 2, a + post / 2, z, z + h * 1.08, c, v + t * 0.75, v - t * 0.75)
def pediment(m, fr, u0, u1, z, h, c, v=0.3, v0=0.0, field=None, rim=0.35):
    """a triangular gable with a raised rim"""
    P = fr.at; mid = (u0 + u1) / 2; m.face(field or c, [P(u0, v - 0.12, z), P(u1, v - 0.12, z), P(mid, v - 0.12, z + h)])
    band(m, fr, u0, u1, z - rim * 0.6, z, c, v)
    for a, b, za, zb in ((u0, mid, z, z + h), (mid, u1, z + h, z)):
        m.quad(c, P(a, v, za), P(b, v, zb), P(b, v, zb + rim), P(a, v, za + rim)); m.quad(c, P(a, v, za + rim), P(b, v, zb + rim), P(b, v0, zb + rim), P(a, v0, za + rim)); m.quad(c, P(b, v, zb), P(a, v, za), P(a, v - 0.12, za), P(b, v - 0.12, zb))

# ---------- parts: things that stand in front
def column(m, x, y, z0, z1, r, c, seg=8, base=True, cap=True):
    a, b = (0.5 * r if base else 0), (0.6 * r if cap else 0)
    if base: m.box(c, x, y, z0, 2.6 * r, 2.6 * r, a, faces='nesw+')
    m.lathe(c, x, y, [(r, z0 + a), (r * 0.86, z1 - b)], seg)
    if cap: m.box(c, x, y, z1 - b, 2.5 * r, 2.5 * r, b, faces='nesw-')
def steps(m, fr, u0, u1, n, rise, tread, c, v=0.0, z=0.0, cheeks=None, cw=0.5):
    """n steps down from the wall; the top one ends at v. cheeks: colour of the side walls"""
    for i in range(n):  # i 0: the lowest
        a = v + tread * (n - i); block(m, fr, u0, u1, z + rise * i - (0.4 if i == 0 else 0), z + rise * (i + 1), c, a, a - tread if i < n - 1 else 0.0 if v > 0 else v, faces='f+lr')
        if i: block(m, fr, u0, u1, z, z + rise * i, c, a, a - tread, faces='lr')
    if cheeks:
        for a, b in ((u0 - cw, u0), (u1, u1 + cw)): block(m, fr, a, b, z - 0.4, z + rise * n + 0.1, cheeks, v + tread * n * 0.75)
def flagpole(m, x, y, z, h, c='#d8d8d6', r=0.07): m.cyl(c, x, y, z, r, h, 6, r * 0.6); m.box(c, x, y, z, 0.9, 0.9, 0.35, faces='nesw+')
def canopy(m, fr, u0, u1, z, depth, c, thick=0.35, posts=0, pr=0.15, pc=None, under=None):
    """a flat roof over an entrance; posts along its outer edge"""
    block(m, fr, u0, u1, z, z + thick, c, depth)
    for i in range(posts): a = u0 + 0.4 + (u1 - u0 - 0.8) * (i / (posts - 1) if posts > 1 else 0.5); x, y, _ = fr.at(a, depth - 0.4); m.cyl(pc or c, x, y, fr.z - 0.3, pr, z + 0.3, 8, cap=False)
def portico(m, fr, u0, u1, z0, z1, depth, n, r, c, pairs=False, gable=0.0, beam=None, seg=8, top=None, back=None):
    """The simple portico: n columns (or n pairs) in front, a beam, a flat roof, with gable > 0 a triangular pediment that high. back: colour of the ground slab's front"""
    beam = beam or max(0.8, (z1 - z0) * 0.14); P = fr.at; at = [u0 + r * 1.6 + (u1 - u0 - 3.2 * r) * i / (n - 1) for i in range(n)]
    for a in at:
        for q in ((a - r * 1.5, a + r * 1.5) if pairs else (a,)): x, y, _ = P(q, depth - r * 1.6); column(m, x, y, fr.z + z0, fr.z + z1 - beam, r, c, seg)
    block(m, fr, u0, u1, z1 - beam, z1, c, depth, top=top); band(m, fr.sub(0, None, depth), u0 - 0.25, u1 + 0.25, z1 - 0.3, z1, c, 0.25)
    if back: block(m, fr, u0, u1, z0 - 0.6, z0, back, depth, faces='flr+')
    if gable: pediment(m, fr, u0 - 0.2, u1 + 0.2, z1, gable, c, v=depth + 0.2)
