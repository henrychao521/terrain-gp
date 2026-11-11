"""Draw the shop signs read from street photos (facts_merge.py) into one texture atlas.

  python3 tools/streetview/sign_atlas.py <facts.json> <out.png> <out.json> [--size 2048]

Each sign is redrawn from its text and two colours with Noto Sans CJK TC (OFL): no pixels and no logo artwork are copied from
the photos. Vertical signs (projecting_vertical) get a 1:4 cell, everything else a 4:1 cell. out.json lists, per sign, the
building, edge, position, type, floor and the uv rectangle (u0, v0, u1, v1; v up) for tools/blender/build_tile.py.
"""
import argparse, json, os, re
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser(); ap.add_argument('facts'); ap.add_argument('png'); ap.add_argument('json'); ap.add_argument('--size', type=int, default=2048)
ap.add_argument('--font', default=os.path.expanduser('~/Library/Fonts/NotoSansCJKtc-Black.otf'))
a = ap.parse_args()
F = json.load(open(a.facts)); S = a.size; CW, CH = S // 32, S // 8  # vertical cell 64 x 256 at 2048; horizontal cell is the same turned
def rgb(c, d):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c) else d
def lum(c): return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
def fit(text, w, h, vertical):
    """Largest font size at which the text fits the box; vertical text is one character per line (Latin runs stay together, turned)."""
    for size in range(min(w, h), 7, -2):
        f = ImageFont.truetype(a.font, size)
        if vertical:
            hs = [f.getbbox(ch)[3] - f.getbbox(ch)[1] + size * 0.18 for ch in text]
            if sum(hs) <= h and max(f.getlength(ch) for ch in text) <= w: return f, size
        elif f.getlength(text) <= w and size * 1.15 <= h: return f, size
    return ImageFont.truetype(a.font, 8), 8
def draw(text, bg, fg, vertical):
    w, h = (CW, CH) if vertical else (CH, CW); im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    edge = tuple(int(v * 0.6) for v in bg); d.rectangle([0, 0, w - 1, h - 1], outline=edge, width=2)
    latin = all(ord(ch) < 0x2e80 for ch in text)
    if vertical and latin and len(text) > 2:  # Latin on a vertical sign reads turned a quarter
        t = draw(text, bg, fg, False); return t.rotate(90, expand=True).resize((w, h))
    f, size = fit(text, w - 8, h - 8, vertical)
    if vertical:
        hs = [size * 1.08 for _ in text]; y = (h - sum(hs)) / 2
        for ch, ch_h in zip(text, hs): d.text((w / 2, y + ch_h / 2), ch, font=f, fill=fg, anchor='mm'); y += ch_h
    else: d.text((w / 2, h / 2), text, font=f, fill=fg, anchor='mm')
    return im
atlas = Image.new('RGB', (S, S), (20, 20, 20)); out = []; vx = vy = 0; hx = 0; hy = S  # verticals fill from the top, horizontals from the bottom
signs = sorted(F['signs'], key=lambda s: (-s.get('seen', 1), s['building'], s['text']))
for s in signs:
    text = s['text'][:14]; vertical = s.get('type') == 'projecting_vertical' and len(text) <= 10
    bg = rgb(s.get('bg'), (200, 30, 30)); fg = rgb(s.get('fg'), (255, 255, 255))
    if abs(lum(bg) - lum(fg)) < 60: fg = (255, 255, 255) if lum(bg) < 140 else (20, 20, 20)  # unreadable pair: keep the ground, fix the letters
    im = draw(text, bg, fg, vertical); w, h = im.size
    if vertical:
        if vx + w > S: vx, vy = 0, vy + CH
        if vy + h > hy - (CW if hx else 0): break
        x, y = vx, vy; vx += w
    else:
        if hx == 0 or hx + w > S: hx, hy = 0, hy - CW
        if hy < vy + CH: break
        x, y = hx, hy; hx += w
    atlas.paste(im, (x, y))
    out.append({k: s.get(k) for k in ('building', 'text', 'type', 'floor', 'size', 'lit', 'edge', 'u', 'x', 'y', 'seen')} | {'vertical': vertical, 'uv': [round(x / S, 5), round(1 - (y + h) / S, 5), round((x + w) / S, 5), round(1 - y / S, 5)]})
atlas.save(a.png, optimize=True); json.dump(out, open(a.json, 'w'), ensure_ascii=False)
print('signs drawn', len(out), 'of', len(signs), '->', a.png, os.path.getsize(a.png) // 1024, 'KB')
