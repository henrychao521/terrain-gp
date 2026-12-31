"""Ordinary buildings the old part of the map (5600 x 4200 m, before 2026-12-30) lacks, added without touching one that is there.

  python3 tools/fill_old_part.py <dtm.zip> <dsm.zip> <taiwan.osm.pbf> [--built] [--dry] [--report FILE]

The old part was drawn from the city's 3D model alone. That model knows nothing outside Taipei City (永和, 中和 were empty) and lacks much inside; and
the corridor files (data/corridors) emptied the blocks inside their loops: "area" is the outer edge of a band round a circuit, without its hole.

Two sources, in this order:
 1. The city model's own buildings that a corridor's area swallowed although the corridor never looked at them (not in its "replaces").
 2. OpenStreetMap outlines where nothing is drawn. Heights as for the enlarged part (the rules, their order and their errors are in
    tools/prep_area_base.py, whose functions do the work): height tag, DSM - DTM, storeys, else the neighbours' - a guess.

Left out: outlines that share more than a strip of a metre or two with something drawn (SLIVER); what stands on a carriageway or under a road deck;
roofs, stations on viaducts, building sites, things under 40 m2 without a height, bare ground in the DSM; what somebody looked at and found gone; and
the institutions tools/fill_left_out.json lists, because a model of their own or a kit builds them (tools/blender/civic). With --built only
what a finished model (data/civic/index.json) stands on, and things under 100 m2 in the grounds of those that are built (mostly gatehouses): run it again like that when the
institutions are done, it adds what is still missing, such as the other houses of a compound of which only the main one has a model.

Where they go:
 data/taipei.json, at the end ("bsrc" has a row per source, "old part: ..."). [height dm, x, y, ...], whole metres.
 data/street_facts/extra_buildings.json, at the end, ids tpe3d:<index> and osm:<id>: inside a corridor's area, where taipei.json is not drawn; in every
   tile that has corridor buildings, because those would get other roof tanks and scooters if new ones were drawn before them (one row of random
   numbers); and public buildings anywhere, which there can be said to have no shops.
What is drawn today is read from models/taipei/footprints.json, so rebuild the tiles and run tools/blender/footprints.py before running this twice.
"""
import argparse, json, math, os, sys, time
from collections import Counter
import numpy as np, shapely
from shapely.strtree import STRtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blender'))
import prep_area_base as P
from civic.claims import outline
from area import OLD_SX, OLD_SY

OLD = shapely.box(0, 0, OLD_SX, OLD_SY); TS = 700; ENTRY = P.entry
SLIVER = .3, 4  # an outline is new when less than 30 % of it is drawn and less than 4 m2 is left of that after 1 m off all round
HOW = {'tpe3d': ('stated', '臺北市3D近似建物模型 (tpe3d)'), 'tag': ('stated', 'OSM height'), 'levels': ('estimate', 'OSM storeys, 3.2 m each + 2'), 'dsm': ('measured', 'DSM - DTM, 20 m nodes'),
       'parts': ('estimate', 'OSM building:part, height or storeys'), 'dsm tower': ('estimate', 'tower shape and height from DSM - DTM, 20 m nodes'), 'by hand': ('estimate', 'by hand'), 'guess': ('estimate', "a guess: the neighbours' height")}
PUBLIC = {'school', 'university', 'college', 'kindergarten', 'government', 'public', 'civic', 'hospital', 'fire_station', 'police', 'library', 'museum', 'train_station', 'transportation', 'sports_hall', 'sports_centre', 'stadium', 'grandstand',
          'toilets', 'service', 'guardhouse', 'dormitory', 'military', 'courthouse', 'post_office', 'theatre', 'community_centre', 'clinic', 'townhall', 'social_facility', 'research_institute', 'arts_centre'}
LOW = {'toilets', 'service', 'guardhouse', 'shed', 'hut', 'garage', 'garages', 'outbuilding', 'kiosk'}
SACRED = {'temple', 'shrine', 'church', 'chapel', 'mosque', 'monastery', 'religious', 'cathedral'}
poly = lambda q: shapely.Polygon(q).buffer(0)
dm = lambda p: [(p[i] / 10, p[i + 1] / 10) for i in range(0, len(p) - 1, 2)]
J = lambda p, d=None: json.load(open(p)) if os.path.exists(p) else d


