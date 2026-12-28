"""One list of every street front to read, over all circuits, and the reading jobs cut from it.

  python3 tools/streetview/jobs.py list  <work>                       -> <work>/jobs.json
  python3 tools/streetview/jobs.py cut   <work> --size 24 [--skip DIR] -> <work>/batches/b000.json ... (fronts that have no reading in DIR yet)
  python3 tools/streetview/jobs.py some  <work> <out.json> id,id,...   -> a job list of the named fronts

<work> holds pick_<circuit>.json and panel_<circuit>/ (tools/streetview/elevation.py). Fronts are numbered per circuit, so the same number
can mean two walls of a building: such a front gets the circuit added to its name (sv0_0278_0_p2). A front seen from two circuits is listed
once, with the panel that shows it better. Jobs run along the circuits, so one reader gets neighbouring buildings.
"""
import argparse, glob, json, math, os, sys

GEO = ('key', 'front', 'n', 'u', 'o', 'L', 'H', 'zg'); CIRCUITS = ('p0', 'p1', 'p2', 'loop')

def same(a, b): return a['n'][0] * b['n'][0] + a['n'][1] * b['n'][1] > .95 and abs(a['L'] - b['L']) < 2 and math.dist(a['o'], b['o']) < 2

def build(work):
    F = {}
    for c in CIRCUITS:
        p = os.path.join(work, f'pick_{c}.json')
        if not os.path.exists(p): continue
        Q = json.load(open(os.path.join(work, f'panel_{c}', 'panels.json')))
        for f in json.load(open(p))['fronts']:
            base = i = f"{f['key'].replace(':', '_')}_{f['front']}"; q = Q.get(base); r = {k: f[k] for k in GEO}
            r.update(circuit=c, near=f['near'], side=f['side'], use=f.get('use'), arcade=f.get('arcade'), floors=f.get('floors'), landmark=f.get('landmark'), score=f.get('score'), img=f'panel_{c}/{base}.jpg' if q else None, views=q['views'] if q else {}, grade=q['grade'] if q else [0, 0])
            if i in F and not same(F[i], r): i = f'{base}_{c}'
            if i in F:
                o = F[i]; seen = sorted(set(o['seen'] + [c]))
                if sum(r['grade']) > sum(o['grade']): F[i] = r
                F[i]['seen'] = seen
            else: r['seen'] = [c]; F[i] = r
    return F

def along(F): return sorted(F, key=lambda i: (CIRCUITS.index(F[i]['circuit']), F[i]['side'], F[i]['near'][0], i))
def slim(F, ids): return {'fronts': {i: {k: F[i][k] for k in ('L', 'H', 'floors', 'use', 'arcade', 'landmark', 'img', 'views')} for i in ids}}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('work'); ap.add_argument('rest', nargs='*'); ap.add_argument('--size', type=int, default=24); ap.add_argument('--skip'); a = ap.parse_args(); p = os.path.join(a.work, 'jobs.json')
    if a.cmd == 'list':
        F = build(a.work); json.dump({'fronts': {i: F[i] for i in along(F)}}, open(p, 'w'), ensure_ascii=False, indent=0); n = [i for i in F if F[i]['img']]
        print('fronts', len(F), 'with a panel', len(n), 'without', len(F) - len(n), 'seen from two circuits', sum(len(f['seen']) > 1 for f in F.values()), 'renamed', [i for i in F if i.count('_') > 2], {c: sum(f['circuit'] == c for f in F.values()) for c in CIRCUITS}); return
    F = json.load(open(p))['fronts']
    if a.cmd == 'some': json.dump(slim(F, a.rest[1].split(',')), open(a.rest[0], 'w'), ensure_ascii=False, indent=0); return
    done = {r['id'] for f in glob.glob(os.path.join(a.skip, '*.json')) for r in json.load(open(f))} if a.skip else set()
    ids = [i for i in along(F) if F[i]['img'] and i not in done]; D = os.path.join(a.work, 'batches'); os.makedirs(D, exist_ok=True)
    for f in glob.glob(os.path.join(D, 'b*.json')): os.remove(f)
    k = max(1, math.ceil(len(ids) / a.size)); cut = [ids[len(ids) * j // k:len(ids) * (j + 1) // k] for j in range(k)]
    for j, c in enumerate(cut): json.dump(slim(F, c), open(os.path.join(D, f'b{j:03d}.json'), 'w'), ensure_ascii=False, indent=0)
    print('to read', len(ids), 'in', k, 'jobs of', min(map(len, cut)), 'to', max(map(len, cut)))
if __name__ == '__main__': main()
