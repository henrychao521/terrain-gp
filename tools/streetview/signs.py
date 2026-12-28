"""Redraw the signs that were read off the street photos: one picture per tile, models/taipei/street/signs_<tile>.webp, and signs.json.

  python3 tools/streetview/signs.py --dump DIR --work DIR --readings DIR [--out models/taipei/street] [--tiles t_2_4,..] [--ppm 56]

Nothing is copied from the photos: a sign is its text, its two colours and its size in metres (READING.md), set in open fonts (Noto Sans CJK
TC, Noto Serif TC, LXGW WenKai TC; all SIL OFL). No logos are drawn. A character the reader could not make out ('□'), a sign with no readable
text, and text the reader was not sure of (sure < 0.5) become loose strokes that are no character at all, never a guess.
Run it after the readings changed and before walls.py, which places the signs; it also lists the pages in atlas.json for street.js.
"""
import argparse, collections, concurrent.futures as cf, glob, hashlib, json, math, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readings
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

REPO = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FD = os.path.expanduser('~/Library/Fonts/')
FONTS = {'black': (FD + 'NotoSansCJKtc-Black.otf', None), 'bold': (FD + 'NotoSansCJKtc-Bold.otf', None), 'serif': (FD + 'NotoSerifTC[wght].ttf', 800), 'kai': (FD + 'LXGWWenKaiTC-Bold.ttf', None)}
STYLE = ['black'] * 9 + ['bold'] * 5 + ['serif'] * 3 + ['kai'] * 3  # what street lettering looks like here: mostly heavy sans, some brush and Song
SS = 2  # drawn at twice the size, then reduced
seed = lambda *a: int(hashlib.md5('|'.join(map(str, a)).encode()).hexdigest()[:8], 16)
_f = {}
def font(style, size):
    k = (style, size)
    if k not in _f:
        path, wght = FONTS[style]; _f[k] = ImageFont.truetype(path, size)
        if wght: _f[k].set_variation_by_axes([wght])
    return _f[k]
def rgb(c, d=(200, 200, 196)): return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c) else d
def lum(c): v = [x / 255 for x in c]; v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]; return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
def readable(bg, fg):  # the two colours as read; if the photo washed them together, push the lettering apart
    a, b = lum(bg), lum(fg)
    if (max(a, b) + .05) / (min(a, b) + .05) >= 2.0: return fg
    t = 255 if a < .25 else 20; return tuple(int(v * .35 + t * .65) for v in fg)
LATIN = lambda ch: ord(ch) < 0x2e80 and ch != '□'

def scrawl(im, x, y, s, col, rnd):  # strokes in a character's square that are no character, out of focus
    n = max(6, int(s)); g = Image.new('L', (n, n), 0); d = ImageDraw.Draw(g); w = max(1, int(n * .085)); rows = sorted(rnd.uniform(.1, .9) for _ in range(rnd.randint(3, 5)))
    for r in rows: a = rnd.uniform(.06, .3); d.line([(n * a, n * r), (n * rnd.uniform(.68, .94), n * (r + rnd.uniform(-.03, .03)))], fill=255, width=w)
    for _ in range(rnd.randint(2, 4)): q = rnd.uniform(.14, .86); d.line([(n * q, n * rnd.uniform(.06, .4)), (n * (q + rnd.uniform(-.12, .12)), n * rnd.uniform(.55, .94))], fill=255, width=w)
    g = g.filter(ImageFilter.GaussianBlur(max(.8, n * .045))).point(lambda v: min(225, int(v * 1.25))); t = Image.new('RGBA', (n, n), (*col[:3], 0)); t.putalpha(g); im.alpha_composite(t, (max(0, int(x)), max(0, int(y))))

