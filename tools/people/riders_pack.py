"""riders.npz of riders.py + the avatars' colour maps -> models/riders/riders.bin, riders.json, riders.webp. Run: python3 riders_pack.py <people dir> <npz dir> <out dir>
Per vertex: 3 poses x int16 x, y, z | 3 poses x int8 normal (4 bytes) | uint16 u, v | uint8 made of, top, bare arm, shade; then uint16 indices. In the game's
frame: nose +x, y up, z right. falls.npz of riders_fall.py -> fall.bin, fall.json, only fetched for an accident: the same vertices in the rest pose
(int16 x, y, z | int8 normal, 4 bytes | 4 bones | 4 weights), then per avatar the heads of the 28 bones (int16) and per fall KEYS x 28 turns
(int16 x, y, z, w) and KEYS x the pelvis (int16 x, z). One picture for all: the bodies 512 x 512, the heads 256 x 340."""
import numpy as np, json, glob, os, sys
from PIL import Image
P, SRC, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); Z = np.load(SRC + '/riders.npz', allow_pickle=True); Q = 1 / 16000; W, H = 2048, 1024
keys = sorted({k.rsplit('/', 1)[0] for k in Z.files}, key=lambda k: (['near', 'mid', 'far'].index(k.split('/')[0]), Z.files.index(k + '/co'))); G = lambda k, n: Z[f'{k}/{n}']
names = [k.split('/')[1] for k in keys if k.startswith('near')]; atlas = Image.new('RGB', (W, H), (128, 128, 128)); cell, img = {}, {}
for i, n in enumerate(names):
    cell[n] = {'body': (i % 3 * 512, i // 3 * 512, 512, 512), 'head': (1536 + i % 2 * 256, i // 2 * 341, 256, 341)}
    for k, c in cell[n].items(): im = Image.open([q for q in glob.glob(f'{P}/raw/{n}/*{k}*color*') if q.lower().endswith('.tga')][0]).convert('RGB'); img[n, k] = np.asarray(im.resize((512, 512), Image.LANCZOS), float); atlas.paste(im.resize(c[2:], Image.LANCZOS), c[:2])
atlas.save(OUT + '/riders.webp', quality=74, method=6)


def normals(co, T, grp): # smooth over the welded points of one group
    k = np.c_[np.round(co[0] * 4000).astype(int), grp]; _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel(); o = []
    for c in co: f = np.cross(c[T[:, 1]] - c[T[:, 0]], c[T[:, 2]] - c[T[:, 0]]); n = np.zeros((inv.max() + 1, 3)); [np.add.at(n, inv[T[:, j]], f) for j in range(3)]; n = n[inv]; o.append(n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9))
    return np.array(o)


def shade(co, nn, T): # how open a vertex lies: rays against the body itself, a cheap brute force
    v0, e1, e2 = co[T[:, 0]], co[T[:, 1]] - co[T[:, 0]], co[T[:, 2]] - co[T[:, 0]]; rng = np.random.default_rng(1); D = rng.normal(size=(40, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; out = np.zeros(len(co)); wt = np.zeros(len(co))
    for d in D:
        c = nn @ d; ix = np.nonzero(c > .08)[0]; o = co[ix] + nn[ix] * .012; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12; t0 = o[:, None] - v0[None, ok]; iv = 1 / det[ok]; u = (t0 * p[ok]).sum(2) * iv; q = np.cross(t0, e1[None, ok]); v = (q @ d) * iv; t = (q * e2[None, ok]).sum(2) * iv
        hit = ((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < .35)).any(1); out[ix] += c[ix] * hit; wt[ix] += c[ix]
    return 1 - .75 * out / np.maximum(wt, 1e-6)


B = b''; FB = b''; FJ = {'q': Q, 'riders': []}; J = {'source': 'Microsoft Rocketbox Avatar Library, MIT licence', 'q': Q, 'poses': ['ride', 'stand', 'pillion'], 'riders': []}
for k in keys:
    lod, n = k.split('/'); co, T, uv, mi, sol, part, rz, hem = [G(k, q) for q in ('co', 'tri', 'uv', 'mi', 'solid', 'part', 'restz', 'hem')]; hem = float(hem); mats = [str(m) for m in G(k, 'mats')]; nv = co.shape[1]
    grp = np.zeros(nv, int); np.maximum.at(grp, T[:, 0], sol); np.maximum.at(grp, T[:, 1], sol); np.maximum.at(grp, T[:, 2], sol); nn = normals(co, T, grp); ao = shade(co[0], nn[0], T)
    uv = uv % 1.0; at = np.zeros_like(uv); lv = T.ravel(); mic = np.repeat(mi, 3); solc = np.repeat(sol, 3); rgb = np.zeros((len(lv), 3))
    for i, m in enumerate(mats):
        if m not in ('body', 'head'): continue
        x, y, w, h = cell[n][m]; s = mic == i; at[s] = np.c_[(x + 1 + uv[s, 0] * (w - 2)) / W, (y + 1 + (1 - uv[s, 1]) * (h - 2)) / H]; im = img[n, m]; rgb[s] = im[((1 - uv[s, 1]) * 511).astype(int), (uv[s, 0] * 511).astype(int)]
    body = mic == mats.index('body'); chroma = rgb / (rgb.sum(1, keepdims=True) + 1); sk = np.median(chroma[body & (part[lv] == 2)], 0); lumsk = np.median(rgb[body & (part[lv] == 2)].mean(1)); skin = (np.linalg.norm(chroma - sk, axis=1) < .035) & (rgb.mean(1) > lumsk * .55)
    # a triangle is one or the other: skin when most of its corners are
    tri = lambda m: np.repeat(m.reshape(-1, 3).sum(1) >= 2, 3); up = body & (rz[lv] > hem) & np.isin(part[lv], (0, 1, 4)) & (solc == 0); top = tri(up & ~skin) & body
    # the hem runs through triangles with one corner above it: the picture at their middle says which garment they are
    one = np.repeat((up & ~skin).reshape(-1, 3).sum(1) == 1, 3) & body; mu = np.repeat(uv[one].reshape(-1, 3, 2).mean(1), 3, 0); im = img[n, 'body']; mc = im[((1 - mu[:, 1]) * 511).astype(int), (mu[:, 0] * 511).astype(int)].astype(float); leg = body & ~up & ~skin & np.isin(part[lv], (0, 4)); near = lambda s: np.linalg.norm(mc - np.median(rgb[s], 0), axis=1); top[np.nonzero(one)[0][near(top) < near(leg)]] = True
    arm = tri(body & skin & (part[lv] == 1)); lum = rgb[top].mean() / 255
    K = np.c_[solc * 40, top * 255, arm * 255, np.round(ao[lv] * 255)].astype(int); key = np.c_[lv, np.round(at * 8192), K[:, :3]].astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); v = lv[first]
    f = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1); p = np.round(f(co[:, v]) / Q).astype('<i2').transpose(1, 0, 2); q = np.round(f(nn[:, v]) * 127).astype('i1').transpose(1, 0, 2); q = np.concatenate([q, np.zeros((*q.shape[:2], 1), 'i1')], 2)
    ps = [p[:, i].tobytes() for i in range(3)] + [q[:, i].tobytes() for i in range(3)] + [np.round(at[first] * 65535).astype('<u2').tobytes(), K[first].astype('u1').tobytes(), inv.astype('<u2').tobytes()]; off = []
    for b in ps: B += b'\0' * (-len(B) % 4); off.append(len(B)); B += b
    rs = np.round(f(G(k, 'rest')[v]) / Q); rn = np.round(f(normals([G(k, 'rest')], T, grp)[0][v]) * 127); bw = np.floor(G(k, 'bw')[v] * 255 + .5).astype(int); bw[:, 0] += 255 - bw.sum(1)
    FJ['riders'].append(len(FB)); FB += rs.astype('<i2').tobytes() + b'\0' * (len(v) * 6 % 4) + np.c_[rn, 0 * rn[:, 0]].astype('i1').tobytes() + G(k, 'bi')[v].astype('u1').tobytes() + bw.astype('u1').tobytes()
    J['riders'].append({'lod': lod, 'name': n, 'nv': len(v), 'ni': len(inv), 'pos': off[:3], 'nor': off[3:6], 'uv': off[6], 'k': off[7], 'idx': off[8], 'lum': round(float(lum), 3), 'mask': int(G(k, 'mask')), 'girl': int('Female' in n)}); print(J['riders'][-1], 'top', top.mean().round(2), 'arm', arm.mean().round(2))
if os.path.exists(SRC + '/falls.npz'):
    F = np.load(SRC + '/falls.npz'); f = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1); falls = list(dict.fromkeys(k.split('/')[0] for k in F.files)); FJ.update(falls=falls, keys=len(F[f'{falls[0]}/{names[0]}/P']), av=[])
    for n in names:
        FJ['av'].append(len(FB)); FB += np.round(f(G('near/' + n, 'heads')) / Q).astype('<i2').tobytes()
        for a in falls: t = F[f'{a}/{n}/T']; FB += np.round(np.concatenate([f(t[..., 1:]), t[..., :1]], -1) * 32767).astype('<i2').tobytes() + np.round(f(F[f'{a}/{n}/P'])[:, (0, 2)] / Q).astype('<i2').tobytes()
    open(OUT + '/fall.bin', 'wb').write(FB); json.dump(FJ, open(OUT + '/fall.json', 'w'), separators=(',', ':'))
open(OUT + '/riders.bin', 'wb').write(B); json.dump(J, open(OUT + '/riders.json', 'w'), separators=(',', ':')); print({f: os.path.getsize(f'{OUT}/{f}') // 1024 for f in sorted(os.listdir(OUT))}, 'KB')
