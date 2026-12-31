"""Fill the open ramps of road underpasses in the ground of the enlarged part of the map.

  python3 tools/fill_underpass.py [--write]

The game has no tunnels, but the 20 m ground model holds the trenches their ramps run in (辛亥路車行地下道: 6 m deep, 20 to 40 m wide), so the street beside them
fell into a pit. Cells within 45 m of a way named 地下道 or 隧道 that lie more than 1 m under the ground around (median of the cells 60 to 140 m away) are set to that
ground. Cells that touch the map as it was before 2026-12-30 (X < 5600 and Y < 4200) stay as they are.

South of Y = 0 (added 2026-12-31) the same holds for every street on the ground that dives into a hole or climbs over a bank which it passes under in reality (the
ground model has the embankments of the expressways, and holes where a ramp or a ditch lies): where the profile of a street, joined over ways of one name, leaves
for less than WIN metres the level it has on both sides by more than OFF, the cells within 14 m of it get that level. Holes are filled under every street, banks cut only under trunk to tertiary
ones: a lane in the hills may well have a crest. Slopes stay: a street that climbs has no such level. What is steeper than 28 % after that,
measured as the game draws it (19 % on trunk to tertiary streets: mouths of tunnels, whose cell lies on the hill), is cut and filled to that grade, moving the
cells as little as that takes: A GUESS of what the cuttings and walls of these streets look like, the 20 m ground model shows none. These are rules, not surveys; run it once, on
the terrain as prep_area_base.py --south makes it. Run after tools/prep_area_base.py and tools/prep_taipei_osm.py.
"""
import base64, json, math, statistics, struct, sys
T = json.load(open('data/taipei.json')); O = json.load(open('data/taipei_osm.json')); n, m, D, zo, Y0 = T['nx'], T['ny'], T['d'], T['zo'], T.get('y0', 0)  # Y0: south edge, row j begins at Y0 + j D
raw = base64.b64decode(T['z']); Z = list(struct.unpack(f'<{n * m}H', raw)); mask = base64.b64decode(T['mask']); src = Z[:]
near = {}
for r in O['roads']:
    if '地下道' not in r[1] and '隧道' not in r[1]: continue
    p = [(r[k] / 10, r[k + 1] / 10) for k in range(6, len(r) - 1, 2)]
    for a, b in zip(p, p[1:]):
        q = max(1, math.ceil(math.dist(a, b) / 5))
        for t in range(q + 1):
            x, y = a[0] + (b[0] - a[0]) * t / q, a[1] + (b[1] - a[1]) * t / q; ci, cj = int(x // D), int((y - Y0) // D)
            for j in range(cj - 3, cj + 4):
                for i in range(ci - 3, ci + 4):
                    if 0 <= i < n and 0 <= j < m and math.hypot(i * D + 10 - x, j * D + 10 + Y0 - y) < 45 and not (i < 281 and 0 <= j + Y0 // D < 211): near[(i, j)] = r[1]
out = {}
for (i, j), name in near.items():
    if mask[j * n + i] != 1: continue
    ring = [src[b * n + a] for b in range(max(0, j - 7), min(m, j + 8)) for a in range(max(0, i - 7), min(n, i + 8)) if 60 <= math.hypot(a - i, b - j) * D <= 140 and (a, b) not in near]
    if len(ring) < 20: continue
    g = statistics.median(ring); spread = statistics.quantiles(ring, n=10); spread = spread[-1] - spread[0]
    if spread > 600: print('hilly, left', name, i * D + 10, j * D + 10 + Y0, spread / 100) if src[j * n + i] < g - 100 else None; continue
    if src[j * n + i] < g - 100: Z[j * n + i] = round(g); out.setdefault(name, []).append((i * D + 10, j * D + 10 + Y0, round((g - src[j * n + i]) / 100, 1)))
for k, v in out.items(): print(k, len(v), 'cells, deepest', max(q[2] for q in v), v[:4])
WIN, OFF, STEP = 130, 2.0, 10
def dem(x, y):
    fi, fj = min(max(x / D - .5, 0), n - 1.001), min(max((y - Y0) / D - .5, 0), m - 1.001); i, j = int(fi), int(fj); a, b = fi - i, fj - j; o = j * n + i
    return (Z[o] * (1 - a) * (1 - b) + Z[o + 1] * a * (1 - b) + Z[o + n] * (1 - a) * b + Z[o + n + 1] * a * b) / 100
def chains(skip=('地下道', '隧道', '快速')):
    W = [((r[1], r[0] <= 3), [(r[k] / 10, r[k + 1] / 10) for k in range(6, len(r) - 1, 2)]) for r in O['roads'] if r[5] == 0 and any(r[k] < 0 for k in range(7, len(r), 2)) and not any(w in r[1] for w in skip)]
    at = {}; done = set(); L = []
    for i, (nm, p) in enumerate(W): at.setdefault((nm, p[0]), []).append(i); at.setdefault((nm, p[-1]), []).append(i)
    for i, (nm, p) in enumerate(W):
        if i in done: continue
        done.add(i); c = p[:]
        for end in (1, 0):
            while nm[0]:  # go on straight ahead with a way of the same name
                e, b = (c[-1], c[-2]) if end else (c[0], c[1]); best = None
                for k in at[(nm, e)]:
                    if k in done: continue
                    q = W[k][1] if W[k][1][0] == e else W[k][1][::-1]; u, v = (e[0] - b[0], e[1] - b[1]), (q[1][0] - q[0][0], q[1][1] - q[0][1]); co = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v) + 1e-9)
                    if co > .7 and (best is None or co > best[0]): best = (co, k, q)
                if not best: break
                done.add(best[1]); c = c + best[2][1:] if end else best[2][1:][::-1] + c
        L.append((nm, c))
    return L
