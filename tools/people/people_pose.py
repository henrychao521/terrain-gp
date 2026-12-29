"""Bones for the people of models/people, so that they can telephone, look and fall: skins.npz, base.npz and clips.npz of cops_extract.py, pfalls.npz of people_fall.py
-> models/people/pose.bin, pose.json, fetched after the start. Run: python3 people_pose.py <npz dir> <models/people dir>
The vertices of people.bin have no bones. For each one the nearest places on the whole avatar in frame 16 are tried, and the one is kept whose bones carry it best through all 19 frames.
Per person: heads of the 28 bones (int16 x, y, z), where the pelvis is in frame 16 (int16 x, y, z), 3 bones and 2 weights per vertex (uint8), per fall KEYS x 28 turns (int16 x, y, z; w >= 0)
and KEYS x the pelvis from the centre of mass (int16 x, z). Per sex the turns of the stills: the 19 frames, then STILLS. Frame of the game, but mirrored (see mir): the falls go to the left here."""
import numpy as np, json, os, sys
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from posing import *
SRC, OUT = sys.argv[1:3]; S, B0, C, F = [np.load(f'{SRC}/{n}.npz') for n in ('skins', 'base', 'clips', 'pfalls')]; J = json.load(open(OUT + '/people.json')); BIN = open(OUT + '/people.bin', 'rb').read(); Q = J['q']; NF = J['frames']; FALLS = list(dict.fromkeys(k.split('/')[0] for k in F.files)); O = b''; av = lambda v: A(v)[..., [2, 0, 1]] * (1, -1, 1)
def add(b):
    global O; O += b'\0' * (-len(O) % 4); o = len(O); O += b; return o
mir = lambda v: game(v) * (-1, 1, 1) # pack.py turned the bodies into their mirror images: whoever is right-handed in the avatar is left-handed in people.bin, and so are the bones here
def q3(D): return np.round(-mir(quats(D)[..., :3]) * 32767).astype('<i2').tobytes()
def blend(D, J0, H, bi, bw, x): return np.einsum('nk,nkij,nkj->ni', bw, D[bi], x[:, None] - H[bi]) + np.einsum('nk,nki->ni', bw, J0[bi])

