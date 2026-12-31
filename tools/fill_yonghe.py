"""Buildings of the strip Y -1400..0 and the missing ones of 永和區 (and of 中和/新店 inside the map) -> data_add/buildings.json, appended to data/taipei.json.

  python3 tools/fill_yonghe.py <dem dir> <tpe3d geojsons dir> <taiwan.osm.pbf> <machine_read.json> [--civic FILE] [--terrain taipei.json with the mask] [--out data_add/buildings.json]
                               [--cache FILE] [--report FILE] [--append]        (needs numpy, scipy, shapely, osmium, pyproj)
  python3 tools/fill_yonghe.py ... --validate [--report FILE]                   hides the real outlines of some blocks and draws them again (see below)

dem dir: {dtm,dsm}_{tpe,nwt}.zip, 20 m, 內政部 (data.gov.tw 178729, 178728). machine_read.json: tools/cut_overture.py. --civic: institutions that get a
model, {"places": [{"id": OSM id}]}; their outlines are left out here. --append also puts the result into data/taipei.json (N0 entries stay first).

Sources, best first; every row of "bsrc" names its own:
 1. Taipei side of the strip: tpe3d, then OSM outlines, by the rules of tools/prep_area_base.py (its functions do the work).
 2. New Taipei side: OSM outlines, the same rules.
 3. Outlines read from aerial pictures by a machine ("East Asian buildings", doi:10.5281/zenodo.8174931, CC BY 4.0, via Overture Maps) where OSM has nothing.
    They lie 2 to 5 m too far west: moved back by a shift measured in windows (see shift_of). Heights DSM - DTM. Dropped when the ground is bare in the DSM,
    when a yard or a street lies inside, or when little is left beside carriageways and mapped buildings.
 4. GENERATED ROWS OF HOUSES - A GUESS. Where the DSM shows something 8 m high or more (HIGH) on flat land and no outline exists. Nobody has seen these houses: that there
    is a building of about this height at the 20 m node is measured, everything else (outline, where one house ends and the next begins, the gap) follows rules.
    A block is what the streets and lanes leave over; along its lanes stand rows of plots whose frontage, depth, distance to the carriageway and gaps are drawn from
    the distributions of the real outlines (OSM, 永和 north of Y 0, measured at each run: learn()); a second row stands behind the first where there is room.
    Not on water, green, hills, school, government, hospital, temple, market, sports grounds, car parks. Always the same result (seeded by the place).
"""
import argparse, base64, json, math, os, pickle, random, sys, time, zipfile, io
from collections import Counter
import numpy as np, shapely
import shapely.affinity
from shapely.strtree import STRtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender"))
import prep_area_base as P
import fill_old_part as F
from area import E0, N0, SX, SY
Y0, N_ENTRIES = -1400, 37130  # south edge; entries of data/taipei.json before this script
STRIP = shapely.box(0, Y0, SX, 0); MAP = shapely.box(0, Y0, SX, SY); NW_BOX = shapely.box(0, Y0, 5600, 1900)
poly = F.poly; polys = P.polys
def cut(a, b):
    """a without b; on a 1 cm grid where the plain way fails"""
    try: return a.difference(b)
    except shapely.errors.GEOSException: return shapely.difference(shapely.make_valid(a), shapely.make_valid(b), grid_size=.01)
HIGH = 8.0  # DSM - DTM in m from which a node on free block ground is taken for a house. Where the map is good (萬華, 大安, 松山), a mapped building stands at 42 % of the nodes of
# 5 to 8 m, 58 % of 8 to 12 m, 81 % of 12 to 15 m and 91 to 97 % above (20 to 40 % of the bare ones, a building being near everywhere): below 8 m it is more often a tree, a shed or a wall
STAT = None  # distances in metres, quantiles 5, 15, ..., 95 % of the real outlines (OSM, 永和 north of Y 0), by height class; filled by learn(), written into --report


# ---------- sources
def dem(d):
    """-> array of [X, Y, ground, height] of the 20 m nodes; both cities have files, equal where they overlap"""
    def pts(f):
        z = zipfile.ZipFile(os.path.join(d, f)); out = []
        for n in z.namelist():
            if n.endswith(".grd") and "__MACOSX" not in n:
                a = np.loadtxt(io.BytesIO(z.read(n))); a[:, 0] -= E0; a[:, 1] -= N0; out.append(a[(a[:, 0] >= -100) & (a[:, 0] <= SX + 100) & (a[:, 1] >= Y0 - 100) & (a[:, 1] <= SY + 100)])
        return np.vstack(out)
    g = {}; s = {}
    for c in ("tpe", "nwt"):
        for D, k in ((g, "dtm"), (s, "dsm")):
            for x, y, z in pts(f"{k}_{c}.zip").tolist(): D.setdefault((x, y), z)
    return np.array([(x, y, z, s[(x, y)] - z) for (x, y), z in sorted(g.items()) if (x, y) in s])


