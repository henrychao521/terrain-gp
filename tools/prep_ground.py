#!/usr/bin/env python3
"""data/ground.json and data/ground.bin: what lies on the streets of the Taipei map (ground.js reads them).

  covers    manhole and valve covers on the carriageways, real positions: the city's utility survey (data.gov.tw, 政府資料開放授權條款-第1版)
  lamps     street lamps, real positions, heights and number of lights: the city's lamp survey (same licence)
  pits      median size of the surveyed street-tree pits
  paving    which paving a street has: read by eye from street photos (Mapillary, CC BY-SA 4.0; only the reading is kept,
            no picture). [x, y, kind]: x, y of the photo in metres of data/taipei.json, kind as in KINDS below
  shares    the same readings counted by district: the draw for streets no photo shows (a guess)

usage: prep_ground.py <folder with covers.json, lamps.json, ramps_treepits.json>   (run with python3 -I)
"""
import json, math, os, statistics, struct, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
district = lambda x, y: 'wanhua' if x < 2020 else 'daan' if x > 3920 or (x > 3640 and y < 2600) else 'zhongzheng'  # rough: 中華路, 杭州南路 and 羅斯福路 as the borders


def main(src):
    J = lambda n: json.load(open(os.path.join(src, n), encoding='utf-8'))
    osm = json.load(open(os.path.join(ROOT, 'data/taipei_osm.json'), encoding='utf-8'))
    CS, grid = 25, collections.defaultdict(list)
    for r in osm['roads']:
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
        if buried or not (0 < x < 5600 and 0 < y < 4200) or edge(x, y) > -0.35: continue
        near = [q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in seen[int(x // 2) + a, int(y // 2) + b]]
        if any(math.hypot(q[0] - x, q[1] - y) < 1.5 for q in near): continue  # the same shaft in two surveys
        seen[int(x // 2), int(y // 2)].append((x, y))
        n = U[u]; w = w or (60 if n in big else 25 if n in small else 70)
        kind = 3 if l == 0 and w < 40 or n in small else 0 if l == 0 and n in big else 1 if l == 0 else 2  # 0 round, sewer pattern; 1 round, plain grid; 2 rectangular plates; 3 small valve lid
        w = min(max(w, 18), 90 if kind < 2 else 120); l = min(max(l or w, 18), 200)
        out.append((round(x * 10), round(y * 10), kind, min(255, round(w)), min(255, round(l))))
    out.sort(key=lambda c: (c[0] // 500, c[1] // 500, c[0]))
    L = []
    for x, y, h, n, *_ in J('lamps.json')['lamps']:
        if 0 < x < 5600 and 0 < y < 4200: L.append((round(x * 10), round(y * 10), min(255, max(0, round((h or 0) * 10))), min(9, max(1, n or 1))))
    L.sort(key=lambda c: (c[0] // 500, c[1] // 500, c[0]))
    pits = [p for p in J('ramps_treepits.json')['pits'] if 0.6 < p[2] < 4 and 0.6 < p[3] < 3]
    size = [round(statistics.median(max(p[2], p[3]) for p in pits), 2), round(statistics.median(min(p[2], p[3]) for p in pits), 2)]
    with open(os.path.join(ROOT, 'data/ground.bin'), 'wb') as f:  # columns, so that it packs well: x, y (dm, u16), then the bytes
        for col, t in [(0, 'H'), (1, 'H'), (2, 'B'), (3, 'B'), (4, 'B')]: f.write(struct.pack(f'<{len(out)}{t}', *[c[col] for c in out]))
        if f.tell() % 2: f.write(b'\0')
        for col, t in [(0, 'H'), (1, 'H'), (2, 'B'), (3, 'B')]: f.write(struct.pack(f'<{len(L)}{t}', *[c[col] for c in L]))
    sh = collections.defaultdict(lambda: [0] * len(KINDS))
    for v in READ.values():
        for x, y, k in v: sh[district(x, y)][k] += 1
    meta = {'covers': len(out), 'lamps': len(L), 'pit': size, 'pits': len(pits), 'kinds': KINDS, 'paving': READ, 'shares': sh, 'tactile': TACTILE,
            'source': '人手孔：臺北市政府工務局、臺北自來水事業處（地下式消防栓）；路燈、樹穴：臺北市政府工務局（政府資料開放授權條款-第1版）；人行道鋪面：Mapillary 街景照片判讀（CC BY-SA 4.0）',
            'sources': [[s['title'], s['org'], s['url']] for n in ('covers', 'lamps', 'ramps_treepits') for s in J(n + '.json')['meta']['sources']]}
    json.dump(meta, open(os.path.join(ROOT, 'data/ground.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print({'covers': len(out), 'by kind': collections.Counter(c[2] for c in out), 'lamps': len(L), 'lamp heights': sorted(collections.Counter(c[2] // 10 for c in L).items()), 'lights': collections.Counter(c[3] for c in L), 'pit': size, 'shares': dict(sh), 'readings': sum(map(len, READ.values()))})


if __name__ == '__main__': main(sys.argv[1])
