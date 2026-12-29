"""parts.npz and clips.npz of cops_extract.py + the avatars' colour maps -> models/cops/cops.bin, cops.json, cops.webp. Run: python3 cops_pack.py <people dir> <npz dir> <out dir>
Per vertex 24 bytes, rest pose, frame of the game (x left, y up, z ahead): int16 x, y, z | uint8 what it is (0 body, 1 head, 2 cap), trunk | int8 normal, 0 | uint16 u, v | 4 bones | 4 weights;
uint16 indices; per body the joints of the 28 bones (int16) and for every still the turns of the bones (int16 x, y, z, w). cops.js works out the stills.
The uniform is repainted: dark navy, foreign flags, badges, rank and lettering gone. What it looks like comes from photographs on Wikimedia Commons (officers of Taipei, 2019 and later)."""
import numpy as np, json, glob, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from posing import *
P, SRC, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); Z = np.load(SRC + '/parts.npz'); C = np.load(SRC + '/clips.npz'); Q = 1 / 16000; W, H = 2048, 1024
BODY = ['Police_Male_01', 'Police_Male_05', 'Security_Female_01']; HD = ['Business_Male_02', 'Male_Adult_10', 'Male_Adult_09', 'Business_Male_06', 'Female_Adult_03', 'Female_Adult_11']; CAP = 'Security_Female_01'
MEN = dict(near=[(0, 0), (1, 1), (0, 2), (1, 3), (2, 4), (2, 5)], mid=[(0, 0), (1, 0), (2, 1)]); MID = [0, 1, 0, 1, 2, 2]; MIDHD = ['Business_Male_02', 'Female_Adult_11']
KINDS = [dict(m=m, mid=MID[m], h=h, vest=v) for m, h, v in [(0, 1.0, 1), (4, 1.0, 0), (1, 1.01, 0), (2, .985, 1), (5, .98, 1), (3, 1.02, 0), (0, .97, 0), (4, .985, 1), (1, .98, 1), (5, 1.01, 0)]]
part = lambda lod, k, n: {q: Z[f'{lod}/{k}/{n}/{q}'] for q in ('co', 'tri', 'uv', 'bi', 'bw', 'heads', 'rot', 'eye', 'jaw')}

# ---- the picture
def raw(n, k): return Image.open([q for q in glob.glob(f'{P}/raw/{n}/*{k}*color*') if q.lower().endswith('.tga')][0]).convert('RGB')
NAVY, BLACK = A([27, 31, 47.]), A([26, 27, 30.])
OFF = {'Police_Male_01': [(.10, .49, .19, .56), (.80, .48, .895, .57), (.375, .355, .45, .40), (.545, .355, .625, .40)], 'Police_Male_05': [(.29, .465, .355, .60), (.645, .465, .72, .60)], 'Security_Female_01': [(.42, .22, .58, .28), (.375, .455, .44, .505)]}
def body(n):
    im = raw(n, 'body').resize((1024, 1024), Image.LANCZOS); a = np.asarray(im, float); y, x = np.mgrid[0:1024, 0:1024] / 1024; soft = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), float); r, g, b = soft[..., 0], soft[..., 1], soft[..., 2]
    skin = (r > b * 1.22) & (r > 70) & (y > .55); lum = a.mean(2); side = (x < .31) | (x > .70)
    if n == 'Police_Male_01': dark = lum < 52; black = dark | ((x > .64) & (x < .72) & (y < .5)) | (y < .02); base = 98.
    elif n == 'Police_Male_05': shirt = lum > 105; black = ((y > .69) & (soft.mean(2) < 60)) | (side & (y < .022)); base = np.where(shirt, 205., 30.)
    else: shirt = lum > 105; black = (y > .74) & (soft.mean(2) < 60); base = np.where(shirt, 200., 27.)
    for x0, y0, x1, y1 in OFF[n]: q = (x >= x0) & (x < x1) & (y >= y0) & (y < y1); e = (x >= x0 - .02) & (x < x1 + .02) & (y >= y0 - .02) & (y < y1 + .02) & ~q; lum[q] = np.median(lum[e]); skin &= ~q; black &= ~q; base = np.where(q, np.median(np.broadcast_to(base, lum.shape)[e]), base)
    rel = np.clip(lum / base, .35, 1.75) ** .8; o = NAVY * rel[..., None]; o = np.where(black[..., None], BLACK * (np.clip(lum / 24, .5, 2.6) ** .6)[..., None], o); o = np.where(skin[..., None], a, o); return Image.fromarray(np.clip(o, 0, 255).astype('u1'))
def cap():
    im = raw(CAP, 'hat').resize((1024, 1024), Image.LANCZOS); lum = np.asarray(im, float).mean(2); y, x = np.mgrid[0:1024, 0:1024] / 1024; q = (x > .52) & (x < .68) & (y > .74) & (y < .84); lum[q] = 28; o = Image.fromarray(np.clip(NAVY * .92 * (np.clip(lum / 27, .5, 1.7) ** .7)[..., None], 0, 255).astype('u1')); d = ImageDraw.Draw(o)
    f = [p for p in ('/System/Library/Fonts/STHeiti Medium.ttc', '/System/Library/Fonts/Hiragino Sans GB.ttc') if os.path.exists(p)][0]; t = Image.new('L', (400, 200)); ImageDraw.Draw(t).text((200, 100), '警察', fill=255, font=ImageFont.truetype(f, 150), anchor='mm', stroke_width=5); t = t.crop(t.getbbox()).resize((104, 104)); o.paste((226, 178, 42), (560, 755), t); return o # yellow lettering, no emblem
