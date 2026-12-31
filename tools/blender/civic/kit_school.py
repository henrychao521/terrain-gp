"""One school out of data/civic/schools.json: all its buildings, the wall round the ground with its gates, running track and courts.

A school has 5 to 20 buildings and may cost 6,000 triangles, so the money goes where a road sees it: every wall first gets its flat version, then the walls are
made better in the order of "see" (how much road sees them) as long as there is room; the fence and the lines of the track in the same way. campus() is also used by
the models of single schools (建國中學, 北一女, 中山女高, 老松國小), which leave out the building they make themselves.
"""
import math
from .core import Frame, Mesh, area, block, centre, flagpole, grow, parapet, pip, val, wall
from . import parts_school as S

POOL = [  # wall, trim and pillars, rail of the corridor, inner wall: fact sheet, colours of the decades (estimate)
    ('#d5d4cd', '#b9b9b4', '#cdccc5', '#c9c8bf'), ('#d2cfc3', '#c3b9a4', '#cfc6b2', '#cdc9bb'), ('#cdb99d', '#b8a588', '#d8cfbd', '#d0c9b8'), ('#d9d5c9', '#a8a9a1', '#d4d1c6', '#c4c6bd'),
    ('#cdbfa5', '#a89880', '#d6ccb6', '#cbc5b4'), ('#d5d4cd', '#a9aba8', '#8fb09a', '#c6cbc2'), ('#b98f7c', '#c9c6be', '#c4a08e', '#d0c7ba'), ('#c9c6be', '#8e9aa3', '#c9c6be', '#bfc3c0')]
ROOF = ['#8f8d87', '#8a8b84', '#6f8f7c', '#7d8c80', '#96908a']; FENCES = [('rail', '#a39e95', '#3a4a42'), ('rail', '#b3a48c', '#33383a'), ('rail', '#9c7a68', '#3b3f40'), ('rail', '#bdbab0', '#8f9698'), ('rail', '#8f8b82', '#4a6a5c'), ('wall', '#b9b4a8', '#8f8b82')]
GLASS_, FRAME_ = '#3a444a', '#d3d5d3'

def colours(k, name=''):
    g = lambda q, d: k.v('look.' + q, d); w, t, r, i = k.pick(POOL, 'walls'); own = k.v('look.wall', None) is not None; f = k.pick(FENCES, 'fence')
    return dict(wall=g('wall', w), trim=g('trim', t), rail=g('corridor', g('wall', w) if own else r), inner=g('inner', i), roof=g('roof', k.pick(ROOF, 'roof')), glass=GLASS_, frame=g('frame', FRAME_), fence=g('fence', f[0]), fence_c=g('fence_c', f[1]), rail_c=g('rail_c', f[2]), fence_h=g('fence_h', 1.9), post_fence_c=g('post_fence_c', None),
                gate=g('gate', k.pick(['B', 'C', 'C', 'B', 'A'], 'gate')), gate_c=g('gate_c', '#d5d3ca'), post_c=g('post_c', k.pick(['#8a5a4c', '#a39e95', '#7c4038', '#b8ae9c', '#6d6a66'], 'posts')), gate_w=g('gate_w', 7.0), gate_h=g('gate_h', 4.6), track=g('track_c', '#a14634'), field=g('field_c', k.pick(['#6f7f55', '#7a8558', '#8c7d5e', '#67805a'], 'field')))
