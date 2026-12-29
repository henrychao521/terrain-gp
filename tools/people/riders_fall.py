"""How a rider falls: riders.npz of riders.py -> falls.npz for riders_pack.py. Run: <python with mujoco> riders_fall.py <npz dir> [--search N]
Each avatar becomes a jointed body in MuJoCo: one convex hull per limb from its own vertices (helmet included), joints with human limits. It starts as it
sits on the scooter, with the speed and spin of a blow, and falls on a flat road under gravity. For the first half second it is tense and reaches out,
then it goes slack towards a relaxed lying pose. What the solver finds (limbs that rest on the road, joints within their limits) is what the game shows.
Three falls, all to the right (rider.js mirrors them): 'side' (head ahead, ends up on the side), 'back' (feet ahead), 'front' (head ahead, face to the side).
The first avatar's fall is the model for all: the others get its joint angles and then settle on the road with their own sizes.
Frame: x ahead, y left, z up. Out per avatar and fall: KEYS stills over `down` 0..1: the turn of each bone from the rest pose, and the pelvis from the centre of mass."""
import sys, os, math, numpy as np, mujoco as mj
BONES = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [f'{c} {n}' for c in 'LR' for n in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger0', 'Finger2', 'Finger21', 'Thigh', 'Calf', 'Foot', 'Toe0')]
UP = {'Spine': 'Pelvis', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Spine2', 'Head': 'Neck', 'Clavicle': 'Spine2', 'UpperArm': 'Clavicle', 'Forearm': 'UpperArm', 'Hand': 'Forearm', 'Finger0': 'Hand', 'Finger2': 'Hand', 'Finger21': 'Finger2', 'Thigh': 'Spine', 'Calf': 'Thigh', 'Foot': 'Calf', 'Toe0': 'Foot'}
PAR = [-1] + [BONES.index(UP[b] if b in UP else UP[b[2:]] if UP[b[2:]] in BONES else b[:2] + UP[b[2:]]) for b in BONES[1:]]; IX = {b: i for i, b in enumerate(BONES)}
KEYS = 17; A = np.array; rad = math.radians
# the limbs of the simulation: name: (bone whose head is the joint, bones that move with it, above, mass in kg)
LIMB = {'pelvis': ('Pelvis', ['Pelvis', 'Spine'], None, 11), 'belly': ('Spine1', ['Spine1'], 'pelvis', 10), 'chest': ('Spine2', ['Spine2', 'L Clavicle', 'R Clavicle'], 'belly', 16), 'head': ('Neck', ['Neck', 'Head'], 'chest', 6.3)}
for c in 'LR': LIMB.update({c + 'uarm': (c + ' UpperArm', [c + ' UpperArm'], 'chest', 1.9), c + 'farm': (c + ' Forearm', [c + ' Forearm'], c + 'uarm', 1.2), c + 'hand': (c + ' Hand', [f'{c} {n}' for n in ('Hand', 'Finger0', 'Finger2', 'Finger21')], c + 'farm', .5), c + 'thigh': (c + ' Thigh', [c + ' Thigh'], 'pelvis', 8.5), c + 'calf': (c + ' Calf', [c + ' Calf'], c + 'thigh', 3.3), c + 'foot': (c + ' Foot', [c + ' Foot', c + ' Toe0'], c + 'calf', 1.2)})


def quat(R): q = np.zeros(4); mj.mju_mat2Quat(q, A(R).ravel()); return q
def mat(q): m = np.zeros(9); mj.mju_quat2Mat(m, A(q, float)); return m.reshape(3, 3)
def slerp(a, b, t):
    c = float(a @ b); b = b if c > 0 else -b; c = min(1, abs(c)); w = math.acos(c)
    return a if w < 1e-6 else (math.sin((1 - t) * w) * a + math.sin(t * w) * b) / math.sin(w)
def axang(a, w): return mat([math.cos(w / 2), *(A(a) * math.sin(w / 2))])
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


class Man:
    def __init__(s, Z, name):
        g = lambda n: Z[f'near/{name}/{n}']; s.name = name; s.h = g('heads'); s.rest = g('rest'); s.bi, s.bw = g('bi'), g('bw'); s.turn, s.root = g('turn'), g('root'); s.J = {}; h = lambda b: s.h[IX[b]]
        u = lambda a, b: (h(b) - h(a)) / np.linalg.norm(h(b) - h(a)); up, fo = u('L UpperArm', 'L Forearm'), u('L Forearm', 'L Hand'); el = np.cross(up, fo); el /= np.linalg.norm(el); hd = u('L Hand', 'L Finger2'); X, Y, Zz = np.eye(3)
        T = [(Y, -14, 34), (X, -16, 16), (Zz, -20, 20)]; s.J = {'belly': T, 'chest': T, 'head': [(Zz, -62, 62), (Y, -38, 36), (X, -24, 24)]}
        for c, m in (('L', 1), ('R', -1)): # the right side is the mirror image: turning vectors change sign in x and z
            f = lambda a: A(a) * (1, 1, 1) if m > 0 else A(a) * (-1, 1, -1)
            s.J.update({c + 'uarm': [(f(-Y), -45, 150), (f(X), -42, 75), (f(up), -90, 90)], c + 'farm': [(f(el), -26, 112), (f(fo), -70, 70)], c + 'hand': [(f(el), -40, 45), (f(np.cross(el, hd)), -18, 18)], c + 'thigh': [(f(-Y), -14, 112), (f(X), -14, 42), (f(-Zz), -30, 38)], c + 'calf': [(f(Y), 0, 138)], c + 'foot': [(f(Y), -22, 46), (f(X), -14, 14)]})
        dom = s.bi[:, 0]; asset, body = '', {}; rest = skin(s, s.curled(A([[1., 0, 0, 0]] * 28)), s.h[0]) # the hands as they will be drawn
        for n, (b, own, par, mass) in LIMB.items():
            v = rest[np.isin(dom, [IX[q] for q in own])] - h(b); asset += f'<mesh name="{n}" vertex="{" ".join(f"{x:.5f}" for x in v.ravel())}" inertia="convex"/>'; p = h(b) - (h(LIMB[par][0]) if par else 0)
            j = ''.join(f'<joint name="{n}{i}" axis="{a[0]:.5f} {a[1]:.5f} {a[2]:.5f}" range="{lo} {hi}" limited="true"/>' for i, (a, lo, hi) in enumerate(s.J.get(n, []))) if par else '<freejoint/>'
            k = 1 if n in ('pelvis', 'belly', 'chest') else 2 if 'uarm' in n or 'thigh' in n else 4; body[n] = [f'<body name="{n}" pos="{p[0]:.5f} {p[1]:.5f} {p[2]:.5f}">{j}<geom name="{n}" type="mesh" mesh="{n}" mass="{mass}" contype="{k}" conaffinity="{ {1: 4, 2: 4, 4: 7}[k] }"/>', par]
        def tree(n): return body[n][0] + ''.join(tree(q) for q in body if body[q][1] == n) + '</body>'
        s.m = mj.MjModel.from_xml_string(f'<mujoco><compiler angle="degree" autolimits="true"/><option timestep="0.002" integrator="implicitfast" iterations="60"/><default><geom friction="0.7 0.02 0.002" condim="4" solref="0.012 1.1" solimp="0.95 0.99 0.002"/><joint armature="0.01" solreflimit="0.02 1"/></default><asset>{asset}</asset><worldbody><geom name="road" type="plane" size="20 20 1" contype="7" conaffinity="7"/>{tree("pelvis")}</worldbody><contact><exclude body1="head" body2="belly"/></contact></mujoco>')
        s.d = mj.MjData(s.m); s.lb = sorted(LIMB, key=lambda n: s.m.body(n).id); s.bid = [s.m.body(n).id for n in s.lb]; s.dof = {n: [int(s.m.jnt_dofadr[s.m.joint(f'{n}{i}').id]) for i in range(len(s.J.get(n, [])))] for n in s.lb}
    def curled(s, T, g=0.): # slack fingers, a little bent; g: how much of the grip is left
        T = A(T, float).copy()
        for c in 'LR':
            H = mat(T[IX[c + ' Hand']]); ax = s.J[c + 'farm'][0][0]
            for n, w in (('Finger2', 14), ('Finger21', 36), ('Finger0', 8)): b = IX[f'{c} {n}']; T[b] = slerp(quat(H @ axang(ax, rad(w))), s.turn[0][b], g)
        return T
    def angles(s, turn): # the joint angles that come nearest to the turns of the bones
        q = np.zeros(s.m.nq)
        for n in s.lb[1:]:
            b, own, par, _ = LIMB[n]; o = 'Head' if n == 'head' else 'Spine2' if n == 'chest' else b; R = mat(turn[IX['Spine' if par == 'pelvis' and n[1:] != 'thigh' else 'Pelvis' if par == 'pelvis' else LIMB[par][0]]]).T @ mat(turn[IX[o]]); J = s.J[n]; x = np.zeros(len(J))
            def f(x): M = np.eye(3); [M := M @ axang(a, w) for (a, _, _), w in zip(J, x)]; return (M - R).ravel()
            for _ in range(40): e = f(x); G = np.stack([(f(x + d) - e) / 1e-5 for d in np.eye(len(x)) * 1e-5], 1); x = np.clip(x - np.linalg.solve(G.T @ G + 1e-3 * np.eye(len(x)), G.T @ e), [rad(j[1]) for j in J], [rad(j[2]) for j in J])
            for i, w in zip(s.dof[n], x): q[i + 1] = w
        q[3:7] = quat(mat(turn[0])); return q
    def pose(s, P): # {'Lthigh': (deg, deg, deg)} -> angles
        q = np.zeros(s.m.nq); [q.__setitem__(i + 1, rad(w)) for n, v in P.items() for i, w in zip(s.dof[n], v)]; return q
    def spring(s, q, k, c, slack=0.): m = s.m; m.qpos_spring[7:] = q[7:]; m.jnt_stiffness[1:] = k * s.kj * (1 - slack * s.arms); m.dof_damping[6:] = c * s.kj * (1 - .8 * slack * s.arms)
    @property
    def kj(s): # how strong a joint is, against the elbow
        if not hasattr(s, '_k'): s._k = np.concatenate([[{'belly': 5, 'chest': 5, 'head': 1.1}.get(n, {'uarm': 1.5, 'farm': 1, 'hand': .25, 'thigh': 4, 'calf': 2.2, 'foot': .6}.get(n[1:]))] * len(s.J[n]) for n in s.lb[1:]])
        return s._k
    @property
    def arms(s): return np.concatenate([[1. * (n[1:] in ('uarm', 'farm', 'hand'))] * len(s.J[n]) for n in s.lb[1:]])
    def get(s): # turns of the 28 bones, pelvis against the centre of mass
        R = {n: A(s.d.xmat[b]).reshape(3, 3) for n, b in zip(s.lb, s.bid)}; T = np.zeros((28, 4)); Q = {n: quat(r) for n, r in R.items()}
        for n in s.lb:
            for b in LIMB[n][1]: T[IX[b]] = Q[n]
        T[IX['Spine']] = slerp(Q['pelvis'], Q['belly'], .3); T[IX['Neck']] = slerp(Q['chest'], Q['head'], .45); cm = s.d.subtree_com[s.bid[0]]; p = s.d.xpos[s.bid[0]]; return T, p - cm, cm.copy()


def skin(M, T, root): # vertices of a man with these turns
    D = A([mat(q) for q in T]); H = np.zeros((28, 3)); H[0] = root
    for i in range(1, 28): H[i] = H[PAR[i]] + D[PAR[i]] @ (M.h[i] - M.h[PAR[i]])
    return np.einsum('nk,nkij,nkj->ni', M.bw, D[M.bi], M.rest[:, None] - M.h[M.bi]) + np.einsum('nk,nki->ni', M.bw, H[M.bi])


# reach: the arms go out to break the fall, the legs leave the scooter; lie: what the slack body is drawn to. Angles in the order of Man.J, L and R from the rest pose (arms 45 degrees out)
B0 = {'belly': (8, 0, 0), 'chest': (6, 0, 0), 'head': (0, -14, 0)}
FALLS = {
    'side': dict(v=(-.78, -1.98, .72), w=(1.33, 4.26, .92), up=lambda f, l, a: max(0, 1 - 1.6 * abs(f[2] + .35)) * (l[2] > 0), dir=1,
        reach={**B0, 'Luarm': (95, -10, 0), 'Ruarm': (125, 0, 0), 'Lfarm': (18, 0), 'Rfarm': (8, 0), 'Lhand': (-25, 0), 'Rhand': (-25, 0), 'Lthigh': (62, 10, 0), 'Rthigh': (45, 8, 0), 'Lcalf': (70,), 'Rcalf': (55,), 'Lfoot': (10, 0), 'Rfoot': (10, 0)},
        lie={'belly': (9, 0, 0), 'chest': (8, 0, 0), 'head': (0, 8, 0), 'Luarm': (70, -25, 0), 'Ruarm': (122, -10, 0), 'Lfarm': (55, 10), 'Rfarm': (42, 0), 'Lhand': (8, 0), 'Rhand': (5, 0), 'Lthigh': (74, -4, -8), 'Rthigh': (34, 0, 0), 'Lcalf': (88,), 'Rcalf': (52,), 'Lfoot': (22, 0), 'Rfoot': (24, 0)}),
    'back': dict(v=(-.16, .15, .77), w=(-.21, -2.74, .71), up=lambda f, l, a: max(0, f[2]), dir=-1,
        reach={**B0, 'head': (0, 24, 0), 'Luarm': (40, 25, 0), 'Ruarm': (0, 25, 0), 'Lfarm': (15, 0), 'Rfarm': (5, 0), 'Lthigh': (60, 12, 0), 'Rthigh': (48, 10, 0), 'Lcalf': (50,), 'Rcalf': (40,), 'Lfoot': (5, 0), 'Rfoot': (5, 0)},
        lie={'belly': (0, 0, 0), 'chest': (0, 0, 0), 'head': (24, 6, 0), 'Luarm': (12, -26, 0), 'Ruarm': (-4, 28, 0), 'Lfarm': (52, 0), 'Rfarm': (28, -30), 'Lhand': (5, 0), 'Rhand': (5, 0), 'Lthigh': (58, 30, 34), 'Rthigh': (3, 10, 24), 'Lcalf': (98,), 'Rcalf': (6,), 'Lfoot': (26, 0), 'Rfoot': (28, 0)}),
    'front': dict(v=(1.28, -.24, 1.02), w=(-.63, 3.72, -1.56), up=lambda f, l, a: max(0, -f[2]), dir=1,
        reach={**B0, 'head': (0, -30, 0), 'Luarm': (118, -8, 0), 'Ruarm': (118, -8, 0), 'Lfarm': (12, 0), 'Rfarm': (12, 0), 'Lhand': (-32, 0), 'Rhand': (-32, 0), 'Lthigh': (40, 8, 0), 'Rthigh': (40, 8, 0), 'Lcalf': (60,), 'Rcalf': (60,), 'Lfoot': (15, 0), 'Rfoot': (15, 0)},
        lie={'belly': (0, 0, 0), 'chest': (0, 0, 0), 'head': (52, -8, 0), 'Luarm': (118, 12, 10), 'Ruarm': (12, 5, 0), 'Lfarm': (62, 0), 'Rfarm': (22, 0), 'Lthigh': (56, 42, 38), 'Rthigh': (-6, 8, 0), 'Lcalf': (62,), 'Rcalf': (8,), 'Lfoot': (40, 0), 'Rfoot': (42, 0)})}
END, LIES = 2.2, 1.2 # seconds: of a fall that is worked out, and that down 1 stands for
PACE = 2


def state(M): f, a, t = [A(M.d.xmat[M.m.body(n).id]).reshape(3, 3) for n in ('chest', 'pelvis', 'belly')]; ax = f[:, 2] + a[:, 2]; return f[:, 0] + a[:, 0], f[:, 1] + a[:, 1], ax / np.linalg.norm(ax)
def drop(M, F, v, w, lie, every=5): # one fall: the turns at every fifth step
    m, d = M.m, M.d; mj.mj_resetData(m, d); q0 = M.angles(M.turn[0]); d.qpos[:] = q0; d.qpos[:3] = M.root[0]; mj.mj_forward(m, d); d.qpos[2] += .035; R = A(d.xmat[M.bid[0]]).reshape(3, 3); d.qvel[:3] = v; d.qvel[3:6] = R.T @ A(w); reach, li = M.pose(F['reach']), M.pose(lie); O = []
    for i in range(int(END / m.opt.timestep) + 1):
        t = d.time
        if i % every == 0:
            r, s = ease(t / .22), ease((t - .48) / .4); q = q0 * (1 - r) + reach * r; q = q * (1 - s) + li * s; M.spring(q, 62 * (1 - s) + 5 * s, 3.2 * (1 - s) + 2.2 * s, .85 * s); mj.mj_forward(m, d); O.append((t, *M.get(), d.qpos.copy(), any(m.geom(c.geom2).name in ('pelvis', 'belly', 'chest', 'head') and c.geom1 == 0 for c in d.contact)))
        mj.mj_step(m, d)
    return O


def search(M, name, F, n, seed=1): # the blow that ends as the fall should: the right side down, the body along the way it was going
    rng = np.random.default_rng(seed); best = []
    for i in range(n):
        v = A(F['v']) + rng.normal(size=3) * (.5, .5, .15) * (i > 0); w = A(F['w']) + rng.normal(size=3) * (1.3, 1.3, 1.0) * (i > 0); O = drop(M, F, v, w, F['lie']); f, l, a = state(M); f, l = f / 2, l / 2; li = M.pose(F['lie']); dq = np.abs(M.d.qpos[7:] - li[7:]) * np.sqrt(M.kj / 5); z = M.d.xpos[M.bid[2]][2]
        ax = a / max(1e-6, math.hypot(a[0], a[1])); dive = max(-(mat(o[1][0])[2, 2] + mat(o[1][3])[2, 2]) / 2 for o in O); sc = 3 * F['up'](f, l, a) + 4 * F['dir'] * ax[0] - 3 * max(0, dive - .15) - .5 * dq.mean() - .35 * dq.max() - 1.5 * max(0, abs(a[2]) - .12) - .08 * np.abs(M.d.qvel).max(); best.append((sc, i, v, w)); best.sort(key=lambda q: -q[0]); best = best[:4]
    for b in best: print(name, 'score', round(b[0], 3), '#', b[1], b[2].round(2).tolist(), b[3].round(2).tolist(), flush=True)
    return best


def settle(M, q, slack=.97, secs=2.5): # from the model's last still to this one's own weight on the road
    m, d = M.m, M.d; mj.mj_resetData(m, d); d.qpos[:] = q; mj.mj_forward(m, d); d.qpos[2] += .01 - min(low(M)); M.spring(q, 30, 8, slack)
    while d.time < secs: mj.mj_step(m, d)
    mj.mj_forward(m, d); return d.qpos.copy()
def low(M): T, p, cm = M.get(); return [skin(M, T, p + cm)[:, 2].min()]


def pace(M, O): # the time that each still stands for: more of `down` for the moments in which a limb moves fast, so that nothing leaps
    ts, V = [], []
    for o in O:
        if o[0] > LIES + .001: break
        v = skin(M, M.curled(o[1]), o[2]); v[:, 2] -= v[:, 2].min(); ts.append(o[0]); V.append(v)
    st = A([np.linalg.norm(b - a, axis=1).max() for a, b in zip(V, V[1:])]); w = np.cumsum(np.r_[0, 1 + PACE * st / st.mean()]); land = next(o[0] for o in O if o[5]); return np.interp(np.linspace(0, 1, KEYS), w / w[-1], ts), round(float(np.interp(land, ts, w / w[-1])), 2)


def keys(M, O, when, q1=None): # KEYS stills out of a fall; q1: the last pose, if it has one of its own
    ts = A([o[0] for o in O]); T, P = [], []; m, d = M.m, M.d; end = O[-1][4] if q1 is None else q1; q9 = O[int(np.argmin(np.abs(ts - LIES)))][4]
    def at(q): d.qpos[:] = q; mj.mj_forward(m, d); return M.get()
    T0 = at(O[0][4])[0]; f, l, a = (at(end), state(M))[1]; yaw = math.atan2(a[1], a[0]); yaw -= math.pi * round(yaw / math.pi)
    for k, u in enumerate(np.linspace(0, 1, KEYS)):
        o = O[int(np.argmin(np.abs(ts - when[k])))]; q = o[4].copy(); w = ease((u - .45) / .55)
        q[7:] += (end[7:] - q9[7:]) * w; q[3:7] = quat(mat(slerp(A([1., 0, 0, 0]), quat(mat(end[3:7]) @ mat(q9[3:7]).T), w)) @ mat(q[3:7]))
        t28, p, cm = at(q); g = 1 - ease(u / .4) # what the joints cannot do of the seated pose, and the hands' grip, fade out
        for b in range(28): fix = quat(mat(M.turn[0][b]) @ mat(T0[b]).T); t28[b] = quat(mat(slerp(A([1., 0, 0, 0]), fix, g)) @ mat(t28[b]))
        t28 = M.curled(t28, g)
        S = mat(quat(axang((0, 0, 1), -yaw * ease(u)))); t28 = A([quat(S @ mat(r)) for r in t28]); p = S @ p; e = (M.root[0] + A([.10, 0, 0]) - p) * g; T.append(t28); P.append([p[0] + e[0], p[1] + e[1], 0])
    T = A(T)
    for k in range(1, KEYS): s = np.sign((T[k] * T[k - 1]).sum(1)); T[k] *= np.where(s == 0, 1, s)[:, None]
    return T, A(P), round(math.degrees(yaw), 1)


def report(M, T, P): # where the lying body touches: the lowest point of each part over the road, in cm, and how high it is
    v = skin(M, T[-1], P[-1]); v[:, 2] -= v[:, 2].min(); dom = M.bi[:, 0]; o = {n: round(float(100 * v[np.isin(dom, [IX[b] for b in LIMB[n][1]])][:, 2].min()), 1) for n in LIMB}; print('   ', M.name, 'height', round(v[:, 2].max(), 3), 'x', v[:, 0].min().round(2), v[:, 0].max().round(2), 'y', v[:, 1].min().round(2), v[:, 1].max().round(2), o, flush=True)


if __name__ == '__main__':
    D = sys.argv[1]; N = int(sys.argv[sys.argv.index('--search') + 1]) if '--search' in sys.argv else 0; only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else list(FALLS)
    Z = np.load(D + '/riders.npz', allow_pickle=True); names = [k.split('/')[1] for k in Z.files if k.startswith('near/') and k.endswith('/co')]; OUT = {}; M0 = Man(Z, names[0])
    for n in only:
        F = FALLS[n]
        if N:
            for r, (sc, i, v, w) in enumerate(search(M0, n, F, N)): O = drop(M0, F, v, w, F['lie']); when, land = pace(M0, O); T, P, yaw = keys(M0, O, when); print('  land', land, 'yaw', yaw); report(M0, T, P); OUT[f'{n}{r}/{M0.name}/T'] = T; OUT[f'{n}{r}/{M0.name}/P'] = P
        else:
            O = drop(M0, F, F['v'], F['w'], F['lie'])
            q = settle(M0, O[-1][4]); when, land = pace(M0, O); print(n, 'the trunk lands at down', land, 'stills at', when.round(2).tolist())
            for a in names: M = Man(Z, a); T, P, yaw = keys(M, O, when, settle(M, q, .75)); print(n, 'yaw', yaw); report(M, T, P); OUT[f'{n}/{a}/T'] = T; OUT[f'{n}/{a}/P'] = P
    np.savez(D + ('/falls_try.npz' if N else '/falls.npz'), **OUT)
