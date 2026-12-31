#!/usr/bin/env python3
"""Checks of the school and institution models (tools/blender/civic): T1 to T8 of the specification.

  python3 tools/test/civic_check.py [--only T5,T7] [--slug zongtongfu,...] [--dump DIR] [--base civic-core]

  T1 the footprints of all ordinary buildings are the same with and without the institutions; footprints.json only gained "civic"
  T2 data/taipei.json only grew at the end; every replaced building is still the one that was meant
  T3 all other buildings of a tile are drawn as before (walls, fronts, scooters, tanks): builds the tiles concerned twice with Blender, about 6 s each
  T4 no ordinary building and no landmark is drawn inside the outline of an institution
  T5 nothing below 5 m stands in a carriageway; gates leave at least 3.5 m
  T6 triangles, draws and bytes within the budget, and the files are of the present models
  T7 walls on the outline (0.3 m), eaves and top as in the data (0.5 m)
  T8 every number says how and from what it was got; lettering only of names somebody read
Prints one line per check and what is wrong; the exit code is the number of failed checks. Needs no browser."""
import argparse, glob, hashlib, json, math, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
import build_civic as C  # noqa: E402
from civic import claims, core  # noqa: E402
from civic.core import REPO, ccw, centre, grow, pip  # noqa: E402

BUDGET = {'own': (12000, 600, 110), 'big': (18000, 1000, 160), 'school': (6000, 300, 50), 'campus': (6000, 400, 50), 'hospital': (3500, 250, 30), 'office': (2500, 250, 30), 'station': (900, 60, 8), 'heritage': (5000, 400, 45)}  # near, far, KB: SPEC section 8
TILE = (60000, 3500, 480); DENSE = {'t_4_5', 't_3_5', 't_3_4', 't_4_6'}  # their far meshes may have 7500
# Named exceptions, decided 2026-12-31; every other tile keeps the general limits: near triangles, KB
SPECIAL = {'t_4_5': (80000, 760),  # six large institutions stand in this one 700 m tile
           't_2_0': (None, 58)}  # its only model, a school, is a little over the 50 KB of its kind
FREE = {'id', 'ring', 'holes', 'line', 'parts', 'poses', 'az', 'at', 'claims', 'outline', 'version'}  # geometry with one source for all of it, and settings of the tools
OK, BAD = [], {}
load = C.load
def git(*a): return subprocess.run(['git', '-C', REPO, *a], capture_output=True, text=True)
def tile_dump(t, out, **env):
    i, j = map(int, t.split('_')[1:]); tmp = tempfile.mkdtemp(); f = os.path.join(out, t + '.json')
    r = subprocess.run(['nice', '-n', '15', C.BLENDER, '-b', '-t', '1', '--factory-startup', '--python', 'tools/blender/build_tile.py', '--', 'data', os.environ.get('TGP_TEX', os.path.expanduser('~/tgp-tiletest-1230/tex')), *map(str, (i * 700, i * 700 + 700, j * 700, j * 700 + 700)), os.path.join(tmp, t + '.gltf')], cwd=REPO, capture_output=True, text=True, env={**os.environ, 'TGP_DUMP': f, **env})
    if not os.path.exists(f): raise RuntimeError(t + ': ' + (r.stdout + r.stderr)[-600:])
    return json.load(open(f))
strip = lambda bs: [{k: v for k, v in b.items() if k != 'civic'} for b in bs]

def t1(a, S):
    bad = []; now = load(C.FOOT); r = git('show', f'{a.base}:models/taipei/footprints.json')
    if r.returncode: bad.append(f'no {a.base} to compare footprints.json with (--base)')
    else:
        was = json.loads(r.stdout); kept = lambda o, n: (it := iter(n['b'])) and all(any(b == c for c in it) for b in o['b'])  # all of them, in this order; new ones may stand between
        d = [t for t in was['tiles'] if t not in now['tiles'] or not kept(was['tiles'][t], now['tiles'][t])]; extra = set(now) - set(was) - {'civic'}
        new = [t for t in now['tiles'] if t not in was['tiles'] and not t.split('_')[2].startswith('-')]  # tiles south of Y = 0 (t_3_-1) are the strip that came in the south; any other new one is a mistake
        if d or extra or new: bad.append(f'footprints.json differs from {a.base}: tiles {(d + new)[:6]} {extra or ""}')
    with tempfile.TemporaryDirectory() as d:
        for t in S['tiles']:
            x = [tile_dump(t, d, TGP_DUMP_ONLY='1', TGP_CIVIC=v)['buildings'] for v in '01']
            if strip(x[0]) != strip(x[1]): bad.append(f'{t}: the building list changes with the institutions')
    return bad, f"{len(now['tiles'])} tiles, every footprint of {a.base} still there ({sum(len(t['b']) for t in now['tiles'].values()) - (0 if r.returncode else sum(len(t['b']) for t in was['tiles'].values()))} added), {len(now.get('civic', []))} new colliders, {len(S['tiles'])} tiles dumped twice"
