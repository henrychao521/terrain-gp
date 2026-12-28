"""Real fronts on the walls: the street photos laid flat on every wall of models/taipei/<tile>.walls.json, from the first floor up.

  photo_walls.py <walls dir> <out dir> --work <photo work dir> --world <footprints.json> --tracks tr0.json .. [--exclude ids.json] [--tiles t_4_4,..] [--vis vis.json]

Per wall the best photo that shows it (skyline-corrected pose, seen from the front, sharp enough, daylight) covers what it can; further photos
fill what it misses. A photo counts only where a second one, taken from at least 4 m away, shows the same thing at the same place on the wall:
what stands in front of the wall or beside it moves between the two. Only picture parts labelled house or sign count: trees, cars, people, sky and other buildings are holes. A hole takes the
same bay of another storey, or the next bay of the same storey. The ground floor stays drawn (street.js): that is where people and number
plates are. A wall that photos show less than --cover of stays drawn too.
Each photo is first straightened (lines across level, uprights upright: squareness, straight), further photos are laid over the first where they match best, a
bay with a hole is replaced as a whole, and a result whose edges are not mostly level or upright (--square) is thrown away. --vis (wall_seen.py) names the walls a
driver sees; the others keep the older, stricter limits (STRICT). Writes <out>/<tile>.p<n>.jpg, which photo_pages.py turns into the game's
WebP after blurring people and lettering on billboards, and
<out>/<tile>.photo.json {pages, walls: {index: [page, u0, v0, u1, v1, y0, y1]}, photos: used ids}. Pictures are CC BY-SA 4.0 (Mapillary contributors).
"""
import argparse, glob, json, math, os, sys, collections
import multiprocessing as mp
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from shapely.geometry import Polygon, LineString
from shapely.strtree import STRtree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import elevation as EL
ap = argparse.ArgumentParser(); ap.add_argument('walls'); ap.add_argument('out'); ap.add_argument('--work', required=True); ap.add_argument('--world', required=True); ap.add_argument('--tracks', nargs='+', required=True)
ap.add_argument('--exclude'); ap.add_argument('--tiles'); ap.add_argument('--agree', type=float, default=.2); ap.add_argument('--cover', type=float, default=.3); ap.add_argument('--square', type=float, default=.13); ap.add_argument('--low', type=float, default=8); ap.add_argument('--vis'); ap.add_argument('--gain', type=float, default=.03); ap.add_argument('--cell', type=float, default=.1); ap.add_argument('--shift', type=float, default=1.5); ap.add_argument('--one', type=float, default=.35); ap.add_argument('--jobs', type=int, default=8); ap.add_argument('--page', type=int, default=2048)
HOUSE = (1,); SIGN = 5  # the labels of segments.py. Signs and billboards (portraits, telephone numbers) are never copied: the game draws its own
lin = lambda a: np.where(a > .04045, ((a + .055) / 1.055) ** 2.4, a / 12.92); srgb = lambda a: np.where(a > .0031308, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055, a * 12.92)
_im = collections.OrderedDict()
def picture(i):
    if i not in _im:
        p = next((q for q in (f'{W}/photo/{i}.jpg', f'{W}/thumb/{i}.jpg') if os.path.exists(q)), None)
        if not p: return None
        im = Image.open(p); im.draft('RGB', (2600, 2600)); im = im.convert('RGB')
        if max(im.size) > 3200: im.thumbnail((3200, 3200), Image.BILINEAR)
        _im[i] = (np.asarray(im), np.asarray(Image.open(f'{W}/seg/{i}.png')))
        while len(_im) > 10: _im.popitem(last=False)
    return _im[i]
