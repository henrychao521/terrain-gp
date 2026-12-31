"""Parts of schools: the open corridor, the classroom front, stairs, walls and gates round the ground, running track and courts.

Everything long is one long strip (sill boards, glass, slabs) crossed by pillars, so a front of 14 bays and 4 storeys costs 200 to 450 triangles instead of the
1,500 of a wall with cut openings. Sizes are those of the fact sheet: storey 3.7 m, bay 4.5 m (a classroom is two bays), window 1.6 m high from 0.9 m up,
corridor 2.5 m deep with a solid 1.1 m rail. Signature as everywhere: (m, frame, u0, u1, z0, z1, **what it looks like).
"""
import math
from .core import Frame, area, band, block, centre, grow, pip, seg_dist, tess, wall

def bays_of(L, bay=4.5): return max(1, round(L / bay))
def class_side(m, fr, u0, u1, z0, z1, floors, wall_c, glass, frame_c, bay=4.5, fh=None, base=None, top=None, pier_c=None, pier=1.0, sill=0.9, wh=1.65, deep=0.28, out=0.14, detail=2, ac=None, ground_z=0.0, seed=0, band_c=None):
    """The classroom side: rows of windows between pillars. z0 foot of the wall, ground_z floor of the ground storey, z1 top of the wall. detail 1: panes laid on the wall; 2: set back, with
    window bars; 3: a cross bar and the outdoor units too. ac: colour of the outdoor units under some of the windows. band_c: another colour for the boards between the storeys."""
    n = bays_of(u1 - u0, bay); w = (u1 - u0) / n; f = fh or (z1 - ground_z) / floors; P = fr.at; pc = pier_c or wall_c; rows = [(ground_z + f * j + sill, ground_z + f * j + sill + wh) for j in range(floors)]
    if detail < 2:
        wall(m, fr, u0, u1, z0, z1, wall_c)
        for a, b in rows: wall(m, fr, u0 + 0.6, u1 - 0.6, a, b, glass, 0.05)
        if detail:
            for i in range(1, n): wall(m, fr, u0 + w * i - pier / 2, u0 + w * i + pier / 2, z0, z1 - 0.2, pc, 0.1)
        return
    z = z0
    for j, (a, b) in enumerate(rows):
        wall(m, fr, u0, u1, z, a, wall_c if not band_c or j == 0 else band_c); wall(m, fr, u0, u1, a, b, glass, -deep); m.quad(wall_c, P(u0, 0, a), P(u1, 0, a), P(u1, -deep, a), P(u0, -deep, a)); m.quad(wall_c, P(u0, -deep, b), P(u1, -deep, b), P(u1, 0, b), P(u0, 0, b)); z = b
    wall(m, fr, u0, u1, z, z1, wall_c)
    for i in range(n + 1):
        c = u0 + w * i; a, b = max(u0, c - pier / 2), min(u1, c + pier / 2)
        block(m, fr, a, b, z0, z1 - 0.25, pc, out, -deep, faces='f'); m.quad(pc, P(a, -deep, z0), P(a, out, z0), P(a, out, z1 - 0.25), P(a, -deep, z1 - 0.25)) if i else None; m.quad(pc, P(b, out, z0), P(b, -deep, z0), P(b, -deep, z1 - 0.25), P(b, out, z1 - 0.25)) if i < n else None
    for a, b in rows: wall(m, fr, u0 + pier / 2, u1 - pier / 2, a, a + 0.09, frame_c, -deep + 0.05); wall(m, fr, u0 + pier / 2, u1 - pier / 2, b - 0.07, b, frame_c, -deep + 0.05)
    for i in range(n):  # window bars: one strip from the lowest to the highest window, hidden by the boards between the storeys
        p, q = u0 + w * i + pier / 2, u0 + w * (i + 1) - pier / 2
        for k in (0.03, 1, 2, 3, 3.97) if detail > 2 else (1, 2, 3): c = p + (q - p) * k / 4; wall(m, fr, c - 0.04, c + 0.04, rows[0][0] + 0.05, rows[-1][1] - 0.05, frame_c, -deep + 0.06)
    if detail > 2:
        with m.fine():
            for a, b in rows: wall(m, fr, u0 + pier / 2, u1 - pier / 2, a + wh * 0.68, a + wh * 0.68 + 0.06, frame_c, -deep + 0.05)
    if ac:
        for j, (a, b) in enumerate(rows):
            for i in range(n):
                if (i * 7 + j * 3 + seed) % 5 < 2: c = u0 + w * (i + 0.5) + (0.8 if (i + j + seed) % 2 else -0.8); block(m, fr, c - 0.42, c + 0.42, a - 0.78, a - 0.14, ac, 0.36, 0.0, faces='f+lr')
