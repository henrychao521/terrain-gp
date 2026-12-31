"""Collects data/civic/offices_south.json once: offices, hospitals, stations, halls and temples of 永和區 and of the strip south of Y = 0 for the office kit.

  <python with shapely and scipy> tools/blender/civic/offices_south.py --survey DIR --heights more.pkl        (both as for schools_data.py)

SPEC below holds what was decided by hand: photographs (never copied into the repository), colours, the front parts. Outlines come from OpenStreetMap, moved off the streets and
named lanes by claims.clear_roads; heights in this order: city 3D model, DSM - DTM (20 m grid), storeys, a rule. Every number says which. Walls that look at a street within 60 m
with nothing between get the modelled windows. No photograph: colours and windows are the defaults of the kit and say so.
"""
import argparse, json, math, os, pickle, sys
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep
from civic import claims
from civic.core import ccw

A = argparse.ArgumentParser(); A.add_argument('--survey', required=True); A.add_argument('--heights', required=True); A.add_argument('--out', default='data/civic/offices_south.json'); a = A.parse_args()
OSM = 'OSM 2026-12-29'; DEFAULT = '辦公套件預設值；沒有照片，立面是預設，不是實況'; T3 = '臺北市 3D 建物模型'; DSM = 'DSM−DTM（20 m 網格）'; FRONT = '朝車道或具名巷弄且距離 60 m 內的牆（data/taipei_osm.json）'
O = json.load(open('data/taipei_osm.json')); D = pickle.load(open(os.path.join(a.survey, 'osm.pkl'), 'rb')); X = pickle.load(open(a.heights, 'rb')); B = {q['id']: q for q in D['A']}
hs = [q for q in D['A'] if q['t'].get('building') not in (None, 'no')]; hp = [Polygon(q['g'][0][0]).buffer(0) for q in hs]; ht = STRtree(hp); nt = STRtree([Point(*n[:2]) for n in X['nodes']]); t3 = [(Polygon(r).buffer(0), h) for r, h in X['tpe3d']]; tt = STRtree([g for g, _ in t3])
RD = [(max(r[4] / 20, m), LineString([(r[i] / 10, r[i + 1] / 10) for i in range(6, len(r) - 1, 2)])) for L, m in ((O['roads'], 3.6), (O.get('alleys', []), 1.5)) for r in L if len(r) > 9 and r[5] <= 0]
rt = STRtree([q[1] for q in RD])
R2 = lambda P: [[round(x, 2), round(y, 2)] for x, y in P]
def big(g): return g if g.geom_type == 'Polygon' else max((p for p in g.geoms if p.geom_type == 'Polygon'), key=lambda p: p.area)
def clean(g, t=0.35): return ccw([(x, y) for x, y in big(g).simplify(t).exterior.coords[:-1]])
def outline(i, t=0.35):
    r = clean(Polygon(max(B[i]['g'], key=lambda g: Polygon(g[0]).area)[0]).buffer(0), t); xs, ys = zip(*r); q = claims.clear_roads(r, claims.road_segments(min(xs) - 5, max(xs) + 5, min(ys) - 5, max(ys) + 5, O))
    q = Polygon(q).buffer(0) if Polygon(q).is_valid else Polygon(r).buffer(0); W = unary_union([RD[j][1].buffer(RD[j][0] - 0.3) for j in rt.query(q)]); return ccw(clean(big(q.difference(W)), 0.05))
def inside(p, a, b, step=0.5, gap=0.7):
    """the largest rectangle along a-b inside p, gap metres from its walls; its first side is a long one"""
    t = math.atan2(b[1] - a[1], b[0] - a[0]); c, s = math.cos(t), math.sin(t); q = p.buffer(-gap); q = Polygon([(x * c + y * s, y * c - x * s) for x, y in big(q).exterior.coords]); x0, y0, x1, y1 = q.bounds; q = prep(q.buffer(0.05)); n, m = int((x1 - x0) / step), int((y1 - y0) / step); best = (0,); H = [0] * n
    for j in range(m):  # rows of cells: the largest rectangle of full cells
        for i in range(n): H[i] = H[i] + 1 if q.contains(box(x0 + i * step, y0 + j * step, x0 + (i + 1) * step, y0 + (j + 1) * step)) else 0
        for i in range(n):
            h = H[i]
            for k in range(i, n):
                h = min(h, H[k])
                if not h: break
                if h * (k + 1 - i) > best[0]: best = (h * (k + 1 - i), x0 + i * step, y0 + (j + 1 - h) * step, x0 + (k + 1) * step, y0 + (j + 1) * step)
    _, u0, v0, u1, v1 = best; z = [(u * c - v * s, u * s + v * c) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]; return z if u1 - u0 >= v1 - v0 else z[1:] + z[:1]
def fronts(r, own):
    out = []
    for k, (p, q) in enumerate(zip(r, r[1:] + r[:1])):
        l = math.dist(p, q)
        if l < 2.4: continue
        n = ((q[1] - p[1]) / l, -(q[0] - p[0]) / l); m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); ray = LineString([(m[0] + n[0] * 0.4, m[1] + n[1] * 0.4), (m[0] + n[0] * 60, m[1] + n[1] * 60)]); d = min((ray.intersection(RD[j][1]).distance(Point(m)) for j in rt.query(ray, predicate='intersects')), default=None)
        if d and not any(hp[j].buffer(-0.3).intersection(LineString([ray.coords[0], (m[0] + n[0] * d, m[1] + n[1] * d)])).length > 0.5 for j in ht.query(ray) if hp[j].intersection(own).area < 0.5 * hp[j].area): out.append(k)
    return out
def wall_at(r, bearing, longest=0):
    """number of the longest wall that looks to this bearing (within 25 degrees)"""
    c = []
    for k, (p, q) in enumerate(zip(r, r[1:] + r[:1])):
        z = math.degrees(math.atan2(q[1] - p[1], -(q[0] - p[0]))) % 360
        if abs((z - bearing + 180) % 360 - 180) < 25: c.append((-math.dist(p, q), k))
    return sorted(c)[longest][1]
