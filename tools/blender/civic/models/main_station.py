"""臺北車站: a square block of pink granite under one great tiled roof. The four sides are alike. OpenStreetMap has the edge of the roof; the walls stand "overhang" inside it."""
from ..core import Frame, block, ccw, grow, wall
from ..parts_span import loft
from ..parts_temple import upturned_roof

def build(k, rec, o):
    m, far = k.near, k.far; W, D, T, L, RT, PA, CA = (k.v('colours.' + c) for c in ('wall', 'dark', 'bars', 'light', 'tile', 'parapet', 'canopy')); eave, top = k.v('eave'), k.v('top'); z0 = k.foot
    E = o.parts['w23641610#rect']; ov = k.v('overhang'); body = list(o); b1, b2 = k.v('bands.out1'), k.v('bands.out2'); z1, w1, w1t, z2, w2, w2t, zs = (k.v('bands.' + q) for q in ('foot', 'window1', 'window1_top', 'foot2', 'window2', 'window2_top', 'soffit'))
    long_ = max(range(4), key=lambda i: (round(k.edge(i, E).L), k.edge(i, E).n[1] < 0)); ch = k.v('corner'); bay = k.v('bay'); foot = k.v('window_foot')
    for i in range(4):
        f = k.edge(i); n = round(f.L / bay); w = f.L / n; g = w * 0.47; q = far
        # the lower half: granite piers, tall dark windows with a square lattice
        wall(m, f, 0, f.L, z0, foot, W)
        for j in range(n + 1):
            a, b = max(0, w * j - (w - g) / 2), min(f.L, w * j + (w - g) / 2); wall(m, f, a, b, foot, z1, W)
            if j: m.quad(W, f.at(a, -0.55, foot), f.at(a, 0, foot), f.at(a, 0, z1), f.at(a, -0.55, z1))
            if j < n: m.quad(W, f.at(b, 0, foot), f.at(b, -0.55, foot), f.at(b, -0.55, z1), f.at(b, 0, z1)); [wall(m, f, b + g * t - 0.05, b + g * t + 0.05, foot, z1, T, -0.44) for t in ((0.25, 0.5, 0.75) if i in (long_, (long_ + 1) % 4, (long_ + 3) % 4) else (0.5,))]
        wall(m, f, 0, f.L, foot, z1, D, -0.55); m.quad(W, f.at(0, 0, foot), f.at(f.L, 0, foot), f.at(f.L, -0.55, foot), f.at(0, -0.55, foot))
        with m.fine():
            for j in range(1, 20): z = foot + (z1 - foot) * j / 20; wall(m, f, 0, f.L, z - 0.045, z + 0.045, T, -0.45)
        for j in range(n):  # shop windows and doors at the foot
            if j % 2: u = w * (j + 0.5); wall(m, f, u - g / 2, u + g / 2, 0.35, foot - 0.5, '#4a4644', 0.05)
        # two bands of small square windows, each stepping out over the one below, slanted underneath
        for za, wa, wb, zt, va, vb in ((z1, w1, w1t, z2, 0.0, b1), (z2, w2, w2t, zs, b1, b2)):
            a, b = ch, f.L - ch; P = f.at; e = vb
            m.quad(L, P(a, va, za), P(b, va, za), P(b, va + (vb - va) * 0.55, za + 0.35), P(a, va + (vb - va) * 0.55, za + 0.35)); m.quad(W, P(a, va + (vb - va) * 0.55, za + 0.35), P(b, va + (vb - va) * 0.55, za + 0.35), P(b, e, za + 1.15), P(a, e, za + 1.15))
            wall(m, f, a, b, za + 1.15, wa, W, e); wall(m, f, a, b, wb, zt, W, e); wall(m, f, a, b, wa, wb, D, e - 0.5); m.quad(W, P(a, e, wa), P(b, e, wa), P(b, e - 0.5, wa), P(a, e - 0.5, wa)); cols = 4 * round((b - a) / bay); cw = (b - a) / cols
            rows = 3 if za == z2 else 2
            for j in range(1, rows): z = wa + (wb - wa) * j / rows; wall(m, f, a, b, z - 0.14, z + 0.14, L, e - 0.05)
            for j in range(cols + 1): u = a + cw * j; h = 0.34 if j % 4 == 0 else 0.13; wall(m, f, max(a, u - h), min(b, u + h), wa, wb, L if j % 4 else W, e - (0.03 if j % 4 else 0.0))
            for u, s in ((a, 1), (b, -1)): r = [P(u, va - 0.6, za), P(u, va, za), P(u, e, za + 1.15), P(u, e, zt), P(u, va - 0.6, zt)]; m.face(W, r if s > 0 else r[::-1])
            wall(q, f, -e + 0.35, f.L + e - 0.35, za, zt, W, e - 0.35); wall(q, f, ch, f.L - ch, wa, wb, '#5e554f', e - 0.25); q.quad(L, f.at(-e, va - 0.4, za), f.at(f.L + e, va - 0.4, za), f.at(f.L + e, e - 0.35, za), f.at(-e, e - 0.35, za))
        # the ends of beams under the soffit
        nb = round(f.L / (bay * 2)); 
        for j in range(nb): u = f.L * (j + 0.5) / nb; block(m, f, u - 0.45, u + 0.45, zs - 1.0, zs, '#6d645f', b2 + 1.7, b2, faces='flr-')
        # corner piece between the bands of two sides: a cut-off corner with a raised panel
        f2 = k.edge(i + 1); p, r = f.at(f.L - ch, b2 * 0.55), f2.at(ch, b2 * 0.55); c = Frame(p, r); wall(m, c, 0, c.L, z1 + 0.6, zs, L); m.quad(L, f.at(f.L - ch, 0, z1 + 0.6)[:2] + (z1 + 0.6,), f.at(f.L, 0, 0)[:2] + (z1 + 0.6,), r[:2] + (z1 + 0.6,), p[:2] + (z1 + 0.6,))
        for za, zb in ((w1 - 0.4, w1t + 0.2), (w2 - 0.6, w2t + 0.4)): wall(m, c, c.L / 2 - 1.2, c.L / 2 + 1.2, za, zb, '#8f8076', 0.06); wall(m, c, c.L / 2 - 1.05, c.L / 2 + 1.05, za + 0.15, zb - 0.15, L, 0.12)
        for d, s in ((f.sub(f.L - ch, f.L), 0), (f2.sub(0, ch), 1)): wall(m, d, 0, d.L, z1, zs, W)
        # far
        wall(q, f, 0, f.L, z0, z1, W); nn = n // 2
        for j in range(nn): u = f.L * (j + 0.5) / nn; wall(q, f, u - g * 0.85, u + g * 0.85, foot, z1 - 0.2, '#4d443d', 0.05)
        # little tiled canopies over the doors
        for t in k.v('canopies'):
            u = f.L * t; cw_, cd, z = 4.6, 4.2, 4.0; P = f.at; a, b, a2, b2_ = u - cw_, u + cw_, u - cw_ + 1.1, u + cw_ - 1.1
            block(m, f, a, b, z - 0.55, z, '#dcd8cf', cd, faces='flr-'); wall(m, f, a + 1, b - 1, 0.1, 3.1, '#3a3431', 0.12)
            for v in ((P(a, cd, z), P(b, cd, z), P(b2_, cd - 1.5, z + 1.7), P(a2, cd - 1.5, z + 1.7)), (P(a, 0, z), P(a, cd, z), P(a2, cd - 1.5, z + 1.7), P(a2, 0, z + 1.7)), (P(b, cd, z), P(b, 0, z), P(b2_, 0, z + 1.7), P(b2_, cd - 1.5, z + 1.7))): m.quad(CA, *v)
            block(m, f, a2 - 0.1, b2_ + 0.1, z + 1.7, z + 2.15, '#dcd8cf', cd - 1.4); block(q, f, a, b, z - 0.5, z + 1.6, CA, cd - 0.6, faces='f+')
    # the roof: nearly flat at the eave, then a steep hollow curve up to the white parapet
    f = k.edge(long_); B = k.edge(long_ + 1).L + 2 * ov; D2 = B - 2 * ov; cut, sag, zp = k.v('roof.run') / (B / 2), k.v('roof.hollow'), k.v('roof.parapet_foot'); h = (zp - eave) / cut ** sag
    for q, nt in ((m, 9), (far, 5)):
        near = q is m; upturned_roof(q, f, 0, f.L, -D2, 0, eave, h, RT if near else k.v('colours.tile_far'), over=ov, lift=0.0, flare=0.0, sag=sag, nu=2, nt=nt, ns=2, mat='tile_orange' if near else None, cut=cut, lid='#8d8a83', ridge=PA if near else None, rw=1.3, corner=0.45, edge=L, eh=eave - zs, soffit='#c4c0b6')
        i_ = B / 2 * cut - ov; r = ccw([f.at(u, v)[:2] for u, v in ((i_, -i_), (f.L - i_, -i_), (f.L - i_, -D2 + i_), (i_, -D2 + i_))]); z = lambda r_, h_: [(*p, h_) for p in r_]
        loft(q, [z(grow(r, 0.1), zp - 0.7), z(grow(r, 0.35), top - 0.9), z(grow(r, 0.9), top - 0.7), z(grow(r, 0.9), top), z(grow(r, -0.5), top), z(grow(r, -0.5), zp - 0.2)][:6 if near else 4], PA)
        near or q.polygon('#8d8a83', r, top - 0.6)
    s = k.edge(long_); k.text('臺北車站', s, s.L / 2, w2 + 0.6, 2.3, '#3f6fae', b2 + 0.12, 0.25)
