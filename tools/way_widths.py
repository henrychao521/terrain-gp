"""Carriageway widths of the enlarged part of the Taipei map from the official road layers, written into data/taipei_overrides.json.

  JZ_REF=<ref dir> python3 tools/way_widths.py <ids> [--dry]     then: python3 tools/taipei_overrides.py

ids: the file prep_taipei_osm.py wrote (IDS=<file>), of the same build: it knows which ways have no lanes tag.

OSM carries the number of lanes for some streets and a width for almost none, so prep_taipei_osm.py has to guess (lanes x 3.2 m,
2 to 4 lanes by class where there is no tag). This measures instead, the way tools/streetview/road_widths.py does along a
circuit, but for every surface street of class trunk to tertiary outside the old rectangle. Official layers under ref/raw/
(ref/SOURCES.md; Taipei City, 政府資料開放授權條款第1版): road8m/8mroadup/Road.shp (road reserve polygons, surveyed 2014-2016) and
sidewalk/TP_SIDEWORK.json (pavements).

Every 25 m a line across the street is cut by the reserve, the pavements are taken out, and the distance from the OSM way to the
kerb on its right is the half width; its left side may not be closer to a kerb either. A way is taken to run in the middle of its
carriageway. The dividers of the big boulevards are in neither layer. What limits a carriageway there is
  - the next carriageway beside it (ways of data/taipei_osm.json): 0.6 m stay free between the two
  - the trees of the city's inventory that stand between them: 0.8 m from the trunk
An inner carriageway with no kerb within 10 m is left alone. The narrowest sample counts for kerbs and carriageways, the 10th percentile for trees (some positions are off by metres). Only ways
with four samples or more, only widening, only by a metre or more; at most 18 m one-way and 24 m two-way. The number of lanes
is changed only where OSM has none and the new width has room for more: that number is a guess from the width.
"""
import json, math, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from area import E0, N0, SX, SY, OLD_SX, OLD_SY
import taipei_overrides as ovr
import numpy as np, shapefile, shapely
from shapely.geometry import shape, LineString
from shapely.strtree import STRtree

REF = os.environ.get('JZ_REF', os.path.join(ovr.REPO, 'ref'))
SOURCE = '臺北市寬度超過8公尺道路GIS圖資＋人行道範圍圖（OGDL v1），tools/way_widths.py'
STEP, GAP, TREE, CAP = 25, 0.6, 0.8, (24.0, 18.0)  # CAP: two-way, one-way
INNER = 10  # no kerb this close: a carriageway between two others, whose dividers nobody has measured


def layer(recs):
    box = shapely.box(-100, -100, SX + 100, SY + 100); out = []
    for geo in recs:
        g = shapely.transform(shapely.force_2d(shape(geo)), lambda a: a - [E0, N0])
        if g.intersects(box): out.append(g.buffer(0))
    return out


