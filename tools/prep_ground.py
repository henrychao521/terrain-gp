#!/usr/bin/env python3
"""data/ground.json and data/ground.bin: what lies on the streets of the Taipei map (ground.js reads them).

  covers    manhole and valve covers on the carriageways, real positions: the city's utility survey (data.gov.tw, 政府資料開放授權條款-第1版)
  lamps     street lamps, real positions, heights and number of lights: the city's lamp survey (same licence)
  pits      median size of the surveyed street-tree pits
  paving    which paving a street has: read by eye from street photos (Mapillary, CC BY-SA 4.0; only the reading is kept,
            no picture). [x, y, kind]: x, y of the photo in metres of data/taipei.json, kind as in KINDS below
  shares    the same readings counted by district: the draw for streets no photo shows (a guess). Of the districts of STAND_IN no photo
            has been read at all: they take the shares of another one, which is a guess on a guess
  districts which share holds where outside the rectangle of the first map (inside it, X and Y from 0, ground.js keeps the rough borders of district());
            its first row begins at Y = districts.y0

usage: prep_ground.py <folder of the extracts, tools/cut_opendata.py>   (run with python3 -I, again whenever data/taipei_osm.json changes: a cover counts only on a carriageway)

data/ground.bin, bytes only: the covers, then the lamps, each as a grid of squares of 25.6 m (ny squares northwards, then the next column eastwards):
  one bit a square, lowest first: is anything in it; one byte for each square with something: how many (1..255);
  the first row of squares begins at Y = the fourth number of "grid" in ground.json (metres, a whole number of squares south of 0);
  then a column of bytes each: metres / 10 east and north of the square's corner, and what each has (covers: kind, width cm, length cm; lamps: height dm, lights)
"""
import collections, json, math, os, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from area import SX, SY, Y0, OLD_SX, OLD_SY
CELL = 256  # dm: an offset in a square is one byte
ROW0 = Y0 * 10 // CELL  # the first row of squares: whole squares south of Y = 0, so that those of the map before keep their lines (-1400 m: row -55, Y -1408)
KINDS = ['grey tiles', 'grey and red tiles', 'red-brown brick', 'light and dark grey tiles', 'light slabs', 'plain concrete']
# street: [x, y, kind] of each photo that shows its pavement clearly enough to name the paving (2026-12-29)
READ = {
    '信義路一段': [[3371, 3719, 2], [3367, 3718, 2], [3881, 3416, 0]],
    '信義路二段': [[4144, 3294, 2], [4256, 3267, 1], [4401, 3215, 1], [4617, 3204, 0], [4570, 3227, 0], [4678, 3194, 0], [4621, 3220, 0], [4734, 3194, 1]],
    '仁愛路二段': [[4498, 3706, 1], [4641, 3723, 0], [4710, 3704, 1], [4748, 3715, 2], [4761, 3716, 2]],
    '南海路': [[2589, 2912, 1], [2685, 2956, 5], [2795, 2988, 5]],
    '和平東路一段': [[3845, 2466, 0], [3885, 2447, 0], [4055, 2444, 0], [4148, 2460, 4], [4462, 2410, 0], [4525, 2404, 1], [4798, 2405, 0], [4863, 2400, 0]],
    '和平西路二段': [[2003, 3175, 5], [2727, 2662, 5], [2778, 2648, 1], [2809, 2620, 2]],
    '新生南路一段': [[4776, 3517, 0], [4775, 3613, 0]],
    '新生南路二段': [[4970, 2473, 3], [4929, 2617, 5]],
    '福州街': [[3473, 2762, 5], [3487, 2770, 5]],
    '羅斯福路一段': [[3302, 3088, 4], [3439, 2885, 2]],
    '羅斯福路二段': [[3567, 2709, 2], [3573, 2705, 4]],
    '艋舺大道': [[822, 2884, 1], [1022, 3086, 1], [1068, 3108, 4], [1352, 3130, 2], [1339, 3131, 2], [1611, 3142, 2], [1727, 3177, 2]],
    '莒光路': [[1889, 2925, 0], [1863, 2941, 0]],
    '萬大路': [[1518, 2686, 5]],
    '西園路一段': [[1283, 3186, 1]],
    '西園路二段': [[1212, 3058, 0], [1228, 3090, 2]],
    '西藏路': [[1162, 2714, 5], [1222, 2724, 1], [1287, 2727, 0], [1350, 2730, 2], [1409, 2734, 0], [1533, 2723, 1], [1531, 2747, 1]],
    '重慶南路二段': [[2891, 3048, 2], [2983, 2840, 0], [2961, 2900, 0], [2940, 2962, 0]],
    '重慶南路三段': [[3058, 2576, 3], [3022, 2717, 5], [3084, 2467, 3]],
    '金山南路一段': [[4293, 3642, 1], [4249, 3455, 2]],
    '金山南路二段': [[4085, 2481, 0]],
    '中華路二段': [[1883, 2874, 0], [2025, 3230, 1], [1997, 3186, 5]],
}
TACTILE = ['信義路二段', '和平東路一段', '艋舺大道']  # yellow tactile paving seen at their crossings
STAND_IN = {'信義區': 'daan', '松山區': 'daan', '南港區': 'daan', '文山區': 'daan', '內湖區': 'daan', '中山區': 'zhongzheng', '大同區': 'wanhua', '士林區': 'zhongzheng', '北投區': 'zhongzheng',
            '永和區': 'zhongzheng', '中和區': 'zhongzheng', '新店區': 'zhongzheng', '板橋區': 'zhongzheng'}  # New Taipei: the same draw as before 2026-12-31, when it had no letter
