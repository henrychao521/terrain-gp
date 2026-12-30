"""Fill the open ramps of road underpasses in the ground of the enlarged part of the map.

  python3 tools/fill_underpass.py [--write]

The game has no tunnels, but the 20 m ground model holds the trenches their ramps run in (辛亥路車行地下道: 6 m deep, 20 to 40 m wide), so the street beside them
fell into a pit. Cells within 45 m of a way named 地下道 or 隧道 that lie more than 1 m under the ground around (median of the cells 60 to 140 m away) are set to that
ground. Cells that touch the map as it was before 2026-12-30 (X < 5600 and Y < 4200) stay as they are. Run after tools/prep_area_base.py and tools/prep_taipei_osm.py.
"""
import base64, json, math, statistics, struct, sys
T = json.load(open('data/taipei.json')); O = json.load(open('data/taipei_osm.json')); n, m, D, zo = T['nx'], T['ny'], T['d'], T['zo']
raw = base64.b64decode(T['z']); Z = list(struct.unpack(f'<{n * m}H', raw)); mask = base64.b64decode(T['mask']); src = Z[:]
near = {}
for r in O['roads']:
    if '地下道' not in r[1] and '隧道' not in r[1]: continue
    p = [(r[k] / 10, r[k + 1] / 10) for k in range(6, len(r) - 1, 2)]
    for a, b in zip(p, p[1:]):
        q = max(1, math.ceil(math.dist(a, b) / 5))
        for t in range(q + 1):
            x, y = a[0] + (b[0] - a[0]) * t / q, a[1] + (b[1] - a[1]) * t / q; ci, cj = int(x // D), int(y // D)
            for j in range(cj - 3, cj + 4):
                for i in range(ci - 3, ci + 4):
                    if 0 <= i < n and 0 <= j < m and math.hypot(i * D + 10 - x, j * D + 10 - y) < 45 and not (i < 281 and j < 211): near[(i, j)] = r[1]
out = {}
for (i, j), name in near.items():
    if mask[j * n + i] != 1: continue
    ring = [src[b * n + a] for b in range(max(0, j - 7), min(m, j + 8)) for a in range(max(0, i - 7), min(n, i + 8)) if 60 <= math.hypot(a - i, b - j) * D <= 140 and (a, b) not in near]
    if len(ring) < 20: continue
    g = statistics.median(ring); spread = statistics.quantiles(ring, n=10); spread = spread[-1] - spread[0]
    if spread > 600: print('hilly, left', name, i * D + 10, j * D + 10, spread / 100) if src[j * n + i] < g - 100 else None; continue
    if src[j * n + i] < g - 100: Z[j * n + i] = round(g); out.setdefault(name, []).append((i * D + 10, j * D + 10, round((g - src[j * n + i]) / 100, 1)))
for k, v in out.items(): print(k, len(v), 'cells, deepest', max(q[2] for q in v), v[:4])
if '--write' in sys.argv: T['z'] = base64.b64encode(struct.pack(f'<{n * m}H', *Z)).decode(); json.dump(T, open('data/taipei.json', 'w'), ensure_ascii=False, separators=(',', ':'))
