#!/usr/bin/env python3
"""How alike are the game's streets and photos of the same streets?

  python3 likeness.py DIR TAG      DIR from match_pairs.py; DIR/TAG/<id>.png are the game views (street_shots.py --clean)

Three parts per view, each scaled so that 0 = a photo of some other street, 100 = another photo of the same spot (taken on
another day): layout (IoU of sky, buildings, trees, ground; Mask2Former, Mapillary Vistas), look (DINOv2 patch features at
the same place in the picture, sky left out), colour (CIELAB of buildings, trees, road; listed as measured, outside the total: photos of one spot differ as much as photos of two). Cars, people and the lowest fifth
(the dashcam's bonnet) are left out. Night photos are skipped. Writes DIR/score_TAG.json. Features are cached in DIR/cache.
How sure the score is, and the two measures that now stand beside it (place, realness): tools/streetview/ruler/README.md.
"""
import hashlib, json, os, sys
import numpy as np, torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModel, Mask2FormerForUniversalSegmentation
D, TAG = sys.argv[1], sys.argv[2]; dev = 'mps' if torch.backends.mps.is_available() else 'cuda' if torch.cuda.is_available() else 'cpu'
SEG, DINO = 'facebook/mask2former-swin-large-mapillary-vistas-semantic', 'facebook/dinov2-base'
G = {1: ('Sky',), 2: ('Building', 'Wall', 'Bridge', 'Billboard', 'Banner', 'Traffic Sign (Back)', 'Store'), 3: ('Vegetation', 'Terrain'), 4: ('Road', 'Lane Marking - General', 'Lane Marking - Crosswalk', 'Crosswalk - Plain', 'Bike Lane', 'Service Lane', 'Sidewalk', 'Curb', 'Curb Cut', 'Parking', 'Pedestrian Area')}
_m = {}
def models():
    if not _m:
        _m['p'] = AutoImageProcessor.from_pretrained(SEG); _m['s'] = Mask2FormerForUniversalSegmentation.from_pretrained(SEG).to(dev).eval(); _m['d'] = AutoModel.from_pretrained(DINO).to(dev).eval()
        lut = np.zeros(200, np.uint8)
        for i, n in _m['s'].config.id2label.items():
            for g, L in G.items():
                if n in L: lut[int(i)] = g
        _m['lut'] = lut
    return _m
PH, PW = 18, 32
def lab(im):
    a = np.asarray(im, np.float32) / 255; a = np.where(a > .04045, ((a + .055) / 1.055) ** 2.4, a / 12.92); x = a @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / [.9505, 1, 1.089]
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
@torch.no_grad()
def feat(path):
    os.makedirs(D + '/cache', exist_ok=True); c = f'{D}/cache/{hashlib.md5(open(path, "rb").read()).hexdigest()}.npz'
    if os.path.exists(c): z = np.load(c); return dict(z)
    M = models(); im = Image.open(path).convert('RGB').resize((1024, 576), Image.LANCZOS)
    seg = M['p'].post_process_semantic_segmentation(M['s'](**M['p'](images=im, return_tensors='pt').to(dev)), target_sizes=[(576, 1024)])[0].cpu().numpy(); seg = M['lut'][seg]
    x = torch.from_numpy(np.asarray(im.resize((PW * 14, PH * 14), Image.LANCZOS)).copy()).permute(2, 0, 1)[None].float().to(dev) / 255; x = (x - torch.tensor([.485, .456, .406], device=dev)[:, None, None]) / torch.tensor([.229, .224, .225], device=dev)[:, None, None]
    t = M['d'](pixel_values=x).last_hidden_state[0, 1:].cpu().numpy().reshape(PH, PW, -1); t /= np.linalg.norm(t, axis=-1, keepdims=True); L = lab(im); v = np.zeros((576, 1024), bool); v[:460] = True
    col = np.array([np.median(L[(seg == g) & v], 0) if ((seg == g) & v).sum() > 3000 else [np.nan] * 3 for g in (2, 3, 4)]); r = dict(seg=seg[::4, ::4], t=t.astype(np.float16), col=col, lum=np.array(L[..., 0].mean())); np.savez_compressed(c, **r); return r
def compare(a, b):
    A, B = a['seg'][:115], b['seg'][:115]; ok = (A > 0) & (B > 0); iou = []
    for g in (1, 2, 3, 4):
        u = (((A == g) | (B == g)) & ok).sum()
        if u > 300: iou.append(((A == g) & (B == g) & ok).sum() / u)
    S = lambda s: np.stack([s[int(i * 8):int(i * 8) + 8, j * 8:j * 8 + 8].reshape(-1) for i in range(PH) for j in range(PW)]).reshape(PH, PW, -1)
    sa, sb = S(a['seg']), S(b['seg']); use = ((sa > 0).mean(-1) > .6) & ((sb > 0).mean(-1) > .6) & ~(((sa == 1).mean(-1) > .8) & ((sb == 1).mean(-1) > .8)); use[14:] = False
    ta, tb = a['t'].astype(np.float32), b['t'].astype(np.float32); best = np.full((PH, PW), -1.)
    for dy in (-1, 0, 1): # the best match within one patch: a small error of the pose is not a difference of the street
        for dx in (-1, 0, 1): best = np.maximum(best, (ta * np.roll(tb, (dy, dx), (0, 1))).sum(-1))
    d = np.sqrt(((a['col'] - b['col']) ** 2).sum(-1)); d = d[~np.isnan(d)]
    return [np.mean(iou), best[use].mean() if use.sum() > 20 else np.nan, 1 - d.mean() / 50 if len(d) else np.nan]
if __name__ == '__main__':
    P = [q for q in json.load(open(D + '/pairs.json')) if os.path.exists(f"{D}/{TAG}/{q['id']}.png")]; F = {q['id']: feat(f"{D}/photo/{q['id']}.jpg") for q in P}; P = [q for q in P if F[q['id']]['lum'] > 32]; n = len(P)
    game = np.array([compare(F[q['id']], feat(f"{D}/{TAG}/{q['id']}.png")) for q in P])
    tw = [(q, feat(f"{D}/twin/{q['id']}.jpg")) for q in P if q['twin']]; twin = np.array([compare(F[q['id']], t) for q, t in tw if t['lum'] > 32])
    rnd = np.array([compare(F[P[i]['id']], F[P[(i + k) % n]['id']]) for i in range(n) for k in (7, 19, 31) if (i + k) % n != i])
    lo, hi, g = np.nanmean(rnd, 0), np.nanmean(twin, 0), np.nanmean(game, 0); pc = 100 * (game - lo) / (hi - lo); K = ('layout', 'look', 'colour')
    r = dict(tag=TAG, n=n, twins=len(twin), raw=dict(other_street=dict(zip(K, lo.round(3).tolist())), same_spot=dict(zip(K, hi.round(3).tolist())), game=dict(zip(K, g.round(3).tolist()))),
             percent=dict(zip(K[:2], (100 * (g - lo) / (hi - lo))[:2].round(1).tolist())), total=round(float((100 * (g - lo) / (hi - lo))[:2].mean()), 1), by_preset={p: [round(float(v), 1) for v in np.nanmean(pc[[q['preset'] == p for q in P]], 0)[:2]] for p in (0, 1, 2)}, views={q['id']: [round(float(v), 1) for v in pc[i][:2]] for i, q in enumerate(P)})
    json.dump(r, open(f'{D}/score_{TAG}.json', 'w'), indent=1); print(json.dumps({k: v for k, v in r.items() if k != 'views'}, ensure_ascii=False))