def row(text, style, size, space, col, rnd, ground):
    """One horizontal line of lettering on a transparent ground: (image, width). Characters are set one by one so signs can space them out."""
    f = font(style, size); adv = [size if ch == '□' else f.getlength(ch) for ch in text]; W = int(sum(adv) + space * (len(text) - 1)) + 4; im = Image.new('RGBA', (W, int(size * 1.3)), (*ground, 0)); d = ImageDraw.Draw(im); x = 2.0
    for ch, a in zip(text, adv):
        if ch == '□': scrawl(im, x, size * .15, size, col, rnd)
        elif ch != ' ': d.text((x, im.height / 2), ch, font=f, fill=(*col, 255), anchor='lm')
        x += a + space
    return im
def fit_row(text, style, w, h, col, rnd, ground, spread=.55):
    size = max(8, int(h / 1.04)); f = font(style, 100); per = sum(100 if ch == '□' else f.getlength(ch) for ch in text) / 100; size = max(8, min(size, int(w / max(per, .5)))); left = w - per * size
    space = min(left / max(1, len(text) - 1) * .8, size * (spread if any(not LATIN(c) for c in text) else .08)) if len(text) > 1 else 0
    return row(text, style, size, max(0, space), col, rnd, ground)
def crop_ink(im): b = im.getbbox(); return im.crop(b) if b else im

def column(text, style, w, h, col, rnd, ground):
    """Vertical lettering, one character under another; runs of Latin letters are turned a quarter."""
    items = [];
    for m in re.finditer(r'[^\u2e80-\uffff□ ]{3,}|\S', text): items.append(m.group(0))
    n = sum(1 if len(t) == 1 else 0 for t in items); lat = [t for t in items if len(t) > 1]; f = font(style, 100); need = n * 1.06 + sum(f.getlength(t) / 100 * .8 + .2 for t in lat); size = max(8, min(int(w), int(h / max(need, .5)))); gap = (h - need * size) / max(1, len(items)); gap = max(0, min(gap, size * .45))
    im = Image.new('RGBA', (int(w), int(h)), (*ground, 0)); d = ImageDraw.Draw(im); y = (h - need * size - gap * (len(items) - 1)) / 2
    for t in items:
        if len(t) > 1: g = crop_ink(row(t, style, max(8, int(size * .8)), 0, col, rnd, ground)).rotate(-90, expand=True); im.alpha_composite(g, (max(0, int((w - g.width) / 2)), max(0, int(y + size * .1)))) if g.width <= w and y + g.height <= h + size else None; y += g.height + size * .2 + gap; continue
        if t == '□': scrawl(im, (w - size) / 2, y, size, col, rnd)
        else: d.text((w / 2, y + size * .53), t, font=font(style, size), fill=(*col, 255), anchor='mm')
        y += size * 1.06 + gap
    return im

