"""Microsoft Rocketbox avatars (MIT) -> what the officers (cops_pack.py) and the pedestrians' stills and falls (people_pose.py) are made of.
Run: blender -b --factory-startup -P cops_extract.py -- <people dir> <out dir>      (raw/<avatar>/ with the .fbx, anim/ with the clips)
Out: parts.npz: bodies, heads and the cap of the officers in the rest pose, thinned out, with bones and weights; clips.npz: the world turns of the 28 bones of
riders_fall.py in every clip; skins.npz: for each pedestrian of models/people every vertex of the full avatar with bones and weights.
Frame: x ahead, y left, z up, metres."""
import bpy, sys, os, math, glob, json, numpy as np
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import riders as RD
P, OUT = RD.P, RD.OUT; A = np.array; BONES = RD.BONES; os.makedirs(OUT, exist_ok=True)
BODY = [('Police_Male_01', .955), ('Police_Male_05', .955), ('Security_Female_01', .945)]; HEAD = ['Business_Male_02', 'Male_Adult_10', 'Male_Adult_09', 'Business_Male_06', 'Female_Adult_03', 'Female_Adult_11']
LOD = dict(near=(800, 430, 190), mid=(250, 90, 34))
CLIPS = ['walk_neutral_01', 'idle_neutral_01', 'idle_neutral_02', 'idle_look_around_01', 'gestic_talk_neutral_01', 'gestic_talk_relaxed_01', 'idle_touch_face_01', 'idle_nervous_01', 'cell_phone_textmessage']; EXTRA = ['cell_phone_talk_01', 'cell_phone_listen_01']


class Part(RD.Av): # one material of an avatar, thinned out
    def __init__(s, name, size, want, tris): s.want = want; super().__init__(name, size, 0, tris)
    def thin(s, tris):
        import bmesh
        me = s.me; bpy.context.view_layer.objects.active = me; co = s.verts(); s.eye = (s.rest['LEye'].translation + s.rest['REye'].translation) / 2; bm = bmesh.new(); bm.from_mesh(me.data); keep = [i for i, m in enumerate(s.mats) if m == s.want]
        kill = [f for f in bm.faces if f.material_index not in keep]
        if s.want == 'body' and s.name == 'Security_Female_01': # the holster at the thigh looks like something in the hand
            uv = bm.loops.layers.uv.active; kill += [f for f in bm.faces if f.material_index in keep and all(.36 < l[uv].uv[0] < .575 and l[uv].uv[1] < .19 for l in f.loops)]
        if s.want == 'head': # what the cap hides goes: everything above its rim (rim())
            for f in bm.faces:
                if f.material_index in keep and min(co[v.index][2] - rim(co[v.index][0] - s.eye.x, s.eye.z) for v in f.verts) > .012: kill.append(f)
            uv = bm.loops.layers.uv.active # the inside of the mouth is never seen, the eyeballs only from near
            for f in bm.faces:
                u, v = [sum(l[uv].uv[k] for l in f.loops) / len(f.loops) for k in (0, 1)]
                if f.material_index in keep and v < .38 and (u < .19 or tris < 200 and u < .37): kill.append(f)
        bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES'); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me.data); bm.free(); n = len(me.data.polygons)
        if tris and tris < n:
            W = s.weights(); g = me.vertex_groups.new(name='thin')
            for i, q in enumerate(W): hand = sum(w for b, w in q.items() if 'Finger' in b or b.endswith('Hand')); g.add([i], 1 - (.4 if tris > 400 else 0) * min(1, hand), 'REPLACE')
            d = me.modifiers.new('dec', 'DECIMATE'); d.vertex_group = 'thin'; d.vertex_group_factor = 1.; d.use_collapse_triangulate = True; me.modifiers.move(len(me.modifiers) - 1, 0); lo, hi = 0., 1.
            for _ in range(12): d.ratio = (lo + hi) / 2; e = me.evaluated_get(bpy.context.evaluated_depsgraph_get()); c = len(e.to_mesh().polygons); e.to_mesh_clear(); lo, hi = (d.ratio, hi) if c < tris else (lo, d.ratio)
            with bpy.context.temp_override(object=me, active_object=me): bpy.ops.object.modifier_apply(modifier='dec')
            me.vertex_groups.remove(me.vertex_groups['thin'])
    def out(s):
        me = s.me.data; W = s.weights(); bi, bw = RD.skin(s, W, 0); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv)
        return dict(co=s.verts(), tri=lv.reshape(-1, 3), uv=uv.reshape(-1, 2), bi=bi, bw=bw, heads=A([s.rest[n].translation for n in BONES]), rot=A([s.rest[n].to_3x3().normalized() for n in BONES]), eye=A(s.eye), jaw=A(s.rest['MJaw'].translation))


