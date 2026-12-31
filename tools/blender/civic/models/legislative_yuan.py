"""立法院: the long two-storey building of 1919 on 中山南路 with its dark tile roof, the light brown block with the big flat canopy in the middle, the later wings, and the white assembly hall behind the lawn.
The bodies are the building parts of OpenStreetMap, each pulled up to its own height; the road sees the front, the rest is plain. Left out: the emblem, guard posts, flags."""
import math
from ..core import (Frame, area, band, block, centre, grow, pierced, pip, ring_band, steps, wall, window)
from ..parts_school import fence, gate_posts, thin
from ..roofs import hip_roof, pyramid

def build(k, rec, o):
    c = {n: k.v('colours.' + n) for n in rec['colours']}; m, far = k.near, k.far; z0 = k.foot; ze, zr = k.v('eave'), k.v('ridge'); zg = k.ground
    P = {p['id']: p for p in rec['parts'] if 'h' in p}; R = {i: list(o.parts[i]) for i in P}; H = {i: k.v('heights.' + p['h']) for i, p in P.items()}
    def low(i, f):  # what stands before a wall: the height from which it shows
        x, y, _ = f.at(f.L / 2, 0.35); return max((H[j] for j in P if j != i and P[j]['kind'] not in ('canopy', 'steps', 'roof') and pip(x, y, R[j])), default=None)

    def bays(f, z):
        """the front of 1919: red brick pillars over both storeys, between them windows, a light board, the white balustrade of the old veranda, grey shutters"""
        L = f.L; n = max(1, round(L / k.v('bay'))); w = L / n; pw = 0.95; t = ze - 0.7
        wall(m, f, 0, L, z, 1.0, c['brick']); wall(m, f, 0, L, 1.0, 1.15, c['white'], 0.05); wall(m, f, 0, L, 1.15, 3.5, c['shutter'], -0.35); wall(m, f, 0, L, 3.5, 5.5, c['board'], -0.12); wall(m, f, 0, L, 5.5, 6.45, '#5d6064', -0.4); wall(m, f, 0, L, 6.45, t, c['shutter'], -0.4); wall(m, f, 0, L, t, ze, c['white'], 0.02)
        m.quad(c['white'], f.at(0, 0, 1.15), f.at(L, 0, 1.15), f.at(L, -0.35, 1.15), f.at(0, -0.35, 1.15)); m.quad(c['white'], f.at(0, -0.12, 5.5), f.at(L, -0.12, 5.5), f.at(L, -0.4, 5.5), f.at(0, -0.4, 5.5)); m.quad(c['board'], f.at(0, -0.35, 3.5), f.at(L, -0.35, 3.5), f.at(L, -0.12, 3.5), f.at(0, -0.12, 3.5)); m.quad(c['white'], f.at(0, -0.4, t), f.at(L, -0.4, t), f.at(L, 0.02, t), f.at(0, 0.02, t))
        for i in range(n):
            a, b = w * i + pw / 2, w * (i + 1) - pw / 2
            if i % 3 != 1: wall(m, f, a + 0.15, b - 0.15, 1.35, 3.3, c['glass'], -0.32); wall(m, f, a + 0.15, b - 0.15, 1.25, 1.4, c['wood'], -0.29); wall(m, f, a + 0.15, b - 0.15, 2.55, 2.67, c['wood'], -0.29); wall(m, f, (a + b) / 2 - 0.06, (a + b) / 2 + 0.06, 1.35, 3.3, c['wood'], -0.29)
            block(m, f, a, b, 6.25, 6.45, c['white'], -0.12, -0.3, faces='f+-')
            with m.fine():
                q = max(2, round((b - a) / 0.36))
                for j in range(q): u = a + (b - a) * (j + 0.5) / q; wall(m, f, u - 0.09, u + 0.09, 5.5, 6.25, c['white'], -0.16)
                for zz in (7.0, 7.6, 8.2): wall(m, f, a, b, zz, zz + 0.05, '#82878e', -0.38)
        for i in range(n + 1): u = min(max(w * i, pw / 2), L - pw / 2); block(m, f, u - pw / 2, u + pw / 2, z, t, c['brick'], 0.22, -0.4, faces='flr'); block(m, f, u - 0.12, u + 0.12, ze - 0.55, ze - 0.2, c['wood'], 0.75, 0.0, faces='flr-')
        wall(far, f, 0, L, z, ze, c['shutter'])
        if n > 1: [wall(far, f, w * i + (pw / 2 if i else 0) - pw / 2, w * i + pw / 2, z, t, c['brick'], 0.2) for i in range(0, n + 1, 3 if n > 6 else 2) if w * i + pw / 2 <= L + 0.5]
    def rows(f, z, t, wall_c, band_c, n, first=1.0, fh=3.75, ww=1.5, wh=1.9, strip=False, frame=None):  # rows of windows
        L = f.L; wall(m, f, 0, L, z, t, wall_c); wall(far, f, 0, L, z, t, wall_c)
        for j in range(n):
            a = first + fh * j
            if a < z or L < 2.2: continue
            if strip: block(m, f, 0.4, L - 0.4, a - 0.2, a, band_c, 0.3, faces='f+-'); block(m, f, 0.4, L - 0.4, a + wh, a + wh + 0.2, band_c, 0.45, faces='f+-')
            q = max(1, round(L / 3.2)); w = L / q
            for i in range(q): u = w * (i + 0.5); wall(m, f, u - ww / 2, u + ww / 2, a, a + wh, c['glass'], 0.05); wall(m, f, u - 0.05, u + 0.05, a, a + wh, frame or c['white'], 0.08); wall(m, f, u - ww / 2, u + ww / 2, a + wh * 0.66, a + wh * 0.66 + 0.08, frame or c['white'], 0.08)
            if L > 9: wall(far, f, 0.8, L - 0.8, a, a + wh, '#6d6d6e', 0.1)
    def lid(i, col, parapet=0.0, pc=None):
        r, h = R[i], H[i]; m.polygon(col, r, h - parapet); far.polygon(col, thin(r, 2.0, 4), h - parapet)
        if parapet: ring_band(m, r, h - 0.25, h, pc, 0.12, r_in=0.25)

    for i, p in P.items():
        r, h, what = R[i], H[i], p['kind']
        if what in ('canopy', 'steps', 'roof'): continue
        for a, b in zip(r, r[1:] + r[:1]):
            f = Frame(a, b); z = low(i, f); z = z0 if z is None else z
            if z >= h - 0.05 or f.L < 0.05: continue
            if what == 'front':
                if f.L > 2.5 and z == z0: bays(f, z)
                else: wall(m, f, 0, f.L, z, ze, c['brick']); wall(far, f, 0, f.L, z, ze, c['brick'])
            elif what == 'red': rows(f, z, h, c['red'], c['white'], round(h / 4), strip=f.L > 12)
            elif what == 'grey':
                rows(f, z, h, c['grey'], c['white'], 3, ww=1.1)
                if f.L > 12: [block(m, f, u - 0.12, u + 0.12, z, h - 0.8, c['grey'], 0.35, faces='flr') for u in (f.L * j / round(f.L / 3.2) for j in range(round(f.L / 3.2) + 1)) if 0.12 < u < f.L - 0.12]
            elif what == 'hall': rows(f, z, h, c['hall'], c['hall'], max(1, round(h / 4)), first=1.6, frame='#8a8f8c') if f.L > 5 else [wall(mm, f, 0, f.L, z, h, c['hall']) for mm in (m, far)]
            elif what == 'block': wall(m, f, 0, f.L, z, h, c['tile']); wall(far, f, 0, f.L, z, h, c['tile'])
            elif what == 'tower': wall(m, f, 0, f.L, z, h, c['hall']); wall(far, f, 0, f.L, z, h, c['hall'])
            else: wall(m, f, 0, f.L, z, h, c['red']); wall(far, f, 0, f.L, z, h, c['red'])
        if what in ('red', 'grey', 'plain'): lid(i, c['flat'], 0.5 if what != 'plain' else 0, c['white'] if what == 'red' else c['grey'])
        elif what == 'hall': lid(i, c['flat'] if h > 12 else c['green'], 0.6, c['hall'])
    # ---- tile roofs
    G = rec['line']
    for a, b, u0, u1, v0, v1, zt, hips in G['tile_roofs']:
        f = Frame(a, b)
        for mm in (m, far): hip_roof(mm, f, u0, u1, v0, v1, ze, k.v(zt) - ze, c['roof'], 1.0, tuple(hips), soffit='#8d8f90' if mm is m else None)
        d = (v1 - v0) / 2 + 1.0; A, B = u0 - 1.0 + (d if hips[0] else 0), u1 + 1.0 - (d if hips[1] else 0); block(m, f, A, B, k.v(zt) - 0.1, k.v(zt) + 0.28, c['ridge'], (v0 + v1) / 2 + 0.2, (v0 + v1) / 2 - 0.2, faces='f+lrb')
        with m.fine():
            for q in range(int((u1 - u0) / 1.1)):  # the rows of tiles, seen from the side
                u = u0 + 0.6 + 1.1 * q; e = min(1.0, max(0.0, (u - (u0 - 1.0)) / d if hips[0] else 1.0), max(0.0, ((u1 + 1.0) - u) / d if hips[1] else 1.0)); m.quad(c['ridge'], f.at(u - 0.07, v1 + 1.0, ze + 0.06), f.at(u + 0.07, v1 + 1.0, ze + 0.06), f.at(u + 0.07, v1 + 1.0 - d * e, ze + 0.06 + (k.v(zt) - ze) * e), f.at(u - 0.07, v1 + 1.0 - d * e, ze + 0.06 + (k.v(zt) - ze) * e))
    q = G['corner_roof']; [pyramid(mm, [tuple(p) for p in q], H['w1346013456'], 3.2, c['roof'], 0.7, soffit='#8d8f90' if mm is m else None) for mm in (m, far)]
    # ---- the block in the middle: granite boards in a light cross, a dark flaring roof edge, the canopy on two heavy posts
    f = Frame(*G['block_front']); L = f.L; x = L / 2; hb = H['w1346013450']; cr = k.v('canopy.top')
    for a, b in ((-2.15, -0.95), (-0.6, 0.6), (0.95, 2.15)): wall(m, f, x + a, x + b, 7.4, 9.6, c['granite'], 0.06); wall(m, f, x + a, x + b, 9.95, 10.9, c['granite'], 0.06)
    for a in (-0.775, 0.775): block(m, f, x + a - 0.175, x + a + 0.175, 7.3, 11.0, c['light'], 0.2, faces='flr+')
    block(m, f, x - 2.3, x + 2.3, 9.6, 9.95, c['light'], 0.15, faces='f+-lr'); wall(far, f, x - 2.15, x + 2.15, 7.4, 10.9, c['granite'], 0.1)
    r = R['w1346013450']; A, B = grow(r, 0.7), grow(r, 1.25); n = len(r)
    for mm in (m, far):
        for i in range(n): j = (i + 1) % n; mm.quad(c['edge'], (*A[i], hb), (*A[j], hb), (*B[j], hb + 0.8), (*B[i], hb + 0.8)); mm is m and m.quad('#a9a59c', (*A[j], hb), (*A[i], hb), (*r[i], hb), (*r[j], hb))
        mm.polygon(c['green'], B, hb + 0.8)
    r = R['w1346013449']; s = Frame(*G['canopy_front']); L = s.L; D = k.v('canopy.depth'); x = L / 2; Q = lambda u, v, z: s.at(u, v, z); t, e = cr - 0.55, 0.9; pz = cr - 1.35
    for mm in (m, far):
        block(mm, s, 0, L, t, cr, c['edge'], 0.0, -D, faces='flrb+', top=c['green'])
        under = [(0, 0, t), (L, 0, t), (L, -D, t), (0, -D, t)]; inner = [(e, -e, pz), (L - e, -e, pz), (L - e, -D, pz), (e, -D, pz)]
        for i in (0, 1, 3): j = (i + 1) % 4; mm.quad('#b5b8ba', Q(*inner[i]), Q(*inner[j]), Q(*under[j]), Q(*under[i])) if mm is m else None
        mm.quad('#b5b8ba', *(Q(*p) for p in inner[::-1]))
    for u in (1.6, L - 1.6):
        block(m, s, u - 0.6, u + 0.6, z0, 2.0, c['light'], -1.4, -2.6, faces='flrb'); block(m, s, u - 0.55, u + 0.55, 2.0, 4.0, c['tile'], -1.45, -2.55, faces='flrb'); far.box(c['tile'], *s.at(u, -2.0)[:2], z0, 1.1, 1.1, pz - z0, s.yaw, faces='sw')
        a = [(u - 0.55, -1.45), (u + 0.55, -1.45), (u + 0.55, -2.55), (u - 0.55, -2.55)]; b = [(u - 0.85, -1.15), (u + 0.85, -1.15), (u + 0.85, -2.85), (u - 0.85, -2.85)]
        for i in range(4): j = (i + 1) % 4; m.quad(c['light'], Q(*a[i], 4.0), Q(*a[j], 4.0), Q(*b[j], pz), Q(*b[i], pz))
        k.solid([s.at(u - 0.6, -2.6)[:2], s.at(u + 0.6, -2.6)[:2], s.at(u + 0.6, -1.4)[:2], s.at(u - 0.6, -1.4)[:2]], 4.0)
    x = f.L / 2; wall(m, f, x - 2.6, x + 2.6, 0.7, 3.7, '#3c3431', 0.05); wall(m, f, x - 1.6, x + 1.6, 3.75, 4.75, '#2e2a2c', 0.08); k.text('院法立', f, x, 3.92, 0.66, c['gold'], v=0.12)
    for a in (-2.6, -0.9, 0.8, 2.45): wall(m, f, x + a, x + a + 0.15, 0.7, 3.7, c['wood'], 0.1)
    steps(m, f, x - 3.0, x + 3.0, 4, 0.17, 0.35, '#8a4b44', 0.0, 0.68 - 0.68)
    # ---- the assembly hall: the high middle with two pierced pillars, three columns of windows, red doors, a broad stair
    f = Frame(*G['hall_front']); L = f.L; x = L / 2; h = H['w1346013433']; m.polygon(c['green'], R['w1346013433'], h - 0.7); far.polygon(c['green'], R['w1346013433'], h - 0.7); ring_band(m, R['w1346013433'], h - 0.5, h, c['hall'], 0.15, r_in=0.3)
    for u in (0.9, L - 0.9):
        block(m, f, u - 0.75, u + 0.75, z0, h - 2.6, c['hall'], 0.8, faces='flr+')
        with m.fine(): [wall(m, f, u - 0.42, u + 0.42, 4.6 + 1.05 * j, 5.3 + 1.05 * j, '#5f6f86', 0.85) for j in range(9)]
    for j, (a, b) in enumerate(((6.4, 8.9), (10.2, 12.7))):
        for i in (-1, 0, 1): window(m, f, x + 2.5 * i - 0.95, x + 2.5 * i + 0.95, a, b, c['glass'], '#a7aba6', 3, 2, 0.06)
    wall(m, f, x - 3.6, x + 3.6, 1.5, 4.2, c['wood'], 0.06); [wall(m, f, x + q - 0.1, x + q + 0.1, 1.5, 4.2, c['hall'], 0.12) for q in (-1.2, 1.2)]; k.text('場議', f, x, 4.7, 0.9, '#8a6a3a', v=0.08, gap=1.4); wall(far, f, x - 3.4, x + 3.4, 1.5, 12.7, '#8f9391', 0.12)
    steps(m, f, 0.4, L - 0.4, 8, 0.19, 0.4, '#a5a29b', 1.5, 0.0, c['hall']); block(m, f, 0.4, L - 0.4, z0, 1.52, '#a5a29b', 1.5, 0, faces='f+lr')
    a, b, u0, u1, v0, v1 = G['hall_roof']; g = Frame(a, b); z = H['w1346013430']; [hip_roof(mm, g, u0, u1, v0, v1, z - 0.6, 1.9, c['hall_roof'], 0.0, (False, False)) for mm in (m, far)]
    # ---- round the yard: brick piers with white caps, black iron rails
    for w in rec['walls']:
        L_ = [tuple(p) for p in w['line']]
        for a, b in zip(L_, L_[1:]):
            q = Frame(a, b)
            if q.L < 0.5: continue
            gz = lambda u: zg(*q.at(u)[:2])
            fence(m, q, 0, q.L, gz, c['fence_brick'], c['iron'], 'rail', 0.7, 2.0, detail=2 if w['see'] > '4' else 1, step=0.45, post=4.2); q.L > 4.5 and fence(far, q, 0, q.L, gz, c['fence_brick'], c['iron'], 'rail', 0.7, 2.0, detail=0)
            if q.L > 2: k.solid([q.at(0, -0.25)[:2], q.at(q.L, -0.25)[:2], q.at(q.L, 0)[:2], q.at(0, 0)[:2]], 2.0)
    for g_ in rec['gates']:
        x, y = g_['at']; h = math.radians(g_['az']); n_ = (math.sin(h), math.cos(h)); d = (-n_[1], n_[0]); q = Frame((x - d[0] * 10, y - d[1] * 10), (x + d[0] * 10, y + d[1] * 10)); gate_posts(m, k, q, g_['opening']['v'], c['fence_brick'], c['white'], h=2.3, s=0.75, leaf=c['iron'], g=zg(x, y))
