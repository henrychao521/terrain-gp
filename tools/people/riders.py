"""Microsoft Rocketbox avatars (MIT) -> scooter riders. Run: blender -b --factory-startup -P riders.py -- <people dir> <out dir>
<people dir>/raw/<avatar>/ holds the .fbx and *_color.tga. Out: riders.npz, which riders_pack.py turns into models/riders/riders.*
Each avatar is thinned out, put on the scooter of scooter.py by its own skeleton (hands on the grips, seat on the saddle, feet on the floor)
in three still poses with one topology: 0 riding, 1 standing at a light with the left foot on the road, 2 on the back seat. The hair is taken
off and a helmet goes over the head. Frame: x ahead, y left, z up, metres, as scooter.py."""
import bpy, sys, os, math, glob, numpy as np
from mathutils import Matrix, Vector, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import scooter as SC
P, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
# avatar: size, height of the hem of the top in the avatar's own frame, helmet ('visor' down, or 'peak'), a mask or not
CAST = [('Male_Adult_08', .955, .885, 'visor', 0), ('Female_Adult_08', .965, .895, 'peak', 1), ('Male_Adult_09', .955, .875, 'peak', 1), ('Female_Adult_12', .965, .900, 'visor', 0), ('Male_Adult_01', .955, .895, 'peak', 0), ('Female_Adult_14', .965, .900, 'visor', 1)]
LODS = [('near', 1130, CAST), ('mid', 300, CAST[:2]), ('far', 78, CAST[:1])]
V = Vector; Ry = lambda d: Matrix.Rotation(math.radians(d), 3, 'Y'); Rz = lambda d: Matrix.Rotation(math.radians(d), 3, 'Z'); Rx = lambda d: Matrix.Rotation(math.radians(d), 3, 'X'); A = np.array
# the bones that a falling body keeps (riders_fall.py): the face goes with the head, four fingers bend as one, in two joints
BONES = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [f'{c} {n}' for c in 'LR' for n in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger0', 'Finger2', 'Finger21', 'Thigh', 'Calf', 'Foot', 'Toe0')]
SOLID = dict(shell=1, dark=2, visor=3, mask=4)


class Av:
    def __init__(s, name, size, hem, tris):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{P}/raw/{name}/{name}.fbx', use_anim=False, ignore_leaf_bones=False)
        s.arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; s.me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons)); s.name = name
        s.arm.matrix_world = Matrix.Scale(size, 4) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ s.arm.matrix_world; bpy.context.view_layer.update(); s.k = size
        s.rest = {b.name[6:]: (s.arm.matrix_world @ b.matrix_local).copy() for b in s.arm.data.bones if b.name.startswith('Bip01 ')}; s.B = {n: s.arm.pose.bones['Bip01 ' + n] for n in s.rest}
        s.mats = [m.name.split('_')[-1].lower() for m in s.me.data.materials]; s.thin(tris)
    def h(s, n): return (s.arm.matrix_world @ s.B[n].matrix).translation.copy()
    def rot(s, n, R): # turn a bone about its head by R (world)
        b = s.B[n]; M = s.arm.matrix_world @ b.matrix; t = M.translation.copy(); b.matrix = s.arm.matrix_world.inverted() @ (Matrix.Translation(t) @ R.to_4x4() @ Matrix.Translation(-t) @ M); bpy.context.view_layer.update()
    def set(s, n, D): # the rest attitude turned by D (world)
        b = s.B[n]; M = s.arm.matrix_world @ b.matrix; R = D @ s.rest[n].to_3x3().normalized() @ M.to_3x3().normalized().inverted(); s.rot(n, R)
    def aim(s, n, a, b): s.rot(n, a.rotation_difference(b).to_matrix())
    def reset(s):
        for b in s.arm.pose.bones: b.matrix_basis = Matrix()
        bpy.context.view_layer.update()
    def verts(s): dg = bpy.context.evaluated_depsgraph_get(); e = s.me.evaluated_get(dg); m = e.to_mesh(); co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', co); M = A(e.matrix_world); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); return co
    def weights(s): # per vertex: weight per group of bones
        gn = {g.index: g.name[6:] for g in s.me.vertex_groups}; W = []
        for v in s.me.data.vertices: W.append({gn[g.group]: g.weight for g in v.groups if g.group in gn})
        return W
    def thin(s, tris): # hair cards and lashes go, then the skull that the helmet hides, then the rest is decimated: face and hands keep more
        import bmesh
        me = s.me; bpy.context.view_layer.objects.active = me; co = s.verts(); eye = (s.rest['LEye'].translation + s.rest['REye'].translation) / 2; s.eye = eye; s.top0 = co[:, 2].max(); W = s.weights(); hd = A([sum(w for n, w in q.items() if n not in ('Neck',) and s.isa(n, 'Head')) for q in W])
        s.jaw = s.rest['MJaw'].translation; hv = co[(hd > .9)]; near = hv[np.abs(hv[:, 2] - eye.z - .02) < .03]; s.hx = (near[:, 0].min() + near[:, 0].max()) / 2; s.hw = near[:, 1].max()
        bm = bmesh.new(); bm.from_mesh(me.data); bm.verts.ensure_lookup_table(); op = [i for i, m in enumerate(s.mats) if m == 'opacity']; kill = []
        for f in bm.faces:
            c = co[[v.index for v in f.verts]]; hh = hd[[v.index for v in f.verts]].min(); r = rim(math.atan2(abs(c[:, 1].mean()), c[:, 0].mean() - s.hx), eye.z)
            if f.material_index in op or hh > .5 and c[:, 2].min() > r + .022 or hh > .5 and c[:, 0].max() < s.hx - .035 and c[:, 2].min() > eye.z - .070: kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me.data); bm.free()
        W = s.weights(); g = me.vertex_groups.new(name='thin'); far = tris < 600
        for i, q in enumerate(W): hand = sum(w for n, w in q.items() if 'Finger' in n or n.endswith('Hand')); head = sum(w for n, w in q.items() if s.isa(n, 'Head')); g.add([i], 1 if far else 1 - .55 * min(1, hand) - .45 * min(1, head), 'REPLACE')
        n = len(me.data.polygons); lo, hi = 0.0, 1.0; d = me.modifiers.new('dec', 'DECIMATE'); d.vertex_group = 'thin'; d.vertex_group_factor = 1.0; d.use_collapse_triangulate = True; me.modifiers.move(len(me.modifiers) - 1, 0)
        for _ in range(12): # the ratio that leaves as many triangles as asked for
            d.ratio = (lo + hi) / 2; dg = bpy.context.evaluated_depsgraph_get(); e = me.evaluated_get(dg); c = len(e.to_mesh().polygons); e.to_mesh_clear(); lo, hi = (d.ratio, hi) if c < tris else (lo, d.ratio)
        with bpy.context.temp_override(object=me, active_object=me): bpy.ops.object.modifier_apply(modifier='dec')
        me.vertex_groups.remove(me.vertex_groups['thin'])
    def isa(s, n, root):
        b = s.arm.data.bones.get('Bip01 ' + n)
        while b:
            if b.name == 'Bip01 ' + root: return True
            b = b.parent
        return False
    def move(s, d): b = s.B['Pelvis']; b.matrix = s.arm.matrix_world.inverted() @ Matrix.Translation(d) @ s.arm.matrix_world @ b.matrix; bpy.context.view_layer.update()
    def limb(s, a, b, c, T, pole): # two bones reach T, bending towards the pole
        S, E, W = s.h(a), s.h(b), s.h(c); l1, l2 = (E - S).length, (W - E).length; d = T - S; L = min(d.length, (l1 + l2) * .995); u = d.normalized(); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); p = pole - u * pole.dot(u); p.normalize(); e = S + u * x + p * math.sqrt(max(0, l1 * l1 - x * x))
        s.aim(a, (E - S), (e - S)); E = s.h(b); s.aim(b, (s.h(c) - E), (S + u * L - E)); return (d.length - L)
    def hand(s, sd, G, ax, nrm, pole, curl, twist=.45, gap=.034, reach=.080):
        """palm at G: ax the way the hand points, nrm out of its back"""
        c = 'L' if sd > 0 else 'R'; k = s.k; ax = ax.normalized(); nrm = (nrm - ax * nrm.dot(ax)).normalized(); T = G - ax * reach * k + nrm * gap; miss = s.limb(f'{c} UpperArm', f'{c} Forearm', f'{c} Hand', T, pole)
        def basis(): w = s.h(f'{c} Hand'); f = [s.h(f'{c} Finger{i}') for i in (1, 2, 3, 4)]; a = (sum(f, V()) / 4 - w).normalized(); x = (f[0] - f[3]); x = (x - a * x.dot(a)).normalized(); return a, x, a.cross(x) * sd  # x towards the index finger
        a, x, n = basis(); fa = (s.h(f'{c} Hand') - s.h(f'{c} Forearm')).normalized()
        want = Matrix((ax, nrm.cross(ax) * sd, nrm)).transposed(); have = Matrix((a, n.cross(a) * sd, n)).transposed(); R = want @ have.inverted(); q = R.to_quaternion(); tw = 2 * math.atan2(V((q.x, q.y, q.z)).dot(fa), q.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi
        s.rot(f'{c} Forearm', Matrix.Rotation(tw * twist, 3, fa)); a, x, n = basis(); have = Matrix((a, n.cross(a) * sd, n)).transposed(); s.rot(f'{c} Hand', want @ have.inverted()); lat = nrm.cross(ax)
        for f in (1, 2, 3, 4):
            for j, d in zip(('', '1', '2'), curl): s.rot(f'{c} Finger{f}{j}', Matrix.Rotation(math.radians(d), 3, lat))
        return miss
    def thumb(s, sd, G, tan): # the thumb goes round the grip from below
        c = 'L' if sd > 0 else 'R'
        for j, off in (('', V((-.010, -.018 * sd, -.004))), ('1', V((.012, -.004 * sd, -.024)))): n = f'{c} Finger0{j}'; ch = f'{c} Finger0' + {'': '1', '1': '2'}[j]; s.aim(n, s.h(ch) - s.h(n), G + off - s.h(n))
    def foot(s, sd, T, pole, out, pitch=0.0):
        c = 'L' if sd > 0 else 'R'; m = s.limb(f'{c} Thigh', f'{c} Calf', f'{c} Foot', T, pole); s.set(f'{c} Foot', Rz(out * sd) @ Ry(pitch)); s.set(f'{c} Toe0', Rz(out * sd) @ Ry(pitch * .25)); return m


def rim(ph, ez): # lower edge of the helmet over the azimuth (0: ahead): the brow in front, below the ears at the side, the nape behind
    d = math.degrees(abs(ph)); t = min(1, max(0, (d - 50) / 20)); t = t * t * (3 - 2 * t); return ez + .036 - t * (.036 + .078) - .018 * min(1, max(0, (d - 95) / 60))


def helmet(a, kind, mask, lod):
    """in the avatar's rest frame: points, faces, what each is made of; it hangs on the head bone"""
    ez, cx = a.eye.z, a.hx - .004; cz = ez + .030; top = max(a.top0, ez + .108) + .024; hh = min(top, ez + .154) - cz; b = max(.123, a.hw + .031); PT, FC, KD = [], [], []
    def pt(ph, z, g=1.0): u = (z - cz) / hh; r = max(0, 1 - abs(u) ** 2.08) ** (1 / 2.08) if u > 0 else 1 - .16 * ((cz - z) / .12) ** 2; lx = .142 if math.cos(ph) > 0 else .150; return [cx + math.cos(ph) * lx * r * g, math.sin(ph) * b * r * g, cz + (z - cz) * (g if u > 0 else 1)]
    def sheet(R, k, wrap=False, out=1):
        n0 = len(PT); ni, nj = len(R), len(R[0]); [PT.extend(r) for r in R]
        for i in range(ni - 1):
            for j in range(nj if wrap else nj - 1): q = (j + 1) % nj; f = [n0 + i * nj + j, n0 + (i + 1) * nj + j, n0 + (i + 1) * nj + q, n0 + i * nj + q]; FC.append(f if out > 0 else f[::-1]); KD.append(k)
        return n0
    H = [0, 22, 43, 52, 60, 68, 84, 108, 136, 160, 180] if lod == 0 else [0, 48, 66, 110, 180] if lod == 1 else [0, 60, 120, 180]; az = [math.radians(d) for d in H] + [-math.radians(d) for d in H[-2:0:-1]]; T = [.05, .28, .55, .80, 1] if lod == 0 else [.12, .60, 1] if lod == 1 else [.3, 1]
    rows = []
    for t in T: # rows from the crown down to the rim: even steps in the angle above the middle
        row = []
        for p in az: zr = rim(p, ez); s0 = t * (math.pi / 2 + max(0, (cz - zr) / .15)); z = cz + hh * math.cos(min(s0, math.pi / 2)) if s0 < math.pi / 2 else cz - (s0 - math.pi / 2) * .15; row.append(pt(p, max(z, zr) if t < 1 else zr))
        rows.append(row)
    n0 = sheet(rows, 'shell', True); c = len(PT); PT.append([cx - .006, 0, cz + hh]); m = len(az)
    for j in range(m): FC.append([c, n0 + j, n0 + (j + 1) % m]); KD.append('shell')
    if lod < 2: # the lip and the lining
        inn = [[cx + (x - cx) * .86, y * .86, z + .012] for x, y, z in rows[-1]]; sheet([rows[-1], inn], 'dark', True)
    vz = [math.radians(d) for d in ((-78, -56, -28, 0, 28, 56, 78) if lod == 0 else (-62, 0, 62))]
    if kind == 'visor': # smoked, down to the cheeks, its lower edge rising towards the hinges
        lowz = lambda p: ez - .056 + .040 * abs(math.sin(p)) ** 3; sheet([[pt(p, ez + .066, 1.045) for p in vz], [pt(p, ez + .018, 1.075) for p in vz], [pt(p, (ez + .018 + lowz(p)) / 2 - .004, 1.085) for p in vz], [pt(p, lowz(p), 1.06) for p in vz]] if lod == 0 else [[pt(p, ez + .060, 1.04) for p in vz], [pt(p, lowz(p), 1.06) for p in vz]], 'visor')
    elif lod < 2:
        pk = [math.radians(d) for d in ((-58, -36, -13, 13, 36, 58) if lod == 0 else (-50, 0, 50))]; i0 = [pt(p, ez + .062, 1.01) for p in pk]; o = [[x + .052 * math.cos(p) ** 1.5, y * 1.02, z - .010 - .012 * abs(math.sin(p))] for p, (x, y, z) in zip(pk, i0)]; sheet([i0, o], 'dark'); sheet([[[x, y, z - .004] for x, y, z in i0], [[x, y, z - .004] for x, y, z in o]], 'dark', out=-1)
    if lod == 0: # strap
        for sd in (1, -1):
            p = pt(math.radians(74) * sd, ez - .070, .93); q = [a.jaw.x + .045, .012 * sd, ez - .137]; w = [.012, 0, 0]; R = [[p, [p[0] + .016, p[1], p[2]]], [[(p[0] + q[0]) / 2, p[1] * .80, (p[2] + q[2]) / 2 - .004], [(p[0] + q[0]) / 2 + .016, p[1] * .80, (p[2] + q[2]) / 2 - .004]], [q, [q[0] + .016, q[1], q[2]]]]; sheet(R, 'dark', out=-sd)
    if mask and lod < 2: # a paper mask: a sheet laid over nose and chin
        from mathutils.bvhtree import BVHTree
        me = a.me.data; co = a.verts(); bvh = BVHTree.FromPolygons([V(p) for p in co], [tuple(p.vertices) for p in me.polygons]); R = []
        for z, g in (((ez - .026), 0), ((ez - .052), .004), ((ez - .084), .006), ((ez - .112), 0)) if lod == 0 else ((ez - .026, 0), (ez - .066, .006), (ez - .112, 0)):
            row = []
            for d in (-58, -32, -10, 10, 32, 58) if lod == 0 else (-55, 0, 55):
                q = V((math.cos(math.radians(d)), math.sin(math.radians(d)), 0)); o = V((a.hx, 0, z)) + q * .3; hit = bvh.ray_cast(o, -q, .3)[0]; e = (hit - V((a.hx, 0, z))).length if hit else .08; row.append(list(V((a.hx, 0, z)) + q * (max(e, .055) + .010 + g)))
            R.append(row)
        sheet(R, 'mask')
    return A(PT), FC, KD


def pose(a, k): # short arms: the rider sits further forward and leans into the grips
    for q in range(8):
        m = pose1(a, k, q)
        if max(m['handL'], m['handR']) < .004: break
    m['fwd'] = q; return m


def pose1(a, k, q=0):
    """0 riding, 1 standing, 2 on the back seat"""
    a.reset(); s = a.k; seat = V(SC.SEAT) if k < 2 else V(SC.PSEAT); g = SC.GRIP
    dn, fwd, lat, roll = .0, 0, 0, 0
    fwd = q * .010
    if k == 1: fwd, lat, dn, roll = .055 + fwd, .030, .006, -4
    hip = (a.h('L Thigh') + a.h('R Thigh')) / 2; a.move(V((seat.x + fwd, seat.y + lat, seat.z + .092 * s - dn)) - hip)
    lean = {0: (-10, 8, 6, 6), 1: (-9, 7, 5, 4), 2: (-9, 7, 5, 3)}[k]; a.rot('Pelvis', Rx(-roll) @ Ry(lean[0])); [a.rot(n, Rx(roll * .45) @ Ry(d + q * .8)) for n, d in zip(('Spine', 'Spine1', 'Spine2'), lean[1:])]
    hip = (a.h('L Thigh') + a.h('R Thigh')) / 2; a.move(V((seat.x + fwd, seat.y + lat, seat.z + .092 * s - dn)) - hip); a.rot('Neck', Ry(4)); a.set('Head', Ry(2 if k < 2 else 6) @ Rz(0 if k < 2 else 9)); miss = {}
    for sd in (1, -1):
        c = 'L' if sd > 0 else 'R'; a.rot(f'{c} Clavicle', Rz(-9 * sd) @ Ry(3))
        if k < 2: G = V((g[0], g[1] * sd, g[2])); miss['hand' + c] = a.hand(sd, G, V((.93, -.10 * sd, -.30)), V((0.2, .10 * sd, 1)), V((-.35, .55 * sd, -.75)), (48, 72, 40)); a.thumb(sd, G, None)
        else: miss['hand' + c] = a.hand(sd, V((-.300, .178 * sd, .985)), V((.93, -.22 * sd, -.18)), V((.1, 1 * sd, .25)), V((-.5, .6 * sd, -.6)), (18, 22, 12), .3)
        ank = .098 * s
        if k == 2: miss['foot' + c] = a.foot(sd, V((SC.PEG[0] - .045, (SC.PEG[1] + .012) * sd, SC.PEG[2] + ank)), V((.75, .50 * sd, .35)), 14)
        elif k == 1 and sd > 0: # the foot goes down: the heel comes up as far as the leg is short
            ft = a.rest['L Foot'].translation; tip = a.rest['L Toe0'].translation - ft; tip.z = -ft.z; T0 = V((.045, .285, .002)); hp = a.h('L Thigh'); L = (a.h('L Calf') - hp).length + (a.h('L Foot') - a.h('L Calf')).length
            for ph in range(0, 46, 3):
                R = Rz(16) @ Ry(ph); an = T0 - R @ tip
                if (an - hp).length < L * .985: break
            miss['footL'] = a.foot(1, an, V((.9, .25, .1)), 16, ph); miss['heel'] = ph
        else: miss['foot' + c] = a.foot(sd, V((.050, .112 * sd, SC.FLOOR + ank)), V((.85, .20 * sd, .4)), 7)
    return miss


def skin(a, W, nh): # per vertex four bones of BONES and their weights; the helmet belongs to the head
    def own(n):
        if n in BONES: return n
        if a.isa(n, 'Head'): return 'Head'
        c, f = n.split(' '); return f'{c} Finger0' if f[:7] == 'Finger0' else f'{c} Finger2' if len(f) == 7 else f'{c} Finger21'
    M = np.zeros((len(W) + nh, len(BONES))); M[len(W):, BONES.index('Head')] = 1
    for i, q in enumerate(W):
        for n, w in q.items(): M[i, BONES.index(own(n))] += w
    ix = np.argsort(-M, 1)[:, :4]; w = np.take_along_axis(M, ix, 1); return ix, w / w.sum(1, keepdims=True)


def run(name, size, hem, kind, mask, tris, lod):
    a = Av(name, size, hem, tris); me = a.me.data; W = a.weights(); rest = a.verts(); HP, HF, HK = helmet(a, kind, mask, lod); HR = a.rest['Head']; F, HN, info, TURN, ROOT = [], [], [], [], []; bi, bw = skin(a, W, len(HP))
    for k in range(3):
        m = pose(a, k); TURN.append([list(((a.arm.matrix_world @ a.B[n].matrix).to_3x3().normalized() @ a.rest[n].to_3x3().normalized().inverted()).to_quaternion()) for n in BONES]); ROOT.append(list(a.h('Pelvis'))); co = a.verts(); H = (a.arm.matrix_world @ a.B['Head'].matrix) @ HR.inverted(); hp = HP @ A(H)[:3, :3].T + A(H)[:3, 3]; F.append(np.concatenate([co, hp])); info.append({q: round(v, 3) for q, v in m.items()})
    lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); mi = A([p.material_index for p in me.polygons]); assert all(p.loop_total == 3 for p in me.polygons)
    T = lv.reshape(-1, 3); n = len(me.vertices); HT = []; HC = []
    for f, k in zip(HF, HK):
        for i in range(1, len(f) - 1): HT.append([n + f[0], n + f[i], n + f[i + 1]]); HC.append(SOLID[k])
    part = lambda q: 'hand' if sum(w for b, w in q.items() if 'Finger' in b or b.endswith('Hand')) > .5 else 'arm' if sum(w for b, w in q.items() if b.endswith('Forearm') or b.endswith('UpperArm')) > .5 else 'head' if sum(w for b, w in q.items() if a.isa(b, 'Head')) > .5 else 'leg' if sum(w for b, w in q.items() if b.split(' ')[-1] in ('Thigh', 'Calf', 'Foot', 'Toe0')) > .5 else 'torso'
    pt = A([['torso', 'arm', 'hand', 'head', 'leg'].index(part(q)) for q in W] + [5] * len(HP)); palm = [[], [], []]
    print('RIDER', name, lod, 'tris', len(T), '+', len(HT), 'verts', n, info)
    for k in range(3):
        c = F[k]; b = c[:n]; ft = lambda sd: c[(pt == 4) & (c[:, 1] * sd > .05)][:, 2].min(); hv = [c[(pt == 2) & (c[:, 1] * sd > 0)] for sd in (1, -1)]; gp = [np.linalg.norm((h - A([SC.GRIP[0], SC.GRIP[1] * sd, SC.GRIP[2]]))[:, (0, 2)], axis=1).min() for h, sd in zip(hv, (1, -1))]
        rump = c[(pt == 0) | (pt == 4)]; rump = rump[(np.abs(rump[:, 0] - (SC.SEAT if k < 2 else SC.PSEAT)[0]) < .10) & (np.abs(rump[:, 1]) < .10)]; print('  pose', k, 'top', c[:, 2].max().round(3), 'sole L/R', ft(1).round(3), ft(-1).round(3), 'grip gap', A(gp).round(3), 'hand mean', [h.mean(0).round(3).tolist() for h in hv], 'seat', rump[:, 2].min().round(3) if len(rump) else None)
    uvh = np.zeros((len(HT) * 3, 2)); return dict(name=name, lod=lod, co=A(F), tri=np.concatenate([T, A(HT)]), uv=np.concatenate([uv.reshape(-1, 2), uvh]), mi=np.concatenate([mi, -np.ones(len(HT), int)]), solid=np.concatenate([np.zeros(len(T), int), A(HC)]), part=pt, restz=np.concatenate([rest[:, 2], np.zeros(len(HP))]) / size, hem=hem, mats=a.mats, mask=mask, eye=A(a.eye), jaw=A(a.jaw), rest=np.concatenate([rest, HP]), bi=bi, bw=bw, heads=A([a.rest[n].translation for n in BONES]), turn=A(TURN), root=A(ROOT))


if __name__ == '__main__':
    R = {}
    only = os.environ.get('ONLY')
    for lod, (l, tris, cast) in enumerate(LODS):
        for c in cast:
            if only and only not in c[0] + l: continue
            r = run(c[0], c[1], c[2], c[3], c[4], tris, lod); [R.__setitem__(f'{l}/{c[0]}/{k}', v) for k, v in r.items()]
    os.makedirs(OUT, exist_ok=True); np.savez(OUT + '/riders.npz', **R); print('SAVED', len(R))
