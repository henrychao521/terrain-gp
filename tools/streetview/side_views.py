"""Side / forward crops from Mapillary panoramas along a track, for reading street facts (cross-section, facades, signs).

  JZ_REF=<ref dir> python3 tools/streetview/side_views.py track.json <mapillary work dir> --name preset0 [--s-from 0 --s-to 300] [--step 10]

track.json: tools/test/node/world.js output. Picks the newest panorama within --lat m of the centreline per --step m bin,
downloads the original-resolution image (token from ~/.config/mapillary/token.env, never printed) and renders
L (heading-90), R (heading+90) and F (heading) crops. Output: $JZ_REF/mapillary/side/<name>_<s>_<L|R|F>.jpg and
<work>/side_<name>.json (pose of every crop). Mapillary images are CC BY-SA 4.0: comparison only, never committed.
"""
import argparse, glob, json, math, os, sys, datetime
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapillary_pick as mp

ap = argparse.ArgumentParser(); ap.add_argument('track'); ap.add_argument('work'); ap.add_argument('--name', required=True)
ap.add_argument('--s-from', type=float, default=0); ap.add_argument('--s-to', type=float, default=1e9)
ap.add_argument('--step', type=float, default=10); ap.add_argument('--lat', type=float, default=14); ap.add_argument('--min-year', type=int, default=2023)
ap.add_argument('--pano-dir', default=None); ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
REF = os.environ['JZ_REF']; OUT = os.path.join(REF, 'mapillary', 'side'); os.makedirs(OUT, exist_ok=True)
PANO = a.pano_dir or os.path.join(REF, 'mapillary', 'pano'); os.makedirs(PANO, exist_ok=True)

t = json.load(open(a.track)); n, ds = t['n'], t['ds']
TX = np.asarray(t['x']) + t['sx'] / 2; TY = t['sz'] / 2 - np.asarray(t['z'])
HD = np.degrees(np.arctan2(-np.asarray(t['lz']), -np.asarray(t['lx']))) % 360

imgs, seen = [], set()
for f in glob.glob(os.path.join(a.work, 'raw', '*.json')):
    d = json.load(open(f)); d = d.get('data', d) if isinstance(d, dict) else d
    for x in d:
        if x['id'] in seen: continue
        pano = bool(x.get('is_pano'))
        if not pano and x.get('width', 0) < 2000: continue
        seen.add(x['id'])
        g = (x.get('computed_geometry') or x['geometry'])['coordinates']
        yr = datetime.datetime.fromtimestamp(x['captured_at'] / 1000).year
        cp = x.get('camera_parameters') or [0]; hf = math.degrees(2 * math.atan(0.5 / cp[0])) if cp and cp[0] else 0
        if yr < a.min_year: continue
        E, N = mp.wgs84_to_epsg3826(g[0], g[1])
        imgs.append(dict(id=x['id'], pano=pano, hfov=hf, X=float(E) - 299000.0, Y=float(N) - 2766400.0, year=yr, t=x['captured_at'],
                         hd=float(x.get('computed_compass_angle') or x['compass_angle']), user=x['creator']['username']))
