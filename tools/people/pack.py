"""npz of bake.py + the avatars' colour maps -> models/people/people.bin (int16 positions, int8 normals, uint16 uv), people.json, <avatar>.webp"""
import numpy as np, json, glob, os, sys
from PIL import Image
P, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); B = b''; J = []
Q = 1 / 16000 # metres per int16 step: ±2.05 m
CELL = {'body': (0, 0, 512, 512), 'head': (512, 0, 256, 256), 'opacity': (768, 0, 256, 256)}
for f in sorted(glob.glob(P + '/npz/*.npz')):
    z = np.load(f, allow_pickle=True); n = os.path.basename(f)[:-4]; atlas = Image.new('RGBA', (1024, 512)); uv = z['uv'] % 1.0; uv = np.where((uv == 0) & (z['uv'] >= 1), 1, uv); out = np.zeros_like(uv)
    for i, m in enumerate(z['mats']):
        k = next(c for c in CELL if c in str(m)); x, y, w, h = CELL[k]; t = [q for q in glob.glob(f'{P}/raw/{n}/*{k}*color*') if q.lower().endswith('.tga')][0]; im = Image.open(t).convert('RGBA').resize((w, h), Image.LANCZOS)
        if k != 'opacity': im.putalpha(255)
        atlas.paste(im, (x, y)); s = z['mi'] == i; out[s] = np.c_[(x + 1 + uv[s, 0] * (w - 2)) / 1024, (y + 1 + (1 - uv[s, 1]) * (h - 2)) / 512]
    atlas.save(f'{OUT}/{n}.webp', quality=80, alpha_quality=80, exact=True)
    cn = z['cn'][0].round(1); key = np.c_[z['lv'], (out * 4096).round(), cn]; _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); lv = z['lv'][first]
    co, nn = z['co'][:, lv], z['cn'][:, first]; c0 = co[:16].mean((0, 1)); co = co - [c0[0], c0[1], 0]; sg = float(z['sgn'])
    if int(z['ax']) == 1: co, nn = [np.stack([v[..., 0] * sg, v[..., 2], v[..., 1] * sg], -1) for v in (co, nn)] # the stance foot moves back (+y)
    else: co, nn = [np.stack([-v[..., 1] * sg, v[..., 2], v[..., 0] * sg], -1) for v in (co, nn)]
    for v in (co, nn): v[..., 0] *= -1; v[..., 2] *= -1 # face +z
    co[..., 1] -= co[..., 1].min(1, keepdims=True); nv = len(lv); parts = [(co / Q).round().clip(-32767, 32767).astype('<i2').tobytes(), (nn * 127).round().astype('i1').tobytes(), (out[first] * 65535).round().astype('<u2').tobytes(), inv.astype('<u2').tobytes()]; off = []
    for b in parts: B += b'\0' * (-len(B) % 4); off.append(len(B)); B += b
    J.append({'name': n, 'nv': nv, 'ni': len(inv), 'pos': off[0], 'nor': off[1], 'uv': off[2], 'idx': off[3], 'speed': round(float(z['speed']), 3), 'cycle': round(float(z['cycle']), 3)}); print(J[-1])
open(OUT + '/people.bin', 'wb').write(B); json.dump({'source': 'Microsoft Rocketbox Avatar Library, MIT licence', 'q': Q, 'walk': 16, 'frames': 19, 'people': J}, open(OUT + '/people.json', 'w'), separators=(',', ':'))
print(len(B) // 1024, 'KB', sum(os.path.getsize(x) for x in glob.glob(OUT + '/*.webp')) // 1024, 'KB webp')
