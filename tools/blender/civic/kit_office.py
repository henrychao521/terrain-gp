"""Offices and ministries: plain blocks with one of a few window walls, a ground storey without shops, a flat canopy over the door, and the one or two things each is known by.

A record gives "pieces" (outline and height; the higher one counts where two overlap) and "facades" (measures of a window wall, DEF fills the rest). A wall is drawn only
where the piece is the highest one, and starts on the roof of whatever stands in front of it, so towers on podiums need no further description.
"feats" is the list of special things: canopy, name, portal, arch, folds, fins, eaves, hip, shrine, mast, dome, box, sign, rims, temple, cap.
Walls that no road looks at get flat windows. A record without photos uses the defaults and says so in "how": "default".
"""
import math
from .core import Frame, arch_pane, arch_ring, arch_wall, balustrade, block, ccw, centre, column, flagpole, grow, pediment, pip, ring_band, wall
from .parts_edge import post
from .parts_office import entrance, mix, plant, relief
from .parts_temple import upturned_roof
from .roofs import dome, hip_roof, mansard

DEF = {'floor': 3.6, 'bay': 3.6, 'pier': 0.9, 'sill': 0.95, 'head': 0.55, 'deep': 0.3, 'pv': 0.06, 'mull': 1, 'lead': None, 'ground': 4.2, 'par': 1.1, 'gpier': 0.9, 'gsill': 0.5, 'gbay': 0, 'cope': None, 'blank': False, 'gblank': False, 'lines': None,
       'wall': '#b9b2a6', 'glass': '#3b464c', 'spandrel': None, 'piers': None, 'base': None, 'bar': '#8d9296', 'ribbon': False, 'strips': 5}

def stretches(P, i, fr, cuts):
    """[(u0, u1, z it starts at)] of a wall of piece i: cut where something else stands outside, left out where a higher piece takes over"""
    h = P[i][1]; n = max(1, round(fr.L / 1.2)); out = []
    for j in range(n):
        u = fr.L * (j + 0.5) / n; (x, y, _), (X, Y, _) = fr.at(u, -0.6, 0), fr.at(u, 0.6, 0)
        gone = any(k != i and (H > h + 0.01 or H > h - 0.01 and k < i) and pip(x, y, r) for k, (r, H) in enumerate(P)); lo = max([H for k, (r, H) in enumerate(P) if k != i and pip(X, Y, r)], default=0.0)
        lo = None if gone or lo > h - 0.4 else lo
        if out and out[-1][2] == lo: out[-1][1] = fr.L * (j + 1) / n
        else: out.append([fr.L * j / n, fr.L * (j + 1) / n, lo])
    out = [s for s in out if s[2] is not None]
    for a, b, z in cuts: out = [t for s in out for t in ([s] if s[1] <= a or s[0] >= b or s[2] >= z else [q for q in ([s[0], a, s[2]], [max(a, s[0]), min(b, s[1]), z], [b, s[1], s[2]]) if q[1] - q[0] > 0.05])]
    return out

def rows(k, fr, z0, hi, F, front):
    """a wall whose storeys differ: rows = [z0, z1, window width, sill, head, pilaster stand-out, arched] from the ground up, the same bays in all"""
    m, far = k.near, k.far; L, W, G = fr.L, F['wall'], F['glass']; b = max(1, round(L / F['bay'])); w = L / b; wall(m, fr, 0, L, z0, F['rows'][0][0], W); wall(m, fr, 0, L, F['rows'][-1][1], hi, W); wall(far, fr, 0, L, z0, hi, W)
    [wall(m, fr, 0, L, p[1], q[0], W) for p, q in zip(F['rows'], F['rows'][1:]) if q[0] - p[1] > 0.01]  # blank wall between two rows
    for a, z, ww, sill, head, pv, arched in F['rows']:
        if front: relief(m, fr, 0, L, a, z, 1, b, W, G, sill, head, w - ww, F['deep'], 1, F['bar'], (w - ww) / 2, 0.03, turn=0.03)
        else: wall(m, fr, 0, L, a, z, W); [wall(m, fr, w * (i + 0.5) - ww / 2, w * (i + 0.5) + ww / 2, a + sill, z - head, G, 0.05) for i in range(b)]
        for i in range(b + 1 if pv and front else 0): block(m, fr, max(0, w * i - 0.45), min(L, w * i + 0.45), a, z, W, pv, faces='flr')
        for i in range(b if arched else 0):
            u = w * (i + 0.5); arch_pane(m, fr, u - ww / 2, u + ww / 2, z - head - 0.01, z - head, ww / 2, G, 0.05, 6)
            if front: arch_ring(m, fr, u - ww / 2, u + ww / 2, z - head, ww / 2, W, 0.3, 0.12, 6, 0.12)
        if L > 7: wall(far, fr, 0.8, L - 0.8, a + sill, z - head, mix(W, G, min(1, ww / w * 1.15)), 0.05)

