"""Moves the gates of schools that stood in a neighbour's house, and takes guessed houses out of the way of a gate. Run after schools_data.py, off_lanes.py and tools/fill_yonghe.py; a second run changes nothing.

  <python with shapely> tools/blender/civic/gates_clear.py        writes data/civic/schools*.json and data_add/buildings.json (then tools/append_buildings.py)

Only GENERATED houses (a guess, see "bsrc") are cut: what is left of them keeps its place in the list. Houses with a source stay; there the gate steps aside.
"""
import json, math
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

ASIDE = {('s_r4648695', 0): (-1.07, -0.74, 3.8), ('s_r4648695', 2): (-1.45, 0.39, None), ('s_w360055530', 0): (-0.58, 0.55, None)}  # metres east and north, clear width: seen from the lane a post or the name wall stood in the house beside it
POSTS = {'s_r4648695': 'no photo; posts, because the name wall beside the gate would stand in the neighbouring house', 's_w255890709': 'no photo; posts, because the name wall beside the gate would stand in the neighbouring house'}
def main():
    gates = []
    for f in ('data/civic/schools.json', 'data/civic/schools_south.json'):
        s = open(f, encoding='utf-8').read()
        def put(a, b):
            nonlocal s
            for sep in ((',', ':'), (', ', ': ')):
                x, y = (json.dumps(v, separators=sep, ensure_ascii=False) for v in (a, b))
                if s.count(x) == 1: s = s.replace(x, y); return
            raise SystemExit('not found once: ' + json.dumps(a, ensure_ascii=False)[:200])
        for r in json.loads(s)['items']:
            for i, g in enumerate(r.get('gates') or []):
                m = ASIDE.get((r['slug'], i))
                if m and 'aside' not in g['where']['src']:
                    q = {**g, 'at': [round(g['at'][0] + m[0], 2), round(g['at'][1] + m[1], 2)], 'where': {**g['where'], 'how': 'estimate', 'src': g['where']['src'] + f', {math.hypot(*m[:2]):.1f} m aside: a neighbouring house stands there'}}
                    if m[2]: q['opening'] = {'v': m[2], 'how': 'estimate', 'src': 'as wide as the place between the houses allows'}
                    put(g, q); g = q; print(r['name'], 'gate', i, 'moved')
                gates.append((r['name'], g))
            if r['slug'] in POSTS and (r.get('look') or {}).get('gate', {}).get('v') != 'C':
                a = f'"slug":"{r["slug"]}"'; k = s.index(a); k = s.index('"at":[', k); assert 'look' not in r; s = s[:k] + '"look":' + json.dumps({'gate': {'v': 'C', 'how': 'estimate', 'src': POSTS[r['slug']]}}, ensure_ascii=False, separators=(',', ':')) + ',' + s[k:]; print(r['name'], 'gate with posts')
        open(f, 'w', encoding='utf-8').write(s)
    A = 'data_add/buildings.json'; d = json.load(open(A)); src = [t for k, t in d['bsrc'] for _ in range(k)]; B = [Polygon([(b[j], b[j + 1]) for j in range(1, len(b) - 1, 2)]).buffer(0) for b in d['buildings']]; T = STRtree(B); O = json.load(open('data/taipei_osm.json'))
    W = [LineString([(r[i] / 10, r[i + 1] / 10) for i in range(6, len(r) - 1, 2)]) for r in O['roads'] + O.get('alleys', []) if r[5] <= 0]; TW = STRtree(W); n = 0
    for name, g in gates:
        (x, y), h, w = g['at'], math.radians(g['az']), g['opening']['v'] / 2 + 1.5; e = LineString([(x, y), (x + math.sin(h) * 35, y + math.cos(h) * 35)]); to = min((Point(x, y).distance(W[j].intersection(e)) for j in TW.query(e) if W[j].intersects(e)), default=None)
        if to is None: continue
        way = LineString([(x, y), e.interpolate(to)]).buffer(w, cap_style='flat')
        for j in T.query(way):
            if 'GENERATED' not in src[j] or B[j].intersection(way).area < 0.5: continue
            rest = B[j].difference(way.buffer(0.01, join_style='mitre')); rest = max(getattr(rest, 'geoms', [rest]), key=lambda z: z.area).simplify(0.1); assert rest.area > 20, 'little is left of the house'
            p = [(round(a, 1), round(b, 1)) for a, b in rest.exterior.coords[:-1]]; old = d['buildings'][j]; p = p if Polygon(p).exterior.is_ccw == Polygon([(old[k], old[k + 1]) for k in range(1, len(old) - 1, 2)]).exterior.is_ccw else p[::-1]; d['buildings'][j] = [old[0], *[v for q in p for v in q]]; n += 1; print(name, 'house', d['after'] + int(j), f'{B[j].area:.0f} -> {rest.area:.0f} m2')
    if n: json.dump(d, open(A, 'w'), ensure_ascii=False, separators=(',', ':'))
if __name__ == '__main__': main()
