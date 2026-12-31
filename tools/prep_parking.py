"""Pack Taipei City's kerbside parking spaces into data/parking.json, as rows along the game's streets.

  python3 -I tools/prep_parking.py park.zip [spaces of New Taipei, csv]   (again whenever data/taipei_osm.json changes: a row names its street by the number it has in that file)

Input: 臺北市路邊停車格位 (SHP, one polygon per space, monthly), 臺北市停車管理工程處, 政府資料開放授權條款第1版, data.gov.tw/dataset/128288:
  curl -L -o park.zip https://data.taipei/api/dataset/5a911ea5-1694-4301-808e-e1780d971611/resource/7e2f32a0-9201-4666-a0ed-11034e6c2b66/download
Only position, size and type of a space are read; the source also names the clerks who drew it, which must not get into the game.

New Taipei: 新北市路邊停車空位查詢, 新北市政府交通局, same licence, data.gov.tw/dataset/122901: one point per space with its kind, no outline. Which way a car stands is a
rule: across the street when the spaces of the row lie less than 3.6 m apart, else along it. Lists no scooter spaces to speak of (75 in the whole city).

Output rows: [road, kind, n, x0, y0, x1, y1, axis]: road = index into data/taipei_osm.json roads (rows beside no street of the game, mostly alleys it lacks, are left out); kind 0 scooter, 1 car,
2 taxi, 3 delivery; n spaces from centre (x0, y0) to centre (x1, y1) in dm, the frame of data/taipei_osm.json; axis = direction of a space's long
side, degrees 0..179 counterclockwise from east. Where a row really stands across the street is decided in the game, which knows the kerb (parking.js).
"""
import collections, csv, io, json, math, os, sys, zipfile
import shapefile
from shapely.geometry import Polygon
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from area import E0 as X0, N0, SX, SY, Y0
# pktype: 01 car, 02 scooter, 03 car (disabled), 04 scooter (disabled), 05 police, 07 loading, 08 taxi, 09/10 limited hours, 11/60 strip for scooters
# and bicycles, 14 police scooter, 19 scooter by hours, 22 scooters by day and cars by night, 131 shared scooters. 06 (coaches) and codes the source does not name (50, 55 …) are left out.
CAR, SCOOT, STRIP = {'01', '03', '05', '09', '10'}, {'02', '14', '19', '22', '131'}, {'11', '60'}

def read(fn):
    z = zipfile.ZipFile(fn); b = [n for n in z.namelist() if n.endswith('.shp')][0][:-4]
    r = shapefile.Reader(**{k: io.BytesIO(z.read(b + '.' + k)) for k in ('shp', 'dbf', 'shx')}, encoding='utf8', encodingErrors='replace'); out, left = [], collections.Counter()
    for s in r.iterShapes(bbox=[X0, N0 + Y0, X0 + SX, N0 + SY]):
        t = r.record(s.oid, fields=['pktype'])['pktype']; q = list(Polygon([(x - X0, y - N0) for x, y in s.points]).minimum_rotated_rectangle.exterior.coords)
        a, c = math.dist(q[0], q[1]), math.dist(q[1], q[2]); (p0, p1) = (q[0], q[1]) if a >= c else (q[1], q[2]); L, w = max(a, c), min(a, c); d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
        x, y = (q[0][0] + q[2][0]) / 2, (q[0][1] + q[2][1]) / 2
        if not (0 < x < SX and Y0 < y < SY): continue
        if t in SCOOT and L < 3 and .5 < w < 1.35: out.append((0, x, y, d, w))
        elif t == '04' and L < 3: out.append((0, x, y, d, w))
        elif t in STRIP and 1.4 < w < 2.4 and L > 1.4: # scooters side by side across the strip
            n = max(1, int(L / .8)); u = (-d[1], d[0]); out += [(0, x + d[0] * (i - (n - 1) / 2) * L / n, y + d[1] * (i - (n - 1) / 2) * L / n, u, L / n) for i in range(n)]
        elif t in CAR | {'07', '08'} and L > 4.2 and 1.6 < w < 3.7:
            n = max(1, round(L / 5.5)) if L > 8.5 else 1; out += [({'07': 3, '08': 2}.get(t, 1), x + d[0] * (i - (n - 1) / 2) * L / n, y + d[1] * (i - (n - 1) / 2) * L / n, d, w) for i in range(n)]
        else: left[t] += 1
    return out, left