def building(m, p, ring, z, Z, C, lv, seed=0):
    """one building. lv(i): how good wall i is (0 flat .. 3); z foot, Z floor of the ground storey"""
    h, fl, n, use = val(p, 'h'), val(p, 'storeys'), len(ring), p.get('use', 'class'); top = Z + h; w = val(p, 'colour', C['wall']) if 'colour' in p else C['wall']; pa = 1.0 if h > 6 and use in ('class', 'hall') else 0.0
    cc = area([tuple(q) for q in ring]); side, fh = p.get('sides', 'b' * n), (h - pa) / fl
    if use == 'roof':  # a roof on posts over a court
        r = ring; m.prism('#c9ccc9', r, top - 0.7, top, top='#aab1b0', under='#b9bdbb')
        for i in range(n):
            f = Frame(r[i], r[(i + 1) % n]); q = max(1, round(f.L / 8))
            for j in range(q): x, y, _ = f.at(f.L * j / q + 0.3, -0.3); m.box('#9aa19f', x, y, z, 0.35, 0.35, top - 0.7 - z, f.yaw, faces='nesw')
        return
    if use == 'stage' and h > 2.8:
        fr = [Frame(ring[i], ring[(i + 1) % n]) for i in range(n)]; best = p.get('front'); S.stage(m, ring, best if best is not None else max(range(n), key=lambda i: fr[i].L), Z, h, w, C['trim']); return
    for i in range(n):
        f = Frame(ring[i], ring[(i + 1) % n]); L = f.L; d = lv(i); s = side[i]
        if L < 0.02: continue
        if s == 'c' and L > 6: S.class_side(m, f, 0, L, z, top, fl, w, C['glass'], C['frame'], fh=fh, pier_c=C['trim'] if seed % 3 == 0 else w, detail=d, ac='#c3c6c4' if d > 2 and seed % 4 else None, ground_z=Z, seed=seed + i)
        elif s == 'o' and L > 6: S.corridor_side(m, f, 0, L, z, top, fl, w, C['rail'], C['inner'], C['glass'], fh=fh, col_c=C['trim'] if seed % 3 == 0 else w, detail=d, ground_z=Z)
        elif s == 's': S.stair_side(m, f, 0, L, z, top, fl, w, C['glass'], C['trim'], Z, fh, d)
        elif s == 'b' and use == 'hall': S.hall_side(m, f.sub(0, None, 0) if Z == 0 else f, 0, L, z, top, w, C['trim'], C['glass'], d)
        elif s == 'b': wall(m, f, 0, L, z, top, w); L > 3 and h > 2.6 and wall(m, f, L * 0.2, L * 0.8, Z + 1.0, Z + 2.2, C['glass'], 0.05)
        else:
            S.end_side(m, f, 0, L, z, top, fl, w, C['glass'], fh, Z, d > 0); g = [Frame(ring[j % n], ring[(j + 1) % n]) for j in (i - 1, i + 1)]
            if 0.8 < L < 7 and use == 'class' and any(0.82 < f.d[0] * q.d[0] + f.d[1] * q.d[1] < 0.9995 and q.L < 9 for q in g):  # part of a round wall: bands of windows run on through it
                for j in range(fl): a = Z + fh * j + 1.0; wall(m, f, 0, L, a, a + 1.5, C['glass'], 0.03)
    holes = p.get('holes') or []
    for q in holes:  # courtyards: walls with rows of windows
        q = [tuple(v) for v in q]
        for a, b in zip(q, q[1:] + q[:1]): f = Frame(b, a); S.corridor_side(m, f, 0, f.L, z, top, fl, w, C['rail'], C['inner'], C['glass'], fh=fh, detail=0, ground_z=Z) if f.L > 6 else wall(m, f, 0, f.L, z, top, w)
    if pa:
        t = 0.25; I = grow(ring, -t)
        for i in range(n): a, b, q, r = ring[i], ring[(i + 1) % n], I[i], I[(i + 1) % n]; m.quad(C['trim'], (*a, top), (*b, top), (*r, top), (*q, top)); math.dist(a, b) > 1.5 and m.quad(w, (*r, top - pa), (*q, top - pa), (*q, top), (*r, top))
        m.polygon(C['roof'], ring, top - pa, holes)
    else: m.polygon(C['roof'], ring, top, holes)
