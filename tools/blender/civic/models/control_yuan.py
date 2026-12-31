"""監察院: two brick wings with stone courses that meet in a round domed tower at the crossing, a second, smaller domed corner at the southern end (議事廳).
Outlines from OpenStreetMap, heights read from photos (data/civic/own/control_yuan.json). The colours are those after the restoration (grey stone, red brick, slate).
Left out: the emblem and flags, everything behind the walls, the ten-storey office building in the yard (it stays an ordinary building of the game)."""
import math
from ..core import (Frame, arch_pane, arch_ring, arch_wall, area, band, block, ccw, cornice, grow, pierced, pip, ring_band, steps, wall, window)
from ..parts_school import thin
from ..roofs import dome, hip_roof, mansard

def build(k, rec, o):
    BR, ST, SL, ME, FR, GL, TE, GR, WR = (k.v('colours.' + c) for c in ('brick', 'stone', 'slate', 'metal', 'frame', 'glass', 'terrace', 'council', 'council_roof')); DK = '#4a4744'
    zp, zb, ze, zr = (k.v(q) for q in ('levels.plinth', 'levels.belt', 'eave', 'ridge')); zt = k.v('turret.eave'); z0 = k.foot; m, far = k.near, k.far; bay = k.v('bay'); sb = k.v('roof_setback')
    P1 = rec['line']['corner']['main']; P2 = rec['line']['corner']['council']; hall = [p for p in rec['parts'] if p['role'] == 'building'][0]

    def windows(fr, n, w, u0, flat):  # the upper row: white sashes in stone frames
        for i in range(n):
            c = u0 + w * (i + 0.5); window(m, fr, c - 0.7, c + 0.7, 6.5, 8.7, GL, FR, 2, 3, 0.05 if flat else -0.2, 0.09)
    def front(fr, turn=(0, 0), brick=BR, porch=False):
        """a front towards the road: round arches below, straight windows above, brick pillars between the bays"""
        L = fr.L; n = max(1, round(L / bay)); w = L / n; band(m, fr, 0, L, z0, zp, ST, 0.15, False, turn)
        for i in range(n):
            u = w * i; c = u + w / 2; a, b = c - 0.85, c + 0.85; wall(m, fr, u, u + w, zp, 1.7, brick); arch_wall(m, fr, u, u + w, 1.7, zb - 0.2, a, b, 3.6, 0.85, brick, 0, 0.3, ST, 5, ST, 0.42, 0.08)
            wall(m, fr, a - 0.42, a, 1.7, 3.6, ST, 0.08); wall(m, fr, b, b + 0.42, 1.7, 3.6, ST, 0.08); wall(m, fr, a - 0.45, b + 0.45, 1.45, 1.72, ST, 0.12)
            arch_pane(m, fr, a, b, 1.7, 3.6, 0.85, GL, -0.25, 5)
            for q in (a + 0.05, c, b - 0.05): wall(m, fr, q - 0.05, q + 0.05, 1.7, 4.3 if q == c else 3.6, FR, -0.2)
            wall(m, fr, a, b, 3.55, 3.68, FR, -0.2)
            with m.fine(): wall(m, fr, a, b, 2.6, 2.68, FR, -0.2)
        for i in range(n + 1):  # stone courses on the brick between the arches
            p, q = max(0, w * i - w / 2 + 1.27) if i else 0, min(L, w * i + w / 2 - 1.27)
            for z in (1.95, 2.75, 3.55, 4.35): wall(m, fr, p, q, z, z + 0.36, ST, 0.04)
        band(m, fr, 0, L, zb - 0.2, zb + 0.4, ST, 0.2, False, turn); H = [(w * (i + 0.5) - 0.7, w * (i + 0.5) + 0.7, 6.5, 8.7) for i in range(n)]; pierced(m, fr, 0, L, zb + 0.4, ze - 1.1, H, brick, 0, 0.22, ST); windows(fr, n, w, 0, False)
        for a, b, c, d in H: wall(m, fr, a - 0.28, a, c - 0.25, d + 0.4, ST, 0.07); wall(m, fr, b, b + 0.28, c - 0.25, d + 0.4, ST, 0.07); wall(m, fr, a, b, d, d + 0.4, ST, 0.07); wall(m, fr, a, b, c - 0.25, c, ST, 0.07)
        for i in range(n + 1): c = min(max(w * i, 0.32), L - 0.32); block(m, fr, c - 0.32, c + 0.32, zb + 0.4, ze - 1.1, brick, 0.2, faces='flr'); wall(m, fr, c - 0.4, c + 0.4, ze - 1.6, ze - 1.1, ST, 0.24)
        head(fr, turn)
    def head(fr, turn, st=ST):  # stone beam, cornice, the low parapet
        L = fr.L; wall(m, fr, 0, L, ze - 1.1, ze - 0.5, st, 0.05); cornice(m, fr, 0, L, ze - 0.5, st, ((0.25, 0.2), (0.5, 0.3)), False, turn); block(m, fr, 0, L, ze, ze + 0.55, st, 0.12, -0.2, faces='f+b')
    def plain(fr, c=BR, rows=((1.6, 3.8), (6.5, 8.6)), st=ST):  # sides and walls to the yard, which the road hardly sees
        L = fr.L; wall(m, fr, 0, L, z0, ze, c); band(m, fr, 0, L, zb - 0.2, zb + 0.3, st, 0.06, False); wall(m, fr, 0, L, ze - 1.1, ze, st, 0.05); block(m, fr, 0, L, ze, ze + 0.55, st, 0.05, -0.2, faces='f+b')
        n = int(L / 4.2)
        for i in range(n):
            u = L * (i + 0.5) / n
            for a, b in rows: wall(m, fr, u - 0.7, u + 0.7, a, b, GL, 0.05); wall(m, fr, u - 0.05, u + 0.05, a, b, FR, 0.08); wall(m, fr, u - 0.7, u + 0.7, b - 0.75, b - 0.67, FR, 0.08)
    def far_wall(fr, c, st=ST, windows_=True):
        L = fr.L; wall(far, fr, 0, L, z0, ze + 0.5, c)
        if L > 6: wall(far, fr, 0, L, ze - 1.1, ze + 0.5, st, 0.1); wall(far, fr, 0, L, zb - 0.2, zb + 0.4, st, 0.1)
        if L > 9 and windows_: wall(far, fr, 0.8, L - 0.8, 1.7, 4.2, '#85655c', 0.1); wall(far, fr, 0.8, L - 0.8, 6.5, 8.7, '#85655c', 0.1)
    def portal(fr, back):
        """the stone entrance in the middle of a wing: an arched door between two windows, a round gable, its own steep roof"""
        L = fr.L; c = L / 2; band(m, fr, 0, L, z0, zp, ST, 0.12, False); arch_wall(m, fr, c - 2.1, c + 2.1, zp, zb - 0.2, c - 1.3, c + 1.3, 3.0, 1.3, ST, 0.1, 0.9, ST, 7, ST, 0.5, 0.25); arch_pane(m, fr, c - 1.3, c + 1.3, zp, 3.0, 1.3, DK, -0.6, 7)
        for a, b in ((0, c - 2.1), (c + 2.1, L)):
            q = (a + b) / 2; pierced(m, fr, a, b, zp, zb - 0.2, [(q - 0.6, q + 0.6, 1.8, 4.2)], ST, 0, 0.25); window(m, fr, q - 0.6, q + 0.6, 1.8, 4.2, GL, FR, 2, 3, -0.2)
        band(m, fr, 0, L, zb - 0.2, zb + 0.4, ST, 0.25, False); H = [(u - 0.7, u + 0.7, 6.4, 8.8) for u in (c - 3.1, c, c + 3.1)]; pierced(m, fr, 0, L, zb + 0.4, ze - 0.5, H, BR, 0, 0.22, ST)
        for a, b, p, q in H: window(m, fr, a, b, p, q, GL, FR, 2, 3, -0.18); wall(m, fr, a - 0.3, a, p - 0.2, q + 0.35, ST, 0.07); wall(m, fr, b, b + 0.3, p - 0.2, q + 0.35, ST, 0.07); wall(m, fr, a, b, q, q + 0.35, ST, 0.07)
        for u in (0.4, c - 1.55, c + 1.55, L - 0.4): block(m, fr, u - 0.35, u + 0.35, zb + 0.4, ze - 0.6, ST, 0.28, faces='flr')
        cornice(m, fr, 0, L, ze - 0.5, ST, ((0.3, 0.2), (0.6, 0.35))); arch_ring(m, fr, c - 2.4, c + 2.4, ze - 0.1, 1.5, ST, 0.5, 0.35, 8, 0.6); arch_pane(m, fr, c - 2.4, c + 2.4, ze - 0.2, ze - 0.1, 1.5, ST, 0.1, 8)
        r = [fr.at(0.3, -0.5)[:2], fr.at(0.3, -back)[:2], fr.at(L - 0.3, -back)[:2], fr.at(L - 0.3, -0.5)[:2]]; r = ccw(r)
        for mm in (m, far): mm.prism(ST, r, ze, ze + 0.8); mansard(mm, r, ze + 0.8, 3.0, 1.5, SL, 0.9, ME, 0.35)
        far_wall(fr, ST, windows_=False); wall(far, fr, c - 1.3, c + 1.3, zp, 4.2, DK, 0.12); wall(far, fr, 1.0, L - 1.0, 6.4, 8.8, '#85756a', 0.12); far.face(ST, [fr.at(c - 2.9, 0.2, ze), fr.at(c + 2.9, 0.2, ze), fr.at(c, 0.2, ze + 2.0)])

    def turret(x, y, yaw, upper=True, sides=None):
        """an eight-sided tower with a small round dome; sides: the numbers of the sides one can see"""
        R = k.v('turret.width') / 2 / math.cos(math.pi / 8); r = [(x + R * math.cos(yaw + math.pi / 8 + math.pi / 4 * i), y + R * math.sin(yaw + math.pi / 8 + math.pi / 4 * i)) for i in range(8)]
        for i in range(8):
            f = Frame(r[i], r[(i + 1) % 8]); L = f.L; c = L / 2; wall(far, f, 0, L, z0, zt, BR) if sides is None or i in sides else None
            if sides is not None and i not in sides: wall(m, f, 0, L, ze, zt, BR); continue
            band(m, f, 0, L, z0, zp, ST, 0.15, False, (0.4, 0.4)); wall(m, f, 0, L, zp, 1.8, BR); arch_wall(m, f, 0, L, 1.8, 5.0, c - 0.5, c + 0.5, 3.7, 0.5, BR, 0, 0.25, ST, 4, ST, 0.38, 0.08); arch_pane(m, f, c - 0.5, c + 0.5, 1.8, 3.7, 0.5, GL, -0.2, 4); wall(m, f, c - 0.04, c + 0.04, 1.8, 4.1, FR, -0.15)
            for z in (1.95, 2.75, 3.55): wall(m, f, 0, c - 0.5, z, z + 0.36, ST, 0.04); wall(m, f, c + 0.5, L, z, z + 0.36, ST, 0.04)
            band(m, f, 0, L, 5.0, 5.5, ST, 0.15, False, (0.4, 0.4)); H = [(c - 0.55, c + 0.55, 6.4, 9.2), (c - 0.5, c + 0.5, 12.0, 14.0)]; pierced(m, f, 0, L, 5.5, zt - 0.6, H, BR, 0, 0.2, ST)
            for a, b, p, q in H: window(m, f, a, b, p, q, GL, FR, 2, 3, -0.16); wall(m, f, a - 0.22, a, p, q + 0.3, ST, 0.06); wall(m, f, b, b + 0.22, p, q + 0.3, ST, 0.06); wall(m, f, a, b, q, q + 0.3, ST, 0.06); wall(m, f, a - 0.3, b + 0.3, p - 0.4, p, ST, 0.08)
            band(m, f, 0, L, 9.7, 11.0, ST, 0.12, False, (0.4, 0.4)); wall(m, f, 0, 0.22, 11.0, zt - 0.6, ST, 0.04); wall(m, f, L - 0.22, L, 11.0, zt - 0.6, ST, 0.04); far.quad(ST, *(f.at(u, 0.1, z) for u, z in ((0, 9.7), (L, 9.7), (L, 11), (0, 11)))); wall(far, f, c - 0.5, c + 0.5, 6.4, 9.2, '#8a7a74', 0.1); wall(far, f, c - 0.5, c + 0.5, 12, 14, '#8a7a74', 0.1)
        ring_band(m, r, zt - 0.6, zt - 0.25, ST, 0.3); ring_band(m, r, zt - 0.25, zt + 0.1, ST, 0.65); h = k.v('turret.height') - zt - 0.5; m.lathe(ST, x, y, [(3.2, zt + 0.05), (3.05, zt + 0.5)], 14); dome(m, x, y, zt + 0.5, 3.0, h, SL, 14, 5, tip=0.5); ring_band(far, r, zt - 0.5, zt + 0.1, ST, 0.5, under=False); far.lathe(SL, x, y, [(3.0, zt + 0.1), (2.2, zt + 0.5 + h * 0.68), (0.0, zt + 0.5 + h)], 6)

    def porch(q, st):
        """the round porch at a corner: four pairs of columns, a heavy beam, a balustrade"""
        x, y = q['porch_centre']; R = k.v('porch.radius'); a0, a1 = (math.radians(v) for v in q['arc']); mid = (a0 + a1) / 2; zf, zc, zs = k.v('porch.floor'), k.v('porch.columns_top'), k.v('porch.top'); A = lambda a, r: (x + r * math.cos(a), y + r * math.sin(a)); n = 12
        for i, r in enumerate((R + 0.9, R + 0.5, R + 0.1)): m.lathe(st, x, y, [(r, z0), (r, zf * (i + 1) / 3), (r - 0.7, zf * (i + 1) / 3)], n, a0 + 0.12, a1 - 0.12)
        sector = lambda r, z: [(*A(a0 + (a1 - a0) * i / n, r), z) for i in range(n + 1)]; m.face('#8f8b84', sector(R, zf)); m.face(st, sector(R, zc + 0.02)[::-1])
        for t in (-34, -13, 13, 34):
            for s in (-2.9, 2.9):
                a = mid + math.radians(t + s); px, py = A(a, R - 0.75); m.box(st, px, py, zf, 0.95, 0.95, 0.5, a, faces='nesw+'); m.lathe(st, px, py, [(0.4, zf + 0.5), (0.4, zf + 2.0), (0.33, zc - 0.3), (0.45, zc - 0.25), (0.45, zc)], 7)
        m.lathe(st, x, y, [(R - 1.25, zc), (R - 0.25, zc), (R - 0.25, zc + 0.7), (R - 0.1, zc + 0.75), (R - 0.1, zc + 1.25), (R + 0.45, zc + 1.4), (R + 0.45, zs), (R - 0.4, zs)], n, a0, a1); m.face(st, sector(R - 0.35, zs))
        m.lathe(st, x, y, [(R - 0.3, zs), (R - 0.3, zs + 0.2), (R - 0.5, zs + 0.2)], n, a0, a1); m.lathe(st, x, y, [(R - 0.55, zs + 0.8), (R - 0.25, zs + 0.8), (R - 0.25, zs + 1.0), (R - 0.55, zs + 1.0)], n, a0, a1)
        for i in range(29):
            a = a0 + (a1 - a0) * (i + 0.5) / 29
            if i % 7 == 0: m.box(st, *A(a, R - 0.4), zs, 0.5, 0.9, 1.1, a, faces='nesw+')
            else:
                with m.fine(): m.box(st, *A(a, R - 0.4), zs + 0.2, 0.16, 0.2, 0.6, a, faces='nesw')
        far.lathe((DK, st, st), x, y, [(R - 1.0, z0), (R - 1.0, zc), (R + 0.2, zc), (R + 0.2, zs + 0.8)], 6, a0, a1); far.face(st, [(*A(a0 + (a1 - a0) * i / 6, R + 0.2), zs) for i in range(7)])
        for t in (-34, -13, 13, 34): px, py = A(mid + math.radians(t), R - 0.6); far.box(st, px, py, 0, 1.2, 1.2, zc, mid + math.radians(t), faces='e')
        for s in (-1, 1):  # solid enough to stop a car
            px, py = A(mid + math.radians(24 * s), R - 0.75); k.solid([(px - 0.5, py - 0.5), (px + 0.5, py - 0.5), (px + 0.5, py + 0.5), (px - 0.5, py + 0.5)], zc)

    def back_wall(q, st, ends):  # the straight wall behind the porch, with its three doors, and the short walls that lead to it from the outline
        x, y = q['porch_centre']; R = k.v('porch.radius'); a0, a1 = (math.radians(v) for v in q['arc']); f = Frame((x + R * math.cos(a0), y + R * math.sin(a0)), (x + R * math.cos(a1), y + R * math.sin(a1))); L = f.L; c = L / 2; zs = k.v('porch.top'); s = 5.3; D = q['drum_centre']; Rd = k.v('dome.radius') if q is P1 else k.v('council_dome.wall_radius'); V = []
        for a, b, t in ((0, c - s, ze + 0.55), (c - s, c + s, zs), (c + s, L, ze + 0.55)): [wall(mm, f, a, b, z0, t, st) for mm in (m, far)]  # low in the middle: the round wall behind it shows
        for i in range(7): u = c - s + 2 * s * i / 6; du, dv = f.uv(*D); V.append(f.at(u, dv + math.sqrt(max(0, (Rd - 0.1) ** 2 - (u - du) ** 2)))[:2])
        for a, b in ((f.at(c - s), V[0]), (V[-1], f.at(c + s))): g = Frame(a, b); [wall(mm, g, 0, g.L, zs, ze + 0.55, st) for mm in (m, far)]
        m.polygon('#8f8b84', [f.at(c - s)[:2], f.at(c + s)[:2]] + V[::-1], zs + 0.01); rim = [f.at(0)[:2], f.at(c - s)[:2]] + V + [f.at(c + s)[:2], f.at(L)[:2]]
        for a, b in ((ends[0], f.at(0)), (f.at(L), ends[1])):
            g = Frame(a, b)
            if g.L > 0.05: wall(m, g, 0, g.L, z0, ze + 0.55, st); wall(far, g, 0, g.L, z0, ze + 0.5, st)
        for u, w, h in ((c, 1.2, 4.6), (c - 3.9, 0.9, 4.2), (c + 3.9, 0.9, 4.2)): wall(m, f, u - w - 0.25, u + w + 0.25, z0, h + 0.3, st, 0.1); wall(m, f, u - w, u + w, z0, h, DK, 0.13); wall(m, f, u - 0.05, u + 0.05, 0.6, h, '#6b5a4c', 0.16)
        return rim

    # ---------- the body: every wall of the outline by what it is
    def walls(ring, q, kind):
        x, y = q['porch_centre']; R = k.v('porch.radius'); r = thin(ring, 0.28); n = len(r); T = [t[:2] for t in rec['line']['turrets']]; a0, a1 = q['arc']; keep = []
        for i in range(n):
            f = Frame(r[i], r[(i + 1) % n]); mx, my, _ = f.at(f.L / 2); d = math.dist((mx, my), (x, y)); t = min(math.dist((mx, my), p) for p in T); a = math.degrees(math.atan2(my - y, mx - x)) % 360
            on_porch = d > R - 1.6 and d < R + 0.6 and a0 % 360 - 4 < a < a0 % 360 + (a1 - a0) + 4
            if on_porch or t < 3.3: keep.append((i, 'arc' if on_porch and t >= 3.3 else 'gone', f)); continue
            keep.append((i, kind(f, mx, my), f))
        return r, keep
    n1, n2 = rec['line']['fronts']['north'], rec['line']['fronts']['west']  # directions the two street fronts look to
    def kind_main(f, mx, my):
        h = math.degrees(math.atan2(f.n[0], f.n[1])) % 360; near = lambda a: abs((h - a + 180) % 360 - 180) < 12
        if near(n1) or near(n2): return 'portal' if 8.5 < f.L < 11 else 'front' if f.L > 6 else 'stone' if f.L > 1.2 else 'side'
        return 'side'
    def kind_hall(f, mx, my): h = math.degrees(math.atan2(f.n[0], f.n[1])) % 360; return 'front' if f.L > 15 and abs(h - rec['line']['fronts']['south']) < 12 else 'side'
    body = []
    for ring, q, kind, st, c_side in ((list(o), P1, kind_main, ST, BR), ([tuple(p) for p in hall['ring']], P2, kind_hall, GR, '#c9c7c0')):
        r, W = walls(ring, q, kind)
        for i, what, f in W:
            if what in ('gone', 'arc'): continue
            if what == 'front': front(f); far_wall(f, BR)
            elif what == 'portal': portal(f, 11.0)
            elif what == 'stone': plain(f, st, (), st); far_wall(f, st)
            elif f.L > 0.05: c_ = ST if ring[0] == o[0] and f.L < 3 else c_side; plain(f, c_, st=st); far_wall(f, c_side, st, windows_=False)
        cx, cy = q['porch_centre']; R = k.v('porch.radius'); inner = [p for p in thin(ring, 0.9) if math.dist(p, (cx, cy)) > R + 0.7 or not (q['arc'][0] % 360 - 2 < math.degrees(math.atan2(p[1] - cy, p[0] - cx)) % 360 < q['arc'][0] % 360 + q['arc'][1] - q['arc'][0] + 2)]
        top = TE if q is P1 else WR; arc = [f for _, what, f in W if what == 'arc']; arc = sorted(arc, key=lambda f: (math.degrees(math.atan2(f.at(f.L / 2)[1] - cy, f.at(f.L / 2)[0] - cx)) - q['arc'][0] + 20) % 360); rim = back_wall(q, st, (arc[0].at(0), arc[-1].at(arc[-1].L))); porch(q, st)
        j = min(range(len(inner)), key=lambda i: math.dist(inner[i], arc[0].at(0)[:2]) + math.dist(inner[(i + 1) % len(inner)], arc[-1].at(arc[-1].L)[:2])); inner = inner[:j + 1] + rim + inner[j + 1:]; m.polygon(top, inner, ze); far.polygon(top, thin(inner, 3.0), ze)

    # ---------- turrets, the great dome, the small one
    for x, y, a in rec['line']['turrets']: turret(x, y, math.radians(rec['line']['fronts']['yaw']), sides=[i for i in range(8) if math.cos(rec['line']['fronts']['yaw'] * math.pi / 180 + math.pi / 4 * (i + 1) - math.radians(a)) > -0.2])
    x, y = P1['drum_centre']; R = k.v('dome.radius'); zd, zk = k.v('dome.drum_top'), k.v('dome.apex'); n = 12; Q = R / math.cos(math.pi / n); mid = math.radians(sum(P1['arc']) / 2); V = [(x + Q * math.cos(mid + math.pi / n * (2 * i - 1)), y + Q * math.sin(mid + math.pi / n * (2 * i - 1))) for i in range(n)]
    for i in range(n):
        f = Frame(V[i], V[(i + 1) % n]); L = f.L; c = L / 2
        if i in (4, 5, 6, 7, 8): wall(m, f, 0, L, ze, zd, ST); wall(m, f, c - 0.7, c + 0.7, 16.0, 18.0, GL, 0.05); wall(m, f, c - 0.05, c + 0.05, 16.0, 18.0, FR, 0.08); continue
        wall(m, f, 0, L, zs_ := k.v('porch.top'), 11.4, ST); arch_wall(m, f, 0, L, 11.4, 14.6, c - 0.85, c + 0.85, 13.0, 0.85, ST, 0, 0.35, ST, 6, ST, 0.3, 0.1); arch_pane(m, f, c - 0.85, c + 0.85, 11.4, 13.0, 0.85, GL, -0.28, 6); wall(m, f, c - 0.05, c + 0.05, 11.4, 13.8, FR, -0.22); wall(m, f, c - 0.85, c + 0.85, 12.95, 13.06, FR, -0.22)
        band(m, f, 0, L, 14.6, 15.3, ST, 0.3, False, (0.27, 0.27)); pierced(m, f, 0, L, 15.3, zd - 0.9, [(c - 0.75, c + 0.75, 16.0, 18.0)], ST, 0, 0.3); window(m, f, c - 0.75, c + 0.75, 16.0, 18.0, GL, FR, 2, 3, -0.25)
        for u in (0.42, L - 0.42): px, py, _ = f.at(u, 0.12); m.lathe(ST, px, py, [(0.3, 15.3), (0.26, zd - 0.9)], 6)
    ring_band(m, V, zd - 0.9, zd - 0.4, ST, 0.45); ring_band(m, V, zd - 0.4, zd, ST, 0.85); far.prism(ST, V[::2], 9.0, zd, top=None); ring_band(far, V[::2], zd - 0.7, zd, ST, 0.6, under=False)
    for i in range(6): f = Frame(V[2 * i], V[(2 * i + 2) % n]); [wall(far, f, u - 0.8, u + 0.8, a, b, '#5d6064', 0.1) for u in (f.L * 0.27, f.L * 0.73) for a, b in ((11.4, 13.8), (16.0, 18.0))] if i in (0, 1, 5) else None
    h = zk - zd; prof = [(R + 0.1, zd), (R * 0.96, zd + h * 0.28), (R * 0.84, zd + h * 0.52)]; m.lathe((SL, SL), x, y, prof, 24); m.lathe(ST, x, y, [(R * 0.86, zd + h * 0.52), (R * 0.88, zd + h * 0.6), (R * 0.8, zd + h * 0.62)], 24); m.lathe(ME, x, y, [(R * 0.8, zd + h * 0.62), (R * 0.6, zd + h * 0.82), (R * 0.32, zd + h * 0.95), (0.35, zk - 0.05)], 24); m.cyl(ME, x, y, zk - 0.2, 0.35, 0.7, 6, 0.1)
    far.lathe((SL, ME, ME), x, y, [(R, zd), (R * 0.85, zd + h * 0.55), (R * 0.5, zd + h * 0.88), (0, zk)], 10)
    for i in range(12):  # the round dormers between slate and metal
        a = mid + math.pi / 6 * i; px, py = x + R * 0.9 * math.cos(a), y + R * 0.9 * math.sin(a); f = Frame((px + 0.8 * math.sin(a), py - 0.8 * math.cos(a)), (px - 0.8 * math.sin(a), py + 0.8 * math.cos(a))); z = zd + h * 0.44; A = [(math.cos(math.pi * j / 6), math.sin(math.pi * j / 6)) for j in range(7)]
        m.face(DK, [f.at(0.8 + 0.55 * c_, 0.32, z + 0.55 * s_) for c_, s_ in A]); [m.quad(ME, f.at(0.8 + 0.55 * p[0], 0.33, z + 0.55 * p[1]), f.at(0.8 + 0.85 * p[0], 0.33, z + 0.85 * p[1]), f.at(0.8 + 0.85 * q[0], 0.33, z + 0.85 * q[1]), f.at(0.8 + 0.55 * q[0], 0.33, z + 0.55 * q[1])) for p, q in zip(A, A[1:])]
        [m.quad(ME, f.at(0.8 + 0.85 * p[0], 0.33, z + 0.85 * p[1]), f.at(0.8 + 0.85 * p[0], -2.0, z + 0.85 * p[1]), f.at(0.8 + 0.85 * q[0], -2.0, z + 0.85 * q[1]), f.at(0.8 + 0.85 * q[0], 0.33, z + 0.85 * q[1])) for p, q in zip(A, A[1:])]
    x, y = P2['drum_centre']; r = k.v('council_dome.radius'); zd, zk = k.v('council_dome.foot'), k.v('council_dome.apex'); mid = math.radians(sum(P2['arc']) / 2); n = 12; Q = k.v('council_dome.wall_radius') / math.cos(math.pi / n); V = [(x + Q * math.cos(mid + math.pi / n * (2 * i - 1)), y + Q * math.sin(mid + math.pi / n * (2 * i - 1))) for i in range(n)]
    for i in range(n):
        f = Frame(V[i], V[(i + 1) % n]); c = f.L / 2; wall(m, f, 0, f.L, k.v('porch.top') - 0.1 if i in (0, 1, 2, 10, 11) else ze, zd, GR)
        if i in (0, 1, 2, 10, 11): arch_pane(m, f, c - 0.75, c + 0.75, 8.6, 10.2, 0.75, GL, 0.05, 6); arch_ring(m, f, c - 0.75, c + 0.75, 10.2, 0.75, GR, 0.25, 0.14, 6); wall(m, f, c - 0.05, c + 0.05, 8.6, 10.9, FR, 0.08)
    ring_band(m, V, zd - 0.4, zd, GR, 0.4); m.polygon(GR, V, zd); m.lathe((GR, SL, SL, SL, SL), x, y, [(r, zd), (r, zd + 0.9), (r * 0.93, zd + 0.9 + (zk - zd - 0.9) * 0.4), (r * 0.72, zd + 0.9 + (zk - zd - 0.9) * 0.72), (r * 0.4, zd + 0.9 + (zk - zd - 0.9) * 0.93), (0.0, zk)], 18); far.prism(GR, V[::2], 8.0, zd, top=GR); far.lathe(SL, x, y, [(r, zd), (r * 0.9, zd + (zk - zd) * 0.5), (0, zk)], 8)

    # ---------- the roofs of the wings: slate below, metal above, behind a terrace with red tiles
    for a, b, u0, u1, v0, v1 in rec['line']['roofs']:
        f = Frame(a, b); h1 = k.v('roof_lower'); q = [f.at(u, v)[:2] for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]; q = ccw(q); L = u1 - u0
        for mm in (m, far):
            A, B = q, grow(q, -1.0)
            for i in range(4): mm.quad(SL, (*A[i], ze), (*A[(i + 1) % 4], ze), (*B[(i + 1) % 4], ze + h1), (*B[i], ze + h1))
        hip_roof(m, f, u0 + 1.0, u1 - 1.0, v0 + 1.0, v1 - 1.0, ze + h1, zr - ze - h1, ME, 0.2, seams=max(2, round(L / 1.3)), seam_c='#6d6f74'); hip_roof(far, f, u0 + 1.0, u1 - 1.0, v0 + 1.0, v1 - 1.0, ze + h1, zr - ze - h1, ME, 0.2)
        g = f.sub(u0, u1, v1); n = int(L / 7.5)
        for i in range(n):  # stone dormers
            c = L * (i + 0.5) / n; x, y, _ = g.at(c); 
            if any(math.dist((x, y), P1['drum_centre']) < 9.5 for _ in (0,)): continue
            block(m, g, c - 0.75, c + 0.75, ze, ze + 2.2, ST, 0.1, -1.2, faces='flr+'); wall(m, g, c - 0.45, c + 0.45, ze + 0.6, ze + 1.8, GL, 0.14); wall(m, g, c - 0.04, c + 0.04, ze + 0.6, ze + 1.8, FR, 0.17); block(m, g, c - 0.95, c + 0.95, ze + 2.2, ze + 2.45, ST, 0.3, -1.2, faces='flr+')
