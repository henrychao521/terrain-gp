"""Turn the façade readings into the wall lists street.js draws: models/taipei/<tile>.walls.json.

  python3 tools/streetview/walls.py --dump DIR --work DIR --readings DIR [--signs models/taipei/street/signs.json] [--out models/taipei] [--tiles t_2_4,..]

--dump      <tile>.json written by tools/blender/build_tile.py with TGP_DUMP: the final footprint, arcade line, base and roof height of every
            building (after the corrections of data/street_facts/buildings.json)
--work      front_<circuit>.json (which footprint edges a driver sees) and jobs.json (tools/streetview/jobs.py: the straight fronts the photos
            were laid on, one list over all circuits)
--readings  the readings, one JSON list per file, in the form of READING.md; a front read twice counts once (the later file wins)

Every edge a driver sees from any circuit becomes one wall. Where the front was read, the wall carries the reading: parts, storeys, bays,
colours, roof, shops, signs, in the model's metres (readings.py). Where it was not (hidden by trees, no usable
photo), it takes the pattern of a read building nearby of about the same height and use, marked "guess" in data/street_facts/walls_report.json:
an assumption, not an observation, and it gets no lettering.
Also writes, for tools/blender/build_tile.py, data/street_facts/front_edges.json (the footprint edges it leaves out because street.js draws
them) and looks.json (wall colour and window family of every building's other walls: the read front's own, else those of a read building
nearby).
"""
import argparse, collections, glob, hashlib, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from elevation import DEM
import readings

REPO = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
seed = lambda *a: int(hashlib.md5('|'.join(map(str, a)).encode()).hexdigest()[:8], 16)
r2 = lambda v: round(float(v), 2)
HEXC = lambda c: str(c or '#b9b4a8').lstrip('#').lower()
FAMILY = lambda use, h: 'public' if use == 'institutional' else 'temple' if use == 'religious' else 'tower' if h > 45 else 'mid' if h > 24 else 'low'
DEFAULT = {  # only until enough readings exist nearby: the commonest front of each family
    'low': dict(wall='c4b8a4', mat='mosaic', w=[['cage', 3.0], ['slide', 3.0], ['cage', 3.2]], g=4.2), 'mid': dict(wall='bdb3a3', mat='tile', w=[['slide', 3.2], ['balc', 4.0], ['small', 1.4]], g=4.5),
    'tower': dict(wall='a9a49b', mat='stone', w=[['punch', 3.2], ['punch', 3.2]], g=5.0), 'public': dict(wall='c9c2b2', mat='wash', w=[['school', 4.2]], g=4.0), 'temple': dict(wall='b0563c', mat='paint', w=[['steel', 3.6]], g=4.5)}

def load(a):
    B = {}
    for f in sorted(glob.glob(os.path.join(a.dump, 't_*.json'))):
        t = os.path.basename(f)[:-5]; D = json.load(open(f))
        for b in D['buildings']:
            if not b.get('dropped'): B[b.get('id') or f"tp:{b['bid']}"] = dict(b, tile=t, x0=D['x0'], y0=D['y0'])
    seen = collections.defaultdict(set)
    for f in sorted(glob.glob(os.path.join(a.work, 'front_*.json'))):
        J = json.load(open(f))
        for r in J[next(iter(J))]['buildings']: seen[r['key']] |= {(tuple(r['ring'][i]), tuple(r['ring'][(i + 1) % len(r['ring'])])) for i, _ in r['edges']}
    fronts = {i: {k: q[k] for k in ('key', 'front', 'n', 'u', 'o', 'L', 'H', 'zg')} for i, q in json.load(open(os.path.join(a.work, 'jobs.json')))['fronts'].items()}
    return B, seen, fronts, readings.load(a.readings, fronts)