P = np.array([[i['X'], i['Y']] for i in imgs]); bins = {}
for j0 in range(0, len(imgs), 400):
    d2 = ((P[j0:j0 + 400, None, :] - np.stack([TX, TY], 1)[None]) ** 2).sum(-1); k = d2.argmin(1); dd = np.sqrt(d2[np.arange(len(k)), k])
    for j, (kk, dv) in enumerate(zip(k, dd)):
        s = kk * ds
        if dv <= a.lat and a.s_from <= s < a.s_to:
            im = dict(imgs[j0 + j], k=int(kk), s=float(s), lat=float(dv)); b = (int(s // a.step), im['pano'])
            if not im['pano']:  # dashcam photo: must look along the road, forwards or backwards
                df = abs((im['hd'] - HD[kk] + 180) % 360 - 180); im['rev'] = bool(df > 90)
                if min(df, 180 - df) > 30: continue
            # newest first, then closest to the centreline
            if b not in bins or (im['t'] // (90 * 86400000), -im['lat']) > (bins[b]['t'] // (90 * 86400000), -bins[b]['lat']): bins[b] = im
picks = [bins[b] for b in sorted(bins)]
nb = int((min(a.s_to, n * ds) - a.s_from) // a.step)
print(f'range has {nb} bins; panoramas {sum(p["pano"] for p in picks)}, dashcam {sum(not p["pano"] for p in picks)}', {y: sum(1 for p in picks if p["year"] == y) for y in sorted({p["year"] for p in picks})})
if a.dry: sys.exit()

tok = mp.load_token()
def crop(pano, yaw_deg, pitch_deg, fov, W, H):
    Hp, Wp = pano.shape[:2]; f = (W / 2) / math.tan(math.radians(fov) / 2)
    uu, vv = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2 + .5, H / 2 - np.arange(H, dtype=np.float32) - .5)
    p = math.radians(pitch_deg); y = math.radians(yaw_deg)
    ry = vv * math.cos(p) + f * math.sin(p); rz0 = -vv * math.sin(p) + f * math.cos(p)
    rx = uu * math.cos(y) + rz0 * math.sin(y); rz = -uu * math.sin(y) + rz0 * math.cos(y)
    th = np.arcsin(np.clip(ry / np.sqrt(rx * rx + ry * ry + rz * rz), -1, 1)); ph = np.arctan2(rx, rz)
    xp = ((ph / (2 * np.pi) + .5) * Wp).astype(np.int32) % Wp; yp = np.clip(((.5 - th / np.pi) * (Hp - 1)).astype(np.int32), 0, Hp - 1)
    return pano[yp, xp]
VIEWS = {'L': (-90, 12, 100, 1400, 1050), 'R': (90, 12, 100, 1400, 1050), 'F': (0, 0, 90, 1280, 720)}
poses = []
for i, p in enumerate(picks):
    pp = os.path.join(PANO, p['id'] + '.jpg')
    if not os.path.exists(pp):
        try:
            u = mp._safe_network_get_json(f"https://graph.mapillary.com/{p['id']}?fields=thumb_original_url&access_token={tok}", token=tok)['thumb_original_url']
            mp._safe_download_image(u, pp)
        except Exception as e:
            print('skip', p['id'], str(e).replace(tok, '***')[:80]); continue
    im0 = Image.open(pp).convert('RGB'); th = float(HD[p['k']])
    if p['pano']:
        pano = np.asarray(im0); outs = [(v, Image.fromarray(crop(pano, th + dy - p['hd'], pit, fov, W, H)), (th + dy) % 360, fov) for v, (dy, pit, fov, W, H) in VIEWS.items()]
    else:  # dashcam: whole frame (D) plus the left and right 55 % at full resolution; left/right are relative to the driving direction
        W0, H0 = im0.size; l, r = im0.crop((0, 0, int(W0 * .55), H0)), im0.crop((int(W0 * .45), 0, W0, H0)); f0 = im0.copy(); f0.thumbnail((1600, 1600))
        outs = [('D', f0, p['hd'], p['hfov']), ('DR' if p.get('rev') else 'DL', l, p['hd'], p['hfov']), ('DL' if p.get('rev') else 'DR', r, p['hd'], p['hfov'])]  # fov here = the whole frame's
    for v, im, hd, fov in outs:
        if max(im.size) > 1600: im.thumbnail((1600, 1600))
        o = os.path.join(OUT, f"{a.name}_{int(p['s']):05d}_{v}.jpg"); im.save(o, quality=90)
        poses.append(dict(id=os.path.basename(o)[:-4], view=v, s=p['s'], k=p['k'], X=p['X'], Y=p['Y'], heading=hd, fov=fov, rev=bool(p.get('rev')),
                          img=o, mapillary_id=p['id'], creator_username=p['user'], year=p['year'], licence='CC BY-SA 4.0', src_w=im0.size[0]))
    if i % 10 == 0: print(i, len(picks), flush=True)
old = []
pj = os.path.join(a.work, f'side_{a.name}.json')
if os.path.exists(pj): old = [x for x in json.load(open(pj)) if x['id'] not in {q['id'] for q in poses}]
json.dump(sorted(old + poses, key=lambda x: x['id']), open(pj, 'w'), ensure_ascii=False, indent=0)
print('crops', len(poses), '->', pj)
