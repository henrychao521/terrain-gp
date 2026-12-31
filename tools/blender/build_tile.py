"""Build one Taipei scenery tile in Blender and export it as glTF for Terrain GP.

  blender -b --factory-startup --python tools/blender/build_tile.py -- <data dir> <texture dir> X0 X1 Y0 Y1 <out.gltf>

Exports glTF with external textures in tex/ next to the file, so every tile shares one copy of each texture.
The walls a driver sees from one of the circuits are NOT in the tile: street.js draws them from <tile>.walls.json, made from street
photos by tools/streetview/walls.py, which also says which footprint edges those are (data/street_facts/front_edges.json). Here they only
cast ambient occlusion. All other walls of ordinary buildings are one quad each with the material "back_wall": uv = (bays, storeys),
uv2 = (kind + seed, ambient occlusion), vertex colour = the wall's colour; the game's shader fills in the windows.
Repeated small parts (rooftop tanks, scooters under the arcades) are not modelled per copy: their positions go to <out>.inst.json (int16
decimetres from the tile corner, yaw in 1e-4 rad, base64) and the game draws them as instanced meshes.

X/Y: metres east / north of TWD97 E 299000 / N 2766400 (the frame of data/taipei.json).
Blender axes: x east, y north, z up, origin at the centre of the map before its strip south of Y 0, (4550, 2800); glTF export turns that into the game's world frame.
"""
import bpy, bmesh, collections, json, math, base64, random, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcade as arcade_lines

argv = sys.argv[sys.argv.index('--') + 1:]
DATA, TEX, X0, X1, Y0, Y1, OUT = argv[0], argv[1], *map(float, argv[2:6]), argv[6]
T = json.load(open(f'{DATA}/taipei.json')); O = json.load(open(f'{DATA}/taipei_osm.json'))
SX, SO, SY = T['nx'] * T['d'], T.get('y0', 0), T.get('y0', 0) + T['ny'] * T['d']  # east, south and north edge
R = random.Random(5)
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------- terrain height (same DEM the game uses)
zr = base64.b64decode(T['z']); NX, NY, DD = T['nx'], T['ny'], T['d']; ZO = T.get('zo', 0)  # with an offset the cells are unsigned
def dem(X, Y):
    fi = min(max(X / DD - 0.5, 0), NX - 1.001); fj = min(max((Y - SO) / DD - 0.5, 0), NY - 1.001); i, j = int(fi), int(fj); a, b = fi - i, fj - j
    def z(ii, jj): o = jj * NX + ii; v = zr[2 * o] | (zr[2 * o + 1] << 8); return v / 100 + ZO if ZO else (v - 65536 if v > 32767 else v) / 100
    return z(i, j) * (1 - a) * (1 - b) + z(i + 1, j) * a * (1 - b) + z(i, j + 1) * (1 - a) * b + z(i + 1, j + 1) * a * b
B = lambda X, Y: (X - SX / 2, Y - SY / 2)  # data -> blender xy; the origin stays (4550, 2800) with the strip south of Y 0
inside = lambda X, Y: X0 <= X <= X1 and Y0 <= Y <= Y1