def corridor_side(m, fr, u0, u1, z0, z1, floors, wall_c, rail_c, inner_c, glass, bay=4.5, fh=None, depth=2.4, col=0.45, rail=1.1, col_c=None, detail=2, ground_z=0.0, door='#6e7f78', shade=None, ends=True):
    """The side with the open corridor: solid rails, pillars from the ground to the roof beam, and in the shade behind them the wall with doors and windows. detail 1: flat"""
    n = bays_of(u1 - u0, bay); w = (u1 - u0) / n; f = fh or (z1 - ground_z) / floors; P = fr.at; cc = col_c or wall_c; sh = shade or '#6d6a64'
    if detail < 2:
        wall(m, fr, u0, u1, z0, z1, wall_c)
        for j in range(floors): wall(m, fr, u0 + 0.3, u1 - 0.3, ground_z + f * j + (rail if j else 0.1), ground_z + f * (j + 1) - 0.55, sh, 0.05)
        if detail:
            for i in range(n + 1): c = min(max(u0 + w * i, u0 + col / 2), u1 - col / 2); wall(m, fr, c - col / 2, c + col / 2, z0, z1 - 0.3, cc, 0.1)
        return
    beam = 0.5; wall(m, fr, u0, u1, z0, ground_z + 0.05, inner_c)
    for j in range(floors):
        a = ground_z + f * j; b = ground_z + f * (j + 1)
        m.quad('#a39f97', P(u0, 0, a + 0.02), P(u1, 0, a + 0.02), P(u1, -depth, a + 0.02), P(u0, -depth, a + 0.02)); m.quad(inner_c, P(u0, -depth, b - 0.18), P(u1, -depth, b - 0.18), P(u1, 0, b - 0.18), P(u0, 0, b - 0.18)); wall(m, fr, u0, u1, a, b - 0.18, inner_c, -depth)
        if j: wall(m, fr, u0, u1, a - 0.18, a + rail, rail_c); m.quad(rail_c, P(u0, 0, a + rail), P(u1, 0, a + rail), P(u1, -0.16, a + rail), P(u0, -0.16, a + rail)); m.quad(rail_c, P(u1, -0.16, a), P(u0, -0.16, a), P(u0, -0.16, a + rail), P(u1, -0.16, a + rail)); wall(m, fr, u0, u1, a - beam, a - 0.18, wall_c, -0.03)
        for i in range(n):  # a classroom is two bays: a door at each end, windows between
            p = u0 + w * i; wall(m, fr, *((p + 0.35, p + 1.25) if i % 2 == 0 else (p + w - 1.25, p + w - 0.35)), a + 0.05, a + 2.15, door, -depth + 0.05); wall(m, fr, *((p + 1.55, p + w - 0.1) if i % 2 == 0 else (p + 0.1, p + w - 1.55)), a + 1.0, a + 2.5, glass, -depth + 0.05)
    wall(m, fr, u0, u1, z1 - beam - 0.35, z1, wall_c)
    for i in range(n + 1):
        c = min(max(u0 + w * i, u0 + col / 2), u1 - col / 2); block(m, fr, c - col / 2, c + col / 2, z0, z1 - 0.3, cc, 0.06, -col, faces='flr')
    if ends: m.quad(inner_c, P(u0, 0, z0), P(u0, -depth, z0), P(u0, -depth, z1), P(u0, 0, z1)); m.quad(inner_c, P(u1, -depth, z0), P(u1, 0, z0), P(u1, 0, z1), P(u1, -depth, z1))
