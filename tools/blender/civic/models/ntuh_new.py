"""臺大醫院新館 (東址): two towers of 15 storeys with notched corners, all of brown tile with windows deep in square frames, on wings of five storeys. The masses are the
building parts of OpenStreetMap; which wall has which windows away from 中山南路 is an estimate. The scaffolding of 2022 to 2025 is left out."""
from ..core import Frame, block, grow, pierced, wall
from ..parts_service import masses, thin

def build(k, rec, o):
    TI, DK, GL, LO, RO, CA, LK = (k.v('colours.' + c) for c in ('tile', 'recess', 'glass', 'louvre', 'roof', 'canopy', 'link')); m, far = k.near, k.far; z0 = k.foot
    ht = k.v('heights'); top = lambda p: ht[str(p['levels']['v'])]; P = rec['parts']; canopy = 'w609907377'
    M = [(p['ring'], top(p), 0 if not p.get('roof_only') else ht['5']) for p in P if p['id'] != canopy]; ids = [p['id'] for p in P if p['id'] != canopy]; lev = [p['levels']['v'] for p in P if p['id'] != canopy]
    g0, fh = k.v('ground_storey'), k.v('storey'); rows = [g0 + fh * i for i in range(14)]; mech = 7

    front = lambda f: f.n[0] < -0.8  # towards 中山南路

    def tower(m_, f, a, b, deep):
        """a wall of the high towers: a frame about 6 m wide on every storey, two windows in it, one storey of louvres"""
        L = f.L; n = max(1, round((L - 1.5) / 7.6)) if L > 4.5 else 0; w = L / max(n, 1); hw = min(2.75, w / 2 - 0.8); Z = [(i, z + 0.95, z + 3.55) for i, z in enumerate(rows) if z + 0.5 > a and z + fh <= b]
        U = [w * (i + 0.5) for i in range(n)]
        if m_ is far:
            wall(far, f, 0, L, a, b, TI)
            if n and Z and deep and L > (6 if front(f) else 30): [wall(far, f, u - hw * 0.9, u + hw * 0.9, p + 0.3, q - 0.2, '#4f443a', 0.12) for u in (U if front(f) else []) for _, p, q in Z if n == 1]; front(f) and n > 1 and [wall(far, f, U[0] - hw, U[-1] + hw, p + 0.3, q - 0.2, '#5a4d40', 0.12) for _, p, q in Z]; front(f) or [wall(far, f, u - hw, u + hw, Z[0][1], Z[-1][2], '#7d6a52', 0.12) for u in U]
            return
        if not n: wall(m, f, 0, L, a, b, TI); return
        if deep:
            pierced(m, f, 0, L, a, b, [(u - hw, u + hw, p, q) for u in U for _, p, q in Z], TI, 0, 0.75)
            for u in U:
                if Z: wall(m, f, u - hw, u + hw, Z[0][1] - 0.2, Z[-1][2] + 0.2, DK, -0.75)
        else: wall(m, f, 0, L, a, b, TI)
        v = -0.68 if deep else 0.06
        for u in U:
            for i, p, q in Z:
                if i == mech: wall(m, f, u - hw + 0.15, u + hw - 0.15, p + 0.1, q - 0.1, LO, v); continue
                if not deep: wall(m, f, u - hw * 0.8, u + hw * 0.8, p + 0.45, q - 0.35, GL, 0.06); continue  # away from the roads one strip for the two windows
                for s in (-1, 1): c = u + s * hw * 0.52; wall(m, f, c - 0.75, c + 0.75, p + 0.45, q - 0.35, GL, v + 0.05)
                if deep: block(m, f, u - 0.28, u + 0.28, p, q, TI, -0.2, -0.75, faces='f')
        if front(f) and L > 12:  # the narrow upright slits beside the frames
            for i, p, q in Z: wall(m, f, 0.55, 0.85, p + 0.4, q - 0.2, GL, 0.05)
    def low(m_, f, a, b, lv):
        """the wings: strips of windows"""
        wall(m_, f, 0, f.L, a, b, TI)
        if f.L < 6 or b - a < 3: return
        n = max(1, round((b - a) / 5.2)); h = (b - a) / n
        for i in range(n):
            if m_ is far:
                if f.L > 40 and i % 2: wall(far, f, 1.2, f.L - 1.2, a + h * i + 1.3, a + h * i + 3.4, '#6b5a46', 0.05)
                continue
            wall(m, f, 1.0, f.L - 1.0, a + h * i + 1.1, a + h * i + 3.5, DK, 0.05); c = max(1, round((f.L - 2) / 3.6)); w = (f.L - 2) / c; [wall(m, f, 1 + w * (j + 0.5) - 1.05, 1 + w * (j + 0.5) + 1.05, a + h * i + 1.4, a + h * i + 3.2, GL, 0.1) for j in range(c)]
    keep = [i for i, p in enumerate(lev) if (p == 5 or p >= 15) and ids[i] not in ('w609907351', 'w609907353', 'w609907370', 'w609907404', 'w609907403', 'w609907384', 'w609907382') and M[i][2] == 0]  # from afar the low bits and the roof houses are left out
    for g, i, f, a, b in [(m, *q[:4]) for q in masses(M, 1.5)] + [(far, keep[q[0]], *q[1:4]) for q in masses([M[i] for i in keep], 1.5)]:
        a = z0 if a <= 0 else a; north = f.n[1] > 0.8 and f.at(f.L / 2)[1] > 4035; south = f.n[1] < -0.8 and f.at(f.L / 2)[1] < 3925 and f.at(f.L / 2)[0] < 3412
        if ids[i] == 'w609907375':  # the dark link between the towers
            wall(g, f, 0, f.L, a, b, LK); [wall(m, f, 0.2, f.L - 0.2, z, z + 0.5, TI, 0.06) for z in rows if g is m and a < z < b - 1]; continue
        if lev[i] >= 15: tower(g, f, a, b, front(f) or north or south) if g is m or f.L > 5 else wall(far, f, 0, f.L, a, b, TI)
        else: low(g, f, a, b, lev[i])
    for i, ((r, h, _), l) in enumerate(zip(M, lev)):
        for g in (m, far) if i in keep else (m,): g.polygon(RO, thin(r, 0.4 if g is m else 3.0), h - (0.9 if l >= 15 and g is m else 0.0))
        if l >= 15:  # a parapet seen from inside only from high up: two faces are enough
            q = [tuple(p) for p in thin(r, 0.4)]
            for p, s in zip(q, q[1:] + q[:1]): m.quad(TI, (*s, h - 0.9), (*p, h - 0.9), (*p, h), (*s, h))
    # the entrance between the towers: a wide pale canopy cars drive under, glass doors, the name in gold (written from right to left)
    c = next(p for p in P if p['id'] == canopy); e = o.parts[c['id']]; F = Frame(e[-1], e[0]) if False else None; r = thin(e, 0.6); f = max((Frame(p, q) for p, q in zip(r, r[1:] + r[:1]) if (q[1] - p[1]) < 0 and q[0] - p[0] < 6), key=lambda q: q.L); D = max(-f.uv(*p)[1] for p in r); z = 5.6
    for g in (m, far): block(g, f, 0, f.L, z, z + 1.7, CA, 0.0, -D, faces='flr+-')
    wall(m, f, 0.3, f.L - 0.3, z + 0.1, z + 0.35, DK, 0.05)
    for u in (1.2, f.L / 2 - 3.4, f.L / 2 + 3.4, f.L - 1.2): x, y, _ = f.at(u, -1.2); m.cyl(CA, x, y, z0, 0.42, z - z0, 10, cap=False)
    b = next(p for p in P if p['id'] == 'w609907376'); d = f.sub(0, None, -D + 0.0); t = rec['text'][0]['v']
    wall(m, d, 0.4, d.L - 0.4, z0, z, TI, 0.08); wall(m, d, 2.2, d.L - 2.2, 0.15, 3.3, k.v('colours.door'), 0.14); k.text(t, d, d.L / 2, 3.75, 0.85, v=0.2, gap=0.25)
    with m.fine(): [wall(m, d, 2.2 + (d.L - 4.4) * i / 5 - 0.05, 2.2 + (d.L - 4.4) * i / 5 + 0.05, 0.15, 3.3, '#c9ccca', 0.2) for i in range(6)]
    # machine houses on the roofs
    for g in (m, far):
        for q in ('w609907405', 'w609907386'): s = o.parts[q]; g.prism(TI, grow(s, -3.0), ht['16'] - 1, ht['16'] + 3.6, top=RO)
