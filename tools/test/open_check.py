"""What became of the open data of the streets when the map or its roads changed: every kind of thing in data/furniture.json, ground.bin and parking.json, before and after.

  python3 -I tools/test/open_check.py <data folder before> <data folder after> [width height]    width, height: the rectangle to compare in metres (5600 4200, the map until 2026-12)

A thing counts as kept if the same kind stands at the same decimetre. The parking spaces are compared one by one, and by the name of the street their row is filed under. Exit code 1: ground.bin or
parking.json does not fit its companion files. Both forms of ground.bin are read (decimetres in 16 bits until 2026-12, squares of 25.6 m since).
"""
import collections, json, struct, sys
A, B = sys.argv[1:3]; W, H = map(float, sys.argv[3:5]) if len(sys.argv) > 4 else (5600, 4200); C = collections.Counter
J = lambda d, n: json.load(open(f'{d}/{n}.json', encoding='utf8')); on = lambda q: 0 < q[0] < W * 10 and 0 < q[1] < H * 10

def ground(d):
    j = J(d, 'ground'); r = open(d + '/ground.bin', 'rb').read(); o, out = 0, []
    def col(t, n): nonlocal o; k = struct.calcsize(t) * n; o += k; return struct.unpack(f'<{n}{t}', r[o - k:o])
    if 'grid' not in j:
        for n, t in ((j['covers'], 'HHBBB'), (j['lamps'], 'HHBB')): o += o % 2; out.append(list(zip(*[col(q, n) for q in t])))
    else:
        cs, nx, ny, *y0 = j['grid']; y0 = round((y0 or [j.get('y0', 0)])[0] * 10); cs = round(cs * 10)
        for n, w in ((j['covers'], 3), (j['lamps'], 2)):
            M = col('B', (nx * ny + 7) // 8); full = [c for c in range(nx * ny) if M[c >> 3] >> (c & 7) & 1]; N = col('B', len(full)); assert sum(N) == n, 'ground.bin does not go with ground.json'
            at = [c for c, k in zip(full, N) for _ in range(k)]; V = [col('B', n) for _ in range(2 + w)]; out.append([(c // ny * cs + x, y0 + c % ny * cs + y, *z) for c, x, y, *z in zip(at, *V)])
    assert o == len(r), 'ground.bin has another length than ground.json says'
    return out
def spaces(d):
    p, R = J(d, 'parking'), J(d, 'taipei_osm')['roads']; assert p['roads'] == len(R), f"parking.json was made for {p['roads']} roads, taipei_osm.json has {len(R)}: run tools/prep_parking.py again"
    out = []
    for r, k, n, x0, y0, x1, y1, _ in p['rows']:
        assert R[r][5] == 0 and R[r][0] <= 5; out += [(round(x0 + (x1 - x0) * i / max(1, n - 1)), round(y0 + (y1 - y0) * i / max(1, n - 1)), k, R[r][1]) for i in range(n)]
    return out
def line(name, a, b, note=''):
    p, q = C(x for x in a if on(x)), C(x for x in b if on(x)); print(f'{name:28}{sum(p.values()):7}{sum(q.values()):9}{sum((p & q).values()):7}{sum((p - q).values()):7}{sum((q - p).values()):7}{len(b):9}  {note}')
print(f"{'in the old rectangle:':28}{'before':>7}{'after':>9}{'kept':>7}{'gone':>7}{'new':>7}{'whole map':>10}")
F, G = J(A, 'furniture'), J(B, 'furniture'); nm = lambda D, i: D['names'][i] if i >= 0 else ''
for k, t in (('sh', 'shelters'), ('pf', 'long shelters'), ('bp', 'stop poles'), ('cab', 'cabinets'), ('hyd', 'hydrants'), ('dk', 'rows of YouBike docks'), ('sg', 'listed signs'), ('sp', 'sign poles'), ('pl', 'signal poles'), ('mrt', 'station entrances'), ('bo', 'bollards'), ('bn', 'bins'),
             ('be', 'benches'), ('pb', 'post boxes'), ('cam', 'speed cameras'), ('ga', 'sign bridges')): line(t, [tuple(q[:2]) for q in F[k]], [tuple(q[:2]) for q in G[k]])
line('fences', [tuple(q) for q in F['fe']], [tuple(q) for q in G['fe']])
for D, n in ((F, 'before'), (G, 'after')): bad = [q for q in D['bp'] if q[2] >= len(D['names'])]; assert not bad, n
(c0, l0), (c1, l1) = ground(A), ground(B); line('covers', c0, c1, 'on a carriageway of the map; its roads decide'); line('street lamps', l0, l1)
P, Q = spaces(A), spaces(B)
for k, t in enumerate(('scooter spaces', 'car spaces', 'taxi spaces', 'delivery spaces')): line(t, [q[:2] for q in P if q[2] == k], [q[:2] for q in Q if q[2] == k])
s = {q[:3]: q[3] for q in Q}; both = [q for q in P if q[:3] in s]; print(f'parking spaces in both: {len(both)}, filed under a street of another name: {sum(s[q[:3]] != q[3] for q in both)}')