def houses(m, p, ring, top, C, tank=True, seed=0):
    """What stands on the roof: the heads of the stairs, over the stairs the outline shows, else at the ends of the long side (a rule, not a measurement), and a pair of steel water tanks"""
    n = len(ring); side = p.get('sides', ''); fr = [Frame(ring[i], ring[(i + 1) % n]) for i in range(n)]; at = [(fr[i], 0.0, fr[i].L) for i in range(n) if side[i:i + 1] == 's'][:3]; w = val(p, 'colour', C['wall']) if 'colour' in p else C['wall']; hs = 2.7
    if not at:
        i = max(range(n), key=lambda j: (side[j:j + 1] == 'c', fr[j].L)); f = fr[i]
        if f.L < 24: return top
        at = [(f, 0.3, 4.8), (f, f.L - 4.8, f.L - 0.3)][:2 if f.L > 46 else 1]
    done = top
    for j, (f, a, b) in enumerate(at):
        q = [f.at(a, -5.4)[:2], f.at(b, -5.4)[:2], f.at(b, -0.02)[:2], f.at(a, -0.02)[:2]]
        if not all(pip(*z, ring) for z in (f.at(a + 0.3, -5.0)[:2], f.at(b - 0.3, -5.0)[:2])): continue
        m.prism(w, q[::1] if area(q) > 0 else q[::-1], top - 1.0, top + hs, top=C['roof']); done = top + hs
        if tank and j == seed % 2:
            x, y, _ = f.at((a + b) / 2, -2.7)
            for s in (-0.85, 0.85): tx, ty = x + f.d[0] * s, y + f.d[1] * s; m.cyl('#c2c7c9', tx, ty, top + hs + 0.35, 0.7, 1.5, 8); m.cyl('#8f9698', tx, ty, top + hs, 0.55, 0.35, 6, cap=False)
            done = top + hs + 1.85
    return done

