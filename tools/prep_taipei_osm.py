"""Pack OpenStreetMap detail for the Taipei street circuit into data/taipei_osm.json.

Input: a directory of OSM XML files covering the map, the rectangle of tools/area.py (TWD97 E 299000-308100 / N 2765000-2772000).
Output coordinates are decimetres east / north of TWD97 E 299000 / N 2766400, the same frame as data/taipei.json;
those south of N 2766400 are negative ("y0", metres: the south edge).

Recommended source, the daily Geofabrik extract of Taiwan (ODbL), cut to the map with osmium-tool:
  curl -LO https://download.geofabrik.de/asia/taiwan-latest.osm.pbf
  osmium extract -b 121.48346,24.99096,121.57784,25.05729 -s smart -o area.osm.pbf taiwan-latest.osm.pbf
  mkdir xml && osmium cat area.osm.pbf -o xml/area.osm
  python3 tools/prep_taipei_osm.py xml [tree dir [--fresh-trees]]
  (environment: IDS=file writes the OSM way of every record; WIDTHS=csv gives the lanes of tools/yonghe_outline.json the widths of data.gov.tw/dataset/126164, see alleys_of)
(the file of 2026-12-30 comes from Geofabrik's extract of 2026-12-29; the cut was made with pyosmium: every way with a node in the box, whole)
(2026-12-31: the same extract, cut 1.4 km further south)
Overlapping tiles from api.openstreetmap.org/api/0.6/map also work.

Tree dir (optional): Taipei City's street and park tree inventory, 政府資料開放授權條款第1版 (data.gov.tw/dataset/128274):
  curl -O https://tppkl.blob.core.windows.net/blobfs/TaipeiTree.csv
  curl -O https://tppkl.blob.core.windows.net/blobfs/TaipeiParkTree.csv
With it, trees come from the inventory (species, height); OSM only fills wooded areas the inventory doesn't cover.
Each tree: [x dm, y dm, park 0/1, kind (0 broadleaf, 1 banyan, 2 golden rain tree, 3 palm, 4 tall narrow), height dm].

Trees stay where they are: inside the rectangle that the data/taipei_osm.json already there covers ("size"; without it, the map
before it was enlarged) its trees are kept as they stand, because data/street_facts/canopy.json refers to them by position and
the scattered ones would all jump (the 40 m of margin around it count as inside); --fresh-trees draws everything again. So the trees of the old rectangle are the
inventory as downloaded in 2026-10, those of the rest as downloaded on 2026-12-30. The inventory ends at the city border: 永和, 中和 and 新店 have
trees of OpenStreetMap only (New Taipei publishes how many trees of a kind a street has, not where they stand).
Roads, bridges, signals, crossings, greens and landmarks are always built from the extract, in the order of the OSM ids (the pieces
split off by the overrides last): data/parking.json refers to roads by index and has to be rebuilt after this script.
IDS=<file> in the environment also writes the way ids of the roads and bridges and which roads have no lanes tag, for
checks and for tools/way_widths.py, which measures the widths of the enlarged part for data/taipei_overrides.json.

Last step: data/taipei_overrides.json (official road widths, the 南海路 centreline) is applied by tools/taipei_overrides.py.
"""
import base64, glob, json, math, os, random, sys, xml.etree.ElementTree as ET
from pyproj import Transformer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from area import E0 as X0, N0, SX, SY, Y0, OLD_SX, OLD_SY  # Y0: the south edge

PAD = 40
FRESH = '--fresh-trees' in sys.argv
if FRESH: sys.argv.remove('--fresh-trees')
TM = Transformer.from_crs("EPSG:4326", "EPSG:3826", always_xy=True)
CLS = {'trunk': 0, 'primary': 1, 'secondary': 2, 'tertiary': 3, 'residential': 4, 'unclassified': 4, 'living_street': 4,
       'trunk_link': 5, 'primary_link': 5, 'secondary_link': 5, 'tertiary_link': 5}
LANES = {0: (6, 3), 1: (4, 3), 2: (4, 2), 3: (2, 2), 4: (2, 1), 5: (2, 1)}  # default lanes (two-way, one-way) when untagged
LANE_W, CURB_W = 3.2, 1.5  # Taipei arterial lanes ~3.0-3.5 m; outside lane has a scooter/slow strip
WATER = 0.35  # the river's level in the game (game.js)
GREEN = {'park', 'garden', 'grass', 'forest', 'wood', 'pitch', 'playground', 'recreation_ground', 'village_green', 'meadow', 'scrub', 'golf_course'}
WOODED = {'forest', 'wood', 'park'}

