#!/usr/bin/env python3
"""Cut the city's open data to the map's rectangle: the extracts tools/prep_ground.py and tools/prep_furniture.py read.

  python3 -I tools/cut_opendata.py <raw folder> <taiwan.osm.pbf> <output folder> [--nwt <raw folder of New Taipei>] [--old]

raw folder  the city-wide downloads, one folder per data set (number of the data.gov.tw entry), each group with a manifest.json
            (title, office, licence, dates, address of every file): gov, gov2, gov3. None is cut to the map, so another rectangle needs no new download.
            All 政府資料開放授權條款-第1版. Only the columns named below are read; no field that holds a person's name or number is.
osm.pbf     the extract the roads come from: speed cameras, fences and the borders of the districts (ODbL 1.0)
--nwt       New Taipei's own lists (data.ntpc.gov.tw, same licence), one folder per number of data.gov.tw with 0.csv: 123962 street lamps, 123091 bus
            stops, 146969 YouBike, 123740 speed cameras. They fill what the city's surveys do not reach: 永和, 中和 and the edges of 新店 and 板橋. New Taipei
            publishes no cabinets, signs, signal poles, covers (but the hydrants of 128639, which also cover 永和 and 中和), benches, bollards or
            bins, and trees only as numbers per street: there is none of that there. By rule, not from the lists: the height of a lamp the list
            gives none for (the median of the lamps of the same power), one light per post, the place of a stop pole (the point of the live list).
--old       the rectangle before 2026-12 (5600 x 4200 m), to compare with the extracts of that map

Needs numpy, scipy, shapely, pyproj, osmium (pyosmium). About 2 minutes. Everything written is in metres of the map's frame (tools/area.py), headings in
degrees clockwise from north. What two lists of the same thing have in common is taken once; how far they lie apart is printed.
"""
import collections, csv, json, math, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I leaves it out
import numpy as np
import osmium
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely import contains_xy, wkb
from shapely.geometry import shape
from shapely.ops import unary_union
from area import E0, N0, SX, SY, Y0, OLD_SX, OLD_SY

NWT = sys.argv.pop(sys.argv.index('--nwt') + 1) if '--nwt' in sys.argv else None
args = [a for a in sys.argv[1:] if a[:2] != '--']
if len(args) != 3: sys.exit(__doc__)
RAW, PBF, OUT = args; W, H, S0 = (OLD_SX, OLD_SY, 0) if '--old' in sys.argv else (SX, SY, Y0)
Counter, defaultdict = collections.Counter, collections.defaultdict
T = Transformer.from_crs(4326, 3826, always_xy=True); r2 = lambda v: round(float(v), 2)
def xy(lo, la): x, y = T.transform(np.asarray(lo, float), np.asarray(la, float)); return x - E0, y - N0
inn = lambda x, y: 0 <= x <= W and S0 <= y <= H
P = lambda q: np.array([[a['x'], a['y']] for a in q], float).reshape(-1, 2)
man, at = {}, {}
for g in ('gov', 'gov2', 'gov3'):
    for i, m in json.load(open(f'{RAW}/{g}/manifest.json', encoding='utf8')).items(): man[i] = m; at[i] = f'{RAW}/{g}/{i}'
def src(*ids): return [dict(title=man[i]['title'], org=man[i]['org'], url='https://data.gov.tw/dataset/' + i, licence='政府資料開放授權條款-第1版 (https://data.gov.tw/license)', metadata_updated=man[i]['meta_updated'][:10], fetched=man[i]['fetched']) for i in ids]
NEW = {'123962': ('新北市路燈資料', '新北市政府', '2026-11-02'), '123091': ('新北市公車站位資訊', '新北市政府交通局', '2026-12-28'), '146969': ('新北市YouBike2.0', '新北市政府交通局', '2026-12-22'), '123740': ('新北市固定式測速照相', '新北市政府警察局', '2026-12-07')}
def nwt(i):  # rows of a list of New Taipei with their place
    if not NWT: return []
    o = []
    for r in csv.DictReader(open(f'{NWT}/{i}/0.csv', encoding='utf-8-sig', errors='replace')):
        try: x, y = (float(r['x']) - E0, float(r['y']) - N0) if 'x' in r else map(float, xy(r.get('longitude') or r['lng'], r.get('latitude') or r['lat']))
        except (ValueError, KeyError): continue
        if inn(x, y): o.append((x, y, r))
    return o