atlas = Image.new('RGB', (W, H)); cell = {}
for i, n in enumerate(BODY): cell['body', n] = (i * 512, 0, 512, 512); atlas.paste(body(n).resize((512, 512), Image.LANCZOS), (i * 512, 0))
cell['cap', CAP] = (1536, 0, 512, 512); atlas.paste(cap().resize((512, 512), Image.LANCZOS), (1536, 0))
for i, n in enumerate(HD): cell['head', n] = (i * 341, 512, 341, 512); atlas.paste(raw(n, 'head').resize((341, 512), Image.LANCZOS), (i * 341, 512))
atlas.save(OUT + '/cops.webp', quality=72, method=6)

# ---- the shapes
BIN = b''
def add(b):
    global BIN; BIN += b'\0' * (-len(BIN) % 4); o = len(BIN); BIN += b; return o
def normals(co, T): k = np.round(co * 4000).astype(int); _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel(); f = np.cross(co[T[:, 1]] - co[T[:, 0]], co[T[:, 2]] - co[T[:, 0]]); n = np.zeros((inv.max() + 1, 3)); [np.add.at(n, inv[T[:, j]], f) for j in range(3)]; n = n[inv]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
TRUNK = [IX[b] for b in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'L Clavicle', 'R Clavicle')]
def write(kind, n, p, move=(0, 0, 0), more=()): # one part, or two (the head and its cap)
    V, I, n0 = [], [], 0
    for kd, nm, q, mv, code in [(kind, n, p, move, dict(body=0, head=1)[kind]), *more]:
        co, T = q['co'] + mv, q['tri']; nn = normals(co, T); uv = q['uv'] % 1.0; x, y, w, h = cell[kd, nm]; at = np.c_[(x + 1 + uv[:, 0] * (w - 2)) / W, (y + 1 + (1 - uv[:, 1]) * (h - 2)) / H]; lv = T.ravel(); key = np.c_[lv, np.round(at * 8192)].astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); v = lv[first]; m = len(v)
        bw = np.floor(q['bw'][v] * 255 + .5).astype(int); bw[:, 0] += 255 - bw.sum(1); tr = (q['bw'][v] * np.isin(q['bi'][v], TRUNK)).sum(1) * (kd == 'body')
        r = np.zeros(m, np.dtype([('p', '<i2', 3), ('k', 'u1', 2), ('n', 'i1', 4), ('u', '<u2', 2), ('b', 'u1', 4), ('w', 'u1', 4)])); r['p'] = np.round(game(co[v]) / Q); r['k'] = np.c_[np.full(m, code), np.round(tr * 255)]; r['n'][:, :3] = np.round(game(nn[v]) * 127); r['u'] = np.round(at[first] * 65535); r['b'] = q['bi'][v]; r['w'] = bw; V.append(r.tobytes()); I.append(inv.ravel() + n0); n0 += m
    return dict(at=add(b''.join(V)), nv=n0, idx=add(np.concatenate(I).astype('<u2').tobytes()), ni=int(sum(map(len, I))))
def tidy(n, p, neck): # hair that a cap does not go with: the plait goes, long hair is drawn in to the neck
    if n == 'Male_Adult_09': m = p['uv'][:, :].reshape(-1, 3, 2) % 1; k = ~((m[..., 0].mean(1) > .55) & (m[..., 1].mean(1) < .36)); p['tri'] = p['tri'][k]; p['uv'] = p['uv'][np.repeat(k, 3)]
    if n in ('Female_Adult_03', 'Female_Adult_11'):
        co = p['co']; e = p['eye']; hx = e[0] - .085; dz = e[2] - co[:, 2]; low = np.clip((dz + .07) / .05, 0, 1); d = co[:, :2] - [hx, 0]; r = np.hypot(*d.T); back = np.clip((.02 - d[:, 0]) / .04, 0, 1); lim = .088 - .024 * np.clip((dz - .02) / .06, 0, 1); f = np.where(r > lim, 1 - (1 - lim / np.maximum(r, 1e-6)) * back * low, 1); co[:, :2] = [hx, 0] + d * f[:, None]
    return p
