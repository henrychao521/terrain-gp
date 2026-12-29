"""How somebody on foot falls who is pushed over by a car: skins.npz and base.npz of cops_extract.py -> pfalls.npz for people_pose.py. Run: <python with mujoco> people_fall.py <npz dir> [--search N]
The jointed body, the joints and the way it settles are those of riders_fall.py; here it stands, without a helmet, and is pushed to its right (life.js mirrors it).
Three falls: 'side' ends up on the right side, 'back' turns and ends up on the back, 'front' turns the other way and ends up on the front, the face to the side.
Relaxed, limbs within human limits, nothing more: how badly somebody is hurt is not shown and not meant."""
import sys, os, math, numpy as np, mujoco as mj
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import riders_fall as RF; from riders_fall import Man, quat, mat, slerp, axang, ease, skin, state, drop, settle, report, IX, LIMB, A, rad
from posing import Body
RF.KEYS = KEYS = 13; RF.END, RF.LIES = 2.4, 1.25; LIES = RF.LIES; B0 = {'belly': (6, 0, 0), 'chest': (6, 0, 0), 'head': (0, -10, 0)}; L = RF.FALLS
FALLS = {
    'side': dict(v=(.29, -1.6, .15), w=(2.45, 1.72, .04), up=L['side']['up'], reach={**B0, 'Luarm': (40, -28, 0), 'Ruarm': (55, 10, 0), 'Lfarm': (70, 0), 'Rfarm': (25, 0), 'Lhand': (-15, 0), 'Rhand': (-25, 0), 'Lthigh': (35, 14, 0), 'Rthigh': (22, 6, 0), 'Lcalf': (45,), 'Rcalf': (40,), 'Lfoot': (5, 0), 'Rfoot': (5, 0)}, lie=L['side']['lie']),
    'back': dict(v=(.15, -1.3, .35), w=(2.29, -.44, 4.68), up=L['back']['up'], reach={**B0, 'head': (0, 22, 0), 'Luarm': (20, -14, 0), 'Ruarm': (5, -8, 0), 'Lfarm': (55, 0), 'Rfarm': (40, 0), 'Lthigh': (48, 10, 0), 'Rthigh': (40, 8, 0), 'Lcalf': (55,), 'Rcalf': (45,), 'Lfoot': (0, 0), 'Rfoot': (0, 0)},
        lie={'belly': (0, 0, 0), 'chest': (0, 0, 0), 'head': (-28, 6, 0), 'Luarm': (-2, 20, 0), 'Ruarm': (18, -22, 0), 'Lfarm': (26, -20), 'Rfarm': (62, 0), 'Lhand': (5, 0), 'Rhand': (5, 0), 'Lthigh': (4, 12, 20), 'Rthigh': (50, 24, 28), 'Lcalf': (8,), 'Rcalf': (92,), 'Lfoot': (26, 0), 'Rfoot': (24, 0)}),
    'front': dict(v=(-.23, -2.0, .37), w=(2.61, .87, -4.15), up=L['front']['up'], reach={**B0, 'head': (0, -28, 0), 'Luarm': (95, 8, 0), 'Ruarm': (95, 8, 0), 'Lfarm': (30, 0), 'Rfarm': (30, 0), 'Lhand': (-32, 0), 'Rhand': (-32, 0), 'Lthigh': (20, 6, 0), 'Rthigh': (20, 6, 0), 'Lcalf': (35,), 'Rcalf': (35,), 'Lfoot': (10, 0), 'Rfoot': (10, 0)}, lie=L['front']['lie'])}


def load(D): # what Man reads, for people that stand
    Z, B = np.load(D + '/skins.npz'), np.load(D + '/base.npz'); O, names = {}, list(dict.fromkeys(k.split('/')[0] for k in Z.files))
    for n in names:
        g = lambda k: Z[f'{n}/{k}']; b = Body(g('heads'), g('rot')); T = b.turns(B['f' if 'Fe' in n else 'm'])[16]; bw = g('bw'); O.update({f'near/{n}/heads': b.H, f'near/{n}/rest': g('co'), f'near/{n}/bi': g('bi'), f'near/{n}/bw': bw / bw.sum(1, keepdims=True), f'near/{n}/turn': A([[quat(t) for t in T]]), f'near/{n}/root': A([b.H[0]])})
    return O, names


