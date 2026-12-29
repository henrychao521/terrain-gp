"""Which walls have an arcade (騎樓), from the photo readings: data/street_facts/arcades.json, read by tools/blender/build_tile.py.

  python3 tools/streetview/arcades.py --dump DIR --work DIR --readings DIR [--out data/street_facts/arcades.json]

--dump, --work, --readings: as for walls.py, which runs after the tiles were dumped again with this file in place.

One entry per footprint edge a driver sees, true or false. An edge is left out, and the building keeps what its parameters say, where
nobody could tell (the reading says null, or it covers less than half of the edge), where the parts of the reading disagree along the edge,
and where the wall stands more than 2.5 m behind the front that was read. Schools, offices of the state and temples get an arcade only when
arcade_review.json says yes. A blind check (2026-12-29, 30 fronts whose reading contradicts the model) agreed with 17 of 17 "yes" that could be
judged (3 more were not clear) but only with 7 of 9 "no" (1 not clear), so every "no" that would take away an arcade was looked at again:
arcade_review.json, "keep" = no entry.
"""
import argparse, collections, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import walls as W

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dump', required=True); ap.add_argument('--work', required=True); ap.add_argument('--readings', required=True); ap.add_argument('--out', default=os.path.join(W.REPO, 'data/street_facts/arcades.json')); a = ap.parse_args()
    B, _, fronts, R = W.load(a); review = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'arcade_review.json'))); by = collections.defaultdict(list); out = {}; stat = collections.Counter()
    for i, f in fronts.items(): by[f['key']].append((i, f))
    for key, edges in json.load(open(os.path.join(W.REPO, 'data/street_facts/front_edges.json'))).items():
        b = B[key]; ring = b['ring']; n = len(ring); public = (b.get('params') or {}).get('use') in ('institutional', 'religious')
        for i in edges:
            m = W.front_at(ring, i, by.get(key.split('#')[0], [])); r = m and R.get(m[1])
            if not W.usable(r): continue
            f = m[2]; ua, ub = W.along(ring, i, f); L = math.dist(ring[i], ring[(i + 1) % n]); c = collections.Counter(); say = review.get(m[1])
            for s in W.lay([W.norm_seg(s, 0) for s in r['segs']], f, ua, ub): c[s['arcade']] += min(s['U'][1], ub) - max(s['U'][0], ua)
            told = c[True] + c[False]; v = None if told < .5 * L else True if c[True] >= .6 * told else False if c[False] >= .6 * told else None
            back = sum(((ring[i][k] + ring[(i + 1) % n][k]) / 2 - f['o'][k]) * f['n'][k] for k in (0, 1)) < -2.5
            why = 'not known' if v is None else 'keep' if say == 'keep' else 'behind the front' if v and back else 'public' if v and public and say != 'yes' else None
            stat[why or v] += L
            if not why: out.setdefault(key, {})[str(i)] = v
    json.dump({'note': 'arcade per footprint edge from the photo readings (tools/streetview/arcades.py); edges left out keep what the parameters say', 'edges': dict(sorted(out.items()))}, open(a.out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('buildings', len(out), 'edges', sum(map(len, out.values())), {str(k): f'{v:.0f} m' for k, v in stat.items()})
if __name__ == '__main__': main()
