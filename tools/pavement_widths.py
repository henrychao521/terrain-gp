#!/usr/bin/env python3
"""Carriageway widths of 永和's two-way streets, ESTIMATED from the distance between the pavements, written into data/taipei_overrides.json.

  python3 -I tools/pavement_widths.py <58791.zip> <outlines of institutions, json> [--write]     then: python3 tools/taipei_overrides.py

Source: 人行道, 內政部國土管理署, 政府資料開放授權條款第1版, data.gov.tw/dataset/58791 (edition of June 2026, file SIDEWALK_202606, written 2026-06-24; the catalogue entry was last changed 2026-11-16): polygons of the pavements,
no width of a carriageway. OpenStreetMap has none there either, and New Taipei publishes none.

Every 5 m a line across the street finds the nearest pavement on both sides (up to 16 m); P10 is the 10th percentile of the distance between them. The same measure
on the two-way streets of Taipei that have an official width in data/taipei_overrides.json (tools/way_widths.py) lies above it: the median excess found there is
taken off, so the estimate has no bias against the official widths; what is left there is printed and is the error to expect. Rounded to 0.5 m.
Only two-way streets of class secondary to residential in 永和區 with pavements measured on both sides (4 samples or more, over a third of the length), without another
street beside them, and only where the estimate is a metre or more wider than what the street has. Never wider than the room between the outlines on both
sides (models/taipei/footprints.json, data/taipei.json, institutions and their grounds, corridors) less the pavements there. Lanes stay as they are.
"""
import collections, glob, json, math, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shapely
from shapely.strtree import STRtree
import taipei_overrides as ovr
from area import E0, N0, SX, SY, Y0
SOURCE = '人行道（內政部國土管理署，OGDL v1，data.gov.tw/dataset/58791，2026 年 6 月版 SIDEWALK_202606；目錄 2026-11-16 更新）'
ROOT = ovr.REPO; J = lambda p: json.load(open(os.path.join(ROOT, p), encoding='utf-8')); REACH = 16

def pavements(z, city):
    n = next(i for i in z.namelist() if city in i and 'TWD97' in i); out = []; box = shapely.box(-50, Y0 - 50, SX + 50, SY + 50)
    for f in json.loads(z.read(n))['features']:
        if f['geometry']:
            g = shapely.transform(shapely.force_2d(shapely.geometry.shape(f['geometry'])), lambda a: a - [E0, N0])
            if g.intersects(box): out += [p for p in shapely.get_parts(g.buffer(0)) if p.area > 2]
    return out
