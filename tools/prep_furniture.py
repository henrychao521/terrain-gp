"""Pack the things that stand on Taipei's streets into data/furniture.json: what stands where, never how it looks (furniture.js draws it).

  python3 -I tools/prep_furniture.py <folder of the extracts>   (again whenever data/taipei_osm.json changes: the streets tell the signs of the expressways apart)

Input: one JSON per theme (bus, cabinets, hydrants, signs, signals, youbike, mrt_taxi, pavement_items, osm_extra), cut from the open data sets below to the
map's rectangle by tools/cut_opendata.py, in metres of its frame (TWD97 E299000 / N2766400). Each extract carries its sources (title, office, address, licence, date of the
data, date fetched); they are copied into the output, so the file says itself where it comes from. None of the fields read holds a person's name.
All from data.gov.tw / data.taipei, 政府資料開放授權條款第1版; the speed cameras and fences from OpenStreetMap (ODbL 1.0).

Output, whole decimetres, headings in degrees clockwise from north:
  names  texts used below
  sh     bus shelters            [x, y, length, depth, height, heading of the long side, name]
  pf     the long shelters of the bus lanes [x, y, length, depth, height, heading of the traffic they serve (-1: not known), name]
  bp     bus stop poles          [x, y, name (-1: none within reach), heading of the traffic they serve (-1)]
  cab    cabinets                [x, y, length, depth, heading (-1), kind] kind: index into cabk
  hyd    hydrants                [x, y]
  dk     YouBike docks, in rows  [x0, y0, x1, y1, n]. Taipei: the surveyed docks; New Taipei: its list has the point and the number of docks of a station,
         the one row along the nearest street is a rule (a guess)
  sg     signs the city lists by kind [x, y, code, supplementary text (-1)]; the list gives no direction
  sp     sign poles of the pavement survey [x, y]; what they carry is not in the source
  pl     signal poles of the pavement survey [x, y]
  mrt    station entrances       [x, y, name, number]
  bo     bollards [x, y];  bn bins (the current list) [x, y];  be benches [x, y, length, heading];  pb post boxes [x, y, type]
  cam    speed cameras [x, y];  fe fences [x, y, x, y, ...]
  ga     sign bridges read off street photos [x, y of a point under the boards, heading of the traffic, kind, boards]: position from the picture's
         geometry (two pictures agree within 1 m on the first, the others are single sightings, a few metres out along the road); one shelter and one entrance sign are read off a photo too (SEEN)
"""
import collections, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from area import SX, SY, Y0
# the signs of the city list that are drawn: text -> code. Left out: direction signs (the list gives no names for them), signs of the expressways, lane drops and other rare ones
SIGN = {'禁止左轉': 'nl', '禁止右轉': 'nr', '禁止左右轉': 'nlr', '禁止迴車': 'nu', '禁止任何車輛進入': 'ne', '禁止機踏車進入': 'nm', '禁止大貨車及聯結車進入': 'nt', '禁止臨時停車': 'ns', '禁止停車': 'np', '最高速限30': 'l30',
        '最高速限40': 'l40', '最高速限50': 'l50', '最高速限60': 'l60', '多事故路段請小心駕駛': 'ac', '當心行人': 'pd', '靠右行駛': 'kr', '機慢車兩段左轉': 'tl'}
CABK = {'變電箱': 0, '變壓器': 0, '高架變電箱': 0, '電力開關箱': 0, '開關箱': 0, '分電箱': 0, '電信箱': 1, '電信交接箱': 1, 'FRP電箱': 1, '號誌箱': 2, '路燈箱': 2, '電源箱': 2, '地面置箱': 2, '電動機車電池交換站': 3}
GANTRY = [ # 艋舺大道 eastbound, three boards on a bridge; lane boards on arms from the median; the bus lane board
  [1175.4, 3131.1, 73, 'bridge', ['台北車站|Taipei Station|u', '萬華車站|WanHua Station|u', '西園路|XiYuan Rd.|r']], [1128.2, 3117.0, 71, 'arm', ['lanes:lssr']], [1396.5, 3118.6, 103, 'arm', ['lanes:lssssr']],
  [4860.4, 2840.9, 157, 'bus', ['公車專用|Exclusive Bus Lane|d']], [4218.8, 3363.2, 193, 'arm', ['lanes:lss']]]
# single things seen in a photo that no list has at that spot: a shelter and an entrance sign beside 羅斯福路一段, at the station
SEEN = {'sh': [[3352.0, 3055.5, 2.8, 1.5, 2.6, 143, '捷運中正紀念堂站(羅斯福)']], 'mrt': [[3354.6, 3049.2, '中正紀念堂站', '']]}

