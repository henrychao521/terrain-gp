"""What the heritage kit shares: local axes, a wall with rows of windows drawn for the near and the far mesh at once, a plain house of walls and roof, a chimney.
Everything takes the Kit k, because both meshes are wanted each time. Heights in metres above the institution's zero."""
import math
from .core import Frame, arch_pane, arch_ring, band, block, ccw, pierced, wall, window
from .roofs import gable_roof, hip_roof

def mix(a, b, t):
    """colour t of the way from a to b"""
    A, B = ([int(q[i:i + 2], 16) for i in (1, 3, 5)] for q in (a, b)); return '#%02x%02x%02x' % tuple(round(p + (q - p) * t) for p, q in zip(A, B))

class Loc:
    """The axes of a building: record "axis": {"deg": turn against east, "x", "y": the point that is 0, 0}. Local x along the front, y into or out of it."""
    def __init__(s, k): a = k.v('axis'); s.x, s.y = a['x'], a['y']; s.c, s.s = math.cos(math.radians(a['deg'])), math.sin(math.radians(a['deg']))
    def p(s, x, y): return (s.x + x * s.c - y * s.s, s.y + x * s.s + y * s.c)
    def rect(s, x0, y0, x1, y1): return [s.p(x0, y0), s.p(x1, y0), s.p(x1, y1), s.p(x0, y1)]
    def f(s, x0, y0, x1, y1): return Frame(s.p(x0, y0), s.p(x1, y1))  # a wall from its left to its right end as seen from outside
    def four(s, x0, y0, x1, y1): r = s.rect(x0, y0, x1, y1); return {q: Frame(r[i], r[(i + 1) % 4]) for i, q in enumerate('SENW')}  # the four walls by local side: S is the one at y0