LIGHT = {'s_r4730350': 5380, 's_r4648688': 5700}  # many corners: these two would be over 50 KB, so the walls that are seen least stay plain
def campus(k, rec, skip=(), near_max=4900, far_max=295, gates=True, name=None, C=None, fence_bars=True):
    """builds everything of the record except the parts in skip; returns the colours used"""
    near_max = LIGHT.get(rec['slug'], near_max)
    m, far = k.near, k.far; C = C or colours(k); B = [{**p, 'see': p.get('see', '0' * 99).lstrip('s')} for p in rec['parts'] if p['role'] == 'building' and p['id'] not in skip]; F = [p for p in rec['parts'] if p['role'] in ('track', 'court', 'pool')]; seed = k.pick(1000, 'seed'); g0 = lambda r: sorted(k.ground(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for a, b in zip(r, r[1:] + r[:1]) for n in [1 + int(math.dist(a, b) / 8)] for j in range(n))
    rings = {p['id']: [tuple(q) for q in p['ring']] for p in B}; base = {i: (g0(r)[0] - 0.3, (lambda q: q[len(q) // 2])(g0(r))) for i, r in rings.items()}
    tris = lambda f: (lambda q: (f(q), q.tris())[1])(Mesh())
    lv = {(p['id'], i): 1 if int(p['see'][i]) else 0 for p in B for i in range(len(rings[p['id']]))}
    for p in B:  # the open side of a stand looks to the field
        if p['use'] == 'stage' and F: r = rings[p['id']]; c = centre(rings_(F[0])); p['front'] = min(range(len(r)), key=lambda i: math.dist(((r[i][0] + r[(i + 1) % len(r)][0]) / 2, (r[i][1] + r[(i + 1) % len(r)][1]) / 2), c))
    draw = lambda q, p, lf: building(q, p, rings[p['id']], *base[p['id']], C, lf, (seed + sum(map(ord, p['id']))) % 97)
    cost = {p['id']: tris(lambda q, p=p: draw(q, p, lambda i: lv[p['id'], i])) for p in B}
    # what is there in any case: buildings flat, courts, gates, the wall as a strip
    tmp = Mesh(); ground_(tmp, k, F, C, 0); flat = tmp.tris(); W = rec.get('walls') or []; wt = [wall_cost(w, C, 1) for w in W]; used = sum(cost.values()) + flat + sum(wt) + 60 * len(B) + 420 * bool(rec.get('gates'))
    wl = [1] * len(W); lines_ = 0; room = near_max - m.tris() - used
    if room < 0:  # a very big school: the parts no road sees lose their windows, unseen walls become strips
        for i, w in enumerate(W):
            if w['see'] == '0': room += wt[i] - wall_cost(w, C, 0); wl[i] = 0
    if rec['slug'] in LIGHT:
        for p, i in sorted(((p, i) for p in B for i in range(len(rings[p['id']])) if lv[p['id'], i]), key=lambda q: (int(q[0]['see'][q[1]]), q[0]['id'], q[1])):
            if room >= 0: break
            lv[p['id'], i] = 0; c = tris(lambda q: draw(q, p, lambda e: lv[p['id'], e])); room += cost[p['id']] - c; cost[p['id']] = c
    todo = sorted([(-int(p['see'][i]) * (1.0 if p['use'] != 'hall' else 0.8), p['id'], i, p) for p in B for i in range(len(rings[p['id']])) if int(p['see'][i]) and p['sides'][i] in 'cob' and math.dist(rings[p['id']][i], rings[p['id']][(i + 1) % len(rings[p['id']])]) > 6], key=lambda q: q[:3])
    def better(step):
        nonlocal room
        for _, i, j, p in todo:
            if lv[i, j] >= step or (step == 3 and p['sides'][j] != 'c'): continue
            old = lv[i, j]; lv[i, j] = step; c = tris(lambda q: draw(q, p, lambda e: lv[i, e])); d = c - cost[i]
            if d <= room: room -= d; cost[i] = c
            else: lv[i, j] = old
    better(2)
    for i in sorted(range(len(W)), key=lambda i: -int(W[i]['see'])):  # posts and bars where cars pass
        d = wall_cost(W[i], C, 2) - wt[i]
        if W[i]['see'] >= '2' and wl[i] and d <= room * (0.8 if fence_bars else 0.5): room -= d; wl[i] = 2
    if F:
        q = Mesh(); ground_(q, k, F, C, 2); d = q.tris() - flat
        if d <= room: room -= d; lines_ = 2
    better(3)
    for p in B: draw(m, p, lambda i: lv[p['id'], i]); p['use'] == 'class' and val(p, 'h') > 8 and houses(m, p, rings[p['id']], base[p['id']][1] + val(p, 'h'), C, seed=seed + len(p['id']))
    for q in rec.get('towers') or []: tower_(m, far, q, rings, base, B, C)
    ground_(m, k, F, C, lines_)
    for w, l in zip(W, wl): fence_(m, k, w, C, l); solids_(k, w, C)
    if gates: gates_(m, k, rec, C, name)
    # ---- from far away: every building with its roof and colour, rows of windows as long as there is room
    A = []; e = 1.2
    while True:  # as few corners as leave a good part of the triangles for the windows
        simple = {i: S.thin(r, e, 4) for i, r in rings.items()}
        if sum(3 * len(r) for r in simple.values()) < far_max * 0.55 or e > 6: break
        e *= 1.4
    for p in B:
        r, (z, Z) = simple[p['id']], base[p['id']]; h = val(p, 'h'); q = Mesh(); w = val(p, 'colour', C['wall']) if 'colour' in p else C['wall']; q.prism(w, r, z, Z + h, top=C['roof']) if p['use'] not in ('roof', 'stage') else q.prism('#b9bdbb', r, Z + h - 0.6, Z + h, top='#aab1b0', under='#8f9492'); A.append((abs(area(r)) * h, q))
    A.sort(key=lambda q: -q[0]); left = far_max - far.tris(); 
    for _, q in A:
        if q.tris() <= left: far.f += q.f; left -= q.tris()
    for p in F:
        r = S.thin(rings_(p), 2.5); q = Mesh(); zc = k.ground(*centre(r)) + 0.12; q.polygon(C['track'] if p['role'] == 'track' else '#4f8268' if p['role'] == 'court' else '#5f97a8', r, zc)
        if p['role'] == 'track' and p.get('holes'): q.polygon(C['field'], S.thin([tuple(v) for v in p['holes'][0]], 2.5), zc + 0.1)
        if q.tris() <= left * 0.35 and (p['role'] == 'track' or abs(area(r)) > 300): far.f += q.f; left -= q.tris()
    rows = []
    for p in B:
        r, (z, Z) = simple[p['id']], base[p['id']]; full = rings[p['id']]
        for i in range(len(r)):
            f = Frame(r[i], r[(i + 1) % len(r)])
            if f.L < 12 or p['use'] != 'class': continue
            j = min(range(len(full)), key=lambda j: math.dist(full[j], r[i])); s = p['sides'][j]; rows.append((-int(p['see'][j]) * f.L, id(p), i, p, f, Z, s))
    for _, _, _, p, f, Z, s in sorted(rows, key=lambda q: q[:3]):
        n = val(p, 'storeys')
        if 2 * n > left - 30: continue
        fh = (val(p, 'h') - (1.0 if val(p, 'h') > 6 else 0)) / n
        for j in range(n): a = Z + fh * j + (0.9 if s != 'o' else 1.1 if j else 0.2); wall(far, f, 0.8, f.L - 0.8, a, a + (1.7 if s != 'o' else fh - 1.6 + (0.9 if not j else 0)), '#6b7174' if s != 'o' else '#77746d', 0.12); left -= 2
    for w in sorted(W, key=lambda w: -int(w['see'])):
        L = [tuple(q) for q in w['line']]
        if 2 * (len(L) - 1) > left or w['see'] == '0': continue
        for a, b in zip(L, L[1:]): S.fence(far, Frame(a, b), 0, math.dist(a, b), lambda u, a=a, b=b: k.ground(a[0] + (b[0] - a[0]) * u / max(math.dist(a, b), 1e-6), a[1] + (b[1] - a[1]) * u / max(math.dist(a, b), 1e-6)), C['fence_c'], C['rail_c'], style_(w, C), detail=0, high=C['fence_h']); left -= 2
    return C
def tower_(m, far, q, rings, base, B, C):
    """a tower that stands in the front of a building and over its roof (成功高中): "on" the building, "wall" the number of the wall, "u" its middle as a share of the wall"""
    p = next(b for b in B if b['id'] == q['on']); r = rings[q['on']]; i = int(q['wall'][1:]); f = Frame(r[i], r[(i + 1) % len(r)]); u, w, d = f.L * val(q, 'u'), val(q, 'width'), val(q, 'depth'); z, Z = base[q['on']]; t = Z + val(q, 'height'); g = f.sub(u - w / 2, u + w / 2, val(q, 'out')); c, e = val(q, 'colour'), val(q, 'edge')
    for mm in (m, far):
        block(mm, g, 0, w, z, t - 3.4, c, 0, -d, faces='flrb'); block(mm, g, 0, w, t - 3.4, t - 3.0, '#6f7476', 0.45, -d - 0.45, faces='flrb+-'); block(mm, g, 0.3, w - 0.3, t - 3.0, t - 0.4, c, -0.3, -d + 0.3, faces='flrb'); block(mm, g, 0, w, t - 0.4, t, '#6f7476', 0.45, -d - 0.45, faces='flrb+-')
    for a in (0, w - 1.3): block(m, g, a, a + 1.3, z, t - 3.4, e, 0.15, faces='flr')
    zz = Z + 5.5
    while zz < t - 4.4: [wall(m, g, w / 2 + s - 0.32, w / 2 + s + 0.32, zz, zz + 0.62, C['glass'], 0.05) for s in (-0.42, 0.42)]; zz += 0.85
    for s in (-1.2, 1.2): wall(m, g, w / 2 + s - 0.5, w / 2 + s + 0.5, t - 2.4, t - 1.2, C['glass'], -0.24)
def rings_(p): return [tuple(q) for q in p['ring']]
def style_(w, C): return {'hedge': 'hedge', 'fence': 'fence'}.get(w['kind'], C['fence'])
def wall_cost(w, C, d): m = Mesh(); fence_(m, None, w, C, d); return m.tris()
def fence_(m, k, w, C, d):
    L = [tuple(q) for q in w['line']]
    for a, b in zip(L, L[1:]):
        f = Frame(a, b)
        if f.L < 0.4: continue
        s = style_(w, C); S.fence(m, f, 0, f.L, (lambda u: k.ground(*f.at(u)[:2])) if k else (lambda u: 0.0), '#5d7a45' if s == 'hedge' else C['fence_c'], C['rail_c'], s, detail=d, high=C['fence_h'] if s != 'hedge' else 1.3, post_c=C['post_fence_c'], step=0.55)
def solids_(k, w, C):  # something to run into: one thin body for every straight piece
    L = S.thin_open([tuple(q) for q in w['line']], 1.2)
    for a, b in zip(L, L[1:]):
        f = Frame(a, b)
        if f.L > 2: k.solid([f.at(0, -0.25)[:2], f.at(f.L, -0.25)[:2], f.at(f.L, 0)[:2], f.at(0, 0)[:2]], C['fence_h'])
def ground_(m, k, F, C, d):
    z = k.ground; near_ = [p for p in F if p['role'] == 'track']
    for p in near_: S.track(m, rings_(p), [tuple(q) for q in p['holes'][0]] if p.get('holes') else None, z, C['track'], C['field'], lines=d, lanes=val(p, 'lanes', 5.0))
    for i, p in enumerate(q for q in F if q['role'] != 'track'):
        r = S.thin(rings_(p), 0.3)
        if p['role'] == 'pool': S.drape(m, '#5f97a8', r, z, 0.3); continue
        s = p.get('sport', '')
        if p.get('surface') == 'grass' or s in ('soccer', 'baseball', 'rugby', 'softball'): S.drape(m, C['field'], r, z, 0.12) if not any(pip(*centre(r), rings_(t)) for t in near_) else None; continue
        zi = lambda x, y, up=0.04 + 0.04 * (i % 3): z(x, y) + up  # courts lie on a field and on each other in the map: never in one plane
        S.court(m, r, zi, ('#4f8268', '#4a7a66', '#8c4a3c', '#4f6f8a')[k.pick(4, 'court')], s, hoops=d > 0) if d else S.drape(m, ('#4f8268', '#4a7a66', '#8c4a3c', '#4f6f8a')[k.pick(4, 'court')], r, zi, 0.13)
def gates_(m, k, rec, C, name=None):
    names = [t['v'] for t in rec.get('text') or []]; name = name or (names[0] if names else None)
    for i, g in enumerate(rec.get('gates') or []):
        x, y = g['at']; h = math.radians(g['az']); n = (math.sin(h), math.cos(h)); d = (-n[1], n[0]); w = val(g, 'opening'); e = 12.0; f = Frame((x - d[0] * e, y - d[1] * e), (x + d[0] * e, y + d[1] * e)); z = k.ground(x, y); side = g.get('board', 'both'); kind = 'C' if i or C['gate'] == 'B' and side == 'none' else C['gate']; nm = name if i == 0 else None
        low = min(k.ground(*f.at(e + u)[:2]) for u in (-w / 2 - 7, -w / 2 - 3.5, -w / 2, w / 2, w / 2 + 3.5, w / 2 + 7)); dig = 0.4 if z - low < 1.0 else round(z - low + 0.3, 2)  # on a slope the feet of the gate go down to the lowest ground beside it, or it hangs in the air
        if kind == 'A': S.gate_slab(m, k, f, w, C['gate_h'], C['gate_c'], C['post_c'], name=nm, name_c=k.v('look.name_c', '#c9a84e'), g=z, dig=dig)
        elif kind == 'R': S.gate_arch(m, k, f, w, C['gate_h'], C['gate_c'], C['post_c'], name=nm, g=z, dig=dig)
        elif kind == 'B': S.gate_wall(m, k, f, w, C['gate_c'], C['post_c'], name=nm, left=k.pick(2, 'left') == 0 if side == 'both' else side == 'left', g=z, dig=dig)
        else: S.gate_posts(m, k, f, w, C['post_c'], C['gate_c'], h=2.9 if i == 0 else 2.3, s=1.0 if i == 0 else 0.6, name=nm, g=z, dig=dig)
        for mm in (k.far,) if i == 0 else ():
            if kind == 'R': S.arch(mm, f, w, C['gate_h'], C['gate_c'], z, n=4, thin=True, dig=dig)
            if kind == 'A': block(mm, f, f.L / 2 - w / 2 - 2.2, f.L / 2 + w / 2 + 2.2, z + C['gate_h'], z + C['gate_h'] + 1.0, C['gate_c'], 1.5, -1.5, faces='flr+b')
def build(k, rec, o):
    campus(k, rec)