def main(src, dst):
    L = lambda n: json.load(open(os.path.join(src, n + '.json'), encoding='utf8')); d = lambda v: round(v * 10); on = lambda x, y: 0 < x < SX and Y0 < y < SY
    names, idx, cut = [], {}, collections.Counter()
    def name(s):
        if not s: return -1
        if s not in idx: idx[s] = len(names); names.append(s)
        return idx[s]
    osm = json.load(open(os.path.join(HERE, '..', 'data', 'taipei_osm.json'), encoding='utf8')); roads = [(r[0], r[5], [(r[i] / 10, r[i + 1] / 10) for i in range(6, len(r) - 1, 2)]) for r in osm['roads']]
    def road(x, y, want): # distance to the nearest street that satisfies want(class, layer)
        b = 1e9
        for c, lay, p in roads:
            if not want(c, lay): continue
            for (ax, ay), (bx, by) in zip(p, p[1:]):
                if min(ax, bx) - b > x or max(ax, bx) + b < x or min(ay, by) - b > y or max(ay, by) + b < y: continue
                dx, dy = bx - ax, by - ay; f = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1))); b = min(b, math.hypot(x - ax - dx * f, y - ay - dy * f))
        return b
    CP = {'N': 0, 'NE': 45, 'E': 90, 'SE': 135, 'S': 180, 'SW': 225, 'W': 270, 'NW': 315}; head = lambda b: CP.get(b, -1)
    bus = L('bus'); sh, pf = [], []
    for s in bus['shelters']: sh.append([d(s[0]), d(s[1]), d(s[2]), d(s[3]), 26, round(s[4]), name(s[5])])
    for s in bus['shelters_dated']:
        x, y, l, w, h, _, stop, b, at = s
        if at >= 0 or not l or l < 2.4: cut['shelter listed twice or without a size'] += 1; continue
        if l > 8: # the same platform is listed more than once: one long shelter for each stop and direction
            o = next((q for q in pf if q[6] == name(stop) and q[5] == head(b)), None)
            if o: o[0], o[1] = (o[0] + d(x)) // 2, (o[1] + d(y)) // 2; cut['long shelter listed twice'] += 1; continue
            pf.append([d(x), d(y), d(l), d(w or 1.5), d(h or 2.6), head(b), name(stop)])
        else: sh.append([d(x), d(y), d(l), d(w or 1.5), d(h or 2.6), -1, name(stop)])
    bp = [[d(p[0]), d(p[1]), name(p[2]), head(p[3])] for p in bus['poles']]
    cab = []
    for c in L('cabinets')['cabinets']:
        x, y, a, b, h, kind = c[:6]
        if kind not in CABK or not a or not b: cut['cabinet of another kind'] += 1; continue
        if a > 4 or b > 2.4: cut['cabinet drawn as a whole enclosure'] += 1; continue
        cab.append([d(x), d(y), max(3, d(a)), max(2, d(b)), -1 if h is None else round(h) % 180, CABK[kind]])
    hyd = [[d(q[0]), d(q[1])] for q in L('hydrants')['above_ground']]
    by = collections.defaultdict(list); yb = L('youbike')
    for x, y, st, h in yb['docks']: by[st, 0 if h is None else round(h)].append((x, y, h or 0))
    dk = []
    for _, q in sorted(by.items()):
        t = math.radians(q[0][2]); u = (math.sin(t), math.cos(t)); q.sort(key=lambda p: p[0] * u[0] + p[1] * u[1]); run = [q[0]]; runs = []
        for p in q[1:]:
            a = run[-1]; s = (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]; w = abs((p[0] - a[0]) * u[1] - (p[1] - a[1]) * u[0])
            if .35 < s < 1.3 and w < .3: run.append(p)
            else: runs.append(run); run = [p]
        for r in runs + [run]: dk.append([d(r[0][0]), d(r[0][1]), d(r[-1][0]), d(r[-1][1]), len(r)])
    def along(x, y): # direction of the nearest street on the ground, lanes too
        b, u = 1e9, (1, 0)
        for p in ground:
            for (ax, ay), (bx, by) in zip(p, p[1:]):
                if min(ax, bx) - b > x or max(ax, bx) + b < x or min(ay, by) - b > y or max(ay, by) + b < y: continue
                dx, dy = bx - ax, by - ay; l = math.hypot(dx, dy) or 1; f = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / l / l)); e = math.hypot(x - ax - dx * f, y - ay - dy * f)
                if e < b: b, u = e, (dx / l, dy / l)
        return u
    ground = [p for _, lay, p in roads if lay == 0] + [[(r[i] / 10, r[i + 1] / 10) for i in range(6, len(r) - 1, 2)] for r in osm.get('alleys', [])]
    for x, y, _, n in yb.get('stations_nwt', []):
        if n > 1 and on(x, y): u = along(x, y); h = (min(n, 34) - 1) * .65 / 2; dk.append([d(x - u[0] * h), d(y - u[1] * h), d(x + u[0] * h), d(y + u[1] * h), min(n, 34)])
    sg = []; S = L('signs')
    for x, y, _, no, text, sup, _f in S['classed']:
        c = SIGN.get(text)
        if not c or not on(x, y): cut['sign not drawn'] += 1; continue
        if '匝道' in sup or road(x, y, lambda c, l: c == 0 or l > 0) < road(x, y, lambda c, l: c > 0 and l == 0) + 4 or c == 'l60' and road(x, y, lambda c, l: 0 < c <= 2 and l == 0) > 14: cut['sign of an expressway or a ramp'] += 1; continue
        sup = sup if any(k in sup for k in '禁逾餘-') else ''; sg.append([d(x), d(y), c, name(sup)])
    sp = [[d(q[0]), d(q[1])] for q in S['poles']]; pl = [[d(q[0]), d(q[1])] for q in L('signals')['poles']]; M = L('mrt_taxi'); mrt = [[d(e[0]), d(e[1]), name(e[2].split('出口')[0]), e[3]] for e in M['exits']]
    for s in SEEN['sh']: sh.append([d(v) for v in s[:5]] + [s[5], name(s[6])])
    for s in SEEN['mrt']: mrt.append([d(s[0]), d(s[1]), name(s[2]), s[3]])
    P = L('pavement_items'); K = P['kinds']; bo = [[d(q[0]), d(q[1])] for q in P['points'] if K[q[2]] in ('停車阻', '墩柱')]
    bn = [[d(q[0]), d(q[1])] for q in P['bins_env']]; be = [[d(q[0]), d(q[1]), max(6, min(24, d(q[2]))), round(q[4]) % 180] for q in P['benches'] if q[2] < 4]; pb = [[d(q[0]), d(q[1]), 1 if '限時' in q[2] and '普通' in q[2] else 0] for q in P['post_boxes']]
    O = L('osm_extra'); cam = [[d(q[0]), d(q[1])] for q in O['speed_cameras']]; fe = []
    for _, kind, p in O['fences']:
        f = []
        for x, y in p: f += [d(x), d(y)]
        fe.append(f)
    src_ = [] # every source once
    for n in ('bus', 'cabinets', 'hydrants', 'youbike', 'signs', 'signals', 'mrt_taxi', 'pavement_items', 'osm_extra'):
        for s in L(n)['meta']['sources']:
            if 'openstreetmap' in s['url']: continue
            t = [s['title'], s['org'], s['url'], s.get('metadata_updated', '')]
            if t not in src_: src_.append(t)
    out = {'meta': {'made by': 'tools/prep_furniture.py', 'frame': 'dm, TWD97 E299000 / N2766400', 'licence': '政府資料開放授權條款-第1版 (https://data.gov.tw/license); cam and fe: © OpenStreetMap contributors, ODbL 1.0; ga: positions read off street photos', 'fetched': '2026-12-29/31', 'sources (title, office, address, date the data.gov.tw entry was last updated)': src_},
           'names': names, 'cabk': ['power', 'telecom', 'signals and lamps', 'battery swap'], 'sh': sh, 'pf': pf, 'bp': bp, 'cab': cab, 'hyd': hyd, 'dk': dk, 'sg': sg, 'sp': sp, 'pl': pl, 'mrt': mrt, 'bo': bo, 'bn': bn, 'be': be, 'pb': pb, 'cam': cam, 'fe': fe,
           'ga': [[d(g[0]), d(g[1])] + g[2:] for g in GANTRY]}
    for k in ('sh', 'pf', 'bp', 'cab', 'hyd', 'sg', 'sp', 'pl', 'mrt', 'bo', 'bn', 'be', 'pb', 'cam'): out[k] = [q for q in out[k] if on(q[0] / 10, q[1] / 10)]
    s = json.dumps(out, ensure_ascii=False, separators=(',', ':')).replace('],"', '],\n"'); open(dst, 'w', encoding='utf8').write(s)
    print({k: len(v) for k, v in out.items() if isinstance(v, list)}, 'docks', sum(r[4] for r in dk)); print('left out', dict(cut)); print(collections.Counter(q[2] for q in out['sg'])); print(len(s.encode()) // 1024, 'KB')

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1], os.path.join(HERE, '..', 'data', 'furniture.json'))
