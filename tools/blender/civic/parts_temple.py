"""Curved roofs with corners that turn up, their ridges, and the bracket bands under them: for temples, city gates and palace-style halls only
(everything else has the straight roofs of roofs.py). Written in a frame like those: u0..u1 along the ridge, v0..v1 out of the wall, z the eave.

One surface serves all kinds. Going from the eave (t 0) to the ridge (t 1) the roof draws in from all four sides; "gable" says where the ends stop drawing in and
an upright triangle begins (歇山); without it the ends run up to the ridge (廡殿). The eave is low in the middle and rises to its corners (lift, bow)."""
import math
from .core import Frame, block, ring_band, wall

def bar(m, pts, w, h, c, z=0.0, up=False):
    """a ridge: a bar w wide and h high laid along points in space, open below. w, h may be lists, one value per point"""
    W = w if isinstance(w, (list, tuple)) else [w] * len(pts); H = h if isinstance(h, (list, tuple)) else [h] * len(pts); L, R = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9; n = ((b[1] - a[1]) / d * W[i] / 2, -(b[0] - a[0]) / d * W[i] / 2)
        L.append(((p[0] - n[0], p[1] - n[1], p[2] + z), (p[0] - n[0], p[1] - n[1], p[2] + z + H[i]))); R.append(((p[0] + n[0], p[1] + n[1], p[2] + z), (p[0] + n[0], p[1] + n[1], p[2] + z + H[i])))
    for i in range(len(pts) - 1):
        m.quad(c, R[i][0], R[i + 1][0], R[i + 1][1], R[i][1]); m.quad(c, L[i + 1][0], L[i][0], L[i][1], L[i + 1][1])
        m.quad(c, R[i][1], R[i + 1][1], L[i + 1][1], L[i][1])
    m.quad(c, L[0][0], R[0][0], R[0][1], L[0][1]); m.quad(c, R[-1][0], L[-1][0], L[-1][1], R[-1][1])

