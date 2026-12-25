"""Correct the position and heading of street photos against the skyline of the building model.

  python3 tools/streetview/align_photos.py <work dir> <name> [--dump DIR] [--jobs 6] [--ids a,b]

Half of the Mapillary photos only carry the phone's GPS position (several metres off, enough to read the house next door), and
structure-from-motion poses drift by a few metres too. What a photo does show reliably is where the sky ends. For every candidate photo
of pick_<name>.json (elevation.py) this looks for the shift (up to 11 m), heading, pitch and roll at which the roof lines of the model
have sky just above them and none just below. Trees hide the sky on both sides of a roof line and so carry no vote.
Neighbouring photos of one sequence share their error: a second pass starts from the median of the neighbours and stays close to it.
Writes align_<name>.json: {photo id: {dx, dy, dh, dp, dr, s0 (score as delivered), s (score after), n (sky samples that voted)}}.
"""
import argparse, collections, ctypes, glob, json, math, os, subprocess, sys, time
import multiprocessing as mp
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import elevation as EL

G = {}; HERE = os.path.dirname(os.path.abspath(__file__)); D_ = ctypes.POINTER(ctypes.c_double); F_ = ctypes.POINTER(ctypes.c_float); U_ = ctypes.POINTER(ctypes.c_ubyte); I_ = ctypes.POINTER(ctypes.c_int)

def sky_mask(path):
    q = path.replace('/thumb/', '/seg/')[:-4] + '.png'
    if os.path.exists(q): return np.asarray(Image.open(q))  # Mapillary's segmentation (segments.py)
    im = Image.open(path).convert('RGB'); a = np.asarray(im).astype(np.float32); lum = a.mean(2); s = ndi.uniform_filter(lum, 3)
    g = np.hypot(ndi.sobel(s, 1), ndi.sobel(s, 0)) / 4; r, b = a[..., 0], a[..., 2]
    if np.percentile(lum, 97) < 90: return None  # night
    c = (g < 9) & (((b > r - 4) & (lum > 100)) | (lum > 222)); c = ndi.binary_opening(c, iterations=1); lab, n = ndi.label(c)
    if not n: return np.ones(lum.shape, np.uint8)
    h = lum.shape[0]; top = lab[:max(3, h // 7)]; ids, cnt = np.unique(top[top > 0], return_counts=True); keep = ids[cnt > 40]
    m = np.isin(lab, keep); return np.where(ndi.binary_closing(m, iterations=3) | m, 4, 1).astype(np.uint8)  # clouds, wires; without a segmentation everything else counts as house

def library(work):
    src, so = os.path.join(HERE, 'skyline.c'), os.path.join(work, 'skyline.so')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.run(['clang', '-O3', '-ffast-math', '-shared', '-fPIC', '-o', so, src], check=True)
    return so

def setup(dump, so):
    E = []
    for f in sorted(glob.glob(os.path.join(dump, 't_*.json'))):
        for b in json.load(open(f))['buildings']:
            if b.get('dropped'): continue
            r = b['ring']
            for i in range(len(r)): E.append((*r[i], *r[(i + 1) % len(r)], b['top']))
    G['E'] = np.array(E, np.float32); G['mx'] = (G['E'][:, 0] + G['E'][:, 2]) / 2; G['my'] = (G['E'][:, 1] + G['E'][:, 3]) / 2; G['dem'] = EL.DEM(); c = G['c'] = ctypes.CDLL(so)
    d, i = ctypes.c_double, ctypes.c_int; c.skyline.argtypes = [F_, i, D_, D_, i, d, d, d, i, F_]; c.score.restype = d; c.score.argtypes = [i, D_, D_, U_, i, i, F_, d, d, i, I_]; c.sweep.argtypes = [i, D_, D_, U_, i, i, F_, i, D_, i, d, d, i, D_, I_]

dp = lambda a: a.ctypes.data_as(D_)
def skyline(A, cx, cy, ez, fan):
    """tangent of the elevation of the model's roof line for camera positions x the fan of azimuths (start, step, count)"""
    cx, cy = np.ascontiguousarray(cx, np.float64), np.ascontiguousarray(cy, np.float64); o = np.empty((len(cx), fan[2]), np.float32); G['c'].skyline(A.ctypes.data_as(F_), len(A), dp(cx), dp(cy), len(cx), ez, fan[0], fan[1], fan[2], o.ctypes.data_as(F_)); return o

def rotz(d):  # turn the camera clockwise by d degrees (compass sense): world -> camera of the turned pose
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def small(p, r):  # pitch up by p, roll by r, in the camera frame
    a, b = math.radians(p), math.radians(r); P = np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]]); Q = np.array([[math.cos(b), math.sin(b), 0], [-math.sin(b), math.cos(b), 0], [0, 0, 1]]); return Q @ P

