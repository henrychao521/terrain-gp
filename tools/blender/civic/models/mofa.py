"""外交部: white walls under a deep crown of grey concrete ribs, two end blocks one storey higher, a wide ribbed canopy at the entrance.
Plan from OpenStreetMap (taken as the edge of the crown), rhythm and heights from photos (data/civic/own/mofa.json). All four sides wear the same crown.
The mast row stands without flags; the emblem is left out."""
from ..core import Frame, band, block, wall, window
from ..parts_own import Plan, frames

def build(k, rec, o):
    P = Plan(k.v('axis')); m, far = k.near, k.far; z0 = k.foot
    W, CR, RB, SL, G, G2, GN, FL, ST = (k.v('colours.' + c) for c in ('wall', 'crown', 'rib', 'sill', 'glass', 'crown_glass', 'green_edge', 'flat_roof', 'stone'))
    p, inset, hm, he = k.v('pitch'), k.v('crown.overhang'), k.v('eave'), k.v('top'); bot, sil, cor, fas = (k.v('crown.' + q) for q in ('rib_foot', 'sill', 'corbel', 'fascia')); ww, wh, ft = k.v('window.width'), k.v('window.height'), k.v('window.floor'); w1 = k.v('window.top_below_crown')

    def facade(fr, top, ends=(1, 1), groups=True, close=False):
        """fr: the wall itself, inset from the crown's edge; top: top of the crown; ends: 1 where the crown runs on round an outer corner; close: the front, with all small faces"""
        L = fr.L; n = max(2, 2 * round((L - 0.4) / p / 2)); d = (L - 0.4) / n; mid = L / 2; zc = top - fas; at = fr.at; a, b = -inset * ends[0], L + inset * ends[1]
        wall(m, fr, 0, L, z0, top - sil, W); wall(m, fr, 0, L, top - bot - 0.55, top - bot - 0.4, '#a9aaa8', 0.06); wall(far, fr, 0, L, z0, top - sil, W); wall(far, fr, 0, L, top - sil, zc, '#4c4f50'); wall(m, fr, 0, L, top - sil, zc, G2, -0.05)
        block(m, fr, 0, L, top - sil - 0.12, top - sil, SL, 0.14, faces='f+')
        for q in (m, far): q.quad(CR, at(a, inset, zc + 0.12), at(b, inset, zc + 0.12), at(b, inset, top), at(a, inset, top)); q.quad(CR, at(0, inset * 0.35, zc - 0.1), at(L, inset * 0.35, zc - 0.1), at(b, inset, zc + 0.12), at(a, inset, zc + 0.12)); q.quad(CR, at(0, -0.1, zc - 0.1), at(L, -0.1, zc - 0.1), at(L, inset * 0.35, zc - 0.1), at(0, inset * 0.35, zc - 0.1))
        block(m, fr, a + 0.15, b - 0.15, top, top + 0.1, GN, inset - 0.12, inset - 0.3, faces='fb+'); hw = 0.15
        for i in range(n + 1):  # a rib: a thin post on the wall, widening into a bracket under the crown
            u = 0.2 + d * i; x, y, t = 0.3, inset * 0.86, top - cor; zb = top - bot
            m.quad(RB, at(u - hw, x, zb), at(u + hw, x, zb), at(u + hw, x, t), at(u - hw, x, t)); m.quad(RB, at(u - hw, 0, zb), at(u - hw, x, zb), at(u - hw, x, zc), at(u - hw, 0, zc)); m.quad(RB, at(u + hw, x, zb), at(u + hw, 0, zb), at(u + hw, 0, zc), at(u + hw, x, zc)); close and m.quad(RB, at(u - hw, 0, zb), at(u + hw, 0, zb), at(u + hw, x, zb), at(u - hw, x, zb))
            m.quad(CR, at(u - hw, x, t), at(u + hw, x, t), at(u + hw, y, t + 0.3), at(u - hw, y, t + 0.3)); m.quad(RB, at(u - hw, y, t + 0.3), at(u + hw, y, t + 0.3), at(u + hw, y, zc + 0.1), at(u - hw, y, zc + 0.1))
            if not close: continue
            with m.fine(): m.quad(CR, at(u - hw, x, t), at(u - hw, y, t + 0.3), at(u - hw, y, zc + 0.1), at(u - hw, x, zc + 0.1)); m.quad(CR, at(u + hw, y, t + 0.3), at(u + hw, x, t), at(u + hw, x, zc + 0.1), at(u + hw, y, zc + 0.1))
        for i in range(0, n + 1, 5 if close else 10): u = 0.2 + d * i; wall(far, fr, u - 0.4, u + 0.4, top - bot, zc, RB, 0.1)
        if not groups: return
        g = [(0, 5)] + [(s * 5 * j, 3) for j in range(1, 9) for s in (-1, 1) if (5 * j + 1.8) * d < L / 2]; z = top - w1
        while z - wh > 0.4:
            for c, nw in g:
                for i in range(nw):
                    u = mid + (c + i - (nw - 1) / 2) * d; window(m, fr, u - ww / 2, u + ww / 2, z - wh, z, G, '#6d6f6f' if close else None, 1, 2, 0.05); block(m, fr, u - ww / 2 - 0.1, u + ww / 2 + 0.1, z - wh - 0.24, z - wh, SL, 0.16, faces='f+' if close else 'f')
                if close and len(g) < 6: wall(far, fr, mid + (c - nw / 2) * d, mid + (c + nw / 2) * d, z - wh, z, '#8b8f91', 0.06)
            if not close or len(g) > 5: e = 5 * (len(g) // 2) + (1.5 if len(g) > 1 else 2.5); wall(far, fr, mid - e * d, mid + e * d, z - wh, z, '#a9adad', 0.06)  # from afar a window row is one strip
            z -= ft
    # ---------- three bodies: two ends and the middle between them
    q = [P.lo(a) for a in o]; us = sorted(a[0] for a in q); U, Ui = us[-1], k.v('inner_edge'); I = inset; vf, vb = min(a[1] for a in q), max(a[1] for a in q); mf, mb = k.v('middle.front'), k.v('middle.back'); n0, n1 = k.v('notch.front'), k.v('notch.back'); Un = k.v('notch.u')
    for s in (-1, 1):
        S = lambda a, b: tuple(sorted((s * a, s * b))); out, inn = (P.right, P.left) if s > 0 else (P.left, P.right); a, b = S(Ui + I, U - I)
        facade(P.front(a, b, vf + I), he, close=True); facade(P.back(a, b, vb - I), he); facade(out(s * (U - I), vf + I, n0 - I), he); facade(out(s * (U - I), n1 + I, vb - I), he); facade(out(s * (Un - I), n0 - I, n1 + I), he, (0, 0))
        facade(P.back(*S(Un - I, U - I), n0 - I), he, (1, 0) if s > 0 else (0, 1), False); facade(P.front(*S(Un - I, U - I), n1 + I), he, (0, 1) if s > 0 else (1, 0), False)
        facade(inn(s * (Ui + I), vf + I, mf + I), he, (1, 0) if s < 0 else (0, 1), False); facade(inn(s * (Ui + I), mb - I, vb - I), he, (0, 1) if s < 0 else (1, 0), False)
        g = inn(s * (Ui + I), mf + I, mb - I); [wall(q_, g, 0, g.L, hm - 0.4, he - 0.5, W) for q_ in (m, far)]
        e = inn(s * Ui, mf - 0.2, mb + 0.2); [block(q_, e, 0, e.L, he - fas, he, CR, 0, -I, faces='f-') for q_ in (m, far)]
        lid = P.ring([(s * u, v) for u, v in ((Ui, vf), (U, vf), (U, n0), (Un, n0), (Un, n1), (U, n1), (U, vb), (Ui, vb))]); [q_.polygon(FL, lid, he - 0.02) for q_ in (m, far)]
    for q_ in (m, far): q_.polygon(FL, P.rect(-Ui - I, Ui + I, mf, mb), hm - 0.02)
    facade(P.front(-Ui - I, Ui + I, mf + I), hm, (0, 0), close=True); facade(P.back(-Ui - I, Ui + I, mb - I), hm, (0, 0))
    # the pale screen on the middle roof and the mast
    a, b, v0, v1, zs = (k.v('screen.' + t) for t in ('left', 'right', 'front', 'back', 'top'))
    for f in frames(P.rect(a, b, v0, v1)):
        n = round(f.L / 0.75); block(m, f, 0, f.L, zs - 0.18, zs, SL, 0.08, -0.08, faces='fb+-'); wall(m, f, 0, f.L, hm, hm + 0.2, SL)
        with m.fine(): [block(m, f, f.L * i / n - 0.09, f.L * i / n + 0.09, hm + 0.2, zs - 0.18, '#d3d8cc', 0.05, -0.05, faces='flr') for i in range(n + 1)]
        wall(far, f, 0, f.L, hm, zs, '#b9beb3')
    x, y = P.at(0, mf + 3); m.cyl('#c4c5c2', x, y, hm - 0.1, 0.09, k.v('flagpole') - hm, 6, 0.05)

    # ---------- the canopy: the same ribs, long brackets that lean outwards, on six square posts
    cw, cf, ct = k.v('canopy.half_width'), k.v('canopy.front'), k.v('canopy.top'); cb = mf + I; zf = ct - 0.85; zl = ct - 2.6; dk = CR
    R = P.rect(-cw, cw, cf, cb); r_in = P.rect(-cw + 1.9, cw - 1.9, cf + 1.9, cb)
    for i, f in enumerate(frames(R)):
        if i == 2: continue
        for q_ in (m, far): wall(q_, f, 0, f.L, zf, ct, dk)
        g = frames(r_in)[i]; wall(m, g, 0, g.L, zl, zf, dk); n = round(g.L / 0.95) if i != 0 else round(f.L / 0.95)
        L = f.L; lo, hi = (0.3, L - 0.3) if i == 0 else (0.3, L - 0.2)
        for j in range(n + 1):  # brackets: deep at the wall of the coffer, shallow at the edge
            u = lo + (hi - lo) * j / n; e = 1.9 if i == 0 and 1.9 < u < L - 1.9 or i == 1 and u > 1.9 or i == 3 and u < L - 1.9 else max(0.25, min(u, L - u) if i == 0 else u if i == 1 else L - u); A = f.at
            for t in (-0.13, 0.13): c = [A(u + t, -e, zl + 0.1), A(u + t, -e * 0.55, zl + 0.45), A(u + t, -0.05, zf - 0.1), A(u + t, -0.05, zf + 0.05), A(u + t, -e, zf + 0.05)]; m.face(RB if t < 0 else dk, c if t < 0 else c[::-1])
            m.quad(RB, A(u - 0.13, -e, zl + 0.1), A(u + 0.13, -e, zl + 0.1), A(u + 0.13, -e * 0.55, zl + 0.45), A(u - 0.13, -e * 0.55, zl + 0.45)); m.quad(RB, A(u - 0.13, -e * 0.55, zl + 0.45), A(u + 0.13, -e * 0.55, zl + 0.45), A(u + 0.13, -0.05, zf - 0.1), A(u - 0.13, -0.05, zf - 0.1))
    for q_ in (m, far): q_.polygon('#8a8a86', R, ct)
    m.polygon('#5b5b5a', R, zf, up=False); m.polygon('#66655f', r_in, zl, up=False); [far.quad(dk, (*a, zl), (*b, zl), (*d, zf), (*c, zf)) for a, b, c, d in ((r_in[0], r_in[1], R[0], R[1]), (r_in[1], r_in[2], R[1], R[2]), (r_in[3], r_in[0], R[3], R[0]))]
    for u in (-6.6, -2.95, 2.95, 6.6):
        for v in (cf + 2.4, cb - 2.6): x, y = P.at(u, v); m.box(RB, x, y, z0, 0.7, 0.7, zl - z0, P.yaw, faces='nesw'); v < cf + 3 and far.box(RB, x, y, z0, 0.7, 0.7, zl - z0, P.yaw, faces='nesw')
    g = P.front(-6.2, 6.2, cb - 0.12); dk = '#2c2d2d'; wall(m, g, 0, g.L, z0, zl, '#8b8b86')
    for u, w in ((3.9 - 2.5, 1.1), (6.2, 1.9), (12.4 - 1.4, 1.1)): wall(m, g, u - w, u + w, 0.1, 3.5, dk, 0.08); wall(m, g, u - w, u + w, 2.55, 2.68, '#8d8b80', 0.13); [wall(m, g, u + t * w - 0.05, u + t * w + 0.05, 0.1, 3.5, '#8d8b80', 0.13) for t in (-1, -0.33, 0.33, 1)]
    wall(far, g, 0, g.L, z0, zl, '#55554f'); m.prism(ST, P.rect(-7.6, 7.6, cf + 1.6, cb), z0, 0.12, top=ST)
    for i in range(k.v('masts')): x, y = P.at((i - (k.v('masts') - 1) / 2) * 1.55, cf - 3.0); g_ = k.ground(x, y); m.cyl('#c9cac8', x, y, g_, 0.075, 9.0, 6, 0.05, cap=False); m.box('#d8d8d6', x, y, g_ + 9.0, 0.22, 0.22, 0.2, faces='nesw+')