def upturned_roof(m, fr, u0, u1, v0, v1, z, h, c, over=1.5, gable=0.0, inset=None, lift=0.8, bow=0.0, flare=0.4, sag=1.4, nu=8, nt=4, ns=None, mat=None, uvk=4.0, cut=1.0, lid=None,
                  ridge='#8a8f88', rw=0.35, rh=0.45, corner=None, tail=0.0, horn=0.0, edge=None, eh=0.25, soffit=None, gable_c='#d9d5c8', rim=None, spine=True, low=None, rbow=0.0, follow=0.35):
    """The roof over the rectangle u0..u1 x v0..v1 (the walls), eave over metres outside it at height z, h high. Ridge along u.
    gable 0: hip roof; 0 < gable < 1: the ends run up to that share of the height, then stand upright (歇山). inset: how far the end of the ridge stands in from the eave (default: as deep as the slopes are).
    lift: rise of the eave's corners; bow: the whole roof, ridge included, bends up towards both ends by that much (southern style); flare: corners pushed outwards; rbow: extra bend of the ridge alone; follow: how much of the eave's curve the head of the wall takes part in; sag: 1 straight slope, more: hollow.
    cut < 1: stops at that share of the slope, flat top of colour lid. ridge: colour of the ridges (None: no ridges), corner: ridge height at the corners; tail: swallow tails at the ends of the main ridge, that long; horn: the same at the corners.
    edge: colour of the eave's edge, eh high; soffit: colour of the underside. mat: a tile material (c then tints it). Returns the height of the ridge's foot in the middle."""
    A, B, cu, cv = (u1 - u0) / 2 + over, (v1 - v0) / 2 + over, (u0 + u1) / 2, (v0 + v1) / 2; ins = B if inset is None else inset; G = max(A - ins, 0.0); tg = gable if gable else 1.0; ns = ns or max(4, round(nu * B / A / 2) * 2); P = fr.at
    grid = lambda n: [math.copysign(1 - (1 - abs(2 * i / n - 1)) ** 1.35, 2 * i / n - 1) if n > 4 else 2 * i / n - 1 for i in range(n + 1)]  # closer together near the corners
    ha = lambda t: A - (A - G) * min(1.0, t / tg); hb = lambda t: B * (1 - t); T = [i / nt * min(cut, 1.0) for i in range(nt + 1)]
    if gable and all(abs(t - tg) > 1e-6 for t in T) and tg < cut: j = min(range(1, nt), key=lambda i: abs(T[i] - tg)); T[j] = tg
    def pt(t, a, b, s):  # s: how near the corner, 0 middle to 1
        e = (1 - t) ** 2 * abs(s) ** 4; k = flare * e; return P(cu + a + math.copysign(k, a) * (abs(a) > 1e-6), cv + b + math.copysign(k, b) * (abs(b) > 1e-6), z + h * t ** sag + lift * e + bow * (a / A) ** 2 + rbow * t * (a / max(G, 1)) ** 2)
    front = lambda t, s, q: pt(t, ha(t) * s, q * hb(t), s); side = lambda t, s, q: pt(t, q * ha(t), hb(t) * s, s); S, V = grid(nu), grid(ns)
    with m.using(mat or m.mat):
        for q in (1, -1):
            for a, b in zip(T, T[1:]):
                for p, r in zip(S, S[1:]):
                    f = [front(a, p, q), front(a, r, q), front(b, r, q), front(b, p, q)]; x = [(ha(a) * p / uvk, a * B * 1.15 / uvk), (ha(a) * r / uvk, a * B * 1.15 / uvk), (ha(b) * r / uvk, b * B * 1.15 / uvk), (ha(b) * p / uvk, b * B * 1.15 / uvk)]
                    if b > 0.999 and G < 1e-3: f, x = f[:3], x[:3]
                    m.face(c, f if q > 0 else f[::-1], uv=x if q > 0 else x[::-1])
                if a < tg - 1e-6:
                    for p, r in zip(V, V[1:]):
                        f = [side(a, p, q), side(a, r, q), side(b, r, q), side(b, p, q)]; x = [(hb(a) * p / uvk, a * ins * 1.15 / uvk), (hb(a) * r / uvk, a * ins * 1.15 / uvk), (hb(b) * r / uvk, b * ins * 1.15 / uvk), (hb(b) * p / uvk, b * ins * 1.15 / uvk)]
                        if b > 0.999: f, x = f[:3], x[:3]
                        m.face(c, f[::-1] if q > 0 else f, uv=x[::-1] if q > 0 else x)
    if gable and tg < cut:  # the upright triangles at the ends, a little inside the roof's edge
        for q in (1, -1):
            back = 0.35; X = [pt(t, q * (G - back), -hb(t), 0) for t in T if t >= tg - 1e-6] + [pt(t, q * (G - back), hb(t), 0) for t in T[::-1] if tg - 1e-6 <= t < 0.999]; base = [X[-1], X[0]]; top = pt(1, q * (G - back), 0, 0)
            for a, b in zip(X, X[1:]):
                f = [(top[0], top[1], base[0][2]), a, b]
                if math.dist(a, b) > 1e-3: m.face(gable_c, f if q > 0 else f[::-1])
            for a, b in zip(V, V[1:]): f = [side(tg, a, q), side(tg, b, q), pt(tg, q * (G - back), hb(tg) * b, 0), pt(tg, q * (G - back), hb(tg) * a, 0)]; m.face(gable_c, f[::-1] if q > 0 else f)  # closes the slit at the foot of the triangle
            if rim: bar(m, [pt(t, q * (G - 0.1), -hb(t), 0) for t in T if t >= tg - 1e-6] + [pt(t, q * (G - 0.1), hb(t), 0) for t in T[::-1] if tg - 1e-6 <= t < 0.999], 0.25, 0.45, rim, -0.45)
    if cut < 1: r = [front(cut, -1, 1), front(cut, 1, 1), front(cut, 1, -1), front(cut, -1, -1)]; m.face(lid or c, r)
    if edge or soffit:
        E = [front(0, s, 1) for s in S] + [side(0, s, 1) for s in V[::-1]][1:] + [front(0, s, -1) for s in S[::-1]][1:] + [side(0, s, -1) for s in V][1:-1]; n = len(E); zl = z - eh if low is None else low; at = lambda p: fr.uv(p[0], p[1]); cl = lambda x, a, b: min(max(x, a), b)
        I = [P(cl(at(p)[0], u0 - 0.05, u1 + 0.05), cl(at(p)[1], v0 - 0.05, v1 + 0.05), zl + (p[2] - z - fr.z) * follow) for p in E]
        for i in range(n):
            a, b = E[i], E[(i + 1) % n]; a_, b_ = (a[0], a[1], a[2] - eh), (b[0], b[1], b[2] - eh)
            if edge: m.quad(edge, a_, b_, b, a)
            if soffit: i1, i2 = I[i], I[(i + 1) % n]; f = [i1, i2, b_, a_] if math.dist(i1, i2) > 1e-3 else [i1, b_, a_]; m.face(soffit, f)
    if ridge:
        ch = rh * 0.75 if corner is None else corner; t1 = min(tg, cut)
        for q in (1, -1):
            for w in (1, -1):
                L = [front(t, w, q) for t in T if t <= t1 + 1e-6]; Lh = [ch] * len(L)
                if horn: a, b = L[0], L[1]; d = math.hypot(a[0] - b[0], a[1] - b[1]) or 1; L = [(a[0] + (a[0] - b[0]) / d * horn, a[1] + (a[1] - b[1]) / d * horn, a[2] + horn * 0.85), (a[0] + (a[0] - b[0]) / d * horn * 0.45, a[1] + (a[1] - b[1]) / d * horn * 0.45, a[2] + horn * 0.25)] + L; Lh = [0.05, ch * 0.7] + Lh
                bar(m, L, [0.08, rw * 0.7] + [rw] * (len(L) - 2) if horn else rw, Lh, ridge, -0.06)
                if gable and tg < cut: bar(m, [pt(t, w * (G - rw * 0.4), q * hb(t), 0) for t in T if t >= tg - 1e-6], rw, ch, ridge, -0.06)
        if cut >= 1 and spine:
            n = 6 if bow else 2; R = [pt(1, G * (2 * i / n - 1), 0, 0) for i in range(n + 1)]; Rh = [rh] * (n + 1)
            if tail:
                for e, o in ((R[0], R[1]), (R[-1], R[-2])):
                    d = math.hypot(e[0] - o[0], e[1] - o[1]) or 1; X = [(e[0] + (e[0] - o[0]) / d * tail * f, e[1] + (e[1] - o[1]) / d * tail * f, e[2] + tail * g) for f, g in ((0.45, 0.4), (0.8, 1.15))]
                    if e is R[0]: first = X[::-1]
                    else: last = X
                R = first + R + last; Rh = [0.06, rh * 0.8] + Rh + [rh * 0.8, 0.06]
            bar(m, R, [0.1, rw] + [rw * 1.25] * (n + 1) + [rw, 0.1] if tail else rw * 1.25, Rh, ridge, -0.08)
    return z + h

