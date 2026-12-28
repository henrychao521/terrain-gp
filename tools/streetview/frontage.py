"""Which buildings does a driver actually see on a circuit, and how much of the view does each one fill?

  python3 tools/streetview/frontage.py <dump dir> <out.json> <name>=<track.json> [<name>=<track.json> ...]

dump dir: one <tile>.json per scenery tile, written by tools/blender/build_tile.py with TGP_DUMP / TGP_DUMP_ONLY=1 (final footprints,
heights and choices of every ordinary building). track.json: tools/test/node/world.js.
From a driver's eye every --step metres, rays go out every --ray degrees; along each ray the nearest building hides what is behind it
up to its roof line, a taller one further back still shows above it. A building's score is the solid angle it fills (square degrees,
weighted towards the driving direction), summed over the lap. Output per circuit: buildings by score with the side of the road, the
stretch they are seen from up close, the footprint edges that face the road, and the running share of the total.
"""
import argparse, base64, glob, json, math, os
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument('dump'); ap.add_argument('out'); ap.add_argument('tracks', nargs='+')
ap.add_argument('--step', type=float, default=10); ap.add_argument('--ray', type=float, default=2); ap.add_argument('--reach', type=float, default=260)
ap.add_argument('--eye', type=float, default=2.2); ap.add_argument('--repo', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
a = ap.parse_args()
T = json.load(open(os.path.join(a.repo, 'data', 'taipei.json'))); Z = np.frombuffer(base64.b64decode(T['z']), '<i2').astype(np.float32).reshape(T['ny'], T['nx']) / 100
def dem(X, Y):
    fi = np.clip(X / T['d'] - 0.5, 0, T['nx'] - 1.001); fj = np.clip(Y / T['d'] - 0.5, 0, T['ny'] - 1.001); i, j = int(fi), int(fj); p, q = fi - i, fj - j
    return float(Z[j, i] * (1 - p) * (1 - q) + Z[j, i + 1] * p * (1 - q) + Z[j + 1, i] * (1 - p) * q + Z[j + 1, i + 1] * p * q)

B = []
for f in sorted(glob.glob(os.path.join(a.dump, 't_*.json'))):
    d = json.load(open(f)); tile = os.path.basename(f)[:-5]
    for b in d['buildings']:
        if b.get('dropped'): continue
        B.append({'key': b.get('id') or f"tp:{b['bid']}", 'tile': tile, 'ring': b['ring'], 'h': b['h'], 'top': b['top'], 'facade': b.get('facade'), 'arcade': b['arcade'], 'params': b.get('params'), 'src': b.get('src')})
E, own = [], []  # edges: ax, ay, bx, by, top; owner index
for bi, b in enumerate(B):
    r = b['ring']
    for i in range(len(r)): E.append((*r[i], *r[(i + 1) % len(r)], b['top'])); own.append((bi, i))
E = np.array(E, float); own = np.array(own); MX, MY = (E[:, 0] + E[:, 2]) / 2, (E[:, 1] + E[:, 3]) / 2
print('buildings', len(B), 'edges', len(E))

out = {}
for spec in a.tracks:
    name, path = spec.split('=', 1); t = json.load(open(path)); n, ds = t['n'], t['ds']
    X = np.asarray(t['x']) + t['sx'] / 2; Y = t['sz'] / 2 - np.asarray(t['z'])
    score = np.zeros(len(B)); near = {}; edges = {}; sides = {}
    st = max(1, round(a.step / ds)); rel = np.arange(-180, 180, a.ray)
    wt = np.where(np.abs(rel) <= 60, 1.0, np.where(np.abs(rel) <= 110, 0.6, 0.15))
    for k in range(0, n, st):
        cx, cy = X[k], Y[k]; k2 = (k + 2) % n; hd = math.atan2(X[k2] - cx, Y[k2] - cy); ez = dem(cx, cy) + a.eye
        sel = np.nonzero((np.abs(MX - cx) < a.reach + 60) & (np.abs(MY - cy) < a.reach + 60))[0]
        if not len(sel): continue
        A = E[sel]; ang = hd + np.radians(rel); dx, dy = np.sin(ang)[:, None], np.cos(ang)[:, None]
        ex, ey = A[:, 2] - A[:, 0], A[:, 3] - A[:, 1]; den = dx * ey - dy * ex; den = np.where(np.abs(den) < 1e-9, 1e-9, den)
        tt = ((A[:, 0] - cx) * ey - (A[:, 1] - cy) * ex) / den; u = ((A[:, 0] - cx) * dy - (A[:, 1] - cy) * dx) / den
        hit = (tt > 0.5) & (tt < a.reach) & (u >= 0) & (u <= 1); D = np.where(hit, tt, np.inf)
        for ri in range(len(rel)):
            js = np.nonzero(hit[ri])[0]
            if not len(js): continue
            js = js[np.argsort(D[ri, js])]; cur = 0.0; first = True
            for j in js:
                el = math.degrees(math.atan2(A[j, 4] - ez, D[ri, j]))
                bi, ei = own[sel[j]]
                if first:
                    first = False
                    if D[ri, j] < 75:
                        s = k * ds; q = near.setdefault(int(bi), [s, s, 1e9]); q[0] = min(q[0], s); q[1] = max(q[1], s); q[2] = min(q[2], float(D[ri, j]))
                        edges.setdefault(int(bi), {}).setdefault(int(ei), 0); edges[int(bi)][int(ei)] += 1
                        sd = sides.setdefault(int(bi), [0, 0]); sd[0 if rel[ri] < 0 else 1] += 1
                if el > cur: score[bi] += (el - cur) * a.ray * wt[ri]; cur = el
                if cur > 60: break
    tot = score.sum(); order = np.argsort(-score); run = 0; rows = []
    for bi in order:
        if score[bi] <= 0: break
        run += score[bi]; b = B[bi]; bi = int(bi)
        rows.append({'key': b['key'], 'tile': b['tile'], 'score': round(float(score[bi] / tot * 1e4), 2), 'cum': round(float(run / tot), 4), 'h': b['h'], 'top': round(b['top'], 2), 'facade': b.get('facade'), 'arcade': b['arcade'],
                     'floors': (b['params'] or {}).get('floors'), 'use': (b['params'] or {}).get('use'), 'landmark': (b['params'] or {}).get('landmark'), 'src': b['src'],
                     'near': [round(v, 1) for v in near[bi]] if bi in near else None, 'side': ('L' if sides[bi][0] > sides[bi][1] else 'R') if bi in sides else None,
                     'edges': sorted(edges.get(bi, {}).items(), key=lambda e: -e[1])[:6], 'ring': [[round(v, 2) for v in p] for p in b['ring']]})
    out[name] = {'len': n * ds, 'buildings': rows}
    c = lambda q: next((i + 1 for i, r in enumerate(rows) if r['cum'] >= q), len(rows))
    print(name, 'seen', len(rows), 'first row', len(near), '| buildings for 80/90/95/98 % of the view:', c(.8), c(.9), c(.95), c(.98), '| without a corridor id:', sum(r['key'].startswith('tp:') for r in rows[:c(.95)]))
json.dump(out, open(a.out, 'w'), ensure_ascii=False)
