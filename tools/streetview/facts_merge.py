"""Attach what the vision model read from street photos (tools/colab/sv_vlm_job.py kinds "xsec" and "facade") to the track and to
the corridor buildings.

  python3 tools/streetview/facts_merge.py <side_<name>.json> <model.jsonl> <corridor.json> <track.json> <out facts.json> [<xsec.json for the game>]

Every frontage entry and every sign carries a horizontal position in the photo; with the camera pose that is a bearing, and the
first corridor footprint the ray meets is the building it belongs to. Several photos see the same building: categorical facts are
decided by weighted vote, floors by weighted median, signs are merged by text. Only facts are written (no pixels), so the output
may be committed; the photos themselves stay out of the repository (Mapillary, CC BY-SA 4.0).
"""
import json, math, sys, collections, statistics
poses = {p['id']: p for p in json.load(open(sys.argv[1]))}
res = {}
for l in open(sys.argv[2]):
    r = json.loads(l)
    if r.get('parsed'): res[r['id']] = r['parsed']
corr = json.load(open(sys.argv[3])); track = json.load(open(sys.argv[4])); OUT = sys.argv[5]
B = [(b['id'], [tuple(p) for p in b['ring']]) for b in corr['buildings']]
BB = [(min(x for x, _ in r), min(y for _, y in r), max(x for x, _ in r), max(y for _, y in r)) for _, r in B]
META = {b['id']: b for b in corr['buildings']}

def bearing(p, x):
    v = p['view']; x = min(1, max(0, float(x)))
    if v in ('L', 'R', 'F'): fov, xf = p['fov'], x
    else:
        fov = p['fov'] or 90; left_part = (v == 'DL') != bool(p.get('rev')); xf = x * 0.55 if left_part else 0.45 + x * 0.55
        if v == 'D': xf = x
    return (p['heading'] + math.degrees(math.atan((xf - 0.5) * 2 * math.tan(math.radians(min(fov, 150)) / 2)))) % 360

def cast(X, Y, brg, reach=90):
    dx, dy = math.sin(math.radians(brg)), math.cos(math.radians(brg)); best = None
    for bi, (bid, ring) in enumerate(B):
        x0, y0, x1, y1 = BB[bi]
        if x1 < min(X, X + dx * reach) or x0 > max(X, X + dx * reach) or y1 < min(Y, Y + dy * reach) or y0 > max(Y, Y + dy * reach): continue
        n = len(ring)
        for i in range(n):
            (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]; ex, ey = bx - ax, by - ay; den = dx * ey - dy * ex
            if abs(den) < 1e-9: continue
            t = ((ax - X) * ey - (ay - Y) * ex) / den; u = ((ax - X) * dy - (ay - Y) * dx) / den
            if 0 < t < reach and 0 <= u <= 1 and (best is None or t < best[0]): best = (t, bid, i, u, X + dx * t, Y + dy * t)
    return best

def norm(t): return ''.join(ch for ch in str(t) if not ch.isspace()).strip('.,:;|-_')
def vote(pairs, skip=('unclear', '', None)):
    c = collections.Counter()
    for v, w in pairs:
        if v not in skip: c[v] += w
    if not c: return None, 0
    (v, w), tot = c.most_common(1)[0], sum(c.values()); return v, round(w / tot, 2)
def wmedian(pairs):
    pairs = sorted((v, w) for v, w in pairs if isinstance(v, (int, float)) and v > 0)
    if not pairs: return None
    half, acc = sum(w for _, w in pairs) / 2, 0
    for v, w in pairs:
        acc += w
        if acc >= half: return v

obs = collections.defaultdict(list); miss = collections.Counter(); xs = []
for pid, d in res.items():
    p = poses.get(pid)
    if not p: continue
    conf = d.get('confidence') if isinstance(d.get('confidence'), (int, float)) else 0.5
    if p['view'] in ('D', 'F'):
        if 'left_edge' in d: xs.append((p['s'], bool(p.get('rev')), d, conf))
        continue
    for f in d.get('frontage') or []:
        if not isinstance(f, dict) or 'x' not in f: continue
        h = cast(p['X'], p['Y'], bearing(p, f['x']))
        if not h: miss['frontage_no_hit'] += 1; continue
        obs[h[1]].append((f, conf / (1 + h[0] / 30), p['view'], pid))

out_b = {}
for bid, o in obs.items():
    e = {'n_obs': len(o), 'views': sorted({v for _, _, v, _ in o})}
    for k in ('kind', 'material', 'windows', 'arcade', 'ground_floor', 'roof'):
        e[k], e[k + '_agree'] = vote([(f.get(k), w) for f, w, _, _ in o])
    e['floors'] = wmedian([(f.get('floors'), w) for f, w, _, _ in o]); e['floors_permit'] = META[bid].get('floors')
    cols = sorted(((w, f['colour']) for f, w, _, _ in o if isinstance(f.get('colour'), str) and f['colour'].startswith('#') and len(f['colour']) == 7), reverse=True)
    if cols:  # weighted mean in RGB of the observations that agree on the material
        tw = sum(w for w, _ in cols); e['colour'] = '#' + ''.join(f"{round(sum(w * int(c[i:i + 2], 16) for w, c in cols) / tw):02x}" for i in (1, 3, 5))
    names = [norm(f.get('name')) for f, _, _, _ in o if norm(f.get('name'))]
    if names: e['name'] = collections.Counter(names).most_common(1)[0][0]
    out_b[bid] = e