def arcade_side(m, fr, u0, u1, z0, z1, floors, wall_c, trim, inner_c, glass, bay=3.0, depth=2.5, seg=6, ground_z=0.0, detail=2, square_ground=True, pier=0.55, rail_c=None, dark='#4e463c'):
    """Old schools: rows of half-round arches in groups of three (one classroom), a rain pipe between the groups, a low rail in each arch; square openings on the ground floor. detail 1: flat"""
    from .core import arch, arch_wall
    n = max(1, round((u1 - u0) / bay)); w = (u1 - u0) / n; f = (z1 - ground_z) / floors; P = fr.at
    if detail < 2:
        wall(m, fr, u0, u1, z0, z1, wall_c)
        for j in range(floors):
            a = ground_z + f * j
            for i in range(n):
                p, q = u0 + w * i + pier / 2, u0 + w * (i + 1) - pier / 2; sp = a + f - 0.75 - (q - p) / 2
                if j or not square_ground: m.face(dark, [P(p, 0.05, a + 0.9), P(q, 0.05, a + 0.9)] + [P(u, 0.05, z) for u, z in arch(p, q, sp, (q - p) / 2, 4)[::-1]])
                else: wall(m, fr, p, q, a + 0.1, a + f - 0.8, dark, 0.05)
        return
    wall(m, fr, u0, u1, z0, ground_z + 0.05, wall_c)
    for j in range(floors):
        a, b = ground_z + f * j, ground_z + f * (j + 1); m.quad('#9a948a', P(u0, 0, a + 0.05), P(u1, 0, a + 0.05), P(u1, -depth, a + 0.05), P(u0, -depth, a + 0.05)); m.quad(inner_c, P(u0, -depth, b - 0.2), P(u1, -depth, b - 0.2), P(u1, 0, b - 0.2), P(u0, 0, b - 0.2)); wall(m, fr, u0, u1, a, b - 0.2, inner_c, -depth)
        for i in range(n):
            u = u0 + w * i; p, q = u + pier / 2, u + w - pier / 2; r = (q - p) / 2
            if j or not square_ground: arch_wall(m, fr, u, u + w, a, b, p, q, b - 0.75 - r, r, wall_c, 0, 0.45, seg=seg)
            else: wall(m, fr, u, p, a, b, wall_c); wall(m, fr, q, u + w, a, b, wall_c); wall(m, fr, p, q, b - 0.8, b, wall_c); m.quad(wall_c, P(p, 0, a), P(p, -0.45, a), P(p, -0.45, b - 0.8), P(p, 0, b - 0.8)); m.quad(wall_c, P(q, -0.45, a), P(q, 0, a), P(q, 0, b - 0.8), P(q, -0.45, b - 0.8)); m.quad(wall_c, P(p, -0.45, b - 0.8), P(q, -0.45, b - 0.8), P(q, 0, b - 0.8), P(p, 0, b - 0.8))
            if j: wall(m, fr, p, q, a + 0.05, a + 0.6, wall_c, -0.12); m.quad(trim, P(p, -0.05, a + 0.6), P(q, -0.05, a + 0.6), P(q, -0.25, a + 0.6), P(p, -0.25, a + 0.6)); wall(m, fr, p, q, a + 0.92, a + 1.0, rail_c or trim, -0.1)
            if i % 3 == 0: wall(m, fr, u + 0.5, u + 1.4, a + 0.05, a + 2.3, '#7c6a4e', -depth + 0.05)
            else: wall(m, fr, u + 0.4, u + w - 0.4, a + 1.0, a + 2.5, glass, -depth + 0.05)
        if j: band(m, fr, u0, u1, a - 0.12, a + 0.08, trim, 0.08, ends=False)
    with m.fine():
        for i in range(0, n + 1, 3): c = min(max(u0 + w * i, u0 + 0.12), u1 - 0.12); block(m, fr, c - 0.06, c + 0.06, z0, z1 - 0.3, trim, 0.14, faces='flr')
