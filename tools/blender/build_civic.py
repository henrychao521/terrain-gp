"""Schools and public institutions, modelled one by one: models/taipei/civic/c_<i>_<j>.gltf beside the scenery tiles. How to add one: civic/README.md.

  python3 tools/blender/build_civic.py list                          every record, its tile and triangle counts (no Blender)
  python3 tools/blender/build_civic.py prep --dump DIR               which ordinary buildings are replaced, colliders, lists, letters
  python3 tools/blender/build_civic.py tiles [t_3_5 ...] [--jobs 2]  build the glTF tiles (all, or those named)
  python3 tools/blender/build_civic.py look <slug> [--out DIR]       one institution alone, near and far mesh, as a contact sheet
  python3 tools/blender/build_civic.py game <slug> [--weather overcast] [--quality high]   its "poses" in the game itself (headless Chrome), as a contact sheet

prep writes data/civic/claims.json (build_tile.py leaves those buildings out), data/civic/index.json (what is where), models/taipei/civic/index.json (what
game.js reads) and the "civic" list of models/taipei/footprints.json. A record whose model fails, or whose status is not "ready", is left out everywhere:
the ordinary buildings stay. The geometry comes from civic/ and is pure Python; Blender only bakes the ambient occlusion and writes the files.
"""
import glob, importlib, importlib.util, json, math, os, subprocess, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from civic import claims, core
from civic.core import REPO, TILE, Ground, Kit, Mesh, Outline, ccw, centre, grow

D, OUT = os.path.join(REPO, 'data/civic'), os.path.join(REPO, 'models/taipei/civic'); FOOT = os.path.join(REPO, 'models/taipei/footprints.json'); GLYPHS = os.path.join(D, 'glyphs.json')
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender'); FONT = os.environ.get('TGP_CIVIC_FONT', os.path.expanduser('~/tgp-civic-fonts/NotoSerifTC.ttf')); COLS, ROWS, PX = 21, 10, 48
SMALL = 'small'  # "group": "small" in a record: its near mesh is drawn together with the other small ones of the tile (police boxes, fire stations, metro entrances)
load = lambda p, d=None: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d
def save(p, o, **k): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, **k) + '\n')

# ---------- records and their builders
def records(only=None):
    """[(record, builder's module name), ...]. data/civic/own/<slug>.json: one record or {"items": [...]}, built by civic/models/<"model" or slug>.py;
    data/civic/<any name>.json with a "kind": {"kind": "school", "items": [...]}, built by civic/kit_<kind>.py"""
    R = []
    for f in sorted(glob.glob(os.path.join(D, 'own', '*.json'))): q = load(f); R += [(r, 'civic.models.' + (r.get('model') or r['slug'])) for r in (q['items'] if 'items' in q else [q])]
    for f in sorted(glob.glob(os.path.join(D, '*.json'))):
        q = load(f)
        if isinstance(q, dict) and 'kind' in q and 'items' in q: R += [(r, 'civic.kit_' + (r.get('kit') or q['kind'])) for r in q['items']]
    seen = {}
    for r, _ in R:
        if r['slug'] in seen or r['slug'] == SMALL: raise SystemExit(f"two records are called {r['slug']}")
        seen[r['slug']] = 1
    return [q for q in R if only is None or q[0]['slug'] in only]
def spot(rec):
    """the one point that decides the tile: "at", else the middle of the main outline, else of all parts"""
    if rec.get('at'): return tuple(rec['at'])
    if rec.get('ring'): return centre(ccw(rec['ring']))
    P = [(centre(ccw(p['ring'])), abs(core.area(p['ring']))) for p in rec['parts']]; t = sum(a for _, a in P); return (sum(c[0] * a for c, a in P) / t, sum(c[1] * a for c, a in P) / t)
def tile_of(rec): x, y = spot(rec); return f't_{int(x // TILE)}_{int(y // TILE)}'
_G = None
def ground():
    global _G; _G = _G or Ground(); return _G
