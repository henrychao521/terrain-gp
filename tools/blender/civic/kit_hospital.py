"""Hospitals: blocks with the street fronts read off photographs (data/civic/hospitals.json), a canopy that cars drive under, the great slanting wall over the drive of
Ren'ai hospital, lattice frames on a roof. No emblems; the red sign of an emergency department only where a photograph shows it (none did)."""
from .core import Frame, block
from .parts_service import drop_off, service_block

def build(k, rec, o):
    service_block(k, rec); m, far = k.near, k.far; C = lambda c: k.v('colours.' + c)
    for q in rec.get('drives', []): f = Frame(*q['line']); a, b, z, d, t, n = q['v']; [drop_off(g, f, a, b, k.foot, z, d, C(q.get('c', 'canopy')), thick=t, posts=n if g is m else 0, under='#8f8e8a') for g in (m, far)]
    for q in rec.get('sails', []):  # a slab of wall that leans out over the drive: foot and head at either end, given as distances from the front
        f = Frame(*q['line']); a, b, z0, z1, va, vb, lean = q['v']; P = f.at; c = C(q.get('c', 'wall'))
        for g in (m, far):
            A, B, D, E = P(a, va, z0), P(b, vb, z0), P(b, vb + lean, z1), P(a, va + lean, z1); g.quad(c, A, B, D, E); g.quad(c, P(b, vb, z0), P(b, 0, z0), P(b, 0, z1), D); g.quad(c, P(a, 0, z0), A, E, P(a, 0, z1)); g.quad(c, E, D, P(b, 0, z1), P(a, 0, z1)); g.quad('#8f8e8a', P(b, vb, z0), P(a, va, z0), P(a, 0, z0), P(b, 0, z0))
        for s, u, z, h in q['names']['v']: d = lean * (z + h - z0) / (z1 - z0); t = Frame(P(a, va + d), P(b, vb + d)); k.text(s, t, t.L * u, z, h, c=C('letters'), v=0.08)  # each line at the wall's own lean, or the letters float and throw a second name as shadow
        with m.fine():
            for w in q['joints']['v']: s = (w - z0) / (z1 - z0); g = Frame(P(a, va + lean * s), P(b, vb + lean * s)); block(m, g, 0, g.L, w - 0.03, w + 0.03, C('joint'), 0.05, faces='f')
    for q in rec.get('crowns', []):  # an open frame of bars over the middle of a front
        f = Frame(*q['line']); a, b, z0, z1, v, d, nx, nz = q['v']; w = 0.18
        for i in range(nx + 1): u = a + (b - a) * i / nx; block(m, f, u - w / 2, u + w / 2, z0, z1, C('lattice'), v, v - w, faces='flr')
        for j in range(nz + 1): z = z0 + (z1 - z0 - w) * j / nz; block(m, f, a, b, z, z + w, C('lattice'), v + 0.06, v - w, faces='f+-'); [block(m, Frame(f.at(s, v), f.at(s, v - d)) if s == b else Frame(f.at(s, v - d), f.at(s, v)), 0, d, z, z + w, C('lattice'), 0.0, -w, faces='f+-') for s in (a, b)]
        block(far, f, a, b, z1 - 0.8, z1, C('lattice'), v, v - 0.3, faces='fb+-')
