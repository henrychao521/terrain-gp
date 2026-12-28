"""Pack the window and shop pictures of tools/streetview/cells/ into the atlases street.js draws every street front with.

  python3 tools/streetview/cells_atlas.py <raw picture dir> [--out models/taipei/street] [--sheet check.jpg]

One cell = one bay of one storey. Windows are cut-outs (transparent PNG): the wall shows through around them, in the colour each building
really has. cells.webp holds their colours (bled outwards, so no fringe at small sizes), mask.webp what is window (red), glass (green:
reflects by day, may be lit at night) and the soft shade a window casts on the wall around it (blue). shops.webp holds ground floors.
atlas.json lists where each kind sits, the bay proportions it was drawn for and the window's place inside the bay.
The pictures are AI-generated (Google Gemini image model through Antigravity, prompts in cells/jobs_cells.json); a kind whose picture
is missing gets a plainly drawn stand-in, reported on the console.
shop_convenience_n is shop_convenience with its coloured stripes painted over in plain grey, so it recalls no real chain.
"""
import argparse, glob, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FLOOR = 3.2  # metres of wall one cell is high
# kind: [(picture, height of the window in metres, sill above the floor line, share of the bay's width it takes)]; height None: fills the bay
CELLS = {
    'cage': [('win_cage_a', 1.95, .72, .82), ('win_cage_b', 1.65, .85, .74), ('win_cage_c', 1.95, .70, .82), ('win_cage_d', 1.9, .72, .76), ('win_cage_e', 1.95, .70, .88)],
    'slide': [('win_slide_a', 1.90, .50, .74), ('win_slide_b', 1.45, .92, .82), ('win_slide_c', 1.40, .95, .70), ('win_slide_d', 1.75, .85, .72), ('win_slide_e', 1.55, .90, .62)],
    'balc': [('bal_closed_a', 2.35, .42, .97), ('bal_closed_b', 1.75, 1.05, .96)],
    'open': [('bal_recess_a', 2.95, .05, .98)],
    'rail': [('bal_rail_b', 2.80, .06, .97), ('bal_glass_c', 2.80, .06, .97)],
    'punch': [('win_punch_a', 1.75, .85, .66), ('win_punch_c', 1.85, .80, .72)],
    'pair': [('win_punch_b', 1.85, .80, .72)],
    'strip': [('win_strip_a', 1.60, .95, 1.0), ('win_strip_b', 1.60, .95, 1.0)],
    'glass': [('full_curtain_a', None, 0, 1), ('full_curtain_b', None, 0, 1), ('full_curtain_c', None, 0, 1), ('full_curtain_d', None, 0, 1)],
    'fins': [('full_fins_a', None, 0, 1)], 'louver': [('full_fins_b', None, 0, 1)],
    'shade': [('win_sunshade', 1.95, .70, .86)], 'corr': [('school_corridor', 2.95, .05, 1.0)], 'school': [('win_school', 1.75, .90, .92)],
    'small': [('win_small_bath', .85, 1.35, .42)], 'vent': [('win_stair_block', 3.0, .10, .42)], 'arch': [('win_old_arch', 2.70, .35, .58)], 'steel': [('win_old_steel', 1.55, .90, .72)],
}
SHOPS = {'shutter': ['shop_shutter_a', 'shop_shutter_c', 'shop_shutter_d', 'shop_shutter_e', 'shop_shutter_b'], 'convenience': ['shop_convenience_n'], 'eatery': ['shop_eatery', 'shop_eatery_b', 'shop_eatery_c'], 'breakfast': ['shop_breakfast'], 'drinks': ['shop_drinks'], 'cafe': ['shop_cafe'], 'scooter': ['shop_scooter'],
         'pharmacy': ['shop_pharmacy'], 'clinic': ['shop_clinic'], 'bank': ['shop_bank'], 'lobby': ['shop_lobby'], 'hardware': ['shop_hardware'], 'salon': ['shop_salon'], 'clothes': ['shop_clothes'], 'optical': ['shop_optical'],
         'books': ['shop_books'], 'office': ['shop_office_b', 'shop_office'], 'garage': ['shop_garage'], 'entrance': ['shop_entrance_b'],
         'grocery': ['shop_grocery'], 'incense': ['shop_incense']}
