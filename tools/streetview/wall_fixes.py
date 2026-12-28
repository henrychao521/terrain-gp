"""Corrections to models/taipei/<tile>.walls.json that the readings do not carry: run after walls.py (running it twice changes nothing).

  python3 tools/streetview/wall_fixes.py [models/taipei]

A wall is named by its two ends (metres of the map), not by its number, so a new walls.json keeps its corrections."""
import json, os, sys
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'models', 'taipei')
OLD_SIDE = dict(n=26, g=4.5, c='c4c8cc', m='stone', o=0, ac=0, tr='none', r=[[2, 9, [['panel', 1.6], ['glass', 5.6], ['panel', 1.8], ['glass', 5.6], ['panel', 1.6]]], [10, 99, [['panel', 4.4], ['fins', 3.0], ['panel', 4.4], ['small', 1.6], ['panel', 1.4]]]])
WEST = dict(n=15, g=4.5, c='a9aeb1', m='stone', o=0, ac=0, tr='none', r=[[2, 3, [['glass', 4.0]]], [4, 99, [['panel', 2.6], ['fins', 1.6], ['panel', 3.4], ['fins', 2.4]]]])
RIBS = dict(n=15, g=4.5, c='6d7a83', m='stone', o=0, ac=0, tr='piers', tc='5c6870', r=[[2, 99, [['panel', 3.0]]]])
FIX = {  # the two towers of Wanhua station, from street photos of 2021 and 2024: pale stone with upright slits over a glazed base; ribbed blue-grey ends
    # (the front of the west tower had been read as one storey of 48 m: a shop picture as tall as the house)
    't_1_4': [((1308.14, 3120.21), (1267.64, 3117.02), WEST, ['lobby']), ((1312.81, 3122.04), (1304.03, 3123.69), WEST, ['lobby']), ((1304.03, 3123.69), (1266.7, 3120.74), WEST, ['lobby']),
              ((1267.64, 3117.02), (1268.82, 3101.96), RIBS, None), ((1309.38, 3105.16), (1309.09, 3108.81), RIBS, None), ((1313.66, 3111.34), (1312.81, 3122.04), RIBS, None), ((1266.7, 3120.74), (1266.92, 3117.93), RIBS, None)],
    't_2_4': [((1401.27, 3165.87), (1402.07, 3148.93), OLD_SIDE, None), ((1492.05, 3149.86), (1491.39, 3159.26), OLD_SIDE, None)],
}
for t, L in FIX.items():
    p = os.path.join(R, t + '.walls.json'); s = open(p, encoding='utf-8').read(); d = json.loads(s); n = 0
    for a, b, f, shop in L:
        w = next((w for w in d['walls'] if max(abs(w['a'][0] - a[0]), abs(w['a'][1] - a[1]), abs(w['b'][0] - b[0]), abs(w['b'][1] - b[1])) < .05), None)
        if not w: print('not found', t, a, b); continue
        for q in w['s']: q.update(f); q.pop('cut', None); q.pop('b', None)
        if shop: w['h'] = [[shop[0], h[1], h[2]] if h[0] in ('unknown', 'office') else h for h in w['h']]
        n += 1
    out = json.dumps(d, ensure_ascii=False, separators=(',', ':') if '": ' not in s[:300] else None); open(p, 'w', encoding='utf-8').write(out); print(t, n, 'walls', len(s), '->', len(out))