def length(r, k): return math.dist(r[k], r[(k + 1) % len(r)])
def height(i, p, rule):
    t = B[i]['t']; dn = sorted(float(X['nodes'][k][2]) for k in nt.query(p.buffer(-1.5), predicate='contains')); c = [(t3[k][1], t3[k][0].intersection(p)) for k in tt.query(p)]; c = [(h, g) for h, g in c if g.area > 25]; lv = t.get('building:levels')
    if sum(g.area for _, g in c) > 0.3 * p.area and rule[2] != 'new': return c, [], None
    good = [h for h in dn if h > 2.5]
    if good and rule[2] != 'new': m = good[len(good) // 2]; return None, good, (round(m, 1), 'measured', f'{DSM}，外框內 {len(good)} 點 {good[0]:.1f}–{good[-1]:.1f} m，取中位數', 2.5)
    if lv: return None, [], (round(int(float(lv)) * 3.6 + 1.1, 1), 'estimate', f'OSM {lv} 層 × 3.6 m＋1.1 m', 3)
    return None, [], (rule[0], 'default', rule[1], 4)
def num(q): return {'v': round(q[0], 2) if isinstance(q[0], float) else q[0], 'how': q[1], 'src': q[2], **({'pm': q[3]} if len(q) > 3 else {})}

RULE = {'office': (11.9, '沒有任何高度來源：規則 3 層 × 3.6 m＋1.1 m', ''), 'new': (15.5, '新建築，DSM 與 3D 模型都是舊況：規則 4 層 × 3.6 m＋1.1 m', 'new'), 'temple': (7.5, '沒有任何高度來源：規則 7.5 m', '')}
F0 = {'floor': 3.6, 'bay': 3.6, 'ribbon': False, 'pier': 1.1, 'sill': 1.0, 'head': 0.6, 'ground': 4.0, 'par': 1.1, 'mull': 1, 'lead': 1.0}; C0 = {'wall': '#c3beb4', 'glass': '#424c50', 'base': '#a19c93', 'roof': '#918e87'}
G = lambda *i: 'Mapillary ' + '、'.join(i)
def ring_circle(x, y, r, n=14): return [[round(x + r * math.cos(2 * math.pi * k / n), 2), round(y + r * math.sin(2 * math.pi * k / n), 2)] for k in range(n)]

# ---------- the ones with a front of their own; each gets (outline, polygon) and returns pieces, facades, colours, feats, text, photos, extra
def dingxi1(r, p):
    s = G('1159737110159749', '2080321969253498') + '；Commons "Dingxi Station Exit 1"'; n = len(r); base = r; T = clean(p.buffer(-1.4, join_style='mitre'), 0.5); e = [k for k in range(n) if length(r, k) > 20 and 270 < math.degrees(math.atan2(r[(k + 1) % n][1] - r[k][1], -(r[(k + 1) % n][0] - r[k][0]))) % 360 < 300]; feats = []
    for k in e:
        L = length(r, k); m = max(2, round(L / 8.6)); x0, y0 = r[k]; x1, y1 = r[(k + 1) % n]; d = ((x1 - x0) / L, (y1 - y0) / L); q = (d[1], -d[0])
        feats.append(({'kind': 'portal', 'piece': 0, 'edge': k, 'u0': 0.8, 'u1': L - 0.8, 'z': 6.0, 'deep': 4.2, 'n': m * 2, 'wall': '#8b8e90', 'glass': '#5b4f3c'}, 'photo', s + '：騎樓高約 6 m、深度估計'))
        for i in range(m + 1):
            u = 0.9 + (L - 1.8) * i / m; at = [round(x0 + d[0] * u - q[0] * 0.75, 2), round(y0 + d[1] * u - q[1] * 0.75, 2)]
            feats.append(({'kind': 'turn', 'at': at, 'c': '#cfc7b4', 'profile': [[0.8, 1.7], [0.8, 20.0]]}, 'photo', s + '：米色圓柱，間距圖讀')); feats.append(({'kind': 'turn', 'at': at, 'c': '#6f7671', 'profile': [[0.9, -0.3], [0.9, 1.7], [0.8, 1.7]]}, 'photo', s + '：灰石柱腳'))
    k = max(e, key=lambda k: length(r, k)); feats.append(({'kind': 'name', 'piece': 0, 'edge': k, 'text': '頂溪站', 'u': length(r, k) - 9, 'z': 6.9, 'h': 0.8, 'c': '#4a3d28', 'plate': '#d9cf9f', 'pw': 5.0, 'v': 0.35}, 'photo', s + '：站名在騎樓上緣，沿牆位置估計'))
    return dict(pieces=[(base, (20.5, 'photo', s + '：騎樓上四層敞廊，每層約 3.6 m'), 'base'), (T, (67.0, 'measured', DSM + ' 3 點 66.8–67.8 m；OSM 24 層', 1.5), 'tower')], facades={'base': ({**F0, 'floor': 3.6, 'bay': 8.6, 'ribbon': True, 'sill': 1.5, 'head': 0.25, 'deep': 0.9, 'ground': 6.2, 'par': 0.6, 'mull': 0, 'lead': 0.3}, 'photo', s), 'tower': ({**F0, 'floor': 3.15, 'bay': 3.3, 'pier': 1.3, 'sill': 0.9, 'head': 0.5, 'par': 1.4, 'strips': 6}, 'photo', s + '：窗距估計')}, colours=({'wall': '#8b8e90', 'glass': '#40464a', 'base': '#8b8e90', 'roof': '#918e87'}, 'photo', s), tower={'wall': '#a3978a'}, feats=feats, text=['頂溪站'], size='big')
def dingxi2(r, p):
    s = 'Commons "Dingxi Station Exit 2"；' + G('1475270671487023'); k = wall_at(r, 90); L = length(r, k)
    f = [({'kind': 'portal', 'edge': k, 'u0': 0.5, 'u1': L - 0.5, 'z': 4.3, 'deep': 3.6, 'n': 2, 'wall': '#9aa2ab', 'glass': '#8a7440'}, 'photo', s), ({'kind': 'strip', 'edge': k, 'u': L / 2, 'w': L, 'z0': 4.4, 'z1': 6.2, 'c': '#98a1ac', 'v': 0.3}, 'photo', s + '：灰藍石板橫額'), ({'kind': 'name', 'edge': k, 'text': '頂溪站', 'u': L / 2, 'z': 4.95, 'h': 0.7, 'c': '#c3a25a', 'v': 0.36}, 'photo', s)]
    return dict(h=(50.0, 'estimate', '沒有 DSM 點：OSM 15 層 × 3.2 m＋2 m', 4), facades={'main': ({**F0, 'floor': 3.2, 'bay': 4.5, 'ribbon': True, 'sill': 1.2, 'head': 0.35, 'ground': 6.4, 'mull': 2, 'lead': 0.5, 'strips': 7}, 'estimate', '只看得到出口一帶；上層帶窗與淺灰面磚照 ' + G('1475270671487023') + ' 遠景估計')}, colours=({'wall': '#b7b2a8', 'glass': '#46545a', 'base': '#9aa2ab', 'roof': '#918e87'}, 'photo', s), feats=f, text=['頂溪站'], size='own')
def yongan(r, p):
    s = G('2213606049456752', '1090364480457405'); T = clean(p.buffer(-1.3, join_style='mitre'), 0.5); a, b = wall_at(r, 313), wall_at(r, 313, 1); f = []
    for k in (a, b): L = length(r, k); f.append(({'kind': 'strip', 'edge': k, 'u': L / 2, 'w': L - 0.6, 'z0': 4.7, 'z1': 5.05, 'c': '#3b3d3f', 'v': 2.0}, 'photo', s + '：深色通長雨庇'))
    f.append(({'kind': 'name', 'edge': a, 'text': '永安市場站', 'u': length(r, a) / 2, 'z': 5.4, 'h': 0.7, 'c': '#e4e2dc', 'plate': '#4a4d50', 'pw': 5.6, 'v': 0.4}, 'estimate', '出口在這棟樓下（OSM）；照片看不到站名在牆上的位置'))
    return dict(pieces=[(r, (17.4, 'photo', s + '：灰色基座約四層'), 'base'), (T, (78.3, 'measured', DSM + ' 2 點 77.4、79.3 m', 1.5), 'tower')], facades={'base': ({**F0, 'floor': 4.0, 'bay': 5.2, 'ribbon': True, 'sill': 1.5, 'head': 0.4, 'ground': 5.0, 'par': 0.4, 'mull': 3, 'lead': 0.5}, 'photo', s), 'tower': ({**F0, 'floor': 3.35, 'bay': 3.6, 'pier': 1.0, 'sill': 1.1, 'head': 0.6, 'par': 1.6, 'strips': 6, 'lines': None}, 'photo', s)}, colours=({'wall': '#aeaca7', 'glass': '#5d7f7b', 'base': '#5d5e5e', 'roof': '#918e87'}, 'photo', s), tower={'wall': '#a8745c', 'spandrel': '#c7a996'}, feats=f, text=['永安市場站'], size='own')
def opd(r, p):
    s = G('854398207144308') + '（黃昏）'; k = wall_at(r, 297); w = wall_at(r, 251); L = length(r, k); lw = length(r, w)
    f = [({'kind': 'panes', 'edge': k, 'u0': L / 2 - 1.3, 'u1': L / 2 + 1.3, 'z0': 7.6, 'z1': 19.6, 'nx': 2, 'ny': 8, 'glass': '#b9b6b4', 'c': '#8f8883', 'v': 0.14}, 'photo', s + '：轉角一道直通的淺色圓頭長窗'), ({'kind': 'dome', 'at': [0, 0], 'z': 0, 'r': 0, 'h': 0, 'c': '#000000'}, 'skip', '')]
    f = f[:1] + [({'kind': 'turnhead', 'edge': k}, 'skip', '')]
    f = f[:1] + [({'kind': 'strip', 'edge': e, 'u': length(r, e) / 2, 'w': length(r, e), 'z0': 4.3, 'z1': 4.75, 'c': '#cdbfa6', 'v': 0.22}, 'photo', s + '：一二樓之間的淺色橫帶') for e in (k, w, wall_at(r, 341))]
    return dict(h=(23.9, 'measured', DSM + ' 3 點 23.8、23.9、29.7 m（29.7 為屋頂機房）；OSM 6 層', 1.5), pieces2=[(clean(box(3290, 789, 3301.5, 801).intersection(p.buffer(-1.5)), 0.4), (29.7, 'measured', DSM + ' (3300, 800)；範圍估計', 2), 'main')], facades={'main': ({**F0, 'ground': 4.6, 'rows': [[0.2, 4.4, 2.3, 0.7, 0.7, 0, False], [4.8, 8.5, 1.9, 0.6, 1.5, 0, True], [8.5, 12.2, 2.0, 1.1, 0.8, 0, False], [12.2, 15.9, 2.0, 1.1, 0.8, 0, False], [15.9, 19.6, 2.0, 1.1, 0.8, 0, False], [19.6, 22.8, 2.0, 1.0, 0.7, 0, False]], 'bay': 4.2}, 'photo', s + '：二樓圓頭窗；其餘窗位看不清楚，照窗距估計')}, colours=({'wall': '#7f5a48', 'glass': '#4a5257', 'base': '#c4b59c', 'roof': '#918e87'}, 'photo', s + '：夜色下的紅褐面磚，色值估計'), feats=f, size='own')
def ward(r, p):
    s = G('1363660441635056', '1578284449972871'); k = wall_at(r, 68); i = wall_at(r, 158); L = length(r, i)
    k = min((e for e in range(len(r)) if length(r, e) > 8), key=lambda e: math.dist(r[e], r[(i + 1) % len(r)])); f = [({'kind': 'panes', 'edge': k, 'u0': 0.0, 'u1': 4.6, 'z0': 5.0, 'z1': 45.0, 'nx': 3, 'ny': 12, 'glass': '#5f9097', 'c': '#cfd6d5', 'v': 0.3}, 'photo', s + '：東南角一道藍綠玻璃直帶，寬度圖讀'), ({'kind': 'panes', 'edge': i, 'u0': L - 2.6, 'u1': L, 'z0': 5.0, 'z1': 45.0, 'nx': 2, 'ny': 12, 'glass': '#5f9097', 'c': '#cfd6d5', 'v': 0.3}, 'photo', s)]
    return dict(h=(47.9, 'estimate', 'OSM 12 層 × 3.9 m＋1.1 m；DSM 3 點 25.9、39.5、51.3 m 不一致', 4), pieces2=[(clean(p.buffer(-4, join_style='mitre'), 0.5), (51.3, 'measured', DSM + ' (3220, 720)', 2), 'top')], facades={'main': ({**F0, 'floor': 3.9, 'bay': 5.6, 'pier': 2.2, 'sill': 1.2, 'head': 0.9, 'ground': 5.0, 'mull': 2, 'strips': 6}, 'photo', s + '：白牆、成對小窗'), 'top': ({**F0, 'blank': True}, 'photo', s)}, colours=({'wall': '#d9dbd8', 'glass': '#6f8a92', 'base': '#cdc6b6', 'roof': '#a5a5a3'}, 'photo', s), feats=f, size='own')
def sunyat(r, p):
    s = G('796124726125781', '1346131163529531') + '；' + G('898716300861881') + '（2014）'; W = clean(p.buffer(-1.8, join_style='mitre'), 0.4); a, b = wall_at(r, 171), wall_at(r, 81); f = [({'kind': 'box', 'ring': R2(r), 'z0': 13.9, 'z1': 15.2, 'c': '#cfc9bb', 'top': '#b0aaa0'}, 'photo', s + '：四面挑出的厚屋簷')]
    for k, m in ((a, 11), (b, 5)):
        L = length(r, k); x0, y0 = r[k]; x1, y1 = r[(k + 1) % len(r)]; d = ((x1 - x0) / L, (y1 - y0) / L); q = (d[1], -d[0])
        for i in range(m + 1 if k == a else m): u = 1.0 + (L - 2.0) * (i if k == a else i + 1) / m; f.append(({'kind': 'turn', 'at': [round(x0 + d[0] * u - q[0] * 0.95, 2), round(y0 + d[1] * u - q[1] * 0.95, 2)], 'c': '#d6d2c6', 'profile': [[0.6, -0.3], [0.58, 13.9]]}, 'photo', s + '：白色大圓柱，柱數估計'))
    kw = wall_at(W, 171); L = length(W, kw); f += [({'kind': 'strip', 'edge': e, 'u': length(W, e) / 2, 'w': length(W, e), 'z0': 4.6, 'z1': 5.7, 'c': '#d6d2c6', 'v': 0.25}, 'photo', s + '：一二樓之間的白色橫帶') for e in (kw, wall_at(W, 81))]
    f += [({'kind': 'canopy', 'edge': kw, 'w': 7.0, 'h': 4.0, 'depth': 3.0, 'slab': '#55585a', 'thick': 0.7, 'posts': 0}, 'photo', s), ({'kind': 'strip', 'edge': kw, 'u': L / 2, 'w': 3.4, 'z0': 5.8, 'z1': 13.7, 'c': '#6d5a48', 'v': 0.2}, 'photo', s + '：門上深褐直板'), ({'kind': 'name', 'edge': kw, 'text': '國父紀念館', 'u': L / 2, 'z': 12.6, 'h': 1.05, 'c': '#c9a24a', 'v': 0.26, 'gap': 0.3, 'down': True}, 'photo', s)]
    return dict(pieces=[(W, (14.0, 'measured', DSM + ' 3 點 14.2–15.8 m，屋簷頂 15.2', 1), 'main')], top=15.2, facades={'main': ({**F0, 'rows': [[0.2, 4.4, 2.3, 0.9, 0.6, 0, False], [5.8, 13.6, 2.0, 0.4, 0.5, 0, False]], 'bay': 4.86}, 'photo', s)}, colours=({'wall': '#a2917d', 'glass': '#565d5e', 'base': '#a2917d', 'roof': '#b0aaa0', 'bar': '#d6d2c6'}, 'photo', s), feats=f, text=['國父紀念館'], size='own')
def yongli(r, p):
    s = G('1549151683701044', '1164104383200046'); c = r[(wall_at(r, 128) + 1) % len(r)]; k2 = wall_at(r, 42); k1 = wall_at(r, 128); u = lambda a, b: ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)); A_, B_ = r[k1], r[(k2 + 1) % len(r)]; e, g = u(c, A_), u(c, B_); m = (c[0] + (e[0] + g[0]) * 3.2, c[1] + (e[1] + g[1]) * 3.2)
    cut = Polygon([c, (c[0] + e[0] * 3.2, c[1] + e[1] * 3.2), m, (c[0] + g[0] * 3.2, c[1] + g[1] * 3.2)]).buffer(0.05); P = p.difference(cut).union(Point(m).buffer(3.2, quad_segs=3)).buffer(0); T = P.intersection(Polygon([c, (c[0] + e[0] * 40, c[1] + e[1] * 40), (c[0] + e[0] * 40 + g[0] * 10, c[1] + e[1] * 40 + g[1] * 10), (c[0] + g[0] * 10, c[1] + g[1] * 10)]).buffer(1)); R, T = clean(P, 0.12), clean(T, 0.12)
    f = [({'kind': 'turn', 'at': R2([m])[0], 'c': '#4fa59b', 'profile': [[3.27, 0.9], [3.27, 26.3], [0.0, 26.3]]}, 'photo', s + '：轉角圓形綠玻璃'), ({'kind': 'rims', 'ring': ring_circle(*m, 3.3), 'bands': [[round(3.0 + 2.33 * i, 2), round(3.25 + 2.33 * i, 2), 0.16, '#d9c4ae', False] for i in range(11)]}, 'photo', s + '：每層一道淺色橫帶'), ({'kind': 'turn', 'at': R2([m])[0], 'c': '#cda78c', 'profile': [[3.45, 26.3], [3.45, 28.9], [0.0, 28.9]]}, 'photo', s), ({'kind': 'turn', 'at': R2([m])[0], 'c': '#cda78c', 'profile': [[3.4, -0.3], [3.4, 0.9]]}, 'photo', s)]
    kr = wall_at(R, 42); L = length(R, kr); f += [({'kind': 'portal', 'piece': 0, 'edge': kr, 'u0': round(x, 2), 'u1': round(x + 4.4, 2), 'z': 4.8, 'deep': 1.4, 'n': 1, 'wall': '#cda78c', 'glass': '#54585a'}, 'photo', s + '：消防車車庫門，數量估計') for x in (L - 26, L - 20.6, L - 15.2) if x > 0.5]
    return dict(pieces=[(R, (20.6, 'measured', DSM + ' 20.2 m；照片上約為轉角塔的 0.75', 1.5), 'wing'), (T, (28.9, 'measured', DSM + ' (3500, −60)', 1.5), 'tower')], facades={'wing': ({**F0, 'floor': 3.5, 'bay': 4.4, 'ribbon': True, 'sill': 1.5, 'head': 0.4, 'ground': 5.6, 'mull': 3, 'lead': 0.8, 'par': 1.4, 'gblank': True, 'spandrel': '#a9abad'}, 'photo', s), 'tower': ({**F0, 'floor': 3.8, 'bay': 6, 'pier': 4.6, 'ground': 5.6}, 'photo', s + '：巷側多為實牆')}, colours=({'wall': '#cda78c', 'glass': '#5f7f86', 'base': '#cda78c', 'roof': '#918e87'}, 'photo', s), feats=f, size='own')