def usable(r): return r and r.get('segs') and r.get('view') in ('clear', 'partial') and r.get('fit') != 'gone'  # a building site counts where the reader could describe the building
def family(s):  # which windows the building's other walls get: build_tile.py's APT, OFFICE, CURTAIN, PARTY, PUBLIC
    c = collections.Counter()
    for q in s['rows']:
        for k, w in q[2]: c[k] += w * (min(q[1], 60) - q[0] + 1) * (k != 'unknown')
    t = sum(c.values()) or 1; g = lambda *k: sum(c[x] for x in k) / t
    return 2 if s['m'] == 'glass' or g('glass') > .45 else 4 if g('school', 'corr') > .35 else 1 if g('punch', 'strip', 'pair', 'fins', 'louver', 'panel', 'glass') > .5 else 0
def norm_seg(s, du):  # one part of a reading in the model's own metres along the front
    return dict(U=[s['u'][0] + du, s['u'][1] + du], g=min(7.5, max(3.0, s['g'])), n=int(s['floors']), rows=[[q['f'][0], q['f'][1], [[k, r2(w)] for k, w in q['w']]] for q in s.get('rows') or []], c=HEXC(s['wall']), m=s['mat'],
                tr=s.get('trim') or 'none', tc=HEXC(s['trim_rgb']) if s.get('trim') not in (None, 'none') and s.get('trim_rgb') else None, ac=s.get('ac', 0), o=s.get('old', 0), rf=s.get('roof', 'flat'), rh=s.get('roof_h'), rc=HEXC(s['roof_rgb']) if s.get('roof_rgb') else None,
                gl=s.get('glass'), arcade=s.get('arcade'), shops=s.get('shops') or [], sure=s.get('sure', .5), top=s['top'], seen=s.get('top_seen', True), base=[s['base'][0], HEXC(s['base'][1]), s['base'][2]] if s.get('base') else None, ru=s.get('roof_u') if s.get('roof') in ('sheet', 'setback', 'tower') else None)
def known(rows):  # bays nobody could see take the window next to them; None: nothing of the wall above the shops was seen
    out = []
    for f0, f1, w in rows:
        c = collections.Counter()
        for k, x in w: c[k] += x * (k != 'unknown')
        best = c.most_common(1)[0]; out.append([f0, f1, [[best[0] if k == 'unknown' else k, x] for k, x in w] if best[1] > 0 else None])
    good = [q for q in out if q[2]]
    if not good: return None
    for q in out: q[2] = q[2] or min(good, key=lambda g: abs(g[0] - q[0]))[2]
    return out

def front_at(ring, i, fl):  # the photographed front edge i belongs to: (cosine between them, front id, front) or None
    (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]; L = math.hypot(bx - ax, by - ay); nx, ny = (by - ay) / L, -(bx - ax) / L; best = None
    for fi, f in fl:
        d = nx * f['n'][0] + ny * f['n'][1]; off = (ax + bx) / 2 * f['n'][0] + (ay + by) / 2 * f['n'][1] - (f['o'][0] * f['n'][0] + f['o'][1] * f['n'][1]); um = ((ax + bx) / 2 - f['o'][0]) * f['u'][0] + ((ay + by) / 2 - f['o'][1]) * f['u'][1]
        if d > 0.82 and off > -9 and -1.5 < um < f['L'] + 1.5 and (best is None or d > best[0]): best = (d, fi, f)
    return best
def along(ring, i, f):  # where edge i runs along the front, from and to, in metres
    (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]; ua = (ax - f['o'][0]) * f['u'][0] + (ay - f['o'][1]) * f['u'][1]; return ua, ua + f['u'][0] * (bx - ax) + f['u'][1] * (by - ay)