_sm = {}
_ns = {}
def near_sign(i):
    if i not in _ns: sg = picture(i)[1]; _ns[i] = nd.binary_dilation(sg == SIGN, iterations=max(2, sg.shape[1] // 400))
    return _ns[i]
_wb = {}
def white(i):  # the road is grey: what colour it has in the photo is the light's or the camera's
    if i not in _wb:
        im, sg = picture(i); h, w = sg.shape; x = lin(np.asarray(Image.fromarray(im).resize((w, h), Image.BILINEAR), np.float32) / 255); m = sg == 7
        if m.sum() < 3000: _wb[i] = np.ones(3)
        else: c = np.median(x[m], 0) + .004; _wb[i] = np.clip((c.mean() / c) ** .7, .75, 1.35)
    return _wb[i]
def small(i):  # a photo at 1/8: darkest, mean and brightest of each cell (local contrast)
    if i not in _sm:
        p = next((q for q in (f'{W}/thumb/{i}.jpg', f'{W}/photo/{i}.jpg') if os.path.exists(q)), None)
        if p is None: return None
        im = Image.open(p); im.draft('L', (1024, 1024)); g = np.asarray(im.convert('L').resize((1024, 1024 * im.size[1] // im.size[0])), np.float32) / 255; h = g.shape[0] // 16; c = g[:h * 16].reshape(h, 16, 64, 16).transpose(0, 2, 1, 3).reshape(h, 64, 256); _sm[i] = np.stack([np.percentile(c, 8, -1), c.mean(-1), np.percentile(c, 95, -1)], -1)
    return _sm[i]
def sample(a, u, v):
    h, w = a.shape[:2]; u = np.clip(u - .5, 0, w - 1.001); v = np.clip(v - .5, 0, h - 1.001); i, j = u.astype(int), v.astype(int); fu, fv = (u - i)[..., None], (v - j)[..., None]
    return (a[j, i] * (1 - fu) + a[j, i + 1] * fu) * (1 - fv) + (a[j + 1, i] * (1 - fu) + a[j + 1, i + 1] * fu) * fv
STRICT = dict(gain=.12, agree=.33, cell=.18, cover=.5, one=.5)  # for walls no circuit sees (free driving passes them, nobody has checked them)
def wall(job):
    tile, k, w, dist = job[:4]; vars(a_).update(STRICT if VIS is not None and not VIS.get(tile, {}).get(str(k), [0])[0] > 0 else LOOSE); a, b = np.array(w['a']), np.array(w['b']); L = math.dist(a, b); yg, top = w['z'][1], w['z'][2]; y0 = yg + min(s['g'] for s in w['s']); H = top - y0
    if L < 2.5 or H < a_.low: return None  # low strips are mostly awnings, signs and wires
    r = 12 if dist < 25 else 8 if dist < 45 else 5; r = min(r, 1000 / max(L, H)); nw, nh = max(8, round(L * r)), max(8, round(H * r)); d = (b - a) / L; n = np.array([d[1], -d[0]]); mid = (a + b) / 2
    c = XY - mid; D = np.hypot(c[:, 0], c[:, 1]); front = (c @ n) / np.maximum(D, 1); cand = np.where((D > 5) & (D < 95) & (front > .3))[0]
    gu, gy = np.meshgrid(np.arange(.5, max(1, math.ceil(L))) * L / max(1, math.ceil(L)), y0 + np.arange(.5, max(1, math.ceil(H))) * H / max(1, math.ceil(H))); G = np.stack([a[0] + d[0] * gu, a[1] + d[1] * gu, gy], -1); rate = []
    for q in cand[np.argsort(D[cand] / front[cand])][:60]:
        i = IDS[q]; m, al, X, Y = P[i]; cam, tr = EL.camera({'meta': {i: m}}, {'id': i, 'X': X, 'Y': Y}, DEM, {i: al}); sp = f'{W}/seg/{i}.png'
        C = cam.C[:2]; pu = [a + d * (L * t) + n * .4 for t in (.1, .5, .9)]; clear = np.ones(3, bool)
        for t in range(3):
            ray = LineString([C, pu[t]])
            for j in TREE.query(ray):
                if FP[j].intersection(ray).length > .6: clear[t] = False; break
        if not clear.any(): continue
        sg = np.asarray(Image.open(sp)); h, ww = sg.shape; u, v, ok = cam.project(G, ww, h); ok &= (u > 4) & (u < ww - 5) & (v > 4) & (v < h - 5)
        if ok.mean() < .15: continue
        lab = np.zeros(u.shape, int); lab[ok] = sg[v[ok].astype(int), u[ok].astype(int)]; good = np.isin(lab, HOUSE); vis = clear[np.clip((gu / L * 3).astype(int), 0, 2)]; good &= vis
        dv = np.stack([G[..., 0] - C[0], G[..., 1] - C[1], G[..., 2] - cam.C[2]], -1); dd = np.linalg.norm(dv, axis=-1); cs = np.abs(dv[..., :2] @ n) / dd; full = max(m['width'], m['height']); full = min(full, 3200) if os.path.exists(f'{W}/photo/{i}.jpg') else 1024
        f = full / (2 * math.pi) if cam.type in ('spherical', 'equirectangular') else full * cam.cp[0]; res = f / dd * cs; s = (good & (cs > .3) & (res > .42 * r)) * np.minimum(1, res / (r * .8)) * np.clip((cs - .22) / .5, 0, 1) ** 1.3 * tr; rate.append((s, i, cam))
    if not rate: return None
    rate.sort(key=lambda t: -t[0].mean() * (.3 if old(t[1]) else 1)); rate = rate[:10]
    for q, (s, i, cam) in enumerate(rate):  # washed out, against the sun or dark: another photo is better
        t = small(i)
        if t is None: rate[q] = (s * 0, i, cam); continue
        u, v, ok = cam.project(G, t.shape[1], t.shape[0]); m = ok & (s > 0)
        if m.sum() < 4: rate[q] = (s * 0, i, cam); continue
        x = t[np.clip(v[m], 0, t.shape[0] - 1).astype(int), np.clip(u[m], 0, t.shape[1] - 1).astype(int)]; lo, md, hi = np.percentile(x[:, 0], 50), np.median(x[:, 1]), np.percentile(x[:, 2], 80)
        rate[q] = (s * np.clip((.86 - lo / max(md, .02)) / .4, .08, 1) * np.clip((md - .05) / .15, .08, 1) * np.clip((1.02 - hi) / .12, .1, 1), i, cam)
    # ---- a photo counts where another one, taken from elsewhere, shows the same thing there
    rate = [q for q in rate if (q[0] > 0).mean() > .12]; SH = {i: straight(i, cam, s, a, d, L, top, H) for s, i, cam in rate}; F = [flat(i, cam, s, a, d, L, top, H, SH[i]) for s, i, cam in rate]; FL = {q[1]: f for q, f in zip(rate, F)}; new = []
    now = {i for _, i, _ in rate if not old(i)}  # buildings get replaced and refaced: where recent photos see the wall, an old one needs one of them to agree
    for q, (s, i, cam) in enumerate(rate):
        loc = np.full(F[q][0].shape, -1.0); peak = -1
        for t, (_, i2, c2) in enumerate(rate):
            if t == q or (now and old(i) and i2 not in now) or np.hypot(*(cam.C[:2] - c2.C[:2])) < 4: continue
            c, m, o, _ = agree(F[q], F[t])
            if m is not None: peak = max(peak, c); loc = np.maximum(loc, np.where(o, m, -1))
        if peak < a_.agree: continue
        ok = np.asarray(Image.fromarray((loc > a_.cell).astype(np.float32)).resize((gu.shape[1], gu.shape[0]), Image.BOX))[::-1] > .5; new.append((s * ok * min(1, peak / .6), i, cam))
    rate = new
    if not rate: return None
    rate = [(s * (.3 if now and old(i) else 1), i, cam) for s, i, cam in rate]; have = np.zeros(gu.shape); use = []
    for _ in range(4):  # the photo that adds most
        gain = [np.maximum(s - have * 1.0, 0).mean() * (1 if not use else .8) for s, _, _ in rate]; q = int(np.argmax(gain))
        if gain[q] < (a_.gain if not use else a_.gain * .42): break
        s, i, cam = rate.pop(q); pic = picture(i)
        if pic is None:
            if not rate: break
            continue
        uu, yy = np.meshgrid((np.arange(nw) + .5) / nw * L, top - (np.arange(nh) + .5) / nh * H); ax, bx, _ = SH[i]; ou = oy = 0.0
        if use:  # laid over the first photo as well as they match
            c, _, _, sh = agree(FL[use[0][0]], FL[i])
            if c > .3: oy, ou = sh[0] / RC, -sh[1] / RC
        U2, Y2 = uu + ou, yy + oy; U2, Y2 = U2 + bx * (Y2 - top + H / 2), Y2 + ax * (U2 - L / 2); Q = np.stack([a[0] + d[0] * U2, a[1] + d[1] * U2, Y2], -1); im, sg = pic; hh, ww = im.shape[:2]; u, v, ok = cam.project(Q, ww, hh); ok &= (u > 2) & (u < ww - 3) & (v > 2) & (v < hh - 3)
        sh, sw = sg.shape; lab = sg[np.clip(v * sh / hh, 0, sh - 1).astype(int), np.clip(u * sw / ww, 0, sw - 1).astype(int)]; good = ok & np.isin(lab, HOUSE) & ~near_sign(i)[np.clip(v * sh / hh, 0, sh - 1).astype(int), np.clip(u * sw / ww, 0, sw - 1).astype(int)]; good = nd.binary_erosion(good, iterations=max(1, round(r * .3)), border_value=1) & ok
        x = lin(sample(im.astype(np.float32) / 255, u, v)) * white(i); lum = x @ [.2126, .7152, .0722]
        if good.sum() < 60: 
            if not rate: break
            continue
        md = np.median(lum[good])
        if md < .02 or (lum[good] > .93).mean() > .35:
            if not rate: break
            continue
        fine = np.asarray(Image.fromarray((s > 0).astype(np.uint8)).resize((nw, nh), Image.NEAREST)) > 0; good &= fine[::-1]; use.append((i, x, good, s)); have = np.maximum(have, s)
        if not rate: break
    if not use: return None
    tgt = lin(np.array([int(w['s'][0]['c'][j:j + 2], 16) / 255 for j in (0, 2, 4)])) @ [.2126, .7152, .0722]; out = np.zeros((nh, nw, 3)); cov = np.zeros((nh, nw), bool); first = None; ids = []; part = []
    for i, x, good, s in use:
        new = good & ~cov
        if new.sum() < 40: continue
        if first is None: md = np.median((x @ [.2126, .7152, .0722])[good]); g = np.full(3, np.clip(np.clip(.6 * tgt + .4 * .27, .12, .5) * .85 / md, .35, 4)); first = 1
        else:
            both = good & cov; g = np.clip(np.median(out[both], 0) / np.maximum(np.median(x[both], 0), 1e-3), .25, 5) if both.sum() > 150 else np.clip(np.median(out[cov], 0).mean() / np.maximum(np.median(x[new], 0).mean(), 1e-3), .25, 5) * np.ones(3)
        t = np.clip(nd.distance_transform_edt(new | ~good) / max(2, r * .5), 0, 1)[..., None] if cov.any() else 1.0
        part.append(new.sum()); out[new] = (x * g)[new]; edge = cov & good; ds = nd.distance_transform_edt(cov); f = np.clip(1 - ds / max(2, r * .6), 0, 1)[..., None] * .5 * edge[..., None]; out = out * (1 - f) + x * g * f; cov |= new; ids.append(i)
    cover = float(cov.mean())
    if cover < a_.cover or max(part) < a_.one * cov.sum(): return None  # too little seen, or a patchwork
    # ---- holes: the same bay on another storey, then along the storey
    s0 = max(w['s'], key=lambda s: s['u'][1] - s['u'][0]); fh = (s0['t'] - yg - s0['g']) / max(1, s0['n'] - 1) if s0['n'] > 1 else 3.2; fh = fh if 2.4 < fh < 5.5 else 3.2; gy_ = out.mean(-1); real = cov.copy()
    def period(ax, lo, hi):  # the shift at which the front repeats best
        best = (9, None)
        for sft in range(max(3, round(lo * r)), round(hi * r) + 1):
            if sft >= (nh if ax == 0 else nw) * .7: break
            A, B, m = (gy_[sft:], gy_[:-sft], real[sft:] & real[:-sft]) if ax == 0 else (gy_[:, sft:], gy_[:, :-sft], real[:, sft:] & real[:, :-sft])
            if m.sum() < 200: continue
            p, q_ = A[m], B[m]; e = 1 - ((p - p.mean()) * (q_ - q_.mean())).mean() / (p.std() * q_.std() + 1e-6)
            if e < best[0]: best = (e, sft)
        return best[1] if best[0] < .85 else None
    pv = period(0, fh * .85, fh * 1.15) or round(fh * r); ph = period(1, 2.2, 6.5) or round(3.3 * r)
    cr, cc = np.arange(nh) // pv, np.arange(nw) // ph; ci = cr[:, None] * (cc[-1] + 1) + cc[None]; cf = nd.mean(cov, ci, np.arange(ci.max() + 1)); full = (cf > .93)[ci]  # a bay with a hole goes as a whole: no ragged patches
    if full.mean() > .2: cov &= full
    for ax, per in ((0, pv), (1, ph), (0, pv), (1, ph)):
        for m in range(1, 14):
            if cov.all(): break
            for sg_ in (1, -1):
                sft = sg_ * m * per; n_ = nh if ax == 0 else nw
                if abs(sft) >= n_: continue
                src = np.zeros_like(cov); val = np.zeros_like(out)
                if ax == 0: (src.__setitem__(slice(sft, None), cov[:-sft]), val.__setitem__(slice(sft, None), out[:-sft])) if sft > 0 else (src.__setitem__(slice(None, sft), cov[-sft:]), val.__setitem__(slice(None, sft), out[-sft:]))
                else: (src.__setitem__((slice(None), slice(sft, None)), cov[:, :-sft]), val.__setitem__((slice(None), slice(sft, None)), out[:, :-sft])) if sft > 0 else (src.__setitem__((slice(None), slice(None, sft)), cov[:, -sft:]), val.__setitem__((slice(None), slice(None, sft)), out[:, -sft:]))
                t = src & ~cov; out[t] = val[t]; cov |= t
    if not cov.all():
        ix = nd.distance_transform_edt(~cov, return_distances=False, return_indices=True); out[~cov] = out[tuple(ix)][~cov]
    sq = squareness(out @ [.2126, .7152, .0722], np.ones((nh, nw), bool))[2]
    if sq < a_.square: return None  # a front is lines across and lines up: what is not is trees, wires, another building's side
    return tile, k, (srgb(np.clip(out, 0, 1)) * 255 + .5).astype(np.uint8), round(cover, 2), ids, [round(y0, 2), round(top, 2)], round(float(sq), 3)

RC = 4  # px per metre for comparing photos
_th = collections.OrderedDict()
def grey(i):
    if i not in _th:
        p = next(q for q in (f'{W}/thumb/{i}.jpg', f'{W}/photo/{i}.jpg') if os.path.exists(q)); im = Image.open(p); im.draft('L', (1600, 1600)); im = im.convert('L'); im.thumbnail((1600, 1600), Image.BILINEAR); _th[i] = np.asarray(im, np.float32)[..., None] / 255
        while len(_th) > 40: _th.popitem(last=False)
    return _th[i]
def squareness(g, ok):  # slope of the lines across (dy/du) and of the uprights (du/dy), and how much of the edges they hold
    g = np.log(np.maximum(g, 0) + .03); g = nd.gaussian_filter(g, 1.0); gu, gy = nd.sobel(g, 1), -nd.sobel(g, 0); m = np.hypot(gu, gy) * nd.binary_erosion(ok, iterations=3, border_value=0); m = np.minimum(m, np.percentile(m[m > 0], 95) if (m > 0).any() else 1); res = []
    al = 0.0; tot = m.sum() + 1e-9
    for p, q in ((gu, gy), (gy, gu)):
        k = np.abs(p) < .4 * np.abs(q); h = np.histogram((-p[k] / q[k]), 80, (-.4, .4), weights=m[k])[0] if k.any() else np.zeros(80); h = nd.gaussian_filter1d(h.astype(float), 1.5); j = int(np.argmax(h)); near = h[max(0, j - 5):j + 6].sum(); res.append((j + .5) / 100 - .4 if near > .3 * h.sum() and h.sum() > .12 * tot else 0.0); al += h[35:45].sum()
    return res[0], res[1], al / tot
def straight(i, cam, s, a, d, L, top, H):  # a wall stands upright and its storeys are level: what the photo's pose gets wrong of that is taken out
    r = min(9.0, 420 / max(L, H)); nw, nh = max(8, round(L * r)), max(8, round(H * r)); uu, yy = np.meshgrid((np.arange(nw) + .5) / nw * L, top - (np.arange(nh) + .5) / nh * H); t = grey(i); u, v, ok = cam.project(np.stack([a[0] + d[0] * uu, a[1] + d[1] * uu, yy], -1), t.shape[1], t.shape[0]); ok &= (u > 1) & (u < t.shape[1] - 2) & (v > 1) & (v < t.shape[0] - 2)
    ok &= np.asarray(Image.fromarray((s[::-1] > 0).astype(np.uint8)).resize((nw, nh), Image.NEAREST)) > 0
    if ok.sum() < 200: return 0.0, 0.0, 0.0
    ax, bx, q = squareness(sample(t, u, v)[..., 0], ok); return float(np.clip(ax, -.3, .3)), float(np.clip(bx, -.2, .2)), q
def flat(i, cam, s, a, d, L, top, H, sh=(0, 0, 0)):  # the wall as this photo shows it, small, large-scale light removed; and where it shows it
    nw, nh = max(6, round(L * RC)), max(6, round(H * RC)); uu, yy = np.meshgrid((np.arange(nw) + .5) / nw * L, top - (np.arange(nh) + .5) / nh * H); t = grey(i); uu, yy = uu + sh[1] * (yy - top + H / 2), yy + sh[0] * (uu - L / 2)
    u, v, ok = cam.project(np.stack([a[0] + d[0] * uu, a[1] + d[1] * uu, yy], -1), t.shape[1], t.shape[0]); ok &= (u > 1) & (u < t.shape[1] - 2) & (v > 1) & (v < t.shape[0] - 2)
    ok &= np.asarray(Image.fromarray((s[::-1] > 0).astype(np.uint8)).resize((nw, nh), Image.NEAREST)) > 0; g = np.log(sample(t, u, v)[..., 0] + .04); w = ok.astype(float); k = 1.5 * RC
    return (g - nd.gaussian_filter(g * w, k) / np.maximum(nd.gaussian_filter(w, k), 1e-3)) * w, ok
SINCE = 1546300800000  # 2019
def old(i): return P[i][0]['captured_at'] < SINCE
def agree(A, B):  # how well two flattened photos match, cell by cell, at the best small shift: what is not on the wall's plane does not
    (x, p), (y, q) = A, B; best = (-1, None, None, (0, 0)); m = round(a_.shift * RC)
    for dy in range(-m, m + 1, 2):
        for dx in range(-m, m + 1, 2):
            y_, q_ = np.roll(y, (dy, dx), (0, 1)), np.roll(q, (dy, dx), (0, 1)); o = p & q_
            if o.sum() < .3 * p.sum() or o.sum() < 60: continue
            c = (x[o] * y_[o]).sum() / math.sqrt((x[o] ** 2).sum() * (y_[o] ** 2).sum() + 1e-9)
            if c > best[0]: best = (c, y_, o, (dy, dx))
    if best[1] is None: return -1, None, None, (0, 0)
    c, y_, o, sh = best; k = 1.6 * RC; f = lambda z: nd.gaussian_filter(z * o, k); return c, f(x * y_) / np.sqrt(f(x * x) * f(y_ * y_) + 1e-6), nd.gaussian_filter(o.astype(float), k) > .4, sh

def pack(items, N):  # shelves, tall first; 2 px of the picture's own edge around each
    pages, res = [], {}; items = sorted(items, key=lambda t: -t[1].shape[0]); X = Y = Hs = N + 1; pg = None
    for k, im in items:
        h, w = im.shape[0] + 4, im.shape[1] + 4
        if X + w > N: X, Y = 0, Y + Hs; Hs = h
        if pg is None or Y + h > N: pg = np.full((N, N, 3), 120, np.uint8); pages.append(pg); X = Y = 0; Hs = h
        pg[Y:Y + h, X:X + w] = np.pad(im, ((2, 2), (2, 2), (0, 0)), 'edge'); res[k] = [len(pages) - 1] + [round(t / N, 5) for t in (X + 2, N - (Y + h - 2), X + w - 2, N - (Y + 2))]; X += w
    return pages, res, (Y + Hs if pages else 0)

a_ = ap.parse_args(); W = os.path.expanduser(a_.work); LOOSE = {k: getattr(a_, k) for k in STRICT}; VIS = json.load(open(a_.vis)) if a_.vis else None
if __name__ == '__main__':
    from pyproj import Transformer
    tf = Transformer.from_crs(4326, 3826, always_xy=True); ex = set(json.load(open(a_.exclude))) if a_.exclude else set(); P = {}
    for p in (0, 1, 2):
        J = json.load(open(f'{W}/pick_p{p}.json')); al = json.load(open(f'{W}/align_p{p}.json'))
        for i, q in al.items():
            if i in P or i in ex or q['s'] < .6 or q['n'] < 8 or not (os.path.exists(f'{W}/photo/{i}.jpg') or os.path.exists(f'{W}/thumb/{i}.jpg')): continue
            m = J['meta'][i]; e, n = tf.transform(*(m.get('computed_geometry') or m['geometry'])['coordinates']); P[i] = (m, q, e - 299000, n - 2766400)
    IDS = list(P); XY = np.array([P[i][2:] for i in IDS]); DEM = EL.DEM(); FP = [Polygon(r).buffer(0) for r in json.load(open(a_.world))]; TREE = STRtree(FP); T = []
    for f in a_.tracks: d = json.load(open(f)); T += [(c[0] + d['sx'] / 2, d['sz'] / 2 - c[1]) for c in d['c'][::3]]
    from scipy.spatial import cKDTree; KT = cKDTree(np.array(T)); jobs = []; todo = set(a_.tiles.split(',')) if a_.tiles else None;  os.makedirs(a_.out, exist_ok=True)
    for f in sorted(glob.glob(f'{a_.walls}/*.walls.json')):
        t = os.path.basename(f)[:-11]
        if todo and t not in todo: continue
        for k, w in enumerate(json.load(open(f))['walls']):
            if w['s']: jobs.append((t, k, w, float(KT.query([(w['a'][0] + w['b'][0]) / 2, (w['a'][1] + w['b'][1]) / 2])[0])))
    print('photos', len(IDS), 'walls', len(jobs), flush=True); R = collections.defaultdict(list); jobs.sort(key=lambda j: (round(j[2]['a'][0] / 60), round(j[2]['a'][1] / 60)))
    with mp.get_context('fork').Pool(a_.jobs) as pool:
        for r in pool.imap_unordered(wall, jobs, 6):
            if r: R[r[0]].append(r[1:])
    for t in {j[0] for j in jobs} - set(R): json.dump(dict(pages=0, walls={}, photos=[]), open(f'{a_.out}/{t}.photo.json', 'w'))  # the game asks for every tile's
    for t, L in sorted(R.items()):
        pages, res, last = pack([(k, im) for k, im, *_ in L], a_.page); info = {k: (c, ids, y, q) for k, _, c, ids, y, q in L}
        for n, pg in enumerate(pages): Image.fromarray(pg).save(f'{a_.out}/{t}.p{n}.jpg', quality=95, subsampling=0)
        json.dump(dict(pages=len(pages), walls={str(k): res[k] + info[k][2] for k in sorted(res)}, square={str(k): info[k][3] for k in sorted(res)}, photos=sorted({i for v in info.values() for i in v[1]})), open(f'{a_.out}/{t}.photo.json', 'w'), separators=(',', ':'))
        print(t, 'walls', len(L), 'pages', len(pages), 'last page filled to', round(last / a_.page, 2), 'cover', round(float(np.mean([v[0] for v in info.values()])), 2), flush=True)