KIND = {'fisheye': 1, 'spherical': 2, 'equirectangular': 2}
def solve(job):
    m, X, Y, thumb, prior = job
    try: sky = sky_mask(thumb)
    except Exception: return None
    if sky is None or (sky == 4).mean() < 0.01: return {'s0': -1, 's': -1, 'n': 0, 'dx': 0, 'dy': 0, 'dh': 0, 'dp': 0, 'dr': 0}
    sky = np.ascontiguousarray(sky, np.uint8); h, w = sky.shape; c = G['c']; cam = EL.Cam(m, X, Y, G['dem']); ez = float(cam.C[2]); E = G['E']; near = (np.abs(G['mx'] - X) < 240) & (np.abs(G['my'] - Y) < 240) & (E[:, 4] - ez > 3); A = E[near]
    if len(A) < 8: return None
    d = np.hypot(G['mx'][near] - X, G['my'][near] - Y); A = np.ascontiguousarray(A[(A[:, 4] - ez) / np.maximum(d - 12, 3) > 0.05]); kind = KIND.get(cam.type, 0); cp = np.array(cam.cp, np.float64)
    if kind == 2: fan = (0.0, math.radians(2.5), 144)
    else: f = cam.R[2]; fan = (math.atan2(f[0], f[1]) - math.radians(66), math.radians(1.5), 89)
    R0 = np.ascontiguousarray(cam.R, np.float64); px, py, ph = prior or (0, 0, 0); tight = prior is not None; v_ = ctypes.c_int()
    def reg(dx, dy, dh, dp_=0, dr=0): return 0.0011 * (dx * dx + dy * dy) + 0.0012 * dh * dh + 0.0016 * (dp_ * dp_ + dr * dr) + ((0.004 * ((dx - px) ** 2 + (dy - py) ** 2) + 0.004 * (dh - ph) ** 2) if tight else 0)
    def one(R, el): R = np.ascontiguousarray(R, np.float64); s = c.score(kind, dp(R), dp(cp), sky.ctypes.data_as(U_), w, h, el.ctypes.data_as(F_), *fan, ctypes.byref(v_)); return s, v_.value
    s0, n0 = one(R0, skyline(A, [X], [Y], ez, fan)[0]); best = (s0, 0, 0, 0, 0, 0, n0)
    rng = np.arange(-4, 4.1, 1.0) if tight else np.arange(-10.5, 10.6, 1.5); hs = np.arange(-3, 3.1, 1.0) if tight else np.arange(-7.5, 7.6, 1.5); gx, gy = (q.ravel() for q in np.meshgrid(px + rng, py + rng)); hh = np.ascontiguousarray(ph + hs, np.float64)
    L = skyline(A, X + gx, Y + gy, ez, fan); cand = []
    for p0 in ((0.0,) if kind == 2 else (-4.0, 0.0, 4.0)):  # dashcams: the pitch of the pose is the least certain part
        Rp = np.ascontiguousarray(small(p0, 0) @ R0, np.float64); S = np.empty((len(gx), len(hh))); N = np.empty((len(gx), len(hh)), np.int32)
        c.sweep(kind, dp(Rp), dp(cp), sky.ctypes.data_as(U_), w, h, L.ctypes.data_as(F_), len(gx), dp(hh), len(hh), *fan, dp(S), N.ctypes.data_as(I_))
        V = S - reg(gx[:, None], gy[:, None], hh[None], p0)
        for i in np.argsort(-V, None)[:60]: a, b = divmod(int(i), len(hh)); cand.append((float(V[a, b]), gx[a], gy[a], hh[b], p0, 0.0, int(N[a, b])))
    cand.sort(key=lambda q: -q[0]); top = []
    for q in cand:
        if all(math.hypot(q[1] - t[1], q[2] - t[2]) > 2.2 or abs(q[4] - t[4]) > 3 for t in top): top.append(q)
        if len(top) >= 5: break
    for q0 in top:  # refine: coordinate search with shrinking steps
        el = {}
        def ev(p):
            k = (round(p[0], 2), round(p[1], 2))
            if k not in el: el[k] = skyline(A, [X + p[0]], [Y + p[1]], ez, fan)[0]
            s, n = one(small(p[3], p[4]) @ R0 @ rotz(p[2]), el[k]); return s - reg(*p), n
        p = [float(v) for v in q0[1:6]]; v, n = ev(p); step = [0.8, 0.8, 0.8, 1.5, 1.5]
        for it in range(5):
            moved = True; g = 0
            while moved and g < 6:
                moved = False; g += 1
                for j in range(5):
                    for sg in (1, -1):
                        q = list(p); q[j] += sg * step[j]
                        if abs(q[0]) > 12 or abs(q[1]) > 12 or abs(q[2]) > 10 or abs(q[3]) > 9 or abs(q[4]) > 7: continue
                        z, nn = ev(q)
                        if z > v + 1e-4: p, v, n, moved = q, z, nn, True; break
            step = [t / 2 for t in step]
        if v > best[0]: best = (v, *p, n)
    s = best[0] + (reg(*best[1:6]) if any(best[1:6]) else 0)
    return {'dx': round(float(best[1]), 2), 'dy': round(float(best[2]), 2), 'dh': round(float(best[3]), 2), 'dp': round(float(best[4]), 2), 'dr': round(float(best[5]), 2), 's0': round(s0, 3), 's': round(float(s), 3), 'n': best[6]}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('work'); ap.add_argument('name'); ap.add_argument('--dump'); ap.add_argument('--jobs', type=int, default=6); ap.add_argument('--ids'); ap.add_argument('--one-pass', action='store_true'); a = ap.parse_args(); t0 = time.time()
    J = json.load(open(os.path.join(a.work, f'pick_{a.name}.json'))); pos = {q['id']: (q['X'], q['Y']) for f in J['fronts'] for q in f['cand']}; ids = [i for i in (a.ids.split(',') if a.ids else sorted(pos)) if os.path.exists(os.path.join(a.work, 'thumb', i + '.jpg')) or os.path.exists(os.path.join(a.work, 'seg', i + '.png'))]
    dump = a.dump or os.path.join(a.work, 'dump'); th = lambda i: os.path.join(a.work, 'thumb', i + '.jpg'); M = J['meta']
    with mp.get_context('spawn').Pool(a.jobs, initializer=setup, initargs=(dump, library(a.work))) as pool:
        r1 = dict(zip(ids, pool.map(solve, [(M[i], *pos[i], th(i), None) for i in ids], chunksize=8))); print('pass 1', len(ids), round(time.time() - t0), 's', flush=True); res = {i: r for i, r in r1.items() if r}
        if not a.one_pass:
            by = collections.defaultdict(list)
            for i in res: by[M[i]['sequence']].append(i)
            jobs = []
            for i in res:
                nb = [j for j in by[M[i]['sequence']] if j != i and abs(M[j]['captured_at'] - M[i]['captured_at']) < 40000 and math.hypot(pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]) < 120 and res[j]['s'] > 0.3 and res[j]['n'] >= 12]
                if len(nb) < 2: continue
                jobs.append((i, (M[i], *pos[i], th(i), tuple(float(np.median([res[j][k] for j in nb] + ([res[i][k]] if res[i]['s'] > 0.3 else []))) for k in ('dx', 'dy', 'dh')))))
            r2 = pool.map(solve, [j[1] for j in jobs], chunksize=8)
            for (i, j), r in zip(jobs, r2):
                if r: r['first'] = [res[i]['dx'], res[i]['dy'], res[i]['dh'], res[i]['s']]; r1[i] = r
            res = {i: r for i, r in r1.items() if r}; print('pass 2', len(jobs), round(time.time() - t0), 's')
    json.dump(res, open(os.path.join(a.work, f'align_{a.name}.json'), 'w')); s = np.array([r['s'] for r in res.values()]); s0 = np.array([r['s0'] for r in res.values()]); mv = np.array([math.hypot(r['dx'], r['dy']) for r in res.values()])
    print(a.name, 'photos', len(res), 'score before/after', np.median(s0).round(2), np.median(s).round(2), 'moved m p50/p90', np.percentile(mv, [50, 90]).round(1), 'good (s > 0.4):', int((s > .4).sum()))
