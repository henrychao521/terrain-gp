"""Real car models -> one light GLB each for the leisure mode.
  blender -b --factory-startup -P tools/cars/convert.py -- SRC_DIR OUT_DIR car
Keeps what is seen from outside, sorted into a few named materials the game replaces (paint, glass, black, chrome, lampF, lampR,
tyre, rim, plate; tex_* keep their picture), scales the car to its real wheelbase, x ahead / y up in the GLB, and gives the left
wheels as their own nodes (wheelF, wheelR). Sources and licences: models/cars/CREDITS.md."""
import bpy, bmesh, sys, os, math, mathutils as mu, numpy as np
SRC, OUT, CAR = sys.argv[sys.argv.index('--') + 1:][:3]
D = None
CFG = {
  'sport': dict(uid='d01b2544', front='-Y', wb=2.450, L=4.491, tris=62000, wtris=7000, rear=True,
    mat={'paint': 'paint', 'tex_shiny': 'tex_lamp', 'window': 'glass', 'full_black': 'black', 'logo': 'tex_logo', 'silver': 'chrome', 'plastic': 'black', 'coat': D, 'lights': 'lamp', 'glass': D, 'rubber': 'tyre', 'Material.001': D, 'license': 'plate', 'Material': D},
    drop=['Plane.002_0', 'Plane.003_0', 'Plane.004_0', 'Cube.001_0', 'Cube.002_0', 'boot.006_0'], wheel=['Cylinder.']),
  'sedan': dict(uid='119c5e10', front='+Y', wb=2.874, L=4.879, tris=62000, wtris=6000,
    mat={'mat_body': 'paint', 'mat_bottom': 'black', 'mat_chrome': 'chrome', 'mat_glass': 'glass', 'mat_lights': 'tex_lamp', 'mat_lights_glass2': D, 'mat_lights_glass': D, 'mat_plastic': 'black', 'mat_rubber': 'black', 'mat_brakes': D, 'mat_tires': 'tyre', 'mat_wheels': 'rim'},
    wheel=['mesh_Wheel'], drop=[]),
  'hatch': dict(uid='b2627449', front='+Y', wb=2.467, L=3.655, tris=40000, wtris=6000, src='R',
    mat={'material': 'tex_body', 'material_2': 'rim', 'Tread': 'tyre', 'Disk_Brake': D, 'Interior': D}, wheel=['Tyre_'], drop=['Front_Glass_Car_0']),
  'suv': dict(uid='e0bb0911', front='-Y', wb=2.660, L=4.365, tris=40000, wtris=6000,
    mat={'Car_Body': 'tex_body', 'Glass': 'glass', 'Ligths': 'tex_lamp', 'Tire': 'tex_wheel', 'Car_Bottom': 'black', 'Blockers': 'black', 'RootNode': 'black', '13_-_Default': 'chrome'}, wheel=['LP Tyre'], drop=[], glass_above=1.06),
  'retro': dict(uid='4606659f', front='-Y', wb=1.840, L=2.970, tris=60000, wtris=7000, src='R',
    mat={'Carrozzeria': 'paint', 'Chromo': 'chrome', 'FRaroAvanti': 'lamp', 'material': 'lampR', 'Ruota': 'tex_wheel', 'Targa': 'plate', 'VetriCar': 'glass', 'Volante': 'black', 'Yellow': 'amber', 'Fabric': D, 'Gomma': 'black', 'Logo': 'tex_logo'},
    wheel=['Object_17', 'Object_18', 'Object_19', 'Object_20'], drop=['Object_23']),
}
C = CFG[CAR]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{SRC}/{C['uid']}.glb")
rot = mu.Matrix.Rotation(math.radians(90 if C['front'] == '-Y' else -90), 4, 'Z')
body, wheels = [], []
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    mt = o.data.materials[0].name if o.data.materials else ''; cls = C['mat'].get(mt)
    if not cls or any(o.name.startswith(d) and (o.name == d or not d.endswith('0')) for d in C['drop']): continue
    me = o.data.copy(); me.transform(rot @ o.matrix_world); isw = any(o.name.startswith(w) for w in C['wheel'])
    if (rot @ o.matrix_world).determinant() < 0: me.flip_normals()
    (wheels if isw else body).append((o.name, cls, me))
def bounds(ms):
    P = np.concatenate([np.array([v.co[:] for v in m.vertices]) for m in ms]); return P.min(0), P.max(0)
tl, th = bounds([m for _, c, m in wheels if c in ('tyre', 'tex_wheel')])
mid = (tl[0] + th[0]) / 2
def split(me, keep):  # faces whose centre passes keep(centre)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if not keep(f.calc_center_median())], context='FACES'); m = me.copy(); b.to_mesh(m); b.free(); return m
yc = (tl[1] + th[1]) / 2
def axle(front):
    return [(n, c, split(m, lambda p: (p.x > mid) == front and p.y > yc)) for n, c, m in wheels]  # +y in Blender = left
