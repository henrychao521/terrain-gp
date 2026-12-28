"""Mapillary's own segmentation of a photo as a small label map: what in the picture is house, tree, vehicle, sky, shop sign.

  MLY_T=... python3 tools/streetview/segments.py fetch <work dir> <pick_NAME.json> [...] [--threads 24]   (raw answers, gzipped, into <work dir>/det/)
            python3 tools/streetview/segments.py maps  <work dir> <pick_NAME.json> [...] [--jobs 8]       (needs no token, can run on another machine)

`maps` writes <work dir>/seg/<photo id>.png (1024 px wide, one byte per pixel, classes below) and seg/<photo id>.json (outlines of the shop and
advertising signs as fractions of the width and height). Used by align_photos.py (where the sky ends) and elevation.py choose (how much
of a wall a photo really shows). The token comes from the environment and is never printed or written.
"""
import argparse, base64, concurrent.futures as cf, gzip, json, multiprocessing as mp, os, sys, time, urllib.request
from PIL import Image, ImageDraw

OTHER, HOUSE, TREE, VEHICLE, SKY, SIGN, PERSON, GROUND, POLE = range(9)
# painted in this order, so that things standing in front of others end up on top
RULES = [(SKY, ('nature--sky',)), (GROUND, ('construction--flat', 'marking--', 'nature--terrain', 'nature--water', 'nature--sand')), (HOUSE, ('construction--structure--building', 'construction--barrier--wall', 'construction--structure--garage')),
         (OTHER, ('construction--structure--bridge', 'construction--structure--tunnel', 'construction--barrier', 'object--', 'void--ego', 'void--car-mount')), (TREE, ('nature--vegetation',)), (POLE, ('object--support', 'object--street-light', 'object--traffic', 'construction--barrier--fence', 'construction--barrier--guard-rail')),
         (SIGN, ('object--sign', 'object--banner')), (VEHICLE, ('object--vehicle',)), (PERSON, ('human--',))]

def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, i
def fields(b):
    i = 0
    while i < len(b):
        k, i = varint(b, i); w = k & 7
        if w == 0: v, i = varint(b, i)
        elif w == 2: n, i = varint(b, i); v = b[i:i + n]; i += n
        elif w == 5: v = b[i:i + 4]; i += 4
        elif w == 1: v = b[i:i + 8]; i += 8
        else: return
        yield k >> 3, v
def rings(geometry):
    """polygons of one detection (a base64 vector tile with a single feature), as fractions of the picture, y down"""
    out = []; ext = 4096
    for k, layer in fields(base64.b64decode(geometry)):
        if k != 3: continue
        feats = []
        for k2, v in fields(layer):
            if k2 == 5: ext = v
            elif k2 == 2: feats.append(v)
        for f in feats:
            for k3, g in fields(f):
                if k3 != 4: continue
                i = x = y = 0; cur = []
                while i < len(g):
                    c, i = varint(g, i); cmd, n = c & 7, c >> 3
                    if cmd == 7:
                        if len(cur) > 2: out.append(cur)
                        cur = []; continue
                    for _ in range(n):
                        a, i = varint(g, i); b, i = varint(g, i); x += (a >> 1) ^ -(a & 1); y += (b >> 1) ^ -(b & 1)
                        if cmd == 1: cur = []
                        cur.append((x / ext, y / ext))
    return out
def area(p): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2

def fetch(job):
    i, folder, token = job; p = os.path.join(folder, i + '.gz')
    if os.path.exists(p): return 0
    for k in range(4):
        try:
            q = urllib.request.Request(f'https://graph.mapillary.com/{i}/detections?fields=value,geometry&access_token={token}', headers={'Accept-Encoding': 'gzip'})
            with urllib.request.urlopen(q, timeout=60) as r: b = r.read(); b = b if r.headers.get('Content-Encoding') == 'gzip' else gzip.compress(b, 3)
            open(p + '.part', 'wb').write(b); os.replace(p + '.part', p); return 0
        except Exception: time.sleep(1 + 2 * k)  # never print the error: the address carries the token
    return 1

def label(job):
    i, w0, h0, raw, folder = job; p = os.path.join(folder, i + '.png')
    if os.path.exists(p) and os.path.exists(p[:-4] + '.json'): return 0
    try: D = json.loads(gzip.open(os.path.join(raw, i + '.gz')).read())['data']
    except Exception: return 1
    W, H = 1024, max(8, round(1024 * h0 / w0)); im = Image.new('L', (W, H), OTHER); d = ImageDraw.Draw(im); signs = []
    R = [(x['value'], rings(x['geometry'])) for x in D if not x['value'].startswith('void--unlabeled')]
    for cls, keys in RULES:
        for v, polys in R:
            if not v.startswith(keys): continue
            best = next((c for c, ks in reversed(RULES) if v.startswith(ks)), None)
            if best != cls: continue
            polys = sorted(polys, key=lambda q: -abs(area(q))); sg = area(polys[0]) if polys else 0
            for q in polys:
                if area(q) * sg > 0 and len(q) > 2: d.polygon([(x * W, y * H) for x, y in q], fill=cls)
            if cls == SIGN and ('store' in v or 'advert' in v or 'information' in v or 'banner' in v) and polys: signs.append([v.split('--')[-1], [[round(x, 4), round(y, 4)] for x, y in polys[0]]])
    im.save(p + '.part', 'PNG', compress_level=4); os.replace(p + '.part', p); json.dump(signs, open(p[:-4] + '.json', 'w')); return 0

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['fetch', 'maps']); ap.add_argument('work'); ap.add_argument('picks', nargs='+'); ap.add_argument('--threads', type=int, default=24); ap.add_argument('--jobs', type=int, default=8); ap.add_argument('--ids'); a = ap.parse_args()
    raw, folder = os.path.join(a.work, 'det'), os.path.join(a.work, 'seg'); os.makedirs(raw, exist_ok=True); os.makedirs(folder, exist_ok=True); M = {}
    for p in a.picks: M.update(json.load(open(p))['meta'])
    if a.ids: M = {i: M[i] for i in a.ids.split(',')}
    t0 = time.time(); n = bad = 0
    if a.cmd == 'fetch': M = {i: m for i, m in M.items() if not os.path.exists(os.path.join(folder, i + '.json'))}; T = os.environ['MLY_T']; ex = cf.ThreadPoolExecutor(a.threads); it = ex.map(fetch, [(i, raw, T) for i in M])
    else: ex = mp.get_context('spawn').Pool(a.jobs); it = ex.imap_unordered(label, [(i, m['width'], m['height'], raw, folder) for i, m in M.items()], chunksize=16)
    for r in it:
        n += 1; bad += r
        if n % 500 == 0: print(n, 'of', len(M), 'failed', bad, round(time.time() - t0), 's', flush=True)
    print(a.cmd, n, 'failed', bad, round(time.time() - t0), 's')
