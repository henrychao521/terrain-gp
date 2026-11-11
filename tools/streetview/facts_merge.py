"""Attach what the vision model read from street photos (tools/colab/sv_vlm_job.py kinds "xsec" and "facade") to the track and to
the corridor buildings.

  python3 tools/streetview/facts_merge.py <side_<name>.json> <model.jsonl> <corridor.json> <track.json> <out facts.json>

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

obs = collections.defaultdict(list); signs = collections.defaultdict(list); miss = collections.Counter(); xs = []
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
    for s in d.get('signs') or []:
        if not isinstance(s, dict) or not norm(s.get('text')) or 'x' not in s: continue
        h = cast(p['X'], p['Y'], bearing(p, s['x']))
        if not h: miss['sign_no_hit'] += 1; continue
        signs[h[1]].append(dict(s, text=norm(s['text']), _w=conf / (1 + h[0] / 30), _edge=h[2], _u=h[3], _x=round(h[4], 1), _y=round(h[5], 1), _src=pid, _d=round(h[0], 1)))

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
out_s = []
for bid, ss in signs.items():
    groups = []
    for s in sorted(ss, key=lambda s: -len(s['text'])):
        g = next((g for g in groups if s['text'] in g[0]['text'] or g[0]['text'] in s['text']), None)
        (g.append(s) if g else groups.append([s]))
    for g in groups:
        best = max(g, key=lambda s: (s.get('legible') == 'full', s['_w']))
        out_s.append({'building': bid, 'text': best['text'], 'type': vote([(s.get('type'), s['_w']) for s in g])[0], 'floor': wmedian([(s.get('floor'), s['_w']) for s in g]),
                      'bg': best.get('bg'), 'fg': best.get('fg'), 'size': vote([(s.get('size'), s['_w']) for s in g])[0], 'lit': bool(best.get('lit')),
                      'edge': best['_edge'], 'u': round(best['_u'], 3), 'x': best['_x'], 'y': best['_y'], 'seen': len({s['_src'] for s in g}), 'legible': best.get('legible'), 'src': sorted({s['_src'] for s in g})})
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
json.dump({'note': 'Street facts read from Mapillary photos (CC BY-SA 4.0, contributors listed) by an open vision model; facts only, no pixels.',
           'contributors': sorted({p['creator_username'] for p in poses.values()}), 'buildings': out_b, 'signs': out_s, 'xsec': out_x}, open(OUT, 'w'), ensure_ascii=False, indent=1)
print('items', len(res), 'buildings with facts', len(out_b), 'signs', len(out_s), 'seen>=2', sum(s['seen'] >= 2 for s in out_s), 'xsec segs', len(out_x), dict(miss))
