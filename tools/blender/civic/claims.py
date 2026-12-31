"""Outlines, and which of the game's ordinary buildings an institution replaces.

  <python with osmium and pyproj> tools/blender/civic/claims.py outline --pbf taiwan.osm.pbf --out new.json r206817 w368582924 ...
        cuts outlines out of OpenStreetMap once: [{"id", "ring", "holes", "tags"}, ...] in the frame of data/taipei.json, for pasting into a data file
  python3 tools/blender/build_civic.py prep --dump DIR      (uses the rest of this file) writes data/civic/claims.json and the "civic" list of models/taipei/footprints.json

claims.json: {"buildings": {key: {slug, area, h, c, t}}, "landmarks": {name: slug}}. A key is tp:<index in data/taipei.json>, a corridor id or an ov: id, as in
data/street_facts. Area, height and centre are the building's fingerprint: build_tile.py stops when the key no longer names the same building. t: the scenery tile that draws it; t2: the other one, when its centre lies on the line between two tiles and both draw it.
"""
import json, math, os, sys
if __package__: from .core import REPO, area, ccw, centre, grow, pip
else: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from civic.core import REPO, area, ccw, centre, grow, pip

GROW, SHARE = 0.8, 0.5  # metres the outline is widened by, and how much of a building must lie inside it to be taken over

def share_in(ring, shapes, step=None):
    """how much of ring's area lies inside any of the shapes [(outline, holes)]: sampled on a grid"""
    x0, x1, y0, y1 = min(p[0] for p in ring), max(p[0] for p in ring), min(p[1] for p in ring), max(p[1] for p in ring); s = step or max(0.4, min(2.5, math.sqrt(abs(area(ring))) / 24)); n = k = 0
    y = y0 + s / 2
    while y < y1:
        x = x0 + s / 2
        while x < x1:
            if pip(x, y, ring): n += 1; k += any(pip(x, y, o) and not any(pip(x, y, h) for h in hs) for o, hs in shapes)
            x += s
        y += s
    return k / n if n else 0.0
def outlines(rec):
    """the outlines of a record that stand for buildings: the main ring and every part with "role": "building" """
    c = rec.get('claims') or {}
    if c.get('by') == 'none': return []
    return [(ccw(q['ring']), [ccw(h) for h in q.get('holes') or []]) for q in [rec] * bool(rec.get('ring')) + [p for p in rec.get('parts') or [] if p.get('role') == 'building']]

def load_dumps(d):
    """{key: (ring as in the data, height, final ring or None, scenery tile, a second one)} of every ordinary building, from TGP_DUMP files of build_tile.py for the whole map"""
    B = {}; fs = sorted(f for f in os.listdir(d) if f.startswith('t_') and f.endswith('.json'))
    for f in fs:
        for b in json.load(open(os.path.join(d, f)))['buildings']: k = b.get('id') or f"tp:{b['bid']}"; B[k] = ([tuple(p) for p in b['ring0']], b['h'], None if b.get('dropped') else [tuple(p) for p in b['ring']], B[k][3] if k in B else f[:-5], f[:-5] if k in B else None)
    return B, len(fs)
def fingerprint(ring, h): r = ccw(ring); c = centre(r); return {'area': round(area(r), 1), 'h': round(h, 1), 'c': [round(c[0], 1), round(c[1], 1)]}
def same(f, ring, h): g = fingerprint(ring, h); return abs(g['area'] - f['area']) < 1 and abs(g['h'] - f['h']) < 0.15 and math.dist(g['c'], f['c']) < 0.5