def ntl(r, p):
    s = 'Commons "National Taiwan Library" 兩張；' + G('1427151741212611'); q = lambda i: Polygon(B[i]['g'][0][0]).buffer(0); body = big(p.difference(q('w1244589301').buffer(0.05))); mid = big(q('w1244589300').union(q('r17127743')).buffer(0.1)); mid = Polygon(mid.exterior).intersection(body).difference(q('w1244589301').buffer(0.05)); src = f'OSM 建築分塊（層數）；{DSM} '
    P = [(clean(body), (19.4, 'measured', src + '19.4 m（4 層）', 2), 'main'), (clean(mid, 0.5), (34.7, 'measured', src + '33.1–35.8 m（6–7 層）', 1.5), 'main')]; f = []
    for i in ('w1244589298', 'w1244589293', 'w1244589294'):
        c = clean(q(i).buffer(1.2, join_style='mitre').intersection(mid), 0.6); P.append((c, (38.0, 'measured', src + '38.0 m（8 層）', 2), 'main')); f.append(({'kind': 'rims', 'ring': R2(c), 'bands': [[37.0, 37.5, 1.3, '#8b8f93', True]]}, 'photo', s + '：角樓頂挑出的薄簷'))
    c = clean(Polygon(q('r17127744').exterior).intersection(mid), 0.6); P.append((c, (38.0, 'measured', src + '38.0 m（8 層）', 2), 'main'))
    g = clean(q('w1244589301').buffer(-0.4), 0.3); f.append(({'kind': 'box', 'ring': R2(g), 'z0': 8.6, 'z1': 10.2, 'c': '#55595d', 'top': '#7d8285'}, 'photo', s + '：入口大雨庇；OSM building:part=roof，DSM 10.2 m')); gg = Polygon(g)
    f += [({'kind': 'post', 'at': R2([(x, y)])[0], 'z0': -0.3, 'z1': 8.6, 'w': 0.6, 'd': 0.6, 'c': '#b9bcbe'}, 'photo', s + '：雨庇下的白柱，位置估計') for x, y in clean(gg.buffer(-1.2), 2.5)[:6]]
    return dict(pieces=P, facades={'main': ({**F0, 'floor': 4.7, 'bay': 5.4, 'pier': 3.0, 'sill': 1.5, 'head': 1.2, 'ground': 5.2, 'mull': 2, 'lead': 1.6}, 'photo', s)}, colours=({'wall': '#c3c3c4', 'glass': '#3f7f78', 'base': '#b5b5b6', 'roof': '#a5a5a3'}, 'photo', s), feats=f, size='own')