def line(r): return shapely.LineString(ovr._pts(r))
def rays(l, step=5, clear=8):  # points along the line, the unit normal there
    n = max(1, int(l.length // step))
    for k in range(n):
        s = (k + .5) * l.length / n
        if min(s, l.length - s) < clear: continue
        a, b, p = l.interpolate(s - 2), l.interpolate(s + 2), l.interpolate(s); d = math.hypot(b.x - a.x, b.y - a.y) or 1; yield p, (b.y - a.y) / d, -(b.x - a.x) / d
def first(p, nx, ny, G, t, m=REACH):
    r = shapely.LineString([p, (p.x + nx * m, p.y + ny * m)]); d = [p.distance(r.intersection(G[k])) for k in t.query(r, predicate='intersects')]; return min(d) if d else None
def gaps(l, G, t):
    v = []
    for p, nx, ny in rays(l):
        a, b = first(p, nx, ny, G, t), first(p, -nx, -ny, G, t)
        if a is not None and b is not None and min(a, b) > .8: v.append(a + b)
    return v
def alone(i, L, T, ix):  # no other street beside it
    return not any(ix[j] != i and L[ix[j]].intersection(L[i].buffer(6)).length > .5 * L[i].length for j in T.query(L[i].buffer(8)))
def outlines(extra):
    G = []; ring = lambda c: shapely.Polygon(c).buffer(0); flat = lambda b: ring([(b[k] / 10, b[k + 1] / 10) for k in range(1, len(b) - 1, 2)])
    F = J('models/taipei/footprints.json'); G += [(flat(b), 'tiles') for t in F['tiles'].values() for b in t['b']] + [(flat(b), 'civic model') for b in F['civic']] + [(ring([(b[k], b[k + 1]) for k in range(1, len(b) - 1, 2)]), 'taipei.json') for b in J('data/taipei.json')['buildings']]  # these in metres
    for it in json.load(open(extra, encoding='utf-8'))['items']: G += [(ring(c), 'institution ' + it['name']) for c in it.get('ground') or [] if len(c) > 2]
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/civic/*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        for it in d.get('items', []) if isinstance(d.get('items'), list) else []:
            if len(it.get('ring') or []) > 2: G.append((ring(it['ring']), 'civic ' + str(it.get('name'))))
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/corridors/*.json'))):
        for b in json.load(open(f, encoding='utf-8')).get('buildings', []):
            c = b.get('ring') or b.get('p') if isinstance(b, dict) else None
            if c and len(c) > 2: G.append((ring(c), 'corridor'))
    print('outlines', collections.Counter(k.split()[0] for _, k in G)); return [g for g, _ in G], [k for _, k in G]

def main():
    a = [q for q in sys.argv[1:] if q[:2] != '--']; z = zipfile.ZipFile(a[0]); osm = J('data/taipei_osm.json'); O = J('data/taipei_overrides.json')
    O['roads'] = [o for o in O['roads'] if 'dataset/58791' not in o.get('source', '')]; ovr.apply(osm, O, log=lambda *_: 0)  # as if this had not run yet
    R = osm['roads']; L = [line(r) if r[5] == 0 else None for r in R]; ix = [i for i, l in enumerate(L) if l is not None]; T = STRtree([L[i] for i in ix])
    ok = lambda i, v: len(v) >= 4 and len(v) * 5 >= .35 * L[i].length and alone(i, L, T, ix)
    P = pavements(z, '台北市'); t = STRtree(P); e = []
    for o in O['roads']:
        if 'width_m' not in o or 'pieces' in o: continue
        for i, r in enumerate(R):
            if ovr._matches(r, o) and not r[2]:
                v = gaps(L[i], P, t)
                if ok(i, v): e.append(float(np.percentile(v, 10)) - o['width_m'])
    e = np.array(e); off = round(float(np.median(e)), 1); print(f'Taipei: {len(e)} two-way streets with an official width; P10 above it by a median of {off} m; left after taking that off: 10-90 % {np.percentile(e - off, 10):+.1f} to {np.percentile(e - off, 90):+.1f} m, mean {np.mean(e - off):+.2f}')
    P = pavements(z, '新北市'); t = STRtree(P); G, kind = outlines(a[1]); tg = STRtree(G); Y = shapely.Polygon(J('tools/yonghe_outline.json')['ring']); out = []; capped = []; km = collections.Counter()
    for i in ix:
        r = R[i]
        if r[0] > 4 or r[2] or not Y.contains(L[i].interpolate(.5, normalized=True)): continue
        v = gaps(L[i], P, t); km['two-way'] += L[i].length
        if not ok(i, v): km['not measured'] += L[i].length; continue
        w = round((float(np.percentile(v, 10)) - off) * 2) / 2; room = 1e9; what = ''
        for p, nx, ny in rays(L[i], 5, 5):
            s = 0; k = ''
            for g in (1, -1):
                f = first(p, g * nx, g * ny, G, tg, 25)
                if f is None: s = None; break
                ray = shapely.LineString([p, (p.x + g * nx * f, p.y + g * ny * f)]); s += f - sum(ray.intersection(P[q]).length for q in t.query(ray, predicate='intersects'))
            if s is not None and s < room: room = s; what = (round(p.x), round(p.y))
        if room < w: capped.append((r[1], w, round(room, 1), what)); w = math.floor(room * 2) / 2
        km['measured'] += L[i].length
        if w >= r[4] / 10 + 1: out.append((i, w, float(np.percentile(v, 10)), len(v), room)); km['wider'] += L[i].length
    print({k: round(v / 1000, 1) for k, v in km.items()}, 'km; streets widened', len(out), '| limited by outlines', capped)
    new = [{'name': R[i][1], 'along': [list(p) for p in ovr._pts(R[i])], 'tol': 1.5, 'width_m': w, 'samples': n, 'source': SOURCE, 'note': f'推估：兩側人行道間距（第10百分位）{p:.1f} m 減 {off} m（在臺北市以官方路寬校正的中位偏差），非實測路寬；遊戲原 {R[i][4] / 10} m'} for i, w, p, n, _ in out]
    hits = [[j for j, r in enumerate(R) if ovr._matches(r, o)] for o in new]; assert all(h == [q[0]] for h, q in zip(hits, out)), [h for h, q in zip(hits, out) if h != [q[0]]]
    by = collections.defaultdict(list)
    for i, w, p, n, room in out: by[R[i][1]].append((R[i][4] / 10, w))
    for n, v in by.items(): print('  ', n, sorted(set(v)))
    # what the wider carriageways touch
    C = STRtree(G); hit = collections.Counter()
    for i, w, *_ in out:
        s = L[i].buffer(w / 2, cap_style='flat')
        for j in C.query(s, predicate='intersects'):
            q = G[j].intersection(s)
            if q.area > .5: old = G[j].intersection(L[i].buffer(R[i][4] / 20, cap_style='flat')).area; hit[kind[j].split()[0], R[i][1], 'on the old one too' if old > .5 else 'new', round(q.area, 1), round(old, 1), round(q.centroid.x), round(q.centroid.y), round(G[j].area)] += 1
    print('outlines on the new carriageways (over 0.5 m2)', dict(hit)); print('road indexes', [q[0] for q in out])
    if '--write' in sys.argv:
        O['roads'] += new; s = json.dumps(O, ensure_ascii=False)
        head, body = {k: v for k, v in O.items() if k != 'roads'}, O['roads']
        with open(os.path.join(ROOT, 'data/taipei_overrides.json'), 'w', encoding='utf-8') as f:
            f.write(json.dumps(head, ensure_ascii=False)[:-1] + ', "roads": [\n' + ',\n'.join(json.dumps(o, ensure_ascii=False) for o in body) + '\n]\n}\n')

if __name__ == '__main__': main()