def saddle_roof(m, fr, u0, u1, v0, v1, z, h, c, over=0.6, side=0.4, sag=1.3, bow=0.4, nu=6, nt=4, low=0.0, mat=None, ridge='#6b7f7c', rw=0.35, rh=0.6, tail=1.2, edge=None, eh=0.2, wall_c=None, skirt=None, soffit=None, verge=0.3, uvk=4.0):
    """The curved gable roof of a temple hall or gate: hollow slopes to the front and the back, ridge along u bending up to swallow tails, a ridge down each verge. Rectangle u0..u1 x v0..v1 is the walls; the eave stands over, the verge side outside it.
    low: the share of the slope left out at the foot (for a raised middle that lies on another roof); wall_c: colour of the gable walls, drawn down to height skirt."""
    A, B, cu, cv = (u1 - u0) / 2 + side, (v1 - v0) / 2 + over, (u0 + u1) / 2, (v0 + v1) / 2; P = fr.at; T = [low + (1 - low) * i / nt for i in range(nt + 1)]; S = [2 * i / nu - 1 for i in range(nu + 1)]
    pt = lambda s, t, q, d=0.0: P(cu + A * s, cv + q * B * (1 - t), z + h * t ** sag + bow * s * s + d)
    with m.using(mat or m.mat):
        for q in (1, -1):
            for a, b in zip(T, T[1:]):
                for p, r in zip(S, S[1:]): f = [pt(p, a, q), pt(r, a, q), pt(r, b, q), pt(p, b, q)]; x = [(A * p / uvk, a * B * 1.15 / uvk), (A * r / uvk, a * B * 1.15 / uvk), (A * r / uvk, b * B * 1.15 / uvk), (A * p / uvk, b * B * 1.15 / uvk)]; m.face(c, f if q > 0 else f[::-1], uv=x if q > 0 else x[::-1])
    for q in (1, -1):
        for p, r in zip(S, S[1:]):
            a, b = pt(p, low, q), pt(r, low, q); a_, b_ = pt(p, low, q, -eh), pt(r, low, q, -eh)
            if edge: f = [a_, b_, b, a]; m.quad(edge, *(f if q > 0 else f[::-1]))
            if soffit: k = lambda s: P(cu + A * s, cv + q * (B - over), z - eh + bow * s * s * 0.5); f = [k(p), k(r), b_, a_]; m.quad(soffit, *(f if q > 0 else f[::-1]))
    if wall_c:
        for w, u in ((-1, u0), (1, u1)):
            s_ = (u - cu) / A; zt = lambda t: z + h * t ** sag + bow * s_ * s_ - 0.05; hv = (v1 - v0) / 2; TT = [t for t in T if B * (1 - t) < hv]; TT = [1 - hv / B] + TT if low < 1 - hv / B else TT; X = [(B * (1 - t), zt(t)) for t in TT]; ring = [(-v, zz) for v, zz in X] + [(v, zz) for v, zz in X[::-1][1:]]; sk = z - 0.5 if skirt is None else skirt
            f = [P(u, cv + X[0][0], sk), P(u, cv - X[0][0], sk)] + [P(u, cv + v, zz) for v, zz in ring]; m.face(wall_c, f[::-1] if w > 0 else f)
    if verge:
        for w in (1, -1):
            for q in (1, -1): bar(m, [pt(w * (1 - rw * 0.4 / A), t, q) for t in T], rw * 0.8, verge, ridge, -0.3)
    R = [pt(s, 1, 1) for s in S]; Rh = [rh] * len(R)
    if tail:
        ends = []
        for e, o in ((R[0], R[1]), (R[-1], R[-2])): d = math.hypot(e[0] - o[0], e[1] - o[1]) or 1; ends.append([(e[0] + (e[0] - o[0]) / d * tail * f, e[1] + (e[1] - o[1]) / d * tail * f, e[2] + tail * g) for f, g in ((0.45, 0.4), (0.8, 1.15))])
        R = ends[0][::-1] + R + ends[1]; Rh = [0.06, rh * 0.8] + Rh + [rh * 0.8, 0.06]
    bar(m, R, [0.1, rw] + [rw * 1.25] * (nu + 1) + [rw, 0.1] if tail else rw * 1.25, Rh, ridge, -0.08); return z + h

