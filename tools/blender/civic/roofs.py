"""Straight roofs: hip, gable, mansard, pyramid, dome, cone, and a roof that follows a ring of wings. None of them turns up at the corners: that is
parts_temple.py's, and only for temples, city gates and the few palace-style halls (docs in README.md). All heights are above the institution's ground.
Rectangles are given in a frame: u0..u1 along it, v0..v1 out of it (v0 < v1; behind the wall v is negative)."""
import math
from .core import Frame, block, ccw, centre, grow

def _seams(m, c, quads, n, rib=0.05):
    """standing seams of a metal roof: thin strips on each slope, n per slope, left out on phones"""
    lerp = lambda p, q, t: tuple(p[i] + (q[i] - p[i]) * t for i in range(3))
    with m.fine():
        for a, b, c2, d in quads:  # a b the eave, d c2 the ridge
            w = rib / max(math.dist(a, b), 1e-6)
            for i in range(1, n):
                t = i / n; p, q, r, s = lerp(a, b, t), lerp(a, b, t + w), lerp(d, c2, t + w), lerp(d, c2, t); up = lambda k: (k[0], k[1], k[2] + 0.04); m.quad(c, up(p), up(q), up(r), up(s))
def hip_roof(m, fr, u0, u1, v0, v1, z, h, c, over=0.6, hips=(True, True), seams=0, seam_c=None, soffit=None, uvscale=None):
    """Hip roof, ridge along u (put the frame on the long side); hips: slope the left / right end, else it ends in a gable with no wall."""
    u0 -= over; u1 += over; v0 -= over; v1 += over; run = (v1 - v0) / 2; mid = (v0 + v1) / 2; a = u0 + (min(run, (u1 - u0) / 2) if hips[0] else 0); b = u1 - (min(run, (u1 - u0) / 2) if hips[1] else 0); P = fr.at
    S = [(P(u0, v1, z), P(u1, v1, z), P(b, mid, z + h), P(a, mid, z + h)), (P(u1, v0, z), P(u0, v0, z), P(a, mid, z + h), P(b, mid, z + h))]; s = math.hypot(run, h)
    k = uvscale or 4.0; L = u1 - u0
    for q in S: m.quad(c, *q, uv=[(0, 0), (L / k, 0), ((L - (u1 - b)) / k, s / k), ((a - u0) / k, s / k)])
    if hips[0]: m.face(c, [P(u0, v0, z), P(u0, v1, z), P(a, mid, z + h)], uv=[(0, 0), (2 * run / k, 0), (run / k, s / k)])
    if hips[1]: m.face(c, [P(u1, v1, z), P(u1, v0, z), P(b, mid, z + h)], uv=[(0, 0), (2 * run / k, 0), (run / k, s / k)])
    if seams: _seams(m, seam_c or c, S, seams)
    if soffit: m.quad(soffit, P(u0, v0, z), P(u1, v0, z), P(u1, v1, z), P(u0, v1, z))
    return z + h
def gable_roof(m, fr, u0, u1, v0, v1, z, h, c, over=0.6, gable=None, **k):
    """ridge along u, both ends open; gable: colour of the triangular end walls"""
    hip_roof(m, fr, u0, u1, v0, v1, z, h, c, over, hips=(False, False), **k); mid = (v0 + v1) / 2; P = fr.at
    if gable: g = h * (1 - over / ((v1 - v0) / 2 + over)); m.face(gable, [P(u0, v0, z), P(u0, v1, z), P(u0, mid, z + g)]); m.face(gable, [P(u1, v1, z), P(u1, v0, z), P(u1, mid, z + g)])
    return z + h
def shed_roof(m, fr, u0, u1, v0, v1, z0, z1, c, thick=0.2, under=None):
    """one slope: z0 at v0, z1 at v1"""
    P = fr.at; a, b, d, e = P(u0, v1, z1), P(u1, v1, z1), P(u1, v0, z0), P(u0, v0, z0); m.quad(c, a, b, d, e); dn = lambda p: (p[0], p[1], p[2] - thick); q = under or c
    for p, r in ((a, b), (b, d), (d, e), (e, a)): m.quad(q, dn(p), dn(r), r, p)
    m.quad(q, dn(e), dn(d), dn(b), dn(a))
