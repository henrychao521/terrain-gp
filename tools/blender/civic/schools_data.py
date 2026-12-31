"""Collects data/civic/schools.json once from the maps: outlines, heights, walls, gates, running tracks and courts of the schools of the kit.

  <python with shapely> tools/blender/civic/schools_data.py --survey DIR --packages packages.json --dump DIR [--out data/civic/schools.json] [--only name,...] [--own OUT.json name=slug ...]
                                                            [--heights more.pkl]
--heights: for ground where data/taipei.json has no buildings yet (data/civic/schools_south.json: 永和 and the strip south of Y = 0): {"tpe3d": [(ring, h)], "nodes": [(x, y, DSM - DTM)]}.
Order there: height tag, tpe3d, DSM - DTM (median of the 20 m nodes 1.5 m inside), storeys, rule.

DIR of the survey: osm.pkl (OpenStreetMap, taiwan-261229, cut to the map, metres of data/taipei.json) and out/kit.json (gates, car ramps, ways in). What is
measured (outline, laser height, storeys tag), what is a rule for all schools ("default") and what is guessed from the plan ("estimate") is written beside each number.
Nothing here is drawn; kit_school.py does that. Which side of a wing has the open corridor is a guess from the plan: the long side that looks on the bigger open
space inside the school, towards the playground first.
"""
import argparse, json, math, os, pickle, sys
from collections import defaultdict
from shapely import STRtree
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import linemerge, substring, unary_union
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from civic import claims  # noqa: E402
from civic.core import REPO, ccw, seg_dist  # noqa: E402