def zhoffice(r, p):
    s = 'Commons "Zhonghe District Office 2020-04-17"'; k = wall_at(r, 270); L = length(r, k); c = '#93492f'; f = [({'kind': 'panes', 'edge': k, 'u0': L * 0.2, 'u1': L * 0.8, 'z0': 5.4, 'z1': 24.6, 'nx': 14, 'ny': 5, 'glass': '#4c4a48', 'c': '#7c4030', 'v': 0.12}, 'photo', s + '：正面中央內凹窗區')]
    f += [({'kind': 'strip', 'edge': k, 'u': L / 2, 'w': L * 0.6, 'z0': z, 'z1': z + 1.5, 'c': '#a2553a', 'v': 0.9}, 'photo', s + '：橫向紅褐遮陽板') for z in (8.6, 12.4, 16.2, 20.0)]; f += [({'kind': 'strip', 'edge': k, 'u': L * x, 'w': 0.7, 'z0': 9.0, 'z1': 23.0, 'c': '#d2d3d0', 'v': 0.12, 'faces': 'f'}, 'photo', s + '：兩側一道直窗') for x in (0.12, 0.88)]
    f += [({'kind': 'portal', 'edge': k, 'u0': L * 0.2, 'u1': L * 0.8, 'z': 5.0, 'deep': 3.0, 'n': 6, 'wall': c, 'glass': '#33403c'}, 'photo', s)]
    return dict(h=(28.0, 'measured', DSM + ' 6 點 17.9–28.0 m；照片正面為整面高牆，取最高點', 2.5), facades={'main': ({**F0, 'floor': 3.8, 'bay': 4.2, 'ribbon': True, 'sill': 1.4, 'head': 0.5, 'ground': 5.0, 'mull': 2, 'lead': 2.0, 'par': 2.2}, 'estimate', '側面看不到，照正面樓層估計'), 'front': ({**F0, 'blank': True}, 'photo', s)}, edges={k: 'front'}, colours=({'wall': c, 'glass': '#4c4a48', 'base': '#8a4630', 'roof': '#918e87'}, 'photo', s), feats=f, size='own')
