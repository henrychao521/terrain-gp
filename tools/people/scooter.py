"""A generic Taiwanese 125 cc step-through scooter, modelled in code (no brand, no marks) in three levels of detail.
Run: blender -b --factory-startup -P scooter.py -- <out dir>      (Blender only for its BVH: the shade in the corners)
Out: scooter.bin (per vertex int16 x, y, z, class | int8 normal, uint8 shade; then uint16 indices) and scooter.json. kerb.js reads them.
Frame here: x ahead, y left, z up, metres, z = 0 the road, x = 0 between the wheels. Written out in the game's frame (nose +x, y up, z right).
Real sizes behind it: wheelbase 1.28 m, length 1.83 m, 12 inch wheels, seat 0.77 m high, 0.69 m over the grips, 1.23 m over the mirrors."""
import sys, json, math, numpy as np
CLS = ['paint', 'plastic', 'rubber', 'seat', 'metal', 'dark', 'mirror', 'head', 'amber', 'tail', 'plate', 'rim', 'glass']; K = {n: i for i, n in enumerate(CLS)}
Q = 1 / 16000
GRIP = [0.262, 0.275, 1.008]; SEAT = [-0.235, 0, 0.768]; PSEAT = [-0.55, 0, 0.822]; FLOOR = 0.276; PEG = [-0.34, 0.205, 0.352]  # what the riders hold and sit on (riders.py)
A = np.array


def cr(P, t, brk=()):
    """Catmull-Rom through P (n x k) at t (0 .. n-1); the curve breaks at the indices in brk"""
    P = np.asarray(P, float); n = len(P); i = min(max(int(math.floor(t)), 0), n - 2); f = t - i
    a, b = P[i], P[i + 1]; m0 = (b - P[i - 1]) / 2 if i > 0 and i not in brk else b - a; m1 = (P[i + 2] - a) / 2 if i + 2 < n and i + 1 not in brk else b - a
    f2, f3 = f * f, f * f * f; return (2 * f3 - 3 * f2 + 1) * a + (f3 - 2 * f2 + f) * m0 + (3 * f2 - 2 * f3) * b + (f3 - f2) * m1