def draw(s, wm, hm, ppm, sd):
    """One sign, wm x hm metres, as an RGB image."""
    rnd = random.Random(sd); W, H = max(8, round(wm * ppm)) * SS, max(8, round(hm * ppm)) * SS; bg = rgb(s.get('bg')); fg = readable(bg, rgb(s.get('fg'), (250, 250, 250))); style = STYLE[seed('style', sd) % len(STYLE)]
    text = re.sub(r'[｜|/／、,，]+', ' ', (s.get('t') or '')).strip(); text = re.sub(r'\s+', ' ', text)[:26]
    if s.get('sure', 0) < .5 and text: text = '□' * min(6, len(text.replace(' ', '')))
    im = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(im); vert = H > W * 1.25; deco = seed('deco', sd) % 100; m = min(W, H); letters = s['k'] == 'wall' and sum(abs(a - b) for a, b in zip(bg, rgb(s.get('_wall'), (-999, 0, 0)))) < 60
    empty = not text and s.get('bg') and str(s.get('bg')).lower() == str(s.get('fg')).lower()  # a board without lettering
    if not text: # a sign is there, nobody can say what it says
        n = max(2, min(6, round((H / W if vert else W / H) * .8))); text = '□' * n
    px, py = m * (.09 if not vert else .12), m * .10; box = [px, py, W - px, H - py]
    if not letters and deco < 14 and not vert: b = H * rnd.uniform(.12, .2); d.rectangle([0, H - b, W, H], fill=fg); box[3] -= b * .8
    elif not letters and deco < 40: k = max(2, int(m * .03)); d.rectangle([m * .05, m * .05, W - m * .05, H - m * .05], outline=fg, width=k)
    bw, bh = box[2] - box[0], box[3] - box[1]; words = text.split(' ')
    if empty: pass
    elif vert:
        L = column(text, style, bw, bh, fg, rnd, bg); im.paste(L, (int(box[0]), int(box[1])), L)
    else:
        two = len(words) > 1 and bw / bh < 1.0 * len(text.replace(' ', '')); lines = [words[0], ' '.join(words[1:])] if two else [text]
        if len(lines) == 1 and ' ' not in text and len(text) >= 8 and bw / bh < len(text) * .55 and not all(map(LATIN, text)): k = (len(text) + 1) // 2; lines = [text[:k], text[k:]]
        if len(lines) == 2:
            big = .6 if two else .5; parts = [crop_ink(fit_row(lines[0], style, bw, bh * big * .95, fg, rnd, bg)), crop_ink(fit_row(lines[1], style, bw, bh * (1 - big) * .86, fg, rnd, bg))]; free = bh - sum(p.height for p in parts); y = box[1] + free * .33
            for p in parts: im.paste(p, (int(W / 2 - p.width / 2), int(y)), p); y += p.height + free * .33
        else: p = crop_ink(fit_row(text, style, bw, bh * .84, fg, rnd, bg)); im.paste(p, (int((W - p.width) / 2), int((box[1] + box[3] - p.height) / 2)), p)
    if not letters:  # an acrylic light box: seams between panels, a darker rim, a little less light towards the bottom
        if not vert and wm > 3.2:
            k = max(2, round(wm / rnd.uniform(1.6, 2.4)));
            for j in range(1, k): x = W * j / k; d.line([(x, 0), (x, H)], fill=tuple(int(v * .86) for v in bg), width=max(1, SS // 2))
        d.rectangle([0, 0, W - 1, H - 1], outline=tuple(int(v * .55) for v in bg), width=max(2, int(.035 * ppm * SS)))
        g = Image.linear_gradient('L').resize((W, H)).point(lambda v: int(255 - v * .11)); im = ImageChops.multiply(im, Image.merge('RGB', (g, g, g)))
    return im.resize((W // SS, H // SS), Image.LANCZOS)

def size(s, L):  # metres: as read, except that a blade's true width cannot be seen in a front view and follows from its lettering
    w, h = s['u'][1] - s['u'][0], s['z'][1] - s['z'][0]
    if s['k'] == 'blade': n = max(2, len((s.get('t') or '□□□□').replace(' ', ''))); w = min(1.5, max(.55, h / (n * 1.06 + .4) * 1.25)); return w, max(.6, h)
    return max(.4, min(w, L)), max(.35, h)

def page(job):
    tile, items, out, ppm0 = job; W = 2048
    for ppm in (ppm0, ppm0 * .85, ppm0 * .72, ppm0 * .6, ppm0 * .5):  # as sharp as fits one page
        cells = sorted(((round(min(w, (W - 6) / ppm) * ppm) + 4, round(h * ppm) + 4, i) for i, (_, _, w, h) in enumerate(items)), key=lambda c: (-c[1], -c[0])); free = [(0, 0, W, 1 << 20)]; at = {}; H = 0
        for cw, ch, i in cells:  # tallest first, each into the free rectangle that keeps the page shortest
            x, y, fw, fh = min((r for r in free if r[2] >= cw and r[3] >= ch), key=lambda r: (max(H, r[1] + ch), r[2] - cw)); free.remove((x, y, fw, fh)); at[i] = (x, y); H = max(H, y + ch)
            free += [r for r in ((x + cw, y, fw - cw, ch), (x, y + ch, fw, fh - ch)) if r[2] > 24 and r[3] > 16]
        if H <= 2048: break
    H = min(2048, (H + 3) // 4 * 4); im = Image.new('RGB', (W, H), (90, 90, 88)); res = {}
    for i, (key, s, w, h) in enumerate(items):
        x, y = at[i]; g = draw(s, min(w, (W - 6) / ppm), h, ppm, seed(key))
        if y + g.height + 4 > H: continue  # does not happen unless a tile has more signs than a page at half sharpness holds
        im.paste(g.resize((g.width + 4, g.height + 4), Image.NEAREST), (x, y)); im.paste(g, (x + 2, y + 2)); res[key] = {'asp': round(w / h, 3), 'page': tile, 'uv': [round((x + 2.5) / W, 5), round(1 - (y + g.height + 1.5) / H, 5), round((x + g.width + 1.5) / W, 5), round(1 - (y + 2.5) / H, 5)]}
    p = os.path.join(out, f'signs_{tile}.webp'); im.save(p, quality=82, method=6); return tile, res, os.path.getsize(p), (W, H), ppm, len(items) - len(res)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dump', required=True); ap.add_argument('--work', required=True); ap.add_argument('--readings', required=True); ap.add_argument('--out', default=os.path.join(REPO, 'models/taipei/street')); ap.add_argument('--tiles'); ap.add_argument('--ppm', type=float, default=56); a = ap.parse_args()
    tile_of = {}
    for f in glob.glob(os.path.join(a.dump, 't_*.json')):
        for b in json.load(open(f))['buildings']:
            if not b.get('dropped'): tile_of[b.get('id') or f"tp:{b['bid']}"] = os.path.basename(f)[:-5]
    fronts = json.load(open(os.path.join(a.work, 'jobs.json')))['fronts']; R = readings.load(a.readings, fronts)
    todo = set(a.tiles.split(',')) if a.tiles else None; per = collections.defaultdict(list); n = collections.Counter()
    for i, r in sorted(R.items()):
        t = tile_of.get(fronts[i]['key']) or tile_of.get(fronts[i]['key'] + '#0')
        if not t or r.get('fit') == 'gone' or (r.get('fit') == 'site' and not r.get('segs')) or r.get('view') == 'wrong' or (todo and t not in todo): continue
        wall = max(r['segs'], key=lambda s: s['u'][1] - s['u'][0])['wall'] if r.get('segs') else None
        for k, s in enumerate(r.get('signs') or []):
            if s.get('sure', 0) < .35: n['too unsure to draw'] += 1; continue
            w, h = size(s, fronts[i]['L']); per[t].append((f'{i}#{k}', dict(s, _wall=wall), w, h)); n['lettered' if s.get('t') and s['sure'] >= .5 else 'without text'] += 1
    os.makedirs(a.out, exist_ok=True); p = os.path.join(a.out, 'signs.json'); old = json.load(open(p))['signs'] if todo and os.path.exists(p) else {}; out = {k: v for k, v in old.items() if v['page'] not in (todo or ())}; tot = 0
    with cf.ProcessPoolExecutor(min(6, os.cpu_count())) as ex:
        for t, res, sz, wh, ppm, lost in ex.map(page, [(t, L, a.out, a.ppm) for t, L in sorted(per.items())]): out.update(res); tot += sz; print(t, len(res), 'signs', wh, f'{ppm:.0f} px/m', sz // 1024, 'KB', f'LOST {lost}' if lost else '')
    json.dump({'note': 'redrawn signs: page and uv rectangle (v up) per <front>#<number in the reading>', 'signs': out}, open(p, 'w'), separators=(',', ':'))
    q = os.path.join(a.out, 'atlas.json'); A = json.load(open(q)); A['files']['signs'] = {t: f'signs_{t}.webp' for t in sorted({v['page'] for v in out.values()})}; json.dump(A, open(q, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(dict(n), 'pages', len(A['files']['signs']), tot // 1024, 'KB')
if __name__ == '__main__': main()