def tent_roof(m, x, y, r, n, z, h, c, turn=0.0, over=0.0, lift=0.4, sag=1.5, nt=3, mat=None, ridge='#8a8f88', rw=0.25, rh=0.3, tip=0.8, tip_c=None, edge=None, eh=0.2, soffit=None, r_in=None, uvk=4.0, bulge=0.0, cut=1.0):
    """The same over a round or many-sided plan (n corners at radius r): bell towers, pavilions, the Temple-of-Heaven shapes. bulge > 0: swelling helmet shape (盔頂). cut < 1: a skirt that stops at that share"""
    A = [turn + 2 * math.pi * i / n for i in range(n)]; T = [cut * i / nt for i in range(nt + 1)]; R = lambda t: (r + over) * (1 - t) + bulge * r * math.sin(math.pi * t) ; Z = lambda t: z + h * (t ** sag if not bulge else 0.55 * t + 0.45 * t ** 2.2)
    def P(t, i, half): a = A[i % n] + (math.pi / n if half else 0); q = R(t) * (math.cos(math.pi / n) if half else 1); return (x + q * math.cos(a), y + q * math.sin(a), Z(t) + (0 if half else lift * (1 - t) ** 2))
    with m.using(mat or m.mat):
        for a, b in zip(T, T[1:]):
            for i in range(n):
                for p, q in (((i, 0), (i, 1)), ((i, 1), (i + 1, 0))):
                    f = [P(a, *p), P(a, *q), P(b, *q), P(b, *p)]; w = 2 * math.pi * r / n / 2 / uvk; o = 2 * i + p[1]; f = f[:3] if b > 0.999 else f; m.face(c, f, uv=[(o * w, a * r / uvk), ((o + 1) * w, a * r / uvk), ((o + 1) * w, b * r / uvk), (o * w, b * r / uvk)][:len(f)])
    if edge or soffit:
        E = [P(0, i, k) for i in range(n) for k in (0, 1)]; rr = r_in or r * 0.8
        for a, b in zip(E, E[1:] + E[:1]):
            a_, b_ = (a[0], a[1], a[2] - eh), (b[0], b[1], b[2] - eh); 
            if edge: m.quad(edge, a_, b_, b, a)
            if soffit: k1, k2 = (rr / max(math.hypot(p[0] - x, p[1] - y), 1e-6) for p in (a, b)); m.quad(soffit, (x + (a[0] - x) * k1, y + (a[1] - y) * k1, z - eh), (x + (b[0] - x) * k2, y + (b[1] - y) * k2, z - eh), b_, a_)
    if ridge:
        for i in range(n): bar(m, [P(t, i, 0) for t in T], rw, rh, ridge, -0.05)
    if tip and cut >= 1: m.lathe(tip_c or ridge or c, x, y, [(rw * 1.1, z + h - 0.15), (rw * 1.5, z + h + tip * 0.35), (rw * 0.5, z + h + tip * 0.6), (0.0, z + h + tip)], 6)
    return z + h