def nsrc(*ids): return [dict(title=NEW[i][0], org=NEW[i][1], url='https://data.gov.tw/dataset/' + i, licence='政府資料開放授權條款-第1版 (https://data.gov.tw/license)', metadata_updated=NEW[i][2], fetched='2026-12-30/31') for i in ids] if NWT else []
def rows(i, k=0, enc='utf-8-sig'): return csv.DictReader(open(f'{at[i]}/{k}.csv', encoding=enc, errors='replace'), skipinitialspace=True)
def survey(i):  # the pavement survey of the city, GeoJSON: what (Name), where, outline
    o = []
    for f in json.load(open(f'{at[i]}/0.json', encoding='utf8'))['features']:
        p = f['properties']; x, y = p['X_3826'] - E0, p['Y_3826'] - N0
        if inn(x, y): o.append(dict(n=p.get('Name') or p.get('NAME'), x=x, y=y, g=f['geometry']))
    return o
REC, FLD = re.compile(r'(?s)<gml:featureMember>\s*<(UTL_[^ >]+)[^>]*>(.*?)</\1>'), re.compile(r'(?s)<([^\s:/>]+)>([^<]*)</\1>')
KEEP = {'設施名稱', '蓋部寬度', '蓋部長度', '尺寸單位', '孔蓋型態', '使用狀態', '資料狀態', '設施長度', '設施寬度', '設施高度'}
def utility(i, k=0):  # the register of buried utilities (公共管線圖資), GML
    o = []
    for _, b in REC.findall(open(f'{at[i]}/{k}.xml', encoding='utf8', errors='replace').read()):
        c = re.search(r'<gml:coordinates>([^<]+)<', b) or re.search(r'<gml:pos(?:List)?[^>]*>([^<]+)<', b)
        if not c: continue
        v = [float(q) for q in re.split(r'[ ,]+', c[1].strip())]; x, y = v[0] - E0, v[1] - N0
        if not inn(x, y): continue
        d = {n: w.strip() for n, w in FLD.findall(b) if n in KEEP and w.strip()}; z = re.search(r'timePosition>([^<]+)<', b); d.update(x=round(x, 2), y=round(y, 2), date=z and z[1]); o.append(d)
    return o
def rect(g):  # centre, long side, short side, heading of the long side (0-180) of the smallest rectangle round a polygon
    s = shape(g); q = s.minimum_rotated_rectangle
    if q.geom_type != 'Polygon': return [r2(s.centroid.x - E0), r2(s.centroid.y - N0), 0, 0, 0]
    c = np.array(q.exterior.coords); a, b = c[1] - c[0], c[2] - c[1]; la, lb = np.hypot(*a), np.hypot(*b); e = a if la >= lb else b; m = c[:4].mean(0) - [E0, N0]
    return [r2(m[0]), r2(m[1]), r2(max(la, lb)), r2(min(la, lb)), round(float(np.degrees(np.arctan2(e[0], e[1]))) % 180) % 180]
