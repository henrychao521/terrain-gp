"""臺北清真大寺: two square towers with a band of red diamonds, a wide arch of white lattice between them, a porch in front, low arcades at the sides, the copper
coloured domes and the thin minaret behind. Heights come from a photograph fitted to the plan (see the data file)."""
import math
from ..core import Frame, arch_pane, arch_ring, arch_wall, band, block, grow, ring_band, steps, wall
from ..parts_service import masses
from ..roofs import dome

def build(k, rec, o):
    ST, SH, CO, LA, HO, BD, RD, TA, GO, DK, GR, RO = (k.v('colours.' + c) for c in ('stone', 'joint', 'dome', 'lattice', 'hole', 'band', 'diamond', 'tan', 'gold', 'dark', 'floor', 'roof')); m, far = k.near, k.far; H = lambda n: k.v('heights.' + n); z0 = k.foot
    hall, north, south, porch, ts, tn = (o.parts[p['id']] for p in rec['parts'])

    def dia(g, f, u, z, w, h, c, v): g.quad(c, f.at(u - w, v, z), f.at(u, v, z - h), f.at(u + w, v, z), f.at(u, v, z + h))
    def lace(f, u0, u1, a, b, v, nu, nz, inside=lambda u, z: True):
        """the dark holes of a white pierced panel: small diamonds"""
        with m.fine():
            du, dz = (u1 - u0) / nu, (b - a) / nz
            for i in range(nu):
                for j in range(nz):
                    u, z = u0 + du * (i + 0.5), a + dz * (j + 0.5)
                    if inside(u, z): dia(m, f, u, z, du * 0.27, dz * 0.27, HO, v)
    def big_band(f, z, h):
        n = max(3, round(f.L / 1.05)); w = f.L / n
        for i in range(n):
            u = w * (i + 0.5); dia(m, f, u, z + h / 2, w * 0.42, h * 0.42, RD, 0.05); dia(m, f, u, z + h / 2, w * 0.2, h * 0.2, BD, 0.07); f.n[0] > -0.8 and dia(far, f, u, z + h / 2, w * 0.42, h * 0.42, RD, 0.08)
            with m.fine(): i and [dia(m, f, w * i, z + h * s, w * 0.1, h * 0.12, TA, 0.05) for s in (0.25, 0.5, 0.75)]
    def small_band(f, u0, u1, z):
        """the narrow border under every roof edge: cream with a row of small red diamonds"""
        wall(m, f, u0, u1, z - 0.62, z - 0.2, BD, 0.07); n = max(1, round((u1 - u0) / 0.62)); w = (u1 - u0) / n
        for i in range(n): dia(m, f, u0 + w * (i + 0.5), z - 0.41, 0.2, 0.15, RD, 0.12)
    def finial(x, y, z, h):
        s = h / 2.0; m.lathe('#8d7a6c', x, y, [(0.05 * s, z), (0.16 * s, z + 0.12 * s), (0.05 * s, z + 0.3 * s), (0.24 * s, z + 0.55 * s), (0.04 * s, z + 0.8 * s), (0.13 * s, z + 0.98 * s), (0.03 * s, z + 1.15 * s), (0.02 * s, z + 1.6 * s)], 6)
        with m.fine():  # the crescent, open to the top right as on the photograph
            c = z + h - 0.2 * s; q = Frame((x, y), (x - 0.1, y + 1)); A = [math.radians(a) for a in range(130, 341, 35)]; pt = lambda a, r, e: q.at((r * math.cos(a) + e) * s, 0, c + (r * math.sin(a) + e) * s)
            for a, b in zip(A, A[1:]): e = 0.06; m.quad('#8d7a6c', pt(a, 0.2, 0), pt(b, 0.2, 0), pt(b, 0.17, e), pt(a, 0.17, e))

    # ---------- the masses: hall, wings; the towers stand in front of the hall
    zh, zw = H('hall'), H('wing'); zb0, zb1, zt = H('band_low'), H('band_top'), H('tower'); zp = H('porch'); fl = H('floor')
    core = [(4880.21, 2566.73), (4905.80, 2569.26), (4904.03, 2585.27), (4878.61, 2582.75)]  # the hall without the feet of the towers, which the map counts to it
    F = Frame((4910.70, 2568.69), (4908.86, 2586.80))
    M = [(core, zh, 0), (north, zw, 0), (south, zw, 0)]
    front = lambda f: f.n[0] > 0.8
    for g in (m, far):
        for i, f, a, b, t in masses(M):
            a = z0 if a <= 0 else a; mid = f.at(f.L / 2)
            if i == 0 and front(f): continue  # the front of the hall is made below
            if i and front(f) and f.L > 4 and a < 1:  # the arcades of the wings towards the street
                n = 3 if f.L > 7 else 2; w = f.L / n
                if g is far: wall(far, f, 0, f.L, a, b, ST); [wall(far, f, w * j + 0.55, w * (j + 1) - 0.55, 0.3, 3.0, DK, 0.08) for j in range(n)]
                else:
                    for j in range(n): arch_wall(m, f, w * j, w * (j + 1), a, b, w * j + 0.55, w * (j + 1) - 0.55, 2.35, (w - 1.1) / 2, ST, deep=0.55, seg=8); arch_ring(m, f, w * j + 0.55, w * (j + 1) - 0.55, 2.35, (w - 1.1) / 2, SH, w=0.22, v=0.05, seg=8)
                    wall(m, f, 0, f.L, a, 4.2, DK, -1.9); wall(m, f, 0.3, f.L - 0.3, 0.2, 3.2, '#7d7667', -1.85); m.quad(GR, f.at(0, 0, 0.2), f.at(f.L, 0, 0.2), f.at(f.L, -1.9, 0.2), f.at(0, -1.9, 0.2)); m.quad(ST, f.at(0, -1.9, 4.2), f.at(f.L, -1.9, 4.2), f.at(f.L, 0, 4.2), f.at(0, 0, 4.2))
            else: wall(g, f, 0, f.L, a, b, ST)
            if g is m and f.L > 0.8 and b > a + 0.7: small_band(f, 0, f.L, b)
            if g is far: wall(far, f, 0, f.L, b - 0.6, b - 0.2, '#c9a893', 0.08) if f.L > 8 else None
            if i == 0 and f.L > 10 and abs(f.n[1]) > 0.8:  # the side windows of the hall, over the roofs of the wings
                for j in range(5):
                    u = f.L * (j + 0.7) / 5.4
                    if g is far: j % 2 or wall(far, f, u - 0.7, u + 0.7, 7.0, 9.2, LA, 0.08); continue
                    m.face(SH, [f.at(u + a_, 0.05, z) for a_, z in ((-0.95, 6.8), (0.95, 6.8), (0.95, 8.9), (0.5, 9.4), (-0.5, 9.4), (-0.95, 8.9))]); m.face(LA, [f.at(u + a_, 0.1, z) for a_, z in ((-0.65, 7.0), (0.65, 7.0), (0.65, 8.75), (0.35, 9.1), (-0.35, 9.1), (-0.65, 8.75))]); lace(f, u - 0.6, u + 0.6, 7.05, 8.75, 0.14, 3, 4)
            if i and not front(f) and f.L > 9 and a < 1 and f.n[0] > -0.8 and abs(mid[1] - 2576) > 15:  # plain windows at the ends: not seen on any photograph
                for j in range(int(f.L / 4)): u = f.L * (j + 0.5) / int(f.L / 4); g is m and wall(m, f, u - 0.7, u + 0.7, 1.2, 3.0, '#5c5a52', 0.06)
        g.polygon(RO, core, zh - 0.3); [g.polygon(RO, q, zw - 0.25) for q in (north, south)]
        for q in ([(4902.5, 2585.05), (4904.3, 2585.2), (4904.34, 2586.45), (4902.5, 2586.3)], [(4904.4, 2568.0), (4906.05, 2568.13), (4905.95, 2569.3), (4904.4, 2569.2)]): g.prism(ST, q, z0, zw, top=RO)  # the bit between tower and wing
    # ---------- the front between the towers: the wall with the great arch
    zc = H('centre'); W = Frame(F.at(5.2, -2.8), F.at(12.95, -2.8)); c = W.L / 2; r, sp = 3.0, H('arch_spring')
    for g in (m, far): wall(g, W, 0, W.L, z0, zc, ST)
    for g in (m, far): g.polygon(RO, [W.at(0, 0)[:2], W.at(W.L, 0)[:2], core[2], core[1]], zh - 0.3)
    small_band(W, 0, W.L, zc); arch_ring(m, W, c - r, c + r, sp, r, SH, w=0.75, v=0.12, seg=16); arch_pane(m, W, c - r, c + r, zp - 0.2, sp, r, LA, v=0.06, seg=16); arch_pane(far, W, c - r, c + r, zp - 0.2, sp, r, LA, v=0.1, seg=8)
    lace(W, c - r, c + r, zp + 0.1, sp + r, 0.1, 14, 9, lambda u, z: math.hypot(u - c, max(0, z - sp)) < r - 0.2)
    with m.fine(): arch_ring(m, W, c - r, c + r, sp, r, '#a39d86', w=0.08, v=0.16, seg=16); arch_ring(m, W, c - r - 0.65, c + r + 0.65, sp, r + 0.65, '#a39d86', w=0.08, v=0.16, seg=16)
    # ---------- the two towers
    for t in (ts, tn):
        s = max((Frame(a, b) for a, b in zip(t, t[1:] + t[:1])), key=lambda f: f.n[0]); fr = [Frame(a, b) for a, b in zip(t, t[1:] + t[:1])]; x, y = (sum(p[i] for p in t) / 4 for i in (0, 1)); out = grow(t, 0.95)
        for g in (m, far):
            for f in fr: wall(g, f, 0, f.L, z0, zt, ST)
            g.polygon(RO, t, zt); g.prism(BD, out, zb0, zb1, top=ST, under=ST)
        ring_band(m, out, zb0 - 0.02, zb0 + 0.12, ST, out=0.06); ring_band(m, out, zb1 - 0.12, zb1 + 0.02, ST, out=0.06); ring_band(m, t, zt - 0.16, zt + 0.06, ST, out=0.16)
        for a, b in zip(out, out[1:] + out[:1]): f = Frame(a, b); big_band(f, zb0 + 0.12, zb1 - zb0 - 0.24)
        for f in fr:
            small_band(f, 0, f.L, zt); u = f.L / 2
            if f.n[0] < -0.8: continue
            m.face(SH, [f.at(u + a, 0.05, z) for a, z in ((-0.72, zb1), (0.72, zb1), (0.72, zb1 + 1.05), (0.4, zb1 + 1.5), (-0.4, zb1 + 1.5), (-0.72, zb1 + 1.05))]); m.face('#e6e6e2', [f.at(u + a, 0.09, z) for a, z in ((-0.48, zb1), (0.48, zb1), (0.48, zb1 + 0.9), (0.28, zb1 + 1.2), (-0.28, zb1 + 1.2), (-0.48, zb1 + 0.9))])
        u = s.L / 2; wall(m, s, u - 0.78, u + 0.78, 0.55, zb0, SH, 0.05); wall(m, s, u - 0.5, u + 0.5, 0.6, zb0 - 0.05, LA, 0.09); wall(far, s, u - 0.55, u + 0.55, 0.6, zb0 - 0.05, LA, 0.08); lace(s, u - 0.48, u + 0.48, 0.65, zb0 - 0.1, 0.12, 3, 24)
        with m.fine(): [wall(m, f, 0, f.L, z - 0.02, z + 0.02, SH, 0.03) for f in fr if f.n[0] > -0.8 for z in (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0)]
        for g, q in ((m, 16), (far, 6)): g is m and g.cyl(ST, x, y, zt, 1.75, 0.3, q); dome(g, x, y, zt + 0.25, 1.62, H('small_dome') - zt - 0.25, CO, seg=q, rows=6 if g is m else 2)
        finial(x, y, H('small_dome') - 0.08, H('tip') - H('small_dome'))
    # ---------- the porch: three arches in front, a wide one on either side
    pf = Frame(F.at(4.55, 4.40), F.at(13.65, 4.40)); D = 7.0; zc_ = zp - 0.75
    ps = [pf, Frame(pf.at(0, -4.45), pf.at(0, 0)), Frame(pf.at(pf.L, 0), pf.at(pf.L, -4.45))]
    for f in ps:
        n = 3 if f is pf else 1; e = 0.85 if n == 3 else 0.0; w = (f.L - 2 * e) / n
        if e: wall(m, f, 0, e, z0, zp, ST); wall(m, f, f.L - e, f.L, z0, zp, ST)
        for j in range(n):
            u = e + w * j; g = 0.3 if n == 3 else 0.7; rr = (w - 2 * g) / 2; ss = 3.05 - rr + (0.25 if n == 1 else 0); arch_wall(m, f, u, u + w, z0 if n == 1 else fl - 0.6, zp, u + g, u + w - g, ss, rr, ST, deep=0.5, seg=10); arch_ring(m, f, u + g, u + w - g, ss, rr, SH, w=0.24, v=0.06, seg=10)
            if n == 3: block(m, f, u + 0.02, u + g + 0.12, ss - 0.25, ss, SH, 0.06, faces='flr+-') if j else None
        small_band(f, 0, f.L, zp); wall(far, f, 0, f.L, z0, zp, ST); wall(far, f, 0, f.L, zp - 0.6, zp - 0.2, '#c9a893', 0.08)
        for j in range(n): u = e + w * j; wall(far, f, u + (0.35 if n == 3 else 0.8), u + w - (0.35 if n == 3 else 0.8), fl, 2.7, DK, 0.08)
        band(m, f, 0, f.L, zp - 0.12, zp + 0.05, ST, 0.14)
    q = [pf.at(0, 0)[:2], pf.at(pf.L, 0)[:2], pf.at(pf.L, -D)[:2], pf.at(0, -D)[:2]]
    for g in (m, far): g.polygon(RO, q, zp)
    m.polygon(ST, q, zc_, up=False); m.polygon(GR, q, fl); wall(m, W, 0, W.L, z0, zp, ST, 0.02); [wall(m, W, c + a - 0.75, c + a + 0.75, fl, 3.0, '#5d6a5c', 0.08) for a in (-2.1, 0, 2.1)]
    steps(m, pf, 0.2, pf.L - 0.2, 6, fl / 6, 0.34, GR)
    p = pf.sub(1.5, pf.L - 1.5); wall(m, p, p.L / 2 - 1.35, p.L / 2 + 1.35, zp - 1.4, zp - 0.72, '#e2e3df', 0.06); [wall(m, p, p.L / 2 + a - 0.6, p.L / 2 + a + 0.6, zp - 1.4, zp - 0.72, '#d9cfa9', 0.06) for a in (-2.35, 2.35)]; k.text(rec['text'][0]['v'], p, p.L / 2, zp - 1.33, 0.54, c='#b08a3c', v=0.11, gap=0.45)
    # ---------- the great dome over the hall, and the minaret
    x, y = k.v('main_dome.at'); r = k.v('main_dome.radius')
    for g, q in ((m, 28), (far, 10)): g.cyl(ST, x, y, zh - 0.3, r + 0.35, 0.9, q); dome(g, x, y, zh + 0.6, r, H('main_dome') - zh - 0.6, CO, seg=q, rows=8 if g is m else 3)
    finial(x, y, H('main_dome') - 0.1, 2.9)
    x, y = k.v('minaret.at'); t = H('minaret_tip') - 25.4; R = 0.87; z = lambda v: v + t
    for g, q in ((m, 14), (far, 6)):
        g.cyl(ST, x, y, zw - 0.3, R, z(15.6) - zw + 0.3, q, cap=False); g.lathe(ST, x, y, [(R, z(15.6)), (R * 1.32, z(16.0))], q); g.cyl(RD, x, y, z(16.0), R * 1.32, 1.1, q); g.cyl(ST, x, y, z(16.6), R * 0.8, z(21.2) - z(16.6), q, r2=R * 0.7, cap=False); g.lathe('#dcdad0', x, y, [(R * 0.72, z(21.2)), (R * 0.95, z(21.8)), (R * 0.82, z(22.4)), (R * 0.4, z(22.85)), (0.05, z(23.1))], q)
    ring_ = [(x + R * 1.36 * math.cos(a), y + R * 1.36 * math.sin(a)) for a in (2 * math.pi * i / 14 for i in range(14))]; ring_band(m, ring_, z(17.0), z(17.15), ST, out=0.05)
    with m.fine():
        for i in range(8):
            for j in range(6): a = 2 * math.pi * (i + 0.5 * (j % 2)) / 8; f = Frame((x + 0.68 * math.cos(a) + 0.1 * math.sin(a), y + 0.68 * math.sin(a) - 0.1 * math.cos(a)), (x + 0.68 * math.cos(a) - 0.1 * math.sin(a), y + 0.68 * math.sin(a) + 0.1 * math.cos(a))); dia(m, f, 0.1, z(17.9) + j * 0.55, 0.11, 0.14, '#3d3b36', 0.02 - 0.012 * j + 0.03)
    finial(x, y, z(23.0), 2.4)