def t2(a, S):
    bad = []; b = load(os.path.join(REPO, 'data/taipei.json'))['buildings']; r = git('show', f'{a.base}:data/taipei.json')
    if r.returncode: bad.append(f'no {a.base} to compare taipei.json with')
    else:
        o = json.loads(r.stdout)['buildings']
        if b[:len(o)] != o: bad.append('data/taipei.json: buildings were changed or moved, not only added at the end')
    for k, c in S['claims']['buildings'].items():
        if k not in S['B']: bad.append(f'{k} ({c["slug"]}) is gone')
        elif not claims.same(c, *S['B'][k][:2]): bad.append(f'{k} is no longer the building {c["slug"]} took over')
    fresh, _ = claims.find([r for r, _ in S['ready']], S['B'])
    if {k: v for k, v in fresh.items() if k != 'note'} != {k: v for k, v in S['claims'].items() if k != 'note'} and not a.slug: bad.append('claims.json is not what the data files say now: run build_civic.py prep')
    return bad, f"{len(b)} buildings, {len(S['claims']['buildings'])} replaced, sha256 {hashlib.sha256(json.dumps(b).encode()).hexdigest()[:12]}"
def t3(a, S):
    bad, n = [], 0
    with tempfile.TemporaryDirectory() as d:
        for t in S['tiles']:
            off, on = (tile_dump(t, d, TGP_DUMP_PARTS='1', TGP_CIVIC=v) for v in '01'); mine = [b['civic'] for b in off['buildings'] if b.get('civic')]; n += len(off['buildings']) - len(mine)
            drop = lambda L, R: [x for i, x in enumerate(L) if not any(p <= i < q for p, q in R)]
            if json.dumps(drop(off['back'], [c['back'] for c in mine])) != json.dumps(on['back']): bad.append(f'{t}: back walls of other buildings changed')
            for k in off['inst']:
                if json.dumps(drop(off['inst'][k], [c['inst'][k] for c in mine])) != json.dumps(on['inst'][k]): bad.append(f'{t}: {k} of other buildings changed')
            w = off['faces'] - sum(c['faces'] for c in mine)
            if w != on['faces']: bad.append(f"{t}: other buildings have {on['faces']} faces, before {w}")
            if len(mine) != sum(k not in S['claims']['landmarks'] for k in S['scenery'][t]): bad.append(f'{t}: {len(mine)} replaced buildings found in it')
    return bad, f"{len(S['tiles'])} tiles, {n} other buildings"