# Signs: one ray from a forward-looking photo is a poor fix, so the same text seen from two or more places is located by
# intersecting the bearings (least squares) and then snapped to the nearest footprint edge; a sign seen once keeps its ray hit.
import re
NOT_SHOP = re.compile(r'禁止|專用道|請勿|不闖|限速|單行|停車|公車|站牌|慢行|施工|^[A-Z0-9]{2,4}-[A-Z0-9]{2,4}$|^[\dP\W]+$|Rd\.|St\.|Sec\.|^.{1,6}[路街]$|^.{1,6}[路街][一二三四五六]段|^[A-Za-z]{1,4}$')
def nearest_edge(x, y, lim=14):
    best = None
    for bi, (bid, ring) in enumerate(B):
        x0, y0, x1, y1 = BB[bi]
        if x < x0 - lim or x > x1 + lim or y < y0 - lim or y > y1 + lim: continue
        n = len(ring)
        for i in range(n):
            (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]; ex, ey = bx - ax, by - ay; L2 = ex * ex + ey * ey
            if L2 < 1: continue
            u = min(1, max(0, ((x - ax) * ex + (y - ay) * ey) / L2)); d = math.hypot(ax + ex * u - x, ay + ey * u - y)
            if d < lim and (best is None or d < best[0]): best = (d, bid, i, u, ax + ex * u, ay + ey * u)
    return best
def triangulate(g):
    """Least-squares meeting point of the bearings; None unless the cameras are spread and every ray points at it."""
    cams = {(round(s['_cx']), round(s['_cy'])) for s in g}
    if len(cams) < 2 or max(math.hypot(a[0] - b[0], a[1] - b[1]) for a in cams for b in cams) < 8: return None
    A = [[0, 0], [0, 0]]; bv = [0, 0]
    for s in g:
        dx, dy = math.sin(math.radians(s['_brg'])), math.cos(math.radians(s['_brg'])); m = [[1 - dx * dx, -dx * dy], [-dx * dy, 1 - dy * dy]]
        for i in (0, 1):
            for j in (0, 1): A[i][j] += m[i][j]
            bv[i] += m[i][0] * s['_cx'] + m[i][1] * s['_cy']
    det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    if abs(det) < 1e-3: return None
    x = (bv[0] * A[1][1] - bv[1] * A[0][1]) / det; y = (A[0][0] * bv[1] - A[1][0] * bv[0]) / det; res = 0
    for s in g:
        dx, dy = math.sin(math.radians(s['_brg'])), math.cos(math.radians(s['_brg'])); t = (x - s['_cx']) * dx + (y - s['_cy']) * dy
        if t < 2 or t > 110: return None
        res = max(res, abs((x - s['_cx']) * dy - (y - s['_cy']) * dx))
    return (x, y, res) if res < 5 else None
allobs = []
for pid, d in res.items():
    p = poses.get(pid)
    if not p or p['view'] in ('D', 'F'): continue
    conf = d.get('confidence') if isinstance(d.get('confidence'), (int, float)) else 0.5
    for s in d.get('signs') or []:
        if not isinstance(s, dict) or 'x' not in s: continue
        t = norm(s.get('text'))
        if len(t) < 2 or NOT_SHOP.search(t): miss['sign_not_shop'] += 1; continue
        try: brg = bearing(p, s['x'])
        except (TypeError, ValueError): continue
        allobs.append(dict(s, text=t, _w=conf, _cx=p['X'], _cy=p['Y'], _brg=brg, _s=p['s'], _src=pid))
groups = []
for s in sorted(allobs, key=lambda s: -len(s['text'])):
    g = next((g for g in groups if (s['text'] in g[0]['text'] and len(s['text']) * 2 >= len(g[0]['text'])) and abs(s['_s'] - g[0]['_s']) < 70), None)
    (g.append(s) if g else groups.append([s]))
out_s = []
for g in groups:
    best = max(g, key=lambda s: (len(s['text']), s['_w'])); tri = triangulate(g); loc = 'tri'
    if tri: hit = nearest_edge(tri[0], tri[1])
    else:
        loc = 'ray'; h = cast(best['_cx'], best['_cy'], best['_brg'], 60); hit = (0, h[1], h[2], h[3], h[4], h[5]) if h else None
    if not hit: miss['sign_no_building_' + loc] += 1; continue
    out_s.append({'building': hit[1], 'text': best['text'], 'type': vote([(s.get('type'), s['_w']) for s in g])[0], 'floor': wmedian([(s.get('floor'), s['_w']) for s in g]),
                  'bg': vote([(s.get('bg'), s['_w']) for s in g])[0], 'fg': vote([(s.get('fg'), s['_w']) for s in g])[0], 'size': vote([(s.get('size'), s['_w']) for s in g])[0], 'lit': bool(best.get('lit')),
                  'edge': hit[2], 'u': round(hit[3], 3), 'x': round(hit[4], 1), 'y': round(hit[5], 1), 'seen': len({s['_src'] for s in g}), 'loc': loc, 'src': sorted({s['_src'] for s in g})})
