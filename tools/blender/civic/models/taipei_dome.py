"""臺北大巨蛋: a smooth oval shell of metal plates over the outline from OpenStreetMap. Below the widest line long slots are cut into it, deep and open on the south, narrowing to nothing on the north."""
import math
from ..core import GLASS, Frame, centre
from ..parts_span import loft, strut

def build(k, rec, o):
    m, far = k.near, k.far; A, B, C_, CAP, G, CO, LV, FL = (k.v('colours.' + c) for c in ('light', 'mid', 'dark', 'cap', 'glass', 'column', 'louvre', 'floor')); top, zw = k.v('top'), k.v('widest'); deg = k.v('axis'); cx, cy = centre(o); z0 = k.foot
    r_at = lambda a: next((t for t in (hit(a, p, q) for p, q in zip(o, o[1:] + o[:1])) if t), 0)
    def hit(a, p, q):
        c, s = math.cos(a), math.sin(a); px, py, qx, qy = p[0] - cx, p[1] - cy, q[0] - cx, q[1] - cy; d1, d2 = c * py - s * px, c * qy - s * qx
        if d1 * d2 > 0 or d1 == d2: return None
        f = d1 / (d1 - d2); t = c * (px + (qx - px) * f) + s * (py + (qy - py) * f); return t if t > 0 else None
    def slot(d):  # how far the slots are open at this bearing: 1 on the south side, 0 on the north and at the mall
        d = d % 360; lo, hi, soft = k.v('slots.from'), k.v('slots.to'), k.v('slots.fade'); e = (d - lo) % 360; w = (hi - lo) % 360; return max(0.0, min(1.0, min(e / 12, (w - e) / soft))) if e < w else 0.0
    S = k.v('slots.heights'); D = k.v('slots.depths'); crease = lambda d: k.v('crease.middle') - k.v('crease.swing') * math.cos(2 * math.radians(d - 94)); shape = lambda z: (1 - 0.06 * ((zw - z) / zw) ** 2) if z < zw else (1 - ((z - zw) / (top - zw)) ** 3.2) ** 0.6
    dark = k.v('stripes')
    def shade(d, z, r):
        d = d % 360
        if r < 0.5: return CAP
        if any((d - a) % 360 < (b - a) % 360 for a, b in dark) and (z > 21): return C_
        return (A, A, B)[int(d / 15 + (3 if z > crease(d) else 0)) * 7 % 3]
    def ring(n, rows):
        out = []
        for i in range(n):
            d = 360 * i / n; a = math.radians(d + deg); R = r_at(a); f = slot(d); P = lambda z, q=0.0: (cx + math.cos(a) * (R * shape(z) - q), cy + math.sin(a) * (R * shape(z) - q), z); L = []
            for j, ((z1, z2), dp) in enumerate(zip(S, D)):
                w = max(f, 0.45) if j == 0 else f; q = dp * w if f > 0 else 0.7 if j == 0 else 0.0; zm = (z1 + z2) / 2; a1, a2 = (z0, z1 + (z2 - z1) * (0.6 + 0.4 * w)) if j == 0 else (zm - (zm - z1) * w, zm + (z2 - zm) * w)
                if j == 0: L += [P(a1, q), P(a2, q), P(a2)]
                else: L += [P(a1), P(a1, q), P(a2, q), P(a2)]
                if j == 2: L.append(P(zw))
            zc = crease(d); L += [P(zc), P(zc + 0.01, -0.35)]
            for h in rows: z = zc + (top - zc) * h; L.append(P(z, -0.35 * (1 - h)) if h < 1 else (cx, cy, top))
            out.append(L)
        return out
    for q, n, rows in ((m, 72, (0.2, 0.42, 0.62, 0.78, 0.9, 0.97, 1.0)), (far, 17, (0.45, 0.82, 1.0))):
        L = ring(n, rows); N = len(L[0]); glass_at = {0: 0, 4: 1, 8: 2, 13: 3} if q is m else {}
        for i in range(n):
            j = (i + 1) % n; d = 360 * (i + 0.5) / n
            for r in range(N - 1):
                f = [L[i][r], L[j][r], L[j][r + 1], L[i][r + 1]]; f = [p for t, p in enumerate(f) if math.dist(p, f[t - 1]) > 0.02]
                if len(f) < 3: continue
                z = sum(p[2] for p in f) / len(f); flat = abs(L[i][r][2] - L[i][r + 1][2]) < 0.05
                if r in (0, 4, 8): c, mat = G, GLASS if q is m and r else None
                elif r == 13: c, mat = LV, None
                else: c, mat = (FL if flat and r < 16 else shade(d, z, math.dist(f[0][:2], (cx, cy)) / 95 if r > N - 5 and q is m else 1)), None
                if mat:
                    with q.using(mat): q.face(c, f)
                else: q.face(c, f)
    # leaning columns in front of the glass, thin ones in the slot above; upright bars of the louvres
    for i in range(k.v('columns')):
        d = 360 * i / k.v('columns'); a = math.radians(d + deg); R = r_at(a); f = slot(d)
        if f < 0.6: continue
        P = lambda q, z: (cx + math.cos(a) * (R * shape(z) - q), cy + math.sin(a) * (R * shape(z) - q), z); strut(m, P(2.6, z0), P(1.0, S[0][1]), 0.75, CO, 6, 0.6); strut(m, P(1.6, S[1][0]), P(1.0, S[1][1]), 0.35, CO, 4); strut(m, P(1.4, S[2][0]), P(0.9, S[2][1]), 0.35, CO, 4)
    with m.fine():
        for i in range(180):
            d = 2.0 * i; f = slot(d)
            if f > 0.15: a = math.radians(d + deg); b = math.radians(d + 0.45 + deg); z1, z2 = S[3]; zm = (z1 + z2) / 2; za, zb = zm - (zm - z1) * f, zm + (z2 - zm) * f; P = lambda a, z: (cx + math.cos(a) * (r_at(a) * shape(z) - 0.12), cy + math.sin(a) * (r_at(a) * shape(z) - 0.12), z); m.quad(A, P(a, za), P(b, za), P(b, zb), P(a, zb))
    d = math.radians(k.v('gate_bearing') + deg); w = 0.075; z = S[0][1] + 0.5; p, q = ((cx + math.cos(t) * (r_at(t) * shape(z) + 0.05), cy + math.sin(t) * (r_at(t) * shape(z) + 0.05)) for t in (d - w, d + w)); f = Frame(p, q); k.text('TAIPEI DOME', f, f.L / 2, z, 1.5, '#e2e2df', 0.35, -0.25)