nodes, ways, rels = {}, {}, {}
for fn in sorted(glob.glob(sys.argv[1] + '/*.osm')):
    for ev, el in ET.iterparse(fn, events=('end',)):
        if el.tag == 'node':
            tg = {t.get('k'): t.get('v') for t in el.findall('tag')}
            nodes[el.get('id')] = (float(el.get('lon')), float(el.get('lat')), tg or None); el.clear()
        elif el.tag == 'way':
            ways[el.get('id')] = ([n.get('ref') for n in el.findall('nd')], {t.get('k'): t.get('v') for t in el.findall('tag')}); el.clear()
        elif el.tag == 'relation':
            rels[el.get('id')] = ([(m.get('type'), m.get('ref'), m.get('role')) for m in el.findall('member')], {t.get('k'): t.get('v') for t in el.findall('tag')}); el.clear()  # by id: overlapping tiles repeat relations
print('osm', len(nodes), 'nodes', len(ways), 'ways', len(rels), 'relations')

proj = {}
def xy(nid):
    if nid not in proj:
        lo, la, _ = nodes[nid]; e, n = TM.transform(lo, la); proj[nid] = (e - X0, n - N0)
    return proj[nid]
inside = lambda p: -PAD <= p[0] <= SX + PAD and Y0 - PAD <= p[1] <= SY + PAD
dm = lambda v: int(round(v * 10))
def flat(pts): return [dm(v) for p in pts for v in p]
def num(v, d=None):
    try: return float(str(v).split(';')[0].replace('m', '').strip())
    except (TypeError, ValueError): return d

# --- roads: class, name, one-way, lanes and carriageway width
roads, road_ids, bridge_ids, no_lanes = [], [], [], []
road_names_at = {}
for wid, (nds, t) in ways.items():
    c = CLS.get(t.get('highway'))
    if c is None or t.get('area') == 'yes' or t.get('tunnel') in ('yes', 'building_passage') or t.get('access') in ('no', 'private'): continue
    pts = [xy(n) for n in nds if n in nodes]
    if len(pts) < 2 or not any(inside(p) for p in pts): continue
    one = 1 if t.get('oneway') in ('yes', '1', 'true') or t.get('junction') == 'roundabout' else -1 if t.get('oneway') == '-1' else 0
    if one == -1: pts = pts[::-1]; one = 1
    ln = int(num(t.get('lanes'), 0) or 0) or LANES[c][1 if one else 0]
    if one and ln == 1 and c <= 2 and sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) > 300:
        ln = LANES[c][1]  # a long single-lane primary/secondary mainline is a tagging gap (e.g. 艋舺大道 eastbound), not a real lane count
    w = num(t.get('width')) or ln * LANE_W + (CURB_W if one else 2 * CURB_W) * (1 if c <= 3 else 0)
    w = max(4.0, min(w, 40.0))
    lay = int(num(t.get('layer'), 0) or 0) if t.get('bridge') else 0
    roads.append([c, t.get('name', ''), one, ln, dm(w), lay] + flat(pts)); road_ids.append(wid)
    if not num(t.get('lanes'), 0): no_lanes.append(len(roads) - 1)
    for n in nds:
        if t.get('name'): road_names_at.setdefault(n, set()).add(t['name'])
# a short one-lane piece in the middle of a wider one-way street (where OSM splits it at a junction, e.g. 新生南路 at 信義路 since
# 2026-12-25) would be too narrow for the game's street network and cut the street: it gets the lanes of its narrower neighbour (a guess)
def ways_at(k): d = {}; [d.setdefault(tuple(r[6:8] if k == 0 else r[-2:]), []).append(r) for r in roads if r[2] and r[3] > 1 and r[5] == 0 and r[0] <= 3]; return d
start, end, stubs = ways_at(0), ways_at(-1), []
for r in roads:
    if not (1 <= r[0] <= 3 and r[2] and r[3] == 1 and r[5] == 0 and sum(math.dist(r[i:i + 2], r[i + 2:i + 4]) for i in range(6, len(r) - 2, 2)) <= 400): continue
    a, b = [q for q in end.get(tuple(r[6:8]), ()) if q[1] == r[1]], [q for q in start.get(tuple(r[-2:]), ()) if q[1][:3] == r[1][:3]]
    if a and b: stubs.append((r, min((q[3], q[4]) for q in a + b)))
