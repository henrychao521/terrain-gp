"""Where the shop fronts of a building's arcades (騎樓) stand: one line per arcaded footprint edge. No Blender in here: build_tile.py uses it,
tools/streetview can test it.

A building's ground floor used to be set back as one ring (offset_ring in build_tile.py), and when that ring folded anywhere, which jagged
footprints do, the building lost all its arcades. Here every edge has a line of its own. Between two arcaded edges the lines meet; where the
next edge has no arcade the line runs up to that edge's wall if it stands across, else it ends square and a jamb closes the walkway. At a
notch in the footprint the line stops short of it and the jamb runs slantwise from the corner. Round a corner cut by a sliver of wall the two lines meet.
"""
import math

DEPTHS = (3.0, 2.4)  # metres from the building line to the shops; the second for footprints with no room for the first
MIN_SHOP, MIN_EDGE, MIN_LINK, MAX_CUT = 1.2, 3.0, 1.2, 2.5  # shortest shop line; shortest edge with an arcade of its own; and one that carries on a neighbour's; longest wall without one across a corner

def pip(x, y, r):
    c = False
    for (ax, ay), (bx, by) in zip(r, r[1:] + r[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: c = not c
    return c
def seg_dist(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; f = min(1, max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1))); return math.hypot(x - a[0] - dx * f, y - a[1] - dy * f)
def inside(p, r, tol=0.05): return pip(*p, r) or any(seg_dist(*p, a, b) < tol for a, b in zip(r, r[1:] + r[:1]))
def crosses(p, q, a, b):
    d = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0]); e = 1e-6
    s, t, u, v = d(p, q, a), d(p, q, b), d(a, b, p), d(a, b, q); return (s > e and t < -e or s < -e and t > e) and (u > e and v < -e or u < -e and v > e)

def lines(ring, want, depth):
    """ring counter-clockwise, want: the arcaded edges -> {edge: (a, b, jamb at a, jamb at b)}, or the set of edges that do not fit"""
    n = len(ring); D, N, L = [], [], []
    for i in range(n):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]; l = math.hypot(bx - ax, by - ay) or 1e-6; D.append(((bx - ax) / l, (by - ay) / l)); N.append((-(by - ay) / l, (bx - ax) / l)); L.append(l)  # N points inwards
    def end(i, j, v):  # where the line of edge i ends at corner v, edge j on the other side; and whether it needs a jamb there
        q = ring[v]; square = (q[0] + N[i][0] * depth, q[1] + N[i][1] * depth); dj = depth if j in want else 0.0; den = D[i][0] * D[j][1] - D[i][1] * D[j][0]
        if abs(den) < (1e-4 if dj else 0.5): return square, not dj
        wx, wy = (N[j][0] * dj - N[i][0] * depth), (N[j][1] * dj - N[i][1] * depth); t = (wx * D[j][1] - wy * D[j][0]) / den; p = (square[0] + D[i][0] * t, square[1] + D[i][1] * t)
        if dj: return (p, False) if math.dist(p, q) < depth * 3 else (square, True)
        along = (p[0] - q[0]) * D[j][0] + (p[1] - q[1]) * D[j][1]; along = along if j == (i + 1) % n else -along
        return (p, False) if 0 <= along <= L[j] + 0.05 else (square, True)
    clear = lambda p, q: not any(crosses(p, q, ring[k], ring[(k + 1) % n]) for k in range(n))
    def room(i, q, p, jamb, step):  # move the end along the line until the way from the corner to it stays inside the building
        for k in range(int(min(5.0, L[i] * 0.4) / 0.25) + 1):
            c = (p[0] + D[i][0] * step * k, p[1] + D[i][1] * step * k)
            if inside(c, ring) and clear(c, q): return c, jamb or k > 0
        return p, jamb
    out, bad = {}, set()
    for i in want:
        r0, r1 = ring[i], ring[(i + 1) % n]; a, b = room(i, r0, *end(i, (i - 1) % n, i), 0.25), room(i, r1, *end(i, (i + 1) % n, (i + 1) % n), -0.25); (a, ja), (b, jb) = a, b; ln = (b[0] - a[0]) * D[i][0] + (b[1] - a[1]) * D[i][1]
        ok = ln >= min(MIN_SHOP, L[i] * 0.6) and all(inside((a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q), ring) for q in (0, .25, .5, .75, 1)) and clear(a, b) and clear(r0, a) and clear(r1, b)
        if ok: out[i] = (a, b, ja, jb)
        else: bad.add(i)
    for i in list(out):  # round a corner cut by a sliver of wall the lines of its two sides pass each other: they meet where they cross, and the sliver stands as a pier
        for j in list(out):
            if i == j or not crosses(*out[i][:2], *out[j][:2]): continue
            k, cut = (i + 1) % n, 0.0
            while k != j: cut += L[k]; k = (k + 1) % n
            if cut > MAX_CUT: continue
            (a, b, ja, _), (c, d, _, jd) = out[i], out[j]; t = ((c[0] - a[0]) * D[j][1] - (c[1] - a[1]) * D[j][0]) / (D[i][0] * D[j][1] - D[i][1] * D[j][0]); x = (a[0] + D[i][0] * t, a[1] + D[i][1] * t)
            if math.dist(a, x) >= min(MIN_SHOP, L[i] * 0.6) and math.dist(x, d) >= min(MIN_SHOP, L[j] * 0.6): out[i], out[j] = (a, x, ja, False), (x, d, False, jd)
    for i in list(out):
        for j in list(out):
            if i < j and crosses(*out[i][:2], *out[j][:2]): bad.add(i if L[i] < L[j] else j)
    return out if not bad else bad

def fit(ring, want):
    """The most arcade that fits: {edge: (a, b, jamb a, jamb b, depth)}. Edges that do not fit are given up one at a time, the shortest first."""
    n = len(ring); L = [math.dist(ring[i], ring[(i + 1) % n]) for i in range(n)]; best = {}
    for depth in DEPTHS:
        w = {i for i in want if L[i] >= MIN_LINK}
        while w:
            lone = {i for i in w if L[i] < MIN_EDGE and (i - 1) % n not in w and (i + 1) % n not in w}
            if lone: w -= lone; continue
            r = lines(ring, w, depth)
            if isinstance(r, dict): break
            w.discard(min(r, key=lambda i: L[i]))
        got = {i: (*v, depth) for i, v in r.items()} if w else {}
        if sum(L[i] for i in got) > sum(L[i] for i in best) + 0.5: best = got
    return best
