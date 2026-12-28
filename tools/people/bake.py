"""Microsoft Rocketbox avatars (MIT) -> small instanced walkers. Run: blender -b --factory-startup -P bake.py -- <people dir> <out dir> <avatar> [tris]
<people dir>/raw/<avatar>/ holds the .fbx and *_color.tga, <people dir>/anim/ the clips. Out: <avatar>.npz (frames x verts positions
and normals, uv, material, triangles, walking speed); pack.py turns these into models/people/."""
import bpy, sys, os, glob, math, numpy as np
from mathutils import Matrix
P, OUT, A = sys.argv[sys.argv.index('--') + 1:][:3]; TRIS = int((sys.argv[sys.argv.index('--') + 4:] or ['1500'])[0]); sx = 'f' if 'Female' in A else 'm'; NW = 16
def load(f):
    old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f, use_anim=True, ignore_leaf_bones=False); return [o for o in bpy.data.objects if o not in old]
bpy.ops.wm.read_factory_settings(use_empty=True)
obs = load(f'{P}/raw/{A}/{A}.fbx'); arm = [o for o in obs if o.type == 'ARMATURE'][0]; mesh = max((o for o in obs if o.type == 'MESH'), key=lambda o: len(o.data.polygons))
mats = [m.name.lower() for m in mesh.data.materials]; print('MESH', mesh.name, len(mesh.data.polygons), mats, 'bones', len(arm.data.bones))
bpy.context.view_layer.objects.active = mesh; n0 = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
d = mesh.modifiers.new('dec', 'DECIMATE'); d.ratio = min(1, TRIS / n0); d.use_collapse_triangulate = True
if len(mesh.modifiers) > 1: mesh.modifiers.move(len(mesh.modifiers) - 1, 0)
with bpy.context.temp_override(object=mesh, active_object=mesh): bpy.ops.object.modifier_apply(modifier='dec')
def clip(name):
    old = set(bpy.data.actions); new = load(f'{P}/anim/{name}.fbx'); act = max(set(bpy.data.actions) - old, key=lambda a: a.frame_range[1] - a.frame_range[0]); src = [o for o in new if o.type == 'ARMATURE'][0]; return act, src
sc = bpy.context.scene
def follow(src): # the avatar's bones copy the clip's skeleton, bone by bone (same Biped names)
    for b in arm.pose.bones:
        for c in list(b.constraints): b.constraints.remove(c)
        if b.name in src.pose.bones: c = b.constraints.new('COPY_ROTATION'); c.target = src; c.subtarget = b.name
def shot():
    dg = bpy.context.evaluated_depsgraph_get(); e = mesh.evaluated_get(dg); m = e.to_mesh(); M = e.matrix_world; co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ np.array(M.to_3x3()).T + np.array(M.translation)
    cn = np.array([c.vector[:] for c in m.corner_normals]); cn = cn @ np.array(M.to_3x3().inverted()); cn /= np.linalg.norm(cn, axis=1, keepdims=True) + 1e-9; e.to_mesh_clear(); return co, cn
arm.animation_data_clear(); F = []; feet = []
act, src = clip(f'{sx}_walk_neutral_01'); f0, f1 = act.frame_range; print('WALK', f0, f1, 'fps', sc.render.fps); follow(src)
bone = lambda s: next(b for b in src.pose.bones if b.name.lower().endswith(s))
L, R, H = bone('l foot'), bone('r foot'), bone('pelvis'); tr = []
for f in range(int(f0), int(f1) + 1): sc.frame_set(f); g = src.matrix_world; tr.append([*(g @ L.head), *(g @ R.head), *(g @ H.head)])
tr = np.array(tr); rel = tr[:, 0:3] - tr[:, 6:9]; ax = int(np.argmax(np.ptp(rel[:, :2], axis=0))); s = rel[:, ax] - rel[:, ax].mean() # one cycle: autocorrelation of the left foot's swing
if len(s) > 24:
    best = min(range(18, min(len(s) - 1, 60)), key=lambda k: np.abs(s[k:] - s[:-k]).mean() + .0002 * k)
else: best = len(s) - 1
low = tr[:, 2] < np.percentile(tr[:, 2], 35); v = np.diff(rel[:, ax]); speed = float(np.ptp(rel[:, ax]) / (.6 * best / sc.render.fps)); # a foot is on the ground for 60 % of the cycle
print('CYCLE', best, 'of', len(s), 'speed', round(speed, 3), 'dir', 'xyz'[ax], np.sign(np.median(v[low[:-1]])))
def add(f): sc.frame_set(int(f), subframe=f % 1); F.append(shot())
for i in range(NW): add(f0 + i * best / NW)
for c in ('idle_neutral_01', 'cell_phone_textmessage', 'gestic_talk_neutral_01'):
    act, src = clip(f'{sx}_{c}'); follow(src); a, b = act.frame_range; add(a + (b - a) * (.5 if 'phone' in c or 'talk' in c else .1))
me = mesh.data; uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); mi = np.repeat([p.material_index for p in me.polygons], [p.loop_total for p in me.polygons]); assert all(p.loop_total == 3 for p in me.polygons)
np.savez(f'{OUT}/{A}.npz', co=np.array([c for c, _ in F], np.float32), cn=np.array([n for _, n in F], np.float32), uv=uv.reshape(-1, 2), lv=lv, mi=mi, mats=mats, speed=speed, cycle=best / sc.render.fps, ax=ax, sgn=float(np.sign(np.median(v[low[:-1]]))))
print('DONE', A, len(me.polygons), 'size', np.ptp(F[0][0], axis=0).round(2), 'min', F[0][0].min(0).round(2))