def window_wall(k, fr, lo, hi, F, front):
    """one wall from lo (0: the ground) to hi, near and far"""
    m, far = k.near, k.far; L = fr.L; W, G = F['wall'], F['glass']; za = F['ground'] if lo < 0.1 else lo; zt = hi - F['par']; z0 = k.foot if lo < 0.1 else lo; B = F['base'] or W
    if L < 2.4 or F['blank'] or zt - za < 2.2:
        for q in (m, far): wall(q, fr, 0, L, z0, hi, W)
        return
    if F.get('rows') and lo < 0.1: return rows(k, fr, z0, hi, F, front)
    n = max(1, round((zt - za) / F['floor'])); pr = 0.0 if F['ribbon'] else F['pier']; lead = min(F['lead'] if F['lead'] is not None else pr / 2, L * 0.4); b = max(1, round((L - 2 * lead) / F['bay'])); sp = F['spandrel'] or W; fh = (zt - za) / n
    if front:
        relief(m, fr, 0, L, za, zt, n, b, W, G, F['sill'], F['head'], pr, F['deep'], F['mull'] if b * n < 160 else 0, F['bar'], lead, F['pv'], sp, pc=F['piers'], turn=F['pv'] if pr else 0)
    else:
        wall(m, fr, 0, L, za, zt, W); [wall(m, fr, lead, L - lead, za + fh * i + F['sill'], za + fh * (i + 1) - F['head'], G, 0.05) for i in range(n)]
        if pr: w = (L - 2 * lead + pr) / b; [wall(m, fr, lead + w * i - pr, lead + w * i, za, zt, F['piers'] or W, 0.1) for i in range(1, b)]
    wall(m, fr, 0, L, zt, hi, W)
    if F['lines']: [wall(q, fr, 0, L, za + fh * i + F['sill'] - 0.3, za + fh * i + F['sill'] - 0.1, F['lines'], 0.1) for i in range(n) for q in ((m, far) if L > 18 and n < 7 else (m,))]
    if F['cope']: block(m, fr, 0, L, hi - 0.45, hi, F['cope'], 0.15, faces='f+-')
    if lo < 0.1:
        g = max(1, round(L / (F['gbay'] or max(3.6, F['bay']))))
        if F['gblank']: wall(m, fr, 0, L, z0, za, B)
        elif front: relief(m, fr, 0, L, 0.0, za, 1, g, B, G, F['gsill'], 0.8, F['gpier'], 0.45, 1, F['bar'], turn=0.06); wall(m, fr, 0, L, z0, 0.0, B)
        else: wall(m, fr, 0, L, z0, za, B); w = L / g; [wall(m, fr, w * (i + 0.5) - w * 0.3, w * (i + 0.5) + w * 0.3, 1.0, za - 0.9, G, 0.05) for i in range(g)]
    wall(far, fr, 0, L, za if B != W and lo < 0.1 else z0, hi, W)
    if B != W and lo < 0.1: wall(far, fr, 0, L, z0, za, B)
    if L > 11 or front and L > 7:
        s = min(n, F['strips']); t = (zt - za) / s; full = (fh - F['sill'] - F['head']) / fh * (1 - pr / max(pr + 0.1, (L - 2 * lead) / b)); hgt = min(0.72, 0.45 + 0.05 * (n // s)); c = mix(W, G, min(1, full / hgt))
        [wall(far, fr, max(0.3, lead), L - max(0.3, lead), za + t * i + t * (1 - hgt) * 0.6, za + t * i + t * (1 - hgt) * 0.6 + t * hgt, c, 0.05) for i in range(s)]
        if lo < 0.1 and front and not F['gblank']: wall(far, fr, 0.6, L - 0.6, 0.6, za - 0.8, mix(B, G, 0.65), 0.05)

# ---------- the special things; q: the feature's own values, f: the wall it belongs to
def f_canopy(k, f, q):
    u = q.get('u', f.L / 2); entrance(k.near, f, u, q['w'], q.get('z', 0.0), q['h'], q.get('glass', '#31393d'), q.get('frame', '#8d9296'), q['depth'], q.get('slab', '#c9c5bc'), q.get('thick', 0.45), q.get('posts', 0), q.get('steps', 0), v=q.get('v', 0.08))
    block(k.far, f, u - q['w'] / 2 - 0.8, u + q['w'] / 2 + 0.8, q.get('z', 0) + q['h'] + 0.15, q.get('z', 0) + q['h'] + 0.15 + q.get('thick', 0.45), q.get('slab', '#c9c5bc'), q['depth'], 0.0, faces='flr+')
def f_name(k, f, q):
    u = q.get('u', f.L / 2)
    if q.get('plate'): block(k.near, f, u - q['pw'] / 2, u + q['pw'] / 2, q['z'] - 0.25, q['z'] + q.get('ph', q['h'] + 0.5), q['plate'], q.get('v', 0.3) - 0.06, 0.0)
    k.text(q['text'], f, u, q['z'], q['h'], q.get('c', '#c39a4c'), q.get('v', 0.3), q.get('gap', 0.25), q.get('down', False))
def f_portal(k, f, q):
    """a deep opening cut out of the wall (see cuts in build), glass at its back, a beam with the name across it"""
    a, b, z, d = q['u0'], q['u1'], q['z'], q['deep']; m = k.near; P = f.at; c = q['wall']; D = '#2f3638'
    wall(m, f, a, b, k.foot, z, q.get('glass', D), -d); [wall(m, f, a + (b - a) * i / q['n'] - 0.05, a + (b - a) * i / q['n'] + 0.05, 0, z, '#8d9296', -d + 0.05) for i in range(1, q['n'])]
    m.quad(c, P(a, 0, k.foot), P(a, -d, k.foot), P(a, -d, z), P(a, 0, z)); m.quad(c, P(b, -d, k.foot), P(b, 0, k.foot), P(b, 0, z), P(b, -d, z)); m.quad(mix(c, D, 0.4), P(a, -d, z), P(b, -d, z), P(b, 0, z), P(a, 0, z)); m.quad('#b9b5ad', P(a, 0, 0.02), P(b, 0, 0.02), P(b, -d, 0.02), P(a, -d, 0.02))
    if q.get('beam'): lo, hi = q['beam']; block(m, f, a, b, lo, hi, c, -q.get('bv', 1.2), -q.get('bv', 1.2) - 0.8, faces='f+-')
    wall(k.far, f, a, b, k.foot, z, D, 0.0)
def f_arch(k, f, q):
    """a stone frame with a round head standing in front of the wall, glass inside"""
    u, w, t, sp, d = q['u'], q['w'] / 2, q['t'], q['spring'], q['out']; c = q['c']; m = k.near; seg = q.get('seg', 10)
    for s in (-1, 1): a, b = sorted((u + s * w, u + s * (w + t))); block(m, f, a, b, k.foot, sp, c, d, faces='flr')
    arch_ring(m, f, u - w, u + w, sp, w, c, t, d, seg, d); arch_pane(m, f, u - w, u + w, k.foot, sp, w, q.get('glass', '#31393d'), 0.1, seg); arch_pane(k.far, f, u - w - t, u + w + t, k.foot, sp, w + t, c, 0.08, 6); arch_pane(k.far, f, u - w, u + w, k.foot, sp, w, mix(c, '#31393d', 0.7), 0.14, 5)
    [wall(m, f, u + x - 0.06, u + x + 0.06, 0, sp + w * 0.8, c, 0.16) for x in (-w / 3, w / 3)]
    if q.get('beam'): block(m, f, u - w - 0.2, u + w + 0.2, q['beam'], q['beam'] + q.get('bh', 1.6), c, d + 1.2, 0.1)
def f_folds(k, f, q):
    """upright plates folded like a screen in front of a blank wall"""
    a, b, z0, z1, n, d = (q[i] for i in ('u0', 'u1', 'z0', 'z1', 'n', 'out')); w = (b - a) / n
    for m in (k.near, k.far):
        for i in range(n):
            P, u = f.at, a + w * i; e = q.get('v', 0.12)
            m.quad(q['c'], P(u, e, z0), P(u + w, d, z0), P(u + w, d, z1), P(u, e, z1))
            if m is k.near: m.quad(mix(q['c'], '#6a6862', 0.3), P(u + w, d, z0), P(u + w, e, z0), P(u + w, e, z1), P(u + w, d, z1)); m.face(q['c'], [P(u, e, z1), P(u + w, d, z1), P(u + w, e, z1)])
def f_fins(k, f, q):
    """rows of short upright blades, every other row moved by half a step"""
    a, b, z0, z1, n, r = (q[i] for i in ('u0', 'u1', 'z0', 'z1', 'n', 'rows')); w, h = (b - a) / n, (z1 - z0) / r
    for i in range(r):
        block(k.near, f, a, b, z0 + h * i - 0.12, z0 + h * i + 0.12, q['c'], 0.25, faces='f+')
        for j in range(n): u = a + w * (j + (0.3 if i % 2 else 0.75)); block(k.near, f, u - q['w'] / 2, u + q['w'] / 2, z0 + h * i + 0.12, z0 + h * (i + 1) - 0.12, q['c'], q['out'], 0.1, faces='flr')
    n = max(3, n // 5); w = (b - a) / n; [wall(k.far, f, a + w * (j + 0.3), a + w * (j + 0.8), z0, z1, q['c'], 0.1) for j in range(n)]
def f_eaves(k, f, q):
    """a flat roof slab whose four corners turn up like the bow of a boat. ring: its corners; over: how far it stands out; lift: rise at the corners"""
    R = [tuple(p) for p in q['ring']]; n = len(R); z, t, up, reach = q['z'], q['thick'], q['lift'], q['reach']; I = grow(R, -q['inner']); N = q.get('seg', 4)
    for m, N in ((k.near, q.get('seg', 4)), (k.far, 1)):
        C = [(p[0] + (p[0] - g[0]) / math.dist(p, g) * q.get('push', 0), p[1] + (p[1] - g[1]) / math.dist(p, g) * q.get('push', 0)) for p, g in zip(R, I)]
        for i in range(n):
            (ax, ay), (bx, by) = R[i], R[(i + 1) % n]; (cx, cy), (dx, dy) = I[i], I[(i + 1) % n]; L = math.dist(R[i], R[(i + 1) % n]); s = reach / L; T = [s * j / N for j in range(N + 1)]; T += [1 - v for v in T[::-1]]
            W = [max(0, 1 - min(v, 1 - v) / s) ** 2 for v in T]; T_ = [C[i] if v < 0.5 else C[(i + 1) % n] for v in T]; Z = [R[i] if v < 0.5 else R[(i + 1) % n] for v in T]
            E = [(ax + (bx - ax) * v + (c[0] - r[0]) * w, ay + (by - ay) * v + (c[1] - r[1]) * w, z + up * w) for v, w, c, r in zip(T, W, T_, Z)]; J = [(cx + (dx - cx) * v, cy + (dy - cy) * v, z) for v in T]
            for p, e, g, h in zip(E, E[1:], J, J[1:]):
                m.quad(q['c'], (p[0], p[1], p[2] - t), (e[0], e[1], e[2] - t), e, p); m.quad(q['top'], p, e, h, g)
                if m is k.near: m.quad(q['under'], (*g[:2], z - t), (*h[:2], z - t), (e[0], e[1], e[2] - t), (p[0], p[1], p[2] - t))
        m.polygon(q['top'], I, z)
        if m is k.near: m.polygon(q['under'], I, z - t, up=False)
    for x, y in q.get('columns') or []: k.near.cyl(q['c'], x, y, k.foot, q['r'], z - t - k.foot, 10, cap=False); k.far.box(q['c'], x, y, k.foot, q['r'] * 2, q['r'] * 2, z - t - k.foot, faces='nesw')
def f_hip(k, f, q):
    for m in (k.near, k.far): hip_roof(m, f, 0, f.L, -q['d'], 0, q['z'], q['h'], q['c'], q.get('over', 0.8), seams=q.get('seams', 0) if m is k.near else 0, seam_c=q.get('seam_c'), soffit=q.get('soffit'))
def f_shrine(k, f, q):
    """a temple hall by rule: on every wall of piece 0 that a street looks at red pilasters on a stone foot under a painted beam, leaf doors in the middle of the longest one, stone lattice windows in the other bays; more storeys
    have a skirt of tiles between them; over the rectangle of its own piece (f, d deep) a hollow roof of tiles with turned-up corners and swallow tails"""
    m, far = k.near, k.far; r = q['walls']; W, S, R, B, D, T = (q['c'][c] for c in ('wall', 'stone', 'post', 'beam', 'door', 'tile')); e = q['z']; n = max(1, round(e / 4.6)); H = e / n
    F = [(i, Frame(r[i], r[(i + 1) % len(r)])) for i in q['front']]; F = [(i, g) for i, g in F if g.L > 3.0]; main = max(F, key=lambda t: t[1].L)[0] if F else -1
    for i, g in F:
        L = g.L; b = max(1, round(L / 3.4)); b += 1 - b % 2; w = L / b; lo = max(0.0, *(k.ground(*g.at(u, 0.3)[:2]) for u in (0.2, L / 2, L - 0.2)))
        for j in range(n):
            z0, z1 = (lo if j == 0 else H * j + 0.55), H * (j + 1) - 0.15
            if z1 - z0 < 2.0: continue
            wall(m, g, 0, L, z1 - 0.55, z1, B, 0.11); wall(m, g, 0, L, z1 - 0.66, z1 - 0.55, T, 0.15); wall(m, g, 0, L, k.foot if j == 0 else z0, z0 + 0.7, S, 0.03)
            for a in range(b + 1): u = min(max(w * a, 0.17), L - 0.17); block(m, g, u - 0.17, u + 0.17, k.foot if j == 0 else z0, z1 - 0.66, R, 0.2, faces='flr' if j == 0 else 'f')
            for a in range(b):
                u = w * (a + 0.5); door = i == main and j == 0 and abs(a - b // 2) <= (1 if b > 3 else 0); ww = w - 0.9 if door else min(1.7, w - 1.3)
                if ww < 0.7: continue
                if door:
                    h = min(z0 + 2.9, z1 - 0.8); wall(m, g, u - ww / 2 - 0.12, u + ww / 2 + 0.12, z0, h + 0.12, S, 0.07); wall(m, g, u - ww / 2, u + ww / 2, z0 + 0.15, h, D, 0.11); wall(m, g, u - 0.03, u + 0.03, z0 + 0.15, h, W, 0.15); wall(far, g, u - ww / 2, u + ww / 2, z0, h, D, 0.06)
                else:
                    h = min(z0 + 2.5, z1 - 0.9); j == 0 and wall(m, g, u - ww / 2 - 0.12, u + ww / 2 + 0.12, z0 + 0.88, h + 0.12, S, 0.07); wall(m, g, u - ww / 2, u + ww / 2, z0 + 1.0, h, D, 0.11); c = max(2, round(ww / 0.34)) if j == 0 else 1; [wall(m, g, u - ww / 2 + ww * (t + 0.5) / c - 0.05, u - ww / 2 + ww * (t + 0.5) / c + 0.05, z0 + 1.0, h, S, 0.15) for t in range(c)]
            wall(far, g, 0, L, z1 - 0.6, z1, B, 0.05)
    for j in range(1, n):  # the skirts of tiles
        O = grow(r, q['skirt']); z = H * j
        for x in (m, far):
            for a in range(len(r)): p, t, g, h = r[a], r[(a + 1) % len(r)], O[a], O[(a + 1) % len(r)]; x.quad(T, (*g, z - 0.05), (*h, z - 0.05), (*t, z + 0.5), (*p, z + 0.5)); x is m and x.quad(R, (*p, z - 0.05), (*t, z - 0.05), (*h, z - 0.05), (*g, z - 0.05))
    v = q.get('over', 0.8); G = dict(over=v, gable=0.45, inset=min(q['d'] / 2 + v, f.L * 0.22) , lift=0.7, flare=0.15, bow=0.35)
    at = len(m.f), len(far.f)
    upturned_roof(m, f, 0, f.L, -q['d'], 0, e, q['h'], q['tint'], nu=8, nt=3, mat='tile_orange', ridge=q['ridge'], rw=0.3, rh=0.6, corner=0.3, tail=0.9, edge=T, eh=0.18, soffit=R, gable_c=W, **G); upturned_roof(far, f, 0, f.L, -q['d'], 0, e, q['h'], T, nu=2, nt=2, ns=2, ridge=None, gable_c=W, **G)
    up = (q["h"] + 0.4) / (max(p[2] for o in m.f[at[0]:] for p in o[1]) - e)  # the ridge at the height of the data, the swallow tails at most 0.4 m over it
    for x, a in zip((m, far), at): x.f[a:] = [(*o[:1], [(p[0], p[1], e + (p[2] - e) * (up if p[2] > e else 1)) for p in o[1]], *o[2:]) for o in x.f[a:]]
def f_mast(k, f, q):
    """a lattice mast seen from below: a slender tapering body in red and white with platforms"""
    x, y = q['at']; z, h, r, n = q['z'], q['h'], q['r'], q['n']
    for m in (k.near, k.far):
        for i in range(n): a, b = r * (1 - 0.8 * i / n), r * (1 - 0.8 * (i + 1) / n); m.cyl(q['c'][i % len(q['c'])], x, y, z + h * i / n, a, h / n, 4 if m is k.far else 6, b, cap=i == n - 1)
    if q.get('foot'): k.near.cyl(q['foot'], x, y, z - q['fh'], q['fr'], q['fh'], 12); k.far.cyl(q['foot'], x, y, z - q['fh'], q['fr'], q['fh'], 6)
def f_dome(k, f, q): [dome(m, *q['at'], q['z'], q['r'], q['h'], q['c'], s, r, q.get('drum', 0)) for m, s, r in ((k.near, 14, 4), (k.far, 8, 2))]
def f_turn(k, f, q):
    """a body of revolution: tower, tank"""
    k.near.lathe(q['c'], *q['at'], [tuple(p) for p in q['profile']], 18); k.far.lathe(q['c'], *q['at'], [tuple(p) for p in q['profile']], 8)
def f_post(k, f, q):
    for m in (k.near, k.far): m.box(q['c'], *q['at'], q['z0'], q.get('d', 0.4), q['w'], q['z1'] - q['z0'], q.get('yaw', 0.0), faces='nesw')
def f_box(k, f, q): [m.prism(q['c'], ccw([tuple(p) for p in q['ring']]), q['z0'], q['z1'], top=q.get('top', q['c'])) for m in (k.near, k.far)]
def f_strip(k, f, q):
    for m in (k.near, k.far): block(m, f, q['u'] - q['w'] / 2, q['u'] + q['w'] / 2, q['z0'], q['z1'], q['c'], q.get('v', 0.3), faces=q.get('faces', 'flr+-'))
def f_panes(k, f, q):
    """a glazed field with bars, laid over a wall"""
    a, b, z0, z1 = q['u0'], q['u1'], q['z0'], q['z1']; v = q.get('v', 0.12); wall(k.near, f, a, b, z0, z1, q['glass'], v); wall(k.far, f, a, b, z0, z1, q['glass'], v)
    [wall(k.near, f, a + (b - a) * i / q['nx'] - 0.07, a + (b - a) * i / q['nx'] + 0.07, z0, z1, q['c'], v + 0.05) for i in range(q['nx'] + 1)]; [wall(k.near, f, a, b, z0 + (z1 - z0) * i / q['ny'] - 0.07, z0 + (z1 - z0) * i / q['ny'] + 0.07, q['c'], v + 0.06) for i in range(q['ny'] + 1)]
def f_sign(k, f, q):
    """a low name wall in the yard, from a to b"""
    a, b = q['a'], q['b']; g = Frame(a, b, k.ground((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)); h = q['h']
    for m in (k.near, k.far): block(m, g, 0, g.L, -0.4, h, q['c'], 0.0, -q.get('t', 0.6), faces='flrb+')
    if q.get('text'): k.text(q['text'], g, g.L * q.get('at', 0.5), q['z'], q['lh'], q.get('tc', '#dcd8cf'), 0.06, q.get('gap', 0.25), q.get('down', False))
    k.solid([g.at(0, 0)[:2], g.at(g.L, 0)[:2], g.at(g.L, -q.get('t', 0.6))[:2], g.at(0, -q.get('t', 0.6))[:2]], h)

def f_rims(k, f, q):
    """cornices and string courses all round an outline: [z0, z1, stand-out, colour, also in the far mesh]"""
    r = [tuple(p) for p in q['ring']]
    for z0, z1, out, c, both in q['bands']: [ring_band(m, r, z0, z1, c, out) for m in ((k.near, k.far) if both else (k.near,))]
def f_temple(k, f, q):
    """giant columns on a plinth before a wall, a beam over them and a gable on top, with a porch on two columns below"""
    c, n, z0, z1, r, d = q['c'], q['n'], q['z0'], q['z1'], q['r'], q['out']; L = f.L
    block(k.near, f, 0, L, k.foot, z0, c, d, faces='flr+'); block(k.far, f, 0, L, k.foot, q['zb'], c, d, faces='flr+')
    for i in range(n): u = r * 1.3 + (L - 2.6 * r) * i / (n - 1); x, y, _ = f.at(u, d - r * 1.3, 0); column(k.near, x, y, z0, z1, r, c, 8)
    block(k.near, f, 0, L, z1, q['zb'], c, d, faces='flr+-')
    for m in (k.near, k.far):
        band_ = f.at; a, b, t = band_(-0.7, d + 0.7, q['zb']), band_(L + 0.7, d + 0.7, q['zb']), band_(L / 2, d + 0.7, q['zb'] + q['h']); A, B, T = band_(-0.7, -q['back'], q['zb']), band_(L + 0.7, -q['back'], q['zb']), band_(L / 2, -q['back'], q['zb'] + q['h'])
        m.face(c, [a, b, t]); m.quad(q['roof'], b, B, T, t); m.quad(q['roof'], A, a, t, T); m.quad(c, A, B, b, a)
    pediment(k.near, f, -0.7, L + 0.7, q['zb'] + 0.02, q['h'], c, d + 1.0, rim=0.5)
    p = q['porch']; u, w, g, h = L / 2, p['w'] / 2, p['depth'] + d, p['h']
    for m in (k.near, k.far): block(m, f, u - w, u + w, h, h + p['t'], c, g, d, faces='flr+-')
    for s in (-1, 1): x, y, _ = f.at(u + s * (w - 0.7), g - 0.7, 0); column(k.near, x, y, k.foot, h, 0.42, c, 8); k.far.box(c, x, y, k.foot, 0.7, 0.7, h - k.foot, faces='nesw')
    wall(k.near, f, u - w + 0.6, u + w - 0.6, 0.0, h - 0.5, '#33383a', d + 0.04)
    pf = Frame(f.at(u - w, g - 0.25, 0)[:2], f.at(u + w, g - 0.25, 0)[:2]); balustrade(k.near, pf, 0, pf.L, h + p['t'], 1.0, c, step=0.55)
def f_cap(k, f, q): [mansard(m, [tuple(p) for p in q['ring']], q['z'], q['h'], q['inset'], q['c'], over=0) for m in (k.near, k.far)]

def build(k, rec, o):
    P = [(ccw([tuple(p) for p in q['ring']]), q['h']['v']) for q in rec['pieces']]; m, far = k.near, k.far; Q = rec['pieces']; colours = k.v('colours'); FC = {n: {**DEF, **colours, **v['v']} for n, v in (rec.get('facades') or {}).items()}; feats = [q['v'] for q in rec.get('feats') or []]; RF = colours.get('roof', '#918e87')
    for i, (r, h) in enumerate(P):
        E = Q[i].get('edges') or {}; front = (Q[i].get('front') or {'v': []})['v']; F0 = FC.get(Q[i].get('facade', 'main')) or {**DEF, **colours}
        for e in range(len(r)):
            a, b = r[e], r[(e + 1) % len(r)]
            if math.dist(a, b) < 0.3: continue
            fr = Frame(a, b); name = E.get(str(e)); F = {**F0, 'blank': True} if name == 'blank' else FC[name] if name else F0
            for u0, u1, lo in stretches(P, i, fr, [(q['u0'], q['u1'], q['z']) for q in feats if q['kind'] == 'portal' and q.get('piece', 0) == i and q['edge'] == e]): window_wall(k, fr.sub(u0, u1), lo, h, F, e in front)
        if Q[i].get('roof', True):
            for q in (m, far): q.polygon(RF, r, h - 0.02)
    pl = k.v('plant', 0)
    if pl:
        i = max(range(len(P)), key=lambda j: P[j][1]); r, h = P[i]; L = max((Frame(a, b) for a, b in zip(r, r[1:] + r[:1])), key=lambda f: f.L); yaw = math.atan2(L.d[1], L.d[0])
        for q in (m, far): plant(q, r, h - 0.02, colours.get('plant', mix(colours.get('wall', DEF['wall']), '#8b8a86', 0.4)), pl, 0.12, (0.5, 0.5), RF, yaw)
    for q in feats:
        r = P[q.get('piece', 0)][0]; e = q.get('edge', 0); globals()['f_' + q['kind']](k, Frame(r[e % len(r)], r[(e + 1) % len(r)]), q)