def temple(t): return (t.get('building') in ('temple', 'shrine') or t.get('amenity') == 'place_of_worship') and (t.get('religion') in ('taoist', 'buddhist', 'chinese_folk') or not t.get('religion') and t.get('name', '')[-1:] in tuple('宮廟寺殿祠'))
def guess(h, g, t):
    """the neighbours' height is too much for a hut or a temple hall, and for a narrow house: on 1396 outlines of 40 to 150 m2 that the city model has,
    a cap of 2 x the root of the area takes the share that is off by more than 6 m from 14 to 11 %"""
    return min(h, 3.5 if t.get('building') in LOW else 8. if temple(t) else 2 * math.sqrt(g.area) if g.area < 150 else 99.)


class Ground:
    """what new buildings have to keep off: carriageways as build_tile.py clears them (clear_roads), decks above, and what is drawn"""
    def __init__(s, osm):
        s.seg, deck = [], []
        for r in osm['roads']:
            p = dm(r[6:])
            if len(p) < 2: continue
            if r[5] > 0: deck.append(shapely.LineString(p).buffer(r[4] / 20)); continue
            if r[0] > 5: continue
            s.seg += [(a, b, r[4] / 10, max(r[4] / 20, 3.6) + .6) for a, b in zip(p, p[1:]) if a != b]
        s.line = [shapely.LineString((a, b)) for a, b, *_ in s.seg]; s.lt = STRtree(s.line); s.band = np.array([l.buffer(q[3] + .1) for l, q in zip(s.line, s.seg)], object); s.bt = STRtree(s.band)
        s.deck = np.array(deck, object); s.dt = STRtree(s.deck)
    def roads(s, g): i = s.bt.query(g); return shapely.union_all(s.band[i]) if len(i) else shapely.Polygon()
    def under(s, g): i = s.dt.query(g); return shapely.union_all(s.deck[i]).intersection(g).area / g.area if len(i) else 0.
    def cleared(s, ring):
        """clear_roads of build_tile.py: corners pushed out of the carriageways; None: it stands in a road"""
        out = [list(p) for p in ring]; cx, cy = np.mean(ring, axis=0); near_ = [s.seg[k] for k in sorted(s.lt.query(shapely.Polygon(ring).buffer(45)))]
        for _ in range(2):
            for v in out:
                for (ax, ay), (bx, by), w, half in near_:
                    dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy or 1; f = min(1, max(0, ((v[0] - ax) * dx + (v[1] - ay) * dy) / l2)); px, py = ax + dx * f, ay + dy * f; d = math.hypot(v[0] - px, v[1] - py)
                    if d < half:
                        ln = math.sqrt(l2); nx, ny = -dy / ln, dx / ln; sd = 1 if (cx - ax) * nx + (cy - ay) * ny >= 0 else -1
                        if 0 < f < 1 or d < 1e-3: v[0], v[1] = px + nx * sd * half, py + ny * sd * half
                        else: v[0], v[1] = px + (v[0] - px) / d * half, py + (v[1] - py) / d * half
        g = shapely.Point(np.mean(out, axis=0)); i = s.lt.query(g, predicate='dwithin', distance=20)
        return None if any(s.line[k].distance(g) < s.seg[k][2] / 2 for k in i) else out


def pieces(g, keep):
    """clean pieces without holes; a courtyard is roofed over, as everywhere in the city model, unless one of keep (drawn buildings, roads) is in it"""
    out = []
    for p in P.polys(g.buffer(-.6, join_style='mitre').buffer(.6, join_style='mitre').intersection(g)):
        bad = [h for h in map(shapely.Polygon, p.interiors) if keep.intersection(h).area > 4]
        if not bad: out.append(shapely.Polygon(p.exterior)); continue
        x0, y0, x1, y1 = p.bounds; out += [shapely.Polygon(q.exterior) for q in P.polys(p.difference(shapely.union_all([shapely.box(h.centroid.x - .05, y0, h.centroid.x + .05, y1) for h in bad])))]
    return [p for p in out if p.area >= 15]


