#!/usr/bin/env python3
"""Does it look real? Surfaces of the game against the same kind of surface in street photos.

  python3 tools/streetview/ruler/real.py DIR META THUMB_DIR TAG [TAG...] [--ext=EXT]
      DIR, META, THUMB_DIR as for place.py; EXT (optional) holds kitti/ and vkitti/ from fetch_kitti.py and fetch_vkitti.py

Every picture (lowest fifth cut) is split into 92 px patches; a patch counts for sky, building, tree or ground when 80%
of it is that class (Mask2Former, Mapillary Vistas). Per class the patches of two sets of pictures are compared as
distributions: kernel distance (unbiased MMD^2, cubic kernel, x1000) of the channel means of VGG16 relu1_2, 2_2, 3_3 and
4_3 (after the sKVD of Richter et al., Enhancing Photorealism Enhancement), and the medians of lightness, colourfulness,
contrast and fine detail (CIELAB). Where the picture is does not matter here, only what its surfaces look like.
Marks: street photos against other street photos (floor), the paired photos against the street photos (two sets of real
pictures that differ in camera and processing), and with --ext Virtual KITTI 2 against the KITTI frames it copies.
The number reacts to the camera as much as to rendering, so read it as a direction, not as an absolute score.
Writes DIR/ruler/real.json; "summary" holds for each TAG the index (mean of the four depths, buildings and trees,
against the paired photos), followed by the range it takes (2.5% to 97.5%) when only a random half of the pictures of
each side is used: a rough measure of how much the number depends on which pictures were drawn.
"""
import json, os, sys, glob, hashlib, numpy as np, torch, torchvision
from PIL import Image
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
ARG = [x for x in sys.argv[1:] if not x.startswith('--ext=')]; EXT = next((x[6:] for x in sys.argv[1:] if x.startswith('--ext=')), None)
D, META, W, TAGS = ARG[0], ARG[1], ARG[2], ARG[3:]; dev = 'mps' if torch.backends.mps.is_available() else 'cuda' if torch.cuda.is_available() else 'cpu'; OUT = D + '/ruler/real.json'
CACHE = D + '/ruler/realcache'; os.makedirs(CACHE, exist_ok=True)
SEG = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'
G = {1: ('Sky',), 2: ('Building', 'Wall', 'Bridge', 'Billboard', 'Banner', 'Traffic Sign (Back)', 'Store'), 3: ('Vegetation', 'Terrain'), 4: ('Road', 'Lane Marking - General', 'Lane Marking - Crosswalk', 'Crosswalk - Plain', 'Bike Lane', 'Service Lane', 'Sidewalk', 'Curb', 'Curb Cut', 'Parking', 'Pedestrian Area')}
NAMES = {1: 'sky', 2: 'building', 3: 'tree', 4: 'ground'}; _m = {}
def models():
    if not _m:
        _m['p'] = AutoImageProcessor.from_pretrained(SEG); _m['s'] = Mask2FormerForUniversalSegmentation.from_pretrained(SEG).to(dev).eval(); lut = np.zeros(200, np.uint8)
        for i, n in _m['s'].config.id2label.items():
            for g, L in G.items():
                if n in L: lut[int(i)] = g
        _m['lut'] = lut; v = torchvision.models.vgg16(weights='IMAGENET1K_V1').features.eval().to(dev); _m['v'] = v
    return _m