KEYS = ("building", "building:part", "natural", "landuse", "leisure", "amenity", "waterway", "office", "government", "military", "highway", "area:highway", "man_made", "power", "railway", "public_transport", "tourism", "boundary")
def osm(pbf):
    """areas and ways of the extract within 150 m of the map: (OSM id, tags, geometry in data metres)"""
    import osmium
    from pyproj import Transformer
    T = Transformer.from_crs("EPSG:4326", "EPSG:3826", always_xy=True); I = Transformer.from_crs("EPSG:3826", "EPSG:4326", always_xy=True); q = 150
    c = [I.transform(E0 + x, N0 + y) for x in (-q, SX + q) for y in (Y0 - q, SY + q)]; lo0, la0, lo1, la1 = min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c)
    fab = osmium.geom.WKBFactory(); A, W = [], []; tr = lambda g: shapely.transform(g, lambda q: np.c_[T.transform(q[:, 0], q[:, 1])] - (E0, N0)); out = lambda e: e[2] < lo0 or e[0] > lo1 or e[3] < la0 or e[1] > la1
    class H(osmium.SimpleHandler):
        def area(s, a):
            if not any(k in a.tags for k in KEYS): return
            try: g = shapely.from_wkb(bytes.fromhex(fab.create_multipolygon(a)))
            except Exception: return
            if not out(g.bounds): A.append((("w" if a.from_way() else "r") + str(a.orig_id()), dict(a.tags), tr(g).buffer(0)))
        def way(s, w):
            if "highway" not in w.tags and "waterway" not in w.tags and w.tags.get("man_made") != "dyke": return
            try: g = shapely.from_wkb(bytes.fromhex(fab.create_linestring(w)))
            except Exception: return
            if not out(g.bounds): W.append(("w" + str(w.id), dict(w.tags), tr(g)))
        def node(s, n):  # temples and markets drawn as a point only
            if n.tags.get("amenity") in ("place_of_worship", "marketplace") and lo0 < n.location.lon < lo1 and la0 < n.location.lat < la1: x, y = T.transform(n.location.lon, n.location.lat); A.append(("n" + str(n.id), dict(n.tags), shapely.Point(x - E0, y - N0).buffer(8)))
    H().apply_file(pbf, locations=True, idx="flex_mem"); return A, W


INST_AMENITY = {"school", "kindergarten", "college", "university", "hospital", "clinic", "police", "fire_station", "townhall", "courthouse", "library", "post_office", "community_centre", "public_building", "social_facility", "place_of_worship",
                "marketplace", "bus_station", "arts_centre", "theatre", "monastery", "grave_yard", "childcare", "parking", "fuel", "waste_transfer_station"}
def shut(t):
    """grounds without generated houses"""
    return t.get("amenity") in INST_AMENITY or t.get("office") == "government" or "government" in t or "military" in t or t.get("leisure") in ("park", "garden", "playground", "nature_reserve", "pitch", "sports_centre", "track", "stadium", "swimming_pool", "golf_course", "dog_park") \
        or t.get("landuse") in ("cemetery", "military", "religious", "education", "forest", "grass", "recreation_ground", "village_green", "meadow", "farmland", "orchard", "allotments", "construction", "greenfield", "brownfield", "reservoir", "basin", "flowerbed", "plant_nursery", "railway") \
        or t.get("natural") in ("water", "wood", "scrub", "grassland", "wetland", "sand", "tree_group", "heath", "bare_rock", "shoal") or "waterway" in t or t.get("man_made") in ("wastewater_plant", "water_works", "pumping_station", "bridge") or "power" in t or "highway" in t or "area:highway" in t


class Nodes:
    def __init__(s, a): s.a = a; s.p = shapely.points(a[:, :2]); s.t = STRtree(s.p); s.h = a[:, 3]
    def within(s, g): return s.t.query(g, predicate="contains")


# ---------- free ground
WAY = {"service": 2.0, "pedestrian": 2.0, "footway": 1.0, "path": 1.0, "steps": 1.0, "cycleway": 1.2, "corridor": 0, "track": 1.5, "construction": 3}  # half width of ways that are no carriageway of the game
ALLEY_EDGE = .4  # metres a house keeps off the carriageway of a lane ("alleys"); build_tile.py uses the same number
class Ground(F.Ground):
    """fill_old_part.py's, with the lanes of 永和 ("alleys" of data/taipei_osm.json) as carriageways of their own width"""
    def __init__(s, osm):
        super().__init__(osm); s.n_road = len(s.seg)
        for r in osm.get("alleys", []):
            p = F.dm(r[6:]); s.seg += [(a, b, r[4] / 10, r[4] / 20 + ALLEY_EDGE) for a, b in zip(p, p[1:]) if a != b]
        s.line = [shapely.LineString((a, b)) for a, b, *_ in s.seg]; s.lt = STRtree(s.line); s.band = np.array([l.buffer(q[3] + (.1 if k < s.n_road else 0)) for k, (l, q) in enumerate(zip(s.line, s.seg))], object); s.bt = STRtree(s.band)
def own_alleys(A, W):
    """until the file has them: the named public service ways of 永和區, 4 m wide"""
    d = shapely.union_all([g for _, t, g in A if t.get("name") == "永和區" and t.get("boundary") == "administrative"]); shapely.prepare(d); out = []
    for i, t, g in W:
        if t.get("highway") == "service" and t.get("name") and t.get("access") not in ("private", "no") and t.get("service") not in ("driveway", "parking_aisle", "drive-through") and t.get("tunnel") not in ("yes", "building_passage") and d.contains(g.interpolate(.5, normalized=True)):
            out.append([6, t["name"], 0, 1, 40, 0] + [int(round(v * 10)) for q in g.coords for v in q])
    return out