def thin(ring, t):
    """the ring without the points that lie nearer than t metres to the line between their neighbours (curves for the far mesh)"""
    def run(a):
        if len(a) < 3: return a
        (x0, y0), (x1, y1) = a[0], a[-1]; L = math.dist(a[0], a[-1]) or 1e-9; D = [abs((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) / L if L > 1e-6 else math.dist((x, y), a[0]) for x, y in a]; i = max(range(len(a)), key=D.__getitem__)
        return run(a[:i + 1])[:-1] + run(a[i:]) if D[i] > t else [a[0], a[-1]]
    r = [tuple(p[:2]) for p in ring]; j = max(range(len(r)), key=lambda i: math.dist(r[0], r[i])); out = run(r[:j + 1])[:-1] + run(r[j:] + r[:1])[:-1]
    return out if len(out) > 2 else r

def spots(r, u0, u1):
    """middles of the windows of one row: "at" in metres from the left end, or n of them evenly, or one every "every" metres"""
    if 'at' in r: return [u0 + q for q in r['at'] if u0 + q < u1]
    a, b = u0 + r.get('in', 0), u1 - r.get('in', 0); n = r.get('n') or max(1, int((b - a) / r['every'])); M = [a + (b - a) * (i + 0.5) / n for i in range(n)]; g = r.get('group', 1)
    return [q + (j - (g - 1) / 2) * r['gap'] for q in M for j in range(g)] if g > 1 else M

def panes(k, f, u0, u1, z0, z1, c, rows=(), glass='#3a4046', bar='#cfcabd', deep=0.0, bands=(), v=0.0, far=True, near=True):
    """One wall. rows: dicts with z (sill, head), w, where they stand (see spots), and if wanted: arch (rise over the head), frame (colour of a surround), fw, nu, nz (bars), c (own glass colour).
    deep > 0 cuts the square ones into the wall, else they are laid on it. bands: (z0, z1, colour, out). The far mesh gets one strip per row, its colour mixed of glass and wall."""
    m = k.near; H = []
    for r in rows: r['_u'] = spots(r, u0, u1)
    if near:
        if deep: H = [(u - r['w'] / 2, u + r['w'] / 2, *r['z']) for r in rows if not r.get('arch') for u in r['_u']]
        pierced(m, f, u0, u1, z0, z1, H, c, v, deep) if H else wall(m, f, u0, u1, z0, z1, c, v)
        for r in rows:
            g = r.get('c', glass); fw = r.get('fw', 0.18); a, b = r['z']; w = r['w'] / 2; fc = r.get('frame')
            for u in r['_u']:
                if r.get('arch'):
                    if fc: arch_ring(m, f, u - w, u + w, b, r['arch'], fc, r.get('ring', 0.3), v + 0.07, r.get('seg', 6)); r.get('sill') and band(m, f, u - w - 0.15, u + w + 0.15, a - 0.18, a, fc, v + 0.12)
                    arch_pane(m, f, u - w, u + w, a, b, r['arch'], g, v + 0.05, r.get('seg', 6))
                    with m.fine(): bar and r.get('nu', 2) and [wall(m, f, u - w + 2 * w * i / r.get('nu', 2) - 0.04, u - w + 2 * w * i / r.get('nu', 2) + 0.04, a, b, bar, v + 0.09) for i in range(1, r.get('nu', 2))]
                    continue
                if fc: wall(m, f, u - w - fw, u + w + fw, a - fw, b + fw, fc, v + 0.05) if not deep else [wall(m, f, *q, fc, v + 0.05) for q in ((u - w - fw, u + w + fw, b, b + fw), (u - w - fw, u + w + fw, a - fw, a), (u - w - fw, u - w, a, b), (u + w, u + w + fw, a, b))]
                q = v - deep if deep else v + 0.1; wall(m, f, u - w, u + w, a, b, g, q)
                with m.fine():
                    if bar: [wall(m, f, u - w + 2 * w * i / r.get('nu', 2) - 0.035, u - w + 2 * w * i / r.get('nu', 2) + 0.035, a, b, bar, q + 0.05) for i in range(1, r.get('nu', 2))]; [wall(m, f, u - w, u + w, a + (b - a) * i / r.get('nz', 1) - 0.035, a + (b - a) * i / r.get('nz', 1) + 0.035, bar, q + 0.05) for i in range(1, r.get('nz', 1))]
        for a, b, q, out in bands: band(m, f, u0, u1, a, b, q, v + out)
    if far:
        q = k.far; wall(q, f, u0, u1, z0, z1, c, v)
        for r in rows:
            if not r['_u'] or r.get('skip'): continue
            a, b = min(r['_u']) - r['w'] / 2, max(r['_u']) + r['w'] / 2; s = min(1.0, len(r['_u']) * (r['w'] + (2 * r.get('fw', 0.18) if r.get('frame') else 0)) / max(b - a, 0.1)); g = r.get('c', glass); g = mix(g, r['frame'], 0.3) if r.get('frame') else g
            wall(q, f, a, b, r['z'][0], r['z'][1] + 0.6 * (r.get('arch') or 0), mix(c, g, s), v + 0.12)
        for a, b, w, out in bands:
            if b - a > 0.35: wall(q, f, u0, u1, a, b, w, v + 0.2)

def house(k, L, x0, y0, x1, y1, z1, c, rows=None, roof='flat', h=0.0, rc='#8f8b84', over=0.5, along='x', z0=None, skip='', flat=None, gable=None, far=True, **kw):
    """walls on a rectangle in local axes and a roof. rows: {'S': [...], ...} or one list for all sides; skip: sides without a wall; roof flat (h: height of the parapet), gable or hip (h: height of the ridge over the wall), ridge along x or y; flat: colour of a flat roof"""
    z0 = k.foot if z0 is None else z0; F = L.four(x0, y0, x1, y1)
    for q, f in F.items():
        if q not in skip: r = rows.get(q, ()) if isinstance(rows, dict) else rows or (); panes(k, f, 0, f.L, z0, z1, c, [dict(e) for e in r], far=far, **kw)
    for m in (k.near, k.far) if far else (k.near,):
        if roof == 'flat': m.polygon(flat or rc, ccw(L.rect(x0, y0, x1, y1)), z1 - h); continue
        f = F['S' if along == 'x' else 'E']; D = (y1 - y0) if along == 'x' else (x1 - x0)
        if roof == 'hip': hip_roof(m, f, 0, f.L, -D, 0, z1, h, rc, over)
        else: gable_roof(m, f, 0, f.L, -D, 0, z1, h, rc, over, gable=gable or c)
    return F

def chimney(k, ring, h, c, seg=14):
    """a round brick or concrete chimney over its mapped outline"""
    x, y = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring); r = max(math.dist((x, y), p) for p in ring)
    for m, n in ((k.near, seg), (k.far, 6)): m.lathe(c, x, y, [(r, k.ground(x, y) - 0.5), (r * 0.94, h * 0.1), (r * 0.66, h - 1.0), (r * 0.74, h - 0.9), (r * 0.74, h), (r * 0.5, h)], n)
