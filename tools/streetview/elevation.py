"""Straight-on, to-scale views of the street fronts a driver sees, resampled from Mapillary photos.

  MLY_T=... python3 tools/streetview/elevation.py pick   <work dir> <front.json> <meta_raw.json> [--share 0.95] [--only key,key]
  MLY_T=... python3 tools/streetview/elevation.py thumbs <work dir> <name>            (1024 px versions of every candidate)
            python3 tools/streetview/align_photos.py     <work dir> <name>            (corrects position and heading against the skyline)
            python3 tools/streetview/elevation.py choose <work dir> <name>            (rates the candidates, keeps the best one or two)
  MLY_T=... python3 tools/streetview/elevation.py urls   <work dir> <name>  ;  photos <work dir> <name>   (full size, only the chosen ones)
            python3 tools/streetview/elevation.py panels <work dir> <name>

front.json comes from frontage.py, meta_raw.json from the Mapillary API (needs computed_rotation, the pose of the photo after
structure from motion). For every building: the plane of its street front, the photos that see it best (resolution on the wall, angle,
share of the front inside the frame and not hidden by other buildings, daylight, foliage), and one panel per chosen photo: the wall
resampled at a fixed number of pixels per metre, ground line and roof line where the game has them. What is read off a panel is
therefore already in metres along the wall and above the pavement.

Photos are CC BY-SA 4.0: they are looked at to note facts, and stay in the work directory, never in the repository. The token is taken
from the environment, never printed or written.
"""
import argparse, base64, collections, datetime, json, math, os, sys, urllib.request
import concurrent.futures as cf
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.realpath(os.path.join(HERE, '..', '..'))
E0, N0 = 299000.0, 2766400.0

# ------------------------------------------------------------------ geometry
class DEM:
    def __init__(self, repo=REPO):
        T = json.load(open(os.path.join(repo, 'data', 'taipei.json')))
        self.z = np.frombuffer(base64.b64decode(T['z']), '<u2' if T.get('zo') else '<i2').astype(np.float32).reshape(T['ny'], T['nx']) / 100 + T.get('zo', 0); self.nx, self.ny, self.d = T['nx'], T['ny'], T['d']
    def __call__(self, X, Y):
        fi = np.clip(np.asarray(X, float) / self.d - 0.5, 0, self.nx - 1.001); fj = np.clip(np.asarray(Y, float) / self.d - 0.5, 0, self.ny - 1.001)
        i, j = fi.astype(int), fj.astype(int); a, b = fi - i, fj - j; z = self.z
        return z[j, i] * (1 - a) * (1 - b) + z[j, i + 1] * a * (1 - b) + z[j + 1, i] * (1 - a) * b + z[j + 1, i + 1] * a * b

def rod(r):
    r = np.asarray(r, float); th = np.linalg.norm(r)
    if th < 1e-12: return np.eye(3)
    k = r / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K

class Cam:
    """Mapillary camera (OpenSfM conventions), world = data coordinates (x east, y north, z up, metres)."""
    def __init__(self, m, X, Y, dem):
        self.id = m['id']; self.type = m.get('camera_type') or 'perspective'; self.cp = (list(m.get('camera_parameters') or [0.8, 0, 0]) + [0, 0, 0])[:3]
        self.X, self.Y = X, Y; h = {'spherical': 2.2, 'equirectangular': 2.2}.get(self.type, 1.5)
        self.C = np.array([X, Y, float(dem(X, Y)) + h]); R = rod(m['computed_rotation'])
        if R[1, 2] > 0.8: R = np.diag([-1.0, -1.0, 1.0]) @ R  # phone mounted upside down: the picture is upright, the pose is not
        self.R = R; self.w0, self.h0 = m['width'], m['height']
    def project(self, P, w, h):
        q = (np.asarray(P, float) - self.C) @ self.R.T; x, y, z = q[..., 0], q[..., 1], q[..., 2]; s = max(w, h)
        if self.type in ('spherical', 'equirectangular'):
            lon = np.arctan2(x, z); lat = np.arctan2(-y, np.hypot(x, z)); return (lon / (2 * np.pi) + 0.5) * w, (0.5 - lat / np.pi) * h, np.ones(x.shape, bool)
        f, k1, k2 = self.cp; ok = z > 0.3; zz = np.where(ok, z, 1)
        if self.type == 'fisheye':
            r = np.hypot(x, y); th = np.arctan2(r, zz); td = th * (1 + k1 * th ** 2 + k2 * th ** 4); sc = np.where(r > 1e-9, td / np.maximum(r, 1e-9), 0) * f; xn, yn = x * sc, y * sc; ok &= th < 1.2
        else:
            xn, yn = x / zz, y / zz; r2 = xn ** 2 + yn ** 2; dd = 1 + k1 * r2 + k2 * r2 ** 2; ok &= r2 < 1.6; ok &= (1 + 3 * k1 * r2 + 5 * k2 * r2 ** 2) > 0.15; xn, yn = f * dd * xn, f * dd * yn
        return w / 2 + xn * s, h / 2 + yn * s, ok