def search(M, name, F, n, seed=1):
    rng = np.random.default_rng(seed); best = []
    for i in range(n):
        v = A(F['v']) + rng.normal(size=3) * (.4, .4, .12) * (i > 0); w = A(F['w']) + rng.normal(size=3) * (1.0, 1.0, 1.2) * (i > 0); O = drop(M, F, v, w, F['lie']); f, l, a = state(M); f, l = f / 2, l / 2; li = M.pose(F['lie']); dq = np.abs(M.d.qpos[7:] - li[7:]) * np.sqrt(M.kj / 5)
        h = a / max(1e-6, math.hypot(a[0], a[1])); dive = max(-(mat(o[1][0])[2, 2] + mat(o[1][3])[2, 2]) / 2 for o in O); sc = 3 * F['up'](f, l, a) + 2.5 * -h[1] - 3 * max(0, dive - .1) - .5 * dq.mean() - .35 * dq.max() - 1.5 * max(0, abs(a[2]) - .12) - .08 * np.abs(M.d.qvel).max(); best.append((sc, i, v, w)); best.sort(key=lambda q: -q[0]); best = best[:3] # the best ones are written into FALLS by hand
    for b in best: print(name, 'score', round(b[0], 3), '#', b[1], b[2].round(2).tolist(), b[3].round(2).tolist(), flush=True)
    return best


def keys(M, O, when, q1): # as in riders_fall.py; the body ends up across its first heading, the middle of the mass over the origin
    ts = A([o[0] for o in O]); T, P = [], []; m, d = M.m, M.d; q9 = O[int(np.argmin(np.abs(ts - LIES)))][4]
    def at(q): d.qpos[:] = q; mj.mj_forward(m, d); return M.get()
    T0 = at(O[0][4])[0]; at(q1); f, l, a = state(M); yaw = math.atan2(-a[0], -a[1]) * -1; yaw = math.atan2(math.sin(yaw), math.cos(yaw)) # how far the axis is from -y
    yaw -= math.pi * round(yaw / math.pi)
    for k, u in enumerate(np.linspace(0, 1, KEYS)):
        o = O[int(np.argmin(np.abs(ts - when[k])))]; q = o[4].copy(); w = ease((u - .45) / .55); q[7:] += (q1[7:] - q9[7:]) * w; q[3:7] = quat(mat(slerp(A([1., 0, 0, 0]), quat(mat(q1[3:7]) @ mat(q9[3:7]).T), w)) @ mat(q[3:7])); t28, p, cm = at(q); g = 1 - ease(u / .3)
        for b in range(28): fix = quat(mat(M.turn[0][b]) @ mat(T0[b]).T); t28[b] = quat(mat(slerp(A([1., 0, 0, 0]), fix, g)) @ mat(t28[b]))
        t28 = M.curled(t28, g); S = mat(quat(axang((0, 0, 1), -yaw * ease(u)))); T.append(A([quat(S @ mat(r)) for r in t28])); P.append([*(S @ p)[:2], 0])
    T = A(T)
    for k in range(1, KEYS): s = np.sign((T[k] * T[k - 1]).sum(1)); T[k] *= np.where(s == 0, 1, s)[:, None]
    return T, A(P), round(math.degrees(yaw), 1)


if __name__ == '__main__':
    D = sys.argv[1]; N = int(sys.argv[sys.argv.index('--search') + 1]) if '--search' in sys.argv else 0; only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else list(FALLS); Z, names = load(D); OUT = {}; first = 'Male_Adult_08'; M0 = Man(Z, first)
    if N: [search(M0, n, FALLS[n], N) for n in only]; sys.exit()
    for n in only:
        F = FALLS[n]; O = drop(M0, F, F['v'], F['w'], F['lie']); q = settle(M0, O[-1][4]); when, land = RF.pace(M0, O); print(n, 'the trunk lands at down', land, 'stills at', when.round(2).tolist())
        for a in names: M = Man(Z, a); T, P, yaw = keys(M, O, when, settle(M, q, .75)); print(n, 'yaw', yaw); report(M, T, P); OUT[f'{n}/{a}/T'] = T; OUT[f'{n}/{a}/P'] = P
    np.savez(D + '/pfalls.npz', **OUT)