def stair_side(m, fr, u0, u1, z0, z1, floors, wall_c, glass, frame_c, ground_z=0.0, fh=3.7, detail=2):
    """the wall of a staircase: windows half a storey off the rows beside it"""
    wall(m, fr, u0, u1, z0, z1, wall_c); c = (u0 + u1) / 2; h = min(1.0, (u1 - u0) * 0.32)
    for j in range(floors):
        a = ground_z + fh * (j + 0.5) + 0.7
        if a + 1.5 > z1: break
        wall(m, fr, c - h, c + h, a, a + 1.4, glass, 0.05)
        if detail > 1: wall(m, fr, c - h - 0.1, c + h + 0.1, a - 0.14, a, frame_c, 0.09)
def end_side(m, fr, u0, u1, z0, z1, floors, wall_c, glass, fh=3.7, ground_z=0.0, windows=True):
    """a gable end: nearly blank, a small window for every corridor"""
    wall(m, fr, u0, u1, z0, z1, wall_c)
    if windows and u1 - u0 > 6:
        for j in range(floors): a = ground_z + fh * j + 1.0; c = u0 + (u1 - u0) * 0.24; wall(m, fr, c - 0.6, c + 0.6, a, a + 1.4, glass, 0.05)
def hall_side(m, fr, u0, u1, z0, z1, wall_c, trim, glass, detail=2, ribs=True):
    """a gymnasium: high blank walls between pillars, a strip of windows under the roof and a low one at the ground"""
    L = u1 - u0; wall(m, fr, u0, u1, z0, z1, wall_c)
    if L < 6: return
    a = z1 - 3.4; wall(m, fr, u0 + 1.0, u1 - 1.0, a, a + 1.6, glass, 0.05); wall(m, fr, u0 + 1.0, u1 - 1.0, 1.0, 2.9, glass, 0.05) if z1 > 9 else None
    if z1 - z0 > 17:  # a sports hall on top of other storeys: they have rows of windows
        for j in range(1, int((a - 4.5) / 4.2) + 1): wall(m, fr, u0 + 1.0, u1 - 1.0, 1.0 + 4.2 * j, 2.9 + 4.2 * j, glass, 0.05)
    if detail > 1 and ribs:
        n = max(2, round(L / 6))
        for i in range(n + 1): c = min(max(u0 + L * i / n, u0 + 0.3), u1 - 0.3); block(m, fr, c - 0.3, c + 0.3, z0, z1 - 0.6, trim, 0.35, faces='flr')