for r, (n, w) in stubs: r[3], r[4] = n, max(r[4], w)
print('roads', len(roads), 'one-lane pieces widened', [(r[1], r[4]) for r, _ in stubs])

# --- elevated roads and bridges (drawn by the Blender tiles): class, layer, width, whether each end meets a surface street
BRIDGE_CLS = dict(CLS, motorway=0, motorway_link=5)
ground_nodes = set()
for wid, (nds, t) in ways.items():
    if t.get('highway') in BRIDGE_CLS and not t.get('bridge') and t.get('layer', '0') in ('0', None) and t.get('tunnel') is None: ground_nodes.update(nds)
bridges = []
for wid, (nds, t) in ways.items():
    c = BRIDGE_CLS.get(t.get('highway'))
    if c is None or not t.get('bridge') or t.get('bridge') == 'no': continue
    pts = [xy(n) for n in nds if n in nodes]
    if len(pts) < 2 or not any(inside(p) for p in pts): continue
    one = t.get('oneway') in ('yes', '1') or c in (0, 5)
    ln = int(num(t.get('lanes'), 0) or 0) or LANES[min(c, 5)][1 if one else 0]
    w = num(t.get('width')) or ln * LANE_W + 1.0
    lay = max(1, int(num(t.get('layer'), 1) or 1))
    bridges.append([c, lay, dm(w), 1 if nds[0] in ground_nodes else 0, 1 if nds[-1] in ground_nodes else 0, t.get('name', '')] + flat(pts)); bridge_ids.append(wid)
print('bridges', len(bridges))

# --- traffic lights (with the names of the streets that meet there) and crossings
signals, crossings = [], []
for nid, (lo, la, t) in nodes.items():
    if not t: continue
    hw = t.get('highway')
    if hw == 'traffic_signals' or hw == 'crossing':
        p = xy(nid)
        if not inside(p): continue
        if hw == 'traffic_signals': signals.append([dm(p[0]), dm(p[1]), '／'.join(sorted(road_names_at.get(nid, ())))])
        else: crossings.append([dm(p[0]), dm(p[1])])
for wid, (nds, t) in ways.items():  # crossings mapped as short footway ways across the road
    if t.get('footway') == 'crossing' and len(nds) >= 2 and all(n in nodes for n in (nds[0], nds[-1])):
        a, b = xy(nds[0]), xy(nds[-1])
        if inside(a): crossings.append([dm((a[0] + b[0]) / 2), dm((a[1] + b[1]) / 2)])
print('signals', len(signals), 'crossings', len(crossings))

# --- green areas and trees
def ring_of(nds): return [xy(n) for n in nds if n in nodes]
def area(r): return abs(sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))) / 2
def pip(x, y, r):
    c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i - 1], r[i]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c
green, trees = [], []
rnd = random.Random(7)
in_old = lambda p: -PAD <= p[0] <= OLD_SX + PAD and -PAD <= p[1] <= OLD_SY + PAD  # the map before it was enlarged
# The game drapes a green area from the heights of its corners alone, so on a hillside a large one hangs in the air (19 m at
# the worst, 2026-12). In the enlarged part, areas that would be off by more than a metre are cut along the
# rows and columns of the height grid's cell centres until they are not, and woods on such ground give trees only.
Z = None
if os.path.exists('data/taipei.json'):
    T = json.load(open('data/taipei.json')); NX, NY, DD, TY = T['nx'], T['ny'], T['d'], T.get('y0', 0)
    if NX * DD >= SX and TY <= Y0 and TY + NY * DD >= SY:
        zb = base64.b64decode(T['z']); Z = [int.from_bytes(zb[2 * k:2 * k + 2], 'little', signed='zo' not in T) / 100 + T.get('zo', 0) for k in range(NX * NY)]
if Z is None: print('data/taipei.json does not cover the map: greens on slopes are NOT cut')
def dem(x, y):
    fi, fj = min(max(x / DD - 0.5, 0), NX - 1.001), min(max((y - TY) / DD - 0.5, 0), NY - 1.001); i, j = int(fi), int(fj); a, b = fi - i, fj - j; o = j * NX + i
    return Z[o] * (1 - a) * (1 - b) + Z[o + 1] * a * (1 - b) + Z[o + NX] * (1 - a) * b + Z[o + NX + 1] * a * b