class Land:
    """streets, lanes and everything else that is not to be built on, in the box of 永和"""
    def __init__(s, roads, A, W, N, area=None):
        area = area or NW_BOX; s.gd = Ground(roads); box = area.buffer(60); s.N = N; al = STRtree([shapely.LineString(F.dm(r[6:])).buffer(1.5) for r in roads.get("alleys", [])] or [shapely.Point(-9e9, 0)])
        lanes = [g.buffer(WAY[t["highway"]], cap_style="flat") for _, t, g in W if WAY.get(t.get("highway")) and t.get("tunnel") not in ("yes", "building_passage") and t.get("layer", "0")[:1] != "-" and t.get("indoor") != "yes" and g.intersects(box) and not len(al.query(g, predicate="within"))]
        i = s.gd.bt.query(box); s.road = shapely.union_all(s.gd.band[i]); s.lanes = shapely.union_all(lanes); d = s.gd.dt.query(box); s.deck = shapely.union_all(s.gd.deck[d]) if len(d) else shapely.Polygon()
        s.shut = shapely.union_all([g.buffer(1) for _, t, g in A if shut(t) and "building" not in t and g.intersects(box)] + [g.buffer(3) for _, t, g in W if t.get("man_made") == "dyke" and g.intersects(box)])
        G = {(x, y): z for x, y, z, _ in N.a.tolist()}; near = N.t.query(box, predicate="contains"); R = (-40, -20, 0, 20, 40); s.hill = [(x, y) for x, y, z, _ in N.a[near].tolist() if max(abs(G.get((x + a, y + b), z) - z) for a in R for b in R) > 6]
        if "mask" in roads:  # river, flood plain, levee (1 land, 3 the far bank behind its levee: 永和)
            m, y0 = roads["mask"]; x0, b0, x1, b1 = box.bounds; s.wet = shapely.union_all([shapely.box(i * 20, y0 + j * 20, i * 20 + 20, y0 + j * 20 + 20) for j in range(max(0, int((b0 - y0) // 20)), min(m.shape[0], int((b1 - y0) // 20) + 1)) for i in range(max(0, int(x0 // 20)), min(m.shape[1], int(x1 // 20) + 1)) if m[j, i] in (0, 2)]); s.shut = s.shut.union(s.wet)
        s.hills = shapely.union_all([shapely.box(x - 10, y - 10, x + 10, y + 10) for x, y in s.hill])
        s.front = [(l, q[2], k >= s.gd.n_road) for k, (l, q) in enumerate(zip(s.gd.line, s.gd.seg))]; s.ft = s.gd.lt


# ---------- 3. machine-read outlines
def shift_of(G, N, land, drawn):
    """x, y a whole set of outlines has to be moved by. Score: nodes over 6 m inside less those under 3 m, less twice the share of the area on carriageways and in mapped buildings"""
    if not G: return None
    dt = STRtree(drawn); da = np.array(drawn, object); g0 = np.array(G, object); tot = shapely.area(g0).sum(); best = []
    for dx in np.arange(-3, 9.1, 1.0):
        for dy in np.arange(-5, 5.1, 1.0):
            g = shapely.transform(g0, lambda q: q + (dx, dy)); i, j = N.t.query(g, predicate="contains"); h = N.h[j]; a, b = land.gd.bt.query(g); c, d = dt.query(g)
            bad = (shapely.area(shapely.intersection(g[a], land.gd.band[b])).sum() + shapely.area(shapely.intersection(g[c], da[d])).sum()) / tot; best.append((((h > 6).sum() - (h < 3).sum()) / max(1, len(h)) - 2 * bad, dx, dy, len(h)))
    return best


def machine_read(M, N, land, drawn, civic, stat, rep):
    """-> [height, outline, id] of the outlines that pass"""
    out = []; G = [g for _, g, _ in M]; c = np.array([g.centroid.coords[0] for g in G]) if G else np.zeros((0, 2)); big = [k for k, g in enumerate(G) if g.area > 60]
    S = shift_of([G[k] for k in big], N, land, drawn); q = np.array(S); w = q[:, 0] - q[:, 0].max(); w = np.exp(w / .01); gx, gy = float((w * q[:, 1]).sum() / w.sum()), float((w * q[:, 2]).sum() / w.sum()); rep["shift"] = {"all": [round(gx, 1), round(gy, 1)]}
    cell = {}
    for i in range(0, 8):  # windows of 1400 m every 700 m, drawn towards the common shift
        for j in range(-2, 3):
            k = [k for k in big if abs(c[k][0] - (i + .5) * 700) < 700 and abs(c[k][1] - (j + .5) * 700) < 700]
            if len(k) < 60: continue
            q = np.array(shift_of([G[n] for n in k], N, land, drawn)); s = q[:, 0] - .004 * ((q[:, 1] - gx) ** 2 + (q[:, 2] - gy) ** 2); w = np.exp((s - s.max()) / .01); cell[(i, j)] = (float((w * q[:, 1]).sum() / w.sum()), float((w * q[:, 2]).sum() / w.sum())); rep["shift"][f"{i},{j}"] = [len(k), round(cell[(i, j)][0], 1), round(cell[(i, j)][1], 1)]
    tr = STRtree(drawn); da = np.array(drawn, object); used = []
    for n in sorted(range(len(M)), key=lambda n: -G[n].area):
        i, g, _ = M[n]; dx, dy = cell.get((int(c[n][0] // 700), int(c[n][1] // 700)), (gx, gy)); g = shapely.affinity.translate(g, dx, dy); a0 = g.area
        if a0 < 40: stat["machine-read: under 40 m2"] += 1; continue
        if civic and any(q.intersection(g).area > .3 * a0 for q in civic): stat["machine-read: in the grounds of a modelled institution"] += 1; continue
        if land.wet.intersection(g).area > .5 * a0: stat["machine-read: on the river side of the levee"] += 1; continue
        k = tr.query(g); u = [x for x in da[k] if x.intersects(g)] + [x for x in used if x.distance(g) < 1]; g = g.difference(shapely.union_all([land.gd.roads(g), land.deck] + [x.buffer(.3) for x in u])).buffer(-1.2, join_style="mitre").buffer(1.2, join_style="mitre")
        L = [p for p in polys(g) if p.area >= 40]
        if not L or sum(p.area for p in L) < .55 * a0: stat["machine-read: mostly on a carriageway or in a mapped building"] += 1; continue
        for p in L:
            m = N.within(p.buffer(-1)); m = m if len(m) else N.within(p); h = N.h[m]
            if len(h) and (h < 2.5).mean() > (.34 if len(h) > 3 else .5): stat["machine-read: bare ground in the DSM or a yard inside"] += 1; continue
            if len(h): out.append([float(np.median(h[h >= 2.5])), p, i, "dsm"])
            else:
                m = [k for k in N.t.query(p.centroid.buffer(18), predicate="contains") if N.h[k] > 5]
                if not m: stat["machine-read: no node near it is high"] += 1; continue
                m = min(m, key=lambda k: p.distance(N.p[k])); out.append([float(N.h[m]), p, i, "near"])
            used.append(p)
    return out


# ---------- 4. generated rows
CLASS = lambda h: 0 if h < 12 else 1 if h < 22 else 2
class Rows:
    """rows of plots in the free ground of a block"""
    def __init__(s, N, land, stat, par=None): s.N, s.land, s.stat = N, land, stat; s.p = dict(back=3.4, reach=11., reach2=6.5, keep=.6, min=50., min2=70., wide=1.9, high=HIGH, k0=.12, k1=.75); s.p.update(par or {})
    def nodes(s, free, drawn, U=None):
        """nodes that say something about free ground: those that stand on it"""
        k = s.N.t.query(free.buffer(1), predicate="contains"); return k
    def at(s, x, y, K, X, r):
        """height at the nearest telling node, or None"""
        if not len(K): return None
        d = np.hypot(X[:, 0] - x, X[:, 1] - y); i = int(d.argmin()); return (float(s.N.h[K[i]]), float(d[i]), K[i]) if d[i] <= r else None
    def draw(s, R, q, u=None): u = R.random() if u is None else u; v = u * 10 - .5; i = min(8, max(0, int(math.floor(v)))); f = min(1, max(0, v - i)); return q[i] + (q[i + 1] - q[i]) * f
    def block(s, free, drawn):
        """free: ground of one block without streets, shut grounds and mapped buildings (a margin round them included) -> [(height, outline, node)]"""
        out = []; K = s.nodes(free, drawn); X = s.N.a[K][:, :2] if len(K) else np.zeros((0, 2))
        if not len(K) or (s.N.h[K] > s.p["high"]).sum() == 0: return out
        x, y = free.representative_point().coords[0]; R = random.Random(f"{round(x)}/{round(y)}"); left = free
        for turn in range(4):
            todo = left if turn == 0 else left.buffer(-s.p["back"] / 2, join_style="mitre").buffer(-.01)
            new = []
            for p in polys(todo):
                if p.area >= s.p["min" if turn == 0 else "min2"]: new += s.ring(p, K, X, R, turn)
            if not new: break
            out += new; left = cut(left, shapely.union_all([g for _, g, _ in new]).buffer(.4 if turn == 0 else .8, join_style="mitre"))
        return out
    def ring(s, p, K, X, R, turn):
        q = shapely.geometry.polygon.orient(p.simplify(.8)); placed = []; taken = shapely.Polygon(); E = []
        for r in [q.exterior] + ([h for h in q.interiors] if turn == 0 else []):
            c = list(r.coords); E += [(a, b) for a, b in zip(c, c[1:]) if math.dist(a, b) >= 4]
        def street(a, b): m = shapely.Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); i = s.land.ft.query(m, predicate="dwithin", distance=24); return min(((s.land.front[k][0].distance(m) - s.land.front[k][1] / 2, s.land.front[k][2]) for k in i), default=(99, False))
        reach, least, high = s.p["reach" if turn == 0 else "reach2"], s.p["min" if turn == 0 else "min2"], s.p["high"]
        st = {e: street(*e) if turn == 0 else (99, False) for e in E}; near = {e: st[e][0] < 4 for e in E}; way = {e: not near[e] and turn == 0 and s.land.lanes.distance(shapely.Point((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2)) < 2 for e in E}
        E.sort(key=lambda e: (-(near[e] and not st[e][1]), -near[e], -way[e], -round(math.dist(*e))))
        prep = p.buffer(.02); shapely.prepare(prep)
        for a, b in E:
            L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, ny = -uy, ux  # inwards: the ring runs anticlockwise
            back = s.draw(R, STAT["kerb"][st[(a, b)][1]], s.p["k0"] + s.p["k1"] * R.random()) - st[(a, b)][0] if near[(a, b)] else (.3 if way[(a, b)] else 0.); back = min(max(0., back), 4.) * (turn == 0); dd = R.random(); t = 0.3 if turn == 0 else 0.; free = cut(p, taken)
            while t < L - 2.5:
                look = s.at(a[0] + ux * (t + 4) + nx * (back + 6), a[1] + uy * (t + 4) + ny * (back + 6), K, X, reach)
                if not look or look[0] < high: t += 2.; continue
                k = CLASS(look[0]); w = s.draw(R, STAT["front"][k]); w = min(w, 34.); d = s.draw(R, STAT["depth"][k], min(.95, max(.05, dd + R.uniform(-.06, .06))))
                if L - t - w < 6: w = L - t if L - t < s.p["wide"] * w else (L - t) / 2
                if w < 3.5: break
                mx, my = a[0] + ux * (t + w / 2), a[1] + uy * (t + w / 2); ray = shapely.LineString([(mx + nx * (back + .05), my + ny * (back + .05)), (mx + nx * 80, my + ny * 80)]).intersection(free); ray = min(getattr(ray, "geoms", [ray]), key=lambda g: g.distance(shapely.Point(mx, my)), default=None) if not ray.is_empty else None
                room = ray.length if ray is not None and ray.distance(shapely.Point(mx, my)) < back + 1.5 else 0
                if room < 5: t += 2.; continue
                d = room if room < 1.35 * d or room < 13 else min(d, (room - s.p["back"]) / 2) if room < 2 * d + s.p["back"] and room - d - s.p["back"] < 7 else d
                c = [(a[0] + ux * (t + e) + nx * f, a[1] + uy * (t + e) + ny * f) for e, f in ((0, back), (w, back), (w, back + d), (0, back + d))]; g = shapely.Polygon(c); g2 = g.intersection(free)
                if not prep.contains(g2): g2 = g2.buffer(-.5, join_style="mitre").buffer(.5, join_style="mitre")
                g2 = max(polys(g2), key=lambda q: q.area, default=None)
                if g2 is None or g2.area < least or g2.area < s.p["keep"] * g.area and g2.area < 90: t += 2.; continue
                z = s.height(g2, K, X, reach + 1, high)
                if z is None: t += 3.; continue
                g2 = shapely.Polygon(g2.exterior).simplify(.5); placed.append((z[0], g2, z[1])); free = cut(free, g2.buffer(.02)); taken = taken.union(g2)
                t += w + (0. if R.random() < 1 - math.sqrt(1 - .92 * STAT["attached"][k]) else s.draw(R, STAT["gap"]))  # attached: on one side at least
        return placed
    def height(s, g, K, X, reach, high):
        """a plot is a house when the nodes on it are, or, with none on it, the nearest one that stands on free ground"""
        i = [k for k in s.N.t.query(g.buffer(.5), predicate="contains") if k in K]; h = s.N.h[i] if len(i) else []
        if len(h):
            if (h > high).mean() < .5: return None
            hi = h[h > high]; m = float(np.median(hi)); return m, i[int(np.argmin(abs(h - m)))]
        c = g.centroid; z = s.at(c.x, c.y, K, X, reach)
        return (z[0], z[2]) if z and z[0] > high else None


# ---------- what real outlines look like
def fronts(G, H, land):
    """of every outline within 12 m of a carriageway: frontage, depth, distance to it, height, distance to the next house, area"""
    G = np.array(G, object); t = STRtree(G); out = []
    for n, (g, h) in enumerate(zip(G, H)):
        if g.area < 25 or h is None or h < 2.5: continue
        i = land.ft.query(g, predicate="dwithin", distance=24)
        if not len(i): continue
        k = min(i, key=lambda k: land.front[k][0].distance(g) - land.front[k][1] / 2); l, w, al = land.front[k]; d = l.distance(g) - w / 2
        if d > 12: continue
        (ax, ay), (bx, by) = l.coords; L = l.length; ux, uy = (bx - ax) / L, (by - ay) / L; q = shapely.get_coordinates(g); s, v = np.ptp(q @ [ux, uy]), np.ptp(q @ [-uy, ux]); m = [j for j in t.query(g, predicate="dwithin", distance=12) if j != n and G[j].area > 25]
        out.append((s, v, d, h, min([G[j].distance(g) for j in m], default=99.), g.area, g.area / max(1, s * v), al))
    return np.array(out).reshape(-1, 8)
def learn(q):
    """quantiles 5, 15, ... 95 %"""
    z = lambda x: [round(float(v), 2) for v in np.percentile(x, range(5, 100, 10))]; box = q[:, 6] > .7; k = np.digitize(q[:, 3], (12, 22)); near = q[:, 2] < 8
    return dict(front=[z(q[box & near & (k == c), 0]) for c in range(3)], depth=[z(q[box & near & (k == c), 1]) for c in range(3)], kerb=[z(np.maximum(q[near & (q[:, 7] == c), 2], 0)) if (near & (q[:, 7] == c)).sum() > 20 else None for c in (0, 1)], gap=z(q[(q[:, 4] > .5) & (q[:, 4] < 6), 4]), attached=[round(float((q[k == c, 4] < .5).mean()), 2) for c in range(3)], n=[int((k == c).sum()) for c in range(3)])


def blocks(land, area): return [p for p in polys(shapely.make_valid(cut(area, shapely.union_all([land.road, land.lanes, land.deck, land.shut, land.hills])))) if p.area > 60]
def seen(g, drawn, dt): i = dt.query(g); return shapely.union_all([drawn[k].buffer(1) for k in i]) if len(i) else shapely.Polygon()


def generate(N, land, area, drawn, stat, par=None):
    dt = STRtree(drawn); r = Rows(N, land, stat, par); out = []
    for b in blocks(land, area):
        f = cut(b, seen(b, drawn, dt)).buffer(-.4).buffer(.4)
        for p in polys(f):
            if p.area >= 45: out += r.block(p, drawn)
    return out


def measure(bl, G, H, land):
    """the same figures for real and for generated houses in the same blocks"""
    if not G: return {}
    U = shapely.union_all(bl); t = STRtree(G); u = shapely.union_all(G).intersection(U); q = fronts(G, H, land); a = np.array([g.area for g in G]); h = np.array(H); o = np.argsort(h); c = np.cumsum(a[o]) / a.sum(); hq = [round(float(h[o][np.searchsorted(c, p)]), 1) for p in (.1, .25, .5, .75, .9)]
    fr = q[q[:, 2] < 8] if len(q) else q; pts, ray = [], []
    for k in land.ft.query(U.buffer(9), predicate="intersects"):  # share of the street front with a house within 8 m of the carriageway, every 4 m
        l, w, _ = land.front[k]; (ax, ay), (bx, by) = l.coords; n = max(1, int(l.length / 4)); nx, ny = -(by - ay) / l.length, (bx - ax) / l.length
        for i in range(n):
            f = (i + .5) / n; x, y = ax + (bx - ax) * f, ay + (by - ay) * f
            for s in (-1, 1): pts.append((x + s * nx * (w / 2 + 6), y + s * ny * (w / 2 + 6))); ray.append([(x + s * nx * w / 2, y + s * ny * w / 2), (x + s * nx * (w / 2 + 8), y + s * ny * (w / 2 + 8))])
    shapely.prepare(U); ok = shapely.contains(U, shapely.points(pts)); ray = shapely.linestrings(np.array(ray)[ok]); tot = len(ray); side = len(np.unique(t.query(ray, predicate="intersects")[0]))
    f5 = lambda x: [round(float(v), 1) for v in np.percentile(x, (10, 25, 50, 75, 90))] if len(x) else []
    return dict(houses=len(G), built_share=round(u.area / U.area, 3), height_area_weighted=hq, mean_height=round(float((a * h).sum() / a.sum()), 1), kerb=f5(fr[:, 2]), frontage=f5(fr[:, 0]), depth=f5(fr[:, 1]), area=f5(a), per_100_m_front=round(100 * len(fr) / max(1, tot * 4), 2), front_built=round(side / max(1, tot), 2), attached=round(float((fr[:, 4] < .5).mean()), 2) if len(fr) else 0)


def validate(N, A, W, roads, T, par=None, only=None):
    """hides the real outlines of whole blocks and draws them again from the DSM alone"""
    import pickle
    rep = {}; ob = [(g, t) for _, t, g in A if "building" in t and t["building"] not in P.NOT_SOLID and "construction" not in t["building"] and g.area >= 15]
    tp = [(poly(P.rings(b)), b[0] / 10) for b in T["buildings"][:N_ENTRIES]]
    for name, box, src in (("永和 (OSM)", shapely.box(868, Y0, 4924, 1890), "osm"), ("萬華 (city model and OSM, drawn today)", shapely.box(200, 1500, 2700, 4300), "drawn"), ("大安 (city model and OSM, drawn today)", shapely.box(4000, 700, 6600, 3400), "drawn")):
        if only and only not in name: continue
        land = Land(roads, A, W, N, box); G = [g for g, _ in ob] if src == "osm" else [g for g, _ in tp]; H = [None] * len(G) if src == "osm" else [h for _, h in tp]; k = STRtree(G).query(box); G = [G[i] for i in k]; H = [H[i] for i in k]; dt = STRtree(G); g15 = [g.buffer(1.5) for g in G]; bt = STRtree(g15); sel = []
        for b in blocks(land, box):
            n = N.within(b); n = n[N.h[n] > 6]
            if not 1500 < b.area < 60000 or len(n) < 3: continue
            i = np.unique(bt.query(N.p[n], predicate="within")[0]); 
            if len(i) >= .88 * len(n) and not any(G[q].intersection(b).area < .6 * G[q].area for q in dt.query(b) if G[q].intersection(b).area > 40): sel.append(b)
        real, rh = [], []
        for b in sel:
            for q in dt.query(b):
                if G[q].intersection(b).area > .5 * G[q].area:
                    m = N.within(G[q]); h = H[q] if H[q] is not None else float(np.median(N.h[m])) if len(m) else None
                    if h is None: c = G[q].centroid; m = N.t.query(c.buffer(15), predicate="contains"); m = [z for z in m if N.h[z] > 5]; h = float(N.h[min(m, key=lambda z: N.p[z].distance(c))]) if m else None
                    if h and h >= 2.5: real.append(G[q]); rh.append(h)
        gen = []; r = Rows(N, land, Counter(), par)
        for b in sel: gen += [q for p in polys(b) for q in r.block(p, [])]
        gg, gh = [g for _, g, _ in gen], [h for h, _, _ in gen]; ru, gu = shapely.union_all(real), shapely.union_all(gg)
        rep[name] = dict(blocks=len(sel), hectares=round(sum(b.area for b in sel) / 1e4, 1), real=measure(sel, real, rh, land), generated=measure(sel, gg, gh, land), generated_area_on_a_real_building=round(gu.intersection(ru).area / max(1, gu.area), 2), real_area_covered=round(gu.intersection(ru).area / max(1, ru.area), 2), chance=round(ru.area / sum(b.area for b in sel), 2))
        rep[name]["_g"] = (sel, real, rh, gg, gh)
    return rep


# ---------- main
def load(a):
    if a.cache and os.path.exists(a.cache): return pickle.load(open(a.cache, "rb"))
    q = (dem(a.dem), *osm(a.pbf))
    if a.cache: pickle.dump(q, open(a.cache, "wb"))
    return q


def tpe3d(src, old):
    """the city model south of Y 0; what crosses it is cut there, the old map holds the rest"""
    from pyproj import Transformer
    import glob
    T = Transformer.from_crs("EPSG:4326", "EPSG:3826", always_xy=True); best = {}
    for f in sorted(glob.glob(src + "/*.json")):
        for ft in json.load(open(f))["features"]:
            if ft["geometry"]["type"] != "Polygon": continue
            r = np.array(ft["geometry"]["coordinates"][0])[:, :2]; x, y = T.transform(r[:, 0], r[:, 1]); x = x - E0; y = y - N0
            if x.max() < 0 or x.min() > SX or y.min() > 0 or y.max() < Y0: continue
            k = (round(x.mean() + E0), round(y.mean() + N0)); h = ft["properties"].get("height")  # same centre twice: the higher one
            if k not in best or (h or 0) > (best[k][0] or 0): best[k] = (h, np.c_[x, y])
    return [(float(h or 3), p, None) for h, r in best.values() if len(r) >= 4 for p in polys(shapely.Polygon(r).buffer(0).intersection(STRIP)) if p.area > 4]


SAY = {"tpe3d": "south strip: tpe3d", "tag": "south strip: OSM height", "levels": "south strip: OSM storeys, 3.2 m each + 2", "dsm": "south strip: DSM - DTM, 20 m nodes", "parts": "south strip: OSM building:part, height or storeys",
       "dsm tower": "south strip: tower shape and height from DSM - DTM, 20 m nodes", "guess": "south strip: a guess: the neighbours\x27 height", "over": "south strip: OSM outline over the edge Y 0, height of its other half",
       "mr": "永和/中和: outline read from aerial pictures by a machine (doi:10.5281/zenodo.8174931, CC BY 4.0), DSM - DTM", "mr near": "永和/中和: outline read from aerial pictures by a machine (doi:10.5281/zenodo.8174931, CC BY 4.0), height of the nearest 20 m node",
       "made": "永和/中和: GENERATED row of houses, a GUESS: only the height (DSM - DTM, nearest 20 m node) is measured"}


def civic_of(f):
    """grounds and outlines that institution models will fill: tools/blender/civic (built ones) and the list of what is planned"""
    out = []
    if os.path.exists("data/civic/index.json"):
        import build_civic as BC
        from civic.claims import outlines
        ok = {q["slug"] for q in json.load(open("data/civic/index.json"))["items"].values() if q["status"] == "ready"}
        for r, _ in BC.records(ok): out += [poly(q).buffer(.5) for q, _ in outlines({**r, "claims": None})]
    if f:
        for i in json.load(open(f))["items"]: out += [poly(r) for r in i.get("ground") or []] + [poly(r) for o in (i.get("outlines") or {}).values() for r in o]
    return [g for g in out if g.area > 1 and g.bounds[1] < 1900]


def south(N, A, land, src, stat):
    """tpe3d and OSM in the strip, by prep_area_base.py -> [source, height, outline, id]"""
    zb = N.a; dtm = zb[:, :3]; dsm = np.c_[zb[:, :2], zb[:, 2] + zb[:, 3]]; B = []; over = []
    for i, t, g in A:
        if "building" not in t or not g.intersects(STRIP): continue
        q = g.intersection(STRIP)
        if g.bounds[3] > 0:
            if q.area > 15 and t["building"] not in P.NOT_SOLID: over.append((i, t, q, g))
        elif not (t["building"] == "construction" or "construction" in t): B.append((i, t, g))
    parts = [(i, t, g) for i, t, g in A if "building:part" in t]; wood = [(i, t, g) for i, t, g in A if t.get("natural") in ("wood", "scrub") or t.get("landuse") == "forest"]; tp = tpe3d(src, None)
    P.load_tpe3d = lambda src: tp; P.load_osm = lambda pbf: (B, parts, wood); P.NEW = STRIP; P.FIX, P.TERRACES = {}, set(); keep = P.entry; P.entry = lambda h, r: (h, shapely.Polygon(r).buffer(0))
    TP, drop, why, out, _, _, st = P.buildings(dtm, dsm, None, None, None, None); P.entry = keep; stat.update({"strip, " + k: v for k, v in st.items()}); stat["strip, tpe3d replaced or gone"] += int(drop.sum())
    return [("tpe3d", h, g, "") for k, (h, g, _) in enumerate(TP) if not drop[k]] + [(s, h, g, w) for s, w, (h, g) in out], over


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); [ap.add_argument(k) for k in ("dem", "tpe3d", "pbf", "machine")]
    for k in ("civic", "cache", "report", "terrain"): ap.add_argument("--" + k)
    ap.add_argument("--out", default="data_add/buildings.json"); ap.add_argument("--osm", default="data/taipei_osm.json"); ap.add_argument("--append", action="store_true"); ap.add_argument("--validate", action="store_true"); a = ap.parse_args(); t0 = time.time()
    a4, A, W = load(a); N = Nodes(a4); T = json.load(open("data/taipei.json")); old = T["buildings"][:N_ENTRIES]; assert len(old) == N_ENTRIES; global STAT
    roads = json.load(open(a.osm)); mine = not roads.get("alleys")
    if mine: roads["alleys"] = own_alleys(A, W); print("no alleys in", a.osm, "- own cut:", len(roads["alleys"]))
    ter = json.load(open(a.terrain or "data/taipei.json")); roads["mask"] = np.frombuffer(base64.b64decode(ter["mask"]), "u1").reshape(ter["ny"], ter["nx"]), ter.get("y0", 0)
    land = Land(roads, A, W, N); gd = land.gd; yh = shapely.box(868, 0, 4924, 1890); stat = Counter(); rep = {}
    L = [g for _, t, g in A if "building" in t and t["building"] not in P.NOT_SOLID and yh.contains(g.centroid)]
    def dsm_h(g): k = N.within(g.buffer(1)); return float(np.median(N.h[k])) if len(k) else None
    STAT = learn(fronts(L, [dsm_h(g) for g in L], land)); print("real outlines", STAT, flush=True)
    if a.validate:
        r = validate(N, A, W, roads, T)
        for k, v in r.items(): v.pop("_g"); print(k, {q: w for q, w in v.items() if q not in ("real", "generated")}); [print("   ", q, v["real"][q], v["generated"][q]) for q in v["real"]]
        if a.report: json.dump(r, open(a.report, "w"), ensure_ascii=False, indent=1)
        return
    # ---- what is drawn today
    civic = civic_of(a.civic); cv = STRtree(civic); lm = [poly(F.dm(l["p"])) for l in roads["landmarks"] if len(l["p"]) > 5]; lt = STRtree(lm)
    D = [poly(P.rings(b)) for b in old]; DH = [b[0] / 10 for b in old]; EX = json.load(open("data/street_facts/extra_buildings.json"))["buildings"]; D += [poly(b["ring"]) for b in EX]; DH += [b["h"] for b in EX]
    k = [i for i, g in enumerate(D) if g.area > 0 and g.bounds[1] < 2000]; D = [D[i] for i in k]; DH = [DH[i] for i in k]; dt = STRtree(D)
    # ---- buildings drawn today that stand on a lane: the clearance of build_tile.py pushes corners only
    lanes = STRtree([gd.line[k].buffer(gd.seg[k][2] / 2) for k in range(gd.n_road, len(gd.seg))]); cuts = {}
    for key, g in [(f"tp:{i}", poly(P.rings(b))) for i, b in enumerate(old)] + [(b["id"], poly(b["ring"])) for b in EX]:
        q = lanes.query(g) if g.area else []
        if not len(q) or (u := shapely.union_all(lanes.geometries[q])).intersection(g).area < .5: continue
        stat["drawn before, on a lane"] += 1; v = gd.cleared(list(g.exterior.coords)[:-1])
        if v and shapely.Polygon(v).buffer(0).intersection(u).area < 1: continue
        r = gd.roads(g); c = [F.ring_of(p, False) for p in sorted(F.pieces(cut(g, r), r), key=lambda p: -p.area) if p.area > 25]; cuts[key] = [[list(p) for p in q] for q in c if q]
    cuts = {k: v for k, v in cuts.items() if v}; stat["drawn before, cut back or cut in two (data/street_facts/lane_cuts.json)"] = len(cuts)
    json.dump({"note": "Written by tools/fill_yonghe.py: buildings of data/taipei.json (tp:<index>) and extra_buildings.json that stood on a lane of 永和 after the corners were cleared; tools/blender/build_tile.py draws these rings instead, metres", "buildings": cuts}, open("data/street_facts/lane_cuts.json", "w"), ensure_ascii=False, separators=(",", ":"))
    # ---- 1 and 2: the strip
    S, over = south(N, A, land, a.tpe3d, stat)
    for i, t, q, g in over:
        j = max(dt.query(g), key=lambda j: D[j].intersection(g).area, default=None)
        if j is not None and D[j].intersection(g).area > .2 * (g.area - q.area): S.append(("over", DH[j], q, i))
        else:
            h, s = P.mass_height((i, t, g), P.Dsm(N.a[:, :3], np.c_[N.a[:, :2], N.a[:, 2] + N.a[:, 3]]), False)
            if h: S.append((s, h, q, i))
    E = []; used = []  # [source, height, outline]
    def shutby(g): return any(civic[k].intersection(g).area > .5 * g.area for k in cv.query(g))
    def add(s, h, g, whole=False):
        """cut off the carriageways and what is there already, into clean pieces"""
        near = [x for x in used_at(g)]; r = gd.roads(g); hit = r.intersection(g).area
        if whole and hit < .02 * g.area and not near: L = [g]
        else: keep = shapely.union_all([r, *[x.buffer(.1) for x in near]]); L = F.pieces(cut(g, keep), keep)
        if hit > .5: stat["overlaps a carriageway: cut back" if sum(p.area for p in L) > .6 * g.area else "overlaps a carriageway: less than 60 % left"] += 1
        n = 0
        for p in L:
            if p.area < (15 if s != "made" else 30): continue
            if whole and p is g: b = P.entry(h, list(p.exterior.coords)[:-1]); c = b and P.rings(b)
            else: c = F.ring_of(p, False)
            if not c: continue
            v = gd.cleared(c); v = v and shapely.Polygon(v)
            if not v or not v.is_valid or (s != "tpe3d" and not .5 < v.area / p.area < 1.6): stat[f"{s}: would be pushed out of shape by the road clearance"] += 1; continue
            if s != "tpe3d" and gd.roads(v).buffer(-.5).intersection(v).area > 1: stat[f"{s}: the road clearance would push it onto the next lane"] += 1; continue
            m = np.mean(c, axis=0)
            if lt.query(shapely.Point(m), predicate="within").size: stat["in a landmark"] += 1; continue
            if any(abs(v / 700 - round(v / 700)) < 1e-6 for v in m): c = [(round(x + .1, 1), round(y + .1, 1)) for x, y in c]  # on the line between two tiles both would draw it
            E.append((s, h, c)); q = poly(c); used.append(q); cells_add(q, len(used) - 1); n += 1
        return n
    grid = {}
    def keys(g): x0, y0, x1, y1 = g.bounds; return [(i, j) for i in range(int(x0 // 50), int(x1 // 50) + 1) for j in range(int(y0 // 50), int(y1 // 50) + 1)]
    def cells_add(g, n): [grid.setdefault(k, set()).add(n) for k in keys(g)]
    def used_at(g): return [used[n] for n in sorted(set().union(*(grid.get(k, set()) for k in keys(g)))) if used[n].intersects(g) and used[n].intersection(g).area > .3] + ([D[j] for j in dt.query(g) if D[j].intersection(g).area > .3])
    order = list(SAY)
    for s, h, g, i in sorted(S, key=lambda q: order.index(q[0])):
        if shutby(g): stat["left to an institution model"] += 1; continue
        if s != "tpe3d" and gd.under(g) > .3: stat["under a road deck"] += 1; continue
        if s == "tpe3d": E_ = add(s, h, g, True)
        else: add(s, h, g)
    print("strip", len(E), Counter(s for s, *_ in E), round(time.time() - t0), "s", flush=True)
    # ---- 3: machine-read outlines, New Taipei side
    nt = shapely.union_all([g for _, t, g in A if t.get("boundary") == "administrative" and t.get("name") in ("永和區", "中和區", "新店區")]).intersection(shapely.box(0, Y0, SX, 1900)); shapely.prepare(nt)
    drawn = D + used; M = [(i, shapely.Polygon(np.array(r).reshape(-1, 2)).buffer(0), None) for i, r in json.load(open(a.machine))["outlines"]]; M = [m for m in M if nt.contains(m[1].centroid)]; stat["machine-read: outlines looked at"] = len(M)
    for h, g, i, s in machine_read(M, N, land, drawn + civic, civic, stat, rep):
        if h >= 2.5: add("mr" if s == "dsm" else "mr near", h, g)
    print("machine-read", Counter(s for s, *_ in E if s[:2] == "mr"), rep["shift"], round(time.time() - t0), "s", flush=True)
    # ---- 4: generated rows
    known = [g for _, t, g in A if "building" in t]; made = generate(N, land, nt, D + used + civic + lm + known, stat); print("generated", len(made), flush=True)
    for h, g, n in made: add("made", h, g)
    E.sort(key=lambda e: order.index(e[0])); n = Counter(e[0] for e in E); new = [[int(round(h * 10))] + [int(v) if float(v).is_integer() else round(float(v), 1) for q in c for v in q] for _, h, c in E]; rows = [[n[s], SAY[s]] for s in order if n[s]]
    print("\n".join(f"{v:6d}  {k}" for k, v in sorted(stat.items()))); print("entries", len(new), rows)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump({"note": "Written by tools/fill_yonghe.py: append \"buildings\" to those of data/taipei.json (its first " + str(N_ENTRIES) + " entries stay) and \"bsrc\" to its rows. [height dm, x, y, ...] metres", "after": N_ENTRIES, "bsrc": rows, "buildings": new}, open(a.out, "w"), ensure_ascii=False, separators=(",", ":"))
    if a.report: json.dump(dict(stat=stat, learned=STAT, own_alleys=mine, **rep), open(a.report, "w"), ensure_ascii=False, indent=1)
    if a.append:
        i = c = 0
        while c < N_ENTRIES: c += T["bsrc"][i][0]; i += 1
        T["buildings"] = old + new; T["bsrc"] = T["bsrc"][:i] + rows; json.dump(T, open("data/taipei.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("wrote", a.out, os.path.getsize(a.out) // 1024, "KB", round(time.time() - t0), "s")


if __name__ == "__main__": main()
