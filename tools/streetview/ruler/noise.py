#!/usr/bin/env python3
"""How sure is a likeness score, and is the difference between two versions real?

  python3 tools/streetview/ruler/noise.py DIR TAG [TAG...]      after likeness.py has scored the TAGs (it reuses the feature cache)

Bootstrap (10,000 draws) over the views and over the photos behind the two marks: a 95% interval for every TAG, and for
neighbouring TAGs (and first against last) the paired difference with its interval and the share of draws above zero.
Also the per-view table, to find the views that pull the mean. Writes DIR/ruler/noise.json.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _lk
D, TAGS = sys.argv[1], sys.argv[2:]; L = _lk.likeness(D); rng = np.random.default_rng(7); B = 10000
P0 = json.load(open(D + '/pairs.json')); F = {q['id']: L.feat(f"{D}/photo/{q['id']}.jpg") for q in P0}; P = [q for q in P0 if F[q['id']]['lum'] > 32]; n = len(P); ids = [q['id'] for q in P]
tw = [(q, L.feat(f"{D}/twin/{q['id']}.jpg")) for q in P if q['twin']]; twin = np.array([L.compare(F[q['id']], t) for q, t in tw if t['lum'] > 32])[:, :2]
rnd = np.array([L.compare(F[P[i]['id']], F[P[(i + k) % n]['id']]) for i in range(n) for k in (7, 19, 31) if (i + k) % n != i])[:, :2].reshape(n, 3, 2)
lo, hi = np.nanmean(rnd.reshape(-1, 2), 0), np.nanmean(twin, 0)
G = {}
for t in TAGS:
    if all(os.path.exists(f"{D}/{t}/{i}.png") for i in ids): G[t] = np.array([L.compare(F[i], L.feat(f"{D}/{t}/{i}.png")) for i in ids])[:, :2]
    else: print('skip', t, file=sys.stderr)
pc = lambda g, lo=lo, hi=hi: 100 * (np.nanmean(g, 0) - lo) / (hi - lo)
I = rng.integers(0, n, (B, n)); J = rng.integers(0, len(twin), (B, len(twin)))
def boot(fn, anchors):
    out = np.empty((B, 3))
    for b in range(B):
        l, h = (np.nanmean(rnd[I[b]].reshape(-1, 2), 0), np.nanmean(twin[J[b]], 0)) if anchors else (lo, hi)
        v = fn(I[b], l, h); out[b] = [v[0], v[1], v.mean()]
    return out
ci = lambda a: [[round(float(x), 2) for x in np.percentile(a[:, k], [2.5, 50, 97.5])] for k in range(3)]
R = dict(n=n, twins=len(twin), anchors=dict(other_street=lo.round(4).tolist(), same_spot=hi.round(4).tolist()), tags={}, diff={})
for t, g in G.items():
    p = pc(g); R['tags'][t] = dict(score=[round(float(p[0]), 1), round(float(p[1]), 1), round(float(p.mean()), 1)], raw=np.nanmean(g, 0).round(4).tolist(),
        ci_views=ci(boot(lambda i, l, h: pc(g[i], l, h), False)), ci_views_anchors=ci(boot(lambda i, l, h: pc(g[i], l, h), True)))
for a, b in [(TAGS[i], TAGS[i + 1]) for i in range(len(TAGS) - 1)] + ([(TAGS[0], TAGS[-1])] if len(TAGS) > 2 else []):
    if a in G and b in G:
        d = boot(lambda i, l, h: pc(G[b][i], l, h) - pc(G[a][i], l, h), True); pv = 100 * (G[b] - G[a]) / (hi - lo)
        R['diff'][f'{a}>{b}'] = dict(ci=ci(d), p_gt0=[round(float((d[:, k] > 0).mean()), 3) for k in range(3)], view_sd=np.nanstd(pv, 0).round(1).tolist(),
            up=[int((np.nan_to_num(pv[:, k]) > 3).sum()) for k in range(2)], down=[int((np.nan_to_num(pv[:, k]) < -3).sum()) for k in range(2)])
R['one_view_full_swing_total'] = round(100 / n / 2, 2)  # what the total moves when one view goes from the "other street" level to the "same spot" level
R['views'] = {t: {i: [round(float(x), 1) for x in 100 * (g[k] - lo) / (hi - lo)] for k, i in enumerate(ids)} for t, g in G.items()}
R['twin_views'] = [[round(float(x), 1) for x in 100 * (v - lo) / (hi - lo)] for v in twin]
json.dump(R, open(D + '/ruler/noise.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in R.items() if k not in ('views', 'twin_views')}, ensure_ascii=False, indent=1))