def lay(segs, f, ua, ub):  # the parts of a reading on the edge ua..ub: parts touch, the outer ones reach the ends
    for s, t in zip(segs, segs[1:]): m = (s['U'][1] + t['U'][0]) / 2; s['U'][1] = t['U'][0] = m
    if segs[0]['U'][0] < 4 or len(segs) == 1: segs[0]['U'][0] = min(segs[0]['U'][0], 0.0)
    if segs[-1]['U'][1] > f['L'] - 4 or len(segs) == 1: segs[-1]['U'][1] = max(segs[-1]['U'][1], f['L'])
    segs[0]['U'][0] = min(segs[0]['U'][0], ua); segs[-1]['U'][1] = max(segs[-1]['U'][1], ub); return [s for s in segs if min(s['U'][1], ub) - max(s['U'][0], ua) > 0.02]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dump', required=True); ap.add_argument('--work', required=True); ap.add_argument('--readings', required=True); ap.add_argument('--signs', default=os.path.join(REPO, 'models/taipei/street/signs.json'))
    ap.add_argument('--out', default=os.path.join(REPO, 'models/taipei')); ap.add_argument('--facts', default=os.path.join(REPO, 'data/street_facts')); ap.add_argument('--tiles'); a = ap.parse_args()
    B, seen, fronts, R = load(a); dem = DEM(); stat = collections.Counter(); report = {}; tiles = collections.defaultdict(lambda: {'walls': [], 'signs': []}); edges_out = collections.defaultdict(list)
    atlas = json.load(open(a.signs)) if os.path.exists(a.signs) else {'signs': {}}
    by_key = collections.defaultdict(list)
    for i, f in fronts.items(): by_key[f['key']].append((i, f))
    for k in list(B):  # a footprint cut into several buildings (buildings.json): each part looks for its walls on the fronts of the whole
        w = k.split('#')[0]
        if w != k: by_key[k] = by_key[w]; seen[k] = seen.get(w, set())
    whole = {k.split('#')[0] for k in B if '#' in k}
    for k in whole: seen.pop(k, None)
    # ---- the pool of read parts, for walls nobody could read
    pool = []
    for i, r in R.items():
        if not usable(r): continue
        f = fronts[i]; b = B.get(f['key'])
        if not b: continue
        for s in r['segs']:
            t = norm_seg(s, 0); t['rows'] = known(t['rows']) if t['rows'] else None; t['base'] = t['ru'] = None
            if s.get('sure', 0) >= .55 and t['rows']: pool.append((f['o'][0] + f['u'][0] * f['L'] / 2, f['o'][1] + f['u'][1] * f['L'] / 2, FAMILY((b.get('params') or {}).get('use'), b['h']), b['h'], t))
    def guess(b, x, y, L, H, sd):
        fam = FAMILY((b.get('params') or {}).get('use'), b['h']); rnd = random.Random(sd); c = [(math.hypot(p[0] - x, p[1] - y) * (1 + 1.2 * abs(math.log(max(p[3], 3) / max(b['h'], 3)))), k) for k, p in enumerate(pool) if p[2] == fam]; c.sort()
        if c: s = dict(pool[rnd.choice(c[:5])[1]][4])
        else: d = DEFAULT[fam]; s = dict(g=d['g'], n=5, rows=[[2, 99, d['w']]], c=d['wall'], m=d['mat'], tr='none', tc=None, ac=1, o=1, rf='flat', rh=None, rc=None, gl='dark', arcade=None, shops=[], sure=0, top=H, seen=True, base=None, ru=None)
        n = max(1, round((H - s['g']) / 3.2) + 1); tpl = [q for q in s['rows'] if q[2]] or [[2, 99, [['slide', 3.2]]]]; rows = []
        for q in tpl[:3]:  # repeat the pattern along the wall, keeping its bay widths
            w = q[2]; tot = sum(t[1] for t in w); out = []; x_ = 0; k = 0
            while x_ < L - 0.6 * w[k % len(w)][1] and k < 80: out.append(list(w[k % len(w)])); x_ += w[k % len(w)][1]; k += 1
            rows.append([q[0], q[1], out or [['blank', r2(L)]]])
        lo = rows[0]; f1 = max(2, n); rows = [[2, f1, lo[2]]] if len(rows) == 1 or n < 4 else [[2, n - 1, lo[2]], [n, n, rows[-1][2]]]
        sh = s['shops'] or [['shutter', 4.2], ['office', 4.2], ['unknown', 4.2]]; shops = []; x_ = 0
        while x_ < L - 2: k = rnd.choice(sh); shops.append([k[0] if k[0] not in ('gate', 'hoarding', 'fence') else 'shutter', min(6, max(2.5, k[1]))]); x_ += shops[-1][1]
        return dict(s, U=[0, L], n=n, rows=rows, shops=shops or [['unknown', L]], rf='flat' if s['rf'] in ('setback', 'tower') else s['rf'])
    def side(s, L, H):  # a side wall of a building whose front was read: its colour, mostly blank, a few small windows
        w = [['blank', 2.2], ['small', 1.6], ['blank', 2.6], ['slide', 2.8]]; out = []; x_ = 0; k = 0
        while x_ < L - 1.0: out.append(list(w[k % 4])); x_ += w[k % 4][1]; k += 1
        return dict(s, U=[0, L], rows=[[2, 99, out or [['blank', r2(L)]]]], tr='none', shops=[['wall', L]], rf='flat', ru=None, seen=True, ac=min(1, s['ac']), n=max(1, round((H - s['g']) / 3.2) + 1))
    todo = set(a.tiles.split(',')) if a.tiles else None
    for key in sorted(seen):
        b = B.get(key)
        if not b: stat['building gone from the dump'] += 1; continue
        if todo and b['tile'] not in todo: continue
        ring = b['ring']; n = len(ring); fl = by_key.get(key, []); read = {i: R[i] for i, _ in fl if usable(R.get(i))}; main = max(read, key=lambda i: fronts[i]['L'], default=None)
        for i in range(n):
            (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]; L = math.hypot(bx - ax, by - ay)
            if L < 0.25: continue
            nx, ny = (by - ay) / L, -(bx - ax) / L; best = front_at(ring, i, fl)
            hit = any(math.hypot(p[0] - ax, p[1] - ay) < .05 and math.hypot(q[0] - bx, q[1] - by) < .05 for p, q in seen[key])
            if not hit and not (best and L > 0.4): continue  # not seen by anyone and not part of a front that is
            mx, my = (ax + bx) / 2, (ay + by) / 2; yg = float(dem(mx, my)); top = b['top']; H = top - yg; sd = seed(key, i); src = 'guess'; r = None
            if best and best[1] in read:
                fi, f = best[1], best[2]; r = read[fi]; ua, ub = along(ring, i, f); segs = [norm_seg(s, 0) for s in r['segs']]; src = 'read'
                for s in segs:
                    if s['rows']: s['rows'] = known(s['rows']) or guess(b, mx, my, s['U'][1] - s['U'][0], H, sd)['rows']
                here = lay(segs, f, ua, ub)
            elif main: base_ = norm_seg(max(read[main]['segs'], key=lambda s: s['u'][1] - s['u'][0]), 0); here = [side(base_, L, H)]; ua, ub = 0.0, L; src = 'side'
            else: here = [guess(b, mx, my, L, H, seed(key))]; ua, ub = 0.0, L
            parts, shops = [], []
            for s in here:
                c0, c1 = max(s['U'][0], ua), min(s['U'][1], ub); nf = s['n']; g = min(s['g'], max(2.6, H - 0.5)) if nf > 1 else H
                if not s['seen'] and nf > 1: nf = max(nf, round((H - g) / min(4.2, max(2.9, (s['top'] - s['g']) / (nf - 1)))) + 1)  # the roof was hidden: storeys go on, as high as those seen, up to the model's roof
                if nf > 1 and not 2.3 <= (H - g) / (nf - 1) <= 6.0: nf = max(1, round((H - g) / 3.3) + 1)  # the model's height is another than the reader's: keep a storey a storey
                rows = [[q[0], q[1] if q[1] < s['n'] else 99, q[2]] for q in s['rows']]; p = {'u': [r2(c0 - ua), r2(c1 - ua)], 't': r2(top), 'g': r2(g), 'n': nf, 'r': rows, 'c': s['c'], 'm': s['m'], 'o': s['o'], 'ac': s['ac'], 'tr': s['tr'], 'rf': s['rf']}
                if c0 - s['U'][0] > .02 or s['U'][1] - c1 > .02: p['cut'] = [r2(c0 - s['U'][0]), r2(s['U'][1] - c1)]
                for k, v in (('tc', s['tc']), ('rc', s['rc']), ('rh', s['rh'] and r2(s['rh'])), ('b', s['base']), ('ru', s['ru'] and [r2(s['ru'][0] - ua), r2(s['ru'][1] - ua)])):
                    if v: p[k] = v
                parts.append(p); sw = s['shops'] or [['unknown', s['U'][1] - s['U'][0]]]; tot = sum(q[1] for q in sw); x_ = s['U'][0]
                for k, w in sw:
                    w = w / tot * (s['U'][1] - s['U'][0]); lo, hi = max(x_, ua), min(x_ + w, ub); x_ += w
                    if hi - lo > 0.05: shops.append([k, r2(lo - ua), r2(hi - ua)])
            if not parts: continue
            pr = [((p[0] - ax) * nx + (p[1] - ay) * ny) for p in ring]; w = {'a': [r2(ax), r2(ay)], 'b': [r2(bx), r2(by)], 'z': [r2(b['base']), r2(yg), r2(top)], 'd': r2(min(30, -min(pr))), 'q': sd, 's': parts, 'h': shops}
            if str(i) in b['shop']: w['i'] = [r2(v) for v in b['shop'][str(i)]]  # the shops stand back behind an arcade
            tiles[b['tile']]['walls'].append(w); edges_out[key].append(i); stat[src] += 1; report.setdefault(key, []).append([i, src] + ([best[1]] if src == 'read' else []))
    # ---- the signs of the read fronts
    for key in sorted(k for k in {q.split('#')[0] for q in edges_out}):
        fl = by_key.get(key, []); keys = [k for k in edges_out if k.split('#')[0] == key]
        for fi, f in fl:
            r = R.get(fi)
            if not r or r.get('fit') == 'gone' or (r.get('fit') == 'site' and not r['segs']) or r.get('view') == 'wrong': continue
            for k, s in enumerate(r.get('signs') or []):
                cell = atlas['signs'].get(f'{fi}#{k}')
                if not cell: continue
                u = (s['u'][0] + s['u'][1]) / 2; z0, z1 = s['z']; w = s['u'][1] - s['u'][0]; h = z1 - z0; bw = f['L']; best = None
                for pk, i in ((k, i) for k in keys for i in edges_out[k]):
                    ring = B[pk]['ring']; (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]; L = math.hypot(bx - ax, by - ay); nx, ny = (by - ay) / L, -(bx - ax) / L
                    if nx * f['n'][0] + ny * f['n'][1] < .82 or L < 0.8: continue
                    ua = (ax - f['o'][0]) * f['u'][0] + (ay - f['o'][1]) * f['u'][1]; t = min(1, max(0, (u - ua) / L)); d = abs(ua + t * L - u)
                    if best is None or d < best[0]: best = (d, (pk, i), t, L, nx, ny, ax + (bx - ax) * t, ay + (by - ay) * t)
                if not best or best[0] > 2.5: stat['sign off the wall'] += 1; continue
                _, (pk, i), t, L, nx, ny, x, y = best; b = B[pk]; ring = b['ring']; n = len(ring); H = b['top'] - float(dem(x, y)); kind = s['k']
                if kind == 'blade': w = min(1.5, max(.55, h * cell['asp'])); u_ = min(max(t * L, .3), L - .3)
                else: w = min(w, L); u_ = min(max(t * L, w / 2), L - w / 2) if w < L else L / 2
                if kind != 'roof' and z1 > H + 1: z0 -= z1 - H - 0.2; z1 = H + 0.2
                z0 = max(z0, 2.3 if kind == 'blade' else 0.6); h = max(0.35, z1 - z0); (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]; dx, dy = (bx - ax) / L, (by - ay) / L
                off = 0.0; arc = next((q for q in tiles[b['tile']]['walls'] if q['a'] == [r2(ax), r2(ay)] and q['b'] == [r2(bx), r2(by)]), None)
                if arc and 'i' in arc and kind != 'blade' and z1 < arc['s'][0]['g'] - .5:  # under the arcade: on the shop's own front, which can be shorter than the wall, and clear of the walls at its ends
                    i_ = arc['i']; off = r2(0.05 - abs((i_[0] - ax) * nx + (i_[1] - ay) * ny)); lo, hi = (max(0, (i_[0] - ax) * dx + (i_[1] - ay) * dy), min(L, (i_[2] - ax) * dx + (i_[3] - ay) * dy)); m = 0.1 if hi - lo > 1 else 0; lo += m; hi -= m; w = min(w, hi - lo); u_ = min(max(u_, lo + w / 2), hi - w / 2)
                tiles[b['tile']]['signs'].append({'k': kind, 'a': cell['page'], 'uv': cell['uv'], 'p': [r2(ax + dx * u_), r2(ay + dy * u_)], 'd': [round(dx, 4), round(dy, 4)], 'z': r2(float(dem(x, y)) + z0), 'w': r2(w), 'h': r2(h), **({'o': off} if off else {})}); stat['signs'] += 1
    # ---- the look of every other wall in the city
    looks = {}; import numpy as np
    PX = np.array([[p[0], p[1], math.log(max(p[3], 3))] for p in pool]) if pool else None; fams = np.array([p[2] for p in pool]) if pool else None; mix = lambda c, k: ''.join('%02x' % int(min(255, max(0, int(c[j:j + 2], 16) * k))) for j in (0, 2, 4))
    for key, b in B.items():
        own = [max(R[i]['segs'], key=lambda s: s['u'][1] - s['u'][0]) for i, _ in by_key.get(key, []) if usable(R.get(i))]
        if own: s = norm_seg(own[0], 0); looks[key] = [s['c'], family(s)]; continue
        if PX is None: continue
        x, y = b['ring'][0]; ok = np.flatnonzero(fams == FAMILY((b.get('params') or {}).get('use'), b['h']))
        if not len(ok): continue
        d = np.hypot(PX[ok, 0] - x, PX[ok, 1] - y) * (1 + 1.2 * np.abs(PX[ok, 2] - math.log(max(b['h'], 3)))); rnd = random.Random(seed(key)); s = pool[int(ok[np.argsort(d)[:6]][rnd.randrange(min(6, len(ok)))])][4]; looks[key] = [mix(s['c'], rnd.uniform(.94, 1.05)), family(s)]
    os.makedirs(a.facts, exist_ok=True); size = 0
    for t, J in sorted(tiles.items()):
        b = next(q for q in B.values() if q['tile'] == t); p = os.path.join(a.out, t + '.walls.json'); json.dump({'x0': b['x0'], 'y0': b['y0'], **J}, open(p, 'w'), ensure_ascii=False, separators=(',', ':')); size += os.path.getsize(p)
    if not todo: json.dump({k: v for k, v in sorted(edges_out.items())}, open(os.path.join(a.facts, 'front_edges.json'), 'w'), separators=(',', ':')); json.dump(looks, open(os.path.join(a.facts, 'looks.json'), 'w'), separators=(',', ':')); json.dump({'note': 'per building: [footprint edge, where its look comes from (read: from photos; side: colour of the read front; guess: pattern of a similar building nearby), front]', 'walls': report}, open(os.path.join(a.facts, 'walls_report.json'), 'w'), separators=(',', ':'))
    print('tiles', len(tiles), dict(stat), size // 1024, 'KB')
if __name__ == '__main__': main()
