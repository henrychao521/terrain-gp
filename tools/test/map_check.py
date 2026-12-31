#!/usr/bin/env python3
"""The Taipei map as a whole, after it has been made larger: is the data complete and sound, does the game drive on it everywhere, does it end cleanly.

  python3 tools/test/map_check.py data  [--old REF|DIR]                       no browser, about a minute; needs numpy
  python3 tools/test/map_check.py roads                                       browser: the ground under every lane, the starting places, the police
  python3 tools/test/map_check.py sweep [--secs 600] [--old-too] [--part 0/3]             browser, stepped by hand: the cruise in every new district, faster than real time
  python3 tools/test/map_check.py drive [--part 0/3] [--phone] [--shots DIR]  browser, real time: over the seams and into every new district, a picture every --every metres
  python3 tools/test/map_check.py edge  [--shots DIR]                         browser, real time: against the border from the east, the north and the south
  python3 tools/test/map_check.py seen  [--phone] [--step 50]                 browser, no driving: what a driver sees on the carriageway 3 to 40 m ahead, on every street of the map
  python3 tools/test/map_check.py perf  [--base DIR] [--phone]                browser: load time, frame time and JS heap, the same way driven in the version in DIR as well

Shared: --src DIR (the checkout to test), --size 9100x5600 --y0 -1400 (the east, the north and the south edge in data coordinates), --old-size 5600x4200 --old-y0 0 (the same of the map before;
the default of all four is tools/area.py), --out FILE (the whole result as JSON).
"old part" is the rectangle of the map before it was enlarged, "new part" the rest of it. --old is what the old part is compared with: a git ref (default origin/main) or, where
there is no git, the directory of a checkout. Every place printed is in data coordinates (metres east / north of TWD97 E 299000 / N 2766400), so it stays the same place in a map of
another size. Exit 1 on a failure, 2 when the check could not run. The limits (LIM) are choices of this test, not standards.

data    the size of the grid; every tile there, a readable glTF with its files, in its place, its footprints listed, nothing in it that was in the old one gone; heights and buildings of the
        old part unchanged; buildings standing on a carriageway; streets steeper than 20 %, holes and steps in the ground, the seam; whether the streets hang together; the circuits on
        streets one can drive; what refers to streets by number (parking.json) refers to the right ones; what each list holds in the old part and in the new
roads   the same ground as the game has it, after it has smoothed it for the roads; the line the cars drive along, over every corner; each starting place on a lane; the five police cars, and how far the nearest is from anywhere in the
        streets that hang together with those of the start (across the river, with the bridges closed, there are others: from a start there it is asked again)
sweep   off the road, stuck, through the ground, thrown about; the traffic lights are not looked at (roam/sim.py does)
seen    js/road_seen.js: every --step metres of every street, in each direction one may drive in, the ground is rendered as the game does it and 55 points of the carriageway ahead are looked up: asphalt and
        paint, or lawn and bare ground that lie over it. The three circuits of the race as well. Not: cars, trees, people, and what is beyond a rise
drive   page errors, files not found, tiles that are not there when the car is, the height of the car over the ground
"""
import argparse, base64, collections, json, math, os, re, struct, subprocess, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

LIM = dict(grade=0.20, cliff_new_part=0.55,  # a street steeper than this between two cells of the ground: the source is wrong there, or the street is a bridge or a tunnel (of the 20 m grid alone: 50 % on lanes of the hills; the game smooths the ground under its roads, and map-roads holds what is driven to 35 %)
           over_road=1.5,      # buildings over the middle of a street, metres per km of street: the new part against the old part of the version on line, times this
           kept=0.97,          # share of the things of the old part (trees, lights, ...) that has to be there still
           live_lost_km=2.0,   # km of streets of the old part that could be driven before and cannot any more
           late_s=0.5,         # a tile the car is in, or within 60 m of, may be missing for so long
           under=0.6,          # m between the car and the ground
           line_off=3e-5, line_deep=1.0,  # the line cars drive along, over every corner of the map: share of it with the middle of the car off the asphalt, and the farthest in m (4,300 m of 3,645 km, up to 4 m deep, before line() kept the short pieces of a bend)
           stuck_s=100, off_share=0.03,
           covered=0.0002, covered_view=5,  # carriageway hidden by lawn or bare ground: share of all points looked at, and points of the 55 of one view (what is left with the ground cut to fit: single pixels on the crest of a rise)
           dressing=0.0008)    # carriageway under the kerbs, paving and planted dividers of the circuit's own surroundings, where another street runs into them (0.0006 since before the map was enlarged)
REPLACED = {  # meshes of the old tiles that went with the last building or landmark that had them, because an institution model stands there now (data/civic/claims.json)
    't_3_4': 'buildings_facade_ai_red_brick_old buildings_roof_metal_blue landmarks_facade_ai_cream landmarks_facade_ai_white_tile_apts landmarks_lattice landmarks_tile_green',
    't_3_5': 'landmarks_gold landmarks_lacquer landmarks_lattice landmarks_stone landmarks_tile_orange',
    't_4_4': 'buildings_facade_ai_white_tile_apts buildings_tile_green landmarks_tile_orange',
    't_4_5': 'landmarks_lacquer landmarks_lattice landmarks_stone landmarks_tile_gold landmarks_tile_orange',
    't_6_3': 'buildings_tile_green',
    't_7_5': 'buildings_roof_concrete_a landmarks_facade_concrete landmarks_roof',
    't_4_7': 'landmarks_facade_concrete landmarks_gold landmarks_lattice landmarks_tile_blue',  # 台北當代藝術館 -> moca
    't_10_5': 'landmarks_facade_concrete landmarks_gold landmarks_lattice landmarks_roof landmarks_tile_gold',  # 國父紀念館 -> sys_hall
}
NAMES = ('taipei.json', 'taipei_osm.json', 'parking.json', 'furniture.json', 'ground.json')
RES, BAD = {}, []


def say(ok, name, info=''):
    """one line per check; info: numbers worth reading even when it passes"""
    print(('ok   ' if ok else 'FAIL ') + name + ('  ' + (info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)) if info not in ('', None) else ''), flush=True)
    RES[name] = {'ok': bool(ok), 'info': info}
    if not ok: BAD.append(name)
    return ok


def note(name, info): print('     ' + name + '  ' + (info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)), flush=True); RES[name] = {'info': info}


# ================= the data, without the game =================
class Tree:
    """files of a checkout or of a git ref"""
    def __init__(self, what, repo):
        self.dir = what if os.path.isdir(what) else None; self.ref, self.repo = what, repo
        if not self.dir and subprocess.run(['git', '-C', repo, 'rev-parse', '--verify', '-q', what + '^{commit}'], capture_output=True).returncode: raise SystemExit(f'map_check: --old {what} is neither a directory nor a git ref here')
    def read(self, p):
        if self.dir:
            f = os.path.join(self.dir, p); return open(f, 'rb').read() if os.path.isfile(f) else None
        r = subprocess.run(['git', '-C', self.repo, 'show', f'{self.ref}:{p}'], capture_output=True); return r.stdout if r.returncode == 0 else None
    def json(self, p): b = self.read(p); return None if b is None else json.loads(b)
    def ls(self, p):
        if self.dir: d = os.path.join(self.dir, p); return sorted(os.listdir(d)) if os.path.isdir(d) else []
        r = subprocess.run(['git', '-C', self.repo, 'ls-tree', '--name-only', f'{self.ref}:{p}'], capture_output=True, text=True); return sorted(r.stdout.split('\n')[:-1]) if r.returncode == 0 else []


def heights(d):
    """centimetres [row north][column east]; with zo unsigned 16 bit above zo (metres), without it signed"""
    import numpy as np
    raw = base64.b64decode(d['z']); zo = d.get('zo')
    z = np.frombuffer(raw, '<u2' if zo is not None else '<i2').astype(np.int64) + (round(zo * 100) if zo is not None else 0)
    return z.reshape(d['ny'], d['nx']), np.frombuffer(base64.b64decode(d['mask']), 'u1').reshape(d['ny'], d['nx'])