def shuangho(r, p):
    s = 'Commons "雙和醫院後方"；' + G('1869621770142485'); src = '；分塊依 DSM 點（20 m 間距）估計'; cut = lambda *b: clean(box(*b).intersection(p), 0.4)
    return dict(pieces=[(r, (20.0, 'measured', DSM + ' 周邊 19.3–23.1 m' + src, 3), 'main'), (cut(779, -1386, 811, -1342), (66.2, 'measured', DSM + ' 62.3–70.3 m' + src, 4), 'main'), (cut(811, -1361, 829, -1330), (66.2, 'measured', DSM + ' 53.6、70.4 m' + src, 6), 'main'), (cut(829, -1386, 857, -1321), (49.2, 'measured', DSM + ' 49.1–49.3 m' + src, 2), 'main'), (cut(787, -1326, 856, -1293), (42.8, 'measured', DSM + ' 40.7–46.9 m' + src, 3), 'main')], facades={'main': ({**F0, 'floor': 3.9, 'bay': 4.6, 'pier': 2.5, 'sill': 1.3, 'head': 0.9, 'ground': 5.0, 'mull': 1, 'lead': 1.5}, 'photo', s)}, colours=({'wall': '#a98867', 'glass': '#4c4f50', 'base': '#96785b', 'roof': '#918e87'}, 'photo', s), size='own')
