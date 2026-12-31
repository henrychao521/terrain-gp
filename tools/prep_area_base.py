"""Terrain and buildings of the enlarged map (tools/area.py): adds everything outside the old 5600 x 4200 m to data/taipei.json.

  python3 tools/prep_area_base.py <dtm.zip> <dsm.zip> <tpe3d geojsons dir> <taiwan.osm.pbf> <xindian-flood-sim> [report dir]     Y >= 0
  python3 tools/prep_area_base.py --south <dtm_tpe.zip> <dtm_nwt.zip> <taiwan.osm.pbf>     then the terrain of the strip Y0 <= Y < 0 (see south())
  python3 tools/prep_area_base.py --leftbank <taiwan.osm.pbf>     last: 永和 and 中和 at Y >= 0 behind the levee are no river in the mask (see leftbank())

What is already in data/taipei.json for the old rectangle stays: its heights to the centimetre, its mask, its 12,626 buildings
(other files name them by index). Run it as often as needed: the old part is cut out of whatever size the file has.

The first command makes the map of 9100 x 5600 m of 2026-12-30, without the buildings that later tools appended (fill_old_part.py, ...); the second one
leaves the buildings and every cell of Y >= 0 alone and can be run again at any time.

Sources: 20 m DTM and DSM of Taipei, 內政部, 政府資料開放授權條款第1版 (data.gov.tw 178729 DTM, 178728 DSM; flown 2021-06 to 2022-11 by the
.hdr files); 臺北市3D近似建物模型 via github.com/sheethub/tpe3d (the repository is of 2017); OpenStreetMap (ODbL), daily extract of
2026-12-29; levee and river cells of xindian-flood-sim (regions tamsui and zhongshan, the same rules that made the old mask).

z: base64 of little-endian unsigned 16-bit centimetres above "zo" (metres). mask: 0 river bed and flood plain, 1 land behind the levees
(also the hills), 2 levee, 3 the far bank more than 200 m from the river. A DTM node at E = 20 i fills cell i, as in the old part.

Buildings, [height dm, x, y, ...] in whole metres, prisms from the ground; "bsrc" says how many entries in a row come from where:
 1. tpe3d buildings, without those that were gone when the DSM was flown and are not in OSM either.
 2. OSM outlines where tpe3d has nothing (less than 30 % covered) or where the DSM or the tags show a much taller building, and the rest
    of an outline that tpe3d has only in part.
Height of an OSM outline, best first. Differences to tpe3d are for 13,163 outlines over 60 m2 where tpe3d has one height (measured once, 2026-12-30, not by this script):
  height tag                    47 % off by more than 3 m, 13 % by more than 6 m (2.6 m lower than tpe3d in the middle)
  DSM - DTM, median of the 20 m nodes at least 1.5 m inside: 15 % and 4 %. A DSM node is a point sample, not a mean of its cell
      (best agreement with tpe3d within 2 m of the node itself), so one node in a small outline is as good as several
  building:levels, 3.2 n + 2 m: 25 % and 7.5 %
So the DSM decides when it was flown over the building; tags where no node falls inside, or where the DSM shows bare ground (built later).
Where there is neither: the median of the neighbours' heights - A GUESS, off by more than 6 m in 28 % of the cases tried.
"""
import base64, glob, io, json, math, os, sys, time, zipfile
from collections import Counter
import numpy as np, shapely
from scipy import ndimage
from shapely.strtree import STRtree
from pyproj import Transformer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from area import E0, N0, SX, SY, Y0, OLD_SX, OLD_SY

D, ZO, FLOOR, N_OLD = 20, -50, 2.6, 12626
NX, NY, OX, OY = SX // D, SY // D, OLD_SX // D, OLD_SY // D
MAP = shapely.box(0, 0, SX, SY); OLD = shapely.box(0, 0, OLD_SX, OLD_SY); NEW = MAP.difference(OLD)
NOT_SOLID = {'roof', 'greenhouse', 'no', 'demolished', 'ruins', 'storage_tank', 'tent', 'bridge', 'carport'}  # a prism from the ground would be wrong
b64 = lambda a: base64.b64encode(a.tobytes()).decode()

TERRACES = {'w442195153', 'w189788192'}  # 臺北大巨蛋, 國父紀念館: curved roofs, in steps inwards from the edge with the DSM heights
# buildings where the rules above fail, looked at one by one: OSM id -> height m (0: leave out)
# all three stand under a road deck, which is what the DSM saw: the first two 3.2 m x 1 level + 2, 松山抽水站 a guess below the deck (10.8 m)
FIX = {'w207593854': 5.2, 'w909274056': 5.2, 'w1071282030': 8.0}  # 八德市場, 中興橋市民活動中心, 松山抽水站


def num(v):
    try: return float(str(v).split(';')[0].replace('m', '').strip())
    except (TypeError, ValueError): return None


def rdp(pts, eps):  # as in prep_taipei.py
    if len(pts) < 3: return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 or 1e-9
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs((x2 - x1) * (y1 - pts[i][1]) - (x1 - pts[i][0]) * (y2 - y1)) / L
        if d > dmax: dmax, idx = d, i
    if dmax <= eps: return [pts[0], pts[-1]]
    return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)


