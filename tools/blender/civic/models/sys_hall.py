"""國父紀念館: a square hall in a colonnade under one great yellow roof with pointed, upturned corners; over the south entrance the eave is folded up into a concrete frame.
OpenStreetMap gives the edge of the roof, its fold and its flat top. x east, y north in the building's own axes ("axis")."""
import math
from ..core import Frame, block, steps, wall
from ..parts_temple import bar

def build(k, rec, o):
    m, far = k.near, k.far; Y, TP, CO, BR, WD, G, PQ, GO, ST = (k.v('colours.' + c) for c in ('tile', 'terrace', 'concrete', 'brick', 'white', 'glass', 'plaque', 'gold', 'steps')); ax, ay, deg = k.v('axis'); co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg)); z0 = k.foot
    at = lambda x, y, z=None: (ax + co * x - si * y, ay + si * x + co * y) + (() if z is None else (z,)); R = lambda a, b: Frame(at(*a), at(*b)); H = lambda n: k.v('heights.' + n)
    zp, ze, zc, zt, top, zf = H('podium'), k.v('eave'), H('corner'), H('terrace'), k.v('top'), H('frame'); E = k.v('plan.eave'); TW = k.v('plan.top'); TX = k.v('plan.tip'); fw, fv = k.v('entrance.half'), k.v('entrance.front')
    # one side of the roof, its middle at the foot of the slope: s -1..1 along it, t 0 eave to 1 terrace. The edge runs straight and swings out in the last fifth to a point; it begins to rise earlier
    def edge(s): a = max(0, (abs(s) - 0.8) / 0.2); return s * TX if abs(s) == 1 else s / 0.8 * 0.816 * E if abs(s) <= 0.8 else math.copysign(0.816 * E + (TX - 0.816 * E) * a, s), (TX - E) * a, a
    def P(side, s, t):
        u, d, a = edge(s); u = u + (s * TW - u) * t; v = (E + d) + (TW - E - d) * t; z = ze + (zt - ze) * (0.45 * t + 0.55 * t ** 2.1) + (zc - ze) * max(0, (abs(s) - 0.45) / 0.55) ** 2.4 * (1 - t) ** 2; x, y = ((u, -v), (v, u), (-u, v), (-v, -u))[side]; return at(x, y, z)
    TF = 0.68; Sn = [-1, -0.94, -0.87, -0.8, -0.65, -0.45, 0, 0.45, 0.65, 0.8, 0.87, 0.94, 1]; Tn = [0, 0.17, 0.35, 0.52, 0.68, 0.84, 1]
    for q, S, T in ((m, Sn, Tn), (far, [-1, -0.9, -0.8, -0.5, 0.5, 0.8, 0.9, 1], [0, 0.35, TF, 1])):
        for side in range(4):
            S_ = S if side else sorted(S + [-fw / 0.816 / E * 0.8, fw / 0.816 / E * 0.8]); hole = fw / 0.816 / E * 0.8
            with q.using('tile_gold' if q is m else q.mat):
                for a, b in zip(T, T[1:]):
                    for p, r in zip(S_, S_[1:]):
                        if side == 0 and abs(p + r) / 2 < hole and b <= TF + 0.01: continue  # the fold over the entrance
                        w = lambda s, t: (edge(s)[0] / 4.0, t * 7.5); q.face(k.v('colours.tile_tint') if q is m else Y, [P(side, p, a), P(side, r, a), P(side, r, b), P(side, p, b)], uv=[w(p, a), w(r, a), w(r, b), w(p, b)])
            for p, r in zip(S_, S_[1:]):  # the thick grey edge and the soffit
                if side == 0 and abs(p + r) / 2 < hole: continue
                a, b = P(side, p, 0), P(side, r, 0); dn = lambda v: (v[0], v[1], v[2] - 0.75); q.quad(CO, dn(a), dn(b), b, a); i = lambda s: P(side, s * 0.84, 0.0); u = [at(*((max(-40, min(40, edge(s)[0])), -40.0), (40.0, max(-40, min(40, edge(s)[0]))), (max(-40, min(40, -edge(s)[0])), 40.0), (-40.0, max(-40, min(40, -edge(s)[0]))))[side], ze - 0.9) for s in (p, r)]; f = [u[0], u[1], dn(b), dn(a)]; q.face('#b1ada4', f if math.dist(u[0], u[1]) > 0.01 else f[1:])
            for w in ((1,) if q is m else ()):  # the grey hips
                L = [P(side, 1, t) for t in T]
                for a, b in zip(L, L[1:]):
                    n = (-(b[1] - a[1]), b[0] - a[0]); l = math.hypot(*n) or 1; n = (n[0] / l * 0.55, n[1] / l * 0.55); A = [(p[0] - n[0], p[1] - n[1], p[2] - 0.2) for p in (a, b)]; B = [(p[0] + n[0], p[1] + n[1], p[2] - 0.2) for p in (a, b)]; up = lambda p: (p[0], p[1], p[2] + 0.75)
                    q.quad(CO, A[0], A[1], up(A[1]), up(A[0])); q.quad(CO, B[1], B[0], up(B[0]), up(B[1])); q.quad(CO, up(A[0]), up(A[1]), up(B[1]), up(B[0]))
                q.quad(CO, A[0], up(A[0]), up(B[0]), B[0])
    # the flat terrace on top with its white crenellated edge
    t4 = [(-TW, -TW), (TW, -TW), (TW, TW), (-TW, TW)]
    for q in (m, far): q.polygon(TP, [at(*p) for p in t4], zt)
    for i in range(4):
        f = R(t4[i], t4[(i + 1) % 4]); g = R(t4[(i + 1) % 4], t4[i]); [block(q, f, 0, f.L, zt - 0.6, zt + 0.7, WD, 0.25, -0.35, faces='fb+') for q in (m, far)]
        with m.fine(): n = 16; [block(m, f, f.L * (j + 0.5) / n - 1.0, f.L * (j + 0.5) / n + 1.0, zt + 0.7, top, WD, 0.2, -0.3, faces='fblr+') for j in range(n)]
    block(m, R((-6, -6), (6, -6)), 0, 12, zt, zt + 0.25, '#b9b3a6', 0, -12, faces='fblr+')
    # ---------- the entrance: a concrete frame, side walls that swing out, a sloping ceiling with ribs
    ty = -(E + (TW - E) * TF); zy = P(0, 0, TF)[2]; yc = lambda z: -40.5 - max(0, min(1, (z - zf + 5.4) / 3.2)) * (fv - 41.4)
    curve = [(-E + 0.5, ze - 0.8), (-E - 1.4, ze + 0.6), (-E - 3.1, ze + 2.6), (-fv + 1.5, ze + 5.0), (-fv + 0.4, zf - 1.4), (-fv, zf + 0.9)]  # the front edge of a side wall, (y, z)
    for q in (m, far):
        for s in (-1, 1):
            x0, x1 = s * (fw - 0.0), s * (fw - 2.6); N = len(curve)
            back = [P(0, 0, TF * i / (N - 1)) for i in range(N)]; back = [(-E + (E - TW) * TF * i / (N - 1), p[2]) for i, p in enumerate(back)]
            for i in range(N - 1):
                (y1, z1), (y2, z2) = curve[i], curve[i + 1]; (y3, z3), (y4, z4) = back[i], back[i + 1]; w = 1 - i / (N - 1); w2 = 1 - (i + 1) / (N - 1); xi, xj = s * (fw - 3.4 * w ** 1.5), s * (fw - 3.4 * w2 ** 1.5)
                f = [at(x0, y1, z1), at(x0, y3, z3), at(x0, y4, z4), at(x0, y2, z2)]; q.face(Y if i else CO, f if s > 0 else f[::-1])  # outside, tiled like the roof
                f = [at(xi, y1, z1), at(xi, max(y1, yc(z1)), z1), at(xj, max(y2, yc(z2)), z2), at(xj, y2, z2)]; q.face(WD, f[::-1] if s > 0 else f)  # inside, white
                f = [at(x0, y1, z1), at(x0, y2, z2), at(xj, y2, z2), at(xi, y1, z1)]; q.face(CO, f if s > 0 else f[::-1])  # the front edge
                a, b = at(x0 + s * 0.45, y1 - 0.35, z1), at(x0 + s * 0.45, y2 - 0.35, z2); c, d = at(x0 - s * 0.75, y2 - 0.35, z2), at(x0 - s * 0.75, y1 - 0.35, z1); q.face(CO, [a, b, c, d] if s > 0 else [d, c, b, a])
                if q is m: e, g = at(x0 + s * 0.45, y1 + 0.6, z1), at(x0 + s * 0.45, y2 + 0.6, z2); f = [a, e, g, b]; q.face(CO, f if s > 0 else f[::-1])
        f = R((-fw, -fv), (fw, -fv)); block(q, f, 0, f.L, zf - 2.2, zf, CO, 0.0, -1.0, faces='f+-b'); block(q, f, 0.6, f.L - 0.6, zf, zf + 0.7, '#8f918d', -0.2, -0.9, faces='f+')
        a, b = at(-fw, -fv + 0.8, zf - 0.1), at(fw, -fv + 0.8, zf - 0.1); c, d = at(fw, ty, zy), at(-fw, ty, zy)
        with q.using('tile_gold' if q is m else q.mat): q.face(k.v('colours.tile_tint') if q is m else Y, [a, b, c, d], uv=[(0, 0), (9, 0), (9, 4.5), (0, 4.5)])
        for x in (-fw, fw): bar(q, [at(x, -fv + 0.6, zf - 0.15), at(x, (ty - fv) / 2, (zy + zf) / 2 - 0.4), at(x, ty, zy - 0.1)], 0.9, 0.6, CO, -0.1)  # the grey rims of the fold
        q.quad('#d5cfbd', at(-fw, -40.5, zf - 5.4), at(fw, -40.5, zf - 5.4), at(fw, -fv + 0.9, zf - 2.2), at(-fw, -fv + 0.9, zf - 2.2))
    for i in range(9):  # ribs of the ceiling
        x = -12.8 + 3.2 * i; yb, zb, ya, za = -41.5, zf - 5.3, -fv + 0.9, zf - 2.2; [m.quad('#c3beb0', *(f if s > 0 else f[::-1])) for s, f in ((1, [at(x + 0.2, ya, za - 0.5), at(x + 0.2, yb, zb - 0.5), at(x + 0.2, yb, zb), at(x + 0.2, ya, za)]), (-1, [at(x - 0.2, ya, za - 0.5), at(x - 0.2, yb, zb - 0.5), at(x - 0.2, yb, zb), at(x - 0.2, ya, za)]))]; m.quad('#c3beb0', at(x - 0.2, yb, zb - 0.5), at(x + 0.2, yb, zb - 0.5), at(x + 0.2, ya, za - 0.5), at(x - 0.2, ya, za - 0.5))
    # ---------- columns: 14 to a side; on the south four taller ones carry the frame
    cp = k.v('plan.columns'); cr = 0.62; xs = [-46.8, -39.6, -32.4, -25.2, -18.0]
    def post(x, y, h, r=cr):
        for q, n in ((m, 8), (far, 4)):
            q.lathe(CO, *at(x, y), [(r * 1.08, zp), (r * 0.88, h)], n)
    for x in xs + [-v for v in xs]: post(x, -cp, ze - 0.8)
    n = 14
    for i in range(n): u = -cp + 2 * cp * i / (n - 1); post(u, cp, ze - 0.8)
    for i in range(1, n - 1): u = -cp + 2 * cp * i / (n - 1); post(cp, u, ze - 0.8); post(-cp, u, ze - 0.8)
    for x in (-12.6, -5.4, 5.4, 12.6): post(x, -cp - 3.4, zf - 4.6, 0.82); post(x, -cp + 3.6, zf - 5.6, 0.7); m.box(WD, *at(x, -cp - 4.4), zf - 5.6, 0.5, 2.2, 1.0, math.radians(deg))
    for y, z in ((-cp - 3.4, zf - 6.3), (-cp + 3.6, zf - 7.1)): f = R((-14, y), (14, y)); block(m, f, 0, f.L, z, z + 0.9, WD, 0.3, -0.3, faces='f+-b')
    for a, b in (((-cp, -cp), (-17, -cp)), ((17, -cp), (cp, -cp)), ((cp, -cp), (cp, cp)), ((cp, cp), (-cp, cp)), ((-cp, cp), (-cp, -cp))): f = R(a, b); block(m, f, 0, f.L, ze - 2.0, ze - 1.3, WD, 0.25, -0.25, faces='f+-b')
    # ---------- walls behind them: red brick between grey piers, white band above; dark glass behind the entrance
    b = k.v('plan.wall'); sq = [(-b, -b), (b, -b), (b, b), (-b, b)]
    for i in range(4):
        f = R(sq[i], sq[(i + 1) % 4]); L = f.L; c = L / 2
        for u0, u1 in (((0, c - 15), (c + 15, L)) if i == 0 else ((0, L),)):
            for q in (m, far): wall(q, f, u0, u1, zp, ze - 3.0, BR); wall(q, f, u0, u1, ze - 3.0, ze + 0.5, WD)
            n = round((u1 - u0) / 7.2); [block(m, f, u0 + (u1 - u0) * (j + 0.5) / n - 0.4, u0 + (u1 - u0) * (j + 0.5) / n + 0.4, zp, ze - 0.5, CO, 0.3, faces='flr') for j in range(n)]
            if i == 2: [wall(q, f, u0 + 3, u1 - 3, ze - 5.0, ze - 3.6, G, 0.1) for q in (m, far)]; [block(m, f, u0 + 3 + (u1 - u0 - 6) * j / 30 - 0.12, u0 + 3 + (u1 - u0 - 6) * j / 30 + 0.12, ze - 5.0, ze - 3.6, WD, 0.2, faces='flr') for j in range(31)]
        if i == 0:
            zz = zf - 5.0
            for q in (m, far): wall(q, f, c - 15, c + 15, zp, zz, G, -0.4); wall(q, f, c - 15, c + 15, zz, zz + 2.5, CO, -0.2)
            for u in (-14.2, -9.0, -8.0, 0, 8.0, 9.0, 14.2): u and block(m, f, c + u - 0.55, c + u + 0.55, zp, zz, CO, 0.2, faces='flr')
            with m.fine(): [wall(m, f, c + u - 0.07, c + u + 0.07, zp, zz, '#9a9d98', -0.3) for u in [j * 0.95 for j in range(-14, 15)]]
            wall(m, f, c - 13.6, c + 13.6, zp + 3.6, zp + 5.2, '#8e908b', -0.25)
    f = R((-5, -cp - 4.0), (5, -cp - 4.0)); block(m, f, 0.2, 9.8, zf - 6.4, zf - 3.4, PQ, 0.25, -0.1); wall(far, f, 0.2, 9.8, zf - 6.4, zf - 3.4, PQ, 0.3); k.text('館念紀父國', f, 5.0, zf - 5.7, 1.45, GO, 0.32, 0.22)
    # ---------- the podium, planted banks, the broad south stairs and a smaller one on each other side
    pd = k.v('plan.podium'); pr = [(-pd, -pd), (pd, -pd), (pd, pd), (-pd, pd)]
    for q in (m, far): q.prism('#a5a49d', [at(*p) for p in pr], z0, zp, top='#97958e')
    for i in range(4):
        f = R(pr[i], pr[(i + 1) % 4]); w = 15.5 if i == 0 else 5.0; n = 16; g0 = k.ground(*f.at(f.L / 2, 6)[:2]); rise = (zp - g0) / n; steps(m, f, f.L / 2 - w, f.L / 2 + w, n if i == 0 else 9, rise if i == 0 else (zp - g0) / 9, 0.42, ST, 0.0, g0, CO, 1.4); far.quad(ST, f.at(f.L / 2 - w, 0, zp), f.at(f.L / 2 - w, 6.7, g0), f.at(f.L / 2 + w, 6.7, g0), f.at(f.L / 2 + w, 0, zp))
        for a, b in ((0, f.L / 2 - w - 1.6), (f.L / 2 + w + 1.6, f.L)): m.quad('#566f45', f.at(a, 2.6, 0.5), f.at(b, 2.6, 0.5), f.at(b, 0.05, zp - 0.15), f.at(a, 0.05, zp - 0.15)); wall(m, f, a, b, z0, 0.5, '#566f45', 2.6)