def drape(r):  # largest gap between the ground and the flat triangles over the ring
    import shapely; worst = 0
    p = shapely.Polygon(r).buffer(0)
    for q in getattr(p, 'geoms', [p]):
        for t in shapely.constrained_delaunay_triangles(q).geoms:
            (ax, ay), (bx, by), (cx, cy) = t.exterior.coords[:3]; m = max(1, int(math.sqrt(t.area) / 12)); ha, hb, hc = dem(ax, ay), dem(bx, by), dem(cx, cy)
            for i in range(m + 1):
                for j in range(m + 1 - i):
                    u, v = i / m, j / m; w = 1 - u - v; worst = max(worst, abs(ha * u + hb * v + hc * w - dem(ax * u + bx * v + cx * w, ay * u + by * v + cy * w)))
            worst = max(worst, abs((ha + hb + hc) / 3 - dem((ax + bx + cx) / 3, (ay + by + cy) / 3)))
    return worst
def cut_cells(r):  # halve the area along the grid lines until every piece lies on its ground
    import shapely; todo, out = [shapely.Polygon(r).buffer(0).intersection(shapely.box(-PAD, Y0 - PAD, SX + PAD, SY + PAD))], []
    while todo:
        for g in shapely.get_parts(todo.pop()):
            if g.geom_type != 'Polygon' or g.area < 4: continue
            x0, y0, x1, y1 = g.bounds; a = 0 if x1 - x0 > y1 - y0 else 1; m = (round(((x0 + x1, y0 + y1)[a] / 2) / DD - 0.5) + 0.5) * DD
            if drape(list(g.exterior.coords)) <= 1 and not g.interiors or max(x1 - x0, y1 - y0) <= DD or not (x0, y0)[a] < m < (x1, y1)[a]: out.append(list(g.exterior.coords)[:-1]); continue
            todo += [g.intersection(shapely.box(*((-1e5, -1e5, m, 1e5) if a == 0 else (-1e5, -1e5, 1e5, m)))), g.intersection(shapely.box(*((m, -1e5, 1e5, 1e5) if a == 0 else (-1e5, m, 1e5, 1e5))))]
    return out
near_road = set()  # 20 m cells within some 40 m of a street
for r in roads:
    for i in range(6, len(r) - 3, 2):
        m = max(1, int(math.hypot(r[i + 2] - r[i], r[i + 3] - r[i + 1]) / 200))
        for k in range(m + 1):
            cx, cy = int((r[i] + (r[i + 2] - r[i]) * k / m) // 200), int((r[i + 1] + (r[i + 3] - r[i + 1]) * k / m) // 200)
            near_road.update((cx + a, cy + b) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2))