# ---------- round the ground
def fence(m, fr, u0, u1, zg, c, rail_c, style='rail', low=0.8, high=1.9, post_c=None, detail=2, step=0.5, post=3.6, t=0.24, foot=0.4):
    """The wall of a school from the road side; zg(u): height of the ground along it. style rail: a low wall with iron rails, wall: solid, rings: concrete rings (和平高中), fence: rails only, hedge.
    detail 0: a plain strip, 1: wall and hand rail, 2: with posts and rails"""
    P = fr.at; n = max(1, round((u1 - u0) / 14)); s = (u1 - u0) / n; pc = post_c or c; h = high if style in ('wall', 'hedge') else low if style != 'fence' else 0.25; t = 0.9 if style == 'hedge' else t; hd = (lambda q: q) if detail else (lambda q: q)
    if detail == 0:
        g = zg((u0 + u1) / 2); wall(m, fr, u0, u1, g - foot, g + (high if h == high else (low + high) / 2 + 0.25), c); return
    for i in range(n):  # pieces that follow the ground
        a, b = u0 + s * i, u0 + s * (i + 1); g = min(zg(a), zg(b)); z = (zg(a) + zg(b)) / 2 + h
        wall(m, fr, a, b, g - foot, z, c); m.quad(c, P(a, 0, z), P(b, 0, z), P(b, -t, z), P(a, -t, z)); m.quad(c, P(b, -t, g - foot), P(a, -t, g - foot), P(a, -t, z), P(b, -t, z))
        if style in ('wall', 'hedge'): style == 'wall' and detail > 1 and block(m, fr, a, b, z, z + 0.1, pc, 0.06, -t - 0.06, faces='f+b'); continue
        zt = (zg(a) + zg(b)) / 2 + high
        if style == 'rings':
            k = max(1, round(s / 0.9))
            if detail < 2: wall(m, fr, a, b, z, zt, c, -0.1); continue
            for j in range(k):
                u = a + s * (j + 0.5) / k; r = (zt - z) / 2; A = [(math.cos(math.pi * q / 4), math.sin(math.pi * q / 4)) for q in range(8)]
                for (p, q), (p2, q2) in zip(A, A[1:] + A[:1]): m.quad(c, P(u + p * r * 0.72, -0.08, z + r + q * r * 0.72), P(u + p * r, -0.08, z + r + q * r), P(u + p2 * r, -0.08, z + r + q2 * r), P(u + p2 * r * 0.72, -0.08, z + r + q2 * r * 0.72))
            continue
        for q in (z + 0.12, zt - 0.06): block(m, fr, a, b, q - 0.05, q + 0.04, rail_c, -t / 2 + 0.03, -t / 2 - 0.03, faces='f+')
        if detail > 1:
            with m.fine():
                k = max(1, round(s / step))
                for j in range(k): u = a + s * (j + 0.5) / k; wall(m, fr, u - 0.03, u + 0.03, z, zt, rail_c, -t / 2 + 0.02)
        k = max(1, round(s / post)) if detail > 1 else 1
        for j in range(k): u = a + s * j / k; block(m, fr, u, u + 0.32, z - h * 0.4, zt + 0.08, pc, 0.05, -t - 0.05, faces='f+lr')
def gate_slab(m, k, fr, w, h, c, post_c, thick=1.0, depth=3.2, name=None, name_c='#c9a84e', side=2.2, g=0.0, dig=0.4):
    """Type A: two square pillars under a wide board. w: clear width between the pillars, h: under the board"""
    a, b = fr.L / 2 - w / 2, fr.L / 2 + w / 2
    for p, q in ((a - 1.1, a), (b, b + 1.1)): block(m, fr, p, q, g - dig, g + h, post_c, 0.55, -0.55, faces='flrb'); k and k.solid([fr.at(p, -0.55)[:2], fr.at(q, -0.55)[:2], fr.at(q, 0.55)[:2], fr.at(p, 0.55)[:2]], h)
    block(m, fr, a - side, b + side, g + h, g + h + thick, c, depth / 2, -depth / 2, faces='flr+-b')
    if name and k: s = min(thick * 0.6, (w + 1.0) / len(name) / 1.12); k.text(name, fr, fr.L / 2, g + h + (thick - s) / 2, s, name_c, v=depth / 2 + 0.06)