def mask_changed(m0, grown):
    """(number of cells listed, the mask the old part has to have): mask_changed.csv holds the cells of 永和 and 中和 behind the levee that the map before its strip in the south took for river (X, Y of the middle, new value)"""
    w = m0.copy(); L = [tuple(map(int, l.split(','))) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mask_changed.csv')).read().split()[1:]] if grown else []
    for x, y, v in L: w[y // 20, x // 20] = v
    return len(L), w


def bilinear(z, X, Y, d, y0=0):
    """metres, as game.js reads the grid: a value belongs to the middle of its cell"""
    import numpy as np
    ny, nx = z.shape; fi = np.clip(X / d - .5, 0, nx - 1.001); fj = np.clip((Y - y0) / d - .5, 0, ny - 1.001); i = fi.astype(int); j = fj.astype(int); a = fi - i; b = fj - j
    return (z[j, i] * (1 - a) * (1 - b) + z[j, i + 1] * a * (1 - b) + z[j + 1, i] * (1 - a) * b + z[j + 1, i + 1] * a * b) / 100


Road = collections.namedtuple('Road', 'i c n one ln w lay p ok al')


def roads_of(osm):
    import numpy as np
    out = []
    for i, r in enumerate(osm['roads'] + osm.get('alleys', [])):  # al: the lanes of 永和, behind the streets as the game has them
        p = np.array(r[6:], float).reshape(-1, 2) / 10; out.append(Road(i, r[0], r[1] or '', r[2], r[3], r[4] / 10, r[5], p, r[5] == 0 and '專用道' not in (r[1] or ''), i >= len(osm['roads'])))
    return out


def along(p, step):
    """points every step metres along a line, with the direction there"""
    import numpy as np
    d = np.diff(p, axis=0); l = np.hypot(*d.T); s = np.r_[0, np.cumsum(l)]
    if s[-1] < .05: return np.zeros((0, 2)), np.zeros((0, 2)), np.zeros(0)
    q = np.arange(0, s[-1] + 1e-6, step); k = np.clip(np.searchsorted(s, q, 'right') - 1, 0, len(l) - 1)
    while (l[k] < 1e-6).any(): k = np.where(l[k] < 1e-6, np.maximum(k - 1, 0), k); break
    t = d[k] / np.maximum(l[k], 1e-6)[:, None]; return p[k] + t * (q - s[k])[:, None], t, q


def inside(px, py, ring):
    import numpy as np
    x, y = ring[:, 0], ring[:, 1]; xj, yj = np.roll(x, 1), np.roll(y, 1); c = np.zeros(len(px), bool)
    for a, b, e, f in zip(x, y, xj, yj):
        if b == f: continue
        m = (b > py) != (f > py); c ^= m & (px < (e - a) * (py - b) / (f - b) + a)
    return c


def houses(tree):
    """what the game takes for buildings: the footprints of the tiles, and those of taipei.json outside them; [height dm, ring m, where from]"""
    import numpy as np
    fp = tree.json('models/taipei/footprints.json'); T = tree.json('data/taipei.json'); out = []; boxes = []
    for n, t in ((fp or {}).get('tiles') or {}).items():
        boxes.append((t['x0'], t['x1'], t['y0'], t['y1']))
        for k, b in enumerate(t['b']): out.append((b[0], np.array(b[1:], float).reshape(-1, 2) / 10, f'{n}#{k}'))
    for k, b in enumerate(T['buildings']):  # in metres there, in decimetres in the tiles' lists
        r = np.array(b[1:], float).reshape(-1, 2); gx, gy = r.mean(axis=0)
        if not any(x0 <= gx < x1 and y0 <= gy < y1 for x0, x1, y0, y1 in boxes): out.append((b[0], r, f'tp:{k}'))
    return out


def over_roads(tree, inold, size, y0=0, al=False):
    """buildings on a carriageway: points every metre along every street on the ground, in the middle, half way out and 0.3 m inside each edge, that lie in a footprint. al: the lanes instead of the streets"""
    import numpy as np
    R = [r for r in roads_of(tree.json('data/taipei_osm.json')) if r.ok and r.al == al]; P, W, O = [], [], []; km = [0., 0.]
    for q, r in enumerate(R):
        c, t, s = along(r.p, 1.0); u = ((c > (0, y0)) & (c < size)).all(axis=1); c, t = c[u], t[u]  # streets go on for a little beyond the map
        if not len(c): continue
        o = inold(c[:, 0], c[:, 1]); km[0] += o.sum() / 1000; km[1] += (~o).sum() / 1000
        for f, off in enumerate((0, .5 * r.w / 2, -.5 * r.w / 2, r.w / 2 - .3, -r.w / 2 + .3)): P.append(np.c_[c[:, 0] + t[:, 1] * off, c[:, 1] - t[:, 0] * off]); W.append(np.full(len(c), q)); O.append(np.full(len(c), f))
    P = np.concatenate(P); W = np.concatenate(W); O = np.concatenate(O); cs = 50; key = np.floor(P[:, 0] / cs).astype(np.int64) * 100000 + np.floor(P[:, 1] / cs).astype(np.int64); order = np.argsort(key, kind='stable'); key = key[order]
    H = houses(tree); out = []; n = [0, 0]
    for h, ring, name in H:
        (x0, y0), (x1, y1) = ring.min(axis=0), ring.max(axis=0); g = ring.mean(axis=0); o = bool(inold(g[0], g[1])); n[0 if o else 1] += 1; idx = []
        for i in range(math.floor(x0 / cs), math.floor(x1 / cs) + 1):
            a = np.searchsorted(key, i * 100000 + math.floor(y0 / cs)); b = np.searchsorted(key, i * 100000 + math.floor(y1 / cs), 'right'); idx.append(order[a:b])
        idx = np.concatenate(idx); q = P[idx]; m = (q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1); idx = idx[m]
        if not len(idx): continue
        idx = idx[inside(P[idx, 0], P[idx, 1], ring)]
        if len(idx): mid = int((O[idx] == 0).sum()); w = collections.Counter(W[idx].tolist()).most_common(1)[0][0]; out.append(dict(b=name, old=o, h=h / 10, mid_m=mid, points=len(idx), road=R[w].n or '(no name)', c=R[w].c, w=R[w].w, at=[round(float(v)) for v in P[idx].mean(axis=0)], idx=idx))
    pts = np.zeros(len(P), bool)
    for b in out: pts[b.pop('idx')] = True
    r = {}
    for k, name in ((0, 'old part'), (1, 'new part')):
        o = inold(P[:, 0], P[:, 1]) if k == 0 else ~inold(P[:, 0], P[:, 1]); mine = [b for b in out if b['old'] == (k == 0)]
        r[name] = dict(buildings=n[k], street_km=round(km[k], 1), touching=len(mine), over_the_middle=sum(b['mid_m'] > 2 for b in mine), middle_m_per_km=round(float((pts & o & (O == 0)).sum()) / max(km[k], .001), 2), carriageway_share_pct=round(100 * float((pts & o).sum()) / max(1, int(o.sum())), 3))
    out.sort(key=lambda b: (-b['mid_m'], -b['points'])); return r, out


PART = 25000  # m of lanes: roam.js


def graph(R, sx, sy, y0=0):
    """the streets a car can wander through, worked out here once more by the rules of network() in roam.js: directed edges, no turn back, no turn over 125 degrees, the largest part in which
    every street can be reached from every other (Tarjan, over the edges), and, on the map with the strip in the south, every other such part from PART on. Returns edges [a, b, road, length], live flags, node positions"""
    nk, XY, E, out = {}, [], [], []
    def node(p):
        k = (round(p[0] * 2), round(p[1] * 2))
        if k not in nk: nk[k] = len(XY); XY.append((float(p[0]), float(p[1]))); out.append([])
        return nk[k]
    ins = lambda q: 30 < XY[q][0] < sx - 30 and y0 + 30 < XY[q][1] < sy - 30
    for r in R:
        if not r.ok or r.c > 4 or r.w < (2.5 if r.al else 5) or '快速' in r.n: continue
        N = [node(p) for p in r.p]
        for a, b in zip(N, N[1:]):
            if a == b or not ins(a) or not ins(b): continue
            l = math.dist(XY[a], XY[b])
            for u, v in ((a, b),) if r.one else ((a, b), (b, a)): out[u].append(len(E)); E.append((u, v, r, l, (XY[v][0] - XY[u][0]) / l, (XY[v][1] - XY[u][1]) / l))
    c125 = math.cos(math.radians(125)); nx = [[f for f in out[e[1]] if E[f][1] != e[0] and e[4] * E[f][4] + e[5] * E[f][5] > c125] for e in E]
    idx, low, on, st, comp, n, best = [0] * len(E), [0] * len(E), [False] * len(E), [], [0] * len(E), 0, []; nc = 0; more = []
    for s in range(len(E)):
        if idx[s]: continue
        work = [(s, 0)]
        while work:
            v, k = work.pop()
            if k == 0: n += 1; idx[v] = low[v] = n; st.append(v); on[v] = True
            else: low[v] = min(low[v], low[nx[v][k - 1]])
            again = False
            while k < len(nx[v]):
                w = nx[v][k]; k += 1
                if not idx[w]: work.append((v, k)); work.append((w, 0)); again = True; break
                if on[w]: low[v] = min(low[v], idx[w])
            if again: continue
            if low[v] == idx[v]:
                nc += 1; C = []
                while True:
                    w = st.pop(); on[w] = False; comp[w] = nc; C.append(w)
                    if w == v: break
                if len(C) > len(best): best = C
                if y0 and sum(E[w][3] for w in C) >= PART: more += C
    live = [False] * len(E)
    for v in best + more: live[v] = True
    return E, live, XY


def ground(tree):
    """covers and lamps of data/ground.bin as [x, y] m; before 2026-12-30 plain columns of 16 bit (up to 6.5 km), since then squares (tools/prep_ground.py)"""
    import numpy as np
    j, b = tree.json('data/ground.json'), tree.read('data/ground.bin'); o = 0; out = []; y0 = (j.get('grid', [])[3:] or [j.get('y0', 0)])[0]  # where the first row of squares begins
    for n, rest in ((j['covers'], 3), (j['lamps'], 2)):
        if 'grid' in j:
            cs, nx, ny = j['grid'][:3]; M = np.unpackbits(np.frombuffer(b, 'u1', (nx * ny + 7) // 8, o), bitorder='little')[:nx * ny]; o += (nx * ny + 7) // 8; f = np.flatnonzero(M); c = np.frombuffer(b, 'u1', len(f), o); o += len(f)
            if c.sum() != n: raise ValueError(f'ground.bin: {c.sum()} counted, {n} in ground.json')
            q = np.repeat(f, c); x = np.frombuffer(b, 'u1', n, o); y = np.frombuffer(b, 'u1', n, o + n); o += n * (2 + rest); out.append(np.c_[q // ny * cs + x / 10, y0 + q % ny * cs + y / 10])
        else: x, y = np.frombuffer(b, '<u2', n, o), np.frombuffer(b, '<u2', n, o + 2 * n); o += n * (4 + rest); o += o % 2 if rest == 3 else 0; out.append(np.c_[x, y] / 10)
    if o != len(b): raise ValueError(f'ground.bin: {len(b)} bytes, {o} read')
    return out


def gltf(tree, path, name):
    """reads a tile: its files, its buffers, its accessors; the box of its meshes in the game's world, triangles, whether it has buildings"""
    raw = tree.read(path + name)
    if raw is None: return None, ['no file']
    try: g = json.loads(raw)
    except ValueError as e: return None, [f'not JSON: {e}']
    bad = []; bufs = []
    if g.get('asset', {}).get('version') != '2.0': bad.append('not glTF 2.0')
    for b in g.get('buffers', []):
        d = base64.b64decode(b['uri'].split(',', 1)[1]) if b.get('uri', '').startswith('data:') else tree.read(path + b.get('uri', '?')); bufs.append(d)
        if d is None: bad.append(f'buffer {b.get("uri")} is missing')
        elif len(d) < b['byteLength']: bad.append(f'buffer {b.get("uri")}: {len(d)} of {b["byteLength"]} bytes')
    V = g.get('bufferViews', []); A = g.get('accessors', [])
    for k, v in enumerate(V):
        if v.get('byteOffset', 0) + v['byteLength'] > g['buffers'][v['buffer']]['byteLength']: bad.append(f'bufferView {k} runs past its buffer')
    for i in g.get('images', []):
        if 'uri' in i and not i['uri'].startswith('data:') and tree.read(path + i['uri']) is None: bad.append(f'image {i["uri"]} is missing')
    lo, hi, tris = [1e9] * 3, [-1e9] * 3, 0; T = [n for n in g.get('nodes', [])]
    for n in T:
        if any(k in n for k in ('matrix', 'rotation', 'children')): bad.append(f'node {n.get("name")} is turned or nested: its place is not checked')
        if 'mesh' not in n: continue
        t, s = n.get('translation', [0, 0, 0]), n.get('scale', [1, 1, 1])
        for p in g['meshes'][n['mesh']]['primitives']:
            a = A[p['attributes']['POSITION']]; tris += A[p['indices']]['count'] // 3 if 'indices' in p else a['count'] // 3; x = p.get('extensions', {}).get('KHR_draco_mesh_compression')
            if x:
                v = V[x['bufferView']]; d = bufs[v['buffer']]; o = v.get('byteOffset', 0)
                if d is not None and d[o:o + 5] != b'DRACO': bad.append(f'{n.get("name")}: not Draco data')
            elif 'bufferView' not in a: bad.append(f'{n.get("name")}: no positions')
            if 'min' not in a: bad.append(f'{n.get("name")}: no bounds'); continue
            for q in range(3): lo[q] = min(lo[q], a['min'][q] * s[q] + t[q]); hi[q] = max(hi[q], a['max'][q] * s[q] + t[q])
            if not all(map(math.isfinite, a['min'] + a['max'])): bad.append(f'{n.get("name")}: bounds not finite')
    return dict(lo=lo, hi=hi, tris=tris, names=[n.get('name', '') for n in T if 'mesh' in n], bytes=len(raw) + sum(len(b) for b in bufs if b)), bad


def data(a):
    import numpy as np
    new = Tree(a.src, a.src); old = Tree(a.old, a.src); SX, SY = a.size; OX, OY = a.old_size; Y0, OY0 = a.y0, a.old_y0; TS = 700; NI, NJ0, NJ = round(SX / TS), round(Y0 / TS), round(SY / TS); LOW = OY0 if Y0 < OY0 else -math.inf  # streets go on for a little beyond the edge: they count for the old part where the map ends at the same edge as before
    inold = lambda x, y: (np.asarray(x) < OX) & (np.asarray(y) < OY) & (np.asarray(y) >= LOW)
    # ---- the grid
    d, d0 = new.json('data/taipei.json'), old.json('data/taipei.json'); z, m = heights(d); z0, m0 = heights(d0)
    say([d['nx'], d['ny'], d['d'], d.get('y0', 0), d0.get('y0', 0)] == [SX / 20, (SY - Y0) / 20, 20, Y0, OY0] and z.size == m.size == d['nx'] * d['ny'], 'size of the grid', dict(nx=d['nx'], ny=d['ny'], d=d['d'], y0=d.get('y0', 0), zo=d.get('zo'), lowest=float(z.min()) / 100, highest=float(z.max()) / 100))
    n = z0.shape; lo_ = (OY0 - Y0) // 20; zo_, mo_ = z[lo_:lo_ + n[0], :n[1]], m[lo_:lo_ + n[0], :n[1]]; e = zo_ != z0;  # the rows of the strip in the south come first
    say(not e.any(), 'heights of the old part unchanged', dict(cells=int(e.size), different=int(e.sum()), worst_cm=int(np.abs(zo_ - z0).max())))
    grown = Y0 < OY0; e = mo_ != m0; lst, want = mask_changed(m0, grown); say(not (mo_ != want).any(), 'mask of the old part unchanged but for the cells of mask_changed.csv', dict(different=int(e.sum()), listed=lst, not_as_listed=int((mo_ != want).sum()), values=sorted(map(int, np.unique(m))), old_values=sorted(map(int, np.unique(m0)))))
    edge = d.get('zo') is not None and int((z == round(d['zo'] * 100)).sum()) or int((np.abs(z) >= 32767).sum()); say(edge == 0, 'no height at the end of its number range', edge)
    # steps between neighbours, holes: a cell more than 12 m from every one of its eight neighbours (on a steep hillside or a ridge some of them are near it)
    def rough(q, msk):
        D = np.concatenate([np.abs(np.diff(q, axis=0)).ravel(), np.abs(np.diff(q, axis=1)).ravel()]) / 100; pad = np.pad(q, 1, mode='edge'); N = np.stack([pad[1 + a_:1 + a_ + q.shape[0], 1 + b_:1 + b_ + q.shape[1]] for a_ in (-1, 0, 1) for b_ in (-1, 0, 1) if a_ or b_]); s = np.abs(N - q).min(axis=0) / 100
        return dict(cells=int(q.size), steps_over_10m=int((D > 10).sum()), largest_step=float(D.max()), spikes=int((s > 12).sum())), s > 12
    r1, _ = rough(z0, m0); r2, sp = rough(z, m); note('steps in the ground', dict(before=r1, now=r2)); say(r2['spikes'] <= r1['spikes'], 'no holes or spikes in the grid', [[int(i * 20 + 10), int(j * 20 + 10 + Y0), float(z[j, i]) / 100] for j, i in np.argwhere(sp)[:8]])
    # the seam: the height across it changes as much as from any column to the next beside it
    if SX > OX: c = OX // 20; q = [float(np.abs(z[lo_:lo_ + n[0], k] - z[lo_:lo_ + n[0], k - 1]).mean()) / 100 for k in range(c - 4, c + 5)]; say(q[4] < 1.6 * max(q[:4] + q[5:]), 'seam to the east: mean step across it, m', dict(seam=round(q[4], 2), beside=[round(v, 2) for v in q[:4] + q[5:]]))
    for name, c in (('north', (OY - Y0) // 20),) * (SY > OY) + (('south', lo_),) * (Y0 < OY0): q = [float(np.abs(z[k, :OX // 20] - z[k - 1, :OX // 20]).mean()) / 100 for k in range(c - 4, c + 5)]; say(q[4] < 1.6 * max(q[:4] + q[5:]), f'seam to the {name}: mean step across it, m', dict(seam=round(q[4], 2), beside=[round(v, 2) for v in q[:4] + q[5:]]))
    # ---- buildings
    b, b0 = d['buildings'], d0['buildings']; e = [k for k in range(len(b0)) if k >= len(b) or b[k] != b0[k]]; say(not e, 'the old buildings come first, unchanged', dict(old=len(b0), now=len(b), different=len(e), first=e[:5]))
    g = np.array([np.array(q[1:], float).reshape(-1, 2).mean(axis=0) for q in b[len(b0):]]).reshape(-1, 2); o = inold(g[:, 0], g[:, 1]); out = ((g < [0, Y0]) | (g > [SX, SY])).any(axis=1); note('new buildings', dict(in_the_new_part=int((~o).sum()), in_the_old_part=int(o.sum()), highest=max((q[0] for q in b[len(b0):]), default=0) / 10))
    short = [k for k, q in enumerate(b) if len(q) < 7 or len(q) % 2 == 0 or not q[0] > 0]; say(not out.any() and not short, 'every building has a height and three corners inside the map', dict(outside=int(out.sum()), broken=short[:5])); same = collections.Counter(json.dumps(q[1:]) for q in b); dup = sum(v - 1 for v in same.values()); say(dup <= sum(v - 1 for v in collections.Counter(json.dumps(q[1:]) for q in b0).values()), 'no building twice', dup)
    # ---- tiles
    T = (new.json('models/taipei/tiles.json') or {}).get('tiles', []); names = {t['file'][:-5]: t for t in T}; want = {f't_{i}_{j}': (i, j) for i in range(NI) for j in range(NJ0, NJ)}; files = set(new.ls('models/taipei')); miss = [k for k in want if k not in names or k + '.gltf' not in files]; say(not miss and len(T) == len(want), f'{len(want)} tiles', dict(listed=len(T), missing=miss[:12], n_missing=len(miss), not_wanted=[k for k in names if k not in want][:5]))
    wrong = [k for k, (i, j) in want.items() if k in names and [names[k][q] for q in ('x0', 'x1', 'y0', 'y1')] != [i * TS, (i + 1) * TS, j * TS, (j + 1) * TS]]; say(not wrong, 'tiles listed at their places', wrong[:8])
    fp, fp0 = ((q.json('models/taipei/footprints.json') or {}).get('tiles', {}) for q in (new, old)); e = [k for k in want if k not in fp]; say(not e, 'footprints of every tile', dict(missing=e[:12], n_missing=len(e), buildings=sum(len(t['b']) for t in fp.values())))
    e = {k: [len(fp0[k]['b']), len(fp[k]['b'])] for k in fp0 if k in fp and fp[k]['b'] != fp0[k]['b']}; lost = {}
    for k in e:
        c0 = [np.array(q[1:], float).reshape(-1, 2).mean(axis=0) / 10 for q in fp0[k]['b']]; c1 = np.array([np.array(q[1:], float).reshape(-1, 2).mean(axis=0) / 10 for q in fp[k]['b']]).reshape(-1, 2); gone = [[round(float(v)) for v in c] for c in c0 if not len(c1) or np.hypot(*(c1 - c).T).min() > 3]
        if gone: lost[k] = gone
    edge_ = sum(c[0] > OX - 60 or c[1] > OY - 60 or c[1] < LOW + 60 for L in lost.values() for c in L); deep = sum(map(len, lost.values())) - edge_  # a building across the old border was cut there and is whole now: its middle moves
    say(deep <= 1 and edge_ <= 60, # 1: the glasshouse beside the herbarium of the botanical garden [2353, 2994]; the outline of the herbarium in the map of 2026-12 covers it
          'no building of the old tiles lost', dict(tiles_with_other_footprints=len(e), counts={k: v for k, v in e.items() if v[0] != v[1]}, lost=deep, moved_or_gone_within_60m_of_the_old_border=edge_, where=dict(list(lost.items())[:6])))
    rd, off, far, thin, sizes, tris = {}, {}, {}, [], {}, [0, 0, 0]
    for k, (i, j) in want.items():
        if k in miss: continue
        q, bad = gltf(new, 'models/taipei/', k + '.gltf')
        if bad: rd[k] = bad[:3]
        if not q: continue
        sizes[k] = q['bytes']; tris[1 if i * TS >= OX or j * TS >= OY or j * TS < OY0 else 0] += q['tris']
        if q['names'] and q['lo'][0] < 1e8:
            box = [q['lo'][0] + SX / 2, q['hi'][0] + SX / 2, SY / 2 - q['hi'][2], SY / 2 - q['lo'][2]]; o = max(i * TS - box[0], box[1] - (i + 1) * TS, j * TS - box[2], box[3] - (j + 1) * TS); far[k] = o  # how far it reaches out of its square
            if o > 400: off[k] = [round(v) for v in box]
        if len(fp.get(k, {}).get('b', [])) and not any('build' in s or 'land' in s for s in q['names']): thin.append(k)
        if k in fp0:
            q0, _ = gltf(old, 'models/taipei/', k + '.gltf'); tris[2] += q0['tris'] if q0 else 0
            if q0 and (lost_ := set(q0['names']) - set(q['names']) - set(REPLACED.get(k, '').split())): rd.setdefault(k, []).append(f'meshes gone: {sorted(lost_)[:12]}')
    say(not rd, 'every tile is a readable glTF with its files and the meshes it had', rd); say(not off, 'the meshes of every tile are where the tile is', dict(off=off, furthest_out_m=round(max(far.values(), default=0)))); say(not thin, 'no tile with buildings on the list and none in the model', thin)
    if sizes: top = sorted(sizes.items(), key=lambda q: -q[1])[:4]; note('tiles', dict(MB=round(sum(sizes.values()) / 1e6, 1), largest={k: round(v / 1e6, 2) for k, v in top}, triangles=dict(old_part=tris[0], old_part_before=tris[2], new_part=tris[1])))
    f0 = set(old.ls('models/taipei')); gone = sorted(f0 - files); say(not gone, 'no file of the old tiles gone (inst.json, walls.json)', gone[:8]); e = [k for k in want if k not in miss and k + '.inst.json' not in files]; note('tiles without inst.json (the game asks for it, gets 404 and goes on)', len(e))
    # ---- streets
    osm, osm0 = new.json('data/taipei_osm.json'), old.json('data/taipei_osm.json'); R, R0 = roads_of(osm), roads_of(osm0); AL = [r for r in R if r.al]; ST = [r for r in R if not r.al]  # the streets are held against the old ones, the lanes by themselves
    now, worst = over_roads(new, inold, a.size, Y0); was, _ = over_roads(old, inold, a.old_size, OY0); W = was['old part']; tell = lambda q: {k: v for k, v in q.items() if k != 'old'}; note('buildings on a carriageway, before', W); note('buildings on a carriageway, now', now); note('the worst in the new part', [tell(q) for q in worst if not q['old']][:12]); note('the worst in the old part', [tell(q) for q in worst if q['old']][:6])
    say(now['old part']['middle_m_per_km'] <= W['middle_m_per_km'] * 1.1 + .2, 'old part: no more buildings over the middle of a street than before'); grown and say(now['new part']['middle_m_per_km'] <= W['middle_m_per_km'] * LIM['over_road'] + .5, 'new part: about as few buildings over the middle of a street as in the old one'); grown and say(now['new part']['carriageway_share_pct'] <= W['carriageway_share_pct'] * LIM['over_road'] + .1, 'new part: about as little of the carriageway under buildings')
    if AL:
        o_, w_ = over_roads(new, inold, a.size, Y0, True); km_ = lambda f: round(sum(along(r.p, .5)[2][-1:].sum() for r in AL if f(r)) / 1000, 1); note('lanes', dict(n=len(AL), km=km_(lambda r: 1), to_walk_in_km=km_(lambda r: r.w < 2.5), one_car_wide_km=km_(lambda r: 2.5 <= r.w < 5.5 and not r.one))); note('buildings on a lane', o_); note('the worst', [tell(q) for q in w_][:12])
        q_ = [o_[k]['middle_m_per_km'] for k in o_]; say(max(q_) <= W['middle_m_per_km'] * LIM['over_road'] + .5 and max(o_[k]['carriageway_share_pct'] for k in o_) <= W['carriageway_share_pct'] * LIM['over_road'] + .1, 'lanes: as few buildings on them as on the streets of the new part')
    def steep(R, z, size, y0):
        L = []; km = [0., 0.]; ks = [0., 0.]
        for r in R:
            if not r.ok or r.c > 4 or '快速' in r.n: continue  # the expressways are not driven
            c, t, s = along(r.p, 10.)
            if len(c) < 2: continue
            h = bilinear(z, c[:, 0], c[:, 1], 20, y0); k = np.arange(len(c)); a_, b_ = np.maximum(k - 1, 0), np.minimum(k + 1, len(c) - 1); gr = np.abs(h[b_] - h[a_]) / np.maximum(s[b_] - s[a_], 1); o = inold(c[:, 0], c[:, 1]); at = ((c > (0, y0)) & (c < size)).all(axis=1); gr = np.where(at, gr, 0)
            for w in (0, 1): u = at & (o if w == 0 else ~o); km[w] += u.sum() / 100; ks[w] += (u & (gr > LIM['grade'])).sum() / 100
            if (gr > LIM['grade']).any(): q = int(gr.argmax()); L.append(dict(road=r.n or f'(no name, class {r.c})', at=[round(float(v)) for v in c[q]], pct=round(100 * float(gr[q])), m=int((gr > LIM['grade']).sum()) * 10, old=bool(o[q])))
        return sorted(L, key=lambda q: -q['pct']), dict(old_part_km=round(km[0], 1), old_part_steep_km=round(ks[0], 2), new_part_km=round(km[1], 1), new_part_steep_km=round(ks[1], 2))
    S, s1 = steep(ST, z, a.size, Y0); S0, s0 = steep(R0, z0, a.old_size, OY0); note('streets over 20 % before (the grid alone, before the game smooths it for the roads)', s0); note('streets over 20 % now', s1); note('the steepest, new part', [tell(q) for q in S if not q['old']][:15]); note('the steepest, old part', [tell(q) for q in S if q['old']][:5])
    say(s1['old_part_steep_km'] <= s0['old_part_steep_km'] + .1, 'old part: no more steep streets than before'); say(not [q for q in S if not q['old'] and q['pct'] > 100 * LIM['cliff_new_part']], f'new part: no street over {round(100 * LIM["cliff_new_part"])} %', [tell(q) for q in S if not q['old'] and q['pct'] > 100 * LIM['cliff_new_part']][:12])
    if AL: S2, s2 = steep(AL, z, a.size, Y0); note('lanes over 20 %', s2); say(not [q for q in S2 if q['pct'] > 100 * LIM['cliff_new_part']], f'no lane over {round(100 * LIM["cliff_new_part"])} %', [tell(q) for q in S2 if q['pct'] > 100 * LIM['cliff_new_part']][:12])
    wet = collections.Counter()
    for r in R:
        if r.ok and r.c <= 4: c, _, _ = along(r.p, 10.); q = m[np.clip(((c[:, 1] - Y0) / 20).astype(int), 0, m.shape[0] - 1), np.clip((c[:, 0] / 20).astype(int), 0, m.shape[1] - 1)] if len(c) else np.zeros(0); wet[r.n] += int((q == 0).sum()) * 10
    note('streets on the ground that run over water in the mask, m', dict((k or '(no name)', v) for k, v in wet.most_common(8) if v))
    (E, L, XY), (E0, L0, XY0) = graph(R, SX, SY, Y0), graph(R0, OX, OY, OY0); mid = lambda e, XY: ((XY[e[0]][0] + XY[e[1]][0]) / 2, (XY[e[0]][1] + XY[e[1]][1]) / 2)
    def km(E, L, XY, al=False): o = [bool(inold(*mid(e, XY))) for e in E]; f = lambda w, l: round(sum(e[3] for e, v, q in zip(E, L, o) if q == w and (v or not l) and e[2].al == al) / 1000, 1); return dict(edges=len(E), live=sum(L), old_part=dict(lanes_km=f(True, False), live_km=f(True, True)), new_part=dict(lanes_km=f(False, False), live_km=f(False, True)))
    k1, k0 = km(E, L, XY), km(E0, L0, XY0); note('streets that hang together, before', k0); note('streets that hang together, now', k1); AL and note('lanes that hang together with them (the rest: dead ends, nobody drives there by itself)', km(E, L, XY, True))
    grid = collections.defaultdict(list)
    for e, v in zip(E, L):
        if v:
            for q in range(int(e[3] // 5) + 1): f = min(1, q * 5 / e[3]); x, y = XY[e[0]][0] + (XY[e[1]][0] - XY[e[0]][0]) * f, XY[e[0]][1] + (XY[e[1]][1] - XY[e[0]][1]) * f; grid[int(x // 10), int(y // 10)].append((x, y))
    near = lambda x, y, r: any((x - u) ** 2 + (y - v) ** 2 < r * r for i in (-1, 0, 1) for j in (-1, 0, 1) for u, v in grid.get((int(x // 10) + i, int(y // 10) + j), ()))
    lost, dead = collections.Counter(), collections.Counter()
    for e, v in zip(E0, L0):
        if v and not near(*mid(e, XY0), 8): lost[e[2].n or '(no name)'] += e[3]
    for e, v in zip(E, L):
        if not v and not e[2].al and not inold(*mid(e, XY)): dead[e[2].n or '(no name)'] += e[3]
    say(sum(lost.values()) / 1000 <= LIM['live_lost_km'], 'streets of the old part that could be driven and cannot any more, km of lanes', dict(km=round(sum(lost.values()) / 1000, 2), where={k: round(v) for k, v in lost.most_common(8)})); q = k1['new_part']; q0 = k0['old_part']; grown and say(q['live_km'] / max(q['lanes_km'], .1) > .9 * q0['live_km'] / q0['lanes_km'], 'new part: the streets hang together about as well', dict(share=round(q['live_km'] / max(q['lanes_km'], .1), 3), share_old=round(q0['live_km'] / q0['lanes_km'], 3), cut_off_m={k: round(v) for k, v in dead.most_common(10)}))
    js = new.read('game.js').decode(); c = re.search(r'const TP_CIRCUITS = \[.*?\n((?:  \[\[.*\n)+)\];', js); P = [json.loads('[' + re.sub(r'\]\],.*', ']]', l).strip() + ']')[0] for l in c.group(1).strip().split('\n')] if c else []; n_ = len(P); P += [json.loads(l) for l in re.findall(r"n: '[^']+', loop: (\[\[.*?\]\])", js)]; e = [[k, *p] for k, l in enumerate(P) for p in l if not near(*p, 10) and not any(near(p[0] + a_, p[1] + b_, 10) for a_ in range(-40, 41, 10) for b_ in range(-40, 41, 10))]; say(n_ >= 3 and not e and all(0 < p[0] < SX and Y0 < p[1] < SY for l in P for p in l), 'the corners of the circuits and starting places within 40 m of a street one can drive', dict(circuits=n_, other_starting_places=len(P) - n_, far=e))
    # ---- what refers to the streets by their number, and what else lies on the map
    pk = new.json('data/parking.json')
    if pk: far = [r[:3] for r in pk['rows'] if not (0 <= r[0] < len(R)) or np.hypot(*(along(R[r[0]].p, 2.)[0] - [r[3] / 10, r[4] / 10]).T).min(initial=1e9) > R[r[0]].w / 2 + 12]; pk0 = old.json('data/parking.json'); f0 = [r for r in pk0['rows'] if np.hypot(*(along(R0[r[0]].p, 2.)[0] - [r[3] / 10, r[4] / 10]).T).min(initial=1e9) > R0[r[0]].w / 2 + 12]; say(pk['roads'] == len(ST) and len(far) <= len(f0) * (len(pk['rows']) / len(pk0['rows'])) * 1.5 + 5, 'parking spaces: each beside the street whose number it has', dict(roads=pk['roads'], streets=len(ST), rows=len(pk['rows']), rows_before=len(pk0['rows']), not_there=len(far), not_there_before=len(f0)))
    count = {}
    def tally(name, new_, old_, xy):
        f = lambda L: [xy(q) for q in L]; A, B = f(new_), f(old_); o = sum(1 for p in A if p[0] < OX and LOW <= p[1] < OY); count[name] = dict(before=len(B), old_part=o, new_part=len(A) - o); return o >= LIM['kept'] * sum(1 for p in B if p[0] < OX and LOW <= p[1] < OY)
    dm = lambda k: lambda q: (q[k] / 10, q[k + 1] / 10); short = [k for k, at in (('signals', dm(0)), ('crossings', dm(0)), ('trees', dm(0)), ('green', dm(1)), ('bridges', dm(6)), ('landmarks', lambda q: (q['p'][0] / 10, q['p'][1] / 10)), ('roads', dm(6))) if not tally(k, osm[k], osm0[k], at)]
    if pk and not tally('parking', pk['rows'], pk0['rows'], dm(3)): short.append('parking')
    fu, fu0 = new.json('data/furniture.json'), old.json('data/furniture.json')
    for k, v in fu0.items():
        if isinstance(v, list) and v and isinstance(v[0], list) and k not in ('names', 'cabk') and not tally('furniture ' + k, fu.get(k, []), v, dm(0)): short.append('furniture ' + k)
    for k, u, v in zip(('covers', 'lamps'), ground(new), ground(old)):
        if not tally('ground ' + k, u.tolist(), v.tolist(), tuple): short.append('ground ' + k)
        near_ = set(map(tuple, np.round(u * 2).astype(int))); off = sum(not any((p + a_, q + b_) in near_ for a_ in (-1, 0, 1) for b_ in (-1, 0, 1)) for p, q in np.round(v * 2).astype(int).tolist()); say(off <= (1 - LIM['kept']) * len(v), f'{k} of ground.bin where they were', dict(before=len(v), not_within_half_a_metre=off))
    note('on the map: before, in the old part now, in the new part', {k: list(v.values()) for k, v in count.items()})
    say(not short, f'at least {round(100 * LIM["kept"])} % of what the old part had is there', short); empty = [k for k, v in count.items() if v['before'] >= 100 and v['new_part'] == 0]; grown and say(not empty, 'nothing stops at the old border', empty)
    sk = new.json('data/skyline.json')
    if sk: e = [t.get('name') or '(no name)' for t in sk['towers'] if all(0 < p[0] < SX and Y0 < p[1] < SY for p in t['ring'])]; say(not e, 'no tower of the skyline inside the map', dict(n=len(e), which=e[:6])); note('skyline', dict(centre=sk['centre'], nearest_ring=sk['radii'][0], corner_of_the_map=round(max(math.dist(sk['centre'], (SX, y)) for y in (Y0, SY)))))


# ================= in the game =================
LIB = r"""([OX, OY, LOW]) => { const T = TGP, c = T.car, R = TGPRoam, N = R.net, W = T.W, M = W.M, P = TGPPolice, z0 = M.z0 ?? M.sz / 2, X = window.MC = { OX, OY, z0 }; /* the version to compare with has no z0 yet: there both halves are alike */
 X.D = (x, z) => [Math.round(x + M.sx / 2), Math.round(z0 - z)]; X.w = (X_, Y_) => [X_ - M.sx / 2, z0 - Y_]; X.old = (x, z) => x + M.sx / 2 < OX && z0 - z < OY && (LOW === null || z0 - z >= LOW); X.pt = e => +(e.pt || 0); /* the part of the streets it belongs to: 1 the largest */ X.was = e => X.old(...X.mid(e)) && !(X.pt(e) > 1); /* streets nobody could drive in before, across the river, are new wherever they lie */ X.sz = [M.sx, M.sz]; X.H = TGPLife.state && TGPLife.state.c ? TGPLife.state.c.H : R.floor;
 X.mid = e => [N.X[e.a] + e.tx * e.l / 2, N.Z[e.a] + e.tz * e.l / 2]; X.dist = t => Math.hypot(Math.max(t.x0 - c.x, 0, c.x - t.x1), Math.max(t.z0 - c.z, 0, c.z - t.z1));
 // squares of 1400 m that reach into the new part and have streets, for each part of the streets by itself: one place in the middle of each and one 450 to 750 m along the streets before it
 X.cells = all => { const o = []; for (let i = 0; i * 1400 < M.sx; i++) for (let j = Math.floor((2 * z0 - M.sz) / 1400); j * 1400 < 2 * z0; j++) for (const pt of new Set(N.live.map(X.pt))) { const L = N.live.filter(e => { if (X.pt(e) !== pt) return false; const [a, b] = X.D(...X.mid(e)); return a >= i * 1400 && a < i * 1400 + 1400 && b >= j * 1400 && b < j * 1400 + 1400 && (all || !X.was(e)); }), km = L.reduce((a, e) => a + e.l, 0) / 1000; if (km < 2) continue; const [cx, cz] = X.w(i * 1400 + 700, j * 1400 + 700);
   const near = L.filter(e => e.l > 12).sort((a, b) => Math.hypot(X.mid(a)[0] - cx, X.mid(a)[1] - cz) + a.r.c * 60 - Math.hypot(X.mid(b)[0] - cx, X.mid(b)[1] - cz) - b.r.c * 60)[0]; if (!near) continue; const F = P.field(...X.mid(near), near.tx, near.tz), s = N.live.filter(e => e.l > 25 && e.r.c <= 4 && F.D[e.id] > 450 && F.D[e.id] < 750 && (all || !X.was(e)) && Math.hypot(X.mid(e)[0] - X.mid(near)[0], X.mid(e)[1] - X.mid(near)[1]) > 250).sort((a, b) => a.r.c - b.r.c || F.D[b.id] - F.D[a.id])[0];
   o.push({ cell: pt > 1 ? [i, j, 'part ' + pt] : [i, j], km: +km.toFixed(1), to: X.mid(near), name: near.r.n || '(no name)', from: s ? X.mid(s) : X.mid(near), dir: s ? [s.tx, s.tz] : [near.tx, near.tz], id: near.id, way: s ? Math.round(F.D[s.id]) : 0 }); } return o; };
 // the widest streets that lead from the old part into the new one, over each seam: 400 m before to 250 m after
 X.seams = n => { const o = []; for (const [k, at] of [['east', p => p[0] - OX], ['north', p => p[1] - OY], ['south', p => LOW === null ? -1 : LOW - 1e-6 - p[1]]]) for (const pt of new Set(N.live.map(X.pt))) { const L = N.live.filter(e => { const a = X.D(N.X[e.a], N.Z[e.a]), b = X.D(N.X[e.b], N.Z[e.b]); return X.pt(e) === pt && at(a) < 0 && at(b) >= 0 && (k === 'east' ? a[1] < OY && (LOW === null || a[1] >= LOW) : a[0] < OX); }).sort((a, b) => b.r.w - a.r.w), seen = new Set(); for (const e of L) { if (seen.has(e.r.n) || seen.size >= n) continue; let f = e, d = 0; while (d < 250) { const g = N.next[f.id].slice().sort((a, b) => (b.tx * f.tx + b.tz * f.tz + (b.r.n === e.r.n)) - (a.tx * f.tx + a.tz * f.tz + (a.r.n === e.r.n)))[0]; if (!g) break; f = g; d += g.l; } if (X.old(...X.mid(f))) continue;
   const F = P.field(...X.mid(f), f.tx, f.tz), s = N.live.filter(q => q.l > 12 && X.old(...X.mid(q)) && F.D[q.id] > 480 && F.D[q.id] < 750).sort((a, b) => a.r.c - b.r.c || F.D[a.id] - F.D[b.id]).find(q => { let g = q; for (let i = 0; i < 80 && g; i++) { if (g === e) return true; g = F.best(g); } return false; }); if (!s) continue; seen.add(e.r.n);
   o.push({ seam: k, name: e.r.n || '(no name)', from: X.mid(s), dir: [s.tx, s.tz], to: X.mid(f), id: f.id, way: Math.round(F.D[s.id]) }); } } return o; };
 X.count = () => { const f = (q, l) => +(N.E.filter(e => X.old(...X.mid(e)) === q && (e.on || !l)).reduce((a, e) => a + e.l, 0) / 1000).toFixed(1); return { size: X.sz, z0, parts: N.parts || 1, tiles: M.tiles.length, buildings: M.blds.length, trees: M.env.trees.length, edges: N.E.length, live: N.live.length, old_part: { lanes_km: f(true), live_km: f(true, 1) }, new_part: { lanes_km: f(false), live_km: f(false, 1) }, junctions_with_lights: N.J.length, zebras: N.zebra.length }; };
 // the cruise follows the shortest way to a place: every new route of the driver is laid towards it from its first street on
 X.go = q => { const e = N.E[q.id]; X.F = P.field(...q.to, e.tx, e.tz); X.goal = q.to; }; X.free = () => { X.F = null; };
 X.guide = () => { const r = R.D.R; if (X.F && r && r.mc !== X.F) { r.mc = X.F; r.pick = e => X.F.best(e); r.list.length = Math.min(r.list.length, 1); P.grow(r); r.P = r.P; } };
 X.start = () => { X.rec = { t0: performance.now(), crash: null, D: [], m: 0, still: 0, stillMax: 0, stillAt: null, off: 0, offAt: [], up: 0, upAt: null, late: new Map(), lateMax: 0, lateAt: [], nan: 0, back: 0, x: c.x, z: c.z, l: performance.now() }; if (!X.on) { X.on = true; requestAnimationFrame(X.tick); } };
 X.tick = () => { const n = performance.now(), r = X.rec, dt = n - r.l; r.l = n; r.D.push(dt); X.guide(); if (!r.crash && window.TGPIncident && TGPIncident.active) r.crash = X.D(c.x, c.z); if (![c.x, c.y, c.z, c.vx, c.psi].every(Number.isFinite)) r.nan++; const d = Math.hypot(c.x - r.x, c.z - r.z); if (d > 12) r.back++; else r.m += d; r.x = c.x; r.z = c.z;
  if (Math.hypot(c.vx, c.vy) < 0.4) { r.still += dt / 1000; if (r.still > r.stillMax) { r.stillMax = r.still; r.stillAt = X.D(c.x, c.z); } } else r.still = 0; if (!R.onRoad(c.x, c.z, 0.2)) { r.off += dt / 1000; if (r.offAt.length < 6 && (!r.offAt.length || Math.hypot(r.offAt[r.offAt.length - 1][0] - X.D(c.x, c.z)[0], r.offAt[r.offAt.length - 1][1] - X.D(c.x, c.z)[1]) > 20)) r.offAt.push(X.D(c.x, c.z)); }
  const u = Math.abs(c.y - R.floor(c.x, c.z)); if (u > r.up || u !== u) { r.up = u; r.upAt = X.D(c.x, c.z); } for (const t of W.activeTiles) { if (X.dist(t) > 60) { r.late.delete(t.file); continue; } if (W.tiles.some(q => q.t === t)) { r.late.delete(t.file); continue; } const s = (r.late.get(t.file) || 0) + dt / 1000; r.late.set(t.file, s); if (s > r.lateMax) { r.lateMax = s; r.lateAt = [t.file.split('/').pop(), ...X.D(c.x, c.z)]; } } requestAnimationFrame(X.tick); };
 X.sum = () => { const r = X.rec, D = r.D.slice(3).sort((a, b) => a - b), q = f => +(D[Math.floor(D.length * f)] || 0).toFixed(1); return { s: +((performance.now() - r.t0) / 1000).toFixed(0), m: Math.round(r.m), at: X.D(c.x, c.z), to_go: X.goal ? Math.round(Math.hypot(c.x - X.goal[0], c.z - X.goal[1])) : null, frame_ms: { p50: q(.5), p95: q(.95), p99: q(.99), max: q(.9999), over_50: D.filter(v => v > 50).length, n: D.length }, crash: r.crash, still_s: +r.stillMax.toFixed(0), still_at: r.stillAt, off_s: +r.off.toFixed(1), off_at: r.offAt, set_back: r.back, over_the_ground_m: +(+r.up).toFixed(2), over_at: r.upAt, tile_late_s: +r.lateMax.toFixed(1), tile_late: r.lateAt, nan: r.nan, tiles: W.tiles.length, blocks: [...R.blocks.map.values()].filter(b => b.done).length, nearest_police_car_m: (F => Math.round(Math.min(...P.cars.map(o => P.way(o, F).d))))(P.field(c.x, c.z, Math.cos(c.psi), -Math.sin(c.psi))) }; };
 return X.count(); }"""

STREETS = r"""() => { const X = MC, N = TGPRoam.net, H = X.H, S = [], J = [], km = [0, 0], st = [0, 0], hi = [0, 0]; const hist = [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0]]; for (const e of N.live) { if (e.s < 0) continue; const o = X.old(...X.mid(e)) ? 0 : 1, n = Math.max(1, Math.round(e.l / 2)); let was = null, run = 0; for (let k = 0; k <= n; k++) { const f = e.l * k / n, h = H(N.X[e.a] + e.tx * f, N.Z[e.a] + e.tz * f); if (!Number.isFinite(h)) { J.push(['not a number', ...X.D(N.X[e.a] + e.tx * f, N.Z[e.a] + e.tz * f)]); break; } if (was !== null) { const d = e.l / n, g = Math.abs(h - was) / d; km[o] += d / 1000; hist[o][g < .05 ? 0 : g < .1 ? 1 : g < .15 ? 2 : g < .2 ? 3 : 4] += d / 1000; if (g > .2) { st[o] += d / 1000; const q = X.D(N.X[e.a] + e.tx * f, N.Z[e.a] + e.tz * f); S.push([e.r.n || '(no name)', ...q, Math.round(g * 100), o]); } hi[o] = Math.max(hi[o], g); } was = h; } }
 const by = new Map(); for (const s of S) { const k = s[0] + s[4], q = by.get(k); if (!q || q.pct < s[3]) by.set(k, { road: s[0], at: [s[1], s[2]], pct: s[3], new_part: !!s[4], m: (q ? q.m : 0) + 2 }); else q.m += 2; } return { km: km.map(v => +v.toFixed(1)), over_20pct_km: st.map(v => +v.toFixed(2)), steepest_pct: hi.map(v => Math.round(v * 100)), km_by_grade_0_5_10_15_20: hist.map(l => l.map(v => +v.toFixed(1))), list: [...by.values()].sort((a, b) => b.pct - a.pct), broken: J.slice(0, 5) }; }"""

LINE = r"""() => { const R = TGPRoam, N = R.net, L = []; let m = 0, off = 0, far = 0, wrong = 0; for (const e of N.live) for (const f of N.next[e.id]) { const W = [e, f, (N.next[f.id] || [])[0]].filter(Boolean), P = R.line(W, 0, true); for (let i = 1; i < P.n - 1; i++) { const x = P.x[i], z = P.z[i], d = Math.hypot(x - P.x[i - 1], z - P.z[i - 1]); m += d; if (!R.onRoad(x, z, 0)) { let q = .2; while (q < 8 && !R.onRoad(x, z, -q)) q += .2; off += d; far = Math.max(far, q); L.push([+q.toFixed(1), ...MC.D(x, z), e.r.n || '-', f.r.n || '-']); }
  for (const q of W) if (!q.r.one && !q.r.tight) { const dx = x - N.X[q.a], dz = z - N.Z[q.a], a = dx * q.tx + dz * q.tz, s = dz * q.tx - dx * q.tz; if (a > 12 && a < q.l - 12 && s > -q.r.hw && s < -.4) wrong += d; } } } return { km: Math.round(m / 1000), off_m: Math.round(off), deepest_m: +far.toFixed(1), wrong_side_m: Math.round(wrong), worst: L.sort((a, b) => b[0] - a[0]).slice(0, 6) }; }"""
REACH = r"""() => { const T_ = TGP.car, X = MC, N = TGPRoam.net, P = TGPPolice; let r = 99; const rnd = () => (r = (r * 1103515245 + 12345) & 0x7fffffff) / 0x80000000, D = [[], []], here = X.pt(TGPPolice.near(T_.x, T_.z, Math.cos(T_.psi), -Math.sin(T_.psi))), E = N.live.filter(e => X.pt(e) === here), cars = P.cars.map(o => X.D(o.x, o.z)); const S = E.reduce((a, e) => a + e.l, 0); for (let i = 0; i < 160; i++) { let v = rnd() * S, e = E[0]; for (const q of E) if ((v -= q.l) <= 0) { e = q; break; } const [x, z] = X.mid(e), F = P.field(x, z, e.tx, e.tz); D[X.old(x, z) ? 0 : 1].push(Math.min(...P.cars.map(o => P.way(o, F).d))); } const s = L => { L.sort((a, b) => a - b); return L.length ? { n: L.length, mean_m: Math.round(L.reduce((a, b) => a + b, 0) / L.length), p90_m: Math.round(L[Math.floor(L.length * .9)]), max_m: Math.round(L[L.length - 1]) } : null; }; return { cars_at: cars, cars_in_reach: P.cars.filter(o => X.pt(o.R.list[0]) === here).length, lanes_km: +(S / 1000).toFixed(1), old_part: s(D[0]), new_part: s(D[1]) }; }"""

# the cruise with the physics stepped by hand, as roam/sim.py does it: seconds of driving in every square
SWEEP = r"""async ([q, SEC]) => { const T = TGP, c = T.car, R = TGPRoam, X = MC; X.free(); T.czAuto(true, true); T.roamPlace(...q.to, ...q.dir); R.reset(); const DT = 1 / 240, o = { m: 0, off: 0, offAt: [], up: 0, upAt: null, nan: 0, jump: 0, jumpAt: null, vmax: 0, back: 0, hits: 0 }; let still = 0, sm = 0, sa = null, hit = c.wallT, streets = new Set(), g = 0, ga = null; for (let t = 0, n = 0; t < SEC; n++) { T.state.mode = 'race'; T.readInput(1 / 60); T.gearLogic(1 / 60, T.inp); const x0 = c.x, z0 = c.z, y0 = c.y; for (let i = 0; i < 4; i++) T.physicsStep(DT, T.inp); t += 1 / 60; T.state.t += 1 / 60; R.tick(1 / 60, c); if (window.TGPIncident && TGPIncident.phase) { TGPIncident.reset(); }
   if (![c.x, c.y, c.z, c.vx, c.psi].every(Number.isFinite)) { o.nan++; break; } const d = Math.hypot(c.x - x0, c.z - z0), v = Math.hypot(c.vx, c.vy); if (d > 6) o.back++; else { o.m += d; if (d > 2) o.jump++; } o.vmax = Math.max(o.vmax, v * 3.6); if (v < .4) { still += 1 / 60; if (still > sm) { sm = still; sa = X.D(c.x, c.z); } } else still = 0; if (!R.onRoad(c.x, c.z, .2)) { o.off += 1 / 60; const p = X.D(c.x, c.z), l = o.offAt[o.offAt.length - 1]; if (o.offAt.length < 4 && (!l || Math.hypot(l[0] - p[0], l[1] - p[1]) > 25)) o.offAt.push(p); }
   const u = Math.abs(c.y - R.floor(c.x, c.z)); if (u > o.up && t > 1) { o.up = u; o.upAt = X.D(c.x, c.z); } if (c.wallT !== undefined && c.wallT !== hit && c.wallT === c.now) { hit = c.wallT; o.hits++; } if (n % 30 === 0) { const s = R.street(c.x, c.z, Math.cos(c.psi), -Math.sin(c.psi)); if (s && s.r.n) streets.add(s.r.n); } T.state.mode = 'menu'; if (n % 240 === 0) await new Promise(r => setTimeout(r, 0)); }
 return { cell: q.cell, start: q.name, m: Math.round(o.m), still_s: Math.round(sm), still_at: sa, off_s: +o.off.toFixed(1), off_at: o.offAt, over_the_ground_m: +o.up.toFixed(2), over_at: o.upAt, vmax: Math.round(o.vmax), set_back: o.back, jumps: o.jump, frames_against_a_wall: o.hits, nan: o.nan, streets: [...streets].slice(0, 9), at: X.D(c.x, c.z) }; }"""

# the nearest streets to one side of the map that lead towards it
BORDER = r"""([side, n]) => { const X = MC, N = TGPRoam.net, [sx, sz] = X.sz, out = { east: [1, 0], north: [0, -1], south: [0, 1], west: [-1, 0] }[side], far = p => side === 'east' ? sx / 2 - p[0] : side === 'west' ? p[0] + sx / 2 : side === 'north' ? p[1] + X.z0 : sz - X.z0 - p[1]; const o = []; for (const pt of new Set(N.live.map(X.pt))) { let m = 0; const L = N.live.filter(e => X.pt(e) === pt && e.l > 6 && e.tx * out[0] + e.tz * out[1] > .75).sort((a, b) => far([N.X[a.b], N.Z[a.b]]) - far([N.X[b.b], N.Z[b.b]])); for (const e of L) { if (pt > 1 && far([N.X[e.b], N.Z[e.b]]) > 300) break; /* that part of the streets does not reach this border */ const p = X.mid(e); if (o.some(q => Math.hypot(q.p[0] - p[0], q.p[1] - p[1]) < 500)) continue; o.push({ p, dir: [e.tx, e.tz], name: e.r.n || '(no name)', left: Math.round(far([N.X[e.b], N.Z[e.b]])), out }); if (++m >= n) break; } } return o; }"""


class Page:
    """the free drive of one checkout in one page"""
    def __init__(self, br, url, a, phone=False, start='0', throttle=0, precise=False):
        import harness as H
        self.H = H; kw = dict(viewport=(390, 844), dpr=2) if phone else dict(viewport=(1280, 720), dpr=1)
        b = type('Phone', (), {'new_page': lambda _, **k: br.new_page(**k, has_touch=True, is_mobile=True)})() if phone else br
        self.g = g = H.Game(b, url, ['CZ', 'W', 'czAuto', 'car', 'roamPlace', 'CITY'], **kw); self.pg = pg = g.pg; self.lost = []; pg.on('response', lambda r: r.status >= 400 and not r.url.endswith('favicon.ico') and self.lost.append(f'{r.status} {r.url.split("/", 3)[-1]}')); pg.on('requestfailed', lambda r: r.url.startswith(url) and 'ERR_ABORTED' not in (r.failure or '') and self.lost.append(f'{r.failure} {r.url.split("/", 3)[-1]}'))
        self.cdp = pg.context.new_cdp_session(pg)
        if throttle: self.cdp.send('Emulation.setCPUThrottlingRate', {'rate': throttle})
        self.t = {}; t = time.time(); g.open(None if phone else 'high'); pg.wait_for_function('!!TGP.CITY.taipei', timeout=300000); self.t['city_s'] = round(time.time() - t, 2); self.t['heap_city'] = self.heap() if precise else None
        pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click(f'#czFrom button[data-v="{start}"]'); t = time.time(); g.start(until=('race',), timeout=300000); self.t['start_s'] = round(time.time() - t, 2); g.settle(timeout=300000); self.t['settled_s'] = round(time.time() - t, 2)
        self.count = pg.evaluate(LIB, [*a.old_size, a.old_y0 if a.y0 < a.old_y0 else None]); self.t['quality'] = pg.evaluate("TGP.q"); self.shots = a.shots
    def heap(self): self.cdp.send('HeapProfiler.collectGarbage'); time.sleep(.3); u = self.cdp.send('Runtime.getHeapUsage'); return dict(js_MB=round(u['usedSize'] / 1e6, 1), buffers_MB=round(u.get('backingStorageSize', 0) / 1e6, 1))
    def shot(self, name):
        if self.shots: os.makedirs(self.shots, exist_ok=True); self.pg.screenshot(path=os.path.join(self.shots, name + '.jpg'), type='jpeg', quality=82)
    def put(self, p, d): self.pg.evaluate("([p,d])=>{TGP.czAuto(false,true);TGP.roamPlace(p[0],p[1],d[0],d[1]);const c=TGP.car;c.vx=c.vy=c.r=0;}", [p, d]); time.sleep(.6); self.pg.wait_for_function("()=>!(TGP.W.tileBusy|0)", timeout=120000); time.sleep(1.4)
    def drive(self, q, every, limit, tag):
        """from q.from to q.to by the cruise, in real time; the traffic is random: after an accident the drive starts again, at most twice, and the result has the places"""
        hits = []
        while True:
            r = self.once(q, every, limit, tag)
            if r['crash']: hits.append(r['crash'])
            if not r['crash'] or len(hits) > 2: r['accidents'] = hits; return r
            self.pg.evaluate("()=>{TGPIncident.reset();MC.free();}")
    def once(self, q, every, limit, tag):
        E = self.pg.evaluate; self.put(q['from'], q['dir']); E("q=>{MC.go(q);TGP.CZ.lim=60;TGP.setup.autogas=true;TGP.czAuto(true,true);TGPRoam.D.R=null;MC.start()}", q); t0 = time.time(); m = -1e9; r = {}; n = 0
        while time.time() - t0 < limit:
            time.sleep(.5); r = E("MC.sum()")
            if r['m'] - m >= every: m = r['m']; n += 1; self.shot(f'{tag}_{n}_{r["at"][0]}_{r["at"][1]}')
            if r['to_go'] < 25 or r['crash']: break
        self.shot(f'{tag}_end_{r["at"][0]}_{r["at"][1]}'); return r


def driven(name, r, q):
    """the cruise may find a shorter way than the one the place was chosen by, but not one shorter than the straight line"""
    say(r['nan'] == 0 and not r['crash'] and r['m'] > math.dist(q['from'], q['to']) - 40 and r['over_the_ground_m'] <= LIM['under'] and r['tile_late_s'] <= LIM['late_s'] and r['still_s'] <= LIM['stuck_s'] and r['off_s'] <= max(2, LIM['off_share'] * r['s']) and (r['to_go'] is None or r['to_go'] < 25), name, r)


def seen(pg, H, a, name):
    """the ground as it is drawn, against the streets as they are laid out"""
    q = pg.evaluate(H.js('road_seen.js'), dict(step=a.step)); note(f'{name}: places looked from', q); T = collections.Counter(); S = [0] * 6; bad = []; oth = {}
    for i in range(0, q['places'], 200):
        r = pg.evaluate(H.js('road_seen.js'), {'from': i, 'to': i + 200}); T.update({k: r[k] for k in ('views', 'pts', 'hidden', 'above', 'crest', 'bare')}); S = [x + y for x, y in zip(S, r['seen'])]; bad += r['bad']
        for k, v in r['other'].items(): o = oth.setdefault(k, dict(n=0, at=[])); o['n'] += v['n']; o['at'] = (o['at'] + v['at'])[:3]
    cov = lambda b: b['what'].get('grass', 0) + b['what'].get('terrain', 0); C = sorted((b for b in bad if cov(b)), key=cov, reverse=True); old = lambda b: b['X'] < a.old_size[0] and b['Y'] < a.old_size[1] and not (a.y0 < a.old_y0 and b['Y'] < a.old_y0); n = max(1, T['pts'])
    f = lambda L: dict(places=len(L), metres_of_way=round(sum(b['m'] * cov(b) / b['bad'] for b in L)), with_lawn=sum('grass' in b['what'] for b in L))
    note(f'{name}: points', dict(T, road=S[1], paint=S[2], lawn=S[3], bare_ground=S[4], other=S[5])); note(f'{name}: carriageway hidden by lawn or ground', dict(old_part=f([b for b in C if old(b)]), new_part=f([b for b in C if not old(b)]))); note(f'{name}: other things on it', oth)
    say(T['views'] == q['places'] > 0 and n > 20 * T['views'] and q['bits'] == q['wanted_bits'] and (S[3] + S[4]) / n <= LIM['covered'] and not (C and cov(C[0]) > LIM['covered_view']), f'{name}: the road is seen where the road is', dict(share=round((S[3] + S[4]) / n, 6), most_in_one_view=cov(C[0]) if C else 0, worst=[dict(id=f'seen{b["i"]}', X=b['X'], Y=b['Y'], heading=b['heading'], points=b['pts'], what=b['what'], street=b['n']) for b in C[:8]]))
    if name.startswith('streets'): say(S[5] / n <= LIM['dressing'], f'{name}: no more paving and dividers on it than there were', round(S[5] / n, 6))


def game(a):
    import harness as H, instrument
    root = instrument.DEFAULT_OUT_ROOT; made = []
    def copy(src, tag): dst = os.path.join(root, f'map{tag}-{os.getpid()}'); instrument.instrument(src, dst, root); made.append((dst, src)); return dst
    k, n = map(int, a.part.split('/')); mode = a.mode; tag = 'phone' if a.phone else 'desk'
    if mode == 'perf': H.CHROME_ARGS.append('--enable-precise-memory-info')
    try:
        dst = copy(a.src, 'new')
        with H.serve(dst) as url, H.chrome(headless=not a.window) as br:
            if mode == 'perf': perf(a, br, url, copy, H); return
            if mode == 'seen':
                p = Page(br, url, a, a.phone); say(p.count['size'] == [a.size[0], a.size[1] - a.y0] and p.count['z0'] * 2 == a.size[1], 'the game has the map of this size', p.count); seen(p.pg, H, a, f'streets ({tag})'); E = p.g.errors; p.pg.close()
                for q in range(3):
                    g = H.Game(type('Phone', (), {'new_page': lambda _, **k: br.new_page(**k, has_touch=True, is_mobile=True)})() if a.phone else br, url, ['W', 'camera', 'renderer'], **(dict(viewport=(390, 844), dpr=2) if a.phone else dict(viewport=(1280, 720), dpr=1))); g.open(None if a.phone else 'high'); nm = g.taipei(q).split('\n')[0]; g.start(timeout=300000); g.settle(timeout=300000); seen(g.pg, H, a, f'circuit {q} ({tag})'); E = E + g.errors; g.pg.close()
                say(not E, 'no errors in the page', E[:5]); return
            p = Page(br, url, a, a.phone); pg = p.pg; E = pg.evaluate; say(p.count['size'] == [a.size[0], a.size[1] - a.y0] and p.count['z0'] * 2 == a.size[1], 'the game has the map of this size', p.count); note('loaded', p.t)
            if mode == 'roads':
                r = E(STREETS); L = r.pop('list'); note('the ground under the lanes as the game has it, [old part, new part]', r); note('over 20 %', L[:20]); say(not r['broken'] and r['steepest_pct'][1] <= 100 * LIM['cliff_new_part'], 'every lane on solid ground, none in the new part over 35 %', [q for q in L if q['new_part'] and q['pct'] > 35][:10])
                r = E(LINE); say(r['off_m'] <= 1000 * LIM['line_off'] * r['km'] and r['deepest_m'] <= LIM['line_deep'] and r['wrong_side_m'] <= 1000 * LIM['line_off'] * r['km'], 'the line of the cars stays on the asphalt and on its side, over every corner', r)
                r = E(REACH); note('police cars: way of the nearest to a random place', r); say(len(r['cars_at']) == 5 and all(0 < x < a.size[0] and a.y0 < y < a.size[1] for x, y in r['cars_at']), 'five police cars on the map')
                n_ = pg.locator('#czFrom button').count(); names = pg.locator('#czFrom button').all_inner_texts(); pg.close(); S = {}
                for q in range(n_):
                    v = Page(br, url, a, a.phone, str(q)); S[names[q]] = v.pg.evaluate("()=>{const c=TGP.car,R=TGPRoam,N=R.net,hx=Math.cos(c.psi),hz=-Math.sin(c.psi);let b=1e9,s=null;for(const e of N.live){if(e.tx*hx+e.tz*hz<.8)continue;const f=Math.max(0,Math.min(e.l,(c.x-N.X[e.a])*e.tx+(c.z-N.Z[e.a])*e.tz)),d=Math.hypot(c.x-N.X[e.a]-e.tx*f,c.z-N.Z[e.a]-e.tz*f);if(d<b){b=d;s=e;}}return {at:MC.D(c.x,c.z),street:s.r.n,to_the_middle_m:+b.toFixed(1),half_width:s.r.hw,on:R.onRoad(c.x,c.z,.3),people:TGPLife.state.people.length,cars:R.traffic.cars.filter(o=>o.on).length}}"); p.g.errors += v.g.errors; p.lost += v.lost; v.shot(f'start_{q}'); w = v.pg.evaluate("()=>{const c=TGP.car;return MC.pt(TGPPolice.near(c.x,c.z,Math.cos(c.psi),-Math.sin(c.psi)))}")
                    if w > 1: r = v.pg.evaluate(REACH); say(r['cars_in_reach'] == 5, f'from {names[q]}, where the streets are a part of their own, all five police cars can come', r)
                    v.pg.close()
                say(n_ >= 3 and all(v['on'] and v['to_the_middle_m'] < v['half_width'] and v['cars'] > 3 for v in S.values()), f'{n_} starting places, each on a lane one can drive', S)
            if mode == 'sweep':
                C = E(f"MC.cells({int(a.old_too)})"); note('squares of 1400 m with streets' + ('' if a.old_too else ' in the new part'), [[q['cell'], q['km'], q['name']] for q in C]); say(bool(C), 'there are new districts', len(C)); E("()=>{TGPRoam.update=()=>{};TGP.CZ.lim=60}")
                for q in C[k::n]: t = time.time(); r = E(SWEEP, [q, a.secs]); r['wall_s'] = round(time.time() - t); say(r['nan'] == 0 and r['over_the_ground_m'] <= LIM['under'] and r['still_s'] <= LIM['stuck_s'] and r['off_s'] <= max(2, LIM['off_share'] * a.secs) and r['m'] > a.secs * 1.2 and r['jumps'] == 0, f'sweep {q["cell"]} {q["name"]}', r)
            if mode == 'drive':
                Q = [('seam ' + q['seam'], q) for q in E(f"MC.seams({a.seams})")]; Q += [('district ' + '_'.join(map(str, q['cell'])), q) for q in E("MC.cells()") if q['way']]; note('drives', [[s, q['name'], q['way']] for s, q in Q]); say(any(s == 'seam east' for s, _ in Q) or a.size[0] == a.old_size[0], 'streets over the seam to the east'); say(any(s == 'seam north' for s, _ in Q) or a.size[1] == a.old_size[1], 'streets over the seam to the north'); say(any(s == 'seam south' for s, _ in Q) or a.y0 == a.old_y0, 'streets over the seam to the south')
                for i, (s, q) in list(enumerate(Q))[k::n]: driven(f'{s} {q["name"]} {q["way"]} m', p.drive(q, a.every, a.limit, f'{tag}_{i:02d}_{s.replace(" ", "_")}'), q)
                note('heap after the drives', p.heap())
            if mode == 'edge':
                for side in a.sides.split(','):
                    B = E(BORDER, [side, a.spots]); say(bool(B), f'{side}: streets that lead to the border', [[q['name'], q['left']] for q in B])
                    for i, q in enumerate(B): border(p, q, f'{side} {i} {q["name"]}', f'{tag}_{side}_{i}')
            say(not p.g.errors, 'no errors in the page', p.g.errors[:5]); miss = [v for v in p.lost if not v.endswith('.inst.json')]; say(not miss, 'no file missing', sorted(set(miss))[:10]); note('inst.json asked for and not there', len([v for v in p.lost if v.endswith('.inst.json')]))
    finally:
        for dst, src in made: instrument.remove_copy(dst, root, src)


def border(p, q, name, tag):
    """from the last street before the border straight at it, over whatever is there, the throttle held down; then the cruise, which has to find back"""
    E, pg = p.pg.evaluate, p.pg; p.put(q['p'], q['dir']); at = E("([d,left])=>{const c=TGP.car,X=MC,[sx,sz]=X.sz;/* 70 m before it */if(d[0])c.x=d[0]*(sx/2-70);else c.z=d[1]<0?70-X.z0:sz-X.z0-70;c.psi=Math.atan2(-d[1],d[0]);c.vx=14;c.vy=c.r=0;c.y=X.H(c.x,c.z)+.05;X.free();X.goal=null;X.start();return X.D(c.x,c.z)}", [q['out'], q['left']]); pg.keyboard.down('ArrowUp'); L = []; W = []
    for i in range(24): time.sleep(.25); r = E("()=>{const c=TGP.car,X=MC,[sx,sz]=X.sz,b=document.querySelector('#banner'),f=X.H(c.x,c.z);return {at:X.D(c.x,c.z),left:+Math.min(sx/2-Math.abs(c.x),c.z+X.z0,sz-X.z0-c.z).toFixed(1),kmh:Math.round(Math.hypot(c.vx,c.vy)*3.6),over:+(c.y-f).toFixed(2),say:b&&!b.hidden&&getComputedStyle(b).opacity!=='0'?b.textContent.trim():''}}"); L.append(r); r['say'] and r['say'] not in W and W.append(r['say'])
    p.shot(tag + '_at'); pg.keyboard.up('ArrowUp'); s = E("MC.sum()"); stay = min(v['left'] for v in L); t = time.time(); E("()=>{TGP.czAuto(true,true);MC.start()}"); back = None
    while time.time() - t < 60:
        time.sleep(1); u = E("()=>({on:TGPRoam.onRoad(TGP.car.x,TGP.car.z,.2),m:MC.rec.m})")
        if u['on'] and u['m'] > 60: back = round(time.time() - t); break
    p.shot(tag + '_back'); say(stay >= -.5 and all(abs(v['over']) < 1.5 for v in L) and s['nan'] == 0 and back is not None, f'border {name}', dict(from_=at, nearest_to_the_border_m=stay, last=L[-1], over_the_ground=[min(v['over'] for v in L), max(v['over'] for v in L)], says=W, back_on_a_street_after_s=back, now=E("MC.sum().at")))


def perf(a, br, url, copy, H):
    """the same way in both versions, one after the other, twice in turn; the first run warms the caches of the machine and is not counted"""
    sides = [('new', url)]; ctx = None; out = collections.defaultdict(list); load = []
    if a.base: ctx = H.serve(copy(a.base, 'base')); sides.append(('base', ctx.__enter__()))
    way = dict(from_=(3250, 3700), to=(4745, 3209))  # in the old part: from beside the start at the memorial hall to the corner of 信義路 and 復興南路, both in either version
    if a.way: w_ = list(map(float, a.way.split(','))); way = dict(from_=w_[:2], to=w_[2:])
    try:
        for r in range(a.runs + 1):
            for name, u in sides if r % 2 else sides[::-1]:
                p = Page(br, u, a, a.phone, a.start, throttle=a.throttle if a.phone else 0, precise=True); E = p.pg.evaluate; row = dict(p.t, heap_settled=p.heap())
                q = E("([f,t])=>{const X=MC,N=TGPRoam.net,near=([x,z])=>N.live.filter(e=>e.r.c<=3&&e.l>12).sort((a,b)=>Math.hypot(X.mid(a)[0]-x,X.mid(a)[1]-z)-Math.hypot(X.mid(b)[0]-x,X.mid(b)[1]-z))[0],s=near(X.w(...f)),e=near(X.w(...t));return {from:X.mid(s),dir:[s.tx,s.tz],to:X.mid(e),id:e.id,name:e.r.n,way:Math.round(TGPPolice.field(...X.mid(e),e.tx,e.tz).D[s.id])}}", [way['from_'], way['to']]); E("()=>{let s=7;Math.random=()=>(s=(s*16807)%2147483647)/2147483647}")
                d = p.drive(q, 1e9, a.limit, 'perf'); row.update(way_m=q['way'], m=d['m'], s=d['s'], **{'frame_' + k: v for k, v in d['frame_ms'].items()}, heap_driven=p.heap(), tile_late_s=d['tile_late_s'])
                if name == 'new' and r == a.runs and (a.size, a.y0) != (a.old_size, a.old_y0):  # round the new districts, to see whether what is left behind is given back
                    C = E("MC.cells()"); tour = []
                    for i, c in enumerate(C): p.put(c['to'], c['dir']); (i % 4 == 3 or i == len(C) - 1) and tour.append(dict(place=c['name'], **p.heap(), **E("()=>({tiles:TGP.W.tiles.length,geometries:TGP.renderer.info.memory.geometries,textures:TGP.renderer.info.memory.textures})")))
                    note('new: heap while put into one new district after the other', tour)
                row['load_average'] = round(os.getloadavg()[0], 1); say(not p.g.errors, f'{name} run {r}: no errors', p.g.errors[:3]); note(f'{name} run {r}' + (' (not counted)' if r == 0 else ''), row); p.pg.close(); r and out[name].append(row)
        num = lambda L, f: round(sorted(f(q) for q in L)[len(L) // 2], 1); T = {name: dict(city_s=num(L, lambda q: q['city_s']), start_s=num(L, lambda q: q['start_s']), settled_s=num(L, lambda q: q['settled_s']), frame_p50=num(L, lambda q: q['frame_p50']), frame_p95=num(L, lambda q: q['frame_p95']), frame_p99=num(L, lambda q: q['frame_p99']), js_settled_MB=num(L, lambda q: q['heap_settled']['js_MB']), buffers_settled_MB=num(L, lambda q: q['heap_settled']['buffers_MB']), js_driven_MB=num(L, lambda q: q['heap_driven']['js_MB']), buffers_driven_MB=num(L, lambda q: q['heap_driven']['buffers_MB'])) for name, L in out.items()}
        note(f'middle of {a.runs} runs, ' + (f'phone (390 x 844, touch, processor slowed {a.throttle} times: a stand-in, not a phone)' if a.phone else 'desktop 1280 x 720 high'), T)
        if 'base' in T: B, N = T['base'], T['new']; say(N['frame_p95'] <= B['frame_p95'] * 1.25 + 2, 'frames about as short as before', [B['frame_p95'], N['frame_p95']]); say(N['js_driven_MB'] + N['buffers_driven_MB'] <= 1.8 * (B['js_driven_MB'] + B['buffers_driven_MB']), 'heap under 1.8 times what it was', [round(q['js_driven_MB'] + q['buffers_driven_MB'], 1) for q in (B, N)])
    finally:
        if ctx: ctx.__exit__(None, None, None)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('mode', choices=['data', 'roads', 'sweep', 'seen', 'drive', 'edge', 'perf']); ap.add_argument('--src', default=os.path.join(HERE, '..', '..')); ap.add_argument('--old', default='origin/main'); ap.add_argument('--size'); ap.add_argument('--old-size'); ap.add_argument('--y0', type=int); ap.add_argument('--old-y0', type=int); ap.add_argument('--out'); ap.add_argument('--shots')
    ap.add_argument('--way', help='perf: X,Y,X,Y in data coordinates, another way than the one in the old part; name a starting place beside it with --start'); ap.add_argument('--start', default='0', help='perf: number of the starting place')
    ap.add_argument('--part', default='0/1', help='k/n: every n-th drive from the k-th, for n at a time'); ap.add_argument('--phone', action='store_true'); ap.add_argument('--window', action='store_true', help='with a window'); ap.add_argument('--every', type=float, default=300); ap.add_argument('--limit', type=float, default=300, help='s for one drive'); ap.add_argument('--seams', type=int, default=3, help='streets over each seam')
    ap.add_argument('--step', type=float, default=50, help='seen: m of street from one look to the next'); ap.add_argument('--secs', type=float, default=600); ap.add_argument('--old-too', action='store_true', help='sweep: the squares of the old part as well, to see what is usual'); ap.add_argument('--sides', default='east,north,south'); ap.add_argument('--spots', type=int, default=2); ap.add_argument('--base', help='checkout of the version to compare with'); ap.add_argument('--runs', type=int, default=3); ap.add_argument('--throttle', type=float, default=4)
    a = ap.parse_args(); a.src = os.path.realpath(a.src); xy = lambda s: tuple(map(int, s.split('x')))
    if not a.size or not a.old_size or a.y0 is None or a.old_y0 is None:
        import importlib.util
        s = importlib.util.spec_from_file_location('area', os.path.join(HERE, '..', 'area.py')); A = importlib.util.module_from_spec(s); s.loader.exec_module(A); a.size = xy(a.size) if a.size else (A.SX, A.SY); a.old_size = xy(a.old_size) if a.old_size else (A.OLD_SX, A.OLD_SY); a.y0 = getattr(A, 'Y0', 0) if a.y0 is None else a.y0; a.old_y0 = getattr(A, 'OLD_Y0', 0) if a.old_y0 is None else a.old_y0
    else: a.size, a.old_size = xy(a.size), xy(a.old_size)
    code = 2; t = time.time()
    try: (data if a.mode == 'data' else game)(a); code = int(bool(BAD))
    except SystemExit: raise
    except BaseException as e: traceback.print_exc(); BAD.append(f'broke off: {type(e).__name__} {str(e)[:200]}')
    print('ALL PASS' if not BAD else f'{len(BAD)} FAILED: {BAD}', f'({round(time.time() - t)} s)', flush=True)
    if a.out: json.dump(dict(mode=a.mode, size=a.size, y0=a.y0, failed=BAD, results=RES), open(a.out, 'w'), ensure_ascii=False, indent=1, default=str)
    sys.stdout.flush(); os._exit(code)  # Chrome sometimes never closes


if __name__ == '__main__': main()