fix, H, keep = {}, WIN // STEP // 2, set()  # keep: cells the expressway on the levee of 永和 and 中和 runs on
for r in O['roads']:
    if '快速' not in r[1] or r[5]: continue
    p = [(r[k] / 10, r[k + 1] / 10) for k in range(6, len(r) - 1, 2)]
    for a, b in zip(p, p[1:]):
        k = max(1, round(math.dist(a, b) / 5))
        for t in range(k + 1):
            x, y = a[0] + (b[0] - a[0]) * t / k, a[1] + (b[1] - a[1]) * t / k; ci, cj = int(x // D), int((y - Y0) // D)
            keep.update((i, j) for i in (ci - 1, ci, ci + 1) for j in (cj - 1, cj, cj + 1) if math.hypot(i * D + 10 - x, j * D + 10 + Y0 - y) < 20)
def level(h, main):  # the level the street should have where the ground is wrong, else None
    N = len(h); w = lambda f, v: [f(v[max(0, k - H):k + H + 1]) for k in range(N)]; op, cl = w(max, w(min, h)), w(min, w(max, h))
    return [None if N < 2 * H or not H <= k < N - H else op[k] if main and h[k] - op[k] > OFF else cl[k] if cl[k] - h[k] > OFF else None for k in range(N)]  # near an end only one side is known
C = chains(); by = {}
for rule in (level,):
    fix.clear()
    for (nm, main), c in C:
        S = []
        for a, b in zip(c, c[1:]): k = max(1, round(math.dist(a, b) / STEP)); S += [(a[0] + (b[0] - a[0]) * t / k, a[1] + (b[1] - a[1]) * t / k) for t in range(k)]
        S.append(c[-1]); h = [dem(*q) for q in S]
        for (x, y), z, g in zip(S, h, rule(h, main)):
            if g is None or y > -60: continue  # near the seam: the other half would stay
            for j in range(int((y - Y0) // D) - 1, int((y - Y0) // D) + 2):
                for i in range(int(x // D) - 1, int(x // D) + 2):
                    if 0 <= i < n and 0 <= j < -Y0 // D and (i, j) not in keep and mask[j * n + i] in (1, 3) and math.hypot(i * D + 10 - x, j * D + 10 + Y0 - y) < 14 and (Z[j * n + i] / 100 - g) * (z - g) > 0: fix.setdefault((i, j), []).append((g, nm))
    for (i, j), l in fix.items():
        g = statistics.mean(q[0] for q in l); d = g - Z[j * n + i] / 100; Z[j * n + i] = round(g * 100); by.setdefault(l[0][1], []).append((round(d, 1), i * D + 10, j * D + 10 + Y0))
    print('south of Y = 0,', rule.__name__ + ':', len(fix), 'cells')
print({k: (len(v), 'by', min(v)[0], max(v)[0], 'at', max(v, key=lambda q: abs(q[0]))[1:]) for k, v in sorted(by.items(), key=lambda q: -len(q[1]))})
# The steepest grade: the height of a street is a weighted mean of the cells around it (weights(): the ground as game.js draws it, a mesh of 10 m triangles between
# points taken from the 20 m cells), so "not steeper than GRADE over 10 m, nor than STEEP over any 2 m" is a linear bound on a few cells; each street that breaks it moves those cells by the least that heals it, round after round, until none does (Kaczmarz). The other side of the seam and the river stay, no cell moves more than MOST metres.
ROUNDS, MOST, GRADE, STEEP, V, free = 300, 7, {True: .19, False: .28}, .28, [z / 100 for z in Z], lambda i, j: j * D + D / 2 + Y0 < 0 and mask[j * n + i] != 0
def cells(x, y):  # one point of the mesh: game.js, load of the city
    fi, fj = min(max(x / D - .5, 0), n - 1.001), min(max((y - Y0) / D - .5, 0), m - 1.001); i, j = int(fi), int(fj); a, b = fi - i, fj - j; o = j * n + i
    return ((o, (1 - a) * (1 - b)), (o + 1, a * (1 - b)), (o + n, (1 - a) * b), (o + n + 1, a * b))
def weights(x, y):  # game.js, gridTri
    gx, gz = x / 10, (Y0 + m * D - y) / 10; i, j = min(max(int(gx), 0), n * D // 10 - 1), min(max(int(gz), 0), m * D // 10 - 1); u, v = gx - i, gz - j; w = {}
    for f, a, b in ((1 - u - v, i, j), (u, i + 1, j), (v, i, j + 1)) if u + v <= 1 else ((u + v - 1, i + 1, j + 1), (1 - u, i, j + 1), (1 - v, i + 1, j)):
        for o, q in cells(a * 10, Y0 + m * D - b * 10): w[o] = w.get(o, 0) + f * q
    return w
B = []
for (nm, main), c in chains(('地下道', '隧道')):
    for step, span, G in ((5, 2, GRADE[main]), (2, 1, STEEP)):
        S = []
        for a, b in zip(c, c[1:]): k = max(1, round(math.dist(a, b) / step)); S += [(a[0] + (b[0] - a[0]) * t / k, a[1] + (b[1] - a[1]) * t / k) for t in range(k)]
        S.append(c[-1]); A = [weights(*q) for q in S]
        for t in range(len(S) - span):
            q0, q2 = S[t], S[t + span]; L, w = sum(math.dist(S[t + e], S[t + e + 1]) for e in range(span)), dict(A[t + span])
            if min(q0[1], q2[1]) > 0 or max(q0[0], q2[0]) >= n * D or L < step * span * .4: continue
            for o, f in A[t].items(): w[o] = w.get(o, 0) - f
            u = [(o, f) for o, f in w.items() if free(o % n, o // n)]; k = sum(f * f for _, f in u)
            if k > .5 * sum(f * f for f in w.values()): B.append((list(w.items()), u, k, G * L, nm))
start, left = V[:], 0
for turn in range(ROUNDS):
    left = 0
    for w, u, k, lim, nm in B:
        h = sum(V[o] * f for o, f in w); e = h - lim if h > lim else h + lim if h < -lim else 0
        if abs(e) > .02 * lim:
            left += 1
            for o, f in u: V[o] = min(max(V[o] - e * f / k, start[o] - MOST), start[o] + MOST)
    if not left: break
d = [(V[o] - start[o], o % n * D + 10, o // n * D + 10 + Y0) for o in range(n * m) if abs(V[o] - start[o]) >= .005]
for x, i, j in d: Z[(j - 10 - Y0) // D * n + (i - 10) // D] = round(V[(j - 10 - Y0) // D * n + (i - 10) // D] * 100)
print('grades: not healed', sorted({nm for w, u, k, lim, nm in B if abs(sum(V[o] * f for o, f in w)) > 1.05 * lim}))
print('grades:', len(d), 'cells moved,', sum(abs(q[0]) > 1 for q in d), 'by more than 1 m, from', min(d)[0].__round__(1), 'to', max(d)[0].__round__(1), 'm at', min(d)[1:], max(d)[1:], '| rounds', turn + 1, 'bounds still broken', left)
if '--write' in sys.argv: T['z'] = base64.b64encode(struct.pack(f'<{n * m}H', *Z)).decode(); json.dump(T, open('data/taipei.json', 'w'), ensure_ascii=False, separators=(',', ':'))