def wanfang(r, p):
    s = 'Commons "萬芳醫院"、"臺北市立萬芳醫院(DSCF9246)"'; return dict(facades={'main': ({**F0, 'floor': 3.8, 'bay': 4.2, 'pier': 1.0, 'sill': 0.8, 'head': 0.7, 'ground': 5.0, 'mull': 0, 'lead': 1.2}, 'photo', s + '：整排深灰遮陽板')}, colours=({'wall': '#c6c8c8', 'glass': '#575d66', 'base': '#cfd1d0', 'roof': '#a5a39e'}, 'photo', s), size='big')
def yang(r, p):
    s = G('1209137117876611', '4242041732716681'); P = []
    for i, n in (('w1300670664', 2), ('w1300670668', 2), ('w1300670669', 2), ('w1300670670', 6), ('w1300670674', 6), ('w1300670671', 9)): P.append((clean(Polygon(B[i]['g'][0][0]).buffer(0.06)), (round(n * 3.35 + 0.5, 1), 'estimate', f'OSM 建築分塊 {n} 層 × 3.35 m＋0.5 m；{DSM} 20.6 m 對 6 層', 2), 'main'))
    return dict(pieces=P, facades={'main': ({**F0, 'floor': 3.35, 'bay': 4.0, 'pier': 1.8, 'ground': 3.6}, 'photo', s + '：只看到六層樓的一角')}, colours=({'wall': '#b2574a', 'glass': '#5f7f86', 'base': '#a5513f', 'roof': '#918e87'}, 'photo', s))
def baosheng(r, p):
    s = G('957474605071805'); P = [(r, (22.7, 'measured', DSM + ' 23.0 m；OSM 6 層', 1.5), 'main'), (clean(Polygon(B['w1457947005']['g'][0][0]).buffer(0).intersection(p), 0.3), (26.3, 'estimate', 'OSM 分塊 7 層 × 3.6 m＋1.1 m', 2), 'tower')]
    return dict(pieces=P, facades={'main': ({**F0, 'floor': 3.6, 'bay': 5, 'ribbon': True, 'sill': 1.9, 'head': 0.4, 'deep': 0.5, 'mull': 0, 'lead': 1.5, 'gblank': False}, 'photo', s), 'tower': ({**F0, 'bay': 6, 'pier': 4.4}, 'photo', s)}, colours=({'wall': '#a98d72', 'glass': '#54595a', 'base': '#96795f', 'roof': '#918e87'}, 'photo', s))
def library(r, p):
    s = G('1346131163529531', '770617362044237'); k = wall_at(r, 172); L = length(r, k); j = wall_at(r, 172, 1); M = length(r, j)
    return dict(facades={'main': ({**F0, 'floor': 3.9, 'bay': 5, 'ribbon': True, 'sill': 1.7, 'head': 0.3, 'deep': 0.9, 'mull': 2, 'lead': 0.4, 'ground': 4.0, 'par': 1.0}, 'photo', s), 'pier': ({**F0, 'blank': True, 'wall': '#7c6240'}, 'photo', s)}, edges={j: 'pier'}, colours=({'wall': '#c2b497', 'glass': '#4a4a45', 'base': '#8d7a5c', 'roof': '#918e87'}, 'photo', s), feats=[({'kind': 'name', 'edge': j, 'text': '新北市立圖書館永和分館', 'u': M / 2, 'z': 15.0, 'h': 0.85, 'c': '#c9bfa8', 'v': 0.1, 'gap': 0.22, 'down': True}, 'photo', s)], text=['新北市立圖書館永和分館'])
def post(r, p):
    s = G('1475270671487023', '1933744101004352'); f = [({'kind': 'strip', 'edge': k, 'u': length(r, k) / 2, 'w': length(r, k), 'z0': 3.9, 'z1': 5.2, 'c': '#2e8f58', 'v': 0.3}, 'photo', s + '：綠色橫帶，不放字與標誌') for k in (wall_at(r, 214), wall_at(r, 304))]
    return dict(facades={'main': ({**F0, 'floor': 3.9, 'bay': 4.0, 'pier': 1.0, 'sill': 1.3, 'head': 0.6, 'ground': 5.2, 'mull': 3}, 'photo', s)}, colours=({'wall': '#8e5748', 'glass': '#8f9896', 'base': '#8a8781', 'roof': '#918e87', 'bar': '#dcdcd6'}, 'photo', s), feats=f)

def kit(wall=None, src='', base=None, glass='#424c50', rule='office', temple=False, **f):
    def go(r, p):
        d = dict(rule=rule)
        if wall: d.update(facades={'main': ({**F0, **f}, 'photo', src)}, colours=({'wall': wall, 'glass': glass, 'base': base or '#a19c93', 'roof': '#918e87'}, 'photo', src))
        if temple: d['temple'] = True
        return d
    return go