# ---------- materials
AI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ai_textures')
def img_mat(name, file, rough=0.8, emit=0.0, metal=0.0, path=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path or f'{TEX}/{file}.png'); tex.extension = 'REPEAT'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = rough; bsdf.inputs['Metallic'].default_value = metal
    npath = os.path.join(AI_DIR, 'normals', name + '_n.jpg') if path else f'{TEX}/{file}_n.png'  # AI textures keep theirs in ai_textures/normals
    if npath and os.path.exists(npath):  # Marigold normal map computed on Colab
        nimg = nt.nodes.new('ShaderNodeTexImage'); nimg.image = bpy.data.images.load(npath); nimg.image.colorspace_settings.name = 'Non-Color'; nimg.extension = 'REPEAT'
        nmap = nt.nodes.new('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value = 0.8
        nt.links.new(nimg.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    if emit: nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = emit
    return m
def col_mat(name, rgb, rough=0.7, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[c ** 2.2 for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
MAT = {k: img_mat(k, k) for k in ('facade_mosaic_cream', 'facade_mosaic_pink', 'facade_mosaic_grey', 'facade_concrete', 'roof')}
MAT['facade_glass'] = img_mat('facade_glass', 'facade_glass', rough=0.15, metal=0.3)
# AI-generated facades and roofs (tools/blender/ai_textures, SDXL on Colab) replace the drawn ones when present
AI = {f[:-4]: os.path.join(AI_DIR, f) for f in sorted(os.listdir(AI_DIR)) if f.endswith('.jpg') and f.startswith(('facade_ai_', 'roof_ai_'))} if os.path.isdir(AI_DIR) else {}
for k, v in AI.items(): MAT[k] = img_mat(k, k, path=v, rough=0.9 if k.startswith('roof') else 0.8)
MAT['back_wall'] = col_mat('back_wall', (1, 1, 1), 0.9)
for k in ('roof_concrete_a', 'roof_concrete_b', 'roof_concrete_c', 'roof_metal_red', 'roof_metal_blue', 'roof_metal_green', 'roof_metal_grey', 'roof_solar', 'tile_green', 'tile_slate'):
    if os.path.exists(f'{TEX}/{k}.png'): MAT[k] = img_mat(k, k, rough=0.35 if k.startswith('tile') else 0.6 if 'metal' in k or 'solar' in k else 0.9, metal=0.4 if 'metal' in k else 0.0)
MAT['tile_blue'] = img_mat('tile_blue', 'tile_blue', rough=0.3); MAT['tile_gold'] = img_mat('tile_gold', 'tile_gold', rough=0.3); MAT['tile_orange'] = img_mat('tile_orange', 'tile_orange', rough=0.35)
for k, rgb, r, mt in [('cage', (0.55, 0.56, 0.55), 0.5, 0.6), ('ac', (0.86, 0.86, 0.83), 0.6, 0), ('ceiling', (0.62, 0.6, 0.56), 0.9, 0), ('column', (0.7, 0.68, 0.63), 0.8, 0),
                      ('tank', (0.82, 0.84, 0.86), 0.3, 0.8), ('marble', (0.93, 0.92, 0.89), 0.35, 0), ('stone', (0.62, 0.58, 0.52), 0.85, 0), ('lacquer', (0.56, 0.1, 0.08), 0.45, 0),
                      ('gold', (0.85, 0.65, 0.2), 0.3, 0.8), ('dark', (0.08, 0.07, 0.06), 0.9, 0), ('stairs', (0.85, 0.84, 0.8), 0.6, 0), ('lattice', (0.42, 0.12, 0.08), 0.6, 0),
                      ('deck', (0.33, 0.33, 0.34), 0.85, 0), ('concrete', (0.72, 0.71, 0.68), 0.8, 0)]:
    MAT[k] = col_mat(k, rgb, r, mt)

# ---------- mesh builder: one bmesh per material keeps the export to one primitive per material
INST = {'tank': [], 'scooter': []}
def inst(kind, bx, by, z, yaw):  # blender coords -> int16 decimetres from the tile's south-west corner
    ox, oy = B(X0, Y0); INST[kind].extend((round((bx - ox) * 10), round((by - oy) * 10), round(z * 10), round(((yaw + math.pi) % (2 * math.pi) - math.pi) * 10000)))
WALL_FACES = (0, 1, 3, 5)  # box faces kept for things fixed to a wall: the two ends, the front and the underside
class Builder:
    def __init__(self): self.bm = {}; self.uv = {}
    def _b(self, mat):
        if mat not in self.bm: b = bmesh.new(); self.bm[mat] = b; self.uv[mat] = b.loops.layers.uv.new('UVMap')
        return self.bm[mat]
    def face(self, mat, pts, uvs=None):
        b = self._b(mat); vs = [b.verts.new(p) for p in pts]
        try: f = b.faces.new(vs)
        except ValueError: return
        if uvs:
            for l, uv in zip(f.loops, uvs): l[self.uv[mat]].uv = uv
    def quad(self, mat, a, b2, c, d, uvs=None): self.face(mat, [a, b2, c, d], uvs)
    def box(self, mat, cx, cy, cz, sx, sy, sz, yaw=0.0, uvscale=1.0, faces=None):
        c, s = math.cos(yaw), math.sin(yaw)
        P = lambda x, y, z: (cx + x * c - y * s, cy + x * s + y * c, cz + z)
        hx, hy = sx / 2, sy / 2; v = [P(-hx, -hy, 0), P(hx, -hy, 0), P(hx, hy, 0), P(-hx, hy, 0), P(-hx, -hy, sz), P(hx, -hy, sz), P(hx, hy, sz), P(-hx, hy, sz)]
        for fi, f in enumerate(((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0))):
            if faces is None or fi in faces: self.face(mat, [v[i] for i in f], [(0, 0), (uvscale, 0), (uvscale, uvscale), (0, uvscale)])
    def cyl(self, mat, cx, cy, z0, r, h, seg=10, r2=None):
        r2 = r if r2 is None else r2
        for i in range(seg):
            a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            self.quad(mat, (cx + r * math.cos(a0), cy + r * math.sin(a0), z0), (cx + r * math.cos(a1), cy + r * math.sin(a1), z0), (cx + r2 * math.cos(a1), cy + r2 * math.sin(a1), z0 + h), (cx + r2 * math.cos(a0), cy + r2 * math.sin(a0), z0 + h), [(i / seg, 0), ((i + 1) / seg, 0), ((i + 1) / seg, 1), (i / seg, 1)])
        self.face(mat, [(cx + r2 * math.cos(2 * math.pi * i / seg), cy + r2 * math.sin(2 * math.pi * i / seg), z0 + h) for i in range(seg)])
    def to_object(self, name):
        objs = []
        for mat, b in self.bm.items():
            m = bpy.data.meshes.new(f'{name}_{mat}'); b.normal_update(); b.to_mesh(m); m.materials.append(MAT[mat])
            o = bpy.data.objects.new(f'{name}_{mat}', m); bpy.context.scene.collection.objects.link(o); objs.append(o)
        return objs

def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]
def offset_ring(ring, offs):
    """Move each edge i (ring[i] -> ring[i+1]) inward by offs[i]; vertices go to the intersection of neighbouring offset edges."""
    n = len(ring); out = []
    for i in range(n):
        p, q, r = Vector(ring[i - 1]), Vector(ring[i]), Vector(ring[(i + 1) % n])
        d0 = (q - p).normalized(); d1 = (r - q).normalized(); n0 = Vector((-d0.y, d0.x)); n1 = Vector((-d1.y, d1.x))
        a0 = p + n0 * offs[i - 1]; a1 = q + n1 * offs[i]; den = d0.x * d1.y - d0.y * d1.x
        if abs(den) < 1e-3: out.append(tuple(q + n1 * offs[i])); continue
        t = ((a1.x - a0.x) * d1.y - (a1.y - a0.y) * d1.x) / den; pt = a0 + d0 * t
        out.append(tuple(pt) if (pt - q).length < 8 else tuple(q + n1 * offs[i]))
    return out

# ---------- streets near an edge (for arcades, signs and cages)
road_segs = []
for r in O['roads']:
    if r[5] > 0: continue
    p = [(r[6 + 2 * i] / 10, r[7 + 2 * i] / 10) for i in range((len(r) - 6) // 2)]
    for a, b in zip(p, p[1:]):
        if X0 - 60 <= (a[0] + b[0]) / 2 <= X1 + 60 and Y0 - 60 <= (a[1] + b[1]) / 2 <= Y1 + 60: road_segs.append((a, b, r[4] / 10, r[0]))
lane_segs = []  # the lanes of 永和 ("alleys"): houses keep off their own width, not off the 3.6 m a race track takes
for r in O.get('alleys', []):
    p = [(r[6 + 2 * i] / 10, r[7 + 2 * i] / 10) for i in range((len(r) - 6) // 2)]
    for a, b in zip(p, p[1:]):
        if min(a[0], b[0]) <= X1 + 60 and max(a[0], b[0]) >= X0 - 60 and min(a[1], b[1]) <= Y1 + 60 and max(a[1], b[1]) >= Y0 - 60: lane_segs.append((a, b, r[4] / 10, 4))
LANE_EDGE = 0.4  # as in tools/fill_yonghe.py
def clear_roads(ring):
    """Push footprint corners out of every carriageway (the 3D-model footprints and OSM roads don't line up exactly,
    and the game's track uses at least 3.6 m half width). Returns None when the building itself stands in a road."""
    out = [list(p) for p in ring]
    cx0 = sum(p[0] for p in ring) / len(ring); cy0 = sum(p[1] for p in ring) / len(ring)
    for _ in range(2):
        for v in out:
            for k, ((ax, ay), (bx, by), w, c) in enumerate(road_segs + lane_segs):
                if c > 5: continue
                dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy or 1; f = min(1, max(0, ((v[0] - ax) * dx + (v[1] - ay) * dy) / l2))
                px, py = ax + dx * f, ay + dy * f; d = math.hypot(v[0] - px, v[1] - py); half = max(w / 2, 3.6) + 0.6 if k < len(road_segs) else w / 2 + LANE_EDGE
                if d < half:
                    # push toward the side of the street the building stands on: a corner past the centreline used to be
                    # pushed to the far kerb, stretching the building across the road (南海路, tpe3d 2410)
                    ln = math.sqrt(l2); nx_, ny_ = -dy / ln, dx / ln
                    sd = 1 if (cx0 - ax) * nx_ + (cy0 - ay) * ny_ >= 0 else -1
                    if 0 < f < 1 or d < 1e-3: v[0] = px + nx_ * sd * half; v[1] = py + ny_ * sd * half
                    else: v[0] = px + (v[0] - px) / d * half; v[1] = py + (v[1] - py) / d * half
    gx = sum(p[0] for p in out) / len(out); gy = sum(p[1] for p in out) / len(out)
    return None if min(street_dist(gx, gy), street_dist(gx, gy, lane_segs)) < 0 else [tuple(p) for p in out]
def street_dist(X, Y, segs=road_segs):
    best = 1e9
    for (ax, ay), (bx, by), w, c in segs:
        dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy or 1; f = min(1, max(0, ((X - ax) * dx + (Y - ay) * dy) / l2))
        best = min(best, math.hypot(X - ax - dx * f, Y - ay - dy * f) - w / 2)
    return best

# ---------- landmarks first, so ordinary buildings inside them are skipped
_groups = {}
for i, l in enumerate(O['landmarks']): _groups.setdefault(l['n'] or f'#{i}', []).append(l)
LM = []
for g in _groups.values():  # a landmark goes to the one tile that holds the centroid of all its parts
    xs = [l['p'][2 * i] / 10 for l in g for i in range(len(l['p']) // 2)]; ys = [l['p'][2 * i + 1] / 10 for l in g for i in range(len(l['p']) // 2)]
    if inside(sum(xs) / len(xs), sum(ys) / len(ys)): LM.extend(g)
def ring_of(p): return ccw([(p[2 * i] / 10, p[2 * i + 1] / 10) for i in range(len(p) // 2)])
def pip(x, y, r):
    c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i - 1], r[i]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c
lm_rings = [ring_of(l['p']) for l in LM]

def obb(ring):
    """Oriented box of a footprint: centre, half length, half width, angle of the long side."""
    best = None
    for i in range(len(ring)):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % len(ring)]; ang = math.atan2(y1 - y0, x1 - x0); c, s = math.cos(-ang), math.sin(-ang)
        xs = [x * c - y * s for x, y in ring]; ys = [x * s + y * c for x, y in ring]; area = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if best is None or area < best[0]:
            mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2; ci, si = math.cos(ang), math.sin(ang)
            best = (area, (mx * ci - my * si, mx * si + my * ci), (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2, ang)
    _, ctr, hl, hw, ang = best
    if hw > hl: hl, hw, ang = hw, hl, ang + math.pi / 2
    return ctr, hl, hw, ang

def chinese_roof(bld, mat, cx, cy, ang, hl, hw, z0, H, hip=True, lift=0.8, poly=None, steps=7, ridge_mat='gold', under='lattice'):
    """Curved roof with upturned corners. Rectangle (hip roof with a ridge when hip) or, with poly, a pyramidal roof over a polygon."""
    c, s = math.cos(ang), math.sin(ang)
    rings = []
    for k in range(steps + 1):
        t = k / steps; z = z0 + H * t ** 1.6
        if poly:
            ring = [(cx + (x - cx) * (1 - t), cy + (y - cy) * (1 - t)) for x, y in poly] if k < steps else [(cx, cy)] * len(poly)
        else:
            a, b = hl - t * (hw if hip else 0), hw * (1 - t) if k < steps else 0.01
            loc = [(-a, -b), (a, -b), (a, b), (-a, b)]; ring = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in loc]
        # subdivide edges and lift the corners (the corner rises, the middle of the eave stays low)
        pts = []
        n = len(ring)
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            for j in range(4):
                f = j / 4; corner = (1 - min(f, 1 - f) * 2) ** 3; lz = lift * (1 - t) ** 2 * corner
                pts.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, z + lz))
        rings.append(pts)
    m = len(rings[0])
    for k in range(steps):
        for i in range(m):
            a, b2 = rings[k][i], rings[k][(i + 1) % m]; cc, d = rings[k + 1][(i + 1) % m], rings[k + 1][i]
            bld.quad(mat, a, b2, cc, d, [(i / 4, k / steps * 3), ((i + 1) / 4, k / steps * 3), ((i + 1) / 4, (k + 1) / steps * 3), (i / 4, (k + 1) / steps * 3)])
    # underside of the eave so the roof reads from below
    bld.face(under, [p for p in rings[0]][::-1])
    if not poly and hip:  # ridge beam
        a = hl - hw; bld.box(ridge_mat, cx, cy, z0 + H - 0.1, 2 * a + 0.6, 0.5, 0.6, ang)

def platform(bld, ring, z0, h, mat='stone'):
    n = len(ring)
    for i in range(n):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]; L = math.hypot(bx - ax, by - ay)
        bld.quad(mat, (*B(ax, ay), z0), (*B(bx, by), z0), (*B(bx, by), z0 + h), (*B(ax, ay), z0 + h), [(0, 0), (L / 4, 0), (L / 4, h / 4), (0, h / 4)])
    bld.face(mat, [(*B(x, y), z0 + h) for x, y in ring])

def colonnade(bld, ctr, hl, hw, ang, z0, h, inset, spacing=4.5, r=0.45):
    c, s = math.cos(ang), math.sin(ang); a, b = hl - inset, hw - inset
    for sx, sy, L in ((1, 0, a), (0, 1, b)):
        nn = max(2, int(2 * L / spacing))
        for i in range(nn + 1):
            t = -L + 2 * L * i / nn
            for sgn in (-1, 1):
                x, y = (t, sgn * b) if sx else (sgn * a, t)
                bld.cyl('lacquer', ctr[0] + x * c - y * s, ctr[1] + x * s + y * c, z0, r, h, 10)

def build_101(bld, items, z0):
    """台北101. Heights and plan width from the OSM parts (386 m roof of the eight modules, 390.6, 439, 448, spire 508). Below level 26 the walls lean in,
    above it stand eight modules of eight floors that lean out (ENR 37144, Taipei 101). How far they lean and the notched corners are estimates."""
    shaft = max((r for l, r in items if 380 < l['h'] < 388), key=len); (cx, cy), hl, hw, ang = obb(shaft); cb = B(cx, cy); c, s = math.cos(ang), math.sin(ang); rgb = (0.40, 0.56, 0.54)
    top = (hl + hw) / 2; low = top - 4.0; foot = top + 2.5; zb = 113.0; mod = (386.0 - zb) / 8
    def plan(a, k=0.16):  # square with one step in every corner
        n = a * k; q = [(-a + n, -a), (a - n, -a), (a - n, -a + n), (a, -a + n), (a, a - n), (a - n, a - n), (a - n, a), (-a + n, a), (-a + n, a - n), (-a, a - n), (-a, -a + n), (-a + n, -a + n)]
        return [(cb[0] + x * c - y * s, cb[1] + x * s + y * c) for x, y in q]
    def lift(a0, a1, h0, h1, floors, f0):
        p, q = plan(a0), plan(a1)
        for i in range(12):
            j = (i + 1) % 12; m = max(1, round(math.dist(p[i], p[j]) / 4.6))
            BACK.append((((*p[i], z0 + h0), (*p[j], z0 + h0), (*q[j], z0 + h1), (*q[i], z0 + h1)), ((0, f0), (m, f0), (m, f0 + floors), (0, f0 + floors)), CURTAIN + 0.31, rgb))
    lift(foot, low, 0.0, zb, 26, 0)
    for k in range(8):
        a, b = zb + k * mod, zb + (k + 1) * mod; lift(low, top, a, b - 0.9, 8, 26 + 8 * k); bld.face('roof', [(*p, z0 + b - 0.9) for p in plan(top)])
        lift(low + 0.6, low + 0.6, b - 0.9, b, 0.2, 0)
        for q in range(4):  # the metal ornament in the middle of each face, at the foot of a module
            wa = ang + q * math.pi / 2; d = low + 0.9; bld.box('tank', cb[0] + math.cos(wa) * d, cb[1] + math.sin(wa) * d, z0 + a + 1.0, 0.9, 5.0, 4.2, wa)
    bld.cyl('concrete', *cb, z0 + 386, top * 0.9, 4.6, 24)
    for a, h0, h1 in ((10.7, 390.6, 415.0), (9.6, 415.0, 439.0)):
        p = [(cb[0] + x * c - y * s, cb[1] + x * s + y * c) for x, y in ((-a, -a), (a, -a), (a, a), (-a, a))]
        for i in range(4): BACK.append((((*p[i], z0 + h0), (*p[(i + 1) % 4], z0 + h0), (*p[(i + 1) % 4], z0 + h1), (*p[i], z0 + h1)), ((0, 0), (4, 0), (4, 6), (0, 6)), CURTAIN + 0.31, rgb))
        bld.face('roof', [(*q, z0 + h1) for q in p])
    bld.cyl('tank', *cb, z0 + 439, 7.2, 9.0, 16, r2=5.0)
    for k in range(10): bld.cyl('tank', *cb, z0 + 448 + 5 * k, 2.4 - 0.17 * k, 4.6, 10, r2=2.0 - 0.17 * k)
    bld.cyl('tank', *cb, z0 + 498, 0.45, 10.0, 8, r2=0.1)
    for l, ring in items:  # shopping hall and the low buildings at the foot
        if l['h'] > 70 or l['h'] < 5 or l['mh'] > 0: continue
        n = len(ring); zt = z0 + l['h']
        for i in range(n): back_wall(ring[i], ring[(i + 1) % n], z0, zt, z0 + 4.8, CURTAIN if l['h'] > 40 else PUBLIC, 0.4, (0.74, 0.74, 0.71), False)
        bld.face('roof', [(*B(x, y), zt) for x, y in ring])
GATE_CUTS = []
def cut_gate_passages(objs):
    # boolean the arched passage (box + half cylinder) out of the stone platform
    stone = [o for o in objs if o.name.endswith('_stone')]
    if not stone or not GATE_CUTS: return
    for (cx, cy), hw, ang, z0 in GATE_CUTS:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, z0 + 1.6)); box = bpy.context.active_object; box.scale = (hw * 2 + 4, 4.0, 3.2); box.rotation_euler = (0, 0, ang)
        bpy.ops.mesh.primitive_cylinder_add(radius=2.0, depth=hw * 2 + 4, location=(cx, cy, z0 + 3.2), rotation=(0, math.pi / 2, ang)); cyl = bpy.context.active_object
        for cutter in (box, cyl):
            for o in stone:
                m = o.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cutter; m.solver = 'EXACT'
                bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='cut')
            bpy.data.objects.remove(cutter)
def build_landmarks():
    bld = Builder(); done = set()
    by_name = {}
    for l, r in zip(LM, lm_rings):  # not those an institution model stands for (tools/blender/civic); their outlines still keep ordinary buildings out
        if not (CIVIC_ON and any(pip(*map(float, k[1:].split(',')), r) if k[0] == '@' else k == l['n'] for k in TAKEN['landmarks'])): by_name.setdefault(l['n'], []).append((l, r))
    for name, items in by_name.items():
        z0 = min(dem(x, y) for _, r in items for x, y in r) - 0.3
        if name == '臺北府城東門' or name in ('臺北府城南門', '臺北府城小南門'):
            ring = items[0][1]; (cx, cy), hl, hw, ang = obb(ring); cb = B(cx, cy)
            platform(bld, ring, z0, 6.0)
            GATE_CUTS.append((cb, hw, ang + math.pi / 2, z0))  # arched passage through the short side
            # pavilion: red columns, lattice walls, double eaves
            colonnade(bld, cb, hl * 0.78, hw * 0.78, ang, z0 + 6, 4.2, 0.6, spacing=3.2, r=0.32)
            c, s = math.cos(ang), math.sin(ang)
            bld.box('lattice', cb[0], cb[1], z0 + 6, hl * 1.3, hw * 1.3, 4.0, ang)
            chinese_roof(bld, 'tile_orange', cb[0], cb[1], ang, hl * 0.95 + 1.0, hw * 0.95 + 1.0, z0 + 10.0, 1.2, hip=True, lift=0.9, steps=3)
            bld.box('lattice', cb[0], cb[1], z0 + 10.6, hl * 1.2, hw * 1.2, 1.6, ang)
            chinese_roof(bld, 'tile_orange', cb[0], cb[1], ang, hl * 0.85 + 0.8, hw * 0.85 + 0.8, z0 + 12.0, 3.4, hip=True, lift=1.0)
            done.add(name); continue
        if name == '中正紀念堂':
            parts = sorted(items, key=lambda it: it[0]['mh'])
            base = max(parts, key=lambda it: len(it[1]) and abs(sum(it[1][i][0] * it[1][(i + 1) % len(it[1])][1] - it[1][(i + 1) % len(it[1])][0] * it[1][i][1] for i in range(len(it[1])))))[1]
            # three-tier white platform with the main stair on the west
            (cx, cy), hl, hw, ang = obb(base); cb = B(cx, cy)
            for k, (f, h) in enumerate(((1.0, 5.0), (0.9, 5.0), (0.8, 4.5))):
                bld.box('marble', cb[0], cb[1], z0 + k * 5.0 if k < 2 else z0 + 10.0, 2 * hl * f, 2 * hw * f, h, ang)
            west = min(range(4), key=lambda q: math.cos(ang + q * math.pi / 2))  # side facing west (-x)
            wa = ang + west * math.pi / 2; dx, dy = math.cos(wa), math.sin(wa); ext = hl if west % 2 == 0 else hw
            sw = 2 * (hw if west % 2 == 0 else hl) * 0.42  # the broad west stair, centred on the hall
            for st in range(30):
                d = ext + 30 - st * 1.0
                bld.box('stairs', cb[0] + dx * d, cb[1] + dy * d, z0, 1.05, sw, 14.5 * (st + 1) / 30, wa)
            hall = [it for it in parts if it[0]['mh'] >= 14 and it[0]['rs'] == 'flat' and it[0]['h'] <= 39]
            body = max(hall, key=lambda it: len(it[1]))[1] if hall else base
            (hx, hy), hhl, hhw, hang = obb(body); hb = B(hx, hy)
            bld.box('marble', hb[0], hb[1], z0 + 14.5, 2 * hhl, 2 * hhw, 24.0, hang)
            bld.box('dark', hb[0] + dx * (hhl + 0.05), hb[1] + dy * (hhl + 0.05), z0 + 14.5, 0.2, 7.0, 13.0, wa)  # the great west door
            roofp = [it for it in parts if it[0]['rs'] == 'pyramidal']
            poly = [B(x, y) for x, y in (roofp[0][1] if roofp else body)]
            pcx = sum(p[0] for p in poly) / len(poly); pcy = sum(p[1] for p in poly) / len(poly)
            big = [(pcx + (x - pcx) * 1.25, pcy + (y - pcy) * 1.25) for x, y in poly]
            chinese_roof(bld, 'tile_blue', pcx, pcy, 0, 0, 0, z0 + 38.5, 6.0, poly=[(x, y) for x, y in big], lift=1.4, steps=4)
            drum = [(pcx + (x - pcx) * 0.72, pcy + (y - pcy) * 0.72) for x, y in poly]
            for i in range(len(drum)):
                a, b2 = drum[i], drum[(i + 1) % len(drum)]; bld.quad('marble', (*a, z0 + 42), (*b2, z0 + 42), (*b2, z0 + 50), (*a, z0 + 50))
            chinese_roof(bld, 'tile_blue', pcx, pcy, 0, 0, 0, z0 + 50, 17.0, poly=[(pcx + (x - pcx) * 1.05, pcy + (y - pcy) * 1.05) for x, y in poly], lift=1.6)
            bld.cyl('gold', pcx, pcy, z0 + 66.5, 0.9, 4.0, 12, r2=0.15)
            done.add(name); continue
        if name in ('國家戲劇院', '國家音樂廳'):  # 46 m to the ridge (兩廳院: 長106×寬86×高46 公尺); yellow glazed roofs, red columns
            ring = items[0][1]; (cx, cy), hl, hw, ang = obb(ring); cb = B(cx, cy)
            platform(bld, ring, z0, 6.0)
            colonnade(bld, cb, hl, hw, ang, z0 + 6, 17.0, 3.5, spacing=5.0, r=0.6)
            bld.box('lattice', cb[0], cb[1], z0 + 6, 2 * (hl - 7), 2 * (hw - 7), 17.0, ang)
            chinese_roof(bld, 'tile_gold', cb[0], cb[1], ang, hl - 1.0, hw - 1.0, z0 + 23.0, 3.5, hip=True, lift=1.3, steps=3)
            bld.box('lattice', cb[0], cb[1], z0 + 26.0, 2 * (hl - 10), 2 * (hw - 10), 4.5, ang)
            chinese_roof(bld, 'tile_gold', cb[0], cb[1], ang, hl - 4.0, hw - 4.0, z0 + 30.5, 15.5, hip=True, lift=1.6)
            done.add(name); continue
        if name in ('自由廣場門', '大忠門', '大孝門'):
            # 牌樓, sizes from 中正紀念堂管理處 (cksmh.gov.tw/cp.aspx?n=6022): 自由廣場 30 m high, 80 m wide, 五間六柱十一樓;
            # 大忠門 / 大孝門 13.8 m high, 19.7 m wide, 三間四柱三樓. White stone, blue glazed roofs.
            big = name == '自由廣場門'
            outline = max(items, key=lambda it: len(it[1]))[1]; (cx, cy), hl, hw, ang = obb(outline); cb = B(cx, cy); c, s_ = math.cos(ang), math.sin(ang)
            if big:  # six piers: the small OSM parts are their feet, two per pier
                feet = sorted(((sum(x for x, _ in r) / len(r) - cx) * c + (sum(y for _, y in r) / len(r) - cy) * s_ for _, r in items if len(r) <= 6))
                ts = [(feet[2 * i] + feet[2 * i + 1]) / 2 for i in range(len(feet) // 2)] if len(feet) >= 12 else [-39 + 78 * i / 5 for i in range(6)]
                tops, depth, pier, roof_h, col_roofs = [21.0, 25.5, 30.0, 25.5, 21.0], 7.0, 3.2, 4.2, True
            else:
                ts, tops, depth, pier, roof_h, col_roofs = [-9.0, -3.6, 3.6, 9.0], [10.8, 13.8, 10.8], 3.0, 1.3, 2.4, False
            at = lambda t: (cb[0] + t * c, cb[1] + t * s_)
            for i, top in enumerate(tops):  # one bay: lintel wall between two piers, bracket band, roof
                t0, t1 = ts[i], ts[i + 1]; mid = at((t0 + t1) / 2); span = t1 - t0; band = roof_h * 0.9
                bld.box('marble', *mid, z0 + top - roof_h - band * 2.0, span, depth * 0.8, band * 2.0, ang)  # lintel wall and bracket band, white
                chinese_roof(bld, 'tile_blue', *mid, ang, span / 2 + (1.6 if big else 0.8), depth * 0.62, z0 + top - roof_h, roof_h, hip=True, lift=1.0 if big else 0.6, steps=3, under='marble')
            for i, t in enumerate(ts):  # piers up to the lower neighbouring lintel; the big gate carries a small roof on each
                low = min(tops[max(0, i - 1)], tops[min(len(tops) - 1, i)]); ph = low - roof_h - (roof_h * 0.9 * 0.5 if col_roofs else 0)
                bld.box('marble', *at(t), z0, pier, depth, ph, ang)
                if col_roofs: chinese_roof(bld, 'tile_blue', *at(t), ang, pier / 2 + 1.5, depth * 0.55, z0 + ph, roof_h * 0.55, hip=True, lift=0.6, steps=3, under='marble')
            done.add(name); continue
        if name == '台北101': build_101(bld, items, z0); done.add(name); continue
        # 自由廣場 gate, 大忠門, 大孝門 and other historic buildings: OSM parts as walls, curved blue roofs on the top parts
        ov = {k: v for c in CORR for k, v in (c.get('landmarks') or {}).get(name, {}).items() if k in ('h', 'rs', 'rh', 'rc', 'facade')}  # corridor parameters
        for l, ring in items:
            if ov: l = {**l, **{k: v for k, v in ov.items() if k != 'facade'}, 'h': max(l['h'], ov.get('h', 0)) if l['h'] >= max(it[0]['h'] for it in items) else l['h']}
            top = z0 + l['h']; rh = l['rh'] if l['rs'] not in ('flat', 'dome') else 0
            walls_top = top - rh
            mat = 'marble' if name in ('自由廣場門', '大忠門', '大孝門') else ov['facade'] if ov.get('facade') in MAT else 'facade_concrete'
            n = len(ring)
            for i in range(n):
                (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]; L = math.hypot(bx - ax, by - ay)
                bld.quad(mat, (*B(ax, ay), z0 + l['mh']), (*B(bx, by), z0 + l['mh']), (*B(bx, by), walls_top), (*B(ax, ay), walls_top), [(0, 0), (L / 6, 0), (L / 6, (walls_top - z0) / 6.4), (0, (walls_top - z0) / 6.4)])
            if rh:
                (cx, cy), hl, hw, ang = obb(ring); cb = B(cx, cy)
                rmat = {'green': 'tile_green', 'grey': 'tile_slate'}.get(l.get('rc') or '') if {'green': 'tile_green', 'grey': 'tile_slate'}.get(l.get('rc') or '') in MAT else 'tile_blue' if (l.get('rc') or '') in ('blue', '') else 'tile_gold'
                chinese_roof(bld, rmat, cb[0], cb[1], ang, hl + 1.2, hw + 1.2, walls_top, rh, hip=True, lift=0.7, ridge_mat='gold' if rmat != 'tile_green' else rmat)
            else:
                bld.face('marble' if mat == 'marble' else 'roof', [(*B(x, y), walls_top) for x, y in ring])
                if l['rs'] == 'dome' and l['h'] >= max(it[0]['h'] for it in items):  # corridor parameter: a dome on the tallest part
                    (cx, cy), hl, hw, ang = obb(ring); cb = B(cx, cy); rr = min(hl, hw) * 0.85; dm = 'tile_green' if 'tile_green' in MAT else 'tile_blue'
                    bld.cyl(dm, cb[0], cb[1], walls_top, rr, rr * 0.45, 16, r2=rr * 0.75); bld.cyl(dm, cb[0], cb[1], walls_top + rr * 0.45, rr * 0.75, rr * 0.4, 16, r2=0.4)
    return bld.to_object('landmarks')

# ---------- corridors with per-building parameters (data/corridors/*.json, tools/jianzhong/derive_params.py)
# Inside a corridor's area the data/taipei.json buildings are replaced by the corridor's own list: footprints already
# cleared of the roads, heights from permits, and roof / arcade / use / landmark decided per building.
CORR = []
for f in sorted(os.listdir(os.path.join(DATA, 'corridors'))) if os.path.isdir(os.path.join(DATA, 'corridors')) else []:
    if f.endswith('.json'): CORR.append(json.load(open(os.path.join(DATA, 'corridors', f))))
CORR_AREAS = [[tuple(p) for p in c['area']] for c in CORR]
CORR_REPLACES = {bi for c in CORR for bi in c.get('replaces', [])}  # data/taipei.json buildings the corridors rebuild
# ---------- what street photos show (data/street_facts, made by tools/streetview): corrections per building, wall colours, and the edges
# street.js draws
SF = os.path.join(DATA, 'street_facts')
def sf(name): p = os.path.join(SF, name); return json.load(open(p)) if os.path.exists(p) else {}
FIXES, LOOKS, FRONT_EDGES, ARCADES = sf('buildings.json').get('buildings', {}), sf('looks.json'), sf('front_edges.json'), sf('arcades.json').get('edges', {})
LANE_CUTS = sf('lane_cuts.json').get('buildings', {})  # buildings that stood on a lane of 永和, cut back (tools/fill_yonghe.py)
def simple_ring(r):
    """no two non-adjacent edges cross (offset_ring can fold concave footprints)"""
    n = len(r)
    def cross(p, q, a, b):
        d = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        return d(p, q, a) * d(p, q, b) < 0 and d(a, b, p) * d(a, b, q) < 0
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1: continue
            if cross(r[i], r[(i + 1) % n], r[j], r[(j + 1) % n]): return False
    return True
def near_ring(x, y, r, tol=0.05):
    for i in range(len(r)):
        (ax, ay), (bx, by) = r[i], r[(i + 1) % len(r)]; dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy or 1
        f = min(1, max(0, ((x - ax) * dx + (y - ay) * dy) / l2))
        if math.hypot(x - ax - dx * f, y - ay - dy * f) < tol: return True
    return False
LANDMARK_FACADE = {'redhouse': 'red_brick_old', 'palace': 'cream', 'temple': 'red_brick_old', 'dome': 'white_tile_apts'}

# ---------- walls no circuit looks at: one quad, windows by the game's shader (street.js backMaterial)
BACK = []  # corners, uv, kind + seed, colour
APT, OFFICE, CURTAIN, PARTY, PUBLIC, SHOPS = range(6)
BAY = {APT: 3.1, OFFICE: 3.4, CURTAIN: 4.6, PARTY: 3.4, PUBLIC: 4.2, SHOPS: 4.2}
CEMENT = (0.66, 0.64, 0.60)
WALL_RGB = ['b9b2a4', 'c9c0ae', 'a8a49b', 'c4b49c', 'b3aca2', 'cfc8ba', 'ab9f90', 'bfae9f', '9f9d97', 'c7bda9']  # until a photo says otherwise
def hexrgb(c): return tuple(int(c[k:k + 2], 16) / 255 for k in (0, 2, 4))
def back_wall(a, b, z0, z1, zg, kind, seed, rgb, shops):
    if not shops: zg = min(zg, z1 - 3.2)  # a gatehouse of one storey: one row of windows (the first floor of a house starts above its top)
    L = math.dist(a, b); A, Bp = B(*a), B(*b); fl = max(1, round((z1 - zg) / 3.2)); fh = (z1 - zg) / fl; lo = zg if shops else z0; m = max(1, round(L / BAY[kind]))
    BACK.append((((*A, lo), (*Bp, lo), (*Bp, z1), (*A, z1)), ((0, (lo - zg) / fh), (m, (lo - zg) / fh), (m, fl), (0, fl)), kind + seed, rgb))
    if shops: m = max(1, round(L / BAY[SHOPS])); BACK.append((((*A, z0), (*Bp, z0), (*Bp, zg), (*A, zg)), ((0, (z0 - zg) / 4.5), (m, (z0 - zg) / 4.5), (m, 0), (0, 0)), SHOPS + seed, rgb))
def back_object():
    if not BACK: return []
    me = bpy.data.meshes.new('buildings_back_wall'); me.from_pydata([p for q in BACK for p in q[0]], [], [[4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3] for k in range(len(BACK))]); me.materials.append(MAT['back_wall'])
    u0, u1 = me.uv_layers.new(name='UVMap'), me.uv_layers.new(name='UVMap2')
    for k, (_, uv, ks, _) in enumerate(BACK):
        for j in range(4): u0.data[4 * k + j].uv = uv[j]; u1.data[4 * k + j].uv = (ks, 1.0)
    o = bpy.data.objects.new('buildings_back_wall', me); bpy.context.scene.collection.objects.link(o); return [o]
def finish_back(o):  # after the bake: the occlusion moves to uv2, the vertex colour becomes the wall's own
    me = o.data; col, u1 = me.color_attributes['Col'].data, me.uv_layers['UVMap2'].data
    for k, (_, _, ks, rgb) in enumerate(BACK):
        for j in range(4): u1[4 * k + j].uv = (ks, col[4 * k + j].color[0]); col[4 * k + j].color_srgb = (*rgb, 1.0)

# ---------- ordinary buildings
DUMP = []  # final footprint and choices per building, written to $TGP_DUMP (for tools/streetview/walls.py, debugging and the corridor audit)
OCC = Builder()  # the walls street.js draws: here only to shade the rest
def build_buildings():
    bld = Builder(); stats = dict(n=0, front=0, back=0, arcades=0)
    for bi, b in enumerate(T['buildings']):
        h = b[0] / 10; pts = b[1:]; ring = [(pts[2 * i], pts[2 * i + 1]) for i in range(len(pts) // 2)]
        if len(ring) < 3 or all(p[1] == 0 for p in ring): continue  # two entries are flat: cut off at Y 0 when that was the edge of the map
        gx = sum(p[0] for p in ring) / len(ring); gy = sum(p[1] for p in ring) / len(ring)
        if not inside(gx, gy) or any(pip(gx, gy, r) for r in lm_rings) or bi in CORR_REPLACES or any(pip(gx, gy, r) for r in CORR_AREAS): continue
        cut = LANE_CUTS.get(f'tp:{bi}')  # a lane goes through it: what is left of it on both sides
        for k, q in enumerate(cut or [ring]):
            if cut: gx = sum(p[0] for p in q) / len(q); gy = sum(p[1] for p in q) / len(q)
            one_building(bld, stats, 4000000 + bi * 4 + k if k else bi, h, [tuple(p) for p in q], gx, gy)
    for c in CORR:
        for ci, P in enumerate(c['buildings']):
            ring = [tuple(p) for p in P['ring']]; gx = sum(p[0] for p in ring) / len(ring); gy = sum(p[1] for p in ring) / len(ring)
            if not inside(gx, gy) or any(pip(gx, gy, r) for r in lm_rings): continue
            fix = FIXES.get(P['id'], {})
            if fix.get('gone'): stats['gone'] = stats.get('gone', 0) + 1; DUMP.append({'bid': 1000000 + ci, 'id': P['id'], 'dropped': True, 'ring0': ring, 'h': P['h']}); continue
            for k, q in enumerate(fix.get('parts') or [fix]):  # a footprint that is really several buildings comes in parts
                r = [tuple(p) for p in q['ring']] if 'ring' in q else ring; part = 'ring' in q
                one_building(bld, stats, 2000000 + ci * 20 + k if part else 1000000 + ci, q.get('h', P['h']), r, sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r), {**P, 'id': f"{P['id']}#{k}" if part else P['id'], 'arcade': q.get('arcade', P['arcade'])})
    for ei, P in enumerate(sf('extra_buildings.json').get('buildings', [])):  # buildings the city model lacks
        ring = clear_roads(ccw([tuple(p) for p in (LANE_CUTS.get(P['id']) or [P['ring']])[0]])); gx = sum(p[0] for p in P['ring']) / len(P['ring']); gy = sum(p[1] for p in P['ring']) / len(P['ring'])
        if ring is None or not simple_ring(ring) or not inside(gx, gy) or any(pip(gx, gy, r) for r in lm_rings): continue
        one_building(bld, stats, 3000000 + ei, P['h'], ring, gx, gy, P); stats['extra'] = stats.get('extra', 0) + 1
    print('buildings', stats)
    return bld.to_object('buildings') + back_object()

def parked(rnd, s, end):
    """機車 side by side along an arcade: (metres from its start, turn)"""
    out = []
    while s < end:
        if rnd.random() < 0.5: s += rnd.uniform(1.5, 4.0); continue
        out.append((s, (math.pi if rnd.random() < 0.5 else 0) + rnd.uniform(-0.15, 0.15))); s += rnd.uniform(0.68, 0.8)
    return out
# ---------- buildings an institution model stands for (data/civic/claims.json, tools/blender/civic)
_gr = os.path.join(DATA, 'civic', 'grounds.json'); GROUNDS = {i for v in json.load(open(_gr, encoding='utf-8'))['inside'].values() for i in v} if os.path.exists(_gr) else set()  # ordinary buildings behind the wall of a school or hospital: no shops (tools/in_grounds.py)
_be = os.path.join(DATA, 'civic', 'beside.json'); BESIDE = json.load(open(_be, encoding='utf-8'))['buildings'] if os.path.exists(_be) else {}  # metro entrances, shafts, gatehouses beside an institution: neither shops nor flats
_cl = os.environ.get('TGP_CLAIMS') or os.path.join(DATA, 'civic', 'claims.json'); CIVIC_ON = os.environ.get('TGP_CIVIC') != '0'
TAKEN = json.load(open(_cl)) if os.path.exists(_cl) else {'buildings': {}, 'landmarks': {}}
def faces_in(b): return sum(len(q.faces) for q in b.bm.values())
def one_building(bld, stats, bi, h, ring, gx, gy, P=None):
    """An ordinary building, or nothing where an institution stands for it: then the work is done as always, so that the same random numbers are used up,
    the footprint list keeps its order and every other building stays as it was, but what is drawn is thrown away."""
    global OCC
    key = P['id'] if P else f'tp:{bi}'; t = TAKEN['buildings'].get(key)
    if not t: draw_building(bld, stats, bi, h, ring, gx, gy, P); return
    r = ccw(ring); a = abs(sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))) / 2
    if abs(a - t['area']) > 1 or abs(h - t['h']) > 0.15: sys.exit(f"Error: {key} is not the building {t['slug']} took over ({a:.1f} m2, {h} m; claims.json says {t['area']}, {t['h']}). Run tools/blender/build_civic.py prep again")
    n0, i0, f0, keep = len(BACK), {k: len(v) for k, v in INST.items()}, faces_in(bld), OCC
    if CIVIC_ON: OCC = Builder()
    tmp = Builder() if CIVIC_ON else bld; draw_building(tmp, stats, bi, h, ring, gx, gy, P); d = DUMP[-1]
    d['civic'] = {'slug': t['slug'], 'back': [n0, len(BACK)], 'inst': {k: [i0[k], len(v)] for k, v in INST.items()}, 'faces': faces_in(tmp) - (0 if CIVIC_ON else f0)}
    if not CIVIC_ON: return
    del BACK[n0:]
    for k, v in INST.items(): del v[i0[k]:]
    for b in (OCC, tmp): [q.free() for q in b.bm.values()]
    OCC = keep
    if not d.get('dropped'):  # its walls still shade the neighbours, as the model that stands there would
        for p, q in zip(d['ring'], d['ring'][1:] + d['ring'][:1]): OCC.quad('concrete', (*B(*p), d['base']), (*B(*q), d['base']), (*B(*q), d['top']), (*B(*p), d['top']))
def draw_building(bld, stats, bi, h, ring, gx, gy, P=None):
    """One ordinary building. P: corridor parameters (footprint already clear of the roads), or None for data/taipei.json."""
    ring0 = ccw(ring); ring = clear_roads(ring0) if P is None else ring0
    if ring is None or len(ring) < 3: stats['dropped'] = stats.get('dropped', 0) + 1; DUMP.append({'bid': bi, 'id': P and P['id'], 'dropped': True, 'ring0': ring0, 'h': h}); return
    ring = ccw(ring); hsh = (bi * 2654435761) & 0xffffffff; key = P['id'] if P else f'tp:{bi}'; front = set(FRONT_EDGES.get(key, ()))
    bs = BESIDE.get(key); use = 'institutional' if bs else P['use'] if P else 'institutional' if bi in GROUNDS and not front else None; lmk = P.get('landmark') if P else None
    own = 'facade_ai_' + LANDMARK_FACADE[lmk] if lmk in LANDMARK_FACADE and 'facade_ai_' + LANDMARK_FACADE[lmk] in MAT else None  # landmarks keep a facade of their own
    base = min(dem(x, y) for x, y in ring) - 1.5; top = dem(gx, gy) + (bs or {}).get('h', h); n = len(ring); street = []; norm = []
    if P is None and 37130 <= bi < 1000000:  # the entries south of Y 0 (tools/fill_yonghe.py), some on steep ground: no gap under a wall between two corners, and the roof at least one storey above the highest ground on the outline
        gr = [dem(p[0] + (q[0] - p[0]) * k / 6, p[1] + (q[1] - p[1]) * k / 6) for p, q in zip(ring, ring[1:] + ring[:1]) for k in range(6)]; base = min(base, min(gr) - 0.5)
        if top < max(gr) + 2.8: top = max(gr) + 2.8; stats['roof lifted above the slope'] = stats.get('roof lifted above the slope', 0) + 1
    for i in range(n):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]; L = math.hypot(bx - ax, by - ay) or 1e-6; norm.append(((by - ay) / L, -(bx - ax) / L, L))  # outward normal of a CCW ring
        street.append(L >= 3 and street_dist((ax + bx) / 2 + norm[i][0] * 4, (ay + by) / 2 + norm[i][1] * 4) < 6)
    lane = [bool(lane_segs) and not street[i] and norm[i][2] >= 3 and street_dist((ring[i][0] + ring[(i + 1) % n][0]) / 2 + norm[i][0] * 3, (ring[i][1] + ring[(i + 1) % n][1]) / 2 + norm[i][1] * 3, lane_segs) < 4 for i in range(n)]  # walls on a lane: windows; a shop in one house of four, a guess
    shops = P is None and not use or use == 'storefront'; details = P is None or use in ('storefront', 'residential')
    arcade = 7 <= h <= 40 and not use if P is None else bool(P['arcade']) and h >= 7 and not bs
    g0 = base + 1.5 + 4.5  # top of the ground floor
    inner = offset_ring(ring, [3.0 if (arcade and street[i]) else 0 for i in range(n)]) if arcade and any(street) else ring
    if inner is not ring and (not simple_ring(inner) or not all(pip(x, y, ring) or near_ring(x, y, ring) for x, y in inner)):
        arcade, inner = False, ring; stats['arcade_dropped'] = stats.get('arcade_dropped', 0) + 1  # folded inner ring: shop walls would stick out of the building
    # shop line of every arcaded wall street.js draws: edge -> (a, b, jamb at a, jamb at b, depth). Photos decide edge by edge (tools/streetview/arcades.py); where they change nothing, the inner ring stands
    now = {i for i in front if i < n and inner is not ring and street[i]}; said = {int(i): v for i, v in ARCADES.get(key, {}).items()} if h >= 7 else {}
    want = {i for i in front if i < n and said.get(i, i in now)}; read = want != now
    shop = arcade_lines.fit(ring, want) if read else {i: (inner[i], inner[(i + 1) % n], False, False, 3.0) for i in now}
    if read: stats['arcades_read'] = stats.get('arcades_read', 0) + 1; stats['arcade_no_room'] = stats.get('arcade_no_room', 0) + len(want - set(shop))
    DUMP.append({'bid': bi, 'id': P and P['id'], 'src': P and P['src'], 'params': P and {k: P.get(k) for k in ('roof', 'use', 'landmark', 'floors', 'arcade')}, 'ring0': ring0, 'ring': ring, 'inner': inner if inner is not ring else None, 'h': h, 'base': base, 'top': top, 'arcade': arcade and any(street), 'shop': {i: [*v[0], *v[1]] for i, v in sorted(shop.items())}, 'street': street, 'shops': bool(shops)})
    look = [bs.get('c', '#b8b5ad')[1:], {'blank': PARTY, 'public': PUBLIC, 'glass': CURTAIN}[bs['wall']]] if bs else LOOKS.get(key) or LOOKS.get(key.split('#')[0]); rgb = hexrgb(look[0] if look else WALL_RGB[(hsh // 11) % len(WALL_RGB)])
    kind = look[1] if look else PUBLIC if use in ('institutional', 'religious') else (CURTAIN if hsh % 3 == 0 else OFFICE) if h > 45 else (OFFICE if hsh % 3 == 0 else APT) if h > 24 else APT
    lead = max(front, key=lambda i: norm[i][2]) if front and all(i < n for i in front) else max((i for i in range(n) if street[i]), key=lambda i: norm[i][2], default=max((i for i in range(n) if lane[i]), key=lambda i: norm[i][2], default=None)); per = 0.0
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]; nx_, ny_, L = norm[i]; A, Bp = B(*a), B(*b)
        if i in front:  # street.js draws it; the arcade keeps its parked 機車, side by side, nose to the shops or to the street
            low = g0 if i in shop else base; OCC.quad('concrete', (*A, low), (*Bp, low), (*Bp, top), (*A, top)); stats['front'] += 1
            if i in shop:
                ia, ib, ja, jb, deep = shop[i]; Ai, Bi = B(*ia), B(*ib); OCC.quad('concrete', (*Ai, base), (*Bi, base), (*Bi, g0), (*Ai, g0)); stats['arcades'] += 1
                gj = min(base + 8.4, top - 0.3)  # above any ceiling street.js hangs
                for p, q, need in ((A, Ai, ja), (Bi, Bp, jb)):
                    if need: BACK.append((((*p, base), (*q, base), (*q, gj), (*p, gj)), ((0, 0),) * 4, PARTY + 0.5, tuple(0.8 * c for c in rgb))); stats['jambs'] = stats.get('jambs', 0) + 1  # plain wall: no window sits at the corner of a bay
                u0, u1 = (0.9, L - 0.9) if not read else (max(0.9, (ia[0] - a[0]) * -ny_ + (ia[1] - a[1]) * nx_ + 0.6), min(L - 0.9, (ib[0] - a[0]) * -ny_ + (ib[1] - a[1]) * nx_ - 0.6))
                for t, yaw in parked(random.Random(f'{key}/{i}') if read else R, u0 if shops else L, u1):
                    d = min(1.55, deep - 1.15); px, py = a[0] - ny_ * t - nx_ * d, a[1] + nx_ * t - ny_ * d; inst('scooter', *B(px, py), dem(px, py), math.atan2(-ny_, -nx_) + yaw); stats['scooters'] = stats.get('scooters', 0) + 1
            if read and i in now and shops: parked(R, 0.9, L - 0.9)  # the numbers these took before: the rest of the tile stays as it was
        elif own: bld.quad(own, (*A, base), (*Bp, base), (*Bp, top), (*A, top), [(per / 12.0, 0), ((per + L) / 12.0, 0), ((per + L) / 12.0, (top - base) / 12.8), (per / 12.0, (top - base) / 12.8)])
        elif bs and bs['wall'] == 'blank': bld.quad('stone', (*A, base), (*Bp, base), (*Bp, top), (*A, top))  # clean: the shader of the back walls would run dirt down it
        elif L > 0.05:
            seed = 0.02 + 0.9 * (((hsh >> 3) + i * 7919) % 211) / 211; k, c = kind, rgb
            flat = kind == APT and (abs(nx_ * norm[lead][0] + ny_ * norm[lead][1]) < 0.6 if lead is not None else (hsh >> 5) % 5 < 2)  # side walls between neighbours have few windows
            if flat and not street[i] and not lane[i]: k = PARTY; c = tuple(0.5 * p + 0.5 * q for p, q in zip(rgb, CEMENT))
            if kind in (OFFICE, CURTAIN, PUBLIC): seed = 0.02 + 0.9 * ((hsh >> 3) % 211) / 211  # one window type all round
            sells = (street[i] or lane[i] and (hsh >> 7) % 4 == 0) and shops; zg = g0
            if sells and P is None and 37130 <= bi < 1000000:  # south of Y 0 there are hills: the shop front stands on the ground before this wall, not on the lowest of the house; on a steep one there is none
                gr = [dem(a[0] + (b[0] - a[0]) * q / 4, a[1] + (b[1] - a[1]) * q / 4) for q in range(5)]
                if max(gr) - min(gr) > 1.8: sells = False; stats['too steep for a shop'] = stats.get('too steep for a shop', 0) + 1
                elif max(gr) - base > 2.5: zg = min(gr) + 4.5; stats['shop on its own ground'] = stats.get('shop on its own ground', 0) + 1
                sells = sells and zg < top
            back_wall(a, b, base, top, zg, k, seed, c, sells); stats['back'] += 1
        per += L
    # flat roof, rooftop water tank and stair hut
    roofs = [k for k in ('roof_ai_0', 'roof_ai_1') if k in AI]
    rm, rs = (roofs[hsh % len(roofs)], 16) if roofs else ('roof', 8)
    rk = 'flat_concrete' if bs else P['roof'] if P else 'flat_green'
    pick = lambda names: [k for k in names if k in MAT]
    if rk in ('flat_concrete', 'mixed', 'dome') and pick(('roof_concrete_a', 'roof_concrete_b', 'roof_concrete_c')): ks = pick(('roof_concrete_a', 'roof_concrete_b', 'roof_concrete_c')); rm, rs = ks[hsh % len(ks)], 16
    elif rk == 'metal_sheet' and pick(('roof_metal_red', 'roof_metal_blue', 'roof_metal_green', 'roof_metal_grey')): ks = pick(('roof_metal_red', 'roof_metal_blue', 'roof_metal_green', 'roof_metal_grey')); rm, rs = ks[(hsh // 5) % len(ks)], 8
    elif rk == 'solar' and 'roof_solar' in MAT: rm, rs = 'roof_solar', 16
    if rk == 'pitched_tile':  # hip roof over the footprint's oriented box; glazed green for palace style, slate for 紅樓
        (cx, cy), hl, hw, ang = obb(ring); cb = B(cx, cy)
        mat = {'palace': 'tile_green', 'redhouse': 'tile_slate', 'temple': 'tile_orange'}.get(lmk, 'tile_slate' if 'tile_slate' in MAT else 'tile_orange')
        mat = mat if mat in MAT else 'tile_orange'
        bld.face('roof', [(*B(x, y), top) for x, y in ring], [((x - X0) / 8, (y - Y0) / 8) for x, y in ring])
        chinese_roof(bld, mat, cb[0], cb[1], ang, hl + 0.8, hw + 0.8, top, min(6.0, max(2.5, hw * 0.55)), hip=True, lift=0.9 if lmk in ('palace', 'temple') else 0.15, steps=4, ridge_mat='gold' if lmk == 'temple' else mat)
    else:
        bld.face(rm, [(*B(x, y), top) for x, y in ring], [((x - X0) / rs, (y - Y0) / rs) for x, y in ring])
        if rk == 'dome':
            (cx, cy), hl, hw, ang = obb(ring); cb = B(cx, cy); rr = min(hl, hw) * 0.85
            bld.cyl('tile_green' if 'tile_green' in MAT else 'tile_blue', cb[0], cb[1], top, rr, rr * 0.45, 16, r2=rr * 0.75); bld.cyl('tile_green' if 'tile_green' in MAT else 'tile_blue', cb[0], cb[1], top + rr * 0.45, rr * 0.75, rr * 0.4, 16, r2=0.4)
        elif h < 60 and details and R.random() < 0.6: at = B(gx + R.uniform(-2, 2), gy + R.uniform(-2, 2)); bs or inst('tank', *at, top + 0.3, 0.0)
        if rk == 'mixed' and 'roof_metal_grey' in MAT:  # 鐵皮加蓋 on part of the roof
            (cx, cy), hl, hw, ang = obb(ring); bld.box('roof_metal_grey', *B(cx, cy), top, hl * 1.1, hw * 1.1, 2.6, ang)
        elif h < 60 and rk != 'dome' and R.random() < 0.4: turn = R.uniform(0, math.pi); bs or bld.box('concrete', *B(gx, gy), top, 3.0, 2.6, 2.8, turn)
    stats['n'] += 1

# Piers keep off the carriageways under the bridge. Where real piers stand is in no open source: a pier every 30 m is a rule, and one that
# would stand on a street is moved up to 14 m along the bridge, else made narrow, else replaced by a frame over the street, else left out.
_under = {}
for r in O['roads'] + O.get('alleys', []):
    if r[5] > 0: continue
    p_ = [(r[k] / 10, r[k + 1] / 10) for k in range(6, len(r) - 1, 2)]
    for a_, b_ in zip(p_, p_[1:]):
        for gi in range(int((min(a_[0], b_[0]) - 12) // 40), int((max(a_[0], b_[0]) + 12) // 40) + 1):
            for gj in range(int((min(a_[1], b_[1]) - 12) // 40), int((max(a_[1], b_[1]) + 12) // 40) + 1): _under.setdefault((gi, gj), []).append((a_, b_, r[4] / 20 + 0.2))
def off_streets(x, y, ux, uy, hl, hw):
    for a, b, h in _under.get((int(x // 40), int(y // 40)), ()):
        dx, dy = b[0] - a[0], b[1] - a[1]; l2 = dx * dx + dy * dy or 1
        for s_, t_ in ((-1, -1), (-1, 1), (1, -1), (1, 1), (0, -1), (0, 0), (0, 1)):
            X, Y = x + ux * hl * s_ - uy * hw * t_, y + uy * hl * s_ + ux * hw * t_; f = min(1, max(0, ((X - a[0]) * dx + (Y - a[1]) * dy) / l2))
            if math.hypot(a[0] + dx * f - X, a[1] + dy * f - Y) < h: return False
    return True
def pier_at(at, s0, L, hw):  # place along the bridge, legs [(m beside its axis, m along, m across)], how
    for q, how in ((hw, 'as is'), (min(hw, 1.0), 'narrow')):
        for d in range(0, 15):
            for sg in (1, -1):
                if 0 < s0 + sg * d < L and off_streets(*at(s0 + sg * d), 0.9, q): return s0 + sg * d, [(0, 1.8, q * 2)], how if how == 'narrow' else 'moved' if d else how
    x, y, ux, uy = at(s0); side = [next((sg * q / 2 for q in range(4, 27) if off_streets(x - uy * sg * q / 2, y + ux * sg * q / 2, ux, uy, 0.7, 0.7)), None) for sg in (1, -1)]
    return (s0, [], 'left out') if None in side else (s0, [(q, 1.4, 1.4) for q in side], 'portal')

def build_bridges():
    bld = Builder(); cnt = 0; piers = collections.Counter()
    for br in O.get('bridges', []):
        c, lay, w, g0, g1 = br[0], br[1], br[2] / 10, br[3], br[4]
        pts0 = [(br[6 + 2 * i] / 10, br[7 + 2 * i] / 10) for i in range((len(br) - 6) // 2)]
        pts = pts0[:1]  # pieces of at most 8 m, so a ramp's low end is judged where it is (華翠大橋 runs 178 m in one segment)
        for a, b2 in zip(pts0, pts0[1:]):
            m = max(1, math.ceil(math.dist(a, b2) / 8.0)); pts += [(a[0] + (b2[0] - a[0]) * q / m, a[1] + (b2[1] - a[1]) * q / m) for q in range(1, m + 1)]
        S = [0.0]
        for a, b2 in zip(pts, pts[1:]): S.append(S[-1] + math.dist(a, b2))
        L, full = S[-1], 6.5 * lay
        t0, t1 = (None if g == 0 else 0.0 if g == 1 else g / 10 for g in (g0, g1))  # height of an end: 0 free, 1 on the ground, else dm (tools/osm_finish.py)
        def hgt(sv):  # 5 % from an end's height to the deck's own; game.js deckProfile() is the same
            if t0 is not None and t1 is not None and (g0 > 1 or g1 > 1) and abs(t0 - t1) > 0.05 * L: return max(t0 + (t1 - t0) * sv / L, 0.6)
            h = full
            if t0 is not None: h = min(max(h, t0 - sv * 0.05), t0 + sv * 0.05)
            if t1 is not None: h = min(max(h, t1 - (L - sv) * 0.05), t1 + (L - sv) * 0.05)
            return max(h, 0.6)
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            if not inside((ax + bx) / 2, (ay + by) / 2): continue
            ln = math.dist(pts[i], pts[i + 1])
            if ln < 0.5: continue
            ux, uy = (bx - ax) / ln, (by - ay) / ln; nx_, ny_ = -uy, ux; hw = w / 2
            # the low tail of a ramp that runs alongside a surface street (華翠大橋 onto 艋舺大道) would stand as a 1 m
            # wall in that street's carriageway: leave it out, the ramp meets the street there anyway
            if min(hgt(S[i]), hgt(S[i + 1])) < 2.5 and street_dist((ax + bx) / 2, (ay + by) / 2) < hw: continue
            za, zb = dem(ax, ay) + hgt(S[i]), dem(bx, by) + hgt(S[i + 1])
            A = lambda off, X, Y: B(X + nx_ * off, Y + ny_ * off)
            # deck top, underside, edges and parapets
            bld.quad('deck', (*A(-hw, ax, ay), za), (*A(-hw, bx, by), zb), (*A(hw, bx, by), zb), (*A(hw, ax, ay), za))
            bld.quad('concrete', (*A(hw, ax, ay), za - 1.2), (*A(hw, bx, by), zb - 1.2), (*A(-hw, bx, by), zb - 1.2), (*A(-hw, ax, ay), za - 1.2))
            for off in (-hw, hw):
                o2 = off + (0.25 if off > 0 else -0.25)
                bld.quad('concrete', (*A(off, ax, ay), za - 1.2), (*A(off, bx, by), zb - 1.2), (*A(off, bx, by), zb + 0.9), (*A(off, ax, ay), za + 0.9))
                bld.quad('concrete', (*A(o2, ax, ay), za - 1.2), (*A(o2, bx, by), zb - 1.2), (*A(o2, bx, by), zb + 0.9), (*A(o2, ax, ay), za + 0.9))
                bld.quad('concrete', (*A(off, ax, ay), za + 0.9), (*A(off, bx, by), zb + 0.9), (*A(o2, bx, by), zb + 0.9), (*A(o2, ax, ay), za + 0.9))
            cnt += 1
        def at(sv):
            i = next((q for q in range(len(pts) - 1) if sv <= S[q + 1]), len(pts) - 2); l = S[i + 1] - S[i] or 1; f = (sv - S[i]) / l
            return pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f, (pts[i + 1][0] - pts[i][0]) / l, (pts[i + 1][1] - pts[i][1]) / l
        for k in range(1, int(L // 30) + 1):  # piers every 30 m where the deck is high enough to need them
            sv, legs, how = pier_at(at, k * 30, L, min(w * 0.6, 6.0) / 2); x, y, ux, uy = at(sv)
            if not inside(x, y): continue
            zt = dem(x, y) + hgt(sv) - 1.2; ang = math.atan2(uy, ux)
            if zt - dem(x, y) < 2: continue
            piers[how] += 1
            for off, along, wide in legs:
                q = (x - uy * off, y + ux * off); bld.box('concrete', *B(*q), dem(*q) - 0.5, along, wide, zt - dem(*q) + 0.5, ang)
            if legs: lo, hi = min(min(q[0] - q[2] / 2 for q in legs), -w * 0.45), max(max(q[0] + q[2] / 2 for q in legs), w * 0.45); m = (lo + hi) / 2; bld.box('concrete', *B(x - uy * m, y + ux * m), zt - (1.4 if how == 'portal' else 1.0), 1.8, hi - lo, 1.4 if how == 'portal' else 1.0, ang)  # pier cap
    print('bridge segments', cnt, 'piers', dict(piers))
    return bld.to_object('bridges')

lm_objs = build_landmarks(); cut_gate_passages(lm_objs); b_objs = build_buildings() + build_bridges()
# final footprints of the ordinary buildings in this tile (after road clearance, corridor parameters, dropped ones left out):
# the game draws the minimap and keeps street trees out of buildings with these instead of data/taipei.json inside the tile.
# tools/blender/footprints.py merges every <tile>.foot.json into models/taipei/footprints.json.
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
json.dump({'x0': X0, 'x1': X1, 'y0': Y0, 'y1': Y1, 'b': [[round(d['h'] * 10)] + [round(v * 10) for p in d['ring'] for v in p] for d in DUMP if not d.get('dropped')]},
          open(OUT[:-5] + '.foot.json', 'w'), separators=(',', ':'))
if os.environ.get('TGP_DUMP'):
    parts = {'back': BACK, 'inst': INST, 'faces': sum(len(o.data.polygons) for o in b_objs if not o.name.endswith('back_wall'))} if os.environ.get('TGP_DUMP_PARTS') == '1' else {}  # for tools/test/civic_check.py
    json.dump({'x0': X0, 'x1': X1, 'y0': Y0, 'y1': Y1, 'buildings': DUMP, **parts}, open(os.environ['TGP_DUMP'], 'w'))
    if os.environ.get('TGP_DUMP_ONLY') == '1': print('dumped', len(DUMP)); sys.exit(0)

# ---------- ambient occlusion baked into vertex colours (needs a ground to occlude against; the ground is not exported)
bpy.ops.mesh.primitive_plane_add(size=1); ground = bpy.context.active_object; ground.name = 'ao_ground'
gx0, gy0 = B(X0, Y0); gx1, gy1 = B(X1, Y1); ground.scale = ((gx1 - gx0) + 200, (gy1 - gy0) + 200, 1); ground.location = ((gx0 + gx1) / 2, (gy0 + gy1) / 2, min(dem(X0, Y0), dem(X1, Y1)) - 0.2)
scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.samples = 24
if os.environ.get('TGP_BAKE_GPU') == '1':  # parallel Blender instances deadlock on Metal's shader cache, so the GPU is opt-in
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.get_devices(); [setattr(d, 'use', True) for d in prefs.devices]; scn.cycles.device = 'GPU'
    except Exception as e: print('cpu bake', e)
occ = OCC.to_object('street_js')  # shades the rest, is not baked or exported
scn.world = bpy.data.worlds.new('w'); scn.world.light_settings.distance = 12.0
if CIVIC_ON:  # said in the file, so that tools/test/civic_check.py can tell a tile that still has to be rebuilt
    gone = sorted([b.get('id') or f"tp:{b['bid']}" for b in DUMP if b.get('civic')] + [k for k in TAKEN['landmarks'] if any(pip(*map(float, k[1:].split(',')), r) if k[0] == '@' else k == l['n'] for l, r in zip(LM, lm_rings))])
    if gone: bpy.context.scene['civic'] = ' '.join(gone)
for o in lm_objs + b_objs:
    o.data.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); o.data.color_attributes.active_color = o.data.color_attributes['Col']
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
bpy.data.objects.remove(ground)
for o in occ: bpy.data.objects.remove(o)
for o in b_objs:
    if o.name.startswith('buildings_back_wall'): finish_back(o)

# ---------- export
bpy.ops.object.select_all(action='SELECT')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLTF_SEPARATE', export_texture_dir='tex', use_selection=True, export_yup=True, export_apply=True,
                          export_extras=True, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=8, export_draco_normal_quantization=8, export_draco_texcoord_quantization=14,
                          export_image_format='WEBP', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
import struct
json.dump({'x0': X0, 'y0': Y0, **{k: base64.b64encode(struct.pack(f'<{len(v)}h', *v)).decode() for k, v in INST.items()}}, open(OUT[:-5] + '.inst.json', 'w'))
binf = OUT[:-5] + '.bin'
print('wrote', OUT, (os.path.getsize(OUT) + (os.path.getsize(binf) if os.path.exists(binf) else 0)) // 1024, 'KB')