def glyph_uv(): s = (load(GLYPHS) or {}).get('chars', ''); return {c: ((i % COLS + 0.03) / COLS, 1 - (i // COLS + 0.97) / ROWS, (i % COLS + 0.97) / COLS, 1 - (i // COLS + 0.03) / ROWS) for i, c in enumerate(s)}  # left, bottom, right, top
def make(rec, mod): k = Kit(rec, Outline.of(rec), ground(), glyph_uv()); importlib.import_module(mod).build(k, rec, k.o); core.settle(k.near); return k

# ---------- prep: lists, claims, colliders, letters
def letters(recs):
    """one picture for all lettering; characters are only ever added at the end, so tiles built earlier keep their letters"""
    old = (load(GLYPHS) or {}).get('chars', ''); new = old + ''.join(sorted({c for r in recs for t in r.get('text') or [] for c in t['v'] if c != ' '} - set(old))); png = os.path.join(OUT, 'text.webp')
    if not new or new == old and os.path.exists(png): return
    if len(new) > COLS * ROWS: raise SystemExit(f'{len(new)} different characters, room for {COLS * ROWS}')
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(FONT, PX - 4)
    try: f.set_variation_by_axes([700])
    except OSError: pass  # not a variable font
    im = Image.new('L', (COLS * PX, ROWS * PX), 0); d = ImageDraw.Draw(im)
    for i, c in enumerate(new): d.text(((i % COLS + 0.5) * PX, (i // COLS + 0.5) * PX), c, font=f, fill=255, anchor='mm')
    os.makedirs(OUT, exist_ok=True); im.save(png, quality=80); save(GLYPHS, {'note': 'Noto Serif TC (SIL Open Font License); written by build_civic.py prep. The order is the place in models/taipei/civic/text.webp', 'chars': new})
def scenery(C, O):
    """{scenery tile: keys and landmark names that have to be missing in it}. A building is drawn by the tile its centre lies in, a group of landmark parts by that of all their corners (build_tile.py)"""
    T = {}; tile = lambda x, y: f't_{int(x // TILE)}_{int(y // TILE)}'
    for k, c in C['buildings'].items(): [T.setdefault(t, []).append(k) for t in (c.get('t') or tile(*c['c']), c.get('t2')) if t]
    for k in C['landmarks']:
        P = [[(l['p'][i] / 10, l['p'][i + 1] / 10) for i in range(0, len(l['p']), 2)] for l in O['landmarks']]; hit = [p for p, l in zip(P, O['landmarks']) if (core.pip(*map(float, k[1:].split(',')), p) if k[0] == '@' else k == l['n'])]
        if not hit: raise SystemExit(f'no landmark {k} in data/taipei_osm.json')
        q = [v for p in hit for v in p]; T.setdefault(tile(sum(v[0] for v in q) / len(q), sum(v[1] for v in q) / len(q)), []).append(k)
    return {t: sorted(v) for t, v in sorted(T.items())}
def prep(dump):
    B, nt = claims.load_dumps(dump); have = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(REPO, 'models/taipei/t_*.gltf'))}; got = {f[:-5] for f in os.listdir(dump) if f.startswith('t_') and f.endswith('.json')}
    if have - got: raise SystemExit(f'the dump lacks {len(have - got)} tiles, e.g. {sorted(have - got)[:4]}: run ~/tgp-civic-dump/make.sh or build_tile.py with TGP_DUMP')
    R = records(); letters([r for r, _ in R]); ok, index = [], {}
    for r, mod in R:
        q = index[r['id']] = {'slug': r['slug'], 'name': r['name'], 'built by': mod.replace('.', '/') + '.py', 'tile': tile_of(r), 'status': r.get('status', 'draft')}
        if q['status'] != 'ready': continue
        try: k = make(r, mod); k.near.bounds()[0]; k.far.bounds()[0]
        except Exception as e: q['status'] = f'failed: {type(e).__name__}: {e}'[:200]; print('FAILED', r['slug'], q['status']); continue
        b = k.near.bounds(); r['_top'] = b[5]; q.update(near=k.near.tris(), near_phone=k.near.tris(lite=True), far=k.far.tris(), top=round(b[5], 2)); ok.append((r, k))
    C, near = claims.find([r for r, _ in ok], B); save(os.path.join(D, 'claims.json'), C, indent=1); O = json.load(open(os.path.join(REPO, 'data/taipei_osm.json')))
    for s, v in near.items(): print('  beside', s, 'left standing (share inside):', v[:8])
    foot = json.load(open(FOOT)); foot['civic'] = []; tiles, walls = {}, {}; r2 = lambda v: round(v, 2)
    for r, k in ok:
        q = index[r['id']]; mine = [key for key, c in C['buildings'].items() if c['slug'] == r['slug']]; q['replaces'] = len(mine); col = claims.colliders(r, B, O, k.solids); foot['civic'] += col; q['colliders'] = len(col); b = k.near.bounds()
        wallc = max({f[0] for f in k.far.f}, key=lambda c: (sum(1 for f in k.far.f if f[0] == c), c))  # the commonest colour of the far mesh
        it = {'s': r['slug'], 'b': [r2(b[0]), r2(b[1]), r2(b[3]), r2(b[4])], 'z': r2(k.z0), 'h': r2(core.val(r, 'eave', b[5])), 'c': wallc, 'o': [[r2(v) for p in ring for v in p] for ring, _ in claims.outlines(r)]}
        if r.get('group') == SMALL: it['g'] = SMALL
        if core.val(r, 'near_times', None): it['k'] = core.val(r, 'near_times')
        tiles.setdefault(q['tile'], []).append(it)
    # the street fronts (street.js) of the buildings that are replaced
    for key, c in C['buildings'].items():
        ring = B[key][2]
        if not ring: continue
        for t in (c['t'], c.get('t2')):
            if t: walls.setdefault(t, []).extend([[r2(v) for v in (*p, *q)] for p, q in zip(ring, ring[1:] + ring[:1])])
    for t in list(walls):
        w = load(os.path.join(REPO, 'models/taipei', t + '.walls.json')) or {'walls': []}; E = {tuple(round(v * 20) for v in e) for e in walls[t]}
        hit = [i for i, q in enumerate(w['walls']) if any((round(q['a'][0] * 20) + a, round(q['a'][1] * 20) + b, round(q['b'][0] * 20) + c, round(q['b'][1] * 20) + d) in E for a in (0, 1, -1) for b in (0, 1, -1) for c in (0, 1, -1) for d in (0, 1, -1))]
        walls[t] = [[*w['walls'][i]['a'], *w['walls'][i]['b']] for i in hit]
        if not hit: del walls[t]
    save(os.path.join(OUT, 'index.json'), {'note': 'Written by tools/blender/build_civic.py prep. tiles: institutions per scenery tile (s slug, b box, z ground, h and o the plain box shown if the file does not load, k near distance times); walls: street fronts left out', 'tiles': dict(sorted(tiles.items())), 'walls': dict(sorted(walls.items()))}, separators=(',', ':'))
    save(os.path.join(D, 'index.json'), {'note': 'Written by tools/blender/build_civic.py prep; do not edit.', 'items': index}, indent=1)
    json.dump(foot, open(FOOT, 'w'), separators=(',', ':'))
    print(f"{len(ok)} of {len(R)} institutions ready in {len(tiles)} tiles; {len(C['buildings'])} buildings and {len(C['landmarks'])} landmarks replaced; {len(foot['civic'])} new colliders; {sum(map(len, walls.values()))} street fronts left out")
    sc = scenery(C, O); print('scenery tiles to rebuild with build_tile.py (buildings taken out):', ' '.join(sc) or 'none')

# ---------- inside Blender
def in_blender(argv):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    G = ground(); SX, SY = G.sx, G.sy; bpy.ops.wm.read_factory_settings(use_empty=True)
    N = 24; DIRS = [(math.sqrt((i + 0.5) / N) * math.cos(2.399963 * i), math.sqrt((i + 0.5) / N) * math.sin(2.399963 * i), math.sqrt(1 - (i + 0.5) / N)) for i in range(N)]  # the same cosine-weighted rays everywhere: no noise
    def tri(f):  # corner indices
        n = len(f); return [(0, i, i + 1) for i in range(1, n - 1)]
    def occluders(fs, z0, extra=()):
        V, P = [], []
        for pts in [[(p[0], p[1], p[2] + z0) for p in f[1]] for f in fs if f[4]] + list(extra): P += [tuple(len(V) + i for i in t) for t in tri(pts)]; V += pts
        return BVHTree.FromPolygons(V, P, all_triangles=True)
    def around(b, z0, outl):
        """the ordinary buildings near an institution. Not the ground: a wall has corners only at its foot and its top, so the dark at the foot would run up all of it, beside window rows that have none; the game's light already is darker from below"""
        q = []; x0, y0, x1, y1 = b[0] - 30, b[1] - 30, b[3] + 30, b[4] + 30
        F = load(FOOT)
        for t in F['tiles'].values():
            if t['x0'] > x1 or t['x1'] < x0 or t['y0'] > y1 or t['y1'] < y0: continue
            for e in t['b']:
                r = [(e[i] / 10, e[i + 1] / 10) for i in range(1, len(e), 2)]; c = centre(r) if len(r) > 2 and abs(core.area(r)) > 1 else r[0]
                if not (x0 < c[0] < x1 and y0 < c[1] < y1) or claims.share_in(ccw(r), [(grow(o, 0.8), []) for o, _ in outl]) > 0.3: continue
                z = G(*c); q += [[(*p, z - 1), (*n, z - 1), (*n, z + e[0] / 10), (*p, z + e[0] / 10)] for p, n in zip(r, r[1:] + r[:1])]
        return q
    def shade(fs, z0, tree, far=12.0):
        """ambient occlusion per corner, looked up a little inside the face; and how many faces look into the building"""
        out, wrong = [], 0
        for f in fs:
            P = [Vector((p[0], p[1], p[2] + z0)) for p in f[1]]; n = Vector((0, 0, 0))
            for i in range(1, len(P) - 1): n += (P[i] - P[0]).cross(P[i + 1] - P[0])
            if n.length < 1e-9: out.append([1.0] * len(P)); continue
            n.normalize(); m = sum(P, Vector()) / len(P); t = n.orthogonal().normalized(); s = n.cross(t); D3 = [t * a + s * b + n * c for a, b, c in DIRS]; A = []; back = 0
            for p in P:
                d = m - p; o = p + d * min(0.15, 1.0 / max(d.length, 1e-6)) + n * 0.03; k = 0
                for v in D3:
                    h = tree.ray_cast(o, v, far)
                    for _ in range(3):  # the back of a thin course or sill laid over this wall is not in the way
                        if h[0] is None or h[3] > 0.6 or h[1].dot(v) < 0.05: break
                        h = tree.ray_cast(h[0] + v * 0.004, v, far)
                    if h[0] is not None: k += 1; back += h[1].dot(v) > 0.05
                A.append(round(12 * (1 - k / N)) / 12)  # twelve steps: smaller files
            wrong += back > 0.85 * N * len(P); out.append(A)
        return out, wrong
    MATS = {}
    def mat(name):
        if name not in MATS:
            m = MATS[name] = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.15 if name == core.GLASS else 0.85; a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; m.node_tree.links.new(a.outputs['Color'], b.inputs['Base Color'])
        return MATS[name]
    def lin(c):
        """sRGB hex -> the linear vertex colour, a little greyer: the game's tone curve makes strong colours stronger (swatches in the overcast game: brick #8f4a3c came out #823a2c, the photo has #773d36)"""
        v = [((q / 12.92) if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4) for q in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))]; l = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; return tuple(l + (q - l) * 0.88 for q in v)
    def objects(tag, slug, fs, ao, z0):
        """one object per material; extras tell game.js what it is: c near | fine | far, s the institution"""
        by = {}
        for f, a in zip(fs, ao): by.setdefault((f[3], tag if tag == 'far' or f[4] else 'fine'), []).append((f, a))
        objs = []
        for (mt, tg), L in sorted(by.items()):
            V, P, C, U = [], [], [], []
            for f, a in L:
                col = lin(f[0]); P.append(tuple(range(len(V), len(V) + len(f[1])))); V += [(p[0] - SX / 2, p[1] - SY / 2, p[2] + z0) for p in f[1]]; C += [(*(v * x for v in col), 1.0) for x in a]; U += f[2] or [(0, 0)] * len(f[1])
            me = bpy.data.meshes.new(f'{tg}_{slug}_{mt}'); me.from_pydata(V, [], P); me.materials.append(mat(mt)); at = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); at.data.foreach_set('color', [v for q in C for v in q]); me.color_attributes.active_color = at
            if mt not in (core.FACADE, core.GLASS): uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [v for q in U for v in q])
            o = bpy.data.objects.new(me.name, me); o['c'] = tg; o['s'] = slug; bpy.context.scene.collection.objects.link(o); objs.append(o)
        return objs
    def institution(rec, mod):
        k = make(rec, mod); outl = claims.outlines(rec); env = around(k.near.bounds(), k.z0, outl)
        an, wn = shade(k.near.f, k.z0, occluders(k.near.f, k.z0, env)); af, wf = shade(k.far.f, k.z0, occluders(k.far.f, k.z0, env))
        if wn or wf: print(f"note: {rec['slug']}: {wn} near and {wf} far faces look into the building (corners the wrong way round, or hidden ones that could go)")
        return k, an, af
    if argv[0] == 'tile':
        t = argv[1]; ok = {q['slug'] for q in (load(os.path.join(D, 'index.json')) or {'items': {}})['items'].values() if q['status'] == 'ready'}; R = [q for q in records() if q[0]['slug'] in ok and tile_of(q[0]) == t]
        if not R: print('nothing in', t); return
        small = []
        for r, mod in R:
            k, an, af = institution(r, mod); objects('far', r['slug'], k.far.f, af, k.z0)
            if r.get('group') == SMALL: small.append((k, an))
            else: objects('near', r['slug'], k.near.f, an, k.z0)
        if small: objects('near', SMALL, [(f[0], [(p[0], p[1], p[2] + k.z0) for p in f[1]], *f[2:]) for k, _ in small for f in k.near.f], [a for _, an in small for a in an], 0.0)
        out = os.path.join(OUT, 'c' + t[1:] + '.gltf'); os.makedirs(OUT, exist_ok=True); bpy.ops.object.select_all(action='SELECT')
        # no normals in the file: every face is flat and game.js works them out (civic.js facets). 1.8 cm steps or finer over the widest mesh; twice that in the three fullest tiles, a sixteenth less to load
        bits = max(12, min(16, math.ceil(math.log2(max(max(o.dimensions) for o in bpy.context.scene.objects if o.type == 'MESH') / (0.036 if t in ('t_3_4', 't_3_5', 't_4_5') else 0.018)))))
        bpy.ops.export_scene.gltf(filepath=out, export_format='GLTF_SEPARATE', use_selection=True, export_yup=True, export_apply=True, export_extras=True, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=8,
                                  export_draco_position_quantization=bits, export_normals=False, export_draco_texcoord_quantization=12, export_draco_color_quantization=8, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
        with open(out, encoding='utf-8') as fh: j = json.load(fh)
        for m in j['meshes']: m.pop('name', None)  # the exporter indents and names everything; civic.js goes by the extras and the material names
        with open(out, 'w', encoding='utf-8') as fh: json.dump(j, fh, ensure_ascii=False, separators=(',', ':'))
        print('wrote', out, len(R), 'institutions', (os.path.getsize(out) + os.path.getsize(out[:-5] + '.bin')) // 1024, 'KB'); return
    # look: one institution under a plain sky
    slug, dst = argv[1], argv[2]; (rec, mod), = records({slug}); k, an, af = institution(rec, mod); b = k.near.bounds(); scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.samples = 12; scn.cycles.use_denoising = True; scn.cycles.max_bounces = 2
    scn.render.resolution_x, scn.render.resolution_y = 960, 540; scn.view_settings.view_transform = 'Standard'; w = scn.world = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.82, 0.95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.75
    N1, F1 = objects('near', slug, k.near.f, an, k.z0), objects('far', slug, k.far.f, af, k.z0)
    if core.TEXT in MATS: m = MATS[core.TEXT]; q = m.node_tree.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(os.path.join(OUT, 'text.webp')); q.image.colorspace_settings.name = 'Non-Color'; m.node_tree.links.new(q.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Alpha'])
    for n, m in MATS.items():
        if n.startswith('tile_'): q = m.node_tree.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(os.path.join(REPO, 'models/taipei/tex', n + '.webp')); m.node_tree.links.new(q.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    gm = bpy.data.meshes.new('g'); q = [(b[0] - 200, b[1] - 200), (b[3] + 200, b[1] - 200), (b[3] + 200, b[4] + 200), (b[0] - 200, b[4] + 200)]; zg = min(k.ground(x, y) for x, y in (k.o or [spot(rec)])) + k.z0 - 0.05; gm.from_pydata([(x - SX / 2, y - SY / 2, zg) for x, y in q], [], [(0, 1, 2, 3)]); g = bpy.data.materials.new('ground'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0.2, 0.2, 0.2, 1); gm.materials.append(g); scn.collection.objects.link(bpy.data.objects.new('g', gm))
    cx, cy, cz = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2, k.z0; size = max(b[3] - b[0], b[4] - b[1], b[5]); e = max(k.edges(), key=lambda f: f.L) if len(k.o) else None; az = math.radians(rec['az']) if 'az' in rec else math.atan2(e.n[0], e.n[1]) if e else 0.0  # compass bearing the front looks to
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 2.6; sun.angle = 0.02; so = bpy.data.objects.new('s', sun); so.rotation_euler = Vector((math.sin(az + 0.7), math.cos(az + 0.7), 0.9)).to_track_quat('Z', 'Y').to_euler(); scn.collection.objects.link(so)
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); scn.collection.objects.link(co); scn.camera = co; cam.clip_end = 5000; cam.sensor_width = 36
    def shoot(name, pos, to, fov, far=False):
        for o in N1: o.hide_render = far
        for o in F1: o.hide_render = not far
        co.location = (pos[0] - SX / 2, pos[1] - SY / 2, pos[2]); co.rotation_euler = (Vector(to) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); cam.angle = math.radians(fov); scn.render.filepath = os.path.join(dst, name + '.png'); bpy.ops.render.render(write_still=True)
    ring = lambda a, d, h: (cx + math.sin(a) * d, cy + math.cos(a) * d, cz + h); mid = (cx, cy, cz + b[5] * 0.42); views = [('1_front', ring(az, size * 1.15, b[5] * 0.45 + 2), mid, 55), ('2_oblique', ring(az + 0.75, size * 1.15, b[5] * 0.8 + 8), mid, 55), ('3_back', ring(az + math.pi - 0.6, size * 1.15, b[5] * 0.8 + 8), mid, 55)]
    for p in rec.get('poses') or []:  # the views of the photos, the form of tools/test/street_shots.py
        h, z = math.radians(p['heading']), G(p['X'], p['Y']) + p.get('eye', 1.5); views.append((f"5_{p['id']}", (p['X'], p['Y'], z), (p['X'] + math.sin(h) * 10, p['Y'] + math.cos(h) * 10, z + math.tan(math.radians(p.get('pitch', 0))) * 10), p.get('fov', 70)))
    for n, p, t, f in views: shoot(n, p, t, f)
    shoot('4_far', *views[1][1:], far=True)
    if len(views) > 3: shoot('6_far_' + views[3][0][2:], *views[3][1:], far=True)
    print('looked', slug, 'near', k.near.tris(), 'phone', k.near.tris(lite=True), 'far', k.far.tris(), 'box', [round(v, 1) for v in b])

# ---------- outside
def blender(*args):
    r = subprocess.run(['nice', '-n', '15', BLENDER, '-b', '-t', '1', '--factory-startup', '--python', os.path.abspath(__file__), '--', *args], capture_output=True, text=True, cwd=REPO); out = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith(('wrote', 'looked', 'note', 'nothing', 'Traceback', 'Error')) or 'Error:' in l]
    if any('Error' in l or 'Traceback' in l for l in out): out += (r.stdout + r.stderr).splitlines()[-25:]
    return '\n'.join(out)
def sheet(d, out):
    from PIL import Image
    fs = sorted(glob.glob(os.path.join(d, '[0-9]_*.png'))); W, H = 640, 360; im = Image.new('RGB', (W * 2, H * math.ceil(len(fs) / 2)))
    for i, f in enumerate(fs): im.paste(Image.open(f).convert('RGB').resize((W, H), Image.LANCZOS), (i % 2 * W, i // 2 * H))
    q = 85; im.save(out, quality=q)
    while os.path.getsize(out) > 290000 and q > 40: q -= 8; im.save(out, quality=q)
    print('sheet', out, [os.path.basename(f)[:-4] for f in fs])
def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = ap.add_subparsers(dest='cmd', required=True); s.add_parser('list'); p = s.add_parser('prep'); p.add_argument('--dump', default=os.path.expanduser('~/tgp-civic-dump'))
    p = s.add_parser('tiles'); p.add_argument('tiles', nargs='*'); p.add_argument('--jobs', type=int, default=2); p = s.add_parser('look'); p.add_argument('slug'); p.add_argument('--out'); p = s.add_parser('game'); p.add_argument('slug'); p.add_argument('--out'); p.add_argument('--weather', default='overcast'); p.add_argument('--quality', default='high'); a = ap.parse_args()
    if a.cmd == 'list':
        for r, mod in records():
            try: k = make(r, mod); b = k.near.bounds(); print(f"{r['slug']:22}{tile_of(r):8}{r.get('status', 'draft'):7} near {k.near.tris():6} phone {k.near.tris(lite=True):6} far {k.far.tris():5} top {b[5]:6.1f}  {r['name']}")
            except Exception as e: print(f"{r['slug']:22}{tile_of(r):8}FAILED {type(e).__name__}: {e} ({traceback.extract_tb(e.__traceback__)[-1].name})  {r['name']}")
    elif a.cmd == 'prep': prep(a.dump)
    elif a.cmd == 'tiles':
        from concurrent.futures import ThreadPoolExecutor
        T = a.tiles or sorted({tile_of(r) for r, _ in records() if r.get('status') == 'ready'})
        with ThreadPoolExecutor(min(a.jobs, 2)) as ex: [print(l, flush=True) for l in ex.map(lambda t: blender('tile', t), T)]
    elif a.cmd == 'game':
        (r, _), = records({a.slug}); P = r.get('poses') or []; d = a.out or f'/tmp/civic-game/{a.slug}'; os.makedirs(d, exist_ok=True); [os.remove(f) for f in glob.glob(os.path.join(d, '[0-9]_*.png'))]
        if not P: raise SystemExit(f'{a.slug} has no "poses"')
        P = [{**p, 'id': f"{i}_{p['id']}"} for i, p in enumerate(P[:10])]; save(os.path.join(d, 'poses.json'), P)
        subprocess.run(['nice', '-n', '15', '/usr/bin/python3', 'tools/test/street_shots.py', '--poses', os.path.join(d, 'poses.json'), '--out', d, '--headless', '--walk', '--clean', '--weather', a.weather, '--quality', a.quality, '--size', '1280x720'], cwd=REPO); sheet(d, os.path.join(d, 'sheet.jpg'))
    else: d = a.out or f'/tmp/civic-look/{a.slug}'; os.makedirs(d, exist_ok=True); [os.remove(f) for f in glob.glob(os.path.join(d, '[0-9]_*.png'))]; print(blender('look', a.slug, d)); sheet(d, os.path.join(d, 'sheet.jpg'))
if __name__ == '__main__': in_blender(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv and importlib.util.find_spec('bpy') else main()