def arch(m, fr, w, h, c, g=0.0, n=12, thin=False, over=4.4, t=0.75, d=0.35, dig=0.4):
    """a parabola over the gate, h high, standing over metres outside the opening, its feet going dig down; thin: only its front and back"""
    P = lambda a, top: [(fr.L / 2 + a * (2 * i / n - 1), g + top * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]; O, I = P(w / 2 + over, h), P(w / 2 + over - t, h - t)
    for (p, q), (r, s) in zip(zip(O, O[1:]), zip(I, I[1:])):
        A = lambda e, v: fr.at(e[0], v, e[1]); m.quad(c, A(r, d), A(s, d), A(q, d), A(p, d)); m.quad(c, A(s, -d), A(r, -d), A(p, -d), A(q, -d))
        if not thin: m.quad(c, A(p, d), A(q, d), A(q, -d), A(p, -d)); m.quad(c, A(s, d), A(r, d), A(r, -d), A(s, -d))
    for e in (-1, 1): u = fr.L / 2 + e * (w / 2 + over - t / 2); block(m, fr, u - t / 2, u + t / 2, g - dig, g, c, d, -d, faces='flrb')
def gate_arch(m, k, fr, w, h, c, post_c, name=None, g=0.0, name_c='#4a4a48', dig=0.4):
    """Type R: a round arch over two pillars with a low beam that carries the name"""
    gate_slab(m, k, fr, w, 3.7, c, post_c, thick=0.8, depth=0.7, name=name, name_c=name_c, side=1.1, g=g, dig=dig); arch(m, fr, w, h, c, g, dig=dig)
    for e in (-1, 1): u = fr.L / 2 + e * (w / 2 + 4.0); k and k.solid([fr.at(u - 0.4, -0.35)[:2], fr.at(u + 0.4, -0.35)[:2], fr.at(u + 0.4, 0.35)[:2], fr.at(u - 0.4, 0.35)[:2]], 3.0)
def gate_wall(m, k, fr, w, c, post_c, name=None, left=True, wl=7.0, wh=2.3, g=0.0, name_c='#c9a84e', dig=0.4):
    """Type B: a wall with the name beside an opening whose sliding gate stands folded behind it"""
    a, b = fr.L / 2 - w / 2, fr.L / 2 + w / 2; p, q = (a - wl, a) if left else (b, b + wl); block(m, fr, p, q, g - dig, g + wh, post_c, 0.3, -0.3, faces='flr+b'); block(m, fr, p - 0.1, q + 0.1, g + wh, g + wh + 0.14, c, 0.42, -0.42, faces='flr+-b')
    k and k.solid([fr.at(p, -0.3)[:2], fr.at(q, -0.3)[:2], fr.at(q, 0.3)[:2], fr.at(p, 0.3)[:2]], wh); e, f = (b, b + 0.9) if left else (a - 0.9, a); block(m, fr, e, f, g - dig, g + wh, post_c, 0.45, -0.45, faces='flr+b'); k and k.solid([fr.at(e, -0.45)[:2], fr.at(f, -0.45)[:2], fr.at(f, 0.45)[:2], fr.at(e, 0.45)[:2]], wh)
    for i in range(6): u = p + 0.35 + 0.28 * i if not left else q - 0.35 - 0.28 * i; block(m, fr, u - 0.09, u + 0.09, g + 0.05, g + 1.35, '#b9bdbe', -0.6, -1.0, faces='flr+b')  # the folded gate
    if name and k: s = min(0.75, (wl - 1.0) / len(name) / 1.12); k.text(name, fr, (p + q) / 2, g + wh * 0.5 - s * 0.35, s, name_c, v=0.36)
def gate_posts(m, k, fr, w, post_c, cap_c, h=2.8, s=0.9, name=None, leaf='#8f9698', g=0.0, name_c='#c9a84e', dig=0.4):
    """Type C: two pillars and an iron gate standing open"""
    a, b = fr.L / 2 - w / 2, fr.L / 2 + w / 2
    for p, q, d in ((a - s, a, 1), (b, b + s, -1)):
        block(m, fr, p, q, g - dig, g + h, post_c, s / 2, -s / 2, faces='flrb'); block(m, fr, p - 0.12, q + 0.12, g + h, g + h + 0.18, cap_c, s / 2 + 0.12, -s / 2 - 0.12, faces='flr+-b'); k and k.solid([fr.at(p, -s / 2)[:2], fr.at(q, -s / 2)[:2], fr.at(q, s / 2)[:2], fr.at(p, s / 2)[:2]], h)
        u = a if d > 0 else b; L = min(2.6, w / 2 - 0.2); P = lambda v, z: fr.at(u - d * 0.05, v, z)  # the leaf, folded back into the ground of the school
        for z0, z1 in ((0.15, 0.3), (1.0, 1.1), (1.75, 1.85)): m.quad(leaf, P(-s / 2, g + z0), P(-s / 2 - L, g + z0), P(-s / 2 - L, g + z1), P(-s / 2, g + z1))
        with m.fine():
            for i in range(9): v = -s / 2 - L * (i + 0.5) / 9; m.quad(leaf, P(v + 0.03, g + 0.15), P(v - 0.03, g + 0.15), P(v - 0.03, g + 1.85), P(v + 0.03, g + 1.85))
    if name and k: f = fr.sub(b, b + s, s / 2); k.text(name, f, s / 2, g + h - 0.25, min(0.42, (h - 0.6) / len(name) / 1.12), name_c, v=0.06, down=True)

# ---------- the ground itself
def drape(m, c, ring, z, up=0.08, holes=(), d=20.0):
    """a flat colour on the ground: triangles cut along the cells of the terrain model (20 m), so that no part of them sinks into it. z(x, y): height of the ground"""
    def clip(p, i, v, s):  # the part of polygon p with s * (coordinate i - v) >= 0
        o = []
        for a, b in zip(p, p[1:] + p[:1]):
            x, y = s * (a[i] - v), s * (b[i] - v)
            if x >= 0: o.append(a)
            if x * y < -1e-12: t = x / (x - y); o.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return o
    for t in tess(list(ring), [list(h) for h in holes]):
        t = list(t) if area(list(t)) > 0 else list(t)[::-1]; X, Y = [p[0] for p in t], [p[1] for p in t]
        for i in range(math.floor(min(X) / d - 0.5), math.ceil(max(X) / d - 0.5)):
            for j in range(math.floor(min(Y) / d - 0.5), math.ceil(max(Y) / d - 0.5)):
                x, y = (i + 0.5) * d, (j + 0.5) * d; q = t
                for a in ((0, x, 1), (0, x + d, -1), (1, y, 1), (1, y + d, -1)):
                    q = clip(q, *a)
                    if len(q) < 3: break
                if len(q) >= 3 and abs(area(q)) > 0.05: m.face(c, [(p[0], p[1], z(*p) + up) for p in q])
def line(m, c, pts, z, w=0.1, up=0.15, closed=False):
    """a painted line along points, w wide"""
    pts = list(pts)
    for a, b in zip(pts, pts[1:] + (pts[:1] if closed else [])):
        l = math.dist(a, b)
        if l < 0.05: continue
        nx, ny = (b[1] - a[1]) / l * w / 2, -(b[0] - a[0]) / l * w / 2; m.quad(c, *((x, y, z(x, y) + up) for x, y in ((a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny))))
def thin(ring, d, least=8):
    """fewer corners: those that move the line by less than d go, down to least"""
    r = list(ring); go = True
    while go and len(r) > least:
        go = False; k = min(range(len(r)), key=lambda i: seg_dist(*r[i], r[i - 1], r[(i + 1) % len(r)]))
        if seg_dist(*r[k], r[k - 1], r[(k + 1) % len(r)]) < d: r.pop(k); go = True
    return r
def track(m, ring, hole, z, c, field, lines=2, lanes=5.0):
    """a running track: the band between the outlines and the field in the middle"""
    a = thin(ring, 0.35); b = thin(hole, 0.35) if hole else None; drape(m, c, a, z, 0.08, [b] if b else ())
    if b:
        drape(m, field, b, z, 0.12)
        with m.fine():
            line(m, '#e6e4de', b, z, 0.12, closed=True)
            for i in range(lines): q = grow(b, lanes * (i + 1) / (lines + 1)); line(m, '#e6e4de', q, z, 0.1, closed=True)
def court(m, ring, z, c, kind='', line_c='#e6e4de', hoops=True):
    """a ball court: colour, its edge line, for basketball the two boards"""
    drape(m, c, ring, z, 0.13); q = grow(ring, -0.6)
    if len(ring) > 6 or abs(area(q)) < 40 or area(q) * area(list(ring)) < 0: return
    with m.fine(): line(m, line_c, q, z, 0.1, 0.16, closed=True)
    if len(ring) == 4:
        e = sorted((Frame(ring[i], ring[(i + 1) % 4]) for i in range(4)), key=lambda f: f.L)[:2]
        with m.fine(): s = [f.at(f.L / 2, -max(f_.L for f_ in e) * 0.93) for f in e]; mid = [((ring[i][0] + ring[(i + 1) % 4][0]) / 2, (ring[i][1] + ring[(i + 1) % 4][1]) / 2) for i in range(4)]; L = [math.dist(ring[i], ring[(i + 1) % 4]) for i in range(4)]; k = 0 if L[0] > L[1] else 1; line(m, line_c, [mid[k], mid[k + 2]], z, 0.1, 0.16)
        if hoops and 'basketball' in kind and max(L) < 36:
            for f in e:  # the board hangs in over the end line
                x, y, _ = f.at(f.L / 2, 0.3); g = z(x, y); m.box('#8d9296', x, y, g - 0.2, 0.18, 0.18, 3.5, f.yaw, faces='nesw'); b = f.sub(f.L / 2 - 0.9, f.L / 2 + 0.9, -0.9); wall(m, Frame(b.at(1.8), b.at(0)), 0, 1.8, g + 2.9, g + 3.95, '#dfe1e0'); wall(m, b, 0, 1.8, g + 2.9, g + 3.95, '#c9ccca'); block(m, f, f.L / 2 - 0.06, f.L / 2 + 0.06, g + 3.25, g + 3.4, '#8d9296', 0.3, -0.9, faces='+-lr')
def stage(m, ring, front, z, h, c, roof_c):
    """the stand beside the running track: a platform, a back wall, a flat roof on posts, open towards the field. front: number of the open wall"""
    r = list(ring); m.prism(c, grow(r, -0.2), z - 0.4, z + 1.0, top='#a8a49b'); m.prism(roof_c, r, z + h - 0.45, z + h, top=roof_c, under='#cfccc4'); n = len(r)
    for i in range(n):
        f = Frame(r[i], r[(i + 1) % n])
        if i == front:
            for u in (0.4, f.L / 2, f.L - 0.4): x, y, _ = f.at(u, -0.35); m.box(c, x, y, z + 0.9, 0.35, 0.35, h - 1.35, f.yaw, faces='nesw')
        else: wall(m, f, 0, f.L, z - 0.4, z + h - 0.4, c, -0.02)
def basin_ring(x, y, r, n=16): return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def planter(m, x, y, z, r, h, c, green, seg=16):
    """a round flower bed: kerb and a low dome of leaves"""
    m.lathe((c, c, '#7a7468'), x, y, [(r, z - 0.3), (r, z + h), (r - 0.3, z + h), (r - 0.3, z + h - 0.1)], seg); m.lathe(green, x, y, [(r - 0.3, z + h - 0.1), (r * 0.7, z + h + r * 0.16), (r * 0.35, z + h + r * 0.24), (0.0, z + h + r * 0.26)], seg)
def thin_open(pts, d):
    """thin() for an open line: its two ends stay"""
    r = list(pts)
    while len(r) > 2:
        k = min(range(1, len(r) - 1), key=lambda i: seg_dist(*r[i], r[i - 1], r[i + 1]))
        if seg_dist(*r[k], r[k - 1], r[k + 1]) >= d: break
        r.pop(k)
    return r
