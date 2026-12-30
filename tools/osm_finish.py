"""Last pass over data/taipei_osm.json: shared heights where bridge ways meet (no jump where OpenStreetMap changes the layer) and landmark heights that
OpenStreetMap lacks or has wrong.

  python3 tools/osm_finish.py [data/taipei_osm.json]

A bridge record is [class, layer, width dm, end0, end1, name, x0, y0, ...]. An end is 0 (free: the deck keeps its 6.5 m x layer), 1 (meets a street
on the ground) or, written here, the height in dm above the ground that all bridges at this node share: the mean of their decks, then moved as far as
grades of 6 % between nodes need. The heights are a rule, not a survey. Run after tools/prep_taipei_osm.py; running it twice changes nothing.
"""
import collections, json, math, sys
P = sys.argv[1] if len(sys.argv) > 1 else 'data/taipei_osm.json'
O = json.load(open(P)); br = O['bridges']; ends = collections.defaultdict(list); L = []
for i, b in enumerate(br):
    p = b[6:]; L.append(sum(math.dist(p[k:k + 2], p[k + 2:k + 4]) for k in range(0, len(p) - 2, 2)) / 10)
    for e in (0, 1):
        if b[3 + e] != 1: b[3 + e] = 0
        ends[tuple(p[:2] if e == 0 else p[-2:])].append((i, e))
H, ground = {}, set()
for q, l in ends.items():
    if any(br[i][3 + e] == 1 for i, e in l): H[q] = 0.0; ground.add(q)
    elif len(l) > 1: H[q] = sum(6.5 * br[i][1] for i, _ in l) / len(l)
node = lambda i, e: tuple(br[i][6:8] if e == 0 else br[i][-2:])
for _ in range(400):
    worst = 0
    for i in range(len(br)):
        a, b = node(i, 0), node(i, 1)
        if a not in H or b not in H or a == b: continue
        over = abs(H[a] - H[b]) - 0.06 * L[i]
        if over <= 1e-3 or (a in ground and b in ground): continue
        worst = max(worst, over); s = 1 if H[a] > H[b] else -1; wa, wb = (0, 1) if a in ground else (1, 0) if b in ground else (.5, .5)
        H[a] -= s * over * wa; H[b] += s * over * wb
    if worst < 0.05: break
# landmarks of the enlarged part whose OSM storeys give a wrong height: m, from the building model of the city (tpe3d) at the same place; 臺北郵局 from its four storeys
LM_H = {'國家攝影文化中心（原大阪商船株式會社臺北支店）': 13.0, '九西大樓': 16.2, '臺大牙醫學系': 8.3, '三井物產株式會社舊廈': 18.0, '臺北郵局': 20.8, '順益台灣原住民博物館美術分館': 12.7, '富邦美術館': 16.0,
        '臺北偶戲館': 16.7, '台北市客家文化會館': 14.9, '監察院廳舍': 15.6, '原臺北鐵道工場（台鐵舊禮堂）': 8.3, '臺北府城北門': 11.0, '國立臺灣博物館土銀展示館': 12.7}
for name, h in LM_H.items():
    parts = [l for l in O['landmarks'] if l['n'] == name]; top = max((l['h'] for l in parts), default=h)
    for l in parts:
        for k in ('h', 'mh', 'rh'): l[k] = round(l[k] * h / top, 1)
n = 0
for q, l in ends.items():
    if q in H and q not in ground:
        for i, e in l: br[i][3 + e] = max(6, round(H[q] * 10)); n += 1
json.dump(O, open(P, 'w'), ensure_ascii=False, separators=(',', ':'))
steep = [(round(abs(H[node(i, 0)] - H[node(i, 1)]) / L[i], 2), br[i][5], round(L[i])) for i in range(len(br)) if node(i, 0) in H and node(i, 1) in H and L[i] > 1 and abs(H[node(i, 0)] - H[node(i, 1)]) / L[i] > 0.08]
print('bridges', len(br), 'ends given a shared height', n, 'on the ground', len(ground), 'left over', round(worst, 2), 'steeper than 8 %', sorted(steep, reverse=True)[:12])
