"""Credits of the photo walls: photo_credits.py <photo dir (models/taipei/street/photo)> <work dir with pick_p*.json>  -> <photo dir>/CREDITS.md"""
import collections, glob, json, sys
D, W = sys.argv[1:3]; who = {}
for f in glob.glob(f'{W}/pick_p*.json'): who.update({i: m['creator']['username'] for i, m in json.load(open(f))['meta'].items() if m.get('creator')})
ids = sorted({i for f in glob.glob(f'{D}/*.photo.json') for i in json.load(open(f))['photos']}); miss = [i for i in ids if i not in who]
assert ids and not miss, ('photos without a name', miss[:5]); c = collections.Counter(who[i] for i in ids); n = sum(len(json.load(open(f))['walls']) for f in glob.glob(f'{D}/*.photo.json'))
open(f'{D}/CREDITS.md', 'w').write(f'''# 實景外牆的照片來源

本目錄的貼圖（`*.webp`）是下列 Mapillary 貢獻者 {len(ids)} 張街景照片的衍生作品：裁切、拉正、調整亮度、拼接，並以同一面牆的其他樓層補上被遮住的部分，共 {n} 面牆。
原照片與本目錄的貼圖都以 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hant) 授權。只取二樓以上、影像分割判定為樓房或招牌的部分；照片為 Mapillary 已模糊人臉與車牌的版本。每面牆用到的照片編號在各 `*.photo.json` 的 `photos`，網址為 `https://www.mapillary.com/app/?pKey=<編號>`。

| 攝影者 | 照片數 |
|---|---|
''' + ''.join(f'| [{u}](https://www.mapillary.com/app/user/{u}) | {k} |\n' for u, k in c.most_common()))
print(len(ids), 'photos', len(c), 'people', n, 'walls')
