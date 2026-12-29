#!/usr/bin/env python3
"""Positions of the street photos we hold, for place.py and real.py.

  python3 tools/streetview/ruler/place_db.py --raw meta_raw.json [more.json ...] --photos THUMB_DIR --pairs DIR/pairs.json --out meta.json

--raw: Mapillary image records (a list, or {"data": [...]}) with id, computed_geometry, computed_compass_angle, is_pano,
camera_type, sequence, captured_at. Kept: the photos present in THUMB_DIR as <id>.jpg plus the photos of the test set.
X, Y are metres east / north of TWD97 E 299000 / N 2766400, like everything else here. No signed URL is copied.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import mapillary_pick as MP
ap = argparse.ArgumentParser(); ap.add_argument('--raw', nargs='+', required=True); ap.add_argument('--photos', required=True); ap.add_argument('--pairs', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
want = {f[:-4] for f in os.listdir(a.photos) if f.endswith('.jpg')}
want |= {str(q['mapillary_id']) for q in json.load(open(a.pairs))}
M = {}
for f in a.raw:
    R = json.load(open(f))
    for r in (R['data'] if isinstance(R, dict) else R):
        i = str(r['id']); g = (r.get('computed_geometry') or r.get('geometry') or {}).get('coordinates')
        if i not in want or i in M or not g: continue
        E, N = MP.wgs84_to_epsg3826(g[0], g[1]); h = r.get('computed_compass_angle'); h = r.get('compass_angle') or 0 if h is None else h
        M[i] = dict(X=round(float(np.ravel(E)[0]) - 299000, 2), Y=round(float(np.ravel(N)[0]) - 2766400, 2), h=round(float(h) % 360, 1), pano=bool(r.get('is_pano')), cam=r.get('camera_type'), seq=r.get('sequence'), t=r.get('captured_at'), comp=bool(r.get('computed_geometry')))
json.dump(M, open(a.out, 'w')); print('photos wanted', len(want), 'with a position', len(M), 'panoramas', sum(m['pano'] for m in M.values()))