def brackets(m, ring, z0, z1, c, c2, out=0.7, step=1.1, base=None):
    """斗栱 read from the road: two bands stepping out under the eave and, near by, a row of little blocks of the second colour"""
    h = z1 - z0; ring_band(m, ring, z0, z0 + h * 0.45, base or c, out * 0.3, top=False); ring_band(m, ring, z0 + h * 0.45, z1, c, out * 0.7, top=False)
    with m.fine():
        for a, b in zip(ring, list(ring[1:]) + list(ring[:1])):
            f = Frame(a, b); n = max(1, round(f.L / step))
            for i in range(n): u = f.L * (i + 0.5) / n; block(m, f, u - step * 0.2, u + step * 0.2, z0 + h * 0.2, z1 - h * 0.12, c2, out * 0.95, 0.0, faces='flr')

def tiled_wall(m, fr, u0, u1, z0, h, c, tile, base=None, t=0.35, lattice=0.0, lat_c='#4f6f66', far=None):
    """a garden wall with a little tile roof; lattice > 0: an opening of that width every 4.5 m, filled with a dark grille"""
    for q in (m, far):
        if not q: continue
        block(q, fr, u0, u1, z0, h - 0.35, c, t / 2, -t / 2, faces='fblr'); P = fr.at
        for s in (1, -1): f = [P(u0, s * (t / 2 + 0.22), h - 0.35), P(u1, s * (t / 2 + 0.22), h - 0.35), P(u1, 0, h), P(u0, 0, h)]; q.quad(tile, *(f if s > 0 else f[::-1]))
        if q is m: m.quad(tile, P(u0, -t / 2 - 0.22, h - 0.36), P(u1, -t / 2 - 0.22, h - 0.36), P(u1, t / 2 + 0.22, h - 0.36), P(u0, t / 2 + 0.22, h - 0.36))
    if base: block(m, fr, u0, u1, z0, z0 + 0.5 if z0 >= 0 else 0.5, base, t / 2 + 0.06, -t / 2 - 0.06, faces='fb+')
    n = int((u1 - u0) / 4.5)
    for i in range(n if lattice else 0):
        u = u0 + (u1 - u0) * (i + 0.5) / n
        for f, o in ((fr, t / 2 + 0.05), (Frame(fr.at(fr.L)[:2], fr.at(0)[:2], fr.z), t / 2 + 0.05)):
            q = u if f is fr else fr.L - u; wall(m, f, q - lattice / 2, q + lattice / 2, h * 0.38, h - 0.65, lat_c, o)
