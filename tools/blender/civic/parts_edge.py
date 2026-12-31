"""The edge of a school, a campus or an office yard as seen from the road: walls, railings, hedges, gate posts, name walls, palms.

Walls and gates stand along a LINE of the map, not on an outline, and the ground under them is not level: runs(k, line) cuts the line into pieces and gives a Frame
for each with its own height. A line has no inside: its frames look to the RIGHT of the direction it is drawn in; what must be seen from both sides draws both.
Guard posts, cameras, barriers and sliding gates are left out on purpose: an opening is simply open.
"""
import math
from .core import Frame, block, band, wall

GREEN = '#4f6b3a'

def cut(line, gaps):
    """the line without the openings [(x, y, width), ...]: a list of shorter lines"""
    out = [[tuple(p[:2]) for p in line]]
    for gx, gy, w in gaps or ():
        new = []
        for ln in out:
            s = 0; best = None
            for a, b in zip(ln, ln[1:]):  # the nearest point of the line to the opening
                L = math.dist(a, b) or 1e-9; f = min(1, max(0, ((gx - a[0]) * (b[0] - a[0]) + (gy - a[1]) * (b[1] - a[1])) / L / L)); d = math.hypot(a[0] + (b[0] - a[0]) * f - gx, a[1] + (b[1] - a[1]) * f - gy)
                if best is None or d < best[0]: best = (d, s + f * L)
                s += L
            if best is None or best[0] > w: new.append(ln); continue
            for lo, hi in ((0, best[1] - w / 2), (best[1] + w / 2, s)):
                if hi - lo > 0.3: new.append(piece(ln, lo, hi))
        out = new
    return out
def piece(ln, lo, hi):
    out = []; s = 0
    for a, b in zip(ln, ln[1:]):
        L = math.dist(a, b); at = lambda q: (a[0] + (b[0] - a[0]) * (q - s) / L, a[1] + (b[1] - a[1]) * (q - s) / L)
        if L > 1e-9 and s + L > lo and s < hi:
            if not out: out.append(at(max(lo, s)))
            out.append(at(min(hi, s + L)))
        s += L
    return out
def runs(k, line, step=12.0, gaps=()):
    """frames along a line of the map, at most step metres long, each on the ground under it (the lower of its ends)"""
    for ln in cut(line, gaps):
        for a, b in zip(ln, ln[1:]):
            L = math.dist(a, b); n = max(1, math.ceil(L / step))
            if L < 0.05: continue
            for i in range(n): p, q = [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for f in (i / n, (i + 1) / n)]; yield Frame(p, q, min(k.ground(*p), k.ground(*q)))

def rail(m, fr, u0, u1, z0, z1, c, v=0.0, step=0.5, w=0.05, bars=True):
    """an iron railing: two rails and a flat bar every step metres, seen from both sides; phones get the rails only"""
    for z in (z0 + 0.12, z1 - 0.12): wall(m, fr, u0, u1, z - 0.03, z + 0.03, c, v + 0.02); m.quad(c, fr.at(u1, v - 0.02, z - 0.03), fr.at(u0, v - 0.02, z - 0.03), fr.at(u0, v - 0.02, z + 0.03), fr.at(u1, v - 0.02, z + 0.03))
    if bars:
        n = max(1, round((u1 - u0) / step))
        with m.fine():
            for i in range(n + 1): a = u0 + (u1 - u0) * i / n; wall(m, fr, a - w / 2, a + w / 2, z0, z1, c, v); m.quad(c, fr.at(a + w / 2, v - 0.01, z0), fr.at(a - w / 2, v - 0.01, z0), fr.at(a - w / 2, v - 0.01, z1), fr.at(a + w / 2, v - 0.01, z1))
def fence(k, line, low=0.8, top=1.9, c='#a89f92', rc='#5f6664', post=3.0, pw=0.4, t=0.22, pc=None, cope=None, gaps=(), step=0.5, far=True):
    """Low wall, posts and iron rails (top <= low: a plain wall). post 0: no posts"""
    for fr in runs(k, line, gaps=gaps):
        m = k.near; L = fr.L; h = max(low, top) if top <= low else low; pc_ = pc or c; e = 0.35
        block(m, fr, 0, L, -e, h, c, t / 2, -t / 2, top=cope or c, faces='fb+lr')
        if cope: block(m, fr, 0, L, h, h + 0.08, cope, t / 2 + 0.06, -t / 2 - 0.06, faces='fb+-')
        if post:
            n = max(1, round(L / post))
            for i in range(n + 1 if L > 1.5 else 1): a = min(max(L * i / n, pw / 2), max(L - pw / 2, pw / 2)); block(m, fr, a - pw / 2, a + pw / 2, -e, max(top, h) + 0.1, pc_, t / 2 + 0.07, -t / 2 - 0.07, top=cope or pc_, faces='fblr+')
        if top > low: rail(m, fr, 0, L, low, top, rc, step=step)
        if far:
            wall(k.far, fr, 0, L, -e, h, c); k.far.quad(c, fr.at(L, -0.05, -e), fr.at(0, -0.05, -e), fr.at(0, -0.05, h), fr.at(L, -0.05, h))
def hedge(k, line, h=1.1, t=0.9, c=GREEN, gaps=(), far=True):
    """a clipped hedge: a green body with a paler, uneven top"""
    for fr in runs(k, line, 4.0, gaps):
        for m in (k.near, k.far)[:1 + far]: block(m, fr, 0, fr.L, -0.3, h, c, t / 2, -t / 2, top='#5d7a44', faces='fblr+' if m is k.near else 'fb+')