TEMPLE = kit(rule='temple', temple=True); SHRINE = {'wall': '#a8614c', 'stone': '#a39c90', 'post': '#8c3a2e', 'beam': '#456a62', 'door': '#5f2a24', 'tile': '#b5673c'}  # a guess
SPEC = [('永和耕莘醫院門診大樓', 'w407410050', 'yh_cardinal_tien_opd', opd), ('永和耕莘醫院急診住院大樓', 'w407410048', 'yh_cardinal_tien_ward', ward), ('頂溪站 1 號出口的大樓', 'w271408848', 'yh_mrt_dingxi1', dingxi1), ('頂溪站 2 號出口的大樓', 'w271408849', 'yh_mrt_dingxi2', dingxi2),
    ('永安市場站的大樓', 'w312181360', 'yh_mrt_yongan', yongan), ('永和國父紀念館', 'w299216403', 'yh_sunyatsen', sunyat), ('新北市立圖書館永和分館', 'w238524422', 'yh_library', library), ('永利消防分隊', 'w386316736', 'yh_fire_yongli', yongli), ('永平消防分隊與保生分館', 'w386315635', 'yh_fire_yongping', baosheng),
    ('永和國民運動中心', 'w1198309632', 'yh_sports_centre', kit()), ('民權綜合大樓', 'w531659877', 'yh_minquan', kit('#c4bcb2', G('491576005479072') + '：暗紅梁柱框、淺色窗台', bay=6.0, pier=0.9, sill=1.1, head=0.5, mull=3, lead=0.5, floor=3.9, lines='#a03a34', piers='#a03a34', cope='#a03a34', base='#a03a34')),
    ('雙和調查站', 'w1299666014', 'yh_mjib', kit(rule='new')), ('得和派出所', 'w297828753', 'yh_police_dehe', kit()), ('永安公有零售市場', 'w1246137722', 'yh_market_yongan', kit('#a59b8b', G('437356026035752', '601669582654896'), base='#6d6860', glass='#4f7f7b', ribbon=True, floor=3.6, sill=1.3, head=0.4, bay=5.0, mull=3, lead=0.5, ground=3.9, par=0.7)),
    ('溪洲公有零售市場', 'w1300253597', 'yh_market_xizhou', kit()), ('永和秀朗郵局', 'w1442269190', 'yh_post_xiulang', kit()), ('永和郵局', 'w1056464374', 'yh_post', post), ('永和保福宮', 'w724449072', 'yh_baofu', TEMPLE), ('永和永德宮', 'w1539336623', 'yh_yongde', TEMPLE), ('天主教永和聖母升天堂', 'w1246137709', 'yh_assumption', kit()),
    ('楊三郎美術館', 'w1300670661', 'yh_yang_sanlang', yang), ('永成市民活動中心', 'w1498414153', 'yh_hall_yongcheng', kit()), ('忠孝市民活動中心', 'w491580548', 'yh_hall_zhongxiao', kit()), ('博愛市民活動中心', 'w1525361232', 'yh_hall_boai', kit(rule='new')), ('國立臺灣圖書館', 'w124352121', 'ntl', ntl),
    ('安平派出所', 'w211627121', 'zh_police_anping', kit('#c9b793', G('1759927431197268', '764249738482771'), base='#b8a683', glass='#4c8f85', bay=5.0, pier=2.0)), ('中和分局', 'w1158489211', 'zh_precinct', kit()), ('中和區公所', 'w311573885', 'zh_office', zhoffice),
    ('中和國民運動中心', 'w438399830', 'zh_sports', kit('#6d7073', G('1630663905734543') + '：深灰折面量體，只看到一角', base='#8c8c86', floor=8.0, bay=12.0, pier=8.0, sill=4.0, head=1.5)), ('福和宮', 'w217431115', 'zh_fuhe', TEMPLE), ('中和廣濟宮', 'w1100733860', 'zh_guangji', TEMPLE), ('雙和醫院第一醫療大樓', 'w346405811', 'shuangho', shuangho),
    ('萬芳醫院', 'w445984153', 'ws_wanfang_hospital', wanfang), ('興隆消防分隊', 'w1551473470', 'ws_fire_xinglong', kit(rule='new')), ('景美消防分隊', 'w238449741', 'ws_fire_jingmei', kit()), ('文山第二分局', 'w226078670', 'ws_precinct2', kit('#bcbcba', G('247257673837796'), base='#c4c4c2', glass='#566a78', floor=3.6, bay=3.4, pier=1.3, sill=1.2, head=0.7, ground=9.0, gbay=3.4, gpier=1.1)),
    ('景行綜合大樓', 'w302614756', 'ws_jinghang', kit()), ('萬盛派出所', 'w332875500', 'ws_police_wansheng', kit()), ('興隆派出所', 'w420085016', 'ws_police_xinglong', kit()), ('萬芳派出所與萬芳消防分隊', 'w718041351', 'ws_police_wanfang', kit('#cfccc4', G('1379651455746877', '1283961128217190'), base='#c2bfb7', spandrel='#a55a44', floor=3.5, bay=4.2, pier=1.6, cope='#77736c')),
    ('文山區政中心附屬大樓', 'w401022283', 'ws_admin_annex', kit()), ('文山運動中心', 'w224498684', 'ws_sports', kit()), ('興隆市場', 'w221597595', 'ws_market_xinglong', kit()), ('古亭地政事務所', 'w303344214', 'ws_land_office', kit()), ('財政部', 'w465227277', 'ws_mof', None), ('財政人員訓練所', 'w325378836', 'ws_mof_training', kit()),
    ('興岩社會福利綜合大樓', 'w922644521', 'ws_welfare', lambda r, p: {**kit(rule='new')(r, p), 'size': 'own'}), ('臺北市立圖書館景美分館', 'w206235020', 'ws_library_jingmei', kit()), ('萬慶巖清水祖師廟', 'w353808711', 'ws_wanqing', TEMPLE), ('景美會元洞清水祖師廟', 'w324139906', 'ws_huiyuan', TEMPLE), ('萬隆集應廟', 'w708201008', 'ws_jiying', TEMPLE)]
LEAVE = {'ws_wanfang_hospital': {'not': ['tp:38822'], 'note': '捷運萬芳醫院站與醫院相連，外框重疊 164 m2，照留'}}
def mof(r, p): T = Polygon([(5476, -952.3), (5511, -971.5), (5527, -945), (5485, -920.5), (5480.6, -929)]).intersection(p); return dict(pieces=[(r, (20.3, 'measured', DSM + ' (5480, −940)', 2), 'main'), (clean(T, 0.4), (67.8, 'measured', DSM + ' 64.1、71.5 m 的平均；分塊依 DSM 點估計', 4), 'main')])