class Body:
    def __init__(s): s.P, s.T, s.C, s.G, s.g = [], [], [], [], 0  # corners of triangles, class and smoothing group per triangle
    def tri(s, a, b, c, k, g):
        a, b, c = A(a, float), A(b, float), A(c, float)
        if np.linalg.norm(np.cross(b - a, c - a)) < 1e-8: return
        s.T.append((a, b, c)); s.C.append(K[k]); s.G.append(g)
    def grid(s, R, k, flip=None, sharp=(), wrap=False, axis=None):
        """R[i][j]: a sheet of points. k: a class, or one per strip j. sharp: strips j that start a new smoothing group. flip None: found from the middle of each ring"""
        R = np.asarray(R, float); ni, nj = R.shape[:2]; m = nj if wrap else nj - 1; g = []; cur = s.new()
        for j in range(m):
            if j in sharp and j: cur = s.new()
            g.append(cur)
        if flip is None:
            v = 0.0
            for i in range(ni - 1):
                c = (R[i].mean(0) + R[i + 1].mean(0)) / 2 if axis is None else A(axis, float)
                for j in range(m): a, b, d = R[i][j], R[i + 1][j], R[i][(j + 1) % nj]; v += np.dot(np.cross(b - a, d - a), (a + b + d) / 3 - c)
            flip = v < 0
        for i in range(ni - 1):
            for j in range(m):
                q = (j + 1) % nj; a, b, c, d = R[i][j], R[i + 1][j], R[i + 1][q], R[i][q]; kk = k if isinstance(k, str) else k[j]
                if flip: a, b, c, d = a, d, c, b
                s.tri(a, b, c, kk, g[j]); s.tri(a, c, d, kk, g[j])
        return flip
    def new(s): s.g += 1; return s.g
    def fan(s, ring, k, out):
        ring = np.asarray(ring, float); c = ring.mean(0); g = s.new(); n = len(ring); nn = sum(np.cross(ring[i] - c, ring[(i + 1) % n] - c) for i in range(n)); f = np.dot(nn, A(out, float)) < 0
        for i in range(1, n - 1): s.tri(ring[0], *((ring[i + 1], ring[i]) if f else (ring[i], ring[i + 1])), k, g)
    def half(s, S, k, us, vs, brk=(), ubrk=(), sharp=None, caps=(None, None)):
        """a body symmetric about y = 0: S[i][j] control points of its left half, from the middle below to the middle above; us, vs: steps per interval"""
        S = np.asarray(S, float); ni, nj = S.shape[:2]; ev = lambda u, v: cr([cr(S[:, j], u, ubrk) for j in range(nj)], v, brk)
        U = [i / us for i in range((ni - 1) * us + 1)]; V = []; strip = []
        for j in range(nj - 1):
            n = vs if isinstance(vs, int) else vs[j]
            for q in range(n): V.append(j + q / n); strip.append(j)
        V.append(nj - 1); L = A([[ev(u, v) for v in V] for u in U]); kk = [k if isinstance(k, str) else k[j] for j in strip]
        full = np.concatenate([L, (L * [1, -1, 1])[:, ::-1][:, 1:]], 1)  # once round: up the left, down the right
        sh = [i for i in range(len(V)) if V[i] in (brk if sharp is None else sharp)]; n = len(V) - 1; sh = set(sh) | {2 * n - i for i in sh} | {i for i in range(1, 2 * n) if (kk + kk[::-1])[i] != (kk + kk[::-1])[i - 1]}
        flip = s.grid(full, kk + kk[::-1], sharp=sh)
        for e, c in ((0, caps[0]), (-1, caps[1])):
            if c: r = full[e]; d = full[e].mean(0) - full[1 if e == 0 else -2].mean(0); s.fan(r if np.linalg.norm(r[0] - r[-1]) > 1e-5 else r[:-1], c, d)
        return ev, flip
    def patch(s, ev, uv, k, n=3, m=3, off=0.004, both=True, rim=True):
        """a lamp or a trim lying on a half() body: four corners in its (u, v), n x m, off: proud of it"""
        ev, _ = ev; a, b, c, d = [A(q, float) for q in uv]
        def pt(p):
            e = 0.02; o = ev(*p); du = ev(p[0] + e, p[1]) - ev(p[0] - e, p[1]); dv = ev(p[0], p[1] + e) - ev(p[0], p[1] - e); N = np.cross(du, dv); N /= np.linalg.norm(N) + 1e-9; mid = ev(p[0], 0) * .5 + ev(p[0], 99) * .5 if 0 else None
            return o, N
        R = []; N = []
        for i in range(n + 1):
            r = []
            for j in range(m + 1):
                f, h = i / n, j / m; p = (a * (1 - f) + b * f) * (1 - h) + (d * (1 - f) + c * f) * h; o, N0 = pt(p); r.append(o); N.append(N0)
            R.append(r)
        R = A(R); N = A(N).reshape(R.shape); nm = N.mean((0, 1)); c0 = R.mean((0, 1)); out = c0 - A([ev(*((a + b + c + d) / 4))[0] - (0.2 if s.nose > 0 else -0.2) * (1 if s.nose else 0), 0, c0[2]]) if s.nose else c0 * [0, 1, 0]
        sg = 1 if np.dot(nm, out) > 0 else -1; R = R + N * sg * off
        fl = np.dot(np.cross(R[1][0] - R[0][0], R[0][1] - R[0][0]), nm * sg) < 0; s.grid(R, k, flip=fl)
        # a rim down to the body
        rim = rim and off > 0.003
        if rim:
            B = R - N * sg * (off + 0.001)
            for e, f in ((R[0], B[0]), (R[-1], B[-1]), (R[:, 0], B[:, 0]), (R[:, -1], B[:, -1])): o = e.mean(0) - R.mean((0, 1)); s.grid([e, f], k, flip=np.dot(np.cross(f[0] - e[0], e[1] - e[0]), o) < 0)
        if both: s.grid(R * [1, -1, 1], k, flip=not fl); [s.grid(A([e, f]) * [1, -1, 1], k, flip=not np.dot(np.cross(f[0] - e[0], e[1] - e[0]), e.mean(0) - R.mean((0, 1))) < 0) for e, f in ((R[0], B[0]), (R[-1], B[-1]), (R[:, 0], B[:, 0]), (R[:, -1], B[:, -1]))] if rim else 0
    nose = 0
    def tube(s, path, r, k, seg=6, caps=True, phase=0.0, flat=1.0):
        P = [A(p, float) for p in path]; r = [r] * len(P) if np.isscalar(r) else r; R = []; ref = None
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); t /= np.linalg.norm(t); a = ref if ref is not None else (A([0, 0, 1.]) if abs(t[2]) < 0.9 else A([1., 0, 0])); a = a - t * np.dot(a, t); a /= np.linalg.norm(a); ref = a; b = np.cross(t, a)
            R.append([p + (a * math.sin(q) * flat + b * math.cos(q)) * r[i] for q in [(j + phase) / seg * 2 * math.pi for j in range(seg)]])
        s.grid(R, k, wrap=True)
        if caps: s.fan(R[0], k, P[0] - P[1]); s.fan(R[-1], k, P[-1] - P[-2])
        return R
    def box(s, c, h, k, rot=0.0, skip=()):
        """c middle, h half sizes, rot: pitch about y"""
        co, si = math.cos(rot), math.sin(rot); p = lambda x, y, z: A(c) + A([x * h[0] * co + z * h[2] * si, y * h[1], -x * h[0] * si + z * h[2] * co])
        for ax in range(3):
            for sg in (1, -1):
                if (ax, sg) in skip: continue
                o = [0, 0, 0]; o[ax] = sg; u, v = (ax + 1) % 3, (ax + 2) % 3; q = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): t = [0, 0, 0]; t[ax] = sg; t[u] = a; t[v] = b; q.append(p(*t))
                s.fan(q, k, p(*o) - A(c))
    def mirror(s, f): # a part on the left, and the same on the right
        n = len(s.T); f(); m = [1, -1, 1]
        gm = {}
        for i in range(n, len(s.T)): a, b, c = s.T[i]; s.T.append((a * m, c * m, b * m)); s.C.append(s.C[i]); gm.setdefault(s.G[i], None) is None and gm.__setitem__(s.G[i], s.new()); s.G.append(gm[s.G[i]])