def find(recs, B):
    """-> claims.json. Two institutions wanting one building is an error, not a choice."""
    cells = {}
    for k, (r, h, *_) in B.items():
        xs, ys = [p[0] for p in r], [p[1] for p in r]
        for i in range(int(min(xs) // 50), int(max(xs) // 50) + 1):
            for j in range(int(min(ys) // 50), int(max(ys) // 50) + 1): cells.setdefault((i, j), set()).add(k)
    out, lms, near = {}, {}, {}
    for rec in recs:
        c = rec.get('claims') or {}; mine = {}; close = []
        for ring, holes in outlines(rec):
            g = [(grow(ring, GROW), [grow(h, -GROW) for h in holes if abs(area(h)) > 25])]; xs, ys = [p[0] for p in ring], [p[1] for p in ring]
            for k in set().union(*(cells.get((i, j), set()) for i in range(int(min(xs) // 50) - 1, int(max(xs) // 50) + 2) for j in range(int(min(ys) // 50) - 1, int(max(ys) // 50) + 2))):
                s = share_in(ccw(B[k][0]), g); mine[k] = max(mine.get(k, 0), s)
        take = {k for k, s in mine.items() if s >= c.get('min_overlap', SHARE)} | set(c.get('also') or [])
        take -= set(c.get('not') or [])
        for k in sorted(take):
            if k not in B: raise SystemExit(f"{rec['slug']}: no building {k}")
            if k in out: raise SystemExit(f"{k} is wanted by {out[k]['slug']} and {rec['slug']}")
            out[k] = {'slug': rec['slug'], **fingerprint(B[k][0], B[k][1]), 't': B[k][3], **({'t2': B[k][4]} if B[k][4] else {})}
        close = sorted((k, round(s, 2)) for k, s in mine.items() if k not in take and s > 0.12)
        if close: near[rec['slug']] = close  # partly inside and left standing: for a look
        for n in c.get('landmarks') or []: lms[n] = rec['slug']
    return {'note': 'Written by tools/blender/build_civic.py prep; do not edit.', 'buildings': out, 'landmarks': lms}, near

# ---------- outlines as colliders
def road_segments(x0, x1, y0, y1, O):
    S = []
    for r, least in [*((r, 3.6) for r in O['roads']), *((r, 1.5) for r in O.get('alleys', []))]:  # alleys: the named lanes of 永和, streets too, as wide as they are
        if r[5] > 0 or r[0] > 5: continue
        p = [(r[6 + 2 * i] / 10, r[7 + 2 * i] / 10) for i in range((len(r) - 6) // 2)]
        for a, b in zip(p, p[1:]):
            if min(a[0], b[0]) < x1 and max(a[0], b[0]) > x0 and min(a[1], b[1]) < y1 and max(a[1], b[1]) > y0: S.append((a, b, max(r[4] / 20, least)))
    return S
def clear_roads(ring, S):
    """corners standing in a carriageway are moved to its edge, as build_tile.py does with every ordinary building"""
    out = [list(p) for p in ring]; cx, cy = centre(ring)
    for _ in range(2):
        for v in out:
            for (ax, ay), (bx, by), half in S:
                dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy or 1; f = min(1, max(0, ((v[0] - ax) * dx + (v[1] - ay) * dy) / l2)); px, py = ax + dx * f, ay + dy * f; d = math.hypot(v[0] - px, v[1] - py)
                if d >= half: continue
                ln = math.sqrt(l2); nx, ny = -dy / ln, dx / ln; sd = 1 if (cx - ax) * nx + (cy - ay) * ny >= 0 else -1
                v[0], v[1] = (px + nx * sd * half, py + ny * sd * half) if 0 < f < 1 or d < 1e-3 else (px + (v[0] - px) / d * half, py + (v[1] - py) / d * half)
    return [tuple(p) for p in out]
def in_landmark(O): L = [ccw([(l['p'][2 * i] / 10, l['p'][2 * i + 1] / 10) for i in range(len(l['p']) // 2)]) for l in O['landmarks']]; return lambda p: any(pip(*p, r) for r in L)
def colliders(rec, B, O, solids):
    """[[height dm, x, y, ...], ...] for the "civic" list of footprints.json: outlines no ordinary building stands for, and what the model itself says is solid (Kit.solid)"""
    lm = in_landmark(O); out = []; c = rec.get('claims') or {}
    # an institution that replaces a landmark of the game, or says "solid": its outline is a building too. The game keeps no footprint of landmarks: without this trees and parked cars stood inside the model
    for ring, _ in outlines({**rec, 'claims': None} if c.get('by') == 'none' and (c.get('landmarks') or c.get('solid')) else rec):
        x0, x1, y0, y1 = min(p[0] for p in ring), max(p[0] for p in ring), min(p[1] for p in ring), max(p[1] for p in ring)
        have = [(b[2], []) for b in B.values() if b[2] and x0 - 60 < b[2][0][0] < x1 + 60 and y0 - 60 < b[2][0][1] < y1 + 60 and not lm((sum(p[0] for p in b[2]) / len(b[2]), sum(p[1] for p in b[2]) / len(b[2])))]
        if share_in(ring, have) < 0.99: out.append((rec.get('_top', 10), ring))
    out += solids; S = road_segments(min(p[0] for _, r in out for p in r) - 30, max(p[0] for _, r in out for p in r) + 30, min(p[1] for _, r in out for p in r) - 30, max(p[1] for _, r in out for p in r) + 30, O) if out else []
    return [[round(h * 10)] + [round(v * 10) for p in clear_roads(ccw(r), S) for v in p] for h, r in out]

# ---------- outlines out of OpenStreetMap
def outline(pbf, ids):
    import osmium; from pyproj import Transformer
    T = Transformer.from_crs(4326, 3826, always_xy=True); want = set(ids); got = {}
    def loc(R): x, y = T.transform([n.lon for n in R], [n.lat for n in R]); q = [(round(a - 299000, 2), round(b - 2766400, 2)) for a, b in zip(x, y)]; return q[:-1] if q[0] == q[-1] else q
    class H(osmium.SimpleHandler):
        def area(s, a):
            i = ('w' if a.from_way() else 'r') + str(a.orig_id())
            if i not in want: return
            R = [(ccw(loc(r)), [ccw(loc(h)) for h in a.inner_rings(r)]) for r in a.outer_rings()]
            keep = {t.k: t.v for t in a.tags if t.k in ('name', 'height', 'min_height', 'start_date', 'barrier') or t.k.startswith(('building', 'roof'))}
            for k, (r, hs) in enumerate(sorted(R, key=lambda q: -area(q[0]))): got[i + (f'#{k}' if k else '')] = {'id': i + (f'#{k}' if k else ''), 'ring': r, 'holes': hs, 'tags': keep}
        def way(s, w):  # open lines: walls, fences
            i = f'w{w.id}'
            if i in want and not w.is_closed(): got[i] = {'id': i, 'line': loc(w.nodes), 'tags': {t.k: t.v for t in w.tags if t.k in ('barrier', 'height', 'name')}}
    H().apply_file(pbf, locations=True); miss = want - {k.split('#')[0] for k in got}
    if miss: print('not found:', sorted(miss), file=sys.stderr)
    return [got[k] for k in sorted(got, key=lambda k: ids.index(k.split('#')[0]))]
if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('cmd', choices=['outline']); ap.add_argument('--pbf', required=True); ap.add_argument('--out', required=True); ap.add_argument('ids', nargs='+'); a = ap.parse_args()
    r = outline(a.pbf, a.ids); json.dump(r, open(a.out, 'w'), ensure_ascii=False, indent=1); print('wrote', a.out, len(r), 'outlines')