def rim(dx, ez): return ez + .052 - .040 * min(1, max(0, (.02 - dx) / .12)) - .010 * min(1, max(0, (-.10 - dx) / .06)) # the edge of the cap: above the brow, lower at the nape


def parts():
    R = {}
    for lod, (tb, th, tc) in LOD.items():
        jobs = [('body', n, k, 'body', tb) for n, k in BODY] + [('head', n, .955 if 'Male' in n and 'Fe' not in n else .945, 'head', th) for n in HEAD] + [('cap', 'Security_Female_01', .945, 'hat', tc)]
        if lod == 'mid': jobs = [j for j in jobs if j[1] in ('Police_Male_01', 'Police_Male_05', 'Security_Female_01', 'Business_Male_02', 'Female_Adult_11')]
        for kind, n, k, mat, t in jobs:
            p = Part(n, k, mat, t); o = p.out(); print('PART', lod, kind, n, 'tris', len(o['tri']), 'verts', len(o['co']), 'min', o['co'].min(0).round(3), 'max', o['co'].max(0).round(3), 'eye', o['eye'].round(3)); [R.__setitem__(f'{lod}/{kind}/{n}/{q}', v) for q, v in o.items()]
    np.savez(OUT + '/parts.npz', **R)


def clips():
    R = {}
    for sx in 'mf':
        for c in CLIPS + (EXTRA if sx == 'm' else []):
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{P}/anim/{sx}_{c}.fbx', use_anim=True, ignore_leaf_bones=False); arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; act = max(bpy.data.actions, key=lambda a: a.frame_range[1] - a.frame_range[0]); f0, f1 = map(int, act.frame_range); sc = bpy.context.scene; T, H = [], []; turn = Matrix.Rotation(math.pi / 2, 4, 'Z'); step = 1 if 'walk' in c else 3
            pre = next(b.name for b in arm.pose.bones if b.name.endswith('Pelvis'))[:-6]
            for f in range(f0, f1 + 1, step): sc.frame_set(f); M = [turn @ arm.matrix_world @ arm.pose.bones[pre + n].matrix for n in BONES]; T.append([m.to_3x3().normalized() for m in M]); H.append([m.translation for m in M])
            R[f'{sx}/{c}/rot'] = A(T); R[f'{sx}/{c}/pos'] = A(H); R[f'{sx}/{c}/fps'] = sc.render.fps / step; print('CLIP', sx, c, len(T), 'at', sc.render.fps / step, 'pelvis', A(H)[0, 0].round(3))
    np.savez(OUT + '/clips.npz', **R)


def skins():
    R = {}
    for n in [p['name'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../models/people/people.json')))['people']]:
        class Whole(RD.Av):
            def thin(s, tris): s.eye = (s.rest['LEye'].translation + s.rest['REye'].translation) / 2
        a = Whole(n, 1., 0, 0); W = a.weights(); bi, bw = RD.skin(a, W, 0); me = a.me.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', T); print('SKIN', n, len(W))
        for q, v in dict(co=a.verts(), bi=bi, bw=bw, tri=T.reshape(-1, 3), heads=A([a.rest[b].translation for b in BONES]), rot=A([a.rest[b].to_3x3().normalized() for b in BONES])).items(): R[f'{n}/{q}'] = v
    np.savez(OUT + '/skins.npz', **R)


def base(): # the bones in the 19 frames of models/people (bake.py), and in more of them for people_pose.py
    R = {}
    for sx in 'mf':
        for c, fr in (('walk_neutral_01', None), ('idle_neutral_01', .1), ('cell_phone_textmessage', .5), ('gestic_talk_neutral_01', .5)):
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{P}/anim/{sx}_{c}.fbx', use_anim=True, ignore_leaf_bones=False); arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; act = max(bpy.data.actions, key=lambda a: a.frame_range[1] - a.frame_range[0]); a, b = act.frame_range; sc = bpy.context.scene; turn = Matrix.Rotation(math.pi / 2, 4, 'Z'); pre = next(b.name for b in arm.pose.bones if b.name.endswith('Pelvis'))[:-6]
            n = {round(p['cycle'] * 30) for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../models/people/people.json')))['people'] if ('Fe' in p['name']) == (sx == 'f')}; assert len(n) == 1; n = n.pop()
            for f in [int(a) + i * n / 16 for i in range(16)] if fr is None else [a + (b - a) * fr]: sc.frame_set(int(f), subframe=f % 1); R.setdefault(sx, []).append([(turn @ arm.matrix_world @ arm.pose.bones[pre + q].matrix).to_3x3().normalized() for q in BONES])
    np.savez(OUT + '/base.npz', **{k: A(v) for k, v in R.items()}); print('BASE', {k: A(v).shape for k, v in R.items()})


if __name__ == '__main__': only = os.environ.get('ONLY', 'parts,clips,skins,base'); [globals()[f]() for f in only.split(',')]