def main():
    untagged = set(json.load(open(sys.argv[1]))['no lanes tag']); osm = json.load(open(ovr.OSM)); D = json.load(open(ovr.OVR)); D['roads'] = [o for o in D['roads'] if o['source'] != SOURCE]; ovr.apply(osm, D, log=lambda *a: None)
    res = layer(sr.shape.__geo_interface__ for sr in shapefile.Reader(os.path.join(REF, 'raw/road8m/8mroadup/Road.shp'), encoding='utf-8').iterShapeRecords())
    walk = layer({'type': f['geometry']['type'], 'coordinates': f['geometry']['coordinates']} for f in json.load(open(os.path.join(REF, 'raw/sidewalk/TP_SIDEWORK.json')))['features'])
    rt, wt = STRtree(res), STRtree(walk); print('reserves', len(res), 'pavements', len(walk))
    R = [r for r in osm['roads']]; L = [LineString(ovr._pts(r)) for r in R]; lt = STRtree(L); W = [r[4] / 10 for r in R]
    trees = np.array([[t[0] / 10, t[1] / 10] for t in osm['trees'] if t[2:] != [1, 0, 90]]); tt = STRtree(shapely.points(trees))
    M = {}
    for i, r in enumerate(R):
        if r[5] or r[0] > 3 or not r[1] or any(x <= OLD_SX and y <= OLD_SY for x, y in ovr._pts(r)) or L[i].length < 15: continue
        n = max(4, int(L[i].length // STEP)) if L[i].length >= 60 else max(1, int(L[i].length // 15)); S = []
        for k in range(n):
            s = (k + 0.5) * L[i].length / n; a, b, P = L[i].interpolate(max(0, s - 2)), L[i].interpolate(min(L[i].length, s + 2)), L[i].interpolate(s)
            d = math.hypot(b.x - a.x, b.y - a.y) or 1; tx, ty = (b.x - a.x) / d, (b.y - a.y) / d  # along; the left normal is (-ty, tx)
            off = lambda q: (q[1] - P.y) * tx - (q[0] - P.x) * ty
            cut = LineString([(P.x + ty * 45, P.y - tx * 45), (P.x - ty * 45, P.y + tx * 45)])
            own = [res[q] for q in rt.query(P.buffer(1)) if res[q].distance(P) < 1]
            if not own: continue
            seg = cut.intersection(shapely.union_all(own)); near = [walk[q] for q in wt.query(seg.buffer(1))]
            if near: seg = seg.difference(shapely.union_all(near))
            seg = sorted((p for p in shapely.get_parts(seg) if p.length > 0), key=lambda p: p.distance(P))
            if not seg or seg[0].distance(P) > 0.5: continue
            lo, hi = sorted((off(seg[0].coords[0]), off(seg[0].coords[-1]))); side = [[], []]
            for q in lt.query(cut):
                if q == i or R[q][5]: continue
                for x in shapely.get_parts(cut.intersection(L[q])):
                    if x.geom_type != 'Point': continue
                    j = L[q].project(x); u, v = L[q].interpolate(max(0, j - 1)), L[q].interpolate(min(L[q].length, j + 1))
                    if abs((v.x - u.x) * tx + (v.y - u.y) * ty) < 0.95 * math.hypot(v.x - u.x, v.y - u.y): continue  # a crossing street
                    o = off((x.x, x.y)); side[o < 0].append((abs(o), int(q)))
            t = [1e9, 1e9]
            for q in map(int, tt.query(P.buffer(24))):
                o = float(off(trees[q])); al = (trees[q][0] - P.x) * tx + (trees[q][1] - P.y) * ty
                if abs(al) < STEP / 2 + 1 and 1.5 < abs(o) < 20: t[o < 0] = min(t[o < 0], abs(o))
            S.append((hi, -lo, side, t))
        if len(S) >= 4: M[i] = S
    kerb = {i: min(min(s[0], s[1]) for s in S) for i, S in M.items()}
    tree = {i: min(float(np.percentile([min(s[3][q], 99) for s in S], 10)) for q in (0, 1)) - TREE for i, S in M.items()}
    new = dict()
    for turn in (0, 1):  # first everybody up to the middle between two ways, then what the neighbour left over
        for i, S in M.items():
            hw = min(kerb[i] - 0.2, tree[i], CAP[R[i][2]] / 2)
            for s in S:
                for sd in s[2]:
                    for d, q in sd: hw = min(hw, d - W[q] / 2 - GAP, *([d / 2 - GAP / 2] if not turn else []))
            if kerb[i] > INNER: continue
            w = math.floor(4 * hw) / 2
            if w >= W[i] + (1 if i not in new else 0.5): W[i] = new[i] = w
    if '--why' in sys.argv:  # what holds each way back
        for i, S in M.items():
            q = lambda v: ' '.join(f'{x:.0f}' for x in np.percentile(v, [0, 10, 50]))
            print(i, R[i][1], R[i][2], f'{L[i].length:.0f} m, lanes {R[i][3]}, {R[i][4] / 10} -> {W[i]} | right kerb', q([s[1] for s in S]), '| left', q([s[0] for s in S]), '| tree', round(tree[i] + TREE, 1), '| next way', q([min([d - W[k] / 2 for sd in s[2] for d, k in sd] or [99]) for s in S]))
    out = []
    for i, w in sorted(new.items()):
        r = R[i]; one = r[2]; o = {'name': r[1], 'along': [list(p) for p in ovr._pts(r)], 'tol': 1.5, 'width_m': w, 'samples': len(M[i]), 'source': SOURCE, 'note': f'遊戲原 {r[4] / 10} m'}
        if i in untagged:
            m = int((w - (1.5 if one else 3)) / 3.2)
            if not one: m -= m % 2
            if m > r[3]: o['lanes'] = m; o['note'] += f'；車道數 {r[3]} → {m} 是由寬度推估'
        out.append(o)
    c = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
    for i in M: e = c[R[i][1]]; e[0] += 1; e[1] += L[i].length; e[2] += L[i].length * R[i][4] / 10; e[3] += L[i].length * W[i]
    for n, e in sorted(c.items(), key=lambda x: -x[1][1])[:60]: print(f'  {n}: {e[0]} ways {e[1]:.0f} m, mean width {e[2] / e[1]:.1f} -> {e[3] / e[1]:.1f}')
    print('ways measured', len(M), 'of', sum(1 for r in R if not r[5] and r[0] <= 3 and not all(x <= OLD_SX and y <= OLD_SY for x, y in ovr._pts(r))), 'widened', len(out), 'lanes changed', sum('lanes' in o for o in out))
    if '--dry' in sys.argv: return
    D['roads'] += out; body = json.dumps(dict(D, roads=[]), ensure_ascii=False, indent=1)
    with open(ovr.OVR, 'w') as f:  # one road a line: the file has hundreds
        f.write(body.replace('"roads": []', '"roads": [\n' + ',\n'.join(json.dumps(o, ensure_ascii=False) for o in D['roads']) + '\n]') + '\n')
    print('wrote', ovr.OVR, os.path.getsize(ovr.OVR) // 1024, 'KB')


if __name__ == '__main__': main()