F, R = axle(True), axle(False); F = [x for x in F if len(x[2].polygons)]; R = [x for x in R if len(x[2].polygons)]
def hub(W): lo, hi = bounds([m for _, c, m in W if c in ('tyre', 'tex_wheel')]); return (lo + hi) / 2, hi - lo
(hF, sF), (hR, sR) = hub(F), hub(R)
if C.get('src') == 'R': F = [(n, c, m.copy()) for n, c, m in R]; oF = hR
else: oF = hF
k = C['wb'] / (hF[0] - hR[0]); rad = sR[2] / 2; ground = hR[2] - rad; ox = (hF[0] + hR[0]) / 2
print('@@', CAR, 'scale', k, 'wheel r', rad * k, 'track', (hF[1] - yc) * 2 * k, (hR[1] - yc) * 2 * k)
def mat(name, src=None):
    m = bpy.data.materials.get('T_' + name) or bpy.data.materials.new('T_' + name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    if name.startswith('tex_') and src and not m.get('done'):
        im = [n.image for n in bpy.data.materials[src].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
        base = None; q = [l.from_node for l in next(n for n in bpy.data.materials[src].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].links]
        while q and not base:
            n = q.pop(0)
            if n.type == 'TEX_IMAGE': base = n.image
            q += [l.from_node for i in n.inputs for l in i.links]
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = recolour(name, base or im[0]); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); m['done'] = 1
    return m
def recolour(name, im):
    w, h = im.size; a = np.array(im.pixels[:], np.float32).reshape(h, w, 4); r, g, b = a[..., 0], a[..., 1], a[..., 2]; mx, mn = a[..., :3].max(-1), a[..., :3].min(-1); n = CAR + name
    A = np.ones((h, w), np.float32)
    if name == 'tex_body' and CAR == 'hatch':  # worn red paint -> clean red; painted-on windows -> dark glass. alpha: 1 paint, .5 trim, 0 glass
        def grow(m, n, least=False):  # square dilation / erosion
            m = m.copy()
            for ax in (0, 1):
                c = np.cumsum(np.pad(m.astype(np.int32), [(n + 1, n) if i == ax else (0, 0) for i in (0, 1)], mode='edge'), ax); d = np.take(c, range(2 * n + 1, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - 2 * n - 1), ax); m = d > (2 * n if least else 0)
            return m
        close = lambda m, n: grow(grow(m, n), n, True)
        red = (r > .18) & (r > g * 1.9) & (r > b * 1.7); blue = (b > r * 1.12) & (b > .12)
        for i, v in enumerate((.60, .035, .045)): a[..., i] = np.where(red, v, a[..., i])
        blue = close(blue, 22); dk = close(mx < .16, 12) & ~red & ~blue; fill = close(red, 9) & (mx > .2) & ~blue
        for i, v in enumerate((.60, .035, .045)): a[..., i] = np.where(fill, v, a[..., i])
        for i in range(3): a[..., i] = np.where(dk & ~fill, np.minimum(a[..., i], .07), a[..., i])
        seal = grow(blue, 14) & ~close(red, 9) & (mx > .12)
        for i in range(3): a[..., i] = np.where(seal, .03, a[..., i])
        rust = ~red & ~blue & ~seal & (r > b * 1.5) & (r > .2) & (r > g * 1.25)
        for i, v in enumerate((.60, .035, .045)): a[..., i] = np.where(rust, v, a[..., i])
        for i, v in enumerate((.02, .026, .03)): a[..., i] = np.where(blue, v, a[..., i])
        mx2, mn2 = a[..., :3].max(-1), a[..., :3].min(-1); pale = (mx2 > .16) & (mx2 - mn2 < mx2 * .5)  # what is left of the bare metal and dust
        def share(m, n):
            m = m.astype(np.float32)
            for ax in (0, 1): c = np.cumsum(np.pad(m, [(n + 1, n) if i == ax else (0, 0) for i in (0, 1)], mode='edge'), ax); m = np.take(c, range(2 * n + 1, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - 2 * n - 1), ax)
            return m
        isred = a[..., 0] > a[..., 1] * 3; near = share(isred & (a[..., 0] > .4), 14) > share(mx2 < .12, 14)
        for i, v in enumerate((.60, .035, .045)): a[..., i] = np.where(pale & near, v, np.where(pale, .03, a[..., i]))
    if name == 'tex_body' and CAR == 'suv':
        p = (abs(r - .355) < .05) & (abs(g - .33) < .05) & (abs(b - .325) < .05); print('@@ paint px', p.mean())
        for i, v in enumerate((.80, .81, .80)): a[..., i] = np.where(p, v, a[..., i])
    a[..., 3] = 1
    s = 1024 if name == 'tex_body' else 512; o = bpy.data.images.new(n, w, h); o.pixels = a.ravel(); 
    if w > s: o.scale(s, s)
    o.file_format = 'PNG'; o.pack(); return o
SRCM = {v: k_ for k_, v in C['mat'].items() if v}
if CAR == 'hatch': SRCM['tex_lamp'] = 'material'
def build(name, parts, origin, tris):
    objs = []
    for n, cls, me in parts:
        me = me.copy(); me.transform(mu.Matrix.Diagonal((k, k, k, 1)) @ mu.Matrix.Translation(-mu.Vector(origin)))
        if cls == 'glass' and C.get('glass_above'):  # no smoked cover over the lamps: drop whole panes that sit low
            b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0004); b.faces.ensure_lookup_table(); seen = set(); bad = []
            for f in b.faces:
                if f in seen: continue
                st, isle = [f], []; seen.add(f)
                while st:
                    g = st.pop(); isle.append(g)
                    for e in g.edges:
                        for h in e.link_faces:
                            if h not in seen: seen.add(h); st.append(h)
                z = sum(g.calc_center_median().z for g in isle) / len(isle); print('@@ pane', len(isle), round(z, 2), round(sum(g.calc_center_median().x for g in isle) / len(isle), 2))
                if z < C['glass_above']: bad += isle
            bmesh.ops.delete(b, geom=bad, context='FACES'); b.to_mesh(me); b.free()
        if n == 'Object011_Car_0': cls = 'lampR'
        if n == 'headlight_Car_0': cls = 'tex_lamp'
        q = [('lampR' if cls == 'lampR' else cls, me)]
        if cls in ('lamp', 'tex_lamp'): t = 'tex_lamp' if cls == 'tex_lamp' else 'lamp'; q = [(t + 'F', split(me, lambda p: p.x > 0)), (t + 'R', split(me, lambda p: p.x <= 0))]
        for c, m in q:
            if not len(m.polygons): continue
            if c in ('black', 'chrome', 'rim') and name == 'body':  # drop what sits inside the shell
                pass
            m.materials.clear(); m.materials.append(mat(c, SRCM.get(cls))); m.polygons.foreach_set('material_index', [0] * len(m.polygons)); o = bpy.data.objects.new(n, m); bpy.context.scene.collection.objects.link(o); objs.append(o)
    total = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons); ratio = min(1, tris / total)
    for o in objs:
        for uv in list(o.data.uv_layers)[1:]: o.data.uv_layers.remove(uv)
        t = sum(len(p.vertices) - 2 for p in o.data.polygons); r = min(1, max(ratio, 260 / max(t, 1)))
        b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0004); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.0002); b.to_mesh(o.data); b.free()  # glTF splits vertices at every seam
        if 'custom_normal' in o.data.attributes: o.data.attributes.remove(o.data.attributes['custom_normal'])
        if r < .98: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = r; d.use_collapse_triangulate = True
        dg = bpy.context.evaluated_depsgraph_get(); nm = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = nm
        nm.shade_smooth(); nm.set_sharp_from_angle(angle=math.radians(38)); w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60
        dg = bpy.context.evaluated_depsgraph_get(); nm = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = nm
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True); [setattr(l, 'name', 'UVMap') for l in o.data.uv_layers]
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name
    print('@@', name, 'tris', total, '->', sum(len(p.vertices) - 2 for p in o.data.polygons)); return o
old = [o for o in bpy.data.objects]
for o in old: bpy.data.objects.remove(o)
out = [build('body', body, (ox, yc, ground), C['tris']), build('wheelF', F, oF, C['wtris']), build('wheelR', R, hR, C['wtris'])]
out[1].location = ((hF[0] - ox) * k, (hF[1] - yc) * k, rad * k); out[2].location = ((hR[0] - ox) * k, (hR[1] - yc) * k, rad * k)
P = [v.co for v in out[0].data.vertices]; print('@@ size', [round(max(p[i] for p in P) - min(p[i] for p in P), 3) for i in range(3)], 'x', round(min(p.x for p in P), 3), round(max(p.x for p in P), 3), 'real L', C['L'])
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in out]
bpy.ops.export_scene.gltf(filepath=f'{OUT}/{CAR}.glb', use_selection=True, export_yup=True, export_apply=True, export_image_format='JPEG', export_jpeg_quality=86, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7, export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12)
print('@@ bytes', os.path.getsize(f'{OUT}/{CAR}.glb'))