out = []
for name, i, slug, fn in SPEC:
    r = outline(i, 1.2 if slug == 'ws_welfare' else 0.35); p = Polygon(r); d = (fn or mof)(r, p); rule = RULE[d.get('rule', 'office')]; P = d.get('pieces'); fr = lambda R: {'v': fronts([tuple(q) for q in R], p), 'how': 'measured', 'src': FRONT}
    if not P:
        c, dn, h = height(i, p, rule); h = d.get('h') or h
        if h: P = [(r, h, 'main')]
        else:
            c.sort(key=lambda q: q[0]); low = next((q[0] for q in c if q[1].area > 0.12 * p.area), c[0][0]); lv = B[i]['t'].get('building:levels'); P = [(r, (low, 'measured', T3 + '，最低的大塊', 1.5), 'main')]; cover = sum(g.area for _, g in c) / p.area
            if cover < 0.75 or len(c) == 1: hh = max(c, key=lambda q: q[1].area)[0]; P = [(r, (hh, 'measured', f'{T3}（蓋到外框的 {min(cover, 1):.0%}）', 1.5), 'main')]
            for hh, g in c:
                if hh > P[0][1][0] + 1.5 and big(g).area > max(60, 0.04 * p.area): P.append((clean(big(g), 0.5), (round(hh, 1), 'measured', T3, 1.5), 'main'))
        P += d.get('pieces2', [])
    fac = d.get('facades') or {'main': (F0, 'default', DEFAULT)}; col = d.get('colours') or (C0, 'default', DEFAULT); feats = list(d.get('feats', []))
    if d.get('temple'):  # all of it is a rule: a hall with red posts under a roof of orange tiles
        m = list(p.minimum_rotated_rectangle.exterior.coords)[:4]; m = ccw(m); k = max(range(4), key=lambda q: math.dist(m[q], m[(q + 1) % 4])); w = min(math.dist(m[0], m[1]), math.dist(m[1], m[2])); top = P[-1][1][0]; rise = round(min(3.6, w * 0.24), 1); e = round(max(3.6, top - rise), 1); src = '廟宇規則（猜測）：外框內放得下的最大矩形上一座橘瓦燕尾脊屋頂，不是實況'; src2 = '廟宇規則（猜測）：沒有照片，紅柱、門扇、石窗與顏色都是臺灣廟宇的通式，不是實況'; s0 = P[-1][1]
        P = [(r, (e, s0[1], s0[2] + '；扣掉屋頂'), 'main'), ([m[(k + j) % 4] for j in range(4)], (e + 0.02, 'default', src), 'main')]; feats = [({'kind': 'shrine', 'piece': 1, 'edge': 0, 'walls': R2(r), 'front': fr(r)['v'], 'd': round(w, 2), 'z': e, 'h': rise, 'c': SHRINE, 'tint': '#d8d0c8', 'ridge': '#9a5a3a', 'over': 0.0, 'skirt': 0.5}, 'default', src2)]
        fac = {'main': ({**F0, 'blank': True}, 'default', src2)}; col = ({'wall': SHRINE['wall'], 'glass': '#4b3a32', 'base': SHRINE['stone'], 'roof': '#8f8a80'}, 'default', src2); d['top'] = round(e + rise, 1)
        z = inside(p, m[k], m[(k + 1) % 4]); P[1] = (z, (e + 0.02, 'default', src), 'main'); feats[0][0].update(d=round(math.dist(z[1], z[2]), 2), over=0.8)
    if P[0][1][0] < 8.0 and 'rows' not in fac['main'][0]:  # too low for a ground storey and a storey above it in the kit
        F, h0 = fac['main'][0], P[0][1][0]; n = 1 if h0 < 5.5 else 2; z = (h0 - 0.7) / n; fac['main'] = ({**F, 'ground': 0.5, 'par': 0.4, 'rows': [[round(0.2 + z * k, 1), round(0.2 + z * (k + 1), 1), round(F['bay'] * 0.6, 1), 0.9, 0.5, 0, False] for k in range(n)]}, *fac['main'][1:])
    if d.get('tower'): fac['tower'] = ({**fac['tower'][0], **d['tower']}, *fac['tower'][1:])
    pcs = []
    for k, (R, h, f) in enumerate(P):
        q = {'ring': R2(R), 'h': num(h)}; f != 'main' and q.update(facade=f); k == 0 and d.get('edges') and q.update(edges={str(e): v for e, v in d['edges'].items()}); q['front'] = fr(R); pcs.append(q)
    e = max(P, key=lambda q: Polygon(q[0]).area)[1]; T = max(P, key=lambda q: q[1][0])[1]; top = d.get('top', T[0]); ph = [src for _, how, src in list(fac.values()) + [col] if how == 'photo']
    rec = {'id': i, 'name': name, 'slug': slug, 'kind': 'office', 'status': 'ready', 'outline': {'osm': [i], 'src': OSM}, 'ring': R2(r), 'claims': {'by': 'outline', **LEAVE.get(slug, {})}, 'eave': num(e), 'top': {**num(T), 'v': top}, 'pieces': pcs, 'facades': {k: num(v) for k, v in fac.items()}, 'colours': num(col), 'on_outline': {'v': 0.35, 'how': 'measured', 'src': 'OSM 外框含庭院，只建其中的建築分塊'} if slug == 'yh_yang_sanlang' else {'v': 0.75, 'how': 'estimate', 'src': '門窗內縮 0.3 m 以上的部分不算在外框上'} if d.get('temple') else {'v': 0.85, 'how': 'measured', 'src': 'OSM 外框'}}
    if feats: rec['feats'] = [num(q) for q in feats]
    if d.get('text'): rec['text'] = [{'v': t, 'how': 'photo', 'src': next(q[2] for q in feats if q[0].get('text') == t)} if slug != 'yh_mrt_yongan' else {'v': t, 'how': 'measured', 'src': OSM + ' 站名；字的位置是估計'} for t in d['text']]
    if d.get('size'): rec['size'] = d['size']
    for q in feats:  # the lettering from the street, for build_civic.py look and game
        if q[0].get('kind') != 'name': continue
        R = P[q[0].get('piece', 0)][0]; u, v = R[q[0]['edge']], R[(q[0]['edge'] + 1) % len(R)]; l = math.dist(u, v); f = min(1, q[0]['u'] / l); nx, ny = (v[1] - u[1]) / l, -(v[0] - u[0]) / l; w = 20.0
        rec['poses'] = [{'id': 'name', 'X': round(u[0] + (v[0] - u[0]) * f + nx * w, 1), 'Y': round(u[1] + (v[1] - u[1]) * f + ny * w, 1), 'heading': round(math.degrees(math.atan2(-nx, -ny)) % 360, 1), 'pitch': 12, 'fov': 75}]
    if ph: rec['photos_seen'] = sorted(set(ph))
    out.append(rec); print(f"{slug:24}{name:16} pieces {[q['h']['v'] for q in pcs]} {pcs[0]['h']['how']} fronts {len(pcs[0]['front']['v'])} feats {len(feats)} {'photo' if ph else 'default'}")
J = lambda v: json.dumps(v, ensure_ascii=False, separators=(', ', ': '))
open(a.out, 'w').write('{"kind": "office",\n"note": "' + '永和區與 Y<0 帶狀區的公共建築，由 tools/blender/civic/offices_south.py 產生。沒有照片的用套件預設值並標明；廟宇的立面與屋頂是規則，不是實況。' + '",\n"items": [\n' + ',\n'.join(J(r) for r in out) + '\n]}\n'); print('wrote', a.out, len(out), os.path.getsize(a.out) // 1024, 'KB')
