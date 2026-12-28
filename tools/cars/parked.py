"""The game's own car models -> light bodies for the cars parked along the streets: one mesh each, no pictures, a class per vertex.
  blender -b --factory-startup -P tools/cars/parked.py -- models/cars OUT_DIR
Drops every face that cannot be seen from outside, sorts the rest into classes (pictures are read once, per face), thins each class on its
own so that the edges of windows and lamps stay. Writes parked.bin and parked.json. Frame: x right... as life.js carParts: z ahead, y up.
Sources and licences: models/cars/CREDITS.md (sedan, suv: CC BY; the hatch has its windows painted on and does not thin well)."""
import bpy, bmesh, sys, json, math, mathutils as mu, numpy as np
from mathutils.bvhtree import BVHTree
SRC, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
CLS = ['paint', 'glass', 'black', 'chrome', 'lampF', 'lampR', 'tyre', 'rim', 'plate']; TRIS = {'paint': 3300, 'glass': 420, 'black': 800, 'chrome': 380, 'lampF': 260, 'lampR': 220, 'tyre': 640, 'rim': 1100, 'plate': 99}
PLATE = {'sedan': (-2.52, .80), 'suv': (-2.02, .92)}
blob, meta = b'', {}
for car in ['sedan', 'suv']:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{SRC}/{car}.glb'); V, F, K = [], [], []
    def take(o, turn, k=1, at=None):
        me = o.data; M = o.matrix_world; me.calc_loop_triangles(); n0 = len(V); R = mu.Matrix.Rotation(math.pi, 4, 'Z') if turn else mu.Matrix()
        loc = (at or M.translation).copy(); L = M.copy(); L.translation = (0, 0, 0)
        if turn is not None and o.name.startswith('wheel'): loc.y = -loc.y if turn else loc.y
        for v in me.vertices: p = R @ (L @ v.co) * k + loc; V.append(p[:])
        uv = me.uv_layers[0].data if me.uv_layers else None; px = {}
        for t in me.loop_triangles:
            m = me.materials[t.material_index]; c = m.name.replace('T_', '')
            if c.startswith('tex_'):
                if c not in px: im = next(n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'); px[c] = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)
                a = px[c]; u = sum((uv[l].uv for l in t.loops), mu.Vector((0, 0))) / 3; r, g, b = a[int(u.y * a.shape[0]) % a.shape[0], int(u.x * a.shape[1]) % a.shape[1], :3]
                if c == 'tex_body': c = 'paint' if r > .5 else 'black'
                elif c == 'tex_wheel': q = sum((me.vertices[i].co for i in t.vertices), mu.Vector()) / 3; c = 'tyre' if math.hypot(q.x, q.z) > .262 else 'rim' if r > .2 else 'black'
                else: c = c[4:]
            if car == 'suv' and c == 'chrome': continue  # lettering
            if car == 'sedan' and c == 'glass' and me.vertices[t.vertices[0]].co.x > 1.55: c = 'lampF'  # the cover is what shows
            F.append([n0 + i for i in t.vertices]); K.append(CLS.index(c if c in CLS else 'black'))
    O = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    take(O['body'], None)
    if car == 'suv':  # its own wheels are a picture on a drum: the sedan's, at its size
        hubs = {w: O[w].matrix_world.translation.copy() for w in ('wheelF', 'wheelR')}; bpy.ops.import_scene.gltf(filepath=f'{SRC}/sedan.glb'); car = 'sedan'
        for w in hubs: o = next(o for o in bpy.data.objects if o.name.startswith(w) and o not in O.values()); [take(o, t, .372 / .330, hubs[w]) for t in (False, True)]
        car = 'suv'
    else:
        for w in ('wheelF', 'wheelR'): take(O[w], False); take(O[w], True)
    V, F, K = np.array(V), np.array(F), np.array(K); T = BVHTree.FromPolygons(V.tolist(), F.tolist()); seen = np.zeros(len(F), bool); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; rad = np.linalg.norm(hi - lo) / 2 + .1
    for el in (2, 14, 32, 58, 88):  # what a passer-by, a driver or the camera above can see
        for az in range(0, 360, 20 if el < 80 else 180):
            d = mu.Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); s = d.cross(mu.Vector((0, 0, 1))).normalized(); u = s.cross(d)
            for a in np.arange(-rad, rad, .022):
                for b in np.arange(-1.3, 1.3, .022):
                    h = T.ray_cast(mu.Vector(mid) + d * rad * 1.5 + s * a + u * b, -d)
                    if h[2] is not None: seen[h[2]] = True
    P, N, C, I = [], [], [], []; rep = {}
    for ci, c in enumerate(CLS):
        f = F[(K == ci) & seen]
        if not len(f): continue
        ids, inv = np.unique(f, return_inverse=True); me = bpy.data.meshes.new(c); me.from_pydata(V[ids].tolist(), [], inv.reshape(-1, 3).tolist()); b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.002); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.001); b.to_mesh(me); b.free()
        o = bpy.data.objects.new(c, me); bpy.context.scene.collection.objects.link(o); r = TRIS[c] / max(1, len(me.polygons))
        if r < 1: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = r; d.use_collapse_triangulate = True
        nm = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); nm.shade_smooth(); nm.set_sharp_from_angle(angle=math.radians(42)); nm.calc_loop_triangles(); rep[c] = [len(f), len(nm.loop_triangles)]; key = {}
        cn = nm.corner_normals
        for t in nm.loop_triangles:
            for l in t.loops:
                p = nm.vertices[nm.loops[l].vertex_index].co; n = cn[l].vector; q = (round(p.x, 3), round(p.y, 3), round(p.z, 3), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if q not in key: key[q] = len(P); P.append((p.y, p.z, p.x)); N.append((n.y, n.z, n.x)); C.append(ci)  # Blender: x ahead, y left, z up -> x left, y up, z ahead
                I.append(key[q])
    x, y = PLATE[car]; front = max(p[2] for p in P) + .006
    for z, h, s in ((x - .004, y, -1), (front, .44, 1)):
        q = [(-.19 * s, h - .08, z), (.19 * s, h - .08, z), (.19 * s, h + .08, z), (-.19 * s, h + .08, z)]; b0 = len(P); P += q; N += [(0, 0, s)] * 4; C += [CLS.index('plate')] * 4; I += [b0, b0 + 1, b0 + 2, b0, b0 + 2, b0 + 3]
    pos = np.round(np.array(P) * 1000).astype('<i2'); nor = np.round(np.array(N) * 127).astype('i1'); assert len(P) < 65536
    meta[car] = {'nv': len(P), 'ni': len(I), 'at': len(blob)}; blob += pos.tobytes() + nor.tobytes() + np.array(C, 'u1').tobytes(); blob += b'\0' * (-len(blob) % 4); meta[car]['idx'] = len(blob); blob += np.array(I, '<u2').tobytes(); blob += b'\0' * (-len(blob) % 4)
    print('@@', car, 'tris', len(I) // 3, 'verts', len(P), 'size', np.round(np.ptp(np.array(P), 0), 2).tolist(), rep, flush=True)
open(f'{OUT}/parked.bin', 'wb').write(blob); json.dump({'classes': CLS, 'cars': meta}, open(f'{OUT}/parked.json', 'w')); print('@@ bytes', len(blob))
