#!/usr/bin/env python3
"""Fetch the Virtual KITTI 2 frames that match fetch_kitti.py's (CC BY-NC-SA 3.0; never into the repository).

  python3 tools/streetview/ruler/fetch_vkitti.py EXT/vkitti [1 2 6]      Scene01/02/06, clone, Camera_0; run fetch_kitti.py first

The rgb tar is 7.5 GB and ordered, so bisect with range requests to the first file of each folder and read only the frames
wanted. The server is slow: one process per scene (pass the scene number) runs side by side.
"""
import os, sys, urllib.request
OUT = sys.argv[1]; URL = 'https://download.europe.naverlabs.com//virtual_kitti_2.0.3/vkitti_2.0.3_rgb.tar'; UA = {'User-Agent': 'doc-check/1.0'}
def rng(a, b):
    for _ in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(URL, headers={**UA, 'Range': f'bytes={a}-{b}'}), timeout=300).read()
        except Exception as e: err = e
    raise err
SIZE = int(urllib.request.urlopen(urllib.request.Request(URL, headers=UA, method='HEAD'), timeout=60).headers['Content-Length'])
VAR = ['15-deg-left', '15-deg-right', '30-deg-left', '30-deg-right', 'clone', 'fog', 'morning', 'overcast', 'rain', 'sunset']
def hdr(b):  # a tar header block?
    if len(b) < 512 or b[257:262] != b'ustar': return None
    try: chk = int(b[148:156].split(b'\0')[0].strip() or b'0', 8)
    except ValueError: return None
    if sum(b[:148]) + 32 * 8 + sum(b[156:512]) != chk: return None
    name = (b[345:500].split(b'\0')[0] + b'/' if b[345] else b'') + b[:100].split(b'\0')[0]; return name.decode(), int(b[124:136].split(b'\0')[0].strip() or b'0', 8)
def key(name):
    p = name.strip('/').split('/'); k = [int(p[0][5:]), VAR.index(p[1]) if len(p) > 1 else -1, -1, -1]
    if len(p) > 4: k[2] = int(p[4][-1])
    if len(p) > 5: k[3] = int(p[5][4:9])
    return k
def probe(off):  # first header at or after off
    off -= off % 512
    for span in (230000, 700000):
        buf = rng(off, min(SIZE - 1, off + span))
        for o in range(0, len(buf) - 511, 512):
            h = hdr(buf[o:o + 512])
            if h and h[0].startswith('Scene'): return off + o, h[0], h[1]
    raise RuntimeError('no header near %d' % off)
def find(target):
    lo, hi = 0, SIZE
    while hi - lo > 3_000_000:
        mid = (lo + hi) // 2; o, name, _ = probe(mid)
        if key(name) < target: lo = o
        else: hi = mid
        print('  bisect', lo, hi, name, flush=True)
    return lo
DR = {1: '0009', 2: '0011', 6: '0018'}
for sc in [int(x) for x in sys.argv[2:]] or (1, 2, 6):  # only the frames we hold of the KITTI drive: read each entry's header, fetch the body when wanted
    want = {int(os.path.basename(l)[:-4]) for l in open(f'{OUT}/../kitti/frames_{DR[sc]}.txt').read().split('\n')[1:] if l}
    d = f'{OUT}/Scene{sc:02d}/clone/frames/rgb/Camera_0'; os.makedirs(d, exist_ok=True); target = [sc, 4, 0, 0]; pos = find(target); pos, name, sz = probe(pos); n = 0
    while True:
        h = hdr(rng(pos, pos + 511))
        if not h: raise RuntimeError('lost the tar at %d' % pos)
        name, sz = h; tot = 512 + (sz + 511) // 512 * 512; k = key(name)
        if k[:3] > target[:3] or n == len(want): break
        if k[:3] == target[:3] and k[3] in want and name.endswith('.jpg'): open(f'{OUT}/{name}', 'wb').write(rng(pos + 512, pos + 511 + sz)); n += 1; print('  got', name, flush=True)
        pos += tot
    print('Scene', sc, 'frames', n, flush=True)
print('vkitti done')