def wheel(B, x, r, w, seg, lv, disc):
    prof = [(r - .058, -.80 * w, 'rubber'), (r - .030, -w, 'rubber'), (r - .006, -.62 * w, 'rubber'), (r - .006, .62 * w, 'rubber'), (r - .030, w, 'rubber'), (r - .058, .80 * w, 'rubber')]; prof[2] = (r, -.5 * w, 'rubber'); prof[3] = (r, .5 * w, 'rubber')
    ang = [-math.pi / 2 + i / seg * 2 * math.pi for i in range(seg)]; ring = lambda q, y: [[x + math.cos(a) * q, y, r + math.sin(a) * q] for a in ang]
    if lv: prof = [prof[0], prof[2], prof[3], prof[5]]
    n = len(prof)
    R = A([ring(q, y) for q, y, _ in prof]); B.grid(R, 'rubber', wrap=True, axis=None, flip=B_flip(R, [x, 0, r]))
    if lv:  # closed discs
        for sd in (1, -1): B.fan(ring(r - .058, sd * .8 * w), 'rim', [0, sd, 0])
        return
    ri = r - .058
    for sd in (1, -1): R = A([ring(ri, sd * .80 * w), ring(ri - .012, sd * .72 * w)]); B.grid(R, 'rim', wrap=True, flip=side_flip(R, sd))
    R = A([ring(ri - .012, -.72 * w), ring(ri - .012, .72 * w)]); B.grid(R, 'rim', wrap=True, flip=not B_flip(R, [x, 0, r]))  # the barrel, seen from inside
    for i in range(5):  # spokes: a flat blade each, wide at the hub
        a = math.pi / 2 + i / 5 * 2 * math.pi; d = A([math.cos(a), 0, math.sin(a)]); t = A([-math.sin(a), 0, math.cos(a)]); c = A([x, 0, r]); S = []
        for q, hw, hy in ((.03, .020, .55 * w), (ri - .008, .013, .60 * w)): S.append([c + d * q + t * hw * u + A([0, hy * v, 0]) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        B.grid(S, 'rim', wrap=True, sharp=(1, 2, 3))
    B.tube([[x, -w * .95, r], [x, w * .95, r]], .036, 'metal', 8)
    if disc:
        for y, o in ((w * .98, 1),): R = A([[[x + math.cos(a) * q, y, r + math.sin(a) * q] for a in ang] for q in (.108, .062)]); B.grid(R, 'metal', wrap=True, flip=side_flip(R, o))


def B_flip(R, c):  # the strip in the middle faces away from the axle?
    i = (len(R) - 1) // 2; a, b, d = R[i][0], R[i + 1][0], R[i][1]; m = (a + b + d) / 3 - A(c); m[1] = 0; return np.dot(np.cross(b - a, d - a), m) < 0
def side_flip(R, sd): a, b, d = R[0][0], R[1][0], R[0][1]; return np.cross(b - a, d - a)[1] * sd < 0


def scooter(lv, stand):
    B = Body(); hi = lv == 0; FX, RX, FR, RR = 0.655, -0.625, 0.232, 0.236
    wheel(B, FX, FR, .054, 16 if hi else 8, lv, True); wheel(B, RX, RR, .060, 16 if hi else 8, lv, False)
    # ---- front apron: sections from the top down; half profile from the middle of the nose round the edge to the middle of the inner face
    ap = []
    for z, xc, xs, ys in [(.972, .385, .305, .100), (.925, .445, .322, .150), (.85, .505, .345, .197), (.76, .548, .366, .226), (.66, .560, .380, .238), (.565, .535, .392, .238), (.47, .470, .392, .226), (.37, .405, .375, .204), (.275, .372, .345, .180)]:
        ap.append([[xc, 0, z], [xc - .006, ys * .24, z], [xc - (xc - xs) * .30, ys * .56, z + .004], [xs + (xc - xs) * .30, ys * .86, z], [xs, ys, z], [xs - .022, ys - .012, z], [xs - .040, ys * .55, z], [xs - .075, 0, z]])
    B.nose = 1; e = B.half(ap, ['paint', 'paint', 'paint', 'paint', 'plastic', 'plastic', 'plastic'], 1, 1, brk=(2, 4, 5), caps=('plastic', 'plastic')) if hi else B.half([[ap[i][j] for j in (0, 2, 4, 6, 7)] for i in (0, 2, 4, 6, 8)], ['paint'] * 2 + ['plastic'] * 2, 1, 1, brk=(1, 2), caps=('plastic', 'plastic'))
    U = (lambda u: u) if hi else (lambda u: u / 2); n, m = (3, 3) if hi else (1, 1)  # the light body has every second section and point
    if hi: B.patch(e, [(1.95, 0), (3.75, 0), (2.75, 2.95), (1.55, 3.05)], 'glass', 3, 4, .0022)
    B.patch(e, [(U(2.25), U(.35)), (U(3.30), U(.35)), (U(2.72), U(2.15)), (U(2.02), U(2.25))], 'head', n, m, .0055, rim=hi); B.patch(e, [(U(1.80), U(1.55)), (U(1.98), U(1.45)), (U(1.80), U(2.85)), (U(1.66), U(2.85))], 'amber', 1, 3 if hi else 1, .0055, rim=hi)
    if hi:
        B.patch(e, [(4.3, 0.0), (5.6, 0.0), (5.5, 1.15), (4.5, 1.5)], 'plastic', 2, 2, .002)  # grille under the nose
        B.box([.314, 0, .60], [.018, .085, .080], 'plastic', skip=((0, 1),)); B.tube([[.268, 0, .872], [.283, 0, .868]], .018, 'metal', 6)  # glove box, ignition lock
    # ---- mudguard over the front wheel
    mg = []; N = 8 if hi else 3
    for i in range(N + 1):
        a = math.radians(8 + (142 - 8) * i / N); f = 1 - .28 * abs(2 * i / N - 1) ** 3; pt = lambda y, r: [FX + math.cos(a) * r, y * f, FR + math.sin(a) * r]
        mg.append([pt(0, .274), pt(.040, .271), pt(.066, .252), pt(.070, .215), pt(.062, .215), pt(.050, .247), pt(0, .256)] if hi else [pt(0, .274), pt(.064, .254), pt(.070, .215), pt(0, .250)])
    B.half(mg, ['paint'] * 3 + ['plastic'] * 3 if hi else ['paint', 'paint', 'plastic'], 1, 1, brk=(2, 3, 4) if hi else (1, 2), caps=('paint', 'paint'))
    fk = lambda y: B.tube([[FX - .012, y, FR - .02], [FX - .035, y, FR + .10], [.492, y * .92, .60]], [.022, .021, .015], 'metal' if y else 'dark', 6 if hi else 3, caps=hi)
    fk(.088); fk(-.088)
    if hi: B.box([FX - .098, .082, FR + .045], [.030, .017, .044], 'dark', .35)
    # ---- handlebar cowl, dash, grips, levers, mirrors
    hs = []
    for x, z, w, h in [(.150, .985, .040, .012), (.180, .998, .088, .030), (.235, 1.012, .118, .046), (.315, 1.018, .124, .054), (.385, 1.004, .100, .044), (.428, .984, .052, .020)] if hi else [(.150, .985, .040, .012), (.235, 1.012, .118, .046), (.35, 1.012, .115, .050), (.428, .984, .052, .020)]:
        hs.append([[x, 0, z - h], [x, w * .62, z - h * .9], [x, w, z - h * .15], [x - .01, w * .80, z + h * .72], [x - .015, 0, z + h]])
    B.nose = 0; e = B.half(hs, ['dark', 'dark', 'paint', 'paint'] if hi else ['dark', 'dark', 'paint', 'paint'], 1, 1, brk=(2,), caps=('dark', 'paint'))
    if hi:
        ds = [[x - .006, y, z] for x, y, z in ((.172, .062, 1.024), (.250, .078, 1.058), (.250, -.078, 1.058), (.172, -.062, 1.024))]; B.fan([[p[0], p[1], p[2] + .006] for p in ds], 'glass', [-.3, 0, 1])
        ws = [[(.350, y * .10, 1.052 + 0 * abs(y)), (.318, y * .088, 1.110)] for y in (-1, -.5, 0, .5, 1)]; ws = A(ws, float); ws[:, :, 0] -= A([.045, .012, 0, .012, .045])[:, None]; B.grid(ws, 'glass', flip=False); B.grid(ws - [.004, 0, 0], 'glass', flip=True)  # low fly screen
    def bar():
        gx, gy, gz = GRIP
        if hi: B.tube([[.285, .10, 1.005], [.272, .175, 1.006]], .013, 'metal', 6, False); B.box([.270, .184, 1.008], [.022, .020, .021], 'dark')
        B.tube([[.268 if hi else .28, .200 if hi else .10, 1.007], [gx - .012, .343, gz + .002]], .0165, 'rubber', 8 if hi else 4)
        if hi: B.tube([[.292, .178, 1.004], [.326, .215, 1.000], [.330, .285, .996], [.318, .338, .994]], [.007, .007, .006, .005], 'metal', 4, True, 0, 1.4)
        B.tube([[.282, .172, 1.015], [.280, .196, 1.075], [.262, .245, 1.150]], .0052 if hi else .006, 'dark', 4 if hi else 3, False)
        c = A([.252, .262, 1.172]); f = A([-.965, -.20, .10]); f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); n = 10 if hi else 5; w, h = .072, .042
        o = lambda k, d: [c + r * w * k * math.copysign(abs(math.cos(a)) ** .75, math.cos(a)) + u * h * k * math.copysign(abs(math.sin(a)) ** .75, math.sin(a)) + f * d for a in [(i + .5) / n * 2 * math.pi for i in range(n)]]
        B.grid([o(1, .004), o(.94, -.018), o(.45, -.034)] if hi else [o(1, .004), o(.5, -.03)], 'dark', wrap=True); B.fan(o(.45 if hi else .5, -.034), 'dark', -f); B.fan(o(1, .004) if not hi else o(.93, .0045), 'mirror', f); hi and B.grid([o(1, .004), o(.93, .0044)], 'dark', wrap=True, flip=fan_flip(o(1, .004), o(.93, .0044), f))
    B.mirror(bar)
    # ---- floor and what is under it
    fl = [[[x, 0, zb], [x, w * .62, zb + .004], [x, w * .90, zb + .045], [x, w, .262], [x, w * .965, FLOOR], [x, w * .3, FLOOR], [x, 0, FLOOR]] for x, w, zb in [(-.12, .145, .180), (-.02, .176, .172), (.14, .186, .170), (.30, .188, .178), (.405, .176, .205)]]
    if hi: B.half(fl, ['plastic', 'plastic', 'paint', 'plastic', 'rubber', 'rubber'], 1, 1, brk=(1, 2, 3, 4, 5), caps=('plastic', 'plastic'))
    else: B.half([[f[j] for j in (0, 2, 3, 6)] for f in fl[::2]], ['plastic', 'paint', 'rubber'], 1, 1, brk=(1, 2), caps=('plastic', None))
    if hi: [B.box([.13, y, FLOOR + .002], [.15, .007, .004], 'plastic', skip=((2, -1), (0, 1), (0, -1))) for y in (-.13, -.09, .09, .13)]
    # ---- side panels and tail: half profile from the middle below to the middle above, a crease along the lower edge and one along the flank
    bd = []
    for x, zb, zt, wb, wm, wt, zm in [(.020, .272, .668, .052, .060, .040, .50), (.002, .270, .700, .100, .112, .072, .50), (-.045, .270, .718, .136, .150, .098, .50), (-.13, .285, .724, .150, .172, .118, .52), (-.27, .355, .734, .150, .188, .136, .565), (-.42, .440, .756, .142, .190, .138, .625), (-.58, .520, .784, .124, .178, .126, .680), (-.73, .585, .806, .100, .150, .106, .722), (-.85, .640, .818, .076, .112, .082, .752), (-.915, .690, .815, .052, .076, .058, .765)]:
        bd.append([[x, 0, zb], [x, wb * .72, zb + .002], [x, wb, zb + .030], [x, (wb + wm) / 2 + .012, (zb + .03) * .45 + zm * .55], [x, wm, zm], [x, wm * .955, zm + (zt - zm) * .35], [x, wt * 1.02, zt - .010], [x, wt * .5, zt], [x, 0, zt]])
    if not hi: bd = [bd[i] for i in (0, 2, 4, 6, 8, 9)]
    B.nose = 0; e = B.half(bd, ['plastic', 'plastic'] + ['paint'] * 4 + ['plastic'] * 2, 1, 1, brk=(2, 4, 6), caps=('plastic', None)) if hi else B.half([[b[j] for j in (0, 2, 4, 6, 8)] for b in bd], ['plastic', 'paint', 'paint', 'plastic'], 1, 1, brk=(1, 2, 3), caps=('plastic', None))
    n, m = (3, 2) if hi else (1, 1)
    if hi: B.patch(e, [(2.7, 2.12), (4.9, 2.12), (4.3, 3.45), (3.05, 3.1)], 'dark', 4, 2, .002); B.patch(e, [(5.8, 4.3), (8.0, 4.35), (7.9, 4.75), (5.5, 4.75)], 'dark', 4, 1, .002)  # air inlet, trim line
    # tail lamp and rear indicators: a block closing the tail
    tl = []
    for x, z0, z1, w in [(-.915, .688, .817, .076), (-.938, .700, .806, .068), (-.948, .716, .794, .050)]: tl.append([[x, 0, z0], [x, w * .75, z0 + .006], [x, w, (z0 + z1) / 2], [x, w * .75, z1 - .006], [x, 0, z1]])
    B.half(tl if hi else tl[::2], 'tail', 1, 1, brk=(2,), caps=(None, 'tail'))
    if hi: B.patch(e, [(8.05, 3.2), (8.9, 3.1), (8.9, 3.95), (8.05, 3.95)], 'amber', 1, 1, .005)
    # ---- seat, two levels
    st = []
    for x, z, w, zb in [(.052, .700, .036, .684), (.036, .732, .066, .690), (-.005, .756, .092, .697), (-.07, .766, .112, .704), (-.18, .768, .142, .712), (-.30, .770, .158, .722), (-.38, .782, .160, .732), (-.45, .812, .154, .746), (-.56, .822, .144, .764), (-.69, .824, .122, .784), (-.775, .816, .094, .798), (-.80, .806, .070, .796)]:
        st.append([[x, w * .90, zb - .012], [x, w, zb + (z - zb) * .30], [x, w * .955, zb + (z - zb) * .74], [x, w * .74, z - .003], [x, w * .36, z], [x, 0, z - .002]])
    B.half(st, 'seat', 1, 1, brk=(1,), caps=('seat', 'seat')) if hi else B.half([[st[i][j] for j in (0, 1, 3, 5)] for i in (0, 3, 6, 8, 11)], 'seat', 1, 1, brk=(1,), caps=('seat', 'seat'))
    # ---- grab rail
    gr = [(-.50, .150, .775), (-.60, .162, .822), (-.76, .142, .858), (-.865, .085, .868)]; gr = [[x, y, z] for x, y, z in gr] + [[-.885, 0, .868]] + [[x, -y, z] for x, y, z in gr[::-1]]; B.tube(gr if hi else gr[1:-1:2] , .0115 if hi else .012, 'metal', 5 if hi else 3, False)
    if hi: B.box([-.80, 0, .838], [.075, .028, .010], 'dark', .05)
    # ---- rear mudguard with the plate (blank)
    rf = [[(-.70, .064, .655), (-.70, -.064, .655)], [(-.845, .070, .620), (-.845, -.070, .620)], [(-.915, .066, .540), (-.915, -.066, .540)], [(-.955, .060, .400), (-.955, -.060, .400)]]; rf = A(rf, float); SIDE = side_up(rf); B.grid(rf if hi else rf[1:], 'plastic', flip=SIDE); B.grid(rf - [-.010, 0, .006] if hi else rf[1:] + [.006, 0, 0], 'plastic', flip=not SIDE)
    if hi: o = rf - [-.010, 0, .006]; [B.grid([rf[:, j], o[:, j]], 'plastic', flip=bool(j)) for j in (0, 1)]; B.grid([rf[-1], o[-1]], 'plastic', flip=False)
    pl = [(-.922, .555), (-.965, .425)]; d = A([-.952, 0, -.30]); B.fan([[pl[0][0], .098, pl[0][1]], [pl[0][0], -.098, pl[0][1]], [pl[1][0], -.098, pl[1][1]], [pl[1][0], .098, pl[1][1]]], 'plate', [-1, 0, 0]); hi and B.fan([[pl[0][0] + .004, .098, pl[0][1]], [pl[0][0] + .004, -.098, pl[0][1]], [pl[1][0] + .004, -.098, pl[1][1]], [pl[1][0] + .004, .098, pl[1][1]]], 'dark', [1, 0, 0])
    if hi: B.box([-.942, 0, .585], [.012, .030, .010], 'dark')
    # ---- drive: belt case on the left, engine, wheel arm, silencer on the right
    def case(y0, y1, ends, k, nn):
        (x0, z0, r0), (x1, z1, r1) = ends; o = []; ax = math.atan2(z1 - z0, x1 - x0)
        for i in range(nn + 1): a = ax + math.pi / 2 + math.pi * i / nn; o.append((x0 + math.cos(a) * r0, z0 + math.sin(a) * r0, x0, z0))
        for i in range(nn + 1): a = ax - math.pi / 2 + math.pi * i / nn; o.append((x1 + math.cos(a) * r1, z1 + math.sin(a) * r1, x1, z1))
        R = lambda y, s: [[a * s + c * (1 - s), y, b * s + d * (1 - s)] for a, b, c, d in o]; L = [R(y0, 1), R(y1 - .018, 1), R(y1, .84)] if hi else [R(y0, 1), R(y1, .9)]; B.grid(L, k, wrap=True); B.fan(L[-1], k, [0, y1 - y0, 0]); B.fan(L[0], k, [0, y0 - y1, 0])
        if hi: B.fan(R(y1 + .002, .45), 'metal', [0, 1, 0])
    case(.062, .142, ((-.17, .285, .098), (RX, RR, .078)), 'dark', 4 if hi else 2)
    B.box([-.18, -.012, .285], [.125, .085, .095], 'dark', skip=((2, -1),) if hi else ((2, -1), (0, -1)))
    if hi:
        B.tube([[-.17, -.09, .29], [-.17, -.128, .29], [-.17, -.138, .29]], [.082, .080, .055], 'metal', 10); B.box([-.45, .105, .415], [.12, .038, .045], 'dark', .12)  # fan cover; air filter over the belt case
        B.box([-.47, -.098, .262], [.16, .012, .022], 'metal', .12); B.mirror(lambda: B.tube([[RX + .015, .152, .265], [-.545, .148, .585]], .023, 'dark', 5, False)); B.mirror(lambda: B.tube([[RX + .009, .152, .29], [-.572, .149, .475]], .029, 'metal', 5, False))
        B.tube([[-.12, -.075, .200], [-.24, -.125, .165], [-.36, -.150, .195], [-.43, -.160, .245]], .013, 'metal', 5, False)
    M0, M1 = A([-.40, -.158, .235]), A([-.885, -.172, .335]); L = [0, .06, .22, .86, .97, 1]; r = [.022, .046, .060, .057, .044, .020]
    if not hi: L, r = [0, .15, .9, 1], [.025, .058, .055, .02]
    B.tube([M0 + (M1 - M0) * t for t in L], r, 'dark', 9 if hi else 4, True, .5)
    if hi: hsd = [M0 + (M1 - M0) * t + A([0, -.030, .030]) for t in (.20, .34, .78, .90)]; B.tube(hsd, [.030, .037, .037, .028], 'metal', 6, True)
    # ---- pegs, stands
    def peg(): B.box([PEG[0], PEG[1] - .010, PEG[2] - .012], [.042, .032, .010], 'rubber' if hi else 'plastic', skip=((1, -1),))
    if hi: B.mirror(peg); B.mirror(lambda: B.tube([[-.27, .085, .165], [-.40, .112, .130], [-.47, .128, .118]], .010, 'dark', 4)); B.tube([[-.33, .100, .150], [-.33, -.100, .150]], .010, 'dark', 4, False)
    ft = [-.030, .252, .028] if stand else [-.36, .150, .150]
    if hi: B.tube([[-.105, .085, .190], ft], .010, 'metal', 5)
    if stand and hi: B.box([ft[0], ft[1] + .008, .0265], [.030, .024, .004], 'metal')
    if '--count' in sys.argv: print({CLS[i]: B.C.count(i) for i in range(len(CLS))})
    return B


def fan_flip(a, b, f): a, b = A(a), A(b); return np.dot(np.cross(b[0] - a[0], a[1] - a[0]), f) < 0
def side_up(r): return np.cross(r[1][0] - r[0][0], r[0][1] - r[0][0])[2] < 0


def far():
    """the shape from 40 m and further, about a hundred triangles"""
    B = Body()
    for x, r in ((.655, .232), (-.625, .236)):
        o = [[x + math.cos(-math.pi / 2 + i / 6 * 2 * math.pi) * r, 0, r + math.sin(-math.pi / 2 + i / 6 * 2 * math.pi) * r] for i in range(6)]
        for sd in (1, -1): B.fan(A(o) + [0, .05 * sd, 0], 'rubber', [0, sd, 0])
        R = A([A(o) - [0, .05, 0], A(o) + [0, .05, 0]]); B.grid(R, 'rubber', wrap=True, flip=B_flip(R, [x, 0, r]))
    def lf(S, k, caps): B.half([[[x, 0, z0], [x, w, z0 + (z1 - z0) * .3], [x2, w * .8, z1], [x2, 0, z1]] for x, x2, z0, z1, w in S], k, 1, 1, brk=(1, 2), caps=caps)
    lf([(-.02, -.02, .27, .71, .13), (-.45, -.45, .46, .77, .19), (-.93, -.93, .69, .81, .07)], ['plastic', 'paint', 'paint'], ('plastic', 'tail'))
    B.box([-.36, 0, .775], [.40, .13, .035], 'seat', -.05, skip=((2, -1),)); B.box([.14, 0, .235], [.27, .17, .04], 'plastic', skip=((2, -1), (0, 1), (0, -1)))
    R = [[[.36, .0, .29], [.35, .19, .29], [.33, .10, .29]], [[.555, 0, .68], [.38, .235, .68], [.33, .1, .68]], [[.40, 0, .97], [.31, .11, .97], [.27, .05, .97]]]; B.half([[r[0], r[1], [r[2][0], 0, r[2][2]]] for r in R], ['paint', 'plastic'], 1, 1, brk=(1,), caps=(None, None))
    B.box([.27, 0, 1.005], [.10, .11, .04], 'dark', skip=((2, -1),)); B.box([.262, 0, 1.008], [.016, .34, .016], 'rubber', skip=((2, -1),))
    B.mirror(lambda: B.fan([[.252, .20, 1.14], [.252, .33, 1.14], [.252, .33, 1.21], [.252, .20, 1.21]], 'mirror', [-1, 0, 0])); B.fan([[-.95, .09, .43], [-.95, -.09, .43], [-.92, -.09, .55], [-.92, .09, .55]], 'plate', [-1, 0, 0])
    B.mirror(lambda: B.fan([[.492, .115, .71], [.558, 0, .71], [.505, 0, .82], [.455, .10, .82]], 'head', [1, .3, 0]))
    B.box([.71, 0, .46], [.17, .07, .035], 'paint', .1, skip=((2, -1), (0, -1))); B.box([-.42, 0, .27], [.36, .14, .07], 'dark', skip=((2, -1), (0, 1), (0, -1)))
    return B


def finish(B, ang=38):
    """corner normals (shared inside a smoothing group where faces meet at less than ang), shade from the corners of the body, indexed"""
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    T = A(B.T); F = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(F, axis=1); F = F / area[:, None]; ca = math.cos(math.radians(ang)); at = {}
    for i, t in enumerate(T):
        for j in range(3): at.setdefault((*np.round(t[j] * 5000).astype(int), B.G[i]), []).append(i)
    N = np.zeros_like(T)
    for i, t in enumerate(T):
        for j in range(3): l = at[(*np.round(t[j] * 5000).astype(int), B.G[i])]; v = sum(F[q] * area[q] for q in l if np.dot(F[q], F[i]) > ca); N[i, j] = v / np.linalg.norm(v)
    if (T[:, :, 2].min() < -1e-6): raise SystemExit('below the road: %f' % T[:, :, 2].min())
    g = [Vector((-3, -3, 0)), Vector((3, -3, 0)), Vector((3, 3, 0)), Vector((-3, 3, 0))]; vs = [Vector(p) for t in T for p in t]; bvh = BVHTree.FromPolygons(vs + g, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))] + [tuple(3 * len(T) + q for q in (0, 1, 2)), tuple(3 * len(T) + q for q in (0, 2, 3))])
    rng = np.random.default_rng(3); D = rng.normal(size=(96, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; memo = {}; S = np.zeros(T.shape[:2])
    for i, t in enumerate(T):
        c = t.mean(0)
        for j in range(3):
            k = (*np.round(t[j] * 3000).astype(int), *np.round(N[i, j] * 8).astype(int))
            if k not in memo:
                o = t[j] * .97 + c * .03 + F[i] * .004; w = h = 0.0
                for d in D:
                    q = float(d @ N[i, j])
                    if q <= 0.05: continue
                    w += q; hit = bvh.ray_cast(Vector(o), Vector(d), .45)
                    if hit[0] is not None: h += q * (1 - hit[3] / .45 * .75)
                memo[k] = 1 - .85 * h / w
            S[i, j] = memo[k]
    key = {}; V = []; I = []
    for i in range(len(T)):
        for j in range(3):
            x, y, z = T[i, j]; p = np.round(A([x, z, -y]) / Q).astype(int); n = np.round(A([N[i, j][0], N[i, j][2], -N[i, j][1]]) * 127).astype(int); s = int(round(S[i, j] * 255)); k = (*p, B.C[i], *n)
            if k not in key: key[k] = len(V); V.append((*p, B.C[i], *n, s))
            I.append(key[k])
    return V, I


def main(out):
    import os; os.makedirs(out, exist_ok=True); blob = b''; J = {'q': Q, 'classes': CLS, 'grip': GRIP, 'lod': {}}
    P = {'near': scooter(0, True), 'ride': scooter(0, False), 'mid': scooter(1, False), 'far': far()}
    for n, B in P.items():
        V, I = finish(B); V = A(V); a = V[:, :4].astype('<i2').tobytes(); b = V[:, 4:7].astype('i1'); b = np.concatenate([b.view('u1'), V[:, 7:].astype('u1')], 1).tobytes(); c = A(I, '<u2').tobytes(); at = len(blob); blob += a + b + c; blob += b'\0' * (-len(blob) % 4)
        J['lod'][n] = {'at': at, 'nv': len(V), 'ni': len(I)}; p = V[:, :3] * Q; print(n, 'tris', len(I) // 3, 'verts', len(V), 'min', p.min(0).round(3), 'max', p.max(0).round(3))
    open(out + '/scooter.bin', 'wb').write(blob); json.dump(J, open(out + '/scooter.json', 'w'), separators=(',', ':')); print(len(blob), 'bytes')


if __name__ == '__main__': main(sys.argv[sys.argv.index('--') + 1])