LAYERS = {3: 'relu1_2', 8: 'relu2_2', 15: 'relu3_3', 22: 'relu4_3'}; PS = 92  # 1024 x 460 in patches of 92: 11 x 5
def lab(a):
    a = np.where(a > .04045, ((a + .055) / 1.055) ** 2.4, a / 12.92); x = a @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / [.9505, 1, 1.089]
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
@torch.no_grad()
def patches(path, wide=False):
    c = f'{CACHE}/{hashlib.md5((path + str(os.path.getsize(path))).encode()).hexdigest()}.npz'
    if os.path.exists(c): return dict(np.load(c))
    M = models(); im = Image.open(path).convert('RGB')
    if wide: w, h = im.size; cw = int(h * 16 / 9); im = im.crop(((w - cw) // 2, 0, (w - cw) // 2 + cw, h))  # KITTI is 3.3:1, take the middle 16:9
    im = im.resize((1024, 576), Image.LANCZOS)
    seg = M['lut'][M['p'].post_process_semantic_segmentation(M['s'](**M['p'](images=im, return_tensors='pt').to(dev)), target_sizes=[(576, 1024)])[0].cpu().numpy()][:460]
    a = np.asarray(im, np.float32)[:460] / 255; L = lab(a); x = torch.from_numpy(a.copy()).permute(2, 0, 1)[None].to(dev); x = (x - torch.tensor([.485, .456, .406], device=dev)[:, None, None]) / torch.tensor([.229, .224, .225], device=dev)[:, None, None]
    acts = {}
    for i, l in enumerate(M['v']):
        x = l(x)
        if i in LAYERS: acts[LAYERS[i]] = x[0].float().cpu().numpy()
        if i == 22: break
    lapl = np.abs(4 * L[1:-1, 1:-1, 0] - L[:-2, 1:-1, 0] - L[2:, 1:-1, 0] - L[1:-1, :-2, 0] - L[1:-1, 2:, 0]); lapl = np.pad(lapl, 1)
    cls, st, fv = [], [], {k: [] for k in acts}
    for py in range(460 // PS):
        for px in range(1024 // PS):
            s = seg[py * PS:(py + 1) * PS, px * PS:(px + 1) * PS]; g = np.bincount(s.reshape(-1), minlength=5); k = int(g.argmax())
            if k == 0 or g[k] < .8 * s.size: continue
            l = L[py * PS:(py + 1) * PS, px * PS:(px + 1) * PS]; cls.append(k)
            st.append([l[..., 0].mean(), np.hypot(l[..., 1], l[..., 2]).mean(), l[..., 0].std(), lapl[py * PS:(py + 1) * PS, px * PS:(px + 1) * PS].mean(), l[..., 1].mean(), l[..., 2].mean()])
            for name, A in acts.items():
                f = A.shape[1] / 460; fv[name].append(A[:, int(py * PS * f):int((py + 1) * PS * f), int(px * PS * f):int((px + 1) * PS * f)].mean((1, 2)))
    r = dict(cls=np.array(cls, np.uint8), st=np.array(st, np.float32).reshape(-1, 6), **{k: np.array(v, np.float32).reshape(-1, acts[k].shape[0]) for k, v in fv.items()}); np.savez_compressed(c, **r); return r
def collect(paths, wide=False):
    P = [patches(p, wide) for p in paths]; return {k: np.concatenate([p[k] for p in P]) for k in P[0]}, np.concatenate([np.full(len(p['cls']), i) for i, p in enumerate(P)])
def kid(X, Y, rng, m=1500):  # unbiased MMD^2 with the cubic kernel of KID, x1000; features divided by the photos' mean norm
    X, Y = X[rng.permutation(len(X))[:m]], Y[rng.permutation(len(Y))[:m]]; s = np.linalg.norm(Y, axis=1).mean(); X, Y = X / s, Y / s
    k = lambda a, b: (a @ b.T + 1) ** 3
    kxx, kyy, kxy = k(X, X), k(Y, Y), k(X, Y); n, q = len(X), len(Y)
    return 1000 * float((kxx.sum() - np.trace(kxx)) / (n * (n - 1)) + (kyy.sum() - np.trace(kyy)) / (q * (q - 1)) - 2 * kxy.mean())
def compare(A, B, seed=0):
    rng = np.random.default_rng(seed); out = {}
    for g, nm in NAMES.items():
        a, b = A['cls'] == g, B['cls'] == g
        if a.sum() < 150 or b.sum() < 150: continue
        o = out[nm] = dict(n=[int(a.sum()), int(b.sum())])
        for L in LAYERS.values(): o[L] = round(float(np.mean([kid(A[L][a], B[L][b], rng) for _ in range(5)])), 2)
        sa, sb = A['st'][a], B['st'][b]; o['stat'] = {k: [round(float(np.median(sa[:, i])), 2), round(float(np.median(sb[:, i])), 2)] for i, k in enumerate(('light', 'chroma', 'contrast', 'detail', 'a', 'b'))}
    return out
meta = json.load(open(META)); pairs = json.load(open(D + '/pairs.json')); rng = np.random.default_rng(11)
pool = sorted(i for i, m in meta.items() if not m['pano'] and os.path.exists(f'{W}/{i}.jpg')); pick = [pool[i] for i in rng.permutation(len(pool))[:600]]
SETS, IMG = {}, {}
def S(name, paths, wide=False):
    if paths: SETS[name], IMG[name] = collect(paths, wide); print(name, len(paths), 'images', len(SETS[name]['cls']), 'patches', flush=True)
S('taipei_a', [f'{W}/{i}.jpg' for i in pick[:300]]); S('taipei_b', [f'{W}/{i}.jpg' for i in pick[300:]]); S('pair_photos', [f"{D}/photo/{q['id']}.jpg" for q in pairs])
for t in TAGS: S('game_' + t, [p for p in (f"{D}/{t}/{q['id']}.png" for q in pairs) if os.path.exists(p)])
kr, kv = [], []
for sc, dr in (('Scene01', '0009'), ('Scene02', '0011'), ('Scene06', '0018')) if EXT else ():  # the same frame numbers on both sides
    for f in sorted(glob.glob(f'{EXT}/kitti/2011_09_26/2011_09_26_drive_{dr}_sync/image_02/data/*.png')):
        v = f'{EXT}/vkitti/{sc}/clone/frames/rgb/Camera_0/rgb_{int(os.path.basename(f)[:-4]):05d}.jpg'
        try: Image.open(v).load(); kr.append(f); kv.append(v)
        except Exception: pass
S('kitti_a', kr[0::2], True); S('kitti_b', kr[1::2], True); S('kitti', kr, True); S('vkitti', kv, True)
R = dict(pairs={}, sets={k: int(len(v['cls'])) for k, v in SETS.items()}); C = lambda a, b: R['pairs'].__setitem__(f'{a}|{b}', compare(SETS[a], SETS[b])) if a in SETS and b in SETS else None
C('taipei_b', 'taipei_a'); C('pair_photos', 'taipei_a')
for t in TAGS: C('game_' + t, 'taipei_a'); C('game_' + t, 'pair_photos')
C('kitti', 'taipei_a'); C('kitti_b', 'kitti_a'); C('vkitti', 'kitti'); C('vkitti', 'taipei_a')
def index(a, b, pick_a=None, pick_b=None, rng=None, reps=5):  # mean over the four depths, buildings and trees
    A, B = SETS[a], SETS[b]; v = []
    if pick_a is not None: ka = np.concatenate([np.where(IMG[a] == i)[0] for i in pick_a]); kb = np.concatenate([np.where(IMG[b] == i)[0] for i in pick_b]); A, B = {k: x[ka] for k, x in A.items()}, {k: x[kb] for k, x in B.items()}
    for g in (2, 3):
        x, y = A['cls'] == g, B['cls'] == g
        if x.sum() < 150 or y.sum() < 150: return None
        v += [np.mean([kid(A[L][x], B[L][y], rng) for _ in range(reps)]) for L in LAYERS.values()]
    return float(np.mean(v))
def summary(a, b, draws=200):
    if a not in SETS or b not in SETS: return None
    rng = np.random.default_rng(2); na, nb = int(IMG[a].max()) + 1, int(IMG[b].max()) + 1; bs = [index(a, b, rng.permutation(na)[:na // 2], rng.permutation(nb)[:nb // 2], rng, 1) for _ in range(draws)]; bs = [x for x in bs if x is not None]
    return [round(x) for x in (index(a, b, rng=np.random.default_rng(0)), *(np.percentile(bs, [2.5, 97.5]) if bs else (np.nan, np.nan)))]
R['summary'] = dict(floor_photos_vs_photos=summary('taipei_b', 'taipei_a'), paired_photos_vs_photos=summary('pair_photos', 'taipei_a'), virtual_kitti_vs_kitti=summary('vkitti', 'kitti'), kitti_vs_photos=summary('kitti', 'taipei_a'),
                    tags={t: dict(index=summary('game_' + t, 'pair_photos'), stat={c: v['stat'] for c, v in R['pairs'][f'game_{t}|pair_photos'].items()}) for t in TAGS if 'game_' + t in SETS})
json.dump(R, open(OUT, 'w'), indent=1); print(json.dumps(R['summary'], indent=1))
