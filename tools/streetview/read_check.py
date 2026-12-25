"""Check a file of facade readings (READING.md) for form and plausibility.

  python3 tools/streetview/read_check.py <readings.json> <list.json>

list.json is the job list: {"fronts": {"<id>": {"L": wall width, "H": model height, "views": {...}}}}. Prints one line per problem;
"error" lines must be fixed, "look" lines deserve a second look at the picture. Exit code 1 while there are errors.
"""
import json, re, sys

WIN = set('cage slide balc open rail punch pair strip shade corr board glass fins louver panel blank small vent arch steel school unknown'.split())
SHOP = set('shutter convenience eatery breakfast drinks cafe scooter pharmacy clinic bank lobby entrance hardware salon clothes optical books office garage wall fence gate hoarding unknown'.split())
MATS = set('tile mosaic stone paint wash brick metal glass'.split()); TRIM = {'none', 'bands', 'piers', 'both'}; GLASS = {'dark', 'clear', 'blue', 'green', 'bronze'}
ROOF = {'flat', 'parapet', 'sheet', 'setback', 'tile', 'tower'}; VIEW = {'clear', 'partial', 'hidden', 'wrong'}; FIT = {'ok', 'height', 'split', 'wider', 'narrower', 'gone', 'site', 'other'}
KIND = {'fascia', 'blade', 'wall', 'roof', 'canopy', 'banner'}; HEX = re.compile(r'#[0-9a-fA-F]{6}$')
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)