R = dict(q=Q, keys=len(F[f"{FALLS[0]}/{J['people'][0]['name']}/P"]), falls=FALLS, people=[]); first = {s: next(p['name'] for p in J['people'] if ('Fe' in p['name']) == (s == 'f')) for s in 'mf'}
# ---- the stills: telephone at the ear, and three ways to look
def stills(sx):
    B = Body(S[first[sx] + '/heads'], S[first[sx] + '/rot']); M = Body(S[first['m'] + '/heads'], S[first['m'] + '/rot']); T = list(B.turns(B0[sx])); t = M.level(M.turns(C['m/cell_phone_talk_01/rot'])); K = [B.joints(d) for d in t]; e = [np.linalg.norm(k[IX['R Hand']] - k[5] - (.02, -.09, .06)) for k in K]
    i = int(np.argmin(e)); ahead = lambda d, down: (lambda f: B.bend(B.bend(d, HEAD, (0, 0, 1), -math.degrees(math.atan2(f[1], f[0]))), HEAD, (0, 1, 0), down + math.degrees(math.asin(f[2]))))(d[5] @ (1, 0, 0)); c = lambda n: B.level(B.turns(C[f'{sx}/{n}/rot']))
    eye = {'m': (.096, 0, 1.695), 'f': (.03, 0, 1.622)}[sx]; d = ahead(t[i], 6); a = c('idle_neutral_01')[20]; d[:4] = a[:4]; d[[IX[f'{q} {n}'] for q in 'LR' for n in ('Thigh', 'Calf', 'Foot', 'Toe0')]] = a[[IX[f'{q} {n}'] for q in 'LR' for n in ('Thigh', 'Calf', 'Foot', 'Toe0')]]; j = B.joints(d); ear = j[5] + d[5] @ (A(eye) + (-.10, -.082, -.025) - B.H[5]); f = unit((-.30, .10, .95)); T.append(B.arm(d, 'R', ear + (0, -.022, 0) - f * .098, (.35, -.55, -1), f, (.25, -1, 0), (18, 40), thumb=5)) # the hand at the ear; no telephone is drawn
    n = c('idle_neutral_02'); T.append(ahead(n[len(n) // 3], 7)); d = ahead(a, 10); q = B.joints(d)[0]; d = B.arm(d, 'L', q + (.175, .07, .05), (-.35, 1, -.4), (.1, -1, -.55), (1, .1, .1), (12, 25), thumb=10); T.append(B.arm(d, 'R', q + (.21, -.07, .06), (-.35, -1, -.4), (.05, 1, -.5), (1, -.1, .1), (14, 28), thumb=10)); n = c('idle_nervous_01'); T.append(ahead(n[len(n) // 2], 7)); return A(T) # looks ahead and a little down: standing, hands held in front, uneasy
R['stills'] = {'phone': [NF], 'look': [NF + 1, NF + 2, NF + 3]}; ST = {s: stills(s) for s in 'mf'}; R['turns'] = {s: add(q3(ST[s])) for s in 'mf'}; R['rows'] = NF + 4

worst = []
for p in J['people']:
    n = p['name']; sx = 'f' if 'Fe' in n else 'm'; nv = p['nv']; V = av(np.frombuffer(BIN, '<i2', nv * NF * 3, p['pos']).reshape(NF, nv, 3) * Q); g = lambda k: S[f'{n}/{k}']; H = g('heads'); D = ST[sx][:NF]; bi, bw = g('bi'), g('bw'); bw = bw / bw.sum(1, keepdims=True); co, tri = g('co'), g('tri'); JT = [Body(H, g('rot')).joints(d) for d in D]
    W = [blend(D[f], JT[f], H, bi, bw, co) for f in range(NF)]; off = np.r_[(V[16].min(0) + V[16].max(0) - W[16].min(0) - W[16].max(0))[:2] / 2, -W[16][:, 2].min()]
    for _ in range(12): d, k = cKDTree(W[16] + off).query(V[16]); off = off + np.median(V[16] - W[16][k] - off, 0)
    fo = np.stack([off] * NF); smp = W[16] + off # the ground is under the lowest point of each frame
    mid = W[16][tri].mean(1) + off; _, near = cKDTree(mid).query(V[16], k=24); P0 = V[16]; best = np.full(nv, 9.); BI, BW = np.zeros((nv, 3), int), np.zeros((nv, 3)); BI[:] = 0
    rest_b = lambda ti, uvw: None
    def bones(ti, w3): # the bones of a place on a triangle, the three heaviest
        X = np.zeros((nv, 28)); [np.add.at(X, (np.arange(nv)[:, None], bi[tri[ti, c]]), bw[tri[ti, c]] * w3[:, c:c + 1]) for c in range(3)]; i = np.argsort(-X, 1)[:, :3]; w = np.take_along_axis(X, i, 1); return i, w / w.sum(1, keepdims=True)
    Dr = np.einsum('fbij,bkj->fbik', D, D[16]) # from frame 16 on
    for c in range(near.shape[1] + 1):
        if c < near.shape[1]:
            ti = near[:, c]; a, b, d = [W[16][tri[ti, k]] + off for k in range(3)]; e1, e2, w = b - a, d - a, P0 - a; G11, G12, G22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1); r1, r2 = (w * e1).sum(1), (w * e2).sum(1); dt = G11 * G22 - G12 ** 2 + 1e-14; u, v = (r1 * G22 - r2 * G12) / dt, (r2 * G11 - r1 * G12) / dt; uvw = np.clip(np.stack([1 - u - v, u, v], 1), 0, 1); i, w = bones(ti, uvw / uvw.sum(1, keepdims=True))
        else: w = np.round(BW * 255) / 255; w[:, 0] = 1 - w[:, 1] - w[:, 2]; i = BI; best[:] = 9 # as it is stored
        E = np.zeros((NF, nv, 3))
        for f in range(NF): E[f] = blend(Dr[f], JT[f], JT[16] + off, i, w, P0) + off - V[f]
        E[:, :, 2] -= np.median(E[:, :, 2], 1)[:, None]; er = np.sqrt((E ** 2).sum(2).mean(0)) + .15 * np.linalg.norm(0 * P0, axis=1); k = er < best; best[k] = er[k]; BI[k] = i[k]; BW[k] = w[k]
    worst.append(best); print(n, 'offset', off.round(3), 'rms mm: middle', round(1000 * np.median(best), 1), '95 %', round(1000 * np.percentile(best, 95), 1), 'most', round(1000 * best.max(), 1), flush=True)
    i16 = lambda a: np.round(mir(a) / Q).astype('<i2').tobytes(); r = dict(sex=sx, heads=add(i16(H)), root=add(i16(JT[16][0] + off)), skin=add(np.c_[BI, np.round(BW[:, 1:] * 255)].astype('u1').tobytes()), falls=[], skirt=int(n == 'Female_Adult_02'))
    for f in FALLS: t = F[f'{f}/{n}/T']; m = A([[(1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)), (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)), (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y))] for w, x, y, z in t.reshape(-1, 4)]).reshape(*t.shape[:2], 3, 3); P = F[f'{f}/{n}/P'].copy(); r['falls'].append(add(q3(m) + np.round(mir(P)[:, (0, 2)] / Q).astype('<i2').tobytes()))
    R['people'].append(r)
open(OUT + '/pose.bin', 'wb').write(O); json.dump(R, open(OUT + '/pose.json', 'w'), separators=(',', ':')); print(len(O), 'bytes', os.path.getsize(OUT + '/pose.json'))
