"""中央銀行: two blocks of pale stone striped with deep upright slots whose heads bend inwards; the older one with a set-back crown on a long podium over a row of piers,
the newer one with a cut corner and a second row of small windows on top. Flags and the aerial are left out."""
import math
from ..core import Frame, block, ccw, grow, wall
from ..parts_office import mix, relief, ribs

def build(k, rec, o):
    c = lambda n: k.v('colours.' + n); S, SH, G, PN, RF = (c(n) for n in ('stone', 'shade', 'slot', 'panel', 'roof')); m, far = k.near, k.far
    def local(ax): X, Y, deg = k.v(ax); co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return lambda e, n: (X + e * co - n * si, Y + e * si + n * co)
    def edges(at, r): r = ccw([at(*p) for p in r]); return r, [Frame(p, q) for p, q in zip(r, r[1:] + r[:1])]
    def far_slots(fr, u0, u1, z0, z1, n):  # a third of the slots, three times as wide
        q = max(2, round(n / 3)); w = (u1 - u0) / q; [wall(far, fr, u0 + w * (i + 0.27), u0 + w * (i + 0.73), z0, z1, mix(G, S, 0.25), 0.05) for i in range(q)]
    e = k.foot

    # ---------- the first building
    at = local('axis1'); H, zs, zp, zq = k.v('eave'), k.v('first.shoulder'), k.v('first.podium'), k.v('first.porch'); X0, X1, Y0, Y1 = -11.7, 8.9, -26.0, 26.7
    r, E = edges(at, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)])
    for f in E:
        n = k.v('first.long') if f.L > 30 else k.v('first.short'); lead = 3.4 if f.L > 30 else 3.0; ribs(m, f, 0, f.L, zp, zs, n, S, G, 0.72, lead, 0.6, panel=mix(G, S, 0.12), floors=8, ph=0.9, slope=1.3, sh=2.6, mitre=1.3)
        wall(far, f, 0, f.L, zp, zs - 1.3, S); P = f.at; far.quad(S, P(0, 0, zs - 1.3), P(f.L, 0, zs - 1.3), P(f.L - 1.3, -1.3, zs), P(1.3, -1.3, zs)); far_slots(f, lead, f.L - lead, zp, zs - 1.3, n)
        for q in (m, far): q.quad(S, P(1.3, -1.3, zs), P(f.L - 1.3, -1.3, zs), P(f.L - 1.9, -1.9, zs), P(1.9, -1.9, zs))
    i = 1.7; r2, E2 = edges(at, [(X0 + i, Y0 + i), (X1 - i, Y0 + i), (X1 - i, Y1 - i), (X0 + i, Y1 - i)])
    for f in E2:  # the crown, with short slits below its edge
        for q in (m, far): wall(q, f, 0, f.L, zs - 1.5, H, S)
        n = round((f.L - 5) / 1.45); [wall(m, f, 2.5 + (f.L - 5) * (j + 0.5) / n - 0.22, 2.5 + (f.L - 5) * (j + 0.5) / n + 0.22, zs + 0.7, zs + 2.2, G, 0.05) for j in range(n)]; block(m, f, 0, f.L, H - 0.5, H, S, 0.12, faces='f+-')
    for q in (m, far): q.polygon(RF, r2, H)
    b, Eb = edges(at, [(-15.1, -16.7), (X0, -16.7), (X0, 17.3), (-15.1, 17.3)])  # the back stairs
    for f in Eb:
        if f.L > 30 and f.n[0] < 0 or f.L < 5: [wall(q, f, 0, f.L, zp, zs - 2.6, S) for q in (m, far)]; n = 8; [wall(m, f, f.L * (j + 0.5) / n - 0.4, f.L * (j + 0.5) / n + 0.4, zp + 1, zs - 4, G, 0.05) for j in range(n)] if f.L > 30 else 0
    for q in (m, far): q.polygon(RF, b, zs - 2.6)
    p, Ep = edges(at, [(-15.1, -30.4), (13.2, -30.4), (13.2, 31.0), (-15.1, 31.0)]); front = max(range(4), key=lambda j: (Ep[j].L > 40) * (Ep[j].n[0] + 2))
    for j, f in enumerate(Ep):
        L = f.L; n = round(L / 4.4); street = f.n[0] > -0.5 or L < 40
        wall(m, f, 0, L, zq, zp - 0.6, S); block(m, f, 0, L, zp - 0.6, zp, S, 0.25, faces='flr+-'); block(m, f, 0, L, zp - 1.15, zp - 0.85, S, 0.12, faces='f+-'); wall(m, f, 0, L, zq + 0.1, zq + 0.5, SH, 0.05)
        q = n * 2; [wall(m, f, L * (i + 0.5) / q - 0.42, L * (i + 0.5) / q + 0.42, zq + 1.6, zq + 2.8, G, 0.05) for i in range(q)]
        relief(m, f, 0, L, 0, zq, 1, n, S, G, 0.5, 0.9, 1.1, 2.0 if street else 0.4, mull=1, mc='#7c7f80', pv=0.0); wall(m, f, 0, L, e, 0, S)
        wall(far, f, 0, L, e, zp, S); wall(far, f, 1, L - 1, 0.6, zq - 0.9, mix(G, S, 0.35), 0.05); wall(far, f, 1, L - 1, zq + 1.6, zq + 2.8, mix(G, S, 0.6), 0.05)
        if j == front:
            wall(m, f, L / 2 - 6.2, L / 2 + 6.2, zq + 1.45, zq + 2.95, S, 0.08); k.text('中央銀行', f, L / 2, zq + 1.55, 1.25, c('gold'), v=0.14, gap=1.3)
            w0, w1 = 3.0, L - 3.0; block(m, f, w0, w1, zq - 0.95, zq, S, 1.9, 0.0, faces='flr+-'); block(far, f, w0, w1, zq - 0.95, zq, S, 1.9, 0.0, faces='flr+'); nn = n
            for i in range(nn + 1): u = w0 + 0.45 + (w1 - w0 - 0.9) * i / nn; block(m, f, u - 0.45, u + 0.45, e, zq - 0.95, S, 1.85, 1.05, faces='flrb')
            block(m, f, L / 2 - 7, L / 2 + 7, e, 0.35, '#b1afa9', 3.4, 0.0, faces='flr+')
            for i in range(nn): u = w0 + 0.45 + (w1 - w0 - 0.9) * (i + 0.5) / nn; x, y, _ = f.at(u, 3.6); abs(u - L / 2) > 7.5 and m.lathe(c('hedge'), x, y, [(0.7, e), (0.75, 2.2), (0.45, 2.7), (0.0, 2.8)], 7)
    for q in (m, far): q.polygon(RF, p, zp)

    # ---------- the second building
    at = local('axis2'); H, zp, zf = k.v('top'), k.v('second.podium'), k.v('second.field'); n7 = k.v('second.rows'); r, E = edges(at, [(-14, -20.8), (-11.9, -23.4), (2.5, -23.4), (2.5, -17.6), (11.9, -8.5), (16.5, -8.5), (16.5, 17.7), (-14, 17.7)]); lean, hs = 1.4, 2.6; top = grow(r, -lean); nr = len(r)
    for i, f in enumerate(E):
        L = f.L; P = f.at; wall(m, f, 0, L, zp, H - hs, S); wall(far, f, 0, L, zp, H - hs, S)
        for q in (m, far): q.quad(S, P(0, 0, H - hs), P(L, 0, H - hs), (*top[(i + 1) % nr], H), (*top[i], H))
        if L < 3.6 or 5 < L < 6: continue
        side = 2.7 if L > 20 else 1.3 if L > 12 else 0.5; n = max(3, round((L - 2 * side - 0.6) / k.v('second.pitch'))); g = f.sub(side, L - side, 0.45); w = g.L; Q = g.at
        ribs(m, g, 0, w, zp + 0.6, zf, n, S, G, 0.68, 0.3, 0.4, panel=PN, floors=n7, ph=1.5, slope=0.45, sh=1.8); far_slots(f, side, L - side, zp + 0.6, zf - 1, n); block(m, g, 0, w, zp + 0.2, zp + 0.6, S, 0.0, -0.45, faces='flr-')
        for u in (0, w): t = Frame(Q(u, -0.45)[:2], Q(u, 0)[:2]) if u == 0 else Frame(Q(u, 0)[:2], Q(u, -0.45)[:2]); wall(m, t, 0, 0.45, zp + 0.6, zf - 1.8, S)
        for i in range(n):  # the row of short windows over the field, between fins that bend back with the roof edge
            u = side + 0.3 + (w - 0.6) * (i + 0.5) / n; wall(m, f, u - 0.32, u + 0.32, zf + 0.9, zf + 2.6, G, 0.05); wall(m, f, u - 0.32, u + 0.32, zf + 0.9, zf + 1.35, PN, 0.09)
        for i in range(n + 1): u = side + 0.3 + (w - 0.6) * i / n; block(m, f, u - 0.28, u + 0.28, zf + 0.6, H - hs, S, 0.22, faces='flr-'); m.quad(S, P(u - 0.28, 0.22, H - hs), P(u + 0.28, 0.22, H - hs), P(u + 0.28, -lean + 0.05, H + 0.02), P(u - 0.28, -lean + 0.05, H + 0.02))
        wall(far, f, side, L - side, zf + 0.9, zf + 2.6, mix(G, S, 0.5), 0.05)
        if L > 12:
            for i in range(n7):
                z = zp + 0.6 + (zf - zp - 0.6) * i / n7 + 1.7; [wall(m, f, u - 0.33, u + 0.33, z, z + 1.7, G, 0.05) for u in ((1.5, L - 1.5) if L > 20 else (0.65,))]
    for q in (m, far): q.polygon(RF, top, H - 0.02)
    p, Ep = edges(at, [(-15.3, -20.3), (-11.6, -24.0), (3.0, -24.0), (3.0, -17.8), (12.1, -8.9), (17.9, -8.9), (17.7, 19.0), (-15.3, 18.9)])
    for f in Ep:
        L = f.L; wall(m, f, 0, L, e, zp - 0.5, S); block(m, f, 0, L, zp - 0.5, zp, S, 0.25, faces='flr+-'); wall(m, f, 0, L, zp - 1.0, zp - 0.75, SH, 0.05); wall(far, f, 0, L, e, zp, S)
        if L < 4: continue
        n = max(2, round(L / 2.2)); [wall(m, f, L * (i + 0.5) / n - 0.4, L * (i + 0.5) / n + 0.4, zp - 2.7, zp - 1.5, G, 0.05) for i in range(n)]; n = max(1, round(L / 4.4)); [wall(m, f, L * (i + 0.5) / n - 1.5, L * (i + 0.5) / n + 1.5, 0.7, 3.9, G, 0.05) for i in range(n)]; [block(m, f, L * i / n - 0.4, L * i / n + 0.4, e, 4.4, S, 0.35, faces='flr+') for i in range(1, n)]
        wall(far, f, 0.8, L - 0.8, 0.7, 3.9, mix(G, S, 0.4), 0.05); wall(far, f, 0.8, L - 0.8, zp - 2.7, zp - 1.5, mix(G, S, 0.6), 0.05)
    for q in (m, far): q.polygon(RF, p, zp)