def ring_of(g, whole):
    """-> corners: whole metres for taipei.json, decimetres for extra_buildings.json"""
    if whole: b = ENTRY(1, list(g.exterior.coords)[:-1]); return b and P.rings(b)
    for eps in (.3, 0):
        q = shapely.set_precision(g.simplify(eps), .1)
        q = max(P.polys(q), key=lambda r: r.area, default=None)
        if q is not None and q.is_valid and q.area > 10: return [(round(x, 1), round(y, 1)) for x, y in shapely.geometry.polygon.orient(q).exterior.coords[:-1]]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); [ap.add_argument(k) for k in ('dtm', 'dsm', 'pbf')]
    ap.add_argument('--built', action='store_true', help='leave out only institutions that data/civic/index.json lists as built'); ap.add_argument('--dry', action='store_true'); ap.add_argument('--report'); a = ap.parse_args(); t0 = time.time()
    T = J('data/taipei.json'); EX = J('data/street_facts/extra_buildings.json'); O = J('data/taipei_osm.json'); FP = J('models/taipei/footprints.json')['tiles']; stat = Counter(); left = []
    C = [J(f'data/corridors/{f}') for f in sorted(os.listdir('data/corridors'))]; area = [shapely.Polygon(c['area']) for c in C]; rep = {i for c in C for i in c['replaces']}; gd = Ground(O); lm = STRtree([poly(dm(l['p'])) for l in O['landmarks'] if len(l['p']) > 5])
    ctile = {(int(m[0] // TS), int(m[1] // TS)) for c in C for b in c['buildings'] for m in [np.mean(b['ring'], axis=0)]}
    # ---- what is drawn; what earlier runs added and no tile has yet; landmarks (they have no height here: they only keep others out)
    D = [(b[0] / 10, poly(dm(b[1:]))) for t in FP.values() for b in t['b']]; at = 0
    for n, label in T['bsrc']:
        if label.startswith('old part'): D += [(b[0] / 10, poly(P.rings(b))) for b in T['buildings'][at:at + n]]
        at += n
    D += [(b['h'], poly(b['ring'])) for b in EX['buildings'] if not b['id'].startswith('ov:')]; D += [(3., poly(dm(l['p']))) for l in O['landmarks'] if len(l['p']) > 5]; D = [d for d in D if d[1].area > 0]
    # ---- institutions with a model or a kit, and places somebody looked at and found empty
    L = J('tools/fill_left_out.json')['places']; built, own = set(), []
    if a.built:
        import build_civic as BC
        from civic.claims import outlines
        ok = {q['slug'] for q in J('data/civic/index.json')['items'].values() if q['status'] == 'ready'}
        for r, _ in BC.records(ok): built |= {r['id'], *(i.split('#')[0] for i in (r.get('outline') or {}).get('osm') or [])}; own += [(poly(q).buffer(.8), dict(name=r['name'], package='built')) for q, _ in outlines({**r, 'claims': None})]
    L = [p for p in L if not a.built or built & set(p['osm'])]
    ids = {i: p for p in L for i in p['osm']}; shut = [(poly(o['ring']).buffer(.8), ids[o['id'].split('#')[0]]) for o in outline(a.pbf, list(ids)) if 'ring' in o] + own; st = STRtree([g for g, _ in shut])
    fix = J('data/street_facts/buildings.json')['buildings']; gone = [poly(b['ring']) for c in C for b in c['buildings'] if fix.get(b['id'], {}).get('gone')]
    gone += [poly(P.rings(T['buildings'][i])) for c in C if '未使用' not in c['sources'] for i in c['replaces']]  # a corridor whose aerial photo was looked at building by building: what it dropped is not there
    gt = STRtree(gone); dtm, dsm = P.points(a.dtm), P.points(a.dsm); N = P.Dsm(dtm, dsm); G = np.array([g for _, g in D], object); tr = STRtree(G)
    def drawn(g, X=None, t=None): i = (t or tr).query(g); return shapely.union_all(shapely.intersection((G if X is None else X)[i], g)) if len(i) else shapely.Polygon()
    def why(g, i, h=None):
        """a reason to leave an outline out, or None"""
        u = drawn(g); c = u.area / g.area
        if c >= .6: return 'drawn already'
        if c >= SLIVER[0] or u.buffer(-1).area >= SLIVER[1]: return 'drawn in part'
        for k in st.query(g):
            if shut[k][0].intersection(g).area > (.3 if shut[k][1]['package'] == 'built' else .5) * g.area and (not a.built or g.area < 100 or shut[k][1]['package'] == 'built'): left.append(dict(id=i, m2=round(g.area), at=[round(g.centroid.x), round(g.centroid.y)], place=shut[k][1]['name'], package=shut[k][1]['package'])); return 'left to an institution model or kit'
        if any(gone[k].intersection(g).area > .5 * g.area for k in gt.query(g)): return 'looked at before: not there'
        if gd.under(g) > .3: return 'under a road deck'
        if g.difference(gd.roads(g)).area < .6 * g.area: return 'on a carriageway'
    R = []  # [source, id, height, outline, tags]
    # ---- 1. swallowed by a corridor's area
    B, parts, wood = P.load_osm(a.pbf); ob = np.array([g for *_, g in B], object); ot = STRtree(ob)
    for i, b in enumerate(T['buildings'][:P.N_OLD]):
        r = P.rings(b); g = poly(r)
        if i in rep or not any(q.contains(shapely.Point(np.mean(r, axis=0))) for q in area) or g.area < 15: continue
        w = why(g, f'tpe3d:{i}'); n = N.ids(g)
        if not w and len(n) and np.median(N.h(n)) < 2.5 and drawn(g, ob, ot).area < .3 * g.area: w = 'gone before the DSM was flown, and not in OSM'
        if not w and g.area < 40 and b[0] < 25: w = 'low and under 40 m2'
        stat['corridor hole: ' + (w or 'added')] += 1
        if not w:
            k = max(ot.query(g), key=lambda k: ob[k].intersection(g).area, default=None); R.append(('tpe3d', f'tpe3d:{i}', b[0] / 10, g, B[k][1] if k is not None and ob[k].intersection(g).area > .5 * g.area else {}))
    D += [(h, g) for _, _, h, g, _ in R]; G = np.array([g for _, g in D], object); tr = STRtree(G)
    # ---- 2. OSM outlines, through the rules of the enlarged part: it is given only those that pass here, and what is drawn in place of the city model
    cand = []
    for w, t, g in B:
        if g.area < 15 or not OLD.contains(g.centroid): continue
        x = 'building site' if t['building'] == 'construction' or 'construction' in t else 'roof, station on a viaduct, below ground' if t['building'] in P.NOT_SOLID | {'roof'} or t.get('location') in ('underground', 'indoor') or (P.num(t.get('layer')) or 0) < 0 else why(g, w)
        stat['OSM: ' + (x or 'to do')] += 1
        if x == 'drawn in part': left.append(dict(id=w, m2=round(g.area), at=[round(g.centroid.x), round(g.centroid.y)], drawn=round(drawn(g).area / g.area, 2)))
        if not x: cand.append((w, t, g))
    P.load_tpe3d = lambda src: [(h, g, None) for h, g in D]; P.load_osm = lambda pbf: (cand, parts, wood); P.NEW = OLD; P.FIX, P.TERRACES = {}, set(); P.entry = lambda h, r: (h, shapely.Polygon(r).buffer(0))
    *_, out, _, _, st2 = P.buildings(dtm, dsm, None, None, None, None); tags = {w: t for w, t, _ in cand}; tags.update({w: next((t2 for _, t2, g2 in cand if g2.contains(g.representative_point())), t) for w, t, g in parts if OLD.contains(g.centroid)})
    R += [(s, f'osm:{w}', guess(h, g, tags[w]) if s == 'guess' else h, g, tags[w]) for s, w, (h, g) in out]
    # ---- cut to what is free, corners as the tiles will have them, sorted into the two files
    tp, ex, used = {s: [] for s in HOW}, [], Counter(); err = Counter()
    for s, i, h, g, t in R:
        keep = shapely.union_all([gd.roads(g), drawn(g).buffer(.05)] if s != 'tpe3d' else [gd.roads(g)]); done = 0
        kind = t.get('building'); am = t.get('amenity') or t.get('office') or ''; use = 'religious' if kind in SACRED or am == 'place_of_worship' else 'institutional' if kind in PUBLIC or am in PUBLIC or t.get('leisure') in PUBLIC or any(shut[k][0].intersection(g).area > .5 * g.area for k in st.query(g)) else None  # in the grounds of an institution: no shops
        for p in pieces(g.difference(keep), keep):
            m = shapely.Point(np.mean(list(p.exterior.coords)[:-1], axis=0)); extra = use or s == 'tpe3d' or any(q.buffer(3).contains(m) for q in area) or (int(m.x // TS), int(m.y // TS)) in ctile
            r = ring_of(p, not extra); q = r and gd.cleared(P.rings([0] + [v for c in r for v in c])); v = q and shapely.Polygon(q)
            if not v or not v.is_valid or not .6 < v.area / p.area < 1.5 or v.intersection(gd.roads(v)).buffer(-.5).area > 1: err['a corner or an edge would stay in the road'] += 1; continue
            m = np.mean(r, axis=0)
            if lm.query(shapely.Point(m), predicate='within').size: err['the mean of its corners lies in a landmark: build_tile.py would skip it'] += 1; left.append(dict(id=i, m2=round(p.area), at=[round(v) for v in m], landmark=True)); continue
            if any(abs(v / TS - round(v / TS)) < 1e-6 for v in m): extra = True; r = [(round(x + .1, 1), round(y + .1, 1)) for x, y in r]  # on the line between two tiles it would be drawn by both
            done += 1
            if not extra: tp[s].append([int(round(h * 10))] + [int(c) for q in r for c in q]); continue
            used[i] += 1; roof, mark = ('pitched_tile', 'temple') if use == 'religious' and temple(t) and h <= 10 and p.area > .75 * p.minimum_rotated_rectangle.area else ('flat_concrete' if any(q.contains(shapely.Point(m)) for q in area) else 'flat_green', None)
            ex.append({'id': i + (f'#{used[i]}' if used[i] > 1 else ''), 'src': HOW[s][1], 'how': HOW[s][0], 'h': round(h, 1), 'floors': int(P.num(t.get('building:levels')) or 0) or max(1, round((h - 2) / 3.2)), 'roof': roof, 'arcade': 0,
                       'use': use or ('office' if kind == 'office' else 'residential' if kind in ('house', 'dormitory', 'garage', 'shed', 'hut', 'warehouse', 'industrial') else 'storefront'), 'landmark': mark, 'ring': [list(c) for c in r]})
        stat[f'{"built" if done else "nothing left after clearance"}: {s}'] += 1
    n0 = len(T['buildings'])
    for s, L_ in tp.items():
        if L_: T['buildings'] += L_; T['bsrc'].append([len(L_), 'old part: ' + HOW[s][1]])
    EX['buildings'] += ex
    if 'fill_old_part' not in EX['note']: EX['note'] += ' Ids tpe3d: and osm:, added by tools/fill_old_part.py: outlines and heights as "src" says; "how": measured, stated or an estimate; use and roof from the OSM tags (roofs are an estimate).'
    print('\n'.join(f'{v:6d}  {k}' for k, v in sorted(stat.items()))); print(dict(err)); print('taipei.json', n0, '->', len(T['buildings']), {k: len(v) for k, v in tp.items() if v}); print('extra_buildings.json +', len(ex), Counter(e['src'] for e in ex), Counter(e['use'] for e in ex))
    if a.report: json.dump(dict(stat=stat, rules=st2, left=left, added=[dict(id=i, s=s, h=round(h, 1), m2=round(g.area), at=[round(g.centroid.x), round(g.centroid.y)]) for s, i, h, g, _ in R]), open(a.report, 'w'), ensure_ascii=False)
    if a.dry: return
    json.dump(T, open('data/taipei.json', 'w'), ensure_ascii=False, separators=(',', ':')); json.dump(EX, open('data/street_facts/extra_buildings.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('wrote', [os.path.getsize(f) // 1024 for f in ('data/taipei.json', 'data/street_facts/extra_buildings.json')], 'KB', round(time.time() - t0), 's')


if __name__ == '__main__': main()