def fronts(b):
    """The street-front planes of a building: edges that face the road, merged when they look the same way."""
    r = [tuple(p) for p in b['ring']]; n = len(r); hits = {int(i): c for i, c in b['edges']}; E = []
    for i, c in hits.items():
        (ax, ay), (bx, by) = r[i], r[(i + 1) % n]; L = math.hypot(bx - ax, by - ay)
        if L < 0.4: continue
        E.append({'i': i, 'c': c, 'L': L, 'n': ((by - ay) / L, -(bx - ax) / L), 'p': (r[i], r[(i + 1) % n])})  # outward normal of a CCW ring
    E.sort(key=lambda e: -e['c'] * min(e['L'], 12)); out = []
    for e in E:
        g = next((g for g in out if g['n'][0] * e['n'][0] + g['n'][1] * e['n'][1] > 0.82), None)
        if g: g['e'].append(e)
        elif len(out) < 2: out.append({'n': e['n'], 'e': [e]})
    res = []
    for g in out:
        nx, ny = g['n']; ux, uy = -ny, nx  # to the right for someone facing the wall
        pts = [p for e in g['e'] for p in e['p']]
        # every other edge of the ring looking the same way belongs to the same front (narrow ones may not have been hit by a ray)
        for i in range(n):
            (ax, ay), (bx, by) = r[i], r[(i + 1) % n]; L = math.hypot(bx - ax, by - ay)
            if L > 0.4 and ((by - ay) * nx - (bx - ax) * ny) / L > 0.9: pts += [r[i], r[(i + 1) % n]]
        off = [p[0] * nx + p[1] * ny for p in pts]; plane = sorted(off)[-max(1, len(off) // 4)]
        us = [p[0] * ux + p[1] * uy for p, o in zip(pts, off) if o > plane - 7]
        if max(us) - min(us) < 2.5: continue
        res.append({'n': [nx, ny], 'u': [ux, uy], 'o': [ux * min(us) + nx * plane, uy * min(us) + ny * plane], 'L': max(us) - min(us), 'hits': sum(e['c'] for e in g['e'])})
    res.sort(key=lambda f: -f['hits'])
    return [f for k, f in enumerate(res) if k == 0 or (f['hits'] > 0.35 * res[0]['hits'] and f['L'] > 5)]

def blocked(cx, cy, px, py, seg, own):
    """does the straight line from the camera to a point of the wall cross another building?"""
    if not len(seg): return False
    dx, dy = px - cx, py - cy; ex, ey = seg[:, 2] - seg[:, 0], seg[:, 3] - seg[:, 1]; den = dx * ey - dy * ex; den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    t = ((seg[:, 0] - cx) * ey - (seg[:, 1] - cy) * ex) / den; u = ((seg[:, 0] - cx) * dy - (seg[:, 1] - cy) * dx) / den
    return bool(np.any((t > 0.02) & (t < 0.97) & (u >= 0) & (u <= 1) & (seg[:, 4] != own)))

def year(m): return datetime.datetime.fromtimestamp(m['captured_at'] / 1000).year
def hour(m): t = datetime.datetime.fromtimestamp(m['captured_at'] / 1000); return t.hour + t.minute / 60
def era(m):  # how much a photo of that age is worth; the 2016 fisheye series has an unset camera clock (really 2019-2020)
    y = year(m); return 1.0 if y >= 2025 else 0.9 if y >= 2023 else 0.55 if y >= 2019 else 0.5

# ------------------------------------------------------------------ choosing the photos
def pick(a):
    import pyproj
    tr = pyproj.Transformer.from_crs('EPSG:4326', 'EPSG:3826', always_xy=True); dem = DEM()
    F = json.load(open(a.front)); name = next(iter(F)); rows = F[name]['buildings']; only = set(a.only.split(',')) if a.only else None
    targets = [r for r in rows if (r['key'] in only if only else (r['cum'] - r['score'] / 1e4 < a.share)) and r['near']]
    M = [m for m in json.load(open(a.meta)) if m.get('computed_rotation') and m.get('camera_type') in ('perspective', 'fisheye', 'spherical', 'equirectangular')]
    g = np.array([(m.get('computed_geometry') or m['geometry'])['coordinates'] for m in M]); X, Y = tr.transform(g[:, 0], g[:, 1]); X = X - E0; Y = Y - N0
    fwd = np.array([rod(m['computed_rotation'])[2] for m in M]); pano = np.array([m['camera_type'] in ('spherical', 'equirectangular') for m in M])
    day = np.array([6.3 <= hour(m) <= 17.3 for m in M]); ew = np.array([era(m) for m in M]); wpx = np.array([m['width'] for m in M], float)
    seg = []
    for bi, r in enumerate(rows):
        for i in range(len(r['ring'])): seg.append((*r['ring'][i], *r['ring'][(i + 1) % len(r['ring'])], bi))
    seg = np.array(seg, float); smx, smy = (seg[:, 0] + seg[:, 2]) / 2, (seg[:, 1] + seg[:, 3]) / 2; idx = {r['key']: i for i, r in enumerate(rows)}
    out = []; stat = collections.Counter()
    for r in targets:
        own = idx[r['key']]
        for fi, f in enumerate(fronts(r)):
            n, u, o, L = np.array(f['n']), np.array(f['u']), np.array(f['o']), f['L']; mid = o + u * L / 2; zg = float(dem(*mid)); H = r['top'] - zg
            d = np.hypot(X - mid[0], Y - mid[1]); dn = (X - mid[0]) * n[0] + (Y - mid[1]) * n[1]; lat = (X - mid[0]) * u[0] + (Y - mid[1]) * u[1]
            latx = np.maximum(np.abs(lat) - L / 2, 0); cos = dn / np.maximum(np.hypot(dn, latx), 1e-6)
            ok = (dn > 4) & (dn < 75) & (cos > 0.34) & (d < 95)
            look = -(fwd[:, 0] * (X - mid[0]) + fwd[:, 1] * (Y - mid[1])) / np.maximum(d, 1e-6); ok &= pano | (look > 0.25)
            c = np.nonzero(ok)[0]
            if not len(c): stat['no photo'] += 1; continue
            rough = cos[c] ** 0.8 * ew[c] * np.where(day[c], 1, 0.25) * np.where(pano[c], wpx[c] / 6000, 0.9) / np.maximum(dn[c], 9) ** 0.5; c = c[np.argsort(-rough)][:1600]
            taken, pool = set(), []
            for j in c:  # one photo per 3 m cell, era and kind is plenty
                q = (round(X[j] / 3), round(Y[j] / 3), ew[j], bool(pano[j]), bool(day[j]))
                if q in taken: continue
                taken.add(q); pool.append(j)
                if len(pool) >= 140: break
            near = np.nonzero((np.abs(smx - mid[0]) < 110) & (np.abs(smy - mid[1]) < 110))[0]; sg = seg[near]; best = []
            us = np.linspace(0.04, 0.96, 7) * L; low = np.array([1.0, 4.0, 8.0, 12.0]); low = low[low < H + 1]; high = np.linspace(1.0, max(H, 4), 7)
            grid = lambda zs: np.array([[[*(o + u * uu), zg + zz] for uu in us] for zz in zs])
            Gl, Gh = grid(low), grid(high); ctr = np.array([[*(mid + u * k), zg + zz] for k, zz in ((0, 3), (1, 3), (0, 4))])
            for j in pool:
                m = M[j]; cam = Cam(m, X[j], Y[j], dem); w, h = m['width'], m['height']
                def inside(G):
                    x, y, k = cam.project(G, w, h); bot = 0.80 if cam.type == 'perspective' else 0.92  # bonnet and overlay at the bottom of dashcam frames
                    return float(np.mean(k & (x > 4) & (x < w - 4) & (y > 4) & (y < h * bot)))
                il = inside(Gl)
                if il < 0.3: continue
                ih = inside(Gh); x, y, k = cam.project(ctr, w, h)
                if not k.all(): # wall centre outside the frame: measure at the visible part instead
                    ppm = 12.0
                else: ppm = float(min(math.hypot(x[1] - x[0], y[1] - y[0]), math.hypot(x[2] - x[0], y[2] - y[0]) if cam.type != 'spherical' else 1e9))
                vis = np.mean([not blocked(X[j], Y[j], *(o + u * q * L), sg, own) for q in (0.08, 0.3, 0.5, 0.7, 0.92)])
                if vis < 0.4: continue
                q = float(vis * cos[j] ** 0.6 * ew[j] * (1 if day[j] else 0.3))
                best.append({'id': m['id'], 'whole': round(q * ih * min(1, ppm / 14), 4), 'street': round(q * il * min(1, ppm / 45), 4), 'ppm': round(ppm, 1), 'cos': round(float(cos[j]), 2), 'dn': round(float(dn[j]), 1),
                             'lat': round(float(lat[j]), 1), 'X': round(float(X[j]), 2), 'Y': round(float(Y[j]), 2), 'in_low': round(il, 2), 'in_all': round(ih, 2), 'vis': round(float(vis), 2), 'year': year(m), 'hour': round(hour(m), 1),
                             'type': m['camera_type'], 'user': m['creator']['username'], 'seq': m['sequence']})
            keep = []
            for key, most in (('whole', a.keep), ('street', a.keep * 2 // 3)):  # spread out: some metres apart within each list
                got = []
                for q in sorted(best, key=lambda q: -q[key]):
                    if all(math.hypot(q['X'] - p['X'], q['Y'] - p['Y']) > a.apart or q['year'] // 3 != p['year'] // 3 for p in got): got.append(q)
                    if len(got) >= most: break
                keep += [q for q in got if q['id'] not in {p['id'] for p in keep}]
            if any(q['year'] >= 2023 for q in best) and not any(q['year'] >= 2023 for q in keep): keep.append(max((q for q in best if q['year'] >= 2023), key=lambda q: q['street']))
            stat['fronts'] += 1; stat['with photo'] += bool(keep); stat['with photo >= 2023'] += any(q['year'] >= 2023 for q in keep)
            out.append({'key': r['key'], 'front': fi, 'tile': r['tile'], 'score': r['score'], 'near': r['near'], 'side': r['side'], 'h': r['h'], 'H': round(H, 2), 'zg': round(zg, 2), 'L': round(L, 2), 'n': f['n'], 'u': f['u'], 'o': f['o'],
                        'floors': r['floors'], 'use': r['use'], 'arcade': r['arcade'], 'landmark': r['landmark'], 'src': r['src'], 'cand': keep})
    os.makedirs(a.work, exist_ok=True); ids = {q['id'] for f in out for q in f['cand']}; keepm = {m['id']: {k: v for k, v in m.items() if 'url' not in k} for m in M if m['id'] in ids}
    json.dump({'name': name, 'fronts': out, 'meta': keepm}, open(os.path.join(a.work, f'pick_{name}.json'), 'w'), ensure_ascii=False)
    print(name, 'targets', len(targets), dict(stat), 'photos', len(ids))

# ------------------------------------------------------------------ downloads
def _get(url, timeout=60):
    for k in range(4):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r: return r.read()
        except Exception as e: err = type(e).__name__
    raise RuntimeError(err)  # never include the URL: it carries the token
def _many(a, ids, field, folder, n):
    T = os.environ['MLY_T']; os.makedirs(folder, exist_ok=True)
    def one(i):
        p = os.path.join(folder, i + '.jpg')
        if os.path.exists(p) and os.path.getsize(p) > 2000: return 0
        try: u = json.loads(_get(f'https://graph.mapillary.com/{i}?fields={field}&access_token={T}'))[field]; b = _get(u, 120)
        except Exception: return 1
        open(p + '.part', 'wb').write(b); os.replace(p + '.part', p); return 0
    with cf.ThreadPoolExecutor(n) as ex: return sum(ex.map(one, ids))
def load(a): return json.load(open(os.path.join(a.work, f'pick_{a.front}.json')))
def thumbs(a):
    J = load(a); ids = sorted({q['id'] for f in J['fronts'] for q in f['cand']}); print('thumbs', len(ids), 'failed', _many(a, ids, 'thumb_1024_url', os.path.join(a.work, 'thumb'), 16))
def urls(a):
    """signed image addresses of the chosen photos (they expire, carry no token), so another machine can do the downloading"""
    T = os.environ['MLY_T']; field = 'thumb_1024_url' if a.what == 'thumb' else 'thumb_original_url'; ids = json.load(open(os.path.join(a.work, f'need_thumb_{a.front}.json'))) if a.what == 'thumb' else sorted({i for f in load(a)['fronts'] for i in f.get('use_ids') or []}); have = set(a.have.split(',')) if a.have else set()
    def one(i):
        try: return i, json.loads(_get(f'https://graph.mapillary.com/{i}?fields={field}&access_token={T}'))[field]
        except Exception: return i, None
    with cf.ThreadPoolExecutor(32) as ex: r = dict(ex.map(one, [i for i in ids if i not in have]))
    json.dump(r, open(os.path.join(a.work, f'urls_{a.front}.json'), 'w')); print('addresses', len(r), 'failed', sum(v is None for v in r.values()))
def photos(a):
    """download from urls_<name>.json (no token needed) or, with MLY_T set, straight from the API"""
    full = os.path.join(a.work, 'thumb' if a.what == 'thumb' else 'photo'); os.makedirs(full, exist_ok=True); p = os.path.join(a.work, f'urls_{a.front}.json')
    if os.path.exists(p):
        def one(kv):
            q = os.path.join(full, kv[0] + '.jpg')
            if os.path.exists(q) and os.path.getsize(q) > 2000: return 0
            try: b = _get(kv[1], 120)
            except Exception: return 1
            open(q + '.part', 'wb').write(b); os.replace(q + '.part', q); return 0
        with cf.ThreadPoolExecutor(12) as ex: bad = sum(ex.map(one, [kv for kv in json.load(open(p)).items() if kv[1]]))
    else: J = load(a); bad = _many(a, sorted({i for f in J['fronts'] for i in f.get('use_ids') or []}), 'thumb_original_url', full, 12)
    print('photos in', full, len(os.listdir(full)), 'failed', bad)

def camera(J, q, dem, al):
    """the photo's camera at its skyline-corrected pose (align_photos.py), and how far to trust it"""
    r = al.get(q['id'])
    if not r or r['s'] < 0: return Cam(J['meta'][q['id']], q['X'], q['Y'], dem), 0.35
    from align_photos import rotz, small
    cam = Cam(J['meta'][q['id']], q['X'] + r['dx'], q['Y'] + r['dy'], dem); cam.R = small(r['dp'], r['dr']) @ cam.R @ rotz(r['dh']); return cam, 0.3 + 0.7 * min(1, max(0, (r['s'] - 0.35) / 0.55)) * min(1, r['n'] / 14)
def choose(a):
    """Rate every candidate at its corrected pose with the segmentation of segments.py: how much of the wall it really shows (house or shop
    sign at that spot, not tree, vehicle, pole, sky or another building), at what resolution and angle. The best few also need their
    thumbnail (elevation.py thumbs / urls --what thumb): too dark, washed out or blurred ones drop back. Keeps up to four photos per front."""
    from PIL import Image
    J = load(a); dem = DEM(); al = json.load(open(os.path.join(a.work, f'align_{a.front}.json'))); rows = json.load(open(os.path.join(a.work, f'front_{a.front}.json')))[a.front]['buildings']; seg = []; idx = {r['key']: i for i, r in enumerate(rows)}
    for bi, r in enumerate(rows):
        for i in range(len(r['ring'])): seg.append((*r['ring'][i], *r['ring'][(i + 1) % len(r['ring'])], bi))
    seg = np.array(seg, float); smx, smy = (seg[:, 0] + seg[:, 2]) / 2, (seg[:, 1] + seg[:, 3]) / 2; lab, ims = {}, {}; stat = collections.Counter(); need = set()
    def labels(i):
        if i not in lab: p = os.path.join(a.work, 'seg', i + '.png'); lab[i] = np.asarray(Image.open(p)) if os.path.exists(p) else None
        return lab[i]
    def thumb(i):
        if i not in ims: p = os.path.join(a.work, 'thumb', i + '.jpg'); ims[i] = np.asarray(Image.open(p).convert('L')).astype(np.float32) if os.path.exists(p) else None
        return ims[i]
    for f in J['fronts']:
        n, u, o, L, H = np.array(f['n']), np.array(f['u']), np.array(f['o']), f['L'], f['H']; us = np.linspace(0.02, 0.98, 41) * L; mid = o + u * L / 2; sg = seg[(np.abs(smx - mid[0]) < 120) & (np.abs(smy - mid[1]) < 120)]; own = idx[f['key']]; tq = np.linspace(0.04, 0.96, 9)
        zl, zh = np.linspace(0.8, min(H, 9), 14), np.linspace(0.8, H, 24)
        for q in f['cand']:
            q['whole2'] = q['street2'] = 0.0; q.pop('whole2_', 0); q.pop('street2_', 0); S = labels(q['id'])
            if S is None: stat['no segmentation'] += 1; continue
            cam, trust = camera(J, q, dem, al); h, w = S.shape; X, Y = cam.C[:2]; dn = (X - mid[0]) * n[0] + (Y - mid[1]) * n[1]; lat = (X - mid[0]) * u[0] + (Y - mid[1]) * u[1]
            if dn < 2.5: continue
            cs = dn / math.hypot(dn, max(abs(lat) - L / 2, 0)); vis = np.interp(us / L, tq, [not blocked(X, Y, *(o + u * t * L), sg, own) for t in tq]) > 0.5; q.update(cos=round(cs, 2), dn=round(dn, 1), trust=round(trust, 2)); full = J['meta'][q['id']]['width'] / w
            for key, zs, ppm in (('street2', zl, 48), ('whole2', zh, 18)):
                P = np.empty((len(zs), len(us), 3)); P[..., 0] = o[0] + u[0] * us; P[..., 1] = o[1] + u[1] * us; P[..., 2] = (f['zg'] + zs)[:, None]; x, y, k = cam.project(P, w, h)
                k &= (x > 1) & (x < w - 2) & (y > 1) & (y < h - 2) & vis[None]
                if k.mean() < 0.05: continue
                v = np.full(k.shape, 255, np.uint8); v[k] = S[y[k].astype(int), x[k].astype(int)]; good = (v == 1) | (v == 5); sky = float((v == 4).mean()); seen = float(good.mean()); g = np.hypot(np.diff(x, axis=1), np.diff(y, axis=1))[k[:, 1:] & k[:, :-1]]
                d = float(np.median(g)) / (us[1] - us[0]) * full if len(g) else 0.0
                q[key] = round(seen * trust * era_of(q) * min(1, d / ppm) ** 0.8 * min(1, cs + 0.2) * max(0, 1 - sky / max(k.mean(), .01)) ** 1.5, 4)
                q[key + '_'] = {'seen': round(seen, 2), 'sky': round(sky, 2), 'tree': round(float((v == 2).mean()), 2), 'car': round(float((v == 3).mean()), 2), 'ppm': round(d, 1), 'cols': ''.join(str(min(9, int(c * 10))) for c in good.reshape(len(zs), -1).mean(0)[::4])}
                if key == 'street2': reg = (x[k].min() / w, y[k].min() / h, x[k].max() / w, y[k].max() / h); q['reg'] = [round(float(t), 4) for t in reg]
        # light and sharpness, from the thumbnail of the promising ones only
        short = {id(q): q for key in ('whole2', 'street2') for q in sorted(f['cand'], key=lambda q: -q[key])[:a.short] if q[key] > 0}
        for q in short.values():
            T = thumb(q['id'])
            if T is None: need.add(q['id']); q['light'] = None; continue
            h, w = T.shape; x0, y0, x1, y1 = q.get('reg') or (0, 0, 1, 1); c = T[int(y0 * h):max(int(y1 * h), int(y0 * h) + 8), int(x0 * w):max(int(x1 * w), int(x0 * w) + 8)]
            lum = float(np.median(c)); spread = float(np.percentile(c, 95) - np.percentile(c, 5)); gy, gx = np.gradient(c); edge = float(np.percentile(np.hypot(gx, gy), 90)) / (spread + 12); k = 1.0
            k *= 0.12 if lum < 32 else 0.5 if lum < 52 else 0.8 if lum < 66 else 0.45 if lum > 225 else 0.8 if lum > 205 else 1; k *= 0.5 if spread < 45 else 0.8 if spread < 70 else 1; k *= 0.55 if edge < 0.045 else 0.8 if edge < 0.07 else 1
            q['light'] = round(k, 2); q['look'] = [round(lum), round(spread), round(edge, 3)]
        for q in f['cand']:
            k = q.get('light') if id(q) in short else 0.3
            for key in ('whole2', 'street2'): q[key + 'f'] = round(q[key] * (0.6 if k is None else k), 4)
        c = [q for q in f['cand'] if q['whole2f'] > 0 or q['street2f'] > 0]; f['use_ids'] = []
        if not c: stat['nothing usable'] += 1; continue
        A = max(c, key=lambda q: q['whole2f']); S1 = max(c, key=lambda q: q['street2f']); sel = [A['id']]; roles = {'A': A['id'], 'street': S1['id']}
        cols = lambda q: np.array([int(t) for t in (q.get('street2_') or {}).get('cols', '0' * 11)], float) / 9
        have = cols(S1); S2 = max((q for q in c if q is not S1), key=lambda q: float(np.maximum(cols(q) - have, 0).mean()) * (q['street2f'] / max(q.get('street2_', {}).get('seen', 1), .05)), default=None)
        if S2 and float(np.maximum(cols(S2) - have, 0).mean()) > 0.12 and S2['street2f'] > 0.12 * S1['street2f']: roles['street2'] = S2['id']
        far = [q for q in c if q['id'] not in (A['id'],) and (math.hypot(q['X'] - A['X'], q['Y'] - A['Y']) > 6 or q['year'] != A['year']) and q['whole2f'] > 0.25 * A['whole2f']]
        if far and (A['whole2f'] < 0.45 or A['trust'] < 0.75): roles['B'] = max(far, key=lambda q: q['whole2f'])['id']
        f['roles'] = roles; f['use_ids'] = list(dict.fromkeys(roles.values())); by = {q['id']: q for q in c}; a_, s_ = A['whole2f'], S1['street2f']
        stat['whole good' if a_ > 0.35 else 'whole fair' if a_ > 0.15 else 'whole poor'] += 1; stat['street good' if s_ > 0.35 else 'street fair' if s_ > 0.15 else 'street poor'] += 1; stat['from 2023'] += any(by[i]['year'] >= 2023 for i in f['use_ids']); stat[A['type']] += 1
    json.dump(J, open(os.path.join(a.work, f'pick_{a.front}.json'), 'w'), ensure_ascii=False); json.dump(sorted(need), open(os.path.join(a.work, f'need_thumb_{a.front}.json'), 'w')); print(a.front, len(J['fronts']), dict(stat), 'photos', len({i for f in J['fronts'] for i in f.get('use_ids') or []}), 'thumbnails still needed', len(need))
def era_of(q): y = q['year']; return 1.0 if y >= 2025 else 0.92 if y >= 2023 else 0.6

# ------------------------------------------------------------------ panels
def bilinear(im, x, y):
    h, w = im.shape[:2]; x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001); i, j = x.astype(int), y.astype(int); p, q = (x - i)[..., None], (y - j)[..., None]
    return im[j, i] * (1 - p) * (1 - q) + im[j, i + 1] * p * (1 - q) + im[j + 1, i] * (1 - p) * q + im[j + 1, i + 1] * p * q
def pyramid(path):
    from PIL import Image
    im = Image.open(path).convert('RGB'); return [np.asarray(im), np.asarray(im.reduce(2)), np.asarray(im.reduce(4))]
def wall(pyr, cam, f, u0, u1, z0, z1, ppm):
    """the wall plane from u0..u1 along the front and z0..z1 above the pavement, resampled at ppm pixels per metre"""
    n, u, o = map(np.array, (f['n'], f['u'], f['o'])); W, H = max(2, int((u1 - u0) * ppm)), max(2, int((z1 - z0) * ppm)); uu = u0 + (np.arange(W) + .5) / ppm; zz = z1 - (np.arange(H) + .5) / ppm
    P = np.empty((H, W, 3)); P[..., 0] = o[0] + u[0] * uu; P[..., 1] = o[1] + u[1] * uu; P[..., 2] = (f['zg'] + zz)[:, None]
    h, w = pyr[0].shape[:2]; x, y, k = cam.project(P, w, h); m = k & (x >= 0) & (x < w - 1) & (y >= 0) & (y < h - 1); lv = 0
    if m.sum() > 50:
        g = np.hypot(np.diff(x, axis=1), np.diff(y, axis=1)); g = np.median(g[m[:, 1:] & (g < 40)]) if (m[:, 1:] & (g < 40)).any() else 1; lv = 0 if g < 1.6 else 1 if g < 3.2 else 2
    im = pyr[lv].astype(np.float32); hh, ww = im.shape[:2]; out = bilinear(im, (x + .5) * ww / w - .5, (y + .5) * hh / h - .5); out[~m] = 84; return out.clip(0, 255).astype(np.uint8), float(m.mean()), (x / w, y / h, m)
def _panel_job(job):
    from PIL import Image, ImageDraw, ImageFont
    work, name, front_items, rows = job; J = _panel_job.J; al = _panel_job.al; dem = _panel_job.dem; D = os.path.join(work, 'panel_' + name); out = {}; F = lambda z: ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', z); pyr = {}
    def photo(i):
        if i not in pyr:
            if len(pyr) > 3: pyr.pop(next(iter(pyr)))
            pyr[i] = pyramid(os.path.join(work, 'photo', i + '.jpg'))
        return pyr[i]
    for f in front_items:
        n, u, o, L, H = np.array(f['n']), np.array(f['u']), np.array(f['o']), f['L'], f['H']; plane = float(o @ n); base = float(o @ u); nb = []
        for r in rows:  # outlines of the neighbours in the same street wall, to see whether the whole row is shifted
            if r['key'] == f['key']: continue
            R = r['ring']
            if abs(R[0][0] - o[0]) > 90 or abs(R[0][1] - o[1]) > 90: continue
            us = []
            for i in range(len(R)):
                (ax, ay), (bx, by) = R[i], R[(i + 1) % len(R)]; l = math.hypot(bx - ax, by - ay)
                if l > 1.5 and ((by - ay) * n[0] - (bx - ax) * n[1]) / l > 0.9 and -9 < ax * n[0] + ay * n[1] - plane < 4: us += [ax * u[0] + ay * u[1] - base, bx * u[0] + by * u[1] - base]
            if us and min(us) < L + 12 and max(us) > -12: nb.append((r['key'], min(us), max(us), r['top'] - f['zg']))
        have = {i for i in f['use_ids'] if os.path.exists(os.path.join(work, 'photo', i + '.jpg'))}; C = {q['id']: q for q in f['cand']}; ro = {k: C[i] for k, i in f['roles'].items() if i in have}
        if not ro: continue
        A = ro.get('A') or next(iter(ro.values())); mg = min(9.0, max(4.0, L * 0.3)); top = min(H + 5, 70); views = []; zt = min(H + 1.5, 12.5); pS = min(64.0, 1500 / (L + 3))
        views.append(('A', A, -mg, L + mg, -1.2, top, min(42.0, 980 / (L + 2 * mg), 900 / (top + 1.2)), 5))
        if 'B' in ro: views.append(('B', ro['B'], -mg, L + mg, -1.2, top, min(30.0, 620 / (L + 2 * mg), 620 / (top + 1.2)), 5))
        for k in ('street', 'street2'):
            if k in ro: views.append((k, ro[k], -1.5, L + 1.5, -0.8, zt, pS, 2))
        pics = []; meta = {}
        for tag, q, u0, u1, z0, z1, ppm, st in views:
            cam, trust = camera(J, q, dem, al); im, cov, at = wall(photo(q['id']), cam, f, u0, u1, z0, z1, ppm); pic = Image.fromarray(im); d = ImageDraw.Draw(pic); W, Hh = pic.size; X = lambda v: (v - u0) * ppm; Y = lambda v: (z1 - v) * ppm; boxes = []
            sj = os.path.join(work, 'seg', q['id'] + '.json')
            if tag != 'A' and tag != 'B' and os.path.exists(sj):  # shop and advertising signs Mapillary found in this photo, as boxes on the wall (a check that none is overlooked)
                sg = json.load(open(sj)); idm = Image.new('I', (1024, 768), 0); di = ImageDraw.Draw(idm)
                for k, (v, poly) in enumerate(sg): di.polygon([(x * 1024, y * 768) for x, y in poly], fill=k + 1) if len(poly) > 2 else None
                xx, yy, m = at; I = np.where(m, np.asarray(idm)[np.clip((yy * 768).astype(int), 0, 767), np.clip((xx * 1024).astype(int), 0, 1023)], 0)
                for k in np.unique(I[I > 0]):
                    r_, c_ = np.nonzero(I == k); w_, h_ = (c_.max() - c_.min() + 1) / ppm, (r_.max() - r_.min() + 1) / ppm
                    if w_ * h_ > 0.25 and len(r_) > 0.25 * w_ * h_ * ppm * ppm: boxes.append([sg[k - 1][0], round(float(u0 + c_.min() / ppm), 1), round(float(u0 + c_.max() / ppm), 1), round(float(z1 - r_.max() / ppm), 1), round(float(z1 - r_.min() / ppm), 1)])
            def dash(p, q_, col, on=9, off=9, wd=2):
                l = math.hypot(q_[0] - p[0], q_[1] - p[1]); t = 0
                while t < l: e = min(l, t + on); d.line([p[0] + (q_[0] - p[0]) * t / l, p[1] + (q_[1] - p[1]) * t / l, p[0] + (q_[0] - p[0]) * e / l, p[1] + (q_[1] - p[1]) * e / l], fill=col, width=wd); t += on + off
            if tag in ('A', 'B'):
                for k, a0, a1, tz in nb:
                    for v in (a0, a1):
                        if u0 < v < u1 and min(abs(v), abs(v - L)) > 0.8: dash((X(v), Y(0)), (X(v), Y(min(tz, z1))), (255, 220, 0), 5, 11, 1)
                    if tz < z1: dash((max(0, X(a0)), Y(tz)), (min(W, X(a1)), Y(tz)), (255, 220, 0), 5, 11, 1)
            for v in (0, L): dash((X(v), 0), (X(v), Hh), (255, 0, 255))
            dash((X(0), Y(H)), (X(L), Y(H)), (0, 255, 255)); dash((X(0), Y(0)), (X(L), Y(0)), (255, 70, 70), 5, 12, 1)
            fr = Image.new('RGB', (W + 32, Hh + 42), (16, 16, 16)); fr.paste(pic, (32, 20)); d = ImageDraw.Draw(fr); f1 = F(14)
            for z in range(0, int(z1) + 1, st): y = 20 + Y(z); d.line([24, y, 32, y], fill=(255, 255, 255)); d.text((2, y - 8), str(z), font=f1, fill=(255, 255, 255))
            for m in range(0, int(L) + 1, st): x = 32 + X(m); d.line([x, 20 + Hh, x, 27 + Hh], fill=(255, 255, 255)); d.text((x + 3, 23 + Hh), str(m), font=f1, fill=(255, 255, 255))
            d.text((34, 2), f"{tag}  {q['year']}  trust {trust:.2f}", font=f1, fill=(255, 235, 60)); pics.append(fr); meta[tag] = {'photo': q['id'], 'year': q['year'], 'user': q['user'], 'trust': round(trust, 2), 'cover': round(cov, 2), **({'signs': boxes} if boxes else {})}
        # arrange: whichever grouping into rows shows everything largest
        T = [v[0] for v in views]; pc = dict(zip(T, pics)); best = None
        for rows_ in ([['A', 'B'], ['street'], ['street2']], [['A', 'street'], ['B', 'street2']], [['A', 'B'], ['street', 'street2']], [['A', 'B', 'street', 'street2']], [['A', 'street', 'street2'], ['B']]):
            rr = [r for r in ([pc[t] for t in r if t in pc] for r in rows_) if r]; W_ = max(sum(p.size[0] for p in r) for r in rr); H_ = sum(max(p.size[1] for p in r) for r in rr) + 26; k = min(1, 1540 / W_, 1640 / H_)
            if best is None or (k, -W_ * H_) > best[0]: best = ((k, -W_ * H_), rr, W_, H_)
        (k, _), rr, W_, H_ = best; sh = Image.new('RGB', (W_, H_), (0, 0, 0)); y = 26
        for r in rr:
            x = 0
            for p in r: sh.paste(p, (x, y)); x += p.size[0]
            y += max(p.size[1] for p in r)
        ImageDraw.Draw(sh).text((6, 3), f"{f['key']}  front {f['front']}   wall {L:.1f} m wide, {H:.1f} m high" + (f", {f['floors']} floors in the survey" if f.get('floors') else ''), font=F(18), fill=(120, 255, 140))
        if k < 1: sh = sh.resize((int(W_ * k), int(H_ * k)), Image.LANCZOS)
        nm = f"{f['key'].replace(':', '_')}_{f['front']}"; sh.save(os.path.join(D, nm + '.jpg'), quality=80)
        out[nm] = {'key': f['key'], 'front': f['front'], 'L': L, 'H': H, 'floors': f.get('floors'), 'use': f.get('use'), 'landmark': f.get('landmark'), 'arcade': f.get('arcade'), 'score': f['score'], 'near': f['near'], 'side': f['side'], 'grade': [A['whole2f'], ro['street']['street2f'] if 'street' in ro else 0], 'views': meta, 'size': list(sh.size)}
    return out
def _panel_init(work, name):
    _panel_job.J = json.load(open(os.path.join(work, f'pick_{name}.json'))); _panel_job.al = json.load(open(os.path.join(work, f'align_{name}.json'))); _panel_job.dem = DEM()
def panels(a):
    import multiprocessing as mp
    J = load(a); rows = json.load(open(os.path.join(a.work, f'front_{a.front}.json')))[a.front]['buildings']; D = os.path.join(a.work, 'panel_' + a.front); os.makedirs(D, exist_ok=True); only = set(a.only.split(',')) if a.only else None
    F = [f for f in J['fronts'] if f.get('use_ids') and (not only or f['key'] in only)]; F.sort(key=lambda f: f['use_ids'][0]); ch = [F[i:i + 6] for i in range(0, len(F), 6)]; rs = [{k: r[k] for k in ('key', 'ring', 'top')} for r in rows if r['near']]
    with mp.get_context('spawn').Pool(a.jobs, initializer=_panel_init, initargs=(a.work, a.front)) as p: info = {k: v for r in p.imap_unordered(_panel_job, [(a.work, a.front, c, rs) for c in ch]) for k, v in r.items()}
    old = json.load(open(os.path.join(D, 'panels.json'))) if only and os.path.exists(os.path.join(D, 'panels.json')) else {}; old.update(info); json.dump(old, open(os.path.join(D, 'panels.json'), 'w'), ensure_ascii=False, indent=0); print('panels', len(info), '->', D)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['pick', 'thumbs', 'choose', 'urls', 'photos', 'panels']); ap.add_argument('work'); ap.add_argument('front'); ap.add_argument('meta', nargs='?')
    ap.add_argument('--share', type=float, default=0.95); ap.add_argument('--only'); ap.add_argument('--maxw', type=float, default=1150); ap.add_argument('--maxh', type=float, default=900); ap.add_argument('--have'); ap.add_argument('--keep', type=int, default=14); ap.add_argument('--apart', type=float, default=4.0); ap.add_argument('--jobs', type=int, default=4); ap.add_argument('--what', choices=['photo', 'thumb'], default='photo'); ap.add_argument('--short', type=int, default=5)
    a = ap.parse_args(); {'pick': pick, 'thumbs': thumbs, 'choose': choose, 'urls': urls, 'photos': photos, 'panels': panels}[a.cmd](a)