MORE = {'hardware': 'shop_hardware_b', 'cafe': 'shop_cafe_b', 'clothes': 'shop_clothes_b', 'scooter': 'shop_scooter_b'}  # packed once drawn (cells/jobs_shops2.json)
DEEP = {'shop_' + n for n in ('shutter_c', 'shutter_d', 'shutter_e', 'eatery_b', 'eatery_c', 'office_b', 'entrance_b', 'grocery', 'incense', 'hardware_b', 'cafe_b', 'clothes_b', 'scooter_b')}  # seen from the arcade: pavement and lintel cut off
SHOP_ALIAS = {'gate': ['garage'], 'unknown': ['shutter', 'office', 'hardware', 'shutter']}
CUT = {'win_small_bath': (0, 0, .72, 1)}  # share of the picture used: without the drain pipe beside the window
N = 6; S = 340; SIZE = 2048; SC, SR = 4, 8; SW, SH = 512, 409  # cell grid, shop grid

def find(d, n):
    if ',' in d: return next((p for p in (find(x, n) for x in d.split(',')) if p), None)
    p = [q for q in glob.glob(os.path.join(d, n + '.*')) if q.endswith(('.png', '.jpg', '.webp'))]; return p[0] if p else None
def stand_in(kind, full):
    im = Image.new('RGBA', (512, 512) if full else (512, 360), (70, 82, 92, 255)); d = ImageDraw.Draw(im); w, h = im.size
    for i in range(1, 4): d.line([w * i / 4, 0, w * i / 4, h], fill=(190, 194, 196, 255), width=8)
    d.rectangle([0, 0, w - 1, h - 1], outline=(200, 204, 206, 255), width=12)
    if full: d.rectangle([0, h * .8, w, h], fill=(120, 126, 130, 255))
    return im
