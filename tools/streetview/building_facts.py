"""Corrections to the building models from the façade readings: data/street_facts/buildings.json, read by tools/blender/build_tile.py.

  python3 tools/streetview/building_facts.py --dump DIR --work DIR --readings DIR [--review FILE] [--out FILE]

The dump must come from a build WITHOUT corrections (the heights and footprints readings were compared with). Three kinds of correction:
  h      the reader saw the roof and it is another height than the model ("height"), or saw storeys above the model's roof (then "least")
  parts  the footprint is several buildings of clearly different height ("split"): cut across, at the borders seen on the front
  gone   nothing stands there
--review: {"<front or building id>": "keep" | "gone" | {"h": m}} with "why:<id>" remarks: decisions made by looking again; they win.
"""
import argparse, collections, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readings
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
REPO = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

def cut(ring, f, bounds):
    """The footprint in slices across the front f, borders at the given distances along it; None where a slice falls apart."""
    P = Polygon(ring)
    if not P.is_valid: return None
    (ox, oy), (ux, uy), (nx, ny) = f['o'], f['u'], f['n']; pt = lambda u, d: (ox + ux * u + nx * d, oy + uy * u + ny * d); out = []
    for lo, hi in zip([-500] + bounds, bounds + [500]):
        q = P.intersection(Polygon([pt(lo, -500), pt(hi, -500), pt(hi, 500), pt(lo, 500)]))
        big = max(getattr(q, 'geoms', [q]), key=lambda g: g.area)
        if big.geom_type != 'Polygon' or big.area < 12 or big.area < .97 * q.area or big.interiors: return None
        out.append([[round(x, 2), round(y, 2)] for x, y in list(orient(big).exterior.coords)[:-1]])
    return out

def main():
    ap = argparse.ArgumentParser(); [ap.add_argument('--' + k, required=True) for k in ('dump', 'work', 'readings')]; ap.add_argument('--review'); ap.add_argument('--out', default=os.path.join(REPO, 'data/street_facts/buildings.json')); a = ap.parse_args()
    B = {}
    for p in glob.glob(os.path.join(a.dump, 't_*.json')):
        for b in json.load(open(p))['buildings']:
            if not b.get('dropped') and b.get('id'): B[b['id']] = b
    F = json.load(open(os.path.join(a.work, 'jobs.json')))['fronts']; R = readings.load(a.readings, F); rev = json.load(open(a.review)) if a.review else {}
    by = collections.defaultdict(list); out = {}; log = []
    for i, r in R.items(): by[F[i]['key']].append(i)
    for key, ids in sorted(by.items()):
        b = B.get(key); word = rev.get(key) or next((rev[i] for i in ids if i in rev), None)
        if not b or word == 'keep': continue
        if word == 'gone': out[key] = {'gone': True}; log.append((key, 'gone', ids)); continue
        if isinstance(word, dict): out[key] = word; log.append((key, 'review', word)); continue
        good = [i for i in ids if R[i]['segs'] and R[i]['view'] in ('clear', 'partial')]; good.sort(key=lambda i: -F[i]['L'])
        sp = next((i for i in good if R[i]['fit'] == 'split'), None)
        if sp:
            f = F[sp]; S = [s for s in R[sp]['segs'] if min(s['u'][1], f['L']) - max(s['u'][0], 0) > 2.5]; G = []
            for s in S:
                t = s['top'] if s.get('top_seen', True) else max(s['top'], f['H']); w = min(s['u'][1], f['L']) - max(s['u'][0], 0)
                if G and abs(t - G[-1][1]) < max(2.5, .15 * max(t, G[-1][1])): G[-1][1] = (G[-1][1] * G[-1][2] + t * w) / (G[-1][2] + w); G[-1][2] += w
                else: G.append([s['u'][0], t, w])
            opp = [i for i in good if i != sp and F[i]['n'][0] * f['n'][0] + F[i]['n'][1] * f['n'][1] < -.5]
            if len(G) > 1 and not opp:
                rings = cut(b['ring0'], f, [round(g[0], 2) for g in G[1:]])
                if rings: out[key] = {'parts': [{'ring': q, 'h': round(b['h'] + g[1] - f['H'], 1)} for q, g in zip(rings, G)]}; log.append((key, 'parts', sp, round(f['H'], 1), [round(g[1], 1) for g in G])); continue
                log.append((key, 'NOT CUT', sp, [round(g[1], 1) for g in G]))
            elif len(G) > 1: log.append((key, 'NOT CUT, opposite front', sp, [round(g[1], 1) for g in G]))
            elif G and abs(G[0][1] - f['H']) > max(2.5, .15 * f['H']): out[key] = {'h': round(b['h'] + G[0][1] - f['H'], 1)}; log.append((key, 'h', sp, round(f['H'], 1), round(G[0][1], 1)))
            continue
        c = []
        for i in good:
            s = max(R[i]['segs'], key=lambda s: s['u'][1] - s['u'][0]); c.append((i, R[i]['fit'], F[i]['H'], s['top'], s.get('top_seen', True)))
        hs = [q for q in c if q[1] == 'height']
        if not hs: continue
        i, _, H, t, seen = max(hs, key=lambda q: (q[4], F[q[0]]['L']))
        clash = [q for q in c if q[1] == 'ok' and q[4]]
        if clash: log.append((key, 'CLASH', i, round(H, 1), round(t, 1), [q[0] for q in clash])); continue
        if abs(t - H) < max(1.5, .1 * H) or (not seen and t < H): log.append((key, 'as is', i, round(H, 1), round(t, 1), seen)); continue
        out[key] = {'h': round(b['h'] + t - H, 1), **({} if seen else {'least': True})}; log.append((key, 'h', i, round(H, 1), round(t, 1), seen))
    for key, word in rev.items():  # decisions about buildings nobody read
        if key in B and key not in by and (word == 'gone' or isinstance(word, dict)): out[key] = {'gone': True} if word == 'gone' else word; log.append((key, 'review', word))
    for q in log: print(*q)
    print(len(out), 'buildings:', collections.Counter('gone' if 'gone' in v else 'parts' if 'parts' in v else 'h' for v in out.values()))
    os.makedirs(os.path.dirname(a.out), exist_ok=True); json.dump({'note': 'from street photos by tools/streetview/building_facts.py; h in metres; least: the roof was out of the picture', 'buildings': out}, open(a.out, 'w'), indent=0)
if __name__ == '__main__': main()
