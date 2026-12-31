"""臺北市議會: a square block of pale granite, ribbons of glass to the south, deep square windows to the east and west, beams across the recess to the north, and in
front of the south side a big round drum with an overhanging ring, a strip of blue glass and the name on its curved wall. Flags are left out.
Local coordinates e, n: east and north of the middle of the outline, turned by the axis."""
import math
from ..core import Frame, block, ccw, grow, wall
from ..parts_office import mix, relief

def build(k, rec, o):
    X, Y, deg = k.v('axis'); co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg)); at = lambda e, n: (X + e * co - n * si, Y + e * si + n * co); R = lambda a, b: Frame(at(*a), at(*b)); ring = lambda q: ccw([at(*p) for p in q])
    S, ST, G, D, RF, BA, SH = (k.v('colours.' + c) for c in ('stone', 'stripe', 'glass', 'dark', 'roof', 'bar', 'shade')); m, far = k.near, k.far; H, HT, HP = k.v('eave'), k.v('top'), k.v('plant_height'); z0 = k.foot; fl = H / k.v('storeys'); zl = lambda i: fl * i

    def stripes(fr, a, b, v=0.06):  # a darker course of stone at every storey
        for i in range(1, 10): wall(m, fr, a, b, zl(i) + 0.4, zl(i) + 1.45, ST, v)
    def deep(fr, a, b, n):
        """the framed windows of the east and west sides: 8 storeys from the second floor up"""
        lo, hi = zl(1) + 0.3, zl(9) + 0.35; relief(m, fr, a, b, lo, hi, 8, n, S, D, 0.35, 0.35, 0.75, 1.1, lead=0.0, pv=0.0); wall(m, fr, a, b, z0, lo, S); wall(m, fr, a, b, hi, H, S)
        with m.fine():
            for i in range(8):
                z = lo + (hi - lo) * i / 8; wall(m, fr, a, b, z + 1.2, z + 1.3, BA, -1.05)
                for j in range(n): u = a + (b - a) * (j + 0.5) / n; wall(m, fr, u - 0.05, u + 0.05, z + 0.35, z + 3.2, BA, -1.04)
        for i in range(8): z = lo + (hi - lo) * i / 8; wall(far, fr, a, b, z + 0.4, z + 3.2, mix(D, S, 0.28), 0.05)
    for s in (1, -1):  # the east and the west side
        fr = R((25.1, -26.5), (25.1, 39.3)) if s == 1 else R((-25.1, 39.3), (-25.1, -26.5)); L = fr.L; U = (lambda a, b: (a, b)) if s == 1 else (lambda a, b: (L - b, L - a)); wall(far, fr, 0, L, z0, H, S)
        n2, n5 = k.v('east_bays'); w = 4.15; A, B = U(6.0, 6.0 + n2 * w), U(L - 9.5 - n5 * w, L - 9.5)
        for q, n in ((A, n2), (B, n5)): deep(fr, *q, n)
        for a, b in ((0, min(A[0], B[0])), (min(A[1], B[1]), max(A[0], B[0])), (max(A[1], B[1]), L)): wall(m, fr, a, b, z0, H, S); stripes(fr, a, b)
        e = A[0] - 1.6 if s == 1 else A[1] + 1.0; [wall(m, fr, e, e + 0.6, zl(i) + 0.7, zl(i) + 2.9, D, 0.09) for i in range(1, 9)]  # the narrow slit beside the two bays

    # ---------- the south side over the drum: two long ribbons of glass, three more set back below
    hf = k.v('south.half'); fr = R((-25.1, -26.5), (25.1, -26.5)); M = fr.L / 2; a, b = M - hf, M + hf; wall(far, fr, 0, fr.L, z0, H, S); y5 = zl(5) + 0.6
    for u0, u1 in ((0, a), (b, fr.L)): wall(m, fr, u0, u1, z0, H, S); stripes(fr, u0, u1)
    wall(m, fr, a, b, zl(9) + 0.45, H, S)
    for i in (7, 8): z = zl(i) + 0.95; wall(m, fr, a, b, z, z + 2.35, G, -0.5); wall(far, fr, a, b, z, z + 2.35, G, 0.05); block(m, fr, a, b, zl(i) - 0.28 if i == 8 else zl(7) - 0.3, z, S, 0.0, -0.5, faces='f+-'); [wall(m, fr, a + (b - a) * j / 16 - 0.05, a + (b - a) * j / 16 + 0.05, z, z + 2.35, D, -0.44) for j in range(1, 16)]
    m.quad(S, fr.at(a, -0.5, zl(9) + 0.45), fr.at(b, -0.5, zl(9) + 0.45), fr.at(b, 0, zl(9) + 0.45), fr.at(a, 0, zl(9) + 0.45)); rc = 4.5
    for u, t in ((a, 0), (b, 1)): q = [fr.at(u, 0, 0)[:2], fr.at(u, -rc, 0)[:2]]; g = Frame(*(q if t == 0 else q[::-1])); wall(m, g, 0, g.L, 14.5, zl(9) + 0.45, S)  # sides of the recess
    lo = zl(4) - 0.4; wall(m, fr, a, b, 14.5, zl(7) - 0.3, D, -rc); m.quad(S, fr.at(a, -rc, zl(7) - 0.3), fr.at(b, -rc, zl(7) - 0.3), fr.at(b, 0, zl(7) - 0.3), fr.at(a, 0, zl(7) - 0.3)); wall(far, fr, a + 3, b - 3, lo + 1.5, zl(7) - 0.3, mix(D, S, 0.35), 0.05)
    for i in (4, 5, 6): block(m, fr, a, b, zl(i) - 0.3, zl(i) + 0.95, S, -rc + 1.2, -rc, faces='f+-')
    for u in (a + 1.4, b - 1.4): x, y, _ = fr.at(u, -1.6); m.cyl(S, x, y, 14.5, 0.8, zl(7) - 0.3 - 14.5, 10, cap=False)

    # ---------- the north side: two blocks standing out, beams across the recess between them, the windows far behind
    for e0, e1 in ((-25.1, -12.4), (12.3, 25.1)):
        fr = R((e1, 43.1), (e0, 43.1)); [wall(q, fr, 0, fr.L, z0, H, S) for q in (m, far)]; stripes(fr, 0, fr.L); u = 2.2 if e0 > 0 else fr.L - 2.2; u = fr.L - u; [wall(m, fr, u - 0.3, u + 0.3, zl(i) + 0.8, zl(i) + 2.9, D, 0.09) for i in range(1, 9)]
        for p, q in (((e1, 39.3), (e1, 43.1)), ((e0, 43.1), (e0, 39.3))):
            g = R(p, q); deepen = (e1 if p[0] == e1 else e0) in (-12.4, 12.3); g = g if not deepen else (R((e1, 33.0), (e1, 43.1)) if p[0] == e1 else R((e0, 43.1), (e0, 33.0))); [wall(t, g, 0, g.L, z0, H, S) for t in (m, far)]; stripes(g, 0, g.L)
    fr = R((12.3, 39.3), (-12.4, 39.3)); L = fr.L; bk = -6.3; wall(m, fr, 0, L, z0, H, S, bk); wall(far, fr, 0, L, z0, H, mix(D, S, 0.45), -3.0)
    for i in range(1, 10):
        if i < 9: wall(m, fr, 0.8, L - 0.8, zl(i) + 1.0, zl(i) + 3.0, D, bk + 0.06); [wall(m, fr, u - 0.45, u + 0.45, zl(i) + 0.9, zl(i) + 3.1, S, bk + 0.12) for u in (L * 0.3, L * 0.7)]
        z = zl(i + 1) - 0.9 if i < 9 else H - 2.1; block(m, fr, 0, L, z, z + 0.9, S, 0.0, -0.6, faces='f+-b'); wall(far, fr, 0, L, z, z + 0.9, S, 0.0)
        for u in (L * 0.3, L * 0.7): block(m, fr, u - 0.25, u + 0.25, z + 0.1, z + 0.8, S, -0.6, bk, faces='lr-+')
    block(m, fr, 0, L, zl(1) - 0.4, zl(1) + 0.2, S, 0.0, bk, faces='f+-'); wall(m, fr, 0, L, z0, zl(1) - 0.4, S, -0.05)

    # ---------- roof, plant, towers
    roof = ring([(-25.1, -26.5), (25.1, -26.5), (25.0, 43.1), (12.3, 43.1), (12.3, 33.0), (-12.4, 33.0), (-12.4, 43.1), (-25.2, 43.1)])
    for q in (m, far): q.polygon(RF, roof, H - 0.05)
    for e0, e1 in ((14.3, 21.2), (-21.6, -14.7)):
        for q, i in ((m, 0), (far, 0.2)): q.prism(S, ring([(e0 + i, -7.3), (e1 - i, -7.3), (e1 - i, 7.4), (e0 + i, 7.4)]), H - 0.05, HP, top=RF)
        m.prism('#b9bcbb', ring([(e0 - 0.6, -6.5), (e1 + 0.6, -6.5), (e1 + 0.6, 5.5), (e0 - 0.6, 5.5)]), HP + 0.4, HT, top='#8d9090')
    for i in range(3): x, y = at(3.0 + 3.6 * i, 28.0); m.cyl('#d4d6d5', x, y, H, 1.5, 2.4, 10, 1.2)

    # ---------- the drum
    r = k.v('drum.radius'); cx, cy = at(0, k.v('drum.centre')); T, rf, gf, wf = (k.v('drum.' + c) for c in ('top', 'ring_foot', 'glass_foot', 'wall_foot')); ax = math.radians(deg - 90); half = math.radians(98); hw, dt = k.v('doorway.half'), k.v('doorway.top'); da = math.asin(hw / r)
    P = lambda a, q: (cx + q * math.cos(a), cy + q * math.sin(a)); seg = lambda n, a0, a1: [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    for q, n in ((m, 36), (far, 10)):
        i = 0.0 if q is m else 0.35
        q.lathe((S, ST, S, S), cx, cy, [(r - 0.9 - i, rf), (r - i, rf), (r - i, rf + 0.9), (r - i, T), (r - 0.7 - i, T)], n, ax - half, ax + half) if q is m else q.lathe((S, S), cx, cy, [(r - i, rf), (r - i, T), (r - 0.7, T)], n, ax - half, ax + half)
        q.lathe(G, cx, cy, [(r - 0.9 - i, gf), (r - 0.9 - i, rf)], n, ax - half, ax + half); q.lathe(S, cx, cy, [(r - 0.45 - i, dt), (r - 0.45 - i, gf), (r - 0.9 - i, gf)], n, ax - half, ax + half)
        for a0, a1 in ((ax - half, ax - da), (ax + da, ax + half)): q.lathe((S, SH), cx, cy, [(r - 0.45 - i, wf), (r - 0.45 - i, dt)][:2], n // 3 or 3, a0, a1)
        a = seg(n, ax - half, ax + half); q.face(RF, [(*P(t, r - 0.7), T - 0.1) for t in a])
    a = seg(16, ax - half, ax + half); m.face(SH, [(*P(t, r - 0.45), wf) for t in a][::-1]); m.lathe('#8e8d88', cx, cy, [(r - 3.2, z0), (r - 3.2, wf)], 20, ax - half, ax + half); far.lathe('#8e8d88', cx, cy, [(r - 3.2, z0), (r - 3.2, wf)], 8, ax - half, ax + half)
    for t in (-88, -62, -38, 38, 62, 88): m.cyl(S, *P(ax + math.radians(t), r - 1.4), z0, 0.55, wf - z0, 8, cap=False)
    # the doorway: a deep recess under the name with two round columns
    f = Frame(P(ax - da, r - 0.45), P(ax + da, r - 0.45)); dp = 5.5; wall(m, f, 0, f.L, z0, dt, D, -dp); [wall(m, f, f.L * (0.5 + 0.09 * i) - 0.06, f.L * (0.5 + 0.09 * i) + 0.06, 0.2, dt - 0.4, BA, -dp + 0.06) for i in range(-5, 6)]; wall(far, f, 0, f.L, z0, dt, SH, 0.0); wall(m, f, 0, f.L, z0, 0.6, '#b4b2ac', 0.2); m.quad('#a9a7a1', f.at(0, 0.2, 0.6), f.at(f.L, 0.2, 0.6), f.at(f.L, -dp, 0.6), f.at(0, -dp, 0.6))
    for u in (0, f.L): g = f.side(u, -dp, 0); g = Frame(f.at(u, 0, 0), f.at(u, -dp, 0)) if u == 0 else Frame(f.at(u, -dp, 0), f.at(u, 0, 0)); wall(m, g, 0, g.L, z0, dt, S)
    m.face(SH, [f.at(0, -dp, dt), f.at(f.L, -dp, dt)] + [(*P(t, r - 0.45), dt) for t in seg(10, ax - da, ax + da)][::-1])
    m.lathe(S, cx, cy, [(r - 0.45, dt - 0.35), (r + 0.25, dt - 0.35), (r + 0.25, dt + 0.05), (r - 0.45, dt + 0.05)], 12, ax - da * 1.05, ax + da * 1.05)
    for u in (f.L * 0.15, f.L * 0.85): x, y, _ = f.at(u, 0.3); m.cyl(S, x, y, z0, k.v('doorway.column') / 2, dt - z0 - 0.3, 14, cap=False)
    for i, ch in enumerate('會議市北臺'):  # each letter square to the curved wall
        t = ax + (i - 2) * 0.142; g = Frame(P(t - 0.05, r - 0.42), P(t + 0.05, r - 0.42)); k_text(k, ch, g, dt + 1.1, 1.75)
    dr, dh = k.v('dome.radius'), k.v('dome.height'); x, y = at(0, k.v('drum.centre') - 1.5); pr = [(dr * math.cos(t), T - 0.1 + 0.5 + dh * math.sin(t)) for t in seg(4, 0, math.pi / 2)]; m.lathe(S, x, y, [(dr + 0.4, T - 0.1), (dr + 0.4, T + 0.4), (dr, T + 0.4)], 20); m.lathe(k.v('colours.dome'), x, y, pr, 20); far.lathe(k.v('colours.dome'), x, y, [pr[0], pr[2], pr[4]], 8)
    with m.fine():
        for i in range(10):  # the ribs of the dome
            t = 2 * math.pi * i / 10; g = lambda q, z, w: (x + (q + 0.05) * math.cos(t) - w * math.sin(t), y + (q + 0.05) * math.sin(t) + w * math.cos(t), z + 0.05)
            for (q0, h0), (q1, h1) in zip(pr, pr[1:]): m.quad(BA, g(q0, h0, -0.09), g(q0, h0, 0.09), g(q1, h1, 0.09), g(q1, h1, -0.09))
    for i in range(15): t = ax + math.radians(-32 + 64 * i / 14); m.lathe(k.v('colours.hedge'), *P(t, r + 3.2), [(0.9, z0), (1.25, 1.1), (0.75, 2.6), (0.0, 3.5 + 0.5 * k.pick(10, f'h{i}') / 10)], 5)  # the junipers in front of the door

def k_text(k, ch, fr, z, h):
    """one letter of the name out of the approved list"""
    from ..core import TEXT
    assert any(ch in q['v'] for q in k.rec['text'])
    if not k.glyphs: return
    a, b, e, f = k.glyphs[ch]; u = fr.L / 2
    with k.near.using(TEXT): k.near.quad(k.v('colours.gold'), fr.at(u - h / 2, 0.08, z), fr.at(u + h / 2, 0.08, z), fr.at(u + h / 2, 0.08, z + h), fr.at(u - h / 2, 0.08, z + h), [(a, b), (e, b), (e, f), (a, f)])