def bleed(rgb, a, steps=24):
    """spread the colours of the opaque part outwards under the transparent part"""
    c = rgb.astype(np.float32); m = (a > 0.6).astype(np.float32); out = c * m[..., None]; w = m.copy()
    for _ in range(steps):
        s = np.zeros_like(out); k = np.zeros_like(w)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)): s += np.roll(out * (w > 0)[..., None], (dy, dx), (0, 1)); k += np.roll((w > 0).astype(np.float32), (dy, dx), (0, 1))
        new = (w == 0) & (k > 0); out[new] = s[new] / k[new][:, None]; w[new] = 1
    mean = (c * m[..., None]).sum((0, 1)) / max(m.sum(), 1); out[w == 0] = mean; return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('--out', default='models/taipei/street'); ap.add_argument('--sheet'); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    rgb = np.full((SIZE, SIZE, 3), 128, np.float32); mask = np.zeros((SIZE, SIZE, 3), np.float32); cells = {}; k = 0; missing = []
    for kind, items in CELLS.items():
        for name, hm, sill, fill in items:
            p = find(a.raw, name); full = hm is None; im = Image.open(p).convert('RGBA') if p else stand_in(kind, full)
            if not p: missing.append(name)
            if name in CUT and p: im = im.crop([round(v * im.size[i % 2]) for i, v in enumerate(CUT[name])])
            if not full:
                al = np.asarray(im)[..., 3]; ys, xs = np.nonzero(al > 100); im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
            w, h = im.size
            if full: asp = max(.8, min(2.4, w / h)); box = (0, 0, 1, 1)
            else: wm = hm * w / h; bay = wm / fill; asp = bay / FLOOR; box = ((1 - fill) / 2, sill / FLOOR, (1 + fill) / 2, min(1, (sill + hm) / FLOOR))
            cx, cy = k % N, k // N; k += 1; x0, y0 = cx * S, cy * S; bx = [round(box[0] * S), round((1 - box[3]) * S), round(box[2] * S), round((1 - box[1]) * S)]; bw, bh = bx[2] - bx[0], bx[3] - bx[1]
            q = np.asarray(im.resize((bw, bh), Image.LANCZOS)).astype(np.float32); C = np.zeros((S, S, 3), np.float32); M = np.zeros((S, S), np.float32); C[bx[1]:bx[3], bx[0]:bx[2]] = q[..., :3]; M[bx[1]:bx[3], bx[0]:bx[2]] = 1 if full else q[..., 3] / 255
            C = bleed(C, M) if not full else C; lum = C.mean(2); sat = C.max(2) - C.min(2)
            glass = M * np.clip((118 - lum) / 60, 0, 1) * np.clip((70 - sat) / 30, 0, 1)  # dark and colourless inside the window
            sh = np.asarray(Image.fromarray((M * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32) / 255; sh = np.roll(sh, 7, 0)  # soft shade, a little below
            rgb[y0:y0 + S, x0:x0 + S] = C; mask[y0:y0 + S, x0:x0 + S] = np.stack([M, glass, np.clip(sh * (1 - M) * 1.4, 0, 1)], -1) * 255; e = 1.5  # half a texel in, so neighbours do not bleed
            cells.setdefault(kind, []).append({'uv': [round((x0 + e) / SIZE, 5), round(1 - (y0 + S - e) / SIZE, 5), round((x0 + S - e) / SIZE, 5), round(1 - (y0 + e) / SIZE, 5)], 'a': round(asp, 3), 'box': [round(v, 3) for v in box], 'n': name})
    # the last strip: plain wall (mask 0) and the side of a window cage (vertical bars over dark)
    y = N * S; rgb[y:] = 128; bars = np.full((SIZE - y, 64, 3), 70, np.float32); bars[:, ::8] = 185; bars[:, 1::8] = 150; rgb[y:, 64:128] = bars; mask[y:, 64:128, 0] = 255
    plain = [(8) / SIZE, (3) / SIZE, (12) / SIZE, (4) / SIZE]; grille = [66 / SIZE, 2 / SIZE, 126 / SIZE, 6 / SIZE]
    Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).save(os.path.join(a.out, 'cells.webp'), quality=86, method=6); Image.fromarray(mask.clip(0, 255).astype(np.uint8)).resize((1024, 1024), Image.BOX).save(os.path.join(a.out, 'mask.webp'), quality=84, method=6)
    shop = Image.new('RGB', (SIZE, SH * SR), (90, 90, 90)); shops = {}; k = 0; HT = SH * SR
    for kind, names in SHOPS.items():
        names = names + ([MORE[kind]] if kind in MORE and find(a.raw, MORE[kind]) else [])
        if kind in ('grocery', 'incense') and not find(a.raw, names[0]): shops[kind] = shops['hardware']; continue
        for n in names:
            p = find(a.raw, n); im = Image.open(p).convert('RGB') if p else None
            if im is None: missing.append(n); im = stand_in(kind, False).convert('RGB')
            if n in DEEP and p: w, h = im.size; im = im.crop((int(w * .08), int(h * .2), int(w * .92), int(h * .872)))
            w, h = im.size; want = SW / SH
            if w / h < want: c = h - w / want; im = im.crop((0, int(c * .45), w, int(h - c * .55)))  # lose the pavement in front and most of the lintel
            cx, cy = k % SC, k // SC; k += 1; x0, y0 = cx * SW, cy * SH; shop.paste(im.resize((SW, SH), Image.LANCZOS), (x0, y0)); e = 1.5
            shops.setdefault(kind, []).append([round((x0 + e) / SIZE, 5), round(1 - (y0 + SH - e) / HT, 5), round((x0 + SW - e) / SIZE, 5), round(1 - (y0 + e) / HT, 5)])
    for t, src in SHOP_ALIAS.items(): shops[t] = [u for s in src for u in shops[s]]
    shop.save(os.path.join(a.out, 'shops.webp'), quality=84, method=6)
    p = os.path.join(a.out, 'atlas.json'); old = json.load(open(p)) if os.path.exists(p) else {}
    J = {'note': 'Window and shop pictures: AI-generated (Google Gemini image model through Antigravity), packed by tools/streetview/cells_atlas.py', 'files': {**old.get('files', {}), 'cells': 'cells.webp', 'mask': 'mask.webp', 'shops': 'shops.webp'}, 'plain': [round(v, 5) for v in plain], 'grille': [round(v, 5) for v in grille], 'cells': cells, 'shops': shops}
    J['files'].setdefault('signs', []); J.update({'common': old['common']} if 'common' in old else {}); json.dump(J, open(p, 'w'), ensure_ascii=False, indent=0)
    for f in ('cells.webp', 'mask.webp', 'shops.webp'): print(f, os.path.getsize(os.path.join(a.out, f)) // 1024, 'KB')
    print('cells', sum(map(len, cells.values())), 'shops', k, 'stand-ins', len(missing), missing if len(missing) < 12 else '')
    if a.sheet:
        g = Image.new('RGB', (SIZE, SIZE), (196, 178, 160)); m = Image.fromarray(mask[..., 0].clip(0, 255).astype(np.uint8)); g.paste(Image.fromarray(rgb.clip(0, 255).astype(np.uint8)), (0, 0), m); o = Image.new('RGB', (2048, 1024)); o.paste(g.resize((1024, 1024)), (0, 0)); o.paste(shop.resize((1024, 1024)), (1024, 0)); o.save(a.sheet, quality=85)
if __name__ == '__main__': main()