J = dict(source='Microsoft Rocketbox Avatar Library, MIT licence', q=Q, near=dict(men=MEN['near'], body=[], head=[]), mid=dict(men=MEN['mid'], body=[], head=[]), kinds=KINDS, bodies=[])
for lod in ('near', 'mid'):
    for n in BODY: J[lod]['body'].append(write('body', n, part(lod, 'body', n)))
    for i, n in enumerate(HD if lod == 'near' else MIDHD):
        p = part(lod, 'head', n); bd = part(lod, 'body', BODY[2 if 'Female' in n else 0]); mv = bd['heads'][4] - p['heads'][4]; c = part(lod, 'cap', CAP); k = 1.0 if 'Female' in n else 1.075; e = c['eye']; c['co'] = (c['co'] - e) * (k, k * 1.03, k) + p['eye'] + (.0 if 'Female' in n else -.002, 0, .002); c['bi'][:] = 5; c['bw'][:] = (1, 0, 0, 0); J[lod]['head'].append(write('head', n, tidy(n, p, None), mv, [('cap', CAP, c, mv, 2)]))

# ---- the stills
WALK = 16; J['poses'] = {}; rows = None
def stills(B, sx):
    R, where = [], {}; clip = lambda c: B.turns(C[f'{sx}/{c}/rot']); put = lambda n, D, s: (where.__setitem__(n, [len(R), len(D), s]), R.extend(D))
    D = clip('walk_neutral_01'); n, st = cycle(B, D, 30); D = B.level(D[:n + 1]); i = np.arange(WALK) * n / WALK; mix = lambda a, b, t: (lambda u, _, v: u @ v)(*np.linalg.svd(a * (1 - t) + b * t)); pick = [mix(D[int(k)], D[int(k) + 1], k % 1) for k in i]; # between two frames of the clip: the mean, made a turn again
    pick = [B.bend(d, HEAD, (0, 1, 0), 2) for d in pick]; put('walk', pick, round(n / 30, 3))
    idle = B.level(clip('idle_neutral_01')); idle = idle[[10, 20, 30, 40, 50]]; put('stand', list(idle), 8)
    wide = lambda d, g: B.bend(B.bend(d, [IX['L Thigh'], IX['L Calf']], (1, 0, 0), g), [IX['R Thigh'], IX['R Calf']], (1, 0, 0), -g)
    t = B.level(clip('gestic_talk_neutral_01')); a = 60; O = [] # at the window of a car: hips and back bent, the head up
    for d in t[[a + 3 * k for k in range(6)]]:
        d = wide(d, 3); d = B.bend(d, [0, 1], (0, 1, 0), 20); d = B.bend(d, [2], (0, 1, 0), 27); d = B.bend(d, [3] + [IX[f'{c} Clavicle'] for c in 'LR'], (0, 1, 0), 33); d = B.bend(d, HEAD, (0, 1, 0), 10)
        for c in 'LR': d = B.bend(d, [IX[f'{c} {b}'] for b in ('UpperArm', 'Forearm', 'Hand', 'Finger0', 'Finger2', 'Finger21')], (0, 1, 0), -6)
        O.append(d)
    put('talk', O, 4)
    o3 = idle[[0, 2, 4]]; O = []
    for k, d in enumerate(o3): S = B.joints(d)[IX['R UpperArm']]; O.append(B.arm(d, 'R', S + .47 * unit((.86, -.10, .36 + .02 * k)), (.1, -.5, -1), (.12, .05, 1), (-1, 0, .12), (3, 4), thumb=0))
    put('stop', O, 5); O = []
    for k, d in enumerate(o3): d = wide(d, 5); p = B.joints(d)[0]; e = .003 * k; d = B.arm(d, 'L', p + (.165 + e, .075, .045), (-.35, 1, -.4), (.1, -1, -.55), (1, .1, .1), (12, 25), thumb=10); d = B.arm(d, 'R', p + (.205 + e, -.075, .055), (-.35, -1, -.4), (.05, 1, -.5), (1, -.1, .1), (14, 28), thumb=10); O.append(d)
    put('guard', O, 7); O = []
    for k, d in enumerate(o3): d = B.bend(d, HEAD, (0, 1, 0), 8); d = B.bend(d, HEAD, (0, 0, 1), -9); h = B.joints(d)[5]; O.append(B.arm(d, 'R', h + (.135, -.085 + .002 * k, -.135), (.1, -.7, -1), (-.15, .62, .72), (.95, -.3, .2), (45, 70), thumb=20))
    put('radio', O, 6); return R, where, st
for i, n in enumerate(BODY):
    p = part('near', 'body', n); B = Body(p['heads'], p['rot']); R, where, st = stills(B, 'f' if 'Female' in n else 'm'); q = quats(A(R)); q = np.concatenate([game(q[..., :3]), q[..., 3:]], -1)
    J['bodies'].append(dict(name=n, joints=add(np.round(game(B.H) / Q).astype('<i2').tobytes()), turns=add(np.round(q * 32767).astype('<i2').tobytes()), stride=round(st, 3))); J['poses'] = where; J['frames'] = len(R); J['walk'] = WALK; print(n, 'stride', round(st, 3), where)
open(OUT + '/cops.bin', 'wb').write(BIN); json.dump(J, open(OUT + '/cops.json', 'w'), separators=(',', ':')); print({f: os.path.getsize(f'{OUT}/{f}') for f in sorted(os.listdir(OUT))}, [(l, k, [x['ni'] // 3 for x in J[l][k]]) for l in ('near', 'mid') for k in ('body', 'head')])