district = lambda x, y: 'wanhua' if x < 2020 else 'daan' if x > 3920 or (x > 3640 and y < 2600) else 'zhongzheng'  # rough: 中華路, 杭州南路 and 羅斯福路 as the borders


def main(src):
    J = lambda n: json.load(open(os.path.join(src, n), encoding='utf-8'))
    osm = json.load(open(os.path.join(ROOT, 'data/taipei_osm.json'), encoding='utf-8'))
    CS, grid = 25, collections.defaultdict(list)
    for r in osm['roads'] + osm.get('alleys', []):  # the lanes of 永和 are carriageways too
        if r[5] or r[0] > 4: continue
        p = [v / 10 for v in r[6:]]
        for i in range(0, len(p) - 3, 2):
            s = (p[i], p[i + 1], p[i + 2], p[i + 3], r[4] / 20)
            n = max(1, int(math.hypot(s[2] - s[0], s[3] - s[1]) / 10))
            for c in {(int((s[0] + (s[2] - s[0]) * k / n) // CS), int((s[1] + (s[3] - s[1]) * k / n) // CS)) for k in range(n + 1)}: grid[c].append(s)

    def edge(x, y):  # metres from the nearest carriageway edge, negative: on it
        b, i, j = 99.0, int(x // CS), int(y // CS)
        for a in (-1, 0, 1):
            for c in (-1, 0, 1):
                for x0, y0, x1, y1, h in grid.get((i + a, j + c), ()):
                    dx, dy = x1 - x0, y1 - y0; f = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-9)))
                    b = min(b, math.hypot(x - x0 - f * dx, y - y0 - f * dy) - h)
        return b

    C = J('covers.json'); U = C['utilities']; out, seen = [], collections.defaultdict(list)
    big = {'sewer', 'storm drain', 'pavement survey: 污水人孔', 'pavement survey: 雨水人孔'}
    small = {'water valve', 'gas', 'pavement survey: 制水閥', 'pavement survey: 瓦斯閥'}
    for x, y, w, l, buried, _, u in sorted(C['covers'], key=lambda c: -(c[2] or 0)):
        if buried or not (0 < x < SX and Y0 < y < SY) or edge(x, y) > -0.35: continue
        near = [q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in seen[int(x // 2) + a, int(y // 2) + b]]
        if any(math.hypot(q[0] - x, q[1] - y) < 1.5 for q in near): continue  # the same shaft in two surveys
        seen[int(x // 2), int(y // 2)].append((x, y))
        n = U[u]; w = w or (60 if n in big else 25 if n in small else 70)
        kind = 3 if l == 0 and w < 40 or n in small else 0 if l == 0 and n in big else 1 if l == 0 else 2  # 0 round, sewer pattern; 1 round, plain grid; 2 rectangular plates; 3 small valve lid
        w = min(max(w, 18), 90 if kind < 2 else 120); l = min(max(l or w, 18), 200)
        out.append((round(x * 10), round(y * 10), kind, min(255, round(w)), min(255, round(l))))
    L = []
    for x, y, h, n, *_ in J('lamps.json')['lamps']:
        if 0 < x < SX and Y0 < y < SY: L.append((round(x * 10), round(y * 10), min(255, max(0, round((h or 0) * 10))), min(9, max(1, n or 1))))
    pits = [p for p in J('ramps_treepits.json')['pits'] if 0.6 < p[2] < 4 and 0.6 < p[3] < 3]
    size = [round(statistics.median(max(p[2], p[3]) for p in pits), 2), round(statistics.median(min(p[2], p[3]) for p in pits), 2)]
    nx, ny = math.ceil(SX * 10 / CELL), math.ceil(SY * 10 / CELL) - ROW0
    def pack(Q):
        Q.sort(key=lambda c: (c[0] // CELL, c[1] // CELL, c[0], c[1])); n = collections.Counter(c[0] // CELL * ny + c[1] // CELL - ROW0 for c in Q); mask = bytearray((nx * ny + 7) // 8)
        for c in n: mask[c >> 3] |= 1 << (c & 7)
        return bytes(mask) + bytes(n[c] for c in sorted(n)) + bytes(c[0] % CELL for c in Q) + bytes(c[1] % CELL for c in Q) + b''.join(bytes(c[k] for c in Q) for k in range(2, len(Q[0])))  # bytes() refuses a count above 255
    open(os.path.join(ROOT, 'data/ground.bin'), 'wb').write(pack(out) + pack(L))
    sh = collections.defaultdict(lambda: [0] * len(KINDS))
    for v in READ.values():
        for x, y, k in v: sh[district(x, y)][k] += 1
    D = J('districts.json'); own = {'中正區': 'zhongzheng', '大安區': 'daan', '萬華區': 'wanhua'}; letter = {chr(97 + i): (own | STAND_IN)[n] for i, n in enumerate(D['names'])}; order = sorted(sh)
    dist = {'cell': D['cell'], 'y0': D['y0'], 'nx': D['nx'], 'beyond': [OLD_SX, OLD_SY], 'of': order, 'no photo read, a guess': STAND_IN, 'at': ''.join(str(order.index(letter.get(c, 'zhongzheng'))) for r in D['rows'] for c in r)}
    meta = {'covers': len(out), 'lamps': len(L), 'pit': size, 'pits': len(pits), 'grid': [CELL / 10, nx, ny, ROW0 * CELL / 10], 'kinds': KINDS, 'paving': READ, 'shares': sh, 'districts': dist, 'tactile': TACTILE,
            'source': '人手孔：臺北市政府工務局、臺北自來水事業處（地下式消防栓）；路燈、樹穴：臺北市政府工務局，永和、中和路燈：新北市政府（政府資料開放授權條款-第1版）；人行道鋪面：Mapillary 街景照片判讀（CC BY-SA 4.0），沒有照片的街道與信義、松山、中山、大同、永和、中和等區為推測',
            'sources': [[s['title'], s['org'], s['url']] for n in ('covers', 'lamps', 'ramps_treepits') for s in J(n + '.json')['meta']['sources']]}
    json.dump(meta, open(os.path.join(ROOT, 'data/ground.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print({'covers': len(out), 'by kind': collections.Counter(c[2] for c in out), 'lamps': len(L), 'lamp heights': sorted(collections.Counter(c[2] // 10 for c in L).items()), 'lights': collections.Counter(c[3] for c in L), 'pit': size, 'shares': dict(sh), 'readings': sum(map(len, READ.values()))})


if __name__ == '__main__': main(sys.argv[1])