# one building, one sign per name: fragments of the same sign ("漢聲", "漢聲廣播電台", "漢聲FM106.5…") share two characters in a row
def kin(a, b): return any(a[i:i + 2] in b for i in range(len(a) - 1))
keep = []
for s in sorted(out_s, key=lambda s: (-s['seen'], s['loc'] != 'tri', abs(len(s['text']) - 5))):
    t = s['text']
    if len(t) > 10 or sum(ch.isdigit() for ch in t) > 0.4 * len(t): miss['sign_long_or_numeric'] += 1; continue
    if s['seen'] < 2 and (len(t) > 6 or any(ch.isascii() for ch in t)): miss['sign_once_doubtful'] += 1; continue  # read once only: keep short all-CJK names
    if any(k['building'] == s['building'] and kin(t, k['text']) for k in keep): miss['sign_fragment'] += 1; continue
    keep.append(s)
out_s = keep
# cross-section: 50 m stretches; a photo looking backwards has its left and right swapped
SEG = 50; segs = collections.defaultdict(list)
for s, rev, d, conf in xs: segs[int(s // SEG)].append((rev, d, conf))
out_x = []
rn = track['rname']; ds = track['ds']
for k in sorted(segs):
    o = segs[k]; e = {'s0': k * SEG, 's1': (k + 1) * SEG, 'road': rn[min(len(rn) - 1, int((k + .5) * SEG / ds))], 'n_obs': len(o)}
    side = lambda rev, name: ('left_' if (name == 'left') != rev else 'right_')  # key in the photo's own frame
    for name in ('left', 'right'):
        for part, keys in (('edge', ('kind', 'sidewalk', 'trees', 'tree_spacing', 'wall', 'parked', 'bike_lane')), ('divider', ('kind', 'width', 'beyond'))):
            for kk in keys:
                v, ag = vote([((d.get(side(rev, name) + part) or {}).get(kk) if isinstance(d.get(side(rev, name) + part), dict) else None, c) for rev, d, c in o])
                e[f'{name}_{part}_{kk}'] = v; e[f'{name}_{part}_{kk}_agree'] = ag
    e['lanes'] = wmedian([(d.get('lanes_this_carriageway'), c) for _, d, c in o]); e['lanes_game'] = track['lanes'][min(len(rn) - 1, int((k + .5) * SEG / ds))]
    for kk in ('one_way', 'bus_lane', 'overhead'):
        e[kk], e[kk + '_agree'] = vote([(d.get(kk), c) for _, d, c in o])
    lm = [d.get('visible_landmark') for _, d, _ in o if d.get('visible_landmark') and d.get('visible_landmark') != 'none']
    if lm: e['landmarks_seen'] = sorted(set(lm))[:6]
    out_x.append(e)
# roadside per 50 m for the game (data/street_facts/xsec.json): world position and driving direction of the stretch's middle sample,
# then what lies beyond the kerb on the left and on the right: g green belt / park, w sidewalk. Keyed by place, not by circuit.
XS = sys.argv[6] if len(sys.argv) > 6 else None
if XS:
    import os
    code = lambda e, side: 'g' if e.get(side + '_edge_kind') in ('green_belt', 'park') and (e.get(side + '_edge_kind_agree') or 0) >= 0.6 else 'w'
    rows = json.load(open(XS)) if os.path.exists(XS) else []
    for e in out_x:
        if e['n_obs'] < 2: continue
        k = min(track['n'] - 1, int((e['s0'] + e['s1']) / 2 / ds)); x, z = track['x'][k], track['z'][k]
        rows = [r for r in rows if math.hypot(r[0] - x, r[1] - z) > 20] + [[round(x, 1), round(z, 1), round(-track['lz'][k], 3), round(track['lx'][k], 3), code(e, 'left'), code(e, 'right')]]
    json.dump(rows, open(XS, 'w'), separators=(',', ':')); print('xsec rows', len(rows), '->', XS)
json.dump({'note': 'Street facts read from Mapillary photos (CC BY-SA 4.0, contributors listed) by an open vision model; facts only, no pixels.',
           'contributors': sorted({p['creator_username'] for p in poses.values()}), 'buildings': out_b, 'signs': out_s, 'xsec': out_x}, open(OUT, 'w'), ensure_ascii=False, indent=1)
print('items', len(res), 'buildings with facts', len(out_b), 'signs', len(out_s), 'triangulated', sum(s['loc'] == 'tri' for s in out_s), 'xsec segs', len(out_x), dict(miss))
