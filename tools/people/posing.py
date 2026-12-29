"""Bodies as 28 bones, for cops_pack.py and people_pose.py: a pose is a turn (3x3, world) of each bone from the rest pose of cops_extract.py.
Frame: x ahead, y left, z up. game() goes to the frame of the game: x left, y up, z ahead."""
import numpy as np, math
BONES = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [f'{c} {n}' for c in 'LR' for n in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger0', 'Finger2', 'Finger21', 'Thigh', 'Calf', 'Foot', 'Toe0')]
PAR = [-1, 0, 1, 2, 3, 4] + [b if b < 6 else b + c * 11 for c in (0, 1) for b in (3, 6, 7, 8, 9, 9, 11, 1, 13, 14, 15)]; IX = {b: i for i, b in enumerate(BONES)}; A = np.array; rad = math.radians
UPPER = [IX[b] for b in BONES if b in ('Spine1', 'Spine2', 'Neck', 'Head') or 'Clav' in b]; HEAD = [4, 5]


def unit(v): v = A(v, float); return v / np.linalg.norm(v)
def rot(ax, deg): x, y, z = unit(ax); c, s = math.cos(rad(deg)), math.sin(rad(deg)); K = A([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def frame(a, n): a = unit(a); n = A(n, float); n = unit(n - a * (n @ a)); return np.stack([a, n, np.cross(a, n)], 1)
def quats(D): # 3x3 -> x, y, z, w, the shorter way from one still to the next
    m = A(D); q = np.zeros((*m.shape[:-2], 4)); t = 1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]
    K = np.zeros((*m.shape[:-2], 4, 4)); a = lambda i, j: m[..., i, j]
    K[..., 0, 0] = a(0, 0) - a(1, 1) - a(2, 2); K[..., 1, 1] = a(1, 1) - a(0, 0) - a(2, 2); K[..., 2, 2] = a(2, 2) - a(0, 0) - a(1, 1); K[..., 3, 3] = a(0, 0) + a(1, 1) + a(2, 2)
    for i, j, v in ((0, 1, a(0, 1) + a(1, 0)), (0, 2, a(0, 2) + a(2, 0)), (1, 2, a(1, 2) + a(2, 1)), (0, 3, a(2, 1) - a(1, 2)), (1, 3, a(0, 2) - a(2, 0)), (2, 3, a(1, 0) - a(0, 1))): K[..., i, j] = K[..., j, i] = v
    q = np.linalg.eigh(K / 3)[1][..., :, -1]; return q * np.where(q[..., 3:] < 0, -1, 1)
def game(v): v = A(v); return v[..., [1, 2, 0]]


class Body:
    def __init__(s, heads, rot): s.H = A(heads); s.R = A(rot)
    def turns(s, clip): return np.einsum('fbij,bkj->fbik', clip, s.R) # world attitudes of a clip's bones -> turns from the rest pose
    def joints(s, D, root=None):
        J = np.zeros((28, 3)); J[0] = s.H[0] if root is None else root
        for i in range(1, 28): J[i] = J[PAR[i]] + D[PAR[i]] @ (s.H[i] - s.H[PAR[i]])
        return J
    def level(s, D): # facing straight ahead
        f = A([d[0] for d in D]).mean(0)[:, 0]; return np.einsum('ij,fbjk->fbik', rot((0, 0, 1), -math.degrees(math.atan2(f[1], f[0]))), D)
    def bend(s, D, bones, ax, deg): D = D.copy(); D[bones] = rot(ax, deg) @ D[bones]; return D
    def arm(s, D, c, W, pole, fingers=None, back=None, curl=(8, 18), twist=.55, thumb=0):
        """the wrist of one arm to W; the elbow towards the pole; the way the fingers point, and the back of the hand"""
        D = D.copy(); up, fo, ha = [IX[f'{c} {n}'] for n in ('UpperArm', 'Forearm', 'Hand')]; H = s.H; S = s.joints(D)[up]; a, b = H[fo] - H[up], H[ha] - H[fo]; l1, l2 = np.linalg.norm(a), np.linalg.norm(b); el = np.cross(a, b); W = A(W, float)
        d = W - S; L = min(np.linalg.norm(d), (l1 + l2) * .995); u = unit(d); x = (l1 ** 2 - l2 ** 2 + L * L) / (2 * L); p = A(pole, float); p = unit(p - u * (p @ u)); E = S + u * x + p * math.sqrt(max(0, l1 ** 2 - x * x)); W = S + u * L; n = np.cross(E - S, W - E)
        D[up] = frame(E - S, n) @ frame(a, el).T; D[fo] = frame(W - E, n) @ frame(b, el).T
        f0 = H[IX[c + ' Finger2']] - H[ha]; t0 = H[IX[c + ' Finger0']] - H[ha]; b0 = np.cross(t0, f0) * (1 if c == 'L' else -1); fr = frame(f0, b0)
        if fingers is None: D[ha] = D[fo]
        else:
            D[ha] = frame(fingers, back) @ fr.T; e = unit(W - E); r = D[ha] @ D[fo].T; v = A([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]) / 2; tw = math.degrees(2 * math.atan2(v @ e, 1 + np.trace(r))) if np.trace(r) > -.99 else 180; D[fo] = rot(e, tw * twist) @ D[fo]
        q = D[ha] @ fr; f, k = q[:, 0], q[:, 1]; ax = np.cross(f, -k); D[IX[c + ' Finger2']] = rot(ax, curl[0]) @ D[ha]; D[IX[c + ' Finger21']] = rot(ax, curl[0] + curl[1]) @ D[ha]; D[IX[c + ' Finger0']] = rot(ax, thumb) @ D[ha]; return D
    def skin(s, co, bi, bw, D, root=None): J = s.joints(D, root); return np.einsum('nk,nkij,nkj->ni', bw, D[bi], co[:, None] - s.H[bi]) + np.einsum('nk,nki->ni', bw, J[bi])


def cycle(B, D, fps): # one cycle of the walking clip: how many frames, metres (a foot stands for 60 % of it)
    x = A([(lambda J: J[IX['L Foot'], 0] - J[0, 0])(B.joints(d)) for d in D]); s = x - x.mean(); n = min(range(18, min(len(s) - 1, 60)), key=lambda k: np.abs(s[k:] - s[:-k]).mean() + .0002 * k); return n, float(np.ptp(x) / .6)
