#!/usr/bin/env python3
"""The likeness ruler held against a professional digital twin.

  python3 tools/streetview/ruler/ref_twin.py EXT DIR      EXT holds kitti/ and vkitti/ (fetch_kitti.py, fetch_vkitti.py); DIR/ruler/noise.json gives Taipei's two marks

Virtual KITTI 2 "clone" frames (a Unity copy of three KITTI drives, same camera path) against the KITTI frames they copy,
scored by likeness.py's layout and look. Marks of its own: KITTI frames of another drive (0), the next sampled frame and
the third next of the same drive (100). Tells how far a carefully built CG copy gets on this ruler: what 100 does not mean.
KITTI and Virtual KITTI 2 are CC BY-NC-SA 3.0: for this check only, never in the repository or the game.
Writes DIR/ruler/ref_twin.json.
"""
import json, os, sys, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _lk
EXT, D = sys.argv[1], sys.argv[2]; os.makedirs(EXT + '/lk/img', exist_ok=True); L = _lk.likeness(EXT + '/lk')
from PIL import Image
def crop(p, tag):  # KITTI is 1242 x 375: the middle 16:9
    o = f'{EXT}/lk/img/{tag}.png'
    if not os.path.exists(o): im = Image.open(p).convert('RGB'); w, h = im.size; cw = int(h * 16 / 9); im.crop(((w - cw) // 2, 0, (w - cw) // 2 + cw, h)).save(o)
    return L.feat(o)
R, V, SC = [], [], []
for sc, dr in (('Scene01', '0009'), ('Scene02', '0011'), ('Scene06', '0018')):
    for f in sorted(glob.glob(f'{EXT}/kitti/2011_09_26/2011_09_26_drive_{dr}_sync/image_02/data/*.png')):
        n = int(os.path.basename(f)[:-4]); v = f'{EXT}/vkitti/{sc}/clone/frames/rgb/Camera_0/rgb_{n:05d}.jpg'
        if not os.path.exists(v): continue
        try: Image.open(v).load(); r, w = crop(f, f'k{dr}_{n}'), crop(v, f'v{dr}_{n}')
        except Exception: continue  # still being written
        R.append(r); V.append(w); SC.append(dr)
n = len(R); SC = np.array(SC); twin = np.array([L.compare(R[i], V[i]) for i in range(n)])
other = np.array([L.compare(R[i], R[j]) for i in range(n) for j in ((i + 67) % n, (i + 101) % n, (i + 149) % n) if SC[i] != SC[j]])
nxt = np.array([L.compare(R[i], R[i + 1]) for i in range(n - 1) if SC[i] == SC[i + 1]]); nxt2 = np.array([L.compare(R[i], R[i + 3]) for i in range(n - 3) if SC[i] == SC[i + 3]])
m = lambda a: [round(float(x), 3) for x in np.nanmean(a, 0)[:2]]
T = json.load(open(D + '/ruler/noise.json'))['anchors']; lo, hi = np.array(T['other_street']), np.array(T['same_spot'])
out = dict(n=n, per_scene={d: int((SC == d).sum()) for d in set(SC)}, raw=dict(clone_vs_real=m(twin), other_drive=m(other), next_frame=m(nxt), three_frames_on=m(nxt2)),
           on_taipei_scale=[round(float(x), 1) for x in 100 * (np.nanmean(twin, 0)[:2] - lo) / (hi - lo)],
           on_kitti_scale_next=[round(float(x), 1) for x in 100 * (np.nanmean(twin, 0)[:2] - np.nanmean(other, 0)[:2]) / (np.nanmean(nxt, 0)[:2] - np.nanmean(other, 0)[:2])],
           on_kitti_scale_three=[round(float(x), 1) for x in 100 * (np.nanmean(twin, 0)[:2] - np.nanmean(other, 0)[:2]) / (np.nanmean(nxt2, 0)[:2] - np.nanmean(other, 0)[:2])],
           by_scene={d: m(twin[SC == d]) for d in sorted(set(SC))})
json.dump(out, open(D + '/ruler/ref_twin.json', 'w'), indent=1); print(json.dumps(out, indent=1))