NTPC = {'汽車停車位': 1, '汽車身心障礙專用': 1, '裝卸貨專用停車位': 3}  # left out: 家長接送區, 時段性禁停停車位, 大型車停車位
def ntpc(fn, roads):
    from pyproj import Transformer
    T = Transformer.from_crs(4326, 3826, always_xy=True); P, left = {}, collections.Counter(); C = 25; G = collections.defaultdict(set); out = []
    for r in csv.DictReader(open(fn, encoding='utf-8-sig')):
        try: x, y = T.transform(float(r['longitude']), float(r['latitude']))
        except ValueError: continue
        x -= X0; y -= N0
        if not (0 < x < SX and Y0 < y < SY): continue
        if r['name'] not in NTPC: left[r['name']] += 1; continue
        P[round(x, 1), round(y, 1)] = (NTPC[r['name']], x, y)
    P = list(P.values())
    for r in roads:
        if r[5] or r[0] > 5: continue
        p = r[6:]
        for i in range(0, len(p) - 3, 2):
            s = tuple(v / 10 for v in p[i:i + 4]); m = max(1, int(math.dist(s[:2], s[2:]) // 10))
            for q in range(m + 1): G[int((s[0] + (s[2] - s[0]) * q / m) // C), int((s[1] + (s[3] - s[1]) * q / m) // C)].add(s)
    for k, x, y in P:
        b, u = 12, None
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for ax, ay, bx, by in G[int(x // C) + i, int(y // C) + j]:
                    dx, dy = bx - ax, by - ay; l = math.hypot(dx, dy)
                    if l < .05: continue
                    f = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / l / l)); e = math.hypot(x - ax - dx * f, y - ay - dy * f)
                    if e < b: b, u = e, (dx / l, dy / l)
        if not u: left['no street within 12 m'] += 1; continue
        gap = min([math.hypot(a - x, c - y) for _, a, c in P if (a, c) != (x, y) and abs(a - x) < 8 and abs(c - y) < 8 and abs((a - x) * u[1] - (c - y) * u[0]) < 1.5] or [9])
        out.append((k, x, y, (-u[1], u[0]) if gap < 3.6 else u, 2.2))
    return out, left

def rows(S):
    """Chains of like spaces at an even pitch, on a straight line to within 0.15 m."""
    G = collections.defaultdict(list)
    for i, s in enumerate(S): G[int(s[1] // 7), int(s[2] // 7)].append(i)
    used, R = set(), []
    def step(i, u): # the next space from i along u
        k, x, y, d, w = S[i]; best, bd = None, 6.8 if k else 1.45
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for j in G[int(x // 7) + a, int(y // 7) + b]:
                    if j in used or j == i or S[j][0] != k: continue
                    dx, dy = S[j][1] - x, S[j][2] - y; f, t = dx * u[0] + dy * u[1], abs(dx * u[1] - dy * u[0]); c = abs(S[j][3][0] * d[0] + S[j][3][1] * d[1])
                    if .4 < f < bd and t < .15 * f + .05 and c > .98: best, bd = j, f
        return best
    for i in range(len(S)):
        if i in used: continue
        k, x, y, d, w = S[i]; best = [i]
        for u in ((-d[1], d[0]), d) if k else ((-d[1], d[0]),): # side by side; cars also nose to tail
            used.add(i); ch = [i]
            for v in (u, (-u[0], -u[1])):
                c = i; pit = None
                while True:
                    j = step(c, v)
                    if j is None: break
                    e = ch + [j] if v is u else [j] + ch; A, B = S[e[0]], S[e[-1]]; l = math.dist(A[1:3], B[1:3]) or 1; g = math.dist(S[c][1:3], S[j][1:3])
                    if pit and abs(g - pit) > .25 * pit: break
                    if any(abs((S[q][1] - A[1]) * (B[2] - A[2]) - (S[q][2] - A[2]) * (B[1] - A[1])) / l > .15 for q in e): break
                    pit = pit or g; ch = e; used.add(j); c = j
            for q in ch: used.discard(q)
            if len(ch) > len(best): best = ch
        used.update(best); R.append([S[q] for q in best])
    return R

def main():
    S, left = read(sys.argv[1]); R = rows(S); roads = json.load(open(os.path.join(HERE, '..', 'data', 'taipei_osm.json')))['roads']
    if len(sys.argv) > 2: N, l2 = ntpc(sys.argv[2], roads); R += rows(N); print('New Taipei: spaces', len(N), 'left out', dict(l2))
    C = 25; G = collections.defaultdict(set)
    for ri, r in enumerate(roads):
        c, name, one, ln, w, lay, *p = r
        if lay != 0 or c > 5: continue
        for i in range(0, len(p) - 3, 2):
            a = (p[i] / 10, p[i + 1] / 10); b = (p[i + 2] / 10, p[i + 3] / 10); m = max(1, int(math.dist(a, b) // 10))
            for q in range(m + 1): x, y = a[0] + (b[0] - a[0]) * q / m, a[1] + (b[1] - a[1]) * q / m; G[int(x // C), int(y // C)].add((ri, i))
    out, off = [], collections.Counter()
    for r in R:
        k = r[0][0]; A, B = r[0], r[-1]; x, y = (A[1] + B[1]) / 2, (A[2] + B[2]) / 2; d = A[3]; l = math.dist(A[1:3], B[1:3]); u = ((B[1] - A[1]) / l, (B[2] - A[2]) / l) if l > .3 else None; best, bs = -1, 1e9
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for ri, i in G[int(x // C) + a, int(y // C) + b]:
                    p = roads[ri][6:]; hw = roads[ri][4] / 20; q0 = (p[i] / 10, p[i + 1] / 10); q1 = (p[i + 2] / 10, p[i + 3] / 10); L = math.dist(q0, q1)
                    if L < .05: continue
                    tx, ty = (q1[0] - q0[0]) / L, (q1[1] - q0[1]) / L; f = (x - q0[0]) * tx + (y - q0[1]) * ty; t = abs((x - q0[0]) * ty - (y - q0[1]) * tx)
                    along = abs(u[0] * tx + u[1] * ty) if u else max(abs(d[0] * tx + d[1] * ty), abs(d[0] * ty - d[1] * tx))
                    if f < -3 or f > L + 3 or along < .94 or t > hw + 9: continue
                    s = abs(t - hw) + 3 * max(0, hw - 3.5 - t)
                    if s < bs: best, bs = ri, s
        off['row on a street' if best >= 0 else 'row without a street'] += len(r)
        if best >= 0: out.append([best, k, len(r)] + [round(v * 10) for v in (A[1], A[2], B[1], B[2])] + [round(math.degrees(math.atan2(d[1], d[0]))) % 180])
    out.sort(); fn = os.path.join(HERE, '..', 'data', 'parking.json')
    json.dump({'source': '臺北市路邊停車格位（臺北市停車管理工程處，政府資料開放授權條款第1版，data.gov.tw/dataset/128288）；新北市路邊停車空位查詢（新北市政府交通局，同授權，data.gov.tw/dataset/122901），停放方向為推測', 'roads': len(roads), 'rows': out}, open(fn, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('spaces', len(S), collections.Counter(s[0] for s in S), 'rows', len(out), 'left out', left.most_common(12), dict(off), os.path.getsize(fn) // 1024, 'KB')

main()
