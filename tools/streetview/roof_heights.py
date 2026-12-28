"""Heights of buildings from the street photos: where the wall ends and the sky begins, seen from many places.

  roof_heights.py <footprints.json [{id, ring}]> <out.json> [--exclude ids.json]     (needs the photo work folder ~/tgp-survey)

For points along the outline every photo with a clear line to them (no other footprint in between) looks up the wall: the
label below must be building, above it sky. One building's true roof gives the same height from everywhere; a taller one behind it
or a tree does not. So the answer is the densest height among the views. Out: {id: {h, n (photos that agree), of (photos that voted),
spread, open (share of views that see sky or trees low down where the wall should be: the building may not stand)}}.
"""
import argparse, json, os, sys, numpy as np
import multiprocessing as mp
from PIL import Image
from pyproj import Transformer
from shapely.geometry import Polygon, LineString
from shapely.strtree import STRtree
W = os.path.expanduser('~/tgp-survey/'); sys.path.insert(0, W + 'repo/tools/streetview'); import elevation as EL
Z = np.arange(2, 150, 0.75)

def load(ex):
    tf = Transformer.from_crs(4326, 3826, always_xy=True); L = {}
    for p in (0, 1, 2):
        J = json.load(open(W + f'w/pick_p{p}.json')); al = json.load(open(W + f'w/align_p{p}.json'))
        for i, a in al.items():
            if i in L or i in ex or a['s'] < .6 or a['n'] < 8: continue
            m = J['meta'][i]; g = m.get('computed_geometry') or m['geometry']; e, n = tf.transform(*g['coordinates']); L[i] = (m, a, e - EL.E0, n - EL.N0)
    return L

def one(b):
    P = Polygon(b['ring']).buffer(0); c = P.centroid; near = np.where(np.hypot(XY[:, 0] - c.x, XY[:, 1] - c.y) < 190)[0]; B = P.boundary; V = []; low = []; zg = float(DEM(c.x, c.y))
    pts = [B.interpolate(t) for t in np.arange(1.5, B.length, max(3, B.length / 24))]; pts = np.array([(q.x, q.y) for q in pts])
    if len(near) > 160: near = near[np.linspace(0, len(near) - 1, 160).astype(int)]
    for k in near:
        i = IDS[k]; m, a, X, Y = L[i]; cam, _ = EL.camera({'meta': {i: m}}, {'id': i, 'X': X, 'Y': Y}, DEM, {i: a}); C = cam.C[:2]; seg = None; got = []
        for x, y in pts:
            d = np.hypot(x - C[0], y - C[1])
            if d < 9: continue
            ray = LineString([C, (x - (x - C[0]) / d * .6, y - (y - C[1]) / d * .6)])
            if ray.intersects(P): continue
            if any(FP[j].intersects(ray) and FP[j].intersection(P).area < .3 * FP[j].area for j in TR.query(ray)): continue
            if seg is None: seg = np.asarray(Image.open(W + f'w/seg/{i}.png'))
            h, w = seg.shape; u, v, ok = cam.project(np.stack([np.full(len(Z), x), np.full(len(Z), y), zg + Z], 1), w, h); ok &= (u >= 0) & (u < w) & (v >= 0) & (v < h)
            if ok.sum() < 6: continue
            s = np.zeros(len(Z), int); s[ok] = seg[v[ok].astype(int), u[ok].astype(int)]; z3 = s[(Z > 5) & (Z < 9)]
            if (z3 > 0).any(): low.append((z3 == 4).mean())
            t = np.where((s == 4) & ok)[0]
            if not len(t): continue
            t = t[0]; wall, sky = s[max(0, t - 4):t], s[t:t + 5]
            if t >= 3 and (wall == 1).mean() > .7 and (sky == 4).mean() > .9: got.append((Z[t], d))
        if got: V.append(np.median([g[0] for g in got]))
    r = dict(h=None, n=0, of=len(V), open=round(float(np.mean(low)), 2) if low else None)
    if len(V) >= 3:
        V = np.array(V); tol = lambda z: 1.2 + .04 * z; cnt = np.array([(abs(V - z) < tol(z)).sum() for z in V]); z = V[cnt == cnt.max()].min(); q = V[abs(V - z) < tol(z)]; r.update(h=round(float(np.median(q)) - .4, 1), n=len(q), spread=round(float(np.std(q)), 2))
    return b['id'], r

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--exclude'); ap.add_argument('--world', required=True, help='all footprints [[x, y] ring, ...] that can stand in the way'); a = ap.parse_args()
    L = load(set(json.load(open(a.exclude))) if a.exclude else set()); IDS = list(L); XY = np.array([L[i][2:] for i in IDS]); DEM = EL.DEM(W + 'repo'); FP = [Polygon(r).buffer(0) for r in json.load(open(a.world))]; TR = STRtree(FP); src = json.load(open(a.src)); print('photos', len(IDS), 'buildings', len(src))
    with mp.get_context('fork').Pool(8) as pool: R = dict(pool.imap_unordered(one, src, 4))
    json.dump(R, open(a.out, 'w')); print('measured', sum(r['h'] is not None for r in R.values()))