def simplify(b, eps=1.2):
    h, xy = b[0], b[1:]
    pts = [(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]
    if len(pts) <= 4: return b
    far = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
    a = rdp(pts[:far + 1], eps); c = rdp(pts[far:] + [pts[0]], eps)
    ring = a[:-1] + c[:-1]
    if len(ring) < 3: return b
    return [h] + [v for q in ring for v in q]


def entry(h, ring):
    """height m, ring of points -> list entry in whole metres, or None when nothing is left of it"""
    q = [ring[0]] + [p for o, p in zip(ring, ring[1:]) if abs(p[0] - o[0]) > .05 or abs(p[1] - o[1]) > .05]
    if len(q) > 3 and abs(q[0][0] - q[-1][0]) < .05 and abs(q[0][1] - q[-1][1]) < .05: q = q[:-1]
    if len(q) < 3: return None
    full = [int(round(h * 10))] + [int(round(v)) for p in q for v in p]; b = simplify(full)
    if not shapely.Polygon(rings(b)).is_valid:  # whole metres can make a ring cross itself: the unsimplified one, or its largest clean piece
        b = full
        if not shapely.Polygon(rings(b)).is_valid:
            g = polys(shapely.set_precision(shapely.Polygon(rings(b)).buffer(0).buffer(-.3).buffer(.3, join_style='mitre'), 1))
            if not g: return None
            b = [b[0]] + [int(v) for p in list(max(g, key=lambda g: g.area).exterior.coords)[:-1] for v in p]
    return b if len(b) >= 7 and shapely.Polygon(rings(b)).area > 0 else None


rings = lambda b: [(b[i], b[i + 1]) for i in range(1, len(b), 2)]
polys = lambda g: [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon' and p.area > 0]


# ---------- terrain
def points(zf, y0=0, y1=SY):
    z = zipfile.ZipFile(zf); A = np.vstack([np.loadtxt(io.BytesIO(z.read(n))) for n in z.namelist() if n.endswith('.grd') and '__MACOSX' not in n])
    A[:, 0] -= E0; A[:, 1] -= N0
    return A[(A[:, 0] >= 0) & (A[:, 0] < SX) & (A[:, 1] >= y0) & (A[:, 1] < y1)]


def grid(A):
    G = np.full((NY, NX), np.nan); G[(A[:, 1] // D).astype(int), (A[:, 0] // D).astype(int)] = A[:, 2]; return G


LAND = 10.5  # m: the flood plain of the strip lies lower than this
WALL = 11.0  # m: crest the flood model xindian-flood-sim sets for the levees at the mouth of 景美溪 (regions/jingmei.json); a setting, not a survey
SEAM = 60  # m from Y = 0 over which that crest runs out
STREET = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street', 'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link', 'service'}


def river_osm(pbf, top=200):
    """river areas and levee lines of OpenStreetMap south of Y = top - 200 (without top: in the strip): 新店溪 and 景美溪; flood walls; dykes and streets on an embankment; all streets on the ground"""
    import osmium
    T = Transformer.from_crs('EPSG:4326', 'EPSG:3826', always_xy=True); fab = osmium.geom.WKBFactory(); box = shapely.box(-200, Y0 - 200, SX + 200, top); water, wall, bank, street = [], [], [], []
    geo = lambda h: shapely.transform(shapely.from_wkb(bytes.fromhex(h)), lambda q: np.c_[T.transform(q[:, 0], q[:, 1])] - (E0, N0))
    class H(osmium.SimpleHandler):
        def area(s, a):
            if a.tags.get('water') != 'river' and a.tags.get('waterway') != 'riverbank': return
            try: h = fab.create_multipolygon(a)
            except Exception: return
            b = shapely.from_wkb(bytes.fromhex(h)).bounds
            if b[0] < 121.7 and b[2] > 121.4 and b[1] < 25.1 and b[3] > 24.9: water.append(geo(h).buffer(0).intersection(box))
        def way(s, w):
            t = w.tags; road = t.get('highway') in STREET and t.get('bridge', 'no') == 'no' and 'tunnel' not in t
            L = wall if t.get('wall') == 'flood_wall' else bank if t.get('man_made') in ('dyke', 'embankment') or t.get('embankment') in ('yes', 'dyke') else None
            n = w.nodes[0].location
            if L is None and not road or not n.valid() or not (121.4 < n.lon < 121.7 and 24.9 < n.lat < 25.1): return
            try: g = geo(fab.create_linestring(w))
            except Exception: return
            if g.intersects(box):
                if L is not None: L.append(g)
                if road: street.append(g)
    H().apply_file(pbf, locations=True, idx='flex_mem'); return shapely.union_all(water), wall, bank, street


def south(dtms, pbf):
    """Terrain and mask of the strip Y0 <= Y < 0, as in terrain(). The DTM of New Taipei covers what that of Taipei leaves out; where both have a node they are equal.
    The regions of the flood model do not serve for the mask here: none holds the west of the strip, and the one in the east (jingmei) draws its levees two
    cells from the water, in the middle of the riverside parks. So: river and flood plain (0) is what can be reached from the river areas of OpenStreetMap over
    cells lower than LAND without crossing a levee line of OpenStreetMap; the cells of the levee lines beside it are 2, the left bank 3, the rest 1. A 20 m
    cell averages a flood wall away: cells under a wall get WALL, but not where a street passes, and less towards the seam."""
    f = 'data/taipei.json'; d = json.load(open(f)); n0 = -Y0 // D; k0 = -d.get('y0', 0) // D
    OZ = np.frombuffer(base64.b64decode(d['z']), '<u2').reshape(-1, NX)[k0:]; OM = np.frombuffer(base64.b64decode(d['mask']), 'u1').reshape(-1, NX)[k0:]; assert OZ.shape == (NY, NX) and d['zo'] == ZO
    Z = np.full((n0, NX), np.nan)
    for zf in dtms: A = points(zf, Y0, 0); Z[((A[:, 1] - Y0) // D).astype(int), (A[:, 0] // D).astype(int)] = A[:, 2]
    assert not np.isnan(Z).any(); water, wall, bank, street = river_osm(pbf)
    X, Y = np.meshgrid(np.arange(NX) * D + D / 2, np.arange(n0) * D + Y0 + D / 2); P = shapely.points(X, Y); sq = shapely.box(X - D / 2, Y - D / 2, X + D / 2, Y + D / 2)
    on = lambda L, r=0: shapely.dwithin(P, shapely.union_all(L), r) if r else shapely.intersects(sq, shapely.union_all(L))
    W, B = on(wall), on(bank); wet = shapely.intersects(water, P); lab, _ = ndimage.label((~W & ~B & (Z < LAND)) | wet); ok = np.unique(lab[wet & (Z < 2)]); plain = np.isin(lab, ok[ok > 0])
    lab, n = ndimage.label(~plain); size = np.bincount(lab.ravel()); small = np.where(size < 40)[0]; plain |= np.isin(lab, small[small > 0])  # knolls and bits of dyke in the flood plain
    M = np.ones((n0, NX), 'u1'); M[plain] = 0; side = ndimage.binary_dilation(plain, np.ones((3, 3), bool)); M[(W | B) & side & ~plain] = 2
    lab, _ = ndimage.label(M == 1); M[lab == lab[n0 // 2, 0]] = 3  # the left bank: what hangs together with the west edge
    land = M != 0; low = land & (Z < FLOOR); Z[low] = FLOOR
    full = np.vstack([Z, OZ[:4] / 100 + ZO]); med = ndimage.median_filter(full, 5)[:n0]; flat = (ndimage.percentile_filter(full, 80, 5) - ndimage.percentile_filter(full, 20, 5))[:n0] < 2; pit = land & (med - Z > 2) & flat; Z[pit] = med[pit]
    top = W & (M == 2) & ~on(street, 14); t = np.clip(-Y / SEAM, 0, 1); Z[top] = np.maximum(Z, Z + (WALL - Z) * t)[top]
    cm = np.round(Z * 100).astype(int); z = np.vstack([(cm - ZO * 100).astype('<u2'), OZ]); m = np.vstack([M, OM]); out = {}
    for k, v in d.items():
        if k == 'y0': continue
        out[k] = len(z) if k == 'ny' else b64(z) if k == 'z' else b64(m) if k == 'mask' else v
        if k == 'ny': out['y0'] = Y0
    json.dump(out, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('strip', cm.shape, 'z', cm.min() / 100, cm.max() / 100, 'raised to', FLOOR, 'm:', int(low.sum()), 'pits filled', int(pit.sum()), 'cells of flood walls raised', int(top.sum()), 'mask', {int(v): int((M == v).sum()) for v in np.unique(M)},
          'step at the seam, m: median, 99 %, max', [round(float(v), 2) for v in np.percentile(abs(Z[-1] - (OZ[0] / 100 + ZO)), [50, 99, 100])])


def terrain(dtm, old, sim):
    ox = old['nx']; zo = old.get('zo'); s0 = -old.get('y0', 0) // D  # rows of the strip in the south
    OZ = np.frombuffer(base64.b64decode(old['z']), '<i2' if zo is None else '<u2').reshape(-1, ox)[s0:][:OY, :OX].astype(int) + (0 if zo is None else zo * 100)  # cm
    OM = np.frombuffer(base64.b64decode(old['mask']), 'u1').reshape(-1, ox)[s0:][:OY, :OX]
    Z = grid(dtm); M = np.ones((NY, NX), 'u1'); assert not np.isnan(Z).any()
    for r in ('tamsui', 'zhongshan'):  # river, flood plain and levees; the levee tops of the flood model, 20 m cells average a flood wall away
        d = json.load(open(f'{sim}/data/processed/{r}/dem.json')); m = np.frombuffer(base64.b64decode(d['mask']), 'u1').reshape(d['ny'], d['nx']); z = np.frombuffer(base64.b64decode(d['z']), '<i2').reshape(d['ny'], d['nx']) / 100
        a, b = (d['x0'] - E0) // D, (d['y0'] - N0) // D; assert a >= 0 and b >= 0
        s = slice(b, min(b + d['ny'], NY)), slice(a, min(a + d['nx'], NX)); m = m[:s[0].stop - b, :s[1].stop - a]; z = z[:m.shape[0], :m.shape[1]]
        k = m != 1; M[s][k] = m[k]; k = m == 2; Z[s][k] = z[k]
    new = np.ones((NY, NX), bool); new[:OY, :OX] = False; land = new & (M == 1)
    Z[:OY, :OX] = OZ / 100; M[:OY, :OX] = OM
    low = land & (Z < FLOOR); Z[low] = FLOOR  # as in the old part
    # basement ramps and building pits: single cells far below flat ground all round. Streets would dip into them
    med = ndimage.median_filter(Z, 5); pit = land & (med - Z > 2) & (ndimage.percentile_filter(Z, 80, 5) - ndimage.percentile_filter(Z, 20, 5) < 2); Z[pit] = med[pit]
    cm = np.round(Z * 100).astype(int); cm[:OY, :OX] = OZ
    print('terrain', cm.shape, 'z', cm.min() / 100, cm.max() / 100, 'raised to', FLOOR, 'm:', int(low.sum()), 'pits filled', int(pit.sum()), 'mask', {int(v): int((M == v).sum()) for v in np.unique(M)})
    return dict(z=b64((cm - ZO * 100).astype('<u2')), mask=b64(M)), Z, M


GAP = 30  # m: the levee lines of OpenStreetMap leave gaps where a street or a ramp goes through; without closing them the flood plain would run into the city
LEFT = ('永和區', '中和區')


def leftbank(pbf):
    """The mask that came with the first map calls the first streets of 永和 and 中和 behind the levee river bed (0), up to 300 m deep: lawn between the houses, no
    generated house. The rule of south() for the rest of the two districts: river and flood plain is what can be reached from the river areas of OpenStreetMap over
    cells lower than LAND without crossing a levee line, gaps up to GAP m closed. A cell of 0 that is not reached becomes 2 on a levee line beside the plain, else 3 like
    the rest of the left bank; ditches and basins of the pumping stations (water of OpenStreetMap, ground under 2 m) and cells
    that touch the river stay 0. Only cells of 0 in the two districts change (borders of OpenStreetMap), no other and no height. Can be run again."""
    import osmium
    f = 'data/taipei.json'; d = json.load(open(f)); n0 = -d['y0'] // D; M = np.frombuffer(base64.b64decode(d['mask']), 'u1').reshape(-1, NX).copy(); Z = np.frombuffer(base64.b64decode(d['z']), '<u2').reshape(-1, NX) / 100 + d['zo']
    top = 2600; n = n0 + top // D; X, Y = np.meshgrid(np.arange(NX) * D + D / 2, np.arange(n) * D + d['y0'] + D / 2); P = shapely.points(X, Y); sq = shapely.box(X - D / 2, Y - D / 2, X + D / 2, Y + D / 2)
    T = Transformer.from_crs('EPSG:4326', 'EPSG:3826', always_xy=True); fab = osmium.geom.WKBFactory(); area, pond = {}, []
    geo = lambda a: shapely.transform(shapely.from_wkb(bytes.fromhex(fab.create_multipolygon(a))), lambda q: np.c_[T.transform(q[:, 0], q[:, 1])] - (E0, N0)).buffer(0)
    class H(osmium.SimpleHandler):
        def area(s, a):
            if a.tags.get('boundary') == 'administrative' and a.tags.get('name') in LEFT: area[a.tags['name']] = geo(a)
            elif a.tags.get('natural') == 'water':
                n = next(iter(a.outer_rings()))[0]
                if 121.47 < n.lon < 121.6 and 24.97 < n.lat < 25.03: pond.append(geo(a))
    H().apply_file(pbf, locations=True, idx='flex_mem'); assert set(area) == set(LEFT); water, wall, bank, _ = river_osm(pbf, top + 200)
    U = shapely.union_all(wall + bank); line = shapely.intersects(sq, U); shut = shapely.intersects(sq, U.buffer(GAP).buffer(-GAP * .98)); wet = shapely.intersects(water, P)
    lab, _ = ndimage.label((~shut & (Z[:n] < LAND)) | wet); ok = np.unique(lab[wet & (Z[:n] < 2)]); plain = np.isin(lab, ok[ok > 0]); lab, _ = ndimage.label(~plain); size = np.bincount(lab.ravel()); small = np.where(size < 40)[0]; plain |= np.isin(lab, small[small > 0])
    side = ndimage.binary_dilation(plain, np.ones((3, 3), bool)); m = M[:n]; far = ndimage.distance_transform_edt  # beside the line a cell belongs to the side that is nearer
    base = (m == 0) & ~plain & (Y > 0) & (Z[:n] >= 2) & (line | ~shut | (far(plain | shut) < far(~plain))) & ~shapely.intersects(water, sq) & ~shapely.intersects(shapely.union_all(pond), P); out = []
    for k in LEFT:
        c = base & shapely.contains(area[k], P); lv = c & line & side; m[lv] = 2; m[c & ~lv] = 3; out.append((k, 'land', int((c & ~lv).sum()), 'levee', int(lv.sum())))
    d['mask'] = b64(M); json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':')); print('cells that were river in the mask', out)


# ---------- buildings
def load_tpe3d(src):
    T = Transformer.from_crs('EPSG:4326', 'EPSG:3826', always_xy=True); best = {}
    for f in sorted(glob.glob(src + '/*.json')):
        for ft in json.load(open(f))['features']:
            if ft['geometry']['type'] != 'Polygon': continue
            r = np.array(ft['geometry']['coordinates'][0])[:, :2]; x, y = T.transform(r[:, 0], r[:, 1]); x = x - E0; y = y - N0
            if x.max() < 0 or x.min() > SX or y.max() < 0 or y.min() > SY: continue
            k = (round(x.mean() + E0), round(y.mean() + N0)); h = ft['properties'].get('height')  # same centre twice: the higher one, as in the old part
            if k not in best or (h or 0) > (best[k][0] or 0): best[k] = (h, np.c_[x, y])
    out = []
    for h, r in best.values():
        if len(r) < 4: continue
        g = shapely.Polygon(r); whole = (r[:, 0].min() >= OLD_SX or r[:, 1].min() >= OLD_SY) and MAP.contains(g)
        if whole and g.is_valid: out.append((float(h or 3), g, r.tolist())); continue
        for p in polys(g.buffer(0).intersection(NEW)):  # the old part holds what lies on its side of the edge, cut there
            if p.area > 4: out.append((float(h or 3), p, list(p.exterior.coords)))
    return out


def load_osm(pbf):
    import osmium
    T = Transformer.from_crs('EPSG:4326', 'EPSG:3826', always_xy=True); I = Transformer.from_crs('EPSG:3826', 'EPSG:4326', always_xy=True)
    c = [I.transform(E0 + x, N0 + y) for x in (-50, SX + 50) for y in (-50, SY + 50)]; lo0, la0, lo1, la1 = min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c)
    fab = osmium.geom.WKBFactory(); B, P, W = [], [], []
    class H(osmium.SimpleHandler):
        def area(s, a):
            t = a.tags; kb, kp, kw = 'building' in t, 'building:part' in t, t.get('natural') in ('wood', 'scrub') or t.get('landuse') == 'forest'
            if not (kb or kp or kw): return
            try: g = shapely.from_wkb(bytes.fromhex(fab.create_multipolygon(a)))
            except Exception: return
            e = g.bounds
            if e[2] < lo0 or e[0] > lo1 or e[3] < la0 or e[1] > la1: return
            r = (('w' if a.from_way() else 'r') + str(a.orig_id()), dict(t), shapely.transform(g, lambda q: np.c_[T.transform(q[:, 0], q[:, 1])] - (E0, N0)).buffer(0))
            for k, L in ((kb, B), (kp, P), (kw, W)):
                if k: L.append(r)
    H().apply_file(pbf, locations=True, idx='flex_mem'); return B, P, W


class Dsm:
    """building heights at the 20 m nodes: DSM - DTM"""
    def __init__(s, dtm, dsm):
        d = {(x, y): z for x, y, z in dtm.tolist()}; q = [(x, y, z - d[(x, y)]) for x, y, z in dsm.tolist() if (x, y) in d]
        s.a = np.array(q); s.pt = shapely.points(s.a[:, :2]); s.t = STRtree(s.pt)
    def ids(s, g, inset=1.5): g = g.buffer(-inset) if inset else g; return [] if g.is_empty else s.t.query(g, predicate='contains')
    def h(s, i): return s.a[i, 2]


def of_levels(n): return 3.2 * n + 2
near = lambda a, b, m=6, r=.35: abs(a - b) <= max(m, r * b)


def mass_height(o, dsm, wood):
    """height of an outline that is one block -> (h, source); None: nothing known"""
    w, t, g = o; tag, lv = num(t.get('height')), num(t.get('building:levels')); lv = lv if lv and lv > 0 else None; est = of_levels(lv) if lv else None
    i = dsm.ids(g); v = dsm.h(i) if len(i) else np.array([]); inset = len(v) > 0
    if not len(v) and g.area >= 30: i = dsm.ids(g, 0); v = dsm.h(i) if len(i) else v
    d = None
    if len(v):
        ref = tag or est; d = float(np.median(v))
        if ref and not near(d, ref) and (abs(v - ref) <= max(6, .25 * ref)).any(): d = float(np.median(v[abs(v - ref) <= max(6, .25 * ref)]))  # yard or podium under the other nodes
        elif len(v) == 2 and not ref and v.min() < .5 * v.max(): d = float(v.max()) if v.min() < 4 else d
        if wood and len(v) < 3 and not (ref and near(d, ref)): d = None  # may be tree tops
        if d is not None and d < 2.5 and not (ref and ref < 4): d = None  # bare ground: built after the flight, or the node is in a yard
    if tag and tag > 0: return (d, 'dsm') if d and len(v) > 1 and d > tag * 1.5 + 8 else (tag, 'tag')
    if est: return (d, 'dsm') if d and (inset or near(d, est)) else (est, 'levels')
    return (d, 'dsm') if d else (None, None)


def buildings(dtm, dsm_, src, pbf, old, rep):
    dsm = Dsm(dtm, dsm_); TP = load_tpe3d(src); B, P, W = load_osm(pbf); stat = Counter()
    TG = np.array([g for _, g, _ in TP]); TH = np.array([h for h, _, _ in TP]); TA = shapely.area(TG); tt = STRtree(TG); wood = STRtree([g for _, _, g in W])
    allo = STRtree([g for _, _, g in B]); drop = np.zeros(len(TP), bool); why = {}
    print('tpe3d', len(TP), 'OSM buildings', len(B), 'parts', len(P), flush=True)
    def cover(g, tree, geoms):
        i = tree.query(g); return shapely.union_all(shapely.intersection(np.asarray(geoms, object)[i], g)).area / g.area if len(i) else 0.0
    OG = np.array([g for _, _, g in B])
    # tpe3d buildings gone before the flight and unknown to OSM
    for k in range(len(TP)):
        i = dsm.ids(TG[k])
        if len(i) and TA[k] >= 100 and TH[k] > 5 and dsm.h(i).max() < 2.5 and cover(TG[k], allo, OG) < .05: drop[k] = True; stat['tpe3d gone'] += 1
    # height the tpe3d model has at every DSM node (1.5 m tolerance: outlines and nodes do not match to the metre)
    at = np.zeros(len(dsm.a)); i, j = STRtree(shapely.buffer(TG, 1.5)).query(dsm.pt, predicate='within'); k = ~drop[j]; np.maximum.at(at, i[k], TH[j[k]])
    pt = STRtree([g for _, _, g in P]); add = []  # [height, polygon, source, osm id]
    def put(h, g, s, w): add.append([float(h), g, s, w])
    def higher(d, a): return d > a + max(8, .4 * a)
    pend = []
    def fill(w, g, cut, est, ht):
        """the city model has only some of the building: the rest of the outline, as high as the DSM says there"""
        for q in polys(g.difference(shapely.union_all(TG[cut])).buffer(-2).buffer(2, join_style='mitre').intersection(g)):
            if q.area < 80: continue
            m = dsm.ids(q); m = m if len(m) else dsm.ids(q, 0); x = dsm.h(m) if len(m) else np.array([])
            if len(x):
                if np.median(x) < 4: continue
                put(float(np.median(x)), q, 'dsm', w)
            elif est and near(est, ht): put(est, q, 'levels', w)
            else: continue
            stat['rest of a building tpe3d has in part'] += 1
    for o in B:
        w, t, g = o
        if g.area < 15 or not NEW.contains(g.centroid): continue
        layer = num(t.get('layer')) or 0
        if (t['building'] in NOT_SOLID or t.get('location') in ('underground', 'indoor') or layer < 0 or layer > 0 and t['building'] in ('train_station', 'transportation')) and w not in FIX: stat['not solid, below ground or a station on a viaduct'] += 1; continue
        g = g.intersection(NEW); cut = tt.query(g); cut = cut[~drop[cut]]; ia = shapely.area(shapely.intersection(TG[cut], g)); un = shapely.union_all(shapely.intersection(TG[cut], g)).area if len(cut) else 0; c = un / g.area
        ht = float((ia * TH[cut]).sum() / ia.sum()) if ia.sum() > 0 else 0.0
        n = dsm.ids(g); v = dsm.h(n) if len(n) else np.array([]); up = np.array([higher(a, b) for a, b in zip(v, at[n])], bool) if len(v) else np.array([], bool)
        tag, lv = num(t.get('height')), num(t.get('building:levels')); est = tag or (of_levels(lv) if lv and lv > 0 else None)
        if w in FIX:
            if FIX[w] == 0: stat['left out by hand'] += 1; continue
            up = np.ones(max(1, len(v)), bool); tag = est = FIX[w]
        elif c >= .3:
            newer = est and higher(est, ht) and est > 12 and (len(v) and np.median(v) < 4 or not len(v) and (tag or est >= 2 * ht))  # tags of a building younger than the flight
            if not up.any() and not newer or up.sum() == 1 and len(v) >= 4 and not newer and not tag:  # the city model has it; one node: a mast, a roof hut, the neighbour
                fill(w, g, cut, est, ht); continue
        if w in TERRACES:
            e = shapely.distance(shapely.boundary(g), dsm.pt[n]); R = e.max(); low = 0
            for a, b2 in ((0, .15), (.15, .3), (.3, .5), (.5, .75), (.75, 1.01)):
                q = v[(e >= a * R) & (e < b2 * R)]
                if len(q) and np.median(q) > low + 1.5: low = float(np.median(q)); put(low, g.buffer(-a * R), 'dsm', w)
            for k, a in zip(cut, ia):
                if a >= .6 * TA[k]: drop[k] = True; why[k] = w
            stat['curved roof in steps'] += 1; continue
        if t['building'] == 'construction' and not (len(v) and np.median(v) > 15): stat['building site'] += 1; continue  # what stands there today is not known
        # building:part outlines
        mine = [P[k] for k in pt.query(g) if P[k][2].representative_point().within(g)]; ph = []
        if mine and w not in FIX:
            L = [num(p[1].get('building:levels')) for p in mine]; Hh = [num(p[1].get('height')) for p in mine]; top = max([l for l in L if l] or [0]); per = None
            if top and tag and 2.8 <= tag / top <= 6.5 and not any(Hh): per = lambda l: l * tag / top
            else:
                r = [a / of_levels(l) for p, l in zip(mine, L) if l and l > 2 and l >= .5 * top for a in (dsm.h(dsm.ids(p[2])) if len(dsm.ids(p[2])) else [])]; s = float(np.median(r)) if r and .75 < np.median(r) < 1.7 else 1.0
                if s == 1.0 and top and tag and not any(Hh) and .5 < tag / of_levels(top) < 2: s = tag / of_levels(top)
                per = lambda l: of_levels(l) * s
            for p, l, h in zip(mine, L, Hh):
                if not h and l:
                    h = per(l); m = dsm.ids(p[2]); m = float(np.median(dsm.h(m))) if len(m) else None
                    if m and m > 2.5 and near(m, h): h = m
                    if tag: h = min(h, tag)
                lo = num(p[1].get('min_height')) or num(p[1].get('building:min_level')) or 0
                if h: ph.append((h, p[2].intersection(NEW), lo, 'tag' if num(p[1].get('height')) else 'levels', p[0]))
            u = shapely.union_all([q for _, q, lo, _, _ in ph if not lo] or [shapely.Polygon()])
            ph = [q for q in ph if not q[2] or q[1].intersection(u).area > .8 * q[1].area]  # a part in the air stands on another one, or it is a bridge
            if u.area < .15 * g.area: ph = []
        if ph:
            for h, q, lo, s, pid in ph: put(h, q, 'parts', pid)
            stat['with building:part'] += 1; rest = g.difference(shapely.union_all([q for _, q, _, _, _ in ph]).buffer(.5))
            if rest.area > max(60, .1 * g.area):
                i = [k for q in polys(rest) if q.area > 60 for k in dsm.ids(q)]; x = dsm.h(i) if len(i) else np.array([]); x = x[x > 2.5]
                if len(x): put(float(np.median(x)), rest, 'dsm', w)
                else: pend.append((rest, w))
            for k, a in zip(cut, ia):  # the city model's pieces under them
                if a >= .6 * TA[k]:
                    m = dsm.ids(TG[k]); inside = [h for h, q, *_ in ph if q.intersection(TG[k]).area > .3 * TA[k]]
                    if inside and (max(inside) >= .8 * TH[k] or len(m) and np.median(dsm.h(m)) < .6 * TH[k]): drop[k] = True; why[k] = w
            continue
        # one outline, tower and podium: the tower stands where the nodes are high (its shape is an estimate from 20 m squares)
        n, v = (n[v > 2.5], v[v > 2.5]) if len(v) and w not in FIX else (n, v)  # bare ground: a yard, or not built yet
        hi = v[v > .6 * v.max()] if len(v) else v
        if w not in FIX and len(v) >= 3 and v.max() > 20 and len(hi) < .7 * len(v) and (v.max() - np.median(v[v <= .6 * v.max()])) > 12 and not (est and near(est, float(np.median(v)), 4, .2)):
            lo = v[v <= .6 * v.max()]; lo = lo[lo > 2.5]; hh = float(np.median(hi)); hh = tag if tag and near(tag, hh, 6, .15) else hh
            tw = shapely.union_all([shapely.box(x - 10, y - 10, x + 10, y + 10) for x, y in dsm.a[n[v > .6 * v.max()], :2]]).buffer(2).buffer(-2).intersection(g)
            if (at[n][v > .6 * v.max()] < .7 * hh).any():
                put(hh, tw, 'dsm tower', w); stat['tower estimated from DSM nodes'] += 1
            if c < .9 and len(lo): put(float(np.median(lo)), g, 'dsm', w)
            elif c < .3: put(of_levels(1), g, 'guess', w)
            continue
        h, s = mass_height((w, {**t, **({'height': tag} if w in FIX else {})}, g), dsm, len(wood.query(g.centroid, predicate='within')) > 0)
        if w in FIX: h, s = FIX[w], 'by hand'
        if h is None:
            if c < .3 and len(dsm.ids(g)): stat['bare ground in the DSM and no tag: left out'] += 1
            elif c < .3: pend.append((g, w))
            continue
        if c >= .3 and not higher(h, ht): fill(w, g, cut, est, ht); continue
        put(h, g, s, w); stat['outline ' + ('missing' if c < .3 else 'much taller than tpe3d')] += 1
        for k, a in zip(cut, ia):
            if a >= .6 * TA[k] and TH[k] <= h + 1: drop[k] = True; why[k] = w
    # nothing known: like the neighbours - a guess
    KG = [g for k, g in enumerate(TG) if not drop[k]] + [a[1] for a in add]; KH = np.array([h for k, h in enumerate(TH) if not drop[k]] + [a[0] for a in add]); kt = STRtree(KG)
    for g, w in pend:
        if g.area < 40: stat['no height, under 40 m2: left out'] += 1; continue
        i = [k for k in kt.query(g, predicate='dwithin', distance=15)]; h = float(np.median(KH[i])) if len(i) >= 2 else of_levels(1 if g.area < 100 else 2)
        put(min(h, 40.0), g, 'guess', w)
    # one height map: what shows of every prism beside the higher ones, holes closed (the tower inside stands in the podium); 1.5 m go under the higher
    # neighbour, the outlines are rounded to metres afterwards
    AG = np.array([a[1] for a in add], object); at_ = STRtree(AG); keep = np.where(~drop)[0]; kt = STRtree(TG[keep]); out = []
    for n, (h, g, s, w) in enumerate(add):
        i = [k for k in at_.query(g) if k != n and (add[k][0] > h or add[k][0] == h and k < n)]; j = keep[kt.query(g)]; j = j[TH[j] >= h - 1]
        up = shapely.union_all(list(AG[i]) + list(TG[j])) if len(i) or len(j) else shapely.Polygon()
        see = g.difference(up).buffer(-.7).buffer(.7, join_style='mitre'); see = see.intersection(g)
        for p in polys(see):
            if p.area < (15 if h < 60 else 2): stat['piece too small'] += 1; continue
            q = shapely.Polygon(p.exterior); u = q.buffer(1.5, join_style='mitre').intersection(shapely.union_all([g.intersection(shapely.union_all(list(AG[i])) if i else shapely.Polygon()), q])) if i else q
            u = max(polys(u.buffer(0)), key=lambda r: r.area)
            if h >= 60 and u.area < 9: x, y = u.centroid.coords[0]; u = shapely.box(x - 1.5, y - 1.5, x + 1.5, y + 1.5)  # a spire keeps a body after rounding
            b = entry(h, list(u.exterior.coords)[:-1])
            if b: out.append((s, w, b))
    print(dict(stat), 'tpe3d dropped', int(drop.sum()), 'of them replaced by an OSM building', len(why), flush=True)
    return TP, drop, why, out, add, B, stat


def main():
    if sys.argv[1] == '--south': return south(sys.argv[2:4], sys.argv[4])
    if sys.argv[1] == '--leftbank': return leftbank(sys.argv[2])
    dtmf, dsmf, src, pbf, sim = sys.argv[1:6]; rep = sys.argv[6] if len(sys.argv) > 6 else None; t0 = time.time()
    old = json.load(open('data/taipei.json')); dtm, dsm = points(dtmf), points(dsmf); ter, Z, M = terrain(dtm, old, sim)
    TP, drop, why, out, add, B, stat = buildings(dtm, dsm, src, pbf, old, rep)
    oldb = old['buildings'][:N_OLD]; tp = [e for e in (entry(h, r) for k, (h, g, r) in enumerate(TP) if not drop[k]) if e]
    NAME = {'tag': 'OSM outline, height tag', 'levels': 'OSM outline, 3.2 m x levels + 2', 'dsm': 'OSM outline, DSM - DTM', 'parts': 'OSM building:part, height or levels',
            'dsm tower': 'OSM outline, tower shape and height estimated from DSM nodes', 'by hand': 'OSM outline, height set by hand', 'guess': 'OSM outline, height guessed from the neighbours'}
    blds = oldb + tp; bsrc = [[len(oldb), 'tpe3d, map before 2026-12'], [len(tp), 'tpe3d']]
    for s in NAME:
        L = [b for q, w, b in out if q == s]; blds += L
        if L: bsrc.append([len(L), NAME[s]])
    d = {'name': '臺北市', 'nx': NX, 'ny': NY, 'd': D, 'zo': ZO, **ter, 'roads': old['roads'], 'buildings': blds, 'bsrc': bsrc,
         'credits': '地形與部分樓高：內政部 20 m 數值高程／地表模型（政府資料開放授權條款第 1 版）· 建物：臺北市 3D 近似建物模型（sheethub/tpe3d）、© OpenStreetMap contributors（ODbL）· 道路：© OpenStreetMap contributors（ODbL）'}
    json.dump(d, open('data/taipei.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('buildings', len(blds), bsrc); print('wrote data/taipei.json', os.path.getsize('data/taipei.json') // 1024, 'KB', round(time.time() - t0), 's')
    if rep:
        import pickle; pickle.dump(dict(Z=Z, M=M, tp=[(h, r) for h, g, r in TP], drop=drop, why=why, out=out, add=add, B=B, dsm=dsm, dtm=dtm, stat=stat), open(rep + '/base_report.pkl', 'wb'))


if __name__ == '__main__': main()
