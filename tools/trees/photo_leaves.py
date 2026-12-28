#!/usr/bin/env python3
"""Pieces of real tree crowns against the sky -> leaf sprays, models/props/leaves/spray_*.webp (2 x 2 pieces each) and CREDITS.md

  photo_leaves.py <pieces.json> <work dir with photo/ and pick_*.json> <out dir>     pieces: {name: [[photo id, x, y, side], x 4]}

The photos are Mapillary's (CC BY-SA 4.0, faces and number plates blurred by Mapillary); so are the sprays. The sky is keyed out by
brightness, its light taken out of the leaf rims, the edge of a piece frayed so that no square shows, and all pieces brought to one green.
"""
import glob, json, sys, collections
import numpy as np
from PIL import Image, ImageFilter
C = 256; GREEN = np.array([92., 102., 88.]) # median of the leaves, sRGB

def box(x, r):
    for ax in (0, 1):
        n = x.shape[ax]; c = np.concatenate([np.zeros_like(np.take(x, [0], ax)), np.cumsum(x, ax)], ax); hi = np.minimum(np.arange(n) + r + 1, n); lo = np.maximum(np.arange(n) - r, 0)
        x = (np.take(c, hi, ax) - np.take(c, lo, ax)) / (2 * r + 1)
    return x

def bleed(rgb, al): # the leaf colour spread under the transparent pixels: no pale rims in the mip levels
    al = al[..., None]; col = rgb * al; out, seen = rgb.copy(), al > 0.5
    for r in (2, 6, 18, 60, 250):
        c, k = box(col, r), box(al, r); m = ~seen & (k > 1e-5); out = np.where(m, c / np.maximum(k, 1e-5), out); seen |= m
    return out

def piece(W, i, x, y, s, seed):
    a = np.asarray(Image.open(f'{W}/photo/{i}.jpg').convert('RGB').crop((x, y, x + s, y + s)).resize((C, C), Image.LANCZOS)).astype(np.float64); g = a.mean(-1)
    top = np.percentile(g, 97); sky = np.median(a[g > top - 25], 0); leaf = np.median(g[g < sky.mean() * 0.62]); t = np.clip((sky.mean() * 0.9 - g) / (sky.mean() * 0.24), 0, 1); al = t * t * (3 - 2 * t)
    m = al > 0.9; rgb = bleed(a, np.where(m, 1., 0.)) # half-covered rims take the colour of the leaf beside them, not of the sky
    grey = rgb.mean(-1, keepdims=True); rgb = grey + (rgb - grey) * 0.55; med = np.median(rgb[m], 0); rgb = rgb * (GREEN / np.maximum(med, 8)); rgb = GREEN * np.exp(np.tanh(np.log(np.maximum(rgb, 4) / GREEN) / 0.6) * 0.42) # one green, light and dark within bounds: the scene adds its own shade
    q = np.random.default_rng(seed); n = np.asarray(Image.fromarray((q.random((14, 14)) * 255).astype(np.uint8)).resize((C, C), Image.BICUBIC)) / 255. + 0.5 * np.asarray(Image.fromarray((q.random((44, 44)) * 255).astype(np.uint8)).resize((C, C), Image.BICUBIC)) / 255.
    yy, xx = np.mgrid[0:C, 0:C] / (C - 1) * 2 - 1; al = al * np.clip((1.02 - np.hypot(xx, yy) - 0.42 * n + 0.06) / 0.1, 0, 1); al[[0, 1, -2, -1]] = 0; al[:, [0, 1, -2, -1]] = 0
    return np.dstack([bleed(rgb.clip(0, 255), al), al * 255]).clip(0, 255).astype(np.uint8), round(float((al > 0.4).mean()), 2)

if __name__ == '__main__':
    J, W, OUT = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]; who = {}
    for f in glob.glob(f'{W}/pick_*.json'): who.update({i: m['creator']['username'] for i, m in json.load(open(f))['meta'].items() if m.get('creator')})
    use = []
    for name, L in J.items():
        im = Image.new('RGBA', (2 * C, 2 * C)); cov = []
        for k, (i, x, y, s) in enumerate(L): p, c = piece(W, i, x, y, s, k + len(name)); im.paste(Image.fromarray(p, 'RGBA'), (k % 2 * C, k // 2 * C)); cov.append(c); use.append(i); assert i in who, i
        im.save(f'{OUT}/{name}.webp', quality=80, exact=True); print(name, cov)
    c = collections.Counter(who[i] for i in sorted(set(use)))
    open(f'{OUT}/CREDITS.md', 'w').write('# 葉叢貼圖的照片來源\n\n`spray_*.webp` 是下列 Mapillary 貢獻者街景照片的衍生作品（裁切、去天空、統一葉色），原照片與貼圖都以 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hant) 授權。\n照片為 Mapillary 已模糊人臉與車牌的版本，只取樹冠。本目錄其他貼圖為 AI 生成（見 `tools/trees`）。\n\n照片編號：' + '、'.join(sorted(set(use))) + '\n\n| 攝影者 | 照片數 |\n|---|---|\n' + ''.join(f'| [{u}](https://www.mapillary.com/app/user/{u}) | {n} |\n' for u, n in c.most_common()))