def t4(a, S):
    bad = []; C_ = S['claims']; O = S['osm']; n = 0
    for r, k in S['ready']:
        for ring, holes in claims.outlines({**r, 'claims': None}):  # also of those that take nothing over by outline
            g = [(ring, holes)]; x0, x1, y0, y1 = min(p[0] for p in ring), max(p[0] for p in ring), min(p[1] for p in ring), max(p[1] for p in ring); leave = set((r.get('claims') or {}).get('not') or [])
            for key, (_, _, fin, *_) in S['B'].items():
                if fin is None or key in C_['buildings'] or key in leave: continue
                c = centre(fin) if abs(core.area(fin)) > 1 else fin[0]
                if not (x0 - 60 < c[0] < x1 + 60 and y0 - 60 < c[1] < y1 + 60): continue
                s = claims.share_in(ccw(fin), g); n += 1; deep = s * abs(core.area(fin))
                if s > 0.25 or deep > 30: bad.append(f"{r['slug']}: {key} still stands in it ({s:.0%}, {deep:.0f} m2)")
            for l in O['landmarks']:
                q = ccw([(l['p'][2 * i] / 10, l['p'][2 * i + 1] / 10) for i in range(len(l['p']) // 2)]); c = centre(q)
                if any(pip(*map(float, t[1:].split(',')), q) if t[0] == '@' else t == l['n'] for t in [*C_['landmarks'], *leave]) or not (x0 - 60 < c[0] < x1 + 60 and y0 - 60 < c[1] < y1 + 60): continue
                if claims.share_in(q, g) > 0.1: bad.append(f"{r['slug']}: landmark {l['n'] or '@%.0f,%.0f' % c} still stands in it")
    for t in sorted({os.path.basename(f)[:-5] for f in glob.glob(os.path.join(REPO, 'models/taipei/t_*.gltf'))}):  # and the scenery tiles were built with these claims
        have = ((load(os.path.join(REPO, 'models/taipei', t + '.gltf')).get('scenes') or [{}])[0].get('extras') or {}).get('civic', ''); want = ' '.join(S['scenery'].get(t, []))
        if have != want: bad.append(f'{t}.gltf was built when "{have[:60]}" was replaced, now it is "{want[:60]}": rebuild it with build_tile.py')
    return bad, f"{len(S['ready'])} outlines, {n} buildings near them"
def pieces(p, step=1.0):
    """points all over a polygon (as a fan of triangles), at most step apart"""
    for i in range(1, len(p) - 1):
        a, b, c = p[0], p[i], p[i + 1]; n = max(1, math.ceil(max(math.dist(a, b), math.dist(b, c), math.dist(a, c)) / step)); n = min(n, 60)
        for u in range(n + 1):
            for v in range(n + 1 - u): w = n - u - v; yield tuple((a[q] * u + b[q] * v + c[q] * w) / n for q in range(3))
def t5(a, S):
    bad = []; g = 0
    for r, k in S['ready']:
        b = k.near.bounds(); segs = [(p, q, h - 0.6) for p, q, h in claims.road_segments(b[0] - 5, b[3] + 5, b[1] - 5, b[4] + 5, S['osm'])]; hit = {}
        lane = core.val(r, 'gate_lane', None); segs = [(p, q, min(h, lane or h)) for p, q, h in segs]  # a gate across a narrow lane: metres that are free on either side of its middle line (7.2 m are asked for otherwise)
        if lane is not None and lane < 1.5: bad.append(f"{r['slug']}: only {lane} m free on either side of the lane")
        for mesh in ('near', 'far'):
            for f in getattr(k, mesh).f:
                if min(p[2] for p in f[1]) > 7: continue
                xs, ys = [p[0] for p in f[1]], [p[1] for p in f[1]]; near = [s for s in segs if min(s[0][0], s[1][0]) - s[2] < max(xs) and max(s[0][0], s[1][0]) + s[2] > min(xs) and min(s[0][1], s[1][1]) - s[2] < max(ys) and max(s[0][1], s[1][1]) + s[2] > min(ys)]
                if not near: continue
                for x, y, z in pieces(f[1]):
                    up = z - k.ground(x, y)
                    if not 0.06 < up < 5: continue
                    d = min((core.seg_dist(x, y, p, q) - h for p, q, h in near)); 
                    if d < -0.25: hit[(round(x / 3), round(y / 3))] = (x, y, up, -d)
        if hit: x, y, up, d = max(hit.values(), key=lambda v: v[3]); bad.append(f"{r['slug']}: {len(hit)} places in a carriageway, worst {d:.1f} m inside the edge at {x:.1f}, {y:.1f}, {up:.1f} m up")
        for gt in r.get('gates') or ([r['gate']] if isinstance(r.get('gate'), dict) else []):
            g += 1; w = core.val(gt, 'opening', None)
            if w is None: bad.append(f"{r['slug']}: a gate without an \"opening\""); continue
            if w < 3.5: bad.append(f"{r['slug']}: a gate only {w} m wide")
            if 'at' in gt and 'az' in gt:  # a car's way straight through: nothing between 0.2 and 3.5 m high
                x, y = gt['at']; h = math.radians(gt['az']); dx, dy = math.sin(h), math.cos(h); half = min(w, 3.5) / 2 - 0.05
                q = sum(1 for f in k.near.f for p in pieces(f[1], 0.5) if abs((p[0] - x) * dx + (p[1] - y) * dy) < 1.5 and abs((p[0] - x) * dy - (p[1] - y) * dx) < half and 0.2 < p[2] - k.ground(p[0], p[1]) < 3.5)
                if q: bad.append(f"{r['slug']}: something stands in the gate at {x}, {y}")
                for h_, s_ in k.solids:
                    if any(abs((p[0] - x) * dx + (p[1] - y) * dy) < 1.5 and abs((p[0] - x) * dy - (p[1] - y) * dx) < half for p in s_) or pip(x, y, ccw(s_)): bad.append(f"{r['slug']}: a collider blocks the gate at {x}, {y}")
    return bad, f"{len(S['ready'])} models, {g} gates"
def kind_of(r, mod): k = r.get('size') or (mod.split('kit_')[-1] if 'kit_' in mod else 'own'); return k if k in BUDGET else 'own'
def t6(a, S):
    bad = []; T = {}
    for (r, k), mod in zip(S['ready'], S['mods']):
        n, f, _ = BUDGET[kind_of(r, mod)]; t = C.tile_of(r); q = T.setdefault(t, [0, 0, {}, 0]); q[0] += k.near.tris(); q[1] += k.far.tris(); q[2][r['slug']] = (r, k, mod); q[3] += BUDGET[kind_of(r, mod)][2]
        if k.near.tris() > n * 1.0: bad.append(f"{r['slug']}: near mesh {k.near.tris()} triangles, allowed {n}")
        if k.far.tris() > f * 1.01: bad.append(f"{r['slug']}: far mesh {k.far.tris()} triangles, allowed {f}")
    for t, (n, f, R, kb) in T.items():
        most, kbs = SPECIAL.get(t, (None, None)); most = most or TILE[0]
        if n > most: bad.append(f'{t}: {n} near triangles, allowed {most}')
        if f > (7500 if t in DENSE else TILE[1]): bad.append(f'{t}: {f} far triangles')
        p = os.path.join(C.OUT, 'c' + t[1:] + '.gltf')
        if not os.path.exists(p): bad.append(f'{t}: {os.path.basename(p)} is not built'); continue
        size = (os.path.getsize(p) + os.path.getsize(p[:-5] + '.bin')) / 1024; j = json.load(open(p)); cnt = {}
        if size > (kbs or TILE[2]): bad.append(f'{t}: {size:.0f} KB, allowed {kbs or TILE[2]}')
        if not a.slug and size > (kbs or kb * 1.05): bad.append(f'{t}: {size:.0f} KB, its models together are allowed {kbs or kb}')
        far_m, near_m = set(), {}
        for o in j['nodes']:
            e = o['extras']; m = j['meshes'][o['mesh']]; c = sum(j['accessors'][q['indices']]['count'] // 3 for q in m['primitives']); key = (e['s'], 'far' if e['c'] == 'far' else 'near'); cnt[key] = cnt.get(key, 0) + c; name = j['materials'][m['primitives'][0]['material']]['name']; (far_m if e['c'] == 'far' else near_m.setdefault(e['s'], set())).add(name)
        if len(far_m) > 3: bad.append(f'{t}: {len(far_m)} draws for the far meshes'); 
        for s, m in near_m.items():
            if len(m) > 4: bad.append(f'{t}: {s} needs {len(m)} draws')
        small = [k for r, k, _ in R.values() if r.get('group') == C.SMALL]; want = {(s, w): getattr(k, w).tris() for s, (r, k, _) in R.items() for w in ('near', 'far') if w == 'far' or r.get('group') != C.SMALL}
        if small: want[(C.SMALL, 'near')] = sum(k.near.tris() for k in small)
        old = [f'{s} {w} {cnt.get((s, w), 0)} instead of {c}' for (s, w), c in want.items() if abs(cnt.get((s, w), 0) - c) > max(4, c * 0.01)]
        if old and not a.slug: bad.append(f'{t}: the file is older than the models ({"; ".join(old[:3])}): build_civic.py tiles {t}')
    return bad, ', '.join(f'{t}: {v[0]} near, {v[1]} far' for t, v in sorted(T.items())[:6])
def t7(a, S):
    bad = []; note = []
    for r, k in S['ready']:
        W = [(f[1][0], f[1][1]) for f in k.near.f for p in [f[1]] if len(p) >= 4 and max(q[2] for q in p) - min(q[2] for q in p) > 0.8 and math.dist(p[0][:2], p[1][:2]) > 0.05 and abs(p[0][2] - p[1][2]) < 0.3]; cells = {}
        for p, q in W:
            for i in range(int(min(p[0], q[0]) // 5) - 1, int(max(p[0], q[0]) // 5) + 2):
                for j in range(int(min(p[1], q[1]) // 5) - 1, int(max(p[1], q[1]) // 5) + 2): cells.setdefault((i, j), []).append((p, q))
        n = hit = 0
        for ring, _ in claims.outlines(r):
            for p, q in zip(ring, ring[1:] + ring[:1]):
                m = max(1, round(math.dist(p, q)))
                for i in range(m): x, y = p[0] + (q[0] - p[0]) * (i + 0.5) / m, p[1] + (q[1] - p[1]) * (i + 0.5) / m; n += 1; hit += any(core.seg_dist(x, y, u, v) <= 0.3 for u, v in cells.get((int(x // 5), int(y // 5)), ()))
        need = core.val(r, 'on_outline', 0.9)  # share of the outline a wall stands on; less must be said in the record, with the reason as "src"
        if n: note.append(f"{r['slug']} {hit / n:.0%}")
        if n and hit / n < need: bad.append(f"{r['slug']}: walls stand on only {hit / n:.0%} of the outline (0.3 m)")
        body = [f[1] for f in k.near.f if min(max(q[c] for q in f[1]) - min(q[c] for q in f[1]) for c in (0, 1, 2) if max(q[c] for q in f[1]) - min(q[c] for q in f[1]) > 1e-3) > 0.35]  # poles and other thin things do not count
        top = core.val(r, 'top', None); eave = core.val(r, 'eave', None); z = max((q[2] for p in body for q in p), default=0)
        if top is None: bad.append(f"{r['slug']}: no \"top\" (highest point without poles) in the data")
        elif abs(z - top) > 0.5: bad.append(f"{r['slug']}: {z:.1f} m high, the data say {top}")
        if eave is not None and not any(abs(q[2] - eave) <= 0.5 for p in body for q in p): bad.append(f"{r['slug']}: nothing at the height of the eaves ({eave})")
    return bad, 'outline covered: ' + ', '.join(note[:12])
def t8(a, S):
    bad, n = [], 0
    def walk(o, path, slug):
        nonlocal n
        if isinstance(o, dict):
            if 'v' in o:
                n += 1
                if o.get('how') not in core.HOW: bad.append(f'{slug}: {path}: how is {o.get("how")!r}')
                if not str(o.get('src') or '').strip(): bad.append(f'{slug}: {path}: no src')
                return
            for k, v in o.items():
                if k not in FREE: walk(v, f'{path}.{k}'.strip('.'), slug)
        elif isinstance(o, list):
            for i, v in enumerate(o): walk(v, f'{path}[{i}]', slug)
        elif isinstance(o, (int, float)) and not isinstance(o, bool): bad.append(f'{slug}: {path} = {o} has no source')
    for r, _ in S['all']:
        walk(r, '', r['slug'])
        if r.get('ring') and not (r.get('outline') or {}).get('src'): bad.append(f"{r['slug']}: outline without src")
        for t in r.get('text') or []:
            if t.get('how') not in ('measured', 'photo', 'stated'): bad.append(f"{r['slug']}: lettering {t.get('v')} was not read anywhere (how: {t.get('how')})")
        if re.search(r'\b0\d{1,2}[- ]?\d{3,4}[- ]?\d{4}\b|[\w.]+@[\w-]+\.\w+', json.dumps(r, ensure_ascii=False)): bad.append(f"{r['slug']}: looks like a telephone number or a mail address")
    return bad, f"{len(S['all'])} records, {n} values"

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--only', default=''); ap.add_argument('--slug', default=''); ap.add_argument('--dump', default=os.path.expanduser('~/tgp-civic-dump')); ap.add_argument('--base', default='civic-core'); a = ap.parse_args()
    only = {s.strip().upper() for s in a.only.split(',') if s.strip()} or {f'T{i}' for i in range(1, 9)}; a.slug = {s for s in a.slug.split(',') if s}; S = {'all': [q for q in C.records() if not a.slug or q[0]['slug'] in a.slug], 'claims': load(os.path.join(C.D, 'claims.json')) or {'buildings': {}, 'landmarks': {}}, 'osm': load(os.path.join(REPO, 'data/taipei_osm.json')), 'ready': [], 'mods': []}; S['B'] = claims.load_dumps(a.dump)[0] if only & {'T2', 'T4'} else {}
    fail = 0
    for r, mod in S['all']:
        if r.get('status', 'draft') != 'ready' and not a.slug: continue
        try: S['ready'].append((r, C.make(r, mod))); S['mods'].append(mod)
        except Exception as e: print(f"FAIL model {r['slug']}: {type(e).__name__}: {e}"); fail += 1
    S['scenery'] = C.scenery(S['claims'], S['osm']); mine = lambda k: not a.slug or (S['claims']['buildings'].get(k, {}).get('slug') or S['claims']['landmarks'].get(k)) in a.slug; S['tiles'] = [t for t, v in S['scenery'].items() if any(map(mine, v))]
    for n, f in (('T1', t1), ('T2', t2), ('T3', t3), ('T4', t4), ('T5', t5), ('T6', t6), ('T7', t7), ('T8', t8)):
        if n not in only: continue
        bad, note = f(a, S); print(f"{'FAIL' if bad else 'ok  '} {n}  {note}", flush=True); fail += bool(bad)
        for b in bad[:40]: print('       ', b)
        if len(bad) > 40: print('        and', len(bad) - 40, 'more')
    sys.exit(fail)
if __name__ == '__main__': main()