FLOOR, PARAPET = 3.7, 1.1  # metres: the storey of a Taipei school and its roof parapet (fact sheet: median of 68 buildings 3.98 with the parapet)
OSM = 'OpenStreetMap 2026-12-29'; R1 = lambda v: round(float(v), 1); R2 = lambda v: round(float(v), 2)
num = lambda v, how, src, **k: {'v': v, 'how': how, 'src': src, **k}
polys = lambda g: [] if g.is_empty else [g] if g.geom_type == 'Polygon' else [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon']
lines = lambda g: [] if g.is_empty else [g] if g.geom_type in ('LineString', 'LinearRing') else [q for p in getattr(g, 'geoms', []) for q in lines(p)]

# ---------- what photos show of single schools (fact sheet schools/facts.json); the rest gets colours of the pool in kit_school.py
S = 'fact sheet schools, photos '
LOOK = {
    '師大附中': dict(wall='#d9d5c9', trim='#a8a9a1', gate='A', gate_c='#d8d6cd', post_c='#ae8f61', gate_w=12, gate_h=4.0, fence='rail', rail_c='#2b2d2c', src=S + 'fuzhong'),
    '成功高中': dict(wall='#c9c8c2', trim='#8e9aa3', gate='A', gate_c='#d2d0c8', post_c='#d2d0c8', gate_w=10, gate_h=5.0, fence='wall', fence_c='#cdb99d', fence_h=1.8, text='臺北市立成功高級中學', src=S + 'chenggong'),
    '大安高工': dict(wall='#dedd''d6', trim='#a9aba8', gate='B', src=S + 'daan'),
    '松山高中': dict(wall='#a78c8c', trim='#c9bcb8', gate='B', post_c='#a78c8c', src=S + 'songshan'),
    '松山工農': dict(wall='#cdbb94', trim='#7a6552', fence='rail', fence_c='#b9a383', src=S + 'ssvs'),
    '和平高中': dict(wall='#d5d4cd', trim='#c3beb2', fence='rings', fence_c='#c9c2b2', fence_h=1.9, src=S + 'heping'),
    '金華國中': dict(wall='#cdbfa5', trim='#a89880', fence='wall', fence_c='#8d7b6e', fence_h=2.0, src=S + 'jinhua'),
    '仁愛國中': dict(wall='#cfcbc0', trim='#8b6a55', fence='wall', fence_c='#a9a598', fence_h=2.0, src=S + 'renai_jh'),
    '敦化國中': dict(wall='#e4e3e1', trim='#8d8078', fence='rail', fence_c='#8d8078', rail_c='#2b2a2a', src=S + 'dunhua'),
    '信義國中': dict(fence='rail', src=S + 'xinyi'),
    '興雅國中': dict(wall='#d2d3d0', trim='#9c7568', src=S + 'xingya'),
    '東門國小': dict(wall='#a39e95', trim='#8d8880', gate='A', gate_c='#e2e0da', post_c='#e2e0da', gate_w=10, gate_h=4.4, fence='wall', fence_c='#8a857b', fence_h=1.8, src=S + 'dongmen'),
    '仁愛國小': dict(fence='rail', fence_c='#4e8a72', post_fence_c='#a09a8e', rail_c='#b9bcbb', src=S + 'renai_es'),
    # south of Y = 0 (schools_south.json); photographs in data/civic/CREDITS.md
    '秀朗國小': dict(wall='#cfd2cd', trim='#5f7d6c', gate='A', gate_c='#b5a88c', post_c='#565852', name_c='#4a4a48', gate_w=9, gate_h=4.4, fence='wall', fence_c='#8f8074', fence_h=1.8, text='秀朗國民小學', src='Commons "Xiulang Elementary School 2021-05-09"'),
    '秀山國小': dict(wall='#b9aca4', trim='#55585a', gate='R', gate_c='#dadad5', post_c='#8c8078', gate_w=14, gate_h=8.6, fence='rail', fence_c='#b3a899', src='Commons "新北市中和區秀山國民小學"; a white arch over the gate, its height and width by eye'),
    '永和國小': dict(wall='#cdc8bb', trim='#8f9a92', gate='A', gate_c='#9c968c', post_c='#8f5a4c', gate_w=8, gate_h=3.8, fence='rail', fence_c='#97928a', src='Mapillary 1941775223166813, 1686566305666462'),
    '復興商工': dict(wall='#a9a49c', trim='#8b867f', fence='wall', fence_c='#a5433f', fence_h=2.2, src='Mapillary 1021422213314677, 1006887591251655'),
    '萬芳高中': dict(wall='#c2b3a0', trim='#8f8a86', gate='C', post_c='#b7aa9b', fence='rail', src='Commons "臺北市立萬芳高級中學"'),
    '景美國中': dict(wall='#c6c1b8', trim='#a24a3c', gate='C', post_c='#cfccc6', fence='wall', fence_c='#cbc8c2', fence_h=1.6, src='Mapillary 445237477146998: white gate walls'),
    '景興國中': dict(wall='#a78f86', trim='#7d6c66', fence='rail', fence_c='#8d7a72', src='Mapillary 1113181259202613: brown-pink tile, tall fins'),
    '南山高中': dict(wall='#cfcbc0', trim='#9a958a', fence='wall', fence_c='#8d7365', fence_h=2.0, src='Mapillary 490063697063386, 522350920211616: brick wall on 廣福路, a cream round corner building'),
    '興德國小': dict(wall='#d3c5a6', trim='#a5624c', gate='A', gate_c='#a5624c', post_c='#a5624c', gate_w=12, gate_h=3.6, fence='wall', fence_c='#c9c3b6', fence_h=1.4, src='Commons "興德國小全景", "興德國小大門"'),
}
GATE = {'永和國小': [(3218.2, -196.0, 'photo', 'Mapillary 1941775223166813: a gate on 中正路, placed by eye, within some 10 m')],
        '復興商工': [(3385.7, -109.0, 'estimate', 'the gate of OpenStreetMap, 5.5 m further along the wall: at its own place a building stands behind it')]}  # gates the map lacks or that did not fit

NOT = {'r4627595': ['龍安坡黃宅濂讓居'], 'w447867793': ['tp:18819'], 'r4640324': ['sv1:0052']}  # (sv1:0052: the corrections of the map have taken it out already); a neighbour's small house whose outline runs 12 m2 into the school: it stays
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--survey', required=True); ap.add_argument('--packages', required=True); ap.add_argument('--dump', required=True); ap.add_argument('--out', default=os.path.join(REPO, 'data/civic/schools.json')); ap.add_argument('--only', default=''); ap.add_argument('--own', nargs='*', default=[]); ap.add_argument('--heights'); a = ap.parse_args()
    D = pickle.load(open(os.path.join(a.survey, 'osm.pkl'), 'rb')); AR = {q['id']: q for q in D['A']}; gm = lambda q: unary_union([Polygon(r, h).buffer(0) for r, h in q['g'] if len(r) > 3])
    KIT = {q['id']: q for q in json.load(open(os.path.join(a.survey, 'out/kit.json')))}; ag = [(q, gm(q)) for q in D['A']]; at = STRtree([g for _, g in ag])
    bars = [(w['t']['barrier'], LineString(w['p']), w['id']) for w in D['W'] if w['t'].get('barrier') in ('wall', 'fence', 'hedge') and len(w['p']) > 1]; have = {i for *_, i in bars}
    bars += [(q['t']['barrier'], g.exterior if g.geom_type == 'Polygon' else g.boundary, q['id']) for q, g in ag if q['t'].get('barrier') in ('wall', 'fence', 'hedge') and not g.is_empty and q['id'] not in have]; bt = STRtree([g for _, g, _ in bars])
    B, _ = claims.load_dumps(a.dump); T = json.load(open(os.path.join(REPO, 'data/taipei.json'))); src = []; [src.extend([k] * n) for n, k in T['bsrc']]
    G = [(k, Polygon(r).buffer(0), h, src[int(k[3:])] if k.startswith('tp:') else 'corridor list') for k, (r, h, *_ ) in B.items() if len(r) > 2]; gt = STRtree([g for _, g, *_ in G]); X = pickle.load(open(a.heights, 'rb')) if a.heights else {'tpe3d': [], 'nodes': []}; X3 = [(Polygon(r).buffer(0), h) for r, h in X['tpe3d'] if len(r) > 2]; x3 = STRtree([g for g, _ in X3]); xn = STRtree([Point(q[:2]) for q in X['nodes']]); MAP = box(1, T.get('y0', 0) + 1, T['nx'] * T['d'] - 1, T.get('y0', 0) + T['ny'] * T['d'] - 1)
    O = json.load(open(os.path.join(REPO, 'data/taipei_osm.json'))); LM = [Polygon([(l['p'][2 * i] / 10, l['p'][2 * i + 1] / 10) for i in range(len(l['p']) // 2)]).buffer(0) for l in O['landmarks'] if len(l['p']) >= 6]; RD = [(r[0], max(r[4] / 20, least), LineString([(r[6 + 2 * i] / 10, r[7 + 2 * i] / 10) for i in range((len(r) - 6) // 2)]), r[1]) for r, least in [*((r, 3.6) for r in O['roads']), *((r, 1.5) for r in O.get('alleys', []))] if r[5] <= 0 and r[0] <= 5 and len(r) >= 10]; rt = STRtree([r[2] for r in RD])
    P = [x for x in json.load(open(a.packages))['packages'] if x['id'] == 'B'][0]; todo = [(x['name'], x['osm'], x['rank'], None) for x in P['kit']['school']]
    if a.own: todo = []; own = dict(q.split('=') for q in a.own); ids = {'建國中學': 'r3392608', '北一女': 'r17885278', '中山女高': 'r4790859', '老松國小': 'r206467'}; todo = [(n, [ids[n]], 0, s) for n, s in own.items()]
    only = {s for s in a.only.split(',') if s}; out = []; taken = set()

    for name, osm, rank, slug in todo:
        if only and name not in only: continue
        site = gm(AR[osm[0]]) if osm[0] in AR and AR[osm[0]]['t'].get('amenity') in (('school', 'college', 'university') if a.heights else ('school',)) else None; tags = AR[osm[0]]['t'] if osm[0] in AR else {}; src_ids = [osm[0]]
        if site is None:  # only buildings are listed: the smallest school or campus ground that holds them, if the map has one
            u = unary_union([gm(AR[i]) for i in osm if i in AR]); c = [(g.area, q['id'], g) for q, g in (ag[i] for i in at.query(u)) if (q['t'].get('amenity') in ('school', 'college', 'university', 'kindergarten') or q['t'].get('landuse') == 'education') and g.area > u.area * 1.3 and g.intersection(u).area > 0.9 * u.area and g.area < 60000]
        if site is not None and not MAP.contains(site): site = max(polys(site.intersection(MAP)), key=lambda g: g.area)  # the ground runs over the edge of the map
        near = (site or gm(AR[osm[0]])).buffer(3)
        # ---- buildings
        L = []
        if site is not None:
            for i in at.query(site):
                q, g = ag[i]; t = q['t']
                if t.get('building') in (None, 'no') or g.area < 12 or g.intersection(site).area < 0.6 * g.area or q['id'] == osm[0]: continue
                L += [(q['id'] + (f'#{k}' if k else ''), t, p) for k, p in enumerate(sorted(polys(g), key=lambda p: -p.area)) if p.area > 12]
        for i in osm:
            if i in AR and AR[i]['t'].get('building') not in (None, 'no') and i not in {x[0] for x in L}: L += [(i, AR[i]['t'], p) for p in polys(gm(AR[i]))[:1]]
        L.sort(key=lambda x: -x[2].area); keep = []
        for i, t, p in L:  # an outline inside another one is a part of it
            p = p.simplify(0.15); p = p if p.is_valid else p.buffer(0)
            if p.geom_type != 'Polygon' or a.heights and not MAP.contains(p) or any(p.intersection(q).area > 0.5 * p.area for _, _, q in keep): continue
            if any(p.intersection(q).area > 0.1 * q.area for q in LM): continue  # an old house on the ground of the school that the game has already
            keep.append((i, t, p))
        fields = []; lots = []
        if site is not None:
            for i in at.query(site):
                q, g = ag[i]; t = q['t']; k = 'track' if t.get('leisure') == 'track' or t.get('athletics') else 'court' if t.get('leisure') == 'pitch' else 'pool' if t.get('leisure') == 'swimming_pool' and t.get('location') != 'indoor' else None
                if k and g.area > 60 and g.intersection(site).area > 0.7 * g.area: fields += [(k, q['id'], t, p) for p in polys(g)[:1]]
        solid = unary_union([p for *_, p in keep]) if keep else Polygon(); ground = unary_union([p for *_, p in fields]) if fields else Polygon(); also, parts, xtra = [], [], []
        if site is not None:  # buildings the game has on the ground of the school and the map has not
            for i in gt.query(site):
                k, g, h, s = G[i]
                if g.intersection(site).area < 0.6 * g.area: continue
                inside = g.intersection(solid.buffer(0.8)).area / max(g.area, 1e-6)
                if inside >= 0.5: continue
                if inside > 0.1 or g.intersection(ground).area > 0.1 * g.area or g.area < 25 or h < 2.5 or any(g.intersection(p).area > 1 for _, _, p in xtra): also.append(k)
                else: p = g.simplify(0.2); p.geom_type == 'Polygon' and p.is_valid and xtra.append((k.replace(':', '_'), {'_h': h, '_s': s}, p))
        both = keep + xtra; solid = unary_union([p for *_, p in both]) if both else Polygon()
        for i in gt.query(solid) if both else ():  # and what sticks half in a building of the school
            k, g, *_ = G[i]; q = g.intersection(solid).area
            if k not in also and max(g.intersection(p.buffer(0.8)).area for _, _, p in both) < 0.52 * g.area and (q > 0.22 * g.area or q > 28) and not any(k.replace(':', '_') == x[0] for x in xtra): also.append(k)
        also = [k for k in also if k not in taken]; taken.update(also)  # one school each
        rows = keep + xtra; body = unary_union([p for *_, p in rows]) if rows else Polygon(); play = [p.centroid for k, _, _, p in fields if k == 'track'] or [p.centroid for k, _, _, p in fields]
        # roads one can look from
        cen = body.centroid if site is None else site.centroid; V = []
        for i in rt.query((site or body).buffer(95)):
            c, half, ln, nm = RD[i]; n = max(1, round(ln.length / 8))
            for j in range(n + 1):
                q = ln.interpolate(j / n, normalized=True)
                if near.buffer(92).contains(q): V.append((q.x, q.y, 1.0 if c <= 3 else 0.7 if c == 4 else 0.45))
        block = STRtree([p for *_, p in rows]); others = [G[i][1] for i in gt.query((site or body).buffer(95)) if G[i][2] > 3 and G[i][1].intersection((site or body).buffer(1)).area < 0.4 * G[i][1].area]; ot = STRtree(others) if others else None
        def seen(m, n):  # how much road sees the point m of a wall that looks to n
            s = 0
            for x, y, w in V:
                dx, dy = x - m[0], y - m[1]; d = math.hypot(dx, dy)
                if d > 92 or (dx * n[0] + dy * n[1]) < 0.2 * d: continue
                l = LineString([(m[0] + n[0] * 0.4, m[1] + n[1] * 0.4), (x, y)])
                if any(rows[k][2].buffer(-0.1).intersects(l) for k in block.query(l)) or ot is not None and any(others[k].intersects(l) for k in ot.query(l)): continue
                s += w * (1 - d / 110)
            return s
        def open_to(m, n):  # free ground in front of a wall, inside the school
            l = LineString([(m[0] + n[0] * 0.4, m[1] + n[1] * 0.4), (m[0] + n[0] * 90, m[1] + n[1] * 90)])
            if site is not None: q = l.intersection(site.buffer(1.0)); q = [g for g in lines(q) if g.distance(Point(l.coords[0])) < 1]; l = q[0] if q else LineString([l.coords[0], (m[0] + n[0], m[1] + n[1])])
            d = l.length
            for k in block.query(l):
                q = l.intersection(rows[k][2].buffer(-0.1))
                if not q.is_empty: d = min(d, Point(l.coords[0]).distance(q))
            return d
        rs = claims.road_segments(*(lambda b: (b[0] - 5, b[2] + 5, b[1] - 5, b[3] + 5))(body.bounds), O)
        for k, (i, t, p) in enumerate(rows):
            ring = [(R2(x), R2(y)) for x, y in ccw(list(p.exterior.coords))]; r2 = [(R2(x), R2(y)) for x, y in claims.clear_roads(ring, rs)]; moved = max(math.dist(a_, b_) for a_, b_ in zip(ring, r2)); ring = r2 if moved > 0.25 and Polygon(r2).is_valid else ring; moved = moved if ring is r2 else 0
            if i == 'w387803930': ring = [(R2(max(x, 6866.4)), R2(y)) for x, y in ring]; ring = [q for n_, q in enumerate(ring) if q[0] != 6866.4 or ring[n_ - 1][0] != 6866.4 or ring[(n_ + 1) % len(ring)][0] != 6866.4]; moved = 1.9  # a lane runs along its whole length: the wall stands back from it
            deep = lambda z: max((h_ - seg_dist(*z, a_, b_) for a_, b_, h_ in rs), default=0)
            if any(deep((a_[0] + (b_[0] - a_[0]) * f_ / 20, a_[1] + (b_[1] - a_[1]) * f_ / 20)) > 0.7 for a_, b_ in zip(ring, ring[1:] + ring[:1]) for f_ in range(20)):  # the road runs through the middle of a wall
                q_ = [(a_[0] + (b_[0] - a_[0]) * f_ / max(1, int(math.dist(a_, b_) / 4)), a_[1] + (b_[1] - a_[1]) * f_ / max(1, int(math.dist(a_, b_) / 4))) for a_, b_ in zip(ring, ring[1:] + ring[:1]) for f_ in range(max(1, int(math.dist(a_, b_) / 4)))]
                P_ = Polygon(claims.clear_roads(q_, rs)).buffer(0).simplify(0.08); P_ = max(polys(P_), key=lambda g: g.area); ring = [(R2(x), R2(y)) for x, y in ccw(list(P_.exterior.coords))]; moved = max(moved, 1.0)
            holes = [[(R2(x), R2(y)) for x, y in ccw(list(h.coords))] for h in p.interiors if Polygon(h).area > 12]; mr = p.minimum_rotated_rectangle; e = sorted((math.dist(*mr.exterior.coords[j:j + 2]) for j in (0, 1))) if mr.geom_type == 'Polygon' else (1, 1); nm = t.get('name') or ''
            # height: a tag, the laser scan, the storeys, a rule
            hit = [(G[j][1].intersection(p).area, G[j][2], G[j][3]) for j in gt.query(p)]; las = sorted((h, A_) for A_, h, s in hit if s.startswith('tpe3d') and A_ > 4) or sorted((X3[j][1], A_) for j in x3.query(p) if (A_ := X3[j][0].intersection(p).area) > 4); dn = sorted(float(X['nodes'][j][2]) for j in xn.query(p.buffer(-1.5), predicate='contains')) if len(X['nodes']) else []; dn = [q_ for q_ in dn if q_ > 2.4]; dh = dn[len(dn) // 2] if dn else None; cov = sum(A_ for _, A_ in las) / p.area; lv = None
            try: lv = int(float(str(t.get('building:levels')).split(';')[0]))
            except ValueError: pass
            hm = None
            if las and cov > 0.35:
                c = 0
                for h, A_ in las:
                    c += A_
                    if c >= cov * p.area / 2: hm = h; break
            try: tag = float(t['height'])
            except (KeyError, ValueError): tag = None
            if i.startswith(('tp_', 'ov_')) or '_h' in t: hh, sh = num(R1(t['_h']), 'measured' if t['_s'].startswith('tpe3d') else 'estimate', 'data/taipei.json: ' + t['_s']), None
            elif tag and 2 < tag < 90: hh, sh = num(R1(tag), 'measured', OSM + ', height tag'), None
            elif hm and hm > 2.4 and (lv is None or 3.0 <= hm / max(lv, 1) <= 5.4): hh, sh = num(R1(hm), 'measured', 'tpe3d (city 3D buildings), median over the outline', pm=1.5), None
            elif hm and lv and (p.area >= 1000 and hm > 5.4 * lv or lv >= 10 and hm < 3 * lv): hh, sh = num(R1(hm), 'measured', f'tpe3d (city 3D buildings), median over the outline; the map says {lv} storeys, which does not fit', pm=2.5), None  # a big house measured as a whole: 老松國小 and the hall of 中山女高 showed in photos that the laser is right there
            elif dh and p.area > 60 and (lv is None or 3.0 <= dh / lv <= 5.4): hh, sh = num(R1(dh), 'measured', f'DSM - DTM (20 m), median of {len(dn)} nodes inside the outline', pm=3), None
            elif lv: hh, sh = num(R1(lv * FLOOR + PARAPET), 'estimate', f'storeys x {FLOOR} + {PARAPET} m' + (f'; the laser height {hm:.1f} m does not fit {lv} storeys' if hm else '')), None
            elif p.area > 260: hh, sh = num(R1(4 * FLOOR + PARAPET), 'default', 'no height known: four storeys'), None
            else: hh, sh = num(3.6, 'default', 'no height known: a small building, one storey'), None
            fl = num(lv, 'stated', OSM + ', building:levels') if lv else num(max(1, round((hh['v'] - PARAPET * (hh['v'] > 5)) / FLOOR)), 'estimate', f'height / {FLOOR} m')
            if not 2.6 < hh['v'] / fl['v'] < 5.4 and hh['v'] > 5: fl = num(max(1, round((hh['v'] - PARAPET) / 3.9)), 'estimate', 'height / 3.9 m; the storeys tag does not fit the height')
            depth = p.area / max(e[1], 1)
            use = 'roof' if t.get('building') in ('roof', 'carport') or '風雨' in nm else 'hall' if any(w in nm for w in ('活動中心', '體育館', '禮堂', '中正堂', '游泳', '體育')) else 'small' if p.area < 130 or e[0] < 5.5 and (hh['v'] < 7 or e[1] < 12) else 'class'
            if use == 'small' and any(f[0] == 'track' and f[3].distance(p) < 9 for f in fields) and 25 < p.area and hh['v'] < 8: use = 'stage'
            # walls: what each side is, and how much road sees it
            n = len(ring); see, side = [], []; E = []
            for j in range(n):
                q, r = ring[j], ring[(j + 1) % n]; l = math.dist(q, r) or 1e-9; nn = ((r[1] - q[1]) / l, -(r[0] - q[0]) / l); ms = [((q[0] + r[0]) / 2, (q[1] + r[1]) / 2)] if l < 25 else [(q[0] + (r[0] - q[0]) * f, q[1] + (r[1] - q[1]) * f) for f in (0.2, 0.5, 0.8)]; v = max(seen(m, nn) for m in ms) if l > 1.2 else 0; see.append(min(9, int(math.ceil(v / 1.6)))); E.append((l, nn, ms[len(ms) // 2]))
            for j in range(n):
                l, nn, m = E[j]; a0, a2 = ring[j - 1], ring[(j + 2) % n]; cr = lambda a_, b_, c_: (b_[0] - a_[0]) * (c_[1] - b_[1]) - (b_[1] - a_[1]) * (c_[0] - b_[0]); lp, ln_ = E[j - 1][0], E[(j + 1) % n][0]
                bump = 2.4 <= l <= 8.5 and lp < 7 and ln_ < 7 and cr(a0, ring[j], ring[(j + 1) % n]) > 0 and cr(ring[j], ring[(j + 1) % n], a2) > 0 and cr(ring[j - 2], a0, ring[j]) < 0 and cr(ring[(j + 1) % n], a2, ring[(j + 3) % n]) < 0
                side.append('s' if bump and use == 'class' else '?' if l >= 9 else 'e')
            if use == 'class':
                for j in range(n):
                    if side[j] != '?': continue
                    l, nn, m = E[j]; best = None  # the wall across the wing
                    for k2 in range(n):
                        if E[k2][0] < 7 or E[k2][1][0] * nn[0] + E[k2][1][1] * nn[1] > -0.95: continue
                        q = ring[k2]; r = ring[(k2 + 1) % n]; dd = -((q[0] - m[0]) * nn[0] + (q[1] - m[1]) * nn[1]); al = lambda z: (z[0] - m[0]) * -nn[1] + (z[1] - m[1]) * nn[0]; lo, hi = sorted((al(q), al(r)))
                        if 5 < dd < 30 and hi > -l * 0.3 and lo < l * 0.3 and (best is None or dd < best[0]): best = (dd, k2)
                    sc = lambda j_: open_to(E[j_][2], E[j_][1]) + (40 if play and min((c.x - E[j_][2][0]) * E[j_][1][0] + (c.y - E[j_][2][1]) * E[j_][1][1] for c in play[:1]) > 6 and min(math.hypot(c.x - E[j_][2][0], c.y - E[j_][2][1]) for c in play[:1]) < 130 else 0) - (25 if see[j_] >= 5 else 0)
                    side[j] = ('e' if l < 18 and max(E[j - 1][0], E[(j + 1) % n][0]) > 1.6 * l else 'c') if best is None or best[0] > 24 else 'o' if (sc(j), j) > (sc(best[1]), best[1]) else 'c'
            else: side = ['e' if use == 'small' and hh['v'] > 7 else 'b'] * n  # a stair tower, a lift: rows of small windows
            q = {'id': i, 'role': 'building', 'use': use}
            if nm and osm[0] != 'r4602300': q['name'] = nm  # the police college: outlines only
            if moved: q['note'] = f'corners moved up to {moved:.1f} m out of the carriageway, as the game does with every building'
            c = t.get('building:colour', '')
            if len(c) == 7 and c[0] == '#': q['colour'] = num(c.lower(), 'stated', OSM + ', building:colour')
            q.update(storeys=fl, h=hh, sides=''.join(side), see='s' + ''.join(map(str, see)), ring=ring); holes and q.update(holes=holes); parts.append(q)
        for k, i, t, p in fields:
            p = p.simplify(0.25 if k == 'track' else 0.1); q = {'id': i, 'role': k, 'ring': [(R2(x), R2(y)) for x, y in ccw(list(p.exterior.coords))]}
            if k == 'track':
                hs = sorted((Polygon(h) for h in p.interiors), key=lambda h: -h.area); inn = hs[0] if hs and hs[0].area > 0.3 * p.area else None
                if inn is None: w = 5.0 if p.area > 2500 else 3.6; inn = max(polys(p.buffer(-w)) or [Polygon()], key=lambda g: g.area).simplify(0.25); q['lanes'] = num(w, 'estimate', 'the map has only the outer edge; width of four lanes')
                else: q['lanes'] = num(R1((p.area) / ((p.exterior.length + inn.exterior.length) / 2)), 'measured', OSM + ', inner edge')
                if inn.area > 50: q['holes'] = [[(R2(x), R2(y)) for x, y in ccw(list(inn.exterior.coords))]]
            for z in ('surface', 'sport'):
                if t.get(z): q[z] = t[z]
            parts.append(q)
        # ---- gates and walls
        gates, walls = [], []; kr = KIT.get(osm[0])
        if site is not None:
            rim = site.boundary; way = unary_union([ln.buffer(h + 0.5) for _, h, ln, _ in (RD[i] for i in rt.query(site.buffer(20)))]) if len(rt.query(site.buffer(20))) else Polygon(); inside = body.buffer(0.9)
            def road_at(p): c = sorted((ln.distance(p), c, nm) for c, h, ln, nm in (RD[i] for i in rt.query(p.buffer(34)))); return min(((c, d, nm) for d, c, nm in c if d < 32), default=(9, 99, ''))
            cand = [(x, y, 'measured', OSM + ' barrier=gate') for _, _, x, y in kr['gate']] + [(x, y, 'measured', OSM + ' entrance') for *_, x, y in kr['entr']] if kr else []
            if kr and not cand: cand = [(x, y, 'estimate', 'car ramp of the city pavement survey (data.taipei 134909)') for x, y in kr['ramps']] or [(x, y, 'estimate', OSM + ', a way leads in here') for x, y, _ in kr['ways_in']]
            cand = GATE.get(name, []) + cand
            if not cand or a.heights:  # the middle of the side along the biggest road
                pts = [rim.interpolate(d) if rim.geom_type != 'MultiLineString' else rim.interpolate(d) for d in range(0, int(rim.length), 6)]; pts = [(road_at(p), p) for p in pts if inside.distance(p) > 2]; m = min((q[0][0] for q in pts), default=9); q = [p for r, p in pts if r[0] == m and r[1] < 24]
                if q: c = MultiPolygon([p.buffer(0.1) for p in q]).centroid; p = min(q, key=lambda z: z.distance(c)); cand += [(p.x, p.y, 'default', 'nothing known: the middle of the side along the biggest road')]
            # wall lines beside the edge of the ground, each stretch once
            got = Polygon(); W = []
            for kind, ln, i in sorted(((bars[i][0], bars[i][1], bars[i][2]) for i in bt.query(site.buffer(5))), key=lambda q: (q[2] != osm[0], -q[1].intersection(rim.buffer(5)).length)):
                q = ln.intersection(rim.buffer(5)).difference(got)
                if q.length < 3: continue
                for l in lines(linemerge(q) if q.geom_type == 'MultiLineString' else q):
                    if l.length > 2.5: W.append((kind, l, 'measured', OSM + ' barrier=' + kind)); got = got.union(l.buffer(6.5, cap_style='flat'))
            miss = rim.difference(got.buffer(0.6)).difference(body.buffer(2.0)).difference(MAP.boundary.buffer(1.0))
            for l in lines(linemerge(miss) if miss.geom_type == 'MultiLineString' else miss):
                if l.length > 6: W.append(('wall', l, 'estimate', 'no wall on the map here: along the edge of the ground'))
            allw = unary_union([l for _, l, *_ in W]) if W else rim
            for x, y, how, s in cand:
                if how == 'default' and gates: continue
                p = Point(x, y); t_ = min(W, key=lambda q: q[1].distance(p))[1] if W and allw.distance(p) < 12 else rim if rim.geom_type == 'LineString' else rim; d = t_.project(p); c = t_.interpolate(d); f0, f1 = t_.interpolate(max(0, d - 2.5)), t_.interpolate(min(t_.length, d + 2.5)); l = f0.distance(f1)
                if l < 0.5 or any(math.dist((c.x, c.y), g['at']) < 9 for g in gates): continue
                n = ((f1.y - f0.y) / l, -(f1.x - f0.x) / l); n = n if not site.buffer(0.5).contains(Point(c.x + n[0] * 4, c.y + n[1] * 4)) else (-n[0], -n[1])
                if site.contains(Point(c.x + n[0] * 5, c.y + n[1] * 5)): continue  # a door inside the school
                r = road_at(c)
                if r[0] == 9 and gates: continue
                lane = LineString([(c.x + n[0] * 1.6, c.y + n[1] * 1.6), (c.x - n[0] * 3, c.y - n[1] * 3)]).buffer(1.9, cap_style='flat')
                if body.intersects(lane): continue  # stands in the wall of a building
                d_ = (-n[1], n[0]); foot = lambda s_, a_, b_, f_=0.7: Polygon([(c.x - n[0] * s_ + d_[0] * u_ + n[0] * v_, c.y - n[1] * s_ + d_[1] * u_ + n[1] * v_) for u_, v_ in ((a_, -0.7), (b_, -0.7), (b_, f_), (a_, f_))])
                sh = next((s_ for s_ in (0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4) if not foot(s_, -4.6, 4.6).intersects(way)), None)  # the wall of the map lies in the road of the game: the gate steps back
                if sh is None: continue
                free = [q_ for q_, (a_, b_) in (('left', (-10.6, -2.8)), ('right', (2.8, 10.6))) if not foot(sh, a_, b_).intersects(way) and not foot(sh, a_, b_).intersects(body)]; c = Point(c.x - n[0] * sh, c.y - n[1] * sh)
                gates.append({'at': [R2(c.x), R2(c.y)], 'az': round(math.degrees(math.atan2(n[0], n[1])) % 360, 1), 'road': r[2], 'board': free[0] if len(free) == 1 else 'both' if free else 'none', 'rank': (r[0], r[1] > 20, r[1]), 'where': num(1, how, s)})
            gates.sort(key=lambda g: g['rank']); gates = gates[:4]
            for k, g in enumerate(gates): g.pop('rank'); g['where'] = {'v': 'main' if k == 0 else 'side', **{q: g['where'][q] for q in ('how', 'src')}}; g['opening'] = num(6.0 if k == 0 else 3.8, 'default', 'rule for all schools: 6 m at the main gate, 3.8 m at the others')
            hole = unary_union([Point(g['at']).buffer(g['opening']['v'] / 2 + (1.0 if k == 0 else 0.45)) for k, g in enumerate(gates)]) if gates else Polygon()
            for kind, l, how, s in W:
                for q in lines(l.difference(hole).difference(inside).difference(way)):
                    q = q.simplify(0.35)
                    if q.length < 1.5: continue
                    c = list(q.coords); m = q.interpolate(0.5, normalized=True); f = q.interpolate(min(q.length, q.length / 2 + 0.5)); dx, dy = f.x - m.x, f.y - m.y; l2 = math.hypot(dx, dy) or 1
                    right = (m.x + dy / l2 * 1.5, m.y - dx / l2 * 1.5); c = c[::-1] if site.contains(Point(right)) else c  # the road on the right hand, as an outline has it
                    v = 0
                    for z in (0.15, 0.5, 0.85): w = q.interpolate(z, normalized=True); v = max(v, sum(wt * (1 - math.dist((w.x, w.y), (x, y)) / 60) for x, y, wt in V if math.dist((w.x, w.y), (x, y)) < 45))
                    walls.append({'kind': kind, 'see': str(min(9, int(math.ceil(v / 1.2)))), 'how': how, 'src': s, 'line': [(R2(x), R2(y)) for x, y in c]})
        big = max((q for q in parts if q['role'] == 'building'), key=lambda q: (not (a.heights and q['use'] == 'roof'), abs(claims.area([tuple(p) for p in q['ring']]))), default=None)
        if big is None: print('no building:', name); continue
        lk = LOOK.get(name); c = site.centroid if site is not None else body.centroid
        rec = {'id': osm[0], 'name': name, 'slug': slug or 's_' + osm[0], 'rank': num(rank, 'measured', 'survey/ranking.json'), 'status': 'ready', 'at': [R1(c.x), R1(c.y)], 'outline': {'osm': [osm[0]] + [q['id'] for q in parts if q['id'][0] in 'rw' and q['id'] != osm[0]], 'src': OSM}, 'claims': {'by': 'outline', **({'also': sorted(also)} if also else {}), **({'not': NOT[osm[0]]} if osm[0] in NOT else {})},
               'storeys': big['storeys'], 'eave': big['h'], 'gates': gates}
        if gates:  # where to look from: the road in front of the main gate, and further along it
            x, y = gates[0]['at']; h = math.radians(gates[0]['az']); n = (math.sin(h), math.cos(h)); Q = [(abs(math.hypot(px - x, py - y) - 17), px, py) for px, py, _ in V if (px - x) * n[0] + (py - y) * n[1] > 0.75 * math.hypot(px - x, py - y) and 10 < math.hypot(px - x, py - y) < 45]; Q2 = [(abs(math.hypot(px - x, py - y) - 50) + (30 if (px - x) * n[0] + (py - y) * n[1] < 5 else 0), px, py) for px, py, _ in V if 30 < math.hypot(px - x, py - y) < 80]
            rec['poses'] = [{'id': i, 'X': R1(q[1]), 'Y': R1(q[2]), 'heading': round(math.degrees(math.atan2(tx - q[1], ty - q[2])) % 360), 'pitch': 6, 'fov': 75, 'eye': 1.5} for i, q, tx, ty in (('gate', min(Q, default=None), x, y), ('along', min(Q2, default=None), (x + c.x) / 2, (y + c.y) / 2)) if q]
        if lk: rec['look'] = {k: num(v, 'photo' if k in ('gate', 'fence') or k.endswith('_c') and k != 'name_c' or k in ('wall', 'trim') else 'estimate', lk['src']) for k, v in lk.items() if k != 'src'}
        nm = (lk or {}).get('text')
        if nm: rec['text'] = [num(nm, 'photo', lk['src'])]; rec['look'].pop('text')
        elif site is not None and gates and rank <= 90: rec['text'] = [num(tags['name'], 'measured', OSM + ', name')]  # the picture with the letters has room for 210 characters, so not every school gets its name
        if name == '成功高中':
            e = lambda v: num(v, 'estimate', S + 'chenggong: read against the 4.9 m bays and the 19.5 m roof'); rec['towers'] = [{'on': 'w263473862', 'wall': 'w1', 'u': num(0.532, 'photo', 'in line with the gate'), 'width': e(9.0), 'depth': e(6.0), 'height': e(24.5), 'out': e(0.6), 'colour': num('#c9c8c2', 'photo', S + 'chenggong'), 'edge': num('#cdb99d', 'photo', S + 'chenggong')}]
        if not gates: rec.pop('gates')
        elif site is not None: rec['az'] = gates[0]['az']
        # no guard posts: neither those the map names nor the unnamed low boxes right beside a gate
        post = {q['id'] for q in parts if q['role'] == 'building' and (any(w in q.get('name', '') for w in ('警衛', '守衛', '傳達', '門房')) or q['use'] in ('small', 'class') and not q.get('name') and q['h']['v'] < 6 and Polygon(q['ring']).area < 70 and any(math.dist(g['at'], z) < 14 for g in gates for z in q['ring']))}
        if post: parts = [q for q in parts if q['id'] not in post]; rec['outline']['osm'] = [i for i in rec['outline']['osm'] if i not in post]; print('   left out beside the gates:', len(post))
        rec['walls'] = walls; rec['parts'] = parts; out.append(rec); print(f"{name:12} bld {len(keep)}+{len(xtra)} also {len(also)} fields {len(fields)} gates {len(gates)} walls {len(walls)} {sum(LineString(w['line']).length for w in walls):.0f} m", flush=True)
    if not a.own:  # the highest point follows from the roofs and what the kit puts on them: read off the finished model, so civic_check T7 only notices later changes of it
        import build_civic as C
        for r in out:
            k = C.make(json.loads(json.dumps({**r, 'kind': 'school'})), 'civic.kit_school'); ext = lambda p: [max(q[c] for q in p) - min(q[c] for q in p) for c in (0, 1, 2)]
            per = lambda p: sum(math.dist(a_, b_) for a_, b_ in zip(p['ring'], p['ring'][1:] + p['ring'][:1])); bs = [p for p in r['parts'] if p['role'] == 'building']; o_ = sum(per(p) for p in bs if p['use'] in ('roof', 'stage')) / sum(map(per, bs))
            if o_ > 0.07: r['on_outline'] = num(R2(0.96 - o_), 'measured', 'the rest is roofs on posts, which have no walls')
            if not any(abs(q[2] - r['eave']['v']) <= 0.45 for f in k.near.f for q in f[1]):  # on a slope: the roof seen from the middle height of the ground
                b_ = max(bs, key=lambda p: abs(claims.area([tuple(q) for q in p['ring']]))); g_ = sorted(k.ground(*q) for q in b_['ring']); r['eave'] = {**r['eave'], 'v': R1(b_['h']['v'] + g_[len(g_) // 2]), 'src': r['eave']['src'] + '; seen from the middle height of the ground of the school'}
            z = max(q[2] for f in k.near.f if min(e for e in ext(f[1]) if e > 1e-3) > 0.35 for q in f[1]); r['top'] = num(R1(z), 'estimate', 'the highest roof, with the stair heads (2.7 m) and water tanks the kit sets on it by rule')
    # one part, wall or gate per line: readable in a diff
    J = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':')); rows = []
    for r in out:
        head = {k: v for k, v in r.items() if k not in ('gates', 'walls', 'parts')}; t = J(head)[:-1]
        for k in ('gates', 'walls', 'parts'):
            if r.get(k): t += f',\n "{k}":[\n  ' + ',\n  '.join(J(q) for q in r[k]) + ']'
        rows.append(t + '}')
    note = 'Collected by tools/blender/civic/schools_data.py from OpenStreetMap (c) OpenStreetMap contributors (ODbL), tpe3d heights and the pavement survey of the city. sides: one letter per wall of the ring: c classrooms, o open corridor, s stairs, e end wall, b plain; see: one digit per wall after the s, 0-9: how much road sees it.'
    open(a.out, 'w', encoding='utf-8').write('{"kind":"school","note":' + J(note) + ',"items":[\n' + ',\n'.join(rows) + '\n]}\n'); print('wrote', a.out, len(out), os.path.getsize(a.out) // 1024, 'KB')
if __name__ == '__main__': main()