def post(m, x, y, z, w, h, c, yaw=0.0, cap=None, d=None, plinth=None):
    """a square gate post w wide (d deep) and h high, with a cap slab and a plinth"""
    d = d or w; m.box(c, x, y, z - 0.4, w, d, h + 0.4, yaw)
    if plinth: m.box(plinth, x, y, z - 0.4, w + 0.16, d + 0.16, 0.85, yaw, faces='nesw+')
    if cap: m.box(cap, x, y, z + h, w + 0.18, d + 0.18, 0.16, yaw)
def palm(k, x, y, h=16.0, r=0.28, s=0.0, crown=3.3, far=True):
    """A royal palm: pale grey trunk, the green shaft under the crown, a head of arching fronds. s (0..1) turns and varies it"""
    z = k.ground(x, y); m = k.near; T, G, F = '#a49d91', '#7f9a56', '#58753c'; hs = h * 0.84; h2 = h * 0.94
    m.lathe((T, T, G), x, y, [(r * 1.25, z - 0.2), (r * 1.1, z + hs * 0.45), (r * 0.72, z + hs), (r * 0.45, z + h2)], 5, turn=s * 6)
    n = 10
    for i in range(n):
        a = 2 * math.pi * (i + s) / n; up = (0.9, 0.35, 0.6)[i % 3]; co, si = math.cos(a), math.sin(a); w = 0.34; P = lambda q, zz, b: (x + co * q - si * b, y + si * q + co * b, z + zz)
        m.face(F, [P(0.05, h2, 0), P(crown * 0.55, h2 + up, w), P(crown * 0.62, h2 + up + 0.14, 0), P(crown * 0.55, h2 + up, -w)][::-1]); m.face('#48612f', [P(0.05, h2, 0), P(crown * 0.55, h2 + up, w), P(crown * 0.62, h2 + up + 0.14, 0), P(crown * 0.55, h2 + up, -w)])
        tip = P(crown, h2 + up - 1.35, 0); m.face(F, [P(crown * 0.55, h2 + up, w), tip, P(crown * 0.55, h2 + up, -w), P(crown * 0.62, h2 + up + 0.14, 0)][::-1]); m.face('#48612f', [P(crown * 0.55, h2 + up, w), tip, P(crown * 0.55, h2 + up, -w)])
    if far:
        f = k.far; f.lathe(T, x, y, [(r, z), (r * 0.7, z + h2)], 3); f.lathe(F, x, y, [(crown * 0.8, z + h2 - 0.5), (0.0, z + h + 0.5)], 4); f.lathe('#48612f', x, y, [(0.0, z + h2), (crown * 0.8, z + h2 - 0.5)], 4)
def lantern(m, x, y, z, s, c, glass='#d9d6c4', seg=8):
    """the bronze lamp on a gate post: a glass drum under a wide lid"""
    m.lathe((c, glass, c, c, c), x, y, [(s * 0.55, z), (s * 0.5, z + s * 0.12), (s * 0.44, z + s * 0.5), (s * 0.78, z + s * 0.52), (s * 0.62, z + s * 0.72), (0.0, z + s * 0.95)], seg)

# ---------- gates, one function a kind; each leaves its opening free down to the ground
def gate_posts(k, at, az, width, h=2.6, w=0.9, c='#a89f92', cap=None, plinth=None, name=None, tc='#c9a84e', solid=True, lamp=None):
    """Two posts beside an opening width metres wide; az: the bearing the gate looks to. name: (text, letter height) written down the right post"""
    a = math.radians(az); n = (math.sin(a), math.cos(a)); d = (-n[1], n[0]); fr = Frame((at[0] - d[0] * 30, at[1] - d[1] * 30), (at[0] + d[0] * 30, at[1] + d[1] * 30)); out = []
    for s in (-1, 1):
        x, y, _ = fr.at(30 + s * (width / 2 + w / 2)); z = k.ground(x, y); post(k.near, x, y, z, w, h, c, fr.yaw, cap, plinth=plinth); k.far.box(c, x, y, z - 0.4, w - 0.1, w - 0.1, h + 0.4, fr.yaw, faces='nesw+'); out.append((x, y, z))
        if lamp: lantern(k.near, x, y, z + h + (0.16 if cap else 0), w * 0.8, lamp)
        if solid: q = w / 2; k.solid([fr.at(30 + s * (width / 2 + w / 2) + p * q, r * q)[:2] for p, r in ((-1, 1), (1, 1), (1, -1), (-1, -1))], h)
    if name: k.text(name[0], Frame(fr.at(0, w / 2), fr.at(60, w / 2), out[1][2]), 30 + width / 2 + w / 2, h - 0.3, name[1], tc, down=True)
    return fr, out
def name_wall(k, a, b, h, c, name=None, lh=0.5, t=0.5, cap=None, tc='#c9a84e', z=None):
    """a low wall with the name on it, from a to b (a on the left)"""
    fr = Frame(a, b, min(k.ground(*a), k.ground(*b))); block(k.near, fr, 0, fr.L, -0.4, h, c, 0, -t, faces='fblr+'); block(k.far, fr, 0.05, fr.L - 0.05, -0.4, h, c, -0.05, -t, faces='fb+')
    if cap: block(k.near, fr, -0.1, fr.L + 0.1, h, h + 0.12, cap, 0.1, -t - 0.1, faces='fblr+-')
    if name: k.text(name, fr, fr.L / 2, (z if z is not None else (h - lh) / 2), lh, tc)
    return fr