def write(name, sources, **data):
    d = dict(meta=dict(frame=f'metres, [E-{E0}, N-{N0}], TWD97 TM2 (EPSG:3826), {W} x {H} m from Y {S0}; headings are degrees clockwise from north', sources=sources, counts={k: len(v) for k, v in data.items()}), **data)
    s = json.dumps(d, ensure_ascii=False, separators=(',', ':')); open(f'{OUT}/{name}.json', 'w', encoding='utf8').write(s + '\n'); print(name, d['meta']['counts'], len(s.encode()) // 1024, 'KB', flush=True)
only = lambda q, *n: [a for a in q if a['n'] in n]; pt = lambda q: [[r2(a['x']), r2(a['y'])] for a in q]
def apart(A, B, name):  # median distance of the pairs that are each other's nearest within 5 m, inside the map of before and in what was added
    A, B = np.asarray(A, float).reshape(-1, 2), np.asarray(B, float).reshape(-1, 2)
    if not len(A) or not len(B): return
    d, i = cKDTree(B).query(A); _, j = cKDTree(A).query(B); m = (j[i] == np.arange(len(A))) & (d < 5); old = (A[:, 0] <= OLD_SX) & (A[:, 1] <= OLD_SY) & (A[:, 1] >= 0)
    for t, q in (('old rectangle', m & old), ('added', m & ~old)):
        if q.any(): v = B[i[q]] - A[q]; print(f'  {name}, {t}: {q.sum()} pairs, median {np.median(d[q]):.2f} m, median offset {np.median(v[:, 0]):+.2f} {np.median(v[:, 1]):+.2f}')

def osm():
    fences, cams = [], []
    for o in osmium.FileProcessor(PBF).with_locations().with_filter(osmium.filter.KeyFilter('barrier', 'highway')):
        if o.is_node() and o.tags.get('highway') == 'speed_camera': cams.append((o.location.lon, o.location.lat))
        elif o.is_way() and o.tags.get('barrier') == 'fence':
            q = [(n.location.lon, n.location.lat) for n in o.nodes if n.location.valid()]
            if len(q) > 1 and 121 < q[0][0] < 122 and 24.8 < q[0][1] < 25.3: fences.append((o.tags.get('fence_type', ''), q))
    C = [[r2(x), r2(y)] for x, y in (xy(*c) for c in cams) if inn(x, y)]; F = []
    for t, q in fences:
        x, y = xy(*zip(*q))
        if inn(*xy((min(a[0] for a in q) + max(a[0] for a in q)) / 2, (min(a[1] for a in q) + max(a[1] for a in q)) / 2)): F.append([t, '', [[r2(a), r2(b)] for a, b in zip(x, y)]])
    n = len(C); C += [[r2(x), r2(y)] for x, y, r in nwt('123740') if not C or cKDTree(C).query([x, y])[0] > 30]; print('speed cameras of New Taipei that OSM has not', len(C) - n)
    write('osm_extra', nsrc('123740') + [dict(title='OpenStreetMap, ' + os.path.basename(PBF), org='© OpenStreetMap contributors', url='https://www.openstreetmap.org/copyright', licence='ODbL 1.0')], speed_cameras=C, fences=F)

def districts(cell=100):  # which district lies at the centre of every square: ny rows from the south, one letter each ('.': none of Taipei's)
    ALL = TPE + NTP; assert len(D) == len(ALL), sorted(set(ALL) - set(D))
    nx, ny = -(-W // cell), -(-(H - S0) // cell); X, Y = np.meshgrid((np.arange(nx) + .5) * cell + E0, (np.arange(ny) + .5) * cell + N0 + S0); lo, la = Transformer.from_crs(3826, 4326, always_xy=True).transform(X, Y); g = np.full(X.shape, '.')
    for i, n in enumerate(ALL): g[contains_xy(D[n], lo, la)] = chr(97 + i)
    json.dump(dict(cell=cell, nx=nx, ny=ny, y0=S0, names=ALL, rows=[''.join(r) for r in g], source='© OpenStreetMap contributors, ODbL 1.0, ' + os.path.basename(PBF)), open(OUT + '/districts.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    c = Counter(''.join(''.join(r) for r in g)); print('districts, km2 of the map', {n: round(c[chr(97 + i)] * cell * cell / 1e6, 2) for i, n in enumerate(ALL) if c[chr(97 + i)]}, 'none', round(c['.'] * cell * cell / 1e6, 2))
NTP = ['永和區', '中和區', '新店區', '板橋區']
TPE = ['中正區', '大同區', '中山區', '松山區', '大安區', '萬華區', '信義區', '士林區', '北投區', '內湖區', '南港區', '文山區']

def border():  # the districts of both cities
    global D, NTB
    B, fab = osmium.filter.TagFilter(('boundary', 'administrative')), osmium.geom.WKBFactory(); D = {}
    for a in osmium.FileProcessor(PBF).with_areas(B).with_filter(B):
        if a.is_area() and a.tags.get('admin_level') == '7' and a.tags.get('name') in TPE + NTP:
            q = wkb.loads(fab.create_multipolygon(a), hex=True)
            if 121.4 < q.centroid.x < 121.68: D[a.tags['name']] = q  # Keelung and Taichung have districts of the same names
    NTB = unary_union([D[n] for n in NTP])

def main():
    os.makedirs(OUT, exist_ok=True); border()
    pole, oth, othp, box, boxp, hole, tree = [survey(i) for i in ('134911', '134914', '134913', '134916', '134929', '135221', '134908')]
    # --- lamps: the list of the parks office lies 2.08 m south and 0.15 m east of the surveyed frame (found on the map of before; apart() shows whether it holds in the added part)
    L, n = [], lambda r, k: float(r[k]) if re.fullmatch(r'\d+(\.\d+)?', r[k].strip()) else None
    for r in json.load(open(at['128270'] + '/0.json', encoding='utf8')):
        if not r['TWD97X']: continue
        x, y = float(r['TWD97X']) - E0 - .15, float(r['TWD97Y']) - N0 + 2.08
        if inn(x, y): h = n(r, 'LightHeight'); L.append([x, y, h if h and 2 <= h <= 20 else None, int(n(r, 'Quantity') or 1), n(r, 'LightWatt1') and round(n(r, 'LightWatt1')), n(r, 'LightYear') and int(n(r, 'LightYear')), 1])
    sl = P(only(pole, '燈桿')); a = np.array([l[:2] for l in L]); apart(a, sl, 'lamps against the surveyed posts'); d, ix = cKDTree(sl).query(a); _, ia = cKDTree(a).query(sl); used = set()
    for i, l in enumerate(L):
        if d[i] < 2.5 and ia[ix[i]] == i: l[0], l[1], l[6] = sl[ix[i]][0], sl[ix[i]][1], 2; used.add(ix[i])
    dl = cKDTree(a).query(sl)[0]; L += [[sl[k][0], sl[k][1], None, None, None, None, 0] for k in range(len(sl)) if k not in used and dl[k] > 4]
    q, N = cKDTree([l[:2] for l in L]), {}
    for x, y, r in nwt('123962'):
        m = re.match(r'[\d.]+', r['height']); h = float(re.sub(r'\.+', '.', m[0])) if m else None; w = n(r, 'power')
        if q.query([x, y])[0] > 3: N.setdefault((round(x), round(y)), [x, y, h if h and 2 <= h <= 20 else 0 if h else None, 1, w and round(w), None, 3])  # 1.5 m: the low lamps of parks and river banks; the list has some lamps twice
    by = defaultdict(list); [by[l[4]].append(l[2]) for l in N.values() if l[2]]; miss = 0
    for l in N.values():
        if l[2] is None and l[4] and len(by[l[4]]) > 9: l[2] = float(np.median(by[l[4]])); l[6] = 4; miss += 1
    L += [l[:2] + [l[2] or None] + l[3:] for l in N.values()]
    print('lamps: 4 New Taipei, height by rule, 3 New Taipei, 2 listed and surveyed, 1 listed only, 0 surveyed only', Counter(l[6] for l in L)); write('lamps', src('128270', '134911') + nsrc('123962'), lamps=[[r2(l[0]), r2(l[1])] + l[2:] for l in L])
    # --- hydrants above ground
    hy = [(float(r['97X座標']) - E0, float(r['97Y座標']) - N0, r['型式']) for r in rows('128639') if r['97X座標']]; hy = [h for h in hy if inn(h[0], h[1])]
    A = [[x, y, 1] for x, y, t in hy if '地上' in t]; sh = P(only(pole, '立式消防栓')); apart([h[:2] for h in A], sh, 'hydrants against the survey'); dd, ii = cKDTree([h[:2] for h in A]).query(sh)
    for i in set(ii[dd < 2.5]): A[i][2] = 3
    write('hydrants', src('128639', '134911'), above_ground=[[r2(a), r2(b), c] for a, b, c in A + [[x, y, 2] for (x, y), q in zip(sh, dd) if q >= 2.5]])
    # --- covers in road and pavement: [x, y, width cm (0: not stated), length cm (0: a round lid), probably paved over, surveyed, utility]
    U, CV, unit = [], [], {'0': .1, '2': 1, '3': 100}
    def cov(name, q): u = len(U); U.append(name); CV.extend(a + [u] for a in q)
    def lids(q):
        o = []
        for a in q:
            if a.get('使用狀態') == '1': continue
            k = unit.get(a.get('尺寸單位'), 0); w, l = (float(a.get(c) or 0) * k for c in ('蓋部寬度', '蓋部長度')); w = round(w) if 15 <= w <= 400 else 0; l = round(l) if 15 <= l <= 400 else 0
            o.append([a['x'], a['y'], w, l, int(a.get('孔蓋型態') == '1'), int(a.get('資料狀態') == '0')])
        return o
    for nm, q in (('power (distribution)', [('146013', 0)]), ('water', [('146007', 0)]), ('sewer', [('156865', 0), ('156865', 1)]), ('storm drain', [('146003', 0)]), ('telecom', [('146024', 0)]), ('cable tv', [('146018', 0)]), ('police signal', [('146021', 0)]),
                  ('cable duct', [('156878', 0)]), ('gas', [('146002', 0)]), ('traffic signal power', [('156858', 0)])): cov(nm, lids([a for i in q for a in utility(*i)]))
    cov('water valve', [[a['x'], a['y'], 0, 0, 0, int(a.get('資料狀態') == '0')] for a in utility('146005')]); cov('hydrant, underground', [[r2(x), r2(y), 0, 0, 0, 1] for x, y, t in hy if '地下' in t])
    for nm in ('電信孔', '污水人孔', '電力孔', '制水閥', '其他人手孔', '瓦斯閥', '雨水人孔'): cov('pavement survey: ' + nm, [[r2(a['x']), r2(a['y']), 0, 0, 0, 1] for a in only(hole, nm)])
    write('covers', src('146013', '146007', '156865', '146003', '146005', '128639', '135221', '146024', '146018', '146021', '156878', '146002', '156858'), utilities=U, covers=CV)
    # --- cabinets: [x, y, long side, short side, heading of the long side, kind, height, source]. source p: surveyed outline, s: surveyed point, u: utility point with a stated size
    B = [rect(a['g']) + [a['n'], None, 'p'] for a in box if a['n'] != '廢棄墩座'] + [[r2(a['x']), r2(a['y']), 0, 0, None, a['n'], None, 's'] for a in boxp]; f = lambda a, k: float(a.get(k) or 0); long = lambda a: sorted((f(a, '設施長度'), f(a, '設施寬度')))[::-1]
    t = cKDTree([b[:2] for b in B]); sig = utility('156860')
    for a in utility('146011'):
        if a.get('設施名稱') in ('變壓器', '電力開關箱', '開關箱', '電動機車電池交換站') and t.query([a['x'], a['y']])[0] >= 2.5: B.append([a['x'], a['y'], *long(a), None, a['設施名稱'], f(a, '設施高度') or None, 'u'])
    for a in utility('156856'):
        if a.get('設施名稱') == '分電箱': B.append([a['x'], a['y'], *long(a), None, '分電箱', f(a, '設施高度') or None, 'u'])
    t = cKDTree([b[:2] for b in B])
    for q, nms, r in ((sig, {'控制器', '號誌控制器', 'FRP電箱', '電源箱'}, 2.5), (utility('146022'), {'電信交接箱', '地面置箱'}, 5)):
        for a in q:
            if a.get('設施名稱') not in nms or a.get('使用狀態') == '1' or t.query([a['x'], a['y']])[0] < r: continue
            h = f(a, '設施高度'); B.append([a['x'], a['y'], *long(a), None, '號誌箱' if a['設施名稱'] in ('控制器', '號誌控制器') else a['設施名稱'], h if .7 <= h <= 2.5 else None, 'u'])
    write('cabinets', src('134916', '134929', '146011', '156856', '156860', '146022'), cabinets=B)
    # --- signal poles and signs
    write('signals', src('134911'), poles=pt(only(pole, '號誌')))
    CL, clean = [], lambda q: re.sub('[\ue000-\uf8ff]', '', q or '').strip()
    for k in (0, 1):
        for r in rows('147152', k):
            if not r['座標X-TWD97']: continue
            x, y = float(r['座標X-TWD97']) - E0, float(r['座標Y-TWD97']) - N0; c = clean(r['標誌內容'])
            if inn(x, y): m = re.match(r'[△＃＜<]?(\d+(?:_[0-9A-Za-z]+)?)(.*)', c); CL.append([r2(x), r2(y), r['標誌型式'], m[1] if m else '', clean(m[2] if m else c), clean(r['附牌']), k])
    write('signs', src('147152', '134911', '134913'), classed=CL, poles=[[r2(a['x']), r2(a['y']), a['n']] for a in only(pole, '標誌', '標示牌') + only(othp, '標誌', '標示牌')])
    # --- buses: the surveyed poles and shelters, with the name of the nearest stop of the live list
    st = {}
    for r in json.load(open(at['128743'] + '/1.json', encoding='utf8')):
        x, y = xy(r['longitude'], r['latitude'])
        if inn(x, y): st.setdefault(r['stopLocationId'], [r2(x), r2(y), r['nameZh'], r['nameEn'], r['bearing']])
    ST = list(st.values()); t = cKDTree([v[:2] for v in ST]); PO, SH, SD = [], [], []; near = lambda p, m: (lambda d, i: (ST[i][2], ST[i][4], round(float(d), 1)) if d < m else (None, None, None))(*t.query(p))
    for a in only(pole, '站牌'): PO.append([r2(a['x']), r2(a['y']), *near([a['x'], a['y']], 15)])
    seen = {}; tp = cKDTree([p[:2] for p in PO]); ts = cKDTree([v[:2] for v in ST])
    for x, y, r in nwt('123091'):
        if (r['namezh'], round(x / 8), round(y / 8)) in seen or tp.query([x, y])[0] < 20 or any(math.hypot(x - a, y - b) < 8 for a, b in seen.values()): continue  # one pole a stop, however many lines; none where the city surveyed one
        if not contains_xy(NTB, float(r['longitude']), float(r['latitude'])): continue
        seen[r['namezh'], round(x / 8), round(y / 8)] = (x, y); d, j = ts.query([x, y]); PO.append([r2(x), r2(y), r['namezh'], ST[j][4] if d < 15 else None, None])
    print('  stop poles of New Taipei', len(seen))
    for a in only(othp, '候車亭'): q = rect(a['g']); SH.append(q + [*near(q[:2], 20)[:2]])
    ts = cKDTree([q[:2] for q in SH])
    for a in sig:
        if a.get('設施名稱') not in ('候車亭', '長廊式候車亭') or a.get('使用狀態') == '1': continue
        e, j = ts.query([a['x'], a['y']]); SD.append([a['x'], a['y'], *(f(a, k) or None for k in ('設施長度', '設施寬度', '設施高度')), a['date'], *near([a['x'], a['y']], 25)[:2], int(j) if e < 8 else -1])
    write('bus', src('128743', '134911', '134913', '156860') + nsrc('123091'), shelters=SH, shelters_dated=SD, poles=PO, stops=ST)
    write('mrt_taxi', src('128428'), exits=[[r2(x), r2(y), r['出入口名稱'], r['出入口編號'], int(r['是否為無障礙用'] == '是')] for r in rows('128428', 0, 'cp950') for x, y in [xy(r['經度'], r['緯度'])] if inn(x, y)])
    # --- YouBike: one point for each dock post, with its station and the heading of its row
    Y = [[r2(x), r2(y), r['sna'].replace('YouBike2.0_', ''), r['Quantity'], 0] for r in json.load(open(at['137993'] + '/0.json', encoding='utf8')) for x, y in [xy(r['longitude'], r['latitude'])] if inn(x, y)]
    D = [a for a in utility('146014') if a.get('設施名稱') == '車柱']; dp = P(D); d, ix = cKDTree([v[:2] for v in Y]).query(dp); nn = cKDTree(dp).query(dp, k=3); DK = []
    for i, a in enumerate(D):
        k = int(ix[i]) if d[i] < 60 else -1; h = None
        if k >= 0: Y[k][4] += 1
        j = nn[1][i][1:][nn[0][i][1:] < 1.6]; j = [b for b in j if nn[0][i][list(nn[1][i]).index(b)] > .2]
        if len(j): v = dp[j[0]] - dp[i] if len(j) < 2 else dp[j[0]] - dp[j[1]]; h = round(float(np.degrees(np.arctan2(v[0], v[1])) % 180)) if np.hypot(*v) > .2 else None
        DK.append([a['x'], a['y'], k, h])
    print('  stations with docks', sum(v[4] > 0 for v in Y), 'of', len(Y)); write('youbike', src('137993', '146014') + nsrc('146969'), stations=Y, docks=DK, stations_nwt=[[r2(x), r2(y), r['sna'].replace('YouBike2.0_', ''), int(r['tot_quantity'])] for x, y, r in nwt('146969')])
    # --- small things on the pavement
    ph, eb = [], []; ods = zipfile.ZipFile(at['178399'] + '/0.ods').read('content.xml').decode()
    for w in re.findall(r'(?s)<table:table-row.*?</table:table-row>', ods)[1:]:
        c = []
        for m in re.finditer(r'(?s)<table:table-cell([^>]*?)(/>|>(.*?)</table:table-cell>)', w): q = re.search(r'columns-repeated="(\d+)"', m[1]); c += [re.sub('<[^>]+>', '', m[3] or '')] * min(int(q[1]) if q else 1, 20)
        try: x, y = map(float, xy(float(c[8]), float(c[9])))
        except (ValueError, IndexError): continue
        if inn(x, y): ph.append([r2(x), r2(y), c[1], c[2]])
    for r in rows('121355', 0, 'cp950'):
        try: x, y = map(float, xy(r['經度'], r['緯度']))
        except ValueError: continue
        if inn(x, y): eb.append([r2(x), r2(y)])
    KI = ['停車阻', '墩柱', '停車計時器', '郵筒', '監測系統', '電信桿']
    write('pavement_items', src('134911', '134914', '134913', '178399', '121355'), benches=[rect(a['g']) for a in only(othp, '座椅')], bins_env=eb, kinds=KI, points=[[r2(a['x']), r2(a['y']), KI.index(a['n'])] for a in pole + oth if a['n'] in KI], post_boxes=ph)
    write('ramps_treepits', src('134908'), pits=[rect(a['g']) for a in only(tree, '樹穴')])
    osm(); districts()

if __name__ == '__main__': main()