def pyramid(m, ring, z, h, c, over=0.5, cut=0.0, lid=None, soffit=None):
    """Tent roof over any convex outline; cut 0..1: the top cut off flat at that share (lid its colour)."""
    r = grow(ccw(ring), over); x, y = centre(r); t = [(p[0] + (x - p[0]) * (1 - cut), p[1] + (y - p[1]) * (1 - cut)) for p in r]; n = len(r); zt = z + h * (1 - cut)
    for i in range(n):
        a, b = r[i], r[(i + 1) % n]
        if cut: m.quad(c, (*a, z), (*b, z), (*t[(i + 1) % n], zt), (*t[i], zt))
        else: m.face(c, [(*a, z), (*b, z), (x, y, z + h)])
    if cut: m.polygon(lid or c, t, zt)
    if soffit: m.polygon(soffit, r, z, up=False)
    return zt
def mansard(m, ring, z, h1, inset, c, h2=0.0, c2=None, over=0.2):
    """steep lower slope h1 high and inset deep all round, above it a low tent h2 high (0: a flat top)"""
    a = grow(ccw(ring), over); b = grow(a, -inset); n = len(a)
    for i in range(n): m.quad(c, (*a[i], z), (*a[(i + 1) % n], z), (*b[(i + 1) % n], z + h1), (*b[i], z + h1))
    if h2: return pyramid(m, b, z + h1, h2, c2 or c, over=0)
    m.polygon(c2 or c, b, z + h1); return z + h1
def dome(m, x, y, z, r, h, c, seg=20, rows=6, drum=0.0, dc=None, ribs=0, rib_c=None, tip=0.0, top=0.0):
    """Dome over a round plan: r radius, h height of the shell (h = r: half a ball), drum: height of the wall under it, top: radius left open for a lantern"""
    if drum: m.lathe(dc or c, x, y, [(r, z), (r, z + drum)], seg); z += drum
    e = math.acos(min(1, top / r)); prof = [(r * math.cos(e * i / rows), z + h * math.sin(e * i / rows)) for i in range(rows + 1)]
    if not top: prof[-1] = (0.0, z + h)
    m.lathe(c, x, y, prof, seg)
    for i in range(ribs):  # raised strips from foot to top
        a = 2 * math.pi * i / ribs; w = 0.02 + 0.10 / r; m.lathe(rib_c or c, x, y, [(p + 0.08, q) for p, q in prof[:-1]] + [(max(prof[-1][0], 0.05), prof[-1][1] + 0.08)], 1, a - w, a + w)
    if tip: m.cyl(rib_c or c, x, y, z + h - 0.1, max(0.12, r * 0.04), tip, 6, 0.03, cap=False)
    return z + h
def cone(m, x, y, z, r, h, c, seg=16, soffit=None): m.lathe(c, x, y, [(r, z), (0.0, z + h)], seg); soffit and m.face(soffit, [(x + r * math.cos(-2 * math.pi * i / seg), y + r * math.sin(-2 * math.pi * i / seg), z) for i in range(seg)]); return z + h
def ring_roof(m, outer, inner, z, h, c, share=0.5, over=0.4, over_in=0.4, seams=0.0, seam_c=None):
    """Roof over wings round a courtyard: outer and inner outline with the same number of corners, corner k of one belonging to corner k of the other; share: where the ridge runs between them.
    seams: metres between the standing seams (0: none)"""
    A, B = grow(outer, over), grow(inner, -over_in); n = len(A); R = [(a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share) for a, b in zip(A, B)]
    for i in range(n):
        j = (i + 1) % n; p = ((*A[i], z), (*A[j], z), (*R[j], z + h), (*R[i], z + h)); q = ((*B[j], z), (*B[i], z), (*R[i], z + h), (*R[j], z + h)); m.quad(c, *p); m.quad(c, *q)
        if seams: _seams(m, seam_c or c, (p, q), max(1, round(math.dist(A[i], A[j]) / seams)))
    return z + h
def ventilator(m, x, y, z, s, h, wall_c, roof_c, yaw=0.0):
    """a small square roof turret with a tent on it"""
    m.box(wall_c, x, y, z, s, s, h, yaw, faces='nesw'); co, si = math.cos(yaw), math.sin(yaw); q = s * 0.62
    pyramid(m, [(x + a * co - b * si, y + a * si + b * co) for a, b in ((-q, -q), (q, -q), (q, q), (-q, q))], z + h, s * 0.45, roof_c, over=0)
