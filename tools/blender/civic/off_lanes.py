"""Cuts walls and school buildings that lie on a street or a named lane (lists "roads" and "alleys" of data/taipei_osm.json) back to its edge, in records that exist already.

  <python with shapely> tools/blender/civic/off_lanes.py data/civic/schools.json [more files]        X 868..4924, Y < 1890 only (永和區 and the strip): the lanes are there

Only the "line" of a wall and the "ring" (with "see" and "sides") of a part change, as text in their place; everything else of the file stays as it is. A piece under 1.5 m of wall is dropped into its neighbour's gap.
"""
import json, sys
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

O = json.load(open('data/taipei_osm.json')); MORE = {'s_r4648687': 0.7}  # metres more off the streets: sunshades stand out of the wall there
W = [LineString([(r[i] / 10, r[i + 1] / 10) for i in range(6, len(r) - 1, 2)]).buffer(max(r[4] / 20, m) - d) for L, m, d in ((O['roads'], 3.6, 0.3), (O.get('alleys', []), 1.0, -0.1)) for r in L if len(r) > 9 and r[5] <= 0]; T = STRtree(W)
R = lambda P: [[round(x, 2), round(y, 2)] for x, y in P]
def near(g): return unary_union([W[j] for j in T.query(g)])
for f in sys.argv[1:]:
    s = open(f, encoding='utf-8').read(); n = 0
    for r in json.loads(s)['items']:
        if not (r['at'][1] < 0 or 868 < r['at'][0] < 4924 and r['at'][1] < 1890): continue
        for key, L in (('line', r.get('walls', [])), ('ring', [p for p in r.get('parts', []) if p.get('role') == 'building'])):
            for q in L:
                old = q[key]; g = (LineString(old) if key == 'line' else Polygon(old).buffer(0)); w = near(g); w = w.buffer(MORE.get(r['slug'], 0)) if key == 'ring' and not w.is_empty else w; c = g.intersection(w)
                if (c.length < 0.1 if key == 'line' else c.area < 0.3): continue
                rest = g.difference(w); rest = max(getattr(rest, 'geoms', [rest]), key=lambda z: z.length if key == 'line' else z.area)
                if key == 'line': new = R(rest.simplify(0.05).coords); new = new if LineString(old).project(Point(new[0])) <= LineString(old).project(Point(new[-1])) else new[::-1]
                else: p = Polygon(rest.exterior).simplify(0.1); new = R(p.exterior.coords)[:-1]; new = new if Polygon(old).exterior.is_ccw == p.exterior.is_ccw else new[::-1]
                z = {**q, key: new}
                if key == 'ring':  # "see" and "sides" have one sign per wall ("see" after an s): from the old wall each new one lies on
                    E = [LineString([a, b]) for a, b in zip(old, old[1:] + old[:1])]; at = [min(range(len(E)), key=lambda i: E[i].distance(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))) for a, b in zip(new, new[1:] + new[:1])]
                    if 'see' in q: z['see'] = 's' + ''.join(q['see'].lstrip('s')[k] for k in at)
                    if 'sides' in q: z['sides'] = ''.join(q['sides'][k] for k in at)
                for sep in ((', ', ': '), (',', ':')):
                    a, b = (json.dumps(v, separators=sep, ensure_ascii=False) for v in (q, z))
                    if s.count(a) == 1: s = s.replace(a, b); n += 1; print(r['name'], key, f'{c.length:.1f} m' if key == 'line' else f'{c.area:.1f} of {g.area:.0f} m2'); break
                else: print('NOT FOUND ONCE', r['name'], key)
    open(f, 'w', encoding='utf-8').write(s); print(f, n, 'cut')