stat = {'woods': 0, 'wood trees': 0, 'cut': 0, 'pieces': 0, 'joined': 0, 'joined left out': 0}
def add_wood(r, holes=()):
    """Hill woods of the enlarged part: one tree in 90 m2 beside the streets, a tenth of that farther off (a guess; a real wood would take tens of thousands)."""
    stat['woods'] += 1; own = random.Random(dm(r[0][0]) * 100003 + dm(r[0][1])); n0 = len(trees)
    x0, x1 = max(-PAD, min(p[0] for p in r)), min(SX + PAD, max(p[0] for p in r)); y0, y1 = max(Y0 - PAD, min(p[1] for p in r)), min(SY + PAD, max(p[1] for p in r))
    if x1 <= x0 or y1 <= y0: return
    for _ in range(int((x1 - x0) * (y1 - y0) / 90)):
        x, y, far = own.uniform(x0, x1), own.uniform(y0, y1), own.random() > 0.1
        if far and (int(x // 20), int(y // 20)) not in near_road: continue
        if pip(x, y, r) and not any(pip(x, y, h) for h in holes): trees.append([dm(x), dm(y), 1])
    stat['wood trees'] += len(trees) - n0
def add_green(r, kind, holes=(), new=False):
    if len(r) < 4 or area(r) < 150 or not any(inside(p) for p in r): return
    if Z and (new or not any(in_old(p) for p in r)) and drape(r) > 1:
        if kind in ('forest', 'wood'): return add_wood(r, holes)
        cells = cut_cells(r); stat['cut'] += 1; stat['pieces'] += len(cells); green.extend([kind] + flat(c) for c in cells)
    elif kind in ('forest', 'wood') and area(r) > 3e5: return add_wood(r, holes)
    else: green.append([kind] + flat(r))
    if kind in WOODED:  # scatter trees: forests dense, parks lighter (lawns and plazas stay open)
        dens = 1 / 45 if kind in ('forest', 'wood') else 1 / 420  # parks keep their lawns and plazas open
        x0, x1 = min(p[0] for p in r), max(p[0] for p in r); y0, y1 = min(p[1] for p in r), max(p[1] for p in r)
        for _ in range(min(4000, int(area(r) * dens))):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            if pip(x, y, r) and inside((x, y)): trees.append([dm(x), dm(y), 1])
for wid, (nds, t) in ways.items():
    kind = t.get('leisure') if t.get('leisure') in GREEN else t.get('landuse') if t.get('landuse') in GREEN else t.get('natural') if t.get('natural') in GREEN else None
    if kind and nds and nds[0] == nds[-1]: add_green(ring_of(nds), kind)
for members, t in rels.values():
    kind = t.get('leisure') if t.get('leisure') in GREEN else t.get('landuse') if t.get('landuse') in GREEN else None
    if kind and t.get('type') == 'multipolygon':
        for typ, ref, role in members:
            if typ == 'way' and role == 'outer' and ref in ways and ways[ref][0][0] == ways[ref][0][-1]: add_green(ring_of(ways[ref][0]), kind)
def joined(members, role):  # rings of a multipolygon whose outline is split over several ways
    segs = [list(ways[ref][0]) for typ, ref, ro in members if typ == 'way' and ro == role and ref in ways and ways[ref][0][0] != ways[ref][0][-1]]; out = []
    while segs:
        a = segs.pop()
        while a[0] != a[-1]:
            k = next((k for k, b in enumerate(segs) if a[-1] in (b[0], b[-1])), None)
            if k is None: break
            b = segs.pop(k); a += (b if b[0] == a[-1] else b[::-1])[1:]
        if a[0] == a[-1]: out.append(ring_of(a))
    return out
for members, t in rels.values():
    kind = next((t[k] for k in ('leisure', 'landuse', 'natural') if t.get(k) in GREEN), None)
    if not kind or t.get('type') != 'multipolygon': continue
    outer = joined(members, 'outer')
    if t.get('natural') == kind: outer += [ring_of(ways[ref][0]) for typ, ref, ro in members if typ == 'way' and ro == 'outer' and ref in ways and ways[ref][0][0] == ways[ref][0][-1]]
    holes = joined(members, 'inner') + [ring_of(ways[ref][0]) for typ, ref, ro in members if typ == 'way' and ro == 'inner' and ref in ways and ways[ref][0][0] == ways[ref][0][-1]]
    for r in outer:
        # only in the enlarged part: the old rectangle never had these (台北植物園 and 傅園 among them) and keeps its picture
        if in_old((sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))): stat['joined left out'] += 1; continue
        stat['joined'] += 1; add_green(r, kind, holes, True)
print('greens', stat)
for nid, (lo, la, t) in nodes.items():
    if t and t.get('natural') == 'tree':
        p = xy(nid)
        if inside(p): trees.append([dm(p[0]), dm(p[1]), 0])
for wid, (nds, t) in ways.items():
    if t.get('natural') == 'tree_row':
        pts = ring_of(nds)
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]; L = math.hypot(bx - ax, by - ay)
            for s in range(int(L // 7) + 1):
                f = s * 7 / max(L, 1e-6); p = (ax + (bx - ax) * f, ay + (by - ay) * f)
                if inside(p): trees.append([dm(p[0]), dm(p[1]), 0])
# --- Taipei City tree inventory replaces the OSM trees where available
def kind_of(sp):
    if '欒' in sp: return 2
    if '榕' in sp: return 1
    if any(w in sp for w in ('椰', '棕', '海棗', '蒲葵', '檳榔')): return 3
    if any(w in sp for w in ('楓香', '黑板', '欖仁', '白千層', '松', '杉', '落羽', '肯氏', '柏')): return 4
    return 0
if len(sys.argv) > 2:
    import csv
    city = []
    for fn, park in (('TaipeiTree.csv', 0), ('TaipeiParkTree.csv', 1)):
        for r in csv.DictReader(open(f'{sys.argv[2]}/{fn}', encoding='utf-8', errors='replace')):
            try: x, y = float(r['TWD97X']) - X0, float(r['TWD97Y']) - N0
            except (TypeError, ValueError): continue
            if not inside((x, y)): continue
            h = num(r.get('TreeHeight'), 0) or 0
            h = min(max(h, 3.0), 28.0) if h else 9.0
            city.append([dm(x), dm(y), park, kind_of(r.get('TreeType') or ''), dm(h)])
    cell = {}
    for t in city: cell.setdefault((t[0] // 120, t[1] // 120), []).append(t)
    def near_city(t):
        cx, cy = t[0] // 120, t[1] // 120
        return any(abs(u[0] - t[0]) < 120 and abs(u[1] - t[1]) < 120 for a in (-1, 0, 1) for b in (-1, 0, 1) for u in cell.get((cx + a, cy + b), ()))
    wood = [t + [0, 90] for t in trees if t[2] == 1 and not near_city(t)]  # OSM forest/park scatter where the inventory has nothing within 12 m
    print('city trees', len(city), '| OSM fill', len(wood), '| replaced OSM trees', len(trees))
    trees = city + wood
else:
    trees = [t + [0, 90] for t in trees]
if not FRESH and os.path.exists('data/taipei_osm.json'):
    prev = json.load(open('data/taipei_osm.json')); (px, py), pz = prev.get('size', [OLD_SX, OLD_SY]), prev.get('y0', 0); kept = prev['trees']; there = {(t[0], t[1]) for t in kept}
    trees = kept + [t for t in trees if not (t[0] <= dm(px + PAD) and dm(pz - PAD) <= t[1] <= dm(py + PAD) or (t[0], t[1]) in there or there.add((t[0], t[1])))]  # the inventory has some trees twice
    print('trees kept from the file before', len(kept), 'new', len(trees) - len(kept))
    if Z:  # rows of the inventory that stand in the river
        wet = lambda t: Z[min(NY - 1, max(0, (t[1] - 10 * TY) // (10 * DD))) * NX + min(NX - 1, max(0, t[0] // (10 * DD)))] < WATER
        n = len(trees); trees = kept + [t for t in trees[len(kept):] if not wet(t)]; print('new trees under water left out', n - len(trees))
print('green', len(green), 'trees', len(trees))

# --- landmarks: OSM 3D building parts inside historic / heritage / museum buildings, and city gates
# roofs OSM leaves untagged on the Liberty Square buildings: (shape, colour, roof height m) for the top parts
STYLE = {'國家戲劇院': ('hipped', '#d6a237', 11), '國家音樂廳': ('hipped', '#d6a237', 11), '自由廣場門': ('hipped', 'blue', 4),
         '大忠門': ('hipped', 'blue', 3.5), '大孝門': ('hipped', 'blue', 3.5)}
outlines = []
for wid, (nds, t) in ways.items():
    if 'building' in t and (t.get('historic') or t.get('heritage') or t.get('tourism') in ('museum', 'attraction') or t.get('name') in STYLE) and nds and nds[0] == nds[-1]:
        r = ring_of(nds)
        if len(r) >= 4 and any(inside(p) for p in r) and area(r) > 60: outlines.append((wid, r, t))
parts = []
def h_of(t, lv=3.4):
    return num(t.get('height')) or (num(t.get('building:levels'), 0) or 0) * lv or None
for wid, r, t in outlines:
    x0, x1 = min(p[0] for p in r) - 1, max(p[0] for p in r) + 1; y0, y1 = min(p[1] for p in r) - 1, max(p[1] for p in r) + 1
    mine = []
    for pid, (pn, pt) in ways.items():
        if 'building:part' not in pt or not pn or pn[0] != pn[-1]: continue
        pr = ring_of(pn)
        if len(pr) < 4: continue
        cx, cy = sum(p[0] for p in pr) / len(pr), sum(p[1] for p in pr) / len(pr)
        if x0 <= cx <= x1 and y0 <= cy <= y1 and pip(cx, cy, r): mine.append((pr, pt))
    kind = 'gate' if t.get('historic') == 'city_gate' else 'part'
    if not mine: mine = [(r, t)]
    st = STYLE.get(t.get('name')); hmax = max((h_of(pt) or h_of(t) or 9) for pr, pt in mine)
    for pr, pt in mine:
        top = h_of(pt) or h_of(t) or 9
        roof = pt.get('roof:shape', 'flat'); rh = num(pt.get('roof:height'), 0) or (top * 0.3 if roof != 'flat' else 0)
        if st and roof == 'flat' and top >= 0.75 * hmax: roof, rh = st[0], st[2]; pt = {**pt, 'roof:colour': pt.get('roof:colour') or st[1]}
        parts.append({'k': kind, 'n': t.get('name', ''), 'h': round(top, 1), 'mh': round(num(pt.get('min_height'), 0) or 0, 1), 'rs': roof, 'rh': round(rh, 1),
                      'rc': pt.get('roof:colour') or t.get('roof:colour') or '', 'bc': pt.get('building:colour') or t.get('building:colour') or '', 'p': flat(pr[:-1])})
print('landmark outlines', len(outlines), 'parts', len(parts), 'styled', sum(1 for p in parts if p['n'] in STYLE and p['rs'] != 'flat'))

# --- 永和's lanes (list "alleys", same record layout as roads): the named public lanes (巷, 弄) of 永和區 that OSM tags highway=service. The game's
# street list leaves service ways out everywhere; in 永和 that is most of the lanes, so they come as a list of their own and "roads" stays as it was.
# Left out: private / no access, driveways, parking aisles, drive-throughs, passages under a building, tunnels, and ways closed to cars.
# Widths: OSM width tag; else 新北市狹小巷道列管清冊 (narrow lanes the fire department lists by name, WIDTHS=<csv>, data.gov.tw/dataset/126164,
# 政府資料開放授權條款第1版); else a GUESS, 巷 and streets 4.5 m, 弄 3.5 m. (The distance between the facades was tried as a measure: against the listed lanes it
# says nothing about the width, r = 0.16.) Lanes = 1 always. "alley_src": one letter per alley, o OSM, l list, g guess.
ALLEY, ALLEY_LONG = {'巷': 4.5, '弄': 3.5}, 80  # guessed widths; the longest detour over unnamed service ways that joins a lane to the network, m
def alleys_of(district):
    import csv, heapq, re, shapely
    poly = shapely.Polygon(json.load(open('tools/yonghe_outline.json'))['ring'])  # the district's border, OSM: its relation is not whole in the cut
    narrow = {}
    if os.environ.get('WIDTHS'):
        for r in csv.DictReader(open(os.environ['WIDTHS'], encoding='utf-8-sig')):
            if r['district'] == district: narrow[r['address'].strip()] = float(r['width'])
    def shut(t): return (t.get('access') in ('private', 'no') or t.get('service') in ('driveway', 'parking_aisle', 'drive-through', 'emergency_access') or t.get('tunnel') in ('yes', 'building_passage') or t.get('covered') in ('yes', 'arcade')
                         or t.get('motor_vehicle') in ('no', 'private') or t.get('motorcar') == 'no' or t.get('area') == 'yes' or t.get('motorcycle') == 'designated' or t.get('bridge') and t.get('motorcycle') == 'yes')
    base = {w for w in road_ids}; street = {n for w, r in zip(road_ids, roads) if r[5] == 0 for n in ways[w][0]}
    full = lambda w: [n for n in ways[w][0] if n in nodes]
    pick, outside = [], 0
    for wid, (nds, t) in ways.items():
        name = re.sub(r'\s*\(.*?\)', '', t.get('name', '')).strip()
        if t.get('highway') != 'service' or not name or re.search('機車|自行車|公務|停車場', name) or shut(t) or len(full(wid)) < 2: continue
        l = shapely.LineString([xy(n) for n in full(wid)]); i = l.intersection(poly).length
        if i > l.length / 2: pick.append((wid, name)); outside += l.length - i
    print('alleys', len(pick), 'metres outside the district', round(outside))
    # beside a street already there: more than half of the lane lies on that street's carriageway
    band = shapely.union_all([shapely.LineString([(r[i] / 10, r[i + 1] / 10) for i in range(6, len(r) - 1, 2)]).buffer(r[4] / 20) for r in roads if r[5] == 0])
    line = {w: shapely.LineString([xy(n) for n in full(w)]) for w, _ in pick}; dbl = [(w, n) for w, n in pick if line[w].intersection(band).length > line[w].length / 2]
    print('on a street already there, left out', [(w, n, round(line[w].length)) for w, n in dbl]); pick = [q for q in pick if q not in dbl]
    # lanes that touch the network only over an unnamed service way: the shortest one joins them
    link = {}
    for wid, (nds, t) in ways.items():
        if t.get('highway') in ('service', 'residential', 'living_street', 'unclassified') and wid not in base and not shut(t):
            f = full(wid)
            for a, b in zip(f, f[1:]): d = math.dist(xy(a), xy(b)); link.setdefault(a, []).append((b, d)); link.setdefault(b, []).append((a, d))
    joints = []
    while True:
        up = {}
        def root(a):
            while up.setdefault(a, a) != a: up[a] = up[up[a]]; a = up[a]
            return a
        for q in [full(w) for w, _ in pick] + joints + [['net', n] for n in street]:
            for b in q[1:]: up[root(b)] = root(q[0])
        loose = {}
        for w, _ in pick: loose.setdefault(root(full(w)[0]), []).append(w)
        loose.pop(root('net'), None); done = False
        for ws in loose.values():
            own = {n for w in ws for n in full(w)}; H = [(0, n, None) for n in own]; heapq.heapify(H); seen = {}; hit = None
            while H:
                d, n, p = heapq.heappop(H)
                if n in seen or d > ALLEY_LONG: continue
                seen[n] = p
                if n not in own and n in up and root(n) != root(next(iter(own))): hit = n; break
                for b, e in link.get(n, ()): heapq.heappush(H, (d + e, b, n))
            if hit:
                path = [hit]
                while seen[path[-1]] is not None: path.append(seen[path[-1]])
                joints.append(path); done = True; break
        if not done: break
    print('joined over unnamed service ways', len(joints), 'metres', round(sum(math.dist(xy(a), xy(b)) for q in joints for a, b in zip(q, q[1:]))), '| not joined', [(len(ws), round(sum(line[w].length for w in ws)), ways[ws[0]][1]['name']) for ws in loose.values()])
    out, src = [], []
    for wid, name in pick:
        nds, t = ways[wid]; pts = [xy(n) for n in full(wid)]; one = 1 if t.get('oneway') in ('yes', '1', 'true') else -1 if t.get('oneway') == '-1' else 0
        if one == -1: pts, one = pts[::-1], 1
        w, k = num(t.get('width')), 'o'
        if not w: w, k = narrow.get(name), 'l'
        if not w: w, k = ALLEY['弄' if name.endswith('弄') else '巷'], 'g'
        out.append([4, name, one, 1, dm(w), 0] + flat(pts)); src.append(k)
    for q in joints: out.append([4, '', 0, 1, dm(ALLEY['弄']), 0] + flat([xy(n) for n in q])); src.append('g')
    return out, ''.join(src), [w for w, _ in pick]
alleys, alley_src, alley_ids = alleys_of('永和區')
L = lambda r: sum(math.dist(r[i:i + 2], r[i + 2:i + 4]) for i in range(6, len(r) - 2, 2)) / 1e4
print('alleys km', round(sum(map(L, alleys)), 1), 'width from', {k: (alley_src.count(k), round(sum(L(r) for r, q in zip(alleys, alley_src) if q == k), 1)) for k in 'olg'})

out = {'source': 'OpenStreetMap', 'credits': '道路、號誌、公園與地標：© OpenStreetMap contributors（ODbL）' + ('；行道樹與公園樹木：臺北市政府工務局公園路燈工程管理處（政府資料開放授權條款第1版）' if len(sys.argv) > 2 else '；樹木：OpenStreetMap'),
       'size': [SX, SY], 'y0': Y0, 'roads': roads, 'alleys': alleys, 'alley_src': alley_src, 'bridges': bridges, 'signals': signals, 'crossings': crossings, 'green': green, 'trees': trees, 'landmarks': parts}
# --- corrections from official Taipei data (data/taipei_overrides.json: road widths, the 南海路 centreline), the same
# code tools/taipei_overrides.py runs on already built data
import taipei_overrides
if os.environ.get('IDS'): json.dump({'roads': road_ids, 'bridges': bridge_ids, 'no lanes tag': no_lanes, 'alleys': alley_ids}, open(os.environ['IDS'], 'w'))
if os.path.exists(taipei_overrides.OVR): taipei_overrides.apply(out, json.load(open(taipei_overrides.OVR)))
json.dump(out, open('data/taipei_osm.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('wrote data/taipei_osm.json', os.path.getsize('data/taipei_osm.json') // 1024, 'KB')
