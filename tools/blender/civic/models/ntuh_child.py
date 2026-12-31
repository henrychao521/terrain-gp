"""臺大兒童醫院: a tower of 22 storeys. Its top is a pale green wall with windows in pairs, under it runs a yellow cornice over a storey of round glass bays, and
below that the corner is dark blue-grey glass; lower blocks step down to the south, all on a curved pink podium. The masses follow the city's 3D blocks, straightened."""
import math
from ..core import Frame, arch, block, wall
from ..parts_service import masses, thin

def build(k, rec, o):
    GN, WN, YE, CW, CL, CB, OR, PK, PD, RE, RO, SI = (k.v('colours.' + c) for c in ('green', 'window', 'yellow', 'curtain', 'curtain_light', 'cream', 'band', 'pink', 'pink_dark', 'red', 'roof', 'silver')); m, far = k.near, k.far; H = lambda n: k.v('heights.' + n); z0 = k.foot
    N = Frame(*k.v('lines.north')); R = lambda u0, u1, v0, v1: [N.at(u, v)[:2] for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]  # u: from the east end of the north front to the west, v: outwards
    zc, zb, fh = H('cornice'), H('bays'), k.v('storey'); BL = {n: k.v('blocks.' + n) for n in ('main', 'middle', 'low', 'side', 'plant')}
    M = [(list(o), H('podium'), 0)] + [(R(*BL[n]), H(n), 0) for n in ('main', 'middle', 'low', 'side')] + [(R(*BL['plant']), H('plant'), 50)]; names = ['podium', 'main', 'middle', 'low', 'side', 'plant']
    uw, vs = k.v('glass_to.along'), k.v('glass_to.deep')

    def pairs(g, f, a, b, rows, red=False, c=WN):
        """square windows in pairs, about 6 m from pair to pair"""
        L = b - a; n = max(1, round(L / 6.4)); w = L / n
        for z in rows:
            for i in range(n):
                c_ = a + w * (i + 0.5)
                if g is far: wall(far, f, c_ - 1.7, c_ + 1.7, z + 1.1, z + 2.8, '#6a7a76', 0.1); continue
                for s in (-0.95, 0.95): wall(m, f, c_ + s - 0.72, c_ + s + 0.72, z + 1.05, z + 2.75, c, 0.06); wall(m, f, c_ + s - 0.72, c_ + s + 0.72, z + 1.85, z + 1.95, GN, 0.1) if s < 0 and i % 2 else None
    def ribbons(g, f, a, b, rows, c, band_=None, seg=0):
        for i, z in enumerate(rows):
            if g is far and i % 2: continue
            if band_: wall(g, f, a, b, z - 0.55, z + (0.45 if g is m else 0.8), band_, 0.05)
            wall(g, f, a + 0.6, b - 0.6, z + 1.0, z + (2.4 if g is m else 3.0), c, 0.07)
            if seg and g is m:
                for j in range(1, int((b - a) / seg)): u = a + seg * j; wall(m, f, u - 0.07, u + 0.07, z + 1.0, z + 2.4, band_ or GN, 0.1)
    def curtain(g, f, a, b, lo, hi):
        wall(g, f, a, b, lo, hi, CW, 0.12); n = round((hi - lo) / fh); h = (hi - lo) / n
        for i in range(n):
            z = lo + h * i
            if g is far: i % 2 or wall(far, f, a, b, z + 1.2, z + 2.6, CL, 0.2); continue
            wall(m, f, a, b, z + 1.15, z + 1.3, '#8c9aa0', 0.18); wall(m, f, a, b, z + 2.75, z + 2.85, '#8c9aa0', 0.18)
            for j in range(int((b - a) / 5.5)): u = a + 5.5 * j + 5.5 * (k.pick(8, f'{i}{j}{int(f.L)}') / 16); wall(m, f, u + 0.3, min(u + 3.1, b - 0.1), z + 1.35, z + 2.7, CL, 0.16)
        for j in range(1, int((b - a) / 2.7)): u = a + 2.7 * j; g is m and wall(m, f, u - 0.05, u + 0.05, lo, hi, '#5c6e77', 0.19)
    def bays(f, a, b):
        """the storey of round glass bays behind white columns"""
        n = max(1, round((b - a) / 8.0)); w = (b - a) / n
        for g in (m, far): wall(g, f, a, b, zb, zc, '#59707c', -1.4 if g is m else 0.05)
        m.quad('#7f8a8c', f.at(a, 0, zb), f.at(b, 0, zb), f.at(b, -1.4, zb), f.at(a, -1.4, zb))
        for i in range(n):
            c = a + w * (i + 0.5); r = w / 2 - 0.7; P = [(c + r * math.sin(t), -1.35 + 1.25 * math.cos(t)) for t in (math.radians(q) for q in (-90, -55, -20, 20, 55, 90))]
            for (p, q), (s, t) in zip(P, P[1:]): m.quad('#7e95a3', f.at(p, q, zb + 0.05), f.at(s, t, zb + 0.05), f.at(s, t, zc - 0.5), f.at(p, q, zc - 0.5)); m.quad('#4b5d68', f.at(p, q + 0.05, zb + 1.7), f.at(s, t + 0.05, zb + 1.7), f.at(s, t + 0.05, zb + 1.85), f.at(p, q + 0.05, zb + 1.85))
        for i in range(n + 1): x, y, _ = f.at(min(max(a + w * i, a + 0.45), b - 0.45), -0.5); m.cyl('#d9dcda', x, y, zb, 0.42, zc - zb, 8, cap=False)

    for g in (m, far):
        for i, f, a, b, t in masses(M):
            nm = names[i]; a = z0 if a <= 0 else a; L = f.L; north, east = f.n[1] > 0.8, f.n[0] > 0.8; rows = [zc + 0.7 + fh * j for j in range(-20, 6)]; mid = lambda: [z for z in rows if a + 0.3 < z and z + 3.4 < b]
            if nm == 'podium':
                wall(g, f, 0, L, a, b, PK); z = b - 1.3
                if g is m or L > 3: wall(g, f, 0, L, z, b - 0.3, PD, 0.05); [wall(g, f, 0, L, q, q + (1.7 if g is m else 2.2), '#5c6a70', 0.06) for q in ((5.2, 9.3) if g is m else (9.3,))]; wall(g, f, 0, L, 0.6, 3.6, '#48494a', 0.06)
            elif nm == 'main' and (north or east):  # seen from outside: north, left is the east end; east, left is the south end
                s, e = (0.0, min(L, uw - BL['main'][0])) if north else (max(0.0, L + vs - BL['main'][3]) if a < zb else 0.0, L)
                if north and f.uv(*N.at(BL['main'][0], 0)[:2])[0] < -1: s = e = 0.0  # the piece above the side block
                low = max(a, H('podium') - 0.3 if a > 1 else a); lo = max(low, 0.0)
                for u0, u1, za, zz in ((0, L, max(a, zc), b), (0, s, a, min(b, zc)), (e, L, a, min(b, zc))):
                    if u1 - u0 > 0.3 and zz - za > 0.3: wall(g, f, u0, u1, za, zz, GN); q = [z for z in rows if za + 0.3 < z and z + 3.3 < zz]; u1 - u0 > 4 and pairs(g, f, u0 + 0.4, u1 - 0.4, q if g is m or north else q[::2])
                if e - s > 1:
                    if a < zb: wall(g, f, s, e, a, zb, CW); curtain(g, f, s, e, max(a, 0.2), zb)
                    bays(f, s, e) if g is m else wall(far, f, s, e, zb, zc, '#59707c')
                    block(g, f, s - (0.7 if not north else 0), e + (0.7 if north else 0), zc - 0.35, zc + 0.35, YE, 0.9, faces='flr+-')
                    if east: [block(g, f, s + q, s + q + 0.45, a, zc - 0.35, YE, 0.7, faces='flr') for q in ((-0.6, 0.35) if g is m else (-0.3,))]; block(g, f, L - 6.2, L - 5.6, a, 34, YE, 0.6, faces='flr'); block(g, f, s, L - 5.6, 33.6, 34.4, RE, 0.8, faces='f+-')
            elif nm == 'side': wall(g, f, 0, L, a, b, CB); L > 4 and ribbons(g, f, 0, L, mid(), '#56676c', OR, 3.2)
            elif nm in ('main', 'middle', 'low'):
                wall(g, f, 0, L, a, b, GN)
                if L > 5:
                    if nm == 'middle' and (east or f.n[1] < -0.8): ribbons(g, f, 0, L, mid(), WN, OR, 3.4)
                    else: pairs(g, f, 0.3, L - 0.3, mid() if g is m else mid()[::2])
                if nm == 'low' and east and g is m: [block(m, f, 0.4, 2.6, z, z + 0.9, RE, 0.9, faces='flr+-') for z in mid()[::3]]
            else: wall(g, f, 0, L, a, b, '#a9aca6')
        for (r, h, _), nm in zip(M, names): g.polygon(RO, thin(r, 0.3 if g is m else 1.5), h - (0.0 if nm == 'podium' or g is far else 0.8))
    for (r, h, _), nm in zip(M, names):  # the inside of the parapets
        if nm != 'podium': q = [tuple(p) for p in r]; q = q if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])) > 0 else q[::-1]; [m.quad(GN, (*s, h - 0.8), (*p, h - 0.8), (*p, h), (*s, h)) for p, s in zip(q, q[1:] + q[:1])]
    # ---------- on the roof: a round glass drum, rows of silver tanks
    x, y, _ = N.at(*k.v('drum.at_uv')); r = k.v('drum.radius')
    for g, q in ((m, 20), (far, 10)): g.cyl('#7d9bab', x, y, H('main') - 0.8, r, H('drum') - H('main') + 0.8, q, cap=False); g.cyl('#c9d0d0', x, y, H('drum'), r + 0.35, 0.4, q)
    with m.fine():
        for i in range(20): a = 2 * math.pi * i / 20; m.box('#d2d8d8', x + r * math.cos(a), y + r * math.sin(a), H('main') - 0.8, 0.16, 0.16, H('drum') - H('main') + 0.8, a, faces='nesw')
    for u0 in (8.0, 45.5):
        for i in range(4): x, y, _ = N.at(u0 + 2.3 * i, -4.6); m.cyl(SI, x, y, H('main') - 0.8, 1.0, 3.4, 8)
        p = N.sub(u0 - 1.3, u0 + 8.2, -4.6); block(far, p, 0, p.L, H('main') - 0.8, H('main') + 2.5, SI, 1.0, -1.0, faces='flrb+')