def check(r, info):
    E, W = [], []; L, H = info['L'], info['H']; views = set(info.get('views') or {}) or {'A', 'B', 'street', 'street2'}
    if r.get('view') not in VIEW: E.append(f"view {r.get('view')!r}")
    if r.get('fit') not in FIT: E.append(f"fit {r.get('fit')!r}")
    for k, v in (r.get('shift') or {}).items():
        if k not in views: E.append(f'shift for a view that does not exist: {k}')
        elif not (isinstance(v, list) and len(v) == 2 and all(map(num, v))): E.append(f'shift {k}: two numbers expected')
        elif max(map(abs, v)) > 12: E.append(f'shift {k} of {v} m is too much; use view "wrong"')
    sc = r.get('scale') or {}
    for k, v in sc.items() if isinstance(sc, dict) else [('scale', None)]:
        if k not in views or not num(v) or not 0.3 <= v <= 3: E.append(f'scale {k}: {v!r}'); sc = {}; break
    if not num(r.get('hidden')) or not 0 <= r['hidden'] <= 1: E.append('hidden: number 0..1 expected')
    segs = r.get('segs'); signs = r.get('signs')
    if not isinstance(segs, list) or not isinstance(signs, list): return E + ['segs and signs must be lists'], W
    if not segs and r.get('view') in ('clear', 'partial') and r.get('fit') not in ('gone', 'site'): E.append('wall is visible but segs is empty')
    last = -99
    for i, s in enumerate(segs):
        n = f'segs[{i}]'; v = s.get('v', 'A'); u = s.get('u')
        if v not in views: E.append(f'{n}: view {v} does not exist')
        if not (isinstance(u, list) and len(u) == 2 and all(map(num, u)) and u[1] - u[0] > 1): E.append(f'{n}.u: [left, right] expected'); continue
        if u[0] < last - 0.6: E.append(f'{n} overlaps the one before (left to right, no overlap)')
        last = u[1]; du = (r.get('shift') or {}).get(v, [0, 0])[0]; k_ = sc.get(v, 1)
        if u[0] * k_ + du > L or u[1] * k_ + du < 0: E.append(f'{n} lies outside the wall 0..{L:.1f}')
        for k, lo, hi in (('top', 2.5, 260), ('floors', 1, 60), ('g', 2, 12)):
            if not num(s.get(k)) or not lo <= s[k] <= hi: E.append(f'{n}.{k}: {s.get(k)!r}')
        if num(s.get('top')) and num(s.get('floors')) and num(s.get('g')) and s['floors'] > 1:
            fh = (s['top'] - s['g']) * k_ / (s['floors'] - 1)
            if not 2.5 <= fh <= 5.2: W.append(f'{n}: {s["floors"]} floors in {s["top"]} m gives {fh:.1f} m per storey')
        for k, S in (('mat', MATS), ('trim', TRIM), ('glass', GLASS), ('roof', ROOF)):
            if s.get(k) not in S: E.append(f'{n}.{k}: {s.get(k)!r}')
        for k in ('wall',) + (('trim_rgb',) if s.get('trim') not in ('none', None) else ()) + (('roof_rgb',) if s.get('roof') == 'sheet' else ()):
            if not HEX.match(str(s.get(k))): E.append(f'{n}.{k}: colour like #aabbcc expected')
        if s.get('roof') in ('sheet', 'setback') and not (num(s.get('roof_h')) and 0 < s['roof_h'] < 30): E.append(f'{n}.roof_h missing')
        for k in ('ac', 'old'):
            if s.get(k) not in (0, 1, 2, 3): E.append(f'{n}.{k}: 0..3 expected')
        if s.get('top_seen') not in (True, False): E.append(f'{n}.top_seen: true or false')
        b = s.get('base')
        if b is not None and not (isinstance(b, list) and len(b) == 3 and isinstance(b[0], int) and HEX.match(str(b[1])) and b[2] in MATS): E.append(f'{n}.base: [storey, "#rrggbb", material] expected')
        ru = s.get('roof_u')
        if ru is not None and not (isinstance(ru, list) and len(ru) == 2 and all(map(num, ru)) and ru[1] > ru[0]): E.append(f'{n}.roof_u: [left, right] expected')
        if s.get('arcade') not in (True, False, None) or 'arcade' not in s: E.append(f'{n}.arcade: true, false or null')
        if not num(s.get('sure')) or not 0 <= s['sure'] <= 1: E.append(f'{n}.sure: 0..1')
        w = u[1] - u[0]; rows = s.get('rows'); nf = s.get('floors') if num(s.get('floors')) else 1
        if not isinstance(rows, list) or (nf > 1 and not rows): E.append(f'{n}.rows missing'); rows = []
        cover = set()
        for q in rows:
            f = q.get('f'); ws = q.get('w')
            if not (isinstance(f, list) and len(f) == 2 and all(isinstance(t, int) for t in f) and 1 <= f[0] <= f[1]): E.append(f'{n}.rows: f [from, to] expected'); continue
            cover |= set(range(f[0], f[1] + 1))
            if f[1] > nf: E.append(f'{n}.rows: floor {f[1]} above the {nf} floors given')
            if not isinstance(ws, list) or not ws or any(not (isinstance(t, list) and len(t) == 2 and t[0] in WIN and num(t[1]) and t[1] > 0) for t in ws): E.append(f'{n}.rows: w must be a list of [type, metres] with the types of READING.md: {[t for t in (ws or []) if not isinstance(t, list) or len(t) != 2 or t[0] not in WIN][:3]}'); continue
            t = sum(x[1] for x in ws)
            if abs(t - w) > max(2.0, 0.2 * w): E.append(f'{n}.rows floors {f}: bays add up to {t:.1f} m, the part is {w:.1f} m wide')
        if rows and nf > 1 and set(range(2, int(nf) + 1)) - cover: E.append(f'{n}.rows: floors {sorted(set(range(2, int(nf) + 1)) - cover)} not described')
        sh = s.get('shops')
        if not isinstance(sh, list): E.append(f'{n}.shops: list expected')
        else:
            bad = [t for t in sh if not (isinstance(t, list) and len(t) == 2 and t[0] in SHOP and num(t[1]) and t[1] > 0)]
            if bad: E.append(f'{n}.shops: {bad[:3]}')
            elif sh and abs(sum(t[1] for t in sh) - w) > max(3.0, 0.3 * w): W.append(f'{n}.shops add up to {sum(t[1] for t in sh):.1f} m of {w:.1f} m')
    for i, s in enumerate(signs):
        n = f'signs[{i}] {str(s.get("t"))[:12]!r}'; v = s.get('v', 'street'); u, z = s.get('u'), s.get('z')
        if v not in views: E.append(f'{n}: view {v} does not exist')
        if not isinstance(s.get('t'), str): E.append(f'{n}: t must be text ("" when unreadable)')
        elif re.search(r'\d{4,}', s['t']): E.append(f'{n}: leave telephone numbers out')
        elif len(s['t']) > 24: W.append(f'{n}: {len(s["t"])} characters, shop name and trade only')
        if s.get('k') not in KIND: E.append(f'{n}.k: {s.get("k")!r}')
        for k, q in (('u', u), ('z', z)):
            if not (isinstance(q, list) and len(q) == 2 and all(map(num, q)) and q[1] > q[0]): E.append(f'{n}.{k}: [from, to] expected')
        for k in ('bg', 'fg'):
            if not HEX.match(str(s.get(k))): E.append(f'{n}.{k}: colour')
        if not num(s.get('sure')) or not 0 <= s['sure'] <= 1: E.append(f'{n}.sure: 0..1')
        if isinstance(u, list) and len(u) == 2 and all(map(num, u)):
            du = (r.get('shift') or {}).get(v, [0, 0])[0]; k_ = sc.get(v, 1)
            if u[1] * k_ + du < -1.5 or u[0] * k_ + du > L + 1.5: E.append(f'{n} belongs to a neighbour (wall 0..{L:.1f})')
        if isinstance(z, list) and len(z) == 2 and all(map(num, z)) and z[1] * sc.get(v, 1) > H + 12: W.append(f'{n}: top at {z[1]} m, the model is {H:.1f} m high')
    # signs Mapillary's own detector found on the wall but the reading does not mention
    for v, m in (info.get('views') or {}).items():
        du = (r.get('shift') or {}).get(v, [0, 0])[0]
        for b in m.get('signs') or []:
            kind, a0, a1, z0, z1 = b; w, h = a1 - a0, z1 - z0
            if w * h < 1.2 or a1 < 0.5 or a0 > L - 0.5: continue
            hit = any(isinstance(s.get('u'), list) and isinstance(s.get('z'), list) and s['u'][0] < a1 + 1 and s['u'][1] > a0 - 1 and s['z'][0] < z1 + 1 and s['z'][1] > z0 - 1 for s in signs)
            if not hit and r.get('view') in ('clear', 'partial'): W.append(f'{v}: a sign detector sees something at u {a0}..{a1}, z {z0}..{z1} that is not in signs')
    return E, W

if __name__ == '__main__':
    R = json.load(open(sys.argv[1])); F = json.load(open(sys.argv[2]))['fronts']; ne = nw = 0; seen = {}
    for r in R:
        i = r.get('id')
        if i not in F: print('error', i, 'is not in the list'); ne += 1; continue
        if i in seen: print('error', i, 'appears twice'); ne += 1
        seen[i] = 1; E, W = check(r, F[i]); ne += len(E); nw += len(W)
        for e in E: print('error', i, e)
        for w in W: print('look ', i, w)
    miss = [i for i in F if i not in seen]
    if miss: print('error missing:', ', '.join(miss)); ne += len(miss)
    print(f'{len(seen)} of {len(F)} fronts, errors {ne}, to look at again {nw}'); sys.exit(1 if ne else 0)
