#!/usr/bin/env python3
"""Test set for the likeness score: real photo / game view pairs, plus a second real photo of the same spot (the ceiling).

  python3 tools/streetview/match_pairs.py --work <streetview/work> --ref <terrain-gp/ref/mapillary> --out DIR [--n 20]

Per Taipei preset n forward views spread over the lap. twin: another Mapillary photo within 4 m and 8 degrees, taken on
another run at least 30 days apart, brought to the same heading and field of view. Photos stay in DIR (never in git);
the token comes from the environment variable MLY_T and is not printed. Writes DIR/pairs.json, DIR/photo, DIR/twin.
The pitch comes from Mapillary's computed_rotation and is wrong for some runs: check it with ruler/pitch_fix.py afterwards.
"""
import argparse, glob, json, math, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapillary_pick as MP
W, H = 1024, 576

def axes(rot): # Mapillary computed_rotation (angle-axis, world ENU -> camera) as a matrix
    v = np.array(rot, float); a = np.linalg.norm(v) or 1e-9; k = v / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K

def pitch(rot): return math.degrees(math.asin((axes(rot).T @ [0, 0, 1])[2]))

def view(path, cam, rot, heading, pit, fov, out=None):
    """the photo seen by an ideal level camera (heading, pitch, no roll, no lens distortion); returns the share of the view it covers"""
    n = 8 if out is None else 1; h, p = math.radians(heading), math.radians(pit); F = np.array([math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), math.sin(p)]); Rt = np.array([math.cos(h), -math.sin(h), 0]); U = np.cross(Rt, F); f = W / 2 / math.tan(math.radians(fov / 2))
    u, v = np.meshgrid((np.arange(0, W, n) + .5 - W / 2) / f, (H / 2 - np.arange(0, H, n) - .5) / f); d = F + u[..., None] * Rt + v[..., None] * U; c = d @ axes(rot).T; x, y = c[..., 0] / c[..., 2], c[..., 1] / c[..., 2]; r2 = x * x + y * y; k1, k2 = cam[1], cam[2]
    with Image.open(path) as im: w, hh = im.size; a = np.asarray(im.convert('RGB'), np.float32) if out else None
    g = 1 + k1 * r2 + k2 * r2 * r2; m = cam[0] * max(w, hh); X, Y = x * g * m + w / 2 - .5, y * g * m + hh / 2 - .5
    ok = (X >= 0) & (X < w - 1) & (Y >= 0) & (Y < hh - 1) & (c[..., 2] > 0) & (1 + 3 * k1 * r2 + 5 * k2 * r2 * r2 > 0.05)
    if out:
        X, Y = np.clip(X, 0, w - 1.001), np.clip(Y, 0, hh - 1.001); x0, y0 = X.astype(int), Y.astype(int); fx, fy = (X - x0)[..., None], (Y - y0)[..., None]
        o = (a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy; o[~ok] = 0; Image.fromarray(o.clip(0, 255).astype(np.uint8)).save(out, quality=93)
    return float(ok.mean())

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--work', required=True); ap.add_argument('--ref', required=True); ap.add_argument('--out', required=True); ap.add_argument('--n', type=int, default=20); a = ap.parse_args()
    raw = {}
    for f in glob.glob(a.work + '/mapillary/raw/*.json'):
        for r in json.load(open(f))['data']:
            g = (r.get('computed_geometry') or r.get('geometry') or {}).get('coordinates')
            if not g or r.get('is_pano') or r.get('camera_type') != 'perspective' or not (r.get('camera_parameters') or [0])[0]: continue
            raw[str(r['id'])] = dict(r, lon=g[0], lat=g[1])
    R = list(raw.values()); E, N = MP.wgs84_to_epsg3826(np.array([r['lon'] for r in R]), np.array([r['lat'] for r in R])); X, Y = np.asarray(E) - 299000, np.asarray(N) - 2766400
    hd = np.array([(r.get('computed_compass_angle') if r.get('computed_compass_angle') is not None else r.get('compass_angle') or 0) for r in R]) % 360; at = {str(r['id']): i for i, r in enumerate(R)}
    hr = np.array([r['captured_at'] / 3.6e6 for r in R]); day = ((hr + 8) % 24 >= 7) & ((hr + 8) % 24 < 17) | (hr % 24 >= 7) & (hr % 24 < 17); pick = [] # daylight; some uploaders stored Taipei time as UTC, so either reading counts and dark pictures are dropped below
    for p in (0, 1, 2):
        P = [q for q in json.load(open(f'{a.work}/mapillary/poses_snap_preset{p}.json')) if q['id'].endswith('_fwd') and q['snap_m'] < 3 and str(q['mapillary_id']) in at and q['fov'] >= 50]; P.sort(key=lambda q: q['id'])
        for q in P: # the twin is measured against the photo's own (unsnapped) position: both come from the same solution
            i = at[str(q['mapillary_id'])]; dh = (hd - hd[i] + 180) % 360 - 180; d = np.hypot(X - X[i], Y - Y[i]); best = []
            for j in np.where((d < 4) & (abs(dh) < 8))[0]:
                if R[j]['sequence'] == R[i]['sequence'] or abs(R[j]['captured_at'] - R[i]['captured_at']) < 30 * 864e5: continue
                best.append((not day[j], d[j] + abs(dh[j]) * 0.4, int(j)))
            q['preset'] = p; q['twins'] = [dict(id=str(R[j]['id']), d=round(float(d[j]), 1), dh=round(float(dh[j]), 1)) for _, _, j in sorted(best)[:3]]
        print('preset', p, 'views', len(P), 'with a second photo', sum(bool(q['twins']) for q in P)); pick += P
    for d in ('photo', 'twin', 'src'): os.makedirs(f'{a.out}/{d}', exist_ok=True)
    tok = os.environ['MLY_T']
    def get(i):
        for f in (f'{a.ref}/{i}.jpg', f'{a.out}/src/{i}.jpg'):
            if os.path.exists(f) and os.path.getsize(f) > 9999: return f
        try: MP._safe_download_image(MP._safe_network_get_json(f'https://graph.mapillary.com/{i}?fields=thumb_2048_url&access_token={tok}', tok)['thumb_2048_url'], f); return f
        except Exception as e: print('photo', i, str(e).replace(tok, '***')[:80]); return None
    ids = {str(q['mapillary_id']) for q in pick} | {t['id'] for q in pick for t in q['twins']}
    with ThreadPoolExecutor(6) as ex: F = dict(zip(ids, ex.map(get, ids)))
    def rot(i):
        try: return i, MP._safe_network_get_json(f'https://graph.mapillary.com/{i}?fields=computed_rotation,camera_parameters&access_token={tok}', tok)
        except Exception: return i, {}
    with ThreadPoolExecutor(8) as ex: C = {i: c for i, c in ex.map(rot, ids) if c.get('computed_rotation') and len(c.get('camera_parameters') or []) == 3}
    def dark(f):
        with Image.open(f) as im: return np.asarray(im.convert('L').resize((64, 36))).mean() < 62
    def one(q):
        i = str(q['mapillary_id']); hd0 = hd[at[i]]
        if not F[i] or i not in C or dark(F[i]): return None
        pit = pitch(C[i]['computed_rotation']); look = lambda k, fov, out=None: view(F[k], C[k]['camera_parameters'], C[k]['computed_rotation'], hd0, pit, fov, out)
        fit = lambda ks: next((f for f in range(90, 44, -3) if all(look(k, f) > .985 for k in ks)), None)
        t = fov = None
        for c in q['twins']:
            if F[c['id']] and c['id'] in C and not dark(F[c['id']]) and (fov := fit([i, c['id']])): t = c; break
        if fov is None: fov = fit([i])
        if fov is None: return None
        look(i, fov, f"{a.out}/photo/{q['id']}.jpg")
        if t: look(t['id'], fov, f"{a.out}/twin/{q['id']}.jpg")
        return {k: q[k] for k in ('id', 'X', 'Y', 'heading', 'preset', 'mapillary_id', 'creator_username', 'captured_at')} | {'fov': fov, 'pitch': round(pit, 2), 'eye': 1.5, 'twin': t}
    with ThreadPoolExecutor(4) as ex: good = [q for q in ex.map(one, pick) if q]
    out = [] # n per preset, spread over the lap; at least half with a second photo where there are that many
    for p in (0, 1, 2):
        Q = [q for q in good if q['preset'] == p]; tw = [q for q in Q if q['twin']]; ev = lambda L, k: [L[int(x)] for x in np.linspace(0, len(L) - 1, min(k, len(L)))] if L else []; T = ev(tw, a.n // 2); T += ev([q for q in Q if q not in T], a.n - len(T)); out += sorted(T, key=lambda q: q['id']); print('preset', p, 'usable', len(Q), 'second photo', len(tw), 'taken', len(T))
    for p in (0, 1, 2): json.dump([q for q in out if q['preset'] == p], open(f'{a.out}/poses{p}.json', 'w'))
    json.dump(out, open(a.out + '/pairs.json', 'w'), indent=1); print('pairs', len(out), 'twins', sum(q['twin'] is not None for q in out))
if __name__ == '__main__': main()
